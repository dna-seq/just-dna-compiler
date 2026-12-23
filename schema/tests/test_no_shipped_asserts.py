"""Optimization must never delete a check from any shipped package (0.13 review C5)."""

import ast
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("tier", ["schema", "compiler", "enricher"])
def test_no_assert_in_shipped_source(tier: str) -> None:
    source = _ROOT / tier / "src"
    assert source.is_dir()
    for path in sorted(source.rglob("*.py")):
        if "generated" in path.relative_to(source).parts:
            continue
        tree = ast.parse(path.read_bytes(), filename=str(path))
        for node in ast.walk(tree):
            assert not isinstance(node, ast.Assert), f"{path.relative_to(_ROOT)}:{node.lineno}"
