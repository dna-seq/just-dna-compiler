"""A format-only reader can reproduce a bound score and diagnose an ambiguous edit (RM680)."""

import csv
from collections.abc import Callable
from pathlib import Path

import pytest
from just_dna_format.catalog_scores import effective_terms, override_rows
from just_dna_format.findings import CodedRefusal
from just_dna_format.integrity import fact_signature
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.scoring import ModelTermRow

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples/metaprs_cad"


def _rows(table: str) -> list[dict[str, str]]:
    with (_EXAMPLE / table).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _base() -> list[CatalogScoreTermRow]:
    return [
        CatalogScoreTermRow.model_validate({k: v for k, v in row.items() if v})
        for row in _rows("catalog_score_terms.csv")
    ]


def _edit(row: CatalogScoreTermRow, **changes: object) -> ModelTermRow:
    return ModelTermRow.model_validate(
        {
            "model": _rows("pgs.csv")[0]["model"],
            "rsid": row.rsid,
            "effect_allele": row.effect_allele,
            "coefficient": row.coefficient,
            **changes,
        }
    )


def test_catalog_replay_preserves_the_published_facts_and_zero_weights() -> None:
    base = _base()
    result = effective_terms(base_rows=base, override_rows=[])
    fields = tuple(
        k
        for k in CatalogScoreTermRow.model_fields
        if k not in {"pgs_id", "source", "source_build", "weight_type", "hm_match_pos"}
    )
    assert any(row.coefficient == 0 for row in base)
    assert [tuple(getattr(t, k) for k in fields) for t in result.terms] == [
        tuple(getattr(row, k) for k in fields) for row in base
    ]
    assert result.effective_signature == fact_signature(base, fields)
    assert effective_terms(base[::-1], []).effective_signature == result.effective_signature


def test_replay_matches_pristine_alleles_and_never_changes_inputs() -> None:
    a = _base()[0]
    assert a.rsid and a.other_allele
    g = a.model_copy(update={"effect_allele": a.other_allele, "other_allele": a.effect_allele})
    # The Catalog accepts an upper-case prefix. Authored terms require lower-case rs.
    upper = CatalogScoreTermRow.model_validate({**a.model_dump(), "rsid": a.rsid.upper()})
    base = [upper, g]
    remove = _edit(a, coefficient=0)
    replace = _edit(
        g,
        rsid=None,
        chrom=f"chr{g.chrom}",
        start=g.start,
        effect_allele=g.effect_allele.lower(),
        coefficient=-g.coefficient,
    )
    before = [r.model_dump() for r in (*base, remove, replace)]
    assert effective_terms(base, []).shared_sites == 1
    replay = effective_terms(base, [remove, replace])
    assert replay == effective_terms(base, [replace, remove])
    assert replay.shared_sites == replay.redundant == 0
    (term,) = replay.terms
    assert (term.rsid, term.effect_allele, term.other_allele, term.coefficient) == (
        g.rsid,
        g.effect_allele,
        g.other_allele,
        replace.coefficient,
    )
    assert before == [r.model_dump() for r in (*base, remove, replace)]


def test_frequency_changes_the_signature_but_not_the_calibration() -> None:
    first, second = _base()[:2]
    base = [first.model_copy(update={"effect_allele_frequency": 0.5})]
    result = effective_terms(base, [_edit(first), _edit(second, coefficient=0)])
    assert result.redundant == 2
    (term,) = result.terms
    assert term.effect_allele_frequency is None
    assert result.effective_signature == effective_terms([first], []).effective_signature
    assert result.effective_signature != effective_terms(base, []).effective_signature


def test_new_unplaced_event_keeps_the_sorted_other_alleles() -> None:
    first, second = _base()[:2]
    extra = _edit(second, ref="g", alts="t, a", effect_allele="t")
    replay = effective_terms([first], [_edit(first, coefficient=0), extra])
    (term,) = replay.terms
    assert (term.rsid, term.chrom, term.start) == (second.rsid, None, None)
    assert (term.effect_allele, term.other_allele) == ("T", "A,G")


def test_replay_refusal_codes_and_messages() -> None:
    first, second = _base()[:2]
    place = (first.chrom, first.start)
    edit = _edit(first)
    placed = _edit(first, chrom=first.chrom, start=first.start, rsid=None)
    ambiguous = second.model_copy(update={"rsid": first.rsid})
    many = [first.model_copy(update={"effect_allele": a}) for a in "TGCA"]
    cases = [
        (
            [first, first],
            [],
            "catalog_terms_repeated",
            f"repeated locus {place} with effect allele {first.effect_allele} in catalog_score_terms.csv",
        ),
        (
            [first, ambiguous],
            [edit],
            "score_override_unappliable",
            f"unplaced rsID {first.rsid} matches 2 Catalog loci",
        ),
        (
            [first],
            [edit, placed],
            "score_override_unappliable",
            f"repeated locus {place} for effect allele {first.effect_allele} in authored overrides",
        ),
        (
            [first],
            [_edit(first, phenotype="blue")],
            "score_override_unappliable",
            "a Catalog-bound score takes only locus terms with no phenotype",
        ),
        (
            [first],
            [edit.model_copy(update={"effect_allele": None})],
            "score_override_unappliable",
            "a locus term requires effect_allele to say which allele is counted",
        ),
        (
            many,
            [_edit(first, ref="A", alts="AT", effect_allele="AT")],
            "score_override_unappliable",
            f"override effect allele AT cannot match: {first.chrom}:{first.start} has "
            "4 base effect alleles: e.g. A; C; G (+1 more)",
        ),
    ]
    for base, edits, code, message in cases:
        with pytest.raises(CodedRefusal) as caught:
            effective_terms(base, edits)
        assert (caught.value.error.code, str(caught.value)) == (code, message)


def test_replay_requires_a_single_binding() -> None:
    first, second = _base()[:2]
    for base in ([], [first, second.model_copy(update={"source_build": "GRCh37"})]):
        with pytest.raises(
            ValueError, match="effective_terms requires terms of one pgs_id and one source_build"
        ):
            effective_terms(base, [])
    with pytest.raises(ValueError, match="effective_terms requires overrides of at most one model"):
        effective_terms([first], [_edit(first), _edit(second, model="metaprs_cad_supplement")])


def test_override_rows_keeps_authored_alleles_and_drops_a_filled_ref() -> None:
    """RM746: the artifact's rows replay without a hand step. A position is kept, and so are the stamps."""
    first, second = _base()[:2]
    by_rsid = _edit(first, coefficient=0)
    authored = _edit(second, ref="A", alts="G", effect_allele="G")
    filled = {
        **{name: getattr(by_rsid, name) for name in ModelTermRow.model_fields},
        "chrom": "1",
        "start": 7,
    }
    filled |= {"ref": "C", "a_parquet_only_column": 1}
    stated = {name: getattr(authored, name) for name in ModelTermRow.model_fields}
    with pytest.raises(ValueError, match="state ref and alts together"):
        ModelTermRow.model_validate({k: v for k, v in filled.items() if k in ModelTermRow.model_fields})

    one, two = override_rows([filled, stated])
    assert (one.chrom, one.start, one.ref, one.alts) == ("1", 7, None, None)
    assert (one.authored_ident, one.variant_key) == (by_rsid.authored_ident, by_rsid.variant_key)
    assert two == authored


def test_override_rows_refuses_a_row_that_cannot_say_what_was_authored() -> None:
    row = {name: getattr(_edit(_base()[0]), name) for name in ModelTermRow.model_fields}
    for unstated in (
        {**row, "authored_ident": None},
        {k: v for k, v in row.items() if k != "authored_ident"},
    ):
        with pytest.raises(ValueError, match="row 0 has no authored_ident"):
            override_rows([unstated])


class _Array:
    def __init__(self, values: list[str]) -> None:
        self.values = values

    def tolist(self) -> list[str]:
        return self.values.copy()


@pytest.mark.parametrize("wrap", [_Array, iter])
def test_override_rows_reads_array_and_one_shot_identifiers(wrap: Callable[[list[str]], object]) -> None:
    edit = _edit(_base()[0], ref="A", alts="G", effect_allele="G")
    assert edit.authored_ident
    row = {name: getattr(edit, name) for name in ModelTermRow.model_fields}
    row["authored_ident"] = wrap(edit.authored_ident)
    assert override_rows([row]) == [edit]


@pytest.mark.parametrize("scalar", ["rsid", b"rsid"])
def test_override_rows_refuses_scalar_identifiers(scalar: str | bytes) -> None:
    row = {name: getattr(_edit(_base()[0]), name) for name in ModelTermRow.model_fields}
    with pytest.raises(ValueError, match="row 0 has no authored_ident, so its authored alleles are unknown"):
        override_rows([{**row, "authored_ident": scalar}])


@pytest.mark.parametrize(
    "stamp",
    [
        [["ref", "alts"]],
        [b"ref"],
        [1],
        ["ref", None],
        ["ref,alts"],
        ["variant_key"],
        bytearray(b"ref"),
        memoryview(b"ref"),
        bytearray(),
        memoryview(b""),
    ],
)
def test_override_rows_refuses_non_identity_members(stamp: object) -> None:
    edit = _edit(_base()[0], ref="A", alts="G", effect_allele="G")
    row = {name: getattr(edit, name) for name in ModelTermRow.model_fields}
    with pytest.raises(ValueError, match="row 0 has no authored_ident, so its authored alleles are unknown"):
        override_rows([{**row, "authored_ident": stamp}])
