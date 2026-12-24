"""A tier may rely only on another tier's public names (RM544, RM602)."""

import ast
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


def test_no_private_imports_across_tiers() -> None:
    packages = {p.parent.name: p.parent for p in _ROOT.glob("*/src/*/__init__.py")}
    assert packages
    private: set[tuple[Path, str]] = set()
    for owner, package in packages.items():
        for path in package.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                    imports = [f"{node.module}.{alias.name}" for alias in node.names]
                elif isinstance(node, ast.Import):
                    imports = [alias.name for alias in node.names]
                else:
                    continue
                for name in imports:
                    tier, *parts = name.split(".")
                    if tier in packages and tier != owner and any(p.startswith("_") for p in parts):
                        private.add((path.relative_to(_ROOT), name))
    assert private == set()
