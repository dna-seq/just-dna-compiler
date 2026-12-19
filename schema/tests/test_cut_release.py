"""`.claude/cut-release.py` writes a release cut's skeletons; nothing it marks for a person may reach `main` unfilled.

The script (desk #627) does the mechanical half of a cut and marks every sentence a person must write with
`<!-- cut-release: fill -->`. Some of what it marks already fails a guard of its own: a `**Residuals**` line to fill
fails `test_closure_residuals.py`. A CHANGELOG bullet, a record's closing paragraph or a roadmap preamble fails
nothing, and the docs site renders an HTML comment as nothing at all. That is why the marker has a test of its own:
an unfilled skeleton is red here, the same day, on every surface CI reads.

The pure helpers are pinned beside it. The residuals grammar must agree with `test_closure_residuals.py`'s M1,
since the script decides from it whether a build's own `**Residuals**` paragraph can stand or is renamed. A section
must end at the next heading of its level *or higher*, or an item moved out of `ROADMAP.md` would carry the next
`# ` block with it. The whole stage was checked by replaying the 0.10.0 and 0.11.0 closes at the commits before
them; that replay is in the lead's notes, not here, because it needs the history of this repository and the suite
runs on checkouts that may be shallow.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / ".claude" / "cut-release.py"
_spec = importlib.util.spec_from_file_location("cut_release", _SCRIPT)
assert _spec is not None and _spec.loader is not None
cut_release = importlib.util.module_from_spec(_spec)
sys.modules["cut_release"] = cut_release  # a dataclass resolves its module through sys.modules
_spec.loader.exec_module(cut_release)

_SELF = {".claude/cut-release.py", "schema/tests/test_cut_release.py"}


def test_no_tracked_file_carries_an_unfilled_skeleton() -> None:
    tracked = subprocess.run(
        ["git", "-C", str(_ROOT), "ls-files"], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert "docs/CHANGELOG.md" in tracked, "the walk saw no tracked files"
    left = []
    for name in tracked:
        path = _ROOT / name
        if name in _SELF or path.suffix not in {".md", ".yml", ".py", ".toml"} or not path.is_file():
            continue
        for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if cut_release.MARK in line:
                left.append(f"{name}:{number}")
    assert not left, (
        "a cut skeleton left unfilled (python3 .claude/cut-release.py check lists them):\n" + "\n".join(left)
    )


def test_the_residuals_grammar_is_the_closure_tests_m1() -> None:
    accepted = [
        "none",
        "RM509",
        "RM509 · RM510",
        "won't fix — callers act on exit codes, never on text",
        "RM512 · won’t fix — the registry performs the fold, not this tier",
    ]
    refused = [
        "none.",
        "The historical entries still lack registered assertion pins.",
        "won't fix — too short",
        "RM509, RM510",
        "",
        cut_release.MARK,
    ]
    assert [c for c in accepted if not cut_release.residuals_grammar(c)] == []
    assert [c for c in refused if cut_release.residuals_grammar(c)] == []


def test_a_prose_residuals_paragraph_is_renamed_and_a_grammatical_one_kept() -> None:
    prose = "## RM1 — a thing\n\n**Severity** low\n\n**Residuals** The build left the docs half.\n\nBody.\n"
    marked = cut_release.mark_shipped(prose, "0.11.0", "2026-12-10")
    assert "**What the build recorded as left.** The build left the docs half." in marked
    assert f"**Residuals** {cut_release.MARK}" in marked
    assert marked.count("**Residuals**") == 1

    grammatical = "## RM2 — another\n\n**SHIPPED 2026-12-07.**\n\n**Residuals** none\n\nBody.\n"
    assert cut_release.mark_shipped(grammatical, "0.11.0", "2026-12-10") == grammatical
    # Applied twice, a marked section gains nothing more: a re-run never stacks a second line.
    assert cut_release.mark_shipped(marked, "0.11.0", "2026-12-10") == marked


def test_a_section_ends_at_the_next_heading_of_its_level_or_higher() -> None:
    text = "# Title\n\nlead\n\n## RM1 — one\n\nbody one\n\n# Another block\n\n## RM2 — two\n\nbody two\n"
    lead, sections, order = cut_release.rm_sections(text)
    assert order == ["RM1", "RM2"]
    assert "# Another block" not in sections["RM1"]
    assert "# Another block" in lead
    assert "".join([lead, *sections.values()]) != ""
    assert sorted("".join(chunk for _, chunk in cut_release.split_blocks(text, "##"))) == sorted(text)


def test_check_refuses_a_notes_file_that_is_not_there(tmp_path: Path) -> None:
    """A mistyped path once read as finished notes: "no cut-release marker left", exit 0."""
    notes = tmp_path / "v0.0.0-notes.md"
    assert cut_release.main(["check", "--notes", str(notes)]) == 2
    notes.write_text("\n")
    assert cut_release.main(["check", "--notes", str(notes)]) == 2, "an empty file is not finished notes"
    notes.write_text("Filled.\n")
    assert cut_release.main(["check", "--notes", str(notes)]) == 0
    notes.write_text(f"{cut_release.MARK}\n")
    assert cut_release.main(["check", "--notes", str(notes)]) == 1
