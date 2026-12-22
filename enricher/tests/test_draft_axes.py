"""The authored axes follow precisely the calls the drafters fold (RM624)."""

from just_dna_compiler.hints import REDUNDANCY_BEARING
from just_dna_enricher import clin_sig
from just_dna_enricher.drafting import DRAFT_PROVIDERS
from just_dna_format import derive
from just_dna_format.vocab import VALID_CLIN_SIG


def test_only_a_folded_call_writes_the_axes() -> None:
    actual = {call: clin_sig._state_cells(call) for call in VALID_CLIN_SIG}
    assert {call: cells for call, cells in actual.items() if cells} == {
        call: {
            "state": state,
            "direction": derive.direction_from_state(state),
            "stat_significance": "unknown",
        }
        for call, state in clin_sig.STATE_BY_CLIN_SIG.items()
    }
    assert clin_sig._state_cells(None) == {}


def test_a_copy_of_the_fold_is_no_independent_check_of_the_call() -> None:
    # If a checker starts reading a folded axis, revisit its independence and the digest together.
    for cells in map(clin_sig._state_cells, clin_sig.STATE_BY_CLIN_SIG):
        assert cells.keys().isdisjoint(REDUNDANCY_BEARING)
        for provider in DRAFT_PROVIDERS.values():
            if provider.table == "variants.csv":
                assert cells.keys().isdisjoint(provider.checked)
