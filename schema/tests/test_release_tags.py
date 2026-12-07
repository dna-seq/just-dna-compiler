"""A tagless checkout may skip compatibility checks locally, but must fail them in CI."""

import shutil
import subprocess
from pathlib import Path

import pytest

pytest_plugins = ("pytester",)


@pytest.mark.skipif(shutil.which("git") is None, reason="creating the tagless fixture repository needs git")
@pytest.mark.parametrize("require_tags", [None, "0", "1"], ids=["unset", "disabled", "required"])
def test_tagless_checkout(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, require_tags: str | None
) -> None:
    repo = pytester.path / "empty.git"
    subprocess.run(["git", "init", "--bare", "--quiet", repo], check=True)
    monkeypatch.setenv("GIT_DIR", str(repo))
    if require_tags is None:
        monkeypatch.delenv("JUST_DNA_REQUIRE_TAGS", raising=False)
    else:
        monkeypatch.setenv("JUST_DNA_REQUIRE_TAGS", require_tags)

    tests = Path(__file__).resolve().parent
    result = pytester.runpytest_subprocess(
        "-q",
        "-o",
        f"cache_dir={pytester.path / '.pytest_cache'}",
        f"{tests}/test_old_reader_breaks.py::test_upgrade_note_lists_new_closed_members",
        f"{tests}/test_workspace_versions.py::test_a_package_is_a_module_of_the_release_that_ships_it",
        f"{tests}/test_workspace_versions.py::test_a_cross_tier_import_exists_in_the_version_its_floor_names",
    )
    if require_tags == "1":
        result.assert_outcomes(errors=3)
        result.stdout.fnmatch_lines(["*JUST_DNA_REQUIRE_TAGS=1*shallow*without*tags*"])
    else:
        # The floor check can finish locally when the release it would compare is untagged.
        result.assert_outcomes(skipped=2, passed=1)
