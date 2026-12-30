"""`sv_extents.csv` through the real `validate_spec`, `compile_module` and `reverse_module` (RM688).

The variant rows are real ClinVar GRCh38 deletions, the ones `test_symbolic_alleles.py` uses: the 926 bp
MSH2 deletion rs1667266283 at 2:47475521. The extent rows describe it; the function half of the item, and
the model's own refusals, are `schema/tests/test_sv_extents.py`.
"""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import (
    SV_EXTENTS_PARQUET,
    compile_module,
    content_signature,
    reverse_module,
    validate_spec,
)
from just_dna_compiler.compiler.sv_extent_checks import check_sv_extents, sv_extent_frame
from just_dna_format.findings import error_code
from just_dna_format.manifest import FileEntry
from just_dna_format.spec import VariantRow
from just_dna_format.sv_extents import StructuralCall, SvExtentRow, sv_call_matches

_SPEC_YAML = (
    "schema_version: '1.0'\n"
    "module:\n"
    "  name: rm688\n"
    "  title: RM688\n"
    "  description: structural variant extents\n"
    "  report_title: RM688\n"
    "genome_build: GRCh38\n"
)

_VARIANTS = (
    "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene,effect_allele\n"
    "rs1667266283,2,47475521,G,<DEL:926>,<DEL:926>/G,risk,a 926 bp MSH2 deletion,MSH2,<DEL:926>\n"
)

#: 16199547 is the real PMID `test_symbolic_alleles.py` cites for grounding; nothing here tests citations.
_STUDIES = "rsid,pmid\nrs1667266283,16199547\n"

_EXTENT_HEADER = "rsid,chrom,start,allele,start_min,start_max,length_min,length_max,contained_counts\n"
_BY_POSITION = "2,47475521,<DEL:926>,47475421,47475621,800,1100,true\n"


def _spec(directory: Path, extents: str | None) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "module_spec.yaml").write_text(_SPEC_YAML)
    (directory / "variants.csv").write_text(_VARIANTS)
    (directory / "studies.csv").write_text(_STUDIES)
    if extents is not None:
        (directory / "sv_extents.csv").write_text(_EXTENT_HEADER + extents)
    return directory


def test_a_module_with_an_extent_row_validates_compiles_reverses_and_recompiles_to_the_same_digest(
    tmp_path: Path,
) -> None:
    spec = _spec(tmp_path / "spec", "," + _BY_POSITION)
    assert validate_spec(spec).valid
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    assert not [w for w in first.warnings if "sv_extents" in w], first.warnings
    frame = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET)
    row = frame.row(0, named=True)
    assert (row["variant_chrom"], row["variant_start"], row["contained_counts"]) == ("2", 47475521, True)
    assert row["variant_key"] == "rs1667266283"

    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert (back / "sv_extents.csv").read_text() == (spec / "sv_extents.csv").read_text()
    second = compile_module(back, tmp_path / "out2")
    assert second.success, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)


def test_an_rsid_named_extent_row_is_placed_from_the_variant_row(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", "rs1667266283,,,<DEL:926>,,,800,1100,\n")
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    row = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET).row(0, named=True)
    assert (row["chrom"], row["start"]) == (None, None)
    assert (row["variant_chrom"], row["variant_start"]) == ("2", 47475521)
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert (back / "sv_extents.csv").read_text() == (spec / "sv_extents.csv").read_text()


def test_the_table_adds_exactly_its_own_input_and_parquet_and_moves_nothing_else(tmp_path: Path) -> None:
    """One spec compiled without and with `sv_extents.csv`: the artifact gains `sv_extents.parquet`, the inputs
    gain `sv_extents.csv`, and every other entry hashes the same, so a module without the table keeps its
    digest and its content signature."""
    plain = compile_module(_spec(tmp_path / "a", None), tmp_path / "out_a")
    extended = compile_module(_spec(tmp_path / "b", "," + _BY_POSITION), tmp_path / "out_b")
    assert plain.success and extended.success, extended.errors
    assert not (tmp_path / "out_a" / SV_EXTENTS_PARQUET).exists()

    def entries(files: list[FileEntry]) -> dict[str, str]:
        return {entry.name: entry.sha256 for entry in files}

    before, after = entries(plain.manifest.artifact.files), entries(extended.manifest.artifact.files)
    assert set(after) - set(before) == {SV_EXTENTS_PARQUET} and set(before) <= set(after)
    assert all(after[name] == digest for name, digest in before.items() if name != "manifest.json")
    inputs_before, inputs_after = entries(plain.manifest.inputs), entries(extended.manifest.inputs)
    assert set(inputs_after) - set(inputs_before) == {"sv_extents.csv"}
    assert all(inputs_after[name] == digest for name, digest in inputs_before.items())
    assert plain.manifest.artifact.digest != extended.manifest.artifact.digest
    assert content_signature(tmp_path / "a") != content_signature(tmp_path / "b")


def test_an_extent_for_an_allele_no_variant_row_carries_is_warned_in_both_commands(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", ",2,47475521,<DEL:500>,,,400,600,\n")
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert validation.valid and compiled.success, compiled.errors
    found = [w for w in validation.warnings if "describe nothing the module matches" in w]
    assert len(found) == 1 and "2:47475521 <DEL:500>" in found[0]
    assert "variants.csv" in found[0] and "haplotypes.csv" in found[0]
    assert [w for w in compiled.warnings if "describe nothing the module matches" in w] == found


@pytest.mark.parametrize(
    ("extents", "phrase"),
    [
        (",2,47475521,T,,,,,true\n", "not a symbolic allele"),
        (",2,47475521,<DEL>,,,,,true\n", "carries no length"),
        (",2,47475521,<DEL:926>,1,2,,,\n", "leaves out the row's own start"),
        (",2,47475521,<DEL:926>,,,1000,2000,\n", "leaves out the allele's own length"),
        (",2,47475521,<DEL:926>,,,,,\n", "states nothing beyond its key"),
        (",2,47475521,<DEL:926>,,,,,true\n,2,47475521,<del:926>,,,,,false\n", "duplicate"),
        ("rs1667266283,,,<DEL:926>,1,2,,,\n", "leaves out the variant row's own start"),
        ("rs1667266283,,995,<DEL:926>,,,,,true\n", "is no start of the variant its rsid names"),
        ("rs1667266283,7,,<DEL:926>,,,,,true\n", "is no chromosome of the variant its rsid names"),
        (
            "rs1667266283,,,<DEL:926>,,,,,true\n,2,47475521,<DEL:926>,,,,,false\n",
            "describes the same variant row and allele",
        ),
    ],
)
def test_validate_refuses_what_compile_refuses(tmp_path: Path, extents: str, phrase: str) -> None:
    spec = _spec(tmp_path / "spec", extents)
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert not validation.valid and not compiled.success
    assert any(phrase in error.lower() for error in validation.errors), validation.errors
    assert any(phrase in error.lower() for error in compiled.errors), compiled.errors
    assert not (tmp_path / "out" / SV_EXTENTS_PARQUET).exists()


@pytest.mark.parametrize(
    ("extents", "code"),
    [
        # The model's refusal of a row naming its own start: a row model refusal, as every one is.
        (",2,47475521,<DEL:926>,1,2,,,\n", "row_rejected"),
        # The cross-table refusals need the variant rows: their own code, and a duplicate key the key misses.
        ("rs1667266283,,,<DEL:926>,1,2,,,\n", "sv_extent_start_outside_range"),
        # A lone `start` contradicting the variant its rsID names: its own code, since its remedy is the cell.
        ("rs1667266283,,995,<DEL:926>,,,,,true\n", "sv_extent_start_contradicts_variant"),
        # A lone `chrom` contradicting it: a code of its own too, since its remedy is another cell.
        ("rs1667266283,7,,<DEL:926>,,,,,true\n", "sv_extent_chrom_contradicts_variant"),
        ("rs1667266283,,,<DEL:926>,,,,,true\n,2,47475521,<DEL:926>,,,,,false\n", "duplicate_row_key"),
    ],
)
def test_each_refusal_is_counted_under_its_error_code(tmp_path: Path, extents: str, code: str) -> None:
    """RM378: every refusal names a code, and `validate` and `compile` count the same one."""
    spec = _spec(tmp_path / "spec", extents)
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert set(validation.errors_summary) == set(compiled.errors_summary) == {code}, (
        validation.errors_summary,
        compiled.errors_summary,
    )


def _compiled_extent(tmp_path: Path, extents: str) -> tuple[int, str, SvExtentRow]:
    spec = _spec(tmp_path / "spec", extents)
    assert compile_module(spec, tmp_path / "out").success
    cells = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET).row(0, named=True)
    extent = SvExtentRow.model_validate({name: cells[name] for name in SvExtentRow.model_fields})
    return cells["variant_start"], cells["allele"], extent


_SHARES = (0.8, 0.6, 0.3)


def test_a_consumer_answers_true_unknown_false_with_and_without_the_extent_row(tmp_path: Path) -> None:
    """Reciprocal overlap 0.8, 0.6 and 0.3, read off the artifact. An extent row stating no range holds every
    call to the default, so it answers as no extent row does."""
    start, allele, extent = _compiled_extent(tmp_path, ",2,47475521,<DEL:926>,,,,,false\n")
    calls = [StructuralCall("DEL", start, round(926 * share)) for share in _SHARES]
    assert [sv_call_matches(start, allele, call) for call in calls] == [True, None, False]
    assert [sv_call_matches(start, allele, call, extent) for call in calls] == [True, None, False]


def test_a_stated_extent_settles_what_the_default_leaves_unknown(tmp_path: Path) -> None:
    """A paper stating the start to within 100 bases and the length as 500 to 1,100: the 0.6 call (556 bases)
    is inside both, the 0.3 call is not. With the length range alone, the start would still be held to the
    overlap and the 0.6 call would stay unknown."""
    start, allele, extent = _compiled_extent(tmp_path, ",2,47475521,<DEL:926>,47475421,47475621,500,1100,\n")
    calls = [StructuralCall("DEL", start, round(926 * share)) for share in _SHARES]
    assert [sv_call_matches(start, allele, call, extent) for call in calls] == [True, True, False]


def test_an_extent_naming_a_position_does_not_describe_its_rsids_row_elsewhere(tmp_path: Path) -> None:
    """An extent stating rs1667266283 at a start the variant row does not have describes nothing."""
    spec = _spec(tmp_path / "spec", "rs1667266283,2,47470000,<DEL:926>,,,,,true\n")
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert any("describe nothing the module matches" in w for w in result.warnings)
    assert pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET)["variant_key"].to_list() == [None]


def _variant(**cells: object) -> VariantRow:
    base: dict[str, object] = {
        "rsid": "rs1667266283",
        "state": "risk",
        "conclusion": "a 926 bp MSH2 deletion",
    }
    return VariantRow.model_validate({**base, **cells})


def test_an_rsid_resolved_to_two_loci_is_described_at_the_one_its_range_holds() -> None:
    """One extent row states one range; with two loci the range holds one, which is not a refusal, and the
    parquet withholds the place rather than pick."""
    loci = [
        _variant(chrom="2", start=47475521, ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"),
        _variant(chrom="2", start=47480000, ref="T", alts="<DEL:926>", genotype="<DEL:926>/T"),
    ]
    extent = SvExtentRow(rsid="rs1667266283", allele="<DEL:926>", start_min=47475500, start_max=47475600)
    assert check_sv_extents([extent], loci) == ([], [])
    outside = SvExtentRow(rsid="rs1667266283", allele="<DEL:926>", start_min=1, start_max=2)
    errors, _warnings = check_sv_extents([outside], loci)
    assert len(errors) == 1 and "47475521, 47480000" in errors[0]
    row = sv_extent_frame([extent], loci, "rm688").row(0, named=True)
    assert (row["variant_key"], row["variant_chrom"], row["variant_start"]) == (None, None, None)


def test_an_rsid_named_row_with_a_lone_start_or_chrom_is_held_to_the_described_start() -> None:
    """`chrom` and `start` place a row only together; with one of them the row is matched by rsID, so its
    range is held to the variant row's start, not to its own lone `start` (the model checks only that).
    A lone `start` that contradicts the variant is refused too, under its own code."""
    variant = _variant(chrom="2", start=47475521, ref="G", alts="<DEL:926>", genotype="<DEL:926>/G")
    lone_start = SvExtentRow(
        rsid="rs1667266283", start=995, allele="<DEL:926>", start_min=990, start_max=1000
    )
    lone_chrom = SvExtentRow(
        rsid="rs1667266283", chrom="2", allele="<DEL:926>", start_min=990, start_max=1000
    )
    errors, _warnings = check_sv_extents([lone_start], [variant])
    assert [error_code(e) for e in errors] == [
        "sv_extent_start_contradicts_variant",
        "sv_extent_start_outside_range",
    ], errors
    errors, _warnings = check_sv_extents([lone_chrom], [variant])
    assert [error_code(e) for e in errors] == ["sv_extent_start_outside_range"], errors
    holding = SvExtentRow(
        rsid="rs1667266283", start=47475521, allele="<DEL:926>", start_min=47475500, start_max=47475600
    )
    assert check_sv_extents([holding], [variant]) == ([], [])


def test_a_row_stating_the_allele_only_in_its_genotype_is_described() -> None:
    """An rsID-named variant row may leave `alts` empty and name the structural allele in its genotype."""
    variant = _variant(genotype="<DEL:926>/G", effect_allele="<DEL:926>")
    extent = SvExtentRow(rsid="rs1667266283", allele="<DEL:926>", contained_counts=True)
    assert check_sv_extents([extent], [variant]) == ([], [])


def test_a_lone_start_is_refused_only_when_it_is_no_start_of_the_variant_its_rsid_names() -> None:
    """The pm's ruling on RM688 (2026-12-25): a lone `start` beside the rsID that disagrees is a wrong cell,
    refused under its own code; one that agrees stays valid. With an rsID resolved to two loci, agreeing with
    either is agreeing; with no described start nothing can disagree, so nothing is refused."""
    loci = [
        _variant(chrom="2", start=47475521, ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"),
        _variant(chrom="2", start=47480000, ref="T", alts="<DEL:926>", genotype="<DEL:926>/T"),
    ]
    for start in (47475521, 47480000):
        agreeing = SvExtentRow(rsid="rs1667266283", start=start, allele="<DEL:926>", contained_counts=True)
        assert check_sv_extents([agreeing], loci) == ([], [])
    contradicting = SvExtentRow(
        rsid="rs1667266283", start=47475520, allele="<DEL:926>", contained_counts=True
    )
    errors, warnings = check_sv_extents([contradicting], loci)
    assert [error_code(e) for e in errors] == ["sv_extent_start_contradicts_variant"], errors
    assert "47475521, 47480000" in errors[0] and warnings == []
    unplaced = _variant(genotype="<DEL:926>/G", effect_allele="<DEL:926>")
    assert check_sv_extents([contradicting], [unplaced]) == ([], [])


def test_a_lone_chrom_is_refused_only_when_it_is_no_chromosome_of_the_variant_its_rsid_names() -> None:
    """The pm's ruling on RM688 (2026-12-25, 655038927): a lone `chrom` beside the rsID that disagrees is a wrong
    cell, refused under its own code, with the lone start's limits: any locus of a multi-locus rsID agrees, a
    spelling of the same contig agrees, and an unplaced variant row holds nothing."""
    loci = [
        _variant(chrom="2", start=47475521, ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"),
        _variant(chrom="X", start=1000, ref="T", alts="<DEL:926>", genotype="<DEL:926>/T"),
    ]
    for chrom in ("2", "chr2", "X", "chrX"):
        agreeing = SvExtentRow(rsid="rs1667266283", chrom=chrom, allele="<DEL:926>", contained_counts=True)
        assert check_sv_extents([agreeing], loci) == ([], []), chrom
    contradicting = SvExtentRow(rsid="rs1667266283", chrom="7", allele="<DEL:926>", contained_counts=True)
    errors, warnings = check_sv_extents([contradicting], loci)
    assert [error_code(e) for e in errors] == ["sv_extent_chrom_contradicts_variant"], errors
    assert "(2, X)" in errors[0] and warnings == []
    unplaced = _variant(genotype="<DEL:926>/G", effect_allele="<DEL:926>")
    assert check_sv_extents([contradicting], [unplaced]) == ([], [])


def test_haplotypes_share_one_deletion_extent_and_reverse_it(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[2] / "reference_examples" / "cyp2d6_structural"
    spec = shutil.copytree(source, tmp_path / "spec")
    # The example mentions *5 but supplies only the duplication's span. Mirror that span for this test.
    with (spec / "variants.csv").open() as stream:
        dup = next(row for row in csv.DictReader(stream) if row["alts"].startswith("<DUP:"))
    allele = dup["alts"].replace("DUP", "DEL")
    site = f"{dup['chrom']},{dup['start']}"
    (spec / "haplotypes.csv").write_text(
        "haplotype_name,chrom,start,ref,allele,gene\n"
        + "".join(f"{star},{site},{dup['ref']},{allele},{dup['gene']}\n" for star in ("*5", "*5.001"))
    )
    (spec / "sv_extents.csv").write_text(_EXTENT_HEADER + f",chr{site},{allele.lower()},,,,,true\n")
    validation = validate_spec(spec)
    result = compile_module(spec, tmp_path / "out")
    assert validation.valid and result.success, (validation.errors, result.errors)
    assert not [w for w in validation.warnings + result.warnings if "describe nothing" in w]
    hap = pl.read_parquet(tmp_path / "out" / "haplotypes.parquet")
    extent = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET)
    assert (
        extent.select("variant_key", "variant_chrom", "variant_start").rows()
        == hap.select("variant_key", "chrom", "start").unique().rows()
    )
    assert extent["variant_key"][0] is not None
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert content_signature(spec) == content_signature(back)
    second = compile_module(back, tmp_path / "again")
    assert second.success and second.manifest.artifact.digest == result.manifest.artifact.digest


def _placed_haplotype(tmp_path: Path, extents: str) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_SPEC_YAML)
    (spec / "haplotypes.csv").write_text("haplotype_name,rsid,allele,gene\n*5,rs1667266283,<DEL:926>,MSH2\n")
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status\n"
        "rs1667266283,rs1667266283,2,47475521,G,<DEL:926>,GRCh38,0,cache,resolved\n"
    )
    (spec / "sv_extents.csv").write_text(_EXTENT_HEADER + extents)
    return spec


def test_haplotype_extent_uses_the_filled_place_but_only_the_defining_allele(tmp_path: Path) -> None:
    spec = _placed_haplotype(tmp_path, "," + _BY_POSITION)
    compiled = compile_module(spec, tmp_path / "out")
    assert compiled.success, compiled.errors
    assert not [w for w in compiled.warnings if "describe nothing" in w]
    frame = pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET)
    assert frame.select("variant_key", "variant_chrom", "variant_start").rows() == [
        ("rs1667266283", "2", 47475521)
    ]
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert (back / "sv_extents.csv").read_text() == (spec / "sv_extents.csv").read_text()
    assert content_signature(spec) == content_signature(back)
    assert (
        compile_module(back, tmp_path / "again").manifest.artifact.digest == compiled.manifest.artifact.digest
    )
    (spec / "haplotypes.csv").write_text("haplotype_name,rsid,allele,gene\n*1,rs1667266283,G,MSH2\n")
    assert any("describe nothing" in w for w in validate_spec(spec).warnings)


@pytest.mark.parametrize(
    ("extents", "code"),
    [
        ("rs1667266283,,,<DEL:926>,1,2,,,\n", "sv_extent_start_outside_range"),
        ("rs1667266283,,995,<DEL:926>,,,,,true\n", "sv_extent_start_contradicts_variant"),
        ("rs1667266283,7,,<DEL:926>,,,,,true\n", "sv_extent_chrom_contradicts_variant"),
        ("rs1667266283,,,<DEL:926>,,,,,false\n," + _BY_POSITION, "duplicate_row_key"),
    ],
)
def test_haplotype_extent_checks_after_resolution(tmp_path: Path, extents: str, code: str) -> None:
    spec = _placed_haplotype(tmp_path, extents)
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert set(checked.errors_summary) == set(compiled.errors_summary) == {code}, checked.errors


@pytest.mark.parametrize("variant_rsid", ["", "rs1667266283"])
@pytest.mark.parametrize(("hap_rsid", "hap_ref"), [("", "G"), ("", ""), ("rs1667266283", "G")])
def test_extent_in_both_tables_keeps_the_variant_key_and_place(
    tmp_path: Path, variant_rsid: str, hap_rsid: str, hap_ref: str
) -> None:
    spec = _spec(tmp_path / "spec", "," + _BY_POSITION)
    (spec / "variants.csv").write_text(_VARIANTS.replace("rs1667266283", variant_rsid))
    (spec / "studies.csv").write_text(f"rsid,chrom,start,ref,pmid\n{variant_rsid},2,47475521,G,16199547\n")
    _check_extent_with_haplotype(spec, tmp_path, f"{hap_rsid},2,47475521,{hap_ref}")


def test_extent_by_rsid_keeps_the_variant_place_even_when_the_haplotype_is_elsewhere(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", "rs1667266283,,,<DEL:926>,,,,,true\n")
    _check_extent_with_haplotype(spec, tmp_path, "rs1667266283,2,47480000,T")


def _check_extent_with_haplotype(spec: Path, tmp_path: Path, hap_site: str) -> None:
    alone = compile_module(spec, tmp_path / "alone")
    assert alone.success, alone.errors
    cells = ("variant_key", "variant_chrom", "variant_start")
    expected = pl.read_parquet(tmp_path / "alone" / SV_EXTENTS_PARQUET).select(cells).rows()
    weights = pl.read_parquet(tmp_path / "alone" / "weights.parquet")
    assert expected == weights.select("variant_key", "chrom", "start").rows()

    (spec / "haplotypes.csv").write_text(
        f"haplotype_name,rsid,chrom,start,ref,allele,gene\n*5,{hap_site},<DEL:926>,MSH2\n"
    )
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert not [w for w in result.warnings if "describe nothing" in w]
    assert pl.read_parquet(tmp_path / "out" / SV_EXTENTS_PARQUET).select(cells).rows() == expected
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    second = compile_module(back, tmp_path / "again")
    assert second.success, second.errors
    assert second.manifest.content_signature == result.manifest.content_signature
    assert second.manifest.artifact.digest == result.manifest.artifact.digest
