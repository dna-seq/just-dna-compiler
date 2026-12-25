"""The derived MITOMAP-miss lane, its parent guard and its staleness pin — RM171.

**Every assertion here is a relationship, and that is the entry's central rule rather than a style
preference.** "16" was a fact about one join against one ClinVar vintage; a test that pinned it would
have to be edited every time either parent moved, and would be silently wrong in between. So: a miss
key is *absent from the parent*, a photocopy key is *present*, a rated miss's `clin_sig` is *the
normalizer's image of its bracket*, and the four buckets *partition* the source rows. All four stay
true when both parents are rebuilt.

Both parents are synthesised here — a small ClinVar chrMT snapshot cut through `clinvar_build`'s own
VCF path, and the MITOMAP corpus `conftest.py` holds — so the join runs against the real code and
against neither the 63 MB dump nor the 200 MB VCF.
"""

import dataclasses
import json
import shutil
from pathlib import Path

import pytest
from just_dna_enricher import caches
from just_dna_enricher.caches import (
    CACHE_LANES,
    LANES_BY_NAME,
    RebuildRequest,
    lane_name,
    rebuild_lane,
)
from just_dna_enricher.cli import app
from just_dna_enricher.clin_sig import normalize_clin_sig
from just_dna_enricher.mitomap import MITOMAP_VCEP_CLASSES, MitomapError, parse_status
from just_dna_enricher.mitomap_build import build_snapshot as build_mitomap_snapshot
from just_dna_enricher.mitomap_miss_build import (
    BUCKETS,
    MISS_PARQUET,
    _anchor_colon_deletion,
    _event_key,
    build_miss_snapshot,
    parent_pin,
    stale_parents,
)
from typer.testing import CliRunner

pl = pytest.importorskip("polars")


# ── the two parents ─────────────────────────────────────────────────────────────────────────────
#
# ClinVar's chrMT rows are chosen against the MITOMAP fixture to exercise all four buckets and the
# one trap: 8993 T>C is a *different allele at the same position* as MITOMAP's 8993 T>G, so a
# position-level join would report a photocopy where the exact one correctly reports a miss.


@pytest.fixture
def parents(mitomap_snapshot: Path, build_clinvar_mt):
    """`(mitomap_dir, clinvar_dir)` — both parents built through their own builders."""
    return mitomap_snapshot, build_clinvar_mt()


# ── the join ────────────────────────────────────────────────────────────────────────────────────


def test_a_miss_key_is_absent_from_the_parent_and_a_photocopy_key_is_present(parents, tmp_path: Path) -> None:
    """The two assertions the whole lane rests on, checked against the parent rather than a list."""
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    clinvar = pl.read_parquet(clinvar_dir / "data" / "clinvar-chrMT.parquet")
    keys = set(zip(clinvar["start"], clinvar["ref"], clinvar["alt"], strict=True))

    keys = {_event_key(start, ref, alt) for start, ref, alt in keys}
    for row in frame.iter_rows(named=True):
        key = _event_key(row["start"], row["ref"], row["alt"]) if row["ref"] and row["alt"] else None
        if row["bucket"] == "photocopy":
            assert key in keys, f"{key} is a photocopy and the parent does not carry it"
            assert row["clinvar_variation_id"], "and it names the record it is a copy of"
        elif row["bucket"] in ("rated_miss", "unrated_miss"):
            assert key not in keys, f"{key} is a miss and the parent carries it"
        else:
            assert row["bucket"] == "unmintable"
            assert row["key_shape"] is None, "a row with no key has no key shape either"


def test_a_different_allele_at_the_same_position_is_a_miss_not_a_photocopy(parents, tmp_path: Path) -> None:
    """No position-level fallback: collapsing onto one would hide a real increment or invent one.

    The fixture's 8993 is the case — MITOMAP publishes `T>G` there and this ClinVar publishes `T>C`.
    """
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    row = frame.filter((pl.col("start") == 8993) & (pl.col("alt") == "G")).to_dicts()[0]
    assert row["status"] == "Cfrm [VUS*]"
    assert row["bucket"] == "rated_miss"
    assert row["clin_sig"] == "uncertain_significance"
    assert "VUS*" not in result.withheld_in_miss
    assert row["clinvar_variation_id"] is None
    clinvar = pl.read_parquet(clinvar_dir / "data" / "clinvar-chrMT.parquet")
    assert 8993 in clinvar["start"].to_list(), "the position IS in the parent, which is the point"


@pytest.mark.parametrize(
    ("spelling", "clinvar"),
    [
        ((7471, "C", "CC"), (7465, "A", "AC")),  # rCRS 7466..7471 is a C run: one event, two anchors
        ((7472, "A", "CA"), (7465, "A", "AC")),
        ((8618, "T", "TT"), (8617, "A", "AT")),
    ],
)
def test_an_indel_is_keyed_on_its_event_not_its_spelling(spelling, clinvar) -> None:
    """RM273: the respelled pairs the 2026-09-27 sweep found in the real lane, on real rCRS bases."""
    assert _event_key(*spelling) == _event_key(*clinvar) == clinvar


def test_a_respelled_clinvar_indel_is_a_photocopy_not_a_rated_miss(
    mitomap_corpus, build_clinvar_mt, clinvar_mt_vcf: str, tmp_path: Path
) -> None:
    """Five of RM171's six rated misses were this: ClinVar's own call, spelled at another anchor."""
    blocks = mitomap_corpus.without("no_such_table")
    header, rows = blocks[0]
    blocks[0] = (
        header,
        [*rows, "9\tMT-CO1\tdeafness\tm.7471dupC\t7471\tC\tCC\t.\t.\t0\t-\t+\tCfrm [LP]\t\\N"],
    )
    dump = mitomap_corpus.write(tmp_path / "respelled.dump.sql.gz", blocks)
    build_mitomap_snapshot(dump, tmp_path / "mitomap", source_last_modified="Mon, 24 Aug 2026 05:01:10 GMT")
    clinvar = build_clinvar_mt(
        clinvar_mt_vcf
        + "MT\t7465\t9990\tA\tAC\t.\t.\tALLELEID=9;CLNSIG=Pathogenic;CLNREVSTAT=reviewed_by_expert_panel\n"
    )
    result = build_miss_snapshot(tmp_path / "mitomap", clinvar, tmp_path / "miss")
    row = pl.read_parquet(result.parquet_file).filter(pl.col("start") == 7471).to_dicts()[0]
    assert row["bucket"] == "photocopy"
    assert row["clinvar_variation_id"] is not None


def test_miss_cli_explains_rated_indels_after_left_alignment(
    parents: tuple[Path, Path], tmp_path: Path
) -> None:
    mitomap, clinvar = parents
    out = tmp_path / "miss"
    result = CliRunner().invoke(
        app,
        [
            "mitomap",
            "miss",
            "--mitomap-cache",
            str(mitomap),
            "--clinvar-cache",
            str(clinvar),
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output
    rated = pl.read_parquet(out / "data" / MISS_PARQUET).filter(pl.col("bucket") == "rated_miss")
    indels = rated.filter(pl.col("key_shape") == "indel")
    assert not indels.is_empty()
    assert f"{indels.height} of {rated.height} rated miss(es) key on an indel." in result.stderr
    assert "Indels on both sides are left-aligned against rCRS" in result.stderr
    assert (
        "absent from the ClinVar snapshot or spelled in a way that left-alignment cannot reconcile"
        in result.stderr
    )
    assert "neither side is left-aligned" not in result.stderr
    assert "difference of anchor" not in result.stderr


def test_every_source_row_lands_in_exactly_one_bucket(parents, tmp_path: Path) -> None:
    """A partition, asserted rather than trusted to the branches that produce it."""
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    assert set(result.buckets) == set(BUCKETS)
    assert result.accounts_for_every_row(frame.height)
    assert dict(sorted(frame["bucket"].value_counts().iter_rows())) == {
        name: count for name, count in sorted(result.buckets.items()) if count
    }


def test_a_rated_miss_carries_the_normalizers_image_of_a_documented_bracket(parents, tmp_path: Path) -> None:
    """§8's assertion, over whatever the join produced rather than over a named row."""
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    rated = frame.filter(pl.col("bucket") == "rated_miss")
    assert rated.height, "the fixture has to produce one for this assertion to mean anything"
    for row in rated.iter_rows(named=True):
        bracket = row["status_bracket"]
        rating = "VUS" if bracket == "VUS*" else bracket
        assert rating in MITOMAP_VCEP_CLASSES
        assert row["clin_sig"] == normalize_clin_sig(rating)
        assert parse_status(row["status"]).bracket == row["status_bracket"]


def test_an_undocumented_bracket_and_a_bare_confirmation_token_are_both_unrated(
    parents, tmp_path: Path
) -> None:
    """`[VUS-]` never produces a `clin_sig`, and neither does `Cfrm` on its own.

    The two halves are here together because they are the same refusal reaching the miss set by two
    routes, and the counting half is what keeps a rated-miss figure from silently including them.
    """
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    assert frame.filter(
        pl.col("withheld_bracket").is_not_null() & pl.col("clin_sig").is_not_null()
    ).is_empty()
    tokens = frame.filter(pl.col("status_bracket").is_null() & pl.col("status_confirmation").is_not_null())
    assert tokens.height, "the fixture carries bare confirmation tokens"
    assert tokens.filter(pl.col("clin_sig").is_not_null()).is_empty()
    withheld_and_missing = frame.filter(
        (pl.col("bucket") == "unrated_miss") & pl.col("withheld_bracket").is_not_null()
    )
    assert result.withheld_in_miss == dict(
        sorted(withheld_and_missing["withheld_bracket"].value_counts().iter_rows())
    )


def test_a_colon_deletion_is_anchored_on_rcrs_and_joined(parents, tmp_path: Path) -> None:
    """RM293: MITOMAP's `m.7402del` (`refna=C`, `regna=:`) is `7401 CC>C` on rCRS, and gets a bucket.

    It used to be unmintable on the stated grounds that the base before it could not be fetched; the
    lane vendors rCRS since RM273, so nothing is fetched. `allele_defect` keeps MITOMAP's own shape.
    """
    mitomap_dir, clinvar_dir = parents
    result = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    frame = pl.read_parquet(result.parquet_file)
    deletions = frame.filter(pl.col("allele_defect") == "right_anchored_deletion")
    assert deletions.height, "the fixture carries one"
    row = deletions.to_dicts()[0]
    assert (row["start"], row["ref"], row["alt"]) == (7401, "CC", "C")
    assert row["bucket"] != "unmintable" and row["key_shape"] == "indel"
    assert "right_anchored_deletion" not in result.unmintable


def test_a_colon_deletion_rcrs_disagrees_with_stays_unanchored() -> None:
    """MITOMAP's deleted bases are checked against rCRS first; a disagreement is never anchored."""
    assert _anchor_colon_deletion(7402, "C") == (7401, "CC", "C")
    assert _anchor_colon_deletion(7402, "G") is None
    assert _anchor_colon_deletion(1, "G") is None  # nothing before base 1 to anchor on


def test_a_rebuild_from_the_same_parents_is_byte_identical(parents, tmp_path: Path) -> None:
    """Principle 7, over a derived artifact: the same two parents give the same bytes."""
    mitomap_dir, clinvar_dir = parents
    first = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "a")
    second = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "b")
    assert first.parquet_file.read_bytes() == second.parquet_file.read_bytes()


def test_an_absent_clinvar_parent_is_refused_rather_than_making_everything_a_miss(
    parents, tmp_path: Path
) -> None:
    """The most confident wrong answer this lane could produce, refused where it would be produced."""
    mitomap_dir, _ = parents
    empty = tmp_path / "no-clinvar"
    (empty / "data").mkdir(parents=True)
    with pytest.raises(MitomapError, match="clinvar-chrMT.parquet"):
        build_miss_snapshot(mitomap_dir, empty, tmp_path / "miss")


# ── the parent pin ──────────────────────────────────────────────────────────────────────────────


def test_the_release_json_pins_both_parents(parents, tmp_path: Path) -> None:
    mitomap_dir, clinvar_dir = parents
    build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    release = json.loads((tmp_path / "miss" / "release.json").read_text())
    assert set(release["parents"]) == {"mitomap", "clinvar"}
    assert release["parents"]["mitomap"]["dataset"] == "mitomap_2026-08-21+2026-08-19"
    assert release["parents"]["clinvar"]["clinvar_file_date"] == "2026-06-27"
    for name, directory in (("mitomap", mitomap_dir), ("clinvar", clinvar_dir)):
        recorded = {k: v for k, v in release["parents"][name].items() if k != "path"}
        assert recorded == parent_pin(directory)


def test_a_parent_that_moved_makes_the_child_stale_and_the_child_says_which(
    parents, tmp_path: Path, build_clinvar_mt, clinvar_mt_vcf: str
) -> None:
    """A ClinVar rebuild without a child rebuild is detectable, which is what the pin is for."""
    mitomap_dir, clinvar_dir = parents
    build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    assert stale_parents(tmp_path / "miss") == {}

    # ClinVar rebuilt from a newer file: same directory, a different release.
    build_clinvar_mt(
        clinvar_mt_vcf.replace("##fileDate=2026-06-27", "##fileDate=2026-09-01")
        + "MT\t8618\t9994\tT\tTT\t.\t.\tALLELEID=6;CLNSIG=Likely_pathogenic\n"
    )
    moved = stale_parents(tmp_path / "miss")
    assert set(moved) == {"clinvar"}, "and MITOMAP, which did not move, is not named"
    pinned, current = moved["clinvar"]
    assert pinned["clinvar_file_date"] == "2026-06-27"
    assert current["clinvar_file_date"] == "2026-09-01"


def test_a_parent_that_is_gone_is_not_reported_as_a_parent_that_moved(parents, tmp_path: Path) -> None:
    """Two different instructions — rebuild the child, or provision the parent — stay apart."""
    mitomap_dir, clinvar_dir = parents
    build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss")
    shutil.rmtree(clinvar_dir)
    assert stale_parents(tmp_path / "miss") == {}


def _unresolvable(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Make one lane resolve to nothing, as it does on a machine that never provisioned it.

    `dataclasses.replace` rather than `setattr`: `CacheLane` is frozen, which is the point of it —
    the registry is not something a caller mutates — so the substitution goes into the lookup the
    guard reads.
    """
    lane = dataclasses.replace(LANES_BY_NAME[name], resolve=lambda *args, **kwargs: None)
    monkeypatch.setitem(caches.LANES_BY_NAME, name, lane)


# ── the registry ────────────────────────────────────────────────────────────────────────────────


def test_a_derived_lane_with_an_absent_parent_could_not_run_rather_than_failing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`built=None`, naming the parent — never `False`, and never an empty increment.

    `False` would file another lane's absence as this lane breaking, and an empty miss would be the
    strongest possible claim (MITOMAP publishes nothing new) derived from a comparison that never
    ran. Both are wrong in a way nothing downstream could notice.
    """
    _unresolvable(monkeypatch, "mitomap")
    _unresolvable(monkeypatch, "clinvar")
    lane = LANES_BY_NAME["mitomap_miss"]
    outcome = rebuild_lane(lane, RebuildRequest(out_dir=tmp_path / "out"))
    assert outcome.built is None
    assert outcome.label == "not run"
    assert "mitomap" in outcome.detail and "clinvar" in outcome.detail
    assert not (tmp_path / "out").exists(), "and nothing was written"


def test_the_guard_names_only_the_parent_that_is_missing(
    parents, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Per parent, not per lane: an operator holding one of two needs to be told which is which."""
    mitomap_dir, _ = parents
    _unresolvable(monkeypatch, "clinvar")
    lane = LANES_BY_NAME["mitomap_miss"]
    outcome = rebuild_lane(lane, RebuildRequest(out_dir=tmp_path / "out", parents={"mitomap": mitomap_dir}))
    assert outcome.built is None
    assert "clinvar build" in outcome.detail
    assert "mitomap build" not in outcome.detail


def test_the_adapter_runs_once_both_parents_are_supplied(parents, tmp_path: Path) -> None:
    mitomap_dir, clinvar_dir = parents
    outcome = rebuild_lane(
        LANES_BY_NAME["mitomap_miss"],
        RebuildRequest(
            out_dir=tmp_path / "out",
            parents={"mitomap": mitomap_dir, "clinvar": clinvar_dir},
        ),
    )
    assert outcome.built is True, outcome.detail
    assert (tmp_path / "out" / "data" / MISS_PARQUET).is_file()
    assert "photocopy" in outcome.detail


def test_every_parent_precedes_its_child_in_the_registry() -> None:
    """`cache prepare` walks `CACHE_LANES` top to bottom, so the order is load-bearing.

    A child listed before a parent would be provisioned from caches that arrive a moment later, and
    the run would report a lane that could not run on the one pass that was meant to fix it.
    """
    order = {lane.name: index for index, lane in enumerate(CACHE_LANES)}
    for lane in CACHE_LANES:
        for parent in lane.parents:
            assert parent in order, f"{lane.name} names a parent the registry does not have"
            assert order[parent] < order[lane.name], f"{parent} must come before {lane.name}"


def test_a_lane_name_may_be_written_with_a_hyphen_and_comes_back_declared() -> None:
    """A closed vocabulary accepts `-` for `_` and **returns the declared member**.

    Both halves matter: a caller that merely calls a normalizer and keeps its own spelling has done
    nothing, which is the slip this rule exists for.
    """
    assert lane_name("mitomap-miss") == "mitomap_miss"
    assert lane_name("MITOMAP-MISS") == "mitomap_miss"
    assert lane_name("drug-labels") == "drug_labels"
    assert lane_name("clinvar") == "clinvar"
    assert lane_name("nosuch") is None
    assert lane_name("mitomap_miss") in LANES_BY_NAME


def test_an_empty_parent_directory_is_a_missing_parent_not_a_failed_child(
    parents, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A directory is not a snapshot. Every adapter `mkdir`s its `out_dir` before it downloads, so
    a parent whose fetch was cut mid-body leaves an empty `out/<parent>/` — and `is_dir()` handed
    that to the child as a parent. The child's join then failed on a parquet that did not exist and
    the CHILD was the lane reported FAILED: the absence of another lane filed as this one failing,
    the arm `rebuild_lane`'s own docstring says must not happen. Reproduced with an empty
    `out/clinvar` beside a real MITOMAP: `parents_from_rebuild_dir` supplied it, `parent_snapshots`
    accepted it, and the outcome was `built=False`."""
    mitomap_dir, _ = parents
    _unresolvable(monkeypatch, "clinvar")
    out = tmp_path / "out"
    (out / "clinvar").mkdir(parents=True)  # the residue of a download cut mid-body
    (out / "mitomap").symlink_to(mitomap_dir)

    from_run = caches.parents_from_rebuild_dir(LANES_BY_NAME["mitomap_miss"], out)
    assert set(from_run) == {"mitomap"}, "an empty directory is not a parent this run cut"

    outcome = rebuild_lane(
        LANES_BY_NAME["mitomap_miss"],
        RebuildRequest(
            out_dir=out / "mitomap_miss", parents={"mitomap": mitomap_dir, "clinvar": out / "clinvar"}
        ),
    )
    assert outcome.built is None, outcome.detail
    assert "clinvar" in outcome.detail and "holds no snapshot" in outcome.detail
    assert "clinvar build" in outcome.detail, "the remedy is still named"
    assert not (out / "mitomap_miss").exists(), "and nothing was written"


def test_an_empty_supplied_parent_is_not_swapped_for_the_machines_cache(
    parents, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The discriminating arm of the test above, with the REAL resolver. `_snapshot_at` asks the
    parent lane's resolver about the supplied directory, and that resolver is a precedence ladder —
    explicit, then `$JUST_DNA_CLINVAR_CACHE`, then the default — so if an explicit directory with no
    payload fell through to the variable, the guard would perform exactly the silent swap it exists
    to prevent: a child pinned to the machine's older ClinVar while sitting beside a failed new one.
    It does not fall through (an explicit path is judged on its own contents), and this pins that."""
    mitomap_dir, clinvar_dir = parents
    monkeypatch.setenv(caches.CLINVAR_CACHE_VAR, str(clinvar_dir))  # a real ClinVar IS on this machine
    assert LANES_BY_NAME["clinvar"].resolve() == clinvar_dir, (
        "the fixture's cache is reachable by the variable"
    )
    empty = tmp_path / "out" / "clinvar"
    empty.mkdir(parents=True)

    found, missing = caches.parent_snapshots(
        LANES_BY_NAME["mitomap_miss"],
        RebuildRequest(
            out_dir=tmp_path / "out" / "mitomap_miss", parents={"mitomap": mitomap_dir, "clinvar": empty}
        ),
    )
    assert set(found) == {"mitomap"}
    assert len(missing) == 1 and missing[0].startswith("clinvar ") and "holds no snapshot" in missing[0]


# ── a moved parent makes the lane stale in status (0.9, RM431 placed by the pm 757f5e32) ──────────────


def test_lane_status_calls_the_increment_stale_over_a_moved_parent_and_present_over_a_gone_one(
    parents, tmp_path: Path, build_clinvar_mt, clinvar_mt_vcf: str
) -> None:
    """`stale_parents` knew, and `draft` said so, but `cache status` called the increment present: one verdict,
    two readers. A parent that is gone is no moved parent (`@a-derived-lane-has-parents-…`): still present."""
    mitomap_dir, clinvar_dir = parents
    miss = build_miss_snapshot(mitomap_dir, clinvar_dir, tmp_path / "miss").out_dir
    lane = caches.LANES_BY_NAME["mitomap_miss"]
    where = {"mitomap": mitomap_dir, "clinvar": clinvar_dir, "mitomap_miss": miss}
    (status,) = caches.lane_status([lane], locations=where)
    assert (status.state, status.stale) == ("present", None)

    build_clinvar_mt(clinvar_mt_vcf.replace("##fileDate=2026-06-27", "##fileDate=2026-09-01"))
    (status,) = caches.lane_status([lane], locations=where)
    assert status.state == "stale"
    assert status.stale == (
        "the clinvar parent has moved since this increment was built (pinned clinvar_2026-06-27, now clinvar_2026-09-01); "
        "rebuild it with `just-dna-enricher mitomap miss`"
    )

    shutil.rmtree(clinvar_dir)
    (status,) = caches.lane_status([lane], locations=where)
    assert (status.state, status.stale) == ("present", None)


def test_every_derived_lane_says_when_its_parents_moved() -> None:
    """A lane with parents and no `stale_reason` is called present over moved parents (`@registry-completeness`)."""
    derived = {lane.name for lane in caches.CACHE_LANES if lane.parents}
    assert derived, "the registry has derived lanes"
    assert {name for name in derived if caches.LANES_BY_NAME[name].stale_reason is None} == set()
