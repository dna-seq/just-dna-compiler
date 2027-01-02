"""RM496. Recorded article responses with in-memory files at Europe PMC's supplement route."""

import base64
import gzip
import logging
import os
import re
import stat
import tarfile
import tracemalloc
from collections.abc import Callable, Iterator
from functools import partial
from io import BytesIO
from itertools import count
from pathlib import Path
from zipfile import ZIP_BZIP2, ZIP_DEFLATED, ZIP_LZMA, ZipFile, ZipInfo

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher import literature
from just_dna_enricher.cli import app, pass_commands
from just_dna_enricher.literature import EuropePmcClient, enrich_literature
from just_dna_enricher.verification import examples
from just_dna_format import verification
from typer.testing import CliRunner

from enricher.tests.test_literature import (
    _BIOC_CLINVAR,
    _FULLTEXT_XML,
    _REAL,
    _bioc,
    _counted_pass,
    _crossref,
    _eutils,
    _pin_digest,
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
pdf_annotations = pytest.importorskip("pypdf.annotations")


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch) -> None:
    # The platform's own start method stays: it is the one production uses.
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
    reply: Callable[[], httpx.Response],
    *,
    access: str = "Y",
    xml: str | None = _FULLTEXT_XML,
    store: Callable[[httpx.Request], httpx.Response] | None = None,
) -> EuropePmcClient:
    search = _supplement_search("Y")
    record = next(r for r in search["resultList"]["result"] if r["pmid"] == _REAL)
    record.update(isOpenAccess=access, license="cc by-nc")

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.host == "pmc-oa-opendata.s3.amazonaws.com":
            return store(request) if store else _listing({})
        if request.url.path.endswith("/search"):
            return httpx.Response(200, json=search)
        if request.url.path.endswith("/fullTextXML"):
            return httpx.Response(404) if xml is None else httpx.Response(200, text=xml)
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


def test_regex_match_in_a_supplement_uses_the_body_matcher(tmp_path: Path) -> None:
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
        "pmid,pmcid,is_open_access,quotes_authored,quotes_found,quote_source,supplementary_files,fulltext_status,quote_digest\n"
        f"{_REAL},PMC5753237,true,2,1,fulltext,true,retrieved,{_pin_digest(_REAL, 'first', 'second')}\n"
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
    [pin] = result.rows
    assert pin.quotes_found == 1 and pin.quote_digest == _pin_digest(_REAL, "first", "second")
    assert not result.quotes_unexamined
    assert result.quotes_found == result.quotes_checked == pin.quotes_found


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
        "pmid,pmcid,is_open_access,quotes_authored,quotes_found,quote_source,fulltext_status,license,quote_digest\n"
        f"{_REAL},PMC5753237,true,1,0,fulltext,retrieved,cc by,{_pin_digest(_REAL, 'table evidence')}\n"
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
def test_a_supplement_regex_timeout_can_only_be_settled_by_a_hit(tmp_path: Path, last_text: bytes) -> None:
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


@pytest.mark.parametrize("dtd", ["<!DOCTYPE worksheet>", '<!DOCTYPE worksheet [<!ENTITY e "expanded">]>'])
@pytest.mark.parametrize(
    "part",
    ["xl/worksheets/sheet2.xml", "xl/_rels/workbook.xml.rels", "xl/drawings/note.vml", "xl/sheet.data"],
)
def test_workbook_rejects_declarations(tmp_path: Path, dtd: str, part: str) -> None:
    with ZipFile(BytesIO(_xlsx("located here"))) as package:
        files = {name: package.read(name) for name in package.namelist()}
    if part == "xl/sheet.data":
        # The relationship selects a worksheet independently of its extension.
        original = "xl/worksheets/sheet2.xml"
        files[part] = files.pop(original)
        for name in ("xl/_rels/workbook.xml.rels", "[Content_Types].xml"):
            files[name] = files[name].replace(original.encode(), part.encode())
    files[part] = (dtd + files.get(part, b"<xml/>").decode()).encode("utf-16")
    archive = _zip({"bad.xlsx": _zip(files), "good.txt": b"other evidence"})
    result = enrich_literature(
        _study(tmp_path, "located here", "other evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {"unreadable file": ["bad.xlsx"]}}
    assert result.quotes_found == result.quotes_checked == 1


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


def _wrong_dimension(phrase: str, ref: str) -> bytes:
    with ZipFile(BytesIO(_xlsx(phrase))) as package:
        parts = {name: package.read(name) for name in package.namelist()}
    sheet = "xl/worksheets/sheet2.xml"
    parts[sheet], changes = re.subn(
        rb'<dimension ref="[^"]*"', f'<dimension ref="{ref}"'.encode(), parts[sheet]
    )
    assert changes == 1
    return _zip(parts)


def test_narrow_dimension_keeps_cells_beyond_a1(tmp_path: Path) -> None:
    quote = "sentence only in the lost part"
    archive = _zip({"table.xlsx": _wrong_dimension(f"gene {quote}", "A1")})
    result = enrich_literature(
        _study(tmp_path, quote),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.quotes_found == result.rows[0].quotes_authored
    assert result.rows[0].quote_source == "supplement" and not result.unread_supplements


def test_wide_dimension_does_not_pad_either_view(monkeypatch: pytest.MonkeyPatch) -> None:
    phrase = "gene lost words"
    data = _wrong_dimension(phrase, "A1:XFD8000")
    # Observe real row widths in both views. A time limit would depend on the host.
    worksheet = openpyxl.worksheet._read_only.ReadOnlyWorksheet
    iter_rows = worksheet.iter_rows
    widths: set[tuple[bool, int]] = set()

    def measured(sheet: object, *, values_only: bool = False) -> Iterator[tuple[object, ...]]:
        for row in iter_rows(sheet, values_only=values_only):
            if row:
                widths.add((values_only, len(row)))
            yield row

    monkeypatch.setattr(worksheet, "iter_rows", measured)
    assert literature._supplement_text("table.xlsx", data) == (phrase, None)
    assert widths == {(values_only, len(phrase.split())) for values_only in (False, True)}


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


_PMC = next(r["pmcid"] for r in _supplement_search("Y")["resultList"]["result"] if r["pmid"] == _REAL)


def _listing(files: dict[str, bytes], token: str = "") -> httpx.Response:
    entries = "".join(
        f"<Contents><Key>{key}</Key><Size>{len(value)}</Size></Contents>" for key, value in files.items()
    )
    continuation = f"<NextContinuationToken>{token}</NextContinuationToken>" if token else ""
    return httpx.Response(
        200,
        headers={"Content-Type": "application/xml"},
        text=f'<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/"><Prefix>{_PMC}.</Prefix>'
        f"<IsTruncated>{str(bool(token)).lower()}</IsTruncated>{entries}{continuation}</ListBucketResult>",
    )


@pytest.mark.parametrize(
    ("field", "locator"), [("provenance_quote", "(1–6)"), ("provenance_regex", r"\(1–6\)")]
)
def test_rm820_preprint_body(tmp_path: Path, field: str, locator: str) -> None:
    # PPR1129025's first paragraph has separate xrefs around the en dash.
    assert 'rid="R1">1</xref>–<xref ref-type="bibr" rid="R6">6</xref>)' in _PREPRINT_NXML
    spec = _spec(tmp_path, f"rsid,pmid,doi,{field}\nrs334,NONE,{_PREPRINT},{locator}\n")
    downloads: list[str] = []
    client = _preprint_listing(_REPO_METADATA["files"], downloads)
    [citation] = enrich_literature(spec, europepmc=client, check_doi=False).doi_citations
    assert (citation.quote_source, citation.quotes_found) == ("fulltext", 1)
    assert not downloads


def test_rm820_supplement_keeps_word_boundaries(tmp_path: Path) -> None:
    spec = _study(tmp_path, "Ncases")
    archive = _zip({"table.txt": b"N cases"})
    [row] = enrich_literature(
        spec,
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
    ).rows
    assert (row.quote_source, row.quotes_found, row.quotes_checked()) == ("supplement", 0, 1)


@pytest.mark.parametrize(
    "metadata",
    [
        '<permissions><license xlink:href="http://creativecommons.org/publicdomain/zero/1.0/"/></permissions>',
        '<license xlink:href="http://creativecommons.org/publicdomain/zero/1.0/"/>',
        '<license xlink:href="${data-license-link}"/>',
        '<permissions><license-p><ext-link xlink:href="terms"/></license-p></permissions>',
    ],
)
def test_rm821_supplement_links(metadata: str) -> None:
    # PMC6489523's media and licence, and the data DOI from PMC6852292.
    media = "f1000research-8-18368-s0000.tgz"
    doi = "https://dx.doi.org/10.5256/f1000research.15755.d228026"
    xml = (
        '<article xmlns="urn:jats" xmlns:xlink="http://www.w3.org/1999/xlink"><supplementary-material>'
        f'<media xlink:href="{media}"/>{metadata}<ext-link xlink:href="{doi}"/>'
        "</supplementary-material></article>"
    )
    article = literature._jats_article(xml)
    assert article is not None and article.supplementary_files is True
    assert article._supplement_links == ((media, ""), (Path(doi).name, ""))


def test_rm821_licence_alone_keeps_supplement_evidence() -> None:
    xml = (
        '<article xmlns:xlink="http://www.w3.org/1999/xlink"><inline-supplementary-material>'
        '<permissions><license xlink:href="http://creativecommons.org/publicdomain/zero/1.0/"/></permissions>'
        "</inline-supplementary-material></article>"
    )
    article = literature._jats_article(xml)
    assert article is not None and article.supplementary_files is True
    assert article._supplement_links == ()


def test_inline_supplement_is_positive_evidence() -> None:
    xml = _FULLTEXT_XML.replace(
        "</body>",
        '<inline-supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink" '
        'xlink:href="tables/Table_S1.txt"/></body>',
    )
    article = literature._jats_article(xml)
    assert article is not None and article.supplementary_files is True
    assert article._supplement_links == (("Table_S1.txt", ""),)


@pytest.mark.parametrize(
    "material",
    [
        '<inline-supplementary-material xlink:href="Supplementary_Figure_S2.tif"/>',
        "<supplementary-material><label>Figure S2</label></supplementary-material>",
        '<supplementary-material><graphic xlink:href="Supplementary_Figure_S2.tif"/></supplementary-material>',
        '<inline-supplementary-material><inline-graphic xlink:href="Supplementary_Figure_S2.tif"/>'
        "</inline-supplementary-material>",
        None,  # BioC has no JATS figure links.
    ],
)
def test_store_accounts_for_every_key(tmp_path: Path, material: str | None) -> None:
    version = f"{_PMC}.1"
    xml = None
    if material is not None:
        xml = _FULLTEXT_XML.replace(
            "</body>",
            '<p xmlns:xlink="http://www.w3.org/1999/xlink">'
            f'<inline-graphic xlink:href="figures/diagram"/>{material}</p></body>',
        )
    own = {f"{version}/{version}.pdf"}
    images = {f"{version}/gkx1153fig1.jpg", f"{version}/diagram.png"}
    figures = images if xml else set()
    table = f"{version}/Table_S1.txt"
    files = dict.fromkeys(own | images | {f"{version}/Supplementary_Figure_S2.tif"}, b"image")
    files[table] = b"readable table"
    searched: set[str] = set()

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return _listing(files)
        key = request.url.path[1:]
        searched.add(key)
        return httpx.Response(200, content=files[key])

    result = enrich_literature(
        _study(tmp_path, files[table].decode(), "sentence only in the lost part"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(404), xml=xml, store=store),
        bioc=_bioc(_BIOC_CLINVAR),
        check_doi=False,
    )
    unread = set(result.unread_supplements.get(_REAL, {}).get("unsupported type", []))
    assert set(files) == searched | unread | own | figures
    assert searched == {table} and unread == set(files) - searched - own - figures
    assert result.rows[0].quote_source == "fulltext"
    assert result.quotes_checked == result.quotes_found == 1


def test_store_reads_every_version_before_archive(tmp_path: Path) -> None:
    versions = [f"{_PMC}.{i}" for i in (1, 2)]
    files = {f"{v}/Table #1.txt": f"only in {v}".encode() for v in versions}
    asked: list[str] = []
    token = "page+2/="

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path != "/":
            key = request.url.path[1:]
            asked.append(key)
            return httpx.Response(200, content=files[key])
        assert request.url.params["list-type"] == "2" and request.url.params["prefix"] == _PMC + "."
        page = request.url.params.get("continuation-token")
        assert page in (None, token)
        version = versions[0 if page else 1]
        own = {f"{version}/{version}.{ext}": b"article-file-marker" for ext in ("pdf", "xml", "txt", "json")}
        figures = {
            f"{version}/fig1.{ext}": b"figure-file-marker" for ext in ("jpg", "gif", "jpeg", "png", "tif")
        }
        key = f"{version}/Table #1.txt"
        return _listing({**own, **figures, key: files[key]}, "" if page else token)

    result = enrich_literature(
        _study(tmp_path, *(v.decode() for v in files.values()), "article-file-marker", "figure-file-marker"),
        eutils=_eutils(),
        europepmc=_article(
            lambda: httpx.Response(503),
            xml=_FULLTEXT_XML.replace(
                "</body>", '<graphic xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="fig1"/></body>'
            ),
            store=store,
        ),
        check_doi=False,
    )
    assert asked == sorted(files)
    assert result.quotes_found == len(files) and result.rows[0].quote_source == "supplement"
    assert "PMC store search on" in result.coverage and "listed" in result.coverage
    assert all(v in result.coverage for v in versions)
    assert not result.unread_supplements and result.rows[0].license == "cc by-nc"


@pytest.mark.parametrize("archive_ok", [False, True])
@pytest.mark.parametrize("status,reason", [(200, "absent"), (503, "unreachable"), (410, "retired")])
def test_store_fallback(tmp_path: Path, status: int, reason: str, archive_ok: bool) -> None:
    asked: list[str] = []

    def store(request: httpx.Request) -> httpx.Response:
        asked.append("store")
        return _listing({}) if status == 200 else httpx.Response(status)

    def archive() -> httpx.Response:
        asked.append("archive")
        return httpx.Response(200, content=_zip({"a.txt": b"answer"})) if archive_ok else httpx.Response(404)

    result = enrich_literature(
        _study(tmp_path, "answer", "missing"),
        eutils=_eutils(),
        europepmc=_article(archive, store=store),
        check_doi=False,
    )
    assert asked == ["store"] * (3 if status == 503 else 1) + ["archive"]
    assert f"PMC store {reason}" in result.coverage
    assert result.quotes_found == int(archive_ok)
    # A listing outage leaves the other quote open even if the ZIP yielded a hit.
    complete = archive_ok and status != 503
    assert result.quotes_checked == (result.quotes_authored if complete else result.quotes_found)


@pytest.mark.parametrize("failure", ["empty", "missing", "oversize", "retired"])
def test_store_gap_keeps_other_hits(tmp_path: Path, failure: str) -> None:
    key = f"{_PMC}.1/data.txt"
    other = f"{_PMC}.2/data.txt"
    files = {key: b"found", other: b"" if failure == "empty" else b"second answer"}
    asked: list[str] = []

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return _listing(files)
        name = request.url.path[1:]
        asked.append(name)
        return (
            httpx.Response(200, content=files[name])
            if name == key
            else httpx.Response(410 if failure == "retired" else 404)
        )

    result = enrich_literature(
        _study(tmp_path, "found", "missing"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(404), store=store),
        check_doi=False,
        supplement_max_bytes=len(files[key]) if failure == "oversize" else 1000,
    )
    [pin] = result.rows
    assert pin.quotes_found == 1
    assert pin.quote_digest == _pin_digest(_REAL, "found", "missing")
    assert result.quotes_found == result.quotes_checked == pin.quotes_found
    reason = {
        "empty": "empty at the source",
        "missing": "could not fetch",
        "oversize": "size cap",
        "retired": "could not fetch (route retired)",
    }[failure]
    assert other in result.unread_supplements[_REAL][reason]
    assert asked == ([key] if failure in ("empty", "oversize") else [key, other])


def test_empty_archive_member_has_own_reason(tmp_path: Path) -> None:
    archive = _zip({"a.pdf": b""})
    result = enrich_literature(
        _study(tmp_path, "missing"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {"empty at the source": ["a.pdf"]}}


def test_pdf_read_deadline_withholds_neighbours(tmp_path: Path) -> None:
    archive = _zip({"a.pdf": _pdf("inside"), "b.txt": b"outside"})
    result = enrich_literature(
        _study(tmp_path, "inside", "outside"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_read_seconds=1e-9,
    )
    assert result.unread_supplements == {_REAL: {"article reading time limit": ["a.pdf", "b.txt"]}}
    assert result.quotes_checked == 0 and result.quotes_unchecked == result.quotes_authored


@pytest.mark.parametrize(
    "shape", ["html", "dtd", "prefix", "repeated", "truncated", "bad_size", "wrong_count"]
)
def test_store_bad_listing_withholds(tmp_path: Path, shape: str) -> None:
    attempts = 0

    def store(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        if request.url.path != "/":
            assert shape == "repeated" and request.url.path == f"/{_PMC}.1/table.txt"
            return httpx.Response(200, content=b"data")
        attempts += 1
        assert attempts <= 2
        body = _listing({f"{_PMC}.1/table.txt": b"data"}, "again" if shape == "repeated" else "").text
        body = {
            "html": "<html/>",
            "dtd": "<!DOCTYPE ListBucketResult>" + body,
            "prefix": body.replace(_PMC, _PMC + "1"),
            "repeated": body,
            "truncated": body.replace("false", "true"),
            "bad_size": body.replace(">4<", ">-4<"),
            "wrong_count": body.replace("<Contents>", "<KeyCount>2</KeyCount><Contents>"),
        }[shape]
        return httpx.Response(200, text=body)

    result = enrich_literature(
        _study(tmp_path, "missing"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(404), store=store),
        check_doi=False,
    )
    assert attempts == (2 if shape == "repeated" else 1)
    assert "PMC store unreachable" in result.coverage and result.quotes_checked == 0


_WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _word_part(root: str, content: str) -> bytes:
    return f'<w:{root} xmlns:w="{_WORD_NS}">{content}</w:{root}>'.encode()


def _paragraph(phrase: str) -> str:
    return f"<w:p><w:r><w:t>{phrase}</w:t></w:r></w:p>"


def _word_files() -> dict[str, bytes]:
    return {
        "word/document.xml": _word_part(
            "document",
            "<w:body><w:p><w:r><w:t>evid</w:t></w:r><w:del><w:r><w:delText>removed phrase</w:delText>"
            '</w:r></w:del><w:ins><w:r><w:t xml:space="preserve">ence across </w:t></w:r></w:ins>'
            "<w:r><w:t>runs</w:t></w:r></w:p>"
            f"<w:tbl><w:tr><w:tc>{_paragraph('tabular phrase')}</w:tc></w:tr></w:tbl>"
            f"<w:p><w:r><w:pict><w:txbxContent>{_paragraph('boxed phrase')}</w:txbxContent>"
            "</w:pict></w:r></w:p></w:body>",
        ),
        "word/footnotes.xml": _word_part(
            "footnotes", f"<w:footnote>{_paragraph('footnote phrase')}</w:footnote>"
        ),
        "word/endnotes.xml": _word_part("endnotes", f"<w:endnote>{_paragraph('endnote phrase')}</w:endnote>"),
        "word/header1.xml": _word_part("hdr", _paragraph("heading phrase")),
        "word/footer2.xml": _word_part("ftr", _paragraph("footer phrase")),
    }


def test_docx_final_text_and_parts_round_trip(tmp_path: Path) -> None:
    quotes = [
        "evidence across runs",
        "tabular phrase",
        "boxed phrase",
        "footnote phrase",
        "endnote phrase",
        "heading phrase",
        "footer phrase",
    ]
    spec = _study(tmp_path / "spec", *quotes, "removed phrase")
    archive = _zip({"table.DOCX": _zip(_word_files())})
    result = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.quotes_found == len(quotes) and result.quotes_checked == len(quotes) + 1
    assert result.rows[0].quote_source == "supplement" and not result.unread_supplements
    first = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert first.success, first.errors
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = compile_module(tmp_path / "rev", tmp_path / "again", resolve_with_ensembl=False)
    assert second.success, second.errors
    assert first.manifest.literature == second.manifest.literature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest


@pytest.mark.parametrize("dtd", ["<!DOCTYPE w:hdr>", '<!DOCTYPE w:hdr [<!ENTITY e "expanded">]>'])
@pytest.mark.parametrize("part", ["word/header1.xml", "word/_rels/document.xml.rels"])
def test_docx_rejects_declarations_even_in_an_unused_part(tmp_path: Path, dtd: str, part: str) -> None:
    files = _word_files()
    files[part] = (dtd + _word_part("hdr", _paragraph("heading phrase")).decode()).encode("utf-16")
    archive = _zip({"bad.docx": _zip(files), "good.txt": b"other evidence"})
    result = enrich_literature(
        _study(tmp_path, "boxed phrase", "other evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {"unreadable file": ["bad.docx"]}}
    assert result.quotes_found == result.quotes_checked == 1


@pytest.mark.parametrize("short", [True, False])
def test_docx_charges_all_parts(tmp_path: Path, short: bool) -> None:
    files = _word_files()
    word = _zip(files)
    cap = len(word) + sum(map(len, files.values())) - int(short)
    archive = _zip({"notes.docx": word, "later.txt": b"later evidence"})
    result = enrich_literature(
        _study(tmp_path, "evidence across runs", "later evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
        supplement_max_bytes=cap,
    )
    assert result.unread_supplements == {_REAL: {"size cap": ["notes.docx" if short else "later.txt"]}}
    assert result.quotes_found == result.quotes_checked == 1


def test_docx_reports_excluded_content_and_preserves_hits(tmp_path: Path) -> None:
    parts = _word_files()
    parts["word/media/image1.png"] = b"pixels"
    parts["word/embeddings/book.xlsx"] = _xlsx("embedded phrase")
    parts["word/comments.xml"] = _word_part("comments", _paragraph("comment phrase"))
    archive = _zip({"notes.docx": _zip(parts)})
    result = enrich_literature(
        _study(tmp_path, "boxed phrase", "embedded phrase", "comment phrase"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        check_doi=False,
    )
    assert result.quotes_found == result.quotes_checked == 1
    assert "DOCX content left unread" in result.coverage
    assert all(name in result.coverage for name in ("image1.png", "book.xlsx", "comments.xml"))


def test_pdf_startup_has_its_own_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(literature, "_REGEX_STARTUP_ALLOWANCE", 0.0)
    files = {"a.pdf": _pdf("inside"), "later.txt": b"outside"}
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    assert not list(report._read("files.zip", lambda: _zip(files)))
    assert report.unread == {
        "PDF reader did not start": ["files.zip/a.pdf"],
        "supplement reader did not start": ["files.zip/later.txt"],
    }


def test_store_named_image_and_unread_formats(tmp_path: Path) -> None:
    version = _PMC + ".1"
    names = {"chart.png", "data.xls", "old.doc", "page.html", "more.rar", "extra.xlsm", "extra.docm"}
    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink">'
        '<media xlink:href="chart.png"/></supplementary-material></article>',
    )
    files = {f"{version}/{name}": b"unknown" for name in names}
    result = enrich_literature(
        _study(tmp_path, "unseen format evidence"),
        eutils=_eutils(),
        europepmc=_article(
            lambda: pytest.fail("store answered"), xml=xml, store=lambda request: _listing(files)
        ),
        check_doi=False,
    )
    assert set(result.unread_supplements[_REAL]["unsupported type"]) == set(files)
    assert result.quotes_checked == 0


def test_store_object_retry_and_missing_jats_link(tmp_path: Path) -> None:
    key = f"{_PMC}.1/table.txt"
    files = {key: b"table answer"}
    statuses = iter((429, 200))
    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink">'
        '<media xlink:href="other.txt"/></supplementary-material></article>',
    )

    def store(request: httpx.Request) -> httpx.Response:
        return (
            _listing(files) if request.url.path == "/" else httpx.Response(next(statuses), content=files[key])
        )

    result = enrich_literature(
        _study(tmp_path, "table answer", "archive answer", "missing"),
        eutils=_eutils(),
        europepmc=_article(
            lambda: httpx.Response(200, content=_zip({"other.txt": b"archive answer"})), xml=xml, store=store
        ),
        check_doi=False,
    )
    assert result.quotes_found == 2 and result.quotes_checked == 3
    assert "incomplete" in result.coverage


def test_archive_only_subclass_does_not_start_a_real_store_request() -> None:
    class ArchiveOnly(EuropePmcClient):
        def download_supplement(
            self,
            identifier: str,
            *,
            max_bytes: int,
            filename: str | None = None,
            mime_type: str = "",
            url: str | None = None,
        ) -> bytes:
            return _zip({"table.txt": b"offline answer"})

        def _http(self) -> httpx.Client:
            pytest.fail("the override owns the download")

    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    assert list(report.texts(ArchiveOnly(), pmcid=_PMC, preprint_id=None, is_open=True, article=None)) == [
        "offline answer"
    ]


def test_store_object_time_limit_stops_before_archive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {f"{_PMC}.1/slow{i}.txt": b"answer" for i in range(6)}
    now = 0.0
    monkeypatch.setattr(literature, "monotonic", lambda: now)
    requests: list[str] = []

    def store(request: httpx.Request) -> httpx.Response:
        nonlocal now
        requests.append(request.url.path)
        if request.url.path == "/":
            now += 0.1
            return _listing(files)
        now += 0.21
        return httpx.Response(200, content=files[request.url.path[1:]])

    client = _article(lambda: pytest.fail("expired before fallback"), store=store)
    client.supplement_seconds = 0.3
    result = enrich_literature(
        _study(tmp_path, "answer", "missing"), eutils=_eutils(), europepmc=client, check_doi=False
    )
    assert requests == ["/", "/" + min(files)]
    assert now == pytest.approx(0.31)
    assert result.unread_supplements == {_REAL: {"time limit": sorted(files)}}
    assert result.quotes_checked == 0 and result.quotes_unchecked == result.quotes_authored


def test_store_only_article_files_still_asks_archive(tmp_path: Path) -> None:
    v = _PMC + ".1"
    result = enrich_literature(
        _study(tmp_path, "archive answer"),
        eutils=_eutils(),
        europepmc=_article(
            lambda: httpx.Response(200, content=_zip({"a.txt": b"archive answer"})),
            store=lambda request: _listing({f"{v}/{v}.pdf": b"body"}),
        ),
        check_doi=False,
    )
    assert result.quotes_found == 1 and "no supplement files" in result.coverage


def test_store_interrupted_listing_preserves_known_versions(tmp_path: Path) -> None:
    key = f"{_PMC}.1/table.txt"

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path != "/":
            assert request.url.path == "/" + key
            return httpx.Response(200, content=b"version one")
        if "continuation-token" in request.url.params:
            return httpx.Response(503)
        return _listing({key: b"version one"}, "next")

    archive = _zip({"table.txt": b"other version"})
    result = enrich_literature(
        _study(tmp_path, "version one", "other version", "missing"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive), store=store),
        check_doi=False,
    )
    assert result.quotes_found == result.quotes_checked == 2
    assert "incomplete PMC store listing" in result.unread_supplements[_REAL]
    assert "PMC store unreachable" in result.coverage and key.split("/")[0] in result.coverage


# RM774. Publisher archives can be store objects or files in the delivery ZIP.
def _pack(name: str, files: dict[str, bytes]) -> bytes:
    if name.lower().endswith(".zip"):
        return _zip(files)
    out = BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for label, content in files.items():
            entry = tarfile.TarInfo(label)
            entry.size = len(content)
            tar.addfile(entry, BytesIO(content))
    return out.getvalue()


@pytest.mark.parametrize("name", ["tables.TGZ", "tables.tar.gz", "tables.zip"])
@pytest.mark.parametrize("many", [False, True])
def test_packed_documents(name: str, many: bool) -> None:
    files = {"../table.csv": b"packed,evidence"}
    if many:
        files.update({"/notes.txt": b"other proof", "folder/a.tsv": b"last\tline"})
    data = _pack(name, files)
    unpacked = sum(map(len, files.values())) if name.endswith(".zip") else len(gzip.decompress(data))
    report = literature._SupplementReport(remaining=len(data) + unpacked)
    assert list(report._read(name, lambda: data)) == [
        value.decode().replace(",", " ").replace("\t", " ") for value in files.values()
    ]
    assert not report.unread and report.remaining == 0


@pytest.mark.parametrize("store_first", [False, True])
def test_packed_route_and_pins(tmp_path: Path, store_first: bool) -> None:
    name = "proof.zip"
    key = f"{_PMC}.1/{name}"
    prefix = key if store_first else name
    contents = {"book.xlsx": _xlsx("only inside"), "deeper.tgz": _pack("x.tgz", {"q.txt": b"too deep"})}
    requests: list[str] = []

    def store(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        if request.url.path == "/":
            return _listing({key: _zip(contents)} if store_first else {})
        return httpx.Response(200, content=_zip(contents))

    def delivery() -> httpx.Response:
        assert not store_first
        return httpx.Response(200, content=_zip({name: _zip(contents)}))

    client = _article(delivery, store=store)
    spec = _study(tmp_path / "spec", "only inside", "too deep")
    result = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False)
    assert result.unread_supplements == {_REAL: {"nested archive": [f"{prefix}/deeper.tgz"]}}
    assert result.quotes_found == result.quotes_checked == 1
    assert result.rows[0].quote_source == "fulltext"
    requests.clear()
    contents.pop("deeper.tgz")
    stamps = {p: p.stat().st_mtime_ns for p in spec.rglob("*") if p.is_file()}
    pinned = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False)
    assert not requests and pinned.rows == result.rows
    assert {p: p.stat().st_mtime_ns for p in stamps} == stamps
    healed = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False, rederive=True)
    assert requests and healed.rows[0].quote_source == "supplement"
    assert healed.quotes_found == 1 and healed.quotes_checked == 2
    first = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert first.success, first.errors
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = compile_module(tmp_path / "rev", tmp_path / "again", resolve_with_ensembl=False)
    assert second.success and second.manifest.artifact.digest == first.manifest.artifact.digest


def test_packed_names_and_special_files() -> None:
    stream = BytesIO()
    with ZipFile(stream, "w") as package:
        package.writestr("same.txt", b"one")
        with pytest.warns(UserWarning, match="Duplicate name"):
            package.writestr("same.txt", b"two")
        for kind in (stat.S_IFLNK, stat.S_IFCHR, stat.S_IFDIR):
            member = ZipInfo(f"{kind}.txt")
            member.external_attr = kind << 16
            package.writestr(member, b"never read")
        package.writestr("../bad\n\x1b[31m.doc", b"no")
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    assert list(report._read("proof.zip", stream.getvalue)) == ["one", "two"]
    assert set(report.unread["not a regular file"]) == {
        f"proof.zip/{kind}.txt" for kind in (stat.S_IFLNK, stat.S_IFCHR, stat.S_IFDIR)
    }
    assert report.unread["unsupported type"] == [r"proof.zip/../bad\n\x1b[31m.doc"]


@pytest.mark.parametrize("name", ["s.tgz", "s.zip"])
def test_packed_folder_completes_search(tmp_path: Path, name: str) -> None:
    folder = tmp_path / "x"
    folder.mkdir()
    table = folder / "a.txt"
    table.write_text("alpha words")
    stream = BytesIO()
    if name.endswith(".tgz"):
        with tarfile.open(fileobj=stream, mode="w:gz") as tar:
            tar.add(folder, arcname=folder.name)
    else:
        with ZipFile(stream, "w") as archive:
            for path in (folder, table):
                archive.write(path, path.relative_to(tmp_path))
    result = enrich_literature(
        _study(tmp_path / "spec", table.read_text(), "missing passage"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip({name: stream.getvalue()}))),
        check_doi=False,
    )
    assert not result.unread_supplements
    assert result.rows[0].quote_source == "supplement"
    assert result.quotes_found == 1 and result.quotes_checked == result.rows[0].quotes_authored


def test_packed_tar_special_files() -> None:
    stream = BytesIO()
    kinds = (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.CHRTYPE, tarfile.GNUTYPE_SPARSE)
    with tarfile.open(fileobj=stream, mode="w:gz", format=tarfile.GNU_FORMAT) as tar:
        for kind in kinds:
            info = tarfile.TarInfo(kind.decode() + ".txt")
            info.type = kind
            info.linkname = "target.txt"
            tar.addfile(info)
        info = tarfile.TarInfo("target.txt")
        info.size = len(b"proof")
        tar.addfile(info, BytesIO(b"proof"))
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    assert list(report._read("files.tgz", stream.getvalue)) == ["proof"]
    assert set(report.unread["not a regular file"]) == {f"files.tgz/{k.decode()}.txt" for k in kinds}


@pytest.mark.parametrize("damage", ["encrypted", "method", "crc", "truncated", "gzip", "header"])
def test_packed_damage(damage: str) -> None:
    name = "files.tgz" if damage in {"gzip", "header"} else "files.zip"
    data = _pack(name, {"first.txt": b"before", "second.txt": b"after"})
    if damage == "truncated":
        data = data[:-22]
    elif damage == "gzip":
        data = data[:-6]
    elif damage == "header":
        raw = gzip.decompress(data)
        data = gzip.compress(raw[:1024] + b"!" + raw[1025:])
    elif damage == "crc":
        data = data.replace(b"after", b"error")
    else:
        raw_zip = bytearray(data)
        for marker, offset in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
            raw_zip[data.rindex(marker) + offset + (2 if damage == "method" else 0)] = (
                99 if damage == "method" else 1
            )
        data = bytes(raw_zip)
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    expected = {"truncated": [], "gzip": ["before", "after"]}.get(damage, ["before"])
    assert list(report._read(name, lambda: data)) == expected
    assert name in report.unread["unreadable archive"]


@pytest.mark.parametrize("name", ["proof.zip", "proof.tgz"])
def test_packed_oversize(name: str) -> None:
    content = b"x" * 500_000
    if name.endswith(".zip"):
        out = BytesIO()
        with ZipFile(out, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr("big.txt", content)
        data = out.getvalue()
    else:
        data = _pack(name, {"big.txt": content})
    report = literature._SupplementReport(remaining=len(data) + 4096)
    assert not list(report._read(name, lambda: data))
    assert f"{name}/big.txt" in report.unread["size cap"]
    assert report.remaining >= 0


def test_packed_file_cap_is_per_article(tmp_path: Path) -> None:
    files = {f"{i:03}.txt": b"proof" for i in range(200)}
    extra = {f"{i}.txt": b"unseen proof" for i in range(12)}
    data = _zip({"a.zip": _zip(files), "b.tgz": _pack("b.tgz", extra)})
    result = enrich_literature(
        _study(tmp_path, "proof", "unseen proof"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=data)),
        check_doi=False,
    )
    names = sorted(f"b.tgz/{key}" for key in extra)
    assert sorted(result.unread_supplements[_REAL]["file count cap"]) == names
    assert f"file count cap ({len(names)}): {examples(names)}" in result.coverage
    assert result.quotes_found == result.quotes_checked == 1


def test_packed_pdf_limit() -> None:
    data = _zip({"first.pdf": _pdf(), "next.pdf": _pdf(), "last.txt": b"proof"})
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    report.budget.reading = 1e-9
    assert not list(report._read("files.zip", lambda: data))
    assert report.unread == {
        "article reading time limit": ["files.zip/first.pdf", "files.zip/next.pdf", "files.zip/last.txt"]
    }


def test_packed_crc_failure_spends_allowance() -> None:
    data = _zip({"first.txt": b"before", "bad.txt": b"after"}).replace(b"after", b"error")
    report = literature._SupplementReport(remaining=len(data) + len(b"beforeafter"))
    assert list(report._read("proof.zip", lambda: data)) == ["before"]
    assert report.remaining == 0


def test_packed_pdf_clocks_span_archives(monkeypatch: pytest.MonkeyPatch) -> None:
    data = _zip({"first.pdf": _pdf("found")})
    report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
    # Only the time between readiness and the answer spends the extraction allowance.
    times = iter([0.0, 1.0, 2.0, 2.0 + report.budget.reading])
    monkeypatch.setattr(literature, "monotonic", lambda: next(times))
    assert list(report._read("a.zip", lambda: data)) == ["found"]
    assert list(report._read("b.zip", lambda: data)) == []
    assert report.unread == {"article reading time limit": ["b.zip/first.pdf"]}


def test_packed_preprint_hit_does_not_claim_unread_tail(tmp_path: Path) -> None:
    files = [f for f in _REPO_METADATA["files"] if f["type"] == "xml"]
    files.append({"type": "supplement", "filename": "proof.zip", "mimeType": "application/zip"})
    client = _preprint_listing(files, [])
    data = _zip({"first.txt": b"packed proof", "last.doc": b"unknown"})

    def download(self: EuropePmcClient, identifier: str, **kwargs: object) -> bytes:
        return data

    class Preprint(EuropePmcClient):
        download_supplement = download

    spec = _spec(tmp_path, f"rsid,pmid,doi,provenance_quote\nrs334,NONE,{_PREPRINT},packed proof\n")
    result = enrich_literature(
        spec, europepmc=Preprint(_client=client._client, min_request_interval=0), check_doi=False
    )
    [citation] = result.doi_citations
    assert citation.quotes_found == 1
    assert citation.quote_source == "fulltext"
    assert "proof.zip/last.doc" in result.coverage


def test_delivery_zip_files_and_publisher_files_share_cap(tmp_path: Path) -> None:
    files = {f"{i}.txt": b"present proof" for i in range(199)}
    files["packed.zip"] = _zip({"final.txt": b"final proof", "over.txt": b"over proof"})
    files["later.txt"] = b"later proof"
    result = enrich_literature(
        _study(tmp_path, "present proof", "final proof", "over proof", "later proof"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {"file count cap": ["packed.zip/over.txt", "later.txt"]}}
    assert result.quotes_found == result.quotes_checked == 2


def test_packed_office_and_skipped_tar_bytes_share_cap() -> None:
    parts = _word_files()
    doc = _zip(parts)
    data = _pack("notes.tgz", {"figure.png": b"image", "proof.docx": doc})
    expanded = len(gzip.decompress(data)) + sum(len(part) for part in parts.values())
    report = literature._SupplementReport(remaining=len(data) + expanded)
    [text] = report._read("notes.tgz", lambda: data)
    assert "evidence across runs" in text
    assert report.remaining == 0
    assert report.unread == {"unsupported type": ["notes.tgz/figure.png"]}


def test_packed_zip_budget_names_every_known_file() -> None:
    files = {f"data{i}.txt": b"oversize" for i in range(12)}
    data = _zip(files)
    report = literature._SupplementReport(remaining=len(data))
    assert not list(report._read("proof.zip", lambda: data))
    assert report.unread == {"size cap": [f"proof.zip/{key}" for key in files]}


class _Pixel(openpyxl.drawing.image.Image):
    """Supply a 1x1 PNG directly to the workbook writer without requiring Pillow."""

    def __init__(self) -> None:
        self.width = self.height = 1
        self.format = "png"

    def _data(self) -> bytes:
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        )


def _illustrated_book(kind: str) -> bytes:
    stream = BytesIO()
    book = openpyxl.Workbook()
    sheet = book.active
    sheet["A1"] = "visible evidence"
    if kind == "comment":
        sheet["A1"].comment = openpyxl.comments.Comment("hidden evidence", "author")
    elif kind == "chart":
        chart = openpyxl.chart.BarChart()
        chart.title = "hidden evidence"
        sheet.add_chart(chart, "C2")
    elif kind == "image":
        sheet.add_image(_Pixel(), "C2")
    book.save(stream)
    return stream.getvalue()


def _attached_pdf() -> bytes:
    writer = pypdf.PdfWriter()
    writer.add_page(pypdf.PdfReader(BytesIO(_pdf("visible evidence"))).pages[0])
    writer.add_attachment("notes.txt", b"hidden evidence")
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


@pytest.mark.parametrize("suffix", sorted(literature._READABLE_FILES))
def test_reader_gaps_by_file_type(tmp_path: Path, suffix: str) -> None:
    name = "table" + suffix
    if suffix == ".xlsx":
        data = _illustrated_book("comment")
        reason = "XLSX content left unread (1): xl/comments/comment1.xml"
    elif suffix == ".pdf":
        data = _attached_pdf()
        reason = "PDF attachments left unread"
    elif suffix == ".docx":
        parts = _word_files()
        parts["word/comments.xml"] = _word_part("comments", _paragraph("hidden evidence"))
        data = _zip(parts)
        reason = "DOCX content left unread (1): word/comments.xml"
    else:
        # Plain text and delimited files have no separate parts. A bad encoding
        # withholds the whole file, while its readable neighbour still counts.
        data = b"\xffhidden evidence"
        reason = "unreadable file"
    files = {name: data, "other.txt": b"other evidence"}
    hit = {".xlsx": "visible evidence", ".pdf": "visible evidence", ".docx": "boxed phrase"}.get(
        suffix, "other evidence"
    )
    result = enrich_literature(
        _study(tmp_path, hit, "hidden evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
        check_doi=False,
    )
    assert result.unread_supplements == {_REAL: {reason: [name]}}
    assert reason in result.coverage and result.rows[0].quote_source == "fulltext"
    assert result.quotes_found == result.quotes_checked == result.quotes_unchecked == 1


@pytest.mark.parametrize("kind,part", [("image", "xl/media/image1.png"), ("chart", "xl/charts/chart1.xml")])
def test_reader_illustrations(kind: str, part: str) -> None:
    text, gap = literature._supplement_text("book.xlsx", _illustrated_book(kind))
    assert text == "visible evidence"
    assert gap == f"XLSX content left unread (1): {part}"


@pytest.mark.parametrize(
    "part,content",
    [
        ("xl/comments1.xml", b"<comments>hidden evidence</comments>"),
        ("xl/threadedComments/threadedComment1.xml", b"<ThreadedComments>hidden evidence</ThreadedComments>"),
        ("xl/embeddings/notes.bin", b"hidden evidence"),
        (
            "xl/drawings/drawing1.xml",
            b'<a:txBody xmlns:a="urn:drawing"><a:t>hidden evidence</a:t></a:txBody>',
        ),
        ("xl/drawings/text.vml", b"<xml><textbox><div>hidden evidence</div></textbox></xml>"),
    ],
)
def test_reader_workbook_parts_with_formula(part: str, content: bytes) -> None:
    with ZipFile(BytesIO(_xlsx("=1+2"))) as book:
        files = {name: book.read(name) for name in book.namelist()}
    files[part] = content
    text, gap = literature._supplement_text("book.xlsx", _zip(files))
    assert not text
    assert gap == f"formula without a cached value; XLSX content left unread (1): {part}"


@pytest.mark.parametrize("suffix", [".xlsx", ".docx"])
def test_reader_xml_peak(suffix: str) -> None:
    # Many tiny empty elements cost much more as a tree than as bytes.
    if suffix == ".xlsx":
        with ZipFile(BytesIO(_xlsx("visible evidence"))) as book:
            files = {name: book.read(name) for name in book.namelist()}
        files["xl/unused.xml"] = b"<root>" + b"<p/>" * 100_000 + b"</root>"
    else:
        files = {
            "word/document.xml": _word_part(
                "document", "<w:body>" + "<w:p/>" * 100_000 + _paragraph("visible evidence") + "</w:body>"
            )
        }
    data = _zip(files)
    tracemalloc.start()
    try:
        text, gap = literature._supplement_text("proof" + suffix, data)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert text.strip() == "visible evidence"
    # An unknown workbook part now counts as unread even when its XML passes the streaming check.
    assert gap == ("XLSX content left unread (1): xl/unused.xml" if suffix == ".xlsx" else None)
    expanded = sum(map(len, files.values()))
    assert peak < 8 * expanded


@pytest.mark.parametrize("method", [ZIP_BZIP2, ZIP_LZMA])
@pytest.mark.parametrize("route", ["delivery", "publisher", "xlsx", "docx"])
def test_reader_zip_methods(tmp_path: Path, method: int, route: str) -> None:
    files = {"notes.txt": b"hidden evidence"}
    if route == "xlsx":
        with ZipFile(BytesIO(_xlsx("hidden evidence"))) as book:
            files = {name: book.read(name) for name in book.namelist()}
    elif route == "docx":
        files = {
            "word/document.xml": _word_part("document", f"<w:body>{_paragraph('hidden evidence')}</w:body>")
        }
    stream = BytesIO()
    with ZipFile(stream, "w", compression=method) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    data = stream.getvalue()
    if route != "delivery":
        data = _zip({"proof." + ("zip" if route == "publisher" else route): data})
    result = enrich_literature(
        _study(tmp_path, "hidden evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=data)),
        check_doi=False,
    )
    assert "unreadable file" in result.coverage
    assert result.quotes_checked == result.quotes_found == 0


@pytest.mark.parametrize("failure", [False, True])
def test_reader_fallback_selects_missing_and_failed_names(tmp_path: Path, failure: bool) -> None:
    known = f"{_PMC}.1/a.txt"
    lost = f"{_PMC}.2/lost.txt"
    repeated = b"store evidence " * 200
    target = b"archive evidence " * 100
    files = {known: repeated}
    if failure:
        files[lost] = target

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return _listing(files)
        return (
            httpx.Response(404) if request.url.path == "/" + lost else httpx.Response(200, content=repeated)
        )

    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink">'
        '<media xlink:href="lost.txt"/></supplementary-material></article>',
    )
    stream = BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("a.txt", repeated)
        archive.writestr("unlisted.txt", b"unlisted evidence")
        archive.writestr("folder/lost.txt", target)
    result = enrich_literature(
        _study(tmp_path, "store evidence", "archive evidence", "unlisted evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=stream.getvalue()), store=store, xml=xml),
        check_doi=False,
        # Room for each file once: a second charge of `a.txt` would cap the lost one out.
        supplement_max_bytes=len(repeated) + len(target) + len(b"unlisted evidence"),
    )
    report = result._supplement_reports[_REAL]
    # The archive gives the lost file and the one the store never listed; `a.txt` is not read twice.
    assert report.archive_files == 2
    assert report.unread == ({"could not fetch": [lost]} if failure else {})
    assert result.quotes_found == 3


@pytest.mark.parametrize("name", ["proof.tgz", "proof.zip"])
def test_reader_caps_escaped_labels(tmp_path: Path, name: str) -> None:
    label = "abc\n" + "z" * 5000 + ".bin"
    files = {name: _pack(name, {label: b"unsupported"})}
    result = enrich_literature(
        _study(tmp_path, "missing evidence"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
        check_doi=False,
    )
    shown = (name + r"/abc\n" + "z" * 5000)[:159] + "…"
    assert result.unread_supplements == {_REAL: {"unsupported type": [shown]}}
    assert f"unsupported type (1): {shown}" in result.coverage


def test_reader_preserves_word_alternate_selection() -> None:
    # The first choice has layout and an object, but no Word text. Neither
    # that gap nor the paragraph break may leak into the selected spelling.
    content = (
        '<w:body xmlns:mc="urn:compatibility"><w:p><w:r><w:t>evid</w:t></w:r>'
        "<mc:AlternateContent><mc:Choice><w:p><w:object/></w:p></mc:Choice>"
        "<mc:Choice><w:r><w:t>ence</w:t></w:r></mc:Choice>"
        "<mc:Fallback><w:r><w:t>duplicate</w:t></w:r></mc:Fallback></mc:AlternateContent></w:p></w:body>"
    )
    data = _zip({"word/document.xml": _word_part("document", content)})
    text, gap = literature._supplement_text("notes.docx", data)
    assert text.strip() == "evidence" and gap is None


def test_reader_attachment_and_scan_both_reported() -> None:
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=500, height=500)
    attachment = writer.add_attachment("notes.txt", b"hidden evidence")
    # An annotation need not also occur in the document's name tree.
    del writer.root_object["/Names"]
    annotation = writer.add_annotation(0, {"/Subtype": "/FileAttachment", "/Rect": [0, 0, 10, 10]})
    annotation[pdf_objects.NameObject("/FS")] = attachment.pdf_object
    out = BytesIO()
    writer.write(out)
    assert literature._pdf_text(out.getvalue()) == (
        "",
        "no text layer on 1 of 1 pages; PDF attachments left unread",
    )


# RM801. No sleep: the reader either meets a real, tiny bound or sees the injected clock.
def test_article_defaults() -> None:
    client = EuropePmcClient()
    assert client.supplement_seconds == 300
    assert client.supplement_read_seconds == literature.DEFAULT_SUPPLEMENT_READ_SECONDS == 120


@pytest.mark.parametrize("seconds", [0.0, -1.0, float("nan"), float("inf")])
def test_article_read_budget_must_be_finite_and_positive(tmp_path: Path, seconds: float) -> None:
    with pytest.raises(ValueError, match="supplement_read_seconds must be positive and finite"):
        EuropePmcClient(supplement_read_seconds=seconds)
    with pytest.raises(
        literature.LiteratureEnrichmentError, match="supplement_read_seconds must be positive and finite"
    ):
        enrich_literature(_study(tmp_path, "unused"), supplement_read_seconds=seconds)


@pytest.mark.parametrize("name", ["wide.xlsx", "empty.docx"])
def test_article_slow_office_files(tmp_path: Path, name: str) -> None:
    if name.endswith(".xlsx"):
        stream = BytesIO()
        book = openpyxl.Workbook()
        for _ in range(500):
            book.active.append(["hidden"] * 10)
        book.save(stream)
        data = stream.getvalue()
    else:
        body = "<w:body>" + "<w:p/>" * 20_000 + _paragraph("hidden") + "</w:body>"
        data = _zip({"word/document.xml": _word_part("document", body)})
    assert "hidden" in literature._supplement_text(name, data)[0]
    archive = _zip({name: data, "later.txt": b"hidden"})
    result = enrich_literature(
        _study(tmp_path, "hidden"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=archive)),
        supplement_read_seconds=0.000001,
    )
    assert result.unread_supplements == {_REAL: {"article reading time limit": [name, "later.txt"]}}
    assert result.rows[0].quote_source == "fulltext"
    assert result.quotes_checked == 0 and result.quotes_unchecked == 1


def test_article_read_clock_spans_store_and_archive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    key = f"{_PMC}.1/first.csv"
    files = {key: b"found,here"}
    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink" '
        'xlink:href="more.zip"/></article>',
    )
    # One tick between readiness and the answer for each real parser.
    monkeypatch.setattr(literature, "monotonic", count().__next__)
    rest = {"second.tsv": b"next\thit", "last.pdf": _pdf("inside")}
    client = _article(
        lambda: httpx.Response(200, content=_zip({"more.zip": _zip(rest)})),
        xml=xml,
        store=lambda request: (
            _listing(files) if request.url.path == "/" else httpx.Response(200, content=files[key])
        ),
    )
    client.supplement_read_seconds = 2
    result = enrich_literature(
        _study(tmp_path, "found here", "next hit", "inside"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=client,
    )
    assert result.unread_supplements == {_REAL: {"article reading time limit": ["more.zip/last.pdf"]}}
    assert result.rows[0].quote_source == "fulltext"
    assert result.quotes_found == result.quotes_checked == 2 and result.quotes_unchecked == 1


def test_article_archive_uses_listing_deadline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    monkeypatch.setattr(literature, "monotonic", lambda: now)

    def store(request: httpx.Request) -> httpx.Response:
        nonlocal now
        now += 2
        return _listing({})

    def archive() -> httpx.Response:
        nonlocal now
        now += 2
        return httpx.Response(200, content=_zip({"proof.txt": b"hidden"}))

    client = _article(archive, store=store)
    client.supplement_seconds = 3
    result = enrich_literature(
        _study(tmp_path, "hidden"), eutils=_eutils(), europepmc=client, check_doi=False
    )
    assert result.unread_supplements == {_REAL: {"time limit": []}}
    assert result.quotes_checked == 0


def test_article_preprints_restart_download_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    monkeypatch.setattr(literature, "monotonic", lambda: now)
    requests: list[tuple[str, str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        nonlocal now
        params = request.url.params
        requests.append((params["pprId"], params["fileName"]))
        now += 2
        return httpx.Response(200, text=params["fileName"])

    client = EuropePmcClient(
        min_request_interval=0,
        supplement_seconds=3,
        _client=httpx.Client(transport=httpx.MockTransport(handle)),
    )
    names = ["one.txt", "two.txt", "three.txt"]
    article = literature.ArticleText("body", True, tuple((n, "text/plain") for n in names))
    ids = [
        record["id"]
        for response in _DOI_SEARCH.values()
        for record in response["resultList"]["result"]
        if record["source"] == "PPR"
    ]
    assert len(set(ids)) >= 2
    for identifier in ids:
        report = literature._SupplementReport(remaining=literature.DEFAULT_SUPPLEMENT_MAX_BYTES)
        assert (
            list(report.texts(client, pmcid=None, preprint_id=identifier, is_open=True, article=article))
            == names[:1]
        )
        assert report.unread == {"time limit": names[1:]}
    assert requests == [(identifier, name) for identifier in ids for name in names[:2]]


def test_article_cli_read_budget(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _study(tmp_path, "hidden")
    archive = _zip({"a.txt": b"hidden"})
    client = _article(lambda: httpx.Response(200, content=archive))
    monkeypatch.setattr(
        pass_commands, "enrich_literature", partial(enrich_literature, europepmc=client, eutils=_eutils())
    )
    run = CliRunner().invoke(app, ["literature", str(spec), "--no-doi", "--supplement-read-seconds", "1e-9"])
    assert run.exit_code == 0, run.output
    assert "article reading time limit" in run.output and "0/1 found" in run.output


def test_article_budget_restarts_only_for_another_preprint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Give both recorded preprint IDs a copy of the same body and file listing. A second
    # citation of the first article should resume, with no time left to read its second file.
    records = {
        doi: record
        for doi, response in _DOI_SEARCH.items()
        for record in response["resultList"]["result"]
        if record["source"] == "PPR"
    }
    assert len({record["id"] for record in records.values()}) >= 2
    alias = _PREPRINT + ".v2"
    records[alias] = records[_PREPRINT]
    files = [entry for entry in _REPO_METADATA["files"] if entry["type"] == "xml"]
    files.extend(
        {"type": "supplement", "filename": name, "mimeType": "text/plain"}
        for name in ("firstproof.txt", "secondproof.txt")
    )
    downloads: list[tuple[str, str]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        if request.url.path.endswith("/search"):
            doi = params["query"].split('"')[1]
            record = records[doi]
            hit = {
                **record,
                "doi": doi,
                "isOpenAccess": "Y",
                "fullTextIdList": {"fullTextId": [record["id"]]},
            }
            return httpx.Response(200, json={"resultList": {"result": [hit]}})
        if params["type"] == "METADATA":
            return httpx.Response(200, json={**_REPO_METADATA, "files": files})
        name = params["fileName"]
        if name.endswith(".nxml"):
            return httpx.Response(200, text=_PREPRINT_NXML)
        downloads.append((params["pprId"], name))
        return httpx.Response(200, text=Path(name).stem)

    rows = "".join(f"rs334,NONE,{doi},{'secondproof' if doi == alias else 'firstproof'}\n" for doi in records)
    spec = _spec(tmp_path, "rsid,pmid,doi,provenance_quote\n" + rows)
    monkeypatch.setattr(literature, "monotonic", count().__next__)
    client = EuropePmcClient(
        min_request_interval=0, _client=httpx.Client(transport=httpx.MockTransport(handle))
    )
    result = enrich_literature(spec, europepmc=client, check_doi=False, supplement_read_seconds=1)
    assert {c.doi for c in result.doi_citations if c.quotes_found} == set(records) - {alias}
    assert {c.doi for c in result.doi_citations if not c.quotes_checked()} == {alias}
    assert result.unread_supplements[alias] == {"article reading time limit": ["secondproof.txt"]}
    assert sorted(downloads) == sorted({(record["id"], "firstproof.txt") for record in records.values()})


@pytest.mark.parametrize("hit", [False, True])
def test_rm820_only_supplement_can_settle_suspect(tmp_path: Path, hit: bool) -> None:
    xml = "<article><body>N = 10<sup>5</sup></body></article>"
    archive = _zip({"table.txt": b"N = 105" if hit else b"N = 104"})
    result = enrich_literature(
        _study(tmp_path, "N = 105"),
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(200, content=archive), xml=xml),
        check_doi=False,
    )
    assert result.rows[0].quote_source == "supplement"
    assert result.rows[0].quotes_found == (1 if hit else None)
    assert result.quotes_unchecked == int(not hit)


@pytest.mark.parametrize("duplicate", [False, True])
def test_rm803_archive_identity(tmp_path: Path, duplicate: bool) -> None:
    phrase = b"hidden evidence"
    original = b"x" * (len(phrase) if duplicate else 1)
    files = {"set2/table.txt": phrase, "lost.txt": b"lost"}
    if duplicate:
        files["table.txt"] = original

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return _listing({f"{_PMC}.1/table.txt": original})
        return httpx.Response(200, content=original)

    xml = _FULLTEXT_XML.replace(
        "</article>",
        '<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="lost.txt"/></article>',
    )
    result = enrich_literature(
        _study(tmp_path, phrase.decode()),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files)), xml=xml, store=store),
    )
    assert result.quotes_found == 1
    assert result._supplement_reports[_REAL].archive_files == len(files)


def _workbook_gap(part: str) -> bytes:
    if part in {"oddHeader", "evenFooter"}:
        book = openpyxl.Workbook()
        book.active["A1"] = "visible evidence"
        getattr(book.active, part).center.text = "hidden evidence"
        stream = BytesIO()
        book.save(stream)
        return stream.getvalue()
    with ZipFile(BytesIO(_xlsx("visible evidence"))) as book_zip:
        files = {name: book_zip.read(name) for name in book_zip.namelist()}
    if part.startswith("xl/pivotCache/"):
        files[part] = b'<pivotCacheRecords><r><s v="hidden evidence"/></r></pivotCacheRecords>'
    else:
        files[part] = b'<dataModel xmlns:a="urn:drawing"><a:t>hidden evidence</a:t></dataModel>'
    return _zip(files)


def _annotated_pdf(kind: str, *, value: str = "hidden evidence") -> bytes:
    writer = pypdf.PdfWriter()
    writer.add_page(pypdf.PdfReader(BytesIO(_pdf("visible evidence"))).pages[0])
    rect = (10, 10, 200, 40)
    if kind == "form":
        name = pdf_objects.NameObject
        field = pdf_objects.DictionaryObject(
            {
                name("/Type"): name("/Annot"),
                name("/Subtype"): name("/Widget"),
                name("/FT"): name("/Tx"),
                name("/T"): pdf_objects.TextStringObject("f"),
                name("/V"): name(value) if value.startswith("/") else pdf_objects.TextStringObject(value),
                name("/Rect"): pdf_objects.RectangleObject(rect),
            }
        )
        widget = writer.add_annotation(0, field)
        writer.root_object[name("/AcroForm")] = pdf_objects.DictionaryObject(
            {name("/Fields"): pdf_objects.ArrayObject([widget.indirect_reference])}
        )
    elif kind == "link":
        writer.add_annotation(0, pdf_annotations.Link(rect=rect, url="https://example.org"))
    else:
        annotation = pdf_annotations.Text if kind == "note" else pdf_annotations.FreeText
        writer.add_annotation(0, annotation(text="hidden evidence", rect=rect))
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


@pytest.mark.parametrize(
    "part",
    [
        "xl/diagrams/data1.xml",
        "xl/pivotCache/pivotCacheRecords1.xml",
        "customXml/item1.xml",
        "oddHeader",
        "evenFooter",
        "FreeText",
        "note",
        "form",
    ],
)
def test_rm800_unread_parts(tmp_path: Path, part: str) -> None:
    if part in {"FreeText", "note", "form"}:
        name, data = "table.pdf", _annotated_pdf(part)
    else:
        name, data = "table.xlsx", _workbook_gap(part)
    result = enrich_literature(
        _study(tmp_path, "visible evidence", "hidden evidence"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=_zip({name: data}))),
    )
    [reason] = result.unread_supplements[_REAL]
    assert reason == {
        "FreeText": "PDF FreeText annotations left unread",
        "note": "PDF notes left unread",
        "form": "PDF filled form fields left unread",
    }.get(part, f"XLSX content left unread (1): {part}")
    assert result.unread_supplements == {_REAL: {reason: [name]}}
    assert result.quotes_checked == result.quotes_found == result.quotes_unchecked == 1
    assert reason in result.coverage


def test_rm800_no_gap_for_plain_cells_or_links() -> None:
    assert literature._supplement_text("plain.xlsx", _xlsx("visible evidence")) == ("visible evidence", None)
    text, gap = literature._pdf_text(_annotated_pdf("link"))
    assert text.strip() == "visible evidence" and gap is None


@pytest.mark.parametrize(
    "part",
    [
        "xl/tables/table1.xml",
        "xl/printerSettings/printerSettings1.bin",
        "xl/metadata.xml",
        "xl/theme/theme2.xml",
    ],
)
def test_rm800_parts_excel_writes_without_prose_are_no_gap(part: str) -> None:
    # Half of the real workbooks measured carry one of these; naming them would keep every miss open.
    with ZipFile(BytesIO(_xlsx("visible evidence"))) as book_zip:
        files = {name: book_zip.read(name) for name in book_zip.namelist()}
    files[part] = b"\x00\x01" if part.endswith(".bin") else b"<x/>"
    assert literature._supplement_text("plain.xlsx", _zip(files)) == ("visible evidence", None)


@pytest.mark.parametrize("value", ["/Off", "/Yes", ""])
def test_rm800_a_checkbox_state_is_no_filled_field(value: str) -> None:
    text, gap = literature._pdf_text(_annotated_pdf("form", value=value))
    assert text.strip() == "visible evidence" and gap is None


@pytest.mark.parametrize("seconds", [86400.01, 1e7, float("inf")])
def test_rm801_limit_before_run(tmp_path: Path, seconds: float) -> None:
    with pytest.raises(ValueError, match="supplement_seconds must be positive and at most 86,400"):
        EuropePmcClient(supplement_seconds=seconds)
    with pytest.raises(
        ValueError, match="supplement_read_seconds must be positive and finite, at most 86,400"
    ):
        EuropePmcClient(supplement_read_seconds=seconds)
    with pytest.raises(
        literature.LiteratureEnrichmentError,
        match="supplement_read_seconds must be positive and finite, at most 86,400",
    ):
        enrich_literature(tmp_path, offline=True, supplement_read_seconds=seconds)
    client = EuropePmcClient()
    client.supplement_seconds = seconds
    with pytest.raises(
        literature.LiteratureEnrichmentError, match="supplement_seconds must be positive and at most 86,400"
    ):
        enrich_literature(tmp_path, offline=True, europepmc=client)
    run = CliRunner().invoke(
        app, ["literature", str(tmp_path), "--offline", "--supplement-read-seconds", str(seconds)]
    )
    assert run.exit_code == 1 and "86,400" in run.output


def test_rm801_maximum_budget(tmp_path: Path) -> None:
    client = _article(lambda: httpx.Response(200, content=_zip({"t.txt": b"hidden evidence"})))
    client.supplement_seconds = client.supplement_read_seconds = 86400
    result = enrich_literature(
        _study(tmp_path, "hidden evidence"), eutils=_eutils(), europepmc=client, check_doi=False
    )
    assert result.quotes_found == 1


def test_rm801_dead_child(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    submit = literature._BoundedWorker.submit
    attempts = count()

    def crash_first(
        worker: literature._BoundedWorker, operation: Callable[[], object], *, started: float, startup: float
    ) -> None:
        # Exit after the ready signal. Only send importable operations to the child.
        if next(attempts) == 0:
            operation = partial(os._exit, 137)
        submit(worker, operation, started=started, startup=startup)

    monkeypatch.setattr(literature._BoundedWorker, "submit", crash_first)
    files = {"boom.txt": b"broken", "next.txt": b"hidden evidence"}
    result = enrich_literature(
        _study(tmp_path, "hidden evidence"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(200, content=_zip(files))),
    )
    assert result.unread_supplements == {_REAL: {"unreadable file": ["boom.txt"]}}
    assert result.quotes_found == 1


@pytest.mark.parametrize(
    "status,reason", [(404, "could not fetch"), (200, "could not fetch a valid archive")]
)
def test_rm804_jats_labels(tmp_path: Path, status: int, reason: str) -> None:
    label = "abc&#10;" + "z" * 5000 + ".txt"
    xml = _FULLTEXT_XML.replace(
        "</article>",
        f'<supplementary-material xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="{label}"/></article>',
    )
    result = enrich_literature(
        _study(tmp_path, "hidden evidence"),
        eutils=_eutils(),
        check_doi=False,
        europepmc=_article(lambda: httpx.Response(status, content=b"bad zip"), xml=xml),
    )
    shown = (r"abc\n" + "z" * 5000)[:159] + "…"
    assert result.unread_supplements == {_REAL: {reason: [shown]}}
    assert shown in result.coverage


@pytest.mark.parametrize("cause", ["outage", "deadline", "extra", "size", "reading", "404"])
def test_supplement_refresh_by_cause(tmp_path: Path, cause: str, monkeypatch: pytest.MonkeyPatch) -> None:
    phrase = "hidden evidence"
    spec = _study(tmp_path, phrase)
    path = spec / "literature.csv"
    path.write_text(
        f"pmid,quotes_authored,quotes_found,quote_source,fulltext_status,supplementary_files\n{_REAL},1,1,supplement,retrieved,true\n"
    )
    archive = _zip({"proof.txt": phrase.encode()})
    now = [0.0]

    def reply() -> httpx.Response:
        if cause == "deadline":
            now[0] += literature.DEFAULT_SUPPLEMENT_SECONDS + 1
        if cause in {"outage", "404"}:
            return httpx.Response(503 if cause == "outage" else 404)
        return httpx.Response(200, content=archive)

    with monkeypatch.context() as scoped:
        if cause == "deadline":
            scoped.setattr(literature, "monotonic", lambda: now[0])
        if cause == "extra":
            scoped.setattr(literature, "_SUPPLEMENTS_AVAILABLE", False)
        result = enrich_literature(
            spec,
            eutils=_eutils(),
            europepmc=_article(reply),
            check_doi=False,
            supplement_max_bytes=1 if cause == "size" else len(archive) + 1,
            supplement_read_seconds=1e-9
            if cause == "reading"
            else literature.DEFAULT_SUPPLEMENT_READ_SECONDS,
        )
    [pin] = result.rows
    retry = cause in {"deadline", "outage"}
    if retry:
        assert pin.quote_digest is None and pin.quote_source == "supplement" and pin.quotes_found == 1
        assert result.quotes_unexamined == result.quotes_authored
        assert "retry" in result.coverage and _REAL in result.coverage
    else:
        assert pin.quote_digest == _pin_digest(_REAL, phrase) and pin.quotes_found == 0
        assert "quotes_found fell" in result.coverage and _REAL in result.coverage
        remedy = {
            "404": "restore access",
            "extra": "install just-dna-enricher[supplements]",
            "size": "--supplement-max-bytes",
            "reading": "--supplement-read-seconds",
        }
        assert remedy[cause] in result.coverage and "--rederive" in result.coverage
    downloads: list[str] = []

    def restored() -> httpx.Response:
        downloads.append(phrase)
        return httpx.Response(200, content=archive)

    second = enrich_literature(spec, eutils=_eutils(), europepmc=_article(restored), check_doi=False)
    assert bool(downloads) == retry
    assert second.rows[0].quote_digest == _pin_digest(_REAL, phrase)
    assert second.quotes_found == int(retry)


@pytest.mark.parametrize("failure", ["outage", "deadline", "403", "html", "all-found", "legacy-found"])
def test_partial_search_counts_readable_hits(tmp_path: Path, failure: str) -> None:
    phrase = "only in the table"
    complete = failure.endswith("found")
    quotes = ["variant interpretations", phrase if complete else "words nowhere at all"]
    spec = _study(tmp_path / "spec", *quotes)
    if failure == "legacy-found":
        (spec / "literature.csv").write_text(f"pmid,quotes_authored,quotes_found\n{_REAL},2,0\n")
    files = {f"{_PMC}.1/b.txt": b"zz"}
    if complete:
        files[f"{_PMC}.1/a.txt"] = phrase.encode()

    def store(request: httpx.Request) -> httpx.Response:
        if failure == "outage":
            return httpx.Response(503)
        if request.url.path == "/":
            return _listing(files)
        if request.url.path.endswith("a.txt"):
            return httpx.Response(200, content=phrase.encode())
        if failure == "html":
            return httpx.Response(200, content=b"zz", headers={"content-type": "text/html"})
        return httpx.Response(403 if failure == "403" else 503)

    client = _article(lambda: httpx.Response(503 if failure == "outage" else 404), store=store)
    if failure == "deadline":
        client.supplement_seconds = 1e-9
    result = enrich_literature(spec, eutils=_eutils(), europepmc=client, crossref=_crossref())
    [pin] = result.rows
    assert pin.quote_digest == _pin_digest(_REAL, *quotes)
    if failure != "legacy-found":
        [stored] = enrich_literature(spec, offline=True, write=False).rows
        assert stored.license == "cc by-nc" and stored.commercial_use is False
    expected = len(quotes) if complete else 1
    assert result.quotes_found == result.quotes_checked == expected
    assert result.quotes_unchecked == len(quotes) - expected and not result.quotes_unexamined
    if failure not in {"403", "html"}:
        assert (
            "unanswered supplement requests for" in result.coverage
            and "--rederive" in result.coverage
            and _REAL in result.coverage
        )
    compiled = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert "quote_counter_stale" not in compiled.warnings_summary
    block = compiled.manifest.literature
    assert block.quotes_checked == block.quotes_found == expected
    requests: list[str] = []
    stamps = {p: p.stat().st_mtime_ns for p in spec.rglob("*") if p.is_file()}
    _counted_pass(spec, requests)
    assert not requests and stamps == {p: p.stat().st_mtime_ns for p in spec.rglob("*") if p.is_file()}


@pytest.mark.parametrize("response", [403, 408, 410, 425, 429, "text/html", "application/json"])
def test_supplement_refusal_or_outage(tmp_path: Path, response: int | str) -> None:
    spec = _study(tmp_path, "only in the table")
    (spec / "literature.csv").write_text(
        f"pmid,quotes_authored,quotes_found,quote_source\n{_REAL},1,1,supplement\n"
    )

    def store(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return _listing({f"{_PMC}.1/a.txt": b"zz"})
        if isinstance(response, int):
            return httpx.Response(response)
        return httpx.Response(200, content=b"zz", headers={"content-type": response})

    client = _article(lambda: httpx.Response(404), store=store)
    [pin] = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False).rows
    retry = response in (408, 425, 429)
    assert (pin.quote_digest is None) == retry
    assert pin.quotes_found == int(retry)


@pytest.mark.parametrize("archive", [b"PK not a zip", _zip({}), _zip({"other.txt": b"no hit"})])
def test_listing_outage_survives_archive(tmp_path: Path, archive: bytes) -> None:
    phrase = "only in the table"
    spec = _study(tmp_path, phrase)
    (spec / "literature.csv").write_text(
        f"pmid,quotes_authored,quotes_found,quote_source\n{_REAL},1,1,supplement\n"
    )
    client = _article(lambda: httpx.Response(200, content=archive), store=lambda request: httpx.Response(503))
    [pin] = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False).rows
    assert (pin.quotes_found, pin.quote_source, pin.quote_digest) == (1, "supplement", None)
    restored = _article(lambda: httpx.Response(200, content=_zip({"a.txt": phrase.encode()})))
    [healed] = enrich_literature(spec, eutils=_eutils(), europepmc=restored, check_doi=False).rows
    assert healed.quotes_found == 1 and healed.quote_digest == _pin_digest(_REAL, phrase)


def test_current_supplement_pin_survives_outage(tmp_path: Path) -> None:
    spec = _study(tmp_path, "only in the table")
    client = _article(lambda: httpx.Response(200, content=_zip({"a.txt": b"only in the table"})))
    first = enrich_literature(spec, eutils=_eutils(), europepmc=client, check_doi=False)
    second = enrich_literature(
        spec,
        eutils=_eutils(),
        europepmc=_article(lambda: httpx.Response(503)),
        check_doi=False,
        rederive=True,
    )
    assert second.rows == first.rows and second.quotes_checked == second.quotes_found == 1
    assert "--rederive" in second.coverage
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert not requests


def test_shared_doi_and_pmid_during_outage(tmp_path: Path) -> None:
    record = next(r for r in _supplement_search("Y")["resultList"]["result"] if r["pmid"] == _REAL)
    rows = "".join(
        f"rs334,{pmid},{doi},{q}\n"
        for pmid, doi in [(_REAL, ""), ("NONE", record["doi"])]
        for q in ["variant interpretations", "words nowhere at all"]
    )
    spec = _spec(tmp_path, "rsid,pmid,doi,provenance_quote\n" + rows)
    client = _article(lambda: httpx.Response(503), store=lambda request: httpx.Response(503))
    result = enrich_literature(spec, eutils=_eutils(), europepmc=client, crossref=_crossref())
    [citation] = result.doi_citations
    assert (
        result.quotes_found
        == result.quotes_checked
        == citation.quotes_checked()
        == citation.quotes_found
        == 1
    )
    assert "--rederive" in result.coverage


def test_body_retry_closes_even_if_a_supplement_still_fails(tmp_path: Path) -> None:
    spec = _study(tmp_path, "variant interpretations", "words nowhere at all")
    outage = _article(lambda: httpx.Response(503), xml="<html/>")
    first = enrich_literature(spec, eutils=_eutils(), europepmc=outage, crossref=_crossref(), bioc=_bioc())
    assert first.rows[0].fulltext_status == "unreachable"
    body = _article(lambda: httpx.Response(503))
    second = enrich_literature(spec, eutils=_eutils(), europepmc=body, crossref=_crossref())
    assert second.rows[0].fulltext_status == "retrieved"
    assert second.quotes_checked == second.quotes_found == 1
    assert "--rederive" in second.coverage
    requests: list[str] = []
    _counted_pass(spec, requests)
    assert not requests
