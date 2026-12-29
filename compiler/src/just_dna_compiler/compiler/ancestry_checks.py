"""Panel-wide checks over validated rows. The pre-flight runs them before any artifact is written."""

from collections.abc import Sequence

from just_dna_format.ancestry_panel import AncestryGroupRow, AncestryMarkerRow
from just_dna_format.findings import CodedError
from just_dna_format.keys import key_text
from just_dna_format.spec import VariantRow

from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.compiler.tables import _GROUPS_CSV, _MARKERS_CSV, _PANEL_COMPANIONS, _key_of, _RowKey


def _check_ancestry_panel(
    markers: Sequence[AncestryMarkerRow],
    groups: Sequence[AncestryGroupRow],
    *,
    present: set[str],
    genome_build: str,
) -> list[str]:
    """Check the two axes independently, comparing list members only with a complete group index."""
    errors: list[str] = []
    if _MARKERS_CSV not in present:
        if any(table.csv in present for table in _PANEL_COMPANIONS):
            errors.append(CodedError("ancestry_markers_missing", f"An ancestry panel needs {_MARKERS_CSV}."))
        return errors
    if _GROUPS_CSV not in present:
        errors.append(
            CodedError(
                "ancestry_groups_missing", f"{_MARKERS_CSV} needs {_GROUPS_CSV} to identify each list member."
            )
        )

    ordered = sorted(groups, key=lambda group: group.population_index)
    if any(group.population_index != i for i, group in enumerate(ordered, 1)):
        errors.append(
            CodedError(
                "ancestry_index_gap",
                f"{_GROUPS_CSV}: number population_index from 1 to {len(groups)} without gaps.",
            )
        )
        ordered = []
    if len({key_text(group.population) for group in groups}) != len(groups):
        errors.append(
            CodedError(
                "ancestry_population_repeated", f"{_GROUPS_CSV}: give every group a unique population token."
            )
        )

    seen: set[_RowKey] = set()
    duplicates: list[str] = []
    lengths: list[str] = []
    excessive: list[str] = []
    wrong_build: list[str] = []
    shapes: set[bool] = set()
    for i, row in enumerate(markers, 1):
        key = _key_of(row)
        if key in seen:
            duplicates.append(str(i))
        seen.add(key)
        try:
            VariantRow.validate_chrom(row.chrom, genome_build=genome_build)
        except ValueError:
            wrong_build.append(str(i))
        numbers = row.allele_numbers
        shapes.add(numbers is not None)
        values = numbers if numbers is not None else row.allele_frequencies
        if not ordered or values is None:
            continue
        if len(values) != len(ordered):
            lengths.append(str(i))
        elif numbers is not None and any(
            n is not None and group.n_people is not None and n > 2 * group.n_people
            for n, group in zip(numbers, ordered, strict=True)
        ):
            excessive.append(str(i))

    if duplicates:
        errors.append(
            CodedError(
                "ancestry_repeated_position",
                f"{_MARKERS_CSV}: {len(duplicates)} repeated positions ({_examples(duplicates)} by row). Keep one alt per chrom and start. Two would count an absent site as reference twice.",
            )
        )
    if wrong_build:
        errors.append(
            CodedError(
                "contig_not_in_build",
                f"{_MARKERS_CSV}: {len(wrong_build)} rows name contigs outside {genome_build} ({_examples(wrong_build)}).",
            )
        )
    if len(shapes) > 1:
        errors.append(
            CodedError(
                "ancestry_mixed_shapes",
                f"{_MARKERS_CSV}: use counts throughout or frequencies throughout the panel.",
            )
        )
    if lengths:
        errors.append(
            CodedError(
                "ancestry_list_length",
                f"{_MARKERS_CSV}: {len(lengths)} rows need exactly {len(ordered)} members per list ({_examples(lengths)}).",
            )
        )
    if excessive:
        errors.append(
            CodedError(
                "ancestry_number_above_sample",
                f"{_MARKERS_CSV}: {len(excessive)} rows have allele_numbers above twice the group's n_people ({_examples(excessive)}).",
            )
        )
    return errors
