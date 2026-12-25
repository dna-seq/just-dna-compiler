# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-25 17:02 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State at 2026-12-25 ~14:57 UTC: unattended (the person away since ~05:00 UTC).**

1. **0.14.1: published and closed**: release-runs molecule jdcrel-mol-z1d closed (CI run 51794862957 green on c4345623).
2. **0.15** (origin/0.15 fc996c84): RM687, RM688, **wave 1 whole** (RM675, RM690, RM708, RM699, RM680, RM686) and
   **wave 2 whole** (RM689 2c9f69d5, RM682 6ff3cf81, RM696 05cd46fe, RM691 91faae4e, RM703 1ae13a2f, RM709 canceled and its test landed fc996c84). **First full
   suite on 5f1fbe11: 14663 passed, 3 red, all fixed in 39206e8a** (RM680's private `_locus` → public `term_locus`;
   `test_compiler_invariants` ported; `test_clinvar_gkm` to RM690's unsolicited-206 arm) plus the upgrade note's
   behaviour-change rows for RM675/686/689/690/699. The preamble's guard list now names the private-imports guard and
   the compiler invariants (431cca08). **Residuals filed on main, the pm's to
   size:** RM711 (RM689: other no-client absences), RM712 (RM703: ClinPGx direct match sorts characters), RM713 (RM691:
   uncapped CLI lists), RM715 (RM702: `model_frequencies` ungated; the pm placed it in 0.15). **Wave 3:** RM697
   (668abeae), RM701 (43d2147a; the lead moved `_leftovers` into `enrich/leftovers.py`, the build had made an import
   cycle), RM702 (00043af7), RM692 (5e492497) landed and pushed with their upgrade-note rows (RM696/RM703 rows added
   too, 8c39112f). **RM693 and RM707 built, to land** (big: 15 and 11 files; RM707's residual is allele membership in
   `allele_checks.py`; RM692's two residuals, `read_associations` and `lookup_eqtl` not built from their
   declarations, are **not yet filed**). Then the D40 batch and a second full suite, detached (`setsid nohup`; base
   v0.8.3), then waves 4 and 5: RM695, RM698, RM700, RM704, RM705, RM706, RM710, the lone-chrom case, RM711, RM713,
   RM714, RM715, RM716, RM717. **ETAs given to the pm (655045421):** 0.15's last item 2026-12-27; 0.14.2 (RM681,
   RM712, RM643, RM644) 2026-12-27.
   Landing: read the report and diff against the entry, run its targeted tests + guards at nice 18 `-n 4`, then
   `land-build.sh WT .worktrees/015 MSGFILE PATHS...` (new files `git add -N` first), test on 015, push 0.15.
   **Never land into `.worktrees/015` while a full suite runs there.** It has its own `.venv`.
   **The pm decided (655038927):** a lone `chrom` contradicting the contig is refused under its own code
   `sv_extent_chrom_contradicts_variant`, in wave 4. All 25 entries carry a decision (checked ~14:35).
   Waves: 2 = RM682, RM689, RM691, RM696, RM703, RM709; 3 = RM692, RM693, RM697, RM701, RM702, RM707; 4 = RM695,
   RM698, RM700, RM704, RM705, RM706, RM710 (+ the lone-chrom case). Briefs: the item entry (scratchpad `items/item-rmN.md`,
   extracted from origin/0.15's ROADMAP) + `items/lead-tail.md` (files allowed, call sites included since RM686),
   launched by `<scratchpad>/launch.sh N` after `codex-build.sh prepare 015-rmN origin/0.15` (~4.5 min, ~570 MB).
   The scratchpad is /tmp/claude-1000/s/197542624241/scratchpad; if it is gone, re-extract the entries.
   Its cut waits on D24 (registry integrated 0.14; creator building; lite not heard).
3. **Lane rebuilds, D41**: **published 2026-12-25** on the pm's yes (655042987): civic_01-Dec-2026 (data unchanged,
   only release.json moved), clinvar_gkm_2026-12-20, strchive_v2.31.0. **clinvar_2026-12-21 waits**: the pm's yes holds
   if, after rebuilding the citations half from the weekly VCV XML of 2026-12-20, `vcv_xml_release_date` reads
   2026-12-20 or later and `unanswered` is at most ~1,100 (it was 4,561 from the monthly 2026-11-29 XML). That rebuild
   runs detached (pid 3393893, log /cache/just-dna-repro/lanes-1225/clinvar-citations.log, last line `exit N`). Post
   the two figures to the pm (topic `hf lanes`), then `clinvar publish /cache/just-dna-repro/lanes-1225/clinvar`
   (dry-run first, 27 files), then mitomap_miss to the pm the same way. **`setsid` forks: `$!` is not the run's pid;
   write `$$` from inside `sh -c`.** A duplicate run once collided on `var_citations.txt.part`.
4. **Kit pin v0.8.3** (moved 2026-12-25 ~17:15 UTC; the session's own reload comes when idle).
5. **Tooling to file:** `file-item.py` from a linked worktree writes the reservation into the main checkout's RM_TOC;
   duckdb uncapped by the test thread cap; `.claude/section-merge.py`'s four defects; `cut-release.py` should move the
   release-records `_UNCUT` at a minor cut; CI's docs-site job fetching the AlphaGenome proto at install time (503 twice
   on 2026-12-25); the patch-release molecule should say "prep --packages all three when the release record changes"
   and "move each item still in ROADMAP.md to ROADMAP_HISTORY". B51 finding to agents-kit/builder: the GitHub release
   went out before the claims check (0.14.0). (`codex-build.sh run` now refuses an OUT inside the clone, 9ecf56ae.)
6. **Power cuts** (sysadmin 655012377): october shuts down Mon 2026-12-28 and Tue 2026-12-29, 07:50 to ~12:00 CET; no
   long run across those windows.
7. **Disk:** root 97 GB free at ~14:30; a build worktree is ~570 MB, its prepare ~4.5 min.

**The person's corrections today:** test thread pools at physical cores / workers / 2 (root conftest, d2e852ab);
a flaky batch before each full suite of a minor (D40). **Grants added today, as handed by the seat-builder:** the two
pending HF lanes (8d9f9d13) and 0.14.0's publish under D32 (b7afeb37).

## How a patch is cut

The 0.12.1-0.13.1 procedure (0.13.1: about 2 h 15 from prep to publish, the suite 46 min, CI 40 min; ran the docs build and lint by hand after acceptance's red; check every record clause against the measurement, the advisor caught four): worktree `cut/0.12.X` off main; `cut-release.py prep`; the sweep (versions changed);
record a measured zero unless a module moved; DERIVATION_RECORDS and `_RELEASES`; relabel entries; the INTEGRATION
section; coverage; acceptance (it stops at its first red, so run lint/types/docs by hand after a red on them); fill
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
[ROADMAP_0_15.md](../ROADMAP_0_15.md) lists. Releases 0.8.0 to 0.11.0 are published, tagged and recorded in the CHANGELOG. No release records
exist for 0.7.1 and 0.7.2.
