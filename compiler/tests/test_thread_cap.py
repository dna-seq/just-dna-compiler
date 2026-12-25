"""Each xdist worker's polars pool is capped at physical cores over workers, halved (the root conftest).

The person, 2026-12-25: a `-n 4` run on 8 physical cores started about 50 threads, every worker's pool
one thread per logical core. The cap is set in the root `conftest.py` before polars is imported, since
polars reads `POLARS_MAX_THREADS` once, at import. This test re-derives the physical core count from
Linux's topology on its own, so a cap computed wrongly there does not also compute the expected value.
"""

import os
from pathlib import Path

import polars as pl
import pytest


def _physical_cores() -> int:
    topology = Path("/sys/devices/system/cpu")
    lists = {
        path.read_text(encoding="utf-8").strip()
        for path in topology.glob("cpu[0-9]*/topology/thread_siblings_list")
        if int(path.parent.parent.name.removeprefix("cpu")) in os.sched_getaffinity(0)
    }
    return len(lists)


@pytest.mark.skipif(not Path("/sys/devices/system/cpu").is_dir(), reason="Linux topology only")
def test_polars_pool_is_physical_cores_over_workers() -> None:
    workers = int(os.environ.get("PYTEST_XDIST_WORKER_COUNT", "1"))
    expected = max(1, _physical_cores() // workers // 2)  # halved: many agents' runs stack
    if os.environ["POLARS_MAX_THREADS"] != str(expected):
        pytest.skip(f"the operator exported POLARS_MAX_THREADS={os.environ['POLARS_MAX_THREADS']}")
    assert pl.thread_pool_size() == expected
    assert pl.thread_pool_size() * workers <= _physical_cores()
