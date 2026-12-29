"""An ancestry reference panel. List offsets name groups by population_index, independently of file order."""

from typing import Annotated, ClassVar, Self

from pydantic import AfterValidator, ConfigDict, Field, field_validator, model_validator

from just_dna_format.base import CASE_INSENSITIVE_ALLELE, AuthoredModel, since, vocabulary
from just_dna_format.findings import CodedRefusal
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import ASSEMBLY_CONTIGS, fold_chrom
from just_dna_format.vocab import (
    VALID_SUPERPOPULATIONS,
    canonical_double,
    check_vocab,
    normalize_population,
    validate_allele,
    validate_population,
)

# The parquet stores counts and positions in signed Int64 columns.
_MAX_INT = 2**63 - 1


class AncestryMarkerRow(AuthoredModel):
    """One biallelic reference site with counts or frequencies across all the panel's groups."""

    model_config = ConfigDict(allow_inf_nan=False)
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("chrom", "start")
    _REFERENCE_SITES: ClassVar[bool] = True
    HAPLOTYPE_NAME_COLUMNS: ClassVar[tuple[str, ...]] = ()
    ALLELE_COLUMNS: ClassVar[tuple[str, ...]] = ("ref", "alt")
    REQUIRED_ANY_OF: ClassVar[tuple[frozenset[str], ...]] = (
        frozenset({"allele_counts", "allele_numbers"}),
        frozenset({"allele_frequencies"}),
    )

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

    @field_validator("chrom")
    @classmethod
    def _chrom(cls, value: str) -> str:
        VariantRow.validate_chrom(value, genome_build=None)
        return value

    @field_validator("ref", "alt")
    @classmethod
    def _allele(cls, value: str) -> str:
        validate_allele(value)
        return value

    @field_validator("allele_counts", "allele_numbers", "allele_frequencies", mode="before")
    @classmethod
    def _members(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() or None for part in value.split("|")]
        return value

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
    n_people: int | None = Field(
        default=None,
        ge=0,
        le=_MAX_INT,
        json_schema_extra=since("0.16.0"),
        description="Number of people counted, when known.",
    )

    @field_validator("population")
    @classmethod
    def _population(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("population is required")
        return validate_population(normalize_population(value))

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
