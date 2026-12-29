"""Hash-time spellings for drugs, DOIs and CURIEs (RM543, RM545, D5). Genes keep their case."""

import csv
from pathlib import Path

import pytest
from just_dna_format import integrity
from just_dna_format.keys import CURIE_COLUMNS, IDENTITY_SPELLINGS, identity_spelling, key_curie
from just_dna_format.pgx import DiplotypeRow
from just_dna_format.reference import _ALL_MODELS
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.spelling import doi_key
from pydantic import BaseModel, ValidationError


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


def test_a_gene_keeps_its_case_in_the_signature() -> None:
    # `C9orf72` is the correct HGNC spelling; folding it would move a correctly spelled module's signature.
    assert integrity.content_signature(
        {"variants.csv": [_variant("C9orf72")]}
    ) != integrity.content_signature({"variants.csv": [_variant("C9ORF72")]})


def test_two_cases_of_one_drug_are_one_content_identity() -> None:
    lower = integrity.content_signature({"diplotypes.csv": [_diplotype("azathioprine")]})
    assert integrity.content_signature({"diplotypes.csv": [_diplotype("Azathioprine")]}) == lower


def test_a_different_gene_still_hashes_differently() -> None:
    one = integrity.content_signature({"variants.csv": [_variant("APOE")]})
    assert integrity.content_signature({"variants.csv": [_variant("APOC1")]}) != one


def test_the_authored_cell_is_not_rewritten() -> None:
    row = _diplotype("Azathioprine")
    integrity.content_signature({"diplotypes.csv": [row]})
    assert row.drug == "Azathioprine"


def test_the_identity_spellings_are_the_compared_kinds_a_signature_may_fold() -> None:
    # `chrom` folds on input. A case rule for `gene` would move correct mixed-case HGNC symbols
    # such as C9orf72. RM545 accepts the move for the reference DOIs carrying capitals.
    assert set(IDENTITY_SPELLINGS) == {"drug", "doi", *CURIE_COLUMNS}


def _doi_signature(value: str) -> str:
    row = StudyRow.model_validate({"rsid": "rs10455872", "pmid": "NONE", "doi": value})
    signature = integrity.content_signature({"studies.csv": [row]})
    assert row.doi == value
    return signature


@pytest.mark.parametrize("value", ["10.1038/NG.123", "https://doi.org/10.1038/NG.123"])
def test_doi_case_and_resolver_url_share_the_bare_lowercase_signature(value: str) -> None:
    assert _doi_signature(value) == _doi_signature("10.1038/ng.123")
    assert identity_spelling("doi", value) == doi_key(value)


def test_different_dois_keep_different_signatures() -> None:
    assert _doi_signature("10.1038/ng.123") != _doi_signature("10.14336/AD.2025.1109")


# Fixtures for the model walk below. The format function accepts validated rows directly,
# including GeneValidityRow, even though the compiler keeps sidecars out of authored identity.
_FIXTURES = {
    "VariantRow": "grch37_build/variants.csv",
    "StudyRow": "longevity_studies/studies.csv",
    "MeasureBinRow": "cyp2d6_structural/activity_phenotype.csv",
    "ActivityPhenotypeRow": "cyp2d6_structural/activity_phenotype.csv",
    "CopyNumberRow": "cyp2d6_structural/copynumbers.csv",
    "RepeatAlleleRow": "htt_repeat_expansion/repeat_alleles.csv",
    "HeteroplasmyRow": "mt_heteroplasmy/heteroplasmy.csv",
    "DiplotypeRow": "apoe_epsilon/diplotypes.csv",
    "PharmVariantRow": "pgx_slco1b1_simvastatin/pharm_variants.csv",
    "PgsRow": "metaprs_cad/pgs.csv",
    "MetaRow": "hirisplex/meta.csv",
    "GeneValidityRow": "hboc_palb2/gene_validity.csv",
    "GwasEffectRow": "hfe_hemochromatosis/gwas_effects.csv",
    # No example module carries this table yet. The row is Kuan 2019 (PMID 31650125, CC BY 4.0).
    "ConditionFactRow": "../compiler/tests/fixtures/condition_facts.csv",
}


@pytest.mark.parametrize(
    ("model", "column"),
    [
        (model, column)
        for model in _ALL_MODELS.values()
        for column in sorted(CURIE_COLUMNS.intersection(model.model_fields))
    ],
)
@pytest.mark.parametrize(
    "spellings",
    [
        ("EFO_0004340", "efo:0004340", "EFO:0004340"),
        ("EFO_0004340;MONDO:0005010", "MONDO_0005010, EFO:0004340"),
    ],
)
def test_curie_spellings_on_every_model(
    model: type[BaseModel], column: str, spellings: tuple[str, ...]
) -> None:
    path = Path(__file__).resolve().parents[2] / "reference_examples" / _FIXTURES[model.__name__]
    with path.open(encoding="utf-8", newline="") as stream:
        raw = next(csv.DictReader(stream))
    # The base MeasureBinRow takes only the common columns of its concrete subclass.
    cells = {name: value or None for name, value in raw.items() if name in model.model_fields}

    def signature(value: str) -> str:
        row = model.model_validate({**cells, column: value})
        result = integrity.content_signature({path.name: [row]})
        assert getattr(row, column) == value
        return result

    canonical = key_curie(spellings[0])
    if column == "phenotype_id" and "," in canonical:
        # A phenotype names a single class. Only the key layer can receive the list here.
        for value in spellings:
            with pytest.raises(ValidationError, match="phenotype_id must be one ontology CURIE"):
                model.model_validate({**cells, column: value})
    else:
        assert {signature(value) for value in spellings} == {signature(canonical)}
        assert signature("EFO:0003949") != signature(canonical)
    assert {identity_spelling(column, value) for value in spellings} == {canonical}
