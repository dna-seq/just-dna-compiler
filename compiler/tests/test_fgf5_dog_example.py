"""The species block's proof module (PROPOSAL_0_14 § 12, D31): FGF5 Cys95Phe in the dog.

`reference_examples/fgf5_dog_long_hair/` states `species: 9615` on `ROS_Cfam_1.0` and places its one
variant on chromosome 32, a contig no human assembly has. The corpus sweeps already round-trip every
example; this file pins what is particular to this one: the round trip keeps a chromosome above 22 and
the stated taxon, and `module_species` reads the statement rather than inferring it from the build.
The enricher half of the proof, every human-only pass refusing it, is in
`enricher/tests/test_fgf5_dog_example_refusals.py`.
"""

import csv
from pathlib import Path

import polars as pl
import yaml
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec
from just_dna_compiler.models import CompilationResult
from just_dna_format.manifest import SpeciesResult, module_species, read_manifest
from just_dna_format.spelling import ASSEMBLIES

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "fgf5_dog_long_hair"


def _declared() -> dict[str, object]:
    data = yaml.safe_load((_EXAMPLE / "module_spec.yaml").read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _variant_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _compiled(spec: Path, output: Path) -> CompilationResult:
    result = compile_module(spec, output, strict=True)
    assert result.success and result.manifest is not None, result.errors
    return result


def test_the_example_states_a_dog_assembly_and_a_contig_above_22() -> None:
    declared = _declared()
    assembly = ASSEMBLIES[str(declared["genome_build"])]
    assert declared["species"] == assembly.taxon == 9615
    chroms = {row["chrom"] for row in _variant_rows(_EXAMPLE / "variants.csv")}
    assert chroms and all(chrom.isdigit() and int(chrom) > 22 for chrom in chroms)
    assert chroms <= assembly.contigs
    assert not chroms & ASSEMBLIES["GRCh38"].contigs


def test_round_trip_keeps_both_digests_the_contig_and_the_taxon(tmp_path: Path) -> None:
    """validate → compile → reverse → compile, all under `strict`, and every identity holds."""
    pre_flight = validate_spec(_EXAMPLE, strict=True)
    assert pre_flight.valid, pre_flight.errors

    first = _compiled(_EXAMPLE, tmp_path / "a1")
    assert first.manifest is not None
    assert first.manifest.content_signature == content_signature(_EXAMPLE)

    reverse_module(tmp_path / "a1", tmp_path / "rev")
    second = _compiled(tmp_path / "rev", tmp_path / "a2")
    assert second.manifest is not None
    assert (second.manifest.artifact.digest, second.manifest.content_signature) == (
        first.manifest.artifact.digest,
        first.manifest.content_signature,
    )

    # Nothing human was asked, so no resolution table appears on either side of the round trip.
    assert not (tmp_path / "rev" / "resolution.csv").exists()
    assert first.manifest.compilation.resolution_signature is None

    authored = {
        (row["chrom"], row["start"], row["ref"], row["alts"])
        for row in _variant_rows(_EXAMPLE / "variants.csv")
    }
    reversed_rows = {
        (row["chrom"], row["start"], row["ref"], row["alts"])
        for row in _variant_rows(tmp_path / "rev" / "variants.csv")
    }
    assert reversed_rows == authored
    weights = pl.read_parquet(tmp_path / "a2" / "weights.parquet")
    assert set(zip(weights["chrom"], weights["start"].cast(pl.String), strict=True)) == {
        (chrom, start) for chrom, start, _, _ in authored
    }

    declared = _declared()
    reversed_spec = yaml.safe_load((tmp_path / "rev" / "module_spec.yaml").read_text(encoding="utf-8"))
    for key in ("genome_build", "species", "species_name"):
        assert reversed_spec[key] == declared[key], key


def test_module_species_reads_the_statement(tmp_path: Path) -> None:
    _compiled(_EXAMPLE, tmp_path / "out")
    manifest = read_manifest(tmp_path / "out" / "manifest.json")
    assert manifest.species == _declared()["species"]
    assert manifest.genome_build == _declared()["genome_build"]
    assert module_species(manifest) == SpeciesResult(species=9615, source="stated")
