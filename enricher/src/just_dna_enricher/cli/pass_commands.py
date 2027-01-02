"""The enrichment passes: `enrich`, `frequencies`, `gene-metrics`, `dosage`, `gene-validity`, `gwas`,
`gwas-summary-stats`, `assertions`, `literature`, `pgx` and `ld-pairs` (RM260 split this out of the former
single-file `cli.py`).
"""

from pathlib import Path

import typer

from just_dna_enricher import gwas_catalog_build
from just_dna_enricher.answer_store import answer_usage_lines
from just_dna_enricher.assertions import (
    ASSERTION_GENOME_BUILD,
    ClinicalAssertionError,
    enrich_clinical_assertions,
)
from just_dna_enricher.cli._shared import NoAnswerStore, SequenceURI, _mode, _use, app, sequence_source
from just_dna_enricher.clingen import DEFAULT_CLINGEN_URL, ClinGenError, enrich_dosage_sensitivity
from just_dna_enricher.currency import unchecked_sentences
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich
from just_dna_enricher.frequencies import FrequencyEnrichmentError, enrich_frequencies
from just_dna_enricher.gene_metrics import GeneMetricsEnrichmentError, enrich_gene_metrics
from just_dna_enricher.gene_validity import CLINGEN_SOURCE as CLINGEN_VALIDITY_SOURCE
from just_dna_enricher.gene_validity import GeneValidityError, enrich_gene_validity
from just_dna_enricher.grch37 import summarize_build_diagnoses
from just_dna_enricher.gwas import GwasError, enrich_gwas
from just_dna_enricher.gwas_sumstats import (
    DEFAULT_MAX_STREAM_MB,
    DEFAULT_RUN_SECONDS,
    DEFAULT_STUDY_SECONDS,
    SUMMARY_STATS_TABLE,
    SummaryStatsError,
    enrich_gwas_summary_stats,
)
from just_dna_enricher.ld_pairs import LD_PAIRS_CSV, LdError, LdUnavailable, enrich_ld_pairs
from just_dna_enricher.licensing import LicenseRefusal, sidecar_path, sources_path
from just_dna_enricher.literature import (
    DEFAULT_SUPPLEMENT_MAX_BYTES,
    DEFAULT_SUPPLEMENT_READ_SECONDS,
    DoiCitation,
    LiteratureEnrichmentError,
    LiteratureResult,
    enrich_literature,
)
from just_dna_enricher.locations import repro_out
from just_dna_enricher.pass_species import SpeciesDeclarationError
from just_dna_enricher.pgx import PgxEnrichmentError, enrich_pgx
from just_dna_enricher.sequences import summarize_ref_mismatches
from just_dna_enricher.strchive_validity import enrich_strchive_validity
from just_dna_enricher.verification import examples


def _decline_line(unresolved_count: int) -> str:
    return f"resolution unchanged. Unresolved subjects: {unresolved_count}"


def _fully_resolved_reason(result: EnrichmentResult) -> str:
    """Why the flag reads as it does when the run declined its sources for the stated species (RM684).

    `fully_resolved` only says no subject lacks a position. Beside a decline, `True` alone read as "the
    sources answered", when nobody was asked: the author had stated every position. The flag keeps its
    value; the words name what it rests on and the declined species, read off the run's own decision
    rather than the spec. A run the species gate allowed prints the flag bare, as before.

    A declined run keeps only the rows already recorded, so with none every position present came from
    the author. A recorded row may outlive its subject, so check for zero subjects first (RM686).
    Without a count, keep "no subject lacked one" because it makes no claim that a position exists.
    """
    if result.declined is None or _species_asked(result):
        # Asked in place of the human links (RM683): the species line above says so, and whatever the flag
        # reads rests on Ensembl's answer, so neither "nothing needed resolving" nor "declined" is true.
        return ""
    species = result.declined.species
    if not result.fully_resolved:
        return f" (left unresolved: sources declined for species {species})"
    if result.subjects == 0:
        return f" (nothing needed resolving: no subjects; sources declined for species {species})"
    if result.rows:
        return (
            " (nothing needed resolving: no subject lacked an authored or recorded position; "
            f"sources declined for species {species})"
        )
    return (
        " (nothing needed resolving: no subject lacked an authored position; "
        f"sources declined for species {species})"
    )


def _species_asked(result: EnrichmentResult) -> bool:
    """The module's own Ensembl species was asked in place of the human links (RM683)."""
    return result.species_link is not None and result.species_link.outcome == "asked"


def _left_unchanged(result: EnrichmentResult) -> bool:
    """A species decline wrote nothing unless the module's Ensembl species was asked in its place (RM683)."""
    return result.declined is not None and not _species_asked(result)


def _species_line(result: EnrichmentResult) -> str | None:
    link = result.species_link
    if link is None:
        return None
    served = f", served on {link.served}" if link.served is not None else ""
    return f"Ensembl {link.species}: {link.outcome} (module on {link.genome_build}{served})"


@app.command("enrich")
def enrich_(  # `enrich` command; function name avoids shadowing the imported enrich()
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(False, "--strict/--best-effort", help="Fail unless every variant resolves."),
    offline: bool = typer.Option(False, "--offline", help="Cache-only: never touch the network."),
    sequence_uri: SequenceURI = None,
    pgs_file: Path | None = typer.Option(
        None,
        "--pgs-file",
        exists=True,
        help="Harmonized <id>_hmPOS_<build>.txt.gz or a directory of these files.",
    ),
    max_score_terms: int | None = typer.Option(
        None, "--max-score-terms", min=0, help="Refuse larger Catalog scores in full (terms per score)."
    ),
    ensembl_cache: Path | None = typer.Option(
        None, "--ensembl-cache", help="Explicit Ensembl cache dir/.duckdb."
    ),
    clinvar_cache: Path | None = typer.Option(None, "--clinvar-cache", help="Explicit ClinVar snapshot dir."),
    clinvar_gkm_cache: Path | None = typer.Option(
        None,
        "--clinvar-gkm-cache",
        help=(
            "Built ClinVar-GKM snapshot dir — a second witness for where each placed rsID sits (RM267). "
            "Omit it and $JUST_DNA_CLINVAR_GKM_CACHE is read; never downloaded by this command."
        ),
    ),
    pubmind_cache: Path | None = typer.Option(
        None,
        "--pubmind-cache",
        help=(
            "Built PubMind snapshot dir (from `pubmind build`) — the second authority in the "
            "clinical-significance concordance check. Omit it and $JUST_DNA_PUBMIND_CACHE is read; "
            "with neither, PubMind's leg reads unchecked rather than agreement."
        ),
    ),
    dbsnp_history_cache: Path | None = typer.Option(
        None,
        "--dbsnp-history-cache",
        help="Use only this dbSNP history snapshot: the rsID check reads it for every rsID in both modes "
        "and records a withdrawal beside Ensembl's placement with a warning. Offline it also "
        "places Ensembl misses. "
        "Defaults to $JUST_DNA_DBSNP_HISTORY_CACHE or the lane under the cache base.",
    ),
    use_clinvar: bool = typer.Option(
        True, "--clinvar/--no-clinvar", help="Use the ClinVar link (after the Ensembl cache)."
    ),
    use_gnomad: bool = typer.Option(
        True, "--gnomad/--no-gnomad", help="Use the gnomAD link (last, after live Ensembl)."
    ),
    mint_vrs: bool = typer.Option(
        True, "--vrs/--no-vrs", help="Mint GA4GH VRS allele ids onto resolved rows."
    ),
    verify_ref: bool = typer.Option(
        True,
        "--verify-ref/--no-verify-ref",
        help="Check each authored ref against the reference sequence and report disagreements.",
    ),
    verify_clinsig: bool = typer.Option(
        True,
        "--verify-clinsig/--no-verify-clinsig",
        help="Check each authored clin_sig against the ClinVar snapshot's own (warns, never fails).",
    ),
    verify_rsids: bool = typer.Option(
        True,
        "--verify-rsids/--no-verify-rsids",
        help="Check each authored rsID against dbSNP for merges/withdrawals (online only).",
    ),
    verify_datasets: bool = typer.Option(
        True,
        "--verify-datasets/--no-verify-datasets",
        help="Check each release recorded in sources.csv against the one that source publishes now, "
        "and report the gap. One request per source, and the cheap question to put before "
        "--rederive: it tells you whether re-asking every subject is worth the run.",
    ),
    keep_par_twin: bool = typer.Option(
        False,
        "--keep-par-twin",
        help="Record both contigs of a pseudoautosomal locus. Default keeps only the X spelling, "
        "which is the one every annotation source uses and the only one a hard-masked GRCh38 "
        "analysis set can match.",
    ),
    rederive: bool = typer.Option(
        False,
        "--rederive",
        help="Re-ask every source about every subject, including the ones already recorded, and "
        "report which of them changed value. An ordinary run gap-fills and never re-asks, so a "
        "source that quietly revised an answer moves nothing you could notice.",
    ),
    rederive_subject: list[str] | None = typer.Option(
        None,
        "--rederive-subject",
        help="Re-derive this variant_key and carry the other recorded rows. Repeat for more subjects.",
    ),
    verify_written_only: bool = typer.Option(
        False, "--verify-written-only", help="Limit row verification to fresh resolution rows."
    ),
    keep_staging: bool = typer.Option(
        False,
        "--keep-staging",
        help="Leave the staged answers beside resolution.csv after a successful run. They are "
        "removed by default; a killed run leaves them either way, and the next run resumes "
        "from them.",
    ),
    use: str = typer.Option("unstated", "--use", help="Declared use of bound Catalog scores."),
    no_answer_store: NoAnswerStore = False,
) -> None:
    """Resolve a spec's variants into resolution.csv beside the spec. Exit 1 in strict mode if unresolved."""
    try:
        result = enrich(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            pgs_file=pgs_file,
            max_score_terms=max_score_terms,
            sequences=sequence_source(sequence_uri, offline),
            answer_store=False if no_answer_store else None,
            ensembl_cache=ensembl_cache,
            clinvar_cache=clinvar_cache,
            clinvar_gkm_cache=clinvar_gkm_cache,
            pubmind_cache=pubmind_cache,
            dbsnp_history_cache=dbsnp_history_cache,
            use_clinvar=use_clinvar,
            use_gnomad=use_gnomad,
            mint_vrs=mint_vrs,
            verify_ref=verify_ref,
            verify_clinsig=verify_clinsig,
            verify_rsids=verify_rsids,
            verify_datasets=verify_datasets,
            keep_par_twin=keep_par_twin,
            rederive=rederive,
            declared_use=_use(use),
            rederive_subjects=rederive_subject or None,
            verify_written_only=verify_written_only,
            keep_staging=keep_staging,
        )
    except SpeciesDeclarationError:
        raise  # The root group gives an unreadable declaration its own label.
    except EnrichmentError as exc:
        typer.secho(f"ENRICH FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    # A species decline leaves even an existing table untouched. Do not announce it as a write.
    if (species := _species_line(result)) is not None:
        typer.echo(species)
    if _left_unchanged(result):
        typer.echo(_decline_line(len(result.unresolved)))
    else:
        # The path the pass actually wrote, not `spec_dir / <name>` (RM99) — a module keeping its
        # sidecars under `derived/` is written there, and a guess sends the author to a file that
        # did not change.
        typer.secho(
            f"enriched: {sidecar_path(spec_dir, 'resolution.csv', error=EnrichmentError)}",
            fg=typer.colors.GREEN,
        )
    typer.echo(
        f"rows: {len(result.rows)}  fully_resolved: {result.fully_resolved}"
        f"{_fully_resolved_reason(result)}  sources: {result.sources}"
    )
    if result.catalog_scores:
        summaries = [
            f"{score} {r.outcome} {r.count_line}"
            for score, r in result.catalog_scores.items()
            if r.missing_other_alleles is not None
        ]
        if summaries:
            typer.echo(f"Term counts for {len(summaries)} Catalog score(s): {examples(summaries)}")
    if result.hla_assignment and result.hla_assignment.assigned_summary:
        typer.echo(result.hla_assignment.assigned_summary)
    for line in answer_usage_lines(result.answer_usage):
        typer.echo(line)
    if result.unresolved:
        # Keep the count and opening parenthesis together in the registered output template.
        unresolved = "  unresolved: %s (%s)"
        typer.secho(
            unresolved % (len(result.unresolved), examples(result.unresolved)),
            fg=typer.colors.YELLOW,
            err=True,
        )
    if result.par_twins_dropped:
        # Cyan, not yellow: this is not a finding about the module. It is the table being half the size
        # an author might expect, said out loud so the selection is never silent.
        typer.secho(
            f"  pseudoautosomal: kept the X spelling of {len(result.par_twins_dropped)} locus/loci; "
            f"left out "
            + ", ".join(f"{r} {c}:{p}" for r, c, p in result.par_twins_dropped)
            + " (--keep-par-twin records both)",
            fg=typer.colors.CYAN,
        )
    # Grouped by cause, not one line per row: a systematic mistake (every coordinate shifted one base)
    # produces a finding per variant, and thousands of them hide both the shared cause and every other
    # thing the run reported. Red rather than yellow even in best_effort — this is authored data
    # contradicting the genome, a different and worse thing than a variant the chain could not find.
    for line in summarize_ref_mismatches(result.ref_mismatches):
        typer.secho(f"  ref mismatch: {line}", fg=typer.colors.RED, err=True)
    # Why the ref disagrees, when GRCh37 explains it (RM48). Printed right under the mismatch it
    # diagnoses, because a wrong build is a different remedy from a wrong cell: one row is edited, a
    # whole module is re-authored from rs-numbers.
    for line in summarize_build_diagnoses(result.build_diagnoses):
        typer.secho(f"  old-assembly coordinate: {line}", fg=typer.colors.RED, err=True)
    if result.ref_check is not None:
        check = result.ref_check
        if check.not_checked == "offline":
            typer.echo("  reference-allele check not run: --offline with no local FASTA")
        elif "fasta" in check.source.split("+"):
            # Online, a local FASTA hands the contigs it does not bind to seqrepo, and the source says so (RM504).
            against = (
                "local FASTA"
                if check.source == "fasta"
                else "local FASTA, and seqrepo for the contigs it does not bind"
            )
            if check.not_checked:
                typer.echo(f"  reference-allele check with local FASTA not run: {check.not_checked}")
            else:
                typer.echo(f"  reference-allele check: compared {check.subjects} row(s) against {against}")
            for reason in check.unread_reasons:
                typer.echo(f"  {reason}")
        else:
            for reason in check.unread_reasons:
                typer.echo(f"  {reason}")
    if result.build_not_diagnosed == "skipped_offline":
        typer.echo("  wrong-build diagnosis not run: --offline (requires the GRCh37 service)")
    for stale in result.stale_rsids:
        typer.secho(f"  stale rsid: {stale}", fg=typer.colors.YELLOW, err=True)
    for conflict in result.clin_sig_conflicts:
        # Yellow, not red, and in every mode: this is a disagreement between two opinions, not a row
        # contradicting a fact. An opposed call still deserves the author's attention.
        label = "clin_sig conflict" if conflict.opposed else "clin_sig differs"
        typer.secho(f"  {label}: {conflict}", fg=typer.colors.YELLOW, err=True)
    # Say when the check did not run. Silence here reads as "checked, all clear" — which is the one
    # thing it must never mean (S4). `not_requested` is the author's own `--no-verify-clinsig` and
    # needs no echo back.
    if result.clin_sig_not_checked and result.clin_sig_not_checked != "not_requested":
        reason = {
            "no_snapshot": "no ClinVar snapshot this run",
            "unusable_snapshot": (
                f"ClinVar snapshot inspection failed: {result.clinvar_inspection_error}"
                if result.clinvar_inspection_error is not None
                else "the ClinVar snapshot is present but not queryable"
            ),
        }.get(result.clin_sig_not_checked, result.clin_sig_not_checked)
        typer.secho(f"  clin_sig cross-check not run: {reason}", fg=typer.colors.CYAN)
    # One aggregated line, never one per row: on a drafted panel this is thousands of comparisons and
    # what the author has to know is the split. The conflicts themselves printed above, individually,
    # because those are the rows that need answering.
    if result.clin_sig_comparison is not None:
        typer.secho(f"  clin_sig: {result.clin_sig_comparison}", fg=typer.colors.CYAN)
    if rederive_subject:
        typer.echo(f"  compared recorded subjects: {', '.join(result.reasked or ()) or 'none'}")
    for drift in result.rederived or ():
        typer.secho(f"  re-derived: {drift}", fg=typer.colors.YELLOW, err=True)
    # RM85. One line per superseded release rather than an aggregate: `sources.csv` carries one row
    # per (source, layer), so this is a handful of lines on the largest module — the collapse rule is
    # for the per-variant passes, where a systematic mistake produces thousands. Yellow, because an
    # author has something to do about it; the legs nobody could ask are cyan, since that is not a
    # finding about the module, and they are aggregated by reason because a reason repeats.
    if result.dataset_currency is not None:
        for superseded in result.dataset_currency.behind:
            typer.secho(f"  dataset moved on: {superseded}", fg=typer.colors.YELLOW, err=True)
        for line in unchecked_sentences(result.dataset_currency):
            typer.secho(f"  dataset currency: {line}", fg=typer.colors.CYAN)
        # Silence would read as "checked, all clear" (S4). `not_requested` is the author's own
        # `--no-verify-datasets` and needs no echo back.
        if (
            result.dataset_currency.not_checked is not None
            and result.dataset_currency.not_checked != "nothing_to_check"
        ):
            typer.secho(
                f"  dataset currency not checked: {result.dataset_currency.not_checked} — no source "
                f"was asked which release it publishes, so every recorded dataset is unchecked "
                f"rather than current",
                fg=typer.colors.CYAN,
            )


@app.command("frequencies")
def frequencies_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail unless every resolved allele has a frequency."
    ),
    offline: bool = typer.Option(
        False, "--offline", help="No-op with a warning: gnomAD frequency has no offline snapshot."
    ),
    max_frequency_terms: int | None = typer.Option(
        None, "--max-frequency-terms", min=0, help="Limit uncovered model terms needing gnomAD requests."
    ),
    populations: str | None = typer.Option(
        None,
        "--populations",
        help="Comma-separated ancestry groups to keep (e.g. 'global' for one row per allele). Default: all.",
    ),
    dataset: str | None = typer.Option(
        None, "--dataset", help="Override the dataset label recorded on each row."
    ),
) -> None:
    """Fill frequencies.csv from the coordinates already in resolution.csv (pass 2, online only)."""
    from just_dna_enricher.gnomad import FREQUENCY_DATASET_LABEL

    groups = [p.strip() for p in populations.split(",") if p.strip()] if populations else None
    try:
        result = enrich_frequencies(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            populations=groups,
            max_frequency_terms=max_frequency_terms,
            dataset=dataset or FREQUENCY_DATASET_LABEL,
        )
    except FrequencyEnrichmentError as exc:
        typer.secho(f"FREQUENCIES FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho("skipped: --offline (gnomAD frequency has no offline snapshot)", fg=typer.colors.YELLOW)
        return
    # The path the pass actually wrote, not `spec_dir / <name>` (RM99) — a module keeping its
    # sidecars under `derived/` is written there, and a guess sends the author to a file that
    # did not change.
    typer.secho(
        f"frequencies: {sidecar_path(spec_dir, 'frequencies.csv', error=FrequencyEnrichmentError)}",
        fg=typer.colors.GREEN,
    )
    typer.echo(f"rows: {len(result.rows)}  alleles covered: {len(result.covered)}  sources: {result.sources}")
    if result.missing:
        typer.secho(f"  no gnomAD frequency: {result.missing}", fg=typer.colors.YELLOW, err=True)


@app.command("gene-metrics")
def gene_metrics_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail unless every gene has constraint metrics."
    ),
    offline: bool = typer.Option(False, "--offline", help="Snapshot only: never touch the network."),
    constraint_cache: Path | None = typer.Option(
        None, "--constraint-cache", help="Explicit gnomAD constraint snapshot dir."
    ),
) -> None:
    """Fill gene_metrics.csv for the genes variants.csv mentions (pass 3, snapshot then live API).

    With no local snapshot the published one (gnomAD 4.1.2) is downloaded from HuggingFace first, exactly
    as `enrich` provisions the Ensembl and ClinVar snapshots — `--offline` is what turns that off, and then
    the pass is snapshot-only. Reaching the live API instead means numbers that name no release, labelled
    `gnomad_api_constraint`; provisioning is what keeps a plain install on a named release.
    """
    try:
        result = enrich_gene_metrics(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            constraint_cache=constraint_cache,
        )
    except GeneMetricsEnrichmentError as exc:
        typer.secho(f"GENE METRICS FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    # The path the pass actually wrote, not `spec_dir / <name>` (RM99) — a module keeping its
    # sidecars under `derived/` is written there, and a guess sends the author to a file that
    # did not change.
    typer.secho(
        f"gene metrics: {sidecar_path(spec_dir, 'gene_metrics.csv', error=GeneMetricsEnrichmentError)}",
        fg=typer.colors.GREEN,
    )
    typer.echo(f"rows: {len(result.rows)}  genes covered: {len(result.covered)}  sources: {result.sources}")
    absent = sorted(set(result.missing) - set(result.unconsulted))
    if absent:
        typer.secho(
            f"  no gnomAD constraint for {len(absent)} gene(s): {examples(absent)}",
            fg=typer.colors.YELLOW,
            err=True,
        )


@app.command("dosage")
def dosage_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail unless every gene is ClinGen-curated."
    ),
    offline: bool = typer.Option(
        False,
        "--offline",
        help="No-op with a warning: ClinGen's curation list is a live download with no snapshot.",
    ),
    url: str = typer.Option(DEFAULT_CLINGEN_URL, "--url", help="ClinGen gene-curation list URL."),
    use: str = typer.Option(
        "unstated",
        "--use",
        help=(
            "Declared use: unstated | non-commercial | commercial. ClinGen is CC0, so no declaration "
            "is refused here — it is recorded into sources.csv beside the rows it justifies."
        ),
    ),
) -> None:
    """Add ClinGen dosage-sensitivity rows to gene_metrics.csv (haploinsufficiency/triplosensitivity)."""
    try:
        result = enrich_dosage_sensitivity(
            spec_dir, mode=_mode(strict), declared_use=_use(use), offline=offline, url=url
        )
    except ClinGenError as exc:
        typer.secho(f"DOSAGE FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho(
            "skipped: --offline (ClinGen's curation list has no offline snapshot)",
            fg=typer.colors.YELLOW,
        )
        return
    # The path the pass actually wrote, not `spec_dir / <name>` (RM99) — a module keeping its
    # sidecars under `derived/` is written there, and a guess sends the author to a file that
    # did not change.
    typer.secho(
        f"dosage sensitivity: {sidecar_path(spec_dir, 'gene_metrics.csv', error=ClinGenError)}",
        fg=typer.colors.GREEN,
    )
    # `covered` is the genes this run gave a row: a gene already recorded at this export, or with
    # unchanged ratings since its newest ClinGen row (RM540), is in neither list. So "0" on a re-run
    # is not "ClinGen curates none of these".
    typer.echo(f"dataset: {result.dataset}  genes with a new row: {len(result.covered)}")
    if result.missing:
        # ClinGen curates a subset by design, so this is information rather than a problem.
        typer.secho(f"  not in the ClinGen curation list: {result.missing}", fg=typer.colors.YELLOW)


@app.command("strchive-validity")
def strchive_validity_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    offline: bool = typer.Option(False, "--offline", help="Read only the local STRchive snapshot."),
    rederive: bool = typer.Option(
        False, "--rederive", help="Refresh STRchive assertions for the module's genes."
    ),
) -> None:
    """Write STRchive's locus grades into gene_validity.csv for the genes the module names."""
    try:
        result = enrich_strchive_validity(spec_dir, offline=offline, rederive=rederive)
    except GeneValidityError as exc:
        typer.secho(f"STRchive validity failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"STRchive: {len(result.covered)} matched genes, {len(result.missing)} without a locus")
    if result.unmapped:
        typer.echo(f"Wordings this release does not model: {result.unmapped}", err=True)


@app.command("gene-validity")
def gene_validity_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    source: str = typer.Option(
        CLINGEN_VALIDITY_SOURCE,
        "--source",
        help="Which submitter to read: clingen (expert panels) or gencc (an aggregate of nineteen).",
    ),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail unless every gene carries a curated assertion."
    ),
    offline: bool = typer.Option(
        False,
        "--offline",
        help="No-op with a warning: neither ClinGen nor GenCC publishes an offline snapshot.",
    ),
    rederive: bool = typer.Option(
        False, "--rederive", help="Refresh only the selected source for the module's genes."
    ),
    url: str | None = typer.Option(None, "--url", help="Override the submitter's export URL."),
) -> None:
    """Fill gene_validity.csv with curated gene-disease assertions for the genes the module names.

    One row per (gene, disease, mode of inheritance, submitter) — the source's own grain. Mode of
    inheritance is in the key because 59 ClinGen (gene, disease) pairs carry two curations that differ
    only there, and `submitter` is in it because GenCC publishes the disagreement between submitters,
    which is the thing it exists to publish.
    """
    try:
        result = enrich_gene_validity(
            spec_dir, source=source, mode=_mode(strict), offline=offline, url=url, rederive=rederive
        )
    except GeneValidityError as exc:
        typer.secho(f"GENE VALIDITY FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho(
            "skipped: --offline (neither ClinGen nor GenCC publishes an offline snapshot)",
            fg=typer.colors.YELLOW,
        )
        return
    # The path the pass actually wrote, not `spec_dir / <name>` — a module keeping its sidecars under
    # `derived/` (RM49) is written there, and printing a guess sends the author to a file that is not
    # the one that changed.
    typer.secho(
        f"gene validity: {sidecar_path(spec_dir, 'gene_validity.csv', error=GeneValidityError)}",
        fg=typer.colors.GREEN,
    )
    typer.echo(f"dataset: {result.dataset}  rows: {len(result.rows)}  genes curated: {len(result.covered)}")
    if result.missing:
        # Both submitters curate a subset by design, so this is information rather than a problem.
        typer.secho(f"  no {source} assertion: {result.missing}", fg=typer.colors.YELLOW)
    if result.unmapped:
        typer.secho(
            f"  wordings this release does not model (kept verbatim in classification_raw): "
            f"{result.unmapped}",
            fg=typer.colors.YELLOW,
            err=True,
        )


@app.command("gwas-catalog-build")
def gwas_catalog_build_(
    release: str | None = typer.Option(
        None,
        "--release",
        help="Release to build (YYYY-MM-DD). Default: the newest release folder holding the experimental parquet.",
    ),
    source: Path | None = typer.Option(
        None,
        "--source",
        exists=True,
        file_okay=False,
        help="A local release folder (…/YYYY/MM/DD) holding the three inputs at their published paths.",
    ),
    out: Path = typer.Option(repro_out("gwas_catalog"), "--out", file_okay=False),
) -> None:
    """Build the gwas_catalog lane from one dated GWAS Catalog release, for `gwas --offline`."""
    try:
        label = gwas_catalog_build.build_snapshot(out, source=source, pin=release)
    except (gwas_catalog_build.GwasCatalogBuildError, OSError) as exc:
        typer.secho(f"GWAS Catalog build failed: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"{label} in {out}")


@app.command("gwas")
def gwas_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Severity ladder for findings; see the pass docstring."
    ),
    offline: bool = typer.Option(
        False,
        "--offline",
        help="Read only the local gwas_catalog lane (one dated release); skip, asking nobody, without one. "
        "Online the pass asks the live Catalog and never reads the lane.",
    ),
    use: str = typer.Option(
        "unstated",
        "--use",
        help="Declared use recorded on the licence row: unstated|non-commercial|commercial.",
    ),
    study_facts: bool = typer.Option(
        True,
        "--study-facts/--no-study-facts",
        help="Fetch each distinct study's ancestry, the one fact the Catalog's v2 API keeps behind a "
        "request: 1 request per study, measured at 190 requests in all for one real module. pmid, "
        "study accession and trait come with the association and are filled either way. Off drops "
        "ancestry PERMANENTLY for the rows it writes: the merge is keyed on association_id, so a later "
        "run with study facts on skips those rows rather than back-filling. Delete gwas_effects.csv to "
        "re-derive it.",
    ),
) -> None:
    """Fill gwas_effects.csv with the GWAS Catalog's published effect sizes for this module's rsIDs.

    One row per published association, not per variant — a well-studied variant carries dozens across
    different traits and papers. It does NOT fill `weight`: an authored weight is the author's model
    of the finding, and no tool writes one. The two sit side by side and a consumer picks.

    Reads `effect_unit` verbatim, including the Catalog's uninformative "unit", because a beta whose
    scale is unknown must not look like one whose scale is shared. An association the Catalog
    published without establishing which allele carries the effect keeps a null `effect_allele` and is
    counted in the manifest, never dropped.
    """
    try:
        result = enrich_gwas(
            spec_dir, mode=_mode(strict), offline=offline, declared_use=_use(use), study_facts=study_facts
        )
    except GwasError as exc:
        typer.secho(f"GWAS FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho(f"skipped: --offline ({result.skipped_reason})", fg=typer.colors.YELLOW)
        return
    unanswered = result.unanswered
    detail = f" ({examples(unanswered)})" if unanswered else ""
    # Both halves of the request budget, because the pass computed them and an operator spending
    # somebody else's rate limit is the person who needs the number.
    typer.secho(
        f"gwas: {len(result.rows)} row(s) for {len(result.covered)} variant(s), "
        f"{len(result.missing)} with no published association, {len(unanswered)} unanswered{detail}; "
        f"{result.requests_made} request(s), {result.requests_saved} saved by caching, "
        f"{result.p_value_underflows} p-value(s) below float64 range, "
        f"{result.unparsed_effects} effect string(s) withheld as unreadable, "
        f"{result.unusable} association(s) with no usable id",
        fg=typer.colors.GREEN,
    )
    if unanswered and not (result.covered or result.missing):
        return
    # The path the pass actually wrote, never `spec_dir / <name>` — a module keeping its sidecars
    # under `derived/` is written there, and a guess sends the author to the wrong file.
    typer.secho(
        f"gwas effects: {sidecar_path(spec_dir, 'gwas_effects.csv', error=GwasError)}",
        fg=typer.colors.GREEN,
    )


@app.command("gwas-summary-stats")
def gwas_summary_stats_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    study: list[str] = typer.Option(
        ..., "--study", help="A GWAS Catalog study accession (GCST…). Repeat it for several studies."
    ),
    strict: bool = typer.Option(
        False,
        "--strict/--best-effort",
        help="Refuse, writing nothing, when a study cannot be read or a matched line cannot be held.",
    ),
    offline: bool = typer.Option(
        False,
        "--offline",
        help="No-op with a warning: each study's file is read from the Catalog's FTP host.",
    ),
    use: str = typer.Option(
        "unstated",
        "--use",
        help="Declared use recorded on each study's licence row: unstated|non-commercial|commercial.",
    ),
    max_stream_mb: int = typer.Option(
        DEFAULT_MAX_STREAM_MB,
        "--max-stream-mb",
        min=1,
        help="Largest file read whole when a study has no index (MB of 1,000,000 bytes). A larger one is "
        "refused before its first byte.",
    ),
    run_seconds: float = typer.Option(
        DEFAULT_RUN_SECONDS, "--run-seconds", help="Seconds for all study reads together, including retries."
    ),
    study_seconds: float = typer.Option(
        DEFAULT_STUDY_SECONDS,
        "--study-seconds",
        help="Seconds for each study, including its record and file.",
    ),
) -> None:
    """Fill gwas_summary_stats.csv with each named study's harmonised tests of this module's variants.

    Null results included: a row says the study tested the variant, whatever it found. Matched by GRCh38
    position from resolution.csv and the unordered allele pair; the file's own effect and other allele
    are kept. A study with a tabix index is read by byte ranges, a few MB; one without is streamed and
    never kept. Each study's licence comes from its live study record.
    """
    try:
        result = enrich_gwas_summary_stats(
            spec_dir,
            study,
            mode=_mode(strict),
            offline=offline,
            declared_use=_use(use),
            max_stream_mb=max_stream_mb,
            run_seconds=run_seconds,
            study_seconds=study_seconds,
        )
    except SummaryStatsError as exc:
        typer.secho(f"GWAS SUMMARY STATISTICS FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho(
            "skipped: --offline (summary statistics have no offline snapshot)", fg=typer.colors.YELLOW
        )
        return
    read = [f"{s} ({how})" for s, how in sorted(result.read.items())]
    # Every variant asked of a study read ends in exactly one of these four, so their sum is the denominator.
    asked = sum(
        len(keys) for keys in (result.found, result.unreadable, result.other_alleles, result.not_in_study)
    )
    typer.secho(
        f"gwas-summary-stats: studies read: {examples(read) or 'none'} ({len(read)} total); "
        f"{len(result.found)} of {asked} variant test(s) found, "
        f"{len(result.rows)} row(s) in the table, {result.bytes_read / 1_000_000:.1f} MB read",
        fg=typer.colors.GREEN,
    )
    for label, keys in (
        ("not in the study (never 'no effect')", result.not_in_study),
        ("position present with other alleles only", result.other_alleles),
        ("unreadable, neither found nor absent", result.unreadable),
        ("not asked, resolved off GRCh38", result.off_build),
        ("not asked, no GRCh38 position and allele in resolution.csv", result.unplaced),
    ):
        if keys:
            typer.secho(f"  {label} ({len(keys)} total): {examples(keys)}", fg=typer.colors.YELLOW)
    by_reason: dict[str, list[str]] = {}
    for accession, why in sorted(result.unread.items()):
        reason = result.unread_reasons[accession]
        by_reason.setdefault(reason, []).append(f"{accession}: {why}")
    for reason, studies in sorted(by_reason.items()):
        typer.secho(
            f"  not read, so not asked: {reason} ({len(studies)} of {len(result.unread)} unread): "
            f"{examples(studies)}",
            fg=typer.colors.YELLOW,
            err=True,
        )
    if result.read:
        typer.secho(
            f"gwas summary statistics: {sidecar_path(spec_dir, SUMMARY_STATS_TABLE, error=SummaryStatsError)}",
            fg=typer.colors.GREEN,
        )


@app.command("assertions")
def assertions_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail unless every resolved allele has a ClinVar record."
    ),
    offline: bool = typer.Option(False, "--offline", help="Snapshot only: never touch the network."),
    sequence_uri: SequenceURI = None,
    clinvar_cache: Path | None = typer.Option(
        None, "--clinvar-cache", help="Explicit ClinVar snapshot directory."
    ),
) -> None:
    """Fill clinical_assertions.csv from the coordinates already in resolution.csv.

    Records what ClinVar says about each allele **and how much review sits behind it** — the star
    rating a compiled module previously discarded, so a one-star single submission and a practice
    guideline stopped being the same claim. Use --offline to avoid all network access. A local
    ClinVar snapshot supplies the calls and --sequence-uri can supply a FASTA for shifted indels.
    Without a reachable snapshot the pass is a no-op rather than a failure.

    It records; it does not adjudicate. Whether the module's own clin_sig agrees with ClinVar's is the
    `enrich` cross-check's question, and that one warns in both modes on purpose.
    """
    try:
        result = enrich_clinical_assertions(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            clinvar_cache=clinvar_cache,
            sequences=sequence_source(sequence_uri, offline),
        )
    except ClinicalAssertionError as exc:
        typer.secho(f"ASSERTIONS FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_no_snapshot:
        typer.secho(
            f"skipped: {result.snapshot_error}"
            if result.snapshot_error is not None
            else "skipped: no ClinVar snapshot reachable (provision one with "
            "`cache pull --only clinvar`, or build one with `clinvar build`)",
            fg=typer.colors.YELLOW,
        )
        return
    typer.secho(
        "clinical assertions: "
        f"{sidecar_path(spec_dir, 'clinical_assertions.csv', error=ClinicalAssertionError)}",
        fg=typer.colors.GREEN,
    )
    typer.echo(f"dataset: {result.dataset}  rows: {len(result.rows)}  alleles covered: {len(result.covered)}")
    if result.missing:
        typer.secho(f"  no ClinVar record: {result.missing}", fg=typer.colors.YELLOW)
    if result.off_build:
        typer.secho(
            f"  not on {ASSERTION_GENOME_BUILD}, so never queried: {result.off_build}",
            fg=typer.colors.YELLOW,
            err=True,
        )


@app.command("literature")
def literature_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail if a cited PMID does not resolve."
    ),
    offline: bool = typer.Option(
        False, "--offline", help="Skip fetching and compare quotes with stored titles."
    ),
    check_fulltext: bool = typer.Option(
        True,
        "--fulltext/--no-fulltext",
        help="Also match provenance quotes against fulltext, falling back to the abstract.",
    ),
    check_doi: bool = typer.Option(
        True,
        "--doi/--no-doi",
        help="Also confirm the authored DOI resolves in Crossref (covers preprints/books).",
    ),
    rederive: bool = typer.Option(
        False, "--rederive", help="Repeat pinned body and supplement quote searches."
    ),
    supplement_max_bytes: int = typer.Option(
        DEFAULT_SUPPLEMENT_MAX_BYTES,
        "--supplement-max-bytes",
        min=1,
        help="Maximum supplementary download in bytes per open-access article.",
    ),
    supplement_read_seconds: float = typer.Option(
        DEFAULT_SUPPLEMENT_READ_SECONDS,
        "--supplement-read-seconds",
        help="Positive seconds for parsing all supplements of one open-access article.",
    ),
) -> None:
    """Fill literature.csv from a module's citations (pass 4, online only).

    `studies.csv` is one citation site of several: a `pmid` on a binning row grounds the threshold it
    sits on, and one on a `pharm_variants.csv` row grounds that row's own drug and genotype claim. The
    pass reads every site, so a module citing only from those tables is enriched rather than refused.
    """
    try:
        result = enrich_literature(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            supplement_max_bytes=supplement_max_bytes,
            supplement_read_seconds=supplement_read_seconds,
            rederive=rederive,
            check_fulltext=check_fulltext,
            check_doi=check_doi,
        )
    except LiteratureEnrichmentError as exc:
        typer.secho(f"LITERATURE FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho("skipped: --offline (PubMed/Europe PMC have no offline snapshot)", fg=typer.colors.YELLOW)
        if result._override_note:
            typer.secho(result._override_note, fg=typer.colors.YELLOW)
        _report_quote_titles(result)
        return
    # The path the pass actually wrote, not `spec_dir / <name>` (RM99) — a module keeping its
    # sidecars under `derived/` is written there, and a guess sends the author to a file that
    # did not change.
    typer.secho(
        f"literature: {sidecar_path(spec_dir, 'literature.csv', error=LiteratureEnrichmentError)}",
        fg=typer.colors.GREEN,
    )
    # The citations the module makes, not the rows the sidecar holds: merge-not-clobber keeps a row
    # for a citation the author has since deleted, and counting it here would put a number in front
    # of the author that nothing else in the run agrees with.
    typer.echo(f"citations: {len(result.cited)}  {result.coverage}")
    typer.echo(
        f"quotes: {result.quotes_found}/{result.quotes_authored} found, {result.quotes_unchecked} not checked"
    )
    if result.quotes_unexamined:
        # Split out rather than left inside "not checked": an article whose text could not be read
        # and a quote nobody went looking for have different remedies, and only this one is the
        # author's to clear. Calling it "not checkable" was false for an open-access article whose
        # fulltext the previous run read.
        if result._missing_pins():
            message = (
                f"  {result.quotes_unexamined} authored quote(s) remain unexamined because there was "
                f"no matching literature row for the current locators — re-run the pass online"
            )
        else:
            message = (
                f"  {result.quotes_unexamined} authored quote(s) remain unexamined: literature.csv "
                f"pins their citation at another quote count or without a matching locator digest — re-run the pass online to re-derive it"
            )
        typer.secho(message, fg=typer.colors.YELLOW)
    # The citations by DOI alone (RM349), each with the work Crossref names for it (existence is not
    # identity: the title is what says this is the paper meant) and how its quote check ended.
    if result.quotes_without_pmid:
        doi_found = sum(c.quotes_found or 0 for c in result.doi_citations)
        doi_unsettled = result.quotes_without_pmid - sum(c.quotes_checked() for c in result.doi_citations)
        typer.echo(
            f"quotes on pmid NONE rows: {doi_found}/{result.quotes_without_pmid} found, "
            f"{doi_unsettled} not checked"
        )
    # Bounded, as `verification.examples` bounds the record's detail: a module drafted from a preprint
    # server can cite hundreds, and an unbounded list buries the red lines below it.
    for cited in result.doi_citations[:_DOI_LINES]:
        typer.echo(f"  NONE doi {cited.doi}: {_doi_citation_line(cited)}")
    if len(result.doi_citations) > _DOI_LINES:
        typer.echo(f"  … and {len(result.doi_citations) - _DOI_LINES} more DOI-only citation(s)")
    if result.missing:
        # Red: a citation that does not resolve is a defect in the module, not a coverage gap.
        typer.secho(f"  PubMed has no record of: {result.missing}", fg=typer.colors.RED, err=True)
    if result.doi_missing:
        typer.secho(f"  Crossref has no record of: {result.doi_missing}", fg=typer.colors.RED, err=True)
    for conflict in result.doi_conflicts:
        typer.secho(f"  doi conflict: {conflict}", fg=typer.colors.RED, err=True)
    # Printed for the same reason and in the same place: a cross-check that only ever speaks under
    # `--strict` is invisible in the mode almost every author runs, and the two identifiers naming
    # different articles is exactly the case the schema's PMC guard cannot see (RM50).
    for pmcid_conflict in result.pmcid_conflicts:
        typer.secho(f"  pmcid conflict: {pmcid_conflict}", fg=typer.colors.RED, err=True)
    # Off the tally, which knows which citations the module quotes *now*: the sidecar keeps a row for
    # a citation the author has since dropped, and its pinned `quotes_authored` would have gone on
    # naming publisher text this module no longer carries.
    noncommercial = result.noncommercial_quoted
    if noncommercial:
        # Yellow, not red, and never a non-zero exit: quoting for comment or research is often fine,
        # and the format is not the tier that adjudicates copyright (the `clin_sig` precedent).
        typer.secho(
            f"  quoted under a non-commercial licence: {noncommercial} — the passage is publisher "
            f"text in this module's annotation layer",
            fg=typer.colors.YELLOW,
        )
    _report_quote_titles(result)


def _report_quote_titles(result: LiteratureResult) -> None:
    # Yellow and never an exit code: whether a title is an acceptable locator for the
    # claim is the author's decision. Titles normally appear in the fulltext, so a hit
    # establishes nothing about the claim (S54), even beside a genuine passage (RM810).
    counts = result.title_comparison
    if counts.subjects:
        parts = [f"{len(counts.subjects)} citation(s) affected: {examples(sorted(counts.subjects))}"]
        if counts.whole or counts.partial:
            parts.append(
                f"{counts.whole} of {counts.compared} compared study rows quote the article title, "
                f"{counts.partial} quote words from it. A match alone proves nothing about the claim."
            )
            if counts.whole:
                parts.append("Replace it with the passage the claim rests on.")
        if counts.unknown:
            parts.append(
                f"title unknown for {counts.unknown} row(s) — run the pass online to retrieve the title."
            )
        if counts.regex_only:
            parts.append(f"{counts.regex_only} regex-only row(s) unjudged")
        typer.secho("  " + " ".join(parts), fg=typer.colors.YELLOW)


@app.command("pgx")
def pgx_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="Fail on an allele-function discrepancy."
    ),
    offline: bool = typer.Option(
        False,
        "--offline",
        help="Snapshots only: never reach PharmVar or CPIC live.",
    ),
    use: str = typer.Option(
        "unstated",
        "--use",
        help=(
            "Declared use: unstated | non-commercial | commercial. Sources that forbid sale are "
            "SKIPPED when unstated and REFUSED when commercial."
        ),
    ),
    use_pharmvar: bool = typer.Option(
        True, "--pharmvar/--no-pharmvar", help="Consult PharmVar (needs PHARMVAR_API_KEY)."
    ),
    use_cpic: bool = typer.Option(True, "--cpic/--no-cpic", help="Consult CPIC (open, no key)."),
    cpic_cache: Path | None = typer.Option(None, "--cpic-cache", help="Explicit CPIC snapshot dir."),
    pharmvar_cache: Path | None = typer.Option(
        None, "--pharmvar-cache", help="Explicit PharmVar snapshot dir."
    ),
) -> None:
    """Cross-check star-allele tables against PharmVar/CPIC and record terms into sources.csv.

    Snapshot first, live second (RM38). A built snapshot serves the check without egress and without
    spending a shared per-IP budget; `--offline` says snapshot-only, and a leg with neither is skipped
    with a reason rather than silently passing.
    """
    try:
        result = enrich_pgx(
            spec_dir,
            mode=_mode(strict),
            offline=offline,
            declared_use=_use(use),
            use_pharmvar=use_pharmvar,
            use_cpic=use_cpic,
            cpic_cache=cpic_cache,
            pharmvar_cache=pharmvar_cache,
        )
    except LicenseRefusal as exc:
        typer.secho(f"REFUSED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    except PgxEnrichmentError as exc:
        typer.secho(f"PGX FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.rows:
        # The file the pass actually wrote, not a guessed name — the module may carry either spelling.
        typer.secho(f"sources: {sources_path(spec_dir, error=PgxEnrichmentError)}", fg=typer.colors.GREEN)
    typer.echo(f"sources recorded: {len(result.rows)}  declared use: {result.declared_use}")
    if result.recorded_use:
        typer.echo(
            "  declared in the licence table by an earlier run: "
            + ", ".join(f"{s}={u}" for s, u in sorted(result.recorded_use.items()))
        )
    if result.routes:
        typer.echo("  routes: " + ", ".join(f"{s}={r}" for s, r in sorted(result.routes.items())))
    for reason in result.skipped_offline:
        typer.secho(f"  {reason}", fg=typer.colors.YELLOW, err=True)
    for reason in result.skipped:
        typer.secho(f"  skipped: {reason}", fg=typer.colors.YELLOW, err=True)
    for warning in result.warnings:
        typer.secho(f"  {warning}", fg=typer.colors.YELLOW, err=True)
    # Warns in BOTH modes on purpose: a function grade is a clinical claim, and refusing a module whose
    # author grades differently from CPIC would make the format arbitrate a clinical dispute (RM580).
    for conflict in result.conflicts:
        typer.secho(f"  allele-function difference: {conflict}", fg=typer.colors.YELLOW, err=True)


#: How many DOI-only citations the `literature` report lists one per line (RM349).
_DOI_LINES = 10


@app.command("ld-pairs")
def ld_pairs_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    offline: bool = typer.Option(
        False, "--offline", help="Ask nothing and write nothing: there is no LD snapshot (online only)."
    ),
) -> None:
    """Fill ld_pairs.csv: r² between each study's proxy_rsid and its lead, in the study's own ancestry.

    Asks Ensembl REST's pairwise LD in the 1000 Genomes phase 3 superpopulation the study names. A study
    naming several superpopulations, or none, gets its row with r² withheld and the reason; an empty
    answer is withheld too (below the reference's floor, or not in LD), never written as r² = 0.
    """
    try:
        result = enrich_ld_pairs(spec_dir, offline=offline)
    except LdUnavailable as exc:
        typer.secho(f"LD PAIRS UNREACHABLE: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    except LdError as exc:
        typer.secho(f"LD PAIRS FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if result.skipped_offline:
        typer.secho(
            f"skipped: --offline (no LD snapshot); {len(result.unasked)} pair(s) not asked",
            fg=typer.colors.YELLOW,
        )
        return
    typer.secho(f"ld pairs: {sidecar_path(spec_dir, LD_PAIRS_CSV, error=LdError)}", fg=typer.colors.GREEN)
    statuses: dict[str, int] = {}
    for row in result.written:
        statuses[row.status] = statuses.get(row.status, 0) + 1
    typer.echo(
        f"rows: {len(result.rows)}  written this run: {len(result.written)}  requests: {result.requests}  "
        f"release: {result.dataset or '-'}"
    )
    for line in answer_usage_lines(result.answer_usage):
        typer.echo(line)
    for status in sorted(statuses):
        typer.echo(f"  {status}: {statuses[status]}")


def _doi_citation_line(cited: DoiCitation) -> str:
    """One line per DOI-only citation: what Crossref said, then what the text settled (RM349)."""
    if not cited.crossref_asked:
        parts = ["not looked up (--no-doi)"]
    elif cited.exists is None:
        parts = ["Crossref did not answer"]
    elif cited.exists is False:
        parts = ["no registration agency knows this DOI"]
    elif cited.title:
        parts = [f"names {cited.title!r}"]
    else:
        parts = [f"resolves ({cited.agency or 'no agency'}) with no title in hand"]
    if cited.fulltext_status is not None:
        parts.append(
            f"quotes {cited.quotes_found or 0}/{cited.quotes_authored} found, text {cited.fulltext_status}"
            + (f" (searched: {cited.quote_source})" if cited.quote_source else "")
        )
    return "; ".join(parts)
