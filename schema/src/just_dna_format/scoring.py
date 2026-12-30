"""Row-level contract for published per-allele models and their reference statistics."""

from typing import ClassVar

from pydantic import Field, ValidationInfo, field_validator, model_validator

from just_dna_format.base import (
    CASE_INSENSITIVE_ALLELE,
    AuthoredModel,
    since,
    stamped_identity_field,
    vocabulary,
)
from just_dna_format.spec import CitationPair, validate_pmid_cell
from just_dna_format.spelling import ChromCell
from just_dna_format.vocab import VALID_SUPERPOPULATIONS, canonical_double, check_vocab, validate_allele

#: How a consumer maps the model's linear predictors to outcomes.
#: 1000G superpopulation codes + `multi` for a multi-ancestry cohort (closed-validated, additive). Derived
#: from `vocab.VALID_SUPERPOPULATIONS` since 0.8 (RM328), which `StudyRow.ancestry` binds: one list of five
#: codes, so a sixth superpopulation reaches every table at once. `pgs.VALID_TRAINING_ANCESTRY` is this set.
VALID_TRAINING_ANCESTRY: frozenset[str] = VALID_SUPERPOPULATIONS | {"multi"}
VALID_LINKS: frozenset[str] = frozenset({"multinomial_logit", "identity"})
#: The only non-locus term in a per-allele model is its intercept.
VALID_COVARIATES: frozenset[str] = frozenset({"constant"})
#: Published summaries of the model's score distribution or discrimination in a reference group.
VALID_STATISTICS: frozenset[str] = frozenset({"mean", "sd", "quantile", "auc"})


def validate_link(value: str | None) -> str | None:
    """Give an ambiguous link its modelling diagnosis after trying the standard separator fold."""
    try:
        return check_vocab(value, VALID_LINKS, "link")
    except ValueError as exc:
        raise ValueError(
            f"{exc}. A plain logistic link is ambiguous: it could mean one softmax or independent binary probabilities. "
            "Use multinomial_logit for one softmax."
        ) from exc


def validate_unit_double(value: float | None, info: ValidationInfo[object]) -> float | None:
    """A finite proportion including both endpoints, with one stored spelling for zero."""
    name = info.field_name
    if name is None:
        raise TypeError("validate_unit_double is a field validator: its ValidationInfo names no field")
    value = canonical_double(value, name)
    if value is not None and not 0 <= value <= 1:
        raise ValueError(f"{name} must be within [0, 1], got {value}")
    return value


class ModelTermRow(AuthoredModel):
    """One additive per-allele coefficient or one intercept in model_terms.csv."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = (
        "model",
        "phenotype",
        "variant_key",
        "effect_allele",
        "covariate",
    )
    model: str = Field(json_schema_extra=since("0.12.0"), pattern=r"\S", description="Local model handle.")
    phenotype: str | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="Outcome class for this coefficient. Empty for an identity model.",
    )
    rsid: str | None = Field(
        default=None, json_schema_extra=since("0.12.0"), description="dbSNP id of the locus."
    )
    chrom: ChromCell = Field(
        default=None, json_schema_extra=since("0.12.0"), description="Chromosome of the locus."
    )
    start: int | None = Field(
        default=None,
        ge=0,
        json_schema_extra=since("0.12.0"),
        description="1-based VCF POS as published, including zero for a telomeric breakend.",
    )
    ref: str | None = Field(
        default=None, json_schema_extra=since("0.12.0"), description="Reference allele at the locus."
    )
    # Authored, unlike `HaplotypeRow.alts` (the pm's just-prs survey, repair 3): an indel term states `ref` and
    # `alts` so a consumer can tell two indels at one position apart, and the PRS drafter fills `alts` from a
    # forward-strand `other_allele` where resolution agrees. Not grammar-checked (`@non-nucleotide-spelling`).
    alts: str | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description=(
            "Alternate allele(s) at the locus, comma-separated. Stated together with ref; an indel term "
            "(an effect allele or ref longer than one base) must state both, and effect_allele is then ref "
            "or one of alts."
        ),
    )
    gene: str | None = Field(
        default=None, json_schema_extra=since("0.12.0"), description="Gene symbol for the locus."
    )
    effect_allele: str | None = Field(
        default=None,
        json_schema_extra={**CASE_INSENSITIVE_ALLELE, **since("0.12.0")},
        description="The allele whose dosage the coefficient multiplies.",
    )
    covariate: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("covariate", VALID_COVARIATES), **since("0.12.0")},
        description="Use constant for the intercept.",
    )
    coefficient: float = Field(
        json_schema_extra=since("0.12.0"), description="Published per-allele weight or intercept."
    )
    effect_allele_frequency: float | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="Frequency of the counted allele in the training cohort, in [0, 1].",
    )
    variant_key: str | None = stamped_identity_field(
        "Frozen locus identity derived from rsid or chrom, start and ref.", first_seen="0.12.0"
    )

    authored_ident: list[str] | None = stamped_identity_field(
        "Which identity columns the author supplied. Reverse emits this shape after positional fill.",
        first_seen="0.12.0",
    )
    _KEY_INCLUDES_ALTS: ClassVar[bool] = False
    HAPLOTYPE_NAME_COLUMNS: ClassVar[tuple[str, ...]] = ()
    #: `alts` is here where `HaplotypeRow`'s is not: on this table the author writes it (above).
    ALLELE_COLUMNS: ClassVar[tuple[str, ...]] = ("ref", "alts", "effect_allele")

    _frequency = field_validator("effect_allele_frequency")(validate_unit_double)

    @field_validator("coefficient")
    @classmethod
    def _coefficient(cls, value: float) -> float | None:
        return canonical_double(value, "coefficient")

    @field_validator("covariate")
    @classmethod
    def _covariate(cls, value: str | None) -> str | None:
        try:
            return check_vocab(value, VALID_COVARIATES, "covariate")
        except ValueError as exc:
            raise ValueError(
                f"{exc}. Models with measured covariates (age, height, weight, co-medication) and genotype-indicator "
                "terms (warfarin's IWPC algorithm) are outside 0.12. Only per-allele additive terms "
                "and the constant are carried."
            ) from exc

    @field_validator("effect_allele")
    @classmethod
    def _effect_allele(cls, value: str | None) -> str | None:
        return validate_allele(value, "effect_allele")

    REQUIRED_ANY_OF: ClassVar[tuple[frozenset[str], ...]] = (
        frozenset({"rsid"}),
        frozenset({"chrom", "start"}),
        frozenset({"covariate"}),
    )

    @model_validator(mode="after")
    def _validate_term(self) -> "ModelTermRow":
        if self.covariate is not None:
            for name in (
                "rsid",
                "chrom",
                "start",
                "ref",
                "alts",
                "effect_allele",
                "effect_allele_frequency",
                "gene",
            ):
                if getattr(self, name) is not None:
                    raise ValueError(f"a constant row cannot state {name}")
        else:
            if self.rsid is None and (self.chrom is None or self.start is None):
                raise ValueError("a model term needs rsid or chrom + start, or covariate=constant")
            if self.effect_allele is None:
                raise ValueError("a locus term requires effect_allele to say which allele is counted")
            if (self.ref is None) != (self.alts is None):
                raise ValueError("state ref and alts together: one without the other names no event")
            if self.ref is None and len(self.effect_allele) != 1:
                raise ValueError(
                    "an indel term must state ref and alts, so two indels at one position are told apart"
                )
            if self.ref is not None and self.alts is not None:
                offered = {self.ref.upper(), *(a.strip().upper() for a in self.alts.split(",") if a.strip())}
                if self.effect_allele.upper() not in offered:
                    raise ValueError(
                        f"effect_allele {self.effect_allele!r} is neither ref {self.ref!r} nor one of alts "
                        f"{self.alts!r}"
                    )
        return self


class ScoreReferenceRow(CitationPair, AuthoredModel):
    """One published distribution or discrimination statistic in score_references.csv."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = (
        "model",
        "ancestry",
        "cohort",
        "statistic",
        "level",
        "phenotype",
    )
    _KEY_OMIT_WHEN_ABSENT: ClassVar[tuple[str, ...]] = ("phenotype",)
    model: str = Field(json_schema_extra=since("0.12.0"), pattern=r"\S", description="Local model handle.")
    ancestry: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("training_ancestry", VALID_TRAINING_ANCESTRY), **since("0.12.0")},
        description=(
            "One 1000 Genomes superpopulation, or multi for a cohort pooled over several (since 0.16). Name a sub-cohort "
            "in cohort. Empty means the ancestry is unstated, and a row written before 0.16 may also be a pooled cohort. "
            "Never read multi or an empty cell as matching any one person's ancestry."
        ),
    )
    cohort: str | None = Field(
        default=None, json_schema_extra=since("0.12.0"), description="Published reference cohort label."
    )
    statistic: str = Field(
        json_schema_extra={**vocabulary("statistic", VALID_STATISTICS), **since("0.12.0")},
        description="Which statistic the published value represents.",
    )
    level: float | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="Probability level in [0, 1] for a quantile.",
    )
    value: float = Field(
        json_schema_extra=since("0.12.0"),
        description=(
            "Published statistic in the model's score units, except for auc. "
            "The area under the ROC curve is in [0, 1], not in the model's score units."
        ),
    )
    pmid: str | None = Field(
        default=None, json_schema_extra=since("0.12.0"), description="PubMed citation for this statistic."
    )
    doi: str | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="DOI of the cited work, required for pmid=NONE.",
    )
    phenotype: str | None = Field(
        default=None,
        json_schema_extra=since("0.16.0"),
        description=(
            "For multinomial_logit auc, the meta.csv outcome class compared with all other classes. "
            "The reference class can be named too. Empty for identity scores and distribution statistics."
        ),
    )

    _level = field_validator("level")(validate_unit_double)

    @field_validator("value")
    @classmethod
    def _value(cls, value: float) -> float | None:
        return canonical_double(value, "value")

    @field_validator("ancestry")
    @classmethod
    def _ancestry(cls, value: str | None) -> str | None:
        return check_vocab(value, VALID_TRAINING_ANCESTRY, "ancestry")

    @field_validator("statistic")
    @classmethod
    def _statistic(cls, value: str) -> str | None:
        return check_vocab(value, VALID_STATISTICS, "statistic")

    @field_validator("pmid")
    @classmethod
    def _pmid(cls, value: str | None) -> str | None:
        return validate_pmid_cell(value, "pmid", required=False)

    @model_validator(mode="after")
    def _validate_statistic(self) -> "ScoreReferenceRow":
        if self.statistic == "quantile" and self.level is None:
            raise ValueError("quantile requires level")
        if self.statistic != "quantile" and self.level is not None:
            raise ValueError(f"{self.statistic} cannot state level")
        if self.statistic != "auc" and self.phenotype is not None:
            raise ValueError(f"{self.statistic} cannot state phenotype")
        if self.statistic == "auc" and not 0 <= self.value <= 1:
            raise ValueError("auc requires value in [0, 1]")
        if self.statistic == "sd" and self.value <= 0:
            raise ValueError("sd requires value greater than zero")
        return self
