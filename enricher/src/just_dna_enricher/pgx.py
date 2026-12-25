"""`enrich-pgx` — verify a module's star-allele tables against PharmVar/CPIC, and record the terms.

The fourth enrichment pass, and the first whose *primary* output is `sources.csv` rather than facts.
It does two jobs, in the shape the tier already uses everywhere else:

1. **Verify, never repair.** An authored `allele_function.csv` says CYP2C19 `*2` has no function; this
   pass asks PharmVar and CPIC whether they agree and reports the difference. Severity follows the
   mode (`best_effort` warns, `strict` refuses), with one deliberate exception below.
2. **Record the terms.** Every source consulted emits a `SourceRow`, so the compiled module carries a
   machine-readable statement of what it was built from and under what declaration.

**Generation is deliberately not automatic.** The PGx tables are *authored* `TABLE_KINDS`, not fact
sidecars — they carry `AuthoredModel` semantics, the reserved-namespace guard and raw-byte input
hashing. Having a network pass write them would blur exactly the authored/derived line the 0.5 rework
drew, and would hand the human author a file they never wrote but are accountable for. So `scaffold`
is a separate, explicit call that emits a starting CSV for a human to own, and the automatic pass only
ever reads.

**The function-status cross-check warns in both modes**, joining the ClinVar `clin_sig` exception, on
that exception's ground (RM580): a function grade is a clinical claim, and refusing a module because its
author's grade differs from CPIC's would make the format arbitrate a clinical dispute.

**PharmVar's function is CPIC's grade, as PharmVar displays it** (RM580, S217). PharmVar's own CYP2C19
GeneFocus says so verbatim (Botton et al., *Clin Pharmacol Ther* 2021, PMID 32602114, section "CYP2C19
Allele function"): "PharmVar displays CPIC allele clinical function, using respective CPIC terms", and an
allele CPIC has not graded is shown "not available" (`function not assigned` in its data). So the PharmVar
leg is not a second panel: it is a currency check against CPIC, which can differ from the CPIC leg only by
release. Both legs still run, because PharmVar may display a later CPIC release than the module was drafted
from, and that leg is then the only one that sees the re-grade. Where both state the **same** value against
an authored cell, the run reports one finding naming both (`_merge_on_value`); two values are two findings.

Source order for the star-allele layer is **PharmVar then CPIC**, on data-authority grounds: PharmVar
is the naming authority for CYP star alleles. This order follows the authority even though
CPIC function grades are CC0 and PharmVar bars sale.

**Snapshot first, live second, and `--offline` means the first only (RM38).** Both sources were
live-only, so `--offline` was a no-op that warned and returned, and a *hosted* enricher had exactly two
options: fetch a licence-gated source per request on the operator's own credentials, or skip the check.
Each leg now resolves a built snapshot first (`locations.resolve_{cpic,pharmvar}_reference`, or an
explicit path) and falls back to the live service only when there is none and the run is online. No
second flag: `--offline` is the switch and an explicit cache path is the inject-only escape hatch.

The route is **recorded, not implied** — `PgxResult.routes` says which answered, and a snapshot stamps
its release into `SourceRow.dataset`, the way the two gnomAD constraint routes already do. A consumer
must be able to tell a pinned file from a live API, because the two can differ by a release.
"""

import logging
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.manifest import VerificationRecord
from just_dna_format.pgx import AlleleFunctionRow, HaplotypeRow
from just_dna_format.sources import SourceRow, taints_commercial_use
from just_dna_format.spelling import gene_key
from pydantic import BaseModel

from just_dna_enricher.cpic import CpicClient, CpicError, CpicSnapshotClient, map_function_status
from just_dna_enricher.cpic_notation import draft_name
from just_dna_enricher.drafting import DRAFT_PROJECTIONS, draft_check
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import (
    CPIC_TERMS,
    PHARMVAR_TERMS,
    LicenseRefusal,
    SourceTerms,
    check_declared_use,
    effective_declared_use,
    sources_path,
    write_sources_csv,
)
from just_dna_enricher.locations import resolve_cpic_reference, resolve_pharmvar_reference
from just_dna_enricher.net import could_not_ask_reason
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.pharmvar import PharmVarClient, PharmVarError, PharmVarSnapshotClient
from just_dna_enricher.verification import ran, record_verification, skipped

logger = logging.getLogger(__name__)

#: What a leg records when it answered. Not a `VALID_VERIFICATION_SKIPS` member on purpose — this is
#: the one outcome that is not a skip, and giving it a name keeps the leg map single-typed.
_ANSWERED = "answered"

#: Why nothing was compared, for a run where no leg answered — ordered by how much the reader must do
#: beyond re-running. `not_permitted` needs a declaration, `no_reference` a key or a built snapshot,
#: `offline` egress, `unreachable` only a retry, and `not_requested` nothing but asking. Leading with
#: `not_permitted` is the case that matters: it is the one a reader would otherwise misdiagnose as a
#: network problem, which is exactly why the vocabulary refuses to fold it into `offline`.
# `tautology` sits LAST, and that placement is the point (RM73). The others say the source could not
# be consulted; this one says it was consulted and could not disagree. If one leg is tautological and
# the other genuinely could not run, the reader needs the absence — a remedy exists for it — so the
# absence wins the single `reason` slot.
_SKIP_PRECEDENCE: tuple[str, ...] = (
    "not_permitted",
    "no_reference",
    "retired",
    "offline",
    "unreachable",
    "not_requested",
    "tautology",
)


def _tautology_note(source: str, dataset: str | None) -> str:
    """Why a leg already established as a tautology cannot fail on this module.

    The same conjunction `clinical.tautology_reason` applies, in the same order and for the same
    reasons: the licence row must name **this** release (so the values really were copied out of what
    is about to be read) **and** the drafter's digest must still match (so no checked cell has moved
    since). Either half missing runs the leg, which is the conservative direction — and a live route,
    which states no release, therefore never skips.
    """
    projection = DRAFT_PROJECTIONS.get(source)
    column = projection.checked[0] if projection else "the checked column"
    return (
        f"{source}: this module's licence row records that these rows were drafted from {dataset}, "
        f"the release this leg reads, and every authored {column} still hashes to what the drafter "
        f"wrote — so each is a copy of the value it would be compared against. Edit any of them and "
        f"this leg runs again in full."
    )


class PgxEnrichmentError(RuntimeError):
    """Raised in strict mode when the PGx cross-check finds a discrepancy it will not carry."""


@dataclass
class FunctionConflict:
    """An authored allele function that a source does not support.

    `source` names one source, a join key into the licence table. `also` names the other sources that
    state the **same** value against the same authored cell (RM580): CPIC and PharmVar agreeing is one
    disagreement with the author, reported once, whoever copied whom. Sorted, so `source` is the first
    by name; empty for a finding one source alone makes.
    """

    gene: str
    allele: str
    authored: str | None
    reported: str | None
    source: str
    also: tuple[str, ...] = ()

    def __str__(self) -> str:
        if self.also:
            sources = " and ".join((self.source, *self.also))
            return f"{self.gene}{self.allele}: module says {self.authored!r}, {sources} say {self.reported!r}"
        return (
            f"{self.gene}{self.allele}: module says {self.authored!r}, {self.source} says {self.reported!r}"
        )


@dataclass
class PgxResult:
    rows: list[SourceRow] = field(default_factory=list)
    conflicts: list[FunctionConflict] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    mode: str = "best_effort"
    declared_use: str = "unstated"
    #: `source -> "snapshot" | "live"` for each leg that actually answered (RM38). A first-class
    #: answer rather than a log line: on a hosted deployment "did this reach PharmVar live?" is the
    #: question the whole cache exists to make answerable, and a caller renders it.
    routes: dict[str, str] = field(default_factory=dict)
    #: Legs that could run neither offline nor live, and why. Distinct from `skipped` (a licensing
    #: refusal) and from a `warning` (the source answered and something was odd) — tri-state, as
    #: everywhere: "did not run" is not "ran and found nothing".
    skipped_offline: list[str] = field(default_factory=list)
    #: `source -> declaration` for each leg whose declaration was read from the module's own licence
    #: table rather than the flag (S105, RM252). Empty when the flag decided every leg. Reported so
    #: the summary line can say where a declaration came from instead of printing `unstated` beside
    #: a leg that ran.
    recorded_use: dict[str, str] = field(default_factory=dict)
    #: Authored alleles an authority actually named back, which is the denominator the attestation
    #: records. Reported rather than left to a caller to recompute (RM40/RM41): the number is a
    #: property of the comparison, and one re-derived from `allele_function.csv` beside it would
    #: count claims no source has ever heard of as checked.
    compared: int = 0


#: The tables this pass takes its scope from, and the ones whose presence decides whether the check
#: applies to a module at all. One tuple rather than two lists, because the second question is only
#: ever asked about the first answer's inputs.
_GENE_TABLES: tuple[tuple[str, type[BaseModel], str], ...] = (
    ("allele_function.csv", AlleleFunctionRow, "gene"),
    ("haplotypes.csv", HaplotypeRow, "gene"),
)


def _module_genes(spec_dir: Path) -> list[str]:
    """The genes the module is about, from its own PGx tables, in first-occurrence order.

    Scope comes from the module saying which genes it covers; querying anything else would invent
    scope the author did not ask for (the same rule the gene-metrics pass follows).
    """
    genes: dict[str, str] = {}
    for name, model, attr in _GENE_TABLES:
        path = spec_dir / name
        if not path.exists():
            continue
        rows, errors, _ = load_csv_rows(path, model, name)
        if errors:
            raise PgxEnrichmentError(f"{name} is invalid: {errors[0]}")
        for row in rows:
            value = getattr(row, attr, None)
            if value:
                genes.setdefault(gene_key(value), value)
    return list(genes.values())


def _authored_functions(spec_dir: Path) -> list[AlleleFunctionRow]:
    path = spec_dir / "allele_function.csv"
    if not path.exists():
        return []
    rows, errors, _ = load_csv_rows(path, AlleleFunctionRow, "allele_function.csv")
    if errors:
        raise PgxEnrichmentError(f"allele_function.csv is invalid: {errors[0]}")
    return rows


#: PharmVar's spellings of "no function was assigned": its data's `function not assigned`, and the
#: `not available` its pages show for the same absence (Botton et al. 2021, "CYP2C19 Allele function"),
#: in case the API ever returns the page's word. An absence, never a value: an allele no panel grades
#: has no grade to compare (RM581, S218).
_PHARMVAR_NO_FUNCTION_STATED: frozenset[str] = frozenset({"function not assigned", "not available"})


def _pharmvar_function(raw: str | None) -> tuple[str | None, str | None]:
    """PharmVar's `function` word → `(member, unreadable)`, read through CPIC's closed map (RM581).

    PharmVar uses CPIC's terms, so `cpic.map_function_status` holds every word it states. Its absence
    is `(None, None)`, silently, as a blank is. Any other word is one this check cannot hold: it is
    withheld as `(None, word)`, and the caller says so, aggregated by word. Never the word itself as a
    value: no authored cell can equal a non-member, so every such allele was a certain conflict.
    """
    word = " ".join((raw or "").split()).lower()
    if not word or word in _PHARMVAR_NO_FUNCTION_STATED:
        return None, None
    member = map_function_status(word)
    return (member, None) if member is not None else (None, word)


def _unreadable_note(source: str, words: Counter[str]) -> list[str]:
    """One sentence for every word a leg could not read, with a count each, or none."""
    if not words:
        return []
    listed = ", ".join(f"{word!r} ({count})" for word, count in sorted(words.items()))
    return [
        f"{source}: {sum(words.values())} allele(s) carry a function word this check cannot read, so "
        f"they were not compared: {listed}."
    ]


def _allele_key(keyed_gene: str, allele: str) -> tuple[str, str]:
    """The key both sides of `_compare` meet on: the gene as `gene_key` gave it, the allele as the drafter writes it.

    The caller keys the gene (`_allele_key(gene_key(row.gene), …)`), so the normalizer sits at the
    comparison site where `test_one_normalizer_per_kind` reads it.

    `draft_name(x) or x` (RM582): CPIC names DPYD's alleles `c.1905+1G>A (*2A)` and the drafter writes
    `c.1905+1G>A(*2A)`; a star allele, `Reference` and any name the drafter cannot write pass unchanged.
    """
    return keyed_gene, draft_name(allele) or allele


def _merge_on_value(conflicts: list[FunctionConflict]) -> list[FunctionConflict]:
    """One finding per (allele, stated value), naming every source that states it (RM580).

    Keyed on the value (`@a-cell-key-carries-the-value-when-two-rows-may-state-two-claims`), never on a
    claim about who copied whom: two sources stating one value against the author are one disagreement,
    and two values are two. In the order each first occurred, so the output does not depend on a set.
    """
    groups: dict[tuple[str, str, str | None], list[FunctionConflict]] = {}
    for conflict in conflicts:
        groups.setdefault((gene_key(conflict.gene), conflict.allele, conflict.reported), []).append(conflict)
    merged: list[FunctionConflict] = []
    for group in groups.values():
        sources = sorted({c.source for c in group})
        first = group[0]
        merged.append(
            FunctionConflict(
                first.gene, first.allele, first.authored, first.reported, sources[0], tuple(sources[1:])
            )
        )
    return merged


def _normalize_allele(gene: str, allele: str) -> str:
    """`CYP2C19*2` and `*2` are the same allele — PharmVar prefixes the gene, this workspace does not."""
    return allele.removeprefix(gene)


def _compare(
    authored: list[AlleleFunctionRow],
    reported: dict[tuple[str, str], str | None],
    source: str,
) -> tuple[list[FunctionConflict], set[tuple[str, str]]]:
    """Authored function vs a source's, for the alleles both name. Silence where either is unknown.

    Returns the conflicts **and the alleles actually compared**, because the denominator has to come
    off the comparison rather than be recounted beside it (`enrich._verification_records`' rule). An
    authored claim about an allele this authority has never listed was not checked against anything,
    and counting it would let the attestation report a clean comparison that was never put.
    """
    conflicts: list[FunctionConflict] = []
    compared: set[tuple[str, str]] = set()
    # The source's gene against the authored one by `gene_key` (RM363): PharmVar writes `CYP2C19`, and an
    # authored `Cyp2c19` is the same gene, not an allele no authority lists. The allele through the
    # drafter's translation on both sides (RM582), so a drafted HGVS name meets CPIC's spelling.
    by_key: dict[tuple[str, str], str | None] = {}
    for (gene, allele), function in reported.items():
        key = _allele_key(gene_key(gene), allele)
        # Two source names meeting at one key with two values: neither is compared, rather than
        # whichever was read last. The translation is one to one over CPIC's names today (all 1,378 in
        # the 2026-09-02 snapshot, measured 2026-12-20), so this is the withhold for a source that changes.
        by_key[key] = function if key not in by_key or by_key[key] == function else None
    for row in authored:
        if row.function_status is None:
            continue
        theirs = by_key.get(_allele_key(gene_key(row.gene), row.allele))
        if theirs is None:
            continue
        compared.add((gene_key(row.gene), row.allele))
        if theirs != row.function_status:
            conflicts.append(FunctionConflict(row.gene, row.allele, row.function_status, theirs, source))
    return conflicts, compared


type _Cpic = CpicClient | CpicSnapshotClient
type _Pharm = PharmVarClient | PharmVarSnapshotClient


def enrich_pgx(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    declared_use: str = "unstated",
    use_pharmvar: bool = True,
    use_cpic: bool = True,
    write: bool = True,
    cpic_cache: Path | None = None,
    pharmvar_cache: Path | None = None,
    pharmvar_client: PharmVarClient | PharmVarSnapshotClient | None = None,
    cpic_client: CpicClient | CpicSnapshotClient | None = None,
) -> PgxResult:
    """Cross-check the module's PGx tables and record what was consulted, into `sources.csv`.

    `declared_use` is a third orthogonal axis, never folded into `mode`: `mode` says how hard to fail
    on a finding, this says who is using the data and why. A source that forbids sale is *skipped*
    when nothing was declared (conservative — the tool must not assert a purpose for the user) and
    *refuses* when `commercial` was declared (a direct contradiction).

    `offline` is real as of 0.5.1: each leg resolves a built snapshot first and only reaches the live
    service when there is none and the run is online. Offline with no snapshot is a **skip with a
    reason** (`skipped_offline`), never a silent pass and never a failure — a source the deployment
    cannot reach is not a finding about the module.
    """
    require_species(spec_dir, pass_name=enrich_pgx.__name__)
    spec_dir = Path(spec_dir)
    result = PgxResult(mode=mode, declared_use=declared_use)

    genes = _module_genes(spec_dir)
    if not genes:
        note = (
            "PGx cross-check skipped: the module names no genes in allele_function.csv or "
            "haplotypes.csv, so there is nothing to check against."
        )
        result.warnings.append(note)
        if not any((spec_dir / name).exists() for name, _, _ in _GENE_TABLES):
            # **Not attested, and this is the one skip that must not be** — `clinpgx._attest`'s rule,
            # which applies here for its own reason. A module carrying neither PGx table has no star
            # allele for PharmVar or CPIC to have an opinion about, so the check does not *apply*
            # rather than having failed to run; recording it would mine a nonce, create a
            # `verification.json` on a module that never asked for one, and publish a
            # `manifest.verification` block about a question this module cannot pose.
            return result
        # A table that is present and names no gene is a different answer: the check applies, and it
        # had nothing in scope.
        return _attest(
            result,
            spec_dir,
            write=write,
            record=skipped("allele_function", "nothing_to_check", detail=note),
        )
    authored = _authored_functions(spec_dir)
    # Alleles carrying an authored `function_status`, which are the only claims this check has to
    # put. A module that lists its alleles and states no function for any of them has nothing for an
    # authority to disagree with, and saying so is not the same as saying they all agreed.
    claims = {(gene_key(row.gene), row.allele) for row in authored if row.function_status is not None}
    compared: set[tuple[str, str]] = set()
    # `source -> what became of its leg`, one of the `VALID_VERIFICATION_SKIPS` members or
    # `_ANSWERED`. Recorded per leg because two authorities answer this one check and the record
    # carries one reason: with nothing answering, *which* absence it was decides what a reader does
    # next, and the ordering below is what picks between them.
    legs: dict[str, tuple[str, str]] = {}
    releases: dict[str, str | None] = {}
    #: An answered leg over rows drafted from its own release and edited since (RM560): its count
    #: includes copies, and the record says so.
    copies: dict[str, str] = {}
    drafted_copies: int | None = None
    copied_keys: set[tuple[str, str]] = set()

    # Existing rows are authoritative and are never clobbered, matching `enrich()`. The path comes from
    # the shared resolver like every other pass's (RM51): this is the one whose *primary* output is
    # this table, so a private literal here would re-create the retired spelling beside the alias.
    existing_path = sources_path(spec_dir, error=PgxEnrichmentError)
    existing: dict[RowKey, SourceRow] = {}
    if existing_path.exists():
        rows, errors, _ = load_csv_rows(existing_path, SourceRow, existing_path.name)
        if errors:
            raise PgxEnrichmentError(f"existing {existing_path.name} is invalid: {errors[0]}")
        existing = {merge_key(r): r for r in rows}
    if declared_use == "commercial":
        # The CC0 `cpic` row no longer refuses a commercial flag by itself (RM721), but a module that
        # already records no-sale annotation terms (CPIC's definitions, a pre-0.15 `cpic` row, PharmVar)
        # contradicts it: refuse, as `draft` does, rather than report a commercial run over them.
        no_sale = sorted({row.source for row in existing.values() if taints_commercial_use(row)})
        if no_sale:
            raise LicenseRefusal(
                f"A commercial declaration conflicts with the no-sale terms {existing_path.name} records for "
                f"{', '.join(no_sale)}. Review those rows, or check a module drafted under CC0 terms only."
            )

    emitted: list[SourceRow] = []

    def consult[T: _Cpic | _Pharm](
        terms: SourceTerms,
        enabled: bool,
        resolve: Callable[[], tuple[T, bool, str] | None],
        read: Callable[[T], tuple[dict[tuple[str, str], str | None], list[str]]],
    ) -> None:
        """Gate one source on the declared use, pick its route, read it. Records terms either way.

        `resolve` returns `(client, owned, route)` or `None` when neither a snapshot nor a live route
        is available — which is a *skip with a reason*, not a failure.
        """
        nonlocal drafted_copies
        if not enabled:
            legs[terms.source] = ("not_requested", f"{terms.source}: the caller switched this leg off.")
            return
        # The module's own recorded declaration counts when the flag states none (S105, RM252): a
        # module drafted under `--use non-commercial` carries that row for CPIC, and this check was
        # saying "no use was declared" about the file it had just read. Per leg — a declaration for
        # CPIC says nothing about PharmVar, which still asks.
        use, declared_from = effective_declared_use(spec_dir, terms, declared_use)
        reason = check_declared_use(terms, use)  # raises LicenseRefusal on `commercial`
        if reason is not None:
            result.skipped.append(reason)
            legs[terms.source] = ("not_permitted", reason)
            logger.warning("%s", reason)
            return
        if declared_from is not None:
            result.recorded_use[terms.source] = use
            logger.info(
                "%s: use %r read from %s, recorded by an earlier run.", terms.source, use, declared_from
            )
        try:
            resolved = resolve()
        except (PharmVarError, CpicError) as exc:
            # **A resolve-time failure is `no_reference`, not `unreachable`.** Nothing was asked here:
            # this leg could not produce a client at all — no snapshot, and no usable live route (the
            # PharmVar key is the live instance of it) — which the vocabulary spells "no snapshot /
            # sequence / list was provisioned to compare against". `unreachable` says the source was
            # asked and never answered, so a reader would retry a request that was never made; the
            # remedy here is a key or a built snapshot, and the sentence names which.
            note = f"{terms.source} unavailable ({exc}); continuing without it."
            result.warnings.append(note)
            legs[terms.source] = ("no_reference", note)
            return
        if resolved is None:
            if terms.source in legs:  # The offline reader already recorded an inspection failure.
                result.skipped_offline.append(legs[terms.source][1])
                return
            note = (
                f"{terms.source}: skipped — --offline and no built snapshot. Build one with "
                f"`just-dna-enricher {terms.source} build`, or point at it with "
                f"$JUST_DNA_{terms.source.upper()}_CACHE."
            )
            result.skipped_offline.append(note)
            legs[terms.source] = ("offline", note)
            logger.warning("%s", note)
            return
        client, owned, route = resolved
        dataset = getattr(client, "dataset", None)
        # **Per LEG, never per record (RM73).** `pgx_draft` copies `function_status` straight out of
        # CPIC and this check then compares that very column against CPIC, so on a drafted module the
        # CPIC leg cannot fail — RM4's tautology, unmarked here for two releases because this was the
        # provider recording no release at all. PharmVar's leg still runs: it displays CPIC's grade
        # (RM580), possibly of a later release than the draft's, so it is a currency check that can
        # fail, never an independent panel. The record aggregates both. A whole-record skip would have thrown away a real
        # comparison to suppress a hollow one, which is why the module-level shape did not fit.
        draft = draft_check(
            spec_dir, terms.source, list(existing.values()), dataset, error=PgxEnrichmentError
        )
        if draft.tautology:
            tautological = _tautology_note(terms.source, dataset)
            if owned:
                client.close()
            result.routes[terms.source] = route
            legs[terms.source] = ("tautology", tautological)
            releases[terms.source] = dataset
            emitted.append(terms.row("annotation", declared_use=use, dataset=dataset))
            # On `result.warnings`, not `logger.info` alone, and the mixed case is why: when PharmVar
            # answers and CPIC skips, the record's `detail` names only the answered route, so a reader
            # sees a clean comparison and no sign that half of it was hollow. Every sibling branch
            # here surfaces its reason the same way — a skip that is not reported is the silent pass
            # this whole item exists to end.
            result.warnings.append(tautological)
            logger.info("%s", tautological)
            return
        try:
            reported, notes = read(client)
        except (PharmVarError, CpicError) as exc:
            # One source failing must not sink the pass — the other may still answer.
            note = f"{terms.source} unavailable ({exc}); continuing without it."
            result.warnings.append(note)
            legs[terms.source] = (could_not_ask_reason(exc), note)
            return
        finally:
            if owned:
                client.close()
        result.routes[terms.source] = route
        result.warnings.extend(notes)
        leg_rows = authored
        if draft.known:
            # Only CPIC drafts this table. Keep PharmVar's comparison even for the same key.
            leg_rows = []
            drafted_copies = 0
            for row, copied in zip(authored, draft.copies, strict=True):
                if copied is True and row.function_status is not None:
                    drafted_copies += 1
                    copied_keys.add((gene_key(row.gene), row.allele))
                else:
                    leg_rows.append(row)
        conflicts, checked = _compare(leg_rows, reported, terms.source)
        result.conflicts.extend(conflicts)
        compared.update(checked)
        legs[terms.source] = (_ANSWERED, route)
        releases[terms.source] = dataset
        if draft.legacy_note is not None:
            copies[terms.source] = draft.legacy_note
        emitted.append(terms.row("annotation", declared_use=use, dataset=dataset))

    def _injected[T: _Cpic | _Pharm](client: T | None) -> tuple[T, bool, str] | None:
        """An injected client's route — and `None` when `offline` forbids using it.

        **`offline` wins over an injection, and the type is what decides.** An injected client is the
        inject-only escape hatch, but a *live* one under `--offline` would egress from a run documented
        as making none, which is the whole failure RM38 exists to close. A snapshot client is exempt
        because reading a local parquet is not egress. Not decided on `configured`: a live client with a
        perfectly good key is exactly the one that must not be used here.
        """
        if client is None:
            return None
        is_snapshot = isinstance(client, CpicSnapshotClient | PharmVarSnapshotClient)
        if offline and not is_snapshot:
            return None
        return client, False, "snapshot" if is_snapshot else "injected"

    def _resolve_pharmvar() -> tuple[_Pharm, bool, str] | None:
        if pharmvar_client is not None:
            resolved = _injected(pharmvar_client)
            # "No key" is still the caller's answer to hear: a keyless client would 401 every gene, and
            # the CPIC leg must survive that. `PharmVarSnapshotClient.configured` is True, so a
            # snapshot passes unchanged.
            if resolved is not None and not pharmvar_client.configured:
                raise PharmVarError(
                    "no PharmVar API key: set PHARMVAR_API_KEY (the key is personal to your account "
                    "and is never stored in a module)"
                )
            return resolved
        try:
            reference = resolve_pharmvar_reference(pharmvar_cache)
        except LaneInspectionError as exc:
            result.warnings.append(f"PharmVar snapshot could not be read: {exc}")
            if offline:
                legs[PHARMVAR_TERMS.source] = (could_not_ask_reason(exc), f"PharmVar: skipped — {exc}.")
                return None
            reference = None
        if reference is not None:
            return PharmVarSnapshotClient(reference), True, "snapshot"
        if offline:
            return None
        client = PharmVarClient()
        if not client.configured:
            client.close()
            raise PharmVarError(
                "no PharmVar API key: set PHARMVAR_API_KEY (the key is personal to your account "
                "and is never stored in a module), or build a snapshot with "
                "`just-dna-enricher pharmvar build`"
            )
        return client, True, "live"

    def _resolve_cpic() -> tuple[_Cpic, bool, str] | None:
        if cpic_client is not None:
            return _injected(cpic_client)
        try:
            reference = resolve_cpic_reference(cpic_cache)
        except LaneInspectionError as exc:
            result.warnings.append(f"CPIC snapshot could not be read: {exc}")
            if offline:
                legs[CPIC_TERMS.source] = (could_not_ask_reason(exc), f"CPIC: skipped — {exc}.")
                return None
            reference = None
        if reference is not None:
            return CpicSnapshotClient(reference), True, "snapshot"
        if offline:
            return None
        return CpicClient(), True, "live"

    def _read_pharmvar(client: _Pharm) -> tuple[dict[tuple[str, str], str | None], list[str]]:
        reported: dict[tuple[str, str], str | None] = {}
        unreadable: Counter[str] = Counter()
        for gene in genes:
            for allele in client.alleles_for_gene(gene):
                key = (allele.gene, _normalize_allele(allele.gene, allele.allele))
                reported[key], word = _pharmvar_function(allele.function)
                if word is not None:
                    unreadable[word] += 1
        return reported, _unreadable_note(PHARMVAR_TERMS.source, unreadable)

    def _read_cpic(client: _Cpic) -> tuple[dict[tuple[str, str], str | None], list[str]]:
        reported: dict[tuple[str, str], str | None] = {}
        for gene in genes:
            for allele in client.alleles_for_gene(gene):
                reported[(allele.gene, allele.allele)] = allele.function_status
        return reported, []

    # PharmVar first on data-authority grounds (the naming authority for CYP star alleles), not
    # licensing — only the CPIC leg permits commercial use.
    consult(PHARMVAR_TERMS, use_pharmvar, _resolve_pharmvar, _read_pharmvar)
    consult(CPIC_TERMS, use_cpic, _resolve_cpic, _read_cpic)

    result.conflicts = _merge_on_value(result.conflicts)
    for conflict in result.conflicts:
        logger.warning("PGx allele-function difference — %s", conflict)

    result.compared = len(compared)

    # Merge, never clobber: an existing row for the same (source, layer) wins.
    merged: dict[RowKey, SourceRow] = dict(existing)
    for row in emitted:
        merged.setdefault(merge_key(row), row)
    result.rows = sorted(merged.values(), key=lambda r: (r.source, r.layer))

    if write and result.rows:
        write_sources_csv(result.rows, existing_path)
    return _attest(
        result,
        spec_dir,
        write=write,
        record=_function_check_record(
            result,
            claims=claims - (copied_keys - compared),
            legs=legs,
            releases=releases,
            copies=copies,
            drafted_copies=drafted_copies,
        ),
    )


def _function_check_record(
    result: PgxResult,
    *,
    claims: set[tuple[str, str]],
    legs: dict[str, tuple[str, str]],
    releases: dict[str, str | None],
    copies: dict[str, str] | None = None,
    drafted_copies: int | None = None,
) -> VerificationRecord:
    """The `allele_function` record for this run: what was compared, or why nothing was.

    Deliberately takes neither the authored rows nor the clients — every number arrives as a
    parameter, computed by the comparison that produced it (`enrich._verification_records`' rule). A
    denominator recomputed beside a check is one that can disagree with it.

    Three things it must not do, all the same shape — a record saying a check ran clean when it could
    not run:

    * **`subjects` is alleles an authority named back**, never authored rows. A claim about an allele
      neither PharmVar nor CPIC states a function for went unanswered — the source may not list it at
      all, or may list it unscored — and counting it would publish a comparison nobody put.
    * **`findings` counts alleles in dispute, not conflicts.** Two legs stating one value are one
      finding since RM580, but two legs stating two values (a release lag) are two findings about one
      allele, and `VerificationRecord` rightly refuses a record with more findings than subjects.
    * **A module stating no `function_status` is `nothing_to_check`**, whoever answered: there was no
      claim to put, and zero out of zero would read as agreement.

    `source` is set only when exactly one authority is implicated, because it is a single join key
    into the licensing table and this check has two authorities: naming one of two would hide the
    other, and a comma-joined value would break the join the column exists to serve. The sentence in
    `detail` names them all either way.
    """
    answered = [source for source, (outcome, _) in legs.items() if outcome == _ANSWERED]
    if not claims:
        return skipped(
            "allele_function",
            "nothing_to_check",
            detail=(
                "the module's PGx tables state no function_status, so there was no authored claim "
                "for PharmVar or CPIC to disagree with"
            ),
        )
    if not answered:
        # Total: every outcome is either `_ANSWERED` or one of the precedence members, and both legs
        # always record one.
        reason = next(r for r in _SKIP_PRECEDENCE if r in {o for o, _ in legs.values()})
        implicated = [source for source, (outcome, _) in legs.items() if outcome == reason]
        return skipped(
            "allele_function",
            reason,
            # Joined with a space: every note is a finished sentence written by the leg that
            # produced it, and the reader needs all of them — the reason on the record names one
            # leg's absence, and a second leg absent for another reason is not thereby answered.
            # Sorted by source, like the answered branch's `withheld` below: `legs` is filled in
            # pass order, and `verification.json` is a hashed input, so an iteration-order sentence
            # is a file whose bytes depend on which authority was reached first.
            detail=" ".join(
                note for _source, (outcome, note) in sorted(legs.items()) if outcome != _ANSWERED
            ),
            source=implicated[0] if len(implicated) == 1 else None,
        )
    # "pharmvar (snapshot, pharmvar_2026-08-02), cpic (live)" — the route and, where the source
    # states one, the release it was checked against. A pinned file and a live API must be
    # distinguishable in the record, the way `SourceRow.dataset` already distinguishes them.
    routes = ", ".join(
        f"{source} ({', '.join(part for part in (legs[source][1], releases.get(source)) if part)})"
        for source in answered
    )
    unanswered = len(claims) - result.compared
    detail = f"compared {result.compared} authored allele function(s) against {routes}"
    if unanswered:
        # The absent half, in the same sentence as the present one: a coverage figure with no
        # denominator is the defect `_vrs_coverage` exists to fix, one table over.
        # "states a function for", not "lists": `_read_pharmvar` maps a listed allele with a blank
        # `function` to `None`, so an absent allele and one the panel lists without scoring it arrive
        # identically here. Both are genuinely uncompared, and only the second would make "no
        # authority lists it" a false claim about the source — the repo's own rule about telling *the
        # source did not say* from *the source said something we cannot hold*.
        detail += (
            f"; {unanswered} authored claim(s) name an allele no consulted authority states a "
            f"function for, so they were not checked"
        )
    # **The legs that did NOT answer, in the record and not only in the log (S59).** The skip branch
    # below already joins every non-answered note into its `detail`; this branch did not, so a module
    # drafted from CPIC with PharmVar answering recorded *"compared N against pharmvar"* and no trace
    # at all that the CPIC leg was a tautology. `result.warnings` carried it, and `verification.json`
    # is what a later reader trusts — the run's stderr is not part of the module. So the mixed case,
    # the one the per-leg design exists for, was the one case whose scope the record lost. Joined with
    # a space for the skip branch's reason: each note is a finished sentence written by the leg.
    if PHARMVAR_TERMS.source in answered:
        # What the PharmVar leg is, in the record a later reader trusts (RM580): CPIC's grade as
        # PharmVar displays it, so a currency check against CPIC, never a second panel's opinion.
        detail += (
            "; PharmVar displays CPIC's grade, so its leg is a currency check against CPIC, not an "
            "independent panel"
        )
    withheld = " ".join(note for _source, (outcome, note) in sorted(legs.items()) if outcome != _ANSWERED)
    if withheld:
        detail += f". {withheld}"
    copied = "; ".join(note for _source, note in sorted((copies or {}).items()))
    if copied:
        detail += f"; {copied}"
    return ran(
        "allele_function",
        # One allele, not one conflict per authority — see the docstring.
        subjects=result.compared,
        drafted_copies=drafted_copies,
        findings=len({(gene_key(c.gene), c.allele) for c in result.conflicts}),
        source=answered[0] if len(answered) == 1 else None,
        release=releases.get(answered[0]) if len(answered) == 1 else None,
        detail=detail,
        # RM292: the witness is the authorities that answered, all of them, where `source` can carry one.
        witness_source="+".join(sorted(answered)),
    )


def _attest(result: PgxResult, spec_dir: Path, *, write: bool, record: VerificationRecord) -> PgxResult:
    """Record what this pass checked into `verification.json`, then hand the result back (RM45).

    Called on **every** return path, which is the whole point: a pass that records its findings and
    stays silent about not having run leaves the manifest unable to tell the two apart. Not called on
    the licensing refusal, for `clinpgx._attest`'s reason — that path raises, so there is no run to
    attest, and nothing was fetched to attest about.

    `write=False` suppresses it along with `sources.csv`: a caller asking for a dry run is asking not
    to have files written, and an attestation is a file.
    """
    if write:
        record_verification([record], spec_dir, error=PgxEnrichmentError)
    return result
