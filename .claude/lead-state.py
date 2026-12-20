#!/usr/bin/env python3
"""lead-state: stamp the lead's notes and draft a handoff from the clone's live state (desk #896, retro item 1).

    python3 .claude/lead-state.py stamp [NOTES]
    python3 .claude/lead-state.py handoff [NOTES]

`stamp` rewrites the notes' `Last rewritten YYYY-MM-DD HH:MM UTC` to the clock's UTC time, the one line a rewrite
used to stamp by hand (and once stamped from a local clock). `handoff` prints a markdown skeleton for `hand.sh`: what
the notes cannot say because it is live, read off the clone now, then each top-level bullet of the notes' `## In
flight` as a line to confirm or strike. Live state is every locked worktree under `.worktrees/` (the unlocked
ones with uncommitted files are named on one line): its branch, the commits not on `origin`, the uncommitted paths, the last line of a Codex build's
log and of an acceptance; then the stash entries. NOTES defaults to `docs/seats/LEAD_NOTES.md`. It writes nothing but
the stamp. Exit 0; 2 when the notes or their stamp line are missing.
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


def main(argv: list[str]) -> int:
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
