"""RM761 through the public authoring and compilation paths."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec
from just_dna_compiler.compiler.subjects import MODULE_LOCUS_TABLES
from just_dna_compiler.draft import append_rows, model_for
from just_dna_compiler.scaffold import companions_for

_MARKERS = "ancestry_markers.csv"
_GROUPS = "ancestry_groups.csv"
_PARAMS = "ancestry_parameters.csv"
_HEADER = "rsid,chrom,start,ref,alt,allele_counts,allele_numbers,allele_frequencies\n"
_SITE = "rs515726117,16,23603657,AC,A,"
_OTHER = "rs429358,19,44908684,T,C,"


def _fixture_counts() -> tuple[list[int], list[int]]:
    source = Path(__file__).resolve().parents[2] / "reference_examples/hboc_palb2/frequencies.csv"
    with source.open() as stream:
        groups = {r["population"]: r for r in csv.DictReader(stream) if r["rsid"] == _SITE.split(",")[0]}
    ac, an = ([int(groups[g][field]) for g in ("afr", "ami")] for field in ("allele_count", "allele_number"))
    return ac, an


_AC, _AN = _fixture_counts()
_AFR_N, _AMI_N = ((n + 1) // 2 for n in _AN)
_TOO_MANY = f"0|0,2|{2 * _AMI_N + 1},"
_GROUP_ROWS = f"2,ami,Amish,,{_AMI_N}\n1,afr,African,AFR,{_AFR_N}\n"
_PARAM = "vote,temperature,0.5,chosen\n"


def _panel(spec: Path, markers: str, groups: str = _GROUP_ROWS, parameters: str = _PARAM) -> Path:
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: rm761\n  title: RM761\n  description: reference panel\n"
        "  report_title: Ancestry\ngenome_build: GRCh38\n"
    )
    (spec / _MARKERS).write_text(_HEADER + markers)
    (spec / _GROUPS).write_text("population_index,population,source_label,ancestry,n_people\n" + groups)
    (spec / _PARAMS).write_text("method,parameter,value,basis\n" + parameters)
    return spec


@pytest.mark.parametrize("counts", [True, False])
def test_panel_only_round_trip(tmp_path: Path, counts: bool) -> None:
    # The first site's counts come from the shipped gnomAD fixture. Exercise zero and unknown separately.
    ac, an = _AC, _AN
    first = "|".join(map(str, ac)) + "," + "|".join(map(str, an)) + "," if counts else ",,0.5|"
    rows = _SITE + first + "\n" + _OTHER + ("|0,|0," if counts else ",,|") + "\n"
    spec = _panel(tmp_path / "spec", rows)
    out, back = tmp_path / "out", tmp_path / "back"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert result.manifest.stats.variant_count == 0
    assert _MARKERS not in MODULE_LOCUS_TABLES
    frame = pl.read_parquet(out / "ancestry_markers.parquet")
    assert set(frame.columns) == {"module", *_HEADER.strip().split(",")}
    assert frame.schema["allele_counts"] == frame.schema["allele_numbers"] == pl.List(pl.Int64)
    assert frame.schema["allele_frequencies"] == pl.List(pl.Float64)
    if counts:
        assert frame["allele_counts"].to_list() == [ac, [None, 0]]
        assert frame["allele_numbers"].to_list() == [an, [None, 0]]
    else:
        assert frame["allele_frequencies"].to_list() == [[0.5, None], [None, None]]
    reverse_module(out, back)
    assert not list(back.rglob("resolution.csv"))
    for table in (_MARKERS, _GROUPS, _PARAMS):
        assert (back / table).read_text() == (spec / table).read_text()
    again = compile_module(back, tmp_path / "again")
    assert again.success, again.errors
    assert result.manifest.artifact.digest == again.manifest.artifact.digest
    assert result.manifest.content_signature == again.manifest.content_signature == content_signature(spec)


def test_content_tracks_group_indices_and_values(tmp_path: Path) -> None:
    spec = _panel(tmp_path / "spec", _SITE + ",,0.50|\n" + _OTHER + ",,|0.2\n")
    original = content_signature(spec)
    (spec / _GROUPS).write_text(
        "population_index,population,source_label,ancestry,n_people\n"
        + "".join(reversed(_GROUP_ROWS.splitlines(keepends=True)))
    )
    (spec / _MARKERS).write_text(
        _HEADER + _OTHER + ",,|0.20\n" + _SITE.replace(",16,", ",chr16,") + ",,0.5|\n"
    )
    assert content_signature(spec) == original
    for table, old, new in ((_GROUPS, "2,ami", "1,ami"), (_MARKERS, "0.5", "0.4"), (_PARAMS, "0.5", "0.4")):
        path = spec / table
        saved = path.read_text()
        changed = saved.replace(old, new)
        if table == _GROUPS:
            changed = changed.replace("1,afr", "2,afr")
        path.write_text(changed)
        assert content_signature(spec) != original
        path.write_text(saved)


@pytest.mark.parametrize(
    ("markers", "code"),
    [
        (_SITE + ",,0.1", "ancestry_list_length"),
        (_SITE + "0|1,2|2,0|0.5", "ancestry_marker_shape"),
        (_SITE + "0|1,,", "ancestry_marker_shape"),
        (_SITE + ",,0|1\n" + _OTHER + "0|0,2|2,", "ancestry_mixed_shapes"),
        (_SITE + "0|,2|2,", "ancestry_half_known_count"),
        (_SITE + "|1,|0,", "ancestry_count_above_number"),
        (_SITE + "3|0,2|2,", "ancestry_count_above_number"),
        (_SITE + _TOO_MANY, "ancestry_number_above_sample"),
        (_SITE + ",,0|1\n,chr16,23603657,AC,C,,,0|1", "ancestry_repeated_position"),
        (_SITE.replace("23603657", "999999999") + ",,0|1", "coordinate_beyond_contig"),
        *[
            (_SITE + cell, "row_rejected")
            for cell in ("-1|0,2|2,", "1.1|0,2|2,", "0|0,2|inf,", ",,nan|0", ",,-0.1|", ",,1.1|", ",,inf|")
        ],
        *[
            (_SITE.replace(",AC,A,", bad) + ",,0|1", "row_rejected")
            for bad in (",Z,A,", ",AC,Z,", ",AC,A|T,")
        ],
    ],
)
def test_marker_refusal(tmp_path: Path, markers: str, code: str) -> None:
    spec = _panel(tmp_path / "spec", markers + "\n")
    _refused(spec, code)


def _refused(spec: Path, code: str) -> None:
    out = spec.parent / "out"
    for result in (validate_spec(spec), compile_module(spec, out)):
        assert code in result.errors_summary, result.errors
        if code == "ancestry_repeated_position":
            assert "twice" in " ".join(result.errors)
    assert not out.exists()


@pytest.mark.parametrize(
    ("table", "rows", "code"),
    [
        (_GROUPS, None, "ancestry_groups_missing"),
        (_MARKERS, None, "ancestry_markers_missing"),
        (_GROUPS, _GROUP_ROWS.replace("2,ami", "3,ami"), "ancestry_index_gap"),
        (_GROUPS, _GROUP_ROWS.replace("ami", "AFR"), "ancestry_population_repeated"),
        (_GROUPS, _GROUP_ROWS.replace("2,ami", "1,ami"), "duplicate_row_key"),
        (_GROUPS, _GROUP_ROWS.replace("AFR", "XYZ"), "row_rejected"),
        (_GROUPS, _GROUP_ROWS.replace(str(_AMI_N), "-1"), "row_rejected"),
        (_PARAMS, _PARAM * 2, "duplicate_row_key"),
        (_PARAMS, _PARAM.replace("0.5", "NaN"), "row_rejected"),
    ],
)
def test_companions(tmp_path: Path, table: str, rows: str | None, code: str) -> None:
    spec = _panel(tmp_path / "spec", _SITE + ",,0.5|\n")
    path = spec / table
    if rows is None:
        path.unlink()
    else:
        path.write_text(path.read_text().splitlines()[0] + "\n" + rows)
    _refused(spec, code)


@pytest.mark.parametrize("cell", [",,2|", "0|,2|2,", ",,0.1", _TOO_MANY, ",,0|1"])
def test_aggregate_repeated_findings(tmp_path: Path, cell: str) -> None:
    spec = _panel(tmp_path / "spec", (_SITE + cell + "\n") * 20)
    validation = validate_spec(spec)
    errors = validation.errors
    assert errors and len(errors) == len(validation.errors_summary)
    assert any("20" in e or "19" in e for e in errors)
    assert all(len(e) < 500 for e in errors)


def test_draft_and_scaffold(tmp_path: Path) -> None:
    assert set(companions_for([_PARAMS])) == {_MARKERS, _GROUPS}
    assert companions_for([_MARKERS]) == [_GROUPS]
    assert companions_for([_GROUPS]) == [_MARKERS]
    row = model_for(_MARKERS).model_validate(
        {
            "chrom": "chr16",
            "start": 23603657,
            "ref": "AC",
            "alt": "A",
            "allele_counts": [_AC[0], None],
            "allele_numbers": [_AN[0], None],
        }
    )
    assert append_rows(tmp_path, _MARKERS, [row]).added
    assert append_rows(tmp_path, _MARKERS, [row]).already_present
    assert f"{_AC[0]}|,{_AN[0]}|" in (tmp_path / _MARKERS).read_text()


def test_a_single_group_with_nothing_known_says_nothing_and_is_refused(tmp_path: Path) -> None:
    """One empty member and an absent list are the same empty cell. Such a site carries no evidence, so it is
    refused as a row with neither shape rather than given a meaning read off the other rows."""
    spec = _panel(tmp_path / "spec", _SITE + ",,\n", "1,afr,African,,\n")
    _refused(spec, "ancestry_marker_shape")


def test_many_surplus_cells_are_one_finding(tmp_path: Path) -> None:
    spec = _panel(tmp_path / "spec", (_SITE + ",,0.5|,extra\n") * 20)
    validation = validate_spec(spec)
    assert validation.errors_summary == {"row_extra_cells": 1}
    assert "20" in validation.errors[0]


@pytest.mark.parametrize("companion", [_GROUPS, _PARAMS])
def test_a_companion_without_markers_is_refused_even_beside_another_kind(
    tmp_path: Path, companion: str
) -> None:
    spec = _panel(tmp_path / "spec", _SITE + ",,0.5|\n")
    for table in {_GROUPS, _PARAMS, _MARKERS} - {companion}:
        (spec / table).unlink()
    (spec / "haplotypes.csv").write_text("gene,haplotype_name,rsid,allele\nAPOE,e4,rs7412,C\n")
    _refused(spec, "ancestry_markers_missing")
    (spec / "haplotypes.csv").unlink()
    _refused(spec, "no_recognized_table")


def test_build_contig_and_unknown_sample_size(tmp_path: Path) -> None:
    spec = _panel(tmp_path / "spec", _SITE + _TOO_MANY + "\n", _GROUP_ROWS.replace(str(_AMI_N), ""))
    assert validate_spec(spec).valid
    (spec / _MARKERS).write_text(_HEADER + _SITE.replace(",16,", ",32,") + _TOO_MANY + "\n")
    _refused(spec, "contig_not_in_build")


def test_distinct_numeric_reasons_are_not_combined(tmp_path: Path) -> None:
    cells = ["-1|0,2|2,", ",,2|0", ",,nan|0", ",,inf|0"]
    spec = _panel(tmp_path / "spec", "".join(_SITE + cell + "\n" for cell in cells))
    errors = validate_spec(spec).errors
    assert {
        reason for reason in ("non-negative", "between 0 and 1", "finite") if any(reason in e for e in errors)
    } == {"non-negative", "between 0 and 1", "finite"}
    assert len(errors) == 3
