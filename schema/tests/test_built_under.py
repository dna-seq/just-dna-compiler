"""`.claude/built-under.py` finds a landed `**Built` paragraph that sits under another item's heading.

Run on a real landing merge in a throwaway repository, as `land-build.sh` runs it: a keep-both of two neighbouring
entries once left one item's Built paragraph under the item above it (desk #911, retro item 2), and the check has to
read the merge's own added lines, not every Built paragraph in the file.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / ".claude" / "built-under.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


built_under = _load("built_under", _SCRIPT)

_ROADMAP = "# Roadmap\n\n## RM10 — ten\n\nText of ten.\n\n**Built (2026-12-01).** Ten's old paragraph.\n\n## RM12 — twelve\n\nText of twelve.\n"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


def _land(tmp_path: Path, roadmap_on_branch: str) -> Path:
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "lead@example.invalid")
    _git(repo, "config", "user.name", "lead")
    (repo / "docs" / "ROADMAP.md").write_text(_ROADMAP)
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "start")
    _git(repo, "checkout", "-q", "-b", "build/rm12r2")
    (repo / "docs" / "ROADMAP.md").write_text(roadmap_on_branch)
    _git(repo, "commit", "-q", "-am", "RM12: built")
    _git(repo, "checkout", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "--no-edit", "build/rm12r2")
    return repo


def _run(repo: Path, branch: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(_SCRIPT), str(repo), branch], capture_output=True, text=True, check=False
    )


def test_items_read_every_number_a_branch_names() -> None:
    assert built_under.items("build/rm562r23") == {562}
    assert built_under.items("build/rm611-615") == {611, 615}
    assert built_under.items("build/rm544p1") == {544}
    assert built_under.items("cut/0.12.3") == set()


def test_a_built_paragraph_under_its_own_item_passes(tmp_path: Path) -> None:
    home = _ROADMAP + "\n**Built (2026-12-22).** Twelve's paragraph.\n"
    done = _run(_land(tmp_path, home), "build/rm12r2")
    assert done.returncode == 0, done.stdout
    assert done.stdout == ""


def test_a_built_paragraph_under_the_item_above_is_named(tmp_path: Path) -> None:
    astray = _ROADMAP.replace(
        "Ten's old paragraph.\n", "Ten's old paragraph.\n\n**Built (2026-12-22).** Twelve's paragraph.\n"
    )
    repo = _land(tmp_path, astray)
    done = _run(repo, "build/rm12r2")
    assert done.returncode == 1
    line = astray.splitlines().index("**Built (2026-12-22).** Twelve's paragraph.") + 1
    assert (
        done.stdout
        == f"docs/ROADMAP.md:{line}: a Built paragraph build/rm12r2 added sits under RM10, not RM12\n"
    )
    # Ten's own older paragraph is not this merge's, so it is never reported, under RM10 or anywhere.
    assert done.stdout.count("\n") == 1
    # A branch that names no item is not checked.
    assert _run(repo, "cut/0.12.3").returncode == 0
