"""RM560, through the drafting and verification writers and recorded local releases."""

import csv
import hashlib
import os
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher.clinical import is_tautological_leg
from just_dna_enricher.clinpgx import ClinPgxEnrichmentError, enrich_clinpgx
from just_dna_enricher.clinpgx_draft import draft_pharm_variants
from just_dna_enricher.drafting import (
    DRAFT_PROJECTIONS,
    draft_digest,
    drafted_copies_note,
    stamp_draft_digest,
)
from just_dna_enricher.enrich import enrich
from just_dna_enricher.licensing import read_sources_file, sources_path
from just_dna_enricher.pgx import enrich_pgx
from just_dna_enricher.pgx_draft import draft_gene
from just_dna_enricher.verification import ran, record_verification, skipped
from just_dna_format import verification
from just_dna_format.layout import DERIVED_SUBDIR, DRAFT_ROWS_CSV, VERIFICATION_JSON, resolve_sidecar
from just_dna_format.manifest import VerificationRecord
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME, SnapshotRelease, write_release
from just_dna_format.verification import read_verification, verification_signature

from enricher.tests.test_clinical import FIXTURE, _drafted_panel, _read_variants, build_snapshot
from enricher.tests.test_clinpgx_draft import _F508DEL_RECORDS
from enricher.tests.test_gated_snapshots import _cpic_snapshot, _pgx_spec, _pharmvar_snapshot
from enricher.tests.test_pubmind_concordance import _pubmind, _resolution_for
from enricher.tests.test_pubmind_draft import _draft, _pubmind_record, _spec

_FILE = DRAFT_ROWS_CSV
_RELEASE = "clinpgx_2026-08-05"


@pytest.fixture(autouse=True)
def cheap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 4)


@pytest.fixture
def cftr(tmp_path: Path) -> Path:
    root = tmp_path / "clinpgx"
    data = root / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True)
    pl.DataFrame(_F508DEL_RECORDS).write_parquet(data / "annotations.parquet")
    write_release(root, SnapshotRelease(dataset=_RELEASE))
    return root


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _panel(spec: Path, snapshot: Path, *, dry_run: bool = False, drug: str | None = None) -> Path:
    draft_pharm_variants(
        spec,
        snapshot=snapshot,
        genes=["CFTR"],
        drugs=[drug] if drug else [],
        declared_use="non_commercial",
        dry_run=dry_run,
    )
    return spec / DRAFT_PROJECTIONS["clinpgx"].table


def _check(spec: Path, snapshot: Path) -> VerificationRecord:
    enrich_clinpgx(spec, snapshot=snapshot, offline=True)
    return read_verification(spec / VERIFICATION_JSON).records[0]


def _expected(table: Path, source: str, dataset: str) -> list[dict[str, str]]:
    projection = DRAFT_PROJECTIONS[source]
    columns = projection.identity + projection.checked
    values = ["\x1f".join(row.get(k, "").strip() for k in columns) for row in _rows(table)]
    return [
        {"source": source, "dataset": dataset, "row_digest": digest}
        for digest in sorted("sha256:" + hashlib.sha256(v.encode()).hexdigest() for v in values)
    ]


def test_s205(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    path = spec / _FILE
    first = _check(spec, cftr)
    saved = read_verification(spec / VERIFICATION_JSON).signature
    assert first.skipped == "tautology"
    rows = _rows(table)
    rows[-1]["evidence_level"] = rows[0]["evidence_level"]
    _write(table, rows)
    record = _check(spec, cftr)
    assert (record.subjects, record.findings) == (1, 1)
    assert record.drafted_copies == len(rows) - 1
    assert (record.checked_source, record.independence) == ("authored", "independent")
    assert "how many" not in (record.detail or "")
    assert drafted_copies_note(spec, "clinpgx", read_sources_file(spec), _RELEASE) is None
    assert verification_signature([record]) != verification_signature(
        [record.model_copy(update={"drafted_copies": None})]
    )
    rows[-1]["evidence_level"] = next(
        r["evidence_level"] for r in _F508DEL_RECORDS if r["annotation_id"] == rows[-1]["annotation_id"]
    )
    _write(table, rows)
    path.unlink()
    old = _check(spec, cftr)
    assert (first.skipped, first.detail, first.drafted_copies) == (old.skipped, old.detail, None)
    assert read_verification(spec / VERIFICATION_JSON).signature == saved


def test_alignment_and_deletion(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    rows = _rows(table)
    _write(table, rows[1:])
    assert _check(spec, cftr).skipped == "tautology"
    _write(table, [dict(rows[0], evidence_level=""), *rows])
    assert _check(spec, cftr).skipped == "tautology"
    _write(table, [dict(rows[0], evidence_level=""), *rows, rows[-1]])
    record = _check(spec, cftr)
    assert (record.subjects, record.drafted_copies) == (1, len(rows))


@pytest.mark.parametrize("moved", [True, False])
def test_legacy_seed(tmp_path: Path, cftr: Path, moved: bool) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr, drug=_F508DEL_RECORDS[0]["drugs"])
    path = spec / _FILE
    path.unlink(missing_ok=True)
    if moved:
        rows = _rows(table)
        rows[0]["evidence_level"] = _F508DEL_RECORDS[-1]["evidence_level"]
        _write(table, rows)
        assert "how many is not recorded" in (_check(spec, cftr).detail or "")
    _panel(spec, cftr)
    assert _check(spec, cftr).skipped == "tautology"  # legacy restamp when the seed was refused
    if moved:
        assert not path.exists()
    else:
        assert _rows(path) == _expected(table, "clinpgx", _RELEASE)


def test_widen_after_edit_and_release_key(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr, drug=_F508DEL_RECORDS[0]["drugs"])
    rows = _rows(table)
    rows[0]["evidence_level"] = _F508DEL_RECORDS[-1]["evidence_level"]
    _write(table, rows)
    _panel(spec, cftr)
    record = _check(spec, cftr)
    assert (record.subjects, record.findings) == (1, 1)
    assert record.drafted_copies == len(_rows(table)) - 1
    new = "clinpgx_2026-09-01"
    write_release(cftr, SnapshotRelease(dataset=new))
    assert _check(spec, cftr).subjects == len(_rows(table))
    licence = sources_path(spec, error=ValueError)
    licence.write_text(licence.read_text().replace(_RELEASE, new))
    record = _check(spec, cftr)
    assert (record.subjects, record.drafted_copies) == (len(_rows(table)), 0)


def test_atomic_and_split(tmp_path: Path, cftr: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _pgx_spec(tmp_path)
    _panel(spec, cftr, dry_run=True)
    assert {p.name for p in spec.iterdir()} == {"module_spec.yaml"}
    _panel(spec, cftr, drug=_F508DEL_RECORDS[0]["drugs"])
    path = spec / DERIVED_SUBDIR / _FILE
    path.parent.mkdir()
    (spec / _FILE).rename(path)
    before = path.read_bytes()
    replace = os.replace

    def fail(src: Path, dst: Path) -> None:
        if dst == path:
            raise OSError("interrupted")
        replace(src, dst)

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError, match="interrupted"):
        _panel(spec, cftr)
    assert path.read_bytes() == before and not (spec / _FILE).exists()
    assert _check(spec, cftr).subjects == 1


def test_bytes_and_round_trip(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    other = _pgx_spec(tmp_path / "other")
    table = _panel(spec, cftr)
    _panel(other, cftr)
    assert (spec / _FILE).read_bytes() == (other / _FILE).read_bytes()
    assert _rows(spec / _FILE) == _expected(table, "clinpgx", _RELEASE)
    out, rev = tmp_path / "out", tmp_path / "rev"
    first = compile_module(spec, out, resolve_with_ensembl=False)
    assert first.success, first.errors
    reverse_module(out, rev)
    assert resolve_sidecar(rev, _FILE) is None
    second = compile_module(rev, tmp_path / "again", resolve_with_ensembl=False)
    assert second.success, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert first.manifest.sources.signature == second.manifest.sources.signature


@pytest.mark.parametrize("both", [False, True])
def test_cpic_only_excludes_its_own_rows(tmp_path: Path, both: bool) -> None:
    spec = _pgx_spec(tmp_path)
    cpic = _cpic_snapshot(tmp_path / "cpic")
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", offline=True, cpic_cache=cpic)
    table = spec / DRAFT_PROJECTIONS["cpic"].table
    rows = _rows(table)
    dataset = read_sources_file(spec)[0].dataset
    assert dataset
    expected = _expected(table, "cpic", dataset)
    rows[0]["function_status"] = rows[-1]["function_status"]
    _write(table, rows)
    result = enrich_pgx(
        spec,
        declared_use="non_commercial",
        offline=True,
        cpic_cache=cpic,
        use_pharmvar=both,
        pharmvar_cache=_pharmvar_snapshot(tmp_path / "pv"),
    )
    record = read_verification(spec / VERIFICATION_JSON).records[0]
    keys = {(r["gene"], r["allele"]) for r in (rows if both else rows[:1])}
    assert result.compared == record.subjects == len(keys)
    assert record.drafted_copies == len(rows) - 1
    assert record.findings == 1 and "no consulted authority" not in (record.detail or "")
    assert _rows(spec / _FILE) == expected


def test_clinvar_partition(tmp_path: Path) -> None:
    cv = tmp_path / "cv"
    build_snapshot(FIXTURE, cv)
    spec = _drafted_panel(tmp_path / "panel", cv)
    table = spec / "variants.csv"
    rows = _rows(table)
    # The PubMind fixture below has only rsID loci. Edit the coordinate-only claim
    # so every remaining copy is contested and must appear in the concordance file.
    next(row for row in rows if not row["rsid"]).update(clin_sig="benign", pathogenic="", benign="true")
    _write(table, rows)
    variants = _read_variants(spec)
    resolution = _resolution_for(variants, cv)
    pm = _pubmind(
        tmp_path / "pm",
        [
            (r.chrom, r.start, r.ref, alt, f"PV{i}{j}", "Benign", "0.1", "1")
            for i, r in enumerate(resolution)
            for j, alt in enumerate(r.alts.split(","))
        ],
    )
    run = enrich(spec, offline=True, clinvar_cache=cv, pubmind_cache=pm, use_gnomad=False)
    record = next(
        r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == "clinical_significance"
    )
    assert (record.subjects, record.findings) == (1, 1)
    assert record.drafted_copies == len(rows) - 1
    assert run.clin_sig_comparison.compared == len(rows)
    calls = _rows(spec / "clin_sig_authority_calls.csv")
    assert {(r["variant_key"], r["genotype"]) for r in calls if r["authority"] == "clinvar"} == {
        (v.variant_key, v.genotype) for v in variants
    }


def test_pubmind_restamp(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    _draft(spec, tmp_path, [_pubmind_record()])
    table = spec / "variants.csv"
    licence = read_sources_file(spec)
    label = next(r.dataset for r in licence if r.source == "pubmind")
    assert is_tautological_leg(licence, "pubmind", label, spec)
    table.write_text(table.read_text().replace("pathogenic", "benign"))
    stamp_draft_digest(spec, "pubmind", "annotation", error=ValueError)
    assert not is_tautological_leg(read_sources_file(spec), "pubmind", label, spec)


def test_carried_record_keeps_legacy_label(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    rows = _rows(table)
    rows[0]["evidence_level"] = rows[-1]["evidence_level"]
    _write(table, rows)
    stamp_draft_digest(spec, "clinpgx", "annotation", error=ValueError)
    assert draft_digest(spec, "clinpgx")
    record_verification(
        [ran("pgx_evidence_level", subjects=1, findings=0, source="clinpgx")], spec, error=ValueError
    )
    record_verification([skipped("dataset_currency", "not_requested")], spec, error=ValueError)
    assert read_verification(spec / VERIFICATION_JSON).records[-1].checked_source == "clinpgx"
    assert '"drafted_copies": null' in (spec / VERIFICATION_JSON).read_text()


def test_release_label_alone_never_transfers_a_copy(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    new = "clinpgx_2026-09-01"
    write_release(cftr, SnapshotRelease(dataset=new))
    licence = sources_path(spec, error=ValueError)
    licence.write_text(licence.read_text().replace(_RELEASE, new))
    record = _check(spec, cftr)
    assert record.subjects == len(_rows(table))
    assert record.drafted_copies == 0


def test_seed_preserves_duplicate_projections(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    path = spec / _FILE
    path.unlink(missing_ok=True)
    rows = _rows(table)
    _write(table, rows + rows[:1])
    stamp_draft_digest(spec, "clinpgx", "annotation", error=ValueError)
    _panel(spec, cftr)
    assert _rows(path) == _expected(table, "clinpgx", _RELEASE)


def test_scoped_clinvar_uses_original_row_positions(tmp_path: Path) -> None:
    cv = tmp_path / "cv"
    build_snapshot(FIXTURE, cv)
    spec = _drafted_panel(tmp_path / "panel", cv)
    table = spec / "variants.csv"
    rows = _rows(table)
    rows[-1].update(clin_sig="benign", pathogenic="", benign="true")
    _write(table, rows)
    enrich(spec, offline=True, clinvar_cache=cv, use_gnomad=False)
    key = _read_variants(spec)[-1].variant_key
    result = enrich(
        spec,
        offline=True,
        clinvar_cache=cv,
        use_gnomad=False,
        rederive_subjects=[key],
        verify_written_only=True,
    )
    record = next(r for r in result.own_verification_records if r.check == "clinical_significance")
    assert (record.subjects, record.drafted_copies) == (1, 0)


def test_two_sources_keep_separate_records(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr)
    cpic = _cpic_snapshot(tmp_path / "cpic")
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", offline=True, cpic_cache=cpic)
    label = next(r.dataset for r in read_sources_file(spec) if r.source == "cpic")
    assert label
    expected = _expected(table, "clinpgx", _RELEASE)
    expected.extend(_expected(spec / DRAFT_PROJECTIONS["cpic"].table, "cpic", label))
    assert _rows(spec / _FILE) == expected


def test_collision_is_refused_before_append(tmp_path: Path, cftr: Path) -> None:
    spec = _pgx_spec(tmp_path)
    table = _panel(spec, cftr, drug=_F508DEL_RECORDS[0]["drugs"])
    split = spec / DERIVED_SUBDIR / _FILE
    split.parent.mkdir()
    split.write_bytes((spec / _FILE).read_bytes())
    before = table.read_bytes()
    with pytest.raises(ClinPgxEnrichmentError, match="both are present"):
        _panel(spec, cftr)
    assert table.read_bytes() == before
