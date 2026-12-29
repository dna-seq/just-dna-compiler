"""`sv_extents.csv`'s row model and the rule for when a sample's structural call is a row's allele (RM688).

The boundary tests use a real ClinVar GRCh38 deletion, the 926 bp MSH2 deletion `compiler/tests/test_symbolic_alleles.py`
already uses (rs1667266283, POS 2:47475521, `<DEL:926>`), so its affected bases are 47475522-47476447. The
calls are a sample's, built around it: each is placed so its reciprocal overlap or distance sits on one
side of a threshold, and the expected answer is computed from the thresholds rather than typed.

The measured examples come from docs/probes/SV_EXTENT_THRESHOLDS.md (RM752). The gnomAD v4.1
event is the call and each published dbVar extent supplies the row, all on GRCh38.
"""

from dataclasses import replace
from fractions import Fraction

import pytest
from just_dna_format.sv_extents import (
    SV_CALL_REASON_ANSWERS,
    SV_CALL_REASONS,
    SV_DUPLICATION_OVERLAP_MATCH,
    SV_INSERTION_SIZE_SIMILARITY,
    SV_INSERTION_START_DISTANCE,
    SV_OVERLAP_MATCH,
    SV_OVERLAP_UNKNOWN,
    StructuralCall,
    SvExtentRow,
    sv_any_call_matches,
    sv_call_matches,
    sv_call_verdict,
)
from pydantic import ValidationError

#: The match threshold of each type with an extent on the reference.
_MATCH = {"DEL": SV_OVERLAP_MATCH, "DUP": SV_DUPLICATION_OVERLAP_MATCH, "INV": SV_OVERLAP_MATCH}

_START = 47475521
_ALLELE = "<DEL:926>"
_LENGTH = 926


def _deletion(start: int, length: int | None, **extra: tuple[int, int]) -> StructuralCall:
    return StructuralCall("DEL", start, length, **extra)


def _same_start_overlap(length: int) -> Fraction:
    """Reciprocal overlap of a call sharing the row's POS: the shorter over the longer."""
    return Fraction(min(length, _LENGTH), max(length, _LENGTH))


def _extent(**cells: object) -> SvExtentRow:
    return SvExtentRow.model_validate({"chrom": "2", "start": _START, "allele": _ALLELE, **cells})


# ── the reasons are a closed, pairwise-distinct set, each tied to one answer ─────────────────────


def test_every_reason_carries_exactly_one_answer() -> None:
    assert set(SV_CALL_REASON_ANSWERS) == SV_CALL_REASONS


# ── the measured events, under the 0.15 rule ─────────────────────────────────────────────────────


def test_each_gnomad_deletion_matches_only_its_own_extent() -> None:
    # The seven gnomAD v4.1 deletions from § 9, identified in the probe by locus, contig, POS and END.
    # POS is the padding base, so the deleted length is END - POS.
    deletions = {
        "LCE3B/C": ("chr1", 152583066, 152615264),
        "GSTM1": ("chr1", 109687618, 109711972),
        "UGT2B17": ("chr4", 68508085, 68625398),
        "APOBEC3B": ("chr22", 38962359, 38992384),
        "IRGM": ("chr5", 150823449, 150843701),
        "NEGR1": ("chr1", 72300641, 72346156),
        "HBA": ("chr16", 172000, 177475),
    }
    for locus, (chrom, pos, end) in deletions.items():
        call = StructuralCall("DEL", pos, end - pos, chrom=chrom)
        for other, (contig, start, stop) in deletions.items():
            verdict = sv_call_verdict(start, f"<DEL:{stop - start}>", call, chrom=contig)
            if locus == other:
                assert verdict == (True, "overlap")
            else:
                # All other loci are disjoint, including the three on chr1. Each is a definite no.
                assert verdict == (False, "apart" if chrom == contig else "other_contig")


@pytest.mark.parametrize(
    ("kind", "chrom", "pos", "end", "closer", "looser", "looser_expected"),
    [
        pytest.param(
            "DUP",
            "chr22",
            20354742,
            20362067,
            (20354648, 20361718),  # nstd256
            (20355100, 20359708),  # nstd256, between 0.6 and 0.7
            (True, "overlap"),
            id="gnomAD-SV_v3_DUP_chr22_4f00171d",
        ),
        pytest.param(
            "INV",
            "chr14",
            65375819,
            65376644,
            (65375816, 65376655),  # nstd256
            (65375858, 65376416),  # nstd162
            (None, "overlap_partial"),
            id="gnomAD-SV_v3_INV_chr14_7d152e48",
        ),
    ],
)
def test_gnomad_span_against_two_dbvar_extents(
    kind: str,
    chrom: str,
    pos: int,
    end: int,
    closer: tuple[int, int],
    looser: tuple[int, int],
    looser_expected: tuple[bool | None, str],
) -> None:
    """The second extent is under 0.7 for both types: a duplication's own threshold (RM752) makes it a match,
    an inversion's stays unknown."""
    call = StructuralCall(kind, pos, end - pos, chrom=chrom)
    for (start, stop), expected in [(closer, (True, "overlap")), (looser, looser_expected)]:
        overlap = Fraction(min(end, stop) - max(pos, start), max(end - pos, stop - start))
        assert SV_OVERLAP_UNKNOWN <= overlap
        assert (overlap >= _MATCH[kind]) is (expected[0] is True)
        assert (overlap >= SV_OVERLAP_MATCH) is ((start, stop) == closer)
        assert sv_call_verdict(start, f"<{kind}:{stop - start}>", call, chrom=chrom) == expected


def test_gnomad_insertion_against_two_dbvar_extents() -> None:
    # gnomAD-SV_v3_INS_chr22_815307c7. Insertions give POS and inserted length directly.
    pos, length = 37529107, 598
    call = StructuralCall("INS", pos, length, chrom="chr22")
    for start, size, expected in [
        (37529116, 596, (True, "insertion_near")),  # nssv14395746
        (37529139, 298, (False, "apart")),  # nssv14655611 is near but too short, a definite no
    ]:
        assert abs(start - pos) <= SV_INSERTION_START_DISTANCE
        similarity = Fraction(min(size, length), max(size, length))
        assert (similarity >= SV_INSERTION_SIZE_SIMILARITY) is expected[0]
        assert sv_call_verdict(start, f"<INS:{size}>", call, chrom="chr22") == expected


@pytest.mark.parametrize("kind", sorted(_MATCH))
@pytest.mark.parametrize(
    "extent", [{}, {"length_min": 900, "length_max": 1100}, {"start_min": 0, "start_max": 2000}], ids=str
)
def test_each_type_matches_from_its_own_threshold_whatever_range_the_row_states(
    kind: str, extent: dict[str, int]
) -> None:
    """A 1,000-base row at 1000. The held part sits at, just under, and at the unknown floor's two sides, and a row that
    states one range holds the other part to the same number, so stating more never turns a match unknown."""
    start, length, allele = 1000, 1000, f"<{kind}:1000>"
    row = (
        SvExtentRow.model_validate({"chrom": "1", "start": start, "allele": allele, **extent})
        if extent
        else None
    )
    match, floor = int(_MATCH[kind] * length), int(SV_OVERLAP_UNKNOWN * length)
    for bases, expected in [(match, True), (match - 1, None), (floor, None), (floor - 1, False)]:
        # With a stated length the place carries the overlap; otherwise a shorter call from the row's start does.
        call = (
            StructuralCall(kind, start + length - bases, length)
            if "length_min" in extent
            else StructuralCall(kind, start, bases)
        )
        assert sv_call_matches(start, allele, call, row) is expected, bases


# ── the default rule for a deletion, with and without an extent row ──────────────────────────────


@pytest.mark.parametrize("extent", [None, _extent(contained_counts=False)], ids=["no_extent", "with_extent"])
@pytest.mark.parametrize(("share", "expected"), [(0.8, True), (0.6, None), (0.3, False)])
def test_reciprocal_overlap_decides_a_deletion(
    extent: SvExtentRow | None, share: float, expected: bool | None
) -> None:
    length = round(_LENGTH * share)
    overlap = _same_start_overlap(length)
    assert (overlap >= SV_OVERLAP_MATCH) is (expected is True)
    assert (SV_OVERLAP_UNKNOWN <= overlap < SV_OVERLAP_MATCH) is (expected is None)
    assert sv_call_matches(_START, _ALLELE, _deletion(_START, length), extent) is expected


def test_overlap_is_read_on_the_affected_bases_after_the_padding_base() -> None:
    """A call written at the first deleted base instead of the padding base is shifted by one: still a match."""
    exact = sv_call_verdict(_START, _ALLELE, _deletion(_START, _LENGTH))
    shifted = sv_call_verdict(_START, _ALLELE, _deletion(_START + 1, _LENGTH))
    assert exact == (True, "overlap")
    assert shifted == (True, "overlap")
    # A call that shares only the padding base and none of the deleted bases overlaps nothing.
    before = sv_call_verdict(_START, _ALLELE, _deletion(_START - _LENGTH, _LENGTH))
    assert before == (False, "apart")


def test_a_call_with_no_length_is_unknown_never_absent() -> None:
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START, None)) == (None, "no_length")


@pytest.mark.parametrize(
    ("sv_type", "expected"),
    [
        ("DEL", (True, "overlap")),
        ("<DEL:ME>", (True, "overlap")),
        ("CNV", (None, "type_undecidable")),
        ("BND", (None, "type_undecidable")),
        ("DUP", (False, "type_differs")),
        ("INV", (False, "type_differs")),
    ],
)
def test_the_first_level_type_decides_first(sv_type: str, expected: tuple[bool | None, str]) -> None:
    assert sv_call_verdict(_START, _ALLELE, StructuralCall(sv_type, _START, _LENGTH)) == expected


def test_dup_against_ins_is_unknown_in_both_directions() -> None:
    assert sv_call_matches(_START, "<DUP:300>", StructuralCall("INS", _START, 300)) is None
    assert sv_call_matches(_START, "<INS:300>", StructuralCall("DUP", _START, 300)) is None


def test_another_contig_is_false() -> None:
    call = StructuralCall("DEL", _START, _LENGTH, chrom="chr3")
    assert sv_call_verdict(_START, _ALLELE, call, chrom="2") == (False, "other_contig")
    assert (
        sv_call_matches(_START, _ALLELE, StructuralCall("DEL", _START, _LENGTH, chrom="chr2"), chrom="2")
        is True
    )


def test_the_calls_own_confidence_intervals_never_turn_could_be_there_into_yes() -> None:
    """With no stated range the call is read as written first (the § 9 addendum): a yes stands, a no stands
    only when the widened call misses too, and an answer only CIPOS/CIEND reach is unknown."""
    as_written = _deletion(_START + 10, _LENGTH, cipos=(-50, 50), ciend=(-50, 50))
    assert sv_call_verdict(_START, _ALLELE, as_written) == (True, "overlap")
    # Shifted so far that the point overlap is below 0.5, but CIPOS/CIEND reach back to the row.
    shift = _LENGTH // 2 + 100
    assert sv_call_matches(_START, _ALLELE, _deletion(_START + shift, _LENGTH)) is False
    widened = _deletion(_START + shift, _LENGTH, cipos=(-shift, 0), ciend=(-shift, 0))
    assert sv_call_verdict(_START, _ALLELE, widened) == (None, "widened_only")
    # An extent row stating only contained_counts states no range: the same widened call stays unknown.
    assert sv_call_verdict(_START, _ALLELE, widened, _extent(contained_counts=False)) == (
        None,
        "widened_only",
    )
    short_reach = _deletion(_START + shift, _LENGTH, cipos=(-50, 50), ciend=(-50, 50))
    assert sv_call_verdict(_START, _ALLELE, short_reach) == (False, "apart")


def test_a_call_covering_the_row_only_when_widened_is_unknown() -> None:
    """As written it starts 100 bases into the row; only its CIPOS reaches back over the row's first base."""
    call = _deletion(_START + 100, 3000, cipos=(-200, 0))
    assert sv_call_verdict(_START, _ALLELE, replace(call, cipos=(0, 0)), _extent(contained_counts=True)) == (
        False,
        "apart",
    )
    assert sv_call_verdict(_START, _ALLELE, call, _extent(contained_counts=True)) == (None, "widened_only")
    # A cover the row does not count is no whether or not the widened call covers: both reads agree.
    assert sv_call_verdict(_START, _ALLELE, call, _extent(contained_counts=False)) == (False, "apart")


def test_an_insertion_near_only_through_its_cipos_is_unknown() -> None:
    far = StructuralCall("INS", _START + SV_INSERTION_START_DISTANCE + 100, 300)
    assert sv_call_verdict(_START, "<INS:300>", far) == (False, "apart")
    reaching = replace(far, cipos=(-200, 0))
    assert sv_call_verdict(_START, "<INS:300>", reaching) == (None, "widened_only")


def test_against_a_stated_range_the_widened_call_is_the_rule() -> None:
    """A stated range keeps § 9's rule: the paper's range and the call's interval meet or do not."""
    shift = _LENGTH // 2 + 100
    widened = _deletion(_START + shift, _LENGTH, cipos=(-shift, 0), ciend=(-shift, 0))
    stated = _extent(start_min=_START - 10, start_max=_START + 10, length_min=900, length_max=950)
    assert sv_call_verdict(_START, _ALLELE, widened, stated) == (True, "within_stated_extent")


def test_with_a_stated_start_a_length_met_only_widened_is_unknown() -> None:
    """The pm's ruling on reading 2 (§ 9, 2026-12-25): one stated range widens only its own part. The start is
    in the stated range; the length, still under the default, is 400 of 926 as written and reaches the row's
    length only through CIEND."""
    starts = _extent(start_min=_START - 400, start_max=_START + 400)
    call = _deletion(_START, 400, ciend=(0, 600))
    assert _same_start_overlap(400) < SV_OVERLAP_UNKNOWN
    assert sv_call_verdict(_START, _ALLELE, replace(call, ciend=(0, 0)), starts) == (False, "apart")
    assert sv_call_verdict(_START, _ALLELE, call, starts) == (None, "widened_only")


def test_with_a_stated_length_a_place_met_only_widened_is_unknown() -> None:
    """The length is in the stated range; the place, still under the default, overlaps the row below 0.5 as
    written and reaches it only through CIPOS."""
    lengths = _extent(length_min=900, length_max=950)
    shift = _LENGTH // 2 + 100
    call = _deletion(_START + shift, _LENGTH, cipos=(-shift, 0))
    assert sv_call_verdict(_START, _ALLELE, replace(call, cipos=(0, 0)), lengths) == (False, "apart")
    assert sv_call_verdict(_START, _ALLELE, call, lengths) == (None, "widened_only")


def test_with_a_stated_length_an_insertion_near_only_through_its_cipos_is_unknown() -> None:
    allele = "<INS:300>"
    lengths = SvExtentRow.model_validate(
        {"chrom": "2", "start": _START, "allele": allele, "length_min": 250, "length_max": 350}
    )
    far = StructuralCall("INS", _START + SV_INSERTION_START_DISTANCE + 100, 300)
    assert sv_call_verdict(_START, allele, far, lengths) == (False, "apart")
    assert sv_call_verdict(_START, allele, replace(far, cipos=(-200, 0)), lengths) == (None, "widened_only")


def test_with_stated_ranges_a_cover_reached_only_widened_is_unknown() -> None:
    """Step 5 is not a stated range, so with one range or both stated a cover only CIPOS reaches is unknown
    too, even where the row counts a cover (the builder's reading; the pm's ruling names the two parts only)."""
    starts = _extent(start_min=_START - 400, start_max=_START + 400, contained_counts=True)
    call = _deletion(_START + 100, 3000, cipos=(-200, 0))
    assert sv_call_verdict(_START, _ALLELE, replace(call, cipos=(0, 0)), starts) == (False, "apart")
    assert sv_call_verdict(_START, _ALLELE, call, starts) == (None, "widened_only")
    # A second stated range does not loosen the cover: both parts are the paper's, the cover still is not.
    both = _extent(
        start_min=_START - 400, start_max=_START + 400, length_min=900, length_max=950, contained_counts=True
    )
    assert sv_call_verdict(_START, _ALLELE, call, both) == (None, "widened_only")


# ── a larger call covering the row's whole extent follows contained_counts ───────────────────────


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        (True, (True, "contained_counts")),
        (False, (False, "contained_not_counted")),
        (None, (None, "contained_unstated")),
    ],
)
def test_a_covering_call_follows_contained_counts(
    counts: bool | None, expected: tuple[bool | None, str]
) -> None:
    whole_gene = _deletion(_START - 5000, _LENGTH + 10000)
    assert _same_start_overlap(_LENGTH + 10000) < SV_OVERLAP_UNKNOWN
    extent = _extent(contained_counts=counts) if counts is not None else None
    assert sv_call_verdict(_START, _ALLELE, whole_gene, extent) == expected


def test_a_call_inside_the_row_is_not_a_covering_call() -> None:
    inner = _deletion(_START + 100, 200)
    assert sv_call_verdict(_START, _ALLELE, inner, _extent(contained_counts=True)) == (False, "apart")


# ── a stated range replaces that part of the default ─────────────────────────────────────────────


def test_a_stated_extent_replaces_the_overlap() -> None:
    """A paper giving wide breakpoints: a call the default reads as unknown falls inside the stated ranges."""
    call = _deletion(_START + 300, 600)
    assert sv_call_matches(_START, _ALLELE, call) is None
    wide = _extent(start_min=_START - 500, start_max=_START + 500, length_min=500, length_max=1500)
    assert sv_call_verdict(_START, _ALLELE, call, wide) == (True, "within_stated_extent")
    narrow = _extent(start_min=_START - 10, start_max=_START + 10, length_min=900, length_max=950)
    assert sv_call_verdict(_START, _ALLELE, call, narrow) == (False, "apart")


def test_a_stated_length_leaves_only_the_place_to_the_default() -> None:
    """Only a length range: a call inside it is judged by where it sits, as if it had the row's length."""
    lengths = _extent(length_min=500, length_max=2000)
    # A 1,800-base call from the row's own start: overlap alone is 926/1800 (unknown), but the paper allows
    # the length and the place is exact.
    assert _same_start_overlap(1800) < SV_OVERLAP_MATCH
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START, 1800), lengths) == (
        True,
        "within_stated_extent",
    )
    # The same length shifted by 40 % of the row: two row-length intervals overlap 0.6, so unknown.
    shift = round(_LENGTH * 0.4)
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START + shift, 1000), lengths) == (
        None,
        "overlap_partial",
    )
    # Outside the length range and not covering the row (it starts 200 bases in): no.
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START + 200, 2500), lengths) == (False, "apart")
    # Outside the range from the row's own start: it covers the row, and the row does not say whether that counts.
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START, 2500), lengths) == (None, "contained_unstated")


def test_a_stated_start_leaves_only_the_length_to_the_default() -> None:
    """Only a start range: a call starting inside it is judged by size similarity alone."""
    starts = _extent(start_min=_START - 400, start_max=_START + 400)
    shifted = _START + 350  # overlap alone would be about 0.62
    assert sv_call_verdict(_START, _ALLELE, _deletion(shifted, _LENGTH), starts) == (
        True,
        "within_stated_extent",
    )
    assert sv_call_verdict(_START, _ALLELE, _deletion(shifted, 600), starts) == (None, "overlap_partial")
    assert sv_call_verdict(_START, _ALLELE, _deletion(_START + 401, _LENGTH), starts) == (False, "apart")


def _covering(share: float) -> StructuralCall:
    """A call around the row's whole extent, centred on it, whose reciprocal overlap is about `share`."""
    length = round(_LENGTH / share)
    return _deletion(_START - (length - _LENGTH) // 2, length)


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        (True, [(True, "contained_counts"), (True, "contained_counts"), (True, "overlap")]),
        (False, [(False, "contained_not_counted"), (None, "overlap_partial"), (True, "overlap")]),
        (None, [(None, "contained_unstated"), (None, "overlap_partial"), (True, "overlap")]),
    ],
    ids=["counts", "not_counted", "unset"],
)
def test_a_covering_call_the_row_counts_matches_at_any_overlap(
    counts: bool | None, expected: list[tuple[bool | None, str]]
) -> None:
    """The § 9 addendum: one covering call at overlaps of 0.4, 0.6 and 0.75 under each value of
    `contained_counts`. A counted cover is a match from 0.5 up to 0.7 too; an uncounted or unruled one stays
    unknown there, since it may be the row's own event measured loosely."""
    calls = [_covering(share) for share in (0.4, 0.6, 0.75)]
    overlaps = [Fraction(_LENGTH, call.length or 0) for call in calls]
    assert overlaps[0] < SV_OVERLAP_UNKNOWN <= overlaps[1] < SV_OVERLAP_MATCH <= overlaps[2]
    extent = _extent(contained_counts=counts) if counts is not None else None
    assert [sv_call_verdict(_START, _ALLELE, call, extent) for call in calls] == expected


# ── insertions: truvari's numbers ────────────────────────────────────────────────────────────────


def test_an_insertion_is_matched_by_distance_and_size_similarity() -> None:
    allele, length = "<INS:300>", 300
    near = StructuralCall("INS", _START + SV_INSERTION_START_DISTANCE, length)
    far = StructuralCall("INS", _START + SV_INSERTION_START_DISTANCE + 1, length)
    similar = round(length * SV_INSERTION_SIZE_SIMILARITY)
    assert sv_call_verdict(_START, allele, near) == (True, "insertion_near")
    assert sv_call_verdict(_START, allele, far) == (False, "apart")
    assert sv_call_matches(_START, allele, StructuralCall("INS", _START, similar)) is True
    assert sv_call_matches(_START, allele, StructuralCall("INS", _START, similar - 1)) is False
    # Position intervals say nothing about an inserted length: they widen the start only.
    wide = StructuralCall("INS", _START + 200, 100, cipos=(-200, 200), ciend=(-200, 200))
    assert sv_call_matches(_START, allele, wide) is False


# ── several calls combine by Kleene's "or" ───────────────────────────────────────────────────────


def test_several_calls_combine_by_kleene_or() -> None:
    match, unknown, miss = _deletion(_START, _LENGTH), _deletion(_START, None), _deletion(_START, 100)
    assert sv_any_call_matches(_START, _ALLELE, [miss, unknown, match]) is True
    assert sv_any_call_matches(_START, _ALLELE, [miss, unknown]) is None
    assert sv_any_call_matches(_START, _ALLELE, [miss]) is False
    assert sv_any_call_matches(_START, _ALLELE, []) is False


# ── the inputs a verdict refuses rather than answers ─────────────────────────────────────────────


def test_an_unusable_row_allele_or_a_foreign_extent_row_is_an_error_not_a_no() -> None:
    with pytest.raises(ValueError, match="carries no length"):
        sv_call_verdict(_START, "<DEL>", _deletion(_START, _LENGTH))
    with pytest.raises(ValueError, match="describes"):
        sv_call_verdict(_START, "<DEL:500>", _deletion(_START, 500), _extent(contained_counts=True))
    with pytest.raises(ValueError, match="low offset"):
        StructuralCall("DEL", _START, _LENGTH, cipos=(10, -10))


@pytest.mark.parametrize(
    "extent, field",
    [
        (_extent(start=_START + 1, contained_counts=True), "start"),
        (_extent(chrom="7", contained_counts=True), "chrom"),
        (_extent(rsid="rs1667266283", chrom=None, start=0, contained_counts=True), "start"),
        (_extent(rsid="rs1667266283", chrom="7", start=None, contained_counts=True), "chrom"),
    ],
)
def test_an_extent_at_another_position_is_an_error(extent: SvExtentRow, field: str) -> None:
    with pytest.raises(ValueError, match=f"the extent row describes {field}"):
        sv_call_verdict(_START, _ALLELE, _deletion(_START, _LENGTH), extent, chrom="2")


@pytest.mark.parametrize("chrom, extent_chrom", [("chr2", "2"), (None, "2"), ("2", None), (None, None)])
def test_folded_or_unstated_coordinates_do_not_disagree(chrom: str | None, extent_chrom: str | None) -> None:
    extent = _extent(
        rsid="rs1667266283", chrom=extent_chrom, start=None, allele=_ALLELE.lower(), contained_counts=True
    )
    covering = _deletion(_START, 3 * _LENGTH)
    assert sv_call_verdict(_START, _ALLELE, covering, extent, chrom=chrom).matches is True


# ── the row model's refusals ─────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("cells", "message"),
    [
        ({"allele": "T"}, "not a symbolic allele"),
        ({"allele": "<DEL>"}, "carries no length"),
        ({"allele": "<FOO:12>"}, "not one of the five"),
        ({"start_min": 1, "start_max": 2}, "leaves out the row's own start"),
        ({"length_min": 1000, "length_max": 2000}, "leaves out the allele's own length"),
        ({"length_min": 950, "length_max": 900}, "is above"),
        ({"start_min": _START}, "start_max"),
        ({}, "states nothing beyond its key"),
        ({"chrom": None, "contained_counts": True}, "needs its variant"),
    ],
)
def test_the_model_refuses(cells: dict[str, object], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        _extent(**cells)


def test_an_rsid_named_row_is_accepted_and_its_start_range_is_checked_against_the_variant_row() -> None:
    """The model cannot see the variant's start; `sv_extent_checks` holds the range against it."""
    row = SvExtentRow(rsid="rs1667266283", allele="<del:926>", start_min=1, start_max=2)
    assert row.start is None
