"""The source-independent GWAS-effect table (0.6, RM90).

`gwas_effects.csv` is the seventh derived-fact sidecar. It records, per published association, the
effect size a GWAS reported for an allele — the magnitude, **the unit it is in**, which allele it is
relative to, the p-value, and the study it came from. Filled by `just-dna-enricher`'s GWAS Catalog
pass, consumed and hashed by the compiler, never fetched by it.

**Why it exists.** A consumer reported that authored `weight` values "construct nonsense" across a
corpus: the column has no unit, every module means something different by it, and published GWAS
effects are often better grounded than a hand-set curator score (S36). The obvious repair — have the
enricher fill `weight` where the authored cell is null — is barred, and not narrowly:
MODULE_LIFECYCLE § Stage 3 names `weight`/`direction`/`effect_size` in the cells no tool fills, and
every check in the tier reports rather than repairs. A null `weight` means *the author has not
modelled this*, which is the house algebra, not a hole to backfill.

So the effect goes in its own table, and `weights.parquet.weight` stays 100% authored. A module
carrying both holds an authored opinion **and** a machine-transcribed reference fact — exactly what it
already does with `frequencies` and `gene_metrics`, and nobody calls a module with a gnomAD frequency
table two modules.

**`effect_unit` is the point of the table, not a detail.** The GWAS Catalog's own payload, probed for
`rs4149056` on 2026-08-17, returns `betaUnit` `"umol/l"` on one association and `"unit"` on two others
for the same variant. A beta of 0.05 umol/l and a beta of 0.30 "unit" are not on one scale, and any
table that stored the magnitude without the unit would reproduce, one layer down, the exact defect
S36 is about.

**One row is one published association**, keyed by the archive's own `association_id`. Not one row
per variant: rs4149056 alone carries dozens, across different traits, populations and papers, and
collapsing them would pick a trait on the author's behalf.
"""

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from just_dna_format.base import (
    CASE_INSENSITIVE_ALLELE,
    Companion,
    PairedFields,
    both_or_neither,
    since,
    vocabulary,
)
from just_dna_format.keys import cell_key, key_rsid
from just_dna_format.normalize import normalize_utc_timestamp
from just_dna_format.spec import CitationPair, validate_pmid_cell
from just_dna_format.vocab import (
    RECOMMENDED_EFFECT_MEASURES,
    VALID_EFFECT_DIRECTIONS,
    VALID_RESOLUTION_STATUS,
    canonical_double,
    check_vocab,
    validate_allele,
    validate_rsid,
)

# Fact columns feeding `integrity.gwas_effect_signature` — everything but the provenance columns
# (`source`/`status`/`fetched_at`) and `trait`, so a hand-curated and a Catalog-filled table carrying
# the same associations hash equal.
#
# **`trait` is OUTSIDE and `trait_efo_id` is inside**, the same call `gene_validity.py` makes for
# `disease_label`: the reported trait is free prose that the Catalog re-words between releases
# ("Type 2 diabetes", "Type II diabetes mellitus") for one unchanged ontology term. The label
# describes the association for a human reading the CSV; the EFO id *is* the fact.
#
# **`rsid` is INSIDE, and the `CLINICAL_ASSERTION_FACT_FIELDS` exclusion deliberately does not
# transfer.** There the archive lookup is allele-exact on a coordinate and returns no rsID at all, so
# the column is filled from the module's own `resolution.csv` and would make two modules holding the
# same records hash differently. Here the rsID is what the Catalog is *queried by* and what it echoes
# back inside `riskAlleleName` (`rs4149056-C`), so it is part of what the source said. Copying the
# exclusion because it is the newer precedent would have been the wrong reading of it.
#
# `dataset` is inside for the reason it is everywhere else — the Catalog re-curates, and an
# association whose effect size moved between releases is a different fact.
GWAS_FACT_FIELDS: tuple[str, ...] = (
    "association_id",
    "variant_key",
    "rsid",
    "effect_allele",
    "effect_size",
    "effect_measure",
    "effect_unit",
    "effect_direction",
    "standard_error",
    "confidence_interval",
    "risk_allele_frequency",
    "p_value",
    "p_value_num",
    "trait_efo_id",
    "pmid",
    "doi",
    "study_accession",
    "ancestry",
    "dataset",
    # RM239 (0.8): what fine-mapping says about this (variant, study) pair. Inside, because the posterior
    # is WHAT a source said rather than who wrote it down or when; a module without them hashes as before
    # because an unset cell is dropped. Their release is NOT `dataset` (that names the Catalog's): it is
    # the `(opentargets, gwas_effect)` row in `sources.csv` the filling pass writes.
    "posterior_probability",
    "fine_mapping_method",
)


class GwasEffectRow(CitationPair, PairedFields):
    """One published GWAS association: the magnitude, its unit, and the allele it is relative to.

    Standalone (not an `AuthoredModel`) for the same reason every fact row is — machine-produced
    reference fact, not an authored annotation — with `extra="forbid"` so a typo'd column is caught
    rather than silently dropped.

    **This row carries no coordinates, and that is deliberate.** The Catalog's association payload has
    none: they live on the SNP object behind a link, and a coordinate copied from the module's own
    `resolution.csv` would be the module's fact rather than the source's. `variant_key` is the module
    row's own key, not a coordinate-derived one (S191), so it joins the weights rows except where the
    compiler expanded an rsID onto several loci and re-keyed them; `rsid`, what the archive itself
    names, joins those too.
    """

    #: What makes two rows the same row: the Catalog's own association id, and nothing else.
    #: **Per record, not per variant** — a variant gains associations as papers publish, so keying on
    #: the variant would pin a module to whatever the Catalog held the first time (S51).
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("association_id",)
    #: Columns meaningless without a companion (RM366, `base.Companion`). Both columns are new in 0.8
    #: and one pass writes them together; it withholds a posterior whose method the release left empty.
    _PAIRED_FIELDS: ClassVar[tuple[Companion, ...]] = both_or_neither(
        "posterior_probability",
        "fine_mapping_method",
        "a posterior inclusion probability means nothing without the fine-mapping method that produced "
        "it, so the two are filled together or left empty together",
    )

    model_config = ConfigDict(extra="forbid")

    # ── identity ──
    association_id: str = Field(
        json_schema_extra=since("0.6.0"),
        description=(
            "The Catalog's own association id. Identity, the same source-accession pattern as "
            "`PgsRow.pgs_id` and `PharmVariantRow.annotation_id` — one variant carries dozens of "
            "associations and only the archive's id tells them apart."
        ),
    )
    variant_key: str = Field(
        json_schema_extra=since("0.6.0"),
        description=(
            "The module row's own `variant_key` for the rsID the Catalog was asked about (the first "
            "table naming it, `variants.csv` first), not a coordinate-derived key. For a `variants.csv` "
            "row it is the weights key, except for an rsID the compiler expanded onto several loci, "
            "whose weights rows are re-keyed by coordinate; `rsid` joins those. An rsID named only by "
            "a PGx table has no weights row"
        ),
    )
    rsid: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "dbSNP identifier, as the Catalog itself names it. Position-level, so it names the locus "
            "rather than the allele — which is `effect_allele`'s job."
        ),
    )

    # ── the effect ──
    effect_allele: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The allele `effect_size` is stated relative to, parsed from the Catalog's "
            "`snp_effect_allele` (`riskAlleleName` before its REST API v2) (`rs4149056-C` → `C`). "
            "**Null when the source wrote `-?`**, which it "
            "does often — 2 of the first 3 rs4149056 associations — meaning the study did not "
            "establish which allele carries the effect. An effect size relative to an unknown allele "
            "cannot be used as a weight, so the row is kept and counted rather than dropped: that is "
            "a fact a consumer needs, not a defect to hide."
        ),
    )
    effect_size: float | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description="The reported magnitude. Its meaning is `effect_measure`; its scale is `effect_unit`.",
    )
    effect_measure: str | None = Field(
        default=None,
        json_schema_extra={
            **vocabulary("effect_measure", RECOMMENDED_EFFECT_MEASURES, closed=False),
            **since("0.6.0"),
        },
        description=(
            "What kind of magnitude it is — `OR` or `beta` in practice. The Catalog keeps these in "
            "two mutually exclusive fields (`or_per_copy_num` and `beta` in its REST API v2) rather than the single "
            "ambiguous 'OR or BETA' column its download TSV uses, so this maps cleanly. Open, "
            "matching `StudyRow.effect_measure`."
        ),
    )
    effect_unit: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The unit a `beta` is in, verbatim from the source — 'umol/l', 'unit', 'cm'. **Kept "
            "verbatim including the uninformative ones**: 'unit' really is all many studies report, "
            "and recording that honestly is the difference between a scale a consumer can reason "
            "about and one it cannot. Null for an `OR`, which is dimensionless."
        ),
    )
    effect_direction: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("effect_direction", VALID_EFFECT_DIRECTIONS), **since("0.6.0")},
        description=(
            "Whether the effect allele increases or decreases the measured trait. **Not clinical "
            "direction** — `VariantRow.direction` is protective|risk|neutral|unknown and answers a "
            "different question, since increasing a trait may be good, bad or neither. Folding the "
            "two together would overload one field with two axes (Principle 5); the source keeps "
            "them apart (the last word of v2's `beta`, `betaDirection` before it) and so does this."
        ),
    )
    standard_error: float | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        ge=0,
        description=(
            "Standard error of the effect size, when the study reported one. The Catalog's REST API "
            "v2 publishes none, so the `gwas` pass leaves it null."
        ),
    )
    confidence_interval: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The reported 95% CI, verbatim — '[0.14-0.17]', and also '[NR]' where the study reported "
            "none. A string because that is what the source publishes and the bracket forms vary; "
            "parsing it into two floats here would discard the cases that do not fit."
        ),
    )
    risk_allele_frequency: float | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        ge=0,
        le=1,
        description=(
            "Frequency of the effect allele in the study's sample. The source writes 'NR' for not "
            "reported, which is an ABSENCE and arrives here as null — distinct from a reported 0."
        ),
    )

    # ── the evidence ──
    p_value: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description="Raw p-value string, verbatim, mirroring `StudyRow.p_value`.",
    )
    p_value_num: float | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        gt=0,
        le=1,
        description=(
            "The queryable p-value, mirroring `StudyRow.p_value_num`. **The Catalog's own "
            "mantissa/exponent pair is deliberately not carried**, and the recorded 0.5 rejection has "
            "two halves of which only one still applies: 'a cost every author pays' does not transfer "
            "to a machine-written table, but 'a catalogue-of-millions problem rather than a "
            "curated-module one' does, and a module cites tens of associations, not millions."
        ),
    )
    trait: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The reported trait in the Catalog's words. Descriptive — it is re-worded between "
            "releases for an unchanged ontology term, so `trait_efo_id` is the fact and this is what "
            "makes the row readable."
        ),
    )
    trait_efo_id: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description="EFO trait id(s) — the join back to `VariantRow.trait_efo_id`.",
    )
    pmid: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description="PubMed id of the publication, free-form under the same grammar as `StudyRow.pmid`.",
    )
    doi: str | None = Field(
        json_schema_extra=since("0.8.0"),
        default=None,
        description=(
            "Digital Object Identifier of the publication, kept verbatim. Mandatory when `pmid` is "
            "`NONE` (a work PubMed does not index, RM336) — the pmid/doi pair rule every citing table "
            "obeys. The Catalog pass fills `pmid` from the study's `publicationInfo.pubmedId` and does "
            "not fill this column. Inside `GWAS_FACT_FIELDS`, as `pmid` is: "
            "which paper is part of what the source said, and an unset cell is dropped from the hash."
        ),
    )
    study_accession: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description="The Catalog's study accession, e.g. 'GCST001234'.",
    )
    ancestry: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The study population, free text as the Catalog records it ('European', 'East Asian', "
            "'Hispanic or Latin American'). Free rather than a vocabulary because it is prose there "
            "and closing it would make a future release unloadable; and NOT merged with "
            "`PgsRow.training_ancestry`, which is a 1000G superpopulation code list — `vocab.py` "
            "forbids collapsing two ancestry vocabularies into one."
        ),
    )
    dataset: str = Field(
        json_schema_extra=since("0.6.0"),
        description=(
            "Which Catalog release this row came from, e.g. 'gwas_catalog_2026-08-01'. A FACT: the "
            "Catalog re-curates, and an association whose effect size moved is a different fact."
        ),
    )

    # ── fine-mapping (RM239, filled by `opentargets enrich`, a second writer of this table) ──
    posterior_probability: float | None = Field(
        default=None,
        ge=0,
        le=1,
        json_schema_extra=since("0.8.0"),
        description=(
            "The variant's posterior inclusion probability in this study's fine-mapped credible set, "
            "verbatim from Open Targets' `credible_set.locus[].posteriorProbability`. Means nothing "
            "without `fine_mapping_method`, which is why the two are filled together. **Null is never "
            "zero**: it is left empty when the study has no credible set in the release, when the "
            "variant is not in the study's 95% set, and when the variant sits in several of the "
            "study's sets with different posteriors; the filling pass counts each case. The release "
            "it came from is the `opentargets` row of `sources.csv`, not this row's `dataset`."
        ),
    )
    fine_mapping_method: str | None = Field(
        default=None,
        json_schema_extra=since("0.8.0"),
        description=(
            "The method that produced `posterior_probability`, verbatim as the source spells it "
            "(`SuSiE-inf`, `SuSie`, `PICS` in Open Targets 26.09, the second's casing the source's "
            "own). Open, because the methods change between releases. No credible-set level beside "
            "it: the source publishes the 95% set only, so a level column would have no case."
        ),
    )

    # ── provenance (EXCLUDED from gwas_effect_signature) ──
    source: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The licensed data source: gwas_catalog|manual|reversed (open). Joins "
            "`sources.csv.source`. Names the SOURCE, never the route."
        ),
    )
    status: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("resolution_status", VALID_RESOLUTION_STATUS), **since("0.6.0")},
        description=(
            "Outcome: resolved|not_found|ambiguous. `not_found` is a FACT — the Catalog was consulted "
            "and reports no association for this variant — and differs from a variant never queried, "
            "which has no row at all."
        ),
    )
    fetched_at: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "ISO-8601 UTC timestamp, second resolution. Canonicalized on load; records when this row "
            "was written by a pass, not when the Catalog published anything — that is `dataset`."
        ),
    )

    @field_validator("association_id")
    @classmethod
    def _check_association_id(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("association_id must not be empty — it is this row's identity")
        return v

    @field_validator("pmid")
    @classmethod
    def _validate_pmid(cls, v: str | None) -> str | None:
        # The description always promised `StudyRow.pmid`'s grammar and nothing enforced it, so a DOI
        # written here would have parsed as five or six PubMed ids like anywhere else (RM336). Optional,
        # as on the other non-study citing rows.
        return validate_pmid_cell(v, "pmid", required=False)

    @field_validator("variant_key")
    @classmethod
    def _check_variant_key(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("variant_key must not be empty")
        return v

    @field_validator("dataset")
    @classmethod
    def _check_dataset(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("dataset must name the Catalog release this row came from")
        return v

    @field_validator("effect_direction")
    @classmethod
    def _check_effect_direction(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_EFFECT_DIRECTIONS, "effect_direction")

    @field_validator("status")
    @classmethod
    def _check_status(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_RESOLUTION_STATUS, "status")

    @field_validator("effect_size", "standard_error", "risk_allele_frequency", "posterior_probability")
    @classmethod
    def _check_finite(cls, v: float | None, info: ValidationInfo[object]) -> float | None:
        # `info.field_name`, not a hardcoded name: registered for two fields, this reported
        # "effect_size must be a finite number" for an infinite `standard_error` and sent the author
        # to the wrong column (RM96). `gene_metrics._check_finite` passes `info.field_name` across
        # nine fields, so the correct idiom was one file over.
        return canonical_double(v, info.field_name or "effect_size")

    @field_validator("fetched_at", mode="before")
    @classmethod
    def _canonical_fetched_at(cls, v: object) -> str | None:
        """One spelling, enforced on load — see `normalize.normalize_utc_timestamp`."""
        return normalize_utc_timestamp(v)


_SUMMARY_RELEASE = since("0.14.0")


class GwasSummaryStatRow(BaseModel):
    """One harmonised test, including null results for which there is no curated association.

    An rsID can cover several allele pairs. Their order matters too, since swapping the pair
    changes the meaning of the estimate and the frequency. Keep the study's allele spelling on disk.
    The rsID is stored in its one canonical spelling, and a pair naming one allele twice is refused.

    A `BaseModel`, not an `AuthoredModel`, for `GwasEffectRow`'s reason: a machine-written fact row
    has no author to guard against a reserved or template cell. It reuses the shared rsID check
    (`vocab.validate_rsid`) without the authored base.
    """

    model_config = ConfigDict(extra="forbid")
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = (
        "study_accession",
        "variant_key",
        "effect_allele",
        "other_allele",
    )

    study_accession: str = Field(
        json_schema_extra=_SUMMARY_RELEASE,
        pattern=r"^GCST[0-9]+$",
        description="GWAS Catalog study accession. Leading zeros are part of the accession.",
    )
    variant_key: str = Field(
        json_schema_extra=_SUMMARY_RELEASE, description="The module variant's key before expansion."
    )
    rsid: str | None = Field(
        default=None,
        json_schema_extra=_SUMMARY_RELEASE,
        description="The study file's dbSNP identifier, if stated. Stored lower-cased (`RS7412` is `rs7412`).",
    )
    effect_allele: str = Field(
        json_schema_extra={**_SUMMARY_RELEASE, **CASE_INSENSITIVE_ALLELE},
        description="Allele the harmonised file measures the effect against.",
    )
    other_allele: str = Field(
        json_schema_extra={**_SUMMARY_RELEASE, **CASE_INSENSITIVE_ALLELE},
        description="The comparison allele in the harmonised file.",
    )
    beta: float | None = Field(
        default=None,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Signed coefficient on this study's scale.",
    )
    odds_ratio: float | None = Field(
        default=None,
        ge=0,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Odds ratio for the effect allele.",
    )
    standard_error: float | None = Field(
        default=None,
        ge=0,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Standard error reported for this test.",
    )
    effect_allele_frequency: float | None = Field(
        default=None,
        ge=0,
        le=1,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Frequency of the stated effect allele in the study sample.",
    )
    p_value: str | None = Field(
        default=None,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Verbatim p-value, kept even on underflow.",
    )
    p_value_num: float | None = Field(
        default=None,
        gt=0,
        le=1,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Queryable p-value. Leave empty when the reported value underflows to zero.",
    )
    hm_code: int | None = Field(
        default=None,
        ge=-(2**63),
        le=2**63 - 1,
        json_schema_extra=_SUMMARY_RELEASE,
        description="Catalog harmonisation code, including evidence of a flip.",
    )
    source: str = Field(
        json_schema_extra=_SUMMARY_RELEASE,
        description="Source naming this study's licence row in sources.csv.",
    )

    @field_validator("study_accession", mode="before")
    @classmethod
    def _accession(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("effect_allele", "other_allele")
    @classmethod
    def _allele(cls, value: str) -> str:
        value = value.strip()
        validate_allele(value)
        return value

    @field_validator("rsid")
    @classmethod
    def _rsid(cls, value: str | None) -> str | None:
        # The rsID is inside the fact hash, so `RS7412` and `rs7412` must be one cell, not two signatures
        # (`@anything-keyed-is-normalized`). Folded by the key's own rule, then held to the grammar every
        # other rsID column is: a value that is not an rsID in any case is refused, never kept as written.
        if value is None:
            return None
        return validate_rsid(str(key_rsid(value)))

    @model_validator(mode="after")
    def _two_alleles(self) -> "GwasSummaryStatRow":
        # Compared as the key compares them, so `A`/`a` is one allele named twice: a test of nothing.
        if cell_key(type(self), "effect_allele", self.effect_allele) == cell_key(
            type(self), "other_allele", self.other_allele
        ):
            raise ValueError(
                f"effect_allele and other_allele are one allele ({self.effect_allele!r}, "
                f"{self.other_allele!r}): a test needs two"
            )
        return self

    @field_validator("variant_key", "source")
    @classmethod
    def _nonempty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("a non-empty value is required")
        return value.strip()

    @field_validator("beta", "odds_ratio", "standard_error", "effect_allele_frequency", "p_value_num")
    @classmethod
    def _number(cls, value: float | None, info: ValidationInfo[object]) -> float | None:
        # Reverse renders integral floats as integers, so both signs of zero must start alike.
        return canonical_double(value, info.field_name or "statistic")

    def _canonical_fact(self) -> "GwasSummaryStatRow":
        """Compare and hash the same key spellings, leaving the stored row intact."""
        return self.model_copy(
            update={name: cell_key(type(self), name, getattr(self, name)) for name in self._KEY_FIELDS}
        )


#: The study reports the rsID and harmonisation code. Only the licence link, `source`, is outside.
GWAS_SUMMARY_STAT_FACT_FIELDS: tuple[str, ...] = (
    "study_accession",
    "variant_key",
    "rsid",
    "effect_allele",
    "other_allele",
    "beta",
    "odds_ratio",
    "standard_error",
    "effect_allele_frequency",
    "p_value",
    "p_value_num",
    "hm_code",
)
