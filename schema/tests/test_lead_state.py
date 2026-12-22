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


def test_status_reads_branch_merge_tag_and_scope_off_a_real_repository(tmp_path: Path) -> None:
    """One item landed on a closed minor and tagged, one built and merged nowhere, on a repository with an `origin`.

    The closed minor is listed nowhere (main holds its tip), a seat's notes commit never stands for the commit that
    carries an item, and `RM1` never matches `RM10`.
    """
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    repo = tmp_path / "repo"
    _git(tmp_path, "clone", "-q", str(origin), str(repo))
    _git(repo, "config", "user.email", "lead@example.invalid")
    _git(repo, "config", "user.name", "lead")
    _git(repo, "checkout", "-q", "-b", "main")
    docs = repo / "docs"
    docs.mkdir()
    (docs / "RM_TOC_000_099.md").write_text(
        "- ✅ **[RM1](ROADMAP_HISTORY.md#rm1--a)** — **SHIPPED, cut as `v0.2.0`**, owner compiler.\n"
        "- ⏳ **[RM10](ROADMAP.md#rm10--b)** — **open, a minor, 0.3**, owner enricher.\n"
    )
    (docs / "ROADMAP_0_3.md").write_text("| 0.3 | RM10 |\n")
    (docs / "ROADMAP_HISTORY.md").write_text("## RM1 — a\n")
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "start")
    _git(repo, "checkout", "-q", "-b", "0.2")
    _git(repo, "checkout", "-q", "-b", "build/rm1")
    (repo / "one.py").write_text("x = 1\n")
    _git(repo, "add", "one.py")
    _git(repo, "commit", "-q", "-m", "RM1: the first item")
    _git(repo, "checkout", "-q", "0.2")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Land RM1", "build/rm1")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Cut 0.2.0", "0.2")
    _git(repo, "tag", "v0.2.0")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "Lead notes: RM1 and RM10 discussed")
    _git(repo, "checkout", "-q", "-b", "0.3")
    _git(repo, "checkout", "-q", "-b", "build/rm10")
    (repo / "ten.py").write_text("x = 10\n")
    _git(repo, "add", "ten.py")
    _git(repo, "commit", "-q", "-m", "RM10: the tenth item")
    _git(repo, "checkout", "-q", "0.3")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "0.3 opens")
    _git(repo, "push", "-q", "origin", "main", "0.2", "0.3", "build/rm1", "build/rm10", "v0.2.0")
    _git(repo, "fetch", "-q", "origin")

    assert lead_state.trunks(repo) == ["origin/main", "origin/0.3"]

    one = lead_state.status(1, repo)
    assert one.startswith("## RM1: SHIPPED, cut as `v0.2.0` (ROADMAP_HISTORY.md)\n")
    assert "- scope: no scope file names it" in one
    assert "- branch `build/rm1`: merged into main, 0.3, v0.2.0" in one
    assert "- branch `origin/build/rm1`: merged into main, 0.3, v0.2.0" in one
    assert "- main: 2 commit(s), newest" in one and "v0.2.0: Land RM1" in one
    assert "Lead notes" not in one and "rm10" not in one

    ten = lead_state.status(10, repo)
    assert ten.startswith("## RM10: open, a minor, 0.3 (ROADMAP.md)\n")
    assert "- scope: ROADMAP_0_3.md" in ten
    assert "- branch `build/rm10`: merged nowhere, untagged" in ten
    assert "- main: no commit names it" in ten and "- 0.3: no commit names it" in ten

    assert "no index row" in lead_state.status(2, repo)
