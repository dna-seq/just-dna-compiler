# Roadmap — 0.14 (closed)

**Closed on 2026-12-25, when 0.14.0 was cut.** Its row's 41 items shipped (RM28 with RM587; RM683 part 1 and RM653 part 2
shipped too and stay open for their later parts), after one review round (D39, on 3553ff68): five fixes built into the
release, its other classes filed as RM695 to RM709 for 0.15. The file's other minors moved to
[ROADMAP_0_15.md](../ROADMAP_0_15.md).

**What this file is.** The open minors' scope: what 0.14 builds (an even minor, features) and the methylation minor,
undated. Each item states why it is here. The file is named for the release that will decide its contents, as
[ROADMAP_0_13.md](ROADMAP_0_13.md) was; the 0.14 cut moves it to `docs/history/` and opens the next one with
what is left. Opened at the 0.13.0 cut (2026-12-23) from ROADMAP_0_13.md's open items; 0.14's build plan is
[PROPOSAL_0_14](../proposals/PROPOSAL_0_14.md) § 10.

| Minor | Theme | Items |
|---|---|---|
| **0.14** (the even minor after 0.12) | features | RM694, the upgrade note's open-positions sentence scoped (text only, before the cut); RM496's supplement search; RM533's drafted F508del rows (spelling decided by the pm's probe), after RM536 and RM537; RM673, the warning when such a row is left unplaced, with it and blocking the cut; RM677, the enricher's compiler-private import guard widened, beside it and not holding the cut; RM671, a live run of both supplement routes, holding the cut; RM679, five corrections to the species block from just-dna-lite's preview trial, holding it; RM683 part 1, an animal's rsID placed through Ensembl's own species, not holding it; RM684, the enrich line's words when every source is declined, not holding it; RM685, no human source asked on a declined run, holding it; RM663, the phase probe's own 17 cases in the suite, not holding it; RM551 and RM552, offline input for a bound Catalog score; RM555, a per-tissue eQTL lane (S199) from GTEx v8 with its tested set (D19); RM566 repair 2, a public `iter_interval` (S210); RM574 (S214), limits on a bound score, with RM551/RM552; RM378, codes on errors (S129, S213); RM583 (S219), a lane names its licence's sources; RM592's typed counter and RM594's placeable-pairs counts (S221); RM587 (D21), Hart 2013's eye- and skin-colour tree, probed 2026-12-20 (it fits `meta.csv` but for order; shape A plus `min_count`, decided by the person 2026-12-22, D26, with RM28's "any two in a gene"; the plan is [PROPOSAL_0_14](../proposals/PROPOSAL_0_14.md)); D23 (the person, 2026-12-20), the GWAS Catalog's bulk downloads as an offline lane for the `gwas` pass, a query by whole gene or trait, and the harmonised summary statistics: probed 2026-12-20 (`probes/GWAS_CATALOG_BULK.md`) and filed as RM607 (the lane, source default the experimental parquet), RM608 (gene and trait drafting, default the mapped in-gene reading) and RM609 (summary statistics per study, a derived table of their own), each shape to this minor's interview; RM620 (S232), a class (multinomial) mode of `draft_model_terms`, both supplement shapes, reference class and sign convention as required flags (sized by the pm 2026-12-21); RM625 (S238), the CPIC drafter writes a plain name verbatim when it fits the pattern with no separator and no `≥`, so G6PD drafts, its skips aggregated by their true reason (candidate 1, sized by the pm 2026-12-21; the whitespace spelling to this minor's interview, the pm's default dropping the space); RM626's minor half (S239), `--packed FIELD` reads an estimate with its bracketed interval under a stated grammar, checked and dropped (candidate 1); RM628 (S241), a public `published_release(lane)` and a closed `cause` with a `published` label on `CacheFileVerification` (candidate 1; both sized by the pm 2026-12-22); RM633 (S245), `RsidStatus.replayed` per rsID (candidate 1, sized by the pm 2026-12-22); RM647's parts 2 and 3 (S247), a declared `rs` compare for the `dbsnp_history` lane (sized by the pm 2026-12-23); RM266, the pairs only phase can separate as data (unparked 2026-12-23 beside the `phase` column, D29); RM642, one activity-score value on CPIC's live and snapshot routes (sized 2026-12-23). **Building since 2026-12-23 on the `0.14` branch, opened from 0.13's (D28); its build plan, with every default that stood in for the interview, is [PROPOSAL_0_14 § 10](../proposals/PROPOSAL_0_14.md)**; RM652 (S250), a module's species, with RM666 (a non-human module's chromosomes) and RM667 (human-only passes refuse one), one block (D31, [PROPOSAL_0_14 § 12](../proposals/PROPOSAL_0_14.md)); RM665 (S257), a plan's estimate kept when the Atlas client is missing; RM668, the Atlas question of the variant impact check gated on a declared use; RM672, that use read from the licence row `expression` writes; RM669 (S259), a haplotype's open positions, before RM266; RM653 part 2 (S251), a model's call floor, with the `meta.csv` rules; RM656 (S252), the spellable deletions as records on `EnrichmentResult`; RM658 (S253), each allele's side of an impact threshold |
| **methylation** | after 0.10, undated until the PacBio samples are in hand | RM317–RM319, RM433, RM56, RM65, RM66 |

Everything here is **additive under Principles 3/4/8**; an item waiting on a version belongs in
[ROADMAP_1_0.md](../ROADMAP_1_0.md). The 0.12 minor's own record (its scope and the items that joined it) is the closed
[history/ROADMAP_0_12.md](ROADMAP_0_12.md).

**Three of these are not work at all.** RM84's own half shipped in the 0.6 PT2 batch, and only the consumer's
discovery half is open. RM67 is a documented divergence, numbered so it stays findable and does not get re-probed. The
Gherkin corpus (RM149) is **frozen**; its entry says why. All three stay here, so that a reader meets the reasoning
instead of re-deriving it.

Indexed in [RM_TOC.md](../RM_TOC.md), which is the complete list and the place to look an item up.

---

---

# 0.14's scope

An even minor: features and the maintainer's decisions (RELEASE_CYCLE.md § Tic/tac). The table's **0.14** row lists
them, each with its entry in [ROADMAP.md](../ROADMAP.md); the build order is PROPOSAL_0_14 § 10,
and the seven items not yet built follow [PROPOSAL_0_14_PT2](../proposals/PROPOSAL_0_14_PT2.md).

## The review round of 0.14 (D39: one round, on 3553ff68), as the pm placed it

All five reports, 2026-12-25. The reviewers' texts are the lead's.

**Before the cut:**

| Class | Ruling |
|---|---|
| F1: a module on an animal build is refused for a contig that build lacks, where 0.13 accepted it | Repair (a), text: INTEGRATION_0_14 declares it with the contig table, and RM666's entry cites RM679's precedent. Legal under Principle 3 because no existing module is hit: *measured* 2026-12-25, all 664 module versions the registry and polygon list, and the 15 manifests in `just-dna-seq/annotators`, are GRCh38 |
| S1: an animal build with no stated `species` gets human facts from the gene-symbol passes, and nothing says so | Repair (a): each gated pass warns once and names the species line to add; a § 4 known issue. Text only, no new code. RM667 rejected a warning where the species is **stated**, and that refusal stays. Whether a pass should refuse on the build alone is a 0.15 item, since it changes D31's reading of a spec |
| F2: `GwasSummaryStatRow` keeps an rsID as spelled and accepts two equal alleles | Fixed now, by D39's third line: once 0.14 tables exist, a tighter rule would refuse them. The rsID goes through the shared normalizer, and equal alleles are refused. The pass counts a study line it cannot hold, as it does today, and never crashes on one. `p_value` stays verbatim |
| The `gwas_catalog` lane's repository name | `just-dna-seq/gwas_catalog`, as every other lane is spelled. Nothing is uploaded yet, and the name could not change later. The pm's sign-off covers it |
| C1: a contig filled from `resolution.csv` is refused when no build names it | A blocker by D39's second line: two real GRCh38 modules that 0.13.1 compiles are refused, on alternate contigs (`HSCHR17_1_CTG5`) that old live lookups recorded. Repair, the narrow one: a filled contig is refused only when another build names it, and any other compiles as in 0.13.1. A test holds a module of that shape, in both modes and through reverse. Its code follows the authored rule |

**0.15, one item per class, known issues in INTEGRATION_0_14 § 4 where a user can meet them:** L1 (a mirrored indel matches a
summary-statistics line; repair: swap only alleles of equal length), F3, F4, F5, S2, S3, S4, S5, the drafting report's two
classes (the ClinPGx deletion fallback, the `--include-flank` gene cell), dropping loci off the primary assembly with a counted
warning (C1's other half, a corrected derivation), C2, C3, and the smaller lane and asset notes as one item.

**C2 is 0.15 with a known issue, not a blocker.** `diplotype_ambiguities` counts two pairs as disagreeing when only their
`conclusion` text differs, and CPIC drafts write the pair's own name there. So it withholds too much and never gives a wrong
call. Until it is fixed, § 4 tells a consumer to compare the pairs' `phenotype`, `direction` and `clin_sig` before withholding.

**Filed (the lead, 2026-12-25), one item each, all in [ROADMAP.md](../ROADMAP.md).** D1 and D2 are the lead's labels for the
drafting report's two classes, which that report calls C1 and C2:

| Class | Item |
|---|---|
| L1: a mirrored indel matches a summary-statistics line | RM695 |
| F3: the species reader raises on a stamp it cannot order | RM696 |
| F4: `species_name` adds a second error when `species` fails | RM697 |
| F5: two 0.14 manifest additions carry no `since` marker | RM698 |
| S2: a recorded `resolution.csv` row counts as covered whatever its build | RM699 |
| S3: RM683's reference-base check was not built for substitutions | RM700 |
| S4: rows the species pass carries forward are never pruned | RM701 |
| S5: `prepare_catalog_terms` is invisible to the species registry walk | RM702 |
| D1: the ClinPGx cited-deletion fallback accepts any genotype | RM703 |
| D2: `--include-flank` writes the nearest gene into `gene` | RM704 |
| The smaller lane and asset notes (lanes items 1 to 3, the drafting report's two hygiene notes) | RM705 |
| S1's follow-up: whether a pass refuses on the build alone | RM706 |
| C1's other half: loci off the primary assembly dropped with a counted warning | RM707 |
| C2: diplotype disagreement judged on `conclusion` text | RM708 |
| C3: a `phase` rule skips the `min_count` reachability check | RM709 |

None of the five fixes adds a public name, so D39 asks for no second round.

## RM653 — how it left 0.14

Part 2, a model's call floor (`call_floor` on `meta.csv`), shipped in 0.14.0 with the `meta.csv` rules. Parts 1 and 3 are
placed in 0.16, and the item is open in [ROADMAP.md](../ROADMAP.md#rm653--a-published-classification-model-cannot-state-a-one-versus-rest-fit-the-probability-below-which-it-makes-no-call-or-its-accuracy-per-class).

## RM683 — how it left 0.14

Part 1, an animal module's rsIDs placed through Ensembl's own species, shipped in 0.14.0. Part 2 is placed in 0.16, only by
wrapping sources others publish (D38), and the item is open in [ROADMAP.md](../ROADMAP.md#rm683--a-non-human-modules-enricher-passes-have-no-source-each-pass-is-refused-for-a-non-human-species-where-a-per-species-source-exists); the review round's
S2 to S4 against part 1 are RM699, RM700 and RM701.
