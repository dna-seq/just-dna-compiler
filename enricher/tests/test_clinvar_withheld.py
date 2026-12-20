"""RM575. Count the links of the selected variations, independently of the append lap."""

from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher import clinvar, clinvar_build, clinvar_draft

from enricher.tests.test_clinvar_assertion_method import (
    _GENES,
    SLICE,
    TABLE,
    TSV,
    XML,
    _draft,
    _expected,
    _expected_study,
    _pairs,
    _study_set,
)


@pytest.fixture
def snapshot(tmp_path: Path) -> Path:
    return clinvar_build.build_snapshot(SLICE / "clinvar_GRCh38_slice.vcf.gz", tmp_path / "ref").out_dir


def test_no_table_gives_no_counts(snapshot: Path, tmp_path: Path) -> None:
    run = _draft(snapshot, tmp_path / "spec")
    assert run.withheld == {}
    assert run.unjudged_links is None


@pytest.mark.parametrize("legacy", [True, False])
def test_no_roles_withholds_only_the_method_count(snapshot: Path, tmp_path: Path, legacy: bool) -> None:
    clinvar_build.build_citations(TSV, snapshot)
    if legacy:
        path = snapshot / TABLE
        pl.read_parquet(path).drop("assertion_method").write_parquet(path)
    records = clinvar.select_by_gene(snapshot, _GENES)
    selected = {r["variation_id"] for r in records}
    links = {(v, p) for v, p in _pairs() if v in selected}
    run = _draft(snapshot, tmp_path / "spec", cap=1)
    dropped = len(links) - len({v for v, _ in links})
    assert dropped > 0
    assert run.withheld == {"assertion_method_only": None, "over_max_citations": dropped, "not_a_pmid": 0}
    assert run.unjudged_links == len(links)
    assert run.added_for("studies.csv") + dropped == len(links)
    assert any(w.startswith(f"{run.unjudged_links} citation link(s) kept unjudged") for w in run.warnings)


def test_unknown_role_is_in_the_draft(snapshot: Path, tmp_path: Path) -> None:
    clinvar_build.build_citations(TSV, snapshot, vcv_xml=XML)
    table = snapshot / TABLE
    pl.read_parquet(table).with_columns(
        pl.when(pl.col("assertion_method") == "never")
        .then(None)
        .otherwise(pl.col("assertion_method"))
        .alias("assertion_method")
    ).write_parquet(table)
    spec = tmp_path / "spec"
    run = _draft(snapshot, spec)
    records = clinvar.select_by_gene(snapshot, _GENES)
    selected = {r["variation_id"] for r in records}
    links = {(v, p) for v, p in _pairs() if v in selected}
    methods = {(v, p) for v, p, role in _expected() if v in selected and role == "only"}
    unjudged = {_expected_study(r, p) for r in records for v, p in links - methods if v == r["variation_id"]}
    assert unjudged and _study_set(spec) == unjudged
    assert run.unjudged_links == len(unjudged)
    assert run.withheld == {"assertion_method_only": len(methods), "over_max_citations": 0, "not_a_pmid": 0}
    assert run.unjudged_links + len(methods) == len(links)
    assert any(w.startswith(f"{run.unjudged_links} citation link(s) kept unjudged") for w in run.warnings)


def test_measured_zero_on_an_xml_build_without_method_links(snapshot: Path, tmp_path: Path) -> None:
    clinvar_build.build_citations(TSV, snapshot, vcv_xml=XML)
    path = snapshot / TABLE
    pl.read_parquet(path).filter(pl.col("assertion_method") == "never").write_parquet(path)
    run = _draft(snapshot, tmp_path / "spec")
    assert run.withheld == dict.fromkeys(clinvar_draft.CLINVAR_WITHHELD_REASONS, 0)
    assert run.unjudged_links == 0


def test_every_candidate_is_drafted_or_withheld_once(snapshot: Path, tmp_path: Path) -> None:
    clinvar_build.build_citations(TSV, snapshot, vcv_xml=XML)
    records = clinvar.select_by_gene(snapshot, _GENES)
    selected = {r["variation_id"] for r in records}
    links = {(v, p, role) for v, p, role in _expected() if v in selected}
    # Exercise the old snapshot's malformed PubMed id alongside a method and a capped link.
    # The additional evidence PMID comes from the same release and sorts after the retained one.
    evidence = next(v for v, _, role in links if role == "never")
    other = min(selected - {evidence})
    later = max(p for _, p, role in _expected() if role == "never")
    links.update({(evidence, later, "never"), (other, "168335863", "never")})
    pl.DataFrame(
        sorted(links), schema=["variation_id", "pmid", "assertion_method"], orient="row"
    ).write_parquet(snapshot / TABLE)
    methods = {(v, p) for v, p, role in links if role == "only"}
    capped = {(evidence, later)}
    unusable = {(other, "168335863")}
    retained = {(v, p) for v, p, _ in links} - methods - capped - unusable
    spec = tmp_path / "spec"
    run = _draft(snapshot, spec, cap=1)
    assert _study_set(spec) == {
        _expected_study(r, p) for r in records for v, p in retained if v == r["variation_id"]
    }
    assert set(run.withheld) == set(clinvar_draft.CLINVAR_WITHHELD_REASONS)
    assert run.withheld == {
        "assertion_method_only": len(methods),
        "over_max_citations": len(capped),
        "not_a_pmid": len(unusable),
    }
    assert run.added_for("studies.csv") + sum(n for n in run.withheld.values() if n is not None) == len(links)
    for reason, phrase in (
        ("assertion_method_only", "method-only citation link(s)"),
        ("over_max_citations", "further ClinVar citation(s) not drafted (--max-citations"),
        ("not_a_pmid", "ClinVar citation(s) skipped: the id ClinVar filed under PubMed is not a PMID"),
    ):
        assert any(w.startswith(f"{run.withheld[reason]} {phrase}") for w in run.warnings)
    again = _draft(snapshot, spec, cap=1)
    assert again.added == 0 and again.withheld == run.withheld


@pytest.mark.parametrize("empty", [True, False])
def test_xml_build_can_answer_with_no_selected_roles(snapshot: Path, tmp_path: Path, empty: bool) -> None:
    """An XML build can miss the whole selection. It still ran the method filter."""
    clinvar_build.build_citations(TSV, snapshot, vcv_xml=XML)
    path = snapshot / TABLE
    rows = pl.read_parquet(path).with_columns(pl.lit(None, dtype=pl.String).alias("assertion_method"))
    if empty:
        rows = rows.clear()
    rows.write_parquet(path)
    run = _draft(snapshot, tmp_path / "spec")
    assert run.withheld == dict.fromkeys(clinvar_draft.CLINVAR_WITHHELD_REASONS, 0)
    selected = {r["variation_id"] for r in clinvar.select_by_gene(snapshot, _GENES)}
    assert run.unjudged_links == rows.filter(pl.col("variation_id").is_in(selected)).height
