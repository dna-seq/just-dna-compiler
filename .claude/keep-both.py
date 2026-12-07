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
Exit 0: every file resolved (or had no block); 2: a file refused, named on stderr.
"""

import sys
from pathlib import Path


def resolve(text: str) -> str | None:
    out: list[str] = []
    ours: list[str] = []
    theirs: list[str] = []
    state = "plain"
    for line in text.splitlines(keepends=True):
        if state == "plain":
            if line.startswith("<<<<<<< ") or line.rstrip("\r\n") == "<<<<<<<":
                state, ours, theirs = "ours", [], []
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
        elif state == "theirs":
            if line.startswith(">>>>>>> ") or line.rstrip("\r\n") == ">>>>>>>":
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


def main(paths: list[str]) -> int:
    status = 0
    for name in paths:
        path = Path(name)
        resolved = resolve(path.read_text())
        if resolved is None:
            print(f"keep-both: {name}: a conflict block never closes; left as it was", file=sys.stderr)
            status = 2
            continue
        path.write_text(resolved)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
