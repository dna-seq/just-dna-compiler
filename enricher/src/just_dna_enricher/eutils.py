"""NCBI E-utilities client — batched, paced, and honest about the shape of a missing record.

Two callers with nothing else in common share this: the literature pass asks `db=pubmed` whether a
cited PMID exists, and the identifier-hygiene pass asks `db=snp` whether an rsID is live, merged or
gone. Both want the same three things — many ids per request, a rate limit obeyed, and a per-record
failure that does not sink its batch — so the transport lives here and the interpretation lives with
each caller.

**The per-record error shape is the interesting part.** Unlike the GraphQL services, eutils reports a
missing record *inside* the result, as a normal-looking entry carrying an `error` key:

    {"uid": "999999999", "error": "cannot get document summary"}

That is a clean, documented signal, and it is why existence-checking works at all. It also means a
parser that only looks for HTTP failures would read "this id does not exist" as "this id is fine".

**Rate limit.** NCBI allows 3 requests/second without an API key and 10 with one, so the gate is
`1/3 s` by default and tightens to `1/10 s` when `NCBI_API_KEY` is present in the environment. NCBI
also asks callers to identify themselves with `tool` and `email`; both are sent when known. `email` is
read from the environment and simply omitted when unset — inventing a plausible-looking address would
be worse than sending none, because it would misattribute the traffic to someone.
"""

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import httpx
from pydantic.config import JsonDict, JsonValue
from tenacity import retry

from just_dna_enricher.answer_store import AnswerRun, SourceAnswers, answer_run
from just_dna_enricher.locations import env_value
from just_dna_enricher.net import (
    EndpointRetired,
    PacingGate,
    UnexpectedJsonShape,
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
    check_batch_size,
    dedupe,
    raise_if_retired,
    retry_if_transient,
)

logger = logging.getLogger(__name__)

DEFAULT_EUTILS_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
DEFAULT_TOOL = "just-dna-enricher"

# NCBI's published budgets. The keyed rate is only claimed when a key is actually present.
_UNKEYED_INTERVAL = 1.0 / 3.0
_KEYED_INTERVAL = 1.0 / 10.0

#: The message eutils puts in a record's `error` field when the uid has no document summary. Matched
#: as a substring rather than compared exactly, because the surrounding wording has drifted before.
NO_SUMMARY = "cannot get document summary"


class EutilsError(RuntimeError):
    """An eutils request failed outright (transport, HTTP status, or an unparseable body)."""


class EutilsRateLimitedError(EutilsError):
    """NCBI answered HTTP 429. Retried with backoff; the pacing gate should normally prevent it."""


class EutilsRetired(EutilsError, EndpointRetired):
    """NCBI answered HTTP 410: it retired the eutils endpoint asked (RM354). A fact about the source,
    not an outage, and not retried; an `EutilsError` so every existing handler still catches it."""


#: What stands in a printed request URL for the NCBI key (RM526).
_KEY_MASK = "REDACTED"


#: The `api_key=` query parameter in any printed URL, whatever its value (K2, 0.12 review round 2).
_KEY_PARAM = re.compile(r"(?<![A-Za-z0-9_])(api_key=)[^&\s\"'#<>]+")


def _redact_key(text: str, key: str | None = None) -> str:
    """`text` with every `api_key=` parameter value, and the literal `key` when given, replaced by the mask.

    RM526 masks the sent request's URL, but two copies are made before or beside it: httpx's own INFO line
    quotes the URL as it is sent, and a body NCBI answers with (a 200 `{"error": …}` envelope, a 410 page)
    may echo the key. The parameter form covers every URL whatever key it carries; the literal covers a
    body that quotes the key in some other shape. Applied before any cut to a quote's length, so a key
    straddling the cut leaves no prefix of itself behind.
    """
    text = _KEY_PARAM.sub(rf"\g<1>{_KEY_MASK}", text)
    return text.replace(key, _KEY_MASK) if key else text


class _KeyRedactingFilter(logging.Filter):
    """Rewrites a transport log record whose text carries an `api_key=` parameter (K2).

    httpx logs `HTTP Request: GET <url>` at INFO inside `send`, before any response exists, so the mask on
    the request comes too late for it. A filter on a logger only sees records created on that logger,
    never a child's, so it is installed on each logger by name (`_TRANSPORT_LOGGERS`).
    """

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = _redact_key(message)
        if redacted != message:
            record.msg, record.args = redacted, None
        return True


#: Every logger the HTTP stack writes to: httpx's one, and httpcore's per module (httpcore 1.0's names; the
#: http2 and socks ones exist only with their optional extras). httpcore's records carry no URL (its
#: traces print a request as `<Request [b'GET']>`), so they are filtered for the next version's sake, not
#: this one's. `test_every_transport_logger_carries_the_redacting_filter` walks the logging registry.
_TRANSPORT_LOGGERS = (
    "httpx",
    "httpcore",
    "httpcore.connection",
    "httpcore.http11",
    "httpcore.http2",
    "httpcore.proxy",
    "httpcore.socks",
)
_KEY_FILTER = _KeyRedactingFilter()
for _name in _TRANSPORT_LOGGERS:
    logging.getLogger(_name).addFilter(_KEY_FILTER)


def _scrub_transport_error(exc: httpx.TransportError, key: str | None) -> None:
    """Mask a transport failure's request and scrub its own text, in place, before anything quotes it.

    Called inside the retry, so the retry policy's attempt and give-up lines (net.py) read the scrubbed
    text too; the request is masked the same way RM526 masks a response's.
    """
    _mask_key(exc.request, key)
    exc.args = tuple(_redact_key(arg, key) if isinstance(arg, str) else arg for arg in exc.args)


def _mask_key(request: httpx.Request, key: str | None) -> None:
    """Replace the API key in a request URL that has already been sent (RM526).

    NCBI takes the key only as the `api_key` query parameter, so the URL httpx keeps on the request carries
    it, and httpx quotes that URL in an `HTTPStatusError`'s text. That text reached `EutilsError`, the
    retry log's warning, the 410 refusal, and the "eutils could not be asked" finding a run records.
    Masking the sent request's URL masks every one of them at once, instead of each message on its own.
    """
    if key and key in str(request.url):
        request.url = request.url.copy_set_param("api_key", _KEY_MASK)


#: The key of NCBI E-utilities' shared pacing gate (`net._service_gate`, RM418).
_EUTILS_SERVICE = "ncbi-eutils"


@dataclass
class EutilsSettings:
    base_url: str = DEFAULT_EUTILS_BASE
    tool: str = DEFAULT_TOOL
    email: str | None = None
    #: Kept out of `repr` (RM526): a test's failed assertion or a log line printing the settings printed
    #: the developer's NCBI key with them, and on 2026-12-11 one such pytest diagnostic sent it into an
    #: outside model's session.
    api_key: str | None = field(default=None, repr=False)
    #: ids per request. NCBI accepts a few hundred for esummary; 200 is comfortably inside that and
    #: keeps a failed request from costing much.
    batch_size: int = 200
    #: Seconds between requests. Left None to be derived from whether an API key is available.
    min_request_interval: float | None = None
    timeout: float = 30.0

    def __post_init__(self) -> None:
        # `.env` is where a developer actually keeps the NCBI key, and until 0.6.1 it only reached
        # `os.environ` as a side effect of some *other* call resolving a cache path (RM100).
        # `@credential-where-read`: load it where it is read, so the credential path does not depend
        # on call order. `PharmVarClient` carries the same call with a comment describing the same
        # failure -- it was fixed there and not here. The live effect was silent: with a `.env`-only
        # key the rate gate below stayed at 1 request / 3 s instead of 10 / s, three times slower,
        # for a reason nothing reported.
        #
        # An exported variable and a test's neutralizing `""` both win over the file. `env_value` reads
        # the one key without exporting the rest of the `.env` into the host's environment (RM301).
        if self.api_key is None:
            self.api_key = env_value("NCBI_API_KEY") or None
        if self.email is None:
            self.email = env_value("JUST_DNA_CONTACT_EMAIL") or None
        self._interval()
        self._check()

    def _interval(self) -> float:
        if self.min_request_interval is None:
            self.min_request_interval = _KEYED_INTERVAL if self.api_key else _UNKEYED_INTERVAL
        return self.min_request_interval

    def _check(self) -> None:
        """Refuse a `batch_size` below 1, here and again where `esummary` reads it (RM455)."""
        check_batch_size(type(self).__name__, self.batch_size)

    def identity_params(self) -> dict[str, str]:
        """`tool`/`email`/`api_key`, omitting whatever is genuinely unknown."""
        params = {"tool": self.tool}
        if self.email:
            params["email"] = self.email
        if self.api_key:
            params["api_key"] = self.api_key
        return params


@dataclass(frozen=True)
class SummaryAnswers:
    """E-utilities records and the source of each answer, keyed by UID."""

    #: The same records as esummary, including per-record errors. A withheld UID has no entry here.
    records: dict[str, JsonDict]
    #: True for a store hit, False for a request, None when the client cannot say.
    replayed: dict[str, bool | None]


class _SummaryClient(Protocol):
    def esummary(self, db: str, ids: list[str]) -> dict[str, JsonDict]: ...


@runtime_checkable
class _ReportsReplay(Protocol):
    def esummary_answers(self, db: str, ids: list[str]) -> SummaryAnswers: ...


def _read_summary(client: _SummaryClient, db: str, ids: list[str]) -> SummaryAnswers:
    """Keep callers that supply only esummary on their own transport, with source unknown."""
    # A subclass overriding only esummary inherits a method that would bypass its override.
    legacy_override = (
        isinstance(client, EutilsClient)
        and type(client).esummary is not EutilsClient.esummary
        and type(client).esummary_answers is EutilsClient.esummary_answers
    )
    if not legacy_override and isinstance(client, _ReportsReplay):
        return client.esummary_answers(db, ids)
    return SummaryAnswers(records=client.esummary(db, ids), replayed=dict.fromkeys(ids))


@dataclass
class EutilsClient:
    """Batched, paced esummary access. Reused across a pass, so one gate covers every request."""

    settings: EutilsSettings = field(default_factory=EutilsSettings)
    gate: PacingGate | None = None
    _client: httpx.Client | None = None

    def __post_init__(self) -> None:
        # NCBI's budget is per key or per address, never per client (RM418): a client built without a
        # gate takes the process's, so the rsID check and the literature pass running at once share it.
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = _service_gate(_EUTILS_SERVICE, self.settings._interval())
        return self.gate

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.settings.timeout, follow_redirects=True)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "EutilsClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(4),
        wait=_jittered_backoff(base=1.0, cap=20.0),
        # A 5xx or a 429 only (RM354): a permanent 4xx answers the same on every attempt.
        retry=retry_if_transient(EutilsRateLimitedError),
        reraise=True,
    )
    def _request(self, path: str, params: dict[str, str]) -> JsonDict:
        """The retrying half, kept separate so the translation below sits *outside* the retry.

        Same split as `cpic._request` and `gnomad._request`, and for the same reason: the predicate
        above tests `httpx.HTTPStatusError`, so translating in here would make every failure a
        first-and-final attempt.

        A 429 is retried on top of the gate — the gate is what should normally prevent it, so one
        getting through means another process shares this IP or NCBI is stricter than advertised, and
        backing off is the only correct response. That branch stays **inside** this method and
        **before** `raise_for_status()`, since `EutilsRateLimitedError` is what the predicate matches.
        """
        self._pace().wait()
        url = f"{self.settings.base_url.rstrip('/')}/{path}"
        try:
            response = self._http().get(url, params={**self.settings.identity_params(), **params})
        except httpx.TransportError as exc:
            _scrub_transport_error(exc, self.settings.api_key)
            raise
        # Before anything reads the URL back: `raise_for_status`, `retired_message`, the retry log
        # and every handler that quotes the error all print `response.request.url` (RM526).
        _mask_key(response.request, self.settings.api_key)
        if response.status_code == 429:
            raise EutilsRateLimitedError("NCBI returned HTTP 429 (rate limited)")
        response.raise_for_status()
        payload: JsonDict = response.json()
        return payload

    def _get(self, path: str, params: dict[str, str]) -> JsonDict:
        """Every way this client can fail, spelled as `EutilsError` (RM97).

        `@client-exception-contract`: retry, then translate, **both legs**. Only one leg was
        translated before — `raise_for_status()` sat between the two `try` blocks, so a body that
        would not parse became an `EutilsError` while a 5xx did not, and `HTTPStatusError` was in no
        retry list either. The transport leg was re-raised bare for the decorator and escaped raw
        once the attempts ran out.

        The live cost was the sharper of the two in this repair: `enrich()`'s `check_rsids` call has
        no handler at all, and `identifiers.check_rsids` only wraps a `finally: eutils.close()`, so a
        persistent dbSNP 5xx aborted the whole run with an httpx traceback the CLI cannot render —
        after every other pass had finished and before `resolution.csv` was written.
        """
        try:
            return _json_object(self._request(path, params), expected="an eutils reply")
        except UnexpectedJsonShape as exc:
            raise EutilsError(f"eutils returned an unreadable reply for {path}: {exc}") from exc
        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
            # Both kinds were masked inside `_request` (RM526, K2): a status error's request as it came
            # back, a transport failure's request and text as it was raised, so the retry log read them
            # masked too. A 410 quotes its body, which may echo the key: the redactor goes into the quote.
            raise_if_retired(
                exc,
                EutilsRetired,
                "NCBI eutils",
                redact=lambda text: _redact_key(text, self.settings.api_key),
            )
            raise EutilsError(
                f"eutils request failed: {_redact_key(str(exc), self.settings.api_key)}"
            ) from exc
        except ValueError as exc:
            raise EutilsError(f"eutils returned a non-JSON body for {path}: {exc}") from exc

    def _source(self, db: str) -> str:
        return f"{self.settings.base_url.rstrip('/')}?db={db}"

    def db_build(self, db: str) -> str | None:
        """The database's own build, once per run or standalone call."""

        def probe() -> str | None:
            try:
                payload = self._get("einfo.fcgi", {"db": db, "retmode": "json"})
                result = _json_object(payload.get("einforesult"), expected="einforesult")
                info = _json_array(result.get("dbinfo"), expected="dbinfo")
                if not info:
                    return None
                build = _json_text(
                    _json_object(info[0], expected="database").get("dbbuild"), expected="dbbuild"
                )
                return build if build and build.strip() else None
            except (EutilsError, UnexpectedJsonShape):
                return None

        return AnswerRun.current().release(self._source(db), probe)

    def esummary(self, db: str, ids: list[str]) -> dict[str, dict[str, JsonValue]]:
        """`uid -> record` across as many batches as `ids` needs, in first-occurrence order.

        Use `esummary_answers` for the source of each record alongside this mapping.

        Records carrying an `error` key are **kept, not dropped**: "NCBI has no summary for this uid"
        is the answer both callers came for, and discarding it would turn a detectable absence into an
        indistinguishable silence. Use `is_missing` to read it.
        """
        return self.esummary_answers(db, ids).records

    def esummary_answers(self, db: str, ids: list[str]) -> SummaryAnswers:
        """Return the esummary records and whether the answer store supplied each UID."""
        self.settings._check()  # a field may have been set since the settings were built (RM455)
        wanted = dedupe(i for i in ids if i)
        if not wanted:
            return SummaryAnswers(records={}, replayed={})
        with answer_run() as run:
            release = self.db_build(db) if run.store is not None else None
            answers = SourceAnswers(run, self._source(db), release)

        failure: UnexpectedJsonShape | None = None

        def summary_record(value: object) -> JsonDict | None:
            nonlocal failure
            try:
                record = _json_object(value, expected="a summary record")
                _json_text(record.get("error"), expected="summary error")
                if db == "snp":
                    for field_name in ("snp_id", "merged_sort"):
                        cell = record.get(field_name)
                        if not isinstance(cell, str):
                            _json_number(cell, expected=field_name, integer=True)
                    for field_name in ("chrpos", "spdi"):
                        _json_text(record.get(field_name), expected=field_name)
                elif db == "pubmed":
                    for field_name in ("title", "fulljournalname", "sortfirstauthor", "pubdate"):
                        _json_text(record.get(field_name), expected=field_name)
                    for raw in _json_array(
                        record.get("articleids"), expected="articleids", null_as_empty=True
                    ):
                        item = _json_object(raw, expected="an article identifier")
                        for field_name in ("idtype", "value"):
                            _json_text(
                                item.get(field_name), expected=f"articleids.{field_name}", nullable=False
                            )
                return record
            except UnexpectedJsonShape as exc:
                failure = exc
                return None

        # A malformed replay is withheld for this call. Only a store miss goes to the network.
        stored = answers.read(wanted)
        out = {uid: record for uid, value in stored.items() if (record := summary_record(value)) is not None}
        missing = [uid for uid in wanted if uid not in stored]
        for batch in batched(missing, self.settings.batch_size):
            answers.asked(len(batch))
            payload = self._get("esummary.fcgi", {"db": db, "id": ",".join(batch), "retmode": "json"})
            result = payload.get("result") if isinstance(payload, dict) else None
            if result is None and _invalid_uid_envelope(payload):
                # NCBI's answer for a batch of only invalid or nonexistent uids: no summary block, and
                # an `esummaryresult` naming them. An answer, so every uid is "no such document".
                result = {"uids": []}
            if not isinstance(result, dict) or not isinstance(uids := result.get("uids"), list):
                # A 200 whose JSON is not a summary — NCBI's `{"error": …}` envelope (a throttle or an
                # API-key refusal), or a schema it changed — answered nothing about any uid in the batch.
                # Reading it as "no such document" for every uid stamped `absent` on live rsIDs and
                # `not_found` on real PMIDs (RM361); it is the could-not-ask type instead.
                # Scrubbed before the cut (K2): NCBI's refusal may echo the key, and from here the text
                # reaches `rsid_unanswered`'s detail and `verification.json`.
                said = " ".join(_redact_key(str(payload), self.settings.api_key).split())[:200]
                raise EutilsError(f"eutils answered esummary for {db} with no summary block: {said}")
            try:
                for listed in uids:
                    _json_text(listed, expected="a uids entry", nullable=False)
            except UnexpectedJsonShape as exc:
                raise EutilsError(f"eutils esummary for {db}: {exc}") from exc
            storable = {}
            for uid in batch:
                if uid in result:
                    record = summary_record(result[uid])
                    if record is None:
                        continue
                    out[uid] = record
                    absent = is_missing(record)
                    if absent or (record and "error" not in record):
                        storable[uid] = (record, absent)
                else:
                    # Preserve the client's normalized answer. A malformed entry, or a uid listed
                    # as present with no record attached, cannot establish a persistent negative.
                    # A present malformed record is withheld above so its neighbours can still be stored.
                    missing_record: JsonDict = {"uid": uid, "error": NO_SUMMARY}
                    out[uid] = missing_record
                    if uid not in uids:
                        storable[uid] = (missing_record, True)
            if "error" not in payload and "error" not in result:
                answers.write(storable)
        if not out and failure is not None:
            raise EutilsError(f"eutils esummary for {db}: {failure}") from failure
        answered = [uid for uid in wanted if uid in out]
        return SummaryAnswers(
            records={uid: out[uid] for uid in answered},
            replayed={uid: uid in stored for uid in answered},
        )


def _invalid_uid_envelope(payload: object) -> bool:
    """Whether a 200 with no summary block is NCBI's "these uids are invalid" answer (RM361)."""
    said = payload.get("esummaryresult") if isinstance(payload, dict) else None
    if not isinstance(said, list) or not said:
        return False
    try:
        messages = [_json_text(item, expected="esummaryresult message", nullable=False) for item in said]
    except UnexpectedJsonShape as exc:
        raise EutilsError(f"eutils esummary: {exc}") from exc
    return all("invalid uid" in message.lower() for message in messages)


def is_missing(record: Mapping[str, object]) -> bool:
    """Whether an esummary record is NCBI's "no such document" answer rather than real data."""
    error = record.get("error")
    return bool(error) and NO_SUMMARY in str(error).lower()
