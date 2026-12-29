"""Relations between authored score outcomes, terms, Catalog bindings and reference groups."""

from collections import Counter, defaultdict
from collections.abc import Sequence

from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.keys import cell_key, key_text
from just_dna_format.meta import MetaRow, parse_members
from just_dna_format.pgs import PgsRow
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.vrs import normalize_chrom

from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.resolution import names_locus


def _outcome_model(row: MetaRow) -> str:
    """The canonical handle of the single model condition required on a scored member."""
    return parse_members(row.members)[0].as_stored().conditions[0][1]


def _agreement(label: str, rows: Sequence[MetaRow | PgsRow], columns: Sequence[str]) -> list[str]:
    errors: list[str] = []
    for column in columns:
        values: dict[object, str] = {}
        for row in rows:
            value = getattr(row, column)
            key: object
            if isinstance(value, list):
                key = frozenset(cell_key(type(row), column, member) for member in value)
            else:
                key = cell_key(type(row), column, value)
            values.setdefault(key, repr(value))
        if len(values) > 1:
            errors.append(
                CodedError(
                    "score_rows_disagree",
                    f"{label} disagrees on {column} ({len(values)} values): {_examples(list(values.values()))}.",
                )
            )
    return errors


def binding_errors(rows: Sequence[PgsRow]) -> list[str]:
    """Each conflict among `pgs.csv` bindings: a `pgs_id` whose rows disagree, or one handle on two ids."""
    by_id: dict[str, list[PgsRow]] = defaultdict(list)
    by_handle: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        by_id[row.pgs_id].append(row)
        if row.model is not None:
            by_handle[key_text(row.model)].add(row.pgs_id)
    errors: list[str] = []
    for pgs_id, group in by_id.items():
        # Before 0.12 a pleiotropic Catalog entry could state different ancestry and count floors
        # per trait. Enforce agreement once a row opts into the new scoring contract (P3).
        if any(r.model is not None or r.weight_coverage_floor is not None for r in group):
            handle = next((r.model for r in group if r.model is not None), None)
            errors.extend(
                _agreement(
                    f"pgs.csv {pgs_id} model {handle!r}",
                    group,
                    (
                        "model",
                        "scoring_digest",
                        "training_ancestry",
                        "match_rate_floor",
                        "weight_coverage_floor",
                    ),
                )
            )
    for handle, ids in by_handle.items():
        if len(ids) > 1:
            errors.append(
                CodedError(
                    "pgs_model_bound_twice",
                    f"pgs.csv model {handle!r} binds multiple pgs_id values ({len(ids)}): {_examples(sorted(ids))}.",
                )
            )
    return errors


def _deprecated_floors(rows: Sequence[PgsRow]) -> list[str]:
    deprecated = [row for row in rows if row.match_rate_floor is not None]
    if not deprecated:
        return []
    both = sum(row.weight_coverage_floor is not None for row in deprecated)
    overlap = f" On the {both} row(s) stating both, weight_coverage_floor applies." if both else ""
    return [
        CodedWarning(
            "match_rate_floor_deprecated",
            f"pgs.csv: {len(deprecated)} row(s) state match_rate_floor. Use weight_coverage_floor; "
            f"match_rate_floor is removed at 1.0.{overlap}",
        )
    ]


def _class_errors(label: str, outcomes: Sequence[MetaRow]) -> list[str]:
    if outcomes[0].link == "identity":
        if len(outcomes) == 1:
            return []
        return [
            CodedError(
                "score_identity_outcome_count_invalid",
                f"{label} with link identity needs exactly one outcome row, found {len(outcomes)} "
                f"phenotype values: {_examples([repr(row.phenotype) for row in outcomes])}.",
            )
        ]
    references = [r.phenotype for r in outcomes if r.versus is None]
    if not references:
        comparisons = [f"phenotype {row.phenotype!r} versus {row.versus!r}" for row in outcomes]
        return [
            CodedError(
                "score_outcome_reference_class_invalid",
                f"{label} needs one reference class with empty versus; all {len(outcomes)} outcomes state versus: "
                f"{_examples(comparisons)}.",
            )
        ]
    if len(references) != 1:
        return [
            CodedError(
                "score_outcome_reference_class_invalid",
                f"{label} needs one reference class with empty versus, found {len(references)}: "
                f"{_examples([repr(ref) for ref in references])}.",
            )
        ]
    reference = references[0]
    for row in outcomes:
        if row.versus is not None and cell_key(MetaRow, "versus", row.versus) != cell_key(
            MetaRow, "phenotype", reference
        ):
            return [
                CodedError(
                    "score_outcome_reference_class_invalid",
                    f"{label} phenotype {row.phenotype!r} states versus {row.versus!r}; the reference class is {reference!r}.",
                )
            ]
    if len(outcomes) == 1:
        return [
            CodedError(
                "score_outcome_reference_class_invalid",
                f"{label} reference class {reference!r} has no outcome whose versus names it.",
            )
        ]
    return []


def _local_term_errors(label: str, outcomes: Sequence[MetaRow], terms: Sequence[ModelTermRow]) -> list[str]:
    if not terms:
        return [CodedError("score_terms_missing", f"{label} has no terms in model_terms.csv.")]
    identity = outcomes[0].link == "identity"
    equations = {cell_key(MetaRow, "phenotype", r.phenotype): r for r in outcomes if r.versus is not None}
    constants: Counter[object] = Counter()
    loci: Counter[object] = Counter()
    positions: dict[tuple[object, str, int], str] = {}
    errors: list[str] = []
    for term in terms:
        phenotype = cell_key(ModelTermRow, "phenotype", term.phenotype)
        key = f"{term.variant_key or term.covariate} (phenotype {term.phenotype!r}, effect_allele {term.effect_allele!r})"
        if term.coefficient == 0:
            errors.append(
                CodedError(
                    "score_term_zero_coefficient",
                    f"{label} {key}: coefficient 0 means deletion only on a bound model.",
                )
            )
        if identity and term.phenotype is not None:
            errors.append(
                CodedError(
                    "score_identity_term_extra_field",
                    f"{label}: identity term cannot state phenotype {term.phenotype!r} at {key}.",
                )
            )
        if not identity and phenotype not in equations:
            errors.append(
                CodedError(
                    "score_term_phenotype_unmatched",
                    f"{label}: term phenotype {term.phenotype!r} at {key} needs a non-reference outcome.",
                )
            )
        if not names_locus(term):
            constants[phenotype] += 1
            continue
        loci[phenotype] += 1
        chrom = normalize_chrom(term.chrom)
        if chrom is not None and term.start is not None:
            place = (phenotype, chrom, term.start)
            if place in positions:
                errors.append(
                    CodedError(
                        "score_term_locus_repeated",
                        f"{label} has two terms at placed locus {chrom}:{term.start}: {_examples([positions[place], key])}.",
                    )
                )
            else:
                positions[place] = key
    # Identity constants all have the same ModelTermRow key, so duplicate_row_key
    # already refuses a second one even when the coefficients differ.
    if identity and not loci:
        errors.append(
            CodedError(
                "score_equation_incomplete", f"{label} with link identity needs at least one locus term."
            )
        )
    for phenotype, outcome in equations.items():
        if constants[phenotype] != 1 or not loci[phenotype]:
            errors.append(
                CodedError(
                    "score_equation_incomplete",
                    f"{label} phenotype {outcome.phenotype!r} needs exactly one constant and at least one locus term; "
                    f"found {constants[phenotype]} constant and {loci[phenotype]} locus term(s).",
                )
            )
    return errors


def _check_scoring(
    meta: Sequence[MetaRow],
    terms: Sequence[ModelTermRow],
    pgs: Sequence[PgsRow],
    references: Sequence[ScoreReferenceRow],
) -> tuple[list[str], list[str]]:
    outcomes: dict[str, list[MetaRow]] = defaultdict(list)
    by_model: dict[str, list[ModelTermRow]] = defaultdict(list)
    bound = {key_text(row.model) for row in pgs if row.model is not None}
    for outcome in meta:
        if outcome.link is not None:
            outcomes[_outcome_model(outcome)].append(outcome)
    for term in terms:
        by_model[key_text(term.model)].append(term)
    errors = binding_errors(pgs)
    for model in sorted(by_model.keys() - outcomes.keys() - bound):
        errors.append(
            CodedError(
                "score_model_undeclared", f"model_terms.csv model {model!r} has no outcome row in meta.csv."
            )
        )
    for model, rows in outcomes.items():
        label = f"model {model!r}"
        errors.extend(
            _agreement(
                label,
                rows,
                # A blank counts as a value for both floors (the pm, 2026-12-23): one outcome row left blank
                # beside a stated call_floor would name an outcome below its sibling's floor.
                (
                    "link",
                    "trait_efo_id",
                    "sex",
                    "drug",
                    "training_ancestry",
                    "weight_coverage_floor",
                    "call_floor",
                ),
            )
        )
        errors.extend(_class_errors(label, rows))
        if model in bound:
            for row in rows:
                for field in ("training_ancestry", "weight_coverage_floor"):
                    value = getattr(row, field)
                    if value is not None:
                        errors.append(
                            CodedError(
                                "score_field_on_bound_model",
                                f"Bound {label} takes {field} from pgs.csv; meta.csv states {value!r}.",
                            )
                        )
        else:
            errors.extend(_local_term_errors(label, rows, by_model.get(model, [])))
    references_by_model: dict[str, list[ScoreReferenceRow]] = defaultdict(list)
    for ref in references:
        references_by_model[key_text(ref.model)].append(ref)
    for model, refs in references_by_model.items():
        label = f"score_references.csv model {model!r}"
        # A model bound by a pgs.csv row may carry a reference with no meta.csv row (D10): the
        # Catalog entry is the identity score, and the reference describes its scale or discrimination.
        classes = outcomes.get(model, [])
        if not classes and model not in bound:
            errors.append(
                CodedError(
                    "score_model_undeclared",
                    f"{label} has no outcome row in meta.csv and no pgs.csv row binds it.",
                )
            )
        elif classes and classes[0].link == "multinomial_logit":
            # Unlike an equation, an AUC can describe the reference class itself.
            names = {cell_key(MetaRow, "phenotype", r.phenotype) for r in classes}
            for ref in refs:
                if (
                    ref.statistic == "auc"
                    and cell_key(ScoreReferenceRow, "phenotype", ref.phenotype) not in names
                ):
                    errors.append(
                        CodedError(
                            "score_auc_phenotype_unmatched",
                            f"{label}: auc needs a phenotype declared for this model in meta.csv, "
                            f"found {ref.phenotype!r}.",
                        )
                    )
        else:
            for ref in refs:
                if ref.phenotype is not None:
                    errors.append(
                        CodedError(
                            "score_identity_auc_phenotype",
                            f"{label}: identity auc cannot state phenotype {ref.phenotype!r}.",
                        )
                    )
        if all(ref.statistic == "auc" for ref in refs):
            continue
        if classes and classes[0].link != "identity":
            errors.append(
                CodedError(
                    "score_link_not_identity",
                    f"{label} requires link identity for a distribution; found {classes[0].link!r}.",
                )
            )
        # Catalog models check ploidy over the effective terms after applying deletions.
        if model in bound:
            continue
        for term in by_model.get(model, []):
            if (
                names_locus(term)
                and term.start is not None
                and normalize_chrom(term.chrom) in {"X", "Y", "MT"}
            ):
                errors.append(
                    CodedError(
                        "score_reference_non_autosomal",
                        f"{label} has term {term.variant_key} on chrom {term.chrom} at {term.start}; "
                        "sex and X dosage coding have no reference columns yet and can be added later.",
                    )
                )
                break
    return errors, _deprecated_floors(pgs)
