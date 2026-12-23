"""Every cross-tier import in the newest release tag still resolves here (0.13 review round 1, C1).

The three packages pin each other with floors and no cap, so a host may raise one package and keep the others at
the last release. A name a lower tier stops exporting then breaks `import` in the tier above. RM544 renamed six
private names the published enricher imported, and the upgrade note's own order (format first) reached the break.
"""

import ast
import importlib
import importlib.util
from collections.abc import Callable

import pytest

_TIERS = {"just_dna_format": 0, "just_dna_compiler": 1, "just_dna_enricher": 2}
_SOURCES = {"just_dna_compiler": "compiler/src/", "just_dna_enricher": "enricher/src/"}


def _cross_tier_imports(git_output: Callable[..., str | None], tag: str) -> set[tuple[str, str, str]]:
    found: set[tuple[str, str, str]] = set()
    for package, root in _SOURCES.items():
        listing = git_output("ls-tree", "-r", "--name-only", tag, "--", root)
        assert listing
        for path in listing.splitlines():
            if not path.endswith(".py"):
                continue
            source = git_output("show", f"{tag}:{path}")
            assert source is not None
            for node in ast.walk(ast.parse(source)):
                if not isinstance(node, ast.ImportFrom) or node.module is None or node.level:
                    continue
                target = node.module.split(".", 1)[0]
                if target in _TIERS and _TIERS[target] < _TIERS[package]:
                    found.update((path, node.module, alias.name) for alias in node.names)
    return found


def _resolves(module: str, name: str) -> bool:
    """A name the module binds, or a submodule of a package (`from pkg import submodule`)."""
    imported = importlib.import_module(module)
    if hasattr(imported, name):
        return True
    return hasattr(imported, "__path__") and importlib.util.find_spec(f"{module}.{name}") is not None


def test_every_cross_tier_name_the_last_release_imports_still_resolves(
    git_output: Callable[..., str | None], release_tags: list[str]
) -> None:
    if not release_tags:
        pytest.skip("no full history here; nothing to measure")
    tag = release_tags[-1]
    imports = _cross_tier_imports(git_output, tag)
    assert imports
    missing = sorted(entry for entry in imports if not _resolves(*entry[1:]))
    assert missing == [], f"{tag} imports names this branch no longer has: {missing}"
