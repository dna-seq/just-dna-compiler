"""RM573: an Open Targets row about a variant the module no longer names is reported, by both entry points.

The three tables had no orphan check, on the reasoning that every row answers a variant the module asked
about. It asked when the pass ran; a variant taken out since leaves hundreds of rows behind, shipped in the
parquet. The first test makes them with the real pass over the committed slice. The second asks the opposite
question over every example: a row filed under a key the module does name is never called one.
"""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, load_csv_rows, reverse_module, validate_spec
from just_dna_enricher.enrich.subjects import module_resolution_rows
from just_dna_enricher.opentargets import enrich_opentargets
from just_dna_format.resolution import ResolutionRow

_ROOT = Path(__file__).resolve().parents[2]
_EXAMPLES = _ROOT / "reference_examples"
_SLICE = _ROOT / "assets" / "opentargets_slice"
_ALL = sorted(p.parent.name for p in _EXAMPLES.glob("*/resolution.csv"))
_TABLES = ("locus_to_gene.csv", "colocalisations.csv", "consequences.csv")
_PHRASE = "no table in this module names"

#: TOMM40 rs2075650 (GRCh38 19:44892362 A>G): in the slice, and in no table of the HFE example.
_GONE = "rs2075650"
_PLACE = {"chrom": "19", "start": "44892362", "ref": "A", "alts": "G", "genome_build": "GRCh38"}


def _append(path: Path, row: dict[str, str]) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    with path.open("a", newline="", encoding="utf-8") as handle:
        csv.DictWriter(handle, header, extrasaction="ignore").writerow(dict.fromkeys(header, "") | row)


def _findings(warnings: list[str]) -> dict[str, list[str]]:
    return {table: [w for w in warnings if w.startswith(table) and _PHRASE in w] for table in _TABLES}


@pytest.fixture
def narrowed(tmp_path: Path) -> Path:
    """The HFE example, enriched while it named rs2075650, which was then taken out of `variants.csv`."""
    spec = tmp_path / "hfe"
    shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", spec)
    without = (spec / "variants.csv").read_bytes()
    placed = {
        "variant_key": _GONE,
        "rsid": _GONE,
        "locus_index": "0",
        "source": "manual",
        "status": "resolved",
    }
    _append(spec / "resolution.csv", _PLACE | placed)
    claim = {"rsid": _GONE, "genotype": "A/G", "state": "neutral", "conclusion": "Named, then removed."}
    _append(spec / "variants.csv", claim)
    enrich_opentargets(spec, snapshot=_SLICE)
    assert not any(_findings(validate_spec(spec).warnings).values()), (
        "every row is the module's while it is named"
    )
    (spec / "variants.csv").write_bytes(without)
    return spec


@pytest.mark.parametrize("strict", [False, True])
def test_each_table_names_the_variant_and_counts_its_rows_once(
    narrowed: Path, tmp_path: Path, strict: bool
) -> None:
    validated = validate_spec(narrowed, strict=strict)
    compiled = compile_module(narrowed, tmp_path / "out", strict=strict)
    assert validated.valid and compiled.success, (validated.errors, compiled.errors)
    for warnings in (validated.warnings, compiled.warnings):
        for table, said in _findings(warnings).items():
            rows = pl.read_csv(narrowed / table, infer_schema=False)
            stale = rows.filter(pl.col("variant_key") == _GONE).height
            assert 0 < stale < rows.height
            (line,) = said
            assert f"carries {stale} row(s) about 1 variant(s)" in line and repr(_GONE) in line
    for summary in (validated.warnings_summary, compiled.warnings_summary):
        assert summary["derived_row_orphan"] == len(_TABLES) + 1, "the three tables and resolution.csv"


def test_deleting_the_rows_is_the_remedy(narrowed: Path) -> None:
    for table in _TABLES:
        rows = pl.read_csv(narrowed / table, infer_schema=False)
        rows.filter(pl.col("variant_key") != _GONE).write_csv(narrowed / table)
    assert not any(_findings(validate_spec(narrowed).warnings).values())


def test_a_variants_row_that_did_not_load_withholds_it(narrowed: Path) -> None:
    """The rejected row's variant is still the module's, and the finding tells the author to delete (RM564)."""
    _append(narrowed / "variants.csv", {"rsid": _GONE, "genotype": "not a genotype"})
    validated = validate_spec(narrowed)
    assert not validated.valid
    assert not any(_findings(validated.warnings).values())


@pytest.mark.parametrize("example", _ALL)
def test_no_key_the_pass_would_file_a_row_under_is_called_an_orphan(example: str, tmp_path: Path) -> None:
    """One consequence row per key the pass asks about, over every example and again after a reverse, where the
    module's rows are rebuilt from the parquet; a decoy beside them is the only one named."""
    spec = tmp_path / example
    shutil.copytree(_EXAMPLES / example, spec)
    rows, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    keys = list(dict.fromkeys(r.variant_key for r in module_resolution_rows(spec, rows)))
    assert keys
    with (spec / "consequences.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["variant_key", "transcript", "dataset", "source"])
        writer.writerows(
            [key, "ENST00000000001", "opentargets_26.09", "opentargets"] for key in [*keys, "rs1"]
        )

    compiled = compile_module(spec, tmp_path / "out")
    assert compiled.success, compiled.errors
    reverse_module(tmp_path / "out", tmp_path / "again")
    for warnings in (
        validate_spec(spec).warnings,
        compiled.warnings,
        validate_spec(tmp_path / "again").warnings,
    ):
        (line,) = _findings(warnings)["consequences.csv"]
        assert "carries 1 row(s) about 1 variant(s)" in line and "['rs1']" in line, line
