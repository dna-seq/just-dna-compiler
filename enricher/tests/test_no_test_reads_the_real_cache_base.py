"""The enricher suite's cache fence, `no_ambient_caches`, autouse since RM503.

Until RM503 a test asked for the fence by name, and only one that asserted an absence thought to. On
2026-12-07 the developer's base gained `clinvar_gkm`, and a test that never named a lane ran `enrich`,
whose currency check asked data.clinvar-gkm.org about the snapshot it found there. These tests hold the
three halves of the fence: every lane is blanked by default, a test that means to read the real base
says so with a reason, and the marker without a reason fails rather than opting out silently.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from just_dna_enricher import locations
from just_dna_enricher.caches import CACHE_LANES

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]


def _fenced_vars() -> list[str]:
    """The base and every lane's variable, walked off `CACHE_LANES` as the fence walks them."""
    return [locations.CACHE_BASE_VAR, *(lane.env_var for lane in CACHE_LANES)]


def _expected(base: Path) -> dict[str, str]:
    return {
        locations.CACHE_BASE_VAR: str(base),
        **{lane.env_var: str(base / lane.subdir) for lane in CACHE_LANES},
    }


def test_every_lane_and_the_base_point_nowhere_by_default(no_ambient_caches: Path) -> None:
    assert not no_ambient_caches.exists()
    assert {name: os.environ.get(name) for name in _fenced_vars()} == _expected(no_ambient_caches)


def test_a_test_that_never_names_the_fence_stands_behind_it_too(tmp_path: Path) -> None:
    """The case RM503 exists for: no fixture requested, and still nothing ambient is read."""
    nowhere = tmp_path / "no-ambient-caches"
    assert {name: os.environ.get(name) for name in _fenced_vars()} == _expected(nowhere)


@pytest.mark.ambient_caches(reason="the opt-out itself is the subject: nothing may be blanked under it")
def test_the_marker_with_a_reason_leaves_the_base_as_the_developer_set_it(no_ambient_caches: None) -> None:
    assert no_ambient_caches is None
    assert not any("no-ambient-caches" in Path(os.environ.get(name, "")).parts for name in _fenced_vars())


def test_the_marker_without_a_reason_fails_the_test(tmp_path: Path) -> None:
    """End to end, in a child pytest carrying copies of the real root and enricher conftests."""
    (tmp_path / "conftest.py").write_text(
        (_ROOT / "conftest.py").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (tmp_path / "pytest.ini").write_text(
        "[pytest]\nmarkers =\n    ambient_caches(reason)\n", encoding="utf-8"
    )
    suite = tmp_path / "suite"
    suite.mkdir()
    (suite / "conftest.py").write_text((_HERE / "conftest.py").read_text(encoding="utf-8"), encoding="utf-8")
    (suite / "test_opt_out.py").write_text(
        "import pytest\n\n"
        "@pytest.mark.ambient_caches\ndef test_no_reason():\n    pass\n\n"
        "@pytest.mark.ambient_caches(reason='reads the real base on purpose')\ndef test_with_reason():\n    pass\n",
        encoding="utf-8",
    )
    env = {**os.environ, "JUST_DNA_NETWORK_TESTS": ""}
    # The parent's running test, its enumeration log and its options are not the child's.
    for name in ("PYTEST_CURRENT_TEST", "JUST_DNA_NETWORK_GUARD_LOG", "PYTEST_ADDOPTS"):
        env.pop(name, None)
    child = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-p",
            "no:cacheprovider",
            "-rA",
            "--import-mode=importlib",
            str(suite),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert child.returncode == 1, child.stdout
    assert "ERROR suite/test_opt_out.py::test_no_reason" in child.stdout, child.stdout
    assert "needs reason=" in child.stdout, child.stdout
    assert "PASSED suite/test_opt_out.py::test_with_reason" in child.stdout, child.stdout
