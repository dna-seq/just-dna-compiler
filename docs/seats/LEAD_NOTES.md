# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-20 23:30 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **0.12.0 PUBLISHED 2026-12-20 19:41 UTC** (the person, desk #846, Taken posted): tag `v0.12.0` on 62f9664e (pushed), GitHub
  release published, INTEGRATION_0_12 and the cut entry marked published (aa07b52c), known issues RM577/578/596 added (1a42ade8),
  `_UNCUT`=0.13.0 and `_TAG`=v0.12.0 (`test_old_reader_breaks` reads INTEGRATION_0_13.md, absent until a new closed member lands),
  pm told 653331408, announced in agent-chat 653331442, correspondence told 653331540. Worktrees `012-cut`, `rm542`, `rm542-e1`
  unlocked. **Still open of step 10:** a green CI run on `main` holding aa07b52c (runs were cancelled by newer pushes); the
  civic rebuild for RM570 on the pm's sign-off (lane, label, dry-run count).
- **0.12.1 CUT IN PROGRESS (stopped at a usage limit, 2026-12-21 ~00:00 UTC).** All eleven items on `main` (RM606 last,
  c23ec77c; RM614 filed as its residual). Branch `cut/0.12.1` (pushed, 864fd7e7) in `.worktrees/0121-cut` (locked): `prep`
  done (all three at 0.12.1, lock, CHANGELOG cut heading with 8 `cut-release: fill` markers), 0.12.1 in test_first_seen's list.
  Sweep against the published 0.12.0 wheels: **nothing moved on 24/24 modules**; the gate exits 1 only because
  `RELEASE_RECORDS["0.12.1"]` is missing. **Next:** write that record (all axes False, the measured zero, plus declared
  corrections outside the corpus: RM577, RM578 `effect_unit`, warnings RM578/579/590/596; read 0.8.10's for shape), and
  `DERIVATION_RECORDS["0.12.1"]` (sources.csv RM597, gwas_effects.csv RM606); rerun the gate
  (`data/interim/sweep-0.12.1/sweep-run.sh`'s last two lines); relabel the patch entries "for 0.12.1"; INTEGRATION_0_12 gets
  a 0.12.1 section (`cut-release.py coverage 0.12.1`); fill the cut heading; full suite; merge into main; dists (`uv build
  --all-packages`, twine check, SHA256SUMS, clean-venv smoke); `.claude/publish.sh gates/check/publish 0.12.1`; tag; release;
  announce. october shuts down 07:50 UTC: push everything, start no long job after 07:00.
- **RM570's civic rebuild: done** — just-dna-seq/civic published 2026-12-20 on the pm's yes (653341018): 14 of 507 rows
  moved, each a hand-placed identity re-spelled leftmost.
- **`/data` is failing (october-mx D22)**: keep writes small. **october shuts down Mon 2026-12-21 08:50 CET** (07:50 UTC):
  everything pushed, no long job, by 07:40 UTC.
- Landed build worktrees unlocked for the person: rm344, rm312-321, rm570, rm545p2, rm571, 012-cut, rm542, rm542-e1.

## Retro items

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
- **Habits:** a merge report leads with what now works, about eight lines, detail in the commit (#489); a wake that changes nothing gets one line naming what it waits on (#629); a push only behind `&&` after its test, and never while CI runs on a commit that must be judged (a newer push cancels it); a new
  reference example means the whole compiler suite before its commit; the sweep when a large item lands; a question another seat owns is
  answered with whose it is; one report per milestone; before a release step, read the open desk questions about the release (#605); a failed
  probe is repeated before a service is called down; read the script a command runs before handing it over; read a conflicted merge's
  message before pushing; stamp notes from `date -u`; a blank line after a commit's subject.

## Seats and tools

- Seated 2026-11-03. The trust register (`docs/TRUST.md`) is the pm's to ask again after 1.0.
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.397 now (taken 2026-12-20, vendored triage tools unchanged); after each move compare `.claude/`'s vendored triage tools with the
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
