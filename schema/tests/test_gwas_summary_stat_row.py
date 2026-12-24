"""A GWAS summary fact has an oriented identity and carries its source's evidence."""

from just_dna_format.base import field_first_seen
from just_dna_format.gwas import GwasSummaryStatRow
from just_dna_format.integrity import gwas_summary_stat_signature
from just_dna_format.keys import merge_key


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
