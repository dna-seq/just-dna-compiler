"""Panel-wide checks over validated rows. The pre-flight runs them before any artifact is written."""

import math
from collections.abc import Iterable, Sequence

from just_dna_format.ancestry_panel import (
    AncestryAxisRow,
    AncestryGroupRow,
    AncestryLoadingRow,
    AncestryMarkerRow,
    AncestryPersonRow,
)
from just_dna_format.findings import CodedError
from just_dna_format.keys import key_allele, key_text
from just_dna_format.spec import VariantRow

from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.compiler.tables import (
    _AXES_CSV,
    _GROUPS_CSV,
    _LOADINGS_CSV,
    _MARKERS_CSV,
    _PEOPLE_CSV,
    _key_of,
    _missing_partners,
    _partner_message,
    _RowKey,
)


def _site_errors(
    name: str, rows: Sequence[AncestryMarkerRow | AncestryLoadingRow], genome_build: str
) -> list[str]:
    seen: set[_RowKey] = set()
    duplicates: list[str] = []
    wrong_build: list[str] = []
    for i, row in enumerate(rows, 1):
        key = _key_of(row)
        if key in seen:
            duplicates.append(str(i))
        seen.add(key)
        try:
            VariantRow.validate_chrom(row.chrom, genome_build=genome_build)
        except ValueError:
            wrong_build.append(str(i))
    errors: list[str] = []
    if duplicates:
        errors.append(
            CodedError(
                "ancestry_repeated_position",
                f"{name}: {len(duplicates)} repeated positions ({_examples(duplicates)} by row). "
                "Keep one alt per chrom and start. Two would count an absent site as reference twice.",
            )
        )
    if wrong_build:
        errors.append(
            CodedError(
                "contig_not_in_build",
                f"{name}: {len(wrong_build)} rows name contigs outside {genome_build} ({_examples(wrong_build)}).",
            )
        )
    return errors


def _length_errors(name: str, size: int, vectors: Iterable[Sequence[object] | None]) -> list[str]:
    # Withhold comparisons against an absent or incomplete index.
    if not size:
        return []
    wrong = [str(i) for i, values in enumerate(vectors, 1) if values is not None and len(values) != size]
    if not wrong:
        return []
    return [
        CodedError(
            "ancestry_list_length",
            f"{name}: {len(wrong)} rows need exactly {size} members per list ({_examples(wrong)}).",
        )
    ]


#: How far an axis's sum of squares may lie from 1. Chosen, not measured: both real panels are within 4e-15, and an
#: average site of the smaller one carries about 2e-5, so a lost site shows (PROPOSAL_0_16 § 5).
_UNIT_TOLERANCE = 1e-6


def _unit_errors(name: str, vectors: Sequence[Sequence[float]]) -> list[str]:
    """Each axis of one factor of a decomposition is a unit vector over all its rows."""
    sums = [math.fsum(value * value for value in axis) for axis in zip(*vectors, strict=True)]
    wrong = [f"axis {i}: {total:.6g}" for i, total in enumerate(sums, 1) if abs(total - 1) > _UNIT_TOLERANCE]
    if not wrong:
        return []
    return [
        CodedError(
            "ancestry_axis_not_unit",
            f"{name}: on {len(wrong)} axes the squares do not sum to 1 over all rows ({_examples(wrong)}). With "
            f"{_PEOPLE_CSV} the loadings and the people are two factors of one decomposition, so rows are missing "
            "or an axis was scaled otherwise, and people would be placed wrongly.",
        )
    ]


def _check_ancestry_panel(
    *,
    markers: Sequence[AncestryMarkerRow],
    groups: Sequence[AncestryGroupRow],
    loadings: Sequence[AncestryLoadingRow],
    axes: Sequence[AncestryAxisRow],
    people: Sequence[AncestryPersonRow],
    present: set[str],
    pca_read_whole: bool,
    genome_build: str,
) -> list[str]:
    """Check the two indices independently, comparing list members only with a complete index.

    `pca_read_whole` says every row of the loadings, axes and people loaded: a sum over a part is no evidence.
    """
    errors: list[str] = []
    for users, options in _missing_partners(present):
        message = _partner_message(users, options)
        if _MARKERS_CSV in options:
            errors.append(CodedError("ancestry_markers_missing", message))
        elif _GROUPS_CSV in options:
            errors.append(CodedError("ancestry_groups_missing", message))
        elif _AXES_CSV in options:
            errors.append(CodedError("ancestry_axes_missing", message))
        else:
            errors.append(CodedError("ancestry_loadings_missing", message))

    ordered = sorted(groups, key=lambda group: group.population_index)
    if any(group.population_index != i for i, group in enumerate(ordered, 1)):
        errors.append(
            CodedError(
                "ancestry_index_gap",
                f"{_GROUPS_CSV}: number population_index from 1 to {len(groups)} without gaps.",
            )
        )
        ordered = []
    populations = {key_text(group.population) for group in groups}
    if len(populations) != len(groups):
        errors.append(
            CodedError(
                "ancestry_population_repeated", f"{_GROUPS_CSV}: give every group a unique population token."
            )
        )
    if populations:
        unknown = [p.person_id for p in people if key_text(p.population) not in populations]
        if unknown:
            errors.append(
                CodedError(
                    "ancestry_population_missing",
                    f"{_PEOPLE_CSV}: {len(unknown)} people name a population absent from {_GROUPS_CSV} ({_examples(unknown)}).",
                )
            )

    labelled = sum(group.source_group is not None for group in groups)
    if 0 < labelled < len(groups):
        errors.append(
            CodedError(
                "ancestry_source_group_partial",
                f"{_GROUPS_CSV}: source_group is stated for {labelled} of {len(groups)} groups. State it for every "
                "group or for none, since a vote over a half-filled column has no meaning.",
            )
        )

    axis_count = len(axes)
    if sorted(axis.axis_index for axis in axes) != list(range(1, axis_count + 1)):
        errors.append(
            CodedError(
                "ancestry_index_gap",
                f"{_AXES_CSV}: number axis_index from 1 to {axis_count} without gaps.",
            )
        )
        axis_count = 0
    if _PEOPLE_CSV in present:
        missing = [str(axis.axis_index) for axis in axes if axis.singular_value is None]
        if missing:
            errors.append(
                CodedError(
                    "ancestry_singular_value_missing",
                    f"{_AXES_CSV}: {_PEOPLE_CSV} needs singular_value on every axis. "
                    f"{len(missing)} axes lack one ({_examples(missing)}).",
                )
            )

    errors.extend(_site_errors(_MARKERS_CSV, markers, genome_build))
    errors.extend(_site_errors(_LOADINGS_CSV, loadings, genome_build))
    errors.extend(_length_errors(_LOADINGS_CSV, axis_count, (row.loadings for row in loadings)))
    errors.extend(_length_errors(_PEOPLE_CSV, axis_count, (p.axis_values for p in people)))
    errors.extend(
        _length_errors(
            _MARKERS_CSV,
            len(ordered),
            (
                row.allele_numbers if row.allele_numbers is not None else row.allele_frequencies
                for row in markers
            ),
        )
    )
    if loadings and markers:
        sites = {_key_of(marker): marker for marker in markers}
        conflicts: list[str] = []
        for i, loading in enumerate(loadings, 1):
            marker = sites.get(_key_of(loading))
            if marker is not None and (
                key_allele("ref", marker.ref) != key_allele("ref", loading.ref)
                or key_allele("alt", marker.alt) != key_allele("alt", loading.alt)
            ):
                conflicts.append(str(i))
        if conflicts:
            errors.append(
                CodedError(
                    "ancestry_alleles_disagree",
                    f"{_LOADINGS_CSV}: {len(conflicts)} rows disagree with {_MARKERS_CSV} on ref or alt ({_examples(conflicts)}).",
                )
            )

    excessive: list[str] = []
    shapes: set[bool] = set()
    for i, row in enumerate(markers, 1):
        numbers = row.allele_numbers
        shapes.add(numbers is not None)
        if (
            numbers is not None
            and len(numbers) == len(ordered)
            and any(
                n is not None and group.n_people is not None and n > 2 * group.n_people
                for n, group in zip(numbers, ordered, strict=True)
            )
        ):
            excessive.append(str(i))
    if len(shapes) > 1:
        errors.append(
            CodedError(
                "ancestry_mixed_shapes",
                f"{_MARKERS_CSV}: use counts throughout or frequencies throughout the panel.",
            )
        )
    if excessive:
        errors.append(
            CodedError(
                "ancestry_number_above_people",
                f"{_MARKERS_CSV}: {len(excessive)} rows have allele_numbers above twice the group's n_people ({_examples(excessive)}).",
            )
        )
    # Last, and only on a panel nothing else is wrong with: a repeated site or a short list moves the sums too.
    if _PEOPLE_CSV in present and pca_read_whole and not errors:
        errors.extend(_unit_errors(_LOADINGS_CSV, [row.loadings for row in loadings]))
        errors.extend(_unit_errors(_PEOPLE_CSV, [person.axis_values for person in people]))
    return errors
