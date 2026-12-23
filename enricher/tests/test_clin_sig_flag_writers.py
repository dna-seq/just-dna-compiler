"""The drafters SCHEMAS.md names as writers of `pathogenic`/`benign` are the modules that call the two derive functions."""

import ast
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_ENRICHER = _ROOT / "enricher" / "src" / "just_dna_enricher"
_DERIVES = frozenset({"pathogenic_from_clin_sig", "benign_from_clin_sig"})


def _called_name(node: ast.Call) -> str | None:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return None


def _writers() -> set[str]:
    writers: set[str] = set()
    for path in sorted(_ENRICHER.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        called = {_called_name(node) for node in ast.walk(tree) if isinstance(node, ast.Call)}
        if called & _DERIVES:
            writers.add(path.stem)
    return writers


def _documented() -> set[str]:
    schemas = (_ROOT / "docs" / "SCHEMAS.md").read_text(encoding="utf-8")
    section = schemas.split("**Who may set `pathogenic` and `benign`**", 1)[1].split("No other drafter", 1)[0]
    drafter_line = next(line for line in section.split("\n- ") if line.startswith("**A drafter"))
    return set(re.findall(r"`(\w+_draft)`", drafter_line))


def test_the_documented_flag_writers_are_the_modules_that_derive_the_flags() -> None:
    documented = _documented()
    assert documented, "SCHEMAS.md names no drafter that writes the flags"
    assert _writers() == documented


def test_both_flags_are_derived_wherever_one_is() -> None:
    for path in sorted(_ENRICHER.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        called = {_called_name(node) for node in ast.walk(tree) if isinstance(node, ast.Call)}
        found = called & _DERIVES
        assert found in (set(), set(_DERIVES)), f"{path.name} derives only {sorted(found)}"
