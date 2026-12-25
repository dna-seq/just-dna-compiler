"""`enrich-gene-metrics` — the third pass: the module's genes in, `gene_metrics.csv` out.

The gene-level sibling of the frequency pass, and the one gnomAD role that works **fully offline**.
The difference is size, not principle: a frequency slice of v4.1 would be tens to hundreds of
gigabytes, while gene-level constraint is one row per gene — a few megabytes as parquet. So this pass
gets the ClinVar treatment (a `[dev]` builder plus a cached snapshot, `constraint_build`) with the
live API as the fallback, rather than the other way round.

Snapshot first, live second — the same ordering rule the resolver chain uses, and for the same reason:
a local hit costs nothing and leaves the rate limit alone for the passes that genuinely need it.

**The two routes are not interchangeable, and the table says so.** A row records where it came from in
`dataset`: the snapshot's own release (`gnomad_v4.1.2_constraint` for the lane's default since RM410), or
`gnomad_api_constraint` from the live `gnomad_constraint` field, which names no release. The API row
was labelled `gnomad_v2.1.1_constraint` until RM417, a recall that measurement refuted: the API serves
gnomAD 4.1.1 or later, and an API row of that label holds whatever it served on its `fetched_at`. This
is exactly the confusion `dataset` is in the fact set to prevent.

The gene set comes from the `gene` column of `variants.csv`. That is the module *saying which genes it
is about*; querying anything else would be inventing scope the author did not ask for.
"""

import csv
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
from just_dna_compiler.compiler import MODULE_GENE_TABLES, load_csv_rows, module_subjects
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.normalize import now_utc_iso
from just_dna_format.snapshot import RELEASE_FILENAME
from just_dna_format.snapshot import release_label as snapshot_release_label
from just_dna_format.spelling import gene_key
from pydantic import BaseModel
from pydantic.config import JsonDict

from just_dna_enricher.download import ensure_constraint_snapshot
from just_dna_enricher.gnomad import (
    _RETIRED_API_CONSTRAINT_DATASET_LABEL,
    API_CONSTRAINT_DATASET_LABEL,
    CONSTRAINT_DATASET_LABEL,
    GnomadClient,
    GnomadError,
    normalize_constraint_flags,
)
from just_dna_enricher.identifiers import _id_bearing_tables, authored_rows
from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import LaneInspectionError, parquet_directory, readable_file
from just_dna_enricher.licensing import (
    GNOMAD_TERMS,
    _on_commit,
    record_table_sources,
    require_sources_file,
    sidecar_path,
    table_datasets,
)
from just_dna_enricher.locations import resolve_constraint_reference
from just_dna_enricher.net import release_dataset, stated_release
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.verification import examples

logger = logging.getLogger(__name__)

_FIELDNAMES = [
    "gene",
    "gene_id",
    "transcript",
    "mane_select",
    "pli",
    "loeuf",
    "oe_lof",
    "oe_lof_lower",
    "lof_z",
    "mis_z",
    "syn_z",
    "oe_mis",
    "obs_lof",
    "exp_lof",
    "constraint_flags",
    # 0.5: ClinGen's columns. This pass never fills them, but it REWRITES THE WHOLE TABLE, so leaving
    # them out of the field list would silently strip every row `clingen.py` wrote.
    "haploinsufficiency",
    "triplosensitivity",
    "dataset",
    "source",
    "status",
    "fetched_at",
]
# The metric columns the snapshot and the live route both fill, so one writer serves both.
_METRIC_FIELDS = (
    "gene_id",
    "transcript",
    "mane_select",
    "pli",
    "loeuf",
    "oe_lof",
    "oe_lof_lower",
    "lof_z",
    "mis_z",
    "syn_z",
    "oe_mis",
    "obs_lof",
    "exp_lof",
    "constraint_flags",
)


class GeneMetricsEnrichmentError(RuntimeError):
    """Raised in strict mode when a module gene gets no constraint metrics."""


class GeneMetricsUnavailable(GeneMetricsEnrichmentError):
    """The gnomAD constraint API could not be reached, so the question was not put (RM101).

    A subclass rather than a second exception, so every existing `except GeneMetricsEnrichmentError` still
    catches it (P3 — additive within a major). It exists because this pass could fail two ways that
    want different responses and had one type for both: **the API was asked and never answered**, and a module gene genuinely has no constraint metrics under `strict`. Only this one means the
    source was asked and never answered.

    Before RM101 this case did not reach `GeneMetricsEnrichmentError` at all — a `GnomadError` travelled straight out
    through a `try/finally` with no `except`, so a caller's handler, written against the type this
    module documents, was silent for exactly the failure it was written for.
    """


@dataclass
class GeneMetricsResult:
    rows: list[GeneMetricsRow]
    covered: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    # Genes **no route was consulted about** — an offline run with no constraint snapshot, where the
    # snapshot link has no reference and the API link is gated off (RM98). Kept apart from `missing`,
    # which means gnomAD was asked and has no constraint: that is a real and common fact about small
    # or non-coding genes, and this is the absence of a question. These genes appear in `missing` too,
    # because `strict` must still refuse a run that established nothing, but no ROW is written for
    # them -- a `not_found` row here would name a release nobody opened. A gene the live route answered
    # with an error rather than a record or an absence is here too (RM361): nothing was established.
    unconsulted: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    mode: str = "best_effort"


#: Authored tables whose `gene` is not a gene the module's findings are about, so it is outside the scope
#: below while `check-identifiers` still reads it: every gene-bearing authored table off the compiler's
#: `MODULE_GENE_TABLES` roster (RM362), the one `manifest.stats.genes` and the orphan checks read. The one
#: such table today is `model_organisms.csv` (0.8, RM335), whose gene is the one a mouse experiment
#: altered. Derived as a difference rather than named, so this scope cannot widen past the published set.
_NOT_THE_MODULES_GENES: frozenset[str] = frozenset(_id_bearing_tables("gene")) - frozenset(MODULE_GENE_TABLES)


def module_genes(spec_dir: Path) -> list[str]:
    """The module's gene symbols, de-duplicated in first-occurrence order (P7: never set order).

    **Every authored table that carries `gene`, derived from the registry rather than named (RM157).**
    This read `variants.csv` alone while nine models declare the column, and it is the gene set three
    passes take their scope from — constraint metrics, gene validity and the ClinGen dosage pass — so
    a module whose genes live in its PGx tables had all three quietly do nothing. Measured on this
    repo's own corpus: `cyp2c19_star_alleles`, `apoe_epsilon`, `cyp2c9_warfarin_grch37` and
    `hfe_compound_het` returned `[]` here while naming CYP2C19, APOE, CYP2C9, VKORC1, CYP4F2 and HFE
    on rows an enrichment could have asked about. The workspace was already carrying two answers to
    one question: `pgx._module_genes` reads two PGx tables, and this one read a table those modules do
    not have.

    `pgx._GENE_TABLES` stays as it is and is not the same roster: it is the pair whose *presence*
    decides whether the star-allele cross-check applies at all, which is a question about that check's
    inputs rather than about what the module is about.

    **Refuses on a table that will not parse, in the phrasing this pass already used.** The roster
    itself is a reporting surface and routes an unreadable table to `not_read`, but three passes take
    their scope from this function and a half-read scope is a silently narrowed one — the same defect
    one table wider. `read_errors` carries the loader's own message so the sentence is unchanged for
    `variants.csv`, which is what `gene_validity` re-raises as its own error type.
    """
    rows, roster = authored_rows(Path(spec_dir), "gene", exclude=_NOT_THE_MODULES_GENES)
    for name, error in sorted(roster.read_errors.items()):
        raise GeneMetricsEnrichmentError(f"{name} is invalid: {error}")
    # `read_errors` is the PARSE failures alone. A `SidecarCollision` — the same table present both
    # beside the spec and under `derived/` — lands in `not_read` and in nothing else, so a scope
    # built from `read_errors` came back short with no raise and no log line: the three passes below
    # then reported "the module names no gene" and wrote nothing, a clean-looking zero over a
    # question that was never put. `unreadable` is the line already drawn for this — every table that
    # EXISTS and could not be read — so refuse on it rather than on the narrower half.
    for name, why in sorted(roster.unreadable.items()):
        if name not in roster.read_errors:
            raise GeneMetricsEnrichmentError(f"{name} could not be read: {why}")
    # The answer is `module_subjects`' (RM362), the function `stats.genes` and the orphan checks call, so
    # a gene this scope asks about is never one the compile names an orphan. Grouped by table in the
    # roster's reading order, which keeps first occurrence where it was.
    table_of = {model: name for name, model in _id_bearing_tables("gene").items()}
    by_table: dict[str, list[BaseModel]] = {}
    for row in rows:
        by_table.setdefault(table_of[type(row)], []).append(row)
    return list(module_subjects(by_table).gene_symbols)


def lookup_snapshot(reference: Path, genes: list[str]) -> dict[str, JsonDict]:
    """`gene symbol -> metrics dict` from the offline constraint snapshot. Never fetches.

    Keys and records retain the snapshot's own gene spelling.
    Mirrors `clinvar.lookup_loci`'s shape: a batch lookup over an injected parquet directory via an
    in-memory DuckDB view, so the core install stays polars-free (polars is the builder's, `[dev]`).

    **A reference with no parquet behind it raises `FileNotFoundError`** (RM432), naming the path. It used
    to return `{}`, the value of a lookup that read the snapshot and matched none of `genes`, so a caller
    could not tell a mistyped path from an answer (`@unreachable-not-absent`). `{}` keeps meaning only that.
    """
    if not genes:
        return {}
    parquet = _snapshot_parquet(reference)
    if parquet is None:
        raise FileNotFoundError(f"no gnomAD constraint snapshot parquet at {reference}")
    compare = lane_compare("constraint", CONSTRAINT_LANE, "gene")
    con = duckdb.connect(":memory:")
    try:
        pattern = str(parquet).replace("'", "''")
        con.execute(f"CREATE VIEW constraint_metrics AS SELECT * FROM read_parquet('{pattern}')")
        rows = con.execute(
            f"SELECT * FROM constraint_metrics WHERE {compare.predicate('gene')} ORDER BY gene",
            [compare.parameter(genes)],
        ).fetchall()
        columns = [d[0] for d in con.description]
    finally:
        con.close()
    records = [dict(zip(columns, row, strict=True)) for row in rows]
    # **The snapshot's own cell is not the pipe-joined list the column is documented to hold** — the
    # bulk TSV writes gnomAD's JSON array literal, so the published v4.1 parquet stores `"[]"` on
    # 17,403 of its 18,111 rows and a real array literal on the other 708 (RM110). Normalized on the
    # way out rather than left to the caller, because the published snapshot is immutable: fixing
    # `constraint_build` cleans a snapshot nobody has yet, and this is the leg every module reading
    # the one that exists goes through. Idempotent, so a snapshot rebuilt after 0.7 passes unchanged.
    for record in records:
        if "constraint_flags" in record:
            record["constraint_flags"] = normalize_constraint_flags(record["constraint_flags"])
    return {record["gene"]: record for record in records}


def _snapshot_parquet(reference: Path | None) -> str | None:
    """The glob a DuckDB view should read for a provisioned constraint snapshot, or `None`."""
    if reference is None:
        return None
    reference = Path(reference)
    if reference.suffix == ".parquet" and readable_file(reference, GeneMetricsUnavailable):
        return str(reference)
    directory = parquet_directory(reference, GeneMetricsUnavailable)
    return f"{directory}/*.parquet" if directory is not None else None


#: The bare lane label a constraint row carries when its snapshot states no release (`release_dataset`).
CONSTRAINT_LANE = "gnomad_constraint"


#: Every release label the constraint snapshot lane writes, `gnomad_v<release>_constraint`
#: (`constraint_build._dataset_label`). The retired API label `gnomad_v2.1.1_constraint` fits it too, and
#: is already this pass's own (RM417).
_SNAPSHOT_RELEASE_LABEL = re.compile(r"gnomad_v\d+(?:\.\d+)*_constraint")


def _snapshot_dataset(reference: Path | None) -> str | None:
    """The release a constraint snapshot states (`release.json`'s `dataset`), or `None`."""
    try:
        if reference is not None and readable_file(reference / RELEASE_FILENAME):
            return snapshot_release_label(reference)
    except LaneInspectionError as exc:
        logger.warning("%s", exc)
    return None


def enrich_gene_metrics(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    constraint_cache: Path | None = None,
    dataset: str | None = None,
    download: bool = True,
    write: bool = True,
    client: GnomadClient | None = None,
) -> GeneMetricsResult:
    """Fill `gene_metrics.csv` for the genes `variants.csv` mentions.

    Existing rows are authoritative and merged, never clobbered — the same rule the other two passes
    apply. `offline` restricts the chain to the snapshot, which (unlike the frequency pass) can still
    produce a complete table when one is provisioned.

    `download` provisions the published v4.1 snapshot when no local one is found, exactly as `enrich()`
    does for the Ensembl and ClinVar snapshots — `--offline` is the switch that turns it off, and there
    is deliberately no separate CLI flag for the same reason there is none there.
    """
    require_species(spec_dir, pass_name=enrich_gene_metrics.__name__)
    spec_dir = Path(spec_dir)
    # Through the resolver, never joined by hand (RM99): a module keeping its sidecars under
    # `derived/` (RM49) has this file there, and a pass with its own literal would read the split copy
    # and write a flat one, leaving the module with both -- the collision RM49 made an error rather
    # than a preference. `@sidecar-name-and-place`: write to the file you read.
    output_path = sidecar_path(spec_dir, "gene_metrics.csv", error=GeneMetricsEnrichmentError)
    if write:
        # Fail on a placeholder or half-edited licence table now, before the fetch (S98, RM231).
        require_sources_file(spec_dir, error=GeneMetricsEnrichmentError)

    # Keyed by (gene, dataset), not by gene: one gene legitimately carries a row per authority — a
    # gnomAD constraint row and a ClinGen dosage row make different statements about it. Keying on the
    # gene alone made a second authority's row look like this pass's own work and suppressed the fetch.
    existing: dict[RowKey, GeneMetricsRow] = {}
    if output_path.exists():
        rows, errors, _ = load_csv_rows(output_path, GeneMetricsRow, "gene_metrics.csv")
        if errors:
            raise GeneMetricsEnrichmentError(f"existing gene_metrics.csv is invalid: {errors[0]}")
        for row in rows:
            existing[merge_key(row)] = row

    genes = module_genes(spec_dir)
    # **The suppression set is derived from the merge key, never restated beside it** (RM109). A gene
    # is done when a row already sits under a key *this pass would write for it* — the key is
    # `(gene, dataset)` and the two labels below are the only two datasets this pass writes, one per
    # route (plus `absent_from`, which is whichever of the two the run consulted).
    #
    # It used to ask `source.startswith("gnomad")` instead, which is a proxy for the key rather than
    # the key: a hand-written correction honestly recording `source="manual"` did not mark its gene
    # done, the fetch ran anyway, and the file came back with two rows sharing one `(gene, dataset)`
    # contradicting each other — which no compiler check reports. `clingen.py`, the sibling pass in
    # this package, has always tested `(gene, dataset) in existing`; the shape was understood and
    # simply not applied here.
    #
    # Scoping to the two labels is what keeps the fetch running for a *second authority's* row: a
    # ClinGen dosage row for the same gene carries a different `dataset`, so it is a different key and
    # not this pass's work. Keying on the gene alone is the older bug in the other direction.
    # The snapshot route's label is the snapshot's own (RM373), read without provisioning here: until
    # one is provisioned, the published release's label is the one a recorded row would carry.
    inspection_failed = False
    try:
        located = resolve_constraint_reference(constraint_cache)
    except LaneInspectionError as exc:
        located = None
        inspection_failed = True
        logger.warning("gnomAD constraint snapshot could not be read: %s", exc)
    pass_datasets = {
        dataset or _snapshot_dataset(located) or CONSTRAINT_DATASET_LABEL,
        API_CONSTRAINT_DATASET_LABEL,
        # RM417: an API row written before the relabel is still this pass's, so a re-run adds nothing
        # beside it; deleting the sidecar is what relabels it. No automatic rewrite: the old rows were
        # fetched on dates the pass cannot see the API's answer for.
        _RETIRED_API_CONSTRAINT_DATASET_LABEL,
    }
    # By `gene_key` (RM363): a row written for `APOE` covers an authored `Apoe`.
    #
    # **A row from any release of the constraint snapshot is this pass's own** (RM410, the pm's
    # sizing). Counting only the current label as done meant a snapshot moving from 4.1 to 4.1.2 made
    # every 4.1 row foreign, so a default re-run appended a 4.1.2 row beside each one and the module
    # stated two pLI values for one gene. Moving a module to a new release is the author's act:
    # delete the sidecar and enrich again (`@sidecar-authoritative`).
    done = {
        gene_key(row.gene)
        for row in existing.values()
        if row.dataset in pass_datasets or _SNAPSHOT_RELEASE_LABEL.fullmatch(row.dataset or "")
    }
    wanted = [g for g in genes if gene_key(g) not in done]
    fetched_at = now_utc_iso()
    out: list[GeneMetricsRow] = list(existing.values())
    covered: list[str] = []
    missing: list[str] = []

    # ── snapshot link (offline-capable, first) ─────────────────────────────────────────────────
    snapshot_key = lane_compare("constraint", CONSTRAINT_LANE, "gene").key
    from_snapshot: dict[str, JsonDict] = {}
    # Bound before the branch, not inside it (RM104): `constraint_routes_consulted` below reads this
    # unconditionally, so the two runs where `wanted` comes back empty — the **idempotent re-run**,
    # which is the pass's documented merge-not-clobber path, and any module with no `variants.csv` —
    # raised `UnboundLocalError` straight out of the pass. That is outside `GeneMetricsEnrichmentError`,
    # so the one `except` RM101 built for exactly this caller caught nothing. `None` is also the honest
    # value: with nothing wanted, no snapshot was resolved.
    reference: Path | None = None
    if wanted:
        reference = located
        if reference is None and not inspection_failed and not offline and download:
            # **Provisioning, wired the same way `enrich()` wires the other two snapshots.**
            # `download.ensure_constraint_snapshot` existed from the day the download body was
            # generalized and had no caller, so a plain install fell straight through to the live API —
            # whose answer names no release (RM417), where the snapshot names its own. The pass then
            # warned about the release difference, correctly, for a snapshot it had never tried to get.
            # Best-effort like the others: a failure degrades to the API rather than sinking the pass.
            try:
                ensure_constraint_snapshot(constraint_cache)
                reference = resolve_constraint_reference(constraint_cache)
            except LaneInspectionError as exc:
                inspection_failed = True
                logger.warning("gnomAD constraint snapshot could not be read: %s", exc)
            except Exception as exc:
                logger.warning(
                    "gnomAD constraint snapshot provisioning failed (%s); continuing with the live "
                    "API, whose answer names no release (rows labelled %s).",
                    exc,
                    API_CONSTRAINT_DATASET_LABEL,
                )
        if reference is not None:
            try:
                from_snapshot = {
                    snapshot_key(symbol): record
                    for symbol, record in lookup_snapshot(reference, wanted).items()
                }
            except (FileNotFoundError, GeneMetricsUnavailable) as exc:
                # Could not read, never "read and found nothing" (RM432): the snapshot was not consulted,
                # so no row may name its release, and offline the genes are reported as never asked.
                logger.warning(
                    "gnomAD constraint snapshot at %s could not be read (%s); it is treated as not "
                    "consulted this run.",
                    reference,
                    exc,
                )
                reference = None
                inspection_failed = True
        if reference is None and offline and not inspection_failed:
            logger.warning(
                "No gnomAD constraint snapshot found and --offline: gene metrics will be empty. "
                "Provision one with `just-dna-enricher gnomad constraint build|publish`."
            )

    # ── live API link (for what the snapshot missed, unless offline) ───────────────────────────
    from_api: dict[str, JsonDict] = {}
    api_unanswered: set[str] = set()
    still_missing = [g for g in wanted if snapshot_key(g) not in from_snapshot]
    if still_missing and not offline:
        owned = client is None
        gnomad = client or GnomadClient()
        try:
            from_api = gnomad.fetch_gene_constraint(still_missing)
        except GnomadError as exc:
            raise GeneMetricsUnavailable(f"the gnomAD constraint API could not be reached: {exc}") from exc
        finally:
            if owned:
                gnomad.close()
        api_unanswered = set(getattr(gnomad, "unanswered", {})) & set(still_missing)

    # Which release a `not_found` row is reporting absence *from*: the last route actually consulted.
    # The snapshot route's label: the caller's, else what the snapshot read states (RM373), never the
    # label of the build this pass was written against; a snapshot stating none gives the bare lane.
    snapshot_label = dataset or _snapshot_dataset(reference) or release_dataset(CONSTRAINT_LANE, None)
    absent_from = snapshot_label if offline else API_CONSTRAINT_DATASET_LABEL
    # **Was either route consulted at all?** (RM98.) The snapshot link needs a resolved `reference`,
    # the API link needs `not offline` — so an offline run with no snapshot opens neither, and the
    # pass has already logged that gene metrics "will be empty". It then wrote a `not_found` row per
    # gene stamped with a `gnomad_v4.1_constraint` release it never opened, asserting that a specific
    # gnomAD release was consulted and has no constraint for the gene. `@unreachable-not-absent`: the
    # comment below already draws exactly this distinction, and the code crossed it.
    constraint_routes_consulted = reference is not None or not offline
    unconsulted: list[str] = []
    for gene in wanted:
        payload = from_snapshot.get(snapshot_key(gene))
        # The label follows the ROUTE, never the caller's `dataset` argument alone — the snapshot and
        # the API are different releases (see the module docstring), so one label for both would put
        # two different facts under one name.
        # `source` names the **licensed source**, not the route: `gnomad-constraint`/`gnomad-api` were
        # link names, and the compiler compares this column against `sources.csv` by string, so a route
        # here made every gene-metrics module warn that a source with no terms recorded had contributed
        # (RM33, the same overloading found in `resolution.csv`). The route is not lost — it is what
        # `dataset` carries, which is where this file already says the release distinction lives, and
        # `dataset` is inside the fact set while `source` is provenance.
        source, row_dataset = "gnomad", snapshot_label
        if payload is None:
            payload = from_api.get(gene)
            row_dataset = API_CONSTRAINT_DATASET_LABEL
        if payload is None:
            missing.append(gene)
            # A `not_found` row is a fact — the gene was looked up and gnomAD has no constraint for
            # it, which is genuinely true for many small or non-coding genes — and is different from
            # a gene that was never queried (no row at all).
            if not constraint_routes_consulted or gene in api_unanswered:
                unconsulted.append(gene)
                continue
            out.append(
                GeneMetricsRow(
                    gene=gene,
                    dataset=absent_from,
                    source="gnomad",
                    status="not_found",
                    fetched_at=fetched_at,
                )
            )
            continue
        covered.append(gene)
        out.append(
            GeneMetricsRow(
                gene=gene,
                dataset=row_dataset,
                source=source,
                status="resolved",
                fetched_at=fetched_at,
                **{k: payload.get(k) for k in _METRIC_FIELDS},
            )
        )
    if from_api:
        logger.warning(
            "%d gene(s) fell back to the live gnomAD API, whose answer names no release (labelled %s). "
            "Provision the snapshot with `just-dna-enricher cache pull --only constraint` for numbers "
            "that name their release.",
            len(from_api),
            API_CONSTRAINT_DATASET_LABEL,
        )

    out.sort(key=lambda r: (r.gene, r.dataset))
    unanswered = sorted(api_unanswered.intersection(unconsulted))
    if unanswered:
        logger.warning(
            "gnomAD left %d gene(s) unanswered: %s. No constraint row was written for them.",
            len(unanswered),
            examples(unanswered),
        )
    elif unconsulted and not inspection_failed:
        # Warned in BOTH modes. The pass already logs "gene metrics will be empty" above; what this
        # adds is that the emptiness is now honest -- before RM98 it went on to write one `not_found`
        # row per gene anyway, stamped with a release it had just said it could not open.
        logger.warning(
            "%d gene(s) were not asked of any gnomAD route: no constraint snapshot is present and "
            "the live API is disabled%s, so no row is written for them -- their absence from "
            "gene_metrics.csv means unchecked, never 'gnomAD has no constraint for this gene'. %s. "
            "Provision a snapshot with `just-dna-enricher gnomad constraint build|publish`.",
            len(unconsulted),
            " (--offline)" if offline else "",
            ", ".join(sorted(unconsulted)),
        )

    result = GeneMetricsResult(
        rows=out,
        covered=sorted(set(covered)),
        missing=sorted(set(missing)),
        unconsulted=sorted(set(unconsulted)),
        sources=sorted({r.source for r in out if r.source}),
        mode=mode,
    )
    if mode == "strict" and unanswered:
        raise GeneMetricsUnavailable(
            f"strict gene-metrics enrichment: unanswered gnomAD constraint request for "
            f"{len(unanswered)} gene(s): {examples(unanswered)}. Retry the pass."
        )
    if mode == "strict" and result.missing:
        raise GeneMetricsEnrichmentError(
            f"strict gene-metrics enrichment: {len(result.missing)} gene(s) have no gnomAD "
            f"constraint: {result.missing}. Many genes genuinely have none (small, non-coding, or "
            f"newly named), so this is often correct data — add the rows by hand, check the symbols "
            f"against current HGNC names, or use mode='best_effort'."
            + (
                f" Of these, {len(result.unconsulted)} were never asked at all "
                f"({result.unconsulted}): no snapshot and no live link, so nothing is known about "
                f"them either way."
                if result.unconsulted
                else ""
            )
        )
    if write:
        # As above: the pass consulted gnomAD, so the module records gnomAD's terms. `clingen.py` writes
        # its own row for the dosage columns it adds to this same table. Inside the table's commit, so
        # neither file exists without the other (S98, RM231).
        _write_gene_metrics_csv(
            out,
            output_path,
            # gnomAD's licence row labelled by the release every committed gnomAD row states, or
            # withheld when they differ (RM373, `licensing.record_table_sources`). **gnomAD's rows
            # only (RM534):** `out` is the whole table, and on a second run it holds the rows ClinGen's
            # dosage pass merged in, which this pass never consulted; labelling them here declared
            # ClinGen a second time at this layer (S194). `clingen.py` filters to its own source the
            # same way. All of gnomAD's rows, not this run's (`covered`): the label describes the table.
            before_commit=_on_commit(
                lambda: record_table_sources(
                    table_datasets(
                        (row for row in out if row.source == GNOMAD_TERMS.source),
                        release=lambda row: stated_release(row.dataset, CONSTRAINT_LANE),
                    ),
                    "gene_metrics",
                    spec_dir,
                    error=GeneMetricsEnrichmentError,
                    # A routine merge declares nothing, so it retires no licence row (RM383).
                    answered_every_row=False,
                )
            ),
        )
    return result


def _write_gene_metrics_csv(
    rows: list[GeneMetricsRow], output_path: Path, *, before_commit: Callable[[], None] | None = None
) -> None:
    """Write the table with a fixed column order and canonical cells (byte-stable across runs).

    Every metric here is a float by nature, so unlike the frequency table there is no integer form to
    fall back on — `_cell` gives them one canonical rendering, and the round-trip test proves it.

    **This file is a pure build product since 0.7 (RM124), for both passes that write it** — the
    gnomAD constraint pass and ClinGen's dosage pass share this writer. Hand-editing it is not
    expected and nothing preserves such an edit: a correction to a derived row belongs in
    `overrides.csv` beside the spec, where the compiler applies it on every build and it travels with
    the reason it was made. That is what makes deleting this file and re-running cost nothing: the
    author's judgements are not in here to lose. The re-run itself is unchanged, and still gap-fills
    rather than re-asking every subject; what changed is that leaving a recorded row alone now risks
    nothing.
    """
    if nothing_to_write(output_path, rows):
        return  # RM370: a pass that answered nothing leaves no table
    with atomic_writer(output_path, newline="", before_commit=before_commit) as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            dumped = row.model_dump()
            writer.writerow({name: _cell(dumped.get(name)) for name in _FIELDNAMES})


def _cell(value: object) -> str:
    """Render one value to a canonical CSV cell, matching the compiler's reverse writer exactly.

    `None` → empty; `bool` → `true`/`false` (so an explicit `False` stays distinct from unset); an
    integer-valued float → a bare int (`1.0` → `1`, keeping the CSV human-readable and reloading to
    the same value); everything else → `str()`, which for a float is the shortest representation that
    reloads to the identical double — exact and deterministic, so the enricher-written and the
    reverse-written table spell the same number the same way (Principle 7).

    (`bool` is checked before `float` because `bool` is an `int`, not a `float`.)
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
