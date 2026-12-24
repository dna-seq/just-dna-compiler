"""Read dbSNP history in batches for identifier currency and for Ensembl snapshot misses."""

import logging
from collections import defaultdict
from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME
from pydantic.config import JsonValue

from just_dna_enricher.clingen_allele import anchor_indel
from just_dna_enricher.eutils import is_missing
from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import LaneInspectionError, inspected_release, occupied
from just_dna_enricher.locations import (
    DBSNP_HISTORY_BUILD,
    HISTORY_MERGED,
    HISTORY_UNSUPPORTED,
    dbsnp_history_place,
    resolve_dbsnp_history_reference,
)
from just_dna_enricher.resolver import _lowest_rsid, lookup_loci_with_candidates
from just_dna_enricher.sequences import ResolvedLocus, per_alt_loci
from just_dna_enricher.verification import examples

#: Offline lookup findings, grouped by their reason for the run.
logger = logging.getLogger(__name__)


@dataclass
class HistoryRecords:
    """The two history archives for the requested ids, read under one release label."""

    path: Path
    release: str
    merged: dict[str, list[str]]
    unsupported: dict[str, list[tuple[str | None, int | None, str | None, str | None]]]


#: The reason a withdrawal read off the lane's `unsupported` archive carries, the one wording offline placement
#: and the online rsID check (RM515) both write, so the two modes record one row.
UNSUPPORTED_REASON = "dbSNP classifies as unsupported"
_MERGED_UNSUPPORTED_REASON = "dbSNP merged it into an unsupported rsID"
_NO_CHROMOSOME_ALT = "unsupported record has no GRCh38 chromosome ALT"
_NO_ANCHOR = "unsupported indel needs a reference anchor"


@dataclass
class HistoryAnswers:
    """Historical placements, their identity transitions and the lookups left unanswered."""

    release: str | None = None
    loci: dict[str, list[ResolvedLocus]] = field(default_factory=dict)
    current: dict[str, str] = field(default_factory=dict)
    alternates: dict[str, str] = field(default_factory=dict)
    consulted: set[str] = field(default_factory=set)
    unanswered: set[str] = field(default_factory=set)
    withdrawn: set[str] = field(default_factory=set)
    resupport_undecided: set[str] = field(default_factory=set)


def _lookup(
    data: Path, ids: list[str], filename: str
) -> list[tuple[str, int | None] | tuple[str, str | None, int | None, str | None, str | None]]:
    """The lane's rows for each asked id, keyed by the id as asked.

    The table keys `rs` as a number, and an asked id is read as every other keyed reader reads one
    (`key_compare._rsid_token`: `334`, `RS334` and ` rs334` are `rs334`), so a bare number is the rsID it
    names. Before RM647 the join dropped the first two characters of whatever it was given, and `12345`
    answered rs345's record."""
    compare = lane_compare("dbsnp_history", Path(filename).stem, "rs")
    tokens = [compare.key(rsid) for rsid in ids]
    with duckdb.connect() as con:
        return con.execute(
            f"""SELECT asked.rsid, history.* EXCLUDE (rs)
               FROM read_parquet(?) history
               JOIN (SELECT unnest(?::VARCHAR[]) AS rsid, unnest(?::VARCHAR[]) AS token) asked
                 ON history.rs = {compare._sql_key("asked.token")}
               ORDER BY ALL""",
            [str(data / filename), ids, tokens],
        ).fetchall()


def _read_history(ids: list[str], dbsnp_history_cache: Path | None) -> HistoryRecords | None:
    """Read archive membership even for records whose last allele has no GRCh38 placement."""
    history = resolve_dbsnp_history_reference(dbsnp_history_cache)
    if history is None and occupied(place := dbsnp_history_place(dbsnp_history_cache)):
        # Status says occupied and prepare pulls over it, but this run cannot read it: a miss is
        # could-not-ask, so a re-derivation keeps a recorded placement (S181) rather than erasing it.
        raise LaneInspectionError(place, FileNotFoundError("the dbSNP history snapshot here is incomplete"))
    if history is None:
        return None
    release = inspected_release(history)
    if release is None or not release.dataset:
        raise ValueError(f"{history} lacks a readable release label")
    if release.source_release != str(DBSNP_HISTORY_BUILD):
        raise ValueError(
            f"history requires dbSNP build {DBSNP_HISTORY_BUILD}, {history} records {release.source_release}"
        )
    data = history / SNAPSHOT_DATA_DIRNAME
    merged: dict[str, list[str]] = defaultdict(list)
    for pair in _lookup(data, ids, HISTORY_MERGED):
        if len(pair) != 2:
            raise ValueError(f"Expected two merge columns, found {len(pair)}")
        rs, target = pair
        candidates = merged[rs]
        if target is not None:
            candidates.append(f"rs{target}")
    unsupported: dict[str, list[tuple[str | None, int | None, str | None, str | None]]] = defaultdict(list)
    # The builder already followed each merge to its final targets. Probe each id once,
    # even when the module cites both the old id and its target.
    probe = sorted(set(ids).union(*merged.values()))
    for placement in _lookup(data, probe, HISTORY_UNSUPPORTED):
        if len(placement) != 5:
            raise ValueError(f"Expected five placement columns, found {len(placement)}")
        rs, chrom, start, ref, alts = placement
        unsupported[rs].append((chrom, start, ref, alts))
    if inspected_release(history) != release:
        raise ValueError(f"{history} changed during the lookup")
    return HistoryRecords(history, release.dataset, merged, unsupported)


def currency_history(ids: list[str], dbsnp_history_cache: Path | None) -> HistoryRecords | None:
    """The history lane's records for the rsID currency check (RM515), or `None` when it cannot answer.

    `None` is the unknown arm: no lane installed, or a lane that could not be read (logged with the ids
    asked, capped). It is never "the lane lists none of these", which is a `HistoryRecords` with empty maps.
    """
    try:
        return _read_history(ids, dbsnp_history_cache)
    except (OSError, ValueError, duckdb.Error) as exc:
        logger.warning(
            "Currency check could not read dbSNP history for %d rsID(s): %s. %s",
            len(ids),
            examples(sorted(ids)),
            exc,
        )
        return None


def _lane_verdict(
    rsid: str,
    history: HistoryRecords | None,
    live: dict[str, JsonValue] | Exception | None,
) -> str | None:
    """Decide what the archive establishes given a placement and an esummary, outage or unasked id."""
    if history is None:
        return None
    if rsid in history.unsupported:
        if isinstance(live, dict) and not is_missing(live):
            if str(live.get("snp_id")) != rsid.removeprefix("rs"):
                return None  # The live record names a different, surviving id.
            if live.get("chrpos") or live.get("spdi"):
                return "resupported"
        # The archive establishes a withdrawal even when Ensembl places the id. D13 keeps
        # both facts until a newer live record places the id again.
        return "withdrawn"
    if rsid in history.merged:
        return "merged"
    return None


def _place(
    records: HistoryRecords,
    reference: Path | None,
    rsid_index: Path | None,
    prior: dict[str, str | None],
    read_base: Callable[[str, int], str | None],
    rejected: Callable[[str, list[ResolvedLocus]], bool],
    placed: Collection[str],
    recorded_live: Collection[str],
    *,
    withdrawals: Collection[str],
    withdrawals_only: bool = False,
) -> HistoryAnswers:
    result = place_unsupported(records, withdrawals, read_base, placed=placed, recorded_live=recorded_live)
    merged = {rs: records.merged[rs] for rs in prior if rs in records.merged}
    targets = sorted({t for candidates in merged.values() for t in candidates})
    places = {}
    if targets and reference is not None:
        try:
            places = lookup_loci_with_candidates(reference, targets, [], rsid_index=rsid_index)[0]
        except (OSError, ValueError, duckdb.Error) as exc:
            # A failed target lookup cannot establish that Ensembl places none of them.
            _report_unreadable(sorted(merged), exc)
            result.unanswered.update(merged)
            return result
    if not withdrawals_only:
        result.consulted.update(prior)
    reasons: dict[str, list[str]] = defaultdict(list)
    for rs, candidates in merged.items():
        available = {t: places[t] for t in candidates if t in places}
        if available and withdrawals_only:
            # Online the resolver and esummary already own ordinary merges.
            continue
        recorded = prior[rs]
        if not available and (archived := [t for t in candidates if t in records.unsupported]):
            if rs in recorded_live:
                result.resupport_undecided.add(rs)
                continue
            result.consulted.add(rs)
            result.withdrawn.add(rs)
            reasons[_MERGED_UNSUPPORTED_REASON].append(rs)
            loci_by_target = {t: _archived_loci(records, t, read_base) for t in archived}
            available = {t: loci for t, loci in loci_by_target.items() if loci}
            if not available:
                if None in loci_by_target.values():
                    result.unanswered.add(rs)
                    reasons[_NO_ANCHOR].append(rs)
                else:
                    reasons[_NO_CHROMOSOME_ALT].append(rs)
                    result.current[rs] = (
                        recorded if recorded is not None and recorded in archived else _lowest_rsid(archived)
                    )
                continue
        if not available:
            reason = (
                "no final merge target has a placement in the Ensembl snapshot"
                if candidates
                else "merge record names no final target"
            )
            reasons[reason].append(rs)
            continue
        # RM502 chooses among candidates the authored allele can use. If all are rejected the
        # assembly loop still receives the answer and emits its usual allele-mismatch finding.
        found = [t for t, loci in available.items() if not rejected(rs, loci)] or list(available)
        current = recorded if recorded is not None and recorded in found else _lowest_rsid(found)
        result.current[rs] = current
        result.loci[rs] = available[current]
        if len(found) > 1:
            result.alternates[rs] = ",".join(found)

    absent = prior.keys() - merged.keys() - records.unsupported.keys()
    if absent:
        reasons["absent from both dbSNP history archives"].extend(absent)
    _report(reasons)
    return result


def _report(reasons: dict[str, list[str]]) -> None:
    for reason, rsids in reasons.items():
        logger.warning("dbSNP history: %s (%d rsID(s): %s)", reason, len(rsids), examples(sorted(rsids)))


def place_unsupported(
    records: HistoryRecords,
    rsids: Collection[str],
    read_base: Callable[[str, int], str | None],
    *,
    placed: Collection[str] = (),
    recorded_live: Collection[str] = (),
) -> HistoryAnswers:
    """Use archived GRCh38 alleles for unsupported rsIDs without an Ensembl placement in either mode (RM515).

    Each such withdrawal gets its archived alleles where `read_base` can anchor them, and a record that
    cannot be placed is counted under its reason, never dropped. A recorded live answer that this run
    could not verify is returned separately so the caller can carry its rows.
    """
    # An older unsupported record cannot supersede a live verdict on file. Callers supply
    # recorded_live only when there was no live answer, even if Ensembl supplied the coordinate.
    undecided = records.unsupported.keys() & recorded_live
    rsids = [rs for rs in rsids if rs not in undecided]
    result = HistoryAnswers(
        release=records.release, consulted=set(rsids), withdrawn=set(rsids), resupport_undecided=undecided
    )
    reasons: dict[str, list[str]] = defaultdict(list)
    # A usable Ensembl placement already supplies the coordinate. Only the remaining
    # withdrawals need archived alleles (and, for indels, a reference anchor).
    unplaced = [rs for rs in rsids if rs not in placed]
    for rs in unplaced:
        loci = _archived_loci(records, rs, read_base)
        if loci is None:
            result.unanswered.add(rs)
        elif loci:
            result.loci[rs] = loci
        else:
            reasons[_NO_CHROMOSOME_ALT].append(rs)
    if result.unanswered:
        reasons[_NO_ANCHOR].extend(sorted(result.unanswered))
    if unplaced:
        reasons[UNSUPPORTED_REASON].extend(unplaced)
    _report(reasons)
    return result


def _archived_loci(
    records: HistoryRecords, rs: str, read_base: Callable[[str, int], str | None]
) -> list[ResolvedLocus] | None:
    """An empty list means no chromosome ALT. A missing anchor withholds the whole answer."""
    alleles: list[tuple[str, int, str, str]] = []
    for chrom, start, ref, alts in records.unsupported[rs]:
        if chrom is None or start is None or ref is None or alts is None:
            continue
        for alt in alts.split(","):
            allele = (chrom, start, ref, alt)
            if not ref or not alt:
                anchored = anchor_indel((chrom, start - 1, ref, alt), read_base)
                if anchored is None:
                    return None
                allele = anchored
            alleles.append(allele)
    return per_alt_loci(alleles) if alleles else []


def lookup_history(
    reference: Path | None,
    prior: dict[str, str | None],
    rsid_index: Path | None,
    read_base: Callable[[str, int], str | None],
    rejected: Callable[[str, list[ResolvedLocus]], bool],
    *,
    dbsnp_history_cache: Path | None = None,
    currency_ids: Collection[str] = (),
    placed: Collection[str] = (),
    recorded_live: Collection[str] = (),
) -> HistoryAnswers:
    """Check unsupported membership for all currency ids and resolve merge targets for snapshot misses."""
    ids = sorted(set(prior).union(currency_ids))
    try:
        history = _read_history(ids, dbsnp_history_cache)
        if history is None:
            logger.info("Resolution would have asked dbsnp_history about %d snapshot miss(es).", len(prior))
            # An explicitly requested snapshot owes an answer before a re-derivation can replace a row.
            return HistoryAnswers(unanswered=set(prior) if dbsnp_history_cache is not None else set())
        return _place(
            history,
            reference,
            rsid_index,
            prior,
            read_base,
            rejected,
            placed,
            recorded_live,
            withdrawals=[rs for rs in ids if rs in history.unsupported],
        )
    except (OSError, ValueError, duckdb.Error) as exc:
        _report_unreadable(ids, exc)
        return HistoryAnswers(unanswered=set(prior))


def _report_unreadable(ids: list[str], exc: Exception) -> None:
    logger.warning(
        "Resolution could not read dbSNP history for %d rsID(s): %s. %s",
        len(ids),
        examples(ids),
        exc,
    )
