"""The compiler trusts a recorded `authored_event` and never judges two spellings itself (RM375).

An indel can be anchored anywhere inside its repeat, so an authored coordinate and the locus a link
resolved it to can be two spellings of one event: NUDT15's `rs761191455` was `13:48041104 G>GG` in the
old Ensembl snapshot (and in `reference_examples/cpic_gene_pairs/haplotypes.csv`), `13:48041103 T>TG` in
the new one. The compiler holds no reference (P2), so it cannot tell that from a real contradiction; the
enricher can, and records the verdict on the locus's row. What is pinned here, over every table the
two comparers read (`variants.csv` through `resolve_from_table._verify`, the positional kinds through
`resolve_positional_rows`) and over the four states of the cell:

* `same_event` is agreement: no contradiction, the authored coordinate kept, and the fill takes only
  the cells no spelling changes (`rsid`, `chrom`) — never a `ref`/`alts` worn at the author's anchor;
* `different_event` and an empty cell (never judged) keep today's accusation;
* `undecided` keeps the finding but withholds rather than accuses: no "contradicts", no "disagreement";
* the round trip carries the verdict, so lap two reads what lap one read.

Expected values come from the fixtures at runtime.
"""

import csv
import io
import re
from pathlib import Path
from typing import Any

import pytest
from just_dna_compiler.compiler import _POSITIONAL_TABLE_KINDS, compile_module, reverse_module
from just_dna_compiler.compiler.positional import _withheld_detail
from just_dna_compiler.resolution import recorded_verdicts, resolve_from_table, resolve_positional_rows
from just_dna_format.binning import HeteroplasmyRow
from just_dna_format.pgx import HaplotypeOpenPositionRow, HaplotypeRow, PharmVariantRow
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.scoring import ModelTermRow
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import VALID_AUTHORED_EVENT_VERDICTS

RSID = "rs761191455"
#: The new snapshot's spelling (the locus) and the old one's anchor (the authored start).
LOCUS = ("13", 48041103, "T", "TG")
AUTHORED_START = 48041104

#: Every state the cell can hold: the three members and the empty cell (never judged).
STATES: list[str | None] = [*sorted(VALID_AUTHORED_EVENT_VERDICTS), None]

_ACCUSING = re.compile(r"\b(contradicts|disagreement|disagrees)\b")


def _locus(
    verdict: str | None, *, chrom: str = LOCUS[0], key: str = RSID, judged: str | None = None
) -> ResolutionRow:
    """The new snapshot's locus, carrying `verdict` about the authored coordinate `judged`.

    `judged` defaults to the old anchor on `chrom`, the coordinate every row below authors."""
    return ResolutionRow(
        variant_key=key,
        rsid=RSID,
        chrom=chrom,
        start=LOCUS[1],
        ref=LOCUS[2],
        alts=LOCUS[3],
        genome_build="GRCh38",
        locus_index=0,
        source="cache",
        authority="ensembl",
        status="resolved",
        authored_event=verdict,
        judged_coordinate=None
        if verdict is None
        else judged or authored_coordinate_key(chrom, AUTHORED_START, None),
    )


def _positional_row(csv_name: str, *, chrom: str | None) -> Any:
    """One row of each positional kind authoring the old anchor and no allele spelling."""
    if csv_name == "model_terms.csv":
        return ModelTermRow(
            model="local", coefficient=0.5, rsid=RSID, chrom=chrom, start=AUTHORED_START, effect_allele="T"
        )
    if csv_name == "haplotypes.csv":
        return HaplotypeRow(haplotype_name="*1", rsid=RSID, chrom=chrom, start=AUTHORED_START, allele="G")
    if csv_name == "haplotype_open_positions.csv":
        return HaplotypeOpenPositionRow(
            haplotype_name="*1", rsid=RSID, chrom=chrom, start=AUTHORED_START, allowed="A,G"
        )
    if csv_name == "pharm_variants.csv":
        return PharmVariantRow(
            rsid=RSID,
            chrom=chrom,
            start=AUTHORED_START,
            gene="NUDT15",
            genotype="G/G",
            drug="d",
            conclusion="c",
        )
    return HeteroplasmyRow(
        gene="MT-ND5",
        rsid=RSID,
        chrom="MT",
        start=AUTHORED_START,
        reference_sequence="NC_012920.1",
        measure_min=0.0,
        measure_max=0.1,
        conclusion="x",
    )


def _positional_cases() -> list[tuple[str, str | None]]:
    """Each positional kind with a whole coordinate, and the two that may author a half one (CPIC)."""
    cases: list[tuple[str, str | None]] = []
    for csv_name, _model in _POSITIONAL_TABLE_KINDS:
        cases.append((csv_name, "MT" if csv_name == "heteroplasmy.csv" else LOCUS[0]))
        if csv_name != "heteroplasmy.csv":
            cases.append((csv_name, None))
    return cases


@pytest.mark.parametrize("verdict", STATES)
@pytest.mark.parametrize(("csv_name", "chrom"), _positional_cases())
def test_a_positional_row_reads_the_recorded_verdict(
    csv_name: str, chrom: str | None, verdict: str | None
) -> None:
    row = _positional_row(csv_name, chrom=chrom)
    table_chrom = "MT" if csv_name == "heteroplasmy.csv" else LOCUS[0]
    judged = authored_coordinate_key(row.chrom, AUTHORED_START, None)
    report = resolve_positional_rows(
        [row], {row.variant_key: [_locus(verdict, chrom=table_chrom, key=row.variant_key, judged=judged)]}
    )

    assert row.start == AUTHORED_START, "the authored coordinate is never rewritten"
    assert getattr(row, "ref", None) is None and getattr(row, "alts", None) is None, (
        "a ref/alts filled at the author's anchor would be a spelling no source stated"
    )
    if verdict == "same_event":
        assert (report.contradicted, report.undecided) == ([], [])
        assert row.chrom == table_chrom, "the cells no spelling changes are filled"
        assert report.filled == (1 if chrom is None else 0)
    elif verdict == "undecided":
        assert report.contradicted == []
        assert len(report.undecided) == 1
        assert not _ACCUSING.search(report.undecided[0]), report.undecided[0]
        assert row.chrom == chrom, "an undecided row is left as authored"
    else:
        assert report.undecided == []
        assert len(report.contradicted) == 1
        assert "contradicts" in report.contradicted[0]
        assert row.chrom == chrom


@pytest.mark.parametrize("verdict", ["same_event", "undecided"])
def test_a_verdict_about_another_coordinate_is_no_verdict(verdict: str) -> None:
    """The key is the subject's, so a verdict outlives an edit of the coordinate (merge-not-clobber does
    not re-ask a covered subject) and is shared by every table's row under the rsID. Bound to the
    coordinate it judged, a stale one reads as never judged: today's contradiction stands."""
    row = _positional_row("haplotypes.csv", chrom=LOCUS[0])
    row.start = AUTHORED_START + 50
    stale = _locus(verdict, judged=authored_coordinate_key(LOCUS[0], AUTHORED_START, None))
    report = resolve_positional_rows([row], {row.variant_key: [stale]})
    assert (len(report.contradicted), report.undecided) == (1, [])
    outcome = resolve_from_table([_variant(AUTHORED_START + 50)], {RSID: [stale]})
    (ladder,) = outcome.ladders
    assert "(reference disagreement" in ladder.warning


def test_undecided_is_about_the_spelling_only_a_wrong_contig_is_still_accused() -> None:
    row = _positional_row("haplotypes.csv", chrom="12")
    locus = _locus("undecided", judged=authored_coordinate_key("12", AUTHORED_START, None))
    report = resolve_positional_rows([row], {row.variant_key: [locus]})
    assert report.undecided == []
    (sentence,) = report.contradicted
    assert "chrom='12' contradicts" in sentence


def _variant(start: int) -> VariantRow:
    return VariantRow(rsid=RSID, chrom=LOCUS[0], start=start, genotype="G/GG", state="risk", conclusion="c")


@pytest.mark.parametrize("verdict", STATES)
def test_the_snp_core_pair_reads_the_recorded_verdict(verdict: str | None) -> None:
    outcome = resolve_from_table([_variant(AUTHORED_START)], {RSID: [_locus(verdict)]})
    found = [
        ladder.warning
        for ladder in outcome.ladders
        if getattr(ladder.warning, "code", None) == "rsid_coordinate_disagrees"
    ]
    assert [v.start for v in outcome.variants] == [AUTHORED_START]
    if verdict == "same_event":
        assert found == []
        assert outcome.channels(strict=True)[0] == [], "no strict refusal"
    elif verdict == "undecided":
        assert len(found) == 1
        assert not _ACCUSING.search(found[0]), found[0]
        (refusal,) = outcome.channels(strict=True)[0]
        assert not _ACCUSING.search(refusal) and "Fix one of the two" not in refusal, refusal
    else:
        assert len(found) == 1
        assert "(reference disagreement" in found[0]


_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)


def _cells(row: ResolutionRow) -> str:
    return ",".join("" if v is None else str(v) for v in row.model_dump().values())


def _module(root: Path, verdict: str | None) -> Path:
    spec = root / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (spec / "haplotypes.csv").write_text(
        f"haplotype_name,rsid,chrom,start,allele,gene\n*1,{RSID},13,{AUTHORED_START},G,NUDT15\n",
        encoding="utf-8",
    )
    (spec / "resolution.csv").write_text(
        ",".join(ResolutionRow.model_fields) + "\n" + _cells(_locus(verdict)) + "\n", encoding="utf-8"
    )
    return spec


def _contradictions(warnings: list[str]) -> list[str]:
    """`positional_identity_contradicted` by its pinned phrase: a manifest's warnings are plain strings."""
    return [w for w in warnings if "are left exactly as authored" in w]


@pytest.mark.parametrize(
    ("verdict", "bound", "guidance"),
    [
        (
            "different_event",
            "GA",
            "The stated ALT GA was judged a different event from the table's. "
            "`enrich --rederive` cannot clear this disagreement. Please correct the ALT or the coordinate.",
        ),
        (
            "same_event",
            "GG",
            "The table records agreement for GG at this coordinate, but not for GA. "
            "Re-deriving judges this ALT against the reference again, and a wrong ALT stays refused. "
            "Correct the ALT if it does not spell the table's event.",
        ),
    ],
)
def test_wrong_alt_refusal(tmp_path: Path, verdict: str, bound: str, guidance: str) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\n")
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        f"{RSID},{LOCUS[0]},{AUTHORED_START},G,GA,G/GA,risk,x,NUDT15\n"
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{RSID},30447069\n")
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status,"
        "authored_event,judged_coordinate\n"
        f"{RSID},{RSID},{','.join(map(str, LOCUS))},GRCh38,0,cache,resolved,"
        f"{verdict},{LOCUS[0]}:{AUTHORED_START}:G:{bound}\n"
    )
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    assert not strict.success and "rsid_coordinate_disagrees" in strict.errors_summary
    assert any(guidance in error for error in strict.errors), strict.errors
    best = compile_module(spec, tmp_path / "best", strict=False)
    assert best.success, best.errors
    assert any(w.endswith("(reference disagreement).") for w in best.manifest.compilation.warnings)


@pytest.mark.parametrize(
    ("verdict", "start", "bound"),
    [
        ("different_event", AUTHORED_START, None),
        ("different_event", AUTHORED_START, "GG"),
        ("same_event", AUTHORED_START + 1, "GG"),
        ("undecided", AUTHORED_START, "GG"),
    ],
)
def test_wrong_alt_guidance_needs_a_bound_judgment(verdict: str, start: int, bound: str | None) -> None:
    row = VariantRow(
        rsid=RSID,
        chrom=LOCUS[0],
        start=AUTHORED_START,
        ref="G",
        alts="GA",
        genotype="G/GA",
        state="risk",
        conclusion="x",
    )
    judged = authored_coordinate_key(row.chrom, start, row.ref, alts=bound)
    outcome = resolve_from_table([row], {RSID: [_locus(verdict, judged=judged)]})
    (refusal,) = outcome.channels(strict=True)[0]
    assert "was judged a different event" not in refusal
    assert "The table records agreement for" not in refusal


@pytest.mark.parametrize("verdict", ["same_event", "undecided"])
def test_the_verdict_survives_the_round_trip(tmp_path: Path, verdict: str) -> None:
    """Lap two compiles from what reverse wrote, so the verdict must ride the artifact back, or the
    finding a recorded `same_event` silenced returns on the second lap (`@lap-stable-means-a-property-of-the-module`)."""
    spec = _module(tmp_path, verdict)
    first = compile_module(spec, tmp_path / "a1", strict=True)
    assert first.success, first.errors
    reverse_module(tmp_path / "a1", tmp_path / "rev")
    rows = list(
        csv.DictReader(io.StringIO((tmp_path / "rev" / "resolution.csv").read_text(encoding="utf-8")))
    )
    assert [(r["start"], r["ref"], r["alts"], r["authored_event"]) for r in rows] == [
        (str(LOCUS[1]), LOCUS[2], LOCUS[3], verdict)
    ]
    second = compile_module(tmp_path / "rev", tmp_path / "a2", strict=True)
    assert second.success, second.errors
    one, two = first.manifest.compilation, second.manifest.compilation
    assert one.resolution_signature == two.resolution_signature
    assert _contradictions(one.warnings) == _contradictions(two.warnings)
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    if verdict == "same_event":
        assert _contradictions(one.warnings) == []


def test_joinability_withholds_an_undecided_spelling() -> None:
    row = HaplotypeRow(haplotype_name="*1", rsid=RSID, start=AUTHORED_START, allele="G")
    locus = _locus("undecided", judged=authored_coordinate_key(None, AUTHORED_START, None))
    table = {RSID: [locus]}
    report = resolve_positional_rows([row], table)
    assert report.ref_gaps == {0: "spelling recorded as undecided"}
    detail = _withheld_detail([row], table, locus.genome_build)
    assert "1 row with spelling recorded as undecided" in detail
    assert "authored identity differs" not in detail
    assert f"{RSID}: authored start={AUTHORED_START}, placement {locus.chrom}:{locus.start}" in detail


def test_positional_verdict_binds_symbolic_alts() -> None:
    row = ModelTermRow(
        model="local",
        coefficient=0.5,
        rsid="rs1667266283",
        chrom="2",
        start=47475521,
        ref="G",
        alts="<DEL:926>",
        effect_allele="G",
    )
    locus = ResolutionRow(
        variant_key=row.rsid,
        rsid=row.rsid,
        chrom=row.chrom,
        start=row.start,
        ref="G" + "C" * 926,
        alts=row.ref,
        genome_build="GRCh38",
        locus_index=0,
        source="cache",
        status="resolved",
        authored_event="same_event",
        judged_coordinate="2:47475521:G:<DEL:926>",
    )
    table = {locus.variant_key: [locus]}
    assert not resolve_positional_rows([row], table).contradicted
    edited = row.model_copy(update={"alts": "<DEL:500>"})
    assert resolve_positional_rows([edited], table).contradicted


@pytest.mark.parametrize(("ref", "alt", "edit"), [("G", "GG", "A,C"), ("TG", "T", "C"), ("G", "A", "C")])
def test_only_an_unbound_record_accepts_a_disjoint_edit(ref: str, alt: str, edit: str) -> None:
    place = (LOCUS[0], AUTHORED_START, ref)
    old = _locus("same_event", judged=authored_coordinate_key(*place))
    bound = _locus("same_event", judged=authored_coordinate_key(*place, alts=alt))
    assert recorded_verdicts(*place, [old], alts=edit) == {"same_event"}
    assert recorded_verdicts(*place, [old], alts=f"{alt},<DEL:926>") == set()
    assert recorded_verdicts(*place, [bound], alts=alt) == {"same_event"}
    # RM747: editing a list keeps a bound verdict only while an agreeing allele remains.
    assert recorded_verdicts(*place, [bound], alts=f"{edit},{alt}") == {"same_event"}
    assert recorded_verdicts(*place, [bound], alts=edit) == set()
    assert recorded_verdicts(*place, [bound]) == {"same_event"}


def test_bound_lists_need_one_shared_member_at_the_judged_coordinate() -> None:
    place = (LOCUS[0], AUTHORED_START, "G")
    bound = _locus("same_event", judged=authored_coordinate_key(*place, alts="GG,A,<DEL:926>"))
    assert recorded_verdicts(*place, [bound], alts="gg, a") == {"same_event"}
    assert recorded_verdicts(*place, [bound], alts="<DEL:926>") == {"same_event"}
    assert recorded_verdicts(*place, [bound], alts="G") == set()
    assert recorded_verdicts(*place, [bound], alts="GG,C") == {"same_event"}
    assert recorded_verdicts(*place, [bound], alts="C, gg") == {"same_event"}
    mixed = _locus("same_event", judged=f"{authored_coordinate_key(*place)}: gg ")
    assert recorded_verdicts(*place, [mixed], alts="GG") == {"same_event"}
    assert recorded_verdicts(*place, [bound], alts="<DEL:92>") == set()
    assert recorded_verdicts("13", AUTHORED_START, "GG", [bound]) == set()
    assert recorded_verdicts("13", AUTHORED_START + 1, "G", [bound]) == set()


@pytest.mark.parametrize("alt", [None, "T"])
@pytest.mark.parametrize("binding", ["absent", "bare", "T", "GT", "GT,T", "elsewhere"])
def test_strict_instruction_for_each_binding(alt: str | None, binding: str) -> None:
    row = VariantRow(
        rsid=RSID,
        chrom=LOCUS[0],
        start=AUTHORED_START,
        ref="G",
        alts=alt,
        genotype=f"G/{alt or 'G'}",
        state="risk",
        conclusion="NUDT15",
    )
    start = AUTHORED_START + 6 if binding == "elsewhere" else AUTHORED_START
    bound = {"bare": None, "absent": None, "elsewhere": "T"}.get(binding, binding)
    judged = authored_coordinate_key(row.chrom, start, row.ref, alts=bound)
    locus = _locus(None if binding == "absent" else "different_event", judged=judged)
    outcome = resolve_from_table([row], {RSID: [locus]})
    (refusal,) = outcome.channels(strict=True)[0]
    advice = refusal.partition("compile without strict.")[2]
    if binding in {"absent", "elsewhere"} or (alt and binding in {"bare", "GT"}):
        assert "enrich --rederive" in advice
    elif not alt and bound:
        assert "correct the row stating it" in advice
    elif not alt:
        assert "correct the coordinate" in advice
    else:
        assert "correct the ALT or the coordinate" in advice
