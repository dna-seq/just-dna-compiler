# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-24 21:54 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-24 21:54 UTC: the person's /batch, round 2** (plan `~/.claude/plans/federated-beaming-wadler.md`). Their words:
"drop testing after each branch. Merge all, no tests -> then full suite + fixes of the problems found" (via the pm,
654735000); "/batch build all unbuilt in parallel. Then merge wo tests then test and build fixes in parallel, rinse
repeat"; "Build the four rest in parallel with opus subagents". Full forward: build in parallel. The person is away
(unattended since ~21:40 UTC); no question of the lead's waits on them.

- **0.14 tip e4e45ba6** (pushed): every 0.14 item built so far merged, plus main (PT2 on 0.14). Merged today after the
  first batch: the dog example, RM679, RM684, RM266, RM677, RM671 (live green), RM609's pass, RM683 part 1, RM685,
  RM607, RM608, RM555. Full run 1 (537133a5): 3 reds, fixed (8a9f223f).
- **Full run 2 over e4e45ba6 running** since 21:09 UTC (`.worktrees/014/data/interim/accept.out`; the `builds`
  watcher says its end). Do not merge into `.worktrees/014` while it runs.
- **Staged on `build/014-fix2`** (`.worktrees/014-fix2`, pushed 1bcac10b): two seam reds (RM683's committing pass,
  RM609's pass on the dog test), RM609's nothing-to-answer runner, RM608 wired onto RM607's reader (b78285e5, one
  reader), RM378 with the pm's read (0ce1348b; 65 codes; the scaffold-as-`contig_not_in_build` call told to the pm,
  654804152, merged as built unless they object), RM679's site coded `species_without_genome_build`.
  **In progress there:** an Opus agent resolving the merge of `build/014-rm669` (0eb22769, built from scratch by its
  reviewer: 53/21/5 as measured) — code conflicts in table_checks.py and validate.py — coding RM669's site
  `haplotype_position_defining_and_open`, and wiring RM266's open positions onto RM669's table at both call sites.
- **When run 2 ends:** merge `build/014-fix2` into 0.14, fix run 2's reds in parallel (Opus agents, one per cause,
  in fix worktrees), then full run 3. Loop until green.
- **Lanes, built for real tonight on /data** (`/data/just-dna-repro/014/`; the root disk is 92 % full):
  gwas_catalog (gwas_catalog_2026-11-19, 41 MB, PT2's in-gene counts exact) and gtex_eqtl (gtex_v8, 858 MB, num_var
  recount held on all 1,207,976 pairs). **The pm signed off both (654810342), each on one condition.** GTEx: the
  97/36/38 reproduction **matches** (`scratchpad/lmap_repro.py`, the pm's `longevity_loci.json` from the overlay's
  `pm/surveys` `rm555/`). Its upload (`cache rebuild --only gtex_eqtl --out /data/just-dna-repro/014pub --publish`,
  repo just-dna-seq/gtex_eqtl) **was refused by the auto-mode classifier**: rule gap filed with `@*tooling*`
  (654812313); waits on the person's allow or the rule. gwas_catalog: needs LICENSE.txt from GWAS_CATALOG_TERMS with
  `license_sha256` (Opus agent, `build/014-gwaslic`), then a rebuild with equal counts, then the same upload. Both: re-stamp
  `builder_version` from the 0.14.0 tree at the cut (rebuild or re-stamp). Upload with `cache rebuild --only <lane> --publish` or the lane's publish
  path, quoting the pm's yes; then a fresh `cache pull --only <lane>`.
- **When green:** tell correspondence the tip is green for lite (242dc246 stops being their start; told it is
  untested, 654765295), tell the pm (two review rounds, then D32: the lead publishes 0.14 once cut+audit pass).
- **D39 (the person, via the pm: "expedite 0.14, be picky on triage, offload bugfixing to 0.15 in favor of early 0.14
  release"): 0.14's scope is closed** at what is merged or staged on `build/014-fix2`; one review round over the whole
  branch (a second only if a blocker's fix changes a public surface); only blockers hold the cut (a silent wrong
  answer, lost data, a crash, a valid 0.13 module refused or not round-tripping, a wrong published name/column/code,
  a leaked secret or terms breach); green suite, sweep, CI and publish gates still required. **RM687 and RM688 go to
  0.15**: their Opus builds finish on `build/014-rm687`, `014-rm688` as 0.15 work, merged when 0.15 opens. RM686 is 0.15.
  The person also told the pm "If any uploads are pending on me, you have my go" (654812829).
- **The person back ~22:20 UTC: "gogo", "and request autorules fix for these"**: the GTEx upload then ran (detached,
  `/data/just-dna-repro/014pub/gtex_eqtl.log`, last line `exit N`; then pull fresh and repeat 97/36/38 on the pulled
  copy); the auto-mode gap filed as kit [#1811](https://github.com/winternewt/agent-seat-blueprints/issues/1811)
  and to `@*tooling*` (654812313).
- **RM678 (0.13.2)** waits on `build/0132-rm678` (9fd95a71, reviewed, compiler suite green): its acceptance and
  landing on main come after the 0.14 loop. `codex-build.sh` now syncs the extras each worktree's own ci.yml names.
- **Keep 20068926, 242dc246, 29e8eb90 reachable on origin until 0.14 is published** (D34).
- Merge habit: `git -c merge.conflictStyle=diff3 merge --no-ff -F MSG`; keep-both for CHANGELOG/ROADMAP/INTEGRATION;
  duplicated ROADMAP entries after a main merge: keep main's text plus the built tail; code by hand; agents told to
  review THEIR worktree (several reviewed the main checkout by mistake). Run `prepare` one at a time (config lock).
- Daily line posted 2026-12-25 (654805043). Context at 60 % at 21:55 UTC.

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
