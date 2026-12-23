"""RM544 uses the registered model to check every row after a table lookup."""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_authored_table, load_spec_variants
from just_dna_compiler.compiler.tables import _model_rows
from just_dna_format.spec import VariantRow


def test_mixed_table_names_the_first_wrong_model_and_its_index() -> None:
    spec = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"
    variants, variant_errors, _ = load_spec_variants(spec)
    meta, meta_errors, _ = load_authored_table(spec, "meta.csv")
    assert variants and meta and not variant_errors and not meta_errors

    with pytest.raises(TypeError, match=rf"expected VariantRow at index {len(variants)}, got MetaRow"):
        _model_rows([*variants, *meta], VariantRow)
