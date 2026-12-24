"""RM667. Species coverage belongs to the pass even when called without Typer."""

import ast
import builtins
import importlib
import inspect
import pkgutil
from collections.abc import Callable, Iterator
from functools import cache
from pathlib import Path

import just_dna_enricher.cli as cli
import pytest
from just_dna_compiler.compiler import SpecError, compile_module, reverse_module
from just_dna_enricher import locations, pass_species
from just_dna_enricher.civic_citations import read_module
from just_dna_enricher.cli import alphagenome_commands, app, pass_commands
from just_dna_enricher.cli._shared import _EnricherGroup
from just_dna_enricher.clingen import enrich_dosage_sensitivity, parse_curation_list
from just_dna_enricher.constraint_build import build_snapshot
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich, spec_genome_build
from just_dna_enricher.enrich.orchestration import _run_enrichment
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.licensing import sidecar_path, sources_path
from just_dna_enricher.literature import enrich_literature
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesDeclarationError, SpeciesMismatch
from just_dna_enricher.transaction import spec_lock
from just_dna_enricher.verification import DETAIL_LIMIT, examples, record_verification
from just_dna_format.layout import SOURCES_CSV, sidecar_spellings
from typer import Typer
from typer.testing import CliRunner

from enricher.tests.test_clingen import _CURATION_TSV, _YAML

_SLICE = Path(__file__).resolve().parents[2] / "assets" / "gnomad_v4.1_constraint_slice.tsv"


@pytest.fixture(scope="module")
def snapshot(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("constraint")
    build_snapshot(_SLICE, path)
    return path


def _spec(path: Path, species: int | None = 9615, gene: str = "IGF1") -> Path:
    declaration = "" if species is None else f"species: {species}\n"
    (path / "module_spec.yaml").write_text(_YAML.replace("GRCh38", "CanFam3.1") + declaration)
    (path / "variants.csv").write_text(f"rsid,genotype,state,conclusion,gene\nrs1,A/G,risk,x,{gene}\n")
    return path


def _files(spec: Path) -> dict[Path, bytes]:
    return {path.relative_to(spec): path.read_bytes() for path in spec.rglob("*") if path.is_file()}


@pytest.mark.parametrize("existing", [None, *sidecar_spellings(SOURCES_CSV)])
def test_gene_metrics_refuses_before_writing(tmp_path: Path, snapshot: Path, existing: str | None) -> None:
    spec = _spec(tmp_path)
    if existing is not None:
        (spec / existing).write_bytes(b"source,layer\r\n")
        (spec / "gene_metrics.csv").write_bytes(b"gene,dataset,source,status\r\n")
    before = _files(spec)
    result = CliRunner().invoke(
        app, ["gene-metrics", str(spec), "--offline", "--constraint-cache", str(snapshot)]
    )
    assert _files(spec) == before
    assert result.exit_code == 1
    assert "species 9615" in result.output
    assert "REFUSED: gene-metrics" in result.output
    assert "gnomAD" in result.output


@pytest.mark.parametrize("species", [None, 9606])
@pytest.mark.parametrize("gene", ["IGF1", "BRCA1"])
def test_stated_human_or_absent_keeps_snapshot_answers(
    tmp_path: Path, snapshot: Path, species: int | None, gene: str
) -> None:
    spec = _spec(tmp_path, species, gene)
    metrics = enrich_gene_metrics(spec, offline=True, constraint_cache=snapshot)
    recorded = {line.split("\t")[0] for line in _SLICE.read_text().splitlines()[1:]}
    assert {row.gene for row in metrics.rows if row.status == "resolved"} == {gene} & recorded
    assert {row.gene for row in metrics.rows} == {gene}
    dosage = enrich_dosage_sensitivity(spec, curation_text=_CURATION_TSV)
    ratings, _ = parse_curation_list(_CURATION_TSV)
    assert set(dosage.covered) == {gene} & ratings.keys()


def test_literature_runs_on_dog(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "studies.csv").write_text("rsid,pmid\nrs1,16199547\n")
    result = enrich_literature(spec, offline=True)
    assert not result.missing
    assert (spec / "verification.json").is_file()


@pytest.mark.parametrize("override", [None, "GRCh38"])
def test_enrich_declines_human_links(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, override: str | None
) -> None:
    spec = _spec(tmp_path)
    before = _files(spec)
    result = enrich(spec, offline=True, genome_build=override)
    assert "declined human links" in caplog.text
    assert "species 9615" in caplog.text
    assert all(source in caplog.text for source in ("Ensembl", "ClinVar", "gnomAD", "dbSNP"))
    assert not result.rows and not result.sources and not result.fully_resolved
    assert result.unresolved == ["rs1"]
    assert _files(spec) == before


def test_enrich_cli_never_claims_a_write(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    result = CliRunner().invoke(app, ["enrich", str(_spec(tmp_path)), "--offline"])
    assert result.exit_code == 0
    assert "enriched:" not in result.output
    assert "resolution unchanged. Unresolved subjects:" in result.output
    assert "fully_resolved: False" in result.output
    assert "unresolved: 1" in result.output and "rs1" in result.output
    assert (caplog.text + result.output).count("species 9615") == 1


def test_decline_caps_unresolved_subjects_in_the_report(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    fixture = Path(__file__).resolve().parents[2] / "reference_examples" / "hfe_hemochromatosis"
    (spec / "variants.csv").write_bytes((fixture / "variants.csv").read_bytes())
    unresolved = enrich(spec, offline=True).unresolved
    assert len(unresolved) > DETAIL_LIMIT
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline"])
    assert result.exit_code == 0
    assert f"unresolved: {len(unresolved)} ({examples(unresolved)})" in result.output
    assert unresolved[-1] not in result.output


@pytest.mark.parametrize("species", [9615, 9606, None])
def test_host_can_distinguish_a_decline_even_with_all_positions(tmp_path: Path, species: int | None) -> None:
    spec = _spec(tmp_path, species)
    if species == 9606:
        (spec / "module_spec.yaml").write_text(_YAML + "species: 9606\n")
    (spec / "variants.csv").write_text(
        "chrom,start,ref,alts,genotype,state,conclusion,gene\n1,123,A,G,A/G,risk,x,IGF1\n"
    )
    result = enrich(spec, offline=True, write=False)
    assert result.fully_resolved
    if species == 9615:
        assert result.declined is not None
        assert result.declined.pass_name == enrich.__name__
        assert result.declined.source == PASS_SPECIES[enrich.__name__].source
        assert result.declined.species == species
    else:
        assert result.declined is None


def test_cli_reports_the_runs_decision_even_if_the_spec_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _spec(tmp_path)
    declined = enrich(spec, offline=True)
    _spec(tmp_path, 9606)

    def completed_run(*args: object, **kwargs: object) -> EnrichmentResult:
        return declined

    monkeypatch.setattr(pass_commands, "enrich", completed_run)
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline"])
    assert result.exit_code == 0
    assert "resolution unchanged" in result.output and "enriched:" not in result.output


def test_root_does_not_translate_unrelated_compiler_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise SpecError("unrelated compiler error")

    monkeypatch.setattr(pass_commands, "enrich_gene_metrics", fail)
    result = CliRunner().invoke(app, ["gene-metrics", str(_spec(tmp_path)), "--offline"])
    assert isinstance(result.exception, SpecError)


def test_mixed_passes_name_their_legs() -> None:
    assert "HGNC, PGS Catalog and OLS4/EFO" in PASS_SPECIES["check_identifiers"].source
    assert "supplement and Ensembl strand check" in PASS_SPECIES["draft_model_terms"].source


# These shared CLI calls only handle local data, without consulting a biological source.
_LOCAL_IO = {
    sidecar_path,  # Locates a table by filename.
    sources_path,  # Locates the licence table.
    record_verification,  # Persists the caller's records.
    spec_genome_build,  # Reads the declared assembly.
    read_module,  # Reads authored variants and existing placements.
}


def _callee(expr: ast.expr, scope: dict[str, object]) -> object:
    if isinstance(expr, ast.Name):
        return scope.get(expr.id)
    if isinstance(expr, ast.Attribute):
        return getattr(_callee(expr.value, scope), expr.attr, None)
    return None


def _cli_scope(module_name: str, tree: ast.Module) -> dict[str, object]:
    """Resolve module globals (including aliases) and imports local to this CLI code."""
    scope = vars(builtins) | vars(importlib.import_module(module_name))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("just_dna_enricher"):
            module = importlib.import_module(node.module)
            for alias in node.names:
                scope[alias.asname or alias.name] = getattr(module, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("just_dna_enricher"):
                    root = alias.name.split(".")[0]
                    module = importlib.import_module(alias.name)
                    scope[alias.asname or root] = module if alias.asname else importlib.import_module(root)
    return scope


@cache
def _cli_calls(function: Callable[..., object]) -> set[Callable[..., object]]:
    tree = ast.parse(inspect.getsource(function))
    scope = _cli_scope(function.__module__, tree)
    return {
        target
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and inspect.isfunction(target := _callee(node.func, scope))
        and target.__module__.startswith("just_dna_enricher.")
    }


def _commands(group: Typer) -> Iterator[Callable[..., object]]:
    for command in group.registered_commands:
        assert command.callback is not None
        yield command.callback
    for child in group.registered_groups:
        assert child.typer_instance is not None
        yield from _commands(child.typer_instance)


@cache
def _called_passes() -> dict[str, Callable[..., object]]:
    """Follow CLI helpers to public passes. Only the callee's signature identifies a spec."""
    found: dict[str, Callable[..., object]] = {}
    local: set[Callable[..., object]] = set()
    for command in _commands(app):
        todo = [command]
        seen = set()
        calls = set()
        while todo:
            caller = todo.pop()
            if caller in seen:
                continue
            seen.add(caller)
            for target in _cli_calls(caller):
                if target.__module__.startswith(cli.__name__ + "."):
                    todo.append(target)
                elif (
                    not target.__name__.startswith("_")
                    and target is not pass_species.require_species
                    and {"spec", "spec_dir"} & inspect.signature(target).parameters.keys()
                ):
                    calls.add(target)
        local.update(calls & _LOCAL_IO)
        passes = calls - _LOCAL_IO
        # A command doing its own spec IO (vrs mint) has no pass behind it.
        if calls and not passes:
            passes.add(command)
        for function in passes:
            name = function.__name__
            assert found.setdefault(name, function) is function, f"two public passes share {name}"
    assert local == _LOCAL_IO
    return found


def test_every_cli_pass_declares_species() -> None:
    assert _called_passes().keys() == PASS_SPECIES.keys()


def _catches(clause: ast.expr | None, error: type[Exception], scope: dict[str, object]) -> bool:
    if clause is None:
        return True
    if isinstance(clause, ast.Tuple):
        return any(_catches(item, error, scope) for item in clause.elts)
    if isinstance(clause, ast.Starred):
        return _catches(clause.value, error, scope)
    # Both pgx_draft.ERRORS and *_DRAFT_PRECONDITION_ERRORS include a parent type.
    target = _callee(clause, scope)
    assert isinstance(target, (type, tuple)), ast.unparse(clause)
    return issubclass(error, target)


def test_cli_handlers_leave_species_errors_to_the_root() -> None:
    problems = []
    root, start = inspect.getsourcelines(_EnricherGroup.invoke)
    for name in [cli.__name__, *(m.name for m in pkgutil.walk_packages(cli.__path__, cli.__name__ + "."))]:
        tree = ast.parse(inspect.getsource(importlib.import_module(name)))
        scope = _cli_scope(name, tree)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Try, ast.TryStar)):
                continue
            for error in (SpeciesDeclarationError, SpeciesMismatch):
                for handler in node.handlers:
                    if not _catches(handler.type, error, scope):
                        continue
                    # Only the root group translates these two types. Python picks the first
                    # matching arm, even when a more specific handler follows it.
                    if name == _EnricherGroup.__module__ and start <= handler.lineno < start + len(root):
                        break
                    if not (
                        len(handler.body) == 1
                        and isinstance(handler.body[0], ast.Raise)
                        and handler.body[0].exc is None
                    ):
                        problems.append(f"{name}:{handler.lineno} catches {error.__name__}")
                    break
    assert not problems, f"{len(problems)} intercepted errors: {examples(problems)}"


@pytest.mark.parametrize(
    "name", [name for name, coverage in PASS_SPECIES.items() if coverage.taxa is not None]
)
def test_species_gate_is_the_first_pass_read(name: str) -> None:
    function = _called_passes()[name]
    # The command walk below also checks the public enrich wrapper up to this locked read.
    reader = _run_enrichment if function is enrich else function
    tree = ast.parse(inspect.getsource(reader))
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    body = definition.body[1:] if ast.get_docstring(definition) else definition.body
    if reader is _run_enrichment:
        # The decline starts unset and the mismatch is caught here to preserve the report.
        assert isinstance(body[0], ast.Assign) and isinstance(body[0].value, ast.Constant)
        assert isinstance(body[1], ast.Try)
        body = body[1].body
    first = body[0]
    assert isinstance(first, ast.Expr) and isinstance(first.value, ast.Call), ast.unparse(first)
    assert (
        _callee(first.value.func, vars(importlib.import_module(reader.__module__)))
        is pass_species.require_species
    )


def test_commands_hand_the_spec_to_a_gate_or_pass_first() -> None:
    targets = {*_called_passes().values(), pass_species.require_species}
    early = []
    for command in (*_commands(app), enrich):
        tree = ast.parse(inspect.getsource(command))
        scope = _cli_scope(command.__module__, tree)
        definition = tree.body[0]
        assert isinstance(definition, ast.FunctionDef)
        spec_args = {"spec", "spec_dir"} & inspect.signature(command).parameters.keys()
        # enrich converts the path and locks the directory before _run_enrichment reads it.
        # Neither operation reads the spec. An earlier build or table read would bypass the gate.
        calls = {
            arg: _callee(call.func, scope)
            for call in ast.walk(definition)
            if isinstance(call, ast.Call)
            for arg in [*call.args, *(k.value for k in call.keywords)]
            if isinstance(arg, ast.Name) and arg.id in spec_args
        }
        uses = [
            node
            for stmt in definition.body
            for node in ast.walk(stmt)
            if isinstance(node, ast.Name)
            and node.id in spec_args
            and isinstance(node.ctx, ast.Load)
            and not (command is enrich and calls.get(node) in (Path, spec_lock))
        ]
        if not uses:
            continue
        first = min(uses, key=lambda n: (n.lineno, n.col_offset))
        if calls.get(first) not in ({_run_enrichment} if command is enrich else targets):
            early.append(command.__name__)
    assert not early, f"{len(early)} commands read before the gate: {examples(early)}"


@pytest.mark.parametrize(
    "args",
    [
        ["draft", "--gene", "IGF1", "--offline"],
        ["draft-panel", "--gene", "IGF1", "--offline"],
        ["alphagenome", "expression", "--gene", "IGF1", "--offline"],
        ["enrich-and-compile", "--offline"],
        ["civic", "citations", "--offline"],
        ["draft-model-terms", "--model", "IGF1", "--source", "paper", "--use", "unstated", "--offline"],
    ],
)
def test_commands_report_the_root_declaration_error(tmp_path: Path, args: list[str]) -> None:
    spec = _spec(tmp_path)
    (spec / "module_spec.yaml").write_text(_YAML + 'species: "9606"\n')
    before = _files(spec)
    output = [str(spec / "out")] if args[0] == "enrich-and-compile" else []
    supplement = ["--file", str(spec / "variants.csv")] if args[0] == "draft-model-terms" else []
    result = CliRunner().invoke(app, [*args, *supplement, str(spec), *output])
    assert result.exit_code == 1
    assert result.stderr.startswith("UNREADABLE: Cannot read species from"), result.output
    assert _files(spec) == before


@pytest.mark.parametrize("args", [["check-identifiers"], ["litvar", "coverage", "--offline"]])
def test_commands_report_the_root_mismatch(tmp_path: Path, args: list[str]) -> None:
    spec = _spec(tmp_path)
    before = _files(spec)
    result = CliRunner().invoke(app, [*args, str(spec)])
    assert result.exit_code == 1
    assert result.stderr.startswith("REFUSED: "), result.output
    assert "species 9615" in result.stderr
    assert _files(spec) == before


def test_civic_citations_checks_species_before_resolving_the_snapshot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected_snapshot() -> None:
        pytest.fail("resolved the CIViC snapshot before checking species")

    monkeypatch.setattr(locations, "resolve_civic_reference", unexpected_snapshot)
    result = CliRunner().invoke(app, ["civic", "citations", str(_spec(tmp_path)), "--offline"])
    assert result.exit_code == 1
    assert "REFUSED: civic citations" in result.stderr


@pytest.mark.parametrize(
    "name",
    [
        name
        for name, coverage in PASS_SPECIES.items()
        if coverage.taxa is not None and 9615 not in coverage.taxa and name != "enrich"
    ],
)
def test_refusal_precedes_even_local_input_validation(tmp_path: Path, name: str) -> None:
    spec = _spec(tmp_path)
    (spec / "variants.csv").write_text("broken\ninvalid\n")
    before = _files(spec)
    function = _called_passes()[name]
    parameters = inspect.signature(function).parameters
    values: dict[str, object] = {
        "gene": "IGF1",
        "genes": ["IGF1"],
        "snapshot": spec,
        "reference": None,
        "variants": [],
        "resolution_rows": [],
        "file": spec / "variants.csv",
        "model": "IGF1",
        "source": "paper",
        "declared_use": "unstated",
    }
    kwargs = {
        k: values[k]
        for k, p in parameters.items()
        if p.default is inspect.Parameter.empty and k != "spec_dir"
    }
    if "offline" in parameters:
        kwargs["offline"] = True
    with pytest.raises(SpeciesMismatch) as refused:
        function(spec_dir=spec, **kwargs)
    assert "species 9615" in str(refused.value)
    assert "cannot use" in str(refused.value)
    assert PASS_SPECIES[name].command in str(refused.value)
    assert PASS_SPECIES[name].source in str(refused.value)
    assert refused.value.declined == pass_species.SpeciesDecline(
        pass_name=name, source=PASS_SPECIES[name].source, species=9615
    )
    assert _files(spec) == before


@pytest.mark.parametrize(
    "args",
    [
        ["vrs", "mint"],
        ["clinpgx", "check"],
        ["draft-panel", "--gene", "IGF1"],
        ["enrich-and-compile", "--gene-metrics"],
    ],
)
def test_nested_draft_and_combined_commands_refuse(tmp_path: Path, args: list[str]) -> None:
    spec = _spec(tmp_path)
    before = _files(spec)
    output = [str(spec / "out")] if args[0] == "enrich-and-compile" else []
    result = CliRunner().invoke(app, [*args, str(spec), *output, "--offline"])
    assert result.exit_code == 1
    assert "species 9615" in result.output
    assert _files(spec) == before


def test_strict_still_refuses_unresolved_without_committing(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    before = _files(spec)
    with pytest.raises(EnrichmentError, match="unresolved") as refused:
        enrich(spec, mode="strict", offline=True)
    assert "variant(s) unresolved for this species" in str(refused.value)
    assert _files(spec) == before


@pytest.mark.parametrize("value", ['"9606"', "true", "0", "[", "-1", "9606.0", "[9606]"])
def test_unreadable_declaration_is_not_an_absent_one(tmp_path: Path, value: str) -> None:
    spec = _spec(tmp_path)
    (spec / "module_spec.yaml").write_text(_YAML + f"species: {value}\n")
    before = _files(spec)
    result = CliRunner().invoke(app, ["gene-metrics", str(spec), "--offline"])
    assert result.exit_code == 1
    assert "UNREADABLE: Cannot read species from" in result.output
    assert "REFUSED" not in result.output and "cannot use" not in result.output
    for run in (enrich_gene_metrics, enrich):
        with pytest.raises(EnrichmentError, match="Cannot read species from") as error:
            run(spec, offline=True)
        assert isinstance(error.value, pass_species.SpeciesDeclarationError)
        assert error.value.__cause__ is not None
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline"])
    assert result.exit_code == 1 and "UNREADABLE: Cannot read species from" in result.output
    assert _files(spec) == before


def test_unreadable_spec_shape(tmp_path: Path) -> None:
    (tmp_path / "module_spec.yaml").write_text("- species: 9606\n")
    with pytest.raises(pass_species.SpeciesDeclarationError, match="module_spec.yaml must be a mapping"):
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)


def test_public_gate_accepts_unfinished_drafts(tmp_path: Path) -> None:
    (tmp_path / "module_spec.yaml").write_text("species: 9606\n")
    pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)


def test_decline_does_not_lose_an_authored_position(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "variants.csv").write_text(
        "chrom,start,ref,alts,genotype,state,conclusion,gene\n1,123,A,G,A/G,risk,x,IGF1\n"
    )
    before = _files(spec)
    result = enrich(spec, mode="strict", offline=True)
    assert result.fully_resolved
    assert not result.rows
    assert _files(spec) == before


def test_compile_needs_no_transcription_after_a_decline(tmp_path: Path) -> None:
    # The reference example supplies authored coordinates and the matching study rows.
    # As in the compiler's contig tests, exercise the file contract under a different build.
    fixture = Path(__file__).resolve().parents[2] / "reference_examples" / "grch37_build"
    spec = tmp_path / "spec"
    spec.mkdir()
    _spec(spec)
    for table in ("variants.csv", "studies.csv"):
        (spec / table).write_bytes((fixture / table).read_bytes())
    before = _files(spec)
    result = enrich(spec, mode="strict", offline=True)
    assert result.declined is not None and result.fully_resolved
    assert not result.rows and _files(spec) == before
    first = compile_module(spec, tmp_path / "compiled")
    assert first.success and first.manifest is not None, first.errors
    reverse_module(tmp_path / "compiled", tmp_path / "reversed")
    second = compile_module(tmp_path / "reversed", tmp_path / "again")
    assert second.success and second.manifest is not None, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert first.manifest.content_signature == second.manifest.content_signature


def test_decline_preserves_recorded_rows_during_rederivation(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status\n"
        "rs1,rs1,1,123,A,G,CanFam3.1,0,manual,resolved\n"
    )
    before = _files(spec)
    result = enrich(spec, rederive=True, offline=True)
    assert {row.rsid for row in result.rows} == {"rs1"}
    assert result.fully_resolved
    assert _files(spec) == before


def test_resolved_gene_is_also_refused(tmp_path: Path, snapshot: Path) -> None:
    spec = _spec(tmp_path, gene="BRCA1")
    before = _files(spec)
    with pytest.raises(SpeciesMismatch):
        enrich_gene_metrics(spec, constraint_cache=snapshot, offline=True)
    assert _files(spec) == before


def test_acmg_refuses_before_the_no_variants_shortcut(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "variants.csv").unlink()
    result = CliRunner().invoke(app, ["check-acmg", str(spec), "--offline"])
    assert result.exit_code == 1
    assert "species 9615" in result.output and "ACMG" in result.output


def test_alpha_check_refuses_before_opening_the_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected_client() -> None:
        pytest.fail("opened the Atlas client before checking the species")

    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", unexpected_client)
    result = CliRunner().invoke(app, ["alphagenome", "check", str(_spec(tmp_path)), "--threshold", "1"])
    assert result.exit_code == 1
    assert "species 9615" in result.output and "AlphaGenome" in result.output
