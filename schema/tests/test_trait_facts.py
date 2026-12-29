"""The public reference and both row models agree about the trait fact contract."""

import pytest
from just_dna_format.base import field_first_seen, field_vocabularies
from just_dna_format.reference import _ALL_MODELS
from pydantic import ValidationError


@pytest.mark.parametrize("name", ["HeritabilityRow", "ConditionFactRow"])
def test_fact_contract(name: str) -> None:
    model = _ALL_MODELS[name]
    assert field_first_seen(model) == dict.fromkeys(model.model_fields, "0.16.0")
    markers = field_vocabularies(model)
    assert set(markers["status"]["options"]) == {
        "estimated",
        "withheld",
        "unknown",
        "not_applicable",
        "not_estimated",
    }
    assert set(markers["bound"]["options"]) == {"at_most", "at_least"}
    figure = (
        {"kind": "one_region", "low": 0, "high": 0}
        if name == "HeritabilityRow"
        else {"kind": "cumulative_incidence", "unit": "percent", "value": 0}
    )
    cells = dict(
        category="Section", status="estimated", pmid="NONE", doi="10.1038/s41598-019-45076-4", **figure
    )
    for bound in markers["bound"]["options"]:
        assert model.model_validate({**cells, "bound": bound}).model_dump()["bound"] == bound
    for field in markers:
        with pytest.raises(ValidationError, match=field):
            model.model_validate({**cells, field: "unexpected"})
