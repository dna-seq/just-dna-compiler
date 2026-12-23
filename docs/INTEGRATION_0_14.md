# Integrating 0.14 — what changed against the 0.13 surfaces

**Draft.** Opened with the `0.14` branch (2026-12-23), which was cut from `0.13` before 0.13's own cut and takes 0.13
in as it moves (DECISIONS D28). It grows as each item merges, and is complete when the last planned item merges,
before the first review round (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). It is written in the shape of
[INTEGRATION_0_13.md](INTEGRATION_0_13.md), for the consumers named there.

**What 0.14 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_13.md](ROADMAP_0_13.md) under its own heading, with the build plan in
[PROPOSAL_0_14.md](proposals/PROPOSAL_0_14.md) § 10. Everything 0.13 changed is in
[INTEGRATION_0_13.md](INTEGRATION_0_13.md) and is not repeated here.

## 1. The surface delta

### Old-reader breaks

Every new closed member of `just-dna-format` against 0.13.0. Until 0.13.0 is tagged no test can measure this
table, so each item that adds a member adds its row here as it merges; `schema/tests/test_old_reader_breaks.py`
moves to this note and to the `v0.13.0` tag once 0.13 is cut.

| Closed vocabulary and field binding | New member |
| --- | --- |

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `download.VERIFY_CAUSES` | `another_release` | new set |
| `download.VERIFY_CAUSES` | `cache_unreadable` | new set |
| `download.VERIFY_CAUSES` | `file_digest_malformed` | new set |
| `download.VERIFY_CAUSES` | `file_digest_missing` | new set |
| `download.VERIFY_CAUSES` | `file_unreadable` | new set |
| `download.VERIFY_CAUSES` | `group_files_unattested` | new set |
| `download.VERIFY_CAUSES` | `group_record_unreadable` | new set |
| `download.VERIFY_CAUSES` | `hub_release_missing` | new set |
| `download.VERIFY_CAUSES` | `hub_unavailable` | new set |
| `download.VERIFY_CAUSES` | `local_release_unattested` | new set |
| `download.VERIFY_CAUSES` | `manifest_core_missing` | new set |
| `download.VERIFY_CAUSES` | `no_pull_record` | new set |
| `download.VERIFY_CAUSES` | `not_regular_file` | new set |
| `download.VERIFY_CAUSES` | `outside_cache` | new set |
| `download.VERIFY_CAUSES` | `pull_files_unknown` | new set |
| `download.VERIFY_CAUSES` | `pull_release_unattested` | new set |
| `download.VERIFY_CAUSES` | `release_digest_malformed` | new set |
| `download.VERIFY_CAUSES` | `release_digest_missing` | new set |
| `download.VERIFY_CAUSES` | `release_label_missing` | new set |
| `download.VERIFY_CAUSES` | `release_rewritten` | new set |

### New public names and fields

| Name | Package | What it answers |
| --- | --- | --- |
| `download.published_release(lane)` (RM628) | enricher | The Hub's label, or `None` if unstated. A failed query raises `OSError`. |
| `download.VERIFY_CAUSES` | enricher | The closed set of causes listed above. |
| `CacheFileVerification.cause` | enricher | Why `verify_lane` answered `cannot_say`, otherwise `None`. |
| `CacheFileVerification.published` | enricher | The pinned Hub label for `another_release` and `release_rewritten`, otherwise `None`. |

### Corrected derivations

A re-derive or a re-run writes another value where 0.13 wrote one we no longer stand behind (Principle 3).
