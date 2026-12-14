"""A gene or a drug is hashed in one identity spelling (RM543, D5): two cases of one are one content identity."""

from just_dna_format import integrity
from just_dna_format.keys import IDENTITY_SPELLINGS
from just_dna_format.pgx import DiplotypeRow
from just_dna_format.spec import VariantRow


def _variant(gene: str) -> VariantRow:
    return VariantRow.model_validate(
        {"rsid": "rs7412", "genotype": "C/T", "state": "risk", "conclusion": "One allele.", "gene": gene}
    )


def _diplotype(drug: str) -> DiplotypeRow:
    return DiplotypeRow.model_validate(
        {
            "gene": "TPMT",
            "haplotype_a": "*1",
            "haplotype_b": "*3A",
            "phenotype": "Intermediate",
            "conclusion": "c",
            "drug": drug,
        }
    )


def test_two_cases_of_one_gene_are_one_content_identity() -> None:
    upper = integrity.content_signature({"variants.csv": [_variant("APOE")]})
    for spelling in ("apoe", "Apoe", " APOE "):
        assert integrity.content_signature({"variants.csv": [_variant(spelling)]}) == upper


def test_two_cases_of_one_drug_are_one_content_identity() -> None:
    lower = integrity.content_signature({"diplotypes.csv": [_diplotype("azathioprine")]})
    assert integrity.content_signature({"diplotypes.csv": [_diplotype("Azathioprine")]}) == lower


def test_a_different_gene_still_hashes_differently() -> None:
    one = integrity.content_signature({"variants.csv": [_variant("APOE")]})
    assert integrity.content_signature({"variants.csv": [_variant("APOC1")]}) != one


def test_the_authored_cell_is_not_rewritten() -> None:
    row = _variant("apoe")
    integrity.content_signature({"variants.csv": [row]})
    assert row.gene == "apoe"


def test_the_identity_spellings_are_the_compared_kinds_a_signature_may_fold() -> None:
    # `chrom` is folded on input and `doi` is left: a DOI's case is a residual (two reference DOIs carry capitals).
    assert set(IDENTITY_SPELLINGS) == {"gene", "modifier_gene", "drug"}
