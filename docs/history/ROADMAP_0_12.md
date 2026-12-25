# Roadmap — 0.12 (closed)

**Closed on 2026-12-16, when 0.12.0 was cut.** This was `docs/ROADMAP_0_12.md`: 0.12's scope from the 0.11.0 cut, the
items that joined it while it was open, the pm's placements and both review rounds'. It is kept here for the record of
what 0.12 took in and why. Every item 0.12 scoped shipped but RM496's supplement search, and each record is in
[ROADMAP_HISTORY.md § The 0.12 minor](../ROADMAP_HISTORY.md#the-012-minor) with its `**Residuals**`. The known issues
0.12 ships with are in [INTEGRATION_0_12.md § 4](INTEGRATION_0_12.md#4-known-issues).

**What this file is.** The open minors' scope: what 0.12 builds, and the methylation minor, undated. Each item states
why it is here. The file is named for the release that will decide its contents, as
[ROADMAP_0_11.md](ROADMAP_0_11.md) was; the 0.12 cut moves it to `docs/history/` and opens the next one with
what is left. Opened at the 0.11.0 cut (2026-12-10) from ROADMAP_0_11.md's open items and everything after them.

| Minor | Theme | Items |
|---|---|---|
| **0.12** | an **even** minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac); sized by the pm at the 0.11.0 publish (2026-12-10) | RM489, RM495: the curator's drafting surface, just-module-creator's two asks (S168, S174). One question for the interview, RM495's drafter fork. Plus RM514, the registry's one missing lane parameter (S185), and RM515 on the same lane (S186); RM516, a public GRCh38 RefSeq map (S187); RM517, the panel block's unmatched count on RM495's drafter (S188); RM519, RM515's licence-row stopgap corrected; RM542, a multi-SNP prediction model table (S198, IrisPlex), the last train (D4), with RM16's weights and calibration (D10–D12, D14, D15); RM546, desk #709's answer (D13): Ensembl's placement wins in both modes, a dbSNP retraction recorded as drift that warns in both; RM547 and RM548, RM546's residuals; RM553 and RM554, RM542's residuals before the cut; RM543, every key normalized before it is compared or hashed (D5, urgent) |
| **0.13** | an **odd** minor (fixes and decided work), started by the pm at 10–20 decided items | RM506, RM507, RM509, RM511, RM512, RM513: 0.11's known issues and RM502's and RM481's residuals; RM521, RM522, RM523 from 0.12's review round 1; RM527 from its C1 build; RM528, RM529 from round 2 (RM530 parked after a trial); RM531 (S190); RM536, the placement RM533's drafted rows wait on; RM539, the compiler's no-study warning (D2); RM541, an operator `cache verify` (S197); RM544, the strict type check green with no `Any` and no unhinted signature (D7); RM556 (S200), RM557 (S202), the minor halves of RM558 (S203) and RM559 (S204), and of RM560 (S205), RM561 (S206) and RM562 (S207), whose text halves are patches on `main`; RM563 (S208), a dropped hand row named |
| **the even minor after 0.12** | features | RM496's supplement search; RM533's drafted F508del rows (spelling decided by the pm's probe), after RM536 and RM537; RM551 and RM552, offline input for a bound Catalog score; RM555, a per-tissue eQTL lane (S199) from GTEx v8 with its tested set (D19); RM566 repair 2, a public `iter_interval` (S210) |
| **methylation** | after 0.10, undated until the PacBio samples are in hand | RM317–RM319, RM433, RM56, RM65, RM66 |

Everything here is **additive under Principles 3/4/8**; an item waiting on a version belongs in
[ROADMAP_1_0.md](../ROADMAP_1_0.md). The 0.11 minor's own record (its scope and the items that joined it) is the closed
[history/ROADMAP_0_11.md](ROADMAP_0_11.md).

**Three of these are not work at all.** RM84's own half shipped in the 0.6 PT2 batch, and only the consumer's
discovery half is open. RM67 is a documented divergence, numbered so it stays findable and does not get re-probed. The
Gherkin corpus (RM149) is **frozen**; its entry says why. All three stay here, so that a reader meets the reasoning
instead of re-deriving it.

Indexed in [RM_TOC.md](../RM_TOC.md), which is the complete list and the place to look an item up.

---

---

# 0.12's scope

**Sized (the pm, 2026-12-10, at the 0.11.0 publish).** The maintainer's standing rule is smaller minors: one seam,
its decisions made before the branch, no new table kind. Tic/tac gives an even minor the features and the decisions,
and an odd one the decided fixes.

- **0.12 = RM489 + RM495**, the two asks of just-module-creator's curation workflow: a window read of the Ensembl
  lane to find candidates (S168), and telling a ClinVar method citation from evidence when drafting (S174). Both
  entries live in [ROADMAP.md](../ROADMAP.md). RM489's three open questions are decided under its entry (the pm's own
  calls: none has a real drawback on one side). RM495's steps 1 and 2 (probe the bulk XML, a derived parquet column)
  are decided; its step 3, what the drafter does with a method-only citation, is the one question of 0.12's interview,
  on the desk.
- **RM514 rides 0.12** (placed 2026-12-10, after the rest): `enrich(dbsnp_history_cache=)`, the one lane `enrich()` opens
  without a path parameter. A new public parameter is a feature; decided as triage proposed it; the registry waits on it.
- **RM515 rides 0.12** (placed 2026-12-10, after a trial): online, a dbSNP-unsupported rsID read as `live` while offline
  records it `withdrawn`. A consumer hit it, and the fix reads the same `dbsnp_history` lane RM514 passes in. Decided
  under its entry from the trial's counts: neither filed option; the lane decides, and a warning where no lane answers.
- **RM516 rides 0.12** (placed 2026-12-10): GRCh38's RefSeq accession map as a public constant in the format, beside
  `REFGET_GRCh38`. A new public name is a feature, the registry needs it now, and it is about an hour.
- **RM517 rides 0.12** (placed 2026-12-10): `panel_provenance.genes_unmatched` counts only rows under the block's
  `significance`, the reading the maintainer was shown on desk #468. A decided fix, so 0.13 by tic/tac; 0.12 because it
  is RM495's seam and consumer, a real pass hit it, and 0.13 has no start. Decided under its entry.
- **RM519 rides 0.12** (placed 2026-12-10): RM515's stopgap exemption says the `dbsnp_history` lane writes no
  licence row, but the rows whose placement it supplies already write one (tests assert it); the walk is made to say
  so, and a verdict cell stays rowless, since the compiler's `sources_in_use` would call its row unused. It corrects a
  0.12-only entry. Decided under its entry.
- **Preview and review, placed 2026-12-11 (the pm, the lead's ask, scope all built):** the consumers' preview runs
  (an even minor, RELEASE_CYCLE step 6), by the askers only: just-module-creator (RM489, RM495, RM517) and the registry
  (RM514–RM516), through the liaison, on `0.12` as it stands. A finding comes to the pm as a class before any fix. Time box
  24 h from the ask: a silent consumer does not hold review round 1, and reads the candidate instead. Round 1 follows
  the preview's fixes; round 2 only if round 1 finds a blocker. The cut also holds for the snapshot upload below.
- **Review round 1 placed, 2026-12-11 (the pm; classes at f809ff6f, two of four readers answered):** the preview found
  nothing. Blocks: O1 (one rsID gets two answers by mode, and an eutils outage on `--rederive` erases a recorded
  `withdrawn`); which source wins is desk #709, default dbSNP in both modes. C1, all arms before the cut (an all-unasked
  check writes a skip; unasked is never `no_record`; the new texts and `rsid_served_without_placement` say their
  readings apart, since they pin at the cut). S2 a patch on `main` beside RM504 (offline outranks an injected
  proxy). S3, O3, O4 go to 0.13 (O4 in RM518's Residuals); O5 parked. Round 2, the last, on the candidate once these land.
- **RM527 sized, 2026-12-12: 0.13**, a minor. Turning an empty `ran(subjects=0)` into a `nothing_to_check` skip
  moves the `verification.json` bytes of every module with no `clin_sig` once, so it needs an INTEGRATION line and
  is no round fix; low severity, a decided fix, so the next odd minor. Round 2 started on a84bd3ab the same morning.
- **Review round 2 placed, 2026-12-12 (the last; no third round).** On a84bd3ab, 2 of 4 readers answered (Opus, Sol;
  both Cursor legs refused headless again, kit #1137). Record: `~/reviews/012-r2/CLASSES.md`. Placed:
  - **K1 blocks the cut** (0.12's own, a valid module refused; checked against the probe and `_lane_verdict`). A row O1
    writes from a live dbSNP placement (`source=dbsnp`) is overturned by any later lap that does not ask dbSNP live:
    an outage refuses the module, without `--rederive` the row keeps dbSNP's coordinate stamped `withdrawn`. **The
    rule, decided here, not a desk fork:** a lap that does not ask dbSNP live (outage, `--offline`, rsID verification
    off; merge or `--rederive`) never overturns a recorded dbSNP answer in either direction, the mirror of
    `withdrawal_undecided` (`@rederive-never-shortens`: could-not-ask keeps its rows). Desk #709 weighs the archive
    against an *Ensembl* placement, never against dbSNP's own recorded live word, so offline is in the rule too. No
    row ever carries a live coordinate with `withdrawn`. Accepted when a recorded live row × {eutils up, down,
    offline, verify off} × {merge, `--rederive`} gives a row that validates (down/offline/off: the recorded row),
    for both values of `_PREFER_HISTORY_OVER_PLACEMENT`. Also before the cut, same function: `lookup_variant`'s
    `rsid_status` is `None` when the lane says merged and live dbSNP places the id (new in 0.12; the pinned test at
    `test_dbsnp_history.py` ~743 states both).
  - **Known issues, 0.13:** `lookup_variant` reports Ensembl's position where `enrich` writes dbSNP's (a hint, never
    the compiled row), online and offline; `check_rsids` during an outage returns the lane's answers with no sign
    that dbSNP was not asked; OP3, an empty SPDI writes the dbSNP row with no alleles and the clin_sig check calls it
    coordinate-less (whether real esummary records do this is unverified). One RMn per class, filed by the lead.
  - **K2, a patch on `main` beside RM526, before the cut:** httpx logs each eutils request URL, key included, at INFO
    before the mask runs; a 200 error body is quoted unscrubbed into the error text and from there into
    `verification.json`. Mechanism: a redacting filter on the `httpx`/`httpcore` loggers and the key scrubbed from
    every quoted payload; a test at DEBUG with a fake key over logs, exception text and written files.
  - **OP4, no new item:** `rsid_currency_disagrees` reaches no `warnings_summary` either; it joins RM524 (parked)
    beside `rsid_served_without_placement`, and INTEGRATION_0_12's "carried" wording says so at the cut.
  - **Not re-read on the candidate:** RM495/RM517, RM489, RM514, RM516, RM519, RM520, RM504 (read in round 1, unchanged
    since but by C1). Accepted: the rounds are capped at two.
- **RM536 sized, 2026-12-12: 0.13**, a minor; **RM537 a patch on `main`** (both from the pm's RM533 probe, filed by
  the lead in f1a6267f). RM536 changes which loci the positional fill places a `pharm_variants` row on (the CFTR
  `CTT/CTT` rows gain coordinates, so their module's digest moves): decided, a fix, so the odd minor. RM537 only
  withholds where a symbolic token's characters were read as a length. RM533's drafted rows stay in the even minor after
  0.12, behind both. 0.13 lists 15 items now, inside the 10–20 start band; it opens at the 0.12 publish.
- **Desk #694 answered, 2026-12-12 (D2): RM495 step 3 is (a), as built; the compiler warning the answer adds goes to
  0.13**, decided work, its number the lead's to file. A variant with no `studies.csv` row naming it (rsID or
  chrom+start) warns, one aggregated finding per module with its count and denominator, in both modes, and **never
  escalates under `strict`**: measured 2026-12-12, 13 of the 26 modules here and in just-dna-lite that have a
  `studies.csv` carry at least one such variant (multimorbidity_aging 71 of 177), and `strict` refusing them would
  stop modules it passes today (P3). A missing `studies.csv` is already an error and stays one. Not 0.12: a new warning code is a new closed member, and
  0.12's two review rounds and the cut's sweep are done; it would move warnings on real modules after both. So 0.12
  ships (a) with the draft report as the only notice, which INTEGRATION_0_12 states as a known issue. Rejected: holding
  the cut for it.
- **0.13 prepared, 2026-12-12 (the pm, ahead of the 0.12 publish): no interview question.** Every 0.13 entry was read
  for a fork with a real drawback on each side, and none has one, so 0.13 opens at the publish with nothing for the
  maintainer. Two how-choices are decided under their entries: RM507 carries the history miss through the artifact,
  because lap 2 has nothing to derive it from, and RM529 marks a lane answer given in an outage and never raises while
  the lane answered. Two items were measured. RM506 holds 58,823 merged rsIDs behind a withdrawn target, 12,889 of them
  placeable from the archive; it is a lane-only join and stays in. RM530 is **parked**: 8,523 served esummary records
  never split `chrpos` from `spdi`, and its population needs a dbSNP build newer than the lane, which NCBI does not
  serve today (its gate row says so). RM513's wording is the builder's, inside the frame the warning catalogue pins.
  0.13 lists 15 items.
- **The hub's ClinVar snapshot is rebuilt with the VCV XML and published before the 0.12 cut** (the pm, 2026-12-10, the
  lead's ask). Without it, RM495's `assertion_method` column is absent from the snapshot every consumer drafts from, and
  0.12's headline drafting change does nothing outside this machine. Build it while this machine's 6.1 GB XML is still
  on disk (it goes in Friday's `/data` reformat; a later build re-downloads it). The cut holds for the publish, as a
  non-urgent cut holds for work in progress. Rejected: after the cut, which ships a feature no consumer can reach.
- **RM496's supplement search goes to the even minor after 0.12**, not 0.12. The harm it answered (a supplement
  quote published as checked and missed) is gone since 0.11's honest half, which leaves such quotes unchecked and
  names the articles. What is left is a gain with the heaviest build of the three (archive fetches of tens of MB,
  PDF and spreadsheet readers as new enricher dependencies), and it would make 0.12 a third seam.
- **RM497 is not in 0.12**: parked 2026-12-06 (its only case withdrew, S177); its entry and gate row say so.
- **0.11's known issues and the cut's residual homes are fixes, so 0.13**, not 0.12 (tic/tac: a decided fix goes to
  the next odd minor). RM506, RM507, RM509, RM511, RM512 and RM513: six items, under the 10–20 that starts a fix minor,
  so 0.13 starts when more gather, or earlier if a consumer is hit. RM511's fork is decided under its entry. **RM510
  is parked**: two threads and a FASTA swapped mid-run, found by reading and never run; it unparks on a real run that
  hits it, or an empty roadmap (the gate audit has its row).


## RM496 — how it left 0.12

Its supplement search was placed in the even minor after 0.12, unchanged. The item is open in [ROADMAP_0_13.md](../ROADMAP_HISTORY.md#rm496--the-literature-pass-searches-an-articles-body-and-never-its-supplementary-files-then-settles-a-supplement-quote-as-missed).
