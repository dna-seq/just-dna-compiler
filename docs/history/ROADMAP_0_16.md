# Roadmap — 0.16 (closed)

**Closed on 2027-01-01, when 0.16.0 was cut.** Its row's 42 items shipped, with three more in part (RM653's part 3,
RM751's `haplotypes.csv` half and RM771's first two parts, all three still open), after two review rounds (on 89b727aa, then
on 4a077ce1) and a last read of RM808's two passes. Round 1's sixteen fixes were built into the release; round 2 took RM674
out for 0.17 and RM785 with it, and the classes placed later are in 0.17, 0.18 or parked. The file's other minors moved
to [ROADMAP_0_17.md](../ROADMAP_0_17.md).

**What this file is.** The open minors' scope: what 0.16 builds (an even minor, features and the maintainer's
decisions), and the methylation minor, undated. Each item states why it is here. The file is named for the release that
will decide its contents, as [ROADMAP_0_15.md](ROADMAP_0_15.md) was; the 0.16 cut moves it to `docs/history/`
and opens the next one with what is left. Opened at the 0.15.0 cut (2026-12-27) from ROADMAP_0_15.md's open blocks;
0.15's shipped items are in [ROADMAP_HISTORY.md](../ROADMAP_HISTORY.md) § The 0.15 minor.

| Minor | Theme | Items |
|---|---|---|
| **0.16** (the even minor after 0.15) | features | Placed in 0.16 as RM_TOC records each: RM648, RM653 parts 1 and 3, RM660, RM670, RM731, RM732 part 2 (RM674 left on 2026-12-30, by review round 2, for 0.17); 0.15's review rounds' placements, RM741 to RM746, RM747's insertion half, RM748, RM750, and RM755, RM723's residual (the pm, 2026-12-26 and 2026-12-27; the rounds are in [history/ROADMAP_0_15.md](ROADMAP_0_15.md)). RM751's `haplotypes.csv` half and RM752's part 2, a match threshold of 0.6 for duplications (both RM688's residuals, sized by the pm 2026-12-27; RM751's copy-number half is parked with RM65, RM752's trial is in, [probes/SV_EXTENT_THRESHOLDS.md](../probes/SV_EXTENT_THRESHOLDS.md), and its fixtures are a patch). RM757, a constant on an additive score model (sized by the pm 2026-12-28; just-prs's reader ships before any module uses it). RM763, facts about a condition, designed with RM648, and RM764, a warning for a logo that is not an image (both sized by the pm 2026-12-28). RM767, supplements read from PMC's open store, and with it RM670, now a reader for Word files alone (both measured 2026-12-28). RM768, an unreadable logo refused by both commands, and RM770, a workbook's XML read as safely as a Word file's (residuals of 0.16's first wave, sized by the pm 2026-12-29). RM771's first two parts, two units and a range without a middle value; the rest of it parked (sized by the pm 2026-12-29). Two more kinds of condition figure, `period_prevalence` and `age_at_diagnosis`, a residual of RM763 (sized by the pm 2026-12-29). RM774, supplements read inside one level of archive (sized by the pm 2026-12-29). **The ancestry half (D42): RM761**, an ancestry panel as a module, read by just-vcf 0.4.0 (out at the cut if that scope has not taken it), and **RM762**, its PCA half with the reference people, decided 2026-12-29 (D43); design in [PROPOSAL_0_16](../proposals/PROPOSAL_0_16.md) |
| **methylation** | after 0.10, undated until the PacBio samples are in hand | RM317–RM319, RM433, RM56, RM65, RM66 |

Everything here is **additive under Principles 3/4/8**; an item waiting on a version belongs in
[ROADMAP_1_0.md](../ROADMAP_1_0.md). The 0.15 minor's own record (its scope, its preview and both review rounds' placements) is the closed
[history/ROADMAP_0_15.md](ROADMAP_0_15.md).

**Three of these are not work at all.** RM84's own half shipped in the 0.6 PT2 batch, and only the consumer's
discovery half is open. RM67 is a documented divergence, numbered so it stays findable and does not get re-probed. The
Gherkin corpus (RM149) is **frozen**; its entry says why. All three stay here, so that a reader meets the reasoning
instead of re-deriving it.

Indexed in [RM_TOC.md](../RM_TOC.md), which is the complete list and the place to look an item up.

---

---

# 0.16's scope

**The survey's first candidate is decided, and its shape changed (2026-12-28).** The person chose to carry an ancestry
detector's reference panel in a module ([D42](../DECISIONS.md)), and the trial showed `frequencies.csv` cannot hold one. So
it is tables of its own, RM761, and the survey's precondition, `dataset` in `FrequencyRow`'s key, is **not** in 0.16:
[PROPOSAL_0_16](../proposals/PROPOSAL_0_16.md) § 1. The other three candidates, sorted on 2026-12-29:

- **AlphaMissense** (RM23): **not in 0.16**, by default on 2026-12-31 ([D44](../DECISIONS.md)). It was asked again by itself ([desk #1455](https://github.com/fogbank-isles/desk/issues/1455)), since [desk #1383](https://github.com/fogbank-isles/desk/issues/1383)
  was closed with only its first item answered. Default no, 2026-12-31.
- **Haplogroups**: not asked again. The person's answer to item 1 ("in just-vcf we have a population detector") says what
  "ancestry" meant.
- **EVA**, RM683 part 2's only candidate source, left 0.16 on 2026-12-30 by that question's stated default. It is read
  again at 0.18's scoping. When it is built, it is asked only for an rsID Ensembl does not list, so the two never disagree; that makes it a
  scheduling matter and no question for the person.

The paragraph below is the
state before that answer.

**The source survey is in, and the theme is open.** The maintainer asked on 2026-12-27 for a survey of genomics and
ancestry sources worth adding by API; it is [probes/SOURCE_SURVEY_0_16.md](../probes/SOURCE_SURVEY_0_16.md), and it
ranks three candidates (gnomAD's local-ancestry and 1000 Genomes sub-population axes, already in the API we call;
AlphaMissense under RM23, whose licence record the survey found wrong; EVA under RM683 part 2), names one
precondition (`FrequencyRow`'s key has no `dataset`, so a second producer overwrites gnomAD) and refuses eleven
sources with the reason each. **Nothing from it is filed: the maintainer picks**, and the items follow the pick.
Until then 0.16 holds the residue below.

An even minor: features and the maintainer's decisions (RELEASE_CYCLE.md § Tic/tac). The table's **0.16** row lists
the items placed in it, each with its entry in [ROADMAP.md](../ROADMAP.md); the pm scopes the minor and the lead opens its
branch.

**The build may start (the pm, 2026-12-28).** Every item in the row is decided except these, which are not built yet:

- RM762 is decided (D43, 2026-12-29); designed in PROPOSAL_0_16 § 5, and may be built after RM761, whose groups table it shares.
- RM683 part 2 is not in 0.16: its default applied on 2026-12-30 (EVA, above).

The nine patches placed after 0.15.0 and in neither 0.15.1 nor 0.15.2 (RM733 to RM740, RM749; cut in 0.15.3) were suggested to the lead as
0.15.3 on `main`, before 0.16 merges much. RM648 and RM763 are designed
together in [PROPOSAL_0_16](../proposals/PROPOSAL_0_16.md) § 8 and may be built. Where an entry leaves a choice open, its recommended candidate is taken.

**The first wave's residuals (the pm, 2026-12-29)**; the entries are in ROADMAP.md on the `0.16` branch:

- **RM768 in 0.16, not a patch.** `provenance.json` has a code for a file that cannot be read and a logo has none, so the refusal needs a
  new one, `logo_unreadable`. It goes in `ancillary_errors`, beside RM764's check of the logo's first bytes.
- **RM770 in 0.16.** RM767 makes far more downloaded files reach this reader, and the safe parser is already there. Without it, whether an entity
  expands depends on whether `defusedxml` happens to be installed.
- **RM769 parked**, until a module that states another species carries a verification record made while it read as human. An author can
  do that today, and no published module is of another species. When it unparks, RM741's warning code is reused if it can name a check.

**RM772, parked (the pm, 2026-12-29)**, until a non-human deletion is found placed with a REF that differs from the assembly past its anchor base, or that
reader is changed for another reason. Measured the same day on Ensembl's own data: 1,467 deletions from 12 regions of mouse, dog, cow, pig, rat and chicken,
each one's reference allele compared with the assembly over its whole length, and none differs (`/data/just-dna-repro/rm772/compare.py`). The check would
cost one more request per locus to find what did not occur once.

**RM653's two open parts (the pm, 2026-12-29)**, on the lead's question:

- **Part 1, a one-versus-rest link, leaves 0.16: parked** until somebody wants to carry a published model that is fitted one-versus-rest and
  prints every intercept. No model in hand is one. The skin model that prompted it is a single multinomial regression over five classes, and only the
  separate betas its Table 2 prints are one-versus-rest ([the example's README](../../reference_examples/hirisplex/README.md)); the person
  dropped it on 2026-12-19 (D21). How five probabilities become one call is then read off the real model, not guessed.
- **Part 3, accuracy per class, in 0.16**, in `score_references.csv` and not in a table of its own: the curators asked for it there (S251), and the row already has the cohort
  and the citation an accuracy needs. A column on `meta.csv`'s outcome row was the other candidate; it has no cohort, so a second one would not fit.
  - An optional `phenotype`, in the key, named as in `model_terms.csv`, and the `statistic` member `auc`: how well the probability of that class
    separates its people from everybody else in the cohort. `value` is then in [0, 1] and not in score units, which its description says; no `level`.
  - A `multinomial_logit` model may have `auc` rows and no other statistic, each naming one of its classes. An `identity` model's `auc` names no class.
    `phenotype` beside `mean`, `sd` or `quantile` is refused.
  - The refusal of models with terms on X, Y or MT is about the scale of a score, so `auc` rows alone do not trigger it. An `auc` on a bound score whose terms the
    module alters is withheld with the other references, since it was measured on the published score.
  - `reference_examples/hirisplex` gets rows only for the 2014 refit it carries, once those figures are read in the paper; until then the tests use made-up ones.

## The review round of 0.16 (round 1, on 89b727aa), as the pm placed it

Four reports, one surface each; this section grows as each lands. The reviewers' texts are the lead's. What holds the cut is
RELEASE_CYCLE § Minors, step 5.

### Traits (2026-12-30)

**Before the cut:**

| Class | Ruling |
|---|---|
| T1: an age row with no central figure must still name a `statistic` | Blocks: a requirement cannot be loosened after the release, and the author is made to state a median nobody reported. `statistic` is required when an age kind has a `value`, optional on an age row without one, refused on every other kind. The design's own line caused it and is corrected (PROPOSAL_0_16 § 8) |
| T2: a spec with its own `heritability.csv` or `condition_facts.csv` is refused | Blocks, documentation only; the refusal is right. It is not rare: just-dna-curation at 9c42819d has 21 modules with a `heritability.csv` of its own columns, and 0.16's model refuses all 247 rows. The note's entry, the line on what a 0.15 compiler does, COMPILER.md's example and the test over the new names, as proposed. The curators are told before the cut |
| T3.1: `trait_match` beside an empty `trait` | Refused for `close`, `broader` and `narrower`, which contradict an empty `trait` (the section itself). `same` stays legal: it is redundant and true, and a refusal could not be withdrawn later. So not the mutual pair the report proposes |
| T3.2: `withheld` with no source and no citation | Refused: the member means that a source hid the count, so there is a source to name |
| T4: `trait_category_unused` on a module where no table has a `category` column | Into 0.16, which introduced it: the advice cannot be followed. The check is withheld there, as proposed |
| T5, the seven new columns: `-0.0` does not survive the round trip | Blocks as a round-trip loss 0.16 introduces, and folding it after the release would move a published signature. `canonical_double` on the seven |
| T7.4: members defined only in the proposal | The definitions go into SCHEMAS.md, TABLES.md and the field descriptions: a member's meaning is contract at the release |

**0.17, one item per class:** T3.3 as a warning (a `period_prevalence` with no `population`); T5's other half, a walk asserting that every
authored float field folds `-0.0`, with `weight`; T6, one readable-file check for every ancillary file; T7.2, the duplicate message that
speaks of units when two intervals are the cause (the refusal stays, one age has one row); T7.3, the companion
`scaffold` does not offer, `sv_extents.csv` with it. **0.18:** T7.1, a column saying what a heritability range is, a feature and legal later.

### Ancestry (2026-12-30)

**Before the cut:**

| Class | Ruling |
|---|---|
| A: a panel site accepts an `alt` no panel can mean | Blocks: refusing it later would refuse published modules. In both site tables `ref` and `alt` are plain bases, and they differ once both are in their key form; anything else is refused in both modes. The rule says what is allowed, so a symbolic type added to the grammar later is refused too. Insertions and deletions spelled in bases stay legal. One new code, `ancestry_site_allele`: `ancestry_marker_shape` has another remedy (give counts or frequencies) |
| B: `ancestry_axes.correction` does not say what a reader does with it | Blocks, text only; the column stays. **A reader multiplies the coordinate of the genome being placed, on that axis, by it. It is never applied to a group's centroid or to a reference person's position**, and it has nothing to do with `singular_value`, which turns a person's `axis_values` into a position. Empty means none is published, so nothing is multiplied. The convention is read from its one reader, just-vcf's port of Privé's method (`ancestry/prive.py`, `_solve`, at c1c290d); of the panels in hand only Privé's has one, sixteen numbers from 1 to 1.443. Into the field description, SCHEMAS.md and CONSUMING.md |

`scripts/build-ancestry-example.py`'s hardcoded snapshot path is the lead's, on the branch.

**0.17:** the duplicate-key message of a panel's companion tables quotes whole messages as its examples. **Nothing filed** for a marker row whose
members are all unknown: SCHEMAS.md documents it, it is a true statement, and a refusal could not be added in 0.17.

### Species, alleles and structural variants (2026-12-30)

**Before the cut:** the first three are losses 0.16 brings to a module 0.15.3 handles, each run on both versions by the reviewer.

| Class | Ruling |
|---|---|
| S1 (RM747): one `judged_coordinate` is bound to the ALT list of whichever row came first | Blocks. In the compiler, a row that states no ALT claims only its coordinate, so a bound record at that coordinate answers it. In the enricher, every distinct ALT list under the key is judged, and the record binds, from the lists judged `same_event`, only the alleles that agree when judged alone; a list judged otherwise is left out, so its row keeps its contradiction. A row is answered when it shares a bound allele. (Corrected 2026-12-30 while RM783 was built: the first ruling bound whole lists and accepted any part of one, so `GG,A` let a row stating only `A` through.) A scoring term's `alts` are judged as a claim too. The bare coordinate is recorded only when no row states an ALT, which closes the reverse order too. The tests run both orders, and `variants.csv` beside each positional table |
| S2 (RM751): an extent described by both tables loses its key and place | Blocks, with a smaller repair than the report's. **When a `variants.csv` row is described, the three cells come from `variants.csv` alone, by 0.15's rule; a haplotype's are used only when no variant row is.** So adding a haplotype row never changes them, a haplotype at another place included. A `haplotypes.parquet` reader joins on `variant_chrom`, `variant_start` and the allele, never on `variant_key`: CONSUMING.md and INTEGRATION_0_16 say so. The test that pins the null changes |
| S2's second half: two extent rows for one haplotype allele are now refused | Documented in INTEGRATION_0_16, not changed: they state two tolerances for one allele |
| S3 (RM674): a locus is split before it is asked whether it hosts the genotype | **Overtaken by round 2: RM674 and this repair (RM785) leave 0.16.** As first ruled: blocks. Hosting is asked of the whole locus, then it is split. Called ALTs that fall in two pieces keep the locus whole (RM270's rule), and an exact spelling is preferred to a witnessed sibling, which also closes the homozygous case 0.15.3 already had. The guard is the proposed one: every called allele is the `ref` or an ALT of a written locus. Its third instance is a sentence in INTEGRATION_0_16. **Added 2026-12-30, found while RM785 was built:** `strict` judged every recorded locus against each row alone, so two genotypes of one rsID at a mirrored site were refused. At a mirrored site, a recorded locus is lost only when a row rejects it and no `variants.csv` row is filled on it; until then the finding is a warning. Every other site keeps 0.15.3's rule: the wider form needed a new way to mint `variant_key`. Enriching an ordinary one-to-many rsID for its first row's genotype only is its own item, parked |
| S5 (RM731): `other_assembly` is counted beside a good placement | Into 0.16: the field is new and its meaning is fixed at the release. It is counted only when no locus survives; the other causes stay as they are |

**0.17, one item per class:** S4 (`dbsnp` in `SOURCE_TAXA`) and S6 (`authored_ident` given as an array).

### Article supplements (2026-12-30)

**Before the cut:**

| Class | Ruling |
|---|---|
| L1 (RM767): an image in PMC's store is left out on its extension alone, and nothing says so | Blocks: 0.16 introduces it, and a quote is published as absent from a file nobody read. As proposed: an image is left out only when the article's JATS body names it as a figure, and `inline-supplementary-material` is read. The open misses this adds are the honest answer |
| L2.1: a worksheet's cells outside its `<dimension>` are lost | Into 0.16, though 0.15.3 has it: `reset_dimensions()` is one call, the result it corrects is a wrong absence, and it removes L4's wide sheet too. It is rare: none of the 132 real workbooks below loses a cell |
| L3 (RM774): a directory entry in a `.tgz` counts as an unread file | Into 0.16, which introduced it: one line, and without it a folder packed the usual way never completes a search |
| L6 (RM767): on Python 3.14 reading a PDF runs an unguarded host script again | Text only: INTEGRATION_0_16 and ENRICHER.md say that a script calling the pass needs the `__main__` guard. INTEGRATION_0_16 also says that the cap of 200 files covers loose files |

**L2's other instances, counted** (the pm, 2026-12-30) in the files of 50 of the 51 cited articles RM767 was measured on, up to 6 MB each: 132
workbooks and 87 PDFs (`/data/just-dna-repro/rm767-review/`). One workbook holds an image and one a chart, none has comments or text in a drawing;
no PDF has an attached file. So those are **0.17**, named as gaps, and a known issue in INTEGRATION_0_16 § 3. **A page with both text
and an image is not made a gap**: 52 of the 87 PDFs have one in their first 60 pages, so most searches would stay open over logos and figures. ENRICHER.md and § 3 say
that a table printed as an image is not read.

**0.17, one item per class:** L2.2 to L2.4, L4 without the wide sheet (one reading budget and one download deadline an article), L5 (a DTD check
that builds no tree, and one helper that opens an archive's member), L7 and L8.

### What follows round 1

**One short second round, the last:** one reviewer reads the merged fixes only, beside the full suite, because S1 and S3 change what `enrich` records. The
known issues go to it first. The cut waits for that, for the consumers' preview, and until after 2026-12-31 03:00 CET, when the curators' notice
goes out ([desk #1533](https://github.com/fogbank-isles/desk/issues/1533)).

## Round 2, the last (2026-12-30, on 4a077ce1): RM674 leaves 0.16

One reviewer read the sixteen merged fixes. Fourteen are clean. RM785 and RM783 are not, each run on 0.15.3 and on 0.16 by the reviewer and again by the lead.

| Class | Ruling |
|---|---|
| 1 (RM785): the ordinary three genotypes of the longer insertion at a mirrored site are refused in every order, where 0.15.3 passes two | **RM674 and RM785 come out of 0.16**, and a mirrored site behaves as in 0.15.3 |
| 3 (RM674): in `pharm_variants.csv` and `haplotypes.csv` a later row is filled on a locus without its allele, with no finding | Closed by the same removal |
| 4 (RM785): a group and its own piece are both filled | Closed by the same removal |
| 2 (RM783): a respelled row with no `alts`, beside a scoring term that states them, reads as never judged and `strict` refuses it | Blocks. If no stated list gave an answer, the row is judged as in 0.15.3 and its bare coordinate recorded. RM806's "no regression" sentence is corrected |
| RM787, unproven: a second rendition of one figure stays unread | One look at a real PMC listing; 0.17 if such pairs exist. It errs on the honest side |

**Why out, and not a fifth pass.** RM674 is low severity, and its own entry says that today's compiled rows are placed right. It changes the verdict at
6,565 real sites, so what it breaks there is not rare. Four passes each fixed the named cases and broke their siblings, and no round would have read a fifth.
Rejected: fixing forward with the pair-and-triple guard. **The cost of leaving it out:** 0.15.3's own defect stays one more release (a homozygous longer
insertion is filled on the deletion), a known issue in INTEGRATION_0_16.

**What proves the removal** is equality with 0.15.3 over the reviewer's sets, which stay in the suite. RM674 returns in 0.17 by the design in [PROPOSAL_0_17](../proposals/PROPOSAL_0_17.md), with that matrix as its acceptance test.

**No third round.** The same reviewer re-runs its scripts on the result and reads those two diffs, beside CI and the full acceptance. Only something worse than 0.15.3 still blocks.

**That last read (2027-01-01, on c09ab773).** The removal is clean: every round-2 script equals 0.15.3. RM808 closed only part of class 2. Of the reviewer's 108 probe cases, 14 compile under `strict` in 0.15.3 and are refused in 0.16:

- **10 block.** The row leaves `alts` blank at a respelled coordinate, and a scoring term of the same rsID gets a verdict at another coordinate key. RM808 gets a second pass, done when these cases equal 0.15.3.
- **4 stay refused (the pm).** A second `variants.csv` row states a wrong ALT at the row's own coordinate. 0.15.3 passed it on the other row's verdict, which is the leak RM747 and RM783 were made to close, and the author can repair it by correcting the cell. This is the one intended difference from 0.15.3. INTEGRATION_0_16 names it, and the suite asserts all four as refused. It holds only for a row that was judged and found to disagree: a row nobody judged is the first case and blocks.

The reviewer then re-runs the probe matrix on the second pass and reads that diff alone.

**The second pass, read (2027-01-01, on 749c180b): the outcomes are right.** The 108 cases differ from 0.15.3 in exactly the four, and wider probes of other tables, two terms and wrong coordinates found nothing. One residue of words: with a scoring term that agrees at another coordinate beside the wrong ALT, the refusal only says to run `enrich --rederive`, which repeats it. It gets one conditional sentence in the message (correct the ALT or the coordinate if re-deriving leaves the refusal), and its three cases are asserted. No verdict changes, so no reviewer reads it again: once the lead shows the 108 outcomes unchanged, the review has passed. Any later finding of that kind, a right outcome with imperfect words, is 0.17's.


## RM653 — how it left 0.16

Part 3, an area under the ROC curve per outcome class (`statistic=auc` with `phenotype` in `score_references.csv`),
shipped in 0.16.0. Part 1, a one-versus-rest link, is parked by the pm until somebody wants to carry a published model
fitted that way, and the item is open in [ROADMAP.md](../ROADMAP.md).

## RM751 — how it left 0.16

The `haplotypes.csv` half, an `sv_extents.csv` row describing a haplotype's symbolic allele, shipped in 0.16.0. The
copy-number half is parked with RM65 until copy-number rows have coordinates, and the item is open in
[ROADMAP.md](../ROADMAP.md).

## RM771 — how it left 0.16

Its first two parts, two units and a reported range with no middle value, shipped in 0.16.0. The rest is parked by the pm
until a reader wants to draw one of the figures left or the curators ask, and the item is open in
[ROADMAP.md](../ROADMAP.md).

## RM674 and RM785 — how they left 0.16

RM674, a mirrored indel site split into its two events, was built and merged, and RM785 fixed it in review round 1. Round 2
found the split could put a row on a locus without its allele, duplicate a fill or make both compile modes refuse a module
0.15.3 accepts, so both were taken out before the cut (the pm, 2026-12-30): 0.16.0 places a mirrored indel as 0.15.3 does,
which `enricher/tests/test_mirror_matrix.py` holds against the `v0.15.3` tag. Both are open in
[ROADMAP.md](../ROADMAP.md), placed in 0.17 with a design first ([PROPOSAL_0_17](../proposals/PROPOSAL_0_17.md)).

