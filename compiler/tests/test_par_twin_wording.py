"""A pseudoautosomal variant authored on Y is named as the X locus's twin, never as a merge or a build (RM492).

S171: `rs137852556` (SHOX, PAR1) authored as `Y,640851,C,T` was refused under strict as a "reference
disagreement" against the X locus the enricher keeps, and the enricher hedged "may be a dbSNP merge, or
a coordinate from another build". Neither is the case: a PAR base is one place spelled on two contigs
(`@par-one-place`). The refusal stays (a Y row selects no record in a GRCh38 analysis set) and so does
the verdict; the sentences now name the twin and the X spelling to author.

PAR1 maps at offset 0, which would hide a comparison that ignored the offset, so every case runs on a
PAR2 variant too (`rs184115031`, X:155773979 and Y:56960499). The guard is pinned from the other side:
the partner position with another `ref` is not a twin and keeps today's sentence.
"""

from typing import Any

import pytest
from just_dna_compiler.hints import inspect_rows
from just_dna_compiler.resolution import pseudoautosomal_twin, resolve_from_table, resolve_positional_rows
from just_dna_format.pgx import PharmVariantRow
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.spec import VariantRow
from just_dna_format.vrs import par_partner

#: (rsid, the X locus's start, ref, alt): one variant in each pseudoautosomal region.
PAR_VARIANTS = [
    pytest.param(("rs137852556", 640851, "C", "T"), id="PAR1"),
    pytest.param(("rs184115031", 155773979, "A", "G"), id="PAR2"),
]

TWIN = "pseudoautosomal twin"


def _y_start(x_start: int) -> int:
    partner = par_partner("X", x_start)
    assert partner is not None and partner[0] == "Y"
    return partner[1]


def _x_locus(
    rsid: str, start: int, ref: str, alt: str, *, judged_start: int, judged_ref: str | None
) -> ResolutionRow:
    """The X locus as enrich writes it for a subject authored on Y: `different_event` about that coordinate."""
    return ResolutionRow(
        variant_key=rsid,
        rsid=rsid,
        chrom="X",
        start=start,
        ref=ref,
        alts=alt,
        genome_build="GRCh38",
        locus_index=0,
        authored_event="different_event",
        judged_coordinate=authored_coordinate_key("Y", judged_start, judged_ref),
    )


def _variant(rsid: str, start: int, ref: str, alt: str) -> VariantRow:
    return VariantRow(
        rsid=rsid,
        chrom="Y",
        start=start,
        ref=ref,
        alts=alt,
        genotype=f"{ref}/{alt}",
        state="risk",
        conclusion="c",
    )


@pytest.mark.parametrize("variant", PAR_VARIANTS)
def test_the_strict_refusal_names_the_twin_and_the_x_spelling(variant: tuple[str, int, str, str]) -> None:
    rsid, x_start, ref, alt = variant
    y_start = _y_start(x_start)
    locus = _x_locus(rsid, x_start, ref, alt, judged_start=y_start, judged_ref=ref)
    outcome = resolve_from_table([_variant(rsid, y_start, ref, alt)], {rsid: [locus]})
    (ladder,) = outcome.ladders
    assert getattr(ladder.warning, "code", None) == "rsid_coordinate_disagrees"
    assert "(reference disagreement — " in ladder.warning, "the pinned phrase stays"
    assert f"Y:{y_start} is the {TWIN} of X:{x_start}" in ladder.warning
    assert f"author X:{x_start}" in ladder.warning
    assert "dbSNP merge" not in ladder.warning and "another build" not in ladder.warning
    (refusal,) = outcome.channels(strict=True)[0]
    assert f"author X:{x_start}" in refusal and refusal.endswith(
        "Fix one of the two, or compile without strict."
    )
    assert [v.chrom for v in outcome.variants] == ["Y"], "the authored value is kept, as before"


@pytest.mark.parametrize("variant", PAR_VARIANTS)
def test_the_partner_position_with_another_ref_is_no_twin(variant: tuple[str, int, str, str]) -> None:
    """Partner coordinates say "same place", never "same variant": another `ref` keeps today's sentence."""
    rsid, x_start, ref, alt = variant
    y_start = _y_start(x_start)
    other_ref = next(base for base in "ACGT" if base not in (ref, alt))
    locus = _x_locus(rsid, x_start, ref, alt, judged_start=y_start, judged_ref=other_ref)
    outcome = resolve_from_table([_variant(rsid, y_start, other_ref, alt)], {rsid: [locus]})
    (ladder,) = outcome.ladders
    assert ladder.warning.endswith("(reference disagreement)."), ladder.warning
    assert TWIN not in ladder.warning


@pytest.mark.parametrize("variant", PAR_VARIANTS)
def test_the_positional_contradiction_names_the_twin(variant: tuple[str, int, str, str]) -> None:
    rsid, x_start, ref, alt = variant
    y_start = _y_start(x_start)
    row = PharmVariantRow(
        rsid=rsid,
        chrom="Y",
        start=y_start,
        ref=ref,
        gene="SHOX",
        genotype=f"{ref}/{alt}",
        drug="d",
        conclusion="c",
    )
    locus = _x_locus(rsid, x_start, ref, alt, judged_start=y_start, judged_ref=ref)
    report = resolve_positional_rows([row], {row.variant_key: [locus]})
    (sentence,) = report.contradicted
    assert "chrom='Y' contradicts" in sentence, "the contradiction stands"
    assert f"Y:{y_start} is the {TWIN} of X:{x_start}" in sentence and f"author X:{x_start}" in sentence


@pytest.mark.parametrize(
    ("chrom", "start", "ref", "loci", "expected"),
    [
        pytest.param("Y", 56960499, "A", [("X", 155773979, "A")], ("X", 155773979), id="PAR2-twin"),
        pytest.param("chrY", 640851, "c", [("chrX", 640851, "C")], ("X", 640851), id="spellings-fold"),
        pytest.param(
            "Y", 56960499, "A", [("X", 56960499, "A")], None, id="PAR2-same-number-is-not-the-partner"
        ),
        pytest.param("Y", 640851, None, [("X", 640851, "C")], None, id="no-ref-withholds"),
        pytest.param("X", 640851, "C", [("Y", 640851, "C")], None, id="only-the-Y-direction"),
        pytest.param("Y", 3_000_000, "A", [("X", 3_000_000, "A")], None, id="outside-the-PAR"),
    ],
)
def test_the_twin_predicate(
    chrom: str, start: int, ref: str | None, loci: list[tuple[str, int, str]], expected: Any
) -> None:
    assert pseudoautosomal_twin(chrom, start, ref, loci) == expected


def test_a_build_without_a_par_table_withholds() -> None:
    assert pseudoautosomal_twin("Y", 640851, "C", [("X", 640851, "C")], build="GRCh37") is None


_HEADER = "rsid,chrom,start,ref,alts,genotype,state,conclusion"


@pytest.mark.parametrize("variant", PAR_VARIANTS)
def test_lint_names_two_rows_that_differ_only_as_twins(variant: tuple[str, int, str, str]) -> None:
    rsid, x_start, ref, alt = variant
    y_start = _y_start(x_start)
    text = "\n".join(
        [
            _HEADER,
            f"{rsid},X,{x_start},{ref},{alt},{ref}/{alt},risk,c",
            f"{rsid},Y,{y_start},{ref},{alt},{ref}/{alt},risk,c",
        ]
    )
    report = inspect_rows("variants.csv", text)
    (duplicate,) = [f for f in report.findings if "duplicate of row" in f.message]
    assert duplicate.level == "error", "one place is one row: the refusal stays"
    assert (
        f"Y:{y_start} and X:{x_start}" in duplicate.message
        and f"keep the X:{x_start} row" in duplicate.message
    )


def test_lint_says_nothing_of_twins_for_an_ordinary_duplicate() -> None:
    text = f"{_HEADER}\nrs137852556,X,640851,C,T,C/T,risk,c\nrs137852556,X,640851,C,T,C/T,risk,c"
    report = inspect_rows("variants.csv", text)
    (duplicate,) = [f for f in report.findings if "duplicate of row" in f.message]
    assert TWIN not in duplicate.message
