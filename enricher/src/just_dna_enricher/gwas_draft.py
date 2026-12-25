"""Start a module from a gene or a trait: `variants.csv` stubs from the GWAS Catalog lane (RM608).

PROPOSAL_0_14_PT2 § 2. `draft-gwas SPEC --gene APOE` or `--trait EFO_0003949` reads the offline
`gwas_catalog` lane only (RM607, PT2 § 1), writes one `variants.csv` stub per rsID it draws, and then
hands those rsIDs to the `gwas` pass, which writes `gwas_effects.csv`. **The table keeps one writer**:
this module writes no effect row, so a module drafted here and one enriched later hold the same rows.

**A stub is identity and nothing else.** It carries `rsid` and, for an inside hit or a trait hit
inside a single gene, `gene`. A flank stub leaves `gene` empty. The cells `genotype`, `state` and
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

**One reader of the lane.** The lane is RM607's, opened by `gwas_catalog.open_gwas_catalog` and read
through its functions only: contexts by gene and by rsID, and every link row of the associations an
rsID or a trait matches. The effects are the `gwas` pass's, run `offline` over the same lane directory,
so a drafted module's `gwas_effects.csv` is the one `gwas --offline` writes. No lane on this machine
refuses as nobody-asked; a lane that cannot answer refuses with the reader's reason, before any table
moves.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler.load import spec_csv_reader
from just_dna_compiler.draft import DraftReport, PartialRow, append_partial_rows
from just_dna_format.keys import CURIE_PATTERN, KeyRsid, key_rsid
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import gene_key
from pydantic.config import JsonDict

from just_dna_enricher.drafting import (
    DRAFT_PROVIDERS,
    licence_commit,
    record_draft_provenance,
    skip_reason,
)
from just_dna_enricher.enrich import EnrichmentError, collect_subjects, spec_genome_build
from just_dna_enricher.gwas import GwasError, GwasResult, enrich_gwas
from just_dna_enricher.gwas_catalog import (
    LINKED_RSID_COLUMN,
    GenomicContext,
    GwasCatalogLane,
    GwasCatalogLaneError,
    open_gwas_catalog,
    read_association_links,
    read_gene_contexts,
    read_rsid_contexts,
    read_trait_association_links,
)
from just_dna_enricher.licensing import GWAS_CATALOG_TERMS
from just_dna_enricher.locations import GWAS_CATALOG_CACHE_VAR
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

#: How a variant was drawn, one word per reading, so the report can say which drew each.
READING_INSIDE = "inside"
READING_FLANK = "flank"
READING_TRAIT = "trait"


class GwasDraftError(RuntimeError):
    """A GWAS draft could not be attempted, or was refused before anything was written."""


@dataclass(frozen=True)
class _Association:
    """One association as the drafter weighs it: its linked rsIDs, p-value and shape.

    `rsids` is empty for an association whose SNP link names no rsID. `p_value` is the queryable
    number read from the curated mantissa/exponent pair where the lane has one, else from `p_value`,
    and `None` when neither is stated. `multi_snp` is true for a haplotype or interaction association,
    and for any association with more than one SNP row, a bare-position link counted.
    """

    association_id: str
    rsids: tuple[str, ...]
    p_value: float | None
    multi_snp: bool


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


def _associations(rows: list[JsonDict]) -> list[_Association]:
    """Fold the lane's link rows, one per (association, SNP link), into one `_Association` each."""
    linked: dict[str, set[str]] = {}
    unlinked_snps: dict[str, int] = {}
    facts: dict[str, tuple[float | None, bool]] = {}
    for row in rows:
        key = _text(row.get("association_id"))
        if key is None:
            continue
        linked.setdefault(key, set())
        rsid = _text(row.get(LINKED_RSID_COLUMN))
        if rsid:
            linked[key].add(key_rsid(rsid))
        else:
            # A SNP link naming a bare position is still one of the association's SNPs.
            unlinked_snps[key] = unlinked_snps.get(key, 0) + 1
        shaped = _flag(row.get("multi_snp_haplotype")) is True or _flag(row.get("snp_interaction")) is True
        previous = facts.get(key)
        facts[key] = (
            _queryable_p(row.get("p_value"), row.get("pvalue_mantissa"), row.get("pvalue_exponent")),
            shaped or (previous is not None and previous[1]),
        )
    return [
        _Association(
            association_id=key,
            rsids=tuple(sorted(linked[key])),
            p_value=facts[key][0],
            multi_snp=facts[key][1] or len(linked[key]) + unlinked_snps.get(key, 0) > 1,
        )
        for key in sorted(linked)
    ]


def _cannot_answer(exc: GwasCatalogLaneError) -> GwasDraftError:
    """The draft's refusal for a lane RM607's reader says cannot answer, carrying the reader's reason."""
    return GwasDraftError(f"the GWAS Catalog lane cannot answer, so nothing was drafted: {exc}")


def _open_lane(reference: Path | None) -> GwasCatalogLane:
    """RM607's lane at `reference`, `$JUST_DNA_GWAS_CATALOG_CACHE` or the shared base, or the refusal.

    No lane is nobody asked, which is not the Catalog holding nothing; a lane that cannot answer
    refuses with the reader's own reason. Neither may become an empty draft.
    """
    try:
        lane = open_gwas_catalog(reference)
    except GwasCatalogLaneError as exc:
        raise _cannot_answer(exc) from exc
    if lane is None and reference is not None:
        raise GwasDraftError(
            f"no GWAS Catalog lane at {reference}: it holds no readable payload with its release record, so "
            f"nothing was drafted. Build one with gwas-catalog-build."
        )
    if lane is None:
        raise GwasDraftError(
            f"no GWAS Catalog lane on this machine, so nothing was drafted. Build one, or point at one "
            f"with --lane or ${GWAS_CATALOG_CACHE_VAR}. Nobody-asked is not the Catalog holding nothing."
        )
    return lane


@dataclass
class GwasDraftResult:
    """What one `draft_from_gwas` run drew, wrote and withheld, and what the pass then recorded."""

    #: `gwas_catalog_<release>`, the label of the lane the run read.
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
    #: Of those, the rsIDs drawn as flank hits (between genes, this one closest), not inside the gene.
    without_association_flank: list[str] = field(default_factory=list)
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
        with spec_csv_reader(path, error=GwasDraftError) as reader:
            for row in reader:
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


def _placed(contexts: Iterable[GenomicContext]) -> list[tuple[KeyRsid, str, bool | None, bool | None]]:
    """The lane's context rows as `(rsID key, gene as the lane spells it, is_intergenic, is_closest_gene)`.

    A row naming no rsID or no gene places nothing and is dropped.
    """
    out: list[tuple[KeyRsid, str, bool | None, bool | None]] = []
    for context in contexts:
        rsid, symbol = _text(context.rs_id), _text(context.gene)
        if rsid and symbol:
            out.append((key_rsid(rsid), symbol, _flag(context.is_intergenic), _flag(context.is_closest_gene)))
    return out


def _draw_gene(
    lane: GwasCatalogLane, gene: str, *, include_flank: bool, result: GwasDraftResult
) -> tuple[dict[str, str], dict[str, str]]:
    """Map rsIDs to readings, and only inside hits to the lane's spelling of the gene."""
    readings: dict[str, str] = {}
    spelling: dict[str, str] = {}
    unknown: set[str] = set()
    for rsid, symbol, intergenic, closest in _placed(read_gene_contexts(lane, [gene])):
        if gene_key(symbol) != gene_key(gene):
            continue
        if intergenic is False:
            readings[rsid] = READING_INSIDE
            spelling[rsid] = symbol
        elif not include_flank:
            if intergenic is None:
                unknown.add(rsid)
        elif intergenic is True and closest is True:
            # Proximity draws the stub but cannot supply its gene. An inside hit wins in either order.
            readings.setdefault(rsid, READING_FLANK)
        elif intergenic is None or closest is None:
            unknown.add(rsid)
    result.context_unknown = sorted(unknown - readings.keys(), key=_rsid_order)
    return readings, spelling


def _single_gene(lane: GwasCatalogLane, rsids: Iterable[str]) -> dict[str, str]:
    """rsID → the one gene it lies inside, for a trait's stubs; an rsID in several genes or none has no entry."""
    inside: dict[str, dict[str, str]] = {}
    for rsid, symbol, intergenic, _ in _placed(read_rsid_contexts(lane, sorted(rsids))):
        if intergenic is False:
            inside.setdefault(rsid, {}).setdefault(gene_key(symbol), symbol)
    return {rsid: next(iter(genes.values())) for rsid, genes in inside.items() if len(genes) == 1}


def draft_from_gwas(
    spec_dir: Path,
    *,
    gene: str | None = None,
    trait: str | None = None,
    include_flank: bool = False,
    max_p: float | None = None,
    max_variants: int = DEFAULT_MAX_VARIANTS,
    reference: Path | None = None,
    declared_use: str = "unstated",
    mode: str = "best_effort",
    dry_run: bool = False,
) -> GwasDraftResult:
    """Append `variants.csv` stubs for a gene or a trait from the GWAS Catalog lane, then run the pass.

    Exactly one of `gene` and `trait`. `max_p` filters associations before variants are counted.
    `reference` (or the environment) locates the lane; every read of it goes through `gwas_catalog`.

    The pass then records **every** association of each handed rsID, as a module-wide `gwas` run
    would: other traits, associations above `max_p` and multi-SNP rows included. The filters decide
    which variants are drafted, never which effects are recorded for them. The handed set is every
    rsID this run drew that the module now names, already-present ones included, so a pass that failed
    on one lap is asked again on the next. `mode` is the pass's severity ladder. The pass runs
    `offline` over the directory this run read, always: the draft reads the lane only, and a run never
    mixes the lane with the live Catalog (PROPOSAL_0_14_PT2 § 1). A pass that raises, or that skips
    because the lane could not answer it, is `effects_error` after the stubs committed.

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

    lane = _open_lane(reference)
    result = GwasDraftResult(dataset=lane.dataset)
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
    associations: list[_Association] = []
    try:
        if trait_id is not None:
            associations = _associations(read_trait_association_links(lane, trait_id))
        elif gene is not None:
            readings, spelling = _draw_gene(lane, gene, include_flank=include_flank, result=result)
            associations = _associations(read_association_links(lane, sorted(readings)))
    except GwasCatalogLaneError as exc:
        raise _cannot_answer(exc) from exc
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
        result.without_association_flank = sorted(
            (r for r in result.without_association if readings[r] == READING_FLANK), key=_rsid_order
        )
    else:
        readings = dict.fromkeys(survivors, READING_TRAIT)
        try:
            spelling = _single_gene(lane, survivors)
        except GwasCatalogLaneError as exc:
            raise _cannot_answer(exc) from exc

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
        if handed:
            _run_pass(spec_dir, lane, handed, mode=mode, declared_use=declared_use, result=result)
    result.notes.extend(_notes(result, gene=gene, trait=trait_id, max_p=max_p, dry_run=dry_run))
    return result


def _run_pass(
    spec_dir: Path,
    lane: GwasCatalogLane,
    handed: list[str],
    *,
    mode: str,
    declared_use: str,
    result: GwasDraftResult,
) -> None:
    """The `gwas` pass over `handed`, offline over the lane this run read; its outcome goes on `result`."""
    try:
        effects = enrich_gwas(
            spec_dir,
            mode=mode,
            offline=True,
            gwas_catalog_cache=lane.directory,
            dataset=lane.dataset,
            declared_use=declared_use,
            rsids=handed,
        )
    except GwasError as exc:
        result.effects_error = str(exc)
        return
    if effects.skipped_offline:
        # Nobody was asked, which is a failure of this run, never a pass that found nothing.
        result.effects_error = effects.skipped_reason or "the gwas pass asked nobody"
        return
    result.effects = effects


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
        # A flank hit lies between genes with this one closest, never inside it (RM704's residual).
        flank_hits = len(result.without_association_flank)
        where = (
            f"lie in {gene}"
            if not flank_hits
            else f"lie in {gene} or have it as their closest gene ({flank_hits} of them)"
        )
        notes.append(
            f"{len(result.without_association)} rsID(s) {where} but have no single-variant "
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
