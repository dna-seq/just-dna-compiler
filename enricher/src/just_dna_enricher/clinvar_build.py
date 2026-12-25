"""ClinVar reference-snapshot builder — the ``[dev]`` half of the ClinVar link.

Turns the NCBI ClinVar GRCh38 VCF (`clinvar.vcf.gz`, ~200 MB gz, 4.4M records) into a
schema-shaped, per-chromosome parquet snapshot the resolver reads (`clinvar/data/*.parquet`) — the
same on-disk layout as the Ensembl snapshot, so one DuckDB view shape serves both. One row per ALT
allele; `clin_sig` is normalized into `vocab.VALID_CLIN_SIG` while `clin_sig_raw` keeps the verbatim
`CLNSIG` (lossless, auditable) — the fold itself lives in `clin_sig.py` since 0.7, because a second
source reporting a significance must reach the same map rather than grow its own. A `release.json`
beside the parquet records the provenance
(`clinvar_file_date`, `source_url`, `source_sha256`, `record_count`, ...) that will feed
`GenePanelSpec.reference`/`reference_sha256` when RM4 lands.

Builder-only (`just-dna-enricher[dev]`): `polars` is a guarded import — the runtime resolver path
(`clinvar.lookup_loci`, `duckdb`) never needs it, keeping the core install polars-free (Goal 2). The
VCF-parsing idioms (`_parse_info`, `_genes`, `_norm_chrom`, the `RS=`→`rs{n}` rule, the ACGT/length
filter) are the ones proven in just-dna-lite's `v1_port.clinvar`, generalized here to keep *every*
record (this is a resolution reference, not a pathogenic gene panel).
"""

import gzip
import hashlib
import logging
import re
import zlib
from array import array
from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING
from xml.etree import ElementTree as ET

import httpx
from just_dna_format.normalize import now_utc_iso
from just_dna_format.snapshot import (
    SnapshotRelease,
    SnapshotWrite,
    begin_block_write,
    begin_snapshot_write,
    clinvar_release_label,
)
from just_dna_format.spec import extract_pmids
from tenacity import retry

from just_dna_enricher.clin_sig import normalize_clin_sig
from just_dna_enricher.locations import CITATIONS_DIRNAME
from just_dna_enricher.net import (
    EndpointRetired,
    _jittered_backoff,
    _log_give_up,
    _log_retry,
    attempt_floor,
    retry_if_transient,
    stream_to_file,
)

try:  # the one guarded optional import (CLAUDE.md): polars is builder-only ([dev] extra)
    import polars as pl
except ImportError:  # pragma: no cover - exercised only where the [dev] extra is absent
    if not TYPE_CHECKING:
        pl = None

logger = logging.getLogger(__name__)

DEFAULT_CLINVAR_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/vcf_GRCh38/clinvar.vcf.gz"
#: ClinVar publishes its literature links separately from the VCF: one row per
#: (VariationID, citation source, citation id). Ingested as its own artifact beside the snapshot
#: rather than folded into it, so an existing snapshot stays byte-identical and keeps its digest.
DEFAULT_CITATIONS_URL = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/var_citations.txt"

#: ClinVar's whole VCV XML release, read for the `assertion_method` column (RM495). It is an input of
#: the citations build, never part of the published snapshot: the publisher's allowlist leaves it out.
VCV_XML_FILENAME = "ClinVarVCVRelease_00-latest.xml.gz"
#: Where `download_vcv_xml` fetches it: ClinVar's current release, about 6.1 GB gzipped.
DEFAULT_VCV_XML_URL = f"https://ftp.ncbi.nlm.nih.gov/pub/clinvar/xml/{VCV_XML_FILENAME}"

# Longest ref/alt allele kept. SNVs and short indels (in VCF anchor-base form, which is still ACGT)
# are what a consumer's small-variant VCF can carry and match; ClinVar's multi-kb structural variants
# would never match a genotype call and only bloat the snapshot. Matches v1_port.clinvar.
MAX_ALLELE_LEN = 50

_ACGT_RE = re.compile(r"^[ACGT]+$")
_VALID_CHROMS = frozenset([str(i) for i in range(1, 23)] + ["X", "Y", "MT"])
# Sort order for chromosome parquet file emission (deterministic, karyotype order).
_CHROM_ORDER = [str(i) for i in range(1, 23)] + ["X", "Y", "MT"]


def chrom_parquet_name(chrom: str) -> str:
    """The snapshot's filename for one chromosome — `clinvar-chrMT.parquet` and its 24 siblings.

    A function rather than an f-string at the write site, because since RM171 there is a **second**
    reader: the derived MITOMAP-miss lane opens the chrMT parquet by name, and a naming convention
    two modules spell independently is one rename away from a lane that silently finds nothing.
    """
    return f"clinvar-chr{chrom}.parquet"


def _empty_schema() -> dict[str, type[pl.DataType]]:
    """The parquet schema (column order + dtypes) — fixed so a rebuild is byte-identical (Principle
    7). The resolver link reads only chrom/start/ref/alt; the rest is annotation the parquet carries
    for RM4 (never enters resolution.csv — orthogonal axes, P5). Built lazily so importing this
    module without the `[dev]` polars extra doesn't fail — only building needs it."""
    return {
        "chrom": pl.Utf8,
        "start": pl.Int64,
        "ref": pl.Utf8,
        "alt": pl.Utf8,
        "rsid": pl.Utf8,
        "variation_id": pl.Utf8,
        "allele_id": pl.Utf8,
        "gene": pl.Utf8,
        "genes": pl.Utf8,
        "clin_sig": pl.Utf8,
        "clin_sig_raw": pl.Utf8,
        "review_status": pl.Utf8,
        "review_stars": pl.Int64,
        "condition": pl.Utf8,
        "molecular_consequence": pl.Utf8,
        "variant_type": pl.Utf8,
        "origin": pl.Utf8,
    }


# ClinVar review status → gold-star rating (the ClinVar star system).
_REVIEW_STARS: dict[str, int] = {
    "practice_guideline": 4,
    "reviewed_by_expert_panel": 3,
    "criteria_provided,_multiple_submitters,_no_conflicts": 2,
    "criteria_provided,_single_submitter": 1,
    "criteria_provided,_conflicting_classifications": 1,
    "criteria_provided,_conflicting_interpretations": 1,
    "no_assertion_criteria_provided": 0,
    "no_classification_provided": 0,
    "no_classifications_from_unflagged_records": 0,
    "no_assertion_provided": 0,
}


def review_stars(revstat: str | None) -> int | None:
    """One CLNREVSTAT wording → ClinVar's 0-to-4 gold-star rating, or `None` for no wording at all.

    **Public since 0.6 (RM25), and tri-state since 0.6.** It is the one place this workspace holds
    ClinVar's review-status convention — Principle 2 keeps it out of the schema tier entirely, which
    is why `ClinicalAssertionRow` stores the rating as a column instead of deriving it from the prose
    beside it — so a second reader of that convention must reach this function rather than grow a copy.

    `None` and `0` are different answers and the distinction is the whole point of the table this now
    feeds: `0` is the *rating* ClinVar gives a submission with no assertion criteria, while `None`
    means the record states no review status for anything to be rated. An **unrecognized** wording is
    also `None`, not `0` — a wording this release does not model is an unknown, and answering `0` would
    record a definite rating where none was read. Withhold rather than guess, as everywhere else.
    """
    text = (revstat or "").strip()
    if not text:
        return None
    return _REVIEW_STARS.get(text)


# ── VCF parsing (idioms leeched from just-dna-lite v1_port.clinvar, kept for all records) ───────


def _parse_info(info: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for field_ in info.split(";"):
        if "=" in field_:
            key, _, value = field_.partition("=")
            out[key] = value
    return out


def _genes(geneinfo: str | None) -> list[str]:
    """GENEINFO is ``SYMBOL:id|SYMBOL2:id2`` — return the bare symbols in order."""
    if not geneinfo:
        return []
    return [pair.split(":", 1)[0] for pair in geneinfo.split("|") if pair]


def _norm_chrom(raw: str) -> str | None:
    c = raw.removeprefix("chr")
    if c in ("M", "MT", "chrM"):
        c = "MT"
    return c if c in _VALID_CHROMS else None


def _molecular_consequence(mc: str | None) -> str | None:
    """MC is ``SO:id|consequence`` entries, comma-separated — return the first consequence label."""
    if not mc:
        return None
    first = mc.split(",", 1)[0]
    return first.split("|", 1)[1] if "|" in first else None


def _condition(clndn: str | None) -> str | None:
    """CLNDN preferred disease name; ClinVar underscore-encodes spaces."""
    if not clndn:
        return None
    return clndn.replace("_", " ").strip() or None


#: The header line ClinVar states its release date on. Public because two readers now need it and
#: they read different *media*: this module reads a downloaded file, and `currency` reads the first
#: few kilobytes of the same file over the wire without downloading 200 MB. A second spelling of the
#: convention would let the builder's label and the currency check's label drift apart silently — the
#: same argument `clinvar_dataset_label` makes for being one function called from both sides.
FILE_DATE_HEADER = "##fileDate="


def file_date_from_header(header: str) -> str | None:
    """The ``##fileDate=YYYY-MM-DD`` value from VCF header text, or `None` when it states none.

    Takes text rather than a path so a caller holding a decompressed *prefix* of the file can ask the
    same question as one holding the whole thing. Stops at the first data line, so handing it an
    entire VCF costs nothing beyond the header.
    """
    for line in header.splitlines():
        if not line.startswith("#"):
            break
        if line.startswith(FILE_DATE_HEADER):
            return line.split("=", 1)[1].strip() or None
    return None


def _read_file_date(vcf_path: Path) -> str | None:
    """The ClinVar release date from a downloaded VCF, through the shared header reader above."""
    header: list[str] = []
    with gzip.open(vcf_path, "rt") as handle:
        for line in handle:
            if not line.startswith("#"):
                break
            header.append(line)
    return file_date_from_header("".join(header))


def _iter_records(vcf_path: Path) -> Iterator[tuple[str, str, str, str, str, str]]:
    """Yield (chrom, pos, id, ref, alt_field, info) for every data line."""
    with gzip.open(vcf_path, "rt") as handle:
        for line in handle:
            if line.startswith("#"):
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) >= 8:
                yield cols[0], cols[1], cols[2], cols[3], cols[4], cols[7]


def _builder_version() -> str:
    try:
        return version("just-dna-enricher")
    except PackageNotFoundError:  # pragma: no cover - only if run from an uninstalled tree
        return "0+unknown"


# ── public API ──────────────────────────────────────────────────────────────────────────────────


class ClinVarBuildError(RuntimeError):
    """A ClinVar artifact could not be built from the file given."""


class ClinVarUnavailable(ClinVarBuildError):
    """A ClinVar download did not answer — the fetch failed, not the file.

    A **subclass**, so a caller catching `ClinVarBuildError` catches this too and one that wants to
    tell *the source was unreachable* from *the bytes were unreadable* can ask for it by name. That
    split is why it is not a flat sibling (`@client-exception-contract`): retrying is the right
    response to one and pointless for the other.
    """


class ClinVarRetired(ClinVarUnavailable, EndpointRetired):
    """The source answered HTTP 410: it retired a ClinVar release file (RM361, audit round 2).

    Its lane's `ClinVarUnavailable`, so every handler still catches it; marked `EndpointRetired`, so
    the reason is `retired` and the message says the file moved and to upgrade, never that the
    host was down.
    """


@dataclass
class BuildResult:
    """Outcome of a snapshot build (paths + provenance + skip stats)."""

    out_dir: Path
    parquet_files: list[Path]
    record_count: int
    clinvar_file_date: str | None
    #: `None` when the source file could not be hashed — an unknown digest, never a missing one.
    source_sha256: str | None
    chromosomes: list[str] = field(default_factory=list)
    skipped_non_acgt: int = 0
    skipped_too_long: int = 0
    skipped_bad_chrom: int = 0


def download_clinvar_vcf(dest: Path, url: str = DEFAULT_CLINVAR_URL) -> Path:
    """Stream the NCBI ClinVar VCF to ``dest`` (atomic ``.part`` rename), returning the path.

    Provisioning-only — the resolver never calls this; it reads a prebuilt cache.

    **This is the download RM187 was filed for.** It raised `httpx`'s own exception while
    `caches._rebuild_clinvar` catches `ClinVarBuildError`, so when NCBI closed the connection
    180,927,542 bytes into a 193,427,450-byte body on 2026-09-03 the lane could not report
    `built=False` — and the traceback escaped `rebuild_lane` too, which in a full `cache rebuild`
    takes every later lane with it. It also had no retry, on the largest single request this tier
    makes. Both are `net.stream_to_file`'s job now.
    """
    return stream_to_file(
        dest,
        url,
        error_cls=ClinVarUnavailable,
        retired=ClinVarRetired,
        what="the ClinVar VCF",
        remedy="Pass --source clinvar=<vcf> to build from a copy you already hold.",
    ).path


def download_var_citations(dest: Path, url: str = DEFAULT_CITATIONS_URL) -> tuple[Path, str]:
    """Stream ClinVar's `var_citations.txt` to `dest`, the same way the VCF is fetched.

    A *separate* download because ClinVar publishes it separately — the VCF carries no PMIDs. That
    absence is why a drafted gene panel could not compile: `studies.csv` is mandatory ("grounding
    evidence is mandatory") and the provider had nothing to ground rows with.

    Returns `(path, sha256)`. The hash was already being computed and then only logged; now that the
    citations table is *published* with the snapshot, its provenance has to be recordable — otherwise
    the artifact carries two ClinVar releases and `release.json` describes one of them.
    """
    streamed = stream_to_file(
        dest,
        url,
        error_cls=ClinVarUnavailable,
        retired=ClinVarRetired,
        what="the ClinVar citations table",
    )
    return streamed.path, streamed.sha256


#: A release in either directory: the weekly file is named for its day (`ClinVarVCVRelease_2026-1220`), the
#: monthly one for its month only (`ClinVarVCVRelease_2026-12`, probed 2026-12-25). A monthly file is dated
#: the first of its month: its XML's own `ReleaseDate` falls at the turn of the month (2026-11-29 for
#: `2026-12`, uploaded 2026-12-03), so a weekly file later in the month is newer and one on the first ties.
_VCV_LINK = re.compile(r"""href=["'](ClinVarVCVRelease_([0-9]{4})-([0-9]{2})([0-9]{2})?\.xml\.gz)["']""")


@retry(
    before_sleep=_log_retry,
    retry_error_callback=_log_give_up,
    stop=attempt_floor(3),
    wait=_jittered_backoff(base=0.5, cap=8.0),
    retry=retry_if_transient(),
    reraise=True,
)
def _vcv_listing(url: str) -> str:
    response = httpx.get(url, timeout=60.0, follow_redirects=True)
    response.raise_for_status()
    return response.text


def _rebuild_vcv_source() -> tuple[str, str]:
    """The newest dated link and any fallback notice. Only the XML can attest its release date."""
    monthly = DEFAULT_VCV_XML_URL.removesuffix(VCV_XML_FILENAME)
    newest: date | None = None
    selected = DEFAULT_VCV_XML_URL
    for directory in (monthly, monthly + "weekly_release/"):
        try:
            listing = _vcv_listing(directory)
        except httpx.HTTPError as exc:
            return DEFAULT_VCV_XML_URL, (
                f"could not read {directory} ({exc}), falling back to the monthly VCV XML"
            )
        found = False
        for name, year, month, day in _VCV_LINK.findall(listing):
            try:
                released = date(int(year), int(month), int(day or 1))
            except ValueError:
                continue
            found = True
            # Monthly comes first, so the established monthly source wins a same-day tie.
            if newest is None or released > newest:
                newest, selected = released, directory + name
        if not found:
            return DEFAULT_VCV_XML_URL, (
                f"no dated VCV release in {directory}, falling back to the monthly VCV XML"
            )
    return selected, ""


def download_vcv_xml(dest: Path, url: str = DEFAULT_VCV_XML_URL) -> tuple[Path, str]:
    """Stream the VCV release and keep the digest of the compressed bytes for release.json."""
    streamed = stream_to_file(
        dest, url, error_cls=ClinVarUnavailable, retired=ClinVarRetired, what="the ClinVar VCV XML"
    )
    return streamed.path, streamed.sha256


# Two presence bits encode whether either count is positive. Zero is an unanswered pair.
_ROLE_BY_BITS = {1: "only", 2: "never", 3: "partly"}
#: The lane-local closed vocabulary of `citations.parquet`'s `assertion_method`: every counted occurrence
#: of the PMID in the variation's record is an assertion method (`only`), some are (`partly`), none is
#: (`never`). A pair the XML does not answer is null, never a member.
VALID_CLINVAR_ASSERTION_METHOD: frozenset[str] = frozenset(_ROLE_BY_BITS.values())


@dataclass(frozen=True)
class AssertionMethodRoles:
    """The release and its counted pairs. Each PMID indexes sorted VariationIDs with two role bits."""

    release_date: str | None
    record_count: int
    _by_pmid: dict[str, array[int]]

    def items(self) -> Iterator[tuple[tuple[str, str], str]]:
        """Every counted ((variation_id, pmid), role), grouped by PMID; no pair without an occurrence."""
        for pmid, entries in self._by_pmid.items():
            for entry in entries:
                yield (str(entry >> 2), pmid), _ROLE_BY_BITS[entry & 3]

    def role_for(self, variation_id: str | None, pmid: str) -> str | None:
        """The pair's role, or None when the XML holds no counted occurrence of it (withheld, never `never`)."""
        entries = self._by_pmid.get(pmid)
        if entries is None or not variation_id or not variation_id.isascii() or not variation_id.isdecimal():
            return None
        # The TSV's keys are strings. A differently spelled ID must not acquire this record's answer.
        if len(variation_id) > 1 and variation_id.startswith("0"):
            return None
        number = int(variation_id)
        index = bisect_left(entries, number << 2)
        if index < len(entries) and entries[index] >> 2 == number:
            return _ROLE_BY_BITS[entries[index] & 3]
        return None


def _count_citation(citation: ET.Element, counts: Counter[str]) -> None:
    for child in citation.findall("ID[@Source='PubMed']"):
        counts.update(extract_pmids(child.text or ""))


def read_assertion_method_roles(vcv_xml: Path) -> AssertionMethodRoles:
    """Read one VCV at a time. Decide a direct AttributeSet citation only after all its siblings."""
    by_pmid: defaultdict[str, array[int]] = defaultdict(lambda: array("Q"))
    method: Counter[str] = Counter()
    other: Counter[str] = Counter()
    record_count = 0
    try:
        with gzip.open(vcv_xml, "rb") as handle:
            events = ET.iterparse(handle, events=("start", "end"))
            _, root = next(events)
            release_date = root.get("ReleaseDate")
            ancestors = [root.tag]
            for event, element in events:
                tag = element.tag
                if event == "start":
                    ancestors.append(tag)
                    continue
                ancestors.pop()
                if tag == "Citation" and "VariationArchive" in ancestors and "TraitSet" not in ancestors:
                    if ancestors[-1] != "AttributeSet":
                        _count_citation(element, other)
                elif (
                    tag == "AttributeSet" and "VariationArchive" in ancestors and "TraitSet" not in ancestors
                ):
                    is_method = (
                        "ClinicalAssertion" in ancestors
                        and element.find("Attribute[@Type='AssertionMethod']") is not None
                    )
                    for citation in element.iterfind("Citation"):
                        _count_citation(citation, method if is_method else other)
                elif tag == "ClinicalAssertion":
                    element.clear()
                elif tag == "VariationArchive":
                    variation_id = int(element.attrib["VariationID"])
                    for pmid in method.keys() | other.keys():
                        bits = int(pmid in method) | (int(pmid in other) << 1)
                        by_pmid[pmid].append((variation_id << 2) | bits)
                    record_count += 1
                    method.clear()
                    other.clear()
                    element.clear()
                    root.clear()
    except (ET.ParseError, EOFError, OSError, zlib.error, KeyError, ValueError, OverflowError) as exc:
        raise ClinVarBuildError(f"could not read the ClinVar VCV XML at {vcv_xml}: {exc}") from exc
    if record_count == 0:
        # A file that parses but holds no record is not a release that answered nothing: written null, every
        # pair would read as an XML that was consulted and silent, which is a claim this file cannot make.
        raise ClinVarBuildError(
            f"could not read the ClinVar VCV XML at {vcv_xml}: it parsed, but holds no <VariationArchive> "
            f"record, so it is not a VCV release"
        )

    # VCV records need not arrive in VariationID order. Sorting one paper at a time bounds the
    # temporary Python integers by the broadest paper, rather than the release's millions of pairs.
    for pmid, entries in by_pmid.items():
        if len(entries) > 1:
            by_pmid[pmid] = array("Q", sorted(entries))
    return AssertionMethodRoles(release_date, record_count, by_pmid)


@dataclass(frozen=True)
class CitationsResult:
    """What a citations build produced, and whether the snapshot now says so."""

    row_count: int
    source_sha256: str | None = None
    release_updated: bool = False
    #: Rows ClinVar filed under `PubMed` whose id is not a PMID, dropped rather than stored. Reported
    #: because a silent drop reads as "this is everything ClinVar links", which it is not.
    unusable_citations: int = 0
    assertion_method_counts: dict[str, int] = field(default_factory=dict)


def build_citations(
    citations_txt: Path,
    out_dir: Path,
    *,
    source_url: str | None = None,
    source_sha256: str | None = None,
    vcv_xml: Path | None = None,
    vcv_xml_url: str | None = None,
    vcv_xml_sha256: str | None = None,
) -> CitationsResult:
    """`var_citations.txt` → `out_dir/citations/citations.parquet`, PubMed rows only.

    Written **beside** an existing snapshot rather than into it: the per-chromosome parquet keeps its
    bytes, so adding citations to a cache someone already built does not invalidate it. Only PubMed
    sources are kept — the format's `StudyRow.pmid` is a PMID, and a curated module citing a source
    the schema cannot express would be a row nobody can check.

    Sorted by `(variation_id, pmid)` so a rebuild is byte-identical (Principle 7).

    **The provenance is merged into `release.json`, and that matters now that this table is published
    with the snapshot.** ClinVar publishes `var_citations.txt` on its own cadence, so the records and
    the citations in one snapshot need not come from the same release — an artifact that ships both while
    documenting only the VCF is mixed-vintage and silent about it. The block is merged, never
    overwritten, so the VCF's own provenance survives; a snapshot from a builder that wrote no
    `release.json` gets one with just this block, because partial provenance beats none.

    A URL is recorded only for bytes this run fetched from it: the caller that downloaded names it,
    and a local input leaves it `None`, even when its hash is known (RM522).
    """
    if pl is None:  # pragma: no cover - exercised only where the [dev] extra is absent
        raise ImportError(
            "polars is required to build the ClinVar citations table; install the publisher/dev "
            "surface with `pip install 'just-dna-enricher[dev]'` (or `uv sync --group dev`)."
        )
    frame = pl.scan_csv(
        citations_txt,
        separator="\t",
        has_header=True,
        infer_schema_length=0,
        truncate_ragged_lines=True,
    )
    names = frame.collect_schema().names()
    columns = {name.lstrip("#").strip(): name for name in names}
    variation = columns.get("VariationID")
    source = columns.get("citation_source")
    citation = columns.get("citation_id")
    if not (variation and source and citation):
        raise ClinVarBuildError(
            f"unexpected var_citations.txt columns: {names}. Refusing rather than guessing — "
            f"a silently mis-parsed citations table would ground module rows in the wrong papers."
        )
    published = (
        frame.filter(pl.col(source) == "PubMed")
        .select(
            pl.col(variation).cast(pl.Utf8).alias("variation_id"),
            pl.col(citation).cast(pl.Utf8).alias("pmid"),
        )
        .unique()
        .sort(["variation_id", "pmid"])
        .collect(engine="streaming")
    )
    # ClinVar files a handful of ids under `PubMed` that are not PMIDs — 218 of 3,952,341 rows in the
    # 2026-06-27 file, all nine digits (Variation 12606 cites `168335863`; PubMed is at eight). The
    # grammar is the format's own, not a second opinion restated here, so a future widening of
    # `StudyRow.pmid` reaches this filter too. They are dropped rather than stored, because a citation
    # nothing can key on grounds a module row in a paper nobody can look up — and because a snapshot
    # that carries one turns into an unhandled `ValidationError` in the middle of drafting a panel,
    # which is how this was found (one bad row killed a 297-gene draft).
    kept = published.filter(
        pl.col("pmid").map_elements(lambda v: bool(extract_pmids(v or "")), return_dtype=pl.Boolean)
    )
    unusable = published.height - kept.height
    if unusable:
        logger.warning(
            "Dropped %d citation(s) filed under PubMed whose id is not a PMID (kept %d).",
            unusable,
            kept.height,
        )
    del published
    counts = {"unanswered": kept.height}
    xml_date = None
    xml_digest = None
    if vcv_xml is None:
        kept = kept.with_columns(pl.lit(None, dtype=pl.String).alias("assertion_method"))
    else:
        roles = read_assertion_method_roles(vcv_xml)
        xml_date = roles.release_date
        xml_digest = vcv_xml_sha256 or _sha256_file(vcv_xml)
        counts = dict.fromkeys(sorted(VALID_CLINVAR_ASSERTION_METHOD), 0)
        counts["unanswered"] = 0

        column = pl.Series(
            "assertion_method",
            (roles.role_for(vid, pmid) for vid, pmid in kept.iter_rows()),
            dtype=pl.String,
        )
        # Index the closed vocabulary so a new spelling cannot reach the parquet unchecked.
        for role, count in column.value_counts().iter_rows():
            counts["unanswered" if role is None else role] += count
        kept = kept.with_columns(column)
    target = Path(out_dir) / CITATIONS_DIRNAME
    # This half owns the record's `citations` block and nothing else: withdrawn before the table moves,
    # merged back after it (RM369), so a failure between the two leaves no block describing a table
    # this build replaced, and the records' own provenance is never touched.
    block = begin_block_write(Path(out_dir), "citations")
    target.mkdir(parents=True, exist_ok=True)
    # The streaming sort can split identical sorted rows at different chunk boundaries.
    # Normalize those boundaries before the parquet writer chooses its pages and row groups (P7).
    kept.rechunk().write_parquet(target / "citations.parquet")
    logger.info("Wrote %s PubMed citation link(s)", kept.height)
    # Hash the input when the caller did not already have it (the downloader computes it in-stream, so
    # it passes one in and this re-read is skipped). Recording `null` while the bytes sit on disk would
    # be an unknown we chose not to establish — and `source_sha256` is what RM4's `reference_sha256`
    # pins against, so an unhashed citations table is not pinnable.
    digest = source_sha256 or _sha256_file(Path(citations_txt))
    updated = block.commit(
        {
            "source_url": source_url,
            "source_sha256": digest,
            "row_count": kept.height,
            "vcv_xml_url": vcv_xml_url if vcv_xml is not None else None,
            "vcv_xml_sha256": xml_digest,
            "vcv_xml_release_date": xml_date,
            "assertion_method_counts": counts,
            "built_at": now_utc_iso(),
            "builder_version": _builder_version(),
        },
    )
    return CitationsResult(
        row_count=kept.height,
        source_sha256=digest,
        release_updated=updated,
        unusable_citations=unusable,
        assertion_method_counts=counts,
    )


def _sha256_file(path: Path) -> str | None:
    """sha256 of a file, or `None` if it cannot be read (provenance is best-effort, never fatal).

    **The only definition, since 0.6.1.** There were two (RM100): an earlier one returning a bare
    `str` and letting an unreadable file raise, and this one, which shadowed it at module load and so
    was the one that always ran. The first was dead code that looked like the contract, and the
    annotations downstream had been written against it -- `BuildResult.source_sha256` and
    `_write_release_json(source_sha256=...)` both said `str` while a `None` really could reach them.
    Those now say `str | None`, which is what the value is: the three-valued house algebra, where an
    unhashable source file is an unknown digest rather than a missing one.
    """
    hasher = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                hasher.update(chunk)
    except OSError as exc:
        logger.warning("Could not hash %s (%s); recording an unknown source_sha256.", path, exc)
        return None
    return hasher.hexdigest()


def build_snapshot(
    vcf: Path,
    out_dir: Path,
    *,
    source_url: str = DEFAULT_CLINVAR_URL,
) -> BuildResult:
    """Convert a ClinVar VCF into the per-chromosome parquet snapshot + ``release.json``.

    One row per ACGT ALT allele (short indels kept, symbolic/structural alleles skipped and counted).
    Rows are written sorted by ``(start, ref, alt, rsid, variation_id)`` per chromosome so a rebuild
    is byte-identical (Principle 7 idempotency); ``release.json``'s ``built_at`` is the only
    per-run-varying byte and lives outside the parquet.
    """
    if pl is None:  # pragma: no cover - exercised only where the [dev] extra is absent
        raise ImportError(
            "polars is required to build the ClinVar snapshot; install the publisher/dev surface "
            "with `pip install 'just-dna-enricher[dev]'` (or `uv sync --group dev`)."
        )
    vcf = Path(vcf)
    if not vcf.exists():
        raise FileNotFoundError(f"ClinVar VCF not found at {vcf}")
    out_dir = Path(out_dir)
    data_dir = out_dir / "data"

    by_chrom: dict[str, list[dict[str, object]]] = {}
    skipped_non_acgt = skipped_too_long = skipped_bad_chrom = 0

    for chrom_raw, pos_s, vid, ref, alt_field, info in _iter_records(vcf):
        chrom = _norm_chrom(chrom_raw)
        if chrom is None:
            skipped_bad_chrom += 1
            continue
        info_d = _parse_info(info)
        rs = info_d.get("RS")
        rsid = f"rs{rs.split('|')[0]}" if rs else None
        gene_syms = _genes(info_d.get("GENEINFO"))
        clnsig_raw = info_d.get("CLNSIG")
        ref_u = ref.strip().upper()
        shared = {
            "chrom": chrom,
            "start": int(pos_s),
            "ref": ref_u,
            "rsid": rsid,
            "variation_id": vid or None,
            "allele_id": info_d.get("ALLELEID"),
            "gene": gene_syms[0] if gene_syms else None,
            "genes": "|".join(gene_syms) if gene_syms else None,
            "clin_sig": normalize_clin_sig(clnsig_raw),
            "clin_sig_raw": clnsig_raw,
            "review_status": info_d.get("CLNREVSTAT"),
            "review_stars": review_stars(info_d.get("CLNREVSTAT")),
            "condition": _condition(info_d.get("CLNDN")),
            "molecular_consequence": _molecular_consequence(info_d.get("MC")),
            "variant_type": info_d.get("CLNVC"),
            "origin": info_d.get("ORIGIN"),
        }
        for alt in alt_field.split(","):
            alt_u = alt.strip().upper()
            if not (_ACGT_RE.match(ref_u) and _ACGT_RE.match(alt_u)) or ref_u == alt_u:
                skipped_non_acgt += 1
                continue
            if len(ref_u) > MAX_ALLELE_LEN or len(alt_u) > MAX_ALLELE_LEN:
                skipped_too_long += 1
                continue
            by_chrom.setdefault(chrom, []).append({**shared, "alt": alt_u})

    schema = _empty_schema()
    parquet_files: list[Path] = []
    record_count = 0
    written_chroms: list[str] = []
    # Karyotype order for files; unknown-but-valid chroms (shouldn't occur) appended sorted after.
    ordered = [c for c in _CHROM_ORDER if c in by_chrom] + sorted(
        c for c in by_chrom if c not in _CHROM_ORDER
    )
    snapshot = begin_snapshot_write(out_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    for chrom in ordered:
        df = pl.DataFrame(by_chrom[chrom], schema=schema).sort(
            ["start", "ref", "alt", "rsid", "variation_id"], nulls_last=True
        )
        path = data_dir / chrom_parquet_name(chrom)
        df.write_parquet(path)
        parquet_files.append(path)
        record_count += df.height
        written_chroms.append(chrom)

    file_date = _read_file_date(vcf)
    source_sha256 = _sha256_file(vcf)
    _write_release_json(
        snapshot,
        clinvar_file_date=file_date,
        source_url=source_url,
        source_sha256=source_sha256,
        record_count=record_count,
    )
    logger.info(
        "Built ClinVar snapshot: %d rows across %d chromosomes → %s "
        "(skipped: non-ACGT %d, too-long %d, off-target chrom %d)",
        record_count,
        len(written_chroms),
        data_dir,
        skipped_non_acgt,
        skipped_too_long,
        skipped_bad_chrom,
    )
    return BuildResult(
        out_dir=out_dir,
        parquet_files=parquet_files,
        record_count=record_count,
        clinvar_file_date=file_date,
        source_sha256=source_sha256,
        chromosomes=written_chroms,
        skipped_non_acgt=skipped_non_acgt,
        skipped_too_long=skipped_too_long,
        skipped_bad_chrom=skipped_bad_chrom,
    )


def _write_release_json(
    snapshot: SnapshotWrite,
    *,
    clinvar_file_date: str | None,
    source_url: str,
    source_sha256: str | None,
    record_count: int,
) -> Path:
    """Write ``release.json`` — the provenance that feeds `GenePanelSpec.reference`/`reference_sha256`
    (RM4). `built_at` is deliberately outside the parquet so the parquet stays byte-reproducible."""
    release = SnapshotRelease(
        # The label `cache status` prints and `SourceRow.dataset` carries (RM303): written by the same
        # formula the snapshot model reads an older ClinVar release's `clinvar_file_date` through.
        dataset=clinvar_release_label(clinvar_file_date, source_sha256),
        clinvar_file_date=clinvar_file_date,
        source_url=source_url,
        source_sha256=source_sha256,
        record_count=record_count,
        built_at=now_utc_iso(),
        builder_version=_builder_version(),
    )
    return snapshot.commit(release)
