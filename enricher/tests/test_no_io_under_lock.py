"""RM476. Inspect named lock scopes in every enricher module, including branches in their bodies.

A name or attribute ending in 'lock' (case-insensitive), or an attribute assigned threading.Lock()
or RLock() or annotated with either type in the module, denotes a lock. Match I/O by call spelling, including method-form get,
post, request and stream regardless of receiver. Follow one call to a module function or self method
of the enclosing class. Deferred function bodies are separate scopes. Dynamic dispatch, imported
helpers and aliases are outside this syntactic rule.
"""

import ast
from collections.abc import Iterator
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src/just_dna_enricher"
# Receiver.get could be an HTTP call. Keep each known dictionary lookup explicit.
_ALLOWED = {
    ("ensembl.py", "reason", "self._errors.get"),  # Replays this run rejected, in memory (RM646 C3).
    ("ensembl.py", "reason", "self._errors.get(answers.run, {}).get"),  # The same run's inner dict.
    ("fasta.py", "_identity", "self._digests.get"),  # This reader's cached digests.
    ("fasta.py", "_identity", "state.pending.get"),  # Digests waiting to be published.
    ("fasta.py", "_identity", "state.cells.get"),  # The contig's in-flight result.
    ("net.py", "_service_gate", "_SERVICE_GATES.get"),  # Process-local pacing gate registry.
    ("remote.py", "_schema", "pin.schemas.get"),  # The pin's in-memory schema dictionary.
    ("remote.py", "_pinned", "self._pins.get"),  # The holder's in-memory lane dictionary.
    ("resolver.py", "_region_lookback", "_REGION_LOOKBACKS.get"),  # A contig's measured lookback (RM489).
}


def _name(expr: ast.expr) -> str:
    if isinstance(expr, ast.Name):
        return expr.id
    return expr.attr if isinstance(expr, ast.Attribute) else ""


def _body(nodes: list[ast.stmt]) -> Iterator[ast.AST]:
    stack: list[ast.AST] = list(nodes)
    while stack:
        node = stack.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.Lambda):
            continue
        yield node
        stack.extend(ast.iter_child_nodes(node))


def _io(call: ast.Call) -> bool:
    method = _name(call.func)
    return (
        method
        in {
            "open",
            "stat",
            "fstat",
            "execute",
            "executemany",
            "get",
            "post",
            "request",
            "stream",
            "file_digest",
        }
        or method.startswith(("read_", "write_"))
        or ast.unparse(call.func) in {"sqlite3.connect", "time.sleep"}
        or (
            ast.unparse(call.func).startswith("hashlib.")
            and any(isinstance(n, ast.Attribute) and n.attr == "read" for n in ast.walk(call))
        )
    )


def _findings(tree: ast.Module) -> set[tuple[str, str]]:
    assigned = {
        target.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign | ast.AnnAssign)
        if isinstance(n.value, ast.Call)
        and ast.unparse(n.value.func) in {"threading.Lock", "threading.RLock"}
        for target in (n.targets if isinstance(n, ast.Assign) else [n.target])
        if isinstance(target, ast.Attribute)
    }
    assigned.update(
        _name(n.target)
        for n in ast.walk(tree)
        if isinstance(n, ast.AnnAssign) and ast.unparse(n.annotation) in {"threading.Lock", "threading.RLock"}
    )
    functions = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    owners = {method: cls for cls in ast.walk(tree) if isinstance(cls, ast.ClassDef) for method in cls.body}
    found = set()
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        helpers = functions.copy()
        if fn in owners:
            helpers.update({f"self.{n.name}": n for n in owners[fn].body if isinstance(n, ast.FunctionDef)})
        for block in _body(fn.body):
            if not isinstance(block, ast.With) or not any(
                _name(i.context_expr).lower().endswith("lock")
                or isinstance(i.context_expr, ast.Attribute)
                and i.context_expr.attr in assigned
                for i in block.items
            ):
                continue
            for call in _body(block.body):
                if not isinstance(call, ast.Call):
                    continue
                target = ast.unparse(call.func)
                if _io(call) or (
                    target in helpers
                    and any(isinstance(n, ast.Call) and _io(n) for n in _body(helpers[target].body))
                ):
                    found.add((getattr(fn, "name", "<module>"), target))
    return found


def test_no_io_under_lock() -> None:
    found = {
        (str(path.relative_to(_SRC)), function, call)
        for path in _SRC.rglob("*.py")
        for function, call in _findings(ast.parse(path.read_text()))
    }
    assert found == _ALLOWED


def test_lock_walk_follows_local_helpers_and_stops_at_deferred_bodies() -> None:
    tree = ast.parse("""
def stamp(path):
    return path.stat()

with CACHE_LOCK:
    stamp(path)

class Reader:
    guard: threading.Lock = field(default_factory=threading.Lock)

    def check(self):
        with self.guard:
            hashlib.file_digest(stream, "sha256")

    def __init__(self):
        self.gate = threading.RLock()

    def fetch(self):
        return self.client.get(url)

    def read(self):
        with self.gate:
            if cold:
                self.fetch()
            def deferred():
                path.read_bytes()
""")
    assert _findings(tree) == {
        ("<module>", "stamp"),
        ("read", "self.fetch"),
        ("check", "hashlib.file_digest"),
    }
