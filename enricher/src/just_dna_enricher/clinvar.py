"""ClinVar resolver link — the *core* half of the ClinVar reference (no polars, `duckdb` only).

`lookup_loci` mirrors `resolver.lookup_loci` exactly (same signature, same determinism discipline) so
`enrich()` treats the ClinVar cache and the Ensembl cache identically — a `rsid → [loci]` /
`pos → rsid` batch lookup over an injected parquet directory. **The resolver link** reads only
`chrom/start/ref/alt`; the snapshot's annotation columns (`clin_sig`, `gene`, `condition`, ...) stay
out of `resolution.csv`, because they are annotation rather than resolution facts (orthogonal axes,
Principle 5). Inject-only: the caller provisions the reference (`download.ensure_clinvar_snapshot` or
a local cache); this never fetches.

`lookup_clin_sig` is the second, separate reader over the same view: it serves the clinical
cross-check in `clinical.py`, which compares a module's authored `clin_sig` against ClinVar's. Keeping
it here (data access) and the comparison there (judgement) is the same split `sequences.py` draws
between reading bases and deciding what a disagreement means.

The snapshot ships as parquet only (built by `clinvar_build`, `[dev]`); there is no prebuilt
``.duckdb`` for ClinVar, so this connects a `read_parquet` view directly.
"""

import logging
from collections import defaultdict
from collections.abc import Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import TypedDict

import duckdb
from just_dna_compiler.resolution import LocusSpelling
from just_dna_format.snapshot import CLINVAR_DATASET_PREFIX as CLINVAR_DATASET_PREFIX
from just_dna_format.snapshot import clinvar_release_label, read_release, release_label

from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import parquet_directory, readable_file
from just_dna_enricher.locations import CITATIONS_DIRNAME
from just_dna_enricher.parquet_reads import SnapshotRow, reading_snapshot
from just_dna_enricher.resolver import (
    _allele_spellings,
    _lookup_rsid_candidates,
    _require_columns,
    _rows_connection,
    probe_table,
)
from just_dna_enricher.sequences import ResolvedLocus, per_alt_loci

logger = logging.getLogger(__name__)

_RSID = lane_compare("clinvar", "clinvar", "rsid")
_CHROM = lane_compare("clinvar", "clinvar", "chrom")
_GENE = lane_compare("clinvar", "clinvar", "gene")


class ClinVarReferenceError(FileNotFoundError):
    """Raised when a provided ClinVar reference has no usable parquet files."""


class ClinVarReferenceUnavailable(ClinVarReferenceError):
    """The local ClinVar snapshot could not be read during a locus or citation lookup."""


def clinvar_dataset_label(reference: Path | None) -> str | None:
    """Which ClinVar release a snapshot carries, as a `SourceRow.dataset` value (RM4).

    **One function, called by both sides.** `clinvar_draft` writes this label onto the licence row it
    records for the rows it copied out, and `clinical.tautology_reason` recomputes it from whatever
    snapshot the check is about to read and compares. Shared rather than mirrored for the reason
    `hosting_verdict` is shared: two spellings of one convention drift, and this drift would be
    silent — a writer and a reader disagreeing about the label do not fail, they simply never match,
    and a check quietly stops being skippable.

    Since 0.8 (RM303) the builder writes the label as `release.json`'s `dataset`, through
    `just_dna_format.snapshot.clinvar_release_label`: `clinvar_<##fileDate>`, else the digest of the
    bytes, which names the release exactly. A snapshot built before that carries only
    `clinvar_file_date`, and the snapshot model reads it through the same formula, so this is the
    generic label reader and old and new snapshots answer alike. One case the model cannot read, because
    nothing in the file says it is ClinVar's: a release with a digest and no `clinvar_file_date` key at
    all. This function knows the snapshot is ClinVar's, so it applies the formula there too. `None`
    when the snapshot cannot state its release at all — an unreadable or absent `release.json` is an
    unknown, and an unknown is withheld rather than written as a label something could match.
    """
    if reference is None:
        return None
    stated = release_label(Path(reference))
    if stated is not None:
        return stated
    release = read_release(Path(reference))
    if release is None or "dataset" in release.model_fields_set:
        return None
    digest = release.source_sha256 if isinstance(release.source_sha256, str) else None
    return clinvar_release_label(release.clinvar_file_date, digest)


#: The ClinVar snapshot's columns the loci and clinical readers read, typed for a remote answer's rows.
_LOCUS_READ_COLUMNS: tuple[tuple[str, str], ...] = (
    ("chrom", "VARCHAR"),
    ("start", "BIGINT"),
    ("ref", "VARCHAR"),
    ("alt", "VARCHAR"),
    ("rsid", "VARCHAR"),
)
_CLINVAR_READ_COLUMNS: tuple[tuple[str, str], ...] = (
    *_LOCUS_READ_COLUMNS,
    ("clin_sig", "VARCHAR"),
    ("clin_sig_raw", "VARCHAR"),
    ("review_status", "VARCHAR"),
    ("review_stars", "BIGINT"),
    ("condition", "VARCHAR"),
    ("variation_id", "VARCHAR"),
)


# A placement-only snapshot can answer loci without any clinical columns. The clinical
# query joins by allele alone, and only the local panel query reads the gene.
_LOCI_COLUMNS = frozenset(name for name, _ in _LOCUS_READ_COLUMNS)
_CLIN_SIG_COLUMNS = frozenset(name for name, _ in _CLINVAR_READ_COLUMNS) - {"rsid"}
_GENE_COLUMNS = (_CLIN_SIG_COLUMNS - {"clin_sig_raw"}) | _LOCI_COLUMNS | {"gene"}


def _connect(reference: Path, *, required: frozenset[str] = _LOCI_COLUMNS) -> duckdb.DuckDBPyConnection:
    """Open an in-memory connection exposing a `clinvar` view over the reference's parquet files."""
    reference = Path(reference)
    parquet_glob = parquet_directory(reference, ClinVarReferenceError)
    if parquet_glob is None:
        raise ClinVarReferenceError(f"no usable ClinVar parquet files at {reference}")
    # DuckDB can't bind a parameter inside CREATE VIEW ... read_parquet(). The pattern is a local
    # path from our own cache resolution, not user input; single-quote-escape it defensively.
    pattern = f"{parquet_glob}/*.parquet".replace("'", "''")
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE VIEW clinvar AS SELECT * FROM read_parquet('{pattern}')")
    _require_columns(
        con,
        table="clinvar",
        required=required,
        reference=reference,
        lane="clinvar",
        error=ClinVarReferenceError,
    )
    return con


def lookup_loci(
    reference: Path,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """`(rsid -> [loci], (chrom,start,ref,alt) -> [candidate rsids], warnings)` over ClinVar.

    Signature-identical to `resolver.lookup_loci`, so the enrich chain calls either link with the same
    code. The reverse map reuses `resolver._lookup_rsid_candidates` (allele-aware, all candidates) over
    the `clinvar` view's `rsid` column. Both maps retain the requested spellings of rsIDs and positions.
    A failed snapshot read raises `ClinVarReferenceUnavailable` with the DuckDB reason and repair instruction.
    Inject-only; never fetches.
    """
    return _lookup_loci(reference, rsids, positions)


def _lookup_loci(
    reference: Path,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    candidate_loci: dict[
        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
    ]
    | None = None,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """`lookup_loci`, plus each reverse candidate's alleles into `candidate_loci`: `resolver.lookup_loci_with_candidates`'s twin (RM438)."""
    with reading_snapshot("clinvar", ClinVarReferenceUnavailable), _connect(reference) as con:
        return _loci_over(con, rsids, positions, candidate_loci)


#: What a miss says was searched when the local snapshot was (`_lookup_positions_by_rsid`).
_INJECTED_SNAPSHOT = "the injected ClinVar snapshot"


def _loci_over(
    con: duckdb.DuckDBPyConnection,
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    candidate_loci: dict[
        tuple[str | None, int | None, str | None, str | None], dict[str, list[LocusSpelling]]
    ]
    | None = None,
    searched: str = _INJECTED_SNAPSHOT,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """The ClinVar loci queries over a connection exposing `clinvar`: the one copy (RM430)."""
    warnings: list[str] = []
    rsid_to_loci = _lookup_positions_by_rsid(con, sorted(set(rsids)), warnings, searched) if rsids else {}
    pos_candidates = (
        _lookup_rsid_candidates(con, "clinvar", "rsid", positions, candidate_loci, chrom_compare=_CHROM)
        if positions
        else {}
    )
    return rsid_to_loci, pos_candidates, warnings


def _loci_from_rows(
    rows: Sequence[Mapping[str, object]],
    rsids: list[str],
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    searched: str,
) -> tuple[
    dict[str, list[ResolvedLocus]],
    dict[tuple[str | None, int | None, str | None, str | None], list[str]],
    list[str],
]:
    """`lookup_loci`'s answer over a remote answer's rows; a miss names `searched` (RM430)."""
    con = _rows_connection("clinvar", _CLINVAR_READ_COLUMNS, rows)
    try:
        return _loci_over(con, rsids, positions, searched=searched)
    finally:
        con.close()


class ClinicalCall(TypedDict, total=False):
    """A ClinVar significance call and its review and condition fields."""

    clin_sig: str
    clin_sig_raw: str | None
    review_status: str | None
    review_stars: int | None
    condition: str | None
    variation_id: str | None


def _clin_sig_from_rows(
    rows: Sequence[Mapping[str, object]], alleles: list[tuple[str, int, str, str]]
) -> dict[tuple[str, int, str, str], list[ClinicalCall]]:
    """`lookup_clin_sig`'s answer over a remote answer's rows (RM430)."""
    if not alleles:
        return {}
    con = _rows_connection("clinvar", _CLINVAR_READ_COLUMNS, rows)
    try:
        return _clin_sig_over(con, alleles)
    finally:
        con.close()


def lookup_clin_sig(
    reference: Path,
    alleles: list[tuple[str, int, str, str]],
) -> dict[tuple[str, int, str, str], list[ClinicalCall]]:
    """`(chrom, start, ref, alt) -> [{clin_sig, clin_sig_raw, review_status, review_stars, ...}]`.

    Allele-exact by construction, and that is the whole point: an rsID is a *position/multi-allelic*
    tag, so one rsID at one locus can carry a pathogenic, a benign and an uncertain allele
    (`rs33922842` in HBB does exactly that). Looking up clinical significance by rsID would therefore
    manufacture disagreements out of ClinVar agreeing with itself.

    A list rather than a single record because ClinVar genuinely holds several submissions for one
    allele — different conditions, different review levels. Ordered by descending `review_stars` then
    `variation_id` so the best-reviewed record leads and the order is stable (Principle 7).
    """
    if not alleles:
        return {}
    con = _connect(reference, required=_CLIN_SIG_COLUMNS)
    try:
        return _clin_sig_over(con, alleles)
    finally:
        con.close()


def _clin_sig_over(
    con: duckdb.DuckDBPyConnection, alleles: list[tuple[str, int, str, str]]
) -> dict[tuple[str, int, str, str], list[ClinicalCall]]:
    """`lookup_clin_sig`'s query over a connection exposing `clinvar`: the one copy (RM430)."""
    asked = _allele_spellings(alleles, _CHROM)
    probe_table(
        con,
        "_wanted_alleles",
        [("chrom", "VARCHAR"), ("start", "BIGINT"), ("ref", "VARCHAR"), ("alt", "VARCHAR")],
        list(dict.fromkeys([*alleles, *asked])),
    )
    rows = con.execute(
        """
        SELECT c.chrom, c.start, c.ref, c.alt, c.clin_sig, c.clin_sig_raw, c.review_status,
               c.review_stars, c.condition, c.variation_id
        FROM clinvar c
        JOIN _wanted_alleles w
          ON c.chrom = w.chrom AND c.start = w.start AND c.ref = w.ref AND c.alt = w.alt
        ORDER BY c.chrom, c.start, c.ref, c.alt, c.review_stars DESC, c.variation_id
        """
    ).fetchall()
    result: dict[tuple[str, int, str, str], list[ClinicalCall]] = defaultdict(list)
    for chrom, start, ref, alt, clin_sig, raw, status, stars, condition, variation_id in rows:
        result[(_CHROM.key(chrom), int(start), str(ref), str(alt))].append(
            {
                "clin_sig": clin_sig,
                "clin_sig_raw": raw,
                "review_status": status,
                "review_stars": int(stars) if stars is not None else None,
                "condition": condition,
                "variation_id": variation_id,
            }
        )
    return {spelling: records for key, records in result.items() for spelling in asked[key]}


def _lookup_positions_by_rsid(
    con: duckdb.DuckDBPyConnection, rsids: list[str], warnings: list[str], searched: str = _INJECTED_SNAPSHOT
) -> dict[str, list[ResolvedLocus]]:
    """Batch lookup: rsid -> [{chrom, start, ref, alts}, ...] (all loci, deterministically ordered).

    Mirrors `resolver._lookup_positions_by_rsid`: every locus is returned so a one-to-many rsid
    expands to one row per locus, each ALT in its own spelling and regrouped by it
    (`sequences.per_alt_loci`, RM381), alts and loci sorted so the emitted order is stable (P7). ClinVar's
    VCF is already one minimal ALT per record (no record of the 2026-10 snapshot moved under the trim), so
    this is the shared mechanism rather than a repair: a reader that grouped by the source's `ref` would
    hand a padded multi-ALT frame on unexamined."""
    if not rsids:
        return {}
    asked = _RSID.spellings(rsids)
    placeholders = ", ".join("?" for _ in asked)
    rows = (
        con.execute(
            f"""
        SELECT DISTINCT rsid, chrom, start, ref, alt
        FROM clinvar
        WHERE rsid IN ({placeholders})
        ORDER BY rsid, chrom, start, ref, alt
        """,
            sorted(asked),
        ).fetchall()
        if asked
        else []
    )
    alleles: dict[str, list[tuple[str, int, str, str]]] = defaultdict(list)
    present: set[str] = set()
    for rsid, chrom, start, ref, alt in rows:
        present.add(rsid)
        if alt is not None:  # a record with no ALT places nothing, and is still not an absence
            alleles[rsid].append((str(chrom), int(start), str(ref), str(alt)))
    result = {rsid: per_alt_loci(found) for rsid, found in alleles.items()}
    for rsid in rsids:
        if _RSID.key(rsid) not in present:
            # `resolver.lookup_loci`'s twin, and it owes the same two silences: an injected snapshot
            # is what was searched, not ClinVar, and whether the position stays unset is the caller's
            # to state once every leg has run (S61). This half kept the older wording straight through
            # the pass that corrected the other one — signature-identical is not reviewed together.
            warnings.append(f"{rsid}: not in {searched}")
    return {spelling: loci for token, loci in result.items() for spelling in asked[token]}


def select_by_gene(
    reference: Path,
    genes: list[str],
    *,
    clin_sig: frozenset[str] | None = None,
    min_review_stars: int = 0,
) -> list[SnapshotRow]:
    """Rows for a gene panel: the third reader over the same view, serving the drafting provider.

    Kept here with the other two because this module owns the snapshot's schema; deciding what a row
    *means* for a module stays in `clinvar_draft`, the same data-access/judgement split `lookup_loci`
    and `clinical.py` already draw.

    `min_review_stars` is the honest quality dial for a panel — a 0-star "no assertion criteria"
    submission and a 3-star expert-panel review are not the same evidence, and a panel that mixes them
    silently is worse than one that says which floor it drew. Ordered deterministically so a re-draft
    appends nothing new (Principle 7): the emitted row order is authored order, and authored order is
    digest-visible.
    """
    wanted = _GENE.parameter(genes)
    if not wanted:
        return []
    con = _connect(reference, required=_GENE_COLUMNS)
    try:
        params: list[object] = [wanted]
        clause = _GENE.predicate("gene")
        if clin_sig:
            clause += f" AND clin_sig IN ({', '.join('?' for _ in clin_sig)})"
            params.extend(sorted(clin_sig))
        if min_review_stars:
            clause += " AND review_stars >= ?"
            params.append(min_review_stars)
        cursor = con.execute(
            f"""
            SELECT chrom, start, ref, alt, rsid, gene, clin_sig, review_status, review_stars,
                   condition, variation_id
            FROM clinvar
            WHERE {clause}
            ORDER BY gene, chrom, start, ref, alt, review_stars DESC, variation_id
            """,
            params,
        )
        columns = [d[0] for d in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
    finally:
        con.close()


# `CITATIONS_DIRNAME` comes from `locations`, where the snapshot layout lives so the builder, publisher,
# provisioner and reader cannot disagree about it. It is a sibling of `data/`, never inside it — `_connect`
# globs `data/*.parquet`, so a two-column citations file dropped in there unions with the variant parquet
# and breaks every query. Re-exported here because callers of this reader import it from here.


def citations_for(reference: Path, variation_ids: list[str]) -> dict[str, list[str]]:
    """`variation_id -> [pmid, ...]` from the optional citations table, or `{}` when absent.

    Optional on purpose: a snapshot built before `clinvar citations` existed is still a perfectly good
    resolver and cross-check reference, and refusing to read it would strand every existing cache. An
    absent table means "no citations available", which the caller reports — never "this variant has no
    literature", which would be a claim about ClinVar rather than about the file on disk.

    Ordered by pmid so a re-draft emits the same rows in the same order (Principle 7).
    """
    found: dict[str, list[str]] = defaultdict(list)
    for variation_id, pmid, _ in _citation_rows(reference, variation_ids, with_method=False):
        found[str(variation_id)].append(str(pmid))
    return dict(found)


def assertion_method_for(reference: Path, variation_ids: list[str]) -> dict[str, dict[str, str | None]]:
    """Look up the VCV role of each published PMID. Older tables leave every role unanswered."""
    found: dict[str, dict[str, str | None]] = defaultdict(dict)
    for variation_id, pmid, role in _citation_rows(reference, variation_ids, with_method=True):
        found[str(variation_id)][str(pmid)] = role
    return dict(found)


@contextmanager
def _reading_citations(reference: Path) -> Iterator[Path | None]:
    """Only absence makes this table optional. Keep the probe and the full query under one handler.

    Unlike a glob over the core, this is one known file. Even a DuckDB error without a filename
    (including a bad page behind a readable footer) leaves the optional question unanswered.
    """
    parquet = Path(reference) / CITATIONS_DIRNAME / "citations.parquet"
    try:
        yield parquet if readable_file(parquet) else None
    except (duckdb.Error, OSError) as exc:
        raise ClinVarReferenceUnavailable(f"ClinVar citations at {parquet}: {exc}") from exc


def _citation_rows(
    reference: Path, variation_ids: list[str], *, with_method: bool
) -> list[tuple[str, str, str | None]]:
    if not variation_ids:
        return []
    wanted = lane_compare("clinvar", "citations", "variation_id").parameter(variation_ids)
    if not wanted:
        return []
    with _reading_citations(reference) as parquet:
        if parquet is None:
            return []
        with duckdb.connect(":memory:") as con:
            pattern = str(parquet).replace("'", "''")
            role = "NULL"
            if with_method and "assertion_method" in con.read_parquet(str(parquet)).columns:
                role = "assertion_method"
            placeholders = ", ".join("?" for _ in wanted)
            return con.execute(
                f"""
                SELECT variation_id, pmid, {role} FROM read_parquet('{pattern}')
                WHERE variation_id IN ({placeholders})
                ORDER BY variation_id, pmid
                """,
                wanted,
            ).fetchall()


def _citation_breadth(reference: Path, pmids: Collection[str]) -> dict[str, int]:
    """`pmid -> how many variations ClinVar links it to`, read off the same citations table (RM494).

    The drafter's measure of how specific a paper is. A classification framework is cited by the
    submitter of every variant it was used on (ACMG/AMP 2015, `25741868`, is linked to 900,244
    variations in `clinvar_2026-11-15`), while a study of a variant is linked to a handful, and
    `var_citations.txt` carries no citation type to tell the two apart. Since RM495 a table built with
    ClinVar's VCV XML carries `assertion_method`, ClinVar's own per-link word, which the drafter reads
    first (`assertion_method_for`); this count still covers a table built without the XML, and the links
    whose role the XML leaves unanswered. A count is evidence about the paper, never a verdict: the
    drafter orders by it and reports it, and drops nothing for it. `{}` when the table is absent or nothing was asked, as `citations_for`.
    """
    wanted = sorted(set(pmids))
    if not wanted:
        return {}
    with _reading_citations(reference) as parquet:
        if parquet is None:
            return {}
        with duckdb.connect(":memory:") as con:
            pattern = str(parquet).replace("'", "''")
            placeholders = ", ".join("?" for _ in wanted)
            rows = con.execute(
                f"""
                SELECT pmid, count(DISTINCT variation_id) FROM read_parquet('{pattern}')
                WHERE pmid IN ({placeholders})
                GROUP BY pmid
                """,
                wanted,
            ).fetchall()
    return {str(pmid): int(count) for pmid, count in rows}
