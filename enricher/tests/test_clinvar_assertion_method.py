"""RM495 step 2, checked against whole VCV records and the separately released citation links."""

import csv
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

import polars as pl
import pytest
from just_dna_enricher import clinvar, clinvar_build
from just_dna_enricher.cli import clinvar_commands
from just_dna_format.spec import extract_pmids
from typer.testing import CliRunner

SLICE = Path(__file__).resolve().parents[2] / "assets" / "clinvar_vcv_xml_slice"
XML = SLICE / "ClinVarVCVRelease_slice.xml.gz"
TSV = SLICE / "var_citations_slice.txt"
TABLE = Path(clinvar.CITATIONS_DIRNAME) / "citations.parquet"


def _tree() -> ET.Element:
    with gzip.open(XML) as handle:
        return ET.parse(handle).getroot()


def _roles(root: ET.Element) -> dict[tuple[str, str], str]:
    """An independent whole-tree reading, using sets of XML nodes to keep repeated PMIDs distinct."""
    roles = {}
    for record in root.findall("VariationArchive"):
        traits = set(record.findall(".//TraitSet//Citation"))
        methods = set(record.findall(".//ClinicalAssertion//Attribute[@Type='AssertionMethod']/../Citation"))
        ordinary = set(record.iter("Citation")) - traits - methods

        def pmids(citations: set[ET.Element]) -> set[str]:
            return {
                pmid
                for citation in citations
                for node in citation.findall("ID[@Source='PubMed']")
                for pmid in extract_pmids(node.text or "")
            }

        method, other = pmids(methods - traits), pmids(ordinary)
        for pmid in method | other:
            roles[record.attrib["VariationID"], pmid] = (
                "partly" if pmid in method & other else "only" if pmid in method else "never"
            )
    return roles


def _pairs() -> list[tuple[str, str]]:
    with TSV.open() as handle:
        return sorted(
            {
                (row["VariationID"], row["citation_id"])
                for row in csv.DictReader(handle, delimiter="\t")
                if row["citation_source"] == "PubMed" and extract_pmids(row["citation_id"])
            }
        )


def _expected() -> list[tuple[str, str, str | None]]:
    roles = _roles(_tree())
    return [(vid, pmid, roles.get((vid, pmid))) for vid, pmid in _pairs()]


def test_streamed_roles_agree_with_the_records() -> None:
    root = _tree()
    result = clinvar_build.read_assertion_method_roles(XML)
    roles = dict(result.items())
    assert result.release_date == root.attrib["ReleaseDate"]
    assert result.record_count == len(root.findall("VariationArchive"))
    assert roles == _roles(root)
    assert {pair for pair, role in roles.items() if role == "only"} == {
        ("42504", "24033266"),
        ("43688", "24033266"),
        ("1048149", "25741868"),
        ("933226", "25741868"),
        ("1807413", "26467025"),
    }
    assert {pair for pair, role in roles.items() if role == "partly"} == {
        ("57048", "21844811"),
        ("58212", "21844811"),
    }
    assert {pair for pair, role in roles.items() if role == "never"} == {
        ("4575", "11567139"),
        ("43688", "16799921"),
        ("1048149", "33546218"),
    }
    assert roles.keys().isdisjoint(
        {
            ("1048149", "20301590"),
            ("4575", "20301537"),
            ("4575", "28359099"),
            ("933226", "20301394"),
            ("1807413", "20301394"),
        }
    )


def test_roles_survive_reordered_siblings_and_ignore_invalid_ids(tmp_path: Path) -> None:
    root = _tree()
    expected = _roles(root)
    root[:] = reversed(list(root))
    for group in root.findall(".//Attribute[@Type='AssertionMethod']/.."):
        group[:] = reversed(list(group))
        ET.SubElement(group.find("Citation"), "ID", Source="PubMed").text = "168335863"
    xml = tmp_path / XML.name
    xml.write_bytes(gzip.compress(ET.tostring(root)))
    roles = clinvar_build.read_assertion_method_roles(xml)
    assert dict(roles.items()) == expected
    assert {pair: roles.role_for(*pair) for pair in expected} == expected


def test_build_preserves_sorted_links_bytes_breadth_and_records_the_xml(tmp_path: Path) -> None:
    plain = tmp_path / "plain"
    out = tmp_path / "with-xml"
    clinvar_build.build_citations(TSV, plain)
    result = clinvar_build.build_citations(TSV, out, vcv_xml=XML)
    table = pl.read_parquet(out / TABLE)
    assert table.rows() == _expected()
    assert ("58212", "24849541", None) in table.rows()
    assert table.select("variation_id", "pmid").equals(
        pl.read_parquet(plain / TABLE).drop("assertion_method")
    )
    pmids = {pmid for _, pmid in _pairs()}
    assert clinvar._citation_breadth(out, pmids) == dict(Counter(pmid for _, pmid in _pairs()))
    counts = Counter(role or "unanswered" for _, _, role in _expected())
    block = json.loads((out / "release.json").read_text())["citations"]
    assert block["assertion_method_counts"] == result.assertion_method_counts == dict(counts)
    assert block["vcv_xml_url"] == clinvar_build.DEFAULT_VCV_XML_URL
    assert block["vcv_xml_sha256"] == hashlib.sha256(XML.read_bytes()).hexdigest()
    assert block["vcv_xml_release_date"] == _tree().attrib["ReleaseDate"]
    first = (out / TABLE).read_bytes()
    clinvar_build.build_citations(TSV, out, vcv_xml=XML)
    assert (out / TABLE).read_bytes() == first


def test_no_xml_withholds_every_role_and_records_no_xml(tmp_path: Path) -> None:
    result = clinvar_build.build_citations(TSV, tmp_path)
    table = pl.read_parquet(tmp_path / TABLE)
    assert table.schema["assertion_method"] == pl.String
    assert table.rows() == [(v, p, None) for v, p in _pairs()]
    block = json.loads((tmp_path / "release.json").read_text())["citations"]
    assert block["assertion_method_counts"] == result.assertion_method_counts == {"unanswered": len(_pairs())}
    assert {k: v for k, v in block.items() if k.startswith("vcv_xml_")} == {
        "vcv_xml_release_date": None,
        "vcv_xml_sha256": None,
        "vcv_xml_url": None,
    }


@pytest.mark.parametrize("legacy", [False, True])
def test_reader_filters_orders_and_withholds_on_legacy(legacy: bool, tmp_path: Path) -> None:
    wanted = ["58212", "43688", "43688"]
    assert clinvar.assertion_method_for(tmp_path, wanted) == {}
    if legacy:
        (tmp_path / TABLE).parent.mkdir()
        pl.DataFrame(_pairs(), schema=["variation_id", "pmid"], orient="row").write_parquet(tmp_path / TABLE)
    else:
        clinvar_build.build_citations(TSV, tmp_path, vcv_xml=XML)
    expected = defaultdict(dict)
    for vid, pmid, role in _expected():
        if vid in wanted:
            expected[vid][pmid] = None if legacy else role
    found = clinvar.assertion_method_for(tmp_path, wanted)
    assert found == expected
    assert list(found) == sorted(expected)
    assert {v: list(p) for v, p in found.items()} == clinvar.citations_for(tmp_path, wanted)
    assert clinvar.assertion_method_for(tmp_path, []) == {}


@pytest.mark.parametrize("mode", ["local", "download", "omit", "conflict"])
def test_cli_xml_options(mode: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def download(dest: Path, url: str) -> tuple[Path, str]:
        assert url == "https://fixture.invalid/VCV.gz"
        dest.write_bytes(XML.read_bytes())
        return dest, "digest-from-download"

    monkeypatch.setattr(clinvar_commands, "download_vcv_xml", download, raising=False)
    args = ["citations", "--citations", str(TSV), "--out", str(tmp_path)]
    if mode in {"local", "conflict"}:
        args.extend(["--vcv-xml", str(XML)])
    if mode in {"download", "conflict"}:
        args.extend(["--download-vcv-xml", "--vcv-xml-url", "https://fixture.invalid/VCV.gz"])
    result = CliRunner().invoke(clinvar_commands.clinvar_app, args, color=mode == "omit")
    if mode == "conflict":
        assert result.exit_code != 0
        assert "choose either --vcv-xml or --download-vcv-xml" in result.output
        assert not (tmp_path / TABLE).exists()
        return
    assert result.exit_code == 0, result.output
    rows = pl.read_parquet(tmp_path / TABLE).rows()
    if mode == "omit":
        assert "\x1b[33mThe assertion-method column was not filled" in result.output
        assert "--vcv-xml" in result.output and "--download-vcv-xml" in result.output
        assert rows == [(v, p, None) for v, p in _pairs()]
    else:
        assert rows == _expected()
    if mode == "download":
        block = json.loads((tmp_path / "release.json").read_text())["citations"]
        assert block["vcv_xml_sha256"] == "digest-from-download"
        assert block["vcv_xml_url"] == "https://fixture.invalid/VCV.gz"


def test_an_xml_with_no_record_is_refused_never_read_as_silent(tmp_path: Path) -> None:
    """A parsed file with no VariationArchive is not a release that answered nothing: written null, every
    pair would claim the XML was consulted. The build refuses and writes no table."""
    root = _tree()
    root[:] = []
    xml = tmp_path / XML.name
    xml.write_bytes(gzip.compress(ET.tostring(root)))
    with pytest.raises(clinvar_build.ClinVarBuildError, match="holds no <VariationArchive> record"):
        clinvar_build.build_citations(TSV, tmp_path, vcv_xml=xml)
    assert not (tmp_path / TABLE).exists()


def test_bad_xml_is_a_citations_build_failure(tmp_path: Path) -> None:
    xml = tmp_path / XML.name
    with gzip.open(XML) as handle:
        xml.write_bytes(gzip.compress(handle.read().split(b"</VariationArchive>", 1)[0]))
    result = CliRunner().invoke(
        clinvar_commands.clinvar_app,
        ["citations", "--citations", str(TSV), "--out", str(tmp_path), "--vcv-xml", str(xml)],
    )
    assert result.exit_code == 1
    assert "could not read the ClinVar VCV XML" in result.output
    assert not (tmp_path / TABLE).exists()


def test_cli_refuses_conflicting_xml_flags_before_requesting_another_input(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        clinvar_commands.clinvar_app,
        ["citations", "--out", str(tmp_path), "--vcv-xml", str(XML), "--download-vcv-xml"],
    )
    assert result.exit_code != 0
    assert "choose either --vcv-xml or --download-vcv-xml" in result.output


def test_citations_writer_gets_consistent_chunks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Streaming chunk boundaries changed the full TSV's parquet bytes across independent processes."""
    write_parquet = pl.DataFrame.write_parquet

    def check_chunks(frame: pl.DataFrame, path: Path) -> None:
        assert frame.n_chunks(strategy="all") == [1] * frame.width
        write_parquet(frame, path)

    monkeypatch.setattr(pl.DataFrame, "write_parquet", check_chunks)
    clinvar_build.build_citations(TSV, tmp_path, vcv_xml=XML)
    assert pl.read_parquet(tmp_path / TABLE).rows() == _expected()
