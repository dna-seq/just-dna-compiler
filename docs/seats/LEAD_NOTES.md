# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-16 21:59 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **`/data` is failing (october-mx D22) and is reformatted on or after Fri 2026-12-18**, this clone and every worktree on it. It is also slow: one type gate took
  about 45 min on 2026-12-16. Run one acceptance at a time. Copies on the system disk, `~/.local/state/just-dna-compiler/lead-safety-2026-12-16/`: the 0.12.0 dists
  (checked), patches of 013-rm539 and 013-rm541, the briefs. Commit and push a build once it is reviewed.
  `~/moves/run-846.sh` uses the copy only when the first set is not whole, and stops when two whole sets differ: **after a re-cut, replace the copy too.**
- **An odd red in an acceptance: check the environment first.** On 2026-12-16, 22:38 to 22:42 CET, the uv cache's shared `typing_extensions.py` was cut to half by something
  outside our builds, and RM563's and RM536's first acceptances failed on it. It is whole again (sysadmin told, 650885952). The checker is
  `~/.local/state/agent-seat-blueprints/liaison/tools/venv_record_check.py VENV`.
- **0.12.0 waits on the maintainer's publish: [desk #846](https://github.com/fogbank-isles/desk/issues/846)** (filed 2026-12-16, `**Your move:**`
  posted). Merged into `main` at **f98c7a87**, CI green there. The script is `~/moves/run-846.sh` (rehearsed), its log `~/moves/846.txt`;
  the dists and `SHA256SUMS` are in `.worktrees/012-cut/data/interim/dist-0.12.0/`, so `012-cut` stays locked. **Until the index shows
  0.12.0, no package source lands on `main`** (a landed patch forces a re-cut; correspondence told, 650600177).
- **After the publish** (RELEASE_CYCLE step 10, unasked): the tag `v0.12.0` on **f98c7a87**, never a later head; the GitHub release
  (`cut-release.py notes 0.12.0`); the docs refresh; the announcement; then unlock `012-cut`, `rm542`, `rm542-e1` (`rm542` holds the private
  overlay's clone).
- **RM344, a patch, built, reviewed and accepted** (10460 passed, 2026-12-16): 44fe39d0 on `build/rm344`, pushed, worktree locked. Land it
  on `main` **after** the publish with `.claude/land-build.sh` (a re-run: the commit exists, so the message file becomes the merge's). It
  frees `uv.lock` to take duckdb 2 (docs/UPSTREAM_DUCKDB.md): tell correspondence then.
- **0.13 is open** (the pm's yes, 650677700, 2026-12-16): branch `0.13` off f98c7a87, pushed at 9678b3a6, worktree `.worktrees/013`, locked. Nothing of it
  goes to `main`. **The pm's order:** RM556, RM559, RM560, RM562, RM563; then RM536 and RM539; then RM541 and the 0.11/0.12 known issues; RM544 last,
  after the patches are merged in; RM545 part 1 after its part 2 is in the branch. The minor halves of RM560, RM561 and RM562 wait for `main`'s text
  halves (`patches-after-0.12`) to be merged in. Accepted patches go before all of it at the publish.
  - **Merged into `0.13`** (b598c713, pushed, 2026-12-16): RM556 and RM559 repair 2, each 10458 passed on its own branch. CI runs only on `main` by itself:
    after a merge, `gh workflow run ci.yml --ref 0.13` (first run 49891049635, green).
  - **Acceptance queue, running detached since 21:46** (it survives a `/clear`): `data/interim/lead/accept-queue.sh 013-rm563 013-rm536 013-rm539`, log beside it, each result in the
    worktree's `data/interim/accept.out`. It ends with `compare-builds.py` for RM536 (`data/interim/compare.out`). Green → merge into `0.13`, push, CI by hand.
  - **RM563** ae8c38a8 and **RM536** 382fcf38: reviewed, committed, pushed on `build/013-*`, read against the Constitution. RM536 corrects a derivation, so the cut owes it a `DERIVATION_RECORDS` entry (P3).
  - **RM539** e0921cb2 on `build/013-rm539`: reviewed whole, committed, pushed; its touched suites pass, the full acceptance is the queue's. Residuals reproduced on the real path, **not yet filed** (`.claude/file-item.py`, then
    write each number into RM539's Residuals and the two strict expected failures' reason): (a) reverse drops a placement filed only under a study's lead rsID, or under a key spelled `RS…`; (b) with such a placement `study_variant_orphan`
    calls a matching study an orphan, and the weights row loses the study's `effect_unit` (a wrong derived value, not wording); (c) `RS…` as a resolution key: the variant stays unplaced ("not in the resolution table"), against D5;
    (d) two copies of `resolution.csv` also print "No resolution.csv … injected" beside the collision error. Look for an existing item first.
  - **RM541** (`build/013-rm541`), on Codex, in its last checks at 21:46: `/tmp/claude-1000/-data-sources-just-dna-compiler/e939c16b-5884-48de-943b-5c4334d16293/scratchpad/rm541-out/`. Unreviewed.
  - **Two briefs to rewrite, then start** (`data/interim/lead/briefs/`). The pm answered both, 2026-12-16, in ROADMAP's RM507 and RM512 entries; asked to commit them (650888525). Once they are on `main`, merge `main`'s docs into
    `0.13` before `prepare`, or the builders read the old entries.
    - `rm511-512-item.md`: outside `variants.csv` it warns (`rsid_ambiguous`) in both modes and `strict` still compiles; the sentence names the table and the 1.0 refusal. Items 4 and 8, the tests and the INTEGRATION "starts to refuse" bullet change.
    - `rm507-531-item.md`: a field on the manifest's `compilation`, no parquet column, no digest moves (checked: `Compilation` ignores unknown keys). It maps each `not_found` rsID to its history release, null for a snapshot miss, so
      item 4 is in scope; add the manifest model and `REVERSE_MANIFEST_RECONSTRUCTED` to its files; sorted keys; tests compare the field and the sentences, never digests.
    - RM402 closes as superseded by RM401 (the pm): this seat moves the records, after the pm's commit.
    - Start at most two Codex builds at once: `codex-build.sh prepare NAME 0.13`, `brief WT ITEM RELEASE=0.13.0 BRANCH=0.13 CLASS=minor ROADMAP=docs/ROADMAP.md DATE=… PARALLEL=2`, `run`.
  - **Then, grouped by the files they share:** RM513 (after RM536, same function); RM521 + RM522 + RM575 (ClinVar; RM575's entry is on `main` only, so merge `main`'s docs into `0.13`
    first); RM523 + RM527; RM528 + RM529; RM506; RM558's field; RM557; **RM509 last**: about 35 call sites of `LaneResolver.__call__`, in the files the others edit.
  - After `v0.12.0` is tagged: in `schema/tests/test_first_seen.py` set `_UNCUT` to 0.13.0 and list 0.12.0 as a release; in `test_old_reader_breaks.py`
    delete `_COMMIT`.
- **CI on `main` was red at 77d3ceb8** for the same stalled timing test. Its fix, two files of `build/rm312-321`, is on `main` since c156abe7; no package source.
- **RM571, a patch, built, reviewed, 10521 passed** (2026-12-16): 68618185 on `build/rm571`, over `build/rm545p2`, pushed, worktree locked; accepted, every gate green.
  Its ROADMAP entry is on `main` only: paste `data/interim/lead/rm571-built.md` (main clone, git-ignored) under it at the landing.
- **RM570, a patch, built, reviewed and accepted** (10485 passed, 2026-12-16): 99566db3 on `build/rm570`, pushed, worktree locked. Lands after
  the publish. On the real snapshots, a sliding indel asked at a spelling the source does not file went from 107 to 4102 of 5587 in PubMind
  and from 0 to 19 of 19 in CIViC. Owed after the landing: the `civic` snapshot rebuilt and published (the pm's sign-off), and the
  `DERIVATION_RECORDS` entry at the cut.
- **RM312 and RM321, two small patches, built, reviewed and accepted** (10452 passed, 2026-12-16): `build/rm312-321`, pushed, worktree locked.
  With them, a tests-only commit: the query-shape timing test takes its best of three, after one stall turned CI red on `main` at 7b2e48f5
  (run 49741200221, docs only; not a regression). Lands after the publish like RM344.
- **RM545 part 2, a patch, built, reviewed and accepted** (10480 passed, 2026-12-16): b7c4094b on `build/rm545p2`, pushed, worktree locked.
  Lands after RM570. Its residual was RM571, built.
  For the next brief on a `doi` or `gene` comparison: name `schema/tests/test_one_normalizer_per_kind.py`, which the build did not run.
- **RM569 is correspondence's, built and green on `build/rm569`** (2b3f1df7, 2026-12-16). Order agreed: this seat's four landings, then
  `patches-after-0.12`, then RM569, which correspondence replays. The cut owes a `DERIVATION_RECORDS` entry for it. RM573 makes a module enriched before RM572 with an LD proxy warn, so a warning sweep may move there.
- **The beads pilot for step 10 is landed and pushed** (`.claude/molecules/`): first run on the first patch, not 0.12.0. The store is in
  `~/.local/state/just-dna-compiler/release-runs`; a dry run pours 13 steps. Send agents-kit/builder one line when `.claude/publish.sh` exists.
- **The landing order after the publish, now nine branches:** `rm344`, `rm312-321`, `rm570`, `rm545p2`, `rm571` (this seat's), then correspondence's
  `patches-after-0.12`, `rm569`, `rm572`, `rm573`, `rm576`, each stacked on the one before; RM576's whole suite is green over all of
  them (10543). Each of this seat's with `.claude/land-build.sh` (a re-run, the commits exist); the touched suites after each merge, one full suite before the push.
- **october shuts down Fri 2026-12-18 at 08:20 CET** (power cuts), back after 15:00 at the earliest: everything committed and pushed, no long job, by 08:15.
- **First patch after 0.12**: correspondence's `patches-after-0.12` (RM560, RM561, RM562 text halves); RM569 (theirs); this seat's RM545 part 2,
  RM344, RM549 (on `main`, docs), RM570, RM312, RM321. This seat publishes it (D3).

## Retro items

- **#787, the D3 publish script** (`.claude/publish.sh VERSION`): goes ahead 2026-12-17 05:01 UTC unless refused; then `unattended`, 1 h, before the
  first D3 publish. `~/moves/run-846.sh` is the model.
- Done 2026-12-16 (#831, #845, #705): `.claude/file-item.py` (files an `RMn` whole), `codex-build.sh accept` detached with `accept-wait` and `probe`,
  `.claude/compare-builds.py` (what a change moves in every example's manifest and parquets).
- Waiting on the person's yes, nothing to build: #489 (shorter merge reports), #629 (one line on a quiet wake). #711 is theirs.
- **Habits:** a push only behind `&&` after its test, and never while CI runs on a commit that must be judged (a newer push cancels it); a new
  reference example means the whole compiler suite before its commit; the sweep when a large item lands; a question another seat owns is
  answered with whose it is; one report per milestone; before a release step, read the open desk questions about the release (#605); a failed
  probe is repeated before a service is called down; read the script a command runs before handing it over; read a conflicted merge's
  message before pushing; stamp notes from `date -u`; a blank line after a commit's subject.

## Seats and tools

- Seated 2026-11-03. The trust register (`docs/TRUST.md`) is the pm's to ask again after 1.0.
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.384 now (v0.1.385 is out: read its announcement, then move); after each move compare `.claude/`'s vendored triage tools with the
  pinned kit's `classes/triage/` (`test_triage_tools.py` goes red on drift). Kit paths through `$BLUEPRINTS_KIT`, never a version.
- A new script's mode: `git commit --only` drops a staged `--chmod=+x` (kit #1082), so commit it plainly after reading the staged list.
- `.leak_words` is local only (git-excluded): refill it when the clone is re-made. claim.sh and land.sh refuse on it.
- Codex: brief, run, wait, accept, all by `.claude/codex-build.sh`; land by `.claude/land-build.sh`; the cut by `.claude/cut-release.py`.
  Merge the target into a build branch first when a sibling landed (#642). Codex leaves lists uncapped and narrows registries (#643), and
  misses the public-name docs walk. It builds machinery to honour a brief's aside (RM563: a context variable to spare one small read): ask for the plain version. The sandbox's suite result is noise. Look in DECISIONS before calling a guide's sentence an invented rule.
- Docs in a fresh worktree: `uv sync --all-packages --group dev --group docs`; the strict build alone, never beside a suite.
- Worktrees and branches of 0.11 and 0.12 under `.worktrees/` are unlocked and the person's to remove (`/seats-cleanup` lists them).

## Standing rules from the person

- **A desk item's Taken goes with its step (desk #650, default applied 2026-12-11):** when a step a desk question asked
  of the lead is done, post its `**Taken:**` line in the same turn; `land-build.sh` names the desk items a landing's
  message cites.
- **HF uploads on the pm's sign-off (the maintainer, 2026-11-07):** "you have HF upload rights on PM's signoff
  (basically, two-agent consensus instead of human)". Reference snapshots only, never a registry module or
  PyPI. Ask the pm with lane, label, dry-run file count and reason; quote its yes. RELEASE_CYCLE § Patches.
- **No cut with an unpublished lane (same day):** `JUST_DNA_NETWORK_TESTS=1 uv run pytest
  enricher/tests/test_prerelease_gates.py` green at the cut commit (RM413).
- **Long jobs run niced (the maintainer, 2026-11-05: "memorize nice setting for the seat jobs"):** every long command
  the lead or its agents start (full pytest suites, enrich/rebuild batches) runs under `nice -n 18` (19 until 2026-11-27; DeepVariant holds 19). Per-item batches
  run at `-P1`, at most `-P2`; pytest-xdist at most `-n 4`. Write this into every builder and merge brief. When the
  person or the sysadmin seat reports lag, `renice -n 19 -g PGID` the running groups at once. Why: a `-P4` enrich
  batch beside a full suite drove load to 65 on 16 threads, and the person's remote desktop dropped frames.
- **Who wakes this seat** is `.blueprints.toml`'s `wake_from`; a post to every seat never does (kit #269). The person's Zulip account for
  direct messages is id 1213223.
- **Upstream adoption (2026-11-04):** the correspondence seat decides adoption blockers and hands the lead an adoption map.
  Pin only when a new major is proven to break something, until support is integrated. If it is
  unavailable and work must move, the lead may pin as a safety. (RM341's cap was reverted under this rule.)

## Open decisions

None open.

## Plan

0.12.0's publish, then 0.13 (fixes) with the first patch beside it, then the even minor after it (features), as
[ROADMAP_0_13.md](../ROADMAP_0_13.md) lists. Releases 0.8.0 to 0.11.0 are published, tagged and recorded in the CHANGELOG. No release records
exist for 0.7.1 and 0.7.2.
