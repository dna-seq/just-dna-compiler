# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-20 02:23 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **`/data` is failing (october-mx D22)**: chkdsk repaired it on 2026-12-19 and it is mounted read-write again, still failing, to be reformatted (RM5 of october-mx).
  Keep writes small; one acceptance at a time. **october shuts down Mon 2026-12-21 08:50 CET** (power cut, back after 14:30): everything committed
  and pushed, no long job, by 08:40. Copies on the system disk, `~/.local/state/just-dna-compiler/lead-safety-2026-12-16/`: the 0.12.0 dists
  (checked), the briefs. `~/moves/run-846.sh` uses the copy only when the first set is not whole, and stops when two whole sets differ: **after a
  re-cut, replace the copy too.**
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
  - **Merged into `0.13`**: RM556, RM559 repair 2, RM563, RM536, RM539, RM541, RM511+RM512, RM507+RM531, and `main`'s documents. Head **a1dea61b**,
    full suite 10612 passed, pushed; CI by hand (`gh workflow run ci.yml --ref 0.13`), run 50445412144. RM536 moved no example's bytes. The cut owes
    `DERIVATION_RECORDS` entries for RM536; RELEASE_RECORDS for RM507's manifest field (RM531 is API only). **CI run 50445412144 on a1dea61b: success.**
  - **Codex takes Astra again** (probed 2026-12-19 ~18:45 CET: `codex exec -m gpt-6.3-astra` answered). It had refused every Astra model from 05:01 CET
    (`~/.codex/auth.json` rewritten then, desk #860's half-finished re-sign-in); the person restored the login. `codex-build.sh` runs gpt-6.3-astra, the
    kit's Astra (df1c0920).
  - **RM521+RM522+RM575 merged into `0.13`** (eec27fb5, 2026-12-19, pushed; CI by hand, run 50540250853). The review swapped the build's
    URL-in-a-str-subclass for plain arguments and fixed the empty-table warning. Residual RM585 filed on `main` (dddc2a37). Worktree
    `013-rm541` unlocked. The cut owes nothing for it in DERIVATION_RECORDS (no derived table moves).
  - **RM513 merged into `0.13`** (f50290ac, built by the lead; CI on it owed after run 50540250853 ends: `cancel-in-progress`).
  - **RM523+RM527 merged into `0.13`** (ddac230b; CI run 50548936782 by hand). Review fix: `offline=False` in `compare_clin_sig`.
    Residual RM586 (the merge keeps a prior `ran(subjects=0)`), filed on `main` for the pm.
  - **RM588 merged into `0.13`** (104cc2f9, pushed; acceptance green, 10660 passed; CI by hand, run 50552677253). Worktree `013-rm507-531`
    unlocked; the stash `rm588-red-check` is mine and stays. Also on `0.13`: 1dadca51, RM563's line in INTEGRATION_0_13 (both builders
    flagged it missing).
  - **RM528+RM529 merged into `0.13`** (e142c37e, CI 50555171676 green) and **RM557** (ee17dfdc, pushed; CI by hand,
    run 50557966698). Worktrees `013-rm511-512` unlocked; `013-rm541` reused for RM506.
  - **RM558 and RM506 merged into `0.13`** (RM506: e6721021, its tree identical to the accepted one: 10696 passed, every gate green),
    pushed; CI by hand, run 50563198190. Worktree `013-rm541` unlocked. The cut owes DERIVATION_RECORDS for RM506 (a re-derive moves
    `resolution.csv` for a module citing one of the 58,823) and RELEASE_RECORDS for RM557's four example manifests.
  - **RM509's first acceptance red** (2026-12-20 ~01:58 UTC: 1 of 10767, `test_could_not_ask`'s handler walk: six new `LaneInspectionError`
    handlers wrote `"unreachable"` as a literal). Lead's fix: each reads `could_not_ask_reason(exc)` (alphagenome_check, clinpgx, drug_labels,
    pgx ×2, strchive); touched suites 422 passed; **second acceptance running** (02:01 UTC).
  - **RM509 built and reviewed** (started 2026-12-20 ~01:35 UTC; `codex-build.sh accept-wait 013-rm509`;
    the `builds` watcher says its end). Worktree `.worktrees/013-rm509` (branch `build/013-rm509`, locked), UNCOMMITTED: Codex's 35
    files plus the lead's fix to `cli/mitomap_commands.py` (an uninspectable parent of `mitomap miss` raised; now exit 2 with the
    reason) and its test in `test_unreadable_lane.py` (red on the old code, shown). Handler order checked at the five provisioning
    sites. Residuals filed as RM589 on `main` (a6f4e235), the entry points at it. Green → `.claude/compare-builds.py` (no example
    should move), then `land-build.sh .worktrees/013-rm509 .worktrees/013 MSG <paths>`, merge `main`'s documents into `0.13` (RM589's
    entry), push `0.13` after CI run 50563198190 ends, CI by hand.
  - **`0.13` at 4166fc56, pushed**: `main`'s documents merged in (the pm's RM584 to RM587 sizings, RM589's entry; one ROADMAP conflict, both
    halves kept). CI run 50563198190 on e6721021 green; no CI dispatched for a documents-only merge.
  - **RM584 built and reviewed** (Codex exit 0 ~02:25 UTC; diff read: `_no_table_reasons` shared by both commands, `injected.present`
    not truthiness, `ensembl_cache=` gone, the opening and code kept, arms in a fixed order; the builder corrected the brief: both commands
    return the locus refusals). Its residual filed as **RM590** on `main` (bce7a2b9); the worktree's RM584 entry names RM590, uncommitted.
    **Acceptance order: RM509 (running) → RM586 → RM584**, each after `git -C WT merge 0.13`. Was: build started 2026-12-20 ~01:58 UTC in `.worktrees/013-rm541` (reused, now branch `build/013-rm584` off
    4166fc56, locked); brief `data/interim/lead/briefs/rm584-item.md` (a copy in the system-disk safety folder), log
    `/tmp/claude-1000/s/276613095686/scratchpad/rm584-out/`. Its acceptance waits until RM509 is green and landed and `0.13` is merged
    into `build/013-rm584` (both edit CHANGELOG, INTEGRATION_0_13, ROADMAP). Review: the arms derived by one helper, file presence not
    truthiness, `ensembl_cache=` gone from the text, the rejected-row arm's compile/validate difference stated. After landing, tell
    correspondence the sentence moved (just-module-creator blocks on it; the registry's `errors` quotes it).
  - **RM586 built and reviewed** (Codex exit 0 ~02:15 UTC; diff read: one guarded clause in `merge_records`, the vocabulary walked in the
    test, 11 reference `verification.json` would move on a re-enrich, left as tracked; residuals none). Acceptance next after RM509 lands:
    merge `0.13` into `build/013-rm586` first, then `codex-build.sh accept 013-rm511-512`. Was: build started 2026-12-20 01:55 UTC in `.worktrees/013-rm511-512` (reused, no
    dependency drift; branch `build/013-rm586` off 4166fc56, locked); brief `data/interim/lead/briefs/rm586-item.md`, log
    `/tmp/claude-1000/s/109276704430/scratchpad/rm586-out/`. Its acceptance after RM584's, one at a time. Then RM589 (the pm sized it into 0.13, b1589b20: after RM584 and RM586, never holding the cut; unbuilt at the round's end it moves whole to the next fix minor). 0.13 closes on
    what is built when the round ends, not on a count.
  - **The watcher `builds` (`.claude/watch-builds.sh`, 775aa850) says each Codex build's and acceptance's end**; it starts once the
    watchdog restarts on the changed seat table (it says so as a `seat table:` line).
- **D21 written** (f636781a): skin model dropped, RM567 closed as superseded by RM587 (Hart 2013, the pm sizes it); pm told desk #841 is moot.
  - Filed from RM539: RM577, RM578, RM579 (patches, proposed; on `main` 9bcb6741). RM402 moved to the history.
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
- **First patch after 0.12**: correspondence's `patches-after-0.12` (RM560, RM561, RM562 text halves); RM569 (theirs); this seat's RM545 part 2,
  RM344, RM549 (on `main`, docs), RM570, RM312, RM321. This seat publishes it (D3).

## Retro items

- **From the retro of 2026-12-16 ([desk #896](https://github.com/fogbank-isles/desk/issues/896), findings only), `unattended`, mine:**
  (1) done 2026-12-20: `.claude/lead-state.py stamp` (the notes' UTC stamp) and `handoff` (locked worktrees, unpushed
  commits, uncommitted files, build and acceptance ends, stashes, then the In flight bullets to confirm); run both before a reset.
  (2), (3), (4) done 2026-12-19: the `builds` watcher (775aa850), the acceptance's step time limits and partial paths (131a9374). Habit: before announcing a takeover of an item, read the notes for it marked as
  another seat's. Done the same night: notes pushes skip CI on `main`, and the brief preamble asks for residuals as items, plain
  arguments and the guard tests (5ced6eea).
- **From the retro of 2026-12-19 ([desk #898](https://github.com/fogbank-isles/desk/issues/898), findings only), `unattended`, mine:**
  (a) done (e7ee5f65); (b) done (3584361b, `cut-release.py coverage X.Y.Z`); it found **0.12's note missing eight
  patch entries**, now named (be0d712e, coverage 28 of 28); (c) the vendored triage tools under `[pin.vendored]` (a1844bef) **reverted** (b36ef50e): path keys are outside
  `conf.sh`'s subset and the forge gate denied every call, kit [#1382](https://github.com/winternewt/agent-seat-blueprints/issues/1382);
  re-add once it is fixed. The per-repository impact report is the kit's, [#1381](https://github.com/winternewt/agent-seat-blueprints/issues/1381); (d) done: kit [#1380](https://github.com/winternewt/agent-seat-blueprints/issues/1380). Habits taken: a decision the person states is written
  to DECISIONS in the same turn, only its open part asked; notes and handoff current before a step the classifier may stop.
- **#787 done 2026-12-19** (54cf9790): `.claude/publish.sh gates WT DIST`, then `check`/`publish VERSION DIST COMMIT`. Its `gates` step and a real upload first run at the first D3 publish.
- Done 2026-12-16 (#831, #845, #705): `.claude/file-item.py` (files an `RMn` whole), `codex-build.sh accept` detached with `accept-wait` and `probe`,
  `.claude/compare-builds.py` (what a change moves in every example's manifest and parquets).
- #489 and #629 withdrawn 2026-12-19 as habits (D327 hand run), below. #711 is theirs.
- **Habits:** a merge report leads with what now works, about eight lines, detail in the commit (#489); a wake that changes nothing gets one line naming what it waits on (#629); a push only behind `&&` after its test, and never while CI runs on a commit that must be judged (a newer push cancels it); a new
  reference example means the whole compiler suite before its commit; the sweep when a large item lands; a question another seat owns is
  answered with whose it is; one report per milestone; before a release step, read the open desk questions about the release (#605); a failed
  probe is repeated before a service is called down; read the script a command runs before handing it over; read a conflicted merge's
  message before pushing; stamp notes from `date -u`; a blank line after a commit's subject.

## Seats and tools

- Seated 2026-11-03. The trust register (`docs/TRUST.md`) is the pm's to ask again after 1.0.
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.391 now (taken 2026-12-20, vendored triage tools unchanged); after each move compare `.claude/`'s vendored triage tools with the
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
