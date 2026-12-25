"""RM609. The HFE example and the harmonised C282Y record in GWAS_CATALOG_BULK §4."""

import csv
import json
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.gwas import GwasSummaryStatRow
from just_dna_format.integrity import gwas_summary_stat_signature
from just_dna_format.manifest import read_manifest

_HFE = Path(__file__).resolve().parents[2] / "reference_examples" / "hfe_hemochromatosis"
_TABLE = "gwas_summary_stats.csv"
_PARQUET = "gwas_summary_stats.parquet"
_STUDY = "GCST90476442"
_SOURCE = f"gwas_catalog:{_STUDY}"
_STAT = {
    "study_accession": _STUDY,
    "variant_key": "rs1800562",
    "rsid": "rs1800562",
    "effect_allele": "A",
    "other_allele": "G",
    "beta": "0.4635",
    "standard_error": "0.01237",
    "effect_allele_frequency": "0.0669",
    "hm_code": "11",
    "source": _SOURCE,
}


def _write(path: Path, *rows: dict[str, str]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=dict.fromkeys(k for row in rows for k in row))
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    root = tmp_path / "spec"
    shutil.copytree(_HFE, root, ignore=shutil.ignore_patterns("verification.json"))
    with (root / "gwas_effects.csv").open() as stream:
        association = next(row for row in csv.DictReader(stream) if row["study_accession"] == _STUDY)
    assert association["effect_allele"] == _STAT["other_allele"]
    _write(root / "gwas_effects.csv", dict(association, standard_error=""))
    return root


def test_stats_round_trip_without_cross_fill(spec: Path, tmp_path: Path) -> None:
    before, first, second = (tmp_path / name for name in ("before", "first", "second"))
    assert compile_module(spec, before).success
    assert json.loads((before / "manifest.json").read_text())["gwas_summary_stats"] is None
    # The example also contains real underflows with a withheld numeric p-value.
    with (_HFE / "gwas_effects.csv").open() as stream:
        associations = list(csv.DictReader(stream))
    raw = next(r for r in associations if r["p_value"] == "0.0" and not r["p_value_num"])
    # Exercise the legacy odds-ratio shape with a measured HFE odds ratio and a representable p.
    odds = next(
        r
        for r in associations
        if r["effect_measure"] == "OR"
        and r["variant_key"] == _STAT["variant_key"]
        and r["effect_allele"] == _STAT["effect_allele"]
        and r["p_value_num"]
        and r["study_accession"]
    )
    null = dict(
        _STAT,
        study_accession=raw["study_accession"],
        variant_key=raw["variant_key"],
        rsid="",
        beta="",
        standard_error="",
        effect_allele_frequency="",
        hm_code="",
        p_value=raw["p_value"],
        p_value_num="",
        source=raw["study_accession"],
    )
    legacy = dict(
        null,
        study_accession=odds["study_accession"],
        variant_key=odds["variant_key"],
        effect_allele=odds["effect_allele"].lower(),
        odds_ratio=odds["effect_size"],
        p_value=odds["p_value"],
        p_value_num=odds["p_value_num"],
        source=odds["study_accession"],
    )
    rows = [_STAT, null, legacy]
    (spec / "derived").mkdir()
    _write(spec / "derived" / _TABLE, *rows)
    result = compile_module(spec, first)
    assert result.success, result.errors
    curated = "gwas_effects.parquet"
    assert (before / curated).read_bytes() == (first / curated).read_bytes()
    assert pl.read_parquet(first / curated)["standard_error"].to_list() == [None]
    original = read_manifest(before / "manifest.json")
    manifest = read_manifest(first / "manifest.json")
    assert manifest.artifact.digest != original.artifact.digest
    assert manifest.content_signature == original.content_signature
    assert manifest.gwas_effects == original.gwas_effects
    block = manifest.gwas_summary_stats
    assert block is not None
    assert block.sources == sorted({r["source"] for r in rows})
    assert block.row_count == len(rows)
    assert block.signature == gwas_summary_stat_signature(
        [GwasSummaryStatRow.model_validate({k: v for k, v in row.items() if v}) for row in rows]
    )
    assert f"derived/{_TABLE}" in {entry.name for entry in manifest.derived}
    assert _TABLE not in {entry.name for entry in manifest.inputs}
    frame = pl.read_parquet(first / _PARQUET)
    assert frame["hm_code"].to_list() == [int(_STAT["hm_code"]), None, None]
    assert frame["p_value_num"].to_list() == [None, None, float(odds["p_value_num"])]
    rev = tmp_path / "rev"
    reverse_module(first, rev)
    with (rev / _TABLE).open() as stream:
        recovered = list(csv.DictReader(stream))
    assert [{k: v for k, v in r.items() if v} for r in recovered] == [
        {k: v for k, v in r.items() if v} for r in rows
    ]
    assert compile_module(rev, second).success
    again = read_manifest(second / "manifest.json")
    assert again.artifact.digest == manifest.artifact.digest
    assert again.content_signature == manifest.content_signature
    assert again.gwas_summary_stats == block
    assert again.gwas_effects == manifest.gwas_effects


@pytest.mark.parametrize(
    "field,value",
    [
        ("study_accession", "GCST"),
        ("study_accession", _STUDY.lower()),
        ("study_accession", ""),
        ("variant_key", ""),
        ("effect_allele", ""),
        ("other_allele", ""),
        ("effect_allele", "zz"),
        ("other_allele", "ZZ"),
        ("source", " "),
        ("beta", "nan"),
        ("odds_ratio", "inf"),
        ("standard_error", "-1"),
        ("effect_allele_frequency", "1.2"),
        ("p_value_num", "0"),
        ("hm_code", "1.5"),
        ("hm_code", str(2**63)),
        ("odds_ratio", "-1"),
        ("rsid", "rs1800562x"),
        ("other_allele", "a"),
    ],
)
def test_bad_stats_refused_before_output(spec: Path, tmp_path: Path, field: str, value: str) -> None:
    _write(spec / _TABLE, {**_STAT, field: value})
    check = validate_spec(spec)
    result = compile_module(spec, tmp_path / "out")
    assert not check.valid and not result.success
    assert any(field in e and _TABLE in e for e in set(check.errors) & set(result.errors))
    assert not (tmp_path / "out").exists()


def test_duplicates_compare_stated_facts_within_an_oriented_key(spec: Path, tmp_path: Path) -> None:
    changed = dict(_STAT, beta="-0.4635")
    _write(
        spec / _TABLE,
        _STAT,
        _STAT,
        dict(_STAT, effect_allele="a", other_allele="g", variant_key="RS1800562"),
        dict(changed, effect_allele="G", other_allele="A"),
        dict(changed, other_allele="T"),
        dict(changed, effect_allele="T"),
    )
    assert not any("different values" in w for w in validate_spec(spec).warnings)
    _write(
        spec / _TABLE,
        _STAT,
        dict(
            changed,
            variant_key="RS1800562",
            effect_allele="a",
            other_allele="g",
        ),
    )
    check = validate_spec(spec)
    result = compile_module(spec, tmp_path / "out")
    assert check.valid and result.success
    [finding] = [w for w in check.warnings if _TABLE in w and "different values" in w]
    assert "beta" in finding and result.warnings.count(finding) == 1
    assert (
        read_manifest(tmp_path / "out" / "manifest.json").compilation.warnings_summary["fact_rows_contradict"]
        == 1
    )


@pytest.mark.parametrize("strict", [False, True])
def test_orphan_and_study_licence(spec: Path, tmp_path: Path, strict: bool) -> None:
    _write(spec / _TABLE, dict(_STAT, variant_key="rs2802292", rsid=""))
    check = validate_spec(spec, strict=strict)
    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert check.valid and result.success
    published = read_manifest(tmp_path / "out" / "manifest.json").compilation
    [orphan] = [w for w in check.warnings if "gwas_summary_stats.csv carries statistics for" in w]
    assert "Regenerate the table or restore the variant the row names" in orphan
    for fragment in ("gwas_summary_stats.csv carries statistics for", "their terms are unrecorded"):
        [warning] = [w for w in check.warnings if fragment in w]
        assert result.warnings.count(warning) == published.warnings.count(warning) == 1
    assert any(_SOURCE in w for w in check.warnings)
    with (spec / "sources.csv").open() as stream:
        sources = list(csv.DictReader(stream))
    terms = next(r for r in sources if r["source"] == "gwas_catalog")
    _write(spec / "sources.csv", *sources, dict(terms, source=_SOURCE))
    _write(spec / _TABLE, dict(_STAT, variant_key="RS1800562", rsid=""))
    checked = validate_spec(spec, strict=strict)
    assert checked.valid, checked.errors
    paired = compile_module(spec, tmp_path / "paired", strict=strict)
    assert paired.success, paired.errors
    assert not any(_SOURCE in w or _TABLE in w for w in checked.warnings + paired.warnings)


def test_overlay_cannot_rewrite_a_studys_oriented_estimates(spec: Path, tmp_path: Path) -> None:
    flipped = dict(
        _STAT, effect_allele=_STAT["other_allele"], other_allele=_STAT["effect_allele"], beta="-0.4635"
    )
    _write(spec / _TABLE, _STAT, flipped)
    (spec / "overrides.csv").write_text(
        "table,subject,member,operation,field,value,reason\n"
        f"{_TABLE},{_STUDY},{_STAT['variant_key']},update,beta,0.5,HFE study file\n"
    )
    out = tmp_path / "out"
    check = validate_spec(spec)
    compiled = compile_module(spec, out)
    assert not check.valid and not compiled.success
    assert any("overrides.csv" in e and _TABLE in e for e in set(check.errors) & set(compiled.errors))
    assert not out.exists()


def test_zero_estimates_remain_a_fixed_point(spec: Path, tmp_path: Path) -> None:
    """The generic CSV writer renders integral floats as integers, including a signed zero."""
    _write(spec / _TABLE, dict(_STAT, beta="-0.0", standard_error="-0", effect_allele_frequency="-0.0"))
    first, second = tmp_path / "first", tmp_path / "second"
    assert compile_module(spec, first).success
    reverse_module(first, tmp_path / "rev")
    assert compile_module(tmp_path / "rev", second).success
    assert (first / _PARQUET).read_bytes() == (second / _PARQUET).read_bytes()
    assert (
        read_manifest(first / "manifest.json").gwas_summary_stats
        == read_manifest(second / "manifest.json").gwas_summary_stats
    )
