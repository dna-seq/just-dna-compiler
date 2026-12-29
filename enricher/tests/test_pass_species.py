"""RM667. Species coverage belongs to the pass even when called without Typer."""

import ast
import builtins
import importlib
import inspect
import pkgutil
import shutil
from collections.abc import Callable, Iterable, Iterator, Sequence
from functools import cache, partial
from pathlib import Path
from types import GenericAlias
from typing import get_args, get_origin, get_type_hints

import httpx
import just_dna_enricher
import just_dna_enricher.cli as cli
import pytest
import yaml
from just_dna_compiler.cli import app as compiler_app
from just_dna_compiler.compiler import SpecError, compile_module, load_spec_variants, reverse_module
from just_dna_enricher import catalog_terms, ipd_imgt_hla, locations, pass_species
from just_dna_enricher.caches import CACHE_LANES, CacheLane
from just_dna_enricher.cli import alphagenome_commands, app, authoring_commands, cache_commands, pass_commands
from just_dna_enricher.cli._shared import _EnricherGroup
from just_dna_enricher.clingen import enrich_dosage_sensitivity, parse_curation_list
from just_dna_enricher.constraint_build import build_snapshot
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich, spec_genome_build
from just_dna_enricher.enrich.orchestration import _run_enrichment
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.licensing import sidecar_path
from just_dna_enricher.literature import enrich_literature
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesDeclarationError, SpeciesMismatch
from just_dna_enricher.pgs_mirror import PgsMirrorClient
from just_dna_enricher.transaction import spec_lock
from just_dna_enricher.upload import ensure_repo
from just_dna_enricher.verification import DETAIL_LIMIT, examples
from just_dna_format.layout import SOURCES_CSV, sidecar_spellings
from just_dna_format.spec import ModuleSpecConfig
from just_dna_format.spelling import ASSEMBLIES, SPECIES_NAMES
from pydantic import ValidationError
from typer import Typer
from typer.testing import CliRunner

from enricher.tests.test_catalog_materialization import SCORE, Host
from enricher.tests.test_clingen import _CURATION_TSV, _YAML
from enricher.tests.test_ensembl_species import _DOG, _FGF5, _ensembl, _install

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


@pytest.mark.parametrize("key", ["specie", "Species"])
def test_gene_metrics_refuses_misspelled_species(tmp_path: Path, snapshot: Path, key: str) -> None:
    spec = _spec(tmp_path, gene="BRCA1")
    path = spec / "module_spec.yaml"
    path.write_text(path.read_text().replace("species:", f"{key}:"))
    before = _files(spec)
    result = CliRunner().invoke(
        app, ["gene-metrics", str(spec), "--offline", "--constraint-cache", str(snapshot)]
    )
    assert _files(spec) == before
    assert result.exit_code == 1
    assert "UNREADABLE: Cannot read species from" in result.stderr
    assert str(path) in result.stderr and "unknown top-level key" in result.stderr
    assert key in result.stderr


_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"


@pytest.mark.parametrize(
    "source",
    [*sorted(_EXAMPLES.glob("*/module_spec.yaml")), None],
    ids=lambda path: path.parent.name if path else "scaffold",
)
def test_gate_agrees_with_model_on_top_level_keys(tmp_path: Path, source: Path | None) -> None:
    path = tmp_path / "module_spec.yaml"
    if source is None:
        result = CliRunner().invoke(compiler_app, ["scaffold", str(tmp_path)])
        assert result.exit_code == 0
    else:
        path.write_bytes(source.read_bytes())
    raw = yaml.safe_load(path.read_text())
    covered = PASS_SPECIES[enrich_gene_metrics.__name__].taxa
    if raw.get("species") is None or covered is None or raw["species"] in covered:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    else:
        # A stated taxon the pass does not cover (the dog proof module) is refused before any key loop.
        with pytest.raises(SpeciesMismatch):
            pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    # Compare keys alone. A scaffold's placeholders stop whole-model validation before
    # extra keys are checked. None lets us ignore every unrelated field's value errors.
    for keys in (
        raw.keys(),
        ModuleSpecConfig.model_fields.keys(),
        raw.keys() | {"genome_bild", "specie"},
        yaml.safe_load("1: x"),
        yaml.safe_load("~: x\nname: x"),
    ):
        data = dict.fromkeys(keys)
        path.write_text(yaml.safe_dump(data))
        extras: set[str] = set()
        try:
            ModuleSpecConfig.model_validate(data)
        except ValidationError as exc:
            for error in exc.errors():
                if error["type"] == "extra_forbidden":
                    extras.add(str(error["loc"][0]))
                elif error["type"] == "invalid_key":
                    extras.add(f"non-string key {error['input']!r}")
        try:
            pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
        except SpeciesDeclarationError as refusal:
            assert extras
            _, marker, names = str(refusal).partition(f"{len(extras)} unknown top-level key(s): ")
            assert marker
            assert {name.partition(" (")[0] for name in names.split(", ")} == extras
        else:
            assert not extras


def test_non_string_key_names_the_yaml_value(tmp_path: Path) -> None:
    (tmp_path / "module_spec.yaml").write_text("1: x\n")
    with pytest.raises(SpeciesDeclarationError) as caught:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    assert "non-string key 1" in str(caught.value)


def test_misplaced_module_key_names_its_section(tmp_path: Path) -> None:
    (tmp_path / "module_spec.yaml").write_text("name: x\n")
    with pytest.raises(SpeciesDeclarationError) as caught:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    assert "name (a module: field)" in str(caught.value)


def test_near_miss_names_the_declared_field(tmp_path: Path) -> None:
    (tmp_path / "module_spec.yaml").write_text("genome_bild: GRCh37\nspecisx: 9606\nspecxxx: 9606\n")
    with pytest.raises(SpeciesDeclarationError) as caught:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    assert "genome_bild (did you mean genome_build?)" in str(caught.value)
    assert "specisx (did you mean species?)" in str(caught.value)
    assert "specxxx" in str(caught.value)
    assert "specxxx (" not in str(caught.value)


def test_unknown_keys_are_capped_before_taxon_validation(tmp_path: Path) -> None:
    keys = sorted(f"typo_{key}" for key in ModuleSpecConfig.model_fields)
    (tmp_path / "module_spec.yaml").write_text(yaml.safe_dump(dict.fromkeys(keys) | {"species": False}))
    with pytest.raises(SpeciesDeclarationError) as caught:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    assert f"{len(keys)} unknown top-level key(s): {examples(keys)}" in str(caught.value)
    assert keys[-1] not in str(caught.value)


def test_mismatch_always_has_a_decline_attribute() -> None:
    refusal = SpeciesMismatch("outside coverage")
    assert refusal.advice == ""
    assert refusal.declined is None
    assert refusal.cause == "taxon_outside_coverage"
    decline = pass_species.SpeciesDecline("enrich", PASS_SPECIES["enrich"].source, 9615)
    refusal = SpeciesMismatch("outside coverage", declined=decline)
    assert refusal.declined is decline
    assert refusal.cause == "taxon_outside_coverage"


def test_mismatch_validates_and_stores_the_declared_cause() -> None:
    refusal = SpeciesMismatch("missing declaration", cause="species-unstated")
    assert refusal.cause == "species_unstated"
    assert refusal.args == ("missing declaration",)
    assert refusal.declined is None


def test_mismatch_rejects_an_unknown_cause() -> None:
    with pytest.raises(ValueError, match="cause must be one of"):
        SpeciesMismatch("outside coverage", cause="unknown")


def test_mismatch_rejects_a_null_cause() -> None:
    with pytest.raises(ValueError) as refused:
        SpeciesMismatch("outside coverage", cause=None)
    assert "SpeciesMismatch cause must be a string" in str(refused.value)


def test_every_species_mismatch_names_a_cause_and_every_cause_is_raised() -> None:
    causes: set[str] = set()
    package = Path(pass_species.__file__).parent
    for path in package.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        if "SpeciesMismatch" not in source:
            continue
        tree = ast.parse(source)
        names = {"SpeciesMismatch"} | {
            alias.asname
            for alias in ast.walk(tree)
            if isinstance(alias, ast.alias) and alias.name == "SpeciesMismatch" and alias.asname
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.Raise):
                continue
            target = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
            if not (
                (isinstance(target, ast.Name) and target.id in names)
                or (isinstance(target, ast.Attribute) and target.attr == "SpeciesMismatch")
            ):
                continue
            site = f"{path.name}:{node.lineno}"
            assert isinstance(node.exc, ast.Call), site
            cause = next((kw.value for kw in node.exc.keywords if kw.arg == "cause"), None)
            assert isinstance(cause, ast.Constant) and isinstance(cause.value, str), site
            causes.add(cause.value)
    assert causes == pass_species.SPECIES_MISMATCH_CAUSES


def test_combined_command_reports_the_same_decline(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    for table in ("variants.csv", "studies.csv"):
        (spec / table).write_bytes((_EXAMPLES / "grch37_build" / table).read_bytes())
    runner = CliRunner()
    single = runner.invoke(app, ["enrich", str(spec), "--offline"])
    combined = runner.invoke(app, ["enrich-and-compile", str(spec), str(tmp_path / "out"), "--offline"])
    assert single.exit_code == combined.exit_code == 0, combined.output
    line = next(line for line in single.stdout.splitlines() if "resolution unchanged" in line)
    assert line in combined.stdout.splitlines()
    assert combined.stdout.index(line) < combined.stdout.index("compiled:")


@pytest.mark.parametrize("species", [None, 9606])
@pytest.mark.parametrize("gene", ["IGF1", "BRCA1"])
def test_stated_human_or_absent_keeps_snapshot_answers(
    tmp_path: Path, snapshot: Path, species: int | None, gene: str
) -> None:
    spec = _spec(tmp_path, species, gene)
    (spec / "module_spec.yaml").write_text(_YAML + ("" if species is None else f"species: {species}\n"))
    metrics = enrich_gene_metrics(spec, offline=True, constraint_cache=snapshot)
    recorded = {line.split("\t")[0] for line in _SLICE.read_text().splitlines()[1:]}
    assert {row.gene for row in metrics.rows if row.status == "resolved"} == {gene} & recorded
    assert {row.gene for row in metrics.rows} == {gene}
    dosage = enrich_dosage_sensitivity(spec, curation_text=_CURATION_TSV)
    ratings, _ = parse_curation_list(_CURATION_TSV)
    assert set(dosage.covered) == {gene} & ratings.keys()


@pytest.mark.parametrize("species", [9615, None])
def test_literature_runs_on_dog(tmp_path: Path, species: int | None) -> None:
    spec = _spec(tmp_path, species)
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
    assert "fully_resolved: False (left unresolved: sources declined for species 9615)" in result.output
    assert "unresolved: 1 (rs1)" in result.stderr
    # The mismatch sentence is logged once, and the flag's line names the species once (RM684).
    assert caplog.text.count("species 9615") == 1
    assert result.output.count("species 9615") == 1


_AUTHORED = "chrom,start,ref,alts,genotype,state,conclusion,gene\n1,123,A,G,A/G,risk,x,IGF1\n"
_RECORDED = (
    "variant_key,rsid,chrom,start,ref,alts,genome_build,source,status\n"
    "rs1,rs1,1,123,A,G,CanFam3.1,cache,resolved\n"
)


@pytest.mark.parametrize(
    "arm", ["declined-authored", "declined-empty", "empty-with-record", "declined-recorded", "human"]
)
def test_the_flag_line_says_why_it_is_true(tmp_path: Path, arm: str) -> None:
    """RM684: `True` beside a decline read as "the sources answered"; the line names the reason instead.

    The flag keeps its value in every arm. A declined run keeps only the rows already recorded, so with
    none every position came from the author; with one, a position may have come from either.
    """
    spec = _spec(tmp_path)
    if arm == "human":
        (spec / "module_spec.yaml").write_text(_YAML + "species: 9606\n")
    if arm in ("declined-recorded", "empty-with-record"):
        (spec / "resolution.csv").write_text(_RECORDED)
    if arm in ("declined-empty", "empty-with-record"):
        # No subject at all: the words must not claim an authored position exists, even with a stale row.
        (spec / "variants.csv").unlink()
    elif arm != "declined-recorded":
        (spec / "variants.csv").write_text(_AUTHORED)
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline"])
    assert result.exit_code == 0, result.output
    out = result.output.splitlines()
    if arm in ("declined-empty", "empty-with-record"):
        assert any(
            "fully_resolved: True (nothing needed resolving: no subjects; sources declined for species 9615)"
            in line
            for line in out
        )
    elif arm == "declined-authored":
        assert (
            "rows: 0  fully_resolved: True (nothing needed resolving: no subject lacked an authored position; "
            "sources declined for species 9615)  sources: []"
        ) in out
    elif arm == "declined-recorded":
        assert (
            "rows: 1  fully_resolved: True (nothing needed resolving: no subject lacked an authored or "
            "recorded position; sources declined for species 9615)  sources: []"
        ) in out
    else:
        # A run the species gate allowed prints the flag bare, as before RM684.
        assert any(line.startswith("rows: ") and "fully_resolved: True  sources: [" in line for line in out)
        assert "sources declined for species" not in result.output


@pytest.mark.parametrize("route", ["human", "declined", "species-link"])
def test_subject_count_includes_each_variant_key_once(tmp_path: Path, route: str) -> None:
    """RM686: HFE has several genotypes at one key and mixes authored positions with rsID-only rows."""
    spec = _spec(tmp_path)
    if route == "human":
        (spec / "module_spec.yaml").write_text(_YAML)
    shutil.copyfile(_EXAMPLES / "hfe_hemochromatosis" / "variants.csv", spec / "variants.csv")
    variants, errors, _ = load_spec_variants(spec)
    assert not errors
    keys = {row.variant_key for row in variants}
    assert len(keys) < len(variants)
    result = enrich(spec, offline=True, write=False, genome_build="GRCh38" if route == "declined" else None)
    assert (result.declined is None) == (route == "human")
    assert (result.species_link is not None) == (route == "species-link")
    assert result.subjects == len(keys)


def test_unspecified_subject_count_does_not_mean_empty() -> None:
    decline = pass_species.SpeciesDecline("enrich", PASS_SPECIES["enrich"].source, 9615)
    result = EnrichmentResult(rows=[], declined=decline)
    assert result.subjects is None
    assert "no subject lacked an authored position" in pass_commands._fully_resolved_reason(result)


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
    if species != 9615:
        (spec / "module_spec.yaml").write_text(_YAML if species is None else _YAML + "species: 9606\n")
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


def _callee(expr: ast.expr, scope: dict[str, object]) -> object:
    if isinstance(expr, ast.Name):
        return scope.get(expr.id)
    if isinstance(expr, ast.Attribute):
        return getattr(_callee(expr.value, scope), expr.attr, None)
    return None


def _own_nodes(body: list[ast.stmt]) -> Iterator[ast.AST]:
    """A nested function runs later, but its defaults and decorators run here."""
    stack: list[ast.AST] = list(reversed(body))
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            stack.append(node.args)
            if not isinstance(node, ast.Lambda):
                stack.extend(node.decorator_list)
        else:
            stack.extend(reversed(list(ast.iter_child_nodes(node))))


def _stores(definition: ast.FunctionDef) -> dict[str, list[ast.AST | None]]:
    """Keep every binding, including unsupported stores that shadow a global."""
    bindings: dict[str, list[ast.AST | None]] = {}
    sources: dict[ast.expr, ast.AST] = {}
    for node in _own_nodes(definition.body):
        match node:
            case ast.Assign(targets=[ast.Tuple(elts=items)]) if all(isinstance(t, ast.Name) for t in items):
                for item in items:
                    sources[item] = node
            case (
                ast.Assign(targets=[target])
                | ast.AnnAssign(target=target)
                | ast.For(target=target)
                | ast.comprehension(target=target)
            ):
                sources[target] = node
            case ast.Name(id=name, ctx=ast.Store()):
                bindings.setdefault(name, []).append(sources.get(node))
            case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
                bindings.setdefault(node.name, []).append(None)
            case (
                ast.ExceptHandler(name=str(name))
                | ast.MatchAs(name=str(name))
                | ast.MatchStar(name=str(name))
                | ast.MatchMapping(rest=str(name))
            ):
                bindings.setdefault(name, []).append(None)
            case ast.Import() | ast.ImportFrom():
                for alias in node.names:
                    name = alias.asname or alias.name.split(".")[0]
                    bindings.setdefault(name, []).append(alias)
    return bindings


def _bindings(definition: ast.FunctionDef) -> dict[str, ast.expr | ast.alias | None]:
    """Only a single plain assignment or import can establish an alias. Other stores shadow globals."""
    bindings: dict[str, ast.expr | ast.alias | None] = {}
    for name, stores in _stores(definition).items():
        match stores:
            case [ast.Assign(targets=[ast.Name()], value=value)]:
                bindings[name] = value
            case [ast.alias() as alias]:
                bindings[name] = alias
            case _:
                bindings[name] = None
    return bindings


def _parameters(definition: ast.FunctionDef) -> dict[str, ast.arg]:
    args = definition.args
    return {
        arg.arg: arg
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg)
        if arg is not None
    }


def _imported(definition: ast.FunctionDef, alias: ast.alias) -> object:
    """The object a function-local import of this package binds, or None when it cannot be placed.

    Only `just_dna_enricher` modules are imported here: anything else stays unresolved, and an
    unresolved call counts as reaching a gate.
    """
    for node in _own_nodes(definition.body):
        if not isinstance(node, (ast.Import, ast.ImportFrom)) or alias not in node.names:
            continue
        module = node.module if isinstance(node, ast.ImportFrom) else alias.name
        if not module or not module.startswith("just_dna_enricher"):
            return None
        if isinstance(node, ast.ImportFrom):
            return getattr(importlib.import_module(module), alias.name, None)
        return importlib.import_module(module if alias.asname else alias.name.split(".")[0])
    return None


def _local_scope(scope: dict[str, object], definition: ast.FunctionDef) -> dict[str, object]:
    """Keep aliases local to the function. Ambiguous bindings stay unresolved.

    A name bound exactly once, by a plain assignment or by an import of this package, resolves;
    any other local binding shadows the global of the same name as unresolved.
    """
    parameters = _parameters(definition)
    bindings = _bindings(definition)
    local = scope | dict.fromkeys(parameters) | dict.fromkeys(bindings)
    for name, value in bindings.items():
        if name in parameters:
            continue
        if isinstance(value, ast.alias):
            local[name] = _imported(definition, value)
    for name, value in bindings.items():
        if isinstance(value, ast.expr) and name not in parameters:
            local[name] = _callee(value, local)
    return local


def _cli_scope(module_name: str, tree: ast.Module | ast.FunctionDef) -> dict[str, object]:
    """The names a CLI function sees: builtins, its module's globals, then its own local bindings."""
    scope = vars(builtins) | vars(importlib.import_module(module_name))
    if isinstance(tree, ast.Module):
        return scope
    return _local_scope(scope, tree)


@cache
def _cli_body(function: Callable[..., object]) -> tuple[ast.FunctionDef, dict[str, object]]:
    lines, start = inspect.getsourcelines(function)
    tree = ast.increment_lineno(ast.parse("".join(lines)), start - 1)
    definition = tree.body[0]
    assert isinstance(definition, ast.FunctionDef)
    return definition, _cli_scope(function.__module__, definition)


def _commands(group: Typer) -> Iterator[Callable[..., object]]:
    for command in group.registered_commands:
        assert command.callback is not None
        yield command.callback
    for child in group.registered_groups:
        assert child.typer_instance is not None
        yield from _commands(child.typer_instance)


# Unlike a cache builder, a neutral pass really does take a module. Its registry
# entry is just as much a part of the public roster as a human-only pass.
_NEUTRAL = {enrich_literature: "Citation lookup is independent of species."}
_EXEMPT: dict[str, str] = {
    "civic_citations.check_evidence_status_currency": "Injected rows and reference, no spec directory.",
    "clinvar_gkm.lane_currency": "Reads a snapshot directory to compare its release.",
    "clinvar_gkm_build.download_and_build": "Builds a reference snapshot.",
    "cpic_build.build_snapshot": "Writes the CPIC snapshot.",
    "download.ensure_ipd_imgt_hla_snapshot": "Provisions a cache from the curators' release.",
    "identifiers.check_rsids": "Takes rsIDs and the history cache.",
    "ipd_imgt_hla_build.build_snapshot": "Builds an allele list snapshot.",
    "lookup.lookup_variant": "Looks up one variant given cache paths.",
    "pharmvar_build.build_snapshot": "Builds the PharmVar reference.",
    "cli.cache_commands.ipd_imgt_hla_build_": "Builds a reference from the allele lists.",
    "cli.clinvar_gkm_commands.clinvar_gkm_build_": "Downloads and builds the ClinVar-GKM reference.",
    "cli.clinvar_gkm_commands.clinvar_gkm_currency_": "Checks a reference release.",
    "cli.lookup_commands.hint_variant_": "Queries a variant given cache paths.",
    "cli.pgx_commands.clinpgx_build_": "Reads a source archive into a snapshot directory.",
    "cli.pgx_commands.cpic_build_": "Writes the CPIC snapshot.",
    "cli.pgx_commands.pharmvar_build_": "Builds the PharmVar reference.",
}


@cache
def _pass_walk() -> tuple[dict[str, Callable[..., object]], set[str]]:
    """Walk package calls backwards from reference lookups, including through private helpers.

    A Path argument is deliberately broader than a module directory. Account for the other
    uses explicitly. A command delegating to a pass is checked separately for early reads.
    """
    calls: dict[Callable[..., object], set[Callable[..., object]]] = {}
    paths: set[Callable[..., object]] = set()
    reaches: set[Callable[..., object]] = set()
    gated: set[Callable[..., object]] = set()
    for info in pkgutil.walk_packages(just_dna_enricher.__path__, just_dna_enricher.__name__ + "."):
        module = importlib.import_module(info.name)
        for node in ast.parse(inspect.getsource(module)).body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            function = getattr(module, node.name)
            calls[function] = set()
            if not node.name.startswith("_") and any(
                arg.annotation and "Path" in ast.unparse(arg.annotation)
                for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
            ):
                paths.add(function)
            scope = _local_scope(vars(module), node) if isinstance(node, ast.FunctionDef) else vars(module)
            for call in ast.walk(node):
                if not isinstance(call, ast.Call):
                    continue
                target = _callee(call.func, scope)
                if not (inspect.isfunction(target) or inspect.isclass(target)):
                    continue
                name = target.__name__
                if target is pass_species.require_species:
                    for kw in call.keywords:
                        if kw.arg == "pass_name" and isinstance(kw.value, ast.Attribute):
                            owner = _callee(kw.value.value, scope)
                            if inspect.isfunction(owner):
                                gated.add(owner)
                if inspect.isfunction(target):
                    calls[function].add(target)
                if (
                    # Creating an upload repository does not provision a reference.
                    (name.startswith("ensure_") and target is not ensure_repo)
                    or (name.startswith("resolve_") and name.endswith("_reference"))
                    or (inspect.isclass(target) and name.endswith("Client"))
                ):
                    reaches.add(function)
    # A CLI wrapper merely invoking a checked pass is covered by the early-read
    # test below. Still walk a command's own lookups, even if it also calls a pass.
    delegates = gated | _NEUTRAL.keys()
    while (
        more := {
            f
            for f, targets in calls.items()
            if (targets - delegates if f.__module__.startswith(cli.__name__ + ".") else targets) & reaches
        }
        - reaches
    ):
        reaches.update(more)
    found: dict[str, Callable[..., object]] = {}
    exemptions = set()
    assert (paths & reaches) - gated >= _NEUTRAL.keys()
    for function in gated | (paths & reaches):
        if function not in gated and function not in _NEUTRAL:
            key = f"{function.__module__}.{function.__name__}".removeprefix("just_dna_enricher.")
            exemptions.add(key)
            continue
        assert found.setdefault(function.__name__, function) is function
    return found, exemptions


def _called_passes() -> dict[str, Callable[..., object]]:
    return _pass_walk()[0]


def test_every_cli_pass_declares_species() -> None:
    found, exemptions = _pass_walk()
    assert exemptions == _EXEMPT.keys()
    assert all(reason.strip() for reason in _EXEMPT.values())
    assert found.keys() == PASS_SPECIES.keys()
    assert {found[name] for name, entry in PASS_SPECIES.items() if entry.taxa is None} == _NEUTRAL.keys()


def test_hla_checks_refuse_dog_before_reading_names(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hla_alleles", tmp_path / "hla")
    path = spec / "module_spec.yaml"
    fields = yaml.safe_load(path.read_text())
    fields.update(species=9615, genome_build="ROS_Cfam_1.0")
    path.write_text(yaml.safe_dump(fields))
    with pytest.raises(SpeciesMismatch, match="IPD-IMGT/HLA"):
        ipd_imgt_hla.check_module_names(spec, offline=True, download=False)
    with pytest.raises(SpeciesMismatch, match="IPD-IMGT/HLA"):
        ipd_imgt_hla.check_names(spec, {"A*02:01"}, offline=True, download=False)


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


def _method_owner(expr: ast.expr, definition: ast.FunctionDef, scope: dict[str, object]) -> object:
    """Resolve the typed receivers used inside CLI try blocks, without calling a factory.

    Follow the binding back to its parameter, constructor or annotated return. Do not
    whitelist a method by spelling alone: another object could dispatch it to a pass.
    """

    bindings = _stores(definition)
    parameters = _parameters(definition)
    containers = (list, set, frozenset, Iterable, Sequence)

    def infer(value: ast.expr, seen: dict[str, object]) -> object:
        match value:
            case ast.Constant():
                return type(value.value)
            case ast.Name(id=name):
                if name in seen:
                    return seen[name]
                if name not in parameters and name not in bindings:
                    return scope.get(name)
                # On a self-reference such as p = p.resolve(), use only what the
                # preceding bindings established. An untyped parameter counts too.
                seen = seen | {name: None}
                if name in parameters:
                    annotation = parameters[name].annotation
                    if annotation is None or (declared := infer(annotation, seen)) is None:
                        return None
                    seen[name] = declared
                stores = bindings.get(name, [])
                for store in stores:
                    match store:
                        case ast.AnnAssign(annotation=annotation):
                            bound = infer(annotation, seen)
                        case ast.Assign(targets=[ast.Name()], value=rhs):
                            bound = infer(rhs, seen)
                        case ast.Assign(targets=[ast.Tuple(elts=items)], value=rhs):
                            # A fixed return tuple can place lanes in wanted, lanes = _selected(only).
                            result = infer(rhs, seen)
                            parts = get_args(result)
                            if (
                                get_origin(result) is not tuple
                                or len(parts) != len(items)
                                or Ellipsis in parts
                            ):
                                return None
                            bound = next(
                                part
                                for item, part in zip(items, parts, strict=True)
                                if isinstance(item, ast.Name) and item.id == name
                            )
                        case ast.For(iter=source) | ast.comprehension(iter=source):
                            if len(stores) != 1 or name in parameters:
                                return None
                            iterable = infer(source, seen)
                            origin, args = get_origin(iterable), get_args(iterable)
                            if origin in containers and len(args) == 1:
                                return args[0]
                            if origin is tuple and len(args) == 2 and args[1] is Ellipsis:
                                return args[0]
                            return None
                        case _:
                            return None
                    if bound is None or (seen[name] is not None and bound != seen[name]):
                        return None
                    seen[name] = bound
                return seen[name]
            case ast.List(elts=items) | ast.Set(elts=items) | ast.Tuple(elts=items) if items:
                element = infer(items[0], seen)
                if element is None or any(infer(item, seen) != element for item in items[1:]):
                    return None
                if isinstance(value, ast.Tuple):
                    return GenericAlias(tuple, (element, ...))
                return GenericAlias(list if isinstance(value, ast.List) else set, element)
            case ast.Subscript(value=base, slice=ast.Tuple(elts=[item, ast.Constant(value=ellipsis)])) if (
                ellipsis is Ellipsis and _callee(base, scope) is tuple
            ):
                return GenericAlias(tuple, (infer(item, seen), ...))
            case ast.Subscript(value=base, slice=item) if not isinstance(item, ast.Slice):
                container = _callee(base, scope)
                origin = get_origin(container) or container
                if origin in containers:
                    return GenericAlias(origin, infer(item, seen))
            case ast.BinOp(left=base, op=ast.BitOr(), right=ast.Constant(value=None)) if (
                infer(base, seen) is Path
            ):
                return Path | None
            case ast.Subscript(value=base, slice=ast.Slice()):
                return infer(base, seen)
            case ast.Call(func=func):
                factory = _callee(func, scope)
                if factory is next and value.args and isinstance(value.args[0], ast.GeneratorExp):
                    return infer(value.args[0].elt, seen)
                if factory == Path.cwd:
                    return Path
                if inspect.isclass(factory):
                    return factory
                if inspect.ismethod(factory) or inspect.isfunction(factory):
                    return get_type_hints(factory).get("return")
                if isinstance(func, ast.Attribute):
                    receiver = infer(func.value, seen)
                    if receiver is Path and func.attr == "resolve":
                        return Path
                    method = getattr(receiver, func.attr, None)
                    if inspect.isfunction(method):
                        return get_type_hints(method).get("return")
            case ast.Attribute(value=base, attr="parents") if infer(base, seen) is Path:
                return list[Path]
            case ast.BinOp(left=base, op=ast.Div()) if infer(base, seen) in (Path, Path | None):
                return Path
        return None

    return infer(expr, {})


def _reaches_gate(
    body: list[ast.stmt],
    scope: dict[str, object],
    definition: ast.FunctionDef | None,
    seen: set[Callable[..., object]],
    *,
    unresolved: list[ast.Call] | None = None,
) -> bool:
    """Unknown calls count, including dict dispatch, partials and unplaced method receivers."""
    if unresolved is None:
        unresolved = []
    reaches = False
    for call in _own_nodes(body):
        if not isinstance(call, ast.Call):
            continue
        target = _callee(call.func, scope)
        if target is None and isinstance(call.func, ast.Attribute) and definition is not None:
            receiver = _method_owner(call.func.value, definition, scope)
            if receiver is CacheLane and call.func.attr == "ensure":
                targets = [lane.ensure for lane in CACHE_LANES if lane.ensure is not None]
            else:
                targets = [getattr(receiver, call.func.attr, None) if receiver else None]
        else:
            targets = [target]
        for callee in targets:
            if not callable(callee) or callee is partial or isinstance(callee, partial):
                unresolved.append(call)
                return True
            if callee is pass_species.require_species or callee in _called_passes().values():
                reaches = True
                continue
            if inspect.isfunction(callee) and callee.__module__.startswith(cli.__name__ + "."):
                if callee in seen:
                    continue
                seen.add(callee)
                helper, declared = _cli_body(callee)
                local = _local_scope(declared, helper)
                if _reaches_gate(helper.body, local, helper, seen, unresolved=unresolved):
                    if unresolved:
                        return True
                    reaches = True
    return reaches


@pytest.mark.parametrize(
    ("body", "reaches", "parameters"),
    [
        ("run = passes.enrich_gene_metrics\nrun(module)", True, "module"),
        ("run = passes._mode\nrun(strict)", False, "module"),
        ("for _mode in (passes.enrich_gene_metrics,):\n    _mode(module)", True, "module"),
        ("_mode, other = passes.enrich_gene_metrics, 1\n_mode(module)", True, "module"),
        ("if (_mode := passes.enrich_gene_metrics):\n    _mode(module)", True, "module"),
        ("lane = Path(module)\nlane = module\nlane.exists()", True, "module"),
        *[
            ("for item in items:\n    item.strip()", False, f"items: {annotation}")
            for annotation in (
                "list[str]",
                "tuple[str, ...]",
                "set[str]",
                "frozenset[str]",
                "Iterable[str]",
                "Sequence[str]",
            )
        ],
        ("groups: list[str] = []\n[item.strip() for item in groups]", False, "module"),
        ("_mint_record(result, witness)", False, "result, witness"),
        ("[item.split(',') for item in groups]", False, "groups: list[str]"),
        ("groups = ['a']\n[item.strip() for item in groups]", False, "module"),
        ("wanted, lanes = _selected(only)\nfor lane in lanes:\n    lane.ensure()", False, "only"),
        ("for item in items:\n    item.strip()", "item.strip()", "items"),
        ("[item.strip() for item in items]", "item.strip()", "items"),
        ("for item, other in items:\n    item.strip()", "item.strip()", "items: list[str]"),
        ("[item.strip() for item, other in items]", "item.strip()", "items: list[str]"),
        ("snapshot = Path(module)\nsnapshot = snapshot.resolve()\nsnapshot.stat()", False, "module"),
        ("snapshot = snapshot.resolve()\nsnapshot.stat()", False, "snapshot: Path"),
        ("snapshot = Path(module)\n(snapshot / name).stat()", False, "module, snapshot: Path"),
        ("snapshot = Path(module)\nsnapshot.stat()", "snapshot.stat()", "module, snapshot: str"),
        ("snapshot = Path(module)\nsnapshot = 'x'\nsnapshot.stat()", "snapshot.stat()", "module"),
        ("with ctx as _mode:\n    _mode(module)", True, "module"),
        ("try:\n    pass\nexcept Exception as _mode:\n    _mode(module)", True, "module"),
        ("_mode += module\n_mode(module)", True, "module"),
        ("def _mode(): pass\n_mode()", True, "module"),
        ("class _mode: pass\n_mode()", True, "module"),
        ("import pathlib as _mode\n_mode(module)", True, "module"),
        ("from pathlib import Path as _mode\n_mode(module)", True, "module"),
        ("dispatch[key](module)", True, "module"),
        ("run = partial(passes.enrich_gene_metrics, module)\nrun()", True, "module"),
        ("client.unknown(module)", True, "module"),
        ("def unused():\n    passes.enrich_gene_metrics(module)", False, "module"),
    ],
)
def test_handler_reachability(body: str, reaches: bool | str, parameters: str) -> None:
    definition = ast.parse(f"def command({parameters}):\n    " + body.replace("\n", "\n    ")).body[0]
    assert isinstance(definition, ast.FunctionDef)
    scope = _local_scope(
        vars(builtins)
        | {
            "Iterable": Iterable,
            "Sequence": Sequence,
            "_selected": cache_commands._selected,
            "_mint_record": authoring_commands._mint_record,
            "passes": pass_commands,
            "partial": partial,
            "_mode": pass_commands._mode,
            "Path": Path,
        },
        definition,
    )
    assert _reaches_gate(definition.body, scope, definition, set()) is bool(reaches)
    if isinstance(reaches, str):
        # Exercise the diagnostic through the same module walk as a real handler.
        source = f"def command({parameters}):\n    try:\n        " + body.replace("\n", "\n        ")
        source += "\n        later()\n    except ValueError:\n        pass"
        problems = _handler_problems(cli.__name__, ast.parse(source))
        line = next(n for n, text in enumerate(source.splitlines(), 1) if reaches in text)
        handler = len(source.splitlines()) - 1
        assert (
            f"{cli.__name__}:{handler} catches SpeciesMismatch: cannot place {reaches} at line {line}"
            in problems
        )


def _handler_problems(name: str, tree: ast.Module) -> list[str]:
    problems = []
    root, start = inspect.getsourcelines(_EnricherGroup.invoke)
    globals_ = _cli_scope(name, tree)
    owners = {node: fn for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) for node in ast.walk(fn)}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Try, ast.TryStar)):
            continue
        definition = owners.get(node)
        scope = _local_scope(globals_, definition) if definition else globals_
        declared = _cli_scope(name, definition) if definition else globals_
        for error in (SpeciesDeclarationError, SpeciesMismatch):
            for handler in node.handlers:
                if not _catches(handler.type, error, declared):
                    continue
                # Only the root group translates these two types. Python picks the first
                # matching arm, even when a more specific handler follows it.
                if name == _EnricherGroup.__module__ and start <= handler.lineno < start + len(root):
                    break
                unresolved: list[ast.Call] = []
                if _reaches_gate(node.body, scope, definition, set(), unresolved=unresolved) and not (
                    len(handler.body) == 1
                    and isinstance(handler.body[0], ast.Raise)
                    and handler.body[0].exc is None
                ):
                    problem = f"{name}:{handler.lineno} catches {error.__name__}"
                    if unresolved:
                        call = unresolved[0]
                        problem += f": cannot place {ast.unparse(call)} at line {call.lineno}"
                    problems.append(problem)
                break
    return problems


def test_cli_handlers_leave_species_errors_to_the_root() -> None:
    problems = []
    for name in [cli.__name__, *(m.name for m in pkgutil.walk_packages(cli.__path__, cli.__name__ + "."))]:
        tree = ast.parse(inspect.getsource(importlib.import_module(name)))
        problems.extend(_handler_problems(name, tree))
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
    """Track each parameter passed as a spec, regardless of its name in the command.

    A snapshot or client opened without using the spec is left to the point tests.
    """
    targets = {*_called_passes().values(), pass_species.require_species}
    early: set[str] = set()

    def trace(
        command: Callable[..., object],
        caller: Callable[..., object],
        stack: frozenset[Callable[..., object]],
    ) -> set[tuple[str, str]]:
        """Return each parameter carrying the spec and the gated target it reaches."""
        definition, scope = _cli_body(caller)
        parameters = inspect.signature(caller).parameters
        bindings = _bindings(definition)
        accepted = {_run_enrichment} if caller is enrich else targets
        passed: dict[str, set[ast.Name]] = {}
        edges: set[tuple[str, str]] = set()
        # enrich converts the path and locks the directory before _run_enrichment reads it.
        # Neither operation reads the spec. An earlier build or table read would bypass the gate.
        setup: set[ast.expr] = set()
        for call in _own_nodes(definition.body):
            if not isinstance(call, ast.Call):
                continue
            target = _callee(call.func, scope)
            if caller is enrich and target in (Path, spec_lock):
                setup.update(call.args)
            if not inspect.isfunction(target):
                continue
            if target in accepted:
                specs = {
                    (key, target.__name__)
                    for key in ("spec", "spec_dir")
                    if key in inspect.signature(target).parameters
                }
            elif target.__module__.startswith(cli.__name__ + ".") and target not in stack:
                specs = trace(command, target, stack | {target})
            else:
                continue
            if not specs:
                continue
            keywords = {kw.arg: kw.value for kw in call.keywords if kw.arg is not None}
            arguments = inspect.signature(target).bind_partial(*call.args, **keywords).arguments
            for key, destination in specs:
                arg = arguments.get(key)
                failure = f"cannot trace the spec argument of `{command.__name__}` → `{destination}`"
                assert isinstance(arg, ast.Name), failure
                source = arg if arg.id in parameters else bindings.get(arg.id)
                assert isinstance(source, ast.Name) and source.id in parameters, failure
                if source.id in bindings:
                    conversion = bindings[source.id]
                    assert (
                        caller is enrich
                        and isinstance(conversion, ast.Call)
                        and _callee(conversion.func, scope) is Path
                        and len(conversion.args) == 1
                        and isinstance(conversion.args[0], ast.Name)
                        and conversion.args[0].id == source.id
                    ), failure
                if source is not arg:
                    setup.add(source)
                passed.setdefault(source.id, set()).add(arg)
                edges.add((source.id, destination))
        for name, arguments_used in passed.items():
            # A plain alias is setup only. A read through either spelling before the
            # handoff still bypasses the gate, including inside a CLI helper.
            names = {name, *(arg.id for arg in arguments_used)}
            first = min(
                (
                    node
                    for node in _own_nodes(definition.body)
                    if isinstance(node, ast.Name)
                    and node.id in names
                    and isinstance(node.ctx, ast.Load)
                    and node not in setup
                ),
                key=lambda n: (n.lineno, n.col_offset),
            )
            if first not in arguments_used:
                early.add(command.__name__)
        return edges

    for command in (*_commands(app), enrich):
        trace(command, command, frozenset({command}))
    assert not early, f"{len(early)} commands read before the gate: {examples(sorted(early))}"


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


def _pass_arguments(spec: Path, name: str, *, gene: str) -> dict[str, object]:
    """Supply each pass's required arguments and its own spelling of the spec keyword, offline."""
    parameters = inspect.signature(_called_passes()[name]).parameters
    values: dict[str, object] = {
        "spec": spec,
        "spec_dir": spec,
        "directory": spec,
        "download": False,
        "names": {"A*02:01"},
        "client": None,
        "error": EnrichmentError,
        "offline": True,
        "rederive": False,
        "strict": False,
        "gene": gene,
        "genes": [gene],
        "snapshot": spec,
        "reference": None,
        "variants": [],
        "resolution": [],
        "resolution_rows": [],
        "file": spec / "variants.csv",
        "model": gene,
        "source": "paper",
        "declared_use": "unstated",
        "studies": ["GCST90448601"],
    }
    if "build" in parameters:
        values["build"] = spec_genome_build(spec)
    return {
        k: values[k]
        for k, p in parameters.items()
        if p.default is inspect.Parameter.empty or k in {"spec", "spec_dir", "offline"}
    }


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
    kwargs = _pass_arguments(spec, name, gene="IGF1")
    with pytest.raises(SpeciesMismatch) as refused:
        function(**kwargs)
    assert "species 9615" in str(refused.value)
    assert "cannot use" in str(refused.value)
    assert PASS_SPECIES[name].command in str(refused.value)
    assert PASS_SPECIES[name].source in str(refused.value)
    assert refused.value.cause == "taxon_outside_coverage"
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


_RSID_ONLY = "rsid,genotype,state,conclusion,gene\nrs851828354,T/T,neutral,x,FGF5\n"


class _ScoredDog:
    """The dog example binding a PGS score, with every host the run may reach recorded (RM685).

    The PGS Catalog and its Hub mirror are human-only; Ensembl's dog species is the one non-human
    source an `enrich` run may ask (RM683). Any other host is refused at the socket by the root conftest.
    """

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, authored: bool) -> None:
        self.spec = tmp_path / "dog"
        shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", self.spec)
        (self.spec / "pgs.csv").write_text(f"pgs_id,model,scoring_digest\n{SCORE},model0,\n")
        if not authored:
            (self.spec / "variants.csv").write_text(_RSID_ONLY)
        self.catalog = Host()
        self.mirrored: list[httpx.URL] = []
        self.ensembl: list[str] = []
        _install(monkeypatch, _ensembl({"rs851828354": _FGF5}, asked=self.ensembl))

    def mirror(self) -> PgsMirrorClient:
        def respond(request: httpx.Request) -> httpx.Response:
            self.mirrored.append(request.url)
            return httpx.Response(404)

        return PgsMirrorClient(transport=httpx.MockTransport(respond))

    def assert_no_human_source(self) -> None:
        assert self.catalog.requests == [] and self.mirrored == []
        # Ensembl's species-free release probe, or a path naming the dog; never a human endpoint.
        assert all(path == "/info/data" or f"/{_DOG}" in path for path in self.ensembl), self.ensembl


def test_direct_catalog_pass_refuses_before_asking_either_host(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dog = _ScoredDog(tmp_path, monkeypatch, authored=True)
    before = _files(dog.spec)
    with pytest.raises(SpeciesMismatch) as refused:
        catalog_terms.prepare_catalog_terms(
            dog.spec,
            spec_genome_build(dog.spec),
            offline=False,
            rederive=True,
            strict=False,
            client=dog.catalog.client,
            mirror=dog.mirror(),
            error=EnrichmentError,
        )
    dog.assert_no_human_source()
    assert refused.value.declined == pass_species.SpeciesDecline(
        pass_name=catalog_terms.prepare_catalog_terms.__name__, source="PGS Catalog", species=9615
    )
    assert _files(dog.spec) == before


@pytest.mark.parametrize("write", [True, False])
@pytest.mark.parametrize("authored", [True, False])
def test_declined_run_asks_no_human_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, write: bool, authored: bool
) -> None:
    """RM685: the decline is decided before the human-only PGS Catalog is asked, not after.

    Online, with the Hub mirror allowed, an allowed run would fetch the bound score's terms. With
    the position authored nothing is asked at all; with an rsID alone only Ensembl's dog is.
    """
    dog = _ScoredDog(tmp_path, monkeypatch, authored=authored)
    before = _files(dog.spec)
    result = enrich(
        dog.spec,
        pgs_client=dog.catalog.client,
        pgs_mirror=dog.mirror(),
        declared_use="non_commercial",
        write=write,
        answer_store=False,
    )
    dog.assert_no_human_source()
    assert result.declined is not None and result.declined.species == 9615
    assert "PGS Catalog" in result.declined.source
    assert not result.catalog_scores
    if authored:
        assert dog.ensembl == [] and result.species_link is None
        assert not result.rows and _files(dog.spec) == before
    else:
        assert result.species_link is not None and result.species_link.outcome == "asked"
        assert {row.rsid for row in result.rows} == {"rs851828354"}
        assert ("resolution.csv" in {path.name for path in _files(dog.spec)}) is write
        assert not (dog.spec / "catalog_score_terms.csv").exists()


def test_cli_on_an_asked_species_says_what_happened(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """RM685 over RM683: the species line names the ask, and the flag's line gives no decline reason.

    The command builds its own Catalog clients, so the two classes it constructs are the recorders.
    """
    dog = _ScoredDog(tmp_path, monkeypatch, authored=False)
    monkeypatch.setattr(catalog_terms, "PgsCatalogClient", lambda: dog.catalog.client)
    monkeypatch.setattr(catalog_terms, "PgsMirrorClient", dog.mirror)
    result = CliRunner().invoke(app, ["enrich", str(dog.spec), "--no-answer-store"])
    assert result.exit_code == 0, result.output
    dog.assert_no_human_source()
    out = result.output.splitlines()
    assert f"Ensembl {_DOG}: asked (module on ROS_Cfam_1.0, served on ROS_Cfam_1.0)" in out
    rows = next(line for line in out if line.startswith("rows: "))
    assert rows.startswith("rows: 1  fully_resolved: True  sources: ["), rows
    assert "declined for species" not in result.output and "nothing needed resolving" not in result.output
    assert "resolution unchanged" not in result.output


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


# 0.14 warned once but still wrote human facts on an animal build. RM706 refuses without
# turning the assembly's taxon into a stated species that would trigger Ensembl placement.
_DOG_ADVICE = "Add 'species: 9615' to module_spec.yaml."


def _unstated_dog(tmp_path: Path) -> Path:
    """The FGF5 dog example with its species lines removed and its `genome_build` kept."""
    spec = tmp_path / "dog"
    shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", spec)
    path = spec / "module_spec.yaml"
    lines = path.read_text().splitlines(keepends=True)
    path.write_text("".join(line for line in lines if not line.startswith(("species:", "species_name:"))))
    assert yaml.safe_load(path.read_text())["genome_build"] == "ROS_Cfam_1.0"
    return spec


def _species_warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        r.getMessage() for r in caplog.records if r.name == pass_species.__name__ and r.levelname == "WARNING"
    ]


@pytest.fixture(scope="module")
def fgf5_snapshot(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A constraint snapshot answering FGF5 with a human row, as the provisioned v4.1 snapshot does."""
    root = tmp_path_factory.mktemp("constraint_fgf5")
    lines = _SLICE.read_text().splitlines(keepends=True)
    assert lines[0].split("\t")[0] == "gene"
    # BRCA1's transcripts under FGF5's symbol: a human gene's constraint, as a symbol lookup returns it.
    fgf5 = ["FGF5" + line.removeprefix("BRCA1") for line in lines[1:] if line.startswith("BRCA1\t")]
    tsv = root / "slice.tsv"
    tsv.write_text("".join([*lines, *fgf5]))
    build_snapshot(tsv, root / "snapshot")
    return root / "snapshot"


def test_unstated_species_refuses_dosage_before_writing(tmp_path: Path) -> None:
    spec = _unstated_dog(tmp_path)
    before = _files(spec)
    with pytest.raises(SpeciesMismatch) as refused:
        enrich_dosage_sensitivity(spec, curation_text=_CURATION_TSV.replace("BRCA1\t672", "FGF5\t2250"))
    assert "dosage (enrich_dosage_sensitivity) uses ClinGen, which covers humans only." in str(refused.value)
    assert _DOG_ADVICE in str(refused.value)
    assert _files(spec) == before


@pytest.mark.parametrize("override", [None, "GRCh38"])
def test_unstated_species_refuses_enrich_without_a_decline(tmp_path: Path, override: str | None) -> None:
    spec = _unstated_dog(tmp_path)
    before = _files(spec)
    with pytest.raises(SpeciesMismatch) as refused:
        enrich(spec, offline=True, genome_build=override)
    assert refused.value.cause == "species_unstated"
    assert refused.value.declined is None
    assert _DOG_ADVICE in str(refused.value)
    assert _files(spec) == before


@pytest.mark.parametrize(
    ("args", "label"),
    [
        (["check-acmg"], "check-acmg (verify_acmg_sf)"),
        (["civic", "citations"], "civic citations (draft_civic_citations)"),
        (["alphagenome", "check", "--threshold", "1"], "alphagenome check (check_variant_impact)"),
    ],
)
def test_unstated_species_refuses_at_the_first_command_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    args: list[str],
    label: str,
) -> None:
    """These commands gate ahead of a pass that gates again. Even the early gate must refuse."""
    spec = _unstated_dog(tmp_path)
    (spec / "variants.csv").unlink()
    before = _files(spec)

    def unexpected_lookup() -> None:
        pytest.fail("looked up the snapshot or client before checking the build")

    monkeypatch.setattr(locations, "resolve_civic_reference", unexpected_lookup)
    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", unexpected_lookup)
    offline = [] if args[0] == "alphagenome" else ["--offline"]
    result = CliRunner().invoke(app, [*args, str(spec), *offline])
    assert result.exit_code == 1, result.output
    assert f"REFUSED: {label} uses " in result.stderr
    assert _DOG_ADVICE in result.stderr
    assert _species_warnings(caplog) == []
    assert _files(spec) == before


def test_unstated_species_command_refuses_without_writing(
    tmp_path: Path, fgf5_snapshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _unstated_dog(tmp_path)
    before = _files(spec)
    result = CliRunner().invoke(
        app, ["gene-metrics", str(spec), "--offline", "--constraint-cache", str(fgf5_snapshot)]
    )
    assert result.exit_code == 1, result.output
    assert (
        "REFUSED: gene-metrics (enrich_gene_metrics) uses gnomAD, which covers humans only." in result.stderr
    )
    assert str(spec / "module_spec.yaml") in result.stderr
    assert (
        "states no species, but its genome_build ROS_Cfam_1.0 is an assembly of NCBI taxon 9615"
        in result.stderr
    )
    assert "(Canis lupus familiaris)." in result.stderr and _DOG_ADVICE in result.stderr
    assert _species_warnings(caplog) == []
    assert _files(spec) == before


@pytest.mark.parametrize("command", ["enrich", "enrich-and-compile"])
def test_unstated_species_stops_enrich_commands(tmp_path: Path, command: str) -> None:
    spec = _unstated_dog(tmp_path)
    before = _files(spec)
    output = [str(tmp_path / "out")] if command == "enrich-and-compile" else []
    result = CliRunner().invoke(app, [command, str(spec), *output, "--offline"])
    assert result.exit_code == 1, result.output
    assert "REFUSED: enrich uses " in result.stderr and _DOG_ADVICE in result.stderr
    assert not (tmp_path / "out").exists()
    assert _files(spec) == before


def test_stated_species_still_refuses_without_the_warning(
    tmp_path: Path, fgf5_snapshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = tmp_path / "dog"
    shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", spec)
    before = _files(spec)
    with caplog.at_level("WARNING"), pytest.raises(SpeciesMismatch, match="stated species 9615"):
        enrich_gene_metrics(spec, offline=True, constraint_cache=fgf5_snapshot)
    assert _species_warnings(caplog) == []
    assert _files(spec) == before


@pytest.mark.parametrize("build", ["GRCh38", "GRCh37", "T2T-CHM13", "NotAnAssembly", None, "[ROS_Cfam_1.0]"])
def test_warn_once_only_for_unverifiable_species(
    tmp_path: Path, snapshot: Path, caplog: pytest.LogCaptureFixture, build: str | None
) -> None:
    spec = _spec(tmp_path, species=None, gene="BRCA1")
    path = spec / "module_spec.yaml"
    text = path.read_text().replace("genome_build: CanFam3.1\n", "")
    path.write_text(text if build is None else text + f"genome_build: {build}\n")
    with caplog.at_level("WARNING"):
        metrics = enrich_gene_metrics(spec, offline=True, constraint_cache=snapshot)
    if build in ASSEMBLIES:
        assert _species_warnings(caplog) == []
    else:
        (warning,) = _species_warnings(caplog)
        assert "The format cannot verify the species for this build" in warning
    assert sidecar_path(spec, "gene_metrics.csv", error=ValueError).is_file()
    assert {row.gene for row in metrics.rows} == {"BRCA1"}


@pytest.mark.parametrize("name", sorted(name for name, c in PASS_SPECIES.items() if c.taxa == {9606}))
def test_every_human_only_pass_refuses_unstated_species_before_reading_tables(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, name: str
) -> None:
    spec = _spec(tmp_path, species=None)
    (spec / "variants.csv").write_text("broken\ninvalid\n")
    before = _files(spec)
    function = _called_passes()[name]
    kwargs = _pass_arguments(spec, name, gene="IGF1")
    with pytest.raises(SpeciesMismatch) as refused:
        function(**kwargs)
    coverage = PASS_SPECIES[name]
    label = coverage.command if coverage.command == name else f"{coverage.command} ({name})"
    assert str(refused.value).startswith(f"{label} uses {coverage.source}, which covers humans only.")
    assert refused.value.cause == "species_unstated"
    assert _DOG_ADVICE in str(refused.value)
    assert refused.value.declined is None
    assert _species_warnings(caplog) == []
    assert _files(spec) == before


@pytest.mark.parametrize("build", sorted(b for b, a in ASSEMBLIES.items() if a.taxon != 9606))
@pytest.mark.parametrize("declaration", ["", "species: null\n"], ids=["absent", "null"])
def test_every_animal_build_names_its_taxon_and_a_name_ncbi_gives_it(
    tmp_path: Path, build: str, declaration: str
) -> None:
    (tmp_path / "module_spec.yaml").write_text(f"genome_build: {build}\n{declaration}")
    with pytest.raises(SpeciesMismatch) as refused:
        pass_species.require_species(tmp_path, pass_name=enrich_gene_metrics.__name__)
    assert refused.value.declined is None
    message = str(refused.value)
    taxon = ASSEMBLIES[build].taxon
    assert any(f"NCBI taxon {taxon} ({name})." in message for name in SPECIES_NAMES[taxon])
    assert f"genome_build {build} is an assembly" in message and f"Add 'species: {taxon}'" in message


@pytest.mark.parametrize("species,build", [(9606, "ROS_Cfam_1.0"), (9615, "GRCh38")])
def test_contradiction_stops_before_any_write(tmp_path: Path, species: int, build: str) -> None:
    spec = _spec(tmp_path, species)
    path = spec / "module_spec.yaml"
    path.write_text(path.read_text().replace("CanFam3.1", build))
    before = _files(spec)
    for run in (enrich_gene_metrics, enrich):
        with pytest.raises(SpeciesDeclarationError) as caught:
            run(spec, offline=True)
        assert "disagrees with genome_build" in str(caught.value)
        assert _files(spec) == before
