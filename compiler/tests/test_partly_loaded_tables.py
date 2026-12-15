"""RM565: a table with a refused row is not fully read, so nothing may be called absent from it.

`validate` reports every problem it can, so it runs its checks over the rows that did load. A check that
says *nothing here matches* then spoke of the refused row as if the author had left it out: a `meta.csv`
selector "almost always a typo", a star allele never defined, a licence row unused. RM564 closed the
orphan arms (`test_resolution_orphan.py`); this walks every other check through the corpus.

The comparison is of warning **codes** against the unbroken example, in both modes, so a check that
starts reading another table is covered without being named here.
"""

import csv
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import validate_spec

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"

#: What editing any authored file brings, whatever the edit: the attestation and the closure are over
#: the old bytes.
_BY_ANY_EDIT = {"verification_stale", "module_not_closed"}

_UNREACHABLE = "overlay_update_target_unreachable"
_UNMATCHED = "overlay_update_unmatched"


def _read(path: Path) -> list[list[str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.reader(handle))


def _write(path: Path, rows: list[list[str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(rows)


def _refuse(path: Path, index: int) -> None:
    """Add a field past the header to one data row: every model refuses it, and that row alone."""
    rows = _read(path)
    rows[index + 1] = [*rows[index + 1], "one field too many"]
    _write(path, rows)


def _grown(before: dict[str, int], after: dict[str, int]) -> set[str]:
    return {code for code, count in after.items() if count > before.get(code, 0)} - _BY_ANY_EDIT


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize(
    "example", sorted(p.name for p in _EXAMPLES.iterdir() if (p / "module_spec.yaml").exists())
)
def test_a_refused_row_adds_its_own_error_and_no_other_finding(
    tmp_path: Path, example: str, strict: bool
) -> None:
    """The first, middle and last row of every CSV beside the spec, authored and derived, in turn."""
    spec = tmp_path / example
    shutil.copytree(_EXAMPLES / example, spec)
    whole = validate_spec(spec, strict=strict)
    for path in sorted(spec.glob("*.csv")):
        original = path.read_bytes()
        last = len(_read(path)) - 2
        for index in sorted({0, last // 2, last} if last >= 0 else ()):
            _refuse(path, index)
            result = validate_spec(spec, strict=strict)
            path.write_bytes(original)
            new_errors = [e for e in result.errors if e not in whole.errors]
            assert new_errors and all(e.startswith(path.name) for e in new_errors), (path.name, index)
            assert _grown(whole.warnings_summary, result.warnings_summary) == set(), (path.name, index)


# ── the two checks no reference example reaches ─────────────────────────────────────────────────


def _overlay(spec: Path, table: str, subject: str, field: str, value: str) -> None:
    header = [
        "table",
        "subject",
        "member",
        "field",
        "operation",
        "value",
        "reason",
        "decided_by",
        "decided_at",
    ]
    row = [
        table,
        subject,
        "",
        field,
        "update",
        value,
        "read on the publisher's page",
        "curator",
        "2026-12-15",
    ]
    _write(spec / "overrides.csv", [header, row])


@pytest.fixture
def cited_once(tmp_path: Path) -> tuple[Path, str, int]:
    """`hboc_palb2` with a PMID one study row alone cites, its literature row, and that row's index."""
    spec = tmp_path / "spec"
    shutil.copytree(_EXAMPLES / "hboc_palb2", spec)
    (spec / "verification.json").unlink(missing_ok=True)
    pmid = "99999999"
    studies = _read(spec / "studies.csv")
    row = list(studies[1])
    row[studies[0].index("pmid")] = pmid
    _write(spec / "studies.csv", [*studies, row])
    literature = _read(spec / "literature.csv")
    entry = dict.fromkeys(literature[0], "")
    entry.update(zip(literature[0], literature[1], strict=True))
    entry["pmid"] = pmid
    _write(spec / "literature.csv", [*literature, [entry[name] for name in literature[0]]])
    return spec, pmid, len(studies) - 1


def test_a_paper_only_the_refused_study_row_cites_is_not_called_uncited(
    cited_once: tuple[Path, str, int],
) -> None:
    spec, pmid, index = cited_once
    whole = validate_spec(spec)
    assert whole.valid, whole.errors
    assert "literature_row_uncited" not in whole.warnings_summary
    _refuse(spec / "studies.csv", index)
    result = validate_spec(spec)
    assert "literature_row_uncited" not in result.warnings_summary
    assert not any(pmid in warning for warning in result.warnings)


def test_a_correction_whose_citing_row_was_refused_is_not_called_unreachable(
    cited_once: tuple[Path, str, int],
) -> None:
    spec, pmid, index = cited_once
    _overlay(spec, "literature.csv", pmid, "license", "CC-BY-4.0")
    assert _UNREACHABLE not in validate_spec(spec).warnings_summary
    _refuse(spec / "studies.csv", index)
    assert _UNREACHABLE not in validate_spec(spec).warnings_summary


def test_a_correction_nothing_cites_is_named_again_once_every_row_loads(
    cited_once: tuple[Path, str, int],
) -> None:
    """Withheld, never dismissed: the unreachable reading needs the whole table, and then it is said."""
    spec, _pmid, index = cited_once
    _overlay(spec, "literature.csv", "88888888", "license", "CC-BY-4.0")
    assert validate_spec(spec).warnings_summary.get(_UNREACHABLE) == 1
    original = (spec / "studies.csv").read_bytes()
    _refuse(spec / "studies.csv", index)
    assert _UNREACHABLE not in validate_spec(spec).warnings_summary
    (spec / "studies.csv").write_bytes(original)
    assert validate_spec(spec).warnings_summary.get(_UNREACHABLE) == 1


def test_a_correction_a_loaded_row_still_cites_keeps_its_own_finding(
    cited_once: tuple[Path, str, int],
) -> None:
    """Only the absence claim is withheld: a short sidecar is established by the rows that did load."""
    spec, pmid, _index = cited_once
    literature = _read(spec / "literature.csv")
    _write(spec / "literature.csv", literature[:-1])
    _overlay(spec, "literature.csv", pmid, "license", "CC-BY-4.0")
    assert validate_spec(spec).warnings_summary.get(_UNMATCHED) == 1
    _refuse(spec / "studies.csv", 0)
    assert validate_spec(spec).warnings_summary.get(_UNMATCHED) == 1
