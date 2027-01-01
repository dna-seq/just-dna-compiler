# 0.17: one direction per rsID where an insertion and a deletion share a place (RM674, RM785)

**Status: open, 2026-12-30, by the pm.** The design [ROADMAP_0_16](../history/ROADMAP_0_16.md) § Round 2 asked for before RM674 is
built again. *Measured* means run on 2026-12-30, offline, by a throwaway driver over v0.15.3's code with the review's own
scripts at rs746071566. The driver is not the build and is not kept.

**What a user gets.** A module that describes the longer insertion at such a site compiles whatever order its rows are in, and
every row sits on a locus that has its alleles. Today some orders are refused, and a homozygous longer insertion is put on
the deletion.

## 1. The site, and why four repairs failed

At 13:48037782 the source holds a deletion, `AGGAGTC>A`, and an insertion, `A>AGGAGTC,AGGAGTCGGAGTC`. Below, `A`, `M` and `L` are
the three alleles, shortest first. `A/M` can be read on either locus. `L` is an allele of the insertion only.

Each pass of RM674 and RM785 split the insertion into one locus per ALT, then chose a locus **for each genotype alone**. The
rows of one rsID then landed on different loci, whose `ref` differ, and the compile refused them; or a row landed on a piece
without its allele. Both faults come from those two steps, so this design takes neither.

## 2. The rule

**One rsID has one direction at a mirrored site, chosen from every allele the module states under it.**

1. Collect what every table states under the rsID for its rows without a coordinate: genotypes (`variants.csv`,
   `pharm_variants.csv`), alleles (`haplotypes.csv`), effect alleles (`model_terms.csv`). `*`, symbolic alleles and rows that state
   none are left out.
2. At a position whose loci are both an insertion and a deletion, ask of each direction whether its loci **under one `ref`** spell
   all of those alleles exactly. (Loci of two `ref`s never count together: their rows would disagree on the reference.)
3. **Exactly one does:** the other direction's loci are not candidates for any row of that rsID. The witness is not asked:
   a second source's agreement cannot put an allele on a locus that does not have it. The place still counts as mirrored for a row
   that authors its own coordinate, which keeps its claim to its event (RM449).
4. **Both do, or neither does:** nothing changes. 0.15.3's rules decide (the witness, RM449, RM453; the site's frame, RM381).

A locus is never split. `resolution.csv` keeps 0.15.3's shape, no column is added, and no `variant_key` is minted in a new way.

**One function, asked twice.** The enricher asks it before its hosting filter, so it no longer narrows by the first row alone; the
compiler asks it once, over the whole table, before any reader of it. It belongs in `just_dna_compiler.resolution`, which the
enricher already imports, and it takes the claims as an argument, so the two cannot collect them differently.

## 3. What was measured

| Set, fresh `enrich`, then `strict` | 0.15.3 | This rule |
|---|---|---|
| The 30 ordered pairs of the six genotypes | 22 pass | **30 pass** |
| The natural three genotypes, for `M` and for `L`, all 12 orders | 8 pass | **12 pass** |
| The round trip of each (digest and `content_signature`) | holds | holds |
| 0.15.3's own recorded table, not enriched again, 16 sets | `L/L` on the deletion | 16 pass, every row on a locus with its alleles |
| Haplotypes alone, five sets with `L` | all pass, `L` on the deletion | all pass, `L` on the insertion |
| Drug rows, alone and beside `A/M` in `variants.csv`, eight sets | all pass, `L/L` on the deletion in some, `A/M` moving with row order | all pass, all on the insertion |
| A haplotype beside zero to two genotypes, 24 sets | not compared | 24 pass, each on a locus with its allele |
| 700 generated tables around a mirror, some with a coordinate row | 55 pass `strict` | **64 pass; none worse in either mode**; every round trip holds |

The generated tables corrected the rule twice. A first form counted loci of two `ref`s together and forgot the coordinate row's claim;
four of 685 tables then did worse than 0.15.3. Rules 2 and 3 are the corrected form, and the 30 pairs, 24 haplotype sets and drug
rows ran on the first form, which decides the same there (one `ref` per direction, no coordinate row).

**Reach.** The 22 `resolution.csv` files in `reference_examples/` and `assets/` hold 14 mirrored sites. At all 14 both directions
spell every stated allele, so rule 4 applies and no compiled row moves.

## 4. Not in it: a verdict per ALT

RM674 as filed asks for something else: at such a site a witness holds `A>M` and `M>A`, but the insertion reads `unplaced`, because
nothing witnesses `L`. So a module stating only `A` and `M` is filled on the deletion, where RM449's rule for two witnessed
events would fill both and warn.

A trial with the insertion's verdict read over the stated alleles alone does that: each row is filled on both events, with the
30 pairs and 12 triples still passing. But it needs a derived column to carry which ALTs were witnessed, and it changes what
6,565 real sites compile to, from one row to two opposite ones. No module in hand has such a site, and nobody has reported one.
**It is parked as its own item**, and comes back when a real module states only the shared alleles at a site with a further,
unwitnessed ALT. That gate can be met without shipping it: the module shows itself by `rsid_genotype_reads_as_two_events`.

## 5. Charter

- **P3, P8:** no column, table, vocabulary member or requirement changes. A module that compiled still compiles.
- **P3, corrected derivation:** `L/L` moves from the deletion to the insertion on a recompile. The release declares it.
- **P7:** the choice reads authored alleles and the recorded loci only, both of which survive `reverse`; so the second lap makes it
  again.
- **P2:** the compiler still reads the injected table alone.

## 6. For the builder

1. **The acceptance test is the matrix**, in the suite: every ordered pair and the natural triples, in `variants.csv`, in
   `pharm_variants.csv`, as alleles in `haplotypes.csv`, and mixed. Any set 0.15.3 passes must pass; every filled row's alleles are at
   its locus; both digests hold through the round trip. The review's `fuzz.py` beside it, for the shapes the matrix lacks: two `ref`s in
   one direction, a coordinate row, a second position.
2. **A withheld direction is not tested.** If the direction that spells the alleles is one two sources dispute (RM267), the rsID
   should stay unresolved, never fall to the other direction. Choose before `placement.keeps` drops loci, not after.
3. **`--rederive` of one subject** must collect the claims of the whole module, not of the rows being re-derived.
4. A row that gains a longer allele can move its siblings' placement. INTEGRATION says so in one sentence.
5. An ordinary site with loci at different positions (RM807) is not touched.

**Rejected.** Splitting the locus and repairing the choice per genotype: four passes, each breaking what the last one fixed. Letting a genotype
follow its sibling only where the compile would refuse: the outcome would depend on the refusal, and a row alone would sit elsewhere
than the same row in company with no finding. Leaving 0.15.3 as it is: a wrong event is written under `strict` with nothing said.
