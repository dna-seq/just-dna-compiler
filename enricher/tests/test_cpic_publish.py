"""RM724. The CPIC card a publisher reviews must be the one the snapshot carries."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
from just_dna_enricher.caches import LANES_BY_NAME, RebuildOutcome
from just_dna_enricher.cli import app
from just_dna_enricher.cli.cache_commands import _publish_rebuilt, _rehearse_upload
from just_dna_enricher.key_compare import KEY_COMPARES
from just_dna_enricher.locations import RELEASE_FILENAME, SNAPSHOT_DATA_DIRNAME
from typer.testing import CliRunner

from enricher.tests.conftest import FakeHub
from enricher.tests.test_gated_snapshots import _cpic_snapshot


@pytest.mark.parametrize("rebuild", [False, True], ids=["cpic-publish", "cache-rebuild"])
def test_cpic_card_follows_the_keyed_gate_for_every_table(
    tmp_path: Path, fake_hub: Callable[..., FakeHub], capsys: pytest.CaptureFixture[str], rebuild: bool
) -> None:
    lane = LANES_BY_NAME["cpic"]
    root = _cpic_snapshot(tmp_path / "snapshot")
    payload = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    tables = {p.stem for p in (root / SNAPSHOT_DATA_DIRNAME).glob("*.parquet")}
    assert tables == set(KEY_COMPARES[lane.name])
    stale = b"---\nlicense: cc-by-sa-4.0\n---\n"
    (root / "README.md").write_bytes(stale)
    repo = lane.publish_repo if rebuild else "publisher/custom-cpic"
    assert repo is not None
    hub = fake_hub(repo, {"README.md": stale})
    runner = CliRunner()
    args = ["cpic", "publish", str(root), "--repo", repo]
    if rebuild:
        _rehearse_upload(lane, root, built_by="at")
        preview = capsys.readouterr().out
    else:
        dry = runner.invoke(app, [*args, "--dry-run"])
        assert dry.exit_code == 0, dry.output
        preview = dry.output
    assert hub.writes == 0
    if rebuild:
        _publish_rebuilt(lane, RebuildOutcome(lane.name, True, "built", out_dir=root))
    else:
        sent = runner.invoke(app, args)
        assert sent.exit_code == 0, sent.output

    card = hub.tree()["README.md"].decode()
    rows = [line for line in card.splitlines() if line.startswith("| `")]
    expected: list[str] = []
    for table in sorted(tables):
        terms = lane.terms_for_table(table=table)
        assert terms is not None
        assert terms.notice and terms.notice in card
        assert terms.attribution and terms.attribution in card
        assert terms.commercial_use is not None
        use = "Permitted" if terms.commercial_use else "No sale"
        expected.append(
            f"| `{SNAPSHOT_DATA_DIRNAME}/{table}.parquet` | `{terms.source}` | "
            f"[{terms.license}]({terms.license_url}) | {use} |"
        )
    assert rows == expected
    assert "license: cc-by-sa-4.0" not in card
    assert "PharmVar" in card and "no-sale" in card and "CC0-1.0" in card
    assert "README.md" in preview
    assert card in preview
    assert f"would upload {len(payload) + 1} file(s)" in preview
    assert (root / "README.md").read_bytes() == stale
    assert {name: hub.tree()[name] for name in payload} == payload
    assert hub.tree(hub.history[-2])["README.md"] == stale
    assert RELEASE_FILENAME not in hub.tree(hub.history[-2])


def test_a_change_of_cpic_table_terms_moves_the_card(
    tmp_path: Path, fake_hub: Callable[..., FakeHub], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Withdraw one curation exception: that table's row takes the whole lane's terms, the rest keep theirs."""
    root = _cpic_snapshot(tmp_path / "snapshot")
    lane = LANES_BY_NAME["cpic"]
    assert lane.publish_repo and lane.terms and len(lane.table_terms) > 1
    withdrawn, _ = lane.table_terms[0]
    hub = fake_hub(lane.publish_repo)
    narrowed = replace(lane, table_terms=lane.table_terms[1:])
    monkeypatch.setitem(LANES_BY_NAME, lane.name, narrowed)
    result = CliRunner().invoke(app, ["cpic", "publish", str(root)])
    assert result.exit_code == 0, result.output
    card = hub.tree()["README.md"].decode()
    sources = {
        row.split(" | ")[0].strip("| `"): row.split(" | ")[1]
        for row in card.splitlines()
        if row.startswith("| `")
    }
    expected: dict[str, str] = {}
    for table in KEY_COMPARES[lane.name]:
        terms = narrowed.terms_for_table(table=table)
        assert terms is not None
        expected[f"{SNAPSHOT_DATA_DIRNAME}/{table}.parquet"] = f"`{terms.source}`"
    assert sources == expected
    assert sources[f"{SNAPSHOT_DATA_DIRNAME}/{withdrawn}.parquet"] == f"`{lane.terms.source}`"


def test_a_lane_with_one_set_of_terms_writes_no_card(
    tmp_path: Path, fake_hub: Callable[..., FakeHub], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The card is keyed on per-table terms, never on the lane's name: without them the Hub's card is left alone."""
    root = _cpic_snapshot(tmp_path / "snapshot")
    lane = LANES_BY_NAME["cpic"]
    assert lane.publish_repo
    hand_written = b"---\nlicense: other\n---\n"
    hub = fake_hub(lane.publish_repo, {"README.md": hand_written})
    monkeypatch.setitem(LANES_BY_NAME, lane.name, replace(lane, table_terms=()))
    assert LANES_BY_NAME[lane.name].dataset_card(["data/genes.parquet"]) is None
    result = CliRunner().invoke(app, ["cpic", "publish", str(root)])
    assert result.exit_code == 0, result.output
    assert hub.tree()["README.md"] == hand_written
    assert all(
        other.dataset_card(["data/x.parquet"]) is None
        for other in LANES_BY_NAME.values()
        if not other.table_terms
    )
