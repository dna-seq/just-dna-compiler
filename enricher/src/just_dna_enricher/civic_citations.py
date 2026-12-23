"""RM160 — the citations a CIViC variant carries that no dated file can reach, and the canary on them.

`civic build` reads a dated bulk release; RM169 widened that as far as a dated file can go. The one
thing left over is structural: the wider basis comes from a VCF, a VCF record needs a POS, and CIViC
publishes no GRCh37 coordinate for a variant it names as a class of event or as a legacy notation. So
the submitted evidence attached to those variants is published on exactly one surface, the GraphQL
API, and ten records' citations are unreachable from every file the builder reads. Variant 1955 is the
worked case: its only evidence for the numbering convention that would settle its identity is EID
9969 (PMID 12202531, free full text), submitted, in the API and in no file.

**What lands, and where.** A recovered citation is a `studies.csv` row — the authored table that holds
an `(rsid, pmid)` evidence link — and nothing writes `literature.csv` here. That is the pairing the
format already has: `literature.csv` is the *derived* article table, produced by the `literature` pass
from the PMIDs `studies.csv` names, and an article row nothing cites is dropped from the artifact
(`@uncited-literature-dropped`). Writing one here would either duplicate that pass or add a row the
compiler discards; drafting the citing row and letting `literature` fill the article is the shape that
works in both directions.

**Three ways a module row reaches a CIViC variant id, and the third exists because the first two miss
the motivating class.** The snapshot's own coordinate join is the ordinary route, through
`clinical.comparison_plan` so this lane asks about the same alleles the other CIViC leg does. The
curated name-identity table (`civic_identities`) is how a variant whose identity CIViC publishes only
inside its `name` is reachable at all. Neither reaches variant 1955 — it is one of the two records the
identity round could **not** resolve, which is why its citations mattered in the first place — so
`--variant-id` asks about a variant id directly and writes a **module-level** citation row, which
`StudyRow` has permitted since RM47: a row may name no variant and ground the module instead.

**`status` rides as `confidence`/`confidence_unit`, unconverted.** CIViC's own instrument named rather
than translated into a house grade, so an accepted row and a submitted row are not the same row once
both are in the file. Where several evidence items cite one paper and their statuses disagree, the
confidence is **withheld** rather than picked: the value is unknown, and unknown is never written down
as an answer.

**Rejected evidence is not drafted.** `status: ALL` returns items CIViC's editors threw out, and a
citation whose every item is rejected is content the source itself has repudiated — counted with its
own reason, never silently dropped, and never written into a module as though the source stood behind
it. Where a rejected item sits beside a live one for the same paper, the live ones decide the row.

**The pin, and why it is on the `SourceRow`.** Every drafted row records when the API was asked and on
what basis — `fetched_at` and `dataset` on the `(civic, literature)` row — rather than restating a
timestamp inside each `conclusion`. A prose timestamp would put the moment of the read into
`content_signature`, and a moment is not a claim about a variant. The pin records the ask that first
put a recovered citation into this module: `merge_sources_csv` is never-clobber by design, so a later
run adding more rows does not move it. That is a floor on *not asked since*, and
`check_evidence_status_currency` below is what closes the gap — it re-asks and reports what moved.

**The canary never gates.** A source re-curating its own evidence is not an authoring error
(`@a-source-recuring-is-not-a-strict-matter`), so both findings warn in both modes. It is also a
different question from `dataset_currency`, which asks which *release* a table came from; this one
asks whether a per-item judgement has moved, and the two currency findings stay apart.
"""

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict

from just_dna_compiler.compiler import load_csv_rows, restamp_for_build
from just_dna_compiler.draft import DraftReport, PartialRow, append_partial_rows
from just_dna_format.base import derive_variant_key
from just_dna_format.resolution import ResolutionRow
from just_dna_format.sources import SourceRow
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.spelling import fold_chrom

from just_dna_enricher.civic_api import (
    CIVIC_STATUS_UNIT,
    CivicApiClient,
    CivicApiError,
    CivicApiUnavailable,
    CivicEvidenceItem,
)
from just_dna_enricher.civic_identities import CIVIC_NAME_IDENTITIES
from just_dna_enricher.civic_refutation import civic_snapshot_rows
from just_dna_enricher.clinical import _incomplete_detail, comparison_plan
from just_dna_enricher.events import ReadWindow
from just_dna_enricher.licensing import (
    CIVIC_TERMS,
    merge_sources_file,
    require_sources_file,
    sidecar_path,
)
from just_dna_enricher.net import aggregate_reason, could_not_ask_reason
from just_dna_enricher.parquet_reads import _text_cell
from just_dna_enricher.pass_species import _require_species
from just_dna_enricher.sequences import _Allele, _event_spellings
from just_dna_enricher.verification import examples

logger = logging.getLogger(__name__)


class CivicCitationsError(RuntimeError):
    """This lane could not do its job — an unreadable licence table, a spec it cannot write into.

    Its own type rather than the client's: a caller of the pass is told to catch this, and letting
    `CivicApiError` out would make an outage and a broken module indistinguishable at the handler
    (`@client-exception-contract`). The API's own failures never reach here — they are recorded per
    subject as `unreachable`, which is the withhold rather than a raise.
    """


#: The layer a recovered citation contributes to. **`literature`, not `annotation`, and not a new
#: source name.** `(civic, annotation)` is `civic_draft`'s slot and a second surface may not claim it
#: (`@write-the-sourcerow`); a `civic_api` source would publish a *route* as a licensed body, which is
#: the overloading `@source-vs-authority` fixed in `gene_metrics.csv`. `literature` is what this pass
#: really supplies and is one of the two layers the compiler's orphan check exempts, so a module that
#: carries `studies.csv` rows does not warn `source_row_unused` for it.
CIVIC_CITATION_LAYER = "literature"

#: What `SourceRow.dataset` records for a row drafted off the API. The API publishes no release to
#: name, so the label names the **surface and the filter** instead — which is the honest answer, and
#: it keeps `dataset_currency` on `unsupported` rather than comparing a basis label against a date
#: (`@currency-asks-the-source-not-the-cache`).
CIVIC_API_DATASET = "civic_api:status=ALL"

#: How a module row reached a CIViC variant id. Closed (Principle 6), and the three are not
#: interchangeable: the first is the snapshot speaking, the second is a curated answer to a *name*,
#: and the third is an operator naming an id this workspace could not reach either way.
VALID_CIVIC_CITATION_ROUTES: frozenset[str] = frozenset(
    {"snapshot_coordinate", "curated_name_identity", "requested"}
)

#: Why a citation CIViC published was not drafted. Counted per reason rather than warned per row, the
#: aggregation rule this tier applies everywhere, and each one is cleared by a different thing.
CIVIC_CITATION_WITHHELD_REASONS: tuple[str, ...] = (
    # The evidence item's source is an ASCO/ASH abstract or another non-PubMed record: its
    # `citationId` is a real identifier in a namespace `pmid` is not (`@pmid-vs-pmcid`).
    "not_a_pubmed_source",
    # Every item citing this paper was rejected by CIViC's editors. The source repudiated it.
    "rejected_by_source",
)

#: One code per sentence, naming the finding rather than the emission site
#: (`@warning-code-names-the-finding`). **Deliberately not members of `VALID_WARNING_CODES`**: that
#: vocabulary is the *compiler's*, and its guard asserts every member is a code some compiler check
#: builds — an enricher finding reaches a compile through the attestation and is restated there.
#: `civic_refutation` carries the same pair of constants for the same reason.
CIVIC_STATUS_MOVED: str = "civic_evidence_status_moved"
CIVIC_CITATION_ADDED: str = "civic_citation_added"

#: The identity columns a recovered citation is matched on. **One constant tuple for the whole batch**
#: — `append_partial_rows` builds its covered-set from the first partial's `match_on` and compares
#: every signature against it, so a batch mixing arities re-adds its rows every lap
#: (`@match-on-is-per-batch`). A module-level row compares as four empty cells plus its PMID, which is
#: exactly right: two module-level rows citing one paper are one citation.
_MATCH_ON: tuple[str, ...] = ("rsid", "chrom", "start", "ref", "pmid")


class CitationIdentity(TypedDict, total=False):
    """The rsID or coordinate cells a CIViC citation inherits from its subject."""

    rsid: str
    chrom: str | None
    start: int | None
    ref: str | None


@dataclass(frozen=True)
class CivicSubject:
    """One CIViC variant this run can ask about, and the module row it was reached from.

    The identity cells are the *authored* row's, not the snapshot's: they are what the drafted
    citation carries, so a re-run matches on the same signature and appends nothing. A `requested`
    subject carries none of them — it grounds the module rather than a variant.
    """

    variant_id: int
    route: str
    rsid: str | None = None
    chrom: str | None = None
    start: int | None = None
    ref: str | None = None
    civic_name: str | None = None

    @property
    def identity_cells(self) -> CitationIdentity:
        """The identity a drafted citation carries — **rsID, or the coordinate, never both**.

        A study row must carry the *same* identity its variant row got, which is the rule
        `clinvar_draft` states in its own comment after the compiler's orphan check found it on the
        first real panel. It matters twice here. A row written with rsID *and* coordinate has a
        different `match_on` signature from the rsID-only rows `civic_draft` and `clinvar_draft`
        write, so one lane's citation would not recognise the other's and the file would grow a
        second row under the same `(variant_key, pmid)` — `duplicate_study_citation` on every module
        that ran both. And the pair would state a locus twice where the model already derives one.
        """
        if self.rsid:
            return {"rsid": self.rsid}
        return {"chrom": self.chrom, "start": self.start, "ref": self.ref}

    @property
    def study_key(self) -> str | None:
        """The `variant_key` a citation drafted for this subject will carry, or `None`.

        The same derivation `StudyRow.variant_key` runs, over the same cells, so the canary joins on
        what the model computes rather than on a tuple of raw cells this module spells its own way.
        `None` for a `requested` subject: it names no variant, so its citations ground the module.
        """
        cells = self.identity_cells
        if not (cells.get("rsid") or cells.get("chrom")):
            return None
        # The cells are CIViC's, unvalidated: fold the contig and the rsID's case as `StudyRow` stores them (RM543).
        rsid = cells.get("rsid")
        chrom = cells.get("chrom")
        return derive_variant_key(
            rsid.strip().lower() if isinstance(rsid, str) and rsid.strip() else rsid,
            fold_chrom(chrom) if isinstance(chrom, str) else chrom,
            cells.get("start"),
            cells.get("ref"),
        )

    def restate(self) -> str:
        """`CIViC variant 1955 (VHL P71fs (c.211insT))` — what a line puts in front of an author."""
        return f"CIViC variant {self.variant_id}" + (f" ({self.civic_name})" if self.civic_name else "")


@dataclass
class CivicCitationsResult:
    """What one `civic citations` run asked, drafted and withheld."""

    #: CIViC variants this run put a question about.
    subjects: list[CivicSubject] = field(default_factory=list)
    #: Authored rows that resolved to a locus no route mapped onto a CIViC variant. Asked of the
    #: module, answered by nothing — not the same as a variant CIViC has no evidence for.
    unmapped_rows: int = 0
    #: Subjects the API could not be asked about, with the reason. Never folded into "nothing found".
    unreachable: dict[int, str] = field(default_factory=dict)
    #: Distinct PubMed citations the API returned across every subject.
    citations_seen: int = 0
    withheld: dict[str, int] = field(default_factory=dict)
    #: Rows drafted with the confidence cell empty because the live items disagreed about the status.
    confidence_withheld: int = 0
    reports: list[DraftReport] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    sources: list[SourceRow] = field(default_factory=list)
    offline: bool = False

    @property
    def added(self) -> int:
        return sum(len(report.added) for report in self.reports)

    @property
    def asked(self) -> int:
        """Subjects the API really answered about — the denominator any count here is out of."""
        return len([s for s in self.subjects if s.variant_id not in self.unreachable])


# ── mapping a module onto CIViC variant ids ─────────────────────────────────────────────────────


def read_module(spec_dir: Path, *, genome_build: str) -> tuple[list[VariantRow], list[ResolutionRow]]:
    """The two authored/injected tables this lane joins on, loaded the way every other reader does.

    **The build re-stamp is not optional** (`@restamp-for-build`). `VariantRow._freeze_identity` runs
    at construction, where the module's yaml is not in scope, so every row comes back keyed for
    GRCh38; the compiler fixes that after load at both of its sites and `enrich` at its own. A reader
    that skipped it would join a GRCh37 module's rows against a table keyed differently and silently
    match nothing.

    `genome_build` is the caller's, not this function's: `enrich` already holds the module's declared
    build and the CLI reads it with `enrich.spec_genome_build`, and importing that here would make the
    two modules import each other.

    A missing table is an empty list rather than an error: a module with no `resolution.csv` has
    nothing this lane can place, which the caller reports as a subject it could not map.
    """
    spec_dir = Path(spec_dir)
    variants: list[VariantRow] = []
    variants_path = spec_dir / "variants.csv"
    if variants_path.exists():
        variants, errors, _ = load_csv_rows(variants_path, VariantRow, "variants.csv")
        if errors:
            raise CivicCitationsError(f"variants.csv is invalid: {errors[0]}")
        restamp_for_build(variants, genome_build)
    resolution: list[ResolutionRow] = []
    resolution_path = sidecar_path(spec_dir, "resolution.csv", error=CivicCitationsError)
    if resolution_path.exists():
        resolution, errors, _ = load_csv_rows(resolution_path, ResolutionRow, resolution_path.name)
        if errors:
            raise CivicCitationsError(f"existing {resolution_path.name} is invalid: {errors[0]}")
    return variants, resolution


def read_studies(spec_dir: Path) -> list[StudyRow] | None:
    """The module's citation table, `[]` when it carries none, or `None` when it will not parse — and
    never fatal. `None` is not `[]` (RM361): a table that could not be read holds citations nobody
    looked at, and reading it as empty published the check as *nothing to check*.

    A table that will not parse is logged and read as empty rather than raised, because the one caller
    is a **read-only check** folded into a pass that has other work to do: `enrich` would otherwise
    start failing on a module whose `studies.csv` it never used to open, and the compiler is where an
    invalid authored table is diagnosed. `litvar._read_table` takes the same line for the same reason.
    """
    path = Path(spec_dir) / "studies.csv"
    if not path.exists():
        return []
    rows, errors, _ = load_csv_rows(path, StudyRow, "studies.csv")
    if errors:
        logger.warning(
            "studies.csv could not be read (%s), so no recorded CIViC citation was re-asked about; "
            "the compiler reports this table's own errors.",
            errors[0],
        )
        return None
    return rows


_VariantIds = dict[_Allele, dict[int, str | None]]


def _snapshot_variant_ids(reference: Path | None) -> _VariantIds:
    """`(chrom, start, ref, alt)` → `(civic variant id, name)` from a built snapshot.

    Each distinct id is retained, with its first-seen name, so the mapping is deterministic in the snapshot's own row order (Principle 7).
    A snapshot row with no coordinate is unreachable from an authored one and is simply absent here.
    """
    out: _VariantIds = {}
    if reference is None:
        return out
    try:
        rows = civic_snapshot_rows(reference)
    except OSError as exc:
        # Said, never silent (RM432): a mistyped `--civic-snapshot` used to map every variant from the
        # curated table alone while the operator believed the snapshot had been read.
        logger.warning(
            "CIViC snapshot at %s could not be read (%s); variants are mapped from the curated name "
            "identities alone this run.",
            reference,
            exc,
        )
        return out
    for row in rows:
        chrom, start, ref, alt = row.get("chrom"), row.get("start"), row.get("ref"), row.get("alt")
        variant_id = row.get("variant_id")
        if chrom and start is not None and ref and alt and variant_id is not None:
            ids = out.setdefault((str(chrom), int(start), str(ref), str(alt)), {})
            ids.setdefault(int(variant_id), _text_cell(row.get("variant_name")))
    return out


def _curated_variant_ids() -> _VariantIds:
    """The same mapping from the curated name-identity table, which needs no snapshot at all.

    This is the route that exists *because* the snapshot cannot carry these rows: every identity in
    that table was read out of a CIViC variant's own `name`, for a record CIViC publishes no
    identifier for. Built from the shipped tuple rather than restated, so the two cannot drift.
    """
    out: _VariantIds = {}
    for row in CIVIC_NAME_IDENTITIES:
        for key in row._recorded_spellings():
            out.setdefault(key, {})[row.variant_id] = row.name
    return out


def plan_subjects(
    variants: Sequence[VariantRow],
    resolution_rows: Sequence[ResolutionRow],
    *,
    reference: Path | None,
    read_window: ReadWindow | None = None,
    requested: Iterable[int] = (),
) -> tuple[list[CivicSubject], int]:
    """`(subjects, authored rows that mapped to no CIViC variant)`.

    Matching goes through `comparison_plan`, the same resolved-coordinate route the ClinVar
    cross-check and the CIViC refutation leg use, so every CIViC question in this tier is asked about
    the same alleles — never about an rsID, which is position-level and would ask about a locus rather
    than an allele.

    The snapshot is consulted first and the curated table second, because the snapshot is the source
    speaking for itself and the curated table is this workspace's reading of a name. A row matching
    both gets the snapshot's answer and the route says so.
    """
    subjects, unmapped, _ = _plan_subjects(
        variants, resolution_rows, reference=reference, requested=requested, read_window=read_window
    )
    return subjects, unmapped


def _plan_subjects(
    variants: Sequence[VariantRow],
    resolution_rows: Sequence[ResolutionRow],
    *,
    reference: Path | None,
    read_window: ReadWindow | None,
    requested: Iterable[int] = (),
) -> tuple[list[CivicSubject], int, list[tuple[str | None, str, str]]]:
    from_snapshot = _snapshot_variant_ids(reference)
    curated = _curated_variant_ids()
    subjects: list[CivicSubject] = []
    seen: set[tuple[int, str | None]] = set()
    unmapped = 0
    incomplete: list[tuple[str | None, str, str]] = []
    # Every authored row that resolves to a locus is a candidate: a citation is about the variant, not
    # about any one cell of it, so there is no authored column to cross-examine here.
    plan, wanted, _no_alt = comparison_plan(
        list(variants), list(resolution_rows), authored=lambda variant: variant.variant_key
    )
    queries = {target: _event_spellings(target, read_window) for target in wanted}
    for entry in plan:
        matched = False
        reasons: set[str] = set()
        for target in entry.targets:
            keys, reason = queries[target]
            for route, mapping in (
                ("snapshot_coordinate", from_snapshot),
                ("curated_name_identity", curated),
            ):
                ids = {vid: name for key in keys for vid, name in mapping.get(key, {}).items()}
                if not ids:
                    continue
                for variant_id, name in ids.items():
                    subject = CivicSubject(
                        variant_id=variant_id,
                        route=route,
                        rsid=entry.variant.rsid,
                        chrom=entry.variant.chrom,
                        start=entry.variant.start,
                        ref=entry.variant.ref,
                        civic_name=name,
                    )
                    key = (variant_id, subject.study_key)
                    if key not in seen:
                        seen.add(key)
                        subjects.append(subject)
                matched = True
                break
            else:
                if reason:
                    reasons.add(reason)
        if reasons:
            variant = entry.variant
            study_key = derive_variant_key(variant.rsid, variant.chrom, variant.start, variant.ref)
            incomplete.append((study_key, entry.subject[0], " and ".join(sorted(reasons))))
        elif not matched:
            unmapped += 1
    for variant_id in requested:
        # An operator naming an id directly. It carries no identity cells, so its citations ground the
        # module — the shape `StudyRow` has permitted since RM47, and the only route that reaches a
        # variant neither the snapshot nor the curated table can place.
        subject = CivicSubject(variant_id=int(variant_id), route="requested")
        key = (subject.variant_id, subject.study_key)
        if key not in seen:
            seen.add(key)
            subjects.append(subject)
    return subjects, unmapped, incomplete


# ── drafting ────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class RecoveredCitation:
    """One PubMed citation a CIViC variant carries, and every live item behind it."""

    subject: CivicSubject
    pmid: str
    items: tuple[CivicEvidenceItem, ...]

    @property
    def status(self) -> str | None:
        """The one status every live item agrees on, or `None` when they do not.

        Withheld rather than resolved. Two items that disagree about whether an editor has signed this
        paper's evidence off state two facts, and picking one would publish a guess in a column whose
        whole purpose is to carry the source's own word.
        """
        statuses = {item.status for item in self.items}
        return statuses.pop() if len(statuses) == 1 else None

    def conclusion(self) -> str:
        """The prose beside the row. Deterministic, and deliberately carrying no timestamp.

        When the API was asked is on the `SourceRow`; putting it here would fold the moment of a read
        into `content_signature`, where only claims belong.
        """
        ordered = sorted(self.items, key=lambda item: item.evidence_id)
        if len({item.variant_id for item in ordered}) > 1:
            named = [f"CIViC variant {item.variant_id}, {item.restate()}" for item in ordered]
            evidence = f"{len(named)} evidence items: {examples(named)}"
        else:
            quoted = ", ".join(item.restate() for item in ordered)
            evidence = f"{self.subject.restate()}: {quoted}"
        return (
            f"{evidence}. Recovered from CIViC's GraphQL API, which "
            f"publishes evidence at every curation status; the dated bulk release does not carry it."
        )


def _citations(
    answers: Sequence[tuple[CivicSubject, Sequence[CivicEvidenceItem]]],
) -> tuple[list[RecoveredCitation], dict[str, int]]:
    """Group one variant's items into citations, with what was withheld and why.

    Grouped by PMID because that is `studies.csv`'s grain — a `(variant_key, pmid)` pair is one row,
    and five evidence items citing one paper (CIViC 6418-6422 all cite PMID 17661816) are one
    citation with three items behind it, not three rows the compiler would then call duplicates.
    """
    withheld = dict.fromkeys(CIVIC_CITATION_WITHHELD_REASONS, 0)
    by_pmid: dict[str, list[CivicEvidenceItem]] = {}
    sources: dict[int, CivicSubject] = {}
    distinct: dict[tuple[int, str, str | None], CivicEvidenceItem] = {}
    for subject, items in answers:
        for item in items:
            sources.setdefault(item.variant_id, subject)
            distinct.setdefault((item.evidence_id, item.status, item.pmid), item)
    for item in distinct.values():
        pmid = item.pmid
        if pmid is None:
            withheld["not_a_pubmed_source"] += 1
            continue
        by_pmid.setdefault(pmid, []).append(item)
    citations: list[RecoveredCitation] = []
    for pmid, group in by_pmid.items():
        live = [item for item in group if item.status != "rejected"]
        if not live:
            withheld["rejected_by_source"] += 1
            continue
        citations.append(RecoveredCitation(sources[live[0].variant_id], pmid, tuple(live)))
    return citations, withheld


def _study_partial(citation: RecoveredCitation) -> PartialRow:
    """One recovered citation as the authored cells this pass is willing to state.

    Nothing is stubbed: every cell here is a fact the source published, and the row is complete as it
    stands — a citation row grounds a claim, it does not make one, so there is no decision left for a
    human to fill in.
    """
    subject = citation.subject
    status = citation.status
    cells: dict[str, object] = {
        **subject.identity_cells,
        "pmid": citation.pmid,
        "conclusion": citation.conclusion(),
    }
    if status is not None:
        cells["confidence"] = status
        cells["confidence_unit"] = CIVIC_STATUS_UNIT
    return PartialRow(
        model=StudyRow,
        cells={k: v for k, v in cells.items() if v is not None},
        stubbed=(),
        match_on=_MATCH_ON,
    )


def draft_civic_citations(
    spec_dir: Path,
    *,
    variants: Sequence[VariantRow],
    resolution_rows: Sequence[ResolutionRow],
    reference: Path | None,
    requested: Iterable[int] = (),
    read_window: ReadWindow | None = None,
    client: CivicApiClient | None = None,
    offline: bool = False,
    dry_run: bool = False,
) -> CivicCitationsResult:
    """Append the citations a CIViC variant carries and the local basis does not.

    One request per subject **by construction** — `evidenceItems` takes a single `variantId` — which
    is why this fits `enrich`-time tooling and would not fit `civic build`: a builder batching it
    would be one request per variant of the whole database, and its output could not be pinned to a
    dated release. Batching it into the builder is the first repair anyone proposes and it is the
    bargain RM160's shape 3 refused.

    `--offline` refuses rather than answering empty: every subject is recorded as unreachable with the
    `offline` reason, and no row is written. *Nobody asked* and *the source has nothing more* are
    different facts (`@unreachable-not-absent`).
    """
    _require_species(spec_dir, pass_name=draft_civic_citations.__name__)
    spec_dir = Path(spec_dir)
    result = CivicCitationsResult(withheld=dict.fromkeys(CIVIC_CITATION_WITHHELD_REASONS, 0), offline=offline)
    subjects, unmapped, incomplete = _plan_subjects(
        variants, resolution_rows, reference=reference, requested=requested, read_window=read_window
    )
    if incomplete:
        detail = _incomplete_detail([(key, reason) for _, key, reason in incomplete])
        result.warnings.append(f"CIViC citation mapping was incomplete. {detail}")
    result.subjects = subjects
    result.unmapped_rows = unmapped
    if not subjects and incomplete:
        return result
    if not subjects:
        result.warnings.append(
            "No authored row maps onto a CIViC variant and no --variant-id was given, so CIViC's API "
            "was not asked. Build a snapshot with `just-dna-enricher civic build --release <date> "
            "--submitted`, or name the variant directly with --variant-id."
        )
        return result

    api = client if client is not None else CivicApiClient(offline=offline)
    partials: list[PartialRow] = []
    grouped: dict[str | int, list[tuple[CivicSubject, Sequence[CivicEvidenceItem]]]] = {}
    for subject in subjects:
        try:
            items = api.evidence_items(subject.variant_id)
        except CivicApiUnavailable as exc:
            # The question was never put. `offline` is the caller's own switch and is named as such,
            # because a re-run with egress clears one of these and not the other.
            result.unreachable[subject.variant_id] = "offline" if api.offline else could_not_ask_reason(exc)
            logger.info("CIViC was not asked about variant %s (%s)", subject.variant_id, exc)
            continue
        except CivicApiError as exc:
            # CIViC answered with something this client cannot read. Still nobody-asked as far as this
            # variant's citations go, and it must not read as an absence.
            result.unreachable[subject.variant_id] = "unreadable"
            logger.warning("CIViC's answer for variant %s could not be read (%s)", subject.variant_id, exc)
            continue
        grouped.setdefault(subject.study_key or subject.variant_id, []).append((subject, items))
    for answers in grouped.values():
        citations, withheld = _citations(answers)
        for reason, count in withheld.items():
            result.withheld[reason] += count
        result.citations_seen += len(citations)
        for citation in citations:
            if citation.status is None:
                result.confidence_withheld += 1
                result.warnings.append(
                    f"{citation.subject.restate()} PMID {citation.pmid}: CIViC states "
                    f"{sorted({i.status for i in citation.items})} for the items citing this paper, "
                    f"so the row was written with no confidence rather than with one of them."
                )
            partials.append(_study_partial(citation))

    # A pass that consults a source writes its `SourceRow`; one that contributed nothing writes none
    # (`@write-the-sourcerow`), and the key is **what this run covered** — a run that appended no row
    # added no CIViC citation to this module, and any earlier run's row is already in the file. The
    # pin rides on this row rather than beside each drafted cell: `dataset` says on which basis, and
    # `fetched_at` says when.
    #
    # **Inside the table's commit, not after it (RM232).** The row used to be merged once the append
    # had already renamed `studies.csv` into place, so a refused merge — a scaffold's `<<REPLACE>>`
    # placeholder is enough — left drafted citations on disk with nothing recording what licensed
    # them, and the compile gate reads the licence table and nothing else. The predicate is unchanged
    # rather than reproduced: `append_partial_rows` reaches its writer exactly when it has rows to
    # add, which is the same condition as the `result.added` this used to test.
    def _commit_licence() -> None:
        result.sources = merge_sources_file(
            [
                CIVIC_TERMS.row(
                    CIVIC_CITATION_LAYER,
                    declared_use="unstated",
                    dataset=CIVIC_API_DATASET,
                )
            ],
            spec_dir,
            error=CivicCitationsError,
        )

    if partials:
        require_sources_file(spec_dir, error=CivicCitationsError)
        result.reports.append(
            append_partial_rows(
                spec_dir, "studies.csv", partials, dry_run=dry_run, before_commit=_commit_licence
            )
        )
    if result.unreachable:
        result.warnings.append(
            f"{len(result.unreachable)} of {len(subjects)} subject(s) could not be asked "
            f"({sorted(set(result.unreachable.values()))}); their citations are unknown rather than "
            f"absent."
        )
    return result


# ── the canary ──────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class MovedCitation:
    """One recorded citation whose answer at CIViC has moved since it was drafted."""

    code: str
    subject: CivicSubject
    pmid: str
    recorded: str | None
    current: str | None

    def restate(self) -> str:
        if self.code == CIVIC_CITATION_ADDED:
            return (
                f"{self.subject.restate()}: CIViC now carries PMID {self.pmid} "
                f"({self.current}) and this module has no row for it. Re-run "
                f"`civic citations` to append it."
            )
        return (
            f"{self.subject.restate()}: PMID {self.pmid} was recorded as {self.recorded!r} and "
            f"CIViC now says {self.current!r}. The row was not changed — a source re-curating is "
            f"not an authoring error — but the recorded status is no longer what CIViC states."
        )


@dataclass
class EvidenceStatusCheck:
    """What the canary compared, and what it found. Never a stand-in for a check that could not run.

    `skip` is the closed reason this run put no question, or `None` when it did. A dataclass with a
    reason rather than a bare `None` return, because there are four ways not to run here and they are
    cleared by four different things — a verdict with several arms owes a reason with the same arms
    (`@answered-is-not-absent`).
    """

    #: Citations this module records from CIViC's API — the population, before any of it is asked.
    recorded: int = 0
    #: Recorded citations that were re-asked and answered about.
    subjects: int = 0
    findings: list[MovedCitation] = field(default_factory=list)
    #: Rows carrying a CIViC status that this run could not map back to a CIViC variant id — a
    #: module-level row from `--variant-id`, or a module whose snapshot has gone. Named rather than
    #: counted as agreement: a citation nobody re-asked about has not been shown to still hold.
    not_re_askable: int = 0
    #: Subjects the API could not be asked about this run, with the reason.
    unreachable: dict[int, str] = field(default_factory=dict)
    skip: str | None = None
    #: Set when `studies.csv` would not parse (RM361): the citations it records were never read, so the
    #: skip is `no_reference` with this sentence, never `nothing_to_check`.
    studies_unreadable: str | None = None
    _mapping_detail: str = ""

    def detail(self) -> str:
        """The sentence beside the machine key, on every run including the empty one."""
        if self.studies_unreadable is not None:
            return (
                f"studies.csv could not be read ({self.studies_unreadable}), so the citations it records "
                f"were never looked at — not a module with nothing to check"
            )
        if self.skip == "nothing_to_check":
            return (
                "this module records no citation drafted from CIViC's API, so there is no recorded "
                "curation status to re-ask about"
            )
        if self.skip == "offline":
            return f"--offline, so none of the {self.recorded} recorded CIViC citation(s) was re-asked"
        if self.skip == "no_reference" and self._mapping_detail:
            return (
                f"{self.not_re_askable} recorded citation set(s) could not be mapped. {self._mapping_detail}"
            )
        if self.skip == "no_reference":
            return (
                f"none of the {self.recorded} recorded CIViC citation(s) could be mapped back to a "
                f"CIViC variant id this run: no snapshot was provisioned, or the rows ground the "
                f"module rather than a variant. A citation nobody re-asked about is not one that "
                f"still holds"
            )
        if self.skip == "unreachable":
            return (
                f"CIViC did not answer for any of the {len(self.unreachable)} variant(s) this run "
                f"asked about, so nothing was compared"
                + (f". {self._mapping_detail}" if self._mapping_detail else "")
            )
        moved = [f for f in self.findings if f.code == CIVIC_STATUS_MOVED]
        added = [f for f in self.findings if f.code == CIVIC_CITATION_ADDED]
        parts = [
            f"{self.subjects} recorded CIViC citation set(s) re-asked; {len(moved)} status(es) "
            f"moved, {len(added)} citation(s) added since"
        ]
        if self._mapping_detail:
            parts.append(self._mapping_detail)
        if self.not_re_askable:
            parts.append(f"{self.not_re_askable} row(s) could not be mapped back to a variant id")
        if self.unreachable:
            parts.append(f"{len(self.unreachable)} variant(s) could not be asked")
        return "; ".join(parts)


def recorded_civic_citations(studies: Sequence[StudyRow]) -> dict[str, dict[str, str]]:
    """`variant_key` → `{pmid: recorded status}` for every row **this lane** wrote.

    Keyed on `confidence_unit`, which is the instrument name and therefore the only cell that says a
    status came from CIViC. A row whose confidence was withheld carries no unit and is not a subject:
    there is no recorded judgement to compare against, and inventing one would be the check answering
    its own question.

    Joined on `StudyRow.variant_key` — the model's own derivation over the same cells — rather than on
    a tuple of raw columns this module spells its own way. A row may legitimately name its variant by
    rsID where another names it by coordinate, and a raw compare would read those as two subjects.
    """
    out: dict[str, dict[str, str]] = {}
    for row in studies:
        if (row.confidence_unit or "") != CIVIC_STATUS_UNIT or not row.confidence:
            continue
        if row.variant_key is None:
            # A module-level citation names no variant, so nothing can map it back to a CIViC id.
            # `grounding_civic_citations` counts these, and the caller publishes the count as
            # not-re-askable rather than joining them to something or dropping them silently.
            continue
        out.setdefault(row.variant_key, {})[row.pmid.strip()] = row.confidence.strip()
    return out


def grounding_civic_citations(studies: Sequence[StudyRow]) -> int:
    """How many rows this lane wrote that name **no variant** — the `--variant-id` route's output.

    They ground the module rather than a variant, which is the only shape that reaches a record CIViC
    publishes no identity for. The cost is that no later run can map one back to a CIViC variant id,
    and that is a fact about the check's reach: counted and published, never read as agreement.
    """
    return len(
        [
            row
            for row in studies
            if row.variant_key is None and (row.confidence_unit or "") == CIVIC_STATUS_UNIT and row.confidence
        ]
    )


def cited_pmids(studies: Sequence[StudyRow]) -> dict[str, set[str]]:
    """`variant_key` → every PMID the module cites there, **whatever wrote the row**.

    Deliberately wider than `recorded_civic_citations`, and the width is the whole point: the
    added-a-citation arm asks whether the module has a row for a paper CIViC now returns, and a row
    written by `draft-panel`, by hand, or by this lane with its confidence withheld is a row all the
    same. Keying that arm on the narrow set would report *CIViC now carries PMID X and this module has
    no row for it* about a citation sitting in the file, on every lap
    (`@a-set-that-silences-is-narrower-than-one-that-raises`).
    """
    out: dict[str, set[str]] = {}
    for row in studies:
        if row.variant_key is None:
            continue
        out.setdefault(row.variant_key, set()).add(row.pmid.strip())
    return out


def check_evidence_status_currency(
    variants: Sequence[VariantRow],
    resolution_rows: Sequence[ResolutionRow],
    studies: Sequence[StudyRow] | None,
    *,
    reference: Path | None,
    read_window: ReadWindow | None = None,
    client: CivicApiClient | None = None,
    offline: bool = False,
) -> EvidenceStatusCheck:
    """Re-ask CIViC about the citations this module recorded from it, and report what has moved.

    Three moves, two codes. An item accepted since the draft and one rejected since are the same
    finding on the status axis with the same remedy — read what CIViC now says about a row already in
    the file — while a citation CIViC has added since is a different sentence with a different remedy,
    which is re-running `civic citations` (`@warning-code-names-the-finding`).

    Reports and repairs nothing (`@enrichment-is-validation`), and never escalates: a source
    re-curating its own evidence is a fact about CIViC, and rewriting an authored cell from a live read
    is the one thing an enricher pass may not do.

    A run that could not put the question says which of four reasons applies rather than reporting a
    comparison of zeros — a check that could not run is not a check that passed.
    """
    if studies is None:
        return EvidenceStatusCheck(skip="no_reference", studies_unreadable="the table did not parse")
    recorded = recorded_civic_citations(studies)
    grounding = grounding_civic_citations(studies)
    everything_cited = cited_pmids(studies)
    check = EvidenceStatusCheck(recorded=len(recorded) + grounding)
    if not check.recorded:
        check.skip = "nothing_to_check"
        return check
    if offline or (client is not None and client.offline):
        # The switch is read before any mapping work: an offline run has nothing to say about which
        # rows *would* have been re-askable, and pretending otherwise would answer a question the run
        # never put (`@unreachable-not-absent`).
        check.skip = "offline"
        return check
    subjects, _unmapped, incomplete = _plan_subjects(
        variants, resolution_rows, reference=reference, read_window=read_window
    )
    incomplete_keys = {study_key for study_key, _, _ in incomplete}
    check._mapping_detail = _incomplete_detail(
        [(key, reason) for study_key, key, reason in incomplete if study_key in recorded]
    )
    askable: dict[str, list[CivicSubject]] = {}
    for subject in subjects:
        key = subject.study_key
        if key is not None and key in recorded:
            askable.setdefault(key, []).append(subject)
    # Both halves of the reach this run does not have: a recorded subject no route placed, and every
    # module-level row, which by construction no route can place.
    check.not_re_askable = (len(recorded) - len(askable)) + grounding
    if not askable:
        check.skip = "no_reference"
        return check
    api = client if client is not None else CivicApiClient(offline=offline)
    for key, mapped in askable.items():
        answers: list[tuple[CivicSubject, Sequence[CivicEvidenceItem]]] = []
        for subject in mapped:
            try:
                items = api.evidence_items(subject.variant_id)
            except CivicApiUnavailable as exc:
                check.unreachable[subject.variant_id] = (
                    "offline" if api.offline else could_not_ask_reason(exc)
                )
                continue
            except CivicApiError as exc:
                check.unreachable[subject.variant_id] = "unreadable"
                logger.warning(
                    "CIViC's answer for variant %s could not be read (%s)", subject.variant_id, exc
                )
                continue
            answers.append((subject, items))
        if not answers:
            continue
        check.subjects += 1
        citations, _withheld = _citations(answers)
        current = {citation.pmid: citation for citation in citations}
        held = recorded[key]
        # The narrow set decides which statuses are compared; the wide one decides what counts as
        # *already cited*, so a hand-written or snapshot-drafted row for the same paper silences the
        # added-a-citation arm instead of being re-reported every lap.
        cited = everything_cited.get(key, set())
        # A read short of CIViC's own total cannot say a paper is gone: it may be in what was not
        # served (RM361). Its served items still answer, so only the absence arm is withheld.
        short = (
            key in incomplete_keys
            or len(answers) < len(mapped)
            or any(s.variant_id in getattr(api, "short_reads", set()) for s in mapped)
        )
        for pmid, was in held.items():
            citation = current.get(pmid)
            if citation is None and short:
                continue
            if citation is None:
                # Every item citing this paper is now rejected, or the item is gone. Reported on the
                # status axis rather than as a third code: the remedy is the same one, which is to
                # read what CIViC now says about a row this module already carries.
                check.findings.append(
                    MovedCitation(CIVIC_STATUS_MOVED, mapped[0], pmid, was, "rejected or withdrawn")
                )
                continue
            if citation.status is not None and citation.status != was:
                check.findings.append(
                    MovedCitation(CIVIC_STATUS_MOVED, citation.subject, pmid, was, citation.status)
                )
        for pmid, citation in current.items():
            if pmid not in cited:
                check.findings.append(
                    MovedCitation(
                        CIVIC_CITATION_ADDED, citation.subject, pmid, None, citation.status or "unstated"
                    )
                )
    if not check.subjects:
        check.skip = aggregate_reason(check.unreachable.values())
    return check
