"""`.claude/compare-builds.py` names what moved between two builds, beyond the digests a note once stopped at.

RM543's note said no reference module moved, from `content_signature` alone; `meta.parquet`'s `members_key` had moved
on three (desk #831). Run over RM543's two worktrees on 2026-12-16 the script named those three and nothing else. Here
its two comparisons are pinned: a value moved inside an unchanged schema is found, and a digest that only restates a
moved file is counted, never listed as a finding of its own.
"""

import importlib.util
from pathlib import Path

import polars as pl

_SCRIPT = Path(__file__).resolve().parents[2] / ".claude" / "compare-builds.py"
_spec = importlib.util.spec_from_file_location("compare_builds", _SCRIPT)
assert _spec is not None and _spec.loader is not None
compare_builds = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(compare_builds)


def test_a_manifest_move_is_named_by_path_and_a_digest_is_only_counted() -> None:
    before = {
        "compilation": {"compiled_at": "1", "warnings": ["a", "b"]},
        "files": [{"path": "meta.parquet", "sha256": "x", "size": 1}],
        "dropped": None,
    }
    after = {
        "compilation": {"compiled_at": "2", "warnings": ["a", "c"]},
        "files": [{"path": "meta.parquet", "sha256": "y", "size": 2}],
        "scoring": {},
    }
    moved, digests = compare_builds.manifest_moves(before, after)
    assert moved == {
        "manifest compilation.warnings[] moved",
        "manifest dropped gone",
        "manifest scoring added",
    }
    assert digests == 2


def test_a_parquet_move_names_the_column_whether_its_type_or_its_values_moved(tmp_path: Path) -> None:
    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    old = pl.DataFrame({"members_key": ["A", "B"], "at": [{"start": 1}, {"start": 2}], "same": [1, None]})
    new = pl.DataFrame(
        {
            "members_key": ["a", "B"],
            "at": [{"start": 1, "end": 1}, {"start": 2, "end": 2}],
            "same": [1, None],
        }
    )
    old.write_parquet(before / "meta.parquet")
    new.write_parquet(after / "meta.parquet")
    assert compare_builds.parquet_moves(before / "meta.parquet", after / "meta.parquet") == {
        "meta.parquet: members_key values moved",
        "meta.parquet: at.end absent -> Int64",
    }
    assert compare_builds.parquet_moves(before / "meta.parquet", before / "meta.parquet") == set()
    assert compare_builds.parquet_moves(before / "absent.parquet", after / "meta.parquet") == {
        "meta.parquet: file added"
    }
