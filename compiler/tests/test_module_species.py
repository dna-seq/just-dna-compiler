"""RM652. A species statement travels through the artifact. A build inference never does."""

import json
import shutil
from pathlib import Path

import polars as pl
import pytest
import yaml
from just_dna_compiler.compiler import (
    compile_module,
    content_signature,
    load_spec,
    load_spec_variants,
    reverse_module,
    spec_tables,
    validate_spec,
)
from just_dna_format import integrity, manifest, spelling
from just_dna_format.base import coordinate_key, field_vocabularies
from just_dna_format.manifest import ModuleManifest, read_manifest
from just_dna_format.release_records import release_version
from pydantic import ValidationError

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_UNKNOWN = "unknown_genome_build"


def _spec(path: Path, **fields: object) -> Path:
    shutil.copytree(_EXAMPLES / "grch37_build", path)
    file = path / "module_spec.yaml"
    data = yaml.safe_load(file.read_text())
    data.pop("species", None)
    data.update(fields)
    file.write_text(yaml.safe_dump(data, sort_keys=False))
    return path


def _compile(spec: Path, output: Path) -> ModuleManifest:
    compiled = compile_module(spec, output)
    if not compiled.success or compiled.manifest is None:
        pytest.fail(str(compiled.errors))
    return compiled.manifest


@pytest.fixture(scope="module")
def compiled_example(tmp_path_factory: pytest.TempPathFactory) -> ModuleManifest:
    return _compile(_EXAMPLES / "grch37_build", tmp_path_factory.mktemp("artifact"))


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"species": 0}, "greater than 0"),
        ({"species": -1}, "greater than 0"),
        ({"species": True}, "valid integer"),
        ({"species": 1.5}, "valid integer"),
        ({"species": "9606"}, "valid integer"),
        ({"species": None, "species_name": "Homo sapiens"}, "species_name requires species"),
        *[
            ({"species": 9606, "species_name": label}, "species_name must")
            for label in (
                "homo sapiens",
                "Homo Sapiens",
                "Homo",
                "Homo  sapiens",
                "Homo sapiens ",
                "Canis lupus Familiaris",
                "Canis lupus familiaris dog",
            )
        ],
    ],
)
def test_both_models_refuse_malformed_statements(
    compiled_example: ModuleManifest, fields: dict[str, object], message: str
) -> None:
    spec = load_spec(_EXAMPLES / "grch37_build" / "module_spec.yaml")
    for model in (spec, compiled_example):
        with pytest.raises(ValidationError, match=message):
            type(model).model_validate({**model.model_dump(), **fields})


@pytest.mark.parametrize("model_kind", ["spec", "manifest"])
@pytest.mark.parametrize("species,error_type", [("9615", "int_type"), (0, "greater_than")])
def test_invalid_species_is_not_reported_as_missing(
    compiled_example: ModuleManifest, model_kind: str, species: object, error_type: str
) -> None:
    spec = load_spec(_EXAMPLES / "fgf5_dog_long_hair" / "module_spec.yaml")
    model = spec if model_kind == "spec" else compiled_example
    fields = {**model.model_dump(), "species": species, "species_name": "Canis familiaris"}
    with pytest.raises(ValidationError) as caught:
        type(model).model_validate(fields, strict=True)
    assert {(e["loc"], e["type"]) for e in caught.value.errors()} == {(("species",), error_type)}


def test_label_still_requires_an_id_when_species_is_omitted(compiled_example: ModuleManifest) -> None:
    spec = load_spec(_EXAMPLES / "fgf5_dog_long_hair" / "module_spec.yaml")
    for model in (spec, compiled_example):
        fields = model.model_dump(exclude={"species"})
        with pytest.raises(ValidationError, match="species_name requires species") as caught:
            type(model).model_validate({**fields, "species_name": spec.species_name})
        assert {e["loc"] for e in caught.value.errors()} == {("species_name",)}


@pytest.mark.parametrize("name", ["Canis lupus familiaris", "Canis familiaris", "Canis latrans"])
def test_matching_or_unknown_label_round_trips(tmp_path: Path, name: str) -> None:
    spec = _spec(tmp_path / "spec", genome_build="CanFam3.1", species=9615, species_name=name)
    first = _compile(spec, tmp_path / "out")
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert first.species_name == second.species_name == name
    assert first.content_signature == second.content_signature
    assert first.artifact.digest == second.artifact.digest


@pytest.mark.parametrize(
    "name,taxon",
    [
        ("Homo sapiens", 9606),
        ("Canis lupus familiaris", 9615),
        ("Canis familiaris", 9615),
        ("Felis catus", 9685),
        ("Bos taurus", 9913),
        ("Equus caballus", 9796),
        ("Mus musculus", 10090),
    ],
)
def test_known_label_contradicts_another_id(
    tmp_path: Path, compiled_example: ModuleManifest, name: str, taxon: int
) -> None:
    build = "CanFam3.1" if taxon != 9615 else "GRCh37"
    stated = spelling.ASSEMBLIES[build].taxon
    spec = _spec(tmp_path / "spec", genome_build=build, species=stated, species_name=name)
    result = compile_module(spec, tmp_path / "out")
    assert not result.success and not (tmp_path / "out").exists()
    assert result.errors == validate_spec(spec).errors
    (error,) = result.errors
    assert all(part in error for part in ("species_name", name, str(taxon), f"species {stated}"))
    with pytest.raises(ValidationError, match="species_name"):
        ModuleManifest.model_validate(
            {**compiled_example.model_dump(), "genome_build": build, "species": stated, "species_name": name}
        )


@pytest.mark.parametrize("strict", [False, True])
def test_shared_refusal_writes_nothing(tmp_path: Path, strict: bool) -> None:
    spec = _spec(tmp_path / "spec", species=9615)
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert not checked.valid and not compiled.success
    assert not (tmp_path / "out").exists()
    assert checked.errors == compiled.errors
    assert any("species 9615 disagrees with genome_build 'GRCh37'" in e for e in checked.errors)
    assert str(spelling.ASSEMBLIES["GRCh37"].taxon) in checked.errors[0]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("species", [None, 9615])
def test_unknown_build_is_never_a_refusal(tmp_path: Path, strict: bool, species: int | None) -> None:
    fields = {} if species is None else {"species": species}
    spec = _spec(tmp_path / "spec", genome_build="unlisted", **fields)
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and compiled.success, (checked.errors, compiled.errors)
    saved = read_manifest(tmp_path / "out" / "manifest.json")
    for result in (checked, compiled, saved.compilation):
        assert result.warnings_summary[_UNKNOWN] == 1
        warnings = [w for w in result.warnings if "unknown genome_build 'unlisted'" in w]
        assert len(warnings) == 1
        assert f"Known spellings ({len(spelling.ASSEMBLIES)})" in warnings[0]
        assert ", ".join(sorted(spelling.ASSEMBLIES)) in warnings[0]
        assert "did you mean" not in warnings[0]
    saved.compilation.compiler_version = "0.14.0"
    answer = manifest.module_species(saved)
    assert (answer.species, answer.source) == (species, "unknown" if species is None else "stated")


def test_known_builds_and_exact_spelling(tmp_path: Path) -> None:
    for build, assembly in spelling.ASSEMBLIES.items():
        spec = _on_contig(tmp_path / build, build, "X", None)
        assert _UNKNOWN not in validate_spec(spec).warnings_summary
        saved = _compile(spec, tmp_path / f"out-{build}")
        assert _UNKNOWN not in saved.compilation.warnings_summary
        saved.compilation.compiler_version = "just-dna-compiler 0.14.0"
        answer = manifest.module_species(saved)
        assert (answer.species, answer.source) == (assembly.taxon, "genome_build")
        assert saved.species is None


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("build", ["GRCh37", "CanFam3.1", "unlisted"])
def test_missing_species_advises_when_to_close_again(tmp_path: Path, build: str, strict: bool) -> None:
    spec = _spec(tmp_path / "spec", genome_build=build)
    advice = (
        "Add the NCBI taxon id of your organism."
        if build == "unlisted"
        else f"Add 'species: {spelling.ASSEMBLIES[build].taxon}' or the NCBI taxon id for your organism."
    )
    expected = (
        f"module_spec.yaml: missing species. {advice} "
        "If the module was closed, run 'close' again after the edit."
    )
    if build == "GRCh37":
        expected += " A module published before 0.14 needs no edit because it already reads as human."
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and compiled.success, (checked.errors, compiled.errors)
    saved = read_manifest(tmp_path / "out" / "manifest.json")
    for report in (checked, compiled, saved.compilation):
        assert expected in report.warnings


def test_unknown_build_suggests_case_match_first(tmp_path: Path) -> None:
    report = validate_spec(_spec(tmp_path / "alias", genome_build="grch38"))
    assert _UNKNOWN in report.warnings_summary
    assert any(
        "unknown genome_build 'grch38', did you mean 'GRCh38'? Known spellings" in w for w in report.warnings
    )


def test_species_source_is_closed(compiled_example: ModuleManifest) -> None:
    answer = manifest.module_species(compiled_example)
    marker = field_vocabularies(type(answer))["source"]
    assert marker["closed"] and set(marker["options"]) == {
        "stated",
        "pre_0_14_default",
        "genome_build",
        "unknown",
    }
    with pytest.raises(ValidationError):
        type(answer).model_validate({**answer.model_dump(), "source": "guessed"})


def test_identity_prices_only_the_stated_id(tmp_path: Path) -> None:
    plain = _spec(tmp_path / "plain")
    stated = _spec(tmp_path / "stated", species=9606)
    labelled = _spec(tmp_path / "labelled", species=9606, species_name="Homo sapiens")
    tables, build = spec_tables(plain)
    legacy = integrity.content_signature(tables, build)
    assert content_signature(plain) == legacy
    assert content_signature(stated) == legacy
    assert content_signature(stated) == content_signature(labelled)
    assert content_signature(stated) == integrity.content_signature(tables, build, species=9606)
    compiled = [_compile(p, tmp_path / f"out-{p.name}") for p in (plain, stated, labelled)]
    assert [m.content_signature for m in compiled] == [
        legacy,
        content_signature(stated),
        content_signature(labelled),
    ]
    assert {m.artifact.digest for m in compiled} == {compiled[0].artifact.digest}


@pytest.mark.parametrize("fields", [{}, {"species": 9606}, {"species": 9606, "species_name": "Homo sapiens"}])
def test_species_round_trip(tmp_path: Path, fields: dict[str, object]) -> None:
    spec = _spec(tmp_path / "spec", **fields)
    first = _compile(spec, tmp_path / "out")
    file = tmp_path / "out" / "manifest.json"
    raw = json.loads(file.read_bytes())
    assert {k: raw[k] for k in ("species", "species_name") if k in raw} == fields
    assert "license" in raw and raw["license"] is None
    assert read_manifest(file) == first
    reverse_module(file.parent, tmp_path / "rev")
    reverse = (tmp_path / "rev" / "module_spec.yaml").read_bytes()
    original = yaml.safe_load((spec / "module_spec.yaml").read_text())
    original["module"]["icon_set"] = first.display.icon_set
    assert reverse == yaml.dump(original, sort_keys=False, allow_unicode=True).encode()
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert (second.species, second.species_name) == (fields.get("species"), fields.get("species_name"))
    assert second.artifact.digest == first.artifact.digest
    assert second.content_signature == first.content_signature
    if fields:
        answer = manifest.module_species(second)
        assert (answer.species, answer.source) == (fields["species"], "stated")


@pytest.mark.parametrize("stated", [False, True])
def test_injected_authority_keys_keep_the_unstamped_identity(tmp_path: Path, stated: bool) -> None:
    fields = {"species": 9606} if stated else {}
    spec = _spec(tmp_path / "spec", **fields)
    clean = content_signature(spec)
    path = spec / "module_spec.yaml"
    data = yaml.safe_load(path.read_bytes())
    data["module"]["namespace"] = "curator"
    path.write_text(yaml.safe_dump(data))
    # RM664: the compile hashes under the config it validated after stripping, so a registry key
    # moves neither the digest nor, with RM652, the stated species. Reverse drops the key again.
    result = compile_module(spec, tmp_path / "out", authority_keys={"namespace"})
    if not result.success or result.manifest is None:
        pytest.fail(str(result.errors))
    assert result.manifest.content_signature == clean
    reverse_module(tmp_path / "out", tmp_path / "rev")
    assert content_signature(tmp_path / "rev") == clean


def test_unknown_empty_build_stays_unknown_on_reverse(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", genome_build="", species=9615)
    first = _compile(spec, tmp_path / "out")
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert first.genome_build == second.genome_build == ""
    assert first.species == second.species == 9615
    assert first.content_signature == second.content_signature
    assert first.artifact.digest == second.artifact.digest


def test_empty_build_cannot_become_a_human_inference(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", genome_build="")
    first = _compile(spec, tmp_path / "out")
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert first.genome_build == second.genome_build == ""
    assert first.content_signature == second.content_signature
    second.compilation.compiler_version = "0.14.0"
    assert manifest.module_species(second).source == "unknown"


@pytest.mark.parametrize(
    "version", [None, "", "   ", "0.9.0", "just-dna-compiler 0.13.99", "0.14.0", "1.0.0"]
)
@pytest.mark.parametrize("build", ["CanFam3.1", "unlisted"])
def test_species_precedence(compiled_example: ModuleManifest, version: str | None, build: str) -> None:
    module = compiled_example.model_copy(deep=True, update={"genome_build": build, "species": None})
    module.compilation.compiler_version = version
    answer = manifest.module_species(module)
    if version in {"0.14.0", "1.0.0"}:
        expected = (9615, "genome_build") if build == "CanFam3.1" else (None, "unknown")
    else:
        expected = (9606, "pre_0_14_default")
    assert (answer.species, answer.source) == expected
    stated = manifest.module_species(module.model_copy(update={"species": 9615}))
    assert (stated.species, stated.source) == (9615, "stated")


@pytest.mark.parametrize("suffix", ["a1", "b2", "rc1", ".dev2", "rc1.dev2"])
def test_only_species_uses_the_release_of_a_prerelease(compiled_example: ModuleManifest, suffix: str) -> None:
    module = compiled_example.model_copy(deep=True, update={"genome_build": "CanFam3.1", "species": None})
    stamp = f"just-dna-compiler 0.14.0{suffix}"
    module.compilation.compiler_version = stamp
    answer = manifest.module_species(module)
    assert (answer.species, answer.source) == (spelling.ASSEMBLIES[module.genome_build].taxon, "genome_build")
    with pytest.raises(ValueError) as caught:
        release_version(stamp)
    assert repr(stamp) in str(caught.value)


@pytest.mark.parametrize(
    "stamp",
    [
        "just-dna-compiler unknown",
        "just-dna-compiler 0.14.0.post1",
        "just-dna-compiler 0.14.0+g1234",
        "just-dna-pipelines 2.1",
        "just-dna-compiler",
        "just-dna-compiler 0.6.6 (marketplace-server)",
        "0.14",
        "0.14.0rc1junk",
    ],
)
@pytest.mark.parametrize("build", ["GRCh38", "CanFam3.1", "unlisted"])
def test_unorderable_stamp_leaves_species_to_the_build(
    compiled_example: ModuleManifest, stamp: str, build: str
) -> None:
    with pytest.raises(ValueError, match="a compiler version stamp must end in MAJOR.MINOR.PATCH") as caught:
        release_version(stamp)
    assert repr(stamp) in str(caught.value)

    module = compiled_example.model_copy(deep=True, update={"species": None, "genome_build": build})
    module.compilation.compiler_version = stamp
    expected = (
        manifest.SpeciesResult(species=spelling.ASSEMBLIES[build].taxon, source="genome_build")
        if build in spelling.ASSEMBLIES
        else manifest.SpeciesResult(species=None, source="unknown")
    )
    assert manifest.module_species(module) == expected
    assert manifest.species_from_fields(species=None, genome_build=build, compiler_version=stamp) == expected


def test_hfe_published_signature(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", tmp_path / "spec")
    legacy = integrity.content_signature(*spec_tables(spec))
    path = spec / "module_spec.yaml"
    data = yaml.safe_load(path.read_bytes())
    for taxon in (9606, 9615):
        data["species"] = taxon
        path.write_text(yaml.safe_dump(data))
        assert (content_signature(spec) == legacy) is (taxon == 9606)
    data["genome_build"] = "CanFam3.1"
    path.write_text(yaml.safe_dump(data))
    assert content_signature(spec) != integrity.content_signature(*spec_tables(spec))


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("missing", [{"species"}, {"genome_build"}, {"species", "genome_build"}, set()])
def test_missing_keys_warn_independently(tmp_path: Path, strict: bool, missing: set[str]) -> None:
    spec = _spec(tmp_path / "spec", species=9606, genome_build="GRCh38")
    path = spec / "module_spec.yaml"
    data = yaml.safe_load(path.read_bytes())
    for key in missing:
        del data[key]
    path.write_text(yaml.safe_dump(data))
    validation = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert validation.valid and compiled.success, (validation.errors, compiled.errors)
    for report in (validation, compiled, read_manifest(tmp_path / "out" / "manifest.json").compilation):
        for key, value in (("species", "9606"), ("genome_build", "GRCh38")):
            assert report.warnings_summary.get(f"missing_{key}", 0) == int(key in missing)
            if key in missing:
                assert any(f"missing {key}" in text and f"{key}: {value}" in text for text in report.warnings)


def test_examples_declare_both_keys() -> None:
    """Every example states both keys, and the taxon it states is its assembly's (the dog proof module too)."""
    for path in _EXAMPLES.glob("*/module_spec.yaml"):
        data = yaml.safe_load(path.read_bytes())
        build = data.get("genome_build")
        assert build in spelling.ASSEMBLIES, path
        assert data.get("species") == spelling.ASSEMBLIES[build].taxon, path


def _on_contig(path: Path, build: str, chrom: str, species: int | None) -> Path:
    spec = _spec(path, genome_build=build, species=species)
    variants = spec / "variants.csv"
    header, row, *_ = variants.read_text().splitlines()
    variants.write_text(f"{header}\n{chrom},{row.split(',', 1)[1]}\n")
    return spec


@pytest.mark.parametrize(
    ("build", "taxon", "spelling", "stored"),
    [
        ("CanFam3.1", 9615, "30", "30"),
        ("CanFam3.1", 9615, "chr38", "38"),
        ("Felis_catus_9.0", 9685, "A1", "A1"),
        ("Felis_catus_9.0", 9685, "chrA1", "A1"),
        ("Felis_catus_9.0", 9685, "a1", "A1"),
        ("EquCab3.0", 9796, "MT", "MT"),
    ],
)
def test_animal_contig_round_trip(tmp_path: Path, build: str, taxon: int, spelling: str, stored: str) -> None:
    spec = _on_contig(tmp_path / "spec", build, spelling, taxon)
    first = _compile(spec, tmp_path / "out")
    reverse_module(tmp_path / "out", tmp_path / "rev")
    reverse = tmp_path / "rev"
    header, row = (reverse / "variants.csv").read_text().splitlines()
    assert row.split(",")[header.split(",").index("chrom")] == stored
    second = _compile(reverse, tmp_path / "again")
    assert first.artifact.digest == second.artifact.digest
    assert first.content_signature == second.content_signature
    assert _UNKNOWN not in first.compilation.warnings_summary


@pytest.mark.parametrize("build", ["GRCh38", "GRCh37", "T2T-CHM13", "unlisted", "ARS-UCD2.0", "CanFam3.1"])
def test_build_rejects_foreign_contig(tmp_path: Path, build: str) -> None:
    chrom = "Y" if build == "CanFam3.1" else "30"
    spec = _on_contig(tmp_path / "spec", build, chrom, None)
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert not validation.valid and not compiled.success
    assert not (tmp_path / "out").exists()
    assert validation.errors == compiled.errors
    if build in {"ARS-UCD2.0", "CanFam3.1"}:
        assert (
            f"variants.csv line 2 [chrom]: Value error, chrom must be a contig of {build!r}, got: {chrom!r}"
            in validation.errors
        )
    else:
        assert any("chrom must be one of 1-22, X, Y, MT, got: '30'" in error for error in validation.errors)


def test_dog_studies_join_their_variants(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", genome_build="CanFam3.1", species=9615)
    for name in ("variants.csv", "studies.csv"):
        path = spec / name
        path.write_text(path.read_text().replace("\n6,", "\nchr30,"))
    first = _compile(spec, tmp_path / "out")
    validation = validate_spec(spec, strict=True)
    assert validation.valid, validation.errors
    for report in (validation, first.compilation):
        assert not any(
            "Studies reference variants not in variants.csv" in w or "have no studies.csv row" in w
            for w in report.warnings
        )
    for name in ("studies.parquet", "weights.parquet"):
        assert set(pl.read_parquet(tmp_path / "out" / name, columns=["chrom"])["chrom"]) == {"30"}
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert first.content_signature == second.content_signature
    assert first.artifact.digest == second.artifact.digest


def test_resolved_foreign_contig_has_no_authored_chrom_to_quote(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", tmp_path / "spec")
    path = spec / "resolution.csv"
    path.write_text(path.read_text().replace("rs776994377,rs776994377,6,", "rs776994377,rs776994377,chr30,"))
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert not validation.valid and not compiled.success
    assert validation.errors == compiled.errors
    assert any(
        e.startswith("variants.csv: chrom must be one of 1-22, X, Y, MT, got: '30'. A 'chr'/'CHR' prefix")
        for e in validation.errors
    )


def test_shifted_row_has_only_the_loaders_diagnosis(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", genome_build="GRCh38")
    path = spec / "variants.csv"
    header, first, *rest = path.read_text().splitlines()
    assert header.startswith("chrom,")
    path.write_text("\n".join([header, f"30,{first}", *rest]) + "\n")
    errors = validate_spec(spec).errors
    assert errors == compile_module(spec, tmp_path / "out").errors
    (diagnosis,) = [error for error in errors if error.startswith("variants.csv line 2")]
    assert "more values than header columns" in diagnosis
    assert "check for a shifted or extra column" in diagnosis


def test_build_error_survives_another_error_on_the_same_row(tmp_path: Path) -> None:
    spec = _on_contig(tmp_path / "spec", "GRCh38", "chr30", None)
    path = spec / "variants.csv"
    path.write_text(path.read_text().replace(",A/A,", ",0/1,"))
    errors = validate_spec(spec).errors
    assert any("variants.csv line 2 [genotype]" in error for error in errors)
    assert any("variants.csv line 2 [chrom]" in error and "'chr30'" in error for error in errors)


@pytest.mark.parametrize("build", ["GRCh38", "unlisted"])
def test_human_limit_keeps_every_authored_cell_and_location(tmp_path: Path, build: str) -> None:
    spec = _spec(tmp_path / "spec", genome_build=build)
    path = spec / "variants.csv"
    header, *rows = path.read_text().splitlines()
    cells = ("chr30", "23", "chr30")
    authored = [f"{cell},{row.split(',', 1)[1]}" for cell, row in zip(cells, rows, strict=True)]
    authored.insert(1, "39," + rows[1].split(",", 1)[1])
    path.write_text("\n".join([header, *authored]) + "\n")
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert validation.errors == compiled.errors
    expected = [
        f"variants.csv line {line} [chrom]: Value error, chrom must be one of 1-22, X, Y, MT, got: {cell!r}. "
        "A 'chr'/'CHR' prefix is accepted and stripped, and 'M'/'chrM' is accepted as a spelling of MT; "
        "an alt contig, scaffold, patch or decoy is not — this format keys on the primary assembly only"
        for line, cell in zip((2, 4, 5), cells, strict=True)
    ]
    assert [e for e in validation.errors if "got: '39'" not in e and "chrom must be" in e] == expected
    assert any(
        "chrom must be one of 1-22, X, Y, MT, got: '39'. A non-human module may also use the contigs of its genome_build."
        in e
        for e in validation.errors
    )


@pytest.mark.parametrize("chrom", ["X", "Y", "MT"])
@pytest.mark.parametrize("build,taxon", [("ROS_Cfam_1.0", 9615), ("ROS_Cfam_1.0", None), ("unlisted", 9615)])
def test_dog_ploidy(tmp_path: Path, chrom: str, build: str, taxon: int | None) -> None:
    spec = _on_contig(tmp_path / "spec", build, chrom, taxon)
    expected = {"X": set(), "Y": {"contig_ploidy_undecidable"}, "MT": {"contig_ploidy_mismatch"}}
    for report in (validate_spec(spec), _compile(spec, tmp_path / "out").compilation):
        assert {code for code in report.warnings_summary if code.startswith("contig_ploidy_")} == expected[
            chrom
        ]
        if chrom == "Y":
            (warning,) = [w for w in report.warnings if "chrom=Y with two alleles" in w]
            assert "has no pseudoautosomal table here" in warning
            assert "whether two alleles are valid here could not be decided" in warning
            assert "PAR1" not in warning and "PAR2" not in warning
        if chrom == "MT":
            assert any("chrom=MT is not diploid here" in w for w in report.warnings)


def _two_loci(path: Path, chroms: tuple[str, str]) -> Path:
    spec = _spec(path, genome_build="CanFam3.1", species=9615)
    for table in ("variants.csv", "studies.csv"):
        file = spec / table
        header, first, *rest = file.read_text().splitlines()
        rows = [f"{c},{r.split(',', 1)[1]}" for c, r in zip(chroms, (first, rest[-1]), strict=True)]
        file.write_text("\n".join([header, *rows]) + "\n")
    return spec


@pytest.mark.parametrize("strict", [False, True])
def test_missing_animal_build_has_one_diagnosis(tmp_path: Path, strict: bool) -> None:
    spec = _two_loci(tmp_path / "spec", ("32", "32"))
    path = spec / "module_spec.yaml"
    fields = yaml.safe_load(path.read_bytes())
    del fields["genome_build"]
    path.write_text(yaml.safe_dump(fields))
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert not checked.valid and not compiled.success and not (tmp_path / "out").exists()
    assert checked.errors == compiled.errors
    (error,) = checked.errors
    known = sorted(name for name, a in spelling.ASSEMBLIES.items() if a.taxon == fields["species"])
    assert "species 9615" in error and "no genome_build" in error
    assert "default" in error and "human GRCh38" in error and "State the assembly" in error
    assert error.endswith(f"Known assemblies ({len(known)}): {', '.join(known)}.")
    for result in (checked, compiled):
        assert "missing_genome_build" not in result.warnings_summary
        assert not any("genome_build: GRCh38" in w for w in result.warnings)


@pytest.mark.parametrize("chroms", [("7", "32"), ("32", "32"), ("7", "7")])
def test_animal_warning_counts_coordinate_rows(tmp_path: Path, chroms: tuple[str, str]) -> None:
    spec = _two_loci(tmp_path / "spec", chroms)
    first = _compile(spec, tmp_path / "out")
    variants = pl.read_csv(spec / "variants.csv", schema_overrides={"chrom": pl.String})
    expected = [
        coordinate_key(chrom, start, ref, alts)
        for chrom, start, ref, alts in variants.select("chrom", "start", "ref", "alts").iter_rows()
    ]
    keys = pl.read_parquet(tmp_path / "out" / "weights.parquet", columns=["variant_key"])
    assert keys["variant_key"].to_list() == expected
    reverse_module(tmp_path / "out", tmp_path / "rev")
    second = _compile(tmp_path / "rev", tmp_path / "again")
    assert first.content_signature == second.content_signature
    assert first.artifact.digest == second.artifact.digest
    for report in (validate_spec(spec), first.compilation, second.compilation):
        assert report.warnings_summary["non_grch38_variant_keys"] == 1
        (warning,) = [w for w in report.warnings if "build-relative" in w]
        assert f"{len(expected)} variant(s) are keyed by coordinate" in warning
        assert not any(source in warning for source in ("gnomAD", "ClinVar", "ClinGen"))
        assert "population_without_ancestry" not in report.warnings_summary


@pytest.mark.parametrize("species", [None, 9606])
def test_human_advice_and_t2t_identity(tmp_path: Path, species: int | None) -> None:
    signatures = set()
    for build in ("T2T-CHM13", "T2T-CHM13v2.0"):
        spec = _spec(tmp_path / build, genome_build=build, species=species)
        out = tmp_path / f"out-{build}"
        first = _compile(spec, out)
        assert _UNKNOWN not in first.compilation.warnings_summary
        assert "population_without_ancestry" in first.compilation.warnings_summary
        assert any("join against gnomAD, ClinVar or ClinGen" in w for w in first.compilation.warnings)
        rev = tmp_path / f"rev-{build}"
        reverse_module(out, rev)
        second = _compile(rev, tmp_path / f"again-{build}")
        assert first.genome_build == second.genome_build == build
        assert first.content_signature == second.content_signature
        assert first.artifact.digest == second.artifact.digest
        signatures.add(first.content_signature)
    assert len(signatures) == 2
    assert spelling.ASSEMBLIES["T2T-CHM13v2.0"].same_as == "T2T-CHM13"


def test_species_from_card_matches_every_manifest_source(tmp_path: Path) -> None:
    sources = set()
    for index, (species, build, stamp) in enumerate(
        [
            (9615, "CanFam3.1", None),
            (None, "CanFam3.1", "0.13.1"),
            (None, "CanFam3.1", "0.14.0rc1"),
            (None, "unlisted", "0.14.0"),
        ]
    ):
        spec = _spec(tmp_path / f"spec-{index}", genome_build=build, species=species)
        saved = _compile(spec, tmp_path / f"out-{index}")
        saved.compilation.compiler_version = stamp
        result = manifest.species_from_fields(
            species=saved.species, genome_build=saved.genome_build, compiler_version=stamp
        )
        assert result == manifest.module_species(saved)
        sources.add(result.source)
    assert sources == manifest.VALID_SPECIES_SOURCES


def test_breed_does_not_prompt_for_human_ancestry(tmp_path: Path) -> None:
    spec = _two_loci(tmp_path / "spec", ("7", "32"))
    studies = spec / "studies.csv"
    studies.write_text(studies.read_text().replace(",european,", ",Labrador Retriever,"))
    for report in (validate_spec(spec), _compile(spec, tmp_path / "out").compilation):
        assert "population_without_ancestry" not in report.warnings_summary
        assert not any("1000 Genomes" in text for text in report.warnings)


def test_row_loader_drops_human_advice_for_a_stated_animal(tmp_path: Path) -> None:
    spec = _two_loci(tmp_path / "spec", ("7", "32"))
    _rows, errors, warnings = load_spec_variants(spec)
    assert errors == []
    (warning,) = [w for w in warnings if "build-relative" in w]
    assert "2 variant(s) are keyed by coordinate" in warning
    assert not any(source in warning for source in ("gnomAD", "ClinVar", "ClinGen"))


@pytest.mark.parametrize(
    ("taxon", "name"),
    [(taxon, name) for taxon, names in spelling.SPECIES_NAMES.items() for name in sorted(names)],
)
def test_every_listed_name_is_a_valid_label_for_its_taxon(
    compiled_example: ModuleManifest, taxon: int, name: str
) -> None:
    build = next(b for b, a in spelling.ASSEMBLIES.items() if a.taxon == taxon)
    stated = {**compiled_example.model_dump(), "genome_build": build, "species": taxon, "species_name": name}
    assert ModuleManifest.model_validate(stated).species_name == name


@pytest.mark.parametrize("strict", [False, True])
def test_contradicting_label_on_an_animal_contig_has_one_diagnosis(tmp_path: Path, strict: bool) -> None:
    spec = _two_loci(tmp_path / "spec", ("7", "32"))
    path = spec / "module_spec.yaml"
    path.write_text(yaml.safe_dump({**yaml.safe_load(path.read_bytes()), "species_name": "Felis catus"}))
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert not compiled.success and not (tmp_path / "out").exists()
    assert checked.errors == compiled.errors
    (error,) = checked.errors
    assert "species_name 'Felis catus' (NCBI taxon 9685) disagrees with species 9615" in error
    assert "population_without_ancestry" not in checked.warnings_summary
    assert not any("join against gnomAD" in w for w in checked.warnings)


def test_contradicting_label_and_no_build_name_both_and_no_row(tmp_path: Path) -> None:
    spec = _two_loci(tmp_path / "spec", ("7", "32"))
    path = spec / "module_spec.yaml"
    fields = {**yaml.safe_load(path.read_bytes()), "species_name": "Felis catus"}
    del fields["genome_build"]
    path.write_text(yaml.safe_dump(fields))
    checked = validate_spec(spec)
    assert checked.errors == compile_module(spec, tmp_path / "out").errors
    label, build = checked.errors
    assert "species_name 'Felis catus' (NCBI taxon 9685) disagrees with species 9615" in label
    assert "the module states species 9615 and no genome_build" in build


@pytest.mark.parametrize(
    "species,build,human",
    [
        (None, "ROS_Cfam_1.0", False),
        (None, "ros_cfam_1.0", False),
        (None, "GRCh37", True),
        (9615, "ROS_Cfam_1.0", False),
        (9615, "ros_cfam_1.0", False),
        (9606, "hg38", True),
    ],
)
def test_one_taxon_for_all_advice(tmp_path: Path, species: int | None, build: str, human: bool) -> None:
    spec = _on_contig(tmp_path / "spec", build, "Y", species)
    report = validate_spec(spec)
    assert report.valid, report.errors
    assert ("population_without_ancestry" in report.warnings_summary) is human
    (coordinate,) = [w for w in report.warnings if "build-relative" in w]
    assert ("Publish GRCh38 coordinates" in coordinate) is human
    (ploidy,) = [w for w in report.warnings if "chrom=Y with two alleles" in w]
    assert ("Outside PAR1/PAR2" in ploidy) is human
