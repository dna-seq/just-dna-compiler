"""An ancestry reference panel. Indices name groups and axes independently of file order."""

from typing import Annotated, ClassVar, Self

from pydantic import AfterValidator, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from just_dna_format.base import CASE_INSENSITIVE_ALLELE, AuthoredModel, since, vocabulary
from just_dna_format.findings import CodedRefusal
from just_dna_format.keys import key_allele
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import ASSEMBLY_CONTIGS, fold_chrom
from just_dna_format.vocab import (
    ALLELE_PATTERN,
    VALID_SUPERPOPULATIONS,
    canonical_double,
    check_vocab,
    normalize_population,
    validate_allele,
    validate_population,
)

# The parquet stores counts and positions in signed Int64 columns.
_MAX_INT = 2**63 - 1


class _PanelSite(AuthoredModel):
    """Reference positions share the same key, build checks and exclusion from module subjects."""

    model_config = ConfigDict(allow_inf_nan=False)
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("chrom", "start")
    _REFERENCE_SITES: ClassVar[bool] = True
    HAPLOTYPE_NAME_COLUMNS: ClassVar[tuple[str, ...]] = ()
    ALLELE_COLUMNS: ClassVar[tuple[str, ...]] = ("ref", "alt")
    rsid: str | None = Field(
        default=None, json_schema_extra=since("0.16.0"), description="Site's dbSNP identifier, if known."
    )
    chrom: Annotated[str, AfterValidator(fold_chrom)] = Field(
        json_schema_extra={**vocabulary("chromosome", ASSEMBLY_CONTIGS), **since("0.16.0")},
        description="Chromosome in the module's build.",
    )
    start: int = Field(
        ge=0,
        le=_MAX_INT,
        json_schema_extra=since("0.16.0"),
        description="1-based VCF POS, including zero for a telomeric breakend.",
    )
    ref: str = Field(
        json_schema_extra={**CASE_INSENSITIVE_ALLELE, **since("0.16.0")},
        description="Reference allele in that build.",
    )
    alt: str = Field(
        json_schema_extra={**CASE_INSENSITIVE_ALLELE, **since("0.16.0")},
        description="The one alternate allele counted at this position.",
    )

    @field_validator("chrom")
    @classmethod
    def _chrom(cls, value: str) -> str:
        VariantRow.validate_chrom(value, genome_build=None)
        return value

    @field_validator(*ALLELE_COLUMNS)
    @classmethod
    def _allele(cls, value: str) -> str:
        validate_allele(value)
        return value

    @model_validator(mode="after")
    def _site_alleles(self) -> Self:
        # A panel counts copies of a specific alternate sequence. Report either defect once per row
        # so the panel loader groups both under one remedy, even when the offending columns differ.
        alleles = {key_allele(column, getattr(self, column)) for column in self.ALLELE_COLUMNS}
        if len(alleles) != len(self.ALLELE_COLUMNS) or not all(ALLELE_PATTERN.fullmatch(a) for a in alleles):
            raise CodedRefusal(
                "ancestry_site_allele",
                "Give distinct ref and alt sequences using only A, C, G and T. Case does not distinguish alleles.",
            )
        return self


def _members(value: object) -> object:
    if isinstance(value, str):
        return [part.strip() or None for part in value.split("|")]
    return value


class AncestryMarkerRow(_PanelSite):
    """One biallelic reference site with counts or frequencies across all the panel's groups."""

    REQUIRED_ANY_OF: ClassVar[tuple[frozenset[str], ...]] = (
        frozenset({"allele_counts", "allele_numbers"}),
        frozenset({"allele_frequencies"}),
    )

    allele_counts: list[int | None] | None = Field(
        default=None,
        json_schema_extra=since("0.16.0"),
        description="Copies of alt by population_index, pipe-separated. Leave unknown members empty.",
    )
    allele_numbers: list[int | None] | None = Field(
        default=None,
        json_schema_extra=since("0.16.0"),
        description="Called alleles in the same order. Zero means no calls.",
    )
    allele_frequencies: list[float | None] | None = Field(
        default=None,
        json_schema_extra=since("0.16.0"),
        description="Frequencies of alt from zero to one, pipe-separated, only for a source without counts.",
    )

    _split = field_validator("allele_counts", "allele_numbers", "allele_frequencies", mode="before")(_members)

    @field_validator("allele_frequencies")
    @classmethod
    def _frequencies(cls, values: list[float | None] | None) -> list[float | None] | None:
        if values is not None:
            for i, value in enumerate(values):
                if value is not None:
                    if not 0 <= value <= 1:
                        raise ValueError("allele_frequencies must be between 0 and 1")
                    values[i] = canonical_double(value, "allele_frequencies")
        return values

    @model_validator(mode="after")
    def _shape(self) -> Self:
        counts, numbers, frequencies = self.allele_counts, self.allele_numbers, self.allele_frequencies
        if frequencies is not None and counts is None and numbers is None:
            if not frequencies:
                raise CodedRefusal("ancestry_list_length", "a frequency list needs a member for each group")
        elif frequencies is None and counts is not None and numbers is not None:
            if not counts or len(counts) != len(numbers):
                raise CodedRefusal("ancestry_list_length", "both count lists need a member for each group")
            for count, number in zip(counts, numbers, strict=True):
                if count is None and number is None:
                    continue
                if count is None or number is None:
                    raise CodedRefusal(
                        "ancestry_half_known_count",
                        "leave the same members empty in allele_counts and allele_numbers",
                    )
                if not (0 <= count <= _MAX_INT and 0 <= number <= _MAX_INT):
                    raise ValueError("counts and numbers must be non-negative Int64 values")
                if count > number:
                    raise CodedRefusal(
                        "ancestry_count_above_number", "allele_counts cannot exceed allele_numbers"
                    )
        else:
            raise CodedRefusal(
                "ancestry_marker_shape",
                "give both allele_counts and allele_numbers, or only allele_frequencies",
            )
        return self


def _population(value: str) -> str:
    if not value.strip():
        raise ValueError("population is required")
    return validate_population(normalize_population(value))


class AncestryGroupRow(AuthoredModel):
    """One named group at a fixed position in every marker list."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("population_index",)

    population_index: int = Field(
        ge=1,
        le=_MAX_INT,
        json_schema_extra=since("0.16.0"),
        description="One-based position in each list, without gaps.",
    )
    population: str = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Unique population token as in frequencies.csv.",
    )
    source_label: str = Field(
        min_length=1, json_schema_extra=since("0.16.0"), description="The source's own spelling."
    )
    ancestry: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("superpopulation", VALID_SUPERPOPULATIONS), **since("0.16.0")},
        description="Superpopulation, empty where none fits.",
    )
    source_group: str | None = Field(
        default=None,
        json_schema_extra=since("0.16.0"),
        description="Broader label as published, even where no superpopulation fits. On every group or on none.",
    )
    n_people: int | None = Field(
        default=None,
        ge=0,
        le=_MAX_INT,
        json_schema_extra=since("0.16.0"),
        description="Number of people counted, when known.",
    )

    _normalize = field_validator("population")(_population)

    @field_validator("ancestry")
    @classmethod
    def _ancestry(cls, value: str | None) -> str | None:
        return check_vocab(value, VALID_SUPERPOPULATIONS, "ancestry")


class AncestryParameterRow(AuthoredModel):
    """One finite parameter fitted or chosen for a method on this panel."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("method", "parameter")

    method: str = Field(
        min_length=1, json_schema_extra=since("0.16.0"), description="Method name as spelled by its library."
    )
    parameter: str = Field(
        min_length=1, json_schema_extra=since("0.16.0"), description="Name of the number within the method."
    )
    value: float = Field(json_schema_extra=since("0.16.0"), description="Finite value for this panel.")
    basis: str = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="What the value was measured on, or that it was chosen.",
    )

    @field_validator("value")
    @classmethod
    def _value(cls, value: float) -> float | None:
        return canonical_double(value, "value")


def _double(value: float, info: ValidationInfo[object]) -> float:
    number = canonical_double(value, str(info.field_name))
    if number is None:
        raise ValueError("a number is required")
    return number


def _axis_vector(values: list[float], info: ValidationInfo[object]) -> list[float]:
    return [_double(value, info) for value in values]


class AncestryLoadingRow(_PanelSite):
    """One biallelic site with one PCA loading per axis."""

    mean: float = Field(
        ge=0,
        le=2,
        json_schema_extra=since("0.16.0"),
        description="Mean count of alt in a diploid genome, from zero to two.",
    )
    std: float = Field(
        gt=0, json_schema_extra=since("0.16.0"), description="Positive scale for the centred count of alt."
    )
    loadings: list[float] = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Finite loadings in axis_index order, pipe-separated with no gaps.",
    )

    _scale = field_validator("mean", "std")(_double)
    _split = field_validator("loadings", mode="before")(_members)
    _vector = field_validator("loadings")(_axis_vector)


class AncestryAxisRow(AuthoredModel):
    """One numbered axis in a PCA panel."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("axis_index",)

    axis_index: int = Field(
        ge=1,
        le=_MAX_INT,
        json_schema_extra=since("0.16.0"),
        description="One-based position in loadings and axis_values, without gaps.",
    )
    singular_value: float | None = Field(
        default=None,
        gt=0,
        json_schema_extra=since("0.16.0"),
        description="Positive singular value, required with ancestry_people.csv.",
    )
    correction: float | None = Field(
        default=None,
        gt=0,
        json_schema_extra=since("0.16.0"),
        description=(
            "Positive shrinkage correction. Multiply the coordinate of the genome being placed on this axis "
            "by this factor. Never apply it to a group's centroid or a reference person's position. "
            "It is independent of singular_value. Empty means no correction is published, so leave the coordinate unchanged."
        ),
    )

    @field_validator("singular_value", "correction")
    @classmethod
    def _finite(cls, value: float | None, info: ValidationInfo[object]) -> float | None:
        return canonical_double(value, str(info.field_name))


class AncestryPersonRow(AuthoredModel):
    """One published reference person and their singular vector entries."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("person_id",)

    person_id: str = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Unique published ID, kept in the source's spelling.",
    )
    population: str = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Population token in ancestry_groups.csv.",
    )
    axis_values: list[float] = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Finite singular vector entries in axis_index order, pipe-separated with no gaps.",
    )

    _normalize = field_validator("population")(_population)
    _split = field_validator("axis_values", mode="before")(_members)
    _vector = field_validator("axis_values")(_axis_vector)
