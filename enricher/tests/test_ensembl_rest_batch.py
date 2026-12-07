"""Live Ensembl asks many rsIDs per request, and each gets exactly the answer its GET would (RM401, S133).

Before RM401 the live link and the placement witness sent one GET per rsID, and a re-derivation spent 599
of one module's 672 s on 59 cold GETs. `POST /variation/:species` takes up to 200 ids. Its 200 answer was
probed on 2026-11-07 before anything was built (`@probe-the-real-file`), and the mock below answers in
the shapes the probe saw:

* an rsID with a record is a key of the answer;
* a **merged** rsID is not: its record is keyed by the current id and lists the asked one in `synonyms`
  (`rs8192284` came back as `rs2228145`), while its GET answers 200 with that same record;
* an rsID with **no record is left out**, with no failure field (a batch of only such ids is `200 {}`),
  while its GET answers 400, RM361's no-record arm.

So an omission is never read as "no record" (`@unreachable-not-absent`): the rsID is asked by GET. A
failed batch, a POST 400 included, is could-not-ask for every rsID in it, never a negative. A batch size of
1 is the off-switch (`@off-switch-needs-a-probe`), and it reproduces the one-GET-per-rsID pattern exactly.
"""

import json
import logging
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import httpx
import pytest
from just_dna_enricher.answer_store import AnswerStore, StoreSetting
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentResult, enrich
from just_dna_enricher.ensembl import (
    _REST_BATCH_CEILING,
    BatchResolver,
    EnsemblResolver,
    EnsemblSettings,
    _batch_records,
    _RestBatchWitness,
)
from just_dna_enricher.net import RETRY_ATTEMPTS_ENV, PacingGate
from just_dna_enricher.sequences import DEFAULT_SEQREPO_URI, SequenceProxy
from just_dna_format.vrs import refget_accession
from typer.testing import CliRunner


def _mapping(chrom: str, start: int, allele_string: str) -> dict:
    return {
        "assembly_name": "GRCh38",
        "seq_region_name": chrom,
        "start": start,
        "end": start,
        "allele_string": allele_string,
    }


#: Ensembl's records by current name, with the merged ids each lists as synonyms.
_RECORDS = {
    "rs1801133": {"name": "rs1801133", "mappings": [_mapping("1", 11796321, "G/A")], "synonyms": []},
    "rs2228145": {
        "name": "rs2228145",
        "mappings": [_mapping("1", 154454494, "A/C")],
        "synonyms": ["rs8192284"],
    },
    "rs429358": {"name": "rs429358", "mappings": [_mapping("19", 44908684, "T/C")], "synonyms": []},
    # RM400 and RM271 inside a batch: a patch-contig mapping and a no-variation one are not loci.
    "rs5": {
        "name": "rs5",
        "mappings": [_mapping("17", 100, "C/T"), _mapping("HSCHR17_1_CTG5", 9, "C/T")],
        "synonyms": [],
    },
    "rs6": {"name": "rs6", "mappings": [_mapping("1", 200, "dbSNP_novariation")], "synonyms": []},
}


def _record_for(rsid: str) -> dict | None:
    if rsid in _RECORDS:
        return _RECORDS[rsid]
    return next((r for r in _RECORDS.values() if rsid in r["synonyms"]), None)


class _Ensembl:
    """REST's two shapes, as probed. `post_status` fails every POST with that status."""

    def __init__(self, post_status: int = 200) -> None:
        self.post_status = post_status
        self.requests: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            ids = json.loads(request.content)["ids"]
            self.requests.append(f"POST {len(ids)}")
            if self.post_status != 200:
                return httpx.Response(self.post_status, text="No server is available to handle this request.")
            found = {rsid: _record_for(rsid) for rsid in ids}
            return httpx.Response(200, json={r["name"]: r for r in found.values() if r is not None})
        rsid = request.url.path.rsplit("/", 1)[-1]
        self.requests.append(f"GET {rsid}")
        record = _record_for(rsid)
        if record is None:
            return httpx.Response(400, json={"error": f"No variation found for ID '{rsid}'"})
        return httpx.Response(200, json=record)


def _resolver(
    server: Callable[[httpx.Request], httpx.Response], batch_size: int | None = None
) -> EnsemblResolver:
    settings = EnsemblSettings() if batch_size is None else EnsemblSettings(batch_size=batch_size)
    resolver = EnsemblResolver(settings=settings, gate=PacingGate(interval=0.0))
    resolver._client = httpx.Client(transport=httpx.MockTransport(server))
    resolver._read_base = lambda _chrom, _pos: None
    return resolver


@pytest.fixture(autouse=True)
def _quiet(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _seconds: None)  # tenacity's backoff
    monkeypatch.setenv(RETRY_ATTEMPTS_ENV, "")  # set, not deleted: a `.env` value would raise the floor


_ASKED = ["rs1801133", "rs8192284", "rs99999999999", "rs429358", "rs5", "rs6"]


def test_a_batch_answers_each_rsid_as_its_get_would() -> None:
    batched_server, single_server = _Ensembl(), _Ensembl()
    batched = dict(_resolver(batched_server)._resolve_rsids_rest(_ASKED))
    single = dict(_resolver(single_server, batch_size=1)._resolve_rsids_rest(_ASKED))
    assert batched == single
    assert batched["rs8192284"] == (
        [{"chrom": "1", "start": 154454494, "ref": "A", "alts": "C"}],
        "ensembl-rest",
    )
    assert batched["rs99999999999"] == ([], "ensembl-rest")  # the GET's 400, never the omission
    assert batched["rs5"] == ([{"chrom": "17", "start": 100, "ref": "C", "alts": "T"}], "ensembl-rest")
    assert batched["rs6"] == ([], "ensembl-rest")
    # One POST, and one GET for the one rsID the batch left out; the off-switch is a GET per rsID.
    assert batched_server.requests == ["POST 6", "GET rs99999999999"]
    assert single_server.requests == [f"GET {rsid}" for rsid in _ASKED]


def test_an_rsid_a_batch_leaves_out_is_asked_by_get_never_written_as_no_record() -> None:
    """The omission does not say why. Here the batch leaves out an rsID its GET answers: reading the
    omission as "no record" would write `[]` (a `not_found` row) for a placed variant."""

    class _Omitting(_Ensembl):
        def __call__(self, request: httpx.Request) -> httpx.Response:
            response = super().__call__(request)
            if request.method == "POST":
                body = {k: v for k, v in json.loads(response.content).items() if k != "rs429358"}
                return httpx.Response(200, json=body)
            return response

    server = _Omitting()
    answers = dict(_resolver(server)._resolve_rsids_rest(["rs1801133", "rs429358"]))
    assert answers["rs429358"] == (
        [{"chrom": "19", "start": 44908684, "ref": "T", "alts": "C"}],
        "ensembl-rest",
    )
    assert server.requests == ["POST 2", "GET rs429358"]


def test_the_answers_come_back_in_the_order_asked_with_the_asked_rsid_as_the_key() -> None:
    answers = list(_resolver(_Ensembl())._resolve_rsids_rest(_ASKED))
    assert [rsid for rsid, _answer in answers] == _ASKED  # rs8192284 is never renamed rs2228145


def test_the_no_variation_rsid_is_collected_as_its_get_collects_it() -> None:
    resolver = _resolver(_Ensembl())
    dict(resolver._resolve_rsids_rest(_ASKED))
    assert resolver.non_nucleotide_rsids == {"rs6"}


def test_the_absence_column_agrees_with_each_resolved_answer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "store"
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(path))
    server = _Ensembl()

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            return httpx.Response(200, json={"releases": [116]})
        return server(request)

    answers = dict(_resolver(handle).resolve_rsids_batched(_ASKED))
    with closing(sqlite3.connect(path)) as db:
        absent = {
            key.rsplit("/", 1)[1] for (key,) in db.execute("SELECT request_key FROM answers WHERE absent")
        }
    assert absent == {rsid for rsid, (loci, _) in answers.items() if loci == []}
    server.requests.clear()
    warm = _resolver(handle)
    assert dict(warm.resolve_rsids_batched(_ASKED)) == answers
    assert warm.non_nucleotide_rsids == {"rs6"}
    assert server.requests == []


def test_two_records_naming_an_rsid_send_it_to_the_get() -> None:
    payload = {
        "rs10": {"name": "rs10", "synonyms": ["rs7"]},
        "rs11": {"name": "rs11", "synonyms": ["rs7"]},
        "rs12": {"name": "rs12", "synonyms": ["rs8"]},
        "rs13": ["not a record"],
    }
    assert _batch_records(payload, ["rs7", "rs8", "rs10", "rs13", "rs14"]) == {
        "rs8": payload["rs12"],
        "rs10": payload["rs10"],
    }


@pytest.mark.parametrize("status", [503, 400, 429])
def test_a_failed_batch_is_could_not_ask_for_every_rsid_never_a_negative(
    status: int, caplog: pytest.LogCaptureFixture
) -> None:
    """A POST 400 is not the GET's 400: it says nothing about any one rsID, so nobody was answered."""
    server = _Ensembl(post_status=status)
    with caplog.at_level(logging.WARNING):
        answers = dict(_resolver(server)._resolve_rsids_rest(_ASKED))
    assert answers == dict.fromkeys(_ASKED, (None, None))
    assert all(request.startswith("POST") for request in server.requests)  # no GET fallback in an outage
    assert any("V1 REST batch of 6 rsID(s) failed" in r.getMessage() for r in caplog.records)


def test_a_transport_failure_is_could_not_ask_for_every_rsid() -> None:
    def dead(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("The read operation timed out", request=request)

    resolver = EnsemblResolver(gate=PacingGate(interval=0.0))
    resolver._client = httpx.Client(transport=httpx.MockTransport(dead))
    assert dict(resolver._resolve_rsids_rest(["rs1", "rs2"])) == {"rs1": (None, None), "rs2": (None, None)}


def test_batches_are_cut_at_the_settings_size_and_ensembls_ceiling_is_accepted() -> None:
    """The default is 20; Ensembl's ceiling, 200, is a legal setting, and one above it is refused when the
    settings are built (RM404, `test_enrich_takes_clients.py`), so nothing here is clamped."""
    server = _Ensembl()
    asked = [f"rs{n}" for n in range(1000, 1045)]
    dict(_resolver(server)._resolve_rsids_rest(asked))
    posts = [r for r in server.requests if r.startswith("POST")]
    assert posts == ["POST 20", "POST 20", "POST 5"]
    server = _Ensembl()
    dict(
        _resolver(server, batch_size=_REST_BATCH_CEILING)._resolve_rsids_rest(
            [f"rs{n}" for n in range(1000, 1250)]
        )
    )
    assert [r for r in server.requests if r.startswith("POST")] == [f"POST {_REST_BATCH_CEILING}", "POST 50"]


def test_the_next_batch_waits_until_every_answer_of_the_one_before_is_taken() -> None:
    """What lets the live link journal each answer before the next request (minute 29 recoverable)."""
    server = _Ensembl()
    answers = _resolver(server, batch_size=2)._resolve_rsids_rest(["rs1801133", "rs429358", "rs2228145"])
    next(answers)
    assert server.requests == ["POST 2"]
    next(answers)
    assert server.requests == ["POST 2"]
    next(answers)
    assert server.requests == ["POST 2", "POST 1"]


def test_a_throttle_past_the_ceiling_holds_the_batches_after_it() -> None:
    server = _Ensembl()

    def throttled(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and not server.requests:
            server.requests.append("POST throttled")
            return httpx.Response(429, headers={"Retry-After": "3600"})
        return server(request)

    resolver = EnsemblResolver(settings=EnsemblSettings(batch_size=2), gate=PacingGate(interval=0.0))
    resolver._client = httpx.Client(transport=httpx.MockTransport(throttled))
    answers = dict(resolver._resolve_rsids_rest(["rs1801133", "rs429358", "rs2228145"]))
    assert answers == dict.fromkeys(["rs1801133", "rs429358", "rs2228145"], (None, None))
    assert server.requests == ["POST throttled"]  # the second batch was never sent


@pytest.mark.parametrize("batch_timeout", [None, 300.0])
def test_the_resolver_has_both_batch_capabilities_and_a_post_timeout_of_its_own(
    batch_timeout: float | None,
) -> None:
    resolver = EnsemblResolver()
    assert isinstance(resolver, BatchResolver) and isinstance(resolver, _RestBatchWitness)
    seen: list[httpx.Timeout] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(httpx.Timeout(**request.extensions["timeout"]))
        return httpx.Response(200, json={})

    settings = EnsemblSettings() if batch_timeout is None else EnsemblSettings(batch_timeout=batch_timeout)
    resolver = EnsemblResolver(settings=settings, gate=PacingGate(interval=0.0))
    resolver._client = httpx.Client(transport=httpx.MockTransport(handler))
    next(resolver._resolve_rsids_rest(["rs1", "rs2"]))
    expected = 120.0 if batch_timeout is None else batch_timeout  # the 0.8 line's fixed 120 s is the default
    assert seen[0].read == expected and seen[0].connect == resolver.settings.timeout


_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)


class _OneAtATime:
    """A host's resolver written before RM401: `resolve_rsid` alone, no batch capability."""

    def __init__(self, inner: EnsemblResolver) -> None:
        self.inner = inner

    def resolve_rsid(self, rsid: str):
        return self.inner.resolve_rsid(rsid)


@pytest.mark.usefixtures("no_ambient_caches")
@pytest.mark.parametrize("batching", [True, False])
def test_the_live_link_asks_its_misses_in_one_batch_and_a_host_resolver_one_at_a_time(
    tmp_path: Path, batching: bool
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (spec / "variants.csv").write_text(
        "rsid,genotype,state,conclusion\nrs1801133,A/G,risk,c\nrs8192284,A/C,risk,c\nrs99999999999,A/G,risk,c\n",
        encoding="utf-8",
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs1801133,9545397\n", encoding="utf-8")
    server = _Ensembl()
    ours = _resolver(server)
    result = enrich(
        spec,
        ensembl_cache=tmp_path / "no-snapshot",
        clinvar_cache=tmp_path / "no-snapshot",
        resolver=ours if batching else _OneAtATime(ours),
        use_gnomad=False,
        download=False,
        verify_ref=False,
        verify_rsids=False,
        verify_clinsig=False,
        verify_datasets=False,
    )
    asked = [r for r in server.requests if r != "GET data"]  # `/info/data`, the release label
    if batching:
        assert asked == ["POST 3", "GET rs99999999999"]
    else:
        assert asked == ["GET rs1801133", "GET rs8192284", "GET rs99999999999"]
    placed = {row.rsid: (row.chrom, row.start) for row in result.rows if row.status != "not_found"}
    assert placed == {"rs1801133": ("1", 11796321), "rs8192284": ("1", 154454494)}
    assert result.unreachable_rsids == []


@pytest.mark.usefixtures("no_ambient_caches")
def test_shared_resolver_rechecks_release_and_reports_only_this_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    release = [116]
    subjects = ["rs1801133", "rs8192284", "rs99999999999"]
    server = _Ensembl()
    posts: list[list[str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            server.requests.append("release")
            return httpx.Response(200, json={"releases": release})
        if request.method == "POST":
            posts.append(json.loads(request.content)["ids"])
        return server(request)

    resolver = _resolver(handle)
    (tmp_path / "module_spec.yaml").write_text(_YAML)
    (tmp_path / "studies.csv").write_text("rsid,pmid\nrs1801133,9545397\n")
    path = tmp_path / "host.sqlite"
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(path))
    caplog.set_level(logging.INFO)

    def run(ids: list[str], answer_store: StoreSetting = None) -> EnrichmentResult:
        (tmp_path / "variants.csv").write_text(
            "rsid,genotype,state,conclusion\n" + "".join(f"{rsid},A/G,risk,c\n" for rsid in ids)
        )
        server.requests.clear()
        posts.clear()
        return enrich(
            tmp_path,
            resolver=resolver,
            write=False,
            download=False,
            use_gnomad=False,
            verify_ref=False,
            verify_datasets=False,
            verify_clinsig=False,
            verify_rsids=False,
            answer_store=answer_store,
        )

    run(subjects, answer_store=False)
    assert not path.exists() and posts == [subjects]
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", "")
    cold = run(subjects, answer_store=path)
    assert server.requests == ["release", f"POST {len(subjects)}", f"GET {subjects[-1]}"]
    warm = run(subjects, answer_store=AnswerStore(path))
    assert server.requests == ["release"]
    assert warm.rows == cold.rows
    (usage,) = warm.answer_usage
    assert (usage.source, usage.release, usage.stored, usage.live) == (
        resolver.settings.rest_endpoint,
        "ensembl_116",
        len(subjects),
        0,
    )
    assert str(usage) in caplog.text
    extra = ["rs429358"]
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(path))
    mixed = run(subjects + extra)
    assert posts == [extra]
    assert [(u.stored, u.live) for u in mixed.answer_usage] == [(len(subjects), len(extra))]
    release[:] = [117]
    moved = run(subjects + extra)
    assert posts == [subjects + extra]
    assert [(u.release, u.stored, u.live) for u in moved.answer_usage] == [
        ("ensembl_117", 0, len(subjects + extra))
    ]
    release.clear()
    for _ in range(2):
        unknown = run(subjects)
        assert posts == [subjects] and server.requests.count("release") == 1
        assert unknown.answer_usage[0].release is None


@pytest.mark.parametrize(
    "body,status",
    [
        ({}, 200),
        ({"error": "service unavailable"}, 200),
        ({"error": "request refused"}, 400),
        ({"mappings": [_mapping("1", 11796321, "-/A")]}, 200),
        ({"mappings": [_mapping("1", 11796321, "-/A"), _mapping("1", 11796321, "A/G")]}, 200),
    ],
)
def test_a_failed_or_partly_anchored_get_is_not_replayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: dict, status: int
) -> None:
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(tmp_path / "store"))
    rsid = "rs1801133"
    paths: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.url.path == "/info/data":
            return httpx.Response(200, json={"releases": [116]})
        return httpx.Response(status, json=body)

    for _ in range(2):
        _resolver(handle).resolve_rsid(rsid)
    assert paths == ["/info/data", f"/variation/human/{rsid}"] * 2


@pytest.mark.usefixtures("no_ambient_caches")
@pytest.mark.parametrize("bypass", ["command-flag", "global-flag", "environment"])
def test_cli_enrich_shows_store_counts_and_can_bypass_an_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bypass: str
) -> None:
    store = tmp_path / "store.sqlite"
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(store))
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.ensure_snapshot", lambda *_: None)
    subjects = ["rs1801133", "rs429358"]
    (tmp_path / "module_spec.yaml").write_text(_YAML)
    variants = []
    ref_by_accession = {}
    for rsid in subjects:
        mapping = _RECORDS[rsid]["mappings"][0]
        alleles = mapping["allele_string"].split("/")
        genotype = "/".join(sorted(alleles))
        variants.append(f"{rsid},{genotype},risk,c\n")
        accession = refget_accession(mapping["seq_region_name"])
        assert accession is not None
        ref_by_accession[accession] = alleles[0]
    (tmp_path / "variants.csv").write_text("rsid,genotype,state,conclusion\n" + "".join(variants))

    class Proxy:
        def get_sequence(self, name: str, start: int, end: int) -> str:
            return ref_by_accession[name.removeprefix("ga4gh:")] * (end - start)

    monkeypatch.setattr(
        "just_dna_enricher.cli.pass_commands.sequence_source", lambda *_: SequenceProxy(_proxy=Proxy())
    )
    server = _Ensembl()

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            return httpx.Response(200, json={"releases": [116]})
        return server(request)

    http = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(EnsemblResolver, "_http", lambda self: http)
    args = [
        "enrich",
        str(tmp_path),
        "--rederive",
        "--no-gnomad",
        "--no-clinvar",
        "--no-vrs",
        "--no-verify-clinsig",
        "--no-verify-rsids",
        "--no-verify-datasets",
    ]
    endpoint = EnsemblSettings().rest_endpoint
    runner = CliRunner()
    for live in (True, False):
        server.requests.clear()
        result = runner.invoke(app, args)
        assert result.exit_code == 0, (result.output, result.exception)
        assert server.requests == ([f"POST {len(subjects)}"] if live else [])
        assert {line for line in result.stdout.splitlines() if line.startswith("Answer store ")} == {
            f"Answer store {endpoint} release=ensembl_116 stored={0 if live else len(subjects)} "
            f"live={len(subjects) if live else 0}",
            *(
                f"Answer store {DEFAULT_SEQREPO_URI} release={accession} stored={int(not live)} live={int(live)}"
                for accession in ref_by_accession
            ),
        }

    if bypass == "environment":
        monkeypatch.setenv("JUST_DNA_ANSWER_STORE", "")
    elif bypass == "command-flag":
        args.append("--no-answer-store")
    else:
        args.insert(0, "--no-answer-store")
    server.requests.clear()
    result = runner.invoke(app, args)
    assert result.exit_code == 0, (result.output, result.exception)
    assert server.requests == [f"POST {len(subjects)}"]
    assert [line for line in result.stdout.splitlines() if line.startswith("Live lookups")] == [
        f"Live lookups (answer store off) {endpoint} live={len(subjects)}",
        f"Live lookups (answer store off) {DEFAULT_SEQREPO_URI} live={len(ref_by_accession)}",
    ]
    assert not any(line.startswith("Answer store ") for line in result.stdout.splitlines())


@pytest.mark.parametrize("batch_size", [1, 2])
def test_each_batched_call_owns_one_release_even_when_iterators_overlap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, batch_size: int
) -> None:
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(tmp_path / "answers.sqlite3"))
    server = _Ensembl()
    releases = iter([116, 117])
    subjects = ["rs1801133", "rs429358"]

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            server.requests.append("release")
            return httpx.Response(200, json={"releases": [next(releases)]})
        return server(request)

    resolver = _resolver(handle, batch_size=batch_size)
    first = resolver.resolve_rsids_batched(subjects)
    head = next(first)
    assert dict(resolver.resolve_rsids_batched(subjects)) == dict([head, *first])
    assert server.requests.count("release") == 2
    store = AnswerStore(tmp_path / "answers.sqlite3")
    expected = {f"/variation/human/{rsid}": _RECORDS[rsid] for rsid in subjects}
    for label in ["ensembl_116", "ensembl_117"]:
        assert store.read(resolver.settings.rest_endpoint, label, list(expected)) == expected
