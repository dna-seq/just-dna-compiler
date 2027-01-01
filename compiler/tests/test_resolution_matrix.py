"""The resolution round-trip contract, enumerated.

Resolution is where authored data meets injected facts, and the ways the two can disagree are a
*finite* set: five identity columns (`rsid`, `chrom`, `start`, `ref`, `alts`) the author may or may
not supply, crossed with what the table says about them. This file enumerates that set and pins one
rule over all of it:

> **Every combination is either round-trip stable on all three signatures, or it fails in `strict`.**

`best_effort` may carry an imperfect module and say so; `strict` promises a *reproducible* artifact, so
anything that cannot be reproduced from the injected table must not compile under it. An ambiguous
label can still refuse even when the artifact bytes are stable. The S182 cases below pin the exception
for a position-authored row whose recorded candidates all name the same VRS allele.

The three signatures answer three different questions and all must hold:
  * `artifact.digest` — are the compiled bytes the same?
  * `content_signature` — is it still the same *authored* module? (this is the one that broke: reverse
    used to materialize resolved coordinates into `variants.csv`)
  * `resolution_signature` — do the resolved facts survive being written back out?
"""

import csv
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec
from just_dna_compiler.resolution import LocusSpelling, mirror_exclusions, resolve_from_table, usable_loci
from just_dna_format.base import derive_variant_key
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vrs import derive_vrs_allele_id

_YAML = "schema_version: '1.0'\nmodule:\n  name: demo\n  title: D\n  description: d\n  report_title: D\ngenome_build: GRCh38\n"
_RES_HEADER = (
    "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status,"
    "rsid_alternates,fetched_at,authored_event,judged_coordinate,rsid_status,rsid_current,dbsnp_history_release\n"
)
_VAR_HEADER = "rsid,chrom,start,ref,alts,genotype,state,conclusion\n"

# Authored identities the fixtures below key on. Derived, never pasted: a coord+alt substitution keys
# on its VRS allele id since 0.5, so a hand-written `7:700:C:G` would silently fail to join.
_KEY_COORD_ALT = derive_variant_key(None, "7", 700, "C", "G")
_KEY_COORD_ONLY = derive_variant_key(None, "7", 700, "C")


def _row(
    key, rsid, chrom, start, ref, alts, idx=0, status="resolved", alternates="", event="", judged=""
) -> str:
    cell = f'"{alternates}"' if alternates else ""
    return f"{key},{rsid},{chrom},{start},{ref},{alts},GRCh38,{idx},manual,{status},{cell},,{event},{judged},,,\n"


_PHARM_HEADER = "rsid,chrom,start,ref,gene,genotype,drug,conclusion\n"


@dataclass(frozen=True)
class Case:
    label: str
    variants: str
    resolution: str
    #: True when compile -> reverse -> compile must reproduce all three signatures — except on a
    #: `table_says_more` case, where `resolution_signature` is expected to move and the other two
    #: still may not.
    stable: bool
    #: True when `strict` must refuse. The contract: `not stable` implies this.
    strict_refuses: bool
    #: `pharm_variants.csv` rows, for the positional half of the matrix (RM43). Since 0.6 the
    #: injected table is joined onto the positional 0.4 kinds too, so the same authored-shape ×
    #: mishap grid applies to them — and a table-only module (`variants=""`) is the shape that
    #: motivated the item, since it carries no `weights.parquet` for reverse to rebuild from.
    pharm: str = ""
    #: The injected table carries a fact this module never uses, so `resolution_signature` cannot
    #: survive the round trip — and no strict refusal follows, because nothing about the module is
    #: wrong.
    #:
    #: This is a THIRD axis beside authored-shape and mishap, and it was invisible until 0.6 stamped
    #: the signature for table-only modules: the grid had no case where the table says more than the
    #: module consumes. It is **not** a positional phenomenon, which the first entry below pins on a
    #: plain SNP module — `reverse_module` rebuilds the table from the artifact, so a row about a
    #: variant the module does not contain has nowhere to come from, exactly as `rsid_alternates` has
    #: nowhere to come from. Facts the artifact holds survive; facts it never held do not.
    #:
    #: Distinct from `stable=False`, and the distinction is the whole reason for a separate flag: an
    #: unstable case is one where the module's own resolution could not be reproduced, and `strict`
    #: must refuse it. Here the artifact is byte-identical on recompile (pinned separately by
    #: `test_artifact_digest_never_moves`) and only the provenance record of the injected table
    #: differs, so a refusal would be refusing a module for something its own bytes do not say.
    table_says_more: bool = False


# The two alt mappings recorded alongside chromosome 17 for rs2261201 in aggression_anger_snps.
_PRIMARY = _row("rs2261201", "rs2261201", 17, 46277183, "C", '"G,T"')
_ALT = _row("rs2261201", "rs2261201", "HSCHR17_1_CTG5", 509430, "C", '"G,A"', 1)
_ALT += _row("rs2261201", "rs2261201", "HSCHR17_2_CTG5", 979572, "C", '"G,T"', 2)
_CALLS = "rs2261201,,,,,C/G,risk,c\nrs2261201,,,,,G/G,ref,c\n"
_PRIMARY_AND_ALT = Case(
    "rsid only, primary and alt loci", _CALLS, _PRIMARY + _ALT, stable=True, strict_refuses=False
)
_OFF_PRIMARY_ONLY = Case("rsid only, off primary only", _CALLS, _ALT, stable=True, strict_refuses=True)

CASES: list[Case] = [
    # RM674: the longer NUDT15 repeat picks the whole insertion for both siblings,
    # while the deletion must still survive in resolution_loci for reverse.
    Case(
        "one direction for two genotypes at a mirrored multi-ALT site",
        "rs746071566,,,,,A/AGGAGTC,risk,c\nrs746071566,,,,,A/AGGAGTCGGAGTC,risk,c\n",
        _row("rs746071566", "rs746071566", 13, 48037782, "AGGAGTC", "A")
        + _row("rs746071566", "rs746071566", 13, 48037782, "A", '"AGGAGTC,AGGAGTCGGAGTC"', 1),
        stable=True,
        strict_refuses=False,
    ),
    _PRIMARY_AND_ALT,
    _OFF_PRIMARY_ONLY,
    # ── the four authored shapes, cleanly resolved: all stable, all compile in strict ──────────
    Case(
        "rsid-only, 1:1 fill",
        "rs777,,,,,C/G,risk,c\n",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
    ),
    Case(
        "rsid-only, one-to-many expansion (both loci can host the genotype)",
        "rs999,,,,,C/G,risk,c\n",
        _row("rs999", "rs999", 5, 500, "C", "G", 0) + _row("rs999", "rs999", 6, 600, "C", "G", 1),
        stable=True,
        strict_refuses=False,
    ),
    Case(
        "coord+alt authored, rsid resolved",
        ",7,700,C,G,C/G,risk,c\n",
        _row(_KEY_COORD_ALT, "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
    ),
    Case(
        "coord-only authored (no alt), rsid and alt resolved",
        ",7,700,C,,C/G,risk,c\n",
        _row(_KEY_COORD_ONLY, "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
    ),
    Case(
        "pair authored (rsid + coord + alt), table agrees",
        "rs777,7,700,C,G,C/G,risk,c\n",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
    ),
    # ── the indel row (RM31): the table spells one event differently from the genotype ─────────
    # ClinVar drafts `X:634689 CAG>C`, so the author writes `C/CAG`; Ensembl publishes the same 2 bp AG
    # deletion as `X:634690 AGAG>AG`. Both loci reconcile, so the expansion is complete and the whole
    # cycle is a fixed point — where before this pair produced no usable locus at all.
    Case(
        "rsid-only indel, table carries the other published spelling",
        "rs1569493663,,,,,C/CAG,risk,c\n",
        _row("rs1569493663", "rs1569493663", "X", 634690, "AGAG", "AG", 0)
        + _row("rs1569493663", "rs1569493663", "Y", 634690, "AGAG", "AG", 1),
        stable=True,
        strict_refuses=False,
    ),
    # The same deletion written one base further right (the reference reads `C A G A G` from 634689, so
    # `634691 GAG>G` is that AG deletion again) reduces to the event `GA` where the genotype's reduces to
    # `AG`: same size, different content, which is what a repeat-region disagreement looks like and what
    # string algebra cannot settle. So the locus is KEPT — nothing is dropped, nothing is unreproducible,
    # `strict` has no complaint — and the compile says out loud that it did not decide.
    Case(
        "rsid-only indel, spelling the tier cannot reconcile (kept, reported)",
        "rs1569493663,,,,,C/CAG,risk,c\n",
        _row("rs1569493663", "rs1569493663", "X", 634691, "GAG", "G", 0)
        + _row("rs1569493663", "rs1569493663", "Y", 634691, "GAG", "G", 1),
        stable=True,
        strict_refuses=False,
    ),
    # And the decidable negative still drops the locus, so this stays strict-refusing: the event sizes
    # differ (1 bp inserted vs 2 bp deleted), which re-anchoring cannot change. Stable since RM364, the
    # dropped locus riding `resolution_loci`.
    Case(
        "expansion drops a locus whose indel is a different size",
        "rs281864532,,,,,G/GT,risk,c\n",
        _row("rs281864532", "rs281864532", 11, 5226675, "G", "GT", 0)
        + _row("rs281864532", "rs281864532", 11, 5226676, "GTT", "G", 1),
        stable=True,
        strict_refuses=True,
    ),
    # ── stable, but resting on something strict will not build on ─────────────────────────────
    Case(
        "ambiguous: several rsIDs for one allele, deterministic pick recorded",
        ",7,700,C,G,C/G,risk,c\n",
        _row(_KEY_COORD_ALT, "rs777", 7, 700, "C", "G", status="ambiguous", alternates="rs777,rs888"),
        stable=True,
        strict_refuses=True,
    ),
    Case(
        "ambiguous historical merge: Ensembl placed one of the recorded dbSNP targets",
        "rs777,,,,,C/G,risk,c\n",
        'rs777,rs777,7,700,C,G,GRCh38,0,cache,ambiguous,"rs888,rs999",,,,merged,rs888,dbsnp_157\n',
        stable=True,
        strict_refuses=True,
    ),
    # ── refused by strict. Until RM364 the first four below were also UNSTABLE: reverse rebuilt the
    #    table from the weights row's own cells, which hold the author's coordinate or a pruned locus
    #    set wherever the fill left the row alone. `weights.parquet` now carries `resolution_loci`, the
    #    table's own rows under the authored key, so the second lap reads what the first read and says
    #    the same thing again. Only `not_found` still moves: a sentinel with no locus rides no parquet. ──
    Case(
        "expansion drops a locus that cannot host the genotype",
        "rs999,,,,,C/G,risk,c\n",
        _row("rs999", "rs999", 5, 500, "C", "G", 0) + _row("rs999", "rs999", 6, 600, "A", "T", 1),
        stable=True,
        strict_refuses=True,
    ),
    Case(
        "not_found: the table records the rsid as genuinely absent",
        "rs777,,,,,C/G,risk,c\n",
        _row("rs777", "", "", "", "", "", status="not_found"),
        stable=False,
        strict_refuses=True,
    ),
    Case(
        "authored ref contradicts the table",
        "rs777,7,700,A,G,C/G,risk,c\n",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=True,
    ),
    Case(
        "authored coordinate contradicts the table",
        "rs777,7,700,C,G,C/G,risk,c\n",
        _row("rs777", "rs777", 9, 900, "C", "G"),
        stable=True,
        strict_refuses=True,
    ),
    # ── nothing to resolve from ────────────────────────────────────────────────────────────────
    Case(
        "no resolution row at all: the rsid stays unresolved",
        "rs777,,,,,C/G,risk,c\n",
        "",
        stable=True,
        strict_refuses=True,
    ),
    # Stable since RM364: the row stays unresolved, and its two candidates ride `resolution_loci`.
    Case(
        "every candidate locus contradicts the genotype: left unresolved",
        "rs999,,,,,A/T,risk,c\n",
        _row("rs999", "rs999", 5, 500, "C", "G", 0) + _row("rs999", "rs999", 6, 600, "C", "G", 1),
        stable=True,
        strict_refuses=True,
    ),
    # ── the table says more than the module uses: the injected row has nowhere to come back from ──
    # Pinned on the SNP core, where it originates and where it has always been true, rather than only
    # on the positional cases below where 0.6 first made it visible. `strict` accepts this module and
    # `artifact.digest` is reproducible; what cannot be reproduced is a row about a variant this
    # module does not contain, because reverse rebuilds the table from the artifact and the artifact
    # never held it.
    Case(
        "the table carries a row about a variant the module does not have",
        "rs777,,,,,C/G,risk,c\n",
        _row("rs777", "rs777", 7, 700, "C", "G") + _row("rs111", "rs111", 8, 800, "A", "T"),
        stable=True,
        strict_refuses=False,
        table_says_more=True,
    ),
    # ── two spellings of one indel (RM375): the pair is authored at the old snapshot's anchor
    #    (`7:701 G>GG`), the table holds the new one's (`7:700 T>TG`). The compiler cannot tell a
    #    respelling from a contradiction; the enricher's recorded verdict does. Both are fixed points,
    #    since the table's locus rides `resolution_loci` and the verdict with it. ─────────────────
    Case(
        "pair authored at another anchor of its indel, recorded same_event",
        "rs777,7,701,,,G/GG,risk,c\n",
        _row("rs777", "rs777", 7, 700, "T", "TG", event="same_event", judged="7:701"),
        stable=True,
        strict_refuses=False,
    ),
    Case(
        "pair authored at another anchor of its indel, recorded undecided",
        "rs777,7,701,,,G/GG,risk,c\n",
        _row("rs777", "rs777", 7, 700, "T", "TG", event="undecided", judged="7:701"),
        stable=True,
        strict_refuses=True,
    ),
    Case(
        "table-only, half coordinate at another anchor, recorded same_event: chrom completed",
        "",
        _row("rs777", "rs777", 7, 700, "T", "TG", event="same_event", judged=":701"),
        stable=True,
        strict_refuses=False,
        pharm="rs777,,701,,SLCO1B1,G/GG,simvastatin,c\n",
    ),
    # ── the positional 0.4 kinds (RM43). Same grid, no `variants.csv`: the module the item is about
    #    carries no `weights.parquet` at all, so reverse has to rebuild `resolution.csv` from the
    #    positional parquet or the recompile silently loses every coordinate. ────────────────────
    Case(
        "table-only, rsid-authored pharm row, 1:1 fill",
        "",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
        pharm="rs777,,,,SLCO1B1,C/G,simvastatin,c\n",
    ),
    Case(
        "table-only, rsid-authored pharm row, nothing in the table",
        "",
        _row("rs111", "rs111", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
        table_says_more=True,
        pharm="rs777,,,,SLCO1B1,C/G,simvastatin,c\n",
    ),
    Case(
        "table-only, coordinate-authored pharm row, rsid resolved",
        "",
        _row(_KEY_COORD_ONLY, "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
        pharm=",7,700,C,SLCO1B1,C/G,simvastatin,c\n",
    ),
    # The two rows the positional fill leaves alone. `strict` accepts both, so neither may lose a fact:
    # until RM364 reverse rebuilt their table rows from the row's own cells, which held nothing for the
    # first and the AUTHORED coordinate for the second, and `resolution_signature` moved. Every
    # positional parquet now carries `resolution_loci`, the table's answer under the row's key.
    Case(
        "table-only, one-to-many rsid: left unplaced, never picked or expanded",
        "",
        _row("rs999", "rs999", 5, 500, "C", "G", 0) + _row("rs999", "rs999", 6, 600, "C", "G", 1),
        stable=True,
        strict_refuses=False,
        pharm="rs999,,,,SLCO1B1,C/G,simvastatin,c\n",
    ),
    Case(
        "table-only, half coordinate the table contradicts: left exactly as authored",
        "",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
        pharm="rs777,,999,,SLCO1B1,C/G,simvastatin,c\n",
    ),
    Case(
        "pharm row beside the SNP core on one key: weights own the fact",
        "rs777,,,,,C/G,risk,c\n",
        _row("rs777", "rs777", 7, 700, "C", "G"),
        stable=True,
        strict_refuses=False,
        pharm="rs777,,,,SLCO1B1,C/G,simvastatin,c\n",
    ),
]


def _spec(root: Path, case: Case) -> Path:
    spec = root / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML)
    # `variants.csv` is optional (RM2 composition), and `studies.csv` is mandatory iff it is present —
    # so a positional-only case writes neither, which is exactly the module shape RM43 is about.
    if case.variants:
        (spec / "variants.csv").write_text(_VAR_HEADER + case.variants)
        (spec / "studies.csv").write_text("rsid,pmid\nrs777,29165669\nrs999,29165669\n")
    if case.pharm:
        (spec / "pharm_variants.csv").write_text(_PHARM_HEADER + case.pharm)
    (spec / "resolution.csv").write_text(_RES_HEADER + case.resolution)
    return spec


def test_off_primary_only_leaves_the_position_unknown(tmp_path: Path) -> None:
    spec = _spec(tmp_path, _OFF_PRIMARY_ONLY)
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet")
    assert set(weights.select("chrom", "start").rows()) == {(None, None)}
    assert result.warnings_summary["resolution_off_primary"] == 1
    assert not any("not in the resolution table" in w for w in result.warnings)
    strict = validate_spec(spec, strict=True)
    assert not strict.valid
    assert any("no primary GRCh38 placement" in e for e in strict.errors)
    assert not any("incomplete coordinate" in e or "not_found" in e for e in strict.errors)


def test_off_primary_count_is_per_active_row(tmp_path: Path) -> None:
    spec = _spec(tmp_path, _PRIMARY_AND_ALT)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert result.success, result.errors
    assert result.manifest is not None
    assert result.manifest.compilation.expanded_keys == 0
    [message] = [w for w in result.warnings if "off the GRCh38 primary assembly" in w]
    assert f"ignored {len(_ALT.splitlines())} locus row(s)" in message
    assert "resolution_off_primary" not in validate_spec(spec, resolve_with_ensembl=False).warnings_summary
    (spec / "overrides.csv").write_text(
        "table,subject,member,field,operation,value,reason\n"
        "resolution.csv,rs2261201,1,,suppress,,alt mapping\n"
    )
    validation = validate_spec(spec)
    assert validation.valid, validation.errors
    remaining = len(_ALT.splitlines()) - 1
    assert any(f"ignored {remaining} locus row(s)" in w for w in validation.warnings)


def test_positional_only_uses_the_primary_answer(tmp_path: Path) -> None:
    source = Path(__file__).resolve().parents[2] / "reference_examples" / "pgx_slco1b1_simvastatin"
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "pharm_variants.csv").write_bytes((source / "pharm_variants.csv").read_bytes())
    with (source / "resolution.csv").open(newline="") as stream:
        [primary] = csv.DictReader(stream)
    patch = {**primary, "chrom": "HG76_PATCH", "locus_index": "1", "vrs_id": "", "vrs_spec": ""}
    _write_loci(spec, [primary, patch])
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert result.success, result.errors
    rows = pl.read_parquet(tmp_path / "out" / "pharm_variants.parquet")
    assert set(rows.select("chrom", "start").rows()) == {(primary["chrom"], int(primary["start"]))}
    assert result.warnings_summary["resolution_off_primary"] == 1


def test_an_allele_only_an_off_primary_locus_hosts_is_not_membership(tmp_path: Path) -> None:
    """RM707: membership reads the placements the fill reads. The A at rs2261201 is on HSCHR17_1_CTG5 only."""
    case = Case(
        "rsid only, allele on the alt locus only", "rs2261201,,,,,A/C,risk,c\n", _PRIMARY + _ALT, True, True
    )
    spec = _spec(tmp_path, case)
    strict = validate_spec(spec, strict=True)
    assert not strict.valid
    assert any("A/C" in e for e in strict.errors), strict.errors
    hosted = Case(
        "rsid only, allele on the primary locus", "rs2261201,,,,,C/T,risk,c\n", _PRIMARY + _ALT, True, False
    )
    assert validate_spec(_spec(tmp_path / "hosted", hosted), strict=True).valid


def test_usable_loci_and_direct_fill_exclude_only_stale_grch38_placements() -> None:
    primary = ResolutionRow(variant_key="rs2261201", rsid="rs2261201", chrom="chr17", start=46277183)
    # RM400's REST fixture includes a patch and an unplaced scaffold beside the alt locus.
    stale = [
        primary.model_copy(update={"chrom": name})
        for name in ("HSCHR17_1_CTG5", "HG76_PATCH", "chrUn_KI270742v1")
    ]
    other = stale[0].model_copy(update={"genome_build": "GRCh37"})
    rows = [*stale, primary, other]
    assert usable_loci(rows, "GRCh38") == [primary]
    assert usable_loci(rows, "GRCh37") == [other]
    variant = VariantRow(rsid=primary.rsid, genotype="C/G", state="risk", conclusion="ARL17B")
    outcome = resolve_from_table([variant], {primary.variant_key: rows})
    assert [v.chrom for v in outcome.variants] == [primary.chrom]
    assert [w for w in outcome.warnings if f"ignored {len(stale)} locus row(s)" in w]


def _signatures(spec: Path, out: Path):
    result = compile_module(spec, out)
    assert result.success, result.errors
    return (
        result.manifest.artifact.digest,
        content_signature(spec),
        result.manifest.compilation.resolution_signature,
    )


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.label)
def test_resolution_round_trip_contract(case: Case) -> None:
    """`best_effort` always compiles; stability and the strict verdict follow the declared contract."""
    root = Path(tempfile.mkdtemp())
    spec = _spec(root, case)

    before = _signatures(spec, root / "o1")
    reverse_module(root / "o1", root / "rev")
    after = _signatures(root / "rev", root / "o2")

    names = ("artifact.digest", "content_signature", "resolution_signature")
    moved = [n for n, a, b in zip(names, before, after, strict=True) if a != b]
    if case.table_says_more:
        # The EXACT mover set, not "something may move": the exemption is only ever about the
        # injected table's own provenance hash, so a digest or content-signature movement on one of
        # these still fails here rather than hiding behind the flag.
        assert moved == ["resolution_signature"], (
            f"{case.label}: only resolution_signature may move when the table says more than the "
            f"module uses, but {moved} moved"
        )
    elif case.stable:
        assert not moved, f"{case.label}: expected a fixed point, but {moved} moved"
    else:
        assert moved, f"{case.label}: declared unstable but nothing moved — update the contract"

    strict = compile_module(spec, root / "o_strict", strict=True)
    assert strict.success is not case.strict_refuses, (
        f"{case.label}: strict should {'refuse' if case.strict_refuses else 'accept'}; errors={strict.errors}"
    )


def test_the_contract_itself_holds() -> None:
    """The rule this file exists to enforce: instability always implies a strict refusal.

    Asserted over the table rather than per-case so a future entry cannot quietly declare itself
    unstable *and* strict-clean — which is the exact hole that let a non-reproducible artifact compile.
    """
    violations = [c.label for c in CASES if not c.stable and not c.strict_refuses]
    assert not violations, f"unstable but accepted by strict: {violations}"


def test_artifact_digest_never_moves() -> None:
    """The strongest of the three, and it must hold even where the other two legitimately cannot.

    A module that compiles at all must compile to the same bytes twice, whatever the authoring mishap —
    otherwise a published digest could not be re-derived by anyone.
    """
    for case in CASES:
        root = Path(tempfile.mkdtemp())
        spec = _spec(root, case)
        first = _signatures(spec, root / "o1")
        reverse_module(root / "o1", root / "rev")
        second = _signatures(root / "rev", root / "o2")
        assert first[0] == second[0], f"{case.label}: artifact.digest moved"


# The injected table produced offline by the enricher tests' surf1 fixture (S182).
_S182 = Path(__file__).parent / "fixtures" / "s182" / "resolution.csv"
_ONE_VARIANT = "rsid_ambiguous_one_variant"


@pytest.fixture
def surf1(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    with _S182.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "resolution.csv").write_bytes(_S182.read_bytes())
    (spec / "variants.csv").write_text(
        _VAR_HEADER + ",{chrom},{start},{ref},{alts},{ref}/{alts},risk,SURF1\n".format(**row)
    )
    (spec / "studies.csv").write_text("chrom,start,ref,pmid\n{chrom},{start},{ref},29165669\n".format(**row))
    return spec, row


def _write_loci(spec: Path, rows: list[dict[str, str]]) -> None:
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.parametrize("strict", [False, True])
def test_s182_duplicate_labels_warn_once_in_both_commands(
    tmp_path: Path, surf1: tuple[Path, dict[str, str]], strict: bool
) -> None:
    spec, row = surf1
    before = (spec / "resolution.csv").read_bytes()
    candidates = set(row["rsid_alternates"].split(","))
    label = min(candidates, key=lambda rid: int(rid[2:]))
    checked = validate_spec(spec, strict=strict)
    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and result.success, (checked.errors, result.errors)
    for report in (checked, result, result.manifest.compilation):
        assert report.warnings_summary[_ONE_VARIANT] == 1
        assert "rsid_ambiguous" not in report.warnings_summary
        [warning] = [w for w in report.warnings if "dbSNP's unmerged duplicate" in w]
        assert "not an identity fact" in warning
        assert f"label {label}" in warning
        assert set(re.findall(r"\brs\d+\b", warning)) == {label}
    assert (spec / "resolution.csv").read_bytes() == before
    assert set(pl.read_parquet(tmp_path / "out" / "weights.parquet")["rsid"]) == {label}


@pytest.mark.parametrize(
    "case", ["rsid", "authored-pair", "empty", "later-empty", "different", "two-alts", "alt-hole"]
)
def test_s182_other_ambiguities_keep_their_ladder(
    tmp_path: Path, surf1: tuple[Path, dict[str, str]], case: str
) -> None:
    spec, row = surf1
    loci = [row]
    if case in {"rsid", "authored-pair"}:
        coords = "{chrom},{start},{ref},{alts}".format(**row) if case == "authored-pair" else ",,,"
        (spec / "variants.csv").write_text(
            _VAR_HEADER + f"{row['rsid']},{coords},{row['ref']}/{row['alts']},risk,SURF1\n"
        )
        row["variant_key"] = row["rsid"]
    elif case == "empty":
        row["vrs_id"] = ""
    else:
        second_id = derive_vrs_allele_id(row["chrom"], int(row["start"]), row["ref"], "T")
        assert second_id
        if case in {"two-alts", "alt-hole"}:
            row["alts"] += ",T"
            row["vrs_id"] += "," + (second_id if case == "two-alts" else "")
        else:
            loci.append(dict(row, locus_index="1", alts="T", vrs_id=second_id if case == "different" else ""))
    _write_loci(spec, loci)
    for strict in (False, True):
        checked = validate_spec(spec, strict=strict)
        result = compile_module(spec, tmp_path / "out", strict=strict)
        assert checked.valid == result.success == (not strict), (checked.errors, result.errors)
        assert set(checked.errors) == set(result.errors)
        for report in (checked, result):
            assert _ONE_VARIANT not in report.warnings_summary
            if strict:
                assert "rsid_ambiguous" not in report.warnings_summary
                assert any("the resolution table marks this rsid ambiguous" in e for e in report.errors)
            else:
                assert report.warnings_summary["rsid_ambiguous"] == 1


def test_s182_strict_round_trip_keeps_the_digest_and_warning_set(
    tmp_path: Path, surf1: tuple[Path, dict[str, str]]
) -> None:
    spec, row = surf1
    first = compile_module(spec, tmp_path / "first", strict=True)
    assert first.success, first.errors
    reversed_spec = tmp_path / "reversed"
    reverse_module(tmp_path / "first", reversed_spec)
    checked = validate_spec(reversed_spec, strict=True)
    second = compile_module(reversed_spec, tmp_path / "second", strict=True)
    assert checked.valid and second.success, (checked.errors, second.errors)
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    # The acceptance and its finding are properties of the module, so both laps agree on them.
    laps = [first.manifest.compilation, checked, second.manifest.compilation]
    assert len({frozenset(lap.warnings_summary.items()) for lap in laps}) == 1
    assert all(lap.warnings_summary[_ONE_VARIANT] == 1 for lap in laps)
    assert all("rsid_ambiguous" not in lap.warnings_summary for lap in laps)
    # `rsid_alternates` is a statement about dbSNP at a moment and reverse does not carry it
    # (`@rsid-alternates-closed`); both laps point to the original enrichment for the other labels.
    with (reversed_spec / "resolution.csv").open(newline="") as stream:
        [restored] = csv.DictReader(stream)
    assert restored["status"] == "ambiguous"
    assert not restored.get("rsid_alternates")
    label = min(row["rsid_alternates"].split(","), key=lambda rid: int(rid[2:]))
    [lap2] = [w for w in second.warnings if "dbSNP's unmerged duplicate" in w]
    assert f"label {label}" in lap2 and "rsid_alternates" in lap2
    assert first.warnings == second.warnings


def test_s182_aggregates_rows_and_bounds_examples(tmp_path: Path, surf1: tuple[Path, dict[str, str]]) -> None:
    spec, row = surf1
    # Only the row examples have a display limit now. The other labels stay in the injected table.
    ref, alt = row["ref"], row["alts"]
    genotypes = [ref, alt, f"{ref}/{alt}", f"{alt}/{alt}"]
    coords = ",{chrom},{start},{ref},{alts}".format(**row)
    (spec / "variants.csv").write_text(
        _VAR_HEADER + "".join(f"{coords},{gt},risk,SURF1\n" for gt in genotypes)
    )
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.warnings_summary[_ONE_VARIANT] == 1
    [warning] = [w for w in result.warnings if "dbSNP's unmerged duplicate" in w]
    assert f"{len(genotypes)} position-authored row(s)" in warning
    assert "rsid_alternates" in warning
    assert set(re.findall(r"\brs\d+\b", warning)) == {row["rsid"]}
    assert all(f"({gt})" in warning for gt in genotypes[:3])
    assert f"({genotypes[-1]})" not in warning
    assert warning.endswith(f"… and {len(genotypes) - 3} more.")


def test_s182_shared_id_on_two_members_keeps_the_recorded_label(
    tmp_path: Path, surf1: tuple[Path, dict[str, str]]
) -> None:
    spec, row = surf1
    candidates = row["rsid_alternates"].split(",")
    # The earlier enrichment picked the higher number. Both loci still support the same allele.
    recorded, other = sorted(candidates, key=lambda rid: int(rid[2:]), reverse=True)
    _write_loci(
        spec,
        [
            dict(row, rsid=recorded, rsid_alternates=""),
            dict(row, rsid=other, locus_index="1", rsid_alternates=""),
        ],
    )
    checked = validate_spec(spec, strict=True)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert checked.valid and result.success, (checked.errors, result.errors)
    for report in (checked, result):
        assert report.warnings_summary[_ONE_VARIANT] == 1
        [warning] = [w for w in report.warnings if "dbSNP's unmerged duplicate" in w]
        assert f"label {recorded}" in warning
        assert set(re.findall(r"\brs\d+\b", warning)) == {recorded}
    assert set(pl.read_parquet(tmp_path / "out" / "weights.parquet")["rsid"]) == {recorded}


@pytest.mark.parametrize("position_authored", [False, True])
def test_ambiguous_warning_is_a_property_of_the_module(
    tmp_path: Path, surf1: tuple[Path, dict[str, str]], position_authored: bool
) -> None:
    spec, row = surf1
    if not position_authored:
        (spec / "variants.csv").write_text(_VAR_HEADER + "{rsid},,,,,{ref}/{alts},risk,SURF1\n".format(**row))
        row["variant_key"] = row["rsid"]
        _write_loci(spec, [row])
        strict = compile_module(spec, tmp_path / "strict", strict=True)
        assert any(f"(candidates: {row['rsid_alternates']})" in error for error in strict.errors)
    first = compile_module(spec, tmp_path / "first")
    assert first.success, first.errors
    second = compile_module(reverse_module(tmp_path / "first", tmp_path / "reverse"), tmp_path / "second")
    assert second.success, second.errors
    assert first.warnings == second.warnings
    others = set(row["rsid_alternates"].split(",")) - {row["rsid"]}
    assert not any(other in warning for other in others for warning in first.warnings)
    row["rsid_alternates"] = ""
    _write_loci(spec, [row])
    assert compile_module(spec, tmp_path / "empty").warnings == first.warnings


def test_coordinate_claim_at_a_narrowed_mirror_with_a_second_position(tmp_path: Path) -> None:
    # The shared genotype would expand onto the authored insertion and collide.
    # Its sibling picks that direction, but the coordinate still gets the first site.
    rsid = "rs746071566"
    start = 48037782
    short, long = "AGGAGTC", "AGGAGTCGGAGTC"
    alts = f'"{short},{long}"'
    case = Case(
        "coordinate at a chosen mirror",
        f"{rsid},,,,,A/{short},risk,shared\n{rsid},,,,,{long}/{long},risk,long\n"
        f",13,{start},A,{alts},A/{short},risk,coordinate\n",
        _row(rsid, rsid, 13, start, short, "A")
        + _row(rsid, rsid, 13, start, "A", alts, 1)
        + _row(rsid, rsid, 13, start + 5000, "A", alts, 2),
        stable=True,
        strict_refuses=False,
    )
    spec = _spec(tmp_path, case)
    result = compile_module(spec, tmp_path / "first", strict=True)
    assert result.success and result.manifest, result.errors
    weights = pl.read_parquet(tmp_path / "first" / "weights.parquet")
    assert sorted(weights.select("start", "ref").rows()) == [
        (pos, "A") for pos in (start, start, start + 5000, start + 5000)
    ]
    assert any("which picks that event" in w for w in result.warnings)
    rev = reverse_module(tmp_path / "first", tmp_path / "rev")
    second = compile_module(rev, tmp_path / "second", strict=True)
    assert second.success and second.manifest, second.errors
    assert result.manifest.artifact.digest == second.manifest.artifact.digest
    assert content_signature(rev) == content_signature(spec)


def test_mirror_direction_requires_one_reference() -> None:
    rsid = "rs746071566"
    short, long = "AGGAGTC", "AGGAGTCGGAGTC"

    def locus(ref: str, alts: str) -> ResolutionRow:
        return ResolutionRow(
            variant_key=rsid,
            rsid=rsid,
            chrom="13",
            start=48037782,
            ref=ref,
            alts=alts,
            genome_build="GRCh38",
            source="manual",
            status="resolved",
        )

    calls = [VariantRow(rsid=rsid, genotype=f"{a}/{a}", state="risk", conclusion="c") for a in ("A", long)]
    # The two insertion refs must never pool their alleles to tie the deletion.
    loci = [locus("A", short), locus(short, long), locus(long, f"A,{short}")]
    outcome = resolve_from_table(calls, {rsid: loci})
    assert [(v.ref, v.genotype) for v in outcome.variants] == [(long, v.genotype) for v in calls]
    # With both directions incomplete the witness-free expansion stands.
    loci[-1] = locus(short, "A")
    outcome = resolve_from_table(calls, {rsid: loci})
    assert {(v.ref, v.alts, v.genotype) for v in outcome.variants} == {
        (lo.ref, lo.alts, call.genotype) for lo in loci for call in calls
    }


def test_observed_alleles_choose_a_direction_at_their_own_site() -> None:
    rsid = "rs746071566"
    short, long = "AGGAGTC", "AGGAGTCGGAGTC"
    site = ("13", 48037782)
    loci: list[LocusSpelling] = [
        (*site, short, "A"),
        (*site, "A", short),
        (*site, "A", long),
        ("13", site[1] + 5000, short, "A"),
    ]
    claims = [
        (rsid, "13", site[1] + 5000, "C/C"),
        (rsid, None, None, None),
        (rsid, None, None, "*"),
        (rsid, None, None, "<DEL:6>"),
        (rsid, None, None, f"A/{short}"),
    ]
    assert mirror_exclusions({rsid: loci}, claims=claims) == {}
    # Two ALT records with one ref may supply the answer together. The
    # second position is not a mirror and must not lose its deletion.
    assert mirror_exclusions(
        {rsid: loci}, claims=[*claims, (rsid.upper(), None, None, f"*|{long.lower()}")]
    ) == {rsid: {0}}


def test_mirror_tie_keeps_both_directions_and_the_witness_finding() -> None:
    rsid = "rs746071566"
    repeat = "AGGAGTC"
    call = VariantRow(rsid=rsid, genotype=f"A/{repeat}", state="risk", conclusion="shared")
    rows = [
        ResolutionRow(
            variant_key=rsid,
            rsid=rsid,
            chrom="13",
            start=48037782,
            ref=ref,
            alts=alt,
            locus_index=i,
            placement_witness="clinvar",
            placement_verdict="same_event",
        )
        for i, (ref, alt) in enumerate(((repeat, "A"), ("A", repeat)))
    ]
    outcome = resolve_from_table([call], {rsid: rows})
    assert {(v.ref, v.alts) for v in outcome.variants} == {(r.ref, r.alts) for r in rows}
    assert "rsid_genotype_reads_as_two_events" in {getattr(w, "code", None) for w in outcome.warnings}


def test_single_remaining_candidate_still_has_to_host() -> None:
    rsid = "rs746071566"
    call = VariantRow(rsid=rsid, genotype="A/AGGAGTCGGAGTC", state="risk", conclusion="long")
    lone = ResolutionRow(variant_key=rsid, rsid=rsid, chrom="13", start=48037782, ref="AGGAGTC", alts="A")
    outcome = resolve_from_table([call], {rsid: [lone]})
    assert outcome.variants[0].start is None


@pytest.mark.parametrize("ref,alts", [("AGGAGTC", "A"), ("C", None), ("A", "T")])
def test_a_ref_must_name_the_winning_direction(ref: str, alts: str | None) -> None:
    rsid, pos = "rs746071566", 48037782
    short, long = "AGGAGTC", "AGGAGTCGGAGTC"
    loci: list[LocusSpelling] = [("13", pos, short, "A"), ("13", pos, "A", f"{short},{long}")]
    vote = (rsid, None, None, long, None, None)
    for start in (None, pos):
        assert mirror_exclusions({rsid: loci}, claims=[vote, (rsid, None, start, "A", ref, alts)]) == {}
    assert mirror_exclusions({rsid: loci}, claims=[vote, (rsid, None, pos, "A", "A", long)]) == {rsid: {0}}


def test_start_without_ref_only_votes_at_its_place() -> None:
    rsid, pos = "rs746071566", 48037782
    short, long = "AGGAGTC", "AGGAGTCGGAGTC"
    loci: list[LocusSpelling] = [
        ("13", start, ref, alt) for start in (pos, pos + 1) for ref, alt in ((short, "A"), ("A", long))
    ]
    assert mirror_exclusions({rsid: loci}, claims=[(rsid, None, pos, long)]) == {rsid: {0}}


def test_exclusion_cannot_fill_a_call_split_between_two_non_hosts(tmp_path: Path) -> None:
    rsid = "rs746071566"
    call = VariantRow(rsid=rsid, genotype="AG/AGGG", state="risk", conclusion="two ALTs")
    rows = [
        ResolutionRow(variant_key=rsid, rsid=rsid, chrom="13", start=1000, ref=ref, alts=alt, locus_index=i)
        for i, (ref, alt) in enumerate((("A", "AG"), ("A", "AGGG"), ("AGGG", "A")))
    ]
    outcome = resolve_from_table([call], {rsid: rows})
    assert [(row.start, row.ref) for row in outcome.variants] == [(None, None)]
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text(_VAR_HEADER + f"{rsid},,,,,{call.genotype},risk,two ALTs\n")
    (spec / "studies.csv").write_text(f"rsid,pmid\n{rsid},30447069\n")
    (spec / "resolution.csv").write_text(
        _RES_HEADER
        + "".join(_row(rsid, rsid, 13, 1000, row.ref or "", row.alts or "", i) for i, row in enumerate(rows))
    )
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert not result.success
    assert any("rejected every locus for the genotype" in error for error in result.errors)
