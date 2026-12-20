"""RM521. A readable footer does not establish that an optional table answered."""

import ast
import os
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
from just_dna_enricher import clinvar, clinvar_build, clinvar_draft
from just_dna_enricher.cli import app
from typer.testing import CliRunner

from enricher.tests.test_clinvar_assertion_method import SLICE, TABLE, TSV, XML, _pairs


def _readers() -> set[str]:
    """Walk from the citations directory to its callers, including both wrappers of the row query."""
    tree = ast.parse(Path(clinvar.__file__).read_text())
    uses = {
        fn.name: {node.id for node in ast.walk(fn) if isinstance(node, ast.Name)}
        for fn in tree.body
        if isinstance(fn, ast.FunctionDef)
    }
    found = {"CITATIONS_DIRNAME"}
    while more := {name for name, names in uses.items() if names & found} - found:
        found.update(more)
    return found - {"CITATIONS_DIRNAME", "_reading_citations"}


@pytest.fixture(params=["corrupt", "denied"])
def damaged(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Path]:
    ref = clinvar_build.build_snapshot(SLICE / "clinvar_GRCh38_slice.vcf.gz", tmp_path / "ref").out_dir
    clinvar_build.build_citations(TSV, ref, vcv_xml=XML)
    path = ref / TABLE
    if request.param == "corrupt":
        data = path.read_bytes()
        footer = len(data) - 8 - int.from_bytes(data[-8:-4], "little")
        # Overwrite the middle of the data pages, retaining the footer, magic and file length.
        start, end = footer // 4, 3 * footer // 4
        path.write_bytes(data[:start] + bytes(end - start) + data[end:])
        assert duckdb.read_parquet(str(path)).columns == ["variation_id", "pmid", "assertion_method"]
        yield ref
    else:
        mode = path.stat().st_mode
        path.chmod(0)
        try:
            if os.access(path, os.R_OK):
                pytest.skip("account can read a mode 000 file")
            yield ref
        finally:
            path.chmod(mode)


@pytest.mark.parametrize("name", sorted(_readers()))
def test_every_optional_reader_translates_failure(name: str, damaged: Path) -> None:
    ids, pmids = zip(*_pairs(), strict=True)
    reader = getattr(clinvar, name)
    with pytest.raises(clinvar.ClinVarReferenceUnavailable) as failure:
        if name == "_citation_rows":
            reader(damaged, list(ids), with_method=True)
        else:
            reader(damaged, list(pmids if name == "_citation_breadth" else ids))
    assert isinstance(failure.value.__cause__, (duckdb.Error, OSError))
    assert "ClinVar citations at " in str(failure.value)
    assert str(damaged / TABLE) in str(failure.value)
    assert str(failure.value.__cause__).splitlines()[0] in str(failure.value)


def test_walk_covers_both_queries_and_both_wrappers() -> None:
    assert _readers() == {
        "_citation_rows",
        "_citation_breadth",
        "citations_for",
        "assertion_method_for",
    }


def test_panel_keeps_variants_and_reports_one_failed_read(damaged: Path, tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    args = [
        "draft-panel",
        str(spec),
        "--gene",
        "TGFBR2",
        "--snapshot",
        str(damaged),
        "--clin-sig",
        "benign",
        "--min-review-stars",
        "0",
    ]
    cli = CliRunner().invoke(app, args)
    assert cli.exit_code == 0, (cli.output, cli.exception)
    assert cli.output.count("Could not read the ClinVar citations table") == 1
    before = (spec / "variants.csv").read_bytes()
    [record] = clinvar.select_by_gene(damaged, ["TGFBR2"])
    assert record["rsid"].encode() in before
    run = clinvar_draft.draft_gene_panel(
        spec, ["TGFBR2"], snapshot=damaged, clin_sig=frozenset({"benign"}), min_review_stars=0
    )
    assert (spec / "variants.csv").read_bytes() == before
    assert not (spec / "studies.csv").exists()
    [warning] = [w for w in run.warnings if "Could not read the ClinVar citations table" in w]
    assert str(damaged / TABLE) in warning and "citation lookup counts as not asked" in warning
    assert not any("no citations table" in w or "ClinVar links no PMID" in w for w in run.warnings)
    assert run.withheld == {} and run.unjudged_links is None
