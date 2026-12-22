"""RM344 keeps the parquet snapshot usable when DuckDB refuses the prebuilt database."""

import shutil
import warnings
from pathlib import Path

import duckdb
import polars as pl
import pytest
from just_dna_enricher.enrich import enrich
from just_dna_enricher.locations import DUCKDB_NAME
from just_dna_enricher.parquet_reads import is_database_open_failure
from just_dna_enricher.resolver import EnsemblReferenceError, EnsemblReferenceUnavailable, lookup_loci
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

from enricher.tests.test_corrupt_loci_snapshot import spec_for
from enricher.tests.test_split_snapshot_per_alt import SPLIT


@pytest.fixture
def unreadable_db(tmp_path: Path) -> tuple[Path, str]:
    db = tmp_path / DUCKDB_NAME
    with duckdb.connect(str(db)) as con:
        con.execute("CREATE TABLE ensembl_variations (id VARCHAR)")
    # Damage the stored header checksum. Any open-time IOException should take the same path.
    with db.open("r+b") as handle:
        first = handle.read(1)[0]
        handle.seek(0)
        handle.write(bytes([first ^ 1]))
    # duckdb 1.x raises IOException, 2.0 an untyped duckdb.Error (RM629); the resolver's predicate takes both.
    with pytest.raises(duckdb.Error) as caught, duckdb.connect(str(db), read_only=True):
        pass
    assert is_database_open_failure(caught.value)
    return db, str(caught.value)


@pytest.fixture
def parquet(tmp_path: Path) -> Path:
    data = shutil.copytree(SPLIT / SNAPSHOT_DATA_DIRNAME, tmp_path / SNAPSHOT_DATA_DIRNAME)
    return next(data.glob("*.parquet"))


def test_unreadable_db_uses_parquet_and_warns_once(unreadable_db: tuple[Path, str], parquet: Path) -> None:
    db, reason = unreadable_db
    rsids = sorted(set(pl.read_parquet(parquet)["id"]))
    expected = lookup_loci(SPLIT, rsids, [])
    assert set(expected[0]) == set(rsids)
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("default")
        for _ in range(2):
            assert lookup_loci(db.parent, rsids, []) == expected
    (warning,) = seen
    message = str(warning.message)
    assert "using the parquet snapshot" in message
    assert str(db) in message and reason in message


def test_unreadable_db_without_parquet_keeps_duckdb_reason(unreadable_db: tuple[Path, str]) -> None:
    db, reason = unreadable_db
    with pytest.raises(EnsemblReferenceError) as caught:
        lookup_loci(db.parent, [], [])
    message = str(caught.value)
    assert "no parquet snapshot" in message
    assert str(db) in message and reason in message
    assert isinstance(caught.value.__cause__, duckdb.Error)
    assert is_database_open_failure(caught.value.__cause__)


def test_direct_unreadable_db_names_the_remedy(unreadable_db: tuple[Path, str], parquet: Path) -> None:
    db, reason = unreadable_db
    # Passing the file explicitly is a different request even with a usable snapshot beside it.
    with pytest.raises(EnsemblReferenceError) as caught:
        lookup_loci(db, [], [])
    message = str(caught.value)
    assert "point at a cache directory holding the parquet snapshot" in message
    assert str(db) in message and reason in message
    assert isinstance(caught.value.__cause__, duckdb.Error)
    assert is_database_open_failure(caught.value.__cause__)


@pytest.mark.parametrize("direct", [False, True], ids=["directory", "file"])
def test_enrich_carries_on_when_no_parquet_can_stand_in(
    unreadable_db: tuple[Path, str], tmp_path: Path, caplog: pytest.LogCaptureFixture, direct: bool
) -> None:
    """Could not ask, never a crash: `enrich` degrades on `EnsemblReferenceUnavailable` and on no parent of it."""
    db, reason = unreadable_db
    with pytest.raises(EnsemblReferenceUnavailable):
        lookup_loci(db if direct else db.parent, [], [])
    subjects = {"rs35973315": {"ref": "T"}}
    result = enrich(spec_for(tmp_path, subjects), offline=True, ensembl_cache=db if direct else db.parent)
    assert set(result.unreachable_rsids) == set(subjects)
    assert result.rows == []
    (warning,) = [m for m in caplog.messages if "Ensembl cache could not be asked" in m]
    assert str(db) in warning and reason in warning


@pytest.mark.parametrize("has_table", [False, True], ids=["missing-table", "usable-db"])
def test_readable_db_selects_the_reference_silently(tmp_path: Path, parquet: Path, has_table: bool) -> None:
    rsids = sorted(set(pl.read_parquet(parquet)["id"]))
    expected = lookup_loci(SPLIT, rsids, [])
    with duckdb.connect(str(tmp_path / DUCKDB_NAME)) as con:
        if has_table:
            con.execute("CREATE TABLE ensembl_variations AS SELECT * FROM read_parquet(?)", [str(parquet)])
    if has_table:
        parquet.unlink()  # Only the database can answer.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert lookup_loci(tmp_path, rsids, []) == expected


def test_another_connect_error_keeps_its_type(tmp_path: Path, parquet: Path) -> None:
    # A read-only connection conflicts with this live writer's configuration.
    with duckdb.connect(str(tmp_path / DUCKDB_NAME)), pytest.raises(duckdb.ConnectionException):
        lookup_loci(tmp_path, [], [])
