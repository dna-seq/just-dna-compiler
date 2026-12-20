"""`.claude/lead-state.py` stamps the lead's notes and lists what a handoff must say that the notes cannot.

The stamp is run on a copy of the real notes, so a rewrite that loses the stamp line's shape goes red here rather than
at the next reset. The handoff is read off a real repository with a locked worktree, because the first version of the
listing dropped the first letter of the first uncommitted path (a stripped porcelain line).
"""

import importlib.util
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


lead_state = _load("lead_state", _ROOT / ".claude" / "lead-state.py")
_NOW = datetime(2026, 12, 20, 1, 2, tzinfo=UTC)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


def test_stamp_rewrites_the_real_notes_line(tmp_path: Path) -> None:
    notes = tmp_path / "LEAD_NOTES.md"
    shutil.copy(_ROOT / "docs" / "seats" / "LEAD_NOTES.md", notes)
    before = notes.read_text()
    assert lead_state.stamp(notes, _NOW)
    after = notes.read_text()
    assert "Last rewritten 2026-12-20 01:02 UTC" in after
    assert lead_state.STAMP.sub("", before) == lead_state.STAMP.sub("", after)


def test_stamp_refuses_notes_without_the_line(tmp_path: Path) -> None:
    notes = tmp_path / "notes.md"
    notes.write_text("# Notes\n\nNo stamp here.\n")
    assert not lead_state.stamp(notes, _NOW)
    assert notes.read_text() == "# Notes\n\nNo stamp here.\n"


def test_handoff_names_a_locked_worktrees_files_whole(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "lead@example.invalid")
    _git(repo, "config", "user.name", "lead")
    notes = repo / "NOTES.md"
    notes.write_text(
        "# N\n\n## In flight\n\n- **RM1 building**\n  detail\n- RM2 waits\n\n## Plan\n\n- not this\n"
    )
    (repo / "code.py").write_text("x = 1\n")
    _git(repo, "add", "NOTES.md", "code.py")
    _git(repo, "commit", "-q", "-m", "start")
    wt = repo / ".worktrees" / "rm1"
    _git(repo, "worktree", "add", "-q", "-b", "build/rm1", str(wt))
    _git(repo, "worktree", "lock", str(wt))
    (wt / "code.py").write_text("x = 2\n")
    (wt / "data" / "interim").mkdir(parents=True)
    (wt / "data" / "interim" / "accept.out").write_text("accept: suite ... green\naccept exit 0\n")
    idle = repo / ".worktrees" / "old"
    _git(repo, "worktree", "add", "-q", "-b", "build/old", str(idle))
    (idle / "code.py").write_text("x = 3\n")

    text = lead_state.handoff(notes, repo, _NOW)

    assert "- `rm1` on `build/rm1` (locked)" in text
    assert "  - uncommitted `code.py`" in text
    assert "  - uncommitted `data/" in text
    assert "  - acceptance: accept exit 0" in text
    assert "(the person's to clean): old" in text
    assert "`old` on" not in text
    assert lead_state.in_flight(notes.read_text()) == ["**RM1 building**", "RM2 waits"]
    assert "- [ ] RM2 waits" in text and "not this" not in text
