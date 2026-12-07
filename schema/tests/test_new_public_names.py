"""Check documentation for public Python definitions added since the comparison tag in all three tiers."""

import ast
import re
import tokenize
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from io import StringIO
from itertools import chain, pairwise
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_TAG = "v0.9.0"
_REFERENCE = {
    Path("schema/src/just_dna_format"): "SCHEMAS.md",
    Path("compiler/src/just_dna_compiler"): "COMPILER.md",
    Path("enricher/src/just_dna_enricher"): "ENRICHER.md",
}


@dataclass(frozen=True)
class _Binding:
    documented_in_source: bool


type Definition = ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef | _Binding
type Name = tuple[Path, str]


def _target_names(target: ast.AST) -> Iterator[str]:
    if isinstance(target, ast.Assign):
        for element in target.targets:
            yield from _target_names(element)
    elif isinstance(target, ast.AnnAssign):
        yield from _target_names(target.target)
    elif isinstance(target, ast.TypeAlias):
        yield from _target_names(target.name)
    elif isinstance(target, ast.Name):
        if not target.id.startswith("_"):
            yield target.id
    elif isinstance(target, (ast.Tuple, ast.List)):
        for element in target.elts:
            yield from _target_names(element)
    elif isinstance(target, ast.Starred):
        yield from _target_names(target.value)


def _definitions(node: ast.AST, doc_comments: set[int], prefix: str = "") -> Iterator[tuple[str, Definition]]:
    for child, following in pairwise(chain(ast.iter_child_nodes(node), [None])):
        if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if not child.name.startswith("_"):
                name = prefix + child.name
                yield name, child
                if isinstance(child, ast.ClassDef):
                    yield from _definitions(child, doc_comments, name + ".")
        elif not prefix and isinstance(child, (ast.Assign, ast.AnnAssign, ast.TypeAlias)):
            has_literal = (
                isinstance(following, ast.Expr)
                and following.lineno - 1 == child.end_lineno
                and isinstance(following.value, ast.Constant)
                and isinstance(following.value.value, str)
                and bool(following.value.value.strip())
            )
            binding = _Binding(child.lineno - 1 in doc_comments or has_literal)
            for name in _target_names(child):
                yield name, binding
        elif isinstance(child, (ast.stmt, ast.ExceptHandler, ast.match_case)):
            # A conditional definition belongs to this scope. A function's local names do not.
            yield from _definitions(child, doc_comments, prefix)


def _module_definitions(source: str, path: Path) -> dict[str, Definition]:
    comments = {
        token.start[0]
        for token in tokenize.generate_tokens(StringIO(source).readline)
        if token.type == tokenize.COMMENT
        and token.line.lstrip().startswith("#:")
        and token.string[2:].strip()
    }
    result: dict[str, Definition] = {}
    for name, definition in _definitions(ast.parse(source, filename=str(path)), comments):
        # A reassignment need not repeat documentation and cannot hide a class or function.
        if (
            isinstance(definition, _Binding)
            and name in result
            and (not definition.documented_in_source or not isinstance(result[name], _Binding))
        ):
            continue
        result[name] = definition
    return result


@pytest.fixture(scope="module")
def additions(git_output: Callable[..., str | None], release_tags: list[str]) -> dict[Name, Definition]:
    if _TAG not in release_tags:
        pytest.skip(f"no full history with {_TAG} here; nothing to measure")
    packages = tuple(map(str, _REFERENCE))
    old_files = git_output("ls-tree", "-r", "--name-only", _TAG, "--", *packages)
    assert old_files
    old_paths = set(old_files.splitlines())
    files = git_output("ls-files", "--cached", "--others", "--exclude-standard", "--", *packages)
    assert files
    new: dict[Name, Definition] = {}
    occurrences: Counter[tuple[Path, str]] = Counter()
    for path in map(Path, files.splitlines()):
        current = _ROOT / path
        if path.suffix != ".py" or not current.is_file():
            continue
        source = git_output("show", f"{_TAG}:{path}") if str(path) in old_paths else ""
        assert source is not None, path
        old = _module_definitions(source, path)
        now = _module_definitions(current.read_text(encoding="utf-8"), path)
        package = next(root for root in _REFERENCE if path.is_relative_to(root))
        occurrences.update((package, name) for name in now)
        for name in now.keys() - old.keys():
            new[path, name] = now[name]
    # A mention of e.g. cpic_build.build_snapshot cannot cover ipd_imgt_hla_build.build_snapshot.
    result = {}
    for (path, name), node in new.items():
        package = next(root for root in _REFERENCE if path.is_relative_to(root))
        if occurrences[package, name] > 1:
            module = path.relative_to(package).with_suffix("").parts
            name = ".".join((*module, name))
        result[path, name] = node
    return result


def test_new_public_names_have_docstrings(additions: dict[Name, Definition]) -> None:
    """Every added function, class and public class member has its own nonblank source docstring."""
    missing = {
        f"{path}:{name}"
        for (path, name), node in additions.items()
        if not isinstance(node, _Binding) and not ast.get_docstring(node)
    }
    assert missing == set(), "\n".join(sorted(missing))


def test_new_public_names_in_tier_reference(additions: dict[Name, Definition]) -> None:
    """Document every new public definition, including CLI callbacks and helpers used by enrich().

    This includes methods and nested classes under their owning class name. A Python spelling in
    inline code or a code block in the defining tier's reference counts. Names defined in multiple
    modules of one tier need the module qualifier as well. For a public module-level assignment
    (including annotated assignments and type aliases), that reference or nonblank source text
    suffices: a standalone #: comment on the line above or a string literal on the line below the
    complete statement. Imports, loop and comprehension targets, and private names are excluded.
    """
    missing = set()
    for package, reference in _REFERENCE.items():
        page = (_ROOT / "docs" / reference).read_text(encoding="utf-8")
        fragments = re.finditer(r"```[^\n]*\n([\s\S]*?)```|`([^`\n]+)`", page)
        code = "\n".join(match.group(1) or match.group(2) or "" for match in fragments)
        for (path, name), definition in additions.items():
            if isinstance(definition, _Binding) and definition.documented_in_source:
                continue
            if path.is_relative_to(package) and not re.search(rf"\b{re.escape(name)}\b", code):
                missing.add(f"{reference}: {path} ({name})")
    assert missing == set(), "\n".join(sorted(missing))


def test_walk_finds_module_assignment_targets() -> None:
    source = """\
from typing import TypeAlias
from base import EXPORTED as reexport
import sys as system

VALUE = other = 1
plain: int = 1
declared: int
type Alias[T] = list[T]
Legacy: TypeAlias = str
left, [right, *rest] = items
items[0] = target.attr = 0
_private = __all__ = ()
if enabled:
    conditional = [item for item in items]
for loop_target in items:
    pass

class Public:
    field = 0
    def method(self):
        local = 0
"""
    assert set(_module_definitions(source, Path(__file__))) == {
        "VALUE",
        "other",
        "plain",
        "declared",
        "Alias",
        "Legacy",
        "left",
        "right",
        "rest",
        "conditional",
        "Public",
        "Public.method",
    }


def test_only_adjacent_nonblank_source_docs_cover_bindings() -> None:
    source = """\
#: Use the compiled pattern.
Pattern: TypeAlias = str
Pattern = str
type Values = tuple[
    str, ...
]
"The values in source order."
# An ordinary comment.
ordinary = 1
#:
empty_comment = 1
empty_literal = 1
"  "
#: Separated by a blank line.

gap_above = 1
gap_below = 1

"Detached."
last = 1
text = '''A string ending in a line that looks like a comment.
#: still inside the string.'''
undocumented = 1
"""
    documented = {
        name
        for name, definition in _module_definitions(source, Path(__file__)).items()
        if isinstance(definition, _Binding) and definition.documented_in_source
    }
    assert documented == {"Pattern", "Values"}
