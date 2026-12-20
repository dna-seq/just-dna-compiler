"""What a compile does with a symbolic/structural allele it cannot apply (0.6, RM5).

The grammar half is `schema/tests/test_symbolic_alleles.py`. This is the other half: a module is a
declarative rulebook, so a rule nothing can apply is worse than an absent one, and the compiler is
where that judgement lives — the schema deliberately loads a lengthless `<DEL>`, because rejecting it
at load would be fatal in both modes and the decided behaviour is warn-and-drop under `best_effort`.

**Discarding an authored row is new behaviour in this codebase**, so the tests below are built to
watch it happen on real files through the real `compile_module`/`validate_spec` paths rather than to
assert that it would: the parquet is read back and counted, and the round trip is run to a fixed
point. Every variant is a real ClinVar GRCh38 record (large MSH2 and GLI2 deletions, with their
published rsIDs, coordinates and deleted lengths); a fabricated coordinate would make the drop
behaviour look tested while testing nothing about the data it is for.
"""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec

_SPEC_YAML = (
    "schema_version: '1.0'\n"
    "module:\n"
    "  name: rm5\n"
    "  title: RM5\n"
    "  description: symbolic alleles\n"
    "  report_title: RM5\n"
    "genome_build: GRCh38\n"
)

_RSIDS = ("rs1667266283", "rs2104016493", "rs2469808710")

_VARIANTS_HEADER = "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene,effect_allele\n"

#: Real ClinVar GRCh38 records. `rs1667266283` is a 926 bp MSH2 deletion (chr2:47475521, Pathogenic);
#: `rs2104016493` a 913 bp MSH2 deletion (chr2:47410090); `rs2469808710` a 967 bp GLI2 deletion
#: (chr2:120926480). Read out of the ClinVar VCF, not invented.
_USABLE = "rs1667266283,2,47475521,G,<DEL:926>,<DEL:926>/G,risk,a 926 bp MSH2 deletion,MSH2,<DEL:926>\n"
_NO_LENGTH = "rs2104016493,2,47410090,T,<DEL>,<DEL>/T,risk,a deletion with no stated length,MSH2,\n"
_SPELLED = "rs2469808710,2,120926480,A,AT,A/AT,neutral,an ordinary spelled insertion,GLI2,\n"


def _spec(directory: Path, variant_rows: str, **extra: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "module_spec.yaml").write_text(_SPEC_YAML)
    (directory / "variants.csv").write_text(_VARIANTS_HEADER + variant_rows)
    # Grounding is mandatory whenever `variants.csv` is present, and `pmid` must denote a real
    # PubMed record. `16199547` is a real PMID already cited by `reference_examples/
    # hfe_hemochromatosis`; it is here to satisfy that requirement, not as a claim that the paper is
    # about these deletions — nothing in this file tests citation content, and inventing a plausible
    # 8-digit number to look authoritative is exactly the failure mode `CitationHint` exists for.
    (directory / "studies.csv").write_text("rsid,pmid\n" + "".join(f"{rsid},16199547\n" for rsid in _RSIDS))
    for name, content in extra.items():
        (directory / name.replace("__", ".")).write_text(content)
    return directory


def _weights_rsids(out: Path) -> list[str]:
    return pl.read_parquet(out / "weights.parquet")["rsid"].to_list()


# ── the decided ladder: drop under best_effort, refuse under strict ──────────────────────────────


def test_best_effort_drops_the_lengthless_row_and_keeps_the_rest(tmp_path: Path) -> None:
    """The row is gone from the artifact, not merely flagged — counted off the parquet."""
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH + _SPELLED)
    result = compile_module(spec, tmp_path / "out")

    assert result.success, result.errors
    assert _weights_rsids(tmp_path / "out") == ["rs1667266283", "rs2469808710"]
    assert "rs2104016493" not in _weights_rsids(tmp_path / "out")


def test_the_manifest_counts_what_survived_not_what_was_authored(tmp_path: Path) -> None:
    """`variant_count` came from `validate_spec`, which runs *before* the drop, while `weights_rows`
    counts the parquet — so a published manifest claimed a variant the artifact did not contain.

    Exactly the RM44 class: a manifest number a catalog keys on and cannot check for itself. Asserted
    as a relationship against the parquet rather than as a literal, so it stays true as the fixture
    changes.
    """
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH + _SPELLED)
    result = compile_module(spec, tmp_path / "out")
    stats = result.manifest.stats

    assert result.success, result.errors
    assert stats.variant_count == len(_weights_rsids(tmp_path / "out")) == stats.weights_rows
    # The genes facet is re-derived too, not just the count.
    assert stats.genes == sorted({"MSH2", "GLI2"})


def test_the_warning_says_the_row_was_dropped(tmp_path: Path) -> None:
    """`reverse` cannot re-emit what is not in the parquet, so a warning that merely *flagged* the row
    would leave an author believing their module still carries it."""
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH)
    result = compile_module(spec, tmp_path / "out")

    dropped = [w for w in result.warnings if "DROPPED" in w]
    assert len(dropped) == 1, result.warnings
    assert "no usable length" in dropped[0]
    # It names the row by its **identity**, not by a position in the file. A bare "row 2" would be a
    # third coordinate convention beside `load_csv_rows`' header-inclusive line number and
    # `hints.Finding.row`'s 0-based index — and it is computed over the rows that survived model
    # validation, so any earlier load error shifts it silently.
    assert "rs2104016493" in dropped[0]
    assert "row 2" not in dropped[0]
    # And it reaches the manifest, which is the only thing a catalog reindexing a published module has.
    assert dropped[0] in result.manifest.compilation.warnings


def test_strict_refuses_and_writes_nothing(tmp_path: Path) -> None:
    """`strict` means a reproducible artifact; an artifact silently smaller than its spec is not one."""
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH)
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)

    assert not result.success
    assert any("no usable length" in e for e in result.errors)
    assert not out.exists(), "a strict refusal must happen before the output directory is made"


def test_a_module_of_nothing_but_unusable_rows_refuses_in_both_modes(tmp_path: Path) -> None:
    """The drop lets a module lose one unusable rule and still say the rest; a table that loses every
    row says nothing, silently. Refused in both modes.

    **And `validate` predicts it.** The first cut refused inside the drop, which only `compile_module`
    performs, so a module whose sole row was a lengthless `<DEL>` validated green in `best_effort` and
    then failed to compile in the *same* mode — the green-pre-flight-then-refusal sequence the standing
    parity rule exists to prevent. Note the justification that had to go with it: "`validate_spec`
    already refuses a present-but-empty table" is true of the table kinds and **false of
    `variants.csv`**, which validates and compiles header-only (asserted below, so the correction
    cannot quietly revert).
    """
    spec = _spec(tmp_path / "spec", _NO_LENGTH)

    for strict in (False, True):
        compiled = compile_module(spec, tmp_path / f"out_{strict}", strict=strict)
        assert not compiled.success, strict
    assert any("every row would be dropped" in e for e in compile_module(spec, tmp_path / "out_again").errors)
    # The pre-flight reaches the same verdict, in the same mode.
    assert not validate_spec(spec).valid
    assert any("every row would be dropped" in e for e in validate_spec(spec).errors)


def test_a_header_only_variants_csv_is_legal_which_is_why_the_refusal_needs_its_own_reason(
    tmp_path: Path,
) -> None:
    """The measurement the repair above rests on, pinned so it cannot rot into a false justification.

    A `variants.csv` with a header and no rows both validates and compiles — the "present but has no
    rows" refusal lives in the `_TABLE_KINDS` loop and never covered the SNP core. So a drop that
    empties `variants.csv` is not refused because the compiler already refuses that state; it is
    refused because the artifact would annotate nothing while saying so only in a warning.
    """
    spec = tmp_path / "empty"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_SPEC_YAML)
    (spec / "variants.csv").write_text(_VARIANTS_HEADER)
    (spec / "studies.csv").write_text("rsid,pmid\nrs1667266283,16199547\n")

    assert validate_spec(spec).valid
    assert compile_module(spec, tmp_path / "out").success


# ── validate must say what compile will do ───────────────────────────────────────────────────────


def test_validate_reports_the_same_finding_at_the_same_severity(tmp_path: Path) -> None:
    """The standing rule: pure computation over authored bytes with no `output_dir` belongs to the
    pre-flight too, or a green `validate` is followed by a refusal the author did not cause. Pinned on
    the *message*, because that identity is also what lets `compile_module` de-duplicate."""
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH)

    lenient = validate_spec(spec)
    strict = validate_spec(spec, strict=True)
    compiled = compile_module(spec, tmp_path / "out")

    finding = next(w for w in lenient.warnings if "DROPPED" in w)
    assert lenient.valid and finding in compiled.warnings
    assert not strict.valid and finding in strict.errors
    assert not any("DROPPED" in w for w in strict.warnings)


def test_the_finding_is_printed_once_not_twice(tmp_path: Path) -> None:
    """`compile_module` runs `validate_spec` in `best_effort` whatever its own mode, so a check living
    in both places emits its sentence twice unless the compile side de-duplicates on the message."""
    spec = _spec(tmp_path / "spec", _USABLE + _NO_LENGTH)
    result = compile_module(spec, tmp_path / "out")

    assert len([w for w in result.warnings if "DROPPED" in w]) == 1


# ── the three reason classes, kept apart ─────────────────────────────────────────────────────────


def test_each_reason_gets_its_own_line_with_its_own_consequence(tmp_path: Path) -> None:
    """Grouped by *reason*, never by row — two reasons under one message is the other half of the
    aggregation mistake this codebase has unwound four times in one provider."""
    spec = _spec(
        tmp_path / "spec",
        _USABLE
        + _NO_LENGTH
        + "rs100,2,47410090,<DEL:913>,T,T/T,risk,a symbolic reference allele,MSH2,\n"
        + 'rs101,2,120926480,A,"<*>,<FOO>",A/A,neutral,undeclared names,GLI2,\n',
    )
    result = validate_spec(spec)

    reasons = {
        "no_length": "no usable length",
        "reference_allele": "reference-allele column",
        "unknown_type": "angle-bracketed but not one this format holds",
    }
    for label, fragment in reasons.items():
        matched = [w for w in result.warnings if fragment in w]
        assert len(matched) == 1, (label, result.warnings)
    # Each line names only the alleles its own reason is about.
    unknown = next(w for w in result.warnings if reasons["unknown_type"] in w)
    assert "<*>" in unknown and "<DEL:913>" not in unknown
    reference = next(w for w in result.warnings if reasons["reference_allele"] in w)
    assert "<DEL:913>" in reference and "<*>" not in reference and "<FOO>" not in reference


def test_the_lengthless_reason_does_not_name_a_type_the_author_did_not_write(
    tmp_path: Path,
) -> None:
    """The explanation and the example clause beside it must be about the same allele (D3-1).

    `<DUP:TANDEM>` is a real CYP2D6 spelling — a subtype below the closed five, carrying no length —
    and it is correctly refused. The reason text used to open *"A <DEL> that does not say how long it
    is"*, so the sentence explaining the refusal named a type the author never wrote while the clause
    beside it quoted the real cell. `<DEL:1500>` still appears, as the *spelling to use*, which is
    what an author needs; what may not appear is a bare `<DEL>` standing in for what this row is.
    """
    spec = _spec(
        tmp_path / "spec",
        _USABLE
        + ",22,42126400,N,<DUP:TANDEM>,<DUP:TANDEM>,risk,"
        + "a tandem CYP2D6 duplication with no stated length,CYP2D6,\n",
    )
    result = validate_spec(spec)

    finding = next(w for w in result.warnings if "no usable length" in w)
    assert "<DUP:TANDEM>" in finding, finding
    assert "<DEL>" not in finding, finding
    assert "<DEL:1500>" in finding, "the remedy still shows the spelling to use"


def test_the_unspecified_allele_is_named_rather_than_generically_refused(tmp_path: Path) -> None:
    """`<*>` is a real token an author consuming a gVCF will paste, and it is an *observability*
    claim rather than a structural one. A diagnosis beats the generic rejection."""
    spec = _spec(tmp_path / "spec", _USABLE + "rs2104016493,2,47410090,T,<*>,T/T,risk,x,MSH2,\n")
    result = validate_spec(spec)

    finding = next(w for w in result.warnings if "<*>" in w)
    assert "observed" in finding


# ── a composite row cannot be dropped, so it refuses instead ─────────────────────────────────────


def test_a_haplotype_definition_refuses_rather_than_losing_a_defining_variant(
    tmp_path: Path,
) -> None:
    """Dropping it would leave the module naming `*5` while describing something else — not a smaller
    module but a quietly different one, which is the one outcome worse than refusing."""
    spec = _spec(
        tmp_path / "spec",
        _USABLE,
        haplotypes__csv=(
            "haplotype_name,rsid,chrom,start,ref,allele,gene\n"
            "*5,rs1667266283,2,47475521,G,<DEL>,MSH2\n"
            "*1,rs2104016493,2,47410090,T,T,MSH2\n"
        ),
    )
    for strict in (False, True):
        result = compile_module(spec, tmp_path / f"out_{strict}", strict=strict)
        assert not result.success, strict
        assert any("fatal in both modes" in e for e in result.errors), strict


# ── a score's term is kept and warned about until 1.0 (RM576) ─────────────────────────────────────

_HIRISPLEX = Path(__file__).resolve().parents[2] / "reference_examples" / "hirisplex"
_KEPT = "from 1.0 it is a compile refusal"


def _hirisplex(directory: Path, **edit: str) -> Path:
    """The reference example with its first locus term rewritten; everything else is as published."""
    shutil.copytree(_HIRISPLEX, directory)
    table = directory / "model_terms.csv"
    with table.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    next(row for row in rows if row["rsid"]).update(edit)
    with table.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return directory


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize(
    ("edit", "reason"),
    [
        ({"ref": "A", "alts": "<DEL>", "effect_allele": "<DEL>"}, "no usable length"),
        ({"ref": "A", "alts": "C,<FOO>", "effect_allele": "A"}, "not one this format holds"),
        ({"ref": "<DEL:5>", "alts": "A", "effect_allele": "A"}, "reference-allele column"),
    ],
    ids=["no_length", "unknown_type", "reference_allele"],
)
def test_a_score_term_with_an_unusable_allele_is_kept_and_named_in_both_modes(
    tmp_path: Path, edit: dict[str, str], reason: str, strict: bool
) -> None:
    """0.12.0 accepts every one of these, so none may be refused before 1.0 (P3), and none may be
    dropped at all: a score without one of its terms is another score."""
    spec = _hirisplex(tmp_path / "spec", **edit)
    untouched = compile_module(_HIRISPLEX, tmp_path / "untouched", strict=strict)
    checked = validate_spec(spec, strict=strict)
    result = compile_module(spec, tmp_path / "out", strict=strict)

    assert checked.valid, checked.errors
    assert result.success, result.errors
    for warnings in (checked.warnings, result.warnings):
        [finding] = [w for w in warnings if _KEPT in w]
        assert finding.startswith("model_terms.csv: 1 row(s) carry")
        assert reason in finding
        assert "rs12913832" in finding
        assert "DROPPED" not in finding
        assert "fatal in both modes" not in finding
    assert result.manifest.compilation.warnings_summary["symbolic_allele_unusable"] == 1

    terms = pl.read_parquet(tmp_path / "out" / "model_terms.parquet")
    assert terms.height == pl.read_parquet(tmp_path / "untouched" / "model_terms.parquet").height
    assert edit["effect_allele"] in terms["effect_allele"].to_list()
    assert untouched.success and not [w for w in untouched.warnings if _KEPT in w]


def test_a_score_term_whose_allele_states_its_length_says_nothing(tmp_path: Path) -> None:
    spec = _hirisplex(tmp_path / "spec", ref="A", alts="<DEL:1500>", effect_allele="<DEL:1500>")
    assert not [w for w in validate_spec(spec).warnings if "symbolic allele" in w]


def test_a_kept_term_is_said_again_after_a_reverse(tmp_path: Path) -> None:
    """The row survives the round trip, so the finding does too, word for word."""
    spec = _hirisplex(tmp_path / "spec", ref="A", alts="<DEL>", effect_allele="<DEL>")
    first = compile_module(spec, tmp_path / "out", strict=True)
    reverse_module(tmp_path / "out", tmp_path / "back")
    second = compile_module(tmp_path / "back", tmp_path / "again", strict=True)
    assert second.success, second.errors
    said = [[w for w in lap.warnings if _KEPT in w] for lap in (first, second)]
    assert len(said[0]) == 1
    assert said[0] == said[1]


def test_a_kept_term_does_not_soften_the_tables_that_refuse_or_drop(tmp_path: Path) -> None:
    """Three tables, three consequences, in one module: each line states its own table's."""
    spec = _hirisplex(tmp_path / "spec", ref="A", alts="<DEL>", effect_allele="<DEL>")
    (spec / "variants.csv").write_text(_VARIANTS_HEADER + _USABLE + _NO_LENGTH)
    (spec / "studies.csv").write_text("rsid,pmid\nrs1667266283,16199547\nrs2104016493,16199547\n")
    lenient = compile_module(spec, tmp_path / "out")
    assert lenient.success, lenient.errors
    assert sorted(w.split(":")[0] for w in lenient.warnings if "row(s) carry a symbolic" in w) == [
        "model_terms.csv",
        "variants.csv",
    ]
    strict = validate_spec(spec, strict=True)
    assert [e.split(":")[0] for e in strict.errors if "row(s) carry a symbolic" in e] == ["variants.csv"]
    assert [w.split(":")[0] for w in strict.warnings if "row(s) carry a symbolic" in w] == ["model_terms.csv"]


# ── determinism and the round trip ───────────────────────────────────────────────────────────────


def test_the_findings_are_byte_stable_across_runs(tmp_path: Path) -> None:
    """They reach `manifest.compilation.warnings`, so their order is artifact-visible: an ordering
    derived from set/dict iteration would move a published manifest between two identical compiles."""
    rows = (
        "".join(f"rs{100 + i},2,{47475521 + i},G,<DEL>,<DEL>/G,risk,row {i},MSH2,\n" for i in range(8))
        + _USABLE
    )
    spec = _spec(tmp_path / "spec", rows)

    first = validate_spec(spec).warnings
    second = validate_spec(spec).warnings
    assert first == second
    # Aggregated: eight offending rows, one line, and the count is of ROWS rather than of findings —
    # each of these carries the same unusable allele in two columns.
    dropped = [w for w in first if "DROPPED" in w]
    assert len(dropped) == 1 and "8 row(s)" in dropped[0]
    assert "(+" in dropped[0], "a long list must be elided rather than printed in full"


def test_a_kept_symbolic_allele_survives_compile_reverse_compile(tmp_path: Path) -> None:
    """Principle 7 on the new alphabet. The dropped row is deliberately absent from this spec: the
    fixed point is claimed for the module the artifact actually describes, and a discarded row is by
    construction not part of it."""
    spec = _spec(
        tmp_path / "spec",
        _USABLE + "rs2469808710,2,120926480,A,<CNV:TR:967>,<CNV:TR:967>/A,neutral,tr,GLI2,\n",
    )
    first = compile_module(spec, tmp_path / "out1")
    assert first.success, first.errors

    reverse_module(tmp_path / "out1", tmp_path / "spec2")
    second = compile_module(tmp_path / "spec2", tmp_path / "out2")
    assert second.success, second.errors

    reverse_module(tmp_path / "out2", tmp_path / "spec3")
    third = compile_module(tmp_path / "spec3", tmp_path / "out3")
    assert third.success, third.errors

    # The alleles came back verbatim, in both the locus and the genotype…
    rebuilt = (tmp_path / "spec2" / "variants.csv").read_text()
    assert "<DEL:926>/G" in rebuilt and "<CNV:TR:967>" in rebuilt
    # …and the cycle is a fixed point on all three identities.
    assert second.manifest.artifact.digest == third.manifest.artifact.digest
    assert second.manifest.content_signature == third.manifest.content_signature
    assert second.manifest.compilation.resolution_signature == third.manifest.compilation.resolution_signature


def test_a_symbolic_allele_is_keyed_by_coordinate_not_by_a_minted_identity(
    tmp_path: Path,
) -> None:
    """Forced, not chosen: a VRS allele id is a digest of a *sequence*, and a symbolic allele states
    that the sequence is not known. So it falls through to the coordinate key, exactly as an indel
    already does — no content-addressed identity is minted for something with no content."""
    spec = _spec(tmp_path / "spec", _USABLE)
    result = compile_module(spec, tmp_path / "out")

    keys = pl.read_parquet(tmp_path / "out" / "weights.parquet")["variant_key"].to_list()
    assert result.success and keys == ["rs1667266283"]  # the rsID wins, as always


@pytest.mark.parametrize("spelled", ["<DEL:926>", "<CNV:TR:967>", "<DUP:TANDEM:12>"])
def test_a_symbolic_allele_never_makes_the_module_uncompilable_by_itself(
    tmp_path: Path, spelled: str
) -> None:
    """The widening is the point of the item: each of these must compile under `--strict`, which is
    the mode the authoring workflow tells every author to finish on."""
    spec = _spec(
        tmp_path / f"spec_{spelled.count(':')}_{len(spelled)}",
        f"rs1667266283,2,47475521,G,{spelled},{spelled}/G,risk,c,MSH2,\n",
    )
    result = compile_module(spec, tmp_path / f"out_{len(spelled)}", strict=True)
    assert result.success, result.errors
