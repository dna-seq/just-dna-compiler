"""The dbSNP history reader reads an asked rsID as every keyed reader does (RM647 part 1)."""

from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher.dbsnp_history import _lookup
from just_dna_enricher.lookup import lookup_variant

from enricher.tests.test_dbsnp_history import history as history

_MERGED = "merged.parquet"


@pytest.fixture
def merged_table(tmp_path: Path) -> Path:
    pl.DataFrame(
        {"rs": [12345, 345], "target": [999, 777]}, schema={"rs": pl.Int64, "target": pl.Int64}
    ).write_parquet(tmp_path / _MERGED)
    return tmp_path


def test_a_bare_number_is_the_rsid_it_names_and_never_another_record(merged_table: Path) -> None:
    # Before RM647 the reader dropped the first two characters of whatever it was asked: `12345` read as rs345.
    assert _lookup(merged_table, ["12345"], _MERGED) == [("12345", 999)]


@pytest.mark.parametrize("asked", ["rs12345", "RS12345", "12345", " rs12345", "rs12345 "])
def test_every_spelling_of_one_rsid_answers_its_record_under_the_asked_key(
    merged_table: Path, asked: str
) -> None:
    assert _lookup(merged_table, [asked], _MERGED) == [(asked, 999)]


def test_a_cell_that_names_no_rsid_answers_nothing(merged_table: Path) -> None:
    assert _lookup(merged_table, ["rsX", "", "rs"], _MERGED) == []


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
