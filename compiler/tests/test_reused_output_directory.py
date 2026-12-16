"""One spec compiles to one artifact, whatever the output directory held before (RM550, Principle 7).

`build_artifact` hashes every roster parquet that exists in the directory, so a table removed from a spec
stayed in the manifest, in `artifact.digest` and in what `reverse_module` gave back when the next compile
went into the same directory.
"""

import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import ARTIFACT_PARQUETS, compile_module, reverse_module
from just_dna_format.layout import resolve_sidecar

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_STALE = b"left by an earlier compile"


def _files(output: Path) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(output.iterdir()) if path.suffix == ".parquet"}


@pytest.mark.parametrize("example", ["hfe_hemochromatosis", "metaprs_cad", "htt_repeat_expansion"])
def test_a_leftover_of_any_roster_parquet_reaches_neither_the_manifest_nor_the_directory(
    example: str, tmp_path: Path
) -> None:
    clean, reused = tmp_path / "clean", tmp_path / "reused"
    reused.mkdir()
    for name in ARTIFACT_PARQUETS:
        (reused / name).write_bytes(_STALE)

    expected = compile_module(_EXAMPLES / example, clean)
    result = compile_module(_EXAMPLES / example, reused)

    assert expected.success and result.success, result.errors
    assert result.manifest is not None and expected.manifest is not None
    assert result.manifest.artifact == expected.manifest.artifact
    assert _files(reused) == _files(clean)


def test_a_table_removed_from_the_spec_does_not_come_back_through_reverse(tmp_path: Path) -> None:
    spec, output = tmp_path / "spec", tmp_path / "out"
    shutil.copytree(_EXAMPLES / "hboc_palb2", spec)
    assert compile_module(spec, output).success
    assert (output / "gene_validity.parquet").is_file(), "the example carries the table this test removes"

    sidecar = resolve_sidecar(spec, "gene_validity.csv")
    assert sidecar is not None
    sidecar.unlink()
    result = compile_module(spec, output)

    assert result.success and result.manifest is not None
    assert "gene_validity.parquet" not in {entry.name for entry in result.manifest.artifact.files}
    reversed_dir = tmp_path / "reversed"
    reverse_module(output, reversed_dir)
    assert resolve_sidecar(reversed_dir, "gene_validity.csv") is None


def test_only_the_artifact_parquets_are_removed(tmp_path: Path) -> None:
    output = tmp_path / "out"
    output.mkdir()
    kept = {"notes.txt": b"a person's file", "my_own.parquet": b"not a name this compiler writes"}
    for name, content in kept.items():
        (output / name).write_bytes(content)

    assert compile_module(_EXAMPLES / "hfe_hemochromatosis", output).success
    assert {name: (output / name).read_bytes() for name in kept} == kept


def test_a_refused_compile_leaves_the_previous_artifact_whole(tmp_path: Path) -> None:
    spec, output = tmp_path / "spec", tmp_path / "out"
    shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", spec)
    assert compile_module(spec, output).success
    before = {path.name: path.read_bytes() for path in output.iterdir() if path.is_file()}

    (spec / "variants.csv").write_text("rsid,not_a_column\nrs1800562,x\n")
    assert not compile_module(spec, output).success
    assert {path.name: path.read_bytes() for path in output.iterdir() if path.is_file()} == before
