"""`draft-gwas`: start a module from a gene or a trait, from the GWAS Catalog lane (RM608)."""

from pathlib import Path

import typer
from just_dna_compiler.draft import DraftError
from just_dna_format.vocab import VALID_DECLARED_USE

from just_dna_enricher.cli._shared import _mode, _use, app
from just_dna_enricher.gwas_draft import DEFAULT_MAX_VARIANTS, GwasDraftError, draft_from_gwas
from just_dna_enricher.licensing import sidecar_path


@app.command("draft-gwas")
def draft_gwas_(
    spec_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Module spec directory"),
    gene: str | None = typer.Option(None, "--gene", help="Draft the variants inside this gene."),
    trait: str | None = typer.Option(
        None, "--trait", help="Draft the variants of associations naming this exact ontology id."
    ),
    include_flank: bool = typer.Option(
        False,
        "--include-flank",
        help="With --gene, also draft variants between genes whose closest gene is this one. "
        "The notes name the closest gene and the flank stubs leave gene empty.",
    ),
    max_p: float | None = typer.Option(
        None, "--max-p", help="Count only associations at or below this p-value. No default."
    ),
    max_variants: int = typer.Option(
        DEFAULT_MAX_VARIANTS,
        "--max-variants",
        help="Refuse, writing nothing, when the run would add more stubs than this.",
    ),
    lane: Path | None = typer.Option(
        None,
        "--lane",
        exists=True,
        file_okay=False,
        help="GWAS Catalog lane directory. Omit it and $JUST_DNA_GWAS_CATALOG_CACHE (or the shared "
        "cache base) is used.",
    ),
    strict: bool = typer.Option(
        False, "--strict/--best-effort", help="The gwas pass's severity ladder; see that pass."
    ),
    use: str = typer.Option(
        "unstated",
        "--use",
        help=f"Declared use: one of {sorted(VALID_DECLARED_USE)}.",
    ),
    dry_run: bool = typer.Option(False, "--dry-run", help="Report what would be added; write nothing."),
) -> None:
    """Draft variants.csv stubs for a gene or a trait from the GWAS Catalog lane, then run the gwas pass.

    Stubs carry `rsid` and optional `gene`. `genotype`, `state` and `conclusion` hold the placeholder, so
    the module cannot compile until a person writes them. An association says an allele goes with a
    trait, never what a genotype means for a person. The gwas pass then records every association of
    each drafted rsID in gwas_effects.csv. Haplotype and interaction associations, and associations
    with no rsID link, draft nothing and are counted.
    """
    try:
        result = draft_from_gwas(
            spec_dir,
            gene=gene,
            trait=trait,
            include_flank=include_flank,
            max_p=max_p,
            max_variants=max_variants,
            reference=lane,
            declared_use=_use(use),
            mode=_mode(strict),
            dry_run=dry_run,
        )
    except (GwasDraftError, DraftError) as exc:
        typer.secho(f"DRAFT FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    for note in result.notes:
        typer.secho(f"  {note}", fg=typer.colors.YELLOW, err=True)
    label = f" ({result.dataset})" if result.dataset else ""
    verb = "would add" if dry_run else "added"
    typer.secho(
        f"{verb} {result.added} stub(s), {result.already_present} already in variants.csv, from "
        f"{result.associations} association(s){label}",
        fg=typer.colors.GREEN,
    )
    if result.effects is not None:
        typer.secho(
            f"gwas: {len(result.effects.rows)} row(s) for {len(result.effects.covered)} variant(s), "
            f"{len(result.effects.missing)} with no association: "
            f"{sidecar_path(spec_dir, 'gwas_effects.csv', error=GwasDraftError)}",
            fg=typer.colors.GREEN,
        )
    if result.effects_error is not None:
        raise typer.Exit(code=1)
