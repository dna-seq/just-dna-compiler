"""RM616: a pass can rely only on the public surface of an injected client."""

import ast
import re
from pathlib import Path

from just_dna_enricher.verification import examples

_SRC = Path(__file__).resolve().parents[1] / "src"


def _injected(arg: ast.arg) -> bool:
    if arg.arg in {"client", "resolver"}:
        return True
    # Include qualified, quoted and optional annotations, even on helpers like _ask(ensembl: LdClient).
    return arg.annotation is not None and bool(
        re.search(r"\b\w*(?:Client|Resolver)\b", ast.unparse(arg.annotation))
    )


class _Reads(ast.NodeVisitor):
    def __init__(self) -> None:
        self.clients: set[str] = set()
        self.findings: list[str] = []

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        outer = self.clients
        args = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        self.clients = outer.difference(arg.arg for arg in args)
        self.clients.update(arg.arg for arg in args if _injected(arg))
        for statement in node.body:
            self.visit(statement)
        self.clients = outer

    visit_AsyncFunctionDef = visit_FunctionDef

    def _is_client(self, value: ast.expr) -> bool:
        # Follow the pass's choice of an injected client or a default, including local aliases.
        if isinstance(value, ast.BoolOp):
            return any(self._is_client(option) for option in value.values)
        if isinstance(value, ast.IfExp):
            return self._is_client(value.body) or self._is_client(value.orelse)
        return isinstance(value, ast.Name) and value.id in self.clients

    def visit_Assign(self, node: ast.Assign) -> None:
        if self._is_client(node.value):
            self.clients.update(target.id for target in node.targets if isinstance(target, ast.Name))
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if isinstance(node.target, ast.Name) and node.value is not None and self._is_client(node.value):
            self.clients.add(node.target.id)
        self.generic_visit(node)

    def _read(self, line: int, value: ast.expr, name: str) -> None:
        if name.startswith("_") and self._is_client(value):
            self.findings.append(f"{line}: {ast.unparse(value)}.{name}")

    def visit_Call(self, node: ast.Call) -> None:
        # Supplying a default makes a missing attribute harmless but still reads a private name.
        if isinstance(node.func, ast.Name) and node.func.id in {"getattr", "hasattr"} and len(node.args) >= 2:
            value, name = node.args[:2]
            if isinstance(name, ast.Constant) and isinstance(name.value, str):
                self._read(node.lineno, value, name.value)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.ctx, ast.Load):
            self._read(node.lineno, node.value, node.attr)
        self.generic_visit(node)


def _private_reads(source: str) -> list[str]:
    walk = _Reads()
    walk.visit(ast.parse(source))
    return walk.findings


def test_passes_only_read_public_client_attributes() -> None:
    findings = [
        f"{path.relative_to(_SRC)}:{finding}"
        for path in sorted(_SRC.rglob("*.py"))
        for finding in _private_reads(path.read_text(encoding="utf-8"))
    ]
    if findings:
        raise AssertionError(f"Private reads ({len(findings)} total): {examples(findings)}")


def test_guard_catches_the_original_gwas_read() -> None:
    source = """\
def enrich_gwas(*, client=None):
    catalog = client or GwasCatalogClient()
    requests_before = catalog._page_requests
"""
    assert _private_reads(source) == ["3: catalog._page_requests"]


def test_guard_distinguishes_injected_parameters_from_imported_modules() -> None:
    source = """\
from just_dna_enricher import resolver

def lookup():
    return resolver._loci_from_rows()

async def query(api: "catalog.RemoteClient | None", /, *, resolver):
    active = api if api is not None else default()
    return active._fetch(), resolver._loci_from_rows()
"""
    assert _private_reads(source) == ["8: active._fetch", "8: resolver._loci_from_rows"]


def test_guard_catches_optional_private_reads() -> None:
    source = """\
def pages(client):
    return getattr(client, "_interval_pages", None)
"""
    assert _private_reads(source) == ["2: client._interval_pages"]
