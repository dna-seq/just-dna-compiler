"""RM687: a study's `breed`, its own separator, its round trip, and the warning on a human module."""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.integrity import content_signature
from just_dna_format.spec import StudyRow, cited_as

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_DOG = _EXAMPLES / "fgf5_dog_long_hair"
_HUMAN = _EXAMPLES / "longevity_studies"
_CODE = "breed_on_human_module"
_PHRASE = "studies.csv rows state a breed on a human module"
#: A real Vertebrate Breed Ontology name holding a comma (the item's measurement): the shared
#: `MULTI_SEP` would cut it in two.
_COMMA_NAME = "Broholmeren, Denmark (Dog)"
_Row = dict[str, str]


def _copy(source: Path, tmp_path: Path) -> Path:
    spec = shutil.copytree(source, tmp_path / "spec")
    # The attestation binds the original study cells, which these tests edit.
    (spec / "verification.json").unlink(missing_ok=True)
    return spec


def _rows(spec: Path) -> list[_Row]:
    with (spec / "studies.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(spec: Path, rows: list[_Row]) -> None:
    with (spec / "studies.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _with_breeds(spec: Path, breeds: list[str]) -> list[_Row]:
    rows = _rows(spec)
    for row, breed in zip(rows, breeds, strict=False):
        row["breed"] = breed
    for row in rows[len(breeds) :]:
        row["breed"] = ""
    _write(spec, rows)
    return rows


def _set_yaml(spec: Path, **keys: str | None) -> None:
    """Replace or drop top-level `module_spec.yaml` keys (a value of None drops the line)."""
    path = spec / "module_spec.yaml"
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [line for line in lines if line.split(":", 1)[0] not in keys]
    kept += [f"{key}: {value}" for key, value in keys.items() if value is not None]
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def _messages(warnings: list[str]) -> list[str]:
    return [message for message in warnings if _PHRASE in message]


# ── the separator ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("separator", [";", "|"])
def test_breed_splits_on_semicolon_and_pipe(separator: str) -> None:
    row = StudyRow(rsid="rs1", pmid="1", breed=f"German Shepherd Dog{separator} Labrador Retriever")
    assert row.breed == ["German Shepherd Dog", "Labrador Retriever"]


def test_a_breed_name_holding_a_comma_stays_whole() -> None:
    row = StudyRow(rsid="rs1", pmid="1", breed=f"{_COMMA_NAME};Collie")
    assert row.breed == [_COMMA_NAME, "Collie"]
    # The shared separator would have cut it; ancestry still uses that one.
    assert StudyRow(rsid="rs1", pmid="1", ancestry="EUR,EAS").ancestry == ["EUR", "EAS"]


def test_blanks_drop_an_exact_repeat_is_stated_once_and_order_is_kept() -> None:
    row = StudyRow(rsid="rs1", pmid="1", breed="Collie| ;Basenji|Collie|collie")
    # Exact repeats only: a case variant is another spelling, and spellings stay the author's.
    assert row.breed == ["Collie", "Basenji", "collie"]
    assert StudyRow(rsid="rs1", pmid="1", breed=["Basenji", " Basenji ", ""]).breed == ["Basenji"]


def test_a_list_member_holding_a_separator_is_split_like_a_cell() -> None:
    # Reverse writes the list `|`-joined, so a member kept whole would read back as two on the next lap.
    handed = StudyRow(rsid="rs1", pmid="1", breed=["Collie;Basenji", f"{_COMMA_NAME}|Collie"])
    assert handed.breed == ["Collie", "Basenji", _COMMA_NAME]
    assert StudyRow(rsid="rs1", pmid="1", breed="|".join(handed.breed)).breed == handed.breed


@pytest.mark.parametrize("cell", ["", " ", " ; | ", []])
def test_a_breed_cell_with_nothing_in_it_is_unstated(cell: str | list[str]) -> None:
    assert StudyRow(rsid="rs1", pmid="1", breed=cell).breed is None


def test_content_signature_takes_breed_only_when_stated() -> None:
    plain = StudyRow(rsid="rs1", pmid="1")
    empty = StudyRow(rsid="rs1", pmid="1", breed=" | ")
    stated = StudyRow(rsid="rs1", pmid="1", breed="Collie")
    signature = content_signature({"studies.csv": [plain]})
    assert content_signature({"studies.csv": [empty]}) == signature
    assert content_signature({"studies.csv": [stated]}) != signature


# ── the round trip, on the dog example ─────────────────────────────────────────


@pytest.mark.parametrize("strict", [False, True])
def test_a_dog_module_with_breeds_round_trips_with_equal_digests(tmp_path: Path, strict: bool) -> None:
    baseline = compile_module(_copy(_DOG, tmp_path / "plain"), tmp_path / "plain-out", strict=strict)
    assert baseline.success and baseline.manifest, baseline.errors

    spec = _copy(_DOG, tmp_path)
    authored = ["German Shepherd Dog;Labrador Retriever", f"{_COMMA_NAME}|Collie"]
    _with_breeds(spec, authored)
    expected = [StudyRow(rsid="rs1", pmid="1", breed=cell).breed for cell in authored]
    assert expected == [["German Shepherd Dog", "Labrador Retriever"], [_COMMA_NAME, "Collie"]]

    checked = validate_spec(spec, strict=strict)
    assert checked.valid, checked.errors
    assert _CODE not in checked.warnings_summary

    first = compile_module(spec, tmp_path / "out-0", strict=strict)
    assert first.success and first.manifest, first.errors
    assert _CODE not in first.manifest.compilation.warnings_summary
    assert pl.read_parquet(tmp_path / "out-0" / "studies.parquet")["breed"].to_list() == expected

    reverse_module(tmp_path / "out-0", tmp_path / "reversed")
    assert [row["breed"] for row in _rows(tmp_path / "reversed")] == ["|".join(b) for b in expected]

    second = compile_module(tmp_path / "reversed", tmp_path / "out-1", strict=strict)
    assert second.success and second.manifest, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert second.manifest.content_signature == first.manifest.content_signature
    # Stated, the breed is content: the module is no longer the one without it.
    assert first.manifest.content_signature != baseline.manifest.content_signature
    assert first.manifest.artifact.digest != baseline.manifest.artifact.digest


def test_a_module_stating_no_breed_carries_no_breed_column(tmp_path: Path) -> None:
    spec = _copy(_DOG, tmp_path)
    _with_breeds(spec, [" ", ""])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert "breed" not in pl.read_parquet(tmp_path / "out" / "studies.parquet").columns
    plain = compile_module(_copy(_DOG, tmp_path / "plain"), tmp_path / "plain-out")
    assert plain.manifest and result.manifest
    assert result.manifest.artifact.digest == plain.manifest.artifact.digest


# ── the warning on a human module ──────────────────────────────────────────────


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("species", ["9606", None], ids=["stated", "from_build"])
def test_a_breed_on_a_human_module_warns_once_in_both_modes(
    tmp_path: Path, strict: bool, species: str | None
) -> None:
    spec = _copy(_HUMAN, tmp_path)
    _set_yaml(spec, species=species, genome_build="GRCh38")
    rows = _with_breeds(spec, ["", "Collie", "", "Labrador Retriever;Basenji"])
    stating = [r for r in rows if r["breed"]]

    checked = validate_spec(spec, strict=strict)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert f"{len(stating)} of {len(rows)} {_PHRASE}" in message
    basis = "species 9606" if species else "genome_build 'GRCh38'"
    assert f"({basis}; " in message
    names = [f"{r['rsid']} (PMID {cited_as(r['pmid'], r['doi'])})" for r in stating]
    assert f"e.g. {'; '.join(names)}" in message
    assert message not in checked.carried
    assert checked.warnings_summary[_CODE] == 1

    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert result.success and result.manifest, result.errors
    assert _messages(result.manifest.compilation.warnings) == [message]
    assert result.manifest.compilation.warnings_summary[_CODE] == 1


def test_no_breed_on_a_human_module_draws_nothing(tmp_path: Path) -> None:
    spec = _copy(_HUMAN, tmp_path)
    _with_breeds(spec, [])
    assert _CODE not in validate_spec(spec).warnings_summary


def test_an_unknown_build_with_no_species_withholds(tmp_path: Path) -> None:
    spec = _copy(_HUMAN, tmp_path)
    _set_yaml(spec, species=None, genome_build="CanFam9")
    _with_breeds(spec, ["Collie"])
    checked = validate_spec(spec)
    assert "unknown_genome_build" in checked.warnings_summary
    assert _CODE not in checked.warnings_summary


def test_a_dog_build_with_no_species_stated_is_not_human(tmp_path: Path) -> None:
    spec = _copy(_DOG, tmp_path)
    _set_yaml(spec, species=None, species_name=None)
    _with_breeds(spec, ["Collie", "Basenji"])
    checked = validate_spec(spec)
    assert "missing_species" in checked.warnings_summary
    assert _CODE not in checked.warnings_summary
