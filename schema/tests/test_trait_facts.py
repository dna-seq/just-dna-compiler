"""The public reference and both row models agree about the trait fact contract."""

from pathlib import Path

import pytest
from just_dna_format.base import field_first_seen, field_vocabularies
from just_dna_format.reference import _ALL_MODELS
from just_dna_format.trait_facts import CONDITION_AGE_KINDS, ConditionFactRow, HeritabilityRow
from just_dna_format.vocab import VALID_CONDITION_KINDS, VALID_TRAIT_MATCHES, VALID_TRAIT_STATUSES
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


@pytest.mark.parametrize("kind", sorted(CONDITION_AGE_KINDS))
@pytest.mark.parametrize("status", sorted(VALID_TRAIT_STATUSES))
@pytest.mark.parametrize("shape", ["value", "range", "absence"])
def test_age_statistic_qualifies_only_a_central_value(kind: str, status: str, shape: str) -> None:
    row = {"category": "Lipids", "kind": kind, "status": status, "pmid": "31650125"}
    if shape == "value":
        row.update(value="0", unit="years")
    elif shape == "range":
        row.update(value_low="20", value_high="40", interval="reported_range", unit="years")

    for statistic in (None, "median"):
        cells = {**row, "statistic": statistic}
        if (status == "estimated") != (shape != "absence"):
            with pytest.raises(ValidationError, match="estimated"):
                ConditionFactRow.model_validate(cells)
        elif shape == "value" and statistic is None:
            with pytest.raises(ValidationError, match="statistic"):
                ConditionFactRow.model_validate(cells)
        else:
            assert ConditionFactRow.model_validate(cells).statistic == statistic


@pytest.mark.parametrize("kind", sorted(VALID_CONDITION_KINDS - CONDITION_AGE_KINDS))
def test_non_age_absence_still_refuses_a_statistic(kind: str) -> None:
    with pytest.raises(ValidationError, match="statistic"):
        ConditionFactRow(category="Lipids", kind=kind, status="unknown", statistic="mean")


@pytest.mark.parametrize("match", sorted(VALID_TRAIT_MATCHES))
@pytest.mark.parametrize("trait", [None, "", "  "])
def test_only_same_can_describe_the_section_itself(match: str, trait: str | None) -> None:
    row = {"category": "Lipids", "kind": "prevalence", "status": "unknown", "trait_match": match}
    assert ConditionFactRow.model_validate(dict(row, trait="LDL")).trait_match == match
    if match == "same":
        assert ConditionFactRow.model_validate(dict(row, trait=trait)).trait_match == match
    else:
        with pytest.raises(ValidationError, match="trait_match"):
            ConditionFactRow.model_validate(dict(row, trait=trait))


@pytest.mark.parametrize("missing", [{}, {"source": "  "}])
def test_withheld_names_who_suppressed_the_count(missing: dict[str, str]) -> None:
    row = {"category": "Osteoarthritis", "kind": "prevalence", "status": "withheld"}
    with pytest.raises(ValidationError, match="source or a citation"):
        ConditionFactRow.model_validate({**row, **missing})


@pytest.mark.parametrize(
    "evidence",
    [{"source": "Synthetic"}, {"pmid": "31650125"}, {"pmid": "NONE", "doi": "10.1038/s41598-019-45076-4"}],
)
def test_withheld_accepts_either_source_or_citation(evidence: dict[str, str]) -> None:
    row = {"category": "Osteoarthritis", "kind": "prevalence", "status": "withheld"}
    assert ConditionFactRow.model_validate({**row, **evidence}).value is None


@pytest.mark.parametrize("model", [HeritabilityRow, ConditionFactRow])
def test_trait_vocabulary_members_reach_both_references(
    model: type[HeritabilityRow | ConditionFactRow],
) -> None:
    reference = (Path(__file__).resolve().parents[2] / "docs/SCHEMAS.md").read_text(encoding="utf-8")
    facts = reference.split("### Cited facts about a section", 1)[1].split("\n## ", 1)[0]
    for field, marker in field_vocabularies(model).items():
        if field == "sex":  # Shared with other models, outside the trait vocabularies.
            continue
        description = model.model_fields[field].description or ""
        for member in marker["options"]:
            assert f"`{member}`" in description, field
            assert f"`{member}`" in facts, field
