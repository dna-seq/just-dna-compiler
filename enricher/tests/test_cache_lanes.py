"""The cache registry, walked — RM176.

`CACHE_LANES` replaced a hand-kept four-tuple list in `cli.py`, and the reason is what these tests
assert. The list had drifted in the way a list does: three lanes with builders were simply not in it,
so `cache status` reported nine caches on a machine that has twelve, and `cache pull` refused the
other three as unknown names. Nothing anywhere could have noticed, because nothing compared the list
to the set of things it was a list *of*.

**So the premise here is an equality over a walked set** (`@registry-completeness`), never a count.
`assert len(CACHE_LANES) == 12` would pass while a lane was silently swapped for another and would
have to be edited every time the registry grew correctly — the exact counted-prose failure
`test_locations.py` records in its own walk. The sets walked are the `*_build` modules on disk and
the resolver family in `locations`.
"""

import dataclasses
import inspect
import json
import os
from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher import caches, download, ipd_imgt_hla_build, locations, pharmvar
from just_dna_enricher.acmg import load_acmg_snapshot
from just_dna_enricher.caches import (
    CACHE_LANES,
    LANE_STATES,
    LANES_BY_NAME,
    CacheLane,
    LaneStatus,
    RebuildOutcome,
    RebuildRequest,
    lane_status,
    provisioning_closure,
    rebuild_lane,
    snapshot_bytes,
)
from just_dna_enricher.cli import app, cache_commands
from just_dna_enricher.clinvar import clinvar_dataset_label
from just_dna_enricher.cpic_build import DEFINING_PARQUET
from just_dna_enricher.key_compare import KEY_COMPARES
from just_dna_enricher.licensing import (
    CLINPGX_TERMS,
    CPIC_DEFINITION_TERMS,
    CPIC_TERMS,
    MANE_TERMS,
    MITOMAP_TERMS,
    TERMS_BY_SOURCE,
    LicenseRefusal,
    check_declared_use,
)
from just_dna_enricher.producers import DERIVED_PRODUCERS
from just_dna_format.snapshot import release_label as snapshot_release_label
from typer.testing import CliRunner

_SRC = Path(caches.__file__).parent

#: Name the lanes built outside this tier. Each absence of a builder, including a lane
#: populated on demand, must also be justified on the lane rather than slipping past an inequality.
_BUILT_ELSEWHERE = {"ensembl"}

#: The lanes with **no `rebuild` adapter** have different kinds of absence, which is
#: why they are named individually rather than counted. `ensembl`'s snapshot is cut by
#: prepare-annotations, so a rebuild here would be this repository claiming another's artifact.
#: `alphagenome_avi` has a builder and no adapter: its input is 88.5 GB behind a sign-in whose
#: eligibility clause bars classes of holder, so there is nothing for an unattended rebuild to fetch
#: and the operator supplies the file (RM191, `@acquisition-gate-is-not-a-read-gate`).
#: PGS adds a third case. Each score is acquired by enrich, with no bulk snapshot to build.
#: The lanes without a builder module are still a strictly smaller set, and the gap between
#: them is exactly `alphagenome_avi`: **having a builder and being
#: rebuildable are different properties**, and they were the same set until an operator-supplied
#: artifact arrived.
_NO_REBUILD_ADAPTER = {"ensembl", "pgs", "alphagenome_avi"}


def _builder_modules() -> set[str]:
    """Every `<lane>_build.py` in the package, as a lane name.

    `constraint_build` is the gnomAD constraint lane and `drug_labels_build` the regulator labels;
    both already spell their lane name, so the mapping is the filename with the suffix removed and no
    table of exceptions. A new builder whose module is named for something other than its lane will
    fail this and should be renamed rather than excepted.
    """
    return {p.name.removesuffix("_build.py") for p in _SRC.glob("*_build.py")}


def test_every_builder_module_has_a_lane_and_every_lane_has_a_builder_or_reason() -> None:
    """The equality the old list could not state, in both directions.

    Left to right catches the defect that happened: `acmg_build`, `strchive_build` and
    `drug_labels_build` existed with no roster entry. Right to left catches its mirror — a lane kept
    in the registry after its builder was deleted, which would advertise a build that cannot run.

    **It is keyed on having a builder module, not on having a `rebuild` adapter**, and the two were
    the same set until RM191. `alphagenome_avi` has `alphagenome_avi_build.py` and no adapter,
    because its input is a file the tier is not permitted to fetch — so folding the two properties
    together would have forced either an exception here or a lane named for something other than its
    module, and the docstring below says which of those is the right repair.
    """
    absent = {lane.name for lane in CACHE_LANES if lane.no_builder_reason and lane.no_builder_reason.strip()}
    assert _builder_modules() == {lane.name for lane in CACHE_LANES} - absent
    assert _BUILT_ELSEWHERE <= absent

    # And the narrower property, stated separately because it stopped coinciding: a `rebuild`
    # adapter means *this tier can acquire the bytes and rebuild unattended*, which a builder module
    # does not imply. Keyed on names rather than on a count, so a lane that quietly lost its
    # adapter fails here instead of being read as another operator-supplied artifact or on-demand lane.
    assert {lane.name for lane in CACHE_LANES if lane.rebuild is None} == _NO_REBUILD_ADAPTER
    assert absent < _NO_REBUILD_ADAPTER


def test_every_lane_resolves_through_the_locations_family() -> None:
    """A lane's `resolve` must be the module's real resolver, not a lambda that happens to type-check.

    Pinned as an identity comparison because the failure it guards is subtle: two lanes pointed at
    one resolver reports a snapshot present under both names, and `cache status` would look right.
    """
    for lane in CACHE_LANES:
        assert lane.resolve is getattr(locations, f"resolve_{lane.name}_reference"), lane.name
    assert len({lane.resolve for lane in CACHE_LANES}) == len(CACHE_LANES)


def test_every_lane_pairs_its_resolver_with_the_matching_default_directory() -> None:
    """`prepare` *writes* to `default_dir`, so a lane pointing at another's would provision over it.

    `resolve` cannot answer this question — it returns `None` for an absent cache, and an absent
    cache is exactly the case provisioning exists for — so the directory is its own field and is
    checked the way the resolver already is: identity against the `locations` function, and
    distinctness across the registry.
    """
    for lane in CACHE_LANES:
        assert lane.default_dir is getattr(locations, f"default_{lane.name}_cache_dir"), lane.name
    assert len({lane.default_dir for lane in CACHE_LANES}) == len(CACHE_LANES)


def test_every_lane_names_a_distinct_cache_subdirectory() -> None:
    """Two lanes sharing a subdirectory would have each overwrite the other's snapshot in one base."""
    subdirs = [lane.subdir for lane in CACHE_LANES]
    assert len(set(subdirs)) == len(subdirs), subdirs
    for lane in CACHE_LANES:
        assert lane.subdir == getattr(locations, f"{lane.name.upper()}_SUBDIR"), lane.name


def test_an_absent_stage_states_its_reason_and_a_present_one_does_not() -> None:
    """The biconditional, in both directions, for both absences.

    One direction is the defect the fields exist to prevent: an unpublishable lane whose reason lives
    only in a comment tells an operator nothing at the point they ask. The other is the defect that
    follows a repair — a lane that gains a publish command and keeps its excuse goes on telling
    people to build their own, which is worse than never having said it.
    """
    for lane in CACHE_LANES:
        assert (lane.unpublished is None) == (lane.ensure is not None and not lane.per_host), lane.name
        assert (lane.unbuilt is None) == (lane.rebuild is not None), lane.name
        if lane.name in _BUILT_ELSEWHERE:
            # Ensembl is pullable and has no `publish_repo`, and that is not the same defect: the
            # snapshot on HuggingFace is real, and prepare-annotations is what uploads it. The field
            # means "the repo THIS tier publishes to", so a lane this tier does not build cannot
            # have one — which is why the biconditional below is scoped to the lanes it builds.
            assert lane.publish_repo is None, lane.name
            continue
        # A pull through the Hub needs a matching upload target. Direct curator acquisition
        # is the per-host route, recorded separately from a publishable snapshot.
        assert (lane.publish_repo is None) == (lane.ensure is None or lane.per_host), lane.name


def test_every_lanes_pull_is_a_public_function_of_download() -> None:
    """A lane's `ensure` is the name a host calls to pull it, so none is private (RM412).

    Open Targets was pulled through `download._ensure_opentargets_snapshot` for the 0.8 line, because a
    new public function was minor scope on `main`; 0.9 gives it the name its siblings have. Walked, so
    the next lane that ships with a private `ensure` fails here instead of in a host's import.
    """
    for lane in CACHE_LANES:
        if lane.ensure is None:
            continue
        name = lane.ensure.__name__
        assert not name.startswith("_"), f"{lane.name} is pulled through a private name, {name}"
        assert getattr(download, name) is lane.ensure, f"{lane.name}'s ensure is not download.{name}"


def test_a_lane_whose_ensure_takes_the_declared_use_says_so_in_a_field() -> None:
    """`CacheLane.ensure_takes_declared_use` is the field the provisioners read (`cache prepare`'s
    `_ensure_declaration`, `cache pull`), never `lane.name == "ensembl"` (review round 1, item 4). It equals,
    lane by lane, whether the lane's `ensure` has a `declared_use` parameter."""
    assert {lane.name: lane.ensure_takes_declared_use for lane in CACHE_LANES} == {
        lane.name: lane.ensure is not None and "declared_use" in inspect.signature(lane.ensure).parameters
        for lane in CACHE_LANES
    }
    assert any(lane.ensure_takes_declared_use for lane in CACHE_LANES), "the walk is not vacuous"
    source = inspect.getsource(caches) + inspect.getsource(cache_commands)
    assert 'lane.name == "ensembl"' not in source


def test_cache_status_prints_every_lane_state_in_its_own_word(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A walk over `LANE_STATES` (review round 1, item 11): `cache status` used to print `present` for any
    state it did not name, so a new state would have read as a usable snapshot."""
    lane = LANES_BY_NAME["clinvar"]
    statuses = [
        LaneStatus(
            lane,
            state,
            tmp_path,
            path=tmp_path if state in ("present", "stale") else None,
            stale="it pins another parent" if state == "stale" else None,
        )
        for state in sorted(LANE_STATES)
    ]
    monkeypatch.setattr(cache_commands, "lane_status", lambda: statuses)
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    words = [line.split()[1] for line in result.output.splitlines() if line.strip()]
    assert words == sorted(LANE_STATES)


def test_every_lane_can_name_the_release_its_snapshot_holds(tmp_path: Path) -> None:
    """Walked, because the defect was one lane silently answering nothing (RM180).

    `cache status` read `release.json`'s `dataset` for every lane. Eleven write it; ClinVar writes
    `clinvar_file_date` instead, so the fastest-moving snapshot in the registry was the one printing a
    blank release while every slower one printed its own. A per-lane reader fixes it, and this asserts
    the property over the whole registry rather than over the lane that happened to be wrong.
    """
    for lane in CACHE_LANES:
        directory = tmp_path / lane.name
        directory.mkdir()
        (directory / locations.RELEASE_FILENAME).write_text(
            json.dumps({"dataset": f"{lane.name}_2026-09-03", "clinvar_file_date": "2026-08-29"}),
            encoding="utf-8",
        )
        assert lane.release_label(directory) is not None, lane.name
        # …and an unlabelled snapshot withholds rather than inventing one
        bare = tmp_path / f"{lane.name}-bare"
        bare.mkdir()
        assert lane.release_label(bare) is None, lane.name


def test_the_lane_that_reads_its_release_differently_is_exactly_the_one_named() -> None:
    """The exception is enumerated, so it cannot quietly grow — the shape `build_command` needed.

    A second lane that stops writing `dataset` should have to say so here rather than start printing
    a blank label, which is how ClinVar's went unnoticed. Since RM303 the set is empty: ClinVar's
    builder writes `dataset`, and the snapshot model reads an older ClinVar release's
    `clinvar_file_date` through the same formula, so its override went. Since RM372 it is `ensembl`:
    the split release states its release in `manifest.json`, built by prepare-annotations, and carries
    no `release.json` (`test_ensembl_split_release.py` pins what its label reads). Since RM561,
    `mitomap_miss`: a derived lane, whose builder records its two parents and no `dataset` of its own, so
    its label is the pair (`test_mitomap_draft.py` pins it on two recorded payloads).
    """
    overridden = {lane.name for lane in CACHE_LANES if lane.release_label is not snapshot_release_label}
    assert overridden == {"ensembl", "mitomap_miss"}


def test_the_clinvar_label_is_the_one_the_drafter_writes(tmp_path: Path) -> None:
    """Shared rather than mirrored: two spellings of one label never match, and never fail either."""
    directory = tmp_path / "clinvar"
    directory.mkdir()
    (directory / locations.RELEASE_FILENAME).write_text(
        json.dumps({"clinvar_file_date": "2026-08-29", "record_count": 4460499}),
        encoding="utf-8",
    )
    lane = LANES_BY_NAME["clinvar"]
    assert lane.release_label(directory) == clinvar_dataset_label(directory)
    assert lane.release_label(directory) == "clinvar_2026-08-29"


def test_every_lane_names_registered_licence_sources_or_explains_their_absence() -> None:
    for lane in CACHE_LANES:
        assert set(lane.licence_sources) <= TERMS_BY_SOURCE.keys(), lane.name
        assert (lane.no_licence_sources_reason is None) == bool(lane.licence_sources), lane.name
        if lane.no_licence_sources_reason is not None:
            assert lane.no_licence_sources_reason.strip(), lane.name
        if lane.terms is not None:
            assert lane.terms.source in lane.licence_sources, lane.name
        if lane.parents:
            assert set(lane.licence_sources) == {
                key for parent in lane.parents for key in LANES_BY_NAME[parent].licence_sources
            }, lane.name


@pytest.mark.parametrize(
    ("sources", "reason"),
    [((), None), ((), "  "), ((MANE_TERMS.source,), "missing"), ((MANE_TERMS.source,), "")],
)
def test_licence_sources_and_a_reason_are_mutually_exclusive_and_one_is_required(
    sources: tuple[str, ...], reason: str | None
) -> None:
    with pytest.raises(ValueError, match="state licence sources or a reason for their absence"):
        dataclasses.replace(LANES_BY_NAME["mane"], licence_sources=sources, no_licence_sources_reason=reason)


def test_licence_sources_distinguish_a_notice_from_no_registered_terms() -> None:
    assert LANES_BY_NAME["mane"].licence_sources == (MANE_TERMS.source,)
    assert MANE_TERMS.license is None and MANE_TERMS.notice
    acmg = LANES_BY_NAME["acmg"]
    assert acmg.licence_sources == ()
    assert acmg.no_licence_sources_reason and "ACMG/Elsevier" in acmg.no_licence_sources_reason
    assert LANES_BY_NAME["mitomap"].licence_sources == (MITOMAP_TERMS.source,)
    assert LANES_BY_NAME["mitomap"].terms is None


def test_licence_sources_match_the_producers_release_lanes() -> None:
    by_lane: dict[str, set[str]] = {}
    for producers in DERIVED_PRODUCERS.values():
        for producer in producers:
            for source, name in producer.release_lanes:
                by_lane.setdefault(name, set()).add(source)
    assert {lane.name: set(lane.licence_sources) for lane in CACHE_LANES if lane.name in by_lane} == by_lane


def test_only_the_cpic_definitions_table_keeps_the_no_sale_gate_on_a_keyed_read() -> None:
    """RM721: CPIC's curation is CC0 and its allele definitions keep PharmVar's bar. Every keyed table of the lane
    except `allele_definitions` gates on the CC0 terms, that one and any table not keyed gate on the lane's own (the
    stricter, which whole-lane acquisition always uses), and no other lane declares table terms."""
    cpic = LANES_BY_NAME["cpic"]
    assert cpic.terms is CPIC_DEFINITION_TERMS
    # Both halves are stated here, never one as the rest of the other (RM739): a table added to the lane
    # is in neither, so this goes red until somebody reads whose terms it carries.
    curation = {"alleles", "diplotypes", "genes", "recommendations"}
    restricted = {Path(DEFINING_PARQUET).stem}
    assert dict(cpic.table_terms) == dict.fromkeys(curation, CPIC_TERMS)
    assert not curation & restricted
    assert set(KEY_COMPARES["cpic"]) == curation | restricted
    assert {cpic.terms_for_table(table=table) for table in restricted} == {CPIC_DEFINITION_TERMS}
    assert [lane.name for lane in CACHE_LANES if lane.table_terms] == ["cpic"]


def test_an_unclassified_cpic_table_is_refused_to_a_commercial_read() -> None:
    terms = LANES_BY_NAME["cpic"].terms_for_table(table="a_table_nobody_classified")
    assert terms is CPIC_DEFINITION_TERMS
    with pytest.raises(LicenseRefusal):
        check_declared_use(terms, "commercial")


def test_the_licence_gated_lanes_are_the_ones_carrying_terms() -> None:
    """Derived from `licensing`, not restated: the gate `cache pull` applies comes from this field.

    ClinPGx's terms cover two archives — the annotation lane and the drug labels — so the same
    `SourceTerms` object appears twice, which is the point of comparing the *sources* rather than
    counting the lanes.

    `alphagenome_avi` joined on 2026-09-10 and is the first entry here whose `commercial_use` is
    **`True`** (RM195): the other four carry terms this workspace has read as forbidding sale, while
    AlphaGenome's classify AVI as Permissive Use — commercial and non-commercial — on a page now
    pinned in `docs/vendor/`. It shipped as `None` for a day, which is the state this docstring used
    to describe. Carrying terms and being *refused* are
    different things, and `_gate` already keeps them apart — a refusal is a `False` outcome, an
    unestablished permission is a `None` one.

    `pubmind` joined on 2026-10-02 (RM320), when WGLab answered that its table is CC BY-NC-ND 4.0.
    Its lane has no `ensure`, so the field gates `cache rebuild` there rather than `cache pull`.
    """
    cpic = LANES_BY_NAME["cpic"]
    assert set(cpic.licence_sources) == {"cpic", "cpic_definitions"}
    assert cpic.terms_for_table(table="unclassified") is cpic.terms
    gated = {lane.name: lane.terms.source for lane in CACHE_LANES if lane.terms is not None}
    assert gated == {
        "alphagenome_avi": "alphagenome_avi",
        "clinpgx": "clinpgx",
        "cpic": "cpic_definitions",
        "drug_labels": "clinpgx",
        "dbsnp_history": "dbsnp",
        "pharmvar": "pharmvar",
        "ipd_imgt_hla": "ipd_imgt_hla",
        "pubmind": "pubmind",
    }


def test_lanes_by_name_is_derived_from_the_registry() -> None:
    assert LANES_BY_NAME == {lane.name: lane for lane in CACHE_LANES}


def test_every_build_command_the_registry_names_is_one_the_cli_answers_to() -> None:
    """`cache status` interpolates this string, so it is an instruction and it has to be runnable.

    The defect this replaces was a composed one — `f"`{lane.name} build`"` — which is right for ten
    lanes and wrong for the two that do not follow the convention: there is no `drug_labels build`
    and no `constraint build`, and `cache status` printed both. A string a message hands an operator
    cannot come from a naming rule two members break (`@warning-text-is-api`).

    Walked against the real Typer tree rather than a list here, because a second list would have the
    same failure mode as the first.
    """
    runner = CliRunner()
    for lane in CACHE_LANES:
        if lane.build_command is None:
            assert lane.rebuild is None, f"{lane.name} can be rebuilt but names no command"
            continue
        result = runner.invoke(app, [*lane.build_command.split(), "--help"])
        assert result.exit_code == 0, f"`{lane.build_command}` is not a command: {result.output}"


def test_every_publishable_lane_can_actually_be_published() -> None:
    """A `publish_repo` nothing can reach is a field, not a capability (RM202).

    This is the guard the build side already had and the publish side did not, and the gap cost
    exactly what it was shaped to cost: RM198 gave `alphagenome_avi` a `publish_repo`, asserted the
    *field* was set, and shipped. `cache rebuild --publish` walks lanes with a `rebuild` adapter —
    which is every publishable lane but that one, because its source is behind an eligibility gate
    and there is nothing for an unattended rebuild to fetch. So the repo was wired and unreachable,
    and the tests that passed were testing the registry's data rather than what an operator can run.

    Two routes, and a lane that publishes must have exactly one: the rebuild loop, or a command of
    its own. Walked against the real Typer tree, never a list — a second list has the first one's
    failure mode.
    """
    runner = CliRunner()
    for lane in CACHE_LANES:
        if lane.publish_repo is None:
            assert lane.publish_command is None, (
                f"{lane.name} names a publish command but has no repo to publish to"
            )
            continue
        assert (lane.rebuild is not None) != (lane.publish_command is not None), (
            f"{lane.name} is publishable by {'both routes' if lane.rebuild else 'neither route'}: "
            "it needs a rebuild adapter (so `cache rebuild --publish` reaches it) or its own "
            "publish command, and exactly one of them"
        )
        if lane.publish_command:
            result = runner.invoke(app, [*lane.publish_command.split(), "--help"])
            assert result.exit_code == 0, f"`{lane.publish_command}` is not a command: {result.output}"


# ── the rebuild endpoint ────────────────────────────────────────────────────────────────────────


def test_a_lane_that_cannot_run_unattended_is_not_a_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Four lanes land in the third state for four different reasons, and none of them is an error.

    Run through the real CLI rather than the adapters, because the thing under test is the exit code:
    a nightly rebuild that exited 1 because PharmVar needs a personal key would be reporting the
    licence working as designed.

    `_checkout_assets` is emptied because this suite runs *inside* the checkout, which now supplies
    the ACMG workbook by default — so without this the lane builds and the case under test is one
    short. That is the state a plain `pip install` is in, and the one this lane's message is written
    for.
    """
    monkeypatch.setattr(caches, "_checkout_assets", list)
    result = CliRunner().invoke(
        app,
        [
            "cache",
            "rebuild",
            "--out",
            str(tmp_path),
            "--only",
            "acmg",
            "--only",
            "civic",
            "--only",
            "pharmvar",
            "--only",
            "ensembl",
        ],
    )
    assert result.exit_code == 0, result.output
    printed = result.output + (result.stderr if result.stderr_bytes else "")
    assert "rebuilt 0, failed 0, not run 4" in printed
    for expected in ("workbook", "release date to pin", "forbids sale", "prepare-annotations"):
        assert expected in printed, printed


def test_an_unknown_cache_name_is_refused_by_every_flag_that_takes_one(tmp_path: Path) -> None:
    """`--only`, `--pin` and `--source` all name a lane, so all three check the same registry.

    A flag validating against its own idea of the lane set is how one of them comes to accept a name
    the others reject; they share `_pairs`/`_selected` precisely so they cannot drift.
    """
    runner = CliRunner()
    for flag, value in (("--only", "nosuch"), ("--pin", "nosuch=1"), ("--source", "nosuch=/tmp/x")):
        result = runner.invoke(app, ["cache", "rebuild", "--out", str(tmp_path), flag, value])
        assert result.exit_code != 0, f"{flag} accepted an unknown lane"
        printed = result.output + (result.stderr if result.stderr_bytes else "")
        assert "nosuch" in printed


def test_a_pin_without_a_value_is_refused_rather_than_read_as_empty(tmp_path: Path) -> None:
    """`--pin mane=` would otherwise pin the empty string, which builds the moving default silently."""
    result = CliRunner().invoke(app, ["cache", "rebuild", "--out", str(tmp_path), "--pin", "mane="])
    assert result.exit_code != 0
    printed = result.output + (result.stderr if result.stderr_bytes else "")
    assert "lane=value" in printed


def test_every_adapter_takes_a_request_and_returns_an_outcome() -> None:
    """The uniform signature is what lets `rebuild_lane` have no per-lane branches.

    Walked rather than spot-checked: an adapter with an extra keyword would work when called from its
    own test and fail in the loop, which is the failure a registry is supposed to make impossible.
    """
    for lane in CACHE_LANES:
        if lane.rebuild is None:
            continue
        signature = inspect.signature(lane.rebuild)
        assert list(signature.parameters) == ["request"], lane.name


def test_a_lane_with_no_builder_reports_the_reason_the_registry_carries(tmp_path: Path) -> None:
    ensembl = LANES_BY_NAME["ensembl"]
    outcome = rebuild_lane(ensembl, RebuildRequest(out_dir=tmp_path / "ensembl"))
    assert outcome == RebuildOutcome("ensembl", None, ensembl.unbuilt)
    assert outcome.label == "not run"


def test_a_local_catalogue_rebuilds_strchive_with_no_network(tmp_path: Path) -> None:
    """`--source` is the off-switch, and an off-switch needs its own probe (`@off-switch-needs-a-probe`).

    Reading the flag is not evidence it reaches the builder: the adapter could accept `source` and go
    on downloading, and every test that only checked the flag parsed would pass. So this one runs the
    real build from the repository's own catalogue slice, offline, and asserts the snapshot on disk.
    """
    slice_file = Path(__file__).resolve().parents[2] / "assets" / "strchive_loci_slice.json"
    outcome = rebuild_lane(
        LANES_BY_NAME["strchive"],
        RebuildRequest(out_dir=tmp_path / "strchive", source=slice_file, pin="v0.0.1"),
    )
    assert outcome.built is True, outcome.detail
    assert (tmp_path / "strchive" / locations.STRCHIVE_CATALOGUE_FILENAME).is_file()
    assert "strchive_v0.0.1" in outcome.detail


def test_an_unpinned_strchive_build_is_built_and_says_it_cannot_name_its_release(
    tmp_path: Path,
) -> None:
    """Built, not failed — and the thing it cannot do is stated rather than papered over.

    The catalogue is usable without a pin; what a reader loses is the ability to say which release a
    comparison ran against, which is a property of the snapshot and not an error in this run.
    """
    slice_file = Path(__file__).resolve().parents[2] / "assets" / "strchive_loci_slice.json"
    outcome = rebuild_lane(
        LANES_BY_NAME["strchive"],
        RebuildRequest(out_dir=tmp_path / "s", source=slice_file),
    )
    assert outcome.built is True
    assert "unlabelled" in outcome.detail


@pytest.mark.parametrize("lane_name", ["mane", "civic"])
def test_the_three_file_lanes_refuse_a_single_source_rather_than_half_using_it(
    lane_name: str,
    tmp_path: Path,
) -> None:
    """Two of three is not a build for either, so `--source` is refused instead of partly honoured."""
    outcome = rebuild_lane(
        LANES_BY_NAME[lane_name],
        RebuildRequest(out_dir=tmp_path / lane_name, source=tmp_path / "one.txt", pin="1.5"),
    )
    assert outcome.built is None
    assert "three" in outcome.detail


def test_a_relative_source_path_builds_rather_than_raising(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`Path("./x.xlsx").as_uri()` raises, and a relative path is what an operator types.

    The documented invocation is `--source acmg=./acmg_sf_v3.3.xlsx`, so the documented one was the
    one that produced a traceback instead of an outcome. Run from a directory holding the workbook,
    which is the shape of the failure rather than a reconstruction of it.
    """
    pytest.importorskip("openpyxl")
    workbook = Path(__file__).resolve().parents[2] / "assets" / "acmg_sf_v3.3.xlsx"
    staged = tmp_path / workbook.name
    staged.write_bytes(workbook.read_bytes())
    monkeypatch.chdir(tmp_path)

    outcome = rebuild_lane(
        LANES_BY_NAME["acmg"],
        RebuildRequest(out_dir=Path("out") / "acmg", source=Path("./" + workbook.name)),
    )
    assert outcome.built is True, outcome.detail
    assert (tmp_path / "out" / "acmg" / locations.ACMG_SNAPSHOT_FILENAME).is_file()


def test_pharmvar_separates_no_key_from_a_key_that_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No key is the designed third state; a configured key that then fails is asked-and-failed.

    PharmVar has one flat error class and its 401 is identical for an absent, a malformed and an
    unrecognised key, so the split cannot come from the exception — it is decided before the request.
    Folding the second case into *not run* would leave a nightly rebuild quiet about a broken lane
    (`@answered-is-not-absent`). The empty string rather than `delenv`, because a `.env` refills a
    deleted variable and a real one still wins (`@test-no-credential`).
    """
    monkeypatch.setenv(pharmvar.API_KEY_ENV, "")
    no_key = rebuild_lane(
        LANES_BY_NAME["pharmvar"],
        RebuildRequest(out_dir=tmp_path / "p", declared_use="non-commercial"),
    )
    assert no_key.built is None
    assert pharmvar.API_KEY_ENV in no_key.detail

    monkeypatch.setenv(pharmvar.API_KEY_ENV, "a-key-that-will-not-work")
    monkeypatch.setattr(
        caches.pharmvar_build,
        "build_snapshot",
        lambda *a, **k: (_ for _ in ()).throw(pharmvar.PharmVarError("PharmVar rejected the key")),
    )
    with_key = rebuild_lane(
        LANES_BY_NAME["pharmvar"],
        RebuildRequest(out_dir=tmp_path / "q", declared_use="non-commercial"),
    )
    assert with_key.built is False, "a key that fails is a failure, not a lane opting out"


def test_the_civic_adapter_takes_the_same_three_files_the_per_lane_command_does() -> None:
    """One release must not build two different snapshots depending on which caller asked.

    RM169 made `--submitted` opt-in because the release VCF *widens the status basis*: it admits
    submitted-but-not-accepted evidence. An adapter fetching it unconditionally would make
    `cache rebuild --pin civic=X` and `civic build --release X` two artifacts from one release, which
    is the fork this endpoint exists to prevent. Asserted on the source rather than by running a
    build, because the alternative is four network fetches.
    """
    source = inspect.getsource(caches._rebuild_civic)
    assert "CIVIC_VCF_FILE" not in source
    assert "status_basis" in source, "and the outcome prints the basis, so a divergence is visible"


def test_a_source_path_that_does_not_exist_is_refused_before_anything_downloads(
    tmp_path: Path, cli_text
) -> None:
    """A typo in an operator-supplied path must not cost a full run first.

    `--source acmg=<workbook>` is a path, and typer's `exists=True` cannot reach a value embedded in
    a `lane=value` string — so a mistyped one used to travel all the way to the lane's builder and
    surface as a bare `[Errno 2] No such file or directory` **after** every lane before it had
    downloaded. ACMG is last in the registry, so that is the whole run (`@specific-rejection`: a
    generic rejection is a dead end where a specific one is a fix).
    """
    result = CliRunner().invoke(
        app,
        [
            "cache",
            "rebuild",
            "--out",
            str(tmp_path),
            "--only",
            "acmg",
            "--source",
            f"acmg={tmp_path / 'nope.xlsx'}",
        ],
    )
    assert result.exit_code != 0
    # Rich wraps the refusal inside a box, so a phrase is split across lines by border characters at
    # a width nobody chose. The text is normalized before it is matched — pinning a message against
    # its own line-wrapping tests the terminal width, not the message (`@warning-text-is-api` is
    # about the words).
    printed = cli_text(result)
    assert "not a readable file" in printed
    assert "nothing will fetch it" in printed


def test_a_source_path_may_be_written_with_a_tilde(tmp_path: Path, cli_text) -> None:
    """`--source acmg=~/x.xlsx` puts the tilde inside an assignment, where no shell expands it.

    So the CLI expands it, at the check and again where the path is used — a validation that
    expanded and a build that did not would refuse a good path or accept a bad one, depending which
    way round the omission fell.
    """
    workbook = Path(__file__).resolve().parents[2] / "assets" / "acmg_sf_v3.3.xlsx"
    staged = tmp_path / "home" / "acmg.xlsx"
    staged.parent.mkdir()
    staged.write_bytes(workbook.read_bytes())

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "cache",
            "rebuild",
            "--out",
            str(tmp_path / "out"),
            "--only",
            "acmg",
            "--source",
            "acmg=~/acmg.xlsx",
        ],
        env={"HOME": str(staged.parent)},
    )
    assert "not a readable file" not in cli_text(result), result.output


# ── the ACMG workbook the checkout already carries ──────────────────────────────────────────────


def test_the_checkouts_own_workbook_is_used_when_nobody_names_one(tmp_path: Path) -> None:
    """The lane's input ships in `assets/`, so a checkout should not have to be told where it is.

    Asserted on the built snapshot rather than on the message: the point is that a real workbook was
    read, and the version comes off the file rather than out of this test.
    """
    outcome = rebuild_lane(LANES_BY_NAME["acmg"], RebuildRequest(out_dir=tmp_path / "acmg"))
    assert outcome.built is True, outcome.detail
    listed = load_acmg_snapshot(tmp_path / "acmg")
    assert listed.version and listed.genes
    assert listed.version in outcome.detail


def test_a_named_workbook_still_outranks_the_checkouts(tmp_path: Path) -> None:
    """`--source` is explicit and explicit always wins — the default fills the *unset* case only."""
    workbook = Path(__file__).resolve().parents[2] / "assets" / "acmg_sf_v3.3.xlsx"
    copied = tmp_path / "mine.xlsx"
    copied.write_bytes(workbook.read_bytes())
    outcome = rebuild_lane(
        LANES_BY_NAME["acmg"],
        RebuildRequest(out_dir=tmp_path / "acmg", source=copied),
    )
    assert outcome.built is True, outcome.detail
    assert "mine.xlsx" in outcome.detail


def test_two_workbooks_are_reported_rather_than_ordered(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A directory with v3.3 and v3.4 has two answers and nothing orders them.

    "The highest version" is an ordering somebody would have to define, and filename sort is not it —
    a v3.10 would sort below v3.4. So several is reported like none, naming them, and the operator
    says which (`@multiplicity-is-a-finding`).
    """
    assets = tmp_path / "assets"
    assets.mkdir()
    real = Path(__file__).resolve().parents[2] / "assets" / "acmg_sf_v3.3.xlsx"
    for name in ("acmg_sf_v3.3.xlsx", "acmg_sf_v3.4.xlsx"):
        (assets / name).write_bytes(real.read_bytes())
    monkeypatch.setattr(caches, "_checkout_assets", lambda: [assets])

    outcome = rebuild_lane(LANES_BY_NAME["acmg"], RebuildRequest(out_dir=tmp_path / "acmg"))
    assert outcome.built is None, "picking one would be an ordering nobody defined"
    assert "acmg_sf_v3.3.xlsx" in outcome.detail and "acmg_sf_v3.4.xlsx" in outcome.detail


def test_no_checkout_falls_back_to_the_operator_supplied_message(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`assets/` is deliberately not in the wheel, so a plain install must still say what it needs.

    The workbook is ACMG/Elsevier supplementary material and shipping it in a published package is
    the redistribution question this lane's registry entry records as unestablished — so the default
    is a convenience for a checkout and never a promise the package makes.
    """
    monkeypatch.setattr(caches, "_checkout_assets", list)
    outcome = rebuild_lane(LANES_BY_NAME["acmg"], RebuildRequest(out_dir=tmp_path / "acmg"))
    assert outcome.built is None
    assert "--source acmg=" in outcome.detail


def test_the_glob_is_not_pinned_to_one_version() -> None:
    """v3.2 → v3.3 happened in June 2025 and v3.4 will happen too.

    A constant naming today's file stops finding the asset the day the next one lands, silently, and
    the silence falls in the direction that scrapes NCBI's stale page.
    """
    assert "v*" in caches.ACMG_WORKBOOK_GLOB
    assert caches.ACMG_WORKBOOK_GLOB.endswith(".xlsx")


# ── prepare: pull what is published, build what is not ──────────────────────────────────────────


def test_prepare_picks_each_lanes_route_from_the_registry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The routing rule, asserted over the whole registry rather than sampled.

    A lane with an `ensure` pulls; one without it builds, because it is unpublished for a recorded
    reason and building is the only route there will ever be. Neither leg is exercised here — both
    are stubbed — because the thing under test is *which* one each lane takes, and running them would
    make this a network test that also happens to check the routing.
    """
    pulled: list[str] = []
    built: list[str] = []

    def stub_build(lane, req):
        built.append(lane.name)
        req.out_dir.mkdir(parents=True, exist_ok=True)  # a real builder writes; so does this one
        return caches.RebuildOutcome(lane.name, True, "stub", req.out_dir)

    monkeypatch.setattr(caches, "rebuild_lane", stub_build)
    lanes = []
    for lane in CACHE_LANES:
        base = tmp_path / lane.name
        stub_ensure = None
        if lane.ensure is not None:

            def stub_ensure(_name=lane.name, _base=base, **_):
                pulled.append(_name)
                _base.mkdir(parents=True, exist_ok=True)
                return _base

        lanes.append(
            dataclasses.replace(
                lane,
                ensure=stub_ensure,
                resolve=lambda: None,
                default_dir=lambda _base=base: _base,
                terms=None,
            )
        )
    outcomes = caches.prepare_caches(lanes)

    by_name = {o.lane: o for o in outcomes}
    # A lane built only when named is never built by prepare, named or not (RM431).
    builds = {
        x.name for x in CACHE_LANES if x.ensure is None and x.rebuild is not None and x.named_only is None
    }
    for lane in CACHE_LANES:
        expected = "pulled" if lane.ensure is not None else ("built" if lane.name in builds else "none")
        assert by_name[lane.name].route == expected, lane.name
    assert set(pulled) == {x.name for x in CACHE_LANES if x.ensure is not None}
    assert set(built) == builds


def test_prepare_leaves_a_present_cache_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Idempotent and cheap to re-run, like `cache pull` — and for a sharper reason.

    Re-deriving a snapshot something may be reading is how a resolver comes to see a half-written
    table, and a short parquet still has a footer. Re-cutting one is `cache rebuild`, which writes
    somewhere else on purpose.
    """
    touched: list[str] = []
    lane = dataclasses.replace(
        LANES_BY_NAME["strchive"],
        resolve=lambda: tmp_path / "already-here",
        # Since RM420 the lane's own `ensure` is asked whether the hub publishes another release (one
        # small read, `test_cache_pull_follows_the_hub.py`); a stub that finds it current moves nothing.
        ensure=lambda **_: touched.append("asked") or tmp_path / "already-here",
        default_dir=lambda: tmp_path / "already-here",
    )
    monkeypatch.setattr(caches, "rebuild_lane", lambda *a, **k: touched.append("built"))
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path))
    assert outcome.route == "present" and outcome.ready is True
    assert touched == ["asked"], "a present cache must cost neither a download nor a build"


def _whole(path: Path) -> None:
    """A file the footer check accepts: `PAR1` at both ends."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"PAR1-body-PAR1")


def _clinvar_lane_at(cache: Path, ensure, **overrides):
    fields = {"resolve": lambda: cache, "ensure": ensure, "default_dir": lambda: cache, **overrides}
    return dataclasses.replace(LANES_BY_NAME["clinvar"], **fields)


def test_prepare_completes_an_unrecorded_pulled_cache_that_lacks_published_files(tmp_path: Path) -> None:
    """RM339: a cache pulled before the pull record existed, cut short, used to read as present here.

    It is compared with the published listing once, through the lane's own `ensure`, and the route
    says that something was fetched rather than calling the cache present.
    """
    cache = tmp_path / "clinvar"
    _whole(cache / "data" / "clinvar-chr1.parquet")

    def ensure(**_) -> Path:
        _whole(cache / "data" / "clinvar-chr2.parquet")
        return cache

    outcome = caches.prepare_lane(_clinvar_lane_at(cache, ensure), RebuildRequest(out_dir=tmp_path))
    assert (outcome.ready, outcome.route) == (True, "pulled")
    assert "no pull record" in outcome.detail


def test_prepare_leaves_a_recorded_cache_and_a_foreign_place_and_a_gated_lane_alone(tmp_path: Path) -> None:
    """The compare reaches only a cache in the place `ensure` writes, with the terms met.

    A recorded cache there reaches `ensure` too since RM420, which asks the hub's release; a stub that
    finds it current leaves it present.
    """
    touched: list[str] = []
    cache = tmp_path / "clinvar"
    _whole(cache / "data" / "clinvar-chr1.parquet")

    def ensure(**_) -> Path:
        touched.append("asked")
        return cache

    # an override pointing elsewhere: `ensure` would write to the default directory, not here
    lane = _clinvar_lane_at(cache, ensure, default_dir=lambda: tmp_path / "default")
    assert caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path)).route == "present"
    # a gated lane under an unstated use: present as before, never skipped
    lane = dataclasses.replace(_clinvar_lane_at(cache, ensure), name="clinpgx", terms=CLINPGX_TERMS)
    assert caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path)).route == "present"
    # a cache whose pull record says it is complete
    (cache / locations.PULL_RECORD_FILENAME).write_text(
        '{"files": ["data/clinvar-chr1.parquet"]}', encoding="utf-8"
    )
    assert touched == []
    assert caches.prepare_lane(_clinvar_lane_at(cache, ensure), RebuildRequest(out_dir=tmp_path)).route == (
        "present"
    )
    assert touched == ["asked"]


def test_a_built_lane_is_staged_and_moved_rather_than_written_in_place(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The build target is never the live directory while the build is running.

    The resolvers read by globbing, so a build writing straight into the cache is visible half-done —
    and unlike a truncated download there is no footer check to catch it, because the file is real.
    Asserted on where the builder was *pointed*, which is the property; the move is then observable
    from the outside.
    """
    target = tmp_path / "acmg_sf"
    pointed: list[Path] = []

    def fake_rebuild(lane, request):
        pointed.append(request.out_dir)
        request.out_dir.mkdir(parents=True, exist_ok=True)
        (request.out_dir / "acmg_sf.csv").write_text("gene\n", encoding="utf-8")
        return caches.RebuildOutcome(lane.name, True, "stub", request.out_dir)

    monkeypatch.setattr(caches, "rebuild_lane", fake_rebuild)
    lane = dataclasses.replace(
        LANES_BY_NAME["acmg"],
        resolve=lambda: None,
        default_dir=lambda: target,
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=target))

    assert pointed == [target.parent / "acmg_sf.incoming"], "built into the live directory"
    assert outcome.ready is True and outcome.route == "built"
    assert (target / "acmg_sf.csv").is_file()
    assert not (target.parent / "acmg_sf.incoming").exists(), "the staging directory is not left behind"


def test_a_failed_build_leaves_no_half_snapshot_behind(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A lane that fails must not leave a directory a later `cache status` calls present."""
    target = tmp_path / "acmg_sf"

    def failing(lane, request):
        request.out_dir.mkdir(parents=True, exist_ok=True)
        (request.out_dir / "acmg_sf.csv").write_text("half\n", encoding="utf-8")
        return caches.RebuildOutcome(lane.name, False, "the source went away")

    monkeypatch.setattr(caches, "rebuild_lane", failing)
    lane = dataclasses.replace(
        LANES_BY_NAME["acmg"],
        resolve=lambda: None,
        default_dir=lambda: target,
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=target))
    assert outcome.ready is False
    assert not target.exists()
    assert not (target.parent / "acmg_sf.incoming").exists()


def test_a_repo_nobody_has_published_is_unavailable_rather_than_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`prepare`'s job is to leave the machine usable, and an unpublished repo is a fact about the
    world that no retry changes — so it is the third state, and the exit code stays clean."""

    def unpublished(**_):
        raise caches.SnapshotNotPublished("nothing at datasets/x/data")

    lane = dataclasses.replace(
        LANES_BY_NAME["civic"],
        resolve=lambda: None,
        ensure=unpublished,
        default_dir=lambda: tmp_path / "civic",
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path / "civic"))
    assert outcome.ready is None
    assert "nothing published yet" in outcome.detail


def test_a_gated_lane_is_skipped_when_no_use_is_declared(tmp_path: Path) -> None:
    """Downloading is taking the data, so the terms are accepted here exactly as in `cache pull`."""
    lane = dataclasses.replace(
        LANES_BY_NAME["cpic"],
        resolve=lambda: None,
        ensure=lambda **_: pytest.fail("the gate did not run before the download"),
        default_dir=lambda: tmp_path / "cpic",
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path / "cpic"))
    assert outcome.ready is None and "skipped" in outcome.detail


def test_rebuild_caches_and_prepare_caches_are_the_cli_loops(tmp_path: Path) -> None:
    """Both commands call these, so a caller in Python gets the routing rather than re-deriving it.

    Walked over the registry: the pairing that matters is one outcome per lane, in registry order, so
    a caller can zip the result against `CACHE_LANES` without matching on names.
    """
    # The lane's own `ensure` and `resolve` are stubbed: run as declared, `prepare_caches` provisions
    # the developer's real base, and on 2026-11-04 it re-pulled six chromosomes of a shared cache from
    # the lane's new repo (RM372). The autouse `_fenced_hub` refuses that now; this test never needed it.
    pulled: list[str] = []
    lane = dataclasses.replace(
        LANES_BY_NAME["ensembl"],
        resolve=lambda: None,
        ensure=lambda **_: pulled.append("ensembl") or tmp_path,
        default_dir=lambda: tmp_path,
    )
    prepared = caches.prepare_caches([lane])
    assert [o.lane for o in prepared] == ["ensembl"]
    assert pulled == ["ensembl"]

    rebuilt = caches.rebuild_caches([LANES_BY_NAME["ensembl"]], out=tmp_path)
    assert [o.lane for o in rebuilt] == ["ensembl"]
    assert rebuilt[0].built is None, "ensembl is built by prepare-annotations, not here"


def test_a_builder_that_writes_nothing_is_a_failure_not_a_crash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`built is True` has to mean a snapshot exists, and this is where that is established.

    Without the check the move raises a raw `FileNotFoundError` naming a staging path the operator
    has never heard of — a generic rejection where a specific one is a fix.
    """
    monkeypatch.setattr(
        caches,
        "rebuild_lane",
        lambda lane, req: caches.RebuildOutcome(lane.name, True, "claimed success", req.out_dir),
    )
    lane = dataclasses.replace(
        LANES_BY_NAME["acmg"],
        resolve=lambda: None,
        default_dir=lambda: tmp_path / "acmg_sf",
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=tmp_path / "acmg_sf"))
    assert outcome.ready is False
    assert "wrote nothing" in outcome.detail


# ── the override variable (S89, RM184) ──────────────────────────────────────────────────────────


@pytest.fixture
def lane_payload(tmp_path: Path, ipd_files: Path) -> Path:
    """One directory satisfying every registered resolver's presence test."""
    probe = tmp_path / "probe"
    (probe / "data").mkdir(parents=True)
    for name in (
        "probe.parquet",
        "PGS000001_hmPOS_GRCh38.parquet",
        *locations.GTEX_EQTL_FILES,
        locations.HISTORY_MERGED,
        locations.HISTORY_UNSUPPORTED,
    ):
        (probe / "data" / name).touch()
    pl.DataFrame({"term": [1]}).write_parquet(
        probe / "data" / "PGS000001_hmPOS_GRCh38.parquet",
        metadata={"origin": "EBI", "scoring_digest": "probe"},
    )
    (probe / locations.SNAPSHOT_LICENSE_FILENAME).touch()
    (probe / locations.ACMG_SNAPSHOT_FILENAME).touch()
    ipd_imgt_hla_build.build_snapshot(probe, source=ipd_files / locations.IPD_ALLELE_FILES[0])
    (probe / locations.STRCHIVE_CATALOGUE_FILENAME).touch()
    return probe


def test_every_lane_names_the_variable_its_own_resolver_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lane_payload: Path
) -> None:
    """`env_var` is a claim about behaviour — *this variable steers this lane* — so it is pinned on
    behaviour, not on a string comparison: point the variable at a directory shaped to satisfy every
    resolver's presence test, and the lane must resolve there and nowhere else.

    The base is moved somewhere empty first, so a lane that ignored its own variable and fell through
    to `<base>/<subdir>` would answer `None` rather than pass by accident.
    """
    monkeypatch.setenv(locations.CACHE_BASE_VAR, str(tmp_path / "empty-base"))
    probe = lane_payload
    for lane in CACHE_LANES:
        monkeypatch.delenv(lane.env_var, raising=False)
    for lane in CACHE_LANES:
        assert lane.resolve(load_dotenv_file=False) is None, f"{lane.name}: found a cache with nothing set"
        monkeypatch.setenv(lane.env_var, str(probe))
        assert lane.resolve(load_dotenv_file=False) == probe, lane.name
        monkeypatch.delenv(lane.env_var)


def test_the_variables_the_module_reads_are_exactly_the_ones_the_lanes_claim() -> None:
    """Equality over a walked module (`@registry-completeness`): every `JUST_DNA_*` string constant
    in `locations` is a lane's `env_var`, the shared base, or the per-host answer store. Every lane's is a constant
    there under the `<LANE>_CACHE_VAR` name. A resolver reading a variable no lane names, or a lane
    naming one no resolver reads, fails here rather than drifting.
    """
    declared = {
        value
        for value in vars(locations).values()
        if isinstance(value, str) and value.startswith("JUST_DNA_")
    }
    claimed = {lane.env_var for lane in CACHE_LANES}
    assert declared == claimed | {locations.CACHE_BASE_VAR, locations.ANSWER_STORE_VAR}
    assert locations.ANSWER_STORE_VAR not in claimed
    assert len(claimed) == len(CACHE_LANES), "two lanes share a variable"
    for lane in CACHE_LANES:
        assert lane.env_var is getattr(locations, f"{lane.name.upper()}_CACHE_VAR"), lane.name


# ── a target that exists with no payload (the pre-cut audit, 2026-09-09) ────────────────────────


def test_a_payload_less_target_is_refused_before_a_build_is_spent_on_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`resolve()` answering `None` means the target holds no payload — not that it is absent.

    A directory that exists with no snapshot in it (a build that failed after its downloads, a
    payload deleted by hand beside its `release.json`) made `staging.replace(target)` raise
    `Directory not empty` out of the whole command, so every lane after it was never attempted and
    the ones that had provisioned were never printed. Provisioning never deletes, so it refuses —
    and before the build, not after it.
    """
    target = tmp_path / "acmg_sf"
    target.mkdir()
    (target / "release.json").write_text("{}", encoding="utf-8")  # a residue, no payload
    built: list[Path] = []
    monkeypatch.setattr(
        caches,
        "rebuild_lane",
        lambda lane, req: (
            built.append(req.out_dir) or caches.RebuildOutcome(lane.name, True, "x", req.out_dir)
        ),
    )
    lane = dataclasses.replace(
        LANES_BY_NAME["acmg"],
        resolve=lambda: None,
        default_dir=lambda: target,
    )
    outcome = caches.prepare_lane(lane, RebuildRequest(out_dir=target))
    assert outcome.ready is False
    assert "holds no acmg snapshot" in outcome.detail and "never deletes" in outcome.detail
    assert built == [], "no build was spent on a target the move could not replace"
    assert (target / "release.json").exists(), "and nothing was deleted"


def test_one_lane_crashing_does_not_sink_the_others_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The per-lane isolation `cache pull` has had all along, now on `prepare` too: a raise out of
    one lane is that lane's FAILED outcome, and the lanes after it still run and still print."""

    def boom(lane, request):
        if lane.name == "acmg":
            raise OSError(39, "Directory not empty")
        return caches.PrepareOutcome(lane.name, True, "present", "fine")

    monkeypatch.setattr(caches, "prepare_lane", boom)
    lanes = [LANES_BY_NAME["acmg"], LANES_BY_NAME["mane"]]
    outcomes = caches.prepare_caches(lanes)
    assert [(o.lane, o.ready) for o in outcomes] == [("acmg", False), ("mane", True)]
    assert "Directory not empty" in outcomes[0].detail


# ── S91 / RM204: the status projection, and the third state ─────────────────────────────────────


def test_lane_status_is_the_projection_cache_status_renders(no_ambient_caches: Path) -> None:
    """One entry per lane in registry order, and the CLI prints exactly those lines (S91).

    A consumer serving the same answer over HTTP had re-written the loop inside `cache status`, which
    is two projections of one registry — the shape RM176 exists to end. Walked, never counted."""
    statuses = lane_status()
    assert [status.lane for status in statuses] == CACHE_LANES
    assert {status.state for status in statuses} == {"absent"}
    assert {status.state for status in statuses} <= LANE_STATES
    assert all(status.path is None and status.release is None for status in statuses)
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    printed = [ln.split()[0] for ln in result.output.splitlines() if ln.strip()]
    assert printed == [lane.name for lane in CACHE_LANES]


def test_an_occupied_place_is_neither_present_nor_absent(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """The state `absent` used to hide: the place the lane looks is non-empty and holds no snapshot.

    That is exactly the target `prepare_lane` refuses to build over, so a status line reading `absent`
    sent an operator to run a pull that was going to decline. Asserted per lane, over the override
    each lane reads, because the fact is about *where the lane looks* rather than one directory."""
    for lane in CACHE_LANES:
        junk = tmp_path / lane.name
        junk.mkdir()
        (junk / "leftover.part").write_bytes(b"\x00")
        monkeypatch.setenv(lane.env_var, str(junk))
    statuses = lane_status()
    assert {status.state for status in statuses} == {"occupied"}
    assert [status.looked_in for status in statuses] == [tmp_path / lane.name for lane in CACHE_LANES]
    assert all(status.path is None for status in statuses)
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.output.splitlines() if ln.strip()]
    assert len(lines) == len(CACHE_LANES)
    assert all("occupied" in ln and "holds no" in ln and "absent" not in ln for ln in lines)


def test_a_present_lane_reports_its_release_or_that_the_release_is_unreadable(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """Present-and-unreadable is a provenance failure, not a data failure, and the field says which."""
    # Two lanes that read `dataset`; ClinVar reads a different key and is pinned by its own test.
    named, broken = [lane for lane in CACHE_LANES if lane.release_label is snapshot_release_label][:2]
    for lane, release_text in ((named, json.dumps({"dataset": "probe_2026-09-11"})), (broken, "{not json")):
        directory = tmp_path / lane.name
        (directory / "data").mkdir(parents=True)
        (directory / "data" / "probe.parquet").write_bytes(b"PAR1")
        (directory / locations.RELEASE_FILENAME).write_text(release_text, encoding="utf-8")
        monkeypatch.setenv(lane.env_var, str(directory))
    by_name = {status.lane.name: status for status in lane_status()}
    assert by_name[named.name].state == "present" and by_name[named.name].path == tmp_path / named.name
    assert (by_name[named.name].release, by_name[named.name].release_unreadable) == (
        "probe_2026-09-11",
        False,
    )
    assert by_name[broken.name].state == "present"
    assert (by_name[broken.name].release, by_name[broken.name].release_unreadable) == (None, True)
    result = CliRunner().invoke(app, ["cache", "status"])
    line = next(ln for ln in result.output.splitlines() if ln.strip().startswith(broken.name))
    assert "present" in line and "(unreadable release.json)" in line


# ── S154 / RM443: a host hands `lane_status` the paths it configured ──────────────────────────────


def _plant_snapshot(directory: Path, dataset: str) -> Path:
    """A parquet lane's snapshot as the resolvers judge one: a payload under `data/` and a release."""
    (directory / "data").mkdir(parents=True)
    (directory / "data" / "probe.parquet").write_bytes(b"PAR1" * 10)
    (directory / locations.RELEASE_FILENAME).write_text(json.dumps({"dataset": dataset}), encoding="utf-8")
    return directory


def _isolated_dotenv(tmp_path: Path, monkeypatch, lines: dict[str, str]) -> Path:
    """A `.env` in a fresh working directory, so `env_value` finds this one and no developer's.

    Guard against a regression to `load_env` (RM710). `load_dotenv` writes `os.environ` behind
    monkeypatch's back, so every name the file sets is first set and then deleted through
    monkeypatch. Its teardown then removes whatever the load wrote.
    """
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    (cwd / ".env").write_text("".join(f"{k}={v}\n" for k, v in lines.items()), encoding="utf-8")
    for name in lines:
        monkeypatch.setenv(name, "set-by-the-test")
        monkeypatch.delenv(name)
    monkeypatch.chdir(cwd)
    return cwd


def test_cache_lookups_read_only_the_nearest_file_without_exporting_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lane_payload: Path
) -> None:
    """A lane override and the base live outside the worktree. Neither may leak across calls."""
    base = tmp_path / "empty-base"
    lines = {lane.env_var: str(lane_payload) for lane in CACHE_LANES}
    lines[locations.CACHE_BASE_VAR] = str(base)
    lines["RM710_HOST_SETTING"] = "unrelated"
    worktree = _isolated_dotenv(tmp_path, monkeypatch, lines) / "worktree"
    worktree.mkdir()
    monkeypatch.chdir(worktree)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "empty-platform-cache"))

    for lane in CACHE_LANES:
        assert lane.default_dir() == base / lane.subdir
        assert not any(name in os.environ for name in lines), lane.name
        assert lane.resolve() == lane_payload, lane.name
        assert not any(name in os.environ for name in lines), lane.name
        assert lane.resolve(load_dotenv_file=False) is None, lane.name
        assert lane.default_dir(load_dotenv_file=False) != base / lane.subdir
        monkeypatch.setenv(lane.env_var, "")
        assert lane.resolve() is None, lane.name
        monkeypatch.delenv(lane.env_var)

    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "yes")
    for lane in CACHE_LANES:
        assert lane.default_dir() == lane.default_dir(load_dotenv_file=False)
        assert lane.resolve() is None, lane.name
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED")

    # A closer file shadows the old one even for a key the new file omits.
    (worktree / ".env").write_text(f"{locations.CACHE_BASE_VAR}={base}\n", encoding="utf-8")
    assert all(lane.resolve() is None for lane in CACHE_LANES)


def test_lane_status_without_locations_answers_as_it_did(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """RM443 adds a parameter; the call without it answers exactly as before, on a base holding all
    three states and one override that lives only in `.env`.

    Expected values come from the fixture's layout, never from a call: one lane present at its
    default directory, one occupied through its variable, one present through a variable only the
    `.env` names (the path a refactor that stops loading `.env` silently breaks), the rest absent
    where the fixture points them."""
    base = tmp_path / "base"
    monkeypatch.setenv(locations.CACHE_BASE_VAR, str(base))
    at_default, occupied, from_dotenv = (LANES_BY_NAME[name] for name in ("clinvar", "cpic", "mane"))
    monkeypatch.delenv(at_default.env_var)
    _plant_snapshot(base / at_default.subdir, "probe_default")
    junk = tmp_path / "junk"
    junk.mkdir()
    (junk / "leftover.part").write_bytes(b"\x00")
    monkeypatch.setenv(occupied.env_var, str(junk))
    dotenv_dir = _plant_snapshot(tmp_path / "from-dotenv", "probe_dotenv")
    _isolated_dotenv(tmp_path, monkeypatch, {from_dotenv.env_var: str(dotenv_dir)})

    expected = []
    for lane in CACHE_LANES:
        if lane is at_default:
            where = base / lane.subdir
            expected.append(
                LaneStatus(lane, "present", where, where, "probe_default", False, snapshot_bytes(where))
            )
        elif lane is occupied:
            expected.append(LaneStatus(lane, "occupied", junk))
        elif lane is from_dotenv:
            expected.append(
                LaneStatus(
                    lane, "present", dotenv_dir, dotenv_dir, "probe_dotenv", False, snapshot_bytes(dotenv_dir)
                )
            )
        else:
            expected.append(LaneStatus(lane, "absent", no_ambient_caches / lane.subdir))
    assert lane_status() == expected
    assert lane_status(None, None) == lane_status(locations={}) == expected
    assert os.getenv(from_dotenv.env_var) is None


def test_a_hand_built_lane_without_locations_is_read_as_before(tmp_path: Path, monkeypatch) -> None:
    """A caller's own `CacheLane` whose callables take no flag still reads through `lane_status` unnamed.

    Before RM443 the unnamed path called `resolve()` and `default_dir()` bare, and lanes built that way
    exist (the `prepare` tests here build several); passing either a keyword would raise `TypeError`."""
    junk = tmp_path / "hand-built"
    junk.mkdir()
    (junk / "leftover.part").write_bytes(b"\x00")
    monkeypatch.delenv("RM443_HAND_BUILT_CACHE", raising=False)
    lane = dataclasses.replace(
        LANES_BY_NAME["cpic"],
        name="hand_built",
        env_var="RM443_HAND_BUILT_CACHE",
        resolve=lambda: None,
        default_dir=lambda: junk,
    )
    assert lane_status([lane]) == [LaneStatus(lane, "occupied", junk)]


def test_a_lane_named_in_locations_is_resolved_from_that_path(
    tmp_path: Path, no_ambient_caches: Path
) -> None:
    """S154: a host that configures each lane's path itself asks about those paths, not the environment.

    Walked over the registry, so every lane's resolver is shown to take the path and the flag: each
    is handed a non-empty directory holding no snapshot and reads `occupied` *there*, while its
    variable points at a place that holds nothing."""
    given = {}
    for lane in CACHE_LANES:
        junk = tmp_path / "given" / lane.name
        junk.mkdir(parents=True)
        (junk / "leftover.part").write_bytes(b"\x00")
        given[lane.name] = junk
    statuses = lane_status(locations=given)
    assert [status.lane for status in statuses] == CACHE_LANES
    assert [(status.state, status.looked_in) for status in statuses] == [
        ("occupied", given[lane.name]) for lane in CACHE_LANES
    ]


def test_a_lane_named_in_locations_reports_its_snapshot_and_the_rest_keep_the_environment(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """One lane by path, one by its variable, the rest by the environment's nowhere."""
    by_path, by_variable = LANES_BY_NAME["clinvar"], LANES_BY_NAME["cpic"]
    configured = _plant_snapshot(tmp_path / "configured", "probe_configured")
    exported = _plant_snapshot(tmp_path / "exported", "probe_exported")
    monkeypatch.setenv(by_variable.env_var, str(exported))
    missing = tmp_path / "never-made"
    by_name = {s.lane.name: s for s in lane_status(locations={by_path.name: configured, "mane": missing})}
    assert by_name[by_path.name] == LaneStatus(
        by_path, "present", configured, configured, "probe_configured", False, snapshot_bytes(configured)
    )
    assert (by_name[by_variable.name].state, by_name[by_variable.name].path) == ("present", exported)
    assert by_name["mane"] == LaneStatus(LANES_BY_NAME["mane"], "absent", missing)
    rest = set(by_name) - {by_path.name, by_variable.name, "mane"}
    assert {(by_name[name].state, by_name[name].looked_in) for name in rest} == {
        ("absent", no_ambient_caches / by_name[name].lane.subdir) for name in rest
    }


@pytest.mark.parametrize("from_file", [False, True], ids=["exported", "in .env"])
@pytest.mark.parametrize("lane", CACHE_LANES, ids=lambda lane: lane.name)
def test_a_tilde_names_one_directory_to_the_status_and_the_resolver(
    lane: CacheLane, from_file: bool, tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """RM749: `cache status` expanded a lane variable's `~/` and every resolver read it literally."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(tmp_path)
    looked: list[Path] = []
    for variable, value, expected in (
        (lane.env_var, "~/lane", tmp_path / "home" / "lane"),
        (locations.CACHE_BASE_VAR, "~/base", tmp_path / "home" / "base" / lane.subdir),
    ):
        monkeypatch.delenv(lane.env_var, raising=False)
        monkeypatch.delenv(locations.CACHE_BASE_VAR, raising=False)
        (tmp_path / ".env").write_text(f"{variable}={value}\n" if from_file else "", encoding="utf-8")
        if not from_file:
            monkeypatch.setenv(variable, value)
        (status,) = lane_status([lane])
        place = locations._parquet_cache_place(None, lane.env_var, lane.default_dir())
        assert status.looked_in == place == expected
        looked.append(place)
    assert len(set(looked)) == 2


def test_a_lane_named_with_none_climbs_its_default_ladder(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """`None` is the lane's own ladder: its variable if the process exports one, else the default."""
    lane = LANES_BY_NAME["clinvar"]
    exported = _plant_snapshot(tmp_path / "exported", "probe_exported")
    monkeypatch.setenv(lane.env_var, str(exported))
    (status,) = lane_status([lane], locations={lane.name: None})
    assert (status.state, status.looked_in, status.path) == ("present", exported, exported)

    base = tmp_path / "base"
    monkeypatch.setenv(locations.CACHE_BASE_VAR, str(base))
    monkeypatch.delenv(lane.env_var)
    default = _plant_snapshot(base / lane.subdir, "probe_default")
    (status,) = lane_status([lane], locations={lane.name: None})
    assert (status.state, status.looked_in, status.path) == ("present", default, default)
    # An empty string, as a host's unset setting may arrive, is the ladder too: the resolver reads
    # `explicit or $env_var`, and `looked_in` names the directory it then searched, never `.`.
    assert lane_status([lane], locations={lane.name: ""}) == [status]


def test_a_status_call_naming_every_lane_writes_nothing_into_the_environment(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """The second effect S154 named: a bare resolve used to export the whole nearest `.env` (RM301's
    `load_env`). A host that names its lanes configures nothing through the environment, so the call
    must not write it, for a lane given a path or given `None` alike."""
    named_none = LANES_BY_NAME["cpic"]
    _isolated_dotenv(
        tmp_path,
        monkeypatch,
        {"RM443_SENTINEL": "from-the-dotenv", named_none.env_var: str(tmp_path / "from-dotenv")},
    )
    given: dict[str, Path | None] = {lane.name: tmp_path / "given" / lane.name for lane in CACHE_LANES}
    given[named_none.name] = None
    before = dict(os.environ)
    lane_status(locations=given)
    assert dict(os.environ) == before


@pytest.mark.parametrize("named_first", [True, False], ids=["named-first", "named-last"])
def test_a_lane_named_with_none_does_not_read_what_another_lanes_resolve_loaded(
    named_first: bool, tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """The order trap. An unnamed lane consults `.env` while a lane named with `None`
    reads only the process environment. Before RM710, walked one at a time, the named lane after an
    unnamed one would read a variable that lane's load had just exported, and before it would not:
    one lane's answer would depend on registry order. Each order runs in a fresh process state."""
    unnamed, named = LANES_BY_NAME["clinvar"], LANES_BY_NAME["cpic"]
    base = tmp_path / "base"
    monkeypatch.setenv(locations.CACHE_BASE_VAR, str(base))
    only_in_dotenv = _plant_snapshot(tmp_path / "only-in-dotenv", "probe_dotenv")
    _isolated_dotenv(tmp_path, monkeypatch, {named.env_var: str(only_in_dotenv)})
    lanes = [named, unnamed] if named_first else [unnamed, named]
    statuses = lane_status(lanes, locations={named.name: None})
    assert [s.lane for s in statuses] == lanes
    by_name = {s.lane.name: s for s in statuses}
    assert by_name[named.name] == LaneStatus(named, "absent", base / named.subdir)


def test_an_unknown_lane_in_locations_is_refused_before_any_lane_is_read(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    """A misspelt key would otherwise leave its lane on the environment reading, the report RM443
    exists to correct, with nothing to say so. Refused before the first resolve: no `.env` is loaded."""
    _isolated_dotenv(tmp_path, monkeypatch, {"RM443_SENTINEL": "from-the-dotenv"})
    before = dict(os.environ)
    with pytest.raises(ValueError) as refused:
        lane_status(locations={"clinvar": None, "clinvr": tmp_path, "acmg_sf": None})
    known = ", ".join(lane.name for lane in CACHE_LANES)
    assert str(refused.value) == (
        f"lane_status: `locations` names no known lane: ['acmg_sf', 'clinvr']. Known: {known}"
    )
    assert dict(os.environ) == before


@pytest.mark.parametrize(
    "url",
    [
        "hf://datasets/just-dna-seq/clinvar",
        "https://127.0.0.1/clinvar",
        Path("hf://datasets/just-dna-seq/clinvar"),
    ],
    ids=["hf", "https", "hf-collapsed-by-Path"],
)
def test_lane_status_refuses_a_url_and_names_the_holder(url: str | Path) -> None:
    lane = LANES_BY_NAME["clinvar"]
    with pytest.raises(ValueError) as refused:
        lane_status([lane], locations={lane.name: url})
    assert str(refused.value) == (
        "lane_status requires a local path for clinvar. Use the RemoteSnapshots holder for remote status."
    )


# ── S97 / RM229: a lane declares its size, a present one measures it, a derived one prices its parents


def test_every_lane_declares_its_order_of_magnitude() -> None:
    """An EQUALITY over the registry: no bulk lane leaves `approx_mb` unmeasured.

    `None` stays legal on the field — it is the honest answer for a lane nobody has measured, and a
    caller reports it as *size unknown* — but every bulk lane this registry ships has been measured, and a
    new bulk lane added without a number should fail here rather than read as unknown. A lane
    filled on demand holds a different subset on every machine, so only its measured size applies."""
    assert {lane.name for lane in CACHE_LANES if lane.approx_mb is None} == {
        lane.name for lane in CACHE_LANES if lane.on_demand
    }
    assert all(
        isinstance(lane.approx_mb, int) and lane.approx_mb >= 1 for lane in CACHE_LANES if not lane.on_demand
    )


@pytest.mark.ambient_caches(
    reason="measures each declared size against the snapshots this machine really holds"
)
def test_a_declared_size_is_within_an_order_of_magnitude_of_every_snapshot_this_box_holds() -> None:
    """The canary that keeps `approx_mb` from becoming the stale table it replaces (S97).

    Deliberately reads the ambient caches: a declared number is only as good as the last time
    somebody compared it with a real snapshot, and this makes every developer's suite run that
    comparison for every lane they hold. Skipped, not passed, on a box holding none."""
    present = [status for status in lane_status() if status.state == "present" and not status.lane.on_demand]
    if not present:
        pytest.skip("no snapshot on this machine to measure against")
    for status in present:
        declared = status.lane.approx_mb
        measured_mb = (status.size_bytes or 0) / 1e6
        assert declared is not None, status.lane.name
        assert measured_mb <= declared * 10, f"{status.lane.name}: {measured_mb:.1f} MB vs ~{declared}"
        if declared > 1:  # `1` means "at most a megabyte" and has no lower bound
            assert measured_mb >= declared / 10, f"{status.lane.name}: {measured_mb:.1f} MB vs ~{declared}"


def test_provisioning_closure_is_parents_first_in_registry_order() -> None:
    """A derived lane's price is its parents' (S97): the closure is what a blank box has to hold."""
    order = [lane.name for lane in CACHE_LANES]
    for lane in CACHE_LANES:
        closure = provisioning_closure(lane)
        names = [member.name for member in closure]
        assert names[-1] == lane.name, lane.name
        assert names == sorted(names, key=order.index), lane.name
        assert len(set(names)) == len(names), lane.name
        # Closed under `parents`: nothing in the closure needs a lane outside it.
        assert {parent for member in closure for parent in member.parents} <= set(names), lane.name
        if not lane.parents:
            assert closure == [lane], lane.name
    derived = [lane for lane in CACHE_LANES if lane.parents]
    assert [lane.name for lane in derived] == ["ensembl_rsid_index", "mitomap_miss"]
    assert [m.name for m in provisioning_closure(LANES_BY_NAME["ensembl_rsid_index"])] == [
        "ensembl",
        "ensembl_rsid_index",
    ]
    assert [m.name for m in provisioning_closure(LANES_BY_NAME["mitomap_miss"])] == [
        "clinvar",
        "mitomap",
        "mitomap_miss",
    ]


def test_a_present_lane_reports_its_size_and_an_absent_one_reports_none(
    tmp_path: Path, monkeypatch, no_ambient_caches: Path
) -> None:
    lane = next(member for member in CACHE_LANES if member.release_label is snapshot_release_label)
    directory = tmp_path / lane.name
    (directory / "data").mkdir(parents=True)
    (directory / "data" / "a.parquet").write_bytes(b"PAR1" * 100)
    (directory / "data" / "b.parquet").write_bytes(b"PAR1" * 50)
    (directory / locations.RELEASE_FILENAME).write_text(json.dumps({"dataset": "probe"}), encoding="utf-8")
    monkeypatch.setenv(lane.env_var, str(directory))
    by_name = {status.lane.name: status for status in lane_status()}
    expected = sum(f.stat().st_size for f in directory.rglob("*") if f.is_file())
    assert by_name[lane.name].size_bytes == expected == snapshot_bytes(directory)
    assert {status.size_bytes for name, status in by_name.items() if name != lane.name} == {None}
    result = CliRunner().invoke(app, ["cache", "status"])
    line = next(ln for ln in result.output.splitlines() if ln.strip().startswith(lane.name))
    assert line.rstrip().endswith("MB") and "present" in line


def test_an_absent_lanes_line_names_every_route_that_can_provision_it(no_ambient_caches: Path) -> None:
    """RM395 D3: `cache status` cannot see offline whether a lane's repo has anything published.

    It printed "provision with `cache pull`" for `clinvar_gkm`, whose repo is empty, so the guide's
    next command answered "not published yet". A lane with a pull route and a builder names both;
    one with a single route names that one. Walked over the registry, per lane.
    """
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    lines = {ln.split()[0]: ln for ln in result.output.splitlines() if ln.strip()}
    for lane in CACHE_LANES:
        line = lines[lane.name]
        assert ("`cache pull`" in line) is (lane.ensure is not None), line
        if lane.build_command is not None:
            assert f"`{lane.build_command}`" in line, line


def test_on_demand_lane_documentation() -> None:
    root = Path(__file__).resolve().parents[2]
    template = (root / ".env.template").read_text().splitlines()
    reference = (root / "docs" / "ENRICHER.md").read_text()
    lane = LANES_BY_NAME["pgs"]
    assert f"# {lane.env_var}=" in template
    assert any(lane.env_var in line and "❓" in line for line in reference.splitlines())
    assert lane.on_demand and "enrich" in (lane.no_builder_reason or "")
