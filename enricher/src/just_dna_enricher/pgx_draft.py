"""Draft a PGx module's authored tables from CPIC (0.5) — the first drafting provider.

`cpic.py` already fetches the three things a star-allele module is made of (allele function, the
defining variants behind each allele, and diplotype → phenotype), and `just_dna_compiler.draft` owns
the append-without-clobbering mechanism. This module is the mapper between them.

**Why it exists.** The actionable layer of pharmacogenomics is the diplotype — `CYP2C19 *2/*17`, not
`rs4244285` heterozygous — and the format has carried `haplotypes.csv` / `allele_function.csv` /
`diplotypes.csv` since 0.4. Nothing populated them, so the tables were authorable in principle and
empty in practice, and the reference example went to the variant grain instead. Transcribing a
published table is machine work; deciding what a module says about a patient is not.

**What it will not do**, and each is a rule rather than a limitation:

* It **never rewrites an authored cell.** A row whose key already exists is reported, not replaced —
  see `just_dna_compiler.draft`. Drift against CPIC is `pgx.enrich_pgx`'s finding to report.
* It **stamps no `authorship`.** The generator transcribes a published table; the human owns the
  module and the record of who wrote it.
* It **skips what it cannot express rather than coercing it.** CPIC's activity scores are inequality
  strings (`"≥3.0"`) that fit no numeric bound; they are reported and left out.

**CPIC's IUPAC ambiguity codes become open positions (RM669).** An `R` at CYP2C19 `*2`'s rs3758581 says
the allele is consistent with A or G there. It is not a nucleotide, so it is no `haplotypes.csv` row, and
expanding it into two would invent two defining variants where CPIC recorded one statement. Until 0.14
it was reported and dropped, and a matcher then read the position as the reference base. It is now a row
of `haplotype_open_positions.csv`, the code decoded here, at transcription, into the plain bases it
stands for (`alleles.IUPAC_BASES`).
* CYP2D6's structural alleles (`*5` whole-gene deletion, `*1x2` duplication) have no defining
  nucleotide event to write, so they are skipped with a warning. That is RM5, not a bug here.

**CPIC's own notation is translated, not skipped (RM253).** A `DEL<bases>`, `INS<bases>` or repeat
count `UNIT(n)` is spelled as the VCF-anchored, left-normalized indel a caller writes (`cpic_notation`),
reading the anchor base and the run from the GRCh38 reference; and an HGVS-named allele (DPYD's
`c.1129-5923C>G, c.1236G>A (HapB3)`) is written with its spaces dropped and `&` for the comma between
variants (`draft_name`), since a comma would split any multi-valued cell.

Coordinates from CPIC are GRCh38 and **1-based**, which is what this pipeline already stores — the
instinctive `-1` introduces an off-by-one.
"""

import logging
from collections.abc import Hashable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows, load_overlay
from just_dna_compiler.compiler.resolution_step import read_resolution
from just_dna_compiler.compiler.table_checks import open_position_conflict
from just_dna_compiler.compiler.tables import same_row
from just_dna_compiler.draft import DraftError, DraftReport, append_rows, natural_key
from just_dna_compiler.resolution import resolve_positional_rows
from just_dna_format.alleles import IUPAC_BASES, NUCLEOTIDES
from just_dna_format.keys import (
    KeyPart,
    RowKey,
    key_compared,
    key_int,
    key_number,
    key_of,
    key_rsid,
    key_text,
)
from just_dna_format.pgx import (
    ALLOWED_SEP,
    AlleleFunctionRow,
    DiplotypeRow,
    HaplotypeOpenPositionRow,
    HaplotypeRow,
    hla_allele_refusal,
)
from just_dna_format.sources import taints_commercial_use
from just_dna_format.vrs import UnsupportedBuildError, refget_accession

from just_dna_enricher.cpic import (
    CpicClient,
    CpicDefiningVariant,
    CpicDiplotype,
    CpicError,
    CpicRecommendation,
    CpicSnapshotClient,
)
from just_dna_enricher.cpic_notation import (
    NOT_SPELLED_EXPLANATION,
    REFERENCE_NAME,
    Notation,
    ReadWindow,
    Spelled,
    delins_partner,
    draft_name,
    draft_name_refusal,
    parse_notation,
    spell,
)
from just_dna_enricher.drafting import (
    DRAFT_PROVIDERS,
    _before_draft,
    licence_commit,
    record_draft_provenance,
)
from just_dna_enricher.enrich import EnrichmentError, source_build_mismatch
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import (
    CPIC_DEFINITION_TERMS,
    CPIC_TERMS,
    LicenseRefusal,
    check_declared_use,
    effective_declared_use,
    require_sources_file,
)
from just_dna_enricher.locations import resolve_cpic_reference
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.sequences import SequenceProxy, held_by_one_run
from just_dna_enricher.verification import examples

#: This provider's registry entry (RM228).
_PROVIDER = DRAFT_PROVIDERS["cpic"]

#: **A callee-owned tuple, not a base class and not a list at each call site (RM288).** A base class
#: makes a caller's `except` order load-bearing (`@client-exception-contract`), and a list spelled at
#: every call site drifts: `caches._rebuild_cpic` named `CpicBuildError` and forgot `CpicError`, so a
#: CPIC outage escaped `cache rebuild` (RM310). The surface owns the list here, and a caller writes
#: `except <module>.ERRORS`, so the order of the members does not matter and a new one reaches every
#: caller. A test drives the surface and asserts everything it raises is a member.
#: `CpicError` from the client; `DraftError` from appending rows; `EnrichmentError` from
#: `source_build_mismatch` on an unreadable `module_spec.yaml`; `LicenseRefusal` when the declared use
#: conflicts with recorded restrictions (it escaped `draft --use commercial` as a traceback before); `OSError`
#: writing the tables.
ERRORS: tuple[type[Exception], ...] = (CpicError, DraftError, EnrichmentError, LicenseRefusal, OSError)

#: The assembly CPIC's `sequence_location.position` is on — probed, not assumed: `rs1799853` is
#: `10:94942290` there, which is its GRCh38 position (GRCh37 is `10:96702047`). Named for the reason
#: `gnomad.FREQUENCY_GENOME_BUILD` and `pharmvar.PHARMVAR_GENOME_BUILD` are: this is the fourth build
#: confusion in this package and every one of them was a literal assumption at a call site.
CPIC_GENOME_BUILD = "GRCh38"

logger = logging.getLogger(__name__)

#: CPIC's spelling for "not scored" — an absence, never a value the module should carry.
_NOT_SCORED: frozenset[str] = frozenset({"n/a", "na", "none", "-"})

#: CPIC writes a diplotype as `*1/*2`; both halves must be names `draft_name` can write.
_DIPLOTYPE_SEP = "/"


def _no_reference(chrom: str, start: int, end: int) -> str | None:
    """The reader for a caller with no sequence access: every notation is then withheld, not guessed."""
    return None


def _reference_reader(
    sequences: SequenceProxy, *, offline: bool, unread: set[str] | None = None
) -> ReadWindow:
    """GRCh38 bases over 1-based `[start, end]`, or `None` when unreadable. Only FASTA serves offline.

    A local-FASTA read that returns nothing adds the reader's own explanation to `unread`
    (`SequenceProxy.local_read_problem`: a contig whose digest fails, one the file lacks), as the CIViC
    drafter's reader does (RM500). Collected here, at the read, and never inferred from a reason code:
    `reference_unreadable` also covers a repeat run clipped by the window on a FASTA that binds.
    """

    sequences = held_by_one_run(sequences, offline=offline)

    def read_window(chrom: str, start: int, end: int) -> str | None:
        if offline and not sequences.local_fasta:
            return None
        try:
            accession = refget_accession(chrom, CPIC_GENOME_BUILD)
        except UnsupportedBuildError:  # pragma: no cover - CPIC_GENOME_BUILD has a refget table
            return None
        if accession is None:
            return None
        bases = sequences.subsequence(accession, start - 1, end)
        if bases is None and sequences.local_fasta and unread is not None:
            unread.add(sequences.local_read_problem(chrom, CPIC_GENOME_BUILD, (start - 1, end)))
        return bases

    return read_window


@dataclass
class PgxDraftResult:
    """What a scaffold run did, per table."""

    reports: list[DraftReport] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped: bool = False

    @property
    def added(self) -> int:
        return sum(len(r.added) for r in self.reports)

    @property
    def differs(self) -> int:
        return sum(len(r.differs) for r in self.reports)


def _cpic_site(variant: CpicDefiningVariant) -> RowKey:
    """Group CPIC statements by locus, falling back to the rsID when the coordinate is incomplete."""
    gene = key_compared("gene", variant.gene)
    if variant.chrom is not None and variant.start is not None:
        return key_of(gene, key_text(variant.chrom), key_int(variant.start))
    return key_of(gene, key_rsid(variant.rsid) if variant.rsid else None)


def _site_values(definitions: list[CpicDefiningVariant]) -> dict[RowKey, list[tuple[str, str]]]:
    # Every value CPIC states at a locus, across the gene's alleles: a `DEL` row is read against its
    # neighbours, since RYR1 writes a delins as `DEL<bases>` on its reference allele and `INS<bases>` on
    # the variant, and one row alone cannot tell that from a deletion.
    values_at: dict[RowKey, list[tuple[str, str]]] = {}
    for variant in definitions:
        # Even a site with no stated value must participate in the coverage check.
        entries = values_at.setdefault(_cpic_site(variant), [])
        if variant.variant_allele:
            entries.append((variant.allele, variant.variant_allele))
    return values_at


def _reference_allele(
    gene: str, values_at: dict[RowKey, list[tuple[str, str]]], warnings: list[str]
) -> str | None:
    """Only the allele stating a value at every site can supply the gene's reference bases."""
    # Neither CPIC client exposes a reference marker. CYP2C19's *38 covers every site, while
    # *1 states a variant. Count every statement for coverage, even one we cannot draft.
    candidates = set.intersection(*({name for name, _ in entries} for entries in values_at.values()))
    if not candidates:
        warnings.append(f"{gene}: no CPIC allele states a value at every site. Left `ref` empty.")
        return None
    if len(candidates) > 1:
        warnings.append(f"{gene}: multiple CPIC alleles state a value at every site. Left `ref` empty.")
        return None
    (reference,) = candidates
    return reference


def _reference_bases(values_at: dict[RowKey, list[tuple[str, str]]], *, reference: str) -> dict[RowKey, str]:
    # Reading from the assembly would make the later reference check compare it with itself.
    # Withhold conflicting statements regardless of order.
    bases: dict[RowKey, str] = {}
    for site, entries in values_at.items():
        stated = {value for name, value in entries if name == reference}
        if len(stated) == 1:
            (base,) = stated
            if base in NUCLEOTIDES:
                bases[site] = base
    return bases


def _unfilled_haplotypes(path: Path) -> dict[tuple[Hashable, ...], list[HaplotypeRow]]:
    """Index older coordinate-only drafts by the compiler's own key before a base changes it."""
    by_key: dict[tuple[Hashable, ...], list[HaplotypeRow]] = {}
    if path.is_file() and path.stat().st_size:
        existing, errors, _ = load_csv_rows(path, HaplotypeRow, path.name)
        if errors:
            return {}  # append_rows owns the refusal, including the scaffold-specific diagnosis.
        for row in existing:
            if row.rsid is None and row.ref is None and (key := natural_key(row)) is not None:
                by_key.setdefault(key, []).append(row)
    return by_key


@dataclass
class _Skipped:
    functions: list[str] = field(default_factory=list)
    definitions: list[str] = field(default_factory=list)
    diplotypes: list[str] = field(default_factory=list)


_DRAFT_REFUSALS: dict[str, str] = {
    "hla": "the model requires IPD-IMGT/HLA nomenclature (RM334)",
    "collision": "spaceless collision with another name of this gene",
    "single": "one call, not a pair for diplotypes.csv",
    "multiple": "more than one / separator in a diplotype",
}


@dataclass
class _Names:
    written: dict[str, str]
    refused: dict[str, str]
    hla_errors: dict[str, str]


def _gene_names(gene: str, names: Iterable[str]) -> _Names:
    """Decide before filtering. Two source names with one spelling must never pick a winner."""
    refused: dict[str, str] = {}
    originals: dict[str, str] = {}
    hla_errors: dict[str, str] = {}
    for raw in dict.fromkeys(names):
        name = draft_name(raw)
        if name is None:
            reason = draft_name_refusal(raw)
            if reason is None:
                # draft_name and draft_name_refusal answer one question; a refusal with no reason is a defect
                # in that pair, never a name to skip silently.
                raise RuntimeError(f"draft_name refused {raw!r} but draft_name_refusal names no reason")
            refused[raw] = reason
            continue
        # Ask the model on the written name. It refuses *5701 but accepts *57:01 (RM334).
        # Its diagnostic quotes an individual name, so keep it apart from the shared reason
        # until we know the first example the filter leaves in the report.
        hla_error = hla_allele_refusal(gene, name)
        if hla_error is not None:
            hla_errors[raw] = hla_error
            refused[raw] = _DRAFT_REFUSALS["hla"]
        else:
            previous = originals.setdefault(name, raw)
            if previous != raw:
                refused[previous] = refused[raw] = _DRAFT_REFUSALS["collision"]
    written = {raw: name for name, raw in originals.items() if raw not in refused}
    return _Names(written=written, refused=refused, hla_errors=hla_errors)


def _report_skips(
    gene: str, skipped: dict[str, _Skipped], warnings: list[str], *, hla_errors: dict[str, str]
) -> None:
    for reason, group in sorted(skipped.items()):
        # A reference name can cover every site. Count each lost row, show each name only once.
        names = list(dict.fromkeys([*group.functions, *group.definitions]))
        detail = f" Names: {examples([repr(n) for n in names])}." if names else ""
        if group.diplotypes:
            detail += f" Calls: {examples([repr(call) for call in group.diplotypes])}."
        if reason == _DRAFT_REFUSALS["hla"]:
            # A refused name can occur only in a pair, even when --allele filters out its row.
            candidates = names or [part.strip() for part in group.diplotypes[0].split(_DIPLOTYPE_SEP)]
            diagnostic = next(hla_errors[n] for n in candidates if n in hla_errors)
            detail += f" First example: {diagnostic}."
        counts = [
            f"{len(rows)} {label}"
            for rows, label in (
                (group.functions, "allele(s)"),
                (group.definitions, "defining row(s)"),
                (group.diplotypes, "diplotype(s)"),
            )
            if rows
        ]
        warnings.append(f"{gene}: {', '.join(counts)} skipped — {reason}.{detail}")


def _haplotype_rows(
    variants: list[CpicDefiningVariant],
    read_window: ReadWindow = _no_reference,
    *,
    whole_gene: list[CpicDefiningVariant] | None = None,
    names: _Names | None = None,
    skipped: dict[str, _Skipped] | None = None,
    values_at: dict[RowKey, list[tuple[str, str]]] | None = None,
    reference: str | None = None,
    existing_path: Path | None = None,
    unread: set[str] | None = None,
) -> tuple[list[HaplotypeRow], list[str]]:
    """CPIC's defining variants → `haplotypes.csv` rows, skipping what the grammar cannot hold.

    A value in CPIC's deletion/insertion/repeat notation is spelled through `read_window` (RM253); the
    default reader reads nothing, so a caller with no sequence access withholds those rows, by reason.
    `whole_gene` is every defining variant CPIC publishes for the gene, before an `--allele` filter: a
    locus is read as a delins from all of its rows, never from the ones a filter happened to keep.
    The filter passes its already grouped `values_at` and its `reference` decision together.
    The whole gene's `names` and the shared `skipped` counts keep one naming decision and one
    warning per reason across functions, definitions and pairs.
    `existing_path` lets an append recognize an older coordinate-only row before filling a new key.
    `unread` is the set `read_window` filled with the local FASTA's own reasons for a read it could not
    serve; the `reference_unreadable` line appends them after its fixed text (RM500), which stays as it is.
    """
    rows: list[HaplotypeRow] = []
    warnings: list[str] = []
    # Aggregated for the third time in this file, and the same reason each time: a real CYP2D6 draft
    # emits ten of these for `*1` alone, one line apiece, which buries the licence row and the allele
    # skips underneath them.
    gene = variants[0].gene if variants else "?"
    definitions = variants if whole_gene is None else whole_gene
    if names is None:
        names = _gene_names(gene, (v.allele for v in definitions))
    groups = {} if skipped is None else skipped
    no_locus: list[str] = []
    not_spelled: dict[str, list[str]] = {}
    if values_at is None:
        values_at = _site_values(definitions)
        reference = _reference_allele(definitions[0].gene, values_at, warnings) if definitions else None
    bases = _reference_bases(values_at, reference=reference) if reference is not None else {}
    unfilled = _unfilled_haplotypes(existing_path) if bases and existing_path is not None else {}
    for variant in variants:
        if not variant.variant_allele:
            continue  # nothing definite to write
        if variant.unusable and variant.unusable != "notation":
            # An ambiguity is an open position (`_open_position_rows`, RM669); any other reason is
            # already reported by the client.
            continue
        if variant.allele in names.refused:
            groups.setdefault(names.refused[variant.allele], _Skipped()).definitions.append(variant.allele)
            continue
        name = names.written[variant.allele]
        if variant.unusable == "notation":
            label = f"{variant.allele}={variant.variant_allele}"
            parsed = parse_notation(variant.variant_allele)
            if isinstance(parsed, str):
                not_spelled.setdefault(parsed, []).append(label)
                continue
            if variant.chrom is None or variant.start is None:
                no_locus.append(f"{variant.allele}@{variant.start}")
                continue
            spelled = spell(
                parsed,
                variant.chrom,
                variant.start,
                read_window,
                delins_ref=delins_partner(values_at[_cpic_site(variant)], _REFERENCE_NAMES),
            )
            if isinstance(spelled, str):
                not_spelled.setdefault(spelled, []).append(label)
                continue
            rows.append(_spelled_row(name, variant, parsed, spelled))
            continue
        # Mirror `HaplotypeRow._validate_identification` exactly: rsid, or chrom AND start. The
        # guard used to accept a bare `start`, so `draft --gene CYP2C9` built a row with a position,
        # no chromosome and no rsID and died on an unhandled pydantic error. A guard that does not
        # match the model it builds is not a guard.
        #
        # Those 36 rows (18 CYP2C9, 14 TPMT, 4 NUDT15) are now *drafted* rather than skipped: the
        # chromosome they were missing is published on CPIC's `gene` table, and `defining_variants`
        # joins it (see `cpic.py`). What is left here is the genuine residue — a variant CPIC gives
        # neither an rsID nor a position for, or a gene whose `chr` cell is blank.
        if variant.rsid is None and (variant.chrom is None or variant.start is None):
            no_locus.append(f"{variant.allele}@{variant.start}")
            continue
        row = HaplotypeRow(
            haplotype_name=name,
            rsid=variant.rsid,
            # `chrom` was dropped on the floor here: `CpicDefiningVariant` carries one and this
            # never passed it, so a coordinate-identified variant would have been built without
            # its chromosome and rejected by the very rule the guard above checks. Latent while
            # CPIC publishes no chromosome, and exactly the kind of gap that bites the day it does.
            chrom=variant.chrom,
            # CPIC positions are GRCh38 1-based; stored as-is (see the module docstring).
            start=variant.start,
            ref=bases.get(_cpic_site(variant)) if variant.variant_allele in NUCLEOTIDES else None,
            allele=variant.variant_allele,
            gene=variant.gene,
        )
        if unfilled and row.rsid is None and row.ref is not None:
            # Reconstruct the pre-fill candidate so the model stamps its original key. A model_copy
            # would keep the new frozen key and append the same defining variant under a second name.
            original = HaplotypeRow.model_validate(row.model_dump(exclude={"ref"}))
            key = natural_key(original)
            if key is not None and same_row(original, unfilled.get(key, [])) is not None:
                row = original
        rows.append(row)
    if skipped is None:
        _report_skips(gene, groups, warnings, hla_errors=names.hla_errors)
    if no_locus:
        shown = ", ".join(no_locus[:3])
        rest = f" (+{len(no_locus) - 3} more)" if len(no_locus) > 3 else ""
        warnings.append(
            f"{gene}: {len(no_locus)} defining variant(s) skipped — CPIC gives no rsID and no usable "
            f"locus for them (no position, or no `chr` on the gene), and a haplotype row identified "
            f"by neither resolves to nothing. e.g. {shown}{rest}."
        )
    for reason, unspelled in sorted(not_spelled.items()):
        shown = ", ".join(unspelled[:3])
        rest = f" (+{len(unspelled) - 3} more)" if len(unspelled) > 3 else ""
        detail = ""
        if reason == "reference_unreadable" and unread:
            detail = f" The local FASTA could not serve the read: {examples(sorted(unread))}."
        warnings.append(
            f"{gene}: {len(unspelled)} defining allele(s) in CPIC's notation not spelled — "
            f"{NOT_SPELLED_EXPLANATION[reason]}. e.g. {shown}{rest}.{detail}"
        )
    return rows, warnings


def _open_position_rows(
    variants: list[CpicDefiningVariant],
    *,
    names: _Names,
    skipped: dict[str, _Skipped],
    values_at: dict[RowKey, list[tuple[str, str]]],
    reference: str | None,
    warnings: list[str],
) -> list[HaplotypeOpenPositionRow]:
    """CPIC's ambiguity codes → `haplotype_open_positions.csv` rows (RM669); the rows it could not place are
    named on `warnings`.

    The rows `_haplotype_rows` passes over as `"ambiguity"`: one per (haplotype, position), the code decoded
    into its plain bases (`IUPAC_BASES`), never into two defining rows. The naming decision is the gene's
    one (`names`), so a name refused there is refused here and counted with its other rows under the same
    reason. The identification guard is `HaplotypeRow`'s, which this model shares (an rsID, or `chrom` with
    `start`); two of CPIC's 53 open positions (CYP2D6 `*4`) have no rsID and go by position. `ref` is the
    reference allele's base at the site, as on a defining row, so a coordinate-only row keys the same way.
    """
    bases = _reference_bases(values_at, reference=reference) if reference is not None else {}
    rows: list[HaplotypeOpenPositionRow] = []
    no_locus: list[str] = []
    for variant in variants:
        if variant.unusable != "ambiguity" or not variant.variant_allele:
            continue
        if variant.allele in names.refused:
            skipped.setdefault(names.refused[variant.allele], _Skipped()).definitions.append(variant.allele)
            continue
        if variant.rsid is None and (variant.chrom is None or variant.start is None):
            no_locus.append(f"{variant.allele}@{variant.start}")
            continue
        # `unusable_allele_reason` answers "ambiguity" for a string of bases and codes, so a multi-letter
        # value is possible in principle; CPIC writes one letter at every one of its 53 (probed 2026-12-24).
        # A value naming several letters is not one open position and is left to the warning below.
        allowed = IUPAC_BASES.get(variant.variant_allele)
        if allowed is None:
            no_locus.append(f"{variant.allele}={variant.variant_allele}")
            continue
        rows.append(
            HaplotypeOpenPositionRow(
                haplotype_name=names.written[variant.allele],
                gene=variant.gene,
                rsid=variant.rsid,
                chrom=variant.chrom,
                start=variant.start,
                ref=bases.get(_cpic_site(variant)),
                allowed=ALLOWED_SEP.join(sorted(allowed)),
            )
        )
    if no_locus:
        gene = variants[0].gene
        warnings.append(
            f"{gene}: {len(no_locus)} open position(s) not drafted — CPIC gives no rsID and no usable locus "
            f"for them, or writes more than one code letter, so no haplotype_open_positions.csv row can hold "
            f"them: {examples(no_locus)}."
        )
    return rows


def _withhold_defined_sites(
    gene: str, rows: list[HaplotypeOpenPositionRow], spec_dir: Path, warnings: list[str]
) -> list[HaplotypeOpenPositionRow]:
    """Drop the open positions `haplotypes.csv` already defines by one base for the same haplotype (RM669).

    The compiler refuses a position both defining and open for one haplotype, and drafting never rewrites an
    authored cell, so appending CPIC's open row beside a concrete one written earlier (a module drafted before
    0.14, or curated by hand) would turn a compiling module into a refused one. The open row is withheld and
    named instead; the author decides which statement stays. Sameness is the compiler's own rule
    (`open_position_conflict`), asked of the defining rows as the compile will see them: an rsID-only row is
    first given its place from the module's `resolution.csv` by the compiler's positional fill, on rows
    loaded here and never written back, so it meets a coordinate-only open position at the same place.
    """
    path = spec_dir / "haplotypes.csv"
    if not rows or not path.is_file() or not path.stat().st_size:
        return rows
    existing, errors, _ = load_csv_rows(path, HaplotypeRow, path.name)
    if errors:
        return rows  # append_rows owns the refusal of an unreadable haplotypes.csv.
    # The author's overlay applies: this is an input read, never a merge baseline
    # (`@overlay-read-at-inputs-never-at-baselines`), so the rows are the ones the compile fills from.
    overrides, overlay_errors, _ = load_overlay(spec_dir)
    injected = read_resolution(
        spec_dir, overrides, resolve=True, genome_build=CPIC_GENOME_BUILD, strict=False
    )
    if not overlay_errors and injected.consulted and not injected.unread:
        resolve_positional_rows(existing, injected.table, CPIC_GENOME_BUILD)
    kept: list[HaplotypeOpenPositionRow] = []
    withheld: list[str] = []
    for row in rows:
        if open_position_conflict(row, existing) is not None:
            withheld.append(f"{row.haplotype_name}@{row.rsid or f'{row.chrom}:{row.start}'}")
        else:
            kept.append(row)
    if withheld:
        warnings.append(
            f"{gene}: {len(withheld)} open position(s) withheld — haplotypes.csv already defines the haplotype "
            f"at that position, and a position cannot be both defining and open; to take CPIC's open position, "
            f"delete every row defining the haplotype there (one per base, where the module stated either), "
            f"and publish the module only once its consumers read haplotype_open_positions, since a reader "
            f"without it then reads the reference base there (RM694): {examples(withheld)}."
        )
    return kept


def _spelled_row(
    name: str, variant: CpicDefiningVariant, notation: Notation, spelled: Spelled
) -> HaplotypeRow:
    """A translated notation as a coordinate-keyed haplotype row (RM253).

    **A repeat row carries no rsID.** CPIC names the whole multi-allelic site (`rs3064744` for UGT1A1's
    TA run), and that id is in no caller's ID column: arrays and dbSNP-annotated VCFs carry
    `rs34983651` for the `+TA` allele, and one imputation server stamps `rs606231201`, which dbSNP
    places as a different allele. A row keyed on the site id would key a spelling no input carries, so
    the coordinate is the key. A `DEL`/`INS` row keeps CPIC's rsID beside the coordinate, as a plain
    SNV row does: it names one event, and the coordinate check leaves an indel's re-anchoring undecided
    rather than calling it a disagreement.
    """
    return HaplotypeRow(
        haplotype_name=name,
        rsid=None if notation.kind == "repeat" else variant.rsid,
        chrom=spelled.chrom,
        start=spelled.start,
        ref=spelled.ref,
        allele=spelled.alt,
        gene=variant.gene,
    )


def _pair_or_reason(diplotype: str, *, names: _Names) -> tuple[str, str] | str:
    """A pair under its written names, or the first reason it cannot be written.

    MT-RNR1's haploid calls have writable names (RM253). The table needs a pair. A single
    G6PD call or an HLA status also lacks a second half, without implying a haploid gene.
    """
    parts = diplotype.split(_DIPLOTYPE_SEP)
    if len(parts) == 1:
        return _DRAFT_REFUSALS["single"]
    if len(parts) != 2:
        return _DRAFT_REFUSALS["multiple"]
    first, second = (part.strip() for part in parts)
    for raw in (first, second):
        if raw in names.refused:
            return names.refused[raw]
    return names.written[first], names.written[second]


def _selected_alleles(
    requested: Sequence[str], published: Sequence[str], gene: str, *, reference: str | None
) -> frozenset[str] | None:
    """The allele set to draft, or `None` for "everything CPIC publishes" (no filter).

    **Why a filter exists at all.** `draft --gene CYP2D6` produces 16,290 diplotype rows, 73% of them
    `Indeterminate` — every row a faithful transcription, and a module no human can read (RM34). The
    author's own bound is the allele set their caller can emit, and *n* alleles is *n(n+1)/2* pairs, so
    naming six collapses CYP2D6 to something authorable.

    **An unknown name refuses.** A typo silently yields a smaller module, which is the failure mode a
    filter must not introduce — and `--population` already set the precedent that a value the source does
    not have is reported rather than quietly drafting nothing.
    """
    if not requested:
        return None
    # Compared under the names the module writes, so `c.1003G>T (*11)` and `c.1003G>T(*11)` are one
    # allele; a name the drafter cannot write is compared as CPIC spells it.
    written = {(draft_name(p) or p) for p in published}
    wanted = {(draft_name(a.strip()) or a.strip()) for a in requested if a.strip()}
    unknown = sorted(wanted - written)
    if unknown:
        raise CpicError(
            f"{gene}: CPIC publishes no allele(s) {unknown}. Available: "
            f"{', '.join(sorted(written)) or '(none)'}."
        )
    # Keep reference pairs such as CYP2C9 *1/*2 when only *2 was requested. Taking *1
    # by name would also keep its variant sites in CYP2C19 and lose that gene's *38.
    if reference is not None:
        wanted.add(draft_name(reference) or reference)
    return frozenset(wanted)


#: Names recognized by the delins spelling rule.
_REFERENCE_NAMES: frozenset[str] = frozenset({"*1", REFERENCE_NAME})


_ParsedPair = tuple[CpicDiplotype, tuple[str, str]]


def _score_key(score: str | None) -> KeyPart:
    """Compare numeric scores by value. A bound is a CPIC label, never a point estimate."""
    if not score or key_text(score) in _NOT_SCORED:
        return None
    return key_number(float(score)) if _is_numeric(score) else key_text(score)


def _recommendation_rows(
    diplotypes: Sequence[_ParsedPair],
    recommendations: Sequence[CpicRecommendation],
    *,
    population: str | None,
) -> tuple[list[DiplotypeRow], list[str]]:
    """CPIC recommendations → drug-carrying `DiplotypeRow`s, joined on the phenotype.

    **Every clinical context is drafted, and `--population` filters rather than decides (0.5.1).**
    This used to refuse whenever CPIC scoped a gene/drug pair to more than one setting: clopidogrel
    has three (`CVI ACS PCI`, `CVI non-ACS non-PCI`, `NVI`) whose recommendations disagree, and with
    no column to hold the distinction, writing them all produced rows the compiler rejected as
    duplicates while writing one asserted a setting the author never chose. `DiplotypeRow.clinical_context`
    (RM29b) removes the dilemma rather than resolving it: the settings become distinct rows, keyed
    apart, and the *consumer* selects its own at query time. That is the right owner — which
    indication a patient is being treated for is knowable at query time and not at authoring time.

    `population` is kept as a filter for an author who genuinely wants one setting only, and an
    unknown value is still an error: silently drafting nothing because of a typo would look like
    "CPIC has no recommendations here".
    """
    populations = sorted({r.population for r in recommendations if r.population})
    warnings: list[str] = []
    if not recommendations:
        return [], warnings
    if population is not None and population not in populations:
        return [], [
            f"{recommendations[0].drug}: no CPIC recommendations for population {population!r}. "
            f"Available: {', '.join(populations) or '(none)'}."
        ]
    # One phenotype legitimately carries several rows, one per setting (RM29b). Within
    # a setting CPIC can still distinguish scores. Keep the whole cell until every claim
    # has been compared: older snapshots lost HLA-B and called both answers single-gene.
    cells: dict[RowKey, dict[KeyPart, list[CpicRecommendation]]] = {}
    for rec in recommendations:
        key = key_of(
            key_compared("gene", rec.gene),
            key_text(rec.phenotype),
            key_compared("drug", rec.drug),
            key_text(rec.population),
        )
        cells.setdefault(key, {}).setdefault(_score_key(rec.activity_score), []).append(rec)

    by_subject: dict[RowKey, list[dict[KeyPart, CpicRecommendation | None]]] = {}
    conflicts: list[str] = []
    for key, scores in cells.items():
        if population is not None and key[3] != key_text(population):
            continue
        context: dict[KeyPart, CpicRecommendation | None] = {}
        for score, claims in scores.items():
            advice = {(r.recommendation, r.implication, r.classification) for r in claims}
            rec = min(claims, key=lambda r: (r.population, r.phenotype, r.activity_score or ""))
            if len(advice) > 1:
                conflicts.append(
                    f"{rec.gene} {rec.phenotype}, score {rec.activity_score or 'unstated'}, "
                    f"{rec.drug}, population {rec.population!r}"
                )
                context[score] = None
            else:
                context[score] = rec
        by_subject.setdefault(key_of(key[0], key[1]), []).append(context)
    if conflicts:
        warnings.append(
            f"{len(conflicts)} cell(s) withheld for conflicting CPIC advice: {examples(sorted(conflicts))}."
        )

    rows: list[DiplotypeRow] = []
    unmatched: set[str] = set()
    missing_scores: set[str] = set()
    for entry, pair in diplotypes:
        if entry.phenotype is None:
            continue
        subject = key_of(key_compared("gene", entry.gene), key_text(entry.phenotype))
        if subject not in by_subject:
            unmatched.add(entry.phenotype)
            continue
        score = _score_key(entry.activity_score)
        matched: list[CpicRecommendation] = []
        for context in by_subject[subject]:
            # A phenotype-only guideline applies across scores. Once a score is named,
            # an unknown or different score cannot choose among the alternatives.
            target = None if context.keys() == {None} else score
            if target not in context:
                missing_scores.add(f"{entry.phenotype} ({entry.activity_score or 'unstated'})")
                continue
            rec_or_conflict = context[target]
            if rec_or_conflict is not None:
                matched.append(rec_or_conflict)
        for rec in sorted(matched, key=lambda r: (r.population, r.drug)):
            rows.append(
                DiplotypeRow(
                    gene=entry.gene,
                    haplotype_a=pair[0],
                    haplotype_b=pair[1],
                    phenotype=entry.phenotype,
                    drug=rec.drug,
                    recommendation_strength=rec.classification,
                    clinical_context=rec.population or None,
                    # CPIC's own words. The implication says what the genotype does, the recommendation
                    # says what to do about it; both are transcribed, neither is summarized.
                    conclusion=" ".join(part for part in (rec.implication, rec.recommendation) if part)
                    or f"{entry.gene} {entry.diplotype} and {rec.drug}: {entry.phenotype}",
                )
            )
    if missing_scores:
        warnings.append(
            f"{recommendations[0].drug}: no matching activity score in CPIC for "
            f"{len(missing_scores)} phenotype/score pair(s): {examples(sorted(missing_scores))}."
        )
    if unmatched:
        scope = f" in population {population!r}" if population else ""
        warnings.append(
            f"{recommendations[0].drug}: no CPIC recommendation for phenotype(s) "
            f"{sorted(unmatched)}{scope} — those diplotypes carry no drug row."
        )
    return rows, warnings


def draft_gene(
    spec_dir: Path,
    gene: str,
    *,
    drugs: Sequence[str] = (),
    alleles: Sequence[str] = (),
    population: str | None = None,
    declared_use: str = "unstated",
    definitions: bool | None = None,
    dry_run: bool = False,
    offline: bool = False,
    cpic_cache: Path | None = None,
    client: CpicClient | CpicSnapshotClient | None = None,
    sequences: SequenceProxy | None = None,
) -> PgxDraftResult:
    """Draft one gene's `haplotypes.csv`, `haplotype_open_positions.csv`, `allele_function.csv` and
    `diplotypes.csv` rows.

    Re-runnable and additive: call it once per gene, in any order, as a module grows. Rows already in
    the files are left exactly as they are. Only a non-commercial declaration admits definitions
    (including reference selection). By default that declaration includes them. Pass `definitions=False`
    for curation alone or `definitions=True` to require permission before drafting anything.

    `alleles` restricts the draft to a set of allele names (RM34, RM625) and is applied to **all four** tables:
    the defining variants of those alleles and their open positions (RM669), their function rows, and only
    the diplotypes whose *both* halves are in the set. Filtering one table and not the others would leave a module naming alleles it
    never defines, which is precisely what `_cross_validate_haplotype_definitions` warns about. The unique
    allele stating every site stays in the set when definitions are included. An empty filter takes
    everything CPIC publishes in the selected tables.

    `offline` (0.5.1, RM38) is the flag this provider simply did not have — every sibling pass took one,
    so a caller running the family under one switch had to know out of band that drafting ignored it,
    and forgetting meant silent egress from a run documented as making none. A built CPIC snapshot
    serves the draft; with none and `offline` set, nothing is drafted and the reason is returned.

    `sequences` (RM253) reads the GRCh38 bases a `DEL`/`INS`/repeat notation is spelled with; one proxy
    per run, so its cache is shared, and built lazily, so a gene with no notation reads nothing. Under
    `offline` only a local FASTA can supply those bases. Unreadable notation rows are withheld with the reason.
    """
    require_species(spec_dir, pass_name=draft_gene.__name__)
    # A re-draft cannot establish which definitions a legacy row covered. Never replace a
    # curator's row, and never let the merge keep permissive terms over a restricted append.
    recorded = {
        row.source: row
        for row in require_sources_file(spec_dir, error=CpicError)
        if row.layer == "annotation"
    }
    earlier = recorded.get(CPIC_TERMS.source)
    legacy = earlier is not None and taints_commercial_use(earlier)
    restriction = recorded.get(CPIC_DEFINITION_TERMS.source)
    # The first draft may have recorded an unstated use for the curation. A later declaration
    # for definitions then lives only on the second row because the first is never overwritten.
    declaration = CPIC_TERMS if restriction is None else CPIC_DEFINITION_TERMS
    declared_use, declared_from = effective_declared_use(spec_dir, declaration, declared_use)  # S105
    skip_reason = check_declared_use(CPIC_TERMS, declared_use)
    if skip_reason:
        # Acquisition-time refusal: nothing is fetched, because the terms are accepted by taking it.
        return PgxDraftResult(warnings=[skip_reason], skipped=True)

    if definitions is True:
        refusal = check_declared_use(CPIC_DEFINITION_TERMS, declared_use)
        if refusal is not None:
            # An explicit request cannot silently degrade to a curation-only draft.
            raise LicenseRefusal(refusal)
    if declared_use == "commercial" and (legacy or restriction is not None):
        raise LicenseRefusal(
            "A commercial draft conflicts with existing CPIC restrictions. Review licensing.csv "
            "and the origin of both definition tables, or draft the CC0 tables in a fresh spec."
        )
    include_definitions = declared_use == "non_commercial" if definitions is None else definitions
    if include_definitions and restriction is not None and not taints_commercial_use(restriction):
        raise LicenseRefusal(
            "The cpic_definitions annotation row must record commercial_use=false before drafting "
            "PharmVar-derived definitions. Review the licence table."
        )

    # **Asked before the client, not beside the rows it warns about** (R2-2). `source_build_mismatch`
    # raises `EnrichmentError` on a present-but-unreadable `module_spec.yaml`, which is right — a
    # module whose declaration cannot be read has no build to draft against — but asking it *after*
    # the CPIC queries meant the failure landed once the work was already paid for. It reads a file
    # beside the spec and costs nothing, so it belongs with the other precondition above. The warning
    # itself is still appended in its old place, so the reported order does not move.
    build_warning = source_build_mismatch(spec_dir, "CPIC", CPIC_GENOME_BUILD)

    warnings: list[str] = []
    owned = client is None
    if client is not None:
        cpic = client
    else:
        try:
            reference = resolve_cpic_reference(cpic_cache)
        except LaneInspectionError as exc:
            warnings.append(f"CPIC snapshot could not be read: {exc}")
            if offline:
                return PgxDraftResult(warnings=warnings, skipped=True)
            reference = None
        if reference is not None:
            cpic = CpicSnapshotClient(reference)
        elif offline:
            return PgxDraftResult(
                warnings=[
                    "CPIC draft skipped: --offline and no built snapshot. Build one with "
                    "`just-dna-enricher cpic build --out <dir>`, or point at it with "
                    "$JUST_DNA_CPIC_CACHE."
                ],
                skipped=True,
            )
        else:
            cpic = CpicClient()
    try:
        # Read inside the `try` for the reason `knows_drug` is asked here: the client is closed in the
        # `finally` below. `None` on the live client, which carries no release to name.
        cpic_dataset = getattr(cpic, "dataset", None)
        published = cpic.alleles_for_gene(gene)
        diplotypes = cpic.diplotypes_for_gene(gene)
        defining: list[CpicDefiningVariant] = []
        defining_warnings: list[str] = []
        if include_definitions:
            defining, defining_warnings = cpic.defining_variants(gene)
        elif definitions is None:
            warnings.append(
                f"{gene}: allele definitions withheld because PharmVar bars sale. Only --use "
                "non-commercial includes them and selects a reference allele."
            )
        by_drug = {drug: cpic.recommendations(gene, drug) for drug in drugs}
        # Asked here, inside the `try`, because the client is closed in the `finally` below — and
        # asked only for the drugs that came back empty, since that is the only case whose message
        # needs it. See `CpicClient.knows_drug`.
        #
        # **Its failure is caught, and that is R2-4.** By this line every substantive query has
        # already returned: the alleles, the diplotypes, the defining variants and the
        # recommendations are all in hand, and a complete draft exists. `knows_drug` exists only to
        # sharpen the *sentence* explaining an empty result, so letting a transport failure here
        # propagate would discard finished work to improve a message about it — the gnomAD rule
        # (a per-item error must never sink a batch) arriving in a different tier.
        #
        # The tri-state it is typed with was designed and, from the live client, never delivered:
        # `CpicClient.knows_drug` could only return `True`/`False` or raise, so the `known is None`
        # branch below was reachable from the snapshot client alone. R2-13 is what makes this
        # catchable at all — before it, the escape was a raw `httpx.HTTPStatusError`.
        drug_known: dict[str, bool | None] = {}
        partners: dict[str, list[str]] = {}
        allele_only: dict[str, bool] = {}
        unaskable: dict[str, str] = {}
        for drug, found in by_drug.items():
            if found:
                continue
            try:
                # Partners first (S102): a drug keyed on a gene *pair* has rows in the very table
                # `recommendations` read, so "no row for it" was false and "no single-gene
                # recommendation" was true but unexplained. A non-empty answer settles `knows_drug`
                # too — the source evidently lists the drug — so that request is not paid.
                partners[drug], allele_only[drug] = cpic.recommendation_scope(gene, drug)
                drug_known[drug] = True if partners[drug] or allele_only[drug] else cpic.knows_drug(drug)
            except CpicError as exc:
                drug_known[drug] = None
                unaskable[drug] = str(exc)
    finally:
        if owned:
            cpic.close()

    warnings = [*warnings, *defining_warnings]
    if legacy:
        warnings.append(
            f"{gene}: kept the earlier CPIC restrictions. Review licensing.csv and the origin of "
            "both definition tables before replacing the old row. A fresh draft separates CC0 curation."
        )
    if declared_from is not None:
        warnings.append(
            f"{gene}: CPIC use {declared_use!r} read from {declared_from}, recorded by an earlier run; "
            f"pass --use to declare otherwise."
        )
    # CPIC's `sequence_location` is GRCh38 and `haplotypes.csv` gets a `chrom`/`start` from it, so a
    # module declaring another build is about to record a position from the wrong assembly. Computed
    # at the top of the function; reported here.
    if build_warning and include_definitions:
        warnings.append(f"{gene}: {build_warning}")
    # Both delins spelling (RM253) and reference coverage (RM595) need the unfiltered definitions.
    values_at = _site_values(defining)
    reference_name = _reference_allele(gene, values_at, warnings) if defining else None
    selected = _selected_alleles(alleles, [a.allele for a in published], gene, reference=reference_name)
    # Include names found only in definitions or pairs. Filtering must never hide a collision.
    raw_names = [a.allele for a in published] + [v.allele for v in defining]
    pair_names: dict[str, None] = {}
    for entry in diplotypes:
        parts = entry.diplotype.split(_DIPLOTYPE_SEP)
        if len(parts) == 2:
            for part in parts:
                pair_names[part.strip()] = None
    # RM334 validates the gene CPIC supplies to AlleleFunctionRow, even if the query was lowercase.
    # Keep filtered-out names for collision detection. Unparsable pairs are always reported,
    # so choose the model's example only when reporting the rows that actually survived.
    names = _gene_names(published[0].gene if published else gene, [*raw_names, *pair_names])
    skipped: dict[str, _Skipped] = {}
    # Filter only parsable pairs, once for both phenotype and drug rows. Counting every row used to
    # read "567 of 16836 drafted" for six alleles: 546 CYP2D6 copy-number pairs (*4x≥3/*95) counted
    # as kept then skipped. Reporting those individually also buried the allele skips and licence row.
    parsable = 0
    kept: list[_ParsedPair] = []
    for entry in diplotypes:
        parsed = _pair_or_reason(entry.diplotype, names=names)
        if isinstance(parsed, str):
            skipped.setdefault(parsed, _Skipped()).diplotypes.append(entry.diplotype)
            continue
        parsable += 1
        if selected is None or (parsed[0] in selected and parsed[1] in selected):
            kept.append((entry, parsed))
    if selected is not None:
        reason = (
            f"including CPIC reference {draft_name(reference_name) or reference_name}"
            if reference_name is not None
            else "no unique CPIC reference, kept only requested alleles"
        )
        if include_definitions:
            # The existing filter report lists the whole set including the inferred reference.
            shown_alleles = ", ".join(sorted(selected))
        else:
            reason = "reference not checked, kept only requested alleles"
            shown_alleles = examples(sorted(selected))
        warnings.append(
            f"{gene}: --allele kept {len(selected)} allele(s) {shown_alleles} "
            f"({reason}) — {len(kept)} of {parsable} "
            f"diplotype(s) drafted; the rest name an allele outside the set."
        )
        published = [a for a in published if (draft_name(a.allele) or a.allele) in selected]
        defining = [v for v in defining if (draft_name(v.allele) or v.allele) in selected]

    unread: set[str] = set()
    read_window = _reference_reader(
        sequences or SequenceProxy(offline=offline), offline=offline, unread=unread
    )
    haplotypes, haplotype_warnings = _haplotype_rows(
        defining,
        read_window,
        values_at=values_at,
        names=names,
        skipped=skipped,
        reference=reference_name,
        existing_path=spec_dir / "haplotypes.csv",
        unread=unread,
    )
    warnings.extend(haplotype_warnings)
    open_rows = _open_position_rows(
        defining,
        names=names,
        skipped=skipped,
        values_at=values_at,
        reference=reference_name,
        warnings=warnings,
    )
    open_rows = _withhold_defined_sites(gene, open_rows, spec_dir, warnings)

    function_rows: list[AlleleFunctionRow] = []
    for allele in published:
        if allele.allele in names.refused:
            skipped.setdefault(names.refused[allele.allele], _Skipped()).functions.append(allele.allele)
            continue
        name = names.written[allele.allele]
        function_rows.append(
            AlleleFunctionRow(
                gene=allele.gene,
                allele=name,
                activity_value=allele.activity_value,
                function_status=allele.function_status,
            )
        )

    diplotype_rows: list[DiplotypeRow] = []
    # Aggregated, not one line per row: CYP2C19 alone produced ~600 identical warnings, which buries
    # every other finding in the run. A cap with the total stated beats a wall with nothing stated.
    unscorable: dict[str, list[str]] = {}
    # S106: DPYD's HGVS pairs used to be reported as CYP2D6 copy numbers. Share each actual
    # reason with the function and definition rows instead of guessing from a failed parse.
    _report_skips(gene, skipped, warnings, hla_errors=names.hla_errors)
    for entry, pair in kept:
        if entry.phenotype is None:
            continue  # nothing to conclude; a row whose only content is the pair says nothing
        if entry.activity_score and not _is_numeric(entry.activity_score):
            # Two different things, and they were reported as one. `"≥3.0"` is a *bound*: real
            # information the numeric bin columns cannot hold. `"n/a"` is CPIC saying it did not
            # score this diplotype — an absence, which is an empty cell here and not a finding at
            # all. Calling that "an inequality rather than a number" was simply wrong.
            bucket = "unscored" if entry.activity_score.strip().lower() in _NOT_SCORED else "bounded"
            unscorable.setdefault(bucket, []).append(f"{entry.diplotype}={entry.activity_score}")
        diplotype_rows.append(
            DiplotypeRow(
                gene=entry.gene,
                haplotype_a=pair[0],
                haplotype_b=pair[1],
                phenotype=entry.phenotype,
                conclusion=f"{entry.gene} {entry.diplotype}: {entry.phenotype}",
            )
        )

    for bucket, entries in sorted(unscorable.items()):
        shown = ", ".join(entries[:3])
        rest = f" (+{len(entries) - 3} more)" if len(entries) > 3 else ""
        warnings.append(
            f"{gene}: {len(entries)} diplotype(s) carry no numeric activity score — "
            + (
                "CPIC records them as not scored, so the cell is simply empty"
                if bucket == "unscored"
                else "CPIC gives a bound rather than a value; add a bin by hand if you need one"
            )
            + f". e.g. {shown}{rest}."
        )

    # Drug rows are *added to* the phenotype table, not a replacement for it: the plain rows answer
    # "what phenotype is this pair", the drug rows answer "and what does CPIC say to do about it for
    # this drug". Different questions, and `_TABLE_DUPE_KEYS` keys on `drug`, so both coexist.
    for drug, recommendations in by_drug.items():
        if not recommendations:
            # Three outcomes, not one sentence. "CPIC has no recommendations for X" was emitted
            # identically for a typo and for a real drug CPIC scores in a shape this table does not
            # hold — warfarin being exactly that: the guideline exists, it is a dosing algorithm over
            # several genes rather than a per-phenotype recommendation, so nothing lands here and the
            # author was told CPIC has nothing. Same distinction the rsID vocabulary makes between a
            # mistyped id and a real one the source records differently.
            known = drug_known.get(drug)
            if allele_only.get(drug):
                detail = (
                    "CPIC recommendations for this drug are keyed on allele status only. "
                    "There is no phenotype to join to diplotypes.csv"
                )
            elif partners.get(drug):
                # The arm S102 found missing, and it was unreachable on the snapshot path: `known`
                # is `None` there, so the "no row for it" sentence below was reached for a drug with
                # 35 rows in that very table, all keyed on TPMT *and* NUDT15. Named here, before the
                # other readings, because it is the one positive fact the source has for the drug.
                detail = (
                    f"CPIC keys every recommendation for it that names {gene} on more than one gene "
                    f"({gene} together with {examples(partners[drug])}, {len(partners[drug])} partner gene(s)). "
                    "A row about the pair is not "
                    f"a statement about {gene} alone, and no authored table is keyed on two genes yet, "
                    f"so nothing lands in diplotypes.csv; pairing across genes is the open RM28"
                )
            elif known is False:
                detail = (
                    "CPIC does not list that drug at all — check the spelling (CPIC uses lowercase "
                    "generic names)"
                )
            elif drug in unaskable:
                # A third reading of "could not establish", kept apart from the snapshot one below
                # because the remedies differ: this one is re-runnable and that one is not. Folding
                # them would put the snapshot's sentence in front of an author who has no snapshot.
                detail = (
                    f"CPIC could not be asked whether it lists that drug ({unaskable[drug]}), so "
                    "whether the name is a typo or a real drug with no phenotype-keyed "
                    "recommendation is undetermined. The rest of the draft is unaffected and was "
                    "written; re-run to settle this line"
                )
            elif known is None:
                # Deliberately does NOT say "re-run without --offline": the route is snapshot-first,
                # so a provisioned cache is used whether or not --offline was passed, and advising a
                # flag that changes nothing is the same defect as the joinability warning telling a
                # GRCh37 author to re-run enrich.
                detail = (
                    "the CPIC snapshot has no usable recommendation for this gene and drug. "
                    "Drug coverage is incomplete, and older snapshots omit allele-only recommendations. "
                    "Only the live API can confirm whether CPIC lists this drug. It is consulted "
                    "only when no snapshot is present"
                )
            else:
                # Reached with `partners` empty, so this is a drug CPIC lists and publishes no
                # recommendation row for at all — warfarin, whose guideline is a dosing algorithm
                # rather than a recommendation table (zero rows in the snapshot, measured for S102).
                # A drug keyed on a gene pair is the arm above, not this one.
                detail = (
                    "CPIC lists the drug but publishes no phenotype-keyed recommendation row for it "
                    "at all — a guideline shaped as a dosing algorithm (warfarin) has no row to draft"
                )
            warnings.append(f"{gene}: nothing drafted for {drug!r} — {detail}.")
            continue
        drug_rows, drug_warnings = _recommendation_rows(kept, recommendations, population=population)
        warnings.extend(drug_warnings)
        diplotype_rows.extend(drug_rows)

    # The licence row lands inside each table's own commit (RM232). Build the matching closure
    # before each append so it can be handed to it. `record_draft_provenance` below calls the
    # same body for the run that covered something and appended nothing.
    before = _before_draft(spec_dir, _PROVIDER, error=CpicError)
    # Keep cpic first for the dataset and function projection. The second row records the
    # restriction on the same snapshot, only when a definition table actually contributes.
    sources = [CPIC_TERMS.source]
    with_definitions = [*sources, CPIC_DEFINITION_TERMS.source]
    reports: list[DraftReport] = []
    for csv_name, rows, table_sources in (
        ("haplotypes.csv", haplotypes, with_definitions),
        ("haplotype_open_positions.csv", open_rows, with_definitions),
        ("allele_function.csv", function_rows, sources),
        ("diplotypes.csv", diplotype_rows, sources),
    ):
        if not rows:
            continue
        commit_licence = licence_commit(
            sources=table_sources,
            spec_dir=spec_dir,
            dataset=cpic_dataset,
            declared_use=declared_use,
            error=CpicError,
        )
        report = append_rows(spec_dir, csv_name, list(rows), dry_run=dry_run, before_commit=commit_licence)
        reports.append(report)
        if table_sources == with_definitions and any(outcome.covered for outcome in report.outcomes):
            sources = with_definitions
    if not dry_run and any(outcome.covered for report in reports for outcome in report.outcomes):
        # A pass that consults a source must WRITE its `SourceRow`. This one did not, and of the three
        # providers it is the one where that matters most: CPIC definitions retain a no-sale clause,
        # so a module drafted from it and carrying no `sources.csv` leaves the compile gate nothing to
        # refuse on — the restriction simply disappears. Building the row and not writing it is the
        # exact `clingen.py` bug, and it was sitting in the newest provider.
        #
        # **`dataset` was the missing half and it is what makes the tautology visible here (RM73).**
        # This provider copies `function_status` straight out of CPIC and `pgx._function_conflicts`
        # then compares that very column against CPIC — the RM4 shape exactly, and it went unmarked
        # for two releases because this was the one provider recording no release at all. `None` on
        # the live client, deliberately: with no label there is nothing to establish a copy against,
        # so the check simply runs, which is the conservative direction.
        # **`withdraw_stale_dataset` is new here (RM228).** `dataset` was recorded and never
        # withdrawn, so a module widened from a newer CPIC release kept a licence row naming the
        # older one — `merge_sources_file` is never-clobber, which protects a curator's terms and
        # turns the release label into a false claim. The digest restamp is driven by this provider's
        # `kind` now rather than by remembering the call.
        warnings.extend(
            record_draft_provenance(
                provider=_PROVIDER,
                before=before,
                sources=sources,
                spec_dir=spec_dir,
                dataset=cpic_dataset,
                covered=True,
                drafted=any(report.added for report in reports),
                declared_use=declared_use,
                error=CpicError,
            )
        )
    return PgxDraftResult(reports=reports, warnings=warnings)


def _is_numeric(value: str) -> bool:
    try:
        float(value)
    except ValueError:
        return False
    return True
