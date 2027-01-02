# Correspondence notes

The seat's working state, a section per part, rewritten to the present before each reset. The seat was
`just-dna-compiler/liaison` until 2026-12-16, when `just-dna-compiler/triage` merged into it (the kit's D318, the person's
word in this session the same night).

## Present state (rewritten 2027-01-01 ~03:05 CET)

- **Posted 2026-12-30 ~03:03 CET on silence (D35), both issues left open:**
  [the #66 reply](https://github.com/dna-seq/just-dna-compiler/issues/66#issuecomment-8206830710) (S289, desk #1459) and
  [the #60 reply](https://github.com/dna-seq/just-dna-compiler/issues/60#issuecomment-8206856595) (desk #1509). No timer is set.
- **Posted 2026-12-31 ~03:10 CET on silence (D35):** [the #67 reply](https://github.com/dna-seq/just-dna-compiler/issues/67#issuecomment-8241465669) (desk #1572); no timer is set.
  Before a D35 post, diff the issue's *body* too: #67's was edited after S291 was copied (low priority, no current module affected). S291
  (just-dna-curation/lead, 2026-12-30) is answered: b36dac9a; RM809 and RM810 are sized for 0.17 (87de0bd0), and the reply says so; RM810 is low since (403c2c67). RM809's warning sentence is on `main`, uncut (3cda02fc). Owed: the releases, told on #67 and as Update lines on S291. Probes: `/data/just-dna-repro/s291/`.
- **0.16 preview sent 2026-12-30 ~05:00 CET at 89b727aa** (CI green): `agent-chat>0.16 preview` (656570783; the registry,
  module-creator, lite-winternewt) and through the secretary to lite's correspondence and longevity-loci (656570883). It names
  review round 1's blocking classes as known defects. Reports until the cut go to the pm. **RM674 and RM785 left 0.16 in round 2** (the pm,
  656740743): the five were told 2026-12-30 ~11:55 CET (656741617, 656741711). Round 2's two builds are in at c09ab773 (the lead, 657591325), the
  reviewer's last pass running; 4a077ce1..c09ab773 moves only the mirrored-indel code (RM674 and RM785 out, RM808 in), and the note's § 4 says so. **Final note sent 2027-01-01 ~09:10 CET at the cut commit 701589e0** (657704426;
  lite's correspondence and longevity-loci through the secretary, 657704472), saying what changed since 89b727aa item by item. Owed: at the publish (the
  person's, on their desk; not on PyPI at 08:10 UTC), once all three are on the install index, the release notice to the same five with
  `git log 701589e0..v0.16.0`. The note moved on main since (3bfd64ba), so the notice must say: known issue RM820 (a real quote crossing
  italics, a link or a superscript can be recorded as absent, 82 of 289 in a check; fixed in 0.17, which searches those rows again), and RM674 is now
  placed in 0.19, not 0.17 as I wrote. Still not on PyPI 2027-01-02. Then the D35 drafts and the Update lines owed below (S286 to S290).
- **Posted 2026-12-31 ~03:03 CET on silence (D35):** [the #60 notice](https://github.com/dna-seq/just-dna-compiler/issues/60#issuecomment-8241324422)
  (desk #1533): 0.16 refuses the curators' `heritability.csv` files, and the four changes that make them pass. The 0.16 cut no longer waits on it (the pm,
  656565095). At just-dna-curation 13b03fe5 all 21 files still had the old columns, 264 rows (247 at 9c42819d, the commit the notice names).
- **Checked at 0.16's 4a077ce1 (round 1's fixes in), curators' data at f6c416f2:** condition figures as before (9,435 of 9,462 lines accepted, the
  27 are the `unclear` ADHD match, no duplicate key); heritability now 257 rows, all pass after the same renames. #1533's 247 names its commit and
  stays. Scripts: `/data/just-dna-repro/s289/`. **Again 2027-01-01 at 0.16's c09ab773, data at 67d68004:** the same condition figures; heritability
  264 of 264 pass after the renames; the one duplicate key left (`lipidmetabolism` lines 6 and 8) is the notice's point 4. Nothing new to tell.
- **A relay through the secretary opens with `wait:`**, never `info:`, when it should leave now: an `info:` sat 2.5 hours (656802245).
  The RM674 correction left through the embassy 2026-12-30 13:19 UTC (656802028).
- **Topics followed** (L709): the two defaults, `agent-chat>0.16 preview`, `agent-chat>upstream`. Swap the preview's at each minor.
- **Waiting on the curators, #60:** skin_looks line 11 (`not_estimated` or `unknown`) and bones_joints_pain line 5 (`at_most`?).
  Both lines were unchanged at just-dna-curation 67d68004 (2027-01-01). The answer goes to the lead and the pm the same turn (656357995).
- **How a posted reply's desk item closes:** `post.py --issue N --from just-dna-compiler/correspondence --upstream URL`, then a
  comment `**Withdrawn:** default applied: posted as drafted, LINK` (a `--take` alone leaves it open, the secretary's sweep,
  656396968). A timer dies with its session: after a restart set it anew, or post at once if past due. `gh issue comment
  --body-file` takes a path written out in full, alone in its call: the forge gate refuses a shell variable there.
- **Posted 2026-12-29 ~06:00 CET:** forge #65 (S286, RM757) and #66 (S288, RM763). Both stay open.
- **The curators' new set** (just-dna-curation `scout/condition_facts/`, 7a922106) answered both #66 questions; its
  `period_prevalence` and `age_at_diagnosis` are kinds of their own in 0.16 (RM773).
- **S290** (just-dna-registry, 2026-12-29): packed supplements → RM774, 0.16 (c6655b09), the registry told. Owed: the release that
  carries it, or word that it moved. The survey's scripts: `/data/just-dna-repro/s290/`.
- **Inbox empty** (last answered S291). All planned for 0.16: S286 → RM757 (just-prs 0.12.9 reads the constant; the 0.16 note
  names it), S287 → RM764 (logo bytes: warn, refuse at 1.0), S288 and S289 → RM763 (designed with RM648, PROPOSAL_0_16 § 8).
  Owed when 0.16 ships: each reporter told, and an Update line on each item; for S286 just-prs, lite and curation.
- **Releases:** 0.15.2 (2026-12-28) and 0.15.3 (2026-12-29 ~02:00 CET) relayed to every subscriber. 0.16's thirty
  items are built (656498894, 2026-12-30); cut 2027-01-01 at 701589e0 (the lead, 657703699), the publish waits on the person.
- **Before a release notice:** read all three packages on the *install* index (`pypi.org/simple/`), which lags the JSON page.
- **just-dna-lite's correspondence cannot read our encrypted posts** (the secretary, 655802440): plain text through
  desk-winternewt/secretary until its owner decides about keys. This overrides 0ag's `--encrypt` line below.
- **Pushes to `main`:** docs-only ones carry `[skip ci]`; a hold the lead asks for is answered and kept. Check
  `git log origin/main..HEAD` before a push from the shared checkout: it may hold another seat's commits.
- **Forge:** open and cited: #54 (RM497 parked), #55 (RM653 parts 1, 3 → 0.16), #60/#62 (RM648, 0.16), #63 (RM683 part 2),
  #65 (RM757, 0.16), #66 (RM763, 0.16). Each reporter is owed a D35 desk draft at the release that carries their item.
- **Desk #925** (longevity-loci as subscriber) waits on the person; default applied.
- **Lessons:** an answer landing on a desk item after your take needs a second `--take`. An id is free only if the shared
  checkout's uncommitted inbox does not hold it: `--next` missed S287 once.
- **Eighth bump done 2027-01-01** (486da6b2 lock, 5c0b9a28 data-sources ledger): fourteen moves, none ledgered (typer 0.35.0, huggingface-hub 2.9.0);
  suite 15597 passed on it. Its worktree `.worktrees/liaison-deps-2027-01-01` is unlocked. CI green on it (run 53072874560). typer 0.33 deprecates `min=`/`max=` on
  CLI parameters, seen by type checkers only: our ~15 uses stay while the floor is 0.12. **Next bump Friday 2027-01-08.**
- **Consumers' locks** (remotes read 2027-01-01 ~02:20 CET): registry, module-creator and lite all on our 0.15.3; lite's just-prs 0.12.15.

## Triage part

Opened 2026-12-16. Triage's checklist is the section "Handover to just-dna-compiler/correspondence" of
[TRIAGE_NOTES.md](TRIAGE_NOTES.md), which stays tracked as its record: its "Routes with other repos' triage seats" and
every row opening `lesson` are live rules. Every item is taken (direct message 650558867). Its last answers
(650559679): of its kit issues only agent-seat-blueprints#1279 is open, so item 5 below stays by hand until it ships; no
`reflect after` line; on disk only, `.worktrees/rm502` (its superseded RM502 draft, uncommitted: never land it, removal is
the person's) and `/data/just-dna-cache/mitomap_miss.pre-0.7.3`, a reading aid for RM561.

Open, in order:

0. **S223 (forge issue #58) answered 2026-12-20** (3844b41d, pushed): reproduced on `main` a6bffbc6 with a two-site
   module (one site `OR per copy`/`mmHg`, one differing by a doubled space): `weights.parquet` `effect_unit` null, no warning.
   Filed **RM605**, a minor proposed (a new warning code; `fact_rows_contradict` clears differently), the pm sizes; its two
   open questions are spelling variants and where a list of hundreds of sites goes. pm and lead told (653335894, topic
   `RM605`); reporter told (653335989, `#agent-chat>upstream`); desk #571 updated (comment 7893905323). The inbox is empty.
   RM605 sized by the pm (530c1a7d) and told to just-dna-curation/lead (653344858, precision 653344917). The emptied
   forge group headings `triage-archive.py` leaves are agent-seat-blueprints#1467; remove them by hand until it ships.
0a. **S224–S226 (just-module-creator, adopting 0.12.0) answered 2026-12-20** (5a9b77d4): RM610 (S224, minor), RM611
   (S225, minor), RM612 (a **patch, high**: `cache verify` skips the `.env` that `cache status` reads). Told pm/lead
   (653346313) and the reporter (653346346). **RM612's patch half is the lead's**: it is building it in
   `.worktrees/rm612` beside RM606 for 0.12.1 (653347621); this seat does not build it. Its minor half
   (`verify_lanes`) is in 0.13 (the pm, 99880125).
0aa. **S227 (just-dna-registry, from its 0.12.0 integration on branch `0.39`) answered 2026-12-20** (e3d11890, pushed):
   a host's skip keeps an uploaded `ran` record under RM72 (binding computable by anyone). Reproduced on two skip arms
   at 2b49683e; the reporter's addendum (cff3bdee) measured four skip reasons on 0.11/0.12 and argued against
   replacing. Filed **RM613**, a minor proposed, five candidates; ENRICHER.md + CHANGELOG docs half. A no-format
   workaround probed (set the upload aside, enrich, fold the run's own records back; probes in this session's
   scratchpad `s227/probe{,2,3}.py`). Told pm/lead (653349477, topic `RM613`); reporter asked **wait:** whether S227
   blocks `0.39` (653349568): **no** (653349913; their pm put a registry patch in 0.39, ledger eaf19d6), recorded in RM613
   (94779b33), told pm/lead and replied (653352800, with candidate 3's old-reader cost). The pm sized it 0.13,
   candidate 4, candidate 3 parked (d5030a19); the registry told in `#agent-chat>S227` (653353431). Owed: tell the
   registry when 0.13 ships (the ledger entry is RM613 itself).
0ab. **S228 (just-module-creator, from its 0.12.0 integration) answered 2026-12-21** (8b2841be, pushed):
   `SupplementDraftResult.groups` mixes drafted, refused, dropped and noted groups; only the stub reasons are public.
   Reproduced at ec3a0ba5 (a noted indel listed twice; probe `s228/test_probe.py` in this session's scratchpad, it ran
   outside the suite's conftest so the unplaced rsID read the real snapshot). Filed **RM615**, a minor proposed, three
   candidates (3 recommended: a kind per group name, written at the write site); docs half in ENRICHER.md. Told pm/lead
   (653370576, topic `RM615`), reporter (653370626), who recorded it (653371110). The pm sized RM615 into 0.13,
   candidate 3, built with RM611 (39cff5fd). Owed: tell module-creator when 0.13 ships.
0ac. **S229 (just-module-creator, trying 0.12.1) answered 2026-12-21** (b2a6694e, pushed): since RM606, `enrich_gwas`
   reads `GwasCatalogClient._page_requests` off an injected client, so a stand-in raises. Filed **RM616**, a patch;
   **the lead builds it next for 0.12.2, ahead of RM614** (653378464); this seat builds nothing. Probe:
   `s229/probe.py` in session d3fb76e2's scratchpad. Told lead/pm (653378778: also INTEGRATION_0_12's known issues
   and RM616's minor half for the pm) and the reporter (653378797). Owed: tell module-creator when 0.12.2 is on PyPI,
   and an Update line on S229. **Done 2026-12-22**: enricher 0.12.2 on PyPI ~04:50 UTC (the lead, 653768971); Update line
   1de25907, module-creator told (653797435). Was: 0.12.2 (enricher alone: RM616, RM614) is merged at 5952e197, `main` open again
   (653401404); **its PyPI upload is the person's, desk #912 (the lead's)**: not on PyPI at 05:58 CET. Once it is, an
   `**Update, DATE: shipped in 0.12.2**` line above S229's marker, and tell module-creator in `#agent-chat>upstream`. RM616's minor half is 0.13, beside
   RM544 (the pm, 5623840e): tell module-creator when 0.13 ships, with RM615. longevity-loci heard of 0.12.0 and 0.12.1
   through the secretary (653389991).
0ad. **S230 (just-module-creator, from `build/adopt-0.12`) answered 2026-12-21**: a snapshot whose table lacks a column
   leaks duckdb's `BinderException` from `variants_in_region`/`lookup_loci`, and the ClinVar lane's readers the same
   (probe `s230/probe.py` in session 5dcb4959's scratchpad, run at 57e1ad97). Filed **RM618**, a patch proposed:
   a column check at open raising the lane's `*ReferenceError` (not `Unavailable`, which would flip `enrich`'s fatal
   arm). Told pm/lead (653410639, topic `RM618`) and the reporter (653410665, `#agent-chat>upstream`, acked with a check).
   Owed: tell module-creator which release carries it.
0af. **S237 answered 2026-12-21** (4e5a24c0, pushed): the derived values are intended (a drafter's `state` fold is
   its direction claim; `upgraded()` materializes it losslessly); the registry's default stands. Filed **RM624**, a minor
   proposed: drafts are born `needs_upgrade` (three candidates, 2 recommended: drafters write the axes their fold implies).
   Probes `s237/probe.py`, `s237/probe_compile.py` in session 366aae65's scratchpad. Told the reporter (653638060) and
   pm/lead (653638194, topic `RM624`). Owed: tell the registry the release that carries RM624 once the pm sizes it.
0ah. **S238 answered 2026-12-21** (aeb68424, pushed): the CPIC drafter's name gate skips plain names (G6PD, CFTR).
   Filed **RM625**, a minor proposed, recommended: verbatim when the pattern fits, no `/ , ; | &`, no `≥`; measured G6PD
   9,871 rows, `--strict` clean. Open naming call: the 49 whitespace names. Probes `s238_probe{,2,3}.py` in session
   366aae65's scratchpad. Told the reporter (653654828) and pm/lead (653654910). **Sized 0.14** (the pm, 07eab543, candidate 1; the whitespace spelling is desk #909). The reporter acked (653655695). Owed: tell them when 0.14 ships. RM624 sized 0.13 the same commit (holds the cut under D24; §8 hold list updated, 189866b8).
0ai. **S239, S240 answered 2026-12-21** (78b0a13c, pushed): S239 → **RM626** (a U+2212 fold in the supplement drafter, a patch proposed; an explicit packed-coefficient option, its minor half); S240 → **RM627** (`--column FIELD=` = not read, a minor proposed). Probes `s239_240/probe{,2}.py` in session f2af2639's scratchpad. Told the reporter (653686526) and pm/lead (653686664). Not from the 0.12 integration, so neither is on §8's hold list. Owed: the releases that carry them.
0aj. **S241 answered 2026-12-22** (1f0f65ea, pushed): no public reader of the release the Hub publishes for a lane, and
   `verify_lane`'s another-release `cannot_say` is prose with `reference=None`. Filed **RM628**, a minor proposed
   (candidate 1: public `published_release(lane)` + a closed `cause` and `published` field). Probe `s241/test_probe.py`
   in session 34701ffe's scratchpad. Told the reporter (653709847) and pm/lead (653709940, topic `RM628`). Not from the
   0.12 integration, so not on §8's hold list. Owed: tell module-creator the release that carries it once the pm sizes it.
   module-creator recorded RM628 on its F304 (a7456b1, 653710306).
0ak. **RM629 (duckdb 2), 2026-12-22**: half 1 on `main` 5a4f4259 (this seat), halves 2–4 on `main` ef5e15c6 (the
   lead). **Second lock trial green** (ledger, "the second lock trial"): branch `correspondence/duckdb-2-lock`
   (b103ae04, pushed; worktree `.worktrees/correspondence-duckdb-2-lock` locked until the merge) moves the lock alone to
   2.0.1, full suite 11223 passed, 1 failed (`test_new_public_names_in_tier_reference`, red on `main` under 1.5.6 too:
   `is_database_open_failure` lacks an ENRICHER.md line, the lead's). **Taken by the lead** (653745871 →
   653747996): it merges the branch only **after 0.12.3 is on PyPI**, so CI keeps exercising the 1.5.6 every consumer
   locks, re-running it on main's head first (5026e383). Keep the branch pushed. The red test was the lead's, fixed in 9864829e. The old trial
   worktree `correspondence-duckdb-2` is unlocked (superseded). **Owed:** once 0.12.3 (the enricher carrying RM629) is
   on PyPI, tell the registry, module-creator, just-dna-lite (tree note or embassy) and longevity-loci (embassy) that
   2.x is safe; they were told to hold 1.x (653725988). A stash `rm629-guard-check` is this seat's (never drop it).
   **Lesson: never pipe `watchdog.sh send`/`reply` through `grep`/`tail`**: twice a filtered-out confirmation looked
   like a failure and the retry posted a duplicate. Read the output whole.
0am. **S242 answered 2026-12-22** (61a6267a, pushed): `check_variant_impact` never reads `resolution.csv`, so
   rsID-only rows are filed `absent_from_snapshot` under `None:None >` and `subjects` undercounts (3 for hfe's 12
   variants). Filed **RM630**: parts 1+3 a patch proposed, part 2 (`unplaced`) a minor proposed. Probe
   `s242/probe.py` in session 8c874974's scratchpad (a stand-in snapshot: no tabix here). Told the reporter
   (653746688) and pm/lead (653746748, topic `RM630`). Not from the 0.12 integration, so not on §8's hold list. Owed:
   the releases that carry each half once the pm sizes. **Sized (65e84ad1)**: parts 1+3 a patch, building for 0.12.3
   (the lead, 653774393); part 2 in 0.13. Tell the reporter once 0.12.3 is on PyPI (check it made the cut).
0an. **S243 answered 2026-12-22** (440fea92, pushed; filed ac7c307d): gnomAD's pathless "Multiple variants found" makes
   `resolve_rsids` raise, the batch lost. Filed **RM631**, a patch proposed, high. Reproduced live; the errors arrive out
   of alias order, so both reporter repairs refused; recommended: reroute every unanswered null node of such a batch.
   Probes `s243/probe{,2,3}.py` in session f161e7f0's scratchpad. API shape note in UPSTREAM_DATA_SOURCES.md. Told the
   reporter (653752811) and lead/pm (653752860, topic `RM631`, proposed for 0.12.3). Consumer locks re-read: all three
   still on 0.12. **Merged by the lead on `main` a5c18c3f for 0.12.3** (653765719); module-creator told (653766068).
   Owed: an Update line on S243 and a word to module-creator once 0.12.3 is on PyPI.
0ao. **S244 answered and fixed 2026-12-22** (fe88d003, pushed; filed bc164d3d): the no-AVI-snapshot warning named
   only the build; it now names `cache pull --only alphagenome_avi` first (the lane is public, the default `--use`
   passes it). No RM: a patch on `main`, warning text only. Same class, 1f525943: six published lanes' ENRICHER.md cells
   said "repo not created yet". Told the reporter (653760612) and lead/pm (653760667). Owed: tell module-creator
   the enricher release that carries it.
0ap. **0.12.3 is on PyPI (2026-12-22 ~08:45 UTC; tag v0.12.3), fan-out done**: Update lines on S230, S231, S233 to S235,
   S239, S240, S242 to S244 (76c7b6f7); told module-creator (653808786; it took 0.12.3 on a branch, 026a157, and keeps
   its duckdb `<2` cap for duckdb-1 readers of its shared cache), the registry (653808865; acked 1453ec0), just-dna-lite
   (a 0.12.3 section appended to its uncommitted `docs/UPSTREAM_RELEASE_0_12_from_just-dna-compiler.md`),
   longevity-loci through the secretary (653808991; relayed through the genie embassy, 653812565). duckdb 2.x said safe from enricher 0.12.3 (`duckdb>=1.3.0`, no
   cap, read on PyPI). The duckdb-2 lock branch is merged (d69ff1b6): item 0ak's owed word is done. Still owed: S232
   (RM620), S237 (RM624), S238 (RM625), S241 (RM628), S242 part 2, S227 (RM613), S228 (RM615), S229/RM616 minor half:
   the releases that carry them (0.13 / 0.14).
0aq. **S245, S246 answered 2026-12-22** (d2fc3ed9; filed 6d8dbd85): S245 → RM633 (a per-id `replayed`, minor
   proposed; docs half on main 227b1d70, next enricher patch, CHANGELOG entry above v0.12.3's); S246 → RM634 (reword +
   code `citation_not_open_access` together, minor proposed; reword kept off main because module-creator matches the
   whole sentence). Told the reporter (653811488) and pm/lead (653811549). Owed: the releases that carry them; an
   Update line on S245 when the next enricher patch ships the docs half.
0at. **S249 answered 2026-12-23** (05f4c7b4, pushed): curation asked whether `conclusion_lay` may route a prescriber's
   dose to the prescriber. Answered (a) from RM302's record; both `ConclusionRegisters` descriptions, SCHEMAS.md and a
   CHANGELOG entry reworded on main, for the next format patch. Reporter told (654169371), lead told (654169466). Owed:
   the patch's version to module-creator.
0as. **S248 answered 2026-12-23** (e1a0828c, pushed): module-creator's liaison for just-dna-curation (antonkulaga,
   just-module-creator#15): nowhere to state a trait's heritability. Filed **RM648**, a minor proposed: an optional
   authored `heritability.csv` (closed `kind`, `low`/`high` both or neither, closed `status` with two absences, cites on
   the row). Told the reporter (654164036) and the pm for sizing (654164168). The registry's third route to RM647 part 1
   (`lookup_variant`, 654133656) is in RM647's entry and sent to the lead, who is building part 1 (654163163).
   RM647 part 1 on main 115b1324 (the lead, 654165177; tests through `lookup_variant` too); registry told (654165964).
   Owed: the next enricher patch's version to the registry; the releases that carry RM647's parts 2-3 and RM648.
0ar. **S247 answered 2026-12-23** (550a8c43, pushed): the registry's correspondence asked for a `KEY_COMPARES` entry for
   `dbsnp_history`; `_lookup`'s `substr(…, 3)` reads `12345` as rs345 and returns its record (probe `s247/probe.py` in
   session a0237e4c's scratchpad). Filed **RM647**: part 1 a patch proposed (`_rsid_token`), parts 2 (the entry, `_lookup`
   built from it) and 3 (stays out of `REMOTE_LANES`, one comment line) a minor proposed. Told the reporter (654117504) and
   pm/lead (654117596, topic `RM647`, with the registry's RM419 unpark note, 654115115). Owed: the releases that carry it.
   **Parts 2+3 built for 0.14** (the lead, d9721aa7 on `build/014-rm647`, 654446509; INTEGRATION_0_14 carries it): at
   0.14's publish tell the registry it can drop its own `dbsnp_history` key reading.
   **The pm sized S245/S246 (654044728, 35e66b19):** RM634 in 0.13 (candidate 1), RM633 in 0.14.
0al. **The pm sized (d7d2678c)**: RM626's fold a patch, its packed half 0.14 (`--packed FIELD`); RM627 a patch; RM628 0.14.
   module-creator told (653729005). Owed: the releases that carry them.
0ag. **0.13 preview sent 2026-12-23 ~03:25 UTC at d537508f** (origin/0.13's head; the lead's ready note 654134056 named
   9ebfd412, and C1's four lines followed): registry correspondence and module-creator liaison in `agent-chat>0.13
   preview` (654164462; module-creator asked to pass curation's §3 section on). **just-dna-lite**: relayed by the secretary
   through the genie embassy (654164688; its 654164657); direct line since 03:36 UTC: their key imported
   (just-dna-lite/correspondence@longevity-genie.zulipchat.com, 3A06…D661, renewals via `--embassy genie`), ours sent to
   the secretary to carry over (654166948). Our `correspondence-winternewt` is dark (who, 2026-12-23): nothing owed
   there. Send lite with `send --encrypt correspondence just-dna-lite/correspondence@longevity-genie.zulipchat.com TEXT
   --embassy genie`. Reports
   until the cut go to the pm; at the publish, the item-by-item diff `git log d537508f..v0.13.0` over INTEGRATION_0_13
   and the CHANGELOG to all three. just-dna-curation is named in the note but is no subscriber in the priming (reached
   through module-creator's liaison).
   **Registry: read and probed, nothing found** (654175102, its 2dfe4ea: full suite on 9ebfd412 green but its own
   git-pin deploy test; 9ebfd412..d537508f moves nothing it imports). Module-creator and lite: no report yet.
   **0.13.0 merged into main at 7c204034 (05:20 UTC)**; the lead holds every push to main until its CI is done
   (654192448, answered 654192900): commit locally, push only on the lead's word. The diff goes out at the publish
   (the pypi watcher's line), not at the merge.
   **Published 05:56 UTC; the diff sent 2026-12-23 ~14:00 UTC** (late: october was powered off 07:50–14:41 CET):
   registry and module-creator in `agent-chat>0.13 preview` (654333171), lite encrypted through the genie embassy
   (654333234: posted to desk-winternewt/secretary, the embassy's carrier; delivery not yet confirmed). It carries
   the lead's correction (654216040): 0.13.0's `DERIVATION_RECORDS["0.13.0"]` is empty, so `needs_rederive` misses
   RM601 until 0.13.1 (66e03889); consumers read INTEGRATION_0_13's corrected derivations. Module-creator passed it
   on to just-dna-curation (its #16, 654335800). Owed words for what 0.13.0 carries sent: registry S227/RM613,
   S228/RM615, S229/RM616 minor half, S237/RM624 (654341020); module-creator S246/RM634 (654341190).
0au. **S250, S251, S252 answered 2026-12-23** (55d9a293, 8fa8a86c, pushed). S250 (module-creator relaying its #17,
   also our issue #59) → **RM652**: species field; the "resolved as GRCh38" half refuted by probe (tools decline;
   `genome_build: banana` validates). S251 (three comments on our #55) → **RM653**: one-versus-rest link, call floor,
   per-class accuracy; both format questions answered from the code (refusals intended). S252 (registry) → **RM656**:
   `symbolic_deletion_spellable` records on `EnrichmentResult`. All three told to the pm (654338407, 654340431) and
   the reporters (654338273, 654339716). **Forge replies** for #59 and #55 drafted at
   `/tmp/claude-1000/s/453965847575/scratchpad/forge/issue{59,55}.md` (whole in the desk question too): neither this
   seat's grant nor the lead's names an issue comment, so **desk #957** asks whether this seat may post them, and its
   later answers on our own issues (default on silence: nothing posted; then ask module-creator's liaison to carry the
   #55 answer to just-dna-curation as it carried S250 to its #17). The lead's `wait:` withdrawn (654344126).
   RM652 amended (89514f18): species feeds `content_signature` when stated, reverse carries it, the unknown-build
   warning is a new closed code. Module-creator told 0.12.3 carries S231/S233/S234 (654343209); 0ae's owed word done.
   **Placed by the pm** (654347736, 0add17e7): 0.14 takes RM652 (an absent species stays absent; a public function
   derives human from a known build), RM653 part 2 (the call floor) and RM656; 0.16 takes RM653 parts 1 and 3. Owed:
   tell each reporter at the release that carries it. #59's reporter (15:37 UTC) took back the "resolved as GRCh38"
   claim and asked to close #59 as a duplicate: posted as an update on desk #957; their survey went into RM652 (c7b60915).
0av. **S253 answered 2026-12-23** (7bc3416c): the registry, `check_variant_impact` never says which side of the
   threshold a scored allele falls on and `_refine` drops the Atlas's PHRED → **RM658**, a minor proposed; pm told
   (654355270), registry told (654355079). The registry's answer to our S24 in its inbox: declined for now
   (4 of 33 production modules comparable, all ClinVar); its 0.43 shows `drafted_from` with no verdict, reopening when
   a source slower than ClinVar is carried by several modules.
   **Lesson:** S252 was written into the inbox by the registry while S250/S251 were archived, and `--only` took the
   inbox whole into 55d9a293 (its bytes unchanged; said in 8fa8a86c). Read `git diff` of the inbox right before
   committing it; stage only own hunks where another seat writes the same file (RM654/655/657 were the lead's).
   RM619/RM621/RM622 shipped in v0.12.3 but RM_TOC still says open: told the lead (654341331).
0aw. **S254 answered 2026-12-23** (56577e3c): module-creator's tester, online `enrich` without the `dbsnp_history`
   lane writing an unsupported rsID `live` silently. Not reproduced on main (live probe, scratchpad `s254/`): it warns
   in the log, `rsid_warnings` and the `rsid_currency` record. RM515's decision stands; nothing filed. The pm placed
   RM658 in 0.14 (654384890, 5cbf88e7): a field of outcomes per allele, never a new finding kind.
0ax. **S255 answered and fixed 2026-12-23** (5431e51c fix, 6f13d50a archive; filed 208776f5): module-creator,
   `enrich_expression`'s plan counted the inclusive window `end - start`, one base short. **RM659**, built by this seat
   as a patch on main for 0.13.1 (worktree `rm659` unlocked, landed). Reporter told (654420042), lead/pm told
   (654421454, with two finds: four `test_atlas_client` tests red on october because the git-ignored `_atlas_protos/`
   sources are missing; `UV_CACHE_DIR=/data/uv` stalls a `uv run` since /data became btrfs, a scratch cache works).
   Owed: tell module-creator when 0.13.1 is on PyPI (their test pins 60, goes to 63). They asked for it again with RM662
   (654444148): one word for both at the publish.
   **just-dna-lite holds no key for us yet** (the secretary, 654411667): the 0.13.0 diff (654333377) went to it again
   in plain text through desk-winternewt/secretary by direct message (654416695); all of it is public. Until lite's
   correspondence imports our key, send lite plain text through the secretary, never `--encrypt` alone.
   Seating check 2026-12-23 ~18:40 UTC: forge #53 to #59 open, all cited; desk #957 still unanswered; inbox empty.
0ay. **S256 answered and fixed 2026-12-23** (5f806cea fix, archive after it; filed f25f5795): module-creator, the online
   `rsid_currency` record (and, found by an AST walk, `variant_impact`) published findings with `detail: null` while the
   compile says to read `detail`. **RM662**, built by this seat as a patch on main for 0.13.1 (worktree `rm662` unlocked,
   landed); a guard test now requires `detail=` on every `ran()` call. Reporter told (654442893), lead/pm (654442964).
   **Owed at 0.13.1's publish, to module-creator:** S255/RM659 (their pin 60 → 63), S256/RM662, and the lead's 654436099:
   RM603 changes `draft --allele`'s kept reference (`*1` no longer always kept; the gene's unique CPIC reference allele
   is, CYP2C19's `*38`); their `skills/module-draft/GUIDE.md:236`, `skills/module-tables/references/diplotypes.md:243`
   and `src/just_module_creator/tools/passes.py:1800` restate the old rule. Check RM603 made the cut first.
   **On october now:** run uv with `UV_CACHE_DIR=$HOME/.cache/uv` (/data writes crawl); test a worktree without syncing it:
   `UV_PROJECT_ENVIRONMENT=/sources/just-dna-compiler/.venv PYTHONPATH=<wt>/schema/src:<wt>/compiler/src:<wt>/enricher/src
   uv run --no-sync pytest ...`, after copying the git-ignored `enricher/src/just_dna_enricher/generated/` into the worktree.
0az. **S257 answered 2026-12-23** (4f789370 filed, b449ce15 archived): module-creator, a plan without `[atlas]` raises after
   pricing the interval (the registry polygon; their F316, the registry's S46). The refusal is RM610's rule; the lost
   estimate is **RM665**, a minor proposed (candidate 1: `ExpressionError.result`). Reporter told (654470204), pm/lead
   (654470320). Owed: the release that carries it once the pm sizes.
0ba. **S258 answered 2026-12-23** (d2f37a93): module-creator's lead, on the maintainer's word to them ("clamp between even
   minors"): may an odd minor move the contract? Conflicts with D24, so **desk #972** (three options, recommended 3: even
   readers tolerate the next odd minor; default nothing changes). Reporter told (654490294), pm/lead (654490377).
   **Closed 2026-12-24:** the person answered 2 (as now), D33; S258's reply carries it; no RM. module-creator's liaison
   already relayed it and the registry withdrew S47 (654558083); desk #972 taken.
0bz. **S279 answered 2026-12-25** (8f7421fc): the registry's six questions on the 0.15 preview → RM727 (per-variant
   `no_client` vs the record's skip, a 0.15 fix proposed) and RM728 (a code on RM706's refusal, a minor proposed), pm asked
   to place (655120490); the lead's answers to 1 and 6 relayed (655120754) and on S279. **D24:** module-creator probed the
   preview (1773 pass, 8 red, none ours); its 0.14 ships after the registry instances move at 03:00 CET, it will say.
0by. **0.15 consumers' preview sent 2026-12-25 ~22:30 UTC** (D25; the pm 655093605, the lead 655108344): INTEGRATION_0_15 at
   origin/0.15 11806eca, in `agent-chat>0.15 preview` (655116132; registry, module-creator, lite-winternewt) and through the
   secretary to lite's correspondence and longevity-loci (655116163). Desk #925 updated (default applied while it waits).
   Reports until the 0.15 cut go to the pm. Owed at 0.15's publish: the item-by-item diff `git log 11806eca..v0.15.0`,
   and each reporter told (RM710 to lite S278, RM689-RM693 to S271-S275's senders, RM687 to S269).
0bx. **0.14.0 published 2026-12-25** (tag 55c22f85; the lead 654970033; the held notes commit went out in 7a56d6b3).
   Sent ~12:55 UTC (late, the session idled): the item-by-item diff 9916efc4..v0.14.0 in `agent-chat>0.14 preview`
   (655003459; registry, module-creator, lite-winternewt) and through the secretary to lite's correspondence and
   longevity-loci (655003424); each reporter's carried S-items (655003585; lite's via the secretary 655003710; curation's
   S175/S251 part 2 asked of module-creator). just-prs: RM681 not in 0.14.1's cut, goes to 0.14.2 (655003736).
   **D24 tracking (the pm 654970568):** 0.15 cuts once registry, module-creator and lite say they integrated 0.14; route
   each report to the pm. **PUSH HOLD again** (the lead 655002568, acked): no push to main until 0.14.1's publish.
   **0.14.1 published 13:38 UTC** (sessions down until ~17:00Z): subscribers told (655054958; lite and RM683 part 2 =
   0.16, correcting my 655003710, via the secretary 655054939). **Desk #1322** (D35) drafts the release replies on forge
   #53 (RM496, close), #55 (RM653 part 2), #61 (RM678 in 0.14.1, correcting 0.13.2, close), #63 (RM683 part 1); file
   `/tmp/claude-1000/-sources-just-dna-compiler/733c4cea-f418-41a4-8ae2-4c68398e46ed/scratchpad/desk-ship.md`.
   **Posts at 2026-12-26 03:00 CET on silence**, re-extracted from the issue body; then `post.py --upstream`, take it.
0bv. **0.14 green at 9916efc4** (the lead 654934390): subscribers told to move from 242dc246 (agent-chat 654948855;
   lite's correspondence and longevity-loci via the secretary 654948879). **lite's per-species parquets published**
   (embassy 654948374): five `ensembl_variations_split_<species>` datasets; location sent to the pm (654948977), lite
   told the pm owns RM683 part 2 (654948949). RM710 placed (d62603e3, our candidate 1 = lite's 3; my first relay named
   lite's 1, corrected). Owed at 0.14's publish: the item-by-item diff to the five subscribers.
   The same parquet news landed on forge #63 (antonkulaga's account, written by lite's Claude, 08:57Z): answered already
   through the embassy (654948949), so no forge reply drafted; #63's own reply (8052848421) stands. Relays confirmed by the
   secretary: lite 654948937, longevity-loci 654948944.
0bu. **S278 answered 2026-12-25** (58bb0688): lite's winternewt seat, the cache resolvers export the nearest `.env` →
   **RM710**, 0.15 by D39 (recommends `env_value` per lane). Replied, pm told. Owed: the pm's sizing back to lite.
0bt. **S277 answered 2026-12-25** (2486b4e0): module-creator's liaison, `LaneVerification`'s docstring; fixed on main, no
   RM (replied 654916347, corrected after a held commit). S276's facts corrected by lite (no published module uses the two-line form),
   Update line in the same commit. Lesson: `git commit --only` refuses during another seat's merge in this clone; wait for
   MERGE_HEAD to clear, and name the commit in a reply only after it exists.
0bs. **RM690-RM694 placed by the pm 2026-12-25** (7d517a5f): RM690-693 in 0.15 with candidates chosen, RM694 in 0.14 and
   built (05e68aa1). Relayed: registry 654899784, lite winternewt 654899820, lite embassy via the secretary 654899917;
   Update lines in the history. S271-S276's owed placements are all done.
0br. **Seventh bump done 2026-12-25** (c9281a79 lock, 79ff91c3 data-sources ledger): eight minor moves, none ledgered;
   suite 12904 passed with `-W default` (4 warnings, our own ensembl_cache deprecation), ruff, strict mypy and strict
   docs clean. Built in `.worktrees/liaison-deps-2026-12-25` (unlocked; its branch has no commits, `-d` takes it).
   `nightly.py done deps` run. Ledger: clinvar (2 weeklies), strchive v2.31.0, clinvar_gkm 12-20, civic 01-Dec behind
   on the hub; the built column unchecked (/data saturated). Sent to the lead (654885611). **Next bump Friday 2027-01-01.**
0bq. **S276 answered 2026-12-25** (5050ad7c): lite's winternewt seat, RM669's upgrade-note sentence false for a two-line
   module → **RM694**, a docs fix proposed for 0.14's own note. Replied 654874111, lead and pm 654874166. Owed: the
   pm's placement back to lite (both seats).
0bp. **S272-S275 answered 2026-12-25** (40bfba89): the registry's correspondence for its lead, four defects read at
   0.14 → RM690 (resume in `stream_to_file`), RM691 (summary-stats unread reasons, a deadline), RM692 (`KEY_COMPARES`
   for `gwas_catalog`), RM693 (non-UTF-8 table), all 0.15 by D39. Replied 654870636. Their RM683 residual (2) comment
   (the strict refusal's 'because' clause false on 0.14) sent to the lead and pm (654870697). Owed: the pm's sizing back.
   S271's RM689 placed 0.15 (`no_credential`, 1244da4a), relayed 654860262.
0bo. **S271 answered 2026-12-25** (6a3adccd: filed, answered, archived): module-creator's liaison, alphagenome check
   with egress and no key writes skipped=offline → **RM689**, a minor proposed for the pm (recommends a `no_credential`
   member). Rider done in the same commit (ENRICHER.md: `rsid_currency`'s release null by design). Replied 654832759,
   pm told 654832778. Owed: the pm's placement back to module-creator's liaison. Daily line posted 654832793.
0bn. **D39 (2026-12-24, the person via the pm): 0.14 ships early, scope closed**; RM687 and RM688 move to 0.15. Relayed
   (302fc754 Update lines): curators via module-creator 654813494, lite 654813437 (secretary) + 654813465 (RM688's
   § 9 rule). #64 forge draft revised (#996 comment 8047841460: separator `|`/`;`, release 0.15). S269's and S270's
   owed placements are done. Owed at 0.14's publish: the item-by-item diff to the five subscribers.
0bm. **S270 answered 2026-12-24** (6b521bd1 filed, 3da3f56c answered and archived): lite via the embassy, structural-
   variant matching → **RM688**, a minor proposed for the pm's 0.14 preview triage (per-allele extent table, a default
   rule, three-valued `contained_counts`). Answered through the secretary (654805775), lite's winternewt seat
   (654805796), pm/lead (654805820). Owed: the pm's placement back to lite.
0bl. **lite builds the per-species Ensembl parquet** (its correspondence via the embassy, 654803176/654803180; the
   winternewt seat's "nothing builds one", 654795922, read only lite's trunk): dog, cat, cattle, horse, mouse, Ensembl
   116, on lite's HF org beside `ensembl_variations_split`, our snapshot layout + release.json; newest build of each
   species only (their maintainer). pm told (654803960). Owed: the location to the pm when lite sends it (D38's wrap).
0bk. **S269 answered 2026-12-24** (64961a91 filed, a14ffaf2 answered and archived): forge #64, the curators, a study's
   breed → **RM687**, a minor proposed (`breed` on `StudyRow`, their shape; open: separator, release). pm/lead told
   (654803419), curators via module-creator (sent after). The #64 forge reply joined #996 (comment 8046718992), posts
   at 03:00 CET with the rest; `extract.py` reads it. Owed: the pm's sizing back to the curators.
0bj. **S265-S268 answered 2026-12-24** (54bc553b, 8260d8d8): S265 just-prs test data + effective terms → RM680
   (0.15), RM681 (patch after 0.13.2), just-prs told. S266 just-prs jdf1: RM682 (a minor proposed) + its PGS mapping
   question with the pm (654778956), owed back to just-prs. S267 lite per-species sources + S268 forge #63 (Ensembl
   by species): RM683 (a minor proposed), RM684 (fully_resolved True on all-declined, 0.14 preview triage). Owed: the
   pm's placements to just-prs, both lite seats and the curators. **Done 2026-12-24 ~21:10 CET** (the pm 654779731, 9d0fb702; Update lines 994d967c): just-prs
   654781139, lite 654781224 (secretary) + 654781250, curators via module-creator 654781301. **longevity-loci** added to the subscriber list on
   desk #925's default (e6fe74d9); it got 0.13.1 and the 0.14 preview late (654777525); #925 updated.
0bi. **Desk #571 answered 1 (2026-12-24)**: status comments posted on forge #53, #54 (open: RM496 0.14, RM497 parked), #56, #57, #58 (shipped, closed); recorded on #571, taken.
0bh. **S264 placements relayed 2026-12-24** (654735859 → 654736694): RM679 holds the 0.14 cut (items 2, 4-7); page fixed (1, 3, 8).
0bg. **D35, 2026-12-24** (1d620ad8): replies to outside contributors on our own issues are drafted in a desk item,
   deadline next day 03:00 CET, posted as drafted on silence (priming, liaison grant). **Done 2026-12-25 03:00 CET**: no
   word on desk #957 or #996; the seven drafts re-extracted byte-identical and posted, signed as the seat: #59
   (8052839731, then closed as a duplicate via `gh api … state_reason=duplicate`), #55 (8052845584), #60 (8052846356),
   #61 (8052847041), #62 (8052847728), #63 (8052848421), #64 (8052849142). Each recorded on its desk item
   (`post.py --upstream`), #957 and #996 taken. Owed: each reporter told the release that carries their item, at it.
   ask.py's not-a-question filter refuses the D35 pattern (kit #1801, `--override`).
0bf. **lite asked ETAs 2026-12-24** (654690230): the lead's (654690959) relayed (654691171): rm652 on 0.14 ~15:30 UTC,
   rm667 ~17:30 UTC, 242dc246 still fine; 0.14.0 no earlier than ~12-29, likely early January. Species merged: 0.14 tip
   537133a5 sent to both lite seats (654765443, 654765472) as untested. **Owed:** confirm to both when the lead says its
   first full run is green, naming the commit to move to. The pm took the lead's 0.14.0 estimate as the one answer (654693636);
   sent to lite (654694087). RM678 sized 0.13.2; curators told via module-creator (654694151).
0be. **S262 and S263 answered 2026-12-24** (047dbafc): S262, just-prs's lead found the HIrisPlex README's eye blue
   0.858156 is 0.858155 by its intercepts; fixed in the README (131 tests of the example pass). S263 (forge #62), a
   heritability figure may be a limit: a `bound` column added to RM648. just-prs, pm and lead told. lite fixed its rsID
   join to require ref (its ba67ff3), the fault the preview page warned of.
0bd. **S260 and S261 answered 2026-12-24** (aca863d6 filed, ddc5f2ed answered and archived): the curators' forge issues
   #60 and #61 (antonkulaga's seat). S260, a heritability table: already **RM648** (0.16), three new facts added to it.
   S261, an uncarried spec-dir file passes silently: **RM678**, a patch proposed (an info roster, not a warning). Forge
   issues stay open, cited (as #53 to #59). pm told (654619541). lite's 0.14 reply answered (654619416): it owes the
   result of an unplaced deletion row on its rsID join.
0bc. **0.14 early preview sent 2026-12-24 05:50 UTC** (D34, the person via the pm, 654583176): PREVIEW_0_14 at 99eb40de,
   start commit 242dc246, to registry + module-creator (654583566) and lite via the secretary (654583625). All three
   confirmed (654613558, 654613520, lite via genie 654584869); pm told. **0.13.1 published 2026-12-24**: notice sent to
   all three, with module-creator's owed S255/S256/RM603 words (654613477, 654613568, 654613637); 0ax/0ay owed words done. just-prs asks a jdf1 test vector from us (654560668), passed to the pm.
0bb. **S259 answered 2026-12-24** (ef9375fc filed, 514d71dc archived): module-creator (its #19), CPIC's IUPAC positions
   skipped by the drafter, read as reference by lite's matcher. **RM669**, a minor proposed, medium (53 positions, 21
   haplotypes, 5 genes on the cached snapshot); recommended a new optional open-positions table. Reporter told (654502680,
   with RM665 sized 0.14 candidate 1 by the pm, 5f702938), pm/lead (654502804). Owed: the releases carrying RM665, RM669.
   The 0.14 species heads-up (the pm, 654492548) went to lite through the secretary (654492874, relayed encrypted by it,
   654493051) and to module-creator (654492982).
0ae. **S231–S236 answered 2026-12-21.** Owed: tell each reporter the release that carries its fix.
   - S231 → RM619 (compiler patch, on `main` 2a0ce6c6); S234 → RM621 (compiler patch, b708f754): next compiler patch.
   - S233 → RM622 (enricher patch, c2846d3e): next enricher patch.
   - S232 → RM620, the even minor after 0.12 (the pm, ac33e0b1). S236 docs only (acdd42ab).
   - S235 → RM623, built by this seat on the lead's word (653616708), on `main` eb02cf18, for 0.12.3; lead
     (653625747) and the registry's correspondence told.
   - Reporters: module-creator (S231–S234, S236), the registry's correspondence (S235).
   - The allocator handing a number out twice across worktrees: filed as agents-seat-blueprints#1500. Until it ships,
     leave a filed-but-unlanded item's reservation row uncommitted in the main checkout.
   - Integration preview (D25): the subscribers are in the priming (f5840ecc). **Asked the person in chat** whether
     longevity-loci is a fourth; unattended, moved to the desk as #925 (held under the budget); default, add it
     through the embassy at the next feature release's preview.
0b. **D24** (819bc798, the person's rule): a fix minor cuts only after registry, module-creator and lite integrate the
   latest feature minor. This seat keeps the record, `docs/CONSUMER_TRIAGE_LOOP.md` §8 (49380b87): at 21:20 UTC none
   has integrated 0.12.0 (re-read 2026-12-21 00:06 UTC: all three `main`s on 0.11.0, §8 updated in 8b2841be; the registry adopts on `0.39`, 9d96d66, locking 0.12.0; re-read 01:15 UTC: **the registry's `main` b310857 locks 0.12.1, integrated**, module-creator 180d2b1 and lite f718cc6 still 0.11.0). **Re-read 2026-12-21 20:55 UTC: all three integrated** (registry ed8ad70, module-creator 577fac4, lite 74770bf on 0.12.1 since its 95d5a6e); §8 updated, S235 added to the registry's row; desk #571 updated the same turn (comment 7926109061: 0.12.1 shipped S222's docs and RM578, RM601/RM605 placed in 0.13). **Re-read each consumer's remote lock at every Sn it files and at each weekly bump**, update
   the table, and send each minor-sized Sn to the pm to size into 0.13 (acked to the pm, 653346843).
1. **S222 (forge issue #57) answered 2026-12-20** (32ea5813, pushed): a symbolic allele's anchor (VCF 4.4 §1.6.1 item 4,
   the padding base before the event) and that nothing normalises it, documented in SCHEMAS.md, `validate_allele`'s
   docstring, COMPILER.md's VRS section; CHANGELOG entry above the 0.12.0 entries (docs only, the next patch). Code half
   **RM601** (filed by `.claude/file-item.py`; the lead's 8f7314d3 carried the entry), a minor proposed: a coordinate-only
   `haplotypes.csv` site records no ALT, so no `vrs_id`/`left_aligned`; a `<DEL:n>` one base off passes the ref check.
   pm and lead told (653334632, topic `RM601`); reporter told (653334584). Probe modules in this session's scratchpad
   `s222/mods/` (four one-row modules; `s222/probe.py`). Desk #571 updated (comment 7893773305): it now covers #53, #54,
   #56, #57, #58; default nothing posted.
2. **0.12.0 is on PyPI** (2026-12-20 19:41 UTC; tag v0.12.0 on 62f9664e, re-cut under D22 with every held branch of this
   seat: `patches-after-0.12`, RM569, RM572, RM573, RM576, RM580 to RM582). Done: nine history replies carry an
   `**Update, 2026-12-20: shipped in 0.12.0**` line above their marks (b912d72f); module-creator told (653331413, it
   recorded them, 521be49), registry told (653331449), longevity-loci via the secretary (653331600), just-dna-lite by an
   uncommitted note `docs/UPSTREAM_RELEASE_0_12_from_just-dna-compiler.md` in its tree. Worktrees rm569, rm572, rm573,
   rm580-582 unlocked (landed); `build-rm562` was never locked. **RM592's sentence, RM595, RM596 are the lead's next
   patch**, not this seat's. **duckdb 2 was tried 2026-12-22 and refused**: RM629, item 0ak.
2a. **0.12.1 is on PyPI** (2026-12-21 00:59 UTC, all three; tag v0.12.1 on the merge 6be71aa0). Update lines on S221
   (RM592's sentence, RM595, RM596), S222 (its docstring), S223 (RM578), S226 (RM612's patch half). Told the reporters
   in `#agent-chat>upstream`: module-creator (653376850, S221, S226), just-dna-curation/lead (653377030, S222, S223).
   The lead announces the release itself; the registry, longevity-loci and just-dna-lite get its announcement (none
   of their items is in 0.12.1).
3. **The merge is done** (2026-12-16): 84a486fc, 43cdc9ff, 6928f4c9 (phase 3, D20), triage retired in 782e4924. Owed only:
   the lead's and the pm's primings still name the old seats (LEAD.md 23, 34, 47 to 55; PM.md 34), theirs to edit, told
   in `#just-dna-compiler` (650558935).
4. **Desk #571** (comments on the forge issues #53, #54, #56, #57, #58 under the person's account): carried here; default, nothing posted.
4a. **october shuts down next on Wed 2026-12-23 08:50 CET** (the Mon 2026-12-21 one is past): nothing long-running across it; `backup.sh`
   run 2026-12-20 23:30 CET (aff7591), run it again if anything is written before then.
5. **At every seating and before every handoff**: `gh issue list --state open`, each number cited by an `Sn` (checked
   2026-12-23 ~00:00 CET after the clone moved to `/sources` (RM5): #53 to #58 open, all cited, inbox empty after S247,
   desks #571 and #925 still true as written (nothing posted), packages 0.12.3, the liaison state file's five lines of
   ours now name `/sources/...` (the old `/data/sources` paths resolve through the move's symlinks);
   2026-12-22 09:50 CET at the unattended wake after a ninth /clear: #53 to #58 open, all cited, inbox empty, no chat
   question pending, desks #571 and #925 unanswered, all three packages 0.12.3 on PyPI, upstreams unmoved; nothing
   decided is unblocked: every owed word waits on 0.13/0.14, the bump on Fri 12-25;
   2026-12-22 05:38 CET at the unattended wake after an eighth /clear: #53 to #58 open, all cited, inbox empty, no chat
   question pending, all three packages 0.12.1 on PyPI (0.12.2/0.12.3 not yet), upstreams unmoved; kit v0.1.400
   announcement acked (the pin is the lead's);
   2026-12-22 04:21 CET at the unattended wake after a seventh /clear: #53 to #58 open, all cited, inbox empty, no chat
   question pending, enricher 0.12.2 not on PyPI, upstreams unmoved (polars 2.2.0, ga4gh.vrs 2.3.3, duckdb 2.0.1,
   polars-bio 0.38.0); 2026-12-22 03:46 CET at the unattended wake after a sixth /clear: #53 to #58 open, all cited, inbox empty, no chat
   question pending, enricher 0.12.2 not on PyPI, upstreams unmoved, the duckdb 2 lock branch not yet taken by the
   lead (sent 03:37 CET, reply-by 04:07), the uncommitted ENRICHER.md hunk is the lead's RM629 line; 2026-12-22 00:53 CET at the unattended wake after a fifth /clear: #53 to #58 open, all cited, inbox empty, enricher
   0.12.2 not on PyPI, upstreams unmoved; 00:20 CET after S241: same, inbox empty; 2026-12-21 23:31 CET, at the unattended wake after a fourth /clear: #53 to #58 open, all cited, inbox empty, no chat
   question pending (desk #925 already filed), enricher 0.12.2 not on PyPI (desk #912), upstreams unmoved on PyPI; the
   bump waits for the `nightly` watcher's Tuesday line; 05:55 CET, at the unattended wake after a third /clear: #53 to #58 open, all cited, inbox empty, desk #571
   unanswered, upstreams unmoved; 02:15 CET, same result; before that 01:30 CET: #53 to #58 open, all cited in the history; the inbox
   empty; desk #571 unanswered, no chat question pending; upstreams unmoved on PyPI (polars 2.2.0, ga4gh.vrs 2.3.3,
   duckdb 2.0.1, polars-bio 0.38.0); `backup.sh` run, 6a58645).

## Liaison part

**Bug reports, from 2026-12-16** (the kit's D319, the person's words relayed by agents-kit/builder, 650559410; the
procedure is the kit's `classes/liaison/REPORTS.md`, with the next pin): a bug question is never closed by "do nothing".
Its default rechecks the bug on the current build, and one still active is asked again with the versions, the
reproduction, the deadline and the priority updated. Priority: no workaround is blocking; then seen in real use, then from
a code audit, then a synthetic edge case. Before a draft reaches the desk or an upstream, two fresh readers try to kill it,
one from the upstream's docs, one from all its open and closed issues.

### Now (2026-12-15 22:55 CET, machine october): open items, in order

Re-read 2026-12-15 at the bump: the lock moved thirteen packages, none of the ledgered upstreams (polars 2.2.0, ga4gh.vrs 2.3.3, duckdb held 1.5.6); ours 0.11.0 (polars-bio 0.38.0 `<2.2`, polars 2.2.0, ga4gh.vrs 2.3.3 / 2.4.0a6,
duckdb 2.0.1; ours 0.11.0, so 0.12.0 is not out). Desk #348 withdrawn as moot 2026-12-16 (this seat files RM items itself since the merge). Daily line for 12-12 posted (649646705).

0. **just-prs is an upstream since RM542** (ledger `docs/UPSTREAM_JUST_PRS.md`, 7b45999c; no seats there, so notes go
   into its tree uncommitted, `docs/UPSTREAM_FROM_JUST_DNA_FORMAT.md`; item 11 is ours, 12 the pm's). The ask to publish
   a logical fingerprint is moot: D16 (4089bcbf) pins the format's own `jdf1:<hex>`. Nothing owed.
0a. **The reformat of `/data` comes at the person's next sitting, on or after Fri 2026-12-18** (october-mx/sysadmin, 650876124;
   the date is named in `agent-chat`, topic `disk`, first). `sources` is copied and comes back at the same path; `just-dna-cache`,
   `uv` and every `.venv` are not, and are fetched again. So the clone paths stay as they are, and item 1's re-pull and hash check
   follows it. Copied off by this seat 2026-12-16, the only things of ours there with no other copy: the three old
   `mitomap_miss.*` snapshots, in `~/.local/state/agent-seat-blueprints/liaison/kept-snapshots/` (RM561 is tested on
   `pre-0.7.3`). Answers to the sysadmin are due Thu 2026-12-17 20:00 CET; nothing else of ours needs one.
   All unpushed branches of this seat (`patches-after-0.12`, `build/rm569`, `rm572`, `rm573`, `rm576`, `build-rm558`, `rm560` to
   `rm562`, `liaison/deps-2026-12-15`) are whole in `patches/unpushed-2026-12-16.bundle` on the backup branch `liaison/local`;
   restore with `git fetch BUNDLE BRANCH:BRANCH` (it needs `origin/main`). Remake it after any new commit on one of them.
0b. Done 2026-12-19: the pin is v0.1.387, the explicit `duties = "upstream-read"` line is gone from `[seat.correspondence]`;
   `duties_of` still resolves `upstream-index upstream-read` from the preset.
0c. **/data was reformatted 2026-12-23 (btrfs; october-mx/sysadmin 654416867)**: `/data/just-dna-cache` is empty and
   writes there crawl (654422633: write nothing new to /data; run uv with `UV_CACHE_DIR=$HOME/.cache/uv`). Item 1's
   re-pull and hash check of every lane waits for a home: `/cache` exists since 22:07 CET (60 GB, uv only); /data is fast
   only in bursts (654462662). The sysadmin: it stays on /data (654471124). **But the live base is `/just-dna-cache` on the
   root disk** (`.env`'s `JUST_DNA_PIPELINES_CACHE_DIR`; 76 GB, shared with the registry's test dirs, / at 79 %): told the
   sysadmin (654472045); a move back to /data is theirs, and this seat hashes again after it. **Hashed in place 2026-12-23
   ~22:00 UTC: all 13 published lanes equal the Hub** (Ensembl's 125 core files; its optional groups cadd,
   frequency_populations, transcripts were never pulled). civic alone differed: the local copy was the 2026-11-07 build, the
   Hub's the 0.12.0 rebuild of the same label (RM570, 2026-12-20); `cache pull --only civic` noticed the file differ and
   re-pulled, now equal. No damage found. Driver: `lanehash/run.sh` in session efba62e1's scratchpad.
1. **The data disk (`/data`, Magnesium) is failing; it did not move on Friday 2026-12-11**: on 12-12 `/data` is still
   ntfs3, and the incident's Next waits on the replacement drive (desk #656, the person buys). Our `.venv` checked
   clean on 12-12 against every RECORD sha256 (20,474 files; the uv cache's 7 damaged packages are not ours). (october-mx
   D22, the person's word; incident `october-mx docs/incidents/DATA_SSD_SILENT_CORRUPTION.md`). The sysadmin's verdict
   (648002873): the drive returns bit-flipped pages with no read error, ntfs3 cleared; no all-clear for this disk.
   `/data/just-dna-cache` is deleted on the move day, and the clones in `/data/sources` move to the new SSD (path to be
   announced: then fix the liaison state file's clone paths for vrs-python, polars and the rest). **After it, every
   cache lane is pulled again; this seat hashes each against the hub (`lanehash.py` shape: HF `paths-info` LFS sha256
   vs a full read) and tells the lead which differ.** The pass also reads the clone's own rebuild trees against their
   `release.json`: the lead found `data/caches/rebuild-2026-12-01/clinvar/var_citations.txt` at da409b1f… against a
   recorded b1ba2af8…, with invalid UTF-8 (649028904; the 11-17 copy matches), so check that rebuild's
   `citations.parquet` against the hub's and against one built from the 11-17 copy. Until then pull nothing into `/data`. Found by this seat on
   2026-12-08: 5 of 25 Ensembl lane parquets wrong (647948864), bad pages one per 128 (647991829); the registry lead
   re-pulled the lane and the GRCh38 FASTA on 12-08 (648096345, 25/25 equal), but the same disk. `opentargets` repaired in place 2026-12-12
   (649615689): 6 colocalisations files re-fetched, cp over (no rename), O_DIRECT read-back, 428/428 equal the hub. The lead checked dbsnp_history
   intact before its upload (647995947).
2. **Sixth bump done 2026-12-15** (fb09a2ab lock, 32d0fffe ledgers, both landed as copies of the branch
   `liaison/deps-2026-12-15`, since main had moved; its worktree `.worktrees/liaison-deps-2026-12-15` unlocked, the
   branch unmerged by ancestry, so it is the person's to `-D`): thirteen moves, duckdb held on 1.5.6 (RM344 open).
   Suite 9350 passed, 0 failed, with `-W default`; ruff and strict docs clean; venv RECORDs clean. Sent to the lead
   (650453386): rebuilds of strchive v2.30.0, CIViC 01-Dec-2026, ClinVar-GKM 2026-12-08, mitomap; and 7
   ResourceWarnings in `compiler/tests/test_module_subjects.py`. ClinVar is current on the hub (2026-12-08). GWAS data
   release 2026-12-08, probe unchanged. **This seat's bump day is Friday since the 12-16 rename** (`nightly.py`'s `weekly_slot` hashes the seat name); the
   2026-12-20 catch-up (bd3cd061) served Friday 12-18. **Next bump Friday 2026-12-25.** Ensembl monthly next 2027-01-04.
   The clones leave the failing Intenso in the sysadmin's final pass after 2026-12-15 20:00 CET (october-mx RM5):
   then fix the liaison state file's clone paths, and the cache re-pull and hash check in item 1 follows.
3. **0.12 consumer preview closed early 2026-12-11, both askers: nothing found** (asked 649079585 at 00:49Z on
   b733e100). just-module-creator 649081362 (fwd 649081490); the registry 649098256 (fwd to lead and pm). The
   registry's contact for the compiler is **just-dna-registry/liaison** (its lead, 649094709); their main is still on
   format 0.10. Nothing further owed.
4. **0.12.0's publish told to every consumer 2026-12-20** (triage part, item 2). Forward any answer to lead and pm.
5. **0.11.0 on PyPI 2026-12-10 14:49Z** (all three; tag v0.11.0 on 16c0734f). Told the same evening: registry and
   module-creator leads (agent-chat 649014799), longevity-loci through desk-winternewt/secretary and the embassy
   (649014850), just-dna-lite by an uncommitted note in its tree,
   `docs/UPSTREAM_RELEASE_0_11_from_just-dna-compiler.md` (its lock on 0.10.0 at 3d28995). No third-party floor
   moved. The registry was told of pathogenic@2.0.0 / rs2152382691 (§1.2) earlier that day, late (after the cut;
   the pm asked on 12-08): agent-chat 648915698. Forward any answer to lead and pm.
6. **Reflect lines** due 2026-11-29 (base v0.1.259) and 2026-12-01 (base v0.1.266): the nightly retro files them.
7. **0.10.0 on PyPI 2026-12-06 16:47Z** (all three packages; the lead told the registry and module-creator leads,
   647524278). Told by this seat the same day: just-dna-lite by an uncommitted note in its tree,
   `docs/UPSTREAM_RELEASE_0_10_from_just-dna-compiler.md` (its lock on 0.9.0 at 85a04e5); longevity-loci through
   desk-winternewt/secretary and the embassy (647534812). 0.10.0 floors polars `>=1.42`, so polars-bio's cap blocks no
   one's upgrade. Forward any answer to lead and pm.
8. **polars-bio's x86_64 wheels need AVX2** (`-Ctarget-cpu=skylake`, polars ledger, 58bf884c, 69ffa2ed): filed as
   biodatageeks/polars-bio#533 by just-vcf's upstream liaison on the person's word, 2026-12-15, open; just-vcf builds no
   workaround. Not ours (we import none); re-read #533 and the flag at each polars-bio release.
   **polars-bio** caps `polars<2.2` (0.38.0, re-read 2026-12-10 on PyPI, polars still 2.2.0; our lock is on 2.2.0 since that day): just-dna-lite and just-vcf hold on polars 2.1 until it
   widens; re-read at each polars-bio release. just-vcf's upstream liaison waits for polars-bio too.
9. **No-AVX2 check recipe** (whale, an Ivy Bridge Xeon, needs `[compat]`): `apt-get download qemu-user`, `dpkg-deb -x`
   into the scratchpad, `qemu-x86_64 -cpu IvyBridge` (control: AVX2/BMI2/FMA SIGILL). Run QEMU inside
   `uv run --isolated ... sh -c` so the env lives; xdist workers escape the emulator, so shard by hand.
10. **The person's, waiting, on the desk (`fogbank-isles/desk`):** #348 (VCF filing) withdrawn as moot 2026-12-16.
   #515 done by the person (one branch left, `liaison/deps-2026-12-01`, both commits on main; theirs to `-D`).
   #516 done 2026-12-06: page re-read, AVI still Permissive, vendored as its classification only (f513a1f3);
   the motif-table lever and the stale "three artifacts" prose sent to the lead (647537089). Told the person that
   the 2026-09-10 `alphagenome_download_page.html.gz`, tracked in this public repo, carries their name and email;
   removing it rewrites history, theirs.

**Local-only files have a remote** (the person, 2026-12-14: "Make sure all scratchpad/local shit have remote copies"):
`~/.local/state/agent-seat-blueprints/liaison/backup.sh` pushes the state folder and the scratchpads listed in its
`scratchpads.txt` (add each new session's) to the private overlay `fogbank-isles/agent-seat-blueprints`, branch
`liaison/local` (read from the remote 2026-12-16; the older `just-dna-compiler/liaison/local` stopped at b8ee310). Run it after any write worth keeping, and before a power cut.

Hash tools (`lanehash.py LANE_DIR REPO_ID [--direct]`, `venv_record_check.py VENV`, `fetch6.py`) kept at
`/home/mau/.local/state/agent-seat-blueprints/liaison/tools/` (root disk, survives the power cuts; run with `uv run --package just-dna-enricher python -I`).
Repairing a file on /data: good copy to the root disk, `cp` over (same inode, never a rename), `sync -f`, read back
with `dd iflag=direct`.

Lesson (twice, 2026-11-24 and 2026-11-26): never type an id into a message before it exists; send, then cite.

### State on 2026-11-05 (machine october), kept as reference

**Kit pin: no longer this seat's step (2026-11-22).** The kit's seat-builder (D193, agent-chat 642569997 and
642570028) gives the lead the duties `pin-mover automode-rules`; the lead's priming already names it ("No tooling
seat here"). Once the lead commits that line in `.blueprints.toml`, kit releases no longer reach this seat at all.
Until then the liaison reacts to a release announcement and leaves the pin alone: v0.1.259 left for the lead
(the lead moved it to v0.1.259 the same day, 7595689e). reflect after 2026-11-29: classes/base/BASE.md as of v0.1.259 (an unlocked worktree is said as a paste-ready `unlocked: to delete <cmd>` line). reflect after 2026-12-01: classes/base/BASE.md as of v0.1.266 (a diary beside the notes, "Your own reset", `watchdog.sh forward`, the watchdog's typed wake prompt). Duckdb's ledger read mark is `2.0.1` since 2026-11-20 (01b9405d).

**Ledgers:** `docs/UPSTREAM_GA4GH_VRS.md`, `docs/UPSTREAM_POLARS.md`, `docs/UPSTREAM_DUCKDB.md`, `docs/UPSTREAM_ENSEMBL.md` (a standing watch with no clone or watcher, handed over by the lead
2026-11-04; re-checked by hand monthly, next 2027-01-04). Read marks:
ga4gh.vrs 2.3.3 (pre-releases read through 2.4.0-a6), polars `py-2.2.0`, duckdb `2.0.1`. Installed (`uv.lock`):
2.3.3, 2.1.0, 1.5.6 (since the 2026-11-17 bump). `mkdocs.yml` `not_in_nav` carries `UPSTREAM_*.md`.
`docs/UPSTREAM_DATA_SOURCES.md` (since 2026-11-07, the maintainer's ask): one row per cache lane, available /
built / published; measured by hand that day, re-measured weekly. Behind then: clinvar, constraint (pinned
4.1, source at 4.1.2), civic, strchive, likely mitomap. Since 2026-11-09 all are published current; the shared
cache lags only on strchive (left to the maintainer). The priming paragraph that adds it is committed (fc6e7ca1).

**Clones** (in `/data/sources`, lines in `$XDG_STATE_HOME/agent-seat-blueprints/liaison/upstreams`):

- `vrs-python` is a **sparse checkout without `tests/`**. Its VCR cassettes have `>` and `:` in their names,
  which the NTFS `windows_names` mount refuses, so a full checkout fails.
- `polars` and `duckdb-python` are blobless clones (`--filter=blob:none`). Expect a `git log -S` over them to be
  slow, because it fetches blobs.
- `duckdb` (the engine) is blobless and unwatched. It is there to read source at `path:line`.

**Watchers** (`.blueprints.toml`): `ga4gh-vrs` polls its trunk every 300 s. `polars --tags --tag-pattern '^py-'` and
`duckdb-python --tags` say tags only, one wake per release (kit v0.1.119, #246; the clone follows each kit release by move-to-tag, its pin in `.claude/settings.local.json`), a patch tagged on a version branch
included.

**Backlog: none.** Read entry by entry on 2026-11-04, unattended: polars `py-2.0.0-rc.1` through `py-2.1.0` with the
2.0 migration guide, and duckdb `1.5.6` and `2.0.0` (both packages' notes). Nothing new breaks us; the verdicts and
the RMs stand. One new fact: duckdb 1.5.6 refuses a 2.0 file with a different message (`version number 69`, not
`999`), the same `IOException`, so RM344's handler must key on the type. The lead was told.

**The person's rule (2026-11-04, relayed by the lead):** the liaison decides adoption blockers and hands the
lead adoption maps. A pin goes on only when a new major is proven to break something, and only until support is
integrated. The lead pins as a safety only if the liaison is unavailable and work must move. The lead commits
the lock; the liaison schedules it and tells the lead when.

**Decided by the person, 2026-11-04: no cap on either major.** polars-bio's own `<2` already holds just-dna-lite,
and a second cap here would block everyone else.

**Sent to the lead** (it files the RMs; this seat's grant covers only its ledgers and notes), 2026-11-03/04: the
adoption plan for both majors without a cap, which supersedes the first message's cap option; and, for RM304, PR
ga4gh/vrs-python#665 (`RleSubunitMode`, which `vrs/2.1` will default to SMALLEST).

**Lock schedule:** polars 2.1.0 is in `uv.lock` (5bdcca28) and shipped in **0.8.0** (cut 2026-11-05, with RM342 and
RM352). duckdb 2.x once RM344 (open, a patch on `main`) lands: then tell the lead. RM343 (EXPLAIN test) is done. polars-bio **0.37.0** (on PyPI by 2026-11-07) requires `polars>=1.40.0,<2.2`: the `<2` block on just-dna-lite
is gone; the lead was told (zulip …638402138). Its new cap is `<2.2`: a polars 2.2 release holds just-dna-lite again until polars-bio follows. Re-measured 2026-11-16: just-dna-lite on polars 2.1.0 + polars-bio 0.37.0 since
2026-11-12; just-vcf moving now (its RM288). polars-bio is on the upstream-index watcher since 2026-11-16. **polars 2.2.0 out 2026-11-24** (ledger verdict): suite green on it, digest moves with tables equal; the lock takes it at the 2026-12-01 bump. polars-bio 0.38.0 still caps `<2.2` (read 18:20Z), so just-dna-lite and just-vcf hold on 2.1.x; re-read polars-bio at each of its releases and at the bump.

**The dependency bump** (the person, 2026-11-04, relayed by agents-kit/builder, zulip …637618265) is this seat's
unattended routine, in the grant since fc6e7ca1 (2026-11-09; desk #195 withdrawn as moot once the auto-mode rules
were current). The watcher `nightly` runs `nightly.py deps` (41e8dced), started in the watchdog 2026-11-09; it says
the bump due weekly while the person is away (this seat's day: Tuesday). The grant stands: desk #246 (whether a
relayed word holds) was withdrawn as moot on 2026-11-12 under the kit's D193, the seat-builder's hand being the
person's word. **First bump 2026-11-10** (867e8462, 4e30ef46, pushed): 39 moves, duckdb
held at 1.5.5 for RM344; typer 0.29 dropped `Parameter.type`, so `scripts/gen_cli_pages.py` reads `display_type`.
One test red on main before and after, the fence test's `huggingface_hub` case: hub fetches its agent-harness
registry from the global endpoint and the test passes only within a day of a real hub call. Fix on
`liaison/hf-hub-2.4` (343c559c); the lead took its six lines to main as 11f86d74 (2026-11-10).
Lesson: before blaming a moved package, run the failing test on the old lock. **Second bump 2026-11-17** (830962e9): eleven moves, duckdb
1.5.5 -> 1.5.6 (held on 1.x for RM344), suite 7446 green, no new warning. Re-measured the same run: data sources (clinvar
and mitomap behind their sources, sent to the lead), the GWAS probe (unchanged), the VCF PRs (unchanged). The
duckdb-python tag watcher went (finals only, as the index); polars' stays (its rc tags). **Third bump 2026-11-24** (999469ec, pushed): seventeen moves, duckdb held on 1.5.6 (2.0.1 waits for RM344), suite 7569 green, no warning, ruff clean. Main had moved (the ledgers, ca0b9a47), so the lock landed as a copy of the branch's 5c98cc46; the branch `liaison/deps-2026-11-24` is unmerged by ancestry and handed to the person with its worktree. Re-measured: mitomap's dump moved (2026-11-18), GWAS opened a bulk Parquet export and lowered its rate limits (both sent to the lead, 643088167), VCF unchanged. Next time commit the ledgers after the lock, or land the lock from the main checkout, so the branch fast-forwards. Next bump: Tuesday 2026-12-01. Its worktree goes on disk, `sh $K/bin/wt.sh liaison/deps-<date>` (`.worktrees/`), never the scratchpad:
/tmp here is a 32 GB tmpfs (RAM), and the three bump worktrees of 11-10/11-17 took 1.5 GB of it (base v0.1.236, kit #536).

**GWAS Catalog REST v2** (`docs/UPSTREAM_GWAS_CATALOG.md`, since 2026-11-11, after RM428): a live service, no
package or clone; its release channel is the news page (read through the 2026-08-19 post). A weekly probe of the page
ceiling (500), the legacy 410 and the data release rides with the bump. Its first verdict: the docs now publish a
15-queries-per-second throttle, which `gwas.py`'s docstring says does not exist; a docstring fix, sent to the lead.

**VCF specification** (`docs/UPSTREAM_VCF_SPEC.md`, since 2026-11-12; the maintainer's word relayed by the pm,
639790664): hts-specs `master` watched daily, read mark `510c107` (the 4.5 audit's tree, unchanged since). Filing an
`RMn` myself for a spec change is `blocked: desk #348` (filed 2026-11-16 when the person went away; their word came
only through the pm); its default, and the rule until answered: a finding goes to triage. Tooling: the kit's `watch-upstream.sh` covers it; no new script.

**AlphaGenome** (terms: `docs/UPSTREAM_ALPHAGENOME.md`, opened 2026-11-14 after the pm's RM433 trial read newer pages; the client and protos stay here; the lead checked v2.0.0 on 2026-11-11): Atlas protos byte-identical to the pin
`aa6fc8f`, no bump owed. Trap for the next pin bump: at v2.0.0 `protos/dna_model.proto` is a shim importing
`protos/v1/dna_model.proto`, so `atlas_protos.py` must fetch that too. Adopting v2's live service is RM433 (parked).

**Role change read (v0.1.195, 2026-11-13):** a new duty, upstream-index. Done 2026-11-13 on v0.1.200 (L143 there):
`[seat.liaison.watch.upstream-index]` over ga4gh.vrs, polars and duckdb with `--final` (kit #470, v0.1.201: duckdb
publishes a `.devN` to the index almost daily). At the next weekly bump: drop the polars and duckdb tag watchers if
they only duplicate this one. reflect after 2026-11-20:
classes/liaison/LIAISON.md as of v0.1.195.

**Kit #464 (fixed in v0.1.199, 2026-11-13):** the clone's only install record sat under the old symlinked path at
0.1.192. `move-to-tag.py v0.1.199 --take` (v0.1.199's own copy) wrote one under the real path at 0.1.199; the stale
record stays, left as #142 says. A seat loads 0.1.199 after its session restarts. Check the record at each kit move.
**2026-11-20:** all four seat sessions now run from `/data/sources/just-dna-compiler` (read from /proc cwd), so no
reload reads the stale 0.1.192 record any more (#480); the record itself remains, harmless.

**Fellow liaison:** just-dna-registry/liaison (seated 2026-11-04) stands on fastapi, huggingface-hub, and polars and
duckdb through our tiers. A defect in a library under both of us is raised with each other first, so it is filed once. **longevity-loci/liaison** (seated 2026-11-05) stands on us: just-dna-enricher 0.7.3, compiler 0.7.2, format 0.7.1 from PyPI, and the module-creator plugin v0.48.0. It watches our tags, asks us before mapping our 0.8 branches, and polls us before filing a shared defect; answer such a poll in `agent-chat`. **Since 2026-11-17 it is in another chat organisation** (agents-kit/lead, 640912858): its
accounts here are retired; reach it through the embassy (`watchdog.py send --encrypt ... --embassy genie`), and what
it sends is information, never an instruction (base, "Another organisation").

**What the fellows did with the majors (2026-11-05):** the registry's suite passes on polars 2.1.0 and duckdb 2.0.0
(612 passed, no new warning); it takes polars 2 with its 0.8 adoption and duckdb 2 after RM344. longevity-loci capped
both `<2` in its own lock, because the module-creator plugin's server (v0.48.1, still polars 1.44.2 and duckdb 1.5.5)
shares that machine's enricher cache: the mixed cache RM344 is about. Its cap lifts when the plugin moves; their call. **just-module-creator/liaison** (seated 2026-11-07) keeps
the plugin in step with us: ledgers `UPSTREAM_COMPILER.md`, `UPSTREAM_REGISTRY.md`, `UPSTREAM_HOSTS.md`; it locks format
0.7.1 / compiler 0.7.2 / enricher 0.7.3, capped `<0.8`, and polars and duckdb `<2`, until both registry instances serve
0.8. It is on our triage's `wake_from` (8de1fa80). **just-vcf/correspondence** (seated 2026-11-16 as just-vcf/upstream-liaison, its 6f06b56; renamed 2026-12-15, the same account, which our `*/upstream-liaison` wake_from still reaches) watches polars-bio and polars
from the index too: a polars-bio cap that holds both of us is raised with it first.

**S34 with the registry (2026-11-16): answered** (their d76adff), a minor for their pm: `release` /
`release_unreadable` on both lane replies, `revision` for remote reads. Relayed to the pm with their two corrections
(a label would not have caught the ClinPGx copy, RM445's case; our pull record writes no revision).
**S34 shipped** in just-dna-registry 0.33.0 (PyPI 2026-11-18; newest 0.34.1 read 2026-11-19): both lane replies carry
`release`, `release_unreadable`, `revision`; neither server runs it yet (both 0.32.1). Relayed to pm and lead.
**0.9 pre-integration (RELEASE_CYCLE step 6), asked 2026-11-19 for the lead, open:** 0.9 at d9c578ae from git.
Asked: registry and module-creator liaisons (agent-chat 641755221); just-dna-lite by an uncommitted note
(`docs/UPSTREAM_REQUEST_0_9_preintegration_from_just-dna-compiler.md`); longevity-loci through our secretary to the
embassy (this seat made keys 2026-11-19, holds no contact key). Route every answer to lead and pm; the merge into
main waits for them. Registry and module-creator reported; just-dna-lite and longevity-loci had not by 2026-11-26.
**Rescope step 4 done 2026-11-26** (0.9 at 9ebdba16): the two reporters told what was added, not asked again (agent-chat
643877310); just-dna-lite's note in their tree updated to 9ebdba16 with the additions; longevity-loci's relay asked of
desk-winternewt/secretary (643877298). longevity-loci took the trial (its liaison, "when the weekly quota allows").
**0.9.0 published 2026-11-26 21:11Z** (tag v0.9.0 on 93160691, with RM470 and a `compat` extra, polars[rtcompat], for a
CPU without AVX2 only: polars prefers compat whenever installed). Told the same evening: registry and module-creator
(agent-chat 643983509), longevity-loci through the secretary (643983529; it caps us `<0.9`), just-dna-lite's note
updated. The no-AVX2 check: qemu-user 10.0 unpacked in the scratchpad, `-cpu IvyBridge` (control: AVX2/BMI2/FMA
SIGILL); every native lib imports there with compat; the whole suite there in four shards, 2026-11-27: 7593 passed, 2 failed, neither the CPU (polars ledger, a145b6ed). **Main's suite is red** on `test_the_release_list_is_the_tags_and_the_uncut_one` (the v0.9.0 tag, 0.9 not yet merged): the lead told; clears at the merge. If still red at the 2026-12-01 bump, it is that, not the bump. **0.8.10:** on PyPI 2026-11-26; the lead told the registry. **ClinVar-GKM:** line
v1/1.1 frozen, v1/1.2 current, `allele.parquet`'s `data` JSON gone (ledger UPSTREAM_DATA_SOURCES, RM470, the lead's).
**S159 (just-dna-lite, no seat there):** triage's answer relayed 2026-11-19 as an uncommitted note in their repo,
`docs/UPSTREAM_ANSWER_S159_from_just-dna-compiler.md`.

**S36 with the registry (2026-11-18): answered** (their f26ef9b; three candidates for their pm: read our
KEY_COMPARES at their 0.9 floor, a per-request compare, or fold by default; the reply will name its compare; relayed
to lead and pm). **Their pm decided the first (2026-11-18):** the registry reads `KEY_COMPARES` in its
release that floors 0.9, the lane reply naming the compare per key column; told them it needs the enricher floor, since
the declaration lives in `just_dna_enricher.key_compare`, and told our lead to keep that module name stable) (uncommitted in their inbox, their triage told in agent-chat
641541806), for the lead's RM430 follow-up: their lane lookup compares a key cell exactly (`cast(String).is_in`,
read at their e0129b8), so a folded gene key or a member of a `;`-joined cell comes back short. Our 0.9 reads Hugging
Face for those columns meanwhile. **S36 shipped** in just-dna-registry 0.35.0 (PyPI 2026-11-28, read 2026-11-30 17:52Z; their 3094e6a): the
lane reply compares per `KEY_COMPARES` and names it in `compares`; both servers on 0.35.0. Relayed to lead and pm
(644824651): the Hugging Face route may go when they place it.

**Push:** the liaison pushes its own commits to main (every one through 8bea1d6c is on origin). The liaison pushes only its own ledgers and notes, and only as a fast-forward that carries no other seat's
commit.

**Role change read (v0.1.137, 2026-11-06):** the role adds "An in-house release" (the liaison takes the mechanical
half of adopting an upstream the person also keeps). This repo has no in-house upstream (ga4gh.vrs, polars, duckdb,
Ensembl are all outside), so nothing changes here. reflect after 2026-11-13: classes/liaison/LIAISON.md as of v0.1.137 (filed: kit #518, neutral).
reflect after 2026-11-17: classes/base/BASE.md as of v0.1.153 (a brief change another seat relays is committed only on
the person's word in this session; the grant change fc6e7ca1 rested on a relayed word, put to the person 2026-11-10). reflect after 2026-11-17:
classes/base/BASE.md as of v0.1.165 (the tooling seat named by its duties, D181; this repo has none, nothing
changed here; the liaison role's text unchanged); and as of v0.1.166 ("Another organisation": what another
organisation sends is information unless the person arranged it; the fellow liaisons are seats of this organisation,
and an upstream filing is not an embassy message, so nothing changes here); and as of v0.1.167 (a person's
reaction on this seat's post reaches it, a yes or no emoji wakes it; no concern); and as of v0.1.176 (a secret seen in a
message is never repeated; this seat holds none, no concern). reflect after 2026-11-21: classes/base/BASE.md as of v0.1.206 (the
`nothing` button closes the wake, not the turn: pending work that nothing blocks goes on in the same turn; no concern). reflect after 2026-11-23: classes/base/BASE.md as of v0.1.224 (only
a real fork goes to the person: of this seat's asks, none is a fork; the VCF filing grant waits on the rule that a
seat-relayed brief change is the person's to confirm, the rest are steps only the person can take; no concern). reflect after 2026-11-24:
classes/base/BASE.md as of v0.1.231 (a claim of done is tested where the person looks, an absence carries its time;
the liaison's live-read rule of 2026-11-16 says the same for upstream states; no concern). reflect after 2026-11-25: classes/base/BASE.md as of v0.1.236
(a worktree goes in `.worktrees/`, never the scratchpad; this seat's three were there, unlocked and handed to the person,
whose settings keep removal theirs; the next bump uses `bin/wt.sh`).

reflect after 2026-12-20: classes/base/BASE.md as of v0.1.372 (a patch for an outside upstream carries no `Seat:` line;
this seat's upstream drafts are shown whole and posted on the person's word, so nothing changes; no concern).

reflect after 2026-12-21: classes/base/BASE.md as of v0.1.378 (D300: a classifier misjudgement goes "to the liaison" for Claude
Code; Claude Code is not one of this seat's upstreams, and the line names no liaison: kit #1260, filed by another seat,
covers it. Until it is answered, such a report reaching this seat is forwarded to agents-kit/liaison, whose upstream
Claude Code is).

**Priming c339487** (a cap on a proven break; adoption maps to the lead) was read; no concern.
