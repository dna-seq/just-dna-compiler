"""RM605: spacing is incidental, the case of a unit prefix is significant."""

from just_dna_format import keys


def test_effect_unit_key_preserves_case_and_collapses_unicode_whitespace() -> None:
    for raw in ("OR per copy", " OR\u2009per\xa0 copy ", "OR  per\tcopy"):
        assert keys.key_effect_unit(raw) == "OR per copy"
    assert keys.key_effect_unit("mU/l") != keys.key_effect_unit("MU/l")
