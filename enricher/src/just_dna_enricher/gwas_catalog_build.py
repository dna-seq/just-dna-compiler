"""Build the `gwas_catalog` lane from one dated EBI release folder (RM607, PROPOSAL_0_14_PT2 § 1).

**Three inputs, all from one folder** (`https://ftp.ebi.ac.uk/pub/databases/gwas/releases/YYYY/MM/DD/`):
`experimental/parquet/associations.parquet` (the rows, and the only file carrying `association_id`, the
key `gwas_effects.csv` merges on), `gwas-catalog-ancestry.tsv` (each study's ancestry) and
`experimental/parquet/genomic-contexts.parquet` (whether a variant lies inside a gene or beside one).
Files of two releases are never mixed: an ancestry TSV a release newer than the associations would
label old rows with new studies' groups.

**The newest release that has the parquet folder, not the newest release.** Probed over HTTPS on
2026-12-24: `2026/12/08/` holds the TSVs and no `experimental/`; `2026/11/19/` holds both parquet files
and the ancestry TSV. The experimental export has no published schedule, so the builder walks the
listings newest first and takes the first folder holding all three inputs, and `--release` pins one.
A folder whose `experimental/parquet/` answers 404 is skipped; any other failure to read a listing
refuses the build, because "could not ask" about a newer release is not "it has no parquet".

**No file states its release.** The label is the folder's date, carried into `release.json` as
`source_release` and `dataset` (`gwas_catalog_<date>`), with each input's URL and digest.

**Nor its terms.** EBI ships no licence file and names no licence, so the snapshot writes `LICENSE.txt`
from `GWAS_CATALOG_TERMS` (notice, attribution, URL; `SourceTerms.license_file_text`, as the GTEx
builder does) and pins it in `release.json`'s `license_sha256`.

**What the build reads, and what it keeps** (the column names are `gwas_catalog`'s):

* associations: every association, one row per `_links.snp` entry, the reader's `ASSOCIATION_COLUMNS`
  verbatim, plus `linked_rsid` (that link's rsID lower-cased, null for a bare position, and one null
  row for an association with no link at all) and `groups`. The
  Float32 `or_per_copy_num` is read through its shortest decimal before it is widened, because a
  straight cast publishes `0.4300000071525574` for a curated `0.43` (`GWAS_CATALOG_BULK.md` § 3).
* ancestry: `BROAD ANCESTRAL CATEGORY` split on commas outside parentheses
  (`Other (Australia, New Zealand)` is one group), unioned over every stage of a study.
* contexts: Ensembl's rows only, reduced to `rs_id`, `gene` (the source's `gene.gene_name`),
  `is_intergenic`, `is_closest_gene`. NCBI's mapping of the same variants is a second opinion this lane
  does not carry; one reading per row is what `--gene` needs.
"""

import logging
import re
from datetime import date
from importlib.metadata import version
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

import httpx
import polars as pl
from just_dna_format.integrity import sha256_file
from just_dna_format.layout import atomic_write_text
from just_dna_format.normalize import now_utc_iso
from just_dna_format.snapshot import (
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    SnapshotRelease,
    begin_snapshot_write,
)
from tenacity import retry

from just_dna_enricher.gwas_catalog import (
    ANCESTRAL_GROUPS_COLUMN,
    ASSOCIATION_COLUMNS,
    ASSOCIATIONS_SCHEMA,
    CONTEXT_COLUMNS,
    GWAS_CATALOG_LANE,
    LINKED_RSID_COLUMN,
)
from just_dna_enricher.licensing import GWAS_CATALOG_TERMS
from just_dna_enricher.locations import GWAS_CATALOG_ASSOCIATIONS_FILE, GWAS_CATALOG_CONTEXTS_FILE
from just_dna_enricher.net import (
    EndpointRetired,
    StreamedFile,
    _jittered_backoff,
    _log_give_up,
    _log_retry,
    attempt_floor,
    raise_if_retired,
    release_dataset,
    retry_if_transient,
    stream_to_file,
)

#: Release discovery reports each folder it passes over, at INFO.
logger = logging.getLogger(__name__)

#: Where EBI keeps every dated release, `YYYY/MM/DD/` below it.
GWAS_CATALOG_RELEASES_URL: str = "https://ftp.ebi.ac.uk/pub/databases/gwas/releases"

_PARQUET_DIR = PurePosixPath("experimental/parquet")
_ASSOCIATIONS = _PARQUET_DIR / GWAS_CATALOG_ASSOCIATIONS_FILE
_CONTEXTS = _PARQUET_DIR / GWAS_CATALOG_CONTEXTS_FILE
_ANCESTRY = PurePosixPath("gwas-catalog-ancestry.tsv")
#: The three inputs, relative to a release folder. A release missing any one of them is not a build.
_INPUTS: tuple[PurePosixPath, ...] = (_ASSOCIATIONS, _ANCESTRY, _CONTEXTS)

_ACCESSION = "STUDY ACCESSION"
_CATEGORY = "BROAD ANCESTRAL CATEGORY"
#: The source's own mapping the lane keeps (`source` in `genomic-contexts.parquet`).
_CONTEXT_SOURCE = "Ensembl"
#: An entry of an Apache index page: `<a href="19/">`. Parent and absolute links are never entries.
_HREF = re.compile(r'href="([^"?#/][^"?#]*)"')
_RSID_LINK = r"/single-nucleotide-polymorphisms/(rs[0-9]+)$"
_DATE_PART = re.compile(r"^[0-9]+/$")


class GwasCatalogBuildError(RuntimeError):
    """A release cannot be found, fetched or read, so no snapshot was written."""


class GwasCatalogRetired(GwasCatalogBuildError, EndpointRetired):
    """EBI answered 410 Gone for a release path: the export moved."""


@retry(
    before_sleep=_log_retry,
    retry_error_callback=_log_give_up,
    stop=attempt_floor(3),
    wait=_jittered_backoff(base=0.5, cap=8.0),
    retry=retry_if_transient(),
    reraise=True,
)
def _get_listing(url: str) -> httpx.Response:
    """The retried half: transport, 5xx and 429 are asked again; a 404 or 410 is final."""
    response = httpx.get(url, timeout=60.0, follow_redirects=True)
    response.raise_for_status()
    return response


def _listing(url: str) -> list[str] | None:
    """The entries of one index page, or `None` when the folder does not exist (404).

    Every other failure is the build's own error, translated outside the retry: a 410 is
    `GwasCatalogRetired`, any other status or an exhausted transport failure `GwasCatalogBuildError`.
    """
    try:
        response = _get_listing(url)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            return None
        raise_if_retired(exc, GwasCatalogRetired, "The GWAS Catalog FTP")
        raise GwasCatalogBuildError(
            f"GWAS Catalog listing {url} answered {exc.response.status_code}"
        ) from exc
    except httpx.HTTPError as exc:
        raise GwasCatalogBuildError(f"GWAS Catalog listing {url} could not be read: {exc}") from exc
    return sorted(set(_HREF.findall(response.text)))


def _folder(release: str) -> str:
    return f"{GWAS_CATALOG_RELEASES_URL}/{release.replace('-', '/')}"


def _holds_every_input(release: str) -> bool:
    """Whether the release folder lists all three inputs. Asked of the listings before any download."""
    root = _listing(f"{_folder(release)}/")
    if root is None or _ANCESTRY.name not in root:
        return False
    parquet = _listing(f"{_folder(release)}/{_PARQUET_DIR}/")
    return parquet is not None and {_ASSOCIATIONS.name, _CONTEXTS.name} <= set(parquet)


def _dated_entries(url: str) -> list[str]:
    entries = _listing(url)
    return sorted((e.rstrip("/") for e in entries or () if _DATE_PART.match(e)), reverse=True)


def discover_release() -> str:
    """The newest release whose folder holds all three inputs, as `YYYY-MM-DD`.

    Walks `releases/` newest first. The only request that reads a moving answer; the build then
    fetches from the dated folder it names (`@current-discovers-a-version-a-directory-pins`).
    """
    for year in _dated_entries(f"{GWAS_CATALOG_RELEASES_URL}/"):
        for month in _dated_entries(f"{GWAS_CATALOG_RELEASES_URL}/{year}/"):
            for day in _dated_entries(f"{GWAS_CATALOG_RELEASES_URL}/{year}/{month}/"):
                release = f"{year}-{month}-{day}"
                if _holds_every_input(release):
                    return release
                logger.info(
                    "GWAS Catalog release %s has no experimental parquet folder; trying older", release
                )
    raise GwasCatalogBuildError(
        f"No release under {GWAS_CATALOG_RELEASES_URL} holds {', '.join(map(str, _INPUTS))} in one folder"
    )


def download_gwas_catalog_file(dest: Path, url: str) -> StreamedFile:
    """One input, streamed through `.part`, retried on transport, translated (`net.stream_to_file`)."""
    return stream_to_file(
        dest,
        url,
        error_cls=GwasCatalogBuildError,
        retired=GwasCatalogRetired,
        what=f"GWAS Catalog {PurePosixPath(url).name}",
        remedy="Pass --source <release folder> with the local YYYY/MM/DD directory holding all three inputs.",
        timeout=300.0,
    )


def _canonical_release(label: str) -> str:
    try:
        canonical = date.fromisoformat(label).isoformat()
    except ValueError as exc:
        raise GwasCatalogBuildError(f"Expected a YYYY-MM-DD release, got {label!r}") from exc
    if canonical != label:
        raise GwasCatalogBuildError(f"Expected a YYYY-MM-DD release, got {label!r}")
    return label


def _local_release(source: Path, pin: str | None) -> str:
    """A local release folder's date, read off its last three path parts (`…/2026/11/19`)."""
    if not source.is_dir():
        raise GwasCatalogBuildError(f"--source must be a release folder (YYYY/MM/DD), not {source}")
    try:
        label = _canonical_release("-".join(source.parts[-3:]))
    except GwasCatalogBuildError as exc:
        raise GwasCatalogBuildError(f"--source {source} does not end in a YYYY/MM/DD release folder") from exc
    if pin is not None and _canonical_release(pin) != label:
        raise GwasCatalogBuildError(f"--source {source} is release {label}, not the pinned {pin}")
    for path in _INPUTS:
        if not (source / path).is_file():
            raise GwasCatalogBuildError(
                f"--source {source} lacks {path}; a release without it is not a build"
            )
    return label


def _ancestral_groups(cell: str) -> list[str]:
    """One `BROAD ANCESTRAL CATEGORY` cell's groups: commas inside parentheses belong to the group."""
    depth = start = 0
    groups: list[str] = []
    for i, char in enumerate(cell):
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(depth - 1, 0)
        elif char == "," and depth == 0:
            groups.append(cell[start:i].strip())
            start = i + 1
    groups.append(cell[start:].strip())
    return [group for group in groups if group]


def _ancestry(path: Path) -> pl.LazyFrame:
    table = pl.read_csv(
        path, separator="\t", quote_char=None, infer_schema=False, columns=[_ACCESSION, _CATEGORY]
    )
    if not table.height:
        raise GwasCatalogBuildError(f"{path.name} holds no study")
    cells = table.get_column(_CATEGORY).drop_nulls().unique().to_list()
    split = {cell: _ancestral_groups(cell) for cell in cells}
    return (
        table.lazy()
        .with_columns(pl.col(_CATEGORY).replace_strict(split, default=None, return_dtype=pl.List(pl.String)))
        # `empty_as_null`: a cell mapping to no group explodes to a null row, which the filter drops (S280).
        .explode(_CATEGORY, empty_as_null=True)
        .filter(pl.col(_CATEGORY).is_not_null())
        .group_by(_ACCESSION)
        .agg(pl.col(_CATEGORY).unique().sort().alias(ANCESTRAL_GROUPS_COLUMN))
    )


def _associations(path: Path, ancestry: pl.LazyFrame, staged: Path) -> int:
    frame = pl.scan_parquet(path)
    schema = frame.collect_schema()
    missing = [column for column in (*ASSOCIATION_COLUMNS, "_links") if column not in schema]
    if missing:
        raise GwasCatalogBuildError(f"{path.name} lacks {', '.join(missing)}")
    links = schema["_links"]
    snp = {f.name: f.dtype for f in links.fields}.get("snp") if isinstance(links, pl.Struct) else None
    if not isinstance(snp, pl.List):
        raise GwasCatalogBuildError(
            f"{path.name}: `_links.snp` is {snp}, not the list of links the export carries"
        )
    if schema["or_per_copy_num"] == pl.Float32:
        # Float32 → its shortest decimal → Float64: the curated `0.43`, never `0.4300000071525574`.
        frame = frame.with_columns(pl.col("or_per_copy_num").cast(pl.String).cast(pl.Float64))
    # One entry per SNP link, kept: a bare-position link is a null rsID and still one of the
    # association's SNPs (a drafter counts it), so nulls are neither dropped nor deduplicated.
    linked = (
        pl.col("_links")
        .struct.field("snp")
        .list.eval(pl.element().struct.field("href").str.extract(_RSID_LINK, 1).str.to_lowercase())
        .alias(LINKED_RSID_COLUMN)
    )
    (
        frame.with_columns(linked)
        # `empty_as_null`: an association with no link at all is still one row, its rsID null.
        .explode(LINKED_RSID_COLUMN, empty_as_null=True, keep_nulls=True)
        .join(ancestry, left_on="accession_id", right_on=_ACCESSION, how="left")
        .select(ASSOCIATIONS_SCHEMA)
        .sort(["association_id", LINKED_RSID_COLUMN], nulls_last=True)
        .sink_parquet(staged)
    )
    count = int(pl.scan_parquet(staged).select(pl.len()).collect().item())
    if not count:
        raise GwasCatalogBuildError(f"{path.name} holds no association")
    return count


def _contexts(path: Path, staged: Path) -> int:
    frame = pl.scan_parquet(path)
    schema = frame.collect_schema()
    missing = [c for c in ("rs_id", "source", "is_intergenic", "is_closest_gene", "gene") if c not in schema]
    gene = schema.get("gene")
    if missing or not (isinstance(gene, pl.Struct) and "gene_name" in {f.name for f in gene.fields}):
        raise GwasCatalogBuildError(f"{path.name} lacks {', '.join(missing) or 'gene.gene_name'}")
    rs_id = pl.col("rs_id").str.strip_chars()
    (
        frame.filter(pl.col("source") == _CONTEXT_SOURCE)
        .select(
            pl.when(rs_id.str.contains(r"(?i)^rs[0-9]+$"))
            .then(rs_id.str.to_lowercase())
            .otherwise(rs_id)
            .alias("rs_id"),
            pl.col("gene").struct.field("gene_name").alias("gene"),
            pl.col("is_intergenic"),
            pl.col("is_closest_gene"),
        )
        .select(CONTEXT_COLUMNS)
        .sort(list(CONTEXT_COLUMNS), nulls_last=True)
        .sink_parquet(staged)
    )
    return int(pl.scan_parquet(staged).select(pl.len()).collect().item())


def build_snapshot(out_dir: Path, *, source: Path | None = None, pin: str | None = None) -> str:
    """Build the lane into `out_dir` and return its label, `gwas_catalog_<release>`.

    `source` is a local release folder (`…/YYYY/MM/DD/` holding the three inputs at their published
    paths), or that folder's `gwas-catalog-ancestry.tsv` (what `cache rebuild --source`, which takes a
    file, passes), and reaches no network. Without it the release is `pin`, checked against the folder's
    listing, or else `discover_release()`; the file set is settled from the listings before the first
    download, and each download is staged through `.part`. The live snapshot is withdrawn only once all
    three inputs are read, so a failed build leaves the previous one whole.
    """
    if source is not None and source.is_file() and source.name == _ANCESTRY.name:
        # `cache rebuild --source` takes a file: the release folder's ancestry TSV names the folder.
        source = source.parent
    if source is not None:
        release = _local_release(source, pin)
    elif pin is not None:
        release = _canonical_release(pin)
        if not _holds_every_input(release):
            raise GwasCatalogBuildError(
                f"GWAS Catalog release {release} does not hold {', '.join(map(str, _INPUTS))} in one folder"
            )
    else:
        release = discover_release()
    dataset = release_dataset(GWAS_CATALOG_LANE, release)
    out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out_dir, prefix=".gwas-catalog-") as temp:
        scratch = Path(temp)
        folder = source if source is not None else scratch / "release"
        urls: dict[str, str | None] = {}
        digests: dict[str, str | None] = {}
        for path in _INPUTS:
            local = folder / path
            if source is not None:
                digests[path.name] = sha256_file(local)
                continue
            url = f"{_folder(release)}/{path}"
            local.parent.mkdir(parents=True, exist_ok=True)
            digests[path.name] = f"sha256:{download_gwas_catalog_file(local, url).sha256}"
            urls[path.name] = url
        staged = {
            name: scratch / f"{name}.building"
            for name in (GWAS_CATALOG_ASSOCIATIONS_FILE, GWAS_CATALOG_CONTEXTS_FILE)
        }
        try:
            counts = {
                GWAS_CATALOG_ASSOCIATIONS_FILE: _associations(
                    folder / _ASSOCIATIONS,
                    _ancestry(folder / _ANCESTRY),
                    staged[GWAS_CATALOG_ASSOCIATIONS_FILE],
                ),
                GWAS_CATALOG_CONTEXTS_FILE: _contexts(folder / _CONTEXTS, staged[GWAS_CATALOG_CONTEXTS_FILE]),
            }
        except pl.exceptions.PolarsError as exc:
            raise GwasCatalogBuildError(f"Cannot read GWAS Catalog release {release}: {exc}") from exc
        # EBI ships no licence file, so the terms the lane is built under travel as one (the pm's upload
        # condition, 2026-12-24): staged with the data and placed inside the same commit.
        notice = scratch / SNAPSHOT_LICENSE_FILENAME
        atomic_write_text(notice, GWAS_CATALOG_TERMS.license_file_text())
        license_sha256 = sha256_file(notice)
        snapshot = begin_snapshot_write(out_dir)
        data = out_dir / SNAPSHOT_DATA_DIRNAME
        data.mkdir(parents=True, exist_ok=True)
        for name, built in staged.items():
            built.replace(data / name)
        notice.replace(out_dir / SNAPSHOT_LICENSE_FILENAME)
        snapshot.commit(
            SnapshotRelease(
                dataset=dataset,
                source_release=release,
                source_url=urls or None,
                source_sha256=digests,
                # The snapshot's total, as `SnapshotRelease` documents it; the per-file counts beside it.
                row_count=sum(counts.values()),
                row_counts=counts,
                built_at=now_utc_iso(),
                builder_version=version("just-dna-enricher"),
                license=GWAS_CATALOG_TERMS.license,
                license_sha256=license_sha256,
            )
        )
    return dataset
