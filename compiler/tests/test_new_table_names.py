"""Every CSV newly recognized by the compiler needs a migration notice (RM776)."""

import os
import re
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest
from just_dna_compiler.compiler.table_checks import _KNOWN_SPEC_FILES

_ROOT = Path(__file__).resolve().parents[2]
_TAG = "v0.15.0"
_NOTE = _ROOT / "docs/INTEGRATION_0_16.md"


def test_upgrade_note_names_new_csv_files(tmp_path: Path, release_tags: list[str]) -> None:
    if _TAG not in release_tags:
        pytest.skip(f"no full history with {_TAG} here; nothing to measure")
    # Read the same roster as the not-carried notice, including accepted sidecar spellings.
    # Load both tiers from the tag so derived names use the old format's conventions.
    archive = tmp_path / "sources.zip"
    roots = ("schema/src", "compiler/src")
    subprocess.run(["git", "archive", "-o", archive, _TAG, *roots], cwd=_ROOT, check=True)
    with ZipFile(archive) as source:
        source.extractall(tmp_path)
    previous = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "from just_dna_compiler.compiler.table_checks import _KNOWN_SPEC_FILES\n"
            "print(*sorted(_KNOWN_SPEC_FILES), sep='\\n')",
        ],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(str(tmp_path / root) for root in roots)},
        text=True,
    )
    new = {name for name in _KNOWN_SPEC_FILES.difference(previous.splitlines()) if name.endswith(".csv")}
    note = _NOTE.read_text(encoding="utf-8")
    changes = note.split("### Behaviour changes\n", 1)[1].split("\n#", 1)[0]
    assert new <= set(re.findall(r"`([\w.-]+\.csv)`", changes))
