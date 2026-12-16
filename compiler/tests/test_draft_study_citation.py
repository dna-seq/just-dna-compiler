"""A study draft compares citations as the compiler does and preserves the authored cells (RM545)."""

import csv
import shutil
from itertools import product
from pathlib import Path

import pytest
from just_dna_compiler import draft
from just_dna_compiler.compiler import load_csv_rows, validate_spec
from just_dna_compiler.draft import PartialRow, append_partial_rows, append_rows, natural_key
from just_dna_compiler.hints import inspect_rows
from just_dna_format.pgx import HaplotypeRow
from just_dna_format.spec import StudyRow, VariantRow, citation_key

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_LONGEVITY = _EXAMPLES / "longevity_studies"
_TABLE = "studies.csv"
_RSID = "rs10455872"
_PMID = "30642433"
_BRACKETED = f"[PMID: {_PMID}]"
# The preprints cited in longevity_studies and hla_alleles.
_DOI_A = "10.21203/rs.3.rs-6869504/v1"
_DOI_B = "10.1101/2025.03.30.25324899"
type Citation = tuple[str, str | None]
_PAIRS = [
    pytest.param((_BRACKETED, None), (_PMID, None), id="pmid"),
    pytest.param(("NONE", _DOI_A), ("NONE", _DOI_B), id="two-preprints"),
    pytest.param(("NONE", _DOI_A), ("NONE", f"https://doi.org/{_DOI_A}"), id="doi-url"),
    pytest.param((f"{_PMID};32678081", None), (f"32678081;{_PMID}", None), id="multi-pmid"),
]


def _study(citation: Citation) -> StudyRow:
    pmid, doi = citation
    return StudyRow(rsid=_RSID, pmid=pmid, doi=doi)


def _citations(path: Path) -> list[Citation]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [(r["pmid"], r.get("doi") or None) for r in csv.DictReader(handle)]


@pytest.mark.parametrize("first,second", _PAIRS)
@pytest.mark.parametrize("reverse", [False, True], ids=["forward", "reverse"])
@pytest.mark.parametrize("one_batch", [False, True], ids=["existing", "one-batch"])
def test_study_append_and_redraft(
    tmp_path: Path, first: Citation, second: Citation, reverse: bool, one_batch: bool
) -> None:
    for filename in ("module_spec.yaml", "variants.csv"):
        shutil.copy(_LONGEVITY / filename, tmp_path)
    if reverse:
        first, second = second, first
    rows = [_study(first), _study(second)]
    if one_batch:
        reports = [append_rows(tmp_path, _TABLE, rows)]
    else:
        reports = [append_rows(tmp_path, _TABLE, [row]) for row in rows]
    distinct = citation_key(*first) != citation_key(*second)
    outcomes = [outcome for report in reports for outcome in report.outcomes]
    assert [o.status for o in outcomes] == ["added", "added" if distinct else "already_present"]
    assert [o.key for o in outcomes] == [natural_key(row) for row in rows]
    assert reports[-1].written == (one_batch or distinct)
    path = tmp_path / _TABLE
    assert _citations(path) == ([first, second] if distinct else [first])
    check = validate_spec(tmp_path, resolve_with_ensembl=False)
    assert check.valid, check.errors
    assert "duplicate_study_citation" not in dict(check.warnings_summary)

    before = path.read_bytes()
    lap = append_rows(tmp_path, _TABLE, rows)
    assert [o.status for o in lap.outcomes] == ["already_present", "already_present"]
    assert not lap.written
    assert path.read_bytes() == before


def test_kept_pairs_agree_with_citation_key(tmp_path: Path) -> None:
    roster: list[Citation] = [
        (_PMID, None),
        (_BRACKETED, None),
        (f"{_PMID};32678081", None),
        (f"32678081;{_PMID}", None),
        *(("NONE", spelling) for doi in (_DOI_A, _DOI_B) for spelling in (doi, f"https://doi.org/{doi}")),
    ]
    kept = set()
    for i, (first, second) in enumerate(product(roster, repeat=2)):
        report = append_rows(tmp_path / str(i), _TABLE, [_study(first), _study(second)])
        stored = _citations(report.path)
        if stored == [first, second]:
            kept.add((first, second))
        else:
            assert stored == [first]
        before = report.path.read_bytes()
        lap = append_rows(report.path.parent, _TABLE, [_study(first), _study(second)])
        assert not lap.written
        assert report.path.read_bytes() == before
    assert kept == {(a, b) for a, b in product(roster, repeat=2) if citation_key(*a) != citation_key(*b)}


@pytest.mark.parametrize("conclusion", ["A different conclusion", None])
def test_only_the_stated_disagreement_is_reported(tmp_path: Path, conclusion: str | None) -> None:
    first = StudyRow(rsid=_RSID, pmid=_BRACKETED, doi=_DOI_A, conclusion=conclusion)
    second = StudyRow(rsid=_RSID, pmid=_PMID, doi=f"https://doi.org/{_DOI_A}", conclusion="Source finding")
    path = append_rows(tmp_path, _TABLE, [first]).path
    before = path.read_bytes()
    report = append_rows(tmp_path, _TABLE, [second])
    (outcome,) = report.outcomes
    assert outcome.status == "differs"
    assert outcome.differences == {"conclusion": (conclusion, second.conclusion)}
    assert outcome.key == natural_key(second)
    assert not report.written
    assert path.read_bytes() == before


def test_same_pmid_with_a_different_doi_reports_the_doi(tmp_path: Path) -> None:
    first, second = _study((_BRACKETED, _DOI_A)), _study((_PMID, _DOI_B))
    report = append_rows(tmp_path, _TABLE, [first, second])
    assert [o.status for o in report.outcomes] == ["added", "differs"]
    assert report.differs[0].differences == {"doi": (_DOI_A, _DOI_B)}


@pytest.mark.parametrize("first,second", _PAIRS)
def test_partial_match_uses_the_records_own_citation(
    tmp_path: Path, first: Citation, second: Citation
) -> None:
    path = append_rows(tmp_path, _TABLE, [_study(first)]).path
    before = path.read_bytes()
    partial = PartialRow(StudyRow, {"rsid": _RSID, "pmid": second[0], "doi": second[1]}, (), ("rsid", "pmid"))
    report = append_partial_rows(tmp_path, _TABLE, [partial])
    distinct = citation_key(*first) != citation_key(*second)
    (outcome,) = report.outcomes
    assert outcome.status == ("added" if distinct else "already_present")
    assert outcome.key == (_RSID, second[0])
    assert report.written == distinct
    assert _citations(path) == ([first, second] if distinct else [first])
    if not distinct:
        assert path.read_bytes() == before
    before = path.read_bytes()
    lap = append_partial_rows(tmp_path, _TABLE, [partial])
    assert not lap.written
    assert lap.outcomes[0].status == "already_present"
    assert path.read_bytes() == before


def test_two_partial_preprints_in_one_batch(tmp_path: Path) -> None:
    partials = [
        PartialRow(StudyRow, {"rsid": _RSID, "pmid": "NONE", "doi": doi}, (), ("rsid", "pmid"))
        for doi in (_DOI_A, _DOI_B)
    ]
    report = append_partial_rows(tmp_path, _TABLE, partials)
    assert [o.status for o in report.outcomes] == ["added", "added"]
    assert _citations(report.path) == [("NONE", _DOI_A), ("NONE", _DOI_B)]
    before = report.path.read_bytes()
    lap = append_partial_rows(tmp_path, _TABLE, partials)
    assert [o.status for o in lap.outcomes] == ["already_present", "already_present"]
    assert not lap.written
    assert report.path.read_bytes() == before


def test_partial_leaves_unreadable_pmid_to_row_validation(tmp_path: Path) -> None:
    path = tmp_path / _TABLE
    path.write_text(f"rsid,pmid\n{_RSID},PMC3110566\n", encoding="utf-8")
    bad = PartialRow(StudyRow, {"rsid": _RSID, "pmid": "PMC3110566"}, (), ("rsid", "pmid"))
    good = PartialRow(StudyRow, {"rsid": _RSID, "pmid": "3110566"}, (), bad.match_on)
    report = append_partial_rows(tmp_path, _TABLE, [bad, good])
    assert [o.status for o in report.outcomes] == ["invalid", "added"]
    assert bad.validation_errors() == [report.invalid[0].differences["errors"][1]]
    assert _citations(path) == [("PMC3110566", None), ("3110566", None)]


@pytest.mark.parametrize("first,second", _PAIRS)
def test_hint_duplicate_uses_citation_but_prints_declared_key(first: Citation, second: Citation) -> None:
    csv_text = "rsid,pmid,doi\n" + "".join(f"{_RSID},{pmid},{doi or ''}\n" for pmid, doi in (first, second))
    report = inspect_rows(_TABLE, csv_text)
    messages = [f.message for f in report.findings if f.level == "error"]
    expected = f"duplicate of row 0 — same key {natural_key(_study(second))}"
    assert messages == ([expected] if citation_key(*first) == citation_key(*second) else [])


def test_other_draftable_buckets_follow_the_declared_key() -> None:
    checked: set[type] = set()
    for name, model in draft.DRAFTABLE.items():
        if model is StudyRow:
            continue
        for path in sorted(_EXAMPLES.rglob(name)):
            rows, errors, _ = load_csv_rows(path, model, name)
            assert not errors, (path, errors)
            for row in rows:
                assert draft._comparison_bucket(row) == natural_key(row), path
                if natural_key(row) is not None:
                    checked.add(model)
    assert {VariantRow, HaplotypeRow} <= checked
