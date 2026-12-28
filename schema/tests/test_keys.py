"""The keying layer (RM543, D5, D6): one canonical shape per value, and the types only `keys.py` makes."""

import ast
from pathlib import Path

import pytest
from just_dna_format import keys
from just_dna_format.base import case_insensitive_allele_fields
from just_dna_format.keys import CURIE_COLUMNS, KEY_TYPES, cell_key, key_of, render, row_key
from just_dna_format.pgs import CatalogScoreTermRow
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


def test_direct_position_writer_matches_the_cell_key() -> None:
    for position in (None, 0, 28120472, 2**63):
        assert keys._render_int(position) == render(cell_key(CatalogScoreTermRow, "start", position))


def test_direct_weight_writer_matches_the_cell_key() -> None:
    for weight in (-0.0, 0.5, 1e-7, 1e16, 1e22, 5e-324, -1.7976931348623157e308):
        assert keys._render_number(weight) == render(cell_key(CatalogScoreTermRow, "coefficient", weight))


def test_direct_rsid_writer_matches_the_cell_key() -> None:
    # A padded identifier has a key even though the Catalog field refuses it before keying.
    for identifier in (None, "rs7412", " RS7412 ", "Rs0012", "Other"):
        assert keys._render_rsid(identifier) == render(cell_key(CatalogScoreTermRow, "rsid", identifier))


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


# ── The walked guard (RM543, the person: "it's programmers abc on keying") ─────────────────────────────────
# Every model's `_KEY_FIELDS` (and `_KEY_FALLBACK_FIELDS`) column, fed two spellings of one value by its own
# rule, must land on one key. A new keyed column whose type or vocabulary gives it a second spelling and no
# rule in `keys.cell_key` fails here. Free text has no second spelling this layer can know, and is listed.

from just_dna_format.base import field_vocabularies as _vocabularies  # noqa: E402
from just_dna_format.reference import _ALL_MODELS  # noqa: E402
from just_dna_format.spelling import COMPARISON_KEYS as _COMPARED  # noqa: E402


def _keyed_columns() -> list[tuple[type, str]]:
    found = set()
    for model in _ALL_MODELS.values():
        for attr in ("_KEY_FIELDS", "_KEY_FALLBACK_FIELDS"):
            for column in getattr(model, attr, ()) or ():
                if column in model.model_fields:
                    found.add((model, column))
    return sorted(found, key=lambda pair: (pair[0].__name__, pair[1]))


def _two_spellings(model: type, column: str) -> tuple[str, str] | None:
    vocab = _vocabularies(model).get(column)
    if vocab and vocab.get("closed"):
        member = next((m for m in sorted(vocab["options"]) if "_" in m), None)
        return (member.replace("_", "-"), member) if member else None
    if column in _COMPARED:
        return ("chr12", "12") if column == "chrom" else ("abc1", "ABC1")
    if column in CURIE_COLUMNS:
        return ("efo_0004340;MONDO:1", "MONDO:1, EFO:0004340")
    if column == "genotype":
        return ("g/a", "A/G")
    if column == "variant_key" or column.endswith("rsid"):
        return ("RS1", "rs1")
    if column in case_insensitive_allele_fields(model):
        return ("g/a", "A/G") if column == "genotype" else ("a", "A")
    annotation = str(model.model_fields[column].annotation)
    if "float" in annotation:
        return ("1", "1.00")
    if "bool" in annotation:
        return ("TRUE", "true")
    if "int" in annotation:
        return ("07", "7")
    # Free text: case and whitespace runs are not a second value.
    return (" Ab  cD ", "ab Cd")


def test_the_walk_reaches_the_keyed_tables() -> None:
    models = {model for model, _column in _keyed_columns()}
    assert {VariantRow, DiplotypeRow, AlleleFunctionRow} <= models
    assert {"ModelTermRow", "ScoreReferenceRow"} <= {model.__name__ for model in models}
    assert len(models) >= 20


@pytest.mark.parametrize(("model", "column"), _keyed_columns(), ids=lambda v: getattr(v, "__name__", v))
def test_every_key_column_keys_two_spellings_of_one_value_once(model: type, column: str) -> None:
    pair = _two_spellings(model, column)
    if pair is None:
        return
    one, other = pair
    assert cell_key(model, column, one) == cell_key(model, column, other), (model.__name__, column, pair)


def test_rendered_zero_has_one_spelling() -> None:
    assert render(cell_key(VariantRow, "weight", "-0.0")) == render(cell_key(VariantRow, "weight", 0.0))


@pytest.mark.parametrize(
    ("model", "column"),
    [
        ("ModelTermRow", "model"),
        ("MetaRow", "phenotype"),
        ("ScoreReferenceRow", "cohort"),
        ("MetaRow", "versus"),
    ],
)
def test_score_text_keys_fold_case_and_spaces(model: str, column: str) -> None:
    assert render(cell_key(_ALL_MODELS[model], column, " Mixed  Case ")) == "mixed case"


def test_phenotype_id_keys_as_a_curie() -> None:
    assert render(cell_key(_ALL_MODELS["MetaRow"], "phenotype_id", "hp_0000635")) == "HP:0000635"
