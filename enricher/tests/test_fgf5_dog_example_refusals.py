"""The species block's proof module, enricher half (PROPOSAL_0_14 § 12, D31).

`reference_examples/fgf5_dog_long_hair/` states `species: 9615`. Every pass `PASS_SPECIES` declares
human-only must refuse it with the species error and write nothing; `enrich` declines its human links
instead of raising, and that decline is asserted apart. The roster is derived from `PASS_SPECIES`, and
the callables from the CLI walk `test_pass_species` already keeps equal to it, so a new human-only pass
joins this sweep without an edit here.

Each pass runs against a copy, never the tracked example, and is offline: the gate is the first thing
a pass reads, so nothing else in the copy is ever opened.
"""

import inspect
import shutil
from pathlib import Path

import pytest
import yaml
from just_dna_enricher.enrich import enrich
from just_dna_enricher.pass_species import PASS_SPECIES, SpeciesDecline, SpeciesMismatch

from enricher.tests.test_pass_species import _called_passes

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "fgf5_dog_long_hair"


def _stated_species() -> int:
    data = yaml.safe_load((_EXAMPLE / "module_spec.yaml").read_text(encoding="utf-8"))
    species = data["species"]
    assert isinstance(species, int)
    return species


_SPECIES = _stated_species()

#: Every pass whose declared coverage leaves the example's taxon out, `enrich` aside (it declines).
_REFUSING = sorted(
    name
    for name, coverage in PASS_SPECIES.items()
    if coverage.taxa is not None and _SPECIES not in coverage.taxa and name != enrich.__name__
)


def _copy(tmp_path: Path) -> Path:
    return shutil.copytree(_EXAMPLE, tmp_path / "spec")


def _files(spec: Path) -> dict[Path, bytes]:
    return {path.relative_to(spec): path.read_bytes() for path in spec.rglob("*") if path.is_file()}


def _required_arguments(spec: Path, name: str) -> dict[str, object]:
    """The required arguments other than the spec, filled from the example's own gene where one is asked."""
    values: dict[str, object] = {
        "gene": "FGF5",
        "genes": ["FGF5"],
        "studies": ["GCST90448601"],
        "snapshot": spec,
        "reference": None,
        "variants": [],
        "resolution_rows": [],
        "file": spec / "variants.csv",
        "model": "FGF5",
        "source": "paper",
        "declared_use": "unstated",
    }
    parameters = inspect.signature(_called_passes()[name]).parameters
    kwargs = {
        k: values[k]
        for k, p in parameters.items()
        if p.default is inspect.Parameter.empty and k != "spec_dir"
    }
    if "offline" in parameters:
        kwargs["offline"] = True
    return kwargs


def test_the_example_states_a_taxon_some_pass_refuses() -> None:
    assert _SPECIES == 9615
    assert _REFUSING, "no pass refuses the example's taxon, so the sweep below proves nothing"


@pytest.mark.parametrize("name", _REFUSING)
def test_every_human_only_pass_refuses_the_dog_example(tmp_path: Path, name: str) -> None:
    spec = _copy(tmp_path)
    before = _files(spec)
    coverage = PASS_SPECIES[name]
    with pytest.raises(SpeciesMismatch) as refused:
        _called_passes()[name](spec_dir=spec, **_required_arguments(spec, name))
    message = str(refused.value)
    label = coverage.command if coverage.command == name else f"{coverage.command} ({name})"
    assert message == f"{label} cannot use {coverage.source} for stated species {_SPECIES!r}."
    assert refused.value.declined == SpeciesDecline(pass_name=name, source=coverage.source, species=_SPECIES)
    assert _files(spec) == before


def test_enrich_declines_the_dog_example_and_writes_nothing(tmp_path: Path) -> None:
    spec = _copy(tmp_path)
    before = _files(spec)
    result = enrich(spec, offline=True)
    assert result.declined == SpeciesDecline(
        pass_name=enrich.__name__, source=PASS_SPECIES[enrich.__name__].source, species=_SPECIES
    )
    assert not result.rows and not result.sources
    # Every variant row states its coordinates, so nothing is left for a resolver to place.
    assert result.fully_resolved and not result.unresolved
    assert _files(spec) == before
