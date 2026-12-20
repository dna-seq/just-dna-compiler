"""RM590: an empty resolution table, a missing one and a refused read give different diagnoses."""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, validate_spec
from just_dna_compiler.models import CompilationResult, ValidationResult
from just_dna_format.layout import DERIVED_SUBDIR

_SOURCE = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"
_CODE = "resolution_not_injected"
_MISSING = (
    "No resolution.csv and no ensembl_cache injected; variants lacking a genomic position are left "
    "unresolved. Produce a resolution.csv with just-dna-enricher."
)
_EMPTY = (
    "resolution.csv is present but places nothing; variants lacking a genomic position are left "
    "unresolved. A header-only file means the last run of enrich placed no variants. "
    "Run just-dna-enricher enrich --strict to find out why."
)


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    directory = tmp_path / "spec"
    directory.mkdir()
    for name in ("module_spec.yaml", "variants.csv", "studies.csv"):
        shutil.copyfile(_SOURCE / name, directory / name)
    return directory


def _write_header(spec: Path) -> None:
    with (_SOURCE / "resolution.csv").open(encoding="utf-8") as source:
        (spec / "resolution.csv").write_text(source.readline(), encoding="utf-8")


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("command", ["validate", "compile"])
def test_file_presence_selects_the_warning(spec: Path, tmp_path: Path, command: str, strict: bool) -> None:
    def warning(output: Path) -> str:
        result: ValidationResult | CompilationResult
        if command == "validate":
            result = validate_spec(spec, strict=strict)
            assert result.valid is not strict, result.errors
        else:
            result = compile_module(spec, output, strict=strict)
            assert result.success is not strict, result.errors
            if not strict:
                assert result.manifest is not None
                assert result.manifest.compilation.warnings == result.warnings
                assert result.manifest.compilation.warnings_summary == result.warnings_summary
        assert result.warnings_summary[_CODE] == 1
        [message] = [w for w in result.warnings if "variants lacking a genomic position" in w]
        return message

    missing = warning(tmp_path / "missing")
    assert missing == _MISSING
    _write_header(spec)
    empty = warning(tmp_path / "empty")
    assert empty != missing
    assert empty == _EMPTY


def test_suppressing_every_placement_does_not_make_the_file_header_only(spec: Path, tmp_path: Path) -> None:
    table = spec / "resolution.csv"
    shutil.copyfile(_SOURCE / table.name, table)
    with (
        table.open(encoding="utf-8", newline="") as source,
        (spec / "overrides.csv").open("w", encoding="utf-8", newline="") as target,
    ):
        writer = csv.writer(target)
        writer.writerow(["table", "subject", "member", "operation", "reason"])
        for row in csv.DictReader(source):
            writer.writerow(
                [table.name, row["variant_key"], row["locus_index"], "suppress", "Disputed locus"]
            )
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid, checked.errors
    assert compiled.success, compiled.errors
    for result in (checked, compiled):
        assert result.warnings_summary[_CODE] == 1
        assert _EMPTY in result.warnings


@pytest.mark.parametrize("strict", [False, True])
def test_collision_withholds_both_wordings(spec: Path, tmp_path: Path, strict: bool) -> None:
    _write_header(spec)
    (spec / DERIVED_SUBDIR).mkdir()
    shutil.copyfile(spec / "resolution.csv", spec / DERIVED_SUBDIR / "resolution.csv")
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert not checked.valid and not compiled.success
    for result in (checked, compiled):
        assert any("same table in two places" in error for error in result.errors)
        assert _CODE not in result.warnings_summary
        assert {_MISSING, _EMPTY}.isdisjoint(result.warnings)
