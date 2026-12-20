"""RM522. The two inputs have independent origins, even in one citations build."""

import hashlib
import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
from just_dna_enricher import clinvar_build
from just_dna_enricher.cli import clinvar_commands
from just_dna_format.snapshot import read_release, release_block
from typer.testing import CliRunner

from enricher.tests.test_clinvar_assertion_method import TSV, XML

_TSV_URL = "https://fixture.invalid/var_citations.txt"
_XML_URL = "https://fixture.invalid/VCV.gz"


@pytest.fixture
def downloads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    fetched: list[str] = []

    @contextmanager
    def stream(method: str, url: str, **kwargs: object) -> Iterator[httpx.Response]:
        fetched.append(url)
        path = {_TSV_URL: TSV, _XML_URL: XML}[url]
        yield httpx.Response(200, request=httpx.Request(method, url), content=path.read_bytes())

    monkeypatch.setattr(httpx, "stream", stream)
    return fetched


def _check(out: Path, tsv_url: str | None, xml_url: str | None) -> None:
    block = json.loads((out / "release.json").read_text())["citations"]
    assert release_block(read_release(out), "citations") == block
    assert block["source_sha256"] == hashlib.sha256(TSV.read_bytes()).hexdigest()
    assert block["vcv_xml_sha256"] == hashlib.sha256(XML.read_bytes()).hexdigest()
    assert (block["source_url"], block["vcv_xml_url"]) == (tsv_url, xml_url)


@pytest.mark.parametrize("prehashed", [True, False])
def test_local_inputs_claim_no_download(tmp_path: Path, prehashed: bool) -> None:
    clinvar_build.build_citations(
        TSV,
        tmp_path,
        vcv_xml=XML,
        source_sha256=hashlib.sha256(TSV.read_bytes()).hexdigest() if prehashed else None,
        vcv_xml_sha256=hashlib.sha256(XML.read_bytes()).hexdigest() if prehashed else None,
    )
    _check(tmp_path, None, None)


def test_a_download_records_the_url_its_caller_fetched_from(tmp_path: Path, downloads: list[str]) -> None:
    """The caller that fetched names the URL; a mirror is recorded as the mirror, never the default."""
    tsv, digest = clinvar_build.download_var_citations(tmp_path / TSV.name, url=_TSV_URL)
    xml, xml_digest = clinvar_build.download_vcv_xml(tmp_path / XML.name, url=_XML_URL)
    clinvar_build.build_citations(
        tsv,
        tmp_path,
        source_url=_TSV_URL,
        source_sha256=digest,
        vcv_xml=xml,
        vcv_xml_url=_XML_URL,
        vcv_xml_sha256=xml_digest,
    )
    assert downloads == [_TSV_URL, _XML_URL]
    _check(tmp_path, _TSV_URL, _XML_URL)


@pytest.mark.parametrize("fetch_tsv", [False, True])
@pytest.mark.parametrize("fetch_xml", [False, True])
def test_cli_records_only_actual_requests(
    tmp_path: Path, downloads: list[str], fetch_tsv: bool, fetch_xml: bool
) -> None:
    args = ["citations", "--out", str(tmp_path), "--url", _TSV_URL, "--vcv-xml-url", _XML_URL]
    args += ["--download"] if fetch_tsv else ["--citations", str(TSV)]
    args += ["--download-vcv-xml"] if fetch_xml else ["--vcv-xml", str(XML)]
    result = CliRunner().invoke(clinvar_commands.clinvar_app, args)
    assert result.exit_code == 0, result.output
    expected = (_TSV_URL if fetch_tsv else None, _XML_URL if fetch_xml else None)
    assert downloads == [url for url in expected if url is not None]
    _check(tmp_path, *expected)
