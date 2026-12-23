"""RM602 — an offline rewrite keeps the placement only a study lead uses."""

import csv
import shutil
from collections import Counter
from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_csv_rows, load_overlay
from just_dna_compiler.compiler.resolution_step import read_resolution
from just_dna_compiler.compiler.subjects import _StudyIndex
from just_dna_enricher.cli import app
from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.enrich.subjects import _subject_rows
from just_dna_format.layout import resolve_sidecar
from just_dna_format.overrides import OverrideRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import StudyRow
from typer.testing import CliRunner

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _placements(path: Path, lead: str) -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
    assert not errors, errors
    return [row for row in rows if row.variant_key == lead]


def _compiler_keys(spec: Path) -> set[str]:
    build = spec_genome_build(spec)
    studies, errors, _ = load_csv_rows(spec / "studies.csv", StudyRow, "studies.csv", genome_build=build)
    assert not errors, errors
    overrides, errors, _ = load_overlay(spec)
    assert not errors, errors
    resolution = read_resolution(spec, overrides, resolve=True, genome_build=build, strict=False)
    assert not resolution.errors, resolution.errors
    return _StudyIndex(studies, resolution=resolution.table, genome_build=build).placement_keys


@pytest.mark.parametrize(
    "spec",
    sorted(
        p.parent for p in _EXAMPLE.parent.glob("*/studies.csv") if resolve_sidecar(p.parent, "resolution.csv")
    ),
    ids=lambda spec: spec.name,
)
def test_rewrite_uses_the_compilers_study_placement_keys(spec: Path) -> None:
    path = resolve_sidecar(spec, "resolution.csv")
    assert path is not None
    recorded, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
    assert not errors, errors
    build = spec_genome_build(spec)
    # Subtract the ordinary roster before deduplication so even a lead also named as a proxy counts.
    ordinary = _subject_rows(spec, [], build)
    rewrite = _subject_rows(spec, [], build, recorded_rows=recorded)
    leads = Counter(rewrite) - Counter(ordinary)
    assert {row.variant_key for row in leads} == _compiler_keys(spec)


def _place_by_override(spec: Path, lead: str) -> None:
    path = spec / "resolution.csv"
    rows = _read(path)
    original = next(row for row in rows if row["variant_key"] == lead)
    fields = ("chrom", "start", "ref", "alts", "status")
    with (spec / "overrides.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(OverrideRow.model_fields))
        writer.writeheader()
        for field in fields:
            writer.writerow(
                {
                    "table": path.name,
                    "subject": lead,
                    "member": original["locus_index"],
                    "field": field,
                    "operation": "update",
                    "value": original[field],
                    "reason": "Restore the LPA placement",
                }
            )
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(original))
        writer.writeheader()
        for row in rows:
            if row is original:
                row = {
                    key: row[key]
                    for key in (
                        "variant_key",
                        "rsid",
                        "genome_build",
                        "locus_index",
                        "source",
                        "authority",
                        "source_release",
                    )
                }
                row["status"] = "not_found"
            writer.writerow(row)


@pytest.mark.parametrize("overlay", [False, True], ids=["recorded", "overridden"])
def test_offline_rewrites_keep_the_study_lead_placement(tmp_path: Path, overlay: bool) -> None:
    spec = shutil.copytree(_EXAMPLE, tmp_path / _EXAMPLE.name)
    lead = "rs10455872"
    resolution = spec / "resolution.csv"
    before = _placements(resolution, lead)
    [placement] = before
    assert placement.source == "cache" and placement.start is not None
    assert any(row["rsid"] == lead for row in _read(spec / "studies.csv"))
    # Leave the study as the only author of this rsID, including in the meta conditions.
    meta = spec / "meta.csv"
    meta.write_text(
        meta.read_text(encoding="utf-8").replace(f"variant_key={lead}", "gene=LPA"), encoding="utf-8"
    )
    variants = spec / "variants.csv"
    rows = _read(variants)
    assert any(row["rsid"] == lead for row in rows)
    locus = {
        "chrom": placement.chrom or "",
        "start": str(placement.start),
        "ref": placement.ref or "",
        "alts": placement.alts or "",
    }
    with variants.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=[*rows[0], *locus])
        writer.writeheader()
        for row in rows:
            if row["rsid"] == lead:
                row.update(locus, rsid="")
            writer.writerow(row)

    if overlay:
        _place_by_override(spec, lead)
        before = _placements(resolution, lead)
        assert before[0].status == "not_found" and before[0].start is None
    assert lead in _compiler_keys(spec)
    runner = CliRunner()
    for _ in range(2):
        result = runner.invoke(app, ["enrich", str(spec), "--offline"])
        assert result.exit_code == 0, result.output
        assert _placements(resolution, lead) == before
        assert lead in _compiler_keys(spec)
