"""Shared fixtures for the enricher suite.

**One autouse fixture, and it exists for the failure mode that only shows up on a machine that has
done real work.** `lookup_variant` consults the PubMind snapshot since RM134 § D, and a caller that
passes no `pubmind_cache` falls through to `$JUST_DNA_PUBMIND_CACHE` and then to the default cache
directory. Every existing lookup test passes an explicit `ensembl_cache`/`clinvar_cache` and no
PubMind one, so on a developer's machine — where a snapshot exists precisely because somebody built
it while designing this — the hint would gain `pubmind` advisories that CI never sees, and
`test_the_live_locus_is_labelled_live_and_not_as_a_snapshot` asserts an *exact set* of advisory
sources. Passing alone and failing in the one place that matters is the shape `@test-no-credential`
names.

So the variable is pointed at a directory that does not exist, which is the ladder's own way of
saying "no snapshot": `_resolve_parquet_cache` takes the explicit value over the default directory,
and a path that is not a directory resolves to `None`. Set rather than deleted, for the same reason
that rule gives — a `delenv` leaves the *default* directory still in play, which is the other half of
the ladder and the half that actually holds a built snapshot. A test that wants a snapshot passes one
explicitly and is unaffected.

**A second autouse fixture blanks `HF_TOKEN`** (RM301), for the same reason one layer over: the
publisher's tests stub `get_token()`, and the repository's own `.env` must not outrank the stub.

**A third autouse fixture fences the real HuggingFace hub** (RM372). `_provision_snapshot` is the
one writer into a cache base, and it reaches the network through `huggingface_hub.HfFileSystem`
(the upload half's read through `hf_hub_download`). On 2026-11-04 `test_rebuild_caches_and_prepare_
caches_are_the_cli_loops` ran `prepare_caches` on the real Ensembl lane, the lane's new repo turned
the developer's recorded cache into a re-pull, and six chromosomes of the shared base were replaced
with another release while other sessions read it. So without `JUST_DNA_NETWORK_TESTS=1` both names
refuse, and a test that wants a hub installs its own fake over this one. With the opt-in the real
hub is reached, and a fetch whose local target is under the developer's real cache base still
refuses: no test writes into the shared base under any setting. Set `JUST_DNA_HUB_GUARD_LOG` to a
file to have every refusal append its test id there, which is how the reaching tests were listed.
Since RM391 the root `conftest.py` fences every client at the transport; this one stays because it
refuses before any socket, with the hub's own remedy in the message, and because its real-base half
holds under the opt-in, where the transport fence steps aside.

**`fake_hub` is the publisher's instrument (RM386)**: a git-backed repo in memory, with a head, a tree
per revision and a hub-side refusal of a stale `parent_commit`, installed as the hub `HfApi(...)` and
`hf_hub_download` reach. A `MagicMock` remembers calls; a publish whose defects are concurrent writers
needs a repository that can be written to in between.

**And the fence every test stands behind, `no_ambient_caches`, autouse since RM503.** It blanks
`CACHE_BASE_VAR` and every lane's `env_var`, walked off `CACHE_LANES` rather than listed, so a new lane
is covered the day it is declared. Until RM503 a test asked for it by name, and only one that asserted
`no_reference`, `unchecked` or `offline` thought to: ten did on 2026-09-04, the day a colleague pulled
every publishable snapshot into the configured base and ten tests that had only ever run against an
empty one started reading a real answer where they asserted an absence. On 2026-12-07 it happened again
one layer further off: the base gained `clinvar_gkm`, and a test that never named a lane ran `enrich`,
whose currency check asked the source of the snapshot it found. Opt-in fences the tests their authors
thought of; this one fences them all. A test that means to read the developer's base (the resolver
integration tests, a drafter run against a real snapshot when one is present) carries
`@pytest.mark.ambient_caches(reason=...)`, and the reason is required, as a skip names its own.
"""

import ast
import functools
import gzip
import hashlib
import http.server
import json
import os
import re
import shutil
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import duckdb
import httpx
import huggingface_hub
import pytest
from huggingface_hub import CommitOperationDelete
from huggingface_hub.errors import HfHubHTTPError, RemoteEntryNotFoundError
from huggingface_hub.hf_api import RepoFile
from huggingface_hub.utils import filter_repo_objects
from just_dna_enricher import civic_draft, clinvar_build, download, locations, net
from just_dna_enricher.caches import CACHE_LANES
from just_dna_enricher.clingen_allele import ClingenAlleleClient
from just_dna_enricher.mitomap_build import build_snapshot as build_mitomap_snapshot
from just_dna_enricher.mitomap_miss_build import build_miss_snapshot

#: The developer's real cache base, read before any test changes the environment and without exporting
#: the `.env` (`env_value`): the configured base, else the platformdirs default.
_REAL_CACHE_BASE: Path = Path(
    locations.env_value(locations.CACHE_BASE_VAR) or locations.user_cache_dir(appname=locations.APPNAME)
).resolve()
#: Every real directory a provisioner could write into: the base, and each lane's own override where the
#: developer set one outside it.
_REAL_CACHE_ROOTS: tuple[Path, ...] = (_REAL_CACHE_BASE,) + tuple(
    Path(value).resolve() for lane in CACHE_LANES if (value := locations.env_value(lane.env_var))
)
#: The bodies every `ensure_*` provisions through (the third pulls the Ensembl groups, RM437); `test_the_hub_is_fenced.py` asserts the set.
_PROVISIONERS: tuple[str, ...] = ("_provision_snapshot", "_provision_root_file_snapshot", "_provision_groups")
_REAL_HF_FILESYSTEM = huggingface_hub.HfFileSystem
_REAL_HF_HUB_DOWNLOAD = huggingface_hub.hf_hub_download


class HubReachedInTests(RuntimeError):
    """A test reached the real HuggingFace hub, or a fetch into the real cache base, without arranging it."""


def _refuse(what: str) -> HubReachedInTests:
    log = os.environ.get("JUST_DNA_HUB_GUARD_LOG")
    test = os.environ.get("PYTEST_CURRENT_TEST", "<unknown test>")
    if log:
        with Path(log).open("a", encoding="utf-8") as fh:
            fh.write(f"{test}\t{what}\n")
    return HubReachedInTests(
        f"{what} from {test}: install a fake hub (monkeypatch huggingface_hub.HfFileSystem), stub the "
        f"lane's `ensure`, or point it at a tmp directory under JUST_DNA_NETWORK_TESTS=1 (RM372)."
    )


def _under_real_base(local: object) -> bool:
    resolved = Path(str(local)).resolve()
    return any(resolved.is_relative_to(root) for root in _REAL_CACHE_ROOTS)


def _network_opted_in() -> bool:
    return os.environ.get("JUST_DNA_NETWORK_TESTS") == "1"


class _FencedHfFileSystem:
    """`HfFileSystem` as the suite sees it: refused offline, and never writing into the real base."""

    def __init__(self, *args, **kwargs) -> None:
        if not _network_opted_in():
            raise _refuse("the real HfFileSystem")
        self._fs = _REAL_HF_FILESYSTEM(*args, **kwargs)

    def get(self, remote_path: str, local_path: str, *args, **kwargs):
        if _under_real_base(local_path):
            raise _refuse(f"a fetch of {remote_path} into the real cache base {_REAL_CACHE_BASE}")
        return self._fs.get(remote_path, local_path, *args, **kwargs)

    def __getattr__(self, name: str):
        return getattr(self._fs, name)


def _fenced_hf_hub_download(*args, **kwargs):
    if not _network_opted_in():
        raise _refuse("the real hf_hub_download")
    target = kwargs.get("local_dir") or kwargs.get("cache_dir")
    if target is not None and _under_real_base(target):
        raise _refuse(f"hf_hub_download into the real cache base {_REAL_CACHE_BASE}")
    return _REAL_HF_HUB_DOWNLOAD(*args, **kwargs)


@pytest.fixture
def real_cache_base() -> Path:
    """The developer's real cache base, the one directory no test may fetch into."""
    return _REAL_CACHE_BASE


def _fenced_provisioner(real):
    """`real` (a provisioner taking the cache directory first), refused for a real cache directory.

    At the provisioner, not only at the fetch: `_provision_snapshot` writes its pull record and stages
    the manifest before its first `get`, so a fence at `get` alone would let it rewrite a real record.
    """

    def fenced(cache_dir, *args, **kwargs):
        if _under_real_base(cache_dir):
            raise _refuse(f"a provisioning of the real cache directory {cache_dir}")
        return real(cache_dir, *args, **kwargs)

    return fenced


@pytest.fixture(autouse=True)
def _no_ambient_answer_store(monkeypatch: pytest.MonkeyPatch) -> None:
    """An exported empty setting also fences a developer's .env. Store tests opt into tmp_path."""
    monkeypatch.setenv(locations.ANSWER_STORE_VAR, "")


@pytest.fixture(autouse=True)
def _fenced_hub(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real hub is unreachable unless opted in, and no real cache directory is ever provisioned."""
    monkeypatch.setattr(huggingface_hub, "HfFileSystem", _FencedHfFileSystem)
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", _fenced_hf_hub_download)
    for name in _PROVISIONERS:
        monkeypatch.setattr(download, name, _fenced_provisioner(getattr(download, name)))


@pytest.fixture
def clingen_registry_down(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CIViC drafter's default ClinGen client answers 503, so a CAID row is *unchecked* (RM391).

    The CIViC slice's CAID-only rows ask the ClinGen Allele Registry whenever a test passes no
    `registry=`, and most CIViC-draft tests are about the CIViC rows, not the registry. Until RM391 that
    was a live request every run, and the tests passed on whatever came back. The scripted outage is
    the state they had been passing in offline: the real client, its real translation of a failed
    request into `unchecked`, and no egress. A file uses it with `pytestmark`; a test about the registry
    passes its own (`registry=`, `offline=True`), which this does not touch.
    """
    down = httpx.Client(transport=httpx.MockTransport(lambda _request: httpx.Response(503)))
    monkeypatch.setattr(
        civic_draft, "ClingenAlleleClient", functools.partial(ClingenAlleleClient, client=down)
    )


#: A CSI escape sequence — what rich emits to colour a span. See `cli_text`.
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


@pytest.fixture(autouse=True)
def _no_ambient_pubmind_snapshot(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    absent = Path(tmp_path_factory.getbasetemp()) / "no-pubmind-snapshot"
    monkeypatch.setenv(locations.PUBMIND_CACHE_VAR, str(absent))


@pytest.fixture(autouse=True)
def _fresh_service_gates(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts with no shared pacing gate (RM418).

    A client built without a gate takes the process's gate for its service (`net._service_gate`), so a
    gate one test advanced would make the next test's first request really sleep, and a test's spacing
    would depend on which tests ran before it in the same worker. A test that wants a gate on a fake
    clock seeds `net._SERVICE_GATES` itself.
    """
    monkeypatch.setattr(net, "_SERVICE_GATES", {})


@pytest.fixture(autouse=True)
def _no_ambient_hf_token(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test sees the developer's `HF_TOKEN`, from the environment or from the repository's `.env`.

    Since RM301 the HuggingFace sites read `env_value("HF_TOKEN")` *before* `get_token()`. The upload
    tests stub `get_token()` as the token's only source, so on a machine whose `.env` holds a real
    publish token that token reached their mocked `HfApi` instead of the stub's, and four tests failed on
    exactly the machine that can publish. Set to empty, never deleted (`@test-no-credential`): an
    exported empty string is present, so the `.env` cannot refill it. A test that wants a token from a
    `.env` runs in a subprocess with the variable stripped, as `test_dotenv_credentials.py` does.
    """
    monkeypatch.setenv("HF_TOKEN", "")


#: The marker a test carries to read the developer's real cache base (RM503); see `no_ambient_caches`.
AMBIENT_CACHES_MARKER = "ambient_caches"


@pytest.fixture(autouse=True)
def no_ambient_caches(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Path | None:
    """Every lane resolves to *nothing*, whatever the developer's `.env` and base hold (RM503).

    Set, never deleted (`@test-no-credential`): `load_env` keeps a variable that is present, and a
    deleted one is exactly what lets `.env` refill it. The base is blanked too, because the default
    directory is the other half of the ladder and the half that actually holds a pulled snapshot.
    Returns the directory nothing lives in, for a test that wants to build there afterwards, and
    `None` under `ambient_caches`, where nothing is blanked. A marker with no reason fails the test.
    """
    marker = request.node.get_closest_marker(AMBIENT_CACHES_MARKER)
    if marker is not None:
        if not marker.kwargs.get("reason"):
            pytest.fail(
                f"`@pytest.mark.{AMBIENT_CACHES_MARKER}` needs reason=: why this test reads the real cache base"
            )
        return None
    nowhere = tmp_path / "no-ambient-caches"
    monkeypatch.setenv(locations.CACHE_BASE_VAR, str(nowhere))
    for lane in CACHE_LANES:
        monkeypatch.setenv(lane.env_var, str(nowhere / lane.subdir))
    return nowhere


# ── the MITOMAP corpus (RM171) ──────────────────────────────────────────────────────────────────
#
# Here rather than in `test_mitomap.py` because two modules read it — the reader/builder tests and the
# derived miss lane's — and pytest test modules are not importable from one another. A corpus copied
# into a second file is a corpus that drifts, which is exactly the failure the miss lane exists to
# report about its own parents.

# ── the fixture ─────────────────────────────────────────────────────────────────────────────────
#
# Row shapes lifted from the real dump, one per case the code has to distinguish. The two variant
# tables carry the same grammar and different fourth columns (`aa` against `rna`), which is why the
# snapshot keeps both rather than folding them.

MMUTATION = [
    # id locus dz allele position refna regna aa cons contr homo hetero status cfrm_date
    "1\tMT-ND1\tLHON\tm.3460G>A\t3460\tG\tA\tA52T\t.\t0\t+\t+\tCfrm [P]\t2010.01.01",
    "2\tMT-ND5\tMELAS\tm.13513G>A\t13513\tG\tA\tD393N\t.\t0\t-\t+\tCfrm [LP]\t\\N",
    "3\tMT-ATP6\tNARP\tm.8993T>G\t8993\tT\tG\tL156R\t.\t0\t+\t+\tCfrm [VUS*]\t\\N",
    "4\tMT-CR\tBD-associated\tm.114C>T\t114\tC\tT\tnoncoding\t.\t.\t+\t-\tReported\t\\N",
    "5\tMT-ATP8/6\tunspecified\tm.8527A>G\t8527\tA\tG\tM1V\t.\t.\tnr\tnr\tReported [VUS]\t\\N",
    "6\tMT-CO1\tdeafness\tm.7402del\t7402\tC\t:\tnoncoding\t.\t.\t-\t+\tReported\t\\N",
    "7\tMT-CYB\tEXIT\tm.15150G>A\t15150\tG\tA\tW135*\t.\t0\t-\t+\tConflicting reports\t\\N",
    "8\tMT-ND2\tLHON modifier\tm.4917A>G\t4917\tA\tG\tN150D\t.\t.\t+\t-\tReported [LB]\t\\N",
]
RTMUTATION = [
    # id locus dz allele position refna regna rna cons contr homo hetero status cfrm_date
    "16\tMT-TL1\tMELAS\tA3243G\t3243\tA\tG\ttRNA Leu\t.\t0\t-\t+\tCfrm [P]\t2020.07.29",
    "17\tMT-TL1\tMELAS\tT3271C\t3271\tT\tC\ttRNA Leu\t.\t0\t-\t+\tCfrm [LP]\t\\N",
    "18\tMT-TF\tclinical lab\tT578C\t578\tT\tC\ttRNA Phe\t91.11%\t0\tnr\t+\tReported [VUS-]\t\\N",
    "19\tMT-RNR1\tdeafness\tA1555G\t1555\tA\tG\t12S rRNA\t.\t0\t+\t+\tUnclear\t\\N",
    "20\tMT-TS1 precursor\thearing loss\tT7511C\t7511\tT\tC\ttRNA Ser\t.\t0\tnr\t+\tReported [B] in hg K,U\t\\N",
    # The one row in the real 1,096 whose allele NAME states a variable number of copies while the
    # allele COLUMNS state one definite pair — the source disagreeing with itself about definiteness.
    # Verbatim, because the point is the shape rather than an invented example.
    "104\tMT-RNR1\tDEAF / AD-associated\tT961delT+ / -C(n)ins\t961\tT\tCC\t12S rRNA\t+\tnd\t+\t+\tReported [LB]\t\\N",
]
MMUTATION_REFERENCE = ["1\t100", "1\t101", "2\t100", "3\t102", "6\t103"]
RTMUTATION_REFERENCE = ["16\t100", "17\t101", "19\t102"]
REFERENCE = [
    # id authors title publication editors volume number pages date city publisher keywords abstract nlmid
    "100\tWallace, D.C.\tMitochondrial DNA mutation\tScience\t.\t242\t4884\t1427-1430\t1988\t.\t.\t.\t.\t3201231",
    "101\tGoto, Y.\tA mutation in tRNA(Leu)\tNature\t.\t348\t6302\t651-653\t1990\t.\t.\t.\t.\t2263545",
    # The one shape the whole-column walk turned up that is not a PMID: an Ovid article id whose
    # first eight characters are digits, which a substring search would happily cite as a paper.
    "102\tSomebody, A.\tAn Ovid-hosted review\tSome Journal\t.\t1\t1\t1-2\t2026\t.\t.\t.\t.\t01930224-202601000-00006",
    # And the other: no `nlmid` at all, 397 of them in the real file.
    "103\tNobody, B.\tAn uncited note\tA Newsletter\t.\t1\t1\t1-2\t1999\t.\t.\t.\t.\t\\N",
]
EDIT_DATE = [
    "45097\tmMut\t2026-08-21",
    "45098\trtMut\t2026-08-19",
    "45091\tref\t2026-08-20",
]

BLOCKS = [
    (
        'COPY mitomap.mmutation (id, locus, dz, allele, "position", refna, regna, aa, cons, contr, '
        "homo, hetero, status, cfrm_date) FROM stdin;",
        MMUTATION,
    ),
    (
        'COPY mitomap.rtmutation (id, locus, dz, allele, "position", refna, regna, rna, cons, contr, '
        "homo, hetero, status, cfrm_date) FROM stdin;",
        RTMUTATION,
    ),
    ("COPY mitomap.mmutation_reference (mmutation_id, reference_id) FROM stdin;", MMUTATION_REFERENCE),
    ("COPY mitomap.rtmutation_reference (rtmutation_id, reference_id) FROM stdin;", RTMUTATION_REFERENCE),
    (
        "COPY mitomap.reference (id, authors, title, publication, editors, volume, number, pages, "
        "date, city, publisher, keywords, abstract, nlmid) FROM stdin;",
        REFERENCE,
    ),
    ("COPY mitomap.edit_date (id, table_name, date) FROM stdin;", EDIT_DATE),
]


def _cli_text(result) -> str:
    """Rendered CLI output flattened to one line, for matching a phrase an operator would grep for.

    **RM233.** Typer renders errors and `--help` through rich, which draws a box as wide as
    `TERMINAL_WIDTH` or `COLUMNS` says, else 80 columns under `CliRunner`. A diagnostic longer than the box is
    broken across lines with `│` and padding in the middle of a sentence, so
    `"nothing will fetch it" in result.output` is false for a message that says exactly that. It was
    one of the two failures that made `main` red at `2001215` while every local run was green.

    Colour is handled once, in the root `conftest.py`, by pinning `TERM=dumb`; this is the other half,
    and a width pinned there would not do it, since where a sentence breaks also depends on what it quotes
    (a path's length, RM312). Escapes are stripped here too so the helper is correct on its own rather than only in company.

    Use it wherever a test matches **prose**. A test matching a token — a flag name, an exit code, a
    single word — is unaffected by wrapping and does not need it.

    **It reads `stderr` as well, and that is why it takes the result rather than a string.** Typer
    writes a `BadParameter` to stderr, so a helper over `result.output` alone would quietly match
    nothing for exactly the errors worth asserting on.

    It began as `_unwrapped` inside `test_cache_lanes.py`, private, which is the other half of how
    RM233 happened: the second site that needed it could not find it, wrote `in result.output`, and
    was the test that went red. A normalizer with a private name is a normalizer with one caller
    (`@roster-is-as-wide-as-the-tables-it-reads`). Stripping the escapes is new here — the original
    collapsed box drawing and wrapping only, which is why it survived colour and the other did not.
    """
    raw = result.output + (result.stderr if result.stderr_bytes else "")
    plain = _ANSI.sub("", raw)
    # The box characters become spaces rather than vanishing: `│ ends a line │ starts` must not weld
    # two words into one, and every run of whitespace then collapses to a single space.
    for glyph in "│┃╭╮╰╯─━┌┐└┘":
        plain = plain.replace(glyph, " ")
    return " ".join(plain.split())


@dataclass(frozen=True)
class CheckWalk:
    """What a static walk read off `ran(...)`/`skipped(...)` calls: the check names, and the sites it
    could not read. Kept apart so a caller asserting an equality can also refuse a blind spot."""

    #: Every check name passed as a string literal, or as a module-level `NAME = "..."` constant.
    names: frozenset[str]
    #: `file:line` of each call whose first argument the walk could not resolve to a string — a name
    #: built at runtime, an attribute (`record.check`). A walk that skipped them silently would report
    #: an equality over the calls it happened to understand.
    unresolved: tuple[str, ...]


def _checks_written_in(paths) -> CheckWalk:
    """Walk `paths` (files, or packages walked recursively) for the checks their record calls name.

    **RM365: the one walker every file-level check-roster guard calls.** The vocabulary-wide guard in
    `test_verification_record.py` had its own copy, and `DERIVED_PRODUCERS` had none, so its `checks`
    field was asserted only to be vocabulary members and fell three `enrich` checks and one
    `literature` check behind what the passes write. A module-
    level `CHECK = "..."` counts as a literal: a pass naming its check once is better code than one
    repeating the string, and a walk blind to the idiom it should encourage would stop covering it.
    """
    names: set[str] = set()
    unresolved: list[str] = []
    files: list[Path] = []
    for path in paths:
        files.extend(sorted(path.rglob("*.py")) if path.is_dir() else [path])
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        constants = {
            node.targets[0].id: node.value.value
            for node in tree.body
            if isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        }
        # The two constructors under any local name they were imported as (`ran as _ran`), called
        # bare or through a module (`verification.ran(...)`), plus the model built directly with a
        # `check=` — every spelling a record can be made with, so a new one cannot slip past unread.
        constructors = {"ran", "skipped"} | {
            alias.asname
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith("verification")
            for alias in node.names
            if alias.name in {"ran", "skipped"} and alias.asname
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            callee = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)
            if callee in constructors and node.args:
                first = node.args[0]
            elif callee == "VerificationRecord":
                first = next((kw.value for kw in node.keywords if kw.arg == "check"), None)
                if first is None:
                    continue
            else:
                continue
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                names.add(first.value)
            elif isinstance(first, ast.Name) and first.id in constants:
                names.add(constants[first.id])
            else:
                unresolved.append(f"{path.name}:{node.lineno}")
    return CheckWalk(names=frozenset(names), unresolved=tuple(unresolved))


@pytest.fixture
def checks_written_in():
    """`_checks_written_in` as a fixture — the importlib-mode route, as `cli_text` explains."""
    return _checks_written_in


@pytest.fixture
def cli_text():
    """`_cli_text` as a fixture, which is how a conftest helper reaches a test under importlib mode.

    `addopts` carries `--import-mode=importlib`, so `from conftest import …` raises
    `ModuleNotFoundError` — a conftest is loaded as a plugin, not placed on `sys.path`. A fixture is
    the supported route and it keeps the helper's single definition.
    """
    return _cli_text


def _rest_batch(
    handler: Callable[[httpx.Request], httpx.Response],
) -> Callable[[httpx.Request], httpx.Response]:
    """A one-rsID REST mock that also answers `POST /variation/:species` (RM401), the way Ensembl does.

    Each id in the batch is put to `handler` as the GET it would be. An id the GET answers 200 for is a
    key of the batch answer, its body as the record; every other id is left out, as Ensembl leaves out
    an id with no record. The resolver asks a left-out id by GET, so a per-id failure the handler raises
    (an outage, a 400, a 5xx) reaches it exactly as it did one GET at a time, and a test written against
    one-rsID mocks keeps its meaning under batching.
    """

    def serve(request: httpx.Request) -> httpx.Response:
        if request.method != "POST" or request.url.path.rstrip("/").split("/")[-2:-1] != ["variation"]:
            return handler(request)
        answer: dict[str, object] = {}
        for rsid in json.loads(request.content)["ids"]:
            single = httpx.Request("GET", request.url.join(f"{request.url.path.rstrip('/')}/{rsid}"))
            try:
                response = handler(single)
            except httpx.HTTPError:
                continue
            if response.status_code == 200:
                response.read()
                answer[rsid] = response.json()
        return httpx.Response(200, json=answer)

    return serve


@pytest.fixture
def rest_batch():
    """`_rest_batch` as a fixture (the importlib-mode route `cli_text` explains)."""
    return _rest_batch


def write_mitomap_dump(path: Path, blocks=BLOCKS) -> Path:
    """A gzipped `pg_dump` fragment in the shape the real one has, plus a table nothing reads."""
    lines = [
        "--",
        "-- PostgreSQL database dump",
        "--",
        "SET statement_timeout = 0;",
        "",
        "COPY mitomap.code (id, codon, aa) FROM stdin;",
        "1\tTTT\tPhe",
        "\\.",
        "",
    ]
    for header, rows in blocks:
        lines.extend([header, *rows, "\\.", ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


@dataclass(frozen=True)
class MitomapCorpus:
    """The synthetic dump, and the row lists a test asserts against.

    Handed out as one object rather than as loose module constants, because the two test modules that
    need it are not importable from each other and a corpus copied into a second file is a corpus
    that drifts — which is the failure the miss lane exists to report about its own parents.
    """

    def write(self, path: Path, blocks=None) -> Path:
        return write_mitomap_dump(path, BLOCKS if blocks is None else blocks)

    def without(self, table: str) -> list:
        """The blocks with one table's COPY removed — the dump-is-short-a-table case."""
        return [b for b in BLOCKS if not b[0].startswith(f"COPY mitomap.{table} ")]

    @property
    def mmutation(self) -> list[str]:
        return list(MMUTATION)

    @property
    def references(self) -> list[str]:
        return list(REFERENCE)

    @property
    def mmutation_links(self) -> list[tuple[str, ...]]:
        return [tuple(row.split("\t")) for row in MMUTATION_REFERENCE]


@pytest.fixture
def mitomap_corpus() -> MitomapCorpus:
    return MitomapCorpus()


@pytest.fixture
def mitomap_dump(tmp_path: Path, mitomap_corpus: MitomapCorpus) -> Path:
    """A gzipped MITOMAP `pg_dump` fragment — the parent every MITOMAP test builds from."""
    return mitomap_corpus.write(tmp_path / "mitomap.dump.sql.gz")


# ── the parents the MITOMAP-miss lane joins (RM171) ─────────────────────────────────────────────
#
# A five-record chrMT ClinVar snapshot, cut through `clinvar_build`'s own VCF path rather than
# hand-written as a parquet, so the join runs against the file the real builder produces. The rows are
# chosen against the corpus above to exercise all four buckets and the one trap: 8993 T>C is a
# *different allele at the same position* as MITOMAP's 8993 T>G, so a position-level join would report
# a photocopy where the exact one correctly reports a miss.

CLINVAR_MT_VCF = """##fileformat=VCFv4.1
##fileDate=2026-06-27
#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO
MT\t3460\t9999\tG\tA\t.\t.\tALLELEID=1;CLNSIG=Pathogenic;CLNREVSTAT=reviewed_by_expert_panel;GENEINFO=MT-ND1:4535
MT\t114\t9998\tC\tT\t.\t.\tALLELEID=2;CLNSIG=Benign;CLNREVSTAT=criteria_provided,_single_submitter
MT\t8993\t9997\tT\tC\t.\t.\tALLELEID=3;CLNSIG=Uncertain_significance;CLNREVSTAT=criteria_provided,_single_submitter
MT\t3243\t9996\tA\tG\t.\t.\tALLELEID=4;CLNSIG=Pathogenic;CLNREVSTAT=reviewed_by_expert_panel
MT\t1555\t9995\tA\tG\t.\t.\tALLELEID=5;CLNSIG=Pathogenic;CLNREVSTAT=reviewed_by_expert_panel
"""


@pytest.fixture
def clinvar_mt_vcf() -> str:
    """The default chrMT VCF text, so a test can build a *newer* ClinVar out of it.

    A fixture rather than an import: a pytest `conftest` is not an importable module, and a second
    copy of the text in the test that needs to modify it is the drift this file exists to avoid.
    """
    return CLINVAR_MT_VCF


@pytest.fixture
def build_clinvar_mt(tmp_path: Path):
    """A factory: `build_clinvar_mt()` writes `<tmp>/clinvar`, `build_clinvar_mt(other)` rebuilds it.

    A factory rather than a plain fixture because one test needs the *same directory* rebuilt from a
    newer file — which is precisely the case the child's parent pin exists to catch.
    """

    def build(vcf_text: str = CLINVAR_MT_VCF) -> Path:
        vcf = tmp_path / "clinvar.vcf.gz"
        with gzip.open(vcf, "wt", encoding="utf-8") as handle:
            handle.write(vcf_text)
        clinvar_build.build_snapshot(vcf, tmp_path / "clinvar")
        return tmp_path / "clinvar"

    return build


@pytest.fixture
def mitomap_snapshot(tmp_path: Path, mitomap_dump: Path) -> Path:
    """A built MITOMAP snapshot — the first parent."""
    build_mitomap_snapshot(
        mitomap_dump, tmp_path / "mitomap", source_last_modified="Mon, 24 Aug 2026 05:01:10 GMT"
    )
    return tmp_path / "mitomap"


@pytest.fixture
def mitomap_miss_snapshot(tmp_path: Path, mitomap_snapshot: Path, build_clinvar_mt) -> Path:
    """The derived increment, built from both parents through the real join."""
    build_miss_snapshot(mitomap_snapshot, build_clinvar_mt(), tmp_path / "miss")
    return tmp_path / "miss"


# ── a fake hub that is a repository, not a recorder (RM386) ─────────────────────────────────────
#
# A `MagicMock` HfApi answers every call and remembers it; it cannot say what a repo *holds* after a
# publish, and it has no head to move. The publisher's defects RM386 closed are each a concurrent
# writer acting between a read and a write, so the instrument has to be a repository: commits with
# parents, a head, a tree per revision, and a hub-side refusal of a commit whose `parent_commit` is
# not the head. Each hook stands for the concurrent writer: `before_write[n]` runs as the n-th write
# call arrives (a foreign commit landing first, or a rebuild of the local directory), and
# `while_sending` runs inside `upload_folder` after its precondition and before it reads the folder
# (a rebuild landing while the hub is reading).


def git_blob_id(data: bytes) -> str:
    """The id git (and the hub's tree listing) gives a non-LFS file: sha1 over `blob <len>\\0<bytes>`."""
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


class FakeHub:
    """One git-backed dataset repo, answering the `HfApi` calls the publisher makes (RM386).

    It behaves as `huggingface_hub` 2.0 does where the publisher depends on it: a write that changes
    nothing is skipped and answered with the *current* head, its precondition never checked; and with
    `parts` set, `upload_folder` commits in two parts, the precondition riding the first only, as the
    library's pipelined uploader does. A commit's description is its `message` in `list_repo_commits`.
    """

    #: What the hub stores as LFS here, as a dataset repo's default `.gitattributes` makes it.
    LFS_SUFFIXES = (".parquet",)

    def __init__(self, repo_id: str, files: dict[str, bytes] | None, scratch: Path) -> None:
        self.repo_id = repo_id
        self.token = "hf_test_token"
        self.scratch = scratch
        self.trees: dict[str, dict[str, bytes]] = {}
        self.history: list[str] = []
        self.parents: dict[str, str | None] = {}
        self.messages: dict[str, str] = {}
        self.descriptions: dict[str, str] = {}
        self.reads: list[tuple[str, str | None]] = []
        #: Every write call as `(method, keyword arguments)`, in order — for what a test asserts about a
        #: call's arguments rather than about what the repo holds afterwards.
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.writes = 0
        self.before_write: dict[int, Callable[[], None]] = {}
        self.while_sending: Callable[[], None] | None = None
        #: When set, `upload_folder` commits its files in two parts and runs this between them.
        self.between_parts: Callable[[], None] | None = None
        self._record(
            {".gitattributes": b"*.parquet filter=lfs diff=lfs merge=lfs -text\n", **(files or {})}, "init"
        )

    # ── the repository ────────────────────────────────────────────────────────────────────────────

    @property
    def head(self) -> str:
        return self.history[-1]

    def tree(self, revision: str | None = None) -> dict[str, bytes]:
        return dict(self.trees[self._resolve(revision)])

    def foreign_commit(self, changes: dict[str, bytes | None], message: str = "a concurrent writer") -> str:
        """Another publisher's commit, on top of the head: bytes to add, `None` to delete."""
        tree = self.tree()
        for path, data in changes.items():
            if data is None:
                tree.pop(path, None)
            else:
                tree[path] = data
        return self._record(tree, message)

    def _record(self, tree: dict[str, bytes], message: str, description: str = "") -> str:
        parent = self.history[-1] if self.history else None
        oid = hashlib.sha1(f"{parent}:{message}:{len(self.history)}".encode()).hexdigest()
        self.trees[oid] = dict(tree)
        self.parents[oid] = parent
        self.messages[oid] = message
        self.descriptions[oid] = description
        self.history.append(oid)
        return oid

    def _resolve(self, revision: str | None) -> str:
        if revision in (None, "main"):
            return self.head
        if revision not in self.trees:
            raise KeyError(f"no revision {revision} in {self.repo_id}")
        return revision

    def _arrive(self, method: str, arguments: dict[str, Any]) -> None:
        """A write arriving: recorded, and the concurrent writer, if any, acts first."""
        self.calls.append((method, arguments))
        hook = self.before_write.get(self.writes)
        self.writes += 1
        if hook is not None:
            hook()

    def _land(self, tree: dict[str, bytes], message: str, description: str, parent_commit: str | None) -> str:
        """Commit `tree` as the hub does: an unchanged tree is skipped and answered with the head (no
        precondition checked), otherwise a stale `parent_commit` is refused."""
        if tree == self.tree():
            return self.head
        if parent_commit is not None and parent_commit != self.head:
            url = f"https://huggingface.co/api/datasets/{self.repo_id}/commit/main"
            raise HfHubHTTPError(
                f"412 Precondition Failed: parent {parent_commit} is not the head {self.head}",
                response=httpx.Response(412, request=httpx.Request("POST", url)),
            )
        return self._record(tree, message, description)

    # ── the `HfApi` surface ───────────────────────────────────────────────────────────────────────

    def create_repo(self, repo_id: str, **kwargs: Any) -> None:
        assert repo_id == self.repo_id

    def repo_info(self, repo_id: str, *, revision: str | None = None, **kwargs: Any) -> SimpleNamespace:
        self.reads.append(("repo_info", revision))
        return SimpleNamespace(sha=self._resolve(revision))

    def list_repo_files(self, repo_id: str, *, revision: str | None = None, **kwargs: Any) -> list[str]:
        self.reads.append(("list_repo_files", revision))
        return sorted(self.tree(revision))

    def list_repo_tree(
        self, repo_id: str, path_in_repo: str | None = None, *, revision: str | None = None, **kwargs: Any
    ) -> list[RepoFile]:
        self.reads.append(("list_repo_tree", revision))
        entries = []
        for path, data in sorted(self.tree(revision).items()):
            lfs = None
            if path.endswith(self.LFS_SUFFIXES):
                lfs = {"size": len(data), "oid": hashlib.sha256(data).hexdigest(), "pointerSize": 134}
            entries.append(RepoFile(path=path, size=len(data), oid=git_blob_id(data), lfs=lfs))
        return entries

    def list_repo_commits(
        self, repo_id: str, *, revision: str | None = None, **kwargs: Any
    ) -> list[SimpleNamespace]:
        self.reads.append(("list_repo_commits", revision))
        commits, oid = [], self._resolve(revision)
        while oid is not None:
            commits.append(
                SimpleNamespace(commit_id=oid, title=self.messages[oid], message=self.descriptions[oid])
            )
            oid = self.parents[oid]
        return commits

    def file_exists(self, repo_id: str, filename: str, *, revision: str | None = None, **kwargs: Any) -> bool:
        self.reads.append(("file_exists", revision))
        return filename in self.tree(revision)

    def download(self, repo_id: str, filename: str, *, revision: str | None = None, **kwargs: Any) -> str:
        """`hf_hub_download`, from this repo at `revision`."""
        self.reads.append(("hf_hub_download", revision))
        target = self.scratch / self._resolve(revision) / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(self.tree(revision)[filename])
        return str(target)

    def create_commit(
        self,
        repo_id: str,
        operations: list[Any],
        *,
        commit_message: str,
        commit_description: str | None = None,
        parent_commit: str | None = None,
        **kwargs: Any,
    ) -> SimpleNamespace:
        self._arrive(
            "create_commit",
            {
                "operations": operations,
                "commit_message": commit_message,
                "parent_commit": parent_commit,
                **kwargs,
            },
        )
        tree = self.tree()
        for op in operations:
            if isinstance(op, CommitOperationDelete):
                if op.path_in_repo not in tree:
                    raise RemoteEntryNotFoundError(
                        f"A file with this name doesn't exist: {op.path_in_repo}",
                        response=httpx.Response(404, request=httpx.Request("POST", "https://hub")),
                    )
                del tree[op.path_in_repo]
                continue
            source = op.path_or_fileobj
            tree[op.path_in_repo] = source if isinstance(source, bytes) else Path(source).read_bytes()
        return SimpleNamespace(oid=self._land(tree, commit_message, commit_description or "", parent_commit))

    def upload_folder(
        self,
        *,
        repo_id: str,
        folder_path: str,
        path_in_repo: str = "",
        allow_patterns: list[str] | None = None,
        delete_patterns: list[str] | None = None,
        commit_message: str | None = None,
        commit_description: str | None = None,
        parent_commit: str | None = None,
        **kwargs: Any,
    ) -> SimpleNamespace:
        self._arrive(
            "upload_folder",
            {
                "folder_path": folder_path,
                "path_in_repo": path_in_repo,
                "allow_patterns": allow_patterns,
                "delete_patterns": delete_patterns,
                "commit_message": commit_message,
                "parent_commit": parent_commit,
                **kwargs,
            },
        )
        if self.while_sending is not None:
            self.while_sending()
        message, description = commit_message or "Upload folder", commit_description or ""
        root = Path(folder_path)
        on_disk = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
        names = list(filter_repo_objects(on_disk, allow_patterns=allow_patterns))
        parts = [names[: len(names) // 2], names[len(names) // 2 :]] if self.between_parts else [names]
        tree = self.tree()
        if delete_patterns:
            for path in filter_repo_objects(sorted(tree), allow_patterns=delete_patterns):
                del tree[path]
        oid = self.head
        for number, part in enumerate(parts):
            if number:
                self.between_parts()
                tree = self.tree()
            for name in part:
                tree[f"{path_in_repo}{name}"] = (root / name).read_bytes()
            # The precondition rides the first part only, as the library's pipelined uploader does.
            oid = self._land(
                tree,
                message if not number else f"{message} (part 2)",
                description,
                parent_commit if not number else None,
            )
        return SimpleNamespace(oid=oid)

    def delete_files(
        self,
        repo_id: str,
        delete_patterns: list[str],
        *,
        commit_message: str | None = None,
        parent_commit: str | None = None,
        **kwargs: Any,
    ) -> SimpleNamespace:
        self._arrive(
            "delete_files",
            {
                "delete_patterns": delete_patterns,
                "commit_message": commit_message,
                "parent_commit": parent_commit,
            },
        )
        tree = self.tree()
        for path in filter_repo_objects(sorted(tree), allow_patterns=delete_patterns):
            del tree[path]
        return SimpleNamespace(oid=self._land(tree, commit_message or "Delete files", "", parent_commit))


@pytest.fixture
def fake_hub(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., FakeHub]:
    """Install a `FakeHub` as the hub every `HfApi(...)` and `hf_hub_download` in this test reaches."""

    def install(repo_id: str, files: dict[str, bytes] | None = None) -> FakeHub:
        hub = FakeHub(repo_id, files, tmp_path / "fake-hub-downloads")
        monkeypatch.setattr(huggingface_hub, "HfApi", lambda *args, **kwargs: hub)
        monkeypatch.setattr(huggingface_hub, "get_token", lambda: "hf_test_token")
        monkeypatch.setattr(huggingface_hub, "hf_hub_download", hub.download)
        return hub

    return install


# ── a Hugging Face stand-in on loopback, for the remote snapshot reads (RM430) ──────────────────


class LoopbackHub:
    """The two Hub routes a `RemoteSnapshots` reads, served from local directories on 127.0.0.1.

    `GET /api/datasets/<repo>/revision/<rev>` answers the commit and its file list, as the Hub does, and
    `HEAD`/`GET /datasets/<repo>/resolve/<commit>/<path>` serves a file with HTTP range requests (206),
    which is how duckdb's `httpfs` reads a parquet footer and the row groups it needs. A repo is
    published as a directory under a commit; publishing it again under another commit moves `main` and
    keeps the old commit readable, so a pinned reader can be shown to stay on its commit.

    Every request is recorded (`requests`: method, path, range) with the bytes it was sent
    (`bytes_sent`), and `fail` maps a path fragment to a status the next matching requests get, which
    is how a 429 or an outage is staged on one file.
    """

    def __init__(self) -> None:
        self.repos: dict[str, dict[str, Path]] = {}
        self.main: dict[str, str] = {}
        self.requests: list[tuple[str, str, str | None]] = []
        #: The `Authorization` header of every request, in order (`None` where none was sent).
        self.authorization: list[str | None] = []
        self.bytes_sent = 0
        self.fail: dict[str, int] = {}
        self._lock = threading.Lock()
        hub = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args: object) -> None:  # the suite's output stays quiet
                pass

            def do_GET(self) -> None:
                hub._serve(self, head=False)

            def do_HEAD(self) -> None:
                hub._serve(self, head=True)

        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.base_url = f"http://127.0.0.1:{self._server.server_address[1]}"

    def publish(self, repo: str, root: Path, commit: str) -> str:
        """Serve `root` as `repo` at `commit`, which `main` now names."""
        self.repos.setdefault(repo, {})[commit] = Path(root)
        self.main[repo] = commit
        return commit

    def paths(self, method: str | None = None) -> list[str]:
        """The paths asked, in order (only `method`'s when given)."""
        return [path for m, path, _range in self.requests if method is None or m == method]

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _send(
        self,
        handler: http.server.BaseHTTPRequestHandler,
        status: int,
        body: bytes,
        head: bool,
        **headers: str,
    ) -> None:
        handler.send_response(status)
        for name, value in {"Content-Length": str(len(body)), **headers}.items():
            handler.send_header(name, value)
        handler.end_headers()
        if not head:
            handler.wfile.write(body)
            with self._lock:
                self.bytes_sent += len(body)

    def _serve(self, handler: http.server.BaseHTTPRequestHandler, *, head: bool) -> None:
        path = handler.path.split("?", 1)[0]
        with self._lock:
            self.requests.append((handler.command, path, handler.headers.get("Range")))
            self.authorization.append(handler.headers.get("Authorization"))
        failing = next((status for fragment, status in self.fail.items() if fragment in path), None)
        if failing is not None:
            self._send(
                handler,
                failing,
                b"refused by the test",
                head,
                **({"Retry-After": "46"} if failing == 429 else {}),
            )
            return
        if path.startswith("/api/datasets/") and "/revision/" in path:
            repo, revision = path.removeprefix("/api/datasets/").split("/revision/", 1)
            commit = self.main.get(repo) if revision == "main" else revision
            root = self.repos.get(repo, {}).get(commit or "")
            if root is None:
                self._send(handler, 404, b'{"error": "Repository not found"}', head)
                return
            files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
            body = json.dumps(
                {"id": repo, "sha": commit, "siblings": [{"rfilename": f} for f in files]}
            ).encode()
            self._send(handler, 200, body, head, **{"Content-Type": "application/json"})
            return
        for repo, commits in self.repos.items():
            prefix = f"/datasets/{repo}/resolve/"
            if not path.startswith(prefix):
                continue
            commit, _, relative = path.removeprefix(prefix).partition("/")
            root = commits.get(commit)
            target = root / relative if root is not None else None
            if target is None or not target.is_file():
                break
            data = target.read_bytes()
            wanted = handler.headers.get("Range")
            if wanted:
                first, last = re.match(r"bytes=(\d+)-(\d*)", wanted).groups()
                start, end = int(first), int(last) if last else len(data) - 1
                end = min(end, len(data) - 1)
                self._send(
                    handler,
                    206,
                    data[start : end + 1],
                    head,
                    **{"Content-Range": f"bytes {start}-{end}/{len(data)}", "Accept-Ranges": "bytes"},
                )
            else:
                self._send(handler, 200, data, head, **{"Accept-Ranges": "bytes"})
            return
        self._send(handler, 404, b"Entry not found", head)


@pytest.fixture
def loopback_hub():
    """A `LoopbackHub` for the test, shut down after it (RM430's Hugging Face stand-in)."""
    hub = LoopbackHub()
    try:
        yield hub
    finally:
        hub.close()


def _httpfs_loads() -> bool:
    """Whether duckdb's `httpfs` loads from this machine's install, auto-install off (nothing is fetched)."""
    connection = duckdb.connect(":memory:")
    try:
        connection.execute("SET autoinstall_known_extensions = false")
        connection.execute("LOAD httpfs")
    except duckdb.Error:
        return False
    finally:
        connection.close()
    return True


#: Why a test that reads over HTTP through duckdb is skipped: the extension is installed ahead of time
#: (`python -c "import duckdb; duckdb.connect().install_extension('httpfs')"`, CI does it), never
#: fetched by a test.
HTTPFS_MISSING = "duckdb's httpfs extension is not installed here, and no test fetches it"


@pytest.fixture
def httpfs() -> None:
    """Skip a test that reads over HTTP through duckdb when `httpfs` is not installed (RM430)."""
    if not _httpfs_loads():
        pytest.skip(HTTPFS_MISSING)


# ── a split Ensembl core attested by its manifest (RM431's rsID index) ─────────────────────────

#: The release RM381's slice was copied from (its README): the label a split core fixture states.
ENSEMBL_SPLIT_RELEASE = "ensembl-variation-2026_07_13-vep116.0"
_SPLIT_SLICE = (
    Path(__file__).resolve().parents[2]
    / "assets"
    / "ensembl_split_multialt"
    / "split"
    / "data"
    / "homo_sapiens-split.parquet"
)
#: Rows added to RM381's slice, from `test_ensembl_non_nucleotide.py`'s snapshot (real records): an
#: empty alt, a lengthless symbolic alt, and `rs1603142144` at two loci (an N-masked chrY row and a
#: placeable chrX one), so an rsID with no nucleotide allele and an rsID at two places are both covered.
_SPLIT_EXTRA_ROWS = (
    ("1", 2651767, "T", "", "rs2100212723"),
    ("1", 13191002, "AAAGAA", "<.>", "rs1553186440"),
    ("Y", 10277, "C" + "N" * 40, "CCC", "rs1603142144"),
    ("X", 10277, "C", "CCC", "rs1603142144"),
)


@pytest.fixture
def ensembl_split_core() -> Callable[..., Path]:
    """A factory: a split Ensembl core at `root`, one file per chromosome, attested by a `manifest.json`.

    RM381's real slice plus `_SPLIT_EXTRA_ROWS`, typed as the published files are (`start` and `row_idx`
    `UINTEGER`), with the manifest's per-file size and sha256 and its `release_id` (`release`, by default
    the slice's own); `drop` removes an rsID's rows. A pull record is not written: an unrecorded cache is
    the one a reader takes as is.
    """

    def build(
        root: Path,
        *,
        release: str = ENSEMBL_SPLIT_RELEASE,
        drop: tuple[str, ...] = (),
    ) -> Path:
        data = Path(root) / "data"
        data.mkdir(parents=True)
        con = duckdb.connect()
        try:
            added = ", ".join(
                f"('{chrom}', {start}, '{ref}', '{alt}', '{rsid}', {900000000 + i})"
                for i, (chrom, start, ref, alt, rsid) in enumerate(_SPLIT_EXTRA_ROWS)
            )
            con.execute(
                f"CREATE TABLE core AS SELECT chrom, start, ref, alt, id, row_idx FROM read_parquet('{_SPLIT_SLICE}') "
                f"UNION ALL SELECT c, CAST(s AS UINTEGER), r, a, i, CAST(x AS UINTEGER) FROM (VALUES {added}) "
                "AS t(c, s, r, a, i, x)"
            )
            if drop:
                con.execute("DELETE FROM core WHERE id IN (" + ", ".join(f"'{d}'" for d in drop) + ")")
            files = []
            for (chrom,) in con.execute("SELECT DISTINCT chrom FROM core ORDER BY 1").fetchall():
                target = data / f"homo_sapiens-chr{chrom}.parquet"
                con.execute(
                    f"COPY (SELECT * FROM core WHERE chrom = '{chrom}' ORDER BY start, row_idx) TO '{target}' "
                    "(FORMAT parquet)"
                )
                payload = target.read_bytes()
                files.append(
                    {
                        "path": f"data/{target.name}",
                        "group": "core",
                        "chrom": chrom,
                        "bytes": len(payload),
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    }
                )
        finally:
            con.close()
        (Path(root) / "manifest.json").write_text(json.dumps({"release_id": release, "files": files}))
        return Path(root)

    return build


@pytest.fixture
def ipd_files(tmp_path: Path) -> Path:
    """Invented rows in the curators' file format. No upstream data slice is redistributed."""
    directory = tmp_path / "ipd-input"
    directory.mkdir()
    repo = "https://github.com/ANHIG/IMGTHLA"
    raw = "https://raw.githubusercontent.com/ANHIG/IMGTHLA/Latest"
    tables = {
        "Allelelist.txt": (
            "AlleleID,Allele\n"
            "HLA91001,A*02:01:09:01\nHLA91002,B*57:01:08N\nHLA91003,DRB1*15:01:04\n"
            "HLA91004,A*04:011:01\nHLA91005,A*11:03:07L\n"
        ),
        "Deleted_alleles.txt": (
            "# Deleted Alleles\nAlleleID,Allele,Description\n"
            'HLA92001,A*03:12,"Renamed, after review"\n'
            "HLA92002,A*02:01:09:01,Previous assignment withdrawn\n"
            "HLA92003,A*0219N,Historical spelling\n"
            # The real file's second section (3.66.0): a title line, the header again, then rows.
            "# Alleles With Suffix Changes\nAlleleID,Allele,Description\n"
            "HLA92004,A*01:159,Suffix added to allele becoming A*01:159Q (October 2019)\n"
        ),
    }
    for filename, rows in tables.items():
        (directory / filename).write_text(
            f"# file: {filename}\n# date: 2026-10-14\n# version: IPD-IMGT/HLA 3.66.0\n"
            f"# origin: {repo}/{filename}\n# repository: {raw}/{filename}\n"
            f"# author: IPD Team (ipdsubs@anthonynolan.org)\n{rows}",
            encoding="utf-8",
        )
    (directory / "LICENCE.md").write_text(
        # The real licence's shape (3.66.0), wrapped prose included; the papers are invented.
        "We have chosen to apply the Creative Commons Attribution-NoDerivs License to all\n"
        "copyrightable parts. You may make commercial use provided you give us credit by citing\n"
        "the following;\n\n\nAuthor A\nPaper A\nJournal (2026)\n\nAuthor B\nPaper B\n\nAuthor C: Paper C\n\n"
        "We are strongly opposed to the mirroring of the data contained on our sites.\n\n"
        "FUNDING\nNot a term.\n",
        encoding="utf-8",
    )
    return directory


@pytest.fixture
def fasta(tmp_path: Path) -> Path:
    source = next((Path(__file__).resolve().parents[2] / "assets/grch38_mt_fasta").glob("*.fa"))
    path = tmp_path / "local MT.fa"
    shutil.copyfile(source, path)
    shutil.copyfile(f"{source}.fai", f"{path}.fai")
    return path


@pytest.fixture
def recorded_alignment_window(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ask for flanks the small recorded chromosome excerpts can supply in full."""
    monkeypatch.setattr("just_dna_enricher.sequences._LEFT_ALIGN_WINDOW", 16)
