"""RM422 (S138): a `resolution.csv` row for a variant no authored table names is reported.

Every check over `resolution.csv` asked about rows an authored table names, so a row whose subject the
author removed was read by nothing: `validate --strict` and `compile --strict` said nothing, and the
compile hashed the file into `manifest.derived`. The reporter's case had no `variants.csv` at all (the
claim moved into `haplotypes.csv` + `diplotypes.csv`), which `cyp2c19_star_alleles` reproduces: a
PGx-only module whose `resolution.csv` places its haplotype loci. Every expected set is read off the
module at runtime.
"""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, validate_spec
from just_dna_compiler.compiler.subjects import MODULE_GENE_TABLES, MODULE_LOCUS_TABLES

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_PHRASE = "no table in this module names"
#: The reporter's removed variant: MTRR's rs1801394 at its GRCh38 position, named by no reference example.
_REMOVED = {"variant_key": "rs1801394", "rsid": "rs1801394", "chrom": "5", "start": "7870860", "ref": "A"}


def _copy(name: str, tmp_path: Path) -> Path:
    spec = tmp_path / name
    shutil.copytree(_EXAMPLES / name, spec)
    return spec


def _append_resolution_row(spec: Path, row: dict[str, str]) -> None:
    path = spec / "resolution.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    full = dict.fromkeys(header, "")
    full.update(
        {"alts": "G", "genome_build": "GRCh38", "locus_index": "0", "source": "manual", "authority": "manual"}
    )
    full.update({"status": "resolved"})
    full.update(row)
    with path.open("a", newline="", encoding="utf-8") as handle:
        csv.DictWriter(handle, fieldnames=header).writerow(full)


def _orphan_lines(warnings: list[str]) -> list[str]:
    return [w for w in warnings if w.startswith("resolution.csv") and _PHRASE in w]


def test_a_resolution_row_for_a_removed_variant_is_named_in_both_modes(tmp_path: Path) -> None:
    spec = _copy("cyp2c19_star_alleles", tmp_path)
    _append_resolution_row(spec, _REMOVED)
    for strict in (False, True):
        result = validate_spec(spec, strict=strict)
        lines = _orphan_lines(result.warnings)
        assert len(lines) == 1, (strict, result.warnings)
        assert "1 identity(ies)" in lines[0] and "['rs1801394']" in lines[0]
        # A warning in both modes, never an error: a hand-kept row is plausible mid-edit (the pm's condition).
        assert not [e for e in result.errors if "rs1801394" in e]


def test_the_compile_publishes_the_finding_once(tmp_path: Path) -> None:
    spec = _copy("cyp2c19_star_alleles", tmp_path)
    _append_resolution_row(spec, _REMOVED)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert len(_orphan_lines(result.warnings)) == 1, result.warnings


def test_a_study_proxy_is_the_modules_own_subject_until_no_study_names_it(tmp_path: Path) -> None:
    """`enrich` asks for a study's LD proxy (RM331), so its row is the module's own; blank the proxy
    and the same row is an orphan. The second half is what proves the first is not vacuous."""
    spec = _copy("longevity_studies", tmp_path)
    path = spec / "studies.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header, rows = reader.fieldnames, list(reader)
    proxies = sorted({r["proxy_rsid"] for r in rows if r.get("proxy_rsid")})
    assert proxies, "the corpus lost its only study proxy; this test needs another"
    assert _orphan_lines(validate_spec(spec).warnings) == []

    carried = {r.get("rsid") for r in rows} | {r.get("variant_key") for r in rows}
    for row in rows:
        row["proxy_rsid"] = ""
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
    lines = _orphan_lines(validate_spec(spec).warnings)
    assert len(lines) == 1, lines
    for proxy in proxies:
        if proxy not in carried:
            assert f"'{proxy}'" in lines[0]


@pytest.mark.parametrize(
    "example", sorted(p.name for p in _EXAMPLES.iterdir() if (p / "resolution.csv").exists())
)
def test_no_reference_example_carries_a_resolution_orphan(example: str) -> None:
    """Every shipped example's table was written by `enrich` over its own subjects, so none warns.

    This is the false-positive half: the subject set is the authored tables plus the study proxies,
    the same set `enrich` asks about, and a narrower one would name the example's own rows.
    """
    assert _orphan_lines(validate_spec(_EXAMPLES / example).warnings) == []


#: The sentence every check that joins onto the module's subjects opens its orphan finding with.
_ORPHAN_PHRASES = (
    _PHRASE,
    "no variant in this module",
    "this module never mentions",
    "Studies reference variants not in variants.csv",
)


def _subject_orphans(spec: Path) -> set[str]:
    return {w for w in validate_spec(spec).warnings if any(p in w for p in _ORPHAN_PHRASES)}


def _reject_row(path: Path, index: int) -> None:
    """Add a field past the header to one data row: every model refuses it, and that row alone."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    rows[index + 1] = [*rows[index + 1], "one field too many"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(rows)


_ROSTER = tuple(dict.fromkeys((*MODULE_LOCUS_TABLES, *MODULE_GENE_TABLES)))


@pytest.mark.parametrize(
    ("example", "table"),
    [(p.name, t) for p in sorted(_EXAMPLES.iterdir()) for t in _ROSTER if (p / t).exists()],
)
def test_a_rejected_row_is_not_read_as_a_subject_the_module_dropped(
    tmp_path: Path, example: str, table: str
) -> None:
    """RM564 (S209): the row is in the table and only failed to load, so its sidecar rows are not orphans.

    HFE's rs776994377 with one mistyped cell was told to lose its `resolution.csv` row. Each data row of
    each subject table is refused in turn, bounded to the first three.
    """
    spec = _copy(example, tmp_path)
    before = _subject_orphans(spec)
    original = (spec / table).read_bytes()
    with (spec / table).open(newline="", encoding="utf-8") as handle:
        count = sum(1 for _ in csv.reader(handle)) - 1
    for index in range(min(count, 3)):
        (spec / table).write_bytes(original)
        _reject_row(spec / table, index)
        assert any(e.startswith(table) for e in validate_spec(spec).errors), "the row must be refused"
        assert _subject_orphans(spec) - before == set(), (table, index)


def test_a_rejected_study_row_does_not_orphan_its_proxys_placement(tmp_path: Path) -> None:
    """The same deletion by the other route: `studies.csv` names the LD proxy, so an unread row hides it."""
    spec = _copy("longevity_studies", tmp_path)
    path = spec / "studies.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    index = next(i for i, r in enumerate(rows) if r.get("proxy_rsid"))
    _reject_row(path, index)
    result = validate_spec(spec)
    assert any(e.startswith("studies.csv") for e in result.errors)
    assert _orphan_lines(result.warnings) == []


def test_a_real_orphan_returns_once_the_rejected_row_is_repaired(tmp_path: Path) -> None:
    """Withheld, never dismissed: with the table whole again the removed variant is named."""
    spec = _copy("hfe_hemochromatosis", tmp_path)
    _append_resolution_row(spec, _REMOVED)
    original = (spec / "variants.csv").read_bytes()
    _reject_row(spec / "variants.csv", 0)
    assert _orphan_lines(validate_spec(spec).warnings) == []
    (spec / "variants.csv").write_bytes(original)
    (line,) = _orphan_lines(validate_spec(spec).warnings)
    assert "['rs1801394']" in line
