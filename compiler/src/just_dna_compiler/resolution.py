"""Pure, source-independent variant resolution from an injected `resolution.csv` (0.5).

The compiler's preferred resolution path. It consumes a table of already-resolved facts
(`just_dna_format.resolution.ResolutionRow`) keyed by the frozen `variant_key`, and reproduces the
DuckDB resolver's fill / expand / verify semantics **without any `duckdb` import, SQL, or Ensembl
convention**. All source knowledge (where facts come from) lives in the separate `just-dna-enricher`
tier; this module knows only "read the facts I was handed" — the strict inject-only end state
(CONSTITUTION Principle 2).

Digest parity with the DuckDB path is deliberate and load-bearing: given the same facts, this
produces byte-identical `weights.parquet` (hence `artifact.digest`) as `resolver.resolve_variants`.
The one place row order could drift — a one-to-many expansion — is pinned by sorting the expanded
rows on `(locus_index, chrom, start, ref)`, matching the resolver's `ORDER BY id, chrom, start, ref`.
Since 0.8 the parity holds when the table records no `vrs_id`: the ids it does record reach the parquets
(RM270, `compiler/vrs_columns.py`), and the DuckDB path has no table to read them from.
"""

import logging
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple, Protocol, runtime_checkable

from just_dna_format.alleles import (
    is_symbolic_allele,
    is_unobservable_allele,
    non_nucleotide_alleles,
    parsimony_reduce,
    split_genotype,
    strand_flip_explains,
    trim_allele,
)
from just_dna_format.base import derive_variant_key
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.keys import KeyVariant, key_allele, key_compared, key_variant
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key, split_source_loci
from just_dna_format.scoring import ModelTermRow
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import ASSEMBLY_CONTIGS
from just_dna_format.vocab import RSID_PATTERN
from just_dna_format.vrs import normalize_chrom, par_partner, sole_build_naming_contig, split_vrs_ids
from pydantic import BaseModel

from just_dna_compiler.ladder import LadderFinding, route
from just_dna_compiler.resolution_findings import (
    ambiguous_pick,
    coordinate_disagrees,
    expanded_to_multiple_loci,
    locus_cannot_host,
    no_hosting_locus,
    pseudoautosomal_twin_reading,
    skipped_cross_build,
    unresolved_rsid,
    without_resolution_label,
)

logger = logging.getLogger(__name__)


@dataclass
class ResolutionOutcome:
    """What resolution produced, split by how badly each finding bites.

    Three channels rather than the usual two, because resolution has three distinct severities and
    collapsing any pair of them loses a real distinction:

    * `plain_warnings` — reported in both modes, never fatal. The `warnings` property adds each
      ladder's own warning to them, which is what every caller reads.
    * `ladders` — the **round-trip contract**, as `LadderFinding`s (RM246): conditions under which
      `compile → reverse → compile` cannot reproduce the injected table, plus `ambiguous`, which is
      reproducible but rests on a guessed label. `best_effort` carries each one's warning; `strict`,
      whose contract is a reproducible artifact, refuses with its *refusal* — a different and longer
      sentence than the warning, which is why the pairing has to be carried as a pair rather than as
      two lists that happen to be built together. `strict_errors` derives from them and is no longer a
      field: a field could be set without a matching warning, which is the drift the pairing prevents.
    * `errors` — fatal in **both** modes. Only `withdrawn` lands here: every other finding leaves the
      annotation intact, while a retracted variant may leave it describing nothing.

    `expanded_keys` / `expanded_rows` are the one-to-many expansion's two counts, carried out for
    `manifest.compilation` (S33). Two numbers rather than one, and never a ratio, for RM44's reason:
    one authored key can expand to any number of rows, and a consumer told only "3 rows are expansion
    members" cannot tell three keys of one locus each from one key of three. Rows are counted in the
    artifact's own unit — a `weights.parquet` row — so the number is checkable against the file.

    They are `None` on the non-GRCh38 early return and nowhere else: that path resolves nothing, so
    `0` would say "looked, found no expansion" of a module nothing looked at. Same tri-state as every
    other unknown here — withhold rather than negate.
    """

    variants: list[VariantRow]
    plain_warnings: list[str] = field(default_factory=list)
    ladders: list[LadderFinding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    expanded_keys: int | None = None
    expanded_rows: int | None = None

    @property
    def warnings(self) -> list[str]:
        """Everything `best_effort` reports: the findings that never escalate, then each ladder's own.

        `best_effort`'s view only. Under `strict` a ladder's refusal is published **instead of** its
        warning, never beside it (RM359: a finding lives on the one channel its severity under the mode
        picks), so a caller that knows its mode reads `channels`. Derived rather than stored for the
        same reason `strict_errors` is: the pair is the unit, and a stored list could carry one half.
        """
        return self.plain_warnings + [finding.warning for finding in self.ladders]

    def channels(self, *, strict: bool) -> tuple[list[str], list[str]]:
        """`(strict refusals, warnings)` in one mode — each ladder through `route`, so on one channel.

        The plain warnings are reported in both modes; a ladder is a warning under `best_effort` and a
        refusal under `strict`, never both. `errors` (fatal in both modes) is not here: it is not a
        ladder and its caller refuses on it before reading either list.
        """
        refusals, ladder_warnings = route(self.ladders, strict=strict)
        return refusals, self.plain_warnings + ladder_warnings

    @property
    def strict_errors(self) -> list[str]:
        """What `strict` refuses with — each ladder's refusal, or its warning where the two agree.

        Derived rather than stored since RM246. As a field it could be populated without the matching
        warning ever being emitted, which would give `strict` a sentence `best_effort` never says and
        no way to notice; as a projection of the pairs, a refusal cannot exist without its warning.
        """
        return [finding.text(strict=True) for finding in self.ladders]


def resolve_from_table(
    variants: list[VariantRow],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str = "GRCh38",
) -> ResolutionOutcome:
    """Fill/expand missing rsid or position from an injected resolution table (no network, no DuckDB).

    Mirrors `resolver.resolve_variants`:
      - **fill (1:1):** a `variant_key` with exactly one usable row fills the missing coord or rsid,
        keeping the frozen key.
      - **expand (1:N):** a `variant_key` (an rsid) with N usable rows expands to N coord-keyed rows,
        ordered by `(locus_index, chrom, start, ref)` so the parquet byte order matches the DuckDB
        path (digest parity). A locus whose alleles cannot host the authored genotype is **not**
        expanded onto — see `_hostable_loci`.
      - **verify:** a row carrying both an rsid and a coordinate is checked against the table; a
        disagreement warns in `best_effort` and refuses in `strict`.

    GRCh38-bound, like the DuckDB resolver (RM15): a non-GRCh38 module is skipped with a warning, and a
    resolution row whose `genome_build` differs from the module's is ignored.

    Returns a `ResolutionOutcome` — see its docstring for the three severity channels, and
    COMPILER.md § Resolution for the full matrix.
    """
    outcome = _resolve_from_table(variants, resolution, genome_build, withdrawals_checked=False)
    # The commands count over the active table in read_resolution, even without variants.csv.
    rows = (row for group in resolution.values() for row in group)
    if warning := _off_primary_warning(rows, genome_build):
        outcome.plain_warnings.append(warning)
    return outcome


def _resolve_from_table(
    variants: list[VariantRow],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    withdrawals_checked: bool,
    chosen_sites: "_ChosenSites | None" = None,
) -> ResolutionOutcome:
    if genome_build != "GRCh38":
        msg = skipped_cross_build(what="Resolution-table fill", genome_build=genome_build)
        logger.warning(msg)
        return ResolutionOutcome(
            variants=variants,
            plain_warnings=[CodedWarning("resolution_skipped_cross_build", msg)],
        )

    warnings: list[str] = []
    ladders: list[LadderFinding] = []
    errors: list[str] = []
    patched: list[VariantRow] = []
    if chosen_sites is None:  # Standalone resolver: only the supplied variants can vote.
        resolution, chosen_sites = _mirror_candidates(resolution, genome_build, claims=_row_claims(variants))
    # Coordinate-authored rows the table knows no rsID for. Collected rather than reported per row:
    # `reference_examples/pathogenic_clinvar/` produced 26 of these, which buried the nine expansion
    # warnings and the duplicate-citation finding in the same run. It is also the *expected* state for a
    # coordinate-authored module — the row already has its identity, and an rsID is a convenience label
    # — so it earns one counted line, not a line each.
    no_rsid: list[str] = []
    # rsID → the usable loci found for each authored row carrying it, one entry per authored row. So
    # `len(entry)` is how many rows the author wrote at that key and `sum(map(len, entry))` is how
    # many artifact rows they became. Collected rather than reported in place — see the expansion
    # branch below.
    expansions: dict[str, list[list[ResolutionRow]]] = {}
    # The (variant_key, genotype) of every authored coordinate row, which an expansion may not duplicate (RM449).
    authored_rows = {(v.variant_key, v.genotype) for v in variants if v.chrom is not None and v.variant_key}
    # A site can host several authored genotypes. Report their final fills together (RM481).
    mirrors: dict[tuple[str, str | None, int | None], dict[str, _MirroredFill]] = {}
    for v in variants:
        rows = resolution.get(key_variant(v.variant_key or ""))
        loci = usable_loci(rows, genome_build)

        if v.rsid is not None and v.chrom is None:
            # need position: fill from the table, or expand a one-to-many rsid
            if not loci and rows and any(_off_primary(row) for row in rows):
                # The key IS in the table. The counted warning explains why it places nothing.
                patched.append(v)
            elif not loci:
                warnings.append(
                    CodedWarning(
                        "rsid_unresolved",
                        unresolved_rsid(
                            v.rsid,
                            searched="the resolution table",
                            consequence="position remains unset",
                        ),
                    )
                )
                patched.append(v)
            elif (
                len(loci) == 1
                and len(split_source_loci(loci[0].source_loci)) > 1
                and not chosen_sites.get(key_variant(v.rsid))
            ):
                # RM807: the source offered distinct positions and enrichment
                # already selected one. This is not a narrowed mirror.
                patched.append(v.model_copy(update=_coord_update(loci[0])))
            else:
                chosen = chosen_sites.get(key_variant(v.rsid))
                usable, rejected, undecided = _hostable_loci(loci, v.genotype, chosen=chosen)
                usable, site_fills = _settle_mirrored_spellings(
                    v.genotype,
                    usable,
                    authored_rows,
                    genome_build,
                    chosen=chosen,
                )
                for (chrom, start), fill in site_fills.items():
                    mirrors.setdefault((v.rsid, chrom, start), {})[v.genotype] = fill
                kept_ids = {id(lo) for lo in usable}
                undecided = [lo for lo in undecided if id(lo) in kept_ids]
                for locus in undecided:
                    # Kept, and said out loud. This tier cannot re-anchor an indel (that needs the
                    # reference sequence, which P2 keeps out of the compiler), so the row is carried and
                    # the reader is told the comparison did not reach a verdict — never that the locus is
                    # a different variant, which is what the old message asserted. `undecided_reason`
                    # supplies *which* of the four ways it withheld, rather than naming one of them for
                    # all four.
                    warnings.append(
                        CodedWarning(
                            "locus_hosting_undecidable",
                            f"{v.rsid}: whether {locus.chrom}:{locus.start} {locus.ref}>{locus.alts} can "
                            f"host the authored genotype {v.genotype} could not be decided here — "
                            f"{undecided_reason(v.genotype, locus.ref, locus.alts)}. The locus is kept.",
                        )
                    )
                for locus in rejected:
                    # Dropping a locus makes the emitted table smaller than the injected one, so the
                    # round-trip cannot reproduce it — strict must refuse rather than silently prune.
                    caveat = spelling_caveat(locus.ref, locus.alts)
                    refusal = (
                        f"{v.rsid}: locus {locus.chrom}:{locus.start} {locus.ref}>{locus.alts} "
                        f"cannot host the authored genotype {v.genotype}. Dropping it makes the "
                        f"compile non-reproducible from the injected table; fix the genotype or the "
                        f"table, or compile without strict.{caveat}"
                    )
                    ladders.append(
                        LadderFinding(
                            CodedWarning(
                                "locus_cannot_host_genotype",
                                locus_cannot_host(
                                    v.rsid,
                                    locus=f"{locus.chrom}:{locus.start}",
                                    ref=locus.ref,
                                    alts=locus.alts,
                                    genotype=v.genotype,
                                    instead=(
                                        "rather than emitted as a row asserting an allele it does not have"
                                    ),
                                    caveat=caveat,
                                ),
                            ),
                            refusal=refusal,
                        )
                    )
                if site_fills and not usable:
                    # Every hosting locus is an authored coordinate row's own, so the rsID row
                    # is left unpositioned.
                    patched.append(v)
                elif not usable:
                    # Every candidate contradicts the genotype: the rsid and the genotype cannot both
                    # be right. Leave the row unresolved rather than pick one — `_cross_validate` and
                    # the strict gate then treat it as the unresolved variant it is.
                    warnings.append(
                        CodedWarning(
                            "rsid_no_hosting_locus",
                            no_hosting_locus(v.rsid, loci=len(loci), genotype=v.genotype),
                        )
                    )
                    patched.append(v)
                elif len(usable) == 1:
                    patched.append(v.model_copy(update=_coord_update(usable[0])))
                else:
                    # Accumulated per rsID, reported once after the loop. Emitting here put the same
                    # sentence in `manifest.compilation.warnings` once per *authored row* — a site with
                    # two authored genotypes published it twice — and each copy said "expanded to 2
                    # rows" while the artifact gained four. Same rule as the counted line below: a
                    # message that embeds a count is owed the whole denominator, and the whole
                    # denominator is not known until every authored row at this key has been judged
                    # (which loci are usable depends on the genotype, so two rows at one key can
                    # legitimately expand onto different loci).
                    expansions.setdefault(v.rsid, []).append(usable)
                    for index, locus in enumerate(_sorted_loci(usable)):
                        update = _coord_update(locus)
                        # `build=` is redundant *today* — the function returns early for any other
                        # build 70 lines up — and is passed anyway: correct-by-construction beats
                        # correct-by-a-distant-guard, and every instance of this bug so far was a
                        # guard that existed somewhere else.
                        update["variant_key"] = derive_variant_key(
                            None,
                            locus.chrom,
                            locus.start,
                            locus.ref,
                            locus.alts,
                            build=genome_build,
                        )
                        # The expansion marker (RM87). This is the only site that knows a row is a
                        # member of anything — after here it is an ordinary well-formed row with a
                        # real coordinate, and nothing on it said so. Both numbers were already in
                        # scope: the ordinal is the `enumerate`, the total is `len(usable)`.
                        #
                        # The ordinal counts within `usable`, i.e. after `_hostable_loci` dropped any
                        # locus that positively contradicts the genotype — not within the injected
                        # table's own `locus_index`, which `_sorted_loci` only *orders* by. The two
                        # coincide under `strict`, where a dropped locus is a refusal, and that is
                        # also exactly what `reverse_module` recomputes by encounter order, so the
                        # round trip is a fixed point either way.
                        update["locus_index"] = index
                        update["locus_count"] = len(usable)
                        patched.append(v.model_copy(update=update))

        elif v.rsid is None and v.chrom is not None:
            # need rsid: fill from the single usable row (keeps the frozen coord key). `alts` is
            # filled too when the author left it out — the table knows the allele and the row would
            # otherwise reach the artifact without it, so reverse could not re-emit the resolved fact
            # and `resolution_signature` moved across the round-trip.
            row = _rsid_supplier(loci)
            update = {}
            if row is not None:
                update["rsid"] = row.rsid
            if v.alts is None:
                supplier = row or next((lo for lo in loci if lo.alts), None)
                if supplier is not None and supplier.alts:
                    update["alts"] = supplier.alts
            if update:
                patched.append(v.model_copy(update=update))
            else:
                # Name the *place*, not the key. `variant_key` for a resolved substitution is a
                # `ga4gh:VA.…` allele id, so the old message read "Position
                # ga4gh:VA.aseiElOGc6FKVcLTpib-L1y4s1dwiYE2" — calling a content-addressed identity a
                # position, and giving the author nothing to look up. The row holds the coordinate.
                no_rsid.append(_locus_label(v))
                patched.append(v)

        else:
            # both authored (verify) or nothing to do
            if v.rsid is not None and v.chrom is not None and loci:
                _verify(v, loci, ladders)
            patched.append(v)

    if no_rsid:
        warnings.append(
            CodedWarning(
                "rsid_without_resolution_label",
                without_resolution_label(
                    subject=(
                        f"{len(no_rsid)} coordinate-authored row(s) stay coordinate-keyed "
                        f"({_examples(no_rsid)})"
                    ),
                    searched="the resolution table",
                )
                + "; re-run the enricher if you want the labels back-filled.",
            )
        )

    for (rsid, chrom, start), fills in mirrors.items():
        sentence = _mirrored_finding(rsid, f"{chrom}:{start}", fills)
        warnings.append(CodedWarning("rsid_genotype_reads_as_two_events", sentence))

    expanded_rows = 0
    for rsid, per_row in expansions.items():
        expanded_rows += sum(len(u) for u in per_row)
        warnings.append(
            CodedWarning("rsid_expanded_to_multiple_loci", _expansion_warning(rsid, per_row, genome_build))
        )

    # **The table is keyed by the AUTHORED key, so these two are asked over `variants`, not `patched`.**
    # An expansion rewrites `variant_key` to the locus's `ga4gh:VA.…` id, and a lookup of that id in a
    # table keyed by the rsID the author wrote misses every time — so the refusal the comment below
    # calls fatal in both modes was silently skipped on exactly the rows that expanded (RM207). Both
    # arms are also asked by the pre-flight through the shared helpers, which is what keeps a green
    # `validate` from being followed by a refusal (`@validate-refuses-all`).
    # The pre-flight checks withdrawals once across all subject tables, including shared keys.
    # A standalone resolution call still owns this refusal.
    if not withdrawals_checked:
        errors.extend(withdrawn_refusals(variants, resolution, genome_build, warnings=warnings))
    ambiguous, duplicate_warnings = _ambiguous_findings(variants, resolution, genome_build)
    ladders.extend(ambiguous)
    warnings.extend(duplicate_warnings)

    return ResolutionOutcome(
        variants=patched,
        plain_warnings=warnings,
        ladders=ladders,
        errors=errors,
        expanded_keys=len(expansions),
        expanded_rows=expanded_rows,
    )


#: `ResolutionRow.authored_event`'s two members the compiler acts on (`vocab.VALID_AUTHORED_EVENT_VERDICTS`).
#: The third, `different_event`, reads exactly like an empty cell: the accusation stands.
SAME_EVENT = "same_event"
UNDECIDED_EVENT = "undecided"


def _has_symbolic_alt(alts: str | None) -> bool:
    return any(is_symbolic_allele(alt) for alt in (alts or "").split(","))


def recorded_verdicts(
    chrom: str | None,
    start: int | None,
    ref: str | None,
    loci: Sequence[ResolutionRow],
    *,
    alts: str | None = None,
) -> set[str]:
    """The `authored_event` verdicts these loci record about THIS authored coordinate (RM375).

    **The compiler trusts the record and never judges it** (`@a-recorded-judgement-is-a-fact`). Two
    spellings of one indel (NUDT15's `13:48041104 G>GG` and `13:48041103 T>TG`) differ in `start` and
    `ref`, and only a reference read can tell them from two events; P2 keeps that read out of this
    tier, so the enricher's verdict on the locus's row is the whole answer. One predicate for both
    comparers — `_verify` on the SNP core and `_authored_conflict` on the positional tables — so the
    two cannot read the cell two ways.

    **Only a verdict about the coordinate the row holds now.** The key is the subject's, so a verdict
    survives an edit of the coordinate (merge-not-clobber does not re-ask a covered subject) and is
    shared with every other table's row under the same rsID. A verdict whose `judged_coordinate` is not
    this row's coordinate, or whose bound ALTs share no member with the row's stated list, is
    no verdict here. The row reads as never judged and today's contradiction stands.
    """
    coordinate = authored_coordinate_key(chrom, start, ref)
    claimed = {key_allele("alts", alt) for alt in alts.split(",") if alt.strip()} if alts else set()
    verdicts: set[str] = set()
    for locus in loci:
        recorded = locus.judged_coordinate
        if not recorded or not locus.authored_event:
            continue
        # An older record for a spelled row says nothing about ALT, so accept exactly the
        # coordinate alone too (RM747). A symbolic row has required its list since 0.15.
        if recorded == coordinate and not _has_symbolic_alt(alts):
            verdicts.add(locus.authored_event)
            continue
        # Only the fourth cell is a list. A symbolic member can itself contain colons.
        # A sibling with no ALT claims just the coordinate (RM783). Otherwise one shared
        # allele suffices since a single member can establish agreement for the list.
        parts = recorded.split(":", 3)
        if (
            len(parts) == 4
            and ":".join(parts[:3]).rstrip(":") == coordinate
            and (not alts or any(key_allele("alts", alt) in claimed for alt in parts[3].split(",")))
        ):
            verdicts.add(locus.authored_event)
    return verdicts


@dataclass
class PositionalFill:
    """What the positional fill did, per table. Counts, never a line per row.

    `unplaced_ambiguous` and `unplaced_absent` are separated for the reason every tri-state in this
    codebase is: "the table names this key at several loci and the compiler will not pick one" and
    "nothing has resolved this key" are different situations with different next moves, and one
    number reporting both says neither.
    """

    filled: int = 0
    unplaced_ambiguous: int = 0
    unplaced_absent: int = 0
    contradicted: list[str] = field(default_factory=list)
    #: Rows whose authored coordinate differs from the table's and whose verdict the enricher recorded
    #: as `undecided` (RM375): left alone like a contradiction, and said without accusing.
    undecided: list[str] = field(default_factory=list)
    #: Successful fills that needed the second witness, in authored row order for the table's warning.
    mirrored: list[str] = field(default_factory=list)
    #: Why a reference was left empty, by zero-based input row. One rsID can have different
    #: hosting answers for different alleles, so a set of rsIDs would lose the distinction.
    ref_gaps: dict[int, str] = field(default_factory=dict)


# Positional kinds share these fields without sharing a model. Like direct attribute
# access, a missing field is an error, distinct from an authored null.
@runtime_checkable
class _Chrom(Protocol):
    chrom: str | None


def _chrom(row: BaseModel) -> str | None:
    if not isinstance(row, _Chrom):
        raise TypeError(f"{type(row).__name__} has no chrom attribute")
    return row.chrom


@runtime_checkable
class _Start(Protocol):
    start: int | None


def _start(row: BaseModel) -> int | None:
    if not isinstance(row, _Start):
        raise TypeError(f"{type(row).__name__} has no start attribute")
    return row.start


def names_locus(row: object) -> bool:
    """Positional rows participate in placement unless they explicitly name a covariate.

    A legacy gene-only heteroplasmy row still needs its established joinability diagnosis.
    Parquet readers pass mappings; the fill and subject collectors pass parsed models.
    """
    covariate = row.get("covariate") if isinstance(row, Mapping) else getattr(row, "covariate", None)
    return covariate is None


# The reasons for withholding a placement, also used when that leaves a reference gap.
_POSITIONAL_REASONS = {
    "absent": "no usable resolution row",
    "several": "several hosting loci",
    "no_host": "no hosting locus",
    "conflict": "authored identity conflicts with resolution",
    "undecided": "spelling recorded as undecided",
}


class _PositionalOutcome(NamedTuple):
    """A null arm means the locus can complete the position. A partial locus can still supply cells."""

    arm: str | None
    locus: ResolutionRow | None
    mirrors: dict[tuple[str | None, int | None], "_MirroredFill"]
    field: str | None = None
    value: str | int | None = None


def _positional_outcome(
    row: BaseModel,
    loci: Sequence[ResolutionRow] | None,
    build: str,
    *,
    chosen: set[tuple[str | None, int | None]] | None = None,
) -> _PositionalOutcome:
    """Choose once by the same rules for the fill and its joinability explanation."""
    candidates = usable_loci(loci, build)
    if not candidates:
        return _PositionalOutcome("absent", None, {})
    # Even a sole survivor can contradict the row. With no stated allele
    # the authored-cell check is still the only question we can ask.
    statement = _stated_allele(row)
    mirrors: dict[tuple[str | None, int | None], _MirroredFill] = {}
    if statement is not None:
        candidates = _hostable_loci(candidates, statement, chosen=chosen)[0]
        # Positional rows never expand or re-key, so there can be no coordinate claims.
        candidates, mirrors = _settle_mirrored_spellings(statement, candidates, set(), build, chosen=chosen)
    if not candidates:
        return _PositionalOutcome("no_host", None, mirrors)
    if len(candidates) > 1:
        return _PositionalOutcome("several", None, mirrors)
    locus = candidates[0]
    conflict = _authored_conflict(row, locus)
    if conflict is not None:
        name, value, undecided = conflict
        return _PositionalOutcome("undecided" if undecided else "conflict", locus, mirrors, name, value)
    # A chrom without a start still supplies the chrom, but cannot place an rsID-only row.
    if _start(row) is None and (locus.start is None or _respelled(row, locus)):
        return _PositionalOutcome("absent", locus, mirrors)
    return _PositionalOutcome(None, locus, mirrors)


def resolve_positional_rows(
    rows: Sequence[BaseModel],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str = "GRCh38",
    *,
    _chosen_sites: "_ChosenSites | None" = None,
) -> PositionalFill:
    """Fill the resolved coordinate into one 0.4-family positional table, **in place** (RM43).

    `pharm_variants.csv`, `haplotypes.csv` and `heteroplasmy.csv` may identify a row by rsID alone —
    their own models say so — and until 0.6 the compiler resolved `variants.csv` and materialized
    every other table verbatim. A consumer matching a patient VCF by position therefore matched
    nothing, silently, as an empty result rather than an error: the coordinates existed in the
    `resolution.csv` sitting beside the spec and reached the artifact by no path at all.

    Four rules, and the last two are what keep this from being the naive repair the roadmap rejected:

    * **Fill only what the author left empty.** A cell the author wrote is never overwritten; that is
      `enrich`'s inject-only doctrine (report, never repair) and it is also what makes the fill
      idempotent.
    * **Fill from exactly one locus, or from none.** Even a sole candidate is tested by
      `hosting_verdict` against whatever allele the row states — a `genotype` on a pharm row, the
      defining `allele` on a haplotype junction, and nothing at all on a heteroplasmy band, which is a
      measurement over a locus rather than a claim about a genotype. A score term states its effect
      allele. If hosting leaves several candidates for a stated allele, RM449's witness can narrow
      a mirrored insertion and deletion at their site (RM536). If that leaves one, it fills;
      otherwise the row stays unplaced and is counted. There is deliberately **no expansion**: a
      one-to-many rsID expands `variants.csv` into N coord-keyed rows, and doing the same here would
      multiply a pharm annotation's `(variant_key, drug, genotype, …)` key across loci the author
      never named.
    * **A row whose own coordinate contradicts the table is left alone.** `haplotypes.csv` drafted
      from CPIC carries a `start` with no `chrom`, so the fill has to complete a half-coordinate — and
      completing it from a locus whose `start` disagrees would build a coordinate no source ever
      stated. Reported, never repaired, and never fatal: the same shape as `resolve_from_table`'s
      `_verify`, minus the strict escalation, because the row is left exactly as authored.
    * **The row is mutated, not copied, and its identity is frozen.** `variant_key`/`authored_ident`
      are stamped at load from the authored subset, so filling cannot re-key the row and
      `reverse_module` re-emits the shape the author wrote (`_write_table_csv`).

    GRCh38-bound for the same reason `resolve_from_table` is (RM15): the caller skips a non-GRCh38
    module rather than joining rows this tier cannot re-derive an identity for.
    """
    report = PositionalFill()
    for index, row in enumerate(rows):
        if not names_locus(row):
            continue
        loci = resolution.get(key_variant(getattr(row, "variant_key", None) or ""))
        fillable = [
            name
            for name in ("rsid", "chrom", "start", "ref", "alts")
            if name in type(row).model_fields
            and getattr(row, name) is None
            and not (name == "alts" and isinstance(row, ModelTermRow))
        ]
        # Deliberately **not** short-circuited on `not fillable`. A fully-populated row has nothing to
        # fill and can still contradict the table it is keyed into — reachable on `heteroplasmy.csv`,
        # the one positional model whose whole identity set is authorable — and the promise this
        # function makes is that such a disagreement is *reported*, never repaired. Skipping the
        # lookup there would have let a mistyped `start` sit beside a disagreeing `resolution.csv` row
        # in silence, which is the shape `resolve_from_table._verify` exists to catch on the SNP core.
        chosen = (_chosen_sites or {}).get(key_variant(getattr(row, "variant_key", None) or ""))
        arm, locus, mirrors, name, value = _positional_outcome(row, loci, genome_build, chosen=chosen)
        if arm is not None:
            if "ref" in fillable and (name is not None or locus is None or locus.ref is None):
                report.ref_gaps[index] = _POSITIONAL_REASONS[arm]
            if name is not None and locus is not None:
                undecided = arm == "undecided"
                sentence = _conflict_sentence(row, locus, name, value, undecided=undecided)
                (report.undecided if undecided else report.contradicted).append(sentence)
                continue
            if _chrom(row) is None or _start(row) is None:
                if arm == "absent":
                    report.unplaced_absent += 1
                else:
                    report.unplaced_ambiguous += 1
        if locus is None:
            continue
        if _respelled(row, locus):
            # Another spelling of the same event (RM375): its anchor, `ref` and `alts` belong to the
            # locus's spelling, so worn at the author's `start` they would spell an allele no source
            # stated. Only what no spelling changes is filled.
            if "ref" in fillable:
                report.ref_gaps[index] = "another spelling of the same event"
            fillable = [name for name in fillable if name in _SPELLING_FREE]
        elif "ref" in fillable and locus.ref is None and arm is None:
            report.ref_gaps[index] = "no base on the resolution row"
        if not fillable:
            continue
        for name in fillable:
            value = getattr(locus, name, None)
            if value is not None:
                setattr(row, name, value)
        if mirror := mirrors.get((locus.chrom, locus.start)):
            omitted = _examples([f"{lo.ref}>{lo.alts}" for lo in mirror.loci if lo is not locus])
            report.mirrored.append(
                f"{locus.variant_key} {_stated_allele(row)} at {locus.chrom}:{locus.start} "
                f"(filled from {locus.ref}>{locus.alts}, omitted {omitted})"
            )
        report.filled += 1
    return report


def _stated_allele(row: object) -> str | None:
    """The allele statement a positional row makes, for the hosting filter — or `None` if it makes none.

    A `PharmVariantRow` states a `genotype` (optional, so it really can be absent), a `HaplotypeRow`
    states its defining `allele`, and a `HeteroplasmyRow` states neither. Reading the two field names
    rather than branching on the model keeps this agreeing with `enrich.collect_subjects`, which
    feeds the identical pair into the identical predicate for those tables. A scoring term adds its
    counted effect allele to the same hosting test.
    """
    if isinstance(row, ModelTermRow):
        return row.effect_allele
    return getattr(row, "genotype", None) or getattr(row, "allele", None)


#: The identity cells two spellings of one event always share: a respelled fill takes these and no other.
_SPELLING_FREE: frozenset[str] = frozenset({"rsid", "chrom"})


def _verdicts_of(row: object, locus: ResolutionRow) -> set[str]:
    """`recorded_verdicts` for one positional row against one locus."""
    chrom = getattr(row, "chrom", None)
    start = getattr(row, "start", None)
    ref = getattr(row, "ref", None)
    alts = getattr(row, "alts", None)
    # A positional sibling may give only the start. Compare every stated cell, completing
    # a missing contig only on the locus's chromosome. Never fill a respelled REF on the row.
    parts = (locus.judged_coordinate or "").split(":", 3)
    if len(parts) == 4 and start is not None:
        if chrom is None and parts[0]:
            chrom = locus.chrom
        if ref is None and not alts:
            ref = parts[2] or None
    return recorded_verdicts(chrom, start, ref, [locus], alts=alts)


def _respelled(row: object, locus: ResolutionRow) -> bool:
    """Whether the row authored another spelling of the locus's event, by the enricher's record (RM375)."""
    if SAME_EVENT not in _verdicts_of(row, locus):
        return False
    start, ref = getattr(row, "start", None), getattr(row, "ref", None)
    return (start is not None and start != locus.start) or (ref is not None and str(ref) != str(locus.ref))


def _authored_conflict(row: object, locus: ResolutionRow) -> tuple[str, str | int, bool] | None:
    """`(field, value, undecided)` naming the authored identity cell the locus disagrees with, or `None`.

    Only cells the author actually wrote are compared — a filled cell is by construction the locus's
    own value. A half-coordinate (`start` with no `chrom`, the shape CPIC drafting produces) is the
    case this exists for: completing it from a locus that puts the variant somewhere else would
    fabricate a coordinate.

    **`alts` is left out of the comparison on purpose.** A locus legitimately lists every ALT recorded
    there while a row names the one it is about — `A,G` against `G` is agreement, not contradiction —
    so string equality would manufacture a finding about correct data. Whether the row's allele can
    sit at the locus is a different question with its own three-valued predicate, and
    `_hostable_loci`/`hosting_verdict` has already asked it by the time this runs.

    **`start` and `ref` are spelling, and the enricher's record decides them (RM375).** A recorded
    `same_event` drops them from the comparison; a recorded `undecided` keeps the row alone but the
    sentence names the two spellings without calling either wrong. A `different_event` or an empty cell
    (never judged) is today's sentence.
    """
    verdicts = _verdicts_of(row, locus)
    for name in ("rsid", "chrom") if SAME_EVENT in verdicts else ("rsid", "chrom", "start", "ref"):
        authored = getattr(row, name, None)
        against = getattr(locus, name, None)
        if authored is not None and against is not None and str(authored) != str(against):
            # Undecided is a verdict about the spelling only: a wrong rsID or contig is still accused.
            return name, authored, UNDECIDED_EVENT in verdicts and name in ("start", "ref")
    return None


def _conflict_sentence(
    row: BaseModel, locus: ResolutionRow, name: str, authored: str | int | None, *, undecided: bool
) -> str:
    """The full identity finding, separate from the joinability line's short example."""
    against = getattr(locus, name)
    if undecided:
        return (
            f"{getattr(row, 'variant_key', None)}: authored {name}={authored!r} and the resolution "
            f"table's {name}={against!r} may be two spellings of one event, which the enricher "
            f"recorded as undecided (`authored_event=undecided`), so the rest of that row's "
            f"coordinate is left unfilled rather than completed from that locus"
        )
    sentence = (
        f"{getattr(row, 'variant_key', None)}: authored {name}={authored!r} contradicts the "
        f"resolution table's {name}={against!r}, so the rest of that row's coordinate is left "
        f"unfilled rather than completed from a locus the row disagrees with"
    )
    chrom, start = getattr(row, "chrom", None), getattr(row, "start", None)
    twin = (
        pseudoautosomal_twin(
            chrom,
            start,
            getattr(row, "ref", None),
            [(locus.chrom, locus.start, locus.ref)],
            build=locus.genome_build,
        )
        if name == "chrom"
        else None
    )
    if twin:
        # RM492: the contig is the only difference, and it is one place.
        sentence += f" ({pseudoautosomal_twin_reading(authored=f'Y:{start}', twin=f'{twin[0]}:{twin[1]}')})"
    return sentence


def _locus_label(v: VariantRow) -> str:
    """`chrom:start ref>alts` for a message about a place, falling back to the key if it has none.

    Deliberately not `variant_key`: since 0.5 that is a `ga4gh:VA.…` digest for a resolved
    substitution, which names the variant precisely and tells a human nothing they can find in their
    own CSV.
    """
    if v.chrom is None or v.start is None:
        return str(v.variant_key)
    alleles = f" {v.ref}>{v.alts}" if v.ref and v.alts else f" {v.ref}" if v.ref else ""
    return f"{v.chrom}:{v.start}{alleles}"


def _examples(labels: list[str], limit: int = 3) -> str:
    """The first few labels, with a count of the rest — so one line stays one line."""
    shown = ", ".join(labels[:limit])
    return shown if len(labels) <= limit else f"{shown} … and {len(labels) - limit} more"


def _off_primary(row: ResolutionRow) -> bool:
    """A recorded GRCh38 placement to skip, leaving wrong-build evidence for RM666.

    ChromCell already folds primary names. ASSEMBLY_CONTIGS includes the GRCh38 primary
    assembly and every other assembly's named chromosomes. Keep the latter and scaffolds
    exclusive to another build visible to the post-fill refusal, just as for authored rows.
    """
    return (
        row.genome_build == "GRCh38"
        and row.status != "not_found"
        and row.chrom is not None
        and row.chrom not in ASSEMBLY_CONTIGS
        and sole_build_naming_contig(row.chrom) in (None, row.genome_build)
    )


def _off_primary_warning(rows: Iterable[ResolutionRow], genome_build: str) -> CodedWarning | None:
    """Count the active table once, independent of how many genotypes or tables use each key."""
    if genome_build != "GRCh38":
        return None
    count = sum(_off_primary(row) for row in rows)
    if not count:
        return None
    return CodedWarning(
        "resolution_off_primary",
        f"resolution.csv: ignored {count} locus row(s) off the GRCh38 primary assembly. "
        "Run just-dna-enricher enrich --rederive to refresh the table.",
    )


def usable_loci(rows: Sequence[ResolutionRow] | None, genome_build: str) -> list[ResolutionRow]:
    """Rows that are for this build and record an actual locus (not a `not_found` sentinel).

    The one placement predicate: the SNP-core fill, the positional fill, `unresolved_subjects` and
    `subjects.identity_placements` (RM362's "does the module sit here") all read a table through it, so
    a row that places nothing places nothing for every one of them. Public since that fourth caller.
    Skip stale GRCh38 alt, patch and decoy placements before choosing between fill and expansion
    (RM707). Keep the recorded rows intact for resolution_signature and reverse.
    """
    if not rows:
        return []
    return [
        r
        for r in rows
        if r.genome_build == genome_build
        and r.status != "not_found"
        and r.chrom is not None
        and not _off_primary(r)
    ]


def withdrawn_refusals(
    variants: list[VariantRow],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    warnings: list[str] | None = None,
) -> list[str]:
    """The one resolution refusal that is fatal in **both** modes, as finished sentences (RM207).

    A merged or absent rsID leaves the annotation intact — the module is dated, or the label is
    unserved. An unplaced *withdrawn* one is dbSNP repudiating the variant, so the annotation may be describing
    something that does not exist; carrying it under `best_effort` would be publishing a claim its own
    source has retracted. A curator or an offline lookup of a dbSNP unsupported record can supply it.

    **Sentences rather than names**, which is where this differs from `unresolved_subjects` beside it.
    That one returns subjects and lets each caller phrase them, because both phrasings are one short
    clause. This message names two things — the subject *and* the retracted rsID — and the standing
    rule is to share the predicate and copy the error; copying a sentence with two interpolations into
    a second caller is how the two drift, so the sentence is shared too and there is one of it.

    Empty for a non-GRCh38 module, where `resolve_from_table` skips resolving wholesale.
    """
    return withdrawn_key_refusals(
        (v.variant_key for v in variants if v.variant_key), resolution, genome_build, warnings=warnings
    )


def retracted_but_placed(
    rsid: str, fetched_at: str | None, release: str | None, authority: str | None
) -> CodedWarning:
    """Build the warning for a retracted rsID with a recorded placement."""
    placement = {
        "ensembl": "Ensembl's placement",
        "dbsnp": "the archived dbSNP placement",
    }.get(authority or "", "the recorded placement")
    date = fetched_at[:10] if fetched_at else "unknown"
    return CodedWarning(
        "rsid_retracted_but_placed",
        f"dbSNP retracted {rsid} (fetched_at {date}, dbsnp_history_release {release or 'unknown'}). "
        f"The compile used {placement}.",
    )


def placed_withdrawals(rows: Iterable[ResolutionRow]) -> dict[str, tuple[ResolutionRow, CodedWarning]]:
    """One evidence row and warning per id. A sibling locus can provide the placement."""
    withdrawals: dict[str, list[ResolutionRow]] = {}
    placements: dict[str, ResolutionRow] = {}
    for row in rows:
        rsid = row.rsid or row.variant_key
        if row.rsid is None and not RSID_PATTERN.fullmatch(rsid):
            continue
        if row.rsid_status == "withdrawn":
            withdrawals.setdefault(rsid, []).append(row)
        if row.chrom is not None and row.start is not None:
            placements.setdefault(rsid, row)

    findings: dict[str, tuple[ResolutionRow, CodedWarning]] = {}
    for rsid, evidence in withdrawals.items():
        if rsid not in placements:
            continue
        # Prefer a row carrying both facts. Among equivalent loci use the authored key and
        # locus index so enrichment and pre-flight read the same provenance in either table order.
        row = min(evidence, key=lambda r: (r.chrom is None or r.start is None, r.variant_key, r.locus_index))
        place = row if row.chrom is not None and row.start is not None else placements[rsid]
        warning = retracted_but_placed(rsid, row.fetched_at, row.dbsnp_history_release, place.authority)
        findings[rsid] = row, warning
    return findings


def withdrawn_key_refusals(
    keys: Iterable[str],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    warnings: list[str] | None = None,
    _on_refusal: Callable[[str], None] | None = None,
) -> list[str]:
    """Read a withdrawal under the authored key, before the fill can change any identity."""
    if genome_build != "GRCh38":
        return []
    out: list[str] = []
    placed = placed_withdrawals(row for rows in resolution.values() for row in rows)
    # Report a withdrawal once even if another locus or authored key records it too.
    # Keep ambiguity independent: the old first-match loop let a withdrawal on the first
    # locus hide an ambiguity on a later one, even though they answer different questions.
    seen: set[str] = set()
    for key in dict.fromkeys(keys):
        for locus in resolution.get(key_variant(key), ()):
            if locus.rsid_status != "withdrawn":
                continue
            # One sentence per retraction, but every key resting on it loses its rows.
            rsid = locus.rsid or key
            if rsid not in placed and _on_refusal is not None:
                _on_refusal(key)
            if rsid in seen:
                continue
            seen.add(rsid)
            if finding := placed.get(rsid):
                _, warning = finding
                if warnings is not None and warning not in warnings:
                    warnings.append(warning)
                continue
            out.append(
                CodedError(
                    "rsid_withdrawn",
                    f"{key}: dbSNP has WITHDRAWN {locus.rsid or key} — the variant itself was "
                    f"retracted, so the annotation resting on it may be describing nothing. Remove the "
                    f"row or re-key it onto a coordinate; this refuses in best_effort too, unlike a "
                    f"merged or absent rsid.",
                )
            )
    return out


def _rsid_supplier(loci: Sequence[ResolutionRow]) -> ResolutionRow | None:
    return next((lo for lo in loci if lo.rsid is not None), None)


_ALTERNATES_NOTE = "The other rsIDs are in resolution.csv's rsid_alternates where the enricher wrote them."


def _duplicate_label(v: object, rows: list[ResolutionRow], genome_build: str) -> str | None:
    """Describe a positional fill only when every recorded candidate has the same known allele ID."""
    authored = getattr(v, "authored_ident", None) or ()
    if "chrom" not in authored or "rsid" in authored:
        return None
    # The back-fill records the alternatives together on member 0. An injected subject may have
    # more members, and each vrs_id cell can itself name several ALTs or have an unidentified ALT.
    loci = usable_loci(rows, genome_build)
    supplier = _rsid_supplier(loci)
    # `placed_at_merge_target` is the placement half only (RM548): a placed merge and a placed
    # withdrawal both carry a history read this table cannot replay, so both withhold the label.
    if supplier is None or any(
        lo.status == "ambiguous"
        and (lo.genome_build != genome_build or lo.chrom is None or lo.placed_at_merge_target)
        for lo in rows
    ):
        return None
    ids = {allele_id for lo in loci for allele_id in (split_vrs_ids(lo.vrs_id) or [None])}
    if len(ids) != 1 or None in ids:
        return None
    # No candidate count gates acceptance: rsid_alternates does not survive reverse.
    # The authored position and common VRS id do survive, so both laps accept the label.
    stated = _stated_allele(v)
    detail = f" ({stated})" if stated else ""
    return f"{getattr(v, 'variant_key', None)}{detail}, label {supplier.rsid}"


def _pick_text(subject: str) -> str:
    # A history read's alternatives (placed merge or withdrawal, RM548) and an ordinary pick's
    # alternatives alike are enrichment-time evidence. Reverse does not carry them on the next lap.
    return ambiguous_pick(subject=subject, observed="rsid resolved as AMBIGUOUS", remedy=_ALTERNATES_NOTE)


def _duplicate_warnings(examples: list[str], tables: str = "") -> list[str]:
    if not examples:
        return []
    return [
        CodedWarning(
            "rsid_ambiguous_one_variant",
            f"{len(examples)} position-authored row(s){tables} have multiple rsIDs for one variant. "
            f"Each label is dbSNP's unmerged duplicate rsID for that variant, not an identity fact. "
            f"{_ALTERNATES_NOTE} {_examples(examples)}.",
        )
    ]


def _other_ambiguous_warnings(
    subjects: dict[str, list[tuple[str, object]]],
    resolution: dict[str, list[ResolutionRow]],
    genome_build: str,
) -> list[str]:
    warnings: list[str] = []
    for key, citations in sorted(subjects.items()):
        rows = resolution.get(key_variant(key), [])
        if not any(lo.status == "ambiguous" for lo in rows):
            continue
        tables = " in " + ", ".join(sorted({table for table, _ in citations}))
        duplicates = [_duplicate_label(row, rows, genome_build) for _, row in citations]
        if all(example is not None for example in duplicates):
            warnings.extend(_duplicate_warnings([ex for ex in duplicates if ex is not None], tables))
        else:
            # 0.12 accepts these subjects under strict. P3 keeps this warning on one channel in
            # both modes until 1.0, when strict can refuse the pick as it does in variants.csv.
            warnings.append(
                CodedWarning(
                    "rsid_ambiguous",
                    f"{_pick_text(key)} Cited by {len(citations)} row(s){tables}; strict refuses this from 1.0.",
                )
            )
    return warnings


def _ambiguous_findings(
    variants: list[VariantRow], resolution: dict[str, list[ResolutionRow]], genome_build: str
) -> tuple[list[LadderFinding], list[str]]:
    """Classify each authored row once. The original ladder names its first ambiguous member."""
    if genome_build != "GRCh38":
        return [], []
    ladders: list[LadderFinding] = []
    duplicates: list[str] = []
    for v in variants:
        rows = resolution.get(key_variant(v.variant_key or ""), [])
        first = next((lo for lo in rows if lo.status == "ambiguous"), None)
        if first is None:
            continue
        example = _duplicate_label(v, rows, genome_build)
        if example is not None:
            duplicates.append(example)
            continue
        ladders.append(
            LadderFinding(
                CodedWarning("rsid_ambiguous", _pick_text(str(v.variant_key))),
                refusal=_ambiguous_refusal(v, first),
            )
        )
    return ladders, _duplicate_warnings(duplicates)


def _ambiguous_refusal(v: VariantRow, lo: ResolutionRow) -> str:
    # The history lane's candidate list is a snapshot observation that reverse does not carry.
    candidates = (
        f" (candidates: {lo.rsid_alternates})" if lo.rsid_alternates and not lo.placed_at_merge_target else ""
    )
    subject = f"table=resolution.csv, subject={v.variant_key}, member={lo.locus_index}"
    # The one caller that must tell a merge from a withdrawal (RM548): only a merge has a target
    # to record, so it asks the withdrawal reading by name before the placement half.
    if lo.placed_withdrawal:
        remedy = (
            f"In overrides.csv, add an update row for {subject} setting field=status to resolved, to "
            "accept the placement Ensembl records; dbSNP lists this rsID as withdrawn, so there is no "
            "merge target to record"
        )
    elif lo.placed_at_merge_target:
        remedy = (
            f"In overrides.csv, keep the authored rsID. Add update rows for {subject} to record "
            "the verified target in rsid_current, its chrom, start, ref and alts, and status=resolved"
        )
    else:
        remedy = (
            f"In overrides.csv, add two update rows for {subject}: set field=rsid to the chosen "
            "rsID and field=status to resolved"
        )
    return (
        f"{v.variant_key}: the resolution table marks this rsid ambiguous{candidates}. "
        "The label is a deterministic pick among equals, not a fact; an all-or-nothing artifact "
        f"should not rest on it. {remedy}, or compile without strict."
    )


def ambiguous_refusals(
    variants: list[VariantRow], resolution: dict[str, list[ResolutionRow]], genome_build: str
) -> list[str]:
    """The ambiguous labels strict refuses, using the compile's classification and remedy."""
    ladders, _ = _ambiguous_findings(variants, resolution, genome_build)
    return [finding.text(strict=True) for finding in ladders]


def ambiguous_warnings(
    variants: list[VariantRow], resolution: dict[str, list[ResolutionRow]], genome_build: str
) -> list[str]:
    """The ambiguity findings that best_effort reports, including its shared duplicate-label warning."""
    ladders, warnings = _ambiguous_findings(variants, resolution, genome_build)
    return warnings + [finding.warning for finding in ladders]


def unresolved_subjects(
    variants: list[VariantRow], resolution: dict[str, list[ResolutionRow]], genome_build: str
) -> list[str]:
    """Authored rows the injected table cannot place, named by rsID (or `variant_key`).

    The predicate `resolve_from_table` will apply, factored out so the pre-flight can ask it **before**
    resolution runs and reach the same answer the compile does (S76). A row is unplaceable when it
    authors no coordinate of its own and the table holds no usable locus for its key — the same
    `usable_loci` filter the fill uses, so a `not_found` sentinel and a row recorded under another
    build count as no locus here exactly as they do there.

    Deliberately **not** a re-derivation of the compile's check: `compile_module` runs its refusal over
    `outcome.variants`, the post-expansion list, and the two agree because a subject with no usable
    locus is carried through the expansion unchanged. Sharing the predicate is what keeps that true —
    a second implementation beside the first is the drift this returns instead of.

    Empty for a non-GRCh38 module, where `resolve_from_table` skips wholesale rather than resolving
    less: reporting every row unplaceable there would restate the skip warning once per row and blame
    the table for a limit of the tier.
    """
    if genome_build != "GRCh38":
        return []
    return sorted(
        v.rsid or v.variant_key or ""
        for v in variants
        if v.chrom is None and not usable_loci(resolution.get(key_variant(v.variant_key or "")), genome_build)
    )


def _coord_update(row: ResolutionRow) -> dict[str, object]:
    """The coordinate fields a fill copies onto a VariantRow (matches the DuckDB path's locus dict)."""
    return {"chrom": row.chrom, "start": row.start, "ref": row.ref, "alts": row.alts}


def hosting_verdict(genotype: str, ref: str | None, alts: str | None) -> bool | None:
    """Can a locus spelling `{ref} ∪ alts` host `genotype`? **Three-valued** (RM31).

    `True` it can, `False` it positively cannot, `None` this tier cannot tell — the house algebra, and
    the third value is the whole point: an indel has several valid spellings, so a string comparison
    reporting "does not fit" was asserting a verdict it had not reached.

    The ladder, in order, and the order is load-bearing:

    1. **No `ref`/`alts` recorded → `True`.** Nothing is known about the locus's alleles and rejecting
       for lack of evidence is worse than accepting. Unchanged.
    2. **`*` abstains — on both sides — and the rest is still judged (RM59).** `*` says *this sample's
       allele could not be observed here*; it names no allele, so a locus cannot fail to offer it and
       cannot contradict it, and it belongs in the allele algebra on neither side. Without this the
       widening that made `*/G` authorable would be self-defeating: no source spells `*` in an ALT list,
       so an rsid-authored `*/G` resolved against a `G>A` locus fell through to step 6 and came back a
       confident **`False`** — the locus dropped from the expansion, the row unresolved, and `strict`
       refusing over a finding no authored edit could clear. Dropping the member rather than the whole
       verdict is what keeps the *observable* half sharp: `*/T` at a `G>A` locus is still `False`,
       because the `T` really is a contradiction. Nothing observable on either side is `None`.

       **The locus side is not optional, and the first cut got this wrong** on the reasoning that a `*`
       in `ref`/`alts` is reachable today, so excluding it might move an existing verdict. It does move
       existing verdicts, and it is still right: `parsimony_reduce` cannot strip a shared flank past a
       member that has none, so a `*` left in the locus stops the set reducing and collapses RM31 —
       `hosting_verdict('C/CAG', 'AGAG', 'AG')` is `True` while `…('C/CAG', 'AGAG', 'AG,*')` was
       `False`, refusing a correctly transcribed indel under `--strict` and telling the author to
       "replace it with the alleles the locus actually has". `ALT=AG,*` is ordinary joint-caller output.

       **What that costs is measured, and it is not only acceptances.** Swept over every star-free
       genotype — i.e. everything authorable before RM59 — against loci with and without a `*`: for a
       locus spelled in nucleotides **nothing changes at all**, and for a locus spelling `*` verdicts
       move in *both* directions, `None → False` among them. Those are corrections. `*` was doing two
       things to the arithmetic at once, blocking the flank strip and lending its own single character
       to `_indel_shaped`'s length set, so `ref=AGAG alts=AG,*` stayed unreduced, read as indel-shaped,
       and withheld on calls that were decidable all along — a genotype naming an allele the locus does
       not have escaped the finding. Same bug class as the RM5 guard's stated reason: characters counted
       out of a token that spells no sequence. No reference example carries a `*`, so the corpus could
       not have shown any of this.
    3. **The raw strings match → `True`.** Checked *before* any normalization, so *this step* can only
       ever gain acceptances: whatever passed the raw comparison before still passes it, byte for byte.
       Step 2 sits above it and costs it nothing, *provably* rather than nearly — the called side is
       stripped first, so `*` is never on the left of the subset test, and dropping it from the right
       therefore cannot change the answer. **The guarantee stops here**: steps 5–8 are arithmetic over
       the *reduced* sets, and stripping the locus does change those, in both directions (see step 2).
    4. **Either side names a symbolic allele → `None`.** A `<DEL:1500>` has no sequence, so it has no
       flank for `parsimony_reduce` and nothing to compare character by character — and a symbolic
       allele exists *because* the exact sequence is not known, so even two stated lengths that differ
       are summary information rather than grounds for a contradiction. Undecided, never "no match"
       (RM5). Below the raw comparison, so `<DEL:1500>` against a locus spelling `<DEL:1500>` still
       matches exactly.
    5. **The reduced allele sets match → `True`.** `alleles.parsimony_reduce` strips the flank each
       collection shares, leaving the event; ClinVar's `C/CAG` and Ensembl's `AGAG>AG` both reduce to
       `{'', 'AG'}`, the SHOX 2 bp deletion that used to resolve to `not_found`.
    6. **The locus is a substitution or MNV → `False`.** No flank, so no spelling freedom: an `A/G`
       genotype at a `C>T` locus is a real contradiction, and must stay one (a strand flip is exactly
       what that check catches).
    7. **The genotype names fewer than two distinct alleles → `None`.** A homozygous `C/C` carries no
       frame — one string has nothing to be relative to — so against an indel locus there is genuinely
       nothing to compare. Reported as undecided, never as a contradiction. A `*/C` reaches this too
       once the `*` has abstained, and for the same reason: one string has nothing to be relative to.
    8. **An event length the locus does not offer → `False`.** The confident negative:
       left-alignment moves an indel, it never changes how many bases the event adds or removes, so a
       1 bp insertion cannot be a 2 bp deletion however it is spelled.
    9. **Otherwise → `None`.** Same lengths, different content: one variant rotated inside a repeat, or
       two different variants, and only the reference sequence can say which. The enricher can settle
       it (seqrepo); the compiler holds no reference by charter (P2), so it withholds.

    Public because **both** resolvers must agree on it: this module's injected-table path and the
    deprecated DuckDB path in `just-dna-enricher`. Digest parity between the two is a documented
    guarantee, so a filter applied on one side only would silently break it.
    """
    if not ref or not alts:
        return True
    locus = {ref.strip().upper()} | {a.strip().upper() for a in alts.split(",") if a.strip()}
    called = {a.upper() for a in split_genotype(genotype)}

    # RM59, and kept visibly separate from the RM5 guard below it because they are separate axes: this
    # one drops a *member* that makes no claim, that one withholds the whole *verdict* because a claim
    # cannot be compared. `*` is not an allele — it reports that the sample's allele could not be
    # observed here — so it is neither offered by a locus nor contradicted by one, and every step from
    # here on is a comparison of characters it has none of. Removing it leaves the observable half to be
    # judged normally; removing it and finding nothing left means nothing was seen at all.
    #
    # **Both sides, and the locus side is not optional.** A `*` in `alts` is what a joint-called VCF
    # writes, and left in the locus set it silently defeats `parsimony_reduce`: the shared flank cannot
    # be stripped past a member that has none, so `parsimony_reduce({'AGAG','AG','*'})` returns the set
    # unreduced and RM31's reconciliation collapses — `hosting_verdict('C/CAG', 'AGAG', 'AG')` is `True`
    # while `hosting_verdict('C/CAG', 'AGAG', 'AG,*')` was a confident `False`, refusing a correctly
    # transcribed indel under `--strict` and advising the author to "replace it with the alleles the
    # locus actually has". One rule on both sides is also the only consistent reading: an allele the
    # algebra must ignore cannot be one the algebra ignores in one direction.
    #
    # **Above the raw comparison, not below it**, which is the opposite of where the RM5 guard sits and
    # is forced rather than chosen: the whole point is that the *rest* of the call must still be matched
    # against the locus, and `*/G` at a `G>A` locus is exactly the case — `{'*','G'}` is not a subset,
    # so below the comparison it fell through to the substitution arm and came back a confident `False`.
    # It costs the raw comparison nothing, and provably rather than nearly: `called` is stripped first,
    # so `*` is not on the left of the subset test, and dropping it from the right therefore cannot
    # change the answer. Nothing reachable before RM59 could put one in a genotype at all.
    called = {a for a in called if not is_unobservable_allele(a)}
    locus = {a for a in locus if not is_unobservable_allele(a)}
    if not called or not locus:
        return None

    if called <= locus:
        return True

    # RM5. A symbolic allele names a variant whose sequence is deliberately unspelled, so from here on
    # every step is a comparison of *characters* and there are none to compare: `parsimony_reduce`
    # would treat `<DEL:1500>` as a nine-character sequence, `_indel_shaped` would read its bracket
    # count as an event length, and step 8 would then return a confident `False` on arithmetic over a
    # token. Undecided is the honest answer, and it only ever *adds* acceptances (`genotype_fits`
    # keeps an undecided locus), so no expansion and no digest moves for a module spelling in bases.
    if any(is_symbolic_allele(a) for a in locus | called):
        return None

    called_events = parsimony_reduce(called)
    locus_events = parsimony_reduce(locus)
    if len(called_events) > 1 and called_events <= locus_events:
        return True
    if not _indel_shaped(locus_events):
        return False
    if len(called) < 2:
        return None
    if not _indel_shaped(called_events):
        return False
    lengths = {len(event) for event in locus_events}
    if any(len(event) not in lengths for event in called_events - locus_events):
        return False
    return None


def undecided_reason(genotype: str, ref: str | None, alts: str | None) -> str:
    """Why `hosting_verdict` withheld — the clause a caller appends when the answer was `None`.

    **`None` has five causes and the message asserted one of them.** Both reporting sites — this
    module's expansion warning and the enricher's twin — said *"the two spellings describe events of
    the same size but different content, either one indel re-anchored inside a repeat or two different
    variants"*, which is step 9's cause and false for the other four: a symbolic allele was never
    compared at all (RM5), an all-`*` call observed nothing and an all-`*` locus offers nothing (RM59),
    and a homozygous call carries no frame. Stating a cause the tier did not establish is the same
    defect as the `([], None)` collapse S20 was filed for — two ways of returning nothing rendered as
    one sentence — and here it sends the reader to check a reference sequence for a row where no
    reference could help.

    Mirrors `hosting_verdict`'s withholding branches **in its order**, so the two answer the same
    question the same way; a test walks every `None`-producing shape and asserts the pairing, which is
    what keeps a sixth branch from quietly inheriting a fifth's explanation.

    The sets are built exactly as the predicate builds them — including dropping an empty `ref` rather
    than folding `""` in, which would put a member in `locus` that is neither observable nor an allele
    and quietly defeat the branch below it. Keeping the two constructions identical is the entire point
    of the pair.
    """
    locus = {a.strip().upper() for a in (ref or "", *(alts or "").split(",")) if a.strip()}
    called = {a.upper() for a in split_genotype(genotype)}
    observable_called = {a for a in called if not is_unobservable_allele(a)}
    observable_locus = {a for a in locus if not is_unobservable_allele(a)}

    if not observable_called:
        return (
            "the call observed no allele at this position at all — every member is VCF's `*`, so "
            "there is nothing to match against the locus and nothing a reference could settle"
        )
    if not observable_locus:
        return "the locus records no allele that is not VCF's `*`, so it offers nothing to match"
    if any(is_symbolic_allele(a) for a in observable_locus | observable_called):
        return (
            "a symbolic/structural allele names a variant whose sequence is deliberately unspelled, "
            "so the two were never compared character by character — undecided, not a mismatch"
        )
    if len(observable_called) < 2:
        return (
            "the genotype names one distinct allele, so it carries no flank to be relative to and "
            "the spelling cannot be reconciled against an indel locus"
        )
    return (
        "the two spellings describe events of the same size but different content, which is either "
        "one indel re-anchored inside a repeat or two different variants, and telling those apart "
        "needs the reference sequence (run the enricher)"
    )


def contradiction_reason(genotype: str, ref: str | None, alts: str | None) -> str:
    """Why `hosting_verdict` was a confident `False` — `undecided_reason`'s twin, same contract (S85).

    **`False` has two causes and the enricher's message asserted one of them for both.** Step 8 is the
    event-length arm — a 1 bp insertion cannot be a 2 bp deletion however it is spelled — and *"the
    event sizes differ, which re-anchoring cannot change"* is its reason. Step 6 is the substitution/MNV
    arm, where the sizes are identical and what makes the verdict confident is the *absence of a flank*:
    same-length alleles have no spelling freedom, so a genotype naming alleles the locus does not offer
    is a real contradiction. Saying "the event sizes differ" there is a false claim about two 1 bp
    substitutions, and it sends the author hunting a second variant sharing the rsID.

    The case that made this worth splitting is a strand flip: a paper's supplementary published against
    hg19 spells the submitted strand, so an authored `A/G` meets GRCh38's `C>T`. The verdict is correct
    — on the strand it is written on, that genotype really cannot be hosted — and the *remedy* is a
    column the old sentence never mentioned. So the flip is named where it is established, and the
    step-6 fallback stays honest about what it did not establish rather than inventing a cause.

    Mirrors `hosting_verdict`'s `False` branches in its order, for the reason its twin does: a test
    walks every `False`-producing shape and asserts the pairing, so a third arm cannot silently inherit
    a second's explanation.
    """
    if strand_flip_explains(genotype, ref, alts):
        return (
            f"the authored alleles are the reverse complement of this locus's — reading {genotype} on "
            "the other strand fits it exactly. The source HAS this variant; what does not match is the "
            "strand your alleles are written on, which is what a supplementary table published against "
            "an older assembly usually carries. Check the strand before looking for a second variant"
        )
    locus = {a.strip().upper() for a in (ref or "", *(alts or "").split(",")) if a.strip()}
    called = {a.upper() for a in split_genotype(genotype)}
    observable_locus = {a for a in locus if not is_unobservable_allele(a)}
    observable_called = {a for a in called if not is_unobservable_allele(a)}
    if not _indel_shaped(parsimony_reduce(observable_locus)):
        return (
            "the locus is a substitution or MNV, so its alleles have no shared flank to re-anchor on "
            "and there is no other spelling of them: the genotype names an allele this locus does not "
            "offer. Either it is a different variant sharing the rsID, or the alleles were transcribed "
            "from a record this one is not"
        )
    if not _indel_shaped(parsimony_reduce(observable_called)):
        return (
            "the genotype's alleles are all the same length while the locus's are not, so the two "
            "describe different events rather than two spellings of one"
        )
    return (
        "the event sizes differ, which re-anchoring cannot change, so this is a different variant "
        "sharing the rsID rather than another spelling"
    )


def _indel_shaped(events: frozenset[str]) -> bool:
    """Whether a reduced allele set describes an indel — i.e. its members differ in length.

    A substitution or MNV reduces to same-length members, and same-length members cannot be re-anchored:
    there is no shared flank to move. That is what separates "this is a different variant" from "this
    might be the same variant spelled differently", and it is why a strand-flipped SNV genotype stays a
    hard contradiction rather than becoming undecidable.
    """
    return len({len(event) for event in events}) > 1


def genotype_fits(genotype: str, ref: str | None, alts: str | None) -> bool:
    """Whether a locus can host `genotype`, collapsing "cannot tell" into "keep it".

    The boolean face of `hosting_verdict`, kept because both resolvers and three call sites read it, and
    because the collapse it performs is the module's existing doctrine: **only a positive contradiction
    rejects.** An undecidable spelling is therefore kept, exactly as a locus with no recorded alleles is.
    A caller that needs to *report* the difference asks `hosting_verdict` instead.
    """
    return hosting_verdict(genotype, ref, alts) is not False


#: One locus as `site_verdicts` reads it: `(chrom, start, ref, alts)`, `alts` comma-joined.
LocusSpelling = tuple[str | None, int | None, str | None, str | None]


def frame_reading(genotype: str, loci: Sequence[LocusSpelling]) -> frozenset[int] | None:
    """Which of a key's loci a genotype names, read in the frame of one of their refs (RM381), or `None`.

    A source can spell every ALT of a site against one shared padded ref (the split Ensembl repo's
    `16:23635706 GTT>G / GT / GTTT`), and a genotype authored from such a record keeps that frame
    (`G/GTTT`, the 2 bp deletion and the 1 bp insertion). The readers hand each ALT on in its own
    spelling (`G>GT`, `GT>G`, `GTT>G`), so a genotype must be read the same way: each allele is trimmed
    against a candidate frame with `alleles.trim_allele`, the one trim the readers use, and the frame
    names the loci whose own spelling each allele trims to. Pure string work, so it is offline too, and
    the padded and the trimmed spelling of one event name the same locus (`@one-normalizer-two-spellings`).

    The candidate frames are the loci's own refs (the padded site ref is one of them when the site has
    the ALT that pads it; `GTT>G` does here). A frame the genotype's own allele equals is a ref/ALT
    reading (`G/GT` in `G` is the insertion, in `GT` the deletion: both are kept, RM270's either-reading
    rule); a frame in which every allele is an ALT is a compound het, and is read only when no ref/ALT
    reading exists, so `G/GT` is never the two deletions of the frame `GTT`. `None` when no frame names
    every allele: the caller asks `hosting_verdict` per locus, as before.
    """
    called = sorted(
        {a.strip().upper() for a in split_genotype(genotype) if a.strip() and not is_unobservable_allele(a)}
    )
    if not called:
        return None
    spelled: list[tuple[str, int, str, frozenset[str]] | None] = []
    for chrom, start, ref, alts in loci:
        if chrom is None or start is None or not ref or not alts:
            spelled.append(None)
            continue
        spelled.append(
            (
                str(chrom),
                int(start),
                ref.strip().upper(),
                frozenset(a.strip().upper() for a in alts.split(",")),
            )
        )
    readings: dict[bool, set[int]] = {True: set(), False: set()}
    for frame in spelled:
        if frame is None:
            continue
        chrom, start, ref, _ = frame
        named: set[int] = set()
        for allele in called:
            if allele == ref:
                continue
            spelling = trim_allele(start, ref, allele)
            hit = {
                k
                for k, locus in enumerate(spelled)
                if locus is not None
                and (locus[0], locus[1], locus[2]) == (chrom, *spelling[:2])
                and spelling[2] in locus[3]
            }
            if not hit:
                break
            named |= hit
        else:
            if named:
                readings[ref in called] |= named
    for kind in (True, False):
        if readings[kind]:
            return frozenset(readings[kind])
    return None


def site_verdicts(genotype: str, loci: Sequence[LocusSpelling]) -> list[bool | None]:
    """`hosting_verdict` for each of a key's loci, the genotype read in its site's frame where it needs one (RM381).

    Per locus first, as always. `frame_reading` then decides two cases the per-locus strings cannot:

    * **A padded genotype** (its two alleles share a flank past the anchor, `GTT/GTTT`, `AGA/AGAGA`):
      it names one record's ALT in that record's frame, so the loci the reading names host it and the
      other loci **at the same site** (`chrom`, `start`) do not. Per locus, the direction-blind string
      algebra would also accept the sibling it does not name (`AGA/AGAGA` reduces like the deletion).
    * **No locus hosts it alone** (a compound het spelled in a padded frame, `G/GTTT` on
      `GTT>G,GT,GTTT`): the loci the reading names host it, one allele each.

    Otherwise nothing moves: a caller-spelled `G/GT` keeps RM270's either reading, and a homozygote keeps
    the one-to-many expansion (`@membership-union`, COMPILER.md § Resolution). A locus at another site
    (a paralog, a PAR partner) always keeps its own verdict. Both resolvers and the compiler's expansion
    and membership ask this, so the tiers read one genotype one way.
    """
    per_locus = [hosting_verdict(genotype, ref, alts) for _, _, ref, alts in loci]
    named = frame_reading(genotype, loci)
    if named is None:
        return per_locus
    called = sorted(
        {a.strip().upper() for a in split_genotype(genotype) if a.strip() and not is_unobservable_allele(a)}
    )
    padded = len(called) == 2 and trim_allele(0, called[0], called[1])[1:] != (called[0], called[1])
    if padded:
        sites = {(loci[k][0], loci[k][1]) for k in named}
        return [
            True if k in named else False if (chrom, start) in sites else verdict
            for k, ((chrom, start, _, _), verdict) in enumerate(zip(loci, per_locus, strict=True))
        ]
    if all(verdict is False for verdict in per_locus):
        return [True if k in named else verdict for k, verdict in enumerate(per_locus)]
    return per_locus


def _expansion_key(locus: ResolutionRow, genome_build: str) -> str:
    """The key an expansion member is re-keyed to, as `resolve_from_table` mints it."""
    return derive_variant_key(None, locus.chrom, locus.start, locus.ref, locus.alts, build=genome_build)


#: `ResolutionRow.placement_verdict`'s member that says a second source placed this locus as the same event (RM267).
PLACED_SAME_EVENT = "same_event"
#: The member that says the second source was asked and could not judge (no reference sequence): never agreement.
PLACED_UNDECIDED = "undecided"
#: The phrase the sentence for a mirrored site judged only `undecided` carries, pinned (`@warning-text-is-api`).
UNDECIDED_PHRASE = "could not decide whether either is the same event"


_Claim = tuple[str | None, str | None, int | None, str | None]
_EventClaim = tuple[str | None, str | None, int | None, str | None, str | None, str | None]


def mirror_exclusions(
    loci: Mapping[str, Sequence[LocusSpelling]],
    *,
    claims: Iterable[_Claim | _EventClaim],
    stopped: set[str] | None = None,
) -> dict[str, set[int]]:
    """Indices of whole loci ruled out by the module's allele statements (RM674).

    Supply every (rsid, chrom, start, statement, ref, alts) before deduplication.
    A four-cell claim states neither ref nor alts. A ref constrains the decision
    but never votes. Optionally collect vetoed rsIDs for the enricher's hosting
    filter, which needs to distinguish a veto from an ordinary tie.
    """
    grouped: dict[KeyVariant, list[_EventClaim]] = {}
    for claim in claims:
        rsid = claim[0]
        if not rsid:
            continue
        key = key_variant(rsid)
        if key in loci and len(loci[key]) > 1:
            grouped.setdefault(key, []).append((*claim, None, None) if len(claim) == 4 else claim)

    excluded: dict[str, set[int]] = {}
    for key, rows in grouped.items():
        sites: dict[tuple[str, int], dict[str, list[int]]] = {}
        for i, (chrom, start, ref, alts) in enumerate(loci[key]):
            direction = _indel_direction(ref, alts)
            if chrom is not None and start is not None and direction:
                site = (key_compared("chrom", chrom), start)
                sites.setdefault(site, {}).setdefault(direction, []).append(i)
        for (chrom, start), directions in sites.items():
            if len(directions) != 2:
                continue
            votes: set[str] = set()
            events: list[tuple[str, set[str]]] = []
            for _, contig, pos, statement, ref, alts in rows:
                if pos is not None and pos != start:
                    continue
                if contig is not None and key_compared("chrom", contig) != chrom:
                    continue
                if ref:
                    events.append((key_allele("ref", ref), _alt_set(alts)))
                elif statement:
                    votes.update(
                        key_allele("allele", a)
                        for a in split_genotype(statement)
                        if a and not is_unobservable_allele(a) and not is_symbolic_allele(a)
                    )
            if not votes:
                continue
            # Only loci under one reference can jointly cover the calls. An
            # authored ALT list can be a subset of a source's multi-ALT list.
            by_direction: dict[str, dict[str, set[str]]] = {}
            for direction, indices in directions.items():
                groups = by_direction.setdefault(direction, {})
                for i in indices:
                    _, _, ref, alts = loci[key][i]
                    groups.setdefault(key_allele("ref", ref or ""), set()).update(_alt_set(alts))
            covers = {
                direction
                for direction, groups in by_direction.items()
                if any(votes <= {base, *alternates} for base, alternates in groups.items())
            }
            if len(covers) != 1:
                continue
            if any(
                {d for d, groups in by_direction.items() if base in groups and alts <= groups[base]} != covers
                for base, alts in events
            ):
                # One veto restores the entire rsID, including any earlier site.
                excluded.pop(key, None)
                if stopped is not None:
                    stopped.add(key)
                break
            for direction, indices in directions.items():
                if direction not in covers:
                    excluded.setdefault(key, set()).update(indices)
    return excluded


def _alt_set(alts: str | None) -> set[str]:
    return {key_allele("alts", a) for a in (alts or "").split(",") if a.strip()}


_ChosenSites = dict[str, set[tuple[str | None, int | None]]]


def _mirror_candidates(
    table: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    claims: Iterable[_Claim | _EventClaim],
) -> tuple[dict[str, list[ResolutionRow]], _ChosenSites]:
    """Narrow the placement view only. Reverse and the signature need the full recorded facts."""
    if not table or genome_build != "GRCh38":
        return table, {}
    groups = {key: usable_loci(rows, genome_build) for key, rows in table.items() if len(rows) > 1}
    if not groups:
        return table, {}
    excluded = mirror_exclusions(
        {key: [(r.chrom, r.start, r.ref, r.alts) for r in rows] for key, rows in groups.items()},
        claims=claims,
    )
    if not excluded:
        return table, {}
    candidates = table.copy()
    chosen: _ChosenSites = {}
    for key, indices in excluded.items():
        removed = [groups[key][i] for i in indices]
        chosen[key] = {(lo.chrom, lo.start) for lo in removed}
        candidates[key] = [lo for lo in table[key] if lo not in removed]
    return candidates, chosen


def _row_claims(rows: Iterable[BaseModel]) -> Iterable[_EventClaim]:
    for row in rows:
        if names_locus(row):
            yield (
                getattr(row, "rsid", None),
                _chrom(row),
                _start(row),
                _stated_allele(row),
                getattr(row, "ref", None),
                getattr(row, "alts", None),
            )


def _indel_direction(ref: str | None, alts: str | None) -> str | None:
    """`insertion` when every ALT is longer than `ref`, `deletion` when every ALT is shorter, else `None`."""
    ref = (ref or "").strip()
    tokens = [a.strip() for a in (alts or "").split(",") if a.strip()]
    if not ref or not tokens:
        return None
    if all(len(a) > len(ref) for a in tokens):
        return "insertion"
    if all(len(a) < len(ref) for a in tokens):
        return "deletion"
    return None


@dataclass
class _MirroredFill:
    loci: list[ResolutionRow]
    filled: list[ResolutionRow]
    claimed_keys: list[str]


def _settle_mirrored_spellings(
    genotype: str,
    usable: list[ResolutionRow],
    authored_rows: set[tuple[str, str]],
    genome_build: str,
    *,
    chosen: set[tuple[str | None, int | None]] | None = None,
) -> tuple[list[ResolutionRow], dict[tuple[str | None, int | None], _MirroredFill]]:
    """Return the fill candidates after witness and coordinate claims, and each mirror's final reading."""
    # Each spelling must host the genotype on its own. A compound het in a padded frame may need
    # both loci to host it and already names both events (RM449).
    by_site: dict[tuple[str | None, int | None], list[ResolutionRow]] = {}
    for lo in usable:
        if hosting_verdict(genotype, lo.ref, lo.alts) is not False:
            by_site.setdefault((lo.chrom, lo.start), []).append(lo)
    mirrors = {
        site: loci
        for site, loci in by_site.items()
        if {"insertion", "deletion"} <= {_indel_direction(lo.ref, lo.alts) for lo in loci}
    }
    # Exclusion removes a direction, not the site's history. Witnesses
    # still settle competing spellings within the surviving direction.
    if chosen:
        mirrors.update({site: group for site, group in by_site.items() if site in chosen})
    if not mirrors:
        return usable, {}

    dropped: set[int] = set()
    for loci in mirrors.values():
        witnessed = [lo for lo in loci if lo.placement_verdict == PLACED_SAME_EVENT]
        if witnessed:
            witnessed_ids = {id(lo) for lo in witnessed}
            dropped.update(id(lo) for lo in loci if id(lo) not in witnessed_ids)

    # A lone witnessed fill keeps its rsID key. Only an expansion re-keys its rows and can
    # collide with an authored (variant_key, genotype); a paralog outside a mirror still refuses.
    candidates = [lo for lo in usable if id(lo) not in dropped]
    claimed: dict[tuple[str | None, int | None], list[str]] = {}
    if authored_rows and len(candidates) > 1:
        for lo in candidates:
            site = (lo.chrom, lo.start)
            # A direction picked from the module still belongs to a mirror.
            # A coordinate claim can narrow it further after witness settlement.
            if site in mirrors or (chosen and site in chosen):
                key = _expansion_key(lo, genome_build)
                if (key, genotype) in authored_rows:
                    # A substitution at the mirror may have a VRS key that names no position.
                    label = f"{key} ({lo.chrom}:{lo.start})" if key.startswith("ga4gh:") else key
                    mirrors.setdefault(site, by_site.get(site, [lo]))
                    claimed.setdefault(site, []).append(label)
                    dropped.add(id(lo))

    fills = {
        site: _MirroredFill(loci, [lo for lo in loci if id(lo) not in dropped], claimed.get(site, []))
        for site, loci in mirrors.items()
        # A lone winner does not read as two events. Keep the finding for
        # genuine alternatives and coordinate claims, including empty fills.
        if len(loci) > 1 or site in claimed
    }
    return [lo for lo in usable if id(lo) not in dropped], fills


def _spellings(loci: list[ResolutionRow]) -> str:
    return ", ".join(f"{lo.ref}>{lo.alts}" for lo in loci)


def _mirrored_finding(rsid: str, site: str, fills: dict[str, _MirroredFill]) -> str:
    fill = next(iter(fills.values()))
    # Claims depend on genotype. If rows have different fills, name each row's actual spellings in
    # the site's one finding; a blanket statement about both spellings would be false for one row.
    if any(row != fill for row in fills.values()):
        rows = []
        for genotype, row in fills.items():
            outcome = f"{genotype} fills {_spellings(row.filled) or 'no spelling'}"
            if row.claimed_keys:
                outcome += (
                    f" and is not filled on {', '.join(row.claimed_keys)} because the module "
                    "authors that coordinate row with the same genotype, which picks that event"
                )
            rows.append(outcome)
        sentence = f"{rsid}: at {site}, where an insertion and a deletion share allele spellings, {', '.join(rows)} (RM449)"
        # A genotype no claim narrowed still fills both events, and its reader needs what the one-genotype
        # sentence gives: why both are kept and how to pick one (RM513).
        both = [g for g, row in fills.items() if _fills_both_events(row.filled)]
        if not both:
            return sentence
        why, _, tail = _placement_reason([lo for g in both for lo in fills[g].filled])
        one = len(both) == 1
        return (
            f"{sentence}; {', '.join(both)} {'is' if one else 'are'} filled on both because {why}. "
            f"If {'that row is' if one else 'those rows are'} about one of them, replace {'it' if one else 'them'} "
            f"with a row authoring that event's coordinate and re-run the enricher so the table files it{tail}"
        )

    genotypes = ", ".join(fills)
    subject = f"its row's genotype {genotypes}" if len(fills) == 1 else f"the genotypes {genotypes}"
    if fill.claimed_keys:
        verb = "is" if len(fills) == 1 else "are"
        return (
            f"{rsid}: {subject} {verb} not filled on {', '.join(fill.claimed_keys)}, because the module "
            f"authors that coordinate row with the same genotype, which picks that event (RM449)"
        )
    spelled = _spellings(fill.loci)
    if len(fill.filled) < len(fill.loci):
        others = _spellings([lo for lo in fill.loci if lo.placement_verdict != PLACED_SAME_EVENT])
        subject = f"the genotype {genotypes} reads" if len(fills) == 1 else f"the genotypes {genotypes} read"
        return (
            f"{rsid}: {subject} as an insertion and as a deletion at {site} "
            f"({spelled}), opposite events spelled with the same strings, so which one the row means "
            f"could not be decided from its genotype; the placement a second source witnessed as the "
            f"same event, {_spellings(fill.filled)}, is filled and {others} is not (RM449)"
        )

    lead = f"{rsid}: its row's genotype reads as an insertion and as a deletion at {site} ({spelled}), "
    why, tag, tail = _placement_reason(fill.loci)
    if tag == "same_event":
        return (
            lead + f"and {why}, so the row's one claim is filled on two "
            "opposite events (RM449). If it is about one of them, replace the rsID row with a row "
            "authoring that event's coordinate, and re-run the enricher so the table files it"
        )
    remedy = (
        "If the row is about one of them, replace it with a row authoring that event's "
        "coordinate and re-run the enricher so the table files it"
    )
    return lead + f"and {why}, so both are filled as before ({tag}). {remedy}{tail}"


def _fills_both_events(filled: list[ResolutionRow]) -> bool:
    return {"insertion", "deletion"} <= {_indel_direction(lo.ref, lo.alts) for lo in filled}


def _placement_reason(loci: list[ResolutionRow]) -> tuple[str, str, str]:
    """Why both spellings of a mirrored site stay filled: the reason, its tag, and the hint after the remedy.

    The tag is `same_event` when a second source placed both, else the item the reason was written for.
    """
    verdicts = {lo.placement_verdict for lo in loci}
    online = "; an online run records the witness"
    if PLACED_SAME_EVENT in verdicts:
        return "a second source places both under this rsID", "same_event", ""
    if verdicts == {None}:
        return (
            "no second source was asked where either is placed (`placement_verdict` is empty: an "
            "offline run, a ClinVar fill, or a table written before 0.8)",
            "RM449",
            online,
        )
    if verdicts <= {None, PLACED_UNDECIDED}:
        return (
            f"the second source asked {UNDECIDED_PHRASE} (`placement_verdict` is `undecided`: a run "
            "with no reference sequence, such as an offline one)",
            "RM449",
            online,
        )
    return (
        "the second source asked placed neither as the same event (`placement_verdict` is "
        "`unplaced`: it holds no counterpart under this rsID)",
        "RM453",
        "",
    )


def _hostable_loci(
    loci: list[ResolutionRow], genotype: str, *, chosen: set[tuple[str | None, int | None]] | None = None
) -> tuple[list[ResolutionRow], list[ResolutionRow], list[ResolutionRow]]:
    """Split candidate loci into those that can host `genotype`, those that cannot, and the undecidable.

    A one-to-many rsid carries **one** authored genotype onto **N** loci, and those loci need not be
    interchangeable: dbSNP tags several records at one position with a single rsid — in
    `reference_examples/pathogenic_clinvar/`, `rs281864532` is `G>GT`, `GT>G` *and* `GTT>G` — and a
    genotype written for one of them can name an allele another does not have. Emitting every locus
    produced rows asserting an allele that is not there, and reverse then wrote those fabrications out as
    authored data.

    Three channels, because `hosting_verdict` has three answers. A locus with no `ref`/`alts` recorded
    and one whose spelling cannot be reconciled without the reference are both **kept** — the doctrine is
    that only a positive contradiction rejects — but the undecided ones are returned separately so the
    caller can say which it is. Silently keeping them under the same label as a clean match is how the
    original message came to assert "a different variant sharing the rsID" about a SHOX deletion that was
    simply spelled two ways.
    """
    usable: list[ResolutionRow] = []
    rejected: list[ResolutionRow] = []
    undecided: list[ResolutionRow] = []
    # RM381: read in its site's frame, so a padded genotype and the per-ALT pieces meet (`site_verdicts`).
    verdicts = site_verdicts(genotype, [(lo.chrom, lo.start, lo.ref, lo.alts) for lo in loci])
    for locus, verdict in zip(loci, verdicts, strict=True):
        # RM381 may recognize a compound call collectively. After an
        # exclusion each surviving mirror candidate must also host that
        # call on its own, even when there is just one left (§7.1).
        if chosen and (locus.chrom, locus.start) in chosen and verdict is not False:
            verdict = hosting_verdict(genotype, locus.ref, locus.alts)
        if verdict is False:
            rejected.append(locus)
            continue
        usable.append(locus)
        if verdict is None:
            undecided.append(locus)
    return usable, rejected, undecided


def _par_pairs(loci: list[ResolutionRow], genome_build: str) -> list[tuple[str, str]]:
    """Which of these loci are the same pseudoautosomal place spelled on the other contig.

    Returns `[(x_spelling, y_spelling)]` as `chrom:start` labels, in the loci's own order. Empty when
    the expansion is a genuine multi-locus one — paralogs, patch scaffolds — which is what the
    expansion was built for and what the generic message is right about.
    """
    places = {
        (lo.chrom, lo.start, lo.ref or "", lo.alts or ""): lo
        for lo in loci
        if lo.chrom is not None and lo.start is not None
    }
    pairs: list[tuple[str, str]] = []
    for lo in loci:
        if lo.chrom != "X" or lo.start is None:
            continue
        partner = par_partner(lo.chrom, lo.start, build=genome_build)
        if partner is not None and (partner[0], partner[1], lo.ref or "", lo.alts or "") in places:
            pairs.append((f"{lo.chrom}:{lo.start}", f"{partner[0]}:{partner[1]}"))
    return pairs


def _expansion_warning(rsid: str, per_row: list[list[ResolutionRow]], genome_build: str) -> str:
    """Describe a one-to-many expansion — and say which KIND of many it is.

    A paralogous rsID and a pseudoautosomal one produce the same row count for opposite reasons: the
    first is several distinct places, the second is **one place spelled on two contigs**. Reporting both
    with "a consumer can count them" told a SHOX author to count ten findings as twenty. The compiler
    can tell them apart offline — `chrom`, `start` and the PAR intervals are all it needs — so it says
    which.

    **One sentence per rsID, over every authored row at it** (S33). `per_row` carries the usable loci
    judged for each authored row separately, because `_hostable_loci` asks the question per genotype
    and two rows at one key can legitimately reach different loci. The union is what "maps to N loci"
    means; the sum is what "expanded to M rows" means, and the two come apart exactly when the author
    wrote more than one genotype — the shape that made the old per-row copy say "2 rows" of an
    artifact that gained four.

    **And it says what those rows are, because that is the half a reader gets wrong.** Only one member
    of an expansion can match a given genotype; the rest are well-formed rows asserting the authored
    conclusion beside a locus that cannot carry it. A reader doing anything but a position join —
    counting rows, classifying them, asking what the module says about a reference-homozygous subject
    — reads those as claims the module never made.

    The compiler only *describes* this; it never drops the locus. Which loci reach the table is the
    enricher's decision (`enrich.select_par_representative`, which keeps the X spelling by default),
    because that choice has to be recorded in injected data to survive
    `compile → reverse → compile` — a compiler-side prune would fail Principle 7.
    """
    seen: dict[tuple[int, str | None, int | None, str | None, str | None], ResolutionRow] = {}
    for usable in per_row:
        for lo in usable:
            seen.setdefault((lo.locus_index, lo.chrom, lo.start, lo.ref, lo.alts), lo)
    loci = _sorted_loci(list(seen.values()))
    rows = sum(len(u) for u in per_row)
    authored = len(per_row)
    # "N rows from M authored genotype(s)" only earns its place when M > 1; on the ordinary
    # single-genotype expansion the two numbers are the same and the clause is noise.
    from_clause = f" from {authored} authored genotype(s)" if authored > 1 else ""
    pairs = _par_pairs(loci, genome_build)
    if len(pairs) * 2 == len(loci):
        spellings = "; ".join(f"{x} and {y}" for x, y in pairs)
        return (
            f"{rsid} is pseudoautosomal: it maps to {len(loci)} loci ({spellings}) that are "
            f"{len(pairs)} place(s), because PAR1/PAR2 are shared between X and Y. Expanded to "
            f"{rows} rows{from_clause}, so count distinct findings by rsid rather than by row — and "
            f"note that a standard GRCh38 analysis set hard-masks the Y PAR, so the Y row matches "
            f"nothing there. Re-run the enricher without --keep-par-twin to record the X spelling "
            f"alone."
        )
    return expanded_to_multiple_loci(
        subject=rsid,
        loci=len(loci),
        rows=rows,
        where=" in the resolution table",
        from_clause=from_clause,
        keying="one per (authored genotype, locus) pair and each keyed by its coordinate",
        reader_note=(
            "Only the locus whose alleles can carry a given genotype can match it, so the rest are "
            "well-formed rows that assert nothing about a subject — count findings by rsid, and do "
            "not read a row as a standalone claim about its locus."
        ),
    )


def spelling_caveat(ref: str | None, alts: str | None) -> str:
    """The clause to append when a "cannot host" verdict is really about allele *spelling*.

    Empty for a locus spelled in nucleotides, which is nearly all of them, so a caller can append it
    unconditionally.

    `hosting_verdict` reaches `False` for a substitution locus by set difference, and it is right to: a
    substitution has no shared flank, so no spelling freedom, so `A/G` at a `C>T` locus is a real
    contradiction and must stay one — that is what makes the strand-flip check sharp. But it reaches the
    same `False` when the locus is spelled `T>Y`, and there the mismatch is between the *cell* and the
    nucleotide alphabet, not between the genotype and the variant. Reporting the generic message there
    sends the author to re-examine a genotype that was correct all along.

    Three reasons reach this caveat, kept apart because what the author does next differs: an ambiguity
    code is an uncertainty that can never be expanded into definite alleles (expanding `N` to `A,C,G,T`
    asserts four alleles nobody stated), a well-formed symbolic allele is *held* by the grammar since
    RM5 and so is never a spelling defect at all, and everything else non-nucleotide is a grammar gap.
    None is repaired here — this tier reports.

    **`*` is the fourth classification and is excluded here (RM59)**, because `hosting_verdict` strips
    it from both sides before comparing, so it can no longer contribute to the `False` this sentence
    explains. Left in, it inverted the caveat's whole point: `genotype=C/G` at `ref=A alts="T,*"` is a
    real genotype error, and the author was told to read it as a spelling problem instead.
    """
    offenders = {
        allele: reason
        for allele, reason in non_nucleotide_alleles(ref, alts).items()
        if not is_unobservable_allele(allele)
    }
    if not offenders:
        return ""
    return (
        " Read that as a spelling problem rather than a variant one: the locus records "
        + _spelling_clauses(offenders)
        + "."
    )


def _spelling_clauses(offenders: dict[str, str]) -> str:
    """One clause per reason present, each carrying **its own** consequence.

    Shared with `compiler._spelling_because` in spirit and deliberately not in code: the two sit in
    different call sites of the same finding and read differently around it. What must not diverge is
    the *classification*, and that is `alleles.non_nucleotide_reason`, imported by both.

    **Every reason the classifier can return needs an arm here, and the failure is silent.** The
    offenders are already non-empty when the caller builds its sentence, so a reason with no clause
    does not raise — it drops the allele from the explanation, and a locus whose *only* odd allele is
    unclassified yields "the locus records ." with nothing between. RM59 added the fourth reason and
    this is the second of the two builders; the first was updated in the same change, and the reason
    the pair is not one function is style at the call site, never the classification.
    """
    ambiguity = sorted(a for a, reason in offenders.items() if reason == "ambiguity")
    symbolic = sorted(a for a, reason in offenders.items() if reason == "symbolic")
    unobservable = sorted(a for a, reason in offenders.items() if reason == "unobservable")
    notation = sorted(a for a, reason in offenders.items() if reason == "notation")
    missing = sorted(a for a, reason in offenders.items() if reason == "missing")
    parts: list[str] = []
    if ambiguity:
        parts.append(
            f"{', '.join(repr(a) for a in ambiguity)} is an IUPAC ambiguity code rather than a "
            f"definite nucleotide (`Y` is C-or-T) — an uncertainty, so it is never expanded into the "
            f"alleles it could stand for and can match no genotype"
        )
    if symbolic:
        parts.append(
            f"{', '.join(repr(a) for a in symbolic)} is a symbolic/structural allele, which the "
            f"grammar holds (RM5) — it names a variant whose sequence is deliberately unspelled, so "
            f"comparing it against a spelled allele is undecided rather than a mismatch"
        )
    if unobservable:
        parts.append(
            f"{', '.join(repr(a) for a in unobservable)} is VCF's allele-missing-due-to-overlapping-"
            f"deletion marker (RM59) — it records what a call could not observe, so it names no allele "
            f"for a genotype to match, and it is a fact about a sample rather than a grammar gap a "
            f"release could close"
        )
    if notation:
        parts.append(
            f"{', '.join(repr(a) for a in notation)} is neither a nucleotide string nor a symbolic "
            f"allele the format holds (a repeat notation like `AAAGGGGCG(2)`, a deletion spelling "
            f"like `DELTCT`, or a typo) — a grammar gap rather than a genotype error"
        )
    if missing:
        # Third reason, third consequence (RM58). Unlike the other two this one is not a limit of the
        # schema at all: `.` is VCF's MISSING marker, so the cell asserts that the record has no
        # alternate allele. Nothing can be widened to hold it and nothing can match it.
        parts.append(
            f"{', '.join(repr(a) for a in missing)} is VCF's MISSING marker rather than an allele — it "
            f"states that the record has no alternate allele, so no genotype can name it; leave the "
            f"cell empty instead"
        )
    return "; and ".join(parts)


def _sorted_loci(loci: list[ResolutionRow]) -> list[ResolutionRow]:
    """Deterministic expansion order, matching the resolver's `ORDER BY id, chrom, start, ref`."""
    return sorted(loci, key=lambda r: (r.locus_index, r.chrom or "", r.start or 0, r.ref or ""))


def _verify(v: VariantRow, loci: list[ResolutionRow], ladders: list[LadderFinding]) -> None:
    """Report when an authored rsid↔coordinate pair disagrees with the table.

    Warning in `best_effort`, refusal in `strict`, and the refusal says more than the warning does —
    which is why it is one `LadderFinding` rather than an append to each of two lists. The authored
    value wins either way: the row keeps what its author wrote, and since RM364 the table's locus rides
    `resolution_loci` beside it, so a reverse gives both back and the next compile reaches the same
    finding. Strict refuses for the contradiction itself: an all-or-nothing artifact builds only on an
    authored pair the table agrees with.
    """
    coordkey = derive_variant_key(None, v.chrom, v.start, v.ref)
    keys = {derive_variant_key(None, lo.chrom, lo.start, lo.ref) for lo in loci}
    if keys and coordkey not in keys:
        verdicts = recorded_verdicts(v.chrom, v.start, v.ref, loci, alts=v.alts)
        if SAME_EVENT in verdicts:
            # The enricher read the reference and recorded the authored pair as another spelling of the
            # locus's event (RM375): agreement, and the table's spelling rides `resolution_loci` back.
            return
        if UNDECIDED_EVENT in verdicts:
            message = (
                f"{v.rsid or coordkey} authored as {coordkey}, while the resolution table spells it "
                f"{sorted(keys)}: whether the two are one event in two spellings is undecided (the "
                f"enricher recorded `authored_event=undecided`)."
            )
            # Why strict declines here is an unsettled spelling, not an irreproducible artifact, and
            # neither side is the one to fix until it is settled (RM375).
            refusal = (
                message + " strict builds only on an authored pair the table agrees with, and this one is "
                "unsettled: re-derive online (`just-dna-enricher enrich --rederive`) so the enricher reads "
                "the reference, or author the VCF POS if the start is another convention's position; or "
                "compile without strict."
            )
        else:
            # A Y spelling of an X locus is one place, not a contradiction to hunt down: the hedge names
            # the twin and the spelling to author (RM492). The refusal stands, since a Y row selects no
            # record in a GRCh38 analysis set.
            twin = pseudoautosomal_twin(
                v.chrom,
                v.start,
                v.ref,
                ((lo.chrom, lo.start, lo.ref) for lo in loci),
                build=loci[0].genome_build,
            )
            message = coordinate_disagrees(
                subject=v.rsid or coordkey,
                authored=coordkey,
                reported=f"the resolution table maps it to {sorted(keys)}",
                reading=(
                    pseudoautosomal_twin_reading(authored=f"Y:{v.start}", twin=f"{twin[0]}:{twin[1]}")
                    if twin
                    else None
                ),
            )
            # Since RM364 the table's locus rides `resolution_loci` through a reverse, so the old reason
            # (the position is lost, the compile irreproducible) is false; strict refuses for the
            # contradiction itself, which the next lap reaches again (RM380).
            refusal = (
                message + " The authored value is kept and the table's position is carried beside it, so "
                "the next compile reaches this same finding: strict builds only on an authored pair the "
                "table agrees with. Fix one of the two, or compile without strict."
            )
            if not verdicts and _has_symbolic_alt(v.alts):
                refusal += (
                    " No recorded verdict applies to this symbolic allele. Run "
                    "`just-dna-enricher enrich --rederive` to judge the current ALT."
                )
            elif not verdicts and v.alts and any(lo.judged_coordinate for lo in loci):
                refusal += (
                    " No recorded verdict applies to this spelling. Run "
                    "`just-dna-enricher enrich --rederive` to judge the current ALT."
                )
                # Ask about the coordinate alone to find the ALTs the table agreed with there.
                agreed: set[str] = set()
                for lo in loci:
                    if not lo.judged_coordinate or SAME_EVENT not in recorded_verdicts(
                        v.chrom, v.start, v.ref, [lo]
                    ):
                        continue
                    parts = lo.judged_coordinate.split(":", 3)
                    if len(parts) == 4:
                        agreed.update(key_allele("alts", alt) for alt in parts[3].split(",") if alt.strip())
                if agreed:
                    refusal += (
                        f" The table records agreement for {', '.join(sorted(agreed))} at this coordinate, "
                        f"but not for {v.alts}. Re-deriving judges this ALT against the reference again, "
                        "and a wrong ALT stays refused. Correct the ALT if it does not spell the table's event."
                    )
                else:
                    # The compiler cannot tell "never judged" from "judged a different event" when the
                    # cell holds a verdict for another coordinate (a scoring term's, RM808), so say both.
                    refusal += (
                        " If this refusal is still here after re-deriving, the ALT was not judged the "
                        "table's event: correct the ALT or the coordinate."
                    )
            elif v.alts and "different_event" in verdicts:
                # A bare legacy verdict says nothing about the ALT, even at this coordinate.
                spelling = authored_coordinate_key(v.chrom, v.start, v.ref, alts=v.alts)
                if any(
                    lo.authored_event == "different_event" and lo.judged_coordinate == spelling for lo in loci
                ):
                    refusal += (
                        f" The stated ALT {v.alts} was judged a different event from the table's. "
                        "`enrich --rederive` cannot clear this disagreement. "
                        "Please correct the ALT or the coordinate."
                    )
        ladders.append(LadderFinding(CodedWarning("rsid_coordinate_disagrees", message), refusal=refusal))


#: The phrase `rsid_placements_disagree`'s sentence carries, pinned for a consumer that greps the manifest
#: (`@warning-text-is-api`; COMPILER.md § Warning texts).
PLACEMENTS_DISAGREE_PHRASE = "two placement sets for this one rsID"


def row_release(row: ResolutionRow) -> str | None:
    """The snapshot release a resolution row records as having answered it, or `None` when it records none.

    Read by name rather than as a field: the column (`source_release`, RM373) is an optional derived one,
    and a row written before it existed answers `None`, which is "not recorded", never "no release".
    """
    value = getattr(row, "source_release", None)
    return str(value) if value else None


def _place(row: ResolutionRow, genome_build: str) -> tuple[str, int]:
    """Where a locus is, with a pseudoautosomal Y spelling read as its X partner (one place, two contigs)."""
    # the placement check skips rows without a start before grouping
    if row.start is None:
        raise ValueError(f"cannot place {row.variant_key} without a start")
    return _folded_place(str(row.chrom), int(row.start), genome_build)


def _folded_place(chrom: str, start: int, genome_build: str) -> tuple[str, int]:
    if chrom == "Y":
        partner = par_partner(chrom, start, build=genome_build)
        if partner is not None:
            return partner
    return chrom, start


def pseudoautosomal_twin(
    chrom: str | None,
    start: int | None,
    ref: str | None,
    loci: Iterable[tuple[str | None, int | None, str | None]],
    *,
    build: str = "GRCh38",
) -> tuple[str, int] | None:
    """The X place an authored Y coordinate is the pseudoautosomal twin of, or `None` (RM492).

    A twin needs both halves of `@par-one-place`: the authored `(chrom, start)` is on Y and is the
    `par_partner` of one of `loci`, **and** that locus carries the same `ref`, since partner
    coordinates say "same place", never "same variant". A row with no `ref`, a locus at the partner
    position with another `ref`, an X coordinate, or a build with no PAR table all answer `None`, the
    withhold: the caller keeps its own sentence, which is never wrong, only less helpful. Only the Y
    direction is read, because the X spelling is the one the enricher keeps (`_folded_place` folds the
    same way); an X row against a Y-only table is not a case any lane writes.
    """
    if normalize_chrom(chrom) != "Y" or not ref:
        return None
    partner = par_partner(chrom, start, build=build)
    if partner is None:
        return None
    for locus_chrom, locus_start, locus_ref in loci:
        if (normalize_chrom(locus_chrom), locus_start) == partner and str(
            locus_ref or ""
        ).upper() == ref.upper():
            return partner
    return None


def _answer_label(key: str, loci: list[ResolutionRow], recorded: bool) -> str:
    shown = ", ".join(f"{lo.chrom}:{lo.start} {lo.ref}>{lo.alts}" for lo in _sorted_loci(loci))
    # The places the source offered beside the ones kept (RM387), which the comparison read too.
    offered = sorted({place for lo in loci for place in split_source_loci(lo.source_loci)})
    if offered:
        shown += f" (the source offered {', '.join(f'{c}:{p}' for c, p in offered)})"
    if not recorded:
        return f"under {key} at {shown}"
    releases = sorted({release for lo in loci if (release := row_release(lo))})
    stated = f"release {', '.join(releases)}" if releases else "release not recorded"
    return f"under {key} at {shown} [{stated}]"


def _spellings_judged_apart(full: list[ResolutionRow], other: list[ResolutionRow]) -> bool:
    """The enricher judged one answer's spelling left-aligned and the other's not (RM270's verdict)."""
    verdicts = {lo.left_aligned for lo in (*full, *other) if lo.left_aligned is not None}
    return verdicts == {True, False}


def placement_disagreements(rows: list[ResolutionRow], genome_build: str) -> list[LadderFinding]:
    """One rsID placed in two ways that do not agree, within one `resolution.csv` (RM374).

    **What one answer is.** A `variant_key` is one subject, and a re-run of the enricher replaces a
    subject's rows whole (`ResolutionRow._KEY_RULE = "subject"`), so the rows under one key are one answer
    and `locus_index` only orders the loci inside it. An rsID mapping to several loci within that one
    answer is the ordinary one-to-many case (`@membership-union`), never this finding. Two answers about
    one rsID are two KEYS whose rows carry it: the rsID's own key, which is the full answer (every locus
    the source placed it at that the authored allele can sit on), and a positional key whose rsID was
    back-filled, which answers for the one locus its row was authored at. The rsID's own key holds the
    loci the authored genotype can sit on, while the back-fill reads the source's unfiltered answer, so the
    full answer is those loci plus the `source_loci` its rows record: every place the links offered in the
    run that wrote them (RM387). Read without it, a positional row at a sibling locus the hosting filter
    left out was a second placement, and `--rederive` wrote the same table again.

    **The finding.** A positional answer whose locus is not among the full answer's loci: the table then
    holds one identity at two placements, which is what merge-not-clobber leaves behind when the source
    moved between runs (the 0.8 migration probe's `rs761191455`, `13:48041104 G>GG` from the old Ensembl
    release beside `13:48041103 T>TG` from the new). A pseudoautosomal Y locus is compared as its X
    partner, since the enricher keeps one contig of a PAR locus by default.

    **Where the table cannot tell, it withholds** rather than refuse:

    * no answer is keyed by the rsID itself — two positional rows labelled with one rsID may be two loci
      of a one-to-many rsID or one event spelled twice, and nothing here says which;
    * one key is never reported against itself, even holding two rows at one `locus_index` — a
      hand-filled table leaves `locus_index` at 0 for every locus of a one-to-many rsID, which looks
      exactly like two answers merged under one key; such a key is still the full answer the other keys
      are compared with;
    * an `ambiguous` row, whose rsID is a deterministic pick among candidates rather than a fact, and a
      row with no `start`, which places nothing;
    * two answers whose spellings the enricher judged, one `left_aligned=true` and the other `false`:
      within 0.8 a filled coordinate is written left-aligned, so a stale answer re-filled now would agree
      with the fresh one, and a true/false pair is one event spelled two ways in one release (an
      authored or snapshot spelling beside the respelled fill). `--rederive` would rewrite the same
      table, so that is the spelling question, not this one.

    Compared on `(chrom, start)`, not alleles: a stale allele SET under one key is the membership check's
    axis (`_check_allele_membership`), not a placement. GRCh38-bound like the rest of resolution (RM15).
    A ladder: a warning in `best_effort`, a refusal under `strict`.
    """
    if genome_build != "GRCh38":
        return []
    answers: dict[str, dict[str, list[ResolutionRow]]] = {}
    for row in usable_loci(rows, genome_build):
        if row.rsid is None or row.status == "ambiguous" or row.start is None:
            continue
        answers.setdefault(row.rsid, {}).setdefault(row.variant_key, []).append(row)
    findings: list[LadderFinding] = []
    for rsid in sorted(answers):
        by_key = answers[rsid]
        full = by_key.get(rsid)
        if full is None:
            continue
        # The source's whole answer, never the narrowed one (RM387): the rows under the rsID's key are the
        # loci its authored genotype can sit on, and `source_loci` records what the links offered beside
        # them, so a positional row at a sibling locus the filter left out is one answer, not two. A row
        # with no `source_loci` (none was dropped, or it predates the column) is read as the whole answer.
        places = {_place(lo, genome_build) for lo in full} | {
            _folded_place(chrom, start, genome_build)
            for lo in full
            for chrom, start in split_source_loci(lo.source_loci)
        }
        disagreeing = {
            key: loci
            for key, loci in sorted(by_key.items())
            if key != rsid
            and not {_place(lo, genome_build) for lo in loci} <= places
            and not _spellings_judged_apart(full, loci)
        }
        if not disagreeing:
            continue
        involved = [lo for loci in (full, *disagreeing.values()) for lo in loci]
        recorded = any(row_release(lo) for lo in involved)
        labels = [_answer_label(rsid, full, recorded)] + [
            _answer_label(key, loci, recorded) for key, loci in disagreeing.items()
        ]
        warning = (
            f"{rsid}: resolution.csv holds {PLACEMENTS_DISAGREE_PHRASE}, "
            f"{'; and '.join(labels)}{'' if recorded else ' (releases not recorded)'}. The answers do "
            f"not agree, which is what an earlier enrich's rows kept beside a later one's look like "
            f"(a re-run fills subjects it has no row for and never re-asks the rest), so a consumer "
            f"joining by position finds this variant at one placement and misses it at the other. "
            f"Re-derive the table (`just-dna-enricher enrich <spec-dir> --rederive`) or delete "
            f"resolution.csv and enrich again."
        )
        refusal = (
            f"{warning} Strict refuses until the table places each rsID one way: an artifact compiled "
            f"from it can publish one identity at two places."
        )
        findings.append(LadderFinding(CodedWarning("rsid_placements_disagree", warning), refusal=refusal))
    return findings


# The published just-dna-enricher 0.12.x imports these old private spellings, and its floors carry no cap, so a host
# that raises this package first must still import it (0.13 review round 1, C1). Remove them at the next major.
_retracted_but_placed = retracted_but_placed
_placed_withdrawals = placed_withdrawals
