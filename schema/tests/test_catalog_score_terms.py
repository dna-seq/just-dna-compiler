"""The published jdf1 byte contract, independent of fact-signature evolution."""

import csv
import gzip
import hashlib
import random
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from just_dna_format import pgs
from just_dna_format.base import field_vocabularies
from just_dna_format.findings import CodedRefusal
from just_dna_format.keys import merge_key
from pydantic import ValidationError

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


def _columns(rows: Sequence[Mapping[str, object]]) -> dict[str, list[object]]:
    return {name: [row.get(name) for row in rows] for name in ("pgs_id", "source_build", *pgs._JDF1_FIELDS)}


def _row_digest(rows: Sequence[Mapping[str, object]]) -> str:
    return pgs.scoring_digest([pgs.CatalogScoreTermRow.model_validate(row) for row in rows])


def test_columns_pin_without_row_models(monkeypatch: pytest.MonkeyPatch) -> None:
    class UnexpectedRow(pgs.CatalogScoreTermRow):
        def model_post_init(self, context: object) -> None:
            pytest.fail("the column path constructed a row")

    monkeypatch.setattr(pgs, "CatalogScoreTermRow", UnexpectedRow)
    assert pgs.scoring_digest_columns(**_columns([UNPLACED, BASE])) == EXPECTED


_PGS_FILES = Path(__file__).resolve().parents[2] / "enricher/tests/fixtures/pgs"


def _harmonized_rows(path: Path) -> list[pgs.CatalogScoreTermRow]:
    score = path.name.split("_")[0]
    with gzip.open(path, "rt") as stream:
        reader = csv.DictReader((line for line in stream if not line.startswith("#")), delimiter="\t")
        return [
            pgs.CatalogScoreTermRow(
                pgs_id=score,
                source_build="GRCh38",
                source=f"pgs_catalog:{score}",
                rsid=r["hm_rsID"] or r.get("rsID") or None,
                chrom=r["hm_chr"] if r["hm_pos"] else None,
                start=int(r["hm_pos"]) if r["hm_pos"] else None,
                effect_allele=r["effect_allele"],
                other_allele=r["other_allele"] or None,
                coefficient=float(r["effect_weight"]),
            )
            for r in reader
        ]


@pytest.mark.parametrize("path", sorted(_PGS_FILES.glob("*_hmPOS_GRCh38.txt.gz")), ids=lambda p: p.name)
def test_columns_on_harmonized_scores(path: Path) -> None:
    score = path.name.split("_")[0]
    pins = dict(line.split() for line in (_PGS_FILES / "ebi.jdf1").read_text().splitlines())
    rows = _harmonized_rows(path)
    expected = pgs.scoring_digest(rows)
    assert expected == pins[score]
    columns = _columns([row.model_dump() for row in reversed(rows)])
    assert pgs.scoring_digest_columns(**columns) == expected
    rng = random.Random(682)
    dirty = [
        {
            **r.model_dump(),
            "rsid": r.rsid.upper() if r.rsid and rng.getrandbits(1) else r.rsid,
            "chrom": f"chr{r.chrom}" if r.chrom and rng.getrandbits(1) else r.chrom,
            "effect_allele": rng.choice([r.effect_allele, r.effect_allele.lower()]),
            "coefficient": rng.choice([r.coefficient, f"{r.coefficient:.17e}"]),
        }
        for r in rows
    ]
    rng.shuffle(dirty)
    assert _row_digest(dirty) == pgs.scoring_digest_columns(**_columns(dirty)) == expected


@pytest.mark.parametrize(
    "path",
    sorted((Path(__file__).resolve().parents[2] / "reference_examples").glob("*/catalog_score_terms.csv")),
    ids=lambda path: path.parent.name,
)
def test_columns_match_every_example_score(path: Path) -> None:
    scores: dict[tuple[str, str], list[dict[str, str | None]]] = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            score = record["pgs_id"], record["source_build"]
            scores.setdefault(score, []).append({name: value or None for name, value in record.items()})
    assert scores
    for rows in scores.values():
        assert pgs.scoring_digest_columns(**_columns(rows)) == _row_digest(rows)


def test_columns_keep_indels_multiple_alleles_and_signed_zero() -> None:
    path = _PGS_FILES / "PGS000007_hmPOS_GRCh38.txt.gz"
    rows = _harmonized_rows(path)
    columns = _columns([r.model_dump() for r in rows])
    expected = pgs.scoring_digest(rows)
    assert any(r.other_allele and len(r.effect_allele) != len(r.other_allele) for r in rows)
    by_site: dict[tuple[str | None, int | None], set[str]] = {}
    for r in rows:
        by_site.setdefault((r.chrom, r.start), set()).add(r.effect_allele)
    assert any(len(alleles) > 1 for alleles in by_site.values())
    assert 0.0 in columns["coefficient"]
    columns["coefficient"] = [-0.0 if w == 0.0 else w for w in columns["coefficient"]]
    assert pgs.scoring_digest_columns(**columns) == expected


def test_columns_unplaced_catalog_term() -> None:
    # PGS000018_hmPOS_GRCh38, hm_source Unknown. The original chr_position is not a placement.
    term = {
        "pgs_id": "PGS000018",
        "source_build": "GRCh38",
        "source": "pgs_catalog:PGS000018",
        "rsid": "rs78201361",
        "effect_allele": "T",
        "other_allele": "C",
        "coefficient": -3.85781e-05,
    }
    assert pgs.scoring_digest_columns(**_columns([term])) == _row_digest([term])


def test_columns_random_spellings_and_order() -> None:
    rng = random.Random(682)
    for _ in range(32):
        placed = {
            **BASE,
            "rsid": rng.choice(["rs12913832", "RS12913832", "Rs12913832"]),
            "chrom": rng.choice(["15", "chr15", "CHR15"]),
            "start": rng.choice(["028120472", "28120472.0", 28120472]),
            "effect_allele": rng.choice(["A", "a"]),
            "other_allele": rng.choice(["g", "G"]),
            "coefficient": rng.choice(["0.500", "5e-1", 0.5]),
        }
        unplaced = {**UNPLACED, "coefficient": rng.choice(["-0", 0, -0.0, "0e2"])}
        rows = [placed, unplaced]
        rng.shuffle(rows)
        assert _row_digest(rows) == EXPECTED
        assert pgs.scoring_digest_columns(**_columns(rows)) == EXPECTED


def test_columns_render_coerced_cells_like_rows() -> None:
    rows = [
        {**BASE, "rsid": "RS12913832", "start": str(index), "coefficient": weight}
        for index, weight in enumerate((-0.0, "0.50", 1e-7, 1e16, 1e22))
    ]
    assert pgs.scoring_digest_columns(**_columns(rows)) == _row_digest(rows)


@pytest.mark.parametrize("change", [{"start": -1}, {"coefficient": "inf"}, {"rsid": " RS12913832 "}])
def test_batch_refusal_identifies_the_first_bad_index(change: dict[str, object]) -> None:
    bad = {**BASE, **change}
    with pytest.raises(ValidationError) as row_error:
        _row_digest([bad])
    with pytest.raises(ValidationError) as column_error:
        pgs.scoring_digest_columns(**_columns([UNPLACED, bad, bad]))
    assert [(e["loc"], e["type"]) for e in column_error.value.errors()] == [
        ((1,), row_error.value.errors()[0]["type"])
    ]


def test_columns_reject_canonical_duplicate() -> None:
    rows = [BASE, UNPLACED, {**BASE, "chrom": "15", "coefficient": 0.5, "effect_allele": "A"}]
    with pytest.raises(CodedRefusal) as row_error:
        _row_digest(rows)
    with pytest.raises(CodedRefusal) as column_error:
        pgs.scoring_digest_columns(**_columns(rows))
    assert column_error.value.error == row_error.value.error
    assert column_error.value.error.code == row_error.value.error.code


@pytest.mark.parametrize(
    "change",
    [
        {"rsid": None, "chrom": None, "start": None},
        {"chrom": None},
        {"start": None},
        {"rsid": "bad"},
        {"chrom": 1},
        {"start": -1},
        {"start": 1.5},
        {"effect_allele": None},
        {"other_allele": "A/G"},
        {"effect_allele": " a ", "other_allele": ""},
        {"effect_allele": "A", "other_allele": " g "},
        {"coefficient": "inf"},
        {"coefficient": float("nan")},
        {"pgs_id": "invalid", "source": "pgs_catalog:invalid"},
        {"source_build": " "},
    ],
)
def test_columns_refuse_invalid_cells(change: dict[str, object]) -> None:
    rows = [{**BASE, **change}]
    with pytest.raises(ValueError) as row_error:
        _row_digest(rows)
    with pytest.raises(ValueError) as column_error:
        pgs.scoring_digest_columns(**_columns(rows))
    # One bad cell is one refusal, whichever route a caller took (RM733).
    assert type(column_error.value) is type(row_error.value) is ValidationError


@pytest.mark.parametrize(
    "change", [None, {"pgs_id": "PGS1", "source": "pgs_catalog:PGS1"}, {"source_build": "GRCh37"}]
)
def test_columns_require_one_score_and_build(change: dict[str, str] | None) -> None:
    rows = [] if change is None else [BASE, {**UNPLACED, **change}]
    with pytest.raises(ValueError) as error:
        _row_digest(rows)
    with pytest.raises(ValueError, match=str(error.value)):
        pgs.scoring_digest_columns(**_columns(rows))


@pytest.mark.parametrize("name", _columns([]))
def test_columns_never_truncate_a_score(name: str) -> None:
    columns = _columns([BASE, UNPLACED])
    columns[name].pop()
    with pytest.raises(ValueError, match="same length"):
        pgs.scoring_digest_columns(**columns)


def test_columns_keep_wire_order_and_numeric_types() -> None:
    rows = [
        {**BASE, "rsid": None, "chrom": 'α"1', "start": start, "coefficient": weight}
        for start, weight in [(2, 1), (10, "1e16"), (0, "0.00001"), (2, 0)]
    ]
    assert pgs.scoring_digest_columns(**_columns(rows)) == _row_digest(rows)
