"""Start a module from a gene or a trait: `variants.csv` stubs from the GWAS Catalog lane (RM608).

PROPOSAL_0_14_PT2 § 2. `draft-gwas SPEC --gene APOE` or `--trait EFO_0003949` reads the offline
`gwas_catalog` lane only (RM607, PT2 § 1), writes one `variants.csv` stub per rsID it draws, and then
hands those rsIDs to the `gwas` pass, which writes `gwas_effects.csv`. **The table keeps one writer**:
this module writes no effect row, so a module drafted here and one enriched later hold the same rows.

**A stub is identity and nothing else.** It carries `rsid` and `gene`; `genotype`, `state` and
`conclusion` hold the template placeholder, which no mode compiles. An association says an allele goes
with a trait, never what a genotype means for a person, so nothing here may fill those three, any more
than the ClinVar drafter fills `conclusion` from a review status.

**What `--gene` draws.** A variant lies inside the gene by Ensembl's mapping, read off the lane's reduced
`genomic-contexts.parquet` (`is_intergenic` false). `include_flank` adds the variants between genes whose
closest gene is this one, and the report names which reading drew each. The author-reported reading is
not offered: the parquet does not carry it and it is empty on 78% of rows. A context row whose
`is_intergenic` the lane does not state draws nothing and is counted, never read as inside.

**What `--trait` draws.** Associations naming that exact ontology id. The lane holds no hierarchy, so a
child term is not included, and the report says so.

**Nothing drafts from an association that cannot be one variant's claim.** A haplotype or interaction
association drafts nothing, counted and named, since one stub per SNP would lose that the SNPs act
together. An association with no rsID link drafts nothing and is counted; for a gene it cannot be found
at all, since the gene reading runs through rsIDs. An association whose p-value the lane cannot state
is withheld from a `max_p` filter, never passed by it.

**The limit refuses before anything is written.** `max_variants` (200 unless raised) counts the stubs
the run would add; over it the run raises with the count and every file is untouched.

**The lane is behind one seam** (`GwasLane`, opened by `open_gwas_lane`). RM607 builds the lane on
another branch; this module reads the shape PT2 § 1 specifies (`_ASSOCIATIONS`, `_CONTEXTS` and the
columns named at each query), and the pass reads it through `GwasLane.pass_client`, a v2-shaped client
over the same release. At the merge the seam is pointed at RM607's own reader.
"""

import csv
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import duckdb
from just_dna_compiler.draft import DraftReport, PartialRow, append_partial_rows
from just_dna_format.keys import CURIE_PATTERN, KeyRsid, key_curie, key_rsid
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import gene_key
from pydantic import JsonValue, TypeAdapter, ValidationError
from pydantic.config import JsonDict

from just_dna_enricher.drafting import (
    DRAFT_PROVIDERS,
    licence_commit,
    record_draft_provenance,
    skip_reason,
)
from just_dna_enricher.enrich import EnrichmentError, collect_subjects, spec_genome_build
from just_dna_enricher.gwas import GWAS_LANE, GwasClient, GwasError, GwasResult, enrich_gwas
from just_dna_enricher.lane_io import LaneInspectionError, inspected_release, parquet_directory, readable_file
from just_dna_enricher.licensing import GWAS_CATALOG_TERMS
from just_dna_enricher.locations import _cache_dir, _resolve_parquet_cache
from just_dna_enricher.net import release_dataset
from just_dna_enricher.parquet_reads import reading_snapshot
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.verification import examples

#: The one table this provider writes.
VARIANTS_CSV = "variants.csv"

#: The stubs this provider writes are matched on `rsid` alone (`DRAFT_PROVIDERS["gwas_catalog"]`).
_PROVIDER = DRAFT_PROVIDERS["gwas_catalog"]

#: The cells only a person can write. An association is not a statement about a genotype.
_STUBBED: tuple[str, ...] = ("genotype", "state", "conclusion")

#: The default limit on stubs one run may add (PT2 § 8). LDL cholesterol alone draws 4,736.
DEFAULT_MAX_VARIANTS = 200

# ── The lane's shape, as PROPOSAL_0_14_PT2 § 1 specifies RM607's lane ────────────────────────────
# Assumed here until RM607 merges; the lead points these at RM607's constants then.
#: The association payload: the v2 association columns, one row per (association, linked rsID), with
#: `linked_rsid` null for an association whose SNP link names no rsID, and the study's ancestry `groups`.
_ASSOCIATIONS = "associations.parquet"
#: Ensembl's genomic contexts, reduced to `rs_id, gene, is_intergenic, is_closest_gene`.
_CONTEXTS = "genomic-contexts.parquet"
#: The lane's cache directory under the shared base, and the variable that overrides it.
_LANE_SUBDIR = "gwas_catalog"
_LANE_CACHE_VAR = "JUST_DNA_GWAS_CATALOG_CACHE"
#: The v2 association fields `gwas._build_row` reads, which the pass client hands it.
_PAYLOAD_FIELDS: tuple[str, ...] = (
    "association_id",
    "accession_id",
    "snp_effect_allele",
    "beta",
    "or_per_copy_num",
    "range",
    "risk_frequency",
    "p_value",
    "pvalue_mantissa",
    "pvalue_exponent",
    "efo_traits",
    "pubmed_id",
)

#: A lane row as the JSON payload `gwas._build_row` reads; a cell JSON cannot hold refuses the read.
_JSON_RECORD: TypeAdapter[dict[str, JsonValue]] = TypeAdapter(dict[str, JsonValue])

#: How a variant was drawn, one word per reading, so the report can say which drew each.
READING_INSIDE = "inside"
READING_FLANK = "flank"
READING_TRAIT = "trait"


class GwasDraftError(RuntimeError):
    """A GWAS draft could not be attempted, or was refused before anything was written."""


@dataclass(frozen=True)
class GeneContext:
    """One reduced genomic-context row: where one rsID sits relative to one gene, by Ensembl's mapping.

    `is_intergenic` and `is_closest_gene` are three-valued: `None` is the lane not saying, which draws
    nothing rather than reading as either answer.
    """

    rsid: str
    gene: str
    is_intergenic: bool | None
    is_closest_gene: bool | None


@dataclass(frozen=True)
class LaneAssociation:
    """One association as the drafter weighs it: its linked rsIDs, traits, p-value and shape.

    `rsids` is empty for an association whose SNP link names no rsID. `p_value` is the queryable
    number read from the curated mantissa/exponent pair where the lane has one, else from `p_value`,
    and `None` when neither is stated. `multi_snp` is true for a haplotype or interaction association,
    and for any association with more than one SNP row, a bare-position link counted.
    """

    association_id: str
    rsids: tuple[str, ...]
    efo_ids: tuple[str, ...]
    p_value: float | None
    multi_snp: bool


class GwasLane(Protocol):
    """What the drafter reads from the GWAS Catalog lane: the seam RM607's reader is pointed at."""

    @property
    def release(self) -> str | None:
        """The release the lane was built from (`YYYY-MM-DD`), or `None` when it states none."""
        ...

    def gene_contexts(self, gene: str) -> list[GeneContext]:
        """Every context row naming `gene`, compared as `gene_key` compares a symbol."""
        ...

    def rsid_contexts(self, rsids: Sequence[str]) -> list[GeneContext]:
        """Every context row naming one of `rsids`."""
        ...

    def associations_for_rsids(self, rsids: Sequence[str]) -> list[LaneAssociation]:
        """Every association linked to one of `rsids`, with all of its linked rsIDs."""
        ...

    def associations_for_trait(self, efo_id: str) -> list[LaneAssociation]:
        """Every association naming the ontology id `efo_id` exactly, linked or not."""
        ...

    def pass_client(self, rsids: Sequence[str]) -> GwasClient:
        """A client the `gwas` pass reads, answering for `rsids` from this same release."""
        ...


@dataclass
class _LaneClient:
    """The `gwas` pass's view of the lane: v2-shaped association payloads, already in memory.

    Replaced by RM607's own reader at the merge. Kept to the protocol: one page per rsID (an empty
    page is the Catalog's empty answer, written `not_found`), and a study's ancestry answered from the
    lane's `groups` in the shape `gwas._ancestry` folds.
    """

    label: str | None
    records: dict[str, list[JsonDict]] = field(default_factory=dict)
    studies: dict[str, JsonDict] = field(default_factory=dict)

    def release(self) -> str | None:
        return self.label

    def association_pages(self, rsid: str) -> list[list[JsonDict]]:
        return [self.records.get(key_rsid(rsid), [])]

    def follow(self, url: str) -> JsonDict:
        return self.studies.get(url, {})

    def study_ancestries_url(self, accession: str) -> str:
        return accession

    @property
    def size_refusals(self) -> int:
        return 0

    def close(self) -> None:
        """Nothing to release: the read closed its connection before returning."""


def _text(value: object) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text or None


def _flag(value: object) -> bool | None:
    return value if isinstance(value, bool) else None


def _queryable_p(p_value: object, mantissa: object, exponent: object) -> float | None:
    """The number a `max_p` filter compares: the curated pair first, since `p_value` underflows to 0.0."""
    if isinstance(mantissa, (int, float)) and isinstance(exponent, int) and not isinstance(mantissa, bool):
        return float(f"{mantissa}e{exponent}")
    if isinstance(p_value, (int, float)) and not isinstance(p_value, bool):
        return float(p_value)
    return None


def _efo_ids(traits: object) -> tuple[str, ...]:
    if not isinstance(traits, list):
        return ()
    ids = (_text(item.get("efo_id")) for item in traits if isinstance(item, dict))
    return tuple(sorted({value for value in ids if value}))


@dataclass(frozen=True)
class _ParquetLane:
    """The lane on disk, read with duckdb (`@duckdb-vs-polars`): PT2 § 1's files, never anything else."""

    directory: Path
    data: Path
    label: str | None

    @property
    def release(self) -> str | None:
        return self.label

    def _rows(self, name: str, sql: str, probe: object) -> list[tuple[object, ...]]:
        """Run `sql` over one lane file, `{path}` naming it and `$probe` the one parameter."""
        path = self.data / name
        if not readable_file(path, GwasDraftError):
            raise GwasDraftError(
                f"the GWAS Catalog lane at {self.directory} has no {name}. It was built before the "
                f"lane carried it; rebuild the lane."
            )
        query = sql.replace("{path}", "read_parquet($path)")
        try:
            with reading_snapshot(GWAS_LANE, GwasDraftError), duckdb.connect() as con:
                return list(con.execute(query, {"path": str(path), "probe": probe}).fetchall())
        except duckdb.Error as exc:
            raise GwasDraftError(f"the GWAS Catalog lane's {name} could not be read: {exc}") from exc

    def _contexts(self, where: str, parameter: object) -> list[GeneContext]:
        rows = self._rows(
            _CONTEXTS,
            "SELECT rs_id, gene, is_intergenic, is_closest_gene FROM {path} WHERE " + where,
            parameter,
        )
        out: list[GeneContext] = []
        for rs_id, gene, intergenic, closest in rows:
            rsid, symbol = _text(rs_id), _text(gene)
            if rsid and symbol:
                out.append(GeneContext(key_rsid(rsid), symbol, _flag(intergenic), _flag(closest)))
        return out

    def gene_contexts(self, gene: str) -> list[GeneContext]:
        found = self._contexts("lower(trim(gene)) = $probe", gene_key(gene))
        return [context for context in found if gene_key(context.gene) == gene_key(gene)]

    def rsid_contexts(self, rsids: Sequence[str]) -> list[GeneContext]:
        return self._contexts(
            "lower(trim(rs_id)) IN (SELECT unnest($probe))", sorted({key_rsid(r) for r in rsids})
        )

    def _associations(self, where: str, parameter: object) -> list[LaneAssociation]:
        rows = self._rows(
            _ASSOCIATIONS,
            "SELECT association_id, linked_rsid, multi_snp_haplotype, snp_interaction, efo_traits, "
            "p_value, pvalue_mantissa, pvalue_exponent FROM {path} WHERE " + where,
            parameter,
        )
        linked: dict[str, set[str]] = {}
        unlinked_snps: dict[str, int] = {}
        facts: dict[str, tuple[tuple[str, ...], float | None, bool]] = {}
        for association_id, rsid, haplotype, interaction, traits, p_value, mantissa, exponent in rows:
            key = _text(association_id)
            if key is None:
                continue
            linked.setdefault(key, set())
            if _text(rsid):
                linked[key].add(key_rsid(str(rsid)))
            else:
                # A SNP link naming a bare position is still one of the association's SNPs.
                unlinked_snps[key] = unlinked_snps.get(key, 0) + 1
            shaped = _flag(haplotype) is True or _flag(interaction) is True
            previous = facts.get(key)
            facts[key] = (
                _efo_ids(traits),
                _queryable_p(p_value, mantissa, exponent),
                shaped or (previous is not None and previous[2]),
            )
        return [
            LaneAssociation(
                association_id=key,
                rsids=tuple(sorted(linked[key])),
                efo_ids=facts[key][0],
                p_value=facts[key][1],
                multi_snp=facts[key][2] or len(linked[key]) + unlinked_snps.get(key, 0) > 1,
            )
            for key in sorted(linked)
        ]

    def associations_for_rsids(self, rsids: Sequence[str]) -> list[LaneAssociation]:
        # Every row of each matched association, so a haplotype's other SNPs are seen too.
        return self._associations(
            "association_id IN (SELECT association_id FROM {path} "
            "WHERE lower(linked_rsid) IN (SELECT unnest($probe)))",
            sorted({key_rsid(r) for r in rsids}),
        )

    def associations_for_trait(self, efo_id: str) -> list[LaneAssociation]:
        wanted = key_curie(efo_id)
        coarse = str(wanted).upper().replace(":", "_")
        found = self._associations(
            "list_contains(list_transform(efo_traits, lambda x: upper(replace(x.efo_id, ':', '_'))), $probe)",
            coarse,
        )
        return [a for a in found if any(key_curie(i) == wanted for i in a.efo_ids)]

    def pass_client(self, rsids: Sequence[str]) -> GwasClient:
        rows = self._rows(
            _ASSOCIATIONS,
            f"SELECT linked_rsid, groups, {', '.join(_PAYLOAD_FIELDS)} FROM {{path}} "
            "WHERE lower(linked_rsid) IN (SELECT unnest($probe)) ORDER BY linked_rsid, association_id",
            sorted({key_rsid(r) for r in rsids}),
        )
        client = _LaneClient(label=self.label)
        for linked_rsid, groups, *payload in rows:
            try:
                record = _JSON_RECORD.validate_python(dict(zip(_PAYLOAD_FIELDS, payload, strict=True)))
            except ValidationError as exc:
                raise GwasDraftError(
                    f"the GWAS Catalog lane's {_ASSOCIATIONS} holds a non-JSON cell: {exc}"
                ) from exc
            client.records.setdefault(key_rsid(str(linked_rsid)), []).append(record)
            accession = _text(record.get("accession_id"))
            if accession and accession not in client.studies and isinstance(groups, list):
                client.studies[accession] = {
                    "_embedded": {
                        "ancestries": [{"ancestral_groups": [{"ancestral_group": str(g)} for g in groups]}]
                    }
                }
        return client


def open_gwas_lane(reference: Path | None = None) -> GwasLane:
    """Open the GWAS Catalog lane at `reference`, `$JUST_DNA_GWAS_CATALOG_CACHE` or the shared base.

    **The seam.** Everything this module knows about the lane's files sits behind the returned
    `GwasLane`; at RM607's merge this function is pointed at its reader and nothing else moves.

    Raises `GwasDraftError` when no lane is on this machine (nobody asked, which is not the Catalog
    holding nothing) and when one is present and cannot be inspected.
    """
    try:
        directory = (
            reference
            if reference is not None
            else _resolve_parquet_cache(None, _LANE_CACHE_VAR, _cache_dir(_LANE_SUBDIR))
        )
        if directory is None:
            raise GwasDraftError(
                f"no GWAS Catalog lane on this machine, so nothing was drafted. Build one, or point at one "
                f"with --lane or ${_LANE_CACHE_VAR}. Nobody-asked is not the Catalog holding nothing."
            )
        data = parquet_directory(Path(directory), GwasDraftError)
        if data is None:
            raise GwasDraftError(f"the GWAS Catalog lane at {directory} holds no readable parquet payload")
        release = inspected_release(Path(directory))
    except LaneInspectionError as exc:
        raise GwasDraftError(f"the GWAS Catalog lane could not be inspected: {exc}") from exc
    return _ParquetLane(Path(directory), data, release.source_release if release else None)


@dataclass
class GwasDraftResult:
    """What one `draft_from_gwas` run drew, wrote and withheld, and what the pass then recorded."""

    #: `gwas_catalog_<release>`, or the bare lane when the lane states no release.
    dataset: str | None = None
    #: rsID → the reading that drew it (`inside`, `flank` or `trait`), for every rsID drafted or kept.
    drawn: dict[str, str] = field(default_factory=dict)
    #: Associations weighed: those the gene's rsIDs link to, or those naming the trait.
    associations: int = 0
    #: Association ids of haplotype and interaction associations, which draft nothing.
    multi_snp: list[str] = field(default_factory=list)
    #: Associations naming the trait with no rsID link, which draft nothing.
    unlinked: int = 0
    #: Associations above `max_p`, and those whose p-value the lane does not state (withheld from it).
    above_max_p: int = 0
    p_unknown: int = 0
    #: rsIDs a gene's context rows place with no stated `is_intergenic`/`is_closest_gene`, drawing nothing.
    context_unknown: list[str] = field(default_factory=list)
    #: rsIDs the gene reading drew that have no single-variant association left after the filters.
    without_association: list[str] = field(default_factory=list)
    #: rsIDs another authored table already names, reported and not stubbed.
    named_elsewhere: list[str] = field(default_factory=list)
    #: rsIDs drawn by a trait that lie inside no single gene, whose stub leaves `gene` empty.
    no_single_gene: list[str] = field(default_factory=list)
    report: DraftReport | None = None
    #: What the `gwas` pass did with the handed rsIDs; `None` on a dry run or when nothing was handed.
    effects: GwasResult | None = None
    #: The pass's failure, after the stubs were committed. The run is reported failed.
    effects_error: str | None = None
    #: The rsIDs handed to the pass: every rsID this run drew that the module now names.
    handed: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def added(self) -> int:
        """Stubs this run appended (or would append, on a dry run)."""
        return len(self.report.added) if self.report else 0

    @property
    def already_present(self) -> int:
        """Drawn rsIDs `variants.csv` already carries."""
        return len(self.report.already_present) if self.report else 0


def _module_rsids(spec_dir: Path) -> tuple[set[KeyRsid], set[KeyRsid]]:
    """The rsIDs `variants.csv` names (read raw: a stub's placeholder does not parse) and those other tables name."""
    in_variants: set[KeyRsid] = set()
    path = spec_dir / VARIANTS_CSV
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                text = (row.get("rsid") or "").strip()
                if text:
                    in_variants.add(key_rsid(text))
    try:
        subjects = collect_subjects(spec_dir, [], spec_genome_build(spec_dir), include_study_proxies=False)
    except EnrichmentError as exc:
        raise GwasDraftError(str(exc)) from exc
    elsewhere = {key_rsid(s.rsid) for s in subjects if s.rsid}
    return in_variants, elsewhere - in_variants


def _rsid_order(rsid: str) -> tuple[int, str]:
    digits = rsid[2:]
    return (int(digits), rsid) if digits.isdigit() else (0, rsid)


def _trait_id(trait: str) -> str:
    """A trait as the author typed it: a CURIE, or an ontology URI whose last segment is one."""
    token = trait.strip().rstrip("/").rpartition("/")[2]
    if not CURIE_PATTERN.match(token):
        raise GwasDraftError(f"--trait must be one ontology id such as EFO_0003949, got {trait!r}")
    return token


def _draw_gene(
    lane: GwasLane, gene: str, *, include_flank: bool, result: GwasDraftResult
) -> tuple[dict[str, str], dict[str, str]]:
    """rsID → reading, and rsID → the lane's spelling of the gene, for the gene reading(s) asked for."""
    readings: dict[str, str] = {}
    spelling: dict[str, str] = {}
    unknown: set[str] = set()
    for context in lane.gene_contexts(gene):
        if context.is_intergenic is False:
            readings[context.rsid] = READING_INSIDE
            spelling[context.rsid] = context.gene
        elif not include_flank:
            if context.is_intergenic is None:
                unknown.add(context.rsid)
        elif context.is_intergenic is True and context.is_closest_gene is True:
            readings.setdefault(context.rsid, READING_FLANK)
            spelling.setdefault(context.rsid, context.gene)
        elif context.is_intergenic is None or context.is_closest_gene is None:
            unknown.add(context.rsid)
    result.context_unknown = sorted(unknown - readings.keys(), key=_rsid_order)
    return readings, spelling


def _single_gene(lane: GwasLane, rsids: Iterable[str]) -> dict[str, str]:
    """rsID → the one gene it lies inside, for a trait's stubs; an rsID in several genes or none has no entry."""
    inside: dict[str, dict[str, str]] = {}
    for context in lane.rsid_contexts(sorted(rsids)):
        if context.is_intergenic is False:
            inside.setdefault(context.rsid, {}).setdefault(gene_key(context.gene), context.gene)
    return {rsid: next(iter(genes.values())) for rsid, genes in inside.items() if len(genes) == 1}


def draft_from_gwas(
    spec_dir: Path,
    *,
    gene: str | None = None,
    trait: str | None = None,
    include_flank: bool = False,
    max_p: float | None = None,
    max_variants: int = DEFAULT_MAX_VARIANTS,
    lane: GwasLane | None = None,
    reference: Path | None = None,
    declared_use: str = "unstated",
    mode: str = "best_effort",
    dry_run: bool = False,
) -> GwasDraftResult:
    """Append `variants.csv` stubs for a gene or a trait from the GWAS Catalog lane, then run the pass.

    Exactly one of `gene` and `trait`. `max_p` filters associations before variants are counted.
    `lane` is an opened `GwasLane`; without one, `reference` (or the environment) locates it.

    The pass then records **every** association of each handed rsID, as a module-wide `gwas` run
    would: other traits, associations above `max_p` and multi-SNP rows included. The filters decide
    which variants are drafted, never which effects are recorded for them. The handed set is every
    rsID this run drew that the module now names, already-present ones included, so a pass that failed
    on one lap is asked again on the next. `mode` is the pass's severity ladder.

    A dry run reports what it would add and runs no pass. An over-limit run raises before writing.
    """
    require_species(spec_dir, pass_name=draft_from_gwas.__name__)
    spec_dir = Path(spec_dir)
    if (gene is None) == (trait is None):
        raise GwasDraftError("name exactly one of --gene and --trait")
    if include_flank and gene is None:
        raise GwasDraftError("--include-flank reads a gene's flank and needs --gene")
    if max_p is not None and not 0 < max_p <= 1:
        raise GwasDraftError(f"--max-p must be a p-value in (0, 1], got {max_p}")
    if max_variants < 1:
        raise GwasDraftError(f"--max-variants must be at least 1, got {max_variants}")
    trait_id = _trait_id(trait) if trait is not None else None

    lane = lane if lane is not None else open_gwas_lane(reference)
    result = GwasDraftResult(dataset=release_dataset(GWAS_LANE, lane.release))
    # Refuse an unreadable licence table before the lane is read for rows (S98, RM231).
    commit_licence = licence_commit(
        sources=[GWAS_CATALOG_TERMS.source],
        spec_dir=spec_dir,
        dataset=result.dataset,
        declared_use=declared_use,
        error=GwasDraftError,
    )

    spelling: dict[str, str] = {}
    readings: dict[str, str] = {}
    associations: list[LaneAssociation] = []
    if trait_id is not None:
        associations = lane.associations_for_trait(trait_id)
    elif gene is not None:
        readings, spelling = _draw_gene(lane, gene, include_flank=include_flank, result=result)
        associations = lane.associations_for_rsids(sorted(readings)) if readings else []
    result.associations = len(associations)

    survivors: set[str] = set()
    for association in associations:
        if not association.rsids:
            result.unlinked += 1
        elif association.multi_snp:
            result.multi_snp.append(association.association_id)
        elif max_p is not None and association.p_value is None:
            result.p_unknown += 1
        elif max_p is not None and association.p_value is not None and association.p_value > max_p:
            result.above_max_p += 1
        else:
            survivors.update(association.rsids)
    if gene is not None:
        survivors &= readings.keys()
        result.without_association = sorted(readings.keys() - survivors, key=_rsid_order)
    else:
        readings = dict.fromkeys(survivors, READING_TRAIT)
        spelling = _single_gene(lane, survivors)

    in_variants, elsewhere = _module_rsids(spec_dir)
    result.named_elsewhere = sorted(survivors & elsewhere, key=_rsid_order)
    candidates = sorted(survivors - elsewhere, key=_rsid_order)
    adding = [rsid for rsid in candidates if rsid not in in_variants]
    if trait is not None:
        # Only a stub this run writes can leave `gene` empty; a row already carried keeps its own cell.
        result.no_single_gene = [rsid for rsid in adding if rsid not in spelling]
    if len(adding) > max_variants:
        raise GwasDraftError(
            f"{len(adding)} variant(s) would be drafted, over --max-variants {max_variants}; nothing was "
            f"written. Narrow the query with --max-p, or raise --max-variants."
        )

    partials: list[PartialRow] = []
    for rsid in candidates:
        cells: dict[str, object] = {"rsid": rsid, "gene": spelling.get(rsid)}
        refused = skip_reason(_PROVIDER, VariantRow, cells)
        if refused is not None:  # pragma: no cover - an rsID alone satisfies the model's identity rule
            raise GwasDraftError(f"{rsid}: {refused}")
        partials.append(
            PartialRow(
                model=VariantRow,
                cells={k: v for k, v in cells.items() if v is not None},
                stubbed=_STUBBED,
                match_on=_PROVIDER.match_on,
            )
        )
    result.drawn = {rsid: readings[rsid] for rsid in (*candidates, *result.named_elsewhere)}
    handed = sorted(result.drawn, key=_rsid_order)
    # Read the pass's slice of the lane before any table moves, so an unreadable payload refuses the
    # run whole rather than after the stubs are committed.
    client = lane.pass_client(handed) if handed and not dry_run else None
    if partials:
        result.report = append_partial_rows(
            spec_dir, VARIANTS_CSV, partials, dry_run=dry_run, before_commit=commit_licence
        )

    covered = result.report is not None and any(o.covered for o in result.report.outcomes)
    if not dry_run:
        result.notes.extend(
            record_draft_provenance(
                provider=_PROVIDER,
                sources=[GWAS_CATALOG_TERMS.source],
                spec_dir=spec_dir,
                dataset=result.dataset,
                covered=covered,
                drafted=bool(result.added),
                declared_use=declared_use,
                error=GwasDraftError,
            )
        )
        result.handed = handed
        if client is not None:
            try:
                result.effects = enrich_gwas(
                    spec_dir,
                    mode=mode,
                    client=client,
                    dataset=result.dataset,
                    declared_use=declared_use,
                    rsids=result.handed,
                )
            except GwasError as exc:
                result.effects_error = str(exc)
    result.notes.extend(_notes(result, gene=gene, trait=trait_id, max_p=max_p, dry_run=dry_run))
    return result


def _notes(
    result: GwasDraftResult, *, gene: str | None, trait: str | None, max_p: float | None, dry_run: bool
) -> list[str]:
    """One sentence per reason, never one per row; each names its examples."""
    notes: list[str] = []
    flank = sorted((r for r, reading in result.drawn.items() if reading == READING_FLANK), key=_rsid_order)
    if flank:
        notes.append(
            f"{len(flank)} variant(s) were drawn by the flank reading, between genes with {gene} the "
            f"closest, not inside it: {examples(flank)}"
        )
    if gene is not None:
        notes.append(
            "Associations that name a bare position carry no rsID link and cannot be drawn by gene: the "
            "gene reading runs through rsIDs."
        )
    if trait is not None:
        notes.append(
            f"{trait} was matched exactly. The lane holds no ontology hierarchy, so associations naming "
            f"a child term were not included."
        )
    if result.unlinked:
        notes.append(f"{result.unlinked} association(s) name no rsID link and drafted nothing.")
    if result.multi_snp:
        notes.append(
            f"{len(result.multi_snp)} haplotype or interaction association(s) drafted nothing, since one "
            f"stub per SNP would lose that they act together: {examples(result.multi_snp)}"
        )
    if result.above_max_p:
        notes.append(f"{result.above_max_p} association(s) above --max-p {max_p} drafted nothing.")
    if result.p_unknown:
        notes.append(
            f"{result.p_unknown} association(s) state no p-value the lane can read, so --max-p withheld them "
            f"rather than passing them."
        )
    if result.context_unknown:
        notes.append(
            f"{len(result.context_unknown)} rsID(s) have a context row for {gene} that does not say whether "
            f"they lie inside it, so they drew nothing: {examples(result.context_unknown)}"
        )
    if result.without_association:
        notes.append(
            f"{len(result.without_association)} rsID(s) lie in {gene} but have no single-variant "
            f"association left to draft from: {examples(result.without_association)}"
        )
    if result.named_elsewhere:
        notes.append(
            f"{len(result.named_elsewhere)} rsID(s) another table of this module already names were not "
            f"stubbed: {examples(result.named_elsewhere)}"
        )
    if result.already_present:
        notes.append(f"{result.already_present} rsID(s) variants.csv already carries were not stubbed again.")
    if result.no_single_gene:
        notes.append(
            f"{len(result.no_single_gene)} stub(s) leave gene empty: the variant lies inside no single "
            f"gene by Ensembl's mapping: {examples(result.no_single_gene)}"
        )
    if result.added:
        verb = "would carry" if dry_run else "carry"
        notes.append(
            f"{result.added} stub(s) {verb} the placeholder in genotype, state and conclusion. An "
            f"association says an allele goes with a trait, never what a genotype means for a person, "
            f"so those cells are yours to write before the module compiles."
        )
    if result.effects is not None:
        notes.append(
            "The gwas pass recorded every association of each handed rsID, as a module-wide run would: "
            "other traits and associations above --max-p included."
        )
    if result.effects_error is not None:
        notes.append(
            f"The stubs were written and the gwas pass then failed: {result.effects_error}. Run "
            f"draft-gwas again: it adds no stub twice and asks the pass again."
        )
    return notes
