"""RM501: answers from verbatim dbSNP 157 records, through the builder and offline enrichment."""

import json
import logging
from pathlib import Path

import duckdb
import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher import dbsnp_history, dbsnp_history_build
from just_dna_enricher.caches import LANES_BY_NAME, RebuildRequest, rebuild_lane
from just_dna_enricher.enrich import enrich
from just_dna_enricher.licensing import require_sources_file
from just_dna_format.integrity import sha256_file
from just_dna_format.snapshot import read_release
from just_dna_format.verification import read_verification

from enricher.tests.test_a_position_rsid_is_narrowed_by_the_genotype import _snapshot, _spec

SAMPLE = Path(__file__).resolve().parents[2] / "assets/tests/dbsnp_history"


def records(kind: str) -> dict[str, dict]:
    rows = (json.loads(line) for line in (SAMPLE / f"refsnp-{kind}.json").read_bytes().splitlines())
    return {"rs" + row["refsnp_id"]: row for row in rows}


def targets(rsid: str) -> list[str]:
    return ["rs" + t for t in records("merged")[rsid]["merged_snapshot_data"]["merged_into"]]


@pytest.fixture
def history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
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
    # Only these primary accessions occur among the slice's historical alleles on GRCh38.
    chromosomes = {"NC_000001.11": "1", "NC_000006.12": "6", "NC_000008.11": "8", "NC_000017.11": "17"}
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


def test_unsupported_placement_refuses_both_compiles(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    rs = "rs2152382691"
    spec = spec_for(tmp_path, rs)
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
        assert not result.success and any(f"dbSNP has WITHDRAWN {rs}" in e for e in result.errors)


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
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "unsupported indel needs a reference anchor" in caplog.text


def test_broken_history_is_not_an_empty_answer(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (history / "data/merged.parquet").write_bytes(b"truncated")
    spec = spec_for(tmp_path, "rs869312410")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "could not read dbSNP history" in caplog.text


def test_existing_ensembl_placement_wins(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = spec_for(tmp_path, "rs2152382691")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "C", "A", "rs2152382691")])
    [row] = enrich(spec, offline=True, ensembl_cache=snap).rows
    assert row.rsid_status is None and set(sources(spec)) == {"ensembl"}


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


def test_one_missing_history_table_withholds_the_answer(
    history: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    missing = history / "data/unsupported.parquet"
    missing.unlink()
    spec = spec_for(tmp_path, "rs869312410")
    snap = _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")])
    assert enrich(spec, offline=True, ensembl_cache=snap).rows == []
    assert "required history file is missing" in caplog.text and str(missing) in caplog.text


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
