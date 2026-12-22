#!/usr/bin/env python3
"""lead-state: stamp the lead's notes and draft a handoff from the clone's live state (desk #896, retro item 1).

    python3 .claude/lead-state.py stamp [NOTES]
    python3 .claude/lead-state.py handoff [NOTES]
    python3 .claude/lead-state.py status RMn [RMn ...]

`stamp` rewrites the notes' `Last rewritten YYYY-MM-DD HH:MM UTC` to the clock's UTC time, the one line a rewrite
used to stamp by hand (and once stamped from a local clock). `handoff` prints a markdown skeleton for `hand.sh`: what
the notes cannot say because it is live, read off the clone now, then each top-level bullet of the notes' `## In
flight` as a line to confirm or strike. Live state is every locked worktree under `.worktrees/` (the unlocked
ones with uncommitted files are named on one line): its branch, the commits not on `origin`, the uncommitted paths, the last line of a Codex build's
log and of an acceptance; then the stash entries. NOTES defaults to `docs/seats/LEAD_NOTES.md`. It writes nothing but
the stamp. Exit 0; 2 when the notes or their stamp line are missing.

`status` answers, per item, where it stands in git (desk #911, retro item 4): its index row's state and the page its
link points at (`ROADMAP.md` open, `ROADMAP_HISTORY.md` shipped), the scope files in `docs/` that name it, each
`build/rm<N>...` branch local or on `origin` with the trunks (`main`, the open minor branches) it is merged into and the
first `v` tag that carries its tip, and the newest commit on each trunk whose subject names it, a seat's notes commit
excepted, with its tag. It reads `origin/*` as last fetched, so fetch first. Exit 0; 2 on an argument that is no `RMn`.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_NOTES = ROOT / "docs" / "seats" / "LEAD_NOTES.md"
#: Uncommitted paths listed per worktree; the rest are counted.
SHOWN = 8
STAMP = re.compile(r"Last rewritten \d{4}-\d{2}-\d{2} \d{2}:\d{2} UTC")


def git(*args: str, cwd: Path = ROOT) -> str:
    """One git command's stdout without its trailing newline (porcelain lines start with a space); empty on a failure."""
    done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False)
    return done.stdout.rstrip("\n") if done.returncode == 0 else ""


def stamp(notes: Path, now: datetime) -> bool:
    """Rewrite the first stamp line to `now`; False when the notes carry none."""
    text = notes.read_text()
    stamped, count = STAMP.subn(f"Last rewritten {now:%Y-%m-%d %H:%M} UTC", text, count=1)
    if count == 0:
        return False
    notes.write_text(stamped)
    return True


def worktrees(root: Path) -> list[tuple[Path, str, bool]]:
    """(path, branch, locked) for every worktree under `root/.worktrees`, from `git worktree list --porcelain`."""
    found: list[tuple[Path, str, bool]] = []
    for block in git("worktree", "list", "--porcelain", cwd=root).split("\n\n"):
        fields: dict[str, str] = {}
        for line in block.splitlines():
            key, _, value = line.partition(" ")
            fields[key] = value
        path = Path(fields.get("worktree", ""))
        if (root / ".worktrees") in path.parents:
            branch = fields.get("branch", "(detached)").removeprefix("refs/heads/")
            found.append((path, branch, "locked" in fields))
    return found


def last_line(path: Path) -> str | None:
    """The last non-empty line of a text file, or None when it is absent or empty."""
    if not path.is_file():
        return None
    lines = [line for line in path.read_text(errors="replace").splitlines() if line.strip()]
    return lines[-1] if lines else None


def build_log(wt: Path) -> Path | None:
    """The Codex build log `codex-build.sh run` pointed `data/interim/codex-out` at, when the pointer is there."""
    pointer = last_line(wt / "data" / "interim" / "codex-out")
    return Path(pointer) / "codex-build.log" if pointer else None


def in_flight(notes_text: str) -> list[str]:
    """The first line of each top-level bullet under `## In flight`, up to the next `## ` heading."""
    section = notes_text.partition("\n## In flight\n")[2].partition("\n## ")[0]
    return [line[2:].strip() for line in section.splitlines() if line.startswith("- ")]


def handoff(notes: Path, root: Path, now: datetime) -> str:
    """The skeleton: live state first, then the notes' in-flight bullets to confirm."""
    out = [f"# Lead handoff, {now:%Y-%m-%d %H:%M} UTC", "", "## Live state (read off the clone)", ""]
    unlocked_dirty: list[str] = []
    for path, branch, locked in worktrees(root):
        dirty = git("status", "--porcelain", cwd=path).splitlines()
        if not locked:
            if dirty:
                unlocked_dirty.append(path.name)
            continue
        ahead = git("rev-list", "--count", f"origin/{branch}..{branch}", cwd=path) or "no upstream"
        out.append(f"- `{path.name}` on `{branch}`{' (locked)' if locked else ''}: unpushed {ahead}")
        out.extend(f"  - uncommitted `{line[3:]}`" for line in dirty[:SHOWN])
        if len(dirty) > SHOWN:
            out.append(f"  - and {len(dirty) - SHOWN} more uncommitted")
        log = build_log(path)
        if log is not None:
            out.append(f"  - Codex build: {last_line(log) or 'no log line'} ({log})")
        if (accept := last_line(path / "data" / "interim" / "accept.out")) is not None:
            out.append(f"  - acceptance: {accept}")
    if unlocked_dirty:
        out.append(
            f"- unlocked with uncommitted files (the person's to clean): {', '.join(sorted(unlocked_dirty))}"
        )
    stashes = git("stash", "list", cwd=root).splitlines()
    out.extend(["", "## Stashes (never dropped by a seat)", ""])
    out.extend(f"- `{s}`" for s in stashes) if stashes else out.append("- none")
    out.extend(["", "## In flight per the notes: confirm or strike each", ""])
    out.extend(f"- [ ] {line}" for line in in_flight(notes.read_text()))
    return "\n".join(out) + "\n"


ITEM = re.compile(r"RM(\d+)")
#: A seat's own notes commit names items it only reports on: never the commit that carries one.
NOTES_SUBJECT = re.compile(r"^\w+ notes\b")


def trunks(root: Path) -> list[str]:
    """`origin/main` and every open minor branch on `origin` (`origin/0.13`), as last fetched.

    A minor branch is open while `main` does not hold its tip: a cut merges it into `main`, and the branch stays on
    `origin` after that as a closed record.
    """
    remote = git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/", cwd=root).splitlines()
    if "origin/main" not in remote:
        return []
    minors = [r for r in remote if re.fullmatch(r"origin/\d+\.\d+", r)]
    minors.sort(key=lambda r: tuple(int(n) for n in r.removeprefix("origin/").split(".")))
    return ["origin/main", *(r for r in minors if not is_ancestor(r, "origin/main", root))]


def is_ancestor(commit: str, of: str, root: Path) -> bool:
    """Whether `commit` is in the history of `of`."""
    done = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", commit, of], check=False)
    return done.returncode == 0


def first_tag(commit: str, root: Path) -> str:
    """The oldest `v` tag whose history holds `commit`, or `untagged`."""
    tags = git("tag", "--contains", commit, "--sort=creatordate", "--list", "v*", cwd=root).splitlines()
    return tags[0] if tags else "untagged"


def index_row(number: int, root: Path) -> str:
    """The item's state in its `RM_TOC_*` page and the roadmap page it links to, or `no index row`."""
    row = re.compile(rf"^- \S+ \*\*\[RM{number}\]\((\w+)\.md#[^)]*\)\*\* — \*\*([^*]+)\*\*")
    for page in sorted((root / "docs").glob("RM_TOC_*.md")):
        for line in page.read_text().splitlines():
            if (found := row.match(line)) is not None:
                return f"{found.group(2).strip()} ({found.group(1)}.md)"
    return "no index row"


def status(number: int, root: Path) -> str:
    """The item's lines: its index row, its scope files, its build branches, its newest commits on each trunk."""
    name = f"RM{number}"
    word = re.compile(rf"\b{name}\b")
    out = [f"## {name}: {index_row(number, root)}"]
    scopes = sorted(
        p.name
        for p in (root / "docs").glob("ROADMAP_*.md")
        if p.name != "ROADMAP_HISTORY.md" and word.search(p.read_text())
    )
    out.append(f"- scope: {', '.join(scopes) if scopes else 'no scope file names it'}")
    on_trunks = trunks(root)
    branch = re.compile(rf"^(origin/)?build/rm{number}(\D.*)?$")
    refs = git(
        "for-each-ref",
        "--format=%(refname:short)",
        "refs/heads/build/",
        "refs/remotes/origin/build/",
        cwd=root,
    )
    branches = [r for r in refs.splitlines() if branch.match(r)]
    for ref in branches:
        merged = [t.removeprefix("origin/") for t in on_trunks if is_ancestor(ref, t, root)]
        where = f"merged into {', '.join(merged)}" if merged else "merged nowhere"
        out.append(f"- branch `{ref}`: {where}, {first_tag(ref, root)}")
    if not branches:
        out.append("- branch: none")
    for trunk in on_trunks:
        log = git("log", trunk, "--format=%h %s", f"--grep={name}", cwd=root).splitlines()
        hits = [line for line in log if word.search(line) and not NOTES_SUBJECT.match(line.partition(" ")[2])]
        if hits:
            sha, _, subject = hits[0].partition(" ")
            out.append(
                f"- {trunk.removeprefix('origin/')}: {len(hits)} commit(s), newest {sha} {first_tag(sha, root)}: {subject}"
            )
        else:
            out.append(f"- {trunk.removeprefix('origin/')}: no commit names it")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    if argv and argv[0] == "status":
        numbers = [ITEM.fullmatch(a) for a in argv[1:]]
        if not numbers or None in numbers:
            sys.stderr.write(__doc__ or "")
            return 2
        sys.stdout.write("\n".join(status(int(m.group(1)), ROOT) for m in numbers if m is not None))
        return 0
    if not argv or argv[0] not in {"stamp", "handoff"} or len(argv) > 2:
        sys.stderr.write(__doc__ or "")
        return 2
    notes = Path(argv[1]) if len(argv) == 2 else DEFAULT_NOTES
    if not notes.is_file():
        sys.stderr.write(f"no notes at {notes}\n")
        return 2
    now = datetime.now(UTC)
    if argv[0] == "stamp":
        if not stamp(notes, now):
            sys.stderr.write(f"{notes} has no 'Last rewritten ... UTC' line\n")
            return 2
        sys.stdout.write(f"stamped {notes} {now:%Y-%m-%d %H:%M} UTC\n")
        return 0
    sys.stdout.write(handoff(notes, ROOT, now))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
