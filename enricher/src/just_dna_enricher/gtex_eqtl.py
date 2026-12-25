"""Read the `gtex_eqtl` lane: one placed GRCh38 allele → significant, tested_null or untested (RM555, PT2 § 4).

A table of significant pairs cannot tell a variant nobody tested from one tested with no association, so the lane
carries GTEx v8's tested set beside the positives and the reader answers from both:

- `significant`: a pair in scope is in `significant`. The answer carries those rows, with the slope on GTEx's ALT,
  which it names as `effect_allele`.
- `tested_null`: the variant is on the tested list, at least one gene a tissue in scope tested has its TSS within
  1 Mb, and no pair in scope is significant.
- `untested`: the variant is not on the list, or no tested gene in scope is within reach.

The scope is every (gene, tissue) pair unless the caller names a gene, a tissue or both. Whatever the scope, the
answer carries the significant rows and the **count** of tested pairs, never one row per null (about 190 nulls per
listed variant across the tissues).

A lane that cannot be read is `GtexEqtlReferenceError`, never `untested` (`@unreachable-not-absent`): an absent or
incomplete snapshot, a `release.json` that is missing or names another build, a file whose row count differs from
the one `release.json` records (a short parquet still has a footer), or bytes duckdb cannot read.

Placement is by the alleles, trimmed as every reader here trims (`trim_allele`); an rsID is never the key. A
substitution queried with REF and ALT swapped against GTEx's spelling finds the same variant: the slope is returned
as GTEx published it, unnegated, and `effect_allele` names GTEx's ALT, which is then the query's REF. The consumer
orients it. An indel is never matched swapped, since the swap is the mirrored event. A chrY locus inside a
pseudoautosomal region is asked at its X partner, where GTEx holds it.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import duckdb
from just_dna_format.alleles import non_nucleotide_reason, trim_allele
from just_dna_format.keys import key_allele, key_compared, key_text
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME, read_release
from just_dna_format.spelling import ASSEMBLIES
from just_dna_format.vrs import par_partner

from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import inspecting
from just_dna_enricher.locations import (
    GTEX_EQTL_FILES,
    GTEX_EQTL_SIGNIFICANT,
    GTEX_EQTL_SUBDIR,
    GTEX_EQTL_TESTED_GENES,
    GTEX_EQTL_TESTED_VARIANTS,
    GTEX_EQTL_TISSUES,
    GTEX_EQTL_WINDOW,
    resolve_gtex_eqtl_reference,
)

#: The reader's three answers (PT2 § 4). A lane-local vocabulary, so it carries the lane's prefix.
GTEX_EQTL_STATES: frozenset[str] = frozenset({"significant", "tested_null", "untested"})

#: The human contigs only: `ASSEMBLY_CONTIGS` is the union over every species' assembly (`38`, `A1`, …).
_GRCH38_CONTIGS = ASSEMBLIES["GRCh38"].contigs
_GENE_ID = re.compile(r"^ENSG\d+$")
_TISSUES_BY_KEY = {key_text(tissue): tissue for tissue in GTEX_EQTL_TISSUES}


class GtexEqtlReferenceError(FileNotFoundError):
    """The `gtex_eqtl` lane cannot be read, so nothing about testing can be said: never an `untested` answer.

    A `FileNotFoundError`, as `ClinVarReferenceError` and `PubMindReferenceError` are, so a caller bracketing a
    snapshot read with `except OSError` keeps working; it is raised for an incomplete or inconsistent snapshot too.
    """


@dataclass(frozen=True)
class GtexEqtlEffect:
    """One significant pair: the slope and its standard error on GTEx's ALT, and the nominal p-value."""

    gene_id: str
    gene_symbol: str
    tissue: str
    slope: float
    slope_se: float
    pval_nominal: float


@dataclass(frozen=True)
class GtexEqtlAnswer:
    """What the lane says about one placed allele in one scope.

    `chrom, start, ref, alt` are the query as compared (contig folded, alleles upper-cased and trimmed).
    `effect_allele` and `other_allele` are GTEx's ALT and REF when the variant is on the tested list, else `None`;
    every slope is on `effect_allele`. `tested_pairs` counts the (gene, tissue) pairs in scope that GTEx tested for
    this variant, significant ones included. `release` is the snapshot's `release.json` `dataset`.
    """

    state: str
    chrom: str
    start: int
    ref: str
    alt: str
    gene_id: str | None
    tissue: str | None
    effect_allele: str | None
    other_allele: str | None
    tested_pairs: int
    significant: tuple[GtexEqtlEffect, ...]
    release: str


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _query_key(chrom: str, start: int, ref: str, alt: str) -> tuple[str, int, str, str]:
    """The query through the keying layer and the readers' trim, or `ValueError` for one that is not a placed allele."""
    contig = str(key_compared("chrom", chrom))
    ref_key, alt_key = str(key_allele("ref", ref)), str(key_allele("alt", alt))
    if (
        contig not in _GRCH38_CONTIGS
        or start < 1
        or not ref_key
        or not alt_key
        or ref_key == alt_key
        or non_nucleotide_reason(ref_key)
        or non_nucleotide_reason(alt_key)
        or not set(ref_key + alt_key) <= set("ACGT")
    ):
        raise ValueError(f"Supply one placed GRCh38 REF and ALT, not {chrom}:{start}:{ref}:{alt}")
    position, trimmed_ref, trimmed_alt = trim_allele(start, ref_key, alt_key)
    # GTEx v8 holds the pseudoautosomal regions on X only, so a Y PAR locus is asked at its X partner
    # (`@par-one-place`); outside the PARs, chrY was not tested and the answer is `untested`.
    partner = par_partner(contig, position) if contig == "Y" else None
    if partner is not None:
        contig, position = partner
    return contig, position, trimmed_ref, trimmed_alt


def _scope(gene_id: str | None, tissue: str | None) -> tuple[str | None, str | None]:
    """A named gene as its stable Ensembl id, and a named tissue as GTEx spells it; `ValueError` for neither."""
    stable = None
    if gene_id is not None:
        stable = lane_compare(GTEX_EQTL_SUBDIR, Path(GTEX_EQTL_TESTED_GENES).stem, "gene_id").key(gene_id)
        if not _GENE_ID.match(stable):
            raise ValueError(
                f"Name the gene by its Ensembl id (ENSG…), not {gene_id!r}: GTEx repeats gene symbols"
            )
    spelled = None
    if tissue is not None:
        spelled = _TISSUES_BY_KEY.get(key_text(tissue))
        if spelled is None:
            raise ValueError(f"{tissue!r} is not one of the {len(GTEX_EQTL_TISSUES)} GTEx v8 tissues")
    return stable, spelled


def _verified(reference: Path) -> tuple[dict[str, str], str]:
    """The three file paths and the release label, once the snapshot is whole and its row counts hold."""
    # A directory the account cannot list or stat is a lane that cannot be read, in this reader's own type.
    with inspecting(reference, GtexEqtlReferenceError):
        root = resolve_gtex_eqtl_reference(reference, load_dotenv_file=False)
        release = read_release(root) if root is not None else None
    if root is None:
        raise GtexEqtlReferenceError(
            f"No complete GTEx v8 snapshot at {reference}: it needs {', '.join(GTEX_EQTL_FILES)} under "
            f"{SNAPSHOT_DATA_DIRNAME}/, the notice and release.json"
        )
    if (
        release is None
        or not release.dataset
        or release.genome_build != "GRCh38"
        or release.row_counts is None
    ):
        raise GtexEqtlReferenceError(
            f"The GTEx snapshot at {root} has no GRCh38 release.json with its row counts"
        )
    paths = {name: str(root / SNAPSHOT_DATA_DIRNAME / name) for name in GTEX_EQTL_FILES}
    recorded = release.row_counts
    counted: dict[str, int] = {}
    try:
        with duckdb.connect() as con:
            for name, path in paths.items():
                counted[name] = con.execute("SELECT count(*) FROM read_parquet(?)", [path]).fetchall()[0][0]
    except (duckdb.Error, OSError) as exc:
        raise GtexEqtlReferenceError(f"Cannot read the GTEx snapshot at {root}: {exc}") from exc
    for name, rows in counted.items():
        path = paths[name]
        if recorded.get(name) != rows:
            raise GtexEqtlReferenceError(
                f"{path} holds {rows} rows where release.json records {recorded.get(name)}: rebuild or re-pull"
            )
    return paths, release.dataset


def _predicates(filename: str, **keys: str | int | None) -> tuple[str, list[list[str]]]:
    """One bound probe per stated key, using the declaration for the table being read."""
    table = Path(filename).stem
    clauses: list[str] = []
    probes: list[list[str]] = []
    for column, value in keys.items():
        if value is None:
            continue
        compare = lane_compare(GTEX_EQTL_SUBDIR, table, column)
        probe = compare.parameter([value])
        clauses.append(compare.predicate(column))
        probes.append(probe)
        # Literal chrom and start, as `opentargets._variants_over` does: a bound integer prunes no row group.
        # Only a whole-cell match permits this extra pruning filter on the native parquet column.
        if column in {"chrom", "start"} and compare.cell_exact and len(probe) == 1:
            literal = str(int(probe[0])) if column == "start" else _literal(probe[0])
            clauses.append(f"{column} = {literal}")
    return " AND ".join(clauses), probes


def lookup_eqtl(
    reference: Path,
    *,
    chrom: str,
    start: int,
    ref: str,
    alt: str,
    gene_id: str | None = None,
    tissue: str | None = None,
) -> GtexEqtlAnswer:
    """The lane's answer for one placed GRCh38 allele (1-based VCF `start`), optionally scoped to a gene and a tissue.

    `gene_id` is an Ensembl gene id, versioned or not (GTEx's are GENCODE v26's, `ENSG00000227232.5`); `tissue` is
    one of `GTEX_EQTL_TISSUES`, case and spacing aside. A query that is not a placed allele, or names an unknown
    tissue, is a `ValueError`; a lane that cannot be read is `GtexEqtlReferenceError`. Read-only, and it never fetches.
    """
    contig, position, query_ref, query_alt = _query_key(chrom, start, ref, alt)
    stable, spelled = _scope(gene_id, tissue)
    paths, release = _verified(reference)
    at, site = _predicates(GTEX_EQTL_TESTED_VARIANTS, chrom=contig, start=position)
    direct, alleles = _predicates(GTEX_EQTL_TESTED_VARIANTS, ref=query_ref, alt=query_alt)
    # The swapped spelling is the same variant only for a substitution: swapping an indel's alleles turns
    # a deletion into the mirrored insertion, a different event (`@hosting-tri-state`, RM449).
    swapped = "FALSE"
    reverse: list[list[str]] = []
    if len(query_ref) == len(query_alt):
        swapped, reverse = _predicates(GTEX_EQTL_TESTED_VARIANTS, ref=query_alt, alt=query_ref)
    try:
        with duckdb.connect() as con:
            listed = con.execute(
                f"WITH candidates AS (SELECT ref, alt, ({direct}) AS preferred FROM read_parquet(?) WHERE {at}) "
                f"SELECT ref, alt FROM candidates WHERE preferred OR ({swapped}) ORDER BY preferred DESC LIMIT 1",
                [*alleles, paths[GTEX_EQTL_TESTED_VARIANTS], *site, *reverse],
            ).fetchall()
            if not listed:
                return GtexEqtlAnswer(
                    "untested",
                    contig,
                    position,
                    query_ref,
                    query_alt,
                    stable,
                    spelled,
                    None,
                    None,
                    0,
                    (),
                    release,
                )
            other, effect = listed[0]
            genes, gene_probes = _predicates(
                GTEX_EQTL_TESTED_GENES, chrom=contig, gene_id=gene_id, tissue=tissue
            )
            (tested,) = con.execute(
                f"SELECT count(*) FROM read_parquet(?) WHERE {genes} "
                f"AND tss BETWEEN {int(position) - GTEX_EQTL_WINDOW} AND {int(position) + GTEX_EQTL_WINDOW}",
                [paths[GTEX_EQTL_TESTED_GENES], *gene_probes],
            ).fetchall()[0]
            pairs, pair_probes = _predicates(
                GTEX_EQTL_SIGNIFICANT,
                chrom=contig,
                start=position,
                ref=other,
                alt=effect,
                gene_id=gene_id,
                tissue=tissue,
            )
            rows = con.execute(
                "SELECT gene_id, gene_symbol, tissue, slope, slope_se, pval_nominal FROM read_parquet(?) "
                f"WHERE {pairs} ORDER BY tissue, gene_id",
                [paths[GTEX_EQTL_SIGNIFICANT], *pair_probes],
            ).fetchall()
    except (duckdb.Error, OSError) as exc:
        raise GtexEqtlReferenceError(f"Cannot read the GTEx snapshot behind {reference}: {exc}") from exc
    effects = tuple(GtexEqtlEffect(*row) for row in rows)
    if len(effects) > tested:
        raise GtexEqtlReferenceError(
            f"The GTEx snapshot behind {reference} lists {len(effects)} significant pair(s) for "
            f"{contig}:{position}:{other}:{effect} but only {tested} tested: its files disagree"
        )
    state = "significant" if effects else "tested_null" if tested else "untested"
    return GtexEqtlAnswer(
        state,
        contig,
        position,
        query_ref,
        query_alt,
        stable,
        spelled,
        effect,
        other,
        tested,
        effects,
        release,
    )
