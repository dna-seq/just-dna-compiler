# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-23 17:35 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

- **STATE AT 20:33 UTC 2026-12-23** (after a /clear; supersedes the 20:25 bullet where they differ; the 20:25 stamp read ahead).
  - **Landed:** the meta.csv lane on 0.14 (dfb96ae0, pushed; touched tests 516 passed). RM28's residual filed as
    **RM663** on main (5031a852), main merged into 0.14 and RM28's Residuals line names RM663 (pushed).
  - **0131-compiler round 1 read and accepted** (839ef1c3 on `build/0131-compiler`, pushed; touched tests 210 passed;
    RM635's two residuals settled won't-fix). Needs main merged in before its acceptance.
  - **Acceptance queue:** 0131-enricher (7dd79a32, running since ~20:55 UTC) → 014-rm647 (d9721aa7) → 0131-compiler
    (839ef1c3, merge main first) → 0131-clients again after its round 3.
  - **0131-clients acceptance RED** (20 tests, all green on main): round 2's `vrs._window_for` early return withholds a
    window merely not stored (breaks `test_placement_witness.py`), and four gnomAD handlers write `unreachable` without
    `could_not_ask_reason`. Codex round 3 running (`items0131/item-clients-r3.md`, out `codex-out/0131-clients-r3`).
  - **014-rm594** raw build left uncommitted in its worktree (15 files); round 1 running on top of it
    (`items014/item-rm594-r1.md`: the lead authorized the reverse registry and `VERIFICATION_FACT_FIELDS` edits).
  - **014-pgs:** Opus first read done (`data/interim/review-014-pgs-r1.md`, classes A-I); Codex round 1 running since
    20:45 UTC with the lead's rulings (`items014/item-pgs-r1.md`, out `codex-out/014-pgs-r1`). Then read the diff, acceptance.
  - **014-rm652** stopped at the manifest-bytes rule; the lead ruled (appended to its brief): `species`/`species_name`
    omitted from manifest.json when absent, so a 0.13 reader refuses only a manifest stating one. Rerun since 20:40
    (out `codex-out/014-rm652-2`).
  - /data writes normally again (october-mx sysadmin, 21:36 CET); the `UV_CACHE_DIR=$HOME/.cache/uv` workaround may go.
  - **Codex building since ~20:30 UTC (items `data/interim/items014/`, logs `codex-out/014-*`):** `014-rm652` (species,
    the lead decided the shape: flat `species` taxon int + `species_name`), `014-rm594` (RM594 + RM592's typed counter),
    `014-rm496` (half 2, supplement search; the lead's setup 5bf7e502 adds the `[supplements]` extra, locked). Each:
    review (Opus first read is fine), then the acceptance queue.
  - **Next:** RM266 after RM594 lands (both per-gene manifest fields); RM625, RM533 after 0131-enricher lands and main
    merges into 0.14; wave 3's lanes (RM607, RM555) after 014-pgs lands (all register in `CACHE_LANES`).
- **STATE AT 20:25 UTC 2026-12-23** (reset at 360k; everything pushed; supersedes the 19:35 bullet below where they differ).
  uv: `UV_CACHE_DIR=$HOME/.cache/uv`, tests `uv run --no-sync --offline`, niced.
  - **Acceptance queue (one at a time):** 0131-clients **running** (9628cbd7, main merged in) → 0131-enricher (7dd79a32,
    reviewed) → 014-rm647 (d9721aa7, reviewed). Land 0131-* on main, 014-* on 0.14 with `.claude/land-build.sh`.
  - **014-meta** (fb2112a8): acceptance's suite was red on 4 registry tests only; fixed by the lead; the remaining
    gates (ruff, format, key types, mypy, strict docs) were run by hand by `scratchpad/meta-gates.sh` (log beside it,
    `/tmp/claude-1000/s/604950489256/scratchpad/meta-gates.log`): **all five green at 20:25 UTC** (ruff, format,
    key gate 0, mypy 0, strict docs). So: land on 0.14 (ff
    `.worktrees/014` first), rerun touched tests, push, then file RM28's residual
    (`data/interim/items014/rm28-residual.md`, `.claude/file-item.py` on main, merge main into 0.14, name it in RM28's
    Residuals line). Then RM652 and RM594+RM592.
  - **Raw builds awaiting review:** `0131-compiler` round 1 (f81178b6; brief `items0131/item-compiler-r1.md`, report
    `data/interim/codex-out/0131-compiler-r1/codex-build.txt`): read every class A-E against the code, guard tests
    included. `014-pgs` (785a1345; brief `items014/item-pgs.md`, report `codex-out/014-pgs/`): review (an Opus subagent
    for the first read is fine), CACHE_SURFACE's checklist, no network in tests.
  - **Landed this session:** RM566 closed with no code on 0.14 (8fa3a743).
  - **Next 0.14 builds:** RM625, RM533 after 0131-enricher lands and main merges into 0.14; RM266; wave 3 (RM607,
    RM608, RM609, RM555, RM496) per PROPOSAL_0_14 § 10.
- (superseded) **STATE AT 19:35 UTC 2026-12-23** (reset at 315k; everything pushed). uv: prefix `UV_CACHE_DIR=$HOME/.cache/uv`
  and use `uv run --no-sync --offline` for tests (/data hangs since its reformat; the sysadmin moves uv's cache to
  /cache later); `data/interim/uv-cache-tmp` is mine to delete once no run uses it. october may reboot 20:15-21:15:
  a run killed by it is restarted.
  - **RM656 landed** on 0.14 (d7f41469, pushed; touched tests 95 passed; residuals none). **Acceptance queue:**
    **meta.csv lane** running since ~19:45 (ff802663, 0.14 merged in) → **0131-clients** (cac5224f, target main). Land with
    `.claude/land-build.sh` (0.14: ff `.worktrees/014` first; main: the primary checkout), join INTEGRATION_0_14's
    public-names table if a merge splits it, rerun touched tests, push.
  - **meta.csv lane at landing:** file RM28's residual (recover the phase probe's 17 original inputs; 12 of
    `test_meta_phase.py`'s cases are reconstructed and marked) as a new RMn with `.claude/file-item.py`, name it in
    RM28's Residuals line; RM587's residual is built. Then RM652 (waits on this lane) and PROPOSAL_0_14 § 10's waves.
  - **0131-clients** reviewed (Opus r1 + Codex r2 + lead fix 0bd13b74: the partial currency record names withheld ids).
  - **21:00 UTC:** meta.csv lane acceptance red on 4 registry tests only (12945 passed); fixed by the lead (fb2112a8,
    pushed), remaining gates running by hand (`scratchpad/meta-gates.sh`), then land on 0.14 and file RM28's
    residual. 0131-clients: main merged in (RM662 conflict in `verification_records.py` joined: both details), its
    touched tests running, then its acceptance.
  - **0131-enricher round 1 committed** (then main with RM662 merged in 7dd79a32, pushed to
    `build/0131-enricher`): read and accepted, the help wording the lead's. **Acceptance queue now: meta.csv lane
    (running) → 0131-clients → 0131-enricher → 014-rm647 (d9721aa7, reviewed; wire text the lead's).**
  - (superseded) **0131-enricher**: Opus review `data/interim/review-0131-enricher-r1.md`; Codex round 1 running
    (`items0131/item-enricher-r1.md`, out `data/interim/codex-out/0131-enricher-r1`): the three private cross-tier
    imports replaced by the public `identity_placements` (lead's call, option C) plus an AST guard, the allele list
    whole, a non-zero count test, the help text, docs; the overlay question reproduced first. Correspondence told of
    the downstream `*1` rule change (654436099). Then commit, read the diff, acceptance.
  - **0131-compiler**: raw da0060c9; Opus review done (`data/interim/review-0131-compiler-r1.md`, classes A-E). **Codex
    round 1 running since 19:44 UTC** (`items0131/item-compiler-r1.md`, out `data/interim/codex-out/0131-compiler-r1`):
    one private `_positional_outcome` shared by fill and detail (A1), refused rows recorded where refused (A2), RM655
    built with its premise corrected (`licensing.csv` is the current spelling), pinned phrases and stale READMEs (C),
    one example shape (D), a header-only `resolution.csv` named apart (E, lead's call). Then read the diff, acceptance.
  - **0.14 wave 2 started 19:55 UTC** (PROPOSAL_0_14 § 10): Codex builds `014-rm647` (parts 2+3), `014-pgs`
    (RM551+RM552+RM574) and `014-rm566` (repair 2), items `data/interim/items014/`, launched by
    `items014/launch-wave.sh` (log beside it). Next: RM594+RM592 after the meta.csv lane lands; RM625 and RM533 after
    `0131-enricher` lands and main merges into 0.14 (`pgx_draft.py` shared).
    **RM566 closed with no code** (8fa3a743 on 0.14, pushed): repair 2 had shipped in 0.13.0 as RM616's public
    `iter_interval`; the build's per-row mode was not taken (kept in git on `build/014-rm566`). Habit: before writing
    an item, grep the code and the closed record for its named surface (`git log -S`), not only the entry. RM28's residual body drafted in the
    scratchpad (`rm28-residual.md`): file it at the meta lane's landing.
  - **The 0.13.1 cut owes:** INTEGRATION_0_13's 0.13.1 section; the plan hygiene below; RM657's sweep note (eight
    examples' currency `detail` moves on re-enrich).
- **0.13.1 building on main (2026-12-23 ~16:40 UTC, after a /clear; the notes' earlier "UTC" stamps read about an hour
  ahead, they were CET).** Roster derived from the pm's sizing: RM651, RM645, RM654, RM419 (Ensembl pair) in Codex
  `.worktrees/0131-clients`; RM632, RM655, RM649, RM635, RM636 in `0131-compiler`; RM602 (reproduce first), RM603,
  RM657 in `0131-enricher`. Items `data/interim/items0131/`, logs `data/interim/codex-out/0131-*`. Each: review,
  acceptance in the shared queue after RM633/RM620, land on main, merge main into 0.14. RM643 any patch, RM644 after
  0.14's cut: not in this round. RM658 placed in 0.14 by the pm (5cbf88e7).
  - **Plan hygiene owed at the 0.13.1 cut**: the patch items shipped in 0.12.1-0.12.3 (RM577-579, RM585, RM590-592,
    RM595-597, RM614, RM617-619, RM621-623, RM627, RM629, RM631) still sit open in ROADMAP.md; `cut-release.py close`
    moves only a minor's items. Move each shipped one to ROADMAP_HISTORY with the 0.13.1 ones (after the builds land:
    they edit ROADMAP entries).
  - Kit pin v0.1.409 (moved 16:45 UTC; vendored triage tools equal).
  - **17:35 UTC (reset at 300k; handoff `data/interim/lead-handoff-2026-12-23d.md`):** RM633 landed on 0.14 (0b8cb3ef,
    pushed, touched tests 1350 passed). RM620 at acceptance since 17:32, then RM656. meta.csv lane raw at a561ccab,
    review pending. `0131-clients` raw at its branch head, Codex review round 1 running (callers must withhold a
    subject esummary/gnomAD now omit). october may reboot 20:15-21:15 UTC: all pushed by 20:00.
  - **0.14 at 17:15 UTC:** main merged into 0.14 (6e901cae, schema suite green). RM656 reviewed and committed
    (9e9b28c2: lead fix, `_deletion_spelling` returns (REF, ALT)), 0.14 merged in, Built paragraph under main's entry
    (2ca2f391, pushed). RM620 has 0.14 merged in (a7443766, pushed). **Acceptance queue: RM633 (running), RM620,
    RM656**, then the meta.csv lane when its Codex build ends. `0131-compiler`'s uv sync crawled 30 min at load 185;
    `0131-enricher` prepares after it (one background loop); start both builds when it ends.
- **STATE AT 2026-12-23 14:45 UTC** (after the power returned; the 06:52 handoff is superseded by this bullet).
  - **0.13.0 published** (05:56 UTC). Step 10 left: **the docs refresh**, delegated to a subagent in
    `.worktrees/docs-013` (branch `docs/0.13-refresh` off main, locked): live sentences (RELEASE_CYCLE's "none is
    open" line and CLAUDE.md's echo of it, now `0.14`), CONSUMING "What 0.13 adds", ENRICHING's 0.13 surfaces from
    `data/interim/scratch-2026-12-23/docs-pass-0.13-surfaces.md`, every command run on copies. When it reports: read
    its commits, strict docs build + doc tests green, merge into main, push, then the schema tests with
    `JUST_DNA_REQUIRE_TAGS=1` and a green CI on main holding it; unlock the worktree.
  - **The docs pass's four side issues: done** (d8e99bb4): RM654 (hint gene/trait traceback), RM655 (roster warnings
    name sources.csv on a licensing.csv module), RM657 (currency line lists a source twice); the fourth is no defect
    (`source_loci` is RM387's column). The pm told (654339835) to place them.
  - **RM628's "ordering flake" diagnosed and fixed** (5e97ff4c): acceptance's `--basetemp` sat under the worktree,
    and `env_value`'s `find_dotenv` walked up to the clone root's `.env`. Basetemp is now
    `~/.cache/just-dna-accept/<wt>/pytest-basetemp`. No `--known-red` needed for it any more.
  - **0.14 acceptance queue, one at a time:** **RM583 landed** (e5df7c2d on origin/0.14; acceptance's suite green,
    lint/format fixed in 9c579a74, the rest by hand green; touched tests 285 passed; residuals none). **RM633 landed**
    (0b8cb3ef). RM620 at acceptance, then RM656. At RM620's landing file its residual (the long-table class shape) and one more item: the **identity** outcome's
    `conclusion` stub protects no decision (a scored row forbids a finding; RM619 already leaves it empty), so every
    author clears it by hand (since RM542; patch, low).
  - If acceptance goes red on lint/format only after a green suite, fix it in the build branch and run the remaining
    steps by hand (ruff check, ruff format --check, key gate, mypy, strict docs build), as RM583 did.
  - Land each with `.claude/land-build.sh`; the INTEGRATION_0_14 public-names table keeps getting split by blank
    lines in merges: join it (0.14 itself carries one split from RM628's landing; RM620's merge fixed it on its branch).
  - Both Codex builds ended: the meta.csv lane with RM653 part 2 (raw a561ccab on `build/014-meta`, review pending) and
    RM656 (reviewed, at the queue). RM652 waits on the meta.csv lane landing. Later: PROPOSAL_0_14 § 10's waves.
  - The pm placed (654347736, 0add17e7): 0.13.1 takes RM651, RM654, RM655, RM657 (beside its earlier list); 0.14 takes
    RM652 (after the meta.csv rules), RM653 part 2 (the call floor, inside the meta.csv rules), RM656 (any wave). RM658
    (S253) placed in 0.14 too (5cbf88e7).
  - **0.13.0's step 10 is complete**: docs refresh merged (db438501), CI 51371927733 green, pm told (654377552).
  - Never wait, gate or relaunch on machine load (the person, 2026-12-23: "The load will never be below 40. Never!").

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
  - **RM560r1 landed** on 0.13 (8755ccd4, pushed; touched tests 101 passed), residuals none.
  - **RM562r23 landed** on 0.13 (2b3ed958, pushed; touched tests 58 passed), residuals none.
  - **RM639 landed** on 0.13 (296424fc, pushed; touched tests 17 passed), residuals none.
  - **RM544p1 landed** on 0.13 (ccfcbcbe, pushed; touched tests 250 passed, mypy 0). Its acceptance was red on one test,
    the public-name walk wanting `AuthoringRequirements` in COMPILER.md (611226a4); the rest by hand green.
  - **Acceptance queue: empty.** How to accept: `git -c merge.conflictStyle=diff3 merge origin/0.13` in the branch,
    `python3 ../../.claude/keep-both.py FILE` on each conflicted doc, `git add` them, a blank line before each `- **`
    item of INTEGRATION_0_13's Built list; `sh .claude/codex-build.sh accept NAME --known-red <floor test>`; after
    landing, rerun the touched tests on `.worktrees/013` (redirect to a file, test `$?`), then push. A new public name
    needs its tier reference (`schema/tests/test_new_public_names.py`): run it before acceptance.
  - **Residuals to file when each lands**: `.claude/file-item.py BODY --summary TEXT` on main (about 1 min each),
    commit by path, push; merge main into 0.13 and name the RMs in the entry's Residuals line there.
  - **RM544 split in three slices, one package each** (the entry allows it): p1 compiler, p2 format, p3 enricher (RM638
    rides with p3). **p1 started early, 10:55 UTC**, beside the queue, since no queued build touches `compiler/src` but
    RM562r23's `draft.py`: Codex builds p1 with `draft.py` excluded, and the lead types `draft.py`'s 18 errors after
    RM562r23 lands; **p1's acceptance goes last**, after merging 0.13 in. Setup committed on `build/rm544p1` (2930ebf9):
    `[tool.mypy]` strict + pydantic plugin + `disallow_any_explicit`, `files` = the packages in scope (grows per slice),
    `py.typed` in all three (in each wheel), types-PyYAML, CI step `uv run mypy`; key gate still 0.
    `disallow_any_expr` off: 2,381 errors on the compiler vs 303 (polars/yaml `Any` upstream), recorded in the config.
    **Built and reviewed** (87418675 raw, 6ade3b4e the review round, pushed): mypy 18 errors, all in `draft.py`;
    ruff clean; `.claude/compare-builds.py` 013 vs rm544p1: 24 of 24 modules, nothing moved. `draft.py` typed by
    hand (d1f2c20f), landed. **p2 landed** on 0.13 (a6e0db63, pushed; review round 69d75010; acceptance green; touched tests 805 passed). **p3 (enricher + RM638) building in Codex** since 2026-12-22 14:22 UTC: `build/rm544p3`, target fe707db7 (files += enricher; one `ignore_errors` override for the build-generated `just_dna_enricher.generated.*`, decided by the lead: hand hints there die at the next build), 947 errors at start; brief carries slice 2's review classes (no private name across packages, no second route, no re-enacted errors, no `str(None)`, no single-use TypeVar). Run 1 built RM638 only and stopped, rightly: six private format/compiler names the enricher imports had no allowed fix. Lead's call: each becomes public in its own module (underscore dropped, documented); Run 2 stopped on `features/` anchors and offline stubs. The lead committed RM638 (run 1) and the stubs (e1f53622: types-protobuf, grpc-stubs, types-openpyxl; 945 errors), and the brief now says where a rename reaches (never a closed record), deletes the dead `pyarrow` fallbacks and allows `ignore[import-untyped]` for ga4gh only. **Run 3 built it**: raw build committed and pushed as bb2d369d on `build/rm544p3` (157 files, +3096/-1589; mypy 0 over 219 files, checked by the lead; all paths inside the allowlist, no closed record or generated file touched). Report `.worktrees/rm544p3/data/interim/RM544-slice3.md` (33 asserts removed, 4 kept; five 'residuals'). **Reviewed 2026-12-22 16:30 UTC** (brief `.worktrees/rm544p3/data/interim/brief-r1.md`, seven classes): (1) refusals that cannot fire (pacing gate ~20 copies, `vrs.sequences` x5, caches' provisioner re-checks): one `_pace()`/`_sequences()` per client; (2) `caches._provisionable` TypeGuard checks less than it narrows: check flags + `inspect.signature`, a `CACHE_LANES` walk test; (3) ipd_imgt_hla hand-built AttributeError: type `TABLE_KINDS`' model slot; (4) duplicate narrowing helpers (net vs parquet_reads vs gnomad): one each; (5) `_required_text(normalize_chrom(...))` in pubmind_draft turns a blank cell into a raise: keep the absent arm; (6) closure re-narrowing (`net.stream_to_file`); (7) **marketplace imports `_TABLE_KINDS`** from `just_dna_compiler.compiler`: keep that alias (amends the no-alias call), INTEGRATION_0_13 names the six new public names and `RsidResolver`/`RestWitness`/`RsidAnswer` now `list[ResolvedLocus]`. Checked clean: new raises inside old `except` arms are equivalent (ld_pairs, strchive, sequences), `normalize_locus`'s None arm kept, str() additions guarded, the 14 noqa re-exports pre-existed. Residuals filed on main 2026-12-22 (c07eb025): RM642 (CPIC live activity-score map), RM643 (`locus_key` str(None)), RM644 (Atlas protocols vs `--pyi_out`), RM645 (the test's chained `==`); and RM646 (a wrong-shaped 200 raises TypeError past the client contract; reproduced on gnomAD; 20500acb, pm told 653965980); at landing name RM642-RM646 in the entry's Residuals line on 0.13. Codex's other two residuals are not items: the floor test clears at the cut, and the async-httpx shutdown warning did not reproduce. (The previous holder judged the test's chained `==` not an item either; this one filed it as RM645 because the assertion states an equality it never means. Low, cheap, the pm may cancel it.) Lead's own enricher suite on bb2d369d: **6492 passed, 143 skipped, 0 failed** (`data/interim/lead-enricher-suite.log`). **Round 1 reviewed and committed** (e0bd139a, pushed): all seven classes met, mypy 0 over 219 files, ruff clean, touched tests 162 passed, compare-builds 24 of 24 nothing moved, public-names test green, already current with origin/0.13. **Landed on 0.13** (5c00c32b; residuals line adc9eaad names RM642-RM646; main merged in f85efbca; pushed): acceptance 2 green (suite, lint, format, key types, docs). Round 1's two guard regressions were undone in 98c693d2.
    off origin/0.13 that widens `[tool.mypy] files` to its package, then the lead's review to the 6ade3b4e standard
    (checked narrowing, no cast, no assert-as-cast), compare-builds, acceptance.
- **RM544 complete, landed on 0.13** (434db8f1, pushed 2026-12-23 00:15 UTC): `filterwarnings = error`; the wider gate caught 4 tests in `test_module_subjects.py` leaving CSV handles open (fixed, f15c4c5a); suite 11546 passed, mypy 0, docs green. RM544 'leaves the plan' at the cut. `.worktrees/rm544p3` and `rm544p4` unlocked.
- **The `builds` watcher's stale red: fixed** (c1fe80b3, main): an acceptance log's first line names its run and the watcher keys on it. The running watcher keeps the old loop until it restarts. Also 8912fc80 (acceptance runs `uv run mypy` where `[tool.mypy]` is configured) and 53035316 (`run` refuses an in-worktree OUT before making it).
- **0.13's row is complete on `origin/0.13`** (2026-12-23 01:30 UTC): RM634 (718aee17), RM640+RM641 (e0246aec, under
  desk #939's default, option 1; the pm told 654124448: if the person answers otherwise before the cut, rework it) and
  RM646 (68145957, two Codex rounds; round 2 built the five direct reads round 1 had proposed as residuals, plus a sweep
  of every client decoding a reply). Every acceptance green, mypy 0. Residuals none for all three.
- **INTEGRATION_0_13 complete for the preview** (9ebfd412): head marked complete, §2 upgrade order and changes, §3
  per-consumer lists (adds just-dna-curation for RM601/RM605), §4 known issues (RM637, RM642, RM643, RM647, RM633).
  Correspondence told to send the preview (654134056), pm told (654134130). Next: the pm opens the review rounds;
  at the cut the note gains "What changed since the preview".
- **compare-builds 8fa0f4b9 vs 9ebfd412** (2026-12-23 01:45 UTC): 24 of 24 modules, nothing moved.
- **RM647** (dbsnp_history, S247 from the registry) is the pm's to size; correspondence relays the registry's extra cases.
- **0.14 open** (the person via the pm, 2026-12-23 02:49 UTC: "If 0.14 is planned, build it, I have holiday x2 quota to
  spend"; D28): branch `0.14` off 9ebfd412, holds main and takes 0.13 as it moves; worktree `.worktrees/014` (locked,
  local branch `0.14-local`). Opened with `docs/INTEGRATION_0_14.md` (c674ddea): its old-reader table is hand-kept
  until v0.13.0 exists, then `test_old_reader_breaks.py` moves to it. Build plan: PROPOSAL_0_14 § 10 (waves by shared
  files). **Building in Codex since 03:20 UTC** (base c674ddea, items in the scratchpad `items014/`): RM633
  (`.worktrees/014-rm633`), RM628 (`014-rm628`), RM626 `--packed` (`014-rm626`); RM620 waits on RM626 (one file).
  Acceptance is one at a time (~12 min unloaded tonight; the registry's suite is loading the machine).
- **0.13 review round 1 done** (`.worktrees/review-013-r1/CLASSES.md`); the pm placed every class in 0.13
  (654162966): C1 blocker **landed** (d537508f on 0.13: six old private spellings kept as aliases until the major;
  `schema/tests/test_last_release_cross_tier_imports.py`; v0.12.3's enricher source imports against it, checked);
  **K1+C2+C3** one class finishing RM646 (Codex `.worktrees/013-r1k1`, started 03:55 UTC); **C4+C5** (CIViC
  `stat_significance=unknown` + a walk over VariantRow drafters; no `assert` under `*/src/`; Codex
  `.worktrees/013-r1c4c5`). Then round 2 once, on the diff since 9ebfd412, beside the sweep and the docs pass; no new
  blocker means cut and release (the person, via the pm 654162506: go straight through 0.13's cut and release, then
  0.14's build and cut; publishing 0.14 stays the person's).
- **0.14 builds** (state at 03:55 UTC, whole in the handoff `data/interim/lead-handoff-2026-12-23.md`): main merged in
  (10e974f8). RM626 committed eda9bc84, acceptance running; RM583 committed 44fa8b03, acceptance next; RM628 round 2
  (collapse 20 site causes to one per remediation); RM633 round 2 (a public `esummary_answers`, `replayed None` for a
  client that cannot say); the meta.csv lane's item is written (`items014/item-meta.md`), held for load. RM620 after
  RM626 lands.
- **RM647 part 1 landed on main** (115b1324, a patch; its Built paragraph went into the pm's 856219a2 through the shared
  index). Parts 2 and 3 are 0.14's.
- **0.13: who may set `pathogenic`/`benign` recorded** (c3627bb7 on 0.13, merged into 0.14 436def2b): SCHEMAS.md lists
  the author, the three drafters and `upgraded()`; `test_clin_sig_flag_writers.py` holds the list to the code. The
  pm's answer relay: option 1 as built.
- **A FASTA-gated test wants the NCBI FASTA** (`/data/just-dna-cache/grch38_reference/GCF_000001405.40_GRCh38.p14_genomic.fna`):
  Ensembl's primary assembly fails NC_000010.11's refget digest (recomputed: SQ.P6q4..., IUPAC written as N). The file is
  intact by its sha256. Prefer a recorded window in `assets/` for a test, as RM375 and now RM601 do.
- **`/data` is failing (october-mx D22)**: keep writes small. **october shuts down Wed 2026-12-23 07:50 UTC** (a power
  cut until ~14:30): everything pushed, no long job, by 07:40 UTC.
- Landed build worktrees unlocked for the person: rm344, rm312-321, rm570, rm545p2, rm571, 012-cut, rm542, rm542-e1,
  rm577-579, rm585-595, rm590, rm591-597, rm596, rm606, rm612, 0121-cut, rm617, rm618, rm629, rm629-d2, rm631,
  rm613, rm616-013, rm612-013, rm610, 0123-cut, rm593, rm611-615, rm605, rm545p1, rm562r23, rm639, rm544p1, rm544p2 (RM601 and RM605 have landed, so `build/rm593` can now be `-d`'d once its worktree goes).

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
