"""The two refusals the injected table itself raises, asked on both sides and keyed on the right key.

**Two defects, one root** (RM207). `resolve_from_table` walked `patched` — the post-expansion rows —
and looked each one's `variant_key` up in a table keyed by the key the *author* wrote. For a row the
fill merely completes those are the same string and the check worked. For a row the table expands they
are not: the expansion rewrites `variant_key` to the locus's `ga4gh:VA.…` id, so the lookup missed and
the refusal its own comment calls "fatal in BOTH modes" never fired. A module carrying a withdrawn
rsID on an expanded variant compiled clean.

And the check lived only inside `resolve_from_table`, which only `compile_module` calls — so on the
rows where it *did* fire, `validate` reported the spec valid in both modes and a plain `compile`
refused it. That is the sequence `@validate-refuses-all` exists to stop, and the standing exemption
does not cover it: the check reads the injected table's own columns, needs no `output_dir`, no
reference and no *resolved* row, which is the exact test the pre-flight applies when deciding what it
owes (`unresolved_subjects` beside it was factored out for the same reason, S76).

**Both are measured against a real reference example with one column changed**, not a hand-built spec.
`hfe_hemochromatosis` is used because it ships a real `resolution.csv` the enricher wrote — including
one rsID-keyed row, which is what makes the expansion case constructible without inventing a table.
The expected values are computed from the fixture at runtime; nothing here is a count read off a dump.

The ambiguous arm rides along because it is the same loop and the same key bug, one severity down:
`strict`-only, so `validate --strict` is where it has to appear.
"""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, load_csv_rows, validate_spec
from just_dna_compiler.compiler.resolution_step import resolve_variants
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "hfe_hemochromatosis"


def _spec(tmp_path: Path) -> Path:
    spec = tmp_path / "spec"
    shutil.copytree(_EXAMPLE, spec)
    return spec


def _rows(spec: Path) -> list[dict[str, str]]:
    with (spec / "resolution.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write(spec: Path, rows: list[dict[str, str]]) -> None:
    with (spec / "resolution.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _mark(spec: Path, column: str, value: str) -> str:
    """Set `column` to `value` on the fixture's first resolution row; return the key it is under."""
    rows = _rows(spec)
    rows[0][column] = value
    _write(spec, rows)
    return rows[0]["variant_key"]


def _expand_with(spec: Path, column: str, value: str) -> str:
    """Give the one rsID-keyed row a second usable locus carrying `column=value`.

    Two loci under one authored key is what makes `resolve_from_table` *expand*, which is what
    rewrites `variant_key` — so this is the shape the lookup used to miss. The key returned is the
    authored one, which is what the table is keyed by and therefore what the message names.
    """
    rows = _rows(spec)
    rsid_keyed = next(r for r in rows if r["variant_key"].startswith("rs"))
    second = dict(rsid_keyed)
    second["start"] = str(int(rsid_keyed["start"]) + 4)
    second["locus_index"] = "1"
    second["vrs_id"] = ""
    second[column] = value
    _write(spec, [*rows, second])
    return rsid_keyed["variant_key"]


def _findings(spec: Path, tmp_path: Path, *, strict: bool) -> tuple[list[str], list[str]]:
    """`(validate errors, compile errors)` for one spec, at one mode."""
    report = validate_spec(spec, strict=strict)
    result = compile_module(spec, tmp_path / f"out-{strict}", strict=strict)
    return list(report.errors), list(result.errors)


@pytest.mark.parametrize("strict", [False, True])
def test_a_withdrawn_rsid_refuses_at_validate_in_both_modes(tmp_path: Path, strict: bool) -> None:
    """The fatal-in-both-modes refusal, on a row the fill merely completes."""
    spec = _spec(tmp_path)
    rows = _rows(spec)
    unplaced = next(r for r in rows if r["variant_key"].startswith("rs"))
    key = unplaced["variant_key"]
    unplaced.update(
        rsid_status="withdrawn", chrom="", start="", ref="", alts="", vrs_id="", status="not_found"
    )
    _write(spec, rows)

    validate_errors, compile_errors = _findings(spec, tmp_path, strict=strict)

    assert [e for e in validate_errors if "WITHDRAWN" in e], validate_errors
    assert all(e.startswith(f"resolution: {key}:") for e in validate_errors if "WITHDRAWN" in e)
    # The parity rule as an equality rather than "validate also said something": a green pre-flight
    # is the defect, and so is a pre-flight that refuses for a different reason than the compile.
    assert set(validate_errors) == set(compile_errors)


@pytest.mark.parametrize("strict", [False, True])
def test_the_warning_survives_the_row_being_expanded(tmp_path: Path, strict: bool) -> None:
    """The half that used to compile clean: the expansion rewrites the key the lookup used."""
    spec = _spec(tmp_path)
    authored_key = _expand_with(spec, "rsid_status", "withdrawn")

    report = validate_spec(spec, strict=strict)
    result = compile_module(spec, tmp_path / "out", strict=strict)
    [warning] = [w for w in report.warnings if "dbSNP retracted" in w]
    assert authored_key in warning
    assert warning in result.warnings
    assert not any("WITHDRAWN" in error for error in result.errors)


def test_an_ambiguous_locus_refuses_at_validate_under_strict_only(tmp_path: Path) -> None:
    """One severity down, same loop, same key: `strict` refuses and `best_effort` carries the pick.

    The row marked is the rsID-authored one: since RM502 part 4 a position-authored row whose loci name
    one VRS id is accepted under strict with `rsid_ambiguous_one_variant`, so the fixture's first row
    (a VA key) no longer reaches the refusal this test is about.
    """
    spec = _spec(tmp_path)
    rows = _rows(spec)
    next(r for r in rows if r["variant_key"].startswith("rs"))["status"] = "ambiguous"
    _write(spec, rows)

    lenient_validate, lenient_compile = _findings(spec, tmp_path, strict=False)
    strict_validate, strict_compile = _findings(spec, tmp_path, strict=True)

    assert not [e for e in lenient_validate if "ambiguous" in e]
    assert not [e for e in lenient_compile if "ambiguous" in e]
    assert [e for e in strict_validate if "ambiguous" in e], strict_validate
    assert set(strict_validate) == set(strict_compile)


@pytest.mark.parametrize("strict", [False, True])
def test_the_finding_is_published_once_though_both_sides_ask(tmp_path: Path, strict: bool) -> None:
    """`compile_module` runs the pre-flight and then resolves, so the sentence is reachable twice.

    It is safe to ask on both sides precisely because neither message embeds a count
    (`@no-rerun-with-counts`) — so the two are byte-identical and dedup on the message works. A
    future edit that interpolated a total into either sentence would publish two numbers, and this is
    what would catch it.
    """
    spec = _spec(tmp_path)
    key = _mark(spec, "rsid_status", "withdrawn")
    rows = _rows(spec)
    subject = next(r["rsid"] for r in rows if r["variant_key"] == key)
    for row in rows:
        if row["rsid"] == subject:
            row["rsid_status"] = "withdrawn"
    _write(spec, rows)

    result = compile_module(spec, tmp_path / "out", strict=strict)

    assert result.success, result.errors
    [warning] = [w for w in result.manifest.compilation.warnings if "dbSNP retracted" in w]
    assert subject in warning and "compile used Ensembl's placement" in warning
    assert "fetched_at unknown" in warning and "dbsnp_history_release unknown" in warning
    assert validate_spec(spec, strict=strict).warnings.count(warning) == 1
    assert result.manifest.compilation.warnings_summary["rsid_retracted_but_placed"] == 1


def test_the_untouched_example_still_compiles(tmp_path: Path) -> None:
    """The floor under all of the above: the fixture is clean, so a refusal means the edit caused it."""
    spec = _spec(tmp_path)
    assert validate_spec(spec, strict=True).valid
    assert compile_module(spec, tmp_path / "out", strict=True).success


@pytest.mark.parametrize("empty_rsid_cell", [False, True])
def test_a_sibling_locus_places_the_retracted_id(tmp_path: Path, empty_rsid_cell: bool) -> None:
    spec = _spec(tmp_path)
    rows = _rows(spec)
    placed = next(r for r in rows if r["variant_key"].startswith("rs"))
    rsid = placed["rsid"]
    withdrawal = dict(placed)
    withdrawal.update(
        rsid="" if empty_rsid_cell else rsid,
        chrom="",
        start="",
        ref="",
        alts="",
        vrs_id="",
        locus_index="1",
        status="not_found",
        rsid_status="withdrawn",
    )
    _write(spec, [withdrawal, *rows])
    checked = validate_spec(spec)
    built = compile_module(spec, tmp_path / "out")
    assert built.success and checked.valid, built.errors
    [warning] = [w for w in checked.warnings if "dbSNP retracted" in w]
    assert rsid in warning and built.warnings.count(warning) == 1


@pytest.mark.parametrize("reading", ["merged", "withdrawn"])
def test_an_ambiguous_placed_history_row_gets_the_remedy_its_reading_needs(
    tmp_path: Path, reading: str
) -> None:
    """`placed_at_merge_target` is the placement half only (RM548), true for a placed merge and a
    placed withdrawal alike. The strict refusal's remedy is the one caller that must tell them apart:
    only a merge has a target to record in `rsid_current`, so a withdrawal is never told to record one.
    """
    spec = _spec(tmp_path)
    rows = _rows(spec)
    for row in rows:  # the fixture predates the history columns; the writer takes its header off row 0
        for column in ("authority", "dbsnp_history_release", "rsid_status", "rsid_current"):
            row.setdefault(column, "")
    placed = next(r for r in rows if r["variant_key"].startswith("rs"))
    placed.update(
        status="ambiguous",
        authority="ensembl",
        dbsnp_history_release="dbsnp-history-test",
        rsid_status=reading,
        # A merge records its selected target; the history lane never gives a withdrawal one.
        rsid_current=placed["rsid"] if reading == "merged" else "",
    )
    _write(spec, rows)

    rows_read, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    [row] = [r for r in rows_read if r.variant_key == placed["variant_key"] and r.locus_index == 0]
    assert row.placed_at_merge_target, "both readings answer the placement half"
    assert row.placed_withdrawal == (reading == "withdrawn")

    validate_errors, compile_errors = _findings(spec, tmp_path, strict=True)

    [refusal] = [e for e in validate_errors if "marks this rsid ambiguous" in e]
    assert set(validate_errors) == set(compile_errors)
    if reading == "merged":
        assert "verified target in rsid_current" in refusal
    else:
        assert "rsid_current" not in refusal
        assert "listed as withdrawn" not in refusal and "lists this rsID as withdrawn" in refusal
        assert "no merge target to record" in refusal


def test_standalone_resolution_step_still_checks_withdrawals() -> None:
    source = next(r for r in _rows(_EXAMPLE) if r["variant_key"].startswith("rs"))
    source.update(rsid_status="withdrawn", chrom="", start="", ref="", alts="", vrs_id="", status="not_found")
    locus = ResolutionRow.model_validate({k: v for k, v in source.items() if v})
    variants, errors, _ = load_csv_rows(_EXAMPLE / "variants.csv", VariantRow, "variants.csv")
    assert not errors
    result = resolve_variants(
        variants, {locus.variant_key: [locus]}, locus.genome_build, table_present=True, strict=False
    )
    assert any("WITHDRAWN" in e and locus.variant_key in e for e in result.refusals)
