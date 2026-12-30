# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-30 01:42 UTC; previously 2026-12-30 02:05 UTC; previously 2026-12-30 00:30 UTC; previously 2026-12-29 23:34 UTC; previously 2026-12-29 23:15 UTC; previously 2026-12-29 22:40 UTC; previously 2026-12-29 22:01 UTC; previously 2026-12-29 21:45 UTC; previously 2026-12-29 19:50 UTC; previously 2026-12-29 18:30 UTC; previously 2026-12-27 21:02 UTC; previously 2026-12-27 17:10 UTC; previously 2026-12-27 06:45 UTC; previously 2026-12-27 05:35 UTC; previously 2026-12-27 04:21 UTC; previously 2026-12-27 03:18 UTC; previously 2026-12-27 01:57 UTC; previously 2026-12-27 01:27 UTC; previously 2026-12-27 00:33 UTC; previously 2026-12-26 23:35 UTC; previously 19:25 UTC; previously 04:05 UTC; previously 03:30 UTC; previously 03:05 UTC; previously 02:25 UTC; previously 01:42 UTC; previously 01:37 UTC; previously 01:29 UTC; previously 01:20 UTC; previously 01:07 UTC; previously 2026-12-25 23:45 UTC; previously 21:30 UTC; previously 20:18 UTC; previously 18:08 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State 2026-12-30 01:42 UTC. On Fable 5.2. RM761's example found two real defects; both are fixed in the 0.16 worktree, UNCOMMITTED and UNTESTED, because every test run on october is paused while the person watches a film.**

0. **Update 02:35 UTC.** Both fixes are **committed, `89b727aa`** (unpushed, four commits ahead now), and the two tests that failed pass with them. Still owed before the push: the whole compiler suite, mypy, the strict docs build. The freezer **crashed** at about 02:20 UTC with the film still playing (a `/proc` race; told the sysadmin, 656544110) and resumed everything; this seat still starts no heavy run while `pgrep -x haruna` finds the player. The kit pin is at **v0.8.32** (vendored triage tools equal).
1. **The film hold.** `~/.local/state/october-mx/film/film-freeze.py watch` (the sysadmin's, on the person's word, 656520449) SIGSTOPs every pytest, `uv run` and venv python at nice 15+ while Haruna is open, and resumes them when it closes. A stopped `uv run` holds uv's project lock, so even `uv run python -c` hangs in that worktree. **Do not SIGCONT, do not relaunch at a lower nice**: it is the person's hold. `pgrep -x haruna` says whether it is on. Plain `python3` and git are untouched.
2. **What waits for the film to end**, in `.worktrees/016` (branch `0.16`, three commits ahead of origin: `fc707177`, `f1dbe5e4`, `a1578208`, none pushed; CI 52644933918 at `51fff045` concluded **green**, all four jobs):
   - **Uncommitted, five files:** `compiler/src/just_dna_compiler/compiler/validate.py` (the stats fix), `assets/consumer_join/*.gz` (two files, 78 new windows and 504 records), `compiler/tests/test_consumer_join.py` (the dated docstring paragraph), `docs/CHANGELOG.md` and `docs/INTEGRATION_0_16.md` (both corrected).
   - **Run, in this order:** `nice -n 18 uv run pytest "compiler/tests/test_clin_sig_counts.py" compiler/tests/test_consumer_join.py compiler/tests/test_gnomad_ancestry_panel_example.py -q`, then the whole compiler suite (`nice -n 18 uv run pytest compiler/tests -q -n 4 -p no:randomly`, output redirected to a file, `$?` tested), then ruff, format, mypy, and the strict docs build alone. Then one commit for the five files, then push all of `0.16`.
   - The whole-suite run of 01:5x UTC ended without a summary line (it was caught by the same freeze); its two FAILED lines are the two defects below, and nothing else failed up to 99%.
3. **Defect 1, the compiler's (fixed, to verify).** `validate.py` updated `stats` only `if variants or any(gene_bearing.values())`, so a module with neither, which the ancestry panel is the first to be, published `manifest.stats.clin_sig_counts` and `clin_sig_variant_counts` as `{}` where every tier is promised as a key. The `if` is gone. Failing first: `test_clin_sig_counts.py::test_every_tier_is_a_key_in_sorted_order_and_the_counts_reconcile[gnomad_ancestry_panel]`. No other example can move (each already passed that test, so each already took the branch). Written into the CHANGELOG entry and INTEGRATION § Corrected derivations.
4. **Defect 2, the fixture's (extended, to verify).** `test_consumer_join.py::test_every_joinable_row_is_inside_the_fixture` fails by design for a new example with allele rows outside `assets/consumer_join`'s windows. Extended by the documented method with a throwaway script (plain python3): windows from `/just-dna-cache/grch38_reference` with every REF asserted, records from `clinvar_20260627.vcf.gz` fetched from NCBI's archive (md5 checked; kept in `.worktrees/016/data/input/clinvar-20260627/`, git-ignored), because **the local ClinVar snapshot is 2026-12-08 now and no longer matches the fixture's release**. Checked: every old line of both files is kept, in order. If `test_every_row_clinvar_carries_joins` or `test_no_row_states_a_ref_the_reference_lacks` then goes red, that is a finding about the panel, not about the fixture.
5. **A claim of mine that was false and is corrected in the files:** "the corpus's first module with no `variants.csv`". Thirteen other examples have none. What is new is a module whose only tables are a reference panel. `f1dbe5e4`'s commit message still says it (no amend); the fix commit should say so.
6. **RM761's example itself** is committed (`f1dbe5e4`): CSVs, `species: 9606`, closed, README filled from the script's constants (78 markers, F_ST 0.024 to 0.618, median 0.211, recomputed from the committed CSVs), test file, REFERENCE_EXAMPLES § 18, CHANGELOG. `compile → reverse → compile` reproduced both digests; the corpus sweep was 119 passed. After the stats fix the example's `artifact.digest` may move (the manifest changed): **re-run `close` only if `test_closure.py` says the closure no longer describes it** (the fix touches no authored file, so it should not).
7. **INTEGRATION_0_16.md exists on the branch and is maintained per item**; verified against every id in `origin/0.15..0.16`. Then the **preview**: 0.16 is an even minor, so RELEASE_CYCLE § Minors step 6 runs it. Once the branch is pushed and green, tell the correspondence seat the note is ready for the three consumers, before the first review round.
8. **The model: Fable 5.2** (`eeb28198`, the seat table; the person through the bosun, 656517820: "No. Either fable or 5.5; no opus 5"). **Every subagent gets `model: "opus"` explicitly.** Do not `clear` on a flag line; if Fable is flagged, tell the bosun in `#agent-chat>safeguard` and stop, and the seat goes to 5.5.
9. **Leftover, not mine to end:** a Codex sandbox of the previous lead session's rm774 build is still alive, stopped, in `.worktrees/016-rm774` (pids around 1697723 to 1698089, a guard-test run). It will resume when the film ends and should finish by itself; if it is still there afterwards, it is this seat's own old build and may be ended by pgid. `.worktrees/016-rm774` is not removable until then, whatever the older note said.
10. **Order after the film:** item 2's runs → commit → push → CI → the preview handoff to correspondence → the review rounds.
   Parked: RM769, RM772, the rest of RM771, RM653 part 1. RM761 and RM762 leave at the cut if just-vcf 0.4.0's scope has not taken their reader.
   Still owed and still unanswered: whether **`CLAUDE.md`'s** "no sample data" line may say what D43 decided. Asked in chat, not a desk question; until it is answered, do not edit that line.
11. **Lessons.** **`pgrep -x pytest` answers for the whole machine**: a dozen agents run pytest here, so "still running" was never about my run. Wait on the pid.
   **A process in state `T` that nobody of mine stopped is a hold, not a hang**: read `ps -eo pid,stat` before diagnosing uv, and look for who sends the signal.
   **A reference example is a probe**: this one's first whole-suite run found a compiler defect CI could not see, because no example had reached that branch. Run the whole suite on a new example before calling it built, as the standing habit says; the corpus sweep alone (119 passed) said nothing.
   **"First" and "only" are claims to check with `ls`**: I wrote "first module with no variants.csv" from the example's own README emphasis.
   **The consumer-join fixture names its ClinVar release in its filename**: check the local snapshot's `release.json` before cutting records from it.
   Check whether an artifact already exists before drafting it, and `ls` the branch, not the shared checkout (INTEGRATION_0_16 is absent from `main`). `compile` takes the output directory positionally. A new reference example needs `species:` and a `close`.
   Older lessons kept: read a CI run's own `startedAt` before calling it hung; a test's cost may be the walk, not the parse; a tmp wipe reads as 81 test errors (re-run with `TMPDIR` under the scratchpad); `.claude/keep-both.py` resolves text but does not `git add`; `git commit --only -F MSG -- paths` wants `-F` before the `--`; a seat's `[skip ci]` push from the shared checkout can carry an unpushed merge up with no CI (start it with `gh workflow run ci.yml --ref <branch>`); a warning text built from parts breaks the scenario corpus's whole-literal quote; never `git add .`, `-N` included; `test_new_public_names.py` fails mid-merge and passes once the merge is committed; never `uptime`. To do, `unattended`: the `**State:** … · **Owner:** …` line under each open ROADMAP item, for the kit's plan mirror (655936329).

## How a patch is cut

The 0.12.1-0.13.1 procedure (0.13.1: about 2 h 15 from prep to publish, the suite 46 min, CI 40 min; ran the docs build and lint by hand after acceptance's red; check every record clause against the measurement, the advisor caught four): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them; deselect **both** tests that read the unfilled gates line, `--known-red` on `test_no_tracked_file_carries_an_unfilled_skeleton` and `test_check_refuses_a_notes_file_that_is_not_there`, or the suite stops there, as 0.14.3's did); fill
the gates line; merge into main; dists (`uv build --package X --out-dir data/interim/dist-0.12.X`, SHA256SUMS) and
`publish.sh gates` at the merge; push, ask pm/correspondence to hold; CI; `publish.sh check`/`publish`; tag;
`gh release create` (notes from `cut-release.py notes`, file paths written out); docs marked published; SHA-256 against
PyPI's JSON; announce; merge main into the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.

## Retro items

- **`.claude/section-merge.py`, four defects an Opus reviewer found (2026-12-24): done 2026-12-25, 0bb82a85**, each
  with a test that failed first (`schema/tests/test_section_merge.py`).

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
- **Habit (2026-12-25):** chain an edit script and its commit with `&&`, never a newline: an assertion that failed
  left 80327d92 committed with the wrong message. And the landing guards include `test_gated_snapshots.py` (the
  retry roster went red unseen through wave 5).
- **Habit (2026-12-25):** never read the load average (`uptime`): the forge gate refuses it (D255), the desktop alone holds 34; pace by `free -g` and swap.
- **Habit (2026-12-25):** a lead-built fix runs the preamble's guard tests too (the roster count went red after 099b74a7).
- **Habit (2026-12-25):** before a merge commit in the shared checkout, compare `git diff --cached --name-only` with the
  merged branch's file list: a merge commit takes the whole index (e3c083e9 carried correspondence's staged notes, 655004057).
- **Habits:** never `pytest ... | tail && git push`: the pipe returns tail's exit, so a pytest that ran nothing (a
  wrong test path) still pushed RM626's merge on 2026-12-22 (tests then 74 passed after the fact); redirect to a file and test `$?`;
  a merge report leads with what now works, about eight lines, detail in the commit (#489); a wake that changes nothing gets one line naming what it waits on (#629); a push only behind `&&` after its test, and never while CI runs on a commit that must be judged (a newer push cancels it); a new
  reference example means the whole compiler suite before its commit; the sweep when a large item lands; a question another seat owns is
  answered with whose it is; one report per milestone; before a release step, read the open desk questions about the release (#605); a failed
  probe is repeated before a service is called down; read the script a command runs before handing it over; read a conflicted merge's
  message before pushing; stamp notes from `date -u`; a blank line after a commit's subject.

## Seats and tools

- Seated 2026-11-03. The trust register (`docs/TRUST.md`) is the pm's to ask again after 1.0.
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.419 since 2026-12-25 ~11:45 UTC (the pin in `.claude/settings.local.json`; vendored triage tools equal the kit's); after each move compare `.claude/`'s vendored triage tools with the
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
[ROADMAP_0_15.md](../history/ROADMAP_0_15.md) lists. Releases 0.8.0 to 0.11.0 are published, tagged and recorded in the CHANGELOG. No release records
exist for 0.7.1 and 0.7.2.
