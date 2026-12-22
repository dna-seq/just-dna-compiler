"""Local provenance for the projected rows a drafter wrote (RM560)."""

from typing import cast

from pydantic import BaseModel, ConfigDict, Field
from pydantic.json_schema import JsonDict

from just_dna_format.base import since


class DraftRow(BaseModel):
    """One occurrence of a projected row in a provider's draft, outside the compiled module."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source: str = Field(
        min_length=1,
        json_schema_extra=cast(JsonDict, since("0.13.0")),
        description="Drafting provider, which determines the table and projected columns.",
    )
    dataset: str | None = Field(
        default=None,
        json_schema_extra=cast(JsonDict, since("0.13.0")),
        description="Release the drafter read. An unstated release cannot establish a copy.",
    )
    row_digest: str = Field(
        pattern=r"^sha256:[0-9a-f]{64}$",
        json_schema_extra=cast(JsonDict, since("0.13.0")),
        description="Tagged SHA-256 of the stripped identity and checked cells in projection order.",
    )
