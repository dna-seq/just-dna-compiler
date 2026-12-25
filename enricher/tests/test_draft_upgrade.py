"""A drafter that supplies state leaves no upgrade for the author (RM624, review C4)."""

import csv
from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_enricher import civic_build, clinvar_build, pubmind_build
from just_dna_enricher.civic_draft import (
    CivicDraftError,
    _fold,
    _snapshot_rows,
    _variant_row,
    draft_panel_from_civic,
)
from just_dna_enricher.drafting import DRAFT_PROVIDERS
from just_dna_enricher.gwas_draft import draft_from_gwas
from just_dna_enricher.mitomap_draft import draft_panel_from_mitomap_miss
from just_dna_enricher.pubmind_draft import draft_gene_panel_from_pubmind
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER

from enricher.tests.test_civic_draft import SLICE
from enricher.tests.test_clinical import FIXTURE, _drafted_panel
from enricher.tests.test_clinvar_draft import _RECORD
from enricher.tests.test_gwas_draft import _build_lane
from enricher.tests.test_pubmind_build import _source_rows, _tiny
from enricher.tests.test_pubmind_draft import _clinvar_snapshot


def _civic_snapshot(root: Path) -> Path:
    return civic_build.build_snapshot(
        SLICE / "ClinicalEvidenceSummaries.tsv",
        SLICE / "VariantSummaries.tsv",
        SLICE / "MolecularProfileSummaries.tsv",
        root / "civic",
        release="01-Aug-2026",
    ).out_dir


def test_civic_fold_refuses_disagreement_even_if_contestation_was_missed(tmp_path: Path) -> None:
    records = _snapshot_rows(_civic_snapshot(tmp_path))
    record = next(r for r in records if r["direction"] == "risk" and r["rsid"])
    first = _variant_row(record)
    opposed = _variant_row({**record, "direction": "protective"})
    with pytest.raises(CivicDraftError, match="disagrees on direction or state"):
        _fold([first, opposed], dataset=None)


def _draft_pubmind(spec: Path, root: Path) -> None:
    # The two recorded slices have no common position. Give the gene map HFE C282Y and
    # isolate one recorded call, since the full set of PVIDs there is rightly withheld.
    record = next(row for row in _source_rows() if row["PVID"] == "PVID926871")
    table = _tiny(root, "\t".join(record.values()) + "\n")
    snapshot = pubmind_build.build_snapshot(table, root / "pubmind")
    locus = {
        "gene": "HFE",
        "chrom": record["#Chr"],
        "start": int(record["Start"]),
        "ref": record["Ref"],
        "alt": record["Alt"],
        "rsid": "rs1800562",
        "clin_sig": None,
        "review_status": None,
        "review_stars": None,
        "condition": None,
        "variation_id": None,
    }
    draft_gene_panel_from_pubmind(
        spec,
        ["HFE"],
        snapshot=_clinvar_snapshot(root, [locus]),
        pubmind_snapshot=snapshot.out_dir,
        clin_sig=frozenset({"benign"}),
        offline=True,
    )


@pytest.mark.parametrize("provider", [p.name for p in DRAFT_PROVIDERS.values() if p.table == "variants.csv"])
def test_fresh_variant_draft_is_already_upgraded(
    provider: str, tmp_path: Path, request: pytest.FixtureRequest
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    match provider:
        case "clinvar":
            clinvar_build.build_snapshot(FIXTURE, tmp_path / "clinvar")
            _drafted_panel(spec, tmp_path / "clinvar")
        case "pubmind":
            _draft_pubmind(spec, tmp_path)
        case "mitomap":
            draft_panel_from_mitomap_miss(spec, snapshot=request.getfixturevalue("mitomap_miss_snapshot"))
        case "civic":
            draft_panel_from_civic(spec, snapshot=_civic_snapshot(tmp_path), offline=True)
        case "gwas_catalog":
            # RM608: a stub states no `state`, so it leaves no upgrade and nothing below to check.
            draft_from_gwas(spec, gene="APOE", reference=_build_lane(tmp_path / "cache"), dry_run=False)
            with (spec / "variants.csv").open(encoding="utf-8", newline="") as handle:
                stubbed = list(csv.DictReader(handle))
            assert stubbed and {row["state"] for row in stubbed} == {TEMPLATE_PLACEHOLDER}
            return
        case _:
            pytest.fail(f"Supply a recorded fixture for {provider}")

    # A stubbed state leaves the direction decision to the author. Fill only the other stubs
    # and reload through the compiler so a missing axis in the CSV cannot escape the guard.
    path = spec / "variants.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        cells = [r for r in csv.DictReader(handle) if r["state"] != TEMPLATE_PLACEHOLDER]
    if provider == "civic":
        # Use the positioned rows and the protective rsID whose alleles the ClinVar fixture supplies.
        cells = [r for r in cells if r["alts"] or r["rsid"] == _RECORD["rsid"]]
        assert {r["direction"] for r in cells} == {"risk", "protective"}
    assert cells
    for row in cells:
        if row["genotype"] == TEMPLATE_PLACEHOLDER:
            pair = (row["ref"], row["alts"])
            if not row["alts"]:
                assert row["rsid"] == _RECORD["rsid"]
                pair = (_RECORD["ref"], _RECORD["alt"])
            row["genotype"] = row["alts"] if row["chrom"] == "MT" else "/".join(sorted(pair))
        if row["conclusion"] == TEMPLATE_PLACEHOLDER:
            row["conclusion"] = row["clin_sig"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    rows, errors, _ = load_csv_rows(path, VariantRow, path.name)
    assert not errors
    assert rows
    for variant in rows:
        assert variant.upgraded() == variant
        assert variant.needs_upgrade is False
        assert variant.stat_significance == "unknown"
