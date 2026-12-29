"""The structural-variant extent table, `sv_extents.csv` (0.15, RM688), and the rule for when one sample's
structural call is a module row's variant.

A `variants.csv` or `haplotypes.csv` row can name a structural allele with its length in the token (`<DEL:1500>`, RM5). A
deletion in a person's file rarely has the start and length a paper states, so without a stated rule
every consumer invents one and one module gives different answers in two apps. Two things close that:

* **`sv_extents.csv`**, an optional authored table keyed by variant and allele. It says how exactly the
  paper placed the event (a range for `start`, a range for the length) and whether a larger call that
  covers the row's whole extent counts as carrying it (`contained_counts`). It describes the claim, never
  a sample, so it is annotation. One row per allele, because a tolerance is per ALT: `alts=<DEL:5>,<DUP:9>`
  has two extents, and a column on the variant row could hold one.
* **`sv_call_verdict`**, one pure function a consumer calls with the row's `start` and allele, the extent
  row if the module has one, and one call. It answers true, false or unknown, with the reason. It reads
  no file and knows nothing about where the call came from.

**Which defaults were measured.** PROPOSAL_0_14_PT2 § 9 compared seven common gnomAD v4.1 deletions
with overlapping dbVar regions of every type returned by Ensembl (2026-12-24). Truvari's defaults
accepted 126 of 1,802 regions (7 %) and reciprocal overlap at 0.7 accepted 1,163 (65 %). On dbVar
calls of the same type at those loci the shares were 23 % and 73 % respectively (RM752, 2026-12-28).

The same probe (docs/probes/SV_EXTENT_THRESHOLDS.md) supports 0.7 for inversions on thin evidence
(43 events) and truvari's pair for insertions (`refdist` 500, `pctsize` 0.7). For duplications 0.7
misses too many published extents, so they match from 0.6 since 0.16 (`SV_DUPLICATION_OVERLAP_MATCH`).
The single-range readings of these thresholds (size similarity alone or place alone) remain unmeasured.

Format tier: pydantic and the standard library only.
"""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import ClassVar, NamedTuple

from pydantic import Field, field_validator, model_validator

from just_dna_format.alleles import (
    SYMBOLIC_ALLELE_TYPES,
    is_symbolic_allele,
    parse_symbolic_allele,
)
from just_dna_format.base import AuthoredModel, Companion, both_or_neither, since
from just_dna_format.keys import key_allele
from just_dna_format.spelling import ChromCell, fold_chrom

#: A deletion or inversion matches when the reciprocal overlap of its affected bases is at least this. For
#: deletions, 0.7 accepted 65 % of Ensembl's dbVar regions of every type against truvari's 7 %, and 73 % of
#: same-type calls against 23 %. It held for inversions (43 events) but missed too many duplications, which
#: have their own number below. With one stated range the thresholds on the remaining part alone are unmeasured.
SV_OVERLAP_MATCH: Fraction = Fraction(7, 10)

#: A duplication matches from this reciprocal overlap (0.16, RM752). On ten held-out chromosomes 0.7 accepted
#: 51.9 % of the published duplication extents against 70.7 % for deletions, and 0.6 accepted 73.0 %, while the
#: share matching a different event rose from 9.3 % to 12.6 %. One number for every length: a step at 1 kb would
#: give one event two rules either side of a length that is itself measured loosely.
SV_DUPLICATION_OVERLAP_MATCH: Fraction = Fraction(3, 5)

#: From this reciprocal overlap up to the type's match threshold the answer is unknown, never "no", unless the call
#: covers the row's whole extent and the row counts such a call (`contained_counts`), which matches at any
#: overlap. Below it, only a covering call can still count.
SV_OVERLAP_UNKNOWN: Fraction = Fraction(1, 2)

#: An insertion has no span on the reference, so its two starts must lie within this many bases.
#: RM752 supports truvari's `refdist` together with its `pctsize` on 393 common insertions.
SV_INSERTION_START_DISTANCE: int = 500

#: An insertion's two lengths must be at least this similar (shorter over longer). RM752 tested
#: truvari's `pctsize` together with the 500-base start distance.
SV_INSERTION_SIZE_SIMILARITY: Fraction = Fraction(7, 10)

#: Why `sv_call_verdict` answered as it did. One member per arm, pairwise distinct, so a consumer can tell
#: the unknowns apart (`@answered-is-not-absent`). Grouped by the answer each carries.
SV_CALL_REASONS: frozenset[str] = frozenset(
    {
        # True
        "overlap",  # reciprocal overlap at least the type's match threshold
        "within_stated_extent",  # inside every range the extent row states, the rest held to the default
        "insertion_near",  # an insertion within SV_INSERTION_START_DISTANCE and similar in size
        "contained_counts",  # a larger call covering the row's extent, the row says it counts: any overlap
        # None
        "type_undecidable",  # CNV, a breakend or an unknown type, or DUP against INS
        "no_length",  # the call states no length
        "overlap_partial",  # reciprocal overlap from SV_OVERLAP_UNKNOWN up to the type's match threshold
        "contained_unstated",  # a larger call covering the row's extent, and the row does not say
        "widened_only",  # only the call widened by its CIPOS/CIEND meets a part no stated range replaces
        # False
        "other_contig",  # the call is on another contig
        "type_differs",  # two different first-level types, none of them undecidable
        "contained_not_counted",  # a larger call covering the row's extent, and the row says it does not count
        "apart",  # none of the above: the call is another event
    }
)

#: The reason each answer may carry, for a consumer that groups by answer.
SV_CALL_REASON_ANSWERS: dict[str, bool | None] = {
    "overlap": True,
    "within_stated_extent": True,
    "insertion_near": True,
    "contained_counts": True,
    "type_undecidable": None,
    "no_length": None,
    "overlap_partial": None,
    "contained_unstated": None,
    "widened_only": None,
    "other_contig": False,
    "type_differs": False,
    "contained_not_counted": False,
    "apart": False,
}

#: Types that have an extent on the reference, read by reciprocal overlap.
_SPANNING_TYPES: frozenset[str] = frozenset({"DEL", "DUP", "INV"})


class SvExtentRow(AuthoredModel):
    """One row of `sv_extents.csv`: how exactly a paper placed one structural allele, and whether a
    larger call covering it counts.

    The variant is named as on `variants.csv` or `haplotypes.csv` (`rsid`, or `chrom` with `start`) and the allele is the
    symbolic token with its length. The key is the variant and the allele, so two deletions of different
    lengths at one position are two rows. Every range is optional; a row stating none of them and no
    `contained_counts` says nothing and is refused.
    """

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("rsid", "chrom", "start", "allele")
    #: The variant (`rsid`, or `chrom` + `start`) and at least one statement (`contained_counts`, a start
    #: range, a length range), as the cross product of the two choices: a row with its variant and nothing
    #: else says nothing the default rule does not. `contained_counts` with `rsid` first, the group a stub
    #: offers (the `ModelTermRow` precedent for a group wider than identity).
    REQUIRED_ANY_OF: ClassVar[tuple[frozenset[str], ...]] = tuple(
        identity | statement
        for identity in (frozenset({"rsid"}), frozenset({"chrom", "start"}))
        for statement in (
            frozenset({"contained_counts"}),
            frozenset({"start_min", "start_max"}),
            frozenset({"length_min", "length_max"}),
        )
    )
    _PAIRED_FIELDS: ClassVar[tuple[Companion, ...]] = (
        *both_or_neither("start_min", "start_max", "a range for `start` needs both bounds"),
        *both_or_neither("length_min", "length_max", "a range for the length needs both bounds"),
    )

    rsid: str | None = Field(
        default=None,
        json_schema_extra=since("0.15.0"),
        description="dbSNP identifier of the variant, as on its variant or haplotype row. Or name it by chrom + start.",
    )
    chrom: ChromCell = Field(
        default=None,
        json_schema_extra=since("0.15.0"),
        description="Chromosome of the variant, as on its variant or haplotype row. A 'chr' prefix is folded away.",
    )
    start: int | None = Field(
        default=None,
        ge=0,
        json_schema_extra=since("0.15.0"),
        description=(
            "VCF POS of the variant, as on its variant or haplotype row: the padding base before the event, so "
            "the first affected base is start + 1"
        ),
    )
    allele: str = Field(
        json_schema_extra=since("0.15.0"),
        description=(
            "The symbolic allele this extent describes, with its length, as the variant row states it in "
            "`alts`, `genotype` or `effect_allele` or the haplotype states it in `allele`, e.g. <DEL:1500>"
        ),
    )
    start_min: int | None = Field(
        default=None,
        ge=0,
        json_schema_extra=since("0.15.0"),
        description=(
            "Lowest `start` the paper allows, in the same VCF POS convention. With `start_max`, a call's "
            "start must fall in the range instead of the default overlap rule"
        ),
    )
    start_max: int | None = Field(
        default=None,
        ge=0,
        json_schema_extra=since("0.15.0"),
        description="Highest `start` the paper allows. Both bounds or neither, and the range holds the row's own start",
    )
    length_min: int | None = Field(
        default=None,
        ge=1,
        json_schema_extra=since("0.15.0"),
        description=(
            "Shortest length in bases the paper allows. With `length_max`, a call's length must fall in "
            "the range instead of the default overlap rule"
        ),
    )
    length_max: int | None = Field(
        default=None,
        ge=1,
        json_schema_extra=since("0.15.0"),
        description="Longest length the paper allows. Both bounds or neither, and the range holds the allele's own length",
    )
    contained_counts: bool | None = Field(
        default=None,
        json_schema_extra=since("0.15.0"),
        description=(
            "Whether a larger call covering this allele's whole extent counts as carrying it (a whole-gene "
            "deletion containing an exon deletion). Empty means the row does not say, and such a call is "
            "then unknown"
        ),
    )

    @field_validator("allele")
    @classmethod
    def _validate_allele(cls, v: str) -> str:
        _usable_allele(v)
        return v

    @model_validator(mode="after")
    def _validate_extent(self) -> "SvExtentRow":
        if self.rsid is None and (self.chrom is None or self.start is None):
            raise ValueError("an sv_extents.csv row needs its variant: rsid, or chrom + start")
        length = _usable_allele(self.allele).length
        for low, high, what in (
            (self.start_min, self.start_max, "start"),
            (self.length_min, self.length_max, "length"),
        ):
            if low is not None and high is not None and low > high:
                raise ValueError(f"{what}_min {low} is above {what}_max {high}")
        if (
            self.start is not None
            and self.start_min is not None
            and self.start_max is not None
            and not self.start_min <= self.start <= self.start_max
        ):
            raise ValueError(
                f"the start range {self.start_min}-{self.start_max} leaves out the row's own start {self.start}"
            )
        if (
            self.length_min is not None
            and self.length_max is not None
            and not self.length_min <= length <= self.length_max
        ):
            raise ValueError(
                f"the length range {self.length_min}-{self.length_max} leaves out the allele's own "
                f"length {length} ({self.allele})"
            )
        stated = (self.start_min, self.length_min, self.contained_counts)
        if all(value is None for value in stated):
            raise ValueError(
                "the row states nothing beyond its key: give a start range, a length range or contained_counts, "
                "or delete the row (a row with none of them is held to the default rule anyway)"
            )
        return self


class _UsableAllele(NamedTuple):
    type: str
    length: int


def _usable_allele(allele: str) -> _UsableAllele:
    """A symbolic allele's first-level type and its length, or a `ValueError` saying why it has none."""
    if not is_symbolic_allele(allele):
        raise ValueError(
            f"allele {allele!r} is not a symbolic allele: an extent describes a structural allele such as "
            f"<DEL:1500>, and a spelled allele's extent is its own bases"
        )
    parsed = parse_symbolic_allele(allele)
    if parsed is None:
        raise ValueError(
            f"allele {allele!r} is not one of the five structural types ({', '.join(sorted(SYMBOLIC_ALLELE_TYPES))}) "
            f"in the form <TYPE[:SUBTYPE]:LENGTH>"
        )
    if parsed.length is None or parsed.length <= 0:
        raise ValueError(
            f"allele {allele!r} carries no length: write it in the token, e.g. <{parsed.kind}:1500>"
        )
    return _UsableAllele(parsed.type, parsed.length)


@dataclass(frozen=True)
class StructuralCall:
    """One structural call from a sample's file, as `sv_call_verdict` reads it.

    `start` is the record's VCF POS (the padding base), the convention the module row uses. `length` is
    the call's length in bases: `FORMAT/LEN` first (RM314: a sample's own extent), else `abs(INFO/SVLEN)`,
    else `END - POS`. `None` when the call states none, which makes the answer unknown, never "no".
    `cipos` and `ciend` are the record's own confidence intervals, `(low, high)` offsets around POS and
    END. They widen the call's side against a range the extent row states; a part no stated range replaces
    is read as written first, and an answer only the widened call reaches there is unknown (`widened_only`).
    `sv_type` is the record's
    `INFO/SVTYPE` or its ALT token (`DEL`, `<DEL:ME>`, `BND`); only the first level is compared.
    """

    sv_type: str
    start: int
    length: int | None
    cipos: tuple[int, int] = (0, 0)
    ciend: tuple[int, int] = (0, 0)
    chrom: str | None = None

    def __post_init__(self) -> None:
        for name, (low, high) in (("cipos", self.cipos), ("ciend", self.ciend)):
            if low > high:
                raise ValueError(f"{name} {low},{high}: the low offset is above the high one")


class SvCallVerdict(NamedTuple):
    """`sv_call_verdict`'s answer: true, false or unknown, and the member of `SV_CALL_REASONS` that says why."""

    matches: bool | None
    reason: str


def _call_type(sv_type: str) -> str | None:
    """The first-level type of a call, or `None` when it is not one of the five (a breakend, `TRA`, a typo)."""
    first = sv_type.strip().strip("<>").split(":", 1)[0].upper()
    return first if first in SYMBOLIC_ALLELE_TYPES else None


def _intersects(low: int, high: int, range_min: int, range_max: int) -> bool:
    return low <= range_max and range_min <= high


def _kleene_or(left: bool | None, right: bool | None) -> bool | None:
    if left is True or right is True:
        return True
    if left is None or right is None:
        return None
    return False


def _kleene_and(left: bool | None, right: bool | None) -> bool | None:
    if left is False or right is False:
        return False
    if left is None or right is None:
        return None
    return True


def _overlap_verdict(row_type: str, overlap: Fraction) -> bool | None:
    """One spanning type's answer at one overlap. The single-range readings use the type's number too: held to
    0.7 there, a duplication that matches by default could turn unknown because the paper stated more."""
    if overlap >= (SV_DUPLICATION_OVERLAP_MATCH if row_type == "DUP" else SV_OVERLAP_MATCH):
        return True
    if overlap >= SV_OVERLAP_UNKNOWN:
        return None
    return False


def sv_call_verdict(
    start: int,
    allele: str,
    call: StructuralCall,
    extent: SvExtentRow | None = None,
    *,
    chrom: str | None = None,
) -> SvCallVerdict:
    """Is `call` the module row's structural allele? True, false or unknown, with the reason.

    `start` is the row's VCF POS and `allele` the symbolic ALT asked about (`<DEL:1500>`): a row with
    `alts=<DEL:5>,<DUP:9>` is asked once per allele. `extent` is that allele's `sv_extents.csv` row, if
    the module has one. `chrom`, when both it and `call.chrom` are given, must name the same contig.
    The rule, in SCHEMAS.md's words:

    1. **Type.** The first-level types agree. `CNV`, a breakend or another unknown type, or `DUP` against
       `INS`, is unknown; any other difference is false.
    2. **Length.** A call with no length is unknown.
    3. **`DEL`, `DUP`, `INV`.** Reciprocal overlap of the affected bases (start + 1 onward on both sides)
       at least 0.7 (0.6 for `DUP`) is a match, 0.5 up to that is unknown. A range the extent row states
       replaces that part: the call's start, or its length, must fall in it. With one range stated, the
       other part is held to the type's overlap thresholds alone (the length as size similarity, the place
       as the overlap of two intervals of the row's length). Those two readings were not measured.
    4. **`INS`.** Starts within 500 bases and size similarity at least 0.7 (truvari's numbers), each part
       replaced by a stated range.
    5. **A call covering the row's whole extent** is a match whenever `contained_counts` is true, at any
       overlap. Where step 3 says no, such a call follows `contained_counts`: false, or unknown when unset
       or when there is no extent row; any other call is false. From 0.5 up to the match threshold a covering
       call the row does not count stays unknown, since it may be the row's own event measured loosely.

    The call's `cipos`/`ciend` widen its side: the placement inside them closest to the row is the one
    compared. Against a stated range that is the whole rule, the paper's range and the call's interval
    meet or do not, so a row stating both ranges has both parts met by the widened call. Every other part
    (the place or the length no range replaces, an insertion's start distance, step 5's cover, whatever
    the row states) is first read as written, the stated parts still widened: a yes stands, and so does an unknown; a no stands only
    if the widened call misses too, and is otherwise unknown (`widened_only`), since "could be there" is
    not "is there" (PROPOSAL_0_14_PT2 § 9, the 2026-12-25 addendum). One stated range therefore widens
    only its own part, or stating a start range would loosen the length, and a second one does not loosen
    the cover. A `ValueError` means the inputs are not a usable row, never that the call does not match.
    The allele must carry a length and the extent must describe that allele at the row's position.
    Compare starts and contigs only when both sides state them, folding contigs with `fold_chrom`.
    """
    row_type, row_length = _usable_allele(allele)
    if extent is not None:
        if key_allele("allele", extent.allele) != key_allele("allele", allele):
            raise ValueError(f"the extent row describes {extent.allele}, not {allele}")
        if extent.start is not None and extent.start != start:
            raise ValueError(f"the extent row describes start {extent.start}, not {start}")
        if extent.chrom is not None and chrom is not None and fold_chrom(extent.chrom) != fold_chrom(chrom):
            raise ValueError(f"the extent row describes chrom {extent.chrom}, not {chrom}")
    if chrom is not None and call.chrom is not None and fold_chrom(chrom) != fold_chrom(call.chrom):
        return SvCallVerdict(False, "other_contig")
    call_type = _call_type(call.sv_type)
    if call_type is None or "CNV" in (row_type, call_type) or {row_type, call_type} == {"DUP", "INS"}:
        return SvCallVerdict(None, "type_undecidable")
    if row_type != call_type:
        return SvCallVerdict(False, "type_differs")
    if call.length is None or abs(call.length) == 0:
        return SvCallVerdict(None, "no_length")
    widened = _placed_verdict(start, row_type, row_length, call, extent, widen_default=True)
    as_written = _placed_verdict(start, row_type, row_length, call, extent, widen_default=False)
    if as_written.matches is not False or widened.matches is False:
        return as_written
    return SvCallVerdict(None, "widened_only")


class _Placement(NamedTuple):
    """Where a call may lie, each as a `(lowest, highest)` pair: its POS, its length, and its first and
    last affected base."""

    starts: tuple[int, int]
    lengths: tuple[int, int]
    first: tuple[int, int]
    last: tuple[int, int]


def _placement(row_type: str, call: StructuralCall) -> _Placement:
    length = abs(call.length) if call.length is not None else 0
    (pos_low, pos_high), (end_low, end_high) = call.cipos, call.ciend
    # A spanning call's length is END - POS, so its two intervals widen it; an insertion's is its SVLEN, which
    # neither CIPOS nor CIEND describes.
    lengths = (
        (length, length)
        if row_type == "INS"
        else (max(1, length + end_low - pos_high), length + end_high - pos_low)
    )
    return _Placement(
        starts=(call.start + pos_low, call.start + pos_high),
        lengths=lengths,
        first=(call.start + 1 + pos_low, call.start + 1 + pos_high),
        last=(call.start + length + end_low, call.start + length + end_high),
    )


def _placed_verdict(
    start: int,
    row_type: str,
    row_length: int,
    call: StructuralCall,
    extent: SvExtentRow | None,
    *,
    widen_default: bool,
) -> SvCallVerdict:
    """Steps 3 to 5 for a call whose type agrees and whose length is known.

    A stated range always meets the call widened by its `cipos`/`ciend`. Every part no stated range replaces
    (the default place or length, an insertion's start distance, the cover of step 5) reads the widened call
    only when `widen_default`, and the call as written otherwise.
    """
    widened = _placement(row_type, call)
    held_to_default = (
        widened if widen_default else _placement(row_type, replace(call, cipos=(0, 0), ciend=(0, 0)))
    )
    start_range = (extent.start_min, extent.start_max) if extent is not None else (None, None)
    length_range = (extent.length_min, extent.length_max) if extent is not None else (None, None)
    start_part: bool | None = None
    length_part: bool | None = None
    if start_range[0] is not None and start_range[1] is not None:
        start_part = _intersects(*widened.starts, start_range[0], start_range[1])
    if length_range[0] is not None and length_range[1] is not None:
        length_part = _intersects(*widened.lengths, length_range[0], length_range[1])

    if row_type == "INS":
        if start_part is None:
            nearest = min(max(start, held_to_default.starts[0]), held_to_default.starts[1])
            start_part = abs(nearest - start) <= SV_INSERTION_START_DISTANCE
        if length_part is None:
            closest = min(max(row_length, held_to_default.lengths[0]), held_to_default.lengths[1])
            length_part = (
                Fraction(min(closest, row_length), max(closest, row_length)) >= SV_INSERTION_SIZE_SIMILARITY
            )
        if start_part and length_part:
            stated = extent is not None and (extent.start_min is not None or extent.length_min is not None)
            return SvCallVerdict(True, "within_stated_extent" if stated else "insertion_near")
        # An insertion has no extent for a larger call to cover (step 5).
        return SvCallVerdict(False, "apart")

    # Affected bases, both sides from POS + 1, the call's first and last base each free inside its interval.
    row_first, row_last = start + 1, start + row_length
    (first_low, first_high), (last_low, last_high) = held_to_default.first, held_to_default.last
    first = min(max(row_first, first_low), first_high)
    last = max(first, min(max(row_last, last_low), last_high))
    shared = max(0, min(last, row_last) - max(first, row_first) + 1)
    overlap = Fraction(shared, max(row_length, last - first + 1))
    default = _overlap_verdict(row_type, overlap)
    if start_part is not None and length_part is not None:
        spanning: bool | None = start_part and length_part
        span_reason = "within_stated_extent" if spanning else "apart"
    elif start_part is not None:
        # The start is the paper's: hold only the length to the overlap, as if the call began where the row does.
        closest = min(max(row_length, held_to_default.lengths[0]), held_to_default.lengths[1])
        held = _overlap_verdict(row_type, Fraction(min(closest, row_length), max(closest, row_length)))
        spanning = _kleene_and(start_part, held)
        span_reason = {True: "within_stated_extent", None: "overlap_partial", False: "apart"}[spanning]
    elif length_part is not None:
        # The length is the paper's: hold only the place to the overlap, as if the call were the row's length.
        shifted = max(0, row_length - abs(first - row_first))
        held = _overlap_verdict(row_type, Fraction(shifted, row_length))
        spanning = _kleene_and(length_part, held)
        span_reason = {True: "within_stated_extent", None: "overlap_partial", False: "apart"}[spanning]
    else:
        spanning = default
        span_reason = {True: "overlap", None: "overlap_partial", False: "apart"}[spanning]

    if spanning is True:
        return SvCallVerdict(True, span_reason)
    # Step 5: a covering call the row counts is a match at any overlap (the § 9 addendum); one the row does not
    # count, or does not rule on, decides only where step 3 says no, since from 0.5 up to the match threshold it may
    # be the row's own event measured loosely.
    covers = first_low <= row_first and last_high >= row_last
    counts = extent.contained_counts if extent is not None else None
    if covers and counts is True:
        return SvCallVerdict(True, "contained_counts")
    if spanning is None or not covers:
        return SvCallVerdict(spanning, span_reason)
    return SvCallVerdict(counts, "contained_not_counted" if counts is False else "contained_unstated")


def sv_call_matches(
    start: int,
    allele: str,
    call: StructuralCall,
    extent: SvExtentRow | None = None,
    *,
    chrom: str | None = None,
) -> bool | None:
    """`sv_call_verdict(...).matches`: True, False, or `None` for unknown, which is never "no"."""
    return sv_call_verdict(start, allele, call, extent, chrom=chrom).matches


def sv_any_call_matches(
    start: int,
    allele: str,
    calls: Iterable[StructuralCall],
    extent: SvExtentRow | None = None,
    *,
    chrom: str | None = None,
) -> bool | None:
    """Several calls combined by Kleene's "or": one match is enough, and an unknown is never turned into a no.

    No calls answers False: none of the given calls is the variant. Whether the region was callable at
    all is the consumer's question, and this function does not answer it.
    """
    answer: bool | None = False
    for call in calls:
        answer = _kleene_or(answer, sv_call_matches(start, allele, call, extent, chrom=chrom))
        if answer is True:
            return True
    return answer
