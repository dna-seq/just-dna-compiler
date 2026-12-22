"""RM639: a deprecated cache can make two study handles meet after pre-flight."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, validate_spec
from just_dna_format.vrs import derive_vrs_allele_id

_CODE = "study_effect_units_disagree"
_PHRASE = "site(s) have conflicting study effect units"
_LEGACY = "became one shared locus through the deprecated ensembl_cache placement"
_PANEL = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"
_LATE = "rs10455872"
_EARLY = "rs429358"


@pytest.fixture
def loci() -> dict[str, dict[str, str]]:
    with (_PANEL / "resolution.csv").open(encoding="utf-8") as stream:
        return {r["rsid"]: r for r in csv.DictReader(stream) if r["rsid"] in {_LATE, _EARLY}}


@pytest.fixture
def cache(tmp_path: Path, loci: dict[str, dict[str, str]]) -> Path:
    data = tmp_path / "cache" / "data"
    data.mkdir(parents=True)
    pl.DataFrame(
        [
            {
                "id": r["rsid"],
                "chrom": r["chrom"],
                "start": int(r["start"]),
                "ref": r["ref"],
                "alt": r["alts"],
            }
            for r in loci.values()
        ]
    ).write_parquet(data / "chr.parquet")
    return data.parent


def _spec(root: Path, studies: str, sites: tuple[str, ...] = (_LATE,)) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: units\n  title: Units\n"
        "  description: Study units\n  report_title: Units\n"
    )
    with (_PANEL.parent / "longevity_studies" / "variants.csv").open() as stream:
        rows = [r for r in csv.DictReader(stream) if r["rsid"] in sites]
    with (spec / "variants.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (spec / "studies.csv").write_text("rsid,chrom,start,ref,pmid,effect_unit\n" + studies)
    return spec


def _split(site: dict[str, str], unit: str = "mmHg") -> str:
    return (
        f"{site['rsid']},,,,31413261,OR per copy\n"
        f",{site['chrom']},{site['start']},{site['ref']},30642433,{unit}\n"
    )


def _messages(warnings: list[str]) -> list[str]:
    return [w for w in warnings if _PHRASE in w]


def _legacy(spec: Path, out: Path, cache: Path, *, strict: bool = False) -> list[str]:
    with pytest.warns(DeprecationWarning):
        result = compile_module(spec, out, ensembl_cache=cache, strict=strict)
    assert result.success and result.manifest, result.errors
    published = result.manifest.compilation
    assert published.warnings == result.warnings
    assert (
        result.warnings_summary.get(_CODE, 0)
        == published.warnings_summary.get(_CODE, 0)
        == len(_messages(result.warnings))
    )
    return result.warnings


@pytest.mark.parametrize("strict", [False, True])
def test_cache_joins_the_coordinate_study_on_every_compile(
    tmp_path: Path, cache: Path, loci: dict[str, dict[str, str]], strict: bool
) -> None:
    spec = _spec(tmp_path, _split(loci[_LATE]))
    checked = validate_spec(spec)
    assert checked.valid and _CODE not in checked.warnings_summary, checked.errors
    first = _legacy(spec, tmp_path / "first", cache, strict=strict)
    [warning] = _messages(first)
    assert f"1 {_PHRASE}" in warning and f"{_LATE} ('OR per copy' and 'mmHg')" in warning
    assert _LEGACY in warning and "resolution.csv" in warning and "just-dna-enricher enrich" in warning
    assert first == _legacy(spec, tmp_path / "second", cache, strict=strict)


@pytest.mark.parametrize("mixed", [False, True])
def test_preflight_keeps_its_own_count(
    tmp_path: Path, cache: Path, loci: dict[str, dict[str, str]], mixed: bool
) -> None:
    studies = f"{_EARLY},,,,31413261,mU/l\n{_EARLY},,,,30642433,MU/l\n"
    if mixed:
        studies += _split(loci[_LATE])
    spec = _spec(tmp_path, studies, (_EARLY, _LATE) if mixed else (_EARLY,))
    [early] = _messages(validate_spec(spec).warnings)
    assert f"1 {_PHRASE}" in early and _EARLY in early and _LATE not in early and _LEGACY not in early
    messages = _messages(_legacy(spec, tmp_path / "out", cache))
    if mixed:
        before, after = messages
        assert before == early
        assert f"1 {_PHRASE}" in after and _LEGACY in after and _LATE in after and _EARLY not in after
    else:
        assert messages == [early]


def test_changed_support_counts_even_if_the_set_of_units_is_unchanged(
    tmp_path: Path, cache: Path, loci: dict[str, dict[str, str]]
) -> None:
    spec = _spec(tmp_path, _split(loci[_LATE]) + f"{_LATE},,,,32678081,mmHg\n")
    [early] = _messages(validate_spec(spec).warnings)
    before, after = _messages(_legacy(spec, tmp_path / "out", cache))
    assert before == early and _LEGACY in after and _LATE in after


def test_whitespace_does_not_create_a_conflict(
    tmp_path: Path, cache: Path, loci: dict[str, dict[str, str]]
) -> None:
    spec = _spec(tmp_path, _split(loci[_LATE], "OR per  copy"))
    assert not _messages(_legacy(spec, tmp_path / "out", cache))


def test_injected_table_moves_the_same_site_into_preflight(
    tmp_path: Path, cache: Path, loci: dict[str, dict[str, str]]
) -> None:
    site = loci[_LATE]
    spec = _spec(tmp_path, _split(site))
    [late] = _messages(_legacy(spec, tmp_path / "legacy", cache))
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(site))
        writer.writeheader()
        writer.writerow(site)
    [early] = _messages(validate_spec(spec).warnings)
    result = compile_module(spec, tmp_path / "table")
    assert result.success and _messages(result.warnings) == [early], result.errors
    assert _LEGACY not in early and _LEGACY in late
    assert f"1 {_PHRASE}" in early and _LATE in early
    disabled = compile_module(spec, tmp_path / "disabled", resolve_with_ensembl=False)
    assert disabled.success and _CODE not in disabled.warnings_summary, disabled.errors


def test_expansion_counts_new_keys_even_with_the_same_studies(tmp_path: Path, cache: Path) -> None:
    # Extend test_identity_roundtrip’s compatible loci past the example cap.
    positions = [("1", 1000), ("16", 2000), ("17", 3000), ("18", 4000)]
    pl.DataFrame(
        [{"id": _LATE, "chrom": c, "start": p, "ref": "A", "alt": "G"} for c, p in positions]
    ).write_parquet(cache / "data" / "chr.parquet")
    spec = _spec(tmp_path, f"{_LATE},,,,31413261,mU/l\n{_LATE},,,,30642433,MU/l\n")
    before, after = _messages(_legacy(spec, tmp_path / "out", cache))
    keys: list[str] = []
    for chrom, start in positions:
        key = derive_vrs_allele_id(chrom, start, "A", "G")
        assert key is not None
        keys.append(key)
    assert _LATE in before and _LATE not in after and _LEGACY in after
    assert f"{len(keys)} {_PHRASE}" in after and f"(+{len(keys) - 3} more)" in after
    assert {key for key in keys if key in after} == set(keys[:3])
