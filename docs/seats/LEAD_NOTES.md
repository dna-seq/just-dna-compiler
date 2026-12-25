# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-25 01:28 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-25 01:28 UTC: the person's /batch, closing 0.14** (D39: scope closed; expedite; only blockers hold the cut).
The person is away (unattended since ~00:30 UTC); no question of the lead's waits on them.

- **0.14 tip d5f3526a** (pushed): everything in scope merged, incl. fix2 (RM378 with the pm's read, RM669 + RM266
  wired, RM608 on RM607's reader, the gwas_catalog LICENSE.txt, seam fixes).
- **Full run 2 (e4e45ba6): 10 reds**, 3 fixed in fix2. **The other 7 in fix round 3, three Opus agents**:
  `build/014-fix3a` (gtex_eqtl: in-place LICENSE write, hand-built coordinate key, `untested` in ENRICHER's roster),
  `014-fix3b` (clients: `gwas_catalog_build._get_listing` unwalked, the gated-snapshots floor roster, an assert in
  `species_placement.py`), `014-fix3c` (`gwas_sumstats.py` in the module-rows reader roster). Merge each into 0.14.
- **Fix round 3 merged** (3c b8b2066f, 3a 9d7358e2, 3b 560ab3e6). **Flaky batch green** (16 files, 587 passed,
  `scratchpad/flaky-batch.txt`). RM683's false 'enrich cannot place' remedy fixed (b72dd555). **Full run 3 over
  b72dd555 started ~02:30 UTC** (`.worktrees/014/data/interim/accept.out`). The machine's load was ~200 and /data
  saturated at the time; not a reason to wait (the person, 2026-12-23).
- **0.14 tip after run 3:** roster fix 38d2d13b, build/014-text merged (RM694 in five docs + two code texts, RM691's line),
  main merged (the test thread cap 3afcadc5, the person's 2026-12-25 correction). Flaky batch on it: 660 passed (6.5 min,
  was 14). **Full run 4 started ~04:45 UTC** — the cut's proof. Green → correspondence + pm (D39 review round).
- RM688 (0.15): the pm's § 9 addendum + rename `sv_any_call_matches` on build/014-rm688 66fa1076; four reading choices
  for the pm in the builder's report (widened cover with contained_counts=False is False; a stated range takes the
  widened reading; an as-written unknown keeps its reason; insertions follow widened_only).
- **D39 review round running** on 3553ff68 (the pm, d67311e8): five Opus reviewers, read-only in `.worktrees/014-review`,
  brief `scratchpad/review014/BRIEF.md`, reports to `scratchpad/review014/{format,compiler,species,lanes,drafting}.md`.
  Send the pm the classes as each lands, blockers first; the pm places them. Landed: lanes (no blocker; L1 indel mirror
  in gwas_sumstats, 0.15/recommended; 654905496), format (F1 a B2 by letter: RM666 refuses a 0.13 non-human-build
  module's absent contig, repair (a) declare it; F2 GwasSummaryStatRow validators before the cut?; 654905685, the pm's
  call owed). Species (S1), drafting landed too. **The pm placed reports 1-4 (33967101, 654907062): before the cut F1 (a)
  text, S1 (a) warning (no new code), F2 in, repo `just-dna-seq/gwas_catalog`**; building in `build/014-s1warn`,
  `014-f2`, `014-f1repo`; the 0.15 items filing in `build/file-review` (off main, merge into main). Then merge all,
  flaky batch, full run 5 on the final code (run 4 proves the pre-fix tip), the GWAS upload under the new name, cut.
  Compiler report landed (654912982): C1 a B2 on real dogfood (a filled GRCh38 alt contig now refused; the narrow
  repair is building speculatively in `build/014-c1contig`, the pm's ruling owed), C2/C3 0.15 (C2 asked: before the cut?).
  **Cut prepared: `cut/0.14.0` 852484e9 (pushed)**, only the gates line left; shipped list (41) sent to the pm for
  confirmation (654945454). The gwas_catalog upload is the person's move, desk #1011 (`~/moves/run-1011.sh`); if kit rule
  56 lands first, upload it myself and tell the pm. D40 batch on the cut running (`scratchpad/flaky-cut.log`), then
  `codex-build.sh accept .worktrees/cut-0.14.0`, fill the gates line, hold pushes (pm + correspondence), merge into
  main, dists OFF /data (/data returned corrupted bytes to just-vcf), lane gates, CI, publish under D32.
  **Cut accepted: cut/0.14.0 9ae82b1f (pushed)**: suite on 8db443fe 14540 passed (3 red: gates-line ×2, the text walk
  fixed 2f17972c); static + strict docs green on 2f17972c; gates line filled. Waiting on the pm's audit word (D32,
  asked 654960387). Then: ask pm + correspondence to hold pushes to main; merge cut/0.14.0 into main (keep-both for
  CHANGELOG); `uv build --package just-dna-{format,compiler,enricher} --out-dir /cache/just-dna-repro/dist-0.14.0`
  (OFF /data), SHA256SUMS, twine check, a clean install + compile; `sh .claude/publish.sh gates CLONE DIST`; push main,
  CI green; `publish.sh check/publish 0.14.0 DIST COMMIT`; tag; after-publish (pour the formula).
  Pm confirmed the 41 (654945764) and asked: RM676/RM549/RM638 closed, main merged, 0.15 row, § 4 S1 sentence,
  COMPILER sweep sentence (`build/cut-closes`), and guides for 0.14's surfaces, never holding the cut (`build/cut-guides`).
  D40 batch on cut/0.14.0: 1034 passed. Then merge both into cut/0.14.0, acceptance, gates line, pm's audit word.
  **gwas_catalog PUBLISHED** (just-dna-seq/gwas_catalog, release gwas_catalog_2026-11-19, from EBI pinned; every
  release.json field equal to the signed one but built_at; ~11:00 UTC), under the builder's grant (8d9f9d13); the pm
  checks the published copy and closes desk #1011. The cut's lane gate is no longer held.
  **0.14 GREEN at 9916efc4** (full run 5 over 4b604237: one red, pass_species' logger, fixed; static + docs green on
  9916efc4); correspondence and pm told (654934390). **The cut is being prepared** in `.worktrees/cut-0.14.0` (branch
  `cut/0.14.0`, locked) by an Opus agent: prep, sweep vs published 0.13.1, records, INTEGRATION finished, close with the
  shipped list (pm to confirm), docs pass, CHANGELOG heading. Then the lead: acceptance on the cut, gates line, the pm and
  correspondence hold pushes, merge into main, dists, lane gates (**blocked: the gwas_catalog lane has a repository and
  nothing published, which step 9 says blocks the cut; its upload awaits kit rule 56's widening or the person's allow**),
  CI, publish (D32), after-publish. Finished worktrees unlocked (12; ~7.5 GB, root disk at 97%).
  **All five review fixes merged into 0.14, plus main: tip 4b604237 (pushed).** F1+rename, F2, C1 (+C2 § 4, the helper
  made private), S1 (require_species' signature unchanged), the § 4 lines for RM695/699/703/704. The batch of earlier
  failures plus the fixes' tests runs on it (`scratchpad/flaky-batch3.log`); green → full run 5, then the sweep, CI, the
  gwas_catalog rebuild + upload under `just-dna-seq/gwas_catalog` (automode rule or the person's allow), the cut.
  **Full run 4 (3553ff68) GREEN.** The pm placed the whole round (876396d8): five fixes, no second round. Merged into
  0.14 (9591362a, pushed): F1 text + repo rename, F2. Still out: S1 (`build/014-s1warn`; asked to drop its public
  keyword `warn_unstated` for a private refusal helper, else D39's second round), C1 (`build/014-c1contig`, plus C2's § 4
  line). The fifteen 0.15 items RM695-RM709 merged into main (47343b75). Still owed on 0.14: § 4 lines for the 0.15
  classes a user can meet (RM695 L1, RM699 S2, RM703 D1, RM704 D2). Then main into 0.14, the batch, full run 5, the
  sweep, CI, the upload (`just-dna-seq/gwas_catalog`), the cut. Tool defect to file: `file-item.py` from a linked
  worktree writes the reservation into the main checkout's RM_TOC (its `[triage]` paths resolve there). RM688: the pm overruled reading (2) (one
  stated range widens only its own part); an agent is changing it on build/014-rm688.
- Residual to file: duckdb connections stay uncapped by the test thread cap (duckdb reads no variable).
- **Full run 3 (b72dd555): 1 failed, 14,464 passed** — SCHEMAS' vocabulary roster lacked VALID_ERROR_CODES' count;
  fixed in 38d2d13b (roster file green). On 38d2d13b: ruff, format, keytypes, mypy green; the strict docs build was
  running at 04:10 UTC. If it is green, 0.14 is green but for the doc-only text fixes on `build/014-text` (RM694 in four
  places, RM691's catch-table line; the pm's 7d517a5f), merged after a doc-test run, not a full run (docs only).
  Then: tell correspondence (lite moves to the green tip) and the pm (D39's one review round).
- (Kept for the next batch:) **The person's rule (654829313, the pm's reading): before full run 3, a flaky batch**: every test FILE that failed
  in runs 1 and 2 (run 2's list: `scratchpad/run2-suite.log`; run 1's: test_enricher_doc_registries,
  test_no_shipped_asserts), plus known flaky, on the merged tip; full run 3 only when that batch is green.
- **Lanes:** gtex_eqtl **published** (just-dna-seq/gtex_eqtl) and checked by the pm byte for byte; the 97/36/38
  matched. gwas_catalog: rebuilt with LICENSE.txt at `/data/just-dna-repro/014b/gwas_catalog` (counts equal, the pm's
  condition met, no new sign-off); **its upload is refused by the auto-mode classifier** (kit
  [#1811](https://github.com/winternewt/agent-seat-blueprints/issues/1811), tooling seen, 654815922): waits on the
  person's allow of `cache rebuild --only gwas_catalog --out /data/just-dna-repro/014pub --publish` in `.worktrees/014`,
  **or the kit's rule**: agents-kit/tooling is writing it in rules/AUTOMODE.md (654854603); when it says it is on the
  trunk, run `sh "$BLUEPRINTS_KIT/bin/py.sh" "$BLUEPRINTS_KIT/bin/automode.py" --apply` here, then retry the upload.
  The pm dropped the builder_version re-stamp wish (654819790).
- **Then:** one review round over the whole branch (D39), only blockers fixed; the cut; the lead publishes (D32).
  Tell correspondence when the tip is green (lite starts from it; 242dc246 until then).
- **0.15 work, built, unmerged:** RM687 (`build/014-rm687`, 1fb916c2; INTEGRATION_0_15 lines in its report; the pm's
  call owed: should `breed` narrow `duplicate_study_citation`), RM688 (`build/014-rm688`, 6d4c3677; five decisions for
  the pm in its report). RM686, RM689 (S271) 0.15.
- **The pm asked (654813277, after 0.14):** add to `.blueprints.toml`
  `[seat.pm.watch.dashboards]` `cmd = "sh kit:bin/py.sh kit:classes/desk/watch-dashboards.py just-dna-compiler pm"`;
  the releases page reads `origin/0.14` and `build/014-fix2` (tell the pm if the staging branch name changes: it is
  `build/014-fix3*` now).
- **RM678 (0.13.2)** waits on `build/0132-rm678` (9fd95a71): acceptance and landing on main after 0.14.
- **Lane rebuilds owed after 0.14** (correspondence's weekly re-measure, 79ff91c3, none urgent): clinvar (source
  clinvar_20261221, hub 2026-12-08), strchive v2.31.0 (hub v2.29.1), clinvar_gkm 2026-12-20 (hub 2026-11-29), civic
  01-Dec-2026 (hub 01-Nov-2026; its release.json was rewritten 2026-12-20 with the November label: check whether that
  rebuild fetched November). Each upload on the pm's sign-off. **RM694** (INTEGRATION_0_14's RM669 sentence false for
  a module stating either-base as two haplotypes.csv lines): a docs fix, the pm places it; do it after run 3.
- **Keep 20068926, 242dc246, 29e8eb90 reachable on origin until 0.14 is published** (D34).
- Merge habit: `git -c merge.conflictStyle=diff3 merge --no-ff -F MSG`; keep-both for docs; tell agents to review THEIR
  worktree; `prepare` one at a time. Daily line posted 2026-12-25 ~01:00 UTC.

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
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.418 since 2026-12-25 ~11:15 UTC (carries rule 56 of 2026-12-25) (the pin in `.claude/settings.local.json`; vendored triage tools equal the kit's); after each move compare `.claude/`'s vendored triage tools with the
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
