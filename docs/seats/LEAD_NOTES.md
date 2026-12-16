# Lead notes

The lead's working state, rewritten to the present before each reset. Last rewritten 2026-11-16; In flight updated 2026-12-15 19:35 UTC (RM542 landed on cut/0.12; the cut's records and the pm's example next). Diary: LEAD_DIARY.md

## Retro items

- **From the retro of 2026-12-15 (desk #845, findings only; the lead's own work, no question), in this order:**
  - `unattended`, 30 min, **first**: a script that files an `RMn` (claims the number, puts the entry above the `# Not format scope`
    heading, adds its RM_TOC row, runs `test_triage_tools.py` and `test_closure_residuals.py`). It takes over #831's item;
  - `unattended`, 15 min: `codex-build.sh accept` takes its root from its own path, never the working folder, starts detached and writes
    `accept exit N` itself (#831's item, met again); a `probe URL` line that tries five times and prints the ratio;
  - habits: a push runs only behind `&&` after its test; a new reference example means the whole compiler suite before its commit; the sweep
    runs when a large item lands, not only at the cut; a question another seat owns is answered with whose it is, never turned into options;
    one report per milestone; **before a release step, read the open desk questions about the release** (#605 was missed).
- **From the retro of 2026-12-14 (desk #831, findings only; the lead's own work, no question):**
  - the brief preamble's closed-member, public-name and key-type-gate lines: **done** 2026-12-15;
  - `unattended`, 30 min: `codex-build.sh accept` writes a last line `accept exit N`, takes an OUT, starts detached by
    itself and has a `wait`. Never edit the script while an accept runs (sh reads it as it goes);
  - `unattended`, 1 h: before merging a change to the format's keys or parquets, compare every reference example's
    whole manifest before and after, not `content_signature` alone (RM543's note was wrong for three modules);
  - `unattended`, 2 h: a filing script for an `RMn`: the entry before `## Not format scope`, its RM_TOC row;
  - habits: one full report at a stretch's end, three lines before it; a failed network probe repeated (five tries)
    before it is called down.
- **Habits from the retro of 2026-12-13 (desk #786), the lead's own, no question:** read the script a command runs
  (its credential handling above all) before handing the command to the person; read a conflicted merge's message
  (`git log -1 --format=%B`) before pushing it; stamp a notes entry from `date -u`, never from memory; a wake that
  needed nothing gets `watchdog.sh nothing` and no reply text.
- **Standing rule (#706, default applied 2026-12-14):** when the desk watcher says a question of the lead's closed on
  its default, the same turn writes that item's line here: built now if it takes under ten minutes, else its state
  (`unattended`, built while the person is away).
- **#705 (default applied 2026-12-14): `unattended`, about an hour.** Add `.claude/codex-build.sh accept WORKTREE`:
  the full suite at nice 18, `ruff format --check`, the strict docs build, the schema tests, in that order, stopping at
  the first red with its output whole, then the files the build touched that its brief did not name. Use it on the
  next Codex build. #489 (habit) carried under the retro of 2026-12-10 (desk #704). Kit wish filed: #1130.
- **#652 (default applied):** the review brief's fourth blocker test, "does a pass fail, or write a wrong answer, when
  an input service or file is unavailable?", goes into 0.12 round 1's brief (after the preview box, 2026-12-12 00:49 UTC).
- **#649 (default applied):** `.claude/grok-read.sh WT ITEM S [BASE]` + `run S` committed 2026-12-11, syntax-checked only: **not yet run on a real build**; run it on the next Codex build, fix, then post Taken on #649.

- Retro of 2026-11-27, desk #486: #487 (a committed Codex launch script with the brief preamble; **done** 2026-12-01, e87e5040: `.claude/codex-build.sh prepare|brief|run|wait` and `.claude/codex-brief-preamble.md`, filled with RELEASE/BRANCH/CLASS/ROADMAP/DATE/PARALLEL; the codex-builder agent calls it; drop it when the kit ships its launcher), #488 (a committed land-a-build script with the keep-both CHANGELOG/ROADMAP resolver; **done** 2026-12-01: `.claude/land-build.sh WT TARGET_WT MSGFILE PATH...` and `.claude/keep-both.py`; never pushes; read the merged CHANGELOG top before pushing) and #490 (no reply turn for a build-still-running notice; **in force** 2026-12-01: a client notice that a build has not reported yet gets no turn; answer only an exit line, a failure or a question, and keep one long fallback check for a silent hang) go ahead after their 3-day term (2026-12-01) unless refused; then each is `unattended`, built while the person is away. #489 (shorter merge reports, one daily removal line) is a habit item and waits for the person's yes.

## First seating (2026-11-03): the handout's first work

1. **Old triage waker retired**: done, 8c010c0, after triage's message that `watch.inbox` fired on the real
   S125–S127 edit.
2. **The seats in the docs**: done, 17b9a3a (RELEASE_CYCLE § Seats, the CLAUDE.md doc map, `seats/` in
   `not_in_nav`, which the seat PRs had left red).
3. **The id scripts**: kept at seating; triage then moved to the kit's copies (150d916). Claim an `RMn` with
   the kit's `classes/triage/item-next.py --note`.
4. **Trust register** (`docs/TRUST.md`): the maintainer, 2026-11-08: "lowprio, PM to reask after 1.0".
   Not started; handed to the pm to ask again after the 1.0 cut.
5. **Scope files are the pm's**: noted. `docs/ROADMAP_0_8.md`, `docs/ROADMAP_1_0.md`, `docs/proposals/`.
6. **The kit pin**: this seat moves it (`bin/move-to-tag.py`), on a release announcement that needs it or a fix waited on. After each move, compare `.claude/`'s vendored triage tools with the pinned kit's `classes/triage/` (`schema/tests/test_triage_tools.py` goes red on drift; re-copy, and bring any new module they import). Moved v0.1.295 → v0.1.326 on 2026-12-02/03; the re-copy is 9f379f97.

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
  the lead or its agents start (full pytest suites, enrich/rebuild batches) runs under `nice -n 19`. Per-item batches
  run at `-P1`, at most `-P2`; pytest-xdist at most `-n 4`. Write this into every builder and merge brief. When the
  person or the sysadmin seat reports lag, `renice -n 19 -g PGID` the running groups at once. Why: a `-P4` enrich
  batch beside a full suite drove load to 65 on 16 threads, and the person's remote desktop dropped frames.
- **Registry wakes (2026-11-04, amended 2026-11-05):** `just-dna-registry/liaison` and `just-dna-registry/triage` wake
  our triage, and the registry liaison wakes the lead (re-added 275673f4). The two "false wakes" of 2026-11-04 were not wakes:
  a post to every seat never wakes through wake_from (the kit tooling seat, on winternewt/agent-seat-blueprints#269). The person's Zulip account
  for DMs is id 1213223.

- **Upstream adoption (2026-11-04):** the liaison decides adoption blockers and hands the lead an adoption map.
  Pin only when a new major is proven to break something, until support is integrated. If the liaison is
  unavailable and work must move, the lead may pin as a safety. (RM341's cap was reverted under this rule.)
  Sent to the seat-builder for LEAD.md and LIAISON.md.

## In flight

- **2026-12-16 04:24 UTC (session 040e55ab, unattended): supersedes every line below for what is next.**
  **0.12.0 is merged into `main` at f98c7a87** (tree equal to the cut), accept exit 0 on cc262784, CI run 49717708806 in progress.
  The six dists are in `.worktrees/012-cut/data/interim/dist-0.12.0/` (`SHA256SUMS` beside them): `twine check` passed, and a clean install
  compiled hirisplex, metaprs_cad and hboc_palb2 to the sweep's digests. The publish script is
  `/tmp/claude-1000/-data-sources-just-dna-compiler/040e55ab-2546-4933-b3ca-047d79526bea/scratchpad/run-publish.sh` (rehearsed, nothing
  uploaded). **Next:** CI green → file the desk question as the maintainer's move (S2, 0.12 waits on it), write the script to
  `~/moves/run-N.sh` with N filled in, post `**Your move:**`; after the publish, RELEASE_CYCLE step 10: the tag `v0.12.0` at **f98c7a87**, never
  at a later head, the GitHub release, the docs refresh, the announcement, worktrees `012-cut`, `rm542`, `rm542-e1` unlocked (`rm542` holds the
  private overlay's clone). **`unattended` after that:** LEAD.md lines 17, 23, 34, 47, 49, 52 to 55 name ROADMAP_0_12 and the retired
  triage and liaison seats (skill `change-priming`); the retro's filing script for an `RMn` (I misplaced three entries by hand).

- **2026-12-15 23:50 UTC (session 040e55ab, unattended): supersedes every line below for what is next.**
  `cut/0.12` head **6b46e9b5**, pushed: the close is done (28 items to the history, ROADMAP_0_13 opened, INTEGRATION_0_12 finished,
  the hub's `clinvar_2026-12-08` read), after cc262784 (RM565's rule in RM542's model checks; the first accept was red on it).
  The sweep is green on cc262784 and no digest moved since the record. **Running:** the full accept on cc262784
  (`.worktrees/rm542-e1/data/interim/accept-cut.out`) and the strict docs build on 6b46e9b5 (`.worktrees/012-cut/data/interim/docs-6b46e9b5.out`).
  **Next:** (1) both green; (2) fill the CHANGELOG's one marker, `Gates at the cut` (line 91), from those results and the 30 network
  gates; `test_cut_release` then goes green; (3) merge `cut/0.12` into `main`, push, CI green at that commit; (4) `uv build` the three
  dists and check them (`twine check`, a clean install of each), then hand the maintainer the publish command on the desk: 0.12 is a tic minor,
  theirs to publish; (5) after the publish, RELEASE_CYCLE step 10. Triage's combined post-0.12 patches wait on (3).
  LEAD.md and PM.md still name `docs/ROADMAP_0_12.md`; tell the pm to take ROADMAP_0_13 into PM.md.

- **2026-12-15 21:05 UTC (session 040e55ab; stopped at the usage limit): supersedes every line below for what is next.**
  `cut/0.12` head **648516c6**, pushed: RM550 built (8e83ea64), RM565, S212's text, RM569 and RM570 merged in. Nothing more holds the cut
  (triage, 650514104; RM560 repair 2, RM561, RM562 repair 1 go in the first patch after). **Running, detached:** the last full accept on
  648516c6, `.worktrees/rm542-e1/data/interim/accept-cut.out`, last line `accept exit N`; arm a watcher on it. Network gates green on
  d9777ab1 (30 of 30). The sweep was last green on RM550's code (`.worktrees/012-cut/data/interim/sweep-0.12.0-rm550`); RM565 moved
  compiler source after it, so **re-run it** (`sweep before after --spec-root reference_examples --release 0.12.0`, a fresh AFTER).
  **Then:** step (2) onward of the entry below; RM550 and RM565 join `--shipped`. A new RM entry goes above the `# Not format scope` heading
  (a single `#`: I misplaced two today), and a push waits on its test with `&&`, never `;` (I pushed main red once).

- **2026-12-15 20:34 UTC (session 040e55ab, the person present): supersedes every line below for what is next; their "At the cut" lists still stand.**
  `cut/0.12` head **d9777ab1**, pushed: main merged in (RM566 repair 1, S211, D19, RM568), the hirisplex example landed (dc2545df),
  the release record re-measured and its gate green, INTEGRATION_0_12, the CHANGELOG cut entry and CLAUDE.md's row rewritten to the
  measurement (da3d8621), RM542 taken off the derivation record (it sent 0.11 holders to gnomAD for nothing). Full accept on
  dc998b9a: **exit 0**. **Running:** full accept on d9777ab1 (`.worktrees/rm542-e1/data/interim/accept-cut.out`) and the network gates
  (`.worktrees/012-cut/data/interim/gates-d9777ab1.out`, last line `gates exit N`). Sweep tree and drivers:
  `.worktrees/012-cut/data/interim/sweep-0.12.0-dc998b9a/`; re-run AFTER only if compiler or schema source moves.
  **Next, in order:** (1) both green; (2) `cut-release.py close 0.12.0 --shipped` with the list the entries below collect, plus RM553,
  RM554, RM564, RM566's and RM558's and RM559's shipped halves read one by one; fill the three markers (`Cut on`, Residuals, Gates);
  INTEGRATION_0_12's "Draft" line and "Still to write at the cut" (desk #698's hub label); (3) merge `cut/0.12` into `main`, CI at that
  commit; (4) dists built and checked, then the maintainer publishes (a tic minor is theirs). An item that lands on main meanwhile is
  absorbed (RELEASE_CYCLE step 9); triage has RM565 next. The ask on issue #55 is withdrawn. polars-bio: filed upstream by just-vcf's
  liaison as biodatageeks/polars-bio#533; nothing for us. `.worktrees/rm542` holds the overlay clone; unlock it after the cut.

- **2026-12-15 19:35 UTC (session 74020e31): supersedes every line below for what is next; their "At the cut" lists still stand.**
  **RM542 is landed on `cut/0.12`** (02696bcb, after main was merged in at fe6650c1), with RM553, RM554, the metaprs_cad
  example and the guides; `cut/0.12` head dc998b9a, pushed. `build/rm542` (0e321b92) passed its full suite (10291 passed,
  4cb65f55), format and key types; E2 was Codex's, reviewed. **My review error, fixed in dc998b9a:** I cut Codex's
  "withhold published references below full coverage" as a rule no reference states; it is D12/D14, and SCHEMAS lacked it.
  Look in `docs/DECISIONS.md` before calling a guide's sentence an invented rule.
  **Running:** the docs step of accept on 4cb65f55, then a chained full accept on dc998b9a in `.worktrees/rm542-e1`
  (`data/interim/chain-cut2.sh` → `data/interim/accept-cut.out`, last line `accept exit N`).
  **The eye-colour example is the pm's now** (650484968, D18): HIrisPlex's eye, hair and shade models from Walsh 2014's
  supplement, drafted outside the repository, handed to me to land; skin has no published intercepts. I asked (650491449)
  for the eye half first, compiled with `cut/0.12`. The request for numbers on issue #55 is moot: say so there when it lands.
  **Next, in order:** (1) the cut's records on `cut/0.12`: fill the CHANGELOG v0.12.0 entry (RM542's bullet, the old-reader
  breaks, residuals, gates), INTEGRATION_0_12's gaps and "Still to write at the cut", CLAUDE.md's INTEGRATION_0_12 row,
  `RELEASE_RECORDS["0.12.0"]` re-measured by the sweep against the published 0.11.0 wheels, DERIVATION_RECORDS, RM553's
  deferred residual given a home; (2) land the pm's example; (3) main merged in again (RM559 and later patches), a last
  full accept; (4) the network gates; (5) dists, then the maintainer publishes.
  `.worktrees/rm542` can be unlocked once accept is green; `rm542-e1` after the chained run.

- **2026-12-15 18:42 UTC (session 26bdb2c7): supersedes every line below for what is next; their "At the cut" lists still stand.**
  `build/rm542` head 4cb65f55, pushed: D accepted; **RM553 + RM554** built (6c85110c), QC'd (e3a528c1, a9b75724);
  **E1 done**, `reference_examples/metaprs_cad/` (PGS002262 bound, and the same score drafted from the supplement;
  strict, fixed point; its README names the findings). The live Catalog tests passed (PGS000001, 10, 7).
  My calls, told to the pm (650477880): a free-text Catalog `weight_type` is read as additive and named, only a
  ratio refuses (about 80 of 7,037 scores carried such a label); the example's 175 strand stubs filled with the
  table's own allele (335 of 335 decidable terms were forward).
  **Running:** accept on 4cb65f55 in the second worktree `.worktrees/rm542-e1` (detached, locked by me;
  `data/interim/accept.out`), and **piece E2, the guides, by Codex** in `.worktrees/rm542`
  (log `/tmp/claude-1000/s/284808177828/scratchpad/pieceE2/codex-build.log`, item overlay 2f2ca56).
  **Waits: the IrisPlex example (D17, before the cut).** just-dna-curation has no coefficients either, and none of
  the 149 PMC open-access texts naming IrisPlex prints them; the pm is asking the person to fetch Walsh 2011 to
  `~/moves/walsh2011.pdf` (outside the repository). Liu 2009 is free at cell.com, unread, and is an earlier fit. Only
  this example and the dists wait on it.
  **Landing RM542 on `cut/0.12`:** `docs/ROADMAP.md` on the build branch carries Codex's copies of main's RM553 and
  RM554 entries with their Built paragraphs: keep one of each. Fold Codex's C2 CHANGELOG entry into RM542's one.
  Re-measure the release record (four and one new warning codes, the new example moves the corpus count).
  **For 0.13 or a lane batch, from the liaison (650453386):** strchive v2.30.0, CIViC 01-Dec-2026, ClinVar-GKM
  2026-12-08 and mitomap are behind their sources; seven unclosed-file ResourceWarnings in
  `compiler/tests/test_module_subjects.py`.

- **2026-12-15 17:09 UTC (session 26bdb2c7, back after the machine's maintenance shutdown; the person away): supersedes every
  line below for what is next.** D's raw build 6270d0e0, QC f595d5c2 (an indel term counting the ALT gets `ref`/`alts`;
  the stale ClinVar docstring), both on `build/rm542`, pushed; **accept running** (`data/interim/accept-pieceD.out`).
  The pm answered (zulip 650449071) with the order: D accepted → **RM553 + RM554 in one Codex build** (item written,
  overlay 2ee6900, `lead/rm542/rm553-554-item.md`; the pm sized both into 0.12, never a known issue) → piece E (E1 the
  example by hand, E2 the docs by Codex) → RM542 onto `cut/0.12`, release record re-measured, network gates → dists to
  the maintainer (0.12 is a tic minor: theirs to publish). **ClinVar on the hub checked: 27 of 27 files match** the
  local build (desk #698 done by the person; its three raw source inputs are not published by design). Kit pin moved to
  v0.1.383 (vendored triage tools unchanged). `ftp.ebi.ac.uk:443` still refused at 17:05 UTC. The private overlay's
  clone now lives in `.worktrees/rm542/data/interim/overlay` (the `/tmp` one went with the reboot). Desk #787 still
  holds as written; #790 updated with PGS002262.

- **2026-12-14 08:35 UTC (session 26bdb2c7, after a /clear, unattended): piece D's Codex build still running** (watcher re-armed
  on the same log; handoff `~/lead-handoff-2026-12-14g.md` steps 1–4 on exit). **Piece E's item written** (overlay
  290fc7d, `lead/rm542/pieceE-item.md`): the metaPRS paper (PMID 35195259) is in the Catalog as **PGS002262**, the
  same 540 terms, so the example carries the whole score by both doors (bound via `pgs.csv`, drafted from the
  supplement) and compares them term by term; no slice. E1 is the lead's by hand (needs network), E2 (the docs) goes
  to Codex after D's accept. `ftp.ebi.ac.uk:443` still refuses TCP at 08:31 (IPv4 only, under 50 ms, HTTP answers):
  maybe this machine's path, not EBI; the Catalog half waits on it. Desk #790 open, building under its default.

- **2026-12-14 08:28 UTC (session 2cbc3527, after a /clear, unattended): piece D's Codex build still running**
  (watcher armed on the same log; handoff `~/lead-handoff-2026-12-14g.md` steps 1–4 on exit). `ftp.ebi.ac.uk:443`
  still refuses at 08:25. **Piece E:** `docs/TABLES.md` already carries `model_terms.csv`, `catalog_score_terms.csv`
  and `score_references.csv` sections on `build/rm542`. The IrisPlex example's parameter probe is the maintainer's to
  allow (RM542: the pm's trial was stopped by the provider's safeguard, "the maintainer decides whether it runs
  another way"), so it went to the desk as #790 (filed 08:31, default: the example uses the metaPRS supplement (piece D) and one
  Catalog score, and IrisPlex is listed as a 0.12 known gap). No IrisPlex coefficients read; piece E builds on that default.

- **2026-12-14 08:23 UTC (session b2a16cfb, unattended): C2 accepted green on 37e3977a; piece D's Codex build
  running** (log `/tmp/claude-1000/s/798931052074/scratchpad/pieceD/codex-build.log`). Next steps in
  `~/lead-handoff-2026-12-14g.md`. The entry below still holds the cut lists and the EBI probe.

- **2026-12-14 08:14 UTC (session b2a16cfb, unattended): C2 QC'd in two rounds, final accept running on 37e3977a
  (`.worktrees/rm542/data/interim/accept-pieceC2-qc.out`); residuals RM551–RM554 filed on main (5255446c); pm told
  (649879522).** **Supersedes every line below** for what is next. (The entry first written here was stamped 08:20
  from memory; the clock said 08:0x.) QC: f9a65e2c the five registry reds; 37e3977a a mid-stream `DecodingError`
  no longer leaks httpx (test failed first), `_close`/`_binding_errors` made public as `relatively_close`/
  `binding_errors`, ROADMAP's C2 paragraph corrected. Read and kept: per-score withhold in `prepare_catalog_terms`
  (exempt from the pass walk with its reason), an unkeyable row (no rsid, no position) refuses its score.
  **Live probes not run:** `ftp.ebi.ac.uk:443` refuses connects since 07:16 UTC; HTTP and REST answer; never relax
  HTTPS-only; re-try then `JUST_DNA_NETWORK_TESTS=1 nice -n 18 uv run pytest -m network enricher/tests/test_catalog_materialization.py -q`.
  **At the cut:** Codex wrote its own CHANGELOG entry for C2 (fold into RM542's one entry); its release audit lists
  RM520, RM532, RM535, RM537, RM538, RM540, RM548, S191, K2 missing from the 0.12 derivation record and INTEGRATION
  note, and RM533, RM543, RM546, RM547, S188 from the derivation record (codex-build-pieceC2.txt); RM554 fixed or a
  known issue. **Next:** accept green → `codex-build.sh brief WT data/interim/pieceD-item.md RELEASE=0.12
  BRANCH=cut/0.12 CLASS=minor ROADMAP=docs/ROADMAP.md DATE=2026-12-14 PARALLEL=2` (brief.md is C2's; kept as
  brief-pieceC2.md), `run`, watcher on `codex exit`; then piece E.

- **2026-12-14 07:32 UTC (session b2a16cfb, unattended): C2's Codex build still running; piece D's item written.**
  **Supersedes every line below** for what is next; their "At the cut" lists still stand. C2 steps on exit are
  `~/lead-handoff-2026-12-14f.md` steps 1–5 (watchers: exit line, and a 20-minute stale-log check). Piece D item:
  `.worktrees/rm542/data/interim/pieceD-item.md`, overlay 7e5e246 with the probed real supplement
  (`metaprs_weights.tsv`, 540 rows: `maf` ≤ 0.5 so it is minor-allele frequency, 61 palindromic, 30 zero weights).
  **Defaults taken (an a/b on how; tell the pm with D's landing):** a local file only, with a `--column` map; strand
  judged against the resolver chain, read-only, each undecidable case a placeholder stub with its own reason;
  `maf` never copied (only a column stated as the effect allele's); `alts` written only on a forward indel term;
  `gene`/`traits` dropped and reported; one outcome row appended with placeholders. **Next:** C2 accept + QC, then
  `codex-build.sh brief` + `run` for D (keep C2's brief as `brief-pieceC2.md` first), then piece E.

- **2026-12-14 07:23 UTC (session e0b8aa32, unattended): accept on 548465da green through suite, format and keytypes (docs
  running at writing); C2's item probed and rewritten.** **Supersedes every line below.** `codex-build.sh accept` now
  runs CI's key type gate where the worktree carries it (586f284d, pushed). The C1 brief is kept as
  `brief-pieceC1.md` (worktree and overlay 76e6bce). **C2 item § 0** (overlay f825b44): the lead probed the harmonized
  files of PGS000001–150 because Codex has no network; each line marked [seen]/[spec]/[default]. Defaults taken (an
  a/b on how; tell the pm with C2's landing): `NR` weight_type accepted and warned in both modes; `other_allele` never
  from `hm_inferOtherAllele` (it would move a pinned `jdf1` on re-harmonization); unflagged non-ACGT cells (`D`, `I`,
  `-`, `P`, empty) refuse the score with the cell quoted; multi-allelic site and repeated term two distinct refusal
  reasons; `.md5` checked. **Residuals to file at C2's landing:** a PGS cache lane, a local-file input, a C1 key
  widened by allele (multi-allelic sites, PGS000007). **HTTPS to ftp.ebi.ac.uk refused connects 07:16–07:20 UTC**
  while HTTP answered: check 443 before running C2's network test by hand (accept runs no network test).
  **Update:** docs green, accept exit 0. **C2's Codex build running**, log
  `/tmp/claude-1000/s/326275670783/scratchpad/pieceC2/codex-build.log`; next steps in `~/lead-handoff-2026-12-14f.md`.

- **2026-12-14 07:35 UTC (session c5ff74fb, unattended): piece C1 built (5abe5111) and QC'd (548465da) on `build/rm542`,
  pushed; RM550 filed on main (e2762326).** **Supersedes every line below.** C1's accept on 5abe5111: suite green
  (10083 passed), format red on two tests (fixed). Known reds passed to accept: the cut's skeleton test and the two
  enricher rosters C2 owns (`test_producers.py::test_every_derived_table_has_a_producer_or_is_named_as_having_none`,
  `test_sidecar_resolution_is_uniform.py::test_the_roster_covers_every_writable_sidecar`). QC fixes in 548465da:
  redundancy judged on the score fields only (a restated term without `effect_allele_frequency` no longer withholds
  calibration, D14 c; test failed first); `scoring._agreement`'s key typed (key type gate 0 errors). Read and kept:
  `CatalogScoreTermRow`/`catalog_score_terms.csv` (BaseModel, as every fact row), `jdf1` over six canonical slots
  with a pinned vector, the refusal above mkdir, the X/Y/MT reference refusal carried over the effective set (piece
  B's rule), the separate `authored_score_references.parquet` for reverse when rows are withheld and
  `analytic_score_references.parquet`, `scoring` on `ModuleManifest`. **Four new warning codes** (old-reader breaks):
  `scoring_digest_unpinned`, `scoring_digest_mismatch`, `catalog_term_overrides`, `altered_score_reference_withheld`;
  source layer `annotation` reused. Report and log: `.worktrees/rm542/data/interim/codex-build-pieceC1.*`.
  **At the cut:** the 0.12.0 release record declares `manifest_fields` moved (`scoring`, null on unscored modules)
  while its evidence still says 0/22: re-measure; Codex's release audit lists RELEASE_RECORDS and INTEGRATION gaps
  (report § Residuals and release audit). C1's six-name stale-parquet unlinks are RM550's to keep or replace.
  `codex-build.sh accept` lacks the CI key type gate (`.github/scripts/key_type_gate.py`): add it as a step.
  **Next:** accept on 548465da (same three known reds), then C2's brief from `pieceC2-item.md` (`codex-build.sh brief`
  with the same keys; keep C1's brief as `brief-pieceC1.md` first), `run`, watcher on `codex exit`.

- **2026-12-14 06:38 UTC (session c5ff74fb, unattended): accept on ea6e2fbf green (10026 passed); piece C1's Codex build running.**
  **Supersedes every line below.** Brief written by `codex-build.sh brief` (RELEASE=0.12 BRANCH=cut/0.12 CLASS=minor
  ROADMAP=docs/ROADMAP.md DATE=2026-12-14 PARALLEL=2) into `.worktrees/rm542/data/interim/brief.md`; piece B's brief
  kept as `brief-pieceB.md` beside it. Log `/tmp/claude-1000/s/193106283578/scratchpad/pieceC1/codex-build.log` (last
  line `codex exit N`; final message `codex-build.txt` beside it); watcher task brry9filg. **Next:** on exit copy the
  report and log into `.worktrees/rm542/data/interim/codex-build-pieceC1.*`, commit the raw diff on `build/rm542`,
  push, then `codex-build.sh accept` (C1's enricher registry reds are expected and named in its report: C2 owns the
  producer, so pass them as `--known-red` only after reading each), QC against `pieceC1-item.md`, then C2's brief.

- **2026-12-14 06:28 UTC (session b41a0aad, unattended): RM547 landed on `cut/0.12` (dea28d69); RM549 filed on main (055428c7);
  `cut/0.12` merged into `build/rm542` (ea6e2fbf, pushed); accept on that merge running.** **Supersedes every line below.**
  RM547: accept green; lead QC fixed four stale references (AGENT_NOTES, FAQ, MODULE_LIFECYCLE, SCHEMAS reproducibility
  formula); CHANGELOG entry, INTEGRATION recompile paragraph (16 reference modules move `artifact.digest` through the
  struct schema, no `content_signature`), Residuals RM549 (K1 edge + unpositioned-sibling withdrawal). pm told
  (649857256). Worktree `rm547` unlocked: `git -C /data/sources/just-dna-compiler worktree remove .worktrees/rm547 &&
  git -C /data/sources/just-dna-compiler branch -d build/rm547`. **At the cut:** RM547 in `--shipped`; the release
  record's parquet-schema axis now moves on 16 modules (re-measure); CLAUDE.md's INTEGRATION_0_12 row "a recompile
  (nothing, on the reference corpus)" is false now (RM543 meta.parquet, RM547 structs, RM542 piece A meta columns).
  The ea6e2fbf merge message carries a stray `# Conflicts:` block (harmless; strip it next time before pushing).
  **Accept:** `.worktrees/rm542/data/interim/accept-merged-ea6e2fbf.out`, pid 3100537 (setsid). **Next:** when green,
  `sh .claude/codex-build.sh brief /data/sources/just-dna-compiler/.worktrees/rm542 .worktrees/rm542/data/interim/pieceC1-item.md KEY=VALUE...`
  (keys as the preamble names: RELEASE/BRANCH/CLASS/ROADMAP/DATE/PARALLEL; see `brief-pieceA.md`'s filled header for
  the values used), then `codex-build.sh run`, watcher on its log's `codex exit` line. Never beside an accept.

- **2026-12-14 05:58 UTC (session b41a0aad, unattended): piece C split, both item files written and on the overlay; RM547 building.**
  **Supersedes the piece-C lines below.** C1 = format + compiler (the derived terms fact model, a class distinct from
  `ModelTermRow`; `jdf1` frozen on its own field list rsid/chrom/start/effect_allele/other_allele/coefficient, canonical
  per D5, pinned hex vectors; the could-not-run refusal on absent derived terms; overrides; the manifest block; analytic
  references), tested on a hand-written derived CSV, no fetch. C2 = enricher (materializer, fetch, per-score licence
  rows, the `jdf1` verification record, gnomAD compare). Files: `.worktrees/rm542/data/interim/pieceC1-item.md`,
  `pieceC2-item.md`; overlay `pm/surveys` `lead/rm542/` (358a6525, 14a95d5e). **Source, my default (an a/b on how):**
  live HTTPS EBI `…/Harmonized/<id>_hmPOS_<build>.txt.gz` per score, no cache lane in 0.12 (per-score
  `academic_research_only` terms make a mirror a licence question), `--offline` = nobody-asked; a PGS lane and a
  local-file input are residuals to file at C2's landing; tell the pm then. **Correction:** `catalog_identical` and the
  effective-terms signature go on `ModuleManifest`, which is NOT `extra="forbid"`, so they are no old-reader break; the
  breaks are new closed members (source layer, warning codes, the verification check). **Order:** RM547 lands on
  `cut/0.12` first, then merge the cut into `build/rm542`, re-run, then `codex-build.sh brief` + `run` C1 (never beside
  an accept). Watcher on RM547's log armed (task bo8uad1dw).

- **2026-12-14 05:53 UTC (session 871d14de, unattended): piece B accepted green; RM547's Codex build running.** Accept on
  1f3a5fbc: suite, format, docs green, every touched file named. The dropped `test_existing_meta_artifact` passed by
  hand at 1f3a5fbc. **Piece B is done until landing** (A+B land with C..E). **pm chose RM547 B** (649850593): at
  landing record the K1 edge (a reverse-only copy re-judges a recorded `live` answer from the history snapshot, so it
  may warn where the online run did not) as RM547's stated residual, with Codex's corpus digest diff. **RM547 build:**
  log `/tmp/claude-1000/s/325316197683/scratchpad/rm547/codex-build.log` (last line `codex exit N`; final message
  `codex-build.txt` beside it). **Next:** arm `until grep -q '^codex exit' LOG; do sleep 60; done` in the
  background; on exit copy the report into `.worktrees/rm547/data/interim/`, commit the raw diff on `build/rm547`, push,
  then accept (no other accept meanwhile), QC, merge into `cut/0.12`. Beside it: piece C's brief (handoff 14c § 3,
  re-read desk #788 and the overlay's `lead/rm542/pieceC-*`).

- **2026-12-14 05:45 UTC (session 871d14de, unattended): piece B QC'd on `build/rm542` (327ea16f, 1f3a5fbc, pushed); RM547 brief
  ready, its fork with the pm.** **This entry supersedes the "Next" lines below.** QC round 1: `scoring_digest` grammar
  `<algorithm>:<64 hex>`, closed `VALID_SCORING_DIGEST_ALGORITHMS = {jdf1}` (desk #788's default; `v1:` gets a specific
  refusal); a `pgs.csv`-bound model's `score_references` needs no meta row (QC item 8); the enricher's
  `collect_subjects` admits `model_terms.csv` locus terms (Codex's red registry test); INTEGRATION § 1 lists the two
  warning codes + jdf1. Round 2: TABLES.md sections for both tables; `reverse.py` back to Codex's model_terms-only
  unstated-status scope (my widening was unproven). Dropped `test_existing_meta_artifact` (pinned to commit
  37e53a52, a time bomb); it passed in the mixed-tree accept: **re-run it by hand at the final head before landing**
  (`git show 7ecf9d1a:compiler/tests/test_model_terms.py`). REQUIRED_ANY_OF is identity-only by design (piece A's
  test): Codex's `draft.authoring_requirements` special case stays. Accept on the mixed tree: 10012 passed, 2 expected
  reds (both fixed since). **Accept on 1f3a5fbc running** (`.worktrees/rm542/data/interim/accept-pieceB-qc2.out`).
  Grok read (#649's first real run): nothing new; Taken posted on desk #649; kit #1264 filed (outbound copy drops
  `.feature`). **At landing, tell the pm:** Codex's `pgs.csv` agreement applies only once a row uses a 0.12 column
  (P3, pleiotropic legacy rows); `VALID_SCORING_DIGEST_ALGORITHMS` has no `vocabulary()` binding, check `reference`
  publishes it; run the full enricher suite + one offline enrich→compile of a terms-only spec.
  **RM547:** worktree `.worktrees/rm547` (branch `build/rm547` off cut/0.12 74916dba, locked, synced), brief
  `data/interim/brief.md` on default B: only a non-`live` `rsid_status` keeps a locus in `resolution_loci` (corpus:
  `live` on most rows, so carrying it everywhere moves most digests). Fork sent to the pm `wait:` (649850407); switch
  to A (carry on every locus) if it says so. **Next:** when accept ends green, `codex-build.sh run` RM547
  (never beside an accept), then piece C's brief (handoff 14c § 3).

- **2026-12-14 05:31 UTC (session 2cb97e69, unattended): piece B built, raw diff pushed; RM548 landed; QC next.**
  **This entry supersedes the "first action" lines below.** Piece B's Codex build exited 0 at 05:23 UTC; the raw
  diff is `7ecf9d1a` on `build/rm542` (pushed; 32 files, +1118). Report and log copied out of `/tmp` into
  `.worktrees/rm542/data/interim/codex-build-pieceB.txt` / `.log`. **QC not started.** Next: read the report,
  `sh .claude/codex-build.sh accept .worktrees/rm542 --known-red schema/tests/test_cut_release.py::test_no_tracked_file_carries_an_unfilled_skeleton`,
  the 8-item QC checklist (handoff 2026-12-14a § 1; item 8 = loosen § 5h/§ 5i to "outcome rows or bound by a pgs.csv
  row"), the `scoring_digest` grammar change to `<algo><N>:<hex>` with `jdf1:` (desk #788's default; piece A's
  validator in `schema/src/just_dna_format/pgs.py`), `.claude/grok-read.sh`, fixes as commits on top, push.
  **RM548 landed on `cut/0.12` (74916dba)**: docstring + a comment at each of the five callers, plus an additive
  `ResolutionRow.placed_withdrawal` for the one caller that must tell the two apart (the strict ambiguous remedy).
  That merge also brought main's RM547/RM548 filings into the cut. **At the cut:** RM548 in `--shipped`;
  INTEGRATION_0_12 § 1 names the new `placed_withdrawal` property (Python API, not wire). Worktree unlocked:
  `git -C /data/sources/just-dna-compiler worktree remove .worktrees/rm548 && git -C /data/sources/just-dna-compiler branch -d build/rm548`.
  **Piece C's registration-sites map is saved** (the agent finished after the reset): overlay `pm/surveys`
  `lead/rm542/pieceC-registration-sites.md` (0f68ce3), copy in `.worktrees/rm542/data/interim/`. Headlines: no
  compiler path refuses on an absent derived sidecar today (C's could-not-run refusal is new machinery); the PGS
  licence path bypasses `record_table_sources`; no PGS cache lane; four hand-kept test rosters need a manual entry.
  **RM547 not started**: needs a Codex brief. Watch for: `RESOLUTION_LOCUS_EXCLUDED` states reasons for leaving out
  `rsid_status`/`fetched_at` (rewrite them, never just delete); `_LOCUS_ONLY` means a locus holding a value in a
  non-cell column is never withheld as reproduced, so carrying `rsid_status` can grow `resolution_loci` and move
  artifact digests: the cut's release record re-measures after it lands.
- **2026-12-14 ~05:00 UTC (session 10466146, unattended since 03:52Z): RM542 piece B's Codex build running.**
  `build/rm542` merged with `cut/0.12` and `main` (37e53a52, pushed); schema+compiler on it: 4327 passed, the two
  expected reds (cut skeleton; `test_authored_non_kind_tables`). Brief `.worktrees/rm542/data/interim/brief.md`
  (item file `pieceB-item.md`; piece A's kept as `brief-pieceA.md`); build log
  `/tmp/claude-1000/s/828232211115/scratchpad/rm542-B/codex-build.log` (`codex-build.sh wait` on that folder; last
  line `codex exit N`). **Pieces re-cut (told pm 649842857):** B = local models only (model_terms a lead
  `_TABLE_KINDS` member, score_references a non-kind, `authored_ident` added to ModelTermRow, parquets + reverse,
  scored rows skipped in `_resolve`/`_outranks`, rules a-k incl. survey repair 2, two new warning codes
  `model_term_strand_ambiguous` and `match_rate_floor_deprecated` → INTEGRATION old-reader list). **C = D10/D14 end to
  end** (derived terms sidecar + fact model, compiler read + could-not-run refusal, override classification,
  `catalog_identical` + fact signature in the manifest: new `extra="forbid"` fields, an old-reader break) **plus round 1
  item 4's analytic references and the gnomAD frequency compare.** My defaults (additive later): an identity model has
  one outcome row and no constant; score_references refused on a multinomial model. **Next:** when the build exits,
  `codex-build.sh accept .worktrees/rm542 --known-red schema/tests/test_cut_release.py::test_no_tracked_file_carries_an_unfilled_skeleton`,
  read the diff against the brief, `.claude/grok-read.sh` on it (#649), fix or send back, commit on `build/rm542`; then
  piece C's brief.
- **2026-12-14 05:14 UTC (session ed12c68f): the pm answered (649846273): desk #788 (amends D14, the person's), build on
  its default.** `scoring_digest` is a **format-owned** logical digest over the canonical materialized base terms (the
  fact signature's canonicalization), grammar `<algo><N>:<hex>`, this one `jdf1:`; `prs1:` admissible later. No just-prs
  import, no copy. **At piece B's QC:** change piece A's `PgsRow.scoring_digest` validator from `v<N>:` to the prefixed
  grammar (and its tests, the field description). Piece C draft updated on the overlay (`pm/surveys`
  `lead/rm542/pieceC-item-draft.md`, 93e4cb7); its registration sites still to fill (an Explore agent was mapping them
  when this session reset: re-run that search if its result is not here). Liaison filed the upstream note (649846215:
  just-prs item 11; huggingface-hub bites only if we floor >=2). **RM547 and RM548 sized into 0.12 (pm 5fcecfe3), mine
  to build:** RM547 gives `rsid_status`/`fetched_at` a parquet home that reverse writes back; RM548 docstring + callers
  unless a caller needs the split (my pick). Build both on a worktree off `cut/0.12`, `unattended`, after or beside
  piece B's QC.
- **2026-12-14 05:11 UTC (session ed12c68f, unattended): piece C's digest fork is with the pm, `wait:` (649845783).**
  just-prs never calls its logical `scoring_fingerprint()`; what it records under that name is the file-bytes digest.
  The four options I gave: import just-prs (not resolvable: it pins `huggingface-hub<2.0`, our lock has 2.6.0),
  reimplement with test vectors, ask upstream to publish the logical digest (**my default**, with the check as one
  three-outcome seam and `unverifiable` until upstream publishes), or an opaque pin. Liaison told the upstream symptom
  (649845845), the ask held for the pm. Two background watchers: the build log's `codex exit` line, and pid 1191968.
- **RM547, RM548 filed on main (71057bfd)**, RM546's Residuals point at them on `cut/0.12` (b9b5bbc6); pm sizes them.
- **Retro of 2026-12-13 done:** epic desk #786, question #787 (a D3 publish script, goes ahead after its term,
  2026-12-17; then `unattended` under Retro items), #489 moved under it.
- **First action of the next session:** arm a `run_in_background` until-loop on the build log's `codex exit` line
  (`until grep -q '^codex exit' LOG; do sleep 60; done`), plus one long fallback check; nothing else wakes the seat when
  Codex exits. When it exits: copy `codex-build.txt` out of `/tmp`, commit the raw diff on `build/rm542` and push
  **before** QC; QC fixes go on top. Briefs are also on the private overlay, `fogbank-isles/just-dna-compiler` branch
  `pm/surveys`, `lead/rm542/` (ff33457). Handoff `~/lead-handoff-2026-12-14a.md` holds the QC checklist.
- **Brief defect to fix at QC (QC item 8):** § 5h refuses a `score_references` model unless it has `identity` outcome
  rows, and § 5i has no carve-out either, but a model bound only on `pgs.csv` (no `meta.csv` row) may carry
  references (D10; round 1 item 7). Loosen both to "has outcome rows **or** is bound by a `pgs.csv` row", fix the tests.
- **At the cut:** `match_rate_floor_deprecated` IS written by an ordinary 0.12 compile of a module stating
  `match_rate_floor`, so INTEGRATION_0_12 and CLAUDE.md's row ("no 0.12 compile writes" the new codes) change at
  RM542's landing. No reference example states it (checked 05:10 UTC), so the "recompile moves nothing on the corpus"
  answer stands; tell the pm at landing.
- **2026-12-12 ~21:00 CET (session 81720a4a, unattended).** RM530 parked by the pm (a834b943): records match on
  `cut/0.12` (2c0a20c4: INTEGRATION § 4, the cut entry's known issues, RM_TOC) and main's RM_TOC (0bf2640f); main's
  ROADMAP_0_12 already says parked, so take main's at the cut merge. **Kit pin v0.1.369** (urgent for Claude seats;
  `classes/lead` unchanged since 367), `.claude/triage_conf.py` re-copied (075f1128, 17 passed). The pm's
  lead-queue watcher (649611594) is **not wired**: it reads `docs/LEAD_INBOX.md` (absent) and counts `**Owner** lead`
  (we name tiers), so it can never fire; kit #1207, wire it once that lands. **After the cut, the pm's RM69 records
  pass** (649556748, list at the end of RM69's entry): move it to ROADMAP_HISTORY, close its RM_TOC row, reword RM15's
  "closes outright" bullet and ROADMAP_1_0's "third class" paragraph; MODULE_LIFECYCLE § 6 links its anchor.
- **RM538 landed on main (triage, 450cc1f4) and is merged into `cut/0.12` (b0846fe3)**: it left § 4 and the cut
  entry's known issues. **At the upload:** `close --shipped` includes RM538; the AFTER sweep **must** re-run (schema
  source moved: `alleles.event_profile`, which no compile calls), and RM538 joins `RELEASE_RECORDS["0.12.0"]`'s
  evidence beside RM537.
- **2026-12-14 ~06:30 UTC (session e7bef3fc, unattended): RM542 piece A done on `build/rm542` (bc7acac0, pushed),
  RM546 landed on `cut/0.12` (f12d62a2, pushed).** Piece A: Codex build + lead QC (`model_terms.alts` authored, ref+alts
  together, effect allele one of them; meta round-trip pins widened). Schema suite green but the cut skeleton; compiler
  green but `test_authored_non_kind_tables` (the two new models are piece B's table kinds); D11 checked on the four
  meta examples: `content_signature` and findings equal to the cut's, only `meta.parquet` bytes move (six new empty
  columns: the cut's AFTER sweep and RELEASE_RECORDS meta.parquet axis owe it). **A lands with B** (worktree
  `.worktrees/rm542`, locked). **Next: piece B's brief** (compiler: load the two tables, parquets, reverse, the
  cross-row/cross-table rules of round 1 items 2-7 and 9, the just-prs survey's repair 2 (score_references refused
  for a model with X/Y/MT terms), the `match_rate_floor` deprecation warning, `test_authored_non_kind_tables`).
- **RM542's shape, as built (supersedes the ROADMAP entry where they differ):** D10 (pgs.csv `model` +
  `scoring_digest`, enricher materializes, authored rows override), D11 (`phenotype` a key part where stated, never
  shown empty), D12 amended by **D14** (below full coverage a matched-terms reference, analytic or empirical, labelled
  with basis and coverage; a bound model's manifest carries `catalog_identical` + a fact signature of its effective
  terms), **D15** (`weight_coverage_floor` on meta.csv and pgs.csv, the share of total |weight| matched;
  `pgs.csv.match_rate_floor` deprecated warn-only in 0.12, removed at 1.0: at landing add the 1.0-cleanup tracker line
  and INTEGRATION_0_12's line; the warning is piece B). **scoring_digest grammar, mine (told the pm 649831904):**
  `v<N>:<64 lowercase hex>`, just-prs's `scoring_fingerprint` with its version made visible; pieces C/D treat it as
  an opaque pin (reimplementing just-prs's normaliser would be a second implementation). The pm confirmed my four
  defaults (0e177a35): digest one token; score_references.ancestry the five superpopulations, no `multi`; a scored row
  states no direction/conclusion/negatives; `phenotype` keyed through cell_key. Pieces: **A** format ~6 h (building),
  **B** compiler 10-12 h, **C** enricher 8-10 h, **D** PRS drafter 4 h, **E** docs + IrisPlex example 4 h.
- **RM546 (D13) landed on `cut/0.12` (f12d62a2).** Full suite 9797 passed; one red, `test_eutils`' 429 retry
  count (order-dependent retry-floor leak, not RM546's; told triage 649840900). **To file next session (its
  Residuals line says so):** reverse drops `rsid_status`/`fetched_at` (replay needs the sidecar); `placed_at_merge_target`
  also matches a placed withdrawal. **At the cut:** RM546 in `--shipped`, DERIVATION/RELEASE_RECORDS, CLAUDE.md's
  INTEGRATION_0_12 row names `rsid_retracted_but_placed`; the AFTER sweep re-runs. Worktree `rm546` unlocked:
  `git -C /data/sources/just-dna-compiler worktree remove .worktrees/rm546 && git -C /data/sources/just-dna-compiler branch -d build/rm546`.
- **#705 done (91c58eeb):** `.claude/codex-build.sh accept WT [--known-red NODEID]...`; use it on every build, never
  beside a live build (`-n 4`). Codex-builds wrote probe logs under shared `/tmp` (rm546-*.log): a kit #1138-class habit.
- **RM543 (D5/D6/D9) built and merged into `cut/0.12` (590149c8, 2026-12-14).** The cut branch's three suites:
  9799 passed, the only red the cut's unfilled skeleton; ruff, format and the key type gate green. **At the cut:**
  `--shipped` includes RM543; the AFTER sweep re-runs (schema, compiler and enricher keying moved); RM543 joins the
  `RELEASE_RECORDS["0.12.0"]` evidence; its INTEGRATION lines are written (§ 1 breaks, the recompile paragraph).
  Residual RM545 (proposed, the pm's). Worktree `.worktrees/rm543` unlocked; branch `build/rm543` merged.
- **RM542 joined 0.12 (D4, pm fac76017, 2026-12-14): the cut now also waits on RM542** (a multi-SNP prediction model
  table, IrisPlex, S198): its shape (the pm decides it with the person, written under the ROADMAP entry), then the
  lead's build on a worktree off `cut/0.12`, then a review round over it, then the ClinVar upload steps below. Done:
  RM_TOC row (2b0ae33e), main merged into the cut (1c61ee34), INTEGRATION scope line + "Still to write" (bf166bbb).
  At the cut: RM542 in `--shipped`, its INTEGRATION sections, the cut entry, and the release record re-measured.
- **D3 (2026-12-13, 097d92f9): this seat publishes patches and tac (odd) minors of the three packages itself**,
  token from `~/.pypirc` (checked: one `pypi-` token, 179 chars, never printed). 0.12.0 is a tic minor: still the
  person's to publish; the first under D3 is a 0.12.x patch or 0.13.0.
- **RM540 (ClinGen dosage rows per export date)** landed on main (triage 9f26ca38) and is merged into `cut/0.12`
  (34ccd637; its CHANGELOG entry sits under the cut entry). **At the upload:** `--shipped` includes RM540, and it joins
  the `RELEASE_RECORDS["0.12.0"]` evidence beside RM537/RM538. It changes no derivation record (it stops duplicate
  rows; a re-run never shortens a table). That merge commit's trailers sit above a stray `# Conflicts:` block.
- **Kit pin v0.1.372** (2026-12-13 ~06:00 UTC, settings.local only; vendored triage_conf unchanged since 0.1.369). Kit #1207: gap 1
  fixed in v0.1.370, gap 2 (Owner names tiers, so the lead's count is 0) is the kit's L472: wire
  `plan-watch.py --watch-lead-queue` once L472 lands.
- **2026-12-12 ~12:45 UTC (session 81720a4a, unattended): desk #694 answered (D2, pm fed2cd4c).** RM539 filed on
  main (fbd709ce: the compiler warns on a variant no study row names; a minor, 0.13). Its known-issue line is on
  `cut/0.12` (17834042: INTEGRATION § 4 + the cut entry's list). RM539 stays open: **not** in `close --shipped`. pm
  answered (649554411): holding the cut for it is not free; 0.13 agreed. Kit v0.1.368 announced (beads S1); pin left
  at v0.1.367 then (moved to v0.1.369 the same evening). Hub still `clinvar_2026-11-29` at 07:30 UTC.
- **2026-12-12 08:00 UTC (session 586b87cc): the advisor's corrections to the cut entry, 15a6f021 on `cut/0.12`.**
  RM534 (a patch from main) added to `DERIVATION_RECORDS["0.12.0"]`'s sources.csv correction; the release record's
  evidence names RM532-RM535, RM537; INTEGRATION § 1 + § 4 and the cut entry match (§ 4 adds RM531, RM533's rows half,
  RM536, RM538). No format model gains a field (all of schema/src checked); carry reasons are enricher re-derive words
  only. Triage + liaison told the 0.11.1 patches ship in 0.12.0 (649519731). **Open Targets reds = 6 of 428 cache
  files differ from the hub's LFS sha256** (disk), liaison asked to re-pull (649519897), **repaired** (649615689: all 428 equal the hub; `-k opentargets` 151 passed, rechecked 2026-12-13): the Gates line expects a full green suite, no Open Targets reds.
  **`close`: leave RM533 off `--shipped`** (close moves whole sections; its rows half stays open for 0.13). A background
  re-read of § 4's 0.11 carry-overs: done, 0e65a703 (all still present; O1 widened RM509, also recorded in RM509's
  entry on main, 79a9976e). RM538 sized a patch on main (pm 4bf72aff), triage's to build; if it lands before the
  cut, merge main → 0.12 → cut/0.12, drop it from § 4's "filed since" list and the cut entry, add it to `--shipped`.
- **2026-12-12 07:40 UTC (session 586b87cc, unattended): cut entry half-filled on `cut/0.12` (584c43de, pushed).**
  Old-reader breaks, both records, reviews, known issues and floors are written; the seven "for 0.11.1" patch
  headings now say "for 0.12"; 15ed5d1b folded into K1's entry. Also fixed a `ruff format` failure in
  release_records.py (CI would have refused the cut). **Four markers stay**: the lead paragraph + date, the commit
  the sweep was last green at (027e215a unless more lands), Residuals (written by `close`), Gates at the cut. Strict
  docs green; schema 1371 passed, only `test_cut_release`'s skeleton red. #698 pre-flight clean at 07:30 UTC:
  dry run 27 files, full decode 4,613,787 records + 4,213,448 citations = release.json, VCF and var_citations
  sha256 match; hub still `clinvar_2026-11-29`; no desk Update needed. ROADMAP.md:3183's "rides 0.11.1" is left
  for `close` (ROADMAP is pm/triage's on main).
- **2026-12-12 06:30 UTC (session a6b9a669, unattended): main's patches merged into the cut.** `main` → `0.12`
  (a049e479, CHANGELOG kept both, schema+hints 1488 passed) → `cut/0.12` (27490056, clean), both pushed. Sweep AFTER
  re-run on 27490056 (the earlier AFTER kept as `after-e1611855/`): 0/22 moved on every axis, record covers it; only
  `compiled_at` differs from the earlier AFTER. Full enricher+compiler suite: 8161 passed, only the 3 Open Targets corrupt-cache reds; log `data/interim/suite-cut-27490056.log`
  in the cut worktree. Hub still `clinvar_2026-11-29` (release.json built 2026-12-01) at 06:28 UTC; `~/moves/698.txt`
  absent. **RM537 merged too** (triage f2f3404c): `0.12` ac889428, `cut/0.12` 027e215a, pushed; sweep AFTER re-run, 0/22; schema tests green but the expected `test_cut_release` skeleton red; event_profile has no compiler/enricher caller, so no full suite. At the upload, the "main first" step below is done unless more patches land (RM538 if the pm sizes it a patch); add RM537 to the `close --shipped` list.
- **2026-12-12 06:17 UTC (session e1b7c22f, unattended): 0.12.0 cut prep done to the hub, on `cut/0.12`.**
  (Older entries below are stamped in CET by hand and some read later than this one; this is the newest.)
  - `main` merged into `0.12` (260a8614: S191's text fixes, RM531-RM533 filing; CHANGELOG kept both; schema 1369).
  - Branch `cut/0.12`, worktree `.worktrees/012-cut` (locked), pushed at e1611855: 48fd9b6d (versions 0.12.0, floors,
    lock; `RELEASE_RECORDS["0.12.0"]` all axes False, measured 22/22 vs the published 0.11.0 wheels, polars 2.2.0, Py
    3.14.8, lock's third-party versions = v0.11.0's; `DERIVATION_RECORDS["0.12.0"]`: resolution.csv RM504/RM515/RM525,
    sources.csv RM515, clinical_assertions + clin_sig_concordance + clin_sig_authority_calls RM518; `(12, 0)` in
    `_RELEASES`; INTEGRATION § 1 answers both release questions). 067a0c03 (archive-note 0.11, live-note pointers,
    CONSUMING § 8 re-derive example run, COMPILING compiler_version, RM504 "0.11.1" → 0.12, test_first_seen `_UNCUT`
    0.12.0). Sweep tree `.worktrees/012-cut/data/interim/sweep-0.12.0/`, its driver `sweep-compile.sh before|after` beside it
    (BEFORE = `uvx --python 3.14.8 --from just-dna-compiler==0.11.0 --with polars==2.2.0`, AFTER = `uv run`; then
    `uv run just-dna-compiler sweep before after --release 0.12.0`). Full enricher+compiler suites on cut/0.12:
    log `data/interim/suite-cut-e1611855.log` in that worktree: **8148 passed, only the 3 Open Targets reds**.
  - **On main since (patches, ride the cut merge):** RM532, RM533 warning half, RM534, RM535 (c961ad60). RM535 touches
    `compiler.load`, so **re-run the sweep's AFTER side** after merging main → 0.12 → cut/0.12. RM537 (a patch, triage)
    may land too. Filed RM536 (0.13) and RM537 (f1a6267f) from the pm's RM533 probe.
  - RM520 gets no derivation entry: drafting writes an authored table (studies.csv); the earlier note was wrong.
  - K1's residual wording fixed on `0.12` (15ed5d1b, merged into cut/0.12).
  - **pm (649509810): scope closed; RM532 and RM533's patch half ride only if they land on main before the cut merge;
    nothing waits on them.** pm told of the prep (649511669).
  - `cut/0.12` is red on purpose only in `test_cut_release` (the CHANGELOG cut skeleton's fill markers). It merges into
    `0.12` at the cut, once filled.
  - **Next, at the upload (desk #698, `~/moves/698.txt` absent at 07:45 CET):** hub LFS sha256 vs the local files,
    `cache pull --only clinvar`, COMPILING's HBB block (460 rows), ENRICHING's hub label, INTEGRATION §§ 2-3 ClinVar label
    (and drop its "Still to write" subsection). Then on cut/0.12: merge `0.12` (and main first if patches landed;
    re-run the sweep AFTER only if compiler/schema src moved), fill the CHANGELOG cut entry (`cut-release.py check`),
    `close 0.12.0 --shipped RM489,RM495,RM514,RM515,RM516,RM517,RM519,RM504,RM518,RM520,RM525,RM526,RM532,RM533(warning
    half only: its rows stay open),RM534,RM535` (+ RM537 if landed; check how `close` handles a half-shipped item; RM526 includes K2). The cut entry says the CHANGELOG entries headed "for 0.11.1" (RM518,
    RM520, RM525, RM526 both halves) ship in 0.12.0, 0.11.1 never published; ROADMAP.md:3183's "rides 0.11.1" too.
    Fold 15ed5d1b (rsid_currency_disagrees' reworded offline sentence) into K1's CHANGELOG entry. INTEGRATION status line + nav "(draft)" dropped, merge cut/0.12 → 0.12 → main, release
    RM527's reservation, dists built and checked, `JUST_DNA_NETWORK_TESTS=1 ... test_prerelease_gates.py`, CI at the cut
    commit, hand to the person to publish.
- **2026-12-12 ~10:00 CET (session 2013442d, unattended): round 2 is fully executed; the cut waits on desk #698 only.**
  - **K1 landed on `0.12`** (658c3530, INTEGRATION 4d2e5514, pushed): a recorded `live` answer for an id the lane lists
    unsupported is carried by any lap that cannot ask dbSNP (outage → `unreachable`; offline/verify-off → new carry
    reason `resupport_undecided`); a live confirmation replaces coordinate and status together; lookup's
    `rsid_status` equals check_rsids' on merged+live. Codex build, lead QC, suite green but the 3 Open Targets reds,
    Grok read PASS (#649's first full run; Taken posted). Codex's residual, unfiled: identifiers.py ~590's warning says
    "An offline run has only the historical answer", which omits enrichment's recorded-answer case (wording; 0.13 or
    at the cut).
  - **K2 landed on `main`** (8fc8d69a) and merged into `0.12` (d9bff303). RM528-RM530 filed (66887091); OP4's line in
    RM524; INTEGRATION_0_12 § 4 lists all four and OP4's "carried" wording is fixed. pm told (649499927, 649502881).
  - Desk #711 got an Update (K2's facts; question unchanged). Kit #1169 filed (item-next --release from a worktree).
  - Kit pin moved v0.1.366 → v0.1.367 (~10:20 CET); vendored triage tools match it (the handoff's v0.1.366 is stale).
  - Unlocked for the person: `012-k1`, `main-k2` (remove lines printed by land-build.sh / in the report).
  - **Next:** the cut, once desk #698's ClinVar upload is on the hub (`~/moves/698.txt` absent at 10:00 CET). Cut
    steps that need no hub can go first (as 0.11 did): versions, floors, lock, RELEASE_RECORDS/DERIVATION_RECORDS
    0.12.0 (RM518, RM520 corrections), the sweep against the published 0.11.0 wheels, `.claude/cut-release.py`, the
    INTEGRATION recompile/re-derive answers. Then at the upload: hub LFS sha256, `cache pull --only clinvar`, COMPILING's
    HBB block, ENRICHING's hub label, the ClinVar label in INTEGRATION §§ 2-3.
- **2026-12-12 ~06:30 CET (session 40f8288c, unattended):** INTEGRATION_0_12 § 2–§ 4 drafted on `0.12` (e0a4ce63,
  pushed): upgrade order, per-consumer lists, known issues (round 1's RM521–RM524, RM527 + 0.11's carried). Left for the
  cut: the recompile/re-derive answers (RELEASE_RECORDS/DERIVATION_RECORDS 0.12.0), the ClinVar hub label (#698), round
  2's non-blockers. Found: no compiler path emits either new warning code (the old-reader break is the vocabulary's);
  said in § 2. Same commit fixed RM527's status token ("0.13, a minor" hid it from the triage counter, schema tests red
  on 0.12 since 1e2fd922); pm told (649495694). #649: `grok-read.sh` prepare half run on `012-o1` (RM515, base
  2f78dcfe^): clean, nothing in the worktree moved; no model called, so the first real run is still the next build.
  Still waiting on round 2's placement (~09:00 CET).
- **2026-12-12 ~04:50 CET (session 1b65d4b1, unattended):** INTEGRATION_0_12 § 1 now holds every scoped item (0b2adf22 on `0.12`, pushed; strict docs and the old-reader test green); at the cut only the upgrade order, the per-consumer lists and the known issues remain. `land-build.sh` now carries MSGFILE onto the landing merge when the build commits nothing (0e1827dc on main, pushed; ours, so fixed rather than filed). Waiting on round 2's placement (~09:00 CET); #698 log still absent.
- **2026-12-12 ~05:10 CET (session 1f80f3a5, unattended): round 2 running.** The pm started round 2 on `0.12` at
  a84bd3ab (649486333), placement expected **~09:00 CET**; then execute what it places, then the cut. RM527 sized by the
  pm: **0.13, a minor**; its Status line on 0.12 is 1e2fd922 (pushed); the pm adds it to ROADMAP_0_12's 0.13 rows on
  main. Kit pin v0.1.366 (triage tools match, 17 passed). Desk #698 (the person's ClinVar upload, `~/moves/run-698.sh`)
  still not run and still holds the cut; #705/#706 go ahead 2026-12-14 unless refused; #709, #711 the person's.
  Daily line posted 2026-12-12 (649485971). Handoff `~/lead-handoff-2026-12-12a.md`.
- **O1 landed 2026-12-11 ~07:10 CET (session 1f80f3a5, unattended): every round-1 blocker is on `0.12`** (a84bd3ab,
  pushed). QC on top of Codex's build: residuals closed (f09db369: `dbsnp` link in the authority registry with its
  release withheld, SCHEMAS count 93, three descriptions); 367f6b58 keeps a recorded withdrawal nothing decides (carry
  reason `withdrawal_undecided`) and keeps Ensembl's placement when a live dbSNP record places nothing on the primary
  assembly; COMPILER.md's catalogue and carried table name `rsid_currency_disagrees`. Suites: schema 1369, enricher+
  compiler 8100, the 3 Open Targets reds only; strict docs green. The #709 switch flipped reddens only the
  Ensembl-places cells. pm told (649132939: two new surfaces, `source=dbsnp`, lookup no longer raising on an outage).
  Worktree `012-o1` unlocked: `git -C /data/sources/just-dna-compiler worktree remove .worktrees/012-o1`.
  **Next: the pm starts round 2 (the last) on a84bd3ab; then the cut** (INTEGRATION_0_12 still lacks RM489, RM514,
  RM516, RM519, part of RM515; release RM527's reservation at the 0.12 merge into main).
- **Reset 2026-12-11 ~10:50 CET** (d3c9c187 → next): handoff `~/lead-handoff-2026-12-11d.md`. **RM525, RM526 landed on
  main and merged into 0.12; C1 landed into 0.12 (712b30e1); 0.12 pushed at 0eba11c0.** RM526: the NCBI key was printed
  by EutilsSettings' repr and eutils error text; O1's Codex build sent it to OpenAI; **desk #711** asks the person about
  replacing it (default keep). RM527 filed (C1's no-claim record, the pm sizes; its reservation row on main to release
  at the 0.12 merge). **Next: O1's QC and landing** (branch `build/012-o1` 2f78dcfe; merge 0.12 in first; close its
  Residuals: SCHEMAS warning-code count, `dbsnp` authority link, three wordings; new code `rsid_currency_disagrees` into
  INTEGRATION's old-reader list), then tell the pm, round 2 is theirs. Codex builds now run keyless (71cb3379).
  **At the cut:** INTEGRATION_0_12 lacks RM489, RM514, RM516, RM519, part of RM515.
- **Reset 2026-12-11 ~06:40 CET** (d892a4c7 → next): handoff `~/lead-handoff-2026-12-11c.md`. **The pm placed round 1
  (649120883): O1 blocks (eutils-down rederive keeps a withdrawn; one lane-verdict function on desk #709's default, dbSNP
  wins in both modes), C1 all arms before the cut, both built on branches off `0.12`; S2 = RM525 a patch on main; S3,
  O3, O4 = RM521-RM523 for 0.13; O5 = RM524 parked (filed f210d894). Round 2 (the last) runs on the merged candidate once
  O1, C1 and RM525 land (the pm's correction 649120931). Next: the three Codex builds, grok-read.sh's first real run on one (desk #649).**
- **0.12 review round 1 done (2026-12-11 ~06:00 CET, session d892a4c7, unattended):** `main` merged into `0.12` first
  (f809ff6f: RM518 was not in the branch; CHANGELOG kept both), pushed; schema 1369, enricher+compiler 8042 passed, the
  3 Open Targets cache reds only. Round 1 (four-leaf on f809ff6f): record `/home/mau/reviews/012-r1/CLASSES.md`,
  brief `~/reviews/012-r1-brief.md`. 2 of 4 answered (Opus, Sol). No blocker by the three clauses; by #652's fourth
  test I read **O1** (dbsnp_history asked under three predicates; eutils outage + `--rederive` erases a withdrawn) and
  **C1** (never-asked = found-nothing; an all-unasked clin_sig check overwrites a record) as blockers; S2, S3, O3, O4,
  O5 not. Sent to the pm `wait:` (649120467). **Next: the pm places them; blockers built on a branch off `0.12`
  (Codex, grok-read.sh's first real run, desk #649), then round 2, the last.**
  Kit filed: #1137 (Cursor legs refused their first shell command, no review), #1138 (Codex leg ran another
  project's venv, probes in shared /tmp).
- **Reset 2026-12-11 ~05:00 CET** (d9c43741 → next): handoff `~/lead-handoff-2026-12-11b.md`. The 2026-12-10 retro is
  done (desk #704); #649's script committed (1322e8c0, Taken; first real run on the next build). Kit pin v0.1.364.
  **Next: 0.12 review round 1, now**: the preview closed early, both askers found nothing (liaison 649098360), so the
  pm's placement (649078862) starts round 1 without waiting for the box. Its brief carries #652's fourth blocker test.
- **2026-12-10 ~23:45 CET (session 7c70edd2, unattended), the pm's 200d1357:**
  1. **ClinVar lane rebuilt as `clinvar_2026-12-08`** for the hub, before the 0.12 cut (the cut holds for it).
     A new label on purpose: a pulled cache follows the hub only when `dataset` differs (RM420). Inputs NCBI weekly
     20261208 VCF + var_citations.txt (12-08) + weekly XML `ClinVarVCVRelease_2026-1208`; output
     `~/clinvar-rebuild-20261208/clinvar` (root disk: /data rots files and is reformatted 12-11; move it back after).
     **Built and verified 2026-12-11 00:30 CET**: VCF + XML md5 = NCBI's; var_citations hashed equal twice; full decode
     4,613,787 records, 4,213,448 links, roles only 2,981,220 / partly 62,381 / never 1,168,754 / unanswered 1,093;
     the published 0.11.0 wheels read it (scratchpad `oldreader/`). Dry run: 27 files. pm sign-off asked (649065848).
     pm signed off (649065978; INTEGRATION_0_12 line b733e100). **Upload is the person's move, desk #698**
     (`~/moves/run-698.sh`, log `~/moves/698.txt`); hub still `clinvar_2026-11-29` at 2026-12-11 ~02:40 CET. **Then:** hub LFS
     sha256 against the tree, `cache pull --only clinvar` (after the reformat), and the 0.12 cut. pm asked to place
     steps 5-6 (649078681); **placed (649078862): preview yes**, askers just-module-creator and the registry through
     the liaison (asked 649079103), **24 h box** from the liaison's ask; findings to the pm as classes; review round 1
     after the preview's builds or the box; round 2 only on a round-1 blocker. Docs pass running (agent, worktree
     `012-docs`) **merged into 0.12 (0142d932)**; schema tests 1369 passed. **At the ClinVar upload:** COMPILING's HBB
     block (460 rows), ENRICHING's hub-label sentence, the remote-read release and revision. **At the cut:** compiler_version
     in COMPILING's manifest block, CONSUMING §8's unchanged-digest claim re-checked, index.md's 'Coming from' line,
     `archive-note 0.11`, DERIVATION_RECORDS 0.12.0 (RM518, RM520 corrections). HFE re-derive now writes
     `clinvar+clinvar_gkm` (lane present), recorded in ENRICHING. Gate: the one new warning code `rsid_served_without_placement` is in
     INTEGRATION_0_12. Kit pin v0.1.364.
  2. **RM520 landed** (fd4c99cf; main into 0.12 d009745b). Was: (patch on main, mine; triage builds RM518, agreed 649054369): worktree `main-rm520` (locked), brief
     in its `data/interim/brief.md`, Codex build running (out: scratchpad `rm520-build`). Then QC, full enricher
     suite niced, land on main, merge main into 0.12.
  3. `.worktrees/011` unlocked (0.11 released and merged).
  4. **RM519** (pm f85262d8, joined 0.12): built and merged by the lead (ca38705e, pushed); producers walk 47 passed,
     test_dbsnp_history 61 passed; Built paragraph 1f15e507, TOC rows 69e86029. Full 0.12 suite: 9398 passed, the 3
     Open Targets corrupt-cache reds only. RM518 (triage, 3243c03a, main): the cut adds its DERIVATION_RECORDS
     `_correction("clinical_assertions.csv", "RM518")`, and RM520's draft correction likewise.
  5. Kit pin moved to v0.1.361; vendored triage tools match. Usage limit hit 2026-12-10 ~00:00 CET: the RM520
     Codex agent and the ClinVar citations build may still be running; read their outputs first on return.

- **0.12 build (2026-12-10, sessions 0e76c295, 59951a67, 0f7d4606, 27c4b388; unattended).** Scope RM489, RM495,
  RM514-RM517 (the pm, 648983874, 648985382, 648986186). Landing target `.worktrees/012` (branch `0.12`, locked).
  **Every scoped item is built and pushed:** RM514 (361c6548), RM489 (04ec978e), RM516 (a1349a6b), RM515 (67c98c4a),
  RM495 step 2 (0195e1d9, measured eea6b259), **RM495 step 3 + RM517 (merge 5046b625)**, on desk #694's default (a)
  while it is open. Step 3's QC (the lead's fixes in baa694ce): no no-study finding when the citations table is absent;
  two alleles at one position named apart; full suite only the 3 Open Targets reds; a real SHOX draft on the 2026-11-29
  roles table drafts no row on 25741868/26467025. INTEGRATION_0_12 holds RM515's break, RM495 steps 2 and 3, RM517's
  declared correction (c8fdadc9); its per-consumer lists, upgrade order and known issues wait for the cut. RM520 filed
  on main (d7c867db, the study dedup key drops ref; the pm sizes). RM519 filed on main (dbsnp_history licence row).
  pm told (649050864), with the open question of when the ClinVar lane is rebuilt with the VCV XML and published (the
  hub snapshot has no role column; drafts from it keep 0.11's rows). Fixture for drafts: 113069a0 (four VCF records of
  the slice). Worktrees `012-rm495`, `012-rm495s3` done and unlocked. Kit pin v0.1.360.
  After the landing (advisor's QC): ENRICHER's RM494 reasoning restored (8b58945f); `under_panel_significance`
  made Kleene on an unreadable entry (187b021d); real SHOX dry run = lap 1 = lap 2 (260 = 113 + 147, lap 2 adds 0);
  main's `test_triage_tools` was red since RM519's filing, fixed (25385e2a: a filed item's status needs the
  `**a patch, …**` token; run schema/tests after filing).
  **Next:** whatever the pm adds to 0.12 or the cut prep (`.claude/cut-release.py`); if desk #694 is answered (b), the
  step-3 build is reworked. The 2026-12-01 rebuild's `var_citations.txt` no longer matches its recorded sha256 (disk);
  liaison told (649028904).
- **0.11.0 released 2026-12-10** (PyPI 14:49 UTC, the person; the six files match the dists built at 16c0734f byte
  for byte). Tag `v0.11.0` on 16c0734f, pushed; GitHub release up (notes in the session scratchpad,
  `release_notes_0_11_0.md`); CLAUDE.md's doc map says no minor branch is open (7273f976). README already named 0.11.0
  at the cut. pm told (648921600); 0.12's scope is the pm's. **Still stale:** LEAD.md and PM.md name
  `docs/ROADMAP_0_11.md` as the open minor's file; LEAD.md's fix goes through `change-priming` (unattended), PM.md is
  the pm's (told).
- **Leak words: done 2026-12-10 16:50 CET.** `.leak_words` written (git-excluded, local only: **refill it after
  Friday's move** if the clone is re-made). Its readers are claim.sh (refuses), chatleak (counts) and land.sh (refuses
  outgoing commits), so it leaves out the hostname (already in seat notes, and a month) and the chat server's
  message-id form; zero tracked hits. `_D1` claimed on origin; pm told (648916382). The next decision claims D2.
- **Filed for the kit 2026-12-10:** [#1082](https://github.com/winternewt/agent-seat-blueprints/issues/1082) (`commit --only` drops a staged chmod +x on `core.fileMode false`; until fixed: plain `git commit` after checking the staged list) and [#1083](https://github.com/winternewt/agent-seat-blueprints/issues/1083) (move-to-tag's message for a vanished pin file).
- **Desk #627 done** (22a2d694, mode and worktree note in the commit after it; also replayed at 3b65ab7a^, the
  enricher-only 0.8.7 prep): `.claude/cut-release.py prep|archive-note|close|notes|check`. Use it at the 0.12 cut.
  Replays at 33da8d8d^, be5e2ea4^, 9d1f68dc^, 3409cb84^ matched the hand edits; worktrees `replay-010`, `replay-011`
  unlocked: `git -C /data/sources/just-dna-compiler worktree remove --force .worktrees/replay-010 && git -C
  /data/sources/just-dna-compiler worktree remove --force .worktrees/replay-011` (each holds an untracked `.venv` and a
  copy of the script). #627, #628, #647 marked Taken on the desk.
- **0.11, 2026-12-08 08:05 CET (session 86eef81d, unattended): every cut step that needs no hub is done; head e012ae22
  (pushed), CI 48007588658 dispatched there (the run at 3409cb84 was green).** Versions 0.11.0, floors, lock;
  RELEASE_RECORDS and DERIVATION_RECORDS["0.11.0"] measured (9d1f68dc, evidence 983faa46; RM508 added to the
  resolution.csv and sources.csv corrections). Sweep trees in `.worktrees/011/data/interim/sweep-0.11.0/` (BEFORE =
  published 0.10.0 wheels, polars 2.2.0 / Python 3.14.8): **re-run `sweep` against a fresh AFTER at the cut commit**
  (RM508 is enricher-only, so not re-run at its merge). INTEGRATION_0_11 § 4 names RM506, RM507, RM509, RM510.
  - **RM508 merged** (78bfa2ee, merge e012ae22): Codex's build plus the lead's fix keying the old-header refusal on
    the failed lane (`_REPAIR_UNREADABLE`). RM505's pair guard left Ensembl-only: a ClinVar-only run never asks
    ClinVar for a pair (probed: it records `authored`). Enricher+compiler suites 7893 passed, the 5 known reds only.
    Strict docs build green at e012ae22. pm told (648037378). Worktree `011-rm508` unlocked.
  - **Guides re-run on 0.11 HEAD: done** (08bf3b7d).
  - **Sweep re-run at e012ae22 (2026-12-08 08:15 CET): green**, `--release 0.11.0` exit 0, the same axes as before
    (content_signature 0/22, parquet bytes and schema 20/22); tree `after-e012ae22`, `gate-e012ae22.txt`. Re-run
    only if code lands on 0.11 before the cut. **CI 48007588658 at e012ae22: green** (docs, ruff, pytest 3.13 and 3.14).
  - **After the upload:** `cache pull --only dbsnp_history`, compare the hub's LFS sha256 with the two below, `cache
    status`, ENRICHING's dbsnp_history section (run every command), close ROADMAP_0_11 (items to ROADMAP_HISTORY,
    RM508 included; TOC rows shipped, ROADMAP_0_12 opened with RM506, RM507, RM509, RM510), INTEGRATION_0_11's status
    line and the nav's "(draft)", CHANGELOG cut heading, the sweep re-run, merge into main, dists,
    `JUST_DNA_NETWORK_TESTS=1 uv run pytest enricher/tests/test_prerelease_gates.py`, CI at the cut commit.
    Publishing is the person's.
  - `scratchpad/v010` (a detached v0.10.0 worktree on tmpfs, made for the vocabulary diff) is registered:
    `git -C /data/sources/just-dna-compiler worktree remove /tmp/claude-1000/s/881902187527/scratchpad/v010`.
- **Snapshot verified 2026-12-08 04:30 CET** (after the liaison's disk warning 647991884): buffered = O_DIRECT, full decode,
  and a rebuild from the archives byte-identical. sha256 merged.parquet `6c2d063bb90e356464ab09b35e6332a2981aa91fdf27a43f9908cd5706016763`,
  unsupported.parquet `3f4c8a91817ecdf859e8d50b9bef5094a258872bcf27e381fa277e844ae823d4`: after the upload, compare the hub's LFS
  sha256 with these before calling the lane green. pm told of the trial/build subset counts (647995971, info).
- **Friday 2026-12-11: /data is reformatted** (sysadmin 648137215, the person's word): `/data/just-dna-cache` is
  deleted and re-pulled after; the clones in /data/sources move to the new SSD the same day, **push first**. Before
  then: the 0.11 cut committed and pushed, `build/011-rm502p4` pushed or merged, nothing of the lead's only local.
  The liaison re-pulls every lane and hashes it against the hub; the 5 corrupt-cache reds stay red until then.
- **docs/DECISIONS.md** made on main (5b394528, pm's request 648877516); the pm fills it, first #645's answer.
- **Kit pin v0.1.355** since 2026-12-10 13:45 CET; vendored triage tools match it. `.claude/settings.local.json`
  had vanished (with `docs/RM_TOC.md`, both atomic-rename targets; the disk): rewritten by hand at v0.1.346, then
  moved. Sysadmin told (648877301). To file for the kit at idle: move-to-tag says "nothing pins the kit here" for a
  pin file that vanished, rather than naming the missing file.
- **Desk defaults now decisions (2026-12-10):** #628 applied (9283ed06, the brief preamble). #627, the cut-release
  script, is `unattended`, after the 0.11 cut.
- **Docs build in a fresh worktree:** `uv run --group docs` failed to install mkdocs-material on NTFS (os error 22,
  hardlink and copy both) and left a half-installed package; `uv sync --all-packages --group dev --group docs`
  repaired it. Desk #651 (install the docs group at prepare) would avoid it.
- **Known red on this box:** `test_resolver_integration` ×2: 5 of the 25 Ensembl parquets
  (chr1, 3, 8, 10, 20) differ from the hub at the same size (disk corruption, `#agent-chat>disk flush`). Re-pull once
  the sysadmin judges the disk. git fsck of this clone clean.
- **RM502** done on main (pushed), part 4 on desk #645. Triage's `build/rm502` copy is theirs.
- **Lane rebuilds the liaison flagged (647947112, 8862f297):** mitomap's dump moved (2026-12-06; hub holds
  mitomap_2026-11-24+2026-11-03); Open Targets 26.12 staged on FTP, API still 26.09. Unplanned yet: after the cut.
- **Lessons:** run schema/tests per build; the sandbox suite is noise; strict docs alone, never beside a suite; `git
  grep`, never `grep -r`; merge the target into a build branch first when a sibling landed (desk #642); Codex leaves
  lists uncapped and narrows registries (desk #643), and misses the public-name docs walk (r1b).
- **Worktrees unlocked for the person:** 011-rm476, 459, 474, 477, 481, 472, 478, 479, 486, 482, 480, 473, 475, 496,
  rm469-fill, 011-r1a, 011-r1b, 011-r1c, main-rm502, 011-rm501, 011-r2, 011-rm505, 011-rm508; each `git -C /data/sources/just-dna-compiler worktree remove .worktrees/NAME
  && git -C /data/sources/just-dna-compiler branch -d build/NAME` (rm469-fill's branch is `build/011-rm469`).
- **RM503 built (b2bc5513, main, uncut; rides the 0.11 cut):** `no_ambient_caches` autouse, opt-out
  `@pytest.mark.ambient_caches(reason=...)`. pm told (647877504). Also 20b360f4: a ClinVar draft test red on any machine
  with `data/interim/clinvar` since RM494.
- **Retro** of 2026-12-07 filed as desk [#648](https://github.com/fogbank-isles/desk/issues/648) (#649-#652 new, term 3 days);
  #627, #628, #629, #489 (epic #626) and #642, #643 (epic #641) still open on their own epics. Mark at 2026-12-07.
  Use `$BLUEPRINTS_KIT`, never a versioned kit path.
- **RM459's residual** told to just-dna-registry/liaison (647806551; their lead holds it): registry 0.35 says
  `by gene_key` but lowercases where `gene_key` casefolds (non-ASCII symbols only).
- **First patch, on main:** DERIVATION_RECORDS' 0.10.0 comment now names RM487, RM488, RM490-RM494, RM499
  (23dccfcf); none moves a derived table (RM499 moves the build pin; a pull reads the hub's snapshot). The
  published 0.10.0 release record is left as tagged: no record was ever edited after its tag, and its claims hold.
- **clinvar_gkm**: the person uploaded clinvar_gkm_2026-11-29 (v1/1.3) to the hub on 2026-12-07 (desk #625, done);
  pulled here the same day (`cache status`: present, 17.3 MB). INTEGRATION_0_10 § 1.7 reworded to the pull;
  just-dna-registry/liaison told (S178).
- AlphaGenome (liaison 647537089): prose fixed on main (98ae03ac); the motif-table lever is with the pm.
- **0.10.0 released 2026-12-06** (tag `v0.10.0` on 7221b38f, GitHub release up, `0.10` merged into main).
- Desk 2026-12-07: #528 updated (both halves on the hub) and Taken; #488, #490, #495 Taken.
- `.worktrees/` holds about 75 folders that `git worktree list` does not know (their `.git/worktrees`
  records are gone): only `011` and `rm469-fill` are registered. Not removed: the person's.
- Leftover local branches `build/RM341` and `build/RM343`: cherry-picked onto `main`, so `-d` refuses them;
  `-D` is the person's.

## Open decisions

None open.

Week-on reflections filed for the kit 2026-12-11 (#624, #607, #825, #829 comments; #1129).

## Plan

- **0.8.0 released, 2026-11-05.** Published on PyPI by the person; tag `v0.8.0` on e97339a3; GitHub release
  up; docs refreshed (INTEGRATION_0_7 archived) and merged. RELEASE_CYCLE step 10 now makes tag, GitHub
  release and docs refresh the lead's after every publish (auto-mode rule 13 covers the release, kit #283).
- **0.8.1 released, 2026-11-07** (enricher only: RM397, RM398, RM400, RM401, RM403, RM407). Tag `v0.8.1`
  on 6330f908, pushed. The GitHub release is not up (notes were in a session scratchpad,
  `release_notes_0_8_1.md`); auto-mode rule 13 is pasted now (2026-11-08), so the lead can create it.
- **0.8.2 released, 2026-11-08** (all three packages; RM408, RM410, RM411, RM413-RM417). On PyPI (the
  maintainer); tag `v0.8.2` on b98f7e9c, pushed. gnomAD constraint 4.1.2 published to
  `just-dna-seq/gnomad_constraint` (rebuilt with 0.8.2 from `data/input/gnomad/`, parquet byte-identical to the
  pre-bump build; the hub answers `gnomad_v4.1.2_constraint`). GitHub release up (the maintainer granted
  that one command; rule 13 was pasted afterwards, `automode.py --check` clean on 2026-11-08). Docs refresh merged (9c37d7db). Liaison's ledger updated
  (fe38e101). `CLAUDE.md`'s `@constraint-two-releases` headline changed on the maintainer's yes (59491cbf).
  RELEASE_CYCLE step 10 complete.
- **0.8.3 released, 2026-11-10** (all three packages; RM418, RM420, RM409, RM421, RM422, RM423). On PyPI (the
  maintainer); tag `v0.8.3` on 725eb2bb, pushed; GitHub release up; README and the CLAUDE.md doc map name 0.8.3
  (67a514b8). RELEASE_CYCLE step 10 complete. RM424 parked (a minor). The 0.8.3 worktrees and branches were removed by the maintainer, 2026-11-10. RM409's interrupt test failed once at load 30–48 (1.0 s bound): file
  if it recurs.
- **0.8.4 released, 2026-11-11** (all three packages; RM425, RM426, RM427, RM428). On PyPI (the maintainer, 01:14
  UTC); tag `v0.8.4` on 36cbc20f, pushed; GitHub release up (notes corrected: one public attribute,
  `GwasCatalogClient.size_refusals`, also aec2b744 in the CHANGELOG); README and the CLAUDE.md doc map name 0.8.4
  (9c4cf9cc). RELEASE_CYCLE step 10 complete. Desk #258 withdrawn (done); #259's default applied (307a5ae3).
  `wt-cut-084` unlocked; `cut/v0.8.4` handed to the maintainer for `-D` (cherry-picked, `git cherry` shows it on main).
- **0.8.5 released, 2026-11-12** (all three; RM432, RM434, RM436, RM438). On PyPI 22:06 UTC (the maintainer); tag
  `v0.8.5` on c036c700, pushed; GitHub release up; README and the CLAUDE.md doc map name 0.8.5 (a5308f60). RELEASE_CYCLE
  step 10 complete. The priming takes the package-index reader and the branch sweep on publish (6fcf74a5, desk #271,
  the maintainer: "treat builder as my word"); watcher `pypi` running. Merged `worktree-agent-*` branches deleted. For
  the maintainer: `cut/v0.8.4`, `cut/v0.8.5`, `build/RM438` need `-D` (cherry-picked, on main by `git cherry`) after
  their worktrees go. RM437's doc half, RM439, RM440 built 2026-11-13.
- **0.8.6 released, 2026-11-13** (all three; RM439, RM440, RM437's doc half). On PyPI 14:24 UTC (the maintainer); tag
  `v0.8.6` on 2f03ab4a, pushed; GitHub release up; README and the CLAUDE.md doc map name 0.8.6 (48d287ce).
  RELEASE_CYCLE step 10 complete. The publish sweep took the merged cut and build branches; `cut/v0.8.6` stays, held by
  its worktree `wt-cut-086` (unlocked), for the maintainer to remove.
- **0.8.7 released, 2026-11-15** (enricher only; RM442, RM444; sized by the pm). On PyPI 16:01 UTC (the
  maintainer); format and compiler stay 0.8.6. Tag `v0.8.7` on 3b65ab7a, pushed; GitHub release up; README and the
  CLAUDE.md doc map name 0.8.7. RELEASE_CYCLE step 10 complete. `test_first_seen`'s release list now
  takes every package's version (an enricher-only cut left format's on the old tag). The AVI interrupt test's
  load flake recurred and is fixed (d8c0e0f2, 10 s of work against a 4 s bound). `cut/v0.8.7` and worktree
  `wt-cut-087` (unlocked) are the maintainer's to remove.
- **0.8.8 cut, 2026-11-16, unpublished** (enricher only; RM445 alone; sized by the pm to cut at once). Cut commit
  655f1ebc on `main`, pushed; format and compiler stay 0.8.6. `dist/` holds the enricher 0.8.8 wheel and sdist,
  twine-checked (`scripts/build-dists.sh` needs `bash`, not `sh`). Gates: full suite 7446 passed, network gates 26,
  strict docs build green. After the maintainer publishes: tag `v0.8.8` on 655f1ebc, GitHub release from the
  scratchpad's `release_notes_0_8_8.md`, README and the CLAUDE.md doc map name 0.8.8. For the maintainer to remove:
  worktrees `wt-rm445`, `wt-cut-088` (unlocked); `build/RM445`, `land/RM445` need `-D` (cherry-picked onto main);
  `cut/v0.8.8` takes `-d` once its worktree goes.
- **Next patch on `main`, uncut (after the 0.8.4 cut commit):** RM432 (ac3f1bcc, the lead's, 2026-11-11: two
  snapshot readers raise `FileNotFoundError`; a behaviour change for a direct caller), the GWAS docstring's 15/s budget
  (7a88e10f), RELEASE_CYCLE's floor rule (307a5ae3). Lesson from RM428: it added the public attribute
  `GwasCatalogClient.size_refusals` on `main`, which patch scope forbids; it shipped in the 0.8.4 cut and stays (the
  pm), and RM429 is the minor that surfaces it. A builder's own new attribute gets a leading underscore on `main`.
- **Carried by the 0.8.4 cut (was the next patch after 0.8.3):** RM425, RM426, RM427 (e7fa81d6, triage's: the ClinVar skip names `cache pull --only clinvar`, and a walk checks every quoted command), the fence test's hub-registry fix (11f86d74) and the liaison's first weekly dependency bump (867e8462, 4e30ef46; huggingface-hub 2.4.0, duckdb held at 1.5.5).
- **Shipped in 0.8.3 (was the next patch):** RM409 shipped 2026-11-08 (e0ceaa28: Ctrl-C stops the Open Targets mirror and the
  AVI build within a chunk); RM421 filed from it, sized by the pm and shipped 2026-11-08 (83182f88: a 120 s default timeout in
  `stream_to_file`, an AST walk refusing `timeout=None`). RM420 shipped 2026-11-08 (dd900ff3: `cache pull`/`prepare` follow the hub's
  release over a pulled cache; a local build is left alone; the pm sized it ahead of everything). The 0.8.2 GitHub
  notes and INTEGRATION_0_8 § 4 carry its correction. RM418 shipped 2026-11-08 (d28c74b5, one NCBI gate per process via
  `net._service_gate`). RM419 filed (the same class beyond NCBI); the pm parked it as a patch (88bda8eb): it
  unparks on a reported rate-limit refusal with two of our clients in one process, or the registry running
  enrichments as threads, then the Ensembl pair first.
- **Cache:** `/data/just-dna-cache/ensembl_variations` is the split release. The old
  `ensembl_variations.pre-0.8` was deleted by the maintainer, 2026-11-08. The just-dna-lite side still to be told.
- **Desk:** none open. #210 and #259 withdrawn 2026-11-14 as `default applied:` (no downstream list; the
  release rule of 307a5ae3), #211 as `moot:` (5 local branches left, the publish sweep takes merged ones).
- **Not done, the person's:** the worktree `.claude/worktrees/lead-RM372/data/rm372/fence_check`; merge
  commit cb6be8a4 has no Co-Authored-By trailer.
- **Records gap:** no release records for 0.7.1 or 0.7.2.
- **Kit v0.1.136:** in this shared clone, commit by path (`git commit --only -- <paths>`).
- Parked: RM388, RM390, RM396 and round-3 findings without a number (ROADMAP.md). 0.9: RM385.
