# 0.16: ancestry panels, and facts about a trait

**Status: open, 2026-12-28, by the pm.** The design behind [D42](../DECISIONS.md) ("a module may carry a detector's
reference panel; the detecting code never joins it"). §§ 1 to 7 cover the ancestry half of 0.16, § 8 the two tables of facts about a trait
(RM648, RM763); the minor's other items have their own entries. § 5 was decided by the person on 2026-12-29 ([D43](../DECISIONS.md)). Facts marked *measured* were run on 2026-12-27 or 2026-12-28.

**What a user gets from §§ 1 to 7.** An ancestry panel is a list of places in the genome with how common each allele is in each
population. just-vcf and just-dna-lite each keep such panels as local files. As a module, a panel gains a version, a
licence record, a signature and a registry entry, and both read the same one.

## 1. The answer: tables of its own, not `frequencies.csv`

D42 left one question to a trial and said what follows from it: if `FrequencyRow` cannot hold a panel that publishes
frequencies alone, "the item is a table kind of its own rather than the earlier default's key widening". It cannot
(*measured*: the row stores two counts and derives the frequency; just-dna-lite's gnomAD panel, 250,292 sites and 10
groups, has no counts). So the panel is a table kind. Four further reasons, each read in code:

| If the panel sat in `frequencies.csv` | In a table kind |
|---|---|
| A module holding only a panel is refused, `no_recognized_table` | Legal with no change to that rule (*measured*) |
| **`content_signature` does not see it.** The registry refuses equal signatures under two names (`409 duplicate_content`), so the second panel ever published would be refused as a copy of the first | The signature covers it: 1,000 and 4,000 sites of one panel sign differently (*measured*) |
| Where the module also calls a panel's variant pathogenic, the BA1 check would take an ancient or a very small group's frequency as evidence that it is benign | The check never reads it |
| gnomAD would not be asked about a variant the panel already covers: the pass skips by `variant_key` alone | The pass never reads it |

**So `dataset` does not join `FrequencyRow`'s key in 0.16.** It was this seat's earlier default, for this use. Without it
nobody has asked for two frequency datasets in one module, and the change is not free: an overlay row that corrects
`dataset` is legal in 0.15 and would be refused (`overrides.py`, the key-column rule), and an overlay naming a variant
and a population would reach several rows. It comes back when a named reader wants a second dataset.

## 2. `ancestry_markers.csv`: one row per site

| Column | Required | Meaning |
|---|---|---|
| `rsid` | no | as elsewhere |
| `chrom`, `start`, `ref`, `alt` | yes | the site, in the module's build; one `alt` per row, both alleles spelled in bases and different |
| `allele_counts` | one of the two shapes | copies of `alt` in each group, pipe-joined, in `ancestry_groups.csv` order |
| `allele_numbers` | with `allele_counts` | alleles called in each group, the same order |
| `allele_frequencies` | the other shape | the frequency of `alt` in each group, for a source that publishes no counts |

- **Counts wherever the source has them.** Two of just-vcf's planned methods read the count itself and cannot run on bare
  frequencies ([ANCESTRY_PANEL_LAYOUTS](../probes/ANCESTRY_PANEL_LAYOUTS.md) § 2). A row states counts or frequencies,
  never both, and a table uses one shape throughout. Counts are never computed back from a frequency.
- **An empty member is unknown**, and is kept, as `vrs_id` keeps its own. So is an `allele_numbers` member of 0.
- **The list length equals the number of groups**, else the module is refused.
- **Unknown counts** are an empty member in both lists. One list empty where the other is not is refused, and so is a count
  above its number, or a count other than 0 where the number is 0.
- **Key:** `chrom` and `start`, so one `alt` per position. A second `alt` at a position is refused: a reader takes a site
  absent from a genome as reference there, and would count that one absence twice. Refusing now can be relaxed later;
  allowing now could not be taken back. (Agreed with just-vcf's layout, 2026-12-28.)
- **Row order means nothing.** The compiler preserves it, but `content_signature` sorts rows, so two files that differ only
  in order are one panel by signature. A reader that needs an order, as a block bootstrap does, sorts by chromosome, start,
  `ref` and `alt` itself.

**Why one row per site and not one per site and group**, which `frequencies.csv` would suggest. *Measured* on the real
gnomAD panel through the compile path, with stand-in tables in a scratch copy, one thread. The
per-site stand-in stores real number lists and checks that each is finite; the real table will check more:

| Shape | 4,000 sites, 10 groups | At full size |
|---|---|---|
| a row per site and group | 9.2 s of CPU, 128 MB above the start | not run; the 2026-12-27 trial of `frequencies.csv` extrapolates to about 5 minutes of CPU and 10 GB |
| a row per site | 0.7 s of CPU, 3 MB above the start | 250,292 sites: 46 s of CPU, 1.3 GB at the peak, CSV 52 MB, parquet 10 MB |

The full panel also went through reverse and recompile with the same rows and the same signature (*measured*).

It is also the shape just-vcf's own files have, so its reader needs no pivot, and the "who writes the converter"
question of the layout probe shrinks to splitting a list into columns.

**The cost, stated.** A list cell is harder to read by eye, and its meaning depends on another table's order. § 3 makes
that order explicit. This is an authored table at full price (Principle 9), but a tool writes every row of it.

## 3. `ancestry_groups.csv`: what each position in the list means

| Column | Required | Meaning |
|---|---|---|
| `population_index` | yes | 1 to N with no gap: the position in every list cell |
| `population` | yes, unique | the token (`africa_west`), the same column as in `frequencies.csv` |
| `source_label` | yes | the source's own spelling (`Africa (West)`), verbatim |
| `ancestry` | no | one of the five in `VALID_SUPERPOPULATIONS`; empty where none fits |
| `source_group` | on all rows or none | the source's own broader label, verbatim (`MID`); § 5 says why |
| `n_people` | no | people the group's numbers were counted on; empty where the source does not say |

- **`population_index` is a column, not the row order, and that is a correctness point.** `content_signature` sorts rows before
  it hashes. If order carried the meaning, swapping two groups' lines would relabel every frequency and leave the
  signature unchanged.
- **Empty `ancestry` means no fold.** A Middle Eastern group folds onto none of the five. A reader does not guess one.
- The three label fields are those just-vcf settled on its side (zulip 655602199), one row per group rather than
  repeated on every site.
- **`n_people` bounds the counts**: an `allele_numbers` member above twice the group's `n_people` is refused. just-vcf's
  loader makes the same check.
- This table alone is not a module, and `ancestry_markers.csv` without it is refused.

### `ancestry_parameters.csv`: numbers fitted for one method on this panel (optional)

| Column | Required | Meaning |
|---|---|---|
| `method` | yes | the method's name as its library spells it; an open token, never checked against a list |
| `parameter` | yes | the number's name in that method (`temperature`, `prior_alleles`) |
| `value` | yes | one finite number |
| `basis` | yes | what it was measured on, or that it was chosen |

Key: `method` and `parameter`. [D42](../DECISIONS.md) allows a method's name and its parameters as data. just-vcf's answer (its pm, 2026-12-28)
is that a fitted number belongs to a panel and a method together: a classifier's prior and temperature, a vote's
temperature and "not close" distance, a mixture's fit cut, a floor on sites read. Left out of the module, each reader would
keep its own copy, which is the duplication D42 answers. A refit is a new version of the panel. What belongs to the method
alone (neighbours counted, block length, bootstrap draws) stays in the library. The table is refused without
`ancestry_markers.csv`.

## 4. What the rest of the compiler must not do with it

- **A panel's sites are not what the module is about.** `MODULE_LOCUS_TABLES` takes in every table kind that has `chrom`
  and `start`, by itself. Left alone, the enricher would ask gnomAD, ClinVar and Ensembl about 250,000 sites. The new
  kind declares itself out, on the model, and the roster's derivation and its tests read that declaration.
- **RM758's warning needs no exemption.** It is about rows of `frequencies.csv` in a module that names no variant, and a
  panel has none.
- **One panel per module.** Two panels are two modules, each with its own version and licence. A column naming the panel
  could be added later; it could not be taken back.
- **The names** (Principle 5). `panel` is taken here: a gene panel (`panel:`, `panel_provenance`, `draft-panel`). Hence
  `ancestry_…`. `population` and `ancestry` are reused because they already mean these two things (`FrequencyRow`,
  `ScoreReferenceRow`); `group` is not used, since `pgs.csv` has one with another meaning. No new name is reserved.
  Neither table name occurs in this repository, just-dna-registry or just-vcf today.
- **Every list built from `TABLE_KINDS` gains the kind**: drafting (`DRAFTABLE`), the lead parquets, a section in `TABLES.md`,
  the scenario corpus in `features/`, the site's table pages. The list helpers hold text only today and learn numbers.
- **Consumers.** A table kind is a lead table, so just-dna-lite's discovery and the registry's lists will meet a module
  with nothing to report about a person's variants. The 0.16 upgrade note says so, and the preview asks both to try one.

**Charter.** Six optional tables with § 5's, minor-legal (Principles 3 and 8). Data only: no method runs from a module (Principle 1).
Nothing here fetches (Principle 2). Group frequencies and
published reference people are reference data; nothing is about the genome being annotated (D43).

## 5. The PCA half: loadings, axes and reference people (RM762)

**Decided by the person, 2026-12-29 ([D43](../DECISIONS.md)):** a module may carry published reference people. A PCA panel places a
genome on axes using one number per site and axis (the loadings), then compares it with the reference people's positions there. Three
optional tables, read against just-vcf's layout and its two real panels, `1000g` (2,575 people) and `hgdp_1kg` (3,330):

### `ancestry_axes.csv`: what each position in an axis list means

| Column | Required | Meaning |
|---|---|---|
| `axis_index` | yes | 1 to N with no gap: the position in every axis list |
| `singular_value` | with people | above 0 |
| `correction` | no | the published shrinkage correction of a projection on this axis, above 0; empty where there is none. The coordinate of the genome being placed is multiplied by it, never a group's centroid or a reference person's position |

### `ancestry_loadings.csv`: one row per site

| Column | Required | Meaning |
|---|---|---|
| `rsid` | no | as elsewhere |
| `chrom`, `start`, `ref`, `alt` | yes | as in § 2: one `alt` per position, and every number is about `alt` |
| `mean`, `std` | yes | what a genome's count of `alt` is centred and scaled by; `std` above 0 |
| `loadings` | yes | one finite number per axis, pipe-joined, in `axis_index` order; no empty member |

### `ancestry_people.csv`: one row per published reference person

| Column | Required | Meaning |
|---|---|---|
| `person_id` | yes, unique | the ID the source publishes (`HG00096`), verbatim |
| `population` | yes | a `population` of `ancestry_groups.csv` |
| `axis_values` | yes | the person's member of each axis's singular vector, finite, pipe-joined, in `axis_index` order; no empty member |

- **A person's position on an axis is `axis_values` times that axis's `singular_value`.** The table holds the vector, not the product, because
  just-vcf recomputes the axes on the sites a genome was read at and needs the vector for it.
- **With people present, both lists are unit vectors, and the compile checks it** (asked by just-vcf, 2026-12-29). `loadings` and `axis_values` are
  then the two factors of one decomposition, so on each axis the squares sum to 1 over all sites, and to 1 over all people. A module where either
  sum is off by more than 1e-6 on any axis is refused: a table that lost rows, or was scaled otherwise, would place people wrongly with no
  error. just-vcf measured 1 within 4e-15 on all 40 axes of both real panels; the tolerance is chosen, not measured. An average site carries
  about 2e-5 of the sum in `1000g`, so losing one shows, though a site with almost no loading can go unseen. Loadings without people are not held to it.
- **What each table needs.** Loadings and axes need each other. People need loadings, a groups table and a `singular_value` on every axis.
  Loadings need people or `ancestry_markers.csv`: with neither, no known method can use them. `ancestry_groups.csv` now needs markers or
  people, and `ancestry_parameters.csv` needs markers or loadings (§ 3 said markers for both).
- **A position in both site tables has the same `ref` and `alt` in both**, else the module is refused.
- **No other column about a person**: no sex, age, place or genotype. D43 allows the ID, the population and the position, and a new
  column would be a new question.
- **The word "sample" is not used**: by D43 it means the genome being annotated.
- **`ancestry_loadings.csv` declares itself out of `MODULE_LOCUS_TABLES`**, as the markers do (§ 4).

**One column added to `ancestry_groups.csv` (§ 3): `source_group`**, optional: the source's own broader label, verbatim (`MID`, `CSA`). just-vcf votes
on the broad label by default, and `hgdp_1kg` has six of them. Four of its populations, 157 people, are `MID`, which `ancestry` cannot hold: empty
there says only "none of the five", so a reader could no longer name the group those people form. `ancestry` stays the fold onto our five.
It is stated for every group of a panel or for none, else the module is refused: a vote over a half-filled column has no meaning.

**Size.** *Measured* with the real `1000g` panel: 53,526 sites and 40 axes take 19 s of CPU, 0.6 GB at the peak, CSV 50 MB, parquet 22 MB
(the lists stored as text). The people are small beside it: just-prs's own file for them is 0.8 MB.

**Terms.** The people are real, recruited by research projects. Before a panel is published as a module, its source's terms are read for this
use, person rows included, and stand in `sources.csv`. The tests use made-up people.

- **1000 Genomes, read 2026-12-29.** The project's data is ["now available without embargo"](https://www.internationalgenome.org/IGSR_disclaimer/),
  from what its site calls openly consented samples, and it asks to be cited. [EMBL-EBI](https://www.ebi.ac.uk/about/terms-of-use/), which hosts it, adds no
  restriction of its own and leaves third parties' rights to the user. No licence is named and commercial use is not mentioned, so its row
  carries an attribution and unknown terms, which warn. Nothing read forbids a table of its public IDs, populations and positions.
- **HGDP, read 2026-12-29.** Its [data reuse statement](https://github.com/igsr/1000Genomes_data_indexes/blob/master/data_collections/HGDP/README_HGDP_datareuse_statement.md)
  says the data is "freely shared" and asks for the Fort Lauderdale principles: the producers publish the first genome-wide analysis, which
  they have since done (Bergström 2020, PMID 32193295). gnomAD publishes these people's genotypes ["with no access
  restrictions"](https://gnomad.broadinstitute.org/news/2020-10-gnomad-v3-1-new-content-methods-annotations-and-data-availability/) and names ancestry inference as a use. CEPH's rule of non-commercial laboratories is about its DNA samples.
  No licence is named and commercial use is not mentioned: attribution, and unknown terms that warn.
- **The PGS Catalog's processed panels, read 2026-12-29.** The [README beside them](http://ftp.ebi.ac.uk/pub/databases/spot/pgs/resources/README) states no terms, so
  EMBL-EBI's apply.
- **So both real panels may be published as modules** with those rows in `sources.csv`.
- **AADR, read 2026-12-29** (just-vcf's third panel takes its present-day people). The [DOI's record](https://api.datacite.org/dois/10.7910/DVN/FFIDCW) for version 14.0, its v66.p1, says
  CC0 1.0 and open access, so commercial use is allowed. It asks for two citations, the release and its paper (PMID 38341426), and for the papers that first
  reported the people used, listed in its `anno` file. Read from the DOI's record and the paper, neither of which names a limit on the present-day
  people; the Dataverse page itself did not answer that day, so whoever builds the module reads its terms tab and `anno` file first.

## 6. Size, and what stays a file

Both real panels above compile at full size today. That is the range this design is for: up to about 250,000 sites by 10
groups, or 50,000 by 40 axes. Nothing larger was run, so nothing larger is promised. Privé's reference (5,816,590 sites, 21 groups) stays a local file, as just-vcf's design already has it.

## 7. Order, and what is not settled

1. **The reader is just-vcf 0.4.0** (its pm, 2026-12-28), the minor after 0.3.0. That is its pm's proposal for a scope not
   yet opened, with no date. So the item is built in 0.16, and just-vcf tries the preview. **The cut is the gate:** if 0.4.0's
   scope has not taken the module reader by then, these tables leave 0.16, since a table without a reader is what D42 rejected.
2. **The example is gnomAD** (CC0): a few hundred of the panel's sites, with counts asked from gnomAD by the pass we
   already have. Its sites are picked by a rule of our own, stated in the example's README, not copied from just-dna-lite's
   list, whose derived file has no reviewed licence. just-dna-lite's full panel follows when its builder keeps the counts, a rebuild on its side.
3. **Who writes a panel module: not this repository.** It builds no databases (D38). just-vcf's panel builders write the
   tables in the same run as their local file (its pm, 2026-12-28). Publishing is separate: a panel's source has its terms
   read first.
4. **Settled with just-vcf's layout, version 0** (its RM393, 2026-12-28): the parameters table and `n_people` (§ 3), and one
   `alt` per position (§ 2). **Its `ref_collection` stays on its side**: it says somebody compared every `ref` with the
   assembly, and nothing here could check that claim. **What follows, stated:** alleles swapped before a module is written
   show nowhere in it, and § 4 keeps the enricher from asking about these sites. The writer checks `ref` against the
   assembly, and a reader that holds the sequence checks again, as just-vcf's `load_panel(reference=...)` does.
5. **A reader may take less than the table holds.** just-vcf reads single-base alleles on chromosomes 1 to 22 and refuses the
   rest. The table does not repeat that limit.

**Tests.** Compile, reverse and recompile with the lists, their empty members and row order kept; both shapes; a wrong
list length, both shapes at once, a half-known count, a count above its number, a number above twice `n_people`, a second `alt` at a
position, a parameter stated twice, a gap in `population_index` and a missing groups table each refused; two groups swapped
moves the signature; for § 5, each missing partner table, a wrong list length, an empty or non-finite member, a `std` of 0, a squared sum that is not 1 (a lost site, a lost person, a rescaled axis), a `source_group` on some groups only, a person listed twice, a
population not in the groups table and a position whose alleles differ between the two site tables each refused; the enricher's subject list of a panel module is empty; every existing example compiles to the same
bytes.

**Refused:** letting `frequencies.csv` alone make a module (§ 1); a row per site and group (§ 2); a column per group, since
a model's columns are closed; counts invented from frequencies; a frequency written into `faf95`.

## 8. Facts about a trait: `heritability.csv` (RM648) and `condition_facts.csv` (RM763)

**What a user gets.** A report can print, beside "1.3 times the odds", how common the condition is and from what age, and
how much of a trait is inherited at all. Both are cited facts about a trait, not about a variant, so they are designed
together and what they share is spelled once.

**Read against the curators' own data** (just-dna-curation at 8e0771f, 2026-12-28): 188 heritability rows in 21 modules, and one
wide file of 44 conditions. It settled five points the two requests leave open, marked *(data)* below.

### The columns both tables have

| Column | Required | Meaning |
|---|---|---|
| `category` | yes | the report section, spelled as in the `category` column the variant and diplotype tables already have |
| `trait` | no | what was measured, in the source's words; empty means the section itself |
| `population` | no | whom it was measured in, free text, as in `studies.csv` |
| `status` | yes | closed: `estimated`; `not_estimated` (nobody has published one); `not_applicable`; `withheld` (the source hides a small count); `unknown` (looked for, and which absence it is cannot be said) |
| `bound` | no | closed: `at_most`, `at_least`; only beside a single figure |
| `pmid`, `doi` | see below | the house pair (`CitationPair`) |
| `caption` | no | a few words for the reader, beside the bar |
| `note` | no | the curator's own |

- **The section key is `category`, no new name** *(data)*: 131 of the 142 sections in the curators' heritability files are
  spelled exactly as a `category` in their module's tables. The other 11 are unfinished modules or a renamed section, so a `category` that no
  table uses is a warning, with one new code for both tables, and not a refusal.
- **`trait` is in the key** *(data)*: one section of `lipidmetabolism` holds three twin figures, for LDL, HDL and
  triglycerides, two of them from one paper. Without `trait` two are duplicates.
- **A row with a figure has `status` `estimated`, and no other status may have one.** A missing row says nothing. A missing
  figure is never a zero.

### `heritability.csv`

Adds `kind` and the figure. Key: `category`, `trait`, `population`, `kind`, `pmid`, `doi`.

| Column | Required | Meaning |
|---|---|---|
| `kind` | with a figure | closed: `twin_or_family`, `common_variants`, `share_of_heritable`, `one_region` |
| `low`, `high` | with a figure | shares, 0 to 1, `low <= high`; one reported figure is `low == high` |

- **Four kinds, not three** *(data)*: the first two are 147 of the 148 figures. `share_of_heritable` has another denominator
  (of what is inherited, not of the differences between people) and `one_region` is one stretch of the genome, so neither
  may share an axis with the others. The tokens are the curators' own, already in use.
- `withheld` is refused here: no source hides a heritability for being small.
- A figure needs `pmid`, or `pmid=NONE` with a `doi`.

### `condition_facts.csv`

One row per figure. Key: `category`, `trait`, `population`, `kind`, `statistic`, `sex`, `age_min`, `age_max`, `source`, `dataset`, `endpoint`, `pmid`, `doi`.

| Column | Required | Meaning |
|---|---|---|
| `trait_efo_id` | no | the ontology id or ids of the condition the figure is shown for, spelled and checked as in `variants.csv`; not in the key |
| `trait_match` | with `trait` | `same` alone may stand without `trait`; closed: `same`, `close`, `broader`, `narrower`: how the source's condition compares with the section's |
| `kind` | yes | closed: `prevalence` (have it now), `period_prevalence` (have it on record within a stated period), `ever_had` (have ever had it), `cumulative_incidence` (get it between two ages), `age_at_first_record` (first seen in the source's records), `age_at_diagnosis` (a study states the age at diagnosis), `age_at_onset` (when it began) |
| `statistic` | with an age kind's `value` | closed: `median`, `mean`; optional on an age row without a `value`, refused on every other kind |
| `sex` | no | `male` or `female`; empty means the figure is not split by sex |
| `age_min`, `age_max` | no | as in `studies.csv`. For `cumulative_incidence`, the ages between which people get it |
| `value`, `unit` | with a figure | `unit` closed: `percent`, `per_1000`, `per_10000`, `per_100000`, `years`; `years` for an age and never otherwise. `value` may be empty only beside a `reported_range` |
| `value_low`, `value_high`, `interval` | together or not at all | `interval` closed: `middle_half` (half the people lie inside), `confidence_95`, `reported_range` (the source gives two ends and says no more) |
| `source` | see below | a dataset, by its name in `sources.csv` |
| `dataset` | no | the release of that `source` this figure is from (`R14`); refused without `source` |
| `endpoint` | no | the source's own name or code for what it counted (`M13_ARTHROSIS`), verbatim |

- **`lifetime_risk` is not a kind.** It is `cumulative_incidence` with `age_max` empty. "By age 60" is `age_max` 60, and "from
  age 50 to the end of life" is `age_min` 50: the curators' file has all three *(data)*.
- **`trait_match` is there because the file needs it** *(data)*: of 26 English figures 9 are not for the same condition
  ("any dementia" beside Alzheimer's, "heart attack" beside coronary disease). Drawn without it, they mislead.
- **`statistic` is there because sources differ**: the English and Finnish ages are medians, and two papers in the curators' file give a
  mean age at diagnosis. One column for both would put two quantities on one axis.
- **`interval` says what the range means**: the spread between people and the doubt about an estimate are two things.
- **"Whom it applies to" needs no column.** Prostate cancer in women is one row: `sex` `female`, `status`
  `not_applicable`. A statement about anatomy rather than sex has no example in the file, and is left out.
- **Inheritance stays out**: it belongs to a gene and a condition together, and `gene_validity.csv` has it.
- **Both spellings of a share are allowed** and stay as authored. `unit` is not in the key, so 1.2 percent and 1,200 per
  100,000 for one group are a duplicate, and the author keeps one.
- **Where a figure comes from.** It needs a citation or a `source`. A `source` must have its row in `sources.csv`, because
  the licence gate reads nothing else. Of the curators' two datasets, by their own search record, Kuan 2019 is CC BY 4.0
  (cited by its PMID) and the FinnGen registry site states no licence, so its figures carry unknown terms and warn.

### For both

- **Neither table makes a module by itself.** They stand beside tables that report something, as `studies.csv` does.
- **No calculation.** Nothing turns odds and a prevalence into an absolute risk here (Principle 1); that is the report's.
- **Charter.** Two optional tables, minor-legal (Principles 3 and 8), authored at full price (Principle 9) and only by a module
  that uses them. Both are inside `content_signature`, each with a parquet, and both survive reverse and recompile (Principle 7).
- **Names** (Principle 5): `category`, `population`, `sex`, `age_min`, `age_max`, `pmid`, `doi`, `source`, `trait` and `note` keep the
  meaning they have. `status` has its own closed members on every table that has one.
- **The readers**: just-dna-lite's report for heritability and its cohort report for the condition figures; the curators write both.

**Both questions to the curators are answered** by their README (just-dna-curation at 7a922106): England's "on record" is a period
prevalence, a kind of its own (the last revision below), and the Finnish ages are medians.

**Tests.** A subset of the curators' rows whose sources permit it, through compile, reverse and recompile. For heritability: a
point, a range and a limit; a range with a `bound` refused; each absence without a figure; three traits in one section kept
apart. For the condition facts: one row per kind; a withheld band that never reads as zero; a range without `interval`, an age in percent, an
age without `statistic` and a `source` without its licence row each refused; the not-applicable sex; one figure from two
releases, and from two endpoints, kept apart; two ids in one cell. The curators' whole age series (1,128 rows) also goes through
compile, reverse and recompile once, at the item's acceptance, compared by condition, sex, age, endpoint and release. It is read at its
pinned commit and not copied here, since FinnGen states no licence; the committed fixture has that shape with made-up figures. For
both: an unused `category` warns once in `validate` and once in `compile`, and every existing example compiles to the same bytes.

**Revised 2026-12-29 for S289** (the curators' comment on the forge's issue #66), read against both their files at 69e3ee21b. The tables
above already carry the changes:

- **First record and onset are two kinds**, and `age_at_diagnosis` is gone: both of the curators' sources give the age at which a
  condition first appears in a record. A paper that states an age at diagnosis would be a third member, added when a row needs it.
- **`endpoint` and `dataset` are columns, and both are in the key.** `sources.csv` has one row per source and layer, so it cannot say that
  `skin_looks` and `sleep_rhythm_quirks` use release 14 for one condition and release 11 for another. `dataset` means what it means
  on `frequencies.csv`. Where rows of one source differ, the licence row's own `dataset` stays empty.
- **`trait_efo_id` names the condition the figure stands beside, and `trait_match` says how near the source's condition is to it.** So a
  reader joins on the id and still sees that "any dementia" is broader than Alzheimer's disease. The section text cannot be that join: in
  their modules a `category` is a sentence that gets reworded. Of the 89 sections in the modules that have figures, 83 use exactly
  one id. One id can serve several sections (seven for blood clots), so the join is many to many. A figure whose `trait_match` is not `same`
  keeps the section's id, never the source condition's.
- **No column for a unit conversion, because none is made**: the cell holds the figure as the source prints it, in the source's unit. A source
  that prints a third unit gets a new member of `unit`.
- **The explicit flag for a suppressed figure is `status` `withheld`**, with an empty `value`. A measured zero is `estimated` with 0,
  and a missing observation has no row.

**Revised 2026-12-29 for RM771**, what the build could not convert from the curators' index. In 0.16, both in the tables above:

- **`per_1000` and `per_10000`** join `unit`, each with its own ceiling: four conditions are published on those scales.
- **`reported_range` joins `interval`, and `value` may be empty beside it alone.** Making `value` optional is not enough: a row must
  then say what its two ends are, and "4 to 5 in 100" for melanoma in women is neither a middle half nor a confidence interval. `middle_half` and
  `confidence_95` still need their central figure. `unit` and the citation are needed with either a value or a range.
- **Two of the listed rows fit already.** "Over 5 in 100" is `at_least` 5, with the word in `note`. Back pain's "4 to 20 in 100" is not a range: its
  source (PMID 26487293) gives 4.2 % at ages 24 to 39 and 19.6 % at 20 to 59, so it is two rows with their ages.
- **The rest is parked**, until a reader wants to draw one or the curators ask for it: an approximate age limit, the average age of the
  people who have a condition, a peak age, a ratio between the sexes. A `note` carries them, and each can be added later.

**Revised 2026-12-29 for the curators' larger file** (just-dna-curation at 7a922106: 338 conditions, 9,402 figures). Two kinds are added in 0.16,
before the vocabulary is published, since a member added later is one that an older reader refuses:

- **`period_prevalence`**, 3,919 of the figures. England's paper counts people with the condition on record between April 2010 and March 2015.
  That is neither "have it now" nor "have ever had it", and the curators' README says the measures are never to be mixed. The author names the
  period in `population` ("England, NHS, 2010 to 2015"); a column for it waits for one source that gives two periods for the same people.
- **`age_at_diagnosis`**, 4 figures from four papers. The revision for S289 left it out until a row needs it, and these do. A register's first record can
  come years after a diagnosis, so the two stay apart. It needs a `statistic` and `years`, as the other ages do.
- **`ever_recorded` gets no kind**: its 3 figures are `ever_had`. The kinds differ by the time they cover (now, a period, ever). That the
  figure comes from records is how it was counted, and `note` says so.
- **`unclear` gets no `trait_match`**: the curators use it for one condition (ADHD, 27 figures) and say not to show it, so those rows stay out.

**Revised 2026-12-30 for the review round** ([ROADMAP_0_16](../history/ROADMAP_0_16.md) § The review round of 0.16). The table above carries the first two:

- **`statistic` is not asked of an age row without a `value`**: a range with no middle, or an absence, has no median or mean to name.
- **`close`, `broader` and `narrower` need a `trait`**, since an empty one is the section itself.
- **`withheld` needs a `source` or a citation**: it says that a source hid the count.

**Refused:** one table for both, since most columns of the second mean nothing in the first; a wide row per condition, where
a new kind of figure needs a new column; a boolean `suppressed`, which has no unknown.
