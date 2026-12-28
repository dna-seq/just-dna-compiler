# 0.16: a module that carries an ancestry detector's reference panel

**Status: open, 2026-12-28, by the pm.** The design behind [D42](../DECISIONS.md) ("a module may carry a detector's
reference panel; the detecting code never joins it"). It covers the ancestry half of 0.16 only; the minor's other items
have their own entries. § 5 waits on the person ([desk #1402](https://github.com/fogbank-isles/desk/issues/1402), its
default 2026-12-30). Facts marked *measured* were run on 2026-12-27 or 2026-12-28.

**What a user gets.** An ancestry panel is a list of places in the genome with how common each allele is in each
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
| `chrom`, `start`, `ref`, `alt` | yes | the site, in the module's build; one `alt` per row |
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

**Charter.** Three optional tables, minor-legal (Principles 3 and 8). Data only: no method runs from a module (Principle 1).
Nothing here fetches (Principle 2). Group frequencies are reference facts, no person's data.

## 5. The PCA half, waiting on desk #1402

PCA panels place a genome on axes using one number per site and axis (the loadings), then compare it with reference
people's positions. The loadings fit § 2's shape: `ancestry_loadings.csv`, a row per site with `ref`, `alt`, `mean`,
`std` and the list of loadings (all describing `alt`, as just-vcf's layout does), beside `ancestry_axes.csv`, a row per axis
with `axis_index`, `singular_value` and `correction`, its names too.
That gives the array-valued parameters a home. *Measured* with the real 1000 Genomes panel, 53,526 sites and 40 axes:
19 s of CPU, 0.6 GB at the peak, CSV 50 MB, parquet 22 MB (this one with the lists stored as text).

- **If the person says yes** to a table of reference people, loadings, axes and people are one item, for 0.16.
- **If no, or by default**, this seat recommends that the loadings wait too. No panel of a size this path takes can be
  used from its loadings alone, and a published table cannot be withdrawn. The loadings-only method, Privé's, has 5.8
  million sites.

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
moves the signature; the enricher's subject list of a panel module is empty; every existing example compiles to the same
bytes.

**Refused:** letting `frequencies.csv` alone make a module (§ 1); a row per site and group (§ 2); a column per group, since
a model's columns are closed; counts invented from frequencies; a frequency written into `faf95`.
