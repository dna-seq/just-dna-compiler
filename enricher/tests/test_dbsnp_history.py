"""RM501: answers from verbatim dbSNP 157 records, through the builder and offline enrichment."""

import bz2
import dataclasses
import hashlib
import json
import logging
import os
from pathlib import Path

import duckdb
import httpx
import polars as pl
import pytest
from just_dna_compiler.compiler import (
    compile_module,
    content_signature,
    load_csv_rows,
    reverse_module,
    validate_spec,
)
from just_dna_compiler.compiler.allele_checks import _stale_reading
from just_dna_compiler.compiler.manifest import sources_in_use
from just_dna_compiler.compiler.resolution_step import unplaced_refusal
from just_dna_compiler.resolution import _answer_label
from just_dna_enricher import dbsnp_history, dbsnp_history_build
from just_dna_enricher.caches import LANES_BY_NAME, RebuildRequest, lane_status, prepare_lane, rebuild_lane
from just_dna_enricher.cli import app
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.enrich import enrich
from just_dna_enricher.ensembl import RsidAnswer
from just_dna_enricher.eutils import EutilsClient, EutilsError
from just_dna_enricher.identifiers import check_rsids, classify_rsid
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import require_sources_file
from just_dna_enricher.locations import (
    DBSNP_HISTORY_CACHE_VAR,
    default_dbsnp_history_cache_dir,
    resolve_dbsnp_history_reference,
)
from just_dna_enricher.lookup import lookup_variant
from just_dna_format.integrity import sha256_file
from just_dna_format.resolution import ResolutionRow
from just_dna_format.snapshot import read_release
from just_dna_format.spec import VariantRow
from just_dna_format.verification import read_verification
from just_dna_format.vrs import REFSEQ_GRCh38
from typer.testing import CliRunner

from enricher.tests.test_a_position_rsid_is_narrowed_by_the_genotype import _snapshot, _spec
from enricher.tests.test_answer_store import _SUMMARIES
from enricher.tests.test_enrich_takes_clients import _Bases, _online

SAMPLE = Path(__file__).resolve().parents[2] / "assets/tests/dbsnp_history"


def records(kind: str) -> dict[str, dict]:
    rows = (json.loads(line) for line in (SAMPLE / f"refsnp-{kind}.json").read_bytes().splitlines())
    return {"rs" + row["refsnp_id"]: row for row in rows}


def targets(rsid: str) -> list[str]:
    return ["rs" + t for t in records("merged")[rsid]["merged_snapshot_data"]["merged_into"]]


@pytest.fixture
def history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Recorded clients use no credential, including in pytest diagnostics.
    monkeypatch.setenv("NCBI_API_KEY", "")
    out = tmp_path / "history"
    result = rebuild_lane(LANES_BY_NAME["dbsnp_history"], RebuildRequest(out, source=SAMPLE))
    assert result.built, result.detail
    monkeypatch.setenv("JUST_DNA_DBSNP_HISTORY_CACHE", str(out))
    return out


def test_builder(history: Path) -> None:
    release = read_release(history)
    assert release is not None
    assert release.source_sha256 == {p.name: sha256_file(p) for p in SAMPLE.glob("*.json")}
    assert release.source_release == str(
        max(
            int(r["last_update_build_id"])
            for kind in ("merged", "unsupported")
            for r in records(kind).values()
        )
    )
    merged = pl.read_parquet(history / "data/merged.parquet")
    edges = {(f"rs{rs}", f"rs{target}" if target else None) for rs, target in merged.iter_rows()}
    expected = set()
    for rs in records("merged"):
        leaves = targets(rs)
        while any(t in records("merged") for t in leaves):
            leaves = [leaf for t in leaves for leaf in (targets(t) if t in records("merged") else [t])]
        expected.update((rs, t) for t in leaves or [None])
    assert edges == expected
    alleles = pl.read_parquet(history / "data/unsupported.parquet")
    actual = set(alleles.iter_rows())
    # Use the primary GRCh38 accessions across the slice, including new historical alleles.
    chromosomes = REFSEQ_GRCh38
    expected = set()
    for rs, record in records("unsupported").items():
        groups = {}
        for a in record["unsupported_snapshot_data"]["alleles_from_previous_support"]:
            if a["seq_id"] in chromosomes and a["inserted_sequence"] != a["deleted_sequence"]:
                key = chromosomes[a["seq_id"]], a["position"] + 1, a["deleted_sequence"]
                groups.setdefault(key, set()).add(a["inserted_sequence"])
        expected.update((int(rs[2:]), *k, ",".join(sorted(v))) for k, v in groups.items())
        if not groups:
            expected.add((int(rs[2:]), None, None, None, None))
    assert actual == expected


def spec_for(root: Path, *rsids: str, genotype: str = "A/C") -> Path:
    return _spec(root, "rsid,genotype,state,conclusion", [f"{rs},{genotype},risk,c" for rs in rsids])


def sources(spec: Path) -> dict[str, str | None]:
    return {
        r.source: r.dataset for r in require_sources_file(spec, error=ValueError) if r.layer == "resolution"
    }


@pytest.fixture
def merged_rsid_case(tmp_path: Path) -> tuple[Path, Path, str, str]:
    old = "rs869312410"
    [target] = targets(old)
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", target)])
    return spec_for(tmp_path, old), snap, old, target


def test_cli_dbsnp_history_cache_places_merge(
    history: Path,
    merged_rsid_case: tuple[Path, Path, str, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec, snap, old, target = merged_rsid_case
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv(DBSNP_HISTORY_CACHE_VAR, str(empty))
    run = CliRunner().invoke(
        app,
        [
            "enrich",
            str(spec),
            "--offline",
            "--ensembl-cache",
            str(snap),
            "--dbsnp-history-cache",
            str(history),
        ],
    )
    assert run.exit_code == 0, run.output
    [row], errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    assert (row.rsid, row.rsid_current, row.rsid_status, row.status) == (old, target, "merged", "resolved")
    assert row.dbsnp_history_release == read_release(history).dataset


def test_empty_dbsnp_history_cache_keeps_recorded_merge(
    history: Path,
    merged_rsid_case: tuple[Path, Path, str, str],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    spec, snap, old, target = merged_rsid_case
    empty = tmp_path / "empty"
    empty.mkdir()
    with caplog.at_level(logging.INFO, logger=dbsnp_history.logger.name):
        fresh = enrich(spec, offline=True, ensembl_cache=snap, dbsnp_history_cache=empty, write=False)
    assert fresh.rows == []
    assert "would have asked dbsnp_history" in caplog.text

    [recorded] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (recorded.rsid_current, recorded.dbsnp_history_release) == (target, read_release(history).dataset)
    table = spec / "resolution.csv"
    before = table.read_bytes()
    result = enrich(spec, offline=True, ensembl_cache=snap, dbsnp_history_cache=empty, rederive=True)
    assert set(result.unreachable_rsids) == {old}
    assert result.rows == [recorded]
    assert table.read_bytes() == before


@pytest.mark.parametrize("use_cache_base", [False, True], ids=["environment", "cache-base"])
def test_none_dbsnp_history_cache_reads_ladder(
    history: Path,
    merged_rsid_case: tuple[Path, Path, str, str],
    monkeypatch: pytest.MonkeyPatch,
    use_cache_base: bool,
) -> None:
    spec, snap, old, target = merged_rsid_case
    if use_cache_base:
        monkeypatch.setenv(DBSNP_HISTORY_CACHE_VAR, "")
        dest = default_dbsnp_history_cache_dir()
        dest.parent.mkdir(exist_ok=True)
        history.rename(dest)
    [row] = enrich(spec, offline=True, ensembl_cache=snap, dbsnp_history_cache=None).rows
    assert (row.rsid, row.rsid_current, row.rsid_status, row.status) == (old, target, "merged", "resolved")


@pytest.mark.parametrize("old", ["rs869312410", "rs193645"])
def test_merge_at_final_targets_locus(history: Path, tmp_path: Path, old: str) -> None:
    [target] = targets(old)
    if target in records("merged"):
        [target] = targets(target)
    site = ("X", 101398784, "C")
    snapshot_rows = [(*site, alt, target) for alt in "AGT"]
    snap = _snapshot(tmp_path / "ens", snapshot_rows)
    spec = spec_for(tmp_path, old, genotype="C/T")
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (row.rsid, row.rsid_current, row.status, row.rsid_status) == (old, target, "resolved", "merged")
    assert (row.chrom, row.start, row.ref) == site
    assert set(row.alts.split(",")) == {r[3] for r in snapshot_rows}
    assert set(sources(spec)) == {"ensembl", "dbsnp"}
    assert sources(spec)["dbsnp"] == read_release(history).dataset
    (spec / "studies.csv").write_text(f"rsid,pmid\n{old},9545397\n")
    built = compile_module(spec, tmp_path / "built")
    assert built.success, built.errors
    assert all("source(s) no table in this module uses" not in warning for warning in built.warnings)
    assert set(pl.read_parquet(tmp_path / "built/weights.parquet")["rsid"]) == {old}
    reverse_module(tmp_path / "built", tmp_path / "reversed")
    second = compile_module(tmp_path / "reversed", tmp_path / "second")
    assert second.success, second.errors
    assert second.manifest.artifact.digest == built.manifest.artifact.digest


def test_ambiguous_keeps_a_recorded_target(history: Path, tmp_path: Path) -> None:
    old = "rs5779359"
    low, high = sorted(targets(old), key=lambda t: int(t[2:]))
    rows = [("1", 100, "C", "A", high), ("2", 200, "C", "A", low)]
    spec = spec_for(tmp_path, old)
    both = _snapshot(tmp_path / "both", rows)
    [first] = enrich(spec, offline=True, ensembl_cache=both).rows
    assert (first.status, first.rsid, first.rsid_current, first.chrom) == ("ambiguous", old, low, "2")
    assert set(first.rsid_alternates.split(",")) == {low, high}
    refused = compile_module(spec, tmp_path / "strict", strict=True)
    assert any("keep the authored rsID" in e and "rsid_current" in e for e in refused.errors)
    earlier = spec_for(tmp_path / "prior", old)
    enrich(earlier, offline=True, ensembl_cache=_snapshot(tmp_path / "one", rows[:1]))
    [again] = enrich(earlier, offline=True, ensembl_cache=both, rederive=True).rows
    assert (again.status, again.rsid_status, again.rsid_current, again.chrom) == (
        "ambiguous",
        "merged",
        high,
        "1",
    )


def test_archived_placement_warns_in_both_compiles(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    rs = "rs2152382691"
    spec = spec_for(tmp_path, rs)
    (spec / "studies.csv").write_text(f"rsid,pmid\n{rs},9545397\n")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (row.chrom, row.start, row.ref, row.alts, row.rsid_status) == (
        "6",
        56464724,
        "C",
        "A",
        "withdrawn",
    )
    assert "dbSNP classifies as unsupported" in caplog.text
    assert sources(spec) == {"dbsnp": read_release(history).dataset}
    for strict in (False, True):
        result = compile_module(spec, tmp_path / str(strict), strict=strict)
        assert result.success, result.errors
        assert any(rs in w and "archived dbSNP placement" in w for w in result.warnings)


@pytest.mark.parametrize("rs", ["rs3056478", "rs962", "rs3044362", "rs332"])
def test_history_misses(history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, rs: str) -> None:
    spec = spec_for(tmp_path, rs)
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (row.status, row.start) == ("not_found", None)
    assert any(
        "dbSNP history:" in msg
        and rs in msg
        and {
            "rs3056478": "unsupported record has no GRCh38 chromosome ALT",
            "rs962": "unsupported record has no GRCh38 chromosome ALT",
            "rs3044362": "merge record names no final target",
            "rs332": "no final merge target has a placement in the Ensembl snapshot",
        }[rs]
        in msg
        for msg in caplog.messages
    )
    assert "dbsnp" not in sources(spec)
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    [miss] = [e for e in strict.errors if "unresolved genomic positions" in e]
    assert "dbSNP history was read" in miss
    assert "Re-derive with the dbSNP history snapshot" not in miss


def test_absent_history_is_reported_once(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    spec = spec_for(tmp_path, "rs3044362", "rs332")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    with caplog.at_level(logging.INFO):
        rows = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert {(r.status, r.source, r.start) for r in rows} == {("not_found", "cache", None)}
    [currency] = [
        r for r in read_verification(spec / "verification.json").records if r.check == "rsid_currency"
    ]
    assert currency.detail == "the live dbSNP currency check requires a connection"
    assert "the live dbSNP currency check requires a connection" in caplog.text
    assert sum("would have asked dbsnp_history" in m for m in caplog.messages) == 1
    assert "dbsnp" not in sources(spec)
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    assert any("Re-derive with the dbSNP history snapshot" in error for error in strict.errors)


def test_depth_bound_refuses_before_replacing_a_good_build(
    history: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("just_dna_enricher.dbsnp_history_build.MAX_MERGE_EDGES", 1)
    before = {p: p.read_bytes() for p in history.rglob("*") if p.is_file()}
    result = rebuild_lane(LANES_BY_NAME["dbsnp_history"], RebuildRequest(history, source=SAMPLE))
    assert result.built is False and "cycle or chain longer than" in result.detail
    assert before == {p: p.read_bytes() for p in history.rglob("*") if p.is_file()}


def test_unanchored_unsupported_indel_withholds(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, "rs16636")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    result = enrich(spec, offline=True, ensembl_cache=snap)
    assert result.rows == []
    assert set(result.unanchored_rsids) == {"rs16636"}
    assert "unsupported indel needs a reference anchor" in caplog.text


def test_broken_history_is_not_an_empty_answer(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (history / "data/merged.parquet").write_bytes(b"truncated")
    spec = spec_for(tmp_path, "rs869312410")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    result = enrich(spec, offline=True, ensembl_cache=snap)
    assert result.rows == []
    assert any("could not read dbSNP history for" in msg and "rs869312410" in msg for msg in caplog.messages)
    assert set(result.unreachable_rsids) == {"rs869312410"}


def test_ensembl_hit_credits_placement_and_history(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, "rs2152382691")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", "rs2152382691")])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (row.rsid_status, row.authority) == ("withdrawn", "ensembl")
    assert sources(spec) == {"dbsnp": read_release(history).dataset, "ensembl": row.source_release}


def test_a_merge_target_must_host_the_authored_genotype(history: Path, tmp_path: Path) -> None:
    old = "rs5779359"
    low, high = sorted(targets(old), key=lambda t: int(t[2:]))
    spec = spec_for(tmp_path, old)
    snap = _snapshot(tmp_path / "ens", [("1", 100, "G", "T", low), ("2", 200, "C", "A", high)])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (row.rsid_current, row.status, row.chrom) == (high, "resolved", "2")


def test_history_checks_the_release_before_using_it(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    release = read_release(history)
    (history / "release.json").write_text(
        release.model_copy(update={"source_release": "156"}).model_dump_json()
    )
    spec = spec_for(tmp_path, "rs869312410")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "requires dbSNP build 157" in caplog.text


def test_a_cycle_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    # Close an observed edge in the graph. The real JSON fixtures contain no cycle.
    origin = "rs869312410"
    [destination] = targets(origin)
    left, right = int(origin[2:]), int(destination[2:])
    monkeypatch.setattr(dbsnp_history_build, "MAX_MERGE_EDGES", 4)
    with duckdb.connect() as con:
        con.execute("CREATE TABLE edges(rs BIGINT, target BIGINT)")
        con.executemany("INSERT INTO edges VALUES (?, ?)", [(left, right), (right, left)])
        with pytest.raises(ValueError, match="merge cycle or chain longer than"):
            dbsnp_history_build._collapse(con)


@pytest.mark.parametrize("member", ["data/merged.parquet", "data/unsupported.parquet", "release.json"])
def test_a_snapshot_missing_a_member_is_occupied_and_keeps_recorded_placements(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, member: str
) -> None:
    # Review round 2, N1: a build killed between its members leaves a place that holds no snapshot.
    # Status says occupied and prepare pulls over it, never unreadable; enrichment cannot read it, so a
    # miss is could-not-ask and a re-derivation keeps the recorded placement instead of erasing it (S181).
    old = "rs869312410"
    spec = spec_for(tmp_path, old)
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", targets(old)[0])])
    [recorded] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert (recorded.status, recorded.chrom, recorded.start) == ("resolved", "X", 101398784)
    (history / member).unlink()
    lane = LANES_BY_NAME["dbsnp_history"]
    assert resolve_dbsnp_history_reference() is None
    [status] = lane_status([lane])
    assert status.state == "occupied" and status.unreadable_reason is None
    asked: list[str] = []
    pulling = dataclasses.replace(lane, terms=None, ensure=lambda **_: asked.append("ensure") or history)
    outcome = prepare_lane(pulling, RebuildRequest(out_dir=tmp_path / "out"))
    assert asked == ["ensure"] and outcome.route == "pulled"
    caplog.clear()
    result = enrich(spec, offline=True, ensembl_cache=snap, rederive=True)
    assert set(result.unreachable_rsids) == {old}
    assert any(
        "could not read dbSNP history for" in m and old in m and "incomplete" in m for m in caplog.messages
    )
    [kept] = [
        r for r in load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")[0] if r.rsid == old
    ]
    assert (kept.status, kept.chrom, kept.start) == ("resolved", "X", 101398784)


def test_an_unreadable_member_is_still_an_inspection_failure(history: Path) -> None:
    member = history / "data/merged.parquet"
    member.chmod(0)
    try:
        if os.access(member, os.R_OK):
            pytest.skip("this account reads a mode-0 file (root, or a filesystem with no modes)")
        with pytest.raises(LaneInspectionError):
            resolve_dbsnp_history_reference()
        [status] = lane_status([LANES_BY_NAME["dbsnp_history"]])
        assert status.state == "unreadable"
    finally:
        member.chmod(0o644)


def test_archive_refusals_identify_the_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["dbsnp_history"]
    inputs = tmp_path / "input"
    inputs.mkdir()

    def refusal(source: Path) -> str:
        result = rebuild_lane(lane, RebuildRequest(tmp_path / "out", source=source))
        assert result.built is False
        return result.detail

    assert "lacks the refsnp-merged.json archive" in refusal(inputs)
    assert "expected the merged archive beside the unsupported archive" in refusal(
        SAMPLE / "refsnp-unsupported.json"
    )
    part = inputs / "refsnp-merged.json"
    part.touch()
    assert "contains no dbSNP records" in refusal(inputs)
    part.write_bytes((SAMPLE / part.name).read_bytes()[:16])
    assert f"{part}, record 1" in refusal(inputs)
    monkeypatch.setattr(dbsnp_history_build, "DBSNP_HISTORY_BUILD", 158)
    assert "records reach build 157" in refusal(SAMPLE)


def test_an_unstated_or_changing_history_release_cannot_place_a_row(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, "rs869312410")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    release = read_release(history)
    reads = iter([None, release, None])
    monkeypatch.setattr(dbsnp_history, "inspected_release", lambda path: next(reads))
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "lacks a readable release label" in caplog.text
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "changed during the lookup" in caplog.text


def test_merged_provenance_on_both_laps(history: Path, tmp_path: Path) -> None:
    old = "rs5779359"
    low, high = targets(old)
    snap = _snapshot(tmp_path / "ens", [("1", 100, "C", "A", high), ("2", 200, "C", "A", low)])
    label = "ensembl-variation-2026_07_13-vep116.0"
    (snap / "release.json").write_text(json.dumps({"dataset": label}))
    spec = spec_for(tmp_path, old)
    # Both keys stated (RM652): reverse writes the build back, so an unstated one would warn on lap 1
    # only, and the laps are compared for the merge's provenance, not for the yaml's wording.
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text() + "genome_build: GRCh38\nspecies: 9606\n")
    (spec / "studies.csv").write_text(f"rsid,pmid\n{old},9545397\n")
    enrich(spec, offline=True, ensembl_cache=snap)
    laps = []
    remedies = []
    for index in range(2):
        rows, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
        assert not errors
        strict = compile_module(spec, tmp_path / "strict", strict=True)
        built = compile_module(spec, tmp_path / f"built{index}")
        assert built.success, built.errors
        laps.append((sources_in_use(rows, {}), built.warnings, strict.errors))
        assert sources(spec) == {"ensembl": label, "dbsnp": read_release(history).dataset}
        remedies.extend((_stale_reading(rows), _answer_label(old, rows, recorded=True)))
        if index == 0:
            spec = reverse_module(tmp_path / "built0", tmp_path / "reversed")
    assert laps[0] == laps[1]
    for remedy in remedies:
        assert label in remedy and read_release(history).dataset not in remedy
    used, warnings, errors = laps[0]
    assert used == set(sources(spec))
    assert all("source(s) no table in this module uses" not in w for w in warnings)
    assert any("keep the authored rsID" in e and "verified target in rsid_current" in e for e in errors)


@pytest.mark.parametrize(
    ("table", "header", "subject"),
    [
        ("pharm_variants.csv", "rsid,gene,drug,conclusion", "{rs},SLCO1B1,simvastatin,c"),
        ("haplotypes.csv", "rsid,gene,haplotype_name,allele", "{rs},CYP2C19,*2,A"),
        (
            "heteroplasmy.csv",
            "rsid,gene,reference_sequence,measure_min,measure_max,conclusion",
            "{rs},MT-TL1,NC_012920.1,0,1,c",
        ),
        ("studies.csv", "rsid,pmid,proxy_rsid", "rs868923658,9545397,{rs}"),
    ],
)
@pytest.mark.parametrize("strict", [False, True])
def test_withdrawn_subject_tables(
    history: Path, tmp_path: Path, table: str, header: str, subject: str, strict: bool
) -> None:
    rs = "rs2152382691"
    spec = _spec(tmp_path, header, [subject.format(rs=rs)], table=table)
    if table == "studies.csv":
        (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs868923658,A/C,risk,c\n")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    rows = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert {r.rsid for r in rows if r.rsid_status == "withdrawn"} == {rs}
    checked = validate_spec(spec, strict=strict)
    built = compile_module(spec, tmp_path / "built", strict=strict)
    assert checked.errors == built.errors
    assert [w for w in checked.warnings if "dbSNP retracted" in w] == [
        w for w in built.warnings if "dbSNP retracted" in w
    ]
    assert any(rs in w and "dbSNP retracted" in w for w in checked.warnings)


def test_absent_from_both_archives(history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    old = "rs869312410"
    [current] = targets(old)
    assert current not in records("merged") | records("unsupported")
    spec = spec_for(tmp_path, current, "rs3044362")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", old)])
    enrich(spec, offline=True, ensembl_cache=snap)
    assert any(
        "absent from both dbSNP history archives" in msg and current in msg and "rs3044362" not in msg
        for msg in caplog.messages
    )


def test_large_strict_miss_list_is_bounded() -> None:
    rsids = [f"rs{i}" for i in range(1, 5001)]
    variants = [VariantRow(rsid=rs, genotype="A/C", state="risk", conclusion="c") for rs in rsids]
    table = {rs: [ResolutionRow(variant_key=rs, rsid=rs, status="not_found", source="cache")] for rs in rsids}
    [message] = unplaced_refusal(variants, table)
    assert f"{len(variants)} variant(s)" in message
    assert f"{len(table)} rsID(s)" in message and len(message) < 650


def test_large_history_lists_are_bounded(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # Scale the real targetless record into a batch, retaining its null target.
    archive = history / "data/merged.parquet"
    targetless = pl.read_parquet(archive).filter(pl.col("target").is_null()).head(1)
    assert targetless.height
    ids = list(range(3_000_000_000, 3_000_005_000))
    targetless.join(pl.DataFrame({"id": ids}), how="cross").select(
        pl.col("id").alias("rs"), "target"
    ).write_parquet(archive)
    prior = {f"rs{i}": None for i in ids}
    for broken in (False, True):
        if broken:
            archive.write_bytes(b"truncated")
        dbsnp_history.lookup_history(tmp_path, prior, None, lambda *_: None, lambda *_: False)
        [message] = [msg for msg in caplog.messages if "dbSNP history" in msg]
        assert f"{len(prior)} rsID(s)" in message and len(message) < 1500
        assert min(prior) in message
        caplog.clear()


@pytest.fixture
def archive_payloads(monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    """Compressed real inputs standing in for the full files and their build pins."""
    payloads = {
        kind: bz2.compress((SAMPLE / f"refsnp-{kind}.json").read_bytes())
        for kind in ("merged", "unsupported")
    }
    pins = {
        kind: (hashlib.md5(data).hexdigest(), "sha256:" + hashlib.sha256(data).hexdigest())
        for kind, data in payloads.items()
    }
    monkeypatch.setattr(dbsnp_history_build, "_ARCHIVE_DIGESTS", pins)
    return payloads


@pytest.mark.parametrize("changed", ["merged", "unsupported"])
def test_release_metadata_precedes_bulk_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, archive_payloads: dict[str, bytes], changed: str
) -> None:
    calls: list[str] = []

    def fetch(request: httpx.Request) -> httpx.Response:
        path = Path(request.url.path)
        assert path.parent.as_posix() == "/snp/latest_release/JSON"
        calls.append(path.name)
        if not path.name.endswith(".md5"):
            pytest.fail("bulk archive requested before the metadata established the build")
        kind = path.name.split("-")[1].split(".")[0]
        data = archive_payloads[kind]
        token = hashlib.md5(data + b"changed" if kind == changed else data).hexdigest()
        return httpx.Response(200, text=f"{token}  {path.stem}\n")

    with httpx.Client(transport=httpx.MockTransport(fetch)) as client, pytest.raises(ValueError) as refusal:
        monkeypatch.setattr(httpx, "stream", client.stream)
        dbsnp_history_build.build_snapshot(tmp_path / "out")
    assert "archive checksum does not match dbSNP build" in str(refusal.value)
    assert f"refsnp-{changed}.json.bz2.md5" in calls


@pytest.mark.parametrize("changed_in_transit", [False, True])
def test_download_checks_the_bytes_promised_by_the_metadata(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    archive_payloads: dict[str, bytes],
    changed_in_transit: bool,
) -> None:
    calls: list[str] = []

    def fetch(request: httpx.Request) -> httpx.Response:
        path = Path(request.url.path)
        assert path.parent.as_posix() == "/snp/latest_release/JSON"
        calls.append(path.name)
        kind = path.name.split("-")[1].split(".")[0]
        if path.suffix == ".md5":
            return httpx.Response(
                200, text=f"{hashlib.md5(archive_payloads[kind]).hexdigest()}  {path.stem}\n"
            )
        return httpx.Response(
            200, content=archive_payloads[kind] + (b"changed" if changed_in_transit else b"")
        )

    with httpx.Client(transport=httpx.MockTransport(fetch)) as client:
        monkeypatch.setattr(httpx, "stream", client.stream)
        out = tmp_path / "out"
        if changed_in_transit:
            with pytest.raises(ValueError) as refusal:
                dbsnp_history_build.build_snapshot(out)
            assert "archive bytes do not match dbSNP build" in str(refusal.value)
            assert read_release(out) is None
        else:
            dbsnp_history_build.build_snapshot(out)
            assert read_release(out).source_sha256 == {
                f"refsnp-{k}.json.bz2": "sha256:" + hashlib.sha256(data).hexdigest()
                for k, data in archive_payloads.items()
            }
    assert set(calls[:2]) == {f"refsnp-{k}.json.bz2.md5" for k in archive_payloads}


def test_pre_round_placed_merge_keeps_its_known_provenance(history: Path) -> None:
    old = "rs869312410"
    [target] = targets(old)
    history_label = read_release(history).dataset
    # Before round 2 the merge's release was the only one the row recorded.
    row = ResolutionRow(
        variant_key=old,
        rsid=old,
        rsid_current=target,
        rsid_status="merged",
        source="cache",
        authority="dbsnp",
        source_release=history_label,
        chrom="X",
        start=101398784,
        ref="C",
        alts="T",
    )
    assert row.placed_at_merge_target
    assert row.authority == "ensembl" and row.source_release is None
    assert row.dbsnp_history_release == history_label
    assert sources_in_use([row], {}) == {"dbsnp", "ensembl"}
    assert ResolutionRow.model_validate(row.model_dump()) == row


_ESUMMARY = json.loads((SAMPLE.parents[1] / "dbsnp_esummary_unsupported_payload.json").read_text())["result"]
_UNSUPPORTED = "rs2152382691"


class _RecordedSnp(EutilsClient):
    def esummary(self, db: str, ids: list[str]) -> dict[str, dict]:
        assert db == "snp"
        return {uid: _ESUMMARY[uid] for uid in ids}


class _LivePlacement:
    def resolve_rsid(self, rsid: str) -> RsidAnswer:
        assert rsid == _UNSUPPORTED
        return [{"chrom": "6", "start": 56464724, "ref": "C", "alts": "A"}], "ensembl-rest"


def test_served_without_placement_reads_unsupported_membership(history: Path) -> None:
    status = classify_rsid(_UNSUPPORTED, _ESUMMARY[_UNSUPPORTED[2:]])
    assert status.state == "withdrawn"
    assert "dbSNP classifies as unsupported" in str(status)
    assert read_release(history).dataset in str(status)


@pytest.mark.parametrize("installed", [False, True], ids=["no-lane", "not-listed"])
def test_served_without_placement_keeps_both_readings(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, installed: bool
) -> None:
    if installed:
        table = history / "data/unsupported.parquet"
        pl.read_parquet(table).filter(pl.col("rs") != int(_UNSUPPORTED[2:])).write_parquet(table)
    else:
        monkeypatch.setenv(DBSNP_HISTORY_CACHE_VAR, str(tmp_path / "missing"))
    status = classify_rsid(_UNSUPPORTED, _ESUMMARY[_UNSUPPORTED[2:]])
    assert status.state == "live"
    assert status.warning.code == "rsid_served_without_placement"
    assert "current but placed on no GRCh38 contig" in status.warning
    if installed:
        assert "does not list this rsID" in status.warning
        assert read_release(history).dataset in status.warning
        assert "unsupported after that release" in status.warning
        assert "cache pull" not in status.warning
    else:
        assert "no readable dbsnp_history lane" in status.warning
        assert "cache pull --only dbsnp_history" in status.warning


def test_placed_and_absent_keep_their_esummary_states(history: Path) -> None:
    old = json.loads((SAMPLE.parents[1] / "dbsnp_esummary_payload.json").read_text())["result"]
    placed = classify_rsid("rs334", _ESUMMARY["334"])
    absent = classify_rsid("rs11273140", old["11273140"])
    assert (placed.state, absent.state) == ("live", "absent")
    assert placed.warning is absent.warning is None


def test_offline_lookup_reads_history_currency(history: Path) -> None:
    hint = lookup_variant(rsid=_UNSUPPORTED, offline=True)
    assert hint.rsid_status is not None and hint.rsid_status.state == "withdrawn"
    assert hint.snapshots["dbsnp_history"] == str(history) and "dbsnp_history" in hint.checked
    assert all("nothing was looked up offline" not in f.message for f in hint.findings)
    assert any(
        "dbSNP classifies as unsupported" in f.message and read_release(history).dataset in f.message
        for f in hint.findings
    )
    assert any(
        "offline: live dbSNP currency and frequencies were not checked" in f.message for f in hint.findings
    )


def test_lookup_reports_both_when_eutils_and_history_disagree(
    history: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def placed(self: EutilsClient, db: str, ids: list[str]) -> dict[str, dict]:
        return {uid: {**_ESUMMARY[uid], "chrpos": "6:56464724"} for uid in ids}

    monkeypatch.setattr(_RecordedSnp, "esummary", placed)
    hint = lookup_variant(
        rsid=_UNSUPPORTED, clients=LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    )
    assert hint.rsid_status.state == "live"
    assert any(
        "eutils reports" in f.message
        and "dbsnp_history" in f.message
        and "live" in f.message
        and "dbSNP classifies as unsupported" in f.message
        and read_release(history).dataset in f.message
        for f in hint.findings
    )


def test_lookup_reports_live_status_and_historical_merge(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = "rs869312410"
    [target] = targets(old)
    uid = old.removeprefix("rs")
    monkeypatch.setitem(_ESUMMARY, uid, {**_ESUMMARY["334"], "uid": uid, "snp_id": int(uid)})
    client = _RecordedSnp()
    snap = _snapshot(tmp_path / "ens", [("11", 5227002, "T", "A", old)])
    hint = lookup_variant(
        rsid=old, ensembl_cache=snap, dbsnp_history_cache=history, clients=LookupClients(eutils=client)
    )
    [expected] = check_rsids([old], client=client, dbsnp_history_cache=history)
    assert hint.rsid_status is not None
    assert hint.rsid_status.state == expected.state == "live"
    assert any(
        "eutils reports" in f.message and "dbsnp_history reports" in f.message and target in f.message
        for f in hint.findings
    )


def test_a_live_ensembl_hit_supplies_the_online_placement(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(DBSNP_HISTORY_CACHE_VAR, str(tmp_path / "missing"))
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    options = {"ensembl_cache": snap, "dbsnp_history_cache": history, "verify_rsids": True}
    _online(spec, tmp_path, offline=True, **options)
    table = spec / "resolution.csv"
    [offline] = load_csv_rows(table, ResolutionRow, table.name)[0]
    assert (offline.rsid_status, offline.source_release) == ("withdrawn", read_release(history).dataset)
    table.unlink()
    clients = LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    _online(spec, tmp_path, clients=clients, sequences=_Bases("C"), **options)
    [online] = load_csv_rows(table, ResolutionRow, table.name)[0]
    assert online.rsid_status == offline.rsid_status
    assert (online.source, online.authority) == ("ensembl-rest", "ensembl")


@pytest.mark.parametrize("rsid", ["rs869312410", "rs5779359", "rs3044362"])
def test_offline_lookup_merge_targets(history: Path, rsid: str) -> None:
    hint = lookup_variant(rsid=rsid, offline=True)
    assert hint.rsid_status is not None and hint.rsid_status.state == "merged"
    final = targets(rsid)
    assert hint.rsid_status.current == (final[0] if len(final) == 1 else None)
    assert all(t in str(hint.rsid_status) for t in final)
    assert read_release(history).dataset in str(hint.rsid_status)


def test_unreadable_lane_keeps_the_served_answer(history: Path, caplog: pytest.LogCaptureFixture) -> None:
    (history / "data/unsupported.parquet").write_bytes(b"truncated")
    status = classify_rsid(_UNSUPPORTED, _ESUMMARY[_UNSUPPORTED[2:]])
    assert "Currency check could not read dbSNP history" in caplog.text
    assert status.state == "live" and status.warning.code == "rsid_served_without_placement"
    assert "no readable dbsnp_history lane" in status.warning


def test_lookup_surfaces_the_placement_warning(tmp_path: Path) -> None:
    hint = lookup_variant(
        rsid=_UNSUPPORTED, clients=LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    )
    assert hint.rsid_status.state == "live"
    assert any(
        f.level == "warning"
        and f.message is hint.rsid_status.warning
        and "current but placed on no GRCh38 contig" in f.message
        for f in hint.findings
    )


def test_enrich_records_placement_warning_as_a_finding(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    clients = LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    result = _online(spec, tmp_path, clients=clients, verify_rsids=True, sequences=_Bases("C"))
    assert {r.rsid for r in result.rows if r.rsid_status == "live"} == {_UNSUPPORTED}
    assert {s.rsid: s.warning.code for s in result.rsid_warnings} == {
        _UNSUPPORTED: "rsid_served_without_placement"
    }
    assert "rsid_served_without_placement:" in caplog.text
    assert "rsID(s): rs2152382691" in caplog.text
    [currency] = [
        r for r in read_verification(spec / "verification.json").records if r.check == "rsid_currency"
    ]
    assert currency.findings == currency.subjects == len({r.rsid for r in result.rows})


def test_history_answer_survives_eutils_outage(history: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def unavailable(self: EutilsClient, db: str, ids: list[str]) -> dict[str, dict]:
        raise EutilsError("test outage")

    monkeypatch.setattr(_RecordedSnp, "esummary", unavailable)
    hint = lookup_variant(
        rsid=_UNSUPPORTED, clients=LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    )
    assert hint.rsid_status.state == "withdrawn"
    assert any("eutils could not be asked" in f.message for f in hint.findings)
    assert hint.rsid_status.warning.code == "rsid_retracted_but_placed"
    assert check_rsids([_UNSUPPORTED], client=_RecordedSnp())[0].state == hint.rsid_status.state


def test_online_enrich_batches_all_ids_for_history_comparison(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _spec(
        tmp_path, "rsid,genotype,state,conclusion", [f"{_UNSUPPORTED},A/C,risk,c", "rs334,A/T,risk,c"]
    )
    snap = _snapshot(tmp_path / "ens", [("11", 5227002, "T", "A", "rs334")])
    reads: list[tuple[str, ...]] = []
    lookup = dbsnp_history._lookup

    def watched(data: Path, ids: list[str], filename: str) -> list[tuple]:
        reads.append(tuple(ids))
        return lookup(data, ids, filename)

    monkeypatch.setattr(dbsnp_history, "_lookup", watched)
    clients = LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    _online(spec, tmp_path, ensembl_cache=snap, clients=clients, verify_rsids=True, sequences=_Bases("C"))
    assert reads and all(set(batch) == {_UNSUPPORTED, "rs334"} for batch in reads)


def test_online_lookup_reads_the_explicit_history_snapshot(
    history: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(DBSNP_HISTORY_CACHE_VAR, str(tmp_path / "missing"))
    clients = LookupClients(ensembl=_LivePlacement(), eutils=_RecordedSnp())
    hint = lookup_variant(rsid=_UNSUPPORTED, dbsnp_history_cache=history, clients=clients)
    assert (hint.rsid_status.state, hint.rsid_status.source_release) == (
        "withdrawn",
        read_release(history).dataset,
    )


def test_unsupported_membership_survives_an_empty_historical_placement(history: Path, tmp_path: Path) -> None:
    rsid = "rs3056478"
    spec = spec_for(tmp_path, rsid)
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    status = lookup_variant(rsid=rsid, offline=True).rsid_status
    assert (row.status, row.start) == ("not_found", None)
    assert row.rsid_status == status.state == "withdrawn"
    assert row.dbsnp_history_release == status.source_release == read_release(history).dataset


class _EnsemblMiss:
    def resolve_rsid(self, rsid: str) -> RsidAnswer:
        return [], "ensembl-rest"


class _SnpOutage(EutilsClient):
    def esummary(self, db: str, ids: list[str]) -> dict[str, dict]:
        raise EutilsError("test outage")


@pytest.mark.parametrize("kind", ["merged", "unsupported"])
def test_partial_summary_uses_the_same_history_as_an_outage(history: Path, kind: str) -> None:
    bad = next(iter(records(kind)))
    good = _SUMMARIES["snp"]["uids"][0]
    uid = bad.removeprefix("rs")

    def serve(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"result": {"uids": [good, uid], good: _SUMMARIES["snp"][good], uid: {"snp_id": {}}}}
        )

    with httpx.Client(transport=httpx.MockTransport(serve)) as http:
        client = EutilsClient(_client=http)
        mixed = check_rsids([f"rs{good}", bad], client=client, dbsnp_history_cache=history)
        [alone] = check_rsids([bad], client=client, dbsnp_history_cache=history)
    assert alone.live_asked is False
    assert [status for status in mixed if status.rsid == bad] == [alone]
    assert {s.rsid for s in mixed if s.live_asked is True} == {f"rs{good}"}


class _NeverAsked(EutilsClient):
    def esummary(self, db: str, ids: list[str]) -> dict[str, dict]:
        pytest.fail("offline asked eutils")


def _withdrawal(root: Path, history: Path) -> tuple[Path, ResolutionRow]:
    spec = spec_for(root, _UNSUPPORTED)
    miss = _snapshot(root / "miss", [("X", 101398784, "C", "A", "rs868923658")])
    [withdrawn] = _online(spec, root, offline=True, ensembl_cache=miss, dbsnp_history_cache=history).rows
    assert (withdrawn.rsid_status, withdrawn.source_release) == ("withdrawn", read_release(history).dataset)
    return spec, withdrawn


@pytest.mark.parametrize("offline", [True, False], ids=["offline", "online"])
@pytest.mark.parametrize("places", [True, False], ids=["placed", "miss"])
@pytest.mark.parametrize("up", [True, False], ids=["up", "down"])
def test_one_history_row(tmp_path: Path, history: Path, offline: bool, places: bool, up: bool) -> None:
    _, expected = _withdrawal(tmp_path / "baseline", history)
    snapshot_id = _UNSUPPORTED if places else "rs868923658"
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", snapshot_id)])
    spec = spec_for(tmp_path, _UNSUPPORTED)
    (spec / "studies.csv").write_text(f"rsid,pmid\n{_UNSUPPORTED},9545397\n")
    eutils = _NeverAsked() if offline else (_RecordedSnp() if up else _SnpOutage())
    clients = LookupClients(ensembl=_EnsemblMiss(), eutils=eutils)
    options = {"offline": offline, "ensembl_cache": snap, "dbsnp_history_cache": history, "clients": clients}
    result = _online(spec, tmp_path, verify_rsids=True, **options)
    [row] = result.rows
    if places:
        assert (row.source, row.authority, row.rsid_status) == ("cache", "ensembl", "withdrawn")
        assert row.fetched_at and row.dbsnp_history_release == read_release(history).dataset
    else:
        assert row == expected
    [finding] = result.rsid_warnings
    assert finding.warning.code == "rsid_retracted_but_placed"
    checked = validate_spec(spec)
    assert not checked.errors and checked.warnings.count(finding.warning) == 1
    hint = lookup_variant(rsid=_UNSUPPORTED, **options)
    assert hint.rsid_status.state == expected.rsid_status
    assert hint.rsid_status.source_release == expected.dbsnp_history_release
    if places:
        assert [f.message for f in hint.findings if f.column == "rsid" and f.message == finding.warning] == [
            finding.warning
        ]
        assert hint.rsid_status.warning == finding.warning


@pytest.mark.parametrize("installed", [False, True], ids=["absent", "present"])
def test_rederive_withdrawal_during_outage(
    tmp_path: Path, history: Path, installed: bool, caplog: pytest.LogCaptureFixture
) -> None:
    spec, expected = _withdrawal(tmp_path, history)
    table = spec / "resolution.csv"
    before = table.read_bytes()
    if not installed:
        before = before.replace(b",cache,", b',"cache",').replace(b"\r\n", b"\n")
        table.write_bytes(before)
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", _UNSUPPORTED)])
    caplog.clear()
    result = _online(
        spec,
        tmp_path,
        verify_rsids=True,
        rederive=True,
        ensembl_cache=snap,
        dbsnp_history_cache=history if installed else tmp_path / "missing",
        clients=LookupClients(eutils=_SnpOutage()),
    )
    if installed:
        [row] = result.rows
        assert (row.rsid_status, row.authority) == ("withdrawn", "ensembl")
    else:
        assert result.rows == [expected]
        assert table.read_bytes() == before
    carried = [m for m in caplog.messages if "kept the recorded rows" in m]
    assert any(_UNSUPPORTED in m for m in carried) is not installed
    hint = lookup_variant(
        rsid=_UNSUPPORTED,
        ensembl_cache=snap,
        clients=LookupClients(eutils=_SnpOutage()),
        dbsnp_history_cache=history if installed else tmp_path / "missing",
    )
    # A lookup receives no recorded table. Only the re-derivation has that additional input.
    assert (hint.rsid_status.state if hint.rsid_status else None) == ("withdrawn" if installed else None)


@pytest.mark.parametrize(
    "offline,up,placed",
    [(True, True, False), (False, False, False), (False, True, False), (False, True, True)],
)
def test_lane_miss_preserves_placement_and_withholds_unknown_currency(
    tmp_path: Path, history: Path, offline: bool, up: bool, placed: bool, caplog: pytest.LogCaptureFixture
) -> None:
    table = history / "data/unsupported.parquet"
    pl.read_parquet(table).filter(pl.col("rs") != int(_UNSUPPORTED[2:])).write_parquet(table)
    rsid = "rs334" if placed else _UNSUPPORTED
    site = ("11", 5227002, "T", "A") if placed else ("6", 56464724, "C", "A")
    snap = _snapshot(tmp_path / "ens", [(*site, rsid)])
    spec = spec_for(tmp_path, rsid, genotype="/".join(sorted(site[2:])))
    clients = LookupClients(eutils=_NeverAsked() if offline else (_RecordedSnp() if up else _SnpOutage()))
    options = {"offline": offline, "ensembl_cache": snap, "dbsnp_history_cache": history, "clients": clients}
    result = _online(spec, tmp_path, verify_rsids=True, **options)
    [row] = result.rows
    assert (row.chrom, row.start, row.ref, row.alts) == site
    assert row.rsid_status == ("live" if up and not offline else None)
    hint = lookup_variant(rsid=rsid, **options)
    assert (hint.rsid_status.state if hint.rsid_status else None) == row.rsid_status
    if not up:
        [currency] = [
            r for r in read_verification(spec / "verification.json").records if r.check == "rsid_currency"
        ]
        assert "dbSNP could not be asked about 1 rsID(s)" in currency.detail
        assert "recording only answered rsID verdicts" in caplog.text
        assert any("eutils could not be asked" in f.message for f in hint.findings)
    if up and not offline and not placed:
        assert hint.rsid_status.warning == result.rsid_warnings[0].warning
        assert "does not list this rsID" in hint.rsid_status.warning


@pytest.mark.parametrize("spdi", [True, False], ids=["spdi", "coordinate-only"])
def test_live_placement_supersedes_older_unsupported_record(
    tmp_path: Path, history: Path, monkeypatch: pytest.MonkeyPatch, spdi: bool
) -> None:
    # Put the recorded placed id in the historical fixture to model re-support after that release.
    table = history / "data/unsupported.parquet"
    pl.read_parquet(table).filter(pl.col("rs") == int(_UNSUPPORTED[2:])).with_columns(
        pl.lit(334).alias("rs")
    ).write_parquet(table)
    if not spdi:
        monkeypatch.setitem(_ESUMMARY["334"], "spdi", "")
    spec = spec_for(tmp_path, "rs334", genotype="A/A")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "T", "A", "rs334")])
    clients = LookupClients(eutils=_RecordedSnp())
    options = {"ensembl_cache": snap, "dbsnp_history_cache": history, "clients": clients}
    [offline] = _online(spec, tmp_path, offline=True, verify_rsids=True, **options).rows
    offline_hint = lookup_variant(rsid="rs334", offline=True, **options)
    assert offline.rsid_status == offline_hint.rsid_status.state == "withdrawn"
    assert offline.authority == "ensembl" and offline.fetched_at
    [prior] = _online(
        spec,
        tmp_path,
        offline=True,
        rederive=True,
        ensembl_cache=snap,
        dbsnp_history_cache=tmp_path / "missing",
    ).rows
    assert prior == offline
    result = _online(spec, tmp_path, verify_rsids=True, rederive=True, mode="strict", **options)
    chrom, start = _ESUMMARY["334"]["chrpos"].split(":")
    assert {(r.rsid_status, r.chrom, r.start, r.authority) for r in result.rows} == {
        ("live", chrom, int(start), "dbsnp")
    }
    if not spdi:
        assert {(r.ref, r.alts) for r in result.rows} == {(None, None)}
    [finding] = result.rsid_warnings
    hint = lookup_variant(rsid="rs334", **options)
    assert hint.rsid_status.state == finding.state == "live"
    assert hint.rsid_status.warning == finding.warning
    assert finding.warning.code == "rsid_currency_disagrees"
    assert "eutils reports" in finding.warning and "dbsnp_history reports" in finding.warning
    assert read_release(history).dataset in finding.warning
    assert "offline" in finding.warning
    # A live answer names no dbSNP build, so the licence row may not carry the lane's release.
    assert sources(spec) == {"dbsnp": None}


def test_recorded_withdrawal_accepts_a_new_live_placement_without_the_lane(
    tmp_path: Path, history: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(tmp_path / "ens", [("6", 56464725, "C", "A", _UNSUPPORTED)])
    first = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    assert [s.warning.code for s in first.rsid_warnings] == ["rsid_retracted_but_placed"]
    uid = _UNSUPPORTED.removeprefix("rs")
    placed = dict(_ESUMMARY["334"], snp_id=int(uid), uid=uid)
    monkeypatch.setitem(_ESUMMARY, uid, placed)
    second = _online(
        spec,
        tmp_path,
        rederive=True,
        verify_rsids=True,
        ensembl_cache=snap,
        dbsnp_history_cache=tmp_path / "missing",
        clients=LookupClients(eutils=_RecordedSnp()),
    )
    chrom, start = placed["chrpos"].split(":")
    assert {(r.rsid_status, r.chrom, r.start, r.authority) for r in second.rows} == {
        ("live", chrom, int(start), "dbsnp")
    }
    assert all(s.warning.code != "rsid_retracted_but_placed" for s in second.rsid_warnings)


def test_meta_only_withdrawal_is_reported_in_best_effort(tmp_path: Path, history: Path) -> None:
    spec = spec_for(tmp_path, "rs334", genotype="A/T")
    (spec / "meta.csv").write_text(f"members,tier\nvariants[variant_key={_UNSUPPORTED}],B\n")
    snap = _snapshot(tmp_path / "ens", [("11", 5227002, "T", "A", "rs334")])
    result = _online(
        spec, tmp_path, verify_rsids=True, ensembl_cache=snap, clients=LookupClients(eutils=_RecordedSnp())
    )
    assert {r.rsid for r in result.rows} == {"rs334"}
    assert {(s.rsid, s.state) for s in result.stale_rsids} == {(_UNSUPPORTED, "withdrawn")}


@pytest.mark.parametrize("offline", [True, False], ids=["offline", "online-served-unplaced"])
def test_rederive_keeps_a_withdrawal_nothing_this_run_decides(
    tmp_path: Path, history: Path, offline: bool, caplog: pytest.LogCaptureFixture
) -> None:
    """No lane read, and dbSNP either not asked (offline) or serving the id without a placement: neither
    decides the id, so a recorded withdrawal is kept exactly rather than replaced by Ensembl's placement
    (`@rederive-never-shortens`; 0.12 review round 1, O1's QC)."""
    spec, expected = _withdrawal(tmp_path, history)
    table = spec / "resolution.csv"
    before = table.read_bytes()
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", _UNSUPPORTED)])
    caplog.clear()
    result = _online(
        spec,
        tmp_path,
        offline=offline,
        verify_rsids=True,
        rederive=True,
        ensembl_cache=snap,
        dbsnp_history_cache=tmp_path / "missing",
        clients=LookupClients(eutils=_NeverAsked() if offline else _RecordedSnp()),
    )
    assert result.rows == [expected]
    assert table.read_bytes() == before
    carried = [m for m in caplog.messages if "kept the recorded rows" in m and _UNSUPPORTED in m]
    assert carried and all("cache pull --only dbsnp_history" in m for m in carried)


def test_a_live_record_placing_nothing_on_the_primary_assembly_keeps_ensembls_placement(
    tmp_path: Path, history: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """dbSNP answers `live` for an id the lane lists unsupported, but its only SPDI sits off the GRCh38
    primary assembly: the verdict stands, and Ensembl's placement is not discarded for a placement this
    tier cannot read (`@answered-is-not-absent`)."""
    table = history / "data/unsupported.parquet"
    pl.read_parquet(table).filter(pl.col("rs") == int(_UNSUPPORTED[2:])).with_columns(
        pl.lit(334).alias("rs")
    ).write_parquet(table)
    record = dict(_ESUMMARY["334"])
    record["spdi"] = "NT_187633.1:100:T:A"
    record["chrpos"] = "NT_187633.1:101"
    monkeypatch.setitem(_ESUMMARY, "334", record)
    spec = spec_for(tmp_path, "rs334", genotype="A/T")
    site = ("11", 5227002, "T", "A")
    snap = _snapshot(tmp_path / "ens", [(*site, "rs334")])
    result = _online(
        spec,
        tmp_path,
        verify_rsids=True,
        ensembl_cache=snap,
        dbsnp_history_cache=history,
        clients=LookupClients(eutils=_RecordedSnp()),
    )
    [row] = result.rows
    assert (row.chrom, row.start, row.ref, row.alts) == site
    assert row.status == "resolved" and row.rsid_status == "live"
    assert {w.warning.code for w in result.rsid_warnings} == {"rsid_currency_disagrees"}


@pytest.fixture(params=["dbsnp", "cache"], ids=["primary", "off-primary"])
def resupported_source(request: pytest.FixtureRequest, history: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    table = history / "data/unsupported.parquet"
    pl.read_parquet(table).filter(pl.col("rs") == int(_UNSUPPORTED[2:])).with_columns(
        pl.lit(334).alias("rs")
    ).write_parquet(table)
    if request.param == "cache":
        monkeypatch.setitem(_ESUMMARY["334"], "spdi", "NT_187633.1:100:T:A")
        monkeypatch.setitem(_ESUMMARY["334"], "chrpos", "NT_187633.1:101")
    return request.param


@pytest.mark.parametrize("rederive", [False, True], ids=["merge", "rederive"])
@pytest.mark.parametrize("lap", ["up", "outage", "offline", "verify-off"])
def test_recorded_resupport_on_the_next_lap(
    tmp_path: Path,
    history: Path,
    resupported_source: str,
    rederive: bool,
    lap: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    spec = spec_for(tmp_path, "rs334", genotype="A/A")
    (spec / "studies.csv").write_text("rsid,pmid\nrs334,9545397\n")
    snapshot_site = ("6", 56464724)
    snap = _snapshot(tmp_path / "ens", [(*snapshot_site, "T", "A", "rs334")])
    options = {"ensembl_cache": snap, "dbsnp_history_cache": history}
    first = _online(
        spec,
        tmp_path,
        verify_rsids=True,
        rederive=True,
        clients=LookupClients(eutils=_RecordedSnp()),
        **options,
    )
    chrom, pos = _ESUMMARY["334"]["chrpos"].split(":")
    expected_site = (chrom, int(pos)) if resupported_source == "dbsnp" else snapshot_site
    assert {(r.rsid, r.rsid_status, r.source, r.chrom, r.start) for r in first.rows} == {
        ("rs334", "live", resupported_source, *expected_site)
    }
    assert not validate_spec(spec).errors
    built = compile_module(spec, tmp_path / "first")
    assert built.success, built.errors
    recorded = {tuple(row.model_dump().items()) for row in first.rows}
    licences = sources(spec)
    table = spec / "resolution.csv"
    original = table.read_bytes().replace(b",live,", b',"live",')
    table.write_bytes(original)
    caplog.clear()
    client = {"up": _RecordedSnp, "outage": _SnpOutage}.get(lap, _NeverAsked)()
    second = _online(
        spec,
        tmp_path,
        rederive=rederive,
        offline=lap == "offline",
        verify_rsids=lap != "verify-off",
        clients=LookupClients(eutils=client),
        **options,
    )
    for row in [*first.rows, *second.rows]:
        assert (row.rsid_status, row.source, row.chrom, row.start) != ("withdrawn", "dbsnp", chrom, int(pos))
    assert {tuple(row.model_dump().items()) for row in second.rows} == recorded
    assert sources(spec) == licences
    assert not validate_spec(spec).errors
    built = compile_module(spec, tmp_path / "second")
    assert built.success, built.errors
    if lap != "up":
        assert table.read_bytes() == original
    if rederive and lap != "up":
        carried = [m for m in caplog.messages if "kept the recorded rows" in m and "rs334" in m]
        if lap == "outage":
            assert any("re-run when the link answers" in m for m in carried)
        else:
            assert any("re-run online with rsID verification enabled" in m for m in carried)


@pytest.mark.parametrize("rederive", [False, True], ids=["merge", "rederive"])
def test_live_confirmation_of_withdrawal_replaces_the_recorded_placement(
    tmp_path: Path, history: Path, resupported_source: str, rederive: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = spec_for(tmp_path, "rs334", genotype="A/A")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "T", "A", "rs334")])
    options = {
        "ensembl_cache": snap,
        "dbsnp_history_cache": history,
        "verify_rsids": True,
        "clients": LookupClients(eutils=_RecordedSnp()),
    }
    first = _online(spec, tmp_path, rederive=True, **options)
    assert {(r.rsid_status, r.source) for r in first.rows} == {("live", resupported_source)}
    monkeypatch.setitem(_ESUMMARY["334"], "chrpos", "")
    monkeypatch.setitem(_ESUMMARY["334"], "spdi", "")
    baseline = spec_for(tmp_path / "baseline", "rs334", genotype="A/A")
    expected = _online(baseline, tmp_path, **options)
    assert {r.rsid_status for r in expected.rows} == {"withdrawn"}
    [observed] = _online(spec, tmp_path, rederive=rederive, **options).rows
    [baseline_row] = expected.rows
    assert observed.fetched_at and baseline_row.fetched_at
    assert observed.model_dump(exclude={"fetched_at"}) == baseline_row.model_dump(exclude={"fetched_at"})


@pytest.mark.parametrize("offline", [True, False], ids=["fresh-offline", "online-unplaced"])
def test_ensembl_placement_and_currency_reach_both_compile_modes(
    tmp_path: Path, history: Path, offline: bool, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    (spec / "studies.csv").write_text(f"rsid,pmid\n{_UNSUPPORTED},9545397\n")
    site = ("6", 56464725, "C", "A")
    snap = _snapshot(tmp_path / "ens", [(*site, _UNSUPPORTED), ("11", 5227002, "T", "A", "rs334")])
    options = {"ensembl_cache": snap, "clients": LookupClients(eutils=_RecordedSnp())}
    result = _online(spec, tmp_path, offline=offline, verify_rsids=True, mode="strict", **options)
    [row] = result.rows
    assert (row.chrom, row.start, row.ref, row.alts) == site
    assert (row.rsid_status, row.authority) == ("withdrawn", "ensembl")
    [status] = result.rsid_warnings
    warning = status.warning
    assert warning.code == "rsid_retracted_but_placed"
    assert _UNSUPPORTED in warning and "compile used Ensembl's placement" in warning
    assert row.fetched_at and row.fetched_at[:10] in warning
    assert read_release(history).dataset in warning
    assert sum("rsid_retracted_but_placed:" in m for m in caplog.messages) == 1
    assert result.stale_rsids == []
    for strict in (False, True):
        checked = validate_spec(spec, strict=strict)
        compiled = compile_module(spec, tmp_path / str(strict), strict=strict)
        assert compiled.success and checked.valid, compiled.errors
        assert compiled.warnings.count(warning) == checked.warnings.count(warning) == 1
    hint = lookup_variant(rsid=_UNSUPPORTED, offline=offline, **options)
    assert hint.rsid_status.warning == warning
    assert hint.rsid_status.warning.code == warning.code
    assert [f.message for f in hint.findings if f.column == "rsid" and f.level == "warning"] == [warning]
    classified = classify_rsid(_UNSUPPORTED, _ESUMMARY[_UNSUPPORTED[2:]], placed=True)
    assert classified.warning == warning and str(classified) == warning
    reversed_spec = reverse_module(tmp_path / "True", tmp_path / "reversed")
    second = compile_module(reversed_spec, tmp_path / "second", strict=True, resolve_with_ensembl=True)
    assert second.success, second.errors
    assert second.warnings.count(warning) == 1
    assert second.warnings_summary[warning.code] == compiled.warnings_summary[warning.code]
    assert content_signature(spec) == content_signature(reversed_spec)
    assert (
        second.manifest.compilation.resolution_signature == compiled.manifest.compilation.resolution_signature
    )
    assert second.manifest.artifact.digest == compiled.manifest.artifact.digest


@pytest.mark.parametrize("keep_lane", [False, True])
def test_offline_replays_the_recorded_date_once(
    tmp_path: Path, history: Path, caplog: pytest.LogCaptureFixture, keep_lane: bool
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(tmp_path / "ens", [("6", 56464725, "C", "A", _UNSUPPORTED)])
    first = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    [finding] = first.rsid_warnings
    stamp = records("unsupported")[_UNSUPPORTED]["create_date"]
    table = spec / "resolution.csv"
    [row] = first.rows
    assert row.fetched_at is not None
    table.write_text(table.read_text().replace(row.fetched_at, stamp))
    caplog.clear()
    replay = _online(
        spec, tmp_path, offline=True, dbsnp_history_cache=history if keep_lane else tmp_path / "missing"
    )
    [status] = replay.rsid_warnings
    assert status.warning == finding.warning.replace(row.fetched_at[:10], stamp[:10])
    assert sum("rsid_retracted_but_placed:" in m for m in caplog.messages) == 1
    assert validate_spec(spec).warnings.count(status.warning) == 1
    rederived = _online(
        spec,
        tmp_path,
        offline=True,
        rederive=True,
        ensembl_cache=snap,
        dbsnp_history_cache=history if keep_lane else tmp_path / "missing",
    )
    assert rederived.rows == replay.rows
    assert [s.warning for s in rederived.rsid_warnings] == [status.warning]


@pytest.mark.parametrize("keep_coordinate", [False, True], ids=["replace-rsid", "rekey-to-coordinate"])
def test_removing_the_authored_rsid_ends_the_reminder(
    tmp_path: Path, history: Path, keep_coordinate: bool
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(
        tmp_path / "ens", [("6", 56464725, "C", "A", _UNSUPPORTED), ("11", 5227002, "T", "A", "rs334")]
    )
    first = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    [row] = first.rows
    [status] = first.rsid_warnings
    if keep_coordinate:
        (spec / "variants.csv").write_text(
            f"chrom,start,ref,genotype,state,conclusion\n{row.chrom},{row.start},{row.ref},A/C,risk,c\n"
        )
    else:
        (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs334,A/T,risk,c\n")
    assert status.warning not in validate_spec(spec).warnings
    result = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    assert result.rsid_warnings == []
    assert all(r.rsid_status != "withdrawn" for r in result.rows)
    online = _online(
        spec, tmp_path, verify_rsids=True, ensembl_cache=snap, clients=LookupClients(eutils=_RecordedSnp())
    )
    assert online.rsid_warnings == []


def test_offline_without_lane_or_record_withholds_currency(tmp_path: Path) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    (spec / "studies.csv").write_text(f"rsid,pmid\n{_UNSUPPORTED},9545397\n")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", _UNSUPPORTED)])
    result = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    [row] = result.rows
    assert row.rsid_status is None and result.rsid_warnings == []
    compiled = compile_module(spec, tmp_path / "out")
    assert compiled.success and "rsid_retracted_but_placed" not in compiled.warnings_summary


@pytest.mark.parametrize("rederive", [True, False])
def test_recorded_ensembl_placement_survives_unknown_currency(
    tmp_path: Path, history: Path, rederive: bool
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(tmp_path / "ens", [("6", 56464725, "C", "A", _UNSUPPORTED)])
    first = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    before = (spec / "resolution.csv").read_bytes()
    checked = _online(
        spec,
        tmp_path,
        verify_rsids=True,
        rederive=rederive,
        ensembl_cache=snap,
        dbsnp_history_cache=tmp_path / "missing",
        clients=LookupClients(eutils=_RecordedSnp()),
    )
    assert checked.rows == first.rows and (spec / "resolution.csv").read_bytes() == before
    assert [s.warning.code for s in checked.rsid_warnings] == ["rsid_retracted_but_placed"]


def test_offline_rederive_with_only_history_keeps_recorded_ensembl_coordinate(
    tmp_path: Path, history: Path
) -> None:
    spec = spec_for(tmp_path, _UNSUPPORTED)
    snap = _snapshot(tmp_path / "ens", [("6", 56464725, "C", "A", _UNSUPPORTED)])
    first = _online(spec, tmp_path, offline=True, ensembl_cache=snap)
    before = (spec / "resolution.csv").read_bytes()
    second = _online(spec, tmp_path, offline=True, rederive=True)
    assert second.rows == first.rows and (spec / "resolution.csv").read_bytes() == before
    assert second.rsid_warnings == first.rsid_warnings
