"""RM630: the AVI artifact can only miss an allele the pass could look up."""

import csv
from pathlib import Path

import pytest
from just_dna_enricher import alphagenome_check as ac
from just_dna_enricher.atlas_client import (
    AtlasNotScored,
    AtlasRefMismatch,
    AtlasRefused,
    AtlasRetired,
    AtlasUnavailable,
)
from just_dna_enricher.verification import examples

from enricher.tests.test_alphagenome_check import (
    STRADDLED_THRESHOLD,
    _avi_snapshot,
    _hfe_multiallelic,
    _hfe_rows,
    _Stub,
)


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_no_table_warns_once_with_bounded_examples(tmp_path: Path) -> None:
    rows = _hfe_rows("variants.csv")
    _write(tmp_path / "variants.csv", rows)
    labels = [r["rsid"] for r in rows if not r["chrom"]]
    sites = {(int(r["start"]), r["ref"]) for r in rows if r["chrom"]}
    result = ac.check_variant_impact(tmp_path, reference=_avi_snapshot(tmp_path, sites), write=False)
    assert result.warnings == [
        f"Unplaced rows ({len(labels)}). No resolution.csv injected — run the resolver "
        f"({len(labels)}): {examples(labels)}"
    ]


def test_one_missing_key_leaves_real_snapshot_misses_in_place(tmp_path: Path) -> None:
    rows = _hfe_rows("variants.csv")
    missing = _hfe_multiallelic()["variant_key"]
    loci = [r for r in _hfe_rows("resolution.csv") if r["variant_key"] != missing]
    _write(tmp_path / "variants.csv", rows)
    _write(tmp_path / "resolution.csv", loci)
    sites = {(int(r["start"]), r["ref"]) for r in loci if len(r["ref"]) == 1}
    absent = {r["variant_key"] for r in loci if len(r["ref"]) > 1}
    positional = {f"{r['chrom']}:{r['start']} {r['ref']}>{r['alts']}" for r in rows if r["chrom"]}
    labels = positional | {r["rsid"] for r in rows if r["rsid"]}
    result = ac.check_variant_impact(tmp_path, reference=_avi_snapshot(tmp_path, sites), write=False)
    assert absent and set(result.decided) == labels - absent - {missing}
    assert result.subjects == len(labels)
    assert result.unanswered == [
        (r["rsid"], "unplaced" if r["rsid"] == missing else "absent_from_snapshot")
        for r in rows
        if r["rsid"] in absent | {missing}
    ]
    assert result.warnings == [f"Unplaced rows (1). No usable GRCh38 locus in resolution.csv (1): {missing}"]


def test_no_usable_locus_and_no_called_alt_share_one_warning(tmp_path: Path) -> None:
    locus = _hfe_multiallelic()
    key = locus["variant_key"]
    rows = [r for r in _hfe_rows("variants.csv") if r["rsid"]]
    called = next(r for r in rows if r["rsid"] == key)
    others = [r for r in rows if r["rsid"] != key]
    labels = [r["rsid"] for r in others]
    unmatched = [called | {"genotype": gt} for gt in ("A/A", "C/C")]
    _write(tmp_path / "variants.csv", others + unmatched + [called])
    loci = [r for r in _hfe_rows("resolution.csv") if r["variant_key"] in labels]
    _write(tmp_path / "resolution.csv", [locus] + [r | {"genome_build": "GRCh37"} for r in loci])
    reference = _avi_snapshot(tmp_path, {(int(locus["start"]), locus["ref"])})
    result = ac.check_variant_impact(tmp_path, reference=reference, write=False)
    assert result.warnings == [
        f"Unplaced rows ({len(others + unmatched)}). No usable GRCh38 locus in resolution.csv "
        f"({len(labels)}): {examples(labels)}. Genotype names no placed ALT "
        f"({len(unmatched)}): {examples([key for _ in unmatched])}"
    ]
    assert result.unanswered == [(r["rsid"], "unplaced") for r in others + unmatched]
    assert result.decided == [key]
    assert result.subjects == len({*labels, key})


@pytest.mark.parametrize("missing", ["ref", "alts"])
def test_an_incomplete_position_can_use_a_placement(tmp_path: Path, missing: str) -> None:
    locus = _hfe_multiallelic()
    row = next(r for r in _hfe_rows("variants.csv") if r["rsid"] == locus["variant_key"])
    position = {field: locus[field] for field in ("chrom", "start", "ref", "alts")}
    _write(tmp_path / "variants.csv", [row | position | {missing: ""}])
    reference = _avi_snapshot(tmp_path, {(int(locus["start"]), locus["ref"])})
    before = ac.check_variant_impact(tmp_path, reference=reference, write=False)
    _write(tmp_path / "resolution.csv", [locus])
    after = ac.check_variant_impact(tmp_path, reference=reference, write=False)
    assert after.decided and before.unanswered == [(after.decided[0], "unplaced")]
    assert not after.unanswered and not after.warnings


def test_position_zero_is_still_a_lookup(tmp_path: Path) -> None:
    row = next(r for r in _hfe_rows("variants.csv") if r["chrom"])
    _write(tmp_path / "variants.csv", [row | {"start": "0"}])
    reference = _avi_snapshot(tmp_path, {(0, row["ref"])})
    result = ac.check_variant_impact(tmp_path, reference=reference, write=False)
    assert result.decided == [f"{row['chrom']}:0 {row['ref']}>{row['alts']}"]


def test_unanswered_reasons_across_placement_lookup_and_refinement(tmp_path: Path) -> None:
    """Walk the public pass, including the more specific Atlas failures beyond the five common cases."""
    rows = _hfe_rows("variants.csv")
    _write(tmp_path / "variants.csv", rows)
    loci = _hfe_rows("resolution.csv")
    sites = {(int(r["start"]), r["ref"]) for r in loci if len(r["ref"]) == 1}
    reference = _avi_snapshot(tmp_path, sites)
    reports = [ac.check_variant_impact(tmp_path, reference=reference, write=False)]
    _write(tmp_path / "resolution.csv", loci)
    stub = _Stub(
        AtlasRefMismatch("reference base: G."),
        AtlasNotScored("not scored"),
        AtlasUnavailable("unavailable"),
        AtlasRefused("refused"),
        AtlasRetired("retired"),
    )
    reports.append(
        ac.check_variant_impact(tmp_path, reference=reference, threshold=STRADDLED_THRESHOLD, write=False)
    )
    for offline, client in [(True, None), (False, None), (False, stub)]:
        reports.append(
            ac.check_variant_impact(
                tmp_path,
                reference=reference,
                threshold=STRADDLED_THRESHOLD,
                declared_use="non_commercial",
                offline=offline,
                client=client,
                write=False,
            )
        )
    assert {reason for report in reports for _, reason in report.unanswered} == {
        "unplaced",
        "absent_from_snapshot",
        "offline",
        "undeclared_use",
        "unreachable",
        "not_scored",
        "no_client",
        "ref_mismatch",
        "refused",
        "retired",
    }
