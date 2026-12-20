"""The refusal the PGS terms pass clears is told apart by a published phrase (S213; codes for errors are RM378).

A host that validates before it enriches meets a bound score with no `catalog_score_terms.csv` rows as an
error, in both modes, and has to know that the enricher clears it. The phrase is read from COMPILER.md's
table, so the document and the guard cannot drift apart.
"""

import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, validate_spec

_ROOT = Path(__file__).resolve().parents[2]
_SECTION = "### The refusal the PGS terms pass clears"
_TERMS = "catalog_score_terms.csv"


def _phrase() -> str:
    text = (_ROOT / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    section = text[text.index(_SECTION) + len(_SECTION) :].split("\n#", 1)[0]
    (row,) = [line for line in section.splitlines() if line.startswith("| `catalog_terms_missing` |")]
    return row.split("|")[2].strip().strip("`")


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    """The example that binds a Catalog score, before the pass that fetches its terms has run."""
    out = tmp_path / "spec"
    shutil.copytree(_ROOT / "reference_examples" / "metaprs_cad", out)
    (out / _TERMS).rename(tmp_path / _TERMS)
    return out


@pytest.mark.parametrize("strict", [False, True])
def test_both_entry_points_say_it_and_nothing_else_when_only_the_terms_are_missing(
    spec: Path, tmp_path: Path, strict: bool
) -> None:
    validated = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    for errors in (validated.errors, compiled.errors):
        assert errors and all(_phrase() in error for error in errors), errors


def test_another_fault_stands_beside_it_as_an_error_without_the_phrase(spec: Path) -> None:
    (spec / "studies.csv").write_text("rsid,pmid\nnot-an-rsid,1\n", encoding="utf-8")
    errors = validate_spec(spec).errors
    assert {_phrase() in error for error in errors} == {True, False}, errors


def test_terms_on_another_build_are_a_different_refusal(spec: Path, tmp_path: Path) -> None:
    """Rows are there and the pass would not be what is missing, so the phrase stays out of it."""
    terms = pl.read_csv(tmp_path / _TERMS, infer_schema=False)
    terms.with_columns(pl.lit("GRCh37").alias("source_build")).write_csv(spec / _TERMS)
    errors = validate_spec(spec).errors
    assert errors and not any(_phrase() in error for error in errors), errors
