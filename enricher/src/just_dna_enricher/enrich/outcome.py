"""What a run returns and raises: `EnrichmentError`, `EnrichmentResult`, and the `rederive` drift
report (RM260 split this out of the former single-file `enrich.py`).
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field

from just_dna_format.findings import CodedWarning
from just_dna_format.keys import RowKey, cell_key, key_of, merge_key
from just_dna_format.manifest import VerificationRecord
from just_dna_format.resolution import RESOLUTION_FACT_FIELDS, ResolutionRow
from just_dna_format.vrs import PRIMARY_CONTIG_LENGTHS, contig_length, split_vrs_ids

from just_dna_enricher.answer_store import AnswerUsage
from just_dna_enricher.catalog_terms import ScoreReport
from just_dna_enricher.civic_citations import EvidenceStatusCheck
from just_dna_enricher.civic_refutation import RefutationFinding
from just_dna_enricher.clinical import ClinSigComparison, ClinSigConflict, ConcordanceRecord
from just_dna_enricher.concordance import AnsweredCallReport
from just_dna_enricher.currency import CurrencyCheck
from just_dna_enricher.enrich.rederive_words import DRIFT_CASES, DRIFT_PHRASES, RESPELLED_BY_CASE, drift_case
from just_dna_enricher.ensembl_species import SpeciesLink
from just_dna_enricher.events import Mint, ReadWindow, alleles_of, covers, no_mint
from just_dna_enricher.grch37 import BuildDiagnosis
from just_dna_enricher.identifiers import RsidStatus
from just_dna_enricher.ipd_imgt_hla import HlaAssignmentCheck
from just_dna_enricher.pass_species import EnrichmentError as EnrichmentError
from just_dna_enricher.pass_species import SpeciesDecline
from just_dna_enricher.placement import PlacementCheck
from just_dna_enricher.resolver import AlleleMismatch, PairCheck
from just_dna_enricher.sequences import RefCheck, RefMismatch, SpellingCheck
from just_dna_enricher.vrs import MintResult


@dataclass(frozen=True)
class SubjectDrift:
    """One subject whose recorded facts and freshly derived facts disagree, during a full or selected re-derivation.

    The canary MODULE_LIFECYCLE describes, finally performed. Merge-not-clobber means an ordinary
    re-run never re-asks about a recorded row, so a source that silently *revised* an answer moves no
    `fetched_at`, no fact signature and no digest — and the only way to notice was to delete the table
    and re-derive, which used to discard the curator's rows with it. With corrections living in the
    overlay a full re-derivation costs nothing, and because the fresh table is staged beside the
    current one both sides exist at the commit boundary, so the comparison is free.

    `before`/`after` render the **fact** columns only (`RESOLUTION_FACT_FIELDS`), read off the
    registry rather than restated here: the provenance columns move on every run by design, and a
    report that called a new `fetched_at` a drift would cry wolf on every subject.
    """

    variant_key: str
    before: str
    after: str
    #: Whether the facts moved while the events did not, three-valued (RM270, RM375). `True`: every
    #: allele on each side is the same event as one on the other (by `vrs_id`, or by `events.same_event`
    #: against the reference), so the fresh table spells the same alleles another way — the left-aligned
    #: fill, or another release's anchor. `False`: some allele is a different event, so the source
    #: answered differently. `None`: nothing this run held could tell (an indel with no id and no
    #: reference read), which is never reported as either. The default keeps an older call's `False`.
    respelled: bool | None = False
    #: Which `rederive_words.DRIFT_CASES` member this is (RM394): `respelled` and `moved` split into the
    #: eight ways a subject's facts move, so an allele the source added reads "gained an allele" rather
    #: than "moved". `respelled` is this read through `RESPELLED_BY_CASE`. `None` on construction takes
    #: the arm `respelled` names (an older call), and a case that contradicts `respelled` is refused.
    case: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "case", self._checked_case())
        if self.case not in DRIFT_CASES or RESPELLED_BY_CASE[self.case] is not self.respelled:
            raise ValueError(f"drift case {self.case!r} does not agree with respelled={self.respelled!r}")

    def _checked_case(self) -> str:
        # __post_init__ supplies and validates the case even for the older constructor.
        if self.case is None:
            return {True: "respelled", False: "moved", None: "undecided"}[self.respelled]
        return self.case

    def __str__(self) -> str:
        return f"{self.variant_key}: {self.before} → {self.after} ({DRIFT_PHRASES[self._checked_case()]})"


def _allele_ids(rows: Sequence[ResolutionRow]) -> list[str] | None:
    """Every allele's `vrs_id` across a subject's rows, sorted, or `None` when any allele has none."""
    ids: list[str] = []
    for row in rows:
        alts = row.alts.split(",") if row.alts else []
        members = split_vrs_ids(row.vrs_id)
        if not alts or len(members) != len(alts) or None in members:
            return None
        ids.extend(m for m in members if m is not None)
    return sorted(ids)


def _drift_case(
    before: Sequence[ResolutionRow],
    after: Sequence[ResolutionRow],
    *,
    mint: Mint = no_mint,
    read_window: ReadWindow | None = None,
) -> str:
    """How one subject's two answers differ: a `rederive_words.DRIFT_CASES` member (RM375, RM394).

    The judge is asked each way (`events.covers`): whether every recorded allele is answered now, and
    whether every fresh allele was recorded. Ids on every allele of both sides decide both exactly;
    otherwise the alleles go to the one judge, which reads the reference when this run has one and
    answers `None` when it does not, so an offline re-derive of a left-shifted indel is undecided, never
    a source that moved (`None` is never `False`, the house algebra). `rederive_words.drift_case` turns
    the two answers and the identities into the arm.
    """
    was, now = _allele_ids(before), _allele_ids(after)
    if was is not None and now is not None:
        kept: bool | None = set(was) <= set(now)
        nothing_new: bool | None = set(now) <= set(was)
    else:
        old_alleles = alleles_of(r.model_dump() for r in before)
        new_alleles = alleles_of(r.model_dump() for r in after)
        if not old_alleles and not new_alleles:
            kept = nothing_new = None
        else:
            kept = covers(old_alleles, new_alleles, mint=mint, read_window=read_window)
            nothing_new = covers(new_alleles, old_alleles, mint=mint, read_window=read_window)
    return drift_case(
        lost_placement=any(r.chrom is not None and r.start is not None for r in before)
        and not any(r.chrom is not None and r.start is not None for r in after),
        same_build={r.genome_build for r in before} == {r.genome_build for r in after},
        rsids_before=frozenset(r.rsid for r in before),
        rsids_after=frozenset(r.rsid for r in after),
        kept=kept,
        nothing_new=nothing_new,
    )


def _render_facts(rows: Sequence[ResolutionRow]) -> str:
    """A subject's resolved facts as one comparable string, in `locus_index` order."""
    return " + ".join(
        "|".join(
            "" if getattr(row, name) is None else str(getattr(row, name)) for name in RESOLUTION_FACT_FIELDS
        )
        for row in sorted(rows, key=lambda r: r.locus_index)
    )


def _off_primary(row: ResolutionRow) -> bool:
    """A recorded locus on a patch or alt contig of its build: one no snapshot carries (RM400).

    Only a build with a primary-contig table can say so, and a row with no `chrom` is no locus at all,
    so both are on-primary here: nothing may be concluded about them, and they are compared as before.
    """
    return (
        row.chrom is not None
        and row.genome_build in PRIMARY_CONTIG_LENGTHS
        and contig_length(row.chrom, row.genome_build) is None
    )


def _primary_rows(rows: Sequence[ResolutionRow]) -> tuple[list[ResolutionRow], int]:
    """A recorded subject's rows on the primary assembly, renumbered, and how many were left out (RM400).

    Before RM400 the REST rung wrote a mapping on a GRCh38 patch or alt contig as a locus, so a table it
    filled holds loci the snapshot never answers, and a re-derivation from the snapshot read each such
    subject as `lost_allele` although its primary placement did not move. The fresh side is already
    primary-only (every link drops them now), so the recorded side gets the same filter, and the
    survivors take consecutive `locus_index` values in their recorded order: `locus_index` is a fact
    field, and a patch locus sorting first (`HSCHRX_…` before `X`) would otherwise move every index
    after it. A subject with nothing on the primary assembly keeps every row, since there is nothing
    else to compare, and is compared as before.
    """
    ordered = sorted(rows, key=lambda r: r.locus_index)
    kept = [row for row in ordered if not _off_primary(row)]
    if not kept or len(kept) == len(ordered):
        return list(rows), 0
    return [row.model_copy(update={"locus_index": i}) for i, row in enumerate(kept)], len(ordered) - len(kept)


def _rederived_drift(
    before: Mapping[RowKey, Sequence[ResolutionRow]],
    after: Sequence[ResolutionRow],
    *,
    skip: Collection[RowKey] = (),
    compared_subjects: list[str] | None = None,
    mint: Mint = no_mint,
    read_window: ReadWindow | None = None,
) -> tuple[list[SubjectDrift], int, dict[str, int]]:
    """`(what moved, number of recorded subjects compared, off-primary loci left out)` between two tables.

    Compared **only** over subjects present on both sides and not in `skip`. A recorded subject the run
    could not ask about this time produces no fresh row at all — the three branches that deliberately
    write nothing for an unanswerable subject — and calling that a drift would report the run's own
    reach as a change in the source.

    When supplied, `compared_subjects` collects the sorted keys counted in the denominator.

    The recorded side is read through `_primary_rows` (RM400): a locus on a patch or alt contig is left
    out of the comparison, and the third value counts them per compared subject's `variant_key`, so the
    report can say what the fresh table no longer carries rather than calling it a lost allele.
    """
    skipped = set(skip)
    fresh: dict[RowKey, list[ResolutionRow]] = {}
    for row in after:
        fresh.setdefault(merge_key(row), []).append(row)
    drift: list[SubjectDrift] = []
    compared: list[str] = []
    off_primary: dict[str, int] = {}
    for key, new_rows in fresh.items():
        recorded = before.get(key)
        if recorded is None or key in skipped:
            continue
        compared.append(recorded[0].variant_key)
        old_rows, left_out = _primary_rows(recorded)
        if left_out:
            off_primary[old_rows[0].variant_key] = left_out
        was, now = _render_facts(old_rows), _render_facts(new_rows)
        if was != now:
            case = _drift_case(old_rows, new_rows, mint=mint, read_window=read_window)
            drift.append(SubjectDrift(old_rows[0].variant_key, was, now, RESPELLED_BY_CASE[case], case))
    if compared_subjects is not None:
        compared_subjects.extend(sorted(compared))
    return sorted(drift, key=lambda d: d.variant_key), len(compared), dict(sorted(off_primary.items()))


@dataclass(frozen=True)
class SpellableDeletion:
    """One symbolic deletion and its reference spelling at the stated 1-based VCF anchor."""

    chrom: str
    start: int
    token: str
    ref: str
    alt: str


_SPECIES_REASON_LABELS = {
    "off_contig": "mapping(s) on a contig the assembly table does not name",
    "other_strand": "mapping(s) on the reverse strand",
    "ref_mismatch": "substitution(s) whose reference base disagrees with the assembly",
    "ref_unreadable": "substitution(s) whose reference base could not be read",
    "non_nucleotide": "mapping(s) with no nucleotide allele",
    "unanchored": "indel(s) whose anchor base could not be read",
    "no_mapping": "rsID(s) with no mapping",
}
VALID_SPECIES_WITHHELD_REASONS: frozenset[str] = frozenset(_SPECIES_REASON_LABELS) | {"other_assembly"}


@dataclass
class EnrichmentResult:
    rows: list[ResolutionRow]
    unresolved: list[str] = field(default_factory=list)  # variant_keys with no resolved position
    sources: list[str] = field(default_factory=list)
    mode: str = "best_effort"
    # Authored data that disagrees with the reference genome. Reported, never repaired — see
    # `sequences.verify_reference_alleles`. Empty when the check could not run (offline).
    ref_mismatches: list[RefMismatch] = field(default_factory=list)
    # Which of those mismatched rows read as GRCh37 coordinates in a GRCh38 module (RM48). Computed
    # only over `ref_mismatches`, so a module whose refs agree costs no request at all, and grouped by
    # evidence class rather than by row.
    build_diagnoses: list[BuildDiagnosis] = field(default_factory=list)
    # Why the diagnosis above did not run, or `None` when it did. Same rule as `clin_sig_not_checked`:
    # an empty list otherwise means both "asked, and nothing points at another build" and "never
    # asked", and only one of those is a clean bill. `no_ref_mismatches` (nothing to diagnose) and
    # `skipped_offline` are the two ways it does not run.
    build_not_diagnosed: str | None = None
    # Authored `clin_sig` values ClinVar's own records do not support. Warnings in BOTH modes on
    # purpose — see `clinical.verify_clin_sig`. Empty when no snapshot was provisioned.
    clin_sig_conflicts: list[ClinSigConflict] = field(default_factory=list)
    # Why the cross-check above did not run, or `None` when it did. An empty `clin_sig_conflicts` says
    # two opposite things on its own — "compared everything, nothing disagreed" and "never compared" —
    # and a consumer reading the first when the second happened is being told a check passed that was
    # never put. So the skip carries its reason (S4): `not_requested`, `no_snapshot`, or the
    # drafted-from-this-release tautology, which is the one that used to report a confident zero, and
    # `unusable_snapshot` for a reference that is present but not queryable.
    clin_sig_not_checked: str | None = None
    # RM170. Authored `direction` values a CIViC snapshot publishes a refutation of — the source
    # asserting and rebutting one claim, or having only ever rebutted what the module asserts. Warnings
    # in BOTH modes and escalated in neither (`@a-source-recuring-is-not-a-strict-matter`): a source
    # disagreeing with itself is a fact about the field, not an authoring error. Empty when no CIViC
    # snapshot was provisioned, which is what `refutation_not_checked` says.
    refutation_findings: list[RefutationFinding] = field(default_factory=list)
    # Why the check above did not run, or `None` when it did. An empty `refutation_findings` says
    # nothing on its own, exactly as an empty `clin_sig_conflicts` does not.
    refutation_not_checked: str | None = None
    # RM160. The canary over citations `civic citations` recovered from CIViC's API: what the module
    # recorded as CIViC's curation status, re-asked. Warnings in BOTH modes and escalated in neither,
    # for the reason above it — and a **different** question from `dataset_currency`, which asks which
    # release a table came from rather than whether one judgement has moved. `None` when this run put
    # no such question, which its own `skip` names.
    evidence_status: EvidenceStatusCheck | None = None
    # What the ClinVar `clin_sig` cross-check put, in both modes since RM73: `compared` (answered with
    # a record), `no_record` (asked, and ClinVar holds no record at the resolved coordinate; with
    # `compared`, the denominator `verification.json` publishes), `not_asked` (withheld: no ALT, no
    # resolved coordinate, or a right-shifted indel whose leftmost spelling could not be read; never
    # an absence, 0.12 review round 1, C1) and the conflicts. `None`, never an audit of zeros, when the comparison did not run, for the reason
    # `clin_sig_not_checked` names. (Until S189 this comment described the 0.5 per-row copied/authored
    # split RM73 removed.)
    clin_sig_comparison: ClinSigComparison | None = None
    # The N-authority concordance record this run built, or `None` when no authority could be
    # consulted at all — which is never "nothing was contested". Carried rather than recomputed: the
    # counts on it are the run's own, and a caller re-deriving them would be a second implementation
    # of the selection rule.
    clin_sig_record: ConcordanceRecord | None = None
    # What this run could say about the answers the module's overlay already carries (RM151): which
    # of them rest on an authority call that has moved since the answer was written. `None` when the
    # comparison was not made at all — the clin_sig check is off — which is never "nothing moved".
    answered_calls: AnsweredCallReport | None = None
    # Authored rsIDs dbSNP has merged away or has no record of. Recorded onto the rows' provenance
    # columns and reported; never substituted — see `identifiers.check_rsids`.
    stale_rsids: list[RsidStatus] = field(default_factory=list)
    # `(rsid, chrom, start)` of each Y pseudoautosomal locus left out in favour of its X spelling.
    # Surfaced rather than only logged: the table is half the size an author might expect, and a
    # selection nobody can see is indistinguishable from a silent repair. See
    # `select_par_representative`. Empty with `keep_par_twin`, and on every non-PAR module.
    par_twins_dropped: list[tuple[str, str, int]] = field(default_factory=list)
    # What the VRS minting pass did (RM40) — the same `MintResult` whose two counters `compile_module`
    # later stamps into `manifest.compilation.vrs_alleles` / `vrs_alleles_identified`, plus
    # `unmintable_reasons`, the grouped breakdown that is the actionable half.
    #
    # It was computed here and thrown away, so a consumer wanting to read coverage **before** a compile
    # — which is what a publish dry run is — had to re-implement the counting, and had to get two
    # non-obvious rules right to agree with the manifest a publish would produce: count per **ALT slot**
    # (`vrs_id` is a parallel array of `alts`), and treat an *absent* cell as `len(alts)` unnamed slots
    # rather than zero, or a table where nothing minted reports flawless coverage out of a denominator
    # of nothing. A number this workspace computed and discarded gets recomputed by every consumer, and
    # a recomputation is a place to drift.
    #
    # `None` — never a coverage of zero — when the pass did not run (`mint_vrs=False`). The house rule.
    vrs: MintResult | None = None
    # rsIDs a live Ensembl request, an offline snapshot read or a dbSNP history lookup could not answer
    # (S20). Separate from `unresolved`, which says a key has no position and is silent about why: a
    # row that failed to resolve because egress broke and one with genuinely no locus to find are the
    # same entry there, and only one of them is worth re-running. Same reason `clin_sig_not_checked`
    # exists beside an empty conflict list.
    unreachable_rsids: list[str] = field(default_factory=list)
    # rsIDs **no link was consulted about at all** — the `--offline` run on a machine with no Ensembl
    # and no ClinVar cache, where every link is gated off and there is nothing to ask (RM98). A third
    # state, deliberately not folded into either neighbour: `unreachable_rsids` means the request was
    # made and failed, and `unresolved` says a key has no position while staying silent about why.
    # This one says nobody looked, which is the only one of the three a `not_found` row would be a
    # plain fabrication of — the row used to be written, naming a cache that was never opened.
    unconsulted_rsids: list[str] = field(default_factory=list)
    # rsIDs the source HAS, whose every locus the allele-aware filter rejected (S85). The fourth state
    # in this family: `unreachable_rsids` means the request failed, `unconsulted_rsids` that nobody
    # looked, `unresolved` that a key has no position and stays silent about why — and this one that
    # the asking *succeeded* and the answer did not match. Since RM382 a rejected answer is a miss for
    # the chain, so a finding here means every link that answered was rejected (`links` names them),
    # and an rsID-only subject gets **no** row: the S85 `not_found` row asserted an absence the finding
    # contradicted. A pair keeps its authored row. Empty is a clean bill only because every branch
    # that rejects an answer appends here.
    allele_mismatches: list[AlleleMismatch] = field(default_factory=list)
    # Rejected answers a later link superseded by placing the rsID (RM382): the row is the later link's
    # and `placed_by` names it, while `links`/`loci` name what was set aside. Not unresolved, and not a
    # mismatch the author must act on; recorded so `source` reading `clinvar` has its reason.
    superseded_answers: list[AlleleMismatch] = field(default_factory=list)
    # Three more answered-but-withheld states (RM272), each apart from the neighbours above and from one
    # another, because the remedy differs. Each rsID here is also in `unresolved` (by its key), which is
    # silent about why; the three lists are disjoint.
    #
    # `unanchored_rsids`: live Ensembl or offline dbSNP supplied one-sided indels whose anchor could not be
    # read (RM268), so no locus was written. **Transient**: a re-run that can read the reference fixes it.
    unanchored_rsids: list[str] = field(default_factory=list)
    # `non_nucleotide_rsids`: every allele Ensembl gave, in the snapshot and live, is not a base
    # (`dbSNP_novariation`, `<.>`, an `N` run; RM271), so dbSNP records no variation there. **Permanent**:
    # re-running asks the same question and gets the same answer.
    non_nucleotide_rsids: list[str] = field(default_factory=list)
    # `reference_rejected_loci`: loci dropped because the GRCh38 reference shows their indel is a
    # different event of the same size from the authored genotype's (RM274). Per **locus**, as
    # `"<rsid> <chrom>:<start>"`, since one rsID can keep other loci. **Permanent**, and a finding
    # about which locus, not about whether the rsID resolved.
    reference_rejected_loci: list[str] = field(default_factory=list)
    # What the rsid↔coordinate pass did (`resolver.check_rsid_coordinates`): the pairs it compared,
    # the ones the reference could not place, and the disagreements. Surfaced for the RM40/RM41 reason
    # — the run computes it and a consumer would otherwise recompute it from the log — and because the
    # denominator is the half a bare list of disagreements cannot state. `None` only for a caller that
    # built the result by hand; `enrich()` always sets it, carrying `not_checked` when the pass could
    # not run rather than an empty finding list that reads as a clean bill.
    rsid_coordinates: PairCheck | None = None
    # What the placement comparison did (RM267): the rsIDs compared against a second loaded authority,
    # the ones two authorities place as different events (withheld — no row was written for them), the
    # respellings nothing could settle, and the rsIDs with one witness only. `None` only for a caller
    # that built the result by hand; `enrich()` always sets it, with `not_checked` when it could not run.
    placement: PlacementCheck | None = None
    # What the spelling pass did (RM270): the fills this run wrote left-aligned, and the authored
    # coordinates it judged, with the ones whose leftmost spelling differs named. `None` only for a
    # caller that built the result by hand; `enrich()` always sets it.
    spelling: SpellingCheck | None = None
    #: Changes in recorded facts among the subjects with fresh answers. None on a gap-fill run.
    rederived: list[SubjectDrift] | None = None
    # Whether each release this module records having been drafted from is still the one its source
    # publishes (RM85). `--rederive`'s cheap neighbour: that one re-asks every source about every
    # subject and reports the rows that moved, this one asks about the release **label** alone, so it
    # is what tells an author whether the expensive question is worth putting. `None` only for a
    # caller that built the result by hand; `enrich()` always sets it, carrying `not_checked` when the
    # pass could not run rather than an empty finding list that would read as a clean bill.
    dataset_currency: CurrencyCheck | None = None

    reasked: list[str] | None = None
    """Sorted recorded variant keys compared for drift. A gap-fill run returns None."""

    ref_check: RefCheck | None = None
    answer_usage: list[AnswerUsage] = field(default_factory=list)
    """Live subjects asked and stored subjects served, per endpoint and release."""

    hla_assignment: HlaAssignmentCheck | None = None

    rsid_warnings: list[RsidStatus] = field(default_factory=list)
    """Served rsIDs with unresolved currency warnings. Their state stays live."""

    catalog_scores: dict[str, ScoreReport] = field(default_factory=dict)

    # The failed path and OS reason when ClinVar inspection failed, otherwise `None`. Both a
    # failed inspection and a failed query can give `clin_sig_not_checked` the value
    # `unusable_snapshot`, but only the latter establishes that a snapshot is present.
    clinvar_inspection_error: str | None = None

    # What this run alone would have written, including skips that kept an earlier answer
    # in verification.json. Empty when the run put no records (write=False).
    own_verification_records: list[VerificationRecord] = field(default_factory=list)

    spellable_deletions: list[SpellableDeletion] = field(default_factory=list)
    """Every distinct deletion the reference spelled, in the warning's encounter order."""

    spellable_deletions_not_checked: str | None = None
    """Why some candidate could not be checked; set, the list beside it is partial. None: every candidate was read."""

    declined: SpeciesDecline | None = None
    """The pass and source declined for the stated species, even if all positions were known."""

    species_link: SpeciesLink | None = None
    """What the run did with the module's Ensembl species in place of the declined human links (RM683):
    asked it, declined an older build by name, or could not ask. `None` when no such species applies
    (a human module, a taxon Ensembl does not serve, no rsID to place)."""

    unplaced_mirrored: CodedWarning | None = None
    """The compiler's finding for unplaced mirrored genotypes on the proposed resolution table, if any."""

    subjects: int | None = None
    """Distinct variant keys considered, including those already placed. None means the count was not supplied."""

    withheld_rsids: dict[str, list[str]] = field(default_factory=dict)
    """Species mapping causes for rsIDs with no new row, even if a recorded row was carried.
    `other_assembly` means Ensembl mapped the rsID elsewhere and no locus survived on this assembly."""

    partially_withheld_rsids: dict[str, list[str]] = field(default_factory=dict)
    """Causes where a sibling placement produced a new resolved row. A mapping on another assembly
    does not withhold a locus here, so `other_assembly` never appears in this dictionary."""

    def __post_init__(self) -> None:
        for reason in self.withheld_rsids.keys() | self.partially_withheld_rsids.keys():
            if reason not in VALID_SPECIES_WITHHELD_REASONS:
                raise ValueError(f"unknown species withholding reason {reason!r}")

    @property
    def fully_resolved(self) -> bool:
        return not self.unresolved


def _subject_key(subject: object) -> RowKey:
    """The `existing` key for a subject awaiting resolution, over the columns `ResolutionRow` declares.

    The dict is built with `keys.merge_key` over real rows; a subject is a different type and cannot go
    through it, so the columns are read off the same `_KEY_FIELDS` rather than restated as
    `(v.variant_key,)`. A test asserts the two sides agree on a row built from a subject, which is what
    keeps a future member added to the key from silently splitting the two halves of this lookup (S51).
    """
    return key_of(
        *(cell_key(ResolutionRow, name, getattr(subject, name)) for name in ResolutionRow._KEY_FIELDS)
    )
