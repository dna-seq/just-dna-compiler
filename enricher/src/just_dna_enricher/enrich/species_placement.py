"""An animal module's rsIDs, placed through Ensembl's own species (RM683 part 1).

`enrich` declines every human link for a module stating another species (RM667). Where the module's
assembly belongs to a species Ensembl serves (`ensembl_species.ENSEMBL_SPECIES`), this pass runs in their
place, and only for what it can answer: a subject naming an rsID and no coordinate. Everything else the
human chain does (pair verification, back-fill, ClinVar, gnomAD, dbSNP currency, VRS) stays declined.

Four outcomes, each said in its own words (`SpeciesLink.outcome`):

* `asked` — Ensembl serves the species on the module's own assembly. Each rsID is placed, answered
  absent (`not_found`), or withheld with its reason: unreachable, answered only on another assembly or
  off the table's chromosomes, an indel anchor that could not be read, or loci the authored genotype
  cannot host. A withheld rsID gets no row (`@unreachable-not-absent`, `@answered-is-not-absent`).
* `other_build` — Ensembl serves the species on another assembly. The build is declined by name and
  nothing is asked or lifted (`@published-identity-not-liftover`).
* `not_asked` — `--offline`. The `ensembl` snapshot lane is human, so no link can answer; the rsIDs are
  nobody-asked, never absent.
* `unreachable` — which assembly Ensembl serves could not be learned, so nothing was asked.

Only `asked` writes, and only under `write`: the other three leave every file as the decline did.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from just_dna_compiler.resolution import site_verdicts
from just_dna_format.alleles import strand_flip_explains
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spelling import ASSEMBLIES, module_taxon

from just_dna_enricher.enrich.leftovers import _leftovers
from just_dna_enricher.enrich.outcome import (
    _SPECIES_REASON_LABELS,
    EnrichmentError,
    EnrichmentResult,
    _subject_key,
)
from just_dna_enricher.enrich.releases import table_releases
from just_dna_enricher.enrich.resolution_csv import _write_resolution_csv
from just_dna_enricher.enrich.subjects import Subject, _deduplicated
from just_dna_enricher.ensembl_species import (
    EnsemblSpeciesClient,
    EnsemblSpeciesError,
    EnsemblSpeciesUnavailable,
    SpeciesLink,
    SpeciesPlacement,
    ensembl_species,
)
from just_dna_enricher.licensing import (
    _on_commit,
    record_table_sources,
    require_sources_file,
    resolution_authority,
    sidecar_path,
)
from just_dna_enricher.net import batched, could_not_ask_reason
from just_dna_enricher.pass_species import SpeciesDecline
from just_dna_enricher.resolver import AlleleMismatch
from just_dna_enricher.sequences import ResolvedLocus
from just_dna_enricher.verification import examples

#: This module's log channel; every warning here is one per run, aggregated by reason.
logger = logging.getLogger(__name__)

#: The link a species answer is recorded under. The same service as the human live link, so the same
#: `source` member and the same authority (`@source-vs-authority`); the species is the row's
#: `genome_build`, which the assembly table maps to exactly one taxon.
SPECIES_LINK = "ensembl-rest"

type _ClientFactory = Callable[[str, str], EnsemblSpeciesClient]


def _species_client(species: str, genome_build: str) -> EnsemblSpeciesClient:
    return EnsemblSpeciesClient(species=species, genome_build=genome_build)


def _unresolved_species_keys(
    subjects: Sequence[Subject], rows: Sequence[ResolutionRow], *, genome_build: str
) -> list[str]:
    """Both a species answer and a plain decline count positions only on the module's assembly."""
    placed = {
        merge_key(row)
        for row in rows
        if row.genome_build == genome_build and row.chrom is not None and row.start is not None
    }
    return [
        s.variant_key
        for s in subjects
        if (s.chrom is None or s.start is None) and _subject_key(s) not in placed
    ]


@dataclass(frozen=True)
class _Run:
    """What every outcome's result is built from: the subjects, the mode, the human decline, the species."""

    subjects: list[Subject]
    mode: str
    declined: SpeciesDecline | None
    species: str

    def result(
        self,
        link: SpeciesLink,
        rows: list[ResolutionRow],
        *,
        unconsulted: Sequence[str] = (),
        unreachable: Sequence[str] = (),
        unanchored: Sequence[str] = (),
        non_nucleotide: Sequence[str] = (),
        withheld: dict[str, list[str]] | None = None,
        partial: dict[str, list[str]] | None = None,
        mismatches: Sequence[AlleleMismatch] = (),
    ) -> EnrichmentResult:
        """The run's result, refused under `strict` while a subject is left with no position."""
        unresolved = _unresolved_species_keys(self.subjects, rows, genome_build=link.genome_build)
        if self.mode == "strict" and unresolved:
            raise EnrichmentError(
                f"strict enrichment: {len(unresolved)} variant(s) unresolved for this species "
                f"(Ensembl {self.species}, {link.outcome}). {examples(unresolved)}."
            )
        return EnrichmentResult(
            rows=rows,
            subjects=len(self.subjects),
            unresolved=unresolved,
            sources=sorted({r.source for r in rows if r.source}),
            mode=self.mode,
            declined=self.declined,
            species_link=link,
            unconsulted_rsids=list(unconsulted),
            unreachable_rsids=list(unreachable),
            unanchored_rsids=list(unanchored),
            non_nucleotide_rsids=list(non_nucleotide),
            withheld_rsids=withheld or {},
            partially_withheld_rsids=partial or {},
            allele_mismatches=list(mismatches),
        )


def place_species_rsids(
    spec_dir: Path,
    *,
    authored: Sequence[Subject],
    recorded_rows: list[ResolutionRow],
    genome_build: str,
    species_taxon: int,
    declined: SpeciesDecline | None,
    mode: str,
    offline: bool,
    write: bool,
    rederive: bool,
    rederive_subjects: frozenset[str] | None,
    client_factory: _ClientFactory | None = None,
) -> EnrichmentResult | None:
    """The run for an animal module on an Ensembl species, or `None` when this pass has nothing to say.

    `None` (the caller keeps RM667's plain decline) when the build is not a non-human assembly of the
    stated taxon (a `genome_build="GRCh38"` override on a dog spec stays declined), when the taxon has no
    Ensembl species, or when no subject asks for an rsID's coordinate.
    """
    species = ensembl_species(genome_build)
    if species is None or module_taxon(None, genome_build) != species_taxon:
        return None
    subjects = _deduplicated(authored)
    constraints: dict[str, list[str | None]] = {}
    for s in authored:
        constraints.setdefault(s.variant_key, []).append(s.constraint)
    # Keep every row for carry-forward. Only an answer on this assembly (including not_found)
    # covers the subject, and a targeted re-derivation sets its own scope even for gaps.
    existing: dict[RowKey, list[ResolutionRow]] = {}
    covered: set[RowKey] = set()
    for row in recorded_rows:
        key = merge_key(row)
        existing.setdefault(key, []).append(row)
        if not rederive and row.genome_build == genome_build:
            covered.add(key)
    asking = [
        s
        for s in subjects
        if s.rsid is not None
        and s.chrom is None
        and _subject_key(s) not in covered
        and (rederive_subjects is None or s.variant_key in rederive_subjects)
    ]
    rsids = list(dict.fromkeys(s.rsid for s in asking if s.rsid is not None))
    if not rsids:
        return None

    run = _Run(subjects, mode, declined, species)

    if offline:
        logger.warning(
            "Ensembl %s not asked: --offline, and the ensembl snapshot lane is human, so no link answers "
            "an animal's rsID. Nobody asked about %d rsID(s): %s.",
            species,
            len(rsids),
            examples(rsids),
        )
        return run.result(
            SpeciesLink(species, genome_build, None, "not_asked"), recorded_rows, unconsulted=rsids
        )

    client = (client_factory or _species_client)(species, genome_build)
    try:
        return _asked(
            spec_dir,
            client,
            species=species,
            genome_build=genome_build,
            accession=ASSEMBLIES[genome_build].accession,
            asking=asking,
            rsids=rsids,
            constraints=constraints,
            existing=existing,
            recorded_rows=recorded_rows,
            write=write,
            run=run,
        )
    finally:
        client.close()


def _asked(
    spec_dir: Path,
    client: EnsemblSpeciesClient,
    *,
    species: str,
    genome_build: str,
    accession: str | None,
    asking: list[Subject],
    rsids: list[str],
    constraints: dict[str, list[str | None]],
    existing: dict[RowKey, list[ResolutionRow]],
    recorded_rows: list[ResolutionRow],
    write: bool,
    run: "_Run",
) -> EnrichmentResult:
    try:
        served = client.served_assembly()
    except EnsemblSpeciesError as exc:
        reason = could_not_ask_reason(exc)
        logger.warning(
            "Ensembl %s not asked: which assembly it serves could not be learned (%s: %s). %d rsID(s) "
            "unreachable: %s.",
            species,
            reason,
            exc,
            len(rsids),
            examples(rsids),
        )
        return run.result(
            SpeciesLink(species, genome_build, None, "unreachable"), recorded_rows, unreachable=rsids
        )
    if served.name == genome_build and accession is not None and served.accession not in (None, accession):
        # The name is the build (the module's `genome_build`); an accession revision under one name is
        # noted, never a reason to decline a whole species.
        logger.warning(
            "Ensembl serves %s on %s under accession %s, where the assembly table records %s; placing on %s.",
            species,
            served.name,
            served.accession,
            accession,
            genome_build,
        )
    if served.name != genome_build:
        logger.warning(
            "Ensembl serves %s on %s (%s), not on this module's %s (%s): its %d rsID(s) are not placed, and "
            "nothing is lifted between builds (RM683). Author the coordinates on %s, or move the module to %s.",
            species,
            served.name,
            served.accession or "no accession stated",
            genome_build,
            accession or "no accession recorded",
            len(rsids),
            genome_build,
            served.name,
        )
        return run.result(SpeciesLink(species, genome_build, served.name, "other_build"), recorded_rows)

    # Fail on a placeholder licence table now, before the requests it would discard (S98, RM231).
    recorded_sources = require_sources_file(spec_dir, error=EnrichmentError) if write else []
    release = client.data_release()
    answers, unreachable = _ask(client, rsids)

    fresh: list[ResolutionRow] = []
    answered: set[RowKey] = set()
    # Keep the counts and foreign assembly names for the log, grouped within each reason.
    counts_by_label: dict[tuple[str, str], dict[str, int]] = {}
    unanchored: list[str] = []
    non_nucleotide: list[str] = []
    mismatches: list[AlleleMismatch] = []
    for s in asking:
        rsid = s.rsid
        if rsid is None:
            # `asking` keeps only subjects that carry an rsID; one without is a caller's defect, said
            # here rather than stripped under `python -O` (0.13 review C5).
            raise EnrichmentError(
                f"Ensembl {species} placement was handed {s.variant_key} with no rsID, though only "
                f"subjects carrying one are asked"
            )
        if rsid not in answers:
            continue
        placement = answers[rsid]
        key = _subject_key(s)
        if placement is None:
            answered.add(key)
            fresh.append(_row(s, genome_build, release, status="not_found"))
            continue
        loci = list(placement.loci)
        reasons = _withheld_reasons(placement)
        if not loci and placement.non_nucleotide and len(reasons) == 1:
            # Ensembl's own "no variation here" (RM271): permanent, so an answered absence.
            non_nucleotide.append(rsid)
            answered.add(key)
            fresh.append(_row(s, genome_build, release, status="not_found"))
            continue
        if not loci and placement.unanchored:
            unanchored.append(rsid)

        for reason, count in reasons.items():
            label = _reason_label(reason, placement, only=not loci and len(reasons) == 1)
            counts_by_label.setdefault((reason, label), {})[rsid] = count
        if not loci:
            continue
        hosted = _hosted(constraints.get(s.variant_key, [s.constraint]), loci)
        if not hosted:
            # Answered, and every locus rejected (RM382): the species has the rsID, so no `not_found`.
            answered.add(key)
            mismatches.append(_mismatch(rsid, s, loci))
            continue
        answered.add(key)
        fresh.extend(
            _row(s, genome_build, release, status="resolved", locus=locus, index=i)
            for i, locus in enumerate(hosted)
        )

    placed = {row.rsid for row in fresh if row.status == "resolved"}
    withheld: dict[str, set[str]] = {}
    anchor_only = set(unanchored)
    for (cause, reason), counts in sorted(counts_by_label.items()):
        withheld.setdefault(cause, set()).update(counts)
        if cause == "unanchored":
            # The dedicated warning below names rsIDs left without any locus.
            counts = {rsid: n for rsid, n in counts.items() if rsid not in anchor_only}
            if not counts:
                continue
        ids = sorted(counts)
        logger.warning(
            "Ensembl %s withheld %d %s on %s across %d rsID(s). Other loci are evaluated separately. "
            "An rsID with no placement on this assembly gets no new row. Examples: %s.",
            species,
            sum(counts.values()),
            reason,
            genome_build,
            len(ids),
            examples(ids),
        )
    if unanchored:
        logger.warning(
            "Ensembl %s placed %d rsID(s) only as indels whose anchor base on %s could not be read; no row is "
            "written, and a re-run may read it: %s.",
            species,
            len(unanchored),
            genome_build,
            examples(unanchored),
        )
    if mismatches:
        logger.warning(
            "Ensembl %s placed %d rsID(s) only at loci the authored genotype cannot host; no row is written: %s.",
            species,
            len(mismatches),
            examples([f"{m.rsid} {m.genotype} vs {', '.join(m.offered)}" for m in mismatches]),
        )
    if unreachable:
        transient = all(reason in {"unreachable", "retired"} for reason, _ in unreachable.values())
        causes = dict(sorted(unreachable.values(), reverse=True))
        logger.warning(
            "Ensembl %s could not be asked about %d rsID(s) (%s); no row is written, %s: %s.",
            species,
            len(unreachable),
            "; ".join(f"{reason}: {detail}" for reason, detail in sorted(causes.items())),
            "and a re-run may answer them"
            if transient
            else "and a re-run repeats a refusal until it is fixed",
            examples(sorted(unreachable)),
        )

    # Answered replaces its subject's rows. An unanswered subject keeps what it had
    # (`@rederive-never-shortens`), including one outside a targeted run, but only while still authored.
    unanswered = {_subject_key(s) for s in run.subjects} - answered
    carried = [row for key, rows in existing.items() if key in unanswered for row in rows]
    rows = sorted([*carried, *fresh], key=lambda r: (r.variant_key, r.locus_index))
    outcome = run.result(
        SpeciesLink(species, genome_build, served.name, "asked"),
        rows,
        unreachable=sorted(unreachable),
        unanchored=unanchored,
        non_nucleotide=non_nucleotide,
        withheld={key: sorted(ids - placed) for key, ids in sorted(withheld.items()) if ids - placed},
        partial={key: sorted(ids & placed) for key, ids in sorted(withheld.items()) if ids & placed},
        mismatches=mismatches,
    )
    if write:
        # As on the human path, a deleted variant's hand placement belongs only in the file,
        # never in the result, the strict gate or the releases credited to this run (RM701).
        leftovers = _leftovers(recorded_rows, run.subjects)
        leftovers.report()
        carried_ids = {id(row) for row in carried}
        _write_resolution_csv(
            sorted([*rows, *leftovers.kept], key=lambda r: (r.variant_key, r.locus_index))
            if leftovers.kept
            else rows,
            sidecar_path(spec_dir, "resolution.csv", error=EnrichmentError),
            before_commit=_on_commit(
                lambda: record_table_sources(
                    table_releases(
                        rows,
                        carried=carried_ids,
                        witness_release={},
                        recorded={r.source: r.dataset for r in recorded_sources if r.layer == "resolution"},
                    ),
                    "resolution",
                    spec_dir,
                    error=EnrichmentError,
                    answered_every_row=False,
                )
            ),
        )
    return outcome


def _cause(exc: EnsemblSpeciesError) -> tuple[str, str]:
    """`(reason, detail)`: an outage or a retired route is `could_not_ask_reason`'s; anything else Ensembl
    answered and this client could not use (a 404, a 400 naming no absence, an unreadable record) is
    `refused`, which a re-run repeats."""
    reason = could_not_ask_reason(exc) if isinstance(exc, EnsemblSpeciesUnavailable) else "refused"
    return reason, str(exc)


def _ask(
    client: EnsemblSpeciesClient, rsids: list[str]
) -> tuple[dict[str, SpeciesPlacement | None], dict[str, tuple[str, str]]]:
    """Every rsID's answer (`None` = answered absent), and `(reason, detail)` for each one not answered."""
    answers: dict[str, SpeciesPlacement | None] = {}
    unreachable: dict[str, tuple[str, str]] = {}
    for chunk in batched(rsids, client.batch_size):
        try:
            records = client.variations(chunk) if len(chunk) > 1 else {}
        except EnsemblSpeciesError as exc:
            unreachable.update(dict.fromkeys(chunk, _cause(exc)))
            continue
        for rsid in chunk:
            try:
                # A batch omission does not say why, so it is asked by GET for its verdict.
                answers[rsid] = client.placement(records[rsid]) if rsid in records else client.place(rsid)
            except EnsemblSpeciesError as exc:
                unreachable[rsid] = _cause(exc)
    return answers, unreachable


def _reason_label(reason: str, placement: SpeciesPlacement, *, only: bool) -> str:
    if reason != "other_assembly":
        return _SPECIES_REASON_LABELS[reason]
    assemblies = placement.other_assemblies
    suffix = " only" if only else ""
    return f"rsID(s) mapped on {examples(assemblies)}{suffix} ({len(assemblies)} assembly names)"


def _withheld_reasons(placement: SpeciesPlacement) -> dict[str, int]:
    """Count failures on this assembly independently. Other assemblies matter only if no locus survives."""
    counts = {
        "off_contig": placement.off_contig,
        "other_strand": placement.other_strand,
        "ref_mismatch": placement.ref_mismatch,
        "ref_unreadable": placement.ref_unreadable,
        "non_nucleotide": placement.non_nucleotide,
        "unanchored": placement.unanchored,
    }
    if not placement.loci and placement.other_assemblies:
        # The client records distinct foreign assemblies, not a count of foreign mappings.
        counts["other_assembly"] = 1
    if not placement.loci and not any(counts.values()):
        counts["no_mapping"] = 1
    return {reason: count for reason, count in counts.items() if count}


def _hosted(constraints: list[str | None], loci: list[ResolvedLocus]) -> list[ResolvedLocus]:
    """The loci some subject of the key can host or leaves undecided; every locus with no constraint."""
    keep = [False] * len(loci)
    spelled = [(lo.get("chrom"), lo.get("start"), lo.get("ref"), lo.get("alts")) for lo in loci]
    for constraint in constraints:
        if constraint is None:
            return loci
        for i, verdict in enumerate(site_verdicts(constraint, spelled)):
            keep[i] = keep[i] or verdict is not False
    return [lo for lo, kept in zip(loci, keep, strict=True) if kept]


def _mismatch(rsid: str, s: Subject, loci: list[ResolvedLocus]) -> AlleleMismatch:
    """`rsid` is `s.rsid`, already checked present by the one caller."""
    return AlleleMismatch(
        rsid=rsid,
        genotype=s.constraint or "",
        loci=tuple(f"{lo.get('chrom')}:{lo.get('start')} {lo.get('ref')}>{lo.get('alts')}" for lo in loci),
        offered=tuple(f"{lo.get('ref')}>{lo.get('alts')}" for lo in loci),
        strand_flip=s.constraint is not None
        and any(strand_flip_explains(s.constraint, lo.get("ref"), lo.get("alts")) for lo in loci),
        links=(SPECIES_LINK,),
    )


def _row(
    s: Subject,
    genome_build: str,
    release: str | None,
    *,
    status: str,
    locus: ResolvedLocus | None = None,
    index: int = 0,
) -> ResolutionRow:
    placed: ResolvedLocus = locus if locus is not None else {"chrom": None, "start": None}
    return ResolutionRow(
        variant_key=s.variant_key,
        rsid=s.rsid,
        chrom=placed.get("chrom"),
        start=placed.get("start"),
        ref=placed.get("ref"),
        alts=placed.get("alts"),
        genome_build=genome_build,
        locus_index=index,
        source=SPECIES_LINK,
        authority=resolution_authority(SPECIES_LINK),
        source_release=release,
        status=status,
    )
