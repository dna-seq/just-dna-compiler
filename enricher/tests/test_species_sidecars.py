"""Species review 1. An earlier run's output survives a change of species."""

import csv
import inspect
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from just_dna_compiler.compiler.resolution_step import RESOLUTION_CSV
from just_dna_enricher import pass_species
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesMismatch, require_species
from just_dna_enricher.producers import DERIVED_PRODUCERS
from just_dna_enricher.verification import CHECK_WITNESSES, examples, record_verification, skipped
from just_dna_format.layout import DERIVED_SUBDIR, VERIFICATION_JSON
from just_dna_format.verification import read_verification
from typer.testing import CliRunner

from enricher.tests import test_expression as expr
from enricher.tests import test_gwas_sumstats as stats
from enricher.tests import test_ld_pairs as ld
from enricher.tests import test_opentargets as ot
from enricher.tests.conftest import CheckWalk
from enricher.tests.test_pass_species import _EXAMPLES, _called_passes, _files, _pass_arguments, _spec
from enricher.tests.test_pass_species import fgf5_snapshot as fgf5_snapshot

_HUMAN_ONLY = sorted(name for name, coverage in PASS_SPECIES.items() if coverage.taxa == {9606})


@pytest.fixture(scope="module")
def outputs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Supplement the reference examples with real writer output for tables no example carries."""
    root = tmp_path_factory.mktemp("human")
    hfe = shutil.copytree(ot.MODULE, root / "hfe")
    ot._place(hfe, ot.LEAD_ROW)
    ot.enrich_opentargets(hfe, snapshot=ot.SLICE)
    apoe = stats._spec(root)
    host = stats._Host({stats._SSF: stats._record(stats._SSF)}, {stats._SSF: stats._ssf_files()})
    stats.enrich_gwas_summary_stats(apoe, [stats._SSF], client=stats._client(host))
    pairs = ld._spec(root, ld._ONE_EUR_STUDY)
    service = ld._Ensembl({"/ld/human/pairwise/rs4970836/rs646776": [ld._json(200, ld._EUR)]})
    ld.enrich_ld_pairs(pairs, client=ld._client(service))
    expression = expr._spec(root / "expression")
    expr._run(expression, expr._Stub((expr._score(26090000),)))
    files = {}
    for table in DERIVED_PRODUCERS:
        candidates = sorted(root.rglob(table)) + sorted(_EXAMPLES.rglob(table))
        files[table] = next(path for path in candidates if _rows(path))
    spec = _spec(root, species=9606)
    record_verification(
        [skipped(check, "offline") for check in sorted(CHECK_WITNESSES)], spec, error=EnrichmentError
    )
    files[VERIFICATION_JSON] = spec / VERIFICATION_JSON
    return files


def _rows(path: Path) -> int:
    with path.open(newline="") as stream:
        return sum(1 for _ in csv.DictReader(stream))


@pytest.mark.parametrize("name", _HUMAN_ONLY)
@pytest.mark.parametrize("species", [9615, None])
def test_refusal_names_only_this_pass_outputs(
    tmp_path: Path,
    outputs: dict[str, Path],
    name: str,
    species: int | None,
    checks_written_in: Callable[[list[Path]], CheckWalk],
) -> None:
    spec = _spec(tmp_path, species=9606)
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text().replace("CanFam3.1", "GRCh38"))
    directory = spec if species is None else spec / DERIVED_SUBDIR
    directory.mkdir(exist_ok=True)
    for table, source in outputs.items():
        shutil.copyfile(source, directory / table)
    _spec(spec, species=species)
    before = _files(spec)
    function = _called_passes()[name]
    # A stated taxon declines the human chain inside enrich and can continue with animal placement.
    with pytest.raises(SpeciesMismatch) as refused:
        if function is enrich and species is not None:
            require_species(spec, pass_name=name)
        else:
            function(**_pass_arguments(spec, name, gene="IGF1"))
    assert _files(spec) == before
    message = str(refused.value)
    # The two nested calls share a CLI command with their caller, but only the Catalog
    # helper prepares a table. Mint updates placements in place without producing them.
    producers = [
        p
        for group in DERIVED_PRODUCERS.values()
        for p in group
        if p.command == PASS_SPECIES[name].command
        and (name != "prepare_catalog_terms" or p.module == "catalog_terms")
        and name != "model_frequencies"
    ]
    tables = {p.table for p in producers}
    if name == "vrs_mint_":
        tables.add(RESOLUTION_CSV)
    checks = {check for p in producers for check in p.checks}
    if not producers:
        checks.update(checks_written_in([Path(inspect.getfile(function))]).names)
    records = [r for r in read_verification(outputs[VERIFICATION_JSON]).records if r.check in checks]
    assert {r.check for r in records} == checks
    expected = {table: _rows(outputs[table]) for table in tables}
    if records:
        expected[VERIFICATION_JSON] = len(records)
    details = []
    for table, count in sorted(expected.items()):
        unit = "record" if table == VERIFICATION_JSON else "row"
        relative = (directory / table).relative_to(spec)
        details.append(f"{relative} ({count} {unit}{'' if count == 1 else 's'})")
    assert {table for table in outputs if table in message} == {
        table for table in expected if table in examples(details)
    }
    if expected:
        assert examples(details) in message
        assert f"{len(expected)} existing sidecar" in message
        assert "Delete files from human runs before compiling." in message
    if RESOLUTION_CSV in tables:
        assert "Preserve manual and animal placements first." in message
    if records:
        assert "The record count covers only this pass." in message
        assert "Deleting the attestation also clears other checks and closure." in message
    # Matching counts alone could hide a check attributed to the wrong pass.
    assert pass_species._pass_outputs(name)[1] == checks


@pytest.mark.parametrize("content", [b"", b"gene,source\r\n", b"gene,source\n\xff"])
def test_no_count_leaves_the_refusal_unchanged(tmp_path: Path, content: bytes) -> None:
    spec = _spec(tmp_path)
    with pytest.raises(SpeciesMismatch) as absent:
        enrich_gene_metrics(spec, offline=True)
    (spec / "gene_metrics.csv").write_bytes(content)
    with pytest.raises(SpeciesMismatch) as present:
        enrich_gene_metrics(spec, offline=True)
    assert (
        str(absent.value) == "gene-metrics (enrich_gene_metrics) cannot use gnomAD for stated species 9615."
    )
    assert str(present.value) == str(absent.value)


def test_cli_names_the_constraint_written_before_the_author_stated_dog(
    tmp_path: Path, fgf5_snapshot: Path
) -> None:
    spec = _spec(tmp_path, species=9606, gene="FGF5")
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text().replace("CanFam3.1", "GRCh38"))
    result = enrich_gene_metrics(spec, offline=True, constraint_cache=fgf5_snapshot)
    assert {row.gene for row in result.rows} == {"FGF5"}
    _spec(spec, species=9615, gene="FGF5")
    before = _files(spec)
    refused = CliRunner().invoke(app, ["gene-metrics", str(spec), "--offline"])
    assert refused.exit_code == 1 and "REFUSED: gene-metrics" in refused.stderr
    assert f"gene_metrics.csv ({len(result.rows)} row" in refused.stderr
    assert "Delete files from human runs before compiling." in refused.stderr
    assert _files(spec) == before


def test_another_pass_attestation_does_not_change_the_refusal(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    with pytest.raises(SpeciesMismatch) as absent:
        require_species(spec, pass_name="verify_acmg_sf")
    record_verification([skipped("literature_coverage", "offline")], spec, error=EnrichmentError)
    with pytest.raises(SpeciesMismatch) as unrelated:
        require_species(spec, pass_name="verify_acmg_sf")
    assert str(unrelated.value) == str(absent.value)


def test_colliding_copies_cannot_mask_the_species_refusal(tmp_path: Path, outputs: dict[str, Path]) -> None:
    spec = _spec(tmp_path)
    (spec / DERIVED_SUBDIR).mkdir()
    for directory in (spec, spec / DERIVED_SUBDIR):
        shutil.copyfile(outputs["gene_metrics.csv"], directory / "gene_metrics.csv")
    with pytest.raises(SpeciesMismatch) as collision:
        enrich_gene_metrics(spec, offline=True)
    assert "stated species 9615" in str(collision.value)
    assert "gene_metrics.csv" not in str(collision.value)
