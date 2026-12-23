"""Parsed allele values, including the five slot-reader counterexamples in VCF_PHASING §2."""

import pytest
from just_dna_format.meta import in_trans

_A = ("1", "A")
_B = ("1", "B")
_ZERO_A = ("0", "A")
_ZERO_B = ("0", "B")
_HIT = ("1", None)
_ZERO = ("0", None)
_MISSING = (None, None)


@pytest.mark.parametrize(
    ("records", "expected"),
    [
        # Reconstructed unless marked with the counterexample name from VCF_PHASING §2.
        pytest.param([[_A, _ZERO_B], [_ZERO_A, _B]], True, id="PS-opposite"),
        pytest.param([[_A, _ZERO_B], [_A, _ZERO_B]], False, id="PS-cis"),
        pytest.param([[_A, _ZERO_B], [("0", "C"), ("1", "D")]], None, id="separate-blocks"),
        pytest.param(
            [[_A, ("2", "B")], [_ZERO_B, _A]], False, id="§2 Cis read as trans - PSL-swapped-1|2-0|1"
        ),
        pytest.param([[_A, _ZERO_B], [_B, _ZERO_A]], True, id="PSL-same-slot-opposite"),
        pytest.param([[_A, _ZERO], [_ZERO, _B]], None, id="names-never-paired"),
        pytest.param([[_A, _ZERO], [_ZERO, _B], [_ZERO_A, _ZERO_B]], True, id="pair-on-third-record"),
        pytest.param(
            [[_A, _ZERO_B], [_ZERO_A, _HIT]], None, id="§2 Unknown read as trans - partly-phased-|0/1"
        ),
        pytest.param([[_HIT, _ZERO], [_ZERO, _HIT]], None, id="unphased"),
        pytest.param([[_HIT, _HIT]], True, id="homozygote"),
        pytest.param([[_HIT, _ZERO], [_ZERO, _ZERO]], False, id="one-hit"),
        pytest.param([[_ZERO, _ZERO]], False, id="no-hit"),
        pytest.param([[_HIT, _ZERO], [_MISSING, _MISSING]], None, id="no-call"),
        pytest.param([[_A], [_B]], False, id="§2 Haploid, two hits - haploid-two-hits"),
        pytest.param([[_ZERO, _ZERO, _A]], None, id="§2 Three copies, first - triploid-/0/0|1"),
        pytest.param(
            [[_ZERO_A, _ZERO_B, ("1", "C")], [_ZERO_A, _B, ("0", "C")]],
            None,
            id="§2 Three copies, second - 0|0|1-0|1|0",
        ),
        pytest.param([[_A], [_ZERO_A, _B]], None, id="mixed-ploidy"),
    ],
)
def test_phase(records: list[list[tuple[str | None, str | None]]], expected: bool | None) -> None:
    assert in_trans([("1", call) for call in records]) is expected


def test_unknown_target() -> None:
    assert in_trans([(None, [_A, _ZERO_B]), ("1", [_ZERO_A, _B])]) is None
