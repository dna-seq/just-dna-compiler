"""The preflight and the reverse give the caller the same remedy (RM531)."""

import json
from pathlib import Path

import pytest
from just_dna_compiler import compiler

_HFE = Path(__file__).resolve().parents[2] / "reference_examples/hfe_hemochromatosis"


@pytest.mark.parametrize("kind", ["both", "closure", "checks", "none", "bare"])
def test_reverse_loss_notice(tmp_path: Path, caplog: pytest.LogCaptureFixture, kind: str) -> None:
    artifact = tmp_path / "artifact"
    assert compiler.compile_module(_HFE, artifact).success
    path = artifact / "manifest.json"
    data = json.loads(path.read_text())
    block = data["verification"]
    assert block["checks"] and block["closure"]
    if kind == "closure":
        block["checks"] = []
    elif kind == "checks":
        block["closure"] = None
    elif kind == "none":
        data["verification"] = None
    path.write_text(json.dumps(data))
    if kind == "bare":
        path.unlink()
    output = tmp_path / "reversed"
    notice = compiler.reverse_loss_notice(artifact, output)
    assert compiler.reverse_module(artifact, output) == output
    logged = [r.getMessage() for r in caplog.records if "verification attestation" in r.getMessage()]
    if kind in {"bare", "none"}:
        assert notice is None and logged == []
    else:
        assert logged == [notice]
        assert notice and str(output) in notice
        assert ("Re-run the enricher" in notice) == (kind in {"both", "checks"})
        assert ("yourself" in notice) == (kind in {"both", "closure"})
        assert "the reversed spec" in compiler.reverse_loss_notice(artifact)


def test_unreadable_manifest(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text("{")
    with pytest.raises(ValueError):
        compiler.reverse_loss_notice(tmp_path)


def test_dangling_manifest_link_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").symlink_to(tmp_path / "missing-target")
    with pytest.raises(FileNotFoundError):
        compiler.reverse_loss_notice(tmp_path)
