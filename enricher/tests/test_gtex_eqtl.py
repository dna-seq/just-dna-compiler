"""RM555 (PROPOSAL_0_14_PT2 § 4): the `gtex_eqtl` lane, built from inputs cut to the real GTEx v8 files.

Every header below is the real file's, read over HTTPS on 2026-12-24, and every data line is a real line: the MAF01
rows from `WGS_Feature_overlap_collapsed_VEP_short_4torus.MAF01.txt.gz`, and the gene and pair lines from
`Kidney_Cortex`'s eGenes and significant-pairs members of `GTEx_Analysis_v8_eQTL.tar`. Kidney_Cortex carries both genes
and four real significant pairs; every other tissue carries ANKRD65 and one of those four, because the build
needs all 49 members. Only `num_var` is rewritten, to the count the inclusive ±1 Mb rule gives over this short list,
since the real counts are over 10,770,860 variants. The rule itself was checked against the real files: it
reproduces `num_var` for all 20,315 Whole_Blood genes (and the probe's 1,207,976 pairs).
"""

import gzip
import io
import tarfile
import zlib
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import duckdb
import httpx
import polars as pl
import pytest
from just_dna_enricher import gtex_eqtl, gtex_eqtl_build, locations
from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.cli import app
from just_dna_enricher.licensing import TERMS_BY_SOURCE
from just_dna_enricher.net import StreamedFile
from just_dna_enricher.upload import plan_reference_snapshot
from just_dna_format.integrity import sha256_file
from just_dna_format.snapshot import RELEASE_FILENAME, SNAPSHOT_LICENSE_FILENAME, read_release
from just_dna_format.vrs import par_partner
from typer.testing import CliRunner

from enricher.tests.test_cache_pull_follows_the_hub import install_hub  # noqa: F401
from enricher.tests.test_prerelease_gates import quiet_hub  # noqa: F401

_ARCHIVE = "GTEx_Analysis_v8_eQTL.tar"
_MAF = "WGS_Feature_overlap_collapsed_VEP_short_4torus.MAF01.txt.gz"
_KIDNEY = "Kidney_Cortex"
_ANKRD65 = "ENSG00000235098.8"
_MTND1P23 = "ENSG00000225972.1"

_MAF_HEADER = (
    "SNP\tenhancer_d\tpromoter_d\topen_chromatin_region_d\tpromoter_flanking_region_d\tCTCF_binding_site_d\t"
    "TF_binding_site_d\t3_prime_UTR_variant_d\t5_prime_UTR_variant_d\tframeshift_variant_d\tintron_variant_d\t"
    "missense_variant_d\tnon_coding_transcript_exon_variant_d\tsplice_acceptor_variant_d\tsplice_donor_variant_d\t"
    "splice_region_variant_d\tstop_gained_d\tsynonymous_variant_d"
)
_MAF_ROWS = [
    "chr1_502653_G_T_b38\t0\t0\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "chr1_1237868_G_A_b38\t0\t0\t0\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "chr1_1408286_G_A_b38\t0\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "chr1_1409306_A_G_b38\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t1\t0\t0\t0\t0\t0",
    "chr1_1415754_CCGCT_C_b38\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "chr2_10610_G_A_b38\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
]
_GENES_HEADER = (
    "gene_id\tgene_name\tgene_chr\tgene_start\tgene_end\tstrand\tnum_var\tbeta_shape1\tbeta_shape2\ttrue_df\t"
    "pval_true_df\tvariant_id\ttss_distance\tchr\tvariant_pos\tref\talt\tnum_alt_per_site\trs_id_dbSNP151_GRCh38p7\t"
    "minor_allele_samples\tminor_allele_count\tmaf\tref_factor\tpval_nominal\tslope\tslope_se\tpval_perm\tpval_beta\t"
    "qval\tpval_nominal_threshold\tlog2_aFC\tlog2_aFC_lower\tlog2_aFC_upper"
)
_GENE_LINES = {
    _MTND1P23: "ENSG00000225972.1\tMTND1P23\tchr1\t629062\t629433\t+\t4328\t1.02345\t488.44\t43.9875\t4.36587e-07\t"
    "chr1_1522875_T_G_b38\t893813\tchr1\t1522875\tT\tG\t1\trs28675990\t4\t6\t0.0410959\t1\t1.29143e-07\t-1.52807\t"
    "0.246923\t9.999e-05\t0.00017313\t0.00416608\t9.45682e-06\t-6.643856\t-6.643856\t-6.643856",
    _ANKRD65: "ENSG00000235098.8\tANKRD65\tchr1\t1418420\t1421769\t-\t7117\t1.03073\t787.6\t43.3313\t2.20357e-06\t"
    "chr1_1409623_T_C_b38\t-12146\tchr1\t1409623\tT\tC\t1\trs1240713\t14\t16\t0.109589\t1\t6.19713e-07\t-0.95376\t"
    "0.166102\t0.00109989\t0.00140756\t0.0229196\t6.11144e-06\t-2.071331\t-2.933761\t-1.115879",
}
_PAIRS_HEADER = (
    "variant_id\tgene_id\ttss_distance\tma_samples\tma_count\tmaf\tpval_nominal\tslope\tslope_se\t"
    "pval_nominal_threshold\tmin_pval_nominal\tpval_beta"
)
_EVERY_TISSUE_PAIR = (
    "chr1_1409306_A_G_b38\tENSG00000235098.8\t-12463\t12\t14\t0.0958904\t2.71722e-06\t-0.842036\t0.158367\t"
    "6.11144e-06\t6.19713e-07\t0.00140756"
)
_KIDNEY_PAIRS = [
    "chr1_1237868_G_A_b38\tENSG00000225972.1\t608806\t4\t4\t0.0273973\t1.04902e-06\t2.36124\t0.422309\t"
    "9.45682e-06\t1.29143e-07\t0.00017313",
    "chr1_1408286_G_A_b38\tENSG00000235098.8\t-13483\t12\t14\t0.0958904\t2.71722e-06\t-0.842036\t0.158367\t"
    "6.11144e-06\t6.19713e-07\t0.00140756",
    "chr1_1415754_CCGCT_C_b38\tENSG00000235098.8\t-6015\t13\t15\t0.10274\t2.27166e-06\t-0.87634\t0.163229\t"
    "6.11144e-06\t6.19713e-07\t0.00140756",
]


def _fields(line: str, column: str, header: str) -> str:
    return line.split("\t")[header.split("\t").index(column)]


def _counted(gene_line: str) -> int:
    """`num_var` over this fixture's list: listed variants on the gene's chromosome within 1 Mb of its TSS."""
    strand = _fields(gene_line, "strand", _GENES_HEADER)
    tss = int(_fields(gene_line, "gene_start" if strand == "+" else "gene_end", _GENES_HEADER))
    chrom = _fields(gene_line, "gene_chr", _GENES_HEADER)
    return sum(
        1
        for row in _MAF_ROWS
        if row.split("_")[0] == chrom and abs(int(row.split("_")[1]) - tss) <= locations.GTEX_EQTL_WINDOW
    )


def _with_count(gene_line: str, count: int) -> str:
    fields = gene_line.split("\t")
    fields[_GENES_HEADER.split("\t").index("num_var")] = str(count)
    return "\t".join(fields)


def _genes_of(tissue: str) -> list[str]:
    return [_MTND1P23, _ANKRD65] if tissue == _KIDNEY else [_ANKRD65]


def _gz(lines: list[str]) -> bytes:
    return gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0)


def inputs(path: Path, *, defect: str = "", reverse: bool = False) -> Path:
    """Both pinned inputs in `path`, optionally with one defect, optionally with every row order reversed."""
    path.mkdir(exist_ok=True)
    rows = list(_MAF_ROWS)
    if defect == "build":
        rows[0] = rows[0].replace("b38", "b37", 1)
    if reverse:
        rows.reverse()
    header = _MAF_HEADER.replace("SNP", "variant_id", 1) if defect == "header" else _MAF_HEADER
    (path / _MAF).write_bytes(_gz([header, *rows]))
    with tarfile.open(path / _ARCHIVE, "w") as archive:
        for tissue in sorted(locations.GTEX_EQTL_TISSUES, reverse=reverse):
            if defect == "tissue" and tissue == "Whole_Blood":
                continue
            genes = [_with_count(_GENE_LINES[g], _counted(_GENE_LINES[g])) for g in _genes_of(tissue)]
            if defect == "counts" and tissue == "Liver":
                genes[0] = _with_count(_GENE_LINES[_ANKRD65], _counted(_GENE_LINES[_ANKRD65]) + 1)
            pairs = [_EVERY_TISSUE_PAIR, *(_KIDNEY_PAIRS if tissue == _KIDNEY else [])]
            if defect == "foreign" and tissue == "Liver":
                pairs = [_EVERY_TISSUE_PAIR.replace("chr1_1409306_A_G", "chr1_1409306_A_C", 1)]
            if reverse:
                genes.reverse()
                pairs.reverse()
            for kind, header_line, lines in (
                ("egenes", _GENES_HEADER, genes),
                ("signif_variant_gene_pairs", _PAIRS_HEADER, pairs),
            ):
                if defect == "missing" and tissue == "Whole_Blood" and kind == "egenes":
                    continue
                data = _gz([header_line, *lines])
                info = tarfile.TarInfo(f"GTEx_Analysis_v8_eQTL/{tissue}.v8.{kind}.txt.gz")
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
    return path


@pytest.fixture
def lane(tmp_path: Path) -> Path:
    out = tmp_path / "out"
    gtex_eqtl_build.build_snapshot(out, source=inputs(tmp_path / "source"))
    return out


def test_registered() -> None:
    lane = LANES_BY_NAME["gtex_eqtl"]
    assert lane.terms is None
    (key,) = lane.licence_sources
    row = TERMS_BY_SOURCE[key].row("expression_effect", declared_use="commercial")
    assert row.license is row.commercial_use is None and row.redistribution is True
    assert "The data used for the analyses described in this manuscript" in (row.attribution or "")
    assert "most current" in (row.notice or "") and "endorsement" in (row.notice or "")
    root = Path(__file__).resolve().parents[2]
    assert lane.env_var in (root / ".env.template").read_text()
    assert lane.env_var in (root / "docs/ENRICHER.md").read_text()


def test_cli(tmp_path: Path) -> None:
    result = CliRunner().invoke(
        app, ["gtex-eqtl", "build", "--source", str(tmp_path), "--out", str(tmp_path / "out")]
    )
    assert result.exit_code == 1 and _ARCHIVE in result.output


def test_three_files_with_the_proposals_columns_sorted_for_a_lookup(lane: Path) -> None:
    data = lane / "data"
    assert sorted(p.name for p in data.iterdir()) == sorted(locations.GTEX_EQTL_FILES)
    significant = pl.read_parquet(data / locations.GTEX_EQTL_SIGNIFICANT)
    tested_genes = pl.read_parquet(data / locations.GTEX_EQTL_TESTED_GENES)
    tested_variants = pl.read_parquet(data / locations.GTEX_EQTL_TESTED_VARIANTS)
    assert significant.columns == [
        "chrom", "start", "ref", "alt", "gene_id", "gene_symbol", "tissue", "slope", "slope_se", "pval_nominal",
    ]  # fmt: skip
    assert tested_genes.columns == ["gene_id", "tissue", "chrom", "tss"]
    assert tested_variants.columns == ["chrom", "start", "ref", "alt"]
    key = ["chrom", "start", "ref", "alt"]
    assert significant.equals(significant.sort([*key, "tissue", "gene_id"]))
    assert tested_genes.equals(tested_genes.sort("chrom", "tss", "tissue", "gene_id"))
    assert tested_variants.equals(tested_variants.sort(key))
    # The tested set is every listed variant and every gene line, and nothing else.
    assert set(tested_variants.iter_rows()) == {
        (r.split("_")[0].removeprefix("chr"), int(r.split("_")[1]), r.split("_")[2], r.split("_")[3])
        for r in _MAF_ROWS
    }
    assert set(tested_genes.select("gene_id", "tissue").iter_rows()) == {
        (g, t) for t in locations.GTEX_EQTL_TISSUES for g in _genes_of(t)
    }
    release = read_release(lane)
    assert release is not None and release.row_counts == {
        locations.GTEX_EQTL_SIGNIFICANT: significant.height,
        locations.GTEX_EQTL_TESTED_GENES: tested_genes.height,
        locations.GTEX_EQTL_TESTED_VARIANTS: tested_variants.height,
    }
    extra = release.model_extra or {}
    assert extra["tested_pairs_checked"] == tested_genes.height
    assert "not proof that the variants are the same ones" in extra["tested_set_check"]


def test_lookup_agrees_with_the_original_sql(lane: Path) -> None:
    """Compare whole answers on the v8 slice, including the swapped and missing orientations."""
    data = lane / "data"
    release = read_release(lane)
    assert release and release.dataset
    with duckdb.connect() as con:
        for start, ref, alt, gene, tissue in (
            (1408286, "G", "A", _ANKRD65, _KIDNEY),
            (1408286, "A", "G", _ANKRD65, None),
            (1409306, "A", "G", None, None),
            (502653, "G", "T", None, _KIDNEY),
            (1415754, "CCGCT", "C", _ANKRD65, _KIDNEY),
            (1415754, "C", "CCGCT", None, None),
        ):
            stable = gene.partition(".")[0] if gene else None
            at = f"chrom = '1' AND start = {start}"
            filters = f" AND upper(split_part(gene_id, '.', 1)) = '{stable}'" if stable else ""
            if tissue:
                filters += f" AND tissue = '{tissue}'"
            listed = con.execute(
                f"SELECT ref, alt FROM read_parquet(?) WHERE {at} "
                "AND ((ref = ? AND alt = ?) OR (? AND ref = ? AND alt = ?)) ORDER BY (ref = ?) DESC LIMIT 1",
                [
                    str(data / locations.GTEX_EQTL_TESTED_VARIANTS),
                    ref,
                    alt,
                    len(ref) == len(alt),
                    alt,
                    ref,
                    ref,
                ],
            ).fetchall()
            other, effect = listed[0] if listed else (None, None)
            tested = 0
            rows = []
            if listed:
                window = locations.GTEX_EQTL_WINDOW
                (tested,) = con.execute(
                    "SELECT count(*) FROM read_parquet(?) WHERE chrom = '1' "
                    f"AND tss BETWEEN {start - window} AND {start + window}{filters}",
                    [str(data / locations.GTEX_EQTL_TESTED_GENES)],
                ).fetchall()[0]
                rows = con.execute(
                    "SELECT gene_id, gene_symbol, tissue, slope, slope_se, pval_nominal FROM read_parquet(?) "
                    f"WHERE {at} AND ref = ? AND alt = ?{filters} ORDER BY tissue, gene_id",
                    [str(data / locations.GTEX_EQTL_SIGNIFICANT), other, effect],
                ).fetchall()
            expected = gtex_eqtl.GtexEqtlAnswer(
                "significant" if rows else "tested_null" if tested else "untested",
                "1",
                start,
                ref,
                alt,
                stable,
                tissue,
                effect,
                other,
                tested,
                tuple(gtex_eqtl.GtexEqtlEffect(*row) for row in rows),
                release.dataset,
            )
            assert (
                gtex_eqtl.lookup_eqtl(
                    lane,
                    chrom="chr1",
                    start=start,
                    ref=ref.lower(),
                    alt=alt.lower(),
                    gene_id=f" {gene.lower()} " if gene else None,
                    tissue=tissue.upper() if tissue else None,
                )
                == expected
            )


def test_significant_names_the_allele_the_slope_is_on(lane: Path) -> None:
    answer = gtex_eqtl.lookup_eqtl(
        lane, chrom="chr1", start=1408286, ref="G", alt="A", gene_id="ENSG00000235098", tissue="kidney_cortex"
    )
    assert answer.state == "significant" and answer.tested_pairs == 1
    assert (answer.effect_allele, answer.other_allele) == ("A", "G")
    real = dict(zip(_PAIRS_HEADER.split("\t"), _KIDNEY_PAIRS[1].split("\t"), strict=True))
    assert answer.significant == (
        gtex_eqtl.GtexEqtlEffect(
            _ANKRD65,
            "ANKRD65",
            _KIDNEY,
            float(real["slope"]),
            float(real["slope_se"]),
            float(real["pval_nominal"]),
        ),
    )
    assert answer.release == "gtex_v8" and answer.tissue == _KIDNEY and answer.gene_id == "ENSG00000235098"


def test_with_no_scope_the_rows_and_a_count_never_a_row_per_null(lane: Path) -> None:
    answer = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1408286, ref="G", alt="A")
    tested = {(g, t) for t in locations.GTEX_EQTL_TISSUES for g in _genes_of(t)}
    assert answer.state == "significant" and answer.tested_pairs == len(tested)
    assert [(e.tissue, e.gene_id) for e in answer.significant] == [(_KIDNEY, _ANKRD65)]
    every = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1409306, ref="A", alt="G")
    assert [e.tissue for e in every.significant] == sorted(locations.GTEX_EQTL_TISSUES)


def test_a_swapped_query_finds_the_variant_and_names_gtexs_alt(lane: Path) -> None:
    straight = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1408286, ref="G", alt="A")
    swapped = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1408286, ref="A", alt="G")
    assert (swapped.ref, swapped.alt) == ("A", "G")
    assert (swapped.effect_allele, swapped.other_allele) == (straight.effect_allele, straight.other_allele)
    assert swapped.effect_allele == swapped.ref != swapped.alt
    assert swapped.significant == straight.significant and swapped.state == straight.state


def test_tested_null_is_a_tested_pair_with_no_significant_row(lane: Path) -> None:
    answer = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=502653, ref="G", alt="T")
    assert answer.state == "tested_null" and answer.significant == ()
    assert answer.tested_pairs == len([(g, t) for t in locations.GTEX_EQTL_TISSUES for g in _genes_of(t)])
    scoped = gtex_eqtl.lookup_eqtl(
        lane, chrom="1", start=1237868, ref="G", alt="A", gene_id=_ANKRD65, tissue=_KIDNEY
    )
    assert (scoped.state, scoped.tested_pairs, scoped.effect_allele) == ("tested_null", 1, "A")


def test_untested_off_the_list_or_out_of_reach_or_out_of_scope(lane: Path) -> None:
    off_list = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1408286, ref="G", alt="C")
    assert (off_list.state, off_list.tested_pairs, off_list.effect_allele) == ("untested", 0, None)
    no_gene = gtex_eqtl.lookup_eqtl(lane, chrom="2", start=10610, ref="G", alt="A")
    assert (no_gene.state, no_gene.tested_pairs, no_gene.effect_allele) == ("untested", 0, "A")
    not_in_tissue = gtex_eqtl.lookup_eqtl(
        lane, chrom="1", start=502653, ref="G", alt="T", gene_id=_MTND1P23, tissue="Liver"
    )
    assert (not_in_tissue.state, not_in_tissue.tested_pairs) == ("untested", 0)
    assert {off_list.state, no_gene.state, not_in_tissue.state} < gtex_eqtl.GTEX_EQTL_STATES


def test_an_indel_spelled_two_ways_is_one_answer(lane: Path) -> None:
    vcf = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1415754, ref="CCGCT", alt="C")
    padded = gtex_eqtl.lookup_eqtl(lane, chrom="chr1", start=1415754, ref="ccgcta", alt="ca")
    assert vcf == padded and vcf.state == "significant"
    assert [(e.tissue, e.gene_id) for e in vcf.significant] == [(_KIDNEY, _ANKRD65)]
    assert vcf.effect_allele == "C"


def test_a_swapped_indel_is_the_mirrored_event_and_not_the_variant(lane: Path) -> None:
    deletion = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1415754, ref="CCGCT", alt="C")
    insertion = gtex_eqtl.lookup_eqtl(lane, chrom="1", start=1415754, ref="C", alt="CCGCT")
    assert deletion.state == "significant"
    assert (insertion.state, insertion.tested_pairs, insertion.effect_allele, insertion.significant) == (
        "untested", 0, None, (),
    )  # fmt: skip


def test_a_y_par_locus_is_asked_at_its_x_partner(tmp_path: Path) -> None:
    """GTEx v8 holds PAR1 on X only; the same place spelled on Y gets X's answer, and a non-PAR Y locus none."""
    source = inputs(tmp_path / "source")
    par_x = "chrX_1000000_G_A_b38\t" + "\t".join(["0"] * 17)
    lines = gzip.decompress((source / _MAF).read_bytes()).decode().splitlines()
    (source / _MAF).write_bytes(_gz([*lines, par_x]))
    out = tmp_path / "out"
    gtex_eqtl_build.build_snapshot(out, source=source)
    partner = par_partner("Y", 1000000)
    assert partner == ("X", 1000000)
    on_x = gtex_eqtl.lookup_eqtl(out, chrom="X", start=1000000, ref="G", alt="A")
    on_y = gtex_eqtl.lookup_eqtl(out, chrom="chrY", start=1000000, ref="G", alt="A")
    assert on_y == on_x and on_x.effect_allele == "A" and on_x.state == "untested"
    assert on_y.chrom == "X"
    outside = gtex_eqtl.lookup_eqtl(out, chrom="Y", start=20_000_000, ref="G", alt="A")
    assert (outside.chrom, outside.state, outside.effect_allele) == ("Y", "untested", None)


def test_a_corrupt_member_is_the_builders_error(tmp_path: Path) -> None:
    source = inputs(tmp_path / "source")
    raw = bytearray((source / _ARCHIVE).read_bytes())
    # Flip bytes inside the first member's deflate stream, after its tar and gzip headers.
    for offset in range(512 + 20, 512 + 60):
        raw[offset] ^= 0xFF
    (source / _ARCHIVE).write_bytes(bytes(raw))
    with pytest.raises(gtex_eqtl_build.GtexEqtlError, match="Cannot read GTEx v8"):
        gtex_eqtl_build.build_snapshot(tmp_path / "out", source=source)


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"alt": ""}, "REF and ALT"),
        ({"alt": "A|T"}, "REF and ALT"),
        ({"alt": "T,C"}, "REF and ALT"),
        ({"alt": "N"}, "REF and ALT"),
        ({"alt": "G"}, "REF and ALT"),
        ({"chrom": "chrUn"}, "REF and ALT"),
        ({"chrom": "38"}, "REF and ALT"),
        ({"chrom": "A1"}, "REF and ALT"),
        ({"tissue": "Kidney"}, "GTEx v8 tissues"),
        ({"gene_id": "ANKRD65"}, "Ensembl id"),
    ],
)
def test_a_query_that_is_not_one_is_a_value_error_not_untested(
    tmp_path: Path, kwargs: dict[str, str], match: str
) -> None:
    query = {"chrom": "1", "start": 1408286, "ref": "G", "alt": "A", **kwargs}
    with pytest.raises(ValueError, match=match):
        gtex_eqtl.lookup_eqtl(tmp_path, **query)  # type: ignore[arg-type]


def _truncate(path: Path) -> None:
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])


def _drop_a_row(path: Path) -> None:
    pl.read_parquet(path).head(-1).write_parquet(path)


_DAMAGE: dict[str, Callable[[Path], object] | None] = {
    "absent": None,
    "no-release": lambda out: (out / RELEASE_FILENAME).unlink(),
    "missing-file": lambda out: (out / "data" / locations.GTEX_EQTL_TESTED_GENES).unlink(),
    "truncated": lambda out: _truncate(out / "data" / locations.GTEX_EQTL_SIGNIFICANT),
    "short-but-valid": lambda out: _drop_a_row(out / "data" / locations.GTEX_EQTL_TESTED_VARIANTS),
}


@pytest.mark.parametrize("damage", sorted(_DAMAGE))
def test_a_lane_that_cannot_be_read_is_its_own_error(tmp_path: Path, damage: str) -> None:
    out = tmp_path / "out"
    harm = _DAMAGE[damage]
    if harm is not None:
        gtex_eqtl_build.build_snapshot(out, source=inputs(tmp_path / "source"))
        assert gtex_eqtl.lookup_eqtl(out, chrom="1", start=502653, ref="G", alt="T").state == "tested_null"
        harm(out)
    with pytest.raises(gtex_eqtl.GtexEqtlReferenceError):
        gtex_eqtl.lookup_eqtl(out, chrom="1", start=502653, ref="G", alt="T")


def test_a_changed_count_refuses_the_build_and_names_the_pair(tmp_path: Path) -> None:
    out = tmp_path / "out"
    with pytest.raises(
        gtex_eqtl_build.GtexEqtlError, match=r"for 1 of \d+ \(gene, tissue\) pairs: Liver " + _ANKRD65
    ):
        gtex_eqtl_build.build_snapshot(out, source=inputs(tmp_path / "source", defect="counts"))
    assert read_release(out) is None and not (out / "data").exists()


@pytest.mark.parametrize("defect", ["build", "foreign", "header", "missing", "tissue"])
def test_inconsistent_inputs(tmp_path: Path, defect: str) -> None:
    out = tmp_path / "out"
    with pytest.raises(gtex_eqtl_build.GtexEqtlError):
        gtex_eqtl_build.build_snapshot(out, source=inputs(tmp_path / "source", defect=defect))
    assert read_release(out) is None


def test_the_build_is_independent_of_input_order(tmp_path: Path, lane: Path) -> None:
    captured = {p.name: sha256_file(p) for p in (lane / "data").iterdir()}
    again = tmp_path / "again"
    gtex_eqtl_build.build_snapshot(again, source=inputs(tmp_path / "reversed", reverse=True))
    assert {p.name: sha256_file(p) for p in (again / "data").iterdir()} == captured


@pytest.mark.usefixtures("quiet_hub")
def test_build_status_publish_pull(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    caplog: pytest.LogCaptureFixture,
) -> None:
    source = inputs(tmp_path / "source")
    lane = LANES_BY_NAME["gtex_eqtl"]
    out = tmp_path / lane.name
    runner = CliRunner()
    result = runner.invoke(app, [*lane.build_command.split(), "--source", str(source), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "GTEx commercial use is unknown" in caplog.text
    release = read_release(out)
    assert release and release.dataset == "gtex_v8" and release.genome_build == "GRCh38"
    assert release.source_sha256 == {p.name: sha256_file(p) for p in source.iterdir()}
    assert release.source_url == {p.name: None for p in source.iterdir()}
    assert release.license is TERMS_BY_SOURCE[lane.licence_sources[0]].license
    notice = out / SNAPSHOT_LICENSE_FILENAME
    assert release.license_sha256 == sha256_file(notice)
    assert release.built_at is not None
    date = datetime.fromisoformat(release.built_at).strftime("%m/%d/%y")
    assert "most current" in notice.read_text() and f"GTEx Portal on {date}." in notice.read_text()
    assert "MM/DD/YY" not in notice.read_text()
    monkeypatch.setenv(lane.env_var, str(out))
    status = runner.invoke(app, ["cache", "status"])
    assert any(
        line.split()[:2] == [lane.name, "present"] and release.dataset in line
        for line in status.output.splitlines()
    )
    plan = plan_reference_snapshot(out, lane.publish_repo)
    assert set(plan.files) == {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    dry = runner.invoke(
        app, ["cache", "rebuild", "--only", lane.name, "--out", str(tmp_path), "--publish", "--dry-run"]
    )
    assert dry.exit_code == 0 and "would upload" in dry.output, dry.output
    files = {name: (out / name).read_bytes() for name in plan.files}
    install: Callable[[str, dict[str, bytes]], object] = request.getfixturevalue("install_hub")
    install(lane.name, files)
    caplog.clear()
    dest = tmp_path / "pulled"
    assert lane.ensure(dest) == dest
    assert "GTEx commercial use is unknown" in caplog.text
    assert {name: (dest / name).read_bytes() for name in files} == files
    assert gtex_eqtl.lookup_eqtl(dest, chrom="1", start=502653, ref="G", alt="T").state == "tested_null"


def test_fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = inputs(tmp_path / "inputs")
    archive = "https://storage.googleapis.com/adult-gtex/bulk-qtl/v8/single-tissue-cis-qtl/"
    references = "https://storage.googleapis.com/adult-gtex/references/v8/reference-tables/"
    urls = {_ARCHIVE: archive + _ARCHIVE, _MAF: references + _MAF}

    def fetch(dest: Path, url: str, **kwargs: object) -> StreamedFile:
        assert urls[dest.name] == url
        dest.write_bytes((source / dest.name).read_bytes())
        return StreamedFile(dest, sha256_file(dest).removeprefix("sha256:"))

    monkeypatch.setattr(gtex_eqtl_build, "stream_to_file", fetch)
    out = tmp_path / "download"
    gtex_eqtl_build.build_snapshot(out)
    release = read_release(out)
    assert release and release.source_url == urls
    assert release.source_sha256 == {name: sha256_file(source / name) for name in urls}
    assert "MM/DD/YY" not in (out / SNAPSHOT_LICENSE_FILENAME).read_text()
    assert sorted(p.name for p in out.rglob("*") if p.is_file()) == sorted(
        [*locations.GTEX_EQTL_FILES, SNAPSHOT_LICENSE_FILENAME, RELEASE_FILENAME]
    )


def _gunzip_head(data: bytes) -> list[str]:
    return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data).decode().splitlines()


@pytest.mark.network
def test_the_real_files_still_have_the_columns_the_build_reads() -> None:
    """The headers the fixtures copy, read off GTEx's bucket by range: the MAF01 list and the tar's first two members."""
    maf_url = "https://storage.googleapis.com/adult-gtex/references/v8/reference-tables/" + _MAF
    tar_url = "https://storage.googleapis.com/adult-gtex/bulk-qtl/v8/single-tissue-cis-qtl/" + _ARCHIVE
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        maf_head = client.get(maf_url, headers={"Range": "bytes=0-65535"}).content
        first = client.get(tar_url, headers={"Range": "bytes=0-66047"}).content
        size = int(first[124:136].rstrip(b"\0 "), 8)
        second_at = 512 + -(-size // 512) * 512
        second = client.get(tar_url, headers={"Range": f"bytes={second_at}-{second_at + 66047}"}).content
    assert _gunzip_head(maf_head)[0] == _MAF_HEADER
    assert first[:100].rstrip(b"\0").decode().endswith(".v8.egenes.txt.gz")
    assert _gunzip_head(first[512:])[0] == _GENES_HEADER
    assert second[:100].rstrip(b"\0").decode().endswith(".v8.signif_variant_gene_pairs.txt.gz")
    assert _gunzip_head(second[512:])[0] == _PAIRS_HEADER
