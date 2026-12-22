# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-22 12:06 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **Published:** 0.12.0 (the person, 2026-12-20), 0.12.1 (2026-12-21), 0.12.2 and **0.12.3** (2026-12-22, the lead under
  D3). 0.12.3: all three packages, tag `v0.12.3` on 192a2c51, CI run 51002430899 green, the 30 lane gates green,
  GitHub release, docs marked published (058e2af3), PyPI's six files equal SHA256SUMS (checked against PyPI's JSON, not
  the publish log, which only reads files whole), announced to pm and correspondence (hold on main lifted), duckdb 2.0.1
  lock merged (d69ff1b6, 1035 duckdb tests green on 2.0.1), main merged into 0.13 (74ba06bc). `.worktrees/0123-cut`
  unlocked; `cut/0.12.3` cannot be `-d`'d while that worktree holds it (the person's removal).
- **How a patch is cut** (0.12.1-0.12.3): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep
  (`.worktrees/0121-cut/data/interim/sweep-0.12.1/sweep-run.sh`, versions changed); record a measured zero unless a
  module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; INTEGRATION_0_12 section; coverage; acceptance
  **with `--known-red` for the two gates-line marker tests** (it stops at its first red, so 0.12.3's lint/types/docs
  ran by hand); fill the gates line; merge into main; dists (`uv build --package X --out-dir
  data/interim/dist-0.12.X`, SHA256SUMS) and `publish.sh gates` at the merge; push, ask pm/correspondence to hold;
  CI; `publish.sh check`/`publish`; tag; `gh release create` (notes from `cut-release.py notes`, the forge gate wants
  file paths written out, no shell variables); docs marked published; SHA-256 against PyPI; announce; merge main into
  the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.
- **0.13 building** (the pm: 0.13 may start, RM544 typing last; 17 items in ROADMAP_0_13's row). Two Codex builds at a
  time; acceptance one at a time. Launch: `codex-build.sh prepare NAME origin/0.13`, `brief WT ITEM CLASS=minor
  RELEASE=0.13 BRANCH=0.13 PARALLEL=2 ROADMAP=docs/ROADMAP.md DATE=$(date -u +%F)`, `run WT WT/data/interim/brief.md OUT`.
  - **Landed on `origin/0.13`** (e4e33a9b + the RM639 line): RM606's minor half, RM613, RM616's and RM612's minor halves, RM610, RM593,
    RM601 (bdfbd3f1; residual RM637), RM604 (97e4b8c3), RM611+615 (2ec4fea5; residual RM638 named at 2cd722a8; pm told
    of RM611's wrong premise, 653826205), RM605 (98a0ea1a; residual RM639 named on 0.13; its second "residual" is RM604's
    own, already landed: nothing to file), and main through 4ba0196a.
  - **RM545p1 landed** on 0.13 (5663726f, pushed; touched tests 37 passed). Its landing sweep (0.12.3 published vs
    0.13, `.worktrees/013/data/interim/sweep-0.13-rm545/`) ran 10:25 UTC: `content_signature` moved on exactly RM545's
    named 7 (grch37_build, hirisplex, hla_alleles, htt_repeat_expansion, longevity_studies, metaprs_cad,
    model_organisms); parquet schema/bytes 14/24 and warnings 2/24 (cpic_gene_pairs' null-ref sites, RM601;
    longevity_studies' units, RM605) are earlier 0.13 items. The gate's errors were the expected mid-minor ones (no
    bump, no release record); the cut re-measures and records it all.
  - **RM624 landed** on 0.13 (f478bc91, pushed; touched tests 116 passed); its residuals filed on main as RM640
    and RM641 (3bc88b23, proposed minors, the pm told 653839611) and named in its Residuals line on 0.13 (faeeef24).
  - **RM630p2 landed** on 0.13 (19049b87, pushed; touched tests 420 passed), residuals none.
  - **RM561r3 landed** on 0.13 (d0848b47, pushed; touched tests 167 passed), residuals none.
  - **The floor test is red on 0.13 from RM560r1 on, until the cut**: `just_dna_format.draft_rows` is a new module the
    enricher imports, absent from the 0.12.3 its floor names; floors move only at a cut (0.12 lived with the same red from
    RM542/RM543). Every later acceptance passes `--known-red schema/tests/test_workspace_versions.py::test_a_cross_tier_import_exists_in_the_version_its_floor_names`;
    the cut's floors `>=0.13.0` clear it. Its first acceptance also found `draft_rows` missing from SCHEMAS.md's module map (fixed, 39642d08
    on `build/rm560r1`).
  - **Acceptance queue:** RM560r1 (0.13 merged in at a71ea400, orchestration.py conflict kept both sides; first acceptance red on
    the two tests above, second started 12:05 UTC with the known red) -> RM562r23 (4cd86db1) -> RM639 -> RM544p1 last. Before each:
    `git -c merge.conflictStyle=diff3 merge origin/0.13` in the branch, `python3 ../../.claude/keep-both.py FILE` on
    each conflicted doc, `git add` them (keep-both leaves them unmerged in the index), a blank line before each `- **`
    item of INTEGRATION_0_13's Built list; `sh .claude/codex-build.sh accept NAME` (the script is not executable here:
    always `sh`); after landing, rerun the touched tests on `.worktrees/013` (redirect to a file, test `$?`), then push.
    A red suite stops the step chain: run lint, format, key types and the docs build by hand after a fix.
  - **Residuals to file when each lands**: `.claude/file-item.py BODY --summary TEXT` on main (about 1 min each),
    commit by path, push; merge main into 0.13 and name the RMs in the entry's Residuals line there.
  - **RM560 repair 1 built and reviewed** (1231ae2f on `build/rm560r1`, pushed): `draft_rows.csv`, `draft_check`/
    `DraftCheck` (the lead made them public and documented them in ENRICHER.md; Codex had imported `_draft_check` across
    four modules), `VerificationRecord.drafted_copies`. Residuals none (the kill-between-renames gap is the designed safe
    direction, said in `_record_rows`). Its targeted tests and guards green (401 passed); acceptance runs the rest.
  - **RM562 repairs 2+3 built and reviewed** (4cd86db1 on `build/rm562r23`, pushed, **based on `build/rm560r1`**:
    queue it right after RM560r1). The lead kept the snapshot's emitted (karyotype) order, which Codex had replaced
    with `ORDER BY ALL` over a string `chrom`, and made `partial_signature` public (Codex imported the private name
    across tiers again). Residuals none. Targeted tests 476 passed.
  - **RM639 built and reviewed** (57311b97 on `build/rm639`, pushed; the lead reworded the new warning's advice;
    touched tests 38 passed). Residuals none. Queued after RM562r23.
  - **RM544 split in three slices, one package each** (the entry allows it): p1 compiler, p2 format, p3 enricher (RM638
    rides with p3). **p1 started early, 10:55 UTC**, beside the queue, since no queued build touches `compiler/src` but
    RM562r23's `draft.py`: Codex builds p1 with `draft.py` excluded, and the lead types `draft.py`'s 18 errors after
    RM562r23 lands; **p1's acceptance goes last**, after merging 0.13 in. Setup committed on `build/rm544p1` (2930ebf9):
    `[tool.mypy]` strict + pydantic plugin + `disallow_any_explicit`, `files` = the packages in scope (grows per slice),
    `py.typed` in all three (in each wheel), types-PyYAML, CI step `uv run mypy`; key gate still 0.
    `disallow_any_expr` off: 2,381 errors on the compiler vs 303 (polars/yaml `Any` upstream), recorded in the config.
    **Built, committed unreviewed** (87418675, pushed): mypy 18 errors, all in `draft.py`. Review found six
    `attrgetter` helpers typed as `Callable` (Any underneath: a misspelled attribute passed mypy), `_model_rows`
    narrowing by `assert` on `rows[0]`, asserts undoing widened parameters, a runtime `polars._typing` import, and a
    Residuals line listing the item's own slices. **Fix round 1 running** (Codex, 11:45 UTC, brief
    `data/interim/item-rm544p1-fix1.md`, log `/tmp/claude-1000/s/565187830717/scratchpad/rm544p1-fix1-out/`).
    Then run `.claude/compare-builds.py` myself (Codex's byte claim is the sandbox's).
    p2/p3 start after the queue lands.
- **D25:** 0.13 runs the consumers' preview, so `INTEGRATION_0_13.md` is due when the last item of its row merges; fill
  each item's section as it lands (the planned list shrinks item by item).
- **A FASTA-gated test wants the NCBI FASTA** (`/data/just-dna-cache/grch38_reference/GCF_000001405.40_GRCh38.p14_genomic.fna`):
  Ensembl's primary assembly fails NC_000010.11's refget digest (recomputed: SQ.P6q4..., IUPAC written as N). The file is
  intact by its sha256. Prefer a recorded window in `assets/` for a test, as RM375 and now RM601 do.
- **`/data` is failing (october-mx D22)**: keep writes small. **october shuts down Wed 2026-12-23 07:50 UTC** (a power
  cut until ~14:30): everything pushed, no long job, by 07:40 UTC.
- Landed build worktrees unlocked for the person: rm344, rm312-321, rm570, rm545p2, rm571, 012-cut, rm542, rm542-e1,
  rm577-579, rm585-595, rm590, rm591-597, rm596, rm606, rm612, 0121-cut, rm617, rm618, rm629, rm629-d2, rm631,
  rm613, rm616-013, rm612-013, rm610, 0123-cut, rm593, rm611-615, rm605, rm545p1 (RM601 and RM605 have landed, so `build/rm593` can now be `-d`'d once its worktree goes).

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
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.400 now, **v0.1.402 announced (653838725): move once the acceptance queue is quiet** (taken 2026-12-22, the pin in `.claude/settings.local.json`; vendored triage tools unchanged); after each move compare `.claude/`'s vendored triage tools with the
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
