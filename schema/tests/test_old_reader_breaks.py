"""The upgrade note lists the closed members that a reader of the last release rejects."""

import importlib
import importlib.util
import inspect
import json
import os
import pkgutil
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import just_dna_format
import pytest
from just_dna_format import vocab
from just_dna_format.base import field_vocabularies
from pydantic import BaseModel

_ROOT = Path(__file__).resolve().parents[2]
_PACKAGE = Path("schema/src/just_dna_format")
_TAG = "v0.14.0"
#: The upgrade note of the release after `_TAG`. It is written when the first new closed member lands; until then
#: there is none, and a new member with no note is the failure.
_NOTE = _ROOT / "docs/INTEGRATION_0_15.md"
_READER = Path(__file__).with_name("closed_vocabularies.py")


def _reader_module() -> ModuleType:
    """The registry `closed_vocabularies.py` keeps, loaded by path: it is a script run under a tag's package
    as well as a module, and pytest's importlib mode puts no test directory on `sys.path`."""
    spec = importlib.util.spec_from_file_location("closed_vocabularies", _READER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_REGISTRY = _reader_module()
NOT_IN_THE_UPGRADE_NOTE: dict[str, str] = _REGISTRY.NOT_IN_THE_UPGRADE_NOTE


def _vocabularies(source: Path) -> dict[str, list[str]]:
    output = subprocess.check_output(
        [sys.executable, _READER], env={**os.environ, "PYTHONPATH": str(source)}, text=True
    )
    return json.loads(output)


def _new_closed_members(tmp_path: Path, git_output: Callable[..., str | None]) -> set[tuple[str, str]]:
    # Load the tag's own dependencies too: several sets are derived from another module.
    listing = git_output("ls-tree", "-r", "--name-only", _TAG, "--", str(_PACKAGE))
    assert listing
    for path in map(Path, listing.splitlines()):
        if path.suffix == ".py":
            source = git_output("show", f"{_TAG}:{path}")
            assert source is not None
            target = tmp_path / path.relative_to(_PACKAGE.parent)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source, encoding="utf-8")
    old = _vocabularies(tmp_path)
    now = _vocabularies(_ROOT / _PACKAGE.parent)
    return {
        (name, member)
        for name, members in now.items()
        if name not in NOT_IN_THE_UPGRADE_NOTE
        for member in set(members).difference(old.get(name, ()))
    }


def test_upgrade_note_lists_new_closed_members(
    tmp_path: Path, git_output: Callable[..., str | None], release_tags: list[str]
) -> None:
    if _TAG not in release_tags:
        pytest.skip(f"no full history with {_TAG} here; nothing to measure")
    new = _new_closed_members(tmp_path, git_output)
    if not _NOTE.exists():
        assert not new, f"new closed members since {_TAG} and no {_NOTE.name} to list them: {sorted(new)}"
        return
    note = _NOTE.read_text(encoding="utf-8")
    section = note.split("# Old-reader breaks\n", 1)[1].split("\n#", 1)[0]
    rows = re.findall(r"^\| (.+?) \| `([^`\n]+)` \|$", section, re.MULTILINE)
    declared = {(name, member) for labels, member in rows for name in re.findall(r"`(\w+)`", labels)}
    assert new == declared


def _bindings() -> tuple[dict[str, set[tuple[str, str]]], dict[str, set[str]]]:
    """Every closed binding in the format tier, keyed by the `vocab` set it binds: `{set: {(model, field)}}`
    from the field markers (matched by members, since a marker carries its own name), and `{set: {module}}`
    for a direct `check_vocab` call."""
    sets = {name: value for name, value in vars(vocab).items() if isinstance(value, frozenset)}
    fields: dict[str, set[tuple[str, str]]] = {}
    calls: dict[str, set[str]] = {}
    for info in pkgutil.walk_packages(just_dna_format.__path__, "just_dna_format."):
        module = importlib.import_module(info.name)
        for name in _REGISTRY._validated_sets(module):
            calls.setdefault(name, set()).add(module.__name__)
        for value in vars(module).values():
            if (
                inspect.isclass(value)
                and issubclass(value, BaseModel)
                and value.__module__ == module.__name__
            ):
                for field, marker in field_vocabularies(value).items():
                    for name, members in sets.items():
                        if set(marker["options"]) == members:
                            fields.setdefault(name, set()).add((value.__name__, field))
    return fields, calls


def test_a_set_left_out_of_the_upgrade_note_is_bound_by_no_published_field() -> None:
    """The exemption's reason, asserted: no model of a manifest, a spec or a verification document binds an
    exempt set, by a field marker or a `check_vocab` call. The premise first, since an empty walk proves
    nothing: the same walk finds `Compilation.warnings_summary` bound to the warning codes."""
    fields, calls = _bindings()
    assert ("Compilation", "warnings_summary") in fields["VALID_WARNING_CODES"]
    assert "just_dna_format.manifest" in calls["VALID_WARNING_CODES"]
    bound = {(name, site) for name in NOT_IN_THE_UPGRADE_NOTE for site in fields.get(name, set())}
    called = {(name, module) for name in NOT_IN_THE_UPGRADE_NOTE for module in calls.get(name, set())}
    assert bound | called == set()
    assert all(reason.strip() for reason in NOT_IN_THE_UPGRADE_NOTE.values())
    assert set(NOT_IN_THE_UPGRADE_NOTE) <= {
        name for name, value in vars(vocab).items() if isinstance(value, frozenset)
    }


def test_the_upgrade_note_names_each_set_it_leaves_out() -> None:
    """One line stays in § 1 for each exempt set, naming it and where its own table is; no row lists it."""
    section = _NOTE.read_text(encoding="utf-8").split("# Old-reader breaks\n", 1)[1].split("\n#", 1)[0]
    for name in NOT_IN_THE_UPGRADE_NOTE:
        assert f"`{name}`" in section and "COMPILER.md" in section
        assert not re.search(rf"^\| `{name}`", section, re.MULTILINE)
