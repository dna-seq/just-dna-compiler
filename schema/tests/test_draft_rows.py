"""RM560's local row is strict, with a complete, tagged SHA-256 digest."""

import pytest
from just_dna_format import draft_rows
from just_dna_format.integrity import sha256_bytes
from pydantic import ValidationError


def test_draft_row_contract() -> None:
    digest = sha256_bytes(b"rs334\x1fpathogenic")
    row = draft_rows.DraftRow(source="clinvar", dataset="clinvar_2026-08-01", row_digest=digest)
    assert tuple(row.model_dump()) == ("source", "dataset", "row_digest")
    for change in ({"source": ""}, {"row_digest": digest[7:]}, {"table": "variants.csv"}):
        with pytest.raises(ValidationError):
            draft_rows.DraftRow.model_validate(row.model_dump() | change)
