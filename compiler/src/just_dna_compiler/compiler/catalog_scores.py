"""Compare authored edits to pristine Catalog terms and derive population score summaries."""

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from just_dna_format.findings import CodedError, CodedRefusal, CodedWarning
from just_dna_format.integrity import catalog_score_term_signature, fact_signature
from just_dna_format.keys import KeyAllele, RowKey, key_allele, key_compared, key_rsid, key_text, row_key
from just_dna_format.manifest import BoundScore, Scoring
from just_dna_format.meta import MetaRow
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow, scoring_digest
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from pydantic import BaseModel

from just_dna_compiler.compiler.scoring import _outcome_model
from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.ladder import LadderFinding, route


class _EffectiveTerm(BaseModel):
    """Canonical scoring fields. An authored event can have several non-counted alleles."""

    rsid: str | None
    chrom: str | None
    start: int | None
    effect_allele: str
    other_allele: str | None
    coefficient: float
    effect_allele_frequency: float | None


_EFFECTIVE_FIELDS = tuple(_EffectiveTerm.model_fields)
_Term = CatalogScoreTermRow | ModelTermRow | _EffectiveTerm


class _AnalyticReference(BaseModel):
    """Independent-loci diploid HWE summary over the complete effective score."""

    model: str
    ancestry: str
    basis: str = "analytic_hwe"
    mean: float
    sd: float


@dataclass
class _ScoreBuild:
    """Derived artifacts and findings from one reading of the model inputs."""

    block: Scoring | None = None
    analytic: list[_AnalyticReference] = field(default_factory=list)
    withheld: set[str] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _locus(term: _Term) -> RowKey:
    fields = ("chrom", "start") if term.chrom is not None and term.start is not None else ("rsid",)
    return row_key(term, fields)


def _analytic(
    model: str, ancestry: Sequence[str] | None, terms: Sequence[_Term]
) -> _AnalyticReference | None:
    groups = set(ancestry or ())
    if len(groups) != 1 or "multi" in groups or not terms:
        return None
    means: list[float] = []
    deviations: list[float] = []
    seen_places: set[RowKey] = set()
    seen_ids: set[str] = set()
    unplaced_ids: set[str] = set()
    for term in terms:
        locus = _locus(term)
        if locus in seen_places:
            return None
        seen_places.add(locus)
        if term.rsid is not None:
            rsid = key_rsid(term.rsid)
            if rsid in unplaced_ids or (len(locus) == 1 and rsid in seen_ids):
                return None
            seen_ids.add(rsid)
            if len(locus) == 1:
                unplaced_ids.add(rsid)
        p = term.effect_allele_frequency
        if p is None:
            return None
        means.append((2 * p) * term.coefficient)
        deviations.append(math.sqrt(2 * p * (1 - p)) * term.coefficient)
    # A finite score can have individual contributions or partial sums outside Float64.
    # Recover cancellation exactly on this exceptional path. Withhold an unrepresentable result.
    try:
        mean = math.fsum(means)
    except (ValueError, OverflowError):
        mean = math.inf
    if not math.isfinite(mean):
        exact = sum(
            2 * Fraction(t.effect_allele_frequency) * Fraction(t.coefficient)
            for t in terms
            if t.effect_allele_frequency is not None
        )
        try:
            mean = float(exact)
        except OverflowError:
            return None
    sd = math.hypot(*deviations)
    if not math.isfinite(sd):
        return None
    return _AnalyticReference(model=model, ancestry=groups.pop(), mean=mean, sd=sd)


def _replacement(edit: ModelTermRow, base: _EffectiveTerm | None, *, counted: KeyAllele) -> _EffectiveTerm:
    # Resolution can fill ref alone. Only an authored allele pair states the other allele.
    if edit.ref and edit.alts:
        alleles = {
            key_allele("other_allele", allele)
            for allele in (edit.ref, *edit.alts.split(","))
            if allele.strip()
        }
    elif base:
        alleles = {
            key_allele("other_allele", allele) for allele in (base.effect_allele, base.other_allele) if allele
        }
    else:
        alleles = set()
    others = alleles - {counted}
    other = ",".join(sorted(others)) if (edit.alts or len(others) == 1) and others else None
    chrom, start = edit.chrom, edit.start
    if chrom is None or start is None:
        chrom, start = (base.chrom, base.start) if base else (None, None)
    rsid = edit.rsid or (base.rsid if base else None)
    return _EffectiveTerm(
        rsid=key_rsid(rsid) if rsid else None,
        chrom=key_compared("chrom", chrom) if chrom else None,
        start=start,
        effect_allele=counted,
        other_allele=other,
        coefficient=edit.coefficient,
        effect_allele_frequency=edit.effect_allele_frequency,
    )


def _scored(term: _EffectiveTerm) -> tuple[object, ...]:
    """The fields a score is computed from. Redundancy is judged on these alone: a published
    calibration describes the score, and `effect_allele_frequency` changes no score (it feeds only the
    analytic reference), so an override that restates a Catalog term without its frequency alters
    nothing that calibration describes and must not withhold it (D14 c)."""
    return tuple(getattr(term, name) for name in _EFFECTIVE_FIELDS if name != "effect_allele_frequency")


def _effective_terms(
    base: Sequence[CatalogScoreTermRow], edits: Sequence[ModelTermRow]
) -> tuple[dict[RowKey, dict[str, _EffectiveTerm]], int]:
    by_place: dict[RowKey, dict[str, _EffectiveTerm]] = defaultdict(dict)
    by_id: dict[str, set[RowKey]] = defaultdict(set)
    needs_ids = any(len(_locus(edit)) == 1 for edit in edits)
    for row in base:
        place = _locus(row)
        term = _EffectiveTerm.model_validate(
            dict(zip(_EFFECTIVE_FIELDS, row_key(row, _EFFECTIVE_FIELDS), strict=True))
        )
        if term.effect_allele in by_place[place]:
            raise CodedRefusal(
                "catalog_terms_repeated",
                f"repeated locus {place} with effect allele {term.effect_allele} in catalog_score_terms.csv",
            )
        by_place[place][term.effect_allele] = term
        if needs_ids and term.rsid is not None:
            by_id[term.rsid].add(place)
    # Match every edit to the pristine base before applying any: deleting one allele
    # must not change which term a later override can address at the same site.
    replacements: dict[tuple[RowKey, str], _EffectiveTerm | None] = {}
    redundant = 0
    for edit in edits:
        if edit.covariate is not None or edit.phenotype is not None:
            raise CodedRefusal(
                "score_override_unappliable", "an identity score takes only locus terms with no phenotype"
            )
        place = _locus(edit)
        if len(place) == 1 and edit.rsid is not None:
            matches = by_id.get(key_rsid(edit.rsid), set())
            if len(matches) > 1:
                raise CodedRefusal(
                    "score_override_unappliable",
                    f"unplaced rsID {edit.rsid} matches {len(matches)} Catalog loci",
                )
            if matches:
                place = next(iter(matches))
        if edit.effect_allele is None:
            raise CodedRefusal(
                "score_override_unappliable",
                "a locus term requires effect_allele to say which allele is counted",
            )
        counted = key_allele("effect_allele", edit.effect_allele)
        alleles = by_place[place]
        if len(alleles) > 1 and counted not in alleles:
            site = ":".join(map(str, place))
            raise CodedRefusal(
                "score_override_unappliable",
                f"override effect allele {counted} cannot match: "
                f"{site} has {len(alleles)} base effect alleles: {_examples(sorted(alleles))}",
            )
        allele = next(iter(alleles)) if len(alleles) == 1 else counted
        target = (place, allele)
        if target in replacements:
            raise CodedRefusal(
                "score_override_unappliable",
                f"repeated locus {place} for effect allele {target[1]} in authored overrides",
            )
        original = alleles.get(allele)
        if edit.coefficient == 0:
            replacements[target] = None
            redundant += int(original is None)
        else:
            term = _replacement(edit, original, counted=counted)
            redundant += int(original is not None and _scored(original) == _scored(term))
            replacements[target] = term
    for (place, allele), replacement in replacements.items():
        by_place[place].pop(allele, None)
        if replacement is not None:
            by_place[place][replacement.effect_allele] = replacement
    return by_place, redundant


def _digest_findings(binding: PgsRow, digest: str, strict: bool) -> tuple[list[str], list[str]]:
    if binding.scoring_digest is None:
        return [], [
            CodedWarning(
                "scoring_digest_unpinned",
                f"{binding.pgs_id}: computed {digest}; pin this value in pgs.csv.scoring_digest.",
            )
        ]
    if binding.scoring_digest != digest:
        finding = LadderFinding(
            CodedWarning(
                "scoring_digest_mismatch",
                f"{binding.pgs_id}: stated scoring_digest {binding.scoring_digest} differs from computed {digest}.",
            )
        )
        return route([finding], strict=strict)
    return [], []


def _check_scores(
    meta: Sequence[MetaRow],
    terms: Sequence[ModelTermRow],
    bindings: Sequence[PgsRow],
    references: Sequence[ScoreReferenceRow],
    catalog: Sequence[CatalogScoreTermRow],
    build: str,
    *,
    strict: bool,
) -> _ScoreBuild:
    result = _ScoreBuild()
    bound: dict[str, PgsRow] = {key_text(r.model): r for r in bindings if r.model is not None}
    outcomes = {_outcome_model(r): r for r in meta if r.link is not None}
    if not (bound or outcomes or catalog):
        return result
    base: dict[str, list[CatalogScoreTermRow]] = defaultdict(list)
    for term in catalog:
        base[term.pgs_id].append(term)
    orphan = sorted(base.keys() - {r.pgs_id for r in bound.values()})
    if orphan:
        result.warnings.append(
            CodedWarning(
                "derived_row_orphan",
                f"catalog_score_terms.csv: no pgs.csv row binds {len(orphan)} score(s): {_examples(orphan)}.",
            )
        )
    by_model: dict[str, list[ModelTermRow]] = defaultdict(list)
    for edit in terms:
        by_model[key_text(edit.model)].append(edit)
    ref_counts: Counter[str] = Counter(key_text(ref.model) for ref in references)
    summaries: dict[str, BoundScore] = {}
    for model in sorted(bound.keys() | outcomes.keys()):
        binding = bound.get(model)
        outcome = outcomes.get(model)
        edits = by_model[model]
        effective: Sequence[_Term]
        if binding is None:
            if outcome is None or outcome.link != "identity":
                continue
            ancestry = outcome.training_ancestry
            effective = edits
        else:
            rows = base.get(binding.pgs_id)
            label = f"Bound model {model!r} ({binding.pgs_id})"
            if not rows:
                result.errors.append(
                    CodedError(
                        "catalog_terms_missing",
                        f"{label} needs catalog_score_terms.csv rows. Run the enricher's PGS terms pass.",
                    )
                )
                continue
            if any(row.source_build != build for row in rows):
                result.errors.append(
                    CodedError(
                        "catalog_terms_wrong_build",
                        f"{label} needs catalog_score_terms.csv source_build {build}.",
                    )
                )
                continue
            if outcome and outcome.link != "identity":
                result.errors.append(
                    CodedError("score_link_not_identity", f"{label} requires link identity.")
                )
                continue
            try:
                digest = scoring_digest(rows)
                by_site, redundant = _effective_terms(rows, edits)
            except CodedRefusal as exc:
                result.errors.append(exc.error.restated(f"{label}: {exc}"))
                continue
            errors, warnings = _digest_findings(binding, digest, strict)
            result.errors.extend(errors)
            result.warnings.extend(warnings)
            effective = [term for alleles in by_site.values() for term in alleles.values()]
            alteration = len(edits) - redundant
            summaries[model] = BoundScore(
                pgs_id=binding.pgs_id,
                catalog_identical=alteration == 0,
                redundant=redundant,
                alteration=alteration,
                scoring_digest=digest,
                effective_signature=fact_signature(effective, _EFFECTIVE_FIELDS),
            )
            if edits:
                result.warnings.append(
                    CodedWarning(
                        "catalog_term_overrides",
                        f"{label}: {len(edits)} authored override(s), {redundant} redundant and {alteration} alteration(s).",
                    )
                )
            if alteration and ref_counts[model]:
                result.withheld.add(model)
                result.warnings.append(
                    CodedWarning(
                        "altered_score_reference_withheld",
                        f"{label}: {ref_counts[model]} published reference(s) withheld because authored terms alter the Catalog score.",
                    )
                )
            elif ref_counts[model] and any(t.chrom in {"X", "Y", "MT"} for t in effective):
                result.errors.append(
                    CodedError(
                        "score_reference_sex_chromosome",
                        f"{label}: sex and X dosage coding have no reference columns yet.",
                    )
                )
            shared_sites = sum(len(alleles) > 1 for alleles in by_site.values())
            if shared_sites:
                result.warnings.append(
                    CodedWarning(
                        "multiple_counted_alleles_at_site",
                        f"{label}: {shared_sites} site(s) with multiple counted alleles. "
                        "Analytic reference withheld because their dosages are dependent.",
                    )
                )
                continue
            ancestry = binding.training_ancestry
        analytic = _analytic(model, ancestry, effective)
        if analytic:
            result.analytic.append(analytic)
    result.block = Scoring(
        bound_models=summaries,
        analytic_models=len(result.analytic),
        catalog_terms_signature=catalog_score_term_signature(catalog) if catalog else None,
    )
    return result
