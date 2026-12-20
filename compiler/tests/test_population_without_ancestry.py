"""RM557 counts study lines with population text and no ancestry, in either mode."""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.spec import cited_as

_SOURCE = Path(__file__).resolve().parents[2] / "reference_examples" / "longevity_studies"
_CODE = "population_without_ancestry"
_PHRASE = "studies.csv rows state population without ancestry"
_Row = dict[str, str]


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    copy = shutil.copytree(_SOURCE, tmp_path / "spec")
    # The example's attestation binds the original study cells.
    (copy / "verification.json").unlink()
    return copy


def _rows(spec: Path) -> list[_Row]:
    with (spec / "studies.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(spec: Path, rows: list[_Row]) -> None:
    with (spec / "studies.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _messages(warnings: list[str]) -> list[str]:
    return [message for message in warnings if _PHRASE in message]


@pytest.mark.parametrize("strict", [False, True])
def test_mixed_studies_warn_once_through_validate_compile_and_reverse(
    spec: Path, tmp_path: Path, strict: bool
) -> None:
    rows = _rows(spec)
    for row in rows:
        if row["doi"]:
            row["ancestry"] = " "
        elif not row["population"]:
            row.update(population="  ", ancestry="")
    _write(spec, rows)
    assert {(bool(r["population"].strip()), bool(r["ancestry"].strip())) for r in rows} == {
        (True, False),
        (True, True),
        (False, False),
    }
    missing = [r for r in rows if r["population"].strip() and not r["ancestry"].strip()]
    assert any(r["doi"] for r in missing)
    checked = validate_spec(spec, strict=strict)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert f"{len(missing)} of {len(rows)} {_PHRASE}" in message
    names = [f"{r['rsid']} (PMID {cited_as(r['pmid'], r['doi'])})" for r in missing]
    assert f"e.g. {'; '.join(names)}" in message
    assert "Fill ancestry with the 1000 Genomes superpopulation codes the paper states" in message
    assert "Several codes are allowed" in message
    assert "population keeps the text a code cannot say" in message
    assert "A cohort no superpopulation covers stays uncoded by design and needs no edit" in message
    assert message not in checked.carried
    for lap, source in enumerate((spec, tmp_path / "reversed")):
        out = tmp_path / f"out-{lap}"
        result = compile_module(source, out, strict=strict)
        assert result.success and result.manifest, result.errors
        compilation = result.manifest.compilation
        assert _messages(result.warnings) == _messages(compilation.warnings) == [message]
        assert checked.warnings_summary[_CODE] == compilation.warnings_summary[_CODE] == 1
        if lap == 0:
            reverse_module(out, tmp_path / "reversed")


@pytest.mark.parametrize("coded", [True, False])
def test_every_line_coded_or_neither_cell_stated(spec: Path, tmp_path: Path, coded: bool) -> None:
    rows = _rows(spec)
    for row in rows:
        if coded:
            row["ancestry"] = row["ancestry"] or "EUR"
        else:
            row.update(population="", ancestry="")
    _write(spec, rows)
    result = compile_module(spec, tmp_path / "out")
    assert result.success and result.manifest, result.errors
    assert _CODE not in result.manifest.compilation.warnings_summary
    assert not _messages(result.warnings)


def test_examples_name_only_the_first_three_lines_but_count_all(spec: Path, tmp_path: Path) -> None:
    rows = _rows(spec)
    # Two outcomes of one paper still count as two lines. Put the DOI first to test file order.
    for row in rows[:2]:
        row["population"] = "European ancestry"
    rows.sort(key=lambda row: not row["doi"])
    for row in rows:
        row["ancestry"] = ""
    _write(spec, rows)
    names = [f"{r['rsid']} (PMID {cited_as(r['pmid'], r['doi'])})" for r in rows if r["population"]]
    cap = 3
    assert len(names) > cap and names[1] == names[2]
    result = compile_module(spec, tmp_path / "out")
    assert result.success and result.manifest, result.errors
    [message] = _messages(result.manifest.compilation.warnings)
    assert f"{len(names)} of {len(rows)} {_PHRASE}" in message
    assert f"e.g. {'; '.join(names[:cap])} (+{len(names) - cap} more)" in message
    assert message.count("(PMID ") == cap
