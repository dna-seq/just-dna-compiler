#!/usr/bin/env python3
"""built-under: after a landing merge, check that each `**Built` paragraph it added sits under its own item's heading.

    python3 .claude/built-under.py DIR BRANCH

DIR is the worktree holding the landing merge at HEAD; BRANCH is the build branch it merged (`build/rm562r23`,
`build/rm611-615`). Every line the merge added to `docs/ROADMAP.md` (HEAD against its first parent) that opens with
`**Built` is placed under the nearest `## RMn` heading above it in the merged file; that number must be one the branch
names (each `-`-separated part after `rm`, its leading digits: `rm562r23` is 562, `rm611-615` is 611 and 615). A
keep-both of two neighbouring entries once left a Built paragraph under the item above its own (desk #911, retro item
2), and nothing but reading the file found it. Exit 0 when every added paragraph is home (or none was added, or the
branch names no item); 1 with each misplaced one named; 2 on a usage error.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROADMAP = "docs/ROADMAP.md"
HEADING = re.compile(r"^## RM(\d+)\b")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def items(branch: str) -> set[int]:
    """The item numbers a build branch names, or an empty set when it names none."""
    found = re.search(r"(?:^|/)rm([0-9][0-9a-z-]*)$", branch)
    if found is None:
        return set()
    return {int(m.group(0)) for part in found.group(1).split("-") if (m := re.match(r"\d+", part))}


def added_lines(diff: str) -> list[int]:
    """1-based line numbers, in the new file, of the lines a `-U0` diff adds."""
    numbers: list[int] = []
    for line in diff.splitlines():
        if (hunk := HUNK.match(line)) is not None:
            start, count = int(hunk.group(1)), int(hunk.group(2) or "1")
            numbers.extend(range(start, start + count))
    return numbers


def misplaced(text: str, added: list[int], own: set[int]) -> list[tuple[int, int | None]]:
    """(line, the item heading above it or None) for each added `**Built` line not under one of `own`."""
    lines = text.splitlines()
    wrong: list[tuple[int, int | None]] = []
    for number in added:
        if number > len(lines) or not lines[number - 1].startswith("**Built"):
            continue
        above = next(
            (int(m.group(1)) for line in reversed(lines[: number - 1]) if (m := HEADING.match(line))), None
        )
        if above not in own:
            wrong.append((number, above))
    return wrong


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.stderr.write(__doc__ or "")
        return 2
    root, branch = Path(argv[0]), argv[1]
    own = items(branch)
    if not own:
        return 0
    diff = subprocess.run(
        ["git", "-C", str(root), "diff", "-U0", "HEAD^1", "HEAD", "--", ROADMAP],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    wrong = misplaced((root / ROADMAP).read_text(), added_lines(diff), own)
    names = ", ".join(f"RM{n}" for n in sorted(own))
    for line, above in wrong:
        where = f"under RM{above}" if above is not None else "under no item"
        sys.stdout.write(f"{ROADMAP}:{line}: a Built paragraph {branch} added sits {where}, not {names}\n")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
