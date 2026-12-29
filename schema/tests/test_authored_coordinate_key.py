"""The verdict key binds every stated ALT list (RM747)."""

import pytest
from just_dna_format.alleles import SYMBOLIC_ALLELE_TYPES
from just_dna_format.resolution import authored_coordinate_key


@pytest.mark.parametrize("kind", sorted(SYMBOLIC_ALLELE_TYPES))
def test_symbolic_alt_binds_type_and_length(kind: str) -> None:
    alt = f"<{kind}:926>"
    assert authored_coordinate_key("chr2", 47475521, "g", alts=alt.lower()) == f"2:47475521:G:{alt}"


def test_mixed_site_binds_every_candidate_for_agreement() -> None:
    key = authored_coordinate_key("2", 47475521, "G", alts="a, <del:926>")
    assert key == "2:47475521:G:<DEL:926>,A"
    # Anything keyed is sorted (D5): a reordered list is the same claim, as in `derive_variant_key`.
    assert key == authored_coordinate_key("2", 47475521, "G", alts="<DEL:926>,A")
    assert key != authored_coordinate_key("2", 47475521, "G", alts="T,<DEL:926>")
    assert key != authored_coordinate_key("2", 47475521, "G", alts="A,<DEL:500>")


@pytest.mark.parametrize("alts", [None, ""])
def test_absent_alt_keeps_the_legacy_key(alts: str | None) -> None:
    # The GLI2 insertion from compiler/tests/test_symbolic_alleles.py.
    old = authored_coordinate_key("chr2", 120926480, "a")
    assert old == "2:120926480:A"
    assert authored_coordinate_key("chr2", 120926480, "a", alts=alts) == old


@pytest.mark.parametrize(("ref", "alts", "edited"), [("A", "AT", "ATT"), ("AT", "A", "G"), ("A", "G", "C")])
def test_spelled_alleles_bind_the_whole_claim(ref: str, alts: str, edited: str) -> None:
    key = authored_coordinate_key("chr2", 120926480, ref, alts=alts.lower())
    assert key == f"2:120926480:{ref}:{alts}"
    assert key != authored_coordinate_key("2", 120926480, ref, alts=edited)
    assert key != authored_coordinate_key("2", 120926480, ref)
