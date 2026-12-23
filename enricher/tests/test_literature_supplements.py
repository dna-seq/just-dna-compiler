"""RM496. Recorded article responses with in-memory files at Europe PMC's supplement route."""

import multiprocessing
from collections.abc import Callable, Iterator
from functools import partial
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher import literature
from just_dna_enricher.cli import app, pass_commands
from just_dna_enricher.literature import EuropePmcClient, enrich_literature
from just_dna_format import verification
from typer.testing import CliRunner

from enricher.tests.test_literature import (
    _BIOC_CLINVAR,
    _FULLTEXT_XML,
    _REAL,
    _bioc,
    _eutils,
    _spec,
    _supplement_search,
)
from enricher.tests.test_literature_doi_only import _DOI_SEARCH, _PREPRINT, _PREPRINT_NXML, _REPO_METADATA

openpyxl = pytest.importorskip("openpyxl")
pypdf = pytest.importorskip("pypdf")
pdf_objects = pytest.importorskip("pypdf.generic")


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)
    monkeypatch.setattr("time.sleep", lambda seconds: None)


def _zip(files: dict[str, bytes]) -> bytes:
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return stream.getvalue()


def _xlsx(phrase: str) -> bytes:
    stream = BytesIO()
    book = openpyxl.Workbook()
    book.create_sheet().append(phrase.split())
    book.save(stream)
    return stream.getvalue()


def _pdf(text: str = "") -> bytes:
    stream = BytesIO()
    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(width=500, height=500)
    if text:
        name = pdf_objects.NameObject
        font = pdf_objects.DictionaryObject(
            {
                name("/Type"): name("/Font"),
                name("/Subtype"): name("/Type1"),
                name("/BaseFont"): name("/Helvetica"),
            }
        )
        page["/Resources"][name("/Font")] = pdf_objects.DictionaryObject({name("/F1"): font})
        content = pdf_objects.DecodedStreamObject()
        content.set_data(f"BT /F1 10 Tf 20 20 Td ({text}) Tj ET".encode())
        page.replace_contents(content)
    writer.write(stream)
    return stream.getvalue()


def _article(
    reply: Callable[[], httpx.Response], *, access: str = "Y", xml: str = _FULLTEXT_XML
) -> EuropePmcClient:
    search = _supplement_search("Y")
    record = next(r for r in search["resultList"]["result"] if r["pmid"] == _REAL)
    record.update(isOpenAccess=access, license="cc by-nc")

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=search)
        if request.url.path.endswith("/fullTextXML"):
            return httpx.Response(200, text=xml)
        assert request.url.path.endswith(f"/{record['pmcid']}/supplementaryFiles")
        assert request.url.params["includeInlineImage"] == "false"
        return reply()

    return EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )


def _study(path: Path, *quotes: str) -> Path:
    return _spec(path, "rsid,pmid,provenance_quote\n" + "".join(f"rs334,{_REAL},{q}\n" for q in quotes))


def test_every_file_and_body_settle_once_and_round_trip(tmp_path: Path) -> None:
    files = {
        "tables.xlsx": _xlsx("workbook only"),
        "a.csv": b"comma,only",
        "a.tsv": b"tab\tonly",
        "a.txt": b"ClinVar\nplain only",
        "notes.PDF": _pdf("pdf only"),
    }
    quotes = ["workbook only", "comma only", "tab only", "plain only", "pdf only", "ClinVar", "never present"]
    spec = _study(tmp_path / "spec", *quotes)
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
        check_doi=False,
    )
    [row] = result.rows
    assert row.quote_source == "supplement" and row.supplementary_files is True
    assert row.commercial_use is False and row.license == "cc by-nc"
    assert result.quotes_checked == len(quotes) and result.quotes_found == len(quotes[:-1])
    assert not any(
        b"workbook only" in p.read_bytes() for p in spec.rglob("*") if p.is_file() and p.name != "studies.csv"
    )
    first = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert first.success, first.errors
    assert first.manifest.literature.quotes_checked == len(quotes)
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = compile_module(tmp_path / "rev", tmp_path / "again", resolve_with_ensembl=False)
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert first.manifest.literature == second.manifest.literature
    rerun = enrich_literature(
        spec, eutils=_eutils(), europepmc=_article(lambda: pytest.fail("already complete"))
    )
    assert rerun.rows == result.rows


def test_partial_search_reports_each_reason_and_keeps_hits(tmp_path: Path) -> None:
    files = {
        "scan.pdf": _pdf(),
        "chart.png": b"chart",
        "source.doc": b"source",
        "broken.xlsx": b"not a book",
        "table.txt": b"located here",
    }
    result = enrich_literature(
        _study(tmp_path, "located here", "missing phrase"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
        check_doi=False,
    )
    [row] = result.rows
    assert (row.quote_source, row.supplementary_files) == ("fulltext", True)
    assert result.quotes_found == result.quotes_checked == result.quotes_unchecked == 1
    assert _REAL in result.coverage and "unread supplements" in result.coverage
    assert "no text layer" in result.coverage and "scan.pdf" in result.coverage
    assert "unsupported type (2)" in result.coverage and "chart.png, source.doc" in result.coverage
    assert "unreadable file" in result.coverage and "broken.xlsx" in result.coverage
    assert "supplementary files were not searched for" not in result.coverage
    assert "chart.png" not in "".join(p.read_text() for p in tmp_path.rglob("*.json"))


def test_stream_stops_at_cap_and_rerun_can_raise_it(tmp_path: Path) -> None:
    archive = _zip({"table.txt": b"located here"})
    cap = len(archive) - 1
    consumed = bytearray()

    def chunks() -> Iterator[bytes]:
        for byte in archive:
            consumed.append(byte)
            yield bytes([byte])

    spec = _study(tmp_path, "located here")
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=chunks())),
        check_doi=False,
        supplement_max_bytes=cap,
    )
    assert bytes(consumed) == archive[:cap]
    assert result.quotes_checked == result.quotes_found == 0
    assert "size cap" in result.coverage and result.rows[0].quote_source == "fulltext"
    healed = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=len(archive),
    )
    assert healed.rows[0].quote_source == "supplement" and healed.quotes_found == 1


def test_missing_extra_says_so_without_download(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(literature, "_SUPPLEMENTS_AVAILABLE", False)
    result = enrich_literature(
        _study(tmp_path, "unknown words"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: pytest.fail("no extra")),
    )
    assert "install just-dna-enricher[supplements]" in result.coverage and _REAL in result.coverage
    assert result.rows[0].quote_source == "fulltext" and result.quotes_checked == 0


@pytest.mark.parametrize("failure", ["transport", "html", "empty", "retired"])
def test_failed_archive_is_not_absence(tmp_path: Path, failure: str) -> None:
    attempts = 0

    def reply() -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if failure == "transport":
            raise httpx.ReadError("broken")
        if failure == "retired":
            return httpx.Response(410)
        return httpx.Response(200, content=b"<html>maintenance</html>" if failure == "html" else _zip({}))

    result = enrich_literature(
        _study(tmp_path, "maintenance"), eutils=_eutils(), europepmc=_article(reply), check_doi=False
    )
    assert attempts == (3 if failure == "transport" else 1)
    assert result.quotes_checked == 0 and result.rows[0].fulltext_status == "retrieved"
    assert "could not fetch" in result.coverage and _REAL in result.coverage
    if failure in ("html", "empty"):
        assert "could not fetch a valid archive" in result.coverage
    if failure == "retired":
        assert "could not fetch (route retired)" in result.coverage


def test_closed_bioc_article_never_downloads_supplements(tmp_path: Path) -> None:
    result = enrich_literature(
        _study(tmp_path, "unknown words"),
        eutils=_eutils(),
        check_doi=False,
        bioc=_bioc(_BIOC_CLINVAR),
        europepmc=_article(lambda: pytest.fail("closed"), access="N"),
    )
    assert "open access unconfirmed" in result.coverage and result.quotes_checked == 0


def test_cli_passes_byte_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _study(tmp_path, "unknown words")
    epmc = _article(lambda: httpx.Response(200, content=_zip({"x.txt": b"unknown words"})))
    monkeypatch.setattr(
        pass_commands, "enrich_literature", partial(enrich_literature, europepmc=epmc, eutils=_eutils())
    )
    run = CliRunner().invoke(app, ["literature", str(spec), "--no-doi", "--supplement-max-bytes", "1"])
    assert run.exit_code == 0, run.output
    assert "size cap" in run.output and "0/1 found" in run.output


def test_preprint_uses_the_listed_supplement_not_figures(tmp_path: Path) -> None:
    files = [dict(entry) for entry in _REPO_METADATA["files"]]
    entry = next(f for f in files if f["type"] == "supplement")
    entry.update(filename="table.tsv", mimeType="text/tab-separated-values")

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=_DOI_SEARCH[_PREPRINT])
        if request.url.params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        if request.url.params["fileName"].endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        assert request.url.params["fileName"] == entry["filename"]
        return httpx.Response(200, content=b"preprint\tunique")

    epmc = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )
    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},preprint unique\n")
    [citation] = enrich_literature(spec, europepmc=epmc, check_doi=False).doi_citations
    assert citation.quote_source == "supplement" and citation.quotes_found == citation.quotes_checked() == 1


def test_incomplete_archive_reports_missing_jats_member(tmp_path: Path) -> None:
    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink"><media xlink:href="omitted.xlsx"/></supplementary-material></article>',
    )
    archive = _zip({"one.txt": b"one end", "two.txt": b"start two"})
    result = enrich_literature(
        _study(tmp_path, "end start"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=archive), xml=xml),
    )
    assert "missing from archive" in result.coverage and "omitted.xlsx" in result.coverage
    assert "some supplementary files were unread for" in result.coverage
    assert result.quotes_found == result.quotes_checked == 0


def test_regex_match_in_a_supplement_uses_the_body_matcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Exercise the real worker without requiring a forkserver socket.
    monkeypatch.setattr(literature, "multiprocessing", multiprocessing.get_context("spawn"))
    spec = _spec(tmp_path, f"rsid,pmid,provenance_regex\nrs334,{_REAL},workbook[ ]+only\n")
    archive = _zip({"table.xlsx": _xlsx("Workbook only")})
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        check_doi=False,
        regex_timeout=2,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
    )
    assert result.quotes_found == result.quotes_checked == 1


def test_invalid_cap_refuses_before_lookup(tmp_path: Path) -> None:
    with pytest.raises(literature.LiteratureEnrichmentError, match="supplement_max_bytes must be positive"):
        enrich_literature(_study(tmp_path, "never asked"), supplement_max_bytes=0)


def test_a_200_error_document_does_not_settle_a_miss(tmp_path: Path) -> None:
    archive = _zip({"service.txt": b"<html>maintenance</html>"})
    result = enrich_literature(
        _study(tmp_path, "maintenance"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
    )
    assert result.quotes_found == result.quotes_checked == 0
    assert "unreadable file" in result.coverage and "service.txt" in result.coverage


def test_pinned_search_retains_hits_during_body_outage(tmp_path: Path) -> None:
    spec = _study(tmp_path, "first", "second")
    (spec / "literature.csv").write_text(
        "pmid,pmcid,is_open_access,quotes_authored,quotes_found,quote_source,supplementary_files,fulltext_status\n"
        f"{_REAL},PMC5753237,true,2,1,fulltext,true,retrieved\n"
    )
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        check_doi=False,
        bioc=_bioc(),
        europepmc=_article(lambda: pytest.fail("missing body"), xml="<html/>"),
    )
    assert "could not fetch body again" in result.coverage
    assert result.quotes_found == result.quotes_checked == 1


def test_no_file_list_reports_a_gap(tmp_path: Path) -> None:
    search = _supplement_search("Y")
    record = next(r for r in search["resultList"]["result"] if r["pmid"] == _REAL)
    del record["pmcid"]
    epmc = EuropePmcClient(
        _client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=search)))
    )
    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{record['doi']},missing phrase\n")
    result = enrich_literature(spec, europepmc=epmc, check_doi=False)
    assert "could not fetch file list" in result.coverage
    assert result.doi_citations[0].quotes_checked() == 0


def test_text_only_client_withholds_misses(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(EuropePmcClient, "_download_supplement")
    result = enrich_literature(
        _study(tmp_path, "unknown words"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: pytest.fail("legacy client")),
    )
    assert "client cannot fetch supplements" in result.coverage
    assert result.quotes_checked == 0


def test_a_pmid_and_a_doi_for_one_article_share_the_cap(tmp_path: Path) -> None:
    record = next(r for r in _supplement_search("Y")["resultList"]["result"] if r["pmid"] == _REAL)
    archive = _zip({"table.txt": b"table evidence"})
    downloads = 0

    def reply() -> httpx.Response:
        nonlocal downloads
        downloads += 1
        return httpx.Response(200, content=archive)

    spec = _spec(
        tmp_path,
        f"rsid,pmid,doi,provenance_quote\nrs334,{_REAL},,table evidence\n"
        f"rs334,NONE,{record['doi']},different question\n",
    )
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=_article(reply), check_doi=False, supplement_max_bytes=len(archive)
    )
    assert downloads == 1
    assert result.rows[0].quote_source == "supplement"
    assert result.doi_citations[0].quotes_checked() == 0 and "size cap" in result.coverage


def test_positive_backfill_searches_a_known_open_pin_this_run(tmp_path: Path) -> None:
    spec = _study(tmp_path, "table evidence")
    with (spec / "studies.csv").open("a") as stream:
        stream.write("rs334,12345678,\n")
    (spec / "literature.csv").write_text(
        "pmid,pmcid,is_open_access,quotes_authored,quotes_found,quote_source,fulltext_status,license\n"
        f"{_REAL},PMC5753237,true,1,0,fulltext,retrieved,cc by\n"
    )
    archive = _zip({"table.txt": b"table evidence"})
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
    )
    row = next(r for r in result.rows if r.pmid == _REAL)
    assert row.supplementary_files and row.quote_source == "supplement"
    assert row.quotes_found == row.quotes_authored and row.license == "cc by"


@pytest.mark.parametrize("last_text", [b"more prose", b"table match"])
def test_a_supplement_regex_timeout_can_only_be_settled_by_a_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, last_text: bytes
) -> None:
    monkeypatch.setattr(literature, "multiprocessing", multiprocessing.get_context("spawn"))
    spec = _spec(tmp_path, f"rsid,pmid,provenance_regex\nrs334,{_REAL},table match|marker(a+)+$\n")
    archive = _zip({"slow.txt": b"marker" + b"a" * 50 + b"!", "next.txt": last_text})
    [row] = enrich_literature(
        spec,
        eutils=_eutils(),
        check_doi=False,
        regex_timeout=0.25,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
    ).rows
    if last_text == b"table match":
        assert row.quotes_found == row.quotes_checked() == 1
    else:
        assert row.quotes_found is None and row.quotes_checked() == 0
