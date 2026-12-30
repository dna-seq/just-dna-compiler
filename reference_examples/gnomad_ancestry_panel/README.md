# `gnomad_ancestry_panel` — an ancestry reference panel, and what a panel is not

**What this shows:** a module that carries a *detector's reference panel* and nothing else. It has no
`variants.csv`, annotates no genotype and names no person's result: `ancestry_markers.csv` holds the
sites, `ancestry_groups.csv` names the group at each position in their lists, and a reader supplies
the genome. It is the worked example for RM761, and for [D43](../../docs/DECISIONS.md): published
counts about a group are annotation, and "no sample data" means nothing about the genome being
annotated.

A detector needs two things this module separates. The **sites** and their per-group counts are
annotation, versioned and licensed like any other table. The **genome under test** never enters the
module: a reader counts `alt` in its own VCF and compares.

## How its sites were picked

The sites are chosen by a rule of this repository's own, run by
[`scripts/build-ancestry-example.py`](../../scripts/build-ancestry-example.py), rather than copied
from another project’s panel, so nothing here carries terms nobody has read. The rule is four steps:

1. **Candidates.** Every biallelic single-base substitution with an rsID in the local Ensembl
   variation snapshot's window `chr22:16,000,000-50,800,000`, keeping the first of any two within
   10,000 bp and dropping any position whose rsID states more than one ALT: the table holds one
   `alt` per position. The first 4,000 such candidates, with rsID accession numbers below 10,000,000,
   are the ones gnomAD is asked about.
2. **Counts.** gnomAD's joint dataset is asked about each candidate, through the enricher's own
   client, in its batches and under its 6-second pacing gate. A site is kept only when each of the
   eight selection groups (`afr`, `amr`, `asj`, `eas`, `fin`, `mid`, `nfe`, `sas`) has at least 1,000
   called alleles, so no marker rests on a group that was barely genotyped. `ami` and `remaining`
   are carried in `ancestry_groups.csv` and their counts are published, but neither selects a site:
   `ami` is a small founder group inside European ancestry, and `remaining` is no population at all.
3. **Common only.** A site is dropped unless its minor allele reaches 5% over all the groups together.
   Between two tiny frequencies F_ST is a ratio of noise: the first run of this script skipped this step
   and kept 45 sites whose largest pairwise F_ST was 0.002, because Ensembl's variation set is mostly
   rare variants.
4. **Selection.** Hudson's F_ST is computed for every pair of selection groups from those counts,
   and the sites with the largest pairwise maximum are kept, never two within 50,000 bp.

The run that produced the tables here asked for 300 markers and kept **78**: the 50,000 bp spacing
and the called-alleles floor, not the F_ST ranking, are what ended it, and the lever for a longer
panel is `--min-called`, not `--min-frequency` (2,383 of the drops were the called floor against 85
for rarity). Their largest pairwise F_ST runs from **0.024 to 0.618**, median 0.211, over
`chr22:16,808,098-50,744,057`.

**What this panel is not.** One window of one chromosome is not an ancestry detector: a real panel is
drawn from the whole genome, and just-dna-lite's builder does that over gnomAD's genome VCFs. This
example exists to show the tables' shape and to be compiled, reversed and recompiled under `strict`.

