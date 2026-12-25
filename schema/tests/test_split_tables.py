"""`.claude/split-tables.py` finds a table a blank line cut in two in a live upgrade note.

A keep-both merge of two builds that each appended a row once left three such splits on `origin/0.15`, each tail
rendering as a paragraph, and nothing but a hand grep found them (2026-12-25). A blank line before a new table's own
header is two tables, not a split, and must stay silent.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / ".claude" / "split-tables.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


split_tables = _load("split_tables", _SCRIPT)

_TWO_TABLES = "| A | B |\n| --- | --- |\n| a | b |\n\n| C | D |\n| --- | --- |\n| c | d |\n"
_SPLIT = "Intro.\n\n| A | B |\n| --- | --- |\n| a | b |\n\n| a2 | b2 |\n| a3 | b3 |\n\nAfter.\n"


def test_a_blank_line_before_a_new_header_is_two_tables() -> None:
    assert split_tables.splits(_TWO_TABLES) == []


def test_a_blank_line_between_two_rows_of_one_table_is_a_split() -> None:
    assert split_tables.splits(_SPLIT) == [6]


def test_a_split_on_the_last_rows_of_the_file_is_found() -> None:
    assert split_tables.splits("| A |\n| --- |\n| a |\n\n| a2 |") == [4]


def _run(tmp_path: Path, text: str) -> subprocess.CompletedProcess[str]:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "INTEGRATION_9_9.md").write_text(text, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(_SCRIPT), str(tmp_path)], capture_output=True, text=True, check=False
    )


def test_the_command_names_the_file_and_line_and_exits_one(tmp_path: Path) -> None:
    result = _run(tmp_path, _SPLIT)
    assert result.returncode == 1
    assert "docs/INTEGRATION_9_9.md:6" in result.stdout


def test_the_command_is_silent_on_two_tables(tmp_path: Path) -> None:
    result = _run(tmp_path, _TWO_TABLES)
    assert (result.returncode, result.stdout) == (0, "")


def test_the_live_upgrade_notes_carry_no_split() -> None:
    for note in sorted((_ROOT / "docs").glob("INTEGRATION_*.md")):
        assert split_tables.splits(note.read_text(encoding="utf-8")) == [], note.name
