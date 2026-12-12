"""Reference-free allele reduction (RM31), on the real pairs that motivated it.

Every case here is a spelling a real source publishes — ClinVar's and Ensembl's renderings of one SHOX
deletion, the three HBB records dbSNP files under `rs281864532`, the reciprocal insertion/deletion pair
under `rs1554917888`. No invented alleles: the whole question is what two *published* spellings of one
event have in common, and a fabricated pair would answer a different question.
"""

from just_dna_format.alleles import event_profile, parsimony_reduce


def test_the_two_published_spellings_of_the_shox_deletion_reduce_alike() -> None:
    """The case that produced RM31. ClinVar: `X:634689 CAG>C`. Ensembl: `X:634690 AGAG>AG`.

    One 2 bp AG deletion, anchored one base apart, with different amounts of flank carried. Comparing
    the strings said "different variant" and `rs1569493663` resolved to `not_found`.
    """
    clinvar = parsimony_reduce(["C", "CAG"])
    ensembl = parsimony_reduce(["AGAG", "AG"])
    assert clinvar == ensembl == frozenset({"", "AG"})


def test_a_substitution_is_left_exactly_as_written() -> None:
    """Nothing to strip, so nothing is stripped — reduction must not touch the common case."""
    assert parsimony_reduce(["C", "T"]) == frozenset({"C", "T"})
    assert parsimony_reduce(["A", "C", "T"]) == frozenset({"A", "C", "T"})


def test_the_shortest_allele_bounds_the_trim() -> None:
    """An allele consumed to `""` is the honest rendering of "the absence of what the others carry"."""
    assert parsimony_reduce(["G", "GT"]) == frozenset({"", "T"})
    assert parsimony_reduce(["GTT", "G"]) == frozenset({"", "TT"})


def test_a_multiallelic_indel_site_reduces_every_allele_against_the_shared_flank() -> None:
    """Real shape: one site offering the reference, a 2 bp deletion and a 2 bp insertion."""
    assert parsimony_reduce(["CAG", "C", "CAGAG"]) == frozenset({"", "AG", "AGAG"})


def test_a_single_allele_has_no_frame_and_is_returned_unchanged() -> None:
    """A lone string has nothing to be relative to, so there is no flank to identify — and saying
    otherwise would let a homozygous indel genotype be "reduced" to nothing at all."""
    assert parsimony_reduce(["C"]) == frozenset({"C"})
    assert parsimony_reduce(["CAG", "CAG"]) == frozenset({"CAG"})
    assert event_profile(["C"]) is None
    assert event_profile([]) is None


def test_the_event_profile_is_what_re_anchoring_cannot_change() -> None:
    """Sliding an indel inside a repeat moves it and can rotate its content; the size is the event."""
    assert event_profile(["C", "CAG"]) == event_profile(["AGAG", "AG"]) == frozenset({0, 2})
    # `rs281864532` really does file a 1 bp insertion and a 2 bp deletion under one rsID, and no
    # re-anchoring turns one into the other.
    assert event_profile(["G", "GT"]) == frozenset({0, 1})
    assert event_profile(["GTT", "G"]) == frozenset({0, 2})
    assert event_profile(["G", "GT"]) != event_profile(["GTT", "G"])


def test_the_reciprocal_pair_reduces_to_one_event_and_that_is_correct() -> None:
    """`rs1554917888` is filed as both `T>TA` and `TA>T` at one position in ClinVar.

    As *observed alleles* those two records offer the same two sequences — which of them is the
    reference is what differs, and a genotype cannot say. So reduction collapsing them is not a loss:
    the string comparison already accepted both for a `T/TA` genotype, and the honest reading is that a
    genotype naming both alleles fits either record.
    """
    assert parsimony_reduce(["T", "TA"]) == parsimony_reduce(["TA", "T"]) == frozenset({"", "A"})


def test_case_and_whitespace_do_not_decide_anything() -> None:
    assert parsimony_reduce([" c ", "cag"]) == frozenset({"", "AG"})


# ── RM537: a symbolic member spells no sequence, so the profile withholds ─────────────────────────
#
# The case is RM533's probe: CFTR F508del (`rs113993960`), a three-base deletion of `CTT`, left-normalized
# `7:117559590 ATCT>A` (the probe's FASTA read, ROADMAP RM533). A source
# that cannot write the bases writes `<DEL:3>`; `event_profile` used to count the token's seven
# characters and return `{3, 7}`, a confident profile no spelling in bases of the same event has.


def test_a_symbolic_member_withholds_the_profile() -> None:
    """`<DEL:3>` beside the deleted bases is the same event; the old code said `{3, 7}`."""
    assert event_profile(["<DEL:3>", "CTT"]) is None
    # Lengthless and malformed tokens withhold too: the guard is the shape (`<`), not a parse.
    assert event_profile(["<DEL>", "CTT"]) is None
    assert event_profile([" <del:3> ", "CTT"]) is None
    assert event_profile(["CTT", "C", "<DEL:3>"]) is None


def test_the_guard_reads_a_one_shot_iterable_once() -> None:
    """The parameter is an `Iterable`: a generator must reach the reduction whole, not exhausted."""
    assert event_profile(a for a in ["C", "CAG"]) == frozenset({0, 2})
    assert event_profile(a for a in ["<DEL:3>", "CTT"]) is None


def _same_event_by_profile(left: list[str], right: list[str]) -> bool | None:
    """CONSUMING.md's comparison, spelled as a consumer must: `None` on either side is *cannot say*."""
    a, b = event_profile(left), event_profile(right)
    if a is None or b is None:
        return None
    return a == b


def test_a_consumer_comparing_profiles_withholds_rather_than_reports_a_different_variant() -> None:
    """The symbolic spelling and the base spelling of F508del are one event: never a confident `False`."""
    symbolic, in_bases = ["<DEL:3>", "CTT"], ["ATCT", "A"]
    assert event_profile(in_bases) == frozenset({0, 3})
    assert _same_event_by_profile(symbolic, in_bases) is None
    # The stated cases keep their answers.
    assert _same_event_by_profile(["C", "CAG"], ["AGAG", "AG"]) is True
    assert _same_event_by_profile(["G", "GT"], ["GTT", "G"]) is False


# ── RM538: VCF's `*` is dropped (RM59's reading), `.` withholds ───────────────────────────────────
#
# `ALT=AG,*` is ordinary joint-caller output at a site an upstream deletion overlaps. `*` claims only
# that the sample's allele was not observable, so the event is what the other members spell. A `.`
# beside other members is a genotype's missing call: an unknown member, so the profile is unknown.


def test_an_unobservable_member_is_dropped_and_the_rest_reduces() -> None:
    """The SHOX deletion's Ensembl spelling with a joint caller's `*`: the old code said `{1, 2, 4}`."""
    assert event_profile(["AGAG", "AG", "*"]) == event_profile(["AGAG", "AG"]) == frozenset({0, 2})
    assert event_profile([" * ", "AGAG", "AG"]) == frozenset({0, 2})
    # Dropping `*` can leave one member, which has no frame: withheld, never `{1, 3}`.
    assert event_profile(["*", "CTT"]) is None
    assert event_profile(["*"]) is None


def test_a_missing_call_withholds_the_profile() -> None:
    """`.` is an allele nobody observed; dropping it would state a confident profile for a half call."""
    assert event_profile(["C", "."]) is None
    assert event_profile(["AGAG", "AG", "."]) is None
    assert event_profile([".", "AGAG", "AG", "*"]) is None


def test_a_consumer_comparing_a_joint_called_site_reads_one_event() -> None:
    """ClinVar's `C/CAG` and Ensembl's `AGAG>AG,*` are one deletion; before RM538 they compared `False`."""
    assert _same_event_by_profile(["C", "CAG"], ["AGAG", "AG", "*"]) is True
    assert _same_event_by_profile(["C", "CAG"], ["AGAG", "AG", "."]) is None
