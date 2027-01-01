"""Positional tables: the resolution fill for rows keyed by position, the joinability check, and
the placement count.
"""

from collections import Counter
from collections.abc import Iterable, Sequence
from functools import cache

from just_dna_format.alleles import split_genotype
from just_dna_format.base import DEFAULT_GENOME_BUILD, derive_variant_key
from just_dna_format.findings import CodedWarning
from just_dna_format.keys import key_allele, key_compared, key_int, key_rsid, key_variant
from just_dna_format.pgx import HaplotypeRow, PharmVariantRow
from just_dna_format.resolution import ResolutionRow
from pydantic import BaseModel

from just_dna_compiler.compiler.resolution_step import _by_key, _canonical_rows
from just_dna_compiler.compiler.subjects import MODULE_GENE_TABLES, MODULE_LOCUS_TABLES
from just_dna_compiler.compiler.table_checks import _examples, _haplotype_reference_gaps
from just_dna_compiler.compiler.tables import TABLE_KINDS, _model_rows, _Tables
from just_dna_compiler.compiler.variant_checks import _check_build_coordinates, _CoordinateTable
from just_dna_compiler.resolution import (
    _ChosenSites,
    _chrom,
    _Claim,
    _EventClaim,
    _mirror_candidates,
    _positional_outcome,
    _row_claims,
    _start,
    names_locus,
    resolve_positional_rows,
    usable_loci,
)
from just_dna_compiler.resolution import _examples as _locus_examples
from just_dna_compiler.resolution_findings import skipped_cross_build

#: The 0.4 table kinds that can name a locus, derived from the models rather than listed: a table is
#: positional exactly when it declares both `chrom` and `start`. The original three were
#: `heteroplasmy.csv`, `haplotypes.csv` and `pharm_variants.csv`. A scoring term can now name a
#: position too, while a constant in the same table contributes no locus. Hand-keeping this would be the `SOURCES_FIELDNAMES`
#: mistake again — a list that silently loses a member.
#:
#: **What the rest of the kinds are is two different things, and this comment used to call them one
#: (RM65).** It read "the rest are gene- or score-keyed and are not joinable by position at all, which
#: is a property of what they describe rather than a gap". True of `allele_function.csv` and `pgs.csv`,
#: which describe an allele's function and a score — neither has a place on a contig. **False of
#: `repeat_alleles.csv` and `copynumbers.csv`**, and the spec says so: VCF 4.4 §5.6 has POS and INFO
#: SVLEN specify the genomic interval a copy number is defined over, and §5.7 says a `<CNV:TR>`
#: record's POS and END *"should match the STR/VNTR reference catalog sizes for catalog-based
#: callers"*. A tandem repeat and a copy-number segment are loci with coordinates, emitted at fixed
#: published positions — so their non-joinability is a **gap in this schema**, not a property of the
#: thing described, and a consumer holding an ExpansionHunter or `<CNV:TR>` VCF has to annotate a gene
#: symbol for themselves to reach our HTT row. The columns that would close it wait for 0.7+, gated on
#: a real repeat-caller sample; what is corrected here is the claim, because a claim the spec
#: contradicts is a defect in its own right whatever release fixes the underlying gap.
#:
#: The predicate lives once, on `subjects.MODULE_LOCUS_TABLES` (RM362), the module's locus roster every
#: orphan check and the enricher's subject collection read; this is that roster's table kinds with models.
_POSITIONAL_TABLE_KINDS: tuple[tuple[str, type[BaseModel]], ...] = tuple(
    (csv_name, model) for csv_name, _parquet, model in TABLE_KINDS if csv_name in MODULE_LOCUS_TABLES
)


#: The positional kinds' CSV names, for a membership test at a write site.
_POSITIONAL_TABLE_CSVS: frozenset[str] = frozenset(csv_name for csv_name, _model in _POSITIONAL_TABLE_KINDS)


#: The positional kinds that name a whole allele — `ref` and `alts` beside the coordinate and a
#: `variant_key` to file it under — so a `vrs_id` parallel to `alts` has a frame: their parquets gain
#: `vrs_id`/`vrs_spec` (RM270). Derived for the reason the set above is, and on every column
#: `vrs_columns.with_vrs_columns` reads, so a kind lacking one is left out rather than crashing it.
_VRS_BEARING_TABLES: frozenset[str] = frozenset(
    csv_name
    for csv_name, model in _POSITIONAL_TABLE_KINDS
    if {"variant_key", "ref", "alts"} <= set(model.model_fields)
)


#: The table kinds carrying a `gene` column, derived from `TABLE_KINDS` the same way and for the same
#: reason: a hand-kept list goes stale the moment a kind is added, and this one feeds a **published
#: manifest number** (S57). Seven of the eight non-variant kinds make `gene` *required*, so a module
#: built on any of them knows its genes exactly while `manifest.stats.genes` used to publish `[]`.
#: The predicate lives once, on `subjects.MODULE_GENE_TABLES` (RM362).
_GENE_BEARING_TABLE_KINDS: tuple[tuple[str, type[BaseModel]], ...] = tuple(
    (csv_name, model) for csv_name, _parquet, model in TABLE_KINDS if csv_name in MODULE_GENE_TABLES
)


def unplaced_mirrored_genotypes(
    pharm_rows: Sequence[PharmVariantRow],
    resolution_rows: Iterable[ResolutionRow],
    genome_build: str,
    *,
    claims: Iterable[_Claim | _EventClaim] | None = None,
) -> CodedWarning | None:
    """Preview the positional fill on copies and report unplaced mirrored calls (RM673).

    Supply the asserted resolution rows, after any overlay. As in the compile, there is no
    positional fill to judge off GRCh38.
    """
    if genome_build != DEFAULT_GENOME_BUILD:
        return None
    table = _by_key(_canonical_rows(resolution_rows))
    table, chosen_sites = _mirror_candidates(
        table, genome_build, claims=_row_claims(pharm_rows) if claims is None else claims
    )
    copies = [row.model_copy() for row in pharm_rows]
    resolve_positional_rows(copies, table, genome_build, _chosen_sites=chosen_sites)
    return _unplaced_mirrored_genotypes(copies, table, genome_build)


def _unplaced_mirrored_genotypes(
    rows: Sequence[PharmVariantRow],
    resolution_table: dict[str, list[ResolutionRow]],
    genome_build: str,
) -> CodedWarning | None:
    """Count each unplaced annotation once, even if several ALT pairs spell its genotype (RM673)."""

    @cache
    def mirrors(rsid: str) -> set[tuple[str, str]]:
        # RM449 can settle a whole locus. Here the strings themselves must trade places,
        # including when only one ALT of a multi-allelic insertion mirrors the deletion.
        changes = {
            (
                key_compared("chrom", lo.chrom),
                key_int(lo.start),
                key_allele("ref", lo.ref),
                key_allele("alts", alt),
            )
            for lo in usable_loci(resolution_table.get(rsid), genome_build)
            if lo.chrom is not None and lo.start is not None and lo.ref and lo.alts
            for alt in lo.alts.split(",")
            if alt.strip()
        }
        return {
            (ref, alt)
            for chrom, start, ref, alt in changes
            if len(ref) < len(alt) and (chrom, start, alt, ref) in changes
        }

    short_homo: Counter[tuple[str, str]] = Counter()
    long_homo: Counter[tuple[str, str]] = Counter()
    hetero: Counter[tuple[str, str]] = Counter()
    single: Counter[tuple[str, str]] = Counter()
    for row in rows:
        if not row.rsid or not row.genotype or (row.chrom is not None and row.start is not None):
            continue
        rsid = key_rsid(row.rsid)
        genotype = key_allele("genotype", row.genotype)
        call = split_genotype(genotype)
        alleles = set(call)
        # An allele can be short in one pair and long in another. Count it once,
        # with the at-risk group if any insertion has it as its reference.
        references = {short for short, long in mirrors(rsid) if alleles <= {short, long}}
        if not references:
            continue
        if len(call) == 1:
            single[rsid, genotype] += 1
        elif len(alleles) == 1:
            group = short_homo if call[0] in references else long_homo
            group[rsid, genotype] += 1
        else:
            hetero[rsid, genotype] += 1

    categories = [
        ("homozygous for the insertion's reference", short_homo),
        ("homozygous for the longer string", long_homo),
        ("heterozygous", hetero),
    ]
    if single:
        categories.append(("single-allele", single))
    total = sum(counts.total() for _, counts in categories)
    if not total:
        return None
    groups = []
    for label, counts in categories:
        details = [f"{rsid} {gt} ×{n}" for (rsid, gt), n in sorted(counts.items())]
        groups.append(f"{counts.total()} {label}" + (f" ({_locus_examples(details, 5)})" if details else ""))
    message = f"pharm_variants.csv: {total} unplaced row(s) at mirrored sites, {', '.join(groups)}."
    if short_homo:
        message += (
            " When matched on rsID and genotype, a non-carrier reads as homozygous for the deletion "
            "because the insertion's reference homozygote has the same spelling."
        )
    if hetero:
        message += " The heterozygote reads the same for either event."
    return CodedWarning("unplaced_mirrored_genotype", message)


def _apply_positional_resolution(
    rows_by_csv: _Tables,
    resolution_table: dict[str, list[ResolutionRow]],
    genome_build: str = DEFAULT_GENOME_BUILD,
    *,
    chosen_sites: _ChosenSites | None = None,
    resolve: bool = True,
    refused_haplotypes: frozenset[int] = frozenset(),
    resolution_unread: bool = False,
    resolution_consulted: bool = False,
) -> tuple[list[str], bool]:
    """Join the injected `resolution.csv` onto every positional 0.4-family table (RM43).

    Returns `(warnings, applied)`. **`applied` is load-bearing, not bookkeeping**: it is what lets
    `_check_positional_joinability` say *why* a row is still unplaced without asserting a reason the
    join never reached. Every gate below turns it off, and each is a different situation — no table to
    consult, no positional rows, a non-GRCh38 module, a caller that asked for no resolution — but they
    share the one consequence that matters downstream, which is that nothing was looked up.

    The compiler-side half of `resolution.resolve_positional_rows` — it picks the tables, handles the
    build gate, and collapses the per-row findings into one line per table. Rows are filled **in
    place**, so a caller that holds the lists gets the resolved rows back; run it before `_build_table`
    materializes them, and before `_check_positional_joinability`.

    Runs in `validate_spec` as well as `compile_module`, and it must: the joinability warning is
    computed from these rows in both, so filling on one side only would leave the pre-flight reporting
    a gap the compile had already closed — and that sentence carries `UNJOINABLE_PHRASE`, which a
    catalog reads as a trust signal (RM44). `resolve` is threaded from `resolve_with_ensembl` for the
    same reason: it is the master switch for resolution of every kind, so a pre-flight that ignored it
    would be the more *optimistic* of the two commands, which is the disagreement direction this
    repo's parity rule exists to prevent. Pure computation over injected bytes with no `output_dir`,
    which is the standing test for what belongs in both.

    **Skipped, with a warning, for a non-GRCh38 module**, exactly as `resolve_from_table` skips: the
    identity minting behind these keys is GRCh38-only (RM15), so joining a table the compiler cannot
    re-derive a key for would place rows against loci it has no way to check.
    """
    if resolution_unread:
        # A parse failure or a collision leaves the table's answer unknown (RM565).
        return [], False
    positional = [
        (csv_name, list(filter(names_locus, rows_by_csv.get(csv_name) or [])))
        for csv_name, _model in _POSITIONAL_TABLE_KINDS
    ]
    if not any(rows for _csv, rows in positional):
        return [], False
    warnings: list[str] = []
    applied = resolve and bool(resolution_table) and genome_build == DEFAULT_GENOME_BUILD
    if resolve and resolution_table and genome_build != DEFAULT_GENOME_BUILD:
        warnings.append(
            CodedWarning(
                "resolution_skipped_cross_build",
                skipped_cross_build(
                    what="Positional-table fill",
                    genome_build=genome_build,
                    not_joined_onto=", ".join(name for name, rows in positional if rows),
                    kept="Those rows keep the coordinates their author typed.",
                ),
            )
        )
    for csv_name, rows in positional:
        if not rows:
            continue
        report = (
            resolve_positional_rows(rows, resolution_table, genome_build, _chosen_sites=chosen_sites)
            if applied
            else None
        )
        if applied and csv_name == "pharm_variants.csv":
            # The preview judges only an applied fill. Here we have that fill
            # already, including decisions a pharm-only preview cannot make.
            finding = _unplaced_mirrored_genotypes(
                _model_rows(rows, PharmVariantRow), resolution_table, genome_build
            )
            if finding is not None:
                warnings.append(finding)
        if csv_name == "haplotypes.csv" and (report is None or report.ref_gaps):
            # Coordinates are checked after the fill, which may supply the missing half.
            refused = refused_haplotypes.union(
                i
                for i, row in enumerate(rows)
                if _check_build_coordinates([_CoordinateTable(csv_name, genome_build, True, [row])])
            )
            warnings.extend(
                _haplotype_reference_gaps(
                    _model_rows(rows, HaplotypeRow),
                    ref_gaps=report.ref_gaps if report is not None else None,
                    refused=refused,
                    empty_resolution=resolution_consulted and not resolution_table,
                )
            )
        if report is None:
            continue
        if report.mirrored:
            warnings.append(
                CodedWarning(
                    "rsid_genotype_reads_as_two_events",
                    f"{csv_name}: {len(report.mirrored)} row(s) placed by the second source at a mirrored site "
                    f"(`placement_verdict=same_event`) — {_examples(report.mirrored)}",
                )
            )
        if report.contradicted:
            warnings.append(
                CodedWarning(
                    "positional_identity_contradicted",
                    f"{csv_name}: {len(report.contradicted)} row(s) authored an identity the resolution "
                    f"table disagrees with, and are left exactly as authored — "
                    f"{_examples(report.contradicted)}",
                )
            )
        if report.undecided:
            # The same code and the same consequence, without the accusation (RM375,
            # `@the-signal-may-already-be-firing-with-the-wrong-words`): the enricher could not settle it,
            # so a respelling is as likely as a contradiction and this tier cannot tell. Both of the
            # enricher's undecided arms are named, since the cell does not say which one it was.
            warnings.append(
                CodedWarning(
                    "positional_identity_contradicted",
                    f"{csv_name}: {len(report.undecided)} row(s) authored a coordinate the resolution table "
                    f"spells another way, and the enricher recorded whether the two are one event as "
                    f"undecided; they are left exactly as authored — {_examples(report.undecided)}. "
                    f"Undecided means the run read no reference sequence (re-derive online: `just-dna-"
                    f"enricher enrich --rederive`), or the authored start lies inside the event but at no "
                    f"VCF anchor of it (an HGVS-style position: author the VCF POS).",
                )
            )
    return warnings, applied


#: **A downstream trust badge substring-matches this phrase, so it is a contract, not prose (S13).**
#: `compile_module` copies its warnings into `manifest.compilation.warnings`, which ships inside
#: `manifest.json` — and a catalog reindexing from a published manifest has no spec directory left to
#: re-derive anything from, so the *sentence* is the only surviving record that a table joins to
#: nothing. `just-dna-registry` 0.11.3 pins `UNJOINABLE_MARKER = "have no chrom+start"` in its facet
#: builder against exactly this, after the vacuous `fully_resolved` granted trust to modules that
#: annotate nothing. Rewording the phrase silently re-grants that trust.
#:
#: So it is named here rather than inlined: the rest of the sentence is free to improve, this fragment
#: is not, and a change to it is a deliberate act with a consumer to tell.
#:
#: **The structured repair landed in 0.6 and this still does not move (S31).**
#: `manifest.compilation.positional_rows` / `positional_rows_placed` are the counts a catalog should
#: read instead — RM44 shipped the same repair for `variants.csv` and recorded that the positional
#: count belonged with RM43, which shipped the fill without it. What that does *not* do is retire the
#: phrase: an artifact published under 0.5 carries neither field, so the sentence is still the only
#: record those manifests have, and rewording it re-grants trust to modules already in a catalog.
#: Retiring it is a decision to make once the published corpus has been recompiled, not a consequence
#: of the field existing.
UNJOINABLE_PHRASE = "have no chrom+start"

#: The remedy for a positional row naming no variant at all (RM491, S170): only `heteroplasmy.csv` can
#: hold one, since its identity columns are optional (0.5.1, P8). The remedy is the author's; neither
#: half of the rsID-join sentence is true of such a row, and no enrich run has a key to place it by.
_NAMELESS_REMEDY = (
    "no VCF record selects them by either key and no pass can place them; give each row the variant "
    "it is about (rsid, or chrom+start)"
)


def _table_row_key(row: BaseModel, genome_build: str) -> str | None:
    """The `variant_key` a 0.4-family row resolves under, exactly as the enricher derives it.

    All three positional models stamp the column since 0.6 (RM43) — `HaplotypeRow` had none at all
    before, and `enrich._collect_subjects` derived one inline with
    `derive_variant_key(rsid, chrom, start, ref)`, *without* `alts`, because a haplotype's defining
    allele is not the row's identity. The stamped key is that same expression, frozen at load from the
    authored columns, so this keeps agreeing with the table it reads. The fallback stays for a row
    built outside the loader and for a caller passing something older.
    """
    key = getattr(row, "variant_key", None)
    if key:
        return str(key)
    if getattr(row, "rsid", None) is None and _chrom(row) is None and _start(row) is None:
        # A gene-only row names no variant: no key, never the string `None:None:None` (RM361).
        return None
    return derive_variant_key(
        getattr(row, "rsid", None),
        _chrom(row),
        _start(row),
        getattr(row, "ref", None),
        build=genome_build,
    )


# Clause order is stable even in a table with several different reasons.
_WITHHELD_CLAUSES = {
    "absent": "without a placement — no resolution.csv row places them — run `just-dna-enricher enrich` first",
    "several": "at more than one locus, so the compiler leaves them unplaced rather than picking",
    "no_host": "where the row's own allele contradicts every candidate locus",
    "conflict": "where the authored identity differs from the placement",
    "undecided": "with spelling recorded as undecided",
}


def _withheld_detail(
    rows: list[BaseModel],
    resolution_table: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    chosen_sites: _ChosenSites | None = None,
) -> str:
    """Explain the residue using the fill's hosting, mirror and authored-cell decisions (RM632)."""
    counts = dict.fromkeys(_WITHHELD_CLAUSES, 0)
    examples: dict[str, list[str]] = {}
    for row in rows:
        key = key_variant(_table_row_key(row, genome_build) or "")
        outcome = _positional_outcome(
            row, resolution_table.get(key), genome_build, chosen=(chosen_sites or {}).get(key)
        )
        arm, locus = outcome.arm, outcome.locus
        if arm is None:
            continue
        counts[arm] += 1
        if outcome.field is not None and locus is not None:
            examples.setdefault(arm, []).append(
                f"{key}: authored {outcome.field}={outcome.value}, placement {locus.chrom}:{locus.start}"
            )
    reasons = []
    for arm, clause in _WITHHELD_CLAUSES.items():
        count = counts[arm]
        if count:
            detail = f"{count} {'row' if count == 1 else 'rows'} {clause}"
            if arm in examples:
                detail += f" ({_examples(examples[arm], separator=', ')})"
            reasons.append(detail)
    return "; ".join(reasons)


def _check_positional_joinability(
    rows_by_csv: _Tables,
    resolution_table: dict[str, list[ResolutionRow]],
    genome_build: str = DEFAULT_GENOME_BUILD,
    *,
    chosen_sites: _ChosenSites | None = None,
    fill_applied: bool = True,
) -> list[str]:
    """Which 0.4-family rows a consumer cannot join to a VCF by position, and why the fill left them.

    **Run AFTER `_apply_positional_resolution`, in both `validate_spec` and `compile_module`.** Until
    0.6 this reported the whole gap — resolution was SNP-core-scoped, so an rsid-authored PGx module
    compiled clean, validated, published, and had a null `chrom`/`start` on every row; the consumer
    who reported it had a 1,482-row module in that state and found out by reading parquet. RM43 closed
    that, and what is left for this check is the residue: rows the injected table does not place, or
    places at more than one locus.

    Reported as **counts per table, never a line per row**, and the second half is the interesting
    one — *why* a row is still unplaced. Three readings, and the author's next move differs:

    * the table names the key at **several** loci (or at loci the row's own allele contradicts), so
      the compiler leaves it rather than picking one — the same refusal `resolve_from_table` makes,
      and not something an enrich re-run fixes;
      A single candidate can also disagree with an authored cell. The half-coordinate note
      counts the shape alone, so the detail must still name that disagreement. A recorded
      undecided spelling is reported separately, since it establishes no disagreement.
    * **nothing** in the table names the key at all, which an enrich run does fix;
    * the fill **never ran** (`fill_applied=False` — `--no-resolve`, a non-GRCh38 module), in which
      case the coordinates may well be right there and untried. That third branch is why the flag is a
      parameter rather than something inferred from `placeable`: the reason sentence lands in
      `manifest.compilation.warnings` beside `UNJOINABLE_PHRASE`, which is a published consumer
      surface (RM44), and asserting "the compiler looked and would not pick" about a lookup that never
      happened is a fabricated diagnosis in a document a catalog reads.

    A **partial** coordinate is counted apart because it is the more deceptive shape: `haplotypes.csv`
    drafted from CPIC carries a `start` with no `chrom` (CPIC publishes a position on
    `sequence_location` and the chromosome on `gene`), which reads as a coordinate and joins to nothing.

    **A warning in both modes, and deliberately never a `strict` error.** Rsid-only identity is legal
    by these models' own rule (`rsid`, *or* `chrom`+`start`), so escalating would make `--strict` mean
    "author coordinates into your PGx tables" — the format tightening a field it deliberately left
    open. And what remains after the fill is, by construction, something no authored edit to *this*
    table clears: it is the `not_covered` / VRS-coverage class, where refusing would make a correct
    module uncompilable for a reason its author cannot act on.
    """
    warnings: list[str] = []
    for csv_name, _model in _POSITIONAL_TABLE_KINDS:
        rows = list(filter(names_locus, (rows_by_csv.get(csv_name) or [])))
        unplaced = [row for row in rows if _chrom(row) is None or _start(row) is None]
        if not unplaced:
            continue
        partial = [row for row in unplaced if _chrom(row) is not None or _start(row) is not None]
        # A row with no rsid either names no variant (RM491, S170): `heteroplasmy.csv` allows it, so a
        # 0.4 gene-keyed table keeps validating (P8). The rsID-join sentence and the enrich remedy are
        # false of it, so it gets a clause of its own; the remedy is the author's, never a pass's.
        keyed = [row for row in unplaced if getattr(row, "rsid", None)]
        nameless = [row for row in unplaced if not getattr(row, "rsid", None)]
        # **`fill_applied` is tested FIRST, and the order is the whole point.** It used to sit in the
        # `elif`, behind `if not placeable`, which made the third reading unreachable on exactly the
        # modules it describes: when the fill never runs, `resolution.csv` is whatever the enricher
        # left, and on a non-GRCh38 module the enricher declines to resolve, so it holds only the
        # coordinates the author typed — meaning `placeable` is empty for precisely the rsid-only
        # rows, and the author was told "no resolution.csv row places them — run enrich first" one
        # line below a warning explaining that the fill was skipped because their module is GRCh37.
        # They had just run enrich, and on that build it can never place those rows. A remedy that
        # cannot work is worse than no remedy: it sends an author to re-run a command whose own
        # output already told them why it would not help.
        # `fill_applied` is False for four different situations and only some of them are "the table
        # was not consulted": no table at all, no positional rows, a non-GRCh38 module, and
        # `--no-resolve`. So it is conjoined with *a table being present* — with none, "run enrich"
        # is exactly the right advice and the branch below keeps it.
        if not fill_applied and resolution_table:
            placeable = [
                row
                for row in keyed
                if any(
                    r.chrom is not None and r.start is not None
                    for r in resolution_table.get(key_variant(_table_row_key(row, genome_build) or ""), [])
                )
            ]
            named = (
                f"resolution.csv names {len(placeable)} of them and was"
                if placeable
                else "the resolution table was"
            )
            detail = f"{named} not consulted for this table — see the skip reported above"
        else:
            detail = _withheld_detail(keyed, resolution_table, genome_build, chosen_sites=chosen_sites)
        partial_note = (
            f" {len(partial)} carr{'ies' if len(partial) == 1 else 'y'} one half of a coordinate "
            f"(a start with no chrom, or the reverse), which reads as a position and is not one."
            if partial
            else ""
        )
        if not keyed:
            message = (
                f"{csv_name}: {len(unplaced)} of {len(rows)} row(s) {UNJOINABLE_PHRASE} and no rsid "
                f"either, so they name no variant: {_NAMELESS_REMEDY}.{partial_note}"
            )
        else:
            scope = f" for {len(keyed)} of them" if nameless else ""
            tail = (
                f" The other {len(nameless)} name no variant at all (no rsid and no chrom+start): "
                f"{_NAMELESS_REMEDY}."
                if nameless
                else ""
            )
            message = (
                f"{csv_name}: {len(unplaced)} of {len(rows)} row(s) {UNJOINABLE_PHRASE}, so this table "
                f"joins by rsID only{scope} — a VCF whose ID column is empty matches none of them. "
                f"{detail}.{tail}{partial_note}"
            )
        warnings.append(CodedWarning("positional_rows_unjoinable", message))
    return warnings


def positional_placement(rows_by_csv: _Tables) -> tuple[int, int]:
    """`(rows, placed)` across locus rows of the positional table kinds — the counts the manifest publishes.

    The structured half of `_check_positional_joinability`, which reports the same facts as prose per
    table (S31). Public because the number is what a catalog wants: until 0.6 the only record of how
    much of a PGx table joins to a VCF was `UNJOINABLE_PHRASE` inside `manifest.compilation.warnings`,
    and a downstream registry substring-matched it. Anything a consumer can only learn from a warning
    string is an unversioned interface (RM44).

    **Call it after `_apply_positional_resolution`**, so `placed` counts what the artifact actually
    carries rather than what the author typed — the fill is where an rsid-authored PGx module gets its
    coordinates, and before it the answer is the pre-RM43 one.

    A module carrying no positional table returns `(0, 0)`, which is a real answer and distinct from
    the `None` the manifest holds for a compile that never counted; see `Compilation.positional_rows`.
    """
    rows = [
        row
        for csv_name, _model in _POSITIONAL_TABLE_KINDS
        for row in (rows_by_csv.get(csv_name) or [])
        if names_locus(row)
    ]
    placed = [row for row in rows if _chrom(row) is not None and _start(row) is not None]
    return len(rows), len(placed)
