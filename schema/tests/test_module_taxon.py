"""RM742. A build supplies a taxon through a single lookup across all tiers."""

import ast
from pathlib import Path

from just_dna_format import spelling


def test_taxon_precedence() -> None:
    for build, assembly in spelling.ASSEMBLIES.items():
        assert spelling.module_taxon(None, build) == assembly.taxon
        assert spelling.module_taxon(9615, build) == 9615
    assert spelling.module_taxon(None, "ros_cfam_1.0") is None
    assert spelling.module_taxon(None, None) is None


def test_assembly_lookups() -> None:
    root = Path(__file__).resolve().parents[2]
    sites = []
    for path in root.glob("*/src/**/*.py"):
        source = path.read_text()
        if "ASSEMBLIES" not in source:
            continue
        tree = ast.parse(source)
        names = {"ASSEMBLIES"} | {
            alias.asname
            for alias in ast.walk(tree)
            if isinstance(alias, ast.alias) and alias.name == "ASSEMBLIES" and alias.asname
        }
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for call in ast.walk(tree):
            match call:
                case ast.Call(func=ast.Attribute(value=ast.Name(id=name), attr="get")) if name in names:
                    pass
                case ast.Call(func=ast.Attribute(value=ast.Attribute(attr="ASSEMBLIES"), attr="get")):
                    pass
                case _:
                    continue
            owner: ast.AST = call
            while owner in parents and not isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
                owner = parents[owner]
            sites.append((path.name, getattr(owner, "name", None)))
    assert sorted(sites) == [
        ("spec.py", "validate_chrom"),  # Contigs can differ even between builds of one taxon.
        ("spelling.py", "module_taxon"),
    ]
