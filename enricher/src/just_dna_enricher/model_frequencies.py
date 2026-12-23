"""Identify scoring alleles for the gnomAD pass and compare stated training frequencies."""

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.fact_checks import relatively_close
from just_dna_compiler.compiler.tables import CATALOG_SCORE_TERMS_CSV
from just_dna_format.alleles import reverse_complement
from just_dna_format.base import derive_variant_key
from just_dna_format.frequency import FrequencyRow
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.scoring import ModelTermRow
from just_dna_format.vrs import normalize_chrom

from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.gnomad import FREQUENCY_GENOME_BUILD, GnomadClient, covers_locus
from just_dna_enricher.licensing import sidecar_path

type Allele = tuple[str, int, str, str]


@dataclass
class FrequencyClaim:
    """A term's stated `effect_allele_frequency`, with the placed alleles it may be compared against."""

    model: str
    effect: str
    frequency: float
    alleles: set[Allele]


@dataclass
class ModelFrequencies:
    """The model-term alleles the gnomAD pass must ask about, and the frequency claims to compare."""

    claims: list[FrequencyClaim] = field(default_factory=list)
    known: set[Allele] = field(default_factory=set)
    # Ordered hypotheses for a Catalog row with no published REF. Only a positive gnomAD
    # record can turn one into a frequency row. Its opposite spelling is never a missing allele.
    candidates: set[Allele] = field(default_factory=set)

    def differences(self, rows: list[FrequencyRow], dataset: str) -> list[str]:
        """Each stated frequency gnomAD's global answer contradicts; an ambiguous placement withholds."""
        observed = {
            (r.chrom, r.start, r.ref, r.alt): r.allele_frequency
            for r in rows
            if r.population == "global"
            and r.source == "gnomad"
            and r.dataset == dataset
            and r.genome_build == FREQUENCY_GENOME_BUILD
            and r.status == "resolved"
            and r.allele_frequency is not None
        }
        findings = []
        for claim in self.claims:
            alleles = claim.alleles
            if len({a[:2] for a in alleles}) != 1:
                continue
            hits = sorted(a for a in alleles if a in observed and claim.effect in a[2:])
            if len(hits) != 1:
                continue
            chrom, start, ref, alt = hits[0]
            frequency = observed[hits[0]]
            if frequency is None:
                continue
            if claim.effect == ref:
                if len({a[3] for a in alleles if a[2] == ref}) != 1:
                    continue
                frequency = 1 - frequency
            if not relatively_close(frequency, claim.frequency):
                ambiguous = len(ref) == len(alt) == 1 and reverse_complement(ref) == alt
                note = ", strand-ambiguous" if ambiguous else ""
                findings.append(
                    f"{claim.model} {chrom}:{start}:{claim.effect} stated {claim.frequency:g}, "
                    f"gnomAD global {frequency:g}{note}"
                )
        return sorted(findings)


def _placed(chrom: str | None, start: int | None, ref: str | None, alts: str | None) -> set[Allele]:
    chrom = normalize_chrom(chrom)
    if not chrom or start is None or not ref or not alts:
        return set()
    return {(chrom, start, ref.upper(), a.strip().upper()) for a in alts.split(",") if a.strip()}


def model_frequencies(
    spec: Path,
    resolution: list[ResolutionRow],
    client: GnomadClient | None,
    error: type[Exception],
    *,
    max_frequency_terms: int | None = None,
    existing: list[FrequencyRow] | None = None,
    original: set[Allele] | None = None,
    catalog_rows: list[CatalogScoreTermRow] | None = None,
    preflight: bool = False,
) -> ModelFrequencies:
    """Collect the authored and Catalog model terms' placed alleles and frequency claims (GRCh38 only)."""
    result = ModelFrequencies()
    authored = spec / "model_terms.csv"
    catalog = sidecar_path(spec, CATALOG_SCORE_TERMS_CSV, error=error)
    if (
        not (authored.exists() or catalog.exists() or catalog_rows)
        or spec_genome_build(spec) != FREQUENCY_GENOME_BUILD
    ):
        return result
    terms: list[ModelTermRow | CatalogScoreTermRow] = []
    if authored.exists():
        local, errors, _ = load_csv_rows(authored, ModelTermRow, authored.name)
        if errors:
            raise error(f"{authored.name} is invalid: {errors[0]}")
        terms.extend(local)
    if catalog_rows is not None:
        terms.extend(t for t in catalog_rows if t.source_build == FREQUENCY_GENOME_BUILD)
    elif catalog.exists():
        base, errors, _ = load_csv_rows(catalog, CatalogScoreTermRow, catalog.name)
        if errors:
            raise error(f"{catalog.name} is invalid: {errors[0]}")
        terms.extend(t for t in base if t.source_build == FREQUENCY_GENOME_BUILD)

    by_rsid: dict[str, set[Allele]] = defaultdict(set)
    by_site: dict[tuple[str, int], set[Allele]] = defaultdict(set)
    for row in resolution:
        if row.genome_build != FREQUENCY_GENOME_BUILD or row.status == "not_found":
            continue
        for allele in _placed(row.chrom, row.start, row.ref, row.alts):
            by_site[allele[:2]].add(allele)
            if row.rsid:
                by_rsid[row.rsid.lower()].add(allele)

    included = original or set()
    covered = {r.variant_key for r in existing or ()}
    # A positive, already pinned allele settles the order of a Catalog pair on a rerun.
    # Unrelated alleles at the same site cannot answer that question.
    pinned: dict[tuple[str, int], set[Allele]] = defaultdict(set)
    for pinned_row in existing or ():
        if pinned_row.status == "resolved" and pinned_row.genome_build == FREQUENCY_GENOME_BUILD:
            for placed in _placed(pinned_row.chrom, pinned_row.start, pinned_row.ref, pinned_row.alt):
                pinned[placed[:2]].add(placed)

    def hypotheses(t: ModelTermRow | CatalogScoreTermRow) -> set[Allele]:
        if isinstance(t, CatalogScoreTermRow) and t.other_allele:
            return _placed(t.chrom, t.start, t.other_allele, t.effect_allele) | _placed(
                t.chrom, t.start, t.effect_allele, t.other_allele
            )
        return set()

    def placements(t: ModelTermRow | CatalogScoreTermRow) -> set[Allele]:
        chrom = normalize_chrom(t.chrom)
        if chrom and t.start is not None:
            site = (chrom, t.start)
            resolved = by_site.get(site, set()) | {
                a for a in by_rsid.get((t.rsid or "").lower(), ()) if a[:2] == site
            }
            if isinstance(t, ModelTermRow):
                resolved = resolved | _placed(chrom, t.start, t.ref, t.alts)
                if t.ref:
                    resolved = {a for a in resolved if a[2] == t.ref.upper()}
            if not resolved and isinstance(t, CatalogScoreTermRow):
                return pinned.get(site, set()) & hypotheses(t)
            return resolved
        return by_rsid.get((t.rsid or "").lower(), set())

    terms = [t for t in terms if t.effect_allele]

    # Count terms before the first rsID request. One term can require several allele
    # hypotheses later, and stopping partway would report a comparison on a different set.
    def would_fetch(allele: Allele) -> bool:
        chrom, start, ref, alt = allele
        return (
            allele not in included
            and covers_locus(chrom, start) is not False
            and derive_variant_key(None, chrom, start, ref, alt, build=FREQUENCY_GENOME_BUILD) not in covered
        )

    missing_ids: set[str] = set()
    wanted = 0
    for term in terms:
        known = placements(term)
        if term.rsid and not known:
            missing_ids.add(term.rsid.lower())
            wanted += 1
        elif max_frequency_terms is not None and any(would_fetch(a) for a in known or hypotheses(term)):
            wanted += 1
    if (client is not None or preflight) and max_frequency_terms is not None and wanted > max_frequency_terms:
        raise error(
            f"{wanted} uncovered model terms exceed max_frequency_terms={max_frequency_terms}. "
            "gnomAD was not asked about any of them."
        )
    if preflight:
        return result
    missing = sorted(missing_ids)
    if client and missing:
        for rsid, loci in client.resolve_rsids(missing).items():
            for locus in loci:
                by_rsid[rsid.lower()].update(
                    _placed(locus["chrom"], locus["start"], locus["ref"], locus["alts"])
                )
    for term in terms:
        alleles = placements(term)
        effect = (term.effect_allele or "").upper()
        if alleles:
            result.known.update(alleles)
        elif isinstance(term, CatalogScoreTermRow) and term.other_allele:
            # Author's two alleles are unordered with respect to genomic REF.
            alleles = hypotheses(term)
            result.candidates.update(alleles)
        if term.effect_allele_frequency is not None:
            label = term.model if isinstance(term, ModelTermRow) else term.pgs_id
            result.claims.append(FrequencyClaim(label, effect, term.effect_allele_frequency, alleles))
    result.candidates.difference_update(result.known)
    return result
