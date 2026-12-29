"""`enrich-clinpgx` — cross-check drug-response annotations against the ClinPGx snapshot (0.5).

Pass 6, and the offline-capable half of the pharmacogenomics work. `pgx.py` asks the two nomenclature
authorities about star alleles over the network; this one asks ClinPGx about *clinical annotations* —
which variant, which drug, at what evidence level — from a local snapshot, exactly as the ClinVar
cross-check does.

**The licence comes out of the snapshot, not out of a table.** `clinpgx_build` extracts the
`LICENSE.txt` ClinPGx bundles inside `summaryAnnotations.zip` and records its sha256 in
`release.json`; this pass stamps that hash onto the `SourceRow` it emits. The recorded terms are
therefore provably the ones shipped with the recorded data, which is the property a static
source→licence map cannot offer — and two halves of such a map went stale inside one release.

**What it checks, and what it deliberately does not.** It compares the authored `evidence_level`
against ClinPGx's current one for the same (variant, drug, genotype). That is a *currency* check, not
an opinion: an evidence level is ClinPGx's own metadata about its own annotation, so ClinPGx is
definitionally right about it and the severity follows the mode ladder. This is unlike the
`clin_sig` and allele-function checks, which compare two expert judgements and therefore warn in both
modes — here a disagreement means the module is stale, not that two panels differ.

**Only for a row compared with the annotation it cites (RM297).** A cited id the snapshot does not hold,
and a row citing none, are reported in both modes as `withheld` and never refused: nothing per row says
the row came from ClinPGx at all, which is RM298's.

It does **not** check the annotation text, and it does not write `pharm_variants.csv`. Those tables
are authored `TABLE_KINDS`; a network pass filling them would blur the authored/derived line.
"""

import logging
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
from just_dna_compiler.compiler import load_csv_rows, load_overlay
from just_dna_compiler.compiler.resolution_step import read_resolution
from just_dna_compiler.resolution import resolve_positional_rows
from just_dna_format.alleles import NUCLEOTIDES, split_genotype
from just_dna_format.keys import KeyAllele, KeyRsid, key_allele, key_rsid
from just_dna_format.pgx import PharmVariantRow
from just_dna_format.snapshot import SnapshotRelease, read_release
from just_dna_format.sources import SourceRow
from just_dna_format.spelling import drug_key
from just_dna_format.vocab import MULTI_SEP, validate_phenotype_categories
from just_dna_format.vrs import in_pseudoautosomal_region

from just_dna_enricher.download import ensure_clinpgx_snapshot
from just_dna_enricher.drafting import draft_check
from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.enrich.outcome import EnrichmentError
from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import LaneInspectionError, readable_file
from just_dna_enricher.licensing import (
    CLINPGX_TERMS,
    check_declared_use,
    effective_declared_use,
    merge_sources_file,
    read_sources_file,
)
from just_dna_enricher.locations import (
    SNAPSHOT_DATA_DIRNAME,
    resolve_clinpgx_reference,
)
from just_dna_enricher.net import could_not_ask_reason
from just_dna_enricher.parquet_reads import _required_text
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.resolver import _typed_rows_connection
from just_dna_enricher.verification import examples, ran, record_verification, skipped

logger = logging.getLogger(__name__)


class ClinPgxEnrichmentError(RuntimeError):
    """Raised in strict mode when an authored annotation disagrees with the snapshot."""


@dataclass
class EvidenceConflict:
    """An authored evidence level ClinPGx's own record does not support."""

    rsid: str | None
    drug: str
    genotype: str | None
    authored: str
    reported: str

    def __str__(self) -> str:
        where = f"{self.rsid or '?'} + {self.drug}"
        if self.genotype:
            where += f" [{self.genotype}]"
        return f"{where}: module says level {self.authored}, ClinPGx says {self.reported}"


#: The two findings RM297 withholds from `strict`, one code per finding (`@warning-code-names-the-finding`).
#: Lane-local and prefixed (`@a-lane-local-vocabulary-may-not-shadow-a-schema-one`), and deliberately
#: not `VALID_WARNING_CODES` members: that vocabulary is the compiler's, and an enricher finding reaches
#: a compile through the attestation as `verification_findings_recorded`. These travel in the record's
#: `detail`, the shape `civic_refutation`'s two codes set.
#:
#: * `clinpgx_annotation_not_in_snapshot` — the row cites an `annotation_id` the snapshot does not hold.
#:   Three readings, and nothing per row says which (RM298): ClinPGx withdrew it, it is mistyped, or it
#:   was never a ClinPGx accession. The third is why this cannot refuse: `annotation_id` is the
#:   source's own accession, whatever the source, and a curator's DPWG row is not stale ClinPGx data.
#: * `clinpgx_level_differs_from_uncited_annotation` — the row cites no annotation, and the one it was
#:   matched to through its category or the bare triple carries another level. Reported, because the
#:   difference may be real; not refused, because the row never claimed that record.
CLINPGX_ANNOTATION_NOT_IN_SNAPSHOT: str = "clinpgx_annotation_not_in_snapshot"
CLINPGX_LEVEL_DIFFERS_FROM_UNCITED: str = "clinpgx_level_differs_from_uncited_annotation"
VALID_CLINPGX_WITHHELD_CODES: frozenset[str] = frozenset(
    {CLINPGX_ANNOTATION_NOT_IN_SNAPSHOT, CLINPGX_LEVEL_DIFFERS_FROM_UNCITED}
)


@dataclass
class WithheldLevel:
    """An authored evidence level this pass could not hold against the record it cites (RM297).

    `held` is what the snapshot carries for the row's (rsid, drug, genotype) — narrowed to its
    category where the row states one — sorted, and empty when the snapshot holds nothing there.
    """

    code: str
    rsid: str
    drug: str
    genotype: str | None
    authored: str
    annotation_id: str | None
    held: tuple[str, ...]

    def __str__(self) -> str:
        where = f"{self.rsid} + {self.drug}"
        if self.genotype:
            where += f" [{self.genotype}]"
        there = (
            f"the snapshot holds level(s) {', '.join(self.held)} there"
            if self.held
            else "the snapshot holds nothing there"
        )
        if self.code == CLINPGX_ANNOTATION_NOT_IN_SNAPSHOT:
            return (
                f"{where}: module says level {self.authored} citing annotation {self.annotation_id}, "
                f"which this ClinPGx snapshot does not hold, and {there}. Three readings: ClinPGx "
                f"withdrew it, it is mistyped, or it was never a ClinPGx accession. Nothing per row "
                f"says which, so the level is not compared and strict does not refuse on it."
            )
        return (
            f"{where}: module says level {self.authored} and cites no annotation_id; {there}. The row "
            f"never claimed that record, so strict does not refuse on it."
        )


@dataclass
class ClinPgxResult:
    rows: list[SourceRow] = field(default_factory=list)
    conflicts: list[EvidenceConflict] = field(default_factory=list)
    #: Findings reported in both modes and never refused under strict (RM297): a cited annotation the
    #: snapshot lacks, or a difference from an annotation the row never cited. `conflicts` keeps only
    #: what the strict gate may refuse on.
    withheld: list[WithheldLevel] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    dataset: str | None = None
    mode: str = "best_effort"
    declared_use: str = "unstated"
    #: Authored levels actually looked up, and why the look-up did not happen (RM45). An empty
    #: `conflicts` list says three different things on its own — nothing disagreed, no snapshot was
    #: available, the module carries no PGx table — and only the count and the reason separate them.
    #: `not_checked` is a `VALID_VERIFICATION_SKIPS` member and is `None` exactly when the pass ran.
    compared: int = 0
    not_checked: str | None = None


@dataclass
class _Index:
    """The snapshot's levels under the three keys the comparison tries in order (RM725: one per ploidy reading)."""

    by_annotation: dict[tuple[str | None, str | None], str] = field(default_factory=dict)
    by_category: dict[tuple[str, str, str | None, str | None], str] = field(default_factory=dict)
    by_triple: dict[tuple[str, str, str | None], set[str]] = field(default_factory=dict)


def _normalize_genotype(value: str | None, *, clinpgx: bool, haploid: bool = False) -> KeyAllele | None:
    """`C/T` (ours) and `CT` (ClinPGx's) name the same call — compare them on a common form.

    Only ClinPGx concatenates two single bases. Authored `CT` is one two-base allele.
    At a known haploid locus even ClinPGx's bare `CT` is one allele. Elsewhere there
    is no safe split for a longer concatenation. Sorting characters loses even
    explicit boundaries (`CTC/TTT` would meet `CTT/CTT`), so give the key
    normalizer a slash-separated pair. Phase stays on the row but plays no part in this check.
    """
    text = (value or "").strip()
    if not text:
        return None
    alleles = split_genotype(text)
    if clinpgx:
        if "/" in text or "|" in text:
            # split_genotype assumes a validated cell and drops empty members.
            if len(alleles) != 2 or len("/".join(alleles)) != len(text):
                return None
        elif not NUCLEOTIDES.issuperset(text.upper()):
            return None
        elif not haploid:
            if len(text) > 2:
                return None
            alleles = list(text)
    return key_allele("genotype", "/".join(alleles))


def _normalize_category(value: str | None) -> str | None:
    """ClinPGx's `Metabolism/PK` and the authored `metabolism_pk` are the same category.

    Both sides go through the schema's own normalizer so the comparison cannot drift from the
    vocabulary. An unrecognised upstream category yields None rather than raising: the snapshot is
    not ours to validate, and a category we do not know simply cannot be matched on.
    """
    if not value:
        return None
    try:
        return validate_phenotype_categories(value)
    except ValueError:
        return None


def load_snapshot(reference: Path) -> tuple[list[dict[str, str | None]], SnapshotRelease]:
    """Read the snapshot parquet + its `release.json`. Returns `(rows, release)`.

    Read with **duckdb**, not polars: the convention is builder in polars, runtime pass in duckdb,
    which is what keeps the enricher's declared runtime dependency set honest about what it actually
    needs. (Not because polars would be *missing* — the compiler requires it unconditionally and the
    enricher requires the compiler, so it is installed either way. That justification was checked in
    the 0.5 audit and is false; the convention stands on its own.) `clinvar.py` reads its snapshot the
    same way.

    **The column list is the file's, not a subset chosen here.** It was hand-written and omitted
    `gene` and `annotation_text`, both of which `clinpgx_build` writes for every record — and the
    omission then travelled outward as a claim about the *source*: `clinpgx_draft` refused `--gene`
    saying "the ClinPGx annotation snapshot carries no gene column" (it does, on 15,331 of 16,087
    rows) and synthesized a `conclusion` restating the row's own key while the published sentence sat
    unread in `annotation_text` (16,087 of 16,087). A hand-kept projection is the same shape as a
    hand-kept column list anywhere else in this workspace, with the extra cost that what it drops is
    invisible to every reader downstream, who sees only a dict that does not have the key.
    """
    reference = Path(reference)
    parquet = reference / SNAPSHOT_DATA_DIRNAME / "annotations.parquet"
    if not readable_file(parquet, ClinPgxEnrichmentError):
        raise ClinPgxEnrichmentError(f"no ClinPGx snapshot at {parquet}")
    # An absent or unreadable `release.json` states nothing: every field of the record is unstated.
    release = read_release(reference) or SnapshotRelease()
    # Single-quote-escape defensively; the path comes from our own cache resolution, not user input.
    pattern = str(parquet).replace("'", "''")
    con = duckdb.connect(":memory:")
    try:
        cursor = con.execute(f"SELECT * FROM read_parquet('{pattern}')")
        columns = [d[0] for d in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()], release
    finally:
        con.close()


# ── the keyed functions (0.9, RM431 ask 5, the pm's reading 4) ──────────────────────────────────
#
# Beside `load_snapshot`, which reads the whole table and stays as it is. These read only the rows a key
# names, in duckdb (a runtime pass, `@duckdb-vs-polars`), one SQL body per key over a connection exposing
# `annotations`: the local reader runs it over the snapshot's parquet, and a remote answer's rows
# (`remote.RemoteSnapshots.lookup`, lane `clinpgx`, table `REMOTE_ANNOTATIONS_TABLE`) run it through
# `_rsids_from_rows` / `_genes_from_rows`.

#: The snapshot's columns, in the builder's order and typed for a remote answer's rows. Held equal to
#: `clinpgx_build._schema()` by a test rather than derived from it: that schema is polars', which a
#: reader of a built snapshot does not import.
_ANNOTATION_COLUMNS: tuple[tuple[str, str], ...] = (
    ("annotation_id", "VARCHAR"),
    ("subject", "VARCHAR"),
    ("rsid", "VARCHAR"),
    ("gene", "VARCHAR"),
    ("genotype", "VARCHAR"),
    ("evidence_level", "VARCHAR"),
    ("phenotype_category", "VARCHAR"),
    ("drugs", "VARCHAR"),
    ("phenotypes", "VARCHAR"),
    ("annotation_text", "VARCHAR"),
    ("url", "VARCHAR"),
)
#: The table a remote route names for the snapshot (`remote.table_name` of `data/annotations.parquet`).
REMOTE_ANNOTATIONS_TABLE = "annotations"
#: The separator inside a `gene` cell (`KLC1;XRCC3`), as `clinpgx_draft` splits one.
_GENE_SEPARATOR = ";"
#: How `lookup_genes` compares a gene with a `gene` cell, on every route: each member of the `;`-joined
#: cell, by `gene_key` (`key_compare.KEY_COMPARES`, which the holder reads too).
_GENE = lane_compare("clinpgx", REMOTE_ANNOTATIONS_TABLE, "gene")
#: How `lookup_rsids` compares an rsID with the `rsid` cell, on every route: the key read as an rsID, the cell
#: whole (`key_compare.KEY_COMPARES`, which the holder reads too).
_RSID = lane_compare("clinpgx", REMOTE_ANNOTATIONS_TABLE, "rsid")


def _annotations_connection(reference: Path) -> duckdb.DuckDBPyConnection:
    """A connection exposing the snapshot as `annotations`, or `ClinPgxEnrichmentError` naming what failed."""
    parquet = Path(reference) / SNAPSHOT_DATA_DIRNAME / "annotations.parquet"
    if not readable_file(parquet, ClinPgxEnrichmentError):
        raise ClinPgxEnrichmentError(f"no ClinPGx snapshot at {parquet}")
    con = duckdb.connect(":memory:")
    try:
        # A local path from the caller's own cache, quoted defensively: a view cannot bind a parameter.
        quoted = str(parquet).replace("'", "''")
        con.execute(f"CREATE VIEW annotations AS SELECT * FROM read_parquet('{quoted}')")
        con.execute("SELECT * FROM annotations LIMIT 0")
    except duckdb.Error as exc:
        con.close()
        raise ClinPgxEnrichmentError(f"the ClinPGx snapshot at {parquet} could not be read: {exc}") from exc
    return con


def _select_annotations(
    con: duckdb.DuckDBPyConnection, where: str, params: Sequence[object]
) -> list[dict[str, str | None]]:
    """The annotations matching `where`, every column, in one total order both routes reproduce."""
    names = ", ".join(f'"{name}"' for name, _ in _ANNOTATION_COLUMNS)
    cursor = con.execute(f"SELECT {names} FROM annotations WHERE {where} ORDER BY ALL", params)
    columns = [d[0] for d in cursor.description]
    return [dict(zip(columns, values, strict=True)) for values in cursor.fetchall()]


def _rsids_over(
    con: duckdb.DuckDBPyConnection, rsids: Sequence[str]
) -> dict[str, list[dict[str, str | None]]]:
    """`lookup_rsids`' query over a connection exposing `annotations`: the one copy."""
    asked = _RSID.spellings(rsids)
    if not asked:
        return {}
    # Each key read as `_RSID` reads it, then the cell compared whole with `IN`, which prunes row groups.
    tokens = _RSID.parameter(list(asked))
    rows = _select_annotations(con, f"rsid IN ({', '.join('?' for _ in tokens)})", tokens)
    answer: dict[str, list[dict[str, str | None]]] = {}
    for row in rows:
        for spelling in asked[_required_text(row["rsid"])]:
            answer.setdefault(spelling, []).append(dict(row))
    return {rsid: answer[rsid] for spellings in asked.values() for rsid in spellings if rsid in answer}


def lookup_rsids(reference: Path, rsids: Sequence[str]) -> dict[str, list[dict[str, str | None]]]:
    """An rsID → every annotation row the ClinPGx snapshot holds under it, as plain dicts (RM431).

    The rsID is compared as the snapshot spells it (lower case, `rs` prefixed: `4149056` is `rs4149056`)
    and keyed as asked. Each row is the snapshot's own columns, one per (annotation, genotype), in one
    total order. Only an annotation whose subject is an rsID carries one, so a haplotype's annotations
    (`CYP2C19*17`) are reached by gene, never here. An rsID the snapshot holds nothing under is not a key.
    A snapshot that is absent or cannot be read raises `ClinPgxEnrichmentError`, never an empty answer.
    Read-only, and it never fetches.
    """
    if not any(rsid.strip() for rsid in rsids):
        return {}
    con = _annotations_connection(reference)
    try:
        return _rsids_over(con, rsids)
    finally:
        con.close()


def _rsids_from_rows(
    rows: Sequence[Mapping[str, object]], rsids: Sequence[str]
) -> dict[str, list[dict[str, str | None]]]:
    """`lookup_rsids`' answer over a remote answer's rows of `REMOTE_ANNOTATIONS_TABLE`."""
    con = _typed_rows_connection(("annotations", _ANNOTATION_COLUMNS, rows))
    try:
        return _rsids_over(con, rsids)
    finally:
        con.close()


def _genes_over(
    con: duckdb.DuckDBPyConnection, genes: Sequence[str]
) -> dict[str, list[dict[str, str | None]]]:
    """`lookup_genes`' query over a connection exposing `annotations`: the one copy."""
    asked = _GENE.spellings(genes)
    if not asked:
        return {}
    rows = _select_annotations(con, _GENE.predicate("gene"), [_GENE.parameter(sorted(asked))])
    answer: dict[str, list[dict[str, str | None]]] = {}
    for row in rows:
        for key in _GENE.members(row["gene"]):
            for spelling in asked.get(key, ()):
                answer.setdefault(spelling, []).append(dict(row))
    return {gene: answer[gene] for spellings in asked.values() for gene in spellings if gene in answer}


def lookup_genes(reference: Path, genes: Sequence[str]) -> dict[str, list[dict[str, str | None]]]:
    """A gene → every annotation row the ClinPGx snapshot holds naming it, as plain dicts (RM431).

    A row names a gene when any member of its `;`-joined `gene` cell does (`KLC1;XRCC3` names both, as
    `clinpgx_draft --gene` reads it), compared by `gene_key` (case and surrounding space make no second
    gene) and keyed as asked. Each row is the snapshot's own columns, in one total order; a row naming two
    asked genes is under both. A gene the snapshot holds nothing for is not a key. A snapshot that is
    absent or cannot be read raises `ClinPgxEnrichmentError`, never an empty answer. Read-only, and it
    never fetches.
    """
    if not any(gene.strip() for gene in genes):
        return {}
    con = _annotations_connection(reference)
    try:
        return _genes_over(con, genes)
    finally:
        con.close()


def _genes_from_rows(
    rows: Sequence[Mapping[str, object]], genes: Sequence[str]
) -> dict[str, list[dict[str, str | None]]]:
    """`lookup_genes`' answer over a remote answer's rows of `REMOTE_ANNOTATIONS_TABLE`."""
    con = _typed_rows_connection(("annotations", _ANNOTATION_COLUMNS, rows))
    try:
        return _genes_over(con, genes)
    finally:
        con.close()


def _fits_deletion(genotype: str | None, *, deleted_bases: set[str]) -> bool:
    """Could the drafter spell this pair from the cited deletion without knowing its anchor?"""
    if not genotype:
        return False
    alleles = split_genotype(genotype.upper())
    if len(alleles) != 2:
        return False
    anchor, longer = sorted(alleles, key=len)
    if anchor not in NUCLEOTIDES or not longer.startswith(anchor):
        return False
    # del/del leaves just the anchor on both copies. Only Ensembl could tell us which
    # base it is. For a mixed pair, left alignment can rotate the stated bases (CTT → TCT).
    if longer == anchor:
        return True
    tail = longer[1:]
    return any(len(tail) == len(bases) and tail in bases + bases for bases in deleted_bases)


def enrich_clinpgx(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    declared_use: str = "unstated",
    snapshot: Path | None = None,
    offline: bool = False,
    download: bool = True,
    write: bool = True,
) -> ClinPgxResult:
    """Cross-check `pharm_variants.csv` against the ClinPGx snapshot and record the terms.

    Offline-capable by design: the snapshot is local, so unlike `pgx.py` this pass needs no network to
    *read*, and the declared-use gate still applies — the terms were accepted when the snapshot was
    built, and using it without a declaration is the same act.

    **Finding a snapshot, though, was the gap (RM38).** The builder shipped a release ahead of any
    plumbing: there was no `locations` resolver and no `ensure_*`, so with no explicit `snapshot=` this
    pass skipped itself and said so — which on a hosted deployment is the check simply never running.
    The chain now is: explicit path → resolved cache → provisioned from HuggingFace. The last step is
    what `offline` turns off, and it is why this pass grew an `offline` parameter it was previously
    right not to have: it now has something to decline to do.

    Unlike `pgx`, there is no live fallback and there cannot be — `api.pharmgkb.org` was retired on
    2026-07-20 — which is exactly why provisioning is automatic here and a fallback elsewhere.
    """
    require_species(spec_dir, pass_name=enrich_clinpgx.__name__)
    spec_dir = Path(spec_dir)
    result = ClinPgxResult(mode=mode, declared_use=declared_use)

    pharm_path = spec_dir / "pharm_variants.csv"
    if not pharm_path.exists():
        result.warnings.append("ClinPGx cross-check skipped: the module carries no pharm_variants.csv.")
        # **Not attested, and this is the one skip that must not be.** The others say "this check
        # applies to your module and did not run"; this one says the check does not apply at all, and
        # a module with no PGx table has no claim for it to have an opinion about. Recording it would
        # mine a nonce and create a `verification.json` on a module that never asked for one — a
        # file-creating side effect on a path that otherwise does nothing. `nothing_to_check` stays
        # reachable for a table that is present with no row in scope, which is a real answer.
        result.not_checked = "nothing_to_check"
        return result
    authored, errors, _ = load_csv_rows(pharm_path, PharmVariantRow, "pharm_variants.csv")
    if errors:
        raise ClinPgxEnrichmentError(f"pharm_variants.csv is invalid: {errors[0]}")

    declared_use, declared_from = effective_declared_use(spec_dir, CLINPGX_TERMS, declared_use)  # S105
    reason = check_declared_use(CLINPGX_TERMS, declared_use)  # raises on `commercial`
    if declared_from is not None:
        result.warnings.append(
            f"clinpgx: use {declared_use!r} read from {declared_from}, recorded by an earlier run; pass --use "
            f"to declare otherwise."
        )
    if reason is not None:
        result.warnings.append(reason)
        logger.warning("%s", reason)
        # `not_permitted`, never `offline`: what clears this is a *declaration*, not egress, and a
        # reader sent looking for a network problem would find none.
        result.not_checked = "not_permitted"
        return _attest(result, spec_dir, write=write)

    try:
        reference = Path(snapshot) if snapshot is not None else resolve_clinpgx_reference()
        if reference is None and not offline and download:
            # Same shape as `enrich()`: provision only when the local resolve came back empty, and degrade
            # to the honest skip on failure rather than raising — a snapshot that cannot be fetched is not
            # a finding about the module.
            try:
                reference = ensure_clinpgx_snapshot()
            except LaneInspectionError:
                raise
            except Exception as exc:
                logger.info("Could not provision the ClinPGx snapshot (%s).", exc)
                reference = None
    except LaneInspectionError as exc:
        result.warnings.append(f"ClinPGx snapshot could not be read: {exc}")
        result.not_checked = could_not_ask_reason(exc)
        return _attest(result, spec_dir, write=write)
    if reference is None:
        result.warnings.append(
            "ClinPGx cross-check skipped: no snapshot available"
            + (" and --offline" if offline else "")
            + ". Build one with `just-dna-enricher clinpgx build --out <dir>`, or point at it with "
            "$JUST_DNA_CLINPGX_CACHE."
        )
        result.not_checked = "offline" if offline else "no_reference"
        return _attest(result, spec_dir, write=write)

    snapshot_rows, release = load_snapshot(reference)
    result.dataset = release.dataset

    # **The third instance of RM4's tautology, and the one whose marker was already being written**
    # (RM73). `clinpgx_draft` copies `evidence_level` straight out of this snapshot and stamps the
    # release onto the licence row; this check then compares that very column against the same
    # snapshot. The label had been recorded since 0.5.1 and read by nothing. Same conjunction as
    # `clinical.tautology_reason`: this release **and** an unmoved digest, either half missing runs
    # the check in full.
    recorded = [
        row
        for row in read_sources_file(spec_dir)
        if row.source == CLINPGX_TERMS.source and row.layer == "annotation"
    ]
    draft = draft_check(
        spec_dir, CLINPGX_TERMS.source, recorded, result.dataset, error=ClinPgxEnrichmentError
    )
    if draft.tautology:
        note = (
            f"ClinPGx evidence-level check not run: this module's licence row records that these "
            f"annotations were drafted from {result.dataset}, the snapshot this check reads, and "
            f"every authored evidence_level still hashes to what the drafter wrote — so each is a "
            f"copy of the value it would be compared against. Edit any of them and it runs again."
        )
        result.warnings.append(note)
        logger.info("%s", note)
        result.not_checked = "tautology"
        return _attest(result, spec_dir, write=write)

    # RM725: use the compiler's positional fill on copies. It considers the stated allele
    # when an rsID has several loci. Never lend one row's placement to another, or let a
    # filled rsID bring a coordinate-only subject into this check.
    try:
        build = spec_genome_build(spec_dir)
    except EnrichmentError:
        # This pass also accepts unfinished specs. An unreadable build licenses no
        # new reading of a bare allele, but ordinary genotype comparisons still run.
        build = None
    overrides, overlay_errors, _ = load_overlay(spec_dir)
    placements = None
    if build is not None and not overlay_errors:
        injected = read_resolution(spec_dir, overrides, resolve=True, genome_build=build, strict=False)
        if not injected.errors:
            placements = injected.table

    ordinary = _Index()
    # Only index a second reading for the rsIDs that need it. Even a lookup by
    # accession alone must not apply this locus's ploidy to another rsID.
    haploid: defaultdict[KeyRsid, _Index] = defaultdict(_Index)
    indices = [ordinary] * len(authored)
    for position, row in enumerate(authored):
        if not row.rsid or build is None or placements is None:
            continue
        placed = row
        if placements:
            placed = row.model_copy()
            fill = resolve_positional_rows([placed], placements, build)
            if fill.contradicted or fill.undecided:
                continue
        if placed.start is None:
            continue
        if placed.chrom == "MT" or (
            placed.chrom == "Y"
            and in_pseudoautosomal_region(placed.chrom, placed.start, build=build) is False
        ):
            indices[position] = haploid[key_rsid(row.rsid)]

    # Index the snapshot. Drugs are `;`-separated upstream, so the cell is exploded — a row about
    # "simvastatin;simvastatin acid" is about both.
    #
    # **(rsid, drug, genotype) is NOT unique and keying on it alone produces false conflicts.** One
    # variant and one drug carry several distinct annotations: rs4149056 + simvastatin is
    # Metabolism/PK at 1A, Efficacy at 3 *and* Toxicity at 1A, each with the same three genotypes.
    # Comparing an authored Efficacy row against whichever annotation happened to be indexed first
    # reported all three of this example's correctly-authored levels as stale. So the annotation id
    # is the primary key, the category is the secondary one, and the bare triple is a last resort
    # that reports ambiguity instead of guessing.
    levels_by_annotation: dict[str, set[str]] = {}
    deletion_annotations: set[str] = set()
    bases_by_annotation: dict[str, set[str]] = {}
    for annotation in snapshot_rows:
        rsid, level = annotation["rsid"], annotation["evidence_level"]
        if not rsid or not level:
            continue
        if accession := annotation["annotation_id"]:
            levels_by_annotation.setdefault(accession, set()).add(level)
            # Since RM712, _normalize_genotype sorts whole alleles and preserves the
            # order of bases within each. A direct key still cannot match an unanchored
            # DEL to an anchored call. Keep the siblings' allele boundaries and base
            # order so _fits_deletion can strip the anchor and test a rotation (RM703).
            parts = [token.strip().upper() for token in (annotation["genotype"] or "").split("/")]
            if "DEL" in parts:
                deletion_annotations.add(accession)
            # A mixed sibling states the bases in either order (DEL/T or T/del).
            # A homozygous sibling can state them too, as CTT/CTT or compact TT.
            if len(parts) == 1 and len(parts[0]) == 2:
                parts = list(parts[0])
            if len(parts) == 2 and ("DEL" in parts or parts[0] == parts[1]):
                bases = parts[1] if parts[0] == "DEL" else parts[0]
                if bases and set(bases) <= NUCLEOTIDES:
                    bases_by_annotation.setdefault(accession, set()).add(bases)
        # An unreadable call still witnesses the accession. Never index it under a missing genotype.
        for is_haploid, index in ((False, ordinary), (True, haploid.get(key_rsid(rsid)))):
            if index is None:
                continue
            genotype = _normalize_genotype(annotation["genotype"], clinpgx=True, haploid=is_haploid)
            if genotype is None:
                continue
            category = _normalize_category(annotation["phenotype_category"])
            index.by_annotation.setdefault((annotation["annotation_id"], genotype), level)
            for drug in MULTI_SEP.split(annotation["drugs"] or ""):
                drug = drug_key(drug)
                if not drug:
                    continue
                index.by_category.setdefault((rsid, drug, genotype, category), level)
                index.by_triple.setdefault((rsid, drug, genotype), set()).add(level)

    cited_misses: list[str] = []
    uncited_misses: list[str] = []
    drafted_copies = 0 if draft.known else None
    for row, copied, index in zip(authored, draft.copies, indices, strict=True):
        if not row.rsid or not row.evidence_level:
            continue
        if copied is True and drafted_copies is not None:
            drafted_copies += 1
            continue
        # Counted here rather than as `len(authored)`: a row with no level makes no claim to check, and
        # the denominator must be claims compared. The ambiguous-annotation branch below `continue`s
        # *after* this increment on purpose — that row was looked up and the answer was "cannot tell",
        # which is a comparison that ran and settled nothing, not one that never happened.
        result.compared += 1
        by_annotation, by_category, by_triple = index.by_annotation, index.by_category, index.by_triple
        drug, genotype = drug_key(row.drug), _normalize_genotype(row.genotype, clinpgx=False)
        category = _normalize_category(row.phenotype_category)
        reported: str | None = None
        if row.annotation_id and row.annotation_id not in levels_by_annotation:
            # RM297: the row cites a record this snapshot does not hold. Falling through compared it
            # against another annotation that happened to share its category (S122: a withdrawn 1A
            # read as "ClinPGx says 3") — so the lookup stops here and says what is held instead.
            result.withheld.append(
                WithheldLevel(
                    CLINPGX_ANNOTATION_NOT_IN_SNAPSHOT,
                    row.rsid,
                    row.drug,
                    row.genotype,
                    row.evidence_level,
                    row.annotation_id,
                    _held(by_category, by_triple, row.rsid, drug, genotype, category),
                )
            )
            continue
        if row.annotation_id:
            reported = by_annotation.get((row.annotation_id, genotype))
            # RM533: the drafter spells del in the local deletion's frame. The citation
            # identifies the level even when the spelling changes. Never index that spelling
            # for uncited rows: the mirrored insertion can have the very same genotype.
            if reported is None and row.annotation_id in deletion_annotations:
                # A neighbouring annotation cannot supply the missing genotype for
                # this citation, even if it shares the drug and category.
                if not _fits_deletion(
                    row.genotype, deleted_bases=bases_by_annotation.get(row.annotation_id, set())
                ):
                    subject = f"{row.rsid} + {row.drug}"
                    result.unmatched.append(subject)
                    cited_misses.append(subject)
                    continue
                levels = levels_by_annotation[row.annotation_id]
                if len(levels) > 1:
                    result.warnings.append(
                        f"{row.rsid} + {row.drug} [{row.genotype}]: ClinPGx annotation "
                        f"{row.annotation_id} has multiple evidence levels ({len(levels)}: "
                        f"{examples(sorted(levels))}). This genotype has no direct match, "
                        "so its level was not checked."
                    )
                    continue
                (reported,) = levels
        if reported is None and category is not None:
            reported = by_category.get((row.rsid, drug, genotype, category))
        if reported is None:
            levels = by_triple.get((row.rsid, drug, genotype), set())
            if len(levels) > 1:
                # Several annotations, no way to tell which this row is about. Saying "stale" here
                # would be a coin flip; say what is actually known instead.
                result.warnings.append(
                    f"{row.rsid} + {row.drug} [{row.genotype}]: ClinPGx has {len(levels)} "
                    f"annotations at levels {sorted(levels)} and this row names no "
                    f"phenotype_category or annotation_id, so its level was not checked."
                )
                continue
            reported = next(iter(levels), None)
        if reported is None:
            subject = f"{row.rsid} + {row.drug}"
            result.unmatched.append(subject)
            misses = cited_misses if row.annotation_id else uncited_misses
            misses.append(subject)
            continue
        if reported == row.evidence_level:
            continue
        if not row.annotation_id:
            # The row claimed no record, so the category/triple match is a neighbour, not a citation:
            # reported in both modes, never refused (RM297). A cited id present without this genotype
            # keeps the fall-through into `conflicts` below, as before.
            result.withheld.append(
                WithheldLevel(
                    CLINPGX_LEVEL_DIFFERS_FROM_UNCITED,
                    row.rsid,
                    row.drug,
                    row.genotype,
                    row.evidence_level,
                    None,
                    (reported,),
                )
            )
            continue
        result.conflicts.append(
            EvidenceConflict(row.rsid, row.drug, row.genotype, row.evidence_level, reported)
        )

    for conflict in result.conflicts:
        logger.warning("ClinPGx evidence-level difference — %s", conflict)
    for withheld in result.withheld:
        result.warnings.append(str(withheld))
        logger.warning("ClinPGx evidence level not compared — %s", withheld)
    # A cited id is present at this point. The curator explanation applies only
    # to a row claiming no citation, even when both kinds of miss occur together.
    for kind, misses, explanation in (
        ("cited", cited_misses, ""),
        (
            "uncited",
            uncited_misses,
            " A miss is not a defect — the snapshot is a point-in-time slice and a curator may annotate what ClinPGx has not.",
        ),
    ):
        if misses:
            result.warnings.append(
                f"{len(misses)} {kind} authored annotation(s) have no matching genotype in the ClinPGx snapshot "
                f"for the stated variant and drug: {examples(sorted(set(misses)))}.{explanation}"
            )

    # Strict refuses a *stale* level, because that is a currency fact rather than an opinion — and only
    # one reached through the row's own citation. `withheld` never refuses (RM297).
    if mode == "strict" and result.conflicts:
        raise ClinPgxEnrichmentError(
            f"strict: {len(result.conflicts)} authored evidence level(s) disagree with ClinPGx "
            f"({result.conflicts[0]}). An evidence level is ClinPGx's own metadata about its own "
            f"annotation, so a difference means the module is stale."
        )

    # The licence hash comes from the snapshot's release.json, which the builder took from the
    # LICENSE.txt inside the very archive the data came from.
    source_row = CLINPGX_TERMS.row("annotation", declared_use=declared_use, dataset=result.dataset)
    recorded_hash = release.license_sha256
    if recorded_hash:
        source_row = source_row.model_copy(update={"license_sha256": recorded_hash})
    result.rows = [source_row]

    if write:
        merge_sources_file(result.rows, spec_dir, error=ClinPgxEnrichmentError)
    return _attest(
        result, spec_dir, write=write, drafted_copies=drafted_copies, legacy_note=draft.legacy_note
    )


def _held(
    by_category: dict[tuple[str, str, str | None, str | None], str],
    by_triple: dict[tuple[str, str, str | None], set[str]],
    rsid: str,
    drug: str,
    genotype: str | None,
    category: str | None,
) -> tuple[str, ...]:
    """What the snapshot carries at a row's (rsid, drug, genotype): its category's level when the row
    states a category the snapshot has there, otherwise every level at the triple, sorted."""
    if category is not None and (rsid, drug, genotype, category) in by_category:
        return (by_category[(rsid, drug, genotype, category)],)
    return tuple(sorted(by_triple.get((rsid, drug, genotype), set())))


def _withheld_detail(withheld: list[WithheldLevel]) -> str | None:
    """The withheld findings grouped by code, for the record's `detail`; `None` when there are none,
    so a run with nothing withheld writes the record it always wrote."""
    parts = []
    for code in sorted(VALID_CLINPGX_WITHHELD_CODES):
        group = [w for w in withheld if w.code == code]
        if group:
            named = examples([f"{w.rsid} + {w.drug}" for w in group])
            parts.append(f"{len(group)} {code}: {named}")
    if not parts:
        return None
    return "; ".join(parts) + " (counted as findings, never refused under strict)"


def _attest(
    result: ClinPgxResult,
    spec_dir: Path,
    *,
    write: bool,
    drafted_copies: int | None = None,
    legacy_note: str | None = None,
) -> ClinPgxResult:
    """Record what this pass checked into `verification.json`, then hand the result back.

    Called on **every** return path including the skips, which is the whole point: a pass that records
    its findings and stays silent about not having run leaves the manifest unable to tell the two apart
    — the defect RM45 exists to close, and a skip is the case it closes.

    Not called on the `strict` refusal, and that is deliberate rather than an omission: that path
    raises, so the run produced no artifact to attest, and writing an attestation on the way out of a
    failure would leave a record of a check beside a module the author is about to change.
    """
    record = (
        skipped(
            "pgx_evidence_level",
            result.not_checked,
            detail=result.warnings[-1] if result.warnings else None,
            source="clinpgx",
        )
        if result.not_checked is not None
        else ran(
            "pgx_evidence_level",
            subjects=result.compared,
            drafted_copies=drafted_copies,
            # RM297 moved rows out of `conflicts` without making them any less a disagreement, so the
            # published count stays what it was for an unchanged module.
            findings=len(result.conflicts) + len(result.withheld),
            source="clinpgx",
            release=result.dataset,
            detail="; ".join(part for part in (_withheld_detail(result.withheld), legacy_note) if part)
            or None,
        )
    )
    if write:
        record_verification([record], spec_dir, error=ClinPgxEnrichmentError)
    return result
