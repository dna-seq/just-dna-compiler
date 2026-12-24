# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-24 10:15 UTC; previously 07:53 UTC; previously 2026-12-24 04:50 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-24 10:15 UTC** (reset at ~400k; everything pushed; the 08:00 state is in git at 78b2f1db).
The person is away (unattended); no question of the lead's is open in chat or on the desk. uv:
`UV_CACHE_DIR=$HOME/.cache/uv` and `uv run --no-sync --offline`. Reviews in `data/interim/review-014-*.md`; round items
in `data/interim/items014/item-<rm>-rN.md`. A round's brief: `head -85` of the worktree's `data/interim/brief.md` plus
the item, into `WT/data/interim/brief-rN.md`, then `codex-build.sh run WT that-file data/interim/codex-out/014-<rm>-rN`.

- **0.13.1 is published** (2026-12-24, tag `v0.13.1` on 12949e7a). Main carries RM676 for 0.13.2. Kit pin v0.1.412
  (moved 2026-12-24 ~09:40 UTC; vendored triage tools equal the kit's).
- **No version bump on 0.14** (the pm, 654582704). The pm's `docs/PREVIEW_0_14.md` is on main and in the nav already.
- **Keep 20068926, 242dc246, 29e8eb90 reachable on origin until 0.14 is published** (the pm, 654583925, D34's preview
  pins them): never delete build/014-rm652, build/014-rm667 or 0.14 on origin before then.
- **Main is merged into 0.14** (f4df93f4, ~08:15 UTC). **Every build branch but rm667 has origin/0.14 merged in and
  pushed** (08:20-08:55 UTC), each with its touched tests run. Hand merges worth knowing: rm594 folds RM636's `refused`
  into its `_haplotype_sites` walk; rm652 drops its unstripped-YAML signature fallback (RM664 fixed exactly that) and
  keeps species in `_signature_for_config`; rm533's mirrored-genotype preview runs only where the fill applies.
  **rm667's merge was aborted on purpose**: it hits rm652's load/pipeline conflict again, so merge 0.14 into it after
  rm652 lands. ROADMAP blocks keep-both refuses: `.claude/section-merge.py` (b3dfa549), then read any section it
  reports as changed on both sides by hand (rm533's RM533 entry needed the pm's paragraphs put back).
- **Per item, what is next** (10:15 UTC):
  - **014-rm594 landed** on 0.14 (f681d06f, pushed ~11:55 UTC), acceptance run 2 green.
  - **014-rm652** has 0.14 with RM594 merged (501a12b3) and the two local-FASTA reds that merge made fixed (d923fe36,
    also reported by just-dna-registry's lead, 654692902). **014-rm667** has rm652 merged in by hand ahead of time
    (f259a41c: gene_metrics imports, emitted_texts, docs keep-both; 2232 touched tests and mypy green). After rm652
    lands, merge 0.14 into rm667 (only pgs's delta then), accept, land, and post the 0.14 commit to correspondence.
  - **RM678 (0.13.2, main)** Codex build running: `.worktrees/0132-rm678`, out `data/interim/codex-out/0132-rm678`.
  - **Sized by the pm 2026-12-24 (821cc4f0):** RM671 0.14 and **holds the cut** (one live run per supplement route,
    after rm496 lands); RM663 0.14, tests only; RM670 0.16.
  - **014-rm652 accepting** (started ~13:40 UTC, after d923fe36). Then rm667, then **014-pgs run 2**: run 1 was red on
    three registry misses, all its own, fixed in 6b8a92c4 (pgs_mirror in ENRICHER's module map and error roster, the
    roster's parser learns `Unreachable`, the retry roster gains `PgsMirrorClient._request`).
  - **Precheck 2026-12-24** (`data/interim/precheck-014/`): guard tests and lint/format/keytypes/mypy green on all
    eleven queued branches before rm594 landed.
  - **014-rm652**: merged and fixed (5cce8eb7: the species authority-key test pins RM664's rule;
    `_authored_contig_errors` in `check_paths.PREFLIGHT_ONLY`; the resolution-matrix fixture states its build, since
    `missing_genome_build` is not lap-stable by design: reverse always writes the build). Touched tests green.
  - **014-rm533** merged (237bf204), 1390 touched tests green. At landing: RM673's status line,
    `**Residuals** RM674, RM677`. Q1 left (the lead's call).
  - **014-rm667** r6 (085cba59): merge 0.14 after rm652 lands, then accept.
  - **014-pgs**, **rm642**, **rm665**, **rm496**, **rm658**, **rm668**, **rm625**, **rm609**, **rm672**: merged and pushed,
    waiting their acceptance. **Expect reds like rm594's**: no Codex build here had a full suite before; run 1 is the first.
- **Acceptance queue, one at a time** (`sh .claude/codex-build.sh accept .worktrees/NAME`; refuses while another runs;
  the `builds` watcher says when one ends). Land 014-* on 0.14 with `.claude/land-build.sh WT TARGET_WT MSGFILE
  PATH...`; ff `.worktrees/014` to `origin/0.14` first, push `git push origin HEAD:0.14`; rerun the merge's touched
  tests to a file, test `$?`, push. Main is in 0.14 (f4df93f4); merge it again only if main moves.
  Order: **014-rm652, 014-rm667**, 014-pgs (run 2) (moved up 13:15 UTC: just-dna-lite waits on both for its species work;
  ETAs given to correspondence in 654690959: rm652 ~15:30, rm667 ~17:30 UTC; post the 0.14 commit to start from
  once both land), 014-rm642 (1eecb11a), 014-rm665 (c4899e76), 014-rm496,
  014-rm658 + RM668 from `build/014-rm668`, 014-rm625, 014-rm609, 014-rm672 right after rm668, then 014-rm533.
- **The D31 block (PROPOSAL_0_14 § 12; the cut waits on it):**
  - **014-rm652** (ready) and **014-rm667** (r6 committed, ready); rm667 lands after rm652.
  - The § 12 proof example, named by the pm (654502991; text in 6cb59c82's PROPOSAL_0_14 § 12): FGF5 C95F,
    rs851828354, ROS_Cfam_1.0 32:4533621 G>T (CanFam3.1 32:4509367 G>T), OMIA 000439-9615, PMIDs 16879338, 19713490.
    A small build after rm652 and rm667 land.
- **Other reviews and rounds:**
  - (none beyond the per-item list)
- **Next 0.14 builds:** RM669 (0.14, candidate 1, pm 4e78e683) after RM625 lands, then RM266 (after RM594 and RM669);
  RM607 and RM555 after 014-pgs lands, then RM608; RM609's pass after RM607; RM378 last. `git log -S` the named surface
  first. Brief: `codex-build.sh prepare NAME origin/0.14`, `brief WT ITEM CLASS=minor RELEASE=0.14 BRANCH=0.14
  PARALLEL=N DATE=$(date -u +%F) ROADMAP=docs/ROADMAP.md`, `run WT WT/data/interim/brief.md data/interim/codex-out/NAME`.
  A round's brief: `head -85` of the item's brief.md (the preamble) plus the round's item file.
- **Landed on 2026-12-24:** 014-rm647 on 0.14 (20068926); the 0.13.1 cut (12949e7a) and RM676 (0da99964) on main.
  Filed on main: RM668, RM670, RM671, RM673, RM674, RM677.
- **Sized by the pm:** RM661, RM664 → 0.13.1; RM665, RM668, RM669 → 0.14; RM660 → 0.16. S258 is on desk #972, correspondence's.
- **Published:** 0.13.0 (2026-12-23) and 0.13.1 (2026-12-24), all three. Kit pin v0.1.412. Daily line posted 2026-12-24 02:40 UTC; the next is
  owed at the first turn after 2026-12-25 00:00 UTC.
- **Cache base** at `/just-dna-cache`. Never wait, gate or relaunch on machine load (the person, 2026-12-23).

## How a patch is cut

The 0.12.1-0.13.1 procedure (0.13.1: about 2 h 15 from prep to publish, the suite 46 min, CI 40 min; ran the docs build and lint by hand after acceptance's red; check every record clause against the measurement, the advisor caught four): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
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
