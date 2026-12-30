# Table prose — the half a model cannot state

**This file is a build input, not a page.** Each `## <name>.csv` section below is spliced above the
generated identity card and column table on that table's reference page, so nothing here is published
twice. `mkdocs.yml`'s `exclude_docs` keeps it off the site and
`schema/tests/test_docs_site_nav.py` asserts that `nav`, `not_in_nav` and `exclude_docs` partition
`docs/`.

**What belongs here, and what does not.** A section says what a *model cannot*: the grain of one row,
which cells a person decides versus a machine fills, why the artifact has the shape it has, and the
symptom when the table is wrong. Columns, types, requiredness and vocabularies are **generated** from
the row model on every build — never restate one here, because a restated column is a column that
drifts, which is why `just-module-creator`'s hand-written dossiers were a release behind by the time
anyone noticed.

**No procedure.** Not "run this, then that" — the authoring workflow is `just-module-creator`'s, and
this repository deliberately carries no authoring document. If a sentence here starts telling somebody
what command to run, it is in the wrong repository.

Sections are required for every **authored** table — everything in `draft.DRAFTABLE` — and allowed for
any other. `compiler/tests/test_table_prose.py` asserts that asymmetry rather than an equality, so a
section for a *derived* table is legal and a missing authored one is not.

**The requirement started at the lead tables and that was the wrong line**, found when a peer session
grepped its task-shaped guides and reported that `studies.csv` and `overrides.csv` appear in neither
theirs nor these — and the overlay is a cell-authorship question, which is the one thing this file is
for. `LEAD_PARQUETS` is about what a consumer reads first; *who writes which cell* is about what a
person writes at all, and those are different sets. `overrides.csv` and `studies.csv` are the two that
fell through.

## variants.csv

**One row is one (locus, genotype) pair** plus the prose conclusion for somebody carrying that call.
It is the only table a consumer joins directly against a VCF genotype, and the only lead table
carrying the general annotation axes — clinical significance, direction, effect size, callability.
Its audience is two-sided, which is why it has more columns than anything else here: an author
decides zygosity and prose, and a consumer's engine matches sample calls row by row.

**The artifact splits it in two, and that asymmetry trips every consumer once.** `weights.parquet`
leaves `gene`, `phenotype`, `category` and the author's lay and table-cell wordings to
`annotations.parquet`. So a gene symbol exists in the artifact **only** in
`annotations.parquet`, and a consumer reading `weights.parquet` alone cannot see one. The two also
disagree on how they store the call: `annotations` keeps the authored `genotype` string while
`weights` keeps the alleles as a list plus a `phased` bool. **The list is in authored order and never
sorted**, so a phased `G|A` and `A|G` stay two calls; sort it and you match a larger set than the
module states (S30). `just_dna_format.alleles.split_genotype` is the split to call rather than rewrite.

**`start` is the 1-based VCF position.** Never subtract one from it. The bound is `ge=0` rather than
`ge=1` because VCF permits POS 0, not because the column is ever interbase — every check and every
minted identity reads it as VCF POS.

**The symptom of getting the identity wrong is a silent miss, not an error.** A row identified only by
`rsid` matches at position level, so it answers for every allele at that locus; a row identified by
`chrom`+`start` without `ref` cannot be checked for a wrong reference base by the compiler at all —
only the enricher, holding a reference, can catch that.

## haplotypes.csv

**One row is one defining variant of one named haplotype** — a junction table, not a description of
the haplotype. Many rows per haplotype, and a variant recurs across many: CYP2D6's rs1065852 is
core-defining in 22 alleles. Nobody should expect one row to describe `*4`.

**A row is its name, variant and allele, and its gene when the gene is stated (0.8).** Fill `gene`.
The UGT1A genes share exons 2–5, so UGT1A1's `*2` and UGT1A6's `*2` can be defined by the same variant
and allele; with both genes stated they are two rows, and with either left empty the compiler refuses
the second as a duplicate, because an empty gene says nothing about which gene the row is not.

**Several bases at one position (0.15).** Older modules sometimes give one haplotype two rows
at the same site, for example CYP2C19 `*2` with A and G at rs3758581. The diplotype ambiguity
check allows either base and warns `haplotype_multiple_bases`. Both rows survive compilation
and reverse. Once every consumer reads `haplotype_open_positions.csv`, replace the two rows
with one open position listing `"A,G"`. Keeping both forms at once is an error.

**A haplotype carries the reference allele at every site of its gene that it does not list.** This
is the PharmVar/CPIC reading, and the compiler's phase-ambiguity check already computes with it: an
unlisted site and a row whose `allele` equals its own `ref` mean the same thing. So a sparse table is
normal. A CPIC-drafted gene lists only each allele's own defining variants, and two of the four
reference examples with this table do exactly that. The rule is closed-world *per module*: "reference"
is about the sites some haplotype of this gene in this module lists, never about sites the module
does not mention. There is no spelling for "unknown at this site". An author who means it has no row
to write, so a haplotype whose definition is incomplete should not be defined here at all.

**A star allele can be used without being defined**, and that is legal. `diplotypes.csv` and
`allele_function.csv` may name an allele this table never defines; the compiler warns only when
`haplotypes.csv` is present at all, and `*1` is exempt. **That exemption is the literal name `*1`, for
every gene, and it only silences that one warning.** Nothing infers a definition for an undefined
`*1`: the phase check skips any diplotype naming a haplotype this table does not define, `*1`
included. So "`*1` is the reference at every site" is the CYP naming convention, not a rule of the
format. A gene whose reference allele has another name (NAT2's is `*4`, and blood groups use names
like `wt`) defines it the way `hfe_compound_het` defines `wt`, with a row per site whose `allele` is
the `ref`. That makes it a haplotype the checks can see, and it clears the used-but-not-defined
warning honestly.

**`requires_callable` lives here** rather than on `diplotypes.csv`, because a row here names a locus,
so a callability claim is about a position the row actually states.

**"Either base fits here" is not a row of this table (0.14).** It is a row of
`haplotype_open_positions.csv`, below. Writing one of the two bases here is wrong: CYP2C19 `*2` with
`rs3758581 G` stops matching every person carrying A there.

## haplotype_open_positions.csv

**One row is one position a named haplotype leaves open**: any base in `allowed` fits there, or no call.
It sits beside `haplotypes.csv` and is the second half of a haplotype's definition, so the row's name,
gene and position read exactly as they do there. A base outside `allowed` still rules the haplotype out,
so an open position is a smaller constraint, not none.

**The source said it, and the drafter writes it.** CPIC writes an IUPAC code where a star allele is
consistent with either base (53 positions in 21 haplotypes of five genes, read on 2026-12-24). The CPIC
drafter decodes the code into its plain bases and writes the row; an author rarely types one. A code
letter in `allowed` is refused with the bases it stands for, so the cell a reader compares never holds
one. Two of CPIC's 53 have no rsID and go by `chrom` and `start`.

**A position is defining or open for a haplotype, never both.** A `haplotypes.csv` row requires one base
and a row here lets several fit, so the compiler refuses the pair. A haplotype given open positions that
`haplotypes.csv` does not define is warned about, as an allele used but not defined is.

**The symptom of leaving it out** is the bug this table exists for: a matcher reads an unlisted site as
the reference base, so "either base" is published as "the reference base" and a carrier of the other one
goes uncalled. A reader that does not read this table keeps that answer, which is today's, as long as
`haplotypes.csv` keeps its rows. To take an open row an author deletes every defining row the haplotype
has at that position (a position is defining or open, never both), and that reader then sees nothing
there and reads the reference base, so its answer changes. Where the module stated either base as two
lines, one per base, it gets worse: the reader rules out a carrier of the other base it used to call.
Publish a module that made either deletion only once its consumers read this table.

## allele_function.csv

**One row is one allele-unit** — the canonical star-string is the identity and the required key.
Everything beside it is a parsed convenience of the *cis* unit: `copy_number`, `sv_type`,
`hybrid_orientation`. When a convenience column and the star-string disagree, **the star-string is
truth**; the others exist so a consumer need not re-parse it.

`suballele` is optional extra precision (Aldy's `Minor`, e.g. `1.001`) and never replaces the core
star. A consumer keyed on the suballele silently misses every row that carries only the core.

**An HLA allele lives here too, and its name is a grammar (0.8).** HLA-DRB1\*15:01 is a typed allele,
not a set of defining variants, so it is an `allele_function.csv` row with `gene` `HLA-DRB1` and
`allele` `*15:01`, never a `haplotypes.csv` definition: a tag SNP is an ancestry-dependent proxy, and
writing it as a definition would be a false claim. Where `gene` starts with `HLA-`, the name must be
IPD-IMGT/HLA's: `*`, then two to four colon-separated numeric fields, then an optional expression
suffix. The field count is the resolution the name states, so `*15` and the old colon-less `*1501`
are refused rather than guessed at. The symptom of the wrong spelling is a refusal naming the shape,
never a row that silently joins nothing.

## diplotypes.csv

**One row is one haplotype pair → one phenotype**, and the pair is canonicalised (`haplotype_a <=
haplotype_b`) so a lookup is order-independent. Several rows per pair are legal — a pleiotropic
diplotype affecting several traits is several rows, not one row with a list.
The author can give that pair's finding a lay explanation or a short table label.

**There is deliberately no `requires_callable` column, and the absence is the decision.** A diplotype
names a *pair*, not a locus, so the column could only mean "the variants defining these two
haplotypes were callable" — a fact about `haplotypes.csv` rows, restated one table over, free to drift
the moment a definition is edited. One concept, one home. `extra="forbid"` is what enforces it, so
adding the column by hand is a compile error rather than a silent second source of truth.

**`negatives` and `category` are the `variants.csv` columns, carried over (0.8).** A scored diplotype is
often the finding a module exists for (APOE ε is scored once, as a pair, never as two SNP rows), so it
needs the trade-off and the report group a variant row can state. The symptom of the old shape was a
headline row whose trade-off lived only in the README. `category` is free text here as there; the
same word in both tables means the same group.

## pharm_variants.csv

**One row is (variant, drug, genotype) → response**, at a PharmGKB evidence level. It is a distinct
table rather than columns on `variants.csv` so that a module carrying no drug annotations carries no
drug columns — one CSV, one concern.
A lay or concise wording describes the response to this drug for this genotype.

**`genotype` is part of the identity, not decoration.** PharmGKB publishes a clinical annotation *per
genotype*: a summary names variant and drug, and the child rows give one annotation per call, usually
three. They are not variations on one finding — they are distinct and sometimes opposed ones, so
collapsing them to the variant loses the direction of the effect.

**`evidence_level` is PharmGKB's axis and `recommendation_strength` is CPIC's.** They are not two
spellings of confidence and must not be filled from one another.

## pgs.csv

**One row is one curated PGS Catalog entry** — the accession and the trait, not the weights. The
scoring file itself is deliberately not authored here: a polygenic score's variant weights are a
data file, and carrying them as an authored table is tracked separately rather than assumed.

**This table reaches no gate, and `research_tier` is not a licence axis.** Its two members are a
*calibration* judgement — `research_only` pins as data that a score yields a within-reference
Z/percentile, never an ancestry-calibrated absolute risk, and `calibrated` says the opposite — so
`research_only` is about what the number means, not about who may use it. Nothing in `pgs.csv`
changes what compiles. The paragraph here said the reverse until 2026-09-13, and an author who had
read it believed the accession carried its restriction to the gate by itself, so an empty licence
ledger read as *nothing restrictive here* rather than as *nobody declared anything* (S101).

What the table does owe is a licence row. The Catalog publishes `license` **per score record** and it
varies, so a score whose record restricts use needs its own row in
[`licensing.csv`](#licensingcsv) — and that row is what the gate reads, keyed on that file and
nothing else.

## model_terms.csv

**One row is one term of a model equation.** For a local additive score, copy the coefficient per copy
of the allele the paper counted. If the paper starts the sum above or below zero, give that value
its own `covariate=constant` row beside the loci and leave `phenotype` empty. Omit the row for
a zero start. A Catalog binding cannot take a constant.
For a multinomial model, keep each term with its class equation,
including that class’s constant. The outcome rows live in `meta.csv`. The consumer counts the alleles
and evaluates the equations. For a Catalog binding, rows here are edits to the published base.

A supplement drafter can transcribe the numbers. A person still decides a counted allele when the paper’s
strand is ambiguous. In the CAD example the curator filled the stubs from evidence about the table as a
whole. The compiler can fill an rsID-only term’s coordinate and reference base from the injected placement.
It keeps the authored identity for reverse and warns about biallelic strand ambiguity without a stated
effect-allele frequency.

## catalog_score_terms.csv

One row is one counted allele at one placed locus of one Catalog score on the module’s assembly.
An unplaced term uses its rsID. Two distinct counted alleles at one locus are two contributions to the
sum. Collapsing by position loses one. Repeating the same counted allele there refuses the score.

The enricher materializes the harmonized file, including its zero weights. In the CAD example this
preserves terms the supplement drafter dropped. Keep corrections in `model_terms.csv` so the Catalog
base can be fingerprinted before the edits and recovered on reverse. A binding needs its base to compile.

## score_references.csv

**One row is one published statistic for a model in a reference population.** Since 0.16 you can
record the paper’s area under the ROC curve (`auc`). For a multinomial model, give one row per measured class.
Use the class name from `meta.csv` even for the class with empty `versus`. Compare that class with
all the others together. Leave the class empty for an identity score. An AUC takes no quantile level.

For a local or bound identity model, copy the paper’s
statistics for its ancestry and cohort together so the consumer can place a complete score on the same
scale. Keep a mean with its SD and check that quantiles rise or stay level as their probabilities increase.
The paper’s mean and quantiles already include the starting value. It leaves the SD unchanged.
This table alone cannot lead a module.
Write `multi` in `ancestry` for a cohort pooled over several superpopulations (since 0.16); `cohort` names it.
An empty `ancestry` means the ancestry of the reference population is unstated. In a module written before 0.16 it can also be
a pooled cohort, which had no member then. A reader must not read `multi` or an empty cell as matching any one person's ancestry.
For a model with a placed X, Y or mitochondrial term, the table lacks the sex and dosage coding needed to
interpret its published distribution. An AUC alone is allowed because it is independent of score units.

Published statistics describe the score the paper evaluated. When an edit alters a bound score,
the compiler withholds those statistics from the consumer’s usable references and preserves the authored
rows for reverse. An analytic reference computed from allele frequencies goes in a separate parquet.
Neither kind supplies an absolute risk. See the [compiler reference](COMPILER.md#the-compile-pipeline).

## activity_phenotype.csv

**One row is one activity-score band → one metabolizer phenotype, per gene** (CYP2D6 PM/IM/NM/UM).
The score itself is the *consumer's* call — Σ activity × copies across the diplotype — and this table
only bins it. Nothing here computes a score, and a module that looks like it does is misread.
The author can explain the phenotype for a lay reader or give the band a brief table entry.

Bounds are inclusive and a shared endpoint belongs to the **higher** bin under continuous tiling, so
two adjacent bands may legitimately name the same number.

## copynumbers.csv

**One row is one whole-gene dosage band → one phenotype** (SMN1 in SMA). A sharp dosage is
`measure_min == measure_max` — zero copies is `[0, 0]`, not a null — and an open top end is
`measure_min=3, measure_max=None` for "3 or more".
Lay and concise wordings describe the phenotype at that dosage.

**The modifier locus is named columns, never a tuple.** An SMN1 phenotype depends on SMN2's copy
number, so `modifier_gene` plus a modifier dosage express a second locus read in context; the gene and
its dosage are set together or both left null.

**The modifier dosage has two spellings and one meaning.** `modifier_copy_number` is the float column;
`modifier_cn` is the original `int`, deprecated and removed at 1.0. VCF 4.4 §7.2 redefined `CN` to
admit non-integer copy numbers, so an `int` cannot hold a real modifier dosage — and retyping a column
is major-only, which is exactly what the companion column exists to avoid. Everything reads the
coalesced value, `_KEY_FIELDS` included, so filling both with different numbers is the one way to make
this table lie.

## repeat_alleles.csv

**One row is one repeat-count band for one (gene, motif)** — and the motif is part of the identity. A
count is only comparable within the motif definition that produced it, so a row that omits the unit is
not a looser row, it is an unusable one.
A lay explanation or a table label applies to that same repeat-count band.

The count is the consumer's call (ExpansionHunter, adVNTR, a span genotyper) and the caller **must**
state the motif it counted. The symptom of a mismatch is a plausible wrong answer rather than a miss:
a count against a different unit length bins cleanly into the wrong band.

## gwas_summary_stats.csv

One row records a study's test of a module variant in the allele orientation the harmonised file
reports. A study can test several allele pairs at one rsID. It can also report a null result,
so there may be no curated association in `gwas_effects.csv` to attach the test to.

A person decides no cells here. If a value disagrees with the study file, check the allele order
and replace the injected table from that file. A sign that appears reversed against the curated
association can mean the two files measure opposite alleles. A warning about an unmatched key
means the test cannot join to a module variant.

## gene_validity.csv

One row carries one source assertion about a gene and disease. Read the submitter and assertion ID
alongside the classification. STRchive, for example, publishes three HOXA13 loci for the same
disease. Each locus has its own ID. STRchive's `Provisional` means it has yet to curate that
locus. A word the enricher cannot interpret survives in `classification_raw`.

## heteroplasmy.csv

**One row is one mtDNA allele-fraction band, keyed on gene, reference sequence, tissue — and the
variant.** Every part of that key earned its place by breaking something without it.
Lay and concise wordings retain the tissue and allele-fraction context of the detailed claim.

The **reference sequence** is in the key because rCRS/`NC_012920` and the legacy `NC_001807` disagree
on position, and `genome_build` does not disambiguate them. The **variant identity** is in the key
because one mitochondrial gene carries several pathogenic variants with genuinely different
thresholds — MT-TL1 has m.3243A>G and others, and binning them together is not conservative, it is
wrong in both directions.

**Tissue is optional and load-bearing, which is the uncomfortable combination.** Heteroplasmy bins are
tissue-conditional: a blood-derived fraction systematically under-represents the burden in affected
tissue, and the penetrance threshold itself shifts, so the *same* fraction bins to different
phenotypes across tissues. A heteroplasmy table with no tissue context is quietly unsafe — it will
compile, and a consumer cannot tell which tissue its bins assume. State it.

## studies.csv

**One row is one (rsid, pmid) evidence link.** Not a description of a study — a link between a variant
and a paper, so one study supporting five variants is five rows, and a variant with three citations is
three.

**Grounding evidence is mandatory, and that is the point of the table.** A binning table that states
thresholds with no study rows behind them warns in *both* modes, strict and best-effort: a bin boundary
is a claim about the world and an unsourced one is the kind this format refuses to publish quietly.

**A row cites when its claim is finer-grained than this table's key.** `studies.csv` is keyed on
`(rsid, pmid)`, so when a claim is per-bin or per-genotype rather than per-variant, the citation lives
on the claiming row and this table describes the study instead. The two are not alternatives; asking
which one a citation belongs in is asking how specific the claim is.

**A work PubMed does not index is cited as `pmid` = `NONE`, with its DOI in `doi`.** Never the DOI in
`pmid`: its digits read as PubMed ids, so `10.1101/2025.03.01.640000` would cite six unrelated papers,
and the cell is refused for it. `NONE` makes `doi` mandatory, and the rule is the same on every table
that cites with a `pmid` (the binning kinds, `pharm_variants.csv`), each of which carries a `doi` beside
it since 0.8. The symptom of skipping it is a refusal naming the DOI you wrote; the fix is moving it one
column over. When the preprint is later published, write its PMID instead of `NONE`
(`just-dna-enricher hint citation --doi` finds it where PubMed has one).

**A sample size is a count of something, and the something is a cell** (0.8). `sample_size` is the
total analysed, cases included, and `sample_unit` says whether it counts people or lives: a
parental-lifespan study counts two lives per participant, so the same number means half as many
genotyped people. A size without its unit is refused, and so is an `n_cases` larger than the size.

**`phenotype_class` says what was measured; `study_design` says how.** A case-control GWAS of
centenarians and a Cox model of parental lifespan are both "GWAS" in `study_design`, and the class is
what separates them. The recommended twelve are v2's; a token outside them is kept and warned about
once, because the commonest cause is a second spelling of one of them.

**`ancestry` is a code, `population` is a description.** `ancestry` takes the 1000 Genomes
superpopulation codes and nothing else, listing each one a trans-ethnic study pooled; the cohort's own
name (an Ashkenazi study is `EUR` there) goes in `population`. An unstated `ancestry` is unknown, which
is why a locus whose evidence is partly unstated is never reported as European-only.

**`breed` is for an animal study, and it describes, never filters.** Write each breed the paper names,
separated by `;` or `|`: never by a comma, because a breed name often holds one ("Broholmeren, Denmark
(Dog)"), and a comma-separated cell is read as one breed. An animal's breed is what its owner says, so a
report may say which breeds a finding was mapped in and must not hide a row on it; an empty cell says
nothing, not "any breed". A strain or inbred line is not a breed. The symptom of writing one on a human
module is `breed_on_human_module`: either the module's `species`/`genome_build` or the cell is wrong.

**An age-stratified estimate is one row per band.** `age_min`/`age_max` bound the band in years, an
empty bound leaves it open (Timmers 2019's top parental band is 80 and over), and `age_of` says whose
age it is: a parental-lifespan study bands by the parent's age at death, not the participant's.

**A stratum is a pair.** `stratum` names the modifier an estimate was measured within and
`stratum_level` the level (`sex`/`male`, `parent_sex`/`father`); one without the other is refused. One
pair holds one modifier, so "hypertensive men" keeps its second modifier in `statistical_test`.

**A study measured on an LD proxy is filed under the lead, with the proxy in `proxy_rsid`.** The
`effect_allele` is then the proxy's allele, and that is what the compiler checks it against; filed
under the proxy's own rsID instead, the row would be an orphan. Write only the rsID: r² means nothing
without its population, so it is computed rather than typed.

**`effect_measure` is the kind of estimate, `effect_unit` what one unit of it is.** A `beta` can be in
years of parental lifespan per allele, Martingale residuals or a hazard; write the unit as the paper does.
A study's `effect_direction` records which way its allele moves the measured trait, while
`VariantRow.direction` records the module's clinical interpretation across studies.
A variant's row in `weights.parquet` carries it only when every study row of that variant that states a
unit states the same one, so two units for one variant leave it empty rather than picking one.

**The symptom of confusing it with `literature.csv` is a dropped row.** `literature.csv` is
machine-produced and keeps every article it found; the compiler **discards an uncited literature row**
when nothing references it. `studies.csv` is the authored side and is never dropped. If a citation
disappeared from a compile, it was in the wrong one of the two.

## overrides.csv

**One row is one authored correction to one cell of one derived table** — and it is the only place a
person may contradict a machine. Every other row in the tables it names is enricher-written, so this is
the authored-versus-derived boundary made into a file.

**The correction is applied and never merged in.** The derived table on disk keeps the machine's value;
the overlay sits beside it and wins at read time. So a correction is a third category that appears in
neither table registry, and "fix the derived CSV directly" is the repair this file exists to refuse —
the next enricher run would overwrite it.

**A row the enricher never writes is not a correction, and it does not go here.** The refusal above is
about changing a value the machine wrote. An uncited `literature.csv` row, written by hand to record a
paper someone read and took nothing from (RM147), contradicts no machine value: it is added, not
edited, and the literature pass is merge-not-clobber, so it keeps the row. The compiler drops it from
the artifact, and the CSV is where the record lives. The row has no column for the reason, who decided
or when; a consumer who wants those keeps them in its own record (S125).

**Match the key as the model *stores* it, not as you spelled it.** A raw string compare against the
authored spelling grew the overlay by one row per run, because the stored form had already been
normalised. This is the single most common way to author this table wrong, and the symptom is a table
that keeps growing while appearing to do nothing.

**Six of its columns are the claim and three are provenance.** `table`, `subject`, `member`, `field`,
`operation` and `value` say *what* the correction is and are inside `content_signature` — two modules
differing in any of them assert different things. `reason`, `decided_by` and `decided_at` say why, who
and when; nothing reads them, and they are exactly the cells an author improves on a second pass, so
they sit outside content identity and editing one does not move the digest.

**Counting a correction counts the overlay, never the effect.** A report that counted what a correction
*removed* disagreed with itself between two runs of the same module, because the second run had nothing
left to remove.

## meta.csv

**One row is one composite statement and what it says.** The statement is a member set: one or more
rows of the single-statement tables (`variants`, `diplotypes`, `pharm_variants`, `allele_function`),
each picked by a `table[column=value, …]` member. What it says is a finding (a conclusion, a per-trait
direction, its negatives) or the per-locus facts (tier, age of action and its confidence, tags), or
both. A row with one member and only facts is how a single locus or a named allele gets its tier; a row
with two members and a conclusion is a combination, such as KL-VS heterozygous with an APOE ε4 diplotype.

**`sex` and `drug` scope the whole row, so each is part of what makes it one statement.** CPIC answers a
TPMT × NUDT15 phenotype pair once per thiopurine, so that pair carries an azathioprine row, a
mercaptopurine row and a thioguanine row. The row's `drug` says which drug the statement is about; a
member's `drug=` condition is a different job, picking the diplotype or pharm rows that carry a drug.

**A person decides every cell, and the compiler decides only what each member matched.** The member
text is kept verbatim through `reverse`, so a selector the author wrote over a tag set
(`variants[flags=legacy_longevitymap]`) stays a selector rather than becoming every row it matched. The compiler writes those rows beside it, so a consumer reads the matches directly.

**Order only the outcomes the source orders.** A rule row can name one outcome of a classifier.
Read the lowest rank first. Report tied answers together. If an uncalled site could change
the answer, withhold it. The fallback applies when every rule is false. Put independent
outcomes in separate sets, as in the Hart skin rules.

A counted row can say “At least two listed variants matched. Both may be on the same
copy.” A homozygote counts once and will miss a list that names only heterozygotes.
Use the trans condition only where each allele alone qualifies, including on both
copies. Keep diplotypes for exceptions such as HFE. On X a hemizygous hit is false
for “in trans” and needs a row of its own. A list cannot establish that a gene
has no pathogenic variant.

**Facts live here and nowhere else.** A tier is never repeated on the genotype rows of a locus, so no
two copies of it can drift apart. Two rows can still state two values for one row they both reach; the
more specific one wins, column by column (a concrete row key, then a locus, then more conditions, then
fewer; a diplotype over the alleles it contains; a sex- or drug-scoped row over the same key without
one, for that sex or drug). Where neither is more specific and they disagree, the column is withheld, which is the ε2/ε4
case: two allele rows meet at one diplotype, and a third row keyed on that diplotype settles it.
**Unstated is not different**: a specific row that leaves a fact empty takes the general row's value.

**The symptom when it is wrong.** A member that matches nothing is almost always a value spelled other
than the table stores it: a diplotype pair is stored with the smaller haplotype first, a genotype with
its alleles sorted. A per-trait row on a bare locus whose genotype rows disagree on `effect_allele` has
its direction withheld rather than guessed. A module carrying only this file is refused: it names rows,
and there are none to name.

## model_organisms.csv

**One row is one experiment on a model organism and what it did to lifespan, about a human gene.** The
human gene is the subject; the rest says which orthologue was altered, in which species, by which
intervention, in which sex and on which diet, and what happened. A male and a female cohort, or a chow and
a high-fat one, are two rows, because they are two experiments: everything but the outcome and its
concordance is the key, so the same experiment written twice with two outcomes is refused.

**A person decides every cell.** Nothing is derived and nothing is filled: the parquet is the CSV.
`concordance` is the one judgement in the row, whether the animal's direction agrees with the human
allele's, and empty is the honest answer when the paper does not let anyone say. A citation is welcome and
not demanded: a GenAge-style entry often has no paper, and the table never reaches a score, so an uncited
row draws no warning.

**Why it is its own table.** The evidence has no other true home. A `studies.csv` row naming the rsID
says the mouse study was about the human variant, and one naming no variant attaches to the whole module;
a meta-table member cannot name a bare gene; and `Igf1r+/-` is a mouse genotype, not a human allele, so
`allele_function.csv` cannot hold it either. Keying on the gene itself is what lets a gene-only finding be
written at all.

**Annotation only, and the symptom when that is forgotten.** Nothing here becomes a weight, an effect, a
tier or a meta-table member, and the table is not a lead table: a module carrying only this file is
refused as having no recognized table, and the genes it names are not counted among the genes the module
is about. A model-organism finding that should move a person's result belongs in a finding table with a
human study behind it, never here.

## sv_extents.csv

**One row describes how precisely a paper placed one structural allele.** The allele can appear in
`variants.csv` or define a haplotype in `haplotypes.csv` (0.16, RM751). Several star alleles carrying
the same deletion at the same site share one extent. The row
names its variant as `variants.csv` does (`rsid`, or `chrom` with `start`) and the allele by its token with
its length, `<DEL:1500>`. Variant and allele are the key: a row with `alts=<DEL:5>,<DUP:9>` has two
extents, and two deletions of different lengths at one position are two rows. A row that states nothing
beyond its key is refused, since the default rule already applies to an allele with no row.

**A person decides every cell, and each one is optional but the key.** `start_min`/`start_max` is the
range the paper gives for `start`, in the same VCF POS convention; `length_min`/`length_max` is its range
for the length. Each pair is both or neither, and each must hold the row's own value. A row named by `rsid` may also state `start` alone, or `chrom` alone; either places nothing, and it is refused when it is no start, or no chromosome, of the variant the rsID names. `contained_counts`
is the author's call about the evidence: whether a larger call covering this one (a whole-gene deletion
around an exon deletion) counts as carrying it. Empty means the paper does not say, and a consumer then
reports such a call as unknown.

**Why it is its own table.** A tolerance is per allele, so a column on the variant row could describe one
ALT of a multi-allelic row and not the other, which is SCHEMAS.md's argument against an `SVLEN` column.
And a module-level tolerance would let one row mean two things in two modules, so the format states one
default rule (SCHEMAS.md, *When a sample's structural call is the row's allele*) and this table is where a
paper's own precision overrides it.

**The symptom when it is wrong.** An extent row whose allele neither table carries at that variant
describes nothing the module matches, and draws `sv_extent_describes_nothing`: usually the length in the
token differs from the variant's `alts` or the haplotype's `allele` (`<DEL:1500>` against `<DEL:1550>`),
or the row names the padding base one off. The parquet carries the described site's `variant_key` and
place. They also stay empty when matching rows disagree on the key or place.

## heritability.csv

Choose the section and decide which trait each estimate belongs to. Check the denominator
before choosing the kind. A share of what is inherited and a share of all variation between
people would give the same bar two different meanings. If you found no figure, distinguish
a search that ruled out a published estimate from one that left the reason unclear.

Write one row for each trait and estimate in a report section. Two traits can share both
the paper and the section. Name them separately so a reader can tell which bar describes
which trait. For a paper giving only an upper limit, repeat that figure at both ends
and mark the limit. Filling in a lower end of zero would invent a range.

## condition_facts.csv

Decide how closely the source condition matches the section before putting a label on
the figure. For example, a count of all dementia cases covers more than Alzheimer's disease.
Name the source trait when they differ. Choose the time span the source actually counted.

Give the statistic for a central age. It is optional for an age range with no central
value or a stated absence, and refused for every other kind. If the paper says only
“usually begins between 20 and 40”, keep both ends without inventing a median.

Write one row per population figure. Keep the endpoint and release with it. A first entry in
a register may come years after onset, so record the age the source actually measured.
Keep a suppressed band as a row without a number and name or cite the source that
suppressed it. A reader can then distinguish suppression from a measured zero and
from a band the source never reported.

When a dataset supplies a figure, record its terms on the annotation layer in
[the licence table](#licensingcsv). Cite a paper directly on the row.

## ancestry_markers.csv

A site contributes one observation per group. Keep counts when the source has them. Reconstructing
counts from a rounded frequency invents evidence about how many alleles were called. A missing group
still occupies its place in the list, even at either end. Dropping that place would shift the remaining
observations onto other populations. Check the reference against the assembly before publication.

## ancestry_groups.csv

One row identifies the population at a particular offset in every marker list. Reordering rows is safe.
Reassigning indices without moving the values in the marker lists relabels the evidence. Keep a source's
label even when the group fits none of the broad ancestry categories. Reference people join by the
population token. Keep the source’s broader grouping separately so that a reader can recover it.

## ancestry_parameters.csv

Record each number fitted or chosen for this panel together with the method that uses it. A temperature
fitted on another panel can give a different answer even when both panels have the same populations.
Settings intrinsic to the method stay in the reader.

## ancestry_loadings.csv

Each site contributes one loading per principal component. Check which allele the source counted
before copying the centring and scaling values. Reversing that choice can change the projection
even when the position matches a marker.

## ancestry_axes.csv

An axis gives the same list position its meaning across all sites and reference people. Keep the
published order in the index. A reader needs the singular value to recover a person's position.

## ancestry_people.csv

Each row describes one published reference person. Keep the singular vector entries so a reader
can recompute the axes on the sites available to it. Storing only the final coordinates would
lose that information. Check the source's terms for this use before publishing.

## licensing.csv

**One row is one data source, at one layer of the module, with the terms it was used under** — keyed
`(source, layer)`. The same source consulted at two layers is two rows, and that is not duplication:
the terms can genuinely differ.

**It is the only table the compile licence gate reads, and the gate keys on this file and nothing
else.** A module drafted entirely from one source once carried no `licensing.csv` at all and compiled
as though unrestricted. That is why every pass that consults a source writes its row — and why a pass
that contributed nothing writes none.

**It is a machine-produced fact table that a human starts from a template**, which is the odd
combination, and the reason it carries a placeholder guard: a scaffold's unreplaced `<<REPLACE>>` in a
terms cell must be unable to compile, rather than publishing a module whose licence is a placeholder.

**`declared_use` is a third axis with three states, not a mode.** Unstated is not the same as
commercial or non-commercial, and a source with unknown commercial terms *warns* — it never gates. A
host's terms are also not its contents' terms: the host's row is the floor and each record may override
it, so one permissive hosting statement does not license what it hosts.

**`layer` names what a source fed, not which table it fed.** Every *authored* table is
`annotation` — the layer where a curated claim is expressed and a derivative work genuinely exists —
whatever domain the table covers, so a PGS Catalog row filed against `pgs.csv` reads as
*annotation-layer content* in the gate's own error message, and a row about a score panel is not a
mis-filing. The other members are the machine-produced fact sidecars, which carry what a source
*reports*. There is deliberately no per-table member: `VALID_SOURCE_LAYERS` is a **wire** vocabulary,
so a new one is a format change rather than a label, and the last request for one was refused on the
reporter's own argument (S82, [RM147](ROADMAP_HISTORY.md#rm147--a-source-read-by-hand-that-yields-no-row-had-nowhere-to-go-and-the-home-already-existed)).

**Either spelling is a key.** `licensing.csv` is current and `sources.csv` deprecated until 1.0; write
to the file you read, and a module carrying both is an error rather than a merge.

**The artifact keeps the old name, and that is not an oversight — this page shows both.** The identity
card above says this table becomes `sources.parquet`, and the manifest block is `ModuleManifest.sources`.
Both stay spelled that way for all of 0.x, because both are inside `artifact.digest`: renaming them
would move the identity of every module that has one, which is a major-version change, while renaming
the *authored* file is free. So the two halves moved at different times on purpose. An author writes
`licensing.csv`; a consumer reading a compiled module looks for `sources.parquet` and
`manifest.sources`, and finds nothing under the new name. Asking whether to rename the parquet too is
asking to break every published digest.
