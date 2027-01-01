# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-30 10:56 UTC; previously 2026-12-30 01:42 UTC; previously 2026-12-30 02:05 UTC; previously 2026-12-30 00:30 UTC; previously 2026-12-29 23:34 UTC; previously 2026-12-29 23:15 UTC; previously 2026-12-29 22:40 UTC; previously 2026-12-29 22:01 UTC; previously 2026-12-29 21:45 UTC; previously 2026-12-29 19:50 UTC; previously 2026-12-29 18:30 UTC; previously 2026-12-27 21:02 UTC; previously 2026-12-27 17:10 UTC; previously 2026-12-27 06:45 UTC; previously 2026-12-27 05:35 UTC; previously 2026-12-27 04:21 UTC; previously 2026-12-27 03:18 UTC; previously 2026-12-27 01:57 UTC; previously 2026-12-27 01:27 UTC; previously 2026-12-27 00:33 UTC; previously 2026-12-26 23:35 UTC; previously 19:25 UTC; previously 04:05 UTC; previously 03:30 UTC; previously 03:05 UTC; previously 02:25 UTC; previously 01:42 UTC; previously 01:37 UTC; previously 01:29 UTC; previously 01:20 UTC; previously 01:07 UTC; previously 2026-12-25 23:45 UTC; previously 21:30 UTC; previously 20:18 UTC; previously 18:08 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State 2027-01-01 06:19 UTC: THE 0.16.0 CUT IS UNDER WAY on the `0.16` branch, in `.worktrees/016` (this paragraph is the newest; the ones below are older).** `0.16` is at `db9af00b` on origin. The pm (657664999): cut as soon as CI and the acceptance are green, 2027-01-05 was an estimate; tell it when the cut is ready for the person to publish (it tells just-dna-registry). RM813 and RM814 are 0.16.1's, RM812 stays parked.

**Done on `0.16` since `18fc66cc` (all pushed):** `da599191` § 4 of the note names the wrong-ALT refusal; `06195af0` INTEGRATION_0_15 archived, doc maps; `2467e19e`, `33f64b6f` the docs pass (two Opus agents, every offline command of the five guides re-run; worktree `016-docs`, landed, still locked: unlock it at the cut's end); `e59e417b` `cut-release.py prep 0.16.0` (enricher 0.15.3 to 0.16.0, the lock, the CHANGELOG cut heading with 9 markers to fill); `d7af6312` the note's header reads complete for the release; `476d3a14` RM815 filed (RM774's "to file" residual, unsized, tell the pm); `db9af00b` `RELEASE_RECORDS["0.16.0"]` (27 of 29 modules compare, none moves; `gnomad_ancestry_panel` and `rs334_dosage` unmeasured; a second sweep over v0.15.3's rs334_dosage spec shows `score_references.parquet` gains `phenotype`, RM653; the gate says the record covers the measurement; sweep script and logs in `.worktrees/016/data/interim/sweep-0.16.0/`).

**Still judging `18fc66cc` (code unchanged since, only docs, versions and the record):** CI 53096213899 (docs, ruff, py3.14 green; py3.13 running at 2027-01-01 06:19 UTC) and the acceptance in `.worktrees/016-accept3` (suite running).

**Update 2027-01-01 06:22 UTC: step 2 below is DONE** (`c9952f7d` on `0.16`, pushed: the close, `ROADMAP_0_17.md` opened with a 0.17 row for the pm to size, `history/ROADMAP_0_16.md` with its "how it left" entries; closure, link, nav and triage tests green). `cut-release.py check` now lists only the CHANGELOG's 9 markers. Not yet refreshed, for step 10's docs refresh: "`0.16` is open since 2026-12-29" in CLAUDE.md and RELEASE_CYCLE.md.

**Update 2027-01-01 06:25 UTC: step 1 below is DONE too** (`7d62a22c` on `0.16`, pushed): `DERIVATION_RECORDS["0.16.0"]` records `resolution.csv` (RM745, RM747, RM783), `literature.csv` (RM789) and RM744 on `frequencies.csv`, `clinical_assertions.csv` and the two concordance tables; `_RELEASES` has `(16, 0)`; the note's RM745 bullet says a row whose only locus was refuted is deleted by hand. The agent's scratch is `.worktrees/016-docs/data/interim/derivation-find/`. **Next is step 3, the CHANGELOG cut entry** (its derivation and release-record lines can be written from the two records' comments; Reviews: round 1 on 89b727aa, round 2 on 4a077ce1, the last read of RM808 passed by the pm 657653902 and 657664999; Known issues: the note's § 3; Residuals: RM806, RM807, RM812 parked, RM813 and RM814 for 0.16.1, RM815 unsized, RM791 to RM804 in 0.17, RM805 in 0.18), then steps 4 to 7. `0.16`'s tip has red `test_cut_release` tests until the markers are filled: expected.

**Update 2027-01-01 06:28 UTC: step 3 below is DONE** (`8d025872` on `0.16`, pushed: the CHANGELOG cut entry, all but the gates line; coverage 45 of 45; `check` lists only the gates marker). **Next: step 4, the strict docs build, once the acceptance in `.worktrees/016-accept3` (on `18fc66cc`, suite running) has ended; then step 5** (merge `main` into `0.16`, one full acceptance on the tip as `016-cut`, fill the gates line), 6 and 7. The person is away (unattended since 2027-01-01 06:26 UTC): the publish of 0.16.0 goes to their desk as a Your move once step 6 is green.

**Update 2027-01-01 06:39 UTC: step 4 is DONE and step 5 is running.** The acceptance on `18fc66cc` ended green (`016-accept3`); the strict docs build on the tip is green, no warning. `main` is merged into `0.16` (`287d7f6f`, pushed). **The tip's full acceptance runs in `.worktrees/016-cut`** (started 06:39 UTC, both gates-line tests known red; the `builds` watcher says its end). CI 53101841642 was dispatched on `287d7f6f`: its pytest jobs will be red on the two gates-line tests alone, expected; the CI that judges the cut is `main`'s after the merge. **When the acceptance is green:** fill the gates line, commit, then step 6. **One thing for RM814 (0.16.1, stale links):** RM_TOC_700_799's link to RM789 resolves on GitHub and not on the site, because the heading holds `<dimension>` and the two sluggers differ (`test_doc_links` follows GitHub's; the site build says it as INFO only).

**What is left, in order:**
1. **`DERIVATION_RECORDS["0.16.0"]`** in `enricher/src/just_dna_enricher/derivation_records.py`, with `_RELEASES` gaining `(16, 0)` (grep `_UNCUT` and the first-seen list too). An Opus agent was classifying all 45 "for 0.16" items against v0.15.3's code (correction, fill, new rows, words, the compiler's, fixed-inside-the-branch); **if its report is not in this session, run it again** (brief: the house categories in the comments above each earlier entry; check the code, never an entry's title). The likely corrections are `resolution.csv` for RM747 (its insertion half), RM783, RM808, RM745 and perhaps RM744; the literature items are fills unless 0.15.3 recorded a settled miss (RM789 is "in 0.15.3 too", so look there first). The lead decides and writes the comment in the house style.
2. **`cut-release.py close 0.16.0 --shipped`** RM648, RM660, RM670, RM731, RM732, RM741 to RM748, RM750, RM752, RM755, RM757, RM761 to RM764, RM767, RM768, RM770, RM773 to RM784, RM786 to RM790, RM808. **Stay open:** RM653 (part 1 parked; its Residuals line still says "to file" for things done: reword), RM751 (the copy-number half parked with RM65), RM771 (the rest parked), RM674 and RM785 (0.17). Every closed entry has its Residuals line (checked 2027-01-01). Then CLAUDE.md's doc map for ROADMAP_0_16 to history and ROADMAP_0_17.
3. **The CHANGELOG cut entry** (`cut-release.py check` lists the markers; 0.15.0's entry, `cec153f3`, is the model), then `cut-release.py coverage 0.16.0` (was 45 of 45 before the cut entry).
4. **The strict docs build**, alone, once no suite runs (`uv run --group docs properdocs build --strict -f mkdocs.yml` in `.worktrees/016`): the docs pass added anchors nobody built yet.
5. Merge `main` into `0.16` (notes only), then **one full acceptance on the cut's tip** (`codex-build.sh prepare 016-cut 0.16`, `accept` with `--known-red` on the two tests that read the gates line), fill the gates line.
6. Merge `0.16` into `main`, dists (`uv build --package X --out-dir data/interim/dist-0.16.0`, SHA256SUMS), `publish.sh gates`, push, CI on `main`. Tell the pm and correspondence the commit. **0.16.0 is a tic minor: the person publishes.** Away, that is a desk question packed as a Your move with the exact `publish.sh publish` line; after the publish the tag, the GitHub release, the docs refresh (RELEASE_CYCLE step 10).
7. **Two wording residues for the pm (0.17 class, never holding the cut):** (a) rs761191455 with a blank first row and `GA` on the second: both rows are refused and the blank row's message names no cause (the note says so since `2467e19e`; correcting the ALT and re-deriving clears both, run by the lead); (b) a `resolution.csv` whose `authored_event` and `judged_coordinate` are blank (an early preview's shape, imitated by hand by the docs agent) is refused under strict with no mention of `--rederive`.

**State 2027-01-01 05:45 UTC. On Fable 5.2 (every subagent gets `model: "opus"`). 0.16 is at `18fc66cc` on origin and THE REVIEW HAS PASSED** (the pm, 657653902: the reviewer found every strict outcome right; the one residue was words, fixed in `286a97c1`; no further reviewer pass; "go on to the cut without asking here"; anything else of the kind right-outcome-imperfect-words goes to 0.17 and never holds the cut).

**What landed on 0.16 since `ceb058ec`:** the back-out of RM674 (`7f1d9566`, after the revert of RM785 `bf313e8f`); RM808 in three commits (`d1297607` first pass; `4207c9e5` second pass: a blank variant row is judged as itself beside a scoring term; `286a97c1` the refusal's words); `main` merged in (`d0996911`: RM809 to RM811, the literature fix, the weekly dependency bump, the pm's scope file); RM812 to RM814 filed (`18fc66cc`: RM674's parked verdict per ALT; a ClinPGx test that reads the process-wide CSV limit; three stale links). The pm's ruling kept on purpose: a second `variants.csv` row stating a wrong ALT at the first row's coordinate is refused under strict where 0.15.3 compiled it (4 probe cases; `INTEGRATION_0_16.md` names it). The lead re-ran the reviewer's 108-case probe after each change: exactly those 4 differ from v0.15.3.

**Running since 05:43 UTC, read both when they end:** CI run 53096213899 on `18fc66cc`; the full acceptance in `.worktrees/016-accept3` (log `data/interim/accept.out` there, last line `accept exit N`; the `builds` watcher says its end). Watch for RM813's test (a ClinPGx oversized-field test failing only in a parallel run): if the suite is red on it alone, re-run that file serially and say so. **When both are green:** tell correspondence the commit whose `docs/INTEGRATION_0_16.md` it sends to the consumers (it holds the note since `4a077ce1`; § 4 "What changed since the preview" must say RM674's entries left and name the wrong-ALT refusal: read § 4 first and fix it if it does not); tell the pm; then the cut, item 5 (not before the curators' notice, done; the pm told just-dna-registry 2027-01-05: tell the pm if it moves). 0.16.0 is a tic minor: the person publishes, the lead prepares the cut whole.

**A wordless `[Request interrupted by user]` right after a quota wait is the bosun's helper, not the person's** (657570332; desk #1560 was withdrawn as moot): ask the bosun before holding. Worktrees landed and unlocked: `016-r2-backout`, `016-r2-c2`, `016-r2-c2b`, `016-r2-c2d`, `016-accept2`; `016-review2` holds the reviewer's scratch (`data/interim/review/lastpass/`, `lastpass2/`) and stays locked until the cut.

**Not held, done 2026-12-31:** the retro is closed (findings in the epic [desk #1552](https://github.com/fogbank-isles/desk/issues/1552), one item built in `4a74bd6a`; diary lines written; mark moved to 2026-12-29, so the next retro reads 2026-12-30 on). Two kit findings filed, kit #2383 (a second `/seats:seat` repeats the start) and #2384 (a relayed hold reaches only the seat it names); the third (a held release still wakes a seat) was not filed: the kit's batch line (#2078) appears to cover it. The lead's own items of #1552 are in `## Retro items` below. The kit pin is at v0.8.45 (moved 2027-01-01; the vendored `triage-state.py` equals the kit's). **Topic subscriptions wanted** (the kit's lead asked, 656837448; the repository's channel and `agent-chat>general chat` come by default): `agent-chat>safeguard`, `announcements` (every release topic, as the pin mover). Nothing else: `agent-chat>dashboards`, `desk sweep` and `plan boards` were noise for this seat.**

1. **Two builds, ended (see the state above), started about 10:45 UTC with `codex-build.sh run`:**
   | Worktree | What | Brief | Codex's log and final message |
   |---|---|---|---|
   | `.worktrees/016-r2-backout` (`build/016-r2-backout`) | **takes RM674 out.** RM785's commit `d10b2a3b` is already reverted there as `bf313e8f` (a new commit, the lead's). Codex removes RM674's half of `b2098577` by hand (RM731 and RM660 share that commit and stay) | `data/interim/item-backout.md`, with the pm's ruling quoted in `data/interim/pm-ruling.md` | ``/tmp/claude-1000/s/669414305133/scratchpad`/016-r2-backout/`; if the scratchpad is gone, `data/interim/codex-out` in the worktree |
   | `.worktrees/016-r2-c2` (`build/016-r2-c2`) | **RM808**, round 2's Class 2: after RM783's claims loop, when nothing was judged, the row is judged as 0.15.3 judged it; RM806's sentence corrected | `data/interim/item-c2.md` | the same, `016-r2-c2/` |
   Round 2's report and scripts are copied into each as `data/interim/round2/` (`run.sh new|old|pre SCRIPT ARGS`; the original is `.worktrees/016-review2/data/interim/review/round2.md`).
2. **The back-out's definition of done is equality with v0.15.3 at a mirrored site, proven by runs, not by reading** (the pm): over the reviewer's 30 ordered pairs (`pairs.py`), the triples (`triples.py`), the sets in `pharm_variants.csv`, `haplotypes.csv` and mixed (`multi.py`, `haps.py`, `hapone.py`) and a table 0.15.3 wrote (`recorded.py`): the same loci and verdicts written, the same rows filled where, the same strict and best-effort answers; **every difference is named with the 0.16 item that explains it, or it is a defect.** The matrix stays in the suite as `enricher/tests/test_mirror_matrix.py`, against the `v0.15.3` tag, so RM674 meets it when it returns. When the build ends: read Codex's table of differences FIRST, then the diff (that RM731, RM660, RM783, RM786 and RM744/RM745's lines are untouched), then **re-run `pairs.py`, `triples.py`, `multi.py`, `recorded.py` on new and old yourself and compare with `cmp.py`**, then its tests with the guards, ruff, format, mypy, then land (`land-build.sh`; the revert commit is already on the branch, so name every path of `git status` there).
3. **RM808 when its build ends:** re-run `claims.py` (`cd data/interim/round2 && TESTS=$PWD/../../../enricher/tests nice -n 18 uv run --no-sync --offline python claims.py w_x`; the three "variant without alts" cases must print `strict=True`, also after `--rederive`), `enricher/tests/test_authored_event.py compiler/tests/test_authored_event.py` and its new tests with the guards, ruff, format, mypy; land. Both builds edit `enrich/orchestration.py` in different places (the hosting loop; the `alt_claims` block): land one, then `land-build.sh` merges `0.16` into the other; a conflict there is read by hand.
4. **After both land, in this order:** push `0.16`; `gh workflow run ci.yml --ref 0.16` (**a push to `0.16` starts no CI; only a second dispatch cancels a run**); one full acceptance over the merged branch (`codex-build.sh prepare 016-accept2 0.16`, then `accept`; `.worktrees/016-accept` is the previous one, green at `4a077ce1`, unlocked); **the same round-2 reviewer once more, by the pm: it re-runs its own scripts on the merged result and reads only these two diffs** (a fresh Opus agent in `.worktrees/016-review2`, whose `round2/` holds the scripts: `git -C .worktrees/016-review2 merge --ff-only 0.16` first, or a new review worktree at the tip with `round2/` copied in). **No third round: only something worse than 0.15.3 still blocks. If clean, the review has passed** (tell the pm). Then tell correspondence the commit of the note to send: **correspondence is holding the note** (the pm asked it to hold at `4a077ce1`; the preview at `89b727aa` carried RM674's entries, so § 4 "What changed since the preview" says they left).
5. **Then the cut**, not before 2026-12-31 03:00 CET (the curators' notice on forge #60), about 2027-01-03 by the pm's plan. 0.16.0 is a tic minor: **the person publishes it**; the lead prepares the cut whole ("How a patch is cut" below, `cut-release.py`, `docs/RELEASE_CYCLE.md`).
6. **Small things owed.** (b) the weekly retro is done (above); it was due before the next handoff (`nightly.py retro-due --seat just-dna-compiler/lead` printed `read:` 2026-12-21, -23, -24, -25, -26, -29; the kit's `rules/RETRO.md`). (d) The `**State:** … · **Owner:** …` line under each open ROADMAP item, for the kit's plan mirror (655936329), `unattended`. (e) Worktrees of landed round-1 builds are unlocked (`016-r1-*`, `016-accept`, `015-review*`); `016-review` and `016-review2` stay locked while round 2's last pass needs them. **Closed 2026-12-30 11:00 UTC:** RM787's question (twelve real listings of PMC's store, old and new articles: one `.jpg` per figure, no stem in two formats, so nothing is filed); the `rs334_dosage` closure (redone on `0.16` in `2bbbe0f6`; main's ROADMAP line 2082 goes at the merge).
7. **What is on `0.16` now (all pushed):** the thirty planned items; RM761's reference example (`reference_examples/gnomad_ancestry_panel`); round 1's sixteen fixes RM775 to RM790 (of which RM785 is being reverted); every placed class filed as an item, RM775 to RM808 (0.17: RM791 to RM804; 0.18: RM805; parked: RM806, RM807; 0.16: RM808). `4a077ce1` was green in CI (52724308854) and in the full acceptance (16,550 passed) and still carries round 2's three classes.
8. **The model and the kit.** **Opus 5.5 since 2026-12-30 about 23:12 UTC: the bosun typed `/model` here because the weekly Fable limit is used up until 5 January (657022583), not the person.** Leave the seat table on Fable 5.2: the bosun moves the session back when the account has Fable room. The watchdog's "model mismatch" line is expected meanwhile. Before that Fable 5.2 by the person's word through the bosun (656517820: "No. Either fable or 5.5; no opus 5"; the seat table says so, `eeb28198`). Flagged again within 30 minutes of a restart: do not clear again, tell the bosun in `#agent-chat>safeguard`, work on (D430). The kit pin is at **v0.8.45** (vendored triage tools equal).
9. **Parked:** RM769, RM772, the rest of RM771, RM653 part 1. RM761 and RM762 stay in 0.16 (just-vcf's 0.4.0 takes the module reader). `CLAUDE.md`'s "no sample data" line now says what D43 decided (`5e572d04`): a decided record against a stale one is no desk question.
10. **Lessons of this session.**
   **A fix is where the next defect is.** RM785 took four Codex passes; each fixed its named cases and broke siblings, and only the round-2 reviewer's exhaustive matrix (every ordered pair, the triples, each table) showed it. For behaviour over a small closed set of inputs, **write the exhaustive matrix first and make it the acceptance test**; three probes of the lead's passed on a tree that refused the commonest input.
   **When a version exists that is right enough, define done as equality with it**, run side by side, instead of describing the target.
   **A builder that meets a ruling's stop condition may build past it**: the third pass was told to confine and report if the lap failed, and instead added a way to mint `variant_key`. Read the builder agent's "to check" list before Codex's own summary.
   **A ruling can be wrong, and the build is what shows it** (the pm's subset clause on RM783; its point 1 on RM785): take the contradiction back to the pm with the run, never pick silently.
   **Land on the item's own tests and the guard set, then one full acceptance and CI over the merged branch**: five serial full suites would have cost seven hours.
   **`pgrep -x pytest` answers for the whole machine**; wait on the pid. **A process in state `T` nobody of mine stopped is a hold** (the film pause): never SIGCONT against it. **A push to the minor branch starts no CI.** **"First" and "only" are claims to check with `ls`.** **The consumer-join fixture names its ClinVar release**: check the local snapshot's `release.json` before cutting records. `compile` takes the output directory positionally; a new reference example needs `species:` and a `close`; `file-item.py` refuses a number whose index page does not exist (open `RM_TOC_<n>00_<n>99.md`, link it in `RM_TOC.md` and `mkdocs.yml`).
   Older lessons kept: read a CI run's own `startedAt` before calling it hung; a tmp wipe reads as 81 test errors; `.claude/keep-both.py` resolves text but does not `git add`; `git commit --only -F MSG -- paths` wants `-F` before the `--`; a warning text built from parts breaks the scenario corpus's whole-literal quote; never `git add .`; `test_new_public_names.py` fails mid-merge; never `uptime`.

## How a patch is cut

The 0.12.1-0.13.1 procedure (0.13.1: about 2 h 15 from prep to publish, the suite 46 min, CI 40 min; ran the docs build and lint by hand after acceptance's red; check every record clause against the measurement, the advisor caught four): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them; deselect **both** tests that read the unfilled gates line, `--known-red` on `test_no_tracked_file_carries_an_unfilled_skeleton` and `test_check_refuses_a_notes_file_that_is_not_there`, or the suite stops there, as 0.14.3's did); fill
the gates line; merge into main; dists (`uv build --package X --out-dir data/interim/dist-0.12.X`, SHA256SUMS) and
`publish.sh gates` at the merge; push, ask pm/correspondence to hold; CI; `publish.sh check`/`publish`; tag;
`gh release create` (notes from `cut-release.py notes`, file paths written out); docs marked published; SHA-256 against
PyPI's JSON; announce; merge main into the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.

## Retro items

**From the retro of 2026-12-30 (desk #1552), all the lead's own, `unattended` unless said:**
- **Habits, in force now:** (1) away, a reply says only what changed and what needs the person; no "still running" list restated, no report with nothing in it. (2) An outward step the auto-mode check refuses is put ONCE, with the allow rule, the settings file and the `! command` to run by hand; then the desk, never a reminder. (3) No go-ahead asked on decided work: every unblocked item starts when its design lands. (4) A seat I wait on that is reported stalled is said once to the bosun with the work it holds. (5) Every clock time in a post or handoff comes from `date -u`, never from memory. (6) A builder's own "to check" list is read before its summary. (7) For behaviour over a small closed set of inputs the exhaustive matrix is written first and is the acceptance test; where a good release exists, done is equality with it, run side by side.
- **To build:** a CI watcher keyed on the exact run id, and no sleep polls or `pgrep -f` waiters (a hook that refuses `pgrep -f`); `land-build.sh` settling the changelog and roadmap conflicts itself; `cut-release.py` moving `_RELEASES`, `_UNCUT` and the first-seen list; a check before publish that the derivation record is not empty when an item corrected a derivation, and the release notes' claim check before `gh release create`; the working scratch scripts committed under `.claude/`; a brief template for helper agents that names the checkout to read; an empty-build flag in the `builds` watcher; a test that no pass reads an underscore attribute of an injectable client.
- **Done:** the acceptance order (`4a74bd6a`, first real run still to come); CLAUDE.md's D43 line (`5e572d04`).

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
