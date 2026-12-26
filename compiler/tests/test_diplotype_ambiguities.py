"""RM266 — the diplotype pairs an unphased file cannot tell apart, as data beside the warning.

`compilation.diplotype_ambiguities` is the structure `diplotype_phase_ambiguous` and
`diplotype_definitions_identical` used to flatten into a capped string. The `open` kind is RM669's
half: a haplotype with open positions fits another pair when, at every site, some choice of its allowed
bases gives both pairs the same two alleles. It is checked here against a brute-force expansion over
every choice, which shares no code with the site-by-site answer.
"""

import itertools
import json
import random
import re
import shutil
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.reverse import reconstructed_projection
from just_dna_compiler.compiler.table_checks import (
    OPEN_POSITIONS_PHRASE,
    _cross_validate_phase_ambiguity,
    _diplotype_ambiguities,
    _diplotype_ambiguities_field,
    _phase_ambiguity_warnings,
    open_positions,
)
from just_dna_format.manifest import Compilation, DiplotypeAmbiguities, read_manifest
from just_dna_format.pgx import DiplotypeRow, HaplotypeOpenPositionRow, HaplotypeRow

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_COUNT = re.compile(r"^(\S+): (\d+) group\(s\)")
#: Each kind's warning, by the phrase it carries: a warning loses its code at a pydantic field.
_PHRASES = {
    "identical": "defines identically",
    "phase": "indistinguishable without phase",
    "open": OPEN_POSITIONS_PHRASE,
}


def _kind(warning: str) -> str | None:
    return next((kind for kind, phrase in _PHRASES.items() if phrase in warning), None)


def _warned_groups(warnings: list[str]) -> dict[tuple[str, str], int]:
    """`(gene spelling, kind)` → the count a warning states, read off the published sentence."""
    counted: dict[tuple[str, str], int] = {}
    for warning in warnings:
        kind = _kind(warning)
        if kind is None:
            continue
        match = _COUNT.match(warning)
        assert match, warning
        counted[(match[1], kind)] = int(match[2])
    return counted


def _data_groups(
    field: dict[str, DiplotypeAmbiguities], spelling: dict[str, str]
) -> dict[tuple[str, str], int]:
    counted: dict[tuple[str, str], int] = {}
    for gene, entry in field.items():
        for group in entry.groups:
            key = (spelling[gene], group.kind)
            counted[key] = counted.get(key, 0) + 1
    return counted


# ── the CYP2D6 suballele fixture: identical and phase groups in one signature group ──────────────


def _cyp2d6() -> tuple[list[HaplotypeRow], list[DiplotypeRow]]:
    """`*10` and `*100` share their definition; `*8`/`*39` swap phase against them."""
    rows = [
        HaplotypeRow(haplotype_name=name, rsid="rs1065852", start=42130692, allele="A", gene="CYP2D6")
        for name in ("*10", "*100")
    ]
    rows += [
        HaplotypeRow(haplotype_name="*8", rsid="rs5030865", start=42129084, allele="A", gene="CYP2D6"),
        HaplotypeRow(haplotype_name="*39", rsid="rs1065852", start=42130692, allele="A", gene="CYP2D6"),
        HaplotypeRow(haplotype_name="*39", rsid="rs5030865", start=42129084, allele="A", gene="CYP2D6"),
        HaplotypeRow(
            haplotype_name="*1", rsid="rs5030865", start=42129084, allele="G", ref="G", gene="CYP2D6"
        ),
    ]
    diplotypes = [
        DiplotypeRow(gene="CYP2D6", haplotype_a="*10", haplotype_b="*8", conclusion="IM"),
        DiplotypeRow(gene="CYP2D6", haplotype_a="*100", haplotype_b="*8", conclusion="Indeterminate"),
        DiplotypeRow(gene="CYP2D6", haplotype_a="*39", haplotype_b="*1", conclusion="NM"),
    ]
    return rows, diplotypes


def test_phase_lists_the_whole_group_and_counts_equal_the_warnings() -> None:
    """The warning keeps one example per definition; the data keeps every pair (PT2 § 6)."""
    haplotypes, diplotypes = _cyp2d6()
    found = _diplotype_ambiguities(haplotypes, diplotypes)
    field = _diplotype_ambiguities_field(found)
    assert field is not None
    entry = field["cyp2d6"]
    assert [(g.kind, g.pairs) for g in entry.groups] == [
        ("identical", [("*10", "*8"), ("*100", "*8")]),
        ("phase", [("*1", "*39"), ("*10", "*8"), ("*100", "*8")]),
    ]
    assert entry.open_complete is None
    warnings = _cross_validate_phase_ambiguity(haplotypes, diplotypes)
    assert _warned_groups(warnings) == _data_groups(field, {"cyp2d6": "CYP2D6"})
    # The phase warning still names one pair per definition, as before RM266.
    (phase,) = [w for w in warnings if "indistinguishable without phase" in w]
    assert "*1/*39" in phase and phase.count("*10/*8") + phase.count("*100/*8") == 1


def test_no_disagreement_lists_nothing_and_the_field_is_empty_not_absent() -> None:
    haplotypes, diplotypes = _cyp2d6()
    agreeing = [d.model_copy(update={"conclusion": "same"}) for d in diplotypes]
    assert _diplotype_ambiguities_field(_diplotype_ambiguities(haplotypes, agreeing)) == {}
    assert _diplotype_ambiguities_field(_diplotype_ambiguities(haplotypes, [])) is None
    assert _diplotype_ambiguities_field(_diplotype_ambiguities([], diplotypes)) == {}


def test_pair_names_do_not_make_a_phase_or_identical_disagreement() -> None:
    haplotypes, diplotypes = _cyp2d6()
    rows = [
        row.model_copy(
            update={
                "phenotype": "IM",
                "conclusion": f"{row.gene} {row.haplotype_a}/{row.haplotype_b}: IM",
            }
        )
        for row in diplotypes
    ]
    found = _diplotype_ambiguities(haplotypes, rows)
    assert _diplotype_ambiguities_field(found) == {}
    assert _phase_ambiguity_warnings(found) == []


@pytest.mark.parametrize(("kind", "index"), [("identical", 1), ("phase", 2)])
def test_disjoint_drugs_withhold_even_with_the_same_claim(kind: str, index: int) -> None:
    haplotypes, diplotypes = _cyp2d6()
    rows = [
        row.model_copy(update={"drug": drug, "conclusion": "IM"})
        for row, drug in ((diplotypes[0], "codeine"), (diplotypes[index], "tamoxifen"))
    ]
    found = _diplotype_ambiguities(haplotypes, rows)
    field = _diplotype_ambiguities_field(found)
    assert field is not None
    (group,) = field["cyp2d6"].groups
    assert group.kind == kind
    assert set(group.pairs) == {(row.haplotype_a, row.haplotype_b) for row in rows}
    assert _warned_groups(_phase_ambiguity_warnings(found)) == _data_groups(field, {"cyp2d6": "CYP2D6"})


def test_one_pair_with_two_drugs_is_unambiguous() -> None:
    haplotypes, diplotypes = _cyp2d6()
    rows = [
        diplotypes[0].model_copy(update={"drug": drug, "conclusion": claim})
        for drug, claim in (("codeine", "IM"), ("tamoxifen", "PM"))
    ]
    found = _diplotype_ambiguities(haplotypes, rows)
    assert _diplotype_ambiguities_field(found) == {}
    assert _phase_ambiguity_warnings(found) == []


@pytest.mark.parametrize(
    ("axis", "value"),
    [("phenotype", "NM"), ("direction", "risk"), ("clin_sig", "drug_response"), ("phenotype", None)],
)
def test_only_the_phase_group_disagrees_when_its_identical_subset_agrees(
    axis: str, value: str | None
) -> None:
    haplotypes, diplotypes = _cyp2d6()
    rows = [row.model_copy(update={"phenotype": "IM", "conclusion": "IM"}) for row in diplotypes]
    rows[-1] = rows[-1].model_copy(update={axis: value})
    found = _diplotype_ambiguities(haplotypes, rows)
    field = _diplotype_ambiguities_field(found)
    assert field is not None
    (group,) = field["cyp2d6"].groups
    assert group.kind == "phase"
    assert set(group.pairs) == {(row.haplotype_a, row.haplotype_b) for row in rows}
    assert _warned_groups(_phase_ambiguity_warnings(found)) == _data_groups(field, {"cyp2d6": "CYP2D6"})


@pytest.mark.parametrize("axis", ["response", "recommendation_strength"])
def test_drug_advice_alone_can_split_phase_and_identical_pairs(axis: str) -> None:
    """RM717: even with no phenotype and the same fallback conclusion, advice can disagree."""
    haplotypes, diplotypes = _cyp2d6()
    common = {
        "drug": "codeine",
        "conclusion": "IM",
        "response": "reduced response",
        "recommendation_strength": "moderate",
    }
    rows = [row.model_copy(update=common) for row in diplotypes]
    changed = {"response": "no response", "recommendation_strength": "strong"}
    other = rows[0].model_copy(update={axis: changed[axis]})
    separate = [row.model_copy(update={axis: changed[axis], "clinical_context": "pediatric"}) for row in rows]
    assert _cross_validate_phase_ambiguity(haplotypes, [*rows, *separate]) == []
    warnings = _cross_validate_phase_ambiguity(haplotypes, [*rows, separate[0]])
    assert {_kind(w) for w in warnings} == {"phase", "identical"}

    found = _diplotype_ambiguities(haplotypes, [other, *rows[1:]])
    field = _diplotype_ambiguities_field(found)
    assert field is not None
    pairs = [(r.haplotype_a, r.haplotype_b) for r in rows]
    assert {g.kind: set(g.pairs) for g in field["cyp2d6"].groups} == {
        "identical": set(pairs[:2]),
        "phase": set(pairs),
    }
    assert _warned_groups(_phase_ambiguity_warnings(found)) == _data_groups(field, {"cyp2d6": "CYP2D6"})


def test_conclusion_fallback_is_local_to_a_shared_context() -> None:
    haplotypes, diplotypes = _cyp2d6()
    rows = [row.model_copy(update={"phenotype": "IM", "conclusion": "IM"}) for row in diplotypes]
    # A recommendation without a phenotype is a separate claim, even beside a phenotype row.
    drug = [row.model_copy(update={"drug": "codeine", "conclusion": "avoid"}) for row in diplotypes]
    warnings = _cross_validate_phase_ambiguity(haplotypes, [*rows, drug[0]])
    assert {_kind(w) for w in warnings} == {"phase", "identical"}
    assert _cross_validate_phase_ambiguity(haplotypes, [*rows, *drug]) == []
    drug[0] = drug[0].model_copy(update={"conclusion": "monitor"})
    warnings = _cross_validate_phase_ambiguity(haplotypes, [*rows, *drug])
    assert {_kind(w) for w in warnings} == {"phase", "identical"}


def test_warning_order_is_first_occurrence_per_kind() -> None:
    """Genes ordered as before RM266: the identical warnings by their first identical group, the phase
    warnings by their first phase group, never by the gene's first group of either kind."""
    hap, dip = _cyp2d6()
    # Gene B has only a phase group and comes first in row order; CYP2D6 has both.
    b_haps = [
        HaplotypeRow(haplotype_name=n, rsid=r, start=s, allele="T", gene="GENEB")
        for n, r, s in (("*2", "rs1", 1), ("*3", "rs2", 2), ("*4", "rs1", 1), ("*4", "rs2", 2))
    ]
    b_dips = [
        DiplotypeRow(gene="GENEB", haplotype_a="*2", haplotype_b="*3", conclusion="x"),
        DiplotypeRow(gene="GENEB", haplotype_a="*4", haplotype_b="*1", conclusion="y"),
        DiplotypeRow(gene="GENEB", haplotype_a="*1", haplotype_b="*1", conclusion="z"),
    ]
    b_haps.append(HaplotypeRow(haplotype_name="*1", rsid="rs1", start=1, allele="C", ref="C", gene="GENEB"))
    warnings = _cross_validate_phase_ambiguity([*hap, *b_haps], [*b_dips, *dip])
    assert [(w.split(":")[0], getattr(w, "code", None)) for w in warnings] == [
        ("CYP2D6", "diplotype_definitions_identical"),
        ("GENEB", "diplotype_phase_ambiguous"),
        ("CYP2D6", "diplotype_phase_ambiguous"),
    ]
    field = _diplotype_ambiguities_field(_diplotype_ambiguities([*hap, *b_haps], [*b_dips, *dip]))
    assert field is not None and list(field) == sorted(field) == ["cyp2d6", "geneb"]


# ── the open kind ───────────────────────────────────────────────────────────────────────────────


def _open(name: str, allowed: set[str], **cells: str | int | None) -> HaplotypeOpenPositionRow:
    """One `haplotype_open_positions.csv` row, its bases written as the CSV cell spells them."""
    return HaplotypeOpenPositionRow.model_validate(
        {"haplotype_name": name, "allowed": ",".join(sorted(allowed)), **cells}
    )


_SITES = (("rs10", 100, "C"), ("rs20", 200, "G"), ("rs30", 300, "T"))
#: A site every haplotype defines as the reference, so each is defined however its other sites fall.
_ANCHOR = ("rs99", 999, "A")


def _small_gene(
    seed: int,
) -> tuple[
    list[HaplotypeRow], list[DiplotypeRow], list[HaplotypeOpenPositionRow], dict[str, dict[str, set[str]]]
]:
    """A random gene: five haplotypes over three sites, two with open positions, every pair a row.

    Returns each haplotype's allowed bases per site too, the oracle's input.
    """
    rng = random.Random(seed)
    names = ["*1", "*2", "*3", "*4", "*5"]
    rows: list[HaplotypeRow] = []
    choices: dict[str, dict[str, set[str]]] = {name: {} for name in names}
    opens: list[HaplotypeOpenPositionRow] = []
    open_names = set(rng.sample(names[1:], 2))
    for name in names:
        rsid, start, ref = _ANCHOR
        rows.append(
            HaplotypeRow(
                haplotype_name=name, rsid=rsid, chrom="1", start=start, ref=ref, allele=ref, gene="TEST"
            )
        )
        choices[name][rsid] = {ref}
        for rsid, start, ref in _SITES:
            alt = rng.choice([base for base in "ACGT" if base != ref])
            if name in open_names and rng.random() < 0.6:
                # Some open sets leave the reference out, so a base outside `allowed` must rule a pair out.
                other = rng.choice([base for base in "ACGT" if base not in (ref, alt)])
                allowed = rng.choice([{ref, alt}, {alt, other}, {alt, other, ref}])
                opens.append(_open(name, allowed, rsid=rsid, ref=ref, gene="TEST"))
                choices[name][rsid] = allowed
                continue
            allele = rng.choice([ref, alt, None])
            if allele is not None:
                rows.append(
                    HaplotypeRow(
                        haplotype_name=name,
                        rsid=rsid,
                        chrom="1",
                        start=start,
                        ref=ref,
                        allele=allele,
                        gene="TEST",
                    )
                )
            choices[name][rsid] = {allele or ref}
    diplotypes = [
        DiplotypeRow(gene="TEST", haplotype_a=a, haplotype_b=b, conclusion=f"{a}/{b}")
        for a, b in itertools.combinations_with_replacement(names, 2)
    ]
    return rows, diplotypes, opens, choices


def _oracle(
    diplotypes: list[DiplotypeRow], choices: dict[str, dict[str, set[str]]], opened: set[str]
) -> list[list[tuple[str, str]]]:
    """Every concrete definition, every unphased genotype: two pairs fit when their sets meet."""

    def genotypes(pair: tuple[str, str]) -> set[tuple[tuple[str, str], ...]]:
        sites = [rsid for rsid, _, _ in (*_SITES, _ANCHOR)]
        a, b = (list(itertools.product(*(sorted(choices[name][s]) for s in sites))) for name in pair)
        return {tuple(tuple(sorted(x)) for x in zip(da, db, strict=True)) for da in a for db in b}

    pairs = sorted({(d.haplotype_a, d.haplotype_b) for d in diplotypes})
    is_open = {p for p in pairs if opened & set(p)}
    groups = []
    for anchor in sorted(is_open):
        fits = [
            other
            for other in pairs
            if other != anchor
            and not (other in is_open and other < anchor)
            and genotypes(anchor) & genotypes(other)
        ]
        if fits:
            groups.append([anchor, *fits])
    return groups


@pytest.mark.parametrize("seed", range(40))
def test_site_by_site_agrees_with_brute_force(seed: int) -> None:
    haplotypes, diplotypes, opens, choices = _small_gene(seed)
    found = _diplotype_ambiguities(haplotypes, diplotypes, open_sites=open_positions(opens))
    assert found is not None
    opened = {o.haplotype_name for o in opens}
    expected = _oracle(diplotypes, choices, opened)
    entry = found.get("test")
    assert (entry.open if entry else []) == expected
    if entry is not None:
        assert entry.open_complete is True
        # A pair naming an open haplotype leaves the equality groups.
        for pairs in [*entry.phase, *entry.identical]:
            assert not any(opened & set(pair) for pair in pairs)


def test_an_open_pair_leaves_phase_and_is_listed_only_as_open() -> None:
    """PT2 § 6 and the pm (2026-12-24): an open position is not one definition."""
    _, start, ref = _SITES[0]
    hfe = [
        HaplotypeRow(haplotype_name="*1", rsid="rs10", chrom="1", start=start, ref=ref, allele=ref, gene="G"),
        HaplotypeRow(haplotype_name="*2", rsid="rs10", chrom="1", start=start, ref=ref, allele="A", gene="G"),
        HaplotypeRow(haplotype_name="*3", rsid="rs20", chrom="1", start=200, ref="G", allele="T", gene="G"),
        HaplotypeRow(haplotype_name="*4", rsid="rs20", chrom="1", start=200, ref="G", allele="T", gene="G"),
        HaplotypeRow(haplotype_name="*4", rsid="rs10", chrom="1", start=start, ref=ref, allele="A", gene="G"),
    ]
    diplotypes = [
        DiplotypeRow(gene="G", haplotype_a="*2", haplotype_b="*3", conclusion="trans"),
        DiplotypeRow(gene="G", haplotype_a="*4", haplotype_b="*1", conclusion="cis"),
    ]
    before = _diplotype_ambiguities_field(_diplotype_ambiguities(hfe, diplotypes))
    assert before is not None
    assert [(g.kind, g.pairs) for g in before["g"].groups] == [("phase", [("*1", "*4"), ("*2", "*3")])]

    # `*3` open at rs10: either base fits. The pair it names is listed only under `open`.
    opens = [_open("*3", {ref, "A"}, rsid="rs10", gene="G")]
    found = _diplotype_ambiguities(hfe, diplotypes, open_sites=open_positions(opens))
    after = _diplotype_ambiguities_field(found)
    assert after is not None
    assert [(g.kind, g.pairs) for g in after["g"].groups] == [("open", [("*2", "*3"), ("*1", "*4")])]
    assert after["g"].open_complete is True
    warnings = _phase_ambiguity_warnings(found)
    (open_warning,) = warnings
    assert open_warning.code == "diplotype_phase_ambiguous"
    assert OPEN_POSITIONS_PHRASE in open_warning and "must withhold" in open_warning
    assert "*2/*3 fits *1/*4" in open_warning
    assert _warned_groups(warnings) == _data_groups(after, {"g": "G"})


@pytest.mark.parametrize(("gene", "name"), [("G", "*3A"), ("g", "*3a"), ("g", "*3A"), (None, "*3a")])
def test_an_open_row_meets_its_haplotype_by_rm669s_name_and_gene_keys(gene: str | None, name: str) -> None:
    """RM669 keys a haplotype by `key_text(name)` and `key_compared` gene; the lookup folds the same way,
    and a gene-less open row reaches the haplotype in every gene."""
    rows = [
        HaplotypeRow(haplotype_name="*1", rsid="rs10", ref="C", allele="C", gene="G"),
        HaplotypeRow(haplotype_name="*2", rsid="rs10", ref="C", allele="A", gene="G"),
        HaplotypeRow(haplotype_name="*3A", rsid="rs20", ref="G", allele="T", gene="G"),
        HaplotypeRow(haplotype_name="*4", rsid="rs20", ref="G", allele="T", gene="G"),
        HaplotypeRow(haplotype_name="*4", rsid="rs10", ref="C", allele="A", gene="G"),
    ]
    diplotypes = [
        DiplotypeRow(gene="G", haplotype_a="*2", haplotype_b="*3A", conclusion="trans"),
        DiplotypeRow(gene="G", haplotype_a="*4", haplotype_b="*1", conclusion="cis"),
    ]
    found = _diplotype_ambiguities(
        rows, diplotypes, open_sites=open_positions([_open(name, {"A", "C"}, rsid="rs10", gene=gene)])
    )
    assert found is not None and found["g"].open == [[("*2", "*3A"), ("*1", "*4")]]


def test_the_site_key_contract_of_the_seam() -> None:
    """A coordinate-only open row finds the rsID-keyed site; a gene-less one reaches every gene; a
    base equal to the reference reads as what an unmentioned site carries."""
    haplotypes, diplotypes, opens, _ = _small_gene(3)
    by_rsid = _diplotype_ambiguities(haplotypes, diplotypes, open_sites=open_positions(opens))
    starts = {rsid: start for rsid, start, _ in _SITES}
    by_place = [
        _open(
            o.haplotype_name, set(o.allowed.split(",")), chrom="chr1", start=starts[o.rsid or ""], ref=o.ref
        )
        for o in opens
    ]
    assert by_rsid is not None and by_rsid["test"].open
    assert _diplotype_ambiguities(haplotypes, diplotypes, open_sites=open_positions(by_place)) == by_rsid


def test_an_unknown_reference_cannot_rule_the_implied_reference_out() -> None:
    """With no `ref` anywhere at the site, an open set may hold the base an unmentioned haplotype
    carries, so it fits; once some row states the reference, it no longer does."""
    rows = [
        HaplotypeRow(haplotype_name="*2", rsid="rs30", allele="A", gene="G"),
        HaplotypeRow(haplotype_name="*3", rsid="rs30", allele="A", gene="G"),
        HaplotypeRow(haplotype_name="*4", rsid="rs20", allele="T", gene="G"),
    ]
    diplotypes = [
        DiplotypeRow(gene="G", haplotype_a="*2", haplotype_b="*2", conclusion="a"),
        DiplotypeRow(gene="G", haplotype_a="*3", haplotype_b="*3", conclusion="b"),
    ]
    opens = [_open("*2", {"C", "T"}, rsid="rs20")]
    unknown = _diplotype_ambiguities(rows, diplotypes, open_sites=open_positions(opens))
    assert unknown is not None and unknown["g"].open == [[("*2", "*2"), ("*3", "*3")]]
    rows[2] = rows[2].model_copy(update={"ref": "G"})
    known = _diplotype_ambiguities(rows, diplotypes, open_sites=open_positions(opens))
    assert known is not None and known["g"].open == [] and known["g"].open_complete is True


def _row(name: str, rsid: str, allele: str, ref: str | None = None) -> HaplotypeRow:
    return HaplotypeRow(haplotype_name=name, rsid=rsid, allele=allele, ref=ref, gene="G")


def test_a_site_both_defined_and_open_keeps_the_defined_base() -> None:
    """RM669 refuses the overlap; if one reaches the seam, the definition is not dropped."""
    rows = [_row("*1", "rs10", "C", "C"), _row("*3", "rs10", "A", "C"), _row("*2", "rs20", "T", "G")]
    diplotypes = [
        DiplotypeRow(gene="G", haplotype_a="*3", haplotype_b="*3", conclusion="a"),
        DiplotypeRow(gene="G", haplotype_a="*1", haplotype_b="*3", conclusion="b"),
    ]
    # `*3`'s own base A still fits `*3/*3` against itself; `{G, T}` alone would not reach A.
    opens = [_open("*1", {"G", "T"}, rsid="rs10", ref="C")]
    found = _diplotype_ambiguities(rows, diplotypes, open_sites=open_positions(opens))
    assert found is not None
    # `*1` allows C (defined), G or T at rs10, so `*1/*3` reads C/A, and `*3/*3` reads A/A: no fit.
    assert found["g"].open == []
    opens = [_open("*1", {"A", "T"}, rsid="rs10", ref="C")]
    found = _diplotype_ambiguities(rows, diplotypes, open_sites=open_positions(opens))
    assert found is not None and found["g"].open == [[("*1", "*3"), ("*3", "*3")]]


def test_open_pairs_disagree_per_context_never_across_their_own_rows() -> None:
    """A pair's rows for two drugs differ by design. Two pairs stating the same per-drug claims agree."""
    rows = [_row("*1", "rs10", "C", "C"), _row("*2", "rs20", "T", "G"), _row("*3", "rs30", "A", "T")]
    opens = [_open("*3", {"A", "T"}, rsid="rs30", ref="T")]

    def pairs(second: str) -> list[DiplotypeRow]:
        return [
            DiplotypeRow(gene="G", haplotype_a=a, haplotype_b=b, drug=drug, conclusion=conclusion)
            for a, b in (("*1", "*3"), ("*1", "*1"))
            for drug, conclusion in (("codeine", "PM"), ("tamoxifen", second if b == "*1" else "IM"))
        ]

    agreeing = _diplotype_ambiguities(rows, pairs("IM"), open_sites=open_positions(opens))
    assert agreeing is not None and agreeing["g"].open == [] and agreeing["g"].open_complete is True
    differing = _diplotype_ambiguities(rows, pairs("NM"), open_sites=open_positions(opens))
    assert differing is not None and differing["g"].open == [[("*1", "*3"), ("*1", "*1")]]
    first, _, _, last = pairs("NM")
    disjoint = _diplotype_ambiguities(rows, [first, last], open_sites=open_positions(opens))
    assert disjoint is not None and disjoint["g"].open == [] and disjoint["g"].open_complete is True
    assert _phase_ambiguity_warnings(disjoint) == []


def test_buckets_and_sites_read_one_allele_space() -> None:
    """`*5` writes the reference base at rs40 with no `ref` of its own while `*7` states it; `*6` omits
    rs40. Both read as the reference, so they share a bucket and the open fit is found."""
    rows = [
        _row("*5", "rs40", "C"),
        _row("*7", "rs40", "T", "C"),
        _row("*5", "rs60", "T", "T"),
        _row("*6", "rs60", "T", "T"),
    ]
    diplotypes = [
        DiplotypeRow(gene="G", haplotype_a="*5", haplotype_b="*5", conclusion="a"),
        DiplotypeRow(gene="G", haplotype_a="*6", haplotype_b="*6", conclusion="b"),
    ]
    opens = [_open("*6", {"A", "G"}, rsid="rs50", ref="A")]
    found = _diplotype_ambiguities(rows, diplotypes, open_sites=open_positions(opens))
    assert found is not None and found["g"].open == [[("*6", "*6"), ("*5", "*5")]]


def test_over_the_limit_lists_none_and_says_so() -> None:
    haplotypes, diplotypes, opens, _ = _small_gene(3)
    whole = _diplotype_ambiguities(haplotypes, diplotypes, open_sites=open_positions(opens))
    assert whole is not None
    listed = sum(len(group) for group in whole["test"].open)
    assert listed > 1
    at_limit = _diplotype_ambiguities(
        haplotypes, diplotypes, open_sites=open_positions(opens), open_limit=listed
    )
    assert at_limit is not None and at_limit["test"].open == whole["test"].open
    over = _diplotype_ambiguities(
        haplotypes, diplotypes, open_sites=open_positions(opens), open_limit=listed - 1
    )
    assert over is not None
    assert over["test"].open == [] and over["test"].open_complete is False
    field = _diplotype_ambiguities_field(over)
    assert field is not None and field["test"].open_complete is False
    assert not any(g.kind == "open" for g in field["test"].groups)
    (warning,) = [w for w in _phase_ambiguity_warnings(over) if OPEN_POSITIONS_PHRASE in w]
    assert f"more than {listed - 1} pairs" in warning and "none is listed" in warning


def test_no_open_positions_leaves_every_warning_unchanged() -> None:
    haplotypes, diplotypes, opens, _ = _small_gene(5)
    plain = _cross_validate_phase_ambiguity(haplotypes, diplotypes)
    assert _cross_validate_phase_ambiguity(haplotypes, diplotypes, open_sites={}) == plain
    assert not any(OPEN_POSITIONS_PHRASE in w for w in plain)


# ── the manifest field ──────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "value",
    [
        {"g": {"groups": [{"kind": "open", "pairs": [["a", "b"], ["c", "d"]]}]}},
        {"g": {"groups": [{"kind": "open", "pairs": [["a", "b"], ["c", "d"]]}], "open_complete": False}},
        {"g": {"groups": [{"kind": "phased", "pairs": [["a", "b"], ["c", "d"]]}]}},
        {"g": {"groups": [{"kind": "phase", "pairs": [["a", "b"]]}]}},
        {"g": {"groups": [{"kind": "phase", "pairs": [["a", "b", "c"], ["c", "d"]]}]}},
    ],
)
def test_the_field_refuses_an_inconsistent_shape(value: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="diplotype_ambiguities"):
        Compilation.model_validate({"diplotype_ambiguities": value})


def test_hfe_compound_het_lists_the_pair_the_warning_names(tmp_path: Path) -> None:
    out = tmp_path / "out"
    built = compile_module(_EXAMPLES / "hfe_compound_het", out)
    assert built.success and built.manifest is not None, built.errors
    field = built.manifest.compilation.diplotype_ambiguities
    assert field is not None
    (group,) = field["hfe"].groups
    assert group.kind == "phase" and group.pairs == [("C282Y", "H63D"), ("C282Y-H63D", "wt")]
    assert _warned_groups(built.manifest.compilation.warnings) == _data_groups(field, {"hfe": "HFE"})
    assert (
        "open_complete"
        not in json.loads((out / "manifest.json").read_text())["compilation"]["diplotype_ambiguities"]["hfe"]
    )


@pytest.mark.parametrize("example", ["cyp2c19_star_alleles", "cpic_gene_pairs", "hfe_compound_het"])
def test_reverse_leaves_it_out_and_the_recompile_derives_it_again(tmp_path: Path, example: str) -> None:
    first = tmp_path / "first"
    assert compile_module(_EXAMPLES / example, first).success
    reverse_module(first, tmp_path / "spec")
    assert "diplotype_ambiguities" not in (tmp_path / "spec" / "module_spec.yaml").read_text()
    second = tmp_path / "second"
    assert compile_module(tmp_path / "spec", second).success
    one, two = read_manifest(first / "manifest.json"), read_manifest(second / "manifest.json")
    assert one.compilation.diplotype_ambiguities is not None
    assert one.compilation.diplotype_ambiguities == two.compilation.diplotype_ambiguities
    assert reconstructed_projection(one) == reconstructed_projection(two)
    assert one.artifact.digest == two.artifact.digest


def test_no_diplotypes_omits_the_field(tmp_path: Path) -> None:
    out = tmp_path / "out"
    assert compile_module(_EXAMPLES / "hfe_hemochromatosis", out).success
    assert "diplotype_ambiguities" not in json.loads((out / "manifest.json").read_text())["compilation"]
    manifest = read_manifest(out / "manifest.json")
    assert manifest.compilation.diplotype_ambiguities is None
    assert reconstructed_projection(manifest)["compilation.diplotype_ambiguities"] is None


def test_validate_and_compile_publish_the_same_phase_warnings(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hfe_compound_het", tmp_path / "spec")
    checked = validate_spec(spec)
    built = compile_module(spec, tmp_path / "out")
    assert built.success and built.manifest is not None
    phase = [w for w in checked.warnings if _kind(w) is not None]
    assert phase and phase == [w for w in built.manifest.compilation.warnings if w in phase]
    assert len([w for w in built.manifest.compilation.warnings if w in phase]) == len(phase)


def test_repeated_bases_follow_the_same_site_and_reference_rules_as_open_rows() -> None:
    """One gene-less definition, three bases, only one site. A known reference outside them rules it out."""
    rows = [
        HaplotypeRow(haplotype_name="*2", chrom=chrom, start=94842866, allele=base)
        for chrom, base in [("10", "G"), ("chr10", "C"), ("10", "t")]
    ]
    other = _row("*3", "rs4244285", "G", "G")
    pairs = [
        DiplotypeRow(gene="G", haplotype_a=name, haplotype_b=name, conclusion=name) for name in ("*2", "*3")
    ]
    unknown = _diplotype_ambiguities([other, *rows], pairs)
    assert unknown is not None and unknown["g"].open == [[("*2", "*2"), ("*3", "*3")]]
    rows[0] = rows[0].model_copy(update={"ref": "A", "rsid": "rs3758581"})
    known = _diplotype_ambiguities([other, *rows], pairs)
    assert known is not None and known["g"].open == [] and known["g"].open_complete is True
    (warning,) = _cross_validate_phase_ambiguity([other, *rows], pairs)
    assert "*2 at rs3758581 (C,G,T)" in warning


def test_only_distinct_bases_of_one_haplotype_open_a_site() -> None:
    row = _row("*2", "rs3758581", "G", "A")
    for change in ({"gene": "H", "allele": "A"}, {"allele": "g"}, {"allele": "GA"}, {"allele": "R"}):
        assert not _cross_validate_phase_ambiguity([row, row.model_copy(update=change)], [])
    rows = [row, row.model_copy(update={"allele": "a", "gene": "g"})]
    (warning,) = _cross_validate_phase_ambiguity(rows, [])
    assert "*2 at rs3758581 (A,G)" in warning


def test_multiple_base_warning_counts_sites_and_bounds_sorted_examples() -> None:
    sites = ("rs3758581", "rs12769205", "rs58973490", "rs4244285")
    rows = [_row("*2", site, base) for site in sites for base in ("A", "G")]
    (warning,) = _cross_validate_phase_ambiguity(rows, [])
    assert f"{len(sites)} haplotype position(s)" in warning
    assert "(+1 more)" in warning
    assert _cross_validate_phase_ambiguity(rows[::-1], []) == [warning]
