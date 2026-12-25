"""Parsed allele values from VCF_PHASING §2, including the five slot-reader counterexamples."""

from collections.abc import Hashable

import pytest
from just_dna_format.meta import in_trans

_A = ("1", "A")
_B = ("1", "B")
_ZERO_A = ("0", "A")
_ZERO_B = ("0", "B")
_HIT = ("1", None)
_ZERO = ("0", None)
_MISSING = (None, None)

# A phased allele without PSL is named by (chromosome, PS or None, slot).
_PS10_01 = [("0", ("1", 10, 0)), ("1", ("1", 10, 1))]
_PS10_10 = [("1", ("1", 10, 0)), ("0", ("1", 10, 1))]
_PS90_10 = [("1", ("1", 90, 0)), ("0", ("1", 90, 1))]
_NO_PS_01 = [("0", ("1", None, 0)), ("1", ("1", None, 1))]
_NO_PS_10 = [("1", ("1", None, 0)), ("0", ("1", None, 1))]
_X_HIT = ("1", ("X", None, 0))
_X_ZERO = ("0", ("X", None, 0))


@pytest.mark.parametrize(
    ("records", "expected"),
    [
        # The probe's own cases and answers, in table order (VCF_PHASING §2, RM663).
        pytest.param([_PS10_01, _PS10_10], True, id="PS, opposite slots"),
        pytest.param([_PS10_01, _PS10_01], False, id="PS, same slot"),
        pytest.param([_PS10_01, _PS90_10], None, id="PS, two blocks"),
        pytest.param([_NO_PS_01, _NO_PS_10], True, id="pipe, no PS at all (one set)"),
        pytest.param([_PS10_01, _NO_PS_10], None, id="one with PS, one without"),
        pytest.param([[_HIT, _HIT], [_ZERO, _ZERO]], True, id="one hit's site hom, unphased"),
        pytest.param([[_ZERO, _HIT], [_ZERO, _HIT]], None, id="unphased"),
        pytest.param([[_A, ("2", "B")], [_ZERO_B, _A]], False, id="PSL same name, other slots: CIS"),
        pytest.param(
            [[_A, ("2", "B")], [_ZERO_A, _B], [_B, _ZERO_A]],
            True,
            id="PSL two names shown opposite, same slot: TRANS",
        ),
        pytest.param([[_ZERO, _A], [("1", "C"), _ZERO]], None, id="PSL, unlinked names"),
        pytest.param([[("0", ("1", 10, 0)), _HIT], _PS10_10], None, id="half phased |0/1: hit unphased"),
        # Explicit leading pipes give the same parsed calls as the first case.
        pytest.param([_PS10_01, _PS10_10], True, id="prefix |0|1"),
        pytest.param(
            [[_ZERO, _ZERO, ("1", ("1", 10, 2))], [_ZERO, _ZERO, ("1", ("1", 10, 2))]],
            None,
            id="three copies, dup",
        ),
        pytest.param(
            [
                [("0", ("1", 10, 0)), ("0", ("1", 10, 1)), ("1", ("1", 10, 2))],
                [("0", ("1", 10, 0)), ("1", ("1", 10, 1)), ("0", ("1", 10, 2))],
            ],
            None,
            id="three copies, two marked",
        ),
        pytest.param([[_X_HIT], [_X_ZERO]], False, id="haploid X, one hit"),
        pytest.param([[_X_HIT], [_X_HIT]], False, id="haploid X, two hits: one copy"),
        pytest.param([_PS10_01, [_MISSING, _MISSING]], None, id="no-call second site"),
        # Additional reconstructions from RM28, outside the probe's score.
        pytest.param([[_A, _ZERO_B], [_B, _ZERO_A]], True, id="PSL-same-slot-opposite"),
        pytest.param([[_A, _ZERO], [_ZERO, _B]], None, id="names-never-paired"),
        pytest.param([[_A, _ZERO], [_ZERO, _B], [_ZERO_A, _ZERO_B]], True, id="pair-on-third-record"),
        pytest.param([[_HIT, _HIT]], True, id="homozygote"),
        pytest.param([[_HIT, _ZERO], [_ZERO, _ZERO]], False, id="one-hit"),
        pytest.param([[_ZERO, _ZERO]], False, id="no-hit"),
        pytest.param([[_HIT, _ZERO], [_MISSING, _MISSING]], None, id="no-call"),
        pytest.param([[_A], [_ZERO_A, _B]], None, id="mixed-ploidy"),
    ],
)
def test_phase(records: list[list[tuple[str | None, Hashable | None]]], expected: bool | None) -> None:
    assert in_trans([("1", call) for call in records]) is expected


def test_unknown_target() -> None:
    assert in_trans([(None, [_A, _ZERO_B]), ("1", [_ZERO_A, _B])]) is None
