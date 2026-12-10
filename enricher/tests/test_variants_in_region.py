"""RM489 reads an inclusive window of the local Ensembl lane in the caller's per-ALT spelling."""

from __future__ import annotations

import shutil
from pathlib import Path

import duckdb
import polars as pl
import pytest
from just_dna_enricher import resolver
from just_dna_format.alleles import trim_allele

from enricher.tests.test_corrupt_loci_snapshot import damage
from enricher.tests.test_ensembl_non_nucleotide import snapshot as snapshot
from enricher.tests.test_pubmind_draft import _CLINVAR
from enricher.tests.test_split_snapshot_per_alt import OLD, SPLIT, _window

type Record = tuple[int, str | None, str, str, str]  # start, id, alt, ref, chrom


def _records(rows: tuple[resolver.RegionVariant, ...]) -> list[Record]:
    return [(row.start, row.id, row.alt, row.ref, row.chrom) for row in rows]


@pytest.mark.parametrize("source", [OLD, SPLIT], ids=["old", "split"])
def test_each_window_returns_the_same_ordered_prefix_in_either_encoding(source: Path, tmp_path: Path) -> None:
    frame = pl.read_parquet(next((source / "data").glob("*.parquet")))
    split = (
        frame.select("start", "id", "alt", "ref", "chrom")
        .with_columns(pl.col("alt").str.split("|"))
        .explode("alt")
    )
    # Re-encode the same release. The two archived releases also differ in content and placement.
    pipe = split.reverse().group_by("chrom", "start", "id", "ref").agg(pl.col("alt").str.join("|"))
    for name, encoded in [("pipe", pipe), ("split", split)]:
        directory = tmp_path / name
        directory.mkdir()
        encoded.write_parquet(directory / "core.parquet")

    for (chrom,), group in split.group_by("chrom"):
        start, end = min(group["start"]), max(group["start"])
        expected = set()
        for pos, rsid, alt, ref, contig in group.iter_rows():
            if alt:  # The old slice also holds records with no ALT.
                trimmed, base, allele = trim_allele(pos, ref, alt)
                expected.add((trimmed, rsid, allele, base, contig))
        ordered = sorted(expected)
        for limit in {1, len(ordered) - 1, len(ordered), len(ordered) + 1}:
            for root in (source, tmp_path / "pipe", tmp_path / "split"):
                result = resolver.variants_in_region(root, chrom, start, end, limit=limit)
                assert _records(result.rows) == ordered[:limit]
                assert result.truncated is (len(ordered) > limit)


@pytest.mark.parametrize("chrom", ["17", "chr17"])
def test_duckdb_window_includes_both_endpoints_and_excludes_the_next_site(tmp_path: Path, chrom: str) -> None:
    frame = pl.DataFrame(_CLINVAR).rename({"rsid": "id"}).sort("start")
    database = tmp_path / "placements.duckdb"
    placements = tmp_path / "placements.parquet"
    frame.write_parquet(placements)
    with duckdb.connect(str(database)) as con:
        con.execute("CREATE TABLE ensembl_variations AS SELECT * FROM read_parquet(?)", [str(placements)])
    expected = frame.select("start", "id", "alt", "ref", "chrom").rows()[:-1]
    result = resolver.variants_in_region(database, chrom, expected[0][0], expected[-1][0])
    assert _records(result.rows) == expected
    assert result.truncated is False


def test_limit_counts_placed_alts(snapshot: Path) -> None:
    frame = pl.read_parquet(next((snapshot / "data").glob("*.parquet")))
    # chr1 starts with two unplaceable records before a row with one nucleotide ALT.
    start, end = 0, max(frame.filter(pl.col("chrom") == "1")["start"])
    result = resolver.variants_in_region(snapshot, "1", start, end, limit=1)
    assert _records(result.rows) == [(end, "rs3838485", "GGG", "G", "1")]
    assert result.truncated is False
    # The real HBB row has three substitutions padded with a common leading C and one symbolic ALT.
    (pos,) = frame.filter(pl.col("id") == "rs33946775")["start"]
    result = resolver.variants_in_region(snapshot, "11", pos + 1, pos + 1)
    assert _records(result.rows) == [(pos + 1, "rs33946775", a, "T", "11") for a in ("A", "C", "G")]
    assert result.truncated is False


@pytest.mark.parametrize("padding", [1, 3])
@pytest.mark.parametrize("at_trimmed_start", [True, False], ids=["left-edge", "right-edge"])
def test_window_edges_follow_the_trimmed_indel(tmp_path: Path, padding: int, at_trimmed_start: bool) -> None:
    # The archived PALB2 site has a deletion and an insertion. Spell the same alleles with
    # upstream sequence from the companion GRCh38 FASTA so trimming advances their starts.
    frame = pl.read_parquet(next((SPLIT / "data").glob("*.parquet"))).filter(pl.col("id") == "rs1555461597")
    ((chrom, pos, rsid, ref),) = frame.select("chrom", "start", "id", "ref").unique().rows()
    stored = pos - padding
    prefix = _window(chrom, stored, pos - 1)
    assert prefix is not None and len(prefix) == padding
    alts = frame["alt"].to_list()
    padded = frame.head(1).with_columns(
        start=pl.lit(stored), ref=pl.lit(prefix + ref), alt=pl.lit("|".join(prefix + alt for alt in alts))
    )
    padded.write_parquet(tmp_path / "site.parquet")
    position = pos if at_trimmed_start else stored
    result = resolver.variants_in_region(tmp_path, chrom, position, position, limit=1)
    expected = sorted({(p, rsid, a, r, chrom) for p, r, a in (trim_allele(pos, ref, alt) for alt in alts)})
    assert _records(result.rows) == (expected[:1] if at_trimmed_start else [])
    assert result.truncated is (at_trimmed_start and len(expected) > 1)


def test_a_shifted_alt_and_duplicate_rows_do_not_displace_the_first_variant(tmp_path: Path) -> None:
    # Put the two adjacent HBB records in one padded frame. The later site's id sorts first.
    frame = pl.read_parquet(next((OLD / "data").glob("*.parquet")))
    first, later = frame.filter(pl.col("id").is_in(["rs35973315", "rs11549407"])).sort("start").to_dicts()
    assert later["start"] == first["start"] + 1 and later["id"] < first["id"]
    anchor = first["ref"]
    padded = dict(later, start=first["start"], ref=anchor + later["ref"])
    rows = [dict(padded, alt=anchor + alt) for alt in later["alt"].split("|")]
    pl.DataFrame([*rows, *rows, first]).write_parquet(tmp_path / "core.parquet")
    result = resolver.variants_in_region(tmp_path, first["chrom"], first["start"], later["start"], limit=1)
    assert _records(result.rows) == [(first["start"], first["id"], first["alt"], anchor, first["chrom"])]
    assert result.truncated is True


@pytest.mark.parametrize("storage", ["parquet", "duckdb", "view"])
def test_lookback_is_reused_until_the_reference_file_changes(
    tmp_path: Path, storage: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    frame = pl.read_parquet(next((SPLIT / "data").glob("*.parquet")))
    rsid = "rs1555461597"
    site = frame.filter(pl.col("id") == rsid)
    ((chrom, pos, ref),) = site.select("chrom", "start", "ref").unique().rows()
    parquet = tmp_path / "sites.parquet"
    reference = tmp_path if storage == "parquet" else tmp_path / "sites.duckdb"
    if storage == "view":
        frame.write_parquet(parquet)
        with duckdb.connect(str(reference)) as con:
            con.read_parquet(str(parquet)).create_view("ensembl_variations")

    def install(records: pl.DataFrame) -> None:
        staged = tmp_path / "staged"
        if storage == "duckdb":
            records.write_parquet(parquet)
            with duckdb.connect(str(staged)) as con:
                con.execute(
                    "CREATE TABLE ensembl_variations AS SELECT * FROM read_parquet(?)", [str(parquet)]
                )
        else:
            records.write_parquet(staged)
        staged.replace(reference if storage == "duckdb" else parquet)

    scans: list[str] = []
    execute = duckdb.DuckDBPyConnection.execute

    def track(
        con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None
    ) -> duckdb.DuckDBPyConnection:
        if "max(length(ref))" in sql.lower():
            assert params
            scans.append(params[0])
        return execute(con, sql, params)

    monkeypatch.setattr(duckdb.DuckDBPyConnection, "execute", track)
    install(frame.filter(pl.col("ref").str.len_chars() == 1))
    resolver.variants_in_region(reference, chrom, pos, pos)
    resolver.variants_in_region(reference, "chr" + chrom, pos, pos)
    first_reads = [chrom, chrom] if storage == "view" else [chrom]
    assert scans == first_reads

    prefix = _window(chrom, pos - len(ref), pos - 1)
    assert prefix
    install(
        site.with_columns(
            start=pl.lit(pos - len(prefix)), ref=pl.lit(prefix + ref), alt=pl.lit(prefix) + pl.col("alt")
        )
    )
    found = resolver.variants_in_region(reference, chrom, pos, pos)
    expected = {trim_allele(pos, ref, alt) for alt in site["alt"]}
    assert {(row.start, row.ref, row.alt) for row in found.rows} == expected
    assert scans == [*first_reads, chrom]


def test_empty_window() -> None:
    result = resolver.variants_in_region(SPLIT, "16", 0, 0)
    assert result.rows == ()
    assert result.truncated is False


def test_negative_start_is_refused_before_reading(tmp_path: Path) -> None:
    with pytest.raises(ValueError) as exc:
        resolver.variants_in_region(tmp_path, "17", -1, 10)
    assert "start must be nonnegative" in str(exc.value) and "-1" in str(exc.value)


def test_reversed_bounds_are_refused_before_reading(tmp_path: Path) -> None:
    with pytest.raises(ValueError) as exc:
        resolver.variants_in_region(tmp_path, "17", 14, 13)
    assert "start exceeds end" in str(exc.value) and "14" in str(exc.value) and "13" in str(exc.value)


def test_zero_limit_is_refused_before_reading(tmp_path: Path) -> None:
    with pytest.raises(ValueError) as exc:
        resolver.variants_in_region(tmp_path, "17", 1, 10, limit=0)
    assert "limit must be positive" in str(exc.value) and "0" in str(exc.value)


def test_window_skips_a_damaged_row_group_on_the_same_chromosome(tmp_path: Path) -> None:
    frame = pl.DataFrame(_CLINVAR).rename({"rsid": "id"}).select("id", "chrom", "start", "ref", "alt")
    positions = sorted(set(frame["start"]))
    assert positions[1] - positions[0] > max(frame["ref"].str.len_chars())
    data = tmp_path / "data"
    data.mkdir()
    frame.sort("start").write_parquet(data / "chr17.parquet", row_group_size=1)
    damage(tmp_path, page_header=True)  # The first id page is unreadable; the footer is intact.
    with pytest.raises(resolver.EnsemblReferenceUnavailable):
        resolver.variants_in_region(tmp_path, "17", positions[0], positions[-1])
    healthy = resolver.variants_in_region(tmp_path, "17", positions[1], positions[-1])
    assert {row.id for row in healthy.rows} == set(frame.filter(pl.col("start") >= positions[1])["id"])
    assert healthy.truncated is False


def test_corrupt_reference_raises_the_lane_error(tmp_path: Path) -> None:
    core = shutil.copytree(SPLIT, tmp_path / "ensembl")
    next((core / "data").glob("*.parquet")).write_bytes(b"truncated")
    with pytest.raises(resolver.EnsemblReferenceUnavailable, match="cache pull --only ensembl"):
        resolver.variants_in_region(core, "16", 1, 10)
