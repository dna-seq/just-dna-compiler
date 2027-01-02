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

import pytest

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


_CHANGELOG = """# Changelog

## 2026-12-19 — RM2: a second thing works (a minor, for 0.13)

## 2026-12-19 — 0.13 review round 1, K1: a finding fixed (a minor, for 0.13)

## 2026-12-18 — S9: a page reads better (docs only)

## 2026-12-17 — RM1, repair 1: a thing works (a patch, for 0.13.0)

## 2026-12-16 — RM7: an older release's item (a minor, for 0.12)
"""


def test_coverage_reads_only_the_releases_entries_by_item_id_then_finding_code() -> None:
    """The retro of 2026-12-19 (b): RM563's line was missing from the 0.13 note until two later builds flagged it."""
    keys = [k for _, ks in cut_release.release_entries(_CHANGELOG, "0.13") for k in ks]
    assert sorted(keys) == ["K1", "RM1", "RM2"], "docs-only and other releases' entries are not read"
    note = "RM1 changed the reader. K1 too."
    assert [line.split(":")[0] for line in cut_release.uncovered(_CHANGELOG, note, "0.13")] == ["RM2"]
    assert cut_release.uncovered(_CHANGELOG, note + "\n<!-- no-integration: RM2: text only -->", "0.13") == []


def test_coverage_needs_a_reason_and_a_whole_id() -> None:
    """An exemption with no reason exempts nothing, a comment does not name what it exempts, and RM12 is not RM1."""
    assert cut_release.uncovered(_CHANGELOG, "RM12 and RM22. K1. <!-- no-integration: RM2: -->", "0.13") == [
        "RM2: 2026-12-19 — RM2: a second thing works (a minor, for 0.13)",
        "RM1: 2026-12-17 — RM1, repair 1: a thing works (a patch, for 0.13.0)",
    ]
    assert cut_release.uncovered(
        _CHANGELOG, "<!-- no-integration: RM1: a patch with no reader change --> K1", "0.13"
    ) == ["RM2: 2026-12-19 — RM2: a second thing works (a minor, for 0.13)"]


def test_coverage_refuses_a_release_it_cannot_check() -> None:
    """No note, or no entry for the release, is a refusal (exit 2), never a green 'everything is named'."""
    assert cut_release.main(["coverage", "9.98.0"]) == 2


_FIRST_SEEN_TEXT = (
    '_UNCUT = "0.4.0"\n\n_RELEASES: frozenset[str] = frozenset(\n    {\n'
    '        "0.3.0",\n        "0.3.1",\n        _UNCUT,\n    }\n)\n'
)
_ENRICHER_TEXT = (
    "_RELEASES = tuple(\n    Version(0, minor, patch)\n    for minor, last_patch in (\n"
    "        (3, 1),\n        (4, 0),\n    )\n    for patch in range(last_patch + 1)\n)\n"
)


def test_prep_lists_a_patch_and_a_minor_in_the_enrichers_releases_and_skips_none() -> None:
    patched = cut_release.enricher_releases(_ENRICHER_TEXT, "0.4.1")
    assert "        (3, 1),\n        (4, 1),\n    )\n" in patched
    assert (
        cut_release.enricher_releases(patched, "0.4.1") == patched
    )  # applied once, a second prep writes nothing
    assert "        (4, 1),\n        (5, 0),\n    )\n" in cut_release.enricher_releases(patched, "0.5.0")
    for skipped in ("0.4.3", "0.6.0", "1.0.0"):
        with pytest.raises(cut_release.Refused):
            cut_release.enricher_releases(patched, skipped)
    with pytest.raises(cut_release.Refused):  # a comment in the table would be lost by the rewrite
        cut_release.enricher_releases(
            _ENRICHER_TEXT.replace("        (4, 0),", "        # note\n        (4, 0),"), "0.4.1"
        )


def test_prep_lists_the_release_in_first_seen_before_the_uncut_entry() -> None:
    every = ["just-dna-format", "just-dna-compiler", "just-dna-enricher"]
    minor = cut_release.first_seen_list(_FIRST_SEEN_TEXT, "0.4.0", every, "2027-01-01")
    assert '        # Cut 2027-01-01 (a tic minor).\n        "0.4.0",\n        _UNCUT,\n' in minor
    patch = cut_release.first_seen_list(minor, "0.4.2", every[2:], "2027-01-02")
    assert (
        "        # The second patch after 0.4.0, cut on `main` 2027-01-02; it moved the enricher alone.\n"
        '        "0.4.2",\n        _UNCUT,\n'
    ) in patch
    assert cut_release.first_seen_list(patch, "0.4.2", every, "2027-01-03") == patch
    assert "it moved the compiler and the enricher." in cut_release.first_seen_list(
        patch, "0.4.3", every[1:], "d"
    )
    assert "it moved all three packages." in cut_release.first_seen_list(patch, "0.4.3", every, "d")
    with pytest.raises(cut_release.Refused, match="not the open minor"):
        cut_release.first_seen_list(_FIRST_SEEN_TEXT, "0.5.0", every, "2027-01-01")


def test_uncut_names_the_opening_minor_and_keeps_the_one_it_named() -> None:
    opened = cut_release.first_seen_uncut(_FIRST_SEEN_TEXT, "0.5.0")
    assert '_UNCUT = "0.5.0"\n' in opened and '        "0.4.0",\n        _UNCUT,\n' in opened
    assert cut_release.first_seen_uncut(opened, "0.5.0") == opened
    assert opened.count('"0.4.0"') == 1
    for wrong in ("0.5.1", "0.4.0"):
        with pytest.raises(cut_release.Refused):
            cut_release.first_seen_uncut(opened, wrong)


def test_the_release_lists_still_have_the_shape_prep_rewrites() -> None:
    """The two helpers match text in files other work edits; run over the real files they must move both, for the
    patch after the enricher's own version, and what they write must still be Python."""
    enricher = cut_release.pkg_versions()["just-dna-enricher"]
    major, minor, patch = cut_release.parse_version(enricher)
    following = f"{major}.{minor}.{patch + 1}"
    records = cut_release._DERIVATION_RECORDS.read_text()
    first_seen = cut_release._FIRST_SEEN.read_text()
    assert cut_release.enricher_releases(records, enricher) == records, (
        "the enricher's own version is not listed"
    )
    moved = cut_release.enricher_releases(records, following)
    assert f"        ({minor}, {patch + 1}),\n" in moved and moved != records
    compile(moved, "derivation_records.py", "exec")
    listed = cut_release.first_seen_list(first_seen, following, ["just-dna-enricher"], "2027-01-02")
    assert f'        "{following}",\n        _UNCUT,\n' in listed
    compile(listed, "test_first_seen.py", "exec")
    opening = cut_release.first_seen_uncut(first_seen, f"{major}.{minor + 1}.0")
    assert f'_UNCUT = "{major}.{minor + 1}.0"\n' in opening
    compile(opening, "test_first_seen.py", "exec")
