"""A shared cache can be traversable and writable by an account that cannot list it."""

import errno
import hashlib
import json
import os
import shutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path

import pytest
from just_dna_enricher import (
    acmg,
    alphagenome_check,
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
    lookup,
    mitomap_draft,
    pharmvar,
    pubmind,
    resolver,
    strchive,
)
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, CacheLane, lane_status, prepare_caches
from just_dna_enricher.cli import app, cache_commands
from just_dna_enricher.download import ensure_ipd_imgt_hla_snapshot
from just_dna_enricher.enrich import enrich, orchestration
from just_dna_enricher.ipd_imgt_hla_snapshot import IPD_ALLELE_FILES, IpdHlaUnavailable
from just_dna_enricher.locations import (
    PULL_RECORD_FILENAME,
    EnsemblGroupReleaseError,
    ensembl_group_dir,
    ipd_imgt_hla_reference_with_reason,
)
from just_dna_enricher.upload import SnapshotNotPublishable, plan_reference_snapshot
from just_dna_format.snapshot import (
    CITATIONS_DIRNAME,
    RELEASE_FILENAME,
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    SNAPSHOT_MANIFEST_FILENAME,
)
from typer.testing import CliRunner

from enricher.tests.test_civic_build import SLICE
from enricher.tests.test_clinvar_draft import _NARROW, _PALB2, _cite, _snapshot_of
from enricher.tests.test_enrich import _spec
from enricher.tests.test_ensembl_groups import _OLD, _published
from enricher.tests.test_ipd_imgt_hla import EXAMPLE, LANE, build, records
from enricher.tests.test_lookup import _clinvar_snapshot, _ensembl_snapshot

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
def test_parquet_inspection_keeps_nested_error(
    blocked: str, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    data = tmp_path / SNAPSHOT_DATA_DIRNAME
    data.mkdir()
    payload = data / "chr1.parquet"
    payload.write_bytes(b"PAR1PAR1")
    record = tmp_path / PULL_RECORD_FILENAME
    record.write_text('{"files": ["data/chr1.parquet"]}')
    failed = {"directory": data, "file": payload, "record": record}[blocked]
    with restricted(failed, 0o300 if failed == data else 0):
        assert lane.resolve(tmp_path) is None
        assert_reason(caplog.text, failed)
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
