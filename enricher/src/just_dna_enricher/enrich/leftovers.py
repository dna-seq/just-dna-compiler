"""The recorded `resolution.csv` rows whose variant is no subject of the module, sorted for the write (RM569).

Shared by the human placement pass in `orchestration` and the species pass in `species_placement` (RM701), so a
deleted variant's rows leave the table by one rule on both. It lives apart from both because `orchestration`
imports the species pass.
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass

from just_dna_format.keys import RowKey, merge_key
from just_dna_format.resolution import ResolutionRow

from just_dna_enricher.enrich.outcome import _subject_key
from just_dna_enricher.enrich.subjects import Subject
from just_dna_enricher.verification import examples

#: The enrich run's own logger, so these lines read as they did from `orchestration`.
logger = logging.getLogger("just_dna_enricher.enrich")


#: The `source` of a row a person placed: the author's work, which no source can give back (RM569).
_MANUAL = "manual"


@dataclass(frozen=True)
class _Leftovers:
    """The recorded `resolution.csv` rows whose variant is no subject of the module (RM569).

    The assembly loop walks the subjects, so none of these reaches the table through it. `kept` are the
    `source=manual` rows of a variant no table names: a person's work, carried as they are
    (`@sidecar-authoritative`). `dropped` are every other row of such a variant, which a run places again
    if the variant returns. `rekeyed` are the rows of a variant the module does name, under another key (a
    coordinate-keyed row whose rsID a table now authors), each beside the key its subject has now: the
    run asks about that subject and writes its answer, and two placements of one variant could contradict
    each other, so these go too, `manual` ones included.

    **None of them is in `out`, and no check, id, count or new licence row may come from one**: they are
    about a variant the module does not contain. `kept` joins the table at the write and nowhere else.
    A source it still names keeps its existing licence row there (RM597).
    """

    kept: tuple[ResolutionRow, ...]
    dropped: tuple[ResolutionRow, ...]
    rekeyed: tuple[tuple[ResolutionRow, str], ...]

    def report(self) -> None:
        """Say what the write does with them, the kept rows apart from the dropped.

        The kept line is a property of the module and its table, so it fires on every lap that writes;
        the dropped one only on the lap that drops (`@lap-stable-means-a-property-of-the-module`).
        """
        clauses: list[str] = []
        if self.dropped:
            variants = list(dict.fromkeys(row.variant_key for row in self.dropped))
            clauses.append(
                f"{len(self.dropped)} row(s) for {len(variants)} variant(s) no table in this module names, "
                f"which a run places again if the variant returns: {examples(variants)}"
            )
        for kind, by_hand in (("`source=manual` row(s)", True), ("row(s)", False)):
            moved = [
                f"{_placement(row)}, now keyed {key}"
                for row, key in self.rekeyed
                if (row.source == _MANUAL) is by_hand
            ]
            if moved:
                clauses.append(
                    f"{len(moved)} {kind} filed under a key the module no longer uses for their variant, "
                    f"which is asked about under its present key instead: {examples(moved)}"
                )
        if clauses:
            logger.warning("Left out of resolution.csv: %s.", "; ".join(clauses))
        if self.kept:
            variants = list(dict.fromkeys(row.variant_key for row in self.kept))
            logger.warning(
                "Kept in resolution.csv: %d `source=manual` row(s) for %d variant(s) no table in this module "
                "names: %s. No run removes one, so delete it yourself if its variant is gone for good.",
                len(self.kept),
                len(variants),
                examples(variants),
            )


def _placement(row: ResolutionRow) -> str:
    """A row as its author would type it again: the key, and the locus where it states one."""
    if row.chrom is None or row.start is None:
        return row.variant_key
    return f"{row.variant_key} ({row.chrom}:{row.start} {row.ref or '?'}>{row.alts or '?'})"


def _leftovers(recorded: Iterable[ResolutionRow], subjects: Iterable[Subject]) -> _Leftovers:
    """Sort out the recorded rows no subject is keyed by. See `_Leftovers`.

    **A variant is the module's when its `variant_key` or its `rsid` is one a subject carries**, the rule
    the validator's orphan warning reads (`ModuleSubjects.carries`), so the two name the same rows; a
    test holds them to it. Judged row by row: a `manual` locus of a key that also holds machine rows is
    kept, and the machine rows beside it are dropped like any other.
    """
    present: dict[str, str] = {}
    in_scope: set[RowKey] = set()
    for subject in subjects:
        in_scope.add(_subject_key(subject))
        for name in (subject.variant_key, subject.rsid):
            if name:
                present.setdefault(name, subject.variant_key)
    kept: list[ResolutionRow] = []
    dropped: list[ResolutionRow] = []
    rekeyed: list[tuple[ResolutionRow, str]] = []
    for row in recorded:
        if merge_key(row) in in_scope:
            continue
        now = present.get(row.variant_key) or (present.get(row.rsid) if row.rsid else None)
        if now is not None:
            rekeyed.append((row, now))
        elif row.source == _MANUAL:
            kept.append(row)
        else:
            dropped.append(row)
    return _Leftovers(tuple(kept), tuple(dropped), tuple(rekeyed))
