"""`RemoteSnapshots`: the registry's proxy, then Hugging Face, for a box with no local snapshot (RM430).

Hugging Face is a `LoopbackHub` (the enricher conftest): the Hub's revision API and `resolve` route with
HTTP range requests on 127.0.0.1, serving real snapshot bytes: ClinVar built by the real builder from
`assets/clinvar_GRCh38_slice.vcf.gz`, and Ensembl's split release from the RM381 slice of published rows,
laid out one file per chromosome under a `manifest.json` as the published repo is. The proxy is an
`httpx.MockTransport` answering with the registry's semantics over the same files, read with polars as
the registry reads them, so the two routes are two independent readers of one snapshot.
"""

import ast
import dataclasses
import hashlib
import json
import logging
import shutil
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import duckdb
import httpx
import polars as pl
import pytest
from just_dna_enricher import clinvar, remote, resolver
from just_dna_enricher import lookup as lookup_module
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.clinvar_build import build_snapshot
from just_dna_enricher.licensing import LicenseRefusal
from just_dna_enricher.locations import SNAPSHOT_REPO_IDS
from just_dna_enricher.lookup import lookup_variant
from just_dna_enricher.net import could_not_ask_reason
from just_dna_enricher.remote import (
    REMOTE_LANES,
    RemoteAnswer,
    RemoteRoute,
    RemoteSnapshots,
    SnapshotRouteUnavailable,
)

_ASSETS = Path(__file__).resolve().parents[2] / "assets"
#: The release the RM381 slice was copied from (its README), stated by the fixture's manifest.
ENSEMBL_RELEASE = "ensembl-variation-2026_07_13-vep116.0"
#: A loopback proxy URL: never contacted, the `MockTransport` answers, and the fence lets it through.
PROXY = "http://127.0.0.1:9"
COMMIT_A = "a" * 40
COMMIT_B = "b" * 40


@pytest.fixture(autouse=True)
def _no_ambient_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    """A developer's `.env` may name a proxy; set empty rather than deleted, so it cannot refill it."""
    monkeypatch.setenv(remote.PROXY_URL_VAR, "")
    monkeypatch.setenv(remote.PROXY_TOKEN_VAR, "")


@pytest.fixture(scope="module")
def clinvar_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("remote") / "clinvar"
    build_snapshot(_ASSETS / "clinvar_GRCh38_slice.vcf.gz", root)
    return root


@pytest.fixture(scope="module")
def ensembl_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The split slice, one file per chromosome, attested by a manifest as the published repo is."""
    root = tmp_path_factory.mktemp("remote") / "ensembl"
    (root / "data").mkdir(parents=True)
    source = _ASSETS / "ensembl_split_multialt" / "split" / "data" / "homo_sapiens-split.parquet"
    con = duckdb.connect()
    chroms = [
        c
        for (c,) in con.execute(f"SELECT DISTINCT chrom FROM read_parquet('{source}') ORDER BY 1").fetchall()
    ]
    files = []
    for chrom in chroms:
        target = root / "data" / f"homo_sapiens-chr{chrom}.parquet"
        con.execute(
            f"COPY (SELECT * FROM read_parquet('{source}') WHERE chrom = '{chrom}' ORDER BY row_idx) "
            f"TO '{target}' (FORMAT parquet)"
        )
        data = target.read_bytes()
        files.append(
            {
                "path": f"data/{target.name}",
                "group": "core",
                "chrom": chrom,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    con.close()
    (root / "manifest.json").write_text(json.dumps({"release_id": ENSEMBL_RELEASE, "files": files}))
    return root


def _published(hub: Any, clinvar_root: Path, ensembl_root: Path) -> None:
    hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    hub.publish(SNAPSHOT_REPO_IDS["ensembl"], ensembl_root, COMMIT_A)


def _registry_rows(root: Path, keys: dict[str, list[Any]]) -> list[dict[str, Any]]:
    """The registry's lane filter (its `services/lanes.py`), over the same files, with polars."""
    frame = pl.scan_parquet(sorted(str(p) for p in (root / "data").glob("*.parquet")))
    condition = None
    if "chrom" in keys and len(keys["chrom"]) == len(keys["start"]) > 1:
        condition = pl.any_horizontal(
            [
                pl.col("chrom")
                .cast(pl.String)
                .is_in([str(c).removeprefix("chr"), f"chr{str(c).removeprefix('chr')}"])
                & (pl.col("start") == int(s))
                for c, s in zip(keys["chrom"], keys["start"], strict=True)
            ]
        )
        keys = {k: v for k, v in keys.items() if k not in ("chrom", "start")}
    for column, values in keys.items():
        if column == "chrom":
            clause = pl.col("chrom").cast(pl.String).is_in([f for v in values for f in (str(v), f"chr{v}")])
        elif column == "start":
            clause = pl.col("start").is_in([int(v) for v in values])
        else:
            clause = pl.col(column).cast(pl.String).is_in([str(v) for v in values])
        condition = clause if condition is None else condition & clause
    return json.loads(frame.filter(condition).collect().write_json())


class _Proxy:
    """A `MockTransport` registry: it answers each lane from a directory, and records each request."""

    def __init__(self, roots: dict[str, Path], *, max_rows: int = 1000, release: str | None = None) -> None:
        self.roots = roots
        self.max_rows = max_rows
        self.release = release
        self.asked: list[tuple[str, dict[str, list[Any]]]] = []
        self.status: Callable[[httpx.Request], httpx.Response | None] = lambda request: None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        staged = self.status(request)
        if staged is not None:
            return staged
        lane, table = request.url.path.split("/")[-2:]
        keys = json.loads(request.content)["keys"]
        self.asked.append((lane, keys))
        assert sum(len(v) for v in keys.values()) <= remote.PROXY_MAX_KEY_VALUES
        rows = _registry_rows(self.roots[lane], keys)
        reply = {
            "lane": lane,
            "table": table,
            "served_from": "local",
            "rows": rows[: self.max_rows],
            "truncated": len(rows) > self.max_rows,
            "terms": None,
            "unpublished": None,
        }
        if self.release is not None:
            reply["release"] = self.release
        return httpx.Response(200, json=reply)


def _with_proxy(holder: RemoteSnapshots, proxy: Callable[[httpx.Request], httpx.Response]) -> RemoteSnapshots:
    holder._proxy = httpx.Client(transport=httpx.MockTransport(proxy))
    return holder


# ── the registration ────────────────────────────────────────────────────────────────────────────


def test_every_remote_lane_is_a_published_lane_and_the_excluded_ones_are_not_remote() -> None:
    assert set(REMOTE_LANES) <= set(SNAPSHOT_REPO_IDS) & set(LANES_BY_NAME)
    assert set(REMOTE_LANES) == {
        "ensembl",
        "clinvar",
        "constraint",
        "clinpgx",
        "cpic",
        "drug_labels",
        "opentargets",
        "civic",
        "clinvar_gkm",
    }
    assert not set(REMOTE_LANES) & {
        "mitomap",
        "strchive",
        "alphagenome_avi",
        "pharmvar",
        "pubmind",
        "ensembl_rsid_index",
    }
    assert [name for name, lane in REMOTE_LANES.items() if lane.needs_position] == ["ensembl"]
    assert {lane.name for lane in CACHE_LANES} >= set(REMOTE_LANES)


def test_table_names_collapse_the_shard_suffix_as_the_registry_does() -> None:
    assert remote.table_name("data/homo_sapiens-chr19.parquet") == "homo_sapiens"
    assert remote.table_name("data/clinvar-chrX.parquet") == "clinvar"
    assert remote.table_name("data/credible_set_members-00000.parquet") == "credible_set_members"
    assert remote.table_name("data/gnomad_constraint.parquet") == "gnomad_constraint"


# ── Hugging Face, over loopback ────────────────────────────────────────────────────────────────


def test_hf_answers_clinvar_by_rsid_with_the_rows_the_local_snapshot_holds(
    httpfs, loopback_hub, clinvar_root: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    expected = _registry_rows(clinvar_root, {"rsid": ["rs334"]})
    assert expected  # the slice holds rs334, so an empty answer cannot pass
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    release = json.loads((clinvar_root / "release.json").read_text())["dataset"]
    assert answer.rows == remote._stable(expected)
    assert answer.route == RemoteRoute("hf", release, None, COMMIT_A)


def test_an_answer_is_its_rows_and_the_route_record_never_a_copy_of_its_fields() -> None:
    """`RemoteAnswer(rows, route: RemoteRoute)`: one record of where an answer came from (a35e30f5)."""
    assert [f.name for f in dataclasses.fields(RemoteAnswer)] == ["rows", "route"]
    assert [f.name for f in dataclasses.fields(RemoteRoute)] == [
        "route",
        "release",
        "served_from",
        "revision",
        "release_unreadable",
    ]


def test_hf_opens_only_the_chromosome_file_the_manifest_attests_for_ensembl(
    httpfs, loopback_hub, ensembl_root: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], ensembl_root, COMMIT_A)
    expected = _registry_rows(ensembl_root, {"chrom": ["16"], "start": [23635706]})
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        answer = holder.lookup("ensembl", "homo_sapiens", {"chrom": ["chr16"], "start": [23635706]})
    assert answer.rows and answer.rows == remote._stable(expected)
    assert answer.route == RemoteRoute("hf", ENSEMBL_RELEASE, None, COMMIT_A)
    parquet = {path.rsplit("/", 1)[-1] for path in loopback_hub.paths() if path.endswith(".parquet")}
    assert parquet == {"homo_sapiens-chr16.parquet"}


def test_an_attested_chromosome_file_answers_only_for_its_chromosome(
    httpfs, loopback_hub, ensembl_root: Path, tmp_path: Path
) -> None:
    """The scan of an attested file filters by position alone; the chromosome is checked on the rows."""
    root = tmp_path / "mislabelled"
    (root / "data").mkdir(parents=True)
    con = duckdb.connect()
    con.execute(
        f"COPY (SELECT * FROM read_parquet('{ensembl_root}/data/*.parquet')) "
        f"TO '{root / 'data' / 'homo_sapiens-chr16.parquet'}' (FORMAT parquet)"
    )
    con.close()
    manifest = {
        "release_id": ENSEMBL_RELEASE,
        "files": [{"path": "data/homo_sapiens-chr16.parquet", "chrom": "16"}],
    }
    (root / "manifest.json").write_text(json.dumps(manifest))
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], root, COMMIT_A)
    in_the_file = _registry_rows(root, {"start": [5226773]})
    assert {row["chrom"] for row in in_the_file} == {"11"}  # the file holds a row of another chromosome there
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        answer = holder.lookup("ensembl", "homo_sapiens", {"chrom": ["16"], "start": [5226773]})
    assert answer.rows == []


def test_a_chromosome_the_manifest_attests_no_file_for_reads_the_whole_table(
    httpfs, loopback_hub, ensembl_root: Path, tmp_path: Path
) -> None:
    """Never an empty answer for a table nobody read: an unattested contig falls back to every file."""
    root = tmp_path / "partial"
    (root / "data").mkdir(parents=True)
    for parquet in (ensembl_root / "data").glob("*.parquet"):
        (root / "data" / parquet.name).write_bytes(parquet.read_bytes())
    manifest = json.loads((ensembl_root / "manifest.json").read_text())
    manifest["files"] = [f for f in manifest["files"] if f["chrom"] != "X"]
    (root / "manifest.json").write_text(json.dumps(manifest))
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], root, COMMIT_A)
    expected = _registry_rows(ensembl_root, {"chrom": ["X"], "start": [634689]})
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        answer = holder.lookup("ensembl", "homo_sapiens", {"chrom": ["chrX"], "start": [634689]})
    assert answer.rows and answer.rows == remote._stable(expected)


def test_a_chromosome_is_grouped_as_normalize_chrom_spells_it() -> None:
    assert remote._chrom_forms("chrM") == ("MT", "chrMT", "M", "chrM")
    assert remote._chrom_forms("x") == ("X", "chrX")
    keys = remote._read_keys(REMOTE_LANES["clinvar"], {"chrom": ["chr1", "1", "M"], "start": [5, 5, 7]})
    assert keys.positions == {"1": [5], "MT": [7]}


def test_a_position_prunes_row_groups_rather_than_reading_the_chromosome(
    httpfs, loopback_hub, tmp_path: Path
) -> None:
    """One position reads the footer and the row group holding it, however many row groups the file has.

    Bound integer parameters prune nothing in duckdb (measured: the whole chr19 file, 65 MB, for one
    position), so the holder renders positions as literals; this file has many row groups.
    """
    root = tmp_path / "many"
    (root / "data").mkdir(parents=True)
    target = root / "data" / "homo_sapiens-chr16.parquet"
    con = duckdb.connect()
    con.execute(
        "COPY (SELECT '16' AS chrom, (range * 10 + 1)::UINTEGER AS start, 'A' AS ref, 'G' AS alt, "
        "'rs' || range AS id FROM range(40000)) "
        f"TO '{target}' (FORMAT parquet, ROW_GROUP_SIZE 1000)"
    )
    groups = con.execute(f"SELECT count(DISTINCT row_group_id) FROM parquet_metadata('{target}')").fetchone()[
        0
    ]
    con.close()
    manifest = {"release_id": ENSEMBL_RELEASE, "files": [{"path": f"data/{target.name}", "chrom": "16"}]}
    (root / "manifest.json").write_text(json.dumps(manifest))
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        answer = holder.lookup("ensembl", "homo_sapiens", {"chrom": ["16"], "start": [123451]})
    assert [row["id"] for row in answer.rows] == ["rs12345"]
    ranged = [r for m, p, r in loopback_hub.requests if m == "GET" and r and p.endswith(".parquet")]
    assert groups >= 10 and len(ranged) <= 4, (groups, ranged)


def test_a_hub_token_reaches_the_hub_and_nowhere_else(
    httpfs, loopback_hub, clinvar_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sent on the API reads and on duckdb's file reads alike, when the Hub is the one the token is for."""
    monkeypatch.setenv("HF_TOKEN", "hf_loopback_token")
    monkeypatch.setattr(remote, "HF_BASE_URL", loopback_hub.base_url)
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    with RemoteSnapshots() as holder:
        assert holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]}).rows
    assert loopback_hub.authorization and set(loopback_hub.authorization) == {"Bearer hf_loopback_token"}


def test_an_ensembl_key_without_a_position_is_never_sent(loopback_hub, ensembl_root: Path) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], ensembl_root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder, pytest.raises(ValueError) as refused:
        holder.lookup("ensembl", "homo_sapiens", {"id": ["rs1555461597"]})
    assert "answers remotely by chrom + start only" in str(refused.value)
    assert loopback_hub.requests == []


def test_a_holder_stays_on_the_commit_it_pinned_and_a_new_holder_reads_the_new_one(
    httpfs, loopback_hub, clinvar_root: Path, tmp_path: Path
) -> None:
    """One release per route per holder: `main` moving mid-session does not move the session."""
    hub_repo = SNAPSHOT_REPO_IDS["clinvar"]
    loopback_hub.publish(hub_repo, clinvar_root, COMMIT_A)
    moved = tmp_path / "moved"
    build_snapshot(_ASSETS / "clinvar_GRCh38_slice.vcf.gz", moved)
    record = json.loads((moved / "release.json").read_text())
    record["dataset"] = "clinvar_next"
    (moved / "release.json").write_text(json.dumps(record))
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        first = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
        loopback_hub.publish(hub_repo, moved, COMMIT_B)
        second = holder.lookup("clinvar", "clinvar", {"chrom": ["11"], "start": [5227002]})
    assert (first.route.revision, second.route.revision) == (COMMIT_A, COMMIT_A)
    assert first.route.release == second.route.release != "clinvar_next"
    revision_reads = [p for p in loopback_hub.paths() if "/revision/" in p]
    assert len(revision_reads) == 1
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as fresh:
        third = fresh.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert third.route == RemoteRoute("hf", "clinvar_next", None, COMMIT_B)


def test_threads_share_one_pin_and_each_query_gets_its_own_cursor(
    httpfs, loopback_hub, clinvar_root: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    rsids = ["rs334", "rs368250686", "rs1291411884", "rs761341010"]
    answers: dict[str, RemoteAnswer] = {}
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        threads = [
            threading.Thread(
                target=lambda r=r: answers.__setitem__(r, holder.lookup("clinvar", "clinvar", {"rsid": [r]}))
            )
            for r in rsids
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        assert len(holder._pins) == 1
    for rsid in rsids:
        assert answers[rsid].rows == remote._stable(_registry_rows(clinvar_root, {"rsid": [rsid]})), rsid
        assert {row["rsid"] for row in answers[rsid].rows} == {rsid}
    assert len([p for p in loopback_hub.paths() if "/revision/" in p]) == 1


def test_a_hub_429_is_could_not_ask_naming_the_quota_window(httpfs, loopback_hub, clinvar_root: Path) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    loopback_hub.fail["clinvar-chr11.parquet"] = 429
    with (
        RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder,
        pytest.raises(SnapshotRouteUnavailable) as failed,
    ):
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert (failed.value.lane, failed.value.route) == ("clinvar", "hf")
    assert remote.HF_QUOTA_WINDOW in str(failed.value)
    assert isinstance(failed.value.__cause__, duckdb.HTTPException)
    assert not isinstance(failed.value, (duckdb.Error, httpx.HTTPError))


@pytest.mark.parametrize(
    "stage",
    ["revision_503", "file_404", "not_parquet", "closed_port", "httpfs_missing"],
)
def test_every_hub_leg_is_could_not_ask(
    stage: str, httpfs, loopback_hub, clinvar_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = SNAPSHOT_REPO_IDS["clinvar"]
    base = loopback_hub.base_url
    if stage == "revision_503":
        loopback_hub.publish(repo, clinvar_root, COMMIT_A)
        loopback_hub.fail["/revision/"] = 503
    elif stage == "file_404":
        loopback_hub.publish(repo, clinvar_root, COMMIT_A)
        loopback_hub.fail["clinvar-chr1.parquet"] = 404
    elif stage == "not_parquet":
        broken = tmp_path / "broken"
        (broken / "data").mkdir(parents=True)
        (broken / "data" / "clinvar-chr1.parquet").write_text("<html>maintenance</html>")
        loopback_hub.publish(repo, broken, COMMIT_A)
    elif stage == "closed_port":
        base = "http://127.0.0.1:9"
    else:
        real = duckdb.connect
        monkeypatch.setattr(
            remote.duckdb, "connect", lambda *a, **k: real(*a, config={"extension_directory": str(tmp_path)})
        )
        loopback_hub.publish(repo, clinvar_root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=base) as holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert failed.value.route == "hf" and failed.value.lane == "clinvar"
    if stage == "httpfs_missing":
        assert "httpfs extension is not installed here" in str(failed.value)
        assert loopback_hub.requests == []  # the extension is checked before any Hub quota is spent


def test_an_unknown_table_or_column_is_a_wrong_request(httpfs, loopback_hub, clinvar_root: Path) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        with pytest.raises(ValueError, match="has no table 'variants'"):
            holder.lookup("clinvar", "variants", {"rsid": ["rs334"]})
        with pytest.raises(ValueError, match="has no column symbol"):
            holder.lookup("clinvar", "clinvar", {"symbol": ["HBB"]})
        with pytest.raises(ValueError, match="not a key column: clin_sig"):
            holder.lookup("clinvar", "clinvar", {"clin_sig": ["pathogenic"]})
        with pytest.raises(ValueError, match="chrom and start together"):
            holder.lookup("clinvar", "clinvar", {"chrom": ["11"]})
        with pytest.raises(ValueError, match="is not read remotely"):
            holder.lookup("mitomap", "mitomap", {"gene": ["MT-ND1"]})


def test_a_closed_holder_refuses(loopback_hub) -> None:
    holder = RemoteSnapshots(hf_base_url=loopback_hub.base_url)
    holder.close()
    with pytest.raises(ValueError) as refused:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert str(refused.value) == remote.HOLDER_CLOSED == "this RemoteSnapshots is closed; open a new one"


class _Gate:
    """A proxy whose first request waits until the test opens it, so a lookup is held in flight."""

    def __init__(self, proxy: Callable[[httpx.Request], httpx.Response]) -> None:
        self.proxy = proxy
        self.entered = threading.Event()
        self.release = threading.Event()

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not self.entered.is_set():
            self.entered.set()
            assert self.release.wait(10), "the test never opened the gate"
        return self.proxy(request)


def test_close_waits_for_a_lookup_in_flight_and_refuses_one_that_starts_while_closing(
    clinvar_root: Path,
) -> None:
    """`close()` racing a lookup leaked `httpx`'s `RuntimeError` (the pm's finding, a35e30f5).

    The lookup is two proxy requests (150 rsIDs, 100 a request); `close()` arrives while the first is in
    flight. Before, it closed the client under the lookup, whose second request raised a transport type.
    Now closing takes the lock, waits for the lookup in flight to finish, and a lookup arriving while it
    closes is refused with the closed-holder error."""
    gate = _Gate(_Proxy({"clinvar": clinvar_root}))
    holder = _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), gate)
    rsids = ["rs334", *(f"rs{i}" for i in range(1, 150))]
    outcome: dict[str, Any] = {}

    def ask() -> None:
        try:
            outcome["answer"] = holder.lookup("clinvar", "clinvar", {"rsid": rsids})
        except BaseException as exc:  # the outcome is what the test asserts on, whatever its type
            outcome["error"] = exc

    asking = threading.Thread(target=ask)
    asking.start()
    assert gate.entered.wait(10)
    closing = threading.Thread(target=holder.close)
    closing.start()
    closing.join(0.2)
    assert closing.is_alive(), "close() returned with a lookup in flight"
    for _ in range(1000):  # close() sets `_closed` under the lock before it waits; never ask before it has
        with holder._lock:
            if holder._closed:
                break
        threading.Event().wait(0.01)
    assert holder._closed
    with pytest.raises(ValueError) as late:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert str(late.value) == remote.HOLDER_CLOSED
    gate.release.set()
    asking.join(10)
    closing.join(10)
    assert not asking.is_alive() and not closing.is_alive()
    assert "error" not in outcome, outcome.get("error")
    assert outcome["answer"].rows == remote._stable(_registry_rows(clinvar_root, {"rsid": rsids}))
    assert outcome["answer"].rows
    with pytest.raises(ValueError) as after:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert str(after.value) == remote.HOLDER_CLOSED


@pytest.mark.parametrize("lane", sorted(REMOTE_LANES))
def test_a_wrong_request_raises_on_every_remote_lane(lane: str, httpfs, loopback_hub, tmp_path: Path) -> None:
    """RM431's lanes as RM430's: an unknown table or column, or a closed holder, is `ValueError` (a35e30f5)."""
    root = tmp_path / lane
    (root / "data").mkdir(parents=True)
    pl.DataFrame({"chrom": ["1"], "start": [1], "gene": ["G"]}).write_parquet(root / "data" / "only.parquet")
    loopback_hub.publish(SNAPSHOT_REPO_IDS[lane], root, COMMIT_A)
    position = {"chrom": ["1"], "start": [1]}
    holder = RemoteSnapshots(hf_base_url=loopback_hub.base_url, declared_use="non_commercial")
    with holder:
        with pytest.raises(ValueError, match="has no table 'nope'"):
            holder.lookup(lane, "nope", position)
        with pytest.raises(ValueError, match="has no column variation_id"):
            holder.lookup(lane, "only", {**position, "variation_id": ["1"]})
        assert holder.lookup(lane, "only", position).rows == [{"chrom": "1", "start": 1, "gene": "G"}]
    with pytest.raises(ValueError) as closed:
        holder.lookup(lane, "only", position)
    assert str(closed.value) == remote.HOLDER_CLOSED


# ── the proxy ───────────────────────────────────────────────────────────────────────────────


def test_proxy_and_hf_answer_the_same_rows_for_the_same_keys(
    httpfs, loopback_hub, clinvar_root: Path, ensembl_root: Path
) -> None:
    """Two independent readers of one snapshot, polars on the proxy and duckdb on the Hub, agree."""
    _published(loopback_hub, clinvar_root, ensembl_root)
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})
    asked = [
        ("clinvar", "clinvar", {"rsid": ["rs334", "rs761341010"]}),
        ("clinvar", "clinvar", {"chrom": ["1", "11"], "start": [943234, 5227002]}),
        ("ensembl", "homo_sapiens", {"chrom": ["11", "X"], "start": [5226773, 634689]}),
    ]
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as by_proxy:
        proxied = [by_proxy.lookup(*a) for a in asked]
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as by_hub:
        hubbed = [by_hub.lookup(*a) for a in asked]
    for via_proxy, via_hub in zip(proxied, hubbed, strict=True):
        assert via_proxy.rows and via_proxy.rows == via_hub.rows
        assert via_proxy.route == RemoteRoute("proxy", None, "local", None)
    # Paired positions: 1:943234 and 11:5227002 only, never the cross product's 1:5227002.
    assert {(r["chrom"], r["start"]) for r in proxied[1].rows} == {("1", 943234), ("11", 5227002)}


def test_a_proxy_reply_that_states_its_release_carries_it(clinvar_root: Path) -> None:
    proxy = _Proxy({"clinvar": clinvar_root}, release="clinvar_2026-11-01")
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert answer.route == RemoteRoute("proxy", "clinvar_2026-11-01", "local", None)


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        ([True], True),
        ([False], False),
        ([None], None),
        (["false"], None),
        ([0], None),
        ([True, True], True),
        ([False, False], False),
        ([False, None], None),
        ([True, False], None),
    ],
)
def test_proxy_carries_the_stated_release_unreadable_flag(
    clinvar_root: Path, flags: list[object], expected: bool | None
) -> None:
    registry = _Proxy({"clinvar": clinvar_root})
    stated = iter(flags)

    def proxy(request: httpx.Request) -> httpx.Response:
        body = registry(request).json()
        return httpx.Response(200, json={**body, "release_unreadable": next(stated)})

    keys = {"chrom": ["1", "11"][: len(flags)], "start": [943234, 5227002][: len(flags)]}
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        answer = holder.lookup("clinvar", "clinvar", keys)
    assert answer.rows == remote._stable(_registry_rows(clinvar_root, keys))
    assert answer.route.release_unreadable is expected


@pytest.mark.parametrize("truncated", [False, True], ids=["key-limit", "row-limit"])
def test_a_position_lookup_splits_its_longest_column(clinvar_root: Path, truncated: bool) -> None:
    position = {"chrom": ["11"], "start": [5227002]}
    rows = _registry_rows(clinvar_root, position)
    ids = sorted({row["variation_id"] for row in rows})
    assert len(ids) > 1
    if truncated:
        most_for_one_id = max(sum(row["variation_id"] == value for row in rows) for value in ids)
        proxy = _Proxy({"clinvar": clinvar_root}, max_rows=most_for_one_id)
    else:
        ids.extend(f"missing{i}" for i in range(remote.PROXY_MAX_KEY_VALUES))
        proxy = _Proxy({"clinvar": clinvar_root})
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        answer = holder.lookup("clinvar", "clinvar", {**position, "variation_id": ids})
    assert answer.route.route == "proxy"
    assert answer.rows == remote._stable(rows)
    assert len(proxy.asked) > 1
    assert all(
        keys["chrom"] == position["chrom"] and keys["start"] == position["start"] for _, keys in proxy.asked
    )


def test_a_lookup_is_cut_to_the_proxys_key_limit_one_chromosome_per_request(clinvar_root: Path) -> None:
    proxy = _Proxy({"clinvar": clinvar_root})
    starts = list(range(1_000_000, 1_000_250))
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        holder.lookup("clinvar", "clinvar", {"chrom": ["1", "11"], "start": [943234, 5227002]})
        holder.lookup("clinvar", "clinvar", {"chrom": ["1"], "start": starts})
        holder.lookup("clinvar", "clinvar", {"rsid": [f"rs{i}" for i in range(1, 151)]})
    assert [keys["chrom"] for _lane, keys in proxy.asked[:2]] == [["1"], ["11"]]
    position_batches = [keys["start"] for _lane, keys in proxy.asked[2:5]]
    assert [len(b) for b in position_batches] == [99, 99, 52]
    assert [x for b in position_batches for x in b] == starts
    rsid_batches = [keys["rsid"] for _lane, keys in proxy.asked[5:]]
    assert [len(b) for b in rsid_batches] == [100, 50]


def test_a_truncated_reply_is_halved_until_it_fits(clinvar_root: Path) -> None:
    rsids = ["rs334", "rs368250686", "rs1291411884", "rs761341010"]
    whole = _registry_rows(clinvar_root, {"rsid": rsids})
    most_for_one = max(len(_registry_rows(clinvar_root, {"rsid": [r]})) for r in rsids)
    proxy = _Proxy({"clinvar": clinvar_root}, max_rows=most_for_one)
    assert len(whole) > most_for_one  # the first request really is truncated
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": rsids})
    assert answer.rows == remote._stable(whole)
    assert len(proxy.asked) > 1


def test_one_key_still_truncated_is_could_not_ask_never_absent(clinvar_root: Path) -> None:
    rows = _registry_rows(clinvar_root, {"rsid": ["rs334"]})
    assert len(rows) > 1
    proxy = _Proxy({"clinvar": clinvar_root}, max_rows=1)
    holder = _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy)
    with holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert failed.value.route == "proxy"
    assert "truncated its answer for one key (rsid='rs334')" in str(failed.value)
    assert "unchecked, not absent" in str(failed.value)


def _staged(status: int, error: str | None = None) -> Callable[[httpx.Request], httpx.Response]:
    body = {"detail": {"error": error, "errors": ["staged by the test"]}} if error else {"detail": "staged"}
    return lambda request: httpx.Response(
        status, json=body, headers={"Retry-After": "30"} if status == 429 else {}
    )


def _transport_failure(kind: type[httpx.TransportError]) -> Callable[[httpx.Request], httpx.Response]:
    def fail(request: httpx.Request) -> httpx.Response:
        raise kind("staged by the test", request=request)

    return fail


FALL_THROUGH = {
    "429": _staged(429),
    "503": _staged(503),
    "504": _staged(504),
    "404 lane_not_available": _staged(404, "lane_not_available"),
    "timeout": _transport_failure(httpx.ReadTimeout),
    "connect": _transport_failure(httpx.ConnectError),
}


@pytest.mark.parametrize("stage", sorted(FALL_THROUGH))
def test_the_proxy_falls_through_to_hf_exactly_on_the_registrys_list(
    stage: str, httpfs, loopback_hub, clinvar_root: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    with _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), FALL_THROUGH[stage]
    ) as holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert answer.route.route == "hf" and answer.route.revision == COMMIT_A
    assert answer.rows == remote._stable(_registry_rows(clinvar_root, {"rsid": ["rs334"]}))


@pytest.mark.parametrize("stage", sorted(FALL_THROUGH))
def test_with_hf_off_a_fall_through_is_could_not_ask_on_the_proxy(stage: str) -> None:
    holder = _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), FALL_THROUGH[stage])
    with holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert failed.value.route == "proxy" and "Hugging Face is off" in str(failed.value)


@pytest.mark.parametrize(
    "status,error", [(422, "unknown_key"), (422, "remote_needs_position"), (404, "unknown_table")]
)
def test_a_wrong_request_raises_and_hf_is_not_asked(status: int, error: str, loopback_hub) -> None:
    with (
        _with_proxy(
            RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _staged(status, error)
        ) as holder,
        pytest.raises(ValueError) as refused,
    ):
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert f"({status} {error})" in str(refused.value)
    assert loopback_hub.requests == []


@pytest.mark.parametrize("status", [500, 502, 410, 401])
def test_a_status_off_the_list_is_could_not_ask_on_the_proxy_without_falling_through(
    status: int, loopback_hub
) -> None:
    with (
        _with_proxy(
            RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _staged(status)
        ) as holder,
        pytest.raises(SnapshotRouteUnavailable) as failed,
    ):
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert failed.value.route == "proxy" and f"HTTP {status}" in str(failed.value)
    assert loopback_hub.requests == []
    assert could_not_ask_reason(failed.value) == ("retired" if status == 410 else "unreachable")


@pytest.mark.parametrize(
    ("lane", "table", "column"),
    [
        (lane, table, column)
        for lane, spec in REMOTE_LANES.items()
        for table, columns in spec.compares.items()
        for column, compare in columns.items()
        if not compare.cell_exact
    ],
)
def test_a_proxy_without_compares_cannot_answer_a_folded_key_with_hf_off(
    lane: str, table: str, column: str
) -> None:
    asked: list[dict[str, list[str]]] = []

    def proxy(request: httpx.Request) -> httpx.Response:
        asked.append(json.loads(request.content)["keys"])
        return httpx.Response(200, json={"lane": lane, "table": table, "rows": [], "truncated": False})

    snapshots = RemoteSnapshots(proxy_url=PROXY, huggingface=False, declared_use="non_commercial")
    with _with_proxy(snapshots, proxy) as holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup(lane, table, {column: [" BRCA1 "]})
    needed = REMOTE_LANES[lane].compare(table, column).described
    assert asked == [{column: ["brca1"]}]
    assert failed.value.route == "proxy"
    assert failed.value.cause == (
        f"{lane}/{table} requires {column} compared {needed}, but the proxy stated no compare for this column "
        "(as on a pre-0.35 registry), and Hugging Face is off"
    )


@pytest.mark.parametrize(
    ("compares", "said"),
    [
        ({"rsid": "by gene_key"}, "stated no compare for this column (as on a pre-0.35 registry)"),
        ({"gene": "by gene_key "}, "said 'by gene_key '"),
        ({"gene": "case-insensitively"}, "said 'case-insensitively'"),
        ({"gene": False}, "said False"),
        ("by gene_key", "stated no compare for this column (as on a pre-0.35 registry)"),
    ],
)
def test_the_proxy_must_state_the_needed_compare_for_the_asked_column(compares: object, said: str) -> None:
    body = {"lane": "civic", "table": "civic", "rows": [], "truncated": False, "compares": compares}
    snapshots = RemoteSnapshots(proxy_url=PROXY, huggingface=False)
    with (
        _with_proxy(snapshots, lambda r: httpx.Response(200, json=body)) as holder,
        pytest.raises(SnapshotRouteUnavailable) as failed,
    ):
        holder.lookup("civic", "civic", {"gene": ["BRCA1"]})
    assert failed.value.route == "proxy"
    assert failed.value.cause == (
        f"civic/civic requires gene compared by gene_key, but the proxy {said}, and Hugging Face is off"
    )


def test_no_route_configured_is_could_not_ask_and_asks_nothing() -> None:
    with RemoteSnapshots(huggingface=False) as holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert failed.value.route is None
    assert (
        str(failed.value)
        == "clinvar: no remote route was asked: no proxy is configured and Hugging Face is off"
    )


def test_the_proxy_is_read_from_the_environment_only_when_not_given(monkeypatch: pytest.MonkeyPatch) -> None:
    assert RemoteSnapshots().proxy_url is None
    monkeypatch.setenv(remote.PROXY_URL_VAR, "http://127.0.0.1:8")
    with RemoteSnapshots() as from_env, RemoteSnapshots(proxy_url="http://127.0.0.1:7") as given:
        assert (from_env.proxy_url, given.proxy_url) == ("http://127.0.0.1:8", "http://127.0.0.1:7")


def test_a_proxy_token_is_sent_as_a_bearer_and_a_hub_token_never_leaves_for_another_host(
    monkeypatch: pytest.MonkeyPatch, clinvar_root: Path, loopback_hub
) -> None:
    monkeypatch.setenv("HF_TOKEN", "hf_secret")
    seen: list[str | None] = []

    def proxy(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("Authorization"))
        return _Proxy({"clinvar": clinvar_root})(request)

    holder = RemoteSnapshots(proxy_url=PROXY, proxy_token="p-token", hf_base_url=loopback_hub.base_url)
    holder._proxy.close()
    holder._proxy = httpx.Client(transport=httpx.MockTransport(proxy), headers=holder._proxy.headers)
    with holder:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
        assert holder._hf_token is None and "Authorization" not in holder._hub.headers
    assert seen == ["Bearer p-token"]
    with RemoteSnapshots() as default_hub:
        assert default_hub._hf_token == "hf_secret"


# ── the licence gate ───────────────────────────────────────────────────────────────────────────


def test_a_gated_lane_is_skipped_under_an_unstated_use_and_nothing_is_asked(loopback_hub) -> None:
    asked: list[httpx.Request] = []
    with (
        _with_proxy(
            RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url),
            lambda request: asked.append(request) or httpx.Response(200, json={"rows": []}),
        ) as holder,
        pytest.raises(SnapshotRouteUnavailable) as skipped,
    ):
        holder.lookup("clinpgx", "annotations", {"rsid": ["rs4244285"]})
    assert skipped.value.route is None and "forbids sale and no use was declared" in skipped.value.cause
    assert asked == [] and loopback_hub.requests == []


@pytest.mark.parametrize("use", ["commercial", "unstated"])
def test_remote_cpic_gates_only_definitions(use: str) -> None:
    with RemoteSnapshots(huggingface=False, declared_use=use) as holder:
        for table in remote.REMOTE_LANES["cpic"].compares:
            if table == "allele_definitions":
                error = LicenseRefusal if use == "commercial" else SnapshotRouteUnavailable
                with pytest.raises(error, match="forbid"):
                    holder.lookup("cpic", table, {"gene": ["CYP2C19"]})
            else:
                with pytest.raises(SnapshotRouteUnavailable, match="Hugging Face is off"):
                    holder.lookup("cpic", table, {"gene": ["CYP2C19"]})


def test_a_declared_non_commercial_use_reads_a_gated_lane(httpfs, loopback_hub, tmp_path: Path) -> None:
    root = tmp_path / "cpic"
    (root / "data").mkdir(parents=True)
    pl.DataFrame({"gene": ["CYP2C19", "CYP2D6"], "chrom": ["10", "22"]}).write_parquet(
        root / "data" / "genes.parquet"
    )
    loopback_hub.publish(SNAPSHOT_REPO_IDS["cpic"], root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url, declared_use="non_commercial") as holder:
        answer = holder.lookup("cpic", "genes", {"gene": ["CYP2C19"]})
    assert answer.rows == [{"gene": "CYP2C19", "chrom": "10"}] and answer.route.release is None


def test_a_lane_whose_registry_entry_states_no_terms_is_not_gated() -> None:
    """The rebuild gate's reading of `terms=None`, so ClinVar reads under an unstated use."""
    assert LANES_BY_NAME["clinvar"].terms is None
    with RemoteSnapshots(huggingface=False) as holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert "Hugging Face is off" in str(failed.value)  # past the gate: it was the routes that were missing


# ── `lookup_variant` with a holder ─────────────────────────────────────────────────────────────


class _Eutils:
    """dbSNP that knows nothing: the currency leg runs and asks no network."""

    def esummary(self, db: str, ids: list[str]) -> dict:
        return {}

    def close(self) -> None:
        pass


class _Ensembl:
    """Live Ensembl REST, recording what it was asked, answering nothing."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def resolve_rsid(self, rsid: str) -> tuple[list[dict] | None, str | None]:
        self.asked.append(rsid)
        return [], "ensembl-rest"

    def close(self) -> None:
        pass


def _ask(tmp_path: Path, holder: RemoteSnapshots | None, **question: Any):
    """`lookup_variant` on a box with no local snapshot, live legs stubbed, `holder` as `snapshots`."""
    nowhere = tmp_path / "no-snapshot-here"
    ensembl = _Ensembl()
    clients = LookupClients(eutils=_Eutils(), ensembl=ensembl, snapshots=holder)
    hint = lookup_variant(ensembl_cache=nowhere, clinvar_cache=nowhere, clients=clients, **question)
    return hint, ensembl


def test_without_a_holder_nothing_is_read_remotely(no_ambient_caches, loopback_hub, tmp_path: Path) -> None:
    hint, _ensembl = _ask(tmp_path, None, rsid="rs334", chrom="11", start=5227002)
    assert hint.routes is None and loopback_hub.requests == []
    assert LookupClients().snapshots is None


def test_offline_with_a_holder_reads_nothing_remotely(
    no_ambient_caches, loopback_hub, tmp_path: Path
) -> None:
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        hint = lookup_variant(
            rsid="rs334",
            chrom="11",
            start=5227002,
            offline=True,
            ensembl_cache=tmp_path / "none",
            clinvar_cache=tmp_path / "none",
            clients=LookupClients(snapshots=holder),
        )
    assert hint.routes is None and loopback_hub.requests == []


def test_a_position_is_answered_from_hf_as_the_local_snapshots_answer_it(
    httpfs, no_ambient_caches, loopback_hub, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    """Same rows, same reader SQL: the remote answer is the local reader's answer, and says its route."""
    _published(loopback_hub, clinvar_root, ensembl_root)
    position = ("16", 23635706, None, None)
    local = resolver.lookup_loci(ensembl_root, [], [position])[1]
    assert local[position]  # the slice holds rsIDs there, so an empty answer cannot pass
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        hint, _ensembl = _ask(tmp_path, holder, chrom="16", start=23635706)
    assert hint.rsid_candidates == local[position]
    assert hint.routes["ensembl"] == RemoteRoute("hf", ENSEMBL_RELEASE, None, COMMIT_A)
    assert "ensembl" in hint.checked and "ensembl" not in hint.snapshots


def test_an_rsid_is_answered_by_clinvar_remotely_with_its_clinical_calls_and_live_ensembl_is_not_asked(
    httpfs, no_ambient_caches, loopback_hub, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    _published(loopback_hub, clinvar_root, ensembl_root)
    local_loci = clinvar.lookup_loci(clinvar_root, ["rs334"], [])[0]["rs334"]
    alleles = [
        (lo["chrom"], int(lo["start"]), lo["ref"], a) for lo in local_loci for a in lo["alts"].split(",")
    ]
    local_calls = [
        record for records in clinvar.lookup_clin_sig(clinvar_root, alleles).values() for record in records
    ]
    assert local_loci and local_calls
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        hint, ensembl = _ask(tmp_path, holder, rsid="rs334")
    assert hint.loci == local_loci and hint.clin_sig == local_calls
    assert ensembl.asked == []  # the remote snapshot answered, so live REST was not needed
    release = json.loads((clinvar_root / "release.json").read_text())["dataset"]
    assert hint.routes == {"clinvar": RemoteRoute("hf", release, None, COMMIT_A)}
    messages = [f.message for f in hint.findings]
    assert (
        "ensembl: no local snapshot, and an rsID alone is never asked remotely (it needs chrom + start)"
        in messages
    )


def test_an_rsid_the_remote_snapshot_lacks_is_named_as_that_snapshots_miss(
    httpfs, no_ambient_caches, loopback_hub, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    _published(loopback_hub, clinvar_root, ensembl_root)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        hint, ensembl = _ask(tmp_path, holder, rsid="rs999999999")
    release = json.loads((clinvar_root / "release.json").read_text())["dataset"]
    assert f"rs999999999: not in the ClinVar snapshot read over hf (release {release})" in [
        f.message for f in hint.findings
    ]
    assert ensembl.asked == [
        "rs999999999"
    ]  # the remote miss falls through to live REST, as a local miss does


def test_the_proxy_answers_a_lookup_and_its_route_says_so(
    no_ambient_caches, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        hint, _ensembl = _ask(tmp_path, holder, rsid="rs334")
    assert hint.loci == clinvar.lookup_loci(clinvar_root, ["rs334"], [])[0]["rs334"]
    assert hint.routes == {"clinvar": RemoteRoute("proxy", None, "local", None)}


def test_two_hf_clinvar_reads_serve_placement_candidates_and_clinical_calls(
    no_ambient_caches,
    clinvar_root: Path,
    ensembl_root: Path,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The rsID and position ask different questions. An intersection would lose both answers.
    question = {"rsid": "rs334", "chrom": "1", "start": 943234}
    expected = lookup_variant(
        offline=True, ensembl_cache=ensembl_root, clinvar_cache=clinvar_root, **question
    )
    assert expected.loci and expected.rsid_candidates and expected.clin_sig
    with RemoteSnapshots() as holder, caplog.at_level(logging.INFO):
        # Give the Hub reader the pinned files on disk so the real query runs without a socket.
        for lane, root in (("clinvar", clinvar_root), ("ensembl", ensembl_root)):
            files = tuple(str(p.relative_to(root)) for p in root.glob("data/*.parquet"))
            holder._pins[lane] = remote._Pin(str(root), COMMIT_A, files, None, {}, duckdb.connect())
        monkeypatch.setattr(holder, "_file_url", lambda pin, path: str(Path(pin.repo) / path))
        hint, _ensembl = _ask(tmp_path, holder, **question)
    assert (hint.loci, hint.rsid_candidates, hint.clin_sig) == (
        expected.loci,
        expected.rsid_candidates,
        expected.clin_sig,
    )
    # One read by rsID and one by position, the latter also serving the clinical calls (RM462): the
    # unchanged code asked a third time for them.
    answers = [line for line in _remote_log(caplog) if line.startswith("clinvar/clinvar:")]
    assert len(answers) == 2


@pytest.mark.parametrize(
    ("rsid", "chrom", "start"),
    [("rs334", "11", 5227002), ("rs368250686", "1", 943234)],
    ids=["same-position", "distinct-positions"],
)
def test_the_proxy_position_reply_also_answers_clinical_calls(
    no_ambient_caches,
    clinvar_root: Path,
    ensembl_root: Path,
    tmp_path: Path,
    rsid: str,
    chrom: str,
    start: int,
) -> None:
    question = {"rsid": rsid, "chrom": chrom, "start": start}
    expected = lookup_variant(
        offline=True, ensembl_cache=ensembl_root, clinvar_cache=clinvar_root, **question
    )
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        hint, _ensembl = _ask(tmp_path, holder, **question)
    assert expected.loci and expected.rsid_candidates and expected.clin_sig
    assert (hint.loci, hint.rsid_candidates, hint.clin_sig) == (
        expected.loci,
        expected.rsid_candidates,
        expected.clin_sig,
    )
    positions = [keys for lane, keys in proxy.asked if lane == "clinvar" and "start" in keys]
    assert len(positions) == 1


def test_the_remote_ensembl_link_withholds_the_rsids_placement_and_clinvar_is_asked(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    """Review round 2, G, as decided (RM431, ask 4): Ensembl is asked remotely by position only, and a read bounded
    to one position cannot say every locus a multi-place rsID has. So even when its rows there name the rsID, the
    remote Ensembl link places nothing, and the next link, ClinVar, is asked and places it."""
    ensembl_root = tmp_path / "ensembl"
    (ensembl_root / "data").mkdir(parents=True)
    pl.DataFrame(
        {"chrom": ["11"], "start": [5227002], "ref": ["T"], "alt": ["A"], "id": ["rs334"], "row_idx": [0]},
        schema_overrides={"start": pl.UInt32, "row_idx": pl.UInt32},
    ).write_parquet(ensembl_root / "data" / "homo_sapiens-chr11.parquet")
    position = {"chrom": ["11"], "start": [5227002]}
    assert [row["id"] for row in _registry_rows(ensembl_root, position)] == ["rs334"], (
        "Ensembl's rows name it"
    )
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})

    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        hint, _ensembl = _ask(tmp_path, holder, rsid="rs334", chrom="11", start=5227002)

    assert [keys for lane, keys in proxy.asked if lane == "ensembl"] == [position], "by position only"
    assert {"rsid": ["rs334"]} in [keys for lane, keys in proxy.asked if lane == "clinvar"]
    assert set(hint.routes or {}) == {"ensembl", "clinvar"}
    assert hint.loci == clinvar.lookup_loci(clinvar_root, ["rs334"], [])[0]["rs334"], "ClinVar places it"
    assert "rs334" in hint.rsid_candidates, "Ensembl's rows still name the rsID at the position asked"


def test_two_routes_in_one_lookup_are_both_said(
    httpfs, no_ambient_caches, loopback_hub, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    """A 429 after the first request sends the rest of the lookup to Hugging Face: each answer keeps its route."""
    _published(loopback_hub, clinvar_root, ensembl_root)
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})
    proxy.status = lambda request: _staged(429)(request) if len(proxy.asked) >= 1 else None
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), proxy) as holder:
        hint, _ensembl = _ask(tmp_path, holder, rsid="rs334")
    assert hint.routes["clinvar"].route == "proxy"
    said = [f.message for f in hint.findings if "answered over two routes" in f.message]
    assert said == [
        f"clinvar answered over two routes in one lookup: {hint.routes['clinvar']} and "
        f"{RemoteRoute('hf', json.loads((clinvar_root / 'release.json').read_text())['dataset'], None, COMMIT_A)}"
    ]


def test_a_remote_snapshot_that_could_not_be_asked_is_unchecked_never_empty(
    httpfs, no_ambient_caches, loopback_hub, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    _published(loopback_hub, clinvar_root, ensembl_root)
    loopback_hub.fail["/revision/"] = 503
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder:
        hint, ensembl = _ask(tmp_path, holder, chrom="16", start=23635706)
    unchecked = [f for f in hint.findings if "could not be asked remotely" in f.message]
    assert {f.message.split(":", 1)[0] for f in unchecked} == {"ensembl", "clinvar"}
    assert all(f.level == "warning" and "unchecked rather than empty" in f.message for f in unchecked)
    assert hint.routes is None and hint.rsid_candidates == []


def _renamed_repo(root: Path) -> Path:
    """A repo whose payload no longer has the table a link asks for (`variants`, not the link's own)."""
    (root / "data").mkdir(parents=True)
    pl.DataFrame({"chrom": ["16"], "start": [1], "id": ["rs1"]}).write_parquet(
        root / "data" / "variants.parquet"
    )
    return root


def _columnless_repo(root: Path) -> Path:
    """A repo whose `clinvar` table has a position but no `rsid` column for the link's rsID key."""
    (root / "data").mkdir(parents=True)
    pl.DataFrame({"chrom": ["11"], "start": [5227002], "ref": ["T"], "alt": ["A"]}).write_parquet(
        root / "data" / "clinvar.parquet"
    )
    return root


def test_an_unknown_table_raises_out_of_lookup_variant_never_an_unchecked_finding(
    httpfs, no_ambient_caches, loopback_hub, tmp_path: Path
) -> None:
    """A wrong request is a wrong request on every route (the pm, a35e30f5 reading 5): it raises.

    An `unchecked` finding would hide a caller's or our own defect as an outage."""
    root = _renamed_repo(tmp_path / "renamed")
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], root, COMMIT_A)
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], root, COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder, pytest.raises(ValueError) as wrong:
        _ask(tmp_path, holder, chrom="16", start=23635706)
    assert "has no table 'homo_sapiens'" in str(wrong.value)
    assert not isinstance(wrong.value, SnapshotRouteUnavailable)


def test_an_unknown_column_raises_out_of_lookup_variant(
    httpfs, no_ambient_caches, loopback_hub, tmp_path: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], _columnless_repo(tmp_path / "columnless"), COMMIT_A)
    with RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder, pytest.raises(ValueError) as wrong:
        _ask(tmp_path, holder, rsid="rs334")
    assert "clinvar/clinvar has no column rsid" in str(wrong.value)


@pytest.mark.parametrize(
    "status,error", [(422, "unknown_key"), (422, "remote_needs_position"), (404, "unknown_table")]
)
def test_a_proxy_refusing_a_request_as_wrong_raises_out_of_lookup_variant(
    status: int, error: str, no_ambient_caches, loopback_hub, tmp_path: Path
) -> None:
    holder = _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _staged(status, error)
    )
    with holder, pytest.raises(ValueError) as wrong:
        _ask(tmp_path, holder, rsid="rs334")
    assert f"({status} {error})" in str(wrong.value)
    assert loopback_hub.requests == []


def test_a_closed_holder_raises_out_of_lookup_variant(
    no_ambient_caches, loopback_hub, tmp_path: Path
) -> None:
    holder = RemoteSnapshots(hf_base_url=loopback_hub.base_url)
    holder.close()
    with pytest.raises(ValueError) as wrong:
        _ask(tmp_path, holder, rsid="rs334")
    assert str(wrong.value) == remote.HOLDER_CLOSED
    assert loopback_hub.requests == []


#: The two `try` blocks in `lookup.py` that read a snapshot locally or remotely, by enclosing function.
_SNAPSHOT_READING_TRIES = {"_lookup_from_cache", "_lookup_clin_sig"}


def _handler_order_faults(source: str) -> tuple[set[str], list[str]]:
    """Every function holding a `try` that catches both types, and each one where `duckdb.Error` comes first."""
    seen: set[str] = set()
    faults: list[str] = []
    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        for node in ast.walk(function):
            if not isinstance(node, ast.Try):
                continue
            # A handler's position is its index; a tuple handler (`except (A, B):`) names each member there.
            names = [
                ast.unparse(member)
                for handler in node.handlers
                if handler.type is not None
                for member in (handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type])
            ]
            if "SnapshotRouteUnavailable" in names and "duckdb.Error" in names:
                seen.add(function.name)
                if names.index("duckdb.Error") < names.index("SnapshotRouteUnavailable"):
                    faults.append(function.name)
    return seen, faults


def test_lookup_catches_a_remote_route_before_a_duckdb_error() -> None:
    """`@client-exception-contract`: the could-not-ask arm sits first wherever both are caught."""
    seen, faults = _handler_order_faults(Path(lookup_module.__file__).read_text(encoding="utf-8"))
    assert seen == _SNAPSHOT_READING_TRIES and faults == []
    reversed_order = (
        "def _leg():\n    try:\n        pass\n    except duckdb.Error:\n        pass\n"
        "    except SnapshotRouteUnavailable:\n        pass\n"
    )
    assert _handler_order_faults(reversed_order) == ({"_leg"}, ["_leg"])


def test_nothing_in_the_package_builds_a_holder_lazily() -> None:
    """No leg fills `snapshots` through `ensure`: a holder built behind the caller's back is remote reads turned on."""
    package = Path(lookup_module.__file__).resolve().parent
    lazily = [
        f"{path.name}:{node.lineno}"
        for path in sorted(package.rglob("*.py"))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "ensure"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == "snapshots"
    ]
    assert lazily == []


# ── one strict model for the proxy's reply (review round 1, item 1) ────────────────────────────────


def _well_formed(lane: str, table: str) -> dict[str, Any]:
    return {"lane": lane, "table": table, "served_from": "local", "rows": [], "truncated": False}


#: A 200 that is not the lane reply the registry documents (its § 46–47 shape), each malformed one way.
MALFORMED_REPLIES: dict[str, Callable[[str, str], dict[str, Any]]] = {
    "no truncated": lambda lane, table: {
        k: v for k, v in _well_formed(lane, table).items() if k != "truncated"
    },
    "truncated as text": lambda lane, table: {**_well_formed(lane, table), "truncated": "false"},
    "no rows": lambda lane, table: {k: v for k, v in _well_formed(lane, table).items() if k != "rows"},
    "a row not an object": lambda lane, table: {**_well_formed(lane, table), "rows": [{"chrom": "1"}, None]},
    "a row a string": lambda lane, table: {**_well_formed(lane, table), "rows": ["chrom=1"]},
    "another lane": lambda lane, table: {**_well_formed(lane, table), "lane": f"{lane}_other"},
    "another table": lambda lane, table: {**_well_formed(lane, table), "table": f"{table}_other"},
    "no lane": lambda lane, table: {k: v for k, v in _well_formed(lane, table).items() if k != "lane"},
}


@pytest.mark.parametrize("fault", sorted(MALFORMED_REPLIES))
@pytest.mark.parametrize("lane", sorted(REMOTE_LANES))
def test_a_malformed_proxy_reply_is_could_not_ask_on_every_lane(lane: str, fault: str) -> None:
    """Walked over `REMOTE_LANES`: a 200 that is not the documented lane reply is could-not-ask on the proxy,
    with no fall-through, never a whole answer and never an `AttributeError` later (`@client-exception-contract`,
    the fourth leg). A position key is one every lane sends the proxy, so each lane's proxy really is asked."""
    asked: list[str] = []

    def proxy(request: httpx.Request) -> httpx.Response:
        _lane, table = request.url.path.split("/")[-2:]
        asked.append(table)
        return httpx.Response(200, json=MALFORMED_REPLIES[fault](_lane, table))

    holder = _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, huggingface=False, declared_use="non_commercial"), proxy
    )
    with holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup(lane, "t", {"chrom": ["1"], "start": [100]})
    assert asked == ["t"], "the proxy was asked, once"
    assert failed.value.route == "proxy" and not failed.value._falls_through
    assert str(failed.value).startswith(
        f"{lane}: the registry's proxy could not be asked: a 200 that is not "
    )
    if fault in ("another lane", "another table"):
        answered = f"{lane}_other/t" if fault == "another lane" else f"{lane}/t_other"
        assert str(failed.value).endswith(
            f"a 200 that is not the reply asked for: it answers {answered}, not {lane}/t"
        )
    else:
        assert "a 200 that is not a lane reply (" in str(failed.value)


def test_provenance_of_another_kind_is_withheld_never_a_malformed_reply() -> None:
    """`release`, `revision` and `served_from` only say where the rows came from: a kind the client does not read
    costs that field (withheld, `None`), never the route (review round 1, the code review of item 1)."""
    reply = {
        **_well_formed("clinvar", "clinvar"),
        "rows": [{"rsid": "rs334"}],
        "release": 7,
        "revision": {"a": 1},
    }
    holder = _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, huggingface=False), lambda r: httpx.Response(200, json=reply)
    )
    with holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert answer.rows == [{"rsid": "rs334"}] and answer.route == RemoteRoute("proxy", None, "local", None)


def test_a_well_formed_reply_with_extra_fields_is_read() -> None:
    """Strict on what the client reads, never on what it does not: a field the registry adds later is ignored."""
    reply = {**_well_formed("clinvar", "clinvar"), "rows": [{"rsid": "rs334"}], "added_later": {"x": 1}}
    holder = _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, huggingface=False), lambda r: httpx.Response(200, json=reply)
    )
    with holder:
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert answer.rows == [{"rsid": "rs334"}] and answer.route == RemoteRoute("proxy", None, "local", None)


@pytest.mark.parametrize("question", [{"chrom": "16", "start": 23635706}, {"rsid": "rs334"}])
def test_a_proxy_row_that_is_not_an_object_is_a_finding_out_of_lookup_variant(
    no_ambient_caches, tmp_path: Path, question: dict[str, Any]
) -> None:
    """Ensembl and ClinVar through `lookup_variant`: a non-object row used to raise `AttributeError` out of the
    reader's rows connection, past the handlers; it is now a could-not-ask finding."""

    def proxy(request: httpx.Request) -> httpx.Response:
        _lane, table = request.url.path.split("/")[-2:]
        return httpx.Response(200, json={**_well_formed(_lane, table), "rows": [None]})

    holder = _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy)
    with holder:
        hint, _ensembl = _ask(tmp_path, holder, **question)
    said = [f.message for f in hint.findings if f.level == "warning"]
    assert any(
        "could not be asked remotely, so its answer is unchecked rather than empty" in m for m in said
    ), said


# ── a request over the proxy's own limit goes to the next route (review round 1, item 6) ──────────


def _never(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"the proxy was asked {request.url}")


#: Whichever column is split, the other columns fill the proxy's limit.
OVER_THE_LIMIT = {
    "chrom": ["1"],
    "start": list(range(remote.PROXY_MAX_KEY_VALUES)),
    "id": [f"x{i}" for i in range(remote.PROXY_MAX_KEY_VALUES)],
}


@pytest.mark.parametrize("lane", sorted(REMOTE_LANES))
def test_a_request_over_the_proxys_limit_skips_it_and_is_never_a_wrong_request(lane: str) -> None:
    """The limit is the proxy's alone, so a request it cannot carry is not wrong on every route: Hugging Face is
    asked; with Hugging Face off that is could-not-ask, saying why, never `ValueError`."""
    holder = _with_proxy(
        RemoteSnapshots(proxy_url=PROXY, huggingface=False, declared_use="non_commercial"), _never
    )
    with holder, pytest.raises(SnapshotRouteUnavailable) as failed:
        holder.lookup(lane, "t", OVER_THE_LIMIT)
    assert failed.value.route is None
    fixed = len(OVER_THE_LIMIT["id"]) + len(OVER_THE_LIMIT["chrom"])
    assert str(failed.value) == (
        f"{lane}: no remote route was asked: the registry's proxy answers at most "
        f"{remote.PROXY_MAX_KEY_VALUES} key values a request, and {fixed} besides 'start' leave no room, "
        "so the proxy is not asked, and Hugging Face is off"
    )


def test_a_request_over_the_proxys_limit_is_answered_by_hugging_face(
    httpfs, loopback_hub, clinvar_root: Path
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    held = sorted({str(row["variation_id"]) for row in _registry_rows(clinvar_root, {"rsid": ["rs334"]})})
    rsids = ["rs334", *(f"rs{900000000 + i}" for i in range(99))]
    keys = {"rsid": rsids, "variation_id": [*held, *(f"x{i}" for i in range(100 - len(held)))]}
    expected = _registry_rows(clinvar_root, keys)
    assert expected, "rs334's own variation is among the keys, so an empty answer cannot pass"
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _never) as holder:
        answer = holder.lookup("clinvar", "clinvar", keys)
    assert answer.route.route == "hf" and answer.rows == remote._stable(expected)


# ── the holder's log lines and the clinical call's finding, pinned (review round 1, item 2) ───────


def _remote_log(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "just_dna_enricher.remote"]


def test_the_holders_log_says_why_the_hub_was_asked_where_it_pinned_and_what_answered(
    httpfs, loopback_hub, clinvar_root: Path, caplog: pytest.LogCaptureFixture
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    release = json.loads((clinvar_root / "release.json").read_text())["dataset"]
    with (
        caplog.at_level(logging.INFO, logger="just_dna_enricher.remote"),
        _with_proxy(
            RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _staged(503)
        ) as holder,
    ):
        answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})
    assert _remote_log(caplog) == [
        "clinvar: the proxy could not answer (HTTP 503); asking Hugging Face next",
        f"clinvar: pinned {SNAPSHOT_REPO_IDS['clinvar']} at revision {COMMIT_A}, release {release}",
        f"clinvar/clinvar: {len(answer.rows)} row(s) over hf, release {release}, served_from None, "
        f"revision {COMMIT_A}",
    ]


def test_a_request_over_the_limit_logs_that_the_proxy_is_passed_over(
    httpfs, loopback_hub, clinvar_root: Path, caplog: pytest.LogCaptureFixture
) -> None:
    loopback_hub.publish(SNAPSHOT_REPO_IDS["clinvar"], clinvar_root, COMMIT_A)
    keys = {"rsid": [f"rs{i}" for i in range(1, 101)], "variation_id": [str(i) for i in range(1, 101)]}
    with (
        caplog.at_level(logging.INFO, logger="just_dna_enricher.remote"),
        _with_proxy(RemoteSnapshots(proxy_url=PROXY, hf_base_url=loopback_hub.base_url), _never) as holder,
    ):
        holder.lookup("clinvar", "clinvar", keys)
    assert _remote_log(caplog)[0] == (
        "clinvar: the registry's proxy answers at most 100 key values a request, and 100 besides "
        "'variation_id' leave no room, so the proxy is not asked; asking Hugging Face"
    )


def test_two_proxy_replies_stating_two_releases_withhold_it_and_say_so(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """One lookup cut into two requests, answered at two releases: neither is the answer's, and the log says both."""
    releases = iter(["clinvar_2026-11-01", "clinvar_2026-11-08"])

    def proxy(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_well_formed("clinvar", "clinvar"), "release": next(releases)})

    rsids = [f"rs{i}" for i in range(1, remote.PROXY_MAX_KEY_VALUES + 2)]
    with (
        caplog.at_level(logging.WARNING, logger="just_dna_enricher.remote"),
        _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder,
    ):
        answer = holder.lookup("clinvar", "clinvar", {"rsid": rsids})
    assert answer.route.release is None
    assert _remote_log(caplog) == [
        "clinvar: the proxy's replies to one lookup state 2 releases (clinvar_2026-11-01, clinvar_2026-11-08); withheld"
    ]


@pytest.mark.parametrize(
    ("stated", "served_from"),
    [
        (["local", None], None),
        (["local", "remote:just-dna-seq/clinvar"], "local, remote:just-dna-seq/clinvar"),
        (["remote:just-dna-seq/clinvar", "local"], "local, remote:just-dna-seq/clinvar"),
        (["local", "local"], "local"),
    ],
    ids=["one unstated", "two stated", "two stated, other order", "one place"],
)
def test_served_from_is_withheld_when_a_reply_leaves_it_unstated_and_joined_when_all_state_it(
    caplog: pytest.LogCaptureFixture, stated: list[str | None], served_from: str | None
) -> None:
    """Review round 2, F, as the pm placed it (dfd94ccf): a reply stating none is the unknown arm, so `local` beside
    it is no answer (it was `local`). Where every reply states its place and they differ, both served the answer, so
    the places are joined in sorted order: a set of places is true where a single release is not. Nothing is said."""
    replies = iter(stated)

    def proxy(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={**_well_formed("clinvar", "clinvar"), "served_from": next(replies)})

    rsids = [f"rs{i}" for i in range(1, remote.PROXY_MAX_KEY_VALUES + 2)]
    with (
        caplog.at_level(logging.WARNING, logger="just_dna_enricher.remote"),
        _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder,
    ):
        answer = holder.lookup("clinvar", "clinvar", {"rsid": rsids})
    assert answer.route == RemoteRoute("proxy", None, served_from, None)
    assert _remote_log(caplog) == []


def test_an_unreadable_hub_manifest_attests_no_file_and_says_so(
    httpfs, loopback_hub, ensembl_root: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """The lookup still answers, over the whole table: the warning is the only sign the manifest was dropped."""
    broken = tmp_path / "ensembl"
    shutil.copytree(ensembl_root, broken)
    (broken / "manifest.json").write_text("{ not json", encoding="utf-8")
    loopback_hub.publish(SNAPSHOT_REPO_IDS["ensembl"], broken, COMMIT_A)
    with (
        caplog.at_level(logging.WARNING, logger="just_dna_enricher.remote"),
        RemoteSnapshots(hf_base_url=loopback_hub.base_url) as holder,
    ):
        answer = holder.lookup("ensembl", "homo_sapiens", {"chrom": ["16"], "start": [23635706]})
    assert answer.rows, "the slice holds rows there, read over the whole table"
    assert _remote_log(caplog) == [
        f"ensembl: {SNAPSHOT_REPO_IDS['ensembl']}@{COMMIT_A}/manifest.json could not be read; it attests no file"
    ]


def test_a_clinical_call_that_could_not_be_asked_remotely_is_a_finding_naming_it(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    """The rsID resolves over the proxy's ClinVar, and ClinVar's own call at its alleles (asked by position)
    could not be asked: a `clin_sig` finding, never an empty call."""
    proxy = _Proxy({"clinvar": clinvar_root})
    proxy.status = lambda request: (
        httpx.Response(500, text="staged by the test")
        if "chrom" in json.loads(request.content)["keys"]
        else None
    )
    holder = _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy)
    with holder:
        hint, _ensembl = _ask(tmp_path, holder, rsid="rs334")
    assert hint.loci, "the rsID resolved remotely, so ClinVar's call was asked"
    said = [f.message for f in hint.findings if f.column == "clin_sig" and f.level == "warning"]
    assert any(
        m.startswith(
            "ClinVar could not be asked remotely, clin_sig unchecked: clinvar: the registry's proxy could not be "
            "asked: HTTP 500"
        )
        for m in said
    ), said


def test_a_key_of_only_blanks_is_a_wrong_request_once_read_as_its_column_compares() -> None:
    """`RS334` is read as `rs334` before any route; a cell of only blanks reads as nothing, which is a request
    that names a key and asks nothing, refused as an empty one is (review round 1, item 5)."""
    with (
        RemoteSnapshots(huggingface=False, declared_use="non_commercial") as holder,
        pytest.raises(ValueError) as wrong,
    ):
        holder.lookup("civic", "civic", {"rsid": ["  "]})
    assert (
        str(wrong.value)
        == "civic: a remote lookup needs a value for every key it names; rsid holds only blanks"
    )


# ── RM490 (S169): a coordinate-keyed lookup asks ClinVar at the authored allele ───────────────────

#: HbS (rs334, 11:5227002 T>A): ClinVar calls it pathogenic, and the slice carries it. A position key
#: never fills `loci` (RM125), so before RM490 the clinical leg asked at nothing and said nothing.
_HBS = {"chrom": "11", "start": 5227002, "ref": "T", "alts": "A"}


def _calls_at(clinvar_root: Path, *alleles: tuple[str, int, str, str]) -> list[dict]:
    """What ClinVar's own reader holds at these alleles, the expected side computed by the lane's reader."""
    found = clinvar.lookup_clin_sig(clinvar_root, list(alleles))
    return [record for allele in alleles for record in found.get(allele, [])]


def _offline_local(clinvar_root: Path, tmp_path: Path, **question: Any):
    return lookup_variant(
        offline=True, ensembl_cache=tmp_path / "no-ensembl", clinvar_cache=clinvar_root, **question
    )


def test_a_position_key_returns_clinvars_call_at_the_authored_allele(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    expected = _calls_at(clinvar_root, ("11", 5227002, "T", "A"))
    assert expected, "the slice carries HbS, so an empty answer cannot pass"
    hint = _offline_local(clinvar_root, tmp_path, **_HBS)
    assert hint.loci == [] and "rs334" in hint.rsid_candidates  # still a position key, as RM125 says
    assert hint.clin_sig == expected
    advised = [a for a in hint.alterations if a.column == "clin_sig"]
    assert [a.after for a in advised] == [r["clin_sig"] for r in expected]
    assert not any(a.applied for a in advised)  # offered, never written


def test_a_position_key_answered_remotely_returns_the_same_call(
    no_ambient_caches, clinvar_root: Path, ensembl_root: Path, tmp_path: Path
) -> None:
    expected = _offline_local(clinvar_root, tmp_path, **_HBS).clin_sig
    assert expected
    proxy = _Proxy({"clinvar": clinvar_root, "ensembl": ensembl_root})
    with _with_proxy(RemoteSnapshots(proxy_url=PROXY, huggingface=False), proxy) as holder:
        hint, _ensembl = _ask(tmp_path, holder, **_HBS)
    assert hint.clin_sig == expected


def test_both_keys_ask_each_allele_once_whatever_the_contig_spelling(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    by_rsid = _offline_local(clinvar_root, tmp_path, rsid="rs334").clin_sig
    assert by_rsid
    both = _offline_local(clinvar_root, tmp_path, rsid="rs334", **{**_HBS, "chrom": "chr11"})
    assert both.clin_sig == by_rsid  # the authored T>A is one of the resolved alleles: no record twice


def test_an_allele_clinvar_does_not_hold_is_said_to_be_read_at_the_authors_spelling(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    hint = _offline_local(clinvar_root, tmp_path, **{**_HBS, "alts": "C"})
    assert hint.clin_sig == []
    held = [
        f for f in hint.findings if f.column == "clin_sig" and f.message.startswith("clin_sig: ClinVar holds")
    ]
    assert [f.message for f in held] == [
        "clin_sig: ClinVar holds no record at 11:5227002 T>C, read at the spelling you gave and not checked "
        "against Ensembl, so a differently padded or normalized spelling of the same event is not ruled out"
    ]


def test_a_position_without_an_allele_says_clinvar_was_not_asked_and_names_the_candidate(
    no_ambient_caches, clinvar_root: Path, tmp_path: Path
) -> None:
    hint = _offline_local(clinvar_root, tmp_path, chrom="11", start=5227002)
    assert hint.clin_sig == []
    unasked = [f for f in hint.findings if f.column == "clin_sig" and "unchecked" in f.message]
    assert "rs334" in hint.rsid_candidates  # the position's candidates, every one named
    assert [f.message for f in unasked] == [
        "clin_sig unchecked: no allele to ask ClinVar at (give ref and alts, or ask by rsid: "
        f"{', '.join(hint.rsid_candidates)})"
    ]
    assert unasked[0].level == "info"
