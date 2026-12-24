"""RM496. Recorded article responses with in-memory files at Europe PMC's supplement route."""

import logging
import multiprocessing
from collections.abc import Callable, Iterator
from functools import partial
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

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
from enricher.tests.test_literature_doi_only import (
    _BODY_QUOTE,
    _DOI_SEARCH,
    _PREPRINT,
    _PREPRINT_NXML,
    _REPO_METADATA,
)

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
    records = list(tmp_path.rglob("verification.json"))
    assert records and all("chart.png" not in p.read_text() for p in records)
    assert "fulltext misses remain unchecked because" in result.coverage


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
        rederive=True,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=len(archive),
    )
    assert healed.rows[0].quote_source == "supplement" and healed.quotes_found == 1


@pytest.mark.parametrize("shape", ["trickle", "dropped"])
def test_a_slow_archive_stops_at_the_time_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shape: str
) -> None:
    """RM671: Europe PMC streamed PMC9729111's archive slowly and dropped it part way, live on
    2026-12-24, and each retry began again from the first byte. The limit spans the retries."""
    now = [0.0]
    monkeypatch.setattr(literature, "monotonic", lambda: now[0])
    archive = _zip({"table.txt": b"located here"})
    attempts = 0

    def reply() -> httpx.Response:
        nonlocal attempts
        attempts += 1

        def chunks() -> Iterator[bytes]:
            for byte in archive:
                if shape == "dropped":
                    now[0] += literature.DEFAULT_SUPPLEMENT_SECONDS + 1
                    raise httpx.ReadError("peer closed connection")
                now[0] += literature.DEFAULT_SUPPLEMENT_SECONDS / 2 + 1
                yield bytes([byte])

        return httpx.Response(200, content=chunks())

    result = enrich_literature(
        _study(tmp_path, "located here"), eutils=_eutils(), europepmc=_article(reply), check_doi=False
    )
    # The trickle is cut at its second byte and never retried. The drop is a transport failure,
    # which is retried, but the attempt it would start is never sent: the allowance is spent.
    assert attempts == 1
    # The recorded body names no supplement, so the archive's gap is reported without names.
    assert result.unread_supplements == {_REAL: {"time limit": []}}
    assert result.rows[0].quote_source == "fulltext" and result.quotes_found == 0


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


@pytest.mark.parametrize("failure", ["transport", "html", "media", "empty", "retired"])
def test_failed_archive_is_not_absence(tmp_path: Path, failure: str) -> None:
    attempts = 0

    def reply() -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if failure == "transport":
            raise httpx.ReadError("broken")
        if failure == "media":
            return httpx.Response(
                200, content=_zip({"valid.txt": b"maintenance"}), headers={"Content-Type": "text/html"}
            )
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


_PDF_REFUSED = {"error": "PDF link has expired or is invalid"}


@pytest.mark.parametrize(
    "address",
    [
        "https://plus.europepmc.org/download/0b5e.pdf",
        "http://plus.europepmc.org/download/0b5e.pdf",
        "https://plus.europepmc.org.example.com/download/0b5e.pdf",
        None,
    ],
)
def test_a_preprint_pdf_is_read_from_its_listed_address(tmp_path: Path, address: str | None) -> None:
    """RM671, measured live on 2026-12-24: the repository's `type=FILE` request answered 403 with
    `_PDF_REFUSED` for all 11 PDF supplements sampled and served all 14 of other types, while each
    listing's own `url` served the same PDF. Only an https address on a Europe PMC host is followed.
    """
    files = [dict(entry) for entry in _REPO_METADATA["files"]]
    entry = next(f for f in files if f["type"] == "supplement")
    entry.update(filename="appendix.pdf", mimeType="application/pdf")
    if address is not None:
        entry["url"] = address
    asked: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=_DOI_SEARCH[_PREPRINT])
        if request.url.host == "plus.europepmc.org":
            asked.append("listed")
            return httpx.Response(200, content=_pdf("preprint unique"))
        assert request.url.host == "europepmc.org", request.url
        if request.url.params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        if request.url.params["fileName"].endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        asked.append("by name")
        return httpx.Response(403, json=_PDF_REFUSED)

    epmc = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )
    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},preprint unique\n")
    result = enrich_literature(spec, europepmc=epmc, check_doi=False)
    [citation] = result.doi_citations
    if address == "https://plus.europepmc.org/download/0b5e.pdf":
        assert asked == ["listed"]
        assert citation.quote_source == "supplement" and citation.quotes_found == 1
    else:
        # Unlisted or not followed: asked by name, refused, and the miss withheld rather than settled.
        assert asked == ["by name"]
        assert citation.quote_source == "fulltext" and citation.quotes_found == 0
        assert "could not fetch" in result.coverage and "appendix.pdf" in result.coverage


@pytest.mark.parametrize("reply", ["refused", "gone", "redirected", "outage"])
def test_a_listed_address_that_does_not_serve_falls_back_to_the_name(
    tmp_path: Path, reply: str, caplog: pytest.LogCaptureFixture
) -> None:
    """A refusal (4xx) or a redirect from the listed address is answered-and-rejected, so the
    request by name is asked next; a redirect is never followed, since it could leave Europe PMC.
    An outage (5xx, after its retries) is not a refusal and withholds without the second request."""
    files = [dict(entry) for entry in _REPO_METADATA["files"]]
    entry = next(f for f in files if f["type"] == "supplement")
    entry.update(filename="table.tsv", mimeType="text/tab-separated-values")
    entry["url"] = "https://plus.europepmc.org/download/0b5e.tsv"
    asked: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=_DOI_SEARCH[_PREPRINT])
        if request.url.host == "plus.europepmc.org":
            asked.append("listed")
            if reply == "redirected":
                return httpx.Response(302, headers={"Location": "https://example.com/table.tsv"})
            return httpx.Response({"refused": 403, "gone": 410}.get(reply, 503), json=_PDF_REFUSED)
        assert request.url.host == "europepmc.org", request.url
        if request.url.params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        if request.url.params["fileName"].endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        asked.append("by name")
        return httpx.Response(200, content=b"preprint\tunique")

    epmc = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )
    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},preprint unique\n")
    caplog.set_level(logging.INFO, logger=literature.__name__)
    result = enrich_literature(spec, europepmc=epmc, check_doi=False)
    [citation] = result.doi_citations
    assert ("listed address did not serve table.tsv" in caplog.text) is (reply != "outage")
    if reply == "outage":
        assert asked == ["listed"] * 3
        assert citation.quote_source == "fulltext" and citation.quotes_found == 0
        assert "could not fetch" in result.coverage and "table.tsv" in result.coverage
    else:
        assert asked == ["listed", "by name"]
        assert citation.quote_source == "supplement" and citation.quotes_found == 1


@pytest.mark.parametrize("seconds", [0.0, -1.0, float("nan")])
def test_a_time_limit_that_is_not_positive_is_refused(seconds: float) -> None:
    with pytest.raises(ValueError, match="supplement_seconds must be positive"):
        EuropePmcClient(supplement_seconds=seconds)
    # A field set after construction is refused where it is read, before any request.
    client = EuropePmcClient(
        _client=httpx.Client(transport=httpx.MockTransport(lambda r: pytest.fail("asked")))
    )
    client.supplement_seconds = seconds
    with pytest.raises(ValueError, match="supplement_seconds must be positive"):
        client.download_supplement("PMC1", max_bytes=1)


def _preprint_listing(files: list[object], downloads: list[str]) -> EuropePmcClient:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            # Two DOI records can point to the same PPR id.
            doi = request.url.params["query"].split('"')[1]
            record = _DOI_SEARCH[_PREPRINT]["resultList"]["result"][0]
            return httpx.Response(200, json={"resultList": {"result": [{**record, "doi": doi}]}})
        if request.url.params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        name = request.url.params["fileName"]
        if name.endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        downloads.append(name)
        return httpx.Response(200, text=Path(name).stem)

    return EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )


@pytest.mark.parametrize(
    "defect", ["image", "supplement", "non-object", "missing", "before", "empty-xml", "only"]
)
def test_malformed_listing_preserves_jats_and_counts_the_gap(tmp_path: Path, defect: str) -> None:
    xml = next(f for f in _REPO_METADATA["files"] if f["type"] == "xml")
    bad: object
    if defect in ("image", "supplement"):
        entry = next(f for f in _REPO_METADATA["files"] if f["type"] == defect)
        bad = {**entry, "type": None}
    elif defect == "missing":
        bad = {"filename": "untyped.txt"}
    elif defect == "empty-xml":
        bad = {"type": "xml", "filename": "", "mimeType": None}
    else:
        bad = "non-object"
    files = [xml, bad]
    if defect in ("before", "empty-xml"):
        files.reverse()
    if defect != "only":
        files.append({"type": "supplement", "filename": "extra.txt", "mimeType": "text/plain"})
    downloads: list[str] = []
    spec = _spec(
        tmp_path,
        f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},{_BODY_QUOTE}\n"
        f"rs334,NONE,{_PREPRINT},missing phrase\n",
    )
    result = enrich_literature(spec, europepmc=_preprint_listing(files, downloads), check_doi=False)
    [citation] = result.doi_citations
    assert citation.fulltext_status == "retrieved" and citation.quotes_found == 1
    assert citation.quote_source == "fulltext" and citation.quotes_checked() == 1
    assert downloads == ([] if defect == "only" else ["extra.txt"])
    assert "malformed listing entry (1)" in result.coverage
    assert "could not fetch file list" not in result.coverage


@pytest.mark.parametrize("shared", [False, True])
def test_preprint_stops_at_last_hit_without_claiming_later_files(tmp_path: Path, shared: bool) -> None:
    files = [f for f in _REPO_METADATA["files"] if f["type"] == "xml"]
    files.extend(
        {"type": "supplement", "filename": name, "mimeType": "text/plain"}
        for name in ("firstproof.txt", "secondproof.txt", "unused.txt")
    )
    downloads: list[str] = []
    rows = f"rs334,NONE,{_PREPRINT},firstproof\n"
    if shared:
        rows += f"rs334,NONE,{_PREPRINT}.v2,secondproof\n"
    spec = _spec(tmp_path, "rsid,pmid,doi,provenance_quote\n" + rows)
    result = enrich_literature(spec, europepmc=_preprint_listing(files, downloads), check_doi=False)
    assert downloads == (["firstproof.txt", "secondproof.txt"] if shared else ["firstproof.txt"])
    for citation in result.doi_citations:
        assert citation.quotes_found == citation.quotes_checked() == 1
        assert citation.quote_source == "fulltext"
    assert not result.unread_supplements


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
        rederive=True,
        bioc=_bioc(),
        europepmc=_article(lambda: pytest.fail("missing body"), xml="<html/>"),
    )
    assert "could not fetch body again" in result.coverage and _REAL in result.coverage
    assert not result.unread_supplements and "supplementaryFiles" not in result.coverage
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
    monkeypatch.delattr(EuropePmcClient, "download_supplement")
    result = enrich_literature(
        _study(tmp_path, "unknown words"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: pytest.fail("legacy client")),
    )
    assert "client cannot fetch supplements" in result.coverage
    assert result.quotes_checked == 0


@pytest.mark.parametrize("available", [True, False])
def test_a_pmid_and_a_doi_for_one_article_reuse_the_search(tmp_path: Path, available: bool) -> None:
    record = next(r for r in _supplement_search("Y")["resultList"]["result"] if r["pmid"] == _REAL)
    archive = _zip({"table.txt": b"table evidence"})
    downloads = 0

    def reply() -> httpx.Response:
        nonlocal downloads
        downloads += 1
        return httpx.Response(200, content=archive) if available else httpx.Response(410)

    spec = _spec(
        tmp_path,
        f"rsid,pmid,doi,provenance_quote\nrs334,{_REAL},,table evidence\n"
        f"rs334,NONE,{record['doi']},different question\n",
    )
    result = enrich_literature(
        spec, eutils=_eutils(), europepmc=_article(reply), check_doi=False, supplement_max_bytes=len(archive)
    )
    assert downloads == 1
    [citation] = result.doi_citations
    if not available:
        assert result.rows[0].quotes_checked() == citation.quotes_checked() == 0
        assert result.unread_supplements == {
            key: {"could not fetch (route retired)": []} for key in (_REAL, citation.doi)
        }
        return
    assert result.rows[0].quote_source == "supplement"
    assert citation.quote_source == "supplement" and citation.quotes_checked() == 1
    assert citation.quotes_found == 0 and result.rows[0].quotes_found == 1
    assert not result.unread_supplements


def test_positive_backfill_does_not_reopen_a_body_pin(tmp_path: Path) -> None:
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
    assert row.supplementary_files and row.quote_source == "fulltext"
    assert row.quotes_found == 0 and row.license == "cc by"
    assert not result.fulltext_checked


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


@pytest.mark.parametrize("recover", [True, False])
def test_partial_transfer_does_not_spend_the_cap(tmp_path: Path, recover: bool) -> None:
    """A file well under the cap, whose first attempt dropped mid-stream."""
    archive = _zip({"table.txt": b"located here " + b"evidence" * 40})
    attempts = 0

    def reply() -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1 or not recover:

            def broken() -> Iterator[bytes]:
                yield archive[: len(archive) - 10]
                raise httpx.ReadError("connection reset")

            return httpx.Response(200, content=broken(), headers={"Content-Length": str(len(archive))})
        return httpx.Response(200, content=archive)

    cap = len(archive) + 100  # the file is under the cap
    result = enrich_literature(
        _study(tmp_path, "located here"),
        eutils=_eutils(),
        europepmc=_article(reply),
        check_doi=False,
        supplement_max_bytes=cap,
    )
    assert "size cap" not in result.coverage
    if recover:
        assert attempts == 2 and result.quotes_found == 1
    else:
        assert attempts == 3 and "could not fetch" in result.coverage
        assert result.quotes_checked == 0


def test_exactly_cap_sized_stream_is_refused(tmp_path: Path) -> None:
    archive = _zip({"table.txt": b"located here"})

    def chunks() -> Iterator[bytes]:
        yield archive

    result = enrich_literature(
        _study(tmp_path, "located here"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=chunks())),
        check_doi=False,
        supplement_max_bytes=len(archive),
    )
    assert "size cap" in result.coverage


def test_over_cap_member_is_never_inflated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED) as zf:
        zf.writestr("big.txt", b"located here " + b"0" * 500_000)
    archive = stream.getvalue()

    def refuse_open(*args: object, **kwargs: object) -> None:
        pytest.fail("over-cap member opened")

    monkeypatch.setattr(ZipFile, "open", refuse_open)
    result = enrich_literature(
        _study(tmp_path, "located here"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=len(archive) + 1,
    )
    assert result.unread_supplements == {_REAL: {"size cap": ["big.txt"]}}
    assert result.quotes_checked == 0


def test_over_cap_workbook_is_never_opened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    workbook = _xlsx("located here " + "evidence " * 500)
    archive = _zip({"big.xlsx": workbook})
    cap = len(archive) + 1
    with ZipFile(BytesIO(workbook)) as parts:
        assert sum(part.file_size for part in parts.infolist()) > cap

    def refuse_load(*args: object, **kwargs: object) -> None:
        pytest.fail("over-cap workbook opened")

    monkeypatch.setattr(literature, "load_workbook", refuse_load)
    result = enrich_literature(
        _study(tmp_path, "located here"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=cap,
    )
    assert result.unread_supplements == {_REAL: {"size cap": ["big.xlsx"]}}
    assert result.quotes_checked == 0 and result.rows[0].quote_source == "fulltext"


def test_workbook_parts_spend_the_remaining_allowance(tmp_path: Path) -> None:
    workbook = _xlsx("located here")
    with ZipFile(BytesIO(workbook)) as parts:
        expanded = sum(part.file_size for part in parts.infolist())
    archive = _zip({"exact.xlsx": workbook, "later.txt": b"more evidence"})
    result = enrich_literature(
        _study(tmp_path, "located here", "more evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=len(workbook) + expanded,
    )
    assert result.unread_supplements == {_REAL: {"size cap": ["later.txt"]}}
    assert result.quotes_found == result.quotes_checked == 1


def _two_page_pdf() -> bytes:
    text_page = pypdf.PdfReader(BytesIO(_pdf("Supplementary Table S1 cover"))).pages[0]
    writer = pypdf.PdfWriter()
    writer.add_page(text_page)
    writer.add_blank_page(width=500, height=500)  # stands in for a scanned table page
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def test_body_found_everything_skips_download(tmp_path: Path) -> None:
    downloads = 0

    def reply() -> httpx.Response:
        nonlocal downloads
        downloads += 1
        return httpx.Response(200, content=_zip({"x.txt": b"nothing"}))

    # "ClinVar" is in the recorded body (_FULLTEXT_XML), as the supplements test relies on.
    enrich_literature(
        _study(tmp_path, "ClinVar"), eutils=_eutils(), europepmc=_article(reply), check_doi=False
    )
    assert downloads == 0


def test_an_incomplete_pin_waits_for_rederive(tmp_path: Path) -> None:
    downloads = 0

    def reply() -> httpx.Response:
        nonlocal downloads
        downloads += 1
        return httpx.Response(200, content=_zip({"table.docx": b"x", "t.txt": b"nothing"}))

    spec = _study(tmp_path, "missing phrase")
    for _ in range(3):
        enrich_literature(spec, eutils=_eutils(), europepmc=_article(reply), check_doi=False)
    assert downloads == 1
    enrich_literature(spec, eutils=_eutils(), europepmc=_article(reply), check_doi=False, rederive=True)
    assert downloads == 2


@pytest.mark.parametrize("defect", ["null", "missing", "unnamed"])
def test_bad_supplement_metadata_preserves_the_preprint_body(tmp_path: Path, defect: str) -> None:

    files = [dict(entry) for entry in _REPO_METADATA["files"]]
    entry = next(f for f in files if f["type"] == "supplement")
    if defect == "null":
        entry["mimeType"] = None
    elif defect == "missing":
        entry["filename"] = "table.txt"
        del entry["mimeType"]
    else:
        entry["filename"] = ""

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=_DOI_SEARCH[_PREPRINT])
        if request.url.params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        if request.url.params["fileName"].endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        pytest.fail("unusable listing entry")

    epmc = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )
    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},preprint unique\n")
    result = enrich_literature(spec, europepmc=epmc, check_doi=False)
    [citation] = result.doi_citations
    assert citation.fulltext_status == "retrieved" and citation.quote_source == "fulltext"
    assert citation.quotes_checked() == 0
    assert (entry["filename"] or "unnamed supplement") in result.coverage
    assert ("missing filename" if defect == "unnamed" else "unknown file type") in result.coverage


def _image_page_pdf() -> bytes:

    text_page = pypdf.PdfReader(BytesIO(_pdf("Supplementary Table S1 cover"))).pages[0]
    writer = pypdf.PdfWriter()
    writer.add_page(text_page)
    page = writer.add_blank_page(width=500, height=500)
    image = pdf_objects.DecodedStreamObject()
    image.set_data(b"\x00" * 4)
    image.update(
        {
            pdf_objects.NameObject("/Type"): pdf_objects.NameObject("/XObject"),
            pdf_objects.NameObject("/Subtype"): pdf_objects.NameObject("/Image"),
            pdf_objects.NameObject("/Width"): pdf_objects.NumberObject(2),
            pdf_objects.NameObject("/Height"): pdf_objects.NumberObject(2),
            pdf_objects.NameObject("/ColorSpace"): pdf_objects.NameObject("/DeviceGray"),
            pdf_objects.NameObject("/BitsPerComponent"): pdf_objects.NumberObject(8),
        }
    )
    ref = writer._add_object(image)
    page[pdf_objects.NameObject("/Resources")] = pdf_objects.DictionaryObject(
        {
            pdf_objects.NameObject("/XObject"): pdf_objects.DictionaryObject(
                {pdf_objects.NameObject("/Im1"): ref}
            )
        }
    )
    content = pdf_objects.DecodedStreamObject()
    content.set_data(b"q 400 0 0 400 50 50 cm /Im1 Do Q")
    page.replace_contents(content)
    out = BytesIO()
    writer.write(out)
    data = out.getvalue()
    reread = pypdf.PdfReader(BytesIO(data)).pages[1]
    assert "/Im1" in reread["/Resources"]["/XObject"] and not reread.extract_text().strip()
    return data


@pytest.mark.parametrize("make_pdf", [_two_page_pdf, _image_page_pdf])
def test_mixed_pdf_keeps_hits_and_withholds_misses(tmp_path: Path, make_pdf: Callable[[], bytes]) -> None:
    archive = _zip({"tables.pdf": make_pdf()})
    result = enrich_literature(
        _study(tmp_path, "rs334 OR 1.42", "Table S1 cover"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    [row] = result.rows
    assert row.quote_source == "fulltext" and row.quotes_checked() == row.quotes_found == 1
    assert result.unread_supplements == {_REAL: {"no text layer on 1 of 2 pages": ["tables.pdf"]}}


def test_uncached_formula_withholds_workbook_misses(tmp_path: Path) -> None:
    archive = _zip({"values.xlsx": _xlsx("located here =1+1")})
    result = enrich_literature(
        _study(tmp_path, "located here", "unseen value"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {"formula without a cached value": ["values.xlsx"]}}
    assert result.quotes_checked == result.quotes_found == 1


def test_members_share_the_inflated_cap(tmp_path: Path) -> None:
    content = b"evidence " * 100
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("first.txt", content)
        archive.writestr("second.txt", content)
    result = enrich_literature(
        _study(tmp_path, "evidence", "missing phrase"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=stream.getvalue())),
        check_doi=False,
        supplement_max_bytes=len(content),
    )
    assert result.unread_supplements == {_REAL: {"size cap": ["second.txt"]}}
    assert result.quotes_checked == result.quotes_found == 1


def test_cli_rederive_reopens_settled_search(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _study(tmp_path, "new evidence")
    replies = iter([b"miss", b"new evidence"])
    epmc = _article(lambda: httpx.Response(200, content=_zip({"table.txt": next(replies)})))
    monkeypatch.setattr(
        pass_commands, "enrich_literature", partial(enrich_literature, europepmc=epmc, eutils=_eutils())
    )
    args = ["literature", str(spec), "--no-doi"]
    runner = CliRunner()
    for _ in range(2):
        run = runner.invoke(app, args)
        assert run.exit_code == 0 and "0/1 found" in run.output
    run = runner.invoke(app, [*args, "--rederive"])
    assert run.exit_code == 0 and "1/1 found" in run.output, run.output
