# Compile a module

A spec directory in, a parquet artifact plus `manifest.json` out. This page is the operator's order of
operations; [COMPILER.md](COMPILER.md) is the reference behind it — the validation ceiling, the full
pipeline, the resolution matrix and the warning-text catalogue a consumer greps.

## The spec directory

```text
my_module/
├── module_spec.yaml     the header: title, name, genome_build, species, defaults
├── variants.csv         one CSV per table kind — only the kinds you use
├── studies.csv
├── meta.csv             optional (since 0.8): statements about rows of the other tables
├── resolution.csv       injected by the enricher, not authored by hand
└── licensing.csv        who the data came from and what you may do with it
```

!!! warning "`licensing.csv` is the current spelling; `sources.csv` is the old one"

    Both are accepted and read identically, but `sources.csv` is deprecated and is **removed at 1.0**,
    so write `licensing.csv` in anything new. A module carrying *both* is refused. The old name
    collided with the `source` *column* that means "which link answered" in other tables, which is
    what the rename fixes.

    The compiled side keeps the old name for the whole 0.x line: `licensing.csv` becomes
    `sources.parquet` and `manifest.sources`, because those are inside `artifact.digest` and published
    keys, so renaming them is a removal and waits for the major. A module therefore reads
    `licensing.csv` → `sources.parquet` → `manifest.sources`, and that inconsistency is deliberate.

**One CSV = one concern.** A module includes only the table kinds it needs; there is no schema where
a PGx module carries GWAS columns on every row. `just-dna-compiler template <kind>` prints a
header-only CSV generated from the live models, and `requirements <kind>` says what you must supply:

```bash
just-dna-compiler template repeat_alleles.csv > repeat_alleles.csv   # requirements go to stderr
just-dna-compiler requirements variants.csv
just-dna-compiler scaffold ./my_module --kind variants.csv --kind studies.csv   # never overwrites
```

`scaffold` writes `module_spec.yaml` plus one stub CSV per `--kind`; with no `--kind` it writes the
header file alone. Run it again with another `--kind` to add a table. The stubs carry a `<<REPLACE>>`
placeholder wherever a person has to decide, so the directory cannot compile until they have:

```text
  error: module_spec.yaml []: Value error, unreplaced template placeholder '<<REPLACE>>' in module_spec.yaml: module.description, module.name, module.report_title, module.title. Replace the value, or delete the row if you do not need it.
  error: variants.csv line 2 []: Value error, unreplaced template placeholder '<<REPLACE>>' in VariantRow row: conclusion, genotype, rsid, state. Replace the value, or delete the row if you do not need it.
  error: studies.csv line 2 []: Value error, unreplaced template placeholder '<<REPLACE>>' in StudyRow row: pmid. Replace the value, or delete the row if you do not need it.
  error codes: module_spec_rejected=1, row_rejected=2
  warning: This module records no closure: nothing in it states that authoring is finished, so a consumer cannot tell a spec still being edited from one its author considers done. Run `just-dna-compiler close <spec-dir>` when the module is complete — closing is a deliberate act, it is never stamped by a passing check, and editing any authored file afterwards drops the closure again. Compiling without one is a warning today; requiring it is filed for 1.0 (RM73).
INVALID: my_module
```

`describe <kind>` emits the full machine description — columns, options, requirements — and
`reference` prints the authoring reference for every model at once. Those four commands are the
schema's own voice; a hand-written column table beside them goes stale on the next release.

For the same material as a page rather than as stdout, the site carries one **table reference** per
kind — what the table is grained on, who writes which cell, what it becomes in the artifact, and the
symptom when it goes wrong. Every one is generated from the live models, so a new table kind gets a
page by construction; they are built rather than committed, so these are absolute links:

| Table | Page |
|---|---|
| `variants.csv` | [tables/variants/](https://just-dna.life/just-dna-compiler/tables/variants/) |
| `studies.csv` | [tables/studies/](https://just-dna.life/just-dna-compiler/tables/studies/) |
| `licensing.csv` | [tables/licensing/](https://just-dna.life/just-dna-compiler/tables/licensing/) |
| `overrides.csv` | [tables/overrides/](https://just-dna.life/just-dna-compiler/tables/overrides/) |
| `resolution.csv` | [tables/resolution/](https://just-dna.life/just-dna-compiler/tables/resolution/) |
| `meta.csv` (since 0.8) | [tables/meta/](https://just-dna.life/just-dna-compiler/tables/meta/) |
| `model_organisms.csv` (since 0.8) | [tables/model_organisms/](https://just-dna.life/just-dna-compiler/tables/model_organisms/) |
| `heritability.csv` (since 0.16) | [tables/heritability/](https://just-dna.life/just-dna-compiler/tables/heritability/) |
| `condition_facts.csv` (since 0.16) | [tables/condition_facts/](https://just-dna.life/just-dna-compiler/tables/condition_facts/) |
| `ancestry_markers.csv` (since 0.16) | [tables/ancestry_markers/](https://just-dna.life/just-dna-compiler/tables/ancestry_markers/) |

Each carries a `#columns` anchor for the column list alone. The pages are named for the **current**
spelling, so `sources.csv`'s page is `tables/licensing/`.

## Say which organism (since 0.14)

`module_spec.yaml` states the organism as an NCBI taxon id in `species:`, beside the assembly in
`genome_build:`. `scaffold` writes `species: 9606` and `genome_build: GRCh38`, so a module for another
organism changes both. A module with no `species:` line still compiles, in either mode, but draws the
`missing_species` warning every time; for a human module the fix is the one line `species: 9606`, and
it moves neither `digest` nor `content_signature`. A taxon id other than 9606 is part of
`content_signature`; `species_name:` is an optional display label and is not. The rules, including
which assemblies are known and what each one's contigs are, are in
[COMPILER § Species and assembly](COMPILER.md#species-and-assembly-014-rm652-and-rm666) and
[SCHEMAS § Module species](SCHEMAS.md#module-species-014-rm652).

`reference_examples/fgf5_dog_long_hair` is a dog module: `species: 9615` on `genome_build: ROS_Cfam_1.0`,
with its one variant on chromosome 32, which no human assembly has. On a copy of it:

```bash
just-dna-compiler compile ./fgf5_dog_long_hair ./fgf5_out --strict
```

```text
compiled: fgf5_out
digest: sha256:5911261bb6e5c59483a76b7d3f40d07efde5214a0b5b30b0af00127738744ebf
content_signature: sha256:d039608067825d5f17c4b79ae3fdeb883d85516f9406ec1fe7f0a812376067c2
resolution_mode: strict  fully_resolved: True (over 1 variant row(s), every position authored, so nothing needed resolving)
```

The module authors its coordinates, so it compiles under `--strict` with no `resolution.csv`. An animal
module has to author them: the compiler fills positions from `resolution.csv` on GRCh38 only, whatever
the species. `manifest.json` carries `species: 9615` and `species_name` beside
`genome_build`, and `reverse` writes both back.

The species and the assembly have to agree. Three edits, each to a fresh copy and checked with
`just-dna-compiler validate ./fgf5_dog_long_hair` (which refuses whatever `compile` refuses), show what
is refused. Deleting the `genome_build:` line leaves a dog module on the human default, which is refused
before any row is read, with the dog assemblies the compiler knows:

```text
  error: module_spec.yaml: the module states species 9615 and no genome_build. The default is human GRCh38. State the assembly in genome_build. Known assemblies (3): CanFam3.1, ROS_Cfam_1.0, UU_Cfam_GSD_1.0.
  error codes: species_without_genome_build=1
INVALID: fgf5_dog_long_hair
```

Changing the taxon to the cat's (`species: 9685`, with `species_name:` removed) on the dog assembly:

```text
  error: module_spec.yaml: species 9685 disagrees with genome_build 'ROS_Cfam_1.0' (NCBI taxon 9615).
  error codes: species_disagrees_with_build=1
  …
INVALID: fgf5_dog_long_hair
```

And keeping the dog rows under a human header (`genome_build: GRCh38` and no `species:` line) refuses
the row, since chromosome 32 is not a contig of the stated build:

```text
  error: variants.csv line 2 [chrom]: Value error, chrom must be one of 1-22, X, Y, MT, got: '32'. A 'chr'/'CHR' prefix is accepted and stripped, and 'M'/'chrM' is accepted as a spelling of MT; an alt contig, scaffold, patch or decoy is not — this format keys on the primary assembly only
  error codes: contig_not_in_build=1
  warning: module_spec.yaml: missing species. Add 'species: 9606' or the NCBI taxon id for your organism. If the module was closed, run 'close' again after the edit. A module published before 0.14 needs no edit because it already reads as human.
  …
INVALID: fgf5_dog_long_hair
```

Where the second and third blocks show `…`, the run also printed the stale-verification and no-closure
warnings that any edit to a closed module draws. If you add `species:` to a module you had closed, run
`just-dna-compiler close <spec-dir>` again afterwards.

A fourth copy keeps the dog assembly and deletes only the `species:` and `species_name:` lines. The
compiler does not refuse it: `validate` and `compile --strict` both pass, and the missing-species
warning names the taxon of the stated assembly rather than the human one:

```text
  warning: module_spec.yaml: missing species. Add 'species: 9615' or the NCBI taxon id for your organism. If the module was closed, run 'close' again after the edit.
```

The enricher does refuse it, since 0.15: the assembly never stands in for a species declaration. On the
same copy, `just-dna-enricher enrich ./fgf5_dog_long_hair --offline`
exits 1 and leaves the spec untouched:

```text
REFUSED: enrich uses Ensembl, ClinVar, ClinVar-GKM, gnomAD, dbSNP, PGS Catalog, CIViC, PubMind, GRCh38 reference sequence and IPD-IMGT/HLA, which covers humans only. fgf5_dog_long_hair/module_spec.yaml states no species, but its genome_build ROS_Cfam_1.0 is an assembly of NCBI taxon 9615 (Canis lupus familiaris). Add 'species: 9615' to module_spec.yaml.
```

0.14 warned there and went on to write human facts into the module. What the enricher does for a module
that states an animal species is in [Resolve, draft and enrich](ENRICHING.md).

## Validate first

```bash
just-dna-compiler validate ./my_module
```

`validate` runs the same checks over the spec and its injected resolution table as `compile`. It writes
nothing. Use it as the fast loop while authoring.

Since 0.8 it takes the compile's switches, `--strict`, `--resolve/--no-resolve` and
`--ba1-threshold`, so pass it what the compile will get. A green `validate --strict` then means
`compile --strict` will not refuse:

```bash
just-dna-compiler validate reference_examples/longevity_studies --strict
```

```text
  warning: verification.json records 2 finding(s) across 1 check(s): dataset_currency (2 of 2). A finding is a disagreement between this module and a source, not a defect — the archive is the stale side often enough that this never fails a build. Read the record's `detail` for which rows, and record why the module is right in `provenance.json`'s `outranks` where it is.
  warning: 1 of 13 studies.csv rows state population without ancestry (e.g. rs2802292 (PMID 41837379)). Fill ancestry with the 1000 Genomes superpopulation codes the paper states. Several codes are allowed, and population keeps the text a code cannot say. A cohort no superpopulation covers stays uncoded by design and needs no edit.
  warning: 1 site(s) have conflicting study effect units after whitespace normalization (e.g. rs10455872 (4 units, e.g. '-ln(hazard ratio) per copy of the effect allele'; 'log odds of reaching the 90th survival percentile per copy of the effect allele'; 'years of life gained per copy of the effect allele' (+1 more))). Check the spellings in studies.csv or accept a null effect_unit in weights.parquet.
valid: reference_examples/longevity_studies
```

`hint` is the other read-only tool and the more interesting one: it inspects your authored rows and
reports what is wrong, what the model will rewrite, and **what is deliberately left to you**. It writes
nothing — the corrected text goes to stdout for you to use or ignore.

```bash
just-dna-compiler hint variants.csv --file ./my_module/variants.csv
```

`hint` reads one table at a time: name its kind, then pass the file with `--file` or a row inline with
`--row`. On `reference_examples/longevity_studies`' `variants.csv` it rewrites nothing and lists the
cells it leaves to the author, each with the check that would be made vacuous if a tool filled it:

```text
  info: [chrom] chrom is left to the author on purpose: compiler.resolution._verify (rsid vs coordinate) compares it against a source, and filling it from that same source would make the check vacuous
  …
variants.csv: 5 row(s), 0 normalized, 0 advisory, 6 finding(s)
```

A hint never fills a cell that a cross-examining check reads. That is not a limitation to work around;
a tool that filled it would be manufacturing the agreement the check exists to test.

## Compile

```bash
just-dna-compiler compile ./my_module ./out
```

| Flag | What it does |
|---|---|
| `--strict` | all-or-nothing: refuse rather than emit an artifact with unresolved positions |
| `--no-resolve` | do not use the injected `resolution.csv` at all |
| `--compression` | parquet codec, default `zstd`. Changes `artifact.digest`, never `content_signature` |
| `--compiled-by` | the provenance tag `verify` checks by default (e.g. `marketplace-server`) |
| `--strip-identity` / `--authority-key` | drop authority-owned identity keys on the way out |
| `--ensembl-reference` | record which reference the resolution table came from, in `manifest.compilation.ensembl_reference` (since 0.8) |
| `--ba1-threshold` | the allele frequency above which a pathogenic row draws the ACMG BA1 warning, default `0.05` (since 0.8) |

The compiler **never reaches the network**. Every coordinate it did not get from you
came out of the injected `resolution.csv`; with nothing injected it skips resolution and says so in a
warning rather than going to look.

### What `--strict` actually decides

`--strict` gates unresolved rows and specified contradictions, including a bound score whose computed
fingerprint differs from its pin. Most checks report in both modes, because a report and a refusal answer
different questions — and a few are documented as
**never** escalating under strict, the ClinVar `clin_sig` cross-check among them: a source re-curating
its own call is not grounds to refuse someone else's build.

Where the compiler cannot establish something, it withholds. It does not guess, and it does not write
the opposite value.

### The refusals new in 0.8

A spec 0.7 accepted can be refused by 0.8 in these cases. Every one below was produced by editing a
scratch copy of a reference example and running `validate`.

**Under `--strict` only**, a `resolution.csv` that places one rsID two ways, under its own key and
under a positional key at another coordinate (`rsid_placements_disagree`). It is what a table enriched
before the Ensembl snapshot switch and again after it, without `--rederive`, looks like:

```text
  error: rs10455872: resolution.csv holds two placement sets for this one rsID, under rs10455872 at 6:160589086 A>G [release ensembl-variation-2026_07_13-vep116.0]; and under 6:160589099:A:G at 6:160589099 A>G [release ensembl-variation-2026_07_13-vep116.0]. … Re-derive the table (`just-dna-enricher enrich <spec-dir> --rederive`) or delete resolution.csv and enrich again. Strict refuses until the table places each rsID one way: an artifact compiled from it can publish one identity at two places.
  error codes: rsid_placements_disagree=1
```

The same text is a warning without `--strict`. An rsID left unresolved because two authorities place it
as two different events is refused under `--strict` through the existing unresolved gate.

**In both modes**, a `pmid` cell holding only a DOI, a half-stated pair among the 0.8 columns, and an
HLA allele off IPD-IMGT/HLA's grammar on `allele_function.csv`:

```text
  error: studies.csv line 2 [pmid]: Value error, pmid names DOI(s) ['10.1101/2025.03.30.25324899'] and no PubMed ID. … Write the DOI in `doi`; if the work has a PubMed record, write its PMID here (`just-dna-enricher hint citation --doi 10.1101/2025.03.30.25324899` looks it up), and if it has none, write 'NONE' here. Got: '10.1101/2025.03.30.25324899'
  error: studies.csv line 3 []: Value error, stratum='sex' is set and stratum_level is empty — a stratum is written as both or neither …
  error: allele_function.csv line 2 [allele]: Value error, HLA-DRB1 is an HLA gene, so its allele must follow IPD-IMGT/HLA nomenclature: … Got: '*1501'
```

`pmid` = `NONE` with the work's DOI in `doi` is the accepted way to cite a work with no PubMed record,
such as a preprint. `reference_examples/longevity_studies` cites one that way and validates.
[INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 2 step 13 is the complete list.

### The refusals new in 0.11

0.11 adds no new kind of refusal to `validate`. What changes is what an offline `enrich` writes into
`resolution.csv`, which tables the withdrawn check reads, and the words of two strict refusals. Each block below was produced by editing a scratch copy of
`reference_examples/longevity_studies` (the first, of `apoe_epsilon`) and running `validate`.

**In both modes**, an rsID dbSNP lists as unsupported. 0.11's offline enrichment places it from dbSNP's last
GRCh38 record and marks it `rsid_status=withdrawn`. Since 0.12 (RM546) a withdrawn rsID that has a placement
compiles with a warning, `rsid_retracted_but_placed`, in both modes; it refuses only when no placement exists:

```text
  warning: dbSNP retracted rs429358 (fetched_at unknown, dbsnp_history_release dbsnp_157). The compile used the archived dbSNP placement.
```

The remedy is the module's: drop the rsID and keep the coordinates. The check now reads every table resolution
reads, not `variants.csv` alone: each positional table's `variant_key` and a study's `proxy_rsid` too.

**Under `--strict`**, a cache miss now names its likely cause. A miss the dbSNP history snapshot was never asked
about says so; one it was asked about says "dbSNP history was read and supplied no placement" instead:

```text
  error: strict compile: 1 variant(s) have unresolved genomic positions after resolution: rs10455872. A partial artifact would not be byte-reproducible; 1 rsID(s) are absent from the snapshot read: rs10455872. dbSNP may have merged or retired them. Re-derive with the dbSNP history snapshot. Compiling without strict publishes these rows unplaced. That is an author's choice, not a fix.
  error codes: unresolved_positions=1
```

**Under `--strict`**, an `ambiguous` row names the correction a sweep can apply, two update rows in
`overrides.csv`:

```text
  error: strict resolution: rs10455872: the resolution table marks this rsid ambiguous (candidates: rs10455872,rs999999999). The label is a deterministic pick among equals, not a fact; an all-or-nothing artifact should not rest on it. In overrides.csv, add two update rows for table=resolution.csv, subject=rs10455872, member=0: set field=rsid to the chosen rsID and field=status to resolved, or compile without strict.
  error codes: rsid_ambiguous=1
```

The pinned phrases of all three are in [COMPILER.md](COMPILER.md)'s warning-text catalogue, and
[INTEGRATION_0_11.md](history/INTEGRATION_0_11.md) § 1.1 to § 1.3 has the whole change.

## New tables in 0.8

Two authored tables are new, and `studies.csv` gained columns. All of them are optional. A module
carrying neither new table keeps those two out of its digest, but any module with a `studies.csv`
gets a new `artifact.digest` on a 0.8 recompile, because the parquet gained the columns.

- **`meta.csv`**: one row per statement about rows of the other tables, picked by a selector such as
  `variants[variant_key=rs10455872]`. A one-member row grades its rows (`tier`, on the scale
  `module_spec.yaml` names in `tier_scale:`, and `age_of_action`); a row joining members with `&` is a
  finding about the combination, which can replace its members' own findings when all of them match
  (`replaces` in the parquet). It compiles to `meta.parquet` and `meta_resolved.parquet`.
- **`model_organisms.csv`**: model-organism lifespan findings about a human gene, compiled verbatim to
  `model_organisms.parquet`. Annotation only: it reaches no weight, tier or meta row.
- **`studies.csv`** gained `sample_size`, `sample_unit`, `n_cases`, `phenotype_class`, `ancestry`,
  `age_min`/`age_max`/`age_of`, `stratum`/`stratum_level`, `proxy_rsid` and `effect_unit`.
  `requirements studies.csv` lists them.

Each has a reference example that compiles as it stands:

```bash
just-dna-compiler compile reference_examples/apoe_klvs_meta ./apoe_klvs_meta
```

```text
  warning: verification.json records 2 finding(s) across 1 check(s): dataset_currency (2 of 2). A finding is a disagreement between this module and a source, not a defect — the archive is the stale side often enough that this never fails a build. Read the record's `detail` for which rows, and record why the module is right in `provenance.json`'s `outranks` where it is.
  warning: 4 of 4 studies.csv rows state population without ancestry (e.g. rs429358 (PMID 31413261); rs7412 (PMID 31413261); rs10455872 (PMID 30642433) (+1 more)). Fill ancestry with the 1000 Genomes superpopulation codes the paper states. Several codes are allowed, and population keeps the text a code cannot say. A cohort no superpopulation covers stays uncoded by design and needs no edit.
  warning: 1 of 2 variants have no studies.csv row naming them by rsID or chrom:start:ref (e.g. rs2075650). Find a paper or drop the variant.
compiled: apoe_klvs_meta
digest: sha256:629a39e67f1644e10d5ea01d0820c9398525015134fcf3164dc211963d28d55e
content_signature: sha256:79305ea43a8773e6325f73441b4c0858c3a7669565f8cdaf9f3e13a840a32663
resolution_mode: best_effort  fully_resolved: True (over 6 variant row(s))
resolution_signature: sha256:576b454c5050039c6c36f70cbfb1e5c2e91ffb38af5097167662a5636c283c00
```

Its output directory holds `meta.parquet` and `meta_resolved.parquet` beside the per-table parquets.
`reference_examples/model_organisms` compiles to a `model_organisms.parquet`, and
`reference_examples/longevity_studies` exercises the new `studies.csv` columns.
[Use a compiled module](CONSUMING.md) shows what to read out of them.

## New authored fields in 0.10

Three optional authored additions. A module that states none of them
compiles to the same bytes as under 0.9; a 0.9 compiler or validator refuses one that states any of them
([INTEGRATION_0_10.md](history/INTEGRATION_0_10.md) § 1.0.1).

- **`panel_provenance:`** in `module_spec.yaml` records the gene selection a panel was drafted from:
  `genes`, `genes_unmatched`, `significance` and `reference_sha256`. It takes over the three fields of the
  deprecated `panel:` block. You do not type it: ClinVar `draft-panel` prints it, `--dry-run` included.
- **`effect_direction`** on `studies.csv` (`increase` or `decrease`) states which way the effect allele
  moves the trait, for a study that gives no size or beside one that does.
- **`conclusion_lay`** and **`conclusion_concise`**, beside `conclusion` on variants, diplotypes,
  pharmacogenomic variants and the measure-bin tables: the same claim worded for a lay reader and for a
  table cell. `requirements variants.csv` lists both as optional.

STRchive locus grades compile from the existing derived `gene_validity.csv` into
`gene_validity.parquet`. A 0.9 reader refuses the new `provisional` classification.

On a scratch copy of `reference_examples/pathogenic_clinvar`, the dry run prints the block to paste:

```bash
just-dna-enricher draft-panel ./pc_dry --gene HBB --dry-run
```

```text
would add: variants.csv 98, studies.csv 460 — in pc_dry
Paste into module_spec.yaml:
panel_provenance:
  genes:
  - HBB
  genes_unmatched: []
  significance:
  - likely_pathogenic
  - pathogenic
  reference_sha256: sha256:8cc9d5366fb12f6674d56c06b103780dbb4caeac7d0eb067d82b03ecb066fe8d
```

That run read `clinvar_2026-11-29`, the hub's ClinVar snapshot when it was made. Against `clinvar_2026-12-08`,
rebuilt with ClinVar's VCV XML, the same dry run says `would add: variants.csv 98, studies.csv 443` and the block
names `reference_sha256: sha256:cfdad8dd8215e51d385a34184fd20699dc840924182c14224bdf66d572e295e6`. Since 0.12 a
draft leaves out the papers ClinVar marks only as a submitter's method;
[Resolve, draft and enrich](ENRICHING.md#2-draft--rows-from-a-source) shows both runs.

Pasted into a fresh copy of the example, with nothing drafted, the block validates, and `compile` prints the same
`digest` and `content_signature` as the unedited example. The block sits outside both. The manifest
carries it as `panel_provenance`, and `reverse` writes it back into `module_spec.yaml`. When
`genes_unmatched` disagrees with `genes` or with the rows under the block's `significance`, validate and compile
warn. Here `genes_unmatched` was edited to name `HBB`, which has rows under that significance, and `HBG1`, which
`genes` does not name:

```text
  warning: panel_provenance: 1 genes_unmatched entries are absent from the requested genes (e.g. HBG1). Correct the requested or unmatched list.
  warning: panel_provenance: 1 genes_unmatched entries already appear in variants.csv under significance [likely_pathogenic, pathogenic] (e.g. HBB). To refresh the block, re-run draft-panel.
```

On a scratch copy of `reference_examples/longevity_studies`, one study row got `effect_direction` =
`increase` (its `beta` is positive) and the `rs429358` `C/T` row got both registers. It validates, and
compiles with a new `content_signature`, since a stated value is a claim. The registers land in
`annotations.parquet` beside `conclusion`, and `effect_direction` in `studies.parquet`. The original
example's `studies.parquet` has no such column, because every row leaves it blank. A direction that
contradicts the size's sign warns, here `increase` on a row whose odds ratio is 0.52:

```text
  warning: studies.csv: effect_direction disagrees with effect_size in 1 row(s): rs429358 (PMID 31413261): increase with OR 0.52
```

## New authored surfaces in 0.15

Two optional additions, and a module that states neither needs no edit. A 0.14 validator refuses a
`studies.csv` with a `breed` column. What an older compiler does with an `sv_extents.csv` it does not know
is in [INTEGRATION_0_15.md](history/INTEGRATION_0_15.md) § 1.

- **`breed`** on `studies.csv`: the breeds a non-human study's animals came from, as the paper names
  them. Separate several with `;` or `|`, never a comma, which many breed names contain.
- **`sv_extents.csv`**: how exactly a paper placed one symbolic allele of a `variants.csv` row (or, since
  0.16, of a `haplotypes.csv` row), as a range of starts, a range of lengths, and whether a larger call
  covering the allele counts. It compiles to `sv_extents.parquet`. `requirements sv_extents.csv` lists
  which columns go together.

On a copy of `reference_examples/fgf5_dog_long_hair`, the first study row got `breed` = `corgi`, the
abstract's word. It compiles under `--strict`, `studies.parquet` carries the cell as a list
(`["corgi"]`), and `content_signature` moves, since a stated breed is a claim. The same cell on a copy of
`reference_examples/longevity_studies`, a human module, draws a warning in both modes:

```text
  warning: 1 of 13 studies.csv rows state a breed on a human module (species 9606; e.g. rs10455872 (PMID 32678081)). breed is for a non-human study. If the module is about another species, state its species and genome_build; if it is human, clear breed and keep any cohort text in population.
```

`reference_examples/mt_common_deletion` places the 4,977 bp common deletion at m.8470 and notes that the
literature also reports it at m.8482, because a direct repeat flanks it. On a copy, one extent row states
that range:

```text
chrom,start,allele,start_min,start_max
chrM,8470,<DEL:4977>,8470,8482
```

`validate --strict` and `compile --strict` both pass, and the output directory gains `sv_extents.parquet`.
The parquet carries the row's cells, with `chrM` folded to `MT`, and adds the `variant_key` of the row the
extent describes (`MT:8470:N:<DEL:4977>`), with `variant_chrom` and `variant_start`. `content_signature` moves. `reverse`
writes the table back, with `chrom` as `MT`, and recompiling it reproduces the `digest`. Two more edits
show the checks. An extent naming `<DEL:5000>`, an allele no row of the module carries, warns:

```text
  warning: sv_extents.csv: 1 row(s) name an allele no variants.csv or haplotypes.csv row carries at that variant, so they describe nothing the module matches: MT:8470 <DEL:5000>. Check the allele's spelling and length against the variant's alts, genotype or effect_allele or the haplotype's allele, and the rsid or chrom + start.
```

A range that leaves out the row's own start is refused:

```text
  error: sv_extents.csv line 2 []: Value error, the start range 8480-8482 leaves out the row's own start 8470
  error codes: row_rejected=1
```

Since 0.16 an extent can describe an allele that only `haplotypes.csv` states. On another copy, the
deletion's `variants.csv` row was replaced by a `haplotypes.csv` row defining the same `<DEL:4977>` at
m.8470. The same extent compiles under `--strict` without the warning, and its `variant_chrom` and
`variant_start` come from the haplotype row.

The cross-table refusals are in [COMPILER § The structural-variant extent table](COMPILER.md#the-structural-variant-extent-table-015-rm688--checked-against-the-variant-rows),
the rule a consumer applies to a sample's call in
[SCHEMAS § When a sample's structural call is the row's allele](SCHEMAS.md#when-a-samples-structural-call-is-the-rows-allele-015-rm688),
and the consumer's side in [Use a compiled module](CONSUMING.md#matching-a-structural-call-015).

## Compiling an ancestry panel in 0.16

For frequencies, put `ancestry_markers.csv` and `ancestry_groups.csv` beside the module spec.
For PCA, pair `ancestry_loadings.csv` with `ancestry_axes.csv`. Without markers, include
`ancestry_people.csv` and the groups table too. With people, supply a singular value on every axis.
Before publishing, check the source terms for use of the reference people and record them in
`licensing.csv`. Check reference alleles against the assembly for both site tables. Add
`ancestry_parameters.csv` only for panel-specific settings. An older compiler can ignore files
it does not recognize, so use 0.16 or later even when the directory also contains a familiar table.

`scaffold` adds the files a panel cannot do without, and says why:

```bash
just-dna-compiler scaffold ./panel --kind ancestry_loadings.csv
```

```text
  note: ancestry_axes.csv added. ancestry_loadings.csv needs ancestry_axes.csv.
  note: ancestry_people.csv added. ancestry_loadings.csv needs ancestry_people.csv or ancestry_markers.csv.
  note: ancestry_groups.csv added. ancestry_people.csv needs ancestry_groups.csv.
  created: module_spec.yaml
  created: ancestry_loadings.csv
  created: ancestry_axes.csv
  created: ancestry_people.csv
  created: ancestry_groups.csv
panel: 5 created, 0 left untouched
```

`reference_examples/gnomad_ancestry_panel` is a frequency panel and a whole module: markers, groups and
the licence table, with no `variants.csv`.

```bash
just-dna-compiler compile reference_examples/gnomad_ancestry_panel ./gnomad_panel --strict
```

```text
compiled: gnomad_panel
digest: sha256:2ebc0cf26c7fa75cfa8fe19a9d9c9ae94aa919c72f685020c8e29e78d38df7a0
content_signature: sha256:aac09a8011ca4294f88e05bf0311ecb14ffe9ff18722793f4f70f92bbee4d409
resolution_mode: None  fully_resolved: True (over 0 variant row(s))
```

The zero variant rows are expected: a panel's sites are not variants the module reports on, so nothing is
resolved and nothing is counted in `manifest.stats`. The output holds `ancestry_markers.parquet`,
`ancestry_groups.parquet` and `sources.parquet`, and reversing and recompiling it reproduces the
`digest`. On a copy with `ancestry_groups.csv` removed, `validate` refuses:

```text
  error: ancestry_markers.csv needs ancestry_groups.csv.
  error codes: ancestry_groups_missing=1
```

The file combinations and every `ancestry_` refusal are in
[COMPILER § Ancestry panels](COMPILER.md#ancestry-panels-016-rm761) and its
[error codes](COMPILER.md#error-codes-014-rm378), the columns in
[SCHEMAS § Ancestry reference panels](SCHEMAS.md#ancestry-reference-panels-016-rm761), and the reader's
side in [Use a compiled module](CONSUMING.md#reading-an-ancestry-panel-016).

## Cited facts about a section in 0.16

Two optional tables carry published figures about a whole report section rather than about a variant.
Neither makes a module by itself.

- **`heritability.csv`**: a share, a range, a limit or a stated absence for a trait.
- **`condition_facts.csv`**: one population figure for a condition (a prevalence, an incidence, an age),
  or the reason there is none.

Each row names its section in `category`, the same cell the annotation rows use. On a scratch copy of
`reference_examples/grch37_build`, whose variant rows all have `category` = `metabolic`, `heritability.csv`
held one twin or family estimate for LDL:

```text
category,status,trait,kind,low,high,pmid
Lipids,estimated,LDL,twin_or_family,0.655,0.655,30498476
```

and `condition_facts.csv` one prevalence:

```text
category,status,kind,value,unit,pmid
Osteoarthritis,estimated,prevalence,12720,per_100000,31650125
```

`compile --strict` passes, writes `heritability.parquet` and `condition_facts.parquet`, and moves
`content_signature`. `reverse` writes both tables back and the recompile reproduces the `digest`. No
variant row belongs to either section, so each table draws a warning, among the ones the example draws
anyway:

```text
  warning: heritability.csv: 1 unused category name(s) (e.g. Lipids). Check the spelling against the module's annotation rows.
  warning: condition_facts.csv: 1 unused category name(s) (e.g. Osteoarthritis). Check the spelling against the module's annotation rows.
```

With the LDL row's `category` written as `metabolic`, its warning is gone. A figure that cites nothing is
refused. Without the `pmid`, the prevalence row gives:

```text
  error: condition_facts.csv line 2 []: Value error, a condition figure needs a source or a citation (pmid or pmid NONE with doi)
  error codes: row_rejected=1
```

What each `kind`, `status` and `interval` means is in
[SCHEMAS § Cited facts about a section](SCHEMAS.md#cited-facts-about-a-section-016-rm648-and-rm763), and the
compiler's checks in [COMPILER § Section facts](COMPILER.md#section-facts-016-rm648-and-rm763).

## What 0.16 newly refuses or warns about

**Under `--strict` only**, a second `variants.csv` row that states a wrong ALT. An indel inside a repeat can
be written at more than one position, and the enricher records which ALTs it found to be the table's event at
the coordinate the author wrote. 0.15.3 could apply the first row's verdict to every row at that coordinate.
0.16 applies it only to the ALTs it covers. Here two rows give `rs761191455` at `13:48041104 G`, the first
with ALT `GG` and the second with `GA`, in a scratch module whose `resolution.csv` places the variant at
`13:48041103 T>TG` and records agreement for `GG`:

```text
  error: strict resolution: rs761191455 authored as 13:48041104:G, but the resolution table maps it to ['13:48041103:T'] (reference disagreement). … The table records agreement for GG at this coordinate, but not for GA. Re-deriving judges this ALT against the reference again, and a wrong ALT stays refused. Correct the ALT if it does not spell the table's event.
  error codes: rsid_coordinate_disagrees=1
```

Re-deriving the table left the refusal in place. Correcting the second row's ALT to `GG` cleared it.
Without `--strict` the module compiles and the disagreement is a warning. The whole case is in
[INTEGRATION_0_16.md](INTEGRATION_0_16.md#corrected-derivations).

**In both modes**, a private file that has the name of a new table. Before 0.16 a `heritability.csv` of your own
notes was left out of the artifact with a notice. Now it is read as the table, and refused if its columns differ:

```text
  error: heritability.csv line 2 [category]: Field required
  error: heritability.csv line 2 [status]: Field required
  error: heritability.csv line 2 [my_notes]: Extra inputs are not permitted
  error codes: row_rejected=3
```

Rename the file. The eight names are in [INTEGRATION_0_16.md](INTEGRATION_0_16.md#behaviour-changes).

**A warning in both modes**, a logo whose first bytes are not those of its extension. A JPEG header saved as
`logo.png` still ships and moves neither hash, and 1.0 will refuse it:

```text
  warning: logo.png is not a PNG according to its leading bytes. Even matching leading bytes do not show that the rest of the file decodes. Replace the logo. Version 1.0 will refuse this mismatch.
```

A logo that cannot be read at all is refused, in either mode and before anything is written
(`logo_unreadable`).

**A warning in both modes**, derived rows from a source that does not cover the module's organism. On a copy of
`reference_examples/fgf5_dog_long_hair` with a human `gene_metrics.csv` put beside it:

```text
  warning: gene_metrics.csv contains derived rows of another species. 1 source(s) (e.g. gnomad) do not cover module taxon 9615. Check the species and remove stale rows before publishing.
```

The compiler removes nothing. The complete list of changes is in
[INTEGRATION_0_16.md](INTEGRATION_0_16.md#behaviour-changes).

## Author a prediction model by hand

Give the model a local name. In `model_terms.csv`, copy one term per counted allele from the paper. Identify
its locus by rsID or by chromosome and position, state the allele in the module build’s forward orientation,
and keep the sign of its coefficient. These terms can lead a module on their own with their outcome in
`meta.csv`. There is no need to manufacture a `variants.csv` row for each term.

For Lu et al.’s additive CAD score, the terms share the name `metaprs_cad_supplement` and leave the
class and covariate empty. Write one outcome row in `meta.csv` with
`members=model_terms[model=metaprs_cad_supplement]`, `link=identity` and `phenotype=coronary artery disease`.
The row cites PMID 35195259. Leave its conclusion empty because the consumer still has to compute the score.

For `link=multinomial_logit`, give each class its own outcome row with the same `model_terms[model=X]`
selector. Leave `versus` empty on the reference class and name it in `versus` on each other class. Copy each
non-reference class’s coefficients under its phenotype, including its intercept as a `covariate=constant`
term without a locus. The reference class has no terms.

Since 0.16 an additive score (`link=identity`) that is not bound to a Catalog score can also carry one
`covariate=constant` row beside its locus terms, for a score the paper starts at a number other than zero.
The 0.15 compiler refuses such a module, and so do readers on `just-prs` 0.12.8 or earlier
([INTEGRATION_0_16.md](INTEGRATION_0_16.md#old-reader-breaks)).

See the [authored model shapes](SCHEMAS.md#published-prediction-models-012).

A published area under the ROC curve goes in `score_references.csv` as `statistic=auc` (since 0.16). For a
multinomial model it is reported per class, so the row names the class in `phenotype`. On a scratch copy of
`reference_examples/hirisplex`, a row for `hirisplex_eye` without one is refused:

```text
  error: score_references.csv model 'hirisplex_eye': auc needs a phenotype declared for this model in meta.csv, found None.
  error codes: score_auc_phenotype_unmatched=1
```

With `phenotype=brown`, one of that model's outcomes in `meta.csv`, it compiles under `--strict`. For an
additive score, leave `phenotype` empty. The rules are in
[SCHEMAS § Published prediction models](SCHEMAS.md#published-prediction-models-012).

Review stubs before compiling. Leaving a counted allele undecided in a scratch copy produced this refusal:

```text
  error: model_terms.csv line 2 []: Value error, unreplaced template placeholder '<<REPLACE>>' in ModelTermRow row: effect_allele. Replace the value, or delete the row if you do not need it.
  error codes: row_rejected=1
```

On the finished [CAD example](REFERENCE_EXAMPLES.md#15-a-published-prediction-model), the README’s strict
compile ran on a copy with its stored resolution and pinned Catalog terms:

```bash
just-dna-compiler compile reference_examples/metaprs_cad out/ --strict
```

```text
  warning: verification.json records 3 finding(s) across 2 check(s): dataset_currency (2 of 2), rsid_currency (1 of 510). A finding is a disagreement between this module and a source, not a defect — the archive is the stale side often enough that this never fails a build. Read the record's `detail` for which rows, and record why the module is right in `provenance.json`'s `outranks` where it is.
  warning: model_terms.csv: 23 strand-ambiguous term(s) lack effect_allele_frequency: e.g. model 'metaprs_cad_supplement' phenotype None rs12027135; model 'metaprs_cad_supplement' phenotype None rs9309245; model 'metaprs_cad_supplement' phenotype None rs2861568 (+20 more).
compiled: out
digest: sha256:ee1ee4f38a569648f804f677d5becf8e318a9a848c5da580f16998145e3a340a
content_signature: sha256:5339da2b43c3db4fb6425a37296ae8786221b39bff2274b3e8f8269e34c49316
resolution_mode: None  fully_resolved: True (over 0 variant row(s))
resolution_signature: sha256:e454e571877a14ea4aa1bce247c53809ee8d64486cef226c33174d04f36d7eaf
```

The drafter saw the paper’s allele pairs. The compiler sees the authored or resolved site alleles and counts
biallelic A/T or C/G sites for `model_term_strand_ambiguous`. That is why its 23 here differ from the
drafter’s 57 palindromic terms. For a refused equation, duplicate placed locus or allele disagreement, use
the [model checks](COMPILER.md#the-meta-table-08--expansion-precedence-and-the-two-parquets). For a missing
Catalog base or an ambiguous edit, see the [bound-score compile pipeline](COMPILER.md#the-compile-pipeline).

An allele disagreement appears as `effect_allele_not_at_locus` or `positional_identity_contradicted`
in the [warning catalogue](COMPILER.md#warning-texts-a-consumer-keys-on) and can refuse a strict compile.
Look up a pin warning by `scoring_digest_unpinned` or a strict pin refusal by `scoring_digest_mismatch`.
For edits and their consequences, look up `catalog_term_overrides`, `altered_score_reference_withheld`
and `multiple_counted_alleles_at_site`. For a legacy coverage floor, see `match_rate_floor_deprecated`.
The [scored-model warning catalogue](COMPILER.md#scored-models-012-rm542) gives the text and severity.

## Read the manifest

```json
{
  "artifact": {
    "digest": "sha256:1327bd…",
    "files": [{"name": "haplotypes.parquet", "sha256": "sha256:b9144e…", "size": 13677}, "…"]
  },
  "content_signature": "sha256:343333…",
  "compilation": {
    "compile_success": true,
    "compiled_by": null,
    "compiler_version": "just-dna-compiler 0.16.0",
    "toolchain": {"polars": "2.2.0", "python": "3.14.8"},
    "warnings": ["…"]
  }
}
```

Every warning the compile emitted is carried into `compilation.warnings`, so the consumer reads the
same sentence you did. Those texts are an API — they are catalogued in
[COMPILER.md § Warning texts](COMPILER.md) precisely because integrations grep them.

## Sign it

`keygen` prints the public key alongside the private one it writes, so you never have to derive it:

```bash
just-dna-compiler keygen --out ./keys/private.pem
```

```text
private key: keys/private.pem (mode 600)
public key: GGorZF2yf8gKfK1XlPoh1c4toqVZmsxoNm3iIasrhrQ=
```

The key is unencrypted PKCS#8 and `keygen` refuses to overwrite. It bootstraps a key; it is not a
key-management system, and a publishing key belongs in whatever secret store you already run.

Sign the compiled artifact, then check it the way a consumer will:

```bash
just-dna-compiler sign ./out --private-key ./keys/private.pem
just-dna-compiler verify ./out --public-key 'GGorZF2yf8gKfK1XlPoh1c4toqVZmsxoNm3iIasrhrQ=' --no-require-marketplace
```

```text
verified: out
digest: sha256:1327bdd9a9578c3e2796dbd30c24e6dd2c6721f598872ca2c0bc404902497976  files: 3
signature: verified against the pinned key
```

The signature covers `artifact.digest`, which is already a hash over every file's hash — so one
signature covers every byte, and re-signing after an edit is impossible to forget: the digest moves
and the old signature stops verifying. Sign last, because anything that rewrites a parquet invalidates
it.

## Close the authoring phase

```bash
just-dna-compiler close ./my_module --by "your name" --private-key ./keys/private.pem
```

Authoring has an end. `close` writes a `closure` block into the module's `verification.json`, naming
the hash of `module_spec.yaml` and the authored CSVs **as they stand right now**, with newlines
normalized. Edit any of them afterwards and the hash moves, the compiler drops the closure, and the
module is open again. That is the point.

Three things about it worth knowing before you run it:

- **`validate` will never do it for you**, however cleanly it passes. A record stamped by whatever
  happened to run says only that something ran.
- **`--private-key` is what turns *someone closed this* into *this party closed this***, using the same
  key `sign` uses on a compiled artifact.
- **It refuses on a spec that does not validate, and does not refuse on warnings.** An unresolved rsID
  or an ungrounded threshold is a legitimate state to call finished.

`reverse` deliberately refuses to reproduce somebody else's closure into a spec it reconstructed — it
holds no authority to declare another party's work finished, and it says so at the time.

## Reverse and recompile

```bash
just-dna-compiler reverse ./out ./spec-again
just-dna-compiler compile ./spec-again ./out-again    # reproduces ./out
```

`compile → reverse → compile` reproduces the module, or `--strict` refuses. The round trip is lossless
and idempotent, and tests pin it — which is what makes an artifact a safe thing to hold: the authored
form is always recoverable from it.

Row **order** is preserved through the round trip because parquet bytes depend on it. Column order and
cell formatting are normalized rather than preserved — that asymmetry is intended.

## Where to go next

- **[COMPILER.md](COMPILER.md)** — the reference: validation ceiling, pipeline, resolution matrix,
  deterministic ordering, every warning text.
- **[Resolve, draft and enrich](ENRICHING.md)** — producing the `resolution.csv` this page injects.
- **[CLI reference](https://just-dna.life/just-dna-compiler/cli/)** — every command and
  flag, generated from the tools themselves. It is written at build time from the live command tree,
  so it exists on the site and not in this repository.
