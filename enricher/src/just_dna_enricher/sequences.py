"""Reference-sequence access, and the reference-allele check it makes possible.

This is the one place in the workspace that reads **actual bases**. Two callers need it: VRS indel
normalization (`vrs.py`), which must justify an allele against its surroundings, and the
reference-allele check below, which is the reason this module is more than plumbing.

**Enrichment is partly validation.** The enricher is the only tier that *can* compare authored data
against reality — the format and compiler tiers are inject-only by charter (Principle 2) and have no
reference to check anything against. So surfacing a discrepancy between what a module *claims* and what
the genome *says* is a goal of this tier, not a side effect of it. `verify_reference_alleles` is the
first check of that kind; `alts`-level and cross-source checks are the natural next ones.

**It reports; it never repairs.** A mismatch is surfaced with both values and left in place. Silently
rewriting an authored `ref` would destroy the evidence that something upstream is wrong — a liftover
run against the wrong assembly, an off-by-one, a hand-edited row — and would turn a loud data problem
into a quiet one. The author (or their pipeline) decides what the correct value is; the enricher's job
is to make sure they know there is a decision to make.

**Why this check has to exist at all.** A GA4GH VRS allele id is built from *which sequence*, *which
interval*, and *what replaces it* — the reference allele is not one of its components, because the
refget accession plus the interval already determine it (`sequence[start:end]` has exactly one answer).
That is correct and deliberate: a content-addressed identity must be a function of the allele, not of
the claim about it. But it means an authored `ref` is *unchecked* by minting. Two consequences, both
real:

- a wrong ref **base** is absorbed silently — `11:5227002 C>A` and the true `T>A` mint the same id;
- a wrong ref **length** is worse — it changes the interval, so it mints a well-formed id for a
  *different allele*, with nothing downstream able to notice.

VCF gets this check for free, because its `CHROM` is a name rather than a digest and `REF` is therefore
load-bearing. VRS trades that redundancy away for canonicality. This module buys the check back on the
one tier that has the sequence to do it with.
"""

import logging
import threading
from collections import OrderedDict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from inspect import getattr_static
from typing import NotRequired, Protocol, TypedDict, runtime_checkable
from urllib.parse import unquote, urlsplit

# ga4gh.vrs ships neither inline types nor stubs.
from ga4gh.vrs.dataproxy import create_dataproxy  # type: ignore[import-untyped]
from just_dna_format.alleles import IUPAC_AMBIGUITY_CODES
from just_dna_format.alleles import trim_allele as trim_allele
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vrs import (
    VRS_ID_PATTERN,
    UnsupportedBuildError,
    contig_length,
    refget_accession,
    refget_supports_build,
)

from just_dna_enricher._once import Once
from just_dna_enricher._source_loci import _source_loci
from just_dna_enricher.answer_store import AnswerRun, SourceAnswers
from just_dna_enricher.fasta import (
    _CHROM,
    FASTA_SCHEME,
    FastaConfigurationError,
    FastaContigIdentity,
    FastaReference,
    SequenceMetadata,
    _interval_problem,
)
from just_dna_enricher.net import UnexpectedJsonShape, _json_text

logger = logging.getLogger(__name__)

# The public seqrepo REST instance sequences are read from. A deployment with its own seqrepo points at
# it instead (`create_dataproxy` also accepts `seqrepo+file:///path/to/seqrepo/latest`), which is why
# this is a setting rather than a constant baked into the call sites.
DEFAULT_SEQREPO_URI = "seqrepo+https://services.genomicmedlab.org/seqrepo"

_ACGT = frozenset("ACGT")


#: How many reads one `SequenceProxy` remembers, least recently used first out (0.9, RM404). A proxy a
#: host shares may live as long as the service, so its memo is bounded; this is large enough that one
#: run's re-reads still hit (a ClinVar-scale table of about 58,000 rows is read a few times per row).
#: It counts entries, not bytes: most are a single base or a ref's width, but an indel's mint window is
#: about 2 kb (`vrs._MINT_WINDOW` each side) and a left-alignment read 1 kb, so a memo filled with indel
#: windows alone would hold about half a gigabyte.
_MEMO_SIZE = 262_144


def _window_length_problem(identifier: str, start: int, end: int, bases: str) -> str | None:
    """Explain a reply whose length disagrees with the interbase interval it would represent."""
    if len(bases) == end - start:
        return None
    chrom = _CHROM.get(identifier.removeprefix("ga4gh:"), identifier)
    length = contig_length(chrom)
    contig = f"{chrom} (length {length})" if length is not None else chrom
    return (
        f"sequence interval [{start},{end}) on {contig} returned {len(bases)} bases, expected {end - start}"
    )


def _complete_bases(identifier: str, start: int, end: int, bases: str | None) -> str | None:
    if bases is not None:
        problem = _window_length_problem(identifier, start, end, bases)
        if problem:
            logger.warning("%s", problem)
            return None
    return bases


def _read_exact_window(
    read_window: Callable[[str, int, int], str | None], chrom: str, first: int, last: int
) -> str | None:
    """Read a 1-based inclusive window, including when a host supplies the reader."""
    return _complete_bases(chrom, first - 1, last, read_window(chrom, first, last))


class SequenceReference(Protocol):
    """The metadata and interval reads shared by local FASTA and the VRS proxy."""

    def get_metadata(self, identifier: str) -> SequenceMetadata:
        """Read the length of the named reference."""
        ...

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        """Read the requested zero-based, half-open sequence interval."""
        ...


@runtime_checkable
class _LocalReference(Protocol):
    def current(self) -> bool: ...
    def contig_identity(self, chroms: Iterable[str] | None = None) -> dict[str, FastaContigIdentity]: ...


def _local_reference(proxy: SequenceReference | None) -> _LocalReference:
    if not isinstance(proxy, _LocalReference):
        raise TypeError(f"{type(proxy).__name__} lacks current or contig_identity")
    return proxy


class _UnreadableStoredInterval(ValueError):
    """A stored answer that must not be bypassed by reading smaller slices."""


class _OnlineFastaReference(FastaReference):
    """Online, a local FASTA with the default seqrepo behind it for the contigs it does not bind (RM504).

    A contig the FASTA binds is the FASTA's to answer, an interval outside it included (`ValueError`, no
    bases). A GRCh38 primary whose identity check fails (absent from the file, or a digest mismatch) is read
    from `remote` instead, so a run given a partial FASTA reads no less than a run given none. The decision
    is the identity status, never an error's text, and an I/O failure on the file never falls through.
    Remote failures come back as `ValueError`, the one exception a local read is expected to raise.
    """

    def __init__(self, uri: str, remote: "SequenceProxy") -> None:
        super().__init__(uri)
        self.remote = remote

    def unbound(self, identifier: str) -> str | None:
        """The identity problem that hands `identifier` to seqrepo, or `None` when the FASTA answers it."""
        accession = identifier.removeprefix("ga4gh:")
        chrom = _CHROM.get(accession)
        if chrom is None:
            return None
        return self.contig_identity((chrom,))[chrom].identity_problem()

    def get_metadata(self, identifier: str) -> SequenceMetadata:
        problem = self.unbound(identifier)
        if problem is None:
            return super().get_metadata(identifier)
        proxy = self.remote.proxy()
        if proxy is None:
            raise ValueError(f"{problem}, and seqrepo, read for it online, was unreachable")
        try:
            return proxy.get_metadata(identifier)
        except Exception as exc:
            raise ValueError(f"{problem}, and seqrepo, read for it online, did not answer ({exc})") from exc

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        problem = self.unbound(identifier)
        if problem is None:
            return super().get_sequence(identifier, start, end)
        lo = 0 if start is None else start
        hi = self.get_metadata(identifier)["length"] if end is None else end
        bases = self.remote._read_interval(identifier.removeprefix("ga4gh:"), lo, hi)
        if bases is None:
            raise ValueError(f"{problem}, and seqrepo, read for it online, gave no bases")
        return bases


@dataclass
class SequenceProxy:
    """Lazy, cached access to reference bases. Only an explicit local FASTA can answer offline.

    Two properties earn the wrapper over `create_dataproxy` directly: the proxy is built **at most
    once and only if actually needed** (a module of pure substitutions never touches the network for
    minting), and reads are **memoized** by `(accession, start, end)` — a module commonly asks about
    the same locus several times, and each miss is an HTTP round trip.

    **One proxy may be shared across threads and runs (0.9, RM404).** `enrich(sequences=)` takes a
    caller's proxy, and the motivating host runs several `enrich()` calls at once through one. The lazy
    build has one cell per reference generation. Concurrent builders share its answer. The memo lock
    guards the cached intervals and their reference. Opening a reference, checking the FASTA stamps
    and reading bases all happen outside it. Two callers missing the same interval may both read it.

    **It memoizes answers only.** Failed builds and reads that raised, were empty or had the wrong length
    are not stored: a proxy that outlives a run would otherwise carry one run's outage into every later
    one. The failure is held by the run that saw it, through a view of the proxy for that run
    (`held_by_one_run`): `enrich`, `verify_reference_alleles`, the minter and the drafters each read
    through one, so a run asks a failed read once and a failed build once, and the next run asks again.
    Read directly, outside any such view, this object asks again on every call. **The memo is bounded**
    at 262,144 reads (`_MEMO_SIZE`), the least recently used evicted first.

    **A local FASTA online reads the rest from seqrepo (RM504).** Offline, a `fasta+file:` URI is the one
    source, and a contig it does not bind is read from nowhere. Online, a contig it does not bind (absent, or
    its digest is not the GRCh38 primary's) is read from `DEFAULT_SEQREPO_URI`, built lazily the first time
    one is asked, so a run with a partial FASTA reads no less than a run with none. `answering_source` names
    which one answers a contig.
    """

    uri: str = DEFAULT_SEQREPO_URI
    offline: bool = False
    _proxy: SequenceReference | None = None
    _cache: OrderedDict[tuple[str, int, int], str] = field(default_factory=OrderedDict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    _build: Once[SequenceReference | None] = field(
        default_factory=Once, init=False, repr=False, compare=False
    )
    #: The default seqrepo an online local FASTA reads unbound contigs from (RM504), made at first need.
    _remote: "SequenceProxy | None" = field(default=None, init=False, repr=False, compare=False)

    @property
    def local_fasta(self) -> bool:
        """Whether the configured URI selects an indexed local FASTA."""
        return self.uri.startswith(FASTA_SCHEME)

    @property
    def source(self) -> str:
        """The sequence source named in reports for this URI, either fasta or seqrepo."""
        return "fasta" if self.local_fasta else "seqrepo"

    def contig_identity(self, chroms: Iterable[str] | None = None) -> dict[str, FastaContigIdentity] | None:
        """Check selected local FASTA primaries (all by default). Other sources cannot answer."""
        if not self.local_fasta:
            return None
        return _local_reference(self.proxy()).contig_identity(chroms)

    def reference_for_read(self) -> SequenceReference | None:
        """Open or recheck the reference, preserving an I/O failure's original type for the reader."""
        try:
            return self.proxy()
        except FastaConfigurationError as exc:
            # Explicit configuration checks report an unusable indexed FASTA as a ValueError.
            # A read against the same file needs the filesystem cause, including on a rebuild.
            if isinstance(exc.__cause__, OSError):
                raise exc.__cause__ from None
            raise

    def answering_source(self, accession: str) -> str:
        """The source that answers reads on `accession`: `fasta` or `seqrepo` (RM504).

        `seqrepo` for every contig when the URI is not a local FASTA; with one, `fasta` for a contig it binds
        and, online, `seqrepo` for a contig it does not.
        """
        if not self.local_fasta:
            return "seqrepo"
        reference = self.reference_for_read()
        if isinstance(reference, _OnlineFastaReference) and reference.unbound(f"ga4gh:{accession}"):
            return "seqrepo"
        return "fasta"

    def _fallthrough(self) -> "SequenceProxy":
        """The seqrepo proxy an online local FASTA hands its unbound contigs to, one per proxy (RM504)."""
        with self._lock:
            if self._remote is None:
                self._remote = SequenceProxy(uri=DEFAULT_SEQREPO_URI)
            return self._remote

    def local_io_problem(self, exc: OSError) -> str:
        """The could-not-ask reason for a local FASTA read that raised `exc`: the file and the error class (RM479)."""
        path = exc.filename or unquote(urlsplit(self.uri).path)
        return f"local FASTA read failed for {path} ({type(exc).__name__}: {exc.strerror or exc})"

    def local_read_problem(self, chrom: str, build: str, interval: tuple[int, int] | None = None) -> str:
        """Explain a withheld local read using the identity check the reader itself performs."""
        if not refget_supports_build(build):
            return f"local FASTA: {chrom} on {build} is outside GRCh38"
        accession = refget_accession(chrom, build)
        if accession is None:
            return f"local FASTA: {chrom} is outside the GRCh38 refget table"
        if not self.local_fasta:
            return f"local FASTA: could not read the requested interval on {chrom}"
        try:
            reference = self.reference_for_read()
            if isinstance(reference, _OnlineFastaReference) and (problem := reference.unbound(accession)):
                return f"{problem}, and seqrepo, read for it online, gave no bases"
            if reference is None:
                raise TypeError("Expected a local reference for metadata")
            length = reference.get_metadata(accession)["length"]
        except OSError as exc:
            return self.local_io_problem(exc)
        except ValueError as exc:
            return str(exc)
        if interval is not None:
            problem = _interval_problem(chrom, *interval, length)
            if problem:
                return problem
        return f"local FASTA: could not read the requested interval on {chrom}"

    def proxy(self) -> SequenceReference | None:
        """The underlying `ga4gh.vrs` data proxy, or `None` when offline or unreachable.

        `None` is a normal outcome, not an error: an offline run legitimately has no sequence access,
        and callers degrade (leave an id unminted, skip a check) rather than fail. A failed build is
        not remembered here: the next call tries again, and a run's view is what holds it (see the
        class docstring).
        """
        if self.offline and not self.local_fasta:
            return None
        with self._lock:
            proxy, cell = self._proxy, self._build
        if proxy is not None:
            if not self.local_fasta:
                return proxy
            if _local_reference(proxy).current():
                return proxy
        return cell.result(self._build_reference)

    def _build_reference(self) -> SequenceReference | None:
        built: SequenceReference | None
        if self.local_fasta:
            built = (
                FastaReference(self.uri)
                if self.offline
                else _OnlineFastaReference(self.uri, self._fallthrough())
            )
        else:
            try:
                built = create_dataproxy(self.uri)
            except Exception as exc:
                logger.warning(
                    "Could not reach the sequence service at %s (%s); this read returns no bases, and the "
                    "build is retried at the proxy's next read. Without bases an indel's VRS id is left "
                    "unminted and the reference-allele check is not made; a run reading through its own "
                    "view asks for the build once per run.",
                    self.uri,
                    exc,
                )
                built = None
        with self._lock:
            if self.local_fasta:
                self._cache.clear()
            self._proxy = built
            self._build = Once()
        return built

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        """Uppercased reference bases over the interbase interval `[start, end)`, or `None`."""
        try:
            return self._read_interval(accession, start, end)
        except _UnreadableStoredInterval:
            return None

    def _read_interval(self, accession: str, start: int, end: int) -> str | None:
        """Keep an unreadable stored interval distinct for callers that can fall back to slices."""
        if self.local_fasta:
            bases, _ = self._local_subsequence(accession, start, end)
            return bases
        return None if self.offline else self._subsequence(accession, start, end, None)

    def _local_subsequence(self, accession: str, start: int, end: int) -> tuple[str | None, str | None]:
        try:
            # A changed FASTA must earn the accession again, even for a memoized interval.
            local = self.reference_for_read()
            return self._subsequence(accession, start, end, local), None
        except OSError as exc:
            reason = self.local_io_problem(exc)
            logger.warning("%s", reason)
            return None, reason

    def _subsequence(
        self, accession: str, start: int, end: int, local: SequenceReference | None
    ) -> str | None:
        key = (accession, start, end)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        bases = None
        answers = None
        interval = f"{start}:{end}"
        if not self.offline and self.uri.startswith(("seqrepo+https://", "seqrepo+http://")):
            # A refget digest names immutable bytes. Other names a proxy accepts carry no release.
            release = (
                accession
                if accession.startswith("SQ.") and VRS_ID_PATTERN.fullmatch(f"ga4gh:{accession}")
                else None
            )
            answers = SourceAnswers(AnswerRun.current(), self.uri.rstrip("/"), release)
            stored = answers.read([interval])
            if interval in stored:
                try:
                    bases = _json_text(stored[interval], expected="stored sequence text", nullable=False)
                except UnexpectedJsonShape as exc:
                    logger.warning("Unreadable seqrepo interval %s for %s: %s", interval, accession, exc)
                    raise _UnreadableStoredInterval(str(exc)) from exc
        from_store = bases is not None
        if not from_store:
            proxy = local if local is not None else self.proxy()
            if proxy is None:
                return None
            # Local validation can withhold an interval. Only the external data proxy has an
            # open-ended exception surface. Local I/O errors go back to the per-read handler.
            read_errors = ValueError if local is not None else Exception
            try:
                if answers is not None:
                    answers.asked()
                fetched = proxy.get_sequence(f"ga4gh:{accession}", start, end)
            except _UnreadableStoredInterval:
                # An online FASTA can reach the same store through its seqrepo fallback.
                raise
            except read_errors as exc:
                logger.warning("Sequence read failed for %s:[%d,%d) (%s)", accession, start, end, exc)
                return None
            if fetched is None:
                return None
            bases = fetched.upper()
        bases = _complete_bases(accession, start, end, bases)
        if not bases:
            return None
        # A 200 interstitial is not a durable answer for a sequence digest.
        if answers is not None and not from_store and set(bases) <= _ACGT | IUPAC_AMBIGUITY_CODES:
            answers.write({interval: (bases, False)})
        with self._lock:
            if local is not None and local is not self._proxy:
                return None
            self._cache[key] = bases
            self._cache.move_to_end(key)
            while len(self._cache) > _MEMO_SIZE:
                self._cache.popitem(last=False)
        return bases


class _RunSequences(SequenceProxy):
    """One run's view of a `SequenceProxy`: the proxy's answers, and this run's failures (RM404).

    Reads use the viewed proxy's memo and lock and respect a caller's own read methods. For a stock
    local FASTA the view also keeps the I/O reason with the failed interval. A key whose read came
    back `None` is not asked again by this run. For a stock
    `SequenceProxy`, whose reads go through its data proxy, a run that found none (offline, or
    `create_dataproxy` raised) asks for it no more and reads nothing more, so a failed build costs one
    attempt per run. (A REST seqrepo's data proxy is built without touching the network, so a service
    that is down is met read by read, once per distinct interval.) A subclass that reads its own way is
    held per key only, since its `proxy()` says nothing about whether its reads can answer, and its
    `proxy()` is asked again each time.

    Compared by identity, never by the dataclass fields it inherits and does not use.
    """

    __eq__ = object.__eq__
    __hash__ = object.__hash__

    def __init__(self, viewed: SequenceProxy) -> None:
        # Read with defaults: a caller's stand-in need not have run `SequenceProxy.__init__`.
        super().__init__(
            uri=getattr(viewed, "uri", DEFAULT_SEQREPO_URI), offline=getattr(viewed, "offline", False)
        )
        self._viewed = viewed
        self._stock_reader = getattr_static(viewed, "subsequence", None) is SequenceProxy.subsequence
        self._stock = getattr_static(viewed, "proxy", None) is SequenceProxy.proxy and self._stock_reader
        self._no_data_proxy = False
        self._unread: dict[tuple[str, int, int], str | None] = {}
        self._refused: dict[tuple[str, int, int], str] = {}

    def __repr__(self) -> str:
        return f"_RunSequences({self._viewed!r})"

    def proxy(self) -> SequenceReference | None:
        if self._no_data_proxy:
            return None
        built = self._viewed.proxy()
        self._no_data_proxy = built is None and self._stock
        return built

    def _read_interval(self, accession: str, start: int, end: int) -> str | None:
        key = (accession, start, end)
        if key in self._refused:
            raise _UnreadableStoredInterval(self._refused[key])
        if key in self._unread or (self._stock and self._no_data_proxy):
            return None
        reason = None
        try:
            if self.local_fasta and self._stock:
                bases, reason = self._viewed._local_subsequence(accession, start, end)
            else:
                read = self._viewed._read_interval if self._stock_reader else self._viewed.subsequence
                bases = _complete_bases(accession, start, end, read(accession, start, end))
        except _UnreadableStoredInterval as exc:
            self._refused[key] = str(exc)
            raise
        if bases is not None:
            return bases
        # A stock proxy holding no data proxy after a failed read found none: offline, or the build
        # failed. Read off its field rather than asked again, which would be a second build attempt.
        if self._stock and not self.local_fasta and self._viewed._proxy is None:
            self._no_data_proxy = True
        else:
            self._unread[key] = reason
        return None

    def local_read_problem(self, chrom: str, build: str, interval: tuple[int, int] | None = None) -> str:
        if interval is not None and refget_supports_build(build):
            accession = refget_accession(chrom, build)
            if accession and (reason := self._unread.get((accession, *interval))):
                return reason
        return super().local_read_problem(chrom, build, interval)


def held_by_one_run(sequences: SequenceProxy, *, offline: bool = False) -> SequenceProxy:
    """Return a view that holds failed sequence reads for one run and shares successful reads.

    Pass the same view to every reader in the run. Wrapping it again reuses it unless an offline
    run needs its own view of an online source.
    """
    if offline and not getattr(sequences, "offline", False):
        # An online FASTA proxy reads unbound contigs from seqrepo (RM504); an offline run reads the file only.
        # Its memo can already hold seqrepo bases, so give this run a fresh reader and keep the original online.
        uri = sequences.uri if getattr(sequences, "local_fasta", False) else DEFAULT_SEQREPO_URI
        sequences = SequenceProxy(uri=uri, offline=True)
    return sequences if isinstance(sequences, _RunSequences) else _RunSequences(sequences)


#: How far left `_left_align` reads before it withholds. A shift longer than this is a repeat longer
#: than this, which is rare enough that withholding it costs less than an unbounded read.
_LEFT_ALIGN_WINDOW = 1024


def _left_align(
    chrom: str,
    pos: int,
    ref: str,
    alt: str,
    read_window: Callable[[str, int, int], str | None],
) -> tuple[str, int, str, str] | None:
    """An anchored indel → its leftmost VCF spelling, or `None` when the reference cannot be read (RM273).

    Prefix-anchoring at a registry's interbase point is not left-alignment: HGVS places an event at
    its 3′-most position inside a repeat, so `rs72613567` anchors as `4:87310241 A>AA` where VCF's
    spelling is `87310240 T>TA`. This is the standard normalization: drop a shared last base, and when
    a side empties, prefix the base before it and step left; then drop shared leading bases while both
    sides keep two. `read_window(chrom, start, end)` returns the 1-based inclusive reference bases,
    read once over REF and up to `_LEFT_ALIGN_WINDOW` preceding bases. An incomplete read withholds.
    """
    # Include the REF itself. A valid upstream flank alone cannot establish that the
    # anchor exists, or that a deletion anchored on the last base fits on this contig.
    first = max(1, pos - _LEFT_ALIGN_WINDOW)
    last = pos + len(ref) - 1
    window = _read_exact_window(read_window, chrom, first, last)
    if window is None:
        return None
    ref, alt = ref.upper(), alt.upper()
    while True:
        if ref and alt and ref[-1] == alt[-1]:
            ref, alt = ref[:-1], alt[:-1]
        elif not ref or not alt:
            if pos <= first:
                return None
            pos -= 1
            base = window[pos - first].upper()
            ref, alt = base + ref, base + alt
        else:
            break
    while len(ref) > 1 and len(alt) > 1 and ref[0] == alt[0]:
        ref, alt, pos = ref[1:], alt[1:], pos + 1
    return chrom, pos, ref, alt


def _grch38_window(
    subsequence: Callable[[str, int, int], str | None],
) -> Callable[[str, int, int], str | None]:
    """GRCh38 reference bases over 1-based `[start, end]`, or `None` (offline, unreachable, off-table).

    Here rather than in `enrich` since RM518: the clinical-assertion pass reads the same window to find
    the spelling ClinVar files a right-shifted indel under, and one way to read it keeps the two passes
    asking the same question.
    """

    def read_window(chrom: str, start: int, end: int) -> str | None:
        accession = refget_accession(chrom)
        if accession is None or start < 1 or end < start:
            return None
        return subsequence(accession, start - 1, end)

    return read_window


def left_normalize(
    chrom: str,
    pos: int,
    ref: str,
    alt: str,
    read_window: Callable[[str, int, int], str | None] | None,
) -> tuple[str, int, str, str] | None:
    """One ALT → its leftmost parsimonious VCF spelling, or `None` when this run cannot decide it (RM270).

    The spelling a caller writes after `bcftools norm -m -any`, so an exact `(chrom, pos, ref, alt)`
    join meets it. A substitution or MNV has one spelling once its shared flank is trimmed, so it needs
    no reference read and is decided offline. An insertion or deletion can slide inside a repeat, so it
    goes through `_left_align`, the one normalizer RM267's comparison also uses
    (`@one-normalizer-two-spellings`); with no `read_window`, or an unreadable one, it is `None`. A
    non-nucleotide allele (symbolic, `.`, `*`, an `N`) names no spelling to align, and an ALT equal to
    its REF names no event: both are `None`, never a guess.
    """
    ref, alt = ref.upper(), alt.upper()
    if not ref or not alt or ref == alt or not _ACGT.issuperset(ref) or not _ACGT.issuperset(alt):
        return None
    if len(ref) == len(alt):
        return (chrom, *trim_allele(pos, ref, alt))
    if read_window is None:
        return None
    return _left_align(chrom, pos, ref, alt, read_window)


class ResolvedLocus(TypedDict):
    """One mapping returned by a resolver, with nullable cells in resumed answers."""

    chrom: str | None
    start: int | None
    ref: NotRequired[str | None]
    alts: NotRequired[str | None]


def per_alt_loci(alleles: Iterable[tuple[str, int, str, str]]) -> list[ResolvedLocus]:
    """Alleles `(chrom, start, ref, alt)` → loci, each ALT in its own spelling (`trim_allele`) (RM381).

    The one way a reader turns a source's rows into the locus dicts the chain passes on. ALTs whose
    trimmed `(chrom, start, ref)` agree share a locus, their `alts` comma-joined, sorted and deduplicated;
    ALTs that trim to different refs are different loci, the split a caller's `bcftools norm -m -any`
    makes. Loci come back sorted by `(chrom, start, ref)` (P7). So the split repo's
    `16:23635706 GTT>G / GTT>GT / GTT>GTTT` is three loci, `G>GT`, `GT>G` and `GTT>G`, and never the
    padded `GTT>G,GT,GTTT`, in which a genotype would be read in a frame no caller writes.
    """
    grouped: dict[tuple[str, int, str], set[str]] = {}
    for chrom, start, ref, alt in alleles:
        pos, tref, talt = trim_allele(start, ref, alt)
        grouped.setdefault((chrom, pos, tref), set()).add(talt)
    return [
        {"chrom": chrom, "start": pos, "ref": ref, "alts": ",".join(sorted(alts))}
        for (chrom, pos, ref), alts in sorted(grouped.items())
    ]


@dataclass(frozen=True)
class SpellingVerdict:
    """Whether a recorded spelling is the left-aligned one, per `ResolutionRow.left_aligned` (RM270).

    `verdict` is Kleene over the ALTs: `False` when any ALT has another leftmost spelling, else `None`
    when any could not be decided, else `True`. `normalized` is the leftmost spelling of each ALT the
    run decided, in ALT order, `None` where it could not.
    """

    verdict: bool | None
    normalized: tuple[tuple[str, int, str, str] | None, ...]


def spelling_verdict(
    chrom: str | None,
    start: int | None,
    ref: str | None,
    alts: str | None,
    read_window: Callable[[str, int, int], str | None] | None,
) -> SpellingVerdict:
    """Check a recorded locus against its left-aligned spelling, ALT by ALT, and never rewrite it.

    A multi-allelic cell is judged per ALT, as a caller splitting it would read it: `CAG>C,CAGAG` is
    the jointly trimmed spelling of a deletion and an insertion, and its second ALT taken alone is
    `C>CAG`, so the cell reads `False`. A locus with no coordinate or no ALT has nothing to judge.
    """
    members = [a.strip() for a in alts.split(",")] if alts else []
    if chrom is None or start is None or not ref or not members:
        return SpellingVerdict(None, ())
    normalized = tuple(
        left_normalize(chrom, start, ref, alt, read_window) if alt else None for alt in members
    )
    if any(
        n is not None and n != (chrom, start, ref.upper(), alt.upper())
        for n, alt in zip(normalized, members, strict=True)
    ):
        return SpellingVerdict(False, normalized)
    return SpellingVerdict(None if None in normalized else True, normalized)


def _spelled(chrom: object, start: object, ref: object, alts: object) -> str:
    return f"{chrom}:{start} {ref}>{alts}"


@dataclass
class SpellingCheck:
    """What RM270's spelling pass did in one `enrich` run — never an empty list read as a pass.

    * `respelled` — `"<rsid> <as the link gave it> → <as written>"`, one per locus this run filled and
      wrote in another spelling than its link's. A fill is outside `content_signature`
      (`@rm43-positional-fill`), so writing it left-aligned is legal; it reaches a recorded table only
      on `--rederive` (`@sidecar-authoritative`).
    * `findings` — `"<variant_key>: <authored> → <left-aligned>"`, one per authored coordinate whose
      leftmost spelling differs. Reported, never rewritten (`@enrichment-is-validation`): the cell is
      the row's identity, and the row's `vrs_id` is what joins it to a caller's spelling.
    * `checked` — authored coordinates judged either way, the findings' denominator.
    * `unknown` — authored coordinates no verdict was reached for (an indel with no reference read, a
      non-nucleotide allele), counted apart so an offline run never reads as a clean bill.
    """

    respelled: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    checked: int = 0
    unknown: int = 0

    def judge(self, key: str, chrom: str, start: int, ref: str, alts: str, verdict: SpellingVerdict) -> None:
        """Count one authored coordinate and, when it is not left-aligned, name its leftmost spelling."""
        if verdict.verdict is None:
            self.unknown += 1
            return
        self.checked += 1
        if verdict.verdict is False:
            normalized = [
                _spelled(n[0], n[1], n[2], n[3]) if n is not None else f"{alt} undecided"
                for n, alt in zip(verdict.normalized, alts.split(","), strict=True)
            ]
            self.findings.append(f"{key}: {_spelled(chrom, start, ref, alts)} → {', '.join(normalized)}")


@dataclass(frozen=True)
class NormalizedLocus:
    """A filled locus in its left-aligned spelling (`normalize_locus`).

    * `loci` — one or more loci, each in the leftmost parsimonious spelling of the ALTs it holds; the
      locus unchanged when `aligned` is `None`.
    * `aligned` — `True` when every ALT was decided (so every piece is left-aligned), `None` when any
      could not be, in which case nothing was respelled.
    * `piece_of` — for each ALT of the source locus, in its order, the index into `loci` it landed in.
    """

    loci: list[ResolvedLocus]
    aligned: bool | None
    piece_of: tuple[int, ...]


def normalize_locus(
    locus: ResolvedLocus,
    read_window: Callable[[str, int, int], str | None] | None,
) -> NormalizedLocus:
    """Left-normalize a locus the enricher fills (RM270).

    Each ALT takes its leftmost parsimonious spelling (`left_normalize`); ALTs that land on one
    `(start, ref)` stay one locus, in their recorded order, and ALTs that land on two become two loci,
    the split a caller's `bcftools norm -m -any` makes. Ensembl's `X:634690 AGAG>AG,AGAGAG` (SHOX) is a
    2 bp deletion and a duplication that a caller writes `X:634689 CAG>C` and `X:634689 C>CAG`: two
    references, so two loci. A spelling no ALT changes comes back as it was.

    **Whole or not at all.** When any ALT cannot be decided (no reference read, a non-nucleotide
    allele) the locus comes back unchanged with `None`: half a respelling would put two conventions in
    one cell. Every other key of the locus is carried onto each piece.
    """
    chrom, start, ref = locus.get("chrom"), locus.get("start"), locus.get("ref")
    members = [a.strip() for a in str(locus.get("alts") or "").split(",")]
    unchanged = NormalizedLocus([{**locus}], None, tuple(0 for _ in members))
    if chrom is None or start is None or not ref or not all(members):
        return unchanged
    normalized = [left_normalize(str(chrom), int(start), str(ref), alt, read_window) for alt in members]
    groups: dict[tuple[int, str], list[str]] = {}
    piece_of: list[int] = []
    for piece in normalized:
        if piece is None:
            return unchanged
        _chrom, pos, nref, nalt = piece
        if (pos, nref) not in groups:
            groups[(pos, nref)] = []
        groups[(pos, nref)].append(nalt)
        piece_of.append(list(groups).index((pos, nref)))
    loci: list[ResolvedLocus] = [
        {**locus, "start": pos, "ref": nref, "alts": ",".join(alts)} for (pos, nref), alts in groups.items()
    ]
    return NormalizedLocus(loci, True, tuple(piece_of))


def indel_spellings(
    chrom: str,
    pos: int,
    ref: str,
    alt: str,
    read_window: Callable[[str, int, int], str | None],
) -> list[tuple[str, int, str, str]] | None:
    """Every anchored VCF spelling of one pure indel inside its repeat, leftmost first, or `None`.

    Left-align, then slide the event right one base at a time while the reference allows it: a
    deletion of `P` over `[pos+1, pos+n]` also reads as a deletion one base right when the base after
    it equals `P[0]`, and its payload rotates to `P[1:] + base`; an insertion slides the same way
    against the bases after its anchor. Each slide's new anchor base is that next base, so the spelling
    one step right is `base + payload` against `base`. `None` for anything that is not a single-anchored
    insertion or deletion, for an unreadable reference, and for a repeat longer than the window, which
    is withheld rather than truncated (RM274, RM375: the payloads and the anchors are one walk).
    """
    left = _left_align(chrom, pos, ref, alt, read_window)
    if left is None:
        return None
    _, pos, ref, alt = left
    if len(ref) == len(alt) or min(len(ref), len(alt)) != 1 or ref[0] != alt[0]:
        return None
    deletion = len(ref) > len(alt)
    payload = (ref if deletion else alt)[1:]
    first = pos + 1 + (len(payload) if deletion else 0)
    window = _read_exact_window(read_window, chrom, first, first + _LEFT_ALIGN_WINDOW - 1)
    if window is None:
        return None
    seen = [(chrom, pos, ref, alt)]
    for base in window.upper():
        if base != payload[0]:
            return seen
        payload = payload[1:] + base
        pos += 1
        seen.append((chrom, pos, base + payload, base) if deletion else (chrom, pos, base, base + payload))
    return None


_Allele = tuple[str, int, str, str]
_WindowReader = Callable[[str, int, int], str | None]


def _deletion_spelling(
    chrom: str, start: int, length: int, read_window: _WindowReader
) -> tuple[tuple[str, str] | None, bool]:
    """A precise symbolic deletion's (REF, ALT), and whether the reference was read for it.

    REF includes the VCF padding base before the deleted interval. The second member is three-valued
    with the first: a spelling (read), `None` and read (the interval lies outside a contig of known
    length, or the reference holds a base other than ACGT there: the reference answered, and it
    spells no deletion), or `None` and not read (an unknown contig, or no complete window).
    """
    end = start + length
    if start < 1 or length < 1:
        return None, True
    limit = contig_length(chrom)
    if limit is None:
        return None, False
    if end > limit:
        return None, True
    bases = _read_exact_window(read_window, chrom, start, end)
    if not bases:
        return None, False
    if not _ACGT.issuperset(bases.upper()):
        return None, True
    bases = bases.upper()
    return (bases, bases[0]), True


def _indel_payload(locus: _Allele) -> str | None:
    """Signed payload of a pure indel, including one padded to a multiallelic site."""
    _, pos, ref, alt = locus
    if len(ref) == len(alt) or not _ACGT.issuperset((ref + alt).upper()):
        return None
    _, ref, alt = trim_allele(pos, ref, alt)
    shorter, longer = sorted((ref, alt), key=len)
    if len(shorter) != 1:
        return None
    if longer.startswith(shorter):
        payload = longer[1:]
    elif longer.endswith(shorter):
        payload = longer[:-1]
    else:
        return None
    return ("-" if len(ref) > len(alt) else "+") + payload


def _event_spellings(locus: _Allele, read_window: _WindowReader | None) -> tuple[list[_Allele], str | None]:
    """Lookup keys and the reason a miss would be inconclusive. Always include the input key."""
    if _indel_payload(locus) is None:
        return [locus], None

    unreadable = "no complete reference window was readable"
    if read_window is None:
        return [locus], unreadable
    reason = "the repeat extended beyond the reference window"

    def read(chrom: str, start: int, end: int) -> str | None:
        nonlocal reason
        bases = read_window(chrom, start, end)
        if bases is None or len(bases) != end - start + 1:
            reason = unreadable
        return bases

    spellings = indel_spellings(*locus, read)
    if spellings is None:
        return [locus], reason
    return list(dict.fromkeys([*spellings, locus])), None


def _indel_payloads(
    chrom: str,
    pos: int,
    ref: str,
    alt: str,
    read_window: Callable[[str, int, int], str | None],
) -> frozenset[str] | None:
    """Every payload one pure indel can be spelled with inside its repeat, or `None` (RM274).

    `AGAG>AG` in an `AGAGAG` run is `{AG, GA}`: the payload of each spelling `indel_spellings` walks.
    """
    spellings = indel_spellings(chrom, pos, ref, alt, read_window)
    if spellings is None:
        return None
    return frozenset((r if len(r) > len(a) else a)[1:] for _c, _p, r, a in spellings)


@dataclass
class RefMismatch:
    """One row whose authored reference allele disagrees with the reference sequence.

    A mismatch has two quite different causes, and the finding names which one it found. Either the
    `ref` cell is wrong at a position that is right, or — the case that actually shows up in the wild
    — the *position* is wrong and `ref` was correct all along for the variant the author meant. The
    second is what a `pos - 1` conversion produces, and reporting it as a bad `ref` sends the author
    to the wrong column while leaving them to wonder why their coordinate "validated" against dbSNP.
    """

    variant_key: str
    chrom: str
    start: int
    claimed: str
    actual: str
    genome_build: str = "GRCh38"
    #: Offset, in bases, at which the authored `ref` *is* the reference sequence — `+1` means the
    #: variant sits one base to the right of the authored `start`, which is what subtracting one from
    #: a VCF position produces. `None` when no neighbour explains it: unknown, so nothing is claimed.
    shift: int | None = None

    @property
    def distorts_the_allele_id(self) -> bool:
        """Whether the mismatch also makes the minted VRS id describe a **different allele**.

        Three cases, and the middle one is why this is not simply a length test:

        - **A single-base claim at a position that is right: no.** The interval is one base wide
          whichever base the author thought was there, so the minted id is the true allele at that
          position — correct, despite the row being wrong. Only this check can surface it.
        - **A shifted coordinate: yes, whatever the length.** The id is minted at the authored
          position, so a shift means it addresses a base the author never meant. The id is still a
          correct digest of what it was given, which is exactly why nothing downstream can catch it:
          the compiler's VRS pass recomputes the same wrong id and reports it *verified*.
        - **A longer claim: yes.** The claimed length *sets the interval*, so a wrong `ref` means the
          allele spans the wrong bases and names an event the author did not intend.
        """
        return self.shift is not None or len(self.claimed) != 1

    @property
    def diagnosis(self) -> str:
        """The cause, as far as it was established — the grouping key for a run's summary."""
        if self.shift is not None:
            direction = "right" if self.shift > 0 else "left"
            return (
                f"coordinate shifted {abs(self.shift)} base to the {direction}: `start` is the "
                f"1-based VCF position and must not be converted"
            )
        if len(self.claimed) != 1:
            return "multi-base ref disagrees, so the allele spans the wrong bases"
        return "single-base ref disagrees at a position nothing else contradicts"

    def __str__(self) -> str:
        if self.shift is not None:
            return (
                f"{self.variant_key}: {self.genome_build} {self.chrom}:{self.start} is "
                f"{self.actual!r}, but the authored ref {self.claimed!r} is the base at "
                f"{self.chrom}:{self.start + self.shift} — the coordinate is off by {self.shift}, "
                f"not the ref. Any allele id minted for this row names the wrong position"
            )
        consequence = (
            "the minted allele id therefore describes a DIFFERENT allele"
            if self.distorts_the_allele_id
            else "the minted allele id is still the true allele at this position"
        )
        return (
            f"{self.variant_key}: authored ref {self.claimed!r} disagrees with {self.genome_build} "
            f"{self.chrom}:{self.start}, which is {self.actual!r} — {consequence}"
        )


def summarize_ref_mismatches(mismatches: Sequence[RefMismatch], *, examples: int = 3) -> list[str]:
    """Group findings by cause: one line per diagnosis with a count and a few named rows.

    A systematic mistake produces one finding per row — 56 lines for a 69-variant module, ~2,400 for a
    large panel — and a wall that long buries every other thing the run reported. Grouping by *reason*
    rather than by row is what makes the shared cause visible, which is the whole point: 2,400 rows
    disagreeing on `ref` reads as hopeless, while "2,400 rows are shifted one base right" is a
    one-line fix.
    """
    grouped: dict[str, list[RefMismatch]] = {}
    for mismatch in mismatches:
        grouped.setdefault(mismatch.diagnosis, []).append(mismatch)
    lines: list[str] = []
    for diagnosis, found in grouped.items():
        named = ", ".join(m.variant_key for m in found[:examples])
        more = f", and {len(found) - examples} more" if len(found) > examples else ""
        lines.append(f"{len(found)} row(s) — {diagnosis} ({named}{more})")
    return lines


@dataclass(frozen=True)
class RefCheck:
    """What the reference-allele check did, not just what it found (RM45).

    The mismatches alone answer one of the two questions a reader has, and the run used to discard the
    other: this function returns `[]` for *no row disagreed*, for *there was no sequence access*, and
    for *every row was a symbolic allele nothing could be compared*, and those are three different
    statements about a module. `subjects` is what was actually read and compared, and `not_checked`
    carries a `VALID_VERIFICATION_SKIPS` key when the whole pass could not run. Same shape, same
    argument, as `EnrichmentResult.clin_sig_not_checked` — extended here because `verification.json`
    publishes it, and publishing an empty finding list with no denominator is what RM45 exists to stop.
    """

    mismatches: list[RefMismatch]
    subjects: int = 0
    not_checked: str | None = None
    #: Comparable rows whose reference read failed (RM361): never in `subjects`, and when every one
    #: failed the whole check is `unreachable` rather than a clean pass over nothing.
    unread: int = 0
    source: str = "seqrepo"
    unread_reasons: tuple[str, ...] = ()
    #: One key per located row without a ref, including repeated keys. No read was attempted.
    missing_ref_keys: tuple[str, ...] = ()

    @property
    def missing_ref_count(self) -> int:
        """How many resolved rows stated no reference base, before capping the examples."""
        return len(self.missing_ref_keys)


def verify_reference_alleles(
    rows: list[ResolutionRow],
    *,
    sequences: SequenceProxy | None = None,
    offline: bool = False,
) -> RefCheck:
    """Compare each row's authored `ref` against the reference sequence. Returns the disagreements.

    Skipped (an empty `RefCheck` carrying its reason) when there is no sequence access — offline, or
    an unreachable service. A check that cannot run is not a check that passed, but it is also not a
    failure: the rest of the enrichment is unaffected, and the run says it was skipped.

    Rows without a coordinate, and rows whose `ref` is not plain ACGT (a symbolic or structural allele,
    RM5), are not checked — there is nothing to compare, and inventing a verdict would be worse than
    abstaining. Nor is a row whose read came back empty: the service answered nothing about that
    locus, so it is outside `subjects` rather than inside it with a clean bill. Reads are deduplicated
    through `SequenceProxy`'s cache, so a module asking about one locus repeatedly costs one round trip.

    **A build with no refget table stops the whole pass, and says `unsupported`.** Every row of a
    `genome_build: GRCh37` module raises `UnsupportedBuildError` at `refget_accession`, and that used
    to be caught per row and `continue`d — a skip indistinguishable from "this row had no coordinate",
    leaving `not_checked` at `None` and the pass reporting as having *run* over zero subjects. The
    attestation then published `reference_allele: subjects 0, findings 0, skipped null` for a module
    nothing was compared on, and `genome_build_agreement` took its clean branch and stated *"no
    authored ref disagreed with the reference"* about a comparison that never happened — the exact
    self-contradiction `_verification_records` guards two of the three routes to. This is the third
    route, and `VALID_VERIFICATION_SKIPS` already named it: `unsupported`, "this tier cannot put the
    question for these rows (e.g. an unbuilt assembly)", which until now nothing emitted.

    Decided from the module's build rather than by counting per-row failures, because the two are
    different situations: an **off-assembly contig** on GRCh38 (`refget_accession` returns `None`) is
    one row this tier has no sequence for and belongs outside `subjects` exactly as it is today, while
    an unbuilt *assembly* means the question cannot be put for any row in the module.
    """
    sequences = held_by_one_run(sequences or SequenceProxy(offline=offline), offline=offline)
    usable = {id(r) for r in _source_loci(rows, "GRCh38", pass_name="Reference-allele check")}
    # This gap is knowable even when the sequence service is not. Count rows in input order,
    # keeping a symbolic claim separate from an absent one.
    missing = tuple(
        row.variant_key for row in rows if row.chrom is not None and row.start is not None and not row.ref
    )
    builds = {row.genome_build for row in rows if row.genome_build}
    if builds and all(not refget_supports_build(build) for build in builds):
        logger.info(
            "Reference-allele check skipped: no refget table for build(s) %s.",
            ", ".join(sorted(builds)),
        )
        unsupported_reasons = (
            {sequences.local_read_problem(row.chrom, row.genome_build) for row in rows if row.chrom}
            if sequences.local_fasta
            else set()
        )
        return RefCheck(
            [],
            0,
            "unsupported",
            source=sequences.source,
            unread_reasons=tuple(sorted(unsupported_reasons)),
            missing_ref_keys=missing,
        )
    if missing and not any(row.chrom is not None and row.start is not None and row.ref for row in rows):
        return RefCheck([], 0, "nothing_to_check", source=sequences.source, missing_ref_keys=missing)
    if not sequences.local_fasta and sequences.proxy() is None:
        logger.info("Reference-allele check skipped: no sequence access this run.")
        # `offline` is a choice and `unreachable` is a failure, and only the second is worth a re-run.
        # Read off the proxy rather than the argument, so an injected offline proxy is described by
        # what it is instead of by what this call happened to be passed.
        return RefCheck(
            [], 0, "offline" if (sequences.offline or offline) else "unreachable", missing_ref_keys=missing
        )

    mismatches: list[RefMismatch] = []
    subjects = 0
    unread = 0
    reasons: set[str] = set()
    # What answered the reads compared (RM504): `fasta`, `seqrepo`, or both when an online FASTA handed
    # the contigs it does not bind to seqrepo. Nothing answered keeps the proxy's own name.
    answering: dict[str, str] = {}
    for row in rows:
        if row.chrom is None or row.start is None or not row.ref:
            continue
        claimed = row.ref.strip().upper()
        if not claimed or not set(claimed) <= _ACGT:
            continue
        try:
            accession = refget_accession(row.chrom, row.genome_build) if id(row) in usable else None
        except UnsupportedBuildError:
            accession = None
        if accession is None:
            if sequences.local_fasta:
                unread += 1
                reasons.add(sequences.local_read_problem(row.chrom, row.genome_build))
            continue
        actual, shift = _read_with_neighbours(
            sequences.subsequence, accession, row.start, len(claimed), claimed
        )
        if actual is None or len(actual) != len(claimed):
            unread += 1
            if sequences.local_fasta:
                interval = (row.start - 1, row.start - 1 + len(claimed))
                reasons.add(sequences.local_read_problem(row.chrom, row.genome_build, interval))
            continue
        subjects += 1
        if accession not in answering:
            answering[accession] = sequences.answering_source(accession)
        if actual == claimed:
            continue
        mismatches.append(
            RefMismatch(
                variant_key=row.variant_key,
                chrom=row.chrom,
                start=row.start,
                claimed=claimed,
                actual=actual,
                genome_build=row.genome_build,
                shift=shift,
            )
        )
    # Rows were there to compare and no read came back: a check that could not run (RM361), never
    # `ran(subjects=0)` and a build diagnosis saying no authored ref disagreed.
    not_checked = "unreachable" if unread and not subjects else None
    source = "+".join(sorted(set(answering.values()))) or sequences.source
    return RefCheck(
        mismatches,
        subjects,
        not_checked=not_checked,
        unread=unread,
        source=source,
        unread_reasons=tuple(sorted(reasons)),
        missing_ref_keys=missing,
    )


def _read_with_neighbours(
    subsequence: Callable[[str, int, int], str | None], accession: str, start: int, width: int, claimed: str
) -> tuple[str | None, int | None]:
    """The bases at `start`, plus which neighbouring offset (if any) carries `claimed` instead.

    One read, not three. The window spans one base either side of the claimed span, so establishing
    the shift costs the same round trip as not establishing it — which matters, because the rows that
    need the diagnosis are exactly the ones that come in thousands.

    The shift is returned only when **exactly one** neighbour matches. A homopolymer matches on both
    sides and settles nothing, so it reports `None` and the finding says only that the ref disagrees:
    an ambiguous direction is an unknown, and this codebase withholds rather than picks.
    """
    left_edge = start - 2  # interbase index of the base one to the LEFT of the claimed span
    if left_edge < 0:
        # At the very start of a contig there is no left neighbour; ask the plain question.
        actual = subsequence(accession, start - 1, start - 1 + width)
        after = subsequence(accession, start, start + width)
        return actual, (1 if after == claimed and actual != claimed else None)

    window = subsequence(accession, left_edge, start + width)
    if window is None or len(window) < width + 2:
        # A short window means a contig edge on the right; fall back to the unadorned comparison
        # rather than slicing a string that does not hold what the offsets assume.
        return subsequence(accession, start - 1, start - 1 + width), None

    actual = window[1 : 1 + width]
    before, after = window[0:width], window[2 : 2 + width]
    if actual == claimed:
        return actual, None
    candidates = [offset for offset, bases in ((-1, before), (1, after)) if bases == claimed]
    return actual, candidates[0] if len(candidates) == 1 else None
