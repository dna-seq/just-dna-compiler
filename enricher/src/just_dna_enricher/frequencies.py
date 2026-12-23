"""`enrich-frequencies` — the second pass: coordinates in, `frequencies.csv` out.

Structured like `enrich()`, and deliberately a *separate pass* rather than more work inside it. The
resolution pass answers "where is this variant"; this one answers "how common is it" — different
question, different output file, different failure mode, and a module may want one without the other.

It consumes `resolution.csv` rather than `variants.csv`, because a frequency is per *allele at a
coordinate*: the resolution table is where an rsID has already become `chrom-pos-ref-alt`, which is
exactly the key gnomAD wants. That also sidesteps the multi-allelic-rsID problem entirely — a problem
the resolver link has to solve, and this pass never meets.

**This is the first online-only link in the whole chain.** There is no offline snapshot to fall back
on and there will not be one: the v4.1 sites VCFs are 58 GB (exomes) and 742 GB (genomes), so a
frequency slice is not a thing that ships. `--offline` therefore makes this pass a no-op with a
warning rather than a failure. That is not a hole in reproducibility: once `frequencies.csv` is
written it *is* the pin, and every later compile reads it offline and deterministically.
"""

import csv
import logging
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.compiler import load_csv_rows
from just_dna_format.base import derive_variant_key
from just_dna_format.frequency import FrequencyRow
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.normalize import now_utc_iso
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vocab import population_sort_key

from just_dna_enricher.enrich.outcome import EnrichmentError
from just_dna_enricher.enrich.subjects import module_resolution_rows
from just_dna_enricher.gnomad import (
    FREQUENCY_DATASET_LABEL,
    FREQUENCY_GENOME_BUILD,
    FrequencyAnswer,
    GnomadClient,
    GnomadError,
    covers_locus,
)
from just_dna_enricher.licensing import (
    _on_commit,
    overlaid_input_rows,
    record_table_sources,
    require_sources_file,
    sidecar_path,
    table_datasets,
)
from just_dna_enricher.model_frequencies import model_frequencies
from just_dna_enricher.verification import examples

logger = logging.getLogger(__name__)

_FIELDNAMES = [
    "variant_key",
    "rsid",
    "chrom",
    "start",
    "ref",
    "alt",
    "genome_build",
    "population",
    "allele_count",
    "allele_number",
    "homozygote_count",
    "hemizygote_count",
    "faf95",
    "dataset",
    "vrs_id",
    "caid",
    "source",
    "status",
    "fetched_at",
]


class FrequencyEnrichmentError(RuntimeError):
    """Raised in strict mode when a resolved variant gets no frequency."""


class FrequencyUnavailable(FrequencyEnrichmentError):
    """gnomAD could not be reached, so no frequency question was put at all (RM101).

    A subclass rather than a second exception, so every existing `except FrequencyEnrichmentError` still
    catches it (P3 — additive within a major). It exists because this pass could fail two ways that
    want different responses and had one type for both: **gnomAD was asked and never answered**, and a resolved variant genuinely has no frequency under `strict`.
    Only this one means the source was asked and never answered.

    Before RM101 this case did not reach `FrequencyEnrichmentError` at all — a `GnomadError` travelled straight
    out through a `try/finally` with no `except`, so a caller's handler, written against the type
    this module documents, was silent for exactly the failure it was written for.
    """


@dataclass
class FrequencyResult:
    rows: list[FrequencyRow]
    covered: list[str] = field(default_factory=list)  # variant_keys that got at least one row
    missing: list[str] = field(default_factory=list)  # resolved alleles gnomAD did not know
    # Alleles gnomAD does not COVER — kept apart from `missing` because they are a different answer.
    # `missing` means asked and absent; these were never askable, so counting them as absences would
    # report an unknown as a negative (see `gnomad.covers_locus`).
    uncovered: list[str] = field(default_factory=list)
    #: Alleles gnomAD answered with an error rather than a record or an absence (RM361): no row is
    #: written for them, and the next run asks again. Never in `missing`.
    unanswered: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    mode: str = "best_effort"
    skipped_offline: bool = False
    model_frequency_differences: list[str] = field(default_factory=list)


def format_faf95(value: float | None) -> str:
    """Render `faf95` to a canonical cell — the one stored float in the table.

    Every other number here is an integer count precisely so CSV round-trips are exact; `faf95` has no
    integer form. `str()` is the right tool and a fixed `%.12g` would be a mistake: since Python 3.1,
    `str(float)` produces the *shortest string that reloads to the identical double*, which is both
    exactly lossless and deterministic across platforms for IEEE-754. A fixed-precision format would
    be deterministic but would silently truncate, and it would disagree with the compiler's reverse
    writer (`_scalar_cell`), leaving the same number spelled two ways depending on who last wrote the
    file.
    """
    if value is None:
        return ""
    return str(value)


def _alleles_from_resolution(
    rows: list[ResolutionRow],
) -> tuple[list[tuple[str, str, int, str, str]], list[str]]:
    """Expand resolved rows into `(variant_key, chrom, start, ref, alt)` — one entry per ALT.

    Returns `(alleles, off_build)`, the second being the `variant_key`s left out because their assembly
    is not the one gnomAD serves.

    A multi-allelic `alts` cell becomes several entries, each re-keyed to *its own* allele identity via
    `derive_variant_key`, because a frequency is per ALT. That key is the table's own and not the
    weights key (S191): a weights row authored by rsID keeps the rsID, so the join is the coordinate.
    Emitted in first-occurrence order, de-duplicated, so the request order (and so the written table)
    is deterministic.

    **A row on another build is skipped, and that is a correctness fix rather than an optimization.**
    gnomAD's variant id is `chrom-pos-ref-alt` and carries no assembly, so a GRCh37 coordinate is a
    well-formed request that returns whatever GRCh38 variant sits at that number: the pass would have
    written a **different variant's** counts under this module's key, with no error anywhere. The same
    row also reached `derive_variant_key` without a `build`, so it minted a GRCh38 `ga4gh:VA.…` for a
    GRCh37 coordinate — the same false content-addressed identity the reverse and enrich paths were
    producing, from a third place.
    """
    seen: set[tuple[str, int, str, str]] = set()
    out: list[tuple[str, str, int, str, str]] = []
    off_build: list[str] = []
    for row in rows:
        if row.chrom is None or row.start is None or row.ref is None or not row.alts:
            continue
        if row.status == "not_found":
            continue
        if row.genome_build != FREQUENCY_GENOME_BUILD:
            off_build.append(row.variant_key)
            continue
        for alt in (a.strip() for a in row.alts.split(",")):
            if not alt:
                continue
            coord = (row.chrom, row.start, row.ref, alt)
            if coord in seen:
                continue
            seen.add(coord)
            key = derive_variant_key(None, row.chrom, row.start, row.ref, alt, build=row.genome_build)
            out.append((key, row.chrom, row.start, row.ref, alt))
    return out, off_build


def _variant_id(chrom: str, start: int, ref: str, alt: str) -> str:
    """gnomAD's `chrom-pos-ref-alt` id (its chromosomes carry no `chr` prefix, like ours)."""
    return f"{chrom}-{start}-{ref}-{alt}"


def _existing(frequencies_path: Path, *, error: type[Exception]) -> dict[RowKey, FrequencyRow]:
    existing: dict[RowKey, FrequencyRow] = {}
    if frequencies_path.exists():
        rows, errors, _ = load_csv_rows(frequencies_path, FrequencyRow, "frequencies.csv")
        if errors:
            raise error(f"existing frequencies.csv is invalid: {errors[0]}")
        for row in rows:
            existing[merge_key(row)] = row

    return existing


def check_frequency_limit(
    spec: Path,
    *,
    resolution: list[ResolutionRow],
    catalog_rows: list[CatalogScoreTermRow],
    max_frequency_terms: int,
) -> None:
    """Preflight the next pass against the rows enrich is about to commit, without asking gnomAD."""
    path = sidecar_path(spec, "frequencies.csv", error=EnrichmentError)
    existing = _existing(path, error=EnrichmentError)
    rows = overlaid_input_rows(spec, "resolution.csv", resolution, error=EnrichmentError)
    alleles, _ = _alleles_from_resolution(module_resolution_rows(spec, rows))
    model_frequencies(
        spec,
        rows,
        None,
        EnrichmentError,
        existing=list(existing.values()),
        original={a[1:] for a in alleles},
        catalog_rows=catalog_rows,
        max_frequency_terms=max_frequency_terms,
        preflight=True,
    )


def enrich_frequencies(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    populations: list[str] | None = None,
    dataset: str = FREQUENCY_DATASET_LABEL,
    write: bool = True,
    client: GnomadClient | None = None,
    max_frequency_terms: int | None = None,
) -> FrequencyResult:
    """Fill `frequencies.csv` from the coordinates already in `resolution.csv`.

    `populations` restricts the emitted ancestry groups (e.g. `["global"]` keeps the table to one row
    per allele — the human-legibility escape hatch for a module that wants the number, not the
    breakdown). `None` keeps every group the source reports.

    Existing rows are authoritative and are merged, never clobbered — the same rule `enrich()` applies
    to `resolution.csv`, and it is what makes a hand-corrected number survive a re-run. Note the same
    consequence, too: to regenerate after a machinery change you must delete the file first.
    """
    with nullcontext(client) if client is not None or offline else GnomadClient() as gnomad:
        return _enrich_frequencies(
            Path(spec_dir),
            mode,
            populations,
            dataset,
            write,
            None if offline else gnomad,
            max_frequency_terms=max_frequency_terms,
        )


def _enrich_frequencies(
    spec_dir: Path,
    mode: str,
    populations: list[str] | None,
    dataset: str,
    write: bool,
    client: GnomadClient | None,
    *,
    max_frequency_terms: int | None,
) -> FrequencyResult:
    # Both through the shared resolver: the module may keep either table under `derived/` (RM49), and
    # a pass that read one layout and wrote the other would leave two copies behind.
    resolution_path = sidecar_path(spec_dir, "resolution.csv", error=FrequencyEnrichmentError)
    frequencies_path = sidecar_path(spec_dir, "frequencies.csv", error=FrequencyEnrichmentError)
    if write:
        # Fail on a placeholder or half-edited licence table now, before the fetch (S98, RM231).
        require_sources_file(spec_dir, error=FrequencyEnrichmentError)

    if not resolution_path.exists():
        raise FrequencyEnrichmentError(
            f"no resolution.csv in {spec_dir} — the frequency pass reads resolved coordinates, so run "
            f"`just-dna-enricher enrich` first."
        )
    resolution_rows, errors, _ = load_csv_rows(resolution_path, ResolutionRow, resolution_path.name)
    if errors:
        raise FrequencyEnrichmentError(f"resolution.csv is invalid: {errors[0]}")
    # **The overlay, before anything reads a coordinate** (RM136). This is an INPUT read: the pass
    # consumes `resolution.csv` and writes a different file, so it must see what the module *asserts*
    # — the same rows the compiler's checks see — rather than what the last enrichment happened to
    # write. Without this an author's correction was honoured one tier over and invisible here, so the
    # same finding came back on every run with no way to clear it.
    resolution_rows = overlaid_input_rows(
        spec_dir, "resolution.csv", resolution_rows, error=FrequencyEnrichmentError
    )
    # Only the module's own loci are asked about: not a study's LD proxy (RM331), nor a kept hand placement
    # of a variant no table names (RM572). The model terms below still look their places up in every row.
    try:
        module_rows = module_resolution_rows(spec_dir, resolution_rows)
    except EnrichmentError as exc:
        raise FrequencyEnrichmentError(str(exc)) from exc

    existing = _existing(frequencies_path, error=FrequencyEnrichmentError)
    alleles, off_build = _alleles_from_resolution(module_rows)
    original = {a[1:] for a in alleles}
    try:
        models = model_frequencies(
            spec_dir,
            resolution_rows,
            client,
            FrequencyEnrichmentError,
            max_frequency_terms=max_frequency_terms,
            existing=list(existing.values()),
            original=original,
        )
    except GnomadError as exc:
        raise FrequencyUnavailable(f"gnomAD could not place model terms: {exc}") from exc
    probes = models.candidates - original
    for chrom, start, ref, alt in sorted((models.known | probes) - original):
        key = derive_variant_key(None, chrom, start, ref, alt, build=FREQUENCY_GENOME_BUILD)
        alleles.append((key, chrom, start, ref, alt))
    if off_build:
        # One counted line, not one per row, and it names the build rather than the count alone: an
        # author on GRCh37 needs to know the pass declined rather than found nothing.
        logger.warning(
            "Frequency enrichment skipped %d row(s) whose genome_build is not %s: gnomAD v4 is "
            "%s-only and its variant id carries no assembly, so querying a coordinate from another "
            "build would return a different variant's counts under this module's key. Examples: %s",
            len(off_build),
            FREQUENCY_GENOME_BUILD,
            FREQUENCY_GENOME_BUILD,
            off_build[:3],
        )
    wanted_populations = {p.strip().lower() for p in populations} if populations else None

    if client is None:
        logger.warning(
            "Frequency enrichment skipped: --offline and gnomAD has no offline snapshot (the v4.1 "
            "sites VCFs are 58 GB exomes / 742 GB genomes). Any existing frequencies.csv is kept as "
            "the pin; compiles stay reproducible from it."
        )
        out = sorted(existing.values(), key=_sort_key)
        if write and existing:
            _write_frequencies_csv(out, frequencies_path)
        differences = models.differences(out, dataset)
        _report_frequency_differences(differences)
        return FrequencyResult(
            model_frequency_differences=differences,
            rows=out,
            sources=sorted({r.source for r in out if r.source}),
            mode=mode,
            skipped_offline=True,
            missing=sorted({key for key, *_ in alleles} - {r.variant_key for r in out}),
        )

    # Only fetch what no existing row already covers — a re-run after adding two variants costs one
    # request, not a full refetch of a table that is already right.
    # Read off the rows, never by unpacking the merge key positionally: the key is
    # `FrequencyRow._KEY_FIELDS` now, so a member added there would silently reshape this tuple (S51).
    covered_keys = {row.variant_key for row in existing.values()}
    wanted = [a for a in alleles if a[0] not in covered_keys]
    # A locus gnomAD does not cover is not asked about at all. Two reasons, and the second is the
    # important one: the request would spend a slot of a 10-per-minute budget to learn nothing, and
    # gnomAD's silence about a locus it never looked at is indistinguishable from a real absence — so
    # asking is how the false `not_found` got written in the first place.
    to_fetch = [a for a in wanted if covers_locus(a[1], a[2]) is not False]
    uncovered = [a for a in wanted if covers_locus(a[1], a[2]) is False]
    fetched: dict[str, FrequencyAnswer] = {}
    unanswered_ids: set[str] = set()
    if to_fetch:
        # The online roster and the fetch share one pacing gate.
        try:
            fetched = client.fetch_frequencies(
                [_variant_id(chrom, start, ref, alt) for _, chrom, start, ref, alt in to_fetch]
            )
        except GnomadError as exc:
            raise FrequencyUnavailable(f"gnomAD could not be reached: {exc}") from exc
        unanswered_ids = set(getattr(client, "unanswered", {})) & {
            _variant_id(chrom, start, ref, alt) for _, chrom, start, ref, alt in to_fetch
        }

    fetched_at = now_utc_iso()
    out = list(existing.values())
    covered: list[str] = []
    missing: list[str] = []
    unanswered: list[str] = []
    filtered_global: list[FrequencyRow] = []
    for key, chrom, start, ref, alt in to_fetch:
        payload = fetched.get(_variant_id(chrom, start, ref, alt))
        if not payload and (chrom, start, ref, alt) in probes:
            continue
        if not payload and _variant_id(chrom, start, ref, alt) in unanswered_ids:
            # gnomAD answered this allele's alias with an error, not with an absence (RM361): no row,
            # so nothing is pinned, and the next run asks again.
            unanswered.append(key)
            continue
        if not payload or not payload.get("populations"):
            missing.append(key)
            # A `not_found` row is a FACT — "gnomAD was asked and does not have this allele" — and is
            # materially different both from a variant that was never queried (no row at all) and from
            # one at a locus gnomAD does not cover (`not_covered`, below). Reaching this branch means
            # the locus IS in the callset and the allele is absent from those samples.
            out.append(
                FrequencyRow(
                    variant_key=key,
                    chrom=chrom,
                    start=start,
                    ref=ref,
                    alt=alt,
                    population="global",
                    dataset=dataset,
                    source="gnomad",
                    status="not_found",
                    fetched_at=fetched_at,
                )
            )
            continue
        covered.append(key)
        for entry in payload["populations"]:
            selected = wanted_populations is None or entry["population"] in wanted_populations
            if not selected and not (models.claims and entry["population"] == "global"):
                continue
            row = FrequencyRow(
                variant_key=key,
                rsid=payload.get("rsid"),
                chrom=chrom,
                start=start,
                ref=ref,
                alt=alt,
                dataset=dataset,
                vrs_id=payload.get("vrs_id"),
                caid=payload.get("caid"),
                source="gnomad",
                status="resolved",
                fetched_at=fetched_at,
                **entry,
            )
            if selected:
                out.append(row)
            else:
                filtered_global.append(row)

    # Recorded rather than omitted: an author looking at the table should be able to see that gnomAD has
    # no answer here, instead of wondering why the row is absent. One aggregated line, not one per row.
    uncovered = [a for a in uncovered if a[1:] not in probes]
    for key, chrom, start, ref, alt in uncovered:
        out.append(
            FrequencyRow(
                variant_key=key,
                chrom=chrom,
                start=start,
                ref=ref,
                alt=alt,
                population="global",
                dataset=dataset,
                source="gnomad",
                status="not_covered",
                fetched_at=fetched_at,
            )
        )
    if uncovered:
        logger.warning(
            "%d allele(s) sit outside gnomAD's callset and were recorded as not_covered, not asked "
            "about and not counted as absent (%s). gnomAD hard-masks the Y pseudoautosomal region — "
            "those bases duplicate the X PAR — so it has no frequency to give there; the X spelling of "
            "the same place does. This is an unknown, not a zero.",
            len(uncovered),
            ", ".join(f"{chrom}:{start} {ref}>{alt}" for _, chrom, start, ref, alt in uncovered),
        )

    out.sort(key=_sort_key)
    differences = models.differences(out + filtered_global, dataset)
    _report_frequency_differences(differences)
    result = FrequencyResult(
        model_frequency_differences=differences,
        rows=out,
        covered=sorted(set(covered)),
        missing=sorted(set(missing)),
        unanswered=sorted(set(unanswered)),
        uncovered=sorted({key for key, *_ in uncovered}),
        sources=sorted({r.source for r in out if r.source}),
        mode=mode,
    )
    # `result.uncovered` is deliberately NOT part of this gate. `strict` means "a reproducible
    # artifact", and a locus outside gnomAD's callset is perfectly reproducible — it will be outside it
    # on every run. Refusing would make a pseudoautosomal module uncompilable under `strict` for a
    # reason no authored edit could fix, which is the opposite of what a strict failure is for.
    if result.unanswered:
        logger.warning(
            "gnomAD answered %d allele(s) with an error rather than a record (%s): no row is written for "
            "them, which is unchecked rather than absent, and the next run asks again.",
            len(result.unanswered),
            result.unanswered[:3],
        )
        if mode == "strict":
            raise FrequencyUnavailable(
                f"strict frequency enrichment: gnomAD answered {len(result.unanswered)} allele(s) with an "
                f"error rather than a record: {result.unanswered}. Nothing was established about them."
            )
    if mode == "strict" and result.missing:
        raise FrequencyEnrichmentError(
            f"strict frequency enrichment: {len(result.missing)} resolved allele(s) have no gnomAD "
            f"frequency: {result.missing}. gnomAD genuinely lacks rare/private alleles, so this is "
            f"often correct data rather than a fetch failure — add the rows by hand or use "
            f"mode='best_effort'."
        )
    if write:
        # Same rule as every other pass that consults a source: record its terms, or the module cannot
        # account for it. gnomAD is CC0 and asks for attribution, which is what this row carries.
        # Inside the table's commit, so neither file exists without the other (S98, RM231).
        _write_frequencies_csv(
            out,
            frequencies_path,
            # Each source's licence row labelled by the release every committed row it answered
            # states, or withheld when they differ (RM373, `licensing.record_table_sources`).
            before_commit=_on_commit(
                lambda: record_table_sources(
                    table_datasets(out, release=lambda row: row.dataset),
                    "frequency",
                    spec_dir,
                    error=FrequencyEnrichmentError,
                    # A routine merge declares nothing, so it retires no licence row (RM383).
                    answered_every_row=False,
                )
            ),
        )
    return result


def _report_frequency_differences(differences: list[str]) -> None:
    if differences:
        logger.warning(
            "For %d term(s) the stated effect-allele frequency differs from gnomAD: %s. Check cohort and strand.",
            len(differences),
            examples(differences),
        )


def _sort_key(row: FrequencyRow) -> tuple[str, str, tuple[int, str]]:
    """Deterministic emission order: by allele, then by the canonical ancestry-group order."""
    return (row.variant_key, row.alt or "", population_sort_key(row.population))


def _write_frequencies_csv(
    rows: list[FrequencyRow], output_path: Path, *, before_commit: Callable[[], None] | None = None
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
            writer.writerow(
                {
                    "variant_key": row.variant_key,
                    "rsid": row.rsid or "",
                    "chrom": row.chrom or "",
                    "start": row.start if row.start is not None else "",
                    "ref": row.ref or "",
                    "alt": row.alt or "",
                    "genome_build": row.genome_build,
                    "population": row.population,
                    "allele_count": row.allele_count if row.allele_count is not None else "",
                    "allele_number": row.allele_number if row.allele_number is not None else "",
                    "homozygote_count": (row.homozygote_count if row.homozygote_count is not None else ""),
                    "hemizygote_count": (row.hemizygote_count if row.hemizygote_count is not None else ""),
                    "faf95": format_faf95(row.faf95),
                    "dataset": row.dataset,
                    "vrs_id": row.vrs_id or "",
                    "caid": row.caid or "",
                    "source": row.source or "",
                    "status": row.status or "",
                    "fetched_at": row.fetched_at or "",
                }
            )
