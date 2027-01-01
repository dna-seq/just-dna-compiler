"""Species review 1. An earlier run's output survives a change of species."""

import csv
import inspect
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.resolution_step import RESOLUTION_CSV
from just_dna_enricher import pass_species
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentError, enrich, spec_genome_build
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesMismatch, require_species
from just_dna_enricher.producers import ALL_PRODUCER_SOURCES, DERIVED_PRODUCERS
from just_dna_enricher.verification import CHECK_WITNESSES, examples, record_verification, skipped
from just_dna_format import spelling
from just_dna_format.layout import DERIVED_SUBDIR, VERIFICATION_JSON
from just_dna_format.verification import read_verification
from typer.testing import CliRunner

from enricher.tests import test_clingen as dosage
from enricher.tests import test_ensembl_species as animal
from enricher.tests import test_expression as expr
from enricher.tests import test_gene_validity as validity
from enricher.tests import test_gwas_sumstats as stats
from enricher.tests import test_ld_pairs as ld
from enricher.tests import test_opentargets as ot
from enricher.tests.conftest import CheckWalk
from enricher.tests.test_pass_species import _EXAMPLES, _called_passes, _files, _pass_arguments, _spec
from enricher.tests.test_pass_species import fgf5_snapshot as fgf5_snapshot
from enricher.tests.test_pass_species import snapshot as snapshot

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
    assert "existing sidecar" not in str(refused.value)
    assert "Delete files" not in str(refused.value)
    advice = refused.value.advice
    # Nested calls share a CLI command with their caller, but only the Catalog
    # helper prepares a table. Mint updates placements in place without producing them.
    producers = [
        p
        for group in DERIVED_PRODUCERS.values()
        for p in group
        if p.command == PASS_SPECIES[name].command
        and (name != "prepare_catalog_terms" or p.module == "catalog_terms")
        and name not in {"model_frequencies", "check_module_names", "check_names"}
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
    assert {table for table in outputs if table in advice} == {
        table for table in expected if table in examples(details)
    }
    if expected:
        assert examples(details) in advice
        assert f"{len(expected)} existing sidecar" in advice
        assert "Delete files from human runs before compiling." in advice
    else:
        assert advice == ""
    if RESOLUTION_CSV in tables:
        assert "Preserve manual and animal placements first." in advice
    if records:
        assert "The record count covers only this pass." in advice
        assert "Deleting the attestation also clears other checks and closure." in advice
    if function is enrich and species is None:
        # Here enrich really stops at the gate. The author gets both parts, once.
        result = CliRunner().invoke(app, [PASS_SPECIES[name].command, str(spec), "--offline"])
        assert result.exit_code == 1
        assert result.stderr.splitlines() == [f"REFUSED: {refused.value} {advice}"]
        assert _files(spec) == before
    # Matching counts alone could hide a check attributed to the wrong pass.
    assert pass_species._pass_outputs(name)[1] == checks


@pytest.mark.parametrize("strict", [False, True])
def test_declining_human_links_never_advises_deleting_dog_placements(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, strict: bool
) -> None:
    spec = shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", tmp_path / "dog")
    variants = spec / "variants.csv"
    with variants.open(newline="") as stream:
        (variant,) = csv.DictReader(stream)
    rsid = variant["rsid"]
    build = spec_genome_build(spec)
    if strict:
        # A recorded miss keeps the rsID out of the Ensembl worklist. Without authored
        # coordinates the plain decline must then report the unresolved subject.
        with variants.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(variant))
            writer.writeheader()
            writer.writerow(dict(variant, chrom="", start="", ref="", alts=""))
        row = f"{rsid},{rsid},,,,,{build},0,manual,not_found"
    else:
        row = (
            f"{rsid},{rsid},{variant['chrom']},{variant['start']},{variant['ref']},"
            f"{variant['alts']},{build},0,manual,resolved"
        )
    (spec / RESOLUTION_CSV).write_text(
        f"variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status\n{row}\n"
    )
    before = _files(spec)
    if strict:
        with pytest.raises(EnrichmentError, match="unresolved for this species") as refused:
            enrich(spec, offline=True, write=False, mode="strict")
        assert rsid in str(refused.value) and "stated species 9615" in str(refused.value)
        assert "Delete files" not in str(refused.value)
    else:
        result = enrich(spec, offline=True, write=False)
        assert {(r.rsid, r.source) for r in result.rows} == {(rsid, "manual")}
    assert "Resolver declined human links." in caplog.text
    assert "Delete files" not in caplog.text
    assert _files(spec) == before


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
    assert present.value.advice == absent.value.advice == ""


@pytest.mark.parametrize("species", [9615, None])
def test_cli_names_the_constraint_written_before_the_author_stated_dog(
    tmp_path: Path, fgf5_snapshot: Path, species: int | None
) -> None:
    spec = _spec(tmp_path, species=9606, gene="FGF5")
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text().replace("CanFam3.1", "GRCh38"))
    result = enrich_gene_metrics(spec, offline=True, constraint_cache=fgf5_snapshot)
    assert {row.gene for row in result.rows} == {"FGF5"}
    _spec(spec, species=species, gene="FGF5")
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
    assert unrelated.value.advice == absent.value.advice == ""


def test_colliding_copies_cannot_mask_the_species_refusal(tmp_path: Path, outputs: dict[str, Path]) -> None:
    spec = _spec(tmp_path)
    (spec / DERIVED_SUBDIR).mkdir()
    for directory in (spec, spec / DERIVED_SUBDIR):
        shutil.copyfile(outputs["gene_metrics.csv"], directory / "gene_metrics.csv")
    with pytest.raises(SpeciesMismatch) as collision:
        enrich_gene_metrics(spec, offline=True)
    assert "stated species 9615" in str(collision.value)
    assert "gene_metrics.csv" not in str(collision.value)
    assert collision.value.advice == ""


_CODE = "derived_rows_of_another_species"
_WRITERS = [
    producer
    for group in DERIVED_PRODUCERS.values()
    for producer in group
    if producer.command in {PASS_SPECIES[name].command for name in _HUMAN_ONLY}
]


def test_coverage_matches_producers() -> None:
    assert {source for source, taxa in spelling.SOURCE_TAXA.items() if taxa == {9606}} == {
        source for producer in _WRITERS for source in producer.sources
    }
    assert set(spelling.SOURCE_TAXA) == ALL_PRODUCER_SOURCES


@pytest.mark.parametrize("table", sorted({p.table for p in _WRITERS}))
def test_earlier_human_facts_warn_on_dog(tmp_path: Path, outputs: dict[str, Path], table: str) -> None:
    spec = validity._spec(tmp_path, ["RYR1"])
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text() + "species: 9606\n")
    shutil.copyfile(outputs[table], spec / table)
    with outputs[table].open() as stream:
        rows = list(csv.DictReader(stream))
    if "source" not in rows[0]:
        shutil.copyfile(_EXAMPLES / "pathogenic_clinvar" / "licensing.csv", spec / "sources.csv")
    human = validate_spec(spec)
    assert human.valid and _CODE not in human.warnings_summary
    config.write_text(config.read_text().replace("GRCh38", "CanFam3.1").replace("9606", "9615"))
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid, checked.errors
    assert compiled.success, compiled.errors
    for result in (checked, compiled):
        assert result.warnings_summary.get(_CODE) == 1
        (message,) = [w for w in result.warnings if "derived rows of another species" in w]
        assert table in message and "9615" in message
        if "source" in rows[0]:
            assert any((r.get("authority") or r["source"]) in message for r in rows if r["source"])
        else:
            assert "clinvar" in message and "pubmind" in message and "ensembl" not in message


@pytest.mark.parametrize("strict", [False, True])
def test_species_warning_survives_reverse(tmp_path: Path, strict: bool, fgf5_snapshot: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", tmp_path / "spec")
    config = spec / "module_spec.yaml"
    original = config.read_text()
    human = yaml.safe_load(original)
    human.pop("species_name")
    human.update(species=9606, genome_build="GRCh38")
    config.write_text(yaml.safe_dump(human))
    enrich_gene_metrics(spec, offline=True, constraint_cache=fgf5_snapshot)
    config.write_text(original)
    checked = validate_spec(spec, strict=strict)
    first = compile_module(spec, tmp_path / "out", strict=strict)
    assert first.success and first.manifest, first.errors
    reverse_module(tmp_path / "out", tmp_path / "rev")
    again = compile_module(tmp_path / "rev", tmp_path / "again", strict=strict)
    assert again.success and again.manifest, again.errors
    assert first.manifest.artifact.digest == again.manifest.artifact.digest
    for result in (checked, first.manifest.compilation, again.manifest.compilation):
        assert result.warnings_summary.get(_CODE) == 1
        assert any("gene_metrics.csv" in w and "gnomad" in w and "9615" in w for w in result.warnings)


@pytest.mark.parametrize("source,build", [("manual", "CanFam3.1"), ("gnomad", "ros_cfam_1.0")])
def test_unknown_species_or_source_withholds(tmp_path: Path, source: str, build: str) -> None:
    spec = _spec(tmp_path, species=None)
    shutil.copyfile(_EXAMPLES / "grch37_build" / "studies.csv", spec / "studies.csv")
    path = spec / "module_spec.yaml"
    path.write_text(path.read_text().replace("CanFam3.1", build))
    metrics = (_EXAMPLES / "hboc_palb2" / "gene_metrics.csv").read_text()
    (spec / "gene_metrics.csv").write_text(metrics.replace(",gnomad,", f",{source},"))
    (spec / "sources.csv").write_text("source,layer\ngnomad,gene_metrics\n")
    result = validate_spec(spec)
    assert result.valid and _CODE not in result.warnings_summary


def test_shared_tables_report_each_writer_once(tmp_path: Path, snapshot: Path) -> None:
    spec = validity._spec(tmp_path, ["BRCA1", "RYR1", "HTT"])
    config = spec / "module_spec.yaml"
    config.write_text(config.read_text() + "species: 9606\n")
    enrich_gene_metrics(spec, offline=True, constraint_cache=snapshot)
    dosage.enrich_dosage_sensitivity(spec, curation_text=dosage._CURATION_TSV)
    validity.enrich_gene_validity(spec, export_text=validity._CLINGEN_CSV)
    validity.enrich_gene_validity(spec, source="gencc", export_text=validity._GENCC_CSV)
    validity.enrich_strchive_validity(
        spec, catalogue=_EXAMPLES.parent / "assets" / "strchive_loci_slice.json", offline=True
    )
    config.write_text(config.read_text().replace("GRCh38", "CanFam3.1").replace("9606", "9615"))
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    tables = {"gene_metrics.csv", "gene_validity.csv"}
    assert result.warnings_summary[_CODE] == len(tables)
    for table in tables:
        expected = {source for p in _WRITERS if p.table == table for source in p.sources}
        (warning,) = [w for w in result.warnings if table in w and "derived rows of another species" in w]
        assert all(source in warning for source in expected)


def test_ensembl_placement_uses_the_rows_assembly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    animal._install(monkeypatch, animal._ensembl({"rs851828354": animal._FGF5}))
    spec = animal._spec(tmp_path)
    shutil.copyfile(_EXAMPLES / "fgf5_dog_long_hair" / "studies.csv", spec / "studies.csv")
    placement = enrich(spec)
    assert {r.authority for r in placement.rows} == {"ensembl"}
    checked = validate_spec(spec)
    assert checked.valid and _CODE not in checked.warnings_summary


@pytest.mark.parametrize("authority", ["dbsnp", ""])
def test_dbsnp_placement_on_dog_needs_a_known_authority(tmp_path: Path, authority: str) -> None:
    spec = shutil.copytree(_EXAMPLES / "fgf5_dog_long_hair", tmp_path / "spec")
    with (_EXAMPLES / "hfe_hemochromatosis" / RESOLUTION_CSV).open(newline="") as stream:
        row = next(csv.DictReader(stream))
    assert (row["genome_build"], row["source"]) == ("GRCh38", "cache")
    row.update(authority=authority, source_release="")
    with (spec / RESOLUTION_CSV).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row.keys())
        writer.writeheader()
        writer.writerow(row)

    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid, checked.errors
    assert compiled.success, compiled.errors
    for result in (checked, compiled):
        if authority:
            assert result.warnings_summary.get(_CODE) == 1
            assert any("resolution.csv" in w and authority in w and "9615" in w for w in result.warnings)
        else:
            assert _CODE not in result.warnings_summary
