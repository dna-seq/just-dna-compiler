"""The dbSNP history reader reads an asked rsID as every keyed reader does (RM647)."""

from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher.dbsnp_history import _lookup
from just_dna_enricher.key_compare import EXACT, KEY_COMPARES, KeyCompare, lane_compare
from just_dna_enricher.locations import HISTORY_MERGED, HISTORY_UNSUPPORTED
from just_dna_enricher.lookup import lookup_variant
from just_dna_enricher.remote import REMOTE_LANES

from enricher.tests.test_dbsnp_history import history as history


@pytest.fixture
def merged_table(tmp_path: Path) -> Path:
    pl.DataFrame(
        {"rs": [12345, 345], "target": [999, 777]}, schema={"rs": pl.Int64, "target": pl.Int64}
    ).write_parquet(tmp_path / HISTORY_MERGED)
    return tmp_path


def test_a_bare_number_is_the_rsid_it_names_and_never_another_record(merged_table: Path) -> None:
    # Before RM647 the reader dropped the first two characters of whatever it was asked: `12345` read as rs345.
    assert _lookup(merged_table, ["12345"], HISTORY_MERGED) == [("12345", 999)]


@pytest.mark.parametrize("asked", ["rs12345", "RS12345", "12345", " rs12345", "rs12345 "])
def test_every_spelling_of_one_rsid_answers_its_record_under_the_asked_key(
    merged_table: Path, asked: str
) -> None:
    assert _lookup(merged_table, [asked], HISTORY_MERGED) == [(asked, 999)]


def test_a_cell_that_names_no_rsid_answers_nothing(merged_table: Path) -> None:
    assert _lookup(merged_table, ["rsX", "", "rs"], HISTORY_MERGED) == []
    assert _lookup(merged_table, ["rs345.1", "3.45e2", "+345", "rs" + "9" * 30], HISTORY_MERGED) == []


def test_spellings_in_one_batch_never_answer_the_shorter_id(merged_table: Path) -> None:
    ids = ["rs12345", "RS12345", "12345", " rs12345 ", "rs012345"]
    rows = pl.read_parquet(merged_table / HISTORY_MERGED)
    target = rows.filter(pl.col("rs") == 12345)["target"].item()
    assert _lookup(merged_table, ids, HISTORY_MERGED) == [(asked, target) for asked in sorted(ids)]


@pytest.mark.parametrize("filename", [HISTORY_MERGED, HISTORY_UNSUPPORTED])
def test_history_uses_its_tables_declared_numeric_rsid(
    history: Path, filename: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = history / "data"
    rows = pl.read_parquet(data / filename)
    rs = rows["rs"].min()
    table = Path(filename).stem
    compare = lane_compare("dbsnp_history", table, "rs")
    assert compare != EXACT and compare.rsid
    assert "dbsnp_history" not in REMOTE_LANES
    ids = [str(rs), f"rs{rs}", f"RS{rs}", f" rs{rs} "]
    assert compare.parameter(ids) == [str(rs)]
    assert compare.members(rs) == (str(rs),)
    records = rows.filter(pl.col("rs") == rs).drop("rs").rows()
    assert set(_lookup(data, ids, filename)) == {(asked, *row) for asked in ids for row in records}

    # Change this table alone. A hard-coded parse or a join using the other table's entry misses.
    monkeypatch.setitem(KEY_COMPARES["dbsnp_history"][table], "rs", KeyCompare(normalize=lambda _: str(rs)))
    assert set(_lookup(data, ["other"], filename)) == {("other", *row) for row in records}


def test_the_public_lookup_reads_a_bare_number_as_the_rsid_it_names(history: Path) -> None:
    # The route the registry measured in production: `lookup_variant` hands the key as given to the history reader.
    merged = pl.read_parquet(history / "data" / "merged.parquet").drop_nulls("target").sort("rs")
    rs = merged["rs"][0]
    prefixed = lookup_variant(rsid=f"rs{rs}", dbsnp_history_cache=history, offline=True)
    bare = lookup_variant(rsid=str(rs), dbsnp_history_cache=history, offline=True)
    assert prefixed.rsid_status is not None and prefixed.rsid_status.state == "merged"
    assert bare.rsid_status is not None
    assert (bare.rsid_status.state, bare.rsid_status.current) == (
        prefixed.rsid_status.state,
        prefixed.rsid_status.current,
    )
