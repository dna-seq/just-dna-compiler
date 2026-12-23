"""RM562: preserve evidence at the grain of each authored table."""

import csv
import re
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_compiler.draft import PartialRow, append_partial_rows, blank_template
from just_dna_enricher.civic_build import CIVIC_PARQUET
from just_dna_enricher.civic_draft import CivicDraftResult, draft_panel_from_civic
from just_dna_enricher.clinvar_draft import ClinVarDraftResult
from just_dna_enricher.pubmind_draft import PubMindDraftResult
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER

# Three records from civic_01-Nov-2026, written in the builder's emitted order (`civic_build`:
# karyotype, start, ref, alt, then variant_id and evidence_id), which the draft keeps. Two variant
# IDs share an rsID and one citation. Sorting by evidence ID alone would move the last item ahead of 5020.
_VHL = [
    (1755, "N78S (c.233A>G)", 4921, "7728151", 3),
    (1755, "N78S (c.233A>G)", 5020, "17024664", 4),
    (1756, "N78T (c.233A>C)", 4922, "7728151", 2),
]


@pytest.fixture
def snapshot(tmp_path: Path) -> Path:
    snap = tmp_path / "snapshot"
    (snap / "data").mkdir(parents=True)
    (snap / "release.json").write_text('{"dataset":"civic_01-Nov-2026"}', encoding="utf-8")
    frame = pl.DataFrame(
        [
            {
                "chrom": None,
                "start": None,
                "ref": None,
                "alt": None,
                "rsid": "rs5030804",
                "direction": "risk",
                "significance_raw": "Predisposition",
                "evidence_direction_raw": "Supports",
                "variant_id": vid,
                "variant_name": name,
                "gene": "VHL",
                "evidence_id": eid,
                "evidence_level": "C",
                "rating": rating,
                "pmid": pmid,
                "disease": "Von Hippel-Lindau Disease",
                "doid": "14175",
            }
            for vid, name, eid, pmid, rating in _VHL
        ]
    )
    frame.write_parquet(snap / "data" / CIVIC_PARQUET)
    return snap


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    path = tmp_path / "spec"
    path.mkdir()
    example = Path(__file__).resolve().parents[2] / "reference_examples/longevity_studies"
    shutil.copy(example / "module_spec.yaml", path)
    for table in ("variants.csv", "studies.csv"):
        (path / table).write_text(blank_template(table), encoding="utf-8")
    return path


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _ids(row: dict[str, str]) -> list[int]:
    return [int(eid) for eid in re.findall(r"\bevidence (\d+)\b", row["conclusion"])]


def test_vhl_evidence_reaches_exactly_its_variant_and_citation(spec: Path, snapshot: Path) -> None:
    result = draft_panel_from_civic(spec, ["VHL"], snapshot=snapshot, offline=True)
    (variant,) = _rows(spec / "variants.csv")
    studies = _rows(spec / "studies.csv")
    assert _ids(variant) == [r[2] for r in _VHL]
    assert [s["pmid"] for s in studies] == list(dict.fromkeys(r[3] for r in _VHL))
    for study in studies:
        assert _ids(study) == [r[2] for r in _VHL if r[3] == study["pmid"]]
    for row in [variant, *studies]:
        assert row["conclusion"].count("civic_01-Nov-2026") == 1
        assert row["trait_efo_id"] == "DOID:14175"
        for _, _, eid, _, rating in _VHL:
            if eid in _ids(row):
                assert f"rating {rating}" in row["conclusion"]
        for text in ("Predisposition", "Supports", "level C", "Von Hippel-Lindau Disease"):
            assert row["conclusion"].count(text) == len(_ids(row))
    assert variant["phenotype"] == "Von Hippel-Lindau Disease"
    assert all(r.added == r.outcomes for r in result.reports)
    assert result.accounts_for_every_candidate()
    assert result.folded_variants == len(_VHL) - 1
    assert result.folded_studies == len(_VHL) - len(studies)
    for table, count in [("variants.csv", result.folded_variants), ("studies.csv", result.folded_studies)]:
        assert any(
            "additional CIViC evidence item" in w and table in w and str(count) in w for w in result.warnings
        )


def test_redraft_after_authoring_and_round_trip(spec: Path, snapshot: Path, tmp_path: Path) -> None:
    first = draft_panel_from_civic(spec, ["VHL"], snapshot=snapshot, offline=True)
    variants = spec / "variants.csv"
    variants.write_text(variants.read_text().replace(TEMPLATE_PLACEHOLDER, "A/G"), encoding="utf-8")
    before = {r.path: r.path.read_bytes() for r in first.reports}
    second = draft_panel_from_civic(spec, ["VHL"], snapshot=snapshot, offline=True)
    assert not second.added and second.accounts_for_every_candidate()
    assert {r.path: r.path.read_bytes() for r in second.reports} == before
    for report in second.reports:
        assert report.already_present == report.outcomes
        assert len(report.outcomes) == first.added_for(report.csv_name)
    compiled = compile_module(spec, tmp_path / "compiled")
    assert compiled.success, compiled.errors
    reverse_module(tmp_path / "compiled", tmp_path / "reverse")
    again = compile_module(tmp_path / "reverse", tmp_path / "again")
    assert again.success, again.errors
    assert again.manifest.content_signature == compiled.manifest.content_signature


def test_a_single_item_has_no_fold_notice(spec: Path, snapshot: Path) -> None:
    path = snapshot / "data" / CIVIC_PARQUET
    pl.read_parquet(path).head(1).write_parquet(path)
    result = draft_panel_from_civic(spec, snapshot=snapshot, offline=True)
    assert not any("additional CIViC evidence item" in w for w in result.warnings)
    assert result.folded_variants == result.folded_studies == 0


def test_provider_totals_include_the_partial_guard(tmp_path: Path) -> None:
    row = PartialRow(
        VariantRow,
        {"rsid": "rs5030804", "state": "risk", "conclusion": "Predisposition"},
        ("genotype",),
        ("rsid",),
    )
    batch = [row, row]
    report = append_partial_rows(tmp_path, "variants.csv", batch)
    for result in (ClinVarDraftResult(reports=[report]), PubMindDraftResult(reports=[report])):
        assert result.already_present == 0
        assert result.repeated_in_batch == len(batch) - result.added
    assert CivicDraftResult(reports=[report], candidates=len(batch)).accounts_for_every_candidate()


def test_two_civic_ids_disagreeing_on_one_draft_key_withhold_both_tables(spec: Path, snapshot: Path) -> None:
    path = snapshot / "data" / CIVIC_PARQUET
    frame = pl.read_parquet(path)
    dissent = pl.col("variant_id") == _VHL[-1][0]
    frame.with_columns(
        pl.when(dissent).then(pl.lit("protective")).otherwise(pl.col("direction")).alias("direction"),
        pl.when(dissent)
        .then(pl.lit("Protectiveness"))
        .otherwise(pl.col("significance_raw"))
        .alias("significance_raw"),
    ).write_parquet(path)
    result = draft_panel_from_civic(spec, snapshot=snapshot, offline=True)
    assert result.withheld["contested_variant"] == frame.height
    assert result.accounts_for_every_candidate()
    assert not result.added and not _rows(spec / "variants.csv") and not _rows(spec / "studies.csv")
