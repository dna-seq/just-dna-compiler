"""Scored outcomes, additive terms, published distributions, and Catalog bindings (RM542)."""

import csv
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, content_signature
from just_dna_compiler.draft import natural_key
from just_dna_compiler.hints import inspect_rows
from just_dna_format import integrity
from just_dna_format.base import (
    authored_field_names,
    content_identity_exclusions,
    field_first_seen,
    field_vocabularies,
)
from just_dna_format.keys import merge_key, row_key
from just_dna_format.meta import MetaRow
from just_dna_format.pgs import VALID_SCORING_DIGEST_ALGORITHMS, VALID_TRAINING_ANCESTRY, PgsRow
from just_dna_format.pgx import HaplotypeRow
from just_dna_format.reference import _ALL_MODELS
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.spec import StudyRow
from just_dna_format.vocab import VALID_SUPERPOPULATIONS
from pydantic import BaseModel, ValidationError

LOCI = ("rs12913832", "rs1800407", "rs12896399", "rs16891982", "rs1393350", "rs12203592")
MEMBER = "model_terms[model=irisplex]"
EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"


def test_irisplex_two_equations_and_reference_class() -> None:
    classes = ("blue", "intermediate", "brown")
    outcomes = [
        MetaRow(
            members=MEMBER,
            link="multinomial_logit",
            phenotype=label,
            versus="brown" if label != "brown" else None,
            weight_coverage_floor=1.0,
        )
        for label in classes
    ]
    assert {(row.phenotype, row.versus) for row in outcomes} == {
        ("blue", "brown"),
        ("intermediate", "brown"),
        ("brown", None),
    }
    # Synthetic coefficients and counted alleles exercise the published equation shape only.
    for outcome in outcomes:
        if outcome.versus is None:
            continue
        equation = {"model": "irisplex", "phenotype": outcome.phenotype}
        constant = ModelTermRow.model_validate({**equation, "covariate": "constant", "coefficient": -0.25})
        assert constant.variant_key is None
        terms = [
            ModelTermRow.model_validate(
                {**equation, "rsid": rsid, "effect_allele": "A", "coefficient": index / 10}
            )
            for index, rsid in enumerate(LOCI, start=1)
        ]
        assert {term.variant_key for term in terms} == set(LOCI)
        for term in [constant, *terms]:
            assert term.phenotype == outcome.phenotype
            assert ModelTermRow.model_validate(term.model_dump()) == term


def test_term_surface_and_coefficient_payload() -> None:
    assert tuple(ModelTermRow.model_fields) == (
        "model",
        "phenotype",
        "rsid",
        "chrom",
        "start",
        "ref",
        "alts",
        "gene",
        "effect_allele",
        "covariate",
        "coefficient",
        "effect_allele_frequency",
        "variant_key",
        "authored_ident",
    )
    assert ModelTermRow._KEY_FIELDS == ("model", "phenotype", "variant_key", "effect_allele", "covariate")
    # `alts` is authored on a term (the pm's just-prs survey, repair 3); only the identity is stamped.
    assert set(ModelTermRow.model_fields) - set(authored_field_names(ModelTermRow)) == {
        "variant_key",
        "authored_ident",
    }
    cells = {"model": "local", "chrom": "15", "start": 0, "effect_allele": "a", "effect_allele_frequency": 1}
    one, other = [
        ModelTermRow.model_validate({**cells, "coefficient": spelling}) for spelling in ("0.50", "0.5")
    ]
    assert one == other
    assert (
        one.variant_key
        == HaplotypeRow(chrom=one.chrom, start=one.start, allele="a", haplotype_name="probe").variant_key
    )
    restamped = ModelTermRow.model_validate({**one.model_dump(), "variant_key": "rs1"})
    assert restamped.variant_key == one.variant_key
    changed = ModelTermRow.model_validate({**cells, "coefficient": -1})
    assert row_key(one, ModelTermRow._KEY_FIELDS) == row_key(changed, ModelTermRow._KEY_FIELDS)
    assert (one.start, one.effect_allele, one.coefficient, one.phenotype) == (0, "a", 0.5, None)


@pytest.mark.parametrize(
    ("cells", "phrase"),
    [
        ({}, r"rsid or chrom \+ start, or covariate=constant"),
        ({"chrom": "15"}, r"rsid or chrom \+ start, or covariate=constant"),
        ({"rsid": LOCI[0]}, "locus term requires effect_allele"),
        ({"chrom": "15", "start": -1, "effect_allele": "a"}, "greater than or equal to 0"),
        ({"rsid": LOCI[0], "effect_allele": "A", "alts": "T"}, "state ref and alts together"),
        ({"covariate": "constant", "requires_callable": False}, "Extra inputs are not permitted"),
        ({"rsid": LOCI[0], "effect_allele": "?"}, "effect_allele must be nucleotides"),
        ({"covariate": "age"}, "measured covariates.*genotype-indicator terms.*0.12"),
        *[
            ({"covariate": "constant", field: value}, f"constant row cannot state {field}")
            for field, value in (
                ("rsid", LOCI[0]),
                ("chrom", "1"),
                ("start", 0),
                ("ref", "a"),
                ("alts", "g"),
                ("gene", "HERC2"),
                ("effect_allele", "c"),
                ("effect_allele_frequency", 0),
            )
        ],
    ],
)
def test_refused_term(cells: dict[str, object], phrase: str) -> None:
    with pytest.raises(ValidationError, match=phrase):
        ModelTermRow.model_validate({"model": "irisplex", "coefficient": 0.25, **cells})


def test_reference_surface_and_citation() -> None:
    assert tuple(ScoreReferenceRow.model_fields) == (
        "model",
        "ancestry",
        "cohort",
        "statistic",
        "level",
        "value",
        "pmid",
        "doi",
        "phenotype",
    )
    assert ScoreReferenceRow._KEY_FIELDS == ("model", "ancestry", "cohort", "statistic", "level", "phenotype")
    assert field_first_seen(ScoreReferenceRow)["phenotype"] == "0.16.0"
    row = ScoreReferenceRow.model_validate(
        {
            "model": "local",
            "ancestry": "EUR",
            "cohort": "FIN",
            "statistic": "sd",
            "value": 1,
            "pmid": "NONE",
            "doi": "10.1000/xyz",
        }
    )
    legacy = ("local", "EUR", "fin", "sd", None)
    assert natural_key(row) == merge_key(row) == legacy
    assert (row.level, row.ancestry, row.cohort, row.doi) == (None, "EUR", "FIN", "10.1000/xyz")


@pytest.mark.parametrize(
    ("cells", "phrase"),
    [
        ({"statistic": "auc", "level": 0}, "auc cannot state level"),
        ({"statistic": "auc", "value": -0.01}, "auc requires value"),
        ({"statistic": "auc", "value": 1.01}, "auc requires value"),
        ({"statistic": "mean", "phenotype": "blue"}, "mean cannot state phenotype"),
        ({"statistic": "sd", "phenotype": "blue"}, "sd cannot state phenotype"),
        ({"statistic": "quantile", "level": 0, "phenotype": "blue"}, "quantile cannot state phenotype"),
        ({"statistic": "quantile"}, "quantile requires level"),
        *[({"statistic": stat, "level": "0.5"}, f"{stat} cannot state level") for stat in ("mean", "sd")],
        ({"statistic": "sd", "value": 0}, "sd requires value greater than zero"),
        ({"ancestry": "pooled"}, "ancestry must be one of"),
        ({"statistic": "median"}, "statistic must be one of"),
        ({"doi": "invalid"}, "doi must contain a DOI token"),
        ({"pmid": "NONE"}, "doi is empty"),
        ({"pmid": "PMC3110566"}, "names PubMed Central id"),
        ({"pgs_id": "PGS000135"}, "Extra inputs are not permitted"),
    ],
)
def test_refused_reference(cells: dict[str, object], phrase: str) -> None:
    with pytest.raises(ValidationError, match=phrase):
        ScoreReferenceRow.model_validate({"model": "local", "statistic": "mean", "value": 1, **cells})


_DOUBLES = [
    ("ModelTermRow", "coefficient", {"model": "local", "covariate": "constant"}),
    (
        "ModelTermRow",
        "effect_allele_frequency",
        {"model": "local", "rsid": LOCI[0], "effect_allele": "a", "coefficient": 1},
    ),
    ("ScoreReferenceRow", "value", {"model": "local", "statistic": "mean"}),
    ("ScoreReferenceRow", "level", {"model": "local", "statistic": "quantile", "value": 1}),
    ("MetaRow", "weight_coverage_floor", {"members": MEMBER, "link": "identity"}),
    ("PgsRow", "weight_coverage_floor", {"pgs_id": "PGS000135"}),
]


@pytest.mark.parametrize(("model", "field", "cells"), _DOUBLES)
def test_canonical_double(model: str, field: str, cells: dict[str, object]) -> None:
    row = _ALL_MODELS[model].model_validate({**cells, field: "-0.0"})
    assert str(getattr(row, field)) == "0.0"
    for value in ("nan", "inf", "-inf"):
        with pytest.raises(ValidationError, match=f"{field} must be a finite number"):
            _ALL_MODELS[model].model_validate({**cells, field: value})


@pytest.mark.parametrize(
    ("model", "field", "cells"), [case for case in _DOUBLES if case[1] not in {"coefficient", "value"}]
)
def test_closed_unit_interval(model: str, field: str, cells: dict[str, object]) -> None:
    for boundary in (0, 1):
        assert getattr(_ALL_MODELS[model].model_validate({**cells, field: boundary}), field) == boundary
    for outside in (-0.01, 1.01):
        with pytest.raises(ValidationError, match=field):
            _ALL_MODELS[model].model_validate({**cells, field: outside})


@pytest.mark.parametrize("algorithm", sorted(VALID_SCORING_DIGEST_ALGORITHMS))
def test_catalog_binding(algorithm: str) -> None:
    digest = algorithm + ":" + "ab" * 32
    row = PgsRow.model_validate(
        {
            "pgs_id": "PGS000135",
            "model": "local",
            "scoring_digest": digest,
            "match_rate_floor": 0.25,
            "weight_coverage_floor": 0.5,
            "training_ancestry": "EUR;AFR;EUR",
        }
    )
    assert (row.scoring_digest, row.match_rate_floor, row.weight_coverage_floor) == (digest, 0.25, 0.5)
    assert row.training_ancestry == ["EUR", "AFR", "EUR"]


@pytest.mark.parametrize(
    ("digest", "phrase"),
    [
        ("a" * 64, "prefix the 64 hex digits.*jdf1"),
        ("aB" * 32, "prefix the 64 hex digits.*jdf1"),
        # just-prs's version prefix, and a well-formed algorithm the format does not define.
        ("v1:" + "a" * 64, "names algorithm 'v1'.*jdf1"),
        ("prs1:" + "a" * 64, "names algorithm 'prs1'.*jdf1"),
        *[
            (bad, "<algorithm>:<64 lowercase hex>")
            for bad in (
                "jdf0:" + "a" * 64,
                "jdf01:" + "a" * 64,
                "jdf1:" + "A" * 64,
                "jdf1:abc",
                "JDF1:" + "a" * 64,
            )
        ],
    ],
)
def test_catalog_pin_refusals(digest: str, phrase: str) -> None:
    with pytest.raises(ValidationError, match=phrase):
        PgsRow(pgs_id="PGS000135", model="local", scoring_digest=digest)


def test_catalog_pin_needs_its_local_handle() -> None:
    with pytest.raises(ValidationError, match="model is empty"):
        PgsRow(pgs_id="PGS000135", scoring_digest="jdf1:" + "ab" * 32)


def test_shown_meta_key_omits_only_the_absent_phenotype() -> None:
    row = MetaRow(members="variants[rsid=rs1]", conclusion="a finding")
    legacy = (row.members_key, row.trait_efo_id, row.sex, row.drug)
    assert natural_key(row) == merge_key(row) == legacy
    stated = MetaRow(**row.model_dump(exclude_none=True), phenotype="Blue")
    assert natural_key(stated) == merge_key(stated) == (*legacy, "blue")
    csv_text = f"members,conclusion\n{row.members},one\n{row.members},two\n"
    messages = [finding.message for finding in inspect_rows("meta.csv", csv_text).findings]
    assert any(message.endswith(f"same key {legacy}") for message in messages)


def _authors_a_0_12_meta_column(example: Path) -> bool:
    """Whether some meta row states a 0.12 column (Hart's rules state `phenotype`), so its identity moves by design."""
    added = {name for name, version in field_first_seen(MetaRow).items() if version == "0.12.0"}
    with (example / "meta.csv").open(newline="", encoding="utf-8") as handle:
        return any(row.get(name) for row in csv.DictReader(handle) for name in added)


@pytest.mark.parametrize(
    "example",
    # A module that carries a model authors 0.12 tables, and one whose meta rows state a 0.12 column authors
    # 0.12 cells, so the identity of either moves with them by design.
    sorted(
        p.parent
        for p in EXAMPLES.glob("*/meta.csv")
        if not (p.parent / "model_terms.csv").is_file() and not _authors_a_0_12_meta_column(p.parent)
    ),
    ids=lambda p: p.name,
)
def test_unscored_reference_keeps_its_published_content_signature(
    example: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = compile_module(example, tmp_path)
    assert result.success and result.manifest is not None, result.errors

    def without_scoring_columns(model: type[BaseModel]) -> set[str]:
        excluded = set(content_identity_exclusions(model))
        if model in (MetaRow, PgsRow):
            excluded.update(name for name, version in field_first_seen(model).items() if version == "0.12.0")
        return excluded

    monkeypatch.setattr(integrity, "content_identity_exclusions", without_scoring_columns)
    assert result.manifest.content_signature == content_signature(example)


@pytest.mark.parametrize(
    ("model", "valid", "field"),
    [
        *[
            ("ModelTermRow", {"model": "local", "coefficient": 1, "covariate": "constant"}, field)
            for field in ("model", "coefficient")
        ],
        *[
            ("ScoreReferenceRow", {"model": "local", "value": 1, "statistic": "mean"}, field)
            for field in ("model", "statistic", "value")
        ],
    ],
)
def test_new_table_required_fields(model: str, valid: dict[str, object], field: str) -> None:
    with pytest.raises(ValidationError) as caught:
        _ALL_MODELS[model].model_validate({k: v for k, v in valid.items() if k != field})
    assert {(e["loc"], e["msg"]) for e in caught.value.errors()} == {((field,), "Field required")}


def test_scoring_reuses_the_published_ancestry_vocabularies() -> None:
    assert field_vocabularies(MetaRow)["training_ancestry"] == field_vocabularies(PgsRow)["training_ancestry"]
    # A reference cohort can be pooled, as a training cohort can (RM732). A study's estimate names its ancestries.
    assert (
        field_vocabularies(ScoreReferenceRow)["ancestry"] == field_vocabularies(PgsRow)["training_ancestry"]
    )


def test_required_alternatives_list_the_scored_statement_and_the_intercept() -> None:
    assert MetaRow.REQUIRED_ANY_OF[:2] == ({"conclusion"}, {"link"})
    assert ModelTermRow.REQUIRED_ANY_OF == ({"rsid"}, {"chrom", "start"}, {"covariate"})


# ── model_terms.alts is authored (the pm's just-prs survey, repair 3) ──


def _locus_term(**cells: object) -> dict[str, object]:
    return {
        "model": "irisplex",
        "phenotype": "blue",
        "chrom": "15",
        "start": 28120472,
        "coefficient": 0.5,
        **cells,
    }


def test_an_indel_term_states_ref_and_alts() -> None:
    with pytest.raises(ValidationError, match="an indel term must state ref and alts"):
        ModelTermRow(**_locus_term(effect_allele="AT"))
    row = ModelTermRow(**_locus_term(effect_allele="AT", ref="A", alts="AT"))
    assert (row.ref, row.alts, row.effect_allele) == ("A", "AT", "AT")


@pytest.mark.parametrize("cells", [{"ref": "A"}, {"alts": "G"}])
def test_ref_and_alts_are_stated_together(cells: dict[str, str]) -> None:
    with pytest.raises(ValidationError, match="state ref and alts together"):
        ModelTermRow(**_locus_term(effect_allele="G", **cells))


def test_the_counted_allele_is_ref_or_one_of_alts() -> None:
    with pytest.raises(ValidationError, match="is neither ref"):
        ModelTermRow(**_locus_term(effect_allele="C", ref="A", alts="G,T"))
    assert ModelTermRow(**_locus_term(effect_allele="a", ref="A", alts="G,T")).effect_allele.upper() == "A"
    assert ModelTermRow(**_locus_term(effect_allele="T", ref="A", alts="G, T")).alts == "G, T"


def test_a_constant_row_states_no_alts() -> None:
    with pytest.raises(ValidationError, match="cannot state alts"):
        ModelTermRow(model="irisplex", phenotype="blue", covariate="constant", coefficient=1.0, alts="G")


def test_a_pooled_cohort_is_multi_on_this_table_and_on_no_table_of_one_ancestry() -> None:
    """RM732 part 2: `multi` tells a pooled cohort from an unstated one, and widens no other table's `ancestry`."""
    cells = {"model": "m", "cohort": "pooled", "statistic": "mean", "value": 1.0}
    assert ScoreReferenceRow.model_validate({**cells, "ancestry": "multi"}).ancestry == "multi"
    assert ScoreReferenceRow.model_validate(cells).ancestry is None
    assert VALID_TRAINING_ANCESTRY - VALID_SUPERPOPULATIONS == {"multi"}
    binds = {
        model.__name__
        for model in _ALL_MODELS.values()
        if "ancestry" in model.model_fields
        and "multi" in (field_vocabularies(model).get("ancestry") or {}).get("options", ())
    }
    assert binds == {"ScoreReferenceRow"}
    with pytest.raises(ValidationError, match="ancestry"):
        StudyRow.model_validate({"rsid": "rs1", "pmid": "1", "ancestry": "multi"})


def test_an_empty_ancestry_is_unstated_and_matches_nobody() -> None:
    """RM732: an empty `ancestry` has a stated meaning, where a reader of the field looks (description, TABLES)."""
    description = ScoreReferenceRow.model_fields["ancestry"].description or ""
    assert "Empty means the ancestry is unstated" in description
    assert "Never read multi or an empty cell as matching any one person's ancestry" in description
    tables = (Path(__file__).resolve().parents[2] / "docs" / "TABLES.md").read_text()
    section = tables.split("## score_references.csv", 1)[1].split("\n## ", 1)[0]
    assert "An empty `ancestry` means the ancestry of the reference population is unstated" in section


@pytest.mark.parametrize("value", [0, 0.5, 1])
def test_auc_is_unitless_and_includes_both_endpoints(value: float) -> None:
    # Made-up values, including a pooled cohort.
    row = ScoreReferenceRow.model_validate(
        {"model": "local", "ancestry": "multi", "statistic": "auc", "value": value}
    )
    assert (row.value, row.ancestry, row.phenotype, row.level) == (value, "multi", None, None)
    assert "not in the model's score units" in (ScoreReferenceRow.model_fields["value"].description or "")


def test_examples_keep_their_pre_auc_signatures(monkeypatch: pytest.MonkeyPatch) -> None:
    specs = sorted(p.parent for p in EXAMPLES.glob("*/module_spec.yaml"))
    signatures = {spec: content_signature(spec) for spec in specs}

    def without_auc_class(model: type[BaseModel]) -> set[str]:
        excluded = set(content_identity_exclusions(model))
        if model is ScoreReferenceRow:
            excluded.add("phenotype")
        return excluded

    monkeypatch.setattr(integrity, "content_identity_exclusions", without_auc_class)
    assert signatures == {spec: content_signature(spec) for spec in specs}
