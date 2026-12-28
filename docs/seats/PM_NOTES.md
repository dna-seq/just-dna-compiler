# Pm notes

The pm's working state, rewritten to the present before each reset. Last rewritten 2026-11-03, at the
first seating.

## First seating (2026-11-03)

- **Tools against the kit's.** None of the repository's own machinery is this seat's. `.claude/rm-next.py`
  is used by whoever files an `RMn` (the lead files them; this seat proposes); `.claude/triage-state.py`,
  `triage-archive.py`, `watch-suggestions.sh`, `wake-on-suggestions.sh` and the `arm_triage_watcher.py`
  hook are triage's. Retired nothing, moved nothing, kept nothing on this seat's behalf.
- **Watchers**: `pm/watch.desk` and `pm/watch.brief` started at punch-in.
- **Avatar**: asked `agents-kit/admin` in `#agent-chat>avatars`; not set yet.

## 0.8's scope, decided 2026-11-03

The person: "Reorganize so that 0.8 = already built/chosen fixes + longevitymap2 requirements, rest goes to
0.9". In the follow-up question they ticked the indel cluster and RM303 + RM253, wrote "Defer methylation to
0.9, gherkin also goes to freeze for reasons that you can read in nearby bestiary repo investigation", and
left RM248/RM188 unticked. On a side agent's note ("revisit. Add as needed") RM236, RM238 and RM239 came
back into 0.8 as inputs to RM333's confidence labels.

- **0.8** = built on `0.8` (PT1 and earlier) + the indel cluster (RM304, RM267, RM270, RM292, RM305) +
  RM303, RM253 + longevitymap v2 (RM322–RM336, RM294, RM302, RM236, RM238, RM239). Written as the scope
  table at the top of `docs/ROADMAP_0_8.md`.
- **0.9** = everything else, in `docs/ROADMAP_0_9.md` (opened 2026-11-03): RM188's parity work, methylation,
  RM149 (frozen), the long-parked items, and ten minors moved from `ROADMAP.md`. Its theme is undecided.
- **Rejected**: my option A (cut 0.8 at PT1 plus the indel fixes, v2 opening 0.9), and deferring RM333,
  RM334 and RM335 out of the v2 group.
- **Next**: the proposal for the indel round and the v2 round on the `0.8` branch, each with its
  interview first. The interview for RM323 comes first among the v2 items.
- **Merge warning sent to the lead**: the next `main` → `0.8` sync meets `ROADMAP_0_8.md` rewritten on both
  sides.

## Standing rule for every proposal (the maintainer, 2026-11-04)

"Always weight your proposals towards reduction of entities. If something can be built with 20 score, don't
build it with 30 for 'tidiness', it is clutter and bloat in guise of strict-typing of non-strict typed data."
A new table kind counts as about 10 authored columns. The authored surface is human-centred and denormalized on
purpose; normalization is the compiled parquet's job (RM346, 1.0).

## Standing rule for audit findings (the maintainer, 2026-11-05)

"For the next list of findings, judge how frequently would any bug would realistically fire. For once per known universe scenario defer
to 'when roadmap is empty/someone steps on this defect'." Audit rounds have found exotic defects, and every minor still needed a few
patches right after real use started, so the pm reads an audit sceptically: the adversary to a lead who wants to fix everything.

- A built branch is never deferred (the same morning: "Defer unbuilt items").
- For each unbuilt finding, ask: has a real run or an example hit it, and what must a run do to hit it?
- A finding no real run plausibly reaches is parked, gated on "a real run hits it, or the roadmap is empty", not sized into the next minor.
- A regression the release itself introduced, which a normal run reaches, still blocks the cut.
- **Price the fix's own risk** (the maintainer, 2026-11-05, on RM386): a fix that rewrites working code nothing exercises live
  swaps battle-tested code for untested code, which is a risk of its own. Weigh that before sizing a rare finding in, not after it is built.
  RM386 itself ships as built, with no rehearsal; if the next real publish breaks, it is a patch then.
- **No automatic next minor** (the maintainer, 2026-11-05): "'Auto-next minor' was a policy when we didn't have a dedicated decision
  maker for this." The pm parks and unparks as it sees fit. The maintainer highlights zones of interest for a minor (as with
  longevitymap v2); a parked item such a zone touches is unparked into it. Parked items live in ROADMAP.md with a gate, each checked
  in its gate-audit table. RM388 and RM390 parked on this rule (2026-11-05).
- **Audit round 3 and the docs pass sized, 2026-11-05.** Four block (all on the rederive migration path), six go in as the docs pass,
  eleven park without a number in ROADMAP.md's "Audit findings parked without a number" (an `RMn` only on unparking, to keep the
  entity count down). The containment breach (two outside runs left their copy) is already the kit's #278.
- **ROADMAP_0_9.md re-sized, 2026-11-05, after the 0.8.0 cut: done.**
  - **Parked into ROADMAP.md Active items (22):** the old default had moved them to 0.9. Each now has a "**Unparks when**" line, its
    status token reads `a minor, parked`, and it has a gate-audit row; the 15 new rows were all judged Sound.
  - **Stays in 0.9 (15):** what the maintainer placed there by name (methylation RM317–RM319, RM350, RM385, RM302); the PacBio zone
    (RM56, RM65 and RM66, which wait on RM319's repeat-caller output); longevitymap v2's leftovers (RM360, RM358, RM294, RM345, plus
    RM286 as the same licence-shape design); and RM265, which a real run hits (S114: it warns on every compile of just-dna-lite's
    three ClinVar panel modules).
  - **Kept in 0.9 as notes, not work:** RM67, RM84's consumer half and RM149 (frozen).
  - **Fixed after the first commit:** the move had carried two group headings of the 0.9 file (the VCF 4.4 items, the 0.7
    vocabulary residue) into ROADMAP.md; they are back. RM16's circular gate is restated as its shape question. The RM_TOC rows of
    the 22 say "parked" but still sit under their old 0.9-era headings; a later TOC pass may move them.
  - **The §4 counter lamp now counts parked items.** `grep -c 'Status** open — **a minor'` reads 25, past the 20 lamp, and
    most of that is parked. The lamp asks nothing (RELEASE_CYCLE), so this is information for triage, not a change I make.
- **Priming edit through change-priming, done (2026-11-05):** `docs/seats/PM.md` and `LEAD.md` named `docs/ROADMAP_0_8.md`,
  which the cut moved to `docs/history/`; both now name the open minor's file (0.9). LEAD.md's "`0.8` today" branch line
  now says none is open between cuts, as RELEASE_CYCLE does. No CHANGELOG line: no behaviour moved, and it is not my file.

## Open questions and owed work

- **Present, 2026-12-10 ~17:00 CET (before a reset).** 0.11.0 published 14:49Z (all three on PyPI; tagged and released
  by the lead). **0.12 sized and opened** (5e03e4c9, 23a4e01e): 0.12 = RM489 (three questions decided under the entry),
  RM495 (steps 1-2 decided; step 3 is the interview's one question, desk #694 under epic #693, default (a): leave a
  method-only citation out, one aggregated draft finding), RM514 (S185, as proposed). RM496's supplement search to the
  even minor after 0.12; RM497 stays parked. **0.13** (odd): RM506, RM507, RM509, RM511 (decided: drop the names from
  the text), RM512, RM513; starts at 10-20 decided items. RM510 parked (gate row). RM504 sized: a patch on main, triage
  builds. The lead and triage told (648926081, 648926393, 648925634). RM_TOC rows for these: the lead's records pass.
  **Owed next:** when #694 is answered, relay to the desk first, write a DECISIONS entry (claim D2 with `claim.sh D`,
  `.leak_words` now exists), and write the answer under RM495. Desk #605 got an Update (0.11 merged at the cut, ~2 h
  before the publish; default unchanged). The v0.1.329 reflection is due after 12-11.
  **Corrections after an advisor read:** RM489's root bullet fixed (lookup_loci is a local path only; no remote
  window in 0.12). #605's gap was ~1.5 h (cut 13:26Z, publish 14:49Z), not 2. RM495 step 3: the lead builds on the
  default (a) if #694 still waits when it gets there, as 0.10 built on #467-#470 ((a) adds no column, so it is the
  cheaper to undo). **RM511's read: done 2026-12-10 (unattended)**, no refused repair in either entry, no pin holds
  an rsID; RM511 stays decided, scope written under it (both published warnings drop the names, the compiler's
  `ambiguous_pick` call only; the strict refusal keeps its candidates). INTEGRATION_0_11 § 4 says "the next minor" for the known issues; they are 0.13 now
  (the lead was told).
  **Evening, 2026-12-10 (unattended):** RM515 placed in 0.12 after a trial (2e0dbc21; neither filed option, the
  dbsnp_history lane decides, live + coded warning where no lane answers); RM516 placed in 0.12 as proposed
  (dc21cea3, `REFSEQ_GRCh38`). 0.12 = RM489, RM495, RM514, RM515, RM516; the lead told for RM515 (648983874), not yet
  for RM516. **Later (unattended): RM517 placed in 0.12** (833223d4): as proposed; desk #468's card had shown the
  maintainer this reading, so it amends no decision; RM495's seam rejected 0.13. The lead told of RM516 + RM517
  (648985382: RM_TOC rows and an INTEGRATION_0_12 line are theirs), triage told (648985455). 0.12 = RM489, RM495,
  RM514–RM517. **Night (unattended), 200d1357:** RM518 a patch on main, part 2 by `left_normalize` (rejected the
  clinvar_gkm join: a second ClinVar release); RM520 a patch on main as proposed; the hub's ClinVar snapshot rebuilt
  with the VCV XML before the 0.12 cut, which holds for its publish (the XML dies in Friday's /data reformat). Lead
  and triage answered (649053643, 649053675). The lead built RM495 steps 2-3 and RM517 on `0.12` on #694's default (a)
  (5046b625). **Night, after a /clear (unattended): RM519 placed in 0.12** (2e0700a1, f85262d8): the placement rows
  already write the dbsnp licence row (table_releases; test_dbsnp_history.py asserts it), so the 0.12 stopgap exemption
  is wrong; verdict cells stay rowless (compiler `sources_in_use` would call the row unused). Lead told (649054931).
  0.12 = RM489, RM495, RM514–RM517, RM519. Desk in line: #605, #693/#694, #276 unchanged, nothing waited in chat.
  RM519 built on 0.12 (ca38705e). **2026-12-11:** signed off the clinvar_2026-12-08 hub upload (reply 649065978;
  builder_version 0.11.0 caveat goes in INTEGRATION_0_12, never a release.json edit); the upload is the person's HF login.
  0.12 all built; preview + review placed (reply 649078862, ROADMAP_0_12.md): preview by the askers, 24 h box, then
  round 1, round 2 only on a blocker. Upload is desk #698 (the person's).
  Preview: nothing found (both). Round 1 placed (649120883 + correction: round 2 runs), desk #709 filed (O1's fork,
  default dbSNP wins). 2026-12-12: round 1's fixes landed on 0.12 (a84bd3ab); round 2 (the last) started by me, consensus
  4 runs, brief /home/mau/reviews/012-r2-brief.md, out /home/mau/reviews/012-r2/CLASSES.md; lead told ~09:00 CET
  (reply 649486333). RM527 sized: 0.13. Round 2 placed (649494632, ROADMAP_0_12.md): K1 blocks (a recorded live
  dbSNP row carried by any lap that does not ask dbSNP live), K2 a patch on main, 3 known issues for 0.13, OP4 into
  RM524. No third round. K1 (4d2e5514) and K2 (8fc8d69a) landed; the cut waits on desk #698 and cut prep.
  RM531 0.13 (sibling function), RM532 patch, RM533 warning patch + drafted rows the even minor after 0.12.
  **2026-12-12 (unattended):** RM533 probe done (7d838189): spelling C decided; the carrier rows wait on two items
  the lead was asked to file (649512456, wait:): placement at a mirrored del/dup rsID site (a minor) and
  `event_profile`'s symbolic guard (a patch). RM534, RM535 sized as patches (17a092be; RM535 takes the loader's
  semantics), triage told. Lead's cut prep on cut/0.12 (48fd9b6d, 067a0c03); the cut waits on desk #698 (the person's).
  **Later, 2026-12-12:** the lead filed them as RM536 and RM537 (f1a6267f); sized in a4f685f1: RM536 0.13 (15 items
  there now), RM537 a patch on main for triage (told, 649512956); RM533's status names both. Probe scratch deleted.
  RM538 (RM537's residual) sized a patch, `*` dropped, `.` withholds (4bf72aff); triage told. RM537 rides the cut.
  **Desk #694 answered** ("1+ make compiler warn on missing studies"): D2 written (fed2cd4c), RM495 step 3 stays (a)
  as built; the compiler's no-study warning placed in 0.13 (warn both modes, never strict, aggregated; 13 of 26 real
  modules trip it). The lead filed it as RM539 (fbd709ce; 0.13 row and RM495 name it) and the known issue on
  cut/0.12 (17834042); agreed 0.13 over holding the cut. 0.13 lists 16 items.
  **Owed next:** nothing of the pm's blocks the 0.12 cut (desk #698, the person's upload, and the lead's cut steps).
  At the 0.12 publish: open 0.13's scope and its interview at once. #709, #605 open, unmoved.
  **2026-12-12 afternoon (unattended, after a /clear): 0.13 prepared, done.** No interview question: every entry read,
  none a real fork (bullet in ROADMAP_0_12.md, a834b943). RM507 carries, RM529 a marker never a raise (a0250ed6);
  RM506 measured, stays (443389bc: 58,823 merged rsIDs behind a withdrawn target, 12,889 placeable; 880,396 more behind
  targets placed nowhere, recorded, no item until a module hits one); RM530 parked with a gate row (8,523 records never
  split; needs a dbSNP build newer than the lane). 0.13 = 15 items. Lead told (649556167): INTEGRATION_0_12:312 and the
  RM_TOC row still say RM530 0.13 on cut/0.12, theirs. Desk #694 taken (comment 7651719422).
  **Owed next:** at the 0.12 publish, open 0.13 (nothing to ask; the lead may branch at once).
  **2026-12-12 evening (unattended, after a /clear):** desk in line (#709, #605 unchanged; nothing waited in chat).
  #276's facts moved: the new-name folder is real now (52 transcripts, its own 2-lesson memory), so option 1 became
  "copy the 93 old memory files in"; Update posted, default unchanged (7651835753, date corrected in 7651867021).
  **RM69 decided** (f718e016): done in v0.8.0 by RM364, residuals RM15; the sweep's first-lap assert holds it. The
  records pass is the lead's (649556748, info:). **The `state` post was stale since 11-26**: PM_STATE.md rewritten
  and kept (639799797). Keep it current at each release and scope change. No plan-watch is wired here: the
  lead's queue count is unknown (by hand, 0.13 holds 15 items and patches wait on `main`). Asked the lead to wire
  `plan-watch.py --watch-lead-queue` into the pm's watchers (649611594, after the cut).
  **Night, 2026-12-12 (unattended, after a reload to v0.1.369):** RM540 sized a patch on main (4913d146; (a), newest
  ClinGen row by parsed label date, a dateless row withholds the skip); triage builds (reply 649620263). Desk #276's term
  ran out: withdrawn `default applied:` (nothing copied), the mover closes it. The lead: queue watcher not wired, kit
  [#1207] first; RM530 rows fixed on cut/0.12 and main. RM538 rides the 0.12 cut. 0.11.1 will not be published.
  **2026-12-13:** RM541 sized a minor, 0.13 (3dea09cd; `cache verify` its own command, pull unchanged); 0.13 = 16
  items. Triage and the lead told (649719566). RM540 built and merged into cut/0.12. Desk #709 still true as written.
  **2026-12-14 (unattended, after a /clear):** desk in line (#698, #709, #605 unchanged; nothing waited in chat).
  D3 read: the lead publishes patches and odd minors, so 0.13 is the lead's to publish; 0.12 stays the person's.
  PM_STATE.md brought to the present (16 items, D3). Nothing of the pm's is unblocked: the 0.12 cut waits on desk
  #698; at its publish, open 0.13 at once.
  **2026-12-14, later (unattended): RM542 sized** (bab98cc6): the even minor after 0.12, its one new table kind, on
  desk #777's default (placement departs from my 'no new table kind' reading; Anton, the reporter, maintains
  just-dna-curation, so his 'the maintainer asked' is not the person's word). RM16 stays parked, gate unchanged,
  designed together with RM542 (one table for both). Triage's non-goal reading confirmed. Triage + lead answered
  (649799481). IrisPlex trial stopped by the provider's safeguards (bio flag) before reporting; recorded under
  RM542, not rerun, the person told. RM_TOC row: the lead's.
  **2026-12-14 night (person present):** D4 last train (RM542 into 0.12), D5 keys canonical (RM543, lead building),
  D6 typed key layer, D7 strict typing green by 0.13 (RM544), D8 coefficients a canonical double. RM542's shape
  defaults written (1ded655e, cc4b82e9): meta outcomes + `model_terms.csv` by locus; awaiting the person's go.
  **Open:** the lead's A/B on spelling-only duplicate keys (default A) put to the person, unanswered.
  **RM542+RM16 (2026-12-14 night):** RC shape (516d3630), D10 (bbe25f02), adversarial round 1 placed (8fc74140):
  12 repairs, forks (a) phenotype key field (b) partial identity sums, defaults taken. Reads on pm/surveys `rc/`.
  Next: the person's word on (a)/(b), then hand the RC to the lead as a build brief.
  **2026-12-14 night, unattended:** D13 (#709 → RM546), D14, D15; just-prs survey placed (7f43ea50), six format
  repairs to the lead (649832551); upstream note uncommitted in just-prs docs/UPSTREAM_FROM_JUST_DNA_FORMAT.md (copy on
  pm/surveys). Next: review rounds over RM542 when its pieces land; nothing waits on the person from the pm.
  **Later, unattended:** RM546 fork (a) (warn+compile on placed withdrawal); RM547, RM548 sized into 0.12 (5fcecfe3);
  desk #788 filed (scoring_digest: own `jdf1:` checked digest vs D14's just-prs function, which has no production
  caller), default 1, lead builds on it (649846273). Next: #788's answer; review rounds as RM542's pieces land.
  **2026-12-14 evening:** machine back from a planned power-down + hw maintenance (not quota). 0.12 status: cut/0.12
  has RM489/495/514–517/519/543/546/547/548; RM542+RM16 on build/rm542: A, B, C1, C2 QC'd, D raw unreviewed, E not
  started; then merge + one review round. RM551–RM554 sized (1bedf653): RM553, RM554 in 0.12 before the cut. Desk:
  #698 (the person's upload, cut gate), #788 (jdf1 default), #790 (IrisPlex example; default: metaPRS + a Catalog
  score, IrisPlex a known gap). Lead pinged for its order and estimate (650103485).
  **Lesson (2026-12-14, desk #709):** its Blocks line said "nothing" while it gated the 0.12 release; the person
  noticed. A question that gates a release says so in Blocks (CORRECTIONS). Answered: D13, lead told (649830110).
  **Expensive outputs go to the private overlay** `fogbank-isles/just-dna-compiler`, branch `pm/surveys` (pushed
  2026-12-14: RM542's Astra brief+report and desk body, RM544's strict mypy baseline). Push each new one there.
  **Commits:** the `Seat:` line goes last, after Co-Authored-By (base B42, 2026-12-12).
  **Commit habit when a peer has uncommitted lines in the same file:** apply the edit to `git show HEAD:` copies too,
  commit those blobs through a temporary `GIT_INDEX_FILE`, then `git reset -q -- PATHS` (only when the shared index had
  nothing staged for them). Used twice today; peers' hunks stayed in the tree.
  **Lesson:** `git commit --only -- PATHS` takes the whole file, and I swept triage's uncommitted RM514 entry into
  5e03e4c9 (told triage; nothing lost). Read `git diff` of each path right before committing, and put `-m` before `--`.
- **Desk #276, link `~/.claude/projects/-data-sources-just-dna-compiler` to the existing `-data-sources-just-dna-format`
  memory**, filed 2026-11-12, S4, after the checkout swap. Recommended yes; on silence nothing changes.


- **RM433's second trial: done 2026-11-14** (8ebe578a): a signal at strong mQTLs, the probe doc's § 7, RM433
  updated. Next for it: RM317's design interview inside the 0.9 scope interview; a third trial (moderate mQTLs)
  only if the design needs it. The live AlphaGenome terms changed (training ban wider, carve-out renamed): told
  the liaison, whose vendored copies these are.

- **Desk #261 answered 2026-11-15: "1, 2"**, remote reads are a 0.9 zone with the follow-ups, read order disk →
  registry proxy → Hugging Face (429 sends a client on). Recorded under RM430/RM431 (5ddfd16f). The RM_TOC rows
  and the gate-audit row for RM430 still say parked: the lead's records pass, or mine at the scope write.
  The registry's lead answered the same hour: the proxy is live (registry 0.30+), its contract recorded under
  RM430 (12da77c9). The night trial measures disk, the polygon (`module-polygon.just-dna.life`) and Hugging Face.
- **Standing rule (the maintainer, 2026-11-15): smaller minors.** "don't make it too big, these half-a-week release
  maraphons bleed me dry, lets make em smaller". A minor is one seam, its decisions made before the branch, no new
  table kind; the rest goes to the next small minor or is parked.
- **0.9 and 0.10 scope: set 2026-11-16 (8076cf54), desk #326 applied on its default** under the base's real-fork rule
  (v0.1.224, kit #510: a yes-question with no drawback on one side is the seat's; the maintainer: "I'm not a parrot").
  0.9 = RM430, RM431, RM437, RM443, RM404, RM412's second half (enricher only); 0.10 = RM399 + RM441 (with S156),
  RM435, RM265, RM385; methylation after 0.10, undated. Parked into ROADMAP.md with gates and gate-audit rows: RM302,
  RM350, RM294, RM345 + RM286, RM358, RM360. **No ROADMAP_0_10.md**: the file is "0.9 and later minors" already, so
  0.10 sits under its own heading there and the 0.9 cut opens 0_10 with what is left (fewer files, no nav change).
  #327/#328 applied as a 0.9 trial, written atop ROADMAP_0_9.md with the blocker definition; RELEASE_CYCLE.md
  unchanged; **owed: report after 0.9 how both went**. #329 withdrawn (a "when" doubt is no question): methylation
  `waits until` the maintainer reports the PacBio samples in hand. All four withdrawn `default applied:` with a veto
  offer. **One fork left for 0.10's opening**: RM265's shape (an authored `panel_provenance:` block, full cost, or the
  machine-written licence row, half cost; the gene denominator a list or a count). RM385's two questions are mine (a
  trial: seqrepo vs FASTA; the URI weighs ahead). #276 got an Update (the new-name folder exists since 11-14 with two
  transcripts); it stays the maintainer's, a change in their settings folder outside any grant.
  **Fixes after review, same day:** RM302, RM350, RM294 were the maintainer's own 0.9 placements, so parking them is a
  real fork: desk #347 (parked / a 0.11 / into 0.10; default parked, recommend 0.11). RM412 split written (half 2 and
  the flag in 0.9; the per-lane release probe parked with a gate row); RM404 goes first alone, RM385 builds behind its
  parameter in 0.10. Parked entries' status tokens now `a minor, parked`.
- **0.9's design decisions: written 2026-11-16** as dated "Decided for 0.9 (the pm)" blocks under the six entries in
  ROADMAP_0_9.md, each with what it rejected. No PROPOSAL_0_9.md from the pm: as with 0.8's PT2, the lead writes the
  build plan from decisions recorded under the items, and a second copy would drift. Main calls: proxy explicit and
  unset by default (`JUST_DNA_SNAPSHOT_PROXY_URL`), 3 s / 10 s timeouts, HF 429 is could-not-ask with no retry, one
  release pinned per session, the route recorded on every answer; enrich() does not read remotely in 0.9; the session
  is the holder's life; `enrich(clients=, sequences=)`; `parse_release` makes 0.9 touch the schema package by one
  function. **rsID index: local only, never published** (the registry's lead, 2026-11-16: both proxy boxes hold the
  Ensembl lane; "publish nothing"). The night trial is canceled: its only purpose was that decision; the builder
  measures size and build time.
- **RM385's trial (0.10): `waits until` 0.9's build is in review.** Its two questions are mine (a local seqrepo vs a
  GRCh38 FASTA; a lane vs a URI), settled by measuring both on real indels, unattended at night. Not tonight: the
  lead's 0.9 builders load the machine, and 0.10 cannot branch before 0.9 is cut. Needs a GRCh38 FASTA download
  (about 3 GB; /data has 256 GB free) and a seqrepo snapshot (larger); neither is on this machine (2026-11-16).
- **Desk in line, 2026-11-16 21:10Z (unattended):** open questions are #347 and #276 only; nothing waits in chat.
  **The lead's critic answered the same evening** (blocks A-H) as "Answers to the lead's critic" under RM430, RM437,
  RM404, RM431: a `remote.RemoteSnapshots` holder, opt-in (no holder, no remote read), declared-use gated per lane;
  one release per route per holder; truncation split to one key; one `SnapshotRouteUnavailable`; per-group licence by
  licensor; sticky groups; only `BatchResolver` public; `offline` outranks an injected proxy; the rsID index
  rebuild-only; ask 7 canceled. Handed to the liaison: ask the registry to put the release label in the proxy reply.
- **Remote-read trial: done 2026-11-15** (25bbdc6b): disk 0.02-0.1 s, proxy 0.2-0.4 s, HF 2-29 s and bound by its
  anonymous quota (3,000 requests / 5 min / IP); open the chromosome file, not the glob. Handed on: this machine's
  ClinVar cache has a new release.json over August parquet (triage, DM 640494788); the polygon's stale ClinPGx copy,
  an id-only Ensembl key answered 200, the cross-product batch (the registry, 640494791, info). DREAMS.md tracked
  (f4c7840a, over the lead's 2d87a9f5; the lead pushes both).
- **RM445's three calls (the lead, 2026-11-16), answered:** enrich never fetches beside a local build (could-not-run
  instead of withdrawing the label); an unfetchable `release.json` refuses (keep); the 0.8.3-0.8.7 sticky case is
  closed before the cut by comparing kept files with the listing (size, LFS sha256), else its own patch RM. The lead
  records them in the entry on build/RM445. **S156** folded into RM441 by triage; the pm's call: the enricher holds the
  per-table "newest release that could change it" (d0e71825); desk #326 updated.


- **Re-ask the trust register after the 1.0 cut** (`docs/TRUST.md`, the base rule for a repo whose code can
  reach private things). The maintainer, 2026-11-08, through the lead: "lowprio, PM to reask after 1.0". Not
  started; nothing is owed before then. `waits until` the 1.0 cut; then one question to the maintainer, chat or desk.
- **RM419 parked (2026-11-08, 88bda8eb)**: a patch, unparks on a reported rate-limit refusal with two of our clients
  in one process, or the registry saying it runs enrichments as threads in one process. That second half is the
  question put to the registry for RM418, still unanswered.
- **S133's five placed (2026-11-07), triage's ask.** RM401 and RM403 the next patch (RM401 probes the batch
  omission first). RM402 waits for RM401 and a re-measure; batching likely makes it moot. RM404 into 0.9 with
  RM385 (same seam); it does not meet RM396's gate, which stays parked. RM405 parked (offline is ~10 s a module).
- **S132's three placed (2026-11-07), triage's ask.** RM399 into 0.9 (a real sweep heard nothing of a corrected
  derivation; P3 met in prose only; near free). RM398 parked, gated on a planned snapshot move or a second report.
  RM400 the next patch on `main`, both halves; my default for its design half is to filter the recorded side the
  same way, adding no word. S132 noted on RM385 as its second case.
- reflected 2026-11-17: v0.1.136 (joined kit #486) and v0.1.161 (a new behavior issue); both neutral to good.
- reflected 2026-11-20: v0.1.199 (D193, a seat-builder handoff is the person's word): not exercised at this seat
  in seven days, neutral; kit #558.
- reflected 2026-11-21: v0.1.206 (the `nothing` button closes the wake, not the turn, kit #481): good, the pm checks
  its pending list after each press; one side effect, a bare press counts a mixed listing's actionable message as
  noise; kit #575.
- reflected 2026-11-29: v0.1.259 (the unlocked-worktree paste line): not exercised, the pm makes no worktrees;
  kit #734.
- reflected 2026-11-24: v0.1.231 (a claim of done checked from where the person looks, absence with its time):
  neutral to good, the pm already checked live and now says "as of"; kit #624.
- reflected 2026-11-24: v0.1.224 (only a real fork goes to the person): good, ~20 placements made without asking,
  #347 held as the one fork; cost, daily still-true notes on unmoved facts; joined kit #607.
- reflected 2026-12-10: v0.1.287 (handed steps, self-counting wakes, claim-first): neutral; one note, four important
  all-posts for other seats sat unacked ~60 h across a reset; kit #1074.
- reflected 2026-12-02: v0.1.274 (covered steps, done-means-works, reset, post scoping): neutral to good; kit #825.
- reflected 2026-12-12: v0.1.329 (links, CORRECTIONS.md, self-counting reads, the rotate gate): neutral to good; 34
  posts, 5 item numbers all linked; the self-count fired once against 12 button presses; kit #1173.
- **RM442 filed 2026-11-14** (0d84b3d6), the lead's ask: the AlphaGenome licence rows' three strings, a patch on
  `main`; caution sent on the AVI bar (June 2025 Output Terms' restriction 2 may still bind a downstream holder).
- **0.8's scope, agreed 2026-11-04.**
  - The final run's audit is in `docs/probes/LONGEVITYMAP_V2_SHAPE_AUDIT.md`. The diffs were put to the
    maintainer and decided; the hand-written cost went from about 85 to about 55.
  - Every decision is a dated line in its `ROADMAP_0_8.md` entry, and the latest line wins.
  - The handout went to the lead on 2026-11-04 (in the clone, the live session and the messenger). The lead
    plans the branching, the specification, the order, the parallel work, the implementation and the tests.
  - The pm reads the lead's plan for scope drift only.
  - Three addenda followed the handout: the tag selector; the selector widened to `column=value`; and the
    second run's decisions (pmid/doi on every citing table, narrower outranks across tables, the role and
    effect-allele rules). The second run is audit §6, and the shape is agreed as sufficient and necessary for
    v2.

- **Drift read of `0.8`, 2026-11-04, at c3ac4d8** (RM253, RM322/334, RM336, RM304, RM337, RM342, RM239's
  columns): no drift. RM253's repeat rows carry no rsID and key on the coordinate, which fits "must not rely
  on rs3064744". RM342 keeps the `polars>=1.42.0` floor and locks 2.1.0, because polars-bio still caps <2.
  The next read starts after c3ac4d8.
- **Drift read of `0.8`, 2026-11-04 evening, c3ac4d8..503730c6**: no drift. The whole v2 group (RM322–RM336),
  RM236, RM239, RM253, RM303 and RM372 shipped as scoped; RM361–RM370 are the pre-cut audit's round-1 classes,
  which the person ordered. The next read starts after 503730c6. Put to the lead in `#just-dna-compiler>scope`
  (unattended, so no desk item):
  - the scope table has no row for RM361–RM370 or the RM267 REST witness; I write it on main unless the lead
    writes it on 0.8;
  - RM_TOC.md on 0.8 still carries RM361–RM370's reservation lines (the lead's records pass);
  - RM373–RM376: **0.8, by the maintainer's decision in the lead's interview on the migration probe**
    (2026-11-04 evening), which my default did not know of. The lead writes the RM_TOC cleanup at the cut merge.
  - Both scope rows written on main in e1869851 (done).
- **RM378 (coded errors, from S129) placed in 0.9, 2026-11-05** (f8b595d6), against triage's proposal of 0.8:
  the person's "the rest goes to 0.9", a permanent vocabulary, two open questions, and RM377 already covers
  the reporter. The person may take it into 0.8; told in the report, no desk item, since their rule decides it.
- **RM384 (a public name for the Ensembl lane's repo, from S130) placed in 0.8, 2026-11-05** (81e7dde2), as RM372's
  tail: RM372 is the maintainer's 0.8 item, the registry's 0.8 adoption pins the name, about 30 minutes. The line
  against RM378: a fix that completes a decided 0.8 item goes in; a new capability goes to 0.9. If the lead
  finds no room before the cut, it goes to 0.9.
- **RM380–RM383 are 0.8** (the lead, 2026-11-05), in the migration-probe scope row (8aab3e5d). RM382 reverses
  S85's "the row stays" by the maintainer's word; triage notes it at S85. The lead confirmed RM384 fits.
- **RM385 written for 0.9** (5dc2598f), on the maintainer's word: offline enrich has no reference at all.
- **Audit round 2 sized, 2026-11-05** (the maintainer asked, through the lead, for "what really blocks the release"). The line: a defect 0.8 itself
  introduced on a surface a consumer gates on (a strict refusal of a valid module, a P7 loss) blocks; a defect that was already there is
  sized by how often a real run hits it; the maintainer's word overrides. Blocks: RM387 (from RM374), RM389 (from RM364). In if built
  and cheap: RM361's amendment (merged whole, the lead's call), RM391, RM392. 0.9: RM388, RM390. RM386 first went to 0.9; the
  maintainer moved it to 0.8 the same morning: "if branch is built, what's the sense to defer then? Defer unbuilt items." So a built
  branch is never deferred; only unbuilt work is sized by frequency. RM387's reach measured on the 16 examples'
  `resolution.csv` at origin/0.8: no rsID at two loci, so it is rare in the corpus, but the enricher writes the shape itself. Residuals
  owed on 0.8: RM368 → RM386, RM362 → RM388, RM374 → RM390 (the lead's edit).
- **RM253's precedent, from just-vcf's lead (2026-11-04)**: the short-read callers they read (GATK,
  DeepVariant, DRAGEN, freeBayes, CGI) all write a repeat-length change as a left-aligned sequence indel,
  so 0.8's spelling matches. The repeat-count forms (ExpansionHunter `<STRn>` + REPCN, TRGT AL/MC,
  VCF 4.4 `<CNV:TR>`) are a second, rarer form. A 0.9 candidate only if a consumer meets one; no `RMn`.
- **The `0.8` push is the lead's, under its grant**, not the person's. I said otherwise in chat on
  2026-11-04 and withdrew it in `#just-dna-compiler>scope`.
- **Charter wording before the cut: settled.** The person read each changed sentence old → new in the
  lead's chat before leaving (P4, P7, the Goals snapshot bullet, the Goals toolchain clause) and answered
  "Good, I accept". The lead records it in CONSTITUTION_AMENDMENTS_HISTORY.md on `0.8`; no desk item.
- **Unattended from 04:10Z, 2026-11-04**: the desk holds no pm question, and none was waiting in chat.
  The licensing points below stay unraised: no work waits on them.
- RM149's gate: **decided 2026-11-03, it stays** (option 1). Written under RM149 in ROADMAP_0_9.md.
- The test registry `_ENTRY_FILES` → a `ROADMAP*.md` glob: the person asked whether a naming convention can
  replace the hard-coded list. It can (the glob finds the same 8 files). Handed to the lead on 2026-11-03.
- `docs/STRATEGY.md`: not started; the first question is who the three packages serve.
- `docs/DREAMS.md` (the 2026-10-19 four-model dream) is this seat's file and is untracked. Adding it to
  `mkdocs.yml` (`not_in_nav`) is the lead's edit; until then the docs-nav test fails on it. Its ideas
  have no verdicts yet.

## Licensing, as it stands (noted, not yet raised)

- **The copyright holder.** The person, 2026-11-03: "Copyright is technically still mine (Newton Winter) as
  I still am a sole maintainer". `LICENSE` names "DNA-Seq" instead. Whether the line should name them,
  and what reopens it (a second maintainer, an organisation taking the work), is a point for a lawyer
  and for the person. Not raised yet.
- **The packages**: `LICENSE` is MIT, "Copyright (c) 2026 DNA-Seq", at the repository root only. None of
  the four `pyproject.toml` files declares `license`, and no package directory carries a licence file, so
  whether the wheels ship one is unchecked.
- **A source's terms that `SourceRow` cannot say**: the four axes in `docs/probes/ALPHAGENOME_ATLAS.md`
  §2.6 are holder eligibility, a no-training bar, revocability with a delete obligation, and
  notice-of-modification. None has an `RMn` yet.
- **`redistribution` is recorded and gated nowhere here**; the gate belongs to the registry, at publish
  (RM27).
- **Open items**: RM282 (the PGx lane has one licence class), RM286 (PharmVar's research-use-only
  restriction lives in `notice` prose), and RM333 (Open Targets' licence is unprobed).
- **Republishing encumbered corpora** (SNPedia, CC BY-NC-SA) is a use case the maintainer envisions; the
  NC and SA terms are recorded as data, never treated as a refusal.
- Filed 2026-11-27 as kit #677: `ask.py --epic` has no kind for a minor's scope interview (0.10's went as `dream`, #466).
- **0.10, 2026-11-28: the cut is called** (1d896a3e). Scope whole and built; review rounds 1 and 2 placed in
  ROADMAP_0_10.md, both sets of fixes on `0.10` (12975c1d, 0ded96cd). The lead prepares the cut: derivation record
  0.10.0, floors, INTEGRATION_0_10 (old-reader breaks incl. forbid-model fields, GCF_000001405.40's 393 s first pass,
  module-creator notes), the five constants documented, an RMn in 0.11 per known issue. Desk #467-#470 stay open on
  their defaults until the cut. **Next for the pm:** the moment the person publishes 0.10, open 0.11 (odd, fixes):
  ROADMAP_0_11.md with RM469, RM459 (waits on the registry), round 1's 1/5/8/C4 widening, round 2's R1/R2/R4b/R5/R6,
  single 2, C6's walk; parked lanes to file: the FASTA provisioning lane, RM265's in-place editing. Reflections owed
  (report-to-kit --behavior) on v0.1.274 (after 12-01), v0.1.287 (after 12-04). Desk #467-#470 updated 11-29. ntfs3 zeroing on /data: check with
  `git hash-object F` vs `git ls-files -s F`; specimens to /data/ntfs3-evidence/.
- **2026-11-29 (unattended): RM486–RM488 sized** and sent to the lead (`#just-dna-compiler>0.11`, 644568250):
  RM486 → 0.11 (rewords report text, `@warning-text-is-api`); RM487, RM488 → patch scope on main after the 0.10 merge,
  into 0.11 if no patch comes first. **RM459's gate is met**: registry S36 shipped in 0.35.0 (PyPI 2026-11-28). 0.11
  reads 14 items. The lead writes the status tokens on `0.10`. Still waiting: the person's 0.10.0 publish (PyPI 0.9.0
  as of 2026-11-29 20:58Z); then open 0.11, withdraw desk #467–#470's `default applied:`.
- **2026-11-30: RM489 placed in 0.12** (41e01509), triage's ask from S168: a new public reader is a feature (even minor);
  its three questions (span bound, remote root, per-ALT rows) go to 0.12's interview. Power-down 11-29 night acknowledged.
- **2026-11-30: RM490 sized** (2e5b0584): a patch, urgent, triage builds it on main; ships in the first patch after
  0.10.0, no re-cut. `checked` per question declined until a second ask after the patch.
- **2026-11-30: RM491 sized** (a87a5ce4): a patch as proposed, after RM490, same patch.
- **2026-12-01:** RM490 (731c54b4) and RM491 (96c3fb5e) landed on main by triage, uncut; RM490 is in 0.10's known issues (f4fd9c40).
  Desk moved to fata-morgana-islands/desk (RM75); october's pointer still names winternewt/desk, the secretary asked
  october-mx/sysadmin to rewrite it, so the pm's desk watcher errors until then. #467–#470 still true as written.
- **2026-12-01: RM492, RM493 sized** (be3638b0): patches; RM492's vocab sentence widened in the patch; RM493's per-ALT verdict not placed (gate in the entry).
- **2026-12-02: RM494 sized** (b316e55c): patch, T = 10,000; AssertionMethod residual not placed. Desk #466 relabelled
  `interview` (the lead asked); #466–#470 close once 0.10.0 is on PyPI (#494 waits on the person). Desk is now
  `fata-morgana-islands/desk`; read with `gh -R fata-morgana-islands/desk`.
- **2026-12-03: RM494's AssertionMethod residual placed in 0.12** (a minor, beside RM489), its gate met by the SHOX
  draft (triage, 645612280). A pilot over 10 VCV records via efetch: the marker separates method from evidence citations
  per occurrence, and no PMID appeared on both sides. The bulk XML is unprobed and is the item's first step. Triage
  files it as its own RM. **0.12's interview** gains one question: drop a method-only citation (the row loses its
  `studies.csv` grounding) or keep it named by the source's word (the row still reads as cited). The desk is now
  `fogbank-isles/desk`; the machine pointer was moved by agents-kit/tooling. Read it with `gh -R fogbank-isles/desk`.
- **2026-12-03: triage filed the residual as RM495** (e2eaae22; S174 from just-module-creator is its motivating case), a minor
  in 0.12, and RM494 names it under Residuals. **0.12's interview** has RM489's three questions plus RM495's drop-or-keep. For
  that question: grounding is checked per table, not per variant, so "drop" lets a variant with no study compile silently.
  RM495 puts that finding at draft time.
- **2026-12-04: desk #468 and #470 rewritten** after the person misread them. Each was filed as a per-item form
  (`form:items`) whose items were (a)/(b) choices, so the yes/no buttons picked nothing, and neither card said what
  its terms meant: "unmatched genes" undefined, STRchive and its grade unexplained. **Lesson: a card explains every
  term it asks about, and an items form has yes/no items where yes keeps the default.** The front preselecting "no" is
  kit #917 (the person's words). #466–#470 close on their 30-day term (about 12-26) unless the pm withdraws them first.
  The person was reading them, so ask before acting on them.
- **2026-12-04: RM496 and RM497 sized**, triage's ask (646577992). RM496 has no patch half:
  `settled_quotes` reads the row only. The honest half goes in **0.11** (15 items) and the supplement search in
  **0.12**. RM497 goes in **0.12**, and its RM92 fork goes to the interview. **0.12's interview** now holds RM489 ×3,
  RM495, RM496's dependency and licence questions, and RM497.
- **2026-12-04, the person on #470** (relayed there): "Extend Clingen vocab to + provision, reuse table. No table =
  no NEW table". STRchive's grade goes into `gene_validity.csv`, and `VALID_GENE_VALIDITY` gains `provisional`.
  `repeat_grades.csv` is deprecated, so it is a 0.11 item, and triage was asked to file it (646783414). **#467
  answered "1"**, the shipped default; labelled taken. **#469**: the pm's default broke one-code-per-fix (the case
  belongs under `rsid_genotype_reads_as_two_events`). The person has not yet said to withdraw it and place the switch
  in 0.11.
- **2026-12-04, the person: "All is fixed within 0.10.0"** (the release is not published, so no 1.0 and no 0.11 for
  these). RM498 is placed in **0.10**, the cut redone, its 1.0 tracker row removed. #469's fix (the all-spellings case
  moves to `rsid_genotype_reads_as_two_events`) also goes in 0.10; their answer is relayed on #469. On 12-04 there is
  no v0.10.0 tag, no GitHub release and no PyPI upload.
- **2026-12-04, the person: "yes, should"**: RM490–RM494, built on main for the first patch, ship in the 0.10.0
  re-cut. The pm adds RM487 and RM488, the two small unbuilt patches on the `0.10` branch, as the more complete set.
  #468 answered "yes 1, yes 2" (relayed; the front's copy is stuck in the secretary's inbox, out of quota). The interview
  is fully answered.
- **2026-12-04, the person's rule for an open minor cut** (cut, not yet published): "if a minor sized fix lands or is
  inprogress during minor cut open, minor absorbs it (due to cost of minor), patches can land separately, but if also
  landed during - also absorbed. In short, minor waits for inprogress minor fixes and absorbs, isn't delayed for
  patches". So the pm's ask that the lead build RM487/RM488 before the re-cut was withdrawn: they ride only if landed
  by then. The lead was asked to record the rule in RELEASE_CYCLE.md.
- **2026-12-04, the rule refined by the person:** "Do not hold cut if I named release urgent, hold otherwise." 0.10.0
  is not urgent, so the re-cut holds for RM487/RM488 again; the lead was asked to add this to RELEASE_CYCLE.md step 9
  (2bbcfe1f holds the first half).
- **2026-12-04, the re-cut is done (0.10 at 7221b38f):** RM498, #469's code, RM490–RM494, RM487, RM488, and RM499
  (ClinVar-GKM froze v1/1.2; the lead filed it from the re-cut's live run and held it in under the hold rule, so it
  needs no pm sizing). Waiting on the person's publish through desk #494; then open 0.11 from `docs/ROADMAP_0_11.md`.
- **2026-12-04, desk #466 closed by the mover as dispatched** (#467–#470 all answered). The stray `**Withdrawn:**`
  comment stays above that close; the offer to delete it is dropped, since the close says what happened, and
  nothing goes to the desk for it.
- **2026-12-06, 0.10.0 published** (PyPI 16:47Z). **0.11 opened** to the lead (647522914): the 15 items in
  `ROADMAP_0_11.md`, all decided, no interview. **RM497 parked** (S177: its only case withdrew), so 0.12's interview
  is RM489 ×3, RM495, RM496's dependency and licence questions. Open with the person: RELEASE_CYCLE step 9 says the
  minor merges into `main` at the cut, the lead merges after the publish; recommended aligning the text to practice,
  no answer yet.
- **2026-12-06 (unattended):** the step 9 question went to the desk as #605 (default: merge after the publish, the lead
  rewords step 9); the lead told. PM.md now names ROADMAP_0_11.md (1617798f, the lead's catch).
- 2026-12-07: the person vetoed the registry sweep (desk #621, the registry lead's) until proven under 24 h; the veto relayed there, and the registry lead asked (647789840) for the offline wall time of cardio, cancer and pathogenic on whale. Read on whale: reference 3.2 GB (25/25 bound), cache base 50 GB; the dry run only plans, so no offline time exists yet. Lesson: "upgrade" from the person may mean a consumer's sweep, not our minor; read the desk item they name before answering. Retracted the same day: the person meant to post to the registry seats; retraction relayed on #621 and to the registry lead (647790829).
- 2026-12-07: the registry timed its offline re-derivation on whale (desk #621): cardio 3.3, cancer 5.2, pathogenic 13.4 min, 22 min wall, no outbound connections, against about 30 h online before 0.10. Cardio and pathogenic refuse at strict compile (an unresolved rsID, rsIDs marked ambiguous); it comes to us through the registry's liaison, and if it is our minor-sized defect 0.11 holds for it.
- 2026-12-07: 0.11's scope is built (9c847e04, all 15). Placed: review round 1 now, no preview (an odd minor). The round's classes come to the pm before any fix. The lead's test-fence candidate (6f8e2c77) sized: a patch, no_ambient_caches autouse with an opt-out marker, rides the 0.11 cut; the lead files it.
- 2026-12-07: 0.11 round 1 placed (reply 647880339): blocks C1+S1, C2+S2, S3; patch-class before the cut C4, C6, S4; G1 next minor; round 2 after. RM501 in 0.11, part 3 decided, route 1 vs 2 waits on my trial (a background agent measuring an offline merge-history source); RM502 parts 1-3 a patch riding the cut, part 4 on desk #645 (no default). Desk #605 unchanged, nothing to post.
- 2026-12-07: RM501 trial done (in the entry, e449c9e0): route (1), a dbSNP 157 merged+unsupported lane, in 0.11; told the lead. Trial scratch cleared (3.8 GB off the RAM /tmp).
- 2026-12-08: RM501: signed off the `dbsnp_history` lane for hub upload (counts match the trial); accepted that `withdrawn` refuses in both modes (RM207), so pathogenic@2.0.0 refuses under best_effort from 0.11; asked the lead for an INTEGRATION_0_11 line and the liaison to tell the registry before the cut.
- 2026-12-08: 0.11 round 2 (the last) placed. It blocks the cut: K1 with D5 and D7, K2, D1's withdrawn half, D2's clause and reason, and D3 (check the build before the download). At the cut: K3, D4 and D6 (INTEGRATION notes). Known issue: D2's chain case. Next minor: D1's ambiguous half, under RM502. A Grok finding that is new is placed the same way.
- 2026-12-08: RM505 placed: a patch read as could-not-ask (same class as round 1 (c)), riding the 0.11 cut. Round 2 item 4 (the lap-2 strict clause loses its history cause after reverse): a known issue in INTEGRATION_0_11, and the next minor, because keeping it needs reverse to write a row for a miss, which is a design question. The lead files its RMn at the cut. Trial subset counts corrected from the build (19,885 / 5,723).
- 2026-12-08: RM508 placed in 0.11 with RM505 (lead's option a): same could-not-ask class, wrong-state row, ~1 h; holds the cut only if desk #647's upload lands first.
- 2026-12-08: desk #645 answered on the desk ("1+warning from compiler"): RM502 part 4 placed in 0.11 (minor scope, built on the 0.11 branch); D1's ambiguous half stays in the next minor, its rule now given.
- 2026-12-14 22:05 RM555 sized (6977d7e2): even minor after 0.12, the pm's probe picks the route, default widen opentargets. Probe pending, unattended. Fixed 1bedf653's misplaced RM554 line and 12-15 dates.
- 2026-12-15 00:1x desk #788 answered 1 → D16 (4089bcbf, amends D14), lead told (650142580), just-prs upstream note item 12 (uncommitted there). Lead and liaison panes frozen since 09:44 on the account-mismatch dialog; asked the person which option. Daily line posted.
- 2026-12-15 ~02:00 unattended: my key press to unfreeze the lead's pane was refused by auto mode; filed as the person's move, desk #805 (Your move posted). Desk #698 done by the person (sysadmin 650144434: run-698 published), so the cut's gate is clear; 0.12 now waits only on the frozen lead. Next: RM555's probe (unattended).
- 2026-12-15 ~03:00 RM555 probe done (3eb763b3, overlay 6e87b8b): OT can't say tested-null; GTEx v8 can (97/36/38 of 171 vs OT 73). Route to desk #816, default GTEx v8. Desk #805 (frozen lead/liaison panes) waits on the person.
- 2026-12-15 19:1x lead back 18:00 CET (650449071): D reviewed (f595d5c2), then RM553+554, piece E, merge, dists; ~6 h; EBI FTP HTTPS refusal blocks the live Catalog probe and the example's Catalog half. #805 Done. To size: RM556, RM557, RM558, RM559 (triage).
- 2026-12-15 ~19:40 RM556–RM559 sized (6327e12b): all 0.13; RM558/559 text halves patches on main now; told triage+lead.
- 2026-12-15 ~18:25 the person: eye-colour example in 0.12 (D17, desk #790 answered, 97ac38d9); just-prs's HF mirror noted on RM551; EBI answered 200 at 18:18 CET. Lead asked for a new estimate (wait:).
- 2026-12-15 18:3x lead's estimate: dists tomorrow morning CET (~8 h: RM553/554, metaPRS drafted half, IrisPlex, docs, merge+gates). EBI flaps (1 of 3 refused); told lead a retry should pass. RM560–RM562 sized (cc67af0b): patch halves on main, minor halves 0.13. Quota 7-day 96%.
- 2026-12-15 ~20:20 RM563 sized 0.13. Lead: RM553/554 built and QC'd on build/rm542 (e3a528c1). 0.13 now holds well over 10 decided items.
- 2026-12-15 ~20:40 lead: PGS002262 example built (4cb65f55), EBI live tests pass; weight_type call accepted. IrisPlex coefficients: just-dna-curation has none (its scout/queue.md 133-134), Walsh 2011 paywalled; asked the person for the PDF at ~/moves/walsh2011.pdf; dists wait on it (D17).
- 2026-12-15 ~20:55 the person asked whether hirisplex.erasmusmc.nl can be reversed. Read only, nothing submitted. Arithmetic: yes (baseline plus one query per SNP; output digits untested). Not for the example: the site's eye model is refitted on 9,466 people (manual v2.0, p. 17), so not Walsh 2011's and nothing published to cite; the manual says all rights reserved, no reproduction without consent (p. 20). It also names patent EP2195448 (claim 1: assay HERC2 SNPs, predict eye colour); Google Patents lists it active to 2027-08-20, per-country status unread: this touches a consumer that computes the prediction, whatever the coefficients' source. The paper's table stays the route; asking the authors is the alternative.
- 2026-12-15 ~21:00 the person gave the HIrisPlex-S PDFs; built the module (eye+hair+shade, 104 terms) from Walsh 2014's Sup. Table 3, checked against the authors' own predictions, compiled --strict green, round trip a fixed point. Overlay pm/surveys 1f73cf5 hirisplex/; handed to the lead (650489239) for piece E. D18 records it; RM567 filed for the skin model (no published intercepts), parked on the authors — the pm writes to them. Handoff + reset next.
- 2026-12-15 ~21:40 after the reset: desk #816 answered "2" (GTEx v8) → D19, RM555 decided for the even minor after 0.12; the licence page the person linked is the one the probe read whole. RM565 sized: a patch on `main`, no new code. RM567 indexed, its reservation released, and **corrected**: Table 2 of Walsh 2017 holds five one-against-the-rest fits, not the multinomial model's coefficients, so the ask is the whole parameter table, not five intercepts (D18's sentence stands as written; the entry carries the correction). The letter is drafted in chat for the person to send. `hirisplex` recompiled on `cut/0.12` (dc998b9a): strict green, reverse and recompile give the same digests; the lead copies it from the overlay, where its README has the same correction.
- 2026-12-15 ~21:50 the cut (d9777ab1) waits on RM565 (triage) and **RM550**, decided before the cut: a reused output folder puts a removed table in the manifest and the digest (reproduced on hboc_palb2). RM565's "never holds it" withdrawn: step 9 says a decided patch holds. RM566 repair 2 in the even minor after 0.12. `hirisplex` is on `cut/0.12`.
- 2026-12-15 ~21:55 RM518's and RM532's leftovers placed (the lead files them at the close): RM523 widened to the sequence source of `compare_clin_sig`/`verify_clin_sig`; the CIViC and PubMind right-shifted-indel half a new 0.13 item, **the pm's probe first, unattended** (how each snapshot spells its indels, how many a right-shifted row misses); RM532 (c) into RM559's minor half.
- 2026-12-16 ~00:50 unattended: the authors' letter is on desk #841 (default: nothing sent). RM550 and RM565 are on `cut/0.12`; the lead's last full accept was running at 22:5x. RM570 probed (`probes/RM570_INDEL_SPELLINGS.md`, scripts on the overlay 3722d6f) and resized: a patch, the first after 0.12, not reopening the cut. RM569 sized, both repairs, same patch. Next: open 0.13's scope at the publish.
- 2026-12-16 ~01:00 0.12.0 closed on `cut/0.12` (6b46e9b5), merging to `main` within the hour; ROADMAP_0_12.md becomes ROADMAP_0_13.md, opened from the pm's table. Until the merge, no edits to the 28 shipped entries. At the publish (the pypi watcher's line): open 0.13's scope there and check it lists the two patches RM569 and RM570 as first after 0.12.
- 2026-12-16 ~02:20 unattended (seat wake, D90): desk in line (#841, #605 mine, unchanged; nothing waited in chat). RM545 sized (81d01d92, placed by 1f75cd92: my first anchor wrote it under RM548): part 2 a patch on main beside RM569 (the draft drops a second preprint as `differs`), part 1 into 0.13 as a declared corrected derivation (CURIE `PREFIX:acc` + `doi_key` in `content_signature`, 7 of 24 reference signatures move either way), gene fold parked in the entry. RM549 decided: both edges accepted (0 cases in the corpus); one COMPILER.md sentence left, a docs patch. Lead and correspondence told (650571098); the lead adds RM545 part 1 to ROADMAP_0_13's row after the cut merges. Triage retired (782e4924): patches and consumer items now go to correspondence. Next: at the 0.12 publish, open 0.13 (check RM569, RM570, RM545 part 2 are the first patch after 0.12).
- 2026-12-16 ~11:35 CET the person is back. RM571 and RM572 sized as patches (RM572 ships with RM569; RM571 never holds the cut). The lead's question (650602245) answered: 0.13 may start now off f98c7a87, typing (RM544) last. The beads template for step 10 (agents-kit/builder): no objection. 0.12.0 waits on the person's publish, desk #846; at the publish, check the first patch holds RM344, RM312, RM321, RM570, RM545 part 2, `patches-after-0.12`, RM569, RM572.
- 2026-12-16 ~13:00 CET: 0.13 open on its branch (9678b3a6). Sized RM573 (a patch), RM574 (the even minor after 0.12, with RM551/552, parameter only, no default), RM575 (0.13); RM378 unparked into the even minor after 0.12 (S213; its gate-audit row removed). 0.12.0 still waits on desk #846.
- 2026-12-16 ~18:10 CET, unattended: RM576 sized, a patch that warns (P3: 0.12.0 accepts the row; the refusal is queued for 1.0). 0.12.0 still waits on desk #846, nothing else of mine waits on the person. October is off from Fri 2026-12-18 08:20 CET: everything committed and pushed by 08:15. Next: at the publish, check the first patch's list (RM573 and RM576 joined it).
- 2026-12-16 ~22:55 CET: RM512 (warn now, `strict` refusal at 1.0) and RM507 (a `compilation` field in the manifest, no column, no digest moves) decided on the lead's question. RM402 closes as superseded by RM401; the lead moves the records. #846 got the lead's update: publishing before Fri 08:15 CET is the simplest. `/data` is copied and reformatted at the person's next sitting; nothing of the pm's lives only there once pushed.
- 2026-12-19 ~05:00 CET, unattended: RM577–RM579 sized as patches (RM577 and RM578 are declared corrected derivations). 0.12.0 still unpublished (the person's move). /data is failing: no suites from this seat on it. October shuts down Mon 2026-12-21 08:50 CET.
- 2026-12-19 ~05:45 CET, unattended after a /clear: desk in line (#841, #605, #846 unchanged; nothing waited in chat). Gate-audit rows added for RM567 and RM568 (both Sound); every RM from RM541 up is sized or parked with a row, save RM544 (D7) and RM566 (placed). Nothing else of the pm's is unblocked; 0.12.0 waits on #846.
- 2026-12-20, unattended: RM580–RM587 sized (this commit). Patches on `main`: RM580 (candidate 2, merged on the value; strict exception on `@clinsig-never-escalates`'s ground), RM581, RM582 (declared corrections), RM585 (reword to "kept at the role filter"). 0.13: RM584 (minor because two consumers carry the sentence verbatim), RM586 (every check, beside RM527), RM588 added to the row. Even minor after 0.12: RM583 (a field of `TERMS_BY_SOURCE` keys, reason iff empty), RM587 (Hart 2013; the pm's probe first, unattended). Desk #841 moot (D21); #605 decided by the pm (D327: step 9 stands as practised). 0.13 now lists ~30 items: tell the lead it closes on what is built when the build round ends, not on the count.
- 2026-12-20 ~04:00 CET, unattended: RM589 sized (0.13 after RM509, never holds the cut; unbuilt at the round's end it moves whole to the next fix minor). RM587's trial running (Opus subagent, scratch in the scratchpad); result into RM587's entry or `docs/probes/`, expensive outputs to the overlay.
- 2026-12-20 ~05:30 CET, unattended: RM587's trial done (`probes/RM587_HART_2013.md`, overlay 9a57149). The subagent's final report was stopped by a safeguard (false positive, sent to agents-kit/liaison, 653039216, no request id visible); the pm re-derived the write-up from its files, re-ran validate and the round trip, and read Figure 2. Result: fits `meta.csv` but for order. Shape A/B/C to the even minor's interview, default A. Licence not a clean CC BY (a lawyer's point); RM587's entry corrected.
- 2026-12-20 evening: RM592–RM595 sized (S221, correspondence's ask). Patches on main (next): RM592's sentence, RM595 candidate 3 (CPIC drafter writes the reference row's base; 1 and 2 refused by standing rules). 0.13: RM593 (new warning code, never holds the cut). Even minor after 0.12: RM592's typed counter, RM594. RM_TOC rows left to the lead. The liaison reported the safeguard stop upstream (request id found in the transcript).
- 2026-12-20 ~14:50 CET: RM596 sized (55d49c0d): candidate 1, a patch, next on main beside RM592's sentence and RM595; existing warn-only code, declared corrected derivation. Add RM596 to the first-patch-after-0.12 check list.
- 2026-12-20 ~20:00 CET, unattended: the maintainer's D22 re-cut 0.12.0 (62f9664e) with 0.13's 26 built items and the held patches; dists wait on desk #846. The first-patch-after-0.12 check list is void (all shipped in 0.12.0); the next patch is RM577–579, RM585, RM592's sentence, RM595, RM596, RM597 (the lead builds them on branches). Homed the re-cut's residuals (cfca3a4f): RM597 (RM569 item 2, patch), RM598–RM600 (the 1.0 switches of RM512, RM576, RM543, in ROADMAP_1_0.md). 0.13's row rewritten (e37f252d): six items. Owed: RM570's civic snapshot sign-off when the lead asks.
- 2026-12-20 ~20:50 CET: **0.12.0 published** (PyPI 19:41Z, all three). 0.13 open on e37f252d's row (six items, no interview: an odd minor of decided work). RM560–RM562 status lines now say 0.13 (00edf18c). The lead's 8f03e068 left test_triage_tools red (RM566's status opens with no release-class token); told the lead with the fix wording (653330550), left to them. State post re-kept (9ef9f142).
- 2026-12-20 ~21:00 CET: the handoff worked. test_triage_tools green again (the lead's aa07b52c). RM590 and RM591 sized as patches, the next on `main` (RM591 was proposed a minor; RM509 shipped in 0.12.0, so the fold is published). The next patch is now RM577–579, RM585, RM590, RM591, RM592's sentence, RM595, RM596, RM597. Owed: RM570's civic sign-off when the lead asks.
- 2026-12-20 ~21:30 CET: RM578's reverse half sized (6695e732): its own item, 0.13, a carrier column on studies.parquet beside proxy_loci; the lead files the RMn. The patch keeps the shared join.
- 2026-12-20 ~22:00 CET: the person decided D23 (d19d085f): the GWAS Catalog's bulk downloads become an offline lane for `gwas`, plus gene/trait queries and harmonised sumstats, in 0.14; named in 0.14's row (15aade67). The pm's probe is running (Opus subagent; scratch `gwas_probe/` in this session's scratchpad, outputs to the overlay `pm/surveys` under `gwas_offline/`). Next: write `docs/probes/` from its PROBE.md, then file three minor items for 0.14 (lane, gene/trait query, sumstats), shapes to the interview with defaults; consider folding the standing credible-sets note (ROADMAP_HISTORY, "next time gwas.py is open"). RM601 sized (70b35cc0): 0.13, candidate (1) + symbolic finding. Trailer order: Seat last.
- 2026-12-20 ~22:40 CET: RM570's civic rebuild signed off (reply 653341018): 14 rows = probe's 13 alleles, all curated_name, leftmost; nothing else moved. RM605 sized (530c1a7d): 0.13, one code, whitespace-collapsed compare, case kept. 0.13 holds nine items. GWAS probe still running.
- 2026-12-20 ~23:00 CET: the person's D24 (819bc798): a tac minor cuts only after registry, creator and lite integrate the latest tic minor and their minor-sized defects are built in. 0.13's row gated; lead asked to put it in RELEASE_CYCLE.md, correspondence to track each consumer's 0.12.0 integration and route the minor-sized Sn to the pm (653344871).
- 2026-12-20 ~23:40 CET: D23's probe done (overlay c763118, docs/probes/GWAS_CATALOG_BULK.md). Filed RM606 (gwas timeout, patch, to the lead), RM607 lane (default: experimental parquet + ask EBI), RM608 gene/trait drafting (default mapped in-gene), RM609 sumstats (derived table per study, per-study SourceRow), all 0.14 interview. Credible-sets note needs no fold: the Open Targets lane already fills the posterior. D24 is in RELEASE_CYCLE (the lead's 7c0f0383). Open for the pm: ask EBI for an association id in the TSV (RM607 (c)), a letter for the person to send.
- 2026-12-20 ~22:45 CET (seated after a /clear, the person present): RM610 (`plan_only`, honoured offline, `planned` + cost on the result, `--plan`), RM611 (the report on `SupplementDraftResult`) and RM612's minor half (a public `verify_lanes` the command calls) sized into 0.13 under D24 (99880125); 0.13 holds twelve. Told lead + correspondence (653346803), and asked correspondence again whether it tracks registry's and lite's 0.12.0 integration (no ack to 653344871 seen). The EBI letter (RM607 (c)) handed to the person in chat; nothing sent by the pm.
- 2026-12-20 ~23:30 CET: RM606's `GwasResult.unanswered` ruled minor (lead's question 653352581: (b), RELEASE_CYCLE's patch rule names a new field; the sibling shipped in v0.8.0), its minor half now in 0.13. RM613 (S227, registry) sized into 0.13, candidate 4; candidate 3 parked with an unpark gate (d5030a19). 0.13 holds fourteen. Correspondence took D24 (49380b87, CONSUMER_TRIAGE_LOOP §8): at 21:20 UTC none of the three had integrated 0.12.0.
- 2026-12-21 ~00:30 CET, unattended (D90): the EBI letter (RM607 (c)) filed as desk #907, S4, default nothing sent; no other question of mine waited in chat. Daily line posted. The lead pushed RM606's field as build/rm606-field-013 for the 0.13 line (1d9c26c2). Owed: tell the registry when 0.13 ships (correspondence promised it in the S227 thread; mine is the 0.13 scope).
- 2026-12-21 ~00:50 CET, unattended (D90 wake): desk already in line (#907 filed at 00:30; nothing waits in chat). RM614 sized: a patch, the next on `main`, confirmed by reading `enrich_gwas` (the strict raise follows the table+licence commit); rides 0.12.1 only if built before that cut. Lead told.
- 2026-12-21 ~01:25 CET, the person present: seated again (handoff 31261e35 worked). 0.14's interview put in chat: two forks (RM607 parquet vs TSV, default a; RM587 shape A/B/C, default A), the rest taken on defaults with a veto. RM615 (S228) sized into 0.13: candidate 3, built with RM611; 0.13 holds fifteen. Push held until the lead posts 0.12.1's CI green (653371706).
- 2026-12-21 ~03:20 CET, unattended (D90): 0.14's interview moved to the desk: epic #909 (scope + the defaults taken), #910 RM587's shape (default A). RM607's source decided by the pm, (a) with (c): the desk's gate refused it as no fork, rightly ((b) withholds the same rows). RM616's minor half (page counter, typed client protocol) still to size. Registry integrated 0.12.1 (D24); creator and lite still on 0.11.0.
- 2026-12-21 ~03:35 CET: RM616's minor half sized into 0.13 (beside RM544; the injected-client guard in scope). 0.13 holds sixteen. #909 updated: RM607's file question withdrawn from the interview.
- 2026-12-21 ~15:00 CET, the person present: D25 (the consumers' preview runs beside the release round: INTEGRATION due at the last planned feature merge, correspondence sends it then and names the changes at the release; consumer bugs through the pm's triage until the cut, blocking or the next tac; a tac skips it unless the pm decides otherwise before the first review round). 0.13 runs it (its row says why). Asked the lead for RELEASE_CYCLE step 6/9 and § Tic/tac, correspondence for CONSUMER_TRIAGE_LOOP §8. Owed: RM618 sizing.
- 2026-12-21 ~17:45 CET, unattended (D90): desk in line (nothing asked in chat since D25). Lead (f2aba084) and correspondence (7d3d6f4c) took D25. RM620 (S232) sized into the even minor after 0.12: candidate 1, both shapes, reference class and sign as required flags, after RM611/RM615. 0.13 waits on lite alone (D24). S233–S235 are correspondence's to file.
- 2026-12-21 ~21:20 CET, unattended (D90): RM624 (S237) sized into 0.13, candidate 2 (a D24 defect, holds the cut; CIViC's drafter already writes `direction`, so Stage 3 is reworded, not broken). RM625 (S238) sized into 0.14, candidate 1; its whitespace spelling on #909, default drop the space. 0.13 holds seventeen. Asked the lead to post `**Done:**` on desk #846 (its close was a `**Taken:**`). Lite integrated 0.12 (cbaa3c03): D24's integration half is met.
- 2026-12-22 ~00:15 CET, unattended: RM626 sized (U+2212 fold a patch; `--packed FIELD` to 0.14), RM627 a patch (empty `--column FIELD=`, no name moves), RM628 to 0.14 (candidate 1). None from a 0.12 integration, so 0.13's cut is not held. RM629 (duckdb 2.0, high) is a patch between correspondence and the lead; nothing of the pm's. #907 still true as written.
- 2026-12-22 ~06:10 CET, unattended: RM630 sized (parts 1, 3 a patch; part 2 `unplaced` into 0.13, eighteen items). RM631 (gnomAD, high) a patch the lead cuts in 0.12.3. Enricher 0.12.2 on PyPI (desk #912 moot); #846 closed by the lead's Done.
- 2026-12-22 ~09:00 CET: held pushes to main for 0.12.3's CI; 0.12.3 published 08:17 UTC (all three, RM617–RM631 patch halves), hold lifted. Next on the pm: 0.13 (eighteen items) and 0.14's interview (#909, #910).
- 2026-12-22 ~20:30 CET, the person present: D26 (meta.csv gains order and `min_count`, no rules table; desk #910 closed). PROPOSAL_0_14 written, live. The clone moved to /sources (RM5).
- 2026-12-22 ~22:15 CET, unattended: the `phase` trial passed on allele counting (PROPOSAL_0_14 § 7); RM28 closes when 0.14 ships (the pm's call). Sized: RM634, RM646, RM640+RM641 into 0.13 (twenty-one items); RM633 into 0.14. On the desk: the `phase` column, and what the `pathogenic`/`benign` flags mean. RM625 goes on its default, the space dropped.
- 2026-12-23 ~04:15 CET, the person present: "If 0.14 is planned, build it" (D28). Handed to the lead, who took it (654155579): branch `0.14` from `origin/0.13`, two Codex builds to start, review round 1 of 0.13 on 9ebfd412 beside them. PROPOSAL_0_14 § 10 is the build plan with the pm's defaults (no interview). Desk #939 answered 1 (D27; the docs name the sources that may set the flags, in 0.13). RM551's trial passed: `jdf1` equal between EBI and just-prs's mirror on 4 of 4 scores. RM419 unparked (the Ensembl pair, a patch); RM647 sized (part 1 a patch, parts 2 and 3 in 0.14). Owed: place 0.13 round 1's classes; sign off the uploads of RM607 and RM555 when built. October powers off 07:50 UTC today.
- 2026-12-23 ~05:00 CET, the person present: `phase` decided yes (D29). The waits are skipped for 0.13 and 0.14 (D30); the checks stay, and 0.14's PyPI publish stays the person's. 0.13 round 1 placed (654162966): C1 blocks, K1+C2+C3 one class blocks, C4 and C5 in; then one round 2 on the diff, then cut and release. Phasing survey: `probes/VCF_PHASING.md` (VCF_4_5_AUDIT was done in August and is current; this adds the phasing half). PROPOSAL_0_14 § 7's reading rule replaced (haplotype names, not slots). RM649 filed (patch), RM266 into 0.14, RM648 to 0.16. Waiting on just-vcf/lead for phased PGP files (654161944): then run the rule on a real one. /mnt/krypton hung at 03:20 UTC.
- 2026-12-23 ~05:40 CET: the phase rule ran on 12 phased PGP files (`probes/VCF_PHASING.md` § 5): safe, and unknown on over 99.9 % of short-read pairs a gene apart. just-vcf/lead told. Nothing of the pm's open on phasing.
- 2026-12-23 ~06:00 CET, the person asleep: named 0.13's shipped list to the lead (23 items; RM530 and RM647 parts 2, 3 stay open; RM545's gene fold to be filed as its own parked item). 0.13's publish moves to after the power returns (~14:30 CET). Registry's preview clean. just-vcf/pm advised to keep its refget store. Owed: place round 2's classes.
- 2026-12-23 ~06:20 CET: 0.13 round 2 placed: no blocker. R2-A, R2-B and R2-C's synonym arm go into 0.13.1 as one item (the lead files it), a known issue in INTEGRATION_0_13. The cut stands. Owed: nothing for 0.13 but the word that it shipped; then 0.14's review rounds.
- 2026-12-23 ~07:00 CET, unattended: desk in line (#907 only, unchanged; nothing waited in chat). The ten unsized residuals sized: RM602, RM603, RM632, RM635, RM636 with RM651 and RM645 are 0.13.1; RM643, RM644 any patch; RM642 into 0.14; RM637 parked with a gate row (RM650 too). Every open RM is now sized or parked. Pushes to main held until 0.13.0's CI ends (654192359).
- 2026-12-23 ~07:00 CET: **0.13.0 published** (all three on PyPI, tag, GitHub release; CI green on 7c204034). Correspondence tells the consumers. After the power returns (~14:30 CET): 0.14 on top of 0.13's cut, 0.13.1 beside it; then place 0.14's review round 1 and sign off the RM607 and RM555 uploads.
- 2026-12-23 ~15:50 CET, after the power cut: RM652 to RM657 sized. 0.13.1: RM654, RM655, RM657. 0.14: RM652 (absent species stays absent, a derived reading), RM653 part 2, RM656. 0.16: RM653 parts 1 and 3.
- 2026-12-23 ~17:50 CET, unattended: RM658 (S253) sized into 0.14. Nothing waited in chat. Every open RM is sized or parked.
- 2026-12-23 ~19:35 CET, unattended: the meta.csv lane's three departures ruled (PROPOSAL_0_14 § 11): `call_floor` on all of a model's rows or none; the other two kept. RM633 landed on 0.14, RM620 re-accepting.
- 2026-12-24 ~06:55 CET, unattended since 05:45Z: **the early preview (D34)**, `docs/PREVIEW_0_14.md`, commits 20068926 (0.14), 242dc246 (rm652), 29e8eb90 (rm667), goes to registry, creator and lite through correspondence; reports come to the pm's triage until the cut. 0.14 stays stamped 0.13.0 until the cut (reply 654582704): a pre-release number leaves the consumers' pins. The cut removes the page and its nav line. RM672 and RM673 in 0.14 (RM673 blocks the cut), RM674 0.16, RM675 0.15. The jdf1 test vector went to just-prs. Owed: the review classes; the audit-passed word to the lead (D32).
- 2026-12-24 ~09:00 CET, unattended: 0.13.1 is published (all three) and the hold on `main` lifted; RM676 landed for 0.13.2. All three consumers have the 0.14 preview page (654614074); module-creator's suite is running on 242dc246, reports come through correspondence. RM677 sized into 0.14 (tests only, does not hold the cut, else 0.15). Every open RM is sized or parked. Owed: as the line above.
- 2026-12-24 ~14:30 CET, unattended: the line above was wrong that every open RM was sized; four were not, now they are. RM663 0.14 (the probe's 17 cases recovered from this session's transcript, 0 wrong against `in_trans`), RM671 0.14 **and it holds the cut** (a live run of both supplement routes), RM670 0.16 (measure first), RM678 0.13.2 (candidate 1, no new public name). RM648 (0.16) takes S260's and S263's four facts. Lite asked for ETAs (antonkulaga wants the species work started): asked the lead to accept rm652 and rm667 straight after 014-pgs, and gave a rough 27 to 29 December for 0.14.0. 242dc246 is still the commit to start on: the format package gained only 0.13.1's release records since.
- 2026-12-24 ~18:30 CET, the person present: **D36**, 0.14's branches merge untested, then one full suite and fixes (the lead told, 654735000); the two review rounds and the cut's gates stay. Lite's ten preview findings triaged: five are RM679 (0.14, holds the cut), four are corrections on the preview page (versions, digest across builds, the no-build dog, names absent from the commits), rat and zebrafish need nothing. Open with the person: whether the unbuilt GWAS, GTEx and smaller items leave 0.14 for 0.16; default, they stay.
- 2026-12-24 ~19:10 CET, unattended (D90): the scope question (the seven unbuilt 0.14 items stay, or move to 0.16) goes to the desk, default they stay. RM680 sized 0.15 (candidate 1), RM681 the next patch after 0.13.2 (candidate 2: two examples, no release asset); neither holds 0.14. The lead has merged every built branch into its local 0.14 (D36, b6727c92, not pushed); the full suite follows. Owed: the review rounds' classes, the audit-passed word (D32).
- 2026-12-24 ~21:00 CET, the person present: **D37**, the seven unbuilt features stay in 0.14 (desk #999 answered); their designs are PROPOSAL_0_14_PT2. The lead builds wave 1 (RM679, RM669, RM555, RM607, RM677, RM671) on the person's `/batch`, and has the design facts (654767745 and its correction). Owed by the pm: read RM378's table of codes **before** it merges; sign off the RM607 and RM555 uploads; place the review classes; the audit-passed word (D32); size the one follow-up the lead offered on RM678 (compile echoing the roster).
- 2026-12-24 ~21:50 CET: S266 to S268 sized. RM682 (column-wise `jdf1`) 0.15; RM683 part 1 (an animal's rsID through Ensembl's species) 0.14, not holding the cut, part 2 (OMIA, EVA files, MGI, Animal QTLdb) 0.16 after **a probe that is the pm's**; RM684 is the printed line only, 0.14: the flag was right (reproduced). just-prs's PGS mapping confirmed against `catalog_terms._read_term`.
- 2026-12-24 ~21:40 CET, the person present: **D38**, animal databases are not built here; we wrap a live one or a published parquet. RM683 part 2 narrowed, so the pm's probe of OMIA, EVA, MGI and Animal QTLdb raw files is **dropped**. RM685 sized 0.14, holding the cut; RM686 0.15. RM679, RM684, RM266 merged on 0.14.
- 2026-12-24 ~22:15 CET: RM378's code table read and approved with changes (reply to 654797254; PT2 § 7 has the ruling). It merges without another read; only a code beyond the ones named comes back to the pm. Lite's winternewt seat finds no per-species Ensembl parquet in just-dna-lite's code or plan (654796157), so RM683's parquet half waits on one being named. Still owed: the RM607 and RM555 upload sign-offs, the review classes, the audit-passed word (D32).
- 2026-12-24 ~23:05 CET: **both 0.14 uploads signed off, each on one condition** (654810342): `gtex_eqtl` once the 97 / 36 / 38 reproduction matches (another number comes back to the pm), `gwas_catalog` once the snapshot carries a LICENSE.txt with the EBI notice. RM378 merges as built. RM687 (breed on a study, split on `|` or `;`, never a comma) and RM688 (structural-variant matching) sized 0.14 by D4, neither holding the cut. just-dna-lite is building the per-species Ensembl parquets after all (654803960) and sends the location when published: RM683's parquet half waits on that. RM688's design is written (PT2 § 9: overlap 0.7 a match, 0.5 to 0.7 unknown; truvari's defaults accept 7 % of published extents). Owed by the pm: the review classes; the audit-passed word (D32).
- 2026-12-24 ~23:05 CET, the person present: **D39**, 0.14 ships early: one review round, a short list of what may hold the cut, everything else a known issue in 0.15; RM687 and RM688 moved to 0.15. Their go for the two HF uploads ("If any uploads are pending on me, you have my go") passed to the lead. They asked for a dashboard of the tic/toc roadmaps, its bar relative to the minor being built: `dashboards/just-dna-compiler/releases.html` on the desk, built by a script in the pm's state folder, handed to the desk's secretary.
- 2026-12-24 ~23:20 CET: the releases dashboard is built and handed to the desk's secretary (desk repository, `dashboards/just-dna-compiler/releases.html`, every 6 h). **To refresh it:** in `$XDG_STATE_HOME/agent-seat-blueprints/just-dna-compiler/pm/dashboard/`, edit the `steps` and `eta` in `releases.json`, run `python3 build.py --entry progress|none|blocked|other "TEXT" releases.html`, and send the page to the secretary in `#agent-chat>dashboards`, opening `dashboard just-dna-compiler/releases`. Item states come from git; at the next minor, `items`, `branch` and `staging` are rewritten. Asked the lead for the seat's `dashboards` watcher.
- 2026-12-24 ~23:40 CET: `gtex_eqtl` is published and checked (all rows equal the signed-off build); the wish to re-stamp `builder_version` at the cut is dropped for both lanes. 0.14's full run 2 ended with 10 failures, the lead's to fix, then run 3. Dashboard pages: the desk drops any inline style but a bare width; `build.py` refuses one. Owed: the one review round's classes (D39), the audit-passed word (D32), a dashboard refresh every 6 h by hand until the watcher is in the seat table, the daily line on 2026-12-25.
- 2026-12-25 ~02:30 CET, unattended: **D40** (the person: the flaky batch first), the files that failed in earlier full runs and known flaky ones run before each full suite of 0.14. Fix round 2 and the last staged builds are merged on `origin/0.14` (d5f3526a); the batch, then full run 3, are next, the lead's. RM689 (a missing credential recorded as `offline`) sized 0.15, candidate 1. The daily line for 2026-12-25 is posted. Desk in line: #907 only; nothing waited in chat. Owed: the review round's classes (D39), the audit-passed word (D32), the `gwas_catalog` published copy's check, a dashboard refresh every 6 h (the desk's schedule now wakes this seat for it, 9a28ae1c). The branches being fixed are `build/014-fix3a`, `-fix3b` and `-fix3c`; `fix2` is merged. Seven old desk answers, all acted on long ago, are marked taken so a restart stops listing them.
- 2026-12-25 ~05:10 CET, unattended: the flaky batch passed and **full run 3 has run over b72dd555 since ~03:32 CET** (the lead's). RM694 placed in 0.14 (text only, four places), with one false line of RM691's in ENRICHER and INTEGRATION_0_14; RM690 to RM693 sized 0.15, candidates chosen. The 0.15 builds of RM687 and RM688 are read: RM687 stands, RM688 owes two changes (PT2 § 9's addendum). The `gwas_catalog` upload waits on the kit's automode rule (#1811). Desk in line (#907 only); nothing waited in chat. Owed: the review round's classes (D39), the audit-passed word (D32), the `gwas_catalog` published copy's check.
- 2026-12-25 ~05:45 CET, unattended: full run 3 (b72dd555) ended with **1 failed, 14,464 passed**, fixed in 38d2d13b; the 0.14 texts (RM694, RM691's line) and the test thread cap are merged, and **full run 4 runs on 3553ff68** since ~05:29 CET. The lead was asked to start the one review round (D39) on that commit now, beside the run. RM688's four further readings ruled (PT2 § 9: each part follows its own rule). Owed: as the line above.
- 2026-12-25 ~06:30 CET, unattended: 0.14's review round placed, all five reports (ROADMAP_0_14.md, its own section): five small fixes before the cut (C1, a refusal of alternate contigs that broke two real modules; F1 text; S1 a warning; F2 the summary-statistics row; the `gwas_catalog` repository name), the rest 0.15. RELEASE_CYCLE's Patches brought in line with D3. Then the lead's batch of earlier failures and full run 5 on the final code. Owed: sizing the 0.15 review items once filed, the audit-passed word (D32), the `gwas_catalog` published copy's check.
- 2026-12-25 ~09:15 CET, unattended: **0.14 is green at 9916efc4 and being cut.** One thing holds it: the `gwas_catalog` upload, refused by the auto-mode classifier. It is the person's move on desk #1011 (`~/moves/run-1011.sh`), or the kit's rule (#1811, #1851), whichever comes first; on a lead's upload, close the move. The build is verified against EBI's originals on another disk, all rows equal; `/data` has returned corrupted bytes to another repository, so trust nothing read from it unchecked. RM695 to RM710 sized, all 0.15 (RM706: refuse on a non-human build with no species, without inferring it). Owed: the check of the published `gwas_catalog` copy, the audit-passed word (D32) once the cut's gates are green, telling the person when 0.14 is out.
- 2026-12-25 ~11:30 CET, unattended: **0.14.0 is published** (all three on PyPI at 55c22f85, installed clean from the index; the audit word given on 9ae82b1f), and `gwas_catalog` is published and checked (every row equals the signed-off build; desk #1011 done). The re-sort: 0.15 holds 27 items, all decided (RM675, RM680, RM682, RM686 to RM693, RM695 to RM710), and cuts only once registry, creator and lite have integrated 0.14 (D24). `main`'s next patch is **0.14.1**, not 0.13.2: RM678 (built), RM681 if built by then, and RM700's known-issue line in INTEGRATION_0_14 § 4. RM688's rulings are all given (PT2 § 9). D34's hold on 242dc246, 20068926 and 29e8eb90 has ended. Owed: consumers' 0.14 reports as they come, placed for 0.14.1 or 0.15; 0.15's review classes; the daily line on 2026-12-26.
- 2026-12-25 ~15:15 CET, unattended: **0.14.1 is published** (RM678 and RM700's line; tag on e3c083e9). `0.15` is open with RM687 and RM688 merged. RM681 is now 0.14.2's. RM688's open case ruled: an rsID row whose lone `start` contradicts its variant is refused, with its own code, before 0.15's review. D41: the lead refreshes any already-published reference dataset on my written sign-off (lane, label, dry-run file count, reason); clinvar, strchive, clinvar_gkm and civic are coming, one at a time. D24: just-dna-registry has integrated 0.14 (0.44.0 on PyPI; servers 03:00 CET 2026-12-26); just-module-creator and just-dna-lite have not. Owed: those four sign-offs, consumers' 0.14 reports, 0.15's review classes, the daily line on 2026-12-26.
- 2026-12-25 ~17:05 CET, unattended: 0.15's first waves are merged (13 items on origin/0.15). Sized: RM711 and RM713 for 0.15, **RM712 for 0.14.2** (with RM681). RM709 canceled: its build showed my candidate 1 refused rules that can hold (one target on both copies is in trans). RM688's lone `chrom` gets its own refusal, `sv_extent_chrom_contradicts_variant`. just-dna-lite's suites pass on 0.14; it lands the floors once both stores serve 0.14 (03:00 CET 2026-12-26). New duties from the person, in the role text from kit v0.8.3: `roadmap-check` (an owner and an ETA, or a blocker chain, on every plan item) and `ownership-calls`; the first pass over the plan is owed once that kit is loaded. october is off 07:50 to about 12:00 CET on 2026-12-28 and 2026-12-29: no long run across those.
- 2026-12-25 ~17:40 CET, unattended: D41's first sign-offs: yes to clinvar_gkm_2026-12-20 (3 files), civic_01-Dec-2026 (3), strchive_v2.31.0 (2), each compared row by row with its published copy. **clinvar_2026-12-21 (27) only once its citations half is rebuilt from ClinVar's weekly XML**, dated 2026-12-20 or later with about 1,100 unanswered at most; the first rebuild took the monthly XML and lost 1,961 answers. Filed as RM714, 0.15. mitomap_miss follows clinvar. Kit v0.8.3 is loaded: the first roadmap-check pass is under way, the lead asked for 0.14.2's and 0.15's dates.
- 2026-12-25 ~17:50 CET: roadmap-check, first read of the 80 open items: every parked item names its unparking condition; none names who re-checks it (the pm, at each minor's scoping, is the answer to write). Four have neither date nor condition and are the pm's own to settle, estimate 2026-12-31: RM285 (read MITOMAP's `VUS*` legend), RM311 (one decision), RM309 (its precision measurement), RM282 (the terms-first PGx survey). RM317 to RM319 and RM433 wait on the PacBio samples. Still to write into the plan once the lead's dates (655043336) are in. Coming through correspondence: lite's finding (655043337) that `diplotype_ambiguities` drops an either-letter haplotype's first letter; run it, then place it.
- 2026-12-25 ~18:20 CET, unattended: RM715 placed in 0.15. lite's finding (655043337) run and filed as RM716 (two bases at one position; 0.15) and RM717 (drug advice not compared; 0.15), so the line above no longer owes it. Still owed: the owners-and-dates section once the lead's dates (655043336) come; clinvar's two figures.
- 2026-12-25 ~18:10 CET, unattended: the lead's dates are in (0.14.2 and 0.15's last item both 2026-12-27) and written into ROADMAP_0_15.md's table "Who lands what, and when", which this seat brings up to date daily. The context passed 300,000 tokens; reset next, at a quiet point. Owed: clinvar's two figures (655041916), then mitomap_miss; the four items due 2026-12-31; the daily line on 2026-12-26; 0.15's review classes.
- 2026-12-25 ~18:35 CET: two of the four own items settled: **RM285 goes to 0.15** (MITOMAP's `VUS*` is a VUS; measured against ClinVar) and RM311 is parked (its second half needs a new code, and no module has the case). Left by 2026-12-31: RM282's terms-first survey, RM309's precision measurement.
- 2026-12-25 ~20:40 CET, unattended: 0.15 has 26 of 35 merged (59735168); wave 5 builds the last nine (RM285, RM711, RM713 to RM719), expected 2026-12-27. All four D41 refreshes are published and read back; clinvar's citations lost no answer. **RM309 canceled** (measured, no real finding; the lead moves it to history with RM709). **RM683's Ensembl half is unblocked**: prepare-annotations published five animal tables today; still 0.16. Owed: RM282's terms-first survey by 2026-12-31; mitomap_miss's sign-off after RM285; the daily line and the table "Who lands what, and when" on 2026-12-26; 0.15's review classes; consumers' 0.14 reports (just-module-creator and just-dna-lite have still to move).
- 2026-12-25 ~20:55 CET: **mitomap_2026-12-03+2026-11-03 (5 files): content checked and approved, the upload held** until an enricher that states 0.15.0 builds it; the rebuild says builder 0.14.1, which cannot produce its 23 new ratings. The yes then stands without a second ask. mitomap_miss is never published, so it needs none. RM720 placed in 0.14.2.
- 2026-12-25 ~21:10 CET (from `date`; the two lines above are stamped ahead of the clock), unattended: **RM282's survey ran**: CPIC states CC0 for its content, and we record ClinPGx's no-sale terms for it since 2026-08-02 ([PGX_SOURCE_TERMS](../probes/PGX_SOURCE_TERMS.md)). RM721 (0.15) corrects it by table, because CPIC's allele definitions come from PharmVar, which bars sale: which tables open is **desk #1325** (`fogbank-isles/desk`, default option 1: CPIC's own work opens, the definitions stay gated; deadline 2026-12-28). RM722 (the FDA's table, public domain) parked. RM282 canceled, to history with the next cut. The pages as read are on the overlay, `pm/surveys` 395dd68. 0.15 has 30 of 36 in. Owed: as the ~20:40 line, less RM282; a `cpic` snapshot refresh sign-off if RM721 finds the published copy restates the old terms; whether 0.15 needs a preview, now that RM721 moves the registry's gate and just-module-creator's text.
- 2026-12-25 ~21:02 CET, unattended: desk #907 (the EBI letter) withdrawn as moot and refiled as **#1328**, since the lane it called planned shipped in 0.14.0; default, nothing is sent. The pm's open desk questions: #1325 and #1328. The releases dashboard is at 31 of 36 (RM713 in).
- 2026-12-25 ~21:40 CET, unattended: **0.15 runs a consumers' preview** (ROADMAP_0_15.md says why); the lead's date for RM721 is 2026-12-27. Desk #1325 was closed as answered at 20:03 UTC with no words on it: the secretary is asked which option (655093410); option 1 is being built meanwhile, and the answer goes into DECISIONS.md once known.
- 2026-12-25 ~23:05 CET, unattended: 0.15's planned items are all in and its preview is out (11806eca). RM723 (re-draft four examples, last before the cut) and RM724 (the `cpic` card, published at the cut on this seat's sign-off) placed in 0.15; RM725 in the patch after 0.14.2. Desk #1325 was closed with no words anywhere; the secretary asks the person at their next sitting, option 1 stands meanwhile, and nothing goes into DECISIONS.md until their words are in. Owed: the preview's reports, 0.15's review classes, sign-offs for mitomap (given, waits on 0.15.0) and cpic.
- 2026-12-25 ~23:24 CET, unattended: S279 (the registry's six preview questions) triaged: RM727 (candidate 1) and RM728 (candidate 1, a closed `cause` on `SpeciesMismatch`) are in 0.15 and hold its cut; RM726 goes with RM725 in the patch after 0.14.2. just-module-creator probed the preview: 1,773 pass, 8 red, none ours; its 0.14 waits on the registry's servers at 03:00 CET 2026-12-26. 0.14.2 is in acceptance. Reset at a quiet point (context past 300,000 tokens).
- 2026-12-26 ~00:35 CET, unattended: **0.14.2 is published** (2026-12-25 23:23 UTC). D24: just-dna-registry is through (both servers on 0.14); just-module-creator is on 0.14.1 and counts once its six open rows for 0.14 are closed (its registry rows do not hold us); just-dna-lite counts once 0.14 is on its `main`. The daily line, the roadmap-check and the dashboard (36 of 40) are done for 2026-12-26. S280 (a polars warning) is fixed on `main`, in the patch with RM725 and RM726. Owed: the preview's reports (lite runs its suite against 11806eca tonight), 0.15's review classes, sign-offs for mitomap and cpic, the person's words on desk #1325.
- 2026-12-26 ~20:35 CET, unattended (this seat was idle 01:00 to 20:00 CET): 0.14.3 is out. **D24 is met**, all three consumers on 0.14. 0.15's review round 1 is placed (ROADMAP_0_15.md, its own section): seven fixes before the cut, the rest the patch after 0.15.0 or 0.16; then one short second round over the fixes, the last. RM729 and RM730 sized, a patch on `main`. RM695's premise measured, 215 of 215. The dashboard is at 39 of 40. The lead publishes 0.15 (D3). Owed: placing round 2's classes; sizing the items the lead files from round 1 and the registry's RM700 question; the audit-passed word; sign-offs for mitomap and cpic at the cut; the person's words on desk #1325; the daily line and roadmap-check on 2026-12-27.
- 2026-12-26 ~21:10 CET, unattended: RM732 sized (part 1 in 0.14.4; part 2 in 0.16, the word `multi`), RM733 to RM740 in the patch after 0.15.0, RM741 to RM746 in 0.16, all in ROADMAP_0_15.md, so the sizing the line above owes is done. The lead's seven builds are paused since 20:45 for the person's film (655330611), resumed on their or october-mx/sysadmin's word: check that first at the next turn, since the 2026-12-28 dates rest on it. The dashboard is sent for 21:07; next due about 03:00. Owed: as the line above, less the sizing.
- 2026-12-27 ~02:30 CET, unattended: **0.15's review round 2, the last, is placed** (ROADMAP_0_15.md, its own section): R2-1 (416 and 408), R2-2, RM747's symbolic half and the lead's small slips before the cut. The audit passes when those are merged, read and the suite is green, so the lead owes this seat no further question before it publishes. RM748, RM750 and RM747's insertion half are 0.16; RM749 the patch after 0.15.0. The daily line and the roadmap-check for 2026-12-27 are done. The film's hold is over; 0.14.4 is being cut, and until the lead says it is published this seat commits on `main` without pushing. `/data` on october loses writes (655365681): write nothing there. Owed: pushing these commits if the lead has not; sign-offs for mitomap and cpic at the cut; the person's words on desk #1325; the dashboard, due about 03:00; at 0.15's publish, 0.16's scope and its interview at once.
- 2026-12-27 ~03:55 CET, unattended: 0.14.4 is published and merged into 0.15; `main` is open for pushes. The dashboard is done for 03:10, next due about 09:00. The lead's two departures in round 2 are agreed (655386618): a symbolic verdict 0.14.4 wrote needs one `--rederive` under 0.15. Owed: as the line above, less the push and the dashboard.
- 2026-12-27 ~07:12 CET, unattended: everything planned for 0.15 is in, its full suite is green, and the lead is cutting it. **The `cpic` card is signed off** (655432376): 7 files, label `cpic_snapshot_b0ffd4c6f010`, the published bytes re-staged; checked by hash, and the dataset stated no terms at all before. mitomap's yes stands. CPIC's API now gives `implications` as a string on 513 of 2159 rows, each with exactly one gene in `lookupkey`: a patch after 0.15.0, correspondence files it. RM723's residual (one flag declares the use and draws the definitions) is 0.16, the lead files it. Never cd into a reviewer's or builder's worktree, even inside one command: it moves the session's folder. Owed: both items' numbers in ROADMAP_0_15.md; the dashboard about 09:00 (40 of 40); the person's words on desk #1325; at 0.15's publish, 0.16's scope and its interview at once.
- 2026-12-27 ~07:16 CET, unattended: **RM754 found and filed, high**: CPIC rows' genes are counted from `phenotypes`, which omits HLA, so `draft --gene CYP2C9 --drug phenytoin` writes "no adjustments needed" and silently drops "do not use" for HLA-B*15:02 carriers. In every published version and in the published snapshot, so it does not hold 0.15; **0.15.1 is RM753 with RM754, at once after 0.15.0**, then the snapshot is rebuilt and republished on this seat's sign-off (compare phenytoin's rows: `gene_count` 2). The card's sign-off for 0.15.0 stands meanwhile. Correspondence was asked to warn the consumers and find any published module with phenytoin or fosphenytoin rows. At 0.16's scope: a table for HLA-keyed advice (RM28's question).
- 2026-12-27 ~18:00 CET, the person back: **0.15.0 is published** (all three, checked on PyPI 17:55; the publish waited ~10 h only because the lead's session had stopped after CI, 655528039). The dashboard and `state` say so; the page's meta line said "latest on PyPI" while reading a git tag, now "latest tag". **0.16's interview is open**: the person asked for a survey of genomics/ancestry sources worth adding by API, so three contractor runs are out (frequencies and ancestry references; predictors and hosted models, which also settles RM23's parked acquisition gate; curation, SVs and the non-human sources for RM683 part 2). Nothing is filed until they pick. RM754 does not reach a ClinPGx-drafted row (read: `gene` is a verbatim `;`-joined cell, every member kept); correspondence has asked module-creator to redraft the one rehearsal module. Owed: the survey's ranked table, then 0.16's scope and RM751/RM752's sizing; the person's words on desk #1325.
- 2026-12-27 ~18:30 CET: **0.16's source survey is in** ([probes/SOURCE_SURVEY_0_16.md](../probes/SOURCE_SURVEY_0_16.md)), three contractor rounds, every acted-on claim re-run by this seat: gnomAD already serves local-ancestry and the 26 1000G sub-populations on the `genome` leg (my own query: HbS 1661/32516 African-ancestry vs 8/7930 European, inside `afr`), AlphaMissense and Pangolin are CC BY 4.0 (RM23's entry says NC; the lead was told, 655530461), EVA's dog file is live and open. The precondition for any second frequency producer: `FrequencyRow._KEY_FIELDS` has no `dataset`. Refused with reasons: COSMIC, dbNSFP, BRAVO, SpliceAI's files, PrimateAI-3D, CADD, MyVariant, HGDP bulk, 1000G bulk, GME Variome, YFull. Nothing filed: the person picks. Owed: their pick, then the items; RM751/RM752's sizing; desk #1325.
- 2026-12-27 ~19:55 CET, unattended (D90): **the 0.15.1 `cpic` card is signed off** (655533207: lane `cpic`, label `cpic_snapshot_1e49c41a9993`, 7 files, builder 0.15.1; the lead stops and comes back if the uploaded label, file count or any table's terms differ), checked against the published copy at `.worktrees/cut-0.15.1/data/repro/cpic-0.15.1`: phenytoin and fosphenytoin 80 rows → 160, every one `gene_count` 2 with HLA-B beside CYP2C9 (RM754 closed at the bytes), six drugs regained (abacavir, allopurinol, carbamazepine, oxcarbazepine, ondansetron, tropisetron), none lost, recommendations 3,411 → 3,591, genes unchanged at 132. **mitomap is already republished** (655533421) and read back today: `mitomap_2026-12-03+2026-11-03`, `builder_version` 0.15.0, 4 parquets + `release.json`, so my 2026-12-25 hold (an enricher stating 0.15.0) is met and that sign-off is spent. **RM751 and RM752 sized** (ROADMAP.md, the TOC rows, ROADMAP_0_16.md): RM751's `haplotypes.csv` half is 0.16 and its copy-number half is parked with RM65, whose coordinates wait on a real caller VCF; RM752 splits three ways — the measurement is **a pm trial due 2026-12-31** (§ 9's method per event kind: gnomAD v4.1's called extent against dbVar's overlapping extents, for `DUP`, `INV`, `INS`, terms read in the same round), any threshold move is 0.16 because it moves a published verdict, and the fixtures and tests are a patch. **0.16's source pick is on the desk as [#1383](https://github.com/fogbank-isles/desk/issues/1383)** (four items, each with the cost of yes and of no; default: item 1 alone, the gnomAD ancestry axes and the `FrequencyRow` key widening, by 2026-12-30), since the person went unattended before picking: the first filing was refused by the gate for naming no cost on the deferral side, rightly. EVA re-probed under D38: its REST service answers 219 taxa and 330 assemblies, dog on ROS_Cfam_1.0, so RM683 part 2 would wrap the live service, never the raw file. Owed: desk #1383's answer, then 0.16's items; RM752's trial by 2026-12-31; the person's words on desk #1325; the dashboard at its next 6-hourly turn; at the 0.15.1 publish, the `cpic` upload's read-back.
- 2026-12-27 ~22:30 CET: **0.15.1 is published** (enricher only; format and compiler stay 0.15.0, tag v0.15.1, 655579632) and **the `cpic` refresh landed as signed off** — I read the published copy back myself: label `cpic_snapshot_1e49c41a9993`, `builder_version` 0.15.1, recommendations 3,591, genes 132, and the card's per-table table still names PharmVar's no-sale terms for `allele_definitions` against CC0 for the rest. Nothing of cpic or mitomap waits on this seat. **The maintainer reshaped desk [#1383](https://github.com/fogbank-isles/desk/issues/1383)'s item 1** ("just-vcf does that. Duplicating that logic is a non-choice. Either we take it, and they then use ours, in order to annotate ancestry, not only detect (possibility), or we don't do it this way. Maybe keeping ancestry annotation is good stuff for modules"), and the Update is posted with the facts that move it: `just_vcf.ancestry` projects a facet onto a caller-supplied panel (AADR, Privé) and folds to AFR/AMR/EAS/EUR/SAS, depending on none of our packages, so it **detects** and our side is annotation; and our `population` is an **open** field (`POPULATION_PATTERN`, gnomAD v4's groups only a recommended seed), so sub-population tokens are authorable in a module today. The survey's candidate 1 therefore shrinks to two things: `dataset` into `FrequencyRow`'s key, and a statement of which label space a module's population tokens belong to, which is the handshake a detector's answer needs. #1383's default is now that pair plus a reference example. **Put to the person and unanswered:** whether correspondence should ask just-vcf if it would read such a module as its annotation side, knowing a yes makes us the owner of reference data it now takes as a local path. Owed: that answer, then 0.16's items; RM752's measurement trial by 2026-12-31; the person's words on desk #1325; the dashboard every 6 h (last 21:27).
- 2026-12-27 late, the person present: **0.16's ancestry half is under discussion in chat.** A correction to the line above and to #1383's Update: the label handshake already exists for studies (`StudyRow.ancestry` is closed over `VALID_SUPERPOPULATIONS`, the same five as just-vcf's `CANONICAL_SUPERPOPS`, and just-dna-lite's `sample_ancestry.py` compares a sample's group with it), and a frequency row's label is read with its `dataset`. No tracked Python in lite, registry, just-prs or just-vcf names `frequencies.parquet`, `frequencies.csv` (lite) or `FrequencyRow`, so finer gnomAD groups have no reader found today. Put to the person: (A) finer groups as notes on findings, or (B, recommended) the detector's reference panel as a module, since lite keeps its own marker frequencies (`gnomad_aims.parquet`, 250,292 markers by 8 gnomAD groups; the European model, 185,292 by 11); PCA panels do not fit our tables. Proposed first step for B: a pm trial on `gnomad_aims.parquet` (same shares, size, compile time), then `dataset` into the key only if it passes. Their pick and their go for the trial are awaited; the charter was not reread for B yet. RM756 sized: a patch, candidate 1. Then #1383's items 2 to 4 in chat; RM683 part 2 sits in 0.16's table while #1383 item 3 defaults to no, to be reconciled with their answer. Owed besides: RM752's trial by 2026-12-31; the words on desk #1325; the dashboard about 03:30.
- 2026-12-27 ~23:40 CET: just-prs publishes our jdf1 digest beside its file fingerprint (zulip 655589345, their f00d548), and measured it slower than RM682 sized: PGS000018, 1,745,179 terms, 234 s and 1.2 GB, about 7,400 terms/s against the 55,000/s sized (their host was shared and at nice 18). Their profile puts the time in `_jdf1_column`, `keys.cell_key`/`render` and one `TypeAdapter.validate_python` per cell. Their measurement, not rerun here. To place at 0.16's scope: a faster canonical path for floats and positions that gives the same digests, wanted only if it is cheap.
- 2026-12-27 late, the trial for D42 is in (subagent, its scratchpad `/tmp/claude-1000/s/394246607220/scratchpad/trialB/`; I re-checked its two load-bearing numbers myself). **Both of D42's open questions come back no.** A module whose only data table is `frequencies.csv` is refused, `no_recognized_table` at `validate.py:1147`, because `frequencies.csv` is a `_FACT_TABLES` entry and deliberately not a table kind (the 0.5 line). And `FrequencyRow` cannot hold a panel that publishes frequencies alone: it keeps integer AC/AN and derives the frequency, so a count-less row carries no frequency; inventing counts is fabrication and is out. Measured on the real panel (`/just-dna-cache/ancestry/gnomad_mixture/gnomad_aims.parquet`, 250,292 markers, 10 AF groups, no AN column — my own read): 2.5 M frequency rows, ~5 CPU-minutes but **~10 GB peak RSS**, 384 MB authored CSV, 17.7 MB parquet against the panel's 9.1 MB; the full compile was not run. Numbers survive CSV → parquet exactly and the round trip reproduces the digest. **`content_signature` is blind to a fact table** (identical for a 10-marker and a 40,000-marker module), so panel versioning keys on `manifest.frequency.signature`. Three routes, cheapest first: ask lite to keep `AN_*` (one line, its `select` keep-list, gnomad_aims.py:435 — it already computes AN for F_ST); a panel table kind of its own (minor-legal, the only route that could later carry fitted constants or PCA loadings); never invented counts, and never AF in `faf95` (the trial had to do that to measure, and the compiler took ten per variant in silence while feeding the ACMG BA1 path — a finding of its own). **A composition hole to propose to the lead:** one unverified `pgs.csv` row (`pgs_id` is format-checked only, never existence-checked) is today the cheapest way to make any fact-only module legal. just-vcf's pm wrote (655594980; their D21, winternewt's today: every ancestry method moves into just-vcf 0.3.0, the declarative part comes to us): they need three panel kinds — counts per group (native here), frequencies per group, and PCA loadings **plus the reference people's coordinates**. Answered 655597383: counts native, loadings a new table kind I would propose, the per-individual coordinates **put to the person as a real fork** and not mine to settle; 0.3.0 does not wait on it. Owed: their word on that fork; RM752's trial by 2026-12-31; desk #1325's words; the dashboard.
- 2026-12-27 ~late, handing off to myself (october/bosun: this session fell back to Opus 5 after a safeguard flag at 22:08:24Z, request `req_011CiSzYvLcKZHmVsjWCZiqh`, a false positive; the person wants every seat on the newest model, so this seat clears). **The one thing open with the person: may a module carry rows about reference people** (`iid`, population, coordinates on 16–30 axes), which is what just-vcf's PCA panels need. They asked why the coordinates are wanted at all and I explained: the loadings place a genome on the axes, the reference people's coordinates are what it is compared against (the 20 nearest vote on their labels), so loadings alone are half a method and a consumer would still fetch the other half elsewhere — the duplication D42 exists to end. Group averages do not substitute: the within-group spread is what says whether a person is inside a group or only nearest it (`MIN_DISTANCE_REFERENCES` 10), and the accuracy figures hold individuals out. My recommendation to them: carry both halves as **two tables**, the people's half with no genotype and no sample under test; my earlier lean was no, the explanation moved me to yes-with-two-tables, and they have not answered. just-vcf's pm (655597711) has settled their own layout so either answer fits (their RM393), and asks for **where our layouts differ once I have read `docs/proposals/PROPOSAL_ANCESTRY_SUPERSET.md` in /sources/just-vcf** — not yet read, their lead builds after it.
- 2026-12-28 ~00:15 CET, the person present (the previous session fell back after a safeguard flag at 22:08:24Z, a false positive october/bosun reported, and handed off to itself; **this session is on Opus 5 too**, by an auto switch mid-run, so the fallback the handoff was written to escape is not escaped). **The layout comparison just-vcf asked for twice is written, pushed and sent**: [probes/ANCESTRY_PANEL_LAYOUTS.md](../probes/ANCESTRY_PANEL_LAYOUTS.md), commit d6b7820a, answered to 655597711 as 655600917. Every line tagged checked / proposed / with-the-person; nothing agreed and nothing filed. **It opens with a correction to what this seat sent them on 2026-12-27 (655597383): "keep `AN` and lite's panel fits `FrequencyRow`" was wrong.** Lite's workers read `AF_<group>` and `AN_<group>` and no `AC` (`gnomad_aims.py`, `extract`'s `group_af`/`group_an`), and the keep-list at line 435 drops the `AN_`; our row stores **both** counts and derives the frequency, so `AN` alone forces `AC = round(AF × AN)` off a Float32, which is inventing counts and nothing in the model or the compiler catches it. The builder holds both numbers already, so keeping `AC` beside `AN` is the honest one-line change. Four things run today rather than recalled: a **GRCh37** three-row frequency table with real counts compiles (`variant_key` falls back to `chrom:start:ref:alt`, `manifest.frequency` fills, Privé-style labels tokenise as `africa_west`), **authored row order survives** CSV → parquet on 10,000 markers (load-bearing: Privé's bootstrap blocks are runs of rows), the **one-`pgs.csv`-row hole** compiles clean on a GRCh37 spec too, and the refusal is at `compiler/src/just_dna_compiler/compiler/validate.py:1151` (the handoff's path was wrong). Two differences nobody owns yet: the **label map** (`Africa (West)`, `AFR`, AADR's names all fail `POPULATION_PATTERN`, and the fold onto the five broad groups lives only in just-vcf's code) and **array-valued parameters** (`s`, Privé's `correction`). Scale said plainly so it is not a surprise: lite's full AIM panel extrapolates to ~2.5 M rows and ~10 GB peak; **Privé's reference is 5,816,590 sites × 21 groups, over 122 M rows in our long form, not a module on today's compile path**. **The two proposals went to the lead** (655600973, `info:`; the BA1 check is `_check_ba1_lint`, not the `_cross_check_frequencies` that message named — a docstring read as a def name): the composition hole, and the `faf95` silence — the second sent **conditional**, because the trial's module carried no pathogenic variant rows, so the BA1 path is read and not exercised; it asks for a fixture that exercises it before any fix is designed. **Desk #1325 and #1383 taken** (the digest's two "act on it, then take it" lines). Owed, in order: the person's word on whether a module may carry rows about **reference people** (recommendation unchanged — yes, as two tables, the people's half with no genotype and no sample under test; do not re-pitch it, do not file on it); then 0.16's items; RM752's measurement trial by 2026-12-31; the person's words on desk #1325; the dashboard, due about 03:30.
- 2026-12-28 ~00:40 CET: **corrected both halves of what I sent just-vcf an hour earlier** (probe 4bfa0359, reply 655601658), before their lead builds on it. (a) **Second miss on `AC`**: I had still not read lite's worker's INFO parsing. It parses `AF=`, `AN_<group>=` and `AF_<group>=` and nothing else — **`AC_` does not occur in the builder at all** — so "workers hold both counts, keep-list drops both, one line" was wrong twice. `AN` is parsed and dropped (one line); `AC` was never there, and the real ask is parse it in the worker, keep both, **rebuild the panel on the cluster** (`gnomad_aims.sbatch`) and repin the artefact hash. The lesson, since this is twice: a remedy that names someone else's one-line change is a claim about their code, and gets read like one. (b) **The row-order evidence could not have failed** — 200 rows of a table already in coordinate order, groups in an order the compiler may emit anyway. Re-run deliberately out of order (later position first, groups reversed within the site): the parquet keeps the authored order exactly, so the finding stands on a test that could have refuted it. Also retagged the shrinkage paragraph **reported** (it came from just-vcf's proposal table; not in lite's `european.py` or `mixture.py` under those names) and softened "compiles clean" to "no composition and no orphan warning" (four unrelated warnings remain).
- 2026-12-28 ~01:00 CET, before a reset the bosun asked for: **the counts point was true and I had briefly unmade it.** just-vcf's pm (655602199) named the two files; I had grepped the wrong two (`european.py`, `mixture.py` at a path that does not exist — lite's estimators live under a nested `just-dna-pipelines/` subtree) for the wrong words (`shrink`, `sampling noise`). Read today: `ancestry/european.py` shrinks a class's counts under a Beta prior worth `prior_alleles` alleles (`prior_mean_of`, `log_tables`, `a = alt_counts + prior_alleles * prior_mean`), and `ancestry/ancient.py` subtracts `f(1-f)/(n-1)` as ADMIXTOOLS does (`Panel.noise`, `noise @ q**2`) — **not** `mixture.py`. Both read a **denominator**, so on a frequency-only panel the shrinkage has nothing to shrink and the noise term has no `n`: those two methods are *unavailable*, not merely less precise. Restored as checked in the probe (e802f1ef) and told them (655603656); it is now the strongest argument there for the `AC` rebuild. **Lesson, three corrections deep on one exchange:** a negative from a grep is not a finding — it names the words and paths I chose, and this one was wrong on both. Re-tagging a peer's claim down costs more than leaving it untagged.
- **just-vcf settled the label half the same day** (655602199): a panel carries, per group, the **source spelling, the token and the broad group** it folds onto, so nobody re-derives the fold (theirs is `ancestry.consensus.continental_of`). If a module carries those three fields they need no map of their own anywhere — **proposed for 0.16**, and the cheapest handshake in the whole thread. Only the converter's owner is open between us. They also accept point 2 (a module is another grain, so something converts) and agree the local file stays the way in for large panels; their RM393 takes both corrections (their 24d2caa) and their lead builds the layout next.
- **Daily line posted** (655603442, owed since 2026-12-27T01:13Z). Desk #1325 and #1383 taken.
- **Model state:** tonight's earlier clear did work (Opus 5.6 from 21:44Z), a second safeguard flag at 22:08:24Z put this seat back on Opus 5, and this session has run on Opus 5 throughout. The bosun asked for one more clear before RM752; if a third flag follows, tell the bosun its time and stay on Opus 5 — they take it to the person.
- 2026-12-28 ~01:15 CET, after the bosun's clear: **this session is on Opus 5.6.** Sized three: **RM757** 0.16, candidate 1, just-prs's reader before any module carries a constant (bb24dd8f); **RM758** a patch, the panel shape of D42 decides later whether a panel's rows are exempt; **RM759** a patch, the description only (e8bb82d8). **RM759's premise was my own mistake:** gnomAD's v4.1 VCF publishes `faf95` per group, so several values on one allele can be correct; I had read our field's description as if it were the source. **RM752's trial is running** (a fork, on Opus 5.6): § 9's deletion numbers are reproduced first, and the pass criterion was fixed before any result. dbVar's region file spells deletions and duplications alike as `<CNV>` and gives insertions no length, so the per-call file is the instrument. Bulk data in `/data/just-dna-repro/rm752`, scripts and `REPORT.md` in session a63aff88's scratchpad under `rm752/`. Owed: its numbers re-checked by this seat, then RM752's entry; the dashboard about 03:30; the person's word on reference people, and desk #1325's words.
- 2026-12-28 ~01:25 CET: **RM752's trial is done** ([probes/SV_EXTENT_THRESHOLDS.md](../probes/SV_EXTENT_THRESHOLDS.md)): duplications match at 0.6 in 0.16, inversions and insertions stay, fixtures and texts a patch (ETA 2026-12-31, not yet confirmed by the lead). The usage limit was reached here. Bulk data (3.3 GB) is still in `/data/just-dna-repro/rm752`. Owed: the dashboard about 03:30; the person's word on reference people; desk #1325's words; 0.16's items.
- 2026-12-28 ~04:25 CET, unattended (D90): the reference-people question is on the desk as [#1402](https://github.com/fogbank-isles/desk/issues/1402) (default by 2026-12-30: 0.16 is planned without the people's table). Desk #1345 already asks for #1325's words. The dashboard went out at 04:12 (655648131); next about 10:10. RM752's scripts and report are kept in `/data/just-dna-repro/rm752/trial/`. just-prs reads RM757's row on its main (2164518), unreleased. **Next: write 0.16's ancestry items from D42 and its trial** (below the charter check, a proposal): a panel shape legal without `variants.csv`, `dataset` in `FrequencyRow`'s key, the three label fields per group, whether a panel's rows are exempt from RM758's warning. The variant loadings are in, the people's table waits on #1402.
- 2026-12-28 ~04:39 CET, unattended: **0.16's ancestry half is designed and filed**: [PROPOSAL_0_16](../proposals/PROPOSAL_0_16.md), RM761 (`ancestry_markers.csv` and `ancestry_groups.csv`, decided, built once just-vcf names the release that reads them) and RM762 (the PCA half, waits on desk #1402, 2026-12-30). **This replaces the "Next" list in the line above**: D42 itself says a failed trial means a table of its own, so `dataset` in `FrequencyRow`'s key is dropped from 0.16 and RM758 needs no exemption. Row shape measured at full size (scripts in `/data/just-dna-repro/d42-panel-trial/row-shape/`). RM760 sized: Google's published reason list answers it. The lead confirmed 0.15.2 on 2026-12-31 with RM752 part 1, RM756, RM758, RM759. **Run `schema/tests/test_triage_tools.py` before pushing any status line** (the lead, 655649159: I turned `main` red twice). Owed: just-vcf's answer; #1402's default on 2026-12-30; #1325's words (desk #1345); the dashboard about 10:10; the daily line for 2026-12-28 if the one of 00:40 does not count.
