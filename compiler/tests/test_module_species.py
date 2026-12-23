"""RM652. A species statement travels through the artifact. A build inference never does."""

import json
import shutil
from pathlib import Path

import pytest
import yaml
from just_dna_compiler.compiler import (
    compile_module,
    content_signature,
    load_spec,
    reverse_module,
    spec_tables,
    validate_spec,
)
from just_dna_format import integrity, manifest
from just_dna_format.base import field_vocabularies
from just_dna_format.manifest import ModuleManifest, read_manifest
from pydantic import ValidationError

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_UNKNOWN = "unknown_genome_build"


def _spec(path: Path, **fields: object) -> Path:
    shutil.copytree(_EXAMPLES / "grch37_build", path)
    file = path / "module_spec.yaml"
    data = yaml.safe_load(file.read_text())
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
        ({"species_name": "Homo sapiens"}, "species_name requires species"),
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


def test_label_checks_form_only(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec", species=9606, species_name="Canis lupus familiaris")
    assert load_spec(spec / "module_spec.yaml").species_name == "Canis lupus familiaris"
    assert _compile(spec, tmp_path / "out").species_name == "Canis lupus familiaris"


@pytest.mark.parametrize("strict", [False, True])
def test_shared_refusal_writes_nothing(tmp_path: Path, strict: bool) -> None:
    spec = _spec(tmp_path / "spec", species=9615)
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert not checked.valid and not compiled.success
    assert not (tmp_path / "out").exists()
    assert checked.errors == compiled.errors
    assert any("species 9615 disagrees with genome_build 'GRCh37'" in e for e in checked.errors)
    assert str(manifest.ASSEMBLY_TAXA["GRCh37"]) in checked.errors[0]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("species", [None, 9615])
def test_unknown_build_is_never_a_refusal(tmp_path: Path, strict: bool, species: int | None) -> None:
    fields = {} if species is None else {"species": species}
    spec = _spec(tmp_path / "spec", genome_build="CanFam3.1", **fields)
    checked = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and compiled.success, (checked.errors, compiled.errors)
    saved = read_manifest(tmp_path / "out" / "manifest.json")
    for result in (checked, compiled, saved.compilation):
        assert result.warnings_summary[_UNKNOWN] == 1
        warnings = [w for w in result.warnings if "unknown genome_build 'CanFam3.1'" in w]
        assert len(warnings) == 1
        assert ", ".join(sorted(manifest.ASSEMBLY_TAXA)) in warnings[0]
    answer = manifest.module_species(saved)
    assert (answer.species, answer.source) == (species, "unknown" if species is None else "stated")


def test_known_builds_and_exact_spelling(tmp_path: Path) -> None:
    assert manifest.ASSEMBLY_TAXA == dict.fromkeys(("GRCh38", "GRCh37", "T2T-CHM13"), 9606)
    for build, taxon in manifest.ASSEMBLY_TAXA.items():
        spec = _spec(tmp_path / build, genome_build=build)
        assert _UNKNOWN not in validate_spec(spec).warnings_summary
        saved = _compile(spec, tmp_path / f"out-{build}")
        assert _UNKNOWN not in saved.compilation.warnings_summary
        answer = manifest.module_species(saved)
        assert (answer.species, answer.source) == (taxon, "genome_build")
        assert saved.species is None
    assert _UNKNOWN in validate_spec(_spec(tmp_path / "alias", genome_build="grch38")).warnings_summary


def test_species_source_is_closed(compiled_example: ModuleManifest) -> None:
    answer = manifest.module_species(compiled_example)
    marker = field_vocabularies(type(answer))["source"]
    assert marker["closed"] and set(marker["options"]) == {"stated", "genome_build", "unknown"}
    with pytest.raises(ValidationError):
        type(answer).model_validate({**answer.model_dump(), "source": "guessed"})


def test_identity_prices_only_the_stated_id(tmp_path: Path) -> None:
    plain = _spec(tmp_path / "plain")
    stated = _spec(tmp_path / "stated", species=9606)
    labelled = _spec(tmp_path / "labelled", species=9606, species_name="Homo sapiens")
    tables, build = spec_tables(plain)
    legacy = integrity.content_signature(tables, build)
    assert content_signature(plain) == legacy
    assert content_signature(stated) != legacy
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
def test_injected_authority_keys_preserve_legacy_identity_and_new_taxa(tmp_path: Path, stated: bool) -> None:
    fields = {"species": 9606} if stated else {}
    spec = _spec(tmp_path / "spec", **fields)
    clean = content_signature(spec)
    path = spec / "module_spec.yaml"
    data = yaml.safe_load(path.read_bytes())
    data["module"]["namespace"] = "curator"
    path.write_text(yaml.safe_dump(data))
    # Earlier compilers hashed the unstripped input, using the YAML fallback. A new species
    # statement has no legacy digest and must survive stripping and reverse on its own build.
    expected = clean if stated else integrity.content_signature(*spec_tables(spec))
    result = compile_module(spec, tmp_path / "out", authority_keys={"namespace"})
    if not result.success or result.manifest is None:
        pytest.fail(str(result.errors))
    assert result.manifest.content_signature == expected
    if stated:
        reverse_module(tmp_path / "out", tmp_path / "rev")
        assert content_signature(tmp_path / "rev") == expected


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
    assert manifest.module_species(second).source == "unknown"
