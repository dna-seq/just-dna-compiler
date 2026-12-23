"""The meta-table's row model and its member grammar (RM28 / RM323 / RM324 / RM327 / RM330, 0.8).

`meta.csv` maps a composite statement — one or more members, each an item of a single-statement table —
to a finding and/or the per-locus facts. Every member is written in one grammar,
`table[column=value, column=value]`, and members are joined by `&` at bracket depth 0
(`proposals/PROPOSAL_0_8_PT2.md` §3 items 1–6). These tests pin the model half: the parser, the key, and
every refusal that needs no other table. The refusals that need the module (a `tier` with no scale, a
member matching nothing, an ambiguous locus) are pinned against the real compile path in the compiler's
`test_meta_compile.py`.
"""

import pytest
from just_dna_format.base import case_insensitive_allele_fields, field_vocabularies
from just_dna_format.meta import (
    META_MEMBER_TABLES,
    MetaMember,
    MetaRow,
    MetaSelectorError,
    allele_bearing,
    canonical_value,
    member_rank,
    normalize_members,
    parse_members,
    selectable_columns,
)
from just_dna_format.pgx import DiplotypeRow
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import COMPARISON_KEYS
from pydantic import ValidationError


def _row(**cells: str) -> MetaRow:
    return MetaRow.model_validate(cells)


# ── the grammar ──────────────────────────────────────────────────────────────────────────────────


def test_one_member_parses_into_table_and_conditions() -> None:
    (member,) = parse_members("variants[variant_key=rs429358, genotype=C/C]")
    assert member == MetaMember("variants", (("variant_key", "rs429358"), ("genotype", "C/C")))


def test_members_split_on_ampersand_at_depth_zero_only() -> None:
    """RM253's DPYD names carry `&` inside a value, and a phased genotype carries `|`: both are data."""
    members = parse_members(
        "allele_function[gene=DPYD, allele=c.1129-5923C>G&c.1236G>A(HapB3)] & variants[variant_key=rs1, genotype=A|G]"
    )
    assert [m.table for m in members] == ["allele_function", "variants"]
    assert dict(members[0].conditions)["allele"] == "c.1129-5923C>G&c.1236G>A(HapB3)"
    assert dict(members[1].conditions)["genotype"] == "A|G"


def test_a_value_may_carry_spaces() -> None:
    (member,) = parse_members("diplotypes[gene=TPMT, phenotype=Poor Metabolizer]")
    assert dict(member.conditions)["phenotype"] == "Poor Metabolizer"


@pytest.mark.parametrize(
    ("cell", "char"),
    [
        ("variants[gene=A[1]]", "["),
        ("variants[gene=A]]", "]"),
        ("variants[gene=a=b]", "="),
        ("variants[gene=APOE,TOMM40]", ","),
    ],
)
def test_a_forbidden_character_in_a_value_is_refused_naming_it(cell: str, char: str) -> None:
    with pytest.raises(MetaSelectorError) as info:
        parse_members(cell)
    assert repr(char) in str(info.value)


@pytest.mark.parametrize(
    ("cell", "phrase"),
    [
        ("studies[pmid=123]", "selectors over studies.csv are out of bounds"),
        ("haplotypes[haplotype_name=*2]", "not a member table"),
        ("frobnicate[gene=A]", "not a member table"),
        ("variants[colour=blue]", "variants.csv has no column 'colour'"),
        ("variants[gene!=APOE]", "negation is out of bounds"),
        ("variants[start>=100]", "ranges are out of bounds"),
        ("variants[start<100]", "ranges are out of bounds"),
        ("variants[gene=A] | variants[gene=B]", "OR is out of bounds"),
        ("variants[diplotypes.gene=APOE]", "joins across tables are out of bounds"),
        ("variants[]", "names no condition"),
        ("variants[gene=]", "empty value"),
        ("variants[gene=A] & ", "an empty member"),
        ("variants gene=A", "is not table[column=value"),
        ("variants[gene=A, gene=B]", "names column 'gene' twice"),
        ("variants[gene=A] & variants[gene=A]", "names one member twice"),
    ],
)
def test_each_bound_is_refused_with_its_own_message(cell: str, phrase: str) -> None:
    with pytest.raises(MetaSelectorError) as info:
        parse_members(cell)
    assert phrase in str(info.value)


def test_variant_key_is_selectable_though_the_compiler_stamps_it() -> None:
    """`variants[variant_key=…]` is the canonical locus member; an authored-only roster would refuse it."""
    (member,) = parse_members("variants[variant_key=rs10455872]")
    assert member.conditions == (("variant_key", "rs10455872"),)


def test_member_tables_are_the_four_the_pm_set() -> None:
    assert set(META_MEMBER_TABLES) == {"variants", "diplotypes", "pharm_variants", "allele_function"}
    assert META_MEMBER_TABLES["variants"] is VariantRow


# ── the key ──────────────────────────────────────────────────────────────────────────────────────


def test_member_order_and_condition_order_do_not_change_the_key() -> None:
    a = normalize_members("variants[genotype=C/T, variant_key=rs1] & allele_function[gene=APOE, allele=ε4]")
    b = normalize_members("allele_function[allele=ε4, gene=APOE] & variants[variant_key=rs1, genotype=C/T]")
    assert a == b


# RM543 (D5): anything keyed is normalized before it is compared or hashed. Each pair is one value
# spelled two ways; the old `normalize_members` kept the spelling, so every pair below was two keys.
_TWO_SPELLINGS = [
    ("variants[genotype=G/A]", "variants[genotype=A/G]"),
    ("variants[genotype=a/g]", "variants[genotype=A/G]"),
    ("variants[rsid=RS123]", "variants[rsid=rs123]"),
    ("variants[variant_key=RS123]", "variants[variant_key=rs123]"),
    ("variants[weight=0.50]", "variants[weight=0.5]"),
    ("variants[weight=1]", "variants[weight=1.0]"),
    ("variants[clinvar=TRUE]", "variants[clinvar=true]"),
    ("variants[gene=apoe]", "variants[gene=APOE]"),
    ("variants[chrom=chr12]", "variants[chrom=12]"),
    (
        "allele_function[gene=CYP2C19, function_status=no-function]",
        "allele_function[gene=CYP2C19, function_status=no_function]",
    ),
    ("allele_function[gene=CYP2D6, activity_value=0.50]", "allele_function[gene=CYP2D6, activity_value=0.5]"),
    (
        "diplotypes[gene=TPMT, haplotype_a=*3A, haplotype_b=*1]",
        "diplotypes[gene=TPMT, haplotype_a=*1, haplotype_b=*3A]",
    ),
]


@pytest.mark.parametrize(("one", "other"), _TWO_SPELLINGS)
def test_two_spellings_of_one_value_are_one_key(one: str, other: str) -> None:
    assert normalize_members(one) == normalize_members(other)


@pytest.mark.parametrize(("one", "other"), _TWO_SPELLINGS)
def test_two_spellings_in_one_cell_are_one_member_named_twice(one: str, other: str) -> None:
    with pytest.raises(MetaSelectorError, match="names one member twice"):
        parse_members(f"{one} & {other}")


@pytest.mark.parametrize(("one", "other"), _TWO_SPELLINGS)
def test_the_key_is_a_fixed_point(one: str, other: str) -> None:
    key = normalize_members(one)
    assert normalize_members(key) == key


def test_a_phased_genotype_keeps_its_order() -> None:
    # P7 pins the authored order of a phased call: `A|G` and `G|A` are two claims, so two keys.
    assert normalize_members("variants[genotype=A|G]") != normalize_members("variants[genotype=G|A]")
    assert normalize_members("variants[genotype=a|g]") == normalize_members("variants[genotype=A|G]")


def test_a_value_the_column_refuses_stays_as_written() -> None:
    # Not a new refusal: the matcher's matches-nothing finding still names it as the author wrote it.
    assert canonical_value("variants", "weight", "heavy") == "heavy"
    assert canonical_value("variants", "rsid", "rsX1") == "rsX1"


def test_the_authored_cell_stays_verbatim_beside_the_canonical_key() -> None:
    row = _row(members="variants[weight=0.50, genotype=G/A]", tier="A")
    assert row.members == "variants[weight=0.50, genotype=G/A]"
    assert row.members_key == "variants[genotype=A/G, weight=0.5]"


#: The selectable columns a key compares as written, each with why. Every other selectable column has a
#: canonical shape that two spellings below must meet in; a new column lands in one or the other.
_VERBATIM: dict[str, str] = {
    "free text": "a sentence, a name or an identifier whose grammar has no second spelling",
}


def _second_spelling(table: str, column: str) -> tuple[str, str] | None:
    """Two spellings of one value of `table.column`, from the column's own rule, or `None` for none."""
    model = META_MEMBER_TABLES[table]
    vocab = field_vocabularies(model).get(column)
    if vocab and vocab.get("closed"):
        member = next((m for m in sorted(vocab["options"]) if "_" in m), None)
        return (member.replace("_", "-"), member) if member else None
    if column in COMPARISON_KEYS:
        return ("chr12", "12") if column == "chrom" else ("abc1", "ABC1")
    if column in {"rsid", "variant_key"}:
        return ("RS1", "rs1")
    if column in case_insensitive_allele_fields(model):
        return ("g/a", "A/G") if column == "genotype" else ("a", "A")
    annotation = str(model.model_fields[column].annotation)
    if "float" in annotation:
        return ("1", "1.00")
    if "bool" in annotation:
        return ("TRUE", "true")
    if "int" in annotation:
        return ("07", "7")
    return None


@pytest.mark.parametrize(
    ("table", "column"), [(t, c) for t in sorted(META_MEMBER_TABLES) for c in sorted(selectable_columns(t))]
)
def test_every_selectable_column_with_a_second_spelling_keys_it_once(table: str, column: str) -> None:
    pair = _second_spelling(table, column)
    if pair is None:
        annotation = str(META_MEMBER_TABLES[table].model_fields[column].annotation)
        assert "str" in annotation, f"{table}.{column} ({annotation}) has no canonical shape: {_VERBATIM}"
        return
    one, other = pair
    assert canonical_value(table, column, one) == canonical_value(table, column, other), (table, column, pair)


def test_the_row_key_includes_phenotype_and_the_cell_stays_verbatim() -> None:
    row = _row(members="variants[genotype=C/T, variant_key=rs1]", tier="A")
    assert row.members == "variants[genotype=C/T, variant_key=rs1]"
    assert row.members_key == normalize_members(row.members)
    assert MetaRow._KEY_FIELDS == (
        "members_key",
        "trait_efo_id",
        "sex",
        "drug",
        "phenotype",
        "rule_set",
        "min_count",
        "phase",
    )


def test_drug_is_free_text_as_on_diplotypes() -> None:
    """`drug` is the drug the statement is about, open text as `DiplotypeRow.drug` is, first in 0.8.0."""
    assert _row(members="variants[variant_key=rs1]", tier="A", drug="azathioprine").drug == "azathioprine"
    assert _row(members="variants[variant_key=rs1]", tier="A").drug is None
    assert MetaRow.model_fields["drug"].annotation == DiplotypeRow.model_fields["drug"].annotation
    assert MetaRow.model_fields["drug"].json_schema_extra == {"first_seen": "0.8.0"}


# ── the model's refusals ─────────────────────────────────────────────────────────────────────────


def test_a_row_stating_no_finding_and_no_fact_is_refused_as_empty() -> None:
    with pytest.raises(ValidationError, match="states no finding and no fact"):
        _row(members="variants[variant_key=rs1]", trait_efo_id="EFO_0000001", pmid="12345678")


def test_trait_role_without_a_trait_is_refused() -> None:
    with pytest.raises(ValidationError, match="trait_role says how a trait is reached"):
        _row(members="variants[variant_key=rs1, genotype=A/A]", trait_role="mediator", direction="risk")


def test_trait_role_is_closed_on_mediator() -> None:
    with pytest.raises(ValidationError, match="trait_role must be one of"):
        _row(
            members="variants[variant_key=rs1, genotype=A/A]",
            trait_efo_id="EFO_0000001",
            trait_role="outcome",
            direction="risk",
        )


def test_sex_is_closed_on_male_and_female() -> None:
    assert _row(members="variants[variant_key=rs1]", tier="A", sex="male").sex == "male"
    with pytest.raises(ValidationError, match="sex must be one of"):
        _row(members="variants[variant_key=rs1]", tier="A", sex="m")


@pytest.mark.parametrize(
    "member",
    [
        "variants[flags=legacy_longevitymap]",
        "variants[gene=APOE]",
        "pharm_variants[variant_key=rs1]",
        "diplotypes[gene=TPMT, phenotype=Poor Metabolizer]",
    ],
)
def test_a_direction_row_refuses_a_member_that_fixes_no_allele(member: str) -> None:
    with pytest.raises(ValidationError, match="fixes no allele"):
        _row(members=member, trait_efo_id="EFO_0000001", direction="risk")


@pytest.mark.parametrize(
    "member",
    [
        "variants[variant_key=rs1, genotype=C/T]",
        "variants[variant_key=rs1]",  # a bare locus: allele-bearing when its rows share one effect_allele
        "diplotypes[gene=APOE, haplotype_b=ε4]",
        "pharm_variants[variant_key=rs1, genotype=C/T]",
        "allele_function[gene=APOE, allele=ε4]",
    ],
)
def test_a_direction_row_accepts_an_allele_bearing_member(member: str) -> None:
    assert _row(members=member, trait_efo_id="EFO_0000001", direction="risk").direction == "risk"


def test_the_direction_vocabulary_is_the_shared_one() -> None:
    with pytest.raises(ValidationError, match="direction must be one of"):
        _row(members="variants[variant_key=rs1, genotype=C/T]", direction="harmful")


def test_flags_split_like_variants_flags() -> None:
    assert _row(members="variants[variant_key=rs1]", flags="ap:weak|hallmark:x").flags == [
        "ap:weak",
        "hallmark:x",
    ]


def test_pmid_and_doi_follow_the_study_rules() -> None:
    row = _row(members="variants[variant_key=rs1]", tier="A", pmid="30642433", doi="10.1000/xyz")
    assert (row.pmid, row.doi) == ("30642433", "10.1000/xyz")
    with pytest.raises(ValidationError, match="doi must contain a DOI token"):
        _row(members="variants[variant_key=rs1]", tier="A", doi="not-a-doi")


def test_a_selector_error_reaches_the_row_with_its_message() -> None:
    with pytest.raises(ValidationError, match="selectors over studies.csv are out of bounds"):
        _row(members="studies[pmid=1]", tier="A")


def test_an_authored_members_key_is_overwritten_like_every_stamped_column() -> None:
    """`variant_key`'s rule (`reject_compiler_filled`'s docstring): a stamped value is ignored, never trusted."""
    row = _row(members="variants[variant_key=rs1]", tier="A", members_key="anything")
    assert row.members_key == "variants[variant_key=rs1]"


# ── precedence ranks ─────────────────────────────────────────────────────────────────────────────


def test_rank_orders_concrete_over_locus_over_more_conditions_over_fewer() -> None:
    target = {"variant_key": "rs1", "genotype": "A/G"}
    concrete = member_rank(parse_members("variants[variant_key=rs1, genotype=A/G]")[0], target)
    locus = member_rank(parse_members("variants[variant_key=rs1]")[0], target)
    two = member_rank(parse_members("variants[gene=ADARB1, flags=legacy]")[0], target)
    one = member_rank(parse_members("variants[flags=legacy]")[0], target)
    assert concrete > locus > two > one


def test_a_concrete_member_is_the_full_key_of_the_row_it_matches() -> None:
    """A diplotype key carries `trait_efo_id`/`drug`/`clinical_context`; an empty one need not be named."""
    member = parse_members("diplotypes[gene=APOE, haplotype_a=ε2, haplotype_b=ε4]")[0]
    target = {"gene": "APOE", "haplotype_a": "ε2", "haplotype_b": "ε4", "trait_efo_id": None}
    with_trait = {**target, "trait_efo_id": "EFO_1"}
    assert member_rank(member, target)[0] == 3
    assert member_rank(member, with_trait)[0] == 1


_SCORED_MEMBER = "model_terms[model=IrisPlex]"


def test_scored_member_names_one_model_without_entering_expansion() -> None:
    (member,) = parse_members(_SCORED_MEMBER)
    assert member.table not in META_MEMBER_TABLES
    assert selectable_columns(member.table) == {"model"}
    assert member.key() == normalize_members(_SCORED_MEMBER) == "model_terms[model=irisplex]"
    assert allele_bearing(member) is False
    with pytest.raises(ValueError, match="has no precedence rank"):
        member_rank(member, {})


@pytest.mark.parametrize("condition", ["phenotype=blue", "rsid=rs12913832", "model=IrisPlex, phenotype=blue"])
def test_only_the_outcome_row_picks_the_class(condition: str) -> None:
    with pytest.raises(MetaSelectorError, match="outcome row's own phenotype cell picks the class"):
        parse_members(f"model_terms[{condition}]")


@pytest.mark.parametrize(
    ("cells", "phrase"),
    [
        ({"members": _SCORED_MEMBER, "conclusion": "blue"}, "model_terms member requires link"),
        ({"link": "identity", "members": "variants[rsid=rs1]"}, "link requires a model_terms member"),
        ({"link": "identity"}, "link requires a model_terms member"),
        ({"link": "identity", "members": _SCORED_MEMBER + " & variants[rsid=rs1]"}, "only member"),
        ({"link": "multinomial_logit", "members": _SCORED_MEMBER}, "multinomial_logit requires phenotype"),
        (
            {"link": "identity", "members": _SCORED_MEMBER, "versus": "brown"},
            "versus requires multinomial_logit",
        ),
        (
            {"link": "multinomial_logit", "members": _SCORED_MEMBER, "phenotype": "Blue", "versus": "blue"},
            "versus names the row's own phenotype",
        ),
        (
            {
                "link": "multinomial_logit",
                "members": _SCORED_MEMBER,
                "phenotype": "blue",
                "weight_coverage_floor": "0.5",
            },
            "every term is needed",
        ),
        *[
            ({"link": "identity", "members": _SCORED_MEMBER, col: val}, f"scored row cannot state {col}")
            for col, val in (("direction", "risk"), ("conclusion", "Blue"), ("negatives", "Brown"))
        ],
        *[
            ({"members": "variants[rsid=rs1]", "tier": "A", col: val}, f"{col} requires link")
            for col, val in (("versus", "blue"), ("weight_coverage_floor", "0"), ("training_ancestry", "EUR"))
        ],
        *[
            ({"members": _SCORED_MEMBER, "link": link}, "one softmax or independent binary probabilities")
            for link in ("logit", "logistic", "multinomial logistic", "multinomiallogit")
        ],
        (
            {"link": "identity", "members": _SCORED_MEMBER, "training_ancestry": "FIN"},
            "training_ancestry must be one of",
        ),
    ],
)
def test_scored_row_refuses_inconsistent_statement(cells: dict[str, str], phrase: str) -> None:
    with pytest.raises(ValidationError, match=phrase):
        MetaRow.model_validate(cells)


@pytest.mark.parametrize("bad_id", ["blue", "HP:1;OBA:2", "HP:1,OBA:2", "HP:1|OBA:2"])
def test_phenotype_id_names_one_class(bad_id: str) -> None:
    with pytest.raises(ValidationError, match="one ontology CURIE"):
        _row(members="variants[rsid=rs1]", tier="A", phenotype="Blue", phenotype_id=bad_id)


@pytest.mark.parametrize("curie", ["HP:0000635", "OBA:1", "efo_1"])
def test_a_class_and_its_ontology_are_kept_as_authored(curie: str) -> None:
    row = _row(members="variants[rsid=rs1]", tier="A", phenotype="Blue", phenotype_id=curie)
    assert (row.phenotype, row.phenotype_id) == ("Blue", curie)
    with pytest.raises(ValidationError, match="phenotype is empty"):
        _row(members=row.members, tier="A", phenotype_id=curie)


def test_training_ancestry_is_a_canonical_set_only_on_the_outcome() -> None:
    row = _row(
        members=_SCORED_MEMBER, link="multinomial-logit", phenotype="blue", training_ancestry="EUR;AFR;EUR"
    )
    assert row.training_ancestry == ["AFR", "EUR"]
    assert row.link == "multinomial_logit"
    assert row.weight_coverage_floor is None
    assert _row(members=_SCORED_MEMBER, link="identity", training_ancestry="multi").training_ancestry == [
        "multi"
    ]
