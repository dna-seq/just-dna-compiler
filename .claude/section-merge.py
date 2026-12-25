#!/usr/bin/env python3
"""section-merge: three-way merge of a markdown file by `# `/`## ` section, for what keep-both.py refuses.

    python3 .claude/section-merge.py BASE OURS THEIRS PATH > merged.md   (revs; BASE is `git merge-base`)


A section changed on one side only takes that side; one deleted on one side and unchanged on the other is deleted;
one changed on both sides differently, or edited on one side and deleted on the other, is reported on stderr and the
surviving text kept (exit 3). Order follows theirs, with sections theirs lacks placed after the section that precedes
them in ours. A `#` line inside a fenced code block is not a heading; a file absent at a revision reads as empty; every
section ends in a newline, so a last section without one cannot join the next.
"""

import subprocess
import sys


def sections(text: str) -> tuple[str, list[tuple[str, str]]]:
    head, out, key, buf = [], [], None, []
    fence: str | None = None
    if text and not text.endswith("\n"):
        text += "\n"
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        heading = fence is None and line.startswith(("# ", "## "))
        if fence is None and stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
        elif fence is not None and stripped.startswith(fence):
            fence = None
        if heading:
            if key is None:
                head = buf
            else:
                out.append((key, "".join(buf)))
            key, buf = line.rstrip("\n"), [line]
        else:
            buf.append(line)
    if key is None:
        return "".join(buf), []
    out.append((key, "".join(buf)))
    return "".join(head), out


def show(rev: str, path: str) -> str:
    """The file at `rev`, or empty where the revision does not carry it (added or deleted on one side)."""
    if subprocess.run(["git", "cat-file", "-e", f"{rev}:{path}"], capture_output=True).returncode != 0:
        subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"], capture_output=True, check=True
        )
        return ""
    return subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, check=True).stdout


def main() -> int:
    base_rev, ours_rev, theirs_rev, path = sys.argv[1:5]
    bh, b = sections(show(base_rev, path))
    oh, o = sections(show(ours_rev, path))
    th, t = sections(show(theirs_rev, path))
    for name, secs in (("base", b), ("ours", o), ("theirs", t)):
        keys = [k for k, _ in secs]
        if len(keys) != len(set(keys)):
            dup = sorted({k for k in keys if keys.count(k) > 1})
            print(f"{name}: duplicate headings {dup}", file=sys.stderr)
            return 2
    bd, od, td = dict(b), dict(o), dict(t)
    rc = 0

    def pick(key: str) -> str | None:
        nonlocal rc
        bv, ov, tv = bd.get(key), od.get(key), td.get(key)
        if ov == tv:
            return ov
        if ov == bv:
            return tv
        if tv == bv:
            return ov
        print(f"both changed: {key}", file=sys.stderr)
        rc = 3
        return ov if ov is not None else tv

    def head_pick() -> str:
        nonlocal rc
        if oh in (th, bh):
            return th
        if th == bh:
            return oh
        print("both changed: (preamble)", file=sys.stderr)
        rc = 3
        return oh

    order = [k for k, _ in t]
    okeys = [k for k, _ in o]
    for i, k in enumerate(okeys):
        if k in td:
            continue
        prev = next((okeys[j] for j in range(i - 1, -1, -1) if okeys[j] in order), None)
        order.insert(order.index(prev) + 1 if prev else 0, k)
    out = [head_pick()]
    for k in order:
        v = pick(k)
        if v is not None:
            out.append(v)
    sys.stdout.write("".join(out))
    return rc


if __name__ == "__main__":
    sys.exit(main())
