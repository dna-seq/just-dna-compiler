"""Filesystem probes for local cache judgements. Only a missing path answers absence."""

import logging
import stat
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import update_wrapper
from pathlib import Path

from just_dna_format.snapshot import RELEASE_FILENAME, SNAPSHOT_DATA_DIRNAME, SnapshotRelease, parse_release

#: The lane probes' logger: `LaneResolver` reports a failed inspection here before answering `None`.
logger = logging.getLogger(__name__)


class LaneInspectionError(OSError):
    """A local filesystem question could not be answered."""

    def __init__(self, directory: Path, cause: OSError) -> None:
        super().__init__(f"could not inspect snapshot at {directory}: {cause}")
        self.__cause__ = cause


@contextmanager
def inspecting(directory: Path, error: Callable[[str], Exception] | None = None) -> Iterator[None]:
    """Turn an `OSError` inside the block into `LaneInspectionError` naming `directory`, or into `error(reason)`."""
    try:
        yield
    except OSError as exc:
        problem = exc if isinstance(exc, LaneInspectionError) else LaneInspectionError(directory, exc)
        if error is not None:
            raise error(str(problem)) from problem
        if problem is exc:
            raise
        raise problem from exc


class LaneResolver[**P]:
    """Keep the path-or-None reader API. A provisioner uses inspect to distinguish a failed read."""

    def __init__(self, inspect: Callable[P, Path | None]) -> None:
        self.inspect = inspect
        update_wrapper(self, inspect)

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> Path | None:
        try:
            return self.inspect(*args, **kwargs)
        except LaneInspectionError as exc:
            logger.warning("%s", exc)
            return None


def file_mode(path: Path) -> int:
    """Zero for a missing path. Path.is_file/is_dir/exists also suppress permission and I/O errors."""
    try:
        return path.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return 0
    except OSError as exc:
        raise LaneInspectionError(path, exc) from exc


def entries(path: Path) -> list[Path]:
    """List a directory without pathlib.glob's silent fallback to an empty listing."""
    try:
        return list(path.iterdir())
    except (FileNotFoundError, NotADirectoryError):
        return []
    except OSError as exc:
        raise LaneInspectionError(path, exc) from exc


def occupied(path: Path) -> bool:
    """Whether something sits at `path`: a file, or a directory with any entry. Missing reads False."""
    return stat.S_ISREG(file_mode(path)) or bool(entries(path))


def parquet_files(directory: Path, error: Callable[[str], Exception] | None = None) -> list[Path]:
    """The `*.parquet` entries of `directory`; empty when it is missing, an inspection error when unlistable."""
    with inspecting(directory, error):
        return [path for path in entries(directory) if path.match("*.parquet")]


def readable_file(path: Path, error: Callable[[str], Exception] | None = None) -> bool:
    """Whether `path` is a regular file this account can open; a failed stat or open is an inspection error."""
    with inspecting(path, error):
        if not stat.S_ISREG(file_mode(path)):
            return False
        with path.open("rb"):
            return True


def is_directory(path: Path, error: Callable[[str], Exception] | None = None) -> bool:
    """Whether `path` is a directory, where `Path.is_dir()` would read a permission error as False."""
    with inspecting(path, error):
        return stat.S_ISDIR(file_mode(path))


def parquet_directory(reference: Path, error: Callable[[str], Exception] | None = None) -> Path | None:
    """The readable data/ or legacy root payload. Preserve listing failures and the path that failed."""
    for directory in (reference / SNAPSHOT_DATA_DIRNAME, reference):
        files = parquet_files(directory, error)
        if files:
            return directory if all(readable_file(path, error) for path in files) else None
    return None


def inspected_release(directory: Path) -> SnapshotRelease | None:
    """Use the format parser for a lane judgement that needs to distinguish an OS error from no label."""
    record = directory / RELEASE_FILENAME
    with inspecting(directory):
        if not stat.S_ISREG(file_mode(record)):
            return None
        return parse_release(record.read_bytes(), source=str(record))
