"""RM605: the join votes by unit, reports by site and preserves the authored spellings."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec

_CODE = "study_effect_units_disagree"
_PHRASE = "site(s) have conflicting study effect units"
_VARIANTS = (
    "rsid,genotype,state,conclusion,gene\n"
    "rs10455872,A/A,neutral,Two copies of the common version.,LPA\n"
    "rs10455872,A/G,risk,One copy of the raising version.,LPA\n"
    "rs10455872,G/G,risk,Two copies of the raising version.,LPA\n"
    "rs429358,T/T,neutral,Common.,APOE\n"
    "rs429358,C/T,risk,One copy.,APOE\n"
)
_REPRO = {"rs10455872": ("OR per copy", "mmHg"), "rs429358": ("OR per copy", "OR per  copy")}
_PANEL = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_klvs_meta"


def _spec(root: Path, units: dict[str, tuple[str, ...]], variants: str = _VARIANTS) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: units\n  title: Units\n"
        "  description: Study units\n  report_title: Units\n"
    )
    (spec / "variants.csv").write_text(variants)
    with (spec / "studies.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["rsid", "pmid", "phenotype_class", "population", "effect_unit"])
        for rsid, cells in units.items():
            for i, cell in enumerate(cells):
                pmid = ("31413261", "30642433", "32678081")[i]
                writer.writerow([rsid, pmid, "EXTREME_SURVIVAL_CC", "European", cell])
    return spec


def _weights(out: Path) -> dict[str, set[str | None]]:
    values: dict[str, set[str | None]] = {}
    for key, unit in pl.read_parquet(out / "weights.parquet", columns=["variant_key", "effect_unit"]).rows():
        values.setdefault(key, set()).add(unit)
    return values


def _messages(warnings: list[str]) -> list[str]:
    return [w for w in warnings if _PHRASE in w]


def test_reproduction_and_two_reverse_laps(tmp_path: Path) -> None:
    spec = _spec(tmp_path, _REPRO)
    signature = content_signature(spec)
    expected = [(rsid, unit) for rsid, units in _REPRO.items() for unit in units]
    digests: set[str] = set()
    messages: set[str] = set()
    for lap in range(3):
        out = tmp_path / f"out-{lap}"
        result = compile_module(spec, out, resolve_with_ensembl=False)
        assert result.success and result.manifest, result.errors
        assert result.manifest.content_signature == signature
        digests.add(result.manifest.artifact.digest)
        assert pl.read_parquet(out / "studies.parquet", columns=["rsid", "effect_unit"]).rows() == expected
        assert _weights(out) == {"rs10455872": {None}, "rs429358": {_REPRO["rs429358"][0]}}
        [message] = _messages(result.manifest.compilation.warnings)
        assert f"1 {_PHRASE}" in message and "rs10455872" in message and "rs429358" not in message
        assert all(repr(unit) in message for unit in _REPRO["rs10455872"])
        messages.add(message)
        if lap < 2:
            spec = reverse_module(out, tmp_path / f"rev-{lap}")
    assert len(digests) == len(messages) == 1


@pytest.mark.parametrize(
    "pair", [_REPRO["rs429358"], _REPRO["rs429358"][::-1], ("OR\u2009per\xa0 copy", " OR per copy ")]
)
def test_first_stating_spelling_wins_only_on_agreement(tmp_path: Path, pair: tuple[str, str]) -> None:
    spec = _spec(tmp_path, {"rs429358": ("", *pair)})
    out = tmp_path / "out"
    result = compile_module(spec, out, resolve_with_ensembl=False)
    assert result.success, result.errors
    assert _weights(out) == {"rs10455872": {None}, "rs429358": {pair[0]}}
    assert _CODE not in result.warnings_summary


def test_case_matters_and_the_same_warning_reaches_both_commands_once(tmp_path: Path) -> None:
    pair = ("mU/l", "MU/l")
    spec = _spec(tmp_path, {"rs429358": pair})
    checked = validate_spec(spec, resolve_with_ensembl=False)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert "rs429358" in message and all(repr(unit) in message for unit in pair)
    assert checked.warnings_summary[_CODE] == 1
    for lap in range(2):
        out = tmp_path / f"out-{lap}"
        result = compile_module(spec, out, resolve_with_ensembl=False)
        assert result.success and result.manifest, result.errors
        assert _weights(out)["rs429358"] == {None}
        published = result.manifest.compilation
        assert _messages(result.warnings) == _messages(published.warnings) == [message]
        assert result.warnings_summary[_CODE] == published.warnings_summary[_CODE] == 1


def test_three_null_causes_and_only_one_warning(tmp_path: Path) -> None:
    # rs7412 is present only as a coordinate. Without its placement the two studies never join.
    with (_PANEL / "resolution.csv").open() as stream:
        site = next(r for r in csv.DictReader(stream) if r["rsid"] == "rs7412")
    variants = _VARIANTS.replace("\n", ",,,\n").replace("gene,,,", "gene,chrom,start,ref")
    variants += f",C/T,risk,One copy.,APOE,{site['chrom']},{site['start']},{site['ref']}\n"
    spec = _spec(tmp_path, {**_REPRO, "rs429358": ("",), "rs7412": ("mU/l", "MU/l")}, variants)
    out = tmp_path / "out"
    result = compile_module(spec, out, resolve_with_ensembl=False)
    assert result.success, result.errors
    coordinate = f"{site['chrom']}:{site['start']}:{site['ref']}"
    assert _weights(out) == {key: {None} for key in ("rs10455872", "rs429358", coordinate)}
    [message] = _messages(result.warnings)
    assert f"1 {_PHRASE}" in message and "rs10455872" in message
    assert all(name not in message for name in ("rs429358", "rs7412", coordinate, "mU/l", "MU/l"))


def test_examples_are_bounded_and_count_sites_not_genotypes(tmp_path: Path) -> None:
    variants = _VARIANTS + "rs7412,C/T,risk,One copy.,APOE\nrs2075650,A/G,risk,One copy.,TOMM40\n"
    sites = list(dict.fromkeys(row["rsid"] for row in csv.DictReader(variants.splitlines())))
    spec = _spec(tmp_path, dict.fromkeys(sites, ("mU/l", "MU/l")), variants)
    result = compile_module(spec, tmp_path / "out", resolve_with_ensembl=False)
    assert result.success, result.errors
    [message] = _messages(result.warnings)
    assert f"{len(sites)} {_PHRASE}" in message
    assert {site for site in sites if site in message} == set(sites[:3])
    assert f"(+{len(sites) - 3} more)" in message


def test_only_the_active_join_can_establish_disagreement_under_strict(tmp_path: Path) -> None:
    spec = _spec(tmp_path, {"rs10455872": ("OR per copy",)})
    with (_PANEL / "resolution.csv").open() as stream:
        loci = [row for row in csv.DictReader(stream) if row["rsid"] in _REPRO]
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(loci[0]))
        writer.writeheader()
        writer.writerows(loci)
    site = next(row for row in loci if row["rsid"] == "rs10455872")
    (spec / "studies.csv").write_text(
        "rsid,chrom,start,ref,pmid,effect_unit\n"
        "rs10455872,,,,31413261,OR per copy\n"
        f",{site['chrom']},{site['start']},{site['ref']},30642433,mmHg\n"
    )
    inactive = compile_module(spec, tmp_path / "inactive", resolve_with_ensembl=False)
    assert inactive.success and _CODE not in inactive.warnings_summary, inactive.errors
    assert _weights(tmp_path / "inactive")["rs10455872"] == {"OR per copy"}
    checked = validate_spec(spec, strict=True)
    result = compile_module(spec, tmp_path / "active", strict=True)
    assert checked.valid and result.success, (checked.errors, result.errors)
    assert _weights(tmp_path / "active")["rs10455872"] == {None}
    [message] = _messages(result.warnings)
    assert _messages(checked.warnings) == [message] and "rs10455872" in message


def test_a_site_with_many_units_quotes_bounded_distinct_spellings(tmp_path: Path) -> None:
    source = _PANEL.parent / "longevity_studies"
    with (source / "studies.csv").open(encoding="utf-8") as stream:
        units = list(
            dict.fromkeys(
                row["effect_unit"]
                for row in csv.DictReader(stream)
                if row["rsid"] == "rs10455872" and row["effect_unit"]
            )
        )
    assert len(units) > 3
    result = compile_module(source, tmp_path / "out", resolve_with_ensembl=False)
    assert result.success, result.errors
    [message] = _messages(result.warnings)
    assert {unit for unit in units if repr(unit) in message} == set(units[:3])
    assert f"{len(units)} units" in message and f"(+{len(units) - 3} more)" in message
