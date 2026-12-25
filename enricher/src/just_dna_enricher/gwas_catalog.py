"""The `gwas_catalog` lane's reader: one dated GWAS Catalog release, read without the network (RM607).

The lane holds two payload files under `data/`, named as the EBI release folder names them
(PROPOSAL_0_14_PT2 § 1), and `release.json` naming the release they both came from:

* `associations.parquet` (`GWAS_CATALOG_ASSOCIATIONS_FILE`): **one row per (association, SNP link)**,
  every association of the release. `linked_rsid` is the rsID the link names, lower-cased, and null for
  a link naming a bare position (`chr21:19483180`; about one association in six links nothing else), so
  the associations that link no rsID are still rows, for a reader counting what it could not draft. A
  haplotype of nine SNPs is nine rows sharing one `association_id`. The `ASSOCIATION_COLUMNS` are the
  experimental parquet's own columns kept verbatim, except that `or_per_copy_num` is stored as the
  decimal the Catalog curated rather than the Float32 it exported; `groups` is the study's broad
  ancestral categories over every stage, from `gwas-catalog-ancestry.tsv` of the same release folder,
  `NR` kept as published. The shape is the one RM608's drafter reads.
* `genomic-contexts.parquet` (`GWAS_CATALOG_CONTEXTS_FILE`): the release's genomic contexts reduced to
  Ensembl's rows and to `CONTEXT_COLUMNS` (`rs_id`, `gene`, `is_intergenic`, `is_closest_gene`). The
  association export's `mapped_genes` is a bare list, so a variant inside two genes and one between two
  genes look the same there; `is_intergenic` is what tells them apart.

**Why the rsID index is `_links.snp` and never `snp_effect_allele`.** The REST API's `rs_id=` search
matches the linked SNP, and association 19317440 names `rs1800562-?` while linking rs1408272
(`docs/probes/GWAS_CATALOG_BULK.md` § 5). A lane keyed on the risk-allele text would answer a question
the online pass does not ask, and the two would stop holding the same rows.

**Three answers, never two.** `open_gwas_catalog` returns `None` when no lane is on this machine and
raises `GwasCatalogLaneError` when one is there and cannot answer (no or a contradictory release
record, a missing file, a row count that disagrees with the record, a column the reader needs). A
caller must keep those apart from an answer: only a lane that opened can say an rsID has no association
at its release.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import duckdb
from just_dna_format.keys import KeyRsid, key_rsid
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME, SnapshotRelease
from just_dna_format.vocab import RSID_PATTERN
from pydantic.config import JsonDict

from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import LaneInspectionError, inspected_release, readable_file
from just_dna_enricher.licensing import GWAS_CATALOG_TERMS
from just_dna_enricher.locations import (
    GWAS_CATALOG_ASSOCIATIONS_FILE,
    GWAS_CATALOG_CONTEXTS_FILE,
    resolve_gwas_catalog_reference,
)
from just_dna_enricher.net import release_dataset

#: The lane's name, which is also the licence source and the bare `dataset` label.
GWAS_CATALOG_LANE: str = GWAS_CATALOG_TERMS.source

#: The experimental parquet's columns the lane keeps, verbatim. The first twelve are what the `gwas`
#: pass's row builder reads off a v2 association; the last three are what a drafter reads to refuse a
#: haplotype or an interaction and to count what it skipped (PROPOSAL_0_14_PT2 § 2). A column dropped
#: here would change how every row reads, so the builder refuses an export lacking any of them.
ASSOCIATION_COLUMNS: tuple[str, ...] = (
    "association_id",
    "accession_id",
    "pubmed_id",
    "snp_effect_allele",
    "beta",
    "or_per_copy_num",
    "range",
    "risk_frequency",
    "p_value",
    "pvalue_mantissa",
    "pvalue_exponent",
    "efo_traits",
    "multi_snp_haplotype",
    "snp_interaction",
    "mapped_genes",
)
#: The lane's own association columns, beside the source's: the rsID one SNP link names (null for a
#: bare position), one row per link.
LINKED_RSID_COLUMN: str = "linked_rsid"
#: The study's broad ancestral categories over every stage, `NR` kept as published.
ANCESTRAL_GROUPS_COLUMN: str = "groups"
#: Every column of `associations.parquet`, in order.
ASSOCIATIONS_SCHEMA: tuple[str, ...] = (*ASSOCIATION_COLUMNS, LINKED_RSID_COLUMN, ANCESTRAL_GROUPS_COLUMN)
#: Every column of `genomic-contexts.parquet`, in order. `gene` is the source's `gene.gene_name`.
CONTEXT_COLUMNS: tuple[str, ...] = ("rs_id", "gene", "is_intergenic", "is_closest_gene")
#: The payload files and the columns each must carry.
_PAYLOAD: dict[str, tuple[str, ...]] = {
    GWAS_CATALOG_ASSOCIATIONS_FILE: ASSOCIATIONS_SCHEMA,
    GWAS_CATALOG_CONTEXTS_FILE: CONTEXT_COLUMNS,
}


class GwasCatalogLaneError(RuntimeError):
    """The lane is on this machine and cannot answer. Never an empty answer: no row may come of it."""


@dataclass(frozen=True)
class GwasCatalogLane:
    """A lane that opened: its directory, the release both its files came from, and its label."""

    directory: Path
    #: The release date, `YYYY-MM-DD`, read off the release folder at build time.
    release: str
    #: `gwas_catalog_<release>`, what a row's `dataset` and the licence row name.
    dataset: str

    @property
    def associations(self) -> Path:
        """The association payload."""
        return self.directory / SNAPSHOT_DATA_DIRNAME / GWAS_CATALOG_ASSOCIATIONS_FILE

    @property
    def contexts(self) -> Path:
        """The reduced genomic contexts."""
        return self.directory / SNAPSHOT_DATA_DIRNAME / GWAS_CATALOG_CONTEXTS_FILE


@dataclass(frozen=True)
class GenomicContext:
    """One Ensembl genomic context: an rsID and a gene, and whether the variant lies between genes.

    `is_intergenic` false is the variant inside the gene; true with `is_closest_gene` true is a variant
    between genes whose nearest gene this is. `None` is the source not saying, never false.
    """

    rs_id: str
    gene: str
    is_intergenic: bool | None
    is_closest_gene: bool | None


def _release_of(directory: Path, release: SnapshotRelease | None) -> str:
    """The release date the record states, or the refusal naming what is wrong with it."""
    stated = release.source_release if release else None
    if not release or not stated:
        raise GwasCatalogLaneError(f"The {GWAS_CATALOG_LANE} lane at {directory} states no release")
    try:
        canonical = date.fromisoformat(stated).isoformat()
    except ValueError as exc:
        raise GwasCatalogLaneError(
            f"The {GWAS_CATALOG_LANE} lane at {directory} states release {stated!r}, not a YYYY-MM-DD date"
        ) from exc
    if canonical != stated or release.dataset != release_dataset(GWAS_CATALOG_LANE, stated):
        raise GwasCatalogLaneError(
            f"The {GWAS_CATALOG_LANE} lane at {directory} labels release {stated!r} as {release.dataset!r}"
        )
    return stated


def open_gwas_catalog(reference: Path | None = None) -> GwasCatalogLane | None:
    """The lane, `None` when none is on this machine, or `GwasCatalogLaneError` when it cannot answer.

    Resolves like every lane (`reference`, then `$JUST_DNA_GWAS_CATALOG_CACHE`, then the cache base) and
    never fetches. The checks read `release.json` and the two files' footers only: each file is present,
    carries the columns this module names, and holds the row count the record states, so a truncated or
    foreign file cannot answer "no association".
    """
    try:
        directory = resolve_gwas_catalog_reference(reference)
        if directory is None:
            return None
        release = inspected_release(directory)
    except LaneInspectionError as exc:
        raise GwasCatalogLaneError(str(exc)) from exc
    label = _release_of(directory, release)
    lane = GwasCatalogLane(
        directory=directory, release=label, dataset=release_dataset(GWAS_CATALOG_LANE, label)
    )
    counts = (release.row_counts if release else None) or {}
    for name, columns in _PAYLOAD.items():
        path = directory / SNAPSHOT_DATA_DIRNAME / name
        try:
            present = readable_file(path)
        except LaneInspectionError as exc:
            raise GwasCatalogLaneError(str(exc)) from exc
        if not present:
            raise GwasCatalogLaneError(f"The {GWAS_CATALOG_LANE} lane at {directory} has no {name}")
        try:
            with duckdb.connect() as con:
                held = [
                    row[0]
                    for row in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]).fetchall()
                ]
                (rows,) = con.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone() or (
                    None,
                )
        except duckdb.Error as exc:
            raise GwasCatalogLaneError(
                f"The {GWAS_CATALOG_LANE} lane's {name} could not be read: {exc}"
            ) from exc
        missing = [column for column in columns if column not in held]
        if missing:
            raise GwasCatalogLaneError(
                f"The {GWAS_CATALOG_LANE} lane's {name} lacks {', '.join(missing)}: it is not this lane's file"
            )
        if name not in counts or counts[name] != rows:
            raise GwasCatalogLaneError(
                f"The {GWAS_CATALOG_LANE} lane's {name} holds {rows} row(s) and its release record states "
                f"{counts.get(name)}"
            )
    return lane


#: Hash-joined on the probe (`@hash-the-probe`): one scan of the payload however many rsIDs are asked.
_ASSOCIATIONS_QUERY = (
    # DISTINCT ON the asked rsID and the association: an association linking the same rsID twice in
    # `_links.snp` (none in the probed row groups, nothing in the export forbids it) is one record,
    # or `strict`'s counts over unreadable effects would count it twice.
    f"SELECT DISTINCT ON (asked, a.association_id) a.{LINKED_RSID_COLUMN} AS asked, {', '.join(f'a.{c}' for c in ASSOCIATIONS_SCHEMA)} "
    "FROM read_parquet(?) a WHERE {predicate} "
    "ORDER BY asked, a.association_id"
)


def read_associations(lane: GwasCatalogLane, rsids: Sequence[str]) -> dict[KeyRsid, list[JsonDict]]:
    """Every association linking each asked rsID, in the v2 association's shape, by `association_id`.

    Keyed by the rsID as `key_rsid` folds it. An rsID with no association is absent from the mapping,
    which **is** an answer at `lane.release`, because the lane opened. A multi-SNP association is listed
    under every asked rsID it links. A read failure raises `GwasCatalogLaneError`, never an empty
    mapping.
    """
    compare = lane_compare(GWAS_CATALOG_LANE, lane.associations.stem, LINKED_RSID_COLUMN)
    # This mapping has always required the rs prefix. The link reader also accepts bare numbers.
    probe = compare.parameter([rsid for rsid in rsids if RSID_PATTERN.fullmatch(key_rsid(rsid))])
    found: dict[KeyRsid, list[JsonDict]] = {}
    if not probe:
        return found
    try:
        with duckdb.connect() as con:
            query = _ASSOCIATIONS_QUERY.format(predicate=compare.predicate(LINKED_RSID_COLUMN))
            cursor = con.execute(query, [str(lane.associations), probe])
            names = [column[0] for column in cursor.description or ()]
            rows = cursor.fetchall()
    except duckdb.Error as exc:
        raise GwasCatalogLaneError(
            f"The {GWAS_CATALOG_LANE} lane's associations could not be read: {exc}"
        ) from exc
    for row in rows:
        record: JsonDict = dict(zip(names[1:], row[1:], strict=True))
        found.setdefault(key_rsid(str(row[0])), []).append(record)
    return found


def _read_contexts(lane: GwasCatalogLane, *, column: str, values: Sequence[str]) -> list[GenomicContext]:
    # lower(trim(gene)) suffices for ASCII HGNC symbols alone. Use the declared Unicode fold on
    # both sides. The builder lower-cases rs-shaped rs_id cells, so only their probe needs folding.
    compare = lane_compare(GWAS_CATALOG_LANE, lane.contexts.stem, column)
    probe = compare.parameter(values)
    if not probe:
        return []
    query = (
        f"SELECT {', '.join(CONTEXT_COLUMNS)} FROM read_parquet(?) WHERE {compare.predicate(column)} "
        "ORDER BY gene, rs_id, is_intergenic, is_closest_gene"
    )
    try:
        with duckdb.connect() as con:
            rows = con.execute(query, [str(lane.contexts), probe]).fetchall()
    except duckdb.Error as exc:
        raise GwasCatalogLaneError(
            f"The {GWAS_CATALOG_LANE} lane's genomic contexts could not be read: {exc}"
        ) from exc
    return [GenomicContext(rs_id=r[0], gene=r[1], is_intergenic=r[2], is_closest_gene=r[3]) for r in rows]


def read_gene_contexts(lane: GwasCatalogLane, genes: Sequence[str]) -> list[GenomicContext]:
    """Every Ensembl context naming one of `genes`, case-insensitively, in a total order.

    An rsID with no row here has no Ensembl context in the release, which says nothing about where it
    lies: the unknown arm, never "intergenic".
    """
    return _read_contexts(lane, column="gene", values=genes)


def read_rsid_contexts(lane: GwasCatalogLane, rsids: Sequence[str]) -> list[GenomicContext]:
    """Every Ensembl context naming one of `rsids`, in the order `read_gene_contexts` gives (RM608).

    The other direction of the same table: a drafter that drew rsIDs by trait asks which genes each
    lies in. An rsID with no row is the unknown arm, as there.
    """
    return _read_contexts(lane, column="rs_id", values=rsids)


_LINK_COLUMNS = ", ".join(f"a.{column}" for column in ASSOCIATIONS_SCHEMA)


def _link_rows(lane: GwasCatalogLane, *, column: str, values: Sequence[str]) -> list[JsonDict]:
    compare = lane_compare(GWAS_CATALOG_LANE, lane.associations.stem, column)
    probe = compare.parameter(values)
    if not probe:
        return []
    where = compare.predicate(column)
    if column == LINKED_RSID_COLUMN:
        # A semi-join on association_id brings the other SNPs and bare-position links (null
        # linked_rsid) with the match. All rows share their traits, so a trait needs no second scan.
        where = f"association_id IN (SELECT association_id FROM links WHERE {where})"
    query = (
        "WITH links AS NOT MATERIALIZED (SELECT * FROM read_parquet(?)) "
        f"SELECT {_LINK_COLUMNS} FROM links a WHERE {where} "
        f"ORDER BY a.association_id, a.{LINKED_RSID_COLUMN} NULLS LAST"
    )
    try:
        with duckdb.connect() as con:
            cursor = con.execute(query, [str(lane.associations), probe])
            names = [column[0] for column in cursor.description or ()]
            rows = cursor.fetchall()
    except duckdb.Error as exc:
        raise GwasCatalogLaneError(
            f"The {GWAS_CATALOG_LANE} lane's associations could not be read: {exc}"
        ) from exc
    return [dict(zip(names, row, strict=True)) for row in rows]


def read_association_links(lane: GwasCatalogLane, rsids: Sequence[str]) -> list[JsonDict]:
    """Every link row (`ASSOCIATIONS_SCHEMA`) of each association linking one of `rsids` (RM608).

    Unlike `read_associations`, which answers per asked rsID, this answers per **association**: all
    of its rows, the SNPs nobody asked about and the bare-position links included, so a reader can
    tell a haplotype from a single-variant claim. Ordered by `association_id`, then `linked_rsid` with
    nulls last. A read failure raises `GwasCatalogLaneError`, never an empty list.
    """
    return _link_rows(lane, column=LINKED_RSID_COLUMN, values=rsids)


def read_trait_association_links(lane: GwasCatalogLane, trait: str) -> list[JsonDict]:
    """Every link row of each association naming the ontology id `trait` exactly (RM608).

    Exactly is `key_curie` equality, so `EFO_0004611` and `efo:0004611` are one id and a child term is
    another: the lane holds no hierarchy. Linked or not, in `read_association_links`' order.
    """
    return _link_rows(lane, column="efo_traits", values=[trait])
