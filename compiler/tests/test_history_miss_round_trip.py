"""The two strict diagnoses survive an offline reverse (RM507)."""

import csv
import json
from pathlib import Path
from shutil import copyfile

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.reverse import reconstructed_projection

_HFE = Path(__file__).resolve().parents[2] / "reference_examples/hfe_hemochromatosis"


@pytest.fixture
def misses(tmp_path: Path) -> tuple[Path, dict[str, str | None], str]:
    spec = tmp_path / "spec"
    spec.mkdir()
    copyfile(_HFE / "module_spec.yaml", spec / "module_spec.yaml")
    copyfile(_HFE / "studies.csv", spec / "studies.csv")
    with (_HFE / "variants.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    history, snapshot, unused = list(dict.fromkeys(row["rsid"] for row in rows if row["rsid"]))[:3]
    expected = {history: "dbsnp-157", snapshot: None}
    with (spec / "variants.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(row for row in rows if row["rsid"] in expected)
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,genome_build,status,source,dbsnp_history_release\n"
        + "".join(
            f"{key},{key},GRCh38,not_found,cache,{release or ''}\n" for key, release in expected.items()
        )
    )
    return spec, expected, unused


def _refusal(spec: Path) -> str:
    [sentence] = [e for e in validate_spec(spec, strict=True).errors if "unresolved genomic positions" in e]
    return sentence


def test_miss_round_trip(misses: tuple[Path, dict[str, str | None], str], tmp_path: Path) -> None:
    spec, expected, _ = misses
    first = compile_module(spec, tmp_path / "artifact")
    assert first.manifest, first.errors
    restored = reverse_module(tmp_path / "artifact", tmp_path / "reversed")
    original = _refusal(spec)
    assert (
        "absent from the snapshot read" in original
        and "history was read and supplied no placement" in original
    )
    assert _refusal(restored) == original
    with next(restored.rglob("resolution.csv")).open() as stream:
        assert [
            (r["variant_key"], r["dbsnp_history_release"], r["source"], r["status"], r["genome_build"])
            for r in csv.DictReader(stream)
        ] == [
            (k, v or "", "reversed" if v else "cache", "not_found", "GRCh38")
            for k, v in sorted(expected.items())
        ]
    second = compile_module(restored, tmp_path / "again")
    assert second.manifest, second.errors
    for manifest in (first.manifest, second.manifest):
        assert list(manifest.compilation.resolution_misses.items()) == sorted(expected.items())
    assert reconstructed_projection(first.manifest) == reconstructed_projection(second.manifest)


def test_only_carried_on_build(misses: tuple[Path, dict[str, str | None], str], tmp_path: Path) -> None:
    spec, expected, unused = misses
    history, snapshot = expected
    path = spec / "resolution.csv"
    path.write_text(
        path.read_text().replace(f"{history},GRCh38", f"{history},GRCh37")
        + f"{unused},{unused},GRCh38,not_found,cache,dbsnp-157\n"
    )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert result.manifest.compilation.resolution_misses == {snapshot: None}
    assert "history was read and supplied no placement" not in _refusal(spec)


@pytest.mark.parametrize("bare", [False, True])
def test_no_recorded_cause(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path, bare: bool
) -> None:
    spec, _, _ = misses
    artifact = tmp_path / "artifact"
    assert compile_module(spec, artifact).success
    path = artifact / "manifest.json"
    if bare:
        path.unlink()
    else:
        data = json.loads(path.read_text())
        data["compilation"].pop("resolution_misses", None)
        path.write_text(json.dumps(data))
    restored = reverse_module(artifact, tmp_path / "restored")
    with next(restored.rglob("resolution.csv")).open() as stream:
        assert list(csv.DictReader(stream)) == []


def test_positional_and_proxy_misses(misses: tuple[Path, dict[str, str | None], str], tmp_path: Path) -> None:
    spec, _, _ = misses
    with (_HFE.parent / "pgx_slco1b1_simvastatin/pharm_variants.csv").open() as stream:
        pharm = next(csv.DictReader(stream))
    with (_HFE.parent / "longevity_studies/studies.csv").open() as stream:
        study = next(row for row in csv.DictReader(stream) if row["proxy_rsid"])
    for name, row in [("pharm_variants", pharm), ("studies", study)]:
        with (spec / f"{name}.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
    keys = {pharm["rsid"], study["proxy_rsid"]}
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,status,source\n"
        + "".join(f"{key.upper()},{key},not_found,cache\n" for key in sorted(keys))
    )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert result.manifest.compilation.resolution_misses == dict.fromkeys(keys)
    restored = reverse_module(tmp_path / "artifact", tmp_path / "reversed")
    with next(restored.rglob("resolution.csv")).open() as stream:
        assert {row["variant_key"] for row in csv.DictReader(stream)} == keys


def test_multiple_answers_retain_one_recorded_release(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path
) -> None:
    spec, expected, _ = misses
    key = next(iter(expected))
    releases = ["dbsnp-156", "dbsnp-157"]
    path = spec / "resolution.csv"
    path.write_text(
        "variant_key,rsid,genome_build,locus_index,status,source,dbsnp_history_release\n"
        + "".join(
            f"{key},{key},GRCh38,{index},not_found,cache,{label}\n"
            for index, label in [(0, ""), *enumerate(releases, 1)]
        )
    )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert result.manifest.compilation.resolution_misses == {key: min(releases)}


def test_positioned_proxy_with_a_miss_sibling_is_placed(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path
) -> None:
    spec, _, _ = misses
    longevity = _HFE.parent / "longevity_studies"
    with (longevity / "studies.csv").open() as stream:
        study = next(row for row in csv.DictReader(stream) if row["proxy_rsid"])
    with (longevity / "resolution.csv").open() as stream:
        placed = next(row for row in csv.DictReader(stream) if row["variant_key"] == study["proxy_rsid"])
    with (spec / "studies.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(study))
        writer.writeheader()
        writer.writerow(study)
    key = study["proxy_rsid"]
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(placed))
        writer.writeheader()
        writer.writerow(placed)
        writer.writerow(
            {
                "variant_key": key,
                "rsid": key,
                "locus_index": int(placed["locus_index"]) + 1,
                "status": "not_found",
                "source": "cache",
                "genome_build": placed["genome_build"],
            }
        )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert result.manifest.compilation.resolution_misses == {}


_OVERLAY_HEADER = "table,subject,member,field,operation,value,reason,decided_by,decided_at\n"
_UNREACHABLE = "no artifact of this module can carry"


def _overlay_findings(warnings: list[str]) -> list[str]:
    return [w for w in warnings if w.startswith("overrides.csv:")]


def test_an_update_to_a_carried_miss_is_reachable_on_both_laps(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path
) -> None:
    """RM588: reverse restores a carried miss's row, so an update aimed at it is not called unreachable."""
    spec, expected, _ = misses
    history = next(key for key, release in expected.items() if release)
    (spec / "overrides.csv").write_text(
        _OVERLAY_HEADER
        + f"resolution.csv,{history},0,source_release,update,dbsnp-157,checked by hand,lead,2026-12-19\n"
    )
    first = compile_module(spec, tmp_path / "artifact")
    assert first.manifest, first.errors
    assert history in first.manifest.compilation.resolution_misses
    restored = reverse_module(tmp_path / "artifact", tmp_path / "reversed")
    with next(restored.rglob("resolution.csv")).open() as stream:
        assert history in {row["variant_key"] for row in csv.DictReader(stream)}
    second = compile_module(restored, tmp_path / "again")
    assert second.manifest, second.errors
    laps = [_overlay_findings(m.compilation.warnings) for m in (first.manifest, second.manifest)]
    assert laps[0] == laps[1]
    assert not any(_UNREACHABLE in w for w in laps[0]), laps[0]
    assert not any(_UNREACHABLE in w for w in validate_spec(spec).warnings)


def test_an_update_to_a_miss_on_another_build_stays_unreachable(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path
) -> None:
    """The carried set is the manifest's: a miss on another build is not restored, so nothing changes there."""
    spec, expected, _ = misses
    history = next(key for key, release in expected.items() if release)
    path = spec / "resolution.csv"
    path.write_text(path.read_text().replace(f"{history},GRCh38", f"{history},GRCh37"))
    (spec / "overrides.csv").write_text(
        _OVERLAY_HEADER
        + f"resolution.csv,{history},0,source_release,update,dbsnp-157,checked by hand,lead,2026-12-19\n"
    )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert history not in result.manifest.compilation.resolution_misses
    assert any(
        _UNREACHABLE in w and history in w for w in _overlay_findings(result.manifest.compilation.warnings)
    )


def test_an_update_to_a_carried_proxy_miss_is_reachable(
    misses: tuple[Path, dict[str, str | None], str], tmp_path: Path
) -> None:
    """A study's proxy is a carried subject too (RM507 restores its miss), though no locus row names it."""
    spec, _, _ = misses
    with (_HFE.parent / "longevity_studies/studies.csv").open() as stream:
        study = next(row for row in csv.DictReader(stream) if row["proxy_rsid"])
    with (spec / "studies.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(study))
        writer.writeheader()
        writer.writerow(study)
    proxy = study["proxy_rsid"]
    (spec / "resolution.csv").write_text(f"variant_key,rsid,status,source\n{proxy},{proxy},not_found,cache\n")
    (spec / "overrides.csv").write_text(
        _OVERLAY_HEADER
        + f"resolution.csv,{proxy},0,source_release,update,dbsnp-157,checked by hand,lead,2026-12-19\n"
    )
    result = compile_module(spec, tmp_path / "artifact")
    assert result.manifest, result.errors
    assert proxy in result.manifest.compilation.resolution_misses
    assert not any(_UNREACHABLE in w for w in _overlay_findings(result.manifest.compilation.warnings))
