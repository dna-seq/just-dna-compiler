"""
Polygenic score declaration (0.4 — see docs/CHANGELOG.md).

`pgs.csv` is a **manifest of PGS Catalog IDs, not authored weights** — just-prs resolves a `PGSxxxxxx`
id to a harmonized scoring file itself and scores each id independently, so per-PGS weights would be
dead data. It is therefore a *declared interface* (like `GenePanelSpec`), **not** a `measure→phenotype`
binning table: a PRS yields a Z/percentile *within a matched reference distribution*, which the
format does not bin.

The one-way-door fields (consumer round-2 Q8) are pinned here from day one so a
consumer can refuse or caveat an out-of-ancestry application instead of silently miscalibrating:
- `training_ancestry` — the superpopulation(s) the score was developed and evaluated in (the PGS
  Catalog's `dev` and `eval` samples; required floor), plus an optional free-form `training_cohort`
  for the sub-superpop precision superpop codes can't express (a Northwest-EUR-trained score applied
  to a Finnish/Ashkenazi sample).
- `match_rate_floor` — the author-set floor (a > ~20% variant mismatch invalidates the score). Only
  the *floor* lives here: the *observed* per-sample match rate is a **measurement**, so by the
  data-agnostic north star (CLAUDE.md) it is consumer/runtime-side and must NOT live in the module.
- `research_tier` — pins as *data* that a PRS is a within-reference Z/percentile, never an
  ancestry-calibrated absolute risk; `|Z| >= 2.5` in a healthy proband is a population-stratification
  signal, not a disease prediction.

Data-agnostic (design north star — see CLAUDE.md): this declares *which* scores a module curates and
how to caveat them; no sample, genotype, or computed score lives here.
"""

import hashlib
import json
import re
from collections.abc import Iterable, Iterator, Sequence
from functools import lru_cache
from itertools import pairwise
from types import GenericAlias
from typing import Annotated, ClassVar

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

from just_dna_format.base import (
    CASE_INSENSITIVE_ALLELE,
    AuthoredModel,
    Companion,
    case_insensitive_allele_fields,
    since,
    vocabulary,
)
from just_dna_format.findings import CodedRefusal
from just_dna_format.keys import _render_int, _render_number, _render_rsid, cell_key, render, row_key
from just_dna_format.scoring import validate_unit_double
from just_dna_format.spelling import ChromCell
from just_dna_format.vocab import (
    MULTI_SEP,
    VALID_SUPERPOPULATIONS,
    canonical_double,
    check_vocab,
    validate_allele,
    validate_finite,
)

PGS_ID_PATTERN: re.Pattern[str] = re.compile(r"^PGS\d+$")
# 1000G superpopulation codes + `multi` for multi-ancestry scores (closed-validated, additive). Derived
# from `vocab.VALID_SUPERPOPULATIONS` since 0.8 (RM328), which `StudyRow.ancestry` binds: one list of five
# codes, so a sixth superpopulation reaches both tables at once.
VALID_TRAINING_ANCESTRY: frozenset[str] = VALID_SUPERPOPULATIONS | {"multi"}

#: The fingerprint algorithms a `scoring_digest` may name, closed (P6). `jdf1` is the format's own
#: logical fingerprint of a bound Catalog score's terms as the enricher materializes them (amends D14:
#: just-prs's `scoring_fingerprint` is never called in its production path). Another algorithm, just-prs's
#: once it publishes one, joins as a member: an addition, never a rename.
VALID_SCORING_DIGEST_ALGORITHMS: frozenset[str] = frozenset({"jdf1"})

_SCORING_DIGEST = re.compile(r"([a-z]+[1-9][0-9]*):([0-9a-f]{64})")
# Whether the score is usable only as a research-frame Z/percentile or is ancestry-calibrated.
VALID_RESEARCH_TIERS: frozenset[str] = frozenset({"research_only", "calibrated"})


class PgsRow(AuthoredModel):
    """One curated PGS Catalog entry. Inherits `AuthoredModel` (reserved-namespace guard, which keeps
    the namespace closed, + the shared `trait_efo_id` validator)."""

    HAPLOTYPE_NAME_COLUMNS: ClassVar[tuple[str, ...]] = ()

    #: What makes two rows the same row. `trait_efo_id` is in it so a pleiotropic score — the same
    #: PGS reported against two traits — is not a false duplicate. Declared here so the compiler
    #: derives its dupe key from one place and `hints.key_fields` can name the columns (S48).
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("pgs_id", "trait_efo_id")

    _PAIRED_FIELDS: ClassVar[tuple[Companion, ...]] = (
        Companion("scoring_digest", ("model",), "name the local model bound to this Catalog file"),
    )

    pgs_id: str = Field(json_schema_extra=since("0.4.0"), description="PGS Catalog id, e.g. PGS000135")
    trait_efo_id: str | None = Field(
        json_schema_extra=since("0.4.0"),
        default=None,
        description="EFO/MONDO/OBA/HP trait ontology id(s) — joins with variant modules",
    )
    note: str | None = Field(json_schema_extra=since("0.4.0"), default=None, description="Free-text note")
    group: str | None = Field(
        json_schema_extra=since("0.4.0"), default=None, description="Grouping label within the module"
    )
    training_ancestry: list[str] | None = Field(
        default=None,
        # NOT `vocab.RECOMMENDED_ANCESTRY_GROUPS` — these are 1000G superpopulation codes and that is
        # a gnomAD population list. `vocab.py` forbids merging them; keying the marker by vocabulary
        # *name* rather than by field name is what keeps two ancestry lists from collapsing into one.
        json_schema_extra={**vocabulary("training_ancestry", VALID_TRAINING_ANCESTRY), **since("0.4.0")},
        description=(
            "Superpopulation(s) the score was developed and evaluated in: the PGS Catalog's development "
            "and evaluation samples, not the discovery GWAS behind its weights (1000G superpop codes; "
            "multi-valued)"
        ),
    )
    training_cohort: str | None = Field(
        json_schema_extra=since("0.4.0"),
        default=None,
        description="Optional free-form sub-superpop cohort, e.g. 'FIN', 'Ashkenazi', 'UK Biobank NW-EUR'",
    )
    match_rate_floor: float | None = Field(
        json_schema_extra=since("0.4.0"),
        default=None,
        description=(
            "Author-set variant-match floor in [0,1]; a score computed below it is invalid. Only the "
            "floor lives in-module — the observed per-sample match rate is a measurement (consumer-side). "
            "Deprecated in 0.12 in favour of weight_coverage_floor, which applies where both are set, and removed at 1.0."
        ),
    )
    research_tier: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("research_tier", VALID_RESEARCH_TIERS), **since("0.4.0")},
        description=(
            "Calibration frame, not a licence term (VALID_RESEARCH_TIERS): `research_only` is a "
            "within-reference Z/percentile, `calibrated` is ancestry-calibrated absolute risk. "
            "Reaches no compile gate — a score whose Catalog record restricts use needs a "
            "licensing.csv row, which is the only thing the gate reads."
        ),
    )

    model: str | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        pattern=r"\S",
        description="Local model handle bound to this PGS Catalog score.",
    )
    scoring_digest: str | None = Field(
        default=None,
        json_schema_extra={
            **since("0.12.0"),
            **vocabulary("scoring_digest_algorithm", VALID_SCORING_DIGEST_ALGORITHMS),
        },
        description="Fingerprint of the bound Catalog score's terms, written <algorithm>:<64 lowercase hex>. "
        "The algorithm is named in the prefix; jdf1, the format's own logical fingerprint of the terms "
        "as the enricher materializes them, is the one 0.12 defines.",
    )
    weight_coverage_floor: float | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="Minimum matched share of total absolute model weight, excluding the constant. Empty means 1.0.",
    )

    _floor = field_validator("weight_coverage_floor")(validate_unit_double)

    @field_validator("scoring_digest")
    @classmethod
    def _validate_scoring_digest(cls, value: str | None) -> str | None:
        if value is None:
            return value
        known = ", ".join(sorted(VALID_SCORING_DIGEST_ALGORITHMS))
        match = _SCORING_DIGEST.fullmatch(value)
        if match is not None:
            if match.group(1) in VALID_SCORING_DIGEST_ALGORITHMS:
                return value
            # `v1:` was just-prs's fingerprint version, which this field once named; it is not ours.
            raise ValueError(
                f"scoring_digest names algorithm {match.group(1)!r}; the known algorithms are {known}"
            )
        if re.fullmatch(r"[0-9A-Fa-f]{64}", value):
            raise ValueError(
                f"prefix the 64 hex digits with the algorithm that made them ({known}), e.g. jdf1:"
            )
        raise ValueError(
            f"scoring_digest must have the form <algorithm>:<64 lowercase hex>, the algorithm must be one of {known}"
        )

    @field_validator("pgs_id")
    @classmethod
    def _validate_pgs_id(cls, v: str) -> str:
        if not PGS_ID_PATTERN.match(v):
            raise ValueError(f"pgs_id must match PGS<digits>, e.g. PGS000135, got: {v!r}")
        return v

    @field_validator("training_ancestry", mode="before")
    @classmethod
    def _split_ancestry(cls, v: object) -> object:
        # A CSV cell arrives as a string; split it into a list (programmatic use may pass a list).
        if isinstance(v, str):
            toks = [t.strip() for t in MULTI_SEP.split(v) if t.strip()]
            return toks or None
        return v

    @field_validator("training_ancestry")
    @classmethod
    def _validate_ancestry(cls, v: list[str] | None) -> list[str] | None:
        # Rebuilt from `check_vocab`'s returns rather than validated and discarded (RM95). The list
        # case is the sharpest of the three: canonicalizing per element and then returning the
        # original list means a `-`/`_` slip in a multi-valued cell survives into the stored row,
        # inside `content_signature`. Latent today only because no member of
        # `VALID_TRAINING_ANCESTRY` contains a separator.
        if v is None:
            return v
        return [check_vocab(tok, VALID_TRAINING_ANCESTRY, "training_ancestry") or tok for tok in v]

    @field_validator("match_rate_floor")
    @classmethod
    def _validate_match_rate_floor(cls, v: float | None) -> float | None:
        validate_finite(v, "match_rate_floor")
        if v is not None and not (0.0 <= v <= 1.0):
            raise ValueError(f"match_rate_floor must be within [0, 1], got {v}")
        return v

    @field_validator("research_tier")
    @classmethod
    def _validate_research_tier(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_RESEARCH_TIERS, "research_tier")


_CATALOG_RELEASE = since("0.12.0")


class CatalogScoreTermRow(BaseModel):
    """One term read from a harmonized PGS Catalog file for the module's build."""

    model_config = ConfigDict(extra="forbid")
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = (
        "pgs_id",
        "source_build",
        "chrom",
        "start",
        "rsid",
        "effect_allele",
    )

    pgs_id: str = Field(
        pattern=PGS_ID_PATTERN,
        json_schema_extra=_CATALOG_RELEASE,
        description="PGS Catalog score identifier.",
    )
    rsid: str | None = Field(
        default=None,
        pattern=r"(?i)^rs\d+$",
        json_schema_extra=_CATALOG_RELEASE,
        description="dbSNP identifier when stated.",
    )
    chrom: ChromCell = Field(
        default=None,
        json_schema_extra=_CATALOG_RELEASE,
        description="Chromosome of the harmonized placement.",
    )
    start: int | None = Field(
        default=None, ge=0, json_schema_extra=_CATALOG_RELEASE, description="One-based harmonized position."
    )
    effect_allele: str = Field(
        json_schema_extra={**_CATALOG_RELEASE, **CASE_INSENSITIVE_ALLELE},
        description="Allele whose copies the published weight counts.",
    )
    other_allele: str | None = Field(
        default=None,
        json_schema_extra={**_CATALOG_RELEASE, **CASE_INSENSITIVE_ALLELE},
        description="Other allele reported by the Catalog.",
    )
    coefficient: float = Field(
        json_schema_extra=_CATALOG_RELEASE, description="Published additive weight, including zero."
    )
    effect_allele_frequency: float | None = Field(
        default=None,
        json_schema_extra=_CATALOG_RELEASE,
        description="Frequency of the counted allele in the training cohort, when stated.",
    )
    source_build: str = Field(
        pattern=r"\S",
        json_schema_extra=_CATALOG_RELEASE,
        description="Genome assembly of the harmonized file.",
    )
    source: str = Field(
        json_schema_extra=_CATALOG_RELEASE,
        description="Licensed source name, pgs_catalog: followed by the score identifier.",
    )

    weight_type: str | None = Field(
        default=None, json_schema_extra=_CATALOG_RELEASE, description="Weight type in the score file header."
    )
    hm_match_pos: bool | None = Field(
        default=None,
        json_schema_extra=_CATALOG_RELEASE,
        description="Whether the reported and harmonized positions match, when stated.",
    )

    _frequency = field_validator("effect_allele_frequency")(validate_unit_double)

    @field_validator("effect_allele", "other_allele")
    @classmethod
    def _allele(cls, value: str | None) -> str | None:
        return validate_allele(value)

    @field_validator("coefficient")
    @classmethod
    def _weight(cls, value: float) -> float | None:
        return canonical_double(value, "coefficient")

    @model_validator(mode="after")
    def _catalog_locus(self) -> "CatalogScoreTermRow":
        if self.source != f"pgs_catalog:{self.pgs_id}":
            raise ValueError(f"source must be pgs_catalog:{self.pgs_id}")
        _require_locus(self.chrom, self.start, self.rsid)
        return self


def _require_locus(chrom: str | None, start: int | str | None, rsid: str | None) -> None:
    if (chrom is None) != (start is None) or (chrom is None and rsid is None):
        raise ValueError("a Catalog term needs chrom and start together, or an rsid for an unplaced term")


#: The licensed `source` is provenance, outside this fact signature.
CATALOG_SCORE_TERM_FACT_FIELDS: tuple[str, ...] = (
    "pgs_id",
    "source_build",
    "rsid",
    "chrom",
    "start",
    "effect_allele",
    "other_allele",
    "coefficient",
    "effect_allele_frequency",
    "weight_type",
    "hm_match_pos",
)

# Frozen wire order for the author's pin. A future fact column cannot change a jdf1 fingerprint.
_JDF1_FIELDS = ("rsid", "chrom", "start", "effect_allele", "other_allele", "coefficient")


def scoring_digest(rows: Sequence[CatalogScoreTermRow]) -> str:
    """Fingerprint one score on one build. The positions make this build-specific.

    SHA-256 over compact UTF-8 JSON of lexicographically sorted arrays of six canonical strings.
    Empty cells occupy their slot. The build label, frequencies and provenance are outside the pin.
    """
    _require_one_score((r.pgs_id, r.source_build) for r in rows)
    return _jdf1(tuple(render(part) for part in row_key(row, _JDF1_FIELDS)) for row in rows)


def _require_one_score(scores: Iterable[tuple[str, str]]) -> tuple[str, str]:
    distinct = set(scores)
    if len(distinct) != 1:
        raise ValueError("scoring_digest requires terms of one pgs_id and one source_build")
    return distinct.pop()


def _jdf1(canonical: Iterable[tuple[str, ...]]) -> str:
    terms = sorted(canonical)
    for first, second in pairwise(terms):
        if first == second:
            raise CodedRefusal("catalog_terms_repeated", f"repeated canonical Catalog term {first!r}")
    payload = json.dumps(terms, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "jdf1:" + hashlib.sha256(payload).hexdigest()


def _jdf1_column(name: str, values: Sequence[object]) -> Iterator[str]:
    # Rebuild once per column, including the field's constraints and ChromCell's input fold.
    # The two decorator validators live on the row class, outside the annotation, so they join it here:
    # run after the adapter, their refusal was a plain ValueError where a row's is a ValidationError (RM733).
    annotation = CatalogScoreTermRow.model_fields[name].rebuild_annotation()
    allele = name in case_insensitive_allele_fields(CatalogScoreTermRow)
    if name == "coefficient":
        annotation = Annotated[annotation, AfterValidator(CatalogScoreTermRow._weight)]
    elif allele:
        annotation = Annotated[annotation, AfterValidator(CatalogScoreTermRow._allele)]

    # Render inside the list adapter so only the final strings occupy a list. Stop at the first
    # bad cell as before, even when a whole column is malformed.
    writer = {
        "start": AfterValidator(_render_int),
        "coefficient": AfterValidator(_render_number),
        "rsid": AfterValidator(_render_rsid),
    }.get(name)
    if writer is not None:
        annotation = Annotated[annotation, writer]
        annotation = Annotated[GenericAlias(list, annotation), Field(fail_fast=True)]
        batch: TypeAdapter[list[str]] = TypeAdapter(annotation)
        return iter(batch.validate_python(values if isinstance(values, list) else iter(values)))

    field: TypeAdapter[str | int | float | None] = TypeAdapter(annotation)

    def canonical(raw: object) -> str:
        return render(cell_key(CatalogScoreTermRow, name, field.validate_python(raw)))

    # A score repeats a handful of contigs and alleles millions of times. Keep only a bounded
    # dictionary per such column, local to this call. Positions and rsIDs are mostly distinct.
    if allele or name == "chrom":
        return map(lru_cache(maxsize=256, typed=True)(canonical), values)
    return map(canonical, values)


def scoring_digest_columns(
    *,
    pgs_id: Sequence[str],
    source_build: Sequence[str],
    rsid: Sequence[str | None],
    chrom: Sequence[str | None],
    start: Sequence[int | str | None],
    effect_allele: Sequence[str],
    other_allele: Sequence[str | None],
    coefficient: Sequence[float | str],
) -> str:
    """Return the same jdf1 pin as scoring_digest without constructing a model per term.

    Supply aligned Python columns, using None for missing cells. The score and build columns
    establish the scope of the call and never enter the six strings hashed for each term.
    """
    columns: dict[str, Sequence[object]] = {
        "rsid": rsid,
        "chrom": chrom,
        "start": start,
        "effect_allele": effect_allele,
        "other_allele": other_allele,
        "coefficient": coefficient,
    }
    if any(len(column) != len(pgs_id) for column in (source_build, *columns.values())):
        raise ValueError("scoring_digest_columns requires columns of the same length")
    score, build = _require_one_score(zip(pgs_id, source_build, strict=True))
    for name, value in (("pgs_id", score), ("source_build", build)):
        TypeAdapter(CatalogScoreTermRow.model_fields[name].rebuild_annotation()).validate_python(value)
    try:
        for contig, position, identifier in zip(chrom, start, rsid, strict=True):
            _require_locus(contig, position, identifier)
    except ValueError as exc:
        # The row model's own check, so refused with the row's type (RM733).
        raise ValidationError.from_exception_data(
            CatalogScoreTermRow.__name__,
            [{"type": "value_error", "loc": (), "input": None, "ctx": {"error": exc}}],
        ) from exc
    canonical = (_jdf1_column(name, columns[name]) for name in _JDF1_FIELDS)
    return _jdf1(zip(*canonical, strict=True))
