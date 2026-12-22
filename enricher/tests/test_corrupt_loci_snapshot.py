"""RM505 and RM508: a readable footer does not mean the core answered a coordinate lookup."""

import csv
import shutil
from pathlib import Path
from types import ModuleType

import duckdb
import pytest
from just_dna_enricher import clinvar, resolver
from just_dna_enricher.clinvar_build import build_snapshot
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.enrich.resolution_csv import _write_resolution_csv
from just_dna_enricher.ensembl import RsidAnswer
from just_dna_format.layout import SOURCES_CSV, resolve_sidecar
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow

from enricher.tests.test_clinvar import FIXTURE as CLINVAR_VCF
from enricher.tests.test_split_snapshot_per_alt import SPLIT, _spec


@pytest.fixture
def core(tmp_path: Path) -> Path:
    return shutil.copytree(SPLIT, tmp_path / "Ensembl core")


@pytest.fixture
def snvs(core: Path) -> dict[str, dict]:
    with duckdb.connect() as con:
        rows = con.execute(
            "SELECT id, chrom, start, ref, alt FROM read_parquet(?) WHERE length(ref)=1 AND length(alt)=1",
            [str(core / "data/*.parquet")],
        ).fetchall()
    assert rows
    return {
        rs: {"chrom": chrom, "start": start, "ref": ref, "alts": alt} for rs, chrom, start, ref, alt in rows
    }


def damage(core: Path, *, page_header: bool = False) -> Path:
    parquet = next((core / "data").glob("*.parquet"))
    with duckdb.connect() as con:
        start, size = con.execute(
            "SELECT data_page_offset, total_compressed_size FROM parquet_metadata(?) WHERE path_in_schema='id'",
            [str(parquet)],
        ).fetchone()
    # The split slice's last Snappy copy instruction in the id page, or its Thrift page header.
    offset = start if page_header else start + size - 13
    data = bytearray(parquet.read_bytes())
    data[offset] ^= 0xFF
    parquet.write_bytes(data)
    with duckdb.connect() as con:
        assert con.execute("SELECT num_rows FROM parquet_file_metadata(?)", [str(parquet)]).fetchone()[0] > 0
        with pytest.raises(
            duckdb.Error, match="TProtocolException|don't know what type|decompression failure"
        ):
            con.execute("SELECT id FROM read_parquet(?)", [str(parquet)]).fetchall()
    return parquet


@pytest.mark.parametrize("reverse", [False, True])
def test_reader_names_file_and_repair(core: Path, snvs: dict[str, dict], reverse: bool) -> None:
    file = damage(core)
    locus = next(iter(snvs.values()))
    pos = [(locus["chrom"], locus["start"], locus["ref"], locus["alts"])]
    with pytest.raises(resolver.EnsemblReferenceError) as caught:
        resolver.lookup_loci(core, [] if reverse else list(snvs), pos if reverse else [])
    assert isinstance(caught.value, resolver.EnsemblReferenceUnavailable)
    assert isinstance(caught.value.__cause__, duckdb.InvalidInputException)
    assert "ensembl snapshot could not be read" in str(caught.value)
    assert "Snappy decompression failure" in str(caught.value)
    assert f"Remove {file}, then run `just-dna-enricher cache pull --only ensembl`" in str(caught.value)


def test_nameless_page_header_failure_withholds_the_file(core: Path, snvs: dict[str, dict]) -> None:
    file = damage(core, page_header=True)
    with pytest.raises(resolver.EnsemblReferenceError) as caught:
        resolver.lookup_loci(core, list(snvs), [])
    assert isinstance(caught.value, resolver.EnsemblReferenceUnavailable)
    assert "did not name a file" in str(caught.value)
    assert file.name not in str(caught.value)
    assert "just-dna-enricher cache pull --only ensembl" in str(caught.value)


@pytest.mark.parametrize("reader", [resolver, clinvar])
def test_damaged_footer_is_translated_while_opening_the_view(core: Path, reader: ModuleType) -> None:
    file = next((core / "data").glob("*.parquet"))
    data = file.read_bytes()
    file.write_bytes(data[:-4] + b"XXXX")
    with pytest.raises(FileNotFoundError) as caught:
        reader.lookup_loci(core, [], [])
    expected = (
        resolver.EnsemblReferenceUnavailable if reader is resolver else clinvar.ClinVarReferenceUnavailable
    )
    assert isinstance(caught.value, expected)
    lane = "ensembl" if reader is resolver else "clinvar"
    assert f"Remove {file}, then run `just-dna-enricher cache pull --only {lane}`" in str(caught.value)


def spec_for(tmp_path: Path, snvs: dict[str, dict]) -> Path:
    return _spec(tmp_path, [f"{rs},{lo['ref']}/{lo['ref']},risk,c" for rs, lo in snvs.items()])


def check_warning(caplog: pytest.LogCaptureFixture, file: Path, subjects: set[str]) -> None:
    [warning] = [m for m in caplog.messages if "Snappy decompression failure" in m]
    assert "Ensembl cache could not be asked" in warning
    assert f"Remove {file}, then run `just-dna-enricher cache pull --only ensembl`" in warning
    assert all(key in warning for key in subjects)


@pytest.mark.parametrize("mode", ["best_effort", "strict"])
def test_offline_names_the_unreachable_and_writes_no_negative(
    core: Path,
    snvs: dict[str, dict],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
) -> None:
    spec = spec_for(tmp_path, snvs)
    file = damage(core)
    monkeypatch.setattr(
        "just_dna_enricher.enrich.orchestration.lookup_history",
        lambda *args, **kwargs: pytest.fail("dbSNP history requires a real core miss"),
    )
    if mode == "strict":
        # Could-not-ask stays unresolved, so strict refuses and commits nothing (`@unreachable-not-absent`).
        with pytest.raises(EnrichmentError, match="strict enrichment") as caught:
            enrich(spec, offline=True, ensembl_cache=core, mode=mode)
        assert all(key in str(caught.value) for key in snvs)
        assert not (spec / "resolution.csv").exists()
        check_warning(caplog, file, set(snvs))
        return
    result = enrich(spec, offline=True, ensembl_cache=core, mode=mode)
    assert set(result.unreachable_rsids) == set(snvs)
    assert set(result.unresolved) == set(snvs)
    assert result.unconsulted_rsids == []
    assert result.rows == []
    with (spec / "resolution.csv").open(newline="") as handle:
        assert list(csv.DictReader(handle)) == []
    check_warning(caplog, file, set(snvs))
    assert not any("could not be asked of live Ensembl" in m for m in caplog.messages)


def test_rederive_keeps_the_recorded_csv_bytes(core: Path, snvs: dict[str, dict], tmp_path: Path) -> None:
    spec = spec_for(tmp_path, snvs)
    first = enrich(spec, offline=True, ensembl_cache=core, mint_vrs=False)
    assert {row.rsid for row in first.rows} == set(snvs)
    table = spec / "resolution.csv"
    # A valid older spelling still readable by the current model. Re-serializing loses these bytes.
    original = table.read_bytes().replace(b"\r\n", b"\n").replace(b",cache,", b',"cache",')
    header, *records = original.splitlines(keepends=True)
    original = header + b"".join(reversed(records))
    table.write_bytes(original)
    damage(core)
    # The carried rows keep every subject placed, so even strict has nothing unresolved to refuse.
    result = enrich(spec, offline=True, ensembl_cache=core, rederive=True, mode="strict")
    assert set(result.unreachable_rsids) == set(snvs)
    assert result.rows == first.rows
    assert table.read_bytes() == original


def test_online_asks_the_live_link(
    core: Path, snvs: dict[str, dict], tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    asked: list[str] = []

    class Live:
        def resolve_rsid(self, rsid: str) -> RsidAnswer:
            asked.append(rsid)
            return [snvs[rsid]], "ensembl-rest"

    file = damage(core)
    result = enrich(
        spec_for(tmp_path, snvs),
        ensembl_cache=core,
        resolver=Live(),
        download=False,
        verify_rsids=False,
        verify_ref=False,
        verify_clinsig=False,
        verify_datasets=False,
        use_gnomad=False,
        mint_vrs=False,
    )
    assert sorted(asked) == sorted(snvs)
    assert {(r.rsid, r.chrom, r.start, r.source) for r in result.rows} == {
        (rs, lo["chrom"], lo["start"], "ensembl-rest") for rs, lo in snvs.items()
    }
    assert result.unreachable_rsids == []
    check_warning(caplog, file, set(snvs))


def test_check_only_names_the_unrun_check(
    core: Path, snvs: dict[str, dict], tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(
        tmp_path,
        [
            f"{rs},{lo['chrom']},{lo['start']},{lo['ref']},{lo['ref']}/{lo['ref']},risk,c"
            for rs, lo in snvs.items()
        ],
        header="rsid,chrom,start,ref,genotype,state,conclusion",
    )
    file = damage(core)
    result = enrich(spec, offline=True, ensembl_cache=core, mode="strict")
    assert result.rsid_coordinates.not_checked == "no_reference"
    assert {r.rsid for r in result.rows if r.source == "authored"} == set(snvs)
    [warning] = [m for m in caplog.messages if "Snappy decompression failure" in m]
    assert "the rsID↔coordinate check is recorded as unrun" in warning
    assert f"Remove {file}, then run `just-dna-enricher cache pull --only ensembl`" in warning


def test_vanished_file_pattern_is_never_a_file_to_remove(
    core: Path, snvs: dict[str, dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    connect = resolver._connect

    def vanish(reference: Path) -> duckdb.DuckDBPyConnection:
        con = connect(reference)
        next((core / "data").glob("*.parquet")).unlink()
        return con

    monkeypatch.setattr(resolver, "_connect", vanish)
    with pytest.raises(resolver.EnsemblReferenceError) as caught:
        resolver.lookup_loci(core, list(snvs), [])
    assert isinstance(caught.value, resolver.EnsemblReferenceUnavailable)
    assert isinstance(caught.value.__cause__, duckdb.IOException)
    assert "did not name a file" in str(caught.value)
    assert f"Remove {core}" not in str(caught.value)


def test_strict_refuses_the_core_unreachable_beside_an_unresolved_subject(
    core: Path, snvs: dict[str, dict], tmp_path: Path
) -> None:
    spec = spec_for(tmp_path, snvs)
    covered = next(iter(snvs))
    table = spec / "resolution.csv"
    original = f"variant_key,rsid,source,status\n{covered},{covered},cache,not_found\n".encode()
    table.write_bytes(original)
    damage(core)
    with pytest.raises(EnrichmentError, match=f"strict enrichment: {len(snvs)} variant") as caught:
        enrich(spec, offline=True, ensembl_cache=core, mode="strict")
    # The independently unresolved subject and the ones the unreadable core could not answer refuse alike.
    assert all(key in str(caught.value) for key in snvs)
    assert table.read_bytes() == original


def test_offline_clinvar_places_what_the_broken_core_did_not_answer(
    tmp_path: Path, core: Path, snvs: dict[str, dict]
) -> None:
    cv = tmp_path / "clinvar"
    cv.mkdir()
    with duckdb.connect() as con:
        # No `COPY ... TO ?`: duckdb 1.x binds its destination first, 2.0 in textual order (RM629).
        con.sql(
            "SELECT chrom,start,ref,alt,id AS rsid FROM read_parquet(?)",
            params=[str(core / "data/*.parquet")],
        ).write_parquet(str(cv / "sites.parquet"))
    damage(core)
    result = enrich(
        spec_for(tmp_path, snvs), offline=True, ensembl_cache=core, clinvar_cache=cv, verify_clinsig=False
    )
    assert {(r.rsid, r.source) for r in result.rows} == {(rs, "clinvar") for rs in snvs}
    assert result.unreachable_rsids == []


def test_reverse_backfill_keeps_its_record_on_a_failed_read(
    core: Path, snvs: dict[str, dict], tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(
        tmp_path,
        [
            f"{lo['chrom']},{lo['start']},{lo['ref']},{lo['alts']},{lo['alts']}/{lo['alts']},risk,c"
            for lo in snvs.values()
        ],
        header="chrom,start,ref,alts,genotype,state,conclusion",
    )
    first = enrich(spec, offline=True, ensembl_cache=core)
    assert {r.rsid for r in first.rows} == set(snvs)
    table = spec / "resolution.csv"
    original = table.read_bytes().replace(b"\r\n", b"\n")
    table.write_bytes(original)
    file = damage(core)
    second = enrich(spec, offline=True, ensembl_cache=core, rederive=True)
    assert second.rows == first.rows
    assert table.read_bytes() == original
    check_warning(caplog, file, {r.variant_key for r in first.rows})


def test_legacy_variant_reader_translates_the_same_core_failure(core: Path, snvs: dict[str, dict]) -> None:
    rsid, locus = next(iter(snvs.items()))
    row = VariantRow(rsid=rsid, genotype=f"{locus['ref']}/{locus['ref']}", state="neutral", conclusion="c")
    file = damage(core)
    with pytest.raises(resolver.EnsemblReferenceError) as caught:
        resolver.resolve_variants([row], core)
    assert isinstance(caught.value, resolver.EnsemblReferenceUnavailable)
    assert str(file) in str(caught.value)


def test_rederive_keeps_a_recorded_pair_when_its_comparison_cannot_run(
    core: Path, snvs: dict[str, dict], tmp_path: Path
) -> None:
    spec = _spec(
        tmp_path,
        [
            f"{rs},{lo['chrom']},{lo['start']},{lo['ref']},{lo['ref']}/{lo['ref']},risk,c"
            for rs, lo in snvs.items()
        ],
        header="rsid,chrom,start,ref,genotype,state,conclusion",
    )
    first = enrich(spec, offline=True, ensembl_cache=core)
    assert {row.rsid for row in first.rows if row.source == "cache"} == set(snvs)
    table = spec / "resolution.csv"
    original = table.read_bytes()
    damage(core)
    second = enrich(spec, offline=True, ensembl_cache=core, rederive=True)
    assert second.rsid_coordinates.not_checked == "no_reference"
    assert second.rows == first.rows
    assert table.read_bytes() == original


def test_full_rederive_cannot_expand_an_old_header_at_the_cost_of_a_carried_record(
    core: Path, snvs: dict[str, dict], tmp_path: Path
) -> None:
    # ClinVar can add two loci for one rsID. Its neighbour's recorded bytes, kept
    # because Ensembl failed, have no locus_index cell under this historical header.
    found, kept = sorted(snvs)[:2]
    cv = tmp_path / "clinvar"
    cv.mkdir()
    with duckdb.connect() as con:
        con.sql(
            "SELECT chrom, start + delta AS start, ref, alt, id AS rsid FROM read_parquet(?) "
            "CROSS JOIN (VALUES (0), (100)) offsets(delta) WHERE id=?",
            params=[str(core / "data/*.parquet"), found],
        ).write_parquet(str(cv / "sites.parquet"))
    spec = spec_for(tmp_path, {key: snvs[key] for key in (found, kept)})
    locus = snvs[kept]
    original = (
        "variant_key,rsid,chrom,start,ref,source\n"
        f"{kept},{kept},{locus['chrom']},{locus['start']},{locus['ref']},cache\n"
    ).encode()
    table = spec / "resolution.csv"
    table.write_bytes(original)
    damage(core)
    with pytest.raises(EnrichmentError) as caught:
        enrich(spec, offline=True, ensembl_cache=core, clinvar_cache=cv, verify_clinsig=False, rederive=True)
    assert "Repair the Ensembl core before retrying the full --rederive" in str(caught.value)
    assert "locus_index" in str(caught.value)
    assert table.read_bytes() == original


@pytest.fixture
def clinvar_page(tmp_path: Path) -> tuple[Path, dict[str, dict]]:
    snapshot = build_snapshot(CLINVAR_VCF, tmp_path / "ClinVar snapshot")
    file = min(snapshot.parquet_files)
    with duckdb.connect() as con:
        rows = con.execute(
            "SELECT rsid, chrom, start, ref, alt FROM read_parquet(?) "
            "WHERE rsid IS NOT NULL AND length(ref)=1 AND length(alt)=1 ORDER BY rsid, alt",
            [str(file)],
        ).fetchall()
    assert rows
    return file, {
        rs: {"chrom": chrom, "start": start, "ref": ref, "alts": alt} for rs, chrom, start, ref, alt in rows
    }


def damage_clinvar_page(file: Path) -> None:
    with duckdb.connect() as con:
        start, size = con.execute(
            "SELECT coalesce(dictionary_page_offset, data_page_offset), total_compressed_size "
            "FROM parquet_metadata(?) WHERE path_in_schema='rsid'",
            [str(file)],
        ).fetchone()
    data = bytearray(file.read_bytes())
    # Break the Zstandard frame in the rsID column chunk, leaving the footer intact.
    offset = data.index(bytes.fromhex("28 b5 2f fd"), start, start + size)
    data[offset] ^= 0xFF
    file.write_bytes(data)


@pytest.mark.parametrize("mode", ["best_effort", "strict"])
def test_offline_clinvar_only_failed_read(
    clinvar_page: tuple[Path, dict[str, dict]], tmp_path: Path, caplog: pytest.LogCaptureFixture, mode: str
) -> None:
    file, snvs = clinvar_page
    spec = spec_for(tmp_path, snvs)
    damage_clinvar_page(file)
    table = spec / "resolution.csv"
    if mode == "strict":
        with pytest.raises(EnrichmentError, match="strict enrichment") as caught:
            enrich(spec, offline=True, clinvar_cache=file.parent.parent, mode=mode)
        assert all(rs in str(caught.value) for rs in snvs)
        assert not table.exists()
    else:
        result = enrich(spec, offline=True, clinvar_cache=file.parent.parent, mode=mode)
        with table.open(newline="") as handle:
            assert list(csv.DictReader(handle)) == []
        assert result.rows == []
        assert resolve_sidecar(spec, SOURCES_CSV) is None
        assert set(result.unreachable_rsids) == set(result.unresolved) == set(snvs)
        assert result.unconsulted_rsids == []
    [warning] = [m for m in caplog.messages if "ZSTD Decompression failure" in m]
    assert "ClinVar cache could not be asked for " in warning
    assert ", ".join(sorted(snvs)) in warning
    assert f"Remove {file}, then run `just-dna-enricher cache pull --only clinvar`" in warning
    assert not any("could not be asked of live Ensembl" in m for m in caplog.messages)


@pytest.mark.parametrize("reverse", [False, True], ids=["rsid", "coordinate"])
def test_clinvar_only_rederive_preserves_recorded_bytes(
    clinvar_page: tuple[Path, dict[str, dict]],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    reverse: bool,
) -> None:
    file, snvs = clinvar_page
    spec = (
        _spec(
            tmp_path,
            [
                f"{lo['chrom']},{lo['start']},{lo['ref']},{lo['alts']},{lo['alts']}/{lo['alts']},risk,c"
                for lo in snvs.values()
            ],
            header="chrom,start,ref,alts,genotype,state,conclusion",
        )
        if reverse
        else spec_for(tmp_path, snvs)
    )
    first = enrich(spec, offline=True, clinvar_cache=file.parent.parent, mint_vrs=False)
    assert {(row.rsid, row.source) for row in first.rows} == {(rs, "clinvar") for rs in snvs}
    table = spec / "resolution.csv"
    original = table.read_bytes().replace(b",clinvar,", b',"clinvar",').replace(b"\r\n", b"\n")
    table.write_bytes(original)
    damage_clinvar_page(file)
    second = enrich(spec, offline=True, clinvar_cache=file.parent.parent, rederive=True, mode="strict")
    assert second.rows == first.rows
    assert table.read_bytes() == original
    assert set(second.unreachable_rsids) == (set() if reverse else set(snvs))
    [warning] = [m for m in caplog.messages if "ZSTD Decompression failure" in m]
    assert all(row.variant_key in warning for row in first.rows)


@pytest.mark.parametrize(
    ("lane", "repair"),
    [("cache", "Repair the Ensembl core"), ("clinvar", "Repair the ClinVar snapshot")],
)
def test_the_header_refusal_names_the_lane_whose_read_failed(tmp_path: Path, lane: str, repair: str) -> None:
    kept = ResolutionRow(variant_key="rs1", rsid="rs1", chrom="1", start=100, ref="A", source=lane)
    table = tmp_path / "resolution.csv"
    original = b"variant_key,rsid,chrom,start,ref,source\nrs1,rs1,1,100,A," + lane.encode() + b"\n"
    table.write_bytes(original)
    fresh = ResolutionRow(
        variant_key="rs2", rsid="rs2", chrom="1", start=200, ref="C", source=lane, locus_index=1
    )
    with pytest.raises(EnrichmentError) as caught:
        _write_resolution_csv(
            [kept, fresh], table, recorded=[kept], preserve={id(kept)}, unavailable_lane=lane
        )
    assert f"{repair} before retrying the full --rederive" in str(caught.value)
    assert ("Repair the Ensembl core" in str(caught.value)) == (lane == "cache")
    assert ("Repair the ClinVar snapshot" in str(caught.value)) == (lane == "clinvar")
    assert "locus_index" in str(caught.value)
    assert table.read_bytes() == original
