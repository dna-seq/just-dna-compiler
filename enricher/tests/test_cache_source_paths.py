"""`cache rebuild --source` takes the input shape the lane's builder reads (RM705).

The GWAS Catalog and GTEx builders read several inputs at their published paths inside one folder, so
`--source` takes that folder for them; every other lane takes one file. The check runs before the run
starts, so a wrong shape is refused before anything downloads.
"""

from pathlib import Path

import pytest
import typer
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME
from just_dna_enricher.cli.cache_commands import _pairs


def test_only_the_folder_reading_builders_take_a_folder() -> None:
    assert {lane.name for lane in CACHE_LANES if lane.source_is_folder} == {"gwas_catalog", "gtex_eqtl"}


@pytest.mark.parametrize("lane", ["gwas_catalog", "gtex_eqtl"])
def test_a_folder_lane_takes_its_release_folder(tmp_path: Path, lane: str) -> None:
    assert LANES_BY_NAME[lane].source_is_folder
    assert _pairs([f"{lane}={tmp_path}"], "--source", must_exist=True) == {lane: str(tmp_path)}


def test_the_gwas_catalog_lane_still_takes_its_ancestry_file(tmp_path: Path) -> None:
    ancestry = tmp_path / "gwas-catalog-ancestry.tsv"
    ancestry.write_text("x\n")
    assert _pairs([f"gwas_catalog={ancestry}"], "--source", must_exist=True) == {
        "gwas_catalog": str(ancestry)
    }


def test_a_one_file_lane_refuses_a_folder_before_the_run(tmp_path: Path) -> None:
    file_lane = next(
        lane.name for lane in CACHE_LANES if lane.rebuild is not None and not lane.source_is_folder
    )
    with pytest.raises(typer.BadParameter, match="is not a readable file"):
        _pairs([f"{file_lane}={tmp_path}"], "--source", must_exist=True)


def test_a_missing_path_is_refused_for_either_shape(tmp_path: Path) -> None:
    missing = tmp_path / "absent"
    with pytest.raises(typer.BadParameter, match="is not a readable folder or file"):
        _pairs([f"gwas_catalog={missing}"], "--source", must_exist=True)
