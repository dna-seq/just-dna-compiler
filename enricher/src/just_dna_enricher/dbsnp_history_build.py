"""Project dbSNP's merged and unsupported JSONL archives into the offline history lane."""

import bz2
import csv
import json
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NotRequired, TypedDict

import duckdb
from just_dna_format.integrity import sha256_file
from just_dna_format.layout import atomic_writer
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME, SnapshotRelease, begin_snapshot_write
from just_dna_format.vrs import REFSEQ_GRCh38 as GRCH38_ACCESSIONS

from just_dna_enricher.locations import DBSNP_HISTORY_BUILD, HISTORY_MERGED, HISTORY_UNSUPPORTED
from just_dna_enricher.net import EndpointRetired, StreamedFile, stream_to_file
from just_dna_enricher.transaction import spec_lock

#: Refuse unresolved branches after this many edges from their original rsID.
MAX_MERGE_EDGES = 64
_BASE = "https://ftp.ncbi.nlm.nih.gov/snp/latest_release/JSON"


# NCBI publishes the MD5 beside each archive. Match both small metadata files before a
# bulk GET, then check the fetched bytes against the SHA-256 of the same build-157 inputs.
_ARCHIVE_DIGESTS: dict[str, tuple[str, str]] = {
    "merged": (
        "5d9c56c9b8c3412eb0195a63f12e1ebf",
        "sha256:3ea8d75ecd89d87c571784a74ba09099806ec817eff9dd015a6c3874048dafee",
    ),
    "unsupported": (
        "6ba5f3c2c3c6aa250b0264cab28a556c",
        "sha256:0f66a5b6ad5d7be3a9d061274eedf2d01c04767871371759bf260972a5e40dd6",
    ),
}


class DbsnpHistoryError(ValueError):
    """An archive could not be read or does not describe the required history build."""


class DbsnpHistoryRetired(DbsnpHistoryError, EndpointRetired):
    """NCBI retired the archive endpoint."""


def _local_input(kind: str, source: Path) -> Path:
    name = f"refsnp-{kind}.json"
    suffixes = (".json.bz2", ".json", ".sample.json")
    if source.is_file():
        if source.name not in {f"refsnp-merged{suffix}" for suffix in suffixes}:
            raise ValueError(f"expected the merged archive beside the unsupported archive, got {source}")
        if kind == "merged":
            return source
        return source.with_name(source.name.replace("refsnp-merged", "refsnp-unsupported"))
    for suffix in suffixes:
        path = source / f"refsnp-{kind}{suffix}"
        if path.is_file():
            return path
    raise ValueError(f"{source} lacks the {name} archive")


def _fetch(work: Path, filename: str) -> StreamedFile:
    return stream_to_file(
        work / filename,
        f"{_BASE}/{filename}",
        error_cls=DbsnpHistoryError,
        retired=DbsnpHistoryRetired,
        what=f"dbSNP {filename}",
    )


def _check_remote_build(work: Path) -> None:
    for kind, (expected, _) in _ARCHIVE_DIGESTS.items():
        checksum = _fetch(work, f"refsnp-{kind}.json.bz2.md5")
        if checksum.path.read_bytes().split()[:1] != [expected.encode("ascii")]:
            raise DbsnpHistoryError(
                f"{kind} archive checksum does not match dbSNP build {DBSNP_HISTORY_BUILD}"
            )


class _Allele(TypedDict):
    seq_id: str
    deleted_sequence: str
    inserted_sequence: str
    position: int


class _HistoryRecord(TypedDict):
    """Each archive supplies its own snapshot block alongside the shared identifiers."""

    refsnp_id: str
    last_update_build_id: str
    merged_snapshot_data: NotRequired[dict[str, list[str]]]
    unsupported_snapshot_data: NotRequired[dict[str, list[_Allele]]]


def _unsupported(
    record: _HistoryRecord,
) -> Iterable[tuple[str | None, int | None, str | None, str | None]]:
    groups: dict[tuple[str, int, str], set[str]] = defaultdict(set)
    for allele in record["unsupported_snapshot_data"]["alleles_from_previous_support"]:
        chrom = GRCH38_ACCESSIONS.get(allele["seq_id"])
        ref, alt = allele["deleted_sequence"], allele["inserted_sequence"]
        if chrom is not None and ref != alt:
            groups[chrom, allele["position"] + 1, ref].add(alt)
    for locus, alts in groups.items():
        yield (*locus, ",".join(sorted(alts)))
    if not groups:
        # A known unsupported id whose old alleles cannot place it is a distinct answer.
        yield (None, None, None, None)


def _project(path: Path, kind: str, dest: Path) -> int:
    """Discard bulky historical observations line by line. Keep empty SPDI strings distinct from null."""
    newest = 0
    with (
        bz2.open(path, "rb") if path.suffix == ".bz2" else path.open("rb") as src,
        atomic_writer(dest, newline="") as out,
    ):
        writer = csv.writer(out, delimiter="\t")
        for line_number, line in enumerate(src, 1):
            try:
                record: _HistoryRecord = json.loads(line)
                rs = int(record["refsnp_id"])
                newest = max(newest, int(record["last_update_build_id"]))
                if kind == "merged":
                    for target in record["merged_snapshot_data"]["merged_into"] or (None,):
                        writer.writerow((rs, int(target) if target is not None else "NULL"))
                else:
                    for fields in _unsupported(record):
                        writer.writerow((rs, *("NULL" if v is None else v for v in fields)))
            except (KeyError, ValueError, TypeError) as exc:
                raise DbsnpHistoryError(f"{path}, record {line_number}: {exc}") from exc
    if not newest:
        raise ValueError(f"{path} contains no dbSNP records")
    return newest


def _collapse(con: duckdb.DuckDBPyConnection) -> None:
    """Only unresolved branches advance another edge. A null terminal preserves a targetless record."""
    con.execute("CREATE TABLE pending AS SELECT * FROM edges")
    con.execute("CREATE TABLE finals AS SELECT * FROM edges LIMIT 0")
    for _ in range(MAX_MERGE_EDGES):
        con.execute("""
            CREATE OR REPLACE TABLE step AS
            SELECT p.rs, p.target, e.rs IS NOT NULL AS follow, e.target AS successor
            FROM pending p LEFT JOIN edges e ON p.target = e.rs
        """)
        con.execute("INSERT INTO finals SELECT rs, target FROM step WHERE NOT follow")
        con.execute(
            "CREATE OR REPLACE TABLE pending AS SELECT DISTINCT rs, successor AS target FROM step WHERE follow"
        )
        if not con.execute("SELECT 1 FROM pending LIMIT 1").fetchone():
            return
    pending = con.execute("SELECT min(rs) FROM pending").fetchone()
    if pending is None:
        raise ValueError("Missing merge chain minimum")
    example = pending[0]
    raise ValueError(f"rs{example}: merge cycle or chain longer than {MAX_MERGE_EDGES} edges")


def build_snapshot(out_dir: Path, *, source: Path | None = None) -> str:
    """Build from two local archives (compressed or verbatim JSONL), or fetch the release."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent) as tmp:
        work = Path(tmp)
        builds = []
        digests = {}
        if source is None:
            _check_remote_build(work)
        for kind, (_, expected) in _ARCHIVE_DIGESTS.items():
            if source is None:
                downloaded = _fetch(work, f"refsnp-{kind}.json.bz2")
                path = downloaded.path
                digest = f"sha256:{downloaded.sha256}"
                if digest != expected:
                    raise DbsnpHistoryError(
                        f"{kind} archive bytes do not match dbSNP build {DBSNP_HISTORY_BUILD}"
                    )
            else:
                path = _local_input(kind, source)
                digest = sha256_file(path)
            digests[path.name] = digest
            builds.append(_project(path, kind, work / f"{kind}.tsv"))
        observed = max(builds)
        if observed != DBSNP_HISTORY_BUILD:
            raise ValueError(
                f"history requires dbSNP build {DBSNP_HISTORY_BUILD}, records reach build {observed}"
            )
        label = f"dbsnp_{observed}"
        # Spillable file-backed joins operate on numeric edges, without retaining the JSON records.
        with duckdb.connect(str(work / "history.duckdb")) as con:
            con.execute(
                """CREATE TABLE edges AS SELECT * FROM read_csv(?, delim='\t', header=false,
                        columns={'rs':'BIGINT','target':'BIGINT'}, nullstr='NULL')""",
                [str(work / "merged.tsv")],
            )
            _collapse(con)
            con.sql("SELECT DISTINCT rs, target FROM finals ORDER BY rs, target").write_parquet(
                str(work / HISTORY_MERGED), compression="zstd"
            )
            con.sql(
                """SELECT * FROM read_csv(?, delim='\t', header=false, nullstr='NULL',
                        columns={'rs':'BIGINT','chrom':'VARCHAR','start':'BIGINT','ref':'VARCHAR','alts':'VARCHAR'})
                        ORDER BY rs, chrom, start, ref""",
                params=[str(work / "unsupported.tsv")],
            ).write_parquet(str(work / HISTORY_UNSUPPORTED), compression="zstd")
        data = out_dir / SNAPSHOT_DATA_DIRNAME
        with spec_lock(out_dir):
            snapshot = begin_snapshot_write(out_dir)
            data.mkdir(exist_ok=True)
            for payload in (HISTORY_MERGED, HISTORY_UNSUPPORTED):
                (work / payload).replace(data / payload)
            snapshot.commit(
                SnapshotRelease(dataset=label, source_release=str(observed), source_sha256=digests)
            )
    return label
