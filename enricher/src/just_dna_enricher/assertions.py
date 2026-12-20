"""`enrich-assertions` — resolved coordinates in, `clinical_assertions.csv` out (0.6, RM25).

The number this workspace was computing and throwing away. `clinical.ClinSigFinding.confidence`
renders a star rating into a warning string and keeps nothing; `clinvar_draft.draft_gene_panel` uses
it as a *filter* (default 2 — multiple submitters, no conflicts) and keeps nothing. So a compiled
module flattened a one-star single submission and a practice guideline to the same `clin_sig`, and
every consumer that wanted the difference had to re-derive it — a recomputation is a place to drift,
which is the argument RM40/RM41 already made twice.

Structured like `enrich_frequencies`, and for its reason: it consumes `resolution.csv` rather than
`variants.csv`, because a clinical record is per *allele at a coordinate* and the resolution table is
where an rsID has already become `chrom-pos-ref-alt`. That is also what keeps it clear of the
multi-allelic-rsID problem — one rsID at one locus legitimately carries a pathogenic, a benign and an
uncertain allele (`rs33922842` in HBB), so looking clinical significance up by rsID would manufacture
disagreements out of ClinVar agreeing with itself.

**Fully offline-capable, unlike the frequency pass.** ClinVar ships as a snapshot, so this reads the
same injected parquet the resolver link and the cross-check read, provisioning it when the run is not
offline — the `enrich()` shape, and no second CLI flag. `dataset` comes from the snapshot's own
`release.json`, so a consumer can tell which ClinVar release a record was read from; a re-review is
exactly the change this table exists to make visible, and it is only visible against a stated release.

**This is not the cross-check and does not touch it.** `clinical.verify_clin_sig` compares the
*author's* `clin_sig` against ClinVar's and warns in both modes, deliberately, because failing would
make the format arbitrate a clinical dispute. This pass records what ClinVar says and adjudicates
nothing; nothing here escalates that check, and the compiler's coherence check over this table is a
position-orphan check for the same reason.
"""

import csv
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows
from just_dna_format.assertions import ClinicalAssertionRow
from just_dna_format.base import derive_variant_key
from just_dna_format.keys import cell_key, key_of, merge_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.normalize import now_utc_iso
from just_dna_format.resolution import ResolutionRow
from pydantic import ValidationError

from just_dna_enricher.clinical import _NOT_ASKED_REASON, _leftmost_spelling, _Spelling
from just_dna_enricher.clinvar import clinvar_dataset_label, lookup_clin_sig
from just_dna_enricher.download import ensure_clinvar_snapshot
from just_dna_enricher.enrich.outcome import EnrichmentError
from just_dna_enricher.enrich.subjects import study_proxy_rsids
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import (
    CLINVAR_TERMS,
    overlaid_input_rows,
    record_table_sources,
    require_sources_file,
    sidecar_path,
    table_datasets,
)
from just_dna_enricher.locations import resolve_clinvar_reference
from just_dna_enricher.net import release_dataset, stated_release
from just_dna_enricher.sequences import SequenceProxy, _grch38_window, held_by_one_run
from just_dna_enricher.verification import examples

logger = logging.getLogger(__name__)

CLINVAR_SOURCE = CLINVAR_TERMS.source

#: The assembly the ClinVar snapshot is built on, as a named constant rather than a literal.
#:
#: The fourth build-confusion this workspace has paid for, so it gets the treatment the third one
#: earned (`gnomad.FREQUENCY_GENOME_BUILD`). The snapshot's lookup key is `(chrom, start, ref, alt)`
#: and carries no assembly, so a GRCh37 coordinate is a *well-formed* query returning whatever GRCh38
#: record sits at that number — a different variant's clinical call written under this module's key,
#: with no error anywhere.
ASSERTION_GENOME_BUILD = "GRCh38"

#: Label prefix for the `dataset` column, completed with the snapshot's own release date.
_DATASET_PREFIX = "clinvar"

#: The column order, derived from the model rather than hand-kept (`SOURCES_FIELDNAMES`'s rule).
#: `ClinicalAssertionRow` has no compiler-stamped fields, so every declared field is a real column.
_FIELDNAMES = list(ClinicalAssertionRow.model_fields)


class ClinicalAssertionError(RuntimeError):
    """Raised in strict mode when a resolved allele gets no clinical record, or a read fails."""


@dataclass
class ClinicalAssertionResult:
    rows: list[ClinicalAssertionRow] = field(default_factory=list)
    #: `variant_key`s that got at least one archive record.
    covered: list[str] = field(default_factory=list)
    #: Resolved alleles the archive was asked about and has no record for. A fact, not a failure.
    missing: list[str] = field(default_factory=list)
    #: Alleles left out because their assembly is not the one the snapshot is built on. Separate from
    #: `missing` because nobody asked about them — reporting them as absences would be the false
    #: negative `gnomad.covers_locus` exists to prevent one table over.
    off_build: list[str] = field(default_factory=list)
    #: `variant_key`s of alleles the pass could not ask about at a spelling ClinVar files them under
    #: (RM518: a right-shifted indel whose leftmost spelling could not be read). Neither `missing`
    #: nor `covered`: nobody asked, so it is not an absence (`@unreachable-not-absent`; 0.12 review
    #: round 1, C1).
    not_asked: list[str] = field(default_factory=list)
    dataset: str = ""
    mode: str = "best_effort"
    #: The pass did not run because no snapshot could be reached. A first-class answer, distinct from
    #: "ran and found nothing" and from a failure.
    skipped_no_snapshot: bool = False
    #: Why inspection or use failed. A skip with no snapshot provisioned has no such error.
    snapshot_error: str | None = None


#: `(variant_key, rsid, chrom, start, ref, alt, asked)`: an allele as resolved, and the spelling the
#: archive is asked at (RM518), which differs only for a row the enricher judged not left-aligned.
_Allele = tuple[str, str | None, str, int, str, str, tuple[str, int, str, str]]


def _alleles_from_resolution(
    rows: list[ResolutionRow],
    *,
    spelling: _Spelling | None = None,
) -> tuple[list[_Allele], list[str], list[str]]:
    """Expand resolved rows into `(variant_key, rsid, chrom, start, ref, alt, asked)` — one per ALT.

    The third element is the keys of alleles not asked (RM518): a row whose `left_aligned` is `False`
    is asked at the spelling `spelling` gives, since ClinVar files an indel at its leftmost spelling,
    and one whose spelling this run cannot decide is not asked at all. Its row keeps the resolved
    coordinate and the key minted from it, so the table still joins the module as authored.

    The same expansion `frequencies._alleles_from_resolution` performs, including the off-build skip,
    and deliberately not shared with it: that one filters on gnomAD's build and this one on the
    snapshot's, so a single helper would have to take the build as an argument and the two call sites
    would still have to know which constant to hand it. Two named constants beside two callers is the
    shape that made the third build confusion findable.

    Emitted in first-occurrence order and de-duplicated, so the query and the written table are
    deterministic (Principle 7).
    """
    seen: set[tuple[str, int, str, str]] = set()
    out: list[_Allele] = []
    off_build: list[str] = []
    not_asked: list[str] = []
    for row in rows:
        if row.chrom is None or row.start is None or row.ref is None or not row.alts:
            continue
        if row.status == "not_found":
            continue
        if row.genome_build != ASSERTION_GENOME_BUILD:
            off_build.append(row.variant_key)
            continue
        for alt in (a.strip() for a in row.alts.split(",")):
            if not alt:
                continue
            coord = (row.chrom, row.start, row.ref, alt)
            if coord in seen:
                continue
            seen.add(coord)
            # `build=` is passed because `alts` is: a single-alt substitution mints a `ga4gh:VA.…`
            # here, and the default would mint a GRCh38 identity whatever the row says. The off-build
            # skip above already guarantees the two agree; passing it anyway is what keeps that true
            # if the guard is ever loosened.
            key = derive_variant_key(None, row.chrom, row.start, row.ref, alt, build=row.genome_build)
            # The rsID travels from the resolution row rather than from the archive, and that is the
            # cheaper of two honest routes: `clinvar.lookup_clin_sig` does not select it, and widening
            # a reader two other callers share — one of them a query-plan guard asserting the returned
            # dict exactly — to carry a value this table already holds would be the expensive one.
            asked: tuple[str, int, str, str] | None = coord
            if spelling is not None and row.left_aligned is False:
                asked = spelling(*coord)
            if asked is None:
                not_asked.append(key)
                continue
            out.append((key, row.rsid, row.chrom, row.start, row.ref, alt, asked))
    return out, off_build, not_asked


def _assertion_spelling(
    rows: list[ResolutionRow], *, offline: bool, sequences: SequenceProxy | None
) -> _Spelling | None:
    """The leftmost-spelling map for this run, or `None` when no row needs one (RM518).

    Read the supplied source through the same window as `enrich()`, building its default only
    when a row was judged not left-aligned, so a module with none reads no sequence.
    """
    if not any(row.left_aligned is False for row in rows):
        return None
    if offline and sequences is not None and not getattr(sequences, "local_fasta", False):
        logger.warning("Clinical-assertion pass: offline ignores the supplied non-FASTA sequence proxy.")
        sequences = None
    if sequences is None:
        sequences = SequenceProxy(offline=offline)
    sequences = held_by_one_run(sequences, offline=offline)
    return _leftmost_spelling(_grch38_window(sequences.subsequence))


def snapshot_dataset(reference: Path | None) -> str:
    """The `dataset` label for records read from this snapshot: `clinvar_dataset_label`, the one spelling.

    The function `enrich`, the clinical cross-check and `--verify-datasets` read too (RM373: this read
    `clinvar_file_date` by hand, and a digest-only snapshot was `clinvar_unknown` here and its digest
    everywhere else). A snapshot that states no release gets the bare lane (`release_dataset`, RM361):
    an unknown written down as unknown, never as a release of that name.
    """
    return clinvar_dataset_label(reference) or release_dataset(_DATASET_PREFIX, None)


def _row_release(row: ClinicalAssertionRow) -> str | None:
    """The release a row states for its licence row's label: `None` for the bare lane (no release)."""
    return stated_release(row.dataset, _DATASET_PREFIX)


def enrich_clinical_assertions(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    clinvar_cache: Path | None = None,
    download: bool = True,
    write: bool = True,
    sequences: SequenceProxy | None = None,
) -> ClinicalAssertionResult:
    """Fill `clinical_assertions.csv` from the coordinates already in `resolution.csv`.

    Existing rows are authoritative and merged, never clobbered — the standing rule, with its standing
    consequence: to regenerate after a machinery change, delete the file first. The merge key is
    `(variant_key, variation_id)`, which is the archive's grain: ClinVar genuinely holds several
    records for one allele under different conditions, and collapsing them would pick a condition on
    the author's behalf.

    A resolved allele the archive has no record for gets a `not_found` row, unlike the gene-validity
    pass's silence. The two differ because the sources differ: ClinVar covers the genome, so "asked
    and absent" is a fact about the allele, while a gene-curation body's silence only means nobody has
    assessed the gene yet.

    `sequences` supplies the reference for a right-shifted indel, as in `enrich()`. With no
    override the run builds its default proxy. Only a local FASTA can supply bases offline.

    `download` provisions the published snapshot when no local one is found, exactly as `enrich()`
    does — `--offline` is the switch, and there is deliberately no second flag. With no snapshot
    reachable the pass is a no-op with a warning (`skipped_no_snapshot`), never a failure.
    """
    spec_dir = Path(spec_dir)
    resolution_path = sidecar_path(spec_dir, "resolution.csv", error=ClinicalAssertionError)
    assertions_path = sidecar_path(spec_dir, "clinical_assertions.csv", error=ClinicalAssertionError)
    if write:
        # Fail on a placeholder or half-edited licence table now, before the fetch (S98, RM231).
        require_sources_file(spec_dir, error=ClinicalAssertionError)

    if not resolution_path.exists():
        raise ClinicalAssertionError(
            f"no resolution.csv in {spec_dir} — the clinical-assertion pass reads resolved "
            f"coordinates, so run `just-dna-enricher enrich` first."
        )
    resolution_rows, errors, _ = load_csv_rows(resolution_path, ResolutionRow, resolution_path.name)
    if errors:
        raise ClinicalAssertionError(f"{resolution_path.name} is invalid: {errors[0]}")
    # **The overlay, before anything reads a coordinate** (RM136). An INPUT read: this pass consumes
    # `resolution.csv` and writes a different file, so it must see what the module asserts rather than
    # what the last enrichment wrote. The merge baseline below stays RAW — feeding post-overlay rows
    # to a pass that writes that same file would bake the correction in (RM83).
    resolution_rows = overlaid_input_rows(
        spec_dir, "resolution.csv", resolution_rows, error=ClinicalAssertionError
    )
    # A study's LD proxy has a row only for the compiler's allele check (RM331); it is not one of the
    # module's loci, so this pass does not ask about it or write a fact row the compile calls an orphan.
    try:
        proxies = study_proxy_rsids(spec_dir)
    except EnrichmentError as exc:
        raise ClinicalAssertionError(str(exc)) from exc
    resolution_rows = [row for row in resolution_rows if row.variant_key not in proxies]

    existing_rows: list[ClinicalAssertionRow] = []
    if assertions_path.exists():
        parsed, errors, _ = load_csv_rows(assertions_path, ClinicalAssertionRow, assertions_path.name)
        if errors:
            raise ClinicalAssertionError(f"existing {assertions_path.name} is invalid: {errors[0]}")
        existing_rows = parsed

    alleles, off_build, not_asked = _alleles_from_resolution(
        resolution_rows, spelling=_assertion_spelling(resolution_rows, offline=offline, sequences=sequences)
    )
    if not_asked:
        # Warned in both modes and written as no row: nobody asked, which is not ClinVar having no
        # record (`@unreachable-not-absent`); a `not_found` row would assert the absence.
        logger.warning(
            "Clinical-assertion pass did not ask ClinVar about %d allele(s): %s. %s",
            len(not_asked),
            _NOT_ASKED_REASON,
            examples(sorted(set(not_asked))),
        )
    if off_build:
        # One counted line naming the build, not one per row: an author on GRCh37 needs to know the
        # pass declined rather than that the archive found nothing.
        logger.warning(
            "Clinical-assertion enrichment skipped %d row(s) whose genome_build is not %s: the "
            "ClinVar snapshot is %s-only and its lookup key carries no assembly, so a coordinate "
            "from another build would return a different variant's record under this module's key. "
            "Examples: %s",
            len(off_build),
            ASSERTION_GENOME_BUILD,
            ASSERTION_GENOME_BUILD,
            off_build[:3],
        )

    try:
        reference = resolve_clinvar_reference(clinvar_cache)
        if reference is None and not offline and download:
            # Provisioning wired the way `enrich()` wires it: best-effort, so a failure degrades to a
            # skip rather than sinking the pass.
            try:
                ensure_clinvar_snapshot(clinvar_cache)
            except LaneInspectionError:
                raise
            except Exception as exc:
                logger.warning("ClinVar snapshot provisioning failed (%s); the pass is skipped.", exc)
            else:
                reference = resolve_clinvar_reference(clinvar_cache)
    except LaneInspectionError as exc:
        logger.warning("Clinical-assertion pass skipped: ClinVar snapshot could not be read. %s", exc)
        return ClinicalAssertionResult(
            rows=sorted(existing_rows, key=_sort_key),
            mode=mode,
            skipped_no_snapshot=True,
            snapshot_error=f"fix access to the ClinVar snapshot ({exc})",
            off_build=sorted(set(off_build)),
            not_asked=sorted(set(not_asked)),
        )
    if reference is None:
        logger.warning(
            "Clinical-assertion pass skipped: no ClinVar snapshot is reachable%s. Any existing "
            "clinical_assertions.csv is kept as the pin; compiles stay reproducible from it. "
            "Provision one with `just-dna-enricher cache pull --only clinvar`, or build your own "
            "with `just-dna-enricher clinvar build`.",
            " and --offline was given" if offline else "",
        )
        out = sorted(existing_rows, key=_sort_key)
        if write and existing_rows:
            _write_assertions_csv(out, assertions_path)
        return ClinicalAssertionResult(
            rows=out,
            mode=mode,
            skipped_no_snapshot=True,
            off_build=sorted(set(off_build)),
            not_asked=sorted(set(not_asked)),
        )

    dataset = snapshot_dataset(reference)
    # **Every in-scope allele is asked about on every run, and that is a deliberate departure from
    # `enrich_frequencies`.** That pass skips an allele any existing row covers because gnomAD costs a
    # slot of a 10-per-minute budget; this one reads a local parquet, where the same skip protects
    # nothing and costs correctness. ClinVar *grows*: skipping on `variant_key` meant a newly-published
    # record could never reach an allele the table already mentioned, and a `not_found` row — an
    # absence recorded before the first submission — became a permanent pin. Dedup happens per record
    # instead, on the `(variant_key, variation_id)` grain this table is documented to have.
    wanted = list(alleles)

    def _unusable(reason: object) -> ClinicalAssertionResult:
        """Degrade rather than sink the run, keeping any existing table as the pin.

        The rule the resolver link and the cross-check already follow for a located-but-unusable
        snapshot. **Two causes reach it, and they are the same cause**: a query that fails, and a
        record whose values this reader cannot load. Treating the second as a crash and the first as a
        skip would be an arbitrary split — both mean *this snapshot is not one this reader can use* —
        and the second is not hypothetical: the published ClinVar repo still carries a pre-split
        `clinvar.parquet` whose columns are raw VCF INFO fields, so a reader that ever globbed it
        would see ClinVar's own `Pathogenic/Likely_pathogenic` where the vocabulary is expected.
        """
        logger.warning(
            "ClinVar reference at %s is present but not usable (%s); the clinical-assertion pass "
            "is skipped this run. Rebuild it with `just-dna-enricher clinvar build`.",
            reference,
            reason,
        )
        kept = sorted(existing_rows, key=_sort_key)
        if write and existing_rows:
            _write_assertions_csv(kept, assertions_path)
        return ClinicalAssertionResult(
            rows=kept,
            mode=mode,
            skipped_no_snapshot=True,
            snapshot_error=f"ClinVar reference at {reference} is present but not usable",
            off_build=sorted(set(off_build)),
            not_asked=sorted(set(not_asked)),
        )

    try:
        records = lookup_clin_sig(reference, [asked for *_allele, asked in wanted])
    except Exception as exc:
        return _unusable(exc)

    fetched_at = now_utc_iso()
    # `ClinicalAssertionRow._KEY_FIELDS`, not a restated tuple: this pass and the published
    # `hints.key_fields("clinical_assertions.csv")` then cannot disagree (S51). The two `seen.add`
    # calls below build the same shape for a row that does not exist yet.
    seen = {merge_key(row) for row in existing_rows}
    out: list[ClinicalAssertionRow] = list(existing_rows)
    covered: list[str] = []
    missing: list[str] = []
    #: Alleles whose recorded absence this run has answered — see the withdrawal below.
    answered: set[str] = set()
    for key, rsid, chrom, start, ref, alt, asked in wanted:
        found = records.get(asked, [])
        if not found:
            missing.append(key)
            # A `not_found` row is a FACT — the archive was consulted and has no record for this
            # allele — and is materially different from an allele that was never queried, which has
            # no row at all. Carried under `(key, None)` so re-running against the same snapshot
            # re-states the absence rather than appending a second copy of it.
            absent = key_of(cell_key(ClinicalAssertionRow, "variant_key", key), None)
            if absent in seen:
                continue
            seen.add(absent)
            out.append(
                ClinicalAssertionRow(
                    variant_key=key,
                    rsid=rsid,
                    chrom=chrom,
                    start=start,
                    ref=ref,
                    alt=alt,
                    genome_build=ASSERTION_GENOME_BUILD,
                    dataset=dataset,
                    source=CLINVAR_SOURCE,
                    status="not_found",
                    fetched_at=fetched_at,
                )
            )
            continue
        covered.append(key)
        answered.add(key)
        for record in found:
            variation_id = _text(record.get("variation_id"))
            pair = key_of(
                cell_key(ClinicalAssertionRow, "variant_key", key),
                cell_key(ClinicalAssertionRow, "variation_id", variation_id),
            )
            if pair in seen:
                continue
            seen.add(pair)
            # A record this reader cannot load is the snapshot being unusable, not this row being
            # interesting — same verdict as a failed query, reached above. Caught narrowly
            # (`ValidationError`, not `Exception`) so a genuine bug in the lines below still surfaces
            # as a bug instead of being reported as somebody else's bad parquet.
            try:
                out.append(
                    ClinicalAssertionRow(
                        variant_key=key,
                        rsid=rsid,
                        chrom=chrom,
                        start=start,
                        ref=ref,
                        alt=alt,
                        genome_build=ASSERTION_GENOME_BUILD,
                        clin_sig=_text(record.get("clin_sig")),
                        clin_sig_raw=_text(record.get("clin_sig_raw")),
                        review_status=_text(record.get("review_status")),
                        review_stars=record.get("review_stars"),
                        condition=_text(record.get("condition")),
                        variation_id=variation_id,
                        dataset=dataset,
                        source=CLINVAR_SOURCE,
                        status="resolved",
                        fetched_at=fetched_at,
                    )
                )
            except ValidationError as exc:
                return _unusable(f"record {variation_id} at {chrom}:{start} — {exc}")

    # **A recorded absence the archive has since answered is withdrawn, not left beside the answer.**
    # This is the one place the pass removes a row it wrote earlier, and the narrowness is the point:
    # `not_found` is this pass's own bookkeeping — "the archive was consulted and has none" — and it
    # stops being true the moment a record exists. Keeping both would make the table assert an absence
    # and a presence for one allele, which is worse than either. Nothing else is touched: a `resolved`
    # row, and any row a curator wrote about an allele the archive still lacks, both survive untouched.
    if answered:
        out = [r for r in out if not (r.status == "not_found" and r.variant_key in answered)]

    out.sort(key=_sort_key)
    result = ClinicalAssertionResult(
        rows=out,
        covered=sorted(set(covered)),
        missing=sorted(set(missing)),
        off_build=sorted(set(off_build)),
        not_asked=sorted(set(not_asked)),
        dataset=dataset,
        mode=mode,
    )
    # `off_build` is deliberately NOT part of this gate, for the reason `not_covered` is outside the
    # frequency pass's: `strict` means "a reproducible artifact", and a coordinate on another assembly
    # is reproducibly out of this snapshot's reach. Refusing would make a GRCh37 module uncompilable
    # for a reason no authored edit could fix.
    if mode == "strict" and result.missing:
        raise ClinicalAssertionError(
            f"strict clinical-assertion enrichment: {len(result.missing)} resolved allele(s) have no "
            f"ClinVar record: {result.missing}. Most variants are not in ClinVar at all, so this is "
            f"usually correct data rather than a read failure — use mode='best_effort'."
        )
    if write:
        # Same rule as every other pass that consults a source: record its terms, or the module cannot
        # account for it. ClinVar is public-domain and asks to be cited, which is what this row carries.
        # Inside the table's commit, so neither file exists without the other (S98, RM231).
        _write_assertions_csv(
            out,
            assertions_path,
            # Each source's licence row labelled by the release every committed row it answered
            # states, or withheld when they differ (RM373, `licensing.record_table_sources`).
            before_commit=lambda: record_table_sources(
                table_datasets(out, release=_row_release),
                "clinical_assertion",
                spec_dir,
                error=ClinicalAssertionError,
                # A routine merge declares nothing, so it retires no licence row (RM383).
                answered_every_row=False,
            ),
        )
    return result


def _text(value: object) -> str | None:
    """A snapshot cell → a stripped string, or `None` when it says nothing.

    DuckDB hands back `None` for a null and the model wants `None` rather than `''`, so an empty
    string is folded to `None` here: an empty cell reloads as `None` on the next compile, and a table
    that spelled the same absence two ways would hash as two facts.
    """
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _sort_key(row: ClinicalAssertionRow) -> tuple:
    """Deterministic emission order (Principle 7): by locus, then allele, then archive record."""
    return (
        row.chrom or "",
        row.start if row.start is not None else -1,
        row.ref or "",
        row.alt or "",
        row.variant_key,
        row.variation_id or "",
    )


def _write_assertions_csv(
    rows: list[ClinicalAssertionRow], output_path: Path, *, before_commit: Callable[[], None] | None = None
) -> None:
    """Write the table with a fixed column order and canonical cells (byte-stable across runs).

    **This file is a pure build product since 0.7 (RM124).** Hand-editing it is not expected and
    nothing preserves such an edit — a correction to a derived row belongs in `overrides.csv` beside
    the spec, where the compiler applies it on every build and it travels with the reason it was
    made. That is what makes deleting this file and re-running cost nothing: the author's judgements
    are not in here to lose. The re-run itself is unchanged, and still gap-fills rather than re-asking
    every subject; what changed is that leaving a recorded row alone now risks nothing.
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
    """Render one value to a canonical CSV cell, matching the compiler's reverse writer exactly."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
