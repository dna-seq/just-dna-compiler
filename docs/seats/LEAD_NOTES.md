# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-23 21:27 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 21:05 UTC 2026-12-23** (reset at 320k; everything pushed; the bullets before this rewrite are in git at
742d931a). The person is away (unattended). uv: `UV_CACHE_DIR=$HOME/.cache/uv` and `uv run --no-sync --offline` still
work; /data writes normally again (october-mx sysadmin, 21:36 CET), so the workaround may go at a fresh setup.

- **Acceptance queue, one at a time** (`sh .claude/codex-build.sh accept WT`; land 0131-* on main, 014-* on 0.14 with
  `.claude/land-build.sh`, ff `.worktrees/014` first; rerun touched tests, redirect to a file, test `$?`, push):
  1. **0131-enricher**: landed on main 14c54bb7 (pushed); main merged into 0.14, b7ab52f0 (pushed).
  2. **014-rm647** (d9721aa7): acceptance running since ~22:30 UTC.
  3. **0131-compiler** (839ef1c3, round 1 read and accepted; RM635's two residuals won't-fix): merge main in first.
  4. **0131-clients**: round 3 read and committed 977a0c2f (a private `_UnreadableStoredInterval` keeps an unreadable
     stored window apart from one not held; the four gnomAD handlers read the exception); the six named test files
     green (1625 passed). Acceptance next in its turn.
- **Codex builds running or to read** (items `data/interim/items014/`, outs `data/interim/codex-out/014-*`):
  - **014-rm652** (species): **reviewed and committed d029ce2a** (283 touched tests green, mypy/ruff/key gate clean,
    compare-builds 0 of 25 moved). Its residual filed as **RM664** on main (b13babfa, probed on main: an injected
    authority key moves `content_signature` across compile→reverse→compile, a patch). Joins the acceptance queue (5th).
  - **014-rm594** (RM594 + RM592's typed counter): **reviewed and committed 60ad749d** (342 touched tests green,
    gates clean; compare-builds: six examples gain `diplotype_pairs`, nothing else, no digest). Acceptance queue (6th).
  - **014-rm496** (half 2, supplement search): raw build ended exit 0, **uncommitted**; an Opus first read is running
    (report `data/interim/review-014-rm496-r1.md`). Codex names three residuals to file (Europe PMC negative flags,
    backfill coverage past the batch, 0.11 review-build false negatives): judge each from the review, then a round 1.
  - **014-pgs** (RM551+RM552+RM574): round 1 committed 130c429e; re-review `data/interim/review-014-pgs-r2.md`: A-I
    fixed but J (pgs in SNAPSHOT_REPO_IDS), K1/K2 untested paths. Rulings: L, the frequency limit leaves `enrich`
    (only the frequency pass and `enrich-and-compile --frequencies`); M, `download=False` withholds only the Hub
    mirror, `offline` asks nobody; N7, `ScoreReport.source` a closed vocabulary plus `source_release`. Round 2 running
    (`items014/item-pgs-r2.md`, out `codex-out/014-pgs-r2`).
- **Cache base** (correspondence, 2026-12-23 22:00 UTC): the live base is `/just-dna-cache` on the root disk; all 13
  published lanes equal the Hub. The FASTA path below may have moved with it: check before a FASTA-gated test.
- **Landed this session:** the meta.csv lane on 0.14 (dfb96ae0); RM663 filed on main (5031a852), RM28's Residuals names
  it on 0.14.
- **014-rm625** (G6PD plain names, spaces dropped, skips by reason) and **014-rm533** (F508del carriers, spelling C,
  placed) raw builds started ~22:45 UTC (items `items014/item-rm625.md`, `item-rm533.md`; outs `codex-out/014-rm625`, `-rm533`).
- **Next 0.14 builds:** RM266 after RM594 lands (both per-gene manifest fields); RM607 and RM555 after 014-pgs lands (all register in `CACHE_LANES`), then RM608; RM609's
  row model; RM378 last (PROPOSAL_0_14 § 10's waves). Before writing an item's brief, `git log -S` its named surface.
- **The 0.13.1 cut owes:** INTEGRATION_0_13's 0.13.1 section; RM657's sweep note (eight examples' currency `detail`
  moves on re-enrich); plan hygiene: the items shipped in 0.12.1-0.12.3 (RM577-579, RM585, RM590-592's patch half,
  RM595-597, RM614, RM617-619, RM621-623, RM627, RM629, RM631) still sit open in ROADMAP.md, and `cut-release.py close`
  moves only a minor's items: move each shipped one to ROADMAP_HISTORY with the 0.13.1 ones, after the builds land.
- **Published:** 0.13.0 (2026-12-23 05:56 UTC), all three packages. Kit pin v0.1.409.
- **A FASTA-gated test wants the NCBI FASTA** (`/data/just-dna-cache/grch38_reference/GCF_000001405.40_GRCh38.p14_genomic.fna`);
  prefer a recorded window in `assets/` for a test.
- Never wait, gate or relaunch on machine load (the person, 2026-12-23: "The load will never be below 40. Never!").
- Landed build worktrees unlocked for the person (0.12 and 0.13 lines, `/seats-cleanup` lists them).

## How a patch is cut

The 0.12.1-0.12.3 procedure: worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them); fill
the gates line; merge into main; dists (`uv build --package X --out-dir data/interim/dist-0.12.X`, SHA256SUMS) and
`publish.sh gates` at the merge; push, ask pm/correspondence to hold; CI; `publish.sh check`/`publish`; tag;
`gh release create` (notes from `cut-release.py notes`, file paths written out); docs marked published; SHA-256 against
PyPI's JSON; announce; merge main into the minor. 0.12.3 took about 1 h 40 from acceptance start to announce.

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
- **The kit pin is this seat's** (`bin/move-to-tag.py`), v0.1.409 since 2026-12-23 16:45 UTC (the pin in `.claude/settings.local.json`; vendored triage tools equal the kit's); after each move compare `.claude/`'s vendored triage tools with the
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
[ROADMAP_0_14.md](../ROADMAP_0_14.md) lists. Releases 0.8.0 to 0.11.0 are published, tagged and recorded in the CHANGELOG. No release records
exist for 0.7.1 and 0.7.2.
