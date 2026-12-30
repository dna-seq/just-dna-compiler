"""RM761's worked example: a module that is a detector's reference panel and nothing else.

`reference_examples/gnomad_ancestry_panel/` carries `ancestry_markers.csv` and `ancestry_groups.csv`
and **no `variants.csv`**, so it is the corpus's one proof that a panel compiles alone. That is what
D43 settled: published counts about a group are annotation, and "no sample data" is about the genome
being annotated, which never enters the module. The corpus sweeps already round-trip every example;
this file pins what is particular to this one — that the module annotates no genotype, that the
per-group count lists stay aligned with the group table through the round trip, and that a panel
with no variant row still reports itself fully resolved.
"""

import csv
from pathlib import Path

import polars as pl
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec
from just_dna_compiler.models import CompilationResult

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "gnomad_ancestry_panel"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _compiled(spec: Path, output: Path) -> CompilationResult:
    result = compile_module(spec, output, strict=True)
    assert result.success and result.manifest is not None, result.errors
    return result


def test_the_panel_carries_no_variant_and_no_genotype() -> None:
    """The point of the example: every authored table is the panel, and none of them is a claim
    about a person. A `variants.csv` appearing here would make it an ordinary annotation module."""
    authored = {path.name for path in _EXAMPLE.glob("*.csv")}
    assert authored == {"ancestry_markers.csv", "ancestry_groups.csv", "licensing.csv"}
    assert not (_EXAMPLE / "variants.csv").exists()
    for row in _rows(_EXAMPLE / "ancestry_markers.csv"):
        assert "genotype" not in row


def test_every_marker_states_one_count_per_declared_group() -> None:
    """The two tables are joined by position in a list, so a marker with the wrong arity would
    silently misattribute every count after it."""
    groups = _rows(_EXAMPLE / "ancestry_groups.csv")
    assert [int(row["population_index"]) for row in groups] == list(range(1, len(groups) + 1))
    assert len({row["population"] for row in groups}) == len(groups)

    for row in _rows(_EXAMPLE / "ancestry_markers.csv"):
        counts = row["allele_counts"].split("|")
        numbers = row["allele_numbers"].split("|")
        assert len(counts) == len(numbers) == len(groups), row["rsid"]
        # A count above its own called total is the arity error this check exists to catch.
        assert all(int(c) <= int(n) for c, n in zip(counts, numbers, strict=True)), row["rsid"]


def test_round_trip_keeps_both_digests_and_every_marker(tmp_path: Path) -> None:
    """validate → compile → reverse → compile, all under `strict`."""
    pre_flight = validate_spec(_EXAMPLE, strict=True)
    assert pre_flight.valid, pre_flight.errors

    first = _compiled(_EXAMPLE, tmp_path / "a1")
    assert first.manifest is not None
    assert first.manifest.content_signature == content_signature(_EXAMPLE)
    # No variant row was resolved, and the panel still answers the question rather than withholding.
    assert first.manifest.compilation.resolution_signature is None

    reverse_module(tmp_path / "a1", tmp_path / "rev")
    second = _compiled(tmp_path / "rev", tmp_path / "a2")
    assert second.manifest is not None
    assert (second.manifest.artifact.digest, second.manifest.content_signature) == (
        first.manifest.artifact.digest,
        first.manifest.content_signature,
    )

    def _markers(path: Path) -> set[tuple[str, ...]]:
        return {
            (row["rsid"], row["chrom"], row["start"], row["ref"], row["alt"], row["allele_counts"])
            for row in _rows(path)
        }

    assert _markers(tmp_path / "rev" / "ancestry_markers.csv") == _markers(_EXAMPLE / "ancestry_markers.csv")

    parquet = pl.read_parquet(tmp_path / "a2" / "ancestry_markers.parquet")
    assert parquet.height == len(_rows(_EXAMPLE / "ancestry_markers.csv"))
