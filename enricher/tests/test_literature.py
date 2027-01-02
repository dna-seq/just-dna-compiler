"""The literature pass — existence, identifier agreement, and honestly-partial fulltext coverage.

Every payload here is **recorded from the live services**, not written by hand, and the recordings
carry three quirks a fabricated fixture would have smoothed over:

* PMID 99999999 comes back from PubMed as a normal-looking record with an `error` key — the basis of
  the existence check. It is eight digits rather than a rounder nine because `spec.PMID_PATTERN` caps
  a PMID at eight, so a nine-digit id cannot even be authored; and it was *checked* against the live
  service rather than assumed absent, per the `rs999999999` sampling trap in CLAUDE.md;
* PMID 12345678 is a **real, indexed** PubMed record that is *not in PMC*, so it is retrievable-no /
  exists-yes. Conflating those two is the mistake this pass is built to avoid;
* Europe PMC, asked about all three, returns **two results and silently omits the third** — no error,
  no marker. That is why PubMed decides existence and Europe PMC only decides retrievability.
"""

import csv
import json
import time
from functools import partial
from pathlib import Path
from typing import Any

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler import manifest as compiler_manifest
from just_dna_enricher import literature
from just_dna_enricher.cli import app, pass_commands
from just_dna_enricher.eutils import EutilsClient, EutilsSettings
from just_dna_enricher.literature import (
    CrossrefClient,
    EuropePmcClient,
    FulltextRetired,
    FulltextUnavailable,
    LiteratureEnrichmentError,
    LiteratureResult,
    LiteratureUnavailable,
    PmcBiocClient,
    crossref_bibliographic,
    enrich_literature,
    extract_bioc_text,
    extract_text,
    quote_matches,
    regex_matches,
)
from just_dna_enricher.net import PacingGate
from just_dna_format import verification as verification_module
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.literature import LiteratureRow, compare_quote_titles, quote_digest
from just_dna_format.spec import StudyRow
from just_dna_format.verification import read_verification
from typer.testing import CliRunner


@pytest.fixture(autouse=True)
def _cheap_proof_of_work(monkeypatch):
    """8 bits instead of 20: the pass attests on its way out and these cases are not about the work."""
    monkeypatch.setattr(verification_module, "VERIFICATION_DIFFICULTY_BITS", 8)


_ASSETS = Path(__file__).resolve().parents[2] / "assets"
_ESUMMARY = json.loads((_ASSETS / "pubmed_esummary_payload.json").read_text())
_EPMC_SEARCH = json.loads((_ASSETS / "europepmc_search_payload.json").read_text())
_FULLTEXT_XML = (_ASSETS / "europepmc_fulltext_PMC5753237.xml").read_text()
_CROSSREF = json.loads((_ASSETS / "crossref_works_payload.json").read_text())
# PMC's BioC service, recorded 2026-09-24 and trimmed to a handful of passages (reference entries kept
# so the test can show they are dropped): the ClinVar paper the suite already uses, the Kunkle 2019
# author manuscript S110 was about, and the service's 200 "no copy" answer for an article outside it.
_BIOC_CLINVAR = json.loads((_ASSETS / "pmc_bioc_PMC5753237.json").read_text())
_BIOC_KUNKLE = json.loads((_ASSETS / "pmc_bioc_PMC6463297.json").read_text())
_BIOC_NO_RESULT = (_ASSETS / "pmc_bioc_no_result.txt").read_text()

_REAL = "29165669"  # ClinVar paper: exists, open access, in PMC
_PAYWALLED = "12345678"  # real PubMed record, NOT in PMC
_ABSENT = "99999999"  # no PubMed record at all (checked, not assumed)

_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)


# ── fixtures / doubles ──────────────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """The fulltext routes retry a 5xx and a 429 since RM361; the attempt count is the contract, the
    backoff's wall-clock is not."""
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)


def _eutils() -> EutilsClient:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_ESUMMARY)

    client = EutilsClient(settings=EutilsSettings(email=None))
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    return client


def _epmc(
    fulltext: str | None = _FULLTEXT_XML, fulltext_status: int = 200, search: dict | None = None
) -> EuropePmcClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/fullTextXML"):
            if fulltext is None:
                return httpx.Response(fulltext_status)
            return httpx.Response(fulltext_status, text=fulltext)
        return httpx.Response(200, json=search or _EPMC_SEARCH)

    client = EuropePmcClient()
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    return client


def _bioc(payload: object = None, status: int = 200, body: str | None = None) -> PmcBiocClient:
    """A BioC double answering every request the same way; `payload=None` is the "no copy" body, and
    `body` a 200 with that text instead (a maintenance page).

    `requested` records the PMCIDs asked about, so a test can assert the rung was or was not reached.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        client.requested.append(request.url.path.rstrip("/").split("/")[-2])
        if status != 200:
            return httpx.Response(status)
        if body is not None:
            return httpx.Response(200, text=body, headers={"content-type": "text/html"})
        if payload is None:
            return httpx.Response(200, text=_BIOC_NO_RESULT)
        return httpx.Response(200, json=payload)

    client = PmcBiocClient()
    client.requested = []  # type: ignore[attr-defined]
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    return client


def _supplement_search(answer: str | None) -> dict:
    """Vary the supplement flag on the recorded ClinVar article; keep its text and identifiers."""
    search = json.loads(json.dumps(_EPMC_SEARCH))
    record = next(r for r in search["resultList"]["result"] if r["pmid"] == _REAL)
    if answer is not None:
        record["hasSuppl"] = answer
    return search


def _manuscript_search() -> dict:
    """The recorded search payload with the ClinVar paper re-flagged `isOpenAccess: N`.

    The shape of an NIH author manuscript, which is what S110 measured on Kunkle 2019: in PMC, served
    by BioC for text mining, and closed as far as Europe PMC's open-access flag is concerned.
    """
    payload = json.loads(json.dumps(_EPMC_SEARCH))
    for record in payload["resultList"]["result"]:
        if record.get("pmid") == _REAL:
            record["isOpenAccess"] = "N"
    return payload


def _crossref() -> CrossrefClient:
    def handler(request: httpx.Request) -> httpx.Response:
        doi = str(request.url).split("/works/", 1)[1]
        record = _CROSSREF.get(doi)
        if record is None or record["status"] == 404:
            return httpx.Response(404)
        return httpx.Response(200, json={"message": record["message"]})

    client = CrossrefClient(contact_email=None)
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    return client


def _spec(d: Path, studies: str) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    (d / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (d / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs334,A/T,risk,c\n", encoding="utf-8")
    (d / "studies.csv").write_text(studies, encoding="utf-8")
    return d


def _run(spec: Path, *, search: dict | None = None, **kw: Any) -> LiteratureResult:
    return enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(search=search), crossref=_crossref(), **kw
    )


# ── existence ───────────────────────────────────────────────────────────────────────────────────


def test_a_nonexistent_pmid_is_detected_and_a_paywalled_one_is_not(tmp_path: Path) -> None:
    """The distinction the whole pass turns on: *not indexed* is not *not retrievable*."""
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\nrs334,{_PAYWALLED}\nrs334,{_ABSENT}\n")
    result = _run(spec)

    assert result.missing == [_ABSENT]
    by_pmid = {r.pmid: r for r in result.rows}
    assert by_pmid[_ABSENT].exists is False
    assert by_pmid[_ABSENT].status == "not_found"
    # ...while the paywalled record exists perfectly well; it is only unreadable.
    assert by_pmid[_PAYWALLED].exists is True
    assert by_pmid[_PAYWALLED].is_open_access is False
    assert by_pmid[_PAYWALLED].pmcid is None


@pytest.mark.parametrize("mode", ["strict", "best_effort"])
@pytest.mark.parametrize("pin", ["fresh", "stale", "title"])
def test_partial_summary_keeps_only_answered_or_pinned_pmids(
    tmp_path: Path, mode: str, pin: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    header = "rsid,pmid,provenance_quote\n"
    quoted = f"rs334,{_REAL},variant interpretations\n"
    spec = _spec(tmp_path, header + (quoted if pin == "title" else f"rs334,{_REAL},\n"))
    expected = {}
    if pin != "fresh":
        expected = {row.pmid: row for row in _run(spec, check_doi=False).rows}
    (spec / "studies.csv").write_text(header + quoted + f"rs334,{_PAYWALLED},\n")
    monkeypatch.setitem(_ESUMMARY["result"][_REAL], "title", {})

    if pin == "title":
        # RM810: this summary is already pinned. Even a malformed remote copy cannot
        # interfere with the current title or the independent lookup of a second PMID.
        result = _run(spec, mode=mode, check_doi=False)
        assert {r.pmid for r in result.rows} == {_REAL, _PAYWALLED}
        assert next(r for r in result.rows if r.pmid == _REAL) == expected[_REAL]
        assert "unanswered" not in caplog.text
        return

    if mode == "strict":
        before = {p.name: p.read_bytes() for p in spec.glob("*") if p.is_file()}
        with pytest.raises(LiteratureUnavailable) as caught:
            _run(spec, mode=mode, check_doi=False)
        assert f"strict literature enrichment: PubMed left 1 PMID(s) unanswered: {_REAL}" in str(caught.value)
        assert f"PubMed left 1 PMID(s) unanswered: {_REAL}" in caplog.text
        assert {p.name: p.read_bytes() for p in spec.glob("*") if p.is_file()} == before
        return
    result = _run(spec, mode=mode, check_doi=False)
    rows = {row.pmid: row for row in result.rows}
    assert rows.pop(_PAYWALLED).exists is True
    assert rows == expected
    assert not result.missing
    assert _records(spec)["citation_existence"].subjects == len(expected) + 1
    assert f"PubMed left 1 PMID(s) unanswered: {_REAL}" in caplog.text
    if pin == "stale":
        assert (
            "unexamined, because literature.csv pins their citation at another quote count" in result.coverage
        )
        assert (
            "unexamined, because literature.csv pinned their citation at another quote count"
            in _records(spec)["provenance_quote"].detail
        )
    if pin == "fresh":
        assert result.quotes_unchecked == result.quotes_unexamined == result.quotes_authored
        assert "no matching literature row" in result.coverage
        assert "no matching literature row" in _records(spec)["provenance_quote"].detail
    if pin in {"fresh", "stale"}:
        monkeypatch.setattr(
            pass_commands,
            "enrich_literature",
            partial(enrich_literature, eutils=_eutils(), europepmc=_epmc()),
        )
        # Start with both PMIDs again. A retry on the first sidecar would ask only
        # about the unreadable one and correctly fail as a wholly unreadable call.
        cli_spec = _spec(tmp_path / "cli", (spec / "studies.csv").read_text())
        if pin == "stale":
            (cli_spec / "literature.csv").write_text(f"pmid,quotes_authored\n{_REAL},0\n")
        run = CliRunner().invoke(app, ["literature", str(cli_spec), "--no-doi"])
        assert run.exit_code == 0, run.output
        if pin == "stale":
            assert (
                "authored quote(s) remain unexamined: literature.csv pins their citation at another quote count"
                in run.output
            )
        else:
            assert "no matching literature row" in run.output
    with (spec / "literature.csv").open(newline="") as stream:
        assert {row["pmid"] for row in csv.DictReader(stream)} == {*expected, _PAYWALLED}


@pytest.mark.parametrize("retry", ["fulltext", "supplement"])
def test_partial_summary_keeps_independent_pin_lookups(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, retry: str
) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    (pin,) = _run(spec, check_doi=False, check_fulltext=False).rows
    with (spec / "studies.csv").open("a") as stream:
        stream.write(f"rs334,{_PAYWALLED},\n")
    monkeypatch.setitem(_ESUMMARY["result"][_REAL], "title", {})
    result = _run(spec, check_doi=False, check_fulltext=retry == "fulltext", search=_supplement_search("Y"))
    [updated] = [row for row in result.rows if row.pmid == _REAL]
    if retry == "fulltext":
        assert result.fulltext_checked == [_REAL]
        assert updated.fulltext_status == "retrieved"
    else:
        assert pin.supplementary_files is None
        assert updated.supplementary_files is True


def test_strict_refuses_a_citation_that_does_not_resolve(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_ABSENT}\n")
    with pytest.raises(LiteratureEnrichmentError, match="no record of"):
        _run(spec, mode="strict")


# ── identifiers come free with the existence check ──────────────────────────────────────────────


def test_doi_and_pmcid_are_filled_from_the_same_response(tmp_path: Path) -> None:
    """Both arrive in esummary's `articleids`, which is why the PMC ID converter is not called.

    Expected values are read out of the recorded payload at runtime rather than pasted in, so a
    refreshed recording cannot leave a stale assertion passing.
    """
    record = _ESUMMARY["result"][_REAL]
    expected = {e["idtype"]: e["value"] for e in record["articleids"]}

    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    row = _run(spec).rows[0]

    assert row.doi == expected["doi"]
    assert row.pmcid == expected["pmc"]
    assert row.pmcid.startswith("PMC")  # the bare form, not the `pmc-id: …;` wrapper


def test_an_absent_authored_doi_is_filled_in_the_sidecar_not_in_studies_csv(tmp_path: Path) -> None:
    """Enrichment, not co-authoring: `content_signature` is defined as reference-independent."""
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    before = (spec / "studies.csv").read_text()
    result = _run(spec)

    assert result.rows[0].doi
    assert (spec / "studies.csv").read_text() == before
    assert (spec / "literature.csv").is_file()


def test_a_contradicting_authored_doi_is_reported_never_repaired(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/definitely-not-this-paper\n")
    result = _run(spec)

    assert len(result.doi_conflicts) == 1
    assert result.doi_conflicts[0].authored == "10.9999/definitely-not-this-paper"
    assert "reported, never rewritten" in str(result.doi_conflicts[0])
    # The row still records the REGISTRY's doi; the authored cell is untouched.
    assert result.rows[0].doi == "10.1093/nar/gkx1153"
    assert "10.9999" in (spec / "studies.csv").read_text()


def test_a_url_wrapped_doi_is_not_a_conflict(tmp_path: Path) -> None:
    """`https://doi.org/10.1/x` and `10.1/x` are the same identifier written two ways."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},https://doi.org/10.1093/nar/gkx1153\n")
    assert _run(spec).doi_conflicts == []


def test_strict_refuses_a_contradicting_doi(tmp_path: Path) -> None:
    """The authored DOI is a **real** paper, just not this one — which isolates the conflict from the
    separate "this DOI does not resolve" finding, so the test pins the diagnosis it means to."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.1101/2024.06.17.599351\n")
    with pytest.raises(LiteratureEnrichmentError, match="disagree with the registry"):
        _run(spec, mode="strict")


# ── fulltext: partial coverage, reported as partial ─────────────────────────────────────────────


def test_a_quote_present_in_the_real_article_is_found(tmp_path: Path) -> None:
    """Matched against the recorded JATS fulltext, with the phrase taken FROM that fulltext."""
    text = extract_text(_FULLTEXT_XML)
    assert text and len(text) > 10_000
    phrase = "variant interpretations"
    assert phrase in text.casefold()

    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{phrase}\n")
    result = _run(spec)

    assert result.fulltext_checked == [_REAL]
    assert result.rows[0].quotes_authored == 1
    assert result.rows[0].quotes_found == 1
    assert result.quotes_unchecked == 0


def test_a_quote_absent_from_the_article_is_reported_as_checked_and_not_found(tmp_path: Path) -> None:
    spec = _spec(
        tmp_path / "s",
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},this sentence is certainly not in the paper\n",
    )
    (spec / "literature.csv").write_text(f"pmid,supplementary_files\n{_REAL},false\n")
    result = _run(spec)

    assert result.rows[0].quotes_found == 0  # zero: checked, not found
    assert result.quotes_unchecked == 0


def test_a_paywalled_article_is_never_checked_rather_than_failed(tmp_path: Path) -> None:
    """The single most important honesty property: null ≠ zero.

    A quote in an article we could not read has not failed to match. Recording it as 0-found would
    describe the pass's own reach as a defect in the module.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_PAYWALLED},anything at all\n")
    result = _run(spec)

    assert result.rows[0].quotes_found is None  # null: not checked
    assert result.rows[0].quotes_authored == 1
    assert result.quotes_unchecked == 1
    assert result.fulltext_checked == []
    assert result.abstract_checked == []  # this one has no abstract either
    assert result.rows[0].quote_source is None
    assert "1 with nothing retrievable" in result.coverage
    assert result.rows[0].quote_digest == _pin_digest(_PAYWALLED, "anything at all")


def test_coverage_is_stated_as_a_fraction(tmp_path: Path) -> None:
    """Counted in quotes, not citations: one citation can carry a settled quote and an unread one."""
    spec = _spec(
        tmp_path / "s",
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\nrs334,{_PAYWALLED},something\n",
    )
    result = _run(spec)
    assert result.coverage == (
        "checked 1 of 2 authored quote(s) against retrieved text; 1 with nothing retrievable "
        "(or only an abstract, where a miss is not a verdict, or a search left the count undecided)"
    )


def test_a_citation_with_no_quote_is_not_counted_as_unretrievable(tmp_path: Path) -> None:
    """Found by dogfooding `reference_examples/pathogenic_clinvar/`, whose one citation is open access
    and carries no quote — the old wording said its fulltext could not be retrieved, the opposite of
    the truth. A citation that asked no question was not skipped for lack of an answer.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    result = _run(spec)

    assert result.rows[0].is_open_access is True  # it IS retrievable
    assert "nothing to check against fulltext" in result.coverage
    assert "no retrievable fulltext" not in result.coverage


def test_a_404_fulltext_falls_back_to_the_abstract(tmp_path: Path) -> None:
    """Embargoed records answer 404 even when Europe PMC flags them open access — so the abstract,
    which arrived in the same search response, is searched instead.

    The miss is still counted as unchecked: the body was never read, so `quote_source="abstract"` is
    what tells a reader that this 0 is not a verdict."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(fulltext=None, fulltext_status=404),
        crossref=_crossref(),
        bioc=_bioc(),  # the BioC rung has no copy either (RM257)
    )
    assert result.rows[0].quote_source == "abstract"
    assert result.rows[0].quotes_found == 0
    assert result.quotes_unchecked == 1
    assert result.fulltext_checked == [] and result.abstract_checked == [_REAL]


def test_an_author_manuscript_europe_pmc_calls_closed_is_read_through_bioc(tmp_path: Path) -> None:
    """S110: Europe PMC is never asked for a record it flags closed, and PMC serves it anyway.

    The quote is read out of the recorded BioC body at runtime, so the hit is the rung's own. With
    no answer about supplements, only the body hit settles.
    """
    body = next(
        p["text"]
        for p in _BIOC_CLINVAR[0]["documents"][0]["passages"]
        if p["infons"].get("section_type") == "INTRO"
    )
    phrase = " ".join(body.split()[2:9])
    spec = _spec(
        tmp_path / "s",
        f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{phrase}"\nrs429358,{_REAL},"certainly not in this paper"\n',
    )
    bioc = _bioc(_BIOC_CLINVAR)
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(search=_manuscript_search()),
        crossref=_crossref(),
        bioc=bioc,
    )
    row = result.rows[0]
    assert bioc.requested == ["PMC5753237"]
    assert row.is_open_access is False  # the licence facts are Europe PMC's, and untouched
    assert (row.quote_source, row.quotes_authored, row.quotes_found) == ("fulltext", 2, 1)
    assert (result.quotes_found, result.quotes_checked, result.quotes_unchecked) == (1, 1, 1)
    assert result.fulltext_checked == [_REAL] and result.abstract_checked == []


def test_bioc_is_the_rung_after_a_failed_europe_pmc_fetch_and_not_before_one(tmp_path: Path) -> None:
    """Europe PMC stays first: an open record it serves never costs a BioC request, one it fails on does."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    served = _bioc(_BIOC_CLINVAR)
    enrich_literature(spec, eutils=_eutils(), europepmc=_epmc(), crossref=_crossref(), bioc=served)
    assert served.requested == []

    (spec / "literature.csv").unlink()
    failed = _bioc(_BIOC_CLINVAR)
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(fulltext=None, fulltext_status=500),
        crossref=_crossref(),
        bioc=failed,
    )
    assert failed.requested == ["PMC5753237"]
    assert result.rows[0].quote_source == "fulltext"


def test_the_fulltext_off_switch_reaches_the_bioc_rung(tmp_path: Path) -> None:
    """`check_fulltext=False` asks neither host (`@off-switch-needs-a-probe`)."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    bioc = _bioc(_BIOC_CLINVAR)
    result = enrich_literature(
        spec,
        check_fulltext=False,
        eutils=_eutils(),
        europepmc=_epmc(search=_manuscript_search()),
        crossref=_crossref(),
        bioc=bioc,
    )
    assert bioc.requested == []
    assert result.rows[0].quote_source is None


_MAINTENANCE = "<html><body>Scheduled maintenance</body></html>"


@pytest.mark.parametrize(
    "status, body, recorded",
    [
        (200, None, "absent"),
        (404, None, "absent"),
        (500, None, "unreachable"),
        # RM361: before it, every status below 500 and every 200 that was not JSON read as `absent`,
        # which is permanent — a throttle, a retired route and a maintenance page were never asked again.
        # RM809 makes refusals definite at the pass boundary, keeping the retired route distinct.
        (429, None, "unreachable"),
        (403, None, "absent"),
        (410, None, "retired"),
        (200, _MAINTENANCE, "unreachable"),
    ],
)
def test_every_way_bioc_has_no_text_reads_as_not_retrieved(
    tmp_path: Path, status: int, body: str | None, recorded: str
) -> None:
    """The recorded "no copy" 200, a 404 and a 500 all leave the row on the abstract, never on a miss.

    RM258 split the arms: the first two are the service saying it holds no copy, which is permanent,
    and the 500 is a request that never got an answer, which the next run asks again. Until RM258 all
    three wrote the same row, and the 500's was never asked about again. RM361 narrowed `absent` to
    those first two: anything else the service sends never answered the question.
    Since RM809 a 403 also ends the search, while 410 keeps its own retired status.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(search=_manuscript_search()),
        crossref=_crossref(),
        bioc=_bioc(None, status=status, body=body),
    )
    assert result.rows[0].quote_source == "abstract"
    assert result.quotes_unchecked == 1
    assert result.rows[0].fulltext_status == recorded


def _literature_run(spec: Path, bioc: PmcBiocClient):
    return enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(search=_manuscript_search()), crossref=_crossref(), bioc=bioc
    )


def test_an_outage_is_asked_again_and_heals_when_it_answers(tmp_path: Path) -> None:
    """RM258. The first run's BioC request 500s, so the row is written on the abstract as
    `unreachable`; the second run asks that one question again (one request), gets the text, and the
    row moves to `fulltext` with its counts, while every answered field stays as it was."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    first = _literature_run(spec, _bioc(None, status=500))
    [row] = first.rows
    assert (row.quote_source, row.fulltext_status) == ("abstract", "unreachable")

    healed_by = _bioc(_BIOC_CLINVAR)
    second = _literature_run(spec, healed_by)
    assert healed_by.requested == ["PMC5753237"]  # asked once, never more
    [healed] = second.rows
    assert (healed.quote_source, healed.fulltext_status) == ("fulltext", "retrieved")
    for field in ("pmid", "doi", "pmcid", "exists", "is_open_access", "license", "quotes_authored"):
        assert getattr(healed, field) == getattr(row, field), field


def test_an_outage_that_fails_again_keeps_the_row_and_stays_open(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    _literature_run(spec, _bioc(None, status=500))
    written = (spec / "literature.csv").read_bytes()
    again = _bioc(None, status=503)
    second = _literature_run(spec, again)
    # One question, put again on each retry of the 5xx (RM361), never another article's.
    assert set(again.requested) == {"PMC5753237"}
    assert second.rows[0].fulltext_status == "unreachable"
    assert (spec / "literature.csv").read_bytes() == written


def test_an_absent_copy_is_never_asked_again(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    _literature_run(spec, _bioc(None, status=404))
    again = _bioc(_BIOC_CLINVAR)
    second = _literature_run(spec, again)
    assert again.requested == []
    assert second.rows[0].fulltext_status == "absent"


def test_a_row_written_before_the_column_is_asked_exactly_once(tmp_path: Path) -> None:
    """A null status on a row that did not match against a fulltext means *not asked*: the next run
    asks once, and the run after that has nothing to do and changes nothing (`@empty-work-is-a-path`)."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    _literature_run(spec, _bioc(None, status=404))
    path = spec / "literature.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    header = lines[0].split(",")
    column = header.index("fulltext_status")
    # Strip the column, as a pre-0.8 writer produced it.
    path.write_text(
        "\n".join(",".join(c for i, c in enumerate(line.split(",")) if i != column) for line in lines) + "\n",
        encoding="utf-8",
    )

    once = _bioc(None, status=404)
    second = _literature_run(spec, once)
    assert once.requested == ["PMC5753237"]
    assert second.rows[0].fulltext_status == "absent"
    settled = path.read_bytes()

    never = _bioc(None, status=404)
    _literature_run(spec, never)
    assert never.requested == []
    assert path.read_bytes() == settled


def test_a_row_already_matched_against_a_fulltext_is_not_asked_again(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    first = _literature_run(spec, _bioc(_BIOC_CLINVAR))
    assert first.rows[0].fulltext_status == "retrieved"
    again = _bioc(_BIOC_CLINVAR)
    _literature_run(spec, again)
    assert again.requested == []


def test_the_three_way_clients_raise_only_for_an_unanswered_request() -> None:
    assert _bioc(None, status=404).fetch_fulltext("PMC5753237") is None
    assert _bioc(None, status=200).fetch_fulltext("PMC5753237") is None
    with pytest.raises(FulltextUnavailable):
        _bioc(None, status=502).fetch_fulltext("PMC5753237")
    with pytest.raises(FulltextUnavailable):
        _epmc(fulltext=None, fulltext_status=500).fetch_fulltext("PMC5753237")
    assert _epmc(fulltext=None, fulltext_status=404).fetch_fulltext("PMC5753237") is None
    # RM361: a 410 is the route retired, a 429 a throttle, a page that does not parse a 200 that answered
    # nothing — none of them is the service saying it holds no copy.
    with pytest.raises(FulltextRetired):
        _bioc(None, status=410).fetch_fulltext("PMC5753237")
    with pytest.raises(FulltextRetired):
        _epmc(fulltext=None, fulltext_status=410).fetch_fulltext("PMC5753237")
    for client in (_bioc(None, status=429), _bioc(None, body=_MAINTENANCE)):
        with pytest.raises(FulltextUnavailable) as caught:
            client.fetch_fulltext("PMC5753237")
        assert not isinstance(caught.value, FulltextRetired)
    for client in (_epmc(fulltext=None, fulltext_status=429), _epmc(fulltext=_MAINTENANCE)):
        with pytest.raises(FulltextUnavailable) as caught:
            client.fetch_fulltext("PMC5753237")
        assert not isinstance(caught.value, FulltextRetired)
    # The folded form keeps its pre-0.8 contract for callers that rely on it.
    assert _bioc(None, status=502).fulltext("PMC5753237") is None
    assert _epmc(fulltext=None, fulltext_status=500).fulltext("PMC5753237") is None


def test_bioc_text_keeps_the_tables_and_drops_the_reference_list() -> None:
    """For a GWAS paper the per-locus rows are in the body tables, so a table cell must be findable.

    Asserted on the Kunkle 2019 manuscript S110 reported, with the phrases read out of the recording:
    a run of tab-separated header cells matches as a quote once whitespace is normalized, and the text
    of a reference entry is not in the extracted body.
    """
    passages = _BIOC_KUNKLE[0]["documents"][0]["passages"]
    table = next(p["text"] for p in passages if p["infons"].get("type") == "table")
    reference = next(p["text"] for p in passages if p["infons"].get("section_type") == "REF")
    text = extract_bioc_text(_BIOC_KUNKLE)
    cells = [c for c in table.split("\t") if c.strip()][8:12]
    assert quote_matches(" ".join(cells), text)
    assert "\t" in table and "\t" not in text
    assert reference not in text
    assert extract_bioc_text([{"documents": []}]) is None


# RM820. Fragments from PMC5764389 and PMC7366647, including the inline elements' tails.
_TABLE = '(Table <xref ref-type="table" rid="T1">1</xref>) were'
_CASES = '<italic toggle="yes">N</italic><sub>cases</sub>'


@pytest.mark.parametrize(
    ("fragment", "quote", "found"),
    [
        pytest.param("in <italic>HFE</italic> with", "in hfe with", True, id="both"),
        pytest.param(_TABLE, "(Table 1) were", True, id="PMC5764389"),
        pytest.param(_CASES, "Ncases", True, id="PMC7366647"),
        pytest.param("in <italic>HFE</italic>, with", "in HFE , with", True, id="spaced-only"),
        # PMC12087686 uses no spaces around the equals sign in either XML spelling.
        pytest.param("rs77271279 (OR=1.75,", "rs77271279 (OR = 1.75,", True, id="neither-spelling"),
        pytest.param(_TABLE, "(Ta\u2009ble1)were", None, id="split-and-join"),
        pytest.param("<td>OR</td><td>2.1</td><td>3.4</td>", "OR 2.13", None, id="cells"),
        pytest.param("OR of 1.5<xref><sup>12</sup></xref>", "OR of 1.51", None, id="citation"),
        pytest.param("N = 10<sup>5</sup>", "N = 105", None, id="exponent"),
        pytest.param("<td>rs123</td><td>45</td>", "rs12345", None, id="identifier"),
        pytest.param("<p>the SNP was no</p><p>t associated</p>", "not associated", None, id="blocks"),
        pytest.param("N = 10<sup>5</sup> or N = 105", "N = 105", True, id="later-clean"),
        pytest.param("1<sup>11</sup>", "11", True, id="overlap"),
        pytest.param("OR 2. 13", "OR 2.13", None, id="decimal"),
        pytest.param("N 1,000", "N 1 ,000", None, id="thousands"),
        pytest.param("N 1,000", "N 1, 000", None, id="split-number"),
        pytest.param("N 1<sup>2</sup>", "N 1 2", True, id="inline-spaced"),
        pytest.param("N<sub>1</sub>", "N1", True, id="inline-alphanumeric"),
        pytest.param("N 1", "N1", None, id="mixed-join"),
        pytest.param("N1", "N 1", None, id="mixed-split"),
        pytest.param("ß1<sup>2</sup>", "SS12", None, id="folded-offset"),
        pytest.param("a, b", "a,b", True, id="non-numeric-comma"),
        pytest.param(_TABLE, "(Table 2) were", False, id="changed-digit"),
    ],
)
def test_rm820_body_literal(tmp_path: Path, fragment: str, quote: str, found: bool | None) -> None:
    spec = _spec(tmp_path, f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{quote}"\n')
    xml = f"<article><body><p>{fragment}</p></body></article>"
    [row] = enrich_literature(spec, eutils=_eutils(), europepmc=_epmc(xml), check_doi=False).rows
    assert (row.quote_source, row.quotes_found) == ("fulltext", None if found is None else int(found))


@pytest.mark.parametrize("separator,expected", [("", None), (" ", 1)])
def test_rm820_bioc_body(tmp_path: Path, separator: str, expected: int | None) -> None:
    intro = next(
        p["text"]
        for p in _BIOC_CLINVAR[0]["documents"][0]["passages"]
        if p["infons"].get("section_type") == "INTRO"
    )
    quote = separator.join(intro.split()[:6])
    spec = _spec(tmp_path, f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{quote}"\n')
    [row] = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(search=_manuscript_search()),
        bioc=_bioc(_BIOC_CLINVAR),
        check_doi=False,
    ).rows
    assert (row.quote_source, row.quotes_found) == ("fulltext", expected)


def test_rm820_inline_and_block_boundaries() -> None:
    tags = literature._JATS_INLINE
    assert isinstance(tags, frozenset)
    assert {
        "italic",
        "bold",
        "sub",
        "sup",
        "xref",
        "ext-link",
        "named-content",
        "styled-content",
        "sc",
        "underline",
        "monospace",
        "uri",
        "inline-formula",
        "fixed-case",
        "index-term",
        "target",
        "ruby",
        "private-char",
        "chem-struct",
        "institution",
        "inline-media",
        "related-article",
        "funding-source",
        "award-id",
    } <= tags
    for tag in tags:
        xml = f'<article xmlns="urn:jats"><p>a<{tag}>b<bold>c</bold>d</{tag}>e<unknown>f</unknown>g</p></article>'
        article = literature._jats_article(xml)
        assert article is not None
        assert article._joined_text == "abcde f g", tag
        assert extract_text(xml) == "a b c d e f g"


@pytest.mark.parametrize(
    ("fragment", "pattern", "expected"),
    [
        (_CASES, "Ncases", 1),
        (_CASES, "N cases", 1),
        (_CASES, "Ncontrols", 0),
        ("a<unknown>b</unknown>c", "ab|bc", 0),
        # The joined spelling times out. Only a hit in the spaced spelling can settle it.
        ("marker<italic>" + "a" * 40 + "</italic>!", r"marker(a+)+$", None),
        ("marker<italic>" + "a" * 40 + "</italic>!", r"marker(a+)+$|marker a", 1),
        ("marker<italic>" + "a" * 40 + "</italic>!", r"marker (a+)+$", None),
    ],
)
def test_rm820_body_regex(tmp_path: Path, fragment: str, pattern: str, expected: int | None) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_regex\nrs334,{_REAL},{pattern}\n")
    xml = f"<article><body><p>{fragment}</p></body></article>"
    [row] = enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(xml), check_doi=False, regex_timeout=0.25
    ).rows
    assert (row.quote_source, row.quotes_found) == ("fulltext", expected)


# ── the regex bound ─────────────────────────────────────────────────────────────────────────────


def test_a_regex_locator_matches_the_fulltext() -> None:
    text = extract_text(_FULLTEXT_XML)
    assert regex_matches(r"variant\s+interpretations", text) is True
    assert regex_matches(r"zzz-not-here-zzz", text) is False


def test_a_catastrophic_regex_is_recorded_as_unchecked_not_as_absent() -> None:
    """The three-way return is the point: a pattern that ran too long has not disproved the quote.

    Uses a genuinely catastrophic pattern against a long non-matching subject, with a short timeout so
    the test is quick. Demonstrated, not asserted from theory: it must return `None`, never `False`.
    """
    evil = r"(a+)+$"
    subject = "a" * 40 + "!"
    assert regex_matches(evil, subject, timeout=0.25) is None


def test_an_uncompilable_regex_abstains() -> None:
    assert regex_matches(r"(unclosed", "anything") is None


def test_quote_matching_ignores_case_and_whitespace_shape() -> None:
    """JATS text is re-flowed on extraction, so a quote copied from a PDF must still match."""
    assert quote_matches("Variant   Interpretations", "the variant interpretations we support")
    assert not quote_matches("variant interpretations", "unrelated text")


# ── merge semantics and offline ─────────────────────────────────────────────────────────────────


def test_existing_rows_are_authoritative_and_not_refetched(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    (spec / "literature.csv").write_text(
        "pmid,doi,pmcid,exists,is_open_access,quotes_authored,quotes_found,source,status,fetched_at\n"
        f"{_REAL},10.0000/hand-corrected,,true,,,,manual,resolved,\n",
        encoding="utf-8",
    )
    result = _run(spec)
    assert [r.doi for r in result.rows] == ["10.0000/hand-corrected"]
    assert [r.source for r in result.rows] == ["manual"]


def test_offline_is_a_no_op_with_a_warning(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    result = enrich_literature(spec, offline=True)
    assert result.skipped_offline is True
    assert result.rows == []
    assert not (spec / "literature.csv").exists()


def test_rows_are_emitted_in_a_deterministic_order(tmp_path: Path) -> None:
    """Emission order feeds parquet bytes, so it is pinned rather than left to dict iteration."""
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_ABSENT}\nrs334,{_REAL}\nrs334,{_PAYWALLED}\n")
    result = _run(spec)
    assert [r.pmid for r in result.rows] == sorted([_REAL, _PAYWALLED, _ABSENT], key=int)


def test_one_study_row_citing_several_pmids_fans_out(tmp_path: Path) -> None:
    """`StudyRow.pmid` is free-form and may hold a `;`-joined list — each id is its own citation."""
    spec = _spec(tmp_path / "s", f'rsid,pmid\nrs334,"PMID: {_REAL}; PMID: {_PAYWALLED}"\n')
    result = _run(spec)
    assert {r.pmid for r in result.rows} == {_REAL, _PAYWALLED}


# ── live probes (opt-in) ────────────────────────────────────────────────────────────────────────


@pytest.mark.network
def test_live_services_still_behave_as_recorded() -> None:
    """Guards the recordings: if PubMed or Europe PMC change shape, this fails before the unit tests
    start passing against a fiction."""
    with EutilsClient() as client:
        records = client.esummary("pubmed", [_REAL, _ABSENT])
    from just_dna_enricher.eutils import is_missing

    assert not is_missing(records[_REAL])
    assert is_missing(records[_ABSENT])

    with EuropePmcClient() as epmc:
        found = epmc.lookup([_REAL, _PAYWALLED, _ABSENT, "31182865"])
    assert found[_REAL]["is_open_access"] is True
    assert found[_PAYWALLED]["is_open_access"] is False
    assert _ABSENT not in found, "Europe PMC omits unknown ids silently — it is not an existence oracle"
    # The abstract fallback's premise: a paywalled record still carries an abstract.
    paywalled_with_abstract = found["31182865"]
    assert paywalled_with_abstract["is_open_access"] is False
    assert paywalled_with_abstract["abstract"], "abstracts for non-OA records are the coverage gain"

    with CrossrefClient() as crossref:
        assert crossref.exists("10.1093/nar/gkx1153") is True
        assert crossref.exists("10.1101/2024.06.17.599351") is True  # preprint, no PMID
        assert crossref.exists("10.9999/definitely-not-a-real-doi") is False


# ── the abstract fallback: coverage for paywalled articles ──────────────────────────────────────


def test_a_paywalled_article_with_an_abstract_is_still_searched(tmp_path: Path) -> None:
    """The coverage gain that answers "how do we check a paywalled item".

    Existence was never the problem — PubMed indexes paywalled work, so `exists` is already True for
    them. What was missing was the *quote* check, and Europe PMC serves the abstract for non-open-access
    records in the very response the pass already makes. Probed across a mix of non-OA papers, four of
    five carried one.

    The phrase is read out of the recorded abstract at runtime, so a refreshed recording cannot leave a
    stale assertion passing.
    """
    record = next(
        r
        for r in _EPMC_SEARCH["resultList"]["result"]
        if r.get("abstractText") and r.get("isOpenAccess") == "N"
    )
    pmid, abstract = record["pmid"], record["abstractText"]
    phrase = " ".join(abstract.split()[3:8]).replace('"', "")

    spec = _spec(tmp_path / "s", f'rsid,pmid,provenance_quote\nrs334,{pmid},"{phrase}"\n')
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(),
        crossref=_crossref(),
    )
    row = next(r for r in result.rows if r.pmid == pmid)
    assert row.is_open_access is False  # genuinely paywalled...
    assert row.quote_source == "abstract"  # ...and still checked
    assert row.quotes_found == 1
    assert pmid in result.abstract_checked


def test_an_abstract_hit_settles_a_quote_but_a_miss_does_not(tmp_path: Path) -> None:
    """The asymmetry `quote_source` exists to record.

    A phrase found in the abstract is in the paper — conclusive. A phrase absent from a 200-word
    abstract says nothing about the body, so it stays counted as unchecked rather than as a failure.
    """
    record = next(
        r
        for r in _EPMC_SEARCH["resultList"]["result"]
        if r.get("abstractText") and r.get("isOpenAccess") == "N"
    )
    pmid = record["pmid"]
    spec = _spec(
        tmp_path / "s",
        f'rsid,pmid,provenance_quote\nrs334,{pmid},"certainly not in this abstract at all"\n',
    )
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(),
        crossref=_crossref(),
    )
    row = next(r for r in result.rows if r.pmid == pmid)
    assert (row.quote_source, row.quotes_found) == ("abstract", 0)
    assert result.quotes_unchecked == 1  # a miss in an abstract is not a verdict
    assert "not a verdict" in result.coverage


def test_the_manifest_and_the_pass_report_agree_on_what_an_abstract_settled(tmp_path: Path) -> None:
    """S109: the pass report called an abstract miss unchecked; the manifest called it checked.

    Both now read `LiteratureRow.quotes_checked`, so the published denominator is the report's. Run on
    real recorded responses — one abstract hit and one abstract miss on the same paywalled paper — and
    the compiler reads the rows the pass wrote alongside the studies they describe.
    """
    record = next(
        r
        for r in _EPMC_SEARCH["resultList"]["result"]
        if r.get("abstractText") and r.get("isOpenAccess") == "N"
    )
    pmid, abstract = record["pmid"], record["abstractText"]
    phrase = " ".join(abstract.split()[3:8]).replace('"', "")
    spec = _spec(
        tmp_path / "s",
        f'rsid,pmid,provenance_quote\nrs334,{pmid},"{phrase}"\n'
        f'rs429358,{pmid},"certainly not in this abstract at all"\n',
    )
    result = enrich_literature(spec, eutils=_eutils(), europepmc=_epmc(), crossref=_crossref())
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    block = compiled.manifest.literature
    assert (block.quotes_authored, block.quotes_found, block.quotes_checked) == (2, 1, 1)
    assert block.quotes_found == result.quotes_found
    assert block.quotes_checked == result.quotes_checked
    assert block.quotes_authored - block.quotes_checked == result.quotes_unchecked


# ── Crossref: the citations PubMed structurally cannot cover ────────────────────────────────────


def test_crossref_confirms_a_real_doi_and_rejects_a_fabricated_one() -> None:
    """Crossref answers for preprints, books and datasets — things PubMed does not index at all.

    Asserted straight off the recording: a journal article and a bioRxiv preprint both resolve, and a
    fabricated DOI 404s. The preprint is the case that matters, because it has no PMID and is exactly
    what the 1.0 doi-first flip will make authorable.
    """
    client = _crossref()
    assert client.exists("10.1093/nar/gkx1153") is True
    assert client.exists("10.1101/2024.06.17.599351") is True  # bioRxiv preprint, no PMID
    assert client.exists("10.9999/definitely-not-a-real-doi") is False
    assert _CROSSREF["10.1101/2024.06.17.599351"]["message"]["type"] == "posted-content"


def test_a_doi_names_the_work_it_found_off_the_same_request() -> None:
    """RM262, S113: the body `exists` used to discard says which paper the DOI is.

    Expected values are read off the recording, never typed: `10.1038/ng826` is Enattah 2002, the DOI
    the consumer ran, recorded 2026-09-25 and trimmed to the identity fields. The preprint keeps its
    title and has no journal — an empty `container-title` is `None`, never `""`.
    """
    client = _crossref()
    message = _CROSSREF["10.1038/ng826"]["message"]
    work = client.work("10.1038/ng826")
    first = next(a for a in message["author"] if a["sequence"] == "first")
    assert work.exists is True
    assert work.title == message["title"][0]
    assert work.journal == message["container-title"][0]
    assert work.year == str(message["issued"]["date-parts"][0][0])
    assert work.first_author is not None and work.first_author.startswith(first["family"] + " ")

    preprint = client.work("10.1101/2024.06.17.599351")
    assert preprint.exists is True
    assert preprint.title == _CROSSREF["10.1101/2024.06.17.599351"]["message"]["title"][0]
    assert preprint.journal is None

    absent = client.work("10.9999/definitely-not-a-real-doi")
    assert (absent.exists, absent.title, absent.journal, absent.year, absent.first_author) == (
        False,
        None,
        None,
        None,
        None,
    )


def test_the_first_author_is_the_one_crossref_marks_first_not_index_zero() -> None:
    """`sequence: "first"` decides, and an organisational author has only a `name`. Both shapes are
    constructed here because no recording carries them; the recorded one above has the first author at
    index 0, which is exactly the case that cannot tell the two rules apart."""
    reordered = {
        "author": [
            {"given": "Timo", "family": "Sahi", "sequence": "additional"},
            {"given": "Nabil Sabri", "family": "Enattah", "sequence": "first"},
        ]
    }
    assert crossref_bibliographic(reordered)["first_author"] == "Enattah NS"
    consortium = {"author": [{"name": "The 1000 Genomes Project Consortium", "sequence": "first"}]}
    assert crossref_bibliographic(consortium)["first_author"] == "The 1000 Genomes Project Consortium"
    assert crossref_bibliographic({}) == {"title": None, "journal": None, "year": None, "first_author": None}


def test_a_doi_crossref_cannot_resolve_is_reported(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/definitely-not-a-real-doi\n")
    result = _run(spec)
    # The AUTHORED doi is what gets checked — the registry's own would exist by construction.
    assert result.doi_missing == ["10.9999/definitely-not-a-real-doi"]
    assert result.rows[0].doi_exists is False


def test_an_unreachable_crossref_records_not_checked_never_absent(tmp_path: Path) -> None:
    """A transport failure must not be reported as "this DOI does not exist"."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route to host")

    client = CrossrefClient(contact_email=None)
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    client.gate = PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)
    assert client.exists("10.1093/nar/gkx1153") is None


# ── what the pass records about itself (RM45) ───────────────────────────────────────────────────


def _records(spec: Path) -> dict:
    return {r.check: r for r in read_verification(spec / VERIFICATION_JSON).records}


def test_the_three_checks_are_recorded_with_their_own_denominators(tmp_path: Path) -> None:
    """Three questions, three denominators — every citation exists, only some carry a quote.

    Before this the pass answered all three to a log line and let the record die with the process, so
    a module whose citations had been checked and one where the command was never run shipped
    identical manifests. Run this file against the pass as it stood and no `verification.json` is
    written at all.
    """
    phrase = "variant interpretations"
    spec = _spec(
        tmp_path / "s",
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},{phrase}\nrs334,{_PAYWALLED},\n",
    )
    result = _run(spec, check_doi=False)
    records = _records(spec)

    assert set(records) == {"citation_existence", "citation_identifier", "provenance_quote"}
    assert all(r.release is None for r in records.values())  # neither service publishes one

    existence = records["citation_existence"]
    assert existence.skipped is None
    assert existence.subjects == result.existence_checked == len(result.rows) == 2
    assert existence.findings == 0 and existence.source == "pubmed"
    # Half a check is reported as half a check: `--no-doi` leaves a DOI-only citation unasked, and a
    # record that did not say so would let a reader read the zero as covering both registries.
    assert "--no-doi" in (existence.detail or "")
    # RM292: no DOI verdict is among the subjects, so the witness is PubMed alone — never a Crossref
    # comparison nobody made.
    assert existence.witness_source == "pubmed"
    assert (existence.checked_source, existence.independence) == ("authored", "independent")

    # No authored doi or PMC id anywhere: nothing to compare, and that is not a clean pass.
    assert records["citation_identifier"].skipped == "nothing_to_check"

    quote = records["provenance_quote"]
    assert quote.skipped is None and quote.source == "europepmc"
    assert quote.subjects == result.quotes_checked == 1  # only the open-access one was read
    assert quote.findings == 0  # and the quote is in it


def test_a_quote_the_article_does_not_carry_is_a_finding(tmp_path: Path) -> None:
    spec = _spec(
        tmp_path / "s",
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},this sentence is certainly not in the paper\n",
    )
    (spec / "literature.csv").write_text(f"pmid,supplementary_files\n{_REAL},false\n")
    result = _run(spec)

    quote = _records(spec)["provenance_quote"]
    assert (quote.subjects, quote.findings) == (1, 1)
    assert result.quotes_found == 0


def test_an_article_nobody_could_read_is_a_skip_never_a_clean_run(tmp_path: Path) -> None:
    """The F4 trap: `subjects 0, findings 0` on a check that could not run reads as a pass.

    A quote in an article with neither fulltext nor abstract has not failed to match and has not been
    confirmed either. `no_reference` says which, and the authored count rides in `detail` so the
    reader can see the size of what went unread.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_PAYWALLED},anything at all\n")
    result = _run(spec)

    quote = _records(spec)["provenance_quote"]
    assert quote.skipped == "no_reference"
    assert (quote.subjects, quote.findings) == (0, 0)
    assert "1 authored quote(s)" in (quote.detail or "")
    assert result.quotes_checked == 0 and result.quotes_unchecked == 1


def test_a_citation_that_resolves_in_neither_registry_is_one_finding(tmp_path: Path) -> None:
    """PubMed's `exists` and Crossref's `doi_exists` answer the same question for one citation, so a
    row failing both is one unresolved citation rather than two — which is also what keeps findings a
    subset of subjects."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_ABSENT},10.9999/definitely-not-a-real-doi\n")
    result = _run(spec)

    assert result.missing == [_ABSENT] and result.doi_missing == ["10.9999/definitely-not-a-real-doi"]
    existence = _records(spec)["citation_existence"]
    assert (existence.subjects, existence.findings) == (1, 1)
    assert "no PubMed record" in (existence.detail or "")
    assert "do not resolve in Crossref" in (existence.detail or "")
    assert existence.witness_source == "crossref+pubmed", "a Crossref verdict is among the subjects"


def test_an_authored_identifier_is_compared_and_the_disagreement_recorded(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/definitely-not-this-paper\n")
    result = _run(spec)

    record = _records(spec)["citation_identifier"]
    assert (record.subjects, record.findings) == (1, 1)
    assert record.subjects == result.identifiers_compared
    assert "1 DOI and 0 PMC id disagreement(s)" in (record.detail or "")


def test_offline_records_three_skips_and_claims_no_check_ran(tmp_path: Path) -> None:
    """With no `literature.csv` there is no earlier answer to protect, so the skips are written."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    enrich_literature(spec, offline=True)

    records = _records(spec)
    assert {name: r.skipped for name, r in records.items()} == {
        "citation_existence": "offline",
        "citation_identifier": "offline",
        "provenance_quote": "offline",
    }
    assert all(r.subjects == 0 and r.findings == 0 for r in records.values())


def test_a_check_the_caller_switched_off_is_not_requested_not_offline(tmp_path: Path) -> None:
    """The two are different facts about the same absence, and only one is cleared by egress."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    _run(spec, check_fulltext=False)
    assert _records(spec)["provenance_quote"].skipped == "not_requested"

    other = _spec(tmp_path / "t", f"rsid,pmid,provenance_quote\nrs334,{_REAL},anything\n")
    enrich_literature(other, offline=True, check_fulltext=False)
    assert _records(other)["provenance_quote"].skipped == "not_requested"


def test_re_running_the_pass_does_not_downgrade_what_it_recorded(tmp_path: Path) -> None:
    """`literature.csv` is the pin, so the second run's record must not read `nothing in scope`.

    `record_verification` replaces per check, so a denominator counted over *this run's fetches*
    would let a no-op re-run overwrite a true attestation with `subjects=0` — which the model's own
    field description reads as "the check ran and had nothing in scope".
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\nrs334,{_ABSENT}\n")
    _run(spec)
    first = _records(spec)["citation_existence"]
    _run(spec)
    second = _records(spec)["citation_existence"]

    assert (first.subjects, first.findings) == (2, 1)
    assert (second.subjects, second.findings) == (first.subjects, first.findings)


def test_an_identifier_conflict_is_still_found_on_a_second_run(tmp_path: Path) -> None:
    """The comparison used to run only over rows this run fetched, so an existing `literature.csv`
    hid every identifier conflict — and since the conflict lists are what `strict` refuses on,
    `--best-effort` then `--strict` blessed a module the same two commands in the other order refuse.
    Both halves are in hand without a request, so nothing about the comparison needs the fetch.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.1101/2024.06.17.599351\n")
    assert len(_run(spec).doi_conflicts) == 1
    assert (spec / "literature.csv").is_file()

    assert len(_run(spec).doi_conflicts) == 1
    with pytest.raises(LiteratureEnrichmentError, match="disagree with the registry"):
        _run(spec, mode="strict")


def test_a_curators_own_identifier_is_never_called_the_registrys(tmp_path: Path) -> None:
    """A hand-corrected row spells its own `source`, and its doi is that curator's claim.

    Comparing against it and reporting "disagrees with the registry" would put a false attribution in
    front of an author — the same rule that keeps the gene/locus check coarse. And the *record* must
    not launder that into a different false attribution: `ran(0, 0)` reads as a clean pass, and
    "PubMed reports no identifier of its own" is a claim about PubMed that this run never put.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/authored\n")
    (spec / "literature.csv").write_text(
        "pmid,doi,pmcid,exists,is_open_access,quotes_authored,quotes_found,source,status,fetched_at\n"
        f"{_REAL},10.0000/hand-corrected,,true,,,,manual,resolved,\n",
        encoding="utf-8",
    )
    result = _run(spec)

    assert result.doi_conflicts == []
    assert (result.identifiers_authored, result.identifiers_foreign) == (1, 1)
    assert result.identifiers_unmatched == 0  # PubMed was not the reason, and must not be blamed
    record = _records(spec)["citation_identifier"]
    assert record.skipped == "no_reference"
    assert "a curator wrote" in (record.detail or "")
    assert "PubMed reports no identifier" not in (record.detail or "")


def test_strict_refuses_the_same_citation_however_many_runs_precede_it(tmp_path: Path) -> None:
    """The gate and the record must read one set, or a module ships a manifest naming a defect its
    own `--strict` compile just blessed.

    `result.missing` used to be appended inside the fetch loop, so a second run over an existing
    `literature.csv` left it empty and `strict` refused nothing — while the attestation the same run
    wrote, reading the rows, said `findings=1`. Whether `--strict` refuses became a function of how
    many times the author had run `--best-effort` first.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\nrs334,{_ABSENT}\n")
    assert _run(spec).missing == [_ABSENT]

    second = _run(spec)
    assert second.missing == [_ABSENT], "the pin still says PubMed has no record of it"
    record = _records(spec)["citation_existence"]
    assert (record.subjects, record.findings) == (2, 1)
    with pytest.raises(LiteratureEnrichmentError, match="PubMed has no record"):
        _run(spec, mode="strict")


def test_an_offline_re_run_leaves_an_earlier_answer_alone(tmp_path: Path) -> None:
    """`--offline` is a documented no-op, so it must not rewrite a verdict into "never asked".

    `merge_records` replaces per check, so a skip written here would overwrite the real record — and
    the sidecar it is a summary of is still sitting there unchanged.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\nrs334,{_ABSENT}\n")
    _run(spec)
    before = _records(spec)["citation_existence"]
    assert (before.subjects, before.findings, before.skipped) == (2, 1, None)

    enrich_literature(spec, offline=True)
    after = _records(spec)["citation_existence"]
    assert (after.subjects, after.findings, after.skipped) == (2, 1, None)
    assert after.checked_at == before.checked_at, "an untouched record keeps its own timestamp"


def test_offline_with_no_pin_still_says_why_it_could_not_ask(tmp_path: Path) -> None:
    """The other half of the rule: silence is only right when it protects an answer."""
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    enrich_literature(spec, offline=True)
    assert _records(spec)["citation_existence"].skipped == "offline"


def test_a_quote_authored_after_the_pin_is_re_fetched_and_checked(tmp_path: Path) -> None:
    """RM277: a pin whose quote count no longer matches `studies.csv` describes other quotes.

    It used to be kept, so a quote added after `literature.csv` was written was never examined, and the
    compiler's `quote_counter_stale` told the author to re-run a pass that could not fix it. The row's
    own input changed, so the re-run re-derives it: the new quote is looked up in the article's text.
    """
    studies = f"rsid,pmid,provenance_quote\nrs334,{_REAL},\n"
    spec = _spec(tmp_path / "s", studies)
    _run(spec)
    assert _records(spec)["provenance_quote"].skipped == "nothing_to_check"

    (spec / "studies.csv").write_text(
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n", encoding="utf-8"
    )
    result = _run(spec)

    assert (result.quotes_authored, result.quotes_checked, result.quotes_found) == (1, 1, 1)
    assert result.quotes_unexamined == 0
    (row,) = [r for r in result.rows if r.pmid == _REAL]
    assert (row.quotes_authored, row.quotes_found) == (1, 1)
    assert "never looked up" not in (_records(spec)["provenance_quote"].detail or "")


def test_offline_keeps_a_stale_pin_rather_than_re_deriving_it(tmp_path: Path) -> None:
    """The re-fetch needs the network; offline, the pin stays exactly as written."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},\n")
    _run(spec)
    (spec / "studies.csv").write_text(
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n", encoding="utf-8"
    )
    result = enrich_literature(spec, offline=True)
    (row,) = [r for r in result.rows if r.pmid == _REAL]
    assert row.quotes_authored == 0


def test_a_citation_removed_from_studies_stops_being_counted(tmp_path: Path) -> None:
    """A finding no authored edit could clear is the defect, not the finding.

    `literature.csv` never drops a row — deleting a curator's row is not this pass's call — so a
    subject set read off the whole sidecar goes on reporting a citation the module no longer makes,
    and the only remedy is deleting the file by hand.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\nrs334,{_ABSENT}\n")
    _run(spec)
    assert _records(spec)["citation_existence"].findings == 1

    (spec / "studies.csv").write_text(f"rsid,pmid\nrs334,{_REAL}\n", encoding="utf-8")
    result = _run(spec)

    assert result.missing == [] and result.cited == [_REAL]
    assert [r.pmid for r in result.rows] == sorted([_REAL, _ABSENT], key=int)  # the row is kept
    record = _records(spec)["citation_existence"]
    assert (record.subjects, record.findings) == (1, 0)
    _run(spec, mode="strict")  # and the module is compilable again without deleting anything


def test_a_quote_removed_since_the_pin_is_re_checked_not_misattributed(tmp_path: Path) -> None:
    """The same rule one level down: a pin that counts two quotes describes neither of one.

    The row's `quotes_found` says which of *its* quotes matched, not which of these, and nothing can
    say which one the author deleted. Since RM277 the re-run re-fetches the row and checks the quote
    that remains, so the stale verdict is neither kept nor misattributed.
    """
    both = (
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n"
        f"rs334,{_REAL},this sentence is certainly not in the paper\n"
    )
    spec = _spec(tmp_path / "s", both)
    (spec / "literature.csv").write_text(f"pmid,supplementary_files\n{_REAL},false\n")
    first = _run(spec)
    assert (first.quotes_checked, first.quotes_found) == (2, 1)
    assert _records(spec)["provenance_quote"].findings == 1

    (spec / "studies.csv").write_text(
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n", encoding="utf-8"
    )
    result = _run(spec)

    assert (result.quotes_authored, result.quotes_checked, result.quotes_found) == (1, 1, 1)
    assert result.quotes_unexamined == 0
    assert _records(spec)["provenance_quote"].findings == 0


def test_coverage_never_calls_a_pinned_verdict_unretrievable(tmp_path: Path) -> None:
    """The printed sentence reads the tally, not this run's fetch list.

    A no-op re-run retrieves nothing, so a coverage line counting `fulltext_checked` said "0 of 1 …
    1 with nothing retrievable" for an open-access article it had read minutes earlier — one line
    above `quotes: 1/1 found`.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    first = _run(spec)
    second = _run(spec)

    assert second.coverage == first.coverage
    assert "nothing retrievable" not in second.coverage
    assert (second.quotes_found, second.quotes_checked) == (1, 1)


def test_the_no_doi_note_does_not_contradict_its_own_counts(tmp_path: Path) -> None:
    """`doi_exists` is a persisted verdict, so `--no-doi` does not erase it — and must not deny it.

    `manifest.compilation.warnings` established that a published string is a consumer surface (RM44);
    the same holds of a record's `detail`, and "only PubMed was asked" printed beside "1 cited DOI(s)
    do not resolve in Crossref" is one sentence disagreeing with itself.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/definitely-not-a-real-doi\n")
    _run(spec)
    _run(spec, check_doi=False)

    detail = _records(spec)["citation_existence"].detail or ""
    assert "do not resolve in Crossref" in detail
    assert "only PubMed was asked" not in detail
    assert "comes from the pinned literature.csv" in detail


def test_correcting_a_doi_clears_the_finding_it_caused(tmp_path: Path) -> None:
    """A pinned verdict is about the DOI it was put to, and `doi_checked` is what says which.

    `literature.csv` is the pin and a re-run does not refetch a row it already has, so pairing the
    stored "does not resolve" with whatever the author writes next made the correction *inherit* the
    finding: `--strict` went on refusing, naming the corrected DOI, and the attestation published it.
    Cleared only by deleting the sidecar, which is the class this pass treats as a defect everywhere
    else. The row is still kept — deleting a row is not this pass's call — its verdict simply stops
    being attributed to a DOI it was never about.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.9999/definitely-not-a-real-doi\n")
    first = _run(spec)
    assert first.doi_missing == ["10.9999/definitely-not-a-real-doi"]
    assert first.rows[0].doi_checked == "10.9999/definitely-not-a-real-doi"

    (spec / "studies.csv").write_text(f"rsid,pmid,doi\nrs334,{_REAL},10.1093/nar/gkx1153\n", encoding="utf-8")
    result = _run(spec)

    assert result.doi_missing == [] and result.doi_verdicts_stale == 1
    record = _records(spec)["citation_existence"]
    assert record.findings == 0
    assert "no longer cites" in (record.detail or "")
    _run(spec, mode="strict")  # and strict stops refusing, without deleting the sidecar


def test_no_fulltext_does_not_erase_an_answer_the_pin_already_holds(tmp_path: Path) -> None:
    """`--no-fulltext` puts no question, so it must not overwrite one that was answered.

    The same rule the offline branch states for itself. Writing `not_requested` here also made the
    record contradict the run that wrote it: `_tally_quotes` had just read a settled verdict off the
    pin, so "no authored quote was matched against any retrieved text" was false by its own tally.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    _run(spec)
    before = _records(spec)["provenance_quote"]
    assert (before.subjects, before.findings, before.skipped) == (1, 0, None)

    result = _run(spec, check_fulltext=False)
    after = _records(spec)["provenance_quote"]

    assert result.quotes_checked == 1  # the pin still answers it
    assert (after.subjects, after.findings, after.skipped) == (1, 0, None)
    assert after.checked_at == before.checked_at


def test_no_fulltext_on_a_module_with_no_answer_still_says_the_caller_declined(tmp_path: Path) -> None:
    """The other half: silence is only right when it protects an answer."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    _run(spec, check_fulltext=False)
    assert _records(spec)["provenance_quote"].skipped == "not_requested"


def test_a_doi_no_run_ever_resolved_is_counted_apart_from_a_stale_one(tmp_path: Path) -> None:
    """Two absences with the same shape and different remedies, and one had no counter at all.

    Run once with `--no-doi` and again without: the rows exist by the second run, so Crossref is
    never asked, and the record would otherwise report a full denominator for a check the vocabulary
    defines over PubMed *and* Crossref with the Crossref half never put for any row.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,doi\nrs334,{_REAL},10.1093/nar/gkx1153\n")
    _run(spec, check_doi=False)
    result = _run(spec)

    assert result.rows[0].doi_exists is None and result.doi_never_checked == 1
    assert result.doi_verdicts_stale == 0  # nothing stale: nothing was ever answered
    detail = _records(spec)["citation_existence"].detail or ""
    assert "never been resolved in Crossref" in detail


def test_no_fulltext_coverage_does_not_call_an_unfetched_article_unretrievable(tmp_path: Path) -> None:
    """The CLI line and the record are two published sentences from one run, and they must agree.

    `--no-fulltext` leaves every quote unchecked, and the generic wording called that "nothing
    retrievable" — about articles nobody tried to fetch — while the record for the same run said
    `not_requested`.
    """
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    result = _run(spec, check_fulltext=False)

    assert "nothing retrievable" not in result.coverage
    assert result.coverage == "1 authored quote(s) not matched against anything: --no-fulltext"
    assert _records(spec)["provenance_quote"].skipped == "not_requested"


def test_an_offline_skip_never_asserts_the_sidecar_is_absent(tmp_path: Path) -> None:
    """A `literature.csv` can be present and pin none of the citations the module makes now."""
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    _run(spec)
    (spec / "studies.csv").write_text(f"rsid,pmid\nrs334,{_PAYWALLED}\n", encoding="utf-8")

    enrich_literature(spec, offline=True)
    record = _records(spec)["citation_existence"]

    assert (spec / "literature.csv").is_file()
    assert record.skipped == "offline"
    assert "carries no literature.csv" not in (record.detail or "")
    assert "no citation this module makes carries a pinned answer" in (record.detail or "")


# ── S54: a quote that is the article's own title ─────────────────────────────────────────────────


def _title_of(pmid: str) -> str:
    """The recorded title, read from the payload at runtime rather than pasted in."""
    return _ESUMMARY["result"][pmid]["title"]


def test_a_title_as_quote_is_reported_whatever_the_quote_check_makes_of_it(tmp_path: Path) -> None:
    """S54's point stands, with one correction the real fulltext forced.

    The report says a title *always* appears in its own fulltext, so `quotes_found` can never fail on
    one. Against the recorded JATS for PMC5753237 that is nearly but not quite true: esummary gives
    the title with a trailing period, the article body carries it without, and `quote_matches` does
    not strip one — so this exact pair misses. The substance is unaffected, because the miss is
    punctuation and not evidence: the title IS in the text, and a module whose esummary and body agree
    on the punctuation gets the green check the report describes. Either way `quotes_found` is
    answering a question nobody asked, which is why the finding is independent of it.
    """
    title = _title_of(_REAL)
    spec = _spec(tmp_path / "s", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{title}"\n')
    result = _run(spec)

    assert result.rows[0].quotes_authored == 1
    assert result.titles_as_quotes == [_REAL]

    # The title really is in the article; only the trailing period separates the two spellings.
    text = extract_text(_FULLTEXT_XML)
    assert not quote_matches(title, text)
    assert quote_matches(title.rstrip("."), text)

    # And spelled the way the body does, the check goes green while the finding still fires — which
    # is the state the four measured modules are in.
    bare = title.rstrip(".")
    spec2 = _spec(tmp_path / "bare", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{bare}"\n')
    green = _run(spec2)
    assert green.rows[0].quotes_found == green.rows[0].quotes_authored == 1
    assert green.titles_as_quotes == [_REAL]


def test_the_title_warnings_remedy_settles_the_replaced_quote(tmp_path: Path) -> None:
    """RM809: replacing the title gives the passage its own verdict without deleting a pin."""
    spec = _spec(
        tmp_path / "s", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{_title_of(_REAL).rstrip(".")}"\n'
    )

    def pinned_found() -> str:
        with (spec / "literature.csv").open() as handle:
            return next(csv.DictReader(handle))["quotes_found"]

    _run(spec)
    assert pinned_found() == "1"
    (spec / "studies.csv").write_text(
        f"rsid,pmid,provenance_quote\nrs334,{_REAL},words nowhere in this article\n"
    )
    result = _run(spec)
    assert (result.quotes_found, result.quotes_authored) == (0, 1)
    assert pinned_found() == "0"


def test_the_title_warning_names_the_whole_remedy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    result = _run(
        _spec(tmp_path / "quoted", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{_title_of(_REAL)}\n")
    )
    monkeypatch.setattr(pass_commands, "enrich_literature", lambda *a, **k: result)
    run = CliRunner().invoke(app, ["literature", str(_spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n"))])
    assert "Replace it with the passage" in run.output
    assert "delete the article's row" not in run.output
    assert "quote the article title" in run.output
    assert "A match alone proves nothing" in run.output


def test_a_located_passage_is_not_reported_as_a_title(tmp_path: Path) -> None:
    """The negative half, on the same article, with a phrase taken from its real fulltext."""
    text = extract_text(_FULLTEXT_XML)
    phrase = "variant interpretations"
    assert phrase in text.casefold()

    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{phrase}\n")
    result = _run(spec)
    assert result.rows[0].quotes_found == 1
    assert result.titles_as_quotes == []


def test_the_title_comparison_ignores_case_and_the_trailing_period_and_nothing_else(
    tmp_path: Path,
) -> None:
    """Normalisation is deliberately shallow, because an aggressive one starts rejecting passages.

    The trailing period is in scope because the four measured modules carry it verbatim. A quote that
    merely *contains* the title is a real quote of a paper that names itself, and is not reported.
    """
    title = _title_of(_REAL)
    spelled = title.upper().rstrip(".")
    spec = _spec(tmp_path / "a", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{spelled}"\n')
    assert _run(spec).titles_as_quotes == [_REAL]

    containing = f"We follow the approach of {title} in this analysis"
    spec2 = _spec(tmp_path / "b", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{containing}"\n')
    assert _run(spec2).titles_as_quotes == []


def _counted_pass(spec: Path, requests: list[str]) -> LiteratureResult:
    pubmed, epmc, crossref = _eutils(), _epmc(), _crossref()

    def record(request: httpx.Request) -> None:
        requests.append(request.url.path)

    for client in (pubmed, epmc, crossref):
        client._client.event_hooks["request"].append(record)
    return enrich_literature(spec, eutils=pubmed, europepmc=epmc, crossref=crossref)


@pytest.mark.parametrize("edit", ["unchanged", "swap", "respace", "replace", "regex", "legacy"])
def test_quote_pin_requests(tmp_path: Path, edit: str) -> None:
    title = _title_of(_REAL).rstrip(".")
    header = "rsid,pmid,provenance_quote,provenance_regex\n"
    rows = [f"rs334,{_REAL},{title},\n", f"rs1801133,{_REAL},variant interpretations,\n"]
    spec = _spec(tmp_path, header + "".join(rows))
    requests: list[str] = []
    first = _counted_pass(spec, requests)
    fresh = requests.copy()
    assert sum(path.endswith("/fullTextXML") for path in fresh) == 1
    assert sum(path.endswith("/esummary.fcgi") for path in fresh) == 1
    if edit == "swap":
        rows.reverse()
    elif edit == "respace":
        rows[0] = rows[0].replace(title, title.upper().replace(" ", "    "))
    elif edit == "replace":
        rows[0] = rows[0].replace(title, "words that are nowhere in this article")
    elif edit == "regex":
        rows[1] = f"rs1801133,{_REAL},,variant interpretations\n"
    elif edit == "legacy":
        (spec / "literature.csv").write_text(f"pmid,quotes_authored,quotes_found\n{_REAL},2,0\n")
    (spec / "studies.csv").write_text(header + "".join(rows))
    requests.clear()
    again = _counted_pass(spec, requests)
    assert requests == (fresh if edit in {"replace", "regex", "legacy"} else [])
    assert again.rows[0].title == _title_of(_REAL)
    assert (first.rows[0].quote_digest != again.rows[0].quote_digest) == (edit in {"replace", "regex"})
    requests.clear()
    assert _counted_pass(spec, requests).rows == again.rows
    assert requests == []


@pytest.mark.parametrize("edit", ["redistribute", "split", "join"])
def test_quote_pin_tracks_repeats_and_pairing(tmp_path: Path, edit: str) -> None:
    """Keep the total and the individual locators fixed while changing which rows hit."""
    hit = _title_of(_REAL).rstrip(".")
    miss = "words that are nowhere in this article"
    pattern = r"variant\s+interpretations"
    text = extract_text(_FULLTEXT_XML)
    assert text is not None
    assert quote_matches(hit, text) and not quote_matches(miss, text)
    if edit == "redistribute":
        before = [(hit, ""), (miss, ""), (hit, "")]
        after = [(hit, ""), (miss, ""), (miss, "")]
    else:
        before = [(hit, pattern), (miss, "")]
        after = [(hit, ""), (miss, pattern)]
        if edit == "join":
            before, after = after, before

    def studies(rows: list[tuple[str, str]]) -> str:
        return "rsid,pmid,provenance_quote,provenance_regex\n" + "".join(
            f"rs334,{_REAL},{quote},{regex}\n" for quote, regex in rows
        )

    spec = _spec(tmp_path, studies(before))
    requests: list[str] = []
    first = _counted_pass(spec, requests)
    fresh = requests.copy()
    assert sum(path.endswith("/fullTextXML") for path in fresh) == 1
    (spec / "studies.csv").write_text(studies(after))
    requests.clear()
    second = _counted_pass(spec, requests)
    assert requests == fresh
    assert first.quotes_authored == second.quotes_authored == len(after)
    assert first.quotes_found != second.quotes_found
    expected = [
        quote_matches(quote, text) or (regex_matches(regex, text) if regex else False)
        for quote, regex in after
    ]
    assert None not in expected
    assert second.quotes_found == expected.count(True)
    requests.clear()
    assert _counted_pass(spec, requests).rows == second.rows
    assert requests == []


def _legacy_quote_pin(spec: Path, *, verdict: bool = True) -> Path:
    path = spec / "literature.csv"
    if verdict:
        path.write_text(
            f"pmid,quotes_authored,quotes_found,quote_source,fulltext_status\n{_REAL},1,1,fulltext,retrieved\n"
        )
    else:
        path.write_text(f"pmid,quotes_authored\n{_REAL},1\n")
    return path


@pytest.mark.parametrize("legacy", [True, False], ids=["legacy", "replacement"])
def test_no_fulltext_defers_quote_refresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, legacy: bool
) -> None:
    header = f"rsid,pmid,provenance_quote\nrs334,{_REAL},"
    quote = "variant interpretations"
    spec = _spec(tmp_path, header + quote + "\n")
    if legacy:
        path = _legacy_quote_pin(spec)
    else:
        assert _run(spec).quotes_found == 1
        path = spec / "literature.csv"
        quote = "words nowhere in this article"
        (spec / "studies.csv").write_text(header + quote + "\n")
    before = path.read_bytes()
    monkeypatch.setattr(
        pass_commands,
        "enrich_literature",
        partial(enrich_literature, eutils=_eutils(), europepmc=_epmc(), crossref=_crossref()),
    )
    run = CliRunner().invoke(app, ["literature", str(spec), "--no-fulltext"])
    assert run.exit_code == 0, run.output
    if legacy:
        with path.open() as stream:
            [row] = csv.DictReader(stream)
        assert row.get("title") == _title_of(_REAL)
        assert not row["quote_digest"] and row["quotes_found"] == "1"
    else:
        assert path.read_bytes() == before
    assert "quotes: 0/1 found, 1 not checked" in run.output
    assert "without a matching locator digest" in run.output
    requests: list[str] = []
    checked = _counted_pass(spec, requests)
    assert sum(path.endswith("/fullTextXML") for path in requests) == 1
    assert checked.rows[0].quote_digest == _pin_digest(_REAL, quote)
    text = extract_text(_FULLTEXT_XML)
    assert text is not None
    assert checked.quotes_found == int(quote_matches(quote, text))
    requests.clear()
    assert _counted_pass(spec, requests).rows == checked.rows
    assert requests == []


def test_no_fulltext_new_row_has_no_verdict_digest(tmp_path: Path) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    skipped = _run(spec, check_fulltext=False)
    assert skipped.rows[0].quote_digest is None
    assert skipped.quotes_unexamined == skipped.quotes_authored
    assert skipped.rows[0].title == _title_of(_REAL)
    checked = _run(spec)
    assert checked.rows[0].quote_digest == _pin_digest(_REAL, quote)
    assert checked.quotes_found == 1


def test_offline_keeps_legacy_quote_bytes(tmp_path: Path) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    path = _legacy_quote_pin(spec)
    before = path.read_bytes()
    result = enrich_literature(spec, offline=True)
    assert result.quotes_unexamined == result.quotes_authored
    assert path.read_bytes() == before


@pytest.mark.parametrize("status", [503, 410, 404])
@pytest.mark.parametrize("verdict", [True, False], ids=["prior-verdict", "count-only"])
def test_quote_refresh_keeps_summary_when_no_text_answers(tmp_path: Path, status: int, verdict: bool) -> None:
    quote = _title_of(_REAL).rstrip(".")
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    path = _legacy_quote_pin(spec, verdict=verdict)
    search = _supplement_search(None)
    if status in (404, 410):
        # Neither a body nor an abstract to search, even though both hosts answered.
        next(r for r in search["resultList"]["result"] if r["pmid"] == _REAL).pop("abstractText")
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(None, status, search),
        bioc=_bioc(status=status),
        crossref=_crossref(),
    )
    assert result.titles_as_quotes == [_REAL]
    if status in (404, 410):
        [pin] = result.rows
        assert pin.quote_digest == _pin_digest(_REAL, quote)
        assert pin.fulltext_status == ("absent" if status == 404 else "retired") and pin.quotes_found is None
        assert not result.quotes_unexamined
        requests: list[str] = []
        assert _counted_pass(spec, requests).rows == result.rows and not requests
        return
    assert result.quotes_unexamined == result.quotes_authored == 1
    assert result.quotes_found == result.quotes_checked == 0
    with path.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    assert row["title"] == _title_of(_REAL)
    assert row["quote_digest"] == ""
    expected = ("1", "fulltext", "retrieved") if verdict else ("", "", "")
    assert (row["quotes_found"], row["quote_source"], row["fulltext_status"]) == expected
    assert _run(spec).rows[0].quote_digest == _pin_digest(_REAL, quote)


@pytest.mark.parametrize("offline", [True, False])
def test_quote_pin_unexamined(tmp_path: Path, offline: bool) -> None:
    header = "rsid,pmid,provenance_quote\n"
    spec = _spec(tmp_path, header + f"rs334,{_REAL},{_title_of(_REAL).rstrip('.')}\n")
    pin = _run(spec)
    assert pin.quotes_found == 1
    (spec / "studies.csv").write_text(header + f"rs334,{_REAL},words nowhere in this article\n")
    result = enrich_literature(
        spec,
        offline=offline,
        eutils=_eutils(),
        europepmc=_epmc(None, 503),
        bioc=_bioc(status=503),
        crossref=_crossref(),
    )
    assert result.quotes_unexamined == result.quotes_unchecked == result.quotes_authored == 1
    assert result.quotes_checked == result.quotes_found == 0
    [previous] = pin.rows
    assert result.rows == ([previous] if offline else [previous.model_copy(update={"quote_digest": None})])
    if not offline:
        assert "unanswered search for" in result.coverage
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    assert compiled.warnings_summary["quote_counter_stale"] == 1
    assert "quote_is_title" not in compiled.warnings_summary
    assert any(
        "quote_digest" in w and _REAL in w and "re-run the literature pass online" in w
        for w in compiled.warnings
    )


@pytest.mark.parametrize("state", ["stale", "missing", "wrong-count", "current"])
def test_quote_coverage_agrees_with_warning_and_offline_pass(tmp_path: Path, state: str) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path / "spec", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    pin = _run(spec)
    path = spec / "literature.csv"
    with path.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    if state == "stale":
        row["quote_digest"] = _pin_digest(_REAL, _title_of(_REAL))
    elif state == "missing":
        row["quote_digest"] = ""
    elif state == "wrong-count":
        row["quotes_authored"] = str(pin.quotes_authored + 1)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row)
        writer.writeheader()
        writer.writerow(row)

    offline = enrich_literature(spec, offline=True, write=False)
    validation = validate_spec(spec, resolve_with_ensembl=False)
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    block = compiled.manifest.literature
    stale = state != "current"
    for result in (validation, compiled):
        assert result.warnings_summary.get("quote_counter_stale", 0) == int(stale)
    text = extract_text(_FULLTEXT_XML)
    assert text is not None
    hits = int(quote_matches(quote, text))
    assert hits == pin.quotes_found > 0
    assert block.quotes_authored == offline.quotes_authored == pin.quotes_authored
    assert block.quotes_checked == offline.quotes_checked == (0 if stale else hits)
    assert block.quotes_found == offline.quotes_found == block.quotes_checked
    assert block.quotes_authored - block.quotes_checked == offline.quotes_unexamined
    assert block.quotes_unchecked == 0  # Counts null citations, not unsettled quotes.


def test_quote_coverage_includes_unpinned_pmids_but_only_quoted_studies(tmp_path: Path) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path / "spec", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    pin = _run(spec)
    pmids = {_REAL, _PAYWALLED}
    (spec / "studies.csv").write_text(
        f"rsid,pmid,provenance_quote\nrs334,{';'.join(sorted(pmids))},{quote}\nrs334,{_REAL},\n"
    )
    offline = enrich_literature(spec, offline=True, write=False)
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    assert compiled.warnings_summary["quote_counter_stale"] == 1
    assert any("no literature row" in w and _PAYWALLED in w for w in compiled.warnings)
    assert compiled.warnings_summary["quote_is_title"] == 1  # The quoted words occur in the first title.
    assert compiled.warnings_summary["quote_title_unknown"] == 1
    block = compiled.manifest.literature
    assert block.quotes_authored == offline.quotes_authored == len(pmids)
    assert block.quotes_checked == offline.quotes_checked == pin.quotes_checked
    assert block.quotes_found == offline.quotes_found == pin.quotes_found


def test_pre_017_quote_coverage_after_one_online_pass(tmp_path: Path) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path / "spec", f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    _legacy_quote_pin(spec)
    before = compile_module(spec, tmp_path / "old", resolve_with_ensembl=False)
    assert before.success, before.errors
    old = before.manifest
    assert old.literature.quotes_checked == old.literature.quotes_found == 0
    restored = reverse_module(tmp_path / "old", tmp_path / "restored")
    again = compile_module(restored, tmp_path / "again", resolve_with_ensembl=False)
    assert again.success, again.errors
    assert again.manifest.literature == old.literature
    assert again.manifest.artifact.digest == old.artifact.digest
    assert again.manifest.content_signature == old.content_signature
    requests: list[str] = []
    refreshed = _counted_pass(spec, requests)
    assert sum(path.endswith("/fullTextXML") for path in requests) == 1
    after = compile_module(spec, tmp_path / "new", resolve_with_ensembl=False)
    assert after.success, after.errors
    new = after.manifest
    assert new.content_signature == old.content_signature
    assert new.literature.quotes_authored == old.literature.quotes_authored == refreshed.quotes_authored
    assert new.literature.quotes_checked == new.literature.quotes_found == refreshed.quotes_authored > 0
    assert new.artifact.digest != old.artifact.digest
    previous = {entry.name: entry.sha256 for entry in old.artifact.files}
    assert {entry.name for entry in new.artifact.files} == previous.keys()
    assert {entry.name for entry in new.artifact.files if entry.sha256 != previous[entry.name]} == {
        "literature.parquet"
    }


def test_quote_pin_round_trip_and_identity(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    derived = spec / "derived"
    derived.mkdir()
    path = derived / "literature.csv"
    path.write_text(f"pmid,quotes_authored\n{_REAL},1\n")
    (row,) = _run(spec).rows
    assert row.title == _title_of(_REAL) and row.quote_digest.startswith("sha256:")
    assert not (spec / "literature.csv").exists()
    first = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert first.success, first.errors
    reverse = reverse_module(tmp_path / "out", tmp_path / "rev")
    with next(reverse.rglob("literature.csv")).open() as stream:
        [restored] = csv.DictReader(stream)
    assert (restored["quote_digest"], restored["title"]) == (row.quote_digest, row.title)
    again = compile_module(reverse, tmp_path / "again", resolve_with_ensembl=False)
    assert again.manifest.artifact.digest == first.manifest.artifact.digest
    for key in ("quote_digest", "title"):
        del restored[key]
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=restored)
        writer.writeheader()
        writer.writerow(restored)
    old = compile_module(spec, tmp_path / "old", resolve_with_ensembl=False)
    assert old.manifest.content_signature == first.manifest.content_signature
    assert old.manifest.literature.signature == first.manifest.literature.signature
    assert old.warnings_summary["quote_counter_stale"] == 1
    assert any("title unknown" in w and _REAL in w for w in old.warnings)
    assert enrich_literature(spec, offline=True).quotes_unexamined == 1


@pytest.mark.parametrize(
    ("other", "whole", "part", "compared", "regex"),
    [
        ("title", 2, 0, 2, 0),
        ("passage", 1, 1, 2, 0),
        ("regex", 1, 0, 1, 1),
        ("prefix", 0, 0, 1, 0),
        ("words", 0, 1, 1, 0),
    ],
)
def test_title_rows(tmp_path: Path, other: str, whole: int, part: int, compared: int, regex: int) -> None:
    """RM810, What this reopens.

    RM118 chose *every, not any* on purpose: a mixed citation "has an author doing the work", and a test pins it. The
    argument is about the author. The finding is about a row, and that row's `quotes_found` proves nothing whoever wrote the row beside it.
    """
    title = _title_of(_REAL).rstrip(".")
    entries = {
        "title": [title, title],
        "passage": [title, "variant interpretations"],
        "regex": [title, ",variant interpretations"],
        "prefix": [title[:30]],
        "words": [title.rsplit(" ", 1)[0]],
    }[other]
    spec = _spec(
        tmp_path / "s",
        "rsid,pmid,provenance_quote,provenance_regex\n"
        + "".join(
            f"{rsid},{_REAL},{q}{'' if q.startswith(',') else ','}\n"
            for rsid, q in zip(("rs334", "rs1801133"), entries, strict=False)
        ),
    )
    result = _run(spec, mode="strict")
    assert result.titles_as_quotes == ([_REAL] if whole else [])
    assert result.quotes_found == result.quotes_authored == len(entries)
    counts = result.title_comparison
    assert (counts.whole, counts.partial, counts.compared, counts.regex_only) == (
        whole,
        part,
        compared,
        regex,
    )
    assert enrich_literature(spec, offline=True).title_comparison == counts
    if regex:
        run = CliRunner().invoke(app, ["literature", str(spec), "--offline"])
        assert "regex-only row(s) unjudged" in run.output
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    assert compiled.warnings_summary.get("quote_is_title", 0) == int(bool(whole or part))
    if whole or part:
        [line] = [w for w in compiled.manifest.compilation.warnings if "quote the article title" in w]
        assert _REAL in line and f"{whole} of {compared}" in line and f"{part} quote words" in line
        assert ("regex-only" in line) == bool(regex)


def test_title_rows_doi_only(tmp_path: Path) -> None:
    doi = "10.1093/nar/gkx1153"
    title = _CROSSREF[doi]["message"]["title"][0]
    spec = _spec(tmp_path, f'rsid,pmid,doi,provenance_quote\nrs334,NONE,{doi},"{title}"\n')
    result = _run(spec, check_fulltext=False)
    assert result.title_comparison.whole == result.title_comparison.compared == 1
    assert result.titles_as_quotes == [] and result.rows == []


def test_a_paywalled_article_is_still_compared_against_its_title(tmp_path: Path) -> None:
    """The comparison is against metadata already held, so it answers where the fulltext never could.

    That matters: an article whose fulltext is unretrievable is exactly where `quotes_found` stays
    null and a reader has nothing else to go on.
    """
    title = _title_of(_PAYWALLED)
    spec = _spec(tmp_path / "s", f'rsid,pmid,provenance_quote\nrs334,{_PAYWALLED},"{title}"\n')
    result = _run(spec)
    assert result.rows[0].quotes_found is None  # never checked — no fulltext
    assert result.titles_as_quotes == [_PAYWALLED]


def test_a_title_quote_is_reported_even_when_the_sidecar_row_is_already_pinned(
    tmp_path: Path,
) -> None:
    """The reporter's correction to their own S54, and it is the case that actually occurs.

    All four modules that motivated the title check ship a `literature.csv` written *before* the
    quotes were authored: `quotes_authored=0`, `quotes_found` empty, every row pinned. A pinned row
    is not in `wanted`, so the fetch loop never reaches it — the first version of this check would
    not have fired on a single one of the 3,668 quotes it was written for.

    The comparison needs only the summary. Since RM809 a row without a digest gets a
    fresh lookup even at the same count, so establish a current pin before testing reuse.
    """
    title = _title_of(_REAL)
    spec = _spec(tmp_path / "s", f'rsid,pmid,provenance_quote\nrs334,{_REAL},"{title}"\n')
    first = _run(spec)
    result = _run(spec)
    assert result.rows == first.rows
    assert result.fulltext_checked == []
    assert result.titles_as_quotes == [_REAL]


def test_a_pinned_row_whose_quote_is_a_real_passage_is_not_reported(tmp_path: Path) -> None:
    """The negative half on the same path, so the merged branch is not just always-true."""
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    (spec / "literature.csv").write_text(
        "pmid,doi,pmcid,exists,is_open_access,quotes_authored,quotes_found,source,status,fetched_at\n"
        f"{_REAL},10.1093/nar/gkx1153,,true,,0,,pubmed,resolved,2026-08-04T21:58:24Z\n",
        encoding="utf-8",
    )
    assert _run(spec).titles_as_quotes == []


@pytest.mark.parametrize("answer", ["Y", "N", None])
def test_fulltext_miss_coverage_matches_the_manifest(
    tmp_path: Path, answer: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Leave supplements unsearched by a local limit. An unanswered download now defers the pin.
    monkeypatch.setattr(literature, "_SUPPLEMENTS_AVAILABLE", False)
    # Vary only the supplement answer on the recorded search result and JATS body.
    search = _supplement_search(answer)
    body = extract_text(_FULLTEXT_XML)
    assert body
    quotes = [" ".join(body.split()[:5]), "certainly not in this paper"]
    spec = _spec(tmp_path / "s", "rsid,pmid,provenance_quote\n")
    with (spec / "studies.csv").open("a", newline="") as stream:
        csv.writer(stream).writerows(("rs334", _REAL, quote) for quote in quotes)
    result = _run(spec, search=search)
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    block = compiled.manifest.literature
    hits = sum(quote_matches(quote, body) for quote in quotes)
    with (spec / "literature.csv").open(newline="") as stream:
        [written] = csv.DictReader(stream)
    assert written["supplementary_files"] == ("true" if answer == "Y" else "")
    assert result.quotes_checked == block.quotes_checked == hits
    assert result.quotes_found == block.quotes_found == hits
    assert result.quotes_unchecked == len(quotes) - hits
    assert result.rows[0].supplementary_files is (True if answer == "Y" else None)
    assert "nothing retrievable" not in result.coverage
    if answer == "Y":
        assert f"supplementary files were not searched for {_REAL}" in result.coverage
    else:
        assert "supplementary file status is unknown" in result.coverage


def _pin_digest(pmid: str, *quotes: str) -> str:
    return quote_digest([StudyRow(rsid="rs334", pmid=pmid, provenance_quote=q) for q in quotes])


def test_rerun_backfills_only_the_supplement_flag_on_a_pinned_row(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},missing passage\n")
    (spec / "literature.csv").write_text(
        "pmid,quotes_authored,quotes_found,quote_source,source,doi,quote_digest\n"
        f"{_REAL},1,0,fulltext,manual,10.0000/hand-corrected,{_pin_digest(_REAL, 'missing passage')}\n"
    )
    search = _supplement_search("Y")
    # A current pin needs no lookup until another citation opens space for a backfill.
    assert _run(spec, search=search).rows[0].supplementary_files is None
    with (spec / "studies.csv").open("a") as stream:
        stream.write(f"rs334,{_PAYWALLED},\n")
    result = _run(spec, search=search)
    with (spec / "literature.csv").open(newline="") as stream:
        written = {r["pmid"]: r for r in csv.DictReader(stream)}[_REAL]
    assert written["supplementary_files"] == "true"
    assert (written["source"], written["doi"]) == ("manual", "10.0000/hand-corrected")
    assert (written["quotes_authored"], written["quotes_found"], written["quote_source"]) == (
        "1",
        "0",
        "fulltext",
    )
    assert result.quotes_checked == 0
    assert result.fulltext_checked == []


def test_xml_flag_settles_only_hits_when_search_is_silent(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},missing passage\n")
    xml = _FULLTEXT_XML.replace("</article>", "<supplementary-material/></article>")
    result = enrich_literature(spec, eutils=_eutils(), europepmc=_epmc(fulltext=xml), crossref=_crossref())
    assert result.quotes_checked == 0
    assert result.rows[0].supplementary_files is True


def test_report_groups_pinned_supplement_misses_by_reason(tmp_path: Path) -> None:
    articles = [r["pmid"] for r in _EPMC_SEARCH["resultList"]["result"]]
    affected = set(articles[:2])
    spec = _spec(tmp_path / "s", "rsid,pmid,provenance_quote\n")
    with (spec / "studies.csv").open("a", newline="") as stream:
        writer = csv.writer(stream)
        for pmid in articles:
            writer.writerows(("rs334", pmid, q) for q in ("first passage", "second passage"))
    with (spec / "literature.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["pmid", "supplementary_files", "quote_source", "quotes_authored", "quotes_found", "quote_digest"]
        )
        writer.writerows(
            (
                pmid,
                True,
                "fulltext",
                2,
                0 if pmid in affected else 2,
                _pin_digest(pmid, "first passage", "second passage"),
            )
            for pmid in articles
        )
    result = _run(spec)
    assert result.coverage.count("supplementary files were not searched for") == 1
    assert set(result.coverage.split("supplementary files were not searched for ")[1].split(", ")) == affected


@pytest.mark.parametrize("new_answer", ["N", None])
def test_stale_pin_keeps_its_flag_until_the_source_answers(tmp_path: Path, new_answer: str | None) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    (spec / "literature.csv").write_text(f"pmid,quotes_authored,supplementary_files\n{_REAL},0,true\n")
    search = _supplement_search(new_answer)
    result = _run(spec, search=search)
    assert result.rows[0].supplementary_files is True
    with (spec / "literature.csv").open(newline="") as stream:
        assert next(csv.DictReader(stream))["supplementary_files"] == "true"


@pytest.mark.parametrize("new_citation", [False, True], ids=["complete-pin", "new-citation"])
def test_pre_011_pin_during_an_outage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, new_citation: bool
) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_REAL}\n")
    _run(spec)
    pin = spec / "literature.csv"
    with pin.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    del row["supplementary_files"]
    with pin.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row)
        writer.writeheader()
        writer.writerow(row)

    queries: list[str] = []

    def outage(request: httpx.Request) -> httpx.Response:
        queries.append(request.url.params["query"])
        return httpx.Response(503)

    epmc = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(outage))
    )
    monkeypatch.setattr(
        pass_commands,
        "enrich_literature",
        partial(enrich_literature, eutils=_eutils() if new_citation else None, europepmc=epmc),
    )
    command = ["literature", str(spec)]
    if not new_citation:
        completed = CliRunner().invoke(app, command)
        assert (completed.exit_code, queries) == (0, [])
        with pin.open(newline="") as stream:
            assert next(csv.DictReader(stream)) == {**row, "supplementary_files": ""}
        return

    before = pin.read_bytes()
    with (spec / "studies.csv").open("a") as stream:
        stream.write(f"rs334,{_PAYWALLED}\n")
    failed = CliRunner().invoke(app, command)
    assert failed.exit_code == 1
    assert "LITERATURE FAILED: Europe PMC could not be asked" in failed.output
    assert set(queries[0].split(" OR ")) == {f"EXT_ID:{pmid}" for pmid in (_REAL, _PAYWALLED)}
    assert queries[-1] == f"EXT_ID:{_PAYWALLED}"
    assert pin.read_bytes() == before


@pytest.mark.parametrize("batch_size", [1, 2], ids=["full-batch", "mixed-batch"])
def test_an_incidental_pmid_cannot_fail_a_wanted_lookup(tmp_path: Path, batch_size: int) -> None:
    spec = _spec(tmp_path / "s", f"rsid,pmid\nrs334,{_PAYWALLED}\nrs334,{_REAL}\n")
    (spec / "literature.csv").write_text(f"pmid,exists\n{_REAL},true\n")
    queries: list[set[str]] = []

    def search(request: httpx.Request) -> httpx.Response:
        ids = {q.removeprefix("EXT_ID:") for q in request.url.params["query"].split(" OR ")}
        queries.append(ids)
        if _REAL in ids:
            return httpx.Response(503)
        return httpx.Response(200, json=_supplement_search("Y"))

    epmc = EuropePmcClient(
        batch_size=batch_size,
        min_request_interval=0,
        _client=httpx.Client(transport=httpx.MockTransport(search)),
    )
    result = enrich_literature(spec, eutils=_eutils(), europepmc=epmc, crossref=_crossref())
    assert queries[0] == ({_PAYWALLED, _REAL} if batch_size > 1 else {_PAYWALLED})
    assert queries[-1] == {_PAYWALLED}
    assert all(_PAYWALLED in ids for ids in queries)
    assert {r.pmid for r in result.rows if r.exists and r.supplementary_files is None} == {_REAL, _PAYWALLED}


def test_pass_uses_overridden_public_fulltext(tmp_path: Path) -> None:
    quote = _title_of(_PAYWALLED)
    calls: list[str] = []

    class CustomClient(EuropePmcClient):
        def fetch_fulltext(self, pmcid: str) -> str:
            calls.append(pmcid)
            return quote

    recorded = _epmc()
    client = CustomClient(gate=recorded.gate, _client=recorded._client)
    spec = _spec(tmp_path / "s", "rsid,pmid,provenance_quote\n")
    with (spec / "studies.csv").open("a", newline="") as stream:
        csv.writer(stream).writerow(("rs334", _REAL, quote))
    [row] = enrich_literature(spec, eutils=_eutils(), europepmc=client, crossref=_crossref()).rows
    assert calls == [row.pmcid]
    assert (row.quotes_found, row.supplementary_files) == (row.quotes_authored, None)


def test_quote_pin_refresh_keeps_the_pinned_terms(tmp_path: Path) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    (spec / "literature.csv").write_text(
        f"pmid,quotes_authored,license,commercial_use\n{_REAL},1,cc by-nc,false\n"
    )
    result = _run(spec)
    (row,) = result.rows
    assert row.license == "cc by-nc" and row.commercial_use is False
    assert result.noncommercial_quoted == [_REAL]
    assert row.title == _title_of(_REAL) and row.quotes_found == 1


def test_title_rows_offline_report(tmp_path: Path) -> None:
    spec = _spec(
        tmp_path / "spec",
        f'rsid,pmid,provenance_quote\nrs334,"{_REAL};{_PAYWALLED}","{_title_of(_REAL)}"\n',
    )
    _run(spec, check_fulltext=False)
    with (spec / "literature.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    next(row for row in rows if row["pmid"] == _PAYWALLED)["title"] = ""
    with (spec / "literature.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    run = CliRunner().invoke(app, ["literature", str(spec), "--offline"])
    assert run.exit_code == 0
    assert "1 of 1 compared study rows quote the article title" in run.output
    assert "title unknown" in run.output and _PAYWALLED in run.output
    assert "run the pass online" in run.output
    reference = _ASSETS.parent / "reference_examples" / "rs334_dosage"
    (spec / "resolution.csv").write_bytes((reference / "resolution.csv").read_bytes())
    compiled = compile_module(spec, tmp_path / "out", strict=True)
    assert compiled.success, compiled.errors
    assert compiled.warnings_summary["quote_is_title"] == 1
    [line] = [w for w in compiled.warnings if "quote the article title" in w]
    assert "1 of 1" in line and _REAL in line and _PAYWALLED not in line
    assert compiled.warnings_summary["quote_title_unknown"] == 1
    [unknown] = [w for w in compiled.warnings if "title unknown" in w]
    assert _PAYWALLED in unknown and _REAL not in unknown and "run the pass online" in unknown


@pytest.mark.parametrize("bioc", [False, True])
def test_rm820_plain_regex_miss(tmp_path: Path, bioc: bool) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_regex\nrs334,{_REAL},Qcases\n")
    client = _epmc(search=_manuscript_search() if bioc else None)
    if not bioc:

        class TextClient(EuropePmcClient):
            def fetch_fulltext(self, pmcid: str) -> str:
                return "Q cases"

        client = TextClient(_client=client._client, gate=client.gate)
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=client, bioc=_bioc(_BIOC_CLINVAR), check_doi=False
    )
    assert result.rows[0].quotes_found is None
    assert result.quotes_unchecked == 1


@pytest.mark.parametrize("pattern,expected", [("missing", None), ("superscript", 1)])
def test_rm820_suspect_and_regex(tmp_path: Path, pattern: str, expected: int | None) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote,provenance_regex\nrs334,{_REAL},105,{pattern}\n")
    xml = "<article><body>superscript 10<sup>5</sup></body></article>"
    result = enrich_literature(spec, eutils=_eutils(), europepmc=_epmc(xml), check_doi=False)
    assert result.rows[0].quotes_found == expected


def test_rm801_regex_limit(tmp_path: Path) -> None:
    with pytest.raises(LiteratureEnrichmentError, match="regex_timeout must be positive and at most 86,400"):
        enrich_literature(tmp_path, offline=True, regex_timeout=86401)
    with pytest.raises(ValueError, match="regex_timeout must be positive and at most 86,400"):
        regex_matches("abc", "abc", timeout=86401)
    assert regex_matches("abc", "abc", timeout=86400) is True


def test_quote_pin_shared_rule() -> None:
    assert literature.quote_pin_is_current is compiler_manifest.quote_pin_is_current


@pytest.mark.parametrize("case", ["A", "B", "C", "D2", "M"])
def test_completed_quote_search(tmp_path: Path, case: str) -> None:
    pmid = {"C": _ABSENT, "D2": _REAL, "M": _REAL}.get(case, _PAYWALLED)
    prefix = f"rsid,pmid,provenance_quote,provenance_regex\nrs334,{pmid},"
    spec = _spec(tmp_path / "spec", prefix + ("variant interpretations,\n" if case == "M" else ",\n"))
    if case in {"B", "M"}:
        _run(spec)
    quote, regex = ("", "(a|aa)+(b|bb)+(.*)*$Q") if case == "D2" else ("edited words", "")
    (spec / "studies.csv").write_text(prefix + f"{quote},{regex}\n")
    search = _supplement_search(None)
    if case == "M":
        next(r for r in search["resultList"]["result"] if r["pmid"] == pmid).pop("abstractText")
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(None, 404, search) if case == "M" else _epmc(),
        bioc=_bioc(),
        crossref=_crossref(),
        regex_timeout=0.2,
    )
    [pin] = result.rows
    expected = quote_digest(
        [StudyRow(rsid="rs334", pmid=pmid, provenance_quote=quote or None, provenance_regex=regex or None)]
    )
    assert pin.quote_digest == expected and pin.quotes_authored == result.quotes_authored
    assert pin.quotes_found is None and not result.quotes_unexamined
    assert "not looked up" not in result.coverage
    assert not result.title_comparison.unknown
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    assert (
        not {"quote_counter_stale", "quote_is_title", "quote_title_unknown"}
        & compiled.warnings_summary.keys()
    )
    assert ("citation_not_in_pubmed" in compiled.warnings_summary) == (case == "C")
    assert compiled.manifest.literature.quotes_checked == result.quotes_checked == 0
    requests: list[str] = []
    path = spec / "literature.csv"
    before = path.stat()
    assert _counted_pass(spec, requests).rows == result.rows and not requests
    assert path.stat().st_mtime_ns == before.st_mtime_ns


def test_removed_quotes_need_no_body(tmp_path: Path) -> None:
    spec = _spec(tmp_path, f"rsid,pmid\nrs334,{_REAL}\n")
    _legacy_quote_pin(spec)
    result = _run(spec, check_fulltext=False)
    [pin] = result.rows
    assert pin.quotes_authored == 0 and pin.quote_digest == quote_digest([])
    assert pin.quotes_found is None and pin.title == _title_of(_REAL)
    requests: list[str] = []
    assert _counted_pass(spec, requests).rows == result.rows and not requests


@pytest.mark.parametrize("source", ["manual", "pubmed"])
def test_weaker_refresh_names_the_drop(tmp_path: Path, source: str) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},words outside the abstract\n")
    (spec / "literature.csv").write_text(
        f"pmid,quotes_authored,quotes_found,quote_source,source\n{_REAL},1,1,fulltext,{source}\n"
    )
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(None, 404), bioc=_bioc(), check_doi=False
    )
    [pin] = result.rows
    assert (pin.source, pin.quote_source, pin.quotes_found) == (source, "abstract", 0)
    assert "quotes_found fell" in result.coverage and _REAL in result.coverage
    assert "restore access" in result.coverage and "--rederive" in result.coverage


@pytest.mark.parametrize(
    "markup", ["<i>{}</i>", "&lt;i&gt;{}&lt;/i&gt;", "{}?", "[{}]", "{} .", "{}&nbsp;!", "<i></i>&nbsp;?"]
)
def test_registry_title_markup(markup: str) -> None:
    doi = "10.1093/nar/gkx1153"
    title = _CROSSREF[doi]["message"]["title"][0].rstrip(".")
    stored = markup.format(title)
    for pmid in ("NONE", _REAL):
        study = StudyRow(rsid="rs334", pmid=pmid, doi=doi, provenance_quote=title)
        counts = compare_quote_titles(
            [study], [LiteratureRow(pmid=_REAL, title=stored)], doi_titles={doi: stored}
        )
        assert (counts.whole, counts.partial, counts.unknown) == ((1, 0, 0) if title in stored else (0, 0, 1))


@pytest.mark.parametrize("binding", ["missing", "old", "current"])
def test_overlay_quote_report(tmp_path: Path, binding: str) -> None:
    header = f"rsid,pmid,provenance_quote\nrs334,{_REAL},"
    spec = _spec(tmp_path / "spec", header + "first words\n")
    [old] = _run(spec).rows
    quote = "variant interpretations"
    digest = _pin_digest(_REAL, quote)
    correction = f"literature.csv,{_REAL},quotes_found,update,0,hand checked\n"
    if binding != "missing":
        correction += f"literature.csv,{_REAL},quote_digest,update,{digest if binding == 'current' else old.quote_digest},bound\n"
    (spec / "overrides.csv").write_text("table,subject,field,operation,value,reason\n" + correction)
    (spec / "studies.csv").write_text(header + quote + "\n")
    result = _run(spec, search=_supplement_search("N"))
    assert result.rows[0].quotes_found == 1 and result.rows[0].quote_digest == digest
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert compiled.success, compiled.errors
    block = compiled.manifest.literature
    assert block.quotes_found == 0
    assert ("quote_counter_stale" in compiled.warnings_summary) == (binding != "current")
    run = CliRunner().invoke(app, ["literature", str(spec), "--offline"])
    assert run.exit_code == 0 and "overrides.csv changes manifest quote coverage" in run.output
    for report in (result, enrich_literature(spec, offline=True)):
        assert "overrides.csv changes manifest quote coverage" in report.coverage
        assert f"{block.quotes_found} found, {block.quotes_checked} checked" in report.coverage


@pytest.mark.parametrize("quote", ["variant interpretations", ""])
def test_same_quote_lap_is_read_only(tmp_path: Path, quote: str) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    _run(spec)

    def stamps() -> dict[Path, int]:
        return {p: p.stat().st_mtime_ns for p in spec.rglob("*") if p.is_file()}

    before = stamps()
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert not requests and stamps() == before


def test_unknown_title_only(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    _legacy_quote_pin(spec)
    for result in (
        validate_spec(spec, resolve_with_ensembl=False),
        compile_module(spec, tmp_path / "out", resolve_with_ensembl=False),
    ):
        assert "quote_is_title" not in result.warnings_summary
        assert result.warnings_summary["quote_title_unknown"] == 1
        assert any("title unknown" in w and "run the pass online" in w for w in result.warnings)


@pytest.mark.parametrize("status", [404, 503])
def test_rederive_body_answer(tmp_path: Path, status: int) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    [old] = _run(spec).rows
    assert old.quotes_found
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_epmc(None, status),
        bioc=_bioc(status=status),
        check_doi=False,
        rederive=True,
    )
    [pin] = result.rows
    if status == 404:
        assert pin.fulltext_status == "absent" and pin.quote_digest == old.quote_digest
        assert pin.quote_source == "abstract"
    else:
        assert pin == old
        assert result.quotes_found == result.quotes_checked == old.quotes_found
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert not requests


def test_no_fulltext_backfills_title_on_current_pin(tmp_path: Path) -> None:
    quote = "variant interpretations"
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    [before] = _run(spec).rows
    path = spec / "literature.csv"
    with path.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    row["title"] = ""
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row)
        writer.writeheader()
        writer.writerow(row)
    result = _run(spec, check_fulltext=False)
    assert result.rows == [before] and not result.fulltext_checked
    requests: list[str] = []
    assert _counted_pass(spec, requests).rows == [before] and not requests


@pytest.mark.parametrize("second", ["", "words nowhere at all"])
def test_abstract_hit_during_outage(tmp_path: Path, second: str) -> None:
    quote = "freely available"
    rows = [quote, second] if second else [quote]
    spec = _spec(
        tmp_path / "spec", "rsid,pmid,provenance_quote\n" + "".join(f"rs334,{_REAL},{q}\n" for q in rows)
    )
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(None, 503), bioc=_bioc(), crossref=_crossref()
    )
    [pin] = result.rows
    assert pin.quote_digest == _pin_digest(_REAL, *rows)
    assert pin.fulltext_status == "unreachable"
    assert result.quotes_checked == result.quotes_found == 1
    assert result.quotes_unchecked == len(rows) - 1
    block = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False).manifest.literature
    assert block.quotes_checked == block.quotes_found == result.quotes_found
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert bool(requests) == bool(second)


@pytest.mark.parametrize("path", ["refresh", "reset", "rederive"])
@pytest.mark.parametrize("author", ["registry", "curator"])
def test_manual_identifier_across_searches(tmp_path: Path, path: str, author: str) -> None:
    ids = {entry["idtype"]: entry["value"] for entry in _ESUMMARY["result"][_REAL]["articleids"]}
    curator = "10.1000/curator"
    doi = ids["doi"] if author == "registry" else curator
    quote = "variant interpretations"
    header = "rsid,pmid,doi,provenance_quote\n"
    spec = _spec(tmp_path, header + f"rs334,{_REAL},{doi},{'' if path == 'reset' else quote}\n")
    digest = _pin_digest(_REAL, quote) if path == "rederive" else ""
    (spec / "literature.csv").write_text(
        "pmid,doi,pmcid,is_open_access,quotes_authored,quotes_found,quote_source,fulltext_status,source,status,exists,quote_digest,license,commercial_use\n"
        f"{_REAL},{curator},{ids['pmc']},true,1,1,fulltext,retrieved,manual,resolved,true,{digest},cc by-nc,false\n"
    )
    for lap in range(2):
        if lap:
            (spec / "studies.csv").write_text(
                header + f"rs334,{_REAL},{doi},{quote}\nrs334,{_REAL},{doi},ClinVar\n"
            )
        result = _run(
            spec,
            mode="strict",
            check_fulltext=bool(lap) or path != "reset",
            rederive=not lap and path == "rederive",
            check_doi=False,
        )
        assert not result.doi_conflicts and not result.pmcid_conflicts
        assert _records(spec)["citation_identifier"].skipped == "no_reference"
        [pin] = result.rows
        assert (pin.source, pin.doi) == ("manual", curator)
        assert pin.quote_digest and pin.quotes_authored == (2 if lap else int(path != "reset"))
        with (spec / "literature.csv").open() as stream:
            [stored] = csv.DictReader(stream)
        assert stored["license"] == "cc by-nc" and pin.commercial_use is False


@pytest.mark.parametrize("edit", ["delete", "replace", "legacy-delete"])
def test_changed_quotes_do_not_report_a_weaker_search(tmp_path: Path, edit: str) -> None:
    header = "rsid,pmid,provenance_quote\n"
    first = f"rs334,{_REAL},variant interpretations\n"
    spec = _spec(tmp_path, header + first + f"rs334,{_REAL},ClinVar\n")
    old = _run(spec)
    if edit == "legacy-delete":
        (spec / "literature.csv").write_text(f"pmid,quotes_authored,quotes_found\n{_REAL},2,2\n")
    replacement = f"rs334,{_REAL},words nowhere at all\n" if edit == "replace" else ""
    (spec / "studies.csv").write_text(header + first + replacement)
    result = _run(spec, search=_supplement_search("N"))
    assert result.quotes_found < old.quotes_found
    assert "quotes_found fell" not in result.coverage


def test_rederive_optional_search(tmp_path: Path) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},variant interpretations\n")
    _run(spec)

    def serve(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(503)
        return httpx.Response(200, text="<article><p>different words</p></article>")

    client = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(serve))
    )
    result = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False, rederive=True)
    assert result.rows[0].quotes_found == 0
    assert "quotes_found fell" in result.coverage


@pytest.mark.parametrize("field,value", [("quotes_found", "1"), ("quote_source", "abstract")])
@pytest.mark.parametrize("binding", ["missing", "old", "current"])
def test_reverse_verdict_binding(tmp_path: Path, field: str, value: str, binding: str) -> None:
    header = f"rsid,pmid,provenance_quote\nrs334,{_REAL},"
    spec = _spec(tmp_path / "spec", header + "variant interpretations\n")
    [old] = _run(spec).rows
    quote = "words nowhere in this article"
    digest = _pin_digest(_REAL, quote)
    changes = f"literature.csv,{_REAL},{field},update,{value},hand checked\n"
    if binding != "missing":
        changes += f"literature.csv,{_REAL},quote_digest,update,{digest if binding == 'current' else old.quote_digest},binding\n"
    (spec / "overrides.csv").write_text("table,subject,field,operation,value,reason\n" + changes)
    (spec / "studies.csv").write_text(header + quote + "\n")
    assert _run(spec, search=_supplement_search("N")).quotes_found == 0
    first = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    reverse = reverse_module(tmp_path / "out", tmp_path / "rev")
    again = compile_module(reverse, tmp_path / "again", resolve_with_ensembl=False)
    assert again.manifest.artifact.digest == first.manifest.artifact.digest
    with next(reverse.rglob("literature.csv")).open() as stream:
        [restored] = csv.DictReader(stream)
    assert restored["quote_digest"] == (digest if binding == "current" else "")
    block = first.manifest.literature
    offline = enrich_literature(reverse, offline=True)
    assert (offline.quotes_found, offline.quotes_checked) == (block.quotes_found, block.quotes_checked)
    if binding != "current":
        if binding == "old":
            next(reverse.rglob("overrides.csv")).unlink()
        requests: list[str] = []
        refreshed = _counted_pass(reverse, requests)
        assert requests and refreshed.quotes_found == 0
        after = compile_module(reverse, tmp_path / "after", resolve_with_ensembl=False)
        assert after.manifest.literature.quotes_found == refreshed.quotes_found
        assert after.manifest.literature.quotes_checked == refreshed.quotes_checked


@pytest.mark.parametrize("sign", list("-−–‐‑－+"))
@pytest.mark.parametrize(
    "fragment,quote",
    [
        ("0.2 @ 0.5 per allele", "@0.5 per allele"),
        ("<table><tr><td>0.2</td><td>@0.5</td></tr></table>", "0.2@0.5"),
        ("x @ .5", "@.5"),
        ("a] @5", "a]@5"),
        ("8% @ 5", "@5"),
        ("(4)@5", "(4) @5"),
    ],
)
def test_sign_changes_role(sign: str, fragment: str, quote: str) -> None:
    article = literature._jats_article(f"<article><p>{fragment.replace('@', sign)}</p></article>")
    assert article is not None
    assert literature._Body.from_article(article).matches(quote.replace("@", sign)) is None


@pytest.mark.parametrize(
    "fragment,quote",
    [
        ("β = - 0.5", "β = -0.5"),
        ("10<sup>-5</sup>", "10-5"),
        ("10<sup>-5</sup>", "10 -5"),
        ("0.2 - 0.5", "0.2-0.5"),
        ("0.2 ± 0.5", "±0.5"),
        ("x - 5 and y = -5", "-5"),
        ("x-5", "-5"),
        ("x - 5", "- 5"),
    ],
)
def test_sign_keeps_role_or_spacing(fragment: str, quote: str) -> None:
    article = literature._jats_article(f"<article><p>{fragment}</p></article>")
    assert article is not None
    assert literature._Body.from_article(article).matches(quote) is True


def test_legacy_pin_fully_found_in_abstract(tmp_path: Path) -> None:
    quote = "freely available"
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},{quote}\n")
    _legacy_quote_pin(spec)
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(None, 503), bioc=_bioc(), crossref=_crossref()
    )
    [pin] = result.rows
    assert pin.quote_digest == _pin_digest(_REAL, quote)
    assert pin.quote_source == "abstract" and result.quotes_checked == result.quotes_found == 1
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert not requests


def test_rederive_keeps_abstract_if_lookup_fails(tmp_path: Path) -> None:
    spec = _spec(tmp_path, f"rsid,pmid,provenance_quote\nrs334,{_REAL},freely available\n")
    first = enrich_literature(
        spec, eutils=_eutils(), europepmc=_epmc(None, 404), bioc=_bioc(), check_doi=False
    )
    assert first.quotes_found == 1

    def serve(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503 if request.url.path.endswith("/search") else 404)

    client = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(serve))
    )
    second = enrich_literature(
        spec, eutils=_eutils(), europepmc=client, bioc=_bioc(), check_doi=False, rederive=True
    )
    assert second.rows == first.rows and second.quotes_found == first.quotes_found
