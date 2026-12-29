"""The GWAS Catalog's harmonised summary statistics: one study's tests of the module's variants (0.14, RM609).

Fills `gwas_summary_stats.csv`, one row per (study, module variant, allele pair), for the studies an
author names with `--study`. A row may state a null result. A curated association exists only for a
significant one, so this is the only table here that can say *tested, and nothing was found*. The pass
never fills `standard_error` on `gwas_effects.csv` (PROPOSAL_0_14_PT2 § 3, refused): the two tables stay
apart and a consumer joins them.

**What the probe of 2026-12-24 measured, and what the pass does with it.**

* **Two layouts.** GWAS-SSF v1.0 (`chromosome`, `base_pair_location`, `effect_allele`, `other_allele`,
  `beta`, `standard_error`, `effect_allele_frequency`, `p_value`, `rsid`, `hm_code`, sometimes
  `odds_ratio` and more) is named `<accession>.h.tsv.gz`, bgzipped and sorted, with a tabix index beside
  it. The legacy harmonised layout (GCST006696, GCST003044) is named `<pmid>-<accession>-<efo>.h.tsv.gz`,
  is plain single-member gzip, unsorted, and has no index. Its `hm_*` columns are the harmonised ones;
  the unprefixed `beta`, `effect_allele`, `effect_allele_frequency` beside them are the submitted values
  in the submitter's orientation, often the opposite one. So the legacy reader takes position, alleles,
  beta, odds ratio and frequency from `hm_*`, and the standard error and p-value, which an orientation
  does not change, from the unprefixed columns. The layout is read off the header, never off the YAML.
* **The file is found from the folder listing**, never from a naming convention, because the two
  layouts name it differently. No `.h.tsv.gz`, or more than one, is *could not be read*, never a pick.
* **Range reads, not a download.** For GCST90448601 (166 MB) the index was 1.4 MB and each variant one
  BGZF block of 64 KB: rs429358 (19:44908684) and rs4149056 (12:21178615) were found that way. The
  standard library reads both formats (`gzip`, `zlib`, `struct`), so there is no new dependency.
* **The index names contigs `1`..`22`** in all three studies read (GCST90448601, GCST90476442,
  GCST90019508). A sex chromosome is looked up under both spellings, `X` and `23` (`Y`/`24`,
  `MT`/`M`/`25`), so a contig absent from the index is a definite *not in the study*.
* **The FTP host refused one HTTPS connect in four** (5 of 20 on 2026-12-24, each in about 50 ms; the
  API host refused none of 10). Every request here gets `_ATTEMPTS` attempts, not three.
* **The licence is on the live study record** (`/gwas/rest/api/v2/studies/<accession>`,
  `terms_of_license`): a URL, either the CC0 deed (GCST90448601) or the EBI terms of use (GCST006696,
  GCST90476442, GCST003044), or the text "Please Refer to ReadMe File" on 11 studies, which is the
  unknown arm (`@no-named-licence`: it warns and never gates). A record that cannot be read withholds
  that study whole: no file byte is fetched, so its rows are never written under terms nobody read.

**Matching** is by GRCh38 position from `resolution.csv` (`module_resolution_rows`), then by the
allele pair, each side trimmed alone (`trim_allele`, as `per_alt_loci` trims): the study's other allele
as REF and its effect allele as ALT, and the reverse order only for a substitution, since swapping an
indel's alleles names the mirrored event (RM695). The stored row
keeps the file's effect and other allele and its `hm_code`; nothing is flipped to agree with a curated
row. For one study and one module variant there are four outcomes, kept apart: a row (a null result
included); the position present with other alleles (no row, reported apart); not in the study (no row,
and never "no effect"); the study could not be read (no row, reported as not asked, and `strict`
refuses).

**Species and assembly.** The files are human and GRCh38 only. A module stating another species is
refused before anything is read (`require_species`, `PASS_SPECIES`). A resolution row on another build
is skipped and counted as off-build, so a GRCh37 module asks nothing and says so: a GRCh37 coordinate is
a well-formed query that names a different variant here (the `assertions` and `opentargets` rule).
"""

import csv
import gzip
import inspect
import json
import logging
import math
import re
import struct
import threading
import zlib
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic

import httpx
from just_dna_compiler.compiler import load_csv_rows
from just_dna_format.alleles import trim_allele
from just_dna_format.gwas import GwasSummaryStatRow
from just_dna_format.keys import RowKey, cell_key, merge_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vocab import check_vocab, validate_allele
from pydantic import ValidationError
from tenacity import RetryCallState, retry

from just_dna_enricher._source_loci import _source_loci
from just_dna_enricher.enrich import EnrichmentError
from just_dna_enricher.enrich.subjects import module_resolution_rows
from just_dna_enricher.gwas import DEFAULT_GWAS_ENDPOINT, GWAS_SOURCE
from just_dna_enricher.licensing import (
    GWAS_CATALOG_TERMS,
    SourceTerms,
    _on_commit,
    overlaid_input_rows,
    record_table_sources,
    require_sources_file,
    sidecar_path,
)
from just_dna_enricher.net import (
    GONE,
    RETIRED,
    UNREACHABLE,
    EndpointRetired,
    PacingGate,
    UnexpectedJsonShape,
    _jittered_backoff,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    attempt_floor,
    could_not_ask_reason,
    is_transient_status,
    raise_if_retired,
    retry_if_transient,
)
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.verification import examples as _examples

#: This module's logger; every warning it emits is aggregated per reason.
logger = logging.getLogger(__name__)

#: The table this pass writes beside the spec.
SUMMARY_STATS_TABLE = "gwas_summary_stats.csv"
#: The assembly every harmonised file is on (each file's YAML says GRCh38, coordinate system 1-based).
SUMMARY_STATS_GENOME_BUILD = "GRCh38"
#: The ceiling on one streamed file, in MB of 1,000,000 bytes (PT2 § 8). Checked against the server's
#: `Content-Length` before the first byte of the body, and against the bytes read while streaming.
DEFAULT_MAX_STREAM_MB = 1000
#: Seconds for all study reads, including retries and resumed streams.
DEFAULT_RUN_SECONDS = 3600.0
#: Seconds for one study, starting with its live record.
DEFAULT_STUDY_SECONDS = 600.0
_COULD_NOT_ASK = frozenset({UNREACHABLE, RETIRED})
#: One reason per unread study. Only the result carries these, never a sidecar.
SUMMARY_STATS_UNREAD_REASONS: frozenset[str] = _COULD_NOT_ASK | frozenset(
    {"mismatch", "too_large", "not_published", "time_limit", "no_study", "refused"}
)
#: The licence layer of each study's row. `gwas_effect` rather than a new member: the statistics are
#: GWAS effect estimates from the same Catalog, a value the study publishes identically to everyone, and
#: a new closed member would make every older reader refuse a `sources.csv` it can otherwise read.
SUMMARY_STATS_LAYER = "gwas_effect"

#: Seconds between requests. Not a published limit: the Catalog's API publishes 15 a second and the FTP
#: host none; a study costs about six requests.
DEFAULT_REQUEST_INTERVAL = 0.5
#: Attempts per request. Measured, not chosen: the FTP host refused 5 of 20 HTTPS connects on
#: 2026-12-24, so three attempts would fail one study in sixty-four on connects alone.
_ATTEMPTS = 8
_TIMEOUT = 60.0
#: Bodies read whole, never streamed: a study record, a folder listing, and a tabix index (1.4 MB to
#: 1.5 MB measured). A larger one is not a file this pass knows.
_SMALL_BODY_LIMIT = 64 * 1_000_000
#: The largest BGZF block, and the header read: the header is the file's first line.
_BGZF_MAX_BLOCK = 65536
#: Bytes per range request on the indexed path: two of the largest blocks, so each holds a whole one.
_RANGE_STEP = 2 * _BGZF_MAX_BLOCK
_MB = 1_000_000

_FIELDNAMES: list[str] = list(GwasSummaryStatRow.model_fields)
_HARMONISED_SUFFIX = ".h.tsv.gz"
_INDEX_SUFFIX = ".tbi"
_HREF = re.compile(r'href="([^"?/][^"?]*)"')
_CONTENT_RANGE = re.compile(r"^bytes (\d+)-(\d+)/(\d+)$")
_TBI_MAGIC = b"TBI\x01"
#: What the harmonised files write for a value they do not have. An absence, never a value.
_NULLS = frozenset({"", "NA", "na", "NaN", "nan", "NULL", "null", "None", "."})
#: The licence URLs the Catalog's study records state, read 2026-12-24, scheme and trailing slash dropped.
_CC0_TERMS = frozenset({"creativecommons.org/publicdomain/zero/1.0"})
_EBI_TERMS = frozenset({"www.ebi.ac.uk/about/terms-of-use"})
#: Contig spellings a harmonised file may use for one chromosome.
_CONTIG_ALIASES = {"23": "X", "24": "Y", "25": "MT", "M": "MT"}


class SummaryStatsError(RuntimeError):
    """The summary-statistics pass, or its client, could not do what was asked.

    The pass's own type and the client's parent, so a caller catches one type. A study that could not
    be read is reported in `SummaryStatsResult.unread`, not raised, unless the run is `strict`.
    """


class SummaryStatsUnavailable(SummaryStatsError):
    """A Catalog or FTP request could not be answered: a transport failure, or a status after the
    retries, or a body that broke off. A re-run may succeed unless the host refused the request
    permanently or retired the endpoint."""


class SummaryStatsRetired(SummaryStatsUnavailable, EndpointRetired):
    """The host answered HTTP 410 Gone. The pass records it per study. Retirement of the study
    endpoint also leaves every later study unread, while a retired file affects only its study."""


class SummaryStatsMismatch(SummaryStatsError):
    """The host answered and the bytes are not what was asked for, in `ClinVarGkmMismatch`'s sense: a
    reply that is not the JSON a study record is, a truncated or misplaced range, a gzip or BGZF block
    that does not inflate, a tabix index that does not match its file, or a header neither layout
    names. The study is could-not-read."""

    def __init__(self, *args: object, _changed_while_read: bool = False) -> None:
        super().__init__(*args)
        self._changed_while_read = _changed_while_read


class SummaryStatsStreamRefused(SummaryStatsError):
    """A file with no index is larger than `--max-stream-mb`. Refused before the first byte of its body
    when the server states its size, and as soon as the limit is passed when it does not."""


class _TimeLimit(SummaryStatsError):
    """The caller stopped the read or its allowance expired. Neither is a transport failure."""


@dataclass(frozen=True)
class _Budget:
    """One absolute deadline across the study's requests. Direct client calls have no run deadline."""

    deadline: float = math.inf
    stop: threading.Event | None = None

    def interruption(self, now: float) -> str | None:
        if self.stop is not None and self.stop.is_set():
            return "stopped by the caller"
        return "time limit reached" if now >= self.deadline else None

    def remaining(self) -> float:
        now = monotonic()
        if (why := self.interruption(now)) is not None:
            raise _TimeLimit(why)
        return self.deadline - now

    def options(self, method: object) -> dict[str, "_Budget"]:
        """Keep 0.14 injected methods callable. Never retry a TypeError from inside a request."""
        self.remaining()
        if callable(method) and "_budget" in inspect.signature(method).parameters:
            return {"_budget": self}
        return {}

    def checked(self, pieces: Iterable[bytes]) -> Iterator[bytes]:
        """Check on both sides of a read, including the time spent processing the previous chunk."""
        self.remaining()
        for piece in pieces:
            self.remaining()
            yield piece
            self.remaining()
        self.remaining()


_BACKOFF = _jittered_backoff(base=0.5, cap=4.0)


def _retry_wait(retry_state: RetryCallState) -> float:
    """Never spend more than the remaining study budget sleeping before another attempt."""
    budget: _Budget = retry_state.kwargs["budget"]
    if budget.stop is not None:
        # Tenacity copies the retry controller per call. A stop during backoff wakes only this call.
        stop = budget.stop

        def wait_for_stop(seconds: float) -> None:
            stop.wait(seconds)

        retry_state.retry_object.sleep = wait_for_stop
    return min(budget.remaining(), _BACKOFF(retry_state))


def _check_response(response: httpx.Response, *, budget: _Budget) -> None:
    """Read only the error body a diagnosis quotes, checking the budget there too."""
    budget.remaining()
    if response.status_code == GONE and not response.is_stream_consumed:
        body = bytearray()
        for piece in budget.checked(response.iter_bytes()):
            body.extend(piece)
            if len(body) >= _SMALL_BODY_LIMIT:
                break
        # raise_if_retired reads the body from the status error's response.
        response = httpx.Response(GONE, request=response.request, content=bytes(body))
    if response.status_code >= 400:
        response.raise_for_status()


@dataclass(frozen=True)
class StudyRecord:
    """What the Catalog's live study record says about one study's summary statistics."""

    accession: str
    #: `terms_of_license` verbatim, or `None` when the record states none.
    terms_of_license: str | None
    #: The study's summary-statistics folder, or `None` when the record names none.
    folder: str | None


@dataclass(frozen=True)
class _Reply:
    status: int
    headers: httpx.Headers
    body: bytes


@dataclass
class SummaryStatsClient:
    """The Catalog's study records and the FTP host's files, paced and retried.

    `transport` is injectable so a test drives the real parsing against recorded bytes with no network.
    Every failure leaves as `SummaryStatsError` or a subclass: retry transport, 5xx and 429, then
    translate (`@client-exception-contract`).
    """

    endpoint: str = DEFAULT_GWAS_ENDPOINT
    timeout: float = _TIMEOUT
    gate: PacingGate = field(default_factory=lambda: PacingGate(DEFAULT_REQUEST_INTERVAL))
    transport: httpx.BaseTransport | None = None
    #: Body bytes received, so the run can say what it cost.
    bytes_read: int = field(default=0, init=False)
    _client: httpx.Client | None = field(default=None, init=False, repr=False)

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout, transport=self.transport)
        return self._client

    def close(self) -> None:
        """Release the transport. The pass closes only a client it built."""
        if self._client is not None:
            self._client.close()
            self._client = None

    def _send(self, url: str, headers: dict[str, str], *, budget: _Budget) -> httpx.Response:
        """Open one response. Follow redirects here so their requests share the same deadline."""
        client = self._http()
        request = client.build_request("GET", url, headers=headers)
        for _ in range(client.max_redirects + 1):
            budget.remaining()
            self.gate.wait()
            timeout = min(self.timeout, budget.remaining())
            request.extensions["timeout"] = httpx.Timeout(timeout).as_dict()
            response = client.send(request, stream=True, follow_redirects=False)
            try:
                _check_response(response, budget=budget)
            except BaseException:
                response.close()
                raise
            if response.next_request is None:
                return response
            request = response.next_request
            response.close()
        raise httpx.TooManyRedirects("Exceeded maximum allowed redirects.", request=request)

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(_ATTEMPTS),
        wait=_retry_wait,
        retry=retry_if_transient(),
        reraise=True,
    )
    def _fetch(
        self, url: str, *, byte_range: tuple[int, int] | None, limit: int, raw: bool, budget: _Budget
    ) -> _Reply:
        """One bounded request, body included, so a body that breaks off is retried like a refused connect.

        A range request answered 200 is returned with no body read: the server ignored the range, and
        the caller streams instead, under its own limit. `raw` asks for the stored bytes (no content
        coding, read undecoded), which a byte range and a gzip file both need.
        """
        headers = {"Accept-Encoding": "identity"} if raw else {}
        if byte_range:
            headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
        with closing(self._send(url, headers, budget=budget)) as response:
            if byte_range is not None and response.status_code != 206:
                return _Reply(response.status_code, response.headers, b"")
            stated = response.headers.get("Content-Length")
            if stated is not None and stated.isdigit() and int(stated) > limit:
                raise SummaryStatsMismatch(f"{url} states {int(stated):,} bytes, over {limit:,}")
            body = bytearray()
            for piece in budget.checked(_raw_pieces(response) if raw else response.iter_bytes()):
                body.extend(piece)
                if len(body) > limit:
                    raise SummaryStatsMismatch(f"{url} sent more than {limit:,} bytes")
        self.bytes_read += len(body)
        return _Reply(response.status_code, response.headers, bytes(body))

    @contextmanager
    def _translated(self, url: str) -> Iterator[None]:
        """Every way a request fails, spelled as this lane's types, after the retries are spent."""
        try:
            yield
        except httpx.HTTPStatusError as exc:
            raise_if_retired(exc, SummaryStatsRetired, "The GWAS Catalog")
            status = exc.response.status_code
            if status == 404:
                raise SummaryStatsError(f"the GWAS Catalog has nothing at {url} (HTTP 404)") from exc
            raise SummaryStatsUnavailable(f"the GWAS Catalog returned {status} for {url}") from exc
        except httpx.HTTPError as exc:
            raise SummaryStatsUnavailable(f"the GWAS Catalog request failed for {url}: {exc}") from exc
        except (ValueError, UnexpectedJsonShape) as exc:
            raise SummaryStatsMismatch(f"the GWAS Catalog's reply from {url} cannot be read: {exc}") from exc

    def study(self, accession: str, *, _budget: _Budget = _Budget()) -> StudyRecord:
        """The live study record: its licence and where its summary statistics are."""
        url = f"{self.endpoint}/studies/{accession}"
        with self._translated(url):
            reply = self._fetch(url, byte_range=None, limit=_SMALL_BODY_LIMIT, raw=False, budget=_budget)
            payload = _json_object(json.loads(reply.body), expected="a study record")
            stated = _json_text(payload.get("accession_id"), expected="accession_id")
            terms = _json_text(payload.get("terms_of_license"), expected="terms_of_license")
            folder = _json_text(payload.get("full_summary_stats"), expected="full_summary_stats")
        if stated is not None and stated.strip() != accession:
            raise SummaryStatsMismatch(f"the study record at {url} is for {stated!r}, not {accession}")
        return StudyRecord(
            accession=accession,
            terms_of_license=terms.strip() if terms and terms.strip() else None,
            folder=_https(folder.strip()) if folder and folder.strip() else None,
        )

    def harmonised_files(self, folder: str, *, _budget: _Budget = _Budget()) -> list[str] | None:
        """The file names in a study's `harmonised/` folder, or `None` when the folder is absent (404)."""
        url = f"{folder.rstrip('/')}/harmonised/"
        try:
            with self._translated(url):
                reply = self._fetch(url, byte_range=None, limit=_SMALL_BODY_LIMIT, raw=False, budget=_budget)
                listing = reply.body.decode("utf-8")
        except SummaryStatsError as exc:
            cause = exc.__cause__
            if isinstance(cause, httpx.HTTPStatusError) and cause.response.status_code == 404:
                return None
            raise
        return sorted({name for name in _HREF.findall(listing) if not name.startswith(("http:", "https:"))})

    def read_bytes(self, url: str, *, _budget: _Budget = _Budget()) -> bytes:
        """A small file whole (a tabix index)."""
        with self._translated(url):
            return self._fetch(url, byte_range=None, limit=_SMALL_BODY_LIMIT, raw=True, budget=_budget).body

    def read_range(
        self, url: str, start: int, end: int, *, _budget: _Budget = _Budget()
    ) -> tuple[bytes, int, str | None] | None:
        """Bytes `start..end` inclusive, the file's total size and its ETag; `None` when the server
        ignored the range (it answered 200), which the caller reads as a stream.

        A reply that names another range, or is shorter than the range it names, is could-not-read: a
        server is allowed to shorten a range only at the end of the file.
        """
        with self._translated(url):
            reply = self._fetch(url, byte_range=(start, end), limit=end - start + 1, raw=True, budget=_budget)
        if reply.status != 206:
            return None
        stated = _CONTENT_RANGE.match(reply.headers.get("Content-Range", "").strip())
        if stated is None:
            raise SummaryStatsMismatch(f"{url} answered a range with no readable Content-Range")
        first, last, total = (int(value) for value in stated.groups())
        if first != start or last > end or (last < end and last != total - 1):
            raise SummaryStatsMismatch(
                f"{url} answered bytes {first}-{last}/{total} to a request for {start}-{end}"
            )
        if len(reply.body) != last - first + 1:
            raise SummaryStatsMismatch(
                f"{url} sent {len(reply.body):,} bytes for the range {first}-{last}: truncated"
            )
        return reply.body, total, reply.headers.get("ETag")

    def iter_bytes(self, url: str, limit: int, *, _budget: _Budget = _Budget()) -> Iterator[bytes]:
        """A whole file as it arrives, never kept. Refuses a stated size over `limit` before the body.

        A body that breaks off is asked again from the byte it broke at (a range request), up to
        `_ATTEMPTS` times: on 2026-12-24 the FTP host closed a 6 MB stream after 2.6 MB. A host that will
        not resume at that byte leaves the file could-not-ask, never read short. Every other failure
        while streaming is translated like a failed request.
        """
        with self._translated(url):
            current = [self._open_stream(url, offset=0, budget=_budget)]
        try:
            with self._translated(url):
                yield from self._resumed(url, current, limit, budget=_budget)
        finally:
            current[0].close()

    def _resumed(
        self, url: str, current: list[httpx.Response], limit: int, *, budget: _Budget
    ) -> Iterator[bytes]:
        """The body of `current[0]`, reopened from the byte it broke at; the open response stays in `current`."""
        stated = current[0].headers.get("Content-Length")
        if stated is not None and stated.isdigit() and int(stated) > limit:
            raise SummaryStatsStreamRefused(
                f"{url} is {int(stated) / _MB:,.0f} MB with no index, over --max-stream-mb "
                f"({limit / _MB:,.0f} MB); nothing of it was read"
            )
        seen, broken = 0, 0
        while True:
            try:
                for piece in budget.checked(_raw_pieces(current[0])):
                    seen += len(piece)
                    self.bytes_read += len(piece)
                    if seen > limit:
                        raise SummaryStatsStreamRefused(
                            f"{url} passed --max-stream-mb ({limit / _MB:,.0f} MB) while streaming"
                        )
                    yield piece
                return
            except httpx.TransportError as exc:
                current[0].close()
                budget.remaining()
                broken += 1
                if broken >= _ATTEMPTS:
                    raise SummaryStatsUnavailable(
                        f"{url} broke off {broken} times; the last at byte {seen:,}: {exc}"
                    ) from exc
            current[0] = self._open_stream(url, offset=seen, budget=budget)
            resumed = _CONTENT_RANGE.match(current[0].headers.get("Content-Range", "").strip())
            if current[0].status_code != 206 or resumed is None or int(resumed.group(1)) != seen:
                raise SummaryStatsUnavailable(
                    f"{url} broke off at byte {seen:,} and the host would not resume it"
                )

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(_ATTEMPTS),
        wait=_retry_wait,
        retry=retry_if_transient(),
        reraise=True,
    )
    def _open_stream(self, url: str, *, offset: int, budget: _Budget) -> httpx.Response:
        """Open a streamed GET, from `offset` when it is not zero. Only the opening is retried here."""
        headers = {"Accept-Encoding": "identity"}
        if offset:
            headers["Range"] = f"bytes={offset}-"
        return self._send(url, headers, budget=budget)


def _raw_pieces(response: httpx.Response) -> Iterable[bytes]:
    """The stored bytes, undecoded. A response a transport handed over already read has only `content`."""
    return (response.content,) if response.is_stream_consumed else response.iter_raw()


def _https(url: str) -> str:
    """The record's folder is `http://`; the same host serves it over HTTPS."""
    return "https://" + url.removeprefix("http://") if url.startswith("http://") else url


# ── the tabix index and BGZF blocks ─────────────────────────────────────────────────────────────


def _reg2bins(beg: int, end: int) -> list[int]:
    """The UCSC bins overlapping the 0-based half-open `[beg, end)`, as tabix numbers them."""
    end -= 1
    bins = [0]
    for shift, offset in ((26, 1), (23, 9), (20, 73), (17, 585), (14, 4681)):
        bins.extend(range(offset + (beg >> shift), offset + (end >> shift) + 1))
    return bins


def canonical_contig(name: str) -> str:
    """One spelling per chromosome: no `chr` prefix, upper case, `23`/`24`/`25`/`M` as `X`/`Y`/`MT`."""
    value = name.strip().upper().removeprefix("CHR")
    return _CONTIG_ALIASES.get(value, value)


@dataclass(frozen=True)
class TabixIndex:
    """A parsed `.tbi`: contig names, and per contig the binning and linear indexes of virtual offsets."""

    names: tuple[str, ...]
    bins: tuple[dict[int, tuple[tuple[int, int], ...]], ...]
    linear: tuple[tuple[int, ...], ...]

    @classmethod
    def parse(cls, data: bytes) -> "TabixIndex":
        """Read a tabix index, or raise `SummaryStatsMismatch` naming what is wrong with it."""
        try:
            raw = gzip.decompress(data)
            if raw[:4] != _TBI_MAGIC:
                raise SummaryStatsMismatch("the index does not start with tabix's magic")
            n_ref, *_columns, l_nm = struct.unpack_from("<8i", raw, 4)
            names = tuple(name.decode("ascii") for name in raw[36 : 36 + l_nm].split(b"\0")[:-1])
            if len(names) != n_ref:
                raise SummaryStatsMismatch(f"the index names {len(names)} contigs and says {n_ref}")
            offset = 36 + l_nm
            bins: list[dict[int, tuple[tuple[int, int], ...]]] = []
            linear: list[tuple[int, ...]] = []
            for _ in range(n_ref):
                (n_bin,) = struct.unpack_from("<i", raw, offset)
                offset += 4
                contig: dict[int, tuple[tuple[int, int], ...]] = {}
                for _ in range(n_bin):
                    number, n_chunk = struct.unpack_from("<Ii", raw, offset)
                    offset += 8
                    contig[number] = tuple(
                        struct.unpack_from("<QQ", raw, offset + 16 * k) for k in range(n_chunk)
                    )
                    offset += 16 * n_chunk
                (n_intv,) = struct.unpack_from("<i", raw, offset)
                offset += 4
                linear.append(struct.unpack_from(f"<{n_intv}Q", raw, offset))
                offset += 8 * n_intv
                bins.append(contig)
        except (OSError, EOFError, zlib.error, struct.error, UnicodeDecodeError) as exc:
            raise SummaryStatsMismatch(f"the index cannot be read: {exc}") from exc
        return cls(names=names, bins=tuple(bins), linear=tuple(linear))

    def contig(self, chrom: str) -> str | None:
        """The index's own spelling of `chrom`, or `None` when the file holds no row on it."""
        wanted = canonical_contig(chrom)
        return next((name for name in self.names if canonical_contig(name) == wanted), None)

    def chunks(self, contig: str, beg: int, end: int) -> list[tuple[int, int]]:
        """Virtual-offset chunks that may hold rows in the 0-based half-open `[beg, end)` of `contig`."""
        tid = self.names.index(contig)
        linear = self.linear[tid]
        window = beg >> 14
        floor = linear[window] if window < len(linear) else (linear[-1] if linear else 0)
        # htslib merges small bins into their parents, so a chunk may begin far before the window: the
        # linear index says where the window's first record can begin, as `hts_itr_query` clips it.
        found = {
            (max(chunk[0], floor), chunk[1])
            for number in _reg2bins(beg, end)
            for chunk in self.bins[tid].get(number, ())
            if chunk[1] > floor
        }
        return sorted(found)


def _inflate_member(data: bytes, at: int) -> tuple[bytes, int]:
    """One gzip member starting at `at`: its payload and the offset just past it."""
    member = _try_member(data, at)
    if member is None:
        raise SummaryStatsMismatch(f"the block at byte {at} is cut off by the end of the range")
    return member


def _try_member(data: bytes, at: int) -> tuple[bytes, int] | None:
    """`_inflate_member`, or `None` when the member runs past the end of `data`."""
    if len(data) - at < 2:
        return None
    if data[at : at + 2] != b"\x1f\x8b":
        raise SummaryStatsMismatch(f"no gzip block starts at byte {at} of the range")
    inflater = zlib.decompressobj(31)
    try:
        payload = inflater.decompress(data[at:])
    except zlib.error as exc:
        raise SummaryStatsMismatch(f"the block at byte {at} does not inflate: {exc}") from exc
    if not inflater.eof:
        return None
    return payload, len(data) - len(inflater.unused_data)


def _gunzip_lines(pieces: Iterable[bytes]) -> Iterator[bytes]:
    """Lines of a gzip stream of one member or many (BGZF), without holding the file."""
    inflater = zlib.decompressobj(31)
    inside = False
    pending = b""
    try:
        for piece in pieces:
            data = piece
            while data:
                inside = True
                pending += inflater.decompress(data)
                if inflater.eof:
                    data = inflater.unused_data
                    inflater = zlib.decompressobj(31)
                    inside = False
                else:
                    data = b""
            *lines, pending = pending.split(b"\n")
            yield from lines
    except zlib.error as exc:
        raise SummaryStatsMismatch(f"the file does not inflate: {exc}") from exc
    if inside:
        raise SummaryStatsMismatch("the file ends inside a gzip member: it was cut off")
    if pending:
        yield pending


# ── the two layouts ─────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Layout:
    """Which header column holds each fact, for one of the two harmonised layouts."""

    name: str
    chrom: int
    pos: int
    effect: int
    other: int
    beta: int | None
    odds_ratio: int | None
    standard_error: int | None
    frequency: int | None
    p_value: int | None
    neg_log10_p: int | None
    rsid: int | None
    hm_code: int | None
    width: int


def _layout(header: bytes) -> _Layout:
    """Read the layout off the header line. Legacy when it carries `hm_chrom`, else GWAS-SSF."""
    try:
        names = header.decode("utf-8").lstrip("#").rstrip("\r").split("\t")
    except UnicodeDecodeError as exc:
        raise SummaryStatsMismatch(f"the header is not text: {exc}") from exc
    where = {name.strip(): index for index, name in enumerate(names)}

    def need(name: str) -> int:
        if name not in where:
            raise SummaryStatsMismatch(f"the header has no {name!r} column: {names[:12]}")
        return where[name]

    if "hm_chrom" in where:
        return _Layout(
            name="legacy",
            chrom=need("hm_chrom"),
            pos=need("hm_pos"),
            effect=need("hm_effect_allele"),
            other=need("hm_other_allele"),
            beta=where.get("hm_beta"),
            odds_ratio=where.get("hm_odds_ratio"),
            standard_error=where.get("standard_error"),
            frequency=where.get("hm_effect_allele_frequency"),
            p_value=where.get("p_value"),
            neg_log10_p=where.get("neg_log_10_p_value"),
            rsid=where.get("hm_rsid"),
            hm_code=where.get("hm_code"),
            width=len(names),
        )
    return _Layout(
        name="GWAS-SSF",
        chrom=need("chromosome"),
        pos=need("base_pair_location"),
        effect=need("effect_allele"),
        other=need("other_allele"),
        beta=where.get("beta"),
        odds_ratio=where.get("odds_ratio"),
        standard_error=where.get("standard_error"),
        frequency=where.get("effect_allele_frequency"),
        p_value=where.get("p_value"),
        neg_log10_p=where.get("neg_log_10_p_value"),
        rsid=where.get("rsid"),
        hm_code=where.get("hm_code"),
        width=len(names),
    )


def _place(line: bytes, layout: _Layout) -> tuple[str, int] | None:
    """`(contig, position)` of a data line of any width; `None` when harmonisation left it unplaced
    (`NA`: 14,302 of GCST003044's 124,885 lines). A position that is neither is a file this pass cannot
    read, never a line to skip."""
    cells = line.decode("utf-8", errors="replace").rstrip("\r").split("\t")
    position = cells[layout.pos].strip() if layout.pos < len(cells) else ""
    if position in _NULLS:
        return None
    if not position.isdigit() or layout.chrom >= len(cells):
        raise SummaryStatsMismatch(f"a line has no readable position: {line[:80]!r}")
    return canonical_contig(cells[layout.chrom]), int(position)


def _fields(line: bytes, layout: _Layout) -> list[str] | None:
    """A data line's cells, or `None` for a line of another width, which no column can be read from."""
    cells = line.decode("utf-8", errors="replace").rstrip("\r").split("\t")
    return cells if len(cells) == layout.width else None


# ── matching ────────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _Locus:
    """One ALT of one module variant on GRCh38, in the trimmed spelling it is matched in."""

    variant_key: str
    chrom: str
    start: int
    trimmed: tuple[int, str, str]
    span: int


def _loci(rows: list[ResolutionRow]) -> tuple[list[_Locus], list[str], list[str]]:
    """The GRCh38 loci to ask about, the keys on another build, and the keys with no allele to match."""
    loci: dict[tuple[str, str, int, str, str], _Locus] = {}
    # Coverage is over the input keys, including sentinels and keys with no usable placement.
    seen = {row.variant_key for row in rows}
    off_build = {row.variant_key for row in rows if row.genome_build != SUMMARY_STATS_GENOME_BUILD}
    for row in _source_loci(rows, SUMMARY_STATS_GENOME_BUILD, pass_name="GWAS summary statistics"):
        alts = [alt.strip() for alt in (row.alts or "").split(",") if alt.strip()]
        if row.chrom is None or row.start is None or not row.ref or not alts:
            continue
        chrom, ref = canonical_contig(str(row.chrom)), row.ref.upper()
        for alt in alts:
            key = (row.variant_key, chrom, row.start, ref, alt.upper())
            loci.setdefault(
                key,
                _Locus(
                    variant_key=row.variant_key,
                    chrom=chrom,
                    start=row.start,
                    trimmed=trim_allele(row.start, ref, alt.upper()),
                    span=max(len(ref), len(alt)),
                ),
            )
    placed = {locus.variant_key for locus in loci.values()}
    unplaced = sorted(seen - placed - off_build)
    return (
        sorted(loci.values(), key=lambda lo: (lo.chrom, lo.start, lo.variant_key)),
        sorted(off_build),
        unplaced,
    )


def _windows(loci: list[_Locus]) -> dict[str, set[int]]:
    """Per contig, every file position that could spell one of the loci: one base before to past the span."""
    windows: dict[str, set[int]] = {}
    for locus in loci:
        windows.setdefault(locus.chrom, set()).update(range(locus.start - 1, locus.start + locus.span + 1))
    return windows


@dataclass
class _StudyRead:
    """The data lines of one study that fall in the module's windows, and how they were read."""

    layout: _Layout
    method: str
    lines: list[list[str]] = field(default_factory=list)
    #: Places in a window holding a line of another width than the header: it cannot be read, so the
    #: variant there is neither found nor absent.
    ragged: set[tuple[str, int]] = field(default_factory=set)

    def keep(self, line: bytes, place: tuple[str, int]) -> None:
        """Keep a line known to be in a window, or record its place when its width is wrong."""
        cells = _fields(line, self.layout)
        if cells is None:
            self.ragged.add(place)
        else:
            self.lines.append(cells)


class _RangeIgnored(Exception):
    """The host answered a range request with the whole file: read it as a stream instead."""


@dataclass
class _Blocks:
    """The BGZF blocks of one file, fetched a range at a time and kept by their file offset."""

    client: SummaryStatsClient
    url: str
    total: int
    etag: str | None
    budget: _Budget
    cache: dict[int, tuple[bytes, int]] = field(default_factory=dict)

    def block(self, offset: int) -> tuple[bytes, int]:
        """The payload of the block at `offset` and the offset of the next one."""
        self.budget.remaining()
        if offset not in self.cache:
            self._fetch(offset)
        return self.cache[offset]

    def _fetch(self, offset: int) -> None:
        end = min(offset + _RANGE_STEP - 1, self.total - 1)
        reply = self.client.read_range(self.url, offset, end, **self.budget.options(self.client.read_range))
        if reply is None:
            raise _RangeIgnored
        data, total, etag = reply
        if total != self.total or etag != self.etag:
            raise SummaryStatsMismatch(
                f"{self.url} changed while it was read (size or ETag moved)", _changed_while_read=True
            )
        at = 0
        while at < len(data):
            member = _try_member(data, at)
            if member is None:
                if end == self.total - 1:
                    raise SummaryStatsMismatch(f"{self.url} ends inside a block")
                break
            payload, after = member
            self.cache[offset + at] = (payload, offset + after)
            at = after
        self.budget.remaining()
        if offset not in self.cache:
            raise SummaryStatsMismatch(f"no whole block starts at byte {offset} of {self.url}")


def _walk(blocks: _Blocks, start: int, chrom: str, lo: int, hi: int, read: "_StudyRead") -> None:
    """Read lines from virtual offset `start` until the file passes position `hi` on `chrom`.

    The file is sorted (tabix needs it), so the walk stops at the first line past the window or on the
    next contig. A start that falls mid-line, a line with no readable position, or a first line on
    another contig is an index that does not match its file, and is refused rather than read at a
    shifted column.
    """
    payload, after = blocks.block(start >> 16)
    skip = start & 0xFFFF
    if skip > len(payload) or (skip and payload[skip - 1 : skip] != b"\n"):
        raise SummaryStatsMismatch("the index points into the middle of a line")
    text, carry, seen = payload[skip:], b"", False
    while True:
        *lines, carry = (carry + text).split(b"\n")
        if after >= blocks.total and carry:
            lines, carry = [*lines, carry], b""
        for line in lines:
            place = _place(line, read.layout)
            if place is None:
                raise SummaryStatsMismatch("the index points at a line harmonisation left unplaced")
            if place[0] != chrom:
                if seen:
                    return
                raise SummaryStatsMismatch("the index points at another contig than the one asked about")
            seen = True
            if place[1] > hi:
                return
            if place[1] >= lo:
                read.keep(line, place)
        if after >= blocks.total:
            return
        text, after = blocks.block(after)


def _runs(positions: set[int]) -> list[tuple[int, int]]:
    """Consecutive positions as `(first, last)` runs: one walk each."""
    runs: list[tuple[int, int]] = []
    for position in sorted(positions):
        if runs and position == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], position)
        else:
            runs.append((position, position))
    return runs


def _read_indexed(
    client: SummaryStatsClient,
    data_url: str,
    index_url: str,
    windows: dict[str, set[int]],
    *,
    budget: _Budget,
) -> _StudyRead | None:
    """Range reads through the tabix index. `None` when the server ignores ranges, to be streamed."""
    index = TabixIndex.parse(client.read_bytes(index_url, **budget.options(client.read_bytes)))
    head = client.read_range(data_url, 0, _BGZF_MAX_BLOCK - 1, **budget.options(client.read_range))
    if head is None:
        return None
    first_block, total, etag = head
    layout = _layout(_header_line(first_block))
    blocks = _Blocks(client, data_url, total, etag, budget=budget)
    read = _StudyRead(layout=layout, method="indexed")
    try:
        for chrom, positions in sorted(windows.items()):
            contig = index.contig(chrom)
            if contig is None:
                continue  # the file holds no row on this chromosome
            for lo, hi in _runs(positions):
                chunks = index.chunks(contig, lo - 1, hi)
                if chunks:
                    _walk(blocks, min(begin for begin, _ in chunks), chrom, lo, hi, read)
    except _RangeIgnored:
        return None
    return read


def _header_line(head: bytes) -> bytes:
    """The header, the file's first line, from the blocks at its start: it may span several."""
    text, at = b"", 0
    while b"\n" not in text:
        if at >= len(head):
            raise SummaryStatsMismatch("the file's first 64 KB hold no complete header line")
        payload, at = _inflate_member(head, at)
        text += payload
    return text.partition(b"\n")[0]


def _read_streamed(
    client: SummaryStatsClient, data_url: str, windows: dict[str, set[int]], limit: int, *, budget: _Budget
) -> _StudyRead:
    """The whole file, inflated as it arrives and filtered, never kept."""
    pieces = client.iter_bytes(data_url, limit, **budget.options(client.iter_bytes))
    lines = _gunzip_lines(budget.checked(pieces))
    header = next(lines, None)
    if header is None:
        raise SummaryStatsMismatch(f"{data_url} is empty")
    read = _StudyRead(layout=_layout(header), method="streamed")
    for line in lines:
        place = _place(line, read.layout) if line.strip() else None
        if place is not None and place[1] in windows.get(place[0], ()):
            read.keep(line, place)
    return read


def _read_study(
    client: SummaryStatsClient,
    record: StudyRecord,
    windows: dict[str, set[int]],
    limit: int,
    *,
    budget: _Budget,
) -> _StudyRead:
    """Find the study's one harmonised file and read the module's windows from it."""
    if record.folder is None:
        raise SummaryStatsError("the study record names no summary-statistics folder")
    names = client.harmonised_files(record.folder, **budget.options(client.harmonised_files))
    if names is None:
        raise SummaryStatsError("the study publishes no harmonised/ folder")
    data = [name for name in names if name.endswith(_HARMONISED_SUFFIX)]
    if len(data) != 1:
        error = SummaryStatsMismatch if data else SummaryStatsError
        raise error(
            f"the study's harmonised/ folder holds {len(data)} *{_HARMONISED_SUFFIX} files, not one: {data[:3]}"
        )
    base = f"{record.folder.rstrip('/')}/harmonised/"
    data_url = base + data[0]
    if data[0] + _INDEX_SUFFIX in names:
        read = _read_indexed(client, data_url, base + data[0] + _INDEX_SUFFIX, windows, budget=budget)
        if read is not None:
            return read
    return _read_streamed(client, data_url, windows, limit, budget=budget)


# ── rows ────────────────────────────────────────────────────────────────────────────────────────


class _Unholdable(Exception):
    """A cell this pass cannot hold. The reason names the column, and the row is withheld whole."""


def _cell_text(cells: list[str], column: int | None) -> str | None:
    if column is None:
        return None
    value = cells[column].strip()
    return None if value in _NULLS else value


def _number(cells: list[str], column: int | None, name: str) -> float | None:
    text = _cell_text(cells, column)
    if text is None:
        return None
    try:
        value = float(text)
    except ValueError as exc:
        raise _Unholdable(name) from exc
    if not math.isfinite(value):
        raise _Unholdable(name)
    return value


def _hm_code(cells: list[str], column: int | None) -> int | None:
    text = _cell_text(cells, column)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError as exc:
        raise _Unholdable("hm_code") from exc


def _p_value(cells: list[str], layout: _Layout) -> tuple[str | None, float | None, bool]:
    """`(verbatim, queryable, underflowed)`. Zero is a p-value below float64's range: kept as written.

    A GWAS-SSF file may state `neg_log_10_p_value` in place of `p_value`. Then nothing verbatim can be
    kept (the column holds a p-value, not its logarithm) and the queryable number is `10 ** -x`, withheld
    and counted as an underflow when that leaves float64's range.
    """
    if layout.p_value is None and layout.neg_log10_p is not None:
        exponent = _number(cells, layout.neg_log10_p, "neg_log_10_p_value")
        if exponent is None:
            return None, None, False
        value = 10.0**-exponent
        return None, (value if 0.0 < value <= 1.0 else None), value == 0.0
    text = _cell_text(cells, layout.p_value)
    if text is None:
        return None, None, False
    try:
        value = float(text)
    except ValueError:
        return text, None, False
    if value == 0.0:
        return text, None, True
    return text, (value if 0.0 < value <= 1.0 else None), False


def _build_row(
    cells: list[str], layout: _Layout, *, accession: str, variant_key: str
) -> tuple[GwasSummaryStatRow, bool]:
    """One row from one matched line, and whether its p-value underflowed. Raises `_Unholdable` or
    `ValidationError` for a row the format cannot hold, which the caller counts and withholds."""
    p_text, p_number, underflowed = _p_value(cells, layout)
    row = GwasSummaryStatRow(
        study_accession=accession,
        variant_key=variant_key,
        rsid=_cell_text(cells, layout.rsid),
        effect_allele=cells[layout.effect].strip(),
        other_allele=cells[layout.other].strip(),
        beta=_number(cells, layout.beta, "beta"),
        odds_ratio=_number(cells, layout.odds_ratio, "odds_ratio"),
        standard_error=_number(cells, layout.standard_error, "standard_error"),
        effect_allele_frequency=_number(cells, layout.frequency, "effect_allele_frequency"),
        p_value=p_text,
        p_value_num=p_number,
        hm_code=_hm_code(cells, layout.hm_code),
        source=study_source(accession),
    )
    return row, underflowed


def _one_allele(cells: list[str], layout: _Layout) -> bool:
    """Whether a line names one allele as both effect and other, compared as the row's key compares them.

    `GwasSummaryStatRow` refuses such a pair, and no module locus spells one, so the line can never be
    matched. Only a pair of two readable alleles is one: an absent or ungrammatical cell is another
    defect, and never "equal".
    """
    effect, other = _cell_text(cells, layout.effect), _cell_text(cells, layout.other)
    if effect is None or other is None:
        return False
    try:
        validate_allele(effect, "effect_allele")
        validate_allele(other, "other_allele")
    except ValueError:
        return False
    return cell_key(GwasSummaryStatRow, "effect_allele", effect) == cell_key(
        GwasSummaryStatRow, "other_allele", other
    )


def _spellings(position: int, effect: str, other: str) -> set[tuple[int, str, str]]:
    """Trim each allowed orientation alone. Swapping an indel would match the mirrored event."""
    effect, other = effect.strip().upper(), other.strip().upper()
    spellings = {trim_allele(position, other, effect)}
    if len(other) == len(effect):
        spellings.add(trim_allele(position, effect, other))
    return spellings


# ── licence ─────────────────────────────────────────────────────────────────────────────────────


def study_source(accession: str) -> str:
    """The `source` a study's rows name and its licence row carries: `gwas_catalog:<accession>`."""
    return f"{GWAS_SOURCE}:{accession}"


def study_terms(accession: str, terms_of_license: str | None) -> SourceTerms:
    """The terms of ONE study, read from its record's `terms_of_license`.

    CC0 grants all three rights. The EBI terms are `GWAS_CATALOG_TERMS`' reading (redistribution yes, the
    rest unknown). Anything else, the "Please Refer to ReadMe File" text included, is unknown on every
    axis, with the text kept verbatim in `notice` (`@a-hosts-terms-are-not-its-contents-terms`).
    """
    text = (terms_of_license or "").strip()
    key = text.lower().removeprefix("https://").removeprefix("http://").rstrip("/")
    stated = f"As the study record states it: {text or '(no terms_of_license)'}"
    if key in _CC0_TERMS:
        return SourceTerms(
            source=study_source(accession),
            license="CC0-1.0",
            license_url=text,
            attribution=GWAS_CATALOG_TERMS.attribution,
            notice=f"Summary statistics of {accession}, released under CC0 1.0. {stated}",
            share_alike=False,
            commercial_use=True,
            redistribution=True,
        )
    if key in _EBI_TERMS:
        return SourceTerms(
            source=study_source(accession),
            license_url=text,
            attribution=GWAS_CATALOG_TERMS.attribution,
            notice=f"Summary statistics of {accession}, under the EMBL-EBI terms of use. {stated}",
            redistribution=GWAS_CATALOG_TERMS.redistribution,
        )
    return SourceTerms(
        source=study_source(accession),
        attribution=GWAS_CATALOG_TERMS.attribution,
        notice=f"Summary statistics of {accession}; their terms are not established here. {stated}",
    )


def _known_terms(terms_of_license: str | None) -> bool:
    key = (
        (terms_of_license or "").strip().lower().removeprefix("https://").removeprefix("http://").rstrip("/")
    )
    return key in _CC0_TERMS or key in _EBI_TERMS


# ── the pass ────────────────────────────────────────────────────────────────────────────────────


@dataclass
class SummaryStatsResult:
    """What one run did, per study and per module variant."""

    #: The committed table: existing rows kept, this run's added.
    rows: list[GwasSummaryStatRow] = field(default_factory=list)
    #: `accession -> "indexed" | "streamed"` for each study read.
    read: dict[str, str] = field(default_factory=dict)
    #: `accession -> why` for each study not read: no row, reported as not asked.
    unread: dict[str, str] = field(default_factory=dict)
    #: `accession -> terms_of_license` for each study whose record was read.
    terms: dict[str, str | None] = field(default_factory=dict)
    #: `accession:variant_key` the study holds with these alleles. Its row is in `rows` unless a cell
    #: could not be held or two lines disagreed, which `withheld` counts.
    found: list[str] = field(default_factory=list)
    #: `accession:variant_key` whose window holds a line of another width than the header: unknown.
    unreadable: list[str] = field(default_factory=list)
    #: `accession:variant_key` whose position the study holds with other alleles only.
    other_alleles: list[str] = field(default_factory=list)
    #: `accession:variant_key` the study does not hold at all. Never "no effect".
    not_in_study: list[str] = field(default_factory=list)
    #: Module variants resolved on another build than GRCh38, not asked.
    off_build: list[str] = field(default_factory=list)
    #: Module variants with no GRCh38 position and allele to match, not asked.
    unplaced: list[str] = field(default_factory=list)
    #: Matched lines withheld because the format cannot hold a cell, by the column at fault. Three keys
    #: name a reason instead: `line width`, `equal alleles` (a line at a variant's own position naming
    #: one allele twice) and `contested`.
    withheld: dict[str, int] = field(default_factory=dict)
    #: Rows kept with `p_value_num` withheld, the p-value being below float64's range.
    p_value_underflows: int = 0
    #: Body bytes received from the Catalog and the FTP host.
    bytes_read: int = 0
    skipped_offline: bool = False
    #: The same accessions as `unread`, each with one SUMMARY_STATS_UNREAD_REASONS member.
    unread_reasons: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.unread_reasons = {
            study: check_vocab(reason, SUMMARY_STATS_UNREAD_REASONS, "unread_reasons")
            for study, reason in self.unread_reasons.items()
        }

    def _unread(self, accession: str, message: str, *, reason: str) -> None:
        self.unread_reasons[accession] = check_vocab(reason, SUMMARY_STATS_UNREAD_REASONS, "unread_reasons")
        self.unread[accession] = message

    def _unread_examples(self) -> str:
        return _examples([f"{study}: {why}" for study, why in sorted(self.unread.items())])

    def _withheld_lines(self, count: int) -> None:
        """Count lines in a window whose width differs from the header's, under `withheld`."""
        if count:
            self.withheld["line width"] = self.withheld.get("line width", 0) + count


def _sort_key(row: GwasSummaryStatRow) -> tuple[str, str, str, str]:
    return (row.study_accession, row.variant_key, row.effect_allele, row.other_allele)


def enrich_gwas_summary_stats(
    spec_dir: Path,
    studies: Iterable[str],
    *,
    mode: str = "best_effort",
    offline: bool = False,
    write: bool = True,
    client: SummaryStatsClient | None = None,
    declared_use: str = "unstated",
    max_stream_mb: int = DEFAULT_MAX_STREAM_MB,
    run_seconds: float = DEFAULT_RUN_SECONDS,
    study_seconds: float = DEFAULT_STUDY_SECONDS,
    stop: threading.Event | None = None,
) -> SummaryStatsResult:
    """Record each named study's harmonised tests of this module's variants in `gwas_summary_stats.csv`.

    Existing rows are kept and merged, never clobbered. Each study that gives a row gets its licence row
    (`gwas_catalog:<accession>`, layer `gwas_effect`) inside the table's commit. `offline` is a no-op with
    a warning: there is no snapshot of 90 TB to fall back on. Under `strict`, a study that could not be
    read, or a matched line the format cannot hold, refuses the run before anything is written.
    Only a refusal entirely due to client `SummaryStatsUnavailable` errors (including refusals and
    retirements) raises `SummaryStatsUnavailable`.
    The run and study limits include retries. Setting `stop` interrupts this and later reads.
    """
    require_species(spec_dir, pass_name=enrich_gwas_summary_stats.__name__)
    for name, seconds in (("run_seconds", run_seconds), ("study_seconds", study_seconds)):
        if not math.isfinite(seconds) or seconds <= 0:
            raise SummaryStatsError(f"{name} must be finite and positive, got {seconds!r}")
    run = _Budget(deadline=monotonic() + run_seconds, stop=stop)
    spec_dir = Path(spec_dir)
    accessions = list(dict.fromkeys(study.strip() for study in studies if study.strip()))
    bad = [study for study in accessions if not re.fullmatch(r"GCST[0-9]+", study)]
    if bad:
        raise SummaryStatsError(f"not a GWAS Catalog study accession ({len(bad)} total): {_examples(bad)}")
    if not accessions:
        raise SummaryStatsError("name at least one study with --study GCST…")
    output_path = sidecar_path(spec_dir, SUMMARY_STATS_TABLE, error=SummaryStatsError)
    if write:
        # A placeholder licence table fails now, before any fetch (S98, RM231).
        require_sources_file(spec_dir, error=SummaryStatsError)
    if offline and client is None:
        logger.warning(
            "GWAS summary statistics skipped: --offline. The pass reads each study's file from the "
            "GWAS Catalog's FTP host and has no snapshot to fall back on."
        )
        return SummaryStatsResult(skipped_offline=True)

    existing: list[GwasSummaryStatRow] = []
    if output_path.exists():
        parsed, errors, _ = load_csv_rows(output_path, GwasSummaryStatRow, output_path.name)
        if errors:
            raise SummaryStatsError(f"existing {output_path.name} is invalid: {errors[0]}")
        existing = parsed

    resolution_path = sidecar_path(spec_dir, "resolution.csv", error=SummaryStatsError)
    if not resolution_path.exists():
        raise SummaryStatsError(
            f"no resolution.csv in {spec_dir}: this pass matches GRCh38 positions, so run "
            "`just-dna-enricher enrich` first."
        )
    resolution, errors, _ = load_csv_rows(resolution_path, ResolutionRow, resolution_path.name)
    if errors:
        raise SummaryStatsError(f"resolution.csv is invalid: {errors[0]}")
    resolution = overlaid_input_rows(spec_dir, "resolution.csv", resolution, error=SummaryStatsError)
    try:
        resolution = module_resolution_rows(spec_dir, resolution)
    except EnrichmentError as exc:
        raise SummaryStatsError(str(exc)) from exc
    loci, off_build, unplaced = _loci(resolution)
    result = SummaryStatsResult(rows=list(existing), off_build=off_build, unplaced=unplaced)
    if off_build:
        logger.warning(
            "GWAS summary statistics skipped %d variant(s) resolved on a build other than %s: every "
            "harmonised file is %s, and a coordinate from another build names a different variant. "
            "Examples: %s",
            len(off_build),
            SUMMARY_STATS_GENOME_BUILD,
            SUMMARY_STATS_GENOME_BUILD,
            _examples(off_build),
        )
    if not loci:
        logger.warning(
            "GWAS summary statistics have nothing to ask: no module variant has a %s position and allele "
            "in resolution.csv. Nothing was fetched and nothing was written.",
            SUMMARY_STATS_GENOME_BUILD,
        )
        return result
    windows = _windows(loci)
    limit = max_stream_mb * _MB

    owned = client is None
    catalog = client or SummaryStatsClient()
    spent_before = catalog.bytes_read
    try:
        built: dict[RowKey, list[GwasSummaryStatRow]] = {}
        answered: dict[str, StudyRecord] = {}
        retired: str | None = None
        unavailable: SummaryStatsUnavailable | None = None
        only_unavailable = True
        for accession in accessions:
            if retired is not None:
                result._unread(accession, f"not asked: {retired}", reason=RETIRED)
                continue
            now = monotonic()
            if (why := run.interruption(now)) is not None:
                only_unavailable = False
                result._unread(accession, f"not asked: {why}", reason="time_limit")
                continue
            budget = _Budget(deadline=min(run.deadline, now + study_seconds), stop=stop)
            record = None
            try:
                record = catalog.study(accession, **budget.options(catalog.study))
                read = _read_study(catalog, record, windows, limit, budget=budget)
                budget.remaining()
            except SummaryStatsError as exc:
                message = f"study record: {exc}" if record is None else str(exc)
                # Strict mode follows the client's exception types. The remedy can differ even
                # within one type, both for permanent refusals and for a file changing mid-read.
                only_unavailable = only_unavailable and isinstance(exc, SummaryStatsUnavailable)
                if isinstance(exc, SummaryStatsUnavailable):
                    reason = could_not_ask_reason(exc)
                    # As in net.aggregate_reason, an upgrade still matters after a later outage.
                    if unavailable is None or reason == RETIRED:
                        unavailable = exc
                    if record is None and reason == RETIRED:
                        # The study endpoint itself is gone, so no later study can be asked either; the
                        # studies already read are kept (`@incidental-call-isolated`). A 410 on a file
                        # is about this study's files alone, not the Catalog.
                        retired = message = f"the Catalog retired its study records ({exc})"
                elif isinstance(exc, _TimeLimit):
                    reason = "time_limit"
                elif isinstance(exc, SummaryStatsStreamRefused):
                    reason = "too_large"
                elif isinstance(exc, SummaryStatsMismatch):
                    reason = UNREACHABLE if exc._changed_while_read else "mismatch"
                else:
                    # No folder in the record, no harmonised/ folder (404) or no harmonised file.
                    reason = "not_published"
                cause = exc.__cause__
                if isinstance(cause, httpx.HTTPStatusError) and cause.response.is_client_error:
                    if cause.response.status_code == 404:
                        # harmonised_files already turns a missing listing into an absent folder.
                        # After the record, a 404 here contradicts a file name in that listing.
                        reason = "no_study" if record is None else "mismatch"
                        if record is None:
                            message += ". The accession may be mistyped or the study may have been withdrawn."
                    elif cause.response.status_code == 408:
                        reason = UNREACHABLE
                    elif cause.response.status_code == 416:
                        # Only an unsatisfied range from byte zero establishes an empty file.
                        # A later block or resume may succeed on a fresh read, as may an unknown range.
                        wanted = cause.request.headers.get("Range", "").strip()
                        from_zero = re.fullmatch(r"bytes=0+-[0-9]*", wanted, re.IGNORECASE)
                        reason = "mismatch" if from_zero else UNREACHABLE
                    elif cause.response.status_code != GONE and not is_transient_status(cause):
                        reason = "refused"
                result._unread(accession, message, reason=reason)
                continue
            answered[accession] = record
            result.read[accession] = read.method
            result.terms[accession] = record.terms_of_license
            _match(read, loci, accession, built, result)
        result.bytes_read = catalog.bytes_read - spent_before
    finally:
        if owned:
            catalog.close()

    fresh: list[GwasSummaryStatRow] = []
    for rows in built.values():
        if len({row.model_dump_json() for row in rows}) > 1:
            # One study stating two different tests of one allele pair: a finding, never a pick.
            result.withheld["contested"] = result.withheld.get("contested", 0) + len(rows)
            continue
        fresh.append(rows[0])
    seen = {merge_key(row) for row in existing}
    merged = list(existing) + [row for row in fresh if merge_key(row) not in seen]
    merged.sort(key=_sort_key)
    result.rows = merged

    # Decided before any warning: under `strict` an escalated finding is an error only (`@one-finding-one-channel`).
    if mode == "strict" and (result.unread or result.withheld):
        message = (
            f"strict GWAS summary statistics: {len(result.unread)} study(ies) could not be read "
            f"({result._unread_examples() or 'none'}) and "
            f"{sum(result.withheld.values())} matched line(s) were withheld "
            f"({', '.join(f'{column} {n}' for column, n in sorted(result.withheld.items())) or 'none'}), so the "
            "table would not hold what the studies publish. Nothing was written; "
            "use mode='best_effort' to record what is holdable and read the warnings."
        )
        if unavailable is not None and only_unavailable and not result.withheld:
            raise SummaryStatsUnavailable(message) from unavailable
        raise SummaryStatsError(message)
    _report(result)
    if write and result.read:
        contributing = sorted({row.study_accession for row in merged} & set(answered))
        terms = {study_source(s): study_terms(s, answered[s].terms_of_license) for s in contributing}
        _write_table(
            merged,
            output_path,
            before_commit=_on_commit(
                lambda: record_table_sources(
                    {source: [None] for source in terms},
                    SUMMARY_STATS_LAYER,
                    spec_dir,
                    error=SummaryStatsError,
                    # Merge-not-clobber: a run names the studies it read, never the table's whole answer.
                    answered_every_row=False,
                    declared_use=declared_use,
                    source_terms=terms,
                )
            ),
        )
    return result


#: One variant has several ALT loci; its outcome is the strongest of theirs, in this order.
_OUTCOME_RANK = {"found": 0, "unreadable": 1, "other_alleles": 2, "not_in_study": 3}


def _match(
    read: _StudyRead,
    loci: list[_Locus],
    accession: str,
    built: dict[RowKey, list[GwasSummaryStatRow]],
    result: SummaryStatsResult,
) -> None:
    """Sort one study's lines into rows, and each module variant into one of the three outcomes."""
    layout = read.layout
    # A line naming one allele twice at a variant's own place is a line the format cannot hold there,
    # counted once however many loci share the place. One a base away is another variant's line, ignored
    # like any neighbour. Its place still holds a line, so a variant seeing nothing else there stays
    # `other_alleles`, as before.
    own = {(locus.chrom, place) for locus in loci for place in (locus.start, locus.trimmed[0])}
    by_place: dict[tuple[str, int], list[list[str]]] = {}
    one_allele = 0
    for cells in read.lines:
        place = (canonical_contig(cells[layout.chrom]), int(cells[layout.pos]))
        by_place.setdefault(place, []).append(cells)
        one_allele += place in own and _one_allele(cells, layout)
    if one_allele:
        result.withheld["equal alleles"] = result.withheld.get("equal alleles", 0) + one_allele
    outcome: dict[str, str] = {}
    for locus in loci:
        matched = False
        for position in range(locus.start - 1, locus.start + locus.span + 1):
            for cells in by_place.get((locus.chrom, position), []):
                if _one_allele(cells, layout):
                    continue
                if locus.trimmed not in _spellings(
                    position, effect=cells[layout.effect], other=cells[layout.other]
                ):
                    continue
                matched = True
                try:
                    row, underflowed = _build_row(
                        cells, layout, accession=accession, variant_key=locus.variant_key
                    )
                except _Unholdable as exc:
                    result.withheld[str(exc)] = result.withheld.get(str(exc), 0) + 1
                    continue
                except ValidationError as exc:
                    column = (
                        str(exc.errors()[0]["loc"][0]) if exc.errors() and exc.errors()[0]["loc"] else "row"
                    )
                    result.withheld[column] = result.withheld.get(column, 0) + 1
                    continue
                result.p_value_underflows += underflowed
                built.setdefault(merge_key(row), []).append(row)
        window = [
            (locus.chrom, position) for position in range(locus.start - 1, locus.start + locus.span + 1)
        ]
        if matched:
            verdict = "found"
        elif any(place in read.ragged for place in window):
            verdict = "unreadable"
        elif any(place in by_place for place in window):
            verdict = "other_alleles"
        else:
            verdict = "not_in_study"
        previous = outcome.get(locus.variant_key)
        if previous is None or _OUTCOME_RANK[verdict] < _OUTCOME_RANK[previous]:
            outcome[locus.variant_key] = verdict
    result._withheld_lines(len(read.ragged))
    lists = {
        "found": result.found,
        "unreadable": result.unreadable,
        "other_alleles": result.other_alleles,
        "not_in_study": result.not_in_study,
    }
    for key, verdict in sorted(outcome.items()):
        lists[verdict].append(f"{accession}:{key}")


def _report(result: SummaryStatsResult) -> None:
    """One warning per reason, never one per row (aggregated, as every pass here aggregates)."""
    if result.unread:
        logger.warning(
            "GWAS summary statistics could not read %d study(ies); no row comes from them and their "
            "variants stay unasked, which is never 'not in the study': %s",
            len(result.unread),
            result._unread_examples(),
        )
    if result.withheld:
        logger.warning(
            "GWAS summary statistics withheld %d matched line(s) whose cells the format cannot hold, by "
            "column: %s. Every other row was recorded.",
            sum(result.withheld.values()),
            ", ".join(f"{column} {count}" for column, count in sorted(result.withheld.items())),
        )
    if result.p_value_underflows:
        logger.warning(
            "GWAS summary statistics withheld p_value_num on %d row(s) whose p-value is below float64's "
            "range; the verbatim p_value is kept wherever the file states one.",
            result.p_value_underflows,
        )
    unknown = sorted(study for study, terms in result.terms.items() if not _known_terms(terms))
    if unknown:
        logger.warning(
            "GWAS summary statistics of %d study(ies) state terms this tier has not read (%s); their "
            "licence rows record the text with every right unknown. Unknown warns and never gates.",
            len(unknown),
            ", ".join(f"{study} {result.terms[study]!r}" for study in unknown),
        )


def _write_table(
    rows: list[GwasSummaryStatRow], output_path: Path, *, before_commit: Callable[[], None] | None = None
) -> None:
    """Write the table with fixed columns and canonical cells; nothing when there is nothing to say."""
    if nothing_to_write(output_path, rows):
        return
    with atomic_writer(output_path, newline="", before_commit=before_commit) as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            dumped = row.model_dump()
            writer.writerow({name: _cell(dumped.get(name)) for name in _FIELDNAMES})


def _cell(value: object) -> str:
    """One canonical cell, as the compiler's reverse writes it."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
