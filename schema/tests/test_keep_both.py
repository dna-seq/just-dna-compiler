"""`.claude/keep-both.py` resolves a CHANGELOG or roadmap conflict by keeping both sides, and refuses a block whose two
sides carry the same heading (the retro of 2026-12-20, desk #911: 0.12.1's landing printed RM606's heading twice)."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / ".claude" / "keep-both.py"
_spec = importlib.util.spec_from_file_location("keep_both", _SCRIPT)
assert _spec is not None and _spec.loader is not None
keep_both = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(keep_both)


def _conflict(ours: str, theirs: str) -> str:
    return f"# Roadmap\n\n<<<<<<< HEAD\n{ours}=======\n{theirs}>>>>>>> build/x\n\n## RM1 — after\n"


def test_two_entries_are_kept_ours_first() -> None:
    ours = "## RM2 — ours\n\nBody two.\n"
    theirs = "## RM3 — theirs\n\nBody three.\n"
    resolved = keep_both.resolve(_conflict(ours, theirs))
    assert resolved is not None
    assert "<<<<<<<" not in resolved and ">>>>>>>" not in resolved
    assert resolved.index("## RM2 — ours") < resolved.index("## RM3 — theirs")
    headings = [line for line in resolved.splitlines() if line.startswith("#")]
    assert len(headings) == len(set(headings))


def test_a_heading_on_both_sides_is_refused() -> None:
    heading = "## RM606 — the gwas pass waits on a slow page"
    ours = f"{heading}\n\n**Built** on main.\n"
    theirs = f"{heading}\n\n**Built** on the branch.\n"
    with pytest.raises(keep_both.SharedHeading, match="RM606"):
        keep_both.resolve(_conflict(ours, theirs))


def test_the_refusal_leaves_the_file_as_it_was(tmp_path: Path) -> None:
    heading = "## RM606 — the gwas pass waits on a slow page"
    text = _conflict(f"{heading}\n\nA.\n", f"{heading}\n\nB.\n")
    path = tmp_path / "ROADMAP.md"
    path.write_text(text)
    run = subprocess.run([sys.executable, str(_SCRIPT), str(path)], capture_output=True, text=True)
    assert run.returncode == 2
    assert heading in run.stderr
    assert path.read_text() == text


def _conflict_with_base(ours: str, base: str, theirs: str) -> str:
    return (
        f"# Note\n\n<<<<<<< HEAD\n{ours}||||||| merged common ancestors\n{base}=======\n{theirs}>>>>>>> origin/0.13\n"
        "\n## After\n"
    )


def test_a_line_the_other_side_deleted_from_the_base_stays_deleted() -> None:
    # A build branch keeps a planned line that a landed item deleted on the minor branch; merging the minor in must
    # not revive it (the lead's notes, 2026-12-22: RM613's and RM616's planned lines came back on each such merge).
    planned = "- **RM613**: planned.\n"
    ours = f"{planned}- **RM605**: built here.\n"
    theirs = "- **RM616**: built on the minor.\n"
    resolved = keep_both.resolve(_conflict_with_base(ours, planned, theirs))
    assert resolved is not None
    assert "RM613" not in resolved
    assert "- **RM605**: built here." in resolved and "- **RM616**: built on the minor." in resolved
    assert resolved.index("RM605") < resolved.index("RM616")


def test_a_base_line_both_sides_kept_is_written_once() -> None:
    shared = "- **RM544**: planned.\n"
    resolved = keep_both.resolve(_conflict_with_base(f"{shared}- ours\n", shared, f"{shared}- theirs\n"))
    assert resolved is not None
    assert resolved.count("RM544") == 1
    assert "- ours" in resolved and "- theirs" in resolved


def test_without_a_base_both_sides_are_kept_as_before() -> None:
    resolved = keep_both.resolve(_conflict("- **RM613**: planned.\n- ours\n", "- theirs\n"))
    assert resolved is not None
    assert "RM613" in resolved and "- ours" in resolved and "- theirs" in resolved


def test_a_base_heading_both_sides_kept_is_not_refused() -> None:
    heading = "### Planned surfaces a consumer calls\n"
    resolved = keep_both.resolve(_conflict_with_base(f"{heading}- ours\n", heading, f"{heading}- theirs\n"))
    assert resolved is not None
    assert resolved.count("### Planned surfaces") == 1
