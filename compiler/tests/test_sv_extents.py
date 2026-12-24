"""`sv_extents.csv` through the real `validate_spec`, `compile_module` and `reverse_module` (RM688).

The variant rows are real ClinVar GRCh38 deletions, the ones `test_symbolic_alleles.py` uses: the 926 bp
MSH2 deletion rs1667266283 at 2:47475521. The extent rows describe it; the function half of the item, and
the model's own refusals, are `schema/tests/test_sv_extents.py`.
"""

from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import (
    SV_EXTENTS_PARQUET,
    compile_module,
    content_signature,
    reverse_module,
    validate_spec,
)
from just_dna_format.sv_extents import StructuralCall, SvExtentRow, sv_call_matches

_SPEC_YAML = (
    "schema_version: '1.0'\n"
    "module:\n"
    "  name: rm688\n"
    "  title: RM688\n"
    "  description: structural variant extents\n"
    "  report_title: RM688\n"
    "genome_build: GRCh38\n"
)

_VARIANTS = (
    "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene,effect_allele\n"
    "rs1667266283,2,47475521,G,<DEL:926>,<DEL:926>/G,risk,a 926 bp MSH2 deletion,MSH2,<DEL:926>\n"
)

#: 16199547 is the real PMID `test_symbolic_alleles.py` cites for grounding; nothing here tests citations.
_STUDIES = "rsid,pmid\nrs1667266283,16199547\n"

_EXTENT_HEADER = "rsid,chrom,start,allele,start_min,start_max,length_min,length_max,contained_counts\n"
_BY_POSITION = "2,47475521,<DEL:926>,47475421,47475621,800,1100,true\n"


def _spec(directory: Path, extents: str | None) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "module_spec.yaml").write_text(_SPEC_YAML)
    (directory / "variants.csv").write_text(_VARIANTS)
    (directory / "studies.csv").write_text(_STUDIES)
    if extents is not None:
        (directory / "sv_extents.csv").write_text(_EXTENT_HEADER + extents)
    return directory


def test_a_module_with_an_extent_row_validates_compiles_reverses_and_recompiles_to_the_same_digest(
    tmp_path: Path,
) -> None:
    spec = _spec(tmp_path / "spec", "," + _BY_POSITION)
    assert validate_spec(spec).valid
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    assert not [w for w in first.warnings if "sv_extents" in w], first.warnings
    frame = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET)
    row = frame.row(0, named=True)
    assert (row["variant_chrom"], row["variant_start"], row["contained_counts"]) == ("2", 47475521, True)
    assert row["variant_key"] == "rs1667266283"

    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert (back / "sv_extents.csv").read_text() == (spec / "sv_extents.csv").read_text()
    second = compile_module(back, tmp_path / "out2")
    assert second.success, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)


def test_an_rsid_named_extent_row_is_placed_from_the_variant_row(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", "rs1667266283,,,<DEL:926>,,,800,1100,\n")
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    row = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET).row(0, named=True)
    assert (row["chrom"], row["start"]) == (None, None)
    assert (row["variant_chrom"], row["variant_start"]) == ("2", 47475521)
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert (back / "sv_extents.csv").read_text() == (spec / "sv_extents.csv").read_text()


def test_a_module_without_the_table_keeps_both_digests_and_carries_no_parquet(tmp_path: Path) -> None:
    """The table is appended last, so a module without it compiles exactly as it did."""
    plain = compile_module(_spec(tmp_path / "a", None), tmp_path / "out_a")
    again = compile_module(_spec(tmp_path / "b", None), tmp_path / "out_b")
    assert plain.success and again.success
    assert not (tmp_path / "out_a" / SV_EXTENTS_PARQUET).exists()
    assert plain.manifest.artifact.digest == again.manifest.artifact.digest
    assert content_signature(tmp_path / "a") == content_signature(tmp_path / "b")


def test_an_extent_for_an_allele_no_variant_row_carries_is_warned_in_both_commands(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", ",2,47475521,<DEL:500>,,,400,600,\n")
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert validation.valid and compiled.success, compiled.errors
    found = [w for w in validation.warnings if "describe nothing the module matches" in w]
    assert len(found) == 1 and "2:47475521 <DEL:500>" in found[0]
    assert [w for w in compiled.warnings if "describe nothing the module matches" in w] == found


@pytest.mark.parametrize(
    ("extents", "phrase"),
    [
        (",2,47475521,T,,,,,true\n", "not a symbolic allele"),
        (",2,47475521,<DEL>,,,,,true\n", "carries no length"),
        (",2,47475521,<DEL:926>,1,2,,,\n", "leaves out the row's own start"),
        (",2,47475521,<DEL:926>,,,1000,2000,\n", "leaves out the allele's own length"),
        (",2,47475521,<DEL:926>,,,,,\n", "states nothing beyond its key"),
        (",2,47475521,<DEL:926>,,,,,true\n,2,47475521,<del:926>,,,,,false\n", "duplicate"),
        ("rs1667266283,,,<DEL:926>,1,2,,,\n", "leaves out the variant row's own start"),
    ],
)
def test_validate_refuses_what_compile_refuses(tmp_path: Path, extents: str, phrase: str) -> None:
    spec = _spec(tmp_path / "spec", extents)
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert not validation.valid and not compiled.success
    assert any(phrase in error.lower() for error in validation.errors), validation.errors
    assert any(phrase in error.lower() for error in compiled.errors), compiled.errors
    assert not (tmp_path / "out" / SV_EXTENTS_PARQUET).exists()


def _compiled_extent(tmp_path: Path, extents: str) -> tuple[int, str, SvExtentRow]:
    spec = _spec(tmp_path / "spec", extents)
    assert compile_module(spec, tmp_path / "out").success
    cells = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET).row(0, named=True)
    extent = SvExtentRow.model_validate({name: cells[name] for name in SvExtentRow.model_fields})
    return cells["variant_start"], cells["allele"], extent


_SHARES = (0.8, 0.6, 0.3)


def test_a_consumer_answers_true_unknown_false_with_and_without_the_extent_row(tmp_path: Path) -> None:
    """Reciprocal overlap 0.8, 0.6 and 0.3, read off the artifact. An extent row stating no range holds every
    call to the default, so it answers as no extent row does."""
    start, allele, extent = _compiled_extent(tmp_path, ",2,47475521,<DEL:926>,,,,,false\n")
    calls = [StructuralCall("DEL", start, round(926 * share)) for share in _SHARES]
    assert [sv_call_matches(start, allele, call) for call in calls] == [True, None, False]
    assert [sv_call_matches(start, allele, call, extent) for call in calls] == [True, None, False]


def test_a_stated_extent_settles_what_the_default_leaves_unknown(tmp_path: Path) -> None:
    """A paper stating the start to within 100 bases and the length as 500 to 1,100: the 0.6 call (556 bases)
    is inside both, the 0.3 call is not. With the length range alone, the start would still be held to the
    overlap and the 0.6 call would stay unknown."""
    start, allele, extent = _compiled_extent(tmp_path, ",2,47475521,<DEL:926>,47475421,47475621,500,1100,\n")
    calls = [StructuralCall("DEL", start, round(926 * share)) for share in _SHARES]
    assert [sv_call_matches(start, allele, call, extent) for call in calls] == [True, True, False]
