"""RM669: `haplotype_open_positions.csv`, the positions a star allele leaves open (PROPOSAL_0_14_PT2 § 5).

Built on the CYP2C19 reference example, whose `*2` CPIC defines by rs4244285 A plus three positions it writes `R`
(rs12769205, rs58973490, rs3758581). The example predates RM669 and defines two of those three by a concrete `G`;
a copy here drops those two rows and states the three as open, which is what a draft from the current snapshot
writes.
"""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.reverse import reconstructed_projection
from just_dna_compiler.compiler.table_checks import (
    OPEN_POSITIONS_PHRASE,
    OpenSite,
    open_position_conflict,
    open_positions,
    site_keys,
)
from just_dna_compiler.compiler.tables import ARTIFACT_PARQUETS, LEAD_PARQUETS, TABLE_KINDS
from just_dna_format.alleles import IUPAC_AMBIGUITY_CODES, IUPAC_BASES
from just_dna_format.keys import key_allele, key_compared, key_int, key_of, key_rsid, key_text
from just_dna_format.manifest import read_manifest
from just_dna_format.pgx import HaplotypeOpenPositionRow, HaplotypeRow
from pydantic import ValidationError

_EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "cyp2c19_star_alleles"
_OPEN = "haplotype_open_positions.csv"
#: CPIC's three `R` positions of CYP2C19 `*2` (the cached snapshot, 2026-12-24).
_STAR2_OPEN = ("rs12769205", "rs58973490", "rs3758581")


def _spec(tmp_path: Path, *, open_rows: str | None) -> Path:
    """The example without its verification record, `*2` reduced to rs4244285, and the open rows given."""
    spec = tmp_path / "spec"
    shutil.copytree(_EXAMPLE, spec)
    (spec / "verification.json").unlink()
    haplotypes = spec / "haplotypes.csv"
    lines = haplotypes.read_text().splitlines(keepends=True)
    haplotypes.write_text(
        "".join(line for line in lines if not line.startswith(("*2,rs12769205,", "*2,rs3758581,")))
    )
    if open_rows is not None:
        (spec / _OPEN).write_text(open_rows)
    return spec


def _star2_open(*, spelled: tuple[str, str, str] = ("A,G", "G,A", "a, g")) -> str:
    rows = "".join(f'*2,CYP2C19,{rsid},"{bases}"\n' for rsid, bases in zip(_STAR2_OPEN, spelled, strict=True))
    return "haplotype_name,gene,rsid,allowed\n" + rows


# ── the model ────────────────────────────────────────────────────────────────────────────────────


def test_allowed_is_stored_as_plain_sorted_bases() -> None:
    """Every spelling of one base set is one cell (D5): the order, the case and the spacing are not the claim."""
    for spelled in ("A,G", "G,A", "a, g", "G,A,G", " g ,a,"):
        row = HaplotypeOpenPositionRow(haplotype_name="*2", rsid="rs3758581", allowed=spelled)
        assert row.allowed == "A,G", spelled


@pytest.mark.parametrize("code", sorted(IUPAC_AMBIGUITY_CODES))
def test_a_code_letter_is_refused_naming_the_bases_it_stands_for(code: str) -> None:
    with pytest.raises(ValidationError) as caught:
        HaplotypeOpenPositionRow(haplotype_name="*2", rsid="rs3758581", allowed=code)
    spelled = ",".join(sorted(IUPAC_BASES[code]))
    assert f"IUPAC code '{code}', which stands for {spelled}" in str(caught.value)


def test_the_code_table_covers_every_code_with_two_or_more_plain_bases() -> None:
    assert set(IUPAC_BASES) == IUPAC_AMBIGUITY_CODES
    assert all(len(bases) >= 2 and bases <= set("ACGT") for bases in IUPAC_BASES.values())


@pytest.mark.parametrize(
    ("allowed", "fragment"),
    [
        ("A", "names 1 distinct base(s)"),
        ("A,A", "names 1 distinct base(s)"),
        ("", "names 0 distinct base(s)"),
        ("A|G", "is not one plain base"),
        ("AG", "is not one plain base"),
        ("A,<DEL>", "is not one plain base"),
    ],
)
def test_anything_but_two_or_more_plain_bases_is_refused(allowed: str, fragment: str) -> None:
    with pytest.raises(ValidationError) as caught:
        HaplotypeOpenPositionRow(haplotype_name="*2", rsid="rs3758581", allowed=allowed)
    assert fragment in str(caught.value)


def test_a_row_needs_an_rsid_or_a_whole_coordinate() -> None:
    HaplotypeOpenPositionRow(haplotype_name="*4", chrom="22", start=42126625, allowed="A,G")
    for partial in ({"start": 42126625}, {"chrom": "22"}, {}):
        with pytest.raises(ValidationError, match="rsid, or chrom \\+ start"):
            HaplotypeOpenPositionRow(haplotype_name="*4", allowed="A,G", **partial)


def test_open_positions_still_precede_the_new_panel_in_listing_order() -> None:
    assert [entry[:2] for entry in TABLE_KINDS[-3:]] == [
        (_OPEN, "haplotype_open_positions.parquet"),
        ("ancestry_markers.csv", "ancestry_markers.parquet"),
        ("ancestry_loadings.csv", "ancestry_loadings.parquet"),
    ]
    assert "haplotype_open_positions.parquet" in ARTIFACT_PARQUETS
    assert "haplotype_open_positions.parquet" in LEAD_PARQUETS


# ── the accessor RM266 reads ─────────────────────────────────────────────────────────────────────


def test_the_accessor_gives_one_site_per_position_keyed_through_the_keying_layer() -> None:
    """One `OpenSite` per row, carrying every key the row states, so a list counts positions, never keys."""
    ag = frozenset({key_allele("allowed", "A"), key_allele("allowed", "G")})
    place = key_of(key_compared("chrom", "22"), key_int(42126625))
    rows = [
        HaplotypeOpenPositionRow(haplotype_name="*2", gene="CYP2C19", rsid="rs3758581", allowed="G,A"),
        HaplotypeOpenPositionRow(
            haplotype_name="*4", gene="cyp2d6", rsid="rs5", chrom="chr22", start=42126625, allowed="A,G"
        ),
        HaplotypeOpenPositionRow(haplotype_name="*9", chrom="1", start=7, allowed="C,T"),
    ]
    assert open_positions(rows) == {
        (key_compared("gene", "CYP2C19"), key_text("*2")): [OpenSite((key_of(key_rsid("rs3758581")),), ag)],
        (key_compared("gene", "CYP2D6"), key_text("*4")): [OpenSite((key_of(key_rsid("rs5")), place), ag)],
        (None, key_text("*9")): [
            OpenSite(
                (key_of(key_compared("chrom", "1"), key_int(7)),),
                frozenset({key_allele("allowed", "C"), key_allele("allowed", "T")}),
            )
        ],
    }


def test_a_drafted_haplotype_lists_each_open_position_once() -> None:
    """CPIC's rows carry an rsID and a coordinate; the accessor still lists CYP2C19 `*2`'s three positions once."""
    rows = [
        HaplotypeOpenPositionRow(
            haplotype_name="*2", gene="CYP2C19", rsid=rsid, chrom="10", start=start, allowed="A,G"
        )
        for rsid, start in zip(_STAR2_OPEN, (94775367, 94775507, 94842866), strict=True)
    ]
    [sites] = open_positions(rows).values()
    assert len(sites) == len(rows)


def test_a_defining_row_with_an_rsid_finds_a_coordinate_only_open_position() -> None:
    """CPIC gives two of CYP2D6 `*4`'s open positions no rsID; a defining row there carries one beside its place."""
    defining = HaplotypeRow(haplotype_name="*4", rsid="rs1", chrom="22", start=42126625, allele="A")
    opened = HaplotypeOpenPositionRow(haplotype_name="*4", chrom="chr22", start=42126625, allowed="A,G")
    elsewhere = HaplotypeRow(haplotype_name="*4", rsid="rs2", chrom="22", start=42126626, allele="A")
    assert site_keys(defining) == (
        key_of(key_rsid("rs1")),
        key_of(key_compared("chrom", "22"), key_int(42126625)),
    )
    [[site]] = open_positions([opened]).values()
    assert site.names(defining) and not site.names(elsewhere)
    assert open_position_conflict(opened, [defining]) is defining


def test_an_indel_anchored_at_an_open_position_is_another_event() -> None:
    """A deletion anchored at the position, or a symbolic allele there, is another `variant_key`: no conflict."""
    opened = HaplotypeOpenPositionRow(haplotype_name="*4", chrom="22", start=100, allowed="A,G")
    for event in (
        HaplotypeRow(haplotype_name="*4", chrom="22", start=100, ref="GA", allele="G"),
        HaplotypeRow(haplotype_name="*4", chrom="22", start=100, ref="G", allele="GT"),
        HaplotypeRow(haplotype_name="*4", chrom="22", start=100, allele="<DEL:1500>"),
    ):
        assert open_position_conflict(opened, [event]) is None, event
    # A single base with an unstated `ref` is not another event: unknown is not different.
    snv = HaplotypeRow(haplotype_name="*4", chrom="22", start=100, allele="G")
    assert open_position_conflict(opened, [snv]) is snv


# ── compile, reverse, compile ────────────────────────────────────────────────────────────────────


def test_the_round_trip_reproduces_both_digests_and_the_authored_cells(tmp_path: Path) -> None:
    spec = _spec(tmp_path, open_rows=_star2_open())
    first = compile_module(spec, tmp_path / "first")
    assert first.success, first.errors
    assert first.manifest is not None
    reverse_module(tmp_path / "first", tmp_path / "back")
    with (tmp_path / "back" / _OPEN).open(newline="") as stream:
        back = list(csv.DictReader(stream))
    # The filled coordinate stays in the parquet; reverse gives back what was authored, canonical bases included.
    assert [
        (r["haplotype_name"], r["gene"], r["rsid"], r["chrom"], r["start"], r["allowed"]) for r in back
    ] == [("*2", "CYP2C19", rsid, "", "", "A,G") for rsid in _STAR2_OPEN]
    second = compile_module(tmp_path / "back", tmp_path / "second")
    assert second.success, second.errors
    assert second.manifest is not None
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert second.manifest.content_signature == first.manifest.content_signature


def test_the_positions_are_filled_from_resolution_like_the_defining_rows(tmp_path: Path) -> None:
    spec = _spec(tmp_path, open_rows=_star2_open())
    assert compile_module(spec, tmp_path / "out").success
    with (spec / "resolution.csv").open(newline="") as stream:
        resolution = {r["rsid"]: r for r in csv.DictReader(stream)}
    frame = pl.read_parquet(tmp_path / "out" / "haplotype_open_positions.parquet")
    for row in frame.iter_rows(named=True):
        placed = resolution[row["rsid"]]
        assert (row["chrom"], row["start"]) == (placed["chrom"], int(placed["start"]))
        assert row["authored_ident"] == ["rsid"]


def test_a_module_without_the_table_carries_no_trace_of_it(tmp_path: Path) -> None:
    """The table adds its own parquet and its own rows, nothing else: every other file is byte-identical."""
    without = compile_module(_spec(tmp_path / "a", open_rows=None), tmp_path / "without")
    with_it = compile_module(_spec(tmp_path / "b", open_rows=_star2_open()), tmp_path / "with")
    assert without.success and with_it.success
    assert without.manifest is not None and with_it.manifest is not None
    before = {f.name: f.sha256 for f in without.manifest.artifact.files}
    after = {f.name: f.sha256 for f in with_it.manifest.artifact.files}
    assert "haplotype_open_positions.parquet" not in before
    assert set(after) - set(before) == {"haplotype_open_positions.parquet"}
    assert {k: after[k] for k in before} == before


# ── the refusals, by validate as by compile ──────────────────────────────────────────────────────


def _both(spec: Path, tmp_path: Path) -> tuple[list[str], list[str]]:
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid is compiled.success is False
    return checked.errors, compiled.errors


def test_a_code_letter_is_refused_by_validate_and_by_compile(tmp_path: Path) -> None:
    spec = _spec(tmp_path, open_rows="haplotype_name,gene,rsid,allowed\n*2,CYP2C19,rs3758581,R\n")
    for errors in _both(spec, tmp_path):
        assert any(
            "haplotype_open_positions.csv line 2 [allowed]" in e and "stands for A,G" in e for e in errors
        ), errors


def test_a_position_both_defining_and_open_is_refused_by_validate_and_by_compile(tmp_path: Path) -> None:
    """The open row names the place by rsID, the defining row by rsID and position: they meet after the fill."""
    spec = _spec(tmp_path, open_rows=_star2_open())
    (spec / "haplotypes.csv").write_text(
        (spec / "haplotypes.csv").read_text() + "*2,rs3758581,94842866,G,CYP2C19\n"
    )
    for errors in _both(spec, tmp_path):
        [error] = [e for e in errors if "both defining and open" in e]
        assert "1 position(s)" in error and "CYP2C19 *2 at 10:94842866 rs3758581" in error


def test_one_place_opened_by_rsid_and_by_coordinate_is_a_duplicate(tmp_path: Path) -> None:
    """Two stamped keys (an rsID, a coordinate), one place after the fill: two `allowed` sets for one
    position are refused, or row order would pick RM266's `open` groups."""
    rows = (
        "haplotype_name,gene,rsid,chrom,start,allowed\n"
        '*2,CYP2C19,rs3758581,,,"A,G"\n'
        '*2,CYP2C19,,chr10,94842866,"A,T"\n'
    )
    spec = _spec(tmp_path, open_rows=rows)
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid is compiled.success is False
    for result in (checked, compiled):
        [error] = [e for e in result.errors if "name a position another row already opens" in e]
        assert "1 row(s)" in error and "CYP2C19 *2 at 10:94842866" in error
        assert result.errors_summary.get("duplicate_row_key") == 1, result.errors_summary


def test_two_genes_naming_one_haplotype_are_two_haplotypes(tmp_path: Path) -> None:
    """`gene` tells the rows apart when both state it (RM356), so another gene's `*2` open there is no conflict."""
    spec = _spec(tmp_path, open_rows=_star2_open().replace("*2,CYP2C19,rs3758581", "*2,CYP2C9,rs3758581"))
    (spec / "haplotypes.csv").write_text(
        (spec / "haplotypes.csv").read_text() + "*2,rs3758581,94842866,G,CYP2C19\n"
    )
    result = validate_spec(spec)
    assert not [e for e in result.errors if "both defining and open" in e]


def test_one_position_twice_for_one_haplotype_is_a_duplicate(tmp_path: Path) -> None:
    spec = _spec(tmp_path, open_rows=_star2_open() + '*2,CYP2C19,rs3758581,"C,T"\n')
    for errors in _both(spec, tmp_path):
        assert any("duplicate" in e.lower() and _OPEN in e for e in errors), errors


def test_an_undefined_haplotype_warns_under_the_code_that_case_has(tmp_path: Path) -> None:
    spec = _spec(tmp_path, open_rows=_star2_open() + '*99,CYP2C19,rs4986893,"A,G"\n')
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid and compiled.success, compiled.errors
    fragment = "haplotype(s) given open positions are not defined in haplotypes.csv"
    [warning] = [w for w in checked.warnings if fragment in w]
    assert "1 haplotype(s)" in warning and "CYP2C19 *99" in warning
    assert warning in compiled.warnings
    assert compiled.warnings_summary["star_allele_undefined"] >= 1


def test_no_warning_when_every_open_haplotype_is_defined(tmp_path: Path) -> None:
    checked = validate_spec(_spec(tmp_path, open_rows=_star2_open()))
    assert checked.valid, checked.errors
    assert not [w for w in checked.warnings if "given open positions" in w]


# ── RM266 reads the table: the open kind of `compilation.diplotype_ambiguities` ─────────────────────


def _open_sentences(warnings: list[str]) -> list[str]:
    return [w for w in warnings if OPEN_POSITIONS_PHRASE in w]


def test_open_positions_make_pairs_open_the_same_in_validate_and_compile(tmp_path: Path) -> None:
    """`*2`'s three open positions take every pair naming it out of the equality groups and into `open`.

    The pre-flight and the compile each build the open sites from the filled table, and both publish one
    open sentence for the gene, the same bytes; its group count is the manifest's.
    """
    spec = _spec(tmp_path, open_rows=_star2_open())
    checked = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert checked.valid and compiled.success, compiled.errors
    assert compiled.manifest is not None
    field = compiled.manifest.compilation.diplotype_ambiguities
    assert field is not None
    entry = field["cyp2c19"]
    groups = [group.pairs for group in entry.groups if group.kind == "open"]
    assert groups and entry.open_complete is True
    assert all(any("*2" in pair for pair in group[:1]) for group in groups)
    assert not any("*2" in pair for group in entry.groups if group.kind != "open" for pair in group.pairs)
    (sentence,) = _open_sentences(compiled.warnings)
    assert _open_sentences(checked.warnings) == [sentence]
    assert sentence.startswith(f"CYP2C19: {len(groups)} group(s) of diplotype rows name a haplotype")
    first, *rest = groups[0]
    assert f"{first[0]}/{first[1]} fits " + ", ".join(f"{a}/{b}" for a, b in rest) in sentence

    # Without the table nothing is open and no open sentence is published by either command.
    plain = _spec(tmp_path / "plain", open_rows=None)
    without = compile_module(plain, tmp_path / "plain-out")
    assert without.success and without.manifest is not None
    assert not _open_sentences(without.warnings) and not _open_sentences(validate_spec(plain).warnings)
    plain_field = without.manifest.compilation.diplotype_ambiguities or {}
    assert all(g.kind != "open" for e in plain_field.values() for g in e.groups)


@pytest.mark.parametrize(
    ("axis", "value"), [("response", "normal response"), ("recommendation_strength", "moderate")]
)
def test_open_pairs_with_one_phenotype_but_different_advice_round_trip(
    tmp_path: Path, axis: str, value: str
) -> None:
    """RM717: change just one cell of two otherwise matching clopidogrel recommendations."""
    spec = _spec(tmp_path, open_rows=_star2_open())
    table = spec / "diplotypes.csv"
    with table.open() as source:
        rows = [
            row
            for row in csv.DictReader(source)
            if row["drug"] == "clopidogrel"
            and (row["haplotype_a"], row["haplotype_b"]) in {("*1", "*2"), ("*2", "*38")}
        ]
    first, second = rows
    for row in rows:
        row["response"] = "reduced response"
    assert first[axis] == second[axis] != value
    second[axis] = value
    with table.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(first))
        writer.writeheader()
        writer.writerows(rows)

    checked = validate_spec(spec)
    out = tmp_path / "out"
    built = compile_module(spec, out)
    assert checked.valid and built.success and built.manifest is not None, built.errors
    field = built.manifest.compilation.diplotype_ambiguities
    assert field is not None
    (group,) = field["cyp2c19"].groups
    assert group.kind == "open"
    assert set(group.pairs) == {(r["haplotype_a"], r["haplotype_b"]) for r in rows}
    (warning,) = _open_sentences(built.warnings)
    assert _open_sentences(checked.warnings) == [warning]

    restored = tmp_path / "restored"
    reverse_module(out, restored)
    again = compile_module(restored, tmp_path / "again")
    assert again.success and again.manifest is not None, again.errors
    assert again.manifest.compilation.diplotype_ambiguities == field
    assert again.manifest.artifact.digest == built.manifest.artifact.digest
    assert again.manifest.content_signature == built.manifest.content_signature


def test_an_open_row_placed_by_coordinate_opens_the_same_pairs(tmp_path: Path) -> None:
    """The site rule is RM669's `site_keys`: a row naming the place by `chrom`+`start` (here `chr10`) meets
    the rsID-keyed definitions after the fill exactly as the rsID row does."""
    by_rsid = compile_module(_spec(tmp_path / "a", open_rows=_star2_open()), tmp_path / "a-out")
    with (_EXAMPLE / "resolution.csv").open() as handle:
        starts = {row["rsid"]: row["start"] for row in csv.DictReader(handle) if row["rsid"] in _STAR2_OPEN}
    assert set(starts) == set(_STAR2_OPEN)
    rows = "".join(f'*2,CYP2C19,chr10,{starts[rsid]},"A,G"\n' for rsid in _STAR2_OPEN)
    by_place = compile_module(
        _spec(tmp_path / "b", open_rows="haplotype_name,gene,chrom,start,allowed\n" + rows),
        tmp_path / "b-out",
    )
    assert by_rsid.success and by_place.success, by_place.errors
    assert by_rsid.manifest is not None and by_place.manifest is not None
    one = by_rsid.manifest.compilation.diplotype_ambiguities
    assert one is not None and any(g.kind == "open" for g in one["cyp2c19"].groups)
    assert by_place.manifest.compilation.diplotype_ambiguities == one
    assert _open_sentences(by_place.warnings) == _open_sentences(by_rsid.warnings)


def test_the_open_groups_survive_reverse_and_recompile(tmp_path: Path) -> None:
    """P7: the field lives only in the manifest, so it is compared beside the digests, lap against lap."""
    first = tmp_path / "first"
    assert compile_module(_spec(tmp_path, open_rows=_star2_open()), first).success
    reverse_module(first, tmp_path / "reversed")
    second = tmp_path / "second"
    assert compile_module(tmp_path / "reversed", second).success
    one, two = read_manifest(first / "manifest.json"), read_manifest(second / "manifest.json")
    assert one.compilation.diplotype_ambiguities is not None
    assert any(g.kind == "open" for g in one.compilation.diplotype_ambiguities["cyp2c19"].groups)
    assert one.compilation.diplotype_ambiguities == two.compilation.diplotype_ambiguities
    assert reconstructed_projection(one) == reconstructed_projection(two)
    assert one.artifact.digest == two.artifact.digest


def _two_bases(tmp_path: Path, *, reverse: bool = False) -> Path:
    """State *1's and *38's bases at rs3758581 as alternatives on *2 (RM716)."""
    spec = _spec(tmp_path, open_rows=None)
    path = spec / "haplotypes.csv"
    with path.open() as source:
        bases = [
            {**row, "haplotype_name": "*2"}
            for row in csv.DictReader(source)
            if row["rsid"] == "rs3758581" and row["haplotype_name"] in {"*1", "*38"}
        ]
    with path.open("a", newline="") as target:
        csv.DictWriter(target, fieldnames=list(bases[0])).writerows(reversed(bases) if reverse else bases)
    return spec


@pytest.mark.parametrize("reverse", [False, True])
def test_two_defining_bases_give_the_same_open_group_in_either_order(tmp_path: Path, reverse: bool) -> None:
    spec = _two_bases(tmp_path, reverse=reverse)
    explicit = _spec(
        tmp_path / "explicit", open_rows='haplotype_name,gene,rsid,allowed\n*2,CYP2C19,rs3758581,"A,G"\n'
    )
    # The example's two pairs agree. Give them distinct claims in one context to exercise RM708's gate.
    for module in (spec, explicit):
        (module / "diplotypes.csv").write_text(
            "gene,haplotype_a,haplotype_b,conclusion\nCYP2C19,*1,*2,first\nCYP2C19,*2,*38,second\n"
        )
    expected = compile_module(explicit, tmp_path / "explicit-out")
    assert expected.success and expected.manifest is not None, expected.errors
    field = expected.manifest.compilation.diplotype_ambiguities
    assert field is not None
    assert [(g.kind, g.pairs) for g in field["cyp2c19"].groups] == [("open", [("*1", "*2"), ("*2", "*38")])]
    assert "haplotype_multiple_bases" not in expected.manifest.compilation.warnings_summary

    out = tmp_path / "out"
    built = compile_module(spec, out)
    assert built.success and built.manifest is not None, built.errors
    assert built.manifest.compilation.diplotype_ambiguities == field
    assert _open_sentences(built.warnings) == _open_sentences(expected.warnings)
    restored = tmp_path / "restored"
    reverse_module(out, restored)
    assert not (restored / _OPEN).exists()
    for module in (spec, restored):
        with (module / "haplotypes.csv").open() as handle:
            alleles = [
                r["allele"]
                for r in csv.DictReader(handle)
                if r["haplotype_name"] == "*2" and r["rsid"] == "rs3758581"
            ]
        assert alleles == (["G", "A"] if reverse else ["A", "G"])
    again = compile_module(restored, tmp_path / "again")
    assert again.success and again.manifest is not None, again.errors
    assert again.manifest.artifact.digest == built.manifest.artifact.digest
    assert again.manifest.compilation.diplotype_ambiguities == field
    assert again.manifest.compilation.warnings == built.manifest.compilation.warnings


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("with_pairs", [False, True])
def test_two_defining_bases_warn_once_even_without_diplotypes(
    tmp_path: Path, strict: bool, with_pairs: bool
) -> None:
    spec = _two_bases(tmp_path)
    if not with_pairs:
        (spec / "diplotypes.csv").unlink()
    checked = validate_spec(spec, strict=strict)
    built = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and built.success and built.manifest is not None, built.errors
    compilation = built.manifest.compilation
    assert compilation.warnings_summary.get("haplotype_multiple_bases") == 1
    for warnings in (checked.warnings, built.warnings, compilation.warnings):
        (message,) = [w for w in warnings if "multiple bases at one position" in w]
        assert "CYP2C19 *2 at rs3758581 (A,G)" in message
        assert "move them to haplotype_open_positions.csv once your consumers read that table" in message
        assert message in compilation.warnings
    if not with_pairs:
        assert compilation.diplotype_ambiguities is None
