"""The shared eutils transport: rate budget, batching, and the per-record absence signal.

The pacing gate is exercised on a fake clock (no test really sleeps), and the "missing record" shape
is the one NCBI actually returns — a normal-looking entry carrying an `error` key — because that is
the whole basis of the existence checks built on top of this.
"""

import logging
from pathlib import Path

import httpcore  # noqa: F401  (registers httpcore's loggers, which the filter walk reads)
import httpx
import pytest
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.eutils import (
    NO_SUMMARY,
    EutilsClient,
    EutilsError,
    EutilsRateLimitedError,
    EutilsSettings,
    is_missing,
)
from just_dna_enricher.net import PacingGate

from enricher.tests.test_enrich_takes_clients import _online, _Resolver, _spec


class _Recorder:
    """A MockTransport that records every request and replays scripted JSON bodies."""

    def __init__(self, bodies: list[dict] | dict, status: int = 200) -> None:
        self.bodies = bodies if isinstance(bodies, list) else [bodies]
        self.status = status
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        body = self.bodies[min(len(self.requests) - 1, len(self.bodies) - 1)]
        return httpx.Response(self.status, json=body)


def _client(recorder: _Recorder, **settings) -> EutilsClient:
    client = EutilsClient(settings=EutilsSettings(**settings))
    client._client = httpx.Client(transport=httpx.MockTransport(recorder))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    return client


def _summary(**uids) -> dict:
    return {"result": {"uids": list(uids), **uids}}


# ── the rate budget, on a fake clock ────────────────────────────────────────────────────────────


def test_the_gate_honours_the_interval_without_really_sleeping() -> None:
    now = [0.0]
    slept: list[float] = []

    def sleeper(seconds: float) -> None:
        slept.append(seconds)
        now[0] += seconds

    gate = PacingGate(interval=1 / 3, clock=lambda: now[0], sleeper=sleeper)
    gate.wait()  # first call is free
    assert slept == []
    gate.wait()  # immediately after → waits the whole interval
    assert slept == [pytest.approx(1 / 3)]
    now[0] += 10.0
    gate.wait()  # long past the interval → no wait
    assert len(slept) == 1


def test_the_interval_follows_whether_an_api_key_is_available(monkeypatch) -> None:
    """NCBI allows 3/s unkeyed and 10/s keyed; claiming the keyed rate without a key is abuse.

    `setenv(VAR, "")`, never `delenv` (`@test-no-credential`, and `test_literature_terms.py` states
    the same rule beside its own fixture). This test used `delenv` and passed only because nothing
    had loaded `.env` yet -- RM100 made `EutilsSettings` load it where the key is read, so a developer
    with a real key in `.env` saw the unkeyed assertion fail. `load_dotenv` skips a variable that is
    merely present, and every reader here treats empty as absent, so an empty string is the only
    spelling of "no credential" that actually holds.
    """
    monkeypatch.setenv("NCBI_API_KEY", "")
    assert EutilsSettings().min_request_interval == pytest.approx(1 / 3)

    monkeypatch.setenv("NCBI_API_KEY", "not-a-real-key")
    keyed = EutilsSettings()
    assert keyed.min_request_interval == pytest.approx(1 / 10)
    assert keyed.identity_params()["api_key"] == "not-a-real-key"


def test_no_email_is_sent_when_none_is_configured(monkeypatch) -> None:
    """An invented address would misattribute the traffic to a real person."""
    monkeypatch.setenv("JUST_DNA_CONTACT_EMAIL", "")  # never `delenv` — see the test above
    params = EutilsSettings().identity_params()
    assert "email" not in params
    assert params["tool"] == "just-dna-enricher"


# ── batching and ordering ───────────────────────────────────────────────────────────────────────


def test_ids_are_batched_and_deduplicated_in_first_occurrence_order() -> None:
    recorder = _Recorder(_summary())
    client = _client(recorder, batch_size=2)
    ids = ["3", "1", "3", "2", "1", "4", "5"]  # 5 distinct → 3 batches of at most 2

    client.esummary("pubmed", ids)

    sent = [r.url.params["id"] for r in recorder.requests]
    assert sent == ["3,1", "2,4", "5"], "batches must preserve first-occurrence order"


# ── the absence signal, which is the point of the whole client ──────────────────────────────────


def test_a_missing_record_is_kept_rather_than_dropped() -> None:
    """ "NCBI has no summary for this uid" is the answer callers came for, not a failure to hide."""
    recorder = _Recorder(
        _summary(
            **{
                "29165669": {"uid": "29165669", "title": "A real paper"},
                "999999999": {"uid": "999999999", "error": "cannot get document summary"},
            }
        )
    )
    records = _client(recorder).esummary("pubmed", ["29165669", "999999999"])

    assert set(records) == {"29165669", "999999999"}
    assert not is_missing(records["29165669"])
    assert is_missing(records["999999999"])


def test_a_uid_absent_from_the_result_is_normalized_to_the_same_shape() -> None:
    """Two spellings of "not there" must not become two different outcomes for a caller."""
    recorder = _Recorder(_summary(**{"1": {"uid": "1", "title": "here"}}))
    records = _client(recorder).esummary("pubmed", ["1", "2"])

    assert is_missing(records["2"])
    assert NO_SUMMARY in records["2"]["error"]


# ── transport failures ──────────────────────────────────────────────────────────────────────────


def test_http_429_is_raised_as_a_rate_limit_after_retries() -> None:
    recorder = _Recorder({}, status=429)
    with pytest.raises(EutilsRateLimitedError):
        _client(recorder).esummary("snp", ["rs334"])
    assert len(recorder.requests) == 4, "tenacity should have retried three times"


def test_a_non_json_body_is_a_clear_error() -> None:
    def transport(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>maintenance</html>")

    client = EutilsClient()
    client._client = httpx.Client(transport=httpx.MockTransport(transport))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    with pytest.raises(EutilsError, match="non-JSON"):
        client.esummary("pubmed", ["1"])


# ── RM526: the NCBI key never reaches printed text ─────────────────────────────────────────────────
#
# A made-up key, never a real one: the point is that whatever value is configured stays out of every
# string a caller, a log or a pytest diagnostic can print.
_FAKE_KEY = "rm526fakekey0123456789abcdef"


def test_the_settings_never_print_their_key() -> None:
    settings = EutilsSettings(api_key=_FAKE_KEY)
    assert settings.api_key == _FAKE_KEY
    assert _FAKE_KEY not in repr(settings)
    assert _FAKE_KEY not in repr(EutilsClient(settings=settings).settings)


@pytest.mark.parametrize("status", [503, 410])
def test_a_failed_request_names_no_key(status: int, caplog: pytest.LogCaptureFixture) -> None:
    recorder = _Recorder({}, status=status)
    with caplog.at_level("DEBUG"), pytest.raises(EutilsError) as raised:
        _client(recorder, api_key=_FAKE_KEY).esummary("snp", ["rs334"])
    assert recorder.requests and all(
        request.url.params.get("api_key") == "REDACTED" for request in recorder.requests
    ), "the sent request is masked after sending, so the transport saw the real key first"
    # httpx's own INFO line ("HTTP Request: GET <url>") is logged before any response exists, so it
    # quotes the URL as sent; the filter on httpx's loggers redacts it (review round 2's K2), so every
    # record counts here, httpx's included.
    printed = [str(raised.value), repr(raised.value), *(r.getMessage() for r in caplog.records)]
    cause = raised.value.__cause__
    while cause is not None:
        printed.append(str(cause))
        cause = cause.__cause__
    assert not [text for text in printed if _FAKE_KEY in text]
    assert "api_key=REDACTED" in str(raised.value)


def test_the_key_is_still_sent() -> None:
    sent: list[str | None] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.params.get("api_key"))
        return httpx.Response(200, json=_summary())

    client = EutilsClient(settings=EutilsSettings(api_key=_FAKE_KEY))
    client._client = httpx.Client(transport=httpx.MockTransport(transport))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    client.esummary("snp", ["rs334"])
    assert sent == [_FAKE_KEY]


def test_a_transport_failure_names_no_key() -> None:
    def transport(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"refused for {request.url}", request=request)

    client = EutilsClient(settings=EutilsSettings(api_key=_FAKE_KEY))
    client._client = httpx.Client(transport=httpx.MockTransport(transport))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    with pytest.raises(EutilsError) as raised:
        client.esummary("snp", ["rs334"])
    cause = raised.value.__cause__
    assert isinstance(cause, httpx.ConnectError)
    assert _FAKE_KEY not in str(cause.request.url)


# ── K2 (0.12 review round 2): what RM526's mask could not reach ───────────────────────────────────
#
# RM526 masks the sent request's URL, but two copies are made before or beside that mask: httpx logs
# each request URL at INFO as it sends it, and a 200 `{"error": …}` envelope is quoted into the error
# text, from where it reaches `rsid_unanswered`'s detail and `verification.json`. Each test below
# runs at DEBUG and walks every text a reader could see: log records, the error and its cause chain,
# and the files a run writes.


def _texts(caplog: pytest.LogCaptureFixture, raised: BaseException | None = None) -> list[str]:
    texts = [record.getMessage() for record in caplog.records]
    error: BaseException | None = raised
    while error is not None:
        texts += [str(error), repr(error)]
        error = error.__cause__ or error.__context__
    return texts


def test_a_successful_request_logs_no_key(caplog: pytest.LogCaptureFixture) -> None:
    recorder = _Recorder(_summary(**{"334": {"uid": "334"}}))
    with caplog.at_level(logging.DEBUG):
        _client(recorder, api_key=_FAKE_KEY).esummary("snp", ["rs334"])
    assert any(r.name == "httpx" and "HTTP Request" in r.getMessage() for r in caplog.records)
    assert not [text for text in _texts(caplog) if _FAKE_KEY in text]
    assert any("api_key=REDACTED" in r.getMessage() for r in caplog.records if r.name == "httpx")


def test_every_transport_logger_carries_the_redacting_filter() -> None:
    """Derived from the logging registry: a logger's filter never sees a child logger's records."""
    names = ["httpx", *(n for n in logging.Logger.manager.loggerDict if n.split(".")[0] == "httpcore")]
    assert "httpcore.http11" in names, "importing httpcore registers its loggers"
    unfiltered = [
        name
        for name in names
        if not any(type(f).__name__ == "_KeyRedactingFilter" for f in logging.getLogger(name).filters)
    ]
    assert unfiltered == []


@pytest.mark.parametrize("offset", [0, 185], ids=["head", "across-the-quote-cut"])
def test_a_quoted_error_envelope_names_no_key(offset: int, caplog: pytest.LogCaptureFixture) -> None:
    """NCBI's 200 `{"error": …}` envelope may echo the key; the quote is scrubbed before it is cut,
    so a key straddling the 200-character cut leaves no prefix of itself either."""
    envelope = {"error": "x" * offset + f"API key invalid: {_FAKE_KEY}", "api-key": _FAKE_KEY}
    with caplog.at_level(logging.DEBUG), pytest.raises(EutilsError) as raised:
        _client(_Recorder(envelope), api_key=_FAKE_KEY).esummary("snp", ["rs334"])
    assert "no summary block" in str(raised.value)
    assert not [text for text in _texts(caplog, raised.value) if _FAKE_KEY[:12] in text]


def test_a_transport_message_quoting_the_url_names_no_key(caplog: pytest.LogCaptureFixture) -> None:
    """The retry policy logs each attempt's error before `_get` translates it, so the scrub sits inside it."""

    def transport(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"refused for {request.url}", request=request)

    client = EutilsClient(settings=EutilsSettings(api_key=_FAKE_KEY))
    client._client = httpx.Client(transport=httpx.MockTransport(transport))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    with caplog.at_level(logging.DEBUG), pytest.raises(EutilsError) as raised:
        client.esummary("snp", ["rs334"])
    assert any("attempt" in r.getMessage() for r in caplog.records), "the retry policy logged its attempts"
    assert not [text for text in _texts(caplog, raised.value) if _FAKE_KEY in text]


def test_a_retired_endpoint_quoting_the_key_names_no_key() -> None:
    def transport(request: httpx.Request) -> httpx.Response:
        return httpx.Response(410, text=f"gone; your key {_FAKE_KEY} is no longer needed")

    client = EutilsClient(settings=EutilsSettings(api_key=_FAKE_KEY))
    client._client = httpx.Client(transport=httpx.MockTransport(transport))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    with pytest.raises(EutilsError) as raised:
        client.esummary("snp", ["rs334"])
    assert "HTTP 410" in str(raised.value)
    assert _FAKE_KEY not in str(raised.value)


def test_an_enrich_run_writes_no_key(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """The whole path: the envelope reaches `rsid_unanswered`'s detail and `verification.json`."""
    envelope = {"error": f"API key invalid: {_FAKE_KEY}"}
    eutils = _client(_Recorder(envelope), api_key=_FAKE_KEY, email=None)
    spec = _spec(tmp_path)
    with caplog.at_level(logging.DEBUG):
        _online(spec, tmp_path, clients=LookupClients(ensembl=_Resolver(), eutils=eutils), verify_rsids=True)
    written = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}
    record = spec / "verification.json"
    assert record in written and b"no summary block" in written[record], "the envelope reached the record"
    assert [path for path, body in written.items() if _FAKE_KEY.encode() in body] == []
    assert not [text for text in _texts(caplog) if _FAKE_KEY in text]
