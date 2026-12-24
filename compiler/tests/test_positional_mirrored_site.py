"""RM536. An allele-bearing positional row can use the second witness at the CFTR mirror."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import (
    compile_module,
    load_csv_rows,
    positional,
    reverse_module,
    validate_spec,
)
from just_dna_compiler.compiler.reverse import reconstructed_projection
from just_dna_format.pgx import PharmVariantRow
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.vrs import VRS_SPEC_VERSION

from compiler.tests.test_a_mirrored_indel_genotype_names_one_event import (
    _RES_HEADER,
    _YAML,
    _locus,
)

_RSID = "rs113993960"
_SITE = ("7", 117559590)
_GENOTYPES = ("CTT/CTT", "A/ATCT", "A/A", "ATCT/ATCT")
_CODE = "rsid_genotype_reads_as_two_events"
_PHRASE = "placed by the second source at a mirrored site"
# Minted against the recorded GRCh38 window in assets/grch38_rm518_cftr_window.json.
_IDS = {"ATCT": "ga4gh:VA.1XMYiWeH-zAzuRLwPcJGQaQ1MHV5Sf0n", "A": "ga4gh:VA.aO4jof9SOHIHVkT3r8wsu1_BKpVBJCmp"}


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _spec(root: Path, deletion: str = "same_event", duplication: str = "unplaced") -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    chrom, start = _SITE
    loci = _locus(_RSID, 0, start, "ATCT", "A", deletion, chrom)
    loci += _locus(_RSID, 1, start, "A", "ATCT", duplication, chrom)
    rows = list(csv.DictReader((_RES_HEADER + loci).splitlines()))
    for row in rows:
        row.update(vrs_id=_IDS[row["ref"]], vrs_spec=VRS_SPEC_VERSION)
    _write(spec / "resolution.csv", rows)
    _write(
        spec / "pharm_variants.csv",
        [
            {"rsid": _RSID, "gene": "CFTR", "genotype": gt, "drug": "ivacaftor", "conclusion": "response"}
            for gt in _GENOTYPES
        ],
    )
    return spec


@pytest.mark.parametrize("deletion,duplication", [("same_event", "unplaced"), ("unplaced", "same_event")])
def test_witness_fills_the_recorded_identity(tmp_path: Path, deletion: str, duplication: str) -> None:
    spec = _spec(tmp_path, deletion, duplication)
    (locus,) = [r for r in _read(spec / "resolution.csv") if r["placement_verdict"] == "same_event"]
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success and result.manifest, result.errors
    frame = pl.read_parquet(out / "pharm_variants.parquet")
    columns = ["rsid", "variant_key", "chrom", "start", "ref", "alts", "vrs_id", "vrs_spec"]
    expected = tuple(int(locus[c]) if c == "start" else locus[c] for c in columns)
    assert set(frame.select("genotype", *columns).iter_rows()) == {(gt, *expected) for gt in _GENOTYPES}
    assert frame["authored_ident"].to_list() == [["rsid"]] * len(_GENOTYPES)
    assert result.manifest.compilation.positional_rows_placed == len(_GENOTYPES)


def test_validation_and_manifest_report_the_same_choices_once_per_table(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    validation = validate_spec(spec, strict=True)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert validation.valid and result.success and result.manifest, (validation.errors, result.errors)
    compilation = result.manifest.compilation
    (warning,) = [w for w in validation.warnings if _PHRASE in w]
    assert [w for w in compilation.warnings if _PHRASE in w] == [warning]
    assert f"pharm_variants.csv: {len(_GENOTYPES)} row(s) {_PHRASE}" in warning
    assert _RSID in warning and "7:117559590" in warning
    assert "filled from ATCT>A" in warning and "omitted A>ATCT" in warning
    assert all(gt in warning for gt in _GENOTYPES[:3]) and _GENOTYPES[-1] not in warning
    assert "(+1 more)" in warning
    assert validation.warnings_summary[_CODE] == compilation.warnings_summary[_CODE] == 1
    assert compilation.positional_rows_placed == len(_GENOTYPES)
    assert "positional_rows_unjoinable" not in validation.warnings_summary


@pytest.mark.parametrize("verdict", ["unplaced", "same_event", "undecided", ""])
def test_without_a_unique_witness_joinability_counts_every_row(tmp_path: Path, verdict: str) -> None:
    spec = _spec(tmp_path, verdict, verdict)
    _assert_unplaced(spec, tmp_path / "out")


def _assert_unplaced(spec: Path, out: Path) -> None:
    result = compile_module(spec, out, strict=True)
    assert result.success and result.manifest, result.errors
    rows = pl.read_parquet(out / "pharm_variants.parquet")
    assert set(rows.select("genotype", "chrom", "start", "ref", "alts", "vrs_id").iter_rows()) == {
        (gt, None, None, None, None, None) for gt in _GENOTYPES
    }
    assert result.manifest.compilation.positional_rows_placed == 0
    assert _CODE not in result.warnings_summary
    (warning,) = [w for w in result.warnings if "have no chrom+start" in w]
    assert f"{len(_GENOTYPES)} of {len(_GENOTYPES)} row(s) have no chrom+start" in warning


@pytest.mark.parametrize("keep_mirror", [False, True], ids=["no-mirror", "mirror-and-paralog"])
def test_another_site_keeps_the_choice_open(tmp_path: Path, keep_mirror: bool) -> None:
    spec = _spec(tmp_path)
    loci = _read(spec / "resolution.csv")
    other = dict(loci[1], chrom="8", locus_index="2", vrs_id="", vrs_spec="")
    _write(spec / "resolution.csv", (loci if keep_mirror else loci[:1]) + [other])
    _assert_unplaced(spec, tmp_path / "out")


def test_an_authored_duplication_is_checked_before_the_fill(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    _, duplication = _read(spec / "resolution.csv")
    row = _read(spec / "pharm_variants.csv")[0]
    _write(spec / "pharm_variants.csv", [{**row, **{k: duplication[k] for k in ("chrom", "start", "ref")}}])
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success, result.errors
    frame = pl.read_parquet(out / "pharm_variants.parquet")
    assert frame.select("chrom", "start", "ref", "alts", "vrs_id").row(0) == (*_SITE, "A", None, None)
    assert result.warnings_summary.get("positional_identity_contradicted") == 1
    assert _CODE not in result.warnings_summary


def test_a_judged_respelling_fills_only_the_missing_contig(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    start = _SITE[1] + 1  # the right-shifted F508del, 7:117559591 TCTT>T
    row = _read(spec / "pharm_variants.csv")[0]
    _write(spec / "pharm_variants.csv", [dict(row, start=str(start), ref="TCTT")])
    deletion, duplication = _read(spec / "resolution.csv")
    deletion.update(
        authored_event="same_event", judged_coordinate=authored_coordinate_key(None, start, "TCTT")
    )
    _write(spec / "resolution.csv", [deletion, duplication])
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success and result.manifest, result.errors
    frame = pl.read_parquet(out / "pharm_variants.parquet")
    assert frame.select("chrom", "start", "ref", "alts", "vrs_id").row(0) == (
        _SITE[0],
        start,
        "TCTT",
        None,
        None,
    )
    assert result.manifest.compilation.positional_rows_placed == 1
    assert result.warnings_summary[_CODE] == 1


def test_haplotype_and_score_state_an_allele_heteroplasmy_does_not(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    _write(spec / "haplotypes.csv", [{"haplotype_name": "F508del", "rsid": _RSID, "allele": "A"}])
    _write(
        spec / "model_terms.csv", [{"model": "cftr", "rsid": _RSID, "effect_allele": "A", "coefficient": "1"}]
    )
    _write(spec / "meta.csv", [{"members": "model_terms[model=cftr]", "link": "identity"}])
    _write(
        spec / "heteroplasmy.csv",
        [
            {
                "gene": "CFTR",
                "rsid": _RSID,
                "reference_sequence": "NC_000007.14",
                "measure_min": "0",
                "measure_max": "1",
                "conclusion": "fraction",
            }
        ],
    )
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success and result.manifest, result.errors
    expected = {
        "haplotypes": (*_SITE, "ATCT", "A", _IDS["ATCT"]),
        "model_terms": (*_SITE, "ATCT", None, None),
        "heteroplasmy": (None, None, None, None, None),
    }
    assert {
        name: pl.read_parquet(out / f"{name}.parquet")
        .select("chrom", "start", "ref", "alts", "vrs_id")
        .row(0)
        for name in expected
    } == expected
    placed_tables = {"haplotypes.csv", "pharm_variants.csv", "model_terms.csv"}
    assert {w.split(":")[0] for w in result.warnings if _PHRASE in w} == placed_tables
    assert result.warnings_summary[_CODE] == len(placed_tables)
    assert result.manifest.compilation.positional_rows_placed == sum(
        len(_read(spec / t)) for t in placed_tables
    )


def test_placed_rows_reverse_to_the_authored_cells_and_recompile_identically(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    out = tmp_path / "out"
    first = compile_module(spec, out, strict=True)
    assert first.success and first.manifest, first.errors
    assert first.manifest.compilation.positional_rows_placed == len(_GENOTYPES)
    back = reverse_module(out, tmp_path / "back")
    original = _read(spec / "pharm_variants.csv")
    assert [{k: v for k, v in r.items() if v} for r in _read(back / "pharm_variants.csv")] == original
    for source, dest in ((spec, "again"), (back, "lap")):
        result = compile_module(source, tmp_path / dest, strict=True)
        assert result.success and result.manifest, result.errors
        assert result.manifest.artifact.digest == first.manifest.artifact.digest
        assert result.manifest.content_signature == first.manifest.content_signature
        assert reconstructed_projection(result.manifest) == reconstructed_projection(first.manifest)


@pytest.mark.parametrize("verdict", ["unplaced", "same_event", "undecided", ""])
def test_unplaced_mirror_requires_both_strings_at_one_site(tmp_path: Path, verdict: str) -> None:
    spec = _spec(tmp_path, verdict, verdict)
    table = spec / "pharm_variants.csv"
    rows = _read(table)
    # A phased genotype keeps its order. A missing genotype, a different frame and a
    # genotype sharing only one allele with the mirror do not name the pair.
    rows.extend(dict(rows[0], genotype=g) for g in ("atct|a", "", "A/CTT"))
    _write(table, rows)
    code = "unplaced_mirrored_genotype"
    result = validate_spec(spec)
    assert result.warnings_summary.get(code) == 1
    [warning] = [w for w in result.warnings if "unplaced row(s) at mirrored sites" in w]
    assert "matched on rsID and genotype, a non-carrier reads as homozygous for the deletion" in warning
    assert f"1 homozygous for the insertion's reference ({_RSID} A/A ×1)" in warning
    assert f"1 homozygous for the longer string ({_RSID} ATCT/ATCT ×1)" in warning
    expected = {*_GENOTYPES[1:], "ATCT|A"}
    assert f"{len(expected)} unplaced row(s)" in warning
    assert all(f"{_RSID} {gt} ×1" in warning for gt in expected)
    assert "CTT/CTT" not in warning and "A/CTT" not in warning
    loci = _read(spec / "resolution.csv")
    loci[1]["start"] = str(_SITE[1] + 1)
    _write(spec / "resolution.csv", loci)
    assert code not in validate_spec(spec).warnings_summary


def test_a_single_allele_at_a_mirror_is_not_a_homozygote(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "", "")
    table = spec / "pharm_variants.csv"
    row = _read(table)[0]
    _write(table, [dict(row, genotype="A")])
    check = validate_spec(spec)
    [warning] = [w for w in check.warnings if "unplaced row(s) at mirrored sites" in w]
    assert (
        "0 homozygous for the insertion's reference, 0 homozygous for the longer string, 0 heterozygous"
        in warning
    )
    assert "a non-carrier reads" not in warning
    assert f"1 single-allele ({_RSID} A ×1)" in warning


def test_longer_string_alone_does_not_warn_about_non_carriers(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "", "")
    table = spec / "pharm_variants.csv"
    _write(table, [row for row in _read(table) if row["genotype"] == "ATCT/ATCT"])
    [warning] = [w for w in validate_spec(spec).warnings if "unplaced row(s) at mirrored sites" in w]
    assert f"1 homozygous for the longer string ({_RSID} ATCT/ATCT ×1)" in warning
    assert "a non-carrier reads" not in warning


def test_mirror_preview_canonicalises_without_placing_the_callers_rows(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    pharm, errors, _ = load_csv_rows(spec / "pharm_variants.csv", PharmVariantRow, "pharm_variants.csv")
    assert not errors and pharm
    loci, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors and loci
    raw = [r.model_copy(update={"variant_key": r.variant_key.upper()}) for r in loci]
    before = [r.model_dump() for r in [*pharm, *raw]]
    assert positional.unplaced_mirrored_genotypes(pharm, raw, genome_build="GRCh38") is None
    assert [r.model_dump() for r in [*pharm, *raw]] == before
    unasked = [r.model_copy(update={"placement_verdict": None, "placement_witness": None}) for r in raw]
    finding = positional.unplaced_mirrored_genotypes(pharm, unasked, genome_build="GRCh38")
    assert finding is not None and finding.code == "unplaced_mirrored_genotype"
    assert positional.unplaced_mirrored_genotypes(pharm, unasked, genome_build="GRCh37") is None


def test_six_mirror_pairs_show_five_and_count_the_rest(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "", "")
    resolution = spec / "resolution.csv"
    loci = _read(resolution)
    # The ClinVar slice records both directions of the NUDT15 mirror.
    source = Path(__file__).resolve().parents[2] / "assets" / "clinpgx_f508del" / "clinvar_mirrors.tsv"
    events = pl.read_csv(source, separator="\t", schema_overrides={"chrom": pl.String}).filter(
        pl.col("rsid") == "rs746071566"
    )
    records = "".join(
        _locus(rsid, i, start, ref, alt, "", chrom)
        for i, (chrom, start, ref, alt, rsid) in enumerate(
            events.select("chrom", "start", "ref", "alt", "rsid").iter_rows()
        )
    )
    nudt = list(csv.DictReader((_RES_HEADER + records).splitlines()))
    _write(resolution, loci + nudt)
    table = spec / "pharm_variants.csv"
    row = _read(table)[0]
    # Each real mirror has an unphased heterozygote and two distinct phased orders.
    rows = []
    for site, gene, drug in ((loci, "CFTR", row["drug"]), (nudt, "NUDT15", "thioguanine")):
        short, long = sorted((r["ref"] for r in site), key=len)
        for call in (f"{short}/{long}", f"{short}|{long}", f"{long}|{short}"):
            rows.append(dict(row, rsid=site[0]["rsid"], gene=gene, drug=drug, genotype=call))
    _write(table, rows)
    result = validate_spec(spec)
    assert result.valid, result.errors
    [warning] = [w for w in result.warnings if "unplaced row(s) at mirrored sites" in w]
    pairs = sorted(f"{r['rsid']} {r['genotype']} ×1" for r in rows)
    assert f"{len(pairs)} heterozygous ({', '.join(pairs[:5])} … and 1 more)" in warning
    assert pairs[-1] not in warning
    assert "a non-carrier reads" not in warning
