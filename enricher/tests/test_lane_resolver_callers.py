"""RM509: every local snapshot inspection has a route for a failed read."""

import ast
import importlib
import pkgutil
from collections.abc import Iterator
from pathlib import Path

import just_dna_enricher
from just_dna_enricher.lane_io import LaneResolver

_ROOT = Path(just_dna_enricher.__file__).parent
_ALLOW: dict[str, str] = {
    "dbsnp_history._read_history": "currency_history and lookup_history report the OSError as unreadable",
    "prs_supplement_draft._sites": "_sites catches OSError as snapshot_unreachable before its live fallback",
    "strchive_validity.read_catalogue": "read_catalogue translates OSError into GeneValidityUnavailable",
}


def _resolvers() -> Iterator[tuple[str, object]]:
    modules = [just_dna_enricher]
    modules.extend(
        importlib.import_module(info.name)
        for info in pkgutil.walk_packages(just_dna_enricher.__path__, just_dna_enricher.__name__ + ".")
    )
    for module in modules:
        for name, value in vars(module).items():
            if isinstance(value, LaneResolver):
                yield name, value


def _name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    return node.attr if isinstance(node, ast.Attribute) else ""


def _handled(call: ast.Call, parents: dict[ast.AST, ast.AST]) -> tuple[str, bool]:
    child: ast.AST = call
    protected = False
    intercepted = False
    while child in parents:
        outer = parents[child]
        if isinstance(outer, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return outer.name, protected or any(_name(d) == "LaneResolver" for d in outer.decorator_list)
        if isinstance(outer, ast.Lambda):
            return "<lambda>", protected
        if isinstance(outer, ast.With) and child in outer.body and not intercepted:
            protected |= any(
                isinstance(item.context_expr, ast.Call) and _name(item.context_expr.func) == "inspecting"
                for item in outer.items
            )
        if isinstance(outer, ast.Try) and child in outer.body and not intercepted:
            for handler in outer.handlers:
                names = {_name(n) for n in ast.walk(handler.type)} if handler.type else {"BaseException"}
                if names & {"OSError", "Exception", "BaseException"}:
                    intercepted = True
                    break
                if "LaneInspectionError" in names:
                    protected = True
                    break
        child = outer
    return "<module>", protected


def test_lane_resolver_callers() -> None:
    roster = {name for name, _ in _resolvers()}
    assert roster and "resolve_ensembl_reference" in roster
    unhandled: dict[str, list[int]] = {}
    obsolete = []
    for path in sorted(_ROOT.rglob("*.py")):
        module = ".".join(path.relative_to(_ROOT).with_suffix("").parts)
        tree = ast.parse(path.read_text())
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for call in (node for node in ast.walk(tree) if isinstance(node, ast.Call)):
            if (
                isinstance(call.func, ast.Attribute)
                and call.func.attr == "inspect"
                and _name(call.func.value) in roster
            ):
                obsolete.append((module, call.lineno))
            if _name(call.func) in roster:
                function, handled = _handled(call, parents)
                if not handled:
                    unhandled.setdefault(f"{module}.{function}", []).append(call.lineno)
    assert set(unhandled) == set(_ALLOW), (unhandled, set(_ALLOW) - unhandled.keys())
    assert not obsolete


def test_no_resolver_inspect() -> None:
    for name, value in _resolvers():
        assert not hasattr(value, "inspect"), name
