# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-27 06:45 UTC; previously 2026-12-27 05:35 UTC; previously 2026-12-27 04:21 UTC; previously 2026-12-27 03:18 UTC; previously 2026-12-27 01:57 UTC; previously 2026-12-27 01:27 UTC; previously 2026-12-27 00:33 UTC; previously 2026-12-26 23:35 UTC; previously 19:25 UTC; previously 04:05 UTC; previously 03:30 UTC; previously 03:05 UTC; previously 02:25 UTC; previously 01:42 UTC; previously 01:37 UTC; previously 01:29 UTC; previously 01:20 UTC; previously 01:07 UTC; previously 2026-12-25 23:45 UTC; previously 21:30 UTC; previously 20:18 UTC; previously 18:08 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**Update 2026-12-27 06:30 UTC (unattended).** 0.15.0 acceptance running on cec153f3 (watcher in this session). **0.15.1 = RM753 + RM754** (the pm, 655433345, high: phenytoin's HLA-B advice dropped): one Codex build in `.worktrees/0151-cpic` (branch build/0151-cpic off cut/0.15.0 + main merged at 098720f1; out `/tmp/claude-1000/s/308252275554/scratchpad/out/0151-cpic`). Land after 0.15.0 merges into main; then cut 0.15.1 (D3) and rebuild + republish `cpic` on the pm's sign-off. At the cut's merge into main: ROADMAP_0_16 takes the cut's side (pm re-adds its table rows), RM_TOC_700_799 puts RM753/RM754 rows under Open, before Shipped. RM723's residual body ready in `/tmp/claude-1000/s/308252275554/scratchpad/rm723-residual.md`.

**Update 2026-12-27 06:20 UTC (before a reset; the handoff carries the steps whole).** Acceptance still running on cec153f3. The pm **signed RM724 off** (655432376: re-staged published bytes, 7 files; correct the entry: the dataset stated nothing) and sized CPIC's `implications` string a patch after 0.15.0 (655432385; correspondence files it); **file RM723's `--use` gap as its residual** (a minor, 0.16, low) on the cut after acceptance.

**Update 2026-12-27 06:15 UTC (unattended).** 0.15.0 cut, step 4 of 6: **acceptance running** on `cut/0.15.0` at cec153f3 (`sh .claude/codex-build.sh accept-wait cut-0.15.0`; log `.worktrees/cut-0.15.0/data/interim/accept.out`). Done on the cut: records (c695ebf6), two reference wording fixes (9b45adc0), docs pass merged (1c15e59e), COMPILING's version (8935a23c), close of 42 items (e9e5b3ee), CHANGELOG fills but the gates line (cec153f3); coverage 49/49, strict docs build green. After acceptance: gates line, merge `--no-ff` into main, dists, `publish.sh gates`, push, CI, publish (D3), annotated tag, release. **Staged for after the publish**: `mitomap` rebuilt at 0.15.0 in `.worktrees/cut-0.15.0/data/repro/mitomap-0.15.0` (mitomap_2026-12-03+2026-11-03, dry run 5 files = the pm's standing yes 655082240): `mitomap publish <dir>`. RM724: the `cpic` card on the **published** bytes (`data/repro/cpic-published`, revision 2087774c; dry run 7 files), sign-off asked of the pm (655432047, wait:). The live cpic repo has no README at all. **A 0.15.0 cpic rebuild fails**: CPIC now returns `implications` as a string on 513 rows, refused by RM646's validator (in 0.14.4 too); sent to correspondence as an upstream symptom (655431919).

**Update 2026-12-27 06:05 UTC (unattended).** 0.15.0 cut, step 2 of 6. Done: sweep re-run measured zero (28/28 on every axis); docs pass committed on build/015-docs (cd8afcad, 23c643d6; agent 2's report condensed in `/tmp/claude-1000/s/166399042770/scratchpad/docs-pass-report-2.md`). Uncommitted in `.worktrees/cut-0.15.0`, tests running: `RELEASE_RECORDS["0.15.0"]` (measured zero), `DERIVATION_RECORDS["0.15.0"]` (resolution.csv RM699/RM700/RM701/RM747, gwas_summary_stats.csv RM695) + enricher `_RELEASES` (15, 0), INTEGRATION_0_15's L1 row (`cache rebuild --dry-run --publish`, not `cache status`) and the sv_extents "verbatim" wording (COMPILER, INTEGRATION). Agent 1's defects 2 and 3 are by design (SCHEMAS: derived tables out of `inputs[]`; a non-human taxon is in the signature). **The handoff's `close` list was ten short**: use RM282,RM285,RM309,RM675,RM680,RM682,RM686-RM693,RM695-RM711,RM713-RM719,RM721,RM723,RM727,RM728 (RM724, RM747 stay open). Next: commit the records, merge build/015-docs (index/CONSUMING conflicts: agents' text, `history/INTEGRATION_0_14.md`; CONSUMING's 0.15 bullet loses "a preview"), COMPILING:526 compiler_version, then close.

**Update 2026-12-27 06:45 UTC (before a reset; the handoff of this time carries the steps whole).** **The 0.15.0 cut** is in `.worktrees/cut-0.15.0` (locked, `cut/0.15.0`, unpushed): prep, INTEGRATION_0_15 complete with § 4, INTEGRATION_0_14 archived, RM688's residuals filed as RM751/RM752 (on main, 48ec8bb6). Running: the release sweep's re-run (`data/interim/sweep-0.15.0/`; the first measured zero but for my own README edit racing it) and the docs pass's second agent (CONSUMING, ENRICHING) in `.worktrees/015-docs`; the first agent's report is in `/tmp/claude-1000/s/166399042770/scratchpad/docs-pass-report-1.md`. Next: docs pass landed into the cut, release and derivation records, `close`, CHANGELOG entry, acceptance, merge, publish (D3), annotated tag, RM724's card and the mitomap republish.

**Update 2026-12-27 05:35 UTC (unattended).** **0.15 full acceptance green** on c71c0f52 (suite, lint, format, keytypes, mypy, strict docs). INTEGRATION_0_15 § 1 gained L1's and R2-1's behaviour rows (0d3078e2, pushed). **RM723 landed** into 0.15 at eaf200f2 (a43ed1a0; not pushed until its guards + compiler suite log is green, `/tmp/claude-1000/s/166399042770/scratchpad/land-rm723.log`); cyp2d6_structural now compiles `commercial_use=true`; its two doc residuals fixed at landing. **0.15 docs pass** (RELEASE_CYCLE step 8) running: two Opus subagents in `.worktrees/015-docs` (locked; brief `/tmp/claude-1000/s/166399042770/scratchpad/docs-pass-brief.md`), GETTING_STARTED+COMPILING+index and CONSUMING+ENRICHING; read their diffs, commit on build/015-docs, land. Then the cut: § 4 "What changed since the preview" drafted in `/tmp/claude-1000/s/166399042770/scratchpad/since-preview.md` (fill RM723's line), `archive-note 0.14`, prep, sweep/RELEASE_RECORDS, DERIVATION_RECORDS, close, coverage, acceptance, gates line, merge, dists, gates, CI, publish (D3), annotated tag, release, RM724 card + mitomap republish. Kit v0.8.22 held for the batch of 2026-12-28 05:16 CET.

**Update 2026-12-27 04:21 UTC (before a reset; the handoff of this time carries the steps whole).** **0.15 full acceptance** running on `.worktrees/015` at c71c0f52 (started ~03:20 UTC; flaky batch green first). **RM723** building in `.worktrees/015-rm723` (Codex, since 03:27 UTC): read, land, then the compiler suite again. Then the 0.15 cut (D3; the pm closed round 2, 655413039). Kit pin v0.8.21. `.worktrees/cut-0.14.4` unlocked (landed). **Habit:** a version tag is annotated (`git tag -a`); v0.14.4 went out lightweight.

**Update 2026-12-27 03:18 UTC (unattended).** **0.14.4 published** (PyPI 02:43 UTC under D3; tag `v0.14.4` on 7d41e73b, **lightweight**, unlike v0.14.1–3: replacing it is a force push of a tag, the person's word; release notes filled; SHA-256 match; docs marked ddb39a45; announced 655398101, correspondence's hold ended). CI's ruff job failed once on the Atlas proto fetch (503) and passed on a rerun. Main merged into 0.15 at 7f2c4bb4 (versions: format 0.15.0, compiler/enricher 0.14.4). **0.15 round 2 all landed and pushed:** R2-1 cbccd006, R2-2 b95f9105 (every human-only CLI command probed on the dog example: each refuses through `_EnricherGroup`), RM747 symbolic half 81cd2912 (bound ALT list sorted, D5; RM730's tests moved to the new key), its field description c71c0f52; RM747's Built paragraph on main af6c0e21; pm told 655403377. **Next:** D40's flaky batch on 0.15 (running), then the full acceptance `codex-build.sh accept 015`, then RM723, then the 0.15 cut (INTEGRATION_0_15 'What changed since the preview' gains round 2 and RM747; Codex flagged L1's `.env` lookups as missing from it: check at the cut). Kit pin: v0.8.21 is out; move in the 04:15 UTC batch.

**Update 2026-12-27 01:57 UTC (unattended).** **0.14.4:** acceptance's one red was RM729's `**Residuals** none.` (full stop), fixed with the gates line (96059137); lint, format, keytypes, mypy, strict docs green by hand; merged into main at 7d41e73b and pushed; dists in `data/interim/dist-0.14.4` (SHA256SUMS); `publish.sh gates` running detached (log in this session's scratchpad `pubgates.log`); CI run 52041074358. Next: `publish.sh check`/`publish 0.14.4 data/interim/dist-0.14.4 7d41e73b<full>`, tag, release (no assets), docs marked published, SHA-256 vs PyPI, announce, end correspondence's hold, merge main into 0.15 (INTEGRATION_0_15's versions paragraph). **0.15 round 2:** R2-1 landed cbccd006, R2-2 landed b95f9105 (its guard + species tests running, push behind them); RM747 still building.

**Update 2026-12-27 01:27 UTC (before a reset; the handoff of this time carries the steps whole).** **0.14.4** cut in acceptance (`.worktrees/cut-0.14.4`, `cut/0.14.4` at 21b41632, unpushed; measured zero; started 00:33 UTC); then gates line, merge, dists, gates, CI, publish (D3), tag, release, announce, end correspondence's hold, merge main into 0.15 (fix INTEGRATION_0_15's versions paragraph). **0.15 round 2** placed by the pm (03bc99dd): three Codex builds since 01:16 UTC (`015-r2a` R2-1, `015-r2s` R2-2, `015-rm747` symbolic half); land one at a time. The audit passes once they are merged with tests, read, and the full suite is green: then RM723, then the 0.15 cut and its publish (D3, no further word). Small round-2 items done (c3c530a0, 057a936f, ef53d686; sizes 0b54d7c6).

**Update 2026-12-27 00:33 UTC (unattended).** **0.15:** r1b (7884dbd7, its landing fix 172e016b: RM29's fixed-point test hashed two compiled dirs), r1s (6df1af26), r1l (02c77dbf, docstring ad63f688) landed and pushed; CONSUMING's 0.14 workaround withholds on one-sided contexts (b719156f). Round 1's seven fixes are all on 0.15. **main:** RM748–RM750 filed (5889a17a, the builds' residuals; r1s's are RM741's), RM730's heading without `<>` (4aa576fd). **0.14.4 cut** in `.worktrees/cut-0.14.4` (locked, `cut/0.14.4` at 21b41632; measured zero, `data/interim/sweep-0.14.4`); acceptance running (both gates-line tests deselected). Correspondence holds main (655376246) until published. **Next:** gates line, merge into main, dists + `publish.sh gates`, CI, publish (D3), tag, release, announce, tell correspondence, merge main into 0.15; then 0.15 round 2 + full acceptance, INTEGRATION_0_15's enricher version (0.14.2 → current) and "What changed since the preview", RM723, the cut. **The /data disk loses writes** (sysadmin 655365681): nothing of this seat's is there (cache base /just-dna-cache on root, uv cache /cache/uv, 95 % full). **Habit broken and kept:** 7884dbd7 was pushed by a `tail; git push` chain before its test run ended; push only behind a log check.

**Update 2026-12-26 23:35 UTC (before a reset; the handoff of this time carries the steps whole).** All seven builds ended. **Landed:** 0.15 GWAS A (b877460d) and B1-a (2bc64270, its CPIC gate met: identical ambiguities on six drafts), pushed; main RM730 (ecf770fd), RM729 (2aa0f7f7), RM732 part 1 (d66d409f), pushed; RM747 filed (RM730's residual, for the pm). **Next:** land 015-r1b, 015-r1s, 015-r1l one at a time; file or fix the builds' residuals (handoff § 2: CONSUMING.md's 0.14 workaround text, three dead doc anchors RM730/RM84/RM16, `lookup_loci` docstring, items for `spec_tables`' GRCh38 fallback, `~/` in lane overrides, the phase/identical warning words); cut 0.14.4 (all three packages; release record `_correction("resolution.csv", "RM730")`); merge main into 0.15; round 2 + full acceptance; RM723; the 0.15 cut.

**Update 2026-12-26 19:50 UTC.** **The seven builds were paused 19:45–22:58 UTC** (SIGSTOP, 103 processes; resumed on the hold's release, 655362246; agents' CPUs now 0-5,8-13, thread pools sized to 6 physical cores) on october-mx/sysadmin's 655330611 for the person (their film lags): resume on their or the sysadmin's word with `python3 <scratchpad>/pause-builds.py cont 15489 15565 15566 15758 15846 15876 16582`. The 14 deferred classes are filed: RM733–RM746 (b730608d; RM733–RM735 rode in the pm's 94bf5a4b). RM732 part 1 (a sentence: empty `ancestry` is not stated as one superpopulation) goes into 0.14.4 by hand, so all three packages move in 0.14.4. B1-a baseline in `<scratchpad>/measure/base` (`cpic-measure.sh TREE LABEL`, `amb-summary.py`): slco1b1 phase 7 + open 6, cyp2c19 open 4, hfe phase 1.

**Update 2026-12-26 19:25 UTC (the person back).** The pm placed round 1 (82bde4fb, 655327515) and sized RM729/RM730 (a patch on main, merged into 0.15; RM730 the same-length arm only). D24 is met. **Seven Codex builds since 19:14 UTC** (scratchpad `/tmp/claude-1000/-sources-just-dna-compiler/af32d396-f4ff-481d-8046-3e3d1927daa4/scratchpad`: items/, launch.sh, out/NAME, after-land.sh): on 0.15 `015-r1a` (B1-a), `015-r1b` (B1-b + C2 + C3 text), `015-r1s` (species 1), `015-r1g` (GWAS A: `no_study`, `refused`), `015-r1l` (lanes L1); on main `0144-rm729`, `0144-rm730` (0.14.4, D3). **At landing:** B1-a's CPIC counts measured by me (the pm's gate; a move goes back to it); r1s/r1g/r1l share ENRICHER.md, emitted_texts and INTEGRATION_0_15, so land one at a time, merging 0.15 into the next first; L1 makes RM710's sentence true again: reread what cde4a1c9 corrected (L3.3) and restore it if it now holds. Then round 2 (one reviewer, `4cb0af04..` the candidate) beside the full acceptance, then RM723, then the cut. Add round 1's fixes (GWAS A's two members) to INTEGRATION_0_15's "What changed since the preview". ETA to the pm: fixes landed 2026-12-27. A subagent files the 14 deferred classes as items (8 for the patch after 0.15.0, 6 for 0.16). Kit pin v0.8.14; v0.8.15–19 held for the batch of 2026-12-27 05:15 CET.

**Update 2026-12-26 04:05 UTC (unattended).** Kit pin v0.8.14 (an emergency rollback release, moved 04:55 UTC; vendored triage tools equal the kit's). Still waiting on the pm; nothing else unblocked.

**Update 2026-12-26 03:30 UTC (unattended).** **0.14.3 closed out**: announced (655175481, pm and correspondence; main reopened for correspondence), main merged into 0.15 at 4f2995ab and pushed (clinpgx.py: 0.15's `bases_by_annotation` kept, main's dead `by_category`/`by_triple` locals dropped; guards and touched tests 1241 passed, mypy green). `.worktrees/cut-0143` unlocked. **Waiting on the pm** (stalled on a usage limit): round 1's placements (four reports + RM724's public surface, 655159727), RM729 and RM730 sizing. Nothing else is unblocked: RM723 stays last before the cut. When the pm places, build each blocker, then round 2 on the merged candidate.

**Update 2026-12-26 03:05 UTC (unattended).** **0.14.3 published** (PyPI, the lead under D3; tag `v0.14.3` on d7e6b036; [release](https://github.com/dna-seq/just-dna-compiler/releases/tag/v0.14.3), notes only, as 0.14.2; SHA-256 match; docs marked published). Next: announce, tell correspondence it may push, merge main into 0.15. **The release assets:** `gh release create` with the dists attached is refused by the forge gate (it scans their source for URL paths): attach none.

**Update 2026-12-26 02:25 UTC (unattended).** **0.14.3 merged into main at d7e6b036 and pushed** (acceptance at 1ea89961: 14671 passed, the gates-line tests red as known; ruff, format, key gate, mypy, strict docs green by hand; gates line 9487f65a; cache-lane gates passed at d7e6b036; dists in `data/interim/dist-0.14.3` with SHA256SUMS and notes `v0.14.3-notes.md`, checked). Correspondence's held d7329ace/e78f238d went with the merge (told, 655167184). **CI run 51881911112** on d7e6b036: when green, advisor, then `publish.sh check`/`publish 0.14.3 data/interim/dist-0.14.3 d7e6b0363ca730ea8d5903a275fc311c13be25c9`, tag, `gh release create`, after-publish docs line, SHA-256 vs PyPI, announce, tell correspondence, merge main into 0.15. **cde4a1c9 pushed on 0.15** (strict docs green; pm told 655168029). New: RM730 (S282, `<DEL:n>` reads undecided; correspondence, for the pm to size).

**Update 2026-12-26 01:42 UTC (unattended, before a reset).** 0.15 holds one unpushed lead commit, cde4a1c9 (round 1's L3 doc corrections; strict docs build, then push, then tell the pm). The handoff of this time carries the 0.14.3 steps whole. **Earlier, 01:29 UTC:** Round 1's four reports are all with the pm (lanes 655155182, addendum 655155792: L1 proposed for 0.15 by RM719's precedent, L3 docs before the cut, L4 = RM727); the pm is stalled on a usage limit. **RM727 and RM724 landed** in 0.15 (22089f79, pushed; guards + publish tests 1253 passed, strict docs green). RM724's card is keyed on `table_terms`; its cut steps (read the live card, rebuild with 0.15.0, the pm's D41 sign-off on the dry run, upload) stay open in the item. Desk #1325 closed with no words; option 1 stands. RM723 stays last before the cut (pm). This session's scratchpad holds launch.sh, after-land.sh (with `test_could_not_ask.py`), out/rm724. **0.14.3 cut in acceptance** (`.worktrees/cut-0143`, locked, branch `cut/0.14.3` at 1ea89961, enricher alone; known red: `test_cut_release.py::test_no_tracked_file_carries_an_unfilled_skeleton`, the gates line). Correspondence asked to hold main (655159742). Then: fill the gates line, merge into main, dists + `publish.sh gates` at the merge (diff the enricher wheel/sdist file lists against 0.14.2's for RM726's stubs), CI, publish, tag, release, announce, merge main into 0.15. Kit pin v0.8.10 (moved 01:35 UTC). Then build what the pm places from round 1. **At the 0.15 cut, also**: INTEGRATION_0_15's "What changed since the preview" (RM728, RM727, RM724 landed after 11806eca) and `cut-release.py coverage 0.15.0` again.

**Update 2026-12-26 01:07 UTC.** **0.15** (origin/0.15 af3efd31): acceptance green on 4cb0af04 (15,154); since then RM728 landed (ddefb770) and one INTEGRATION line (af3efd31). **Review round 1** on 4cb0af04, four Opus reviewers, reports in `.worktrees/015-review/data/interim/review/` (locked worktree): format, species, gwas **sent to the pm** (655152731, 655152982, 655153484; proposed B1-a RM708 context groups, B1-b `signature` on an unreadable yaml, B1 species leftover sidecars (already 0.14.2), B3 RM691's unread-reason scopes); **lanes.md still to come**: when it lands, send its classes to the pm the same way. The pm places; it was stalled on a usage limit at ~01:00 UTC. Then build the blockers it places. **RM727 building** (`.worktrees/015-rm727`, Codex, out in the scratchpad's `out/rm727`): read, land into 015. Then RM723 (re-draft the four CPIC examples, `cyp2d6_structural` first) and RM724's card text, both 0.15. **main for 0.14.3**: RM726 (fb8df4d0), RM725 (4a582f9f) and correspondence's S280 landed; cut 0.14.3 by "How a patch is cut" (D3 publish) when ready, ETA 2026-12-30. Kit pin v0.8.9. `codex-build.sh prepare` now flocks .worktrees (56a113c4). Add `test_could_not_ask.py` to the landing guards.

**Update 2026-12-25 ~23:45 UTC: 0.14.2 published** (PyPI 2026-12-25 23:23 UTC, the lead under D3; tag `v0.14.2` on
00ebe0a9; GitHub release; SHA-256 match; docs marked published, a6635d5a). Main merged into 0.15 at b7712a62 (RM712
and RM703 combined in `clinpgx.py`'s index loop; format stays 0.15.0; mypy and 1291 targeted tests green). Kit pin
v0.8.8. Disk: 186 landed worktrees' `.venv`/`.mypy_cache` deleted (root 49 → 116 GB free); the worktrees stay for
the person. **Next: 0.15's flaky batch (D40), then the full acceptance, then the review rounds.** RM723/RM724 text by
2026-12-28 (0.15), RM725 for the patch after 0.14.2 by 2026-12-30, RM727/RM728 placed in 0.15 by the pm (S279).
Answered correspondence for S279: RELEASE_RECORDS["0.15.0"] declares RM707/RM708/RM717 only if the cut's sweep moves
an axis; mitomap republished at the cut.

**State at 2026-12-25 ~21:30 UTC: unattended (the person away since ~05:00 UTC).** Scratchpads: builds and items in
`/tmp/claude-1000/s/922640753850/scratchpad` (items/ and items142/, launch.sh, launch142.sh, out/rmN, out142/rmN,
msgNNN.txt); `after-land.sh` (guards + tests on 015, now with the retry roster and split-table tests) in
`/tmp/claude-1000/s/751087056363/scratchpad`. The handoff of 21:30 UTC adds only what this lacks.

1. **0.14.1: published and closed.**
2. **0.15** (origin/0.15 11806eca): **every planned item has merged** (wave 5, then RM717 c9a592d7 and RM721 76307ab8 with
   the lead's landing fixes, see RM721's Residuals line). INTEGRATION_0_15 complete (37 of 37 by `cut-release.py
   coverage 0.15.0`); told the pm and correspondence (655108344) so the preview can go. 0.15 had a red guard since wave 5
   (retry roster, 2eec83af) and a format red (11806eca), both fixed. **Next: the flaky batch (D40,
   `.worktrees/015/data/interim/flaky-batch-015.txt`), then the full acceptance** (`sh .claude/codex-build.sh accept 015`,
   detached; it stops at the first red: run lint, format, keytypes, mypy and the strict docs build by hand after one).
   Then the review rounds (RELEASE_CYCLE § Minors). **At the cut:** rebuild `mitomap` with the enricher stating 0.15.0 and
   publish on the pm's standing yes (655082240: mitomap_2026-12-03+2026-11-03, 5 files, only `builder_version`/`built_at`
   may differ from the 19:16 UTC build in lanes-1225); RM724 (the `cpic` card) on the pm's sign-off; move **RM282, RM309,
   RM709** (canceled) to history. The cut waits on D24. New items for the pm to place: RM723, RM724 (RM721's), RM725 (RM712's).
3. **0.14.2** (ETA 2026-12-27; main 6a2ab08b): **RM720 (d067a86b), RM712 (621c23ff), RM643 (6a2ab08b) landed on main.
   RM681 and RM644 builds ended** (exit 0, `.worktrees/0142-rm681`, `0142-rm644`, reports in out142/): read, land, then
   cut 0.14.2 by "How a patch is cut" (a D3 publish; prep `--packages` all three when the release record changes).
   **RM644 touched `pyproject.toml`** (protoc pyi generation?): read that hunk first, and `uv lock` if a dependency moved.
   **RM681 adds two reference examples**: the whole compiler suite before its commit (a habit below).
   Landing: read the report and diff against the entry, targeted tests + guards at nice 18 `-n 4`, then
   `land-build.sh WT . MSGFILE PATHS...` for main (new files `git add -N`); it now exits 3 on a split INTEGRATION table.
   After 0.14.2 merges to main, merge main into 0.15.
3b. **Lane rebuilds, D41**: **published 2026-12-25** on the pm's yes (655042987): civic_01-Dec-2026, clinvar_gkm_2026-12-20,
   strchive_v2.31.0, and **clinvar_2026-12-21 at ~18:40 UTC** (citations rebuilt from the weekly VCV XML 2026-12-20,
   unanswered 1,094; 27 files; hub release.json checked; figures to the pm, 655068081). **mitomap_miss is unpublished**
   (the pm, 655082240: nothing to sign), so D41 does not cover its first upload: the person's, never this seat's. **`setsid` forks: `$!` is not the
   run's pid; write `$$` from inside `sh -c`.**
4. **Kit pin v0.8.7** (moved 2026-12-25 ~20:30 UTC; vendored triage tools unchanged; the session's reload comes when idle).
5. **Tooling to file:** (`file-item.py`'s reservation in the main checkout's RM_TOC is kit
   [#1940](https://github.com/winternewt/agent-seat-blueprints/issues/1940), filed 2026-12-25; meanwhile export `INDEX=<worktree>/docs/RM_TOC.md`); duckdb uncapped by the test thread cap; `cut-release.py` should move the
   release-records `_UNCUT` at a minor cut; CI's docs-site job fetching the AlphaGenome proto at install time (503 twice
   on 2026-12-25); the patch-release molecule should say "prep --packages all three when the release record changes"
   and "move each item still in ROADMAP.md to ROADMAP_HISTORY". B51 finding to agents-kit/builder: the GitHub release
   went out before the claims check (0.14.0). (`codex-build.sh run` now refuses an OUT inside the clone, 9ecf56ae.)
5b. **/just-dna-cache moves to /data** (october-mx/sysadmin 655092585; the lead said yes, switch after ~21:30 UTC or
   on the lead's word; a link keeps the path).
6. **Power cuts** (sysadmin 655012377): october shuts down Mon 2026-12-28 and Tue 2026-12-29, 07:50 to ~12:00 CET; no
   long run across those windows.
7. **Disk:** root 97 GB free at ~14:30; a build worktree is ~570 MB, its prepare ~4.5 min.

**The person's corrections today:** test thread pools at physical cores / workers / 2 (root conftest, d2e852ab);
a flaky batch before each full suite of a minor (D40). **Grants added today, as handed by the seat-builder:** the two
pending HF lanes (8d9f9d13) and 0.14.0's publish under D32 (b7afeb37).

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
