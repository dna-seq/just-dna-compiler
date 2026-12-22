"""
Bidirectional rsid <-> position resolver using an Ensembl DuckDB (GRCh38).

Unlike the original pipelines resolver, this standalone version **injects** the Ensembl
reference: the caller passes either a prebuilt `.duckdb` file or a directory of Ensembl parquet
files, and the resolver builds an ephemeral `ensembl_variations` view over it. It never reaches
into `just-dna-pipelines` and never downloads anything — provisioning the reference is the
caller's responsibility (the marketplace pins one reference for the whole ecosystem).
"""

import json
import logging
import os
import re
import threading
import warnings
from collections import defaultdict
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from pathlib import Path
from typing import SupportsIndex, SupportsInt

import duckdb
from just_dna_compiler.resolution import LocusSpelling, pseudoautosomal_twin, site_verdicts
from just_dna_compiler.resolution_findings import (
    coordinate_disagrees,
    expanded_to_multiple_loci,
    locus_cannot_host,
    no_hosting_locus,
    pseudoautosomal_twin_reading,
    resolution_not_injected,
    skipped_cross_build,
    unresolved_rsid,
    without_resolution_label,
)
from just_dna_format.alleles import split_genotype
from just_dna_format.base import derive_variant_key
from just_dna_format.findings import CodedWarning
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import ALLELE_PATTERN
from just_dna_format.vrs import normalize_chrom

from just_dna_enricher.ensembl import _placeable_alleles
from just_dna_enricher.ensembl_rsid_index_build import INDEX_GLOB, _moved_parent, core_pin
from just_dna_enricher.events import (
    Mint,
    ReadWindow,
    alleles_of,
    kleene_all,
    kleene_any,
    names_event,
    no_mint,
)
from just_dna_enricher.key_compare import KeyCompare, lane_compare
from just_dna_enricher.lane_io import (
    LaneInspectionError,
    LaneResolver,
    entries,
    inspecting,
    parquet_directory,
    parquet_files,
    readable_file,
)
from just_dna_enricher.locations import (
    DUCKDB_NAME,
    ENSEMBL_RSID_INDEX_CACHE_VAR,
    ENSEMBL_RSID_INDEX_SUBDIR,
    default_ensembl_rsid_index_cache_dir,
    resolve_ensembl_reference,
    resolve_ensembl_rsid_index_reference,
)
from just_dna_enricher.parquet_reads import (
    is_database_open_failure,
    is_parquet_read_failure,
    reading_snapshot,
)
from just_dna_enricher.sequences import ResolvedLocus, per_alt_loci, trim_allele
from just_dna_enricher.verification import examples

logger = logging.getLogger(__name__)

_ID = lane_compare("ensembl", "homo_sapiens", "id")
_CHROM = lane_compare("ensembl", "homo_sapiens", "chrom")


class EnsemblReferenceError(FileNotFoundError):
    """Raised when a provided Ensembl reference is neither a usable .duckdb nor a parquet dir."""


class EnsemblReferenceUnavailable(EnsemblReferenceError):
    """DuckDB could not open or read the local Ensembl reference: could not ask, which `enrich` degrades on."""


def _has_ensembl_table(con: duckdb.DuckDBPyConnection) -> bool:
    return any(r[0] == "ensembl_variations" for r in con.execute("SHOW TABLES").fetchall())


def _view_over_parquet(directory: Path) -> duckdb.DuckDBPyConnection:
    """Build an in-memory `ensembl_variations` view over the selected payload directory."""
    # DuckDB can't bind a parameter inside CREATE VIEW ... read_parquet(). The pattern is a local
    # path from our own cache resolution, not user input; single-quote-escape it defensively.
    pattern = f"{directory}/*.parquet".replace("'", "''")
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE VIEW ensembl_variations AS SELECT * FROM read_parquet('{pattern}')")
    return con


def _require_columns(
    con: duckdb.DuckDBPyConnection,
    *,
    table: str,
    required: frozenset[str],
    reference: Path,
    lane: str,
    error: type[FileNotFoundError],
) -> None:
    """Check the selected relation before handing the connection to its caller, closing it on failure."""
    try:
        # DuckDB binds identifiers case-insensitively. DESCRIBE needs no scan of the data rows.
        present = {row[0].lower() for row in con.execute(f"DESCRIBE {table}").fetchall()}
        missing = sorted(required - present)
        if missing:
            # lookup._brief forwards the first line to a hint. Keep the local path on its own line.
            raise error(
                f"{table} is missing {len(missing)} column(s): {examples(missing)}. "
                f"Run `just-dna-enricher cache pull --only {lane}`.\nReference: {reference}"
            )
    except BaseException:
        con.close()
        raise


def _open_reference(reference: Path) -> tuple[duckdb.DuckDBPyConnection, Path]:
    con, source = _select_reference(reference)
    _require_columns(
        con,
        table="ensembl_variations",
        required=frozenset(name for name, _ in _ENSEMBL_READ_COLUMNS),
        reference=source,
        lane="ensembl",
        error=EnsemblReferenceError,
    )
    return con, source


def _select_reference(reference: Path) -> tuple[duckdb.DuckDBPyConnection, Path]:
    """Open the `ensembl_variations` relation and identify the database or parquet directory it reads.

    `reference` (from `resolve_ensembl_reference`) is a `.duckdb` file or a cache directory. A
    prebuilt DuckDB is used only if it actually contains the `ensembl_variations` table (a stale/
    empty db, as just-dna-lite may leave behind, is ignored in favor of the parquet `data/`).
    """
    reference = Path(reference)

    direct = reference.suffix == ".duckdb" and readable_file(reference, EnsemblReferenceError)
    db = reference if direct else reference / DUCKDB_NAME
    open_error: duckdb.Error | None = None
    if direct or readable_file(db, EnsemblReferenceError):
        try:
            con = duckdb.connect(str(db), read_only=True)
        except duckdb.Error as exc:
            if not is_database_open_failure(exc):
                raise
            if direct:
                raise EnsemblReferenceUnavailable(
                    f"Cannot open {db}. Please point at a cache directory holding the parquet snapshot. {exc}"
                ) from exc
            open_error = exc
        else:
            if _has_ensembl_table(con):
                return con, db
            con.close()  # empty/stale prebuilt db — fall back to parquet for a cache directory
            if direct:
                raise EnsemblReferenceError(
                    "The database has no ensembl_variations table. "
                    "Run `just-dna-enricher cache pull --only ensembl`.\n"
                    f"Reference: {reference}"
                )

    directory = parquet_directory(reference, EnsemblReferenceError)
    if directory is None:
        if open_error is not None:
            # The type `enrich` degrades on: the reference is there and could not be asked.
            raise EnsemblReferenceUnavailable(
                f"Cannot open {db} and found no parquet snapshot. {open_error}"
            ) from open_error
        raise EnsemblReferenceError(f"no usable Ensembl .duckdb or parquet files at {reference}")
    if open_error is not None:
        # Attribute this warning to the common open site so the default filter says it once across callers.
        warnings.warn(
            f"Cannot open {db}. The resolver is using the parquet snapshot at {directory}. {open_error}",
            stacklevel=1,
        )
    return _view_over_parquet(directory), directory


def _connect(reference: Path) -> duckdb.DuckDBPyConnection:
    return _open_reference(reference)[0]


@reading_snapshot("ensembl", EnsemblReferenceUnavailable)
def resolve_variants(
    variants: list[VariantRow],
    ensembl_cache: Path | None = None,
    genome_build: str = "GRCh38",
) -> tuple[list[VariantRow], list[str]]:
    """Fill in missing rsid or position from the injected Ensembl reference (GRCh38).

    Variants that already carry both identifiers are returned unchanged. If no reference is
    available, resolution is skipped with a warning rather than raising.

    **One-to-many rsid → expansion.** A no-coord rsid that maps to several loci is expanded into one
    row per locus, each re-keyed to its coordinate (`variant_key`), so the N loci get N distinct
    identities — a paralog/SV signal a consumer can count (data-agnostic). A 1:1 rsid just fills the
    coordinate and keeps its rsid key. `variant_key` is frozen (`base.derive_variant_key`), so filling
    a coord/rsid never re-keys a row (Principle 7); only expansion reassigns it.

    **GRCh38-bound.** The reference is GRCh38, so resolution runs only for a GRCh38 module; a
    GRCh37/T2T build is skipped with a warning (positions are not re-resolved cross-build — RM15),
    rather than corrupting coordinates against the wrong assembly.

    **Bidirectional consistency (inject-only, no network).** For rows that authored *both* an rsid and
    a coordinate, the same injected reference is used to check that the coordinate is among the rsid's
    loci and the rsid among the coordinate's ids; a disagreement is a **warning** (it may be a dbSNP
    merge/build difference — never fatal, matching the resolver's best-effort stance).
    """
    if genome_build != "GRCh38":
        msg = CodedWarning(
            "resolution_skipped_cross_build",
            skipped_cross_build(what="Ensembl resolution", genome_build=genome_build),
        )
        logger.warning(msg)
        return variants, [msg]

    need_pos = [v for v in variants if v.rsid is not None and v.chrom is None]
    need_rsid = [v for v in variants if v.rsid is None and v.chrom is not None]
    verify = [v for v in variants if v.rsid is not None and v.chrom is not None and v.start is not None]
    if not need_pos and not need_rsid and not verify:
        return variants, []

    inspection_failure: str | None = None
    try:
        reference = resolve_ensembl_reference(ensembl_cache)
    except LaneInspectionError as exc:
        reference = None
        inspection_failure = f"Ensembl resolution skipped: Ensembl snapshot could not be read: {exc}"
    if reference is None:
        msg = CodedWarning(
            "resolution_not_injected",
            resolution_not_injected(
                missing=inspection_failure or "Ensembl resolution skipped: no reference cache found",
                remedy=(
                    "Set JUST_DNA_PIPELINES_CACHE_DIR or JUST_DNA_ENSEMBL_CACHE, or pass ensembl_cache."
                    if inspection_failure is None
                    else None
                ),
            ),
        )
        logger.warning(msg)
        return variants, [msg]

    try:
        con = _connect(reference)
    except EnsemblReferenceError as exc:
        msg = CodedWarning(
            "resolution_not_injected",
            resolution_not_injected(missing=f"Ensembl resolution skipped: {exc}"),
        )
        logger.warning(msg)
        return variants, [msg]

    warnings: list[str] = []
    rsid_to_pos: dict[str, list[ResolvedLocus]] = {}
    with con:
        if need_pos:
            # sorted, not set-order: the "not found in Ensembl" warnings are appended in this order, so
            # an unsorted set iteration would leave manifest.compilation.warnings non-reproducible.
            unique_rsids = sorted({v.rsid for v in need_pos if v.rsid is not None})
            rsid_to_pos = _lookup_positions_by_rsid(con, unique_rsids, warnings)
        pos_to_rsid: dict[tuple[str | None, int | None, str | None, str | None], str | None] = {}
        if need_rsid:
            # One subject per `(chrom, start, ref, alts)`, carrying every genotype its rows author, so the rows
            # of one variant are narrowed together and get one answer (RM438). Sorted for the warning order.
            genotypes: dict[tuple[str | None, int, str | None, str | None], list[str | None]] = {}
            for v in need_rsid:
                if v.start is not None:
                    genotypes.setdefault((v.chrom, v.start, v.ref, v.alts), []).append(v.genotype)
            pos_to_rsid = _lookup_rsids_by_position(
                con,
                [(*probe, tuple(g)) for probe, g in sorted(genotypes.items(), key=_probe_order)],
                warnings,
            )
        if verify:
            _check_rsid_coord_consistency(con, verify, warnings)

    patched: list[VariantRow] = []
    for v in variants:
        if v.rsid is not None and v.chrom is None and v.rsid in rsid_to_pos:
            loci = rsid_to_pos[v.rsid]
            if len(loci) == 1:
                # 1:1 — fill the coordinate; the frozen variant_key stays the rsid.
                patched.append(v.model_copy(update=loci[0]))
            else:
                # One-to-many — expand to one coord-keyed row per locus (deterministic order from the
                # ORDER BY). Each row re-keys variant_key to its coordinate so the loci are distinct.
                #
                # A locus whose alleles cannot host the authored genotype is dropped, exactly as the
                # injected-table path does. The shared predicate is imported rather than reimplemented
                # because digest parity between the two paths is a documented guarantee, and a filter
                # applied on one side only would silently break it.
                # RM381: the genotype read in its site's frame, as the injected-table path reads it.
                verdicts = site_verdicts(
                    v.genotype,
                    [(lo.get("chrom"), lo.get("start"), lo.get("ref"), lo.get("alts")) for lo in loci],
                )
                usable = [lo for lo, verdict in zip(loci, verdicts, strict=True) if verdict is not False]
                for lo in loci:
                    if lo not in usable:
                        # Coded with the same members its injected-table twin in
                        # `just_dna_compiler.resolution` uses: the finding is the same and so is the
                        # remedy, and `compile_module` puts both paths' warnings in one channel.
                        warnings.append(
                            CodedWarning(
                                "locus_cannot_host_genotype",
                                locus_cannot_host(
                                    v.rsid,
                                    locus=f"{lo['chrom']}:{lo['start']}",
                                    ref=lo.get("ref"),
                                    alts=lo.get("alts"),
                                    genotype=v.genotype,
                                ),
                            )
                        )
                if not usable:
                    warnings.append(
                        CodedWarning(
                            "rsid_no_hosting_locus",
                            no_hosting_locus(v.rsid, loci=len(loci), genotype=v.genotype),
                        )
                    )
                    patched.append(v)
                elif len(usable) == 1:
                    patched.append(v.model_copy(update=usable[0]))
                else:
                    # Still per authored row, and deliberately not converged with the compiler's twin,
                    # which S33 moved to one accumulated sentence per rsID with the real row total.
                    # This whole path is the deprecated `ensembl_cache` route, removed at 1.0; porting
                    # the accumulator here would duplicate it into a function that is going away, and
                    # the modules that reach it report `expanded_keys`/`expanded_rows` as `None`
                    # (not established) for the same reason.
                    warnings.append(
                        CodedWarning(
                            "rsid_expanded_to_multiple_loci",
                            expanded_to_multiple_loci(
                                subject=v.rsid,
                                loci=len(usable),
                                rows=len(usable),
                                where=" in Ensembl",
                                keying="one per locus, each keyed by its coordinate",
                                reader_note="A consumer can count them.",
                            ),
                        )
                    )
                    for index, locus in enumerate(usable):
                        # Redundant today (the function returns early above for any non-GRCh38 build),
                        # passed anyway — see the twin in `just_dna_compiler.resolution`.
                        key = derive_variant_key(
                            None,
                            locus["chrom"],
                            locus["start"],
                            locus["ref"],
                            locus["alts"],
                            build=genome_build,
                        )
                        # The expansion marker (RM87). Unlike the warning above, this half *is*
                        # converged with the compiler's twin, and it has to be: **digest parity
                        # between this path and the `resolution.csv` path is a documented guarantee**,
                        # and these two columns reach `weights.parquet`. Leaving them at their
                        # defaults here would make the deprecated path's artifact differ from the
                        # supported path's on the same module — which is how two round-trip tests
                        # caught it, since reverse writes a `resolution.csv` and the recompile then
                        # takes the other branch.
                        patched.append(
                            v.model_copy(
                                update={
                                    **locus,
                                    "variant_key": key,
                                    "locus_index": index,
                                    "locus_count": len(usable),
                                }
                            )
                        )
        elif v.rsid is None and v.chrom is not None:
            key = derive_variant_key(None, v.chrom, v.start, v.ref)
            probe = (v.chrom, v.start, v.ref, v.alts)
            if pos_to_rsid.get(probe) is not None:
                # Fill the rsid; the frozen variant_key stays the coordinate (no flip).
                patched.append(v.model_copy(update={"rsid": pos_to_rsid[probe]}))
            elif probe in pos_to_rsid:
                # Answered and withheld (RM438): several rsIDs host the row, or none does, and the
                # back-fill has already said which. Nothing to add here.
                patched.append(v)
            else:
                warnings.append(
                    CodedWarning(
                        "rsid_without_resolution_label",
                        # `reassurance=False` for the reason `rsid_unresolved` withholds its
                        # consequence two functions up (S61): "not an error" is a claim about how the
                        # run ends, and `lookup_variant`'s live leg has not run yet — it may still
                        # label this position.
                        without_resolution_label(
                            subject=f"Position {key}", searched="Ensembl", reassurance=False
                        ),
                    )
                )
                patched.append(v)
        else:
            patched.append(v)
    return patched, warnings


def lookup_loci(
    reference: Path,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    non_nucleotide: set[str] | None = None,
    *,
    rsid_index: Path | None = None,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """Public cache lookup the enricher uses to *build* a resolution table (0.5).

    Returns `(rsid -> [loci], (chrom,start,ref,alt) -> [candidate rsids], warnings)` from an injected
    Ensembl reference. The reverse map is **allele-aware** (matches the authored `alt` when given) and
    returns *all* candidate rsIDs at that exact allele — never a silent first-pick — so the caller can
    take a deterministic pick and flag a genuine multi-rsid allele as ambiguous. Both maps retain the
    requested spellings of rsIDs and positions. A failed core read raises `EnsemblReferenceUnavailable`
    with the DuckDB reason and repair instruction. Inject-only.

    `non_nucleotide`, when given, receives the rsIDs the snapshot holds with no nucleotide allele at
    any locus (RM271), so a caller can name them rather than read them out of the log (RM272).

    `rsid_index` is the `ensembl_rsid_index` lane's directory, for a host that passes its lanes' paths
    explicitly rather than through the environment (0.9, RM431; the registry's proxy, S154): beside
    `reference`, as `reference` is the Ensembl core's. Given, it is the only place looked in, never the
    environment; `None` keeps the lane's ladder (`$JUST_DNA_ENSEMBL_RSID_INDEX_CACHE`, else
    `<base>/ensembl_rsid_index`, no `.env` loaded). Either way an index is read only when it pins
    `reference`, and the answer is the scan's.
    """
    return lookup_loci_with_candidates(reference, rsids, positions, non_nucleotide, rsid_index=rsid_index)


@dataclass(frozen=True)
class RegionVariant:
    """One nucleotide ALT in its trimmed GRCh38 spelling, with the snapshot record's identifier."""

    id: str | None
    chrom: str
    start: int
    ref: str
    alt: str


@dataclass(frozen=True)
class RegionVariants:
    """The ordered prefix of a window and whether another distinct ALT row follows it."""

    rows: tuple[RegionVariant, ...]
    truncated: bool


type _FileStamp = tuple[int, int, int, int, int]
# Keep the latest generation per reference and contig.
_REGION_LOOKBACKS: dict[tuple[Path, str], tuple[tuple[_FileStamp, ...], int]] = {}
_REGION_LOOKBACK_LOCK = threading.Lock()


def _region_lookback(con: duckdb.DuckDBPyConnection, source: Path, contig: str) -> int:
    """The longest REF bounds the number of leading bases any ALT can lose."""

    def measure() -> int:
        row = con.execute(
            "SELECT coalesce(max(length(ref)), 0) FROM ensembl_variations WHERE chrom = ?", [contig]
        ).fetchone()
        if row is None:
            raise ValueError("Missing maximum reference length")
        length: int = row[0]
        return length

    with inspecting(source, EnsemblReferenceUnavailable):
        if source.is_dir():
            files = parquet_files(source)
        else:
            # A persisted view may read other files whose contents the database stamp cannot attest.
            if not con.execute(
                "SELECT 1 FROM duckdb_tables() WHERE table_name = 'ensembl_variations'"
            ).fetchone():
                return measure()
            files = [source]
            wal = source.with_suffix(source.suffix + ".wal")
            if wal.exists():
                files.append(wal)
        stamps = []
        for path in sorted(files):
            stat = path.stat()
            stamps.append((stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
        identity = tuple(stamps)
        key = (source.resolve(), contig)
    with _REGION_LOOKBACK_LOCK:
        cached = _REGION_LOOKBACKS.get(key)
    if cached is not None and cached[0] == identity:
        return cached[1]
    # Measured outside the lock: the lock guards the bookkeeping, never the scan (two callers racing on a
    # cold contig both measure, and either result is the same number).
    measured = measure()
    with _REGION_LOOKBACK_LOCK:
        _REGION_LOOKBACKS[key] = (identity, measured)
    return measured


def variants_in_region(
    reference: Path, chrom: str, start: int, end: int, *, limit: int = 10_000
) -> RegionVariants:
    """Read nucleotide ALTs whose trimmed 1-based start lies in the inclusive local GRCh38 window.

    The longest REF on the contig bounds how far upstream a stored record can trim into the window.
    Its length is cached per local file identity and contig. A persisted DuckDB view may depend on
    external files and is measured on each call. Return at most `limit` rows in trimmed-start,
    id, ALT order, with ref breaking ties. An unreadable core raises `EnsemblReferenceUnavailable`.
    A missing table or a missing column raises `EnsemblReferenceError`.
    """
    if start < 0:
        raise ValueError(f"start must be nonnegative (got {start})")
    if start > end:
        raise ValueError(f"start exceeds end ({start} > {end})")
    if limit < 1:
        raise ValueError(f"limit must be positive (got {limit})")

    contig = _CHROM.key(chrom)
    page_size = limit + 1
    ordered: list[RegionVariant] = []
    cursor: tuple[int, str | None, str | None, str | None] | None = None
    with reading_snapshot("ensembl", EnsemblReferenceUnavailable):
        con, source = _open_reference(reference)
        with con:
            stored_start = start - _region_lookback(con, source, contig)
            stored_end = end
            while True:
                after = "AND (start, id, alt, ref) > (?, ?, ?, ?)" if cursor else ""
                page = con.execute(
                    f"SELECT start, id, alt, ref FROM ensembl_variations WHERE chrom = ? AND start BETWEEN ? AND ? "
                    f"AND start + length(ref) >= ? {after} ORDER BY start, id, alt, ref LIMIT ?",
                    [contig, stored_start, stored_end, start, *(cursor or ()), page_size],
                ).fetchall()
                candidates = set(ordered)
                for pos, rsid, alt, ref in page:
                    placed = _placeable_alleles(ref, _snapshot_alleles(alt))
                    if placed is None:
                        continue
                    for locus in per_alt_loci((contig, pos, placed[0], a) for a in placed[1]):
                        trimmed, reference_base, alternates = locus["start"], locus["ref"], locus["alts"]
                        # Freshly trimmed loci have all three cells, unlike a resumed resolution.
                        if trimmed is None or reference_base is None or alternates is None:
                            raise TypeError("A trimmed region locus requires a start and both alleles")
                        if not start <= trimmed <= end:
                            continue
                        for allele in alternates.split(","):
                            candidates.add(RegionVariant(rsid, contig, trimmed, reference_base, allele))
                ordered = sorted(candidates, key=lambda r: (r.start, r.id is None, r.id, r.alt, r.ref))[
                    :page_size
                ]
                if len(page) < page_size:
                    break
                cursor = page[-1]
                stored_start = cursor[0]
                if len(ordered) > limit:
                    # Trimming can only advance a start. Finish any stored rows that could still precede
                    # the last returned ALT, including ties; the extra distinct row already proves truncation.
                    stored_end = min(stored_end, ordered[limit - 1].start)
                    if stored_start > stored_end:
                        break

    return RegionVariants(tuple(ordered[:limit]), len(ordered) > limit)


def lookup_loci_with_candidates(
    reference: Path,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    non_nucleotide: set[str] | None = None,
    candidate_loci: dict[
        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
    ]
    | None = None,
    *,
    rsid_index: Path | None = None,
    absent: set[str] | None = None,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """`lookup_loci`, plus each reverse candidate's alleles at its position into `candidate_loci` (RM438).

    What `enrich` calls, so its back-fill narrows the candidates by the row's alleles (`_hosting_rsids`)
    from the same query. The supplement drafter reads those alleles without filling an rsID.
    The simpler public signature `clinvar.lookup_loci` mirrors stays as it was.
    """
    with reading_snapshot("ensembl", EnsemblReferenceUnavailable), _connect(reference) as con:
        try:
            index_files = _rsid_index_beside(Path(reference), rsid_index) if rsids else None
        except LaneInspectionError as exc:
            raise EnsemblReferenceUnavailable(str(exc)) from exc
        return _loci_over(con, rsids, positions, non_nucleotide, candidate_loci, index_files, absent)


def _rebuild_instruction(index_dir: Path, *, build: bool = False, explicit: bool = False) -> str:
    """The command that (re)builds the index where the reader looks for it (`cache rebuild` writes `<out>/<lane>`).

    `cache prepare` never builds the index (it is built only when named, `CacheLane.named_only`), so the
    instruction is a rebuild into the index's own place: the builder withdraws `release.json` before it
    moves a file, and a reader in between scans. `build` words it for a place that holds no index yet.
    `explicit` is a place the caller passed (`lookup_loci(rsid_index=…)`): one not named for the lane is
    pointed at by passing it again, never by the environment, which such a host does not configure.
    """
    command = "just-dna-enricher cache rebuild --only ensembl_rsid_index"
    if index_dir.name == ENSEMBL_RSID_INDEX_SUBDIR:
        verb = "Build it" if build else "Rebuild it in place"
        return f"{verb} with `{command} --out {index_dir.parent}`."
    point = (
        f"pass <dir>/{ENSEMBL_RSID_INDEX_SUBDIR} as `rsid_index`"
        if explicit
        else f"point ${ENSEMBL_RSID_INDEX_CACHE_VAR} at <dir>/{ENSEMBL_RSID_INDEX_SUBDIR}"
    )
    return f"{'Build' if build else 'Rebuild'} it with `{command} --out <dir>` and {point}."


#: `(index, core)` pairs whose refusal was already logged: said once per process, not per lookup.
_REFUSED_INDEXES: set[tuple[Path, Path]] = set()
#: Set once a scan for want of an index has been noted (`_note_scan`): said once per process (RM431).
_SCAN_NOTED = threading.Event()
#: Makes `_note_scan`'s test-and-set one step, so two first lookups on two threads say it once.
_SCAN_NOTE_LOCK = threading.Lock()


def _note_scan(place: Path, reference: Path, *, explicit: bool = False) -> None:
    """Say once per process, at `info`, that rsIDs are scanned for want of an index, and how to build one.

    The pm's reading 2 (2026-11-18): the index is built only when named, so a host that never named it
    learns here that it exists. `info`, because a scan is a normal state on a host that chose not to pay
    the build, not a fault: the answers are the same, only slower.
    """
    with _SCAN_NOTE_LOCK:
        if _SCAN_NOTED.is_set():
            return
        _SCAN_NOTED.set()
    logger.info(
        "No rsID index was found at %s, so rsIDs in the Ensembl core at %s are looked up by scanning its whole "
        "`id` column. An index (the `ensembl_rsid_index` lane) makes each a pruned read, and it is built only "
        "when named. %s",
        place,
        reference,
        _rebuild_instruction(place, build=True, explicit=explicit),
    )


@LaneResolver
def _rsid_index_beside(reference: Path, explicit: Path | None = None) -> Path | None:
    """The rsID index's files (a glob) to read for `reference`'s rsIDs (RM431), or `None` to scan the core.

    The index is the `ensembl_rsid_index` lane's: at `explicit` when the caller passed one (and nowhere
    else), else found as its resolver finds it from the process environment
    (`$JUST_DNA_ENSEMBL_RSID_INDEX_CACHE`, else `<base>/ensembl_rsid_index`; the `.env` is not loaded
    here, as `lookup_loci` never loaded it). It is read only when its `release.json` pins this
    core (`ensembl_rsid_index_build.core_pin`: the release and the files its manifest attests); an index
    of another core is refused with a warning naming both and the rebuild, and the core is scanned. With
    no index there, the core is scanned and the first such lookup of the process says so at `info`, with
    the command that builds one where the reader looked (`_note_scan`). A core that cannot be pinned (no
    manifest, a `.duckdb` handed directly) is scanned with nothing said: no index could ever be its.
    """
    with inspecting(reference):
        current = core_pin(reference)
    if current is None:
        return None
    index_dir = resolve_ensembl_rsid_index_reference(explicit, load_dotenv_file=False)
    if index_dir is None:
        looked_in = str(explicit) if explicit is not None else os.getenv(ENSEMBL_RSID_INDEX_CACHE_VAR)
        _note_scan(
            Path(looked_in) if looked_in else default_ensembl_rsid_index_cache_dir(load_dotenv_file=False),
            reference,
            explicit=explicit is not None,
        )
        return None
    payload = index_dir / SNAPSHOT_DATA_DIRNAME / INDEX_GLOB
    # The one verdict `cache status` and `cache prepare` read too, so they call stale what is refused here.
    with inspecting(index_dir):
        moved = _moved_parent(index_dir, reference)
        if moved is None and any(path.match(payload.name) for path in entries(payload.parent)):
            return payload
    if (index_dir, reference) not in _REFUSED_INDEXES:
        _REFUSED_INDEXES.add((index_dir, reference))
        logger.warning(
            "The rsID index at %s was not built from the Ensembl core at %s (%s), so rsIDs are looked up by "
            "scanning the core. %s",
            index_dir,
            reference,
            moved or "it holds no index file",
            _rebuild_instruction(index_dir, explicit=explicit is not None),
        )
    return None


def _loci_over(
    con: duckdb.DuckDBPyConnection,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    non_nucleotide: set[str] | None = None,
    candidate_loci: dict[
        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
    ]
    | None = None,
    rsid_index: Path | None = None,
    absent: set[str] | None = None,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """The Ensembl reader's queries over a connection exposing `ensembl_variations`: the one copy (RM430).

    The local reader runs them over the snapshot's glob; a remote answer's rows run them through
    `_loci_from_rows`, so a lookup answered remotely is read by the same SQL as one answered from disk.
    `rsid_index` is the rsID index to bound the rsID query by (RM431), when one pins this core.
    """
    warnings: list[str] = []
    rsid_to_loci = (
        _lookup_positions_by_rsid(con, sorted(set(rsids)), warnings, non_nucleotide, rsid_index, absent)
        if rsids
        else {}
    )
    pos_candidates = (
        _lookup_rsid_candidates(con, "ensembl_variations", "id", positions, candidate_loci)
        if positions
        else {}
    )
    return rsid_to_loci, pos_candidates, warnings


#: The Ensembl snapshot's columns the readers read, and how a remote answer's rows are typed for them.
_ENSEMBL_READ_COLUMNS: tuple[tuple[str, str], ...] = (
    ("chrom", "VARCHAR"),
    ("start", "BIGINT"),
    ("ref", "VARCHAR"),
    ("alt", "VARCHAR"),
    ("id", "VARCHAR"),
)


def _rows_connection(
    name: str, columns: Sequence[tuple[str, str]], rows: Sequence[Mapping[str, object]]
) -> duckdb.DuckDBPyConnection:
    """An in-memory connection holding `rows` as table `name` with `columns`, for a reader's SQL (RM430).

    A remote answer is the snapshot's own rows; loading them under the view name the reader queries
    lets the reader's one copy of its SQL run over them unchanged. A column a row lacks is `NULL`.
    """
    con = duckdb.connect(":memory:")
    probe_table(con, name, columns, [tuple(row.get(column) for column, _ in columns) for row in rows])
    return con


def _typed_rows_connection(
    *tables: tuple[str, Sequence[tuple[str, str]], Sequence[Mapping[str, object]]],
) -> duckdb.DuckDBPyConnection:
    """`_rows_connection` for tables with list, boolean or floating-point columns (RM431).

    Each of `tables` is `(name, columns, rows)`. `probe_table` renders every cell as an integer or a
    quoted string, which is right for the scalar columns RM430's readers read and wrong for Open
    Targets' `rs_ids` (a list) or its `canonical` (a boolean). Here a table's rows go to duckdb as one
    JSON document, typed by `from_json` against `columns`, so a list stays a list and a `NULL` a
    `NULL`; one bound string, where a bound list of structs costs about 15 s per 20,000 rows in
    duckdb's Python binding (measured). A column a row lacks is `NULL`.
    """
    con = duckdb.connect(":memory:")
    try:
        for name, columns, rows in tables:
            shape = json.dumps(dict(columns)).replace("'", "''")
            document = json.dumps(
                [{column: row.get(column) for column, _ in columns} for row in rows], default=str
            )
            con.execute(
                f"CREATE TABLE {name} AS SELECT s.* FROM "
                f"(SELECT unnest(from_json(?::JSON, '[{shape}]')) AS s)",
                [document],
            )
    except BaseException:
        con.close()
        raise
    return con


def _loci_from_rows(
    rows: Sequence[Mapping[str, object]],
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """`lookup_loci`'s answer over a remote answer's rows rather than a snapshot directory (RM430)."""
    con = _rows_connection("ensembl_variations", _ENSEMBL_READ_COLUMNS, rows)
    try:
        return _loci_over(con, rsids, positions)
    finally:
        con.close()


def probe_table(
    con: duckdb.DuckDBPyConnection,
    name: str,
    columns: Sequence[tuple[str, str]],
    rows: Sequence[tuple[object, ...]],
) -> None:
    """Materialize `rows` into a TEMP table so a batch lookup can **hash-join** instead of OR-chaining.

    DuckDB cannot fold a disjunction of equality *conjunctions* into a hash probe, so
    `WHERE (chrom=? AND start=? AND ref=? AND alt=?) OR …` is evaluated against every row of the
    reference: the cost grows with `wanted × rows`, i.e. quadratically in the module. Measured on the
    4,431,781-record ClinVar snapshot with 5,000 alleles, same connection, identical output: **127 s**
    OR-chained against **0.13 s** joined. A gene panel of any real size simply does not finish — this
    is what made `enrich()` run two hours at 12% CPU with no I/O and look like a deadlock.

    A single-column list does **not** need this: `x IN (?, …)` is hashed and is already fast
    (`_lookup_positions_by_rsid`, `clinvar.citations_for`). What the planner does not do is fold
    `x = ? OR x = ? OR …` into that `IN` — same 4,793 genes cost 15.22 s OR-chained and 1.02 s as
    `IN` — so a single-column predicate is spelled `IN`, and only multi-column ones come here.

    **The rows are rendered as SQL literals, and that is deliberate — it is the whole speed-up.**
    The join itself is nearly free; what costs is handing 5,000 rows to DuckDB, and its Python
    parameter binding is where the time goes. Measured on the same snapshot and sample, from
    `WHERE`-clause to result: literal `VALUES` **0.21 s**, a composite-key `IN (?, …)` with scalar
    parameters **1.04 s**, a parameterized `UNNEST(?::VARCHAR[])` **3.51 s**, `executemany` **8.6 s**
    — against **88 s** for the OR-chain this replaces. So the obvious "fix" of parameterizing it back
    gives up most of the win; do not make that change without re-measuring. Values are escaped the
    same way `clinvar._connect` escapes the parquet path, and a numeric column is coerced through
    `int()` rather than quoted, so nothing reaches SQL unexamined.

    `columns` is `(name, sql_type)` pairs; an `INTEGER`/`BIGINT` column takes its value through
    `int()`, everything else is quoted. The table is replaced on each call so one connection can serve
    several probes. Callers keep their own `ORDER BY`: a join reorders nothing by itself, and emitted
    row order is digest-visible (Principle 7).
    """
    con.execute(f"DROP TABLE IF EXISTS {name}")
    declaration = ", ".join(f"{column} {sql_type}" for column, sql_type in columns)
    con.execute(f"CREATE TEMP TABLE {name} ({declaration})")
    if not rows:
        return
    numeric = [sql_type.upper() in _NUMERIC_SQL_TYPES for _, sql_type in columns]
    values = ", ".join(
        "("
        + ", ".join(_sql_literal(cell, is_numeric) for cell, is_numeric in zip(row, numeric, strict=True))
        + ")"
        for row in rows
    )
    con.execute(f"INSERT INTO {name} VALUES {values}")


#: SQL types `probe_table` renders unquoted, through `int()`.
_NUMERIC_SQL_TYPES = frozenset({"BIGINT", "INTEGER", "INT"})


def _sql_literal(cell: object, numeric: bool) -> str:
    """One cell as a SQL literal: NULL, an integer, or a single-quote-escaped string."""
    if cell is None:
        return "NULL"
    if numeric:
        if not isinstance(cell, (str, bytes, bytearray, SupportsInt, SupportsIndex)):
            raise TypeError(f"Expected a numeric SQL cell, found {type(cell).__name__}")
        return str(int(cell))
    return "'" + str(cell).replace("'", "''") + "'"


def _allele_spellings(
    alleles: Sequence[tuple[str, int, str, str]], chrom_compare: KeyCompare
) -> dict[tuple[str, int, str, str], list[tuple[str, int, str, str]]]:
    """Group allele probes by snapshot contig while retaining their requested dictionary keys."""
    asked: dict[tuple[str, int, str, str], list[tuple[str, int, str, str]]] = {}
    for allele in dict.fromkeys(alleles):
        chrom, start, ref, alt = allele
        asked.setdefault((chrom_compare.key(chrom), start, ref, alt), []).append(allele)
    return asked


def _lookup_rsid_candidates(
    con: duckdb.DuckDBPyConnection,
    table: str,
    id_col: str,
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    candidate_loci: dict[
        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
    ]
    | None = None,
    *,
    chrom_compare: KeyCompare = _CHROM,
) -> dict[tuple[str | None, int | None, str | None, str | None], list[str]]:
    """Allele-aware reverse lookup: `(chrom,start,ref,alt) -> sorted [candidate rsids]`.

    Matches the exact allele when `alt` is given (the fix for allele-blind back-fill: an insertion no
    longer inherits a co-located SNV's rsid), falls back to `(chrom,start,ref)` then `(chrom,start)`
    when the authored variant is less specific. Returns every distinct rsid found, so the caller flags
    a >1 result as ambiguous rather than guessing. Shared shape for the Ensembl (`id`) and ClinVar
    (`rsid`) tables — `id_col` selects which. `ORDER BY` keeps the candidate order deterministic (P7).

    `candidate_loci`, when given, receives each candidate's alleles at the position as the probe matched
    them, spelled per ALT (`per_alt_loci`), so a caller can narrow the candidates by a row's alleles with
    `_hosting_rsids` (RM438) without a second query.
    """
    uniq = list(dict.fromkeys(positions))
    concrete = {
        (form, start)
        for chrom, start, _, _ in uniq
        if chrom is not None and start is not None
        for form in (chrom, chrom_compare.key(chrom))
    }
    if not concrete:
        return {pt: [] for pt in uniq}
    probe_table(con, "_wanted_positions", [("chrom", "VARCHAR"), ("start", "BIGINT")], sorted(concrete))
    rows = con.execute(
        f"SELECT DISTINCT t.chrom, t.start, t.ref, t.alt, t.{id_col} FROM {table} t "
        f"JOIN _wanted_positions w ON t.chrom = w.chrom AND t.start = w.start "
        f"WHERE t.{id_col} LIKE 'rs%' "
        f"ORDER BY t.chrom, t.start, t.ref, t.alt, t.{id_col}"
    ).fetchall()
    by_pos: dict[tuple[str, int], list[tuple[str, str, str]]] = defaultdict(list)
    for chrom, start, ref, alt, rid in rows:
        by_pos[(chrom_compare.key(chrom), int(start))].append((str(ref), str(alt), str(rid)))
    result: dict[tuple[str | None, int | None, str | None, str | None], list[str]] = {}
    for chrom, start, ref, alt in uniq:
        cands: list[str] = []
        matched: dict[str, list[tuple[str, int, str, str]]] = {}
        # RM452: a probe with no start is no position, as one with no chrom is (`concrete` above).
        here = (chrom_compare.key(chrom), int(start)) if chrom is not None and start is not None else None
        for rref, ralt, rid in by_pos.get(here, []) if here is not None else []:
            if start is None or chrom is None:
                raise ValueError("Matched a probe without a position")
            placed = _placeable_alleles(rref, _snapshot_alleles(ralt))
            if placed is None:
                continue  # RM271: a row with no nucleotide allele names no variant to back-fill from
            # Membership, not equality: a multi-allelic snapshot row names several alleles in one
            # pipe-joined cell, and `!=` against the whole cell never matched any of them. Each allele
            # is matched as the row spells it and as `trim_allele` spells it alone (RM381): the split
            # repo pads every ALT of a site to one ref, so `16:23635706 GTT>GT` is a caller's `GT>G`.
            named = [
                ralt_one
                for ralt_one in placed[1]
                if _names_allele((int(start), ref, alt), (int(start), rref, ralt_one))
            ]
            if not named:
                continue
            if rid not in cands:  # rows already ordered by ... id
                cands.append(rid)
            matched.setdefault(rid, []).extend(
                (chrom_compare.key(chrom), int(start), placed[0], a) for a in named
            )
        result[(chrom, start, ref, alt)] = cands
        if candidate_loci is not None:
            candidate_loci[(chrom, start, ref, alt)] = {
                rid: [(lo["chrom"], lo["start"], lo["ref"], lo["alts"]) for lo in per_alt_loci(found)]
                for rid, found in matched.items()
            }
    return result


def _readable_alleles(cell: str | None) -> bool:
    """Whether every allele a genotype-shaped cell names is plain bases, so the hosting judgement can read it.

    `*`, a symbolic allele, a `.`, or anything the validators would not have let through is a call this
    tier cannot place, and an empty cell names nothing.
    """
    if not cell:
        return False
    called = split_genotype(cell)
    return bool(called) and all(ALLELE_PATTERN.match(a) for a in called)


def _lowest_rsid(candidates: list[str]) -> str:
    """Pick the lowest rs-number from a nonempty back-fill, keeping the lookup's provenance order.

    Snapshot lookups also accept nonnumeric labels starting with 'rs'. If none has a number,
    keep the first as before.
    """
    numbered = (rid for rid in candidates if _INDEXED_RSID.fullmatch(rid))
    return min(numbered, key=lambda rid: int(rid[2:]), default=candidates[0])


def _hosting_rsids(
    candidates: Mapping[str, Sequence[LocusSpelling]],
    ref: str | None,
    alts: str | None,
    genotypes: Sequence[str | None],
) -> list[str]:
    """A position's candidate rsIDs, narrowed to those whose alleles there can host the row (RM438).

    The one rule both position→rsID back-fills ask: `resolve_variants`'s `_lookup_rsids_by_position`,
    which withholds when more than one is left, and `enrich`'s assembly loop, which picks one and
    marks the row `ambiguous`. `candidates` maps each rsID to its loci at the position, in the order the
    lookup found them (`_lookup_rsid_candidates(candidate_loci=…)`), and that order is kept.

    What the row states is read in this order: its `alts` when stated (with its `ref`, so the alleles
    carry their frame), else every genotype the variant's rows author. An rsID is dropped only when the
    hosting judgement (`site_verdicts`, the RM381/RM382 predicate the forward direction asks) is a
    confident `False` for some readable genotype at every one of its loci; an undecided locus keeps it
    (Kleene). An allele the judgement cannot read (`*`, symbolic, unparseable, or no genotype at all)
    narrows nothing: withhold on unknown, never drop a candidate. Zero left is an answer, not an unknown:
    no rsID at the position can carry what the row says.
    """
    if alts:
        stated: list[str | None] = ["/".join([*([ref] if ref else []), *alts.split(",")])]
    else:
        stated = list(genotypes)
    readable = [cell for cell in stated if cell is not None and _readable_alleles(cell)]
    if not readable:
        return list(candidates)
    return [
        rsid
        for rsid, loci in candidates.items()
        if kleene_all(kleene_any(site_verdicts(cell, loci)) for cell in readable) is not False
    ]


def _probe_order(
    item: tuple[tuple[str | None, int, str | None, str | None], object],
) -> tuple[str, int, str, str]:
    """A total order over `(chrom, start, ref, alts)` probes that may hold `None` (warning order, P7)."""
    chrom, start, ref, alts = item[0]
    return (str(chrom), int(start), ref or "", alts or "")


def _names_allele(wanted: tuple[int, str | None, str | None], row: tuple[int, str, str]) -> bool:
    """Whether one snapshot allele `(start, ref, alt)` is the one a probe names, in either spelling (RM381).

    The probe's `ref`/`alt` may be absent (a less specific authored variant), and an absent half matches
    anything. The allele matches as the row spells it, or as `trim_allele` spells it alone, at the probe's
    position, so every nucleotide allele that matched as spelled still matches. A trimmed spelling whose
    start moved right of its row's (a substitution sharing the site's leading base, `TC>TTG` read as
    `C>TG` one base on) is not met: the probe joins rows at its own start.
    """
    start, ref, alt = wanted
    return any(
        s == start and (ref is None or r == ref) and (alt is None or a == alt)
        for s, r, a in {row, trim_allele(*row)}
    )


def _refs_named(start: int, ref: str, alt_cell: object) -> set[str]:
    """Every `ref` a snapshot row answers to at its own `start`: as spelled, and per ALT trimmed (RM381).

    For the two position→rsID readers below, which key on `chrom:start:ref`. A trimmed ALT whose spelling
    moved right of the row's `start` is not counted here: those readers fetch by the row's position.
    """
    placed = _placeable_alleles(ref, _snapshot_alleles(alt_cell))
    if placed is None:
        return set()
    return {ref} | {r for s, r, _ in (trim_allele(start, ref, a) for a in placed[1]) if s == start}


def _snapshot_alleles(cell: object) -> list[str]:
    """The alleles named by one snapshot `alt` cell.

    The old Ensembl repo records a multi-allelic site as a **single row whose `alt` is pipe-joined**
    (`A|C|T`); the split repo read since RM372 writes one row per ALT, every ALT of a site padded to one
    shared ref. Each allele is then spelled alone and regrouped by that spelling (`per_alt_loci`, RM381).
    Every other link in the chain — live Ensembl (`_loci_from_rest`), ClinVar, gnomAD — emits a
    comma-separated list, and that is the shape `ResolutionRow.alts` is written in.
    Normalizing here, at the one boundary where the snapshot is read, keeps a locus dict's `alts` in
    exactly one canonical form no matter which link produced it.

    This is load-bearing rather than cosmetic: `genotype_fits` (the shared allele-membership
    predicate) splits on commas only, so an un-normalized `A|C|T` collapsed to a single opaque
    "allele" and **every** genotype was judged unhostable — a cache-resolved `rs4244285` with the
    perfectly ordinary genotype `A/G` resolved to `not_found`. The reverse back-fill had the mirror
    bug: it compared the authored alt against the whole joined cell with `!=`, so an exact allele
    never matched a multi-allelic site.
    """
    return [a for a in re.split(r"[,|]", str(cell)) if a]


def _rsid_rows(
    con: duckdb.DuckDBPyConnection, rsids: list[str], rsid_index: Path | None
) -> list[tuple[str, str, int, str, str]]:
    """`(id, chrom, start, ref, alt)` for `rsids`, distinct, ordered by all five.

    With no index this is the scan it always was: every row group's `id` spans rs1 to rs9…, so nothing
    prunes. With one (RM431), the rsIDs of the `rs` + digits form are first located in the index (sorted
    by rsID, so a row group or two each), and the core is read only at those `(chrom, start)`, as
    literals so its position-sorted files prune; the `id` filter still decides which rows answer. An
    rsID the index does not hold is not in the core it pins, so it reads nothing. An `id` of another form
    is scanned for as before.
    """
    marks = ", ".join("?" for _ in rsids)
    select = "SELECT DISTINCT id, chrom, start, ref, alt FROM ensembl_variations"
    if rsid_index is None:
        return con.execute(
            f"{select} WHERE id IN ({marks}) ORDER BY id, chrom, start, ref, alt", rsids
        ).fetchall()
    indexed = [rsid for rsid in rsids if _INDEXED_RSID.fullmatch(rsid)]
    others = [rsid for rsid in rsids if not _INDEXED_RSID.fullmatch(rsid)]
    rows: list[tuple[str, str, int, str, str]] = []
    if others:
        rows.extend(
            con.execute(f"{select} WHERE id IN ({', '.join('?' for _ in others)})", others).fetchall()
        )
    if indexed:
        numbers = ", ".join(str(int(rsid[2:])) for rsid in indexed)
        try:
            located = con.execute(
                f"SELECT DISTINCT chrom, start FROM read_parquet(?) WHERE rs IN ({numbers})",
                [str(rsid_index)],
            ).fetchall()
        except duckdb.Error as exc:
            if not is_parquet_read_failure(exc):
                raise
            # An index being rebuilt in place loses its files for a moment; one that cannot be read is
            # no answer, so the core is scanned, as with no index.
            logger.warning("The rsID index %s could not be read (%s); scanning the core.", rsid_index, exc)
            return _rsid_rows(con, rsids, None)
        if located:
            # A core row with no `start` or no `chrom` is indexed with that cell empty, and the scan reads
            # it, so the bounded read must too: `IS NULL` beside the literals, never a dropped row.
            starts = sorted({int(start) for _, start in located if start is not None})
            chroms = sorted({str(chrom) for chrom, _ in located if chrom is not None})
            start_clause = " OR ".join(
                ([f"start IN ({', '.join(str(start) for start in starts)})"] if starts else [])
                + (["start IS NULL"] if any(start is None for _, start in located) else [])
            )
            chrom_clause = " OR ".join(
                (
                    [f"chrom IN ({', '.join(_sql_literal(chrom, False) for chrom in chroms)})"]
                    if chroms
                    else []
                )
                + (["chrom IS NULL"] if any(chrom is None for chrom, _ in located) else [])
            )
            rows.extend(
                con.execute(
                    f"{select} WHERE id IN ({', '.join('?' for _ in indexed)}) AND ({start_clause}) "
                    f"AND ({chrom_clause})",
                    indexed,
                ).fetchall()
            )
    # duckdb's order (NULLs last) for the merged rows, so the index changes nothing a caller sees.
    return sorted(
        set(rows), key=lambda row: tuple((cell is None, cell if cell is not None else "") for cell in row)
    )


#: The rsID spelling the index holds (`ensembl_rsid_index_build.RSID_PATTERN`).
_INDEXED_RSID = re.compile(r"rs[0-9]+")


def _lookup_positions_by_rsid(
    con: duckdb.DuckDBPyConnection,
    rsids: list[str],
    warnings: list[str],
    non_nucleotide: set[str] | None = None,
    rsid_index: Path | None = None,
    absent: set[str] | None = None,
) -> dict[str, list[ResolvedLocus]]:
    """Batch lookup: rsid -> [{chrom, start, ref, alts}, ...] (ALL loci, deterministically ordered).

    An rsid can map to several loci (paralogs, patch/haplotype scaffolds, PAR). Every locus is
    returned — the caller expands a one-to-many rsid into one row per locus rather than picking one
    (a silent "first-met" pick was non-deterministic and dropped real loci). A locus is one ALT
    spelling's `(chrom, start, ref)`, never the snapshot's padded group (RM381), and `per_alt_loci`
    sorts both the loci and their alts, so the emitted order is stable across runs (Principle 7)."""
    if not rsids:
        return {}
    asked = _ID.spellings(rsids)
    rows = _rsid_rows(con, sorted(asked), rsid_index) if asked else []
    if absent is not None:
        present = {row[0] for row in rows}
        absent.update(rs for rs in rsids if _ID.key(rs) not in present)
    alleles: dict[str, list[tuple[str, int, str, str]]] = defaultdict(list)
    unplaceable: set[str] = set()
    unpositioned: set[str] = set()
    for row_id, chrom, start, ref, alt in rows:
        if chrom is None or start is None:
            # RM452: a row naming the rsID with no place answers nothing about where it is. Left out,
            # never read as an answer, so the chain asks its next link; named once below.
            unpositioned.add(str(row_id))
            continue
        # `_snapshot_alleles` splits the old repo's pipe-joined cell; the split repo's rows are one ALT
        # each. RM271: an alt that is not bases (`<.>`, `<Y>`, an `N` run, empty) is dropped, and a row
        # whose `ref` is not bases or which keeps no alt places nothing.
        placed = _placeable_alleles(ref, _snapshot_alleles(alt))
        if placed is None:
            unplaceable.add(str(row_id))
            continue
        alleles[str(row_id)].extend((str(chrom), int(start), placed[0], a) for a in placed[1])
    # RM381: never grouped by the snapshot's `ref` in SQL. The split repo pads every ALT of a site to one
    # shared ref, so that group is a frame no caller writes (`GTT>G,GT,GTTT`); each ALT is trimmed to its
    # own spelling and regrouped by it, in both repos' shapes (`@snapshot-pipe-alt`).
    result: dict[str, list[ResolvedLocus]] = {rsid: per_alt_loci(found) for rsid, found in alleles.items()}
    if unpositioned - set(result):
        logger.warning(
            "%d rsID(s) are in the injected Ensembl snapshot only on rows with no chrom or start, so the "
            "snapshot places none of them and the next link is asked: %s (RM452)",
            len(unpositioned - set(result)),
            ", ".join(sorted(unpositioned - set(result))),
        )
    only_unplaceable = sorted(unplaceable - set(result))
    if non_nucleotide is not None:
        non_nucleotide.update(spelling for token in only_unplaceable for spelling in asked[token])
    if only_unplaceable:
        # In the snapshot, so "not in the injected snapshot" would be false; said once, not per rsID.
        logger.warning(
            "%d rsID(s) are in the injected Ensembl snapshot with no nucleotide allele at any locus "
            "(dbSNP records no variation there, or the allele is not bases), so none is placed: %s "
            "(RM271)",
            len(only_unplaceable),
            ", ".join(only_unplaceable),
        )
    for rsid in rsids:
        if _ID.key(rsid) not in result and _ID.key(rsid) not in unplaceable:
            # Two things this line must not do, and it did each of them in turn. It must not speak
            # for Ensembl — "in the injected snapshot", not "in Ensembl", because a partial snapshot
            # missing rs1799945 says nothing about the HFE H63D locus Ensembl serves at 6:26090951.
            # And it must not say what happens *next*: whether the position stays unset depends on a
            # live leg this function neither runs nor knows about, so at this point that answer is
            # genuinely unknown and the house rule is to withhold it rather than guess. The one
            # caller that reads these warnings states the consequence once, after both legs (S61).
            warnings.append(
                CodedWarning(
                    "rsid_unresolved",
                    unresolved_rsid(rsid, searched="the injected Ensembl snapshot"),
                )
            )
    return {spelling: loci for token, loci in result.items() for spelling in asked[token]}


@dataclass(frozen=True)
class PairCheck:
    """What the rsid↔coordinate comparison did, not just what it found (RM45).

    Same shape and same argument as `sequences.RefCheck`: the disagreements alone answer one of the
    two questions a reader has, and an empty list says three different things — every pair agreed, the
    reference had no record of any of them, or there was no reference at all. `subjects` is the
    denominator the check really ran over, `unknown` names the pairs it could not put the question for
    (an answered absence is not an agreement — S20), and `not_checked` carries a
    `VALID_VERIFICATION_SKIPS` key when the whole pass could not run.
    """

    disagreements: list[str] = field(default_factory=list)
    subjects: int = 0
    unknown: list[str] = field(default_factory=list)
    undecided: list[str] = field(default_factory=list)
    not_checked: str | None = None
    #: Pairs that disagree and whose disagreement the author has already answered in `overrides.csv`
    #: (RM136). **Inside `subjects` and outside `disagreements`**: the comparison ran and found a
    #: difference, so dropping it from the denominator would report a cleaner module than there is.
    #: What changes is only that the finding is not put to the author a second time.
    answered: int = 0


@dataclass(frozen=True)
class AlleleMismatch:
    """An rsID the source **has**, whose loci cannot host the authored genotype (S85).

    The state this records is not the one `status="not_found"` describes, and the two were
    indistinguishable in the artifact until this existed: the source was asked, it answered, and every
    locus it gave was rejected by the allele-aware filter. `not_found` says the source has no record
    of the rsID, which is a different fact and — here — a false one. Same distinction
    `unreachable_rsids` and `unconsulted_rsids` draw one branch over, arriving from a third direction:
    the asking succeeded and the *answer* did not match.

    Carried as a structured finding rather than spelled as a new `VALID_RESOLUTION_STATUS` member,
    because that vocabulary is a wire contract three tables share (`literature.csv` and
    `clinical_assertions.csv` read it too). S85 kept the `not_found` row beside it; RM382 removed that
    row for an rsID-only subject, since it asserted the absence this finding contradicts, and made a
    rejected answer a miss for the chain, so a finding here means every link that answered was rejected
    (`links`, in chain order). A later link's placement is recorded in `superseded_answers` instead.

    `strand_flip` is the one cause this tier can settle from the allele strings alone, and it is by
    far the most common: a paper's supplementary published against hg19 routinely spells the submitted
    strand, so its `G/A` meets GRCh38's `C/T`. `False` means *not established*, never *established
    otherwise* — an allele that cannot be complemented withholds it, and a reader must not invert it.
    """

    rsid: str
    genotype: str
    #: Every locus the source returned, `chrom:start ref>alts`, in the order it gave them.
    loci: tuple[str, ...] = ()
    #: The allele sets the source published, so the author can see what they were compared against.
    offered: tuple[str, ...] = ()
    #: Whether reading the genotype on the other strand is what makes it fit. See the class note.
    strand_flip: bool = False
    #: The links whose answers were rejected, in chain order (RM382): `loci` is their loci in the
    #: same order. Empty only for a finding built by hand.
    links: tuple[str, ...] = ()
    #: The later link that placed the rsID after every earlier answer was rejected (RM382), or `None`
    #: when no link could. Only `EnrichmentResult.superseded_answers` carries a non-`None` one.
    placed_by: str | None = None


#: The `resolution.csv` columns this comparison actually reads. An overlay `update` on one of them is
#: an answer to a coordinate disagreement; an update on `source` or `status` is not, which is the
#: per-field rule RM136 chose over the per-row one.
_COORDINATE_FIELDS: tuple[str, ...] = ("chrom", "start", "ref", "alts")


def _place(chrom: str | None, start: int | None) -> str:
    """One coordinate as `chrom:start`, contig spelling normalized (`chr10` and `10` are one place)."""
    return f"{normalize_chrom(chrom)}:{start}"


def coordinate_verdict(
    chrom: str | None,
    start: int | None,
    ref: str | None,
    loci: Sequence[ResolvedLocus],
    *,
    mint: Mint = no_mint,
    read_window: ReadWindow | None = None,
) -> bool | None:
    """Does the reference place this rsID where the row says? **Three-valued**, `hosting_verdict`'s shape.

    The per-row verdict behind both of this tier's rsid↔coordinate checks — the one `enrich()` puts
    against the injected snapshot and the deprecated DuckDB path's `_check_rsid_coord_consistency`
    below — so the two cannot drift into two readings of one question.

    * `True` — one of the rsID's loci sits at the authored coordinate, or the coordinate is another
      spelling of one of its events (`events.names_event`, RM375: an indel anchored elsewhere inside
      its repeat, settled against the reference).
    * `False` — every allele the loci name is a different event: a substitution elsewhere (it cannot
      slide, so no read is needed), or an indel whose every spelling the reference showed, all away
      from the authored position.
    * `None` — nothing here can tell: an indel with no reference read, a position inside an event's
      footprint that is no anchor, a padded `ref`. ClinVar's `X:634689 CAG>C` and Ensembl's
      `X:634690 AGAG>AG` are the same 2 bp deletion (RM31), and reporting one as a contradiction
      would be the false accusation that item exists to end.

    **One judge, not a rule of its own (RM375).** This used to answer `False` whenever every locus
    had a one-base `ref`, read as "a substitution" — which an insertion's anchor (`T>TG`) satisfies,
    so NUDT15's `rs761191455`, authored at the old snapshot's `48041104` and placed at `48041103` by the
    new one, was called a disagreement. The kind of an event is `events`' to say.

    Compared at **`chrom:start`**, not `chrom:start:ref`. Two reasons, and the first is what a
    CPIC-drafted module runs into: `ref` is optional on `HaplotypeRow`/`PharmVariantRow`, and
    `pgx_draft` writes exactly that shape, so keying on it renders `10:94781859:None` and a legal row
    can never match anything. The second is that a `ref` disagreeing with the reference is the
    *reference-allele* check's finding (`sequences.verify_reference_alleles`) — reporting it here too
    would give one defect two names, in the register the manifest publishes. The contig is normalized
    on both sides for the same class of reason: `chr10` and `10` are one place, and no PGx model runs
    the chrom validator that would have folded them together.

    Callers pass the loci the chain actually gathered and handle an **empty** list themselves: no
    record is a question never put, not an agreement, and collapsing the two is the S20 defect.
    """
    if not loci:
        return None
    if _place(chrom, start) in {_place(lo.get("chrom"), lo.get("start")) for lo in loci}:
        return True
    events = alleles_of(loci)
    if start is None or not events:
        return None
    return kleene_any(
        names_event(chrom, start, ref, None, e, mint=mint, read_window=read_window) for e in events
    )


def coordinate_disagreement(
    rsid: str,
    chrom: str | None,
    start: int | None,
    ref: str | None,
    loci: Sequence[ResolvedLocus],
) -> str | None:
    """The sentence for a `False` verdict above, or `None` for every other answer.

    A convenience for the caller that only reports contradictions; anything needing to tell an
    agreement from an undecided pair asks `coordinate_verdict` directly.
    """
    if coordinate_verdict(chrom, start, ref, loci) is not False:
        return None
    return disagreement_message(rsid, chrom, start, loci, ref=ref)


def disagreement_message(
    rsid: str, chrom: str | None, start: int | None, loci: Sequence[ResolvedLocus], *, ref: str | None = None
) -> str:
    """The sentence a `False` verdict is reported as, in one place so the two callers cannot drift.

    A Y coordinate that is the pseudoautosomal twin of a locus (same `ref` at the partner position) is
    read as that, not as a merge or another build (RM492): one place on two contigs, and the X spelling
    is the one to author. The verdict stays `False`, as the compiler's refusal does.
    """
    places = sorted({_place(lo.get("chrom"), lo.get("start")) for lo in loci})
    twin = pseudoautosomal_twin(
        chrom, start, ref, ((lo.get("chrom"), lo.get("start"), lo.get("ref")) for lo in loci)
    )
    reading = (
        pseudoautosomal_twin_reading(authored=_place(chrom, start), twin=f"{twin[0]}:{twin[1]}")
        if twin
        else "may be a dbSNP merge, or a coordinate from another build"
    )
    return f"{rsid} authored at {_place(chrom, start)}, but Ensembl maps {rsid} to {places} (reference disagreement — {reading})."


def check_rsid_coordinates(
    pairs: Sequence[tuple[str, str | None, int | None, str | None]],
    rsid_loci: Mapping[str, Sequence[ResolvedLocus]],
    answered: AbstractSet[tuple[str, str]] = frozenset(),
    *,
    mint: Mint = no_mint,
    read_window: ReadWindow | None = None,
) -> PairCheck:
    """Compare each authored `(rsid, chrom, start, ref)` pair against the loci that rsid resolves to.

    Takes the loci the caller's chain already gathered rather than opening anything, so the pass costs
    no lookup of its own and no egress: `enrich()` widens the batch it was already sending.

    **A pair is compared, unplaceable, or undecided, and only the first is a subject.** `unknown` is a
    pair whose rsID the reference has no record of — a question never put — and `undecided` is one
    where it has a record and the verdict is `None` (an indel, whose coordinate re-anchoring can move
    legitimately). Both stay outside `subjects`, so `findings/subjects` describes exactly the pairs a
    verdict was reached on, and both are named to the caller so what was *not* compared can be stated.

    **One direction only** — is the authored coordinate among the rsid's loci — where the deprecated
    path below also asks the converse (is the authored rsid among the ids at that position). The
    converse needs a position→id lookup at `chrom:start:ref` granularity, and the reverse map
    `enrich()` holds is **allele-exact**; asking it would report a disagreement whenever the authored
    ALT is spelled differently from the reference's, which is a false accusation about a row rather
    than a finding. The compiler's `resolution._verify` asks this same single direction over the
    injected table, which is what makes the two halves one question.

    **`answered` is the author's overlay, and a pair it names is counted rather than reported
    (RM136).** Until 0.7 an author who corrected a `resolution.csv` coordinate through `overrides.csv`
    — the mechanism RM124 built for exactly this — kept being told the same thing on every run, with no
    way to clear it and nothing saying the correction had been honoured one tier over. A pair is
    answered when the overlay `update`s **that row's own coordinate cell**, per field: correcting a
    coordinate silences this check and leaves an unrelated finding standing. Per *row* was the cheaper
    rule and was refused — it would silence findings the author never looked at, which is the
    silent-suppress hole the overlay's own design calls its worst case.

    **Answered is not agreed, and the count is what keeps that honest.** The pair leaves
    `disagreements` and stays in `subjects`, with `PairCheck.answered` recording how many. A reader
    still sees that the module and the source differ here; what changes is that the difference reads as
    *settled by the author* rather than as work owed. Dropping it from the denominator would report a
    cleaner module than there is — the silent-success shape this codebase keeps closing.
    """
    disagreements: list[str] = []
    unknown: list[str] = []
    undecided: list[str] = []
    subjects = 0
    answered_count = 0
    for rsid, chrom, start, ref in pairs:
        loci = rsid_loci.get(rsid) or []
        if not loci:
            unknown.append(rsid)
            continue
        verdict = coordinate_verdict(chrom, start, ref, loci, mint=mint, read_window=read_window)
        if verdict is None:
            # An indel spelling this tier cannot re-anchor. Outside `subjects` rather than inside it
            # with a clean bill — the rule `RefCheck` applies to a read that came back empty.
            undecided.append(rsid)
            continue
        subjects += 1
        if verdict is False:
            # The author's own answer to this exact difference, recorded rather than re-reported.
            # Keyed on the row's `variant_key` — the subject an overlay row names — and on the
            # coordinate cells this check actually compares, so an overlay correcting some other
            # column of the same row does not silence it.
            key = derive_variant_key(rsid, chrom, start, ref)
            if any((key, column) in answered for column in _COORDINATE_FIELDS):
                answered_count += 1
                continue
            disagreements.append(disagreement_message(rsid, chrom, start, loci, ref=ref))
    return PairCheck(
        disagreements=disagreements,
        subjects=subjects,
        unknown=unknown,
        undecided=undecided,
        answered=answered_count,
    )


def _check_rsid_coord_consistency(
    con: duckdb.DuckDBPyConnection, rows: list[VariantRow], warnings: list[str]
) -> None:
    """Warn (never fail) when an authored rsid↔coordinate pair disagrees with the injected reference.

    For each row carrying both an rsid and a coordinate: verify the coordinate is among the rsid's
    loci AND the rsid is among the coordinate's dbSNP ids. A contradiction is a warning (it may be a
    dbSNP merge or a reference-build difference); when the reference knows neither side, the pair is
    left unverified (skipped). Inject-only — the same reference the resolver already opened, no
    network (Constitution Principle 2).

    The first direction is `coordinate_disagreement` above, shared with the pass `enrich()` runs, so
    the two do not drift. The second stays here: it is the half `enrich()` declines to ask, for the
    reason `check_rsid_coordinates` records."""
    paired_ids: set[str] = set()
    for row in rows:
        if row.rsid is None:
            raise ValueError("Coordinate consistency requires a paired rsID")
        paired_ids.add(row.rsid)
    rsid_loci = _lookup_positions_by_rsid(con, list(paired_ids), [])
    positions = list({(r.chrom, r.start, r.ref) for r in rows})
    coord_ids = _lookup_rsid_sets_by_position(con, positions)

    for r in rows:
        if r.rsid is None:
            raise ValueError("Coordinate consistency requires a paired rsID")
        disagreement = coordinate_disagreement(
            r.rsid, r.chrom, r.start, r.ref, rsid_loci.get(r.rsid or "", [])
        )
        if disagreement is not None:
            warnings.append(CodedWarning("rsid_coordinate_disagrees", disagreement))
            continue
        coordkey = derive_variant_key(None, r.chrom, r.start, r.ref)
        ids = coord_ids.get(coordkey)
        if ids and r.rsid not in ids:
            warnings.append(
                CodedWarning(
                    "rsid_coordinate_disagrees",
                    coordinate_disagrees(
                        subject=coordkey,
                        authored=r.rsid or "",
                        reported=f"Ensembl reports {sorted(ids)} there",
                        reading="may be a dbSNP merge/build difference",
                    ),
                )
            )


def _lookup_rsid_sets_by_position(
    con: duckdb.DuckDBPyConnection,
    positions: list[tuple[str | None, int | None, str | None]],
) -> dict[str, set[str]]:
    """Batch lookup: `chrom:start:ref` -> set of dbSNP ids at that exact position."""
    concrete = [(c, s, ref) for c, s, ref in positions if c is not None and s is not None]
    if not concrete:
        return {}
    # By position, the ref compared below: a padded snapshot ref is not the spelling a probe names (RM381).
    places = sorted({(form, start) for chrom, start, _ in concrete for form in (chrom, _CHROM.key(chrom))})
    conditions = " OR ".join("(chrom = ? AND start = ?)" for _ in places)
    params: list[object] = []
    for chrom, start in places:
        params.extend([chrom, start])
    rows = con.execute(
        f"SELECT DISTINCT chrom, start, ref, alt, id FROM ensembl_variations "
        f"WHERE ({conditions}) AND id LIKE 'rs%'",
        params,
    ).fetchall()
    result: dict[str, set[str]] = defaultdict(set)
    for chrom, start, ref, alt, row_id in rows:
        # RM271 (no nucleotide allele, no ref answered) and RM381 (each ALT's own ref answers too).
        for named in _refs_named(int(start), str(ref), alt):
            result[derive_variant_key(None, chrom, start, named)].add(str(row_id))
    return dict(result)


def _lookup_rsids_by_position(
    con: duckdb.DuckDBPyConnection,
    subjects: Sequence[tuple[str | None, int | None, str | None, str | None, tuple[str | None, ...]]],
    warnings: list[str],
) -> dict[tuple[str | None, int | None, str | None, str | None], str | None]:
    """Batch back-fill for `resolve_variants`: `(chrom, start, ref, alts)` → the one rsID that hosts it.

    Each subject is `(chrom, start, ref, alts, genotypes)`, the genotypes every row of that variant
    authors. The candidates are `_lookup_rsid_candidates`' (allele-exact on a single stated ALT, else
    every rsID at `(chrom, start, ref)`, or at `(chrom, start)` with no `ref`), narrowed by
    `_hosting_rsids`, the rule `enrich` asks too (RM438). One left is attached. **More than one is
    withheld** with `rsid_ambiguous` naming every one: this path writes no table that could mark a pick,
    so a pick here is a silent guess, which is how S151's CYP2D6*4 row got the lexicographically first
    rsID at its position, a 16 bp insertion its `A/G` genotype cannot be. None left, with candidates
    there, is withheld with the no-label warning saying no rsID there can host the row. A subject with no
    candidate at all is absent from the answer, and the caller says so as before. A subject present with
    `None` was answered and withheld, and its warning is already written.
    """
    if not subjects:
        return {}
    probes = [
        (chrom, start, ref, alts if alts and "," not in alts else None)
        for chrom, start, ref, alts, _ in subjects
    ]
    found: dict[tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]] = {}
    _lookup_rsid_candidates(con, "ensembl_variations", "id", probes, candidate_loci=found)
    result: dict[tuple[str | None, int | None, str | None, str | None], str | None] = {}
    for (chrom, start, ref, alts, genotypes), probe in zip(subjects, probes, strict=True):
        candidates = found.get(probe, {})
        if not candidates:
            continue
        hosting = _hosting_rsids(candidates, ref, alts, genotypes)
        where = f"Position {derive_variant_key(None, chrom, start, ref)}" + (
            f" ({ref}>{alts})" if alts else ""
        )
        if len(hosting) == 1:
            result[(chrom, start, ref, alts)] = hosting[0]
        elif hosting:
            result[(chrom, start, ref, alts)] = None
            warnings.append(
                CodedWarning(
                    "rsid_ambiguous",
                    f"{where}: {len(hosting)} dbSNP ids can host the row ({', '.join(hosting)}), so the rsID "
                    "is withheld rather than picked; stating `alts`, or a genotype only one of them can "
                    "host, disambiguates.",
                )
            )
        else:
            result[(chrom, start, ref, alts)] = None
            warnings.append(
                CodedWarning(
                    "rsid_without_resolution_label",
                    without_resolution_label(
                        subject=where,
                        searched=(
                            f"Ensembl that can host the row's alleles ({', '.join(candidates)} "
                            f"{'is' if len(candidates) == 1 else 'are'} there, and cannot)"
                        ),
                        reassurance=False,
                    ),
                )
            )
    return result
