#!/usr/bin/env python3
"""keep-both: resolve every conflict block in the named files by keeping both sides, ours first (desk #488).

    python3 .claude/keep-both.py FILE...

Each build adds an entry at the top of docs/CHANGELOG.md and a paragraph in the minor's roadmap file, so two builds
landed one after the other conflict there with both sides wanted. A block is

    <<<<<<< ours
    ...
    ||||||| base        (only with merge.conflictStyle diff3 or zdiff3; dropped)
    ...
    =======
    ...
    >>>>>>> theirs

and becomes ours' lines, then theirs', with a blank line between when neither side supplies one. Two entries that
should have been one are kept as two: the lead still reads the result before pushing. A malformed block (an opener with no closer) refuses the file, writing nothing.
So does a block whose two sides carry the same markdown heading line: keeping both would print that heading twice, two
anchors colliding and the second entry's paragraphs read as the first's (0.12.1's landing left RM606's heading twice;
the retro of 2026-12-20, desk #911). The refusal names the heading, for the lead to resolve by hand.
With a base section (land-build.sh merges with `merge.conflictStyle=diff3`), a non-blank base line is kept only if
both sides kept it, and then once: a line one side deleted stays deleted. Without it, merging the minor branch into a
build branch revived the planned lines a landed item had deleted from INTEGRATION_0_13 (the lead's notes, 2026-12-22).
Exit 0: every file resolved (or had no block); 2: a file refused, named on stderr.
"""

import sys
from pathlib import Path


class SharedHeading(Exception):
    """Both sides of one conflict block carry this heading line."""


def resolve(text: str) -> str | None:
    out: list[str] = []
    ours: list[str] = []
    base: list[str] = []
    theirs: list[str] = []
    state = "plain"
    for line in text.splitlines(keepends=True):
        if state == "plain":
            if line.startswith("<<<<<<< ") or line.rstrip("\r\n") == "<<<<<<<":
                state, ours, base, theirs = "ours", [], [], []
            else:
                out.append(line)
        elif state == "ours":
            if line.startswith("|||||||"):
                state = "base"
            elif line.rstrip("\r\n") == "=======":
                state = "theirs"
            else:
                ours.append(line)
        elif state == "base":
            if line.rstrip("\r\n") == "=======":
                state = "theirs"
            else:
                base.append(line)
        elif state == "theirs":
            if line.startswith(">>>>>>> ") or line.rstrip("\r\n") == ">>>>>>>":
                ours, theirs = _drop_deleted(ours, base, theirs)
                headings = {h.rstrip("\r\n") for h in ours if h.startswith("#")}
                shared = sorted(headings & {h.rstrip("\r\n") for h in theirs if h.startswith("#")})
                if shared:
                    raise SharedHeading(shared[0])
                if ours and not ours[-1].endswith("\n"):
                    ours[-1] += "\n"
                out.extend(ours)
                if ours and theirs and ours[-1].strip() and theirs[0].strip():
                    out.append("\n")  # two markdown entries stay two paragraphs
                out.extend(theirs)
                state = "plain"
            else:
                theirs.append(line)
    return "".join(out) if state == "plain" else None


def _drop_deleted(ours: list[str], base: list[str], theirs: list[str]) -> tuple[list[str], list[str]]:
    """Each side without the non-blank base lines the other side deleted; a base line both kept stays in ours only."""
    if not base:
        return ours, theirs
    original = {line.rstrip("\r\n") for line in base if line.strip()}
    theirs_lines = {line.rstrip("\r\n") for line in theirs}
    kept_ours = [
        line for line in ours if line.rstrip("\r\n") not in original or line.rstrip("\r\n") in theirs_lines
    ]
    kept_theirs = [line for line in theirs if line.rstrip("\r\n") not in original]
    return kept_ours, kept_theirs


def main(paths: list[str]) -> int:
    status = 0
    for name in paths:
        path = Path(name)
        try:
            resolved = resolve(path.read_text())
        except SharedHeading as shared:
            print(
                f"keep-both: {name}: both sides of a block carry the heading {shared}; left as it was",
                file=sys.stderr,
            )
            status = 2
            continue
        if resolved is None:
            print(f"keep-both: {name}: a conflict block never closes; left as it was", file=sys.stderr)
            status = 2
            continue
        path.write_text(resolved)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
