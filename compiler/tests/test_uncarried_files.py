"""RM678/RM729 — one notice per group of local files, without changing what a spec means or ships."""

import logging
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.cli import app
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.layout import (
    DERIVED_SUBDIR,
    DRAFT_ROWS_CSV,
    LICENSING_CSV,
    SOURCES_CSV,
    VERIFICATION_JSON,
    sidecar_candidates,
)
from just_dna_format.manifest import LOGO_EXTENSIONS, README_CANDIDATES
from typer.testing import CliRunner

_APOE = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_epsilon"
_NOTICE = "Files not carried into the artifact and not uploaded"
_DRAFT = "Kept beside the spec, never carried (the enricher's draft record)"
_LOGGER = "just_dna_compiler.compiler"


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    root = shutil.copytree(_APOE, tmp_path / "spec")
    derived = root / DERIVED_SUBDIR
    derived.mkdir()
    (root / LICENSING_CSV).rename(derived / SOURCES_CSV)
    (root / VERIFICATION_JSON).rename(derived / VERIFICATION_JSON)
    (root / "session.log").touch()
    (root / f"logo.{min(LOGO_EXTENSIONS)}").touch()
    return root


def _line(names: set[str]) -> str:
    return f"{_NOTICE} ({len(names)}): {', '.join(sorted(names))}"


def _logged(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        message
        for name, level, message in caplog.record_tuples
        if name == _LOGGER and level == logging.INFO and message.startswith((_NOTICE, _DRAFT))
    ]


@pytest.mark.parametrize("strict", [False, True])
def test_validate_prints_one_relative_roster(spec: Path, strict: bool) -> None:
    clean = validate_spec(spec, strict=strict)
    assert clean.valid and not any(_NOTICE in line for line in clean.info)
    names = {"notes.md", "heritability.csv", "derived/notes.md"}
    for name in names:
        (spec / name).write_bytes(b"\xff")
    (spec / "scratch").mkdir()
    (spec / "scratch" / "private.csv").touch()
    result = validate_spec(spec, strict=strict)
    assert result.valid and result.warnings == clean.warnings
    assert result.info == [*clean.info, _line(names)]
    run = CliRunner().invoke(app, ["validate", str(spec), "--strict" if strict else "--best-effort"])
    assert run.exit_code == 0
    assert [line.strip() for line in run.stdout.splitlines() if _NOTICE in line] == [f"info: {_line(names)}"]


@pytest.mark.parametrize("record", sidecar_candidates(Path(), DRAFT_ROWS_CSV))
def test_validate_names_the_local_draft_record_separately(spec: Path, record: Path) -> None:
    clean = validate_spec(spec)
    (spec / record).write_bytes(b"\xff")  # The compiler names the record without parsing it.
    notice = f"{_DRAFT}: {record.as_posix()}"
    result = validate_spec(spec)
    assert result.valid and result.warnings == clean.warnings
    assert result.info == [*clean.info, notice]
    notes = {"notes.md", "derived/notes.md"}
    for name in notes:
        (spec / name).touch()
    run = CliRunner().invoke(app, ["validate", str(spec)])
    assert run.exit_code == 0
    assert [line.strip() for line in run.stdout.splitlines() if "info:" in line] == [
        f"info: {message}" for message in [*clean.info, _line(notes), notice]
    ]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("with_draft", [False, True])
def test_compile_logs_once_and_preserves_identity(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, strict: bool, with_draft: bool
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    clean = compile_module(spec, tmp_path / "clean", strict=strict)
    assert clean.success and clean.manifest is not None and not _logged(caplog)
    names = {"published.json", "derived/notes.md", "heritability.csv"}
    notices = [_line(names)]
    if with_draft:
        records = sorted(path.as_posix() for path in sidecar_candidates(Path(), DRAFT_ROWS_CSV))
        names.update(records)
        notices.append(f"{_DRAFT}: {', '.join(records)}")
    for name in names:
        (spec / name).touch()
    out = tmp_path / "artifact"
    result = compile_module(spec, out, strict=strict)
    assert result.success and result.manifest is not None
    assert _logged(caplog) == notices
    assert result.warnings == clean.warnings
    assert result.manifest.artifact == clean.manifest.artifact
    assert result.manifest.content_signature == clean.manifest.content_signature
    assert result.manifest.inputs == clean.manifest.inputs
    assert result.manifest.derived == clean.manifest.derived
    assert all(name not in result.manifest.model_dump_json() for name in names | {_NOTICE, _DRAFT})
    restored = tmp_path / "restored"
    reverse_module(out, restored)
    assert all(not (restored / name).exists() for name in names)
    again = compile_module(restored, tmp_path / "again", strict=strict)
    assert again.success and again.manifest is not None
    assert again.manifest.artifact.digest == result.manifest.artifact.digest
    assert _logged(caplog) == notices


def test_only_selected_ancillaries_travel(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    readmes = README_CANDIDATES[:2]
    logos = [f"logo.{ext}" for ext in sorted(LOGO_EXTENSIONS)[:2]]
    for name in (*readmes, *logos):
        (spec / name).touch()
    assert _line({readmes[1], logos[1]}) in validate_spec(spec).info
    caplog.set_level(logging.INFO, logger=_LOGGER)
    result = compile_module(
        spec, tmp_path / "out", readme_file=spec / readmes[1], logo_file=spec / logos[1], log_files=[]
    )
    assert result.success, result.errors
    assert _logged(caplog) == [_line({readmes[0], logos[0], "session.log"})]


def test_explicit_sources_are_excluded_by_path(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    log = spec / DERIVED_SUBDIR / "trace.txt"
    log.touch()
    (spec / "trace.txt").touch()
    readme = spec / "guide.md"
    readme.touch()
    result = compile_module(spec, tmp_path / "out", readme_file=readme, log_files=[log])
    assert result.success, result.errors
    assert _logged(caplog) == [_line({"trace.txt", "README.md", "session.log"})]


def test_misplaced_and_misspelled_files_keep_their_warnings(spec: Path) -> None:
    names = {"derived/variants.csv", "varaints.csv"}
    for name in names:
        (spec / name).touch()
    result = validate_spec(spec)
    assert result.valid
    assert all(any(name in warning for warning in result.warnings) for name in names)
    assert _line(names) in result.info


def test_roster_names_every_file_and_leaves_hidden_ones_out(spec: Path) -> None:
    # S261's file sorts after the author's notes: a roster capped at a few examples hid it.
    notes = [f"Note-{index}.md" for index in reversed(range(9))]
    for name in (*notes, "heritability.csv", ".gitignore", ".DS_Store", "derived/.keep"):
        (spec / name).touch()
    roster = [line for line in validate_spec(spec).info if _NOTICE in line]
    assert roster == [_line({*notes, "heritability.csv"})]
    assert roster[0].endswith("heritability.csv")


def test_a_filename_cannot_start_another_line(spec: Path) -> None:
    (spec / "notes\ncontinued.md").touch()
    assert _line({repr("notes\ncontinued.md")}) in validate_spec(spec).info


def test_provenance_override_leaves_the_default_behind(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (spec / "provenance.json").write_text("{}", encoding="utf-8")
    other = spec / "record.json"
    other.write_text("{}", encoding="utf-8")
    caplog.set_level(logging.INFO, logger=_LOGGER)
    result = compile_module(spec, tmp_path / "out", provenance_file=other)
    assert result.success, result.errors
    assert _logged(caplog) == [_line({"provenance.json"})]


def test_explicit_path_can_spell_the_spec_directory_differently(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    guide = spec / "guide.md"
    guide.touch()
    result = compile_module(spec / DERIVED_SUBDIR / "..", tmp_path / "out", readme_file=guide)
    assert result.success, result.errors
    assert _logged(caplog) == [_line({"README.md"})]


def test_compile_logs_only_the_file_notice_from_validation(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    config = spec / "module_spec.yaml"
    text = config.read_text(encoding="utf-8")
    config.write_text(text.replace("module:\n", "module:\n  namespace: curator\n"), encoding="utf-8")
    (spec / "notes.md").touch()
    authority = {"namespace"}
    checked = validate_spec(spec, authority_keys=authority)
    assert any("namespace" in line for line in checked.info)
    caplog.set_level(logging.INFO, logger=_LOGGER)
    result = compile_module(spec, tmp_path / "out", authority_keys=authority)
    assert result.success, result.errors
    assert _logged(caplog) == [_line({"notes.md"})]
    assert "namespace" not in caplog.text


def test_a_file_the_compile_reaches_under_another_spelling_is_not_listed(spec: Path) -> None:
    # On a case-insensitive filesystem `README.md` opens `Readme.md`: one entry, two spellings. A hard link
    # gives this filesystem the same shape, two names reaching one entry, so the second name is not listed.
    readme = spec / README_CANDIDATES[0]
    readme.write_text("# APOE\n", encoding="utf-8")
    alias = spec / "Readme.md"
    if not alias.exists():  # a case-insensitive filesystem already reaches the readme by this name
        alias.hardlink_to(readme)
    (spec / "notes.md").touch()
    roster = [line for line in validate_spec(spec).info if _NOTICE in line]
    assert roster == [_line({"notes.md"})]


def test_a_shipped_symlink_leaves_its_target_named(
    spec: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # A symlink is its own entry: the readme travels under the link's name, never under the target's.
    (spec / "notes.md").write_text("# APOE\n", encoding="utf-8")
    guide = spec / "guide.md"
    guide.symlink_to(spec / "notes.md")
    caplog.set_level(logging.INFO, logger=_LOGGER)
    result = compile_module(spec, tmp_path / "out", readme_file=guide)
    assert result.success, result.errors
    assert _logged(caplog) == [_line({"README.md", "notes.md"})]
