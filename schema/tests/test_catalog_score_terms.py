"""The published jdf1 byte contract, independent of fact-signature evolution."""

import hashlib
import re
from pathlib import Path

import pytest
from just_dna_format import pgs
from just_dna_format.base import field_vocabularies
from just_dna_format.keys import merge_key

BASE = {
    "pgs_id": "PGS000135",
    "source": "pgs_catalog:PGS000135",
    "source_build": "GRCh38",
    "rsid": "rs12913832",
    "chrom": "chr15",
    "start": "28120472",
    "effect_allele": "a",
    "other_allele": "G",
    "coefficient": "0.50",
}
UNPLACED = {
    **BASE,
    "rsid": "rs1800407",
    "chrom": None,
    "start": None,
    "effect_allele": "AT",
    "other_allele": None,
    "coefficient": "0",
}
EXPECTED = "jdf1:4f3dfe93b66b2e8d1a513acdf6b57c223cc8749238c7b21ada773a7915b6c1b1"


def test_pinned_jdf1_vector() -> None:
    row = pgs.CatalogScoreTermRow.model_validate
    assert pgs.scoring_digest([row(BASE), row(UNPLACED)]) == EXPECTED
    equal = {
        **BASE,
        "chrom": "15",
        "effect_allele": "A",
        "coefficient": "0.5",
        "rsid": "RS12913832",
        "effect_allele_frequency": 0.75,
    }
    assert pgs.scoring_digest([row(UNPLACED), row(equal)]) == EXPECTED
    with pytest.raises(ValueError, match="rs12913832"):
        pgs.scoring_digest([row(BASE), row(equal)])


def test_schemas_prints_the_vector_bytes_that_hash_to_the_pin() -> None:
    # RM676: a second implementation is written from SCHEMAS, so the page states the bytes, and plain
    # SHA-256 over them, with no code of ours, must give the pinned digest.
    page = (Path(__file__).resolve().parents[2] / "docs" / "SCHEMAS.md").read_text(encoding="utf-8")
    block = re.search(r"<!-- jdf1-vector -->\n```text\n(.+)\n```", page)
    assert block is not None, "SCHEMAS.md lost the jdf1 vector block"
    assert "jdf1:" + hashlib.sha256(block.group(1).encode("utf-8")).hexdigest() == EXPECTED
    assert EXPECTED in page


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("rsid", "rs1"),
        ("chrom", "1"),
        ("start", 10),
        ("effect_allele", "G"),
        ("other_allele", "T"),
        ("coefficient", 0),
    ],
)
def test_each_jdf1_slot_moves_digest(field: str, value: object) -> None:
    row = pgs.CatalogScoreTermRow.model_validate
    assert pgs.scoring_digest([row({**BASE, field: value}), row(UNPLACED)]) != EXPECTED


@pytest.mark.parametrize(
    "change", [{"source_build": "GRCh37"}, {"pgs_id": "PGS1", "source": "pgs_catalog:PGS1"}]
)
def test_digest_requires_one_score_and_build(change: dict[str, str]) -> None:
    row = pgs.CatalogScoreTermRow.model_validate
    with pytest.raises(ValueError, match="one pgs_id and one source_build"):
        pgs.scoring_digest([row(BASE), row({**UNPLACED, **change})])


def test_scoring_digest_vocabulary_published() -> None:
    assert (
        set(field_vocabularies(pgs.PgsRow)["scoring_digest"]["options"])
        == pgs.VALID_SCORING_DIGEST_ALGORITHMS
    )


@pytest.mark.parametrize(
    "change",
    [
        {"source": "pgs_catalog:PGS1"},
        {"phenotype": "blue"},
        {"chrom": None},
        {"rsid": None, "chrom": None, "start": None},
        {"coefficient": "inf"},
        {"effect_allele_frequency": 1.1},
    ],
)
def test_catalog_row_refuses_malformed_fact(change: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        pgs.CatalogScoreTermRow.model_validate({**BASE, **change})


def test_two_alleles_have_distinct_keys_and_a_pinned_digest() -> None:
    row = pgs.CatalogScoreTermRow.model_validate
    a = row(BASE)
    g = row({**BASE, "effect_allele": "G", "other_allele": "A", "coefficient": "-0.25"})
    assert merge_key(a) == merge_key(row({**BASE, "effect_allele": "A"}))
    assert merge_key(a) != merge_key(g)
    assert (
        pgs.scoring_digest([g, a]) == "jdf1:3de272cc727616d9ffd661d0fca4c8061ba23a2fc441518f5a5d0182c54fe1bb"
    )
