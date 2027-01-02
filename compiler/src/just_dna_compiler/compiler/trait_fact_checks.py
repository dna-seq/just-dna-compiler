"""Cross-table evidence for section facts. The compile inherits these findings from preflight."""

from collections.abc import Sequence

from just_dna_format.base import AuthoredModel
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.keys import key_text
from just_dna_format.layout import SOURCES_CSV, preferred_spelling
from just_dna_format.sources import SourceRow
from just_dna_format.spec import VariantRow
from just_dna_format.trait_facts import ConditionFactRow, HeritabilityRow

from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.compiler.tables import AUTHORED_NON_KIND_TABLES, TABLE_KINDS, _Tables

_TRAIT_TABLES = tuple(
    table
    for table in AUTHORED_NON_KIND_TABLES
    if issubclass(table.model, (HeritabilityRow, ConditionFactRow))
)
_ANNOTATION_MODELS: dict[str, type[AuthoredModel]] = {
    "variants.csv": VariantRow,
    **{csv: model for csv, _, model in TABLE_KINDS},
}
_CATEGORY_TABLES = {name for name, model in _ANNOTATION_MODELS.items() if "category" in model.model_fields}


def _check_trait_facts(
    facts: _Tables, *, annotations: _Tables, sources: Sequence[SourceRow], unreadable: set[str]
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not any(facts.values()):
        return errors, warnings
    # The loader supplies empty lists even for absent tables. A surviving row is
    # enough to check its table, even when every category cell is empty.
    if _CATEGORY_TABLES.isdisjoint(unreadable) and any(annotations.get(name) for name in _CATEGORY_TABLES):
        used = {
            key_text(category)
            for name in _CATEGORY_TABLES
            for row in annotations.get(name, ())
            if (category := getattr(row, "category", None)) is not None
        }
        for name, rows in facts.items():
            sections = {
                key_text(row.category): row.category
                for row in rows
                if isinstance(row, (HeritabilityRow, ConditionFactRow))
            }
            unused = [label for key, label in sections.items() if key not in used]
            if unused:
                warnings.append(
                    CodedWarning(
                        "trait_category_unused",
                        f"{name}: {len(unused)} unused category name(s) ({_examples(unused)}). "
                        "Check the spelling against the module's annotation rows.",
                    )
                )

    missing_period = sum(
        1
        for rows in facts.values()
        for row in rows
        if isinstance(row, ConditionFactRow)
        and row.kind == "period_prevalence"
        and row.status == "estimated"  # Includes a reported range without a point estimate.
        and not row.population
    )
    if missing_period:
        warnings.append(
            CodedWarning(
                "period_prevalence_missing_population",
                f"condition_facts.csv: {missing_period} period_prevalence row(s) have no population. "
                "Name the period in population.",
            )
        )

    if SOURCES_CSV not in unreadable:
        # Only annotation terms govern sale of authored content. A declaration about a
        # different use of this same source cannot cover the figure.
        named = {
            key_text(row.source): row.source
            for rows in facts.values()
            for row in rows
            if isinstance(row, ConditionFactRow) and row.source is not None
        }
        declared = {key_text(r.source) for r in sources if r.layer == "annotation"}
        missing = [name for key, name in named.items() if key not in declared]
        if missing:
            errors.append(
                CodedError(
                    "condition_source_missing",
                    f"condition_facts.csv: {len(missing)} source(s) lack an annotation row in "
                    f"{preferred_spelling(SOURCES_CSV)} ({_examples(missing)}). Record the source terms there.",
                )
            )
        unknown = sorted(
            {
                r.source
                for r in sources
                if r.layer == "annotation" and key_text(r.source) in named and r.commercial_use is None
            }
        )
        if unknown:
            warnings.append(
                CodedWarning(
                    "condition_source_terms_unknown",
                    f"condition_facts.csv: commercial terms are unknown for {len(unknown)} source(s) "
                    f"({_examples(unknown)}). Check the source terms before distribution.",
                )
            )
    return errors, warnings
