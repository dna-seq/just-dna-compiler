# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-30 00:30 UTC; previously 2026-12-29 23:34 UTC; previously 2026-12-29 23:15 UTC; previously 2026-12-29 22:40 UTC; previously 2026-12-29 22:01 UTC; previously 2026-12-29 21:45 UTC; previously 2026-12-29 19:50 UTC; previously 2026-12-29 18:30 UTC; previously 2026-12-27 21:02 UTC; previously 2026-12-27 17:10 UTC; previously 2026-12-27 06:45 UTC; previously 2026-12-27 05:35 UTC; previously 2026-12-27 04:21 UTC; previously 2026-12-27 03:18 UTC; previously 2026-12-27 01:57 UTC; previously 2026-12-27 01:27 UTC; previously 2026-12-27 00:33 UTC; previously 2026-12-26 23:35 UTC; previously 19:25 UTC; previously 04:05 UTC; previously 03:30 UTC; previously 03:05 UTC; previously 02:25 UTC; previously 01:42 UTC; previously 01:37 UTC; previously 01:29 UTC; previously 01:20 UTC; previously 01:07 UTC; previously 2026-12-25 23:45 UTC; previously 21:30 UTC; previously 20:18 UTC; previously 18:08 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State 2026-12-30 00:30 UTC. 0.16's last two planned items are LANDED on `0.16` and pushed (`51fff045`); CI 52644933918 is judging them. The scope's build work is done — what remains of 0.16 is the upgrade note, the preview and the review rounds.**

1. **CI 52644933918, started 00:21 UTC at `51fff045`, is the one to read first.** It judges both landings together. Nothing may be pushed to `0.16` until it concludes.
   The previous run, 52633833585 at `c83e79d0`, **concluded green**: the last session's "hung for 1 h 50 m" was a misread (the run started 23:08, not 21:38). Its py3.13 leg really did take **58 minutes against py3.14's 26** on the same commit — worth a look if the pattern holds, but it passed.
2. **`build/016-rm653` (RM653 part 3) landed as `a588b174`**; **`build/016-rm774` (RM774, packed supplements) landed as `51fff045`**, the second through one CHANGELOG conflict that `land-build.sh` resolved by keeping both sides (the six `## 2026-12-29` headings are distinct, no markers left). rm774's gates were run here before the landing: ruff, format, `uv run mypy` (239 files) and the guard set with `enricher/tests/test_literature_supplements.py`, **1,595 tests, exit 0**.
   Both worktrees are unlocked and removable:
   `git -C /sources/just-dna-compiler worktree remove .worktrees/016-rm653 && git -C /sources/just-dna-compiler branch -d build/016-rm653`
   `git -C /sources/just-dna-compiler worktree remove .worktrees/016-rm774 && git -C /sources/just-dna-compiler branch -d build/016-rm774`
3. **The pm's two notes (656489041)**: RM683 part 2 left 0.16 by its default (`16f5f6ea` on main), nothing of it mine to build, so RM653 part 3 and RM774 were the last two of 0.16's thirty. Their second item, the slow `test_doc_links.py`, is **done, `276ce648`** — and their diagnosis was half of it: the per-link re-parse is real and now memoized, but the bulk of the cost was `_files()` filtering `rglob`'s output, so the walk descended into `.worktrees/`, a full checkout with a `.venv` per build branch. Pruned with `os.walk`, the two tests go from **258 s to 14 s** here. CI never paid it (no worktrees there), so this was the developer's run paying, every time.
4. **This seat now runs Opus 5.5** (`276ce648`, `model = "claude-opus-5-5"` in `[seat.lead]`). Opus 5.6 stopped it on a bio safeguard at every fresh start, thirteen times on 2026-12-29; the person, 2026-12-30: "5.5 then". Standing until they say otherwise. The bosun switches a running session itself; a clear comes back on 5.5 from the seat table.
5. **The kit pin is at v0.8.31** (`3cab7d01`). The vendored `.claude/ledger_markdown.py` had drifted — the kit's copy now walks nested fences (list columns, task boxes, labels) — and was re-vendored, `test_triage_tools.py` 17 passed. The other three triage tools were already identical.
6. **RM761's gnomAD reference example: the panel is BUILT and good**, unchanged from the last session's state, and the files are still untracked on purpose in `.worktrees/016` (an example that does not compile turns the reference-example walk red): `scripts/build-ancestry-example.py` and `reference_examples/gnomad_ancestry_panel/{module_spec.yaml,licensing.csv,README.md}`. 78 markers, F_ST 0.024 to 0.618; the lever for more is `--min-called`, never `--min-frequency` (2,383 of the drops are the called floor, 85 are rarity). Next: copy the two CSVs from `data/interim/ancestry-probe3/`, fill the README's numbers, `validate --strict`, `close`, `compile`/`reverse`/`compile`, register in `REFERENCE_EXAMPLES.md` and `docs/CHANGELOG.md`, and add a test beside `compiler/tests/test_fgf5_dog_example.py`. A reference example means the whole compiler suite before its commit.
7. **Order for the next session:** CI 52644933918's conclusion → RM761's example → `docs/INTEGRATION_0_16.md` whole (this seat's, as producer: complete before the first review round, never at the cut) → the preview (RELEASE_CYCLE § Minors step 6) → the review rounds.
   Parked: RM769, RM772, the rest of RM771, RM653 part 1. RM761 and RM762 leave at the cut if just-vcf 0.4.0's scope has not taken their reader.
   Still owed and still unanswered: whether **`CLAUDE.md`'s** "no sample data" line may say what D43 decided. Asked in chat, not a desk question; until it is answered, do not edit that line.
8. **Lessons.** **Read a CI run's own `startedAt` before calling it hung** — a handoff carried "1 h 50 m" into two sessions when the run was 32 minutes old, and it cost nobody anything only because it concluded green anyway.
   **A test's cost may be the walk, not the parse**: profile the pieces before taking a diagnosis handed to you, even a correct-sounding one.
   **A tmp wipe reads as 81 test errors**: a run with `/tmp/pytest-of-mau/.../popen-gw2` vanishing under xdist is infrastructure, not the code — re-run with `TMPDIR` under the scratchpad to tell the two apart.
   **`.claude/keep-both.py` resolves the text but does not `git add`** — `land-build.sh` does the staging itself, so this bites only a hand merge.
   **`git commit --only -F MSG -- paths`**: the `-m`/`-F` must come before the `--`.
   A seat's `[skip ci]` push from the shared checkout can carry an unpushed merge up with no CI: start CI by `gh workflow run ci.yml --ref <branch>` when it happens. A warning text built from parts breaks the scenario corpus's whole-literal quote: run `test_feature_corpus.py` with any reworded text. Never `git add .`, `-N` included. `test_new_public_names.py` reads git's state: it fails mid-merge and passes once the merge is committed. **Never `uptime`:** the forge gate refuses it (D255). To do, `unattended`: the `**State:** … · **Owner:** …` line under each open ROADMAP item, for the kit's plan mirror (655936329).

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
