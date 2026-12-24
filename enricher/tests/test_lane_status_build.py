"""RM561 repair 3. A snapshot's date alone cannot identify the builder that made it."""

import json
from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher import ipd_imgt_hla_build, locations
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, CacheLane, _lane_verdict, lane_status
from just_dna_enricher.cli import app
from just_dna_enricher.ipd_imgt_hla_snapshot import IPD_ALLELE_FILES
from just_dna_format.snapshot import RELEASE_FILENAME, SNAPSHOT_DATA_DIRNAME
from typer.testing import CliRunner

from enricher.tests.test_ensembl_split_release import _cache_with, _manifest, _new_release
from enricher.tests.test_mitomap_draft import _LIVE_LANE, _PRE_073_LANE


def _payload(directory: Path, lane: CacheLane, ipd_files: Path) -> dict[str, object]:
    """The shape the resolver requires, including any digests needed to attest the files."""
    if lane.resolve is locations.resolve_ipd_imgt_hla_reference:
        ipd_imgt_hla_build.build_snapshot(directory, source=ipd_files / IPD_ALLELE_FILES[0])
        return json.loads((directory / RELEASE_FILENAME).read_text(encoding="utf-8"))
    directory.mkdir()
    if lane.payload_filename is not None:
        (directory / lane.payload_filename).touch()
    else:
        data = directory / SNAPSHOT_DATA_DIRNAME
        data.mkdir()
        names = (
            locations.GTEX_EQTL_FILES
            if lane.resolve is locations.resolve_gtex_eqtl_reference
            else (locations.HISTORY_MERGED, locations.HISTORY_UNSUPPORTED)
            if lane.resolve is locations.resolve_dbsnp_history_reference
            else ("PGS000001_hmPOS_GRCh38.parquet",)
            if lane.resolve is locations.resolve_pgs_reference
            else ("probe.parquet",)
        )
        if lane.resolve is locations.resolve_gtex_eqtl_reference:
            (directory / locations.SNAPSHOT_LICENSE_FILENAME).touch()
        for name in names:
            if lane.on_demand:
                pl.DataFrame({"term": [1]}).write_parquet(
                    data / name, metadata={"origin": "EBI", "scoring_digest": "probe"}
                )
            else:
                (data / name).write_bytes(b"PAR1PAR1")
    return {}


@pytest.mark.parametrize("lane", CACHE_LANES, ids=lambda lane: lane.name)
@pytest.mark.parametrize("record", ["stated", "unstated", "missing", "broken"])
def test_build_fields_across_lanes(lane: CacheLane, record: str, tmp_path: Path, ipd_files: Path) -> None:
    directory = tmp_path / lane.name
    payload = _payload(directory, lane, ipd_files)
    path = directory / RELEASE_FILENAME
    if record == "stated":
        payload.update(built_at=_LIVE_LANE["built_at"], builder_version=_LIVE_LANE["builder_version"])
    if record == "missing":
        path.unlink(missing_ok=True)
    else:
        path.write_text("{" if record == "broken" else json.dumps(payload), encoding="utf-8")

    (status,) = lane_status([lane], locations={lane.name: directory})
    # dbSNP history requires the record to exist. IPD requires the record to attest the payload.
    requires_record = lane.resolve in (
        locations.resolve_dbsnp_history_reference,
        locations.resolve_gtex_eqtl_reference,
    )
    occupied = (requires_record and record == "missing") or (
        lane.resolve is locations.resolve_ipd_imgt_hla_reference and record in {"missing", "broken"}
    )
    assert status.state == ("occupied" if occupied else "present")
    assert status.release_unreadable is (record == "broken" and not occupied)
    assert status.release == (None if occupied else lane.release_label(directory))
    assert status.built_at == payload.get("built_at")
    assert status.builder_version == payload.get("builder_version")


@pytest.mark.parametrize("payload", [_PRE_073_LANE, _LIVE_LANE], ids=["pre-0.7.3", "live"])
def test_recorded_miss_build_in_status_and_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: dict[str, object]
) -> None:
    lane = LANES_BY_NAME["mitomap_miss"]
    (tmp_path / "miss.parquet").touch()
    (tmp_path / RELEASE_FILENAME).write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setenv(lane.env_var, str(tmp_path))
    (status,) = lane_status([lane])
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    (line,) = [s for s in result.output.splitlines() if s.strip().startswith(lane.name)]
    assert status.state == "present" and status.release == lane.release_label(tmp_path)
    assert status.release and status.release in line
    assert f"built {payload['built_at']}" in line and f"builder {payload['builder_version']}" in line
    assert (status.built_at, status.builder_version) == (payload["built_at"], payload["builder_version"])


@pytest.mark.parametrize("state", ["absent", "occupied", "stale", "unreadable"])
def test_only_present_lanes_report_a_build(tmp_path: Path, state: str) -> None:
    lane = LANES_BY_NAME["mitomap_miss"]
    directory = tmp_path / lane.name
    locations_by_name = {lane.name: directory}
    if state != "absent":
        directory.mkdir()
        (directory / RELEASE_FILENAME).write_text(json.dumps(_LIVE_LANE), encoding="utf-8")
    if state in {"stale", "unreadable"}:
        (directory / "miss.parquet").touch()
        parent = tmp_path / "mitomap"
        parent.mkdir()
        (parent / "mt.parquet").touch()
        (parent / RELEASE_FILENAME).write_text(json.dumps({"dataset": "moved"}), encoding="utf-8")
        locations_by_name["mitomap"] = parent
        if state == "unreadable":
            (directory / "loop").symlink_to("loop")
    (status,) = lane_status([lane], locations=locations_by_name)
    assert status.state == state
    assert status.built_at is None and status.builder_version is None


@pytest.mark.parametrize(
    ("built_at", "version"),
    [("2026-08-01T20:55:37.406184+00:00", None), (None, _LIVE_LANE["builder_version"]), ("", "")],
)
def test_build_fields_are_independent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, built_at: str | None, version: str | None
) -> None:
    lane = LANES_BY_NAME["ensembl"]
    files = _new_release()
    directory = _cache_with(tmp_path, files, _manifest(files))
    payload = {"built_at": built_at, "builder_version": version}
    (directory / RELEASE_FILENAME).write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setenv(lane.env_var, str(directory))
    (status,) = lane_status([lane])
    assert status.release and status.release == lane.release_label(directory)
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    (line,) = [s for s in result.output.splitlines() if s.strip().startswith(lane.name + " ")]
    assert ("built " in line) is bool(built_at)
    assert ("builder " in line) is bool(version)
    assert "None" not in line
    assert (status.built_at, status.builder_version) == (built_at or None, version or None)


@pytest.mark.parametrize("payload", [_LIVE_LANE, {"row_count": "bad"}, {}])
def test_label_and_build_read_the_same_record(tmp_path: Path, payload: dict[str, object]) -> None:
    """Isolate the status verdict from payload attestation and parent checks."""
    lane = LANES_BY_NAME["mitomap_miss"]
    path = tmp_path / RELEASE_FILENAME
    record = {"built_at": _LIVE_LANE["built_at"], "builder_version": _LIVE_LANE["builder_version"], **payload}
    path.write_text(json.dumps(record), encoding="utf-8")
    expected = lane.release_label(tmp_path)
    status = _lane_verdict(lane, tmp_path, tmp_path)
    assert status.release == expected
    assert status.release_unreadable is ("row_count" in payload)
    if status.release_unreadable:
        assert status.built_at is None and status.builder_version is None
    else:
        assert (status.built_at, status.builder_version) == (record["built_at"], record["builder_version"])
