"""RM811: only opposite signs stated on the same authored row warrant a warning."""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, table_checks, validate, validate_spec
from just_dna_format.base import AuthoredModel
from just_dna_format.binning import MeasureBinRow
from just_dna_format.manifest import read_manifest
from just_dna_format.reference import _ALL_MODELS
from just_dna_format.spec import VALID_STATES, VariantRow
from just_dna_format.vocab import VALID_CLIN_SIG, VALID_DIRECTIONS, VALID_WARNING_CODES

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_EFFECT = "state_direction_disagree"
_CLINICAL = "clin_sig_opposite_sign"
_CODES = {_EFFECT, _CLINICAL}


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _findings(warnings: list[str]) -> list[str]:
    return [w for w in warnings if "opposite signs" in w]


def test_registered_models_and_vocabulary_partitions() -> None:
    assert _CODES <= VALID_WARNING_CODES
    columns = {"state", "direction", "clin_sig", "pathogenic", "benign"}
    expected = {
        model
        for model in _ALL_MODELS.values()
        if issubclass(model, AuthoredModel) and len(columns.intersection(model.model_fields)) >= 2
    }
    # MeasureBinRow is registered for description. Its concrete subclasses own the CSVs.
    assert set(table_checks._SIGN_TABLES.values()) == expected - {MeasureBinRow}
    assert {name: set(members) for name, members in table_checks._SIGNS.items()} == {
        "state": VALID_STATES,
        "direction": VALID_DIRECTIONS,
        "clin_sig": VALID_CLIN_SIG,
    }


@pytest.mark.parametrize("strict", [False, True])
def test_both_findings_once_in_both_commands_and_manifest(tmp_path: Path, strict: bool) -> None:
    spec = shutil.copytree(_EXAMPLES / "grch37_build", tmp_path / "spec")
    rows = _read(spec / "variants.csv")
    row = rows[0]
    row.update(direction="protective", clin_sig="likely-pathogenic")
    _write(spec / "variants.csv", rows)
    pre = validate_spec(spec, strict=strict)
    out = tmp_path / "out"
    built = compile_module(spec, out, strict=strict)
    assert pre.valid and built.success, (pre.errors, built.errors)
    published = read_manifest(out / "manifest.json").compilation
    assert {k: v for k, v in published.warnings_summary.items() if k in _CODES} == dict.fromkeys(_CODES, 1)
    findings = _findings(pre.warnings)
    assert findings == _findings(built.warnings) == _findings(published.warnings)
    effect, clinical = findings
    assert "state and direction give opposite signs" in effect
    assert "clin_sig and other cells give opposite signs" in clinical
    assert "pathogenic for one trait" in clinical and "malaria" in clinical and "Confirm" in clinical
    for message in findings:
        assert "variants.csv" in message and f"genotype {row['genotype']}" in message
        assert "direction='protective'" in message
    assert f"state={row['state']!r}" in effect
    assert "clin_sig='likely_pathogenic'" in clinical


@pytest.mark.parametrize(
    ("example", "table", "column", "before", "after", "expected"),
    [
        ("longevity_studies", "variants.csv", "state", "risk", "protective", {_EFFECT}),
        ("hfe_compound_het", "diplotypes.csv", "direction", "risk", "protective", {_CLINICAL}),
        ("mt_heteroplasmy", "heteroplasmy.csv", "clin_sig", "pathogenic", "benign", {_CLINICAL}),
        ("hboc_palb2", "variants.csv", "state", "risk", "protective", {_CLINICAL}),
        ("par_boundary", "variants.csv", "clin_sig", "benign", "pathogenic", {_CLINICAL}),
        ("apoe_klvs_meta", "meta.csv", "direction", "protective", "risk", set()),
    ],
)
def test_reverse_one_real_cell(
    tmp_path: Path, example: str, table: str, column: str, before: str, after: str, expected: set[str]
) -> None:
    spec = shutil.copytree(_EXAMPLES / example, tmp_path / "spec")
    rows = _read(spec / table)
    target = next(row for row in rows if row[column] == before)
    target[column] = after
    _write(spec / table, rows)
    pre = validate_spec(spec, strict=True)
    built = compile_module(spec, tmp_path / "out", strict=True)
    assert pre.valid and built.success, (pre.errors, built.errors)
    assert built.manifest is not None
    assert _CODES.intersection(built.manifest.compilation.warnings_summary) == expected
    assert _findings(pre.warnings) == _findings(built.warnings)
    if expected:
        (message,) = _findings(pre.warnings)
        assert table in message and f"{column}={after!r}" in message
        if example == "par_boundary":
            assert "benign=True" in message


@pytest.mark.parametrize("spec", sorted(p for p in _EXAMPLES.iterdir() if p.is_dir()), ids=lambda p: p.name)
def test_every_unchanged_example_is_quiet(spec: Path) -> None:
    result = validate_spec(spec, strict=True)
    assert result.valid, result.errors
    assert not _findings(result.warnings)


def _row(**cells: str | bool | None) -> VariantRow:
    with (_EXAMPLES / "grch37_build" / "variants.csv").open(newline="") as handle:
        row = VariantRow.model_validate(next(csv.DictReader(handle)))
    return row.model_copy(update=cells)


@pytest.mark.parametrize(("effect", "call"), [("risk", "pathogenic"), ("protective", "benign")])
def test_only_stated_signs_take_part(effect: str, call: str) -> None:
    unsigned = VALID_CLIN_SIG - {
        "pathogenic",
        "likely_pathogenic",
        "risk_factor",
        "benign",
        "likely_benign",
        "protective",
    }
    rows = [
        *(
            _row(state=value, direction=effect, clin_sig=call)
            for value in [*sorted(VALID_STATES - {"risk", "protective"}), ""]
        ),
        *(
            _row(state=effect, direction=value, clin_sig=call)
            for value in [*sorted(VALID_DIRECTIONS - {"risk", "protective"}), "", None]
        ),
        *(
            _row(state=effect, direction=effect, clin_sig=value, **{call: True})
            for value in [*sorted(unsigned), "", None]
        ),
        _row(state="neutral", direction=None, clin_sig=call, pathogenic=None, benign=None),
        _row(state=effect, direction=effect, clin_sig=None, pathogenic=True, benign=True),
        _row(state=effect, direction=effect, clin_sig=call, pathogenic=False, benign=False),
    ]
    assert (
        table_checks._check_row_signs(
            {"variants.csv": rows}, line_numbers={"variants.csv": range(2, 2 + len(rows))}
        )
        == []
    )


@pytest.mark.parametrize(
    ("call", "flag"),
    [
        ("benign", "pathogenic"),
        ("LIKELY-BENIGN", "pathogenic"),
        ("protective", "pathogenic"),
        ("pathogenic", "benign"),
        ("likely_pathogenic", "benign"),
        ("risk_factor", "benign"),
    ],
)
def test_opposite_boolean_without_a_direction(call: str, flag: str) -> None:
    row = _row(state="neutral", direction=None, clin_sig=call, **{flag: True})
    (message,) = table_checks._check_row_signs({"variants.csv": [row]}, line_numbers={"variants.csv": [2]})
    assert f"{flag}=True" in message and f"clin_sig={call!r}" in message


def test_aggregate_once_per_reason_and_row_in_authored_order(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", tmp_path / "spec")
    rows = _read(spec / "variants.csv")
    for row in rows:
        row.update(state="protective", direction="risk", clin_sig="benign")
    _write(spec / "variants.csv", rows)
    pre = validate_spec(spec)
    assert pre.valid, pre.errors
    effect, clinical = _findings(pre.warnings)
    for message in (effect, clinical):
        assert f"{len(rows)} row(s)" in message and f"(+{len(rows) - 3} more)" in message
        assert [message.index(row["rsid"]) for row in rows[:3]] == sorted(
            message.index(row["rsid"]) for row in rows[:3]
        )
        assert rows[3]["rsid"] not in message
    assert "pathogenic=True" in clinical and "direction='risk'" in clinical


def test_warnings_are_the_only_change_and_the_row_survives_reverse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = shutil.copytree(_EXAMPLES / "grch37_build", tmp_path / "spec")
    rows = _read(spec / "variants.csv")
    first = rows[0]
    rows.append(
        dict(
            first,
            genotype="/".join([first["ref"]] * 2),
            state="protective",
            conclusion="Reference homozygote",
        )
    )
    _write(spec / "variants.csv", rows)
    out = tmp_path / "out"
    built = compile_module(spec, out)
    assert built.success and built.manifest is not None
    assert _CODES <= built.manifest.compilation.warnings_summary.keys()
    reverse_module(out, tmp_path / "reverse")
    again = compile_module(tmp_path / "reverse", tmp_path / "again")
    assert again.success and again.manifest is not None
    assert again.manifest.content_signature == built.manifest.content_signature
    assert again.manifest.artifact.digest == built.manifest.artifact.digest
    assert _findings(again.warnings) == _findings(built.warnings)

    monkeypatch.setattr(validate, "_check_row_signs", lambda tables, *, line_numbers: [])
    baseline = tmp_path / "baseline"
    quiet = compile_module(spec, baseline)
    assert quiet.success and quiet.manifest is not None
    assert {p.name: p.read_bytes() for p in out.glob("*.parquet")} == {
        p.name: p.read_bytes() for p in baseline.glob("*.parquet")
    }
    compilation = built.manifest.compilation
    compilation.warnings = [w for w in compilation.warnings if w not in _findings(built.warnings)]
    for code in _CODES:
        del compilation.warnings_summary[code]
    compilation.compiled_at = quiet.manifest.compilation.compiled_at
    assert built.manifest == quiet.manifest


@pytest.mark.parametrize("refused", [False, True])
def test_sign_examples_keep_the_file_line(tmp_path: Path, refused: bool) -> None:
    spec = shutil.copytree(_EXAMPLES / "grch37_build", tmp_path / "spec")
    rows = _read(spec / "variants.csv")
    if refused:
        rows[0]["chrom"] = "99"
    rows[-1].update(state="protective", direction="risk", clin_sig="benign")
    _write(spec / "variants.csv", rows)
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert bool(result.errors) == refused
        effect, clinical = _findings(result.warnings)
        for finding in (effect, clinical):
            assert f"line {len(rows) + 1} " in finding
