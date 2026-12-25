#!/usr/bin/env python3
"""split-tables: after a landing merge, find a markdown table a blank line cut in two in the live upgrade notes.

    python3 .claude/split-tables.py DIR

DIR is the worktree holding the landing merge. Every `docs/INTEGRATION_*.md` in DIR's `docs/` root is read whole: a
table row, then a blank line, then another table row that is not a new table's header (the line after it is no
`| --- |` separator) is a split. The rows after the blank line then render as a paragraph. A keep-both merge of two
builds that each appended a row leaves exactly this, and three such splits sat on `origin/0.15` unseen until the lead
grepped for them (2026-12-25, after RM717's landing). Exit 0 when no note has one, 1 with each split named by file and
line, 2 on a usage error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SEPARATOR = re.compile(r"^\|\s*:?-{3,}")
USAGE = "python3 .claude/split-tables.py DIR"


def splits(text: str) -> list[int]:
    """1-based line numbers of the blank lines that cut a table in two."""
    lines = text.splitlines()
    found: list[int] = []
    for index in range(1, len(lines) - 1):
        if (
            lines[index].strip()
            or not lines[index - 1].startswith("|")
            or not lines[index + 1].startswith("|")
        ):
            continue
        after = lines[index + 2] if index + 2 < len(lines) else ""
        if not SEPARATOR.match(after):
            found.append(index + 1)
    return found


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {USAGE}", file=sys.stderr)
        return 2
    docs = Path(argv[1]) / "docs"
    if not docs.is_dir():
        print(f"split-tables: no docs/ in {argv[1]}", file=sys.stderr)
        return 2
    bad = 0
    for note in sorted(docs.glob("INTEGRATION_*.md")):
        for line in splits(note.read_text(encoding="utf-8")):
            print(
                f"split-tables: {note.relative_to(docs.parent)}:{line} a blank line cuts a table in two; delete it, or move the rows after it to the table they belong to"
            )
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
