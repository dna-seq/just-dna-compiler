"""Coverage at the boundary between recorded placements and source queries (RM744)."""

import logging
from collections.abc import Sequence

from just_dna_compiler.resolution import usable_loci
from just_dna_format.resolution import ResolutionRow

_logger = logging.getLogger(__name__)


def _source_loci(
    rows: Sequence[ResolutionRow],
    genome_build: str,
    *,
    pass_name: str,
    off_build: list[ResolutionRow] | None = None,
    off_primary: list[ResolutionRow] | None = None,
) -> list[ResolutionRow]:
    """Keep the compiler's order and decision. Account for exclusions without testing contig names."""
    placed = usable_loci(rows, genome_build)
    if len(placed) == len(rows):
        return placed
    kept = {id(row) for row in placed}
    omitted = []
    for row in rows:
        if id(row) in kept or row.status == "not_found" or row.chrom is None:
            continue
        if row.genome_build != genome_build:
            if off_build is not None:
                off_build.append(row)
        else:
            omitted.append(row)
    if omitted:
        _logger.warning(
            "%s: resolution.csv ignored %d locus row(s) off the GRCh38 primary assembly.",
            pass_name,
            len(omitted),
        )
        if off_primary is not None:
            off_primary.extend(omitted)
    return placed
