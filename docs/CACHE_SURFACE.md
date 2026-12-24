# The cache surface — what a lane is, and how to add one without shipping a hole

**Read this before adding a lane, and again before calling one done.** It exists because a lane was
marked shipped with a `publish_repo` no command could reach (RM202): every field was set correctly,
every test passed, and nothing an operator could type would publish it. The checklist at the end is
the thing that would have caught it.

`CACHE_LANES` in `caches.py` is the registry (count it from the registry, never from this sentence) and it is the single source for
`cache status`, `cache verify`, `cache pull`, `cache prepare`, `cache rebuild` and the publisher. It replaced a
hand-kept list that had drifted three lanes behind reality (RM176), so the standing rule is
`@registry-completeness`: **assert an equality over a walked set, never a count and never a list
beside the thing it lists.**

The live answer store stays outside `CACHE_LANES` because it accumulates per-subject answers on one
host and has no snapshot to acquire, build or publish.

## The three stages, and why a lane may lack one

A lane has an **acquire** stage, a **build** stage and a **publish** stage. Any of them may be
absent, and **an absent stage must state its reason in a field** — never in a comment, because
`cache status` interpolates the reason at the moment an operator asks.

| stage | present when | absent reason lives in |
| --- | --- | --- |
| acquire (pull) | `ensure` is set, including a per-host fetch directly from the source | `unpublished` |
| build (builder module) | `<name>_build.py` exists | `no_builder_reason` |
| build (unattended) | `rebuild` is set | `unbuilt` |
| publish | `publish_repo` is set | `unpublished` |

`test_an_absent_stage_states_its_reason_and_a_present_one_does_not` asserts both biconditionals in
**both** directions. The second direction is the one people forget: a lane that gains a publish
command and keeps its excuse goes on telling operators to build their own, which is worse than never
having said it.

An **on-demand lane** holds independent files. For `pgs`, `enrich` fills the lane one
bound score and build at a time. The lane has no bulk builder, pull or publication.
`CacheLane.mirror_repo` names its upstream fallback mirror. The lane has no entry in
`SNAPSHOT_REPO_IDS`, so `published_release` raises `ValueError` before any Hub access.
A staged rename installs each score with its origin, known release, licence information and scoring
digest. A lane-wide `release.json` would attribute one score's release to every other
score. Status checks the individual footers and measures bytes on disk. The reader
checks the requested score's digest. There is no bulk pull record for `cache verify`.

## Every field, and what breaks if it is wrong

| field | required | what it is, and the failure it prevents |
| --- | --- | --- |
| `name` | ✅ | the lane's identity. Must match `<name>_build.py`, `resolve_<name>_reference`, `default_<name>_cache_dir` and `<NAME>_SUBDIR` — all four walked |
| `subdir` | ✅ | `<base>/<subdir>`. Distinct across lanes, or two lanes overwrite each other in one base |
| `serves` | ✅ | what an operator gets. Rendered by `cache status` |
| `build_command` | ✅ | the command as typed. **Not derivable from `name`** — there is no `drug_labels build` and no `constraint build`, and `cache status` once printed both |
| `resolve` | ✅ | identity-checked against `locations.resolve_<name>_reference`. Two lanes sharing one resolver would report a snapshot present under both names |
| `occupied_reason` | — | explains why the payload at an occupied path failed verification. IPD checks the two list digests and the licence digest (`test_cache_reports_corrupt_payload`). |
| `default_dir` | ✅ | where `prepare` **writes**. `resolve` cannot answer this — it returns `None` for an absent cache, which is exactly the case provisioning is for |
| `env_var` | ✅ | the override. The last lane attribute that was a string literal inside its resolver (RM184) |
| `no_builder_reason` | — | Required exactly when this tier lacks the builder module, including a build outside this tier or a pass that fills files on demand. |
| `mirror_repo` | — | Hub repository for individual fallback files. Only `pgs` sets it. |
| `on_demand` | — | The pass acquires individual files as needed. The total size depends on the bindings. |
| `rebuild` | ✅ | the unattended adapter, or `None` with `unbuilt` stated |
| `ensure` | ✅ | the pull, or `None` with `unpublished` stated. `cache pull` and `cache prepare` always call it; whether the lane's own pass calls it too is the pass's decision, stated where the pass is documented. `gwas_catalog`'s does not (RM607): `gwas` reads the lane only under `--offline`, where nothing may be fetched, and asks the live Catalog otherwise (PROPOSAL_0_14_PT2 § 8) |
| `publish_repo` | ✅ | the HF dataset, or `None` |
| `terms` | ✅ | the `SourceTerms`, or `None`. Drives the `declared_use` gate, and nothing else. `None` means this field gates nothing (a lane may still gate inside its `ensure`, as `ensembl`'s groups do), never that no terms apply (MITOMAP is CC BY 3.0 and `None` here). Read the licence through `licence_sources` (S219, RM583) |
| `licence_sources` | ✅ | tuple of keys into `licensing.TERMS_BY_SOURCE`. Read every key (`mitomap_miss` names both parents), including notices with no named licence (`mane`). For Ensembl groups, `snapshot_group_terms` refines the core terms |
| `no_licence_sources_reason` | — | required exactly when the tuple is empty. The ACMG workbook states no licence, so `acmg` explains the gap here |
| `publish_command` | — | needed **only** when the lane has a `publish_repo` and no `rebuild` (RM202) |
| `unpublished` / `unbuilt` | — | stated iff the stage is absent |
| `release_label` | — | override only if `release.json`'s `dataset` is not the label. **No lane overrides it** since RM303: write `dataset` through `SnapshotRelease` instead |
| `per_host` | — | A direct curator fetch. The lane has an `ensure` and a reason in `unpublished`. It has no Hub repository (`test_pull_from_curators_once_per_host`). |
| `named_only` | — | the reason a lane is built **only when named** (`cache rebuild --only <lane>`): `cache prepare` never builds it and a bare `cache rebuild` reports it *not run*. Such a lane has a `rebuild`, no `ensure`, and that `--only` as its `build_command` (`test_ensembl_rsid_index.py::test_a_lane_built_only_when_named_is_rebuild_only_and_states_why`) |
| `ensure_takes_declared_use` | — | `True` when the lane's `ensure` takes `declared_use=`, which `cache prepare` and `cache pull` then pass it (Ensembl group terms and the per-host IPD fetch). Never a name compare in a provisioner (`test_cache_lanes.py::test_a_lane_whose_ensure_takes_the_declared_use_says_so_in_a_field`) |
| `stale_reason` | — | for a derived lane, why its snapshot no longer matches its parents (`None` when it does or cannot be compared): `cache status` then says `stale` and `cache prepare` leaves it unready, never `present` (0.9; every lane with `parents` states one: `ensembl_rsid_index`, the reader's own verdict, and `mitomap_miss`, `stale_parents`; `test_ensembl_rsid_index.py::test_lane_status_calls_a_stale_index_stale_as_the_reader_refuses_it`, `test_mitomap_miss.py::test_every_derived_lane_says_when_its_parents_moved`) |
| `parents` | — | for a derived lane; an absent parent is *could not run*, never an empty result. Also a **cost** fact: `provisioning_closure` prices the lane by its parents |
| `approx_mb` | bulk | the provisioned size as an order of magnitude in whole MB, rounded up (`1` = at most a megabyte). Measured, never guessed; a test re-measures it against every bulk snapshot the box holds (RM229). On-demand lanes leave this unset and report measured bytes when present |
| `payload_filename` | — | the one file at the snapshot's root when the payload is not parquet under `data/` (`strchive`, `acmg`). Must agree with what the lane's resolver finds by name (`test_the_field_names_the_root_file_the_lanes_own_resolver_finds`); the publisher reads it, and no code tells a lane apart by its `name` (RM455) |

## The two routes to publishing, and the trap between them

`cache rebuild --publish` walks lanes **that have a `rebuild` adapter**. That is every publishable lane
but one (count them from `CACHE_LANES`), so it reads like the universal route and is not.

**A lane can be publishable without being rebuildable.** `alphagenome_avi` is: its source is 88.5 GB
behind a sign-in whose eligibility clause bars classes of holder, so there is nothing for an
unattended rebuild to fetch — but the *re-encoded* snapshot is publishable. Such a lane needs its own
`publish_command`, and `test_every_publishable_lane_can_actually_be_published` asserts exactly one of
the two routes exists and that a named command answers `--help` in the real Typer tree.

**Publishing sends the description last.** The payload is one commit and `release.json` a second
(RM199), because a description that arrives before its bytes describes a snapshot nobody has. That
is the whole of what this tier adds: a single `upload_folder` carries the payload at any size, since
`huggingface_hub` 1.x made it multi-commit and deprecated `upload_large_folder`. A declared layout
retirement rides the payload call as `delete_patterns`, so RM186's arrival-and-departure stays one
operation. **A large upload is several commits either way**, which is upstream's business rather than
this tier's — the one-commit guarantee holds for payloads that fit in one and is the Hub's to keep
for those that do not.

**And the description describes the bytes that were sent (RM386).** The publish hashes every planned
file once, checks the tree the hub holds at the payload commit against those hashes, and only then
sends `release.json` — the bytes it read with the rest, never read again — pinned on the payload
commit, which is itself pinned on the revision the publish read. A rebuild while the hub reads the
directory withholds the description (`PlanChangedError`); a concurrent commit refuses the write
(`RemoteMovedError`).

**A root-level file must be in the registry or it is silently dropped.** `SNAPSHOT_ROOT_FILENAMES`
carries them in publish order. This has bitten twice: a share-alike snapshot published without the
`LICENSE.txt` it exists to carry, and `avi_knots.parquet`, without which a puller holds scores nobody
can rank.

---

## Checklist: adding a lane

The tests below check each part of the lane. The last two steps also exercise the installed CLI.

**Naming and resolution**
- [ ] `<name>_build.py` exists, named for the lane, not for the source, or `no_builder_reason` explains its absence
      (`test_every_builder_module_has_a_lane_…` — rename the module rather than excepting it)
- [ ] `locations.<NAME>_SUBDIR`, `<NAME>_CACHE_VAR`, `resolve_<name>_reference`,
      `default_<name>_cache_dir` all exist and are wired into the lane
      (`test_every_lane_resolves_through_the_locations_family`,
      `…pairs_its_resolver_with_the_matching_default_directory`)
- [ ] a failed directory or payload inspection withholds the verdict and reports the path and
      operating-system error. Status and prepare exercise every registered resolver
      (`test_status_and_prepare_withhold_uninspected_lane`), and pull exercises each acquire route
      (`test_pull_reports_uninspected_default`).
- [ ] the subdir and the env var are distinct from every other lane's
      (`test_every_lane_names_a_distinct_cache_subdirectory`,
      `test_the_variables_the_module_reads_are_exactly_the_ones_the_lanes_claim`)
- [ ] a line in `.env.template` for the override (IPD: `test_the_lane_is_documented_with_its_override`)

**Commands**
- [ ] `build_command` is a command the CLI actually answers
      (`test_every_build_command_the_registry_names_is_one_the_cli_answers_to`)
- [ ] the builder's `--out` default is `repro_out("<lane>")` and **never a literal**
      (`test_every_out_default_is_derived_rather_than_written_as_a_literal`)

**Stages and their reasons**
- [ ] every absent stage states its reason in `unbuilt` / `unpublished`, and no present stage states
      one (`test_an_absent_stage_states_its_reason_and_a_present_one_does_not`)
- [ ] if the lane has a `publish_repo`: it is reachable by a `rebuild` adapter **or** a
      `publish_command`, exactly one (`test_every_publishable_lane_can_actually_be_published`)
- [ ] **For a publishable lane, run the publish command's `--dry-run` and read the file list.** A field being set is not a
      capability — that is the whole of RM202. `test_a_dry_run_rebuild_of_every_lane_changes_nothing`
      covers the rebuild rehearsal. For IPD, the dry run reports the reason publication is absent.
- [ ] if the lane has a Hub-backed `ensure`: its HF repository is an entry of `locations.SNAPSHOT_REPO_IDS`, the one
      place a repo id is written, and its prefix, `DEFAULT_*_REPO_ID` alias and `publish_repo` read that
      entry (`test_snapshot_repo_ids.py::test_the_map_holds_every_pulled_lane`,
      `…::test_no_repository_is_spelled_outside_its_definition`, RM384). For a per-host lane,
      `test_pull_from_curators_once_per_host` asserts all fetches target the tagged curator repository.

**Data and terms**
- [ ] any root-level file the snapshot needs is in `SNAPSHOT_ROOT_FILENAMES` (in `just_dna_format.snapshot`
      since 0.8), with `release.json` last (`test_a_publish_carries_the_knot_table_and_not_only_the_scores`)
- [ ] the builder opens its write with `snapshot = begin_snapshot_write(out_dir)` immediately before the
      first byte of the live payload moves, and describes it last with
      `snapshot.commit(SnapshotRelease(dataset=…, …))`, never `write_release` or a hand-built dict; it
      names its release in `dataset`
      (`test_release_json_through_the_model.py::test_every_builder_opens_a_write_and_none_writes_the_record_itself`,
      and a run of it in `test_a_build_withdraws_its_description_first.py::_RUNS`, RM369)
- [ ] any `release.json` key a reader acts on is a typed `SnapshotRelease` field
      (`test_release_json_through_the_model.py::test_no_reader_acts_on_an_untyped_release_key`, RM369)
- [ ] name the lane's `licence_sources` or give a nonblank `no_licence_sources_reason`
      (`test_every_lane_names_registered_licence_sources_or_explains_their_absence`). Check the keys
      against producer declarations (`test_licence_sources_match_the_producers_release_lanes`) and
      any `SnapshotRelease.license` the builder writes in its fixture test.
- [ ] when the lane gates declared use, `terms` is a `SourceTerms` whose permission axes are each either **documented** or recorded as
      a **reading**, and the difference is written down somewhere — `sources.csv` shows only booleans
      (`test_the_three_permission_axes_each_rest_on_a_different_kind_of_ground`, IPD: `test_enrich_outcomes_and_attribution`)
- [ ] `release.json` records the source digest and the label a currency check will compare
      (IPD: `test_operator_build_status_and_terms` and `test_both_headers_must_agree_with_the_pin`)
- [ ] **if a drafting provider reads this lane**: it is in `drafting.DRAFT_PROVIDERS`, and its
      licence row and stale-label withdrawal go through `record_draft_provenance` rather than being
      written by hand — `clinpgx_draft` and `pgx_draft` each recorded a `dataset` and never withdrew a
      stale one for two releases, so a module widened from a newer snapshot kept a licence row naming
      the older release (`test_drafting_scaffold.py::test_no_drafter_writes_its_licence_row_directly`)
- [ ] the lane appears in ENRICHER.md's cache table with its legend marks (IPD: `test_the_lane_is_documented_with_its_override`)

**Before calling it shipped**
- [ ] `just-dna-enricher cache status` shows the lane, and shows it **present** against a real
      snapshot — not just listed (IPD: `test_operator_build_status_and_terms`). For IPD, damage a built
      snapshot and check that status, pull and prepare identify the failed file
      (`test_cache_reports_corrupt_payload`)
- [ ] every command you added has been **run**, not only unit-tested. RM202's tests all passed
      against a lane no operator could publish, because they asserted the registry rather than
      invoking the CLI. IPD exercises the entry points in `test_builder_command_accepts_a_pin_and_rejects_latest`,
      `test_operator_build_status_and_terms` and `test_pull_from_curators_once_per_host`.
