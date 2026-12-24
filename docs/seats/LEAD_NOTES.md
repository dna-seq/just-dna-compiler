# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-25 00:05 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-24 ~17:50 UTC: the person's /batch is running** (plan: `~/.claude/plans/federated-beaming-wadler.md`).
The person is present (back at ~16:00). Their decision (via the pm, 654735000): "drop testing after each branch. Merge all,
no tests -> then full suite + fixes of the problems found"; then `/batch`: "build all unbuilt in parallel. Then merge wo
tests then test and build fixes in parallel, rinse repeat". Full forward: build in parallel, never serially.

- **0.14 tip 537133a5** (pushed): all eleven earlier builds merged untested (rm652, rm667, batch1 = rm642 rm665 rm663
  rm658 rm668 rm672 rm625, pgs, rm496, rm609, rm533; code conflicts resolved keep-both, named in each merge message).
- **Full run 1 over 537133a5 (18:13–19:30): 3 red of 13,744**, fixed on 0.14 in 8a9f223f (a shipped assert in
  pgx_draft; the private `_OverCap` rostered in ENRICHER). Lint, format, keytypes, mypy (with the `supplements` extra:
  `codex-build.sh` now syncs it, e6ab1d96) and the strict docs build green on 8a9f223f. **0.14 tip 50a31579** (+ the dog
  example via build/014-next). No acceptance running: merge reviewed branches straight into `.worktrees/014`, then
  start full run 2 once the wave-1 reviews have landed. Told correspondence the tip is untested (654765295); post when green.
- **Wave 1, building in parallel** (Codex, `data/interim/codex-out/014-rmN/`; `builds` watcher says each end): RM679
  (lite's species fixes, holds the cut), RM669, RM555, RM607, RM677, RM671 (live tests; the lead runs them with
  `JUST_DNA_NETWORK_TESTS=1` after merge). § 12 FGF5 dog example: an Opus subagent in `.worktrees/014-s12dog`.
  Per finished unit: an Opus review subagent (diff vs item, touched tests, commit), then merge untested into the
  **integration branch `build/014-next`** (`.worktrees/014-next`, off 537133a5), never into `.worktrees/014` while its
  acceptance runs; when the run ends, merge 014-next into 0.14 and start the next full run there.
  Merged in 014-next so far: § 12 dog example (4c229fc2). RM679: Opus review running. RM671: live run going in its tree
  (needs `uv sync --all-extras`: the supplements extra).
- **Wave 2 started ~19:10 UTC in parallel on the person's word ("Build the four rest in parallel with opus subagents"):
  Opus subagents in `.worktrees/014-rm608`, `014-rm609p`, `014-rm266`, `014-rm378`, each briefed from PT2 (on main,
  c58306b2), with seams for the unmerged RM607 (rm608) and RM669 (rm266) the lead wires at merge. RM378 merges only
  after the pm reads its code table (`014-rm378/data/interim/rm378-code-table.md`). RM607, RM555, RM669 (Codex, briefed
  from their entries before PT2): their PT2 differences are built on their own branches at review (PT2 §§ 1, 4, 5).
- **Merged since run 1:** RM679 (770ba139), RM684 (33d3dd48; its residuals filed RM685, RM686 on main, 9b09eec5),
  RM266 (21335023; **at RM669's merge wire `open_positions=[_OpenPosition(...)]` into both call sites**, validate.py
  `_diplotype_ambiguities(...)` and pipeline.py, from RM669's rows after the fill, refused rows left out).
  codex-build.sh now syncs the extras each worktree's own ci.yml names (e0401a29; main has none).
  Then RM677 (9d6b61fd), RM671 (7fc6ee96, green live 5 runs; residuals to file: no time-limit flag; two archives
  answering 200 non-ZIP), RM609's pass (78f07859). **D38** (the person): no database building here; RM683 is part 1
  only. **RM685 now 0.14 and holds the cut** (building, Opus, `.worktrees/014-rm685`; told to merge 0.14 in and
  test the RM683/RM684 interplay); RM686 is 0.15. RM683 part 1 merged (c14fcd78; its code conflict with RM684 in
  the enrich summary resolved by `_species_asked`, the RM684 reason empty when Ensembl's species was asked).
  **RM378 built (18a3d9d9, pushed), held for the pm's read of its code table** (asked 654797254): 64 closed error
  codes. At its merge, the walk (`compiler/tests/test_error_codes.py`) refuses every error site the sibling builds
  added without a code (RM669's two appends at least): give each a code in the fix round, send the pm that delta.
  A part-coded error channel raises a pydantic ValidationError (as RM131 for warnings), so run that test first.
  **The pm approved RM378 with changes (654797615)**; an Opus agent applies them on its branch; then merge, unseen again.
- **Merged 22:00–22:40 UTC:** RM607 (3fee0d78), RM608 (fba14297), RM555 (1e5eeb3e). **0.14 tip 1e5eeb3e.** RM608's seam
  onto RM607's reader: an Opus agent in `.worktrees/014-wire608`. **Lane builds owed for real, then the pm's sign-off to
  publish:** `cache rebuild --only gwas_catalog` (~200 MB; check contexts 2,405,441 and PT2 § 2's in-gene counts) and
  `gtex-eqtl build` (1.6 GB; the num_var recount over all 1,207,976 pairs; 97/36/38 of the 171 Longevity Map variants).
  **Both real lane builds running since ~22:50 UTC, detached, onto the data disk** (the root disk is 92 % full):
  `/data/just-dna-repro/014/{gwas_catalog,gtex_eqtl}.log`, last line `exit N`; output under `/data/just-dna-repro/014/`.
  RM685 merged (08341345). **main merged into 0.14 (e4e45ba6)**: PT2 now on 0.14; duplicated RM679/683/684/685 entries
  kept once (main's text + the built tail), TOC dups dropped.
- **Full run 2 over e4e45ba6 started ~23:20 UTC** (`.worktrees/014/data/interim/accept.out`). Do not merge into
  `.worktrees/014` while it runs: stage on `build/014-fix2` (`.worktrees/014-fix2`, ee72c3b2 so far: the two seam reds
  RM685's builder found) and on the branches still out (RM669's review, RM378's pm changes, `build/014-wire608`).
  When run 2 ends: merge those plus fix2, fix run 2's reds in parallel, full run 3.
  **fix2 now holds (1bcac10b, pushed):** the two seam reds, RM608 wired onto RM607 (b78285e5), RM609's runner, RM378
  with the pm's read (0ce1348b; 65 codes; the scaffold-as-contig_not_in_build call told to the pm, 654804152, merged
  as built unless they object) and RM679's site coded. RM378's walk is green on fix2. **Still out: RM669's review**
  (then wire RM266's `_OpenPosition` and code its `haplotype_position_defining_and_open` site). RM687 filed by
  correspondence (breed on StudyRow), the pm sizes.
  **RM608 built (547b9c95), held until RM607 lands**: then merge RM607, merge RM608, and point RM608's seam
  (`gwas_draft.open_gwas_lane`, `_ParquetLane`, `_LaneClient`, `GwasLane.pass_client`) at RM607's real reader
  (`_read_catalog`); reconcile `enrich_gwas(rsids=...)` (RM607's reviewer told to use RM608's exact signature). RM608's
  open decisions to check: it hands the pass every drawn rsID the module names (not only new stubs); `--max-variants`
  counts new stubs; a failure after the stubs commit still propagates (as mitomap_draft).
- **Reviews (Opus, each builds the PT2 differences on its branch):** RM679, RM669 (§ 5), RM677, RM607 (§ 1), RM555 (§ 4);
  RM671's live fix (article route green live; preprint route red "could not fetch", 28 min). **New 0.14 items building
  (Opus):** RM683 part 1 (animal rsIDs through Ensembl's own species, newest build only; does not hold the cut) and
  RM684 (the `fully_resolved` line's words), both sized by the pm in 654779731 before their entries said so.
- (Older line, kept for the facts:) **Wave 2 after wave 1 merges, briefed from the pm's PROPOSAL_0_14_PT2** (the person: "make a proposal for all unbuilt
  features into 0.14"; on main within the hour of 18:00): RM266 (after RM669; pairwise site compare, never expand),
  RM608 (after RM607; drafts variants.csv stubs, runs RM607's pass), RM609's pass (tabix range reads, stream fallback),
  RM378 last. **Plus an RM607 follow-up on its branch before RM608**: the lane keeps genomic-contexts.parquet reduced
  (the pm's fact 1, 654767745) **and the `gwas` pass takes an explicit list of rsIDs** (the drafter hands RM608's
  stubs to it; a stub alone makes `_module_subjects` raise; 654768972). RM266: an open-positions pair leaves `phase`
  and `identical` and is listed as `open`, its own sentence under `diplotype_phase_ambiguous`. RM609: licence from the
  live study's `terms_of_license`, unreadable withholds the study. **RM378 does not merge before the pm has read its
  code table.** If PT2 changes RM669 or RM555, build the difference on their branches.
- **Then:** green full run → RM671 live → tell the pm (two review rounds, D32 publish gates). RM678 (0.13.2) waits on
  `build/0132-rm678` (9fd95a71, reviewed, compiler suite green), landed on main after the loop.
- **Keep 20068926, 242dc246, 29e8eb90 reachable on origin until 0.14 is published** (the pm, D34): never delete
  build/014-rm652, build/014-rm667 or 0.14 on origin before then.
- Merge habit: `git -c merge.conflictStyle=diff3 merge --no-ff`, keep-both for CHANGELOG/ROADMAP/INTEGRATION, code by
  hand, commit with `--cleanup=strip -F` (a `--no-edit` after a conflict kept `# Conflicts:` lines in batch1's merges).
  Parallel `prepare` races on git config: run `prepare` one at a time.
- Daily line owed at the first turn after 2026-12-25 00:00 UTC. uv: `uv run --no-sync --offline`. Cache base `/just-dna-cache`.

## How a patch is cut

The 0.12.1-0.13.1 procedure (0.13.1: about 2 h 15 from prep to publish, the suite 46 min, CI 40 min; ran the docs build and lint by hand after acceptance's red; check every record clause against the measurement, the advisor caught four): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them); fill
the gates line; merge into main; dists (`uv build --package X --out-dir data/interim/dist-0.12.X`, SHA256SUMS) and
`publish.sh gates` at the merge; push, ask pm/correspondence to hold; CI; `publish.sh check`/`publish`; tag;
`gh release create` (notes from `cut-release.py notes`, file paths written out); docs marked published; SHA-256 against
PyPI's JSON; announce; merge main into the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.

## Retro items

- **`.claude/section-merge.py`, four defects an Opus reviewer found (2026-12-24), `unattended`, mine:** an edit to a
  section the other side deleted is dropped silently; a `#` line inside a code fence is taken for a heading; a missing
  final newline merges two sections onto one line; it crashes on a path that exists on one side only. Each fixed with a
  test that fails first.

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
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.412 since 2026-12-24 ~11:00 UTC (the pin in `.claude/settings.local.json`; vendored triage tools equal the kit's); after each move compare `.claude/`'s vendored triage tools with the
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
