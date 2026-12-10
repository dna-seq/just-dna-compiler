"""Release facts for re-deriving the enricher's tables, independently of a recompile."""

import tomllib
from collections.abc import Callable
from importlib.metadata import version
from itertools import pairwise
from pathlib import Path

import pytest
from just_dna_compiler.hints import DERIVED_TABLE_MODELS
from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.derivation_records import (
    DERIVATION_RECORDS,
    VALID_ENRICHER_DERIVATION_CAUSES,
    DerivationChange,
    needs_rederive,
    newest_rederive_release,
    rederive_reasons,
)
from just_dna_format.identity import parse_version
from just_dna_format.layout import sidecar_key
from just_dna_format.release_records import RELEASE_RECORDS, needs_recompile
from pydantic import ValidationError

from enricher.tests.test_ensembl_split_release import _cache_with, _manifest, _new_release, _old_release


def test_coverage_matches_tagged_enricher_versions_and_the_installed_version(
    release_tags: list[str], git_output: Callable[..., str | None], monkeypatch: pytest.MonkeyPatch
) -> None:
    installed = version("just-dna-enricher")
    assert installed in DERIVATION_RECORDS
    if not release_tags:
        pytest.skip("the complete release tags are unavailable")
    expected = {installed}
    earlier = set()
    for tag in release_tags:
        project = git_output("show", f"{tag}:enricher/pyproject.toml")
        if parse_version(tag[1:]) >= parse_version("0.8.0"):
            assert project is not None, tag
            expected.add(tomllib.loads(project)["project"]["version"])
        elif project is not None:
            earlier.add(tomllib.loads(project)["project"]["version"])
    assert set(DERIVATION_RECORDS) == expected
    assert set(rederive_reasons("0.0.0", "0.8.0").unknown_releases) == earlier
    monkeypatch.setattr("just_dna_enricher.derivation_records.DERIVATION_RECORDS", {})
    assert rederive_reasons("0.0.0", installed).unknown_releases == tuple(
        sorted(expected | earlier, key=parse_version)
    )


def test_split_snapshot_labels_come_from_the_lanes_and_only_drive_rederivation(tmp_path: Path) -> None:
    new = _new_release()
    lane = LANES_BY_NAME["ensembl"]
    changes = rederive_reasons("just-dna-enricher 0.7.3", "0.8.0", "resolution.csv")
    ((release, move),) = changes.changes
    assert (release, move.lane, move.cause) == ("0.8.0", lane.name, "lane_moved")
    assert set(move.items) == {"RM267", "RM372"}
    assert move.old_release == lane.release_label(_cache_with(tmp_path / "old", _old_release(), None))
    assert move.new_release == lane.release_label(_cache_with(tmp_path / "new", new, _manifest(new)))
    assert changes.unknown_releases == ()
    assert needs_rederive("0.7.0", "0.8.0", "resolution.csv") is True
    assert needs_rederive("0.7.3", "0.8.0", "resolution.csv") is True

    compiled = needs_recompile("0.7.0", "0.8.0")
    cut = RELEASE_RECORDS["0.8.0"]
    earlier = needs_recompile("0.7.0", cut.previous)
    assert compiled.declared == (*cut.declared, *earlier.declared)
    for axis, value in cut.axes.items():
        pair = (value, earlier.axes[axis])
        expected = True if True in pair else None if None in pair else False
        assert compiled.axes[axis] is expected
    assert all(change.target != move.table for change in compiled.declared)


def test_rsid_correction_and_kept_table() -> None:
    assert needs_rederive("0.8.4", "0.8.5", "resolution.csv") is True
    ((release, fix),) = rederive_reasons("0.8.4", "0.8.5", "resolution.csv").changes
    assert (release, fix.cause, fix.items, fix.table) == (
        "0.8.5",
        "derivation_corrected",
        ("RM438",),
        "resolution.csv",
    )
    # RM432: offline over an unreadable constraint snapshot, 0.8.4 wrote `not_found` gene rows; 0.8.5 writes none.
    assert {
        (change.table, change.items)
        for _, change in rederive_reasons("0.8.4", "0.8.5", "gene_metrics.csv").changes
    } == {("gene_metrics.csv", ("RM432",))}
    assert needs_rederive("0.8.9", "0.8.10") is False
    assert needs_rederive("0.8.5", "0.8.6") is False
    assert needs_rederive("0.8.5", "0.8.7", "resolution.csv") is False
    assert needs_rederive("0.8.6", "0.8.7", "licensing.csv") is True
    assert rederive_reasons("0.8.6", "0.8.7", "licensing.csv") == rederive_reasons(
        "0.8.6", "0.8.7", "sources.csv"
    )


def test_unknown_and_matching_changes_are_both_reported_in_release_order() -> None:
    answer = rederive_reasons("0.8.2", "0.8.9", "resolution.csv")
    assert [(release, change.items) for release, change in answer.changes] == [
        ("0.8.5", ("RM438",)),
        ("0.8.9", ("RM448",)),
    ]
    assert answer.unknown_releases == ("0.8.3", "0.8.8")
    assert needs_rederive("0.8.2", "0.8.9", "resolution.csv") is True
    assert needs_rederive("0.8.2", "0.8.4", "resolution.csv") is None
    assert needs_rederive("0.8.7", "0.8.8") is None
    assert needs_rederive("0.8.7", "0.8.8", "frequencies.csv") is None


def test_uncovered_ends_and_empty_span() -> None:
    assert needs_rederive("0.7.1", "0.7.3") is None
    assert rederive_reasons("0.7.1", "0.8.0").unknown_releases == ("0.7.2", "0.7.3")
    assert needs_rederive("0.7.1", "0.8.0", "ld_pairs.csv") is None
    assert needs_rederive("0.7.3", "0.8.0", "ld_pairs.csv") is False
    future = "99.0.0"
    assert needs_rederive(future, future) is False
    # From the newest recorded release, every release up to an unpublished one is unexamined.
    newest = max(DERIVATION_RECORDS, key=parse_version)
    assert needs_rederive(newest, future) is None
    assert future in rederive_reasons("0.8.4", future).unknown_releases
    assert needs_rederive("0.8.4", future, "resolution.csv") is True


@pytest.mark.parametrize("reader", [needs_rederive, rederive_reasons])
def test_invalid_span_or_table_refuses(reader: Callable[..., object]) -> None:
    with pytest.raises(ValueError):
        reader("0.8.10", "0.8.9")
    with pytest.raises(ValueError, match="0.8.x"):
        reader("0.8.x", "0.9.0")
    with pytest.raises(ValueError, match="variants.csv"):
        reader("0.8.9", "0.8.10", "variants.csv")


def test_every_table_across_consecutive_tags(
    release_tags: list[str], git_output: Callable[..., str | None]
) -> None:
    if not release_tags:
        pytest.skip("the complete release tags are unavailable")

    # CSV names in the tagged enricher are independent of today's row-model metadata.
    newest: dict[str, str | None] = dict.fromkeys(DERIVED_TABLE_MODELS)
    for previous, tag in pairwise(release_tags):
        release = tag[1:]
        produced: set[str] = set()
        if git_output("show", f"{tag}:enricher/pyproject.toml") is not None:
            names = git_output(
                "grep", "-h", "-o", "-E", """["'][a-z_]+[.]csv["']""", tag, "--", "enricher/src/*.py"
            )
            assert names, tag
            produced = {sidecar_key(name[1:-1]) for name in names.splitlines()}
        entry = DERIVATION_RECORDS.get(release)
        for name in newest:
            key = sidecar_key(name)
            assert needs_rederive(release, release, name) is (False if key in produced else None), (tag, name)
            expected = None if key not in produced or entry is None else any(c.table == key for c in entry)
            assert needs_rederive(previous[1:], release, name) is expected, (tag, name)
            if key in produced and expected is not False:
                newest[name] = release

    # At a cut the installed version can be ahead of the last published tag.
    if release_tags[-1][1:] == version("just-dna-enricher"):
        assert {name: newest_rederive_release(name) for name in newest} == newest


def test_missing_patch_is_withheld_by_both_readers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(DERIVATION_RECORDS, "0.8.10")
    reasons = rederive_reasons("0.8.9", "0.9.0", "resolution.csv")
    assert reasons.unknown_releases == ("0.8.10",)
    assert needs_rederive("0.8.9", "0.9.0", "resolution.csv") is None
    assert needs_rederive("0.8.9", "0.9.0", "gene_metrics.csv") is True
    # A later cut can legitimately supersede the missing patch. Give those releases known
    # empty records so the newest-release query must see the gap even after the next cut.
    for release in DERIVATION_RECORDS:
        if parse_version(release) > parse_version("0.8.10"):
            monkeypatch.setitem(DERIVATION_RECORDS, release, ())
    assert newest_rederive_release("resolution.csv") == "0.8.10"


def test_missing_latest_record_still_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    installed = version("just-dna-enricher")
    monkeypatch.delitem(DERIVATION_RECORDS, installed)
    assert newest_rederive_release("resolution.csv") == installed


def test_strchive_rows_need_no_rederive_of_the_validity_table() -> None:
    """RM498's STRchive rows come from a new command that a plain run of it fills; ClinGen's and GenCC's rows derive
    as in 0.9, so a `--rederive` of their pass would produce nothing new (the RM498 review)."""
    assert needs_rederive("0.9.0", "0.10.0", "gene_validity.csv") is False
    causes = rederive_reasons("0.9.0", "0.10.0", "sources.csv").changes
    assert {item for _, change in causes for item in change.items} == {"RM350"}


def test_an_authored_table_has_no_derivation_record() -> None:
    with pytest.raises(ValueError, match="variants.csv"):
        newest_rederive_release("variants.csv")


def test_model_covers_the_writers_round_trips_and_is_frozen() -> None:
    assert VALID_ENRICHER_DERIVATION_CAUSES == {"lane_moved", "derivation_corrected"}
    for name in DERIVED_TABLE_MODELS:
        change = DerivationChange(table=name, cause="derivation_corrected", items=("RM438",))
        assert change.table == sidecar_key(name)
        assert DerivationChange.model_validate_json(change.model_dump_json()) == change
        with pytest.raises(ValidationError):
            change.table = name


@pytest.mark.parametrize(
    "fields",
    [
        {"cause": "lane_moved", "lane": "ensembl"},
        {"cause": "lane_moved", "new_release": "GRCh38"},
        {"cause": "lane_moved", "lane": "unknown", "new_release": "GRCh38"},
        {"cause": "lane_moved", "lane": "ensembl", "new_release": "  "},
        {"old_release": "GRCh38"},
        {"new_release": "GRCh38"},
        {"lane": "ensembl"},
        {"cause": "correction"},
        {"table": "variants.csv"},
        {"items": ()},
        {"items": ("S156",)},
    ],
)
def test_model_refuses_invalid_change(fields: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        DerivationChange.model_validate(
            {"table": "resolution.csv", "cause": "derivation_corrected", "items": ("RM438",), **fields}
        )


@pytest.mark.parametrize(
    ("previous", "release", "table", "items"),
    [
        ("0.7.3", "0.8.0", "sources.csv", {"RM373", "RM379", "RM383"}),
        ("0.7.3", "0.8.0", "frequencies.csv", {"RM361", "RM370"}),
        ("0.7.3", "0.8.0", "gene_metrics.csv", {"RM361", "RM370", "RM373"}),
        ("0.7.3", "0.8.0", "gene_validity.csv", {"RM361", "RM370"}),
        ("0.7.3", "0.8.0", "clinical_assertions.csv", {"RM370", "RM373"}),
        ("0.7.3", "0.8.0", "expression_effects.csv", {"RM373"}),
        ("0.7.3", "0.8.0", "gwas_effects.csv", {"RM354", "RM373"}),
        ("0.7.3", "0.8.0", "literature.csv", {"RM258", "RM361", "RM370"}),
        ("0.7.3", "0.8.0", "clin_sig_concordance.csv", {"RM370"}),
        ("0.7.3", "0.8.0", "clin_sig_authority_calls.csv", {"RM370"}),
        ("0.8.8", "0.8.9", "sources.csv", {"RM448"}),
        ("0.8.0", "0.8.1", "resolution.csv", {"RM398", "RM400"}),
        ("0.8.0", "0.8.1", "sources.csv", {"RM398"}),
        ("0.8.1", "0.8.2", "gene_metrics.csv", {"RM410", "RM417"}),
        ("0.8.3", "0.8.4", "gwas_effects.csv", {"RM428"}),
        ("0.8.6", "0.8.7", "sources.csv", {"RM442"}),
        ("0.8.8", "0.8.9", "resolution.csv", {"RM448"}),
        ("0.8.10", "0.9.0", "gene_metrics.csv", {"RM454"}),
        ("0.10.0", "0.11.0", "resolution.csv", {"RM501", "RM502", "RM508"}),
        ("0.10.0", "0.11.0", "sources.csv", {"RM501", "RM508"}),
    ],
)
def test_release_names_the_items_that_changed_the_table(
    previous: str, release: str, table: str, items: set[str]
) -> None:
    reasons = rederive_reasons(previous, release, table)
    assert {item for _, change in reasons.changes for item in change.items} == items
    assert reasons.unknown_releases == ()
