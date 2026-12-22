"""RM562: only the file can supply an already-present partial."""

import csv
from pathlib import Path

import pytest
from just_dna_compiler import draft
from just_dna_compiler.draft import PartialRow, append_partial_rows
from just_dna_format.binning import RepeatAlleleRow
from just_dna_format.spec import StudyRow


def test_file_and_batch_keys_are_disjoint(tmp_path: Path) -> None:
    path = Path(__file__).resolve().parents[2] / "reference_examples/longevity_studies/studies.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        studies = list(csv.DictReader(handle))
    first = studies[0]
    other = next(row for row in studies if row["rsid"] != first["rsid"] and row["pmid"].isdigit())

    def partial(row: dict[str, str], **changes: str) -> PartialRow:
        cells = {"rsid": row["rsid"], "pmid": row["pmid"], **changes}
        return PartialRow(StudyRow, cells, (), ("rsid", "pmid"))

    prior = partial(first)
    fresh = partial(other)
    repeat = partial(other, pmid=f"[PMID: {other['pmid']}]", conclusion=first["study_design"])
    invalid = partial(other, trait_efo_id=other["rsid"])
    seed = append_partial_rows(tmp_path, path.name, [prior])
    assert "repeated" not in str(seed)
    inputs = [prior, invalid, fresh, repeat, prior]
    report = append_partial_rows(tmp_path, path.name, inputs)
    assert [o.status for o in report.outcomes] == [
        "already_present",
        "invalid",
        "added",
        "repeated_in_batch",
        "already_present",
    ]
    assert report.repeated_in_batch == [report.outcomes[3]]
    assert not report.repeated_in_batch[0].differences
    assert report.already_present == [report.outcomes[0], report.outcomes[-1]]
    assert "1 repeated in batch" in str(report)
    assert "conclusion" not in report.header_extended
    assert not report.differs
    lap = append_partial_rows(tmp_path, path.name, [fresh, repeat])
    assert lap.already_present == lap.outcomes and not lap.repeated_in_batch
    assert "repeated" not in str(lap)


def test_status_registry_matches_both_appenders(tmp_path: Path) -> None:
    cells = {"rsid": "rs10455872", "pmid": "32678081"}
    partial = PartialRow(StudyRow, cells, (), ("rsid", "pmid"))
    bad = PartialRow(StudyRow, {**cells, "trait_efo_id": cells["rsid"]}, (), partial.match_on)
    first = append_partial_rows(tmp_path, "studies.csv", [bad, partial, partial])
    second = draft.append_rows(
        tmp_path, "studies.csv", [StudyRow(**cells), StudyRow(**cells, trait_efo_id="EFO_0009762")]
    )
    unkeyed = draft.append_rows(
        tmp_path,
        "repeat_alleles.csv",
        [RepeatAlleleRow(gene="HTT", repeat_unit="CAG", measure_min=27, measure_max=35, conclusion="i")],
    )
    outcomes = [o for report in (first, second, unkeyed) for o in report.outcomes]
    assert {o.status for o in outcomes} == draft._ROW_STATUSES
    assert {o.status for r in (first, second, unkeyed) for o in r.added} == {"added", "appended_unkeyed"}
    assert {o.status for o in outcomes if o.covered} == {"added", "already_present", "repeated_in_batch"}
    with pytest.raises(ValueError, match="draft outcome"):
        draft.RowOutcome(None, "unknown")
