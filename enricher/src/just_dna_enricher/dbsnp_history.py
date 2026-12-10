"""Batch the offline history lookup only over rsIDs absent from the Ensembl snapshot."""

import logging
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

from just_dna_enricher.clingen_allele import anchor_indel
from just_dna_enricher.lane_io import LaneInspectionError, inspected_release, occupied
from just_dna_enricher.locations import (
    DBSNP_HISTORY_BUILD,
    HISTORY_MERGED,
    HISTORY_UNSUPPORTED,
    dbsnp_history_place,
    resolve_dbsnp_history_reference,
)
from just_dna_enricher.resolver import _lookup_loci, _lowest_rsid
from just_dna_enricher.sequences import per_alt_loci
from just_dna_enricher.verification import examples

#: Offline lookup findings, grouped by their reason for the run.
logger = logging.getLogger(__name__)


@dataclass
class HistoryAnswers:
    """Historical placements, their identity transitions and the lookups left unanswered."""

    release: str | None = None
    loci: dict[str, list[dict]] = field(default_factory=dict)
    current: dict[str, str] = field(default_factory=dict)
    alternates: dict[str, str] = field(default_factory=dict)
    consulted: set[str] = field(default_factory=set)
    unanswered: set[str] = field(default_factory=set)


def _lookup(data: Path, ids: list[str], filename: str) -> list[tuple]:
    with duckdb.connect() as con:
        return con.execute(
            """SELECT asked.rsid, history.* EXCLUDE (rs)
               FROM read_parquet(?) history
               JOIN (SELECT unnest(?::VARCHAR[]) AS rsid) asked
                 ON history.rs = try_cast(substr(asked.rsid, 3) AS BIGINT)
               ORDER BY ALL""",
            [str(data / filename), ids],
        ).fetchall()


def _read(
    history: Path,
    reference: Path,
    rsid_index: Path | None,
    prior: dict[str, str | None],
    read_base: Callable[[str, int], str | None],
    rejected: Callable[[str, list[dict]], bool],
) -> HistoryAnswers:
    release = inspected_release(history)
    if release is None or not release.dataset:
        raise ValueError(f"{history} lacks a readable release label")
    if release.source_release != str(DBSNP_HISTORY_BUILD):
        raise ValueError(
            f"history requires dbSNP build {DBSNP_HISTORY_BUILD}, {history} records {release.source_release}"
        )
    result = HistoryAnswers(release=release.dataset, consulted=set(prior))
    data = history / SNAPSHOT_DATA_DIRNAME
    merged: dict[str, list[str]] = defaultdict(list)
    for rs, target in _lookup(data, list(prior), HISTORY_MERGED):
        candidates = merged[rs]
        if target is not None:
            candidates.append(f"rs{target}")
    targets = sorted({t for candidates in merged.values() for t in candidates})
    places = _lookup_loci(reference, targets, [], rsid_index=rsid_index)[0] if targets else {}
    reasons: dict[str, list[str]] = defaultdict(list)
    for rs, candidates in merged.items():
        found = [target for target in candidates if target in places]
        if not found:
            reason = (
                "no final merge target has a placement in the Ensembl snapshot"
                if candidates
                else "merge record names no final target"
            )
            reasons[reason].append(rs)
            continue
        # RM502 chooses among candidates the authored allele can use. If all are rejected the
        # assembly loop still receives the answer and emits its usual allele-mismatch finding.
        found = [t for t in found if not rejected(rs, places[t])] or found
        recorded = prior[rs]
        current = recorded if recorded is not None and recorded in found else _lowest_rsid(found)
        result.current[rs] = current
        result.loci[rs] = places[current]
        if len(found) > 1:
            result.alternates[rs] = ",".join(found)

    unsupported: dict[str, list[tuple[str, int, str, str]]] = defaultdict(list)
    seen = set(merged)
    for rs, chrom, start, ref, alts in _lookup(data, list(prior), HISTORY_UNSUPPORTED):
        seen.add(rs)
        if chrom is None:
            reasons["unsupported record has no GRCh38 chromosome ALT"].append(rs)
            continue
        for alt in alts.split(","):
            allele = (chrom, start, ref, alt)
            if not ref or not alt:
                anchored = anchor_indel((chrom, start - 1, ref, alt), read_base)
                if anchored is None:
                    result.unanswered.add(rs)
                    continue
                allele = anchored
            unsupported[rs].append(allele)
    for rs, alleles in unsupported.items():
        if rs not in result.unanswered:
            result.loci[rs] = per_alt_loci(alleles)
    if result.unanswered:
        reasons["unsupported indel needs a reference anchor"].extend(sorted(result.unanswered))
    withdrawn = result.loci.keys() - result.current.keys()
    if withdrawn:
        reasons["dbSNP classifies as unsupported"].extend(sorted(withdrawn))
    absent = prior.keys() - seen
    if absent:
        reasons["absent from both dbSNP history archives"].extend(absent)
    if inspected_release(history) != release:
        raise ValueError(f"{history} changed during the lookup")
    for reason, rsids in reasons.items():
        logger.warning("dbSNP history: %s (%d rsID(s): %s)", reason, len(rsids), examples(sorted(rsids)))
    return result


def lookup_history(
    reference: Path,
    prior: dict[str, str | None],
    rsid_index: Path | None,
    read_base: Callable[[str, int], str | None],
    rejected: Callable[[str, list[dict]], bool],
    *,
    dbsnp_history_cache: Path | None = None,
) -> HistoryAnswers:
    """Place Ensembl misses from installed dbSNP history, preserving unknowns on read failures."""
    try:
        history = resolve_dbsnp_history_reference.inspect(dbsnp_history_cache)
        if history is None and occupied(place := dbsnp_history_place(dbsnp_history_cache)):
            # Status says occupied and prepare pulls over it, but this run cannot read it: a miss is
            # could-not-ask, so a re-derivation keeps a recorded placement (S181) rather than erasing it.
            raise LaneInspectionError(
                place, FileNotFoundError("the dbSNP history snapshot here is incomplete")
            )
        if history is None:
            logger.info(
                "Offline resolution would have asked dbsnp_history about %d snapshot miss(es).", len(prior)
            )
            # An explicitly requested snapshot owes an answer before a re-derivation can replace a row.
            return HistoryAnswers(unanswered=set(prior) if dbsnp_history_cache is not None else set())
        return _read(history, reference, rsid_index, prior, read_base, rejected)
    except (OSError, ValueError, duckdb.Error) as exc:
        logger.warning(
            "Offline resolution could not read dbSNP history for %d rsID(s): %s. %s",
            len(prior),
            examples(sorted(prior)),
            exc,
        )
        return HistoryAnswers(unanswered=set(prior))
