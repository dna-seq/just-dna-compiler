"""Reading a credential from `.env` exports nothing into the host's environment (RM301, S124).

Every client used to call `locations.load_env()`, which is `load_dotenv(..., override=False)`: it copies
the *whole* file into `os.environ`. just-module-creator resolves its own settings in layers and reports
which layer each value came from, and after constructing one of our clients every value in its `.env`
read as an exported shell variable. `env_value` reads the one key with the same precedence (an exported
variable wins, an exported empty string stays empty) and writes nothing.

RM100's guarantee still holds and is asserted beside it: the credential reaches the client from a
`.env` alone, whatever the call order.

**The probes run in a subprocess.** The point is what a constructor leaves behind in `os.environ`, and
an in-process test inherits whatever the developer has exported and whatever an earlier test loaded.
"""

import ast
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from unittest.mock import Mock

import huggingface_hub
import just_dna_enricher
import pytest
from just_dna_enricher import locations, net, resolver
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, lane_status
from just_dna_enricher.cli.cache_commands import _published_release
from just_dna_enricher.ensembl_rsid_index_build import INDEX_GLOB, build_rsid_index
from just_dna_enricher.locations import env_value, missing_credential_reason
from just_dna_enricher.verification import examples
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

_FILE = {
    "NCBI_API_KEY": "ncbi-from-dotenv",
    "JUST_DNA_CONTACT_EMAIL": "curator@dotenv.invalid",
    "PHARMVAR_API_KEY": "pharmvar-from-dotenv",
    "JUST_DNA_HTTP_RETRY_ATTEMPTS": "7",
    "A_HOST_SETTING_THE_ENRICHER_NEVER_READS": "host-owned",
}

_PROBE = """
import json, os
from just_dna_enricher.eutils import EutilsSettings
from just_dna_enricher.literature import CrossrefClient, PmcIdConverterClient
from just_dna_enricher.pharmvar import PharmVarClient
from just_dna_enricher.net import retry_attempts

eutils = EutilsSettings()
crossref = CrossrefClient()
converter = PmcIdConverterClient()
pharmvar = PharmVarClient()
print(json.dumps({
    "ncbi": eutils.api_key,
    "eutils_email": eutils.email,
    "crossref_email": crossref.contact_email,
    "converter_email": converter.contact_email,
    "pharmvar": pharmvar.configured,
    "attempts": retry_attempts(3),
    "exported": sorted(k for k in %r if k in os.environ),
}))
"""


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A working directory whose `.env` is the only place any of these variables exists."""
    work = tmp_path / "work"
    work.mkdir()
    (work / ".env").write_text("".join(f"{k}={v}\n" for k, v in _FILE.items()), encoding="utf-8")
    return work


def _probe(cwd: Path, **exported: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in _FILE}
    env.update(exported)
    done = subprocess.run(
        [sys.executable, "-c", _PROBE % (sorted(_FILE),)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_the_clients_read_their_credentials_from_the_dotenv_and_export_none_of_it(workspace: Path) -> None:
    seen = _probe(workspace)
    assert seen["ncbi"] == _FILE["NCBI_API_KEY"]
    email = _FILE["JUST_DNA_CONTACT_EMAIL"]
    assert (seen["eutils_email"], seen["crossref_email"], seen["converter_email"]) == (email, email, email)
    assert seen["pharmvar"] is True
    assert seen["attempts"] == int(_FILE["JUST_DNA_HTTP_RETRY_ATTEMPTS"])
    assert seen["exported"] == [], "a client exported the .env into the host's environment"


def test_an_exported_variable_still_wins_over_the_file(workspace: Path) -> None:
    seen = _probe(workspace, NCBI_API_KEY="ncbi-exported")
    assert seen["ncbi"] == "ncbi-exported"
    assert seen["exported"] == ["NCBI_API_KEY"]


@pytest.mark.parametrize("exported", ["from-process", "", None])
def test_credential_interpolation_prefers_even_an_empty_export(workspace: Path, exported: str | None) -> None:
    source = "A_HOST_SETTING_THE_ENRICHER_NEVER_READS"
    (workspace / ".env").write_text(
        f"{source}={_FILE[source]}\nNCBI_API_KEY=ncbi-${{{source}}}\n", encoding="utf-8"
    )
    overrides = {} if exported is None else {source: exported}
    seen = _probe(workspace, **overrides)
    assert seen["ncbi"] == f"ncbi-{overrides.get(source, _FILE[source])}"
    assert set(seen["exported"]) == set(overrides)


def test_an_exported_empty_value_stays_empty_and_the_two_empties_are_told_apart(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(workspace)
    monkeypatch.setenv("PHARMVAR_API_KEY", "")
    assert env_value("PHARMVAR_API_KEY") == ""
    assert "unset PHARMVAR_API_KEY" in missing_credential_reason("PHARMVAR_API_KEY")

    (workspace / ".env").write_text("PHARMVAR_API_KEY=\n", encoding="utf-8")
    monkeypatch.delenv("PHARMVAR_API_KEY")
    assert env_value("PHARMVAR_API_KEY") == ""
    assert "set EMPTY in the `.env`" in missing_credential_reason("PHARMVAR_API_KEY")
    assert "PHARMVAR_API_KEY" not in os.environ


def test_the_retry_floor_rereads_an_exported_value_after_memoizing_the_file(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(workspace)
    # Both memo cells are restored afterwards: leaving `_file_attempts` at this `.env`'s value raised
    # the retry floor for every later test in the process.
    monkeypatch.setattr(net, "_env_loaded", False)
    monkeypatch.setattr(net, "_file_attempts", None)
    monkeypatch.delenv(net.RETRY_ATTEMPTS_ENV, raising=False)
    assert net.retry_attempts(3) == int(_FILE["JUST_DNA_HTTP_RETRY_ATTEMPTS"])
    monkeypatch.setenv(net.RETRY_ATTEMPTS_ENV, "9")
    assert net.retry_attempts(3) == 9
    assert net.RETRY_ATTEMPTS_ENV in os.environ and os.environ[net.RETRY_ATTEMPTS_ENV] == "9"


@pytest.mark.parametrize("override", [False, True], ids=["base", "lane"])
@pytest.mark.parametrize("built", [False, True], ids=["scan", "index"])
def test_rsid_index_reader_agrees_with_cache_status(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    ensembl_split_core: Callable[[Path], Path],
    override: bool,
    built: bool,
) -> None:
    lane = LANES_BY_NAME["ensembl_rsid_index"]
    parent = LANES_BY_NAME["ensembl"]
    base = workspace / "base"
    place = (workspace / "override" if override else base) / lane.subdir
    settings = {locations.CACHE_BASE_VAR: str(base)}
    if override:
        settings[lane.env_var] = str(place)
    (workspace / ".env").write_text("".join(f"{k}={v}\n" for k, v in settings.items()), encoding="utf-8")
    monkeypatch.chdir(workspace)
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    for key in (locations.CACHE_BASE_VAR, parent.env_var, lane.env_var):
        monkeypatch.delenv(key, raising=False)
    # Even a regression that skips the file must never visit the developer's platform cache.
    monkeypatch.setattr(locations, "user_cache_dir", Mock(return_value=str(workspace / "platform")))
    core = ensembl_split_core(base / parent.subdir)
    if built:
        build_rsid_index(core, place)
    note = Mock()
    monkeypatch.setattr(resolver, "_note_scan", note)
    assert parent.resolve() == core
    (status,) = lane_status([lane])
    assert status.looked_in == place
    assert status.state == ("present" if built else "absent")
    payload = resolver._rsid_index_beside(core)
    if built:
        assert payload == status.looked_in / SNAPSHOT_DATA_DIRNAME / INDEX_GLOB
    else:
        assert payload is None
        note.assert_called_once_with(status.looked_in, core, explicit=False)
    assert settings.keys().isdisjoint(os.environ)


@pytest.mark.parametrize("exported", [None, "from-process", ""], ids=["file", "process", "stored"])
def test_published_release_passes_the_hub_token(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, exported: str | None
) -> None:
    monkeypatch.chdir(workspace)
    (workspace / ".env").write_text("HF_TOKEN=from-file\n", encoding="utf-8")
    if exported is None:
        monkeypatch.delenv("HF_TOKEN", raising=False)
    else:
        monkeypatch.setenv("HF_TOKEN", exported)
    filesystem = Mock()
    filesystem.return_value.get.side_effect = FileNotFoundError
    monkeypatch.setattr(huggingface_hub, "HfFileSystem", filesystem)
    monkeypatch.setattr(huggingface_hub, "get_token", lambda: "stored")
    repo = next(lane.publish_repo for lane in CACHE_LANES if lane.publish_repo is not None)
    assert _published_release(repo) == "nothing published"
    expected = "from-file" if exported is None else exported or "stored"
    filesystem.assert_called_once_with(token=expected)
    assert os.environ.get("HF_TOKEN") == exported


def test_no_raw_getenv_for_cache_variables_outside_locations() -> None:
    package = Path(just_dna_enricher.__file__).parent
    keys = {locations.CACHE_BASE_VAR, *(lane.env_var for lane in CACHE_LANES)}
    callers: list[str] = []
    for path in sorted(package.rglob("*.py")):
        if path == package / "locations.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = {
            alias.asname: alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
            if alias.asname
        }
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call):
                continue
            name = getattr(call.func, "id", None) or getattr(call.func, "attr", None)
            if aliases.get(name, name) != "getenv":
                continue
            arg = (
                call.args[0]
                if call.args
                else next((kw.value for kw in call.keywords if kw.arg == "key"), None)
            )
            key = getattr(arg, "id", None) or getattr(arg, "attr", "")
            key = aliases.get(key, key)
            if (
                key == "CACHE_BASE_VAR"
                or key.endswith("_CACHE_VAR")
                or (isinstance(arg, ast.Constant) and arg.value in keys)
            ):
                callers.append(f"{path.relative_to(package)}:{call.lineno}")
    assert not callers, f"{len(callers)} raw cache reads outside locations: {examples(callers)}"


def test_no_library_path_exports_the_dotenv() -> None:
    """Only the public opt-in loader may call load_dotenv. No library caller may invoke either."""
    package = Path(just_dna_enricher.__file__).parent
    callers: list[str] = []
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package)
        if relative.parts[0] == "cli":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        aliases = {
            alias.asname: alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
            if alias.asname and alias.name in {"load_env", "load_dotenv"}
        }
        allowed = {
            call
            for function in tree.body
            if relative == Path("locations.py")
            and isinstance(function, ast.FunctionDef)
            and function.name == "load_env"
            for call in ast.walk(function)
            if isinstance(call, ast.Call)
        }
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            name = aliases.get(name, name)
            if name == "load_env" or (name == "load_dotenv" and node not in allowed):
                callers.append(f"{relative}:{node.lineno} {name}")
    assert not callers, f"{len(callers)} exporting calls in the library: {examples(callers)}"
