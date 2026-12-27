"""What every command module shares: the root `app`, the mode/`--use` spellings, and the two helpers
more than one command group calls (RM260 split this out of the former single-file `cli.py`).
"""

from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer
from just_dna_compiler.draft import DraftError
from just_dna_format.manifest import VerificationRecord
from just_dna_format.vocab import VALID_DECLARED_USE, match_vocab
from typer.core import TyperGroup

from just_dna_enricher.answer_store import answer_run
from just_dna_enricher.enrich import EnrichmentError
from just_dna_enricher.fasta import FastaConfigurationError
from just_dna_enricher.pass_species import SpeciesDeclarationError, SpeciesMismatch
from just_dna_enricher.sequences import SequenceProxy
from just_dna_enricher.verification import record_verification

if TYPE_CHECKING:
    from typer import _click


class _EnricherGroup(TyperGroup):
    """Translate input refusals at the root, including commands on nested apps."""

    def invoke(self, ctx: "_click.Context") -> object:
        try:
            return super().invoke(ctx)
        except SpeciesDeclarationError as exc:
            typer.secho(f"UNREADABLE: {exc}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc
        except SpeciesMismatch as exc:
            advice = f" {exc.advice}" if exc.advice else ""
            typer.secho(f"REFUSED: {exc}{advice}", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1) from exc


app = typer.Typer(
    cls=_EnricherGroup,
    add_completion=False,
    help="Fill the source-independent resolution table (cache + live Ensembl) the compiler consumes.",
    no_args_is_help=True,
)


#: Shared CLI option for choosing the reference sequence used for allele placement.
SequenceURI = Annotated[
    str | None,
    typer.Option(
        "--sequence-uri",
        help=(
            "Reference sequence URI. fasta+file:///abs/path.fa reads an indexed GRCh38 FASTA, including offline; "
            "online, a contig it does not bind is read from seqrepo."
        ),
    ),
]


def sequence_source(uri: str | None, offline: bool) -> SequenceProxy | None:
    """Build the proxy for an explicit URI, checking a local FASTA up front. An omitted URI returns None."""
    if uri is None:
        return None
    sequences = SequenceProxy(uri=uri, offline=offline)
    if sequences.local_fasta:
        try:
            sequences.proxy()
        except FastaConfigurationError as exc:
            raise typer.BadParameter(str(exc), param_hint="--sequence-uri") from exc
    return sequences


#: CLI flag that bypasses the host's live answer store for one invocation.
NoAnswerStore = Annotated[
    bool, typer.Option("--no-answer-store", help="Bypass the host's live answer store.")
]


@app.callback()
def answer_store_option(ctx: typer.Context, no_answer_store: NoAnswerStore = False) -> None:
    """Scope the live clients to this invocation, including clients built by nested commands."""
    ctx.with_resource(answer_run(False if no_answer_store else None))


#: What a drafting command must catch beyond its own source's error, and **why it is a named tuple
#: rather than two more entries in two `except` clauses** (R2-2).
#:
#: Every provider that writes a coordinate asks `enrich.source_build_mismatch` before it writes (F1),
#: and that function raises `EnrichmentError` on a present-but-unreadable `module_spec.yaml` —
#: deliberately, because picking a build for a module whose declaration cannot be read is the
#: invention it exists to remove. Neither CLI caught it: `draft` caught `(CpicError, DraftError)` and
#: `draft-panel` caught `(ClinVarDraftError, DraftError)`, so a spec carrying only `name:` — an
#: ordinary mid-authoring state — turned `draft-panel --gene PALB2 --offline` into a rich traceback
#: where every other enricher command exits cleanly. The presentation regressed *because* the build
#: defect was fixed, which is the shape worth naming: a shared precondition added to three providers
#: owes the same addition to each of their handlers, and a tuple makes the fourth provider inherit it
#: instead of rediscovering it.
_DRAFT_PRECONDITION_ERRORS = (DraftError, EnrichmentError)


def _mode(strict: bool) -> str:
    return "strict" if strict else "best_effort"


def _publish_lane(
    snapshot_dir: Path,
    repo: str,
    dry_run: bool,
    commit_message: str | None,
    *,
    unlabelled_warning: str,
    payload: str | None = None,
) -> None:
    """Publish a built lane or report the outcome of rehearsing its upload."""
    from just_dna_enricher.upload import PublishRefused, _run_snapshot_publish

    def warn_unlabelled() -> None:
        typer.secho(unlabelled_warning, fg=typer.colors.YELLOW, err=True)

    try:
        plan = _run_snapshot_publish(
            snapshot_dir,
            repo,
            payload=payload,
            commit_message=commit_message,
            dry_run=dry_run,
            warn_unlabelled=warn_unlabelled,
        )
    except (PublishRefused, PermissionError, ImportError) as exc:
        if dry_run:
            typer.secho(f"WOULD BE REFUSED: {exc}", fg=typer.colors.RED, err=True)
            return
        typer.secho(f"PUBLISH FAILED: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    if dry_run:
        typer.echo(f"would upload {len(plan.files)} file(s) to {plan.repo_id}: {plan.files}")
    else:
        typer.secho(
            f"published: {snapshot_dir} → {plan.repo_id} ({len(plan.files)} files)", fg=typer.colors.GREEN
        )


def _use(value: str) -> str:
    """Normalize the `--use` spelling to the `VALID_DECLARED_USE` member.

    A three-state string rather than a `--commercial/--non-commercial` bool pair: a bool cannot
    express the default, and defaulting either way would have the tool assert a purpose on the
    user's behalf. `unstated` is the honest default.

    The separator normalization moved onto `vocab.match_vocab`, which every closed vocabulary now
    shares. This private copy was the whole reason `--use non-commercial` worked while the identical
    string in an authored cell was refused: the flag taught a spelling the file rejected. What stays
    here is the case-folding and the `--use`-specific message — the flag is the CLI's, the vocabulary
    is the schema's.
    """
    matched = match_vocab(value.strip().lower(), VALID_DECLARED_USE)
    if matched is None:
        raise typer.BadParameter(f"--use must be one of {sorted(VALID_DECLARED_USE)}, got: {value!r}")
    return matched


def _attest_on_the_way_out(records: list[VerificationRecord], spec_dir: Path) -> None:
    """Attest on the way out of a failed run, and report rather than raise if that fails too.

    Used by the two check commands' failure paths only. The command is already exiting 1 with the
    reason the source could not be read, and replacing that sentence with a layout or filesystem
    complaint would tell the author about the wrong problem. `vrs mint`'s "BUT NOT ATTESTED" message
    exists because *there* the run succeeded and only the record failed; here both went wrong and the
    first one is the one to say. `OSError` is caught beside the caller's own error because
    `record_verification` translates only a sidecar collision — a read-only spec directory reaches
    here as an `OSError` and would otherwise replace the message this exists to protect.
    """
    try:
        record_verification(records, spec_dir, error=EnrichmentError)
    except (EnrichmentError, OSError) as exc:
        typer.secho(f"  (not attested either: {exc})", fg=typer.colors.YELLOW, err=True)
