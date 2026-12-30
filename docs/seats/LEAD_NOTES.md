# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-12-30 03:02 UTC; previously 2026-12-30 01:42 UTC; previously 2026-12-30 02:05 UTC; previously 2026-12-30 00:30 UTC; previously 2026-12-29 23:34 UTC; previously 2026-12-29 23:15 UTC; previously 2026-12-29 22:40 UTC; previously 2026-12-29 22:01 UTC; previously 2026-12-29 21:45 UTC; previously 2026-12-29 19:50 UTC; previously 2026-12-29 18:30 UTC; previously 2026-12-27 21:02 UTC; previously 2026-12-27 17:10 UTC; previously 2026-12-27 06:45 UTC; previously 2026-12-27 05:35 UTC; previously 2026-12-27 04:21 UTC; previously 2026-12-27 03:18 UTC; previously 2026-12-27 01:57 UTC; previously 2026-12-27 01:27 UTC; previously 2026-12-27 00:33 UTC; previously 2026-12-26 23:35 UTC; previously 19:25 UTC; previously 04:05 UTC; previously 03:30 UTC; previously 03:05 UTC; previously 02:25 UTC; previously 01:42 UTC; previously 01:37 UTC; previously 01:29 UTC; previously 01:20 UTC; previously 01:07 UTC; previously 2026-12-25 23:45 UTC; previously 21:30 UTC; previously 20:18 UTC; previously 18:08 UTC; previously 16:21 UTC; previously 15:55 UTC; previously 15:13 UTC; previously 14:57 UTC; previously 14:40 UTC; previously 14:00 UTC; previously 12:20 UTC; previously 11:18 UTC; previously 15:13 UTC; previously 14:35 UTC; previously 10:15 UTC; previously 07:53 UTC. Diary: LEAD_DIARY.md.
The long record of 0.8 to 0.12 (each build, each session) is in git: `git show 20c2685c:docs/seats/LEAD_NOTES.md`.

## In flight

**State 2026-12-30 03:02 UTC. On Fable 5.2. 0.16's thirty planned items are merged and pushed (`89b727aa`), RM761's reference example included; the upgrade note is handed to correspondence for the preview; CI 52667494594 is judging the branch. Next is the first review round.**

1. **CI 52667494594** at `89b727aa`, dispatched by hand at 03:01 UTC: **a push to `0.16` starts no CI by itself**, so every push there is followed by `gh workflow run ci.yml --ref 0.16`. Read its conclusion first (`gh run view 52667494594 --json status,conclusion,jobs`); the py3.13 leg runs about an hour. Local gates at that commit were all green: the whole compiler suite **4453 passed, 1 skipped**, mypy (239 files), ruff, the strict docs build, and the schema guards (doc links, feature corpus, old-reader breaks, public names: 25 passed). When CI concludes, say so in `#just-dna-compiler>0.16` under 656557551: correspondence holds the send to the three consumers until it is green.
2. **The preview is handed over** (656557551, `wait:`, to the correspondence seat): `docs/INTEGRATION_0_16.md` on `0.16` at `89b727aa`. It asked for a `taken` and the commit the note is sent at. If CI goes red, tell them before anything else. The note still opens "A preview, in progress"; at the cut it gets "What changed since the preview".
2a. **Update 2026-12-30 03:30 UTC: review round 1 is IN, all four reports**, in `.worktrees/016-review/data/interim/review/{traits,ancestry,species,literature}.md`, each sent to the pm with the lead's check (656561642, 656564181, 656565767, 656566126). **The pm placed traits (5a348983) and ancestry (1dff74f6)** in `ROADMAP_0_16.md § The review round of 0.16` on main; **species and literature wait for the pm's placement: build nothing of theirs before it.** The cut waits until after 2026-12-31 03:00 CET (the curators' notice, forge #60, desk #1533). The person is away (unattended since about 04:45 UTC).
   - **Traits, before the cut, filed on the `0.16` branch's ROADMAP by `.claude/file-item.py`: RM775 (T1 statistic), RM776 (T2 the file names, docs and a guard test), RM777 (T3.1 and T3.2), RM778 (T4), then T5 and T7.4 (the two after RM778; read their numbers from `git -C .worktrees/016 status` and `docs/RM_TOC_700_799.md`).** Still to file there from the bodies in the session's scratchpad (re-write them from the pm's table if the scratchpad is gone): 0.17's T3.3, T5's walk, T6, T7.2, T7.3 and the `Stats` guard, and 0.18's T7.1. **The filings are uncommitted in `.worktrees/016`: commit `docs/ROADMAP.md docs/RM_TOC_700_799.md docs/RM_TOC.md` by path.**
   - **Traits build:** worktree `.worktrees/016-r1-traits` (branch `build/016-r1-traits`, off `origin/0.16`, prepared and synced, locked) is ready and EMPTY: write its item file from RM775 to RM780's entries, `codex-build.sh brief`, `run`. Merge `0.16` into it first, so it has the filed entries.
   - **Ancestry, before the cut (not filed yet):** A, `ref` and `alt` in both site tables are bases only and differ in key form, refused in both modes under one new code `ancestry_site_allele` (indels in bases stay legal); B, text only: a reader **multiplies** the placed genome's coordinate on that axis by `correction` (never a centroid, nothing to do with `singular_value`; read from just-vcf `ancestry/prive.py` `_solve` at c1c290d), into the field description, SCHEMAS.md and CONSUMING.md. 0.17: the duplicate-key message. Mine, now: `scripts/build-ancestry-example.py`'s hardcoded snapshot default → `locations.default_ensembl_cache_dir()`.
   - **Species, proposed blocking (all three regressions against 0.15, the lead recommends all block):** S1 `judged_coordinate` bound to the first-collected row's ALT list (RM747); S2 an extent described in both tables loses key and place (RM751; re-run by the lead); S3 a mirrored locus split before hosting drops a called allele (RM674).
   - **Literature, proposed blocking:** L1 an image dropped as an inline figure with no gap (RM767; re-run by the lead); L2 instance 1, a worksheet's too-small dimension tag; L3 a tar directory entry counted as unread (one line).
2b. **Update 03:40 UTC: the whole round is placed** (species dc149187, literature 7d4dc64d, both on main in `ROADMAP_0_16.md § The review round of 0.16`: **that section is the specification of every fix**, and where it differs from a reviewer's repair, it wins: S1 and S2 do). After the fixes: **one short second round, the last**, one reviewer on the merged fixes only, beside the full suite, the known issues in its brief; its classes go to the pm.
   - **In flight, three things:** (1) the **traits build** under Codex in `.worktrees/016-r1-traits` (RM775 to RM780, brief `data/interim/brief.md`, item file `data/interim/item-traits.md`; the `builds` watcher says its end; then read the diff, `codex-build.sh accept`, `land-build.sh`). (2) an **Opus filing agent** writing every other placed class as an `RMn` in `.worktrees/016` with `file-item.py`, bodies in `data/interim/filing/`; its filings are **uncommitted** there until committed by path (`docs/ROADMAP.md docs/RM_TOC_700_799.md docs/RM_TOC.md`); if it died, `git -C .worktrees/016 diff --stat` and `grep -c '^## RM' docs/ROADMAP.md` say how far it got. (3) **CI 52667494594** on `89b727aa`.
   - **Unpushed on `0.16`:** `1c814710` (the six traits filings), `b8c9944e` (the ancestry builder script's snapshot default). Push after CI concludes, then dispatch CI again.
   - **Builds still to start**, worktrees `016-r1-ancestry` and `016-r1-lit` prepared off `0.16` and empty, each waiting for its items' numbers: **ancestry** (A `ancestry_site_allele`, B the `correction` text), **literature** (L1, L2.1, L3, L6's text), then **species** in three: S2 with S5 (small), S1, then S3 **after S1 lands** (both touch the enricher's `enrich/orchestration.py`). At most three Codex builds at once.
   - **Before the cut, literature:** L1 as proposed; L2.1 `reset_dimensions()` on both views; L3; L6 as text (the `__main__` guard in INTEGRATION_0_16 and ENRICHER; the 200-file cap covers loose files). L2.2 to L2.4 are 0.17 and a known issue in INTEGRATION § 3; L2.5 is no gap at all (ENRICHER and § 3 say a table printed as an image is not read). **Species:** S1 (a row stating no ALT is answered by a bound record at its coordinate; the enricher judges every distinct ALT list under the key and binds the sorted union of those judged `same_event`; the bare coordinate only when no row states an ALT), S2 (when a `variants.csv` row is described all three cells come from `variants.csv` alone; haplotype readers join on `variant_chrom`, `variant_start` and the allele: INTEGRATION_0_16 lines 219-220 and CONSUMING say otherwise today; the two-extent-rows case documented, not changed), S3 as proposed, S5 (`other_assembly` counts only when no locus survives).
2c. **Update 04:19 UTC: every placed class is an item, and the fix builds are going.** RM775 to RM799 are filed and committed on `0.16` (`1c814710`, `44e279c1`, `211a028e`); the last six (0.17's L2.2-4, L4, L5, L7, L8 and 0.18's T7.1) are being filed into a new index page, `docs/RM_TOC_800_899.md` (linked in `RM_TOC.md` and `mkdocs.yml`; **uncommitted in `.worktrees/016` with `docs/ROADMAP.md`, the new page `git add`ed**: commit by path when the filing ends). The consumers' preview is out at `89b727aa` (correspondence, 656571077); CI 52667494594 was green; tell correspondence when the note moves.
   | Build (worktree `.worktrees/016-r1-…`) | Items | State |
   |---|---|---|
   | `traits` | RM775 to RM780 | **built, diff read by the lead and accepted on reading; `codex-build.sh accept` running** (log `data/interim/accept.out`); green → `land-build.sh` |
   | `ancestry` | RM781, RM782 | Codex running |
   | `lit` | RM787 to RM790 (and the § 3 known issue and the image-table limit, by RM790's brief) | Codex running |
   | `sv` | RM784, RM786 | Codex running |
   | `s1` | RM783 | **prepared, brief written (`data/interim/brief.md`), NOT started**: start when a slot frees (three Codex at once) |
   | (not prepared) | RM785 (S3) | **after `s1` lands**: both edit the enricher's `enrich/orchestration.py`. Prepare off `0.16` then, copy `species.md`, `split.py` and the pm's placement in as for `s1`, brief from RM785's entry |
   Each build: read its diff against its item and the pm's ruling, then `accept` (one acceptance at a time on the machine), then `land-build.sh`; merge `0.16` into a build branch first when a sibling landed. After the last lands: push, dispatch CI, tell correspondence the note's commit, then **round 2** (one reviewer, the merged fixes only, the known issues in its brief).
2d. **Update 05:32 UTC, and this supersedes 2c's table.** Every placed class is filed, RM775 to RM805, pushed on `0.16` at `784c142e`. **`0.16`'s local tip is `0e87ece8`, two landings ahead of origin, unpushed** (push when the next lands; then `gh workflow run ci.yml --ref 0.16`).
   | Build | Items | State |
   |---|---|---|
   | `016-r1-ancestry` | RM781, RM782 (with the pm's extra CONSUMING sentence, 656604343) | **LANDED `87142be2`** |
   | `016-r1-sv` | RM784, RM786 | **LANDED `0e87ece8`** |
   | `016-r1-traits` | RM775 to RM780 | built and read; its full `accept` has run since about 07:10 UTC (`codex-build.sh accept-wait 016-r1-traits 5`); green → land |
   | `016-r1-lit` | RM787 to RM790 | built, read, the reviewer's probes re-run (run them with `PYTHONPATH=.:data/interim/review-lit`); its tests and guards were running in the background when this was written: green → land |
   | `016-r1-s1` | RM783 | **second pass building**: the pm replaced the subset clause (656609386: bind the alleles that agree singly, taken only from lists judged `same_event`; a row is answered when it shares one bound allele), plus scoring terms' ALTs as claims only and the field description. Brief `data/interim/item-s1-pass2.md`. Round 2 reads RM783 in its final form, so it lands before round 2 |
   | (not prepared) | RM785 (S3) | after `s1` lands, same file |
   **How these are landed (the lead's call, to save five serial full acceptances):** the reviewer's probe re-run on the build, the build's own test files with the guard set (`test_feature_corpus`, `test_new_public_names`, `test_doc_links`, and `test_old_reader_breaks`, `test_docs_site_nav`, `test_error_codes` where they apply) at `-n 2`, ruff, format, mypy, then `land-build.sh WT .worktrees/016 MSGFILE PATH...`. **One full acceptance over the merged `0.16` and CI come after the last landing, before round 2's verdict.** Still to file: the two-anchor item from RM783's residuals (a minor, parked), and RM799's settled repair into its entry (an `authored_ident` given as an array is read as the list it holds).
2e. **Update 06:13 UTC, and this supersedes 2d's table: four of the five fix builds are LANDED and pushed; `0.16` is at `6513ab5a` on origin.**
   | Landed | Items | Merge |
   |---|---|---|
   | ancestry | RM781, RM782 | `87142be2` |
   | structural extents | RM784, RM786 | `0e87ece8` |
   | supplements | RM787 to RM790 | `ebb18ec6` |
   | traits (full acceptance green: 16,446 passed) | RM775 to RM780 | `65b805d7` |
   | RM783, in its final form (two Codex passes; the pm's 656609386) | RM783 | `db2b0899` |
   **Still building: RM785** (S3, the mirrored locus split before hosting) under Codex in `.worktrees/016-r1-s3`, brief `data/interim/item-s3.md`; the reviewer's `split.py` is in its `data/interim/review-species/`. When it ends: read the diff against the pm's row S3, re-run `split.py`, run `enricher/tests/test_authored_event.py compiler/tests/test_authored_event.py` with its own tests and the guard set, ruff, format, mypy, then `land-build.sh`.
   **CI 52691124543** runs on `65b805d7` (four landings, without RM783). **A push to `0.16` cancels nothing** (CI's push trigger is `main` only; only a second dispatch on the same ref cancels a run), so push freely and dispatch once per state worth judging.
   **After RM785 lands, in this order:** push; `gh workflow run ci.yml --ref 0.16`; **one full acceptance over the merged branch** (`codex-build.sh accept` wants a build worktree: make one off `0.16`, or run the suite, ruff, format, key gate, mypy and strict docs by hand in `.worktrees/016`); tell correspondence the note's new commit (they hold the consumers' preview and send the newer commit); **round 2, the last** (the pm, 656569054): ONE Opus reviewer on the merged fixes only (`git diff 89b727aa..0.16`), read-only in a fresh review worktree at the merged tip, the known issues (INTEGRATION_0_16 § 3) and every 0.17/0.18 item of round 1 (RM791 to RM806) in its brief as already known; its classes go to the pm. `.worktrees/016-review/data/interim/review/BRIEF.md` is the template.
   Filed since: **RM806** (RM783's residual, two authored coordinates under one key; parked). Loose end, small: ROADMAP.md's older residual line "to file: refresh the stale `rs334_dosage` closure after RM732 · identify RM771 … · identify RM773 …" (about line 2082): the two "identify" parts are done (both ids are in INTEGRATION_0_16 now); whether `rs334_dosage`'s closure is stale has not been checked.
2f. **Update 06:56 UTC: RM785 is in a SECOND Codex pass, not landed.** Its first pass fixed S3 as placed (the reviewer's `split.py` cases are right now) and recorded a residual that the lead measured on three versions as a regression: `variants.csv` with two genotype rows of one rsID at the mirrored site (`A/AGGAGTC` and `AGGAGTCGGAGTC/AGGAGTCGGAGTC`), both orders: **v0.15.3 compiles under `strict`; 0.16 at `89b727aa` refuses one order; the first pass refuses both** ("locus … cannot host the authored genotype A/AGGAGTC"), while best-effort fills each row correctly. The compiler's strict check judges every recorded locus of a key against each row alone. Second-pass brief: `.worktrees/016-r1-s3/data/interim/item-s3-pass2.md` (a locus is lost only when NO authored row under the key hosts it; the proof is the round trip in both orders; the builder stops and reports if the lap cannot hold; `_pieces_for_calls` gets a public name). The probe is `data/interim/review-species/pair.py SCRATCHDIR` there. The pm is told (`wait:`, in `#just-dna-compiler>0.16`); if the pm places it otherwise, follow the pm. **If the builder reports the lap cannot hold, that is a design question for the pm, not a thing to loosen.**
   The kit pin is at **v0.8.34** (vendored triage tools equal). CI 52691124543 on `65b805d7` was still running at this stamp.
2g. **Update 07:36 UTC: RM785 is in its THIRD Codex pass.** The pm placed the regression as blocking (656646164) with four conditions: (1) a locus is lost when no `variants.csv` row is FILLED on it after `_settle_mirrored_spellings`, not when none could host it; (2) the check covers every one-to-many rsID, to be proven by the lap on an ordinary site in both orders, else confined to mirrors; (3) `locus_cannot_host_genotype` stays a warning under `strict` when the locus survives through another row, an error only when lost, never both; (4) `variants.csv` rows only. Plus: two rows neither fitting one recorded locus still refused; a sentence in INTEGRATION_0_16. Brief: `.worktrees/016-r1-s3/data/interim/item-s3-pass3.md`; all three passes are uncommitted in that worktree.
   **Measured by the lead (probe `data/interim/review-species/ordinary.py` there):** at an ordinary two-locus rsID with rows `T/T` and `G/G`, 0.15.3 and 0.16 both enrich ONE locus, the first row's, and refuse the other row under `strict` ("allele(s) G are not among the resolved alleles at this locus"). So the compiler half is proven on a hand-written two-locus `resolution.csv`, enrichment's choice of loci is left alone, and "an ordinary one-to-many rsID is enriched for its first row's genotype only" is a residual to file, the pm's to place (told, in `#just-dna-compiler>0.16`).
   When pass 3 ends: read Codex's point-by-point account, the diff of `resolution.py` (it grew to about 130 lines changed), re-run `split.py`, `pair.py` and `ordinary.py`, its tests (`enricher/tests/test_mirrored_genotypes.py`, both `test_authored_event.py`, `compiler/tests/test_resolution_matrix.py`) with the guards, ruff, format, mypy; then land. **CI 52691124543 on `65b805d7` concluded green** (the four landings without RM783).
   **Owed at the next reset, by the kit's rule:** `nightly.py retro-due --seat just-dna-compiler/lead` prints a `read:` line (2026-12-21, -23, -24, -25, -26, -29): the weekly retro (the kit's `rules/RETRO.md`) comes before the handoff. Context was at 60 % at 08:1x UTC; the lead holds the reset until RM785 lands.
2h. **Update 08:44 UTC: RM785 is in its FOURTH and last Codex pass** (brief `.worktrees/016-r1-s3/data/interim/item-s3-pass4.md`). The pm ruled on the third pass's two departures (656686618): **Q1 as built** ("lost means rejected by a row and filled by none"; the pm's own point 1 was wrong); **Q2 confined to mirrored sites**: the `single_fills` block that gave a row a locus key at ordinary sites comes out, the relaxation covers only loci at a position where the table records opposite events, the ordinary-site test turns round (still refused, both orders), one test added (a mirror plus an ordinary locus no row fits). **"Land it after the fourth pass without asking me again, unless a lap fails."**
   When it ends: `grep single_fills` finds nothing; re-run `split.py`, `pair.py` (strict passes and the lap holds in both orders), `ordinary.py`; `enricher/tests/test_mirrored_genotypes.py compiler/tests/test_resolution_matrix.py` both `test_authored_event.py` `compiler/tests/test_warning_codes.py` and the guards at `-n 2`; ruff, format, mypy; `land-build.sh` with every path of `git status` there (`compiler/…/resolution_step.py`, `resolution.py`, `test_resolution_matrix.py`, the five docs, `orchestration.py`, `placement.py`, and the untracked `enricher/tests/test_mirrored_genotypes.py`).
   Filed and pushed: **RM807** (RM785's residual, an ordinary one-to-many rsID enriched for its first row only; parked, both halves named). `0.16` on origin is `efa8d870`.
   **Round 2's reviewer starts with RM785** (the pm): the largest of the sixteen fixes, four passes, in both the enricher and the compiler.
2i. **Update 09:48 UTC: ALL SIXTEEN of round 1's fixes are landed; `0.16` is at `4a077ce1` on origin.** RM785 landed last (`eff2a6e6`, four Codex passes; the three probes and 313 tests re-run by the lead on the final tree). RM806 and RM807 are its and RM783's parked residuals. **Three things run now:**
   - **CI 52724308854** on `4a077ce1`. When green, say so under the lead's last post in `#just-dna-compiler>0.16`: correspondence then sends the note's new commit to the consumers.
   - **The full acceptance** over the merged branch: worktree `.worktrees/016-accept` (branch `build/016-accept`, locked, at the tip), `sh .claude/codex-build.sh accept-wait 016-accept 5`; the `builds` watcher says its end. It builds nothing: when green, unlock it (`git worktree unlock`).
   - **Round 2, the last:** ONE Opus reviewer, read-only in `.worktrees/016-review2` (locked, `build/016-review2` at `4a077ce1`), brief `data/interim/review/BRIEF.md` there, report to `data/interim/review/round2.md` (**a session that lost the subagent reads that file; if it is missing, start the reviewer again from the brief**). RM785 first, by the pm. Its classes: check each B-class by a run, send them to the pm, who places them once more; a blocker is fixed with its builder's tests and the lead's review, no third round, the rest ships as known issues.
   **Then the cut**, not before 2026-12-31 03:00 CET (the curators' notice), about 2027-01-03 by the pm's plan: 0.16.0 is a tic minor, so **the person publishes it** (the lead prepares the cut whole: `docs/RELEASE_CYCLE.md`, "How a patch is cut" below, `cut-release.py`).
3. **Review round 1 is RUNNING** (superseded by 2a to 2i; kept for the setup) since 03:2x UTC on `89b727aa`: four Opus reviewers (`model: "opus"`), read-only in `.worktrees/016-review` (locked by this seat, branch `build/016-review`), surfaces **ancestry, traits, species, literature**; the brief is its `data/interim/review/BRIEF.md` and each report lands as `data/interim/review/<surface>.md` there, so **a session that lost its subagents reads the reports from those files** (a missing one means that reviewer did not finish: start it again from the brief). The pm is told (in `#just-dna-compiler>0.16`). As each lands: check each B-class against the code yourself, send the pm the classes, build nothing before the pm places them. `015-review` and `015-review2` are unlocked.
   The paragraph below is the plan this replaced.
   **The first review round is next** (RELEASE_CYCLE § Minors step 5: at most two rounds, error classes never single instances, the pm places every class before any fix is built). 0.15's round used a read-only review worktree (`.worktrees/015-review`, still locked by this seat: its work is long done, so unlock it and `015-review2`). **On Fable every subagent is started with `model: "opus"`.** Give the reviewers the known issues (INTEGRATION_0_16 § 3: none yet) and the two classes this session already found, so they are not reported again.
4. **What RM761's example found** (`f1dbe5e4`, then `89b727aa`): the compiler published `manifest.stats.clin_sig_counts` and `clin_sig_variant_counts` as `{}` for a module with neither a variant row nor a gene-bearing table (the `if` in `validate.py` is gone; in the CHANGELOG entry and INTEGRATION § Corrected derivations), and `assets/consumer_join` needed 78 windows and 504 records for the panel's sites (cut from `clinvar_20260627.vcf.gz`, fetched from NCBI's archive because the local snapshot is 2026-12-08 now; the download is kept in `.worktrees/016/data/input/clinvar-20260627/`, git-ignored, and the throwaway script was in the session's scratchpad: its method is the dated paragraph in `test_consumer_join.py`'s docstring).
   **A class for the review round, not yet filed:** `Stats(...)` in `compiler/manifest.py` reads eleven keys through `vstats.get(key, default)`. That default is what hid the missing tier maps (`@lookup-with-a-default-hides-a-new-member`). The `if` is fixed; the lookups still default. Hand it to the reviewers as a class, or file it.
5. **The model: Fable 5.2** (`eeb28198`, the seat table; the person through the bosun, 656517820: "No. Either fable or 5.5; no opus 5"). The kit's text for this case is D430 (ea1fd879d on the kit's trunk): a seat flagged at once after its clear, by its own work, stops clearing and works on. If Fable is flagged, tell the bosun in `#agent-chat>safeguard` and stop; the seat then goes to 5.5.
6. **The kit pin is at v0.8.32** (moved 02:1x UTC; the four vendored triage tools equal the kit's).
7. **Parked:** RM769, RM772, the rest of RM771, RM653 part 1. RM761 and RM762 leave at the cut if just-vcf 0.4.0's scope has not taken their reader.
   Still owed and still unanswered: whether **`CLAUDE.md`'s** "no sample data" line may say what D43 decided. Asked in chat, not a desk question; until it is answered, do not edit that line.
8. **Lessons.** **A push to the minor branch starts no CI**: dispatch it, and look for the run before reporting "CI is running".
   **`pgrep -x pytest` answers for the whole machine**: a dozen agents run pytest here. Wait on the pid.
   **A process in state `T` that nobody of mine stopped is a hold, not a hang**: read `ps -eo pid,stat` and find who sends the signal before diagnosing uv; a stopped `uv run` also holds uv's project lock, so every other `uv run` in that worktree hangs behind it. The film pause (the sysadmin's `film-freeze.py`, on the person's word) is that hold: start nothing heavy while `pgrep -x haruna` finds the player, and never SIGCONT against it.
   **A reference example is a probe**: the corpus sweep (119 passed) said nothing; the whole suite found a compiler defect CI could not see, because no example had reached that branch. The whole suite before an example's commit, as the standing habit says.
   **"First" and "only" are claims to check with `ls`**: "the first module with no variants.csv" was false thirteen times over, and it is in `f1dbe5e4`'s message for good.
   **The consumer-join fixture names its ClinVar release in its filename**: check the local snapshot's `release.json` before cutting records from it.
   Check whether an artifact already exists before drafting it, and `ls` the branch, not the shared checkout. `compile` takes the output directory positionally. A new reference example needs `species:` and a `close`.
   Older lessons kept: read a CI run's own `startedAt` before calling it hung; a test's cost may be the walk, not the parse; a tmp wipe reads as 81 test errors (re-run with `TMPDIR` under the scratchpad); `.claude/keep-both.py` resolves text but does not `git add`; `git commit --only -F MSG -- paths` wants `-F` before the `--`; a warning text built from parts breaks the scenario corpus's whole-literal quote; never `git add .`, `-N` included; `test_new_public_names.py` fails mid-merge and passes once the merge is committed; never `uptime`. To do, `unattended`: the `**State:** … · **Owner:** …` line under each open ROADMAP item, for the kit's plan mirror (655936329).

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
