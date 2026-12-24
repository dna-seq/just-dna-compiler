"""RM609. Exercise the table generator without requiring the optional docs packages."""

import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from just_dna_enricher.producers import DERIVED_PRODUCERS, TABLES_AWAITING_A_PRODUCER
from just_dna_format.layout import SIDECAR_SPELLINGS, sidecar_key
from just_dna_format.overrides import OVERRIDABLE_TABLES

_GENERATOR = Path(__file__).resolve().parents[2] / "scripts" / "gen_table_pages.py"


@pytest.fixture
def tables(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Only the virtual docs filesystem is replaced. The generator runs its own build checks."""
    root = tmp_path / "tables"
    root.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setitem(
        sys.modules, "mkdocs_gen_files", SimpleNamespace(open=open, set_edit_path=lambda *_: None)
    )
    return root


def test_awaiting_tables_have_their_own_heading(tables: Path) -> None:
    runpy.run_path(str(_GENERATOR))
    awaiting = set()
    heading = ""
    for line in (tables / "SUMMARY.md").read_text().splitlines():
        if line.startswith("- "):
            heading = line
        elif heading == "- Awaiting an enricher pass":
            awaiting.add(sidecar_key(line.split("[")[1].split("]")[0]))
    assert awaiting == {sidecar_key(name) for name in TABLES_AWAITING_A_PRODUCER}


def test_overlay_lookup_accepts_another_spelling(tables: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    name = "gwas_effects.csv"
    alias = "legacy_gwas_effects.csv"
    monkeypatch.setitem(SIDECAR_SPELLINGS, name, (alias, name))
    monkeypatch.setitem(OVERRIDABLE_TABLES, alias, OVERRIDABLE_TABLES[name])
    monkeypatch.delitem(OVERRIDABLE_TABLES, name)
    runpy.run_path(str(_GENERATOR))
    card = (tables / "gwas_effects.md").read_text()
    assert "`overrides.csv`" in next(
        line for line in card.splitlines() if line.startswith("| Authored or derived")
    )


def test_overlay_check_catches_a_misnamed_target(tables: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(OVERRIDABLE_TABLES, "gwas_summary_stats.csv", OVERRIDABLE_TABLES["gwas_effects.csv"])
    with pytest.raises(AssertionError, match="misstates overlay coverage"):
        runpy.run_path(str(_GENERATOR))


def test_machined_heading_requires_a_writer(tables: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(DERIVED_PRODUCERS, "gwas_effects.csv")
    with pytest.raises(AssertionError, match="Machined"):
        runpy.run_path(str(_GENERATOR))
