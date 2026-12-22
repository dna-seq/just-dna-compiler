"""Translate local resolver reads at the snapshot boundary, after any optional index fallback."""

import re
from collections.abc import Iterator
from contextlib import contextmanager

import duckdb


def is_parquet_read_failure(exc: duckdb.Error) -> bool:
    """DuckDB leaves some Thrift page-header and footer-length failures untyped.

    duckdb 2.0 moved "Footer length error in file" from `InvalidInputException` to the bare `duckdb.Error`
    (measured on 2.0.1, RM629). A foreign schema stays a `BinderException`, so it still passes through.
    """
    return isinstance(exc, (duckdb.IOException, duckdb.InvalidInputException)) or (
        type(exc) is duckdb.Error
        and str(exc).startswith(
            (
                "TProtocolException:",
                "don't know what type:",
                "Prefetch registered for bytes outside file:",
                "Footer length error in file",
            )
        )
    )


def is_database_open_failure(exc: duckdb.Error) -> bool:
    """A `.duckdb` file that could not be opened: an `IOException`, or duckdb 2.0's untyped corrupt-file error.

    duckdb 1.x reports a bad block checksum as `IOException`; 2.0.1 raises the bare `duckdb.Error`
    "Corrupt database file: computed checksum ..." (RM629). Any other error opening the file passes through.
    """
    return isinstance(exc, duckdb.IOException) or (
        type(exc) is duckdb.Error and str(exc).startswith("Corrupt database file:")
    )


@contextmanager
def reading_snapshot(lane: str, unavailable: type[Exception]) -> Iterator[None]:
    """Re-raise a DuckDB read failure inside the block as `unavailable`, naming `lane`, the file and the repair.

    Any other `duckdb.Error` passes through unchanged, so a foreign schema stays its own failure.
    """
    try:
        yield
    except duckdb.Error as exc:
        if not is_parquet_read_failure(exc):
            raise
        # The SQL excerpt can contain the whole view's glob. Only DuckDB's diagnosis can
        # identify the damaged member; "no files found that match the pattern" identifies none.
        reason = str(exc).partition("\n\nLINE ")[0]
        quoted = re.search(r"""\bfile\s+(["'])(.+?\.parquet)\1""", reason, re.IGNORECASE)
        outside = re.match(r"Prefetch registered for bytes outside file: (.+?), attempted range:", reason)
        if quoted:
            repair = f"Remove {quoted[2]}, then run"
        elif outside:
            repair = f"Remove {outside[1]}, then run"
        else:
            repair = "DuckDB did not name a file. Identify and remove the unreadable file, then run"
        raise unavailable(
            f"The {lane} snapshot could not be read: {reason}. {repair} "
            f"`just-dna-enricher cache pull --only {lane}`."
        ) from exc
