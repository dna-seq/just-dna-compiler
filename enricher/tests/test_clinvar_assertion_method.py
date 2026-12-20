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
from just_dna_enricher import clinvar, clinvar_build, clinvar_draft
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
    assert block["vcv_xml_url"] is None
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


@pytest.fixture
def panel_snapshot(tmp_path: Path) -> Path:
    ref = clinvar_build.build_snapshot(SLICE / "clinvar_GRCh38_slice.vcf.gz", tmp_path / "ref").out_dir
    clinvar_build.build_citations(TSV, ref, vcv_xml=XML)
    return ref


_GENES = ["SHOX", "MYBPC3", "TGFBR2"]
_CALLS = frozenset({"pathogenic", "uncertain_significance", "benign"})


def _draft(ref: Path, spec: Path, *, cap: int = 3, dry: bool = False) -> clinvar_draft.ClinVarDraftResult:
    return clinvar_draft.draft_gene_panel(
        spec, _GENES, snapshot=ref, clin_sig=_CALLS, min_review_stars=0, max_citations=cap, dry_run=dry
    )


def _study_set(spec: Path) -> set[tuple[str, ...]]:
    with (spec / "studies.csv").open() as handle:
        return {
            tuple(row.get(c, "") for c in ("rsid", "chrom", "start", "ref", "pmid"))
            for row in csv.DictReader(handle)
        }


def _expected_study(record: dict, pmid: str) -> tuple[str, ...]:
    if record["rsid"] and len(record["ref"]) == len(record["alt"]):
        return (record["rsid"], "", "", "", pmid)
    return ("", record["chrom"], str(record["start"]), record["ref"], pmid)


def _label(record: dict) -> str:
    """How the no-study finding names a variant: its rsID where the row was written by rsID, else the
    alleles beside its name, so two alleles at one position never read as one variant listed twice."""
    by_rsid = _expected_study(record, "")[0]
    name = record["rsid"] or f"{record['chrom']}:{record['start']}"
    return by_rsid or f"{name} {record['ref']}>{record['alt']}"


def test_draft_spends_cap_on_evidence(panel_snapshot: Path, tmp_path: Path) -> None:
    records = clinvar.select_by_gene(panel_snapshot, _GENES)
    roles = {(v, p): role for v, p, role in _expected()}
    spec = tmp_path / "spec"
    dry = _draft(panel_snapshot, spec, cap=1, dry=True)
    run = _draft(panel_snapshot, spec, cap=1)
    expected = {
        _expected_study(r, p)
        for r in records
        for v, p in roles
        if v == r["variation_id"] and roles[v, p] != "only"
    }
    assert _study_set(spec) == expected
    missing = sorted(
        _label(r)
        for r in records
        if all(role == "only" for (v, _), role in roles.items() if v == r["variation_id"])
    )
    [warning] = [w for w in run.warnings if "have no studies.csv row" in w]
    assert f"every link is method-only: {len(missing)} ({', '.join(missing)})" in warning
    assert [w for w in dry.warnings if "have no studies.csv row" in w] == [warning]
    assert all("further ClinVar citation(s) not drafted" not in w for w in run.warnings)
    omitted = [p for v, p in roles if roles[v, p] == "only" and v in {r["variation_id"] for r in records}]
    [warning] = [w for w in run.warnings if "submitter's assertion method" in w]
    assert f"{len(omitted)} method-only citation link(s)" in warning
    assert f"{len(set(omitted))} distinct PMID(s) ({', '.join(sorted(set(omitted)))})" in warning
    assert "ClinVar's VCV XML" in warning and "classification framework" in warning


def test_partly_and_unanswered_links_survive_the_filter(panel_snapshot: Path) -> None:
    ids = ["57048", "58212", "43688"]
    roles = clinvar.assertion_method_for(panel_snapshot, ids)
    links = clinvar.citations_for(panel_snapshot, ids)
    # The copy-number variants have no VCF record. Use the display starts from their VCV placements.
    records = []
    for archive in _tree().findall("VariationArchive"):
        vid = archive.attrib["VariationID"]
        if vid in ids:
            locus = archive.find(".//SimpleAllele/Location/SequenceLocation[@Assembly='GRCh38']")
            records.append(
                {
                    "variation_id": vid,
                    "chrom": locus.attrib["Chr"],
                    "start": int(locus.attrib["display_start"]),
                }
            )
    # Give the method-only paper the best breadth so that filtering after the cap would lose evidence.
    breadth = {p: int(role != "only") for group in roles.values() for p, role in group.items()}
    result = clinvar_draft._study_rows(records, links, 2, set(), breadth, roles=roles)
    positions = {r["variation_id"]: (r["chrom"], r["start"]) for r in records}
    expected = {(*positions[v], p) for v, p, role in _expected() if v in ids and role != "only"}
    assert {(r.chrom, r.start, r.pmid) for r in result.rows} == expected
    assert result.unjudged == sum(role is None for v, _, role in _expected() if v in ids)
    excluded = {(v, p) for v, p, role in _expected() if v in ids and role == "only"}
    assert result.method_only == excluded
    assert result.method_only_count == len(excluded)
    capped = clinvar_draft._study_rows(records, links, 1, set(), breadth, roles=roles)
    assert capped.dropped == sum(max(0, sum(role != "only" for role in roles[v].values()) - 1) for v in ids)
    assert {(r.chrom, r.start, r.pmid) for r in capped.rows if (r.chrom, r.start) == positions["43688"]} == {
        pair for pair in expected if pair[:2] == positions["43688"]
    }


@pytest.mark.parametrize("legacy_release", [False, True], ids=["null_digest", "missing_digest"])
def test_legacy_draft_keeps_all_links_unjudged(
    panel_snapshot: Path, tmp_path: Path, legacy_release: bool
) -> None:
    clinvar_build.build_citations(TSV, panel_snapshot)
    if legacy_release:
        path = panel_snapshot / "release.json"
        record = json.loads(path.read_text())
        del record["citations"]["vcv_xml_sha256"]
        path.write_text(json.dumps(record))
    table = panel_snapshot / TABLE
    pl.read_parquet(table).drop("assertion_method").write_parquet(table)
    records = clinvar.select_by_gene(panel_snapshot, _GENES)
    expected = {_expected_study(r, p) for r in records for v, p in _pairs() if v == r["variation_id"]}
    spec = tmp_path / "spec"
    run = _draft(panel_snapshot, spec)
    assert _study_set(spec) == expected
    [warning] = [w for w in run.warnings if "kept unjudged" in w]
    assert f"{len(expected)} citation link(s) kept unjudged" in warning
    assert "table carries no assertion-method roles" in warning
    assert "just-dna-enricher clinvar citations --vcv-xml PATH" in warning and "--download-vcv-xml" in warning


def test_missing_studies_partition_and_laps(panel_snapshot: Path, tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    records = clinvar.select_by_gene(panel_snapshot, _GENES)
    table = panel_snapshot / TABLE
    # Leave one SHOX variation uncited and cap TGFBR2's evidence. All three reasons occur together.
    uncited = next(r for r in records if r["gene"] == "SHOX")
    pl.read_parquet(table).filter(pl.col("variation_id") != uncited["variation_id"]).write_parquet(table)
    dry = _draft(panel_snapshot, spec, cap=0, dry=True)
    assert not (spec / "variants.csv").exists()
    real = _draft(panel_snapshot, spec, cap=0)
    lap2 = _draft(panel_snapshot, spec, cap=0)

    def finding(run: clinvar_draft.ClinVarDraftResult) -> str:
        [warning] = [w for w in run.warnings if "have no studies.csv row" in w]
        return warning

    warning = finding(real)
    assert finding(dry) == finding(lap2) == warning
    assert f"{len(records)} panel variant(s) have no studies.csv row" in warning
    methods = sorted(_label(r) for r in records if r != uncited and r["gene"] != "TGFBR2")
    assert f"every link is method-only: {len(methods)} ({', '.join(methods)})" in warning
    assert f"ClinVar links no PMID: 1 ({_label(uncited)})" in warning
    evidence = next(r for r in records if r["gene"] == "TGFBR2")
    assert f"kept links wrote no row: 1 ({_label(evidence)})" in warning
    assert "variant_without_study" in warning and "per table" not in warning

    deletion = next(r for r in records if r["gene"] == "MYBPC3")
    pmid = next(p for v, p in _pairs() if v == evidence["variation_id"])
    with (spec / "studies.csv").open("w", newline="") as handle:
        out = csv.writer(handle)
        out.writerow(["rsid", "chrom", "start", "ref", "pmid"])
        # The authored spelling parses to the same chromosome and integer in StudyRow.
        out.writerow(["", f"chr{deletion['chrom']}", f"+{deletion['start']}", deletion["ref"], pmid])
        out.writerow(_expected_study(uncited, pmid))
    after = finding(_draft(panel_snapshot, spec, cap=0))
    assert _label(deletion) not in after and _label(uncited) not in after
    assert f"{len(records) - 2} panel variant(s) have no studies.csv row" in after


def test_mixed_roles_report_unjudged_without_rebuild(panel_snapshot: Path, tmp_path: Path) -> None:
    table = panel_snapshot / TABLE
    df = pl.read_parquet(table)
    mask = pl.col("assertion_method") == "never"
    df.with_columns(
        pl.when(mask).then(None).otherwise(pl.col("assertion_method")).alias("assertion_method")
    ).write_parquet(table)
    run = _draft(panel_snapshot, tmp_path / "spec")
    ids = [r["variation_id"] for r in clinvar.select_by_gene(panel_snapshot, _GENES)]
    n = df.filter(mask & pl.col("variation_id").is_in(ids)).height
    [warning] = [w for w in run.warnings if "kept unjudged" in w]
    assert f"{n} citation link(s) kept unjudged" in warning and "--vcv-xml" not in warning
    assert "VCV XML left these citation links without a role" in warning


def test_role_read_failure_is_one_unreadable_table_finding(
    panel_snapshot: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unreadable(reference: Path, variation_ids: list[str]) -> dict[str, dict[str, str | None]]:
        raise clinvar.ClinVarReferenceError("roles unreadable")

    monkeypatch.setattr(clinvar_draft, "assertion_method_for", unreadable, raising=False)
    run = _draft(panel_snapshot, tmp_path / "spec")
    assert len([w for w in run.warnings if "Could not read the ClinVar citations table" in w]) == 1
    assert run.added_for("studies.csv") == 0
    assert all("ClinVar links no PMID" not in w and "kept unjudged" not in w for w in run.warnings)


@pytest.mark.parametrize("malformed", [False, True])
def test_empty_or_unusable_citations_explain_the_study_gap(
    panel_snapshot: Path, tmp_path: Path, malformed: bool
) -> None:
    path = panel_snapshot / TABLE
    records = clinvar.select_by_gene(panel_snapshot, _GENES)
    rows = pl.read_parquet(path)
    # The nine-digit ID is ClinVar's malformed PubMed link for variation 12606 on older snapshots.
    rows = rows.with_columns(pl.lit("168335863").alias("pmid")) if malformed else rows.clear()
    rows.select("variation_id", "pmid").unique().write_parquet(path)
    run = _draft(panel_snapshot, tmp_path / "spec")
    [warning] = [w for w in run.warnings if "have no studies.csv row" in w]
    labels = sorted(_label(r) for r in records)
    reason = "kept links wrote no row" if malformed else "ClinVar links no PMID"
    assert f"{reason}: {len(labels)} ({', '.join(labels)})" in warning
    assert any("the id ClinVar filed under PubMed is not a PMID" in w for w in run.warnings) == malformed
    # the table is on disk in both cases, so neither run may say it is missing
    assert not any("no citations table in the snapshot" in w for w in run.warnings)
    assert any("kept unjudged" in w for w in run.warnings) == malformed
    if malformed:
        [unjudged] = [w for w in run.warnings if "kept unjudged" in w]
        assert run.unjudged_links == len({r["variation_id"] for r in records} & set(rows["variation_id"]))
        assert f"{run.unjudged_links} citation link(s) kept unjudged" in unjudged
        assert "at the role filter, before ranking and the PMID check" in unjudged
        assert "ranked and drafted" not in unjudged
    assert not any("method-only citation link(s)" in w for w in run.warnings)


def test_an_absent_citations_table_names_no_variant_as_uncited(panel_snapshot: Path, tmp_path: Path) -> None:
    """No table on disk is nobody-asked: the draft says the table is missing, and never files every
    variant under "ClinVar links no PMID", which would be a claim about ClinVar read off no file."""
    (panel_snapshot / TABLE).unlink()
    run = _draft(panel_snapshot, tmp_path / "spec")
    assert any("no citations table in the snapshot" in w for w in run.warnings)
    assert not any("have no studies.csv row" in w for w in run.warnings)
    assert run.added_for("studies.csv") == 0


def test_two_alleles_at_one_position_are_named_apart(tmp_path: Path) -> None:
    """ATM 370313 (C>CT) and 3653980 (CT>C) share 11:108256251 (RM520's pair). Both drafted by coordinate,
    neither cited here: the finding names two variants, each with its alleles, never `11:108256251` twice."""
    records = [
        {"variation_id": "370313", "chrom": "11", "start": 108256251, "ref": "C", "alt": "CT", "rsid": None},
        {"variation_id": "3653980", "chrom": "11", "start": 108256251, "ref": "CT", "alt": "C", "rsid": None},
    ]
    held = []
    for record in records:
        cells = {
            "chrom": record["chrom"],
            "start": record["start"],
            "ref": record["ref"],
            "alts": record["alt"],
        }
        partial = clinvar_draft.PartialRow(
            model=clinvar_draft.VariantRow, cells=cells, stubbed=(), match_on=clinvar_draft._MATCH_ON
        )
        held.append((partial, record))
    warnings: list[str] = []
    clinvar_draft._report_missing_studies(tmp_path / "studies.csv", [], held, {}, set(), warnings)
    [warning] = warnings
    assert "ClinVar links no PMID: 2 (11:108256251 C>CT, 11:108256251 CT>C)" in warning


def test_an_xml_release_can_leave_every_selected_link_without_a_role(
    panel_snapshot: Path, tmp_path: Path
) -> None:
    records = clinvar.select_by_gene(panel_snapshot, _GENES)
    selected = {r["variation_id"] for r in records}
    root = _tree()
    for archive in root.findall("VariationArchive"):
        if archive.attrib["VariationID"] in selected:
            root.remove(archive)
    assert root.findall("VariationArchive")
    xml = tmp_path / XML.name
    xml.write_bytes(gzip.compress(ET.tostring(root)))
    clinvar_build.build_citations(TSV, panel_snapshot, vcv_xml=xml)
    spec = tmp_path / "spec"
    run = _draft(panel_snapshot, spec)
    assert _study_set(spec) == {
        _expected_study(r, p) for r in records for v, p in _pairs() if v == r["variation_id"]
    }
    [warning] = [w for w in run.warnings if "kept unjudged" in w]
    assert "VCV XML left these citation links without a role" in warning
    assert "Rebuild" not in warning and "--vcv-xml" not in warning


@pytest.mark.parametrize("provenance", ["{", '{"citations": []}', '{"citations": {"vcv_xml_sha256": []}}'])
def test_unreadable_release_withholds_the_rebuild_advice(
    panel_snapshot: Path, tmp_path: Path, provenance: str
) -> None:
    table = panel_snapshot / TABLE
    pl.read_parquet(table).drop("assertion_method").write_parquet(table)
    (panel_snapshot / "release.json").write_text(provenance)
    run = _draft(panel_snapshot, tmp_path / "spec")
    [warning] = [w for w in run.warnings if "kept unjudged" in w]
    assert "--vcv-xml" not in warning and "VCV XML left these citation links without a role" not in warning
