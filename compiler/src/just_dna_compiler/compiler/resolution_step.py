"""The resolution step, once, for both commands (RM367).

`validate_spec` is the pre-flight for `compile_module` (`@validate-refuses-all`), and resolution is where
the two kept learning to disagree: each read `resolution.csv` in its own loop, and the compile then ran
`resolve_from_table` and a run of checks over the resolved rows that the pre-flight had no copy of. The
standing exemption said a check over *resolved* rows is compile-only. It never held for this table:
resolving it is pure computation over bytes the pre-flight has already loaded, and asks no reference and
no network. What the pre-flight genuinely cannot see is a reference it is not handed, the deprecated
`ensembl_cache`, so that path stays the compile's alone and is the one entry left in `check_paths`.

Both commands share these functions:

* `read_resolution` reads the table and returns the **active** view. Under `--no-resolve` the view is
  empty, and every consumer reads the view, so the switch reaches every check, count, signature and
  writer at once rather than one at a time (`@off-switch-needs-a-probe`). The file is still parsed, for
  the row count the `resolution_disabled` warning publishes and for its own load errors.
* `resolve_variants` fills and expands `variants.csv` from the active view, or says that nothing was
  injected, and returns the refusals in the strings the compile publishes.
* `identity_after_resolution`, `ploidy_after_resolution` and `unplaced_refusal` are what the resolved
  rows owe: the identity checks an expansion can break, the ploidy guardrail on the `chrom` resolution
  filled, and the strict aggregate over rows still unplaced. `_no_table_reasons` distinguishes a
  skipped or absent table from a file read with no rows (RM584).
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_format.base import DEFAULT_GENOME_BUILD
from just_dna_format.findings import CodedError, CodedWarning, restate_error
from just_dna_format.keys import key_rsid, key_variant
from just_dna_format.overrides import OverrideRow, apply_overrides, update_targets
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import RSID_PATTERN
from pydantic import BaseModel

from just_dna_compiler.compiler.load import _load_csv_rows
from just_dna_compiler.compiler.manifest import _snapshot_unplaced_rsids_recorded
from just_dna_compiler.compiler.table_checks import _validate_table_kind
from just_dna_compiler.compiler.tables import _locate_sidecar
from just_dna_compiler.compiler.variant_checks import (
    _check_build_coordinates,
    _check_contig_ploidy,
    _CoordinateTable,
    _cross_validate_variants,
)
from just_dna_compiler.compiler.vrs_checks import _verify_vrs_ids, _vrs_coverage_warnings
from just_dna_compiler.ladder import route
from just_dna_compiler.resolution import (
    _examples,
    _hostable_loci,
    _off_primary,
    _off_primary_warning,
    _resolve_from_table,
    placement_disagreements,
    usable_loci,
)
from just_dna_compiler.resolution_findings import resolution_not_injected

RESOLUTION_CSV = "resolution.csv"


@dataclass
class InjectedResolution:
    """`resolution.csv` as both commands read it: located, parsed, overlaid, self-checked.

    `rows` is the active view — post-overlay, and **empty under `--no-resolve`**. `loaded` is every row
    the file parsed to, read only for the size of what the switch skipped. `present` answers whether the
    module carries the file at all, which the overlay's missing-target warning asks, whatever the switch.
    `deferred` is RM137's stash of unmatched `update` targets, `None` when the view is inactive.
    `consulted` says the view is active: the file parsed and the switch is on.
    """

    present: bool = False
    loaded: list[ResolutionRow] = field(default_factory=list)
    rows: list[ResolutionRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    deferred: list[tuple[tuple[str, str], bool]] | None = None
    #: The file parsed and the switch is on: `rows` is what the module asserts.
    consulted: bool = False
    #: The file is there and some row of it did not load, or two copies prevented a read,
    #: so no row of it is held. What it places is unknown, never nothing (RM565, RM579).
    unread: bool = False

    @property
    def table(self) -> dict[str, list[ResolutionRow]]:
        """The active rows by `variant_key`, in file order — what resolution and membership look up."""
        return _by_key(self.rows)

    @property
    def asserted(self) -> list[ResolutionRow]:
        """Every row the module asserts, read whatever the switch says: post-overlay where the view is
        active, and the parsed rows where it is not. For `sources_in_use`, whose question is about the
        module's files, not about what resolution consulted."""
        return self.rows if self.consulted else self.loaded

    @property
    def named_table(self) -> dict[str, list[ResolutionRow]]:
        """What a diagnosis may NAME: the active view, or under `--no-resolve` every row the file holds.

        The positional joinability report counts the unplaced rows by reason in the active view.
        When the switch is off it counts only the rows the table names ("resolution.csv names N
        of them and was not consulted"). Neither use places or verifies a row.
        """
        return self.table if self.consulted else _by_key(_canonical_rows(self.loaded))


def _canonical_rows(rows: Iterable[BaseModel]) -> list[ResolutionRow]:
    """Normalize once before indexing, including for readers that index the flat rows (VRS, RM374)."""
    active = []
    for row in rows:
        # apply_overrides returns the target table’s model.
        if not isinstance(row, ResolutionRow):
            raise TypeError(f"expected ResolutionRow, got {type(row).__name__}")
        key = key_variant(row.variant_key)
        active.append(row if key == row.variant_key else row.model_copy(update={"variant_key": key}))
    return active


def _by_key(rows: list[ResolutionRow]) -> dict[str, list[ResolutionRow]]:
    by_key: dict[str, list[ResolutionRow]] = {}
    for row in rows:
        by_key.setdefault(row.variant_key, []).append(row)
    return by_key


def resolution_disabled(rows: list[ResolutionRow]) -> CodedWarning:
    """The `--no-resolve` notice, with the size of what it skipped (rows, and the keys they cover)."""
    keys = len({key_variant(row.variant_key) for row in rows})
    return CodedWarning(
        "resolution_disabled",
        f"--no-resolve (resolve_with_ensembl=False) switches off resolution entirely, including "
        f"the injected resolution.csv beside this spec ({len(rows)} row(s), covering "
        f"{keys} variant key(s)), which was not read — every variant will compile "
        f"with no chrom/start and match no VCF. The flag names Ensembl but is the master switch; "
        f"drop it to use the injected table. There is no flag for 'do not reach the network' "
        f"because the compiler never does (CONSTITUTION P2) — omitting this one is that request.",
    )


def read_resolution(
    spec_dir: Path,
    overrides: list[OverrideRow],
    *,
    resolve: bool,
    genome_build: str,
    strict: bool,
) -> InjectedResolution:
    """Read `resolution.csv` into the view every consumer reads (see the module docstring).

    The self-checks run here, on the active rows only: the table-kind coherence check, `_verify_vrs_ids`
    (a mismatch refuses in both modes), the VRS coverage count, and whether one rsID is placed two ways
    by two of the table's subjects (RM374, a ladder: a warning, and under `strict` a refusal in
    `errors`). Under `--no-resolve` none of them runs, because none of what they judge reaches the
    artifact. Asked here rather than in `resolve_variants` because it is a property of the table, which a
    module with no `variants.csv` (a PGx-only one) carries too.
    """
    out = InjectedResolution()
    path, spelling_warnings, spelling_errors = _locate_sidecar(spec_dir, RESOLUTION_CSV)
    out.warnings.extend(spelling_warnings)
    out.errors.extend(spelling_errors)
    if path is None:
        # A collision refuses to choose a copy. As with a failed parse, its placements
        # are unknown, so the pre-flight must not diagnose a missing table (RM579).
        out.unread = bool(spelling_errors)
        return out
    out.present = True
    loaded, load_errors, load_warnings = _load_csv_rows(path, ResolutionRow, path.name)
    out.errors.extend(load_errors)
    out.warnings.extend(load_warnings)
    if load_errors:
        out.unread = True
        return out
    out.loaded = loaded
    if not resolve:
        if loaded:
            out.warnings.append(resolution_disabled(loaded))
        return out
    out.consulted = True
    # Deferred and stashed on the PRE-overlay rows (RM137): `apply_overrides` rebinds its input, and an
    # `insert` earlier in the same overlay would otherwise make a later update look matched.
    out.deferred = update_targets(RESOLUTION_CSV, loaded, overrides)
    overlaid, apply_errors, apply_warnings = apply_overrides(
        RESOLUTION_CSV, loaded, overrides, defer_unmatched=True
    )
    out.errors.extend(apply_errors)
    out.warnings.extend(apply_warnings)
    rows = _canonical_rows(overlaid)
    out.rows = rows
    if rows:
        tbl_errors, tbl_warnings = _validate_table_kind(path.name, ResolutionRow, rows)
        out.errors.extend(tbl_errors)
        out.warnings.extend(tbl_warnings)
    vrs_errors, vrs_warnings = _verify_vrs_ids(rows)
    out.errors.extend(vrs_errors)
    out.warnings.extend(vrs_warnings)
    out.warnings.extend(
        _vrs_coverage_warnings(rows, unplaced_recorded=_snapshot_unplaced_rsids_recorded(spec_dir))
    )
    if warning := _off_primary_warning(rows, genome_build):
        out.warnings.append(warning)
    placement_refusals, placement_warnings = route(placement_disagreements(rows, genome_build), strict=strict)
    out.errors.extend(placement_refusals)
    out.warnings.extend(placement_warnings)
    return out


@dataclass
class ResolvedVariants:
    """`variants.csv` after the injected table was applied, and what applying it found.

    `refusals` holds the strings the compile publishes, prefixed as it publishes them: `resolution: …`
    (fatal in both modes) and, under `strict`, `strict resolution: …` (the round-trip ladders, routed
    through `route`, RM359). `expanded_keys`/`expanded_rows` are S33's counts, `None` where no table was
    applied.
    """

    variants: list[VariantRow]
    refusals: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    expanded_keys: int | None = None
    expanded_rows: int | None = None


def resolve_variants(
    variants: list[VariantRow],
    table: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    table_present: bool,
    strict: bool,
    _withdrawals_checked: bool = False,
) -> ResolvedVariants:
    """Apply the active table to `variants`, or say once whether it was empty or missing.

    The caller decides whether resolution runs at all (`resolve_with_ensembl`, and the compile's
    deprecated `ensembl_cache` path, which places rows this function cannot see).
    """
    if table:
        # Both commands check all original subject keys together. A standalone call still checks its own.
        outcome = _resolve_from_table(variants, table, genome_build, withdrawals_checked=_withdrawals_checked)
        strict_refusals, warnings = outcome.channels(strict=strict)
        return ResolvedVariants(
            variants=outcome.variants,
            refusals=[restate_error(e, f"resolution: {e}") for e in outcome.errors]
            + [restate_error(e, f"strict resolution: {e}") for e in strict_refusals],
            warnings=warnings,
            expanded_keys=outcome.expanded_keys,
            expanded_rows=outcome.expanded_rows,
        )
    if any(v.chrom is None or v.start is None for v in variants):
        # The compiler never auto-discovers or fetches a reference (P2). Report the table once
        # rather than blaming a missing file per variant. An empty index can also come from a
        # header-only file or an overlay that suppressed every placement in a populated file.
        if table_present:
            message = resolution_not_injected(
                missing="resolution.csv is present but places nothing",
                remedy=(
                    "A header-only file means the last run of enrich placed no variants. "
                    "Run just-dna-enricher enrich --strict to find out why."
                ),
            )
        else:
            message = resolution_not_injected(
                missing="No resolution.csv and no ensembl_cache injected",
                remedy="Produce a resolution.csv with just-dna-enricher.",
            )
        return ResolvedVariants(
            variants=variants,
            warnings=[CodedWarning("resolution_not_injected", message)],
        )
    return ResolvedVariants(variants=variants)


def identity_after_resolution(variants: list[VariantRow], genome_build: str) -> list[str]:
    """The identity checks an expansion or a fill can break, over the resolved rows, prefixed.

    Filling a coordinate or expanding a one-to-many rsID may collide with an already-authored row, and a
    filled coordinate must be possible in the build. The pre-flight ran both over the authored rows; these
    are the resolved rows' answers.
    """
    cross_errors, _ = _cross_validate_variants(variants)
    build_errors = _check_build_coordinates([_CoordinateTable("variants.csv", genome_build, True, variants)])
    return [restate_error(e, f"post-resolution: {e}") for e in [*cross_errors, *build_errors]]


def ploidy_after_resolution(
    variants: list[VariantRow], genome_build: str, *, species: int | None = None
) -> list[str]:
    """The non-diploid guardrail where `chrom` is final — an rsID-authored MT or Y row has one only now."""
    return _check_contig_ploidy(variants, genome_build, species=species)


def _resolution_misses(
    unplaced_keys: Iterable[str],
    table: dict[str, list[ResolutionRow]],
    genome_build: str,
) -> dict[str, str | None]:
    """The on-build snapshot/history misses for unplaced subjects, keyed once per rsID."""
    if not table:
        return {}
    unplaced = {key_rsid(key) for key in unplaced_keys}
    misses: dict[str, str | None] = {}
    for key, rows in table.items():
        rsid = key_rsid(key)
        if rsid not in unplaced or not RSID_PATTERN.fullmatch(rsid):
            continue
        for row in rows:
            if row.genome_build != genome_build or row.status != "not_found":
                continue
            if row.dbsnp_history_release is not None:
                # The field carries one release. Prefer a recorded read, breaking a tie by
                # label so reordering two miss rows cannot change the manifest.
                prior = misses.get(rsid)
                release = row.dbsnp_history_release
                misses[rsid] = release if prior is None else min(prior, release)
            elif row.source == "cache":
                misses.setdefault(rsid, None)
    return dict(sorted(misses.items()))


_NO_TABLE_REASONS: frozenset[str] = frozenset({"disabled", "build", "missing", "legacy"})

# Publication order: remove the switch first, explain the build before advising enrichment, then
# report table findings. The two historical suffixes count distinct rsIDs, even across genotypes.
_UNPLACED_WORDS: dict[str, str] = {
    "disabled": "drop --no-resolve to enable resolution.",
    "build": (
        "the resolution table is not read for this build: the compiler reads none outside GRCh38, so "
        "author coordinates (chrom and start), copying them from resolution.csv where enrich placed them."
    ),
    "missing": "no resolution.csv was supplied. For GRCh38, run just-dna-enricher enrich on the module.",
    "legacy": "the deprecated Ensembl reference supplied no position for these rows.",
    "no_row": (
        "no row for the key in resolution.csv. The last run of enrich did not place these rows. "
        "Check the report for the reason. The run may have rejected every answer on the authored alleles "
        "or found placements that disagree. It may have needed a link it could not reach, "
        "or the row may have been authored after the run. "
        "Run just-dna-enricher enrich --strict, which refuses with the reason."
    ),
    "other_build": "resolution.csv lists the key only on another build. Supply a GRCh38 placement.",
    "off_primary": "resolution.csv provides no primary GRCh38 placement. Run enrich --rederive.",
    "incomplete": "resolution.csv gives an incomplete coordinate. Supply both chrom and start.",
    "not_found": "resolution.csv records not_found. Check the rsID or author its coordinates.",
    "rejected": "the compiler rejected every locus for the genotype{pointer}.",
    "claimed": (
        "authored coordinate rows already claim every matching event. "
        "Check whether the rsID row duplicates those rows."
    ),
    "snapshot": (
        "{count} rsID(s) are absent from the snapshot read: {examples}. "
        "dbSNP may have merged or retired them. Re-derive with the dbSNP history snapshot."
    ),
    "history": "For {count} rsID(s), dbSNP history was read and supplied no placement: {examples}.",
}


def _no_table_reasons(
    injected: InjectedResolution, *, resolve: bool, genome_build: str, legacy_reference: bool
) -> frozenset[str]:
    """Why no table placed variants. Only the deprecated fallback depends on the number of rows."""
    reasons: set[str] = set()
    if not resolve:
        reasons.add("disabled")
    if genome_build != DEFAULT_GENOME_BUILD:
        reasons.add("build")
    if not injected.present:
        reasons.add("missing")
    if resolve and legacy_reference and not injected.rows:
        reasons.add("legacy")
    return frozenset(reasons)


def _table_arm(variant: VariantRow, table: dict[str, list[ResolutionRow]]) -> str:
    """Classify a still-unplaced row after the two recorded miss causes have been accounted for."""
    # A fill can copy a chrom without a start, even on an expansion that changed the frozen key.
    if variant.chrom is not None:
        return "incomplete"
    rows = table.get(variant.variant_key or "")
    if not rows:
        return "no_row"
    loci = usable_loci(rows, DEFAULT_GENOME_BUILD)
    if loci:
        # A single locus fills directly. With several, a hosting locus can still be lost when
        # authored coordinate rows claim every mirrored spelling (RM449). No refusal names that.
        hosting, _, _ = _hostable_loci(loci, variant.genotype)
        return "claimed" if hosting else "rejected"
    on_build = [row for row in rows if row.genome_build == DEFAULT_GENOME_BUILD]
    if not on_build:
        return "other_build"
    if any(_off_primary(row) for row in on_build):
        return "off_primary"
    if any(row.status == "not_found" for row in on_build):
        return "not_found"
    return "incomplete"


def unplaced_refusal(
    variants: list[VariantRow],
    table: dict[str, list[ResolutionRow]] | None = None,
    *,
    no_table_reasons: frozenset[str] = frozenset(),
) -> list[str]:
    """`strict`'s all-or-nothing aggregate: rows that still carry no position once resolution is done.

    Over the rows resolution left, whatever left them unplaced: no table, a table without the key, a
    non-GRCh38 module (which the table path skips wholesale), every candidate locus rejected, or
    `--no-resolve`. RM359 kept this aggregate out of its one-channel rule on purpose — it is a different
    finding from the per-subject warnings beside it — and that decision stands here.

    The pre-flight accumulates the locus refusals before this aggregate. Both public commands return
    that list: `compile_module` returns a failed pre-flight verbatim. Its later defensive return on
    `resolved.refusals` would stop before this call. Only the deprecated reference bypasses the
    pre-flight's aggregate, leaving the compile to report its own unplaced rows.
    """
    if not no_table_reasons <= _NO_TABLE_REASONS or (table is None) != bool(no_table_reasons):
        raise ValueError("Supply either a resolution table or known no-table reasons, exclusively.")
    unplaced = [v for v in variants if v.chrom is None or v.start is None]
    if not unplaced:
        return []
    unresolved = sorted(v.rsid or v.variant_key or "" for v in unplaced)
    groups: dict[str, list[str]] = {}
    if table is None:
        groups = dict.fromkeys(no_table_reasons, unresolved)
    else:
        # Both callers supply a table only on the build where the variant resolver runs.
        misses = _resolution_misses(
            (v.variant_key for v in unplaced if v.rsid and v.variant_key), table, DEFAULT_GENOME_BUILD
        )
        for key, release in misses.items():
            groups.setdefault("snapshot" if release is None else "history", []).append(key)
        for v in unplaced:
            if v.rsid and v.variant_key and key_rsid(v.variant_key) in misses:
                continue
            groups.setdefault(_table_arm(v, table), []).append(v.rsid or v.variant_key or "")

    causes: list[str] = []
    for arm in sorted(groups, key=tuple(_UNPLACED_WORDS).index):
        words = _UNPLACED_WORDS[arm]
        labels = sorted(groups[arm])
        if arm == "rejected":
            # A sibling genotype may have filled every locus (RM785). Only point
            # to a preceding locus refusal when no sibling was placed for these keys.
            placed = {key_rsid(v.rsid) for v in variants if v.rsid and v.chrom is not None}
            sibling = any(key_rsid(label) in placed for label in labels)
            words = words.format(pointer="" if sibling else " (see the refusal above)")
        count, examples = len(labels), _examples(labels)
        if len(groups) > 1 and arm not in {"snapshot", "history"}:
            causes.append(f"{count} variant(s) ({examples}): {words}")
        else:
            causes.append(words.format(count=count, examples=examples))
    return [
        CodedError(
            "unresolved_positions",
            f"strict compile: {len(unresolved)} variant(s) have unresolved genomic "
            f"positions after resolution: {_examples(unresolved)}. A partial artifact would not be "
            f"byte-reproducible; {' '.join(causes)} "
            "Compiling without strict publishes these rows unplaced. That is an author's choice, not a fix.",
        )
    ]
