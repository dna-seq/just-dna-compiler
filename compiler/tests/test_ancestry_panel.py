"""RM761 and RM762 through the public authoring and compilation paths."""

import csv
from itertools import combinations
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
        if table == _GROUPS:
            # Reverse writes every optional column, including an unstated source_group.
            with (spec / table).open() as original, (back / table).open() as restored:
                assert list(csv.DictReader(restored)) == [
                    {**row, "source_group": ""} for row in csv.DictReader(original)
                ]
        else:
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
        (_SITE + _TOO_MANY, "ancestry_number_above_people"),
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


def test_build_contig_and_unknown_group_size(tmp_path: Path) -> None:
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


# Every reference person and every PCA value below is made up. Each axis is a unit vector over the two sites,
# and over the two people, as the two factors of a decomposition are.
_LOADINGS = "ancestry_loadings.csv"
_AXES = "ancestry_axes.csv"
_PEOPLE = "ancestry_people.csv"
_PCA = {
    _LOADINGS: "rsid,chrom,start,ref,alt,mean,std,loadings\n"
    + _SITE.replace("16,", "chr16,").replace("AC,A,", "ac,a,")
    + "0,0.25,-0.6|0.8\n"
    + _OTHER
    + "2,1,0.8|0.6\n",
    _AXES: "axis_index,singular_value,correction\n2,3,\n1,2,0.75\n",
    _PEOPLE: "person_id,population,axis_values\n Made Up B , AFR ,0.28|-0.6\nMade Up A,ami,0.96|0.8\n",
}
_FILES = (_MARKERS, _GROUPS, _PARAMS, *_PCA)
_SUBSETS = [set(c) for n in range(len(_FILES) + 1) for c in combinations(_FILES, n)]


def _both(tmp_path: Path) -> Path:
    spec = _panel(tmp_path / "spec", _SITE + ",,0.5|\n")
    for name, contents in _PCA.items():
        (spec / name).write_text(contents)
    (spec / _GROUPS).write_text(
        "population_index,population,source_label,ancestry,source_group,n_people\n"
        + _GROUP_ROWS.replace("Amish,,", "Amish,,MID,").replace("African,AFR,", "African,AFR,AFRICA,")
    )
    return spec


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize(
    "pair",
    ["A,<DEL:50>", "A,<INS:300>", "A,<CNV:TR:30>", "<DEL:50>,A", "A,<DEL>", "A,A", "ac,AC", "N,A"],
)
def test_panel_site_allele(tmp_path: Path, pair: str, strict: bool) -> None:
    spec = _both(tmp_path)
    for table, original in ((_MARKERS, "AC,A"), (_LOADINGS, "ac,a")):
        path = spec / table
        path.write_text(path.read_text().replace(f",{original},", f",{pair},"))
    out = tmp_path / "out"
    validation = validate_spec(spec, strict=strict)
    compilation = compile_module(spec, out, strict=strict)
    code = "row_rejected" if pair == "N,A" else "ancestry_site_allele"
    for result in (validation, compilation):
        assert result.errors_summary == {code: 2}, result.errors
        assert {message.split()[0] for message in result.errors} == {_MARKERS, _LOADINGS}
    assert not validation.valid and not compilation.success and not out.exists()


def test_panel_site_allele_aggregates_mixed_defects(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[2] / "reference_examples/gnomad_ancestry_panel" / _MARKERS
    with source.open() as stream:
        rows = list(csv.DictReader(stream))
    markers = ""
    for i, row in enumerate(rows):
        ref = row["ref"]
        alt = ref.lower() if i % 2 else "<DEL:50>"
        markers += f"{row['rsid']},{row['chrom']},{row['start']},{ref},{alt},,,0.5|\n"
    spec = _panel(tmp_path / "spec", markers)
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert result.errors_summary == {"ancestry_site_allele": 1}, result.errors
        (message,) = result.errors
        assert f"{len(rows)} rows (e.g. 2; 3; 4 (+{len(rows) - 3} more) by line)" in message


def test_panel_site_allele_preserves_spelled_indels(tmp_path: Path) -> None:
    spec = _both(tmp_path)
    for table, original in ((_MARKERS, "AC,A"), (_LOADINGS, "ac,a")):
        path = spec / table
        path.write_text(path.read_text().replace(f",{original},", ",a,aC,"))
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success, result.errors
    back = reverse_module(out, tmp_path / "back")
    for table in (_MARKERS, _LOADINGS):
        with (back / table).open() as stream:
            site = next(csv.DictReader(stream))
        assert (site["ref"], site["alt"]) == ("a", "aC")


def _missing(files: set[str]) -> set[frozenset[str]]:
    required = []
    if files & {_MARKERS, _PEOPLE}:
        required.append({_GROUPS})
    if files & {_PEOPLE, _AXES}:
        required.append({_LOADINGS})
    if _LOADINGS in files:
        required.extend([{_AXES}, {_PEOPLE, _MARKERS}])
    if _GROUPS in files:
        required.append({_MARKERS, _PEOPLE})
    if _PARAMS in files:
        required.append({_MARKERS, _LOADINGS})
    return {frozenset(options) for options in required if not files & options}


@pytest.mark.parametrize("files", _SUBSETS, ids=lambda files: "+".join(sorted(files)) or "none")
def test_panel_dependencies(tmp_path: Path, files: set[str]) -> None:
    spec = _both(tmp_path)
    # Keep module composition independent even when there are no lead tables from this panel.
    (spec / "haplotypes.csv").write_text("gene,haplotype_name,rsid,allele\nAPOE,e4,rs7412,C\n")
    for name in set(_FILES) - files:
        (spec / name).unlink()
    missing = _missing(files)
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert len(result.errors) == len(missing), result.errors
        assert {frozenset(t for t in set(_FILES) - files if t in e) for e in result.errors} == missing
    extra = companions_for(sorted(files))
    assert extra == companions_for(sorted(files, reverse=True))
    assert not _missing(files | set(extra))
    assert len(extra) == min(len(c) for c in _SUBSETS if not _missing(files | c))


@pytest.mark.parametrize("markers,people", [(False, True), (True, True), (True, False)])
def test_pca_round_trip(tmp_path: Path, markers: bool, people: bool) -> None:
    spec = _both(tmp_path)
    if not markers:
        (spec / _MARKERS).unlink()
    if not people:
        (spec / _PEOPLE).unlink()
        (spec / _AXES).write_text("axis_index\n2\n1\n")
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert _LOADINGS not in MODULE_LOCUS_TABLES
    assert result.manifest.stats.variant_count == 0
    sites = pl.read_parquet(out / "ancestry_loadings.parquet")
    assert sites.schema["loadings"] == pl.List(pl.Float64)
    assert sites.schema["std"] == sites.schema["mean"] == pl.Float64
    assert sites.schema["start"] == pl.Int64
    assert sites["loadings"].to_list() == [[-0.6, 0.8], [0.8, 0.6]]
    axes = pl.read_parquet(out / "ancestry_axes.parquet")
    assert axes.schema["axis_index"] == pl.Int64
    assert axes.schema["singular_value"] == axes.schema["correction"] == pl.Float64
    assert axes["axis_index"].to_list() == [2, 1]
    assert axes["correction"].to_list() == ([None, 0.75] if people else [None, None])
    assert pl.read_parquet(out / "ancestry_groups.parquet")["source_group"].to_list() == ["MID", "AFRICA"]
    if people:
        rows = pl.read_parquet(out / "ancestry_people.parquet")
        assert rows.schema == {
            "module": pl.String,
            "person_id": pl.String,
            "population": pl.String,
            "axis_values": pl.List(pl.Float64),
        }
        assert rows["person_id"].to_list() == ["Made Up B", "Made Up A"]
        assert rows["population"].to_list() == ["afr", "ami"]
        assert rows["axis_values"].to_list() == [[0.28, -0.6], [0.96, 0.8]]
    back = reverse_module(out, tmp_path / "back")
    assert {p.name for p in back.glob("*.csv")} == {p.name for p in spec.glob("*.csv")}
    again = compile_module(back, tmp_path / "again")
    assert again.success, again.errors
    assert result.manifest.artifact.digest == again.manifest.artifact.digest
    assert result.manifest.content_signature == again.manifest.content_signature == content_signature(spec)


@pytest.mark.parametrize(
    "name,old,new,code",
    [
        (_AXES, "2,3,", "3,3,", "ancestry_index_gap"),
        (_AXES, "2,3,", "1,3,", "duplicate_row_key"),
        (_AXES, "2,3,", "2,,", "ancestry_singular_value_missing"),
        (_LOADINGS, "-0.6|0.8", "1", "ancestry_list_length"),
        (_LOADINGS, "19,44908684", "16,23603657", "ancestry_repeated_position"),
        (_LOADINGS, "19,44908684", "19,999999999", "coordinate_beyond_contig"),
        (_LOADINGS, "19,44908684", "32,44908684", "contig_not_in_build"),
        (_LOADINGS, "ac,a", "a,ac", "ancestry_alleles_disagree"),
        (_LOADINGS, "ac,a", "ac,c", "ancestry_alleles_disagree"),
        (_LOADINGS, "ac,a", "gc,a", "ancestry_alleles_disagree"),
        (_PEOPLE, "0.28|-0.6", "0|1|2", "ancestry_list_length"),
        (_PEOPLE, "Made Up A", "made   up b", "duplicate_row_key"),
        (_PEOPLE, "Made Up A", "Made Up B", "duplicate_row_key"),
        (_PEOPLE, "ami", "unknown", "ancestry_population_missing"),
        (_PEOPLE, "Made Up A", " ", "row_rejected"),
        (_PEOPLE, "axis_values", "axis_values,sex", "row_rejected"),
        *[(_LOADINGS, ",0,0.25,", f",{m},0.25,", "row_rejected") for m in ("", "-0.1", "2.1", "inf", "nan")],
        *[
            (name, old, replacement, "row_rejected")
            for name, old in ((_PEOPLE, "0.28|-0.6"), (_LOADINGS, "-0.6|0.8"))
            for replacement in ("0|", "|1", "0| |1", "nan|0", "-inf|0", "")
        ],
        *[
            (name, old, f",{value}{suffix}", "row_rejected")
            for name, old, suffix in ((_LOADINGS, ",0.25,", ","), (_AXES, ",3,", ","), (_AXES, ",0.75", ""))
            for value in ("0", "-1", "nan", "inf")
        ],
    ],
)
def test_pca_refusal(tmp_path: Path, name: str, old: str, new: str, code: str) -> None:
    spec = _both(tmp_path)
    (spec / name).write_text(_PCA[name].replace(old, new))
    (spec / _GROUPS).write_text("population_index,population,source_label,ancestry,n_people\n" + _GROUP_ROWS)
    _refused(spec, code)


@pytest.mark.parametrize(
    "name,old,new,axis",
    [
        (_LOADINGS, _OTHER + "2,1,0.8|0.6\n", "", "axis 1: 0.36"),
        (_PEOPLE, "Made Up A,ami,0.96|0.8\n", "", "axis 1: 0.0784"),
        (_LOADINGS, "0.6\n", "0.60001\n", "axis 2: 1.00001"),
        (_PEOPLE, "|0.8", "|8", "axis 2: 64.36"),
    ],
    ids=["a lost site", "a lost person", "a rescaled loading", "a rescaled person"],
)
def test_a_panel_with_people_whose_axes_are_not_unit_vectors_is_refused(
    tmp_path: Path, name: str, old: str, new: str, axis: str
) -> None:
    """Nothing else is wrong with such a table, and a genome would be placed wrongly by it without an error."""
    spec = _both(tmp_path)
    assert validate_spec(spec).valid
    assert old in _PCA[name]
    (spec / name).write_text(_PCA[name].replace(old, new))
    result = validate_spec(spec)
    assert result.errors_summary == {"ancestry_axis_not_unit": 1}
    assert name in result.errors[0] and axis in result.errors[0]
    _refused(spec, "ancestry_axis_not_unit")
    # Without people the loadings are not held to it: they are one factor of nothing the module carries.
    if name == _LOADINGS:
        (spec / _PEOPLE).unlink()
        assert validate_spec(spec).valid


def test_a_source_group_is_stated_for_every_group_or_for_none(tmp_path: Path) -> None:
    spec = _both(tmp_path)
    groups = (spec / _GROUPS).read_text()
    (spec / _GROUPS).write_text(groups.replace("MID", "").replace("AFRICA", ""))
    assert validate_spec(spec).valid
    (spec / _GROUPS).write_text(groups.replace("AFRICA", ""))
    assert validate_spec(spec).errors_summary == {"ancestry_source_group_partial": 1}
    assert "1 of 2 groups" in validate_spec(spec).errors[0]
    _refused(spec, "ancestry_source_group_partial")


def test_pca_content(tmp_path: Path) -> None:
    spec = _both(tmp_path)
    initial = content_signature(spec)
    for name, contents in _PCA.items():
        header, *rows = contents.splitlines(keepends=True)
        (spec / name).write_text(header + "".join(reversed(rows)).replace(",0,0.25,", ",-0.0,0.250,"))
        assert content_signature(spec) == initial
    for name, old, new in (
        (_PEOPLE, "0.28", "0.29"),
        (_LOADINGS, "-0.6", "0.6"),
        (_GROUPS, "MID", "CSA"),
        (_AXES, "2,3,\n", "1,3,\n"),
    ):
        path = spec / name
        saved = path.read_text()
        path.write_text(saved.replace("1,2,0.75", "2,2,0.75").replace(old, new))
        assert content_signature(spec) != initial
        path.write_text(saved)


@pytest.mark.parametrize(
    "population,values,code",
    [
        ("absent", "1|2", "ancestry_population_missing"),
        ("afr", "1", "ancestry_list_length"),
        ("afr", "inf|nan", "row_rejected"),
    ],
)
def test_people_findings_are_bounded(tmp_path: Path, population: str, values: str, code: str) -> None:
    spec = _both(tmp_path)
    ids = [f"invented-{i:03d}" for i in range(20)]
    (spec / _PEOPLE).write_text(
        "person_id,population,axis_values\n" + "".join(f"{person},{population},{values}\n" for person in ids)
    )
    result = validate_spec(spec)
    assert result.errors_summary == {code: 1}
    assert str(len(ids)) in result.errors[0]
    assert sum(person in result.errors[0] for person in ids) <= 3


def test_draft_pca(tmp_path: Path) -> None:
    for name, contents in _PCA.items():
        cells = next(csv.DictReader(contents.splitlines()))
        row = model_for(name).model_validate({k: v.strip() or None for k, v in cells.items()})
        assert append_rows(tmp_path, name, [row]).added
        assert append_rows(tmp_path, name, [row]).already_present
    assert "0.28|-0.6" in (tmp_path / _PEOPLE).read_text()
    assert "-0.6|0.8" in (tmp_path / _LOADINGS).read_text()


def test_rm797_repeated_people_show_only_the_keys(tmp_path: Path) -> None:
    spec = _both(tmp_path)
    header, *people = _PCA[_PEOPLE].splitlines()
    repeats = people * 3
    (spec / _PEOPLE).write_text("\n".join([header, *people, *repeats]) + "\n")
    keys = [str((line.split(",")[0].strip().lower(),)) for line in repeats]
    expected = f"{_PEOPLE}: {len(keys)} repeated keys (e.g. {'; '.join(keys[:3])} (+{len(keys) - 3} more))."
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert result.errors_summary["duplicate_row_key"] == 1
        assert expected in result.errors
