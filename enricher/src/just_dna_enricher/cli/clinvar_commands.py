"""ClinVar and its ClinVar-shaped sibling PubMind: the `clinvar` and `pubmind` groups (RM260 split this
out of the former single-file `cli.py`).
"""

from pathlib import Path

import typer

from just_dna_enricher.cli._shared import _use
from just_dna_enricher.clinvar_build import (
    DEFAULT_CITATIONS_URL,
    DEFAULT_VCV_XML_URL,
    VCV_XML_FILENAME,
    build_citations,
    download_var_citations,
    download_vcv_xml,
)
from just_dna_enricher.licensing import PUBMIND_TERMS, LicenseRefusal, check_declared_use
from just_dna_enricher.locations import CITATIONS_DIRNAME, RELEASE_FILENAME, repro_out
from just_dna_enricher.pass_species import SpeciesDeclarationError
from just_dna_enricher.pubmind_build import PubMindBuildError, download_pubmind_table
from just_dna_enricher.pubmind_build import build_snapshot as build_pubmind_snapshot
from just_dna_enricher.upload import DEFAULT_CLINVAR_REPO_ID

clinvar_app = typer.Typer(
    add_completion=False,
    help="Build and publish the ClinVar reference snapshot (publisher/dev surface).",
    no_args_is_help=True,
)


@clinvar_app.command("build")
def clinvar_build_(
    vcf: Path | None = typer.Option(
        None,
        "--vcf",
        exists=True,
        dir_okay=False,
        help="Local ClinVar VCF (.vcf.gz). Omit and pass --download to fetch from NCBI.",
    ),
    download: bool = typer.Option(
        False,
        "--download",
        help="Download the NCBI ClinVar GRCh38 VCF into --out first.",
    ),
    out: Path = typer.Option(
        repro_out("clinvar"),
        "--out",
        file_okay=False,
        help="Output snapshot directory (writes data/*.parquet + release.json).",
    ),
) -> None:
    """Convert a ClinVar VCF into the per-chromosome parquet snapshot the resolver reads."""
    from just_dna_enricher.clinvar_build import build_snapshot, download_clinvar_vcf

    if vcf is None and not download:
        typer.secho("Provide --vcf PATH or --download.", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    try:
        source_vcf = vcf if vcf is not None else download_clinvar_vcf(out / "clinvar.vcf.gz")
        result = build_snapshot(source_vcf, out)
    except (FileNotFoundError, ImportError) as exc:
        typer.secho(f"BUILD FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.secho(f"built: {result.out_dir}", fg=typer.colors.GREEN)
    typer.echo(
        f"records: {result.record_count}  chromosomes: {len(result.chromosomes)}  "
        f"clinvar_file_date: {result.clinvar_file_date}"
    )
    typer.secho(
        f"  skipped: non-ACGT {result.skipped_non_acgt}, too-long {result.skipped_too_long}, "
        f"off-target chrom {result.skipped_bad_chrom}",
        fg=typer.colors.YELLOW,
    )


@clinvar_app.command("publish")
def clinvar_publish_(
    snapshot_dir: Path = typer.Argument(
        ...,
        exists=True,
        file_okay=False,
        help="Built snapshot directory (data/*.parquet + release.json).",
    ),
    repo_id: str | None = typer.Option(
        None,
        "--repo",
        help=f"Target HF dataset (owner/name). Default: {DEFAULT_CLINVAR_REPO_ID}.",
    ),
    commit_message: str | None = typer.Option(None, "--message", "-m", help="Commit message."),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Show what would be uploaded. Reads the repo's file list; uploads nothing.",
    ),
) -> None:
    """Create-or-update the dataset repo and upload the built ClinVar snapshot (publisher/dev)."""
    from just_dna_enricher.upload import (
        PublishRefused,
        publish_reference_snapshot,
        rehearse_reference_snapshot,
    )

    # A rehearsal that skips the check the real thing refuses on is a different operation. This is the
    # one command that can reach the published ClinVar repo from a snapshot built without its citations
    # half, so the dry run reads the repo rather than promising a refused publish (RM368: every
    # snapshot dry run rehearses now, inside the real run's `try`).
    try:
        if dry_run:
            plan = rehearse_reference_snapshot(snapshot_dir, repo_id)
            typer.echo(f"Would upload to {plan.repo_id}:")
            for f in plan.files:
                typer.echo(f"  • {f}")
            return
        plan = publish_reference_snapshot(snapshot_dir, repo_id, commit_message=commit_message)
    except (PublishRefused, PermissionError, ImportError) as exc:
        typer.secho(
            f"{'WOULD BE REFUSED' if dry_run else 'PUBLISH FAILED'}: {exc}", fg=typer.colors.RED, err=True
        )
        raise typer.Exit(code=1) from exc
    typer.secho(
        f"published: {snapshot_dir} → {plan.repo_id} ({len(plan.files)} files)",
        fg=typer.colors.GREEN,
    )


pubmind_app = typer.Typer(
    add_completion=False,
    help=("Build the PubMind literature-derived snapshot. Operator-built and inject-only; never published."),
    no_args_is_help=True,
)


#: The refusal `pubmind publish` prints. Pinned by a test because a refusal's *reason* is the whole
#: value of a command that exists in order to say no (`@warning-text-is-api`).
PUBMIND_PUBLISH_REFUSAL = (
    "pubmind publish is refused by design. The ANNOVAR-distributed PubMind table is CC BY-NC-ND 4.0 "
    "(WGLab, in writing, 2026-09-28: https://github.com/WGLab/PubMind/issues/5). The snapshot "
    "decomposes and normalizes that table, which makes it adapted material, and NoDerivatives forbids "
    "sharing adapted material — so it is not a file we may pass on, as PharmVar's snapshot is not. "
    "Build your own with `pubmind build` and point at it with $JUST_DNA_PUBMIND_CACHE."
)


@pubmind_app.command("build")
def pubmind_build_(
    table: Path | None = typer.Option(
        None,
        "--table",
        exists=True,
        dir_okay=False,
        help="Local hg38_pubmind_db.txt.gz. Omit and pass --download to fetch it from ANNOVAR.",
    ),
    download: bool = typer.Option(
        False,
        "--download",
        help="Download the ANNOVAR-distributed PubMind table into --out first.",
    ),
    out: Path = typer.Option(
        repro_out("pubmind"),
        "--out",
        file_okay=False,
        help="Output snapshot directory (writes data/pubmind.parquet + release.json).",
    ),
    use: str = typer.Option(
        "unstated", "--use", help="Declared use: unstated | non-commercial | commercial."
    ),
) -> None:
    """Reduce the ANNOVAR-distributed PubMind table to the parquet snapshot the checks read.

    **`--use` is the declared-use gate, as on `clinpgx build` (RM320).** The table is CC BY-NC-ND 4.0,
    answered in writing by WGLab on 2026-09-28, so it forbids sale: `commercial` refuses, `unstated`
    skips and asks for a declaration, `non-commercial` proceeds. Until that answer the terms were
    unknown, the gate answered the same way for every declaration, and the command carried no flag.
    NoDerivatives is why the snapshot this writes may not be passed on — see `pubmind publish`.
    """
    if table is None and not download:
        typer.secho("Provide --table PATH or --download.", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    try:
        # The terms are accepted when the data is TAKEN, so the gate runs before the download.
        reason = check_declared_use(PUBMIND_TERMS, _use(use))
    except LicenseRefusal as exc:
        typer.secho(f"REFUSED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if reason is not None:
        typer.secho(f"SKIPPED: {reason}", fg=typer.colors.YELLOW, err=True)
        raise typer.Exit(code=1)
    fetched = None
    # `PubMindBuildError` covers the download too: it translates `httpx` into `PubMindUnavailable`, a
    # subclass, so this one arm catches a moved bulk URL as well as a malformed table. Without that,
    # ANNOVAR rotating the file — the rot the source's own lack of a cadence invites — printed a
    # traceback instead of this line.
    try:
        if table is None:
            fetched = download_pubmind_table(out / "hg38_pubmind_db.txt.gz")
            table = fetched.path
        result = build_pubmind_snapshot(
            table,
            out,
            source_url=fetched.url if fetched is not None else None,
            source_sha256=fetched.sha256 if fetched is not None else None,
            source_etag=fetched.etag if fetched is not None else None,
            source_last_modified=fetched.last_modified if fetched is not None else None,
        )
    except (FileNotFoundError, ImportError, PubMindBuildError) as exc:
        typer.secho(f"PUBMIND BUILD FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.secho(f"pubmind snapshot: {result.parquet_file}", fg=typer.colors.GREEN)
    typer.echo(
        f"kept: {result.record_count} of {result.input_rows} row(s)  "
        f"dataset: {result.dataset}  "
        + "  ".join(f"{name}: {count}" for name, count in sorted(result.derivations.items()))
    )
    typer.secho(
        "  dropped: " + ", ".join(f"{name} {count}" for name, count in result.dropped.items()),
        fg=typer.colors.YELLOW,
    )
    typer.secho(
        f"  {result.multi_pvid_keys} of {result.allele_keys} coordinate(s) carry several PVIDs "
        f"(worst {result.max_pvids_per_key}), and {result.contested_keys} of those disagree. Every "
        f"PVID is kept as its own row: choosing a winner would be an ordering nobody defined.",
        fg=typer.colors.YELLOW,
    )
    typer.secho(
        "  data terms unestablished: operator-built and inject-only, never published.",
        fg=typer.colors.YELLOW,
    )


@pubmind_app.command("publish")
def pubmind_publish_() -> None:
    """Refuse to publish the PubMind snapshot, and say why.

    The command exists in order to refuse. A missing one reads as an oversight somebody will helpfully
    add, and the reason belongs where a reader looks for it rather than only in a design document.
    """
    typer.secho(f"REFUSED: {PUBMIND_PUBLISH_REFUSAL}", fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


@clinvar_app.command("citations")
def clinvar_citations_(
    out: Path = typer.Option(..., "--out", file_okay=False, help="Existing ClinVar snapshot dir."),
    citations_txt: Path | None = typer.Option(
        None, "--citations", exists=True, dir_okay=False, help="Local var_citations.txt."
    ),
    download: bool = typer.Option(False, "--download", help="Fetch var_citations.txt first."),
    url: str = typer.Option(DEFAULT_CITATIONS_URL, "--url", help="Source for --download."),
    vcv_xml: Path | None = typer.Option(
        None, "--vcv-xml", exists=True, dir_okay=False, help="Local gzipped ClinVar VCV XML release."
    ),
    download_vcv_xml_: bool = typer.Option(False, "--download-vcv-xml", help="Fetch the VCV XML first."),
    vcv_xml_url: str = typer.Option(
        DEFAULT_VCV_XML_URL, "--vcv-xml-url", help="Source for --download-vcv-xml."
    ),
) -> None:
    """Add ClinVar's literature links to a snapshot: `citations/citations.parquet` (\\[dev], needs polars).

    Separate from `clinvar build` because ClinVar publishes citations separately from the VCF — which
    is precisely why a drafted gene panel could not compile without this: `studies.csv` is mandatory
    and the VCF carries no PMIDs. Written beside the snapshot, so an existing cache keeps its bytes.
    """
    if vcv_xml is not None and download_vcv_xml_:
        typer.secho("choose either --vcv-xml or --download-vcv-xml", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    if citations_txt is None and not download:
        typer.secho("give --citations, or --download", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)
    source_sha: str | None = None
    xml_sha: str | None = None
    try:
        if citations_txt is None:
            citations_txt, source_sha = download_var_citations(out / "var_citations.txt", url=url)
        if download_vcv_xml_:
            vcv_xml, xml_sha = download_vcv_xml(out / VCV_XML_FILENAME, url=vcv_xml_url)
        result = build_citations(
            citations_txt,
            out,
            source_url=url if source_sha is not None else None,
            source_sha256=source_sha,
            vcv_xml=vcv_xml,
            vcv_xml_url=vcv_xml_url if download_vcv_xml_ else None,
            vcv_xml_sha256=xml_sha,
        )
    except SpeciesDeclarationError:
        raise
    except (ImportError, RuntimeError, OSError) as exc:
        typer.secho(f"CITATIONS BUILD FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.secho(
        f"wrote {result.row_count} PubMed citation link(s) under {out / CITATIONS_DIRNAME}",
        fg=typer.colors.GREEN,
    )
    if vcv_xml is None:
        typer.secho(
            "The assertion-method column was not filled. Pass --vcv-xml PATH or --download-vcv-xml.",
            fg=typer.colors.YELLOW,
        )
    if result.release_updated:
        # ClinVar publishes citations on its own cadence, so a snapshot can carry two releases — the
        # block says which, and `clinvar publish` now ships the table with the data.
        typer.echo(f"  recorded the citations provenance in {out / RELEASE_FILENAME}")
    else:
        typer.secho(
            f"  could not record the citations provenance in {out / RELEASE_FILENAME} — the snapshot "
            f"will not say which citations release it carries",
            fg=typer.colors.YELLOW,
            err=True,
        )
