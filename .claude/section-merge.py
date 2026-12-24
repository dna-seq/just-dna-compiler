#!/usr/bin/env python3
"""section-merge: three-way merge of a markdown file by `# `/`## ` section, for what keep-both.py refuses.

    python3 .claude/section-merge.py BASE OURS THEIRS PATH > merged.md   (revs; BASE is `git merge-base`)


A section changed on one side only takes that side; one deleted on one side and unchanged on the other is deleted;
one changed on both sides differently is reported on stderr and ours is kept (exit 3). Order follows theirs, with
sections new on ours placed after the section that precedes them in ours.
"""

import subprocess
import sys


def sections(text: str) -> tuple[str, list[tuple[str, str]]]:
    head, out, key, buf = [], [], None, []
    for line in text.splitlines(keepends=True):
        if line.startswith(("# ", "## ")):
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
        if oh == th or oh == bh:
            return th
        if th == bh:
            return oh
        print("both changed: (preamble)", file=sys.stderr)
        rc = 3
        return oh

    order = [k for k, _ in t]
    okeys = [k for k, _ in o]
    for i, k in enumerate(okeys):
        if k in td or k in bd:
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
