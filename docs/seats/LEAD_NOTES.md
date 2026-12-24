# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-24 04:50 UTC; previously 2026-12-24 04:42 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-24 02:34 UTC** (reset at 320k; everything pushed; earlier bullets in git at 91c8f4c0 and before).
The person is away (unattended); no question of the lead's is open in chat or on the desk. uv:
`UV_CACHE_DIR=$HOME/.cache/uv` and `uv run --no-sync --offline`. Reviews in `data/interim/review-014-*.md`; round items
in `data/interim/items014/item-<rm>-rN.md`. A round's brief: `head -85` of the worktree's `data/interim/brief.md` plus
the item, into `WT/data/interim/brief-rN.md`, then `codex-build.sh run WT that-file data/interim/codex-out/014-<rm>-rN`.

- **Per item, what is next** (2026-12-24 04:30 UTC):
  - **0131-clients landed on main** (80195e45, pushed). **0131-patches**: main merged in (6ca4d575), acceptance
    running (`.worktrees/0131-patches/data/interim/accept.out`); green → land on main, then the 0.13.1 cut.
  - **014-rm652**: r5 committed (51bdb893, read). **A + E running** (detached, pgid 1795221):
    `data/interim/rm652-reverify2.sh` = enrich online `--rederive` + verify flags, a second `--verify-datasets` pass,
    `close`, over every example; out `data/interim/rm652-reverify2/summary.txt` (last line `reverify2 done`). Then read
    the diff as a refresh (`rsid_status` stays `live`?; `placement_agreement` back on 13 examples), commit; then B:
    declare the `artifact.digest` move (INTEGRATION + CHANGELOG) and rerun the commands quoting apoe_epsilon's digest
    in `GETTING_STARTED.md:48/88/147`, `COMPILING.md:413`. Known red `test_derived_layout.py::...non_table_document`:
    its fixture copies an example whose re-verified `verification.json` holds a `dataset_currency` finding whose advice
    names `provenance.json`; recheck after A, else narrow the assertion to warnings about the subdirectory's files.
    Then accept and land; merge the three RM652 CHANGELOG entries into one.
  - **014-rm667** r4 reviewed (`review-014-rm667-r4.md`: 33 civic tests red on fixtures, the drafter's guard lost,
    two fail-closed gaps). **r5 running** (rulings `items014/item-rm667-r5.md`, out `codex-out/014-rm667-r5`); the review grew after launch
    (its addendum: `test_builder_error_families`, the near-miss hint, an INTEGRATION clause): check them at the read.
    Known red `test_verification_record` is rm652's. Lands after rm652.
  - **014-rm533** r4 + r5 (RM673) reviewed (`review-014-rm533-r45.md`: no defect in the module; F1 public step,
    F3 result field, F4 one text, F5 gate order, Q1 split). **r6 running** (`items014/item-rm533-r6.md`, out
    `codex-out/014-rm533-r6`). The pm's ship condition (82 rows at 18 rsIDs, 654538822): the builder reproduced it in
    r4; the r6 review must re-measure it before landing.
  - **014-rm496** r4 committed (a0bec906; the builder's test-only CHANGELOG entry dropped); touched tests green
    outside the sandbox. → acceptance queue.
  - **014-rm609** r3 committed (dbe5bbf0, read; rulings in `items014/item-rm609-r3.md`). Touched tests green (600 passed) → acceptance queue.
  - **014-rm672** committed (9a5ecd4d, read) + rm668 merged in (f8070323). Its builder's two "residuals to file"
    settled: the declared-use roster fix is RM668's (534d7329 on `build/014-rm668`), the ENRICHER overview corrected;
    `**Residuals** none`. Touched tests green (97 passed, 2 skipped). Lands right after rm668.
  - **014-rm668** (r2 433559be + the lead's roster fix 534d7329; touched tests were green before the fix, the roster
    test 10 passed after), **014-rm625** (r2 7f9bee1a, green): acceptance queue.
- **Acceptance queue, one at a time** (`sh .claude/codex-build.sh accept .worktrees/NAME`; refuses while another runs;
  the `builds` watcher says when one ends). Land 0131-* on main, 014-* on 0.14 with `.claude/land-build.sh WT
  TARGET_WT MSGFILE PATH...` (a committed build still needs one PATH, e.g. docs/ROADMAP.md); ff `.worktrees/014` to
  `origin/0.14` first, push `git push origin HEAD:0.14`; rerun the merge's touched tests to a file, test `$?`, push.
  1. **0131-compiler landed on main** (28f898e2, pushed).
  2. **0131-clients landed on main** (80195e45, pushed). 3. **0131-patches** acceptance running (b39a5a1e + main
     merged 6ca4d575; RM664 as built, read; RM661 finished by the lead in the enricher, 590 passed).
  4. **014-rm594** (60ad749d, reviewed). 5. **014-pgs** (round 2 a9b43d10 + doc fixes 5d29305e, ready:
     `review-014-pgs-r3.md`). 6. **014-rm642** (1eecb11a, read). 7. **014-rm665** (c4899e76, read).
  8. **014-rm496** (r4 a0bec906, touched tests green).
  9. **014-rm658 + RM668** together from `build/014-rm668`: RM668 r2 committed (433559be, + the `--use` help
     fixed by the lead); touched tests green (503 passed). Ready for acceptance once main is merged into 0.14
     (RM668's entry and RM672 are on main). RM672 filed (ce4581f0), the pm told (654527966). Merge main into 0.14 first.
  10. **014-rm625** (7f9bee1a, touched tests green).
  11. **014-rm609** (r3 dbe5bbf0, touched tests green). 12. **014-rm672** right after rm668.
- **The D31 block (PROPOSAL_0_14 § 12; the cut waits on it):**
  - **014-rm652** r5 and **014-rm667** r4 (above); rm667 lands after rm652.
  - The § 12 proof example, named by the pm (654502991; text in 6cb59c82's PROPOSAL_0_14 § 12): FGF5 C95F,
    rs851828354, ROS_Cfam_1.0 32:4533621 G>T (CanFam3.1 32:4509367 G>T), OMIA 000439-9615, PMIDs 16879338, 19713490.
    A small build after rm652 and rm667 land.
- **Other reviews and rounds:**
  - (none beyond the per-item list)
- **Next 0.14 builds:** RM669 (0.14, candidate 1, pm 4e78e683) after RM625 lands, then RM266 (after RM594 and RM669);
  RM607 and RM555 after 014-pgs lands, then RM608; RM609's pass after RM607; RM378 last. `git log -S` the named surface
  first. Brief: `codex-build.sh prepare NAME origin/0.14`, `brief WT ITEM CLASS=minor RELEASE=0.14 BRANCH=0.14
  PARALLEL=N DATE=$(date -u +%F) ROADMAP=docs/ROADMAP.md`, `run WT WT/data/interim/brief.md data/interim/codex-out/NAME`.
  A round's brief: `head -85` of the item's brief.md (the preamble) plus the round's item file.
- **Landed this session:** 014-rm647 on 0.14 (20068926). Filed on main: RM668 (3746c978), RM670, RM671 (f9e674ae), RM673,
  RM674 (0665509f).
- **Sized by the pm:** RM661, RM664 → 0.13.1; RM665, RM668, RM669 → 0.14; RM660 → 0.16. S258 is on desk #972, correspondence's.
- **The 0.13.1 cut owes:** INTEGRATION_0_13's 0.13.1 section; RM657's sweep note; the 0.13.1 items' own move to
  ROADMAP_HISTORY at the cut. The 0.12.x plan hygiene is done (19 items moved under `# The 0.12.x patch line`;
  RM592 stays open, its typed counter ships with RM594 in 0.14). Waits on 0131-patches.
- **Published:** 0.13.0 (2026-12-23), all three. Kit pin v0.1.409. Daily line posted 2026-12-24 02:40 UTC; the next is
  owed at the first turn after 2026-12-25 00:00 UTC.
- **Cache base** at `/just-dna-cache`. Never wait, gate or relaunch on machine load (the person, 2026-12-23).

## How a patch is cut

The 0.12.1-0.12.3 procedure: worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them); fill
the gates line; merge into main; dists (`uv build --package X --out-dir data/interim/dist-0.12.X`, SHA256SUMS) and
`publish.sh gates` at the merge; push, ask pm/correspondence to hold; CI; `publish.sh check`/`publish`; tag;
`gh release create` (notes from `cut-release.py notes`, file paths written out); docs marked published; SHA-256 against
PyPI's JSON; announce; merge main into the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.

## Retro items

- **`keep-both.py` revived a built item's planned line: done 2026-12-22 (94535c1d).** land-build merges with diff3 and
  keep-both drops a line the other side deleted. A hand merge of 0.13 into a build branch: `git -c
  merge.conflictStyle=diff3 merge origin/0.13`, then keep-both; still grep the planned list once after it.

- **From the retro of 2026-12-20 ([desk #911](https://github.com/fogbank-isles/desk/issues/911), findings only), `unattended`, mine:**
  Done 2026-12-21: (1) de760df9, (2) heading part cb8b41cb, Built-paragraph part 8e005ce8 (2026-12-22: `built-under.py`, land-build exits 3 when one is astray; open: foreign hunks before a by-path commit in the shared checkout, where 0.12.1's sweep happened, not in land-build), (3) 2a31c9ee, (5) b9b3fce6; (4) 2026-12-22, 700ada1c (`lead-state.py status RMn`).
  (1) two standing lines in `.claude/codex-brief-preamble.md`: a patch adds no public name, field, column or data channel
  (parquet metadata included), a change that needs one is reported, not built; a source's convention (a reference allele,
  a separator) is probed in the local snapshot before it is coded. (2) a post-merge check beside `land-build.sh`:
  repeated `## ` headings, each Built paragraph under its own item, staged hunks this seat did not write. (3)
  `codex-build.sh accept` refuses while another worktree's acceptance runs. (4) `lead-state.py status`: per RM, its
  branch, on main or not, the tag that carries it, its scope file. (5) `cut-release.py prep` states "a declaration needs a
  moved axis" and "merge, then build dists and gate at the merge". (6) Cut stage times, for the next estimate: 0.12.1 took
  3 h 15 in all (stage 1 25 min, suite 11 min, CI 45 min); it was estimated at 8 to 10 h. Habit: grep tracked paths only
  (`git grep`) in the clone root, never `grep -r` over `.worktrees/`. Pin follow by hand is kit [#1219](https://github.com/winternewt/agent-seat-blueprints/issues/1219) (data point added).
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
- **Habits:** never `pytest ... | tail && git push`: the pipe returns tail's exit, so a pytest that ran nothing (a
  wrong test path) still pushed RM626's merge on 2026-12-22 (tests then 74 passed after the fact); redirect to a file and test `$?`;
  a merge report leads with what now works, about eight lines, detail in the commit (#489); a wake that changes nothing gets one line naming what it waits on (#629); a push only behind `&&` after its test, and never while CI runs on a commit that must be judged (a newer push cancels it); a new
  reference example means the whole compiler suite before its commit; the sweep when a large item lands; a question another seat owns is
  answered with whose it is; one report per milestone; before a release step, read the open desk questions about the release (#605); a failed
  probe is repeated before a service is called down; read the script a command runs before handing it over; read a conflicted merge's
  message before pushing; stamp notes from `date -u`; a blank line after a commit's subject.

## Seats and tools

- Seated 2026-11-03. The trust register (`docs/TRUST.md`) is the pm's to ask again after 1.0.
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.409 since 2026-12-23 16:45 UTC (the pin in `.claude/settings.local.json`; vendored triage tools equal the kit's); after each move compare `.claude/`'s vendored triage tools with the
  pinned kit's `classes/triage/` (`test_triage_tools.py` goes red on drift). Kit paths through `$BLUEPRINTS_KIT`, never a version.
- A new script's mode: `git commit --only` drops a staged `--chmod=+x` (kit #1082), so commit it plainly after reading the staged list.
- `.leak_words` is local only (git-excluded): refill it when the clone is re-made. claim.sh and land.sh refuse on it.
- Codex: brief, run, wait, accept, all by `.claude/codex-build.sh`; land by `.claude/land-build.sh`; the cut by `.claude/cut-release.py`.
  Merge the target into a build branch first when a sibling landed (#642). Codex leaves lists uncapped and narrows registries (#643), and
  misses the public-name docs walk. It builds machinery to honour a brief's aside (RM563: a context variable to spare one small read): ask for the plain version. The sandbox's suite result is noise. Look in DECISIONS before calling a guide's sentence an invented rule.
- Docs in a fresh worktree: `uv sync --all-packages --group dev --group docs`; the strict build alone, never beside a suite.
- Worktrees and branches of 0.11 and 0.12 under `.worktrees/` are unlocked and the person's to remove (`/seats-cleanup` lists them).

## Standing rules from the person

- **0.14.0 is the lead's to publish (D32, the person through the pm, 2026-12-24: "you have a grant to publish 0.14 as
  soon as 0.14 cut+audit passes").** Once both review rounds over the whole branch are done, every blocking class is
  fixed, and acceptance, the sweep, CI and the publish gates are green on the merged cut. Send the pm the rounds'
  classes; the pm places them and says when the audit has passed. 0.14 only; a later tic minor stays the person's.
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
[ROADMAP_0_14.md](../ROADMAP_0_14.md) lists. Releases 0.8.0 to 0.11.0 are published, tagged and recorded in the CHANGELOG. No release records
exist for 0.7.1 and 0.7.2.
