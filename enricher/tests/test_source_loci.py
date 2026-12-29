"""RM744. A placement the compiler leaves out must not reach a source."""

import ast
import csv
import shutil
from pathlib import Path

import just_dna_enricher
import polars as pl
import pytest
from just_dna_compiler.compiler import load_spec_variants
from just_dna_enricher.clinical import _plan, comparison_plan
from just_dna_enricher.gwas_sumstats import _loci
from just_dna_enricher.identifiers import _variant_chromosomes
from just_dna_enricher.ld_pairs import _backfilled_rsids, enrich_ld_pairs
from just_dna_enricher.opentargets import _alleles
from just_dna_enricher.sequences import verify_reference_alleles
from just_dna_enricher.vrs import VrsMinter, mint_resolution_rows

from enricher.tests.test_passes_ask_about_module_rows import (
    _EXAMPLES,
    _append,
    _Asked,
    _asked_clinvar,
    _asked_gnomad,
    _rows,
)


@pytest.fixture
def mo_alt(tmp_path: Path) -> Path:
    spec = shutil.copytree(_EXAMPLES / "model_organisms", tmp_path / "mo_alt")
    [primary] = _rows(spec)
    assert primary.rsid == "rs1801282"
    _append(
        spec / "resolution.csv",
        {
            "variant_key": primary.variant_key,
            "rsid": primary.rsid,
            "chrom": "HSCHR3_4_CTG1",
            "start": "1234567",
            "ref": "C",
            "alts": "G",
            "genome_build": primary.genome_build,
            "locus_index": "1",
            "source": primary.source,
            "status": "resolved",
        },
    )
    return spec


@pytest.mark.parametrize(
    ("ask", "table"),
    [
        (_asked_gnomad, "frequencies.csv"),
        (_asked_clinvar, "clinical_assertions.csv"),
    ],
)
def test_only_primary_is_asked_and_written(
    mo_alt: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, ask: _Asked, table: str
) -> None:
    primary, alt = _rows(mo_alt)
    asked = ask(mo_alt, tmp_path, write=True)
    assert asked == {primary.start}
    assert "ignored 1 locus row(s) off the GRCh38 primary assembly" in caplog.text
    path = mo_alt / table
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["chrom"] for r in rows} == {primary.chrom}
    # Simulate a committed earlier answer. Skipping a locus does not retract it.
    old = rows[0] | {
        "chrom": str(alt.chrom),
        "start": str(alt.start),
        "alt": str(alt.alts),
        "variant_key": f"{alt.chrom}:{alt.start}:{alt.ref}:{alt.alts}",
    }
    _append(path, old)
    ask(mo_alt, tmp_path, write=True)
    with path.open(newline="") as handle:
        assert old in list(csv.DictReader(handle))


def test_summary_counts_off_build_unplaced_and_partial_separately(mo_alt: Path) -> None:
    primary, alt = _rows(mo_alt)
    foreign = primary.model_copy(update={"genome_build": "GRCh37", "variant_key": "foreign"})
    absent = primary.model_copy(update={"status": "not_found", "variant_key": "absent"})
    loci, off_build, unplaced = _loci([primary, alt, foreign, absent])
    assert {locus.chrom for locus in loci} == {primary.chrom}
    assert off_build == [foreign.variant_key] and unplaced == [absent.variant_key]
    assert _loci([alt]) == ([], [], [alt.variant_key])


def test_ld_backfill_uses_only_the_modules_placements(mo_alt: Path) -> None:
    primary, alt = _rows(mo_alt)
    _append(
        mo_alt / "resolution.csv",
        {
            "variant_key": primary.variant_key,
            "rsid": str(primary.rsid),
            "chrom": "3",
            "start": str(alt.start),
            "genome_build": "GRCh37",
            "locus_index": "2",
            "source": primary.source,
        },
    )
    assert set(_backfilled_rsids(mo_alt)) == {
        (primary.chrom, primary.start, ref) for ref in (primary.ref, None)
    }


def test_opentargets_neither_probes_nor_supplies_an_alt_off_primary(mo_alt: Path) -> None:
    primary, alt = _rows(mo_alt)
    alleles, unstated, unsettled, foreign = _alleles([primary, alt, alt.model_copy(update={"alts": None})])
    assert {a[2] for a in alleles} == {primary.chrom}
    assert not (unstated or unsettled or foreign)


def test_comparison_targets_only_primary(mo_alt: Path) -> None:
    primary, alt = _rows(mo_alt)
    variants, errors, _ = load_spec_variants(mo_alt)
    assert not errors
    _, targets, _ = comparison_plan(variants, [primary, alt], authored=lambda v: v.variant_key)
    assert {t[0] for t in targets} == {primary.chrom}


def test_gene_check_does_not_pick_the_first_alt(mo_alt: Path) -> None:
    primary, _ = _rows(mo_alt)
    table = mo_alt / "resolution.csv"
    pl.read_csv(table, infer_schema=False).reverse().write_csv(table)
    assert _variant_chromosomes([], mo_alt) == ({primary.variant_key: primary.chrom}, None)


def test_mint_retains_coverage_without_asking(mo_alt: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    primary, alt = _rows(mo_alt)
    minter = VrsMinter(offline=True)
    monkeypatch.setattr(minter, "mint", lambda *a, **kw: pytest.fail("off-primary mint"))
    result = mint_resolution_rows([primary, alt], minter=minter)
    assert result.alleles == sum(len((r.alts or "").split(",")) for r in (primary, alt))
    assert result.skipped_unmintable == len((alt.alts or "").split(","))


def test_a_catalog_rsid_cannot_reintroduce_the_alt(mo_alt: Path, tmp_path: Path) -> None:
    primary, _ = _rows(mo_alt)
    term = {
        "pgs_id": "PGS000001",
        "rsid": str(primary.rsid),
        "effect_allele": "G",
        "other_allele": "C",
        "coefficient": "1",
        "source": "pgs_catalog:PGS000001",
        "source_build": primary.genome_build,
    }
    path = mo_alt / "catalog_score_terms.csv"
    path.write_text(",".join(term) + "\n")
    _append(path, term)
    assert _asked_gnomad(mo_alt, tmp_path) == {primary.start}


# A row can be described or counted without licensing it as a coordinate query.
_EXEMPT = {
    "_source_loci.py:_source_loci": "Classify the rows usable_loci rejected, without querying them.",
    "sequences.py:verify_reference_alleles": "Count missing claims and local FASTA failures even without an accession.",
    "vrs.py:mint_resolution_rows": "Count all ALT slots and explain unmintable ones, even on excluded rows.",
    "ld_pairs.py:enrich_ld_pairs": "Match excluded places to studies to keep old answers without writing new ones.",
    "enrich/leftovers.py:_placement": "Echo a row to its author, including its original chromosome.",
    "enrich/outcome.py:_off_primary": "Compare historical rows, including the all-alt baseline.",
    "enrich/outcome.py:_drift_case": "Report loss of a placement between recorded and fresh answers.",
    "enrich/species_placement.py:_unresolved_species_keys": "Count species results, never query a source.",
}


def _raw_reads(fn: ast.FunctionDef) -> bool:
    """Follow ResolutionRow collections from annotations and CSV loads to indexes and loop targets."""
    collections: set[str] = set()
    raw: set[str] = set()
    for arg in fn.args.args + fn.args.kwonlyargs:
        if arg.annotation and "ResolutionRow" in ast.unparse(arg.annotation):
            (raw if isinstance(arg.annotation, ast.Name) else collections).add(arg.arg)
    for node in ast.walk(fn):
        if isinstance(node, ast.AnnAssign) and "ResolutionRow" in ast.unparse(node.annotation):
            (raw if isinstance(node.annotation, ast.Name) else collections).add(ast.unparse(node.target))
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Call)
            and any(ast.unparse(a) == "ResolutionRow" for a in node.value.args)
        ):
            target = node.targets[0]
            collections.add(ast.unparse(target.elts[0] if isinstance(target, ast.Tuple) else target))
    for node in ast.walk(fn):
        if isinstance(node, ast.Subscript) and ast.unparse(node.value) in collections:
            raw.add(ast.unparse(node))
        if (
            isinstance(node, (ast.Assign, ast.AnnAssign))
            and isinstance(node.value, ast.Subscript)
            and ast.unparse(node.value.value) in collections
        ):
            raw.add(ast.unparse(node.target if isinstance(node, ast.AnnAssign) else node.targets[0]))
        # Limit a loop variable to its own loop. A later loop often reuses "row"
        # to read the selected placements or a completely different table.
        if (
            isinstance(node, ast.For)
            and ast.unparse(node.iter) in collections
            and _reads_chrom(node, {ast.unparse(node.target)})
        ):
            return True
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            targets = {ast.unparse(g.target) for g in node.generators if ast.unparse(g.iter) in collections}
            if _reads_chrom(node, targets):
                return True
    return _reads_chrom(fn, raw)


def _reads_chrom(tree: ast.AST, names: set[str]) -> bool:
    return any(
        isinstance(node, ast.Attribute) and node.attr == "chrom" and ast.unparse(node.value) in names
        for node in ast.walk(tree)
    )


def test_no_raw_resolution_chromosome_read_in_a_source_pass() -> None:
    root = Path(just_dna_enricher.__file__).parent
    readers = {
        f"{path.relative_to(root)}:{fn.name}": fn
        for path in root.rglob("*.py")
        if "ResolutionRow" in (source := path.read_text())
        for fn in ast.walk(ast.parse(source))
        if isinstance(fn, ast.FunctionDef) and _raw_reads(fn)
    }
    assert readers.keys() == set(_EXEMPT)
    # The two passes retaining every input slot for coverage still have to gate the lookup.
    for name in ("sequences.py:verify_reference_alleles", "vrs.py:mint_resolution_rows"):
        assert any(
            isinstance(node, ast.Call) and ast.unparse(node.func) == "_source_loci"
            for node in ast.walk(readers[name])
        ), name


def test_off_primary_lead_gets_no_ld_row(mo_alt: Path) -> None:
    _, alt = _rows(mo_alt)
    (mo_alt / "studies.csv").write_text(
        "chrom,start,ref,pmid,proxy_rsid,ancestry,effect_allele\n"
        f"{alt.chrom},{alt.start},{alt.ref},30642433,rs4970836,EUR,G\n"
    )
    assert not enrich_ld_pairs(mo_alt, offline=True).unasked
    assert not enrich_ld_pairs(mo_alt).rows
    assert not (mo_alt / "ld_pairs.csv").exists()


def test_reference_check_reports_exclusions_even_offline(
    mo_alt: Path, caplog: pytest.LogCaptureFixture
) -> None:
    verify_reference_alleles(_rows(mo_alt), offline=True)
    assert "ignored 1 locus row(s) off the GRCh38 primary assembly" in caplog.text


def test_gene_locus_uses_the_variants_declared_build(mo_alt: Path) -> None:
    primary, _ = _rows(mo_alt)
    variants, errors, _ = load_spec_variants(mo_alt)
    assert not errors
    for variant in variants:
        variant.with_genome_build("GRCh37")
    assert _variant_chromosomes(variants, mo_alt) == ({}, None)
    _append(
        mo_alt / "resolution.csv",
        {
            "variant_key": primary.variant_key,
            "rsid": str(primary.rsid),
            "chrom": str(primary.chrom),
            "start": str(primary.start),
            "genome_build": "GRCh37",
            "locus_index": "2",
            "source": primary.source,
        },
    )
    assert _variant_chromosomes(variants, mo_alt) == ({primary.variant_key: primary.chrom}, None)


def test_clinical_coverage_includes_withheld_siblings(
    mo_alt: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    primary, alt = _rows(mo_alt)
    variants, errors, _ = load_spec_variants(mo_alt)
    assert not errors
    withheld = [
        alt,
        primary.model_copy(update={"genome_build": "GRCh37"}),
        primary.model_copy(update={"status": "not_found", "chrom": None, "start": None}),
    ]
    plan, targets, misses = _plan(
        variants, [primary, *withheld], authored=lambda v: v.variant_key, spelling=None
    )
    assert [entry.variant for entry in plan] == variants
    assert {target[0] for target in targets} == {primary.chrom}
    assert misses == [(r.variant_key, "unresolved") for r in withheld]
    assert "ignored 1 locus row(s) off the GRCh38 primary assembly" in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        "return rows[0].chrom",
        "row = rows[0]\n    return row.chrom",
        "return [row.chrom for row in rows]",
        "for row in rows:\n        ask(row.chrom)",
    ],
)
def test_guard_detects_raw_resolution_reads(body: str) -> None:
    fn = ast.parse(f"def check(rows: list[ResolutionRow]):\n    {body}").body[0]
    assert isinstance(fn, ast.FunctionDef) and _raw_reads(fn)
