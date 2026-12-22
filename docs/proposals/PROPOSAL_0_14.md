# 0.14: ordered and counted rules on `meta.csv`

**Status: live, opened 2026-12-22 by the pm.** Carries RM587 (Hart 2013's rule tree) and the "any two" half of RM28.
The shape is decided ([D26](../DECISIONS.md)); §7 holds what is still the person's. It is built on the 0.14 branch,
after 0.13 ships. The trial behind it is [RM587_HART_2013](../probes/RM587_HART_2013.md), extended in §5.

## 1. What cannot be said today

1. **Order.** "Step 2 applies only when step 1 named no colour." Hart's eye rules fire independently today, so they hold
   only if every later rule lists the complement of the earlier ones.
2. **A count.** "Any two of these five", or "at least two pathogenic variants in PALB2". The second is one row per pair:
   ClinVar's 1,448 pathogenic or likely pathogenic PALB2 records (the 2026-11-29 snapshot, conflicting ones left out)
   make 1,047,628 pairs, and BRCA1's 3,995 make 7,978,015.
3. **"No rule fired"** as an outcome, apart from "could not be read".

**Already sayable, so not in scope:** "at least one listed pathogenic variant in gene X" is
`variants[gene=PALB2, state=risk]`. It was added to a copy of `reference_examples/hboc_palb2` and validates (2026-12-22).

## 2. The columns

All four are optional, so minor-legal (Principles 3 and 8). They cost full authored price (Principle 9), four cells that
stay empty on every row that is not a rule.

| Column | Type | Says | In the row key |
|---|---|---|---|
| `rule_set` | text | the classifier this row belongs to, e.g. `hart_eye` | yes, omitted when absent |
| `rule_rank` | integer, 1 or more | its place: a rank is read only if every lower rank is false | no |
| `otherwise` | text | the set's outcome label when every rule is false, e.g. `inconclusive` | no |
| `min_count` | integer, 2 or more | how many distinct matched variants must hold, instead of every member | yes, omitted when absent |

- **`rule_set`, not `model`.** `model` already names a coefficient model on `model_terms.csv`, and a scored `meta.csv` row
  binds one through its member. One name for two things is what Principle 5 forbids.
- **`otherwise` is a column because a row cannot carry it.** `members` is required, and Principle 8 forbids making it
  optional before 1.0, so there is no row with nothing to match.
- **The outcome label is the existing `phenotype` column**, required on a `rule_set` row. Several rows give "brown", and a
  reader must know they agree without comparing prose in `conclusion`.
- **`min_count` starts at 2.** One selector already means "at least one", and `min_count=1` over several members would be
  a second spelling of OR, which the grammar refuses because rows are a disjunction.
- **The keys of existing rows do not move**: absent cells are omitted from the key, as `phenotype` has been since 0.12.

**Refused at validate:** `rule_rank` or `otherwise` without `rule_set`; `rule_set` without `rule_rank` or `phenotype`; any
of the four on a scored row (one with `link`); `min_count` with a member outside `variants`; rows of one set that differ in
`sex` or `drug`, or state two different `otherwise` labels.

**Warned:** a `min_count` above the number of distinct variants its members match, which can never hold (one new code,
`meta_count_unreachable`; an error under `strict`).

## 3. What a rule means

Every question has three answers: true, false, unknown. An uncalled site is unknown, never false.

1. **A member** is true if the sample carries a row it matches, unknown if it carries none but a site among them was not
   called, false otherwise.
2. **A row without `min_count`** is true when every member is true, false when any is false, else unknown (as today).
3. **A row with `min_count` = k** pools the variants its members match and counts each distinct variant once. With `t`
   true and `u` unknown: true if `t >= k`, false if `t + u < k`, else unknown.
4. **A set** is read rank by rank, collecting every outcome whose rule is true or unknown. It stops after the first rank
   holding a true rule. If no rank does, `otherwise` joins the collected outcomes.
   - The collected outcomes are all from true rules, or are `otherwise` alone: report them.
   - Any of them rests only on an unknown rule: **withhold**, naming the sites that would settle it.
5. **Two true rules of one rank with different outcomes are both reported**, as a conflict. The format never picks one.

A set with no `otherwise` and no rule true says "no rule fired", never a reassuring outcome.

`just_dna_format.meta` carries steps 3 to 5 as one pure function over the members' truth values, so three consumers do
not each write the unknown case. It takes no genotype and reads no sample.

## 4. The artifact: rule rows get their own parquet

A row stating `rule_set` or `min_count` is written to a new **`meta_rules.parquet`** and left out of `meta.parquet`.

**Why.** just-dna-lite reads `meta.parquet` today and shows each combination whose members all match
(`report_logic.apply_meta_combinations`). A reader that does not know the new columns would:

- show every rank at once: on 4,833 of the 6,561 complete genotypes of §5 that adds an answer the tree does not give;
- read "at least two in PALB2" as "at least one", if the row counted as a combination.

With a separate file an old reader shows nothing for these rows. A missing finding is recoverable; a false one is not.

- `meta_rules.parquet` has `meta.parquet`'s columns, the four new ones, and `authored_row`, the row's place in `meta.csv`.
  `reverse` interleaves the two files by it, so authored order survives (Principle 7).
- A rule row contributes nothing to `meta_resolved.parquet`: its facts are about the combination, never one member.
- A module with no rule row gets no such file, and its `artifact.digest` and `content_signature` are unchanged. The build
  proves this on the reference corpus.

## 5. The trial: Hart 2013 in this shape

Run 2026-12-22 on a throwaway evaluator of §3 against the published tree written directly (Figure 2's reading where it
differs from the text), every site taken as biallelic. Both were written by the pm, so this checks the semantics, not
the paper.

| Measured | Result |
|---|---|
| Rows needed | 13 for eye, 3 for skin (27 with today's tables) |
| Eye, 6,561 complete genotypes | 0 differ from the tree |
| Eye, conflicts the paper leaves open | 1,053 genotypes, both answers reported |
| Eye, 781 combinations of the five eye loci with a no-call | 159 reported, 622 withheld |
| Reported answers some completion of the no-calls would change | 0 |
| Withheld though every completion agrees | 0 |
| The same, reading a no-call as false | 366 of 781 report an answer the data does not settle |

**What rank cannot hold.** Hart's skin rules are only partly ordered: "light" outranks "not dark", and "not light" is
ordered against neither. In one set, "not light" at rank 2 is wrong on 81 genotypes (it hides beside "light"), and at
rank 1 on 1,098. **So skin is two sets**, `hart_skin_light` (light, then not dark) and `hart_skin_dark` (not light),
which together match on all 6,561. The first set's `otherwise` must then read "no light-skin rule applies" and not
"inconclusive", since on 1,008 genotypes the second set does answer. The author's guide states the rule: **outcomes the
source does not order go in separate sets.**

**Still true of the trial's other findings:** each named genotype needs its `variants.csv` row; the licence is unsettled
(commercial use unknown); per-step error rates have no column, and stay in the README.

## 6. "At least two in gene X", and what it does not say

`variants[gene=PALB2, state=risk]` with `min_count=2` counts **listed variants, not gene copies**.

- It cannot tell two hits on one copy from one on each. The `conclusion` must say so, and the guide gives the wording.
- One variant on both copies counts once, though both copies are hit.
- **A homozygote may match nothing at all.** All 344 `state=risk` rows of the two ClinVar-drafted examples (16 in
  `hboc_palb2`, 328 in `pathogenic_clinvar`) state the heterozygous genotype, so a person with two copies carries none of
  them. That is already true of a plain `variants[gene=PALB2, state=risk]` member. An author writes the homozygous rows, or
  uses §7's `phase`, which counts alleles.
- A variant the module does not list is never counted. Naming a new variant's effect on a gene needs an annotator run on
  the sample, which is the consumer's; the format holds no such rule in 0.14.
- "No pathogenic variant in this gene" is not sayable, and there is no `max_count`: the list is never complete, so the
  sentence would reassure falsely.

## 7. Open for the person

**Does 0.14 also add a phase condition, so a row can say "in trans" (on different gene copies)?**

- **a. Yes: a fifth column `phase`, whose one value is `trans`.** It says what recessive disease actually turns on.
  Drawback: most short-read files are unphased, so it often answers "unknown", and each consumer must read phase sets.
- **b. No: count only.** Drawback: every "two variants" finding stays "possibly both copies", and RM28's own case stays open.
- **The pm's default: a.** RM28 once refused a `requires_phase` column, because a diplotype row already implies its
  phase. A gene-wide selector names no haplotypes, so that reason does not reach it. Asked on the desk.

**The trial (2026-12-22, a throwaway evaluator; rows from the shipped examples, sample states made up).** It passes, with one
condition: **a `trans` row counts alleles, never matching genotype rows**, because of §6's homozygote.

- The counted allele is the genotype's one non-reference allele, read from the resolution. That names one allele on 331 of
  the 344 rows. The other 13 read as two opposite events (RM449), so they count as unknown. The compiler writes the
  allele into `meta_rules.parquet`; `effect_allele` is empty on all 344.
- True: opposite copies in one phase block, or one variant on both copies. False: the same copy, or a single hit with the
  other sites called. Unknown: unphased, two separate phase blocks, or an uncalled site that could be the second hit.
- `phase` needs `min_count=2` and members that all fall in one gene; anything else is refused.
- HFE sets the limit. H63D on both copies satisfies "two in trans", and the shipped example calls it no established cause.
  So the selector must name only variants that are each enough on their own, and a gene with a known mild one keeps
  its `diplotypes.csv` rows.

**RM28 closes when this ships** (the pm, 2026-12-22). What would remain, "no pathogenic variant in gene X", is refused for §6's
reason and goes into the FAQ. It would otherwise wait on nothing that has a date.

## 8. Build and tests

One lane, in this order: model and refusals (format), the evaluator (format), expansion and the new parquet (compiler),
`reverse`, then the Hart example and the docs (SCHEMAS, COMPILER, TABLES, REFERENCE_EXAMPLES).

1. Each refusal of §2 with its own message, and every one of them raised by `validate` as by `compile`.
2. Hart as a reference example: compiles under `--strict`; `compile → reverse → compile` is a fixed point; the
   evaluator agrees with the directly written tree on every complete genotype and is sound on every no-call.
3. Rule rows mixed between ordinary rows of `meta.csv` come back in authored order.
4. No rule row reaches `meta.parquet` or `meta_resolved.parquet`; the reference corpus keeps both of its digests.
5. `min_count` counts a variant matched by two members once, and one expanded onto two loci once.

**For INTEGRATION_0_14:** the new file, the new warning code, four new fields on a model that forbids unknown ones (an
older spec reader refuses the module), and the evaluator each consumer calls. just-dna-lite has the work: it is the
consumer that renders combinations.

## 9. Refused, so it is not proposed again

- **A rules table**: one referencing table (D26). It is worth reopening when a scored interaction term is asked for.
- **`COUNT(…)` in the member grammar**: the same count, at the price of every parser.
- **Negation, or `unless=`**: rank says it for a closed set, and nothing may say it for an open one.
- **Rule rows in `meta.parquet` with a marker column**: an old reader does not know the marker (§4).
- **Choosing between conflicting rules of one rank**: the source left it open.
