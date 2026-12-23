"""Live Ensembl resolution — for the rare rsIDs the frozen snapshot slice misses.

One backend: the **REST** variation API (rest.ensembl.org), a bare rsID → its GRCh38 mappings. Paced
under Ensembl's published budget (`PacingGate`, once per attempt) and retried by `tenacity` on a
transport error, a timeout, a 5xx or a 429, waiting at least what the answer's `Retry-After` asked for;
a wait longer than `net.RETRY_AFTER_CEILING` is not slept, and nothing is asked until it passes. All
network lives here (never in format/compiler). GRCh38 only.

**There was a second, and it is gone (2026-11-04).** A beta **GraphQL** leg (`beta.ensembl.org/api/
graphql/variation`, its query leeched from ensembl-mcp) was POSTed before every REST request. Probed by
hand that day: the endpoint answers **301** to `www.ensembl.org/api/graphql/variation`; there the query's
shape no longer validates (`Cannot query field 'region_name' on type 'Location'`, HTTP 400); and a bare
rsID is `VARIANT_ID_NOT_FOUND` even in a valid query, since that API wants a composite
`region:pos:rsid` id. It could not answer a bare rsID on any day it was asked, so it cost a request per
rsID and returned nothing. `ensembl-graphql` survives only as a `resolution.csv` `source` value a row
written before 0.8 may carry.
"""

import json
import logging
import threading
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable
from weakref import WeakKeyDictionary

import httpx
from just_dna_format.vocab import ALLELE_PATTERN
from just_dna_format.vrs import contig_length, refget_accession
from pydantic.config import JsonDict
from tenacity import retry

from just_dna_enricher.answer_store import AnswerRun, SourceAnswers, answer_run
from just_dna_enricher.clingen_allele import anchor_indel
from just_dna_enricher.net import (
    PacingGate,
    UnexpectedJsonShape,
    Withholding,
    _jittered_backoff,
    _json_array,
    _json_number,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    _service_gate,
    attempt_floor,
    batched,
    retry_after_seconds,
    retry_if_transient_within,
    wait_retry_after,
)
from just_dna_enricher.sequences import ResolvedLocus, SequenceProxy, per_alt_loci

logger = logging.getLogger(__name__)

DEFAULT_REST_ENDPOINT = "https://rest.ensembl.org"
#: The one status REST answers "no such variation" with: a 400 naming the rsID (`rs3216883`). Every
#: other status (a 429 throttle, a 403, a 404 path, a 410 retired route, any 5xx) answered nothing
#: about the rsID, so it is could-not-ask, never the empty answer (RM361).
_REST_NO_RECORD_STATUS = 400
_ASSEMBLY = "GRCh38"
#: How an Ensembl data release is labelled wherever a live answer records one: `ensembl_116`. The
#: number is `/info/data`'s; the LD pass (`ld_pairs.LD_DATASET_PREFIX`) and resolution share the spelling.
ENSEMBL_RELEASE_PREFIX = "ensembl_"


class _RejectedReplays:
    """Remember unreadable subjects for the life of the caller's run, even on a shared client.

    Keep only the diagnostic. The next run can read a repaired entry, and other keys at the
    same release are still usable. All three Ensembl clients share this replay policy.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._errors: WeakKeyDictionary[AnswerRun, dict[tuple[str, str], str]] = WeakKeyDictionary()

    def reason(self, answers: SourceAnswers, key: str) -> str | None:
        with self._lock:
            return self._errors.get(answers.run, {}).get((answers.source, answers.prefix + key))

    def reject(self, answers: SourceAnswers, key: str, exc: UnexpectedJsonShape) -> None:
        with self._lock:
            self._errors.setdefault(answers.run, {})[answers.source, answers.prefix + key] = str(exc)


def ensembl_data_release(payload: object) -> int | None:
    """The one release `/info/data` states (`{"releases": [116]}`), or `None` when it states not exactly one."""
    try:
        return _release_number(payload)
    except UnexpectedJsonShape:
        return None


def _release_number(payload: object) -> int | None:
    data = _json_object(payload, expected="an Ensembl release reply")
    releases = _json_array(data.get("releases", []), expected="releases")
    if len(releases) != 1:
        return None
    return _json_number(releases[0], expected="a releases entry", integer=True, nullable=False)


#: Ensembl publishes 15 requests/second per IP (and ~55,000 per rolling hour, `x-ratelimit-*` on every
#: answer); a tenth of a second keeps a run inside both, the interval `grch37` uses for the same service.
_REQUEST_INTERVAL = 0.1


#: The most rsIDs one `POST /variation/:species` may carry, Ensembl's documented ceiling.
_REST_BATCH_CEILING = 200
#: `EnsemblSettings.batch_size`'s default (RM401; a settings field since 0.9, RM404). Conservative on
#: purpose: on 2026-11-07 a batch of 10 cold ids took 13 to 32 s, and the registry measured 13.9 s, where
#: one cold GET takes 1 to 58 s.
_REST_BATCH_SIZE = 20
#: `EnsemblSettings.batch_timeout`'s default, in seconds. A batch is many cold lookups in one answer, so
#: the single GET's `timeout` would abandon it, and an abandoned request warms nothing on the server.
_REST_BATCH_TIMEOUT = 120.0


@dataclass
class EnsemblSettings:
    """How `EnsemblResolver` asks REST: where, how fast, and how many rsIDs per batch POST.

    `batch_size` (0.9, RM404) is the rsIDs one `POST /variation/:species` carries; `1` is one GET per
    rsID, the off-switch. Above Ensembl's ceiling of 200, or below 1, it is refused here and again by
    the batched read (a field set after construction), never clamped where it is read: a host that asked for 500 per request and silently got 200 would size its pacing
    on a number nothing sends. `batch_timeout` is that POST's read timeout in seconds, refused here
    unless it is above 0; the GET's `timeout` stays the connect timeout, and the read timeout is the
    larger of the two.
    """

    rest_endpoint: str = DEFAULT_REST_ENDPOINT
    species: str = "human"
    timeout: float = 15.0
    interval: float = _REQUEST_INTERVAL
    batch_size: int = _REST_BATCH_SIZE
    batch_timeout: float = _REST_BATCH_TIMEOUT

    def __post_init__(self) -> None:
        self._check()

    def _check(self) -> None:
        """Raise `ValueError` for a `batch_size` or `batch_timeout` this class refuses, in the words pinned.

        Called when the settings are built and again where the batched read reads them (review round 1,
        item 8): the dataclass is mutable, and `batch_size = 0` set afterwards made `net.batched` yield no
        batch, so no rsID was answered and nothing said so.
        """
        if self.batch_size > _REST_BATCH_CEILING:
            raise ValueError(
                f"EnsemblSettings.batch_size={self.batch_size} is above the {_REST_BATCH_CEILING} rsIDs "
                "Ensembl takes in one POST /variation/:species; a batch size is never clamped, so pass "
                f"{_REST_BATCH_CEILING} or fewer"
            )
        if self.batch_size < 1:
            raise ValueError(
                f"EnsemblSettings.batch_size={self.batch_size} is below 1; a batch size is never clamped, so "
                f"pass 1 (one GET per rsID) to {_REST_BATCH_CEILING}"
            )
        if not self.batch_timeout > 0:  # `not >` so that NaN, which compares false both ways, is refused
            raise ValueError(
                f"EnsemblSettings.batch_timeout={self.batch_timeout} is not a number of seconds above 0; a "
                "timeout is never clamped, so pass one above 0"
            )


class EnsemblError(RuntimeError):
    """A live Ensembl query failed on all backends (after retries + fallback)."""


class RsidResolver(Protocol):
    """What `enrich(resolver=)` requires of an injected resolver: `resolve_rsid`, and nothing else.

    `EnsemblResolver` is one; a host may inject its own (a shared, paced one, or a test fake). Every
    method `enrich` calls beyond this one is an **optional capability**, checked against its own named
    Protocol before the call (`BatchResolver`, `RestWitness`), so a resolver written against an older
    enricher keeps working and the capability it lacks is reported as not asked rather than raised as an
    `AttributeError` mid-run. The one optional attribute, `non_nucleotide_rsids` (RM272), is read with
    an empty default. `close` is called only on a resolver `enrich` built itself, never on one passed
    as `resolver=` or in `clients=` (RM404).
    """

    def resolve_rsid(self, rsid: str) -> tuple[list[ResolvedLocus] | None, str | None]: ...


@runtime_checkable
class RestWitness(Protocol):
    """The optional capability the placement witness asks (RM267): REST's own mapping of an rsID.

    Added in 0.8, after hosts were already injecting resolvers. A resolver without it leaves Ensembl
    REST not asked for the run, counted, with one warning naming why.
    """

    def resolve_rsid_rest(self, rsid: str) -> tuple[list[ResolvedLocus] | None, str | None]: ...


#: One rsID's answer, `(loci, source)`: the four outcomes `EnsemblResolver.resolve_rsid` documents (a
#: non-empty list, `[]` with a source, `None` with a source, and `(None, None)`). Public since 0.9 (RM404).
RsidAnswer = tuple[list[ResolvedLocus] | None, str | None]


@runtime_checkable
class BatchResolver(Protocol):
    """The optional capability the live link asks (RM401, public since 0.9, RM404): `resolve_rsid` for
    many rsIDs.

    `resolve_rsids_batched` yields `(rsid, answer)` once per rsID asked, in the order asked, each answer
    one of `resolve_rsid`'s four outcomes (`RsidAnswer`), and asks the next batch only once the caller
    has taken every answer of the one before, so a caller that records each answer as it arrives loses
    at most one batch to a kill. A resolver without it is asked one rsID at a time.

    The method's name is matched by `isinstance` and nothing else, so it is one no other contract here
    uses: `GnomadClient.resolve_rsids` answers a dict, and a resolver carrying a method of that name is
    not taken for a batching one.
    """

    def resolve_rsids_batched(self, rsids: Sequence[str]) -> Iterator[tuple[str, RsidAnswer]]: ...


@runtime_checkable
class _RestBatchWitness(Protocol):
    """`RestWitness` for many rsIDs (RM401), with `BatchResolver`'s contract. Private: no caller asks it."""

    def _resolve_rsids_rest(self, rsids: Sequence[str]) -> Iterator[tuple[str, RsidAnswer]]: ...


# A lookup that returns findings collects the same replay diagnosis the resolver logs. Keep
# this local to the call: the host can share one resolver between concurrent lookups.
_REPLAY_REASONS: ContextVar[list[str] | None] = ContextVar("ensembl_replay_reasons", default=None)


@contextmanager
def _capture_replay_reasons() -> Iterator[list[str]]:
    """Collect stored-anchor diagnostics for the variant hint that made this call."""
    reasons: list[str] = []
    token = _REPLAY_REASONS.set(reasons)
    try:
        yield reasons
    finally:
        _REPLAY_REASONS.reset(token)


type _BaseReader = Callable[[str, int], str | None]
type _PlacedAlleles = tuple[int, list[str]]


@dataclass
class _RestAnchors:
    """The sequence-dependent part of one variation, committed with its raw answer."""

    answers: SourceAnswers
    rsid: str
    replay: bool
    pending: dict[str, tuple[object, bool]] = field(default_factory=dict)
    reasons: set[str] = field(default_factory=set)

    def place(
        self, chrom: str, start: int, alleles: list[str], read_base: _BaseReader
    ) -> _PlacedAlleles | None:
        # A 0.10 writer may replace the raw record. Bind the companion to the actual
        # mapping so neither an older writer nor a concurrent replay can leave a stale join.
        key = "anchors/" + json.dumps([self.rsid, chrom, start, alleles], separators=(",", ":"))
        accession = refget_accession(chrom, _ASSEMBLY)
        found = self.answers.read([key], count_subjects=False) if self.replay else {}
        if key in found:
            saved = _json_object(found[key], expected="an anchor record")
            assembly = _json_text(saved.get("assembly"), expected="anchor assembly", nullable=False)
            reference = _json_text(saved.get("accession"), expected="anchor accession", nullable=False)
            if accession is not None and assembly == _ASSEMBLY and reference == accession:
                position = _json_number(
                    saved.get("start"), expected="anchor start", integer=True, nullable=False
                )
                bases = _json_array(saved.get("alleles"), expected="anchor alleles")
                if len(bases) != len(alleles):
                    raise UnexpectedJsonShape("Expected one anchor allele per mapping allele")
                return position, [
                    _json_text(base, expected="anchor allele", nullable=False) for base in bases
                ]

        try:
            placed = _anchor_rest_alleles(chrom, start, alleles, read_base)
        except (OSError, httpx.HTTPError, EnsemblError):
            if not self.replay:
                raise
            # REST already answered. Only the fallback sequence read failed.
            placed = None
        if placed is not None and accession is not None:
            pos, padded = placed
            self.pending[key] = (
                {"assembly": _ASSEMBLY, "accession": accession, "start": pos, "alleles": padded},
                False,
            )
        elif self.replay and placed is None:
            if key not in found:
                self.reasons.add(
                    f"Ensembl REST ({self.answers.source}) for {self.rsid}: the stored answer predates the anchored form "
                    "and needs a sequence read"
                )
            else:
                self.reasons.add(
                    f"Ensembl REST ({self.answers.source}) for {self.rsid}: the stored anchor belongs to a different "
                    "reference and needs a sequence read"
                )
        return placed


@dataclass
class EnsemblResolver(Withholding):
    """Resolve a bare rsID to its GRCh38 loci via live Ensembl REST.

    Pass `sequences` to read one-sided indel anchors through the host's GRCh38 proxy.
    With the field unset, the resolver builds the default proxy on first use.
    """

    settings: EnsemblSettings = field(default_factory=EnsemblSettings)
    sequences: SequenceProxy | None = field(default=None, kw_only=True)
    _client: httpx.Client | None = None
    # One GRCh38 base at a 1-based position, or `None` — what anchors a one-sided REST indel (RM268).
    # A test can supply the reader directly. Otherwise _base_reader builds it on first use.
    _read_base: Callable[[str, int], str | None] | None = None
    # rsIDs this resolver answered with no placeable locus because every mapping carried no nucleotide
    # allele (RM271), collected so a caller can name them (RM272). Accumulates across calls.
    non_nucleotide_rsids: set[str] = field(default_factory=set)
    # The thread-safe gate paces every request even when a host shares a resolver across threads
    # (just-dna-marketplace) or runs LD alongside it on the same host. Injectable for a test's clock.
    gate: PacingGate | None = None
    # The gate's clock reading before which nothing is asked: set when a throttle's `Retry-After`
    # outlived the retries, so the server's "not before" is honoured across rsIDs. Under its own lock,
    # because a host shares one resolver across threads and a stale reset would drop a fresh hold.
    _resume_at: float | None = None
    _hold_lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)
    _rejected: _RejectedReplays = field(
        default_factory=_RejectedReplays, init=False, repr=False, compare=False
    )
    # The anchor reader is built once, lazily, under its own lock (0.9, RM404): threads sharing one
    # resolver that arrive while it is being built wait for that one rather than each building another.
    _reader_lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def __post_init__(self) -> None:
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = _service_gate(httpx.URL(self.settings.rest_endpoint).host, self.settings.interval)
        return self.gate

    def _base_reader(self) -> Callable[[str, int], str | None]:
        reader = self._read_base
        if reader is not None:
            return reader
        with self._reader_lock:
            if self._read_base is None:
                # A host may share this resolver across runs. Read its source directly so a
                # transient failure can be retried. A run-owned resolver can take the run's view.
                source = self.sequences if self.sequences is not None else SequenceProxy()
                self._read_base = _grch38_base_reader(source.subsequence)
            return self._read_base

    def _read_anchor_base(self, chrom: str, pos: int) -> str | None:
        """Open the reader only when a mapping actually needs a sequence read."""
        return self._base_reader()(chrom, pos)

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.settings.timeout)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def resolve_rsid(self, rsid: str) -> tuple[list[ResolvedLocus] | None, str | None]:
        """Return `([{chrom, start, ref, alts}, ...], source)` for a bare rsID.

        Asks REST (`resolve_rsid_rest`); the retired GraphQL leg is no longer asked first (module
        docstring). `source` is `ensembl-rest` — recorded per row so the manifest can report provenance.

        **Three outcomes, because two of them used to be one (S20).** A non-empty list is an answer;
        `[]` is *also* an answer — Ensembl was reached and has no GRCh38 locus for this rsID — and
        **`None` means Ensembl could not be asked at all**, so its answer is unchecked rather than
        empty. Fusing the last two into `([], None)` made a failed request read as a definite negative,
        and `loci: []` plus "Ensembl has no locus" is exactly the fingerprint of a fabricated rsID: a
        consumer checking which ids in a machine-written document were real put two published variants
        in the fabricated pile on a flaky run. This is the tri-state rule the rest of the tree keeps —
        an unreachable source reports unknown, never the negative.

        A **400 is an answer**, not a failure: Ensembl 400s on rsIDs it cannot resolve (`rs3216883`,
        which dbSNP reports as merged). Every other status — a 429 throttle, a 403, a 404, a 410, a
        5xx — and a transport error or a timeout return `None` (RM361: until then every 4xx was the
        empty answer, and a throttled run wrote `not_found` for live rsIDs). An empty answer now carries its source too, so a
        caller can record *which* link said nothing; that omission was the only trace the old code
        left, and it was a missing element in a set nobody diffs.

        **`None` with a source is the fourth outcome (RM268): Ensembl answered, and nothing it said
        could be placed.** REST spells an insertion or a deletion with one side `-` at an interbase
        `start`, and such a locus is written only once the reference base before the event has been
        read and prefixed to every allele. When that base cannot be read, the locus is withheld, and an
        answer whose every locus was withheld is unchecked rather than empty, exactly like a request
        that failed; the source is returned so a caller can say which of the two happened.
        """
        return self.resolve_rsid_rest(rsid)

    def resolve_rsid_rest(self, rsid: str) -> tuple[list[ResolvedLocus] | None, str | None]:
        """`resolve_rsid`'s V1 half on its own: REST's `/variation` mapping, with the same four outcomes.

        The placement witness (RM267) asks this, not `resolve_rsid`: its question is where REST's own
        mapping puts the rsID, through RM268's anchor, and an injected resolver's `resolve_rsid` may
        answer from any surface. It is an optional capability of an injected one (`RestWitness`).
        """
        return self._resolve_one(rsid, self._source_answers())

    def _resolve_one(self, rsid: str, answers: SourceAnswers) -> RsidAnswer:
        if self._rejected.reason(answers, rsid) is not None:
            return None, None
        found = answers.read([rsid])
        if rsid in found:
            return self._record_answer(rsid, found[rsid], answers, replay=True)
        if self._held():
            logger.info("V1 REST for %s not asked: Ensembl's Retry-After has not passed", rsid)
            return None, None
        answers.asked()
        return self._live_rsid(rsid, answers)

    def _source_answers(self) -> SourceAnswers:
        with answer_run() as run:
            source = self.settings.rest_endpoint.rstrip("/")
            release = self.data_release() if run.store is not None else None
            return SourceAnswers(run, source, release, f"/variation/{self.settings.species}/")

    def _record_answer(
        self, rsid: str, record: object, answers: SourceAnswers, *, replay: bool = False
    ) -> RsidAnswer:
        if record is None:  # the stored explicit no-record answer
            return [], "ensembl-rest"
        anchors = (
            _RestAnchors(answers, rsid, replay)
            if answers.run.store is not None and answers.release is not None
            else None
        )
        try:
            variation = _json_object(record, expected="a variation record")
            if replay and "mappings" not in variation:
                raise UnexpectedJsonShape("Expected mappings in a stored variation")
            parsed = _loci_from_rest(variation, self._read_anchor_base, anchors=anchors)
        except (httpx.HTTPError, EnsemblError, UnexpectedJsonShape) as exc:
            if replay and isinstance(exc, UnexpectedJsonShape):
                self._rejected.reject(answers, rsid, exc)
            logger.warning("V1 REST for %s could not be placed: %s", rsid, exc)
            return None, None
        if anchors is not None and anchors.reasons:
            reasons = sorted(anchors.reasons)
            for reason in reasons:
                logger.warning("%s", reason)
            collected = _REPLAY_REASONS.get()
            if collected is not None:
                collected.extend(reasons)
        result = self._rest_answer(rsid, parsed)
        if (
            anchors is not None
            and isinstance(variation.get("mappings"), list)
            and "error" not in variation
            and parsed[1] == 0  # every needed anchor was available
        ):
            rows = anchors.pending
            if not replay:
                rows[rsid] = (variation, result[0] == [])
            answers.write(rows)
        return result

    def _live_rsid(self, rsid: str, answers: SourceAnswers) -> RsidAnswer:
        try:
            return self._record_answer(rsid, self._rest_rsid(rsid), answers)
        except httpx.HTTPStatusError as exc:
            self._hold_for(exc)
            if exc.response.status_code != _REST_NO_RECORD_STATUS:
                self.note_retired("Ensembl REST", exc)
                logger.warning("V1 REST for %s failed: %s", rsid, exc)
                return None, None
            logger.info("V1 REST has no record for %s (%s)", rsid, exc)
            # Only persist the explicit not-found body. A generic 400 is not reusable evidence.
            if f"no variation found for id '{rsid.lower()}'" in exc.response.text.lower():
                answers.write({rsid: (None, True)})
            return [], "ensembl-rest"
        except (httpx.HTTPError, EnsemblError) as exc:
            logger.warning("V1 REST for %s could not be reached: %s", rsid, exc)
            return None, None

    def resolve_rsids_batched(self, rsids: Sequence[str]) -> Iterator[tuple[str, RsidAnswer]]:
        """`resolve_rsid` for many rsIDs (`BatchResolver`, RM401); REST is the only surface, as there."""
        return self._resolve_rsids_rest(rsids)

    def _resolve_rsids_rest(self, rsids: Sequence[str]) -> Iterator[tuple[str, RsidAnswer]]:
        """`resolve_rsid_rest` for many rsIDs, `settings.batch_size` per `POST /variation/:species` (RM401).

        Before RM401 the live link and the placement witness sent one GET per rsID, and a re-derivation
        spent 599 of one module's 672 s on 59 cold GETs (S133). Each rsID gets exactly the answer the GET
        would give, by the same rules (`_rest_answer`), and these are what the probe of 2026-11-07 showed
        a 200 batch answer does, each with the arm it takes here:

        * an rsID with a record is a key of the answer, under its own name → its record;
        * a **merged** rsID is not a key: the answer keys its record by the current id and lists the asked
          one in `synonyms` (`rs8192284` → `rs2228145`) → the one record whose `synonyms` name it, as the
          GET (which answers 200 with that record) would; two such records → the GET;
        * an rsID with **no record is left out**, with no failure field (a batch of only such ids is
          `200 {}`). An omission does not say why, so it is never read as "no record": the rsID is asked
          by GET, whose 400 is the no-record arm RM361 measured (`@unreachable-not-absent`).

        A batch that fails after its retries, a POST 400 included (it is no GET 400), is could-not-ask for
        every rsID in it, never a negative. A `batch_size` of 1 is one GET per rsID. A
        throttle's hold is read before each batch and set by its failure, as for one rsID.
        """
        # Checked here as well as when the settings were built, since a field may have been set since.
        self.settings._check()
        asked = list(rsids)
        size = self.settings.batch_size
        if not asked:
            return
        answers = self._source_answers()
        if size == 1:
            for rsid in asked:
                yield rsid, self._resolve_one(rsid, answers)
            return
        for chunk in batched(asked, size):
            eligible = [rsid for rsid in chunk if self._rejected.reason(answers, rsid) is None]
            found = answers.read(eligible)
            missing = list(dict.fromkeys(rsid for rsid in eligible if rsid not in found))
            records = self._live_batch(missing, answers) if missing else {}
            for rsid in chunk:
                if self._rejected.reason(answers, rsid) is not None:
                    yield rsid, (None, None)
                elif rsid in found:
                    yield rsid, self._record_answer(rsid, found[rsid], answers, replay=True)
                elif records is None:
                    yield rsid, (None, None)
                elif rsid not in records:
                    # A POST omission needs the GET verdict. Count the subject once across both.
                    yield rsid, self._live_rsid(rsid, answers) if not self._held() else (None, None)
                elif records[rsid] is None:
                    yield rsid, (None, None)
                else:
                    yield rsid, self._record_answer(rsid, records[rsid], answers)

    def _live_batch(self, chunk: list[str], answers: SourceAnswers) -> dict[str, JsonDict | None] | None:
        if self._held():
            logger.info(
                "V1 REST not asked about %d rsID(s): Ensembl's Retry-After has not passed", len(chunk)
            )
            return None
        answers.asked(len(chunk))
        try:
            payload = self._rest_batch(tuple(chunk))
        except httpx.HTTPStatusError as exc:
            self._hold_for(exc)
            self.note_retired("Ensembl REST", exc)
            logger.warning(
                "V1 REST batch of %d rsID(s) failed: %s; none of them was answered", len(chunk), exc
            )
            return None
        except (httpx.HTTPError, EnsemblError) as exc:
            logger.warning(
                "V1 REST batch of %d rsID(s) could not be reached: %s; none of them was answered",
                len(chunk),
                exc,
            )
            return None
        return _batch_records(payload, chunk)

    def _held(self) -> bool:
        """Whether a throttle's `Retry-After` that outlived the retries still forbids asking."""
        with self._hold_lock:
            return self._resume_at is not None and self._pace().clock() < self._resume_at

    def _hold_for(self, exc: httpx.HTTPStatusError) -> None:
        """The retries are spent or the wait was too long to sleep: honour it for every rsID after."""
        asked = retry_after_seconds(exc)
        if asked is not None:
            resume_at = self._pace().clock() + asked
            with self._hold_lock:
                self._resume_at = max(self._resume_at or resume_at, resume_at)

    def _rest_answer(self, rsid: str, parsed: tuple[list[ResolvedLocus], int, int, int]) -> RsidAnswer:
        """One rsID's REST mappings, parsed, as its answer: the same rules whichever request carried it."""
        loci, withheld, unplaceable, off_primary = parsed
        if withheld:
            logger.info(
                "V1 REST for %s: %d one-sided indel locus/loci withheld, the anchor base could not be "
                "read (RM268)",
                rsid,
                withheld,
            )
            if not loci:
                return None, "ensembl-rest"
        if off_primary:
            # RM400. A mapping on a GRCh38 patch or alt contig is no locus here, as it is none to the
            # snapshot, a primary-assembly VCF or the tier's other readers. Permanent, so an rsID left
            # with no primary mapping is the answered-empty `[]` the snapshot would also give.
            log = logger.warning if not loci else logger.info
            log(
                "V1 REST for %s: %d mapping(s) on a GRCh38 patch or alt contig (off the primary assembly, "
                "which no snapshot carries) are not loci (RM400)%s",
                rsid,
                off_primary,
                "; no primary-assembly mapping is left, so it is written as not found" if not loci else "",
            )
        if unplaceable:
            # RM271. A mapping with no nucleotide allele (`dbSNP_novariation`, an `N` run) is not a
            # locus. Permanent, unlike an unreadable anchor, so an rsID left with none is the existing
            # answered-empty `[]`, and the words say it is Ensembl's own "no variation here".
            if not loci:
                self.non_nucleotide_rsids.add(rsid)
            log = logger.warning if not loci else logger.info
            log(
                "V1 REST for %s: %d mapping(s) carry no nucleotide allele (e.g. dbSNP_novariation) and "
                "are not loci (RM271)%s",
                rsid,
                unplaceable,
                "; no placeable locus is left, so it is written as not found" if not loci else "",
            )
        return loci, "ensembl-rest"

    def data_release(self) -> str | None:
        """The data release REST answers from, as a label (`ensembl_116`), or `None` when it will not say.

        `/info/data` (`{"releases": [116]}`, read by hand on 2026-11-04), never `/info/rest`, which states
        the REST software's own version (`15.12`) and moves on a different clock from the data (RM373).
        Asked once by the run that used the live link, so the label is the release of that run's answers.
        A transport failure is retried; a status error, a body that is not JSON or one naming no single
        release is `None` with a log line: the rows are written, and only the release goes unrecorded.
        """
        run = AnswerRun.current()
        if run.store is not None:
            return run.release(self.settings.rest_endpoint.rstrip("/"), self._read_release)
        release = self._read_release()
        if release is None:
            logger.warning("Ensembl REST did not state its data release; recorded as unknown.")
        return release

    def _read_release(self) -> str | None:
        if self._held():
            return None
        try:
            payload = self._rest_info_data()
        except httpx.HTTPStatusError as exc:
            self._hold_for(exc)
            return None
        except (httpx.HTTPError, EnsemblError):
            return None
        release = ensembl_data_release(payload)
        if release is None:
            return None
        return f"{ENSEMBL_RELEASE_PREFIX}{release}"

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=wait_retry_after(_jittered_backoff(base=0.5, cap=8.0)),
        retry=retry_if_transient_within(),
        reraise=True,
    )
    def _rest_info_data(self) -> JsonDict:
        self._pace().wait()
        resp = self._http().get(
            f"{self.settings.rest_endpoint}/info/data",
            params={"content-type": "application/json"},
            headers={"Accept": "application/json"},
        )
        resp.raise_for_status()
        return _json(resp)

    # ── V1: legacy REST ───────────────────────────────────────────────────────────────────────
    # A 5xx and a 429 are retried too (RM354's predicate): REST is the rung a run leans on, and the
    # placement witness (RM267) reads a request that never got an answer as "not asked" only after a
    # second try could not change it.
    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=wait_retry_after(_jittered_backoff(base=0.5, cap=8.0)),
        retry=retry_if_transient_within(),
        reraise=True,
    )
    def _rest_rsid(self, rsid: str) -> JsonDict:
        self._pace().wait()
        resp = self._http().get(
            f"{self.settings.rest_endpoint}/variation/{self.settings.species}/{rsid}",
            params={"content-type": "application/json"},
            headers={"Accept": "application/json"},
        )
        resp.raise_for_status()
        return _json(resp)

    # The same policy as one rsID's GET (RM354's predicate, RM403's lines). A batch timing out is retried
    # like a GET timing out: the read timeout is the batch's own, so a retry is a slow server, not a short
    # clock.
    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=wait_retry_after(_jittered_backoff(base=0.5, cap=8.0)),
        retry=retry_if_transient_within(),
        reraise=True,
    )
    def _rest_batch(self, rsids: tuple[str, ...]) -> JsonDict:
        self._pace().wait()
        resp = self._http().post(
            f"{self.settings.rest_endpoint}/variation/{self.settings.species}",
            json={"ids": list(rsids)},
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=httpx.Timeout(
                self.settings.timeout, read=max(self.settings.timeout, self.settings.batch_timeout)
            ),
        )
        resp.raise_for_status()
        return _json(resp)


def _batch_records(payload: JsonDict, asked: Sequence[str]) -> dict[str, JsonDict | None]:
    """`rsid -> its record` for each asked rsID a batch answer settles, read as `_resolve_rsids_rest` says.

    Its own name first; otherwise the one record whose `synonyms` list it (a merged rsID); none, or two,
    and the rsID is not in the result, which sends it to the GET. A value that is not a record is no
    record. The asked rsID stays the key: NCBI, not Ensembl, is the merge oracle (`@ncbi-merge-oracle`).
    """
    records: dict[str, JsonDict | None] = {}
    by_synonym: dict[str, list[JsonDict]] = {}
    withheld: set[str] = set()
    for name, raw in payload.items():
        if not isinstance(raw, dict):
            continue
        record = raw
        try:
            synonyms = _json_array(record.get("synonyms"), expected="synonyms", null_as_empty=True)
            names = [_json_text(item, expected="a synonym", nullable=False) for item in synonyms]
        except UnexpectedJsonShape:
            # One malformed member invalidates the record for every name, including aliases
            # after that member. A non-record above still leaves the question open for GET.
            withheld.add(name)
            current = record.get("name")
            if isinstance(current, str):
                withheld.add(current)
            raw_names = record.get("synonyms")
            if isinstance(raw_names, list):
                withheld.update(item for item in raw_names if isinstance(item, str))
            continue
        records[name] = record
        for synonym in names:
            by_synonym.setdefault(synonym, []).append(record)
    settled: dict[str, JsonDict | None] = {}
    for rsid in asked:
        if rsid in withheld:
            settled[rsid] = None
        elif rsid in records:
            settled[rsid] = records[rsid]
        elif len(named := by_synonym.get(rsid, [])) == 1:
            settled[rsid] = named[0]
    return settled


def _grch38_base_reader(
    subsequence: Callable[[str, int, int], str | None],
) -> Callable[[str, int], str | None]:
    """A `read_base` for `anchor_indel`: `None` off the refget table (a patch contig) or when unreadable."""

    def read_base(chrom: str, pos: int) -> str | None:
        accession = refget_accession(chrom, _ASSEMBLY)
        if accession is None or pos < 1:
            return None
        try:
            return subsequence(accession, pos - 1, pos)
        except ValueError as exc:
            # A corrupt stored seqrepo interval withholds this anchor just like a failed
            # live read. Leave unrelated errors from an injected reader visible.
            if not isinstance(exc.__cause__, UnexpectedJsonShape):
                raise
            return None

    return read_base


def _json(response: httpx.Response) -> JsonDict:
    """The body as JSON, or `EnsemblError` — so `resolve_rsid` can treat it as a leg that failed.

    A 200 carrying HTML (Ensembl's maintenance page, a proxy interstitial) raised a bare
    `json.JSONDecodeError` here, which the request's handler does not catch: `enrich` — which wraps
    the call in `try/finally` with no `except` — aborted mid-loop instead of recording the subject as
    unreachable. Typed, the request withholds.
    """
    try:
        payload = response.json()
    except ValueError as exc:
        raise EnsemblError(f"{response.url} did not answer JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise EnsemblError(f"{response.url} answered {type(payload).__name__}, not an object")
    return payload


def _placeable_alleles(ref: str | None, alts: Iterable[str]) -> tuple[str, list[str]] | None:
    """The nucleotide half of an Ensembl allele set, or `None` when there is no locus to write (RM271).

    Both Ensembl rungs serve allele strings that are not bases: REST's literal `dbSNP_novariation`, the
    VCF dump's empty alt and `<.>` (dbSNP records no variation at that mapping), IUPAC placeholders
    such as `<Y>`, and `N` runs, including an `N`-masked chrY `ref`. A `ref` outside the allele grammar
    withholds the locus; an alt outside it is dropped; a locus with no alt left is withheld. One
    predicate for every read of either rung, so the two cannot drift.
    """
    if ref is None or not ALLELE_PATTERN.match(ref):
        return None
    kept = [alt for alt in alts if ALLELE_PATTERN.match(alt)]
    return (ref, kept) if kept else None


def _loci_from_rest(
    payload: JsonDict, read_base: _BaseReader, *, anchors: _RestAnchors | None = None
) -> tuple[list[ResolvedLocus], int, int, int]:
    """Parse Ensembl REST /variation mappings into GRCh38 loci, deterministically ordered.

    Returns the loci, the number of mappings withheld because a one-sided indel could not be
    anchored (RM268), the number withheld because no nucleotide allele is left (RM271), and the number
    dropped because they sit off the primary assembly (RM400). A GRCh38 mapping on a patch or alt contig
    (`HSCHR17_1_CTG5`, `HG76_PATCH`) is no locus: no Ensembl snapshot carries one, a primary-assembly VCF
    never joins one, and `gene_spans`, `pharmvar` and the ClinVar-GKM build drop them, so keeping it here
    made which link answered decide an rsID's loci. The test is `contig_length`, the primary-contig
    table, read before any anchor base, so an off-primary indel costs no sequence read. REST states an insertion as `-/C` with `start = end + 1` and a deletion as
    `AGTAAG/-` over `[start, end]`; in both the base before the event sits at `start - 1`, which is
    `anchor_indel`'s convention (the interbase point is the preceding base). Every allele is prefixed
    with that base, so a mixed string such as `-/G/GT` anchors whole; a string with no `-`
    (`ATCATC/ATC`, `TCTT/T/TCTTCTT`) is already anchored and needs no read. Either way each ALT is then
    spelled alone (`sequences.per_alt_loci`, RM381): `TCTT/T/TCTTCTT` is the deletion `TCTT>T` and the
    insertion `T>TCTT`, two loci, as the snapshot readers hand on a split site.
    """
    alleles_placed: list[tuple[str, int, str, str]] = []
    withheld = 0
    unplaceable = 0
    off_primary = 0
    place = anchors.place if anchors is not None else _anchor_rest_alleles
    mappings = _json_array(payload.get("mappings", []), expected="a mapping list")
    for mapping in mappings:
        m = _json_object(mapping, expected="a mapping")
        if _json_text(m.get("assembly_name"), expected="mapping assembly_name", nullable=False) != _ASSEMBLY:
            continue
        alleles = _json_text(m.get("allele_string"), expected="mapping allele_string", nullable=False).split(
            "/"
        )
        chrom = _json_text(m.get("seq_region_name"), expected="mapping seq_region_name", nullable=False)
        start = _json_number(m.get("start"), expected="mapping start", integer=True, nullable=False)
        if not alleles[0]:
            continue
        if contig_length(chrom, _ASSEMBLY) is None:
            off_primary += 1
            continue
        if "-" in alleles:
            anchored = place(chrom, start, alleles, read_base)
            if anchored is None:
                withheld += 1
                continue
            start, alleles = anchored
        placed = _placeable_alleles(alleles[0], alleles[1:])
        if placed is None:
            unplaceable += 1
            continue
        ref, alts = placed
        alleles_placed.extend((chrom, start, ref, alt) for alt in alts)
    # RM381: a string with no `-` is one joint frame (`TCTT/T/TCTTCTT`), every ALT padded to one ref; each
    # ALT is handed on in its own spelling and regrouped by it, across mappings, as the snapshot readers
    # do, so two mappings spelling one allele give one locus. `per_alt_loci` sorts by (chrom, start, ref).
    return per_alt_loci(alleles_placed), withheld, unplaceable, off_primary


def _anchor_rest_alleles(
    chrom: str, start: int, alleles: list[str], read_base: Callable[[str, int], str | None]
) -> tuple[int, list[str]] | None:
    """A one-sided REST allele list → `(anchor position, anchored alleles)`, or `None` when unreadable."""
    sides = ["" if allele == "-" else allele for allele in alleles]
    anchored: list[str] = []
    for side in sides:
        # The first side is the reference itself, so its anchored form is the anchored `ref`.
        placed = anchor_indel((chrom, start - 1, sides[0], side), read_base)
        if placed is None:
            return None
        anchored.append(placed[3])
    return start - 1, anchored
