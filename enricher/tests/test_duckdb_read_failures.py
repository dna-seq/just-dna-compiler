"""The read-failure predicates hold for each duckdb major's spelling of one damaged file (RM629).

Each case is the exception type and message measured on duckdb 1.5.6 and 2.0.1 for the same damage: a parquet
footer length past the file, and a `.duckdb` header whose block checksum no longer matches. The suite runs one
duckdb at a time, so the other major's spelling is held here, constructed as that major raises it.
"""

import duckdb
import pytest
from just_dna_enricher.parquet_reads import is_database_open_failure, is_parquet_read_failure

FOOTER = "Footer length error in file 'data/part-0.parquet'"
CHECKSUM = (
    "Corrupt database file: computed checksum 14401051840642781879 does not match stored checksum "
    "14401051840642781878 in block at location 0"
)


@pytest.mark.parametrize(
    "exc",
    [
        duckdb.InvalidInputException(f"Invalid Input Error: {FOOTER}"),  # 1.5.6
        duckdb.Error(FOOTER),  # 2.0.1
    ],
)
def test_a_footer_length_error_is_a_read_failure_on_either_major(exc: duckdb.Error) -> None:
    assert is_parquet_read_failure(exc)


@pytest.mark.parametrize(
    "exc",
    [
        duckdb.IOException(f"IO Error: {CHECKSUM}"),  # 1.5.6
        duckdb.Error(CHECKSUM),  # 2.0.1
    ],
)
def test_a_corrupt_database_is_an_open_failure_on_either_major(exc: duckdb.Error) -> None:
    assert is_database_open_failure(exc)


@pytest.mark.parametrize(
    "exc",
    [
        duckdb.BinderException('Binder Error: Referenced column "nope" not found in FROM clause!'),
        duckdb.Error("some other untyped failure"),
        duckdb.Error(f"while reading: {FOOTER}"),
    ],
)
def test_a_foreign_failure_passes_through_both_predicates(exc: duckdb.Error) -> None:
    """A foreign schema, or an untyped message that does not open with a damaged-file diagnosis, is no read failure."""
    assert not is_parquet_read_failure(exc)
    assert not is_database_open_failure(exc)
