"""RM602 — an offline rewrite keeps the placement only a study lead uses."""

import csv
import shutil
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows
from just_dna_enricher.cli import app
from just_dna_format.resolution import ResolutionRow
from typer.testing import CliRunner

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _placements(path: Path, lead: str) -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
    assert not errors, errors
    return [row for row in rows if row.variant_key == lead]


def test_offline_rewrites_keep_the_study_lead_placement(tmp_path: Path) -> None:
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

    runner = CliRunner()
    for _ in range(2):
        result = runner.invoke(app, ["enrich", str(spec), "--offline"])
        assert result.exit_code == 0, result.output
        assert _placements(resolution, lead) == before
