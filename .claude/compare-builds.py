#!/usr/bin/env python3
"""compare-builds: what a change to the code moves in every reference example, the whole manifest included (desk #831).

    uv run python .claude/compare-builds.py BEFORE_WT AFTER_WT OUT

Run before merging a change to the format's keys, models or parquets. RM543's note said no reference module moved: it
had compared `content_signature` alone, and `meta.parquet`'s `members_key` had moved on three. This compiles AFTER_WT's
`reference_examples/` with each worktree's own environment (both synced, both at the state to compare), one spec root
so the code is the only variable, then names every difference once with the modules it reaches:

    manifest PATH            a value, a key added or gone, list members by position
    FILE.parquet: COLUMN     a column added, gone or retyped (nested fields by name), or its values moved
    FILE.parquet: bytes only neither: the writer moved, not the table
    compile: before X, after Y   an exit status that changed

A digest that follows from a moved file is listed under `digests` as a count, not among the findings. A run that
compiled nothing on one side is refused. The release gate is another tool: `just-dna-compiler sweep`, against the
published wheels. Exit 0: nothing moved; 1: something did, each line named; 2: refused.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterator
from pathlib import Path

import polars as pl

#: A manifest value that restates a file's bytes: it moves whenever the file does, which is said on the file's own line.
_DIGEST_KEYS = {"sha256", "digest", "size", "blake3"}
#: The one value that is the run's and not the code's: two compiles of one tree differ in nothing else.
_RUN_VALUES = {"compilation.compiled_at"}


def leaves(value: object, path: str = "") -> Iterator[tuple[str, object]]:
    """Every scalar of a JSON document by its path; an empty list or object is a value of its own."""
    if isinstance(value, dict) and value:
        for key, inner in value.items():
            yield from leaves(inner, f"{path}.{key}" if path else key)
    elif isinstance(value, list) and value:
        for at, inner in enumerate(value):
            yield from leaves(inner, f"{path}[{at}]")
    else:
        yield path, value


def manifest_moves(before: dict, after: dict) -> tuple[set[str], int]:
    """The paths that differ, list positions folded to `[]`, and how many file digests moved with their files."""
    old, new = dict(leaves(before)), dict(leaves(after))
    moved: set[str] = set()
    digests = 0
    for path in old.keys() | new.keys():
        if path in _RUN_VALUES or (path in old and path in new and old[path] == new[path]):
            continue
        if path.rsplit(".", 1)[-1] in _DIGEST_KEYS:
            digests += 1
            continue
        state = "added" if path not in old else "gone" if path not in new else "moved"
        folded = "".join("[]" if part[:1].isdigit() else part for part in _split_positions(path))
        moved.add(f"manifest {folded} {state}")
    return moved, digests


def _split_positions(path: str) -> list[str]:
    """`a[0].b` as `a`, `0`, `.b`, so a list's position can be told from a key that holds a digit."""
    parts: list[str] = []
    for piece in path.split("["):
        position, bracket, rest = piece.partition("]")
        parts += [position, rest] if bracket and position.isdigit() else [piece]
    return [part for part in parts if part]


def fields(name: str, dtype: pl.DataType) -> Iterator[tuple[str, str]]:
    if isinstance(dtype, pl.List):
        yield from fields(f"{name}[]", dtype.inner)
    elif isinstance(dtype, pl.Struct):
        for field in dtype.fields:
            yield from fields(f"{name}.{field.name}", field.dtype)
    else:
        yield name, str(dtype)


def parquet_moves(before: Path, after: Path) -> set[str]:
    if not before.exists() or not after.exists():
        return {f"{after.name}: file {'added' if after.exists() else 'gone'}"}
    if before.read_bytes() == after.read_bytes():
        return set()
    old, new = pl.read_parquet(before), pl.read_parquet(after)
    old_fields = {k: v for c, t in old.schema.items() for k, v in fields(c, t)}
    new_fields = {k: v for c, t in new.schema.items() for k, v in fields(c, t)}
    moved = {
        f"{after.name}: {key} {old_fields.get(key, 'absent')} -> {new_fields.get(key, 'absent')}"
        for key in old_fields.keys() | new_fields.keys()
        if old_fields.get(key) != new_fields.get(key)
    }
    if old.height != new.height:
        return moved | {f"{after.name}: rows {old.height} -> {new.height}"}
    for column in old.columns:
        if (
            column in new.columns
            and old.schema[column] == new.schema[column]
            and not old[column].equals(new[column])
        ):
            moved.add(f"{after.name}: {column} values moved")
    return moved or {f"{after.name}: bytes only"}


def compile_all(worktree: Path, specs: Path, out: Path) -> dict[str, int]:
    exits: dict[str, int] = {}
    for spec in sorted(p for p in specs.iterdir() if (p / "module_spec.yaml").is_file()):
        with (out / f"{spec.name}.log").open("w") as log:
            exits[spec.name] = subprocess.run(
                [
                    "nice",
                    "-n",
                    "18",
                    "uv",
                    "run",
                    "just-dna-compiler",
                    "compile",
                    str(spec),
                    str(out / spec.name),
                ],
                cwd=worktree,
                stdout=log,
                stderr=subprocess.STDOUT,
            ).returncode
    return exits


def main(argv: list[str]) -> int:
    if len(argv) != 3 or any(arg.startswith("-") for arg in argv):
        print(__doc__)
        return 0 if argv in (["--help"], ["-h"]) else 2
    before_wt, after_wt, out = (Path(arg).resolve() for arg in argv)
    specs = after_wt / "reference_examples"
    if out.exists():
        print(f"compare-builds: {out} exists; give a new folder", file=sys.stderr)
        return 2
    exits: dict[str, dict[str, int]] = {}
    for side, worktree in (("before", before_wt), ("after", after_wt)):
        (out / side).mkdir(parents=True)
        exits[side] = compile_all(worktree, specs, out / side)
        if not any(code == 0 for code in exits[side].values()):
            print(f"compare-builds: {worktree} compiled nothing; read {out / side}/*.log", file=sys.stderr)
            return 2
    moved: dict[str, list[str]] = defaultdict(list)
    digests = compared = 0
    for module, code in exits["after"].items():
        was = exits["before"][module]
        if was != code:
            moved[f"compile: before exit {was}, after exit {code}"].append(module)
        if was or code:
            continue
        compared += 1
        old, new = out / "before" / module, out / "after" / module
        changed, count = manifest_moves(
            json.loads((old / "manifest.json").read_text()), json.loads((new / "manifest.json").read_text())
        )
        digests += count
        for name in {path.name for side in (old, new) for path in side.glob("*.parquet")}:
            changed |= parquet_moves(old / name, new / name)
        for line in changed:
            moved[line].append(module)
    for line, modules in sorted(moved.items()):
        print(f"{line}  |  {len(modules)}: {', '.join(sorted(modules))}")
    print(
        f"compared {compared} of {len(exits['after'])} modules; {len(moved)} kinds of move; {digests} file digests moved"
    )
    return int(bool(moved))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
