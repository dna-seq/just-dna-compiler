# `fgf5_dog_long_hair` — a dog module, the proof for the species block

**What this shows:** a module can say which organism it annotates. It states `species: 9615` (the
domestic dog's NCBI taxon id) on `genome_build: ROS_Cfam_1.0`, and its one variant sits on chromosome
32, a contig no human assembly has. It is the proof module PROPOSAL_0_14 § 12 asks for (D31): it
validates, compiles, reverses and recompiles to the same digests, `module_species` reads 9615 as
stated, and every enricher pass that only knows human sources refuses it.

## The data

One variant in `FGF5`, the long-hair variant OMIA lists as `Lh1` for the dog (OMIA 000439-9615):

| | |
|---|---|
| rsID | `rs851828354` |
| `ROS_Cfam_1.0` | 32:4,533,621 G>T (authored here) |
| `CanFam3.1` | 32:4,509,367 G>T (`NC_006614.3:g.4509367G>T`, not authored) |
| protein | `NP_001041594.1` p.Cys95Phe (`NM_001048129.1` c.284G>T) |

The row names residue 95 on the RefSeq protein. Ensembl's `ROS_Cfam_1.0` transcript
`ENSCAFT00845031580` numbers the same codon 97 (c.290G>T), so the two numbers are one residue counted
on two proteins. The module annotates one genotype, `T/T`, the long-haired one, as `neutral`: long hair
is a coat trait, not a health finding.

The coordinates are authored with the rsID, so the row is placed without any resolver and no
`resolution.csv` exists. None should: every resolution link the enricher knows is a human source.

## How it was built

```bash
just-dna-compiler validate reference_examples/fgf5_dog_long_hair --strict
just-dna-compiler close reference_examples/fgf5_dog_long_hair
just-dna-compiler compile reference_examples/fgf5_dog_long_hair data/interim/fgf5_dog/a1 --strict
just-dna-compiler reverse data/interim/fgf5_dog/a1 data/interim/fgf5_dog/rev1
just-dna-compiler compile data/interim/fgf5_dog/rev1 data/interim/fgf5_dog/a2 --strict
```

Both compiles print the same `digest` and `content_signature`. `enrich` was not part of the build: run
against a copy, it declines (below) and writes nothing.

## What it exercises

- **The species travels as stated.** `manifest.json` carries `species: 9615` and `species_name` at its
  top level beside `genome_build`, reverse writes both back into `module_spec.yaml`, and
  `module_species(manifest)` answers `species=9615, source="stated"`. A consumer asks that function
  rather than reading the keys ([INTEGRATION_0_14](../../docs/history/INTEGRATION_0_14.md)).
- **A chromosome above 22 is a place on this assembly.** `32` is in `ROS_Cfam_1.0`'s contig set and in
  no human assembly's, and it survives compile and reverse unchanged.
- **The human-only passes refuse.** Every pass whose declared coverage (`PASS_SPECIES`) is human refuses
  before it reads anything else, with `<command> (<pass>) cannot use <source> for stated species 9615.`
  (for example `gene-metrics (enrich_gene_metrics) cannot use gnomAD for stated species 9615.`; the CLI
  prefixes `REFUSED: `), and writes nothing. `enrich` declines its human links instead, exits 0 and
  writes nothing. `literature` is the one pass not gated on species, since a paper is identified by its
  citation and not by the organism studied. Offline it accepts the module and records its citation
  checks as skipped, for want of a PubMed snapshot.

`compiler/tests/test_fgf5_dog_example.py` and `enricher/tests/test_fgf5_dog_example_refusals.py` hold
each of these.

## What building it found

Nothing in the code needed a change. Two things are worth knowing when authoring another species:

1. **The rsID keys the row and no source here can check it.** `variant_key` is `rs851828354`, as for any
   row with an rsID. The id is the one OMIA lists. The enricher's rsID checks are human-only and refuse, so nothing in this workspace verifies the id
   against the coordinate. The authored coordinate is the claim a consumer can check.
2. **OMIA names no licence.** Its pages carry a University of Sydney copyright notice and a citation
   request on the pages read here; the footer's University disclaimer page was not read. The licence row
   therefore leaves the terms blank and records the citation OMIA asks for. Blank terms never gate: the
   compile passes under `--strict`, and the manifest lists the source under
   `sources.unknown_terms_sources` with `commercial_use` unknown.

## Sources, and how each was checked

The two abstracts were read on PubMed (through NCBI efetch) on 2026-12-24. Each conclusion is worded
from its abstract alone, and no row quotes an article. OMIA's variant table for 000439-9615 and its
citation page were read the same day.

| Row | Citation | Identifier |
|---|---|---|
| `variants.csv`, `studies.csv` | Housley and Venta 2006, *Anim Genet*: "The long and the short of it: evidence that FGF5 is a major determinant of canine 'hair'-itability" | PMID 16879338 |
| `studies.csv` | Cadieu et al. 2009, *Science*: "Coat variation in the domestic dog is governed by variants in three genes" | PMID 19713490 |
| coordinates, rsID, residue | OMIA, Online Mendelian Inheritance in Animals, 000439-9615 | doi:10.25910/2AMR-PV70 |

Housley and Venta's abstract describes the Cys-to-Phe change in a highly conserved region of FGF5 and
its association with hair length across 218 dogs from 16 breeds (three fixed for long hair, eight for
short hair, five segregating); it gives no residue number, which is
why the residue is OMIA's. Cadieu et al.'s abstract names FGF5 as one of three genes behind most coat
phenotypes in purebred dogs, not this variant, and its study row says so.
