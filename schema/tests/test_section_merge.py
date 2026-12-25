"""`.claude/section-merge.py` merges a markdown file three ways by `# `/`## ` section, run on real revisions of a
throwaway repository as a landing runs it. Each test pins one of the four defects an Opus reviewer found on 2026-12-24
(LEAD_NOTES § Retro items), each shown failing on the script before its fix."""

import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / ".claude" / "section-merge.py"
_PATH = "NOTE.md"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def _commit(repo: Path, text: str | None, message: str) -> str:
    """Write NOTE.md (or remove it when `text` is None), commit, and return the commit."""
    target = repo / _PATH
    if text is None:
        if target.exists():
            _git(repo, "rm", "-q", _PATH)
    else:
        target.write_text(text)
        _git(repo, "add", _PATH)
    _git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD").strip()


def _merge(
    tmp_path: Path, base: str | None, ours: str | None, theirs: str | None
) -> subprocess.CompletedProcess[str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "test")
    base_rev = _commit(repo, base, "base")
    ours_rev = _commit(repo, ours, "ours")
    _git(repo, "checkout", "-q", base_rev)
    theirs_rev = _commit(repo, theirs, "theirs")
    return subprocess.run(
        [sys.executable, str(_SCRIPT), base_rev, ours_rev, theirs_rev, _PATH],
        capture_output=True,
        text=True,
        cwd=repo,
    )


def test_one_sided_changes_merge_clean(tmp_path: Path) -> None:
    base = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n"
    ours = "# Note\n\n## A\n\none, ours\n\n## B\n\ntwo\n"
    theirs = "# Note\n\n## A\n\none\n\n## B\n\ntwo, theirs\n"
    run = _merge(tmp_path, base, ours, theirs)
    assert run.returncode == 0, run.stderr
    assert run.stdout == "# Note\n\n## A\n\none, ours\n\n## B\n\ntwo, theirs\n"


def test_an_edit_to_a_section_the_other_side_deleted_is_kept_and_reported(tmp_path: Path) -> None:
    base = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n\n## C\n\nthree\n"
    ours = "# Note\n\n## A\n\none\n\n## B\n\ntwo, edited on ours\n\n## C\n\nthree\n"
    theirs = "# Note\n\n## A\n\none\n\n## C\n\nthree\n"
    run = _merge(tmp_path, base, ours, theirs)
    assert run.returncode == 3
    assert "both changed: ## B" in run.stderr
    assert "two, edited on ours" in run.stdout
    assert run.stdout.index("## A") < run.stdout.index("## B") < run.stdout.index("## C")


def test_a_section_deleted_on_one_side_and_untouched_on_the_other_stays_deleted(tmp_path: Path) -> None:
    base = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n"
    ours = base
    theirs = "# Note\n\n## A\n\none\n"
    run = _merge(tmp_path, base, ours, theirs)
    assert run.returncode == 0, run.stderr
    assert "## B" not in run.stdout


def test_a_heading_inside_a_code_fence_is_not_a_section(tmp_path: Path) -> None:
    # Two blocks carrying the same shell comment: read as headings, they are a duplicate the script refuses.
    fenced = (
        "## A\n\n```bash\n# run it\nls\n```\n\n~~~sh\n# run it\n## not a heading\n~~~\n\nafter the fence\n"
    )
    base = f"# Note\n\n{fenced}\n## B\n\ntwo\n"
    ours = f"# Note\n\n{fenced}\n## B\n\ntwo, ours\n"
    theirs = f"# Note\n\n{fenced.replace('after the fence', 'after the fence, theirs')}\n## B\n\ntwo\n"
    run = _merge(tmp_path, base, ours, theirs)
    assert run.returncode == 0, run.stderr
    assert (
        run.stdout
        == f"# Note\n\n{fenced.replace('after the fence', 'after the fence, theirs')}\n## B\n\ntwo, ours\n"
    )


def test_a_last_section_without_a_final_newline_does_not_join_the_next(tmp_path: Path) -> None:
    base = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n"
    ours = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n\n## D\n\nnew on ours, no newline"
    theirs = "# Note\n\n## A\n\none\n\n## B\n\ntwo\n\n## C\n\nnew on theirs\n"
    run = _merge(tmp_path, base, ours, theirs)
    assert run.returncode == 0, run.stderr
    lines = run.stdout.splitlines()
    assert "new on ours, no newline" in lines
    assert "## C" in lines and "## D" in lines


def test_a_file_new_on_both_sides_merges_against_an_empty_base(tmp_path: Path) -> None:
    ours = "# Note\n\n## A\n\none\n"
    theirs = "# Note\n\n## B\n\ntwo\n"
    run = _merge(tmp_path, None, ours, theirs)
    assert run.returncode == 0, run.stderr
    assert run.stdout == "# Note\n\n## A\n\none\n## B\n\ntwo\n"


def test_a_file_one_side_deleted_unchanged_on_the_other_is_deleted(tmp_path: Path) -> None:
    base = "# Note\n\n## A\n\none\n"
    run = _merge(tmp_path, base, base, None)
    assert run.returncode == 0, run.stderr
    assert run.stdout == ""
