"""Keep the author-facing description of reserved flags in step with their uses in all three tiers."""

import ast
import re
from pathlib import Path

from just_dna_format.spec import RESERVED_FLAGS, VariantRow

_ROOT = Path(__file__).resolve().parents[2]
_SPEC = Path("schema/src/just_dna_format/spec.py")
_COMPILER = Path("compiler/src/just_dna_compiler/compiler")
type Site = tuple[Path, str, str]

# Include the expression where two uses of a name in one function do different things.
_NON_READERS: dict[Site, str] = {
    (_SPEC, "<module>", "AnnAssign: RESERVED_FLAGS"): "Defines the registry of reserved names.",
    **{(_SPEC, "<module>", f"Set: {tag!r}"): "Reserves the name." for tag in RESERVED_FLAGS},
    (
        _SPEC,
        "<module>",
        "vocabulary('reserved_flags', RESERVED_FLAGS, closed=False)",
    ): "Publishes the open vocabulary on the flags field.",
    (_SPEC, "<module>", "sorted(RESERVED_FLAGS)"): "Lists the reserved names in the field description.",
    (
        _COMPILER / "__init__.py",
        "<module>",
        "ImportFrom: RESERVED_FLAGS as RESERVED_FLAGS",
    ): "Re-exports the registry.",
    (
        _COMPILER / "validate.py",
        "<module>",
        "ImportFrom: RESERVED_FLAGS",
    ): "Imports the names for the INFO note.",
    (
        _COMPILER / "validate.py",
        "_validate_spec",
        "tag not in RESERVED_FLAGS",
    ): "Selects other tags for the INFO list.",
    (
        _COMPILER / "validate.py",
        "_validate_spec",
        "sorted(RESERVED_FLAGS)",
    ): "Prints the reserved names in the INFO note.",
    (
        _COMPILER / "parquets.py",
        "_build_weights",
        "'phased': '|' in v.genotype",
    ): "Writes the phase bit from the genotype separator.",
    (
        _COMPILER / "parquets.py",
        "_build_weights",
        "'phased': pl.Boolean",
    ): "Declares the type of the parquet column.",
    (
        _COMPILER / "reverse.py",
        "_write_variants_csv",
        "row.get('phased')",
    ): "Reads the parquet column to restore the genotype separator.",
}


def _sites(source: str, path: Path) -> set[Site]:
    found: set[Site] = set()

    def walk(parent: ast.AST, function: str) -> None:
        if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function = parent.name
        for node in ast.iter_child_nodes(parent):
            if (
                (isinstance(node, ast.Name) and node.id == "RESERVED_FLAGS")
                or (isinstance(node, ast.Attribute) and node.attr == "RESERVED_FLAGS")
                or (isinstance(node, ast.alias) and "RESERVED_FLAGS" in (node.name, node.asname))
                or (isinstance(node, ast.Constant) and node.value in RESERVED_FLAGS)
            ):
                if isinstance(parent, (ast.Call, ast.Compare)):
                    use = ast.unparse(parent)
                elif isinstance(parent, ast.Dict) and node in parent.keys:
                    value = parent.values[parent.keys.index(node)]
                    use = f"{ast.unparse(node)}: {ast.unparse(value)}"
                else:
                    use = f"{type(parent).__name__}: {ast.unparse(node)}"
                found.add((path, function, use))
            walk(node, function)

    walk(ast.parse(source, filename=str(path)), "<module>")
    return found


def test_reserved_flags_have_no_special_reader() -> None:
    found: set[Site] = set()
    for tier in ("schema", "compiler", "enricher"):
        source_tree = _ROOT / tier / "src"
        assert source_tree.is_dir(), source_tree
        for path in source_tree.rglob("*.py"):
            found.update(_sites(path.read_text(encoding="utf-8"), path.relative_to(_ROOT)))
    assert found == set(_NON_READERS), (
        "Review changed sites and update the VariantRow.flags description with any new reader."
    )


def test_walk_finds_a_tag_reader() -> None:
    source = '''from just_dna_format import spec
from just_dna_format.spec import RESERVED_FLAGS as flags

def selects(row):
    """A longer string mentioning phased is prose."""
    return "conditional" in row.flags and flags == spec.RESERVED_FLAGS
'''
    path = Path("reader.py")
    assert _sites(source, path) == {
        (path, "<module>", "ImportFrom: RESERVED_FLAGS as flags"),
        (path, "selects", "'conditional' in row.flags"),
        (path, "selects", "flags == spec.RESERVED_FLAGS"),
    }


def test_flags_description_names_the_reserved_labels() -> None:
    description = VariantRow.model_fields["flags"].description
    assert description is not None
    assert RESERVED_FLAGS <= set(re.findall(r"\w+", description))
    assert "acts on" not in description
