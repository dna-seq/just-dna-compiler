"""A GWAS summary fact has an oriented identity and carries its source's evidence."""

import pytest
from just_dna_format.base import field_first_seen
from just_dna_format.gwas import GwasSummaryStatRow
from just_dna_format.integrity import gwas_summary_stat_signature
from just_dna_format.keys import merge_key
from pydantic import ValidationError


def test_only_key_spellings_order_and_provenance_are_immaterial() -> None:
    row = GwasSummaryStatRow(
        study_accession="GCST90476442",
        variant_key="rs1800562",
        effect_allele="A",
        other_allele="G",
        beta=0.4635,
        standard_error=0.01237,
        hm_code=11,
        source="GCST90476442",
    )
    same = GwasSummaryStatRow(
        study_accession=" GCST90476442 ",
        variant_key="RS1800562",
        effect_allele="a",
        other_allele="g",
        beta=0.4635,
        standard_error=0.01237,
        hm_code=11,
        source="gwas_catalog:GCST90476442",
    )
    assert merge_key(same) == merge_key(row)
    assert merge_key(same)[-2:] == (row.effect_allele, row.other_allele)
    assert same.study_accession == row.study_accession
    assert same.effect_allele == "a" and same.other_allele == "g"
    flipped = row.model_copy(update={"effect_allele": "G", "other_allele": "A"})
    assert merge_key(flipped) != merge_key(row)
    assert gwas_summary_stat_signature([row, flipped]) == gwas_summary_stat_signature([flipped, same])
    for changed in (flipped, row.model_copy(update={"hm_code": None}), row.model_copy(update={"beta": None})):
        assert gwas_summary_stat_signature([changed]) != gwas_summary_stat_signature([row])
    assert field_first_seen(GwasSummaryStatRow) == dict.fromkeys(GwasSummaryStatRow.model_fields, "0.14.0")


_TEST = {
    "study_accession": "GCST90448601",
    "variant_key": "rs7412",
    "effect_allele": "T",
    "other_allele": "C",
    "beta": -0.024612,
    "source": "gwas_catalog:GCST90448601",
}


def test_an_rsid_is_one_canonical_cell_and_one_signature() -> None:
    lower = GwasSummaryStatRow(**_TEST, rsid="rs7412")
    upper = GwasSummaryStatRow(**_TEST, rsid=" RS7412 ")
    assert upper.rsid == lower.rsid == "rs7412"
    assert gwas_summary_stat_signature([upper]) == gwas_summary_stat_signature([lower])
    assert GwasSummaryStatRow(**_TEST).rsid is None


@pytest.mark.parametrize("rsid", ["rs", "7412", "rs74x12", "ss7412", "rs7412;rs429358", ""])
def test_a_value_that_is_not_an_rsid_is_refused(rsid: str) -> None:
    with pytest.raises(ValidationError, match="rsid must match"):
        GwasSummaryStatRow(**_TEST, rsid=rsid)


@pytest.mark.parametrize(("effect", "other"), [("C", "C"), ("c", "C"), (" TG", "tg ")])
def test_one_allele_named_twice_is_refused(effect: str, other: str) -> None:
    with pytest.raises(ValidationError, match="effect_allele and other_allele are one allele"):
        GwasSummaryStatRow(**{**_TEST, "effect_allele": effect, "other_allele": other})
