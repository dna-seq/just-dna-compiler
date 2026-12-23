"""RM541 checks payload bytes through the operator command and the pull that restores them."""

import hashlib
import json
import multiprocessing
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import Concatenate
from unittest.mock import patch

import huggingface_hub
import pytest
from just_dna_enricher import caches as lane_registry
from just_dna_enricher import download as dl
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME
from just_dna_enricher.cli import app
from just_dna_enricher.locations import (
    CACHE_BASE_VAR,
    PULL_RECORD_FILENAME,
    PULL_RECORD_GROUPS_KEY,
    RELEASE_FILENAME,
    SNAPSHOT_MANIFEST_FILENAME,
    SNAPSHOT_REPO_IDS,
    manifest_coverage,
)
from just_dna_enricher.verification import DETAIL_LIMIT
from typer.testing import CliRunner

from enricher.tests.test_cache_lanes import _isolated_dotenv
from enricher.tests.test_cache_pull_follows_the_hub import _Hub, _parquet, _release
from enricher.tests.test_ensembl_groups import _manifest, _published
from enricher.tests.test_ensembl_groups import _release as _release_files

_CORE = "data/clinvar-chr1.parquet"
_ANSWERS = {"equal", "differs", "missing", "cannot_say"}


class _ListingHub(_Hub):
    """The pull tests' filesystem with root entries and immutable revision listings."""

    def __init__(self, lane: str, files: dict[str, bytes | str]) -> None:
        super().__init__(f"datasets/{SNAPSHOT_REPO_IDS[lane]}", files)
        self.git: set[str] = {RELEASE_FILENAME}
        self.no_digest: set[str] = set()
        self.malformed: set[str] = set()
        self.head = "a" * 40

    def _relative(self, remote: str) -> str:
        return super()._relative(remote.replace(f"{self.root}@{self.head}/", f"{self.root}/"))

    def info(self, path: str, *, expand_info: bool) -> dict[str, dict[str, str]]:
        assert path == self.root and expand_info
        return {"last_commit": {"oid": self.head}}

    def ls(self, prefix: str, detail: bool = True) -> list[dict[str, object] | str]:
        if "@" not in prefix:
            return super().ls(prefix, detail)
        pinned = f"{self.root}@{self.head}"
        assert prefix == pinned or prefix.startswith(pinned + "/")
        self.listed.append(prefix)
        directory = prefix.removeprefix(pinned).strip("/")
        listed = []
        for path, data in self.files.items():
            if path.rpartition("/")[0] != directory:
                continue
            entry: dict[str, object] = {"name": f"{pinned}/{path}", "type": "file", "size": len(data)}
            if path not in self.no_digest:
                if path in self.git:
                    entry["blob_id"] = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
                else:
                    entry["lfs"] = {"sha256": hashlib.sha256(data).hexdigest()}
            if path in self.malformed:
                entry["lfs"] = {"sha256": "invalid"}
            listed.append(entry)
        return listed


@pytest.fixture
def caches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(CACHE_BASE_VAR, str(tmp_path))
    for lane in CACHE_LANES:
        monkeypatch.setenv(lane.env_var, str(tmp_path / lane.subdir))
    return tmp_path


def _install(monkeypatch: pytest.MonkeyPatch, name: str, files: dict[str, bytes | str]) -> _ListingHub:
    hub = _ListingHub(name, files)
    monkeypatch.setattr(huggingface_hub, "HfFileSystem", lambda token=None: hub)
    return hub


def _cli(*args: str, exit_code: int = 0) -> str:
    result = CliRunner().invoke(app, ["cache", *args])
    assert result.exit_code == exit_code, (result.output, result.exception)
    return result.output


def _flip(path: Path) -> bytes:
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 1
    path.write_bytes(data)
    return bytes(data)


def _guard_open[**P, R](
    original: Callable[Concatenate[Path, P], R], check: Callable[[Path], None]
) -> Callable[Concatenate[Path, P], R]:
    def guarded(path: Path, /, *args: P.args, **kwargs: P.kwargs) -> R:
        check(path)
        return original(path, *args, **kwargs)

    return guarded


def _rows(name: str, cache: Path) -> dict[str, dl.CacheFileVerification]:
    return {row.path.as_posix(): row for row in dl.verify_lane(LANES_BY_NAME[name], cache)}


@pytest.fixture
def dotenv_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    lane = LANES_BY_NAME["ensembl"]
    cache = tmp_path / "from-dotenv"
    _install(monkeypatch, lane.name, _published(1, "test-release"))
    dl.ensure_snapshot(cache)
    # Unset just this lane so the file can supply it. The base and other lanes stay fenced.
    _isolated_dotenv(tmp_path, monkeypatch, {lane.env_var: str(cache)})
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("HF_HOME", str(tmp_path / "hf"))
    return cache


def _verify_ensembl() -> tuple[Path, str]:
    # The CLI prints relative paths, so observe the directory passed to the real verifier.
    with patch.object(lane_registry, "verify_lane", wraps=dl.verify_lane) as verify:
        output = _cli("verify", "--only", "ensembl")
    return verify.call_args.args[1], output


def test_verify_reads_the_directory_status_reports_from_dotenv(dotenv_cache: Path) -> None:
    directory, output = _verify_ensembl()
    status = _cli("status")
    assert f"ensembl present {dotenv_cache}" in " ".join(status.split())
    assert directory == dotenv_cache
    assert "absent" not in output
    files = set((dotenv_cache / "data").glob("*.parquet"))
    assert files and f"equal={len(files)}" in output.splitlines()[0].split()


def test_verify_alone_matches_verify_after_status(
    dotenv_cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The child imports this test module from outside the worktree.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    # Spawn before status can export the file into the child's environment.
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        alone = pool.submit(_verify_ensembl).result()
    assert str(dotenv_cache) in _cli("status")
    after_status = _verify_ensembl()
    assert after_status[0] == dotenv_cache
    assert alone == after_status


def test_verify_lanes_reads_dotenv_before_status(dotenv_cache: Path) -> None:
    (result,) = lane_registry.verify_lanes(names=["ensembl"])
    assert result.lane is LANES_BY_NAME["ensembl"]
    assert result.looked_in == dotenv_cache
    payload = {p.relative_to(dotenv_cache) for p in (dotenv_cache / "data").glob("*.parquet")}
    assert payload and {row.path: row.answer for row in result.files} == dict.fromkeys(payload, "equal")
    assert result.files == dl.verify_lane(result.lane, dotenv_cache)
    assert lane_registry.verify_lanes("ensembl") == [result]


def test_verify_lanes_matches_cli_for_selected_lanes(dotenv_cache: Path, no_ambient_caches: Path) -> None:
    damaged = min((dotenv_cache / "data").glob("*.parquet"))
    _flip(damaged)
    names = ["drug-labels", " ENSEMBL ", "drug_labels", " "]
    results = lane_registry.verify_lanes(names)
    expected = [lane for lane in CACHE_LANES if lane.name in {"ensembl", "drug_labels"}]
    assert [result.lane for result in results] == expected
    by_name = {result.lane.name: result for result in results}
    assert by_name["drug_labels"].looked_in == no_ambient_caches / LANES_BY_NAME["drug_labels"].subdir
    assert by_name["drug_labels"].files == ()
    assert {row.path for row in by_name["ensembl"].files if row.answer == "differs"} == {
        damaged.relative_to(dotenv_cache)
    }

    def summary(counts: Counter[str]) -> str:
        return " ".join(f"{answer}={counts[answer]}" for answer in sorted(dl.VERIFY_ANSWERS))

    lines = []
    total: Counter[str] = Counter()
    for result in results:
        counts = Counter(row.answer for row in result.files)
        total.update(counts)
        absence = "" if result.files else "absent "
        lines.append(f"{result.lane.name}: {absence}{summary(counts)}")
        lines.extend(f"  differs {row.path}: {row.reason}" for row in result.files if row.answer == "differs")
    lines.append(f"total: {summary(total)}")
    args = [arg for name in names for arg in ("--only", name)]
    assert _cli("verify", *args, exit_code=1).splitlines() == lines


def test_verify_lanes_refuses_unknown_before_repair(dotenv_cache: Path) -> None:
    damaged = min((dotenv_cache / "data").glob("*.parquet"))
    before = _flip(damaged)
    with pytest.raises(ValueError) as exc:
        lane_registry.verify_lanes(["ensembl", "no-such-lane"], repair=True)
    assert "unknown cache(s) ['no-such-lane']" in str(exc.value)
    output = _cli("verify", "--repair", "--only", "ensembl", "--only", "no-such-lane", exit_code=2)
    assert "no-such-lane" in output and "unknown cache(s)" in output
    assert damaged.read_bytes() == before


def test_verify_lanes_empty_selection_repairs_across_the_registry(dotenv_cache: Path) -> None:
    damaged = min((dotenv_cache / "data").glob("*.parquet"))
    _flip(damaged)
    results = lane_registry.verify_lanes([], repair=True)
    assert [result.lane for result in results] == CACHE_LANES
    differing = {
        (result.lane.name, row.path) for result in results for row in result.files if row.answer == "differs"
    }
    assert differing == {("ensembl", damaged.relative_to(dotenv_cache))}
    assert not damaged.exists()


def test_verify_lanes_withholds_only_an_unresolved_path(caches: Path) -> None:
    first, second, third = CACHE_LANES[:3]
    with (
        patch.object(
            lane_registry,
            "_inspect_unnamed_lane",
            side_effect=[
                ValueError("lookup failed"),
                (None, caches / second.subdir),
                (None, caches / third.subdir),
            ],
        ),
        patch.object(lane_registry, "verify_lane", side_effect=[RuntimeError("verification failed"), ()]),
    ):
        results = lane_registry.verify_lanes([first.name, second.name, third.name])
    assert [r.looked_in for r in results] == [None, caches / second.subdir, caches / third.subdir]
    assert [(row.answer, row.reason) for result in results for row in result.files] == [
        ("cannot_say", "lookup failed"),
        ("cannot_say", "verification failed"),
    ]
    assert results[-1].files == ()


def test_manifest_verifies_only_core_and_pulled_groups_and_repairs_offline(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["ensembl"]
    cache = caches / lane.subdir
    chroms = tuple(str(chrom) for chrom in range(1, DETAIL_LIMIT + 2))
    hub = _install(monkeypatch, lane.name, _published(1, "test-release", chroms=chroms))
    dl.ensure_snapshot(cache, groups=["consequence"])
    expected = {p for p in hub.files if p.startswith(("data/", "groups/consequence/"))}
    damaged = expected - {min(expected)}
    assert len(damaged) > DETAIL_LIMIT
    corrupt = {p: _flip(cache / p) for p in damaged}
    with monkeypatch.context() as offline:
        offline.setattr(dl, "_hub_filesystem", lambda: pytest.fail("manifest verification touched the hub"))
        assert dl.ensure_snapshot(cache) == cache
        output = _cli("verify", "--only", lane.name, exit_code=1)
        assert all(p in output for p in damaged)
        rows = _rows(lane.name, cache)
        assert set(rows) == expected
        assert {p for p in rows if rows[p].answer == "differs"} == damaged
        assert all(SNAPSHOT_MANIFEST_FILENAME in r.reference for r in rows.values())
        assert f"cache pull --only {lane.name}" in _cli(
            "verify", "--repair", "--only", lane.name, exit_code=1
        )
    _cli("pull", "--only", lane.name)
    assert {r.answer for r in _rows(lane.name, cache).values()} == {"equal"}
    assert manifest_coverage(cache).whole
    for p, data in corrupt.items():
        (aside,) = (cache / p).parent.glob(Path(p).name + ".*")
        assert aside.suffix != ".parquet" and ":" not in aside.name and aside.read_bytes() == data


@pytest.mark.parametrize("storage", ["lfs", "git", "strchive"])
def test_listing_compares_every_byte_and_existing_pull_restores_it(
    storage: str, caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["strchive" if storage == "strchive" else "clinvar"]
    cache = caches / lane.subdir
    path = lane.payload_filename or _CORE
    hub = _install(
        monkeypatch,
        lane.name,
        {
            path: b'["STRchive"]' if lane.payload_filename else _parquet(["HFE"]),
            RELEASE_FILENAME: _release("v1"),
        },
    )
    if storage != "lfs":
        hub.git.add(path)
    _cli("pull", "--only", lane.name)
    monkeypatch.setattr(dl, "_LISTING_SHA256_MAX_BYTES", 1)
    monkeypatch.setattr(dl, "now_utc_iso", lambda: "2026-12-16T12:00:00Z")
    for lap in range(2):
        assert _rows(lane.name, cache)[path].answer == "equal"
        damaged = _flip(cache / path)
        before = list(hub.fetched)
        assert lane.ensure(cache) == cache and hub.fetched == before
        row = _rows(lane.name, cache)[path]
        assert row.answer == "differs"
        assert row.cause is row.published is None
        assert ("blob" if storage != "lfs" else "sha256") in row.reference
        assert path in _cli("verify", "--only", lane.name, exit_code=1)
        assert f"cache pull --only {lane.name}" in _cli(
            "verify", "--only", lane.name, "--repair", exit_code=1
        )
        assert hub.fetched == before and not (cache / path).exists()
        backups = list((cache / path).parent.glob(Path(path).name + ".*"))
        assert len(backups) == lap + 1 and all(f.read_bytes() == damaged for f in backups)
        _cli("pull", "--only", lane.name)
    assert _rows(lane.name, cache)[path].answer == "equal"


@pytest.mark.parametrize("name", ["clinvar", "ensembl"])
def test_published_release_uses_the_lanes_reader(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    label = "test-release"
    files = _published(1, label) if name == "ensembl" else {RELEASE_FILENAME: _release(label)}
    hub = _install(monkeypatch, name, files)
    assert dl.published_release(LANES_BY_NAME[name]) == label
    assert hub.fetched == [SNAPSHOT_MANIFEST_FILENAME if name == "ensembl" else RELEASE_FILENAME]


def test_published_release_unstated(monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinvar"]
    _install(monkeypatch, lane.name, {RELEASE_FILENAME: "{}"})
    assert dl.published_release(lane) is None


@pytest.mark.parametrize("failure", ["fetch", "client", "uninstalled"])
def test_published_release_unavailable(failure: str, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinvar"]
    hub = _install(monkeypatch, lane.name, {})
    if failure == "fetch":
        hub.failing[RELEASE_FILENAME] = RuntimeError("offline")
    elif failure == "client":

        def down() -> None:
            raise RuntimeError("offline")

        monkeypatch.setattr(dl, "_hub_filesystem", down)
    else:
        monkeypatch.setattr(dl, "_hub_filesystem", lambda: None)
    with pytest.raises(OSError):
        dl.published_release(lane)


def test_published_release_requires_a_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    lane = next(lane for lane in CACHE_LANES if lane.name not in SNAPSHOT_REPO_IDS)
    monkeypatch.setattr(dl, "_hub_filesystem", lambda: pytest.fail("no repository to ask"))
    with pytest.raises(ValueError, match=lane.name):
        dl.published_release(lane)


@pytest.mark.parametrize("git", [True, False])
@pytest.mark.parametrize("rewrite", [True, False])
def test_changed_description_reads_one_pinned_label_for_all_files(
    git: bool, rewrite: bool, caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    files = {_CORE: _parquet(["HFE"]), "data/clinvar-chr2.parquet": _parquet(["APOE"])}
    hub = _install(monkeypatch, lane.name, {**files, RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    if not git:
        hub.git.clear()
    local = lane.release_label(cache)
    assert local == "v1"
    if rewrite:
        hub.files[RELEASE_FILENAME] += b"\n"
    else:
        hub.files[RELEASE_FILENAME] = _release("v2").encode()
    with patch.object(hub, "get", wraps=hub.get) as fetch:
        (result,) = lane_registry.verify_lanes([lane.name], repair=True)
    expected = ("release_rewritten", local) if rewrite else ("another_release", "v2")
    assert {r.path.as_posix(): (r.cause, r.published) for r in result.files} == dict.fromkeys(files, expected)
    assert {r.answer for r in result.files} == {"cannot_say"}
    assert [call.args[0] for call in fetch.call_args_list] == [f"{hub.root}@{hub.head}/{RELEASE_FILENAME}"]
    assert lane.release_label(cache) == local
    assert {path: (cache / path).read_bytes() for path in files} == files


def test_unknown_reasons_are_distinct_and_repair_leaves_the_file_alone(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    data = _parquet(["HFE"])
    hub = _install(monkeypatch, lane.name, {_CORE: data, RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    reasons: set[str] = set()

    def withheld(cause: str, published: str | None = None) -> None:
        row = _rows(lane.name, cache)[_CORE]
        assert (row.answer, row.cause, row.published) == ("cannot_say", cause, published)
        assert row.reason in _cli("verify", "--only", lane.name, "--repair")
        assert row.reason not in reasons
        reasons.add(row.reason)

    with monkeypatch.context() as change:
        change.setitem(hub.files, RELEASE_FILENAME, hub.files[RELEASE_FILENAME] + b"\n")
        withheld("release_rewritten", lane.release_label(cache))
        change.setitem(hub.files, RELEASE_FILENAME, _release("v2").encode())
        withheld("another_release", "v2")
    with monkeypatch.context() as change:

        def down() -> None:
            raise ConnectionError("hub offline")

        change.setattr(dl, "_hub_filesystem", down)
        withheld("hub_unavailable")
    hub.no_digest.add(_CORE)
    withheld("unattested")
    hub.no_digest.clear()
    hub.malformed.add(_CORE)
    withheld("unattested")
    hub.malformed.clear()
    with monkeypatch.context() as change:

        def deny(path: Path) -> None:
            if path == cache / _CORE:
                raise PermissionError("media error")

        change.setattr(Path, "open", _guard_open(Path.open, deny))
        withheld("local_unreadable")
    (cache / PULL_RECORD_FILENAME).unlink()
    withheld("no_pull_record")
    assert (cache / _CORE).read_bytes() == data


def test_unreadable_interrupted_release_is_a_local_failure(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    _install(monkeypatch, lane.name, {_CORE: _parquet(["HFE"]), RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    record = cache / PULL_RECORD_FILENAME
    payload = json.loads(record.read_text())
    payload["pulling_release_sha256"] = payload.pop("release_sha256")
    record.write_text(json.dumps(payload))

    def deny(path: Path) -> None:
        if path == cache / RELEASE_FILENAME:
            raise PermissionError("media error")

    monkeypatch.setattr(Path, "open", _guard_open(Path.open, deny))
    (row,) = dl.verify_lane(lane, cache)
    assert (row.answer, row.cause, row.published) == ("cannot_say", "local_unreadable", None)


def test_every_unknown_cause_through_verify_lane(caches: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    hub = _install(monkeypatch, lane.name, {_CORE: _parquet(["HFE"]), RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    observed: dict[str, dl.CacheFileVerification] = {}

    def capture(case: str, path: str = _CORE) -> None:
        observed[case] = _rows(lane.name, cache)[path]

    with monkeypatch.context() as change:
        change.setitem(hub.files, RELEASE_FILENAME, _release("v2").encode())
        capture("another_release")
        change.setitem(hub.files, RELEASE_FILENAME, (cache / RELEASE_FILENAME).read_bytes() + b"\n")
        capture("release_rewritten")
        change.setitem(hub.files, RELEASE_FILENAME, b"{}")
        capture("release_label_missing")
        change.setitem(hub.failing, RELEASE_FILENAME, ConnectionError("offline"))
        capture("hub_unavailable")
        change.delitem(hub.files, RELEASE_FILENAME)
        capture("hub_release_missing")
    for path, what in [(RELEASE_FILENAME, "release"), (_CORE, "file")]:
        hub.no_digest.add(path)
        capture(f"{what}_digest_missing")
        hub.no_digest.clear()
        hub.malformed.add(path)
        capture(f"{what}_digest_malformed")
        hub.malformed.clear()

    def deny(path: Path) -> None:
        if path == cache / _CORE:
            raise PermissionError("media error")

    with monkeypatch.context() as change:
        change.setattr(Path, "open", _guard_open(Path.open, deny))
        capture("file_unreadable")
    record = cache / PULL_RECORD_FILENAME
    original = json.loads(record.read_text())
    record.write_text(json.dumps({**original, "files": ["../outside"]}))
    capture("outside_cache", "../outside")
    record.write_text(json.dumps({**original, "files": ["data"]}))
    capture("not_regular_file", "data")
    record.write_text(json.dumps({**original, "pulling_release_sha256": original["release_sha256"]}))
    (cache / RELEASE_FILENAME).unlink()
    capture("local_release_unattested")
    record.write_text(json.dumps(original))
    capture("pull_release_unattested")
    record.write_text("{}")
    capture("pull_files_unknown")
    record.unlink()
    capture("no_pull_record")
    (cache / _CORE).rename(caches / "single.parquet")
    (single,) = dl.verify_lane(lane, caches / "single.parquet")
    observed["single_file"] = single
    record.mkdir()
    capture("cache_unreadable", ".")

    lane = LANES_BY_NAME["ensembl"]
    cache = caches / lane.subdir
    cache.mkdir()
    groups = {name: body for name, body in _release_files(1).items() if name.startswith("groups/")}
    (cache / SNAPSHOT_MANIFEST_FILENAME).write_text(_manifest(groups, "test-release"))
    capture("manifest_core_missing", SNAPSHOT_MANIFEST_FILENAME)
    record = cache / PULL_RECORD_FILENAME
    record.write_text("{")
    capture("group_record_unreadable", PULL_RECORD_FILENAME)
    record.write_text(json.dumps({PULL_RECORD_GROUPS_KEY: {"absent": {}}}))
    capture("group_files_unattested", PULL_RECORD_FILENAME)

    assert {r.answer for r in observed.values()} == {"cannot_say"}
    by_cause = {
        cause: {case for case, row in observed.items() if row.cause == cause}
        for cause in {row.cause for row in observed.values()}
    }
    assert by_cause == {
        "another_release": {"another_release"},
        "release_rewritten": {"release_rewritten"},
        "hub_unavailable": {"hub_unavailable"},
        "no_pull_record": {"no_pull_record", "single_file", "pull_files_unknown"},
        "local_unreadable": {
            "outside_cache",
            "not_regular_file",
            "file_unreadable",
            "cache_unreadable",
            "group_record_unreadable",
            "local_release_unattested",
        },
        "unattested": {
            "pull_release_unattested",
            "release_label_missing",
            "hub_release_missing",
            "release_digest_missing",
            "release_digest_malformed",
            "file_digest_missing",
            "file_digest_malformed",
            "manifest_core_missing",
            "group_files_unattested",
        },
    }
    assert set(by_cause) == dl.VERIFY_CAUSES
    assert {key: r.published for key, r in observed.items() if r.published is not None} == {
        "another_release": "v2",
        "release_rewritten": "v1",
    }


def test_missing_files_registry_coverage_and_summary(caches: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    files = {_CORE: _parquet(["HFE"]), "data/clinvar-chr2.parquet": _parquet(["APOE"])}
    _install(monkeypatch, lane.name, {**files, RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    (cache / _CORE).unlink()
    built = LANES_BY_NAME["constraint"]
    (caches / built.subdir / "data").mkdir(parents=True)
    (caches / built.subdir / "data/gnomad_constraint.parquet").write_bytes(files[_CORE])
    output = _cli("verify", "--repair", exit_code=1)
    assert _CORE in output and not list((cache / _CORE).parent.glob(Path(_CORE).name + "*"))

    def counts(line: str) -> Counter[str]:
        return Counter({k: int(v) for token in line.split() if "=" in token for k, v in [token.split("=")]})

    lines = {line.split(":")[0]: line for line in output.splitlines() if line and not line.startswith(" ")}
    total = counts(lines.pop("total"))
    assert set(lines) == {member.name for member in CACHE_LANES}
    assert set(total) == _ANSWERS
    for name, line in lines.items():
        assert set(counts(line)) == _ANSWERS
        assert ("absent" in line) == (name not in {lane.name, built.name})
    assert total == sum((counts(line) for line in lines.values()), Counter())
    assert total == Counter(equal=len(files) - 1, missing=1, cannot_say=1)
    for row in _rows(lane.name, cache).values():
        assert row.cause is row.published is None
    assert _rows(lane.name, cache)[_CORE].answer == "missing"


def test_answer_vocabulary_is_closed_and_results_are_frozen() -> None:
    assert dl.VERIFY_ANSWERS == frozenset(_ANSWERS)
    row = dl.CacheFileVerification(Path(_CORE), "equal", "Matched.", "manifest.json sha256")
    assert row.cause is row.published is None
    with pytest.raises(FrozenInstanceError):
        row.answer = "differs"
    with pytest.raises(ValueError):
        dl.CacheFileVerification(row.path, "present", row.reason, row.reference)


def test_cause_vocabulary_is_closed() -> None:
    with pytest.raises(ValueError):
        dl.CacheFileVerification(Path(_CORE), "cannot_say", "Unknown.", None, cause="unknown")


def test_size_mismatch_needs_no_hash_and_one_failed_lane_allows_the_next(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = LANES_BY_NAME["ensembl"]
    cache = caches / first.subdir
    files = _published(1, "test-release")
    _install(monkeypatch, first.name, files)
    dl.ensure_snapshot(cache)
    target = cache / next(path for path in files if path.startswith("data/"))
    target.write_bytes(target.read_bytes() + b"PAR1")

    def no_hash(path: Path) -> None:
        if path == target:
            pytest.fail("hashed a file of another size")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", _guard_open(Path.open, no_hash))
        assert _rows(first.name, cache)[target.relative_to(cache).as_posix()].answer == "differs"

    second = LANES_BY_NAME["clinvar"]
    _install(monkeypatch, second.name, {_CORE: _parquet(["HFE"]), RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", second.name)
    (cache / PULL_RECORD_FILENAME).write_text("{", encoding="utf-8")
    output = _cli("verify", "--only", first.name, "--only", second.name, exit_code=1)
    assert "could not be read" in output and f"{second.name}: " in output
    assert "equal=1" in next(line for line in output.splitlines() if line.startswith(second.name + ":"))


def test_repair_stays_inside_the_cache(caches: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / lane.subdir
    source = _parquet(["HFE"])
    _install(monkeypatch, lane.name, {_CORE: source, RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    outside = caches / "elsewhere.parquet"
    outside.write_bytes(source + b"PAR1")
    (cache / _CORE).unlink()
    (cache / _CORE).symlink_to(outside)
    assert "outside the cache" in _cli("verify", "--only", lane.name, "--repair")
    assert (cache / _CORE).is_symlink() and outside.read_bytes() == source + b"PAR1"


def test_release_and_payload_hashes_stream_and_repeated_reasons_are_counted(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    files = {_CORE: _parquet(["HFE"]), "data/clinvar-chr2.parquet": _parquet(["APOE"])}
    hub = _install(monkeypatch, lane.name, {**files, RELEASE_FILENAME: _release("v1")})
    _cli("pull", "--only", lane.name)
    cache = caches / lane.subdir
    for name in {*files, RELEASE_FILENAME}:
        assert (cache / name).is_file()
    original = Path.read_bytes

    def refuse_whole_file(path: Path) -> bytes:
        if path in {cache / name for name in {*files, RELEASE_FILENAME}}:
            pytest.fail(f"verification read all of {path} into memory")
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", refuse_whole_file)
    assert {r.answer for r in _rows(lane.name, cache).values()} == {"equal"}
    hub.no_digest.update(files)
    rows = _rows(lane.name, cache)
    assert set(rows) == set(files) and {r.answer for r in rows.values()} == {"cannot_say"}
    (reason,) = {r.reason for r in rows.values()}
    output = _cli("verify", "--only", lane.name)
    assert output.count(reason) == 1 and f"cannot_say ({len(files)}): {reason}" in output


def test_repair_names_a_pull_into_the_verified_override(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["clinvar"]
    cache = caches / "separate base" / lane.subdir
    monkeypatch.setenv(lane.env_var, str(cache))
    hub = _install(monkeypatch, lane.name, {_CORE: _parquet(["HFE"]), RELEASE_FILENAME: _release("v1")})
    dl.ensure_clinvar_snapshot(cache)
    _flip(cache / _CORE)
    output = _cli("verify", "--only", lane.name, "--repair", exit_code=1)
    assert str(cache.parent) in output and CACHE_BASE_VAR in output
    monkeypatch.setenv(CACHE_BASE_VAR, str(cache.parent))
    _cli("pull", "--only", lane.name)
    assert (cache / _CORE).read_bytes() == hub.files[_CORE]


def test_restore_command_carries_the_lanes_use_gate(caches: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lane = LANES_BY_NAME["clinpgx"]
    cache = caches / lane.subdir
    target = "data/summary.parquet"
    _install(monkeypatch, lane.name, {target: _parquet(["HFE"]), RELEASE_FILENAME: _release("v1")})
    command = ["pull", "--only", lane.name, "--use", "non-commercial"]
    _cli(*command)
    _flip(cache / target)
    assert "cache " + " ".join(command) in _cli("verify", "--only", lane.name, "--repair", exit_code=1)
    _cli(*command)
    assert _rows(lane.name, cache)[target].answer == "equal"


def test_a_manifest_with_only_unpulled_groups_is_present_but_has_no_core_to_check(
    caches: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["ensembl"]
    cache = caches / lane.subdir
    cache.mkdir()
    files = {name: body for name, body in _release_files(1).items() if name.startswith("groups/")}
    (cache / SNAPSHOT_MANIFEST_FILENAME).write_text(_manifest(files, "test-release"), encoding="utf-8")
    monkeypatch.setattr(dl, "_hub_filesystem", lambda: pytest.fail("manifest verification touched the hub"))
    rows = _rows(lane.name, cache)
    assert set(rows) == {SNAPSHOT_MANIFEST_FILENAME}
    assert rows[SNAPSHOT_MANIFEST_FILENAME].answer == "cannot_say"
    output = _cli("verify", "--only", lane.name)
    assert "absent" not in output and "no core files" in output
