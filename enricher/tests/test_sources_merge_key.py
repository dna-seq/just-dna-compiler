"""`merge_sources_csv` keys a source through the keying layer (RM543, D5): one source in two cases is one row."""

from pathlib import Path

from just_dna_enricher.licensing import merge_sources_csv
from just_dna_format.sources import SourceRow


def test_a_hand_written_source_in_another_case_is_merged_not_duplicated(tmp_path: Path) -> None:
    existing = [SourceRow(source="gnomAD", layer="frequency", license="ODbL")]
    out = merge_sources_csv(
        [SourceRow(source="gnomad", layer="frequency")], tmp_path / "sources.csv", existing
    )
    assert [(r.source, r.layer, r.license) for r in out] == [("gnomAD", "frequency", "ODbL")]


def test_two_different_sources_stay_two_rows(tmp_path: Path) -> None:
    out = merge_sources_csv(
        [SourceRow(source="clinvar", layer="frequency")],
        tmp_path / "sources.csv",
        [SourceRow(source="gnomad", layer="frequency")],
    )
    assert sorted(r.source for r in out) == ["clinvar", "gnomad"]
