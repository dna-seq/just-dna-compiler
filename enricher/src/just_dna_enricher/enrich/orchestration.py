"""The run itself: `enrich()` takes the spec lock and `_run_enrichment` walks the resolver chain,
the verification passes and the commit (RM260 split this out of the former single-file `enrich.py`).

`_run_enrichment` is one function, so this module is larger than its siblings; splitting it would be a
logic edit, not a move.
"""

import logging
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Optional, Protocol, runtime_checkable

from just_dna_compiler.compiler import load_csv_rows, restamp_for_build
from just_dna_compiler.compiler.manifest import sources_in_use
from just_dna_compiler.compiler.positional import unplaced_mirrored_genotypes
from just_dna_compiler.resolution import (
    LocusSpelling,
    contradiction_reason,
    hosting_verdict,
    mirror_exclusions,
    placed_withdrawals,
    site_verdicts,
    undecided_reason,
)
from just_dna_format.alleles import (
    is_unobservable_allele,
    parse_symbolic_allele,
    parsimony_reduce,
    split_genotype,
    strand_flip_explains,
)
from just_dna_format.base import DEFAULT_GENOME_BUILD, derive_variant_key
from just_dna_format.concordance import ClinSigAuthorityCallRow, ClinSigConcordanceRow
from just_dna_format.findings import CodedWarning
from just_dna_format.keys import (
    KeyVariant,
    RowKey,
    key_allele,
    key_compared,
    key_int,
    key_of,
    key_variant,
    merge_key,
)
from just_dna_format.normalize import now_utc_iso
from just_dna_format.pgx import PharmVariantRow
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key, source_loci_cell
from just_dna_format.snapshot import release_label as snapshot_release_label
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import ALLELE_PATTERN
from just_dna_format.vrs import normalize_chrom, par_partner
from pydantic.config import JsonValue

from just_dna_enricher import clinvar, ipd_imgt_hla
from just_dna_enricher.answer_store import StoreSetting, answer_usage_lines, enrichment_answer_run
from just_dna_enricher.catalog_terms import commit_catalog_terms, prepare_catalog_terms
from just_dna_enricher.civic_citations import check_evidence_status_currency, read_studies
from just_dna_enricher.civic_refutation import RefutationFinding, compare_refutations
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.clinical import (
    AUTHORITY_ORDER,
    CLINVAR_AUTHORITY,
    ClinSigComparison,
    ClinSigConflict,
    ConcordanceRecord,
    _ClinSigPartition,
    _clinvar_tautology_note,
    _compare_clin_sig,
    _leftmost_spelling,
    answered_call_shift,
    clin_sig_concordance,
    concordance_notes,
    concordance_sentences,
)
from just_dna_enricher.clinvar_gkm import CLINVAR_GKM_SOURCE
from just_dna_enricher.concordance import (
    AUTHORITY_CALLS_CSV,
    CONCORDANCE_CSV,
    AnsweredCallReport,
    _replace_checked_subjects,
    _warn_dropped_calls,
    answered_call_notes,
    answered_call_sentences,
    read_recorded_calls,
    write_concordance_tables,
)
from just_dna_enricher.currency import (
    CurrencyCheck,
    DatasetCurrency,
    ReleaseProbe,
    check_dataset_currency,
    comparable_labels,
    unchecked_sentences,
)
from just_dna_enricher.dbsnp_history import lookup_history
from just_dna_enricher.download import ensure_clinvar_snapshot, ensure_snapshot
from just_dna_enricher.drafting import draft_check
from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.enrich.leftovers import _leftovers
from just_dna_enricher.enrich.outcome import (
    EnrichmentError,
    EnrichmentResult,
    SpellableDeletion,
    SubjectDrift,
    _rederived_drift,
    _subject_key,
)
from just_dna_enricher.enrich.rederive_words import (
    by_case,
    carry_sentence,
    currency_case,
    currency_remedy,
)
from just_dna_enricher.enrich.releases import (
    LinkReleases,
    link_releases,
    run_label,
    table_releases,
    witness_releases,
)
from just_dna_enricher.enrich.resolution_csv import _write_resolution_csv
from just_dna_enricher.enrich.species_placement import _unresolved_species_keys, place_species_rsids
from just_dna_enricher.enrich.subjects import (
    Subject,
    _authored_alt,
    _check_authored_pairs,
    _deduplicated,
    _haplotype_alts,
    _subject_rows,
    meta_member_rsids,
    select_par_representative,
)
from just_dna_enricher.enrich.verification_records import _verification_records
from just_dna_enricher.ensembl import (
    BatchResolver,
    EnsemblResolver,
    RsidResolver,
    _grch38_base_reader,
)
from just_dna_enricher.eutils import EutilsClient, EutilsError, SummaryAnswers, _read_summary
from just_dna_enricher.events import authored_event
from just_dna_enricher.gnomad import GnomadClient, GnomadError
from just_dna_enricher.grch37 import Grch37Client, diagnose_wrong_build, summarize_build_diagnoses
from just_dna_enricher.identifiers import (
    IdentifierUnavailable,
    RsidStatus,
    _check_rsids_with_history,
    _CurrencyBatch,
    check_rsids,
)
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import (
    DRAFTED_LAYERS,
    PGS_TERMS,
    _on_commit,
    overlaid_input_rows,
    overlay_answers,
    read_sources_file,
    record_table_sources,
    require_sources_file,
    resolution_authority,
    sidecar_path,
)
from just_dna_enricher.locations import (
    ensembl_release_label,
    resolve_civic_reference,
    resolve_clinvar_gkm_reference,
    resolve_clinvar_reference,
    resolve_dbsnp_history_reference,
    resolve_ensembl_reference,
    resolve_pubmind_reference,
)
from just_dna_enricher.net import RETIRED, could_not_ask_reason, retired_mark, withheld_reason
from just_dna_enricher.pass_species import SpeciesMismatch, require_species
from just_dna_enricher.pgs import PgsCatalogClient
from just_dna_enricher.pgs_mirror import PgsMirrorClient
from just_dna_enricher.placement import (
    _DBSNP_WITNESS,
    CLINVAR_GKM_WITNESS,
    CLINVAR_WITNESS,
    ENSEMBL_WITNESS,
    PlacementCheck,
    _dbsnp_witness,
    answered_placements,
    compare_placements,
    live_witness_subjects,
    load_witnesses,
    locus_key,
)
from just_dna_enricher.resolver import (
    AlleleMismatch,
    EnsemblReferenceUnavailable,
    _hosting_rsids,
    _lowest_rsid,
)
from just_dna_enricher.resolver import (
    lookup_loci_with_candidates as _lookup_loci,
)
from just_dna_enricher.sequences import (
    RefCheck,
    ResolvedLocus,
    SequenceProxy,
    SpellingCheck,
    SpellingVerdict,
    _deletion_spelling,
    _grch38_window,
    _indel_payloads,
    _spelled,
    held_by_one_run,
    normalize_locus,
    spelling_verdict,
    summarize_ref_mismatches,
    verify_reference_alleles,
)
from just_dna_enricher.transaction import ResolutionJournal, SubjectProgress, spec_lock
from just_dna_enricher.verification import DETAIL_LIMIT, examples, record_verification
from just_dna_enricher.vrs import MintResult, VrsMinter, mint_resolution_rows

logger = logging.getLogger("just_dna_enricher.enrich")

#: The placement record's not-asked reason when Ensembl REST answered a 410 (RM361, audit round 2). Kept as
#: 0.8.0 shipped it; nothing asks REST as a witness since RM398.
REST_RETIRED_REASON = (
    "Ensembl REST answered HTTP 410 at least once in this run: it retired a route this enricher asks, "
    "so upgrade just-dna-enricher (the source's own words are in the run's log)"
)
#: The one warning a run gives when `offline=True` sets aside a proxy passed as `sequences` (RM404).
OFFLINE_OUTRANKS_SEQUENCES = (
    "enrich(offline=True) does not use the sequence proxy passed as `sequences`: offline outranks it, as it "
    "outranks an injected client, so this run reads no reference sequence (RM404)."
)
#: The placement record's not-asked reason when the merge check, whose dbSNP record the witness reads, is off.
_DBSNP_SWITCHED_OFF = (
    "the rsID merge check is switched off (verify_rsids=False), and the dbSNP witness reads that check's "
    "record (RM398)"
)


@dataclass
class _RecordedEutils(EutilsClient):
    """An `EutilsClient` that fetches each `esummary` record once per run (RM398).

    The dbSNP witness reads the merge check's `esummary db=snp` records before the merge check runs, so
    both are served one fetch: the merge check is handed this client and asks only what the witness did
    not. Remember even a withheld UID so neither caller retries it or receives an invented record.
    A memo hit keeps the first answer's source. Only a read from the answer store counts as a replay.

    **`inner` is a caller's client (RM404)**, asked through its public `esummary_answers` or, if it
    supplies only records, `esummary`. This keeps its pacing and transport even when the source is
    unknown. The run closes the wrapper's own transport and leaves `inner` to the caller to close.
    """

    inner: EutilsClient | None = None
    _recorded: dict[tuple[str, str], dict[str, JsonValue]] = field(default_factory=dict, repr=False)
    _replayed: dict[tuple[str, str], bool | None] = field(default_factory=dict, repr=False)

    def esummary_answers(self, db: str, ids: list[str]) -> SummaryAnswers:
        wanted = [uid for uid in dict.fromkeys(ids) if (db, uid) not in self._recorded]
        if wanted:
            fetched = (
                _read_summary(self.inner, db, wanted)
                if self.inner is not None
                else super().esummary_answers(db, wanted)
            )
            self._recorded.update({(db, uid): fetched.records.get(uid, {}) for uid in wanted})
            self._replayed.update({(db, uid): fetched.replayed.get(uid) for uid in wanted})
        # An empty cache entry remembers the attempt only. An explicit absence carries
        # NCBI's error record and must still reach both callers.
        readable = [uid for uid in dict.fromkeys(ids) if self._recorded[(db, uid)]]
        if ids and not readable:
            raise EutilsError(f"eutils esummary for {db}: no readable records for {len(set(ids))} UID(s)")
        return SummaryAnswers(
            records={uid: self._recorded[(db, uid)] for uid in readable},
            replayed={uid: self._replayed[(db, uid)] for uid in readable},
        )


@runtime_checkable
class _Retirement(Protocol):
    retired: str | None


def _dbsnp_client(inner: EutilsClient | None = None) -> _RecordedEutils:
    """The run's NCBI client for the dbSNP witness and the merge check; a test patches this (RM398).

    `inner` is the caller's `clients.eutils` when one was given (RM404), wrapped so each record is still
    fetched once; with none the wrapper asks over its own transport, as before 0.9.
    """
    return _RecordedEutils(inner=inner)


def _split_by_layer(behind: list[DatasetCurrency]) -> tuple[list[DatasetCurrency], list[DatasetCurrency]]:
    """`(drafted, derived)`: superseded legs a re-draft moves, and those only a re-derivation moves (RM373)."""
    return (
        [leg for leg in behind if leg.layer in DRAFTED_LAYERS],
        [leg for leg in behind if leg.layer not in DRAFTED_LAYERS],
    )


def _derived_by_case(
    legs: list[DatasetCurrency], local_releases: Mapping[str, str | None]
) -> dict[tuple[str, str], list[DatasetCurrency]]:
    """Superseded derived legs grouped by `(CURRENCY_CASES member, source)`, sorted.

    Per source as well as per case, because the remedy names the source's lane and its snapshot's label:
    ClinVar and ClinVar-GKM both behind are two pulls. A source this run holds no snapshot label for
    (`local_releases` lacks it, or the label is `None`) is `snapshot_unread`: which side is behind is
    unknown, and the sentence names `cache status` and both remedies.
    """
    grouped: dict[tuple[str, str], list[DatasetCurrency]] = {}
    for leg in legs:
        local = local_releases.get(leg.source)
        current = leg.current or ""
        case = currency_case(
            leg.recorded, current, local, local is not None and comparable_labels(local, current)
        )
        grouped.setdefault((case, leg.source), []).append(leg)
    return {key: grouped[key] for key in sorted(grouped)}


def _superseded(legs: list[DatasetCurrency]) -> str:
    """One aggregated sentence: how many recorded releases were superseded, with examples."""
    return f"{len(legs)} recorded release(s) have been superseded: " + examples(
        [f"{c.source} ({c.layer}) {c.recorded} → {c.current}" for c in legs]
    )


def enrich(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    pgs_client: PgsCatalogClient | None = None,
    pgs_mirror: PgsMirrorClient | None = None,
    pgs_file: Path | None = None,
    max_score_terms: int | None = None,
    declared_use: str = "unstated",
    ensembl_cache: Path | None = None,
    rsid_index: Path | None = None,
    clinvar_cache: Path | None = None,
    pubmind_cache: Path | None = None,
    civic_cache: Path | None = None,
    clinvar_gkm_cache: Path | None = None,
    dbsnp_history_cache: Path | None = None,
    use_clinvar: bool = True,
    use_gnomad: bool = True,
    download: bool = True,
    genome_build: str | None = None,
    write: bool = True,
    mint_vrs: bool = True,
    verify_ref: bool = True,
    verify_clinsig: bool = True,
    verify_rsids: bool = True,
    verify_datasets: bool = True,
    keep_par_twin: bool = False,
    rederive: bool = False,
    rederive_subjects: Iterable[str] | None = None,
    verify_written_only: bool = False,
    keep_staging: bool = False,
    progress: Callable[[int, int], None] | None = None,
    resolver: RsidResolver | None = None,
    gnomad_client: Optional["GnomadClient"] = None,
    grch37_client: Grch37Client | None = None,
    release_probes: Mapping[str, ReleaseProbe] | None = None,
    clients: LookupClients | None = None,
    sequences: SequenceProxy | None = None,
    answer_store: StoreSetting = None,
) -> EnrichmentResult:
    """Resolve a spec's variants into `resolution.csv`. See the module docstring for the chain/modes.

    `download=False` disables Hub fetches, including the PGS mirror. Live services such as
    EBI REST can still answer. Use `offline=True` to restrict the run to local inputs.

    Online answers use the configured per-host SQLite store. `answer_store` accepts an AnswerStore,
    a file or existing directory, or False to disable it. Each call checks fresh release labels
    even when clients are shared, and returns the per-source counts in `answer_usage`.

    The chain is: existing rows → Ensembl cache → ClinVar cache (`use_clinvar`, stamps
    `source="clinvar"`) → live Ensembl → live gnomAD (`use_gnomad`, stamps `source="gnomad"`). Each
    later link fills only what the earlier ones missed, so whichever link *first* knows a variant
    decides its `alts` — and since `alts` is a fact column, that decides the compiled bytes. The
    ordering is therefore chosen so no already-compiled module's `artifact.digest` can move when a new
    link is added. `--offline` clamps the chain to the two local caches (zero egress).

    `rsid_index` is the `ensembl_rsid_index` lane's directory, beside `ensembl_cache` (0.9, RM431), for a
    host that passes its lanes' paths explicitly (the registry's enrich step): the Ensembl link's rsID
    lookup reads it, so given it is the only place an index is looked for, never the environment; `None`
    keeps the lane's ladder. An index is read only when it pins the core, and the answer is the scan's
    either way. Nothing here builds one (`cache rebuild --only ensembl_rsid_index`).

    `dbsnp_history_cache` selects the sole dbSNP history directory for rsID currency and historical placement.
    With `None`, the lookup uses `JUST_DNA_DBSNP_HISTORY_CACHE` or the lane under the cache base.

    `mint_vrs` stamps a `ga4gh:VA.…` allele id onto every resolved row (see `vrs.mint_resolution_rows`).
    Substitutions mint offline with no dependency; indels need the sequence, so they mint only when the
    run is online.

    `verify_ref` checks each authored/resolved `ref` against the actual reference sequence and reports
    disagreements — enrichment is partly *validation* of authored data, and this tier is the only one
    that can perform it (see `sequences.verify_reference_alleles`). It never repairs, and severity
    follows the mode, mirroring the compiler's VRS verify pass: `strict` treats a mismatch as fatal
    (its contract is a reproducible artifact, and a wrong `ref` can silently mint a *different* allele
    id), while `best_effort` warns and carries on. Needs sequence access, so it is skipped offline.

    A mismatch is then asked one further question, over those rows **only**: does the coordinate read
    as GRCh37 rather than as a wrong cell? That needs the live GRCh37 service, so it is skipped
    offline, it is bounded (`grch37.DEFAULT_DIAGNOSIS_LIMIT` — a systematic wrong build answers the
    same on every row), and `grch37_client` injects the client the way `resolver`/`gnomad_client` do.
    It adds no flag of its own: `verify_ref` gates the family and `--offline` is the egress switch.

    `verify_clinsig` compares each authored `clin_sig` against the ClinVar snapshot's own. It is
    offline-capable (the snapshot is local) and is the **one check whose severity does not follow the
    mode**: it warns in `strict` too, because failing a compile would make the format arbitrate a
    clinical disagreement. See `clinical.verify_clin_sig` for the full argument.

    `verify_datasets` compares every release this module records having been drafted from
    (`SourceRow.dataset`) against the one that source publishes now, and reports the gap (RM85). It is
    `rederive`'s cheap neighbour: both ask *has the world moved*, one about the rows and one about the
    release **label**, so this is the question you put first — it costs one request per source and
    tells you whether the full re-derivation is worth running. It reads and never writes; repairing a
    stale label is a re-draft, which is an author's decision and a different command. Severity follows
    the mode. `--offline` makes it `unchecked`, never *up to date*, and an unreachable source is never
    escalated by `strict` — nothing an author can edit clears a failed request. `release_probes`
    injects the registry the way `resolver`/`gnomad_client` inject theirs.

    **Every placement is compared with a second authority before it is written (RM267).** Whichever
    link placed an rsID, the ClinVar snapshot and the ClinVar-GKM snapshot (`clinvar_gkm_cache`, local
    only, never downloaded here) are asked where they place it, and a disagreement withholds the
    disputed locus — see `placement.compare_placements`. Each written row records the witness
    asked and its answer (`placement_witness`, `placement_verdict`). Subjects already recorded in
    `resolution.csv` are not re-asked (merge-not-clobber); `rederive` is how a recorded placement meets
    the comparison.

    `keep_par_twin` keeps both spellings of a pseudoautosomal locus. By default only the X one is
    recorded, because every annotation source uses X and a standard GRCh38 analysis set hard-masks the
    Y PAR — see `select_par_representative` for the probe behind that. Set it for a consumer whose
    reference is unmasked. The switch belongs here and could not live on the compiler: `resolution.csv`
    is injected data that travels with the module, so the choice is *recorded* and
    `compile → reverse → compile` stays a fixed point either way, whereas a compiler flag would not
    survive `reverse_module` rebuilding the spec from parquet alone (Principle 7).

    **The run is a transaction.** What the sources answer is staged to disk as the run proceeds, in the
    target's own directory (`transaction.ResolutionJournal`), and the table itself is written once — at
    the gate, through a writer that renames into place. Two properties follow, and the second is the
    one the item was really about. A kill at minute 29 leaves the staged answers, so the next run
    resumes instead of paying the thirty minutes again. And **a refused `strict` run commits nothing**:
    every refusal below raises before the write block, so the module is left exactly as it was — a
    written promise rather than an accident of statement order. `keep_staging` leaves the staged
    answers behind after a successful commit, for debugging; the default removes them.

    The whole run is one read-modify-write window over `resolution.csv`, so it is held under an
    advisory `flock` on the spec directory (`transaction.spec_lock`) — two concurrent runs were
    last-writer-wins over a merge with neither able to see the other, and a shorter table is
    indistinguishable from a module whose author resolved less. A second run refuses rather than
    waiting; a platform or filesystem that will not take the lock degrades with a warning that says so.
    `write=False` takes no lock and stages nothing: with nothing written there is no window to exclude,
    which keeps the flag meaning one thing everywhere.

    `rederive` re-asks the sources about **every** subject, including the ones already recorded, and
    reports which of them changed value (`EnrichmentResult.rederived`). That is the drift canary: an
    ordinary run gap-fills and never re-asks, so a source that silently revised an answer moves
    nothing an author could notice. A recorded subject this run could not ask about keeps its recorded
    rows — re-deriving must never be a way to shorten the table, which is the very incident this
    transaction exists for.

    `rederive_subjects` limits re-derivation to the named `variant_key` values. A supplied list
    selects its subjects even without `rederive=True`; all loci of a subject are replaced together.
    Other recorded rows are carried verbatim. A missing, unselected subject stays unresolved.

    `verify_written_only` limits row checks to fresh resolution rows, including gap fills. A strict
    run can therefore skip a mismatch on a carried row. Dataset currency still checks module releases.

    `progress` is called `(done, total)` over **subjects**, `total` known before the first call. It
    exists for a caller with an idle timeout: what such a caller needs is a keepalive with monotonic
    progress, which a phase counter cannot give (a twenty-nine-minute phase emits nothing) and a link
    counter cannot promise (its total is not known until resolution finds the links). Exceptions from
    the callback are not swallowed; under the transaction that costs nothing, since the staged answers
    survive an abort exactly as they survive a kill.

    **A host's clients and sequence proxy (0.9, RM404).** `clients` is the network-client bundle a host
    holds (`LookupClients`), so a run is paced together with every other call through it. The run reads
    four of its fields: `ensembl` (the live link), `gnomad` (the last link), `grch37` (the wrong-build
    diagnosis) and `eutils` (the dbSNP placement witness and the rsID merge check, through one wrapper of
    the run's own so each record is still fetched once). An explicit `resolver=`, `gnomad_client=` or
    `grch37_client=` wins over the bundle's field. A field left unset is built by the run and closed by
    it, as with no bundle, and is never stored on the bundle. **The run closes no client it was given**,
    in `clients` or as an argument: the caller holds them, and closes them.

    `sequences` is the reference-sequence proxy, and when given it is the **only** GRCh38 sequence source
    the run reads (S157; the wrong-build diagnosis reads GRCh37 through `grch37_client`): the
    reference-allele check, left-alignment, the hosting and placement reads, the VRS minter and the
    anchor base read by the `EnsemblResolver` the run builds all take it, and none builds its own. A
    resolver the caller gives (`resolver=` or `clients.ensembl`) is not altered: `enrich` never reaches
    into a caller's resolver, which reads an indel's anchor base through whatever it holds. So a caller
    passing both its own resolver and a proxy, who wants the resolver's reads to go through that proxy,
    constructs `EnsemblResolver(sequences=proxy)` and calls `enrich(..., resolver=resolver, sequences=proxy)`.
    With the field unset, the resolver builds its default proxy on first use. A `SequenceProxy` reading a
    local seqrepo (`uri="seqrepo+file://…"`, which needs `biocommons.seqrepo` installed beside the
    enricher) is how a host reads locally with the network up.
    One proxy may be shared by parallel runs; its memo is locked, and holds answers only: the run reads
    the proxy through a view of its own, which holds the failures the run sees (a failed build, a read
    that raised or came back empty), so the next run sharing the proxy asks again. Under `offline=True`
    only a fasta+file URI can supply bases. Any other injected source receives the
    OFFLINE_OUTRANKS_SEQUENCES notice and the run reads no sequence.
    """
    spec_dir = Path(spec_dir)
    # The bundle's fields fill only what no explicit argument gave; a caller's client is never closed,
    # and the run still closes whatever it builds itself (`owned` below is "the run built it").
    if clients is not None:
        resolver = resolver if resolver is not None else clients.ensembl
        gnomad_client = gnomad_client if gnomad_client is not None else clients.gnomad
        grch37_client = grch37_client if grch37_client is not None else clients.grch37
    eutils = clients.eutils if clients is not None else None
    if offline and sequences is not None and not getattr(sequences, "local_fasta", False):
        logger.warning(OFFLINE_OUTRANKS_SEQUENCES)
        sequences = None
    if isinstance(rederive_subjects, str):
        rederive_subjects = (rederive_subjects,)
    # The lock spans the whole window — from the read of the recorded table to the commit — so it is
    # taken here and not inside the run. A `write=False` caller touches no file and takes none.
    with (
        spec_lock(spec_dir, enabled=write, error=EnrichmentError),
        enrichment_answer_run(answer_store) as answers,
    ):
        result = _run_enrichment(
            spec_dir,
            mode=mode,
            offline=offline,
            pgs_client=pgs_client,
            pgs_mirror=pgs_mirror,
            pgs_file=pgs_file,
            max_score_terms=max_score_terms,
            declared_use=declared_use,
            ensembl_cache=ensembl_cache,
            rsid_index=rsid_index,
            clinvar_cache=clinvar_cache,
            pubmind_cache=pubmind_cache,
            civic_cache=civic_cache,
            clinvar_gkm_cache=clinvar_gkm_cache,
            dbsnp_history_cache=dbsnp_history_cache,
            use_clinvar=use_clinvar,
            use_gnomad=use_gnomad,
            download=download,
            genome_build=genome_build,
            write=write,
            mint_vrs=mint_vrs,
            verify_ref=verify_ref,
            verify_clinsig=verify_clinsig,
            verify_rsids=verify_rsids,
            verify_datasets=verify_datasets,
            keep_par_twin=keep_par_twin,
            rederive=rederive or rederive_subjects is not None,
            rederive_subjects=frozenset(rederive_subjects) if rederive_subjects is not None else None,
            verify_written_only=verify_written_only,
            keep_staging=keep_staging,
            progress=progress,
            resolver=resolver,
            gnomad_client=gnomad_client,
            grch37_client=grch37_client,
            release_probes=release_probes,
            eutils=eutils,
            sequences=sequences,
        )
        result.answer_usage = answers.report()
        for line in answer_usage_lines(result.answer_usage):
            logger.info("%s", line)
        return result


def _settle_by_reference(
    constraint: str, locus: ResolvedLocus, read_window: Callable[[str, int, int], str | None]
) -> bool | None:
    """Settle `hosting_verdict`'s arm 9 (same event size, different content) with the reference (RM274).

    The genotype of an rsID-only row has no position, but it claims to be this locus's allele, so the
    question is whether any spelling of the locus's indel carries the genotype's payload. `True` if
    one does; `False` if an alt of the same size exists and none of its spellings do; `None` when the
    genotype is not one plain insertion/deletion against the empty allele, or a reference read failed.
    """
    called = {a.upper() for a in split_genotype(constraint) if not is_unobservable_allele(a)}
    reduced = parsimony_reduce(called)
    if len(reduced) != 2 or "" not in reduced:
        return None
    (payload,) = reduced - {""}
    if not ALLELE_PATTERN.match(payload):
        return None
    chrom, start, ref = locus.get("chrom"), locus.get("start"), str(locus.get("ref") or "")
    if chrom is None or start is None or not ref:
        return None
    same_size = unreadable = False
    for alt in str(locus.get("alts") or "").split(","):
        alt = alt.strip()
        if not alt or abs(len(ref) - len(alt)) != len(payload):
            continue
        payloads = _indel_payloads(str(chrom), int(start), ref, alt, read_window)
        if payloads is None:
            unreadable = True
            continue
        same_size = True
        if payload in payloads:
            return True
    if unreadable:
        return None
    return False if same_size else None


ReadWindow = Callable[[str, int, int], str | None]

#: The `source` values the live Ensembl link writes (and journals): REST, the retired GraphQL leg, and
#: the fallback a host's resolver gets when it names none.
_LIVE_ENSEMBL_LINKS: frozenset[str] = frozenset({"ensembl-rest", "ensembl-graphql", "ensembl"})


def _hostings(
    constraint: str | None, loci: list[ResolvedLocus], read_window: ReadWindow | None
) -> list[tuple[bool | None, bool | None]]:
    """`(verdict, settled)` per locus: can it host the authored genotype, and did the reference decide it.

    The allele-aware filter's one predicate, read by the assembly loop and by the chain's fall-through
    (RM382), so the two cannot disagree about which answer was rejected (`@parity-by-check`). The
    genotype is read in its site's frame first (`site_verdicts`, RM381), so a padded `GTT/GTTT` names
    one piece of the site and its siblings do not host it; a `None` left there is settled against the
    GRCh38 reference where one is readable (RM274), and `settled` says so, since the loop logs that arm
    apart. A subject with no constraint hosts every locus: nothing is known about which allele it is
    about. The verdicts are per list, not per locus, because the frame is read over a site's loci.
    """
    if constraint is None:
        return [(True, None)] * len(loci)
    framed = site_verdicts(
        constraint, [(lo.get("chrom"), lo.get("start"), lo.get("ref"), lo.get("alts")) for lo in loci]
    )
    out: list[tuple[bool | None, bool | None]] = []
    for lo, verdict in zip(loci, framed, strict=True):
        settled = (
            _settle_by_reference(constraint, lo, read_window)
            if verdict is None and read_window is not None
            else None
        )
        out.append((settled if settled is not None else verdict, settled))
    return out


def _rejected_by_every_subject(
    constraints: list[str | None], loci: list[ResolvedLocus], read_window: ReadWindow | None
) -> bool:
    """Whether every subject of one rsID rejects every locus a link gave for it (RM382).

    That answer is a miss for the chain: the next link is asked. `False` with no subject to judge (an
    rsID only a pair names, which no link is asked live for) and for any subject that hosts a locus or
    leaves one undecided, so an answer somebody can use is never replaced.
    """
    return bool(constraints) and all(
        all(verdict is False for verdict, _ in _hostings(c, loci, read_window)) for c in constraints
    )


def _allele_mismatch(
    rsid: str,
    constraint: str | None,
    answers: list[tuple[str, list[ResolvedLocus]]],
    placed_by: str | None = None,
) -> AlleleMismatch:
    """The finding for one subject whose links' answers were rejected, naming every link and locus."""
    loci = [lo for _, given in answers for lo in given]
    return AlleleMismatch(
        rsid=rsid,
        genotype=constraint or "",
        loci=tuple(f"{lo.get('chrom')}:{lo.get('start')} {lo.get('ref')}>{lo.get('alts')}" for lo in loci),
        offered=tuple(f"{lo.get('ref')}>{lo.get('alts')}" for lo in loci),
        strand_flip=constraint is not None
        and any(strand_flip_explains(constraint, lo.get("ref"), lo.get("alts")) for lo in loci),
        links=tuple(link for link, _ in answers),
        placed_by=placed_by,
    )


def _spelling_of(locus: ResolvedLocus, read_window: ReadWindow | None) -> SpellingVerdict:
    """`spelling_verdict` over a locus dict as a link gives it."""
    return spelling_verdict(
        str(locus.get("chrom")),
        locus.get("start"),
        locus.get("ref"),
        locus.get("alts"),
        read_window,
    )


def _wider_answer(
    offered: Iterable[ResolvedLocus], placed: Iterable[ResolvedLocus], genome_build: str
) -> str | None:
    """`source_loci` for the rows written under an rsID's key: every place offered, where that is wider.

    `offered` is every locus the links answered the rsID with this run, before the hosting filter, a
    disputed placement (RM267) and the pseudoautosomal choice; `placed` is the loci the rows written for it
    stand for, each respelled piece's source locus included (RM270's respelling moves a start, it drops
    nothing, and RM374 already reads a respelling apart). Compared as places with a pseudoautosomal Y read
    as its X partner, the compiler's own fold, so a PAR twin or a respelled indel is not "wider". `None`
    where nothing offered is missing, so a cleanly resolved rsID carries nothing new (RM387).
    """
    offered_places = {p for lo in offered if (p := _place_of(lo)) is not None}
    placed_places = {p for lo in placed if (p := _place_of(lo)) is not None}
    folded = {_par_folded(p, genome_build) for p in placed_places}
    if not {p for p in offered_places if _par_folded(p, genome_build) not in folded}:
        return None
    return source_loci_cell(offered_places)


def _place_of(locus: ResolvedLocus) -> tuple[str, int] | None:
    chrom, start = normalize_chrom(_text(locus.get("chrom"))), locus.get("start")
    return None if chrom is None or start is None else (chrom, int(start))


def _text(value: object) -> str | None:
    return None if value is None else str(value)


def _par_folded(place: tuple[str, int], genome_build: str) -> tuple[str, int]:
    """A Y pseudoautosomal place as its X partner, as `resolution._place` folds it in the compiler."""
    if place[0] == "Y":
        partner = par_partner(place[0], place[1], build=genome_build)
        if partner is not None:
            return partner
    return place


def _filled_pieces(
    constraint: str | None, locus: ResolvedLocus, read_window: ReadWindow | None
) -> list[tuple[ResolvedLocus, bool | None]]:
    """The loci a filled locus is written as, each with its `left_aligned` verdict (RM270).

    One locus whose ALTs share a leftmost `(start, ref)` is written once in that spelling. One whose
    ALTs land on two references splits (`normalize_locus`), and the hosting filter that kept the
    source locus is asked again of each piece, because the row is about the alleles its genotype names:

    * a genotype spelled in the source locus's own frame names its ALTs exactly, so the piece holding
      them is written — `AGAG/AG` on Ensembl's SHOX site is the deletion, never the duplication;
    * a genotype naming ALTs that landed in two pieces (`AG/AGAGAG`, the deletion and the duplication)
      has no one left-aligned locus to sit on, so the source locus is written whole, as the link gave
      it, and judged;
    * otherwise each piece that can host the genotype is written (`C/CAG` fits either reading, as it
      fitted the source locus), and when none can, the source locus is written whole.
    """
    normalized = normalize_locus(locus, read_window)
    whole: list[tuple[ResolvedLocus, bool | None]] = [({**locus}, _spelling_of(locus, read_window).verdict)]
    if normalized.aligned is None or len(normalized.loci) == 1 or constraint is None:
        return [(piece, normalized.aligned) for piece in normalized.loci]
    ref = str(locus.get("ref") or "").upper()
    alts = [alt.strip().upper() for alt in str(locus.get("alts") or "").split(",")]
    called = {a.upper() for a in split_genotype(constraint) if not is_unobservable_allele(a)}
    named = {normalized.piece_of[alts.index(a)] for a in called if a != ref and a in alts}
    if called and called <= {ref, *alts} and named:
        return [(normalized.loci[named.pop()], True)] if len(named) == 1 else whole
    hosting: list[tuple[ResolvedLocus, bool | None]] = [
        (piece, True)
        for piece in normalized.loci
        if hosting_verdict(constraint, piece.get("ref"), piece.get("alts")) is not False
    ]
    return hosting or whole


def _warn_spellable_deletions(
    rows: Iterable[Subject], *, read_window: ReadWindow | None
) -> tuple[list[SpellableDeletion], str | None]:
    """Spell precise VCF deletions at the stated anchor, without guessing the intended POS.

    Returns the spelled deletions and why some candidate could not be checked: `unsupported` when the
    build has no window reader, `no_reference` when at least one candidate's window could not be read
    (the list then holds only the others), `None` when every candidate was read.
    """
    seen: set[RowKey] = set()
    records: list[SpellableDeletion] = []
    unread = False
    for row in rows:
        if row.chrom is None or row.start is None:
            continue
        if "<" not in (row.alts or "") and "<" not in (row.constraint or ""):
            continue
        tokens = (row.alts or "").split(",")
        if row.constraint:
            tokens.extend(split_genotype(row.constraint))
        for token in tokens:
            deletion = parse_symbolic_allele(token)
            if deletion is None or deletion.kind != "DEL" or not deletion.length:
                continue
            if read_window is None:
                return [], "unsupported"
            key = key_of(key_compared("chrom", row.chrom), key_int(row.start), key_int(deletion.length))
            if key in seen:
                continue
            seen.add(key)
            spelled, read = _deletion_spelling(row.chrom, row.start, deletion.length, read_window=read_window)
            if not read:
                unread = True
            if spelled is None:
                continue
            ref, alt = spelled
            records.append(
                SpellableDeletion(
                    chrom=row.chrom, start=row.start, token=key_allele("allele", token), ref=ref, alt=alt
                )
            )
    total = len(records)
    if total:
        shown = [f"{d.chrom}:{d.start} {d.token} {d.ref}>{d.alt}" for d in records[:DETAIL_LIMIT]]
        tail = f" (+{total - len(shown)} more)" if total > len(shown) else ""
        logger.warning(
            CodedWarning(
                "symbolic_deletion_spellable",
                f"{total} symbolic deletion(s) the reference spells at the stated anchor. "
                f"Check POS and use the spelled alleles: {examples(shown)}{tail}",
            )
        )
    # The reason speaks for the list: set whenever one candidate went unread, so a list beside it is
    # partial, never whole; `None` means every candidate was read (`@unreachable-not-absent`).
    return records, "no_reference" if unread else None


def _mirror_claims(
    subjects: Iterable[Subject],
) -> Iterable[tuple[str | None, str | None, int | None, str | None, str | None, str | None]]:
    return ((v.rsid, v.chrom, v.start, v.constraint, v.ref, v.alts) for v in subjects)


def _check_mirrored_placements(
    spec_dir: Path,
    rows: list[ResolutionRow],
    genome_build: str,
    *,
    result: EnrichmentResult,
    authored: list[Subject],
) -> None:
    """Preview the compiler's positional fill on the proposed table, before any file commits."""
    path = spec_dir / "pharm_variants.csv"
    # Match the compiler’s resolution_skipped_cross_build return in positional.py off GRCh38.
    if genome_build != DEFAULT_GENOME_BUILD or not rows or not path.exists():
        return
    # Subjects collapse drugs and annotations. Read the actual rows for the count and
    # fill only these temporary objects. The overlay must never enter the merge baseline.
    pharm, errors, _ = load_csv_rows(path, PharmVariantRow, path.name)
    if errors:
        raise EnrichmentError(f"pharm_variants.csv is invalid: {errors[0]}")
    asserted = overlaid_input_rows(spec_dir, "resolution.csv", rows, error=EnrichmentError)
    finding = unplaced_mirrored_genotypes(
        pharm_rows=pharm, resolution_rows=asserted, genome_build=genome_build, claims=_mirror_claims(authored)
    )
    result.unplaced_mirrored = finding
    if finding is None:
        return
    message = finding.restated(
        f"{finding} To place the rows, run enrich with the witness lanes and --rederive. "
        "If they answer unplaced, author the event's chrom, start and ref on the pharm_variants.csv rows "
        "(the compiler fills alts), or remove the rows."
    )
    if result.mode == "strict":
        raise EnrichmentError(message.restated(f"strict enrichment: {message}"))
    logger.warning("%s", message)


def _run_enrichment(
    spec_dir: Path,
    *,
    pgs_client: PgsCatalogClient | None,
    pgs_mirror: PgsMirrorClient | None,
    pgs_file: Path | None,
    max_score_terms: int | None,
    declared_use: str,
    mode: str,
    offline: bool,
    ensembl_cache: Path | None,
    rsid_index: Path | None,
    clinvar_cache: Path | None,
    pubmind_cache: Path | None,
    civic_cache: Path | None,
    clinvar_gkm_cache: Path | None,
    dbsnp_history_cache: Path | None,
    use_clinvar: bool,
    use_gnomad: bool,
    download: bool,
    genome_build: str | None,
    write: bool,
    mint_vrs: bool,
    verify_ref: bool,
    verify_clinsig: bool,
    verify_rsids: bool,
    verify_datasets: bool,
    keep_par_twin: bool,
    rederive: bool,
    rederive_subjects: frozenset[str] | None,
    verify_written_only: bool,
    keep_staging: bool,
    progress: Callable[[int, int], None] | None,
    resolver: RsidResolver | None,
    gnomad_client: Optional["GnomadClient"],
    grch37_client: Grch37Client | None,
    release_probes: Mapping[str, ReleaseProbe] | None,
    eutils: EutilsClient | None,
    sequences: SequenceProxy | None,
) -> EnrichmentResult:
    """The run itself, with the advisory lock already held. Every argument is `enrich`'s; see it.

    `eutils` is the bundle's `eutils` field and `sequences` the caller's proxy, already set aside by
    `enrich` under `offline`.

    Split out rather than indented under a `with` so the chain below reads as one straight sequence of
    links and passes, which is how every comment in it is written.
    """
    # Read the species before the build reader validates the whole spec, so an invalid
    # taxon reaches the host as a declaration error even without a build override.
    mismatch = None
    try:
        require_species(spec_dir, pass_name=enrich.__name__)
    except SpeciesMismatch as exc:
        # Only a stated taxon can decline human links and enter species-specific placement.
        if exc.cause != "taxon_outside_coverage" or exc.declined is None:
            raise
        mismatch = exc
    if genome_build is None:
        genome_build = spec_genome_build(spec_dir)
    # The meta-table's member rsIDs (0.8), read here at the start of the run and never inside the late
    # rsID pass: an invalid meta.csv must refuse before any network pass has done work it would discard
    # (`@incidental-call-isolated`).
    member_rsids = meta_member_rsids(spec_dir)
    variants: list[VariantRow] = []
    variants_path = spec_dir / "variants.csv"
    if variants_path.exists():
        variants, errors, _ = load_csv_rows(variants_path, VariantRow, "variants.csv")
        if errors:
            raise EnrichmentError(f"variants.csv is invalid: {errors[0]}")
        # The **third** load site for `variants.csv`, and it needs the same re-stamp the compiler's two
        # already do. `VariantRow._freeze_identity` runs at construction with no module in scope, so it
        # always takes `derive_variant_key`'s GRCh38 default; the compiler fixes that after load in
        # both `validate_spec` and `compile_module`, and this loader was simply never added to the list.
        # The consequence was not cosmetic: `enrich` writes `variant_key` into `resolution.csv`, so a
        # GRCh37 module got a table keyed by `ga4gh:VA.…` GRCh38 ids while the compiler keyed the same
        # rows `6:26093141:G:A` — a resolution table that could not join to the module it was produced
        # for, silently. Warnings are dropped here on purpose: the compiler emits the same ones from its
        # own copy, and repeating them would double every message an author sees for one cause.
        restamp_for_build(variants, genome_build)

    # Existing/human rows are authoritative — merge, never clobber. Keyed by `keys.merge_key`,
    # which returns a **tuple** — the annotation said `str` and nothing reads it, but a wrong one
    # beside a new lookup is how the next reader learns the key shape wrong.
    existing: dict[RowKey, list[ResolutionRow]] = {}
    # Through the shared resolver, so the pass writes back to wherever the module keeps this table —
    # root or `derived/`, whatever it is called. Reading one copy and writing another would leave the
    # module carrying two, which is the collision (RM49/RM51).
    resolution_path = sidecar_path(spec_dir, "resolution.csv", error=EnrichmentError)
    recorded_annotations: dict[str, str | None] = {}
    if write:
        # Fail on a placeholder or half-edited licence table now, before the fetch (S98, RM231).
        recorded_annotations = {
            row.source: row.license_sha256
            for row in require_sources_file(spec_dir, error=EnrichmentError)
            if row.layer == "annotation"
        }
    recorded_rows: list[ResolutionRow] = []
    if resolution_path.exists():
        recorded_rows, errors, _ = load_csv_rows(resolution_path, ResolutionRow, resolution_path.name)
        if errors:
            raise EnrichmentError(f"existing {resolution_path.name} is invalid: {errors[0]}")
        for row in recorded_rows:
            # Keyed by the row's declared *subject* — `ResolutionRow._KEY_FIELDS`, whose rule is
            # `subject` rather than `equality` because one rsID legitimately resolves to several loci
            # and this pass replaces the group whole (S51).
            existing.setdefault(merge_key(row), []).append(row)

    # What the chain treats as already answered. Ordinarily that is every recorded subject —
    # merge-not-clobber, unchanged. Under `rederive` it is nothing at all, so every subject re-enters
    # the worklist and the recorded rows supply the drift baseline, the prior back-filled rsID,
    # and the carry-forward for a subject this run cannot ask about.
    covered: Mapping[RowKey, list[ResolutionRow]] = {} if rederive else existing
    # Unlike an assembly mismatch this also rules out build-free human checks (dbSNP
    # currency, for instance). Stop before even resuming a journal of human answers.
    if mismatch is not None:
        logger.warning("Resolver declined human links. %s", mismatch)
        species_subjects = _subject_rows(spec_dir, variants, genome_build, recorded_rows=recorded_rows)
        if mismatch.declined is not None:
            # RM683: an animal's rsIDs through Ensembl's own species, where its assembly is served.
            placed = place_species_rsids(
                spec_dir,
                authored=species_subjects,
                recorded_rows=recorded_rows,
                genome_build=genome_build,
                species_taxon=mismatch.declined.species,
                declined=mismatch.declined,
                mode=mode,
                offline=offline,
                write=write,
                rederive=rederive,
                rederive_subjects=rederive_subjects,
            )
            if placed is not None:
                return placed
        declined_subjects = _deduplicated(species_subjects)
        unresolved_keys = _unresolved_species_keys(
            declined_subjects, recorded_rows, genome_build=genome_build
        )
        if mode == "strict" and unresolved_keys:
            raise EnrichmentError(
                f"strict enrichment: {len(unresolved_keys)} variant(s) unresolved for this species. "
                f"{examples(unresolved_keys)}. {mismatch}"
            ) from mismatch
        return EnrichmentResult(
            rows=recorded_rows,
            subjects=len(declined_subjects),
            unresolved=unresolved_keys,
            mode=mode,
            declined=mismatch.declined,
        )

    # The Catalog is a human-only source, so its terms are prepared only once the species decision above
    # has let the run through: a declined run asks it nothing and reads none of its local inputs (RM685).
    catalog = prepare_catalog_terms(
        spec_dir,
        genome_build,
        offline=offline,
        rederive=rederive and rederive_subjects is None,
        strict=mode == "strict",
        client=pgs_client,
        mirror=pgs_mirror,
        pinned_licenses=frozenset(source for source, pin in recorded_annotations.items() if pin),
        write=write,
        download=download,
        error=EnrichmentError,
        pgs_file=pgs_file,
        max_score_terms=max_score_terms,
    )

    # The staged answers, in the target's own directory. `write=False` stages nothing: a caller that
    # touches no file has nothing to commit toward, and staging would leave droppings behind instead.
    journal = ResolutionJournal(resolution_path, genome_build=genome_build, enabled=write, rederive=rederive)
    staged = journal.resume()

    if genome_build != genome_build.strip() or genome_build != "GRCh38":
        logger.warning(
            # Scoped to *coordinate* resolution, because that is all it was ever true of. The
            # unqualified "no lookup runs" reads as a promise about the whole run, and the same run
            # asks dbSNP whether each authored rsID is current — legitimately, since an rsID names a
            # variant without naming an assembly, so its currency is a build-free question. A module
            # that authors rsIDs therefore got a banner saying nothing was looked up beside a
            # `verification.json` recording an rsID check over real subjects.
            "Coordinate resolution is GRCh38-bound; the module declares genome_build=%r, so no "
            "position is looked up and no lookup result is recorded (RM15). Every resolver link "
            "below is gated on GRCh38 — resolving against Ensembl and stamping the answer under %r "
            "would record a coordinate from a different assembly as this module's own. Authored "
            "coordinates are still transcribed verbatim, and build-free checks (rsID currency) still "
            "run.",
            genome_build,
            genome_build,
        )

    # Every table that can ask for a coordinate, not just variants.csv (a PGx module has none).
    alt_claims: dict[KeyVariant, dict[str, Subject]] = {}
    mirror_rows: list[Subject] = []
    authored_rows = _subject_rows(
        spec_dir,
        variants,
        genome_build,
        recorded_rows=recorded_rows,
        alt_claims=alt_claims,
        mirror_rows=mirror_rows,
    )
    subjects = _deduplicated(authored_rows)
    haplotype_alts = _haplotype_alts(authored_rows)
    # Read off the recorded rows before anything below edits one, and out of every count below (RM569).
    leftovers = _leftovers(recorded_rows, subjects)
    if rederive_subjects is not None:
        # An unselected gap has no row to carry. Keeping it in the covered partition prevents
        # a fetch, and the assembly loop reports it unresolved just like an empty placement.
        covered = {
            _subject_key(v): existing.get(_subject_key(v), [])
            for v in subjects
            if v.variant_key not in rederive_subjects
        }
    check_subjects = (
        [v for v in subjects if _subject_key(v) not in covered] if verify_written_only else subjects
    )

    # The progress unit. Constructed here because this is the first moment `total` is knowable, and it
    # reports `(0, total)` immediately so a caller rendering a bar has the denominator before any work
    # starts. Subjects that share an rsID settle together, which is why the map is built once.
    tracker = SubjectProgress(len(subjects), progress)
    subjects_of_rsid: dict[str, list[str]] = {}
    for v in subjects:
        if v.rsid:
            subjects_of_rsid.setdefault(v.rsid, []).append(v.variant_key)
    tracker.settle(v.variant_key for v in subjects if _subject_key(v) in covered)

    # Partition the subjects that still need work (skip those an existing row already covers).
    # A live dbSNP coordinate may be withdrawn on this lap. Ask the normal placement chain
    # for its alternative before the currency check, even on a merge. The covered answer still
    # wins unless dbSNP confirms the withdrawal.
    live_dbsnp_keys = {
        _subject_key(v)
        for v in check_subjects
        if verify_rsids
        and not offline
        and any(r.rsid_status == "live" and r.authority == "dbsnp" for r in covered.get(_subject_key(v), ()))
    }
    need_pos = [
        v
        for v in subjects
        if v.rsid is not None
        and v.chrom is None
        and (_subject_key(v) not in covered or _subject_key(v) in live_dbsnp_keys)
    ]
    need_rsid = [
        v for v in subjects if v.rsid is None and v.chrom is not None and _subject_key(v) not in covered
    ]
    # Rows that authored BOTH halves of the identity. They need no resolution, which is exactly why
    # nothing used to look at them: they fall through to the verbatim branch below. But an authored
    # pair is a *claim* — this rsID sits at this coordinate — and this tier is the only one that can
    # compare it with a reference (`rsid_coordinate_agreement`). Deliberately **not** exempted by an
    # existing `resolution.csv` row: that row is machine-written or hand-corrected, not the reference,
    # so skipping the pairs it covers would compare the module against itself.
    verify_pairs = [
        (v.rsid, v.chrom, v.start, v.ref)
        for v in check_subjects
        if v.rsid is not None and v.chrom is not None and v.start is not None
    ]

    rsid_to_loci: dict[str, list[ResolvedLocus]] = {}
    source_of_rsid: dict[str, str] = {}
    # A snapshot that is present and will not answer. Distinct from having none: the pair check below
    # reports `no_reference` either way, but a run that had no snapshot and one whose snapshot is
    # broken are different remedies, so the sentence differs and the log names the file.
    snapshot_unusable = False
    # rsIDs the live link could not put a question to at all — a failed request, not an empty answer.
    unreachable_rsids: set[str] = set()
    # Live Ensembl answered with one-sided indels whose anchor base could not be read (RM268). Warned
    # apart from `unreachable_rsids`, and named on the result since RM272.
    unanchored_rsids: set[str] = set()
    # rsIDs a rung answered with no nucleotide allele at any locus (RM271), from the snapshot and from
    # the live resolver. Reduced to the ones left with no locus at all when the result is built (RM272).
    non_nucleotide_rsids: set[str] = set()
    unconsulted_rsids: set[str] = set()  # nobody looked (RM98) — see the EnrichResult field
    # The source answered and every locus it gave was rejected by the allele-aware filter (S85). A
    # list rather than a set: it carries a finding per subject, not a bare id.
    allele_mismatches: list[AlleleMismatch] = []
    # Rejected answers a later link superseded by placing the rsID (RM382), per subject.
    superseded_answers: list[AlleleMismatch] = []
    # Reverse (position→rsid) back-fill is allele-aware and keeps ALL candidates per authored allele,
    # so we can take a deterministic pick and flag a genuine multi-rsid allele as ambiguous rather than
    # guessing an allele-blind label (which was the mis-attribution / reverse-round-trip drift).
    # Initialized before the lookup, not inside it: the call can fail (a present-but-unqueryable
    # cache) and the loops below still have to have something to iterate.
    # Per link, in link order: (chrom,start,ref,alt) -> {candidate rsID: its loci at the position}. The
    # loci are what narrows a subject's candidates by its alleles (RM438, `_back_fill_candidates`).
    rev_loci: dict[
        str, dict[tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]]
    ] = {}
    # **Which position→rsID maps were read this run (RM393)**, by the link name a back-filled row records
    # in `source` (`cache` for the Ensembl snapshot, `clinvar`). Only those two snapshot links fill
    # `rev_loci` — no live link answers a position — so an empty candidate list is an answer only
    # from a map that was read: a recorded back-fill whose link's map was not read this run (no snapshot,
    # or a failed pull of one while the other is present) was not re-asked. Narrower than
    # `rsid_links_consulted` below on purpose: that one is also true for a run that may go live, which
    # back-fills nothing.
    reverse_maps_read: set[str] = set()
    positions = [(v.chrom, v.start, v.ref, _authored_alt(v)) for v in need_rsid]
    # **Every genotype a variant's rows author** narrows its back-filled rsID (RM438), never the first
    # row's alone: a key authored `C/C` then `A/G` would otherwise narrow on the hom-ref call, which
    # refutes nothing, and stay ambiguous on the order the author typed. A subject from another table
    # (a pharm genotype, a haplotype's allele) narrows on its own constraint.
    key_genotypes: dict[str, list[str | None]] = {}
    for variant in variants:
        if variant.variant_key is not None:
            key_genotypes.setdefault(variant.variant_key, []).append(variant.genotype)

    def _back_fill_candidates(v: Subject) -> tuple[list[str], str]:
        """The subject's candidate rsIDs from the first link that has one hosting it, and that link.

        `_hosting_rsids` is the rule `resolve_variants` asks too. A link whose candidates the subject's
        alleles all refute is a miss for the chain, as a rejected forward answer is (RM382), so the next
        link is read; none hosting leaves no candidate, an answer rather than an unknown.
        """
        pt = (v.chrom, v.start, v.ref, _authored_alt(v))
        genotypes = (
            key_genotypes.get(v.variant_key, [v.constraint]) if v.origin == "variants.csv" else [v.constraint]
        )
        for link, by_position in rev_loci.items():
            hosting = _hosting_rsids(by_position.get(pt, {}), v.ref, v.alts, genotypes)
            if hosting:
                return hosting, link
        return [], "authored"

    # One proxy, one read cache for the run: the hosting filter settles an undecided indel with it
    # (RM274), at each link's answer (RM382) and again in the assembly loop, and minting and the
    # reference check reuse it after the table is assembled. Lazy, so nothing is read until asked. A
    # caller's proxy is that one (RM404, S157), and nothing below builds a second.
    caller_sequences = sequences is not None
    if sequences is None:
        sequences = SequenceProxy(offline=offline)
    # Read through this run's view: the proxy's answers, and this run's failures, which a caller's proxy
    # shared by the next run never carries (RM404).
    sequences = held_by_one_run(sequences, offline=offline)
    read_window = _grch38_window(sequences.subsequence) if genome_build == "GRCh38" else None
    # One minter for the run too: the placement comparison below and the stamping after the table
    # both mint, and sharing it shares the proxy's read cache.
    minter = VrsMinter(offline=offline, sequences=sequences)

    def mint(chrom: str, start: int, ref: str, alt: str) -> str | None:
        """One allele's VRS id, or `None`: what the shared spelling judge (`events`) mints with."""
        return minter.mint(chrom, start, ref, alt)[0]

    # **A rejected answer is a miss for the chain (RM382).** Every link below asks only about rsIDs
    # not yet in `rsid_to_loci`, and the hosting filter runs after all of them, so an answer whose
    # every locus the authored genotype cannot host ended the chain: the next link, which may place
    # the identity, was never asked, and the row went out `not_found` about an rsID the source has.
    # `pathogenic_clinvar`'s `rs613985` is the measured case — the split Ensembl snapshot's only
    # locus is `3:159434329 T>G`, ClinVar's is the authored 13 bp deletion at `11:5226724`. So each
    # link's answers pass through the filter's own predicate as they arrive, and one every subject of
    # the rsID rejects is set aside, which leaves the rsID open for the next link. Per rsID, never per
    # subject: a link answers an rsID, and the placement comparison (RM267) takes one authority per
    # rsID. Only an rsID-only subject is a reason to ask on (no link is asked live for a pair, S104),
    # but a pair that can host the answer keeps it, since the forward branch records it for the pair
    # too. The links' gates are untouched; withdrawing the answer is what reopens them.
    asks_on = {v.rsid for v in need_pos if v.rsid}
    judges: dict[str, list[str | None]] = {}
    for v in subjects:
        if v.rsid and (_subject_key(v) not in covered or _subject_key(v) in live_dbsnp_keys):
            judges.setdefault(v.rsid, []).append(v.constraint)
    # rsID → every rejected `(link, loci)`, in chain order.
    rejected_answers: dict[str, list[tuple[str, list[ResolvedLocus]]]] = {}
    # The rsIDs no link placed, whose first answer is put back for the assembly loop below.
    restored_rsids: set[str] = set()
    # rsIDs seeded from an interrupted run's journal (RM373); defined here because a withdrawal drops
    # one, so a later link's answer this run is stamped with its own release.
    staged_rsids: set[str] = set()

    mirror_subjects: dict[str, list[Subject]] = {}
    for subject_row in mirror_rows:
        if subject_row.rsid:
            mirror_subjects.setdefault(subject_row.rsid, []).append(subject_row)

    def rejected_target(rs: str, loci: list[ResolvedLocus]) -> bool:
        # The chain can set aside an answer before placement is compared.
        # Ask the same module-wide question here, including on a dbSNP
        # replacement, or a first-row rejection can erase a sibling's locus.
        constraints = judges.get(rs, [])
        claims = mirror_subjects.get(rs, [])
        if genome_build == "GRCh38" and len(loci) > 1 and len(claims) > 1:
            vetoed: set[str] = set()
            omitted = mirror_exclusions(
                {rs: [locus_key(lo) for lo in loci]}, claims=_mirror_claims(claims), stopped=vetoed
            )
            if rs in vetoed or rs in omitted:
                constraints = [row.constraint for row in claims]
                loci = [lo for i, lo in enumerate(loci) if i not in omitted.get(rs, set())]
        return _rejected_by_every_subject(constraints, loci, read_window)

    def withdraw_rejected(rsids: Iterable[str]) -> None:
        """Set aside each answer no subject of its rsID can host, so the next link is asked."""
        for rsid in list(rsids):
            loci = rsid_to_loci.get(rsid)
            if rsid in asks_on and loci and rejected_target(rsid, loci):
                link = source_of_rsid.pop(rsid, "cache")
                rejected_answers.setdefault(rsid, []).append((link, rsid_to_loci.pop(rsid)))
                staged_rsids.discard(rsid)
                logger.info(
                    "%s: %s answered %s, which no authored genotype for it can sit on; the next link is "
                    "asked (RM382).",
                    rsid,
                    link,
                    ", ".join(
                        f"{lo.get('chrom')}:{lo.get('start')} {lo.get('ref')}>{lo.get('alts')}" for lo in loci
                    ),
                )

    def rejected_from(rsid: str, links: frozenset[str]) -> bool:
        """Whether one of `links` already answered `rsid` this run and was set aside (a resumed run)."""
        return any(link in links for link, _ in rejected_answers.get(rsid, ()))

    # ── Ensembl cache link (offline, first) ────────────────────────────────────────────────────
    unavailable_source: str | None = None
    cache_failure: OSError | None = None
    snapshot_absent: set[str] = set()
    try:
        reference = resolve_ensembl_reference(ensembl_cache)
        if reference is None and not offline and download:
            try:
                ensure_snapshot(ensembl_cache)
            except LaneInspectionError:
                raise
            except Exception as exc:  # provisioning is best-effort; degrade to live/offline
                logger.warning("Snapshot provisioning failed (%s); continuing without cache.", exc)
            else:
                reference = resolve_ensembl_reference(ensembl_cache)
    except LaneInspectionError as exc:
        reference = None
        cache_failure = exc
    if reference is not None and (need_pos or need_rsid or verify_pairs) and genome_build == "GRCh38":
        # The verify rsIDs ride in the batch this call was already making, which is the whole cost of
        # the pair check. `verify_pairs` is in the gate too: a module where *every* row authors both
        # halves has empty `need_pos` and `need_rsid`, so the snapshot would never be opened and the
        # check would silently never run on exactly the modules it exists for.
        rsids = [v.rsid for v in need_pos if v.rsid] + [rsid for rsid, _, _, _ in verify_pairs]
        try:
            rev_loci["cache"] = {}
            rsid_to_loci, _, _ = _lookup_loci(
                reference,
                rsids,
                positions,
                non_nucleotide=non_nucleotide_rsids,
                candidate_loci=rev_loci["cache"],
                absent=snapshot_absent,
                rsid_index=rsid_index,
            )
            reverse_maps_read.add("cache")
        except EnsemblReferenceUnavailable as exc:
            reference = None
            cache_failure = exc
        except Exception as exc:
            # Inspection failures already degrade. Other failures (e.g. a foreign schema)
            # stay fatal when coordinates were needed, and advisory for a pair check alone.
            if isinstance(exc, LaneInspectionError) or isinstance(exc.__cause__, LaneInspectionError):
                reference = None
                logger.warning("%s", exc)
            else:
                if need_pos or need_rsid:
                    raise
                logger.warning(
                    "Ensembl reference at %s is present but not queryable (%s); the rsID↔coordinate "
                    "check is recorded as unrun. Rebuild it with `just-dna-enricher cache pull`.",
                    reference,
                    exc,
                )
            snapshot_unusable = True
        for rsid in rsid_to_loci:
            source_of_rsid[rsid] = "cache"
        tracker.settle(k for rsid in rsid_to_loci for k in subjects_of_rsid.get(rsid, ()))
        withdraw_rejected(rsid_to_loci)

    if cache_failure is not None:
        unavailable_source = "cache"
        snapshot_unusable = True
        if need_pos or need_rsid:
            asked = sorted(
                {v.rsid for v in need_pos if v.rsid}
                | {v.variant_key for v in need_rsid}
                | {rsid for rsid, _, _, _ in verify_pairs}
            )
            logger.warning(
                "Ensembl cache could not be asked for %d subject(s): %s. %s",
                len(asked),
                examples(asked),
                cache_failure,
            )
        elif verify_pairs:
            logger.warning(
                "Ensembl cache could not be asked, so the rsID↔coordinate check is recorded as unrun. %s",
                cache_failure,
            )
        else:
            logger.warning("%s", cache_failure)

    # ── ClinVar cache link (offline, after Ensembl cache, before live) ─────────────────────────
    # Fills only what the Ensembl cache missed, stamping source="clinvar". Placing it after the
    # Ensembl cache keeps a both-caches variant on source="cache"/Ensembl `alts`, so no compiled
    # module's artifact.digest moves. Offline uses a local ClinVar cache only (no download).
    # Located once rather than inside the link, because the clin_sig cross-check below needs the same
    # snapshot even when every variant is already resolved and the link itself has nothing to do.
    clinvar_ref: Path | None = None
    clinvar_failure: str | None = None
    if (use_clinvar or verify_clinsig) and genome_build == "GRCh38":
        try:
            clinvar_ref = resolve_clinvar_reference(clinvar_cache)
            if clinvar_ref is None and not offline and download:
                try:
                    ensure_clinvar_snapshot(clinvar_cache)
                except LaneInspectionError:
                    raise
                except Exception as exc:  # provisioning is best-effort; degrade to live/offline
                    logger.warning("ClinVar snapshot provisioning failed (%s); continuing without it.", exc)
                else:
                    clinvar_ref = resolve_clinvar_reference(clinvar_cache)
        except LaneInspectionError as exc:
            clinvar_failure = str(exc)
            logger.warning("ClinVar cache could not be asked. %s", exc)
            if (
                use_clinvar
                and offline
                and reference is None
                and unavailable_source is None
                and (need_pos or need_rsid)
            ):
                unavailable_source = "clinvar"

    # The PubMind snapshot is the concordance check's *second* authority (RM134 § B), and it is
    # located beside ClinVar's for the same reason ClinVar's is located outside its own link: one
    # resolution, read by the pass that needs it. It is **not** a resolver link and never becomes one
    # — PubMind's coordinates are back-mappings of extracted text (`@source-vs-authority`) — so this
    # sits after the link above rather than inside it. **No `ensure_*` beside it, deliberately**: the
    # snapshot is operator-built and `pubmind publish` refuses, so nothing provisions it for you and
    # a missing one reads `unchecked` rather than becoming a download this run should attempt.
    pubmind_ref: Path | None = None
    pubmind_failure: str | None = None
    if verify_clinsig and genome_build == "GRCh38":
        try:
            pubmind_ref = resolve_pubmind_reference(pubmind_cache)
        except LaneInspectionError as exc:
            pubmind_failure = str(exc)
            logger.warning("PubMind snapshot could not be read: %s", exc)

    if use_clinvar and genome_build == "GRCh38" and (need_pos or need_rsid):  # noqa: SIM102
        # Kept nested: the outer clause is the build/mode gate, the inner is whether a cache resolved.
        if clinvar_ref is not None:
            cv_rsids = [v.rsid for v in need_pos if v.rsid and v.rsid not in rsid_to_loci]
            # A position is asked of ClinVar while some subject there has no hosting candidate yet.
            cv_need_rsid = [v for v in need_rsid if not _back_fill_candidates(v)[0]]
            cv_positions = list(
                dict.fromkeys((v.chrom, v.start, v.ref, _authored_alt(v)) for v in cv_need_rsid)
            )
            cv_rsid_to_loci: dict[str, list[ResolvedLocus]] = {}
            cv_pos_candidates: dict[tuple[str | None, int | None, str | None, str | None], list[str]] = {}
            if cv_rsids or cv_positions:
                # A *located* cache can still be unusable: a stale snapshot, a hand-built parquet, or
                # one produced by a different tool has different columns, and the query then raises
                # rather than returning nothing. That must degrade to "this link had no answer" like
                # every other miss — one optional link's bad data should never sink an enrichment that
                # the Ensembl cache and the live chain can still complete. (Failing hard here was a
                # real crash for anyone whose cache dir held a foreign ClinVar parquet.)
                try:
                    cv_candidate_loci: dict[
                        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
                    ] = {}
                    cv_rsid_to_loci, cv_pos_candidates, _ = clinvar._lookup_loci(
                        clinvar_ref, cv_rsids, cv_positions, cv_candidate_loci
                    )
                    rev_loci["clinvar"] = cv_candidate_loci
                    reverse_maps_read.add("clinvar")
                except clinvar.ClinVarReferenceUnavailable as exc:
                    asked = sorted(set(cv_rsids) | {v.variant_key for v in cv_need_rsid})
                    logger.warning("ClinVar cache could not be asked for %s. %s", ", ".join(asked), exc)
                    clinvar_ref = None
                    if offline and reference is None and unavailable_source is None:
                        unavailable_source = "clinvar"
                except Exception as exc:
                    logger.warning(
                        "ClinVar reference at %s is present but not queryable (%s); continuing "
                        "without the ClinVar link. Rebuild it with `just-dna-enricher clinvar build`.",
                        clinvar_ref,
                        exc,
                    )
                    if isinstance(exc, LaneInspectionError) or isinstance(exc.__cause__, LaneInspectionError):
                        clinvar_ref = None
            if cv_rsid_to_loci or cv_pos_candidates:
                for rsid, loci in cv_rsid_to_loci.items():
                    if rsid not in rsid_to_loci:
                        rsid_to_loci[rsid] = loci
                        source_of_rsid[rsid] = "clinvar"
                tracker.settle(k for rsid in cv_rsid_to_loci for k in subjects_of_rsid.get(rsid, ()))
                withdraw_rejected(cv_rsid_to_loci)

    # ── staged answers from an interrupted run, between the caches and the live links ──────────
    # Placed exactly here, and the position is the whole reason a resumed run reproduces an
    # uninterrupted one. Only the *live* links journal, so a staged answer is by construction one no
    # cache had; seeding it after the caches lets a snapshot provisioned between the kill and the
    # resume win the variant it would have won on a first run, and seeding it before the live links
    # keeps the request from being made a second time. Nothing derived from an answer is staged — the
    # hosting filter, the pseudoautosomal selection, `locus_index` and the minted ids all recompute —
    # so a flag that changed between the two runs changes the table, exactly as it would have.
    #
    # **A staged answer is honoured only if the link that produced it would run this time.** The two
    # gates below are the live links' own — the same names decide whether each block executes — so a
    # `--no-gnomad` or `--offline` resume drops what that link had already answered instead of
    # stamping a `source="gnomad"` row a first run with those flags would never have written. `alts`
    # is a fact column, so honouring a disabled link would move the compiled digest too.
    live_ensembl_runs = not offline and genome_build == "GRCh38"
    gnomad_runs = use_gnomad and not offline and genome_build == "GRCh38"
    dropped_link: list[str] = []
    # A seeded answer's release was never written down by the run that asked, so it is recorded as
    # unknown rather than as this run's (RM373): `staged_rsids`, defined with the fall-through above.
    for rsid, (staged_source, staged_loci) in staged.items():
        if rederive_subjects is not None and rsid not in asks_on:
            continue
        if not (gnomad_runs if staged_source == "gnomad" else live_ensembl_runs):
            dropped_link.append(staged_source)
            continue
        if rsid not in rsid_to_loci:
            rsid_to_loci[rsid] = staged_loci
            source_of_rsid[rsid] = staged_source
            staged_rsids.add(rsid)
            withdraw_rejected((rsid,))
        tracker.settle(subjects_of_rsid.get(rsid, ()))
    if dropped_link:
        logger.info(
            "%d staged answer(s) are not seeded because the link that produced them is switched off "
            "this run (%s): a resume must reproduce the run its flags describe, not the run that was "
            "killed. Their subjects go back to the chain.",
            len(dropped_link),
            ", ".join(sorted(set(dropped_link))),
        )

    # ── live Ensembl link (REST), for cache misses, unless offline ─────────────────────────────
    ensembl_link: object | None = None
    # How many 410s a caller's resolver had met before this run asked (RM446): its `retired` outlives runs.
    ensembl_mark: int | None = None
    # The data release live REST answered from, asked once and only when it answered (RM373). Read by
    # `EnsemblResolver` only: a host may inject a resolver that cannot say, and that one records none.
    rest_release: str | None = None
    if live_ensembl_runs:
        # Once per rsID: a second request for an answer just set aside would record the same rejection twice.
        # Never an rsID whose live answer, staged by an interrupted run, was just set aside: asking again
        # would get the same answer and journal it twice.
        missing = list(
            dict.fromkeys(
                v.rsid
                for v in need_pos
                if v.rsid and v.rsid not in rsid_to_loci and not rejected_from(v.rsid, _LIVE_ENSEMBL_LINKS)
            )
        )
        if missing:
            owned_resolver: EnsemblResolver | None = None
            # With a caller's proxy, the resolver the run builds reads an indel's anchor base through it
            # (RM404); with none, it builds its own as before 0.9. A caller's resolver is never altered.
            if resolver is not None:
                client = resolver
            elif caller_sequences:
                client = owned_resolver = EnsemblResolver(sequences=sequences)
            else:
                client = owned_resolver = EnsemblResolver()
            ensembl_link = client
            ensembl_mark = retired_mark(client)
            rest_answered = False
            try:
                # RM401: many rsIDs per request where the resolver can (`BatchResolver`, public since
                # RM404), each answer taken and journalled below before the next batch is asked; one at a
                # time where it cannot (a host's resolver written before it).
                live_answers = (
                    client.resolve_rsids_batched(missing)
                    if isinstance(client, BatchResolver)
                    else ((rsid, client.resolve_rsid(rsid)) for rsid in missing)
                )
                for rsid, (live_loci, src) in live_answers:
                    rest_answered = rest_answered or (live_loci is not None and src == "ensembl-rest")
                    # RM272: the resolver names an rsID whose every mapping carried no nucleotide
                    # allele. Read by attribute because a host may inject its own resolver, and one
                    # that does not collect them simply contributes none.
                    if live_loci == [] and rsid in getattr(client, "non_nucleotide_rsids", ()):
                        non_nucleotide_rsids.add(rsid)
                    if live_loci is None and src is not None:
                        # Ensembl answered, with one-sided indels whose anchor base could not be read
                        # (RM268). Unchecked like a failed request, and no row for the same reason,
                        # but not named as one: the request did not fail.
                        unanchored_rsids.add(rsid)
                    elif live_loci is None:
                        # Could not ask (S20). Distinct from an empty answer, and the distinction has
                        # to survive to the row-writing loop below, which would otherwise record
                        # `status="not_found", source="ensembl"` — a negative nobody established.
                        unreachable_rsids.add(rsid)
                    elif live_loci:
                        rsid_to_loci[rsid] = live_loci
                        source_of_rsid[rsid] = src or "ensembl"
                        # Staged before the next request is made, which is what makes minute 29
                        # recoverable: everything answered so far is already on disk when the kill
                        # arrives (a batch's answers each, before the next batch is asked, RM401). Only a positive answer is staged — a request that failed is
                        # unchecked rather than absent, and freezing that into the journal would turn
                        # a transient outage into a permanent negative on every future run.
                        journal.record(rsid, src or "ensembl", live_loci)
                        tracker.settle(subjects_of_rsid.get(rsid, ()))
                        withdraw_rejected((rsid,))
                # Only our own client: its `data_release` withholds rather than raises, and a host's
                # resolver makes no such promise, so an optional provenance label could abort the run.
                if rest_answered and isinstance(client, EnsemblResolver):
                    rest_release = client.data_release()
            finally:
                if owned_resolver is not None:
                    owned_resolver.close()

    # ── live gnomAD link (LAST), for what nothing else could resolve ───────────────────────────
    # Last place is deliberate and load-bearing, for the same reason ClinVar sits after the Ensembl
    # cache: `alts` is in RESOLUTION_FACT_FIELDS, so whichever link wins a variant decides that
    # variant's alt list and therefore its `weights.parquet` bytes. gnomAD reports only the alleles
    # *observed in gnomAD*, not every allele dbSNP knows, so promoting it would narrow some already-
    # compiled module's alts and move its artifact.digest. Going last means it can only ever add
    # variants nothing else had — a strictly additive link.
    if gnomad_runs:
        missing = [
            v.rsid
            for v in need_pos
            if v.rsid and v.rsid not in rsid_to_loci and not rejected_from(v.rsid, frozenset({"gnomad"}))
        ]
        if missing:
            owned = gnomad_client is None
            gnomad_link_client = gnomad_client or GnomadClient()
            try:
                for rsid, loci in gnomad_link_client.resolve_rsids(missing).items():
                    if loci and rsid not in rsid_to_loci:
                        rsid_to_loci[rsid] = loci
                        source_of_rsid[rsid] = "gnomad"
                        journal.record(rsid, "gnomad", loci)
                        tracker.settle(subjects_of_rsid.get(rsid, ()))
                        withdraw_rejected((rsid,))
                # An rsID gnomAD answered with an error is named, and its row stays whatever an earlier
                # link answered: the last-resort link's outage may not overwrite another registry's
                # answer (`@one-registrys-outage-may-not-speak-for-another`, RM361).
                errored = sorted(set(getattr(gnomad_link_client, "unanswered", {})) & set(missing))
                if errored:
                    logger.warning(
                        "gnomAD answered %d rsID(s) with an error rather than a record: %s; their rows "
                        "keep the earlier links' answer.",
                        len(errored),
                        ", ".join(errored),
                    )
            except GnomadError as exc:  # a last-resort link must not sink the whole enrichment
                logger.warning("gnomAD link failed (%s); continuing without it.", exc)
            finally:
                if owned:
                    gnomad_link_client.close()

    # ── an answer no subject can host was never an answer (RM382) ──────────────────────────────
    # Every rsID whose links were all rejected gets its first answer back, so the assembly loop below
    # sees exactly what it saw before the fall-through existed: the loci it rejects, its per-locus
    # warnings, and a finding naming every link's answer. A later link's placement replaces nothing a
    # subject could use, since an answer is withdrawn only when no subject can host any of its loci.
    for rsid, answers in rejected_answers.items():
        if rsid not in rsid_to_loci:
            rsid_to_loci[rsid] = answers[0][1]
            source_of_rsid[rsid] = answers[0][0]
            restored_rsids.add(rsid)

    # An offline rsID left over from an unreadable Ensembl core or ClinVar-only batch stays unchecked.
    snapshot_unreachable = (
        asks_on - rsid_to_loci.keys() if unavailable_source is not None and offline else set()
    )
    # The dbSNP witness and the merge check share one client, so each rsID's record is fetched once (RM398).
    # It wraps a caller's `clients.eutils` when there is one (RM404); the wrapper is closed below, never it.
    dbsnp = _dbsnp_client(eutils) if verify_rsids and not offline else None
    batch = _CurrencyBatch(None)
    live_ids: set[str] = set()
    # Currency is checked on a merge too. A covered row can hold dbSNP's live verdict
    # even when its coordinate came from Ensembl (no GRCh38 primary placement in the esummary).
    recorded_live = {
        row.rsid
        for v in check_subjects
        for row in existing.get(_subject_key(v), ())
        if row.rsid and row.rsid_status == "live"
    }
    recorded_withdrawn = {
        row.rsid
        for v in check_subjects
        for row in existing.get(_subject_key(v), ())
        if row.rsid and row.rsid_status == "withdrawn"
    }
    covered_ensembl = {
        r.rsid
        for v in check_subjects
        for r in covered.get(_subject_key(v), ())
        if r.rsid and r.authority == "ensembl" and r.chrom is not None and r.start is not None
    }
    currency_ids = (
        sorted(
            judges.keys() | recorded_live | recorded_withdrawn | (covered_ensembl & subjects_of_rsid.keys())
        )
        if genome_build == "GRCh38"
        else []
    )
    read_base = _grch38_base_reader(sequences.subsequence)
    try:
        lane_installed = (
            bool(currency_ids) and resolve_dbsnp_history_reference(dbsnp_history_cache) is not None
        )
    except LaneInspectionError:
        # Let the batch reader report the failed lookup with the currency ids it actually asked about.
        lane_installed = True
    ensembl_placed = {
        rs
        for rs in rsid_to_loci
        if resolution_authority(source_of_rsid.get(rs)) == "ensembl" and rs not in restored_rsids
    }
    prior = {
        v.rsid: next((r.rsid_current for r in existing.get(_subject_key(v), ()) if r.locus_index == 0), None)
        for v in need_pos
        if (offline or dbsnp is not None)
        and v.rsid
        and v.rsid in snapshot_absent
        and v.rsid not in rsid_to_loci
        and "cache" in reverse_maps_read
    }

    if dbsnp is None and currency_ids:
        if prior or lane_installed:
            batch.archive = lookup_history(
                reference,
                prior,
                rsid_index,
                read_base,
                rejected=rejected_target,
                dbsnp_history_cache=dbsnp_history_cache,
                currency_ids=currency_ids,
                placed=ensembl_placed | covered_ensembl,
                recorded_live=recorded_live,
            )
    # A live placement can already exist for an unsupported id. Confirm its esummary shape
    # before selecting the historical alleles, so both modes run the same placement writer.
    elif dbsnp is not None and currency_ids and (lane_installed or recorded_withdrawn):
        live_ids = set(currency_ids)
        if not verify_written_only:
            live_ids.update(member_rsids)
            live_ids.update(r.rsid for v in subjects for r in covered.get(_subject_key(v), ()) if r.rsid)
        batch = _check_rsids_with_history(
            sorted(live_ids),
            recorded_withdrawn=recorded_withdrawn,
            client=dbsnp,
            dbsnp_history_cache=dbsnp_history_cache,
        )
    replacements = batch._placements(
        currency_ids,
        read_base,
        placed=ensembl_placed,
        live_ids=judges.keys() | recorded_withdrawn,
        covered=covered_ensembl,
        recorded_live=recorded_live,
        prior=prior,
        reference=reference,
        rsid_index=rsid_index,
        rejected=rejected_target,
    )
    history = batch.archive
    early_currency = batch.statuses
    early_failure = batch.failure
    # With no confirming history record, neither a live esummary without a placement nor an
    # unserved id decides a recorded withdrawal. Keep it (`@rederive-never-shortens`).
    undecided = batch.unconfirmed
    # A confirmed withdrawal replaces a covered live dbSNP coordinate on a merge too.
    # Restamping that coordinate would combine the two answers. A covered Ensembl row
    # already carries the winning placement and only needs the dated currency verdict.
    if batch.history is not None and not rederive and history.withdrawn & recorded_live:
        covered = {
            key: rows
            for key, rows in covered.items()
            if not any(
                r.rsid in history.withdrawn and r.rsid_status == "live" and r.authority != "ensembl"
                for r in rows
            )
        }
    withdrawal_checked_at = now_utc_iso() if history.withdrawn else None
    archived_withdrawals = history.withdrawn.intersection(history.loci)
    for rs, replacement in replacements.items():
        rsid_to_loci.pop(rs, None)
        unreachable_rsids.discard(rs)
        unanchored_rsids.discard(rs)
        if replacement.source == "cache":
            # The historical record answered even when another link failed or offered unusable alleles.
            rejected_answers.pop(rs, None)
            restored_rsids.discard(rs)
            snapshot_unreachable.discard(rs)
        elif replacement.loci is None:
            unanchored_rsids.add(rs)
        elif rs in recorded_withdrawn:
            covered = {key: rows for key, rows in covered.items() if not any(r.rsid == rs for r in rows)}
        if replacement.loci:
            rsid_to_loci[rs] = replacement.loci
        if replacement.loci or replacement.source == "dbsnp":
            source_of_rsid[rs] = replacement.source
    unanswered_withdrawals = (
        recorded_withdrawn.intersection(currency_ids)
        - early_currency.keys()
        - history.withdrawn
        - history.current.keys()
    )
    # An archive can confirm a withdrawal without checking a recorded Ensembl coordinate.
    # Only an answered Ensembl miss can displace that coordinate with archived alleles.
    unverified_placements = {
        r.rsid
        for r in recorded_rows
        if offline
        and rederive
        and r.rsid in history.withdrawn
        and r.authority == "ensembl"
        and r.rsid not in ensembl_placed
        and r.rsid not in snapshot_absent
    }
    unanswered_withdrawals.update(unverified_placements)
    for rs in history.current:
        if rs not in history.loci:
            continue
        rsid_to_loci[rs] = history.loci[rs]
        source_of_rsid[rs] = "cache"

    # ── the placement's second witness (RM267) ─────────────────────────────────────────────────
    # Every link above keeps the first answer and none compares it with another. The ClinVar snapshot
    # (located above for the link and the `clin_sig` check) and ClinVar-GKM are asked where they place
    # every rsID this run placed fresh, and a locus two authorities place as two events is withheld; an
    # rsID left with no locus is routed like an unreachable one. Covered subjects are not re-asked
    # (merge-not-clobber); `--rederive` is how a recorded placement meets this.
    fresh_rsids = sorted(
        {v.rsid for v in subjects if v.rsid and _subject_key(v) not in covered} & set(rsid_to_loci)
    )
    gkm_unreadable = False
    try:
        clinvar_gkm_ref = (
            resolve_clinvar_gkm_reference(clinvar_gkm_cache) if genome_build == "GRCh38" else None
        )
    except LaneInspectionError as exc:
        clinvar_gkm_ref = None
        gkm_unreadable = True
        logger.warning("ClinVar-GKM snapshot could not be read: %s", exc)
    if genome_build != "GRCh38":
        placement = PlacementCheck(not_checked="unsupported")
    else:
        witnesses = load_witnesses(clinvar_ref, clinvar_gkm_ref, fresh_rsids)
        fresh_loci = {rsid: rsid_to_loci[rsid] for rsid in fresh_rsids}
        # The third witness, online only: dbSNP, asked about a snapshot indel no loaded witness holds
        # (S117's own `rs8176719`), through the `esummary db=snp` record the merge check fetches anyway.
        # Self-consistent with the snapshot, which is built from dbSNP, by RM292's rule — see `placement`.
        asked_about: dict[str, set[str]] = {}
        dbsnp_not_asked: list[str] = []
        dbsnp_not_asked_reason: str | None = None
        dbsnp_subjects = live_witness_subjects(fresh_loci, source_of_rsid, witnesses) if not offline else []
        if dbsnp_subjects and dbsnp is None:
            dbsnp_not_asked, dbsnp_not_asked_reason = list(dbsnp_subjects), _DBSNP_SWITCHED_OFF
        elif dbsnp_subjects and dbsnp is not None:
            logger.info(
                "Placement witness — reading dbSNP's placement of %d snapshot indel(s) no loaded witness "
                "holds, from the merge check's record (RM398).",
                len(dbsnp_subjects),
            )
            try:
                records = dbsnp.esummary("snp", [rsid.removeprefix("rs") for rsid in dbsnp_subjects])
            except EutilsError as exc:
                logger.warning("Placement witness — dbSNP could not be asked (%s).", exc)
                dbsnp_not_asked = list(dbsnp_subjects)
                dbsnp_not_asked_reason = f"dbSNP could not be reached: {exc}"
            else:
                dbsnp_answers, dbsnp_not_asked = _dbsnp_witness(
                    records,
                    dbsnp_subjects,
                    lambda chrom, pos: read_window(chrom, pos, pos) if read_window else None,
                )
                if dbsnp_answers:
                    witnesses[_DBSNP_WITNESS] = dbsnp_answers
                    asked_about[_DBSNP_WITNESS] = set(dbsnp_answers)
        placement = compare_placements(
            fresh_loci,
            {
                rsid: (
                    "dbsnp"
                    if rsid in archived_withdrawals or source_of_rsid.get(rsid) == "dbsnp"
                    else resolution_authority(source_of_rsid.get(rsid))
                )
                for rsid in fresh_rsids
            },
            witnesses,
            mint=mint,
            read_window=read_window,
            asked_about=asked_about,
        )
        placement.not_asked = dbsnp_not_asked
        placement.not_asked_reason = dbsnp_not_asked_reason
        if not fresh_rsids:
            placement.not_checked = "nothing_to_check"
        elif not witnesses:
            placement.not_checked = (
                "unreachable" if gkm_unreadable or clinvar_failure is not None else "no_reference"
            )
        elif placement.subjects == 0:
            # Witnesses were loaded and held no counterpart for anything placed: a comparison over zero
            # subjects is a skip with the one-witness count as its sentence, never a `ran` 0 of 0.
            placement.not_checked = "nothing_to_check"
    # RM674: the witness judges the source's whole answer, but cannot choose an
    # event missing an allele. Ask before removing disputed loci, using even the
    # siblings lost to deduplication or outside the re-derivation selection.
    stopped: set[str] = set()
    excluded = mirror_exclusions(
        {
            rsid: [locus_key(lo) for lo in rsid_to_loci[rsid]]
            for rsid in fresh_rsids
            if genome_build == "GRCh38" and len(rsid_to_loci[rsid]) > 1
        },
        claims=_mirror_claims(mirror_rows),
        stopped=stopped,
    )
    coordinate_sites = {
        (key_compared("chrom", row.chrom), key_int(row.start))
        for row in variants
        if excluded and row.chrom is not None and row.start is not None
    }
    disputed = set(placement.withheld)
    for rsid, omitted in excluded.items():
        if not any(placement.keeps(rsid, lo) for i, lo in enumerate(rsid_to_loci[rsid]) if i not in omitted):
            disputed.add(rsid)
    # A disputed subject whose overlay states a whole placement is not unresolved any more: the compile
    # applies the author's answer. Read-only (RM136); the finding is still counted in the record.
    answered = answered_placements(spec_dir)
    if placement.disagreements:
        # One line for the run, naming both placements per rsID: the finding is the pair, and which
        # half is wrong is not knowable here (`@enrichment-is-validation`).
        logger.warning(
            "Placement disagreement — %d rsID(s) are placed as different events by two authorities, so "
            "the disputed placement is not written (RM267): %s. Neither is rewritten; check the "
            "spelling against the reference and record the one you stand behind in overrides.csv as "
            "an `insert`.",
            len(placement.contested),
            "; ".join(str(d) for d in placement.disagreements),
        )
    for line in placement.sentences():
        logger.info("Placement witness — %s.", line)

    # ── an authored coordinate's spelling (RM270): judged, reported, never rewritten ─────────────
    # Every subject that authored a whole coordinate, every run, whether or not a recorded row covers it:
    # the check is about the module's own cells, not about the sidecar (the pair check's reasoning).
    # The cell is the row's identity, so a respelling is the finding and the row's `vrs_id` is what
    # joins it to a caller's spelling (`@enrichment-is-validation`). Judged once per subject, here, and
    # the same verdict is stamped on the row the assembly below writes for it.
    spelling = SpellingCheck()
    authored_spelling: dict[str, SpellingVerdict] = {}

    def authored_alts(v: Subject) -> str | None:
        # Only the authored branch can publish a site's claims. A snapshot that supplied
        # an rsID for the position did not supply these alleles.
        return v.alts or haplotype_alts.get(key_variant(v.variant_key))

    def authored_alignment(v: Subject, *, alts: str | None) -> bool | None:
        """Judge an authored coordinate once, when its row is in scope."""
        if v.chrom is None or v.start is None or not v.ref or not alts:
            return None
        if v.variant_key not in authored_spelling:
            verdict = spelling_verdict(v.chrom, v.start, v.ref, alts, read_window)
            authored_spelling[v.variant_key] = verdict
            spelling.judge(v.variant_key, v.chrom, v.start, v.ref, alts, verdict)
        return authored_spelling[v.variant_key].verdict

    if not verify_written_only:
        for v in subjects:
            recorded = covered.get(_subject_key(v), ())
            alts = authored_alts(v) if any(r.source == "authored" for r in recorded) else v.alts
            authored_alignment(v, alts=alts)

    # ── assemble the table (a row for every subject; expansion → N rows) ───────────────────────
    # **Was any rsID link consulted at all?** (RM98.) Every one of them is gated: the two caches on
    # having resolved to a snapshot, the live Ensembl and gnomAD links on `not offline`. When all four
    # gates are shut — `--offline` on a machine with no cache is the case that guarantees it — nothing
    # was asked, and a `not_found` row below would be a fabricated negative rather than a fact. This is
    # deliberately a *run*-level question, not a per-rsID one: the branch it guards is reached only for
    # a subject no link produced a locus for, and if no link ran there is no per-rsID answer to have.
    rsid_links_consulted = reference is not None or clinvar_ref is not None or not offline
    # The release each link answered from this run (RM373), by the lane's own label for a snapshot
    # (`CacheLane.release_label`: the manifest's `release_id` for Ensembl, `release.json`'s `dataset`
    # for ClinVar). Stamped on the rows this run writes and on nothing else.
    try:
        cache_release = ensembl_release_label(reference) if reference is not None else None
    except LaneInspectionError as exc:
        logger.warning("%s", exc)
        cache_release = None
    # ClinVar's through `clinvar_dataset_label`, the one function the currency check, the tautology skip
    # and `assertions` read too, so the writer and its readers cannot spell one release two ways.
    clinvar_release = clinvar.clinvar_dataset_label(clinvar_ref)
    releases = LinkReleases(
        # Checked against the link registry; gnomAD and the retired GraphQL leg are named, with their
        # reasons, in `LINKS_WITHOUT_A_RELEASE`.
        by_link=link_releases(
            {
                "cache": cache_release,
                "clinvar": clinvar_release,
                # The live link's empty answer is written `source="ensembl"`; REST is what gave it.
                "ensembl": rest_release,
                "ensembl-rest": rest_release,
            }
        ),
        staged=frozenset(staged_rsids),
    )
    clinvar_gkm_release = snapshot_release_label(clinvar_gkm_ref) if clinvar_gkm_ref is not None else None
    # Checked against `PLACEMENT_WITNESSES`, so a witness added there cannot go unlabelled here.
    witness_release = witness_releases(
        {
            CLINVAR_WITNESS: clinvar_release,
            CLINVAR_GKM_WITNESS: clinvar_gkm_release,
            # Nothing asks REST as a witness since RM398: a row this run wrote never names it.
            ENSEMBL_WITNESS: None,
            # The `esummary db=snp` record names no dbSNP build, so the release is withheld, never guessed.
            _DBSNP_WITNESS: None,
        }
    )
    # Rows put back as recorded, by identity: what this run did not answer (`table_releases`).
    carried_rows: set[int] = set()
    out: list[ResolutionRow] = []
    unresolved: list[str] = []
    # Keys whose recorded back-filled rsID a re-derivation drops on RM438's no-host arm (RM440), said once.
    dropped_rsids: list[str] = []
    # Collected across the loop and reported once. A per-row line here would be one line per variant —
    # ten for the SHOX panel — which buries every other finding a run produces.
    par_twins_dropped: list[tuple[str, str, int]] = []
    # Loci the reference showed cannot host the authored genotype (RM274), named once after the loop.
    reference_rejected: list[str] = []
    # The unresolved keys that are so because two authorities disagree (RM267), named in the refusal.
    placement_unresolved: list[str] = []
    # The unresolved keys every link answered at a locus the authored genotype cannot host (RM382),
    # named in the refusal, and their subjects, which `--rederive` counts as answered.
    hosting_unresolved: list[str] = []
    hosting_rejected_subjects: set[RowKey] = set()
    # Why each subject the loop wrote no fresh row for has none, declared by the branch that wrote nothing
    # (RM394): the carry-forward's report names the reason per group, so a subject a link answered is
    # never described as one nobody could ask. A `rederive_words.CARRY_REASONS` member.
    no_row_reason: dict[RowKey, str] = {}
    resupport_subjects = {
        key
        for key, rows in existing.items()
        if any(r.rsid in history.resupport_undecided and r.rsid_status == "live" for r in rows)
    }
    unanswered_rsids = unreachable_rsids | unanchored_rsids | history.unanswered | snapshot_unreachable
    for v in subjects:
        key = v.variant_key
        subject = _subject_key(v)
        # Every subject reaches this loop exactly once, whichever branch it takes, so counting here is
        # what makes the last progress report `(total, total)` rather than stopping wherever the links
        # happened to run out.
        tracker.settle((key,))
        if subject in covered:
            for row in covered[subject]:
                if (
                    row.rsid in history.withdrawn
                    and row.authority == "ensembl"
                    and row.rsid_status != "withdrawn"
                ):
                    row.rsid_status = "withdrawn"
                    row.dbsnp_history_release = history.release
                    row.fetched_at = withdrawal_checked_at
            out.extend(covered[subject])
            carried_rows.update(id(row) for row in covered[subject])
            if not any(r.chrom is not None for r in covered[subject]):
                unresolved.append(key)
            continue
        if subject in resupport_subjects:
            no_row_reason[subject] = "unreachable" if early_failure is not None else "resupport_undecided"
            continue
        if v.rsid in unanswered_withdrawals and any(
            r.rsid_status == "withdrawn" for r in existing.get(subject, ())
        ):
            if v.rsid in unverified_placements:
                # Nothing could re-ask the placement: an outage says so, and otherwise the carry-forward's
                # default, `not_re_answered`, is the honest reason (it claims none, and only the default writes it).
                if unavailable_source is not None:
                    no_row_reason[subject] = "unreachable"
            else:
                no_row_reason[subject] = (
                    "unreachable" if early_failure is not None else "withdrawal_undecided"
                )
            continue
        if (
            unavailable_source == "cache"
            and rederive
            and v.chrom is not None
            and v.rsid is not None
            and v.rsid not in rsid_to_loci
            and any(r.source == "cache" for r in existing.get(subject, ()))
        ):
            # A pair can have a recorded snapshot placement too. Its authored coordinate
            # alone cannot replace the alleles from a comparison that did not run.
            no_row_reason[subject] = "unreachable"
            continue
        if v.rsid in disputed and v.chrom is None:
            # Two authorities placed this rsID as two events (RM267). Like an unreachable rsID: no row,
            # and the key stays unresolved — never `not_found`, which would say the source lacks it. A
            # pair row falls through to the verbatim branch and keeps its own authored coordinate. An
            # author who answered it in `overrides.csv` has supplied the placement the compile uses.
            if key not in answered:
                unresolved.append(key)
                placement_unresolved.append(key)
            continue
        if v.rsid is not None and v.rsid not in disputed and (v.chrom is None or v.rsid in rsid_to_loci):
            # **A row that authored both halves takes this branch too, once the reference has
            # answered for its rsID (S104).** The pair check above already looked the rsID up — the
            # verify rsIDs ride in the cache batch — and then the verbatim branch at the bottom
            # copied the authored coordinate into the table and threw the answer away: no `ref`, no
            # `alts`, so nothing to mint a VRS id from, and every CPIC-drafted module compiled with
            # "VRS allele identity covers 0/N". Recording the reference's loci instead gives the
            # compiler two *independent* values to compare, which is what its `_verify` was written
            # for and could never see while the table was a photocopy of the module. The authored
            # coordinate is untouched: it is the row's identity (`authored_ident`), the compiler
            # keeps it, and a disagreement with the locus recorded here is the finding, not a repair.
            # An rsID the reference does not know still falls through to the verbatim branch — no
            # link was asked live for a pair, so there is no answer to record and no negative to
            # fabricate.
            #
            # Forward resolution is allele-aware, exactly as the reverse (position→rsid) back-fill
            # already is. An rsID is a position/multi-allelic tag, so one id routinely names several
            # records — `rs281864532` is `G>GT`, `GT>G` *and* `GTT>G` at one position in ClinVar — and
            # the module's own genotype says which of them it is about. Recording the others would
            # hand the compiler a locus it can only drop, which costs a reproducible `strict` compile
            # for facts the module cannot use. This selects; it does not repair: every authored value
            # is untouched, and each skipped record is reported.
            # A subject with no constraint (a pharm annotation that named no genotype) keeps every
            # locus: nothing is known about which allele it is about, and dropping loci for lack of
            # evidence would invent a selection the row never made.
            # A locus holding an allele two authorities place as different events is not written
            # (RM267); the rest of the rsID's loci are, and `disputed` above caught the all-withheld case.
            omitted = excluded.get(v.rsid, set())
            all_loci = [
                lo
                for i, lo in enumerate(rsid_to_loci.get(v.rsid, []))
                if i not in omitted and placement.keeps(v.rsid, lo)
            ]
            # Everything the links offered for the rsID this run, before any of the filters below narrow
            # it: what the rows written here record as `source_loci` when they place less (RM387).
            offered = [
                *rsid_to_loci.get(v.rsid, []),
                *(lo for _, answer in rejected_answers.get(v.rsid, ()) for lo in answer),
            ]
            loci = []
            unit = "allele" if v.origin == "haplotypes.csv" else "genotype"
            # RM381: the genotype read in its site's frame, so a padded `G/GTTT` and the per-ALT pieces the
            # readers hand on meet (`site_verdicts`, inside `_hostings`); a piece of the site it does not
            # name is not hosted.
            # A veto restores the whole key. A rejection by the first row
            # alone must not discard a sibling's placement or log it as lost.
            hosted = _hostings(v.constraint, all_loci, read_window)
            kept_by_sibling: set[int] = set()
            if v.rsid in stopped:
                for constraint in dict.fromkeys(row.constraint for row in mirror_subjects[v.rsid]):
                    if constraint != v.constraint:
                        kept_by_sibling.update(
                            i
                            for i, (answer, _) in enumerate(_hostings(constraint, all_loci, read_window))
                            if answer is not False
                        )
            for i, (lo, (verdict, settled)) in enumerate(zip(all_loci, hosted, strict=True)):
                if verdict is False and i in kept_by_sibling:
                    loci.append(lo)
                    continue
                if (
                    verdict is False
                    and settled is None
                    and v.constraint is not None
                    and hosting_verdict(v.constraint, lo.get("ref"), lo.get("alts")) is not False
                ):
                    logger.info(
                        "%s: %s:%s %s>%s is left out: read in its site's frame, the authored %s %s names "
                        "another ALT of the site (RM381).",
                        v.rsid,
                        lo.get("chrom"),
                        lo.get("start"),
                        lo.get("ref"),
                        lo.get("alts"),
                        unit,
                        v.constraint,
                    )
                    continue
                if settled is not None:
                    # RM274: the reference decided what the allele strings could not. Logged apart
                    # from both arms below, whose reasons are about the strings.
                    logger.info(
                        "%s: %s:%s %s>%s %s the authored %s %s: read against the GRCh38 reference, "
                        "the locus's event %s the authored one inside its repeat (RM274).",
                        v.rsid,
                        lo.get("chrom"),
                        lo.get("start"),
                        lo.get("ref"),
                        lo.get("alts"),
                        "hosts" if settled else "cannot host",
                        unit,
                        v.constraint,
                        "is" if settled else "is never",
                    )
                if settled is False:
                    reference_rejected.append(f"{v.rsid} {lo.get('chrom')}:{lo.get('start')}")
                if verdict is not False:
                    loci.append(lo)
                if verdict is None and v.constraint is not None:
                    # **Kept, and named for what it is.** The predicate reconciles the two common
                    # spellings of one indel by stripping the flank they share — a SHOX deletion drafted
                    # from ClinVar as `X:634689 CAG>C` now matches the `X:634690 AGAG>AG` Ensembl
                    # publishes, which is the same 2 bp AG deletion anchored one base earlier. What it
                    # cannot do is re-anchor inside a repeat, so a same-size different-content pair is
                    # reported as undecided rather than as a contradiction. RM274 settles it above with
                    # the reference when one is readable; this arm is what is left: offline, an
                    # unreadable read, or a genotype that is not one plain insertion/deletion.
                    #
                    # The *reason* comes from the shared `undecided_reason` rather than being spelled
                    # here, because `None` has four causes and this sentence used to assert one of them
                    # for all four — including for a call that observed nothing, which no reference can
                    # settle, while the closing advice said to check one.
                    logger.warning(
                        "%s: whether %s:%s %s>%s can host the authored %s %s could not be decided from "
                        "the allele strings — %s. The locus is KEPT.",
                        v.rsid,
                        lo.get("chrom"),
                        lo.get("start"),
                        lo.get("ref"),
                        lo.get("alts"),
                        unit,
                        v.constraint,
                        undecided_reason(v.constraint, lo.get("ref"), lo.get("alts")),
                    )
                elif verdict is False and settled is None and v.constraint is not None:
                    # **The verdict is right and the old sentence was not.** `hosting_verdict` returns
                    # a confident `False` from two different arms — step 6 (the locus is a substitution
                    # or MNV, so there is no flank and no spelling freedom) and step 8 (an event length
                    # the locus does not offer) — and this message asserted step 8's reason for both.
                    # On the case that actually arrives, a strand-flipped SNV, "the event sizes differ"
                    # is a false claim about two 1 bp substitutions, and it sends the author to look for
                    # a second variant sharing the rsID rather than at the strand they authored on.
                    # `@warning-text-is-api`: the phrase is pinned in the symptom guide, so it moves
                    # there in the same change.
                    logger.warning(
                        "%s: %s:%s %s>%s cannot host the authored %s %s, and is left out of "
                        "resolution.csv. %s",
                        v.rsid,
                        lo.get("chrom"),
                        lo.get("start"),
                        lo.get("ref"),
                        lo.get("alts"),
                        unit,
                        v.constraint,
                        contradiction_reason(v.constraint, lo.get("ref"), lo.get("alts")),
                    )
            if all_loci and not loci:
                # **The source answered and every locus was rejected** — the fourth state (S85). Only
                # recorded where `all_loci` is non-empty: with nothing returned there was no answer to
                # reject, and that row is a genuine `not_found` the branches below handle. Built here,
                # beside the per-locus warnings above, so the finding and the log cannot disagree about
                # which loci were compared. An rsID no link placed names every link's rejected answer
                # (RM382); one only this subject rejected names the answer it was given.
                answers = (
                    rejected_answers[v.rsid]
                    if v.rsid in restored_rsids
                    else [*rejected_answers.get(v.rsid, []), (source_of_rsid.get(v.rsid, "cache"), all_loci)]
                )
                allele_mismatches.append(_allele_mismatch(v.rsid, v.constraint, answers))
            elif loci and v.chrom is None and v.rsid in rejected_answers and v.rsid not in restored_rsids:
                # A later link placed what every earlier answer could not host (RM382): the row is that
                # link's, and the earlier answers are recorded as superseded, never as an absence.
                superseded_answers.append(
                    _allele_mismatch(
                        v.rsid, v.constraint, rejected_answers[v.rsid], source_of_rsid.get(v.rsid, "cache")
                    )
                )
            if loci and not keep_par_twin:
                # One place on two contigs: keep the X spelling every annotation source uses. Runs
                # after the allele-aware filter above so it only ever sees loci this row can host.
                loci, twins = select_par_representative(loci, build=genome_build)
                par_twins_dropped.extend(
                    (v.rsid, str(t.get("chrom")), int(t.get("start") or 0)) for t in twins
                )
            if omitted and coordinate_sites and len(loci) > 1:
                # An expansion re-keys onto coordinates. Preserve the evidence
                # that a claimed site was mirrored, or RM449 cannot recognise
                # the collision at compile time. These rows are recorded facts,
                # excluded again from fill candidates before the join.
                claimed_sites = coordinate_sites.intersection(locus_key(lo)[:2] for lo in loci)
                loci.extend(
                    lo
                    for i, lo in enumerate(rsid_to_loci[v.rsid])
                    if i in omitted and locus_key(lo)[:2] in claimed_sites and placement.keeps(v.rsid, lo)
                )
            if loci:
                if v.chrom is not None and verify_written_only:
                    # This pair gets its reference placement, but its authored spelling is checked too.
                    authored_alignment(v, alts=v.alts)
                src = source_of_rsid.get(v.rsid, "cache")
                # **A coordinate this run fills is written left-aligned (RM270)** — the spelling a
                # caller's `bcftools norm -m -any` writes, so an exact join meets it. Only for an
                # rsID-only subject: a pair's coordinate is its author's, and the compiler compares the
                # recorded locus with it by spelling (`_verify`), so respelling that locus would turn
                # agreement into a disagreement; it is judged instead. After the hosting filter and the
                # PAR choice, which read the link's spelling as before; RM267's verdict is keyed on it
                # too, so each piece keeps its source locus beside it.
                written: list[tuple[ResolvedLocus, ResolvedLocus, bool | None]] = []
                for locus in loci:
                    if v.chrom is None:
                        pieces = _filled_pieces(v.constraint, locus, read_window)
                        if [locus_key(p) for p, _ in pieces] != [locus_key(locus)]:
                            # The report quotes the link and the written pieces in their own spelling.
                            before = _spelled(
                                locus["chrom"], locus["start"], locus.get("ref"), locus.get("alts")
                            )
                            after = " + ".join(
                                _spelled(p["chrom"], p["start"], p.get("ref"), p.get("alts"))
                                for p, _ in pieces
                            )
                            spelling.respelled.append(f"{v.rsid} {before} → {after}")
                    else:
                        pieces = [({**locus}, _spelling_of(locus, read_window).verdict)]
                    written.extend(
                        (piece, locus, aligned)
                        for piece, aligned in pieces
                        if locus_key(piece) not in {locus_key(w) for w, _, _ in written}
                    )
                wider = _wider_answer(
                    offered, [lo for piece, source, _ in written for lo in (piece, source)], genome_build
                )
                is_withdrawn = v.rsid in history.withdrawn
                from_unsupported = v.rsid in archived_withdrawals
                for i, (locus, source_locus, aligned) in enumerate(written):
                    witness, placement_result = placement.row_columns(v.rsid, source_locus)
                    # RM375: whether the coordinate the module authored (whole, or CPIC's half) spells
                    # this locus's event, judged against the reference, and the coordinate judged, so
                    # the compile reads a respelling as agreement instead of a contradiction.
                    # RM783: judge before taking the union. One agreeing ALT could otherwise
                    # vouch for a different row's entire list. With no lists, judge the bare
                    # coordinate as before. Never pool alleles across different anchors.
                    claims = alt_claims.get(key_variant(key))
                    # RM808: a scoring term can supply a verdict without answering the
                    # first variant's question. Keep the variant's coordinate eligible too.
                    bare_key = (
                        authored_coordinate_key(v.chrom, v.start, v.ref)
                        if claims and v.origin == "variants.csv" and v.start is not None and not v.alts
                        else None
                    )
                    judged = None
                    anchor = None
                    agreed: set[str] = set()
                    for claim in claims.values() if claims else (v,):
                        place = (claim.chrom, claim.start, claim.ref)
                        answer = authored_event(
                            (*place, claim.alts), locus, mint=mint, read_window=read_window
                        )
                        if answer is None:
                            continue
                        if judged is None:
                            judged = answer
                        if answer[0] != "same_event" or not claim.alts:
                            # A bare record would also vouch for every stated variant ALT
                            # at this key, even one judged different or undecided.
                            if (
                                bare_key is not None
                                and claim.origin == v.origin
                                and authored_coordinate_key(*place) == bare_key
                            ):
                                bare_key = None
                            continue
                        if anchor is None:
                            anchor = place
                        if authored_coordinate_key(*place) != authored_coordinate_key(*anchor):
                            continue
                        # A symbol alone can agree on its anchor even when the whole list
                        # disagrees. Only split an agreeing list, then bind its witnesses.
                        # A one-member list already has its individual answer.
                        if "," not in claim.alts:
                            agreed.add(key_allele("alts", claim.alts))
                            continue
                        for member in claim.alts.split(","):
                            allele = key_allele("alts", member)
                            if not allele or allele in agreed:
                                continue
                            single = authored_event(
                                (*place, allele), locus, mint=mint, read_window=read_window
                            )
                            if single is not None and single[0] == "same_event":
                                agreed.add(allele)
                    if anchor is not None and agreed:
                        judged = (
                            "same_event",
                            authored_coordinate_key(*anchor, alts=",".join(sorted(agreed))),
                        )
                    if judged is None:
                        judged = authored_event(
                            (v.chrom, v.start, v.ref, v.alts), locus, mint=mint, read_window=read_window
                        )
                    elif bare_key is not None and (
                        anchor is None or authored_coordinate_key(*anchor) != bare_key
                    ):
                        bare = authored_event(
                            (v.chrom, v.start, v.ref, None), locus, mint=mint, read_window=read_window
                        )
                        if bare is not None and bare[0] == "same_event":
                            judged = bare
                    out.append(
                        ResolutionRow(
                            variant_key=key,
                            rsid=v.rsid,
                            genome_build=genome_build,
                            locus_index=i,
                            source=src,
                            authority="dbsnp" if from_unsupported or src == "dbsnp" else None,
                            dbsnp_history_release=history.release
                            if is_withdrawn or v.rsid in history.current
                            else None,
                            fetched_at=withdrawal_checked_at
                            if is_withdrawn and not from_unsupported
                            else None,
                            source_release=history.release if from_unsupported else releases.of(src, v.rsid),
                            status="ambiguous" if v.rsid in history.alternates else "resolved",
                            rsid_current=history.current.get(v.rsid),
                            rsid_status="withdrawn"
                            if is_withdrawn
                            else "merged"
                            if v.rsid in history.current
                            else None,
                            rsid_alternates=history.alternates.get(v.rsid),
                            placement_witness=witness,
                            placement_verdict=placement_result,
                            left_aligned=aligned,
                            authored_event=judged[0] if judged else None,
                            judged_coordinate=judged[1] if judged else None,
                            source_loci=wider,
                            **locus,
                        )
                    )
            elif v.chrom is not None:
                # The reference knows the rsID but at no locus that can host the authored allele
                # (S104, the pair case of S85). The row still has an authored coordinate, so it is
                # neither `not_found` nor unresolved: it is recorded as authored, exactly as it was
                # before the reference was consulted, and the allele mismatch above is the finding.
                out.append(
                    ResolutionRow(
                        variant_key=key,
                        rsid=v.rsid,
                        chrom=v.chrom,
                        start=v.start,
                        ref=v.ref,
                        alts=v.alts,
                        genome_build=genome_build,
                        source="authored",
                        status="resolved",
                        left_aligned=authored_alignment(v, alts=v.alts),
                        source_loci=_wider_answer(
                            offered, [{"chrom": v.chrom, "start": v.start}], genome_build
                        ),
                    )
                )
            elif all_loci:
                # **Answered, and every answer rejected (RM382).** The S85 row was written here as
                # `not_found` — *this source has no record of the rsID* — about an rsID every link that
                # answered has; the finding above said so and the row contradicted it. So no row, like a
                # disputed placement one branch up (RM267) and for the same reason: the sources do have
                # it. The key stays unresolved, so `strict` still refuses, now with the rejection named;
                # `--rederive` counts it answered, so a recorded placement is not carried past it.
                unresolved.append(key)
                hosting_rejected_subjects.add(_subject_key(v))
                no_row_reason[_subject_key(v)] = "rejected"
                if v.rsid not in unreachable_rsids | unanchored_rsids:
                    # A link that could not answer leaves the chain incomplete, so the refusal asks for
                    # the link rather than the genotype (`@unreachable-not-absent`).
                    hosting_unresolved.append(key)
            elif genome_build == "GRCh38" and v.rsid in unanswered_rsids:
                # Neither an unreadable snapshot nor a failed live lookup establishes
                # an absence. Keep the key unresolved and carry its prior rows on re-derivation.
                unresolved.append(key)
                no_row_reason[_subject_key(v)] = "unreachable"
            elif genome_build == "GRCh38" and not rsid_links_consulted and v.rsid not in history.consulted:
                # **No link ran, so there is no answer to record** (RM98). This branch used to write
                # `status="not_found", source="cache"` unconditionally, which under `--offline` on a
                # machine with no Ensembl and no ClinVar cache named a cache that was never opened and
                # asserted that it does not have this rsID — a negative nobody established, about a
                # question never put. It sat between the two branches on either side of it, both of
                # which spell out in their own comments why that is forbidden.
                #
                # `--offline` is where it matters most, because that is the mode a consumer runs when
                # they *cannot* reach the source: the fabricated negative is guaranteed there rather
                # than incidental. `@unreachable-not-absent`.
                #
                # Named **separately** from `unreachable_rsids` rather than folded into it: that list
                # means "the live request was made and failed", and its warning says so in those
                # words. "Nothing was asked" and "the asking failed" are two different states of the
                # world, and collapsing them would replace one small untruth with another.
                unconsulted_rsids.add(v.rsid)
                unresolved.append(key)
                no_row_reason[_subject_key(v)] = "not_asked"
            elif genome_build == "GRCh38":
                src = (
                    "cache"
                    if offline or v.rsid in history.withdrawn
                    else source_of_rsid.get(v.rsid, "ensembl")
                )
                out.append(
                    ResolutionRow(
                        variant_key=key,
                        rsid=v.rsid,
                        genome_build=genome_build,
                        source=src,
                        source_release=releases.of(src, v.rsid),
                        authority="dbsnp" if src == "dbsnp" else None,
                        rsid_status="withdrawn" if v.rsid in history.withdrawn else None,
                        # RM506: a merge into a withdrawn target with no recorded placement names the target,
                        # as the online row does, so the two modes write one row.
                        rsid_current=history.current.get(v.rsid),
                        dbsnp_history_release=history.release if v.rsid in history.consulted else None,
                        status="not_found",
                    )
                )
                unresolved.append(key)
            else:
                # No link ran at all (every one is gated on GRCh38), so there is no answer to record.
                # `not_found` would say "the source was asked and does not have this rsID" — a negative
                # nobody established, about a question never put. `VALID_RESOLUTION_STATUS` has no
                # `unchecked` member to write instead, and inventing one to describe a row that carries
                # no fact is worse than writing no row: the position is simply still unset, which the
                # unresolved list already says and the compiler already warns about.
                unresolved.append(key)
                no_row_reason[_subject_key(v)] = "off_build"
        elif v.rsid is None and v.chrom is not None:
            # Allele-aware back-fill (Tier 0/1/3): 0 candidates → leave rsid null (coordinate is the
            # identity, don't guess); 1 → attach it; ≥2 (genuine dbSNP merge at the exact allele) →
            # deterministic pick + status="ambiguous" + the full candidate list, never a silent guess.
            # The candidates are narrowed by the row's alleles first (RM438): a row whose genotype one
            # rsID at the position can host is `resolved` on it, not `ambiguous` between it and an
            # insertion it cannot be.
            cands, cand_link = _back_fill_candidates(v)
            if (
                rederive
                and not cands
                and any(
                    r.rsid is not None and r.source not in reverse_maps_read
                    for r in existing.get(_subject_key(v), ())
                )
            ):
                # **Nobody asked, so nothing replaces the recorded row (RM393).** The recorded rsID came
                # from a map this run did not read, so an empty `cands` is not an answer about it, and
                # writing `rsid=None, source=authored` here erased a back-filled rsID that the recompiled
                # artifact then shipped as null. No row, like every other could-not-ask branch: the
                # carry-forward below puts the recorded rows back unchanged (`@rederive-never-shortens`).
                # A map that was read and has no rsID at the allele is an answer, and replaces. A first
                # enrich keeps the authored row: with nothing recorded, the coordinate is the identity.
                no_row_reason[_subject_key(v)] = "no_reverse_map" if genome_build == "GRCh38" else "off_build"
                continue
            if not cands:
                chosen_rsid, status, alternates, src = None, "resolved", None, cand_link
                # **The table shortens here, rightly, and the reader is told (RM440).** RM438's no-host arm:
                # the position has rsIDs, but none hosts an allele the row states, so a re-derivation drops
                # the back-filled rsID a recorded row carried. `@rederive-never-shortens` guards the silent
                # case; this one is an answer, so it replaces, and the run names it once (below).
                pt = (v.chrom, v.start, v.ref, _authored_alt(v))
                if (
                    rederive
                    and any(by_position.get(pt) for by_position in rev_loci.values())
                    and any(r.rsid is not None for r in existing.get(_subject_key(v), ()))
                ):
                    dropped_rsids.append(key)
            elif len(cands) == 1:
                chosen_rsid, status, alternates, src = cands[0], "resolved", None, cand_link
            else:
                # A coordinate back-fill writes one row (member 0). Read its label from the
                # pre-commit table, after narrowing the fresh candidates to those that host the row.
                existing_rsid = next((r.rsid for r in existing.get(subject, ()) if r.locus_index == 0), None)
                chosen_rsid = existing_rsid if existing_rsid in cands else _lowest_rsid(cands)
                status, alternates, src = "ambiguous", ",".join(cands), cand_link
            alts = authored_alts(v) if src == "authored" else v.alts
            out.append(
                ResolutionRow(
                    variant_key=key,
                    rsid=chosen_rsid,
                    chrom=v.chrom,
                    start=v.start,
                    ref=v.ref,
                    alts=alts,
                    genome_build=genome_build,
                    source=src,
                    source_release=releases.of(src),
                    status=status,
                    rsid_alternates=alternates,
                    left_aligned=authored_alignment(v, alts=alts),
                )
            )
        else:
            # Already complete with no reference answer to record, or a position with no rsID to ask
            # about — the authored record is the whole fact. A pair whose rsID the reference knows
            # never reaches here since S104; one it does not know, or one enriched with no Ensembl
            # snapshot, still does, and stays `authored` rather than gaining a fabricated negative.
            out.append(
                ResolutionRow(
                    variant_key=key,
                    rsid=v.rsid,
                    chrom=v.chrom,
                    start=v.start,
                    ref=v.ref,
                    alts=v.alts,
                    genome_build=genome_build,
                    source="authored",
                    status="resolved",
                    left_aligned=authored_alignment(v, alts=v.alts),
                )
            )

    if dropped_rsids:
        # Aggregated by reason, once per run, the phrase pinned by its test (`@warning-text-is-api`).
        logger.warning(
            "%d row(s) lost its back-filled rsID on this re-derivation: no rsID at its position hosts an "
            "allele the row states (RM438), so the row is written without one. First: %s.",
            len(dropped_rsids),
            ", ".join(str(k) for k in dropped_rsids[:5]),
        )

    if rederive:
        # **Re-deriving must never be a way to shorten the table.** A recorded subject the sources
        # could not be asked about this run produces no fresh row at all — the three branches above
        # that deliberately write nothing for an unanswerable subject — and committing that table
        # would overwrite a full one with a shorter one, which is the incident this whole transaction
        # exists for wearing a new flag. Such a subject keeps exactly the rows it had; only an
        # *answered* one (including answered-and-absent, which does write a `not_found` row) replaces.
        fresh_keys = {merge_key(row) for row in out}
        # A disputed subject WAS asked, and the answer is "two authorities disagree" (RM267): carrying
        # its recorded placement forward would keep exactly the row the comparison withheld.
        fresh_keys |= {
            _subject_key(v)
            for v in subjects
            if v.rsid in disputed
            and v.rsid not in unanswered_withdrawals
            and _subject_key(v) not in resupport_subjects
        }
        # So is a subject every link answered and no answer could host (RM382) — when what it recorded
        # places nothing (a pre-0.8 `not_found` row, the false absence itself). A recorded placement is
        # kept: it came from a link this run may not have reached, and rejecting another link's answer
        # refutes nothing about it (`@rederive-never-shortens`).
        fresh_keys |= {
            k for k in hosting_rejected_subjects if not any(r.chrom is not None for r in existing.get(k, []))
        }
        # Only subjects the spec still names. A recorded row for a variant the author has since
        # deleted is dropped by an ordinary run — the assembly loop iterates `subjects` and nothing
        # else — so carrying it forward here would make `--rederive` resurrect rows a plain re-run
        # prunes, which is a second behaviour nobody asked this flag for. A `source=manual` one is kept
        # by both runs alike, at the write (`_leftovers`, RM569), and is not this block's to report.
        in_scope = {_subject_key(v) for v in subjects}
        carried: dict[str, str] = {}
        still_resolved: set[str] = set()
        for subject_key, recorded in existing.items():
            if subject_key in fresh_keys or subject_key not in in_scope:
                continue
            out.extend(recorded)
            carried_rows.update(id(row) for row in recorded)
            # A subject no branch declared a reason for is said without claiming one (RM394).
            carried[recorded[0].variant_key] = no_row_reason.get(subject_key, "not_re_answered")
            if any(r.chrom is not None for r in recorded):
                still_resolved.add(recorded[0].variant_key)
        unresolved = [k for k in unresolved if k not in still_resolved]
        if carried:
            # One line, grouped by reason (RM394): a subject a link answered and one nobody asked are
            # different facts with different remedies, and the old sentence said "no source could be
            # asked" about both.
            logger.warning(
                "Re-derivation kept the recorded rows for %d subject(s), unchanged rather than re-derived, "
                "so the report below says nothing about them (a re-derivation that dropped them would "
                "replace a longer table with a shorter one): %s.",
                len(carried),
                "; ".join(
                    carry_sentence(reason, len(keys), examples(sorted(keys)))
                    for reason, keys in by_case(carried).items()
                ),
            )

    # One line for the whole run, grouped by reason and counted. These are not findings about the
    # module — they are the resolver's second spelling of a place the module already names — so a line
    # per variant would be pure volume.
    if reference_rejected:
        # One line for the run. These were undecided from the strings until RM274 and were kept; the
        # reference shows the locus's event is a different indel of the same size, so the authored
        # genotype would have been joined to another variant's coordinate.
        logger.warning(
            "%d locus/loci were left out of resolution.csv because, read against the GRCh38 "
            "reference, their indel is a different event of the same size from the authored "
            "genotype's (RM274): %s",
            len(reference_rejected),
            ", ".join(reference_rejected),
        )

    if par_twins_dropped:
        logger.info(
            "Pseudoautosomal: kept the X spelling of %d locus/loci and left the Y twin out of "
            "resolution.csv (%s). PAR1 and PAR2 are shared between X and Y, so dbSNP maps one rsID to "
            "both, but ClinVar records no PAR variant on Y, gnomAD excludes the Y PAR from its callset, "
            "and standard GRCh38 analysis sets hard-mask it — so the Y row could match nothing. Pass "
            "--keep-par-twin to record both.",
            len(par_twins_dropped),
            ", ".join(f"{rsid} {chrom}:{start}" for rsid, chrom, start in par_twins_dropped),
        )

    if spelling.respelled:
        logger.info(
            "Left-aligned %d filled locus/loci (RM270): the coordinate a link gave is written in the "
            "spelling a caller's normalized VCF uses, so an exact join meets it (%s).",
            len(spelling.respelled),
            examples(spelling.respelled),
        )
    if spelling.findings:
        logger.warning(
            "Authored spelling — %d of %d authored coordinate(s) checked are not in their left-aligned "
            "spelling, so a caller's normalized VCF misses them on an exact (chrom, pos, ref, alt) join; "
            "they are left as authored, and their vrs_id joins either spelling (RM270): %s",
            len(spelling.findings),
            spelling.checked,
            examples(spelling.findings),
        )
    if spelling.unknown:
        logger.info(
            "Authored spelling — %d authored coordinate(s) could not be judged (an indel with no "
            "reference read this run, or a non-nucleotide allele).",
            spelling.unknown,
        )

    # Content-addressed allele identity, stamped after the chain has settled the coordinates (there is
    # nothing to mint from before that). Existing ids are never overwritten. `sequences` is the run's
    # one proxy, built above the table so the hosting filter shares its cache.
    fresh_rows = (
        [row for row in out if id(row) not in carried_rows] if (rederive or verify_written_only) else out
    )
    preserve_carried = (
        rederive_subjects is not None
        or (unavailable_source is not None and rederive)
        or bool(unanswered_withdrawals)
    )
    preserved_rows = (
        carried_rows if preserve_carried else {id(r) for key in resupport_subjects for r in existing[key]}
    )
    writable_rows = [row for row in out if id(row) not in preserved_rows] if preserved_rows else out
    check_rows = fresh_rows if verify_written_only else out
    checked_keys = {r.variant_key for r in check_rows} if verify_written_only else None
    row_scope = [checked_keys is None or v.variant_key in checked_keys for v in variants]
    check_variants = [v for v, included in zip(variants, row_scope, strict=True) if included]
    spellable_deletions, spellable_deletions_not_checked = _warn_spellable_deletions(
        (row for row in authored_rows if checked_keys is None or row.variant_key in checked_keys),
        read_window=read_window,
    )
    mint_result: MintResult | None = None
    if mint_vrs:
        mint_result = mint_resolution_rows(writable_rows, minter=minter)
        logger.info(
            "VRS: minted %d id(s) (%d stdlib, %d normalized), %d unmintable, %d already present",
            mint_result.minted,
            mint_result.minted_stdlib,
            mint_result.minted_normalized,
            mint_result.skipped_unmintable,
            mint_result.already_present,
        )
        # The success count alone reads as a clean bill on a table that is half anonymous. Coverage is
        # a WARNING because an identity scheme with an unstated shortfall is the thing a consumer keys
        # on and gets wrong — and it stays a warning (never a refusal) because the usual causes, an
        # indel offline or a build with no refget table, are fixable by no authored edit.
        for line in mint_result.coverage_warnings():
            logger.warning("VRS coverage — %s", line)
        for line in mint_result.version_warnings():
            logger.warning("VRS version — %s", line)

    # Validation pass: does the authored data agree with the genome? (Reported, never repaired.)
    if not verify_ref:
        ref_check = RefCheck([], 0, "not_requested", source=sequences.source)
    elif verify_written_only and not check_rows:
        ref_check = RefCheck([], 0, "nothing_to_check", source=sequences.source)
    else:
        ref_check = verify_reference_alleles(check_rows, sequences=sequences, offline=offline)
    ref_mismatches = ref_check.mismatches
    for line in summarize_ref_mismatches(ref_mismatches):
        logger.warning("Reference-allele mismatch — %s", line)

    # Why does the ref disagree? A shifted `start` is one answer and `_read_with_neighbours` already
    # gives it; the other, which no offline check can reach, is that the whole coordinate is on the
    # old assembly. Asked of the mismatched rows **only** — that set is the cost control, and a module
    # whose refs agree makes no request here at all (RM48).
    #
    # The client is a parameter for the reason `resolver`/`gnomad_client` are: a network dependency
    # constructed inside this function cannot be replaced, so a *unit* test of some neighbouring
    # behaviour egresses whether or not it means to, and the suite's opt-in-network rule quietly
    # becomes advisory. Passing `None` still lets the pass build and close its own.
    build = diagnose_wrong_build(ref_mismatches, offline=offline, client=grch37_client)
    if build.not_checked == "skipped_offline":
        logger.info(
            "Wrong-build diagnosis skipped: --offline. The GRCh37 service is the only thing that can "
            "tell an old-assembly coordinate from a wrong ref, and there is no local GRCh37 data."
        )
    if build.sampled:
        logger.warning(
            "Old-assembly diagnosis looked at %d of %d mismatched row(s): a systematic wrong build "
            "gives the same answer on every row, so the pass is bounded rather than paying two paced "
            "requests each. Fix what it names and re-run to see the rest.",
            build.examined,
            build.total,
        )
    for line in summarize_build_diagnoses(build.diagnoses):
        logger.warning("Old-assembly coordinate — %s", line)

    # Second validation pass: does the module's clinical call agree with ClinVar's? Offline-capable
    # (the snapshot is local), and — unlike every other check here — it stays a warning in `strict`
    # too. See `clinical.verify_clin_sig`: escalating would make the format arbitrate a clinical
    # disagreement, and a curator is allowed to disagree with a one-star submission.
    # It is also **skipped when it cannot fail**: a module that declares it was drafted from this very
    # snapshot would be compared against its own source, and reporting "0 conflicts" for a structurally
    # guaranteed result looks like evidence without being any (S4). The skip states its reason rather
    # than quietly returning the same empty list a real pass returns.
    # The skip is a MODE LADDER since RM4, because the module-level skip has a hole in it: a cell
    # edited by hand after the draft is no longer a copy of anything, and no module-level fact can see
    # that. `best_effort` keeps the cheap skip and names the hole; `strict` pays the look-up and
    # reports the split — copied / authored by hand / conflicting — which is what "never a meaningless
    # zero" costs. Deciding per row in both modes was the obvious repair and it re-spends the whole
    # 90% saving, since deciding whether a value is still a copy *is* the look-up.
    clin_sig_conflicts: list[ClinSigConflict] = []
    clin_sig_not_checked: str | None = None
    clin_sig_comparison: ClinSigComparison | None = None
    # The comparisons the cross-check withheld (`not_asked`) or asked and found no record for
    # (`none_held`), each with its reason (RM518 part 1; split apart in 0.12 review round 1, C1).
    clin_sig_misses: list[tuple[str, str]] = []
    # Read once for the whole clinical pass, because both the two-way skip and every leg of the
    # concordance record ask the same licence table the same question.
    recorded_sources = read_sources_file(spec_dir)
    # What the comparison was evaluated OVER, for the attestation (RM45). `None` until the look-up
    # runs, and never a zero standing in for it: `ClinSigComparison.compared` is the count the check itself
    # arrived at, and re-deriving one here from `variants` would be the recomputation RM40/RM41 rules
    # out — the two could disagree, and then the manifest's own halves would.
    clin_sig_compared: int | None = None
    # Which closed `VALID_VERIFICATION_SKIPS` key the prose reason above maps onto. Recorded beside the
    # sentence rather than parsed back out of it, which is the whole point of RM45's vocabularies.
    clin_sig_skip: str | None = None
    #: RM560: the check ran over rows drafted from this ClinVar release and edited since.
    clin_sig_copies: str | None = None
    partition: _ClinSigPartition | None = None
    no_variant_checks = verify_written_only and not check_variants
    if not verify_clinsig:
        clin_sig_not_checked = "not_requested"
        clin_sig_skip = "not_requested"
    elif no_variant_checks:
        clin_sig_not_checked = clin_sig_skip = "nothing_to_check"
    elif clinvar_ref is None:
        clin_sig_not_checked = "no_snapshot" if clinvar_failure is None else "unusable_snapshot"
        clin_sig_skip = "no_reference"
    else:
        # **No mode branch any more (RM73).** The skip used to be `best_effort`-only, because deciding
        # per row whether a value was still a copy needed exactly the look-up the skip existed to
        # avoid, so `strict` paid for it. `tautology_reason` now recomputes the drafter's digest over
        # the `clin_sig` column and answers that offline, so the skip is sound in both modes and the
        # ladder — along with the per-row audit under it — is gone.
        label = clinvar.clinvar_dataset_label(clinvar_ref)
        draft = draft_check(
            spec_dir,
            CLINVAR_AUTHORITY,
            recorded_sources,
            label,
            error=EnrichmentError,
            row_scope=row_scope,
        )
        if draft.tautology:
            drafted_from_it = _clinvar_tautology_note(label)
            clin_sig_not_checked = drafted_from_it
            clin_sig_skip = "tautology"
            logger.info("ClinVar clin_sig cross-check not run: %s.", drafted_from_it)
        else:
            # A right-shifted indel is asked at its leftmost spelling, read with this run's
            # sequence source, since ClinVar files it there (RM518); its cells stay as authored.
            if draft.known:
                # Bind file positions to loaded objects before narrowing to this run's rows.
                # Several loci can expand one such row, each a comparison but still one copy.
                partition = _ClinSigPartition(
                    copy_ids={
                        id(v)
                        for v, copied, included in zip(variants, draft.copies, row_scope, strict=True)
                        if included and copied is True and v.clin_sig
                    }
                )
            comparison, clin_sig_misses = _compare_clin_sig(
                check_variants,
                check_rows,
                reference=clinvar_ref,
                spelling=_leftmost_spelling(read_window),
                partition=partition,
            )
            if comparison is None:
                clin_sig_not_checked = "unusable_snapshot"
                clin_sig_skip = "no_reference"
            else:
                clin_sig_conflicts = comparison.conflicts
                if partition is None:
                    clin_sig_compared = comparison.compared
                    clin_sig_copies = draft.legacy_note
                else:
                    clin_sig_compared = partition.compared
                    clin_sig_misses = partition.misses
                clin_sig_comparison = comparison
    for conflict in clin_sig_conflicts:
        logger.warning("ClinVar clin_sig %s — %s", "conflict" if conflict.opposed else "difference", conflict)

    # RM170 — the CIViC refutation leg. Folded in here rather than given its own command for the
    # reason the `clin_sig` leg is: a hand-authored module that never ran `civic_draft` has to meet
    # this somewhere, and `enrich` is the one pass everybody runs. It reads an operator-built snapshot
    # and fetches nothing, so `--offline` does not gate it; a missing snapshot is `no_reference`, which
    # is not a pass (`@unreachable-not-absent`).
    refutation_findings: list[RefutationFinding] = []
    refutation_not_checked: str | None = None
    refutation_skip: str | None = None
    refutation_subjects: int | None = None
    refutation_basis: str | None = None
    civic_failure: str | None = None
    try:
        civic_ref = resolve_civic_reference(civic_cache)
    except LaneInspectionError as exc:
        civic_ref = None
        civic_failure = str(exc)
        refutation_not_checked = "unusable_snapshot"
        logger.warning("CIViC snapshot could not be read: %s", exc)
    refutation = (
        None
        if no_variant_checks or civic_failure is not None
        else compare_refutations(check_variants, check_rows, reference=civic_ref, read_window=read_window)
    )
    if no_variant_checks:
        refutation_not_checked = refutation_skip = "nothing_to_check"
    elif refutation is None:
        if refutation_not_checked is None:
            refutation_not_checked = "no_snapshot" if civic_ref is None else "unusable_snapshot"
        refutation_skip = "no_reference"
    else:
        refutation_findings = refutation.findings
        refutation_subjects = refutation.subjects
        refutation_basis = refutation.status_basis
    # RM160 — the CIViC citation canary. It sits here rather than in `civic citations` because the
    # question is not *what did the API say today*, it is *has what this module already recorded moved
    # since*: a module can be drafted once and enriched for a year, and only the pass everybody runs
    # will notice. It is a live read, so `--offline` is a real skip; a module that never ran
    # `civic citations` has no recorded status and is `nothing_to_check`, which is not a pass.
    studies = read_studies(spec_dir)
    if studies is not None and checked_keys is not None:
        # A study joins at rsID or position, even when its variant's allele has a VRS key.
        study_keys = {derive_variant_key(v.rsid, v.chrom, v.start, v.ref) for v in check_variants}
        studies = [study for study in studies if study.variant_key in study_keys]
    evidence_status = check_evidence_status_currency(
        check_variants, check_rows, studies, reference=civic_ref, offline=offline, read_window=read_window
    )
    for moved in evidence_status.findings:
        # Warned in both modes, escalated in neither, and the row is left exactly as authored: CIViC
        # re-curating its own evidence is a fact about CIViC (`@a-source-recuring-is-not-a-strict-
        # matter`), and rewriting an authored cell from a live read is the one thing this tier may not
        # do (`@enrichment-is-validation`).
        logger.warning("CIViC %s — %s", moved.code, moved.restate())

    for finding in refutation_findings:
        # Warned in both modes, escalated in neither. The neighbours say so for the same reason
        # (`@clinsig-never-escalates`), and the row is deliberately left exactly as authored: a
        # refutation withholds a claim rather than establishing its opposite, so there is nothing here
        # for the tier to write even if it were allowed to.
        logger.warning("CIViC %s — %s", finding.code, finding.restate())

    # The concordance record (RM130's sidecar, widened to N authorities by RM134 § B). Built from the
    # comparison that already ran rather than from a second pass over the snapshot: re-asking would
    # cost the whole look-up again, and a second implementation of the record-selection rule is a
    # second place for it to drift from the one that decided the conflicts above.
    #
    # It is **computed here and written at the commit**, like every other product of this run. A
    # refused `strict` run must leave the module exactly as it was, and a record written before the
    # gates would survive a refusal.
    clin_sig_record: ConcordanceRecord | None = None
    if verify_clinsig and not no_variant_checks:
        clin_sig_record = clin_sig_concordance(
            check_variants,
            check_rows,
            reference=clinvar_ref,
            pubmind_reference=pubmind_ref,
            read_window=read_window,
            pubmind_inspection_error=pubmind_failure,
            clinvar_inspection_error=clinvar_failure,
            sources=recorded_sources,
            spec_dir=spec_dir,
            checked_at=now_utc_iso(),
            row_scope=row_scope,
            clinvar_comparison=clin_sig_comparison,
            clinvar_unusable=clin_sig_not_checked == "unusable_snapshot",
        )
    for line in concordance_sentences(clin_sig_record):
        # Warned in BOTH modes and escalated in neither (`@clinsig-never-escalates`), with more force
        # here than for ClinVar alone: a disagreement with a literature miner's aggregate is a
        # statement about that extraction's limits at least as often as about the module. `discordant`
        # is a fact about the field, not a defect in the module, and gating on it would have the
        # format arbitrate a clinical dispute.
        logger.warning("clin_sig concordance — %s", line)
    for line in concordance_notes(clin_sig_record):
        # INFO, because none of these is a finding about the module: an authority nobody could ask,
        # and one this module's own rows were drafted from. Said out loud all the same — a leg that
        # silently did not run reads as a leg that found nothing.
        #
        # Skipping a line the two-way check has already said, matched on the sentence rather than on
        # a skip key: `clin_sig_not_checked` carries the ClinVar tautology's exact prose and so does
        # that leg's `reason`, since both come from `tautology_reason`. Comparing the strings means a
        # reworded sentence stays deduped, where keying on `clin_sig_skip` would silently start
        # printing both the day either wording moved.
        if line == clin_sig_not_checked:
            continue
        logger.info("clin_sig concordance — %s", line)

    # RM151's half of the RM117 pair: not *is this subject still contested* — the compiler answers
    # that from the record alone — but *is the disagreement the author answered still the one on
    # record*. It needs the archive's value now against its value at record time, and the only
    # baseline this format keeps is the previous run's `clin_sig_authority_calls.csv`. So it is read
    # HERE, before the commit rewrites it, and it is the last thing this pass can still ask.
    #
    # Silent on every module with no overlay answers, which is every module today.
    answered_calls: AnsweredCallReport | None = None
    recorded_calls: list[ClinSigAuthorityCallRow] | None = None
    if verify_clinsig and not no_variant_checks:
        # One read for both questions put to the previous record, so an unreadable file warns once.
        read_recorded = cache(read_recorded_calls)
        answered_calls = answered_call_shift(
            spec_dir,
            clin_sig_record.calls if clin_sig_record is not None else None,
            checked_keys=checked_keys,
            read_recorded=read_recorded,
        )
        if write and clin_sig_record is not None:
            recorded_calls = read_recorded(spec_dir)
        for line in answered_call_sentences(answered_calls):
            # Warned in both modes and escalated in neither, with more force than the concordance
            # record itself: nothing here is a disagreement, it is a note that the record an author
            # reasoned over was rewritten underneath their reasoning. Gating a build on it would
            # make an artifact refuse over an archive's release schedule.
            logger.warning("clin_sig answers — %s", line)
        for line in answered_call_notes(answered_calls):
            # A comparison that quietly did not run reads as one that found nothing, which is the
            # failure the whole tri-state exists to prevent.
            logger.info("clin_sig answers — %s", line)

    # Third validation pass: is the rsID a module keys on still the one dbSNP serves? Needs the live
    # API (NCBI is the oracle — Ensembl 400s on some merges), so `--offline` skips it. The verdict is
    # STAMPED onto the rows' provenance columns and reported; the authored label is never replaced,
    # because doing so would migrate `variant_key` by network lookup. See `identifiers.check_rsids`.
    stale_rsids: list[RsidStatus] = []
    rsid_warnings: list[RsidStatus] = []
    asked = []
    # Why dbSNP never answered, when it did not (RM361): the record is then a skip, never `ran` over
    # subjects nobody asked about with zero findings.
    rsid_unanswered: tuple[str, str] | None = None
    # The rsIDs dbSNP withheld from an otherwise answered batch (RM651): the record ran, and its
    # detail names what it could not ask, so a partial check never reads as a whole one.
    rsid_partial: str | None = None
    if verify_rsids and not offline:
        # The rows the table carries, and every rsID a meta.csv member names (0.8): one variant under
        # two keys is a meta-table disagreement hidden as a difference, and NCBI is the merge oracle.
        # The members' ids are asked and reported, never resolved — a verdict is stamped only on a row
        # `resolution.csv` already carries.
        ids = {r.rsid for r in check_rows if r.rsid}
        if not verify_written_only:
            ids.update(member_rsids)
        asked = sorted(ids)
        # Do not turn a partial batch into a failed call by asking again for only
        # the UIDs it withheld. Their history fallback has already run.
        remaining = [rs for rs in asked if rs not in live_ids]
        try:
            if early_failure is not None:
                raise early_failure
            checked = (
                check_rsids(remaining, client=dbsnp, dbsnp_history_cache=dbsnp_history_cache)
                if remaining
                else []
            )
            by_id = early_currency | {s.rsid: s for s in checked}
            statuses = [by_id[rs] for rs in asked if rs in by_id]
            unanswered = [rs for rs in asked if rs not in by_id and rs not in undecided]
            if unanswered:
                rsid_partial = f"dbSNP left {len(unanswered)} rsID(s) unanswered: {examples(unanswered)}"
                logger.warning(
                    "dbSNP left %d rsID(s) unanswered in the currency check: %s",
                    len(unanswered),
                    examples(unanswered),
                )
        except IdentifierUnavailable as exc:
            # The same rule as the gnomAD block above, and it had no handler at all (RM97): this is a
            # *validation* pass that runs after every other pass has finished and before
            # `resolution.csv` is written, so letting NCBI's availability abort the run throws away
            # work that already succeeded. Until RM97 the escaping type was a raw `httpx` exception
            # rather than even `EutilsError`, so nothing up the stack could have caught it either.
            #
            # `IdentifierUnavailable` since RM101, and the walk from `httpx.HTTPStatusError` to
            # `EutilsError` to here is the whole item in one handler: each step moved the type one
            # layer closer to the thing the caller actually called. `check_rsids` is `identifiers`'
            # function, so `EutilsError` — another module's client — was never the type this line
            # should have named, and it only worked because the pass let it through untranslated.
            #
            # Withhold currency on every row neither source answered. The archive can still establish
            # a withdrawal independently. Stamping `absent` on the others would assert a negative the
            # run never established — `@unreachable-not-absent`, one column over.
            logger.warning("dbSNP rsID check failed (%s); recording only answered rsID verdicts.", exc)
            statuses = [early_currency[rs] for rs in asked if rs in early_currency]
            rsid_unanswered = (
                could_not_ask_reason(exc),
                f"dbSNP could not be asked about {len(asked) if early_failure is not None else len(remaining)} rsID(s): {exc}",
            )
        # A position-only subject may acquire the old label again as a reverse lookup.
        # A curator who re-keyed onto that position no longer rests the annotation on the
        # retracted id. Replay explicit withdrawals, but do not write a new one for a back-fill.
        withdrawal_subjects = subjects_of_rsid.keys() | set(member_rsids) | recorded_withdrawn
        statuses = [s for s in statuses if s.state != "withdrawn" or s.rsid in withdrawal_subjects]
        by_rsid = {s.rsid: s for s in statuses}
        for row in fresh_rows if verify_written_only else writable_rows:
            currency_status = by_rsid.get(row.rsid or "")
            if currency_status is not None:
                if (
                    currency_status.state == "withdrawn"
                    and row.rsid_status != "withdrawn"
                    and row.chrom is not None
                    and row.start is not None
                ):
                    row.fetched_at = withdrawal_checked_at or now_utc_iso()
                row.rsid_status = currency_status.state
                row.rsid_current = currency_status.current
                if currency_status.source_release is not None:
                    row.dbsnp_history_release = currency_status.source_release
        stale_rsids = [s for s in statuses if not s.is_current]
        rsid_warnings = [s for s in statuses if s.warning is not None]
    elif verify_rsids:
        logger.info(
            "rsID currency check skipped: --offline (the live dbSNP currency check requires a connection)."
        )
    if dbsnp is not None:
        dbsnp.close()

    # Fourth validation pass: for a row that authored both an rsID and a coordinate, does the pair
    # agree with the reference? This is the enricher's half of a question the compiler also asks —
    # `resolution._verify` puts it over the injected table, this one puts it against the snapshot the
    # chain already opened — so there is one question, two tiers and one attestation name.
    #
    # A warning in BOTH modes, and the difference from the compiler's half is not an oversight. There,
    # the authored value wins over the table in the artifact, so strict builds only on a pair the table
    # agrees with; here nothing is dropped or rewritten and the likely causes — a dbSNP
    # merge, a coordinate from another build — are not cleared by any authored edit this run can name
    # (P5, the `not_covered` class).
    #
    # One consequence worth naming, because the sibling passes have to work for it: there is **no
    # severity gate reading this**, so nothing can disagree with the record. `pair_check` is the run's
    # only reading of the question — the log line, `EnrichmentResult.rsid_coordinates` and the
    # attestation are all built from that one object — where a check with a `strict` refusal has two
    # readers that can drift apart, and then a `--strict` run refuses over a set its own
    # `verification.json` does not describe.
    pair_check = _check_authored_pairs(
        verify_pairs,
        # The snapshot's own answer for an rsID a later link placed after it was set aside (RM382): the
        # pair check reports a snapshot comparison, so it compares against the snapshot.
        {
            **rsid_to_loci,
            **{rsid: answers[0][1] for rsid, answers in rejected_answers.items() if answers[0][0] == "cache"},
        },
        genome_build=genome_build,
        reference=reference,
        offline=offline,
        unusable=snapshot_unusable,
        # The author's recorded answers, read-only (RM136). The compiler applies the overlay before
        # any check reads a row; this is the enricher doing the same for the one finding an overlay
        # row can actually answer, so a correction stops coming back on every run.
        answered=overlay_answers(spec_dir, "resolution.csv"),
        mint=mint,
        read_window=read_window,
    )
    if pair_check.disagreements:
        # One line for the run, naming them, on the `unreachable_rsids` model: a line per row would be
        # one per variant on a fully coordinate-authored panel.
        logger.warning(
            "rsid↔coordinate disagreement — %d of %d authored pair(s) name a coordinate the injected "
            "Ensembl snapshot does not give for that rsID: %s Reported, never repaired: which half is "
            "wrong is not knowable here.",
            len(pair_check.disagreements),
            pair_check.subjects,
            " ".join(pair_check.disagreements),
        )
    if pair_check.answered:
        # Counted, never silent: the module and the source still differ here, and a run that said
        # nothing at all would report a cleaner module than there is. What the author gets is the
        # acknowledgement that was missing — the correction is recorded and honoured, not ignored.
        logger.info(
            "rsid↔coordinate: %d authored pair(s) disagree with the snapshot and are already answered "
            "in overrides.csv, so they are counted rather than reported again. The overlay is applied "
            "at compile, so the artifact carries your value; delete the overlay row to see the finding "
            "again.",
            pair_check.answered,
        )
    if pair_check.unknown:
        logger.info(
            "rsid↔coordinate: %d authored pair(s) were not compared — the injected Ensembl snapshot "
            "carries no record for %s. Not in the snapshot is not 'not in Ensembl'; the pair is "
            "unchecked rather than disagreeing.",
            len(pair_check.unknown),
            examples(sorted(set(pair_check.unknown))),
        )
    if pair_check.undecided:
        logger.info(
            "rsid↔coordinate: %d authored pair(s) could not be decided — %s name an indel, and one "
            "deletion has several valid spellings whose anchors sit a base or two apart (RM31), so a "
            "differing position is not a contradiction. Undecided, never reported as a disagreement.",
            len(pair_check.undecided),
            examples(sorted(set(pair_check.undecided))),
        )

    # Which licensed source each link speaks for (RM33). **Derived, never fetched** — read off the
    # row's own `source` — and filled only where empty, so a hand-written authority survives exactly as
    # a hand-written `vrs_id` does. A link with no mapping (`authored`, `reversed`, `manual`) keeps
    # `None`, which is the answer rather than a gap: there is no external source to declare.
    for row in writable_rows:
        if row.authority is None:
            row.authority = resolution_authority(row.source)

    if offline and rederive and history.withdrawn:
        # Reading the same pinned evidence again is not a new observation of the withdrawal.
        prior_withdrawals = {
            (row.variant_key, row.locus_index): row for row in recorded_rows if row.rsid_status == "withdrawn"
        }
        for row in fresh_rows:
            earlier = prior_withdrawals.get((row.variant_key, row.locus_index))
            if earlier is not None and row.model_copy(update={"fetched_at": earlier.fetched_at}) == earlier:
                row.fetched_at = earlier.fetched_at

    out.sort(key=lambda r: (r.variant_key, r.locus_index))

    # The final rows include both fresh answers and recorded rows this run could not ask about.
    # Read the reminder here once, with the same date and release the compile will read.
    placed_rows = placed_withdrawals(out)
    stale_rsids = [s for s in stale_rsids if s.rsid not in placed_rows]
    for stale_status in stale_rsids:
        logger.warning("Stale rsID — %s", stale_status)
    rsid_warnings += [
        RsidStatus(rsid, "withdrawn", source_release=row.dbsnp_history_release, warning=warning)
        for rsid, (row, warning) in placed_rows.items()
    ]
    for _, warning in placed_rows.values():
        logger.warning("rsid_retracted_but_placed: %s", warning)

    # The drift canary, and it fires only where a baseline exists. `rm` plus a re-run destroys the old
    # values before the fresh ones arrive, so nothing holds both sides and that path re-derives
    # silently and correctly; here the recorded table is still in memory and the fresh one has not
    # been committed. Only fresh answers enter the comparison and its denominator.
    reasked: list[str] | None = None
    rederived: list[SubjectDrift] | None = None
    if rederive:
        reasked = []
        rederived, compared, off_primary = _rederived_drift(
            existing, fresh_rows, compared_subjects=reasked, mint=mint, read_window=read_window
        )
        if off_primary:
            # RM400: before it the REST rung wrote GRCh38 patch and alt contig mappings as loci. The fresh
            # answer drops them, as every link does now, and the comparison left them out of the
            # recorded side too, so they read as neither a drift nor a lost allele. Said, with the count,
            # because the committed table is that many rows shorter.
            logger.warning(
                "Re-derivation: %d recorded locus/loci on %d of %d re-asked subject(s) sit on a GRCh38 "
                "patch or alt contig, off the primary assembly no snapshot carries; they were left out of "
                "the comparison and the fresh table does not carry them (RM400) — %s.",
                sum(off_primary.values()),
                len(off_primary),
                compared,
                examples(sorted(off_primary)),
            )
        moved_subjects = [d for d in rederived if d.respelled is False]
        respelled = [d for d in rederived if d.respelled is True]
        # RM375: no id and no reference read to tell a respelling from a move. Said apart, in neither
        # register: calling it a move blames a source that may not have moved.
        unsettled = [d for d in rederived if d.respelled is None]
        if moved_subjects:
            # The denominator travels with the finding: "3 subjects moved" is unreadable without the
            # number re-asked. Nothing is printed when nothing moved — a comparison whose empty result
            # is the normal case must not announce a zero as though it were evidence.
            # Counted by case (RM394): an allele the source added is not a move, and the split is what
            # tells an operator migrating 0.8 whether anything needs reading.
            logger.warning(
                "Re-derivation: %d of %d re-asked subject(s) now answer differently from the "
                "recorded table (%s) — %s. The fresh answer is committed and the old one is not kept; a "
                "value you decided rather than derived belongs in overrides.csv, where re-deriving "
                "cannot reach it.",
                len(moved_subjects),
                compared,
                ", ".join(
                    f"{len(keys)} {case}"
                    for case, keys in by_case(
                        {d.variant_key: d._checked_case() for d in moved_subjects}
                    ).items()
                ),
                "; ".join(str(d) for d in moved_subjects),
            )
        if respelled:
            # Apart from the drift above: the source did not move, this release's spelling did (RM270),
            # and a canary that blamed the source for it would cry wolf on every pre-0.8 indel.
            logger.info(
                "Re-derivation: %d of %d re-asked subject(s) are the same events respelled (RM270's "
                "left-aligned fill, or another release's anchor) — %s.",
                len(respelled),
                compared,
                "; ".join(str(d) for d in respelled),
            )
        if unsettled:
            logger.warning(
                "Re-derivation: %d of %d re-asked subject(s) changed and this run could not tell a "
                "respelling from a move — %s. Undecided means an allele with no VRS id and no reference "
                "read, or an indel ALT one table keeps and the other does not, which the hosting filter "
                "keeps offline and settles online; re-derive online to settle the first.",
                len(unsettled),
                compared,
                "; ".join(str(d) for d in unsettled),
            )

    # The release of each snapshot this run read, keyed by the `SourceRow.source` (and cache lane) it
    # stands for: what the derived-layer currency line compares a superseded label against (RM394).
    local_releases: dict[str, str | None] = {
        "clinvar": clinvar_release,
        CLINVAR_GKM_SOURCE: clinvar_gkm_release,
    }

    # Fifth validation pass, and the only one whose subject is a claim the module makes about its own
    # provenance rather than about a variant (RM85). Read off `sources.csv` **as it stands**, before the
    # commit writes this run's labels (RM373), so nothing here is comparing the module against something
    # this same run just derived. That is the trap next
    # door: a check satisfied by the value it is checking agrees with itself, which is how a
    # re-derivation once reported a clean bill for exactly the subjects it had rewritten.
    dataset_currency: CurrencyCheck | None = None
    if verify_datasets:
        dataset_currency = check_dataset_currency(
            read_sources_file(spec_dir), probes=release_probes, offline=offline
        )
        drafted_behind, derived_behind = _split_by_layer(dataset_currency.behind)
        if drafted_behind:
            # One sentence for the run, aggregated by reason; warned in BOTH modes, with `strict`'s
            # refusal below over the same set. It comes first so the sentence an author reads is the
            # same one either way.
            logger.warning(
                "Dataset currency: %s. Re-draft from the current release to move the label, and "
                "consider --rederive to see whether any answer actually changed.",
                _superseded(drafted_behind),
            )
        # A derived table's source publishing past the release that answered it is the source working,
        # and no authored edit clears it, so it warns in BOTH modes and escalates in neither
        # (`@a-source-recuring-is-not-a-strict-matter`, RM373). Never a re-draft: nothing in a derived
        # table was drafted. **Which release is behind decides the remedy (RM394)**: a re-derivation
        # reads the local snapshot, so when the snapshot is the old release it repeats this line, and
        # the remedy is the lane's pull. One line per case, each naming its own.
        for (case, source), legs in _derived_by_case(derived_behind, local_releases).items():
            logger.warning(
                "Dataset currency (derived tables): %s. Not a strict matter: a source publishing past "
                "the release that answered is the source working. %s.",
                _superseded(legs),
                currency_remedy(case, lane=source, local=local_releases.get(source)),
            )
        for line in unchecked_sentences(dataset_currency):
            # INFO, not WARNING, and the level is the judgement: this is not a finding about the
            # module, and an offline run of any drafted module would otherwise carry a warning on
            # every pass — which is how a channel stops being read. Said out loud all the same,
            # because silence here would read as "checked, all clear" (S4).
            logger.info("Dataset currency: %s — unchecked is not up to date.", line)
        if dataset_currency.not_checked is not None:
            logger.info(
                "Dataset currency: not checked (%s). No source was asked which release it publishes, "
                "so every recorded dataset is unchecked rather than current.",
                dataset_currency.not_checked,
            )

    sources = sorted({r.source for r in out if r.source})
    hla = ipd_imgt_hla.check_module_names(spec_dir, offline=offline, download=download)
    result = EnrichmentResult(
        hla_assignment=hla,
        rows=out,
        subjects=len(subjects),
        unresolved=sorted(set(unresolved)),
        sources=sources,
        mode=mode,
        ref_mismatches=ref_mismatches,
        ref_check=ref_check,
        clin_sig_conflicts=clin_sig_conflicts,
        clin_sig_not_checked=clin_sig_not_checked,
        clinvar_inspection_error=clinvar_failure,
        clin_sig_comparison=clin_sig_comparison,
        refutation_findings=refutation_findings,
        refutation_not_checked=refutation_not_checked,
        evidence_status=evidence_status,
        build_diagnoses=build.diagnoses,
        build_not_diagnosed=build.not_checked,
        stale_rsids=stale_rsids,
        rsid_warnings=rsid_warnings,
        spellable_deletions=spellable_deletions,
        spellable_deletions_not_checked=spellable_deletions_not_checked,
        par_twins_dropped=sorted(par_twins_dropped),
        vrs=mint_result,
        unreachable_rsids=sorted(
            unreachable_rsids | snapshot_unreachable | (history.unanswered - history.consulted)
        ),
        unconsulted_rsids=sorted(unconsulted_rsids),
        allele_mismatches=allele_mismatches,
        superseded_answers=superseded_answers,
        # RM272. Reduced to the rsIDs left with no locus from ANY link, and apart from the transient
        # states, so the lists stay disjoint: a snapshot row with no bases that live Ensembl then placed,
        # or that another link placed, is not a permanent absence.
        unanchored_rsids=sorted(
            (unanchored_rsids - set(rsid_to_loci)) | (history.unanswered & history.consulted)
        ),
        non_nucleotide_rsids=sorted(
            non_nucleotide_rsids - set(rsid_to_loci) - unreachable_rsids - unanchored_rsids
        ),
        reference_rejected_loci=list(reference_rejected),
        rsid_coordinates=pair_check,
        placement=placement,
        spelling=spelling,
        rederived=rederived,
        reasked=reasked,
        dataset_currency=dataset_currency,
        clin_sig_record=clin_sig_record,
        answered_calls=answered_calls,
    )

    if unreachable_rsids and withheld_reason(ensembl_link, since=ensembl_mark) == RETIRED:
        if not isinstance(ensembl_link, _Retirement):
            raise TypeError(f"{type(ensembl_link).__name__} lacks retired")
        # A 410 is not an outage (RM361): a re-run asks a route the source no longer serves. Only a 410 this
        # run met says so; a reused resolver's earlier one does not make this run's timeout a retirement (RM446).
        logger.warning(
            "%d rsID(s) could not be asked of live Ensembl because it retired the route (%s): %s. "
            "Upgrade just-dna-enricher; re-running will not answer them.",
            len(unreachable_rsids),
            ensembl_link.retired,
            ", ".join(sorted(unreachable_rsids)),
        )
    elif unreachable_rsids:
        # Warned in BOTH modes, and not escalated by `strict`: nothing an author can edit clears a
        # failed request, and `strict` means "reproducible artifact" (P5). What it does change is the
        # reading of the run — an unresolved key here may well resolve on the next one.
        logger.warning(
            "%d rsID(s) could not be asked of live Ensembl (the request failed, so the answer is "
            "unchecked rather than empty): %s. Re-run before treating these as rsIDs Ensembl does "
            "not have.",
            len(unreachable_rsids),
            ", ".join(sorted(unreachable_rsids)),
        )

    if unanchored_rsids:
        # Same footing as the warning above (both modes, never escalated), different words: Ensembl
        # did answer, with an insertion or deletion whose anchor base the sequence service could not
        # supply, so no position was written rather than a `ref='-'` one (RM268).
        logger.warning(
            "%d rsID(s) were answered by live Ensembl as indels that could not be anchored (the "
            "reference base before the event could not be read), so no position was written: %s. "
            "Re-run with the sequence service reachable.",
            len(unanchored_rsids),
            ", ".join(sorted(unanchored_rsids)),
        )

    if allele_mismatches:
        # **One aggregated line, not one per subject** — the rule this repo has needed four times, and
        # the per-locus warnings above already say which locus was dropped and why. What this adds is
        # the reading of the run: these rsIDs are ones the source HAS, so an author who greps for
        # `not_found` and concludes "the source has never heard of these" is being misled by the row.
        # Warned in BOTH modes: `strict` already refuses on `unresolved`, and in `best_effort` this is
        # the line that stops the author debugging the wrong question.
        flipped = [m for m in allele_mismatches if m.strand_flip]
        logger.warning(
            "%d rsID(s) resolved to a locus the authored genotype cannot host, so they are recorded "
            "as unresolved: %s. The source HAS these variants — what did not match is the alleles, "
            "so this is not an rsID the source lacks.%s",
            len(allele_mismatches),
            ", ".join(sorted(m.rsid for m in allele_mismatches)),
            (
                f" {len(flipped)} of them fit on the other strand ("
                + ", ".join(sorted(m.rsid for m in flipped))
                + "), which is what a supplementary table published against an older assembly "
                "usually carries: check the strand your alleles are written on."
            )
            if flipped
            else "",
        )

    if superseded_answers:
        # Info, not a warning: the variant is placed, by the next link that could host it (RM382). The
        # line says which answer was set aside, so a reader of `source` knows why the snapshot did not win.
        logger.info(
            "%d rsID(s) were answered at loci the authored genotype cannot host and placed by a later "
            "link (RM382): %s.",
            len(superseded_answers),
            "; ".join(
                sorted(
                    f"{m.rsid}: {', '.join(m.links)} gave {', '.join(m.loci)}; {m.placed_by} placed it"
                    for m in superseded_answers
                )
            ),
        )

    if unconsulted_rsids:
        # Warned in BOTH modes, like its neighbour above and for the same reason: nothing an author
        # can edit makes a cache appear, and `strict` already refuses the run on `unresolved`. What
        # this line adds is the *why*, which is the whole of RM98 — before it, these keys silently
        # acquired a `not_found` row naming a cache nobody opened, and an author reading the artifact
        # would have concluded that Ensembl does not have their rsID.
        logger.warning(
            "%d rsID(s) were not asked of any source: neither the Ensembl nor the ClinVar cache could be consulted and "
            "every live link is disabled%s, so no row is written for them — their absence from "
            "resolution.csv means unchecked, never 'the source does not have it'. %s. Provision a "
            "cache with `just-dna-enricher cache pull`, or re-run without --offline.",
            len(unconsulted_rsids),
            " (--offline)" if offline else "",
            ", ".join(sorted(unconsulted_rsids)),
        )

    if mode == "strict" and ref_mismatches:
        # Deliberately checked BEFORE the unresolved gate: a wrong `ref` is a worse diagnosis than a
        # missing position (it can mint a well-formed id for the wrong allele), so it should be the
        # error the author sees first.
        # The build diagnosis travels **inside** the refusal, not beside it. It is computed above in
        # both modes, and a `strict` run raises here and returns nothing — so a diagnosis left on the
        # result object would be visible only to the mode that does not need it, and invisible to the
        # one whose whole output is this sentence.
        because = " " + "; ".join(summarize_build_diagnoses(build.diagnoses)) + "." if build.diagnoses else ""
        raise EnrichmentError(
            f"strict enrichment: {len(ref_mismatches)} row(s) disagree with the {genome_build} "
            f"reference sequence. "
            + "; ".join(summarize_ref_mismatches(ref_mismatches))
            + "."
            + because
            + " Fix the authored coordinates (a shifted position, or a wrong ref length, silently "
            "mints a different allele id), or enrich with mode='best_effort' to record them as "
            "warnings."
        )

    # A history-supported withdrawal belongs on its row so validate and compile can judge it
    # in both modes (RM501). A placement keeps it a warning under D13, and no placement still
    # refuses. A retraction with no such row still goes through the enrichment gate.
    recorded_withdrawals = {r.rsid for r in out if r.rsid_status == "withdrawn" and r.dbsnp_history_release}
    stale_for_gate = [
        s for s in result.stale_rsids if not (s.source_release and s.rsid in recorded_withdrawals)
    ]
    meta_only = set(member_rsids) - subjects_of_rsid.keys()
    withdrawn = [s for s in stale_for_gate if s.is_fatal and not (s.source_release and s.rsid in meta_only)]
    if withdrawn:
        # Fatal in BOTH modes, unlike every other rsID finding — see `RsidStatus.is_fatal`. A curator
        # can record a retraction, and an automated history finding on a resolution subject without
        # a row has no compile gate.
        # A meta-only selector resolves no row by design and follows the member currency ladder.
        raise EnrichmentError(
            f"{len(withdrawn)} authored rsID(s) have been WITHDRAWN from dbSNP: "
            f"{examples([str(s) for s in withdrawn])}. A retracted variant may leave the annotation describing "
            f"nothing, so this refuses in best_effort too — re-key onto a coordinate, or remove the row."
        )

    if mode == "strict" and stale_for_gate:
        # Checked after the ref/allele gates and before the unresolved one: a stale label is a real
        # defect but a milder diagnosis than a row contradicting the genome. Not escalated beyond
        # strict, because `absent` has benign causes too (a very new rsID, or API lag).
        raise EnrichmentError(
            f"strict enrichment: {len(stale_for_gate)} authored rsID(s) are no longer current in "
            f"dbSNP: {examples([str(s) for s in stale_for_gate])}. An all-or-nothing artifact should not be "
            f"built on an identifier its own source has retired — fix the identifier in variants.csv (or, "
            f"for an id only a meta.csv member names, in that member), "
            f"or author the coordinate instead (a VRS allele id cannot drift). Use "
            f"mode='best_effort' to record these as warnings."
        )

    # A subject the unreadable core left unplaced is unresolved like any could-not-ask subject
    # (`@unreachable-not-absent`): strict refuses and commits nothing, so recorded rows stay as they were.
    strict_unresolved = result.unresolved
    if mode == "strict" and strict_unresolved:
        # Two remedies, so two sentences: a placement two authorities disagree about is answered, and
        # more cache or egress will not change it (RM267, `@unreachable-not-absent`).
        contested = sorted(set(placement_unresolved) & set(strict_unresolved))
        # And a third (RM382): every link answered, at loci the authored genotype cannot host, so the
        # remedy is the genotype, never a cache.
        rejected = sorted(set(hosting_unresolved) & set(strict_unresolved))
        unplaced = [k for k in strict_unresolved if k not in set(contested) | set(rejected)]
        raise EnrichmentError(
            f"strict enrichment: {len(strict_unresolved)} variant(s) unresolved after the chain "
            f"(cache/Ensembl): {strict_unresolved}."
            + (
                f" {len(contested)} of them ({contested}) are placed as different events by two "
                f"authorities (placement disagreement, RM267): record the placement you stand behind in "
                f"overrides.csv as an `insert` on resolution.csv."
                if contested
                else ""
            )
            + (
                f" {len(rejected)} of them ({rejected}) were answered only at loci the authored genotype "
                f"cannot host, by every link this run could ask (RM382): the sources have these rsIDs, so check "
                f"the genotype's alleles and strand against the loci the warning names, or record the "
                f"placement you stand behind in overrides.csv as an `insert` on resolution.csv."
                if rejected
                else ""
            )
            + (
                " Provide a complete cache/online access, add the loci by hand to resolution.csv, or "
                "enrich with mode='best_effort'."
                if unplaced
                else " Or enrich with mode='best_effort'."
            )
        )

    _check_mirrored_placements(spec_dir, out, genome_build, result=result, authored=mirror_rows)

    drafted_superseded = _split_by_layer(dataset_currency.behind)[0] if dataset_currency is not None else []
    if mode == "strict" and dataset_currency is not None and drafted_superseded:
        # Last of the gates, because it is the mildest diagnosis: nothing here contradicts
        # the genome or leaves a variant unplaced, it says the module is describing an older release
        # than the one its source serves today.
        #
        # **Over `behind` alone**, never over the unchecked legs. An unreachable source and an
        # `--offline` run both leave every leg unchecked, and refusing on those would make `--offline
        # --strict` impossible forever over something no author can edit — the `unreachable_rsids`
        # rule, which warns in both modes and escalates in neither. **Over drafted layers alone** (RM373):
        # a derived layer's release moving is `@a-source-recuring-is-not-a-strict-matter`.
        superseded = drafted_superseded
        raise EnrichmentError(
            f"strict enrichment: {len(superseded)} of {dataset_currency.subjects} recorded "
            f"release(s) have been superseded — "
            + "; ".join(str(c) for c in superseded)
            + ". An all-or-nothing artifact should not silently describe a release its source has "
            "moved past: re-draft from the current one (which rewrites `sources.csv`'s dataset), or "
            "enrich with mode='best_effort' to record this as a warning. `--rederive` is the next "
            "question — whether any answer actually changed — and `--no-verify-datasets` turns this "
            "check off."
        )

    result.catalog_scores = catalog.reports

    # ── the commit ─────────────────────────────────────────────────────────────────────────────
    # Everything above this line is staging. Every refusal above raises before it, which is what makes
    # *a refused strict run changes nothing* a promise rather than an accident of statement order —
    # and it is asserted on the bytes on disk by test, not on a return value.
    if write:
        # Said here, after the last refusal: a run that refused, or that writes nothing, moved no row.
        leftovers.report()
        # A local file without licence text cannot supersede terms already read for this score.
        score_licenses = {
            source: text
            for source, text in catalog.licenses.items()
            if (text or "").strip() or source not in recorded_annotations
        }
        commit_catalog_terms(
            catalog,
            before_commit=lambda: record_table_sources(
                dict.fromkeys((PGS_TERMS.source, *catalog.licenses), ()) if catalog.licenses else {},
                "annotation",
                spec_dir,
                error=EnrichmentError,
                answered_every_row=False,
                declared_use=declared_use,
                score_licenses=score_licenses,
            ),
        )
        if clin_sig_record is not None:
            parents, calls = clin_sig_record.parents, clin_sig_record.calls
            if checked_keys is not None:
                parents = _replace_checked_subjects(
                    spec_dir, CONCORDANCE_CSV, ClinSigConcordanceRow, parents, checked_keys, EnrichmentError
                )
                calls = _replace_checked_subjects(
                    spec_dir,
                    AUTHORITY_CALLS_CSV,
                    ClinSigAuthorityCallRow,
                    calls,
                    checked_keys,
                    EnrichmentError,
                )
        # The licence rows land inside the table's commit (S98, RM231): `enrich()` was the only pass
        # that consulted sources and recorded none — the reason `VALID_SOURCE_LAYERS` reserves a
        # `"resolution"` member nothing ever wrote. Keyed on the authority rather than the link, so
        # the row joins `sources.csv` (RM33).
        # The hand placements of variants no table names join the table here and nowhere earlier (RM569).
        # On a run that preserves nothing they are written through the model like every other row it
        # keeps: naming them in `preserve` would freeze the file's recorded header for their sake.
        _write_resolution_csv(
            sorted([*out, *leftovers.kept], key=lambda r: (r.variant_key, r.locus_index)),
            resolution_path,
            recorded=recorded_rows,
            preserve=(
                preserved_rows | {id(row) for row in leftovers.kept} if preserved_rows else preserved_rows
            ),
            unavailable_lane=unavailable_source,
            before_commit=_on_commit(
                lambda: record_table_sources(
                    # The link's authority, and every placement witness a written row names (RM267):
                    # a pass that consults a source writes its row (`@write-the-sourcerow`), and one that
                    # contributes nothing — a witness no written row names — writes none. Each labelled by
                    # the release every committed row it answered states, or withheld (RM373).
                    table_releases(
                        out,
                        carried=carried_rows,
                        witness_release=witness_release,
                        recorded={r.source: r.dataset for r in recorded_sources if r.layer == "resolution"},
                    ),
                    "resolution",
                    spec_dir,
                    error=EnrichmentError,
                    # `--rederive` re-answers every row, so the committed table is this pass's whole answer
                    # and a licence row no row names is retired with it (RM383). A merging run keeps them.
                    answered_every_row=rederive and rederive_subjects is None,
                    # The compiler credits these sources too. Keep their terms without attributing a
                    # release or a new licence row to a placement the run never made (RM597).
                    retained_sources=sources_in_use(list(leftovers.kept), {}),
                )
            ),
        )
        if clin_sig_record is not None:
            # Rewritten whole rather than merged: a subject the authorities stopped contesting has to
            # *leave* the record, since a conflict that stops being reported is how an author learns
            # the archive caught up with them. A run where nobody could be consulted returns `None`
            # above and writes nothing, so a previous run's record survives a run that could not
            # replace it.
            write_concordance_tables(spec_dir, parents, calls, error=EnrichmentError)
            if recorded_calls:
                _warn_dropped_calls(recorded_calls, calls, AUTHORITY_ORDER)
        # The attestation (RM45), written once for the whole run — the proof-of-work binds the
        # document, so recording per check would pay it once per check for one guarantee. It goes after
        # `resolution.csv` and before the licence rows for no reason but reading order; the binding is
        # over the **authored** files, which none of these writes touch.
        if (
            hla is not None
            and hla.release is not None
            and hla.notice is not None
            and hla.licence_text is not None
        ):
            ipd_imgt_hla.record_attribution(
                spec_dir, hla.release, hla.notice, hla.licence_text, error=EnrichmentError
            )
        asked_ids = set(asked)
        record_verification(
            _verification_records(
                hla=hla,
                offline=offline,
                verify_ref=verify_ref,
                ref_check=ref_check,
                build=build,
                verify_clinsig=verify_clinsig,
                has_clin_sig=any(v.effective_clin_sig is not None for v in check_variants),
                clin_sig_compared=clin_sig_compared,
                clin_sig_conflicts=partition.conflicts if partition is not None else clin_sig_conflicts,
                clin_sig_misses=clin_sig_misses,
                clin_sig_skip=clin_sig_skip,
                clin_sig_detail=(
                    clinvar_failure
                    if clin_sig_not_checked == "unusable_snapshot" and clinvar_failure is not None
                    else clin_sig_not_checked
                ),
                clin_sig_copies=clin_sig_copies,
                drafted_copies=len(partition.copy_ids) if partition is not None else None,
                clinvar_ref=clinvar_ref,
                refutation_findings=refutation_findings,
                refutation_subjects=refutation_subjects,
                refutation_skip=refutation_skip,
                refutation_detail=refutation_not_checked,
                civic_inspection_error=civic_failure,
                refutation_basis=refutation_basis,
                refutation_misses=refutation.not_fully_asked_reasons if refutation else (),
                evidence_status=evidence_status,
                civic_ref=civic_ref,
                verify_rsids=verify_rsids,
                rsid_subjects=len(asked),
                # One status per asked id; a stale id's state outranks a warning on it.
                rsid_found=list(
                    {s.rsid: s for s in [*rsid_warnings, *stale_rsids] if s.rsid in asked_ids}.values()
                ),
                rsid_unanswered=rsid_unanswered,
                rsid_partial=rsid_partial,
                written_only=verify_written_only,
                pairs=pair_check,
                pair_release=run_label(cache_release, check_rows, "cache"),
                placement=placement,
                currency=dataset_currency,
            )
            + catalog.records,
            spec_dir,
            error=EnrichmentError,
            own_records=result.own_verification_records,
        )
        # Committed, so the staged answers have served their purpose. Kept only on request, and the
        # request says where they are — a debugging aid nobody can find is not one.
        if keep_staging:
            logger.info(
                "keep_staging: the staged answers this run resolved are left at %s. They are read by "
                "the next run of this spec directory, so delete them once you are done reading them.",
                journal.path,
            )
        else:
            journal.discard()
    return result
