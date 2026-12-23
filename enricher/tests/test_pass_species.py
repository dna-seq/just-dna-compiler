"""RM667. Species coverage belongs to the pass even when called without Typer."""

import ast
import importlib
import inspect
from collections.abc import Callable
from functools import cache
from pathlib import Path

import just_dna_enricher.cli as cli
import pytest
from just_dna_enricher.cli import alphagenome_commands, app
from just_dna_enricher.clingen import enrich_dosage_sensitivity, parse_curation_list
from just_dna_enricher.constraint_build import build_snapshot
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.literature import enrich_literature
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesMismatch
from just_dna_format.layout import SOURCES_CSV, sidecar_spellings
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
    assert "gene-metrics" in result.output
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
    assert "resolution unchanged" in result.output
    assert (caplog.text + result.output).count("species 9615") == 1


@cache
def _called_passes() -> dict[str, Callable[..., object]]:
    """Follow positional and keyword spec arguments, including local and renamed imports."""
    found: dict[str, Callable[..., object]] = {}
    for path in sorted(Path(cli.__file__).parent.rglob("*.py")):
        tree = ast.parse(path.read_text())
        imports = {
            alias.asname or alias.name: (node.module, alias.name)
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.startswith("just_dna_enricher")
            for alias in node.names
        }
        modules = {
            alias.asname or alias.name: alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
            if alias.name.startswith("just_dna_enricher")
        }
        for fn in tree.body:
            if not isinstance(fn, ast.FunctionDef) or not any(
                isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "command"
                for d in fn.decorator_list
            ):
                continue
            specs = {a.arg for a in fn.args.args + fn.args.kwonlyargs if a.arg in {"spec", "spec_dir"}}
            if not specs:
                continue
            calls = set()
            for call in ast.walk(fn):
                if not isinstance(call, ast.Call):
                    continue
                args = [*call.args, *(kw.value for kw in call.keywords)]
                if not any(isinstance(arg, ast.Name) and arg.id in specs for arg in args):
                    continue
                if isinstance(call.func, ast.Name) and call.func.id in imports:
                    module, name = imports[call.func.id]
                elif isinstance(call.func, ast.Attribute):
                    base = ast.unparse(call.func.value)
                    if base in modules:
                        module = modules[base]
                    elif base in imports:
                        module = ".".join(imports[base])
                    else:
                        continue
                    name = call.func.attr
                else:
                    continue
                if not name.startswith("_"):
                    function = getattr(importlib.import_module(module), name)
                    if name in found:
                        assert found[name] is function, f"two public passes share {name}"
                    found[name] = function
                    calls.add(name)
            # A command doing its own work (vrs mint) has no pass behind it.
            if not any(PASS_SPECIES[name].command for name in calls if name in PASS_SPECIES):
                found[fn.name] = getattr(importlib.import_module(f"{cli.__name__}.{path.stem}"), fn.name)
    return found


def test_every_cli_pass_declares_species() -> None:
    assert _called_passes().keys() == PASS_SPECIES.keys()
    assert {coverage.taxa for coverage in PASS_SPECIES.values()} == {None, frozenset({9606})}


@pytest.mark.parametrize(
    "name",
    [name for name, coverage in PASS_SPECIES.items() if coverage.taxa is not None and name != "enrich"],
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


def test_unreadable_declaration_is_not_an_absent_one(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "module_spec.yaml").write_text("species: [")
    result = CliRunner().invoke(app, ["gene-metrics", str(spec), "--offline"])
    assert result.exit_code == 1
    assert "Cannot read species from" in result.output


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
