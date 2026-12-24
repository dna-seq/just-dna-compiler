"""A shared cache can be traversable and writable by an account that cannot list it."""

import errno
import hashlib
import json
import logging
import os
import shutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from unittest.mock import Mock

import pytest
from just_dna_enricher import (
    acmg,
    alphagenome_check,
    assertions,
    civic_build,
    civic_draft,
    civic_refutation,
    clinpgx,
    clinvar,
    clinvar_draft,
    clinvar_gkm,
    cpic,
    drug_labels,
    gene_metrics,
    gene_spans,
    gtex_eqtl,
    locations,
    lookup,
    mitomap_draft,
    opentargets,
    pgx,
    pgx_draft,
    pharmvar,
    pubmind,
    pubmind_draft,
    resolver,
    strchive,
    strchive_draft,
)
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, CacheLane, lane_status, prepare_caches
from just_dna_enricher.cli import app, cache_commands
from just_dna_enricher.download import ensure_ipd_imgt_hla_snapshot
from just_dna_enricher.enrich import enrich, orchestration
from just_dna_enricher.ipd_imgt_hla_snapshot import IPD_ALLELE_FILES, IpdHlaUnavailable
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.locations import (
    PULL_RECORD_FILENAME,
    EnsemblGroupReleaseError,
    ensembl_group_dir,
    ipd_imgt_hla_reference_with_reason,
)
from just_dna_enricher.remote import RemoteAnswer, RemoteRoute
from just_dna_enricher.upload import SnapshotNotPublishable, plan_reference_snapshot
from just_dna_format.snapshot import (
    CITATIONS_DIRNAME,
    RELEASE_FILENAME,
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    SNAPSHOT_MANIFEST_FILENAME,
)
from just_dna_format.spec import VariantRow
from typer.testing import CliRunner

from enricher.tests.test_civic_build import SLICE
from enricher.tests.test_clinical import _attested
from enricher.tests.test_clinical import _spec as _clinical_spec
from enricher.tests.test_clinical_assertions import _snapshot as _assertion_snapshot
from enricher.tests.test_clinical_assertions import _spec as _assertion_spec
from enricher.tests.test_clinpgx import _csv, _faithful_rows
from enricher.tests.test_clinpgx import _spec as _clinpgx_spec
from enricher.tests.test_clinvar_draft import _NARROW, _PALB2, _cite, _snapshot_of
from enricher.tests.test_drug_labels import _module
from enricher.tests.test_enrich import _spec
from enricher.tests.test_ensembl_groups import _OLD, _published
from enricher.tests.test_ipd_imgt_hla import EXAMPLE, LANE, build, records
from enricher.tests.test_lookup import _clinvar_snapshot, _ensembl_snapshot
from enricher.tests.test_pgx_draft import _client as _draft_client
from enricher.tests.test_pgx_licensing import _cpic_client, _pharmvar_client
from enricher.tests.test_pgx_licensing import _spec as _pgx_spec
from enricher.tests.test_pubmind_concordance import _pubmind

pytestmark = pytest.mark.skipif(
    getattr(os, "geteuid", lambda: 0)() == 0,
    reason="requires a non-root POSIX account for filesystem permission checks",
)


@contextmanager
def restricted(path: Path, mode: int) -> Iterator[Path]:
    original = path.stat().st_mode
    path.chmod(mode)
    try:
        yield path
    finally:
        path.chmod(original)


@pytest.fixture
def unlistable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    directory = tmp_path / LANE
    directory.mkdir()
    monkeypatch.setenv(LANES_BY_NAME[LANE].env_var, str(directory))
    with restricted(directory, 0o300):
        yield directory


def assert_reason(reason: str | None, path: Path) -> None:
    assert reason is not None
    assert "could not inspect snapshot at" in reason
    assert str(path) in reason and os.strerror(errno.EACCES) in reason


@pytest.mark.parametrize("failed_read", ["links", "breadth"])
def test_panel_drafts_variants_when_citations_are_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failed_read: str
) -> None:
    snapshot = _snapshot_of(tmp_path, _PALB2)
    _cite(snapshot, [(_PALB2[0]["variation_id"], _NARROW[0])])
    directory = snapshot / CITATIONS_DIRNAME
    table = directory / "citations.parquet"
    spec = tmp_path / "spec"
    spec.mkdir()

    def lose_access_after_links(reference: Path, variation_ids: list[str]) -> dict[str, list[str]]:
        links = clinvar.citations_for(reference, variation_ids)
        assert links == {_PALB2[0]["variation_id"]: [_NARROW[0]]}
        table.chmod(0o300)
        return links

    if failed_read == "breadth":
        monkeypatch.setattr(clinvar_draft, "citations_for", lose_access_after_links)
    # 0300 permits traversal by name. Deny traversal for the first stat, or deny the file read
    # after fetching links to exercise the second query independently.
    with restricted(table, 0o600), restricted(directory, 0o600 if failed_read == "links" else 0o300):
        result = clinvar_draft.draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)

    assert result.added_for("variants.csv") == len(_PALB2)
    assert result.added_for("studies.csv") == 0 and not (spec / "studies.csv").exists()
    (warning,) = [w for w in result.warnings if str(table) in w]
    assert warning.startswith("Could not read the ClinVar citations table")
    assert_reason(warning, table)
    assert "no studies.csv rows were drafted" in warning
    assert all("no citations table in the snapshot" not in w for w in result.warnings)


@pytest.mark.parametrize("source", ["civic", "clinvar", "pubmind"])
def test_panel_command_reports_unreadable_required_table(tmp_path: Path, source: str) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    snapshot = _snapshot_of(tmp_path, _PALB2)
    table = snapshot / SNAPSHOT_DATA_DIRNAME / "chr.parquet"
    options = ["--snapshot", str(snapshot)]
    if source == "civic":
        table = table.rename(table.with_name(civic_build.CIVIC_PARQUET))
        options = ["--civic-cache", str(snapshot)]
    elif source == "pubmind":
        options.extend(["--pubmind-cache", str(tmp_path)])
    with restricted(table, 0o300):
        run = CliRunner().invoke(
            app, ["draft-panel", str(spec), "--gene", "PALB2", "--source", source, "--offline", *options]
        )
    assert run.exit_code == 1 and "DRAFT FAILED" in run.output
    assert_reason(run.output, table)
    assert not (spec / "variants.csv").exists()


def test_civic_reproduce_reports_unreadable_publish_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def download(dest: Path, url: str) -> civic_build.CivicDownload:
        shutil.copyfile(SLICE / dest.name, dest)
        return civic_build.CivicDownload(dest, hashlib.sha256(dest.read_bytes()).hexdigest(), url)

    monkeypatch.setattr(civic_build, "download_civic_file", download)
    manifest = tmp_path / "build-a" / SNAPSHOT_MANIFEST_FILENAME
    manifest.parent.mkdir()
    manifest.touch()
    with restricted(manifest, 0o300):
        run = CliRunner().invoke(app, ["civic", "reproduce", "--out", str(tmp_path), "--offline"])
    assert run.exit_code == 1 and "REPRODUCTION FAILED" in run.output
    assert_reason(run.output, manifest)


@pytest.mark.parametrize("reader", ["lookup_loci", "clinvar_lookup_loci", "lookup_clin_sig"])
def test_variant_hint_reports_read_failure_after_resolution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reader: str
) -> None:
    ensembl = _ensembl_snapshot(tmp_path)
    clinvar = _clinvar_snapshot(tmp_path)
    read = getattr(lookup, reader)

    def lose_access(reference: Path, *args: object, **kwargs: object) -> object:
        with restricted(reference / SNAPSHOT_DATA_DIRNAME, 0o300):
            return read(reference, *args, **kwargs)

    monkeypatch.setattr(lookup, reader, lose_access)
    hint = lookup.lookup_variant(
        rsid="rs334",
        chrom="11",
        start=5227002,
        ref="T",
        alts="A",
        offline=True,
        ensembl_cache=ensembl,
        clinvar_cache=clinvar,
    )
    label = "ensembl" if reader == "lookup_loci" else "clinvar"
    if reader == "lookup_clin_sig":
        assert not hint.clin_sig
        prefix = "ClinVar snapshot unreadable, clin_sig unchecked"
    else:
        assert label not in hint.checked
        prefix = f"{label} snapshot unreadable"
    (message,) = [f.message for f in hint.findings if f.message.startswith(prefix)]
    assert os.strerror(errno.EACCES) in message and str(tmp_path) not in message
    assert hint.snapshots[label] == str(ensembl if label == "ensembl" else clinvar)


def test_resolver_reports_listing_error(unlistable: Path) -> None:
    held, reason = ipd_imgt_hla_reference_with_reason()
    assert held is None and reason is not None
    assert_reason(reason, unlistable)


@pytest.mark.parametrize("command", ["status", "pull", "prepare"])
def test_command_reports_listing_error(command: str, unlistable: Path) -> None:
    options = [] if command == "status" else ["--only", LANE]
    result = CliRunner().invoke(app, ["cache", command, *options])
    assert result.exit_code == (0 if command == "status" else 1), result.exception
    (line,) = [line for line in result.output.splitlines() if line.lstrip().startswith(LANE)]
    assert_reason(line, unlistable)


def test_ensure_refuses_uninspected_target(unlistable: Path) -> None:
    with pytest.raises(IpdHlaUnavailable) as refusal:
        ensure_ipd_imgt_hla_snapshot()
    assert_reason(str(refusal.value), unlistable)


def test_enrich_records_listing_error(unlistable: Path, tmp_path: Path) -> None:
    spec = shutil.copytree(EXAMPLE, tmp_path / "spec")
    result = enrich(spec, offline=True)
    (record,) = records(spec)
    assert result.hla_assignment.findings is None
    assert record["skipped"] == "unreachable" and record["release"] is None
    assert_reason(record["detail"], unlistable)


@pytest.mark.parametrize("lane", CACHE_LANES, ids=lambda lane: lane.name)
def test_status_and_prepare_withhold_uninspected_lane(
    lane: CacheLane, unlistable: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(lane.env_var, str(unlistable))
    (status,) = lane_status([lane], {lane.name: unlistable})
    assert status.state == "unreadable" and status.path is None and status.size_bytes is None
    assert_reason(status.unreadable_reason, unlistable)
    (outcome,) = prepare_caches([lane])
    assert outcome.ready is not True
    assert_reason(outcome.detail, unlistable)


@pytest.mark.parametrize("filename", [RELEASE_FILENAME, SNAPSHOT_LICENSE_FILENAME, *IPD_ALLELE_FILES])
def test_hla_distinguishes_read_error_from_damage(filename: str, ipd_files: Path, tmp_path: Path) -> None:
    directory = tmp_path / LANE
    build(directory, ipd_files)
    failed = (directory / SNAPSHOT_DATA_DIRNAME if filename in IPD_ALLELE_FILES else directory) / filename
    with restricted(failed, 0):
        path, reason = ipd_imgt_hla_reference_with_reason(directory)
        assert path is None and reason is not None
        assert_reason(reason, failed)
        (status,) = lane_status([LANES_BY_NAME[LANE]], {LANE: directory})
        assert status.state == "unreadable"


@pytest.mark.parametrize("blocked", ["directory", "file", "record"])
def test_parquet_inspection_keeps_nested_error(blocked: str, tmp_path: Path) -> None:
    lane = LANES_BY_NAME["clinvar"]
    data = tmp_path / SNAPSHOT_DATA_DIRNAME
    data.mkdir()
    payload = data / "chr1.parquet"
    payload.write_bytes(b"PAR1PAR1")
    record = tmp_path / PULL_RECORD_FILENAME
    record.write_text('{"files": ["data/chr1.parquet"]}')
    failed = {"directory": data, "file": payload, "record": record}[blocked]
    with restricted(failed, 0o300 if failed == data else 0):
        with pytest.raises(LaneInspectionError) as caught:
            lane.resolve(tmp_path)
        assert_reason(str(caught.value), failed)
        (status,) = lane_status([lane], {lane.name: tmp_path})
        assert status.state == "unreadable"
        assert_reason(status.unreadable_reason, failed)


@pytest.mark.parametrize("lane", [lane for lane in CACHE_LANES if lane.ensure], ids=lambda lane: lane.name)
def test_pull_reports_uninspected_default(
    lane: CacheLane, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = lane.default_dir()
    monkeypatch.setenv(lane.env_var, str(directory))
    directory.mkdir(parents=True)
    with restricted(directory, 0o300):
        result = CliRunner().invoke(app, ["cache", "pull", "--only", lane.name, "--use", "non_commercial"])
        assert result.exit_code == 1
        assert_reason(result.output, directory)


def test_status_keeps_error_in_size_walk(tmp_path: Path) -> None:
    lane = LANES_BY_NAME["clinvar"]
    (tmp_path / "chr1.parquet").touch()
    nested = tmp_path / "sidecars"
    nested.mkdir()
    with restricted(nested, 0o300):
        (status,) = lane_status([lane], {lane.name: tmp_path})
        assert status.state == "unreadable" and status.size_bytes is None
        assert_reason(status.unreadable_reason, nested)


@pytest.mark.parametrize("parent_in_status", [True, False])
def test_unreadable_parent_withholds_child_currency(
    tmp_path: Path, unlistable: Path, parent_in_status: bool
) -> None:
    lane = LANES_BY_NAME["ensembl_rsid_index"]
    (parent_name,) = lane.parents
    parent = LANES_BY_NAME[parent_name]
    (tmp_path / "index.parquet").touch()
    statuses = lane_status(
        [parent, lane] if parent_in_status else [lane], {parent.name: unlistable, lane.name: tmp_path}
    )
    assert statuses[-1].state == "unreadable"
    assert_reason(statuses[-1].unreadable_reason, unlistable)


def test_stat_blocked_by_parent_is_not_absence(tmp_path: Path) -> None:
    lane = LANES_BY_NAME[LANE]
    directory = tmp_path / lane.subdir
    with restricted(tmp_path, 0o600):
        path, reason = ipd_imgt_hla_reference_with_reason(directory)
        assert path is None and reason is not None
        assert_reason(reason, directory)


@pytest.mark.parametrize(
    ("reader", "error"),
    [
        (acmg.load_acmg_snapshot, acmg.AcmgListUnavailable),
        (partial(alphagenome_check.read_local_scores, variants=[]), alphagenome_check.VariantImpactError),
        (civic_draft._snapshot_rows, civic_draft.CivicDraftError),
        (civic_draft._civic_connection, civic_draft.CivicDraftError),
        (civic_refutation.civic_snapshot_rows, OSError),
        (clinpgx.load_snapshot, clinpgx.ClinPgxEnrichmentError),
        (clinpgx._annotations_connection, clinpgx.ClinPgxEnrichmentError),
        (clinvar._connect, clinvar.ClinVarReferenceError),
        (partial(clinvar.citations_for, variation_ids=["1"]), OSError),
        (clinvar_gkm.ClinVarGkmWitness.load, clinvar_gkm.ClinVarGkmError),
        (clinvar_gkm._witness_connection, clinvar_gkm.ClinVarGkmError),
        (cpic.CpicSnapshotClient, cpic.CpicError),
        (drug_labels.load_drug_labels, drug_labels.DrugLabelError),
        (drug_labels._labels_connection, drug_labels.DrugLabelError),
        (gene_metrics._snapshot_parquet, gene_metrics.GeneMetricsUnavailable),
        (
            partial(gtex_eqtl.lookup_eqtl, chrom="1", start=502653, ref="G", alt="T"),
            gtex_eqtl.GtexEqtlReferenceError,
        ),
        (partial(mitomap_draft._snapshot_rows, name="miss.parquet"), mitomap_draft.MitomapDraftError),
        (pharmvar.PharmVarSnapshotClient, pharmvar.PharmVarError),
        (pubmind._connect, pubmind.PubMindReferenceError),
        (resolver._connect, resolver.EnsemblReferenceError),
        (strchive.load_strchive_catalogue, strchive.StrchiveUnavailable),
    ],
)
def test_explicit_lane_reader_keeps_stat_or_listing_error(
    tmp_path: Path, reader: Callable[[Path], object], error: type[Exception]
) -> None:
    directory = tmp_path / "snapshot"
    directory.mkdir()
    with restricted(directory, 0):
        with pytest.raises(error) as refusal:
            reader(directory)
        assert_reason(str(refusal.value), directory)


def test_pull_keeps_permission_denied_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["ensembl"]
    directory = lane.default_dir()
    directory.mkdir(parents=True)
    record = directory / PULL_RECORD_FILENAME
    record.write_text('{"groups": {}}')
    with restricted(record, 0):
        result = CliRunner().invoke(app, ["cache", "pull", "--only", lane.name])
        assert result.exit_code == 1
        assert_reason(result.output, record)
        assert set(directory.iterdir()) == {record}


@pytest.mark.parametrize("denied", ["directory", "manifest"])
def test_group_reader_withholds_on_failed_listing(tmp_path: Path, denied: str) -> None:
    group = "consequence"
    release = _published(0, _OLD)
    for name, body in release.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body if isinstance(body, bytes) else body.encode())
    (tmp_path / PULL_RECORD_FILENAME).write_text(json.dumps({"groups": {group: {"release_id": _OLD}}}))
    directory = ensembl_group_dir(tmp_path, group)
    directory = directory if denied == "directory" else tmp_path / SNAPSHOT_MANIFEST_FILENAME
    with restricted(directory, 0o300):
        with pytest.raises(EnsemblGroupReleaseError) as refusal:
            ensembl_group_dir(tmp_path, group)
        assert_reason(str(refusal.value), directory)


def test_prepare_withholds_on_unreadable_parent_pin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["mitomap_miss"]
    child = tmp_path / lane.name
    child.mkdir()
    (child / "miss.parquet").touch()
    parent = LANES_BY_NAME["clinvar"]
    directory = tmp_path / parent.name
    directory.mkdir()
    (directory / "chrMT.parquet").touch()
    record = directory / RELEASE_FILENAME
    record.write_text('{"dataset":"parent"}')
    (child / RELEASE_FILENAME).write_text(json.dumps({"parents": {parent.name: {"path": str(directory)}}}))
    monkeypatch.setenv(lane.env_var, str(child))
    monkeypatch.setenv(parent.env_var, str(directory))
    with restricted(record, 0):
        (outcome,) = prepare_caches([lane])
        assert outcome.ready is not True
        assert_reason(outcome.detail, record)


def test_enrich_losing_access_after_resolution_writes_no_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "rsid,genotype,state,conclusion\nrs1801133,C/T,risk,c\n")
    directory = tmp_path / "ensembl"
    data = directory / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True)
    (data / "chr1.parquet").touch()
    lookup = orchestration._lookup_loci

    def losing_access(*args: object, **kwargs: object) -> tuple:
        with restricted(data, 0):
            return lookup(*args, **kwargs)

    monkeypatch.setattr(orchestration, "_lookup_loci", losing_access)
    result = enrich(spec, ensembl_cache=directory, offline=True)
    assert set(result.unresolved) == {"rs1801133"}
    assert not result.rows
    assert_reason(caplog.text, data)
    assert "neither the Ensembl nor the ClinVar cache could be consulted" in caplog.text


@pytest.mark.parametrize("subdir", [SNAPSHOT_DATA_DIRNAME, CITATIONS_DIRNAME])
def test_local_publish_plan_keeps_listing_error(tmp_path: Path, subdir: str) -> None:
    for name in (SNAPSHOT_DATA_DIRNAME, CITATIONS_DIRNAME):
        directory = tmp_path / name
        directory.mkdir()
        (directory / "table.parquet").touch()
    with restricted(tmp_path / subdir, 0o300):
        with pytest.raises(SnapshotNotPublishable) as refusal:
            plan_reference_snapshot(tmp_path)
        assert_reason(str(refusal.value), tmp_path / subdir)


def test_strchive_cannot_read_evidence_reports_reason(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "catalogue.json"
    path.write_text("[]")
    with restricted(path, 0):
        assert strchive._evidence_by_locus(path) is None
        assert_reason(caplog.text, path)


def test_publish_does_not_fall_back_from_uninspectable_avi(
    unlistable: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(LANES_BY_NAME["alphagenome_avi"].env_var, str(unlistable))
    result = CliRunner().invoke(app, ["alphagenome", "publish", "--dry-run"])
    assert result.exit_code == 1
    assert "AVI snapshot could not be read" in result.output
    assert_reason(result.output, unlistable)


def test_rehearsal_does_not_claim_an_unreadable_release_is_unstated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    (tmp_path / "chr1.parquet").touch()
    record = tmp_path / RELEASE_FILENAME
    record.write_text("{}")
    monkeypatch.setenv(lane.env_var, str(tmp_path))
    with restricted(record, 0):
        assert_reason(cache_commands._held_release(lane), record)


@pytest.mark.parametrize(
    "lookup", [partial(gene_spans.gene_span, "GENE"), partial(gene_spans.genes_covering, "1", 1)]
)
def test_mane_lookup_preserves_uninspectable_snapshot(
    unlistable: Path, lookup: Callable[..., object]
) -> None:
    with pytest.raises(gene_spans.GeneSpanError) as refusal:
        lookup(mane_cache=unlistable)
    assert_reason(str(refusal.value), unlistable)


def test_constraint_label_withheld_with_the_filesystem_reason(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with restricted(tmp_path, 0o600):
        assert gene_metrics._snapshot_dataset(tmp_path / "constraint") is None
        assert_reason(caplog.text, tmp_path)


def test_acmg_check_records_unreachable_when_the_list_cannot_be_inspected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["acmg"]
    monkeypatch.setenv(lane.env_var, str(tmp_path / lane.subdir))
    with restricted(tmp_path, 0o600):
        with pytest.raises(acmg.AcmgListUnavailable) as refusal:
            acmg.verify_acmg_sf([], offline=True)
        assert refusal.value.skip == "unreachable"
        assert_reason(str(refusal.value), tmp_path)


def test_civic_unreadable_release_withholds_basis_with_reason(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    directory = tmp_path / "civic"
    directory.mkdir()
    with restricted(tmp_path, 0o600):
        assert civic_refutation._snapshot_release_basis(directory) is None
        assert_reason(caplog.text, directory)


def test_unreadable_ensembl_release_reports_the_failed_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "rsid,genotype,state,conclusion\nrs1801133,C/T,risk,c\n")
    directory = tmp_path / "ensembl"
    directory.mkdir()
    monkeypatch.setattr(orchestration, "resolve_ensembl_reference", lambda *_: directory)
    monkeypatch.setattr(orchestration, "_lookup_loci", lambda *args, **kwargs: ({}, {}, []))

    def unreadable(reference: Path) -> str:
        raise orchestration.LaneInspectionError(
            reference, PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        )

    monkeypatch.setattr(orchestration, "ensembl_release_label", unreadable)
    enrich(spec, ensembl_cache=directory, offline=True)
    assert_reason(caplog.text, directory)


@pytest.fixture
def blocked_lane(unlistable: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], Path]:
    def block(name: str) -> Path:
        monkeypatch.setenv(LANES_BY_NAME[name].env_var, str(unlistable))
        return unlistable

    return block


@pytest.fixture
def lane_spec(tmp_path: Path) -> Path:
    return _spec(tmp_path / "spec", "rsid,genotype,state,conclusion,gene\nrs1801133,A/G,risk,c,MTHFR\n")


def test_lane_call(blocked_lane: Callable[[str], Path], tmp_path: Path) -> None:
    assert locations.resolve_ensembl_reference(tmp_path / "missing") is None
    path = blocked_lane("ensembl")
    with pytest.raises(LaneInspectionError) as caught:
        locations.resolve_ensembl_reference()
    assert_reason(str(caught.value), path)


@pytest.mark.parametrize(("lane", "source"), [("ensembl", "cache"), ("clinvar", "clinvar")])
@pytest.mark.parametrize("offline", [True, False])
def test_lane_resolution(
    blocked_lane: Callable[[str], Path],
    lane_spec: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    lane: str,
    source: str,
    offline: bool,
) -> None:
    path = blocked_lane(lane)
    ensure = Mock()
    monkeypatch.setattr(orchestration, "ensure_snapshot", ensure if lane == "ensembl" else Mock())
    monkeypatch.setattr(orchestration, "ensure_clinvar_snapshot", ensure if lane == "clinvar" else Mock())
    writer = Mock(wraps=orchestration._write_resolution_csv)
    monkeypatch.setattr(orchestration, "_write_resolution_csv", writer)
    live = Mock(spec=["resolve_rsid"])
    live.resolve_rsid.return_value = (None, None)
    result = enrich(
        lane_spec,
        offline=offline,
        resolver=live,
        download=True,
        use_gnomad=False,
        verify_ref=False,
        verify_rsids=False,
        verify_datasets=False,
        mint_vrs=False,
    )
    ensure.assert_not_called()
    if offline:
        assert writer.call_args.kwargs["unavailable_lane"] == source
        assert not result.rows
    if lane == "ensembl":
        assert "Ensembl cache could not be asked for " in caplog.text
    else:
        assert "ClinVar cache could not be asked." in caplog.text
    assert_reason(caplog.text, path)


def test_lane_history(
    blocked_lane: Callable[[str], Path],
    lane_spec: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    path = blocked_lane("dbsnp_history")
    read = Mock(wraps=orchestration.lookup_history)
    monkeypatch.setattr(orchestration, "lookup_history", read)
    enrich(lane_spec, offline=True)
    read.assert_called_once()
    assert set(read.call_args.kwargs["currency_ids"]) == {"rs1801133"}
    assert "Resolution could not read dbSNP history" in caplog.text
    assert_reason(caplog.text, path)


def test_lane_checks(
    blocked_lane: Callable[[str], Path], lane_spec: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = blocked_lane("civic")
    blocked_lane("pubmind")
    blocked_lane("clinvar_gkm")
    result = enrich(lane_spec, offline=True)
    assert result.refutation_not_checked == "unusable_snapshot"
    assert "CIViC snapshot could not be read" in caplog.text
    assert "PubMind snapshot could not be read" in caplog.text
    assert "ClinVar-GKM snapshot could not be read" in caplog.text
    assert_reason(caplog.text, path)


def test_snapshot_skip_logs_distinguish_absence_from_failed_inspection(
    tmp_path: Path, blocked_lane: Callable[[str], Path], caplog: pytest.LogCaptureFixture
) -> None:
    spec = _clinical_spec(tmp_path / "claim", "pathogenic", "A/T")
    caplog.set_level(logging.INFO, logger="just_dna_enricher")
    enrich(spec, offline=True)
    assert "CIViC refutation check skipped: no snapshot provisioned this run." in caplog.messages
    assert "ClinVar clin_sig cross-check skipped: no snapshot provisioned this run." in caplog.messages

    caplog.clear()
    path = blocked_lane("civic")
    blocked_lane("clinvar")
    result = enrich(spec, offline=True)
    assert result.refutation_not_checked == result.clin_sig_not_checked == "unusable_snapshot"
    assert_reason(next(m for m in caplog.messages if "CIViC snapshot could not be read" in m), path)
    assert "ClinVar clin_sig cross-check skipped: no snapshot provisioned this run." not in caplog.messages
    assert "CIViC refutation check skipped: no snapshot provisioned this run." not in caplog.messages


@pytest.mark.parametrize("offline", [True, False])
def test_lane_constraint(
    blocked_lane: Callable[[str], Path],
    lane_spec: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    offline: bool,
) -> None:
    path = blocked_lane("constraint")
    ensure = Mock()
    monkeypatch.setattr(gene_metrics, "ensure_constraint_snapshot", ensure)
    live = Mock(unanswered={})
    live.fetch_gene_constraint.return_value = {}
    result = gene_metrics.enrich_gene_metrics(lane_spec, offline=offline, download=True, client=live)
    ensure.assert_not_called()
    if offline:
        assert result.unconsulted == ["MTHFR"] and not result.rows
        live.fetch_gene_constraint.assert_not_called()
    else:
        live.fetch_gene_constraint.assert_called_once_with(["MTHFR"])
    assert caplog.text.count("constraint snapshot could not be read") == 1
    assert "No gnomAD constraint snapshot found" not in caplog.text
    assert "no constraint snapshot is present" not in caplog.text
    assert_reason(caplog.text, path)


def test_lane_assertions(
    blocked_lane: Callable[[str], Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    spec = _assertion_spec(tmp_path)
    assertions.enrich_clinical_assertions(spec, clinvar_cache=_assertion_snapshot(tmp_path), offline=True)
    pin = spec / "clinical_assertions.csv"
    before = pin.read_bytes()
    path = blocked_lane("clinvar")
    ensure = Mock()
    monkeypatch.setattr(assertions, "ensure_clinvar_snapshot", ensure)
    result = assertions.enrich_clinical_assertions(spec, download=True)
    ensure.assert_not_called()
    assert result.skipped_no_snapshot and pin.read_bytes() == before
    assert "Clinical-assertion pass skipped: ClinVar snapshot could not be read" in caplog.text
    assert_reason(caplog.text, path)


def test_lane_draft_errors(
    blocked_lane: Callable[[str], Path], lane_spec: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = blocked_lane("clinvar")
    ensure = Mock(return_value=None)
    monkeypatch.setattr(clinvar_draft, "ensure_clinvar_snapshot", ensure)
    with pytest.raises(clinvar_draft.ClinVarDraftError, match="ClinVar snapshot could not be read") as cv:
        clinvar_draft._resolve_snapshot(None, offline=False, download=True)
    ensure.assert_not_called()
    assert_reason(str(cv.value), path)


def test_lane_pubmind_draft(blocked_lane: Callable[[str], Path], lane_spec: Path) -> None:
    path = blocked_lane("pubmind")
    with pytest.raises(pubmind_draft.PubMindDraftError, match="PubMind snapshot could not be read") as pm:
        pubmind_draft.draft_gene_panel_from_pubmind(lane_spec, ["MTHFR"])
    assert_reason(str(pm.value), path)


def test_lane_mitomap_draft(blocked_lane: Callable[[str], Path]) -> None:
    path = blocked_lane("mitomap_miss")
    with pytest.raises(
        mitomap_draft.MitomapDraftError, match="MITOMAP-miss snapshot could not be read"
    ) as mt:
        mitomap_draft._resolve_snapshot(None)
    assert_reason(str(mt.value), path)


@pytest.mark.parametrize("lane", ["clinvar_gkm", "civic"])
def test_lane_cli(blocked_lane: Callable[[str], Path], lane_spec: Path, lane: str) -> None:
    path = blocked_lane(lane)
    args = (
        ["clinvar-gkm", "currency"]
        if lane == "clinvar_gkm"
        else ["civic", "citations", str(lane_spec), "--offline"]
    )
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 1
    if lane == "clinvar_gkm":
        assert "ClinVar-GKM snapshot could not be read" in result.output
    else:
        assert "CIViC snapshot could not be read" in result.output
    assert_reason(result.output, path)


def test_lane_hint(blocked_lane: Callable[[str], Path]) -> None:
    path = blocked_lane("ensembl")
    blocked_lane("clinvar")
    blocked_lane("pubmind")
    hint = lookup.lookup_variant(chrom="1", start=11856377, ref="G", alts="A", offline=True)
    messages = [f.message for f in hint.findings]
    assert any("ensembl was not consulted locally: snapshot could not be read" in m for m in messages)
    assert any("clinvar was not consulted locally: snapshot could not be read" in m for m in messages)
    assert any("ClinVar snapshot could not be read" in m for m in messages)
    assert any("PubMind snapshot could not be read" in m for m in messages)
    assert "no snapshot found" not in " ".join(messages)
    assert "no local snapshot found" not in " ".join(messages)
    assert_reason(" ".join(messages), path)


def test_lane_resolver_warning(blocked_lane: Callable[[str], Path]) -> None:
    path = blocked_lane("ensembl")
    row = VariantRow(rsid="rs1801133", genotype="A/G", state="risk", conclusion="c")
    rows, warnings = resolver.resolve_variants([row])
    assert rows == [row] and warnings[0].code == "resolution_not_injected"
    assert "Ensembl snapshot could not be read" in warnings[0]
    assert_reason(warnings[0], path)


def test_lane_index(unlistable: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(reference: Path, explicit: Path | None) -> Path | None:
        raise LaneInspectionError(unlistable, PermissionError(errno.EACCES, os.strerror(errno.EACCES)))

    monkeypatch.setattr(resolver, "_rsid_index_beside", denied)
    with pytest.raises(resolver.EnsemblReferenceUnavailable) as caught:
        resolver.lookup_loci_with_candidates(_ensembl_snapshot(tmp_path), ["rs1801133"], [])
    assert_reason(str(caught.value), unlistable)


@pytest.mark.parametrize("offline", [True, False])
def test_lane_pgx(
    blocked_lane: Callable[[str], Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, offline: bool
) -> None:
    path = blocked_lane("cpic")
    blocked_lane("pharmvar")
    monkeypatch.setattr(pgx, "PharmVarClient", _pharmvar_client)
    monkeypatch.setattr(pgx, "CpicClient", _cpic_client)
    result = pgx.enrich_pgx(_pgx_spec(tmp_path), offline=offline, declared_use="non_commercial", write=False)
    assert any("PharmVar snapshot could not be read" in w for w in result.warnings)
    assert any("CPIC snapshot could not be read" in w for w in result.warnings)
    assert_reason(" ".join(result.warnings), path)
    assert "no built snapshot" not in " ".join(result.skipped_offline)
    assert bool(result.compared) is not offline


@pytest.mark.parametrize("offline", [True, False])
def test_lane_cpic_draft(
    blocked_lane: Callable[[str], Path], lane_spec: Path, monkeypatch: pytest.MonkeyPatch, offline: bool
) -> None:
    path = blocked_lane("cpic")
    monkeypatch.setattr(pgx_draft, "CpicClient", _draft_client)
    result = pgx_draft.draft_gene(
        lane_spec, "CYP2C19", offline=offline, declared_use="non_commercial", dry_run=True
    )
    assert result.skipped is offline
    assert "CPIC snapshot could not be read" in " ".join(result.warnings)
    assert_reason(" ".join(result.warnings), path)


def test_lane_clinpgx(
    blocked_lane: Callable[[str], Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = blocked_lane("clinpgx")
    ensure = Mock(return_value=None)
    monkeypatch.setattr(clinpgx, "ensure_clinpgx_snapshot", ensure)
    spec = _clinpgx_spec(tmp_path, _csv(_faithful_rows()))
    result = clinpgx.enrich_clinpgx(spec, declared_use="non_commercial", download=True)
    ensure.assert_not_called()
    assert result.not_checked == "unreachable"
    assert "ClinPGx snapshot could not be read" in " ".join(result.warnings)
    assert_reason(" ".join(result.warnings), path)


def test_lane_drug_labels(blocked_lane: Callable[[str], Path], tmp_path: Path) -> None:
    path = blocked_lane("drug_labels")
    result = drug_labels.check_drug_labels(
        _module(tmp_path, "cyp2c19_star_alleles"), declared_use="non_commercial"
    )
    assert result.not_checked == "unreachable"
    assert "drug-label snapshot could not be read" in " ".join(result.warnings)
    assert_reason(" ".join(result.warnings), path)


def test_lane_avi(blocked_lane: Callable[[str], Path], lane_spec: Path) -> None:
    path = blocked_lane("alphagenome_avi")
    result = alphagenome_check.check_variant_impact(lane_spec, offline=True)
    assert "AVI snapshot could not be read" in " ".join(result.warnings)
    assert_reason(" ".join(result.warnings), path)


def test_lane_civic_draft(blocked_lane: Callable[[str], Path], lane_spec: Path) -> None:
    path = blocked_lane("civic")
    result = civic_draft.draft_panel_from_civic(lane_spec)
    assert result.skipped
    assert "CIViC snapshot could not be read" in " ".join(result.warnings)
    assert_reason(" ".join(result.warnings), path)


@pytest.mark.parametrize("draft", [True, False])
def test_lane_strchive(
    unlistable: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, draft: bool
) -> None:
    # This lane stats a fixed filename, so it need never list a directory.
    def denied() -> Path | None:
        raise LaneInspectionError(unlistable, PermissionError(errno.EACCES, os.strerror(errno.EACCES)))

    spec = _module(tmp_path, "htt_repeat_expansion")
    if draft:
        monkeypatch.setattr(strchive_draft, "resolve_strchive_reference", denied)
        result = strchive_draft.draft_repeat_loci(spec)
        assert result.skipped
        messages = result.warnings
    else:
        monkeypatch.setattr(strchive, "resolve_strchive_reference", denied)
        messages = strchive.check_repeat_bands(spec).warnings
    assert "STRchive catalogue could not be read" in " ".join(messages)
    assert_reason(" ".join(messages), unlistable)


def test_lane_opentargets(
    blocked_lane: Callable[[str], Path], lane_spec: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = blocked_lane("opentargets")
    assert opentargets.enrich_opentargets(lane_spec).skipped == "unusable_snapshot"
    assert "Open Targets snapshot could not be read" in caplog.text
    assert_reason(caplog.text, path)


def test_lane_remote_hint(blocked_lane: Callable[[str], Path]) -> None:
    path = blocked_lane("ensembl")
    remote = Mock()
    remote.lookup.return_value = RemoteAnswer([], RemoteRoute("proxy"))
    hint = lookup.lookup_variant(chrom="1", start=11856377, clients=lookup.LookupClients(snapshots=remote))
    assert "ensembl was not consulted locally" in " ".join(f.message for f in hint.findings)
    assert remote.lookup.call_args_list[0].args[0] == "ensembl"
    assert "ensembl" in hint.checked
    assert_reason(" ".join(f.message for f in hint.findings), path)


def test_lane_witness(blocked_lane: Callable[[str], Path], lane_spec: Path, tmp_path: Path) -> None:
    blocked_lane("clinvar_gkm")
    enrich(lane_spec, offline=True, ensembl_cache=_ensembl_snapshot(tmp_path))
    (verification,) = lane_spec.rglob("verification.json")
    record = next(
        r for r in json.loads(verification.read_text())["records"] if r["check"] == "placement_agreement"
    )
    assert record["skipped"] == "unreachable"
    assert "no ClinVar or ClinVar-GKM snapshot was located" not in record["detail"]


@pytest.mark.parametrize("lane", ["ensembl", "clinvar", "assertions", "constraint"])
def test_lane_after_provisioning(
    blocked_lane: Callable[[str], Path],
    lane_spec: Path,
    tmp_path: Path,
    lane: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Only the second resolve sees the unlistable directory.
    ensure = Mock(side_effect=lambda _: blocked_lane("clinvar" if lane == "assertions" else lane))
    if lane == "assertions":
        monkeypatch.setattr(assertions, "ensure_clinvar_snapshot", ensure)
        assertions.enrich_clinical_assertions(_assertion_spec(tmp_path / "other"))
        assert "Clinical-assertion pass skipped: ClinVar snapshot could not be read" in caplog.text
    elif lane == "constraint":
        monkeypatch.setattr(gene_metrics, "ensure_constraint_snapshot", ensure)
        live = Mock(unanswered={})
        live.fetch_gene_constraint.return_value = {}
        gene_metrics.enrich_gene_metrics(lane_spec, client=live)
        assert "constraint snapshot could not be read" in caplog.text
    else:
        monkeypatch.setattr(orchestration, "ensure_snapshot", ensure if lane == "ensembl" else Mock())
        monkeypatch.setattr(orchestration, "ensure_clinvar_snapshot", ensure if lane == "clinvar" else Mock())
        live = Mock(spec=["resolve_rsid"])
        live.resolve_rsid.return_value = (None, None)
        enrich(
            lane_spec,
            resolver=live,
            download=True,
            use_gnomad=False,
            verify_ref=False,
            verify_rsids=False,
            verify_datasets=False,
            mint_vrs=False,
        )
        assert "cache could not be asked" in caplog.text
    ensure.assert_called_once()
    assert "provisioning failed" not in caplog.text
    assert_reason(caplog.text, blocked_lane("clinvar" if lane == "assertions" else lane))


@pytest.mark.parametrize("requested", [True, False])
def test_lane_claim(blocked_lane: Callable[[str], Path], tmp_path: Path, requested: bool) -> None:
    path = blocked_lane("clinvar")
    spec = _clinical_spec(tmp_path / "claim", "pathogenic", "A/T")
    result = enrich(spec, offline=True, verify_clinsig=requested)
    record = _attested(spec, "clinical_significance")
    if requested:
        assert result.clin_sig_not_checked == "unusable_snapshot"
        assert_reason(record.detail, path)
    else:
        assert record.skipped == record.detail == "not_requested"


def test_lane_pair_only(
    blocked_lane: Callable[[str], Path], tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = blocked_lane("ensembl")
    spec = _spec(
        tmp_path / "paired",
        "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs1801133,1,11856377,G,A,A/G,risk,c\n",
    )
    enrich(spec, offline=True)
    assert "the rsID↔coordinate check is recorded as unrun" in caplog.text
    assert_reason(caplog.text, path)


def test_mitomap_miss_reports_an_uninspectable_parent_rather_than_raising(
    blocked_lane: Callable[[str], Path], tmp_path: Path
) -> None:
    """RM509's review: `mitomap miss` reaches a lane through `CacheLane.resolve`, which the AST guard does not walk."""
    path = blocked_lane("clinvar")
    result = CliRunner().invoke(app, ["mitomap", "miss", "--out", str(tmp_path / "out")])
    assert result.exit_code == 2, result.exception
    assert "could not be inspected" in result.output and "clinvar (" in result.output
    assert "not on disk" not in result.output
    assert_reason(result.output, path)


@pytest.mark.parametrize("lane", ["pubmind", "clinvar"])
@pytest.mark.parametrize("condition", ["unreadable", "missing", "unqueryable"])
def test_report_concordance_leg(
    tmp_path: Path, blocked_lane: Callable[[str], Path], lane: str, condition: str
) -> None:
    spec = _clinical_spec(tmp_path / "claim", "pathogenic", "A/T")
    # Keep the other authority queryable so enrich returns the record and its unchecked leg.
    failed = None
    if condition == "unreadable":
        path = blocked_lane(lane)
    elif condition == "unqueryable":
        # A readable parquet with the wrong columns reaches the query.
        failed = _ensembl_snapshot(tmp_path)
    result = enrich(
        spec,
        offline=True,
        clinvar_cache=failed if lane == "clinvar" else _assertion_snapshot(tmp_path),
        pubmind_cache=failed
        if lane == "pubmind"
        else _pubmind(tmp_path / "pm", [("11", 5227002, "T", "A", "PV1", "Pathogenic", "0.9", "2")]),
    )
    assert result.clin_sig_record is not None
    (leg,) = [leg for leg in result.clin_sig_record.legs if leg.authority == lane]
    assert leg.state == "unchecked" and leg.reason is not None
    if condition == "unreadable":
        assert_reason(leg.reason, path)
        assert "provisioned" not in leg.reason
        if lane == "pubmind":
            assert "PubMind snapshot inspection failed" in leg.reason
        else:
            assert "ClinVar snapshot inspection failed" in leg.reason
    elif condition == "missing":
        if lane == "pubmind":
            assert leg.reason.startswith("no PubMind snapshot was provisioned")
        else:
            assert leg.reason == "no ClinVar snapshot was provisioned"
    elif lane == "pubmind":
        assert leg.reason == "the PubMind snapshot is present and would not answer"
    else:
        assert leg.reason == "the ClinVar snapshot is present and would not answer"


def test_report_refutation_detail(
    tmp_path: Path, blocked_lane: Callable[[str], Path], lane_spec: Path
) -> None:
    enrich(lane_spec, offline=True)
    missing = _attested(lane_spec, "published_refutation")
    assert missing.detail and "no CIViC snapshot was provisioned this run" in missing.detail
    enrich(lane_spec, offline=True, civic_cache=_ensembl_snapshot(tmp_path))
    assert (
        _attested(lane_spec, "published_refutation").detail
        == "a CIViC snapshot was located but could not be read"
    )

    path = blocked_lane("civic")
    result = enrich(lane_spec, offline=True)
    record = _attested(lane_spec, "published_refutation")
    assert result.refutation_not_checked == "unusable_snapshot" and record.skipped == "no_reference"
    assert_reason(record.detail, path)
    assert record.detail and "CIViC snapshot inspection failed" in record.detail


@pytest.mark.parametrize("condition", ["unreadable", "missing", "unqueryable"])
def test_report_assertions_command(
    tmp_path: Path, blocked_lane: Callable[[str], Path], condition: str
) -> None:
    args = ["assertions", str(_assertion_spec(tmp_path)), "--offline"]
    if condition == "unreadable":
        path = blocked_lane("clinvar")
    elif condition == "unqueryable":
        args.extend(["--clinvar-cache", str(_ensembl_snapshot(tmp_path))])
    run = CliRunner().invoke(app, args)
    assert run.exit_code == 0, run.exception
    if condition == "missing":
        assert "skipped: no ClinVar snapshot reachable (provision one with" in run.stdout
    elif condition == "unqueryable":
        assert "is present but not usable" in run.stdout
    else:
        assert "provision" not in run.output.lower() and "cache pull" not in run.output
        assert "fix access to the ClinVar snapshot" in run.stdout
        assert_reason(run.stdout, path)


def test_report_clin_sig_summary(tmp_path: Path, blocked_lane: Callable[[str], Path]) -> None:
    args = ["enrich", str(_clinical_spec(tmp_path / "claim", "pathogenic", "A/T")), "--offline"]
    runner = CliRunner()
    missing = runner.invoke(app, args)
    assert "clin_sig cross-check not run: no ClinVar snapshot this run" in missing.stdout
    failed = runner.invoke(app, [*args, "--clinvar-cache", str(_ensembl_snapshot(tmp_path))])
    assert "clin_sig cross-check not run: the ClinVar snapshot is present but not queryable" in failed.stdout

    path = blocked_lane("clinvar")
    run = runner.invoke(app, args)
    assert run.exit_code == 0, run.exception
    assert "present but not queryable" not in run.output
    assert "clin_sig cross-check not run: ClinVar snapshot inspection failed" in run.stdout
    assert_reason(run.stdout, path)
