# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-22 08:12 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **0.12.0 published 2026-12-20** (the person; tag `v0.12.0` on 62f9664e); step 10 done, CI green on main since (6be71aa0).
- **0.12.1 PUBLISHED 2026-12-21 ~01:30 UTC** (the lead, under D3): tag `v0.12.1` on 6be71aa0, GitHub release, docs marked
  published (f289a96a). Eleven items: RM577-579, RM585, RM590-592, RM595-597, RM606, RM612's patch half. Record: a measured
  zero over 24 modules; RM577/578/596 declared in CHANGELOG and INTEGRATION_0_12 (a record declaration needs a moved
  axis, test_release_records). Worktrees unlocked for the person: rm577-579, rm585-595, rm590, rm591-597, rm596, rm606,
  rm612, 0121-cut. `build/rm606-field-013` (pushed) carries RM606's public field for the 0.13 line.
- **0.12.2 PUBLISHED 2026-12-22 ~04:55 UTC** (the lead, D3; the retry desk #912's default named passed the classifier):
  tag, GitHub release, docs marked (a2230ae6), files the tested ones by SHA-256, announced, pm and correspondence told,
  desk #912 withdrawn moot. Step 11 done: CI run 50980099252 on 4e92944d (holds a2230ae6) green, read 05:56 UTC.
- **0.12.3 MERGED INTO MAIN, CI RUNNING** (192a2c51, pushed 07:40 UTC; the cut branch `cut/0.12.3` 4f486196 holds
  the filled gates line). Acceptance on 82e0083f: 11261 passed, the two gates-line marker reds only; ruff, format, key
  types, strict docs green, run by hand (the acceptance stops at its first red: next cut, pass `--known-red` for the
  two marker tests). Dists in `data/interim/dist-0.12.3` (three pairs, SHA256SUMS), the 30 cache-lane gates passed at
  192a2c51 (GATES written). **CI run 51002430899** in progress; pm holds pushes to main (said "held"), correspondence
  asked (07:39 UTC, no answer yet). Next when CI is green: `.claude/publish.sh publish 0.12.3
  data/interim/dist-0.12.3 192a2c517fb8be82283f201941e095a4fc9b6a54`, tag `v0.12.3`, GitHub release, docs marked
  published (CHANGELOG gates line gains CI and the lane gates, INTEGRATION_0_12's 0.12.3 section), announce, tell pm and
  correspondence CI is read, then merge `correspondence/duckdb-2-lock`, then merge main into 0.13.
- **0.13 building** (the pm: 0.13 may start, RM544 typing last; 17 items in ROADMAP_0_13's row). Two Codex builds at a
  time; acceptance one at a time, shared with 0.12.3's. Launch: `codex-build.sh prepare NAME origin/0.13`, `brief WT ITEM
  CLASS=minor RELEASE=0.13 BRANCH=0.13 PARALLEL=2 ROADMAP=docs/ROADMAP.md DATE=$(date -u +%F)`, `run WT WT/data/interim/brief.md OUT`.
  - **On `origin/0.13`**: RM606's minor half (5a02c6b2) and main up to 9ef95f4e (merged 9a2f418a, pushed 07:13 UTC: every 0.12.3 patch, so RM611+RM615 are unblocked). The 0.12.3 cut itself merges in after it lands on main.
  - **RM613 LANDED** in 0.13 (10f4752e, pushed 07:25 UTC; touched tests 49 passed on the merge). Worktree `.worktrees/rm613` unlocked.
  - **RM616 minor half LANDED** in 0.13 (0153b4a3, pushed; accepted green). Worktree `.worktrees/rm616-013` unlocked.
  - **RM612 minor half LANDED** in 0.13 (1bfd82fd, pushed; accepted green, 11280 passed). Worktree unlocked.
  - **RM604 COMMITTED AND REVIEWED** (7b0849a1 on `build/rm604`, pushed; the commit message says "unreviewed", the
    review came after: 114 touched tests passed, ruff and the key type gate green, the strict xfail it removes proves the
    fix). Kept the column on every `studies.parquet` (all null where unused, apoe_klvs_meta 17,184 -> 23,447 bytes), as
    the pm's sizing allowed and as `proxy_loci` is written; rejected omitting it when all null (a schema that varies per
    module, unlike its sibling). INTEGRATION_0_13 already says the digest moves. Accept in turn.
  - **RM610 COMMITTED** (51f4815f on `build/rm610`, pushed; reviewed: `plan_only` stops before the first page, gates run in order, offline honoured; I replaced a CLI `assert`). Accept in turn.
  - **RM593 COMMITTED** (8a62a6ba on `build/rm593`, pushed; reviewed: `PositionalFill.ref_gaps` per row with reason,
    `haplotype_site_without_ref` per gene and reason, once; touched tests 62 passed). **Its two residuals are written in
    the entry as `to file`: file them as RMs (`.claude/file-item.py`) when it lands.** Accept in turn.
  - **RM601 REVIEWED** (c1796d02 on `build/rm601`, pushed; on `build/rm593`): nothing to change in the code; its S222
    round trips skipped everywhere (a `JUST_DNA_TEST_FASTA` nothing sets), now on a recorded CYP2C9 window in `assets/`,
    red on RM593's code, 11 passed. Its residual is `to file` in the entry. Land after RM593. Ensembl's FASTA on this
    machine fails NC_000010.11's digest (IUPAC as N): a FASTA-gated test wants the NCBI one under `grch38_reference/`.
  - **Acceptance queue, in order:** RM610 (running since 08:12 UTC, 0.13 merged in at ba7d9c7c) -> RM593 -> RM604 -> RM601 -> RM611+615 (ff4b5d9b, reviewed, pushed; RM615's residual `to file`: the `test_strand` mypy marker) -> RM605 (f3d13fa4).
  - **No Codex build running.** RM605 built (second run) and reviewed: f3d13fa4 on `build/rm605` (off `build/rm601`), pushed;
    217 touched and parity tests passed. Its two residuals are `to file` in its entry (the deprecated `ensembl_cache`
    fill after pre-flight; the RM604 overlap). RM611's premise was wrong (`append_partial_rows` never reports `differs`,
    RM562), so its `differs` is computed provider-side; its Built paragraph says why.
  - **Next builds (two slots free):** RM545 part 1 and RM624; write each item file from its entry (models:
    `/tmp/claude-1000/s/995698001159/scratchpad/rm605-item.md`, `rm611-615-item.md`; name every file the parity guards
    need, as `check_paths.py`, in the allowlist up front).
  - **Order after them**: RM545 p1, RM624, RM560-562 minor halves, RM544 last. Item files are
    to write (only RM610/613/616 had them). Each lands with its INTEGRATION_0_13 built section (D25 preview when the row is done).
- **0.12.3 gathers on main** (all patches since 5952e197): RM617 (merged a6b453fb), RM618 (7a6b731a), both built by
  Codex, accepted green, worktrees unlocked; and correspondence's own RM619 (compiler, 2a0ce6c6) and RM622 (enricher,
  c2846d3e), RM621 (compiler, b708f754); RM623 (enricher, eb02cf18, built by correspondence). Since 2026-12-22 also RM629 (both halves), RM631 (mine) and correspondence's S244 fix (fe88d003); RM626's fold half and RM627 sized patches by the pm (d7d2678c), not built yet. So 0.12.3 moves the compiler AND the enricher. 0.12.2 is out, so 0.12.3 is cut once RM626 and RM627 land; nothing urgent in it.
- **RM631 (high, patch, gnomAD's pathless "Multiple variants found") built by me** (dd9b1cfe, merged a5c18c3f,
  pushed 2026-12-22): candidate 1, a batch carrying it reroutes its null nodes through variant_search. 0.12.3 carries
  it; INTEGRATION_0_12's 0.12.3 section names it at the cut. Worktree `.worktrees/rm631` unlocked.
- **RM629 (high, patch, duckdb 2) is built whole on main**: half 1 by correspondence (5a4f4259, the lambdas and the
  `duckdb>=1.3.0` floor), halves 2-4 by me (2d9cd31a, merged ef5e15c6, pushed 2026-12-22): 2.0's untyped footer and
  corrupt-database errors are read failures again, remote.py's two hub reads too. Whole enricher suite green on 2.0.1
  and 1.5.6. So 0.12.3 carries RM629 and needs no `duckdb<2` cap. Worktrees `.worktrees/rm629` (merged) and
  `.worktrees/rm629-d2` (measuring copy, its diff duplicated in the commit) unlocked. ENRICHER.md's line for the new name
  came after (9864829e): the merge ran enricher/tests only, and the tier-reference guard is in schema/tests, so a
  patch adding a public name runs `schema/tests/test_new_public_names.py` before it lands. **The 2.0.1 lock
  (correspondence's `correspondence/duckdb-2-lock`, b103ae04, 2.0.1 green but that one test) is merged after 0.12.3 is
  on PyPI**, my call 2026-12-22: until then CI keeps exercising 1.5.6, which registry, module-creator and lite lock;
  rejected, merging now, which would leave CI blind to the version every consumer runs.
- **D25 (the consumers' preview beside the review rounds) is in RELEASE_CYCLE** (f2aba084, the pm's ask): 0.13 runs it (the pm decided 2026-12-21),
  so `INTEGRATION_0_13.md` is due when the last item of 0.13's row merges. Since ed2cfdd2 (the seat-builder's integration pattern, kit D366) the lead's priming names the integration-note duty: the note is drafted when the minor's branch opens, and where the preview ran the cut adds "What changed since the preview". **0.13 fast-forwarded to main and its draft reopened 2026-12-21 (7440c502, pushed)**: fill each item's section as it merges; the planned-surfaces list is replaced item by item.
- **How 0.12.1 was cut, for 0.12.2:** worktree `cut/0.12.X` off main; `cut-release.py prep`; sweep script
  `.worktrees/0121-cut/data/interim/sweep-0.12.1/sweep-run.sh` (change versions); record = measured zero unless a module
  moved, and off-corpus corrections go in the CHANGELOG, never `declared` on a still axis; DERIVATION_RECORDS entry and
  `_RELEASES`; relabel entries "for 0.12.X"; INTEGRATION_0_12 section; coverage; acceptance; **merge into main first,
  then build dists and run `publish.sh gates` in the main checkout at the merge commit** (CI runs on main only, and
  `publish.sh check` wants CI, gates and dists at one commit); ask pm/correspondence to hold pushes during CI; publish;
  tag; release; announce.
- **`/data` is failing (october-mx D22)**: keep writes small. **october shuts down again Wed 2026-12-23 08:50 CET**
  (07:50 UTC, a power cut until ~14:30): everything pushed, no long job, by 07:40 UTC.
- Landed build worktrees unlocked for the person: rm344, rm312-321, rm570, rm545p2, rm571, 012-cut, rm542, rm542-e1.

## Retro items

- **`keep-both.py` revives a built item's planned line, `unattended`, mine:** merging 0.13 into a build branch
  brings back the INTEGRATION_0_13 planned-surface lines the landed items deleted (RM613, RM616 each time, 2026-12-22).
  Until fixed, after each such merge grep the planned list for items already built and delete them by hand.

- **From the retro of 2026-12-20 ([desk #911](https://github.com/fogbank-isles/desk/issues/911), findings only), `unattended`, mine:**
  Done 2026-12-21: (1) de760df9, (2) heading part cb8b41cb (open: Built paragraphs under their own item, and foreign hunks before a by-path commit in the shared checkout, where 0.12.1's sweep happened, not in land-build), (3) 2a31c9ee, (5) b9b3fce6.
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
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.400 now (taken 2026-12-22, the pin in `.claude/settings.local.json`; vendored triage tools unchanged); after each move compare `.claude/`'s vendored triage tools with the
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
