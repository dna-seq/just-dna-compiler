"""Internal compiler checks still reject invalid inputs under optimized Python (review C5)."""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.parquets import _as_cell
from just_dna_compiler.compiler.resolution_step import _canonical_rows
from just_dna_compiler.resolution import _place
from just_dna_format.catalog_scores import effective_terms
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.scoring import ModelTermRow


def test_locus_structs_are_not_allele_cells() -> None:
    with pytest.raises(TypeError, match="allele"):
        _as_cell([{"chrom": "6", "start": 26092913}])


def test_wrong_override_model_cannot_enter_resolution() -> None:
    with pytest.raises(TypeError, match="ResolutionRow"):
        _canonical_rows([ModelTermRow(model="hirisplex_eye", covariate="constant", coefficient=1.0)])


def test_placement_needs_a_start() -> None:
    row = ResolutionRow(variant_key="rs1800562", rsid="rs1800562", status="not_found")
    with pytest.raises(ValueError, match="start"):
        _place(row, "GRCh38")


def test_catalog_edit_cannot_lose_its_counted_allele() -> None:
    # The replay moved to the format tier (RM680); the invariant is the same one, on the real base.
    example = Path(__file__).resolve().parents[2] / "reference_examples/metaprs_cad"
    terms, errors, _ = load_csv_rows(example / "model_terms.csv", ModelTermRow, "model_terms.csv")
    base, base_errors, _ = load_csv_rows(
        example / "catalog_score_terms.csv", CatalogScoreTermRow, "catalog_score_terms.csv"
    )
    assert not errors and not base_errors and base
    edit = next(term for term in terms if term.effect_allele is not None)
    with pytest.raises(ValueError, match="effect_allele"):
        effective_terms(base, [edit.model_copy(update={"effect_allele": None})])
