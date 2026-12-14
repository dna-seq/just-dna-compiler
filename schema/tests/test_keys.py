"""The keying layer (RM543, D5, D6): one canonical shape per value, and the types only `keys.py` makes."""

import ast
from pathlib import Path

import pytest
from just_dna_format.keys import KEY_TYPES, cell_key, key_of, render, row_key
from just_dna_format.pgx import AlleleFunctionRow, DiplotypeRow
from just_dna_format.spec import VariantRow

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = [
    ROOT / "schema/src/just_dna_format",
    ROOT / "compiler/src/just_dna_compiler",
    ROOT / "enricher/src/just_dna_enricher",
]


def test_a_normalized_type_is_constructed_only_inside_keys_py() -> None:
    # A type checker accepts `KeyText(raw)` anywhere, so the constructors are held to keys.py by this walk.
    offenders = []
    for package in PACKAGES:
        for path in package.rglob("*.py"):
            if path.name == "keys.py" and path.parent.name == "just_dna_format":
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call):
                    name = (
                        node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)
                    )
                    if name in KEY_TYPES:
                        offenders.append(f"{path.relative_to(ROOT)}:{node.lineno} {name}(...)")
    assert offenders == []


@pytest.mark.parametrize(
    ("model", "column", "one", "other"),
    [
        (VariantRow, "genotype", "G/A", "A/G"),
        (VariantRow, "genotype", "a/g", "A/G"),
        (VariantRow, "rsid", "RS7412", "rs7412"),
        (VariantRow, "rsid", " rs7412 ", "rs7412"),
        (VariantRow, "variant_key", "RS7412", "rs7412"),
        (VariantRow, "variant_key", "chr19:44908822:C", "19:44908822:C"),
        (VariantRow, "weight", "0.50", 0.5),
        (VariantRow, "weight", "1", 1.0),
        (VariantRow, "start", "100", 100),
        (VariantRow, "clinvar", "TRUE", True),
        (VariantRow, "gene", "apoe", "APOE"),
        (VariantRow, "chrom", "chr12", "12"),
        (VariantRow, "conclusion", " One allele. ", "One allele."),
        (AlleleFunctionRow, "function_status", "no-function", "no_function"),
        (AlleleFunctionRow, "activity_value", "0.50", 0.5),
        (DiplotypeRow, "gene", "tpmt", "TPMT"),
    ],
)
def test_an_authored_spelling_and_the_stored_cell_are_one_key(model, column, one, other) -> None:
    assert cell_key(model, column, one) == cell_key(model, column, other)
    assert render(cell_key(model, column, one)) == render(cell_key(model, column, other))


def test_a_phased_genotype_keeps_its_order() -> None:
    assert cell_key(VariantRow, "genotype", "A|G") != cell_key(VariantRow, "genotype", "G|A")


def test_an_unstated_cell_is_never_equal_to_a_stated_one() -> None:
    assert cell_key(VariantRow, "gene", None) is None
    assert key_of(None) != key_of(cell_key(VariantRow, "gene", ""))


def test_a_value_the_column_refuses_is_keyed_as_written() -> None:
    assert render(cell_key(VariantRow, "weight", " heavy ")) == "heavy"


def test_row_key_reads_the_named_fields_through_cell_key() -> None:
    row = VariantRow.model_validate(
        {"rsid": "rs7412", "genotype": "C/T", "state": "risk", "conclusion": "x", "weight": "0.50"}
    )
    assert row_key(row, ("rsid", "genotype", "weight")) == key_of(
        cell_key(VariantRow, "rsid", "RS7412"),
        cell_key(VariantRow, "genotype", "t/c"),
        cell_key(VariantRow, "weight", "0.5"),
    )
