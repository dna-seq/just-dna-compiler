"""RM693: an unreadable spec is a refusal by the drafter that tried to read it."""

import csv
from collections.abc import Iterator
from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.draft import model_for
from just_dna_enricher import drafting
from just_dna_enricher.cli import app
from just_dna_enricher.clinpgx import ClinPgxEnrichmentError
from just_dna_enricher.clinpgx_build import _CSV_FIELD_LIMIT, build_snapshot
from just_dna_enricher.clinpgx_draft import draft_pharm_variants
from just_dna_enricher.clinvar_draft import ClinVarDraftError, draft_gene_panel
from just_dna_enricher.cpic import CpicError
from just_dna_enricher.gwas_draft import GwasDraftError, draft_from_gwas
from just_dna_enricher.pgx_draft import draft_gene
from just_dna_enricher.pubmind_draft import PubMindDraftError
from typer.testing import CliRunner

from enricher.tests.test_clinpgx import _archive
from enricher.tests.test_clinvar_draft import _PALB2, _snapshot_of
from enricher.tests.test_gated_snapshots import _cpic_snapshot, _pgx_spec
from enricher.tests.test_gwas_draft import _build_lane, _tree
from enricher.tests.test_pubmind_draft import _draft, _pubmind_record

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"


@pytest.fixture(autouse=True)
def _field_limit_the_builder_leaves() -> Iterator[None]:
    """RM813: `csv.field_size_limit` is process-wide and `build_snapshot` raises it.

    `_damage` sizes its oversized field from the limit in force, and the ClinPGx case builds a snapshot
    after damaging the table. Without this the case passed only in a worker where an earlier test had
    already built one. Each test here runs at the builder's limit and puts the previous one back.
    """
    previous = csv.field_size_limit(_CSV_FIELD_LIMIT)
    yield
    csv.field_size_limit(previous)


def _damage(spec: Path, table: str, encoding: bool) -> None:
    fixture = next(iter(sorted(_EXAMPLES.glob(f"*/{table}"))))
    tail = b"\xff" if encoding else b"x" * (csv.field_size_limit() + 1)
    (spec / table).write_bytes(fixture.read_bytes() + tail)


def _assert_refusal(path: Path, raised: Exception, encoding: bool) -> None:
    _, errors, _ = load_csv_rows(path, model_for(path.name), path.name)
    assert str(raised) == errors[0]
    if encoding:
        assert "is not UTF-8 (the first byte that does not decode is at offset" in str(raised)
        assert f"offset {path.read_bytes().index(b'\xff')})" in str(raised)
        assert isinstance(raised.__cause__, UnicodeDecodeError)
    else:
        assert "cannot be read as CSV" in str(raised)
        assert isinstance(raised.__cause__, csv.Error)


@pytest.mark.parametrize("encoding", [True, False])
def test_gwas_refuses_before_dry_run_or_write(tmp_path: Path, encoding: bool) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    lane = _build_lane(tmp_path / "cache")
    _damage(spec, "variants.csv", encoding)
    before = _tree(spec)
    for dry_run in (True, False):
        with pytest.raises(GwasDraftError) as raised:
            draft_from_gwas(spec, gene="APOE", reference=lane, dry_run=dry_run)
        _assert_refusal(spec / "variants.csv", raised.value, encoding)
    result = CliRunner().invoke(app, ["draft-gwas", str(spec), "--gene", "APOE", "--lane", str(lane)])
    assert result.exit_code == 1 and str(raised.value) in result.output
    assert _tree(spec) == before


@pytest.mark.parametrize("source", sorted(drafting.DRAFT_PROJECTIONS))
@pytest.mark.parametrize("encoding", [True, False])
def test_projection_uses_the_callers_error(tmp_path: Path, source: str, encoding: bool) -> None:
    error = {
        "clinvar": ClinVarDraftError,
        "clinpgx": ClinPgxEnrichmentError,
        "cpic": CpicError,
        "pubmind": PubMindDraftError,
    }[source]
    spec = _pgx_spec(tmp_path)
    table = drafting.DRAFT_PROJECTIONS[source].table
    _damage(spec, table, encoding)
    before = _tree(spec)
    with pytest.raises(error) as raised:
        if source == "clinvar":
            draft_gene_panel(spec, ["PALB2"], snapshot=_snapshot_of(tmp_path, _PALB2))
        elif source == "clinpgx":
            snapshot = tmp_path / "snap"
            build_snapshot(_archive(tmp_path), snapshot)
            draft_pharm_variants(spec, snapshot=snapshot, declared_use="non_commercial")
        elif source == "cpic":
            draft_gene(
                spec,
                "CYP2C19",
                declared_use="non_commercial",
                offline=True,
                cpic_cache=_cpic_snapshot(tmp_path / "cpic"),
            )
        elif source == "pubmind":
            _draft(spec, tmp_path, [_pubmind_record()])
    _assert_refusal(spec / table, raised.value, encoding)
    with pytest.raises(error):
        drafting.draft_check(spec, source, [], None, error=error)
    with pytest.raises(error):
        drafting.stamp_draft_digest(spec, source, "annotation", error=error)
    with pytest.raises(ValueError) as direct:
        drafting.draft_digest(spec, source)
    assert type(direct.value) is ValueError and str(direct.value) == str(raised.value)
    assert _tree(spec) == before
