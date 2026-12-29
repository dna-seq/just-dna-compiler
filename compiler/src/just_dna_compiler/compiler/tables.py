"""The table registry: which CSV kinds a module may author, their dedup keys, the parquet roster,
the authored/derived input files, and the model-driven helpers that turn rows into polars frames and back
into CSV cells.
"""

import csv
import functools
import types
from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Protocol, Union, get_args, get_origin, runtime_checkable

import polars as pl
from just_dna_format.alleles import split_genotype
from just_dna_format.ancestry_panel import (
    AncestryAxisRow,
    AncestryGroupRow,
    AncestryLoadingRow,
    AncestryMarkerRow,
    AncestryParameterRow,
    AncestryPersonRow,
)
from just_dna_format.assertions import ClinicalAssertionRow
from just_dna_format.base import (
    IDENTITY_FIELDS,
    AuthoredModel,
    ConclusionRegisters,
    authored_field_names,
    derive_variant_key,
    field_first_seen,
)
from just_dna_format.binning import ActivityPhenotypeRow, CopyNumberRow, HeteroplasmyRow, RepeatAlleleRow
from just_dna_format.concordance import ClinSigAuthorityCallRow, ClinSigConcordanceRow
from just_dna_format.consequences import ConsequenceRow
from just_dna_format.expression import ExpressionEffectRow
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.frequency import FrequencyRow
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.gene_validity import GeneValidityRow
from just_dna_format.gwas import GwasEffectRow, GwasSummaryStatRow
from just_dna_format.integrity import newline_normalized_file_entries
from just_dna_format.keys import RowKey, row_key
from just_dna_format.layout import VERIFICATION_JSON, SidecarCollision, deprecation_notice, resolve_sidecar
from just_dna_format.ld_pairs import LdPairRow
from just_dna_format.literature import LiteratureRow
from just_dna_format.locus_genes import ColocalisationRow, LocusToGeneRow
from just_dna_format.manifest import FileEntry
from just_dna_format.meta import MetaRow
from just_dna_format.model_organisms import ModelOrganismRow
from just_dna_format.overrides import OverrideRow, overlay_coherence_errors
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow
from just_dna_format.pgx import (
    AlleleFunctionRow,
    DiplotypeRow,
    HaplotypeOpenPositionRow,
    HaplotypeRow,
    PharmVariantRow,
)
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.sources import SourceRow
from just_dna_format.spelling import comparison_key
from just_dna_format.sv_extents import SvExtentRow
from just_dna_format.trait_facts import ConditionFactRow, HeritabilityRow
from pydantic import BaseModel

# Genotype allele separators: `/` (unphased), `|` (phased). See ROADMAP 0.3 item 5b. The split
# discards the `|` vs `/` distinction; phase itself is preserved separately via the `phased` column
# (materialized in `_build_weights`, re-emitted in `reverse_module`), so the round-trip is lossless —
# see docs/COMPILER.md and CONSTITUTION Principle 7.
#
# **Imported, not re-implemented (S30).** This was a private copy here, which left every consumer of
# `weights.parquet` re-deriving the rule from prose — and one of them got it wrong twice, in opposite
# directions, with nothing failing either time to say which was right. One function serving writer and
# reader is the `clinvar_dataset_label` rule: two that agree today do not fail when they drift, they
# just stop matching. The alias keeps this module's call sites reading as they did.
_split_genotype = split_genotype


# ACMG's BA1 default: an allele above 5% in a general population is stand-alone evidence of benign
# impact. PUBLIC and overridable (`compile_module(ba1_threshold=…)`) because the honest cutoff is
# disease-specific — a common recessive carrier allele lives above it legitimately — which is also why
# the finding it drives is a warning in both modes. See `_check_ba1_lint`.
BA1_ALLELE_FREQUENCY_THRESHOLD: float = 0.05


_MARKERS_CSV = "ancestry_markers.csv"
_GROUPS_CSV = "ancestry_groups.csv"
_PARAMETERS_CSV = "ancestry_parameters.csv"
_LOADINGS_CSV = "ancestry_loadings.csv"
_AXES_CSV = "ancestry_axes.csv"
_PEOPLE_CSV = "ancestry_people.csv"

# Each file on the left needs at least one on the right. Group equal requirements so
# that two tables needing the same missing partner give one finding.
_PANEL_NEEDS = (
    ((_MARKERS_CSV, _PEOPLE_CSV), (_GROUPS_CSV,)),
    ((_AXES_CSV, _PEOPLE_CSV), (_LOADINGS_CSV,)),
    ((_LOADINGS_CSV,), (_AXES_CSV,)),
    ((_GROUPS_CSV, _LOADINGS_CSV), (_PEOPLE_CSV, _MARKERS_CSV)),
    ((_PARAMETERS_CSV,), (_MARKERS_CSV, _LOADINGS_CSV)),
)


_PANEL_FILES = tuple(dict.fromkeys(name for users, _ in _PANEL_NEEDS for name in users))


def _partner_message(users: tuple[str, ...], options: tuple[str, ...]) -> str:
    verb = "needs" if len(users) == 1 else "need"
    return f"{' and '.join(users)} {verb} {' or '.join(options)}."


def _missing_partners(present: set[str]) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
    return [
        (tuple(name for name in users if name in present), options)
        for users, options in _PANEL_NEEDS
        if not present.isdisjoint(users) and present.isdisjoint(options)
    ]


#: The 0.4 table kinds (RM1): (authored CSV, compiled parquet, row model). Each is optional — a module
#: includes only the kinds it uses (RM2 composition). `file_entries`/`build_artifact` skip absent files,
#: so listing every kind in the file tuples below hashes exactly those a module actually has.
TABLE_KINDS: tuple[tuple[str, str, type[AuthoredModel]], ...] = (
    ("activity_phenotype.csv", "activity_phenotype.parquet", ActivityPhenotypeRow),
    ("copynumbers.csv", "copynumbers.parquet", CopyNumberRow),
    ("repeat_alleles.csv", "repeat_alleles.parquet", RepeatAlleleRow),
    ("heteroplasmy.csv", "heteroplasmy.parquet", HeteroplasmyRow),
    ("haplotypes.csv", "haplotypes.parquet", HaplotypeRow),
    ("allele_function.csv", "allele_function.parquet", AlleleFunctionRow),
    ("diplotypes.csv", "diplotypes.parquet", DiplotypeRow),
    ("pgs.csv", "pgs.parquet", PgsRow),
    ("pharm_variants.csv", "pharm_variants.parquet", PharmVariantRow),
    ("model_terms.csv", "model_terms.parquet", ModelTermRow),
    # RM669 (0.14): the positions a haplotype leaves open, beside `haplotypes.csv`. A table kind because it
    # is part of a haplotype's definition, matched against a genome like the junction rows, and so filled
    # by position and reversed like them. Last, so the listing order of every older module is unchanged.
    ("haplotype_open_positions.csv", "haplotype_open_positions.parquet", HaplotypeOpenPositionRow),
    (_MARKERS_CSV, "ancestry_markers.parquet", AncestryMarkerRow),
    (_LOADINGS_CSV, "ancestry_loadings.parquet", AncestryLoadingRow),
)

# The published just-dna-enricher 0.12.x imports this old private spelling from this module, and its floors carry no
# cap, so a host that raises this package first must still import it (0.13 review round 1, C1). Remove it at the
# next major.
_TABLE_KINDS = TABLE_KINDS


_TABLE_KIND_CSVS: tuple[str, ...] = tuple(csv for csv, _, _ in TABLE_KINDS)


#: The authored overlay (RM124). A **third category**, registered nowhere else on purpose.
#:
#: Not a `TABLE_KINDS` entry: those are the module's own annotation tables, so one of them satisfies
#: the "a module must carry at least one recognized table" check and each is a `LEAD_PARQUETS` member
#: the reference consumer's discovery probes on. A directory carrying only corrections is not a
#: module, and an overlay states nothing about a genotype.
#:
#: Not a `_FACT_TABLES` entry either, and so **not** in `_DERIVED_FILES`: those are machine-produced,
#: fact-hashed and byte-hashed into `manifest.derived`. Every row of this one is written by a human,
#: which is what puts it in `_INPUT_FILES` (raw-byte hashed into `manifest.inputs`, and so inside the
#: verification binding — editing a correction un-closes a module, correctly) and inside
#: `content_signature`.
#:
#: It carries a parquet regardless, and that is forced rather than chosen: `reverse_module` rebuilds a
#: spec from the artifact and has nothing else to read the overlay back from, so without one
#: `compile → reverse → compile` would silently drop every correction and move `content_signature` —
#: Principle 7. The entry sits **last** in `ARTIFACT_PARQUETS`, where a module that carries no overlay
#: keeps the digest it already had.
#: **PUBLIC**, both of them, for the reason `ARTIFACT_PARQUETS` is: a downstream repo rebuilding a
#: spec directory keeps a hand-written mirror of these names, and a name missing from it is a file
#: silently dropped on the next re-publish. `draft.DRAFTABLE` reads the CSV name from here too.
OVERRIDES_CSV: str = "overrides.csv"


OVERRIDES_PARQUET: str = "overrides.parquet"


#: The meta-table (0.8, RM28/RM323/RM324). Authored, so it is input (raw-byte hashed into
#: `manifest.inputs`, inside `content_signature`), and keyed, so it is in `_TABLE_DUPE_KEYS`.
#:
#: **Not a `TABLE_KINDS` entry, on the overlay's argument.** Those are the module's own annotation
#: tables: one of them satisfies "a module must carry at least one recognized table", and each is a
#: `LEAD_PARQUETS` member the reference consumer's discovery probes on. A meta row names rows of those
#: tables and states nothing a genome is matched against by itself, so a directory carrying only
#: `meta.csv` has nothing to select and is not a module, and `meta.parquet` is not a lead table.
#:
#: It compiles to **two** parquets, the `variants.csv` shape: `meta.parquet` (one row per authored row,
#: the selector verbatim for `reverse`, and what it matched) and `meta_resolved.parquet` (one row per
#: single-statement row a one-member meta row reaches, each fact after precedence).
META_CSV: str = "meta.csv"


META_PARQUET: str = "meta.parquet"


META_RESOLVED_PARQUET: str = "meta_resolved.parquet"
META_RULES_PARQUET: str = "meta_rules.parquet"


#: The model-organism evidence table (0.8, RM335). Authored, so it is input (raw-byte hashed into
#: `manifest.inputs`, inside `content_signature`), keyed (`_TABLE_DUPE_KEYS`), and a citation site
#: (`_CITING_TABLE_KINDS`).
#:
#: **Not a `TABLE_KINDS` entry, on the meta-table's argument** (PT2 §5 A6 says "a `TABLE_KINDS`
#: entry"; the registration follows the meta-table's 0.8 precedent instead, and this is why). A table
#: kind satisfies "a module must carry at least one recognized table", is a `LEAD_PARQUETS` member the
#: reference consumer's discovery and the publish gate key on, and feeds `_GENE_BEARING_TABLE_KINDS`,
#: which publishes `manifest.stats.genes`. A model-organism row is annotation only (R-ANIMAL-1): it states
#: what happened to a mouse, never anything a genome is matched against, so a directory carrying only
#: this file is not a module and its genes are not genes the module's findings are about.
#:
#: One parquet, appended last in `ARTIFACT_PARQUETS`, where a module carrying no such file keeps its
#: digest.
MODEL_ORGANISMS_CSV: str = "model_organisms.csv"


MODEL_ORGANISMS_PARQUET: str = "model_organisms.parquet"


#: The pristine Catalog input and its reversible fact parquet.
CATALOG_SCORE_TERMS_CSV = "catalog_score_terms.csv"
#: Compiled base coefficients from the injected Catalog file.
CATALOG_SCORE_TERMS_PARQUET = "catalog_score_terms.parquet"

#: A published distribution describes the scale of a score. It carries no statement matched
#: against a genome, so it contributes authored input and a reversible parquet but cannot lead a module.
SCORE_REFERENCES_CSV = "score_references.csv"
#: Usable published statistics in authored order. Reverse reads these when all rows are usable.
SCORE_REFERENCES_PARQUET = "score_references.parquet"
#: Complete sequence for reverse when some published calibrations are withheld.
AUTHORED_REFERENCES_PARQUET = "authored_score_references.parquet"
#: Independent-loci HWE summaries, computed from the effective terms.
ANALYTIC_REFERENCES_PARQUET = "analytic_score_references.parquet"


#: The structural-variant extent table (0.15, RM688). Authored, so it is input (raw-byte hashed into
#: `manifest.inputs`, inside `content_signature`), and keyed on variant and allele (`_TABLE_DUPE_KEYS`).
#:
#: **Not a `TABLE_KINDS` entry, on the meta-table's argument.** An extent row describes how exactly a
#: `variants.csv` row's structural allele was placed; it states nothing a genome is matched against by
#: itself, so a directory carrying only this file is not a module and its parquet is not a lead table.
#:
#: One parquet, appended last in `ARTIFACT_PARQUETS`, where a module carrying no such file keeps its
#: digest. It carries every authored cell verbatim for `reverse_module`, plus the `variant_key` and the
#: placement of the `variants.csv` row it describes (`sv_extent_checks.sv_extent_frame`).
SV_EXTENTS_CSV: str = "sv_extents.csv"


SV_EXTENTS_PARQUET: str = "sv_extents.parquet"


def _reference_group_errors(rows: Sequence[ScoreReferenceRow]) -> list[str]:
    groups: dict[RowKey, list[ScoreReferenceRow]] = defaultdict(list)
    for row in rows:
        if row.statistic != "auc":
            groups[row_key(row, ("model", "ancestry", "cohort"))].append(row)
    errors: list[str] = []
    for group, members in groups.items():
        label = f"{SCORE_REFERENCES_CSV} (model, ancestry, cohort) {group}"
        statistics = {r.statistic for r in members}
        if ("mean" in statistics) != ("sd" in statistics):
            present = "mean" if "mean" in statistics else "sd"
            errors.append(
                CodedError(
                    "score_reference_mean_sd_unpaired",
                    f"{label}: mean and sd must occur together; only {present} is present.",
                )
            )
        quantiles = sorted((r.level, r.value) for r in members if r.level is not None)
        for (lo, a), (hi, b) in zip(quantiles, quantiles[1:], strict=False):
            if a > b:
                errors.append(
                    CodedError(
                        "score_reference_quantiles_decreasing",
                        f"{label}: quantile value must be non-decreasing; level {lo} gives {a}, "
                        f"level {hi} gives {b}.",
                    )
                )
                break
    return errors


@dataclass(frozen=True)
class NonKindTable[T: AuthoredModel]:
    """One authored table that is deliberately **not** a `TABLE_KINDS` entry (RM357).

    What the three have in common is the category the constants above argue one by one: a human writes
    every row, so the CSV is input (raw-byte hashed into `manifest.inputs`, inside `content_signature`);
    the rows are keyed, so a duplicate is refused through `_TABLE_DUPE_KEYS`; and the table is never a
    lead table, so a directory carrying only it is not a module and none of its parquets is in
    `LEAD_PARQUETS`. Membership here **is** that last statement, so there is no `lead` flag to set, and
    it is also why no `gene` here is a gene the module's findings are about: `manifest.stats.genes` reads
    `variants.csv` and the table kinds, and the enricher's gene scope follows that published set by
    excluding every table registered here. Whether an entry cites is read off its model (`cites`), and
    every entry is draftable (`draft.DRAFTABLE`), so neither is a flag either.

    Every list that names these tables is derived from `AUTHORED_NON_KIND_TABLES` rather than kept by
    hand, and one loader body reads them all (`load.load_authored_table`). Before RM357 each had its own
    copy of the loader and about ten lists named them, and the copy that dropped its rows on a duplicate
    key made a `literature.csv` row cited only by `meta.csv` read as uncited in the same run.
    """

    #: The one legal name, at the spec root.
    csv: str
    #: Every parquet the table compiles to, in `manifest.artifact.files` listing order. The **first** is
    #: the one that carries every authored cell verbatim, which is what `reverse_module` reads back.
    parquets: tuple[str, ...]
    model: type[T]
    #: Table-level errors beyond the parse and the duplicate key, run over the parsed rows after both.
    row_checks: Callable[[Sequence[T]], list[str]] | None = None

    def _check_rows(self, rows: Sequence[AuthoredModel]) -> list[str]:
        """Keep the registered check paired with the model that loaded this file."""
        if self.row_checks is None:
            return []
        return self.row_checks(_model_rows(rows, self.model))

    @property
    def cites(self) -> bool:
        """A citation site exactly when the model declares `pmid` (RM132's rule, `_CITING_TABLE_KINDS`)."""
        return "pmid" in self.model.model_fields


_PANEL_COMPANIONS = (
    NonKindTable(_GROUPS_CSV, ("ancestry_groups.parquet",), AncestryGroupRow),
    NonKindTable(_PARAMETERS_CSV, ("ancestry_parameters.parquet",), AncestryParameterRow),
    NonKindTable(_AXES_CSV, ("ancestry_axes.parquet",), AncestryAxisRow),
    NonKindTable(_PEOPLE_CSV, ("ancestry_people.parquet",), AncestryPersonRow),
)


#: The registry, in `ARTIFACT_PARQUETS` order: each entry's parquets are appended there in this order,
#: so this order **is** the `manifest.artifact.files` listing order a reader sees (never the digest,
#: which name-sorts). Append a new member last, where a module carrying no such file keeps its digest.
#: **PUBLIC** because the enricher derives a scope from it, and a private name reached across a package
#: is the RM41 shape.
AUTHORED_NON_KIND_TABLES = (
    NonKindTable(
        OVERRIDES_CSV,
        (OVERRIDES_PARQUET,),
        OverrideRow,
        # A key group carrying several operations is the overlay's own refusal (RM124).
        row_checks=overlay_coherence_errors,
    ),
    NonKindTable(META_CSV, (META_PARQUET, META_RESOLVED_PARQUET, META_RULES_PARQUET), MetaRow),
    # Its `gene` names the gene a mouse experiment altered, not a gene the module's findings are about.
    NonKindTable(MODEL_ORGANISMS_CSV, (MODEL_ORGANISMS_PARQUET,), ModelOrganismRow),
    NonKindTable(
        SCORE_REFERENCES_CSV,
        (SCORE_REFERENCES_PARQUET, AUTHORED_REFERENCES_PARQUET),
        ScoreReferenceRow,
        row_checks=_reference_group_errors,
    ),
    # Describes a `variants.csv` row's structural allele; the cross-table check is `sv_extent_checks`.
    NonKindTable(SV_EXTENTS_CSV, (SV_EXTENTS_PARQUET,), SvExtentRow),
    NonKindTable("heritability.csv", ("heritability.parquet",), HeritabilityRow),
    NonKindTable("condition_facts.csv", ("condition_facts.parquet",), ConditionFactRow),
    *_PANEL_COMPANIONS,
)

_PANEL_SITE_MODELS = tuple(model for name, _, model in TABLE_KINDS if name in _PANEL_FILES)
_PANEL_MODELS = frozenset((*_PANEL_SITE_MODELS, *(table.model for table in _PANEL_COMPANIONS)))


# Natural identity key per table kind, for duplicate-row detection (the 0.4 analog of the SNP core's
# duplicate-(variant, genotype) check). Binning kinds are omitted: an exact-duplicate *resolved* bin
# is caught as an overlap by `validate_bins`, and duplicate *unresolved* sentinels are caught
# separately in `_validate_table_kind`. A `HaplotypeRow`'s identity is (allele, defining variant); a
# `PgsRow`/`DiplotypeRow`/`PharmVariantRow` key includes `trait_efo_id`/`drug` so a legitimately
# pleiotropic or multi-drug row is not a false duplicate. `PharmVariantRow` additionally keys on
# `genotype`, `phenotype_category` and `annotation_id` (0.5) — each earned by real ClinPGx data.
# PharmGKB publishes one annotation *per genotype*, so (variant, drug) alone rejected the corpus
# outright. One variant+drug then carries several *distinct* annotations: 1,199 of 17,380
# (variant, drug, genotype) triples map to more than one, 839 of them differing by category
# (rs4149056+simvastatin is Metabolism/PK, Efficacy AND Toxicity). `annotation_id` is the
# last-resort tie-break for the 283 that differ by neither — a source accession as identity, the
# same shape as `PgsRow.pgs_id`.
#
# **Derived from each model's own `_KEY_FIELDS`, not restated here as a lambda (S48).** The columns
# and the key were two statements of one fact for four releases, and a consumer wanting the *column
# names* could get nothing out of `lambda r: (r.gene, r.allele)` without reading our source — which
# is what the reporting consumer ended up doing, and then hand-kept a string that went stale the day
# 0.6 deprecated a column in it. Each model now declares its key and this dict reads it, so
# `hints.key_fields` can name the columns and cannot disagree with the check.
#
# The per-key reasoning stays with the declarations: `HaplotypeRow` keys on the *stamped*
# `variant_key` (RM43), `DiplotypeRow` carries `clinical_context` since 0.5.1 (RM29b), and
# `PharmVariantRow` carries the full ClinPGx key.
def study_coordinate_key(chrom: str | None, start: int | None, ref: str | None) -> str | None:
    """The `chrom:start:ref` half of "a study names a variant by ANY shared identifier", or `None`.

    One expression for the two places that ask the question — `_cross_validate_studies`' orphan check
    and the study facts `weights.parquet` derives (0.8) — so the two match a study to a variant by the
    same rule. The other half is plain `rsid` equality. They match against different SETS, by design:
    the orphan check counts every row of the module's locus roster (`subjects.module_subjects`, RM362:
    `variants.csv` and every positional table kind, which hold every row a `meta.csv` member reaches),
    while `weights.parquet` has a row only for a `variants.csv` variant. So a study on an ε-defining SNP of a diplotype-scored APOE is not an orphan
    and feeds no `weights.parquet` row.
    """
    return derive_variant_key(None, chrom, start, ref) if chrom is not None else None


#: The first release whose models compare their key through `spelling.comparison_key` (RM363).
_KEY_COMPARED_SINCE: tuple[int, ...] = (0, 8, 0)


@functools.cache
def _key_compared(model: type[BaseModel]) -> bool:
    """Does `model`'s key compare each column through `comparison_key`? Exactly when no published module
    can hold its rows: every field first appeared in 0.8 or later (`field_first_seen`).

    Folding the key of a table a published module carries would refuse two rows it holds today that
    differ only in a gene's or drug's case (Principle 3), so those keys stay on the stored cell until a
    major. A table new in 0.8 (`meta.csv`, `model_organisms.csv`) has no such module, so its refusal and
    its resolver agree: `Azathioprine` and `azathioprine` are one `meta.csv` scope and one key. Derived
    from the fields' own release marks, so the next new table is covered without a list."""
    seen = field_first_seen(model).values()
    return bool(seen) and min(tuple(int(part) for part in v.split(".")) for v in seen) >= _KEY_COMPARED_SINCE


def key_is_canonical(model: type[BaseModel]) -> bool:
    """Does `model`'s duplicate refusal key on canonical cells (`_key_compared`)? Public for D9's warning."""
    return _key_compared(model)


_Tables = Mapping[str, Sequence[BaseModel]]
_RowKey = tuple[Hashable, ...]
_Schema = dict[str, type[pl.DataType] | pl.DataType]


def _model_rows[T: BaseModel](rows: Sequence[BaseModel], model: type[T]) -> list[T]:
    """Check every row after a registry lookup, preserving the loaded objects and their order."""
    checked: list[T] = []
    for index, row in enumerate(rows):
        if not isinstance(row, model):
            raise TypeError(f"expected {model.__name__} at index {index}, got {type(row).__name__}")
        checked.append(row)
    return checked


def _fact_rows[T: BaseModel](tables: Mapping[type[BaseModel], list[BaseModel]], model: type[T]) -> list[T]:
    """The table registered under this model, empty when absent."""
    return _model_rows(tables.get(model, []), model)


# Only models with a declared key enter the duplicate and metadata registries.
@runtime_checkable
class _KeyFields(Protocol):
    _KEY_FIELDS: ClassVar[tuple[str, ...]]


def _key_fields(row: BaseModel) -> tuple[str, ...]:
    if not isinstance(row, _KeyFields):
        raise TypeError(f"{type(row).__name__} has no _KEY_FIELDS attribute")
    return row._KEY_FIELDS


@runtime_checkable
class _VariantKey(Protocol):
    variant_key: str | None


def _variant_key(row: BaseModel) -> str | None:
    if not isinstance(row, _VariantKey):
        raise TypeError(f"{type(row).__name__} has no variant_key attribute")
    return row.variant_key


def _key_of(row: BaseModel) -> _RowKey:
    """A keyed row's identity tuple, read off the model's declared `_KEY_FIELDS`.

    On a model `_key_compared` admits, every cell goes through the keying layer (`keys.row_key`, RM543,
    D5, D6), so two spellings of one value (`G/A` and `A/G`, `0.50` and `0.5`, a gene's case) are one key
    and the second row is refused as a duplicate. A model whose rows a published module can hold keeps
    its stored cells, by P3: a refusal there would stop a module that compiles today."""
    if _key_compared(type(row)):
        return row_key(row, _key_fields(row))
    return tuple(getattr(row, name) for name in _key_fields(row))


def _distinct_when_stated(row: BaseModel, other: BaseModel) -> bool:
    """Whether a `_KEY_DISTINCT_WHEN_STATED` column tells two rows apart (RM356): both state it and the
    stated values differ. An unstated cell is unknown and never "different" (`@absent-is-not-different`),
    so a model declaring no such column answers `False` for every pair.

    The comparison is the column's own (`spelling.comparison_key`, RM363): a gene symbol's is case- and
    space-insensitive, and a column of no compared kind compares verbatim."""
    for name in getattr(row, "_KEY_DISTINCT_WHEN_STATED", ()):
        mine, theirs = getattr(row, name, None), getattr(other, name, None)
        if (
            mine is not None
            and theirs is not None
            and comparison_key(name, mine) != comparison_key(name, theirs)
        ):
            return True
    return False


def same_row[T: BaseModel](row: BaseModel, earlier: list[T]) -> T | None:
    """The first of `earlier` — rows already sharing `row`'s key — that `row` is the same row as, or
    `None`.

    The compile/validate key refusals, drafting merge and hints lint share this predicate for
    non-study rows. For studies, `table_checks._cross_validate_studies` and `draft._matching_row`
    (also used by the lint) ask `table_checks._distinct_study_rows` within a citation bucket.
    Bucketing by the key tuple first and comparing within the bucket is forced, not
    chosen: since RM356 the relation is not transitive (a gene-less `*2` collides with UGT1A1's and with
    UGT1A6's, which do not collide with each other), so no hashable value can stand for it."""
    return next((candidate for candidate in earlier if not _distinct_when_stated(row, candidate)), None)


# `SourceRow` joined the map with RM107, and it is the one member that is not a `TABLE_KINDS` entry:
# `sources.csv`/`licensing.csv` is a fact table, so the `TABLE_KINDS` loop never reached it and a
# duplicate `(source, layer)` row compiled green under `--strict` — no warning, a moved
# `source_signature`, and a pair free to carry *opposite* `commercial_use` in the one file the compile
# gate keys on. Drafting has refused to append over that key since S48 and `licensing.merge_sources_csv`
# merges on it, so the compiler was the only writer in the ecosystem not treating it as a key. The
# fact-table loop in `validate_spec` now runs `_validate_table_kind` too, which is what gives the
# entry below its effect; registering the model alone would have done nothing.
_TABLE_DUPE_KEYS: dict[type[BaseModel], Callable[[BaseModel], _RowKey]] = dict.fromkeys(
    (
        HaplotypeRow,
        HaplotypeOpenPositionRow,
        AlleleFunctionRow,
        DiplotypeRow,
        PgsRow,
        PharmVariantRow,
        ModelTermRow,
        CatalogScoreTermRow,
        SourceRow,
        *_PANEL_SITE_MODELS,
        # The concordance record and its paired detail table (RM130). The parent keys on
        # `(variant_key, genotype)` and the detail on `(variant_key, genotype, authority)`, and both
        # are registered for the reason `SourceRow` was: a duplicate under the key is two answers to
        # one question with no order between them, and here it would be two verdicts about one
        # contested subject — which is what an overlay row is written against, so the author would
        # be answering a question the module states twice.
        ClinSigConcordanceRow,
        ClinSigAuthorityCallRow,
        # The authored tables that are not table kinds (RM357), every one of them keyed: the overlay on
        # `(table, subject, member, field)`, the meta-table on `(members_key, trait_efo_id, sex, drug)` (the
        # member set normalized, so `A & B` and `B & A` are one key), the model-organism table on every
        # column but the finding's two. Under each key two rows are two answers to one question with no
        # order between them, the `SourceRow` failure one table over.
        *(table.model for table in AUTHORED_NON_KIND_TABLES),
    ),
    _key_of,
)


_INPUT_FILES: tuple[str, ...] = (
    "module_spec.yaml",
    "variants.csv",
    "studies.csv",
    *_TABLE_KIND_CSVS,
    *(table.csv for table in AUTHORED_NON_KIND_TABLES),
)


# PUBLIC, and the reason is a defect this list caused while it was private (S35). Every parquet a
# compiled artifact may carry, in `manifest.artifact.files` LISTING order — which is what this tuple
# governs. It is NOT `artifact.digest` order: `integrity.artifact_digest` sorts the listing by name
# before hashing, so a member's position here is invisible to the digest and its NAME is what places
# it. Said twice in this file because the false version stood in five documents for a release and was
# corrected there while these comments were not. `just_dna_enricher.upload` derives its allow-patterns from this
# tuple instead of hand-keeping a parallel one; **at the time that bug was found** the hand-kept copy
# covered three of the sixteen names the tuple then held and silently dropped the rest at publish,
# which is `@fieldnames-from-model` one tier out. The sixteen is history and not the current size —
# spelled out because a bare number beside a registry reads as the registry's (RM218).
#: The SNP core's `csv -> parquet(s)` binding, the one part of the artifact map that was spelled
#: per-call. `TABLE_KINDS`, `_FACT_TABLES` and `AUTHORED_NON_KIND_TABLES` each carry their own
#: binding, but the three core parquets were three literals at the write site and three more
#: in `ARTIFACT_PARQUETS` — so nothing could answer *"which parquet does `variants.csv` become"* without
#: a human reading `_write_*`. That question has two callers now: `ARTIFACT_PARQUETS` below, and the
#: docs site's generated per-table reference, which must not hand-keep a fourth copy
#: (`@fieldnames-from-model`, one layer out again).
#:
#: `variants.csv` maps to **two** parquets and that asymmetry is the reason this is a tuple per CSV
#: rather than a flat pair: `weights` gets the authored surface minus `gene`/`phenotype`/`category`,
#: `annotations` gets nine columns including those three, so a consumer reading one cannot see what the
#: other holds. A single-parquet spelling would have to pick one and lie about the other.
SNP_CORE_PARQUETS: dict[str, tuple[str, ...]] = {
    "variants.csv": ("weights.parquet", "annotations.parquet"),
    "studies.csv": ("studies.parquet",),
}


# The 0.5 derived-fact sidecars: (authored CSV, compiled parquet, row model). Deliberately NOT
# registered in `TABLE_KINDS`: those are authored DSL tables with `AuthoredModel` semantics, the
# reserved-namespace guard, duplicate-key checks and raw-byte input hashing. A machine-produced
# reference-fact table is a third category — injected, fact-hashed, human-overridable — and folding it
# into the table kinds would blur exactly the line the 0.5 rework drew.
#
# **`sources.csv` stays last, and that is load-bearing.** The compile loop stores each model's parsed
# rows into `fact_rows` *before* calling that model's check, and `_sources_checks` reads `fact_rows`
# to decide which declared sources a table actually used. A new fact table added after it would have
# its `source` column invisible to that check, so every module carrying one would be told its own
# licence row is an orphan. Add before `sources.csv`, never after.
_FACT_TABLES: tuple[tuple[str, str, type[BaseModel]], ...] = (
    ("frequencies.csv", "frequencies.parquet", FrequencyRow),
    ("gene_metrics.csv", "gene_metrics.parquet", GeneMetricsRow),
    ("literature.csv", "literature.parquet", LiteratureRow),
    ("gene_validity.csv", "gene_validity.parquet", GeneValidityRow),
    ("clinical_assertions.csv", "clinical_assertions.parquet", ClinicalAssertionRow),
    ("gwas_effects.csv", "gwas_effects.parquet", GwasEffectRow),
    ("gwas_summary_stats.csv", "gwas_summary_stats.parquet", GwasSummaryStatRow),
    ("clin_sig_concordance.csv", "clin_sig_concordance.parquet", ClinSigConcordanceRow),
    ("clin_sig_authority_calls.csv", "clin_sig_authority_calls.parquet", ClinSigAuthorityCallRow),
    ("expression_effects.csv", "expression_effects.parquet", ExpressionEffectRow),
    ("locus_to_gene.csv", "locus_to_gene.parquet", LocusToGeneRow),
    ("colocalisations.csv", "colocalisations.parquet", ColocalisationRow),
    ("consequences.csv", "consequences.parquet", ConsequenceRow),
    ("ld_pairs.csv", "ld_pairs.parquet", LdPairRow),
    (CATALOG_SCORE_TERMS_CSV, CATALOG_SCORE_TERMS_PARQUET, CatalogScoreTermRow),
    ("sources.csv", "sources.parquet", SourceRow),
)


ARTIFACT_PARQUETS: tuple[str, ...] = (
    *(pq for parquets in SNP_CORE_PARQUETS.values() for pq in parquets),
    *(parquet for _, parquet, _ in TABLE_KINDS),
    *(parquet for _, parquet, _ in _FACT_TABLES),
    ANALYTIC_REFERENCES_PARQUET,
    # Authored non-kind tables come last in the manifest listing (RM357).
    *(parquet for table in AUTHORED_NON_KIND_TABLES for parquet in table.parquets),
)


# The **lead** parquets: the ones that carry a module's own annotation rows, `weights` plus one per
# table kind. Everything else in `ARTIFACT_PARQUETS` is a side table — `annotations`/`studies`, every
# `_FACT_TABLES` parquet, the authored non-kind tables — which describes or cites the rows rather than
# being them. The distinction is
# not ours: it is what the reference consumer's discovery probes to decide "is this directory a
# module" (S35), and RM2 made it the honest publish gate too, since a module carries only the kinds it
# uses and `weights.parquet` has been optional for four releases.
LEAD_PARQUETS: tuple[str, ...] = (
    "weights.parquet",
    *(parquet for _, parquet, _ in TABLE_KINDS),
)


# Optional structured-provenance document authored beside the spec (ROADMAP item 1). Hashed and
# shipped like logs, kept OUT of `artifact.digest` (it is not in `ARTIFACT_PARQUETS`).
_PROVENANCE_FILE: str = "provenance.json"


# The sidecar CSVs byte-hashed into `manifest.derived` (S26): `resolution.csv` plus every fact table.
# **Derived from `_FACT_TABLES`, never hand-listed** — a hand-kept parallel list is how
# `SOURCES_FIELDNAMES` lost a column, and this one would go stale the moment a fifth sidecar lands.
#
# Two properties that must hold together. They are hashed **where they are authored** (the spec dir)
# and NOT copied into the module dir, like `_INPUT_FILES` and unlike logs/logo/readme: each is the
# same content as its own parquet in another encoding, so shipping both would double a panel's
# frequency table for nothing. And the byte hash is **transport only** — the identity of these tables
# is the FACT hash beside it, which is the whole reason they are excluded from `_INPUT_FILES`; a
# consumer that reads this one as identity will see a reverse→recompile cycle as tampering, which is
# exactly the mistake the fact hashes exist to prevent.
#
# `verification.json` (RM45) joins the two explicit entries for the same transport reason and is not a
# fact table: it is the attestation document, so it has no parquet, no `_FACT_TABLES` row, and nothing
# in `artifact.digest`. Listing it here is what makes a registry re-splitting a downloaded tree carry
# it back beside the spec — without which the attestation would survive publication and not survive a
# download, which is the silent-layout failure `layout` exists to prevent.
_DERIVED_FILES: tuple[str, ...] = (
    "resolution.csv",
    VERIFICATION_JSON,
    *(csv for csv, _, _ in _FACT_TABLES),
)


def table_bindings() -> dict[str, tuple[str, ...]]:
    """`csv -> the parquet(s) it becomes`, assembled from the registries and never named by hand.

    Public because two surfaces outside this module need it and both would otherwise keep a copy: the
    docs site's generated per-table reference, and `test_artifact_parquet_bindings.py`, which asserts the
    union of the values is exactly `ARTIFACT_PARQUETS`. That equality is what makes the map **total** — a
    new table kind whose parquet is written by a literal at its own write site fails the test instead of
    quietly missing a reference page.

    Four registries, each owning its own slice: `SNP_CORE_PARQUETS` (the core, where `variants.csv`
    fans out to two), `TABLE_KINDS` (the optional authored kinds), `_FACT_TABLES` (the derived facts)
    and `AUTHORED_NON_KIND_TABLES` (the authored tables that are not kinds, where `meta.csv` fans out to
    two like `variants.csv`).
    """
    bound: dict[str, tuple[str, ...]] = dict(SNP_CORE_PARQUETS)
    for csv_name, parquet, _kind_model in TABLE_KINDS:
        bound[csv_name] = (parquet,)
    for csv_name, parquet, _model in _FACT_TABLES:
        bound[csv_name] = (parquet,)
    for table in AUTHORED_NON_KIND_TABLES:
        bound[table.csv] = table.parquets
    for terms_csv in ("model_terms.csv", CATALOG_SCORE_TERMS_CSV):
        bound[terms_csv] += (ANALYTIC_REFERENCES_PARQUET,)
    return bound


def authored_input_entries(spec_dir: Path) -> list[FileEntry]:
    """The authored files a module is made of, hashed for the verification binding.

    Public because **two tiers must agree on it byte for byte** (the RM41 lesson): the compiler
    recomputes the binding from this set when it decides whether to publish `manifest.verification`,
    and the enricher hashes the identical set into the attestation's `module_hash` so a later compile
    can tell whether the spec has been edited since the checks ran. A private symbol here would leave
    the enricher choosing between reaching into a private name and re-implementing the list, and a
    re-implementation is a place for the two to drift — at which point every attestation this
    workspace writes reads as stale to its own compiler.

    **Authored files only**, which is the boundary `just_dna_format.verification` argues at length:
    the derived sidecars carry per-run noise (`fetched_at`) that would invalidate an attestation on a
    re-enrichment that changed nothing anyone claimed.

    **The bytes are newline-normalized, and `manifest.inputs[]` is deliberately not (RM82).** This
    docstring said the compiler hashes *these* into `manifest.inputs`; it never did — that field is
    filled independently, by `file_entries(spec_dir, _INPUT_FILES)` over the raw bytes, and the two
    were only ever equal by coincidence of computing the same thing. Since 0.6 they are two different
    questions asked of one file set. `manifest.inputs[]` and `artifact.digest` answer *are these the
    exact bytes*, so they follow every byte, line endings included. The binding answers *is this still
    the module those checks were put against*, and an editor rewriting `\\r\\n` as `\\n` changes no
    value, so it must not un-close a module. The asymmetry is the decision, not an inconsistency to
    tidy: see `integrity.newline_normalized_file_entry` for the transform and where it stops.
    """
    return newline_normalized_file_entries(Path(spec_dir), list(_INPUT_FILES))


def _locate_sidecar(spec_dir: Path, csv_name: str) -> tuple[Path | None, list[str], list[str]]:
    """Find a machine-written sidecar under any spelling it may legally carry (RM51).

    Returns `(path_or_None, warnings, errors)` and never raises, because every caller is inside a
    function that answers with a `CompilationResult`/`ValidationResult` and an escaping exception
    there is a traceback where a diagnosis belongs.

    Sits **above** `_FACT_TABLES` on purpose: `_DERIVED_FILES`, `_KNOWN_SPEC_FILES` and both load loops
    are all derived from that tuple, so a spelling that only some of them knew about would be read by
    the compiler and reported as a stray file by the near-miss guard in the same run.
    """
    try:
        path = resolve_sidecar(spec_dir, csv_name)
    except SidecarCollision as exc:
        return None, [], [CodedError("sidecar_two_copies", str(exc))]
    if path is None:
        return None, [], []
    notice = deprecation_notice(path, csv_name, shown_as=str(path.relative_to(spec_dir)))
    return path, ([CodedWarning("sidecar_spelling_deprecated", notice)] if notice else []), []


# ── Generic model-driven materializer (RM1) ────────────────────────────────────────────────────
# The 0.4 tables are flat (scalars + one list[str]), and the 0.16 panel adds nullable numeric lists.
# For both shapes one materializer driven by the model's `model_fields` covers every kind,
# mirroring the `_build_studies`/`_write_studies_csv` shape.
# VariantRow's genotype/phase complexity keeps its bespoke path.
def _strip_optional(annotation: object) -> object:
    """`Optional[X]` / `X | None` → `X`; other annotations unchanged."""
    if get_origin(annotation) in (Union, types.UnionType):
        args = [a for a in get_args(annotation) if a is not type(None)]
        if len(args) == 1:
            return args[0]
    return annotation


def _polars_type(annotation: object) -> type[pl.DataType] | pl.DataType:
    """Map a (possibly Optional) model-field annotation to a polars dtype. `bool` before `int`
    because `bool` is an `int` subclass."""
    base = _strip_optional(annotation)
    if base is bool:
        return pl.Boolean
    if base is int:
        return pl.Int64
    if base is float:
        return pl.Float64
    if get_origin(base) is list:
        return pl.List(_polars_type(get_args(base)[0]))
    return pl.Utf8


def _list_fields(model: type[BaseModel]) -> set[str]:
    """Field names whose (stripped) annotation is a `list[...]` — rendered join-separated in CSV."""
    return {
        name for name, f in model.model_fields.items() if get_origin(_strip_optional(f.annotation)) is list
    }


def _omit_unstated_columns(frame: pl.DataFrame, columns: Iterable[str]) -> pl.DataFrame:
    """Omit an optional column from the parquet when every row leaves it null."""
    return frame.drop(name for name in columns if frame[name].null_count() == frame.height)


def _build_table(rows: Sequence[BaseModel], model: type[BaseModel], module_name: str) -> pl.DataFrame:
    """A binning/PGx/PGS table → parquet. Carries a `module` column (like weights/studies) so
    `reverse_module` can recover the module name from any present parquet.

    Reads each field off the row rather than through `model_dump()`, which is not a stylistic choice:
    a stamped positional column (`variant_key`, `authored_ident`, the filled `alts` — RM43) is
    declared `exclude=True` so it stays out of `content_signature`, and `model_dump()` honours that.
    The parquet is the materialized shape and wants every field, so it asks the row directly. These
    models contain scalars and lists (text or nullable numbers), so this is exactly what `model_dump()` returned
    before, minus the exclusions."""
    schema: _Schema = {"module": pl.Utf8}
    for name, f in model.model_fields.items():
        schema[name] = _polars_type(f.annotation)
    records = [
        {"module": module_name, **{name: getattr(row, name) for name in model.model_fields}} for row in rows
    ]
    frame = pl.DataFrame(records, schema=schema)
    return (
        _omit_unstated_columns(frame, ConclusionRegisters.model_fields)
        if issubclass(model, ConclusionRegisters)
        else frame
    )


def _scalar_cell(value: object) -> str:
    """Render a scalar parquet value to a CSV cell — the shared cell logic every reverse writer uses:

    - ``None`` → ``""`` (absent);
    - ``bool`` → ``"true"``/``"false"`` (tri-state fidelity — an authored ``False`` survives distinct
      from an unset ``None``);
    - an **integer-valued float** → a bare int (a copy number / repeat count stored as a float
      `measure_min/max`, or an integer weight, renders as ``40`` not ``40.0``, keeping the reversed
      CSV human-authorable — value-preserving, ``"40"`` reloads to ``40.0``);
    - everything else → ``str(value)``.

    (`bool` is checked before the float branch because `bool` is an `int`, not a `float`.)"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _list_cell(value: Sequence[object] | None) -> str:
    """Render a list column to a pipe-joined CSV cell (empty/None → "")."""
    return "|".join(_scalar_cell(item) for item in value) if value else ""


def _write_table_csv(df: pl.DataFrame, model: type[BaseModel], path: Path) -> None:
    """Reverse of `_build_table`: parquet → the authored CSV. Drops the injected `module` column
    (not authored); renders each cell via `_scalar_cell`/`_list_cell` (None→"", list→pipe-joined,
    bool→"true"/"false", integer-valued float→bare int).

    **A positional table re-emits the identity the author wrote, not the one the compiler filled**
    (RM43). Since 0.6 the compiler joins `resolution.csv` onto `pharm_variants`/`haplotypes`/
    `heteroplasmy` and materializes the resolved coordinate, so a straight passthrough here would
    hand a machine-derived `chrom`/`start`/`ref`/`alts` back as *authored* data — moving
    `content_signature` on every rsid-authored module, which is the exact failure `authored_ident`
    exists to prevent. Any identity column the row's `authored_ident` does not name is written empty;
    the fact itself is not lost, it goes to `resolution.csv` (see `_write_resolution_csv`).

    A parquet with no `authored_ident` column — anything compiled before 0.6 — blanks nothing and
    reverses exactly as it used to."""
    # `authored_field_names`, not `model_fields`: this is what keeps the stamped columns (RM43's
    # `variant_key`/`authored_ident`, and `alts` on the two PGx tables) out of the re-emitted CSV. The
    # two hand-kept exclusion lists that preceded the marker both drifted, and a reverse writer that
    # offered a stamped column would emit a CSV the compiler then refused to reload.
    fieldnames = authored_field_names(model)
    list_fields = _list_fields(model)
    identity_columns = {name for name in IDENTITY_FIELDS if name in fieldnames}
    stamps_identity = "authored_ident" in model.model_fields
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in df.iter_rows(named=True):
            authored: list[str] | None = row.get("authored_ident") if stamps_identity else None
            blanked = identity_columns - set(authored) if authored is not None else set()
            out = {
                name: (
                    ""
                    if name in blanked
                    else _list_cell(row.get(name))
                    if name in list_fields
                    else _scalar_cell(row.get(name))
                )
                for name in fieldnames
            }
            writer.writerow(out)
