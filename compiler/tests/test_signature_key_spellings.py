"""RM545 changes exactly the reference signatures whose authored cells differ from their keys."""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import load
from just_dna_format import keys
from just_dna_format.spelling import doi_key


def _has_noncanonical_cell(spec: Path) -> bool:
    tables, _ = load.spec_tables(spec)
    return any(
        value != (doi_key(value) if column == "doi" else keys.key_curie(value))
        for rows in tables.values()
        for row in rows
        for column in ("doi", *keys.CURIE_COLUMNS)
        if (value := getattr(row, column, None)) is not None
    )


def test_only_modules_with_noncanonical_dois_or_curies_move(monkeypatch: pytest.MonkeyPatch) -> None:
    examples = Path(__file__).resolve().parents[2] / "reference_examples"
    specs = sorted(path.parent for path in examples.glob("*/module_spec.yaml"))
    assert specs
    expected = {spec.name for spec in specs if _has_noncanonical_cell(spec)}
    with monkeypatch.context() as before:
        before.setattr(keys, "IDENTITY_SPELLINGS", {"drug": keys.IDENTITY_SPELLINGS["drug"]})
        previous = {spec: load.content_signature(spec) for spec in specs}
    moved = {spec.name for spec in specs if load.content_signature(spec) != previous[spec]}
    assert moved == expected
