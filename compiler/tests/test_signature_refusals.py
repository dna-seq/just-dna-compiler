"""A signature cannot leave out an unreadable authored input (0.15 review, B1-b)."""

from pathlib import Path
from shutil import copytree

import pytest
from just_dna_compiler.cli import app
from just_dna_compiler.compiler import _INPUT_FILES, SpecError, content_signature, load_spec
from typer.testing import CliRunner

# A fallback to the default config would lose the build, species and defaults together.
_DOG = Path(__file__).resolve().parents[2] / "reference_examples" / "fgf5_dog_long_hair"


@pytest.mark.parametrize("name", _INPUT_FILES)
def test_signature_refuses_a_bad_byte_in_every_authored_input(tmp_path: Path, name: str) -> None:
    spec = copytree(_DOG, tmp_path / "spec")
    path = spec / name
    prefix = path.read_bytes() if path.exists() else b""
    path.write_bytes(prefix + b"\xff")
    with pytest.raises(ValueError) as raised:
        content_signature(spec)
    assert f"{name} is not UTF-8" in str(raised.value)
    assert f"offset {len(prefix)}" in str(raised.value)


@pytest.mark.parametrize("tail", [b"\xff", b"\nmodule: [unclosed", b"\nunknown_field: true"])
def test_signature_reports_the_yaml_loader_error(tmp_path: Path, tail: bytes) -> None:
    spec = copytree(_DOG, tmp_path / "spec")
    path = spec / "module_spec.yaml"
    path.write_bytes(path.read_bytes() + tail)
    with pytest.raises(SpecError) as loader:
        load_spec(path)
    with pytest.raises(ValueError) as signature:
        content_signature(spec)
    assert str(signature.value) == str(loader.value)


def test_signature_refuses_a_missing_config(tmp_path: Path) -> None:
    (tmp_path / "variants.csv").write_bytes((_DOG / "variants.csv").read_bytes())
    with pytest.raises(ValueError, match="module_spec.yaml not found"):
        content_signature(tmp_path)


@pytest.mark.parametrize(
    "name, tail",
    [("module_spec.yaml", b"\xff"), ("module_spec.yaml", b"\nmodule: ["), ("variants.csv", b"\xff")],
)
def test_signature_cli_writes_only_the_diagnosis_to_stderr(tmp_path: Path, name: str, tail: bytes) -> None:
    spec = copytree(_DOG, tmp_path / "spec")
    path = spec / name
    path.write_bytes(path.read_bytes() + tail)
    result = CliRunner().invoke(app, ["signature", str(spec)])
    assert result.exit_code == 1
    assert result.stdout == ""
    with pytest.raises(ValueError) as raised:
        content_signature(spec)
    assert result.stderr == f"{raised.value}\n"
