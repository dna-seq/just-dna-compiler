"""Compare authored edits to pristine Catalog terms and derive population score summaries."""

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from just_dna_format.catalog_scores import EffectiveTerm, effective_terms, term_locus
from just_dna_format.findings import CodedError, CodedRefusal, CodedWarning
from just_dna_format.integrity import catalog_score_term_signature
from just_dna_format.keys import RowKey, key_rsid, key_text
from just_dna_format.manifest import BoundScore, Scoring
from just_dna_format.meta import MetaRow
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow, scoring_digest
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from pydantic import BaseModel

from just_dna_compiler.compiler.scoring import _outcome_model
from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.ladder import LadderFinding, route
from just_dna_compiler.resolution import names_locus

_Term = ModelTermRow | EffectiveTerm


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


def _analytic(
    model: str, ancestry: Sequence[str] | None, terms: Sequence[_Term]
) -> _AnalyticReference | None:
    groups = set(ancestry or ())
    if len(groups) != 1 or "multi" in groups or not terms:
        return None
    constant = 0.0
    means: list[float] = []
    deviations: list[float] = []
    seen_places: set[RowKey] = set()
    seen_ids: set[str] = set()
    unplaced_ids: set[str] = set()
    for term in terms:
        if not names_locus(term):
            constant = term.coefficient
            means.append(constant)
            continue
        locus = term_locus(term)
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
    if not seen_places:
        return None
    # A finite score can have individual contributions or partial sums outside Float64.
    # Recover cancellation exactly on this exceptional path. Withhold an unrepresentable result.
    try:
        mean = math.fsum(means)
    except (ValueError, OverflowError):
        mean = math.inf
    if not math.isfinite(mean):
        exact = Fraction(constant) + sum(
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
    distributions = {key_text(ref.model) for ref in references if ref.statistic != "auc"}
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
                replay = effective_terms(base_rows=rows, override_rows=edits)
            except CodedRefusal as exc:
                result.errors.append(exc.error.restated(f"{label}: {exc}"))
                continue
            errors, warnings = _digest_findings(binding, digest, strict)
            result.errors.extend(errors)
            result.warnings.extend(warnings)
            effective = replay.terms
            redundant = replay.redundant
            alteration = len(edits) - redundant
            summaries[model] = BoundScore(
                pgs_id=binding.pgs_id,
                catalog_identical=alteration == 0,
                redundant=redundant,
                alteration=alteration,
                scoring_digest=digest,
                effective_signature=replay.effective_signature,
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
            elif model in distributions and any(t.chrom in {"X", "Y", "MT"} for t in effective):
                result.errors.append(
                    CodedError(
                        "score_reference_non_autosomal",
                        f"{label}: sex and X dosage coding have no reference columns yet.",
                    )
                )
            shared_sites = replay.shared_sites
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
