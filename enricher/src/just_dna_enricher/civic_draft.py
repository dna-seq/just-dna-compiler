"""Draft `direction`-axis rows from the CIViC snapshot (RM152).

**The axis is `direction`, not `clin_sig`, and that is the whole reason this provider exists.** S84
proposed CIViC as a clinical-significance authority and the measurement refused it: of CIViC's 3,103
germline evidence items, five carry an ACMG tier this format can receive and **zero** are benign-class,
so a clinical-significance disagreement is unsayable. What the same measurement found is 1,458 germline
items on `Predisposition`/`Protectiveness` — this format's `direction` (`risk`/`protective`). RM152
rejected a drafter partly because it would "write rows whose significance column is empty"; that is
true of `clin_sig`, where 812 germline items are `NA`, and **false** of `direction`, where the `NA`
count is zero. The rejection was measured on the axis the report aimed at rather than the one that
survives, which is why this provider is that one.

**A flag on the existing command, never a second command** — `draft-panel --source civic`, the shape
`--source pubmind` set. A separate command is for a provider writing *different tables*; this writes
the ones every panel draft writes.

**It reads the snapshot and never the network.** `civic build` pins a dated release; this reads its
parquet. That keeps the acquisition gate where it belongs and means a draft is reproducible from a
named dataset rather than from whatever the API served that afternoon (`@currency-asks-the-source-not-the-cache`).

**The skip guard is derived from `VariantRow`, never restated beside it.** This is a recorded scar:
`pgx_draft` restated the rule as "no rsID *and* no position" while the model wants rsID **or**
chrom+start, and `draft --gene CYP2C9` died on an unhandled pydantic error. CIViC supplies a live
example of the shape that kills a restated guard — variant 1770 carries a build and a `start` and a
`referenceBases` with **no chromosome**, which passes any "has a position?" test and is not a position.
So the guard here asks the model, and the model's refusal is the answer.

**A contested variant is withheld, never resolved.** Where CIViC's own evidence puts a variant in both
camps, picking one is `mode()` over an unsorted group. The rows stay in the snapshot, the variant gets
no drafted row, and the count is reported.

**Every excluded row is counted in the RESULT, not in this docstring.** That was the reporter's own
objection to a drafter and it is correct: a filter whose scope is narrower than its name hides what it
removed. The snapshot already counted the somatic majority; this counts what it withholds on top.
"""

import csv
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import polars as pl
from just_dna_compiler.draft import DraftReport, PartialRow, append_partial_rows, partial_signature
from just_dna_format.alleles import trim_allele
from just_dna_format.derive import stat_significance_from_state
from just_dna_format.keys import cell_key
from just_dna_format.snapshot import SnapshotRelease, read_release
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.spelling import fold_chrom, gene_key
from just_dna_format.vrs import UnsupportedBuildError, refget_accession

from just_dna_enricher.civic_build import CIVIC_PARQUET
from just_dna_enricher.civic_identities import CIVIC_NAME_IDENTITIES
from just_dna_enricher.civic_refutation import CIVIC_REFUTES
from just_dna_enricher.clingen_allele import ClingenAlleleClient, anchor_indel
from just_dna_enricher.drafting import DRAFT_PROVIDERS, licence_commit, record_draft_provenance
from just_dna_enricher.drafting import identity_refused_by_model as scaffold_identity_refused
from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import LaneInspectionError, is_directory, readable_file
from just_dna_enricher.licensing import CIVIC_TERMS, CLINGEN_ALLELE_REGISTRY_TERMS
from just_dna_enricher.locations import resolve_civic_reference
from just_dna_enricher.parquet_reads import SnapshotRow, _integer_cell, _required_text, _text_cell
from just_dna_enricher.pass_species import _require_species
from just_dna_enricher.resolver import _typed_rows_connection
from just_dna_enricher.sequences import (
    SequenceProxy,
    _Allele,
    _event_spellings,
    _indel_payload,
    _left_align,
    _WindowReader,
    held_by_one_run,
)
from just_dna_enricher.verification import examples

#: This provider's registry entry — `match_on`, table and kind, held once (RM228).
_PROVIDER = DRAFT_PROVIDERS["civic"]

logger = logging.getLogger(__name__)

CIVIC_SOURCE = CIVIC_TERMS.source
CIVIC_LABEL = "CIViC"


class CivicDraftError(RuntimeError):
    """The draft cannot run: no snapshot, or one that is present and will not answer."""


#: Why a snapshot row got no authored row. Walked, so the accounting equality can be stated over it
#: rather than over a hand-kept sum (`@registry-completeness`).
CIVIC_WITHHELD_REASONS: tuple[str, ...] = (
    # The source refuted a predisposition claim rather than making one. `direction` is withheld in the
    # snapshot for this row, and a row with no axis value is not a row this provider can author.
    "refutation_states_no_direction",
    # CIViC's own evidence puts this variant in both camps. Kept in the snapshot, withheld here:
    # choosing between them is the weighting model this workspace has declined to invent.
    "contested_variant",
    # The cells CIViC published do not satisfy `VariantRow`'s own identification rule. Asked of the
    # model rather than restated — see the module docstring.
    "identity_refused_by_model",
    # The requested gene filter did not name this row's gene.
    "gene_not_requested",
    # The registry states a one-sided indel and the reference base that would anchor it could not be
    # read (offline, or the sequence service was unreachable). Nobody-asked about the ANCHOR, not
    # about the allele: the registry answered, and a later run with sequence access places the row.
    "anchor_base_unreadable",
    # The row's only route to an identity is a ClinGen CAID and the registry was not consulted —
    # `--offline`, or a lookup that failed. **Nobody-asked, never an absence**: the variant is not
    # unplaceable, it is unplaced, and next run may place it.
    "caid_unresolved",
    # The registry answered and holds no rs-number and no GRCh38 substitution for this CAID. An
    # established absence, and a different fact from the one above.
    "caid_no_identity",
)


@dataclass
class CivicDraftResult:
    """What a CIViC draft did — and, in equal detail, what it did not write."""

    reports: list[DraftReport] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    #: Keyed by `CIVIC_WITHHELD_REASONS`, every member present so a zero is a measured zero.
    withheld: dict[str, int] = field(default_factory=dict)
    #: Snapshot rows the gene filter admitted, before any withholding.
    candidates: int = 0
    #: CAID-only rows the registry placed, and how — the recovery this pass exists for.
    caid_resolved_by_rsid: int = 0
    caid_resolved_by_coordinate: int = 0
    #: One-sided indels the registry stated and a reference base placed, VCF/Picard left-aligned.
    caid_anchored_indels: int = 0
    dataset: str | None = None
    skipped: bool = False
    #: RM170 — rows this run **wrote** whose variant the same snapshot also refutes, as
    #: `(variant name, supporting EIDs, refuting EIDs with their statuses)`. Not a `withheld` member:
    #: nothing was withheld, and the accounting equality over `withheld` counts rows that were not
    #: written. The author is told, and the row stands.
    refuted_beside_claim: list[tuple[str, str, str]] = field(default_factory=list)
    #: The basis the snapshot was built on. Part of the warning rather than beside it: every
    #: assert-and-refute pair in CIViC rests on submitted content, so on the `accepted` basis this list
    #: is empty by construction and a silent run would read as clear water.
    refutation_basis: str | None = None
    #: Additional evidence items represented by a shared variant row, including on re-draft.
    folded_variants: int = 0
    #: Additional evidence items represented by a shared (rsid, pmid) row.
    folded_studies: int = 0

    @property
    def added(self) -> int:
        """Rows added across every table this run wrote — variants *and* their studies."""
        return sum(len(report.added) for report in self.reports)

    def added_for(self, csv_name: str) -> int:
        return sum(len(r.added) for r in self.reports if r.csv_name == csv_name)

    def outcome_for(self, csv_name: str, outcome: str) -> int:
        """How many rows of one table landed in this DraftReport outcome."""
        return sum(len(getattr(r, outcome)) for r in self.reports if r.csv_name == csv_name)

    def accounts_for_every_candidate(self) -> bool:
        """Every admitted row is either drafted, already there, refused, or withheld by name.

        An equality, not a floor. A provider that quietly drops a row it cannot handle looks exactly
        like one with nothing to say about it, and the difference is the whole of what a drafted
        module's author needs to know. `invalid` is inside the sum rather than outside it: a row the
        table refused is still a row this pass has to account for.
        """
        # Every offered variant has one outcome, including an invalid or repeated partial.
        # Studies cite the same items again, so only variant folds belong in the equality.
        landed = sum(len(r.outcomes) for r in self.reports if r.csv_name == _PROVIDER.table)
        withheld = sum(v for k, v in self.withheld.items() if k != "gene_not_requested")
        return self.candidates == landed + self.folded_variants + withheld


def _snapshot_rows(reference: Path) -> list[SnapshotRow]:
    """Every row of the CIViC snapshot parquet, as plain dicts.

    Polars comes with the compiler, so a reader needs no builder extras.
    The whole snapshot is small (hundreds of rows), so there is nothing to stream.
    """
    parquet = reference / "data" / CIVIC_PARQUET if is_directory(reference, CivicDraftError) else reference
    if not readable_file(parquet, CivicDraftError):
        raise CivicDraftError(
            f"no CIViC snapshot at {parquet}. Build one with `just-dna-enricher civic build "
            f"--release <date>`, or point at an existing one with $JUST_DNA_CIVIC_CACHE."
        )
    return pl.read_parquet(parquet).to_dicts()


# ── the keyed functions (0.9, RM431 ask 5) ──────────────────────────────────────────────────────
#
# Beside the raising reader, with its semantics: a lookup that cannot read the snapshot raises
# `CivicDraftError` saying what it could not read, never an empty answer. The refutation check keeps its
# own skipping reader (`civic_refutation.civic_snapshot_rows`). Read in duckdb (a runtime pass,
# `@duckdb-vs-polars`), one SQL body per key over a connection exposing `civic`: the local reader runs it
# over the snapshot's parquet, and a remote answer's rows (`remote.RemoteSnapshots.lookup`, table
# `REMOTE_CIVIC_TABLE`) run it through `_genes_from_rows` / `_rsids_from_rows`.

#: The snapshot's columns, in the builder's order and typed for a remote answer's rows. Held equal to
#: `civic_build._polars_schema()` by a test rather than derived from it: that schema is polars', which a
#: reader of a built snapshot does not import.
_CIVIC_COLUMNS: tuple[tuple[str, str], ...] = (
    ("chrom", "VARCHAR"),
    ("start", "BIGINT"),
    ("ref", "VARCHAR"),
    ("alt", "VARCHAR"),
    ("rsid", "VARCHAR"),
    ("allele_registry_id", "VARCHAR"),
    ("identity_derivation", "VARCHAR"),
    ("direction", "VARCHAR"),
    ("significance_raw", "VARCHAR"),
    ("evidence_direction_raw", "VARCHAR"),
    ("variant_id", "BIGINT"),
    ("variant_name", "VARCHAR"),
    ("gene", "VARCHAR"),
    ("evidence_id", "BIGINT"),
    ("molecular_profile_id", "BIGINT"),
    ("evidence_molecular_profile_id", "BIGINT"),
    ("evidence_molecular_profile_name", "VARCHAR"),
    ("evidence_level", "VARCHAR"),
    ("rating", "BIGINT"),
    ("variant_origin", "VARCHAR"),
    ("pmid", "VARCHAR"),
    ("disease", "VARCHAR"),
    ("doid", "VARCHAR"),
    ("civic_grch37_chrom", "VARCHAR"),
    ("civic_grch37_start", "BIGINT"),
    ("evidence_status", "VARCHAR"),
)
#: The table a remote route names for the snapshot (`remote.table_name` of `data/civic.parquet`).
REMOTE_CIVIC_TABLE = "civic"
#: How `lookup_genes` compares a gene with the `gene` cell, on every route: the whole cell, by `gene_key`
#: (`key_compare.KEY_COMPARES`, which the holder reads too, so the two routes cannot compare apart).
_GENE = lane_compare("civic", REMOTE_CIVIC_TABLE, "gene")
#: How `lookup_rsids` compares an rsID with the `rsid` cell, on every route: the key read as an rsID
#: (`RS334` and `334` are `rs334`), the cell whole (`key_compare.KEY_COMPARES`, which the holder reads too).
_RSID = lane_compare("civic", REMOTE_CIVIC_TABLE, "rsid")


def _civic_connection(reference: Path) -> duckdb.DuckDBPyConnection:
    """A connection exposing the snapshot as `civic`, or `CivicDraftError` naming what could not be read."""
    reference = Path(reference)
    parquet = reference / "data" / CIVIC_PARQUET if is_directory(reference, CivicDraftError) else reference
    if not readable_file(parquet, CivicDraftError):
        raise CivicDraftError(
            f"no CIViC snapshot at {parquet}. Build one with `just-dna-enricher civic build "
            f"--release <date>`, or point at an existing one with $JUST_DNA_CIVIC_CACHE."
        )
    con = duckdb.connect(":memory:")
    try:
        # A local path from the caller's own cache, quoted defensively: a view cannot bind a parameter.
        quoted = str(parquet).replace("'", "''")
        con.execute(f"CREATE VIEW civic AS SELECT * FROM read_parquet('{quoted}')")
        con.execute("SELECT * FROM civic LIMIT 0")
    except duckdb.Error as exc:
        con.close()
        raise CivicDraftError(f"the CIViC snapshot at {parquet} could not be read: {exc}") from exc
    return con


def _select_civic(con: duckdb.DuckDBPyConnection, where: str, params: Sequence[object]) -> list[SnapshotRow]:
    """The snapshot's rows matching `where`, every column, in one total order both routes reproduce."""
    names = ", ".join(f'"{name}"' for name, _ in _CIVIC_COLUMNS)
    cursor = con.execute(f"SELECT {names} FROM civic WHERE {where} ORDER BY ALL", params)
    columns = [d[0] for d in cursor.description]
    return [dict(zip(columns, values, strict=True)) for values in cursor.fetchall()]


def _genes_over(con: duckdb.DuckDBPyConnection, genes: Sequence[str]) -> dict[str, list[SnapshotRow]]:
    """`lookup_genes`' query over a connection exposing `civic`: the one copy."""
    asked = _GENE.spellings(genes)
    if not asked:
        return {}
    rows = _select_civic(con, _GENE.predicate("gene"), [_GENE.parameter(sorted(asked))])
    answer: dict[str, list[SnapshotRow]] = {}
    for row in rows:
        for spelling in (s for key in _GENE.members(row["gene"]) for s in asked.get(key, ())):
            answer.setdefault(spelling, []).append(dict(row))
    return {gene: answer[gene] for spellings in asked.values() for gene in spellings if gene in answer}


def lookup_genes(reference: Path, genes: Sequence[str]) -> dict[str, list[SnapshotRow]]:
    """A gene → every row the CIViC snapshot holds for it, as plain dicts (RM431).

    Compared as every gene selector here compares (`gene_key`: case and surrounding space do not make two
    genes) and keyed as asked. Each row is the snapshot's own columns, every one of them, in one total
    order. A gene the snapshot holds nothing for is not a key. A snapshot that is absent or cannot be read
    raises `CivicDraftError` naming it, never an empty answer. Read-only, and it never fetches.
    """
    if not any(gene.strip() for gene in genes):
        return {}
    con = _civic_connection(reference)
    try:
        return _genes_over(con, genes)
    finally:
        con.close()


def _genes_from_rows(
    rows: Sequence[Mapping[str, object]], genes: Sequence[str]
) -> dict[str, list[SnapshotRow]]:
    """`lookup_genes`' answer over a remote answer's rows of `REMOTE_CIVIC_TABLE`."""
    con = _typed_rows_connection(("civic", _CIVIC_COLUMNS, rows))
    try:
        return _genes_over(con, genes)
    finally:
        con.close()


def _rsids_over(con: duckdb.DuckDBPyConnection, rsids: Sequence[str]) -> dict[str, list[SnapshotRow]]:
    """`lookup_rsids`' query over a connection exposing `civic`: the one copy."""
    asked = _RSID.spellings(rsids)
    if not asked:
        return {}
    # Each key read as `_RSID` reads it, then the cell compared whole with `IN`, which prunes row groups.
    tokens = _RSID.parameter(list(asked))
    rows = _select_civic(con, f"rsid IN ({', '.join('?' for _ in tokens)})", tokens)
    answer: dict[str, list[SnapshotRow]] = {}
    for row in rows:
        for spelling in asked[str(row["rsid"])]:
            answer.setdefault(spelling, []).append(dict(row))
    return {rsid: answer[rsid] for spellings in asked.values() for rsid in spellings if rsid in answer}


def lookup_rsids(reference: Path, rsids: Sequence[str]) -> dict[str, list[SnapshotRow]]:
    """An rsID → every row the CIViC snapshot holds under it, as plain dicts (RM431).

    The rsID is compared as the snapshot spells it (lower case, `rs` prefixed) and keyed as asked; about
    a third of CIViC's germline rows carry none, so an absent key is not an absent variant. A snapshot that
    is absent or cannot be read raises `CivicDraftError`. Read-only, and it never fetches.
    """
    if not any(rsid.strip() for rsid in rsids):
        return {}
    con = _civic_connection(reference)
    try:
        return _rsids_over(con, rsids)
    finally:
        con.close()


def _rsids_from_rows(
    rows: Sequence[Mapping[str, object]], rsids: Sequence[str]
) -> dict[str, list[SnapshotRow]]:
    """`lookup_rsids`' answer over a remote answer's rows of `REMOTE_CIVIC_TABLE`."""
    con = _typed_rows_connection(("civic", _CIVIC_COLUMNS, rows))
    try:
        return _rsids_over(con, rsids)
    finally:
        con.close()


def _release_payload(reference: Path | None) -> SnapshotRelease:
    """A snapshot's own `release.json`, or an empty record when there is none or it cannot be read.

    One reader for both keys this module wants — `dataset` and `status_basis` — because the path rule
    (a directory means the snapshot root, a file means the parquet two levels down) is the sort of
    thing that gets copied and then diverges.
    """
    if reference is None:
        return SnapshotRelease()
    root = reference if is_directory(reference, CivicDraftError) else reference.parent.parent
    return read_release(root) or SnapshotRelease()


def civic_dataset_label(reference: Path | None) -> str | None:
    """The snapshot's `dataset`, or `None` when there is no snapshot or it names none.

    `None` is an unknown release, never a fabricated one — the same answer the sibling labels give.
    """
    return _release_payload(reference).dataset


def identity_refused_by_model(cells: Mapping[str, object]) -> str | None:
    """`None` when `VariantRow` accepts these identity cells, else the model's own complaint.

    Thin wrapper over `drafting.identity_refused_by_model`, kept because this name is what the
    withheld-reason vocabulary and this module's tests both use. The implementation moved to the
    scaffold in RM228, and with it went **the message parsing**: this function used to branch on
    `"identifier" in message or "positional" in message or "chrom" in message`, consuming pydantic's
    rendered text as an API — a string that moves on a dependency bump with nothing to notice. The
    probe now pre-fills every non-identity field with values the model is known to accept, so any
    `ValidationError` reaching it **is** an identity refusal and no inspection is needed.
    """
    return scaffold_identity_refused(VariantRow, cells, _PROVIDER.table)


#: Matched on the identity columns rather than the natural key, because `genotype` is the placeholder:
#: a re-run after the author fills it must report `already_present`, not append the stub again.
#:
#: **Constant across the batch, and it has to be.** A first version computed it per row from whichever
#: identity cells that row carried, which is wrong in a way that only shows on the second lap:
#: `append_partial_rows` builds its covered-set from the FIRST partial's `match_on` and compares every
#: signature against it, so a batch mixing arities can never match and re-adds those rows every run.
#: The same five columns `clinvar_draft` uses, with empty cells comparing as empty.
_MATCH_ON: tuple[str, ...] = _PROVIDER.match_on

#: The cells of that key that spell the allele, which an indel may state several ways (RM570). Derived from
#: the registry's key, never listed beside it.
_SPELLING_COLUMNS: tuple[str, ...] = tuple(col for col in _MATCH_ON if col != "rsid")


def trait_curie(doid: str | None) -> str | None:
    """CIViC's bare Disease Ontology number as an ontology CURIE, or `None`.

    **`trait_efo_id` is not an EFO-only column**, and reading the name as though it were is a mistake
    this provider made once. The field takes any ontology CURIE — its own description says
    "EFO/MONDO/OBA/HP", the validator accepts any `PREFIX:LOCAL` token, and cells are multi-valued —
    so `DOID:1612` belongs in it. The first version of this provider put the DOID in `conclusion`
    prose instead, reasoning that a DOID in an EFO column would be a wrong identifier; the premise was
    false, and the effect was to bury a structured id nothing could join on. Every CIViC germline
    direction row carries a DOID, so the cost was the whole column.

    CIViC publishes the number bare (`1612`), which is not a CURIE; the prefix is added here rather
    than stored upstream, because a bare integer in this column would fail the validator and a reader
    cannot tell which ontology it came from.
    """
    doid = (doid or "").strip()
    return f"DOID:{doid}" if doid else None


def _evidence(row: SnapshotRow) -> str:
    """Keep the disease beside its evidence even when a second item names another disease."""
    return (
        f"{row['significance_raw']} / {row['evidence_direction_raw']} "
        f"(evidence level {row['evidence_level']}, rating {row['rating']}; "
        f"evidence {row['evidence_id']}, variant {row['variant_id']}"
        f"{'; ' + _required_text(row['disease']) if row['disease'] else ''})"
    )


def _variant_row(row: SnapshotRow) -> PartialRow:
    """One snapshot row → the authored cells this provider is willing to state.

    `genotype` is stubbed, always. CIViC states which way a variant runs, never which genotype an
    author's module is annotating, and inventing one would be the provider deciding a question only
    the author can (`@placeholder-protects-decision`).

    `state` is filled from `direction` because the two are the same claim at different granularity for
    exactly these two members — and it is filled here rather than derived at compile, because
    `@axes-passthrough` bars the compiler from crossing them. Neither direction states a statistical
    test, so write the same unknown significance that upgrading this state would supply.
    """
    state = "risk" if row["direction"] == "risk" else "protective"
    cells = {
        "rsid": row["rsid"],
        "chrom": row["chrom"],
        "start": row["start"],
        "ref": row["ref"],
        "alts": row["alt"],
        "gene": row["gene"],
        "direction": row["direction"],
        "state": state,
        "stat_significance": stat_significance_from_state(state),
        "phenotype": row["disease"],
        "trait_efo_id": trait_curie(_text_cell(row["doid"])),
        "conclusion": _evidence(row),
    }
    return PartialRow(
        model=VariantRow,
        cells={k: v for k, v in cells.items() if v is not None},
        stubbed=("genotype",),
        match_on=_MATCH_ON,
    )


def _study_row(row: SnapshotRow) -> PartialRow | None:
    """The `(rsid, pmid)` evidence link behind one interpretation, where both halves exist.

    CIViC's per-record provenance is the strongest thing it has: every germline direction item cites a
    real PMID, which is already the shape `studies.csv` wants. `None` where the row carries no rsID —
    `StudyRow` grounds on an identifier, and a study row with no subject grounds nothing.
    """
    if not row["rsid"] or not row["pmid"]:
        return None
    cells = {
        "rsid": row["rsid"],
        "pmid": row["pmid"],
        "trait_efo_id": trait_curie(_text_cell(row["doid"])),
        "conclusion": _evidence(row),
    }
    return PartialRow(
        model=StudyRow,
        cells={k: v for k, v in cells.items() if v is not None},
        stubbed=(),
        match_on=("rsid", "pmid"),
    )


def _fold(partials: Sequence[PartialRow], *, dataset: str | None) -> tuple[list[PartialRow], int]:
    """One row per append key, preserving first appearance and evidence order within each row."""
    groups: dict[tuple[object, ...], list[PartialRow]] = {}
    ordered: list[list[PartialRow]] = []
    for partial in partials:
        key = partial_signature(partial.model, partial.cells, partial.match_on)
        if key not in groups:
            groups[key] = []
            ordered.append(groups[key])
        groups[key].append(partial)

    rows: list[PartialRow] = []
    folded = 0
    for group in ordered:
        first = group[0]
        # Only rows that agree on both cells can share a variant conclusion.
        if first.model is VariantRow and len({(p.cells["direction"], p.cells["state"]) for p in group}) != 1:
            raise CivicDraftError("Cannot fold CIViC evidence that disagrees on direction or state")
        evidence = "; ".join(_required_text(p.cells["conclusion"]) for p in group)
        first.cells["conclusion"] = (
            f"{CIVIC_LABEL}: {evidence} — a curated interpretation recorded as stated, "
            f"on the {dataset or 'unnamed'} release"
        )
        for column, separator in (("trait_efo_id", ";"), ("phenotype", "; ")):
            values = dict.fromkeys(_required_text(p.cells[column]) for p in group if p.cells.get(column))
            if values:
                first.cells[column] = separator.join(values)
        rows.append(first)
        folded += len(group) - 1
    return rows, folded


def _snapshot_status_basis(reference: Path) -> str | None:
    """`status_basis` from the snapshot's own `release.json`, or `None` when it states none."""
    return _release_payload(reference).status_basis


def _note_refuted(result: "CivicDraftResult", row: SnapshotRow, refuting: dict[int, list[str]]) -> None:
    """Record a written row whose variant this snapshot also refutes, once per variant.

    Once per variant rather than once per row: a variant with three supporting items and one
    refutation is one thing an author has to weigh, not three.
    """
    name = str(row["variant_name"] or row["variant_id"])
    if any(existing[0] == name for existing in result.refuted_beside_claim):
        return
    result.refuted_beside_claim.append(
        (name, f"EID {row['evidence_id']}", ", ".join(refuting[_integer_cell(row["variant_id"])]))
    )


def _refuted_warning(refuted: Sequence[tuple[str, str, str]], basis: str | None) -> list[str]:
    """The RM170 sign: rows this run WROTE whose variant the same snapshot also rebuts.

    Not a withholding line, which is why it is not in `_withheld_warnings`: every row it names was
    drafted, and drafting them is correct — the source supports the direction and this provider writes
    what the source said. What was missing was that nothing then told the author the same source also
    published a rebuttal, so a `risk` row could be authored over one of these with every gate green.

    Named subjects rather than a bare count, the treatment `contested_variant` already gets: a count
    with no names is not actionable, and the author's next move is to read two specific papers.
    `examples` caps the list so a wide draft cannot turn this into a per-row dump (the CPIC lesson).

    The basis rides in the sentence because it decides what the sentence means. Every assert-and-refute
    pair in CIViC rests on a submitted rebuttal, so on the `accepted` basis this line never appears —
    and its absence there is not evidence that the water is clear.
    """
    if not refuted:
        return []
    named = examples(
        [f"{name} (supporting {supporting} vs {refuting})" for name, supporting, refuting in refuted]
    )
    stated = f" Snapshot basis `{basis}`." if basis else ""
    return [
        f"{len(refuted)} variant(s) were drafted with a direction the same snapshot also REFUTES, "
        f"and the rows were written: {named}. A refutation withholds a claim rather than "
        f"establishing its opposite, so nothing here says the direction is wrong — it says the "
        f"source both asserts and rebuts it, and only a reader of both can weigh that. Keep the row "
        f"or drop it; either way the choice is now yours rather than invisible.{stated}"
    ]


def _withheld_warnings(withheld: dict[str, int], contested: Sequence[str], unread: set[str]) -> list[str]:
    """One line per class that actually withheld something, grouped by **reason**.

    A class that withheld nothing says nothing: a check that cannot fail must not report a zero, and
    "0 contested variants" on a module with none is exactly that. Every count is still carried on the
    result, where the accounting equality reads it.
    """
    lines: list[str] = []
    if withheld["refutation_states_no_direction"]:
        lines.append(
            f"{withheld['refutation_states_no_direction']} CIViC row(s) refute a predisposition "
            f"claim rather than making one, so they state no direction and none was drafted. "
            f"Refuting a risk claim does not establish that a variant is protective, and this "
            f"provider will not write the opposite of what the source said."
        )
    if withheld["contested_variant"]:
        lines.append(
            f"{withheld['contested_variant']} variant(s) carry CIViC evidence in BOTH directions "
            f"and were withheld rather than resolved: {examples(contested)}. Choosing between them "
            f"needs a weighting model this format does not have. Read the evidence and author the "
            f"row yourself, or record the decision once you have made it."
        )
    if withheld["anchor_base_unreadable"]:
        detail = f" {examples(sorted(unread))}." if unread else ""
        lines.append(
            f"{withheld['anchor_base_unreadable']} CIViC row(s) name an insertion or deletion the "
            f"ClinGen registry states, but the GRCh38 reference could not supply its anchored, "
            f"left-aligned spelling. The row is withheld rather than guessed.{detail}"
        )
    if withheld["caid_no_identity"]:
        lines.append(
            f"{withheld['caid_no_identity']} CIViC row(s) name a ClinGen allele id the registry has "
            f"no rs-number and no GRCh38 substitution for — typically an indel it does not express as "
            f"one. The registry answered; this is an absence rather than a failure to ask."
        )
    if withheld["caid_unresolved"]:
        lines.append(
            f"{withheld['caid_unresolved']} CIViC row(s) could only be placed through the ClinGen "
            f"Allele Registry and it was not consulted (offline, or the lookup failed). Those "
            f"variants are unplaced, NOT unplaceable — re-run online and they may draft."
        )
    if withheld["identity_refused_by_model"]:
        lines.append(
            f"{withheld['identity_refused_by_model']} CIViC row(s) publish identity cells that "
            f"variants.csv will not accept — typically a coordinate missing its chromosome. The "
            f"rows are real; what CIViC states about their position is not a position."
        )
    return lines


def _needs_the_registry(row: SnapshotRow) -> bool:
    """Whether this row's only route to an identity is its CAID.

    Asked of the **cells**, not of `identity_derivation`. That column answers a different question:
    since RM169 a CSQ-sourced row is stamped `vcf_csq` — which names the *file* the row was read
    from — ahead of the routes naming which identifier answered, so a variant whose sole identity is
    a registry id arrives labelled `vcf_csq` and never `caid`. Dispatching on the label therefore
    sent every one of those straight past the registry into `_variant_row`, which strips the empty
    identity cells and refuses the row as `identity_refused_by_model` — a warning whose text blames
    "a coordinate missing its chromosome", which is not what happened. Measured by `civic_vcf`'s own
    docstring at 57 of the 112 CSQ-sourced variants on the 01-Aug-2026 release, withheld with zero
    lookups.

    The general shape: **a provenance label is not a dispatch key.** `identity_derivation` is
    published for a consumer to read, and a second axis landing in it (which file, beside which
    identifier) is legal precisely because nothing was supposed to branch on it.
    """
    if not (_text_cell(row.get("allele_registry_id")) or "").strip():
        return False
    return not (_text_cell(row.get("rsid")) or "").strip() and row.get("chrom") is None


def _draft_locus(cells: Mapping[str, object]) -> _Allele | None:
    chrom = fold_chrom(str(cells.get("chrom") or "").strip())
    start = str(cells.get("start") or "").strip()
    if not chrom or not start.isdecimal():
        return None
    return (
        chrom,
        *trim_allele(
            int(start),
            str(_text_cell(cells.get("ref")) or "").strip().upper(),
            str(cells.get("alts") or "").strip().upper(),
        ),
    )


def _could_share_repeat(
    first: _Allele, second: _Allele, recorded: Mapping[_Allele, tuple[_Allele, ...]]
) -> bool:
    """Without the intervening bases only the edit length, position and payload rotation can be tested."""
    # For a moved identity the table already establishes both ends of the repeat.
    for known, candidate in ((first, second), (second, first)):
        bounds = recorded.get(known)
        if bounds and not bounds[0][1] <= candidate[1] <= bounds[-1][1]:
            return False
    ordered = sorted((first, second), key=lambda locus: locus[1])
    edits: list[tuple[int, str]] = []
    for locus in ordered:
        _, pos, ref, alt = locus
        payload = _indel_payload(locus)
        if not payload:
            return False
        edits.append((pos + int(ref[0] == alt[0]), payload))
    (left, a), (right, b) = edits
    if a[0] != b[0] or len(a) != len(b):
        return False
    bases = a[1:]
    offset = (right - left) % len(bases)
    if bases[offset:] + bases[:offset] != b[1:]:
        return False
    # A right-hand prefix anchor is itself one of the traversed repeat bases.
    _, _, ref, alt = ordered[1]
    return right <= left or ref[0] != alt[0] or ref[0] == bases[offset - 1]


def _match_existing_indels(
    path: Path, partials: Sequence[PartialRow], read_window: _WindowReader
) -> list[str]:
    """Borrow an existing row's spelling for the append key, leaving the authored row untouched."""
    if not path.is_file():
        return []
    existing: dict[tuple[object, ...], dict[_Allele, dict[str, str]]] = {}

    def group(cells: Mapping[str, object], locus: _Allele) -> tuple[object, ...]:
        # The other match_on cells must still agree under the compiler's comparison.
        return (
            locus[0],
            len(locus[2]) - len(locus[3]),
            *(
                cell_key(VariantRow, col, str(cells.get(col) or "").strip() or None)
                for col in _MATCH_ON
                if col not in _SPELLING_COLUMNS
            ),
        )

    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            locus = _draft_locus(row)
            if locus is not None and _indel_payload(locus):
                existing.setdefault(group(row, locus), {}).setdefault(locus, row)

    recorded = {
        key: identity._recorded_spellings()
        for identity in CIVIC_NAME_IDENTITIES
        if identity.former_spelling
        for key in identity._recorded_spellings()
    }
    possible: list[str] = []
    for partial in partials:
        locus = _draft_locus(partial.cells)
        if locus is None or not (candidates := existing.get(group(partial.cells, locus))):
            continue
        keys = [locus]
        reason = None
        if locus not in candidates:
            keys, reason = _event_spellings(locus, read_window)
            if reason:
                keys = list(recorded.get(locus, (locus,)))
        match = next((candidates[key] for key in keys if key in candidates), None)
        if match is not None:
            for column in _SPELLING_COLUMNS:
                partial.cells[column] = match[column]
        elif reason and any(_could_share_repeat(locus, other, recorded) for other in candidates):
            chrom, pos, ref, alt = locus
            possible.append(f"{chrom}:{pos} {ref}>{alt}")
    return list(dict.fromkeys(possible))


def draft_panel_from_civic(
    spec_dir: Path,
    genes: Sequence[str] = (),
    *,
    snapshot: Path | None = None,
    declared_use: str = "unstated",
    offline: bool = False,
    registry: ClingenAlleleClient | None = None,
    dry_run: bool = False,
    sequences: SequenceProxy | None = None,
) -> CivicDraftResult:
    """Append `direction`-axis rows from the CIViC snapshot, with everything withheld accounted for.

    `genes` filters; empty drafts every variant in the snapshot. The gene filter is applied first and
    counted separately from the withholding, because "CIViC has nothing for this gene" and "CIViC has
    something and we would not write it" are different answers an author needs told apart.

    `sequences` reads the GRCh38 bases used to anchor and left-align a one-sided registry indel.
    The draft shares one proxy across rows and reads bases only when an indel needs them.
    Under `offline`, only a local FASTA can supply those bases.

    **The counts land on the result, never only in a log line.** The snapshot already recorded the
    somatic majority it dropped; this records what it withheld on top, and
    `accounts_for_every_candidate()` is an equality over both.
    """
    _require_species(spec_dir, pass_name=draft_panel_from_civic.__name__)
    result = CivicDraftResult(withheld=dict.fromkeys(CIVIC_WITHHELD_REASONS, 0))
    try:
        reference = snapshot if snapshot is not None else resolve_civic_reference()
    except LaneInspectionError as exc:
        result.skipped = True
        result.warnings.append(f"CIViC snapshot could not be read: {exc}")
        return result
    if reference is None:
        result.skipped = True
        result.warnings.append(
            "No CIViC snapshot found, so nothing was drafted from it. Build one with "
            "`just-dna-enricher civic build --release <date>`, or point at one with "
            "$JUST_DNA_CIVIC_CACHE. Nobody-asked is not the same as the source having nothing."
        )
        return result

    rows = _snapshot_rows(Path(reference))
    result.dataset = civic_dataset_label(Path(reference))
    wanted = {gene_key(g) for g in genes if g.strip()}

    admitted: list[SnapshotRow] = []
    for row in rows:
        if wanted and gene_key(_text_cell(row["gene"]) or "") not in wanted:
            result.withheld["gene_not_requested"] += 1
            continue
        admitted.append(row)
    result.candidates = len(admitted)

    # Contested is decided over the WHOLE admitted group, before any per-row filter runs: a variant
    # whose dissenting row a filter removed would read as uncontested, and the filter would have
    # picked the winner (`@filter-before-the-group-picks-a-winner`).
    camps: dict[int, set[str]] = {}
    for row in admitted:
        if row["direction"] is not None:
            camps.setdefault(_integer_cell(row["variant_id"]), set()).add(str(row["direction"]))
    contested_ids = {vid for vid, seen in camps.items() if len(seen) > 1}
    contested_names = sorted(
        {
            str(r["variant_name"] or r["variant_id"])
            for r in admitted
            if _integer_cell(r["variant_id"]) in contested_ids
        }
    )

    # RM170 — the same group-first rule, one slot over. A refutation is **not** a camp: it withholds a
    # claim rather than making the opposite one, so it never enters `camps` and `contested_ids` is
    # correctly blind to it. What an author still needs to know is that the variant they are about to
    # be handed a `risk` row for is one the same snapshot also rebuts, so the pair is computed here,
    # over the whole admitted group, before any per-row filter can remove either side of it.
    refuting_evidence: dict[int, list[str]] = {}
    for row in admitted:
        if row["evidence_direction_raw"] == CIVIC_REFUTES:
            status = _text_cell(row.get("evidence_status"))
            refuting_evidence.setdefault(_integer_cell(row["variant_id"]), []).append(
                f"EID {row['evidence_id']}" + (f" ({status})" if status else "")
            )
    claimed_ids = {_integer_cell(row["variant_id"]) for row in admitted if row["direction"] is not None}
    refuted_beside_claim = set(refuting_evidence) & claimed_ids
    result.refutation_basis = _snapshot_status_basis(Path(reference))

    # One client for the run, so its cache and its pacing gate are shared: a CAID appearing on several
    # evidence rows is looked up once, and the registry sees one paced stream rather than N.
    registry = registry if registry is not None else ClingenAlleleClient(offline=offline)
    consulted_registry = False

    sequences = held_by_one_run(sequences or SequenceProxy(offline=offline), offline=offline)

    unread: set[str] = set()

    def read_window(chrom: str, start: int, end: int) -> str | None:
        """GRCh38 reference bases over 1-based `[start, end]`, or `None`."""
        try:
            accession = refget_accession(chrom)
        except UnsupportedBuildError:  # pragma: no cover - GRCh38 is this snapshot's only build
            return None
        if accession is None:
            return None
        bases = sequences.subsequence(accession, start - 1, end)
        if bases is None and sequences.local_fasta:
            unread.add(sequences.local_read_problem(chrom, "GRCh38", (start - 1, end)))
        return bases

    def read_base(chrom: str, pos: int) -> str | None:
        return read_window(chrom, pos, pos)

    candidates: list[tuple[SnapshotRow, PartialRow]] = []
    for row in admitted:
        if _integer_cell(row["variant_id"]) in contested_ids:
            result.withheld["contested_variant"] += 1
            continue
        if row["direction"] is None:
            result.withheld["refutation_states_no_direction"] += 1
            continue
        if _needs_the_registry(row):
            # The snapshot kept this row because it has a *route* to an identity rather than one.
            # Walking that route is what turns it into a drafted row, and the three outcomes stay
            # three: placed, established-absence, and nobody-asked.
            consulted_registry = True
            found = registry.resolve(_required_text(row["allele_registry_id"]))
            if found.outcome == "needs_anchor" and found.unanchored is not None:
                # An insertion or a deletion, which the registry states with one side empty. One
                # reference base turns it into a row; without one it stays withheld rather than
                # becoming a half-written coordinate.
                placed = anchor_indel(found.unanchored, read_base)
                # RM273: the registry's interbase point is HGVS's 3'-most one, so inside a repeat the
                # anchored row is right of VCF's spelling. Left-align it before it becomes a row, or the
                # drafted coordinate keys a different spelling from every caller's.
                if placed is not None:
                    placed = _left_align(*placed, read_window)
                if placed is None:
                    result.withheld["anchor_base_unreadable"] += 1
                    continue
                row = dict(row)
                row["chrom"], row["start"], row["ref"], row["alt"] = placed
                result.caid_anchored_indels += 1
            elif not found.placeable:
                key = "caid_no_identity" if found.outcome == "no_identity" else "caid_unresolved"
                result.withheld[key] += 1
                continue
            else:
                row = dict(row)
                if found.rsid:
                    row["rsid"] = found.rsid
                    result.caid_resolved_by_rsid += 1
                elif found.coordinate:
                    row["chrom"], row["start"], row["ref"], row["alt"] = found.coordinate
                    result.caid_resolved_by_coordinate += 1
        partial = _variant_row(row)
        if identity_refused_by_model(partial.cells) is not None:
            result.withheld["identity_refused_by_model"] += 1
            continue
        candidates.append((row, partial))

    if candidates:
        possible = _match_existing_indels(spec_dir / "variants.csv", [p for _, p in candidates], read_window)
        if possible:
            result.warnings.append(
                f"{len(possible)} indel(s) each have a possible second spelling in an existing row. "
                f"The reference window could not establish sameness: {examples(possible)}"
            )

    # Distinct CIViC IDs can share one authored key (e.g. VHL N78S and N78T). Check again
    # after placement and spelling recovery, before admitting either side to either table.
    directions: dict[tuple[object, ...], set[str]] = {}
    for _, partial in candidates:
        signature = partial_signature(VariantRow, partial.cells, _MATCH_ON)
        directions.setdefault(signature, set()).add(_required_text(partial.cells["direction"]))

    variants: list[PartialRow] = []
    studies: list[PartialRow] = []
    for row, partial in candidates:
        signature = partial_signature(VariantRow, partial.cells, _MATCH_ON)
        if len(directions[signature]) > 1:
            result.withheld["contested_variant"] += 1
            contested_names.append(str(row["variant_name"] or row["variant_id"]))
            continue
        if _integer_cell(row["variant_id"]) in refuted_beside_claim:
            # The row IS drafted — the source supports this direction and the drafter writes what the
            # source said. Recorded, not withheld: withholding would be the tier choosing a winner
            # between two of the source's own statements, and the accounting equality over `withheld`
            # counts rows that were not written.
            _note_refuted(result, row, refuting_evidence)
        variants.append(partial)
        study = _study_row(row)
        if study is not None:
            studies.append(study)

    contested_names = sorted(set(contested_names))
    variant_partials, result.folded_variants = _fold(variants, dataset=result.dataset)
    study_partials, result.folded_studies = _fold(studies, dataset=result.dataset)
    for table, count in ((_PROVIDER.table, result.folded_variants), ("studies.csv", result.folded_studies)):
        if count:
            result.warnings.append(
                f"{table} folded {count} additional CIViC evidence item(s) into shared rows."
            )

    # The licence row lands inside each table's commit (RM232). The registry is listed only where it
    # was actually asked, the same predicate the tail call uses.
    commit_licence = licence_commit(
        sources=[CIVIC_SOURCE] + ([CLINGEN_ALLELE_REGISTRY_TERMS.source] if consulted_registry else []),
        spec_dir=spec_dir,
        dataset=result.dataset,
        declared_use=declared_use,
        error=CivicDraftError,
    )
    if variant_partials:
        result.reports.append(
            append_partial_rows(
                spec_dir, "variants.csv", variant_partials, dry_run=dry_run, before_commit=commit_licence
            )
        )
    if study_partials:
        result.reports.append(
            append_partial_rows(
                spec_dir, "studies.csv", study_partials, dry_run=dry_run, before_commit=commit_licence
            )
        )
    result.warnings.extend(_withheld_warnings(result.withheld, contested_names, unread))
    result.warnings.extend(_refuted_warning(result.refuted_beside_claim, result.refutation_basis))

    # **A pass that consults a source writes its `SourceRow`; one that contributed nothing writes
    # none** (`@write-the-sourcerow`). The comment here said exactly that and the gate was `not
    # dry_run` and nothing else, so a `--gene` filter matching nothing still wrote a `civic` row —
    # a licence row claiming a module uses CIViC when it does not (RM222). `strchive_draft` and
    # `mitomap_draft` both gate on an outcome and `test_strchive_draft.py` refuses this shape on that
    # path; this is the same predicate, keyed on what *this run covered*: a locus is in the module's
    # table because of this provider, added now or recognised as `already_present` from an earlier run.
    covered = any(outcome.covered for report in result.reports for outcome in report.outcomes)
    if not dry_run and covered:
        # The registry is listed only where it was actually asked, which is why the flag is set at the
        # lookup rather than derived from the snapshot's contents.
        #
        # **`dataset` travels with the row** (RM222). It was computed for every row's `conclusion` and
        # then dropped on the floor, because `record_source_terms` had no way to carry one — so the
        # licence row read `dataset=''`, and `--verify-datasets` had nothing to compare and
        # `withdraw_stale_dataset` nothing to withdraw. A CIViC-drafted module sat outside the currency
        # check every other drafted module is inside.
        consulted = [CIVIC_SOURCE] + ([CLINGEN_ALLELE_REGISTRY_TERMS.source] if consulted_registry else [])
        result.warnings.extend(
            record_draft_provenance(
                provider=_PROVIDER,
                sources=consulted,
                spec_dir=spec_dir,
                dataset=result.dataset,
                covered=True,
                drafted=any(
                    outcome.status == "added" for report in result.reports for outcome in report.outcomes
                ),
                declared_use=declared_use,
                error=CivicDraftError,
            )
        )
    return result
