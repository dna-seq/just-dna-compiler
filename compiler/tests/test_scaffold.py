"""Scaffolding — de-novo module creation that never touches what already exists (0.5).

Companion to `test_draft.py`, which pins the *append* half. What is pinned here is the refusal
granularity (per file, never per run), the companion-kind rule against the compiler's real
requirement, and the property that ties the whole authoring surface together: a scaffolded module
does not validate until its stubs are replaced, and once replaced it is a compile → reverse →
recompile fixed point.
"""

import csv
import io
import shutil
from itertools import combinations
from pathlib import Path

import pytest
from just_dna_compiler.compiler import (
    OVERRIDES_CSV,
    compile_module,
    reverse_module,
    validate_spec,
)
from just_dna_compiler.draft import DRAFTABLE, DraftError, model_for, stub_template
from just_dna_compiler.scaffold import (
    _RECOGNIZED_TABLES,
    COMPANION_KINDS,
    MODULE_SPEC,
    companions_for,
    module_spec_template,
    scaffold_module,
)
from just_dna_format.base import field_vocabularies
from just_dna_format.layout import SOURCES_CSV, resolve_sidecar
from just_dna_format.spec import ModuleSpecConfig
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER

_FILL = {
    "rsid": "rs1801133",
    "genotype": "A/G",
    "state": "risk",
    "conclusion": "MTHFR C677T",
    "pmid": "12345678",
    "gene": "HTT",
    "repeat_unit": "CAG",
    "haplotype_name": "*4",
    "haplotype_a": "*1",
    "haplotype_b": "*4",
    "pgs_id": "PGS000135",
    "drug": "warfarin",
    "tissue": "blood",
    "reference_sequence": "NC_012920.1",
}
_FILL_BY_KIND = {
    "model_terms.csv": {"effect_allele": "A"},
    "allele_function.csv": {"allele": "*4"},
    "haplotypes.csv": {"allele": "A"},
    # Plain bases, at least two (RM669).
    "haplotype_open_positions.csv": {"allowed": "A,G"},
    # A member is grammar, not a free string: one locus member is the smallest legal cell.
    "meta.csv": {"members": "variants[variant_key=rs1]"},
    # A structural allele with its length; the stub's other cell, `contained_counts`, takes "1" (true).
    "heritability.csv": {"status": "unknown"},
    "condition_facts.csv": {"status": "unknown", "kind": "prevalence"},
    "sv_extents.csv": {"allele": "<DEL:926>"},
    "ancestry_markers.csv": {"ref": "AC", "alt": "A"},
    "ancestry_loadings.csv": {"ref": "AC", "alt": "A"},
    "ancestry_people.csv": {"person_id": "MadeUp"},  # Invented reference person.
}


def _fill_csv(path: Path, **cells: str) -> None:
    """A closed-vocabulary column takes a member read off the field's own marker; everything else
    falls back to `"1"`, which is valid for a number or a free string and for nothing else. Derived
    rather than listed, so a new vocabulary column needs no edit here (S21 arrived as `layer: '1'`)."""
    rows = list(csv.DictReader(io.StringIO(path.read_text())))
    fieldnames = list(rows[0])
    from_vocabulary = {
        column: marker["options"][0]
        for column, marker in field_vocabularies(model_for(path.name)).items()
        if marker["closed"] and marker["options"]
    }
    values = {**from_vocabulary, **_FILL, **_FILL_BY_KIND.get(path.name, {})}
    for row in rows:
        for column, cell in row.items():
            if cell == TEMPLATE_PLACEHOLDER:
                row[column] = values.get(column, "1")
        row.update(cells)
        if row.get("unresolved") == "false" and not row.get("measure_min"):
            row["measure_min"] = "1"
        if path.name == "meta.csv" and path.with_name("model_terms.csv").exists():
            row.update(members="model_terms[model=1]", link="identity")
        if path.name == "score_references.csv":
            row.update(statistic="quantile", level="0.5")
        if path.name == OVERRIDES_CSV:
            # An overlay row is valid only as a WHOLE: `field` must be a column of whatever table
            # `table` names, and whether `member` is required depends on that same table's key.
            # Neither is derivable from a per-column fill, so one coherent row is stated instead —
            # the same shape as the resolved-bin fixup above, and for the same reason.
            row.update({"table": "literature.csv", "operation": "update", "field": "doi"})
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buf.getvalue())


def _fill_module(spec_dir: Path) -> None:
    (spec_dir / MODULE_SPEC).write_text(
        (spec_dir / MODULE_SPEC).read_text().replace(TEMPLATE_PLACEHOLDER, "demo text")
    )
    for path in sorted(spec_dir.glob("*.csv")):
        _fill_csv(path)


def test_a_scaffolded_module_does_not_validate_until_the_stubs_are_replaced(tmp_path: Path) -> None:
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=["variants.csv"], name="demo")
    result = validate_spec(spec_dir)
    assert not result.valid
    # and every complaint is about the placeholder — the scaffold is otherwise structurally complete
    assert result.errors and all(TEMPLATE_PLACEHOLDER in e for e in result.errors)


def test_a_filled_scaffold_compiles_and_is_a_fixed_point(tmp_path: Path) -> None:
    """P7: compile → reverse → compile reproduces the digest, for a module built entirely by tooling."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=["variants.csv"], name="demo")
    _fill_module(spec_dir)
    assert validate_spec(spec_dir).valid

    first = compile_module(spec_dir, tmp_path / "out1").manifest
    reverse_module(tmp_path / "out1", tmp_path / "back")
    second = compile_module(tmp_path / "back", tmp_path / "out2").manifest
    assert first.artifact.digest == second.artifact.digest


def test_scaffolding_never_overwrites_and_refuses_per_file(tmp_path: Path) -> None:
    """Per file, not per run: an existing table must not block a new one from being added."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=["variants.csv"], name="demo")
    before = {p.name: p.read_bytes() for p in sorted(spec_dir.iterdir())}

    again = scaffold_module(spec_dir, kinds=["variants.csv"], name="demo")
    assert again.created == []
    assert {p.name for p, _ in again.refused} == set(before)
    assert {p.name: p.read_bytes() for p in sorted(spec_dir.iterdir())} == before

    added = scaffold_module(spec_dir, kinds=["pgs.csv"])
    assert [p.name for p in added.created] == ["pgs.csv"]
    # the pre-existing files are still byte-identical
    assert all(before[name] == (spec_dir / name).read_bytes() for name in before)


def test_dry_run_writes_nothing_and_predicts_the_real_run(tmp_path: Path) -> None:
    spec_dir = tmp_path / "spec"
    planned = scaffold_module(spec_dir, kinds=["pgs.csv"], dry_run=True)
    assert not planned.written
    assert not spec_dir.exists()
    real = scaffold_module(spec_dir, kinds=["pgs.csv"])
    assert [p.name for p in real.created] == [p.name for p in planned.created]


def test_a_zero_byte_file_counts_as_absent(tmp_path: Path) -> None:
    """The same rule `draft.append_rows` applies, so the two never disagree about existence."""
    spec_dir = tmp_path / "spec"
    spec_dir.mkdir()
    (spec_dir / "pgs.csv").touch()
    plan = scaffold_module(spec_dir, kinds=["pgs.csv"])
    assert [p.name for p in plan.created] == [MODULE_SPEC, "pgs.csv"]


def test_the_companion_rule_matches_the_compilers_own_requirement(tmp_path: Path) -> None:
    """`COMPANION_KINDS` is pinned to the real rule rather than trusted: scaffolding only the kind
    that needs a companion, with the companion suppressed, must fail for that documented reason."""
    for kind, companions in COMPANION_KINDS.items():
        spec_dir = tmp_path / f"spec_{kind.replace('.', '_')}"
        scaffold_module(spec_dir, kinds=[kind])
        for companion in companions:
            (spec_dir / companion).unlink()
        _fill_module(spec_dir)
        errors = validate_spec(spec_dir).errors
        assert any(companion in e for companion in companions for e in errors), (
            f"{kind} was expected to require {companions}, but validation did not say so"
        )


@pytest.mark.parametrize("kind", sorted(DRAFTABLE))
def test_every_kind_can_be_scaffolded_and_filled(kind: str, tmp_path: Path) -> None:
    spec_dir = tmp_path / "spec"
    # Two authored files are not tables a module can *consist of* — "no recognized table" is the right
    # refusal for a module that is only a licence ledger (S21) or only a set of corrections to derived
    # tables it does not have (RM124) — so each is scaffolded beside the SNP core. **Derived from the
    # compiler's own composition rule** rather than named: a hand-kept list here covered only the older
    # licence spelling when RM51 added the second one, and would have missed the overlay outright.
    stands_alone = kind in _RECOGNIZED_TABLES or kind == "studies.csv"
    kinds = [kind] if stands_alone else ["variants.csv", kind]
    # No hand-added model companions: `companions_for` brings them since S231, and this test is
    # what shows it does.
    plan = scaffold_module(spec_dir, kinds=kinds, name="demo")
    assert (spec_dir / kind) in plan.created
    _fill_module(spec_dir)
    assert validate_spec(spec_dir).valid, validate_spec(spec_dir).errors


def test_an_unknown_kind_is_refused_before_anything_is_written(tmp_path: Path) -> None:
    spec_dir = tmp_path / "spec"
    with pytest.raises(DraftError, match="not an authored table"):
        scaffold_module(spec_dir, kinds=["nonsense.csv"])
    assert not spec_dir.exists()


def test_the_module_spec_template_round_trips_through_its_own_model() -> None:
    """Generated from the live models, so it carries the current keys and no stale ones."""
    import yaml

    spec = yaml.safe_load(module_spec_template(name="demo"))
    assert spec["module"]["name"] == "demo"
    assert spec["genome_build"] == ModuleSpecConfig.model_fields["genome_build"].default
    assert spec["species"] == 9606
    # an empty `authorship: []` would claim the module has no contributors — it is omitted instead
    assert "authorship" not in spec
    assert set(spec) <= set(ModuleSpecConfig.model_fields)


# ── The HFE reference example (0.5.1) ───────────────────────────────────────────────────────────
# The first module authored end-to-end with the authoring surface: scaffold → draft-panel → curate →
# enrich → compile. It is pinned here rather than in the enricher suite because the committed
# `resolution.csv` makes it compilable by the compiler alone.

_HFE = Path(__file__).resolve().parents[2] / "reference_examples" / "hfe_hemochromatosis"


def test_the_hfe_example_compiles_and_is_a_fixed_point(tmp_path: Path) -> None:
    assert validate_spec(_HFE).valid, validate_spec(_HFE).errors
    first = compile_module(_HFE, tmp_path / "out1").manifest
    reverse_module(tmp_path / "out1", tmp_path / "back")
    second = compile_module(tmp_path / "back", tmp_path / "out2").manifest
    assert first.artifact.digest == second.artifact.digest


def test_no_drafted_stub_survived_into_the_example() -> None:
    """A shipped module must not carry a placeholder — that is the point of the sentinel."""
    for path in sorted(_HFE.glob("*.csv")) + [_HFE / MODULE_SPEC]:
        assert TEMPLATE_PLACEHOLDER not in path.read_text(), path.name


def test_the_c282y_pair_is_what_makes_the_genotype_a_human_decision() -> None:
    """One allele, one ClinVar call, two genotypes, opposite meaning — the reason `draft-panel`
    stubs `genotype` instead of deriving it from the alt."""
    rows = [
        row
        for row in csv.DictReader(io.StringIO((_HFE / "variants.csv").read_text()))
        if row["rsid"] == "rs1800562"
    ]
    by_genotype = {row["genotype"]: row for row in rows}
    assert set(by_genotype) == {"A/A", "A/G"}
    assert {row["clin_sig"] for row in rows} == {"pathogenic"}  # the allele's call is the same
    assert by_genotype["A/A"]["state"] == "risk"  # the finding's is not
    assert by_genotype["A/G"]["state"] == "neutral"


def test_a_multi_allelic_rsid_is_carried_by_coordinate_not_by_rsid() -> None:
    """`rs773443949` is both G>A and G>T at 6:26091590; an rsid-only row could name neither, and
    de-duplicating them lost an allele. Both survive here, identified by coordinate."""
    rows = list(csv.DictReader(io.StringIO((_HFE / "variants.csv").read_text())))
    site = [r for r in rows if r["chrom"] == "6" and r["start"] == "26091590"]
    assert {r["alts"] for r in site} == {"A", "T"}
    assert all(r["rsid"] == "" for r in site)


def test_every_study_row_grounds_a_variant_the_module_carries() -> None:
    """The orphan bug this example found: a study must carry the identity its variant row got."""
    from just_dna_format.base import derive_variant_key

    def key(row: dict) -> str:
        return derive_variant_key(
            row["rsid"] or None,
            row["chrom"] or None,
            int(row["start"]) if row["start"] else None,
            row["ref"] or None,
        )

    variants = {key(r) for r in csv.DictReader(io.StringIO((_HFE / "variants.csv").read_text()))}
    studies = {key(r) for r in csv.DictReader(io.StringIO((_HFE / "studies.csv").read_text()))}
    assert studies <= variants, studies - variants


# ── The CYP2C19 reference example (0.5.1) ───────────────────────────────────────────────────────
# The PGx counterpart to the HFE panel: drafted complete from CPIC, then curated by *removal*.

_CYP2C19 = Path(__file__).resolve().parents[2] / "reference_examples" / "cyp2c19_star_alleles"


def test_the_cyp2c19_example_compiles_and_is_a_fixed_point(tmp_path: Path) -> None:
    result = validate_spec(_CYP2C19)
    assert result.valid, result.errors
    first = compile_module(_CYP2C19, tmp_path / "out1").manifest
    reverse_module(tmp_path / "out1", tmp_path / "back")
    second = compile_module(tmp_path / "back", tmp_path / "out2").manifest
    assert first.artifact.digest == second.artifact.digest


def test_every_star_allele_it_uses_is_one_it_defines() -> None:
    """The curation the new cross-table warning prompted: CPIC pairs alleles it does not define, and
    a caller can never emit one of those — so the example carries none, and validates clean."""

    def rows(name: str) -> list[dict]:
        return list(csv.DictReader(io.StringIO((_CYP2C19 / name).read_text())))

    defined = {r["haplotype_name"] for r in rows("haplotypes.csv")} | {"*1"}
    used = {r["allele"] for r in rows("allele_function.csv")}
    for row in rows("diplotypes.csv"):
        used.update((row["haplotype_a"], row["haplotype_b"]))
    assert used <= defined, sorted(used - defined)
    assert not [w for w in validate_spec(_CYP2C19).warnings if "not defined in haplotypes.csv" in w]


def _licence_table(spec_dir: Path) -> Path:
    """The module's licence table under whatever spelling and location it keeps it (RM51/RM49).

    Resolved rather than named: these fixtures are real reference examples, and the corpus carries
    both spellings on purpose so neither path goes unexercised.
    """
    found = resolve_sidecar(spec_dir, SOURCES_CSV)
    assert found is not None, f"{spec_dir.name} must carry a licence table"
    return found


def test_the_cpic_source_is_recorded_so_the_licence_gate_can_see_it() -> None:
    """A CPIC-drafted module must record its source: its definitions carry a no-sale clause (since 0.15 on
    their own `cpic_definitions` row, the curation being CC0). A module that records no source leaves
    the compile gate nothing to key on — which is what the provider used to produce."""
    sources = list(csv.DictReader(io.StringIO(_licence_table(_CYP2C19).read_text())))
    annotation = {s["source"]: s for s in sources if s["layer"] == "annotation"}
    assert {name: row["commercial_use"] for name, row in annotation.items()} == {
        "cpic": "true",
        "cpic_definitions": "false",
    }
    assert annotation["cpic_definitions"]["declared_use"] == "non_commercial"


def test_stripping_the_declaration_makes_the_compile_refuse(tmp_path: Path) -> None:
    """Proves the recorded row is load-bearing rather than decorative."""
    spec = tmp_path / "spec"
    shutil.copytree(_CYP2C19, spec)
    rows = list(csv.DictReader(io.StringIO(_licence_table(spec).read_text())))
    for row in rows:
        if row["source"] == "cpic_definitions":
            row["declared_use"] = ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    _licence_table(spec).write_text(buf.getvalue())

    result = compile_module(spec, tmp_path / "out")
    assert not result.success
    assert any("cpic_definitions" in e and "forbid sale" in e for e in result.errors)


def test_the_drug_rows_sit_beside_the_phenotype_rows_not_instead_of_them() -> None:
    """Two questions, two row sets, one table: `_TABLE_DUPE_KEYS` keys on `drug`, so a pair can
    carry both "what phenotype is this" and "what does CPIC advise for clopidogrel"."""
    rows = list(csv.DictReader(io.StringIO((_CYP2C19 / "diplotypes.csv").read_text())))
    plain = [r for r in rows if not r["drug"]]
    drugged = [r for r in rows if r["drug"]]
    assert plain and drugged
    assert {r["drug"] for r in drugged} == {"clopidogrel"}

    # the same pair appears once per question, never twice for the same one
    def pairs(rs):
        return [(r["gene"], r["haplotype_a"], r["haplotype_b"]) for r in rs]

    assert len(set(pairs(plain))) == len(plain)
    assert len(set(pairs(drugged))) == len(drugged)


def test_evidence_level_stays_empty_because_it_is_a_different_axis() -> None:
    """PharmGKB grades the evidence; CPIC grades the action. One column for both would repeat the
    `state`-overloading mistake, so the CPIC provider fills only `recommendation_strength`."""
    rows = [r for r in csv.DictReader(io.StringIO((_CYP2C19 / "diplotypes.csv").read_text())) if r["drug"]]
    # Absent from the header entirely, not merely blank: drafting only adds columns its rows fill,
    # so a column nothing writes never appears — which is the stronger statement.
    assert all(not r.get("evidence_level") for r in rows)
    assert "evidence_level" not in rows[0]
    assert {r["recommendation_strength"] for r in rows} <= {
        "strong",
        "moderate",
        "optional",
        "no_recommendation",
        "",
    }
    assert any(r["recommendation_strength"] for r in rows)


# ── The APOE example (0.5.1) — the meta-conclusion feasibility probe ─────────────────────────────

_APOE = Path(__file__).resolve().parents[2] / "reference_examples" / "apoe_epsilon"


def test_the_apoe_example_compiles_and_is_a_fixed_point(tmp_path: Path) -> None:
    assert validate_spec(_APOE).valid, validate_spec(_APOE).errors
    first = compile_module(_APOE, tmp_path / "out1").manifest
    reverse_module(tmp_path / "out1", tmp_path / "back")
    second = compile_module(tmp_path / "back", tmp_path / "out2").manifest
    assert first.artifact.digest == second.artifact.digest


def test_a_two_snp_haplotype_needs_no_predicate() -> None:
    """The finding this module exists for. Principle 1's escape-hatch example is `rs429358==C AND
    rs7412==C` — which is ε4 — and `HaplotypeRow` already expresses it as two junction rows, because
    same-strand co-location is what a haplotype table *is*."""
    rows = list(csv.DictReader(io.StringIO((_APOE / "haplotypes.csv").read_text())))
    by_haplotype: dict[str, dict[str, str]] = {}
    for row in rows:
        by_haplotype.setdefault(row["haplotype_name"], {})[row["rsid"]] = row["allele"]
    # every epsilon allele is pinned at BOTH sites — one alone cannot tell ε4 from ε1
    assert all(set(sites) == {"rs429358", "rs7412"} for sites in by_haplotype.values())
    assert by_haplotype["e4"] == {"rs429358": "C", "rs7412": "C"}
    assert by_haplotype["e2"] == {"rs429358": "T", "rs7412": "T"}
    assert by_haplotype["e3"] == {"rs429358": "T", "rs7412": "C"}


def test_every_diplotype_pairs_defined_haplotypes() -> None:
    diplotypes = list(csv.DictReader(io.StringIO((_APOE / "diplotypes.csv").read_text())))
    defined = {
        r["haplotype_name"] for r in csv.DictReader(io.StringIO((_APOE / "haplotypes.csv").read_text()))
    }
    used = {h for r in diplotypes for h in (r["haplotype_a"], r["haplotype_b"])}
    assert used <= defined
    # all six pairs over three haplotypes, none repeated
    assert len(diplotypes) == 6
    assert len({(r["haplotype_a"], r["haplotype_b"]) for r in diplotypes}) == 6


def test_the_opposing_diplotype_declares_unknown_rather_than_averaging() -> None:
    """ε2/ε4 carries opposing alleles; the risk is not the sum of its parts, so the module says so
    instead of splitting the difference."""
    rows = {
        (r["haplotype_a"], r["haplotype_b"]): r
        for r in csv.DictReader(io.StringIO((_APOE / "diplotypes.csv").read_text()))
    }
    assert rows[("e2", "e4")]["direction"] == "unknown"
    assert rows[("e3", "e4")]["direction"] == "risk"
    assert rows[("e2", "e3")]["direction"] == "protective"


def test_epsilon_names_are_legal_in_every_pgx_table_now() -> None:
    """The defect this probe found (RM30) and its fix: `AlleleFunctionRow.allele` demanded a leading
    `*` while the other two tables accepted any name, so `e4` was legal in two of three. All three
    now share one rule. APOE still carries no allele-function table — an ε allele has no CPIC
    activity value — but that is now a curation choice rather than something the schema forbade."""
    from just_dna_format.pgx import AlleleFunctionRow, DiplotypeRow, HaplotypeRow

    HaplotypeRow(haplotype_name="e4", rsid="rs429358", allele="C", gene="APOE")
    DiplotypeRow(gene="APOE", haplotype_a="e3", haplotype_b="e4", conclusion="c")
    AlleleFunctionRow(gene="APOE", allele="e4")
    assert not (_APOE / "allele_function.csv").exists()


@pytest.mark.parametrize("kind", sorted(DRAFTABLE))
def test_a_generated_stub_is_refused_for_being_a_stub(kind: str, tmp_path: Path) -> None:
    """The guarantee `stub_template`'s docstring prints, asserted for the first time (RM76).

    That docstring says an unreplaced stub *"**cannot compile** — `vocab.reject_template_placeholders`
    refuses it by name and row, in both modes"*, and until this landed nothing checked it. It held
    only where a model happened to inherit `AuthoredModel`, and `sources.csv` — the one fact sidecar a
    human writes, the only table the compile licence gate reads, and draftable since S21 — did not.

    **The assertion is on the guard's own wording, not merely on a refusal, and the first draft of
    this test got that wrong.** Asserting "some error mentions `<<REPLACE>>`" passed on the *buggy*
    code, because `stub_template` stubs `layer` too and its vocabulary validator quotes the token back
    while rejecting it as a non-member. A guard that is green because a different mechanism happens to
    fire is the S21 / D6-2 / R2-3 shape — a test proving less than its name says — arriving inside the
    repair for one.

    Parametrized over `DRAFTABLE` rather than naming the kinds, because the defect was a model quietly
    outside a set, and a hand-written list would have to be extended by whoever forgot the base class.
    The *loader* is what is exercised, since that is the path a compile takes.
    """
    from just_dna_compiler.compiler import _load_csv_rows

    text = stub_template(kind)
    assert TEMPLATE_PLACEHOLDER in text, f"{kind} stubs nothing, so this proves nothing"

    path = tmp_path / kind
    path.write_text(text, encoding="utf-8")
    rows, errors, _ = _load_csv_rows(path, model_for(kind), kind)

    assert any("unreplaced template placeholder" in e for e in errors), (kind, errors)
    # And nothing survived to reach a parquet — a partly-accepted stub file is the silent-success
    # shape, not a milder version of a refusal.
    assert rows == []


def test_a_stub_in_a_free_text_column_alone_is_still_refused(tmp_path: Path) -> None:
    """The exact hole, isolated: `sources.csv` with a valid `layer` and only `source` unfilled.

    This is what was probed on `reference_examples/hfe_hemochromatosis` — the module **compiled green
    under `--strict`** and `manifest.sources` published `"sources": ["<<REPLACE>>"]`, inside the block
    its own `signature` is computed over, so a signed module's attribution ledger named a template
    placeholder as the source it was accounting for. A vocabulary column catches a stub by accident;
    `source` is free text by design, and free text is most of this table.
    """
    from just_dna_compiler.compiler import _load_csv_rows
    from just_dna_format.sources import SourceRow

    path = tmp_path / SOURCES_CSV
    path.write_text(f"source,layer,license\n{TEMPLATE_PLACEHOLDER},annotation,CC0\n", encoding="utf-8")
    rows, errors, _ = _load_csv_rows(path, SourceRow, SOURCES_CSV)

    assert rows == []
    assert any("unreplaced template placeholder" in e and "source" in e for e in errors), errors


def test_studies_beside_a_binning_table_pulls_no_variants_stub(tmp_path: Path) -> None:
    """S49: RM47 made this the *intended* shape, and the scaffold was inviting an empty table into it.

    The premise is checked here rather than assumed — the module really does compile strict-green with
    no `variants.csv` — because that is the whole reason the stub was wrong.
    """
    spec = tmp_path / "smn1"
    plan = scaffold_module(spec, name="smn1_cn", kinds=["copynumbers.csv", "studies.csv"], rows=0)
    assert [f.name for f in plan.created] == [MODULE_SPEC, "copynumbers.csv", "studies.csv"]
    assert plan.warnings == []

    (spec / MODULE_SPEC).write_text(
        "schema_version: '1.0'\nmodule:\n  name: smn1_cn\n  title: SMN1 copy number\n"
        "  report_title: SMN1 copy number\n  description: SMN1 copy-number bins grounded in one study.\n"
        "defaults:\n  curator: probe\n  method: literature\ngenome_build: GRCh38\n",
        encoding="utf-8",
    )
    (spec / "copynumbers.csv").write_text(
        "measure_kind,measure_min,measure_max,gene,phenotype,conclusion,pmid\n"
        "copy_number,0,0,SMN1,Spinal muscular atrophy type I,Homozygous SMN1 deletion,9382095\n",
        encoding="utf-8",
    )
    (spec / "studies.csv").write_text(
        "pmid,conclusion\n9382095,SMN1 copy number correlates with SMA severity\n", encoding="utf-8"
    )
    result = validate_spec(spec, strict=True)
    assert result.valid, result.errors
    assert not any("variants" in w for w in result.warnings)


def test_studies_truly_alone_still_pulls_variants() -> None:
    """The case the pair was added for is unchanged — the condition is "alone", not "never"."""
    assert companions_for(["studies.csv"]) == ["variants.csv"]


def test_variants_pulls_studies_unconditionally() -> None:
    """That direction has no condition: a variant claim needs grounding however the module is composed."""
    assert companions_for(["variants.csv"]) == ["studies.csv"]
    assert companions_for(["variants.csv", "copynumbers.csv"]) == ["studies.csv"]


def test_the_licence_ledger_does_not_count_as_a_recognized_table() -> None:
    """`sources.csv` cannot satisfy composition, so `studies.csv` beside it is still alone."""
    assert companions_for(["studies.csv", SOURCES_CSV]) == ["variants.csv"]


def test_every_table_kind_grounds_a_studies_row_on_its_own() -> None:
    """Set equality over the walked set: a table kind added later must not reintroduce the stub."""
    # The exclusions are DERIVED from what actually satisfies composition, not named: the licence
    # ledger and the overlay are authored files that are not tables a module can consist of, and a
    # hand-kept list of them goes stale the next time one lands.
    kinds = {k for k in DRAFTABLE if k in _RECOGNIZED_TABLES and k != "variants.csv"}
    assert kinds
    # Only the studies pull is asked about: a model kind still brings its own companions (S231).
    assert {k for k in kinds if "variants.csv" in companions_for([k, "studies.csv"])} == set()


def test_the_companion_mapping_states_both_pairs() -> None:
    """The constant states the pairs; only their *application* is conditional (S49, S231)."""
    assert COMPANION_KINDS == {
        "variants.csv": ("studies.csv",),
        "studies.csv": ("variants.csv",),
        "heritability.csv": ("variants.csv", "studies.csv"),
        "condition_facts.csv": ("variants.csv", "studies.csv"),
        "sv_extents.csv": ("variants.csv", "studies.csv"),
        "model_terms.csv": ("meta.csv",),
        "score_references.csv": ("model_terms.csv", "meta.csv"),
        "ancestry_markers.csv": ("ancestry_groups.csv",),
        "ancestry_groups.csv": ("ancestry_markers.csv",),
        "ancestry_parameters.csv": ("ancestry_markers.csv", "ancestry_groups.csv"),
        "ancestry_loadings.csv": ("ancestry_axes.csv", "ancestry_people.csv", "ancestry_groups.csv"),
        "ancestry_axes.csv": ("ancestry_loadings.csv", "ancestry_people.csv", "ancestry_groups.csv"),
        "ancestry_people.csv": ("ancestry_groups.csv", "ancestry_loadings.csv", "ancestry_axes.csv"),
    }


@pytest.mark.parametrize(
    ("kinds", "companions"),
    [
        (["model_terms.csv"], ["meta.csv"]),
        (["score_references.csv"], ["model_terms.csv", "meta.csv"]),
        (["model_terms.csv", "score_references.csv"], ["meta.csv"]),
        (["model_terms.csv", "pgs.csv"], []),
        (["score_references.csv", "pgs.csv"], []),
    ],
)
def test_a_model_pulls_its_outcome_unless_pgs_binds_it(kinds: list[str], companions: list[str]) -> None:
    """S231: a local model needs its outcome row; beside `pgs.csv` the author has said it is bound, and a
    bound model takes no outcome row, so nothing is pulled (RM114's rule: no empty table invited)."""
    assert companions_for(kinds) == companions


@pytest.mark.parametrize("kind", ["model_terms.csv", "score_references.csv"])
def test_a_model_scaffolded_alone_validates_once_its_stubs_are_filled(kind: str, tmp_path: Path) -> None:
    """S231's report, end to end: scaffold what was asked, fill the stubs, validate. Red before the fix
    with "has no outcome row in meta.csv" (and "no recognized table" for `score_references.csv`)."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=[kind], name="demo")
    _fill_module(spec_dir)
    assert validate_spec(spec_dir).valid, validate_spec(spec_dir).errors


def test_the_outcome_stub_asks_for_a_link_and_asserts_no_finding(tmp_path: Path) -> None:
    """Beside a local model `meta.csv` is the model's outcome row: `link` is the author's decision, and
    an outcome row carries no `conclusion`, so the plain claim stub would have led them to write one."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=["model_terms.csv"], name="demo")
    (row,) = csv.DictReader(io.StringIO((spec_dir / "meta.csv").read_text()))
    assert (row["members"], row["link"], row["conclusion"]) == (
        TEMPLATE_PLACEHOLDER,
        TEMPLATE_PLACEHOLDER,
        "",
    )
    errors = validate_spec(spec_dir).errors
    assert errors and all(TEMPLATE_PLACEHOLDER in e for e in errors)


def test_a_scaffolded_claim_still_needs_a_conclusion(tmp_path: Path) -> None:
    """RM661: once the claim names its members, the conclusion alone must still block compilation."""
    spec = shutil.copytree(_HFE, tmp_path / "spec")
    scaffold_module(spec, kinds=["meta.csv"])
    path = spec / "meta.csv"
    (row,) = csv.DictReader(io.StringIO(path.read_text()))
    assert row["conclusion"] == TEMPLATE_PLACEHOLDER
    path.write_text(path.read_text().replace(TEMPLATE_PLACEHOLDER, "variants[gene=HFE]", 1))
    result = compile_module(spec, tmp_path / "out")
    assert not result.success
    assert any("unreplaced template placeholder" in e and "conclusion" in e for e in result.errors)


def test_meta_beside_a_bound_model_keeps_the_claim_stub(tmp_path: Path) -> None:
    """Bound by `pgs.csv`, a model has no outcome row, so a `meta.csv` asked for beside it is a claim."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=["model_terms.csv", "pgs.csv", "meta.csv"], name="demo")
    assert (spec_dir / "meta.csv").read_text() == stub_template("meta.csv")


@pytest.mark.parametrize("kind", sorted(DRAFTABLE))
def test_no_kind_scaffolded_alone_fails_for_a_table_it_was_not_given(kind: str, tmp_path: Path) -> None:
    """The completeness half the pin test above cannot give, since it walks only the mapping's own keys:
    every kind, scaffolded alone and filled, either validates or fails only for composition (a file that
    is no table a module consists of, S21/RM124). A kind that needs a companion nobody listed fails here."""
    spec_dir = tmp_path / "spec"
    scaffold_module(spec_dir, kinds=[kind], name="demo")
    _fill_module(spec_dir)
    errors = validate_spec(spec_dir).errors
    assert [e for e in errors if not e.startswith("module has no recognized table")] == []


def test_loadings_offer_either_partner_and_only_require_a_scale_with_people(tmp_path: Path) -> None:
    # All rows are placeholders, including those for the invented reference people.
    axes = "ancestry_axes.csv"
    loadings = "ancestry_loadings.csv"
    markers = "ancestry_markers.csv"
    people = "ancestry_people.csv"
    pca = tmp_path / "pca"
    plan = scaffold_module(pca, kinds=[loadings], rows=2)
    assert any(f"{loadings} needs {people} or {markers}" in message for message in plan.warnings)
    with (pca / axes).open() as stream:
        assert {row["singular_value"] for row in csv.DictReader(stream)} == {TEMPLATE_PLACEHOLDER}
    combined = tmp_path / "combined"
    scaffold_module(combined, kinds=[loadings, markers])
    assert not (combined / people).exists()
    with (combined / axes).open() as stream:
        assert {row["singular_value"] for row in csv.DictReader(stream)} == {""}


@pytest.mark.parametrize("kind", ["heritability.csv", "condition_facts.csv", "sv_extents.csv"])
def test_rm795_companions_alone_get_a_grounded_core(tmp_path: Path, kind: str) -> None:
    spec = tmp_path / "spec"
    plan = scaffold_module(spec, kinds=[kind], name="demo")
    assert {p.name for p in plan.created} == {MODULE_SPEC, kind, "variants.csv", "studies.csv"}
    assert any("no annotation table" in w and kind in w for w in plan.warnings)
    _fill_module(spec)
    assert validate_spec(spec).valid, validate_spec(spec).errors
    assert companions_for([kind, "studies.csv"]) == ["variants.csv"]
    assert companions_for([kind, "variants.csv"]) == ["studies.csv"]
    assert all("variants.csv" not in companions_for([kind, t]) for t in _RECOGNIZED_TABLES)


@pytest.mark.parametrize("kind", ["heritability.csv", "condition_facts.csv", "studies.csv"])
def test_existing_lead_grounds_new_companion(tmp_path: Path, kind: str) -> None:
    spec = shutil.copytree(_CYP2C19, tmp_path / "spec")
    plan = scaffold_module(spec, kinds=[kind])
    assert plan.created == [spec / kind]
    _fill_csv(spec / kind)
    result = validate_spec(spec)
    assert result.valid, result.errors


def test_existing_files_are_never_announced_as_added(tmp_path: Path) -> None:
    spec = shutil.copytree(_CYP2C19.parent / "cyp2d6_structural", tmp_path / "spec")
    first = scaffold_module(spec, kinds=["sv_extents.csv"])
    assert first.created == [spec / "sv_extents.csv"]
    assert not any("added" in w for w in first.warnings)
    plan = scaffold_module(spec, kinds=["sv_extents.csv"])
    assert not plan.created
    assert not any("added" in w for w in plan.warnings)


def test_dry_run_does_not_claim_to_have_added_a_file(tmp_path: Path) -> None:
    plan = scaffold_module(tmp_path, kinds=["heritability.csv"], dry_run=True)
    assert plan.warnings and all("added" not in w for w in plan.warnings)


def test_companion_can_supply_the_lead() -> None:
    for pair in (["heritability.csv", "score_references.csv"], ["studies.csv", "score_references.csv"]):
        assert companions_for(pair) == ["model_terms.csv", "meta.csv"]
        assert companions_for(pair[::-1]) == companions_for(pair)


def test_every_single_and_pair_has_a_module_shape_or_an_explanation(tmp_path: Path) -> None:
    unexplained = {}
    for size in (1, 2):
        for kinds in combinations(sorted(DRAFTABLE), size):
            spec = tmp_path / "+".join(kinds)
            plan = scaffold_module(spec, kinds=kinds, name="demo")
            assert set(kinds) <= {path.name for path in plan.created}
            _fill_module(spec)
            # The generic fill gives every table the same rsID. A site cannot be
            # both open and defining. Use a second site for this pair.
            if set(kinds) == {"haplotypes.csv", "haplotype_open_positions.csv"}:
                with (_CYP2C19 / "haplotypes.csv").open(newline="") as stream:
                    site = next(csv.DictReader(stream))
                _fill_csv(spec / "haplotype_open_positions.csv", rsid=site["rsid"])
            # Beside a binding the terms come from the Catalog pass. Supply its
            # actual sidecar and fill the requested tables with that model.
            if "pgs.csv" in kinds and {"score_references.csv", "model_terms.csv"}.intersection(kinds):
                catalog = _CYP2C19.parent / "metaprs_cad_override"
                for name in ("pgs.csv", "catalog_score_terms.csv"):
                    shutil.copyfile(catalog / name, spec / name)
                if "model_terms.csv" in kinds:
                    shutil.copyfile(catalog / "model_terms.csv", spec / "model_terms.csv")
                else:
                    with (catalog / "pgs.csv").open(newline="") as stream:
                        binding = next(csv.DictReader(stream))
                    _fill_csv(spec / "score_references.csv", model=binding["model"])
            result = validate_spec(spec)
            if not result.valid and not any("cannot form a module" in w for w in plan.warnings):
                unexplained[kinds] = result.errors
    assert unexplained == {}
