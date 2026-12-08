"""Read the verbatim files attested by an installed IPD-IMGT/HLA release."""

import stat
from pathlib import Path

from just_dna_format.integrity import sha256_bytes
from just_dna_format.snapshot import (
    RELEASE_FILENAME,
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    SnapshotRelease,
)

from just_dna_enricher.lane_io import LaneInspectionError, file_mode, inspected_release, inspecting

#: Snapshot filenames for the current allele names and the deleted allele names, respectively.
IPD_ALLELE_FILES: tuple[str, str] = ("Allelelist.txt", "Deleted_alleles.txt")


class IpdHlaUnavailable(RuntimeError):
    """The release could not be obtained or its files could not answer the question."""


class IpdHlaSnapshotError(IpdHlaUnavailable):
    """An installed snapshot cannot attest the named file."""

    def __init__(self, directory: Path, filename: str, reason: str) -> None:
        super().__init__(f"IPD-IMGT/HLA snapshot at {directory}: {filename} {reason}")


def _read_file(directory: Path, path: Path) -> bytes:
    with inspecting(directory):
        if not stat.S_ISREG(file_mode(path)):
            raise IpdHlaSnapshotError(directory, path.name, "is missing or unreadable")
        return path.read_bytes()


def read_payload(directory: Path) -> tuple[SnapshotRelease, dict[str, bytes]]:
    """Read and hash each local file once. Return the same bytes that passed verification."""
    release = inspected_release(directory)
    if release is None:
        raise IpdHlaSnapshotError(directory, RELEASE_FILENAME, "is missing or unreadable")
    digests = release.source_sha256 if isinstance(release.source_sha256, dict) else {}
    unexpected = sorted(digests.keys() - IPD_ALLELE_FILES)
    if unexpected:
        raise IpdHlaSnapshotError(directory, RELEASE_FILENAME, f"records unexpected list {unexpected[0]}")
    files = {directory / SNAPSHOT_DATA_DIRNAME / name: digests.get(name) for name in IPD_ALLELE_FILES}
    files[directory / SNAPSHOT_LICENSE_FILENAME] = release.license_sha256
    contents: dict[str, bytes] = {}
    for path, digest in files.items():
        body = _read_file(directory, path)
        if sha256_bytes(body) != digest:
            raise IpdHlaSnapshotError(directory, path.name, f"has no matching digest in {RELEASE_FILENAME}")
        contents[path.name] = body
    return release, contents


def payload_problem(directory: Path) -> str | None:
    """The first file the release cannot attest, or None when all its digests match."""
    try:
        read_payload(directory)
    except (IpdHlaSnapshotError, LaneInspectionError) as exc:
        return str(exc)
    return None
