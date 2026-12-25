# 0.14: ordered and counted rules on `meta.csv`, and the minor's build plan

**Status: concluded 2026-12-25, at the 0.14.0 cut; opened 2026-12-22 by the pm.** What shipped is in
[ROADMAP_HISTORY](../ROADMAP_HISTORY.md). Carries RM587 (Hart 2013's rule tree) and the "any two" half of RM28.
The shape is decided ([D26](../DECISIONS.md)); §7 holds what is still the person's. It is built on the 0.14 branch,
opened from 0.13's on 2026-12-23 ([D28](../DECISIONS.md)). §10 is the whole minor's build plan. The trial behind it is [RM587_HART_2013](../probes/RM587_HART_2013.md), extended in §5.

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

## 7. The phase condition (decided yes, 2026-12-23)

**Decided: a** (the person, [desk #940](https://github.com/fogbank-isles/desk/issues/940): "yes, 1"; [D29](../DECISIONS.md)).
**The reading rule below is corrected by [VCF_PHASING](../probes/VCF_PHASING.md) § 2**, which wins where the two differ: hits are
compared by **haplotype name**, never by genotype slot and block. Slot and block misread 5 of 17 notations VCF 4.5
allows, two of them as a false "in trans". So the build adds:

- a pure function in the format that takes parsed calls (allele, haplotype name or none, ploidy) and applies that page's
  five rules, with its 17 cases as the test;
- a refusal of `phase` on MT, and on Y outside the pseudo-autosomal regions, where it can never be true;
- one sentence in TABLES.md: on X, a hemizygous hit is false for "in trans" and needs a row of its own;
- the whole list of pairs that only phase can separate, published beside the warning (RM266, joining 0.14).

The question as it was asked, and its trial:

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

## 10. Addendum, 2026-12-23: the whole minor's build plan

The person, 2026-12-23: "If 0.14 is planned, build it" (D28). This section settles what the items' entries had left to an
interview, so that the build asks nothing. Every default below is **the pm's**, not the person's. Each entry in
[ROADMAP.md](../ROADMAP.md) stays the design; only what it left open is written here.

**The branch.** `0.14` opens from `origin/0.13` and takes 0.13 in as it moves. 0.13's review rounds and cut do not wait
for it. 0.14 cuts after 0.13.

**Charter.** All of it is additive: new optional columns, new derived tables, new lanes, new public names and new closed
members (Principles 3 and 8). Only the `meta.csv` columns cost authored price (Principle 9). RM607's sort is a corrected
derivation, declared as one. Nothing puts a fetch in the format or the compiler (Principle 2).

### Settled in their entries, buildable now

| Item | The one thing to know |
|---|---|
| RM633, RM628, RM583 | as sized. RM628: a same-label rewrite of the Hub's description gets its own `cause` member |
| RM594 with RM592's typed counter | together: two new fields, one row set in INTEGRATION § 1 |
| RM566 repair 2 | the public `iter_interval` |
| RM626 `--packed`, then RM620 | one file (`prs_supplement_draft`), so one after the other |
| RM625 | a whitespace name drops its space (`B (reference)` is written `B(reference)`); aliases joined by a comma stay out |
| RM378 | one code for a row the model rejected, so the summary is never partial. Last of this group: it touches every `errors` site |
| RM533 | ready: RM536 and RM537 shipped in 0.12.0. Spelling C of its entry; the shipped `CTT/CTT` rows are not respelled |
| §§ 2 to 8, the `meta.csv` rules | one lane; `phase` is its last step (§7, decided yes) |
| RM266 | the phase-confusable pairs as data: an optional manifest field keyed by gene, each group complete, the warning unchanged |

### Settled here

**RM551, RM552 and RM574, one seam: a bound Catalog score's input.** The trial RM551 asked for ran on 2026-12-23: the
`jdf1` over EBI's harmonized file and over just-prs's mirror (`just-dna-seq/pgs-catalog`) is equal for all four scores
tried: PGS000001 (77 terms), PGS000007 (3,820, the multi-allelic one), PGS002262 (540) and PGS000028 (86, more than its
stated `variants_number`). EBI refused or dropped connections in all four first runs, and two of the four gave up; the
mirror answered every time.
- **Order:** a local file (RM552), then the local lane, then EBI, then the mirror when EBI could not be asked. EBI goes
  before the mirror because the mirror lags the Catalog. `--offline` reads the first two only.
- **The lane is local only**, with its `unpublished` reason: the terms are per score, and a mirror already exists.
- The record names which source answered, and the mirror's date when it was the mirror. The licence row stays per score,
  from the score's own terms, never from the mirror's card.
- RM574's two limits are parameters with no default.

**RM496 half 2, the supplement search.**
- **Files read:** `.xlsx`, `.csv`, `.tsv`, `.txt` and PDFs with a text layer. Anything else is unread, and named.
- **Dependencies:** an optional extra, `just-dna-enricher[supplements]` (`openpyxl` and a pure-Python PDF reader). Without
  it the pass says that it did not look. This removes the fork over dependency weight, since no one pays who does not ask.
- **Size:** a cap the caller can raise, default 100 MB per article, checked while downloading. Over it is unread, never truncated.
- **Licence:** open-access articles only, as the body is. Files are searched and discarded. Only the verdict is stored,
  under the article's own terms row.
- **`quote_source` stays per article** and gains `supplement`, meaning the body and every supplementary file were
  searched. A miss settles only then. With one file unread, the row stays `fulltext` with `supplementary_files` true, so
  its misses stay unsettled. A quote that was found counts as found in either case.

**RM607, then RM608: the GWAS Catalog lane, then drafting by gene or trait.** The parquet export is the source (decided
2026-12-21). The `P-VALUE (TEXT)` context gets no column. Multi-trait cells are sorted in the online pass too, so
`gwas_effect_signature` moves on tables that have one: a declared corrected derivation. RM608 takes the gene reading
"mapped inside the gene", with the flank and author-reported readings as flags; an exact trait id with no children; and a
row limit that refuses rather than truncates. A haplotype or interaction row is drafted only when every SNP is placeable.

**RM609, summary statistics.** A new derived table, `gwas_summary_stats.csv`, one row per study and variant, filled only
for the module's own variants from studies the author names (`--study GCST…`, repeatable). A study's file is about 500 MB,
so it is streamed and filtered, never kept whole. Each study writes its own `SourceRow`; the orientation is stated per
row; `gwas_effects.csv`'s `standard_error` is not filled from it.

**RM555, the `gtex_eqtl` lane.** Route 2 on GTEx v8 (D19). A reader gets three answers: significant, tested and null, or
untested. Uploading the snapshot needs the pm's sign-off on the built artifact, as any lane does.

**RM647, parts 2 and 3.** The declared `rs` compare, with `_lookup` built from it, and one comment line saying why the
lane is not remote. Its wire text is new, so it gets a line in INTEGRATION for the registry. Part 1, the misread bare
number, is a patch on `main` and does not wait.

### Order

Items in different columns share no main file, by their entries' owners. The lead checks that against the code, and
decides how many run at once.

| Wave | Format and compiler | Drafters | Lanes and passes |
|---|---|---|---|
| 1 | the `meta.csv` rules | RM626, RM620 | RM633, RM628, RM583, RM647 |
| 2 | RM594 with RM592 | RM625, RM533 | RM551 with RM552 and RM574; RM566 |
| 3 | RM609's row model | RM608 (after RM607) | RM607; RM555; RM496 |
| 4 | RM378 | | RM609's pass |

RM607, RM555 and RM551 all register in `CACHE_LANES`, and RM583 adds a field that every lane fills. So RM583 lands before
the three, and each states its sources as it lands.

**RM587's module.** The Hart example ships in `reference_examples/` with the `meta.csv` lane. The paper's licence is not a
clean CC BY, so its rows state the facts of the tree in our own words, and copy no table or figure.

**Joined after the plan, 2026-12-23** (S250 to S253): RM652 in the format column's wave 2, after the `meta.csv` rules;
RM653's part 2, the call floor, inside the `meta.csv` rules; RM656 and RM658 in the lanes column, any wave. Their entries hold what
was decided. All four are additive; RM652 adds a warning code, so it gets a row in INTEGRATION_0_14 § 1.

**If something slips.** An item unbuilt when the rest is ready moves whole to 0.16, and the pm says so here. The first to
go are RM609 and RM496, since nothing waits on them.

## 11. Addendum, 2026-12-23: three departures the `meta.csv` lane's review raised, ruled

The lead asked, the pm ruled (654417674).

1. **`call_floor`: overruled. A blank counts as a value, as it does for `weight_coverage_floor`.** Every outcome row of a
   model states the same floor, or none does; a mix is refused. Two floors on one row must not read a blank two ways, and a
   consumer reading one outcome row with a blank would name that outcome below the floor its sibling row states. The
   price is one repeated number on a handful of rows, on a new column, so nothing published is refused.
2. **A `rule_set` row needs no other finding: kept.** Its required `phenotype` is the finding, the outcome's label.
   `rule_set` stands in `REQUIRED_ANY_OF` as `link` does. A `min_count` row outside a set still needs a finding.
3. **`meta.parquet` carries `call_floor` only when a row states one: kept.** A reader needs the "no such column" branch in
   any case, for every artifact compiled before 0.14, and it means the same: no floor. INTEGRATION_0_14 also says what an
   older reader does with a stated floor: it ignores it and names an outcome below it.

**On § 3, agreed:** `evaluate_rules` withholds when an earlier rank's unknown rule could pre-empt a later conflict. That is
step 4 as written: a collected outcome that rests on an unknown rule withholds the set, conflict or not.

## 12. Addendum, 2026-12-23: species and build, one block of three items

The person's call is D31. RM652 (built, amended), RM666 and RM667 land together or the cut waits for them: none is in the
list of items that slip. Order: RM652's amendments, then RM666 (it extends the same assembly table and the same check in
`validate`), then RM667 (it reads the field; the enricher tier, so its passes may be written beside RM666).

**Charter.** Additive: optional keys, a wider accepted set under builds nothing published declares, two warning codes and
a new `source` member (Principles 3 and 8). RM667's refusal reaches only a module stating a non-human species, which none
published can. Nothing here fetches in the format or the compiler (Principle 2).

**One proof for the block**, a reference example: a dog module with a real published variant on a chromosome above 22. It
validates, compiles, reverses and recompiles to the same digests; `module_species` reads 9615 as stated; and every
human-only pass refuses it.

**The variant (the pm, probed 2026-12-24): `FGF5` C95F, long hair, rs851828354.** `ROS_Cfam_1.0` 32:4533621 G>T, which is
`CanFam3.1` 32:4509367 G>T; both from OMIA 000439-9615. Checked: UCSC's canFam3 reads `TGC` (Cys) at 4509366-4509368, and
Ensembl's ROS_Cfam_1.0 transcript `ENSCAFT00845031580` maps c.290, the middle base of its Cys97 codon, to 4533621. The
residue is 95 on `NP_001041594.1` and 97 on Ensembl's protein, so the row names the first. Author it on `ROS_Cfam_1.0`, the
long-haired genotype `T/T`, citing PMID 16879338 (Housley and Venta 2006) and 19713490 (Cadieu 2009); read each abstract
before wording a conclusion.

**Consumer contract (INTEGRATION_0_14 § 1).** Ask `module_species` for the taxon and its source.
The manifest carries the integer NCBI taxon id in `species` and the assembly in `genome_build`, both at the top level. just-dna-lite's reader
(`species.module_requirement`, 6607b3e) takes text only and looks for `assembly`, so it reads `species: 9615` as human
on GRCh38; run 2026-12-23.

**Stating the species re-opens a closed module (RM652's review, § J).** Adding `species: 9606` to a closed spec edits an
authored file, so the closure drops, as for any edit. That stays: the closure attests bytes. The missing-key warning and
INTEGRATION_0_14's per-consumer list both say to run `close` again afterwards, and that a published module needs no edit
at all, since it already reads as human. Before the cut, in RM652's round 3.
