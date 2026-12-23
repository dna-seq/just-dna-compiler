# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-23 21:27 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 22:36 UTC 2026-12-23** (reset at 315k; everything pushed; the bullets before this rewrite are in git at
730d27f2). The person is away (unattended). uv: `UV_CACHE_DIR=$HOME/.cache/uv` and `uv run --no-sync --offline`.
Review bundles live in `data/interim/review-014-*.md`; item briefs in `data/interim/items014/` and `items0131/`.

- **Acceptance queue, one at a time** (`sh .claude/codex-build.sh accept NAME`; it refuses while another runs; the
  `builds` watcher says when one ends. Land 0131-* on main, 014-* on 0.14 with `.claude/land-build.sh WT TARGET_WT
  MSGFILE PATH...` (a PATH is required; an unchanged one is fine), ff `.worktrees/014` to `origin/0.14` first and push
  with `git push origin HEAD:0.14`; rerun the merge's touched tests, redirect to a file, test `$?`, then push):
  1. **014-rm647** (d9721aa7): acceptance running since ~22:30 UTC. Green → land on 0.14.
  2. **0131-compiler** (839ef1c3, round 1 read and accepted; RM635's two residuals won't-fix): merge main in first.
  3. **0131-clients** (977a0c2f, round 3 read; six gate files green, 1625 passed).
  4. **014-rm652 HELD by the pm (D31, PROPOSAL_0_14 § 12)**: round 2 running (`items014/item-rm652-r2.md`, RM652's four
     amendments + RM666, contigs from `items014/assemblies-ncbi-2026-12-24.json`; D31 merged in at 1f9dffbd). **RM667**
     builds beside it, `.worktrees/014-rm667` off 1f9dffbd (`items014/item-rm667.md`). The three land together; the
     cut waits on them. The § 12 proof example (a dog variant above chr22) waits on the pm's pick (asked 654493753).
  5. **014-pgs**: round 2 checked ready (`data/interim/review-014-pgs-r3.md`), doc fixes 5d29305e; its Built
     paragraph's Residuals: none. Then acceptance.
  6. **014-rm594** (60ad749d, reviewed; six examples gain `diplotype_pairs`, nothing else moved).
- **Codex rounds running** (outs `data/interim/codex-out/<name>`; read the tail, commit before the next round):
  - **014-pgs round 2** ended exit 0, committed a9b43d10; an Opus check of each ruling running (report to
    `data/interim/review-014-pgs-r2.md`), then acceptance. The round's rulings (`items014/item-pgs-r2.md`): J (mirror repo as a lane field, map equalities restored), K1/K2
    tests, L (the frequency limit leaves `enrich`), M (`download=False` withholds only the Hub mirror), N7
    (`ScoreReport.source` a closed vocabulary plus `source_release`), nits N1-N3, N5. Then a short check of each
    ruling against the diff (an Opus read is fine), then acceptance.
  - **014-rm496 round 1** (`items014/item-rm496-r1.md`; raw build committed 5c18e914; review
    `data/interim/review-014-rm496-r1.md`, repro copy `data/interim/rm496-repro/test_rm496_repro.py`): rulings A
    (guards via their rosters), B (cap per article per run, true reasons, archive members' decompressed bytes count),
    C (an image-only PDF page makes the file unread), D (no re-ask arm: only `--rederive`), E (null media type is an
    unknown file, the preprint body comes back), F (half 1's Residuals restored; half 2's three written `to file`:
    **the lead files them as RMs at landing**), G (nits). Then a check, then acceptance.
  - **014-rm625**: raw build committed b263d046; Opus review running (`data/interim/review-014-rm625-r1.md`). Ruled:
    HLA names the model accepts are written (the entry wrongly said the model refuses `*57:01`); the build's invented
    HLA skip goes in round 2. Was: **014-rm625** (G6PD plain names, spaces dropped, skips by reason) and **014-rm533** (F508del carriers, spelling C,
    placed on the deletion locus) raw builds, started ~22:45 UTC. Review each (Opus first read fine; judge P3/P7 and
    `content_signature` yourself: RM533 must not respell the shipped `CTT/CTT` rows).
- **014-rm658** (sides of an impact threshold, `items014/item-rm658.md`) and **014-rm642** (one activity-score
  value on both CPIC routes, `items014/item-rm642.md`) raw builds, started 22:55 UTC: neither waits on another item.
  Review each, then acceptance.
- **Also building (started ~23:15 UTC 2026-12-23):** **014-rm665** (`items014/item-rm665.md`, the estimate on the
  refusal) and **0131-patches** off main (`items0131/item-rm661-rm664.md`: RM661 scaffold, RM664 hash the validated
  config; it touches the hash RM652 round 2 also touches, so merging main into 0.14 after it lands will conflict there).
- **Next 0.14 builds:** RM266 after RM594 lands (both per-gene manifest fields); RM607 and RM555 after 014-pgs lands
  (all register in `CACHE_LANES`), then RM608; RM609's row model; RM378 last (PROPOSAL_0_14 § 10's waves). Before
  writing a brief, `git log -S` its named surface. Brief: `codex-build.sh prepare NAME origin/0.14`, then `brief WT
  ITEM CLASS=minor RELEASE=0.14 BRANCH=0.14 PARALLEL=4 DATE=$(date -u +%F) ROADMAP=docs/ROADMAP.md`, then `run WT
  WT/data/interim/brief.md data/interim/codex-out/NAME`. A round's brief: the filled preamble of the item's
  `brief.md` plus the round's item file.
- **Landed this session:** 0131-enricher on main (14c54bb7: RM602, RM603, RM657); main into 0.14 (b7ab52f0); RM664
  filed on main (b13babfa).
- **The 0.13.1 cut owes:** INTEGRATION_0_13's 0.13.1 section; RM657's sweep note (eight examples' currency `detail`
  moves on re-enrich); plan hygiene: the items shipped in 0.12.1-0.12.3 (RM577-579, RM585, RM590-592's patch half,
  RM595-597, RM614, RM617-619, RM621-623, RM627, RM629, RM631) still sit open in ROADMAP.md, and `cut-release.py close`
  moves only a minor's items: move each shipped one to ROADMAP_HISTORY with the 0.13.1 ones, after the builds land.
  RM664 (a patch) is a 0.13.1 candidate once 0.13.1's three builds land.
- **Published:** 0.13.0 (2026-12-23 05:56 UTC), all three packages. Kit pin v0.1.409.
- **Cache base** (correspondence, 2026-12-23): live at `/just-dna-cache` on the root disk, 13 lanes equal the Hub. The
  NCBI FASTA a FASTA-gated test wants may have moved from `/data/just-dna-cache/grch38_reference/`: check; prefer a
  recorded window in `assets/`.
- Never wait, gate or relaunch on machine load (the person, 2026-12-23: "The load will never be below 40. Never!").
- Landed build worktrees unlocked for the person (0.12 and 0.13 lines, `/seats-cleanup` lists them); 0131-enricher's
  worktree unlocked by land-build.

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
