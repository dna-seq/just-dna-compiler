"""Build the `gtex_eqtl` lane from GTEx v8 (RM555, PROPOSAL_0_14_PT2 § 4): three files, and a tested set it proves.

The snapshot holds `significant` (every significant variant–gene pair of the 49 tissues), `tested_genes` (every gene
each tissue tested, with its TSS) and `tested_variants` (the MAF ≥ 0.01 list). GTEx v8 tested a variant for a gene in
a tissue when the variant is on that list and lies within 1 Mb of the gene's TSS, inclusive at both ends, on the
gene's chromosome (the v8 methods page; the TSS is `gene_start` on `+` and `gene_end` on `-`). The build proves
that rule before it writes: it recounts the listed variants in the window of every (gene, tissue) pair and compares
the count with the eGenes file's own `num_var`, refusing on any difference. Equal counts are not proof that the
variants are the same ones, and `release.json` says so.

What the real files look like was read over HTTPS on 2026-12-24 (`@probe-the-real-file`): the MAF01 list's variant
column is headed `SNP`, not `variant_id`, followed by seventeen annotation flags; the eGenes and significant-pairs
headers are the ones the fixtures in `test_gtex_eqtl.py` copy verbatim. No listed variant pads both alleles, so
`trim_allele` leaves every GTEx spelling as it is and the stored `start` is GTEx's own POS, the coordinate its window
was drawn on. The build asserts that rather than assuming it.
"""

import gzip
import logging
import tarfile
import zlib
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import polars as pl
from just_dna_format.alleles import trim_allele
from just_dna_format.base import coordinate_key
from just_dna_format.integrity import sha256_file
from just_dna_format.keys import key_compared
from just_dna_format.layout import atomic_write_text
from just_dna_format.snapshot import (
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    SnapshotRelease,
    begin_snapshot_write,
)

from just_dna_enricher.licensing import GTEX_EQTL_TERMS
from just_dna_enricher.locations import (
    GTEX_EQTL_FILES,
    GTEX_EQTL_SIGNIFICANT,
    GTEX_EQTL_TESTED_GENES,
    GTEX_EQTL_TESTED_VARIANTS,
    GTEX_EQTL_TISSUES,
    GTEX_EQTL_WINDOW,
)
from just_dna_enricher.net import EndpointRetired, stream_to_file
from just_dna_enricher.transaction import spec_lock
from just_dna_enricher.verification import examples

#: GTEx acquisition diagnostics.
logger = logging.getLogger(__name__)
_BASE = "https://storage.googleapis.com/adult-gtex"
_ARCHIVE = "GTEx_Analysis_v8_eQTL.tar"
_MAF = "WGS_Feature_overlap_collapsed_VEP_short_4torus.MAF01.txt.gz"
_URLS = {
    _ARCHIVE: f"{_BASE}/bulk-qtl/v8/single-tissue-cis-qtl/{_ARCHIVE}",
    _MAF: f"{_BASE}/references/v8/reference-tables/{_MAF}",
}
_GENES = ".v8.egenes.txt.gz"
_PAIRS = ".v8.signif_variant_gene_pairs.txt.gz"
#: The MAF01 list's variant column, as the real file heads it (read 2026-12-24).
_LIST_COLUMN = "SNP"
_KEY = ["chrom", "start", "ref", "alt"]
_PATTERN = r"^chr([0-9]+|X|Y)_([1-9][0-9]*)_([ACGT]+)_([ACGT]+)_b38$"
_GENE_COLUMNS = ["gene_id", "gene_name", "gene_chr", "gene_start", "gene_end", "strand", "num_var"]
_PAIR_COLUMNS = ["variant_id", "gene_id", "slope", "slope_se", "pval_nominal"]
_SIGNIFICANT_ORDER = [*_KEY, "tissue", "gene_id"]
#: What `release.json` says the tested-set proof is and is not, beside the number of pairs it covered.
TESTED_SET_CHECK = (
    "for every (gene, tissue) pair the eGenes files list, the MAF01 variants within 1 Mb of the TSS were counted "
    "and equal the file's num_var; an equality of counts, not proof that the variants are the same ones"
)


class GtexEqtlError(ValueError):
    """The v8 inputs could not establish a complete tested set."""


class GtexEqtlUnavailable(GtexEqtlError):
    """GTEx did not supply a required download."""


class GtexEqtlRetired(GtexEqtlUnavailable, EndpointRetired):
    """GTEx retired a pinned input."""


def _contigs(frame: pl.DataFrame, column: str) -> pl.Expr:
    """`column`'s contig spellings folded through the keying layer: one call per distinct value, not per row."""
    spellings = frame[column].unique().to_list()
    return pl.col(column).replace_strict(
        {s: key_compared("chrom", s) for s in spellings}, return_dtype=pl.String
    )


def _decode(frame: pl.DataFrame, column: str) -> pl.DataFrame:
    """GTEx's `chr1_13550_G_A_b38` into the lane's `chrom, start, ref, alt`, refusing any id of another shape."""
    parts = (
        frame.with_columns(
            pl.col(column).str.extract_groups(_PATTERN).struct.rename_fields(_KEY).alias("_key")
        )
        .unnest("_key")
        .with_columns(pl.col("start").cast(pl.Int64))
    )
    bad = parts.filter(pl.col("chrom").is_null() | (pl.col("ref") == pl.col("alt")))[column].to_list()
    if bad:
        raise GtexEqtlError(
            f"{len(bad)} GTEx id(s) are not a b38 variant with distinct REF and ALT: {examples(bad)}"
        )
    return parts.drop(column).with_columns(_contigs(parts, "chrom"))


def _tested_variants(path: Path) -> pl.DataFrame:
    """The MAF01 list as `chrom, start, ref, alt`, in GTEx's spelling, which the reader's trim leaves unchanged."""
    with gzip.open(path, "rt") as handle:
        header = handle.readline().rstrip("\n").split("\t")
    if _LIST_COLUMN not in header:
        raise GtexEqtlError(f"MAF01 has no `{_LIST_COLUMN}` column; its header starts {examples(header)}")
    variants = _decode(
        pl.read_csv(path, separator="\t", columns=[_LIST_COLUMN], infer_schema=False, quote_char=None),
        _LIST_COLUMN,
    )
    if variants.is_empty():
        raise GtexEqtlError("MAF01 lists no variant")
    duplicated = variants.filter(variants.is_duplicated())
    if not duplicated.is_empty():
        raise GtexEqtlError(f"MAF01 lists {duplicated.height} duplicate variant row(s)")
    # Only an allele padded on both sides can trim. None is in v8; one that did would move off the POS GTEx drew
    # its window on, so the build refuses rather than store a coordinate the recount did not test.
    padded = variants.filter((pl.col("ref").str.len_bytes() > 1) & (pl.col("alt").str.len_bytes() > 1))
    moved = [
        coordinate_key(chrom, start, ref, alt)
        for chrom, start, ref, alt in padded.select(_KEY).iter_rows()
        if trim_allele(start, ref, alt) != (start, ref, alt)
    ]
    if moved:
        raise GtexEqtlError(
            f"{len(moved)} MAF01 variant(s) are not in their trimmed spelling: {examples(moved)}"
        )
    return variants.sort(_KEY)


def _members(archive: tarfile.TarFile) -> dict[str, tarfile.TarInfo]:
    expected = {t + suffix for t in GTEX_EQTL_TISSUES for suffix in (_GENES, _PAIRS)}
    members: dict[str, tarfile.TarInfo] = {}
    for member in archive:
        if not member.isfile():
            continue
        name = Path(member.name).name
        if name in members:
            raise GtexEqtlError(f"Duplicate GTEx member {name}")
        members[name] = member
    different = sorted(expected.symmetric_difference(members))
    if different:
        raise GtexEqtlError(f"GTEx v8 member mismatch ({len(different)} files): {examples(different)}")
    return members


def _table(archive: tarfile.TarFile, member: tarfile.TarInfo, columns: list[str]) -> pl.DataFrame:
    handle = archive.extractfile(member)
    if handle is None:
        raise GtexEqtlError(f"Unreadable GTEx member {member.name}")
    with handle, gzip.GzipFile(fileobj=handle) as data:
        frame = pl.read_csv(data.read(), separator="\t", infer_schema=False, columns=columns, quote_char=None)
    if frame.is_empty() or any(frame.null_count().row(0)):
        raise GtexEqtlError(f"Empty table or missing value in {member.name}")
    return frame


def _tested_genes(raw: pl.DataFrame, tissue: str) -> pl.DataFrame:
    """One tissue's eGenes rows as `gene_id, gene_symbol, tissue, chrom, tss, num_var`."""
    if not raw["strand"].is_in(["+", "-"]).all() or raw["gene_id"].is_duplicated().any():
        raise GtexEqtlError(f"Invalid strand or duplicate gene_id in {tissue}'s eGenes")
    return raw.select(
        "gene_id",
        pl.col("gene_name").alias("gene_symbol"),
        pl.lit(tissue).alias("tissue"),
        pl.col("gene_chr").alias("chrom"),
        pl.when(pl.col("strand") == "+").then("gene_start").otherwise("gene_end").cast(pl.Int64).alias("tss"),
        pl.col("num_var").cast(pl.Int64),
    ).with_columns(_contigs(raw.rename({"gene_chr": "chrom"}), "chrom"))


def _recount(genes: pl.DataFrame, positions: dict[str, pl.Series]) -> pl.DataFrame:
    """Each pair's listed variants within the inclusive window of its TSS, beside the file's `num_var`."""
    counted = []
    for group in genes.partition_by("chrom", maintain_order=True):
        pos = positions.get(group.item(0, "chrom"), pl.Series([], dtype=pl.Int64))
        hi = pos.search_sorted(group["tss"] + GTEX_EQTL_WINDOW, side="right")
        lo = pos.search_sorted(group["tss"] - GTEX_EQTL_WINDOW, side="left")
        counted.append(group.with_columns((hi - lo).cast(pl.Int64).alias("counted")))
    return pl.concat(counted)


def _significant(raw: pl.DataFrame, genes: pl.DataFrame, variants: pl.DataFrame, tissue: str) -> pl.DataFrame:
    """One tissue's significant pairs, each checked to be a pair the tested set says this tissue tested."""
    pairs = _decode(raw, "variant_id").with_columns(
        pl.col("slope", "slope_se", "pval_nominal").cast(pl.Float64)
    )
    placed = (
        pairs.join(variants, on=_KEY, how="semi")
        .join(genes.select("gene_id", "gene_symbol", "tissue", "chrom", "tss"), on=["gene_id", "chrom"])
        .filter((pl.col("start") - pl.col("tss")).abs() <= GTEX_EQTL_WINDOW)
    )
    if placed.height != pairs.height:
        raise GtexEqtlError(
            f"{pairs.height - placed.height} significant pair(s) in {tissue} outside its tested set"
        )
    valid = (
        pl.col("slope").is_finite()
        & pl.col("slope_se").is_finite()
        & (pl.col("slope_se") >= 0)
        & pl.col("pval_nominal").is_between(0, 1)
    )
    if not placed.select(valid.all()).item():
        raise GtexEqtlError(f"Invalid slope, slope_se or nominal p-value in {tissue}")
    if placed.select(*_KEY, "gene_id").is_duplicated().any():
        raise GtexEqtlError(f"Duplicate significant variant-gene pair in {tissue}")
    return placed.select(*_KEY, "gene_id", "gene_symbol", "tissue", "slope", "slope_se", "pval_nominal")


def _project(work: Path, source: Path) -> tuple[dict[str, int], int]:
    """Write the three files into `work`; return their row counts and the number of pairs the recount covered."""
    variants = _tested_variants(source / _MAF)
    variants.write_parquet(work / GTEX_EQTL_TESTED_VARIANTS)
    positions = {
        group.item(0, "chrom"): group["start"].sort()
        for group in variants.select("chrom", "start").partition_by("chrom", maintain_order=True)
    }
    with tarfile.open(source / _ARCHIVE, "r:") as archive:
        members = _members(archive)
        tissues = sorted(GTEX_EQTL_TISSUES)
        genes = {t: _tested_genes(_table(archive, members[t + _GENES], _GENE_COLUMNS), t) for t in tissues}
        recounted = _recount(pl.concat(genes.values()), positions)
        differ = recounted.filter(pl.col("counted") != pl.col("num_var"))
        if not differ.is_empty():
            named = [
                f"{tissue} {gene_id} (num_var {expected}, counted {counted})"
                for tissue, gene_id, expected, counted in differ.select(
                    "tissue", "gene_id", "num_var", "counted"
                ).iter_rows()
            ]
            raise GtexEqtlError(
                f"The tested set does not reproduce GTEx's num_var for {differ.height} of {recounted.height} "
                f"(gene, tissue) pairs: {examples(named)}"
            )
        chunks = []
        for tissue in tissues:
            pairs = _significant(
                _table(archive, members[tissue + _PAIRS], _PAIR_COLUMNS), genes[tissue], variants, tissue
            )
            chunk = work / f"_significant.{tissue}.parquet"
            pairs.write_parquet(chunk)
            chunks.append(chunk)
    tested = recounted.select("gene_id", "tissue", "chrom", "tss").sort("chrom", "tss", "tissue", "gene_id")
    tested.write_parquet(work / GTEX_EQTL_TESTED_GENES)
    # One sorted file, so a lookup by chrom and start prunes row groups, sorted a chromosome at a time rather
    # than as one frame of every significant pair (about 10⁸ rows in the real release).
    by_chrom = []
    for chrom in sorted(positions):
        part = work / f"_significant.chrom.{chrom}.parquet"
        pl.scan_parquet(chunks).filter(pl.col("chrom") == chrom).sort(_SIGNIFICANT_ORDER).sink_parquet(part)
        by_chrom.append(part)
    pl.scan_parquet(by_chrom).sink_parquet(work / GTEX_EQTL_SIGNIFICANT, maintain_order=True)
    for part in [*chunks, *by_chrom]:
        part.unlink()
    counts = {
        name: pl.scan_parquet(work / name).select(pl.len()).collect().item() for name in GTEX_EQTL_FILES
    }
    return counts, recounted.height


def build_snapshot(out_dir: Path, *, source: Path | None = None) -> str:
    """Build from a directory with both pinned inputs, or acquire them from the GTEx Portal."""
    logger.warning("GTEx commercial use is unknown. GTEx v8 is not the most current data.")
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir.parent) as tmp:
        work = Path(tmp)
        digests: dict[str, str | None] = {}
        for name, url in _URLS.items():
            if source is None:
                item = stream_to_file(
                    work / name, url, error_cls=GtexEqtlUnavailable, retired=GtexEqtlRetired, what=name
                )
                digests[name] = "sha256:" + item.sha256
            else:
                digests[name] = sha256_file(source / name)
        try:
            counts, pairs_checked = _project(work, source or work)
        except (
            tarfile.TarError,
            EOFError,
            zlib.error,
            gzip.BadGzipFile,
            pl.exceptions.PolarsError,
            UnicodeError,
        ) as exc:
            raise GtexEqtlError(f"Cannot read GTEx v8: {exc}") from exc
        for name in _URLS:
            if source is None:
                (work / name).unlink()
        now = datetime.now(UTC)
        terms = GTEX_EQTL_TERMS
        attribution = terms.attribution or ""
        if source is None:
            attribution = attribution.replace("MM/DD/YY", now.strftime("%m/%d/%y"))
        notice = work / SNAPSHOT_LICENSE_FILENAME
        atomic_write_text(notice, terms.license_file_text(attribution=attribution))
        label = "gtex_v8"
        # `tested_set_check` and `tested_pairs_checked` ride along untyped: no reader branches on them.
        release = SnapshotRelease.model_validate(
            {
                "dataset": label,
                "source_release": "v8",
                "genome_build": "GRCh38",
                "built_at": now.isoformat(),
                "builder_version": version("just-dna-enricher"),
                "source_url": {name: url if source is None else None for name, url in _URLS.items()},
                "source_sha256": digests,
                "license": terms.license,
                "license_sha256": sha256_file(notice),
                "row_counts": counts,
                "tested_set_check": TESTED_SET_CHECK,
                "tested_pairs_checked": pairs_checked,
            }
        )
        data = out_dir / SNAPSHOT_DATA_DIRNAME
        with spec_lock(out_dir, error=GtexEqtlError):
            snapshot = begin_snapshot_write(out_dir)
            data.mkdir(exist_ok=True)
            for name in GTEX_EQTL_FILES:
                (work / name).replace(data / name)
            notice.replace(out_dir / notice.name)
            snapshot.commit(release)
    return label
