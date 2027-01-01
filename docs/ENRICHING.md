# Resolve, draft and enrich

The enricher is the only package that fetches anything. It does two jobs: it **produces** the
`resolution.csv` the compiler consumes, and it **drafts** rows from a source so you are not
transcribing a database by hand. [ENRICHER.md](ENRICHER.md) is the reference — the full resolver
chain, the check table, the rate limits, the caches and the open questions the code does not answer.

Everything here reports. Nothing here repairs your authored values.

**Check the species before running a pass.** If `module_spec.yaml` states `species: 9615`
(dog), `gene-metrics` exits 1 before using human gnomAD data, even with `--offline`:

```text
REFUSED: gene-metrics (enrich_gene_metrics) cannot use gnomAD for stated species 9615.
```

Check the taxon id in the message. If it is correct, skip the named human source.
`enrich` says which human links it declined. Online it places the module's rsIDs through Ensembl's own species and
writes those rows into `resolution.csv` (RM683); offline, or for a module whose positions are all authored, it leaves
the file as it was. On a copy of `reference_examples/fgf5_dog_long_hair`, offline:

```text
Resolver declined human links. enrich cannot use Ensembl, ClinVar, ClinVar-GKM, gnomAD, dbSNP, PGS Catalog, CIViC, PubMind, GRCh38 reference sequence and IPD-IMGT/HLA for stated species 9615.
resolution unchanged. Unresolved subjects: 0
rows: 0  fully_resolved: True (nothing needed resolving: no subject lacked an authored position; sources declined for species 9615)  sources: []
```

For an animal rsID, check the warnings even when it resolves. From 0.16 the species pass tests
the full reference span of a substitution. Another locus can survive a disagreement or a failed
read. In Python inspect `result.withheld_rsids` for mappings that left no new row and
`result.partially_withheld_rsids` for those with a fresh placement elsewhere. Both group
rsIDs by reason. On GRCh38, a warning about off-primary rows in `resolution.csv` means those loci were
skipped. Review older sidecars before publishing because a merge retains their earlier answers.

Since 0.15 a module that states no species while its `genome_build` is a known non-human assembly is refused by
every human-only pass, `enrich` and `enrich-and-compile` included, before anything is read or asked (RM706). The
build never stands in for the declaration; the message names the line to add. The same dog module with its
`species` lines removed:

```text
REFUSED: enrich uses Ensembl, ClinVar, ClinVar-GKM, gnomAD, dbSNP, PGS Catalog, CIViC, PubMind, GRCh38 reference sequence and IPD-IMGT/HLA, which covers humans only. dog_nospecies/module_spec.yaml states no species, but its genome_build ROS_Cfam_1.0 is an assembly of NCBI taxon 9615 (Canis lupus familiaris). Add 'species: 9615' to module_spec.yaml.
```

When a species refusal finds output that pass wrote earlier, it adds the files and their row counts. Here the
dog copy was given a one-row `gene_metrics.csv` by hand, standing in for a run made while the module still
looked human:

```text
REFUSED: gene-metrics (enrich_gene_metrics) cannot use gnomAD for stated species 9615. Found 1 existing sidecar for this pass: gene_metrics.csv (1 row). Delete files from human runs before compiling.
```

The refusal changes no file, and it sees only what the refused pass writes. Since 0.16 `validate` and `compile`
name such rows in every derived table, whichever pass wrote them, as a warning in both modes (RM741). On the same
copy, its row now naming `gnomad` as `source`:

```bash
just-dna-compiler validate ./dog_gm
```

```text
  warning: gene_metrics.csv contains derived rows of another species. 1 source(s) (e.g. gnomad) do not cover module taxon 9615. Check the species and remove stale rows before publishing.
  …
valid: dog_gm
```

A stated species that contradicts a known build stops every human-only pass, `enrich` included (RM742). The dog
copy with `species: 9606`:

```text
UNREADABLE: dog_contradicted/module_spec.yaml: species 9606 disagrees with genome_build 'ROS_Cfam_1.0' (NCBI taxon 9615).
```

You can still run `literature` to check
citations. A human module (`species: 9606`), or one with no species statement on a human or unknown build,
follows the usual steps below.

With the `supplements` extra, the [literature pass](ENRICHER.md#the-literature-pack-literaturepy-online-only)
also looks for quotes in files packed in a publisher’s `.tgz`, `.tar.gz` or `.zip`.
Check coverage for unread names such as `tables.zip/figures.xls`. A hit still counts,
but a miss stays open if any file went unread. Use `literature --rederive` to search
a pinned article again. The article shares a 100 MB default allowance and a limit of
200 files across archives. A second publisher archive inside the first stays unread.

One known issue of 0.16: the search skips a workbook's cell comments, text boxes, images, charts and embedded files,
and files attached to a PDF, without naming them as unread. A quote that stands only there is recorded as absent, so
open the supplement yourself before you drop a citation over such a miss
([known issues](INTEGRATION_0_16.md#3-known-issues), RM800).

## 1. Resolve — where coordinates come from

```bash
just-dna-enricher enrich ./my_module
```

It collects loci from the tables that ask for coordinates, including locus terms in `model_terms.csv`.
It works out which rows still need an rsID or a coordinate and writes `resolution.csv` beside the spec.

For a score bound in `pgs.csv`, see [Bring in a published score](#bring-in-a-published-score).

The chain is **first-hit-wins**, in this order:

1. **What is already there.** A `resolution.csv` beside the spec is authoritative and never clobbered.
   A `variant_key` it already covers is skipped entirely. That holds for variants the module still names.
   For any other, a run that writes the table keeps a `source=manual` row, because no source can give a hand
   placement back, and drops the rest; it names both (RM569). Delete the `manual` row yourself if its variant
   is gone for good: no run removes it.
   **So an enricher upgrade that corrects a resolution does not reach a table you already have.** After
   one (RM251 and RM268 are two), run `just-dna-enricher enrich --rederive ./my_module`: it re-asks every
   subject, replaces what was answered, keeps rows it could not re-ask, and reports what changed.
   Deleting `resolution.csv` and re-running also works, but loses that report. See
   [After the 0.8 snapshot switch](#after-the-08-snapshot-switch) below.

   Since 0.9 a re-derive can be scoped. `--rederive-subject KEY` (repeatable) re-asks only the named
   `variant_key`s and carries every other row of `resolution.csv` byte for byte, and `--verify-written-only`
   runs the row checks over the fresh rows only, each record in `verification.json` opening
   `Verification scoped to fresh resolution rows.`:

   ```bash
   just-dna-enricher enrich ./my_module --rederive-subject rs1800562 --verify-written-only
   ```

   ```text
   enriched: my_module/resolution.csv
   rows: 12  fully_resolved: True  sources: ['cache']
   Answer store https://eutils.ncbi.nlm.nih.gov/entrez/eutils?db=snp release=Build250306-1408.1 stored=0 live=1
   Answer store seqrepo+https://services.genomicmedlab.org/seqrepo release=SQ.0iKlIQk2oZLoeOG9P1riRU6hvL5Ux8TV stored=0 live=1
     …
     compared recorded subjects: rs1800562
   ```

   Run on a copy of `reference_examples/hfe_hemochromatosis`, whose answer had not moved. One cell of the
   table did: rs1800562's `placement_witness` came back `clinvar+clinvar_gkm` where the example records
   `clinvar`, because the machine also held the ClinVar-GKM lane, which then witnessed the placement too.
   A subject whose answer moved is listed as a drift, as `--rederive` lists one.
2. **Local Ensembl cache** — DuckDB lookups, offline. Since 0.8 this is the split snapshot
   (dbSNP 157 / VEP 116, `just-dna-seq/ensembl_variations_split`).
3. **HuggingFace snapshot** — fetched if no cache is present. A static slice of popular rsIDs, not a
   canonical reference, so a miss falls through rather than answering.
4. **ClinVar snapshot** — for what Ensembl missed. It sits *after* Ensembl deliberately: `alts` is a
   resolution fact that flows into the artifact digest, and Ensembl carries every dbSNP allele where
   ClinVar carries only its submitted ones. A variant both know keeps the Ensembl answer, so no
   already-compiled module's digest moves.
5. **Live Ensembl** — REST, paced under Ensembl's published budget.
6. **gnomAD** — last.

Since 0.10 the live answers (Ensembl REST, NCBI E-utilities, remote seqrepo) are kept in a per-host
answer store, **on by default**, at `live-answers.sqlite3` under the cache base. Set
`JUST_DNA_ANSWER_STORE` to a file or an existing directory to put it elsewhere. Each source is asked its
release once per run, and while that release is unchanged a later run, for this module or another, reads
the subjects already asked from the store. The `Answer store` lines show which route answered. The run
above, repeated on a second copy:

```text
Answer store https://eutils.ncbi.nlm.nih.gov/entrez/eutils?db=snp release=Build250306-1408.1 stored=1 live=0
Answer store seqrepo+https://services.genomicmedlab.org/seqrepo release=SQ.0iKlIQk2oZLoeOG9P1riRU6hvL5Ux8TV stored=1 live=0
```

To bypass the store for one command, pass `--no-answer-store` before or after `enrich`. Repeating
the scoped run above with that flag shows how many subjects each source was asked live:

```bash
just-dna-enricher enrich ./my_module --rederive-subject rs1800562 --verify-written-only --no-answer-store
```

```text
Live lookups (answer store off) https://eutils.ncbi.nlm.nih.gov/entrez/eutils?db=snp live=1
Live lookups (answer store off) seqrepo+https://services.genomicmedlab.org/seqrepo live=1
```

To turn the store off for the shell, use `export JUST_DNA_ANSWER_STORE=`.
[Store settings and keys](ENRICHER.md#the-live-answer-store).

Every row now names the release that answered it in `source_release`
(`ensembl-variation-2026_07_13-vep116.0` for the split snapshot, `clinvar_<date>` for ClinVar,
`ensembl_116` for live REST). An empty cell means not recorded, never current.

Every rsID the enricher places is also put to a second authority, the ClinVar snapshot and
ClinVar-GKM (and online, for an indel neither holds, Ensembl REST). A placement two authorities give
as two different events is withheld: that locus gets no row, and `--strict` refuses an rsID it leaves
unresolved. `resolution.csv`'s `placement_witness` and `placement_verdict` record who was asked and
what they said. ClinVar-GKM is read from `--clinvar-gkm-cache`, `$JUST_DNA_CLINVAR_GKM_CACHE` or the lane under the cache
base, and never downloaded by `enrich`.

### After the 0.8 snapshot switch

0.8 moved the Ensembl lane to a new snapshot, and a table you already have keeps the old answers until
you re-derive it. Move the cache once per machine, then re-derive each module online:

```bash
just-dna-enricher cache pull --only ensembl     # once per machine; budget 14.5 GB
just-dna-enricher enrich --rederive ./my_module
```

`cache pull` trusts a cache whose pull record already names the new repo, so on a machine that has
moved it finishes at once:

```text
  ensembl: <base>/ensembl_variations
on disk: ensembl
```

(`<base>` stands for the cache base directory the run printed.)

Run against `reference_examples/hfe_hemochromatosis` as it stood at v0.7.3, the re-derive reports
each subject whose answer changed (one shown):

```text
  re-derived: rs1800562: rs1800562|rs1800562|6|26092913|G|A|GRCh38|0 → rs1800562|rs1800562|6|26092913|G|A,T|GRCh38|0 (gained an allele: every recorded event is still answered, and the source names one more)
```

Read that diff before you compile: resolutions move as data, so `artifact.digest` moves where a fill
changed, while `content_signature` does not. Here dbSNP 157 lists a second ALT at the site. A module
enriched before the switch and again after it **without** `--rederive` holds two placement sets for one
rsID, and `compile --strict` refuses it (`rsid_placements_disagree`, see
[Compile a module](COMPILING.md#the-refusals-new-in-08)).

Since 0.11 a subject whose fresh answer has no position, where the recorded row had one, is reported as
`lost placement: the fresh answer has no position` (the `DRIFT_CASES` member `lost_placement`), where 0.10 called it
a lost allele.

### After a 0.16 preview build, or an edited ALT

When an authored coordinate is spelled differently from the resolved one, `enrich` records in `resolution.csv` whether
the two are one event (`authored_event`) and for which coordinate and ALTs (`judged_coordinate`), and
`compile --strict` builds on that verdict. An ordinary `enrich` keeps a verdict once it is recorded. Re-derive when a
preview build of 0.16 wrote the table, and after you edit an ALT:

```bash
just-dna-enricher enrich --rederive ./my_module
```

The reference has to be readable for a shifted indel: online, or offline with your own FASTA
([below](#offline-indels-against-your-own-grch38-fasta)). A module whose respelled variant an earlier 0.16 build left
without a verdict compiles under `strict` again after that (RM747, RM783, RM808).

Re-deriving does not rescue a wrong ALT. Since 0.16 `strict` refuses a second `variants.csv` row that states an ALT
for another event at the first row's coordinate, where 0.15.3 could compile it on the first row's verdict. Here two
rows author rs761191455 at `13:48041104 G`, the first with ALT `GG`, the second with `GA`. The Ensembl snapshot places
the insertion one base left, at `13:48041103 T>TG`. (Run offline on a scratch module, with a one-row Ensembl snapshot
and the reference bases read from the repository's recorded window, `assets/grch38_rm375_nudt15_window.json`, in place
of a FASTA.)

```bash
just-dna-enricher enrich ./nudt15 --offline --ensembl-cache ./ens --rederive
just-dna-compiler compile ./nudt15 ./out --strict
```

```text
enriched: nudt15/resolution.csv
rows: 1  fully_resolved: True  sources: ['cache']
…
  error: strict resolution: rs761191455 authored as 13:48041104:G, but the resolution table maps it to ['13:48041103:T'] (reference disagreement). … The table records agreement for GG at this coordinate, but not for GA. Re-deriving judges this ALT against the reference again, and a wrong ALT stays refused. Correct the ALT if it does not spell the table's event.
  error codes: rsid_coordinate_disagrees=1
  …
COMPILE FAILED: nudt15
```

The refusal was the same before and after the re-derive. With the second row's ALT corrected to `GG` (and its
genotype to `G/GG`), the same two commands compile the module. The judgement's rules are in
[ENRICHER.md](ENRICHER.md#two-spellings-of-one-event-the-enricher-judges-the-compiler-trusts-rm375-08), and what 0.15.3 did is in
[Integrating 0.16](INTEGRATION_0_16.md#corrected-derivations).

### Three outcomes, not two

A lookup answers with loci, answers with *nothing found*, or **could not be asked**. Those are
different facts and the table records them differently — an unreachable rsID leaves **no
`resolution.csv` row at all**, rather than a row claiming absence.

This matters most under `--offline`, where "nobody asked" is the common case:

```bash
just-dna-enricher enrich ./my_module --offline    # cache-only, never touches the network
just-dna-enricher enrich ./my_module --strict     # fail unless every variant resolves
```

`--strict` refuses rather than half-writing: an enrich run is a transaction, and a refused one commits
nothing.

### Offline indels against your own GRCh38 FASTA

Since 0.10 an offline run can check REF, left-align indels and mint their VRS ids against a GRCh38 FASTA
you provide; no lane publishes one. Unpack it and index it once: `fasta index` writes the five-column
`.fai` beside it, the same bytes `samtools faidx` writes. Run on a copy of the repository's
mitochondrial fixture (`assets/grch38_mt_fasta/`; a whole genome is indexed the same way):

```bash
just-dna-enricher fasta index ./ref/Homo_sapiens.GRCh38.dna.primary_assembly.MT.fa
```

```text
ref/Homo_sapiens.GRCh38.dna.primary_assembly.MT.fa.fai (1 contig)
```

Then pass the genome as a `fasta+file://` URI with an absolute path:

```bash
just-dna-enricher enrich ./my_module --offline --sequence-uri fasta+file:///abs/path/GCF_000001405.40_GRCh38.p14_genomic.fna
```

Each contig is checked against its GRCh38 refget digest before it is read, and one that does not match
stays unread, named in the report. NCBI's `GCF_000001405.40` binds all 25 primary contigs. Not every
GRCh38 FASTA does: Ensembl's whole-genome `Homo_sapiens.GRCh38.dna.primary_assembly.fa` binds 10 of 25
(4, 5, 8, 11, 14, 15, 18, 19, 20 and MT, measured 2026-12-07), and UCSC's `hg38.fa` 10 of 25 (measured
2026-11-27), so an offline run given either leaves the other 15 contigs unread. Online (no `--offline`),
since 0.12 those 15 are read from seqrepo instead, as a run with no FASTA reads them, and the report
says `compared N row(s) against local FASTA, and seqrepo for the contigs it does not bind` (RM504). The cause is the assembly's spelling:
GRCh38 carries 99 IUPAC ambiguity codes (letters other than A, C, G, T and N), all on those 15, and both files
write N there; with those 99 bases read as N, each file equals NCBI's on every contig (measured 2026-12-10). The
refget digests are taken over the IUPAC spelling, so no file that writes N can bind those contigs. The Ensembl MT file indexed above
binds because MT is one of its 10. The first
digest pass over the whole file took about 393 s when measured for 0.10; the digests are then cached
beside it, so later runs skip it. On a copy of
`reference_examples/pathogenic_clinvar` with its `resolution.csv` deleted, the run took 18 s and
reported:

```text
rows: 339  fully_resolved: True  sources: ['authored', 'cache', 'clinvar']
  reference-allele check: compared 339 row(s) against local FASTA
  wrong-build diagnosis not run: --offline (requires the GRCh37 service)
```

All 339 rows came back `left_aligned` and with a `vrs_id`. The same run without `--sequence-uri` says
`reference-allele check not run: --offline with no local FASTA`, leaves `left_aligned` blank on 183
rows, and reports 188 alleles with no VRS id.
To see which chromosomes a FASTA can serve before a run, use
[`SequenceProxy.contig_identity`](ENRICHER.md#local-grch38-reference).

### The build

`enrich` is GRCh38-bound. A module declaring another build gets a warning, **no** link is run and **no**
lookup result is recorded — not even `not_found`, which would claim a source was asked. Your authored
coordinates are still transcribed verbatim, under the module's own build.

`genome_build` lives in the manifest and in no parquet column, so the module's declaration is what
decides this.

### The checks it runs while it is there

Each is a flag, each defaults on, and each **reports**. On `reference_examples/longevity_studies` an
ordinary `enrich` draws, beside the answer-store counts, only currency findings: its licence row names a
ClinVar release older than the one ClinVar publishes today.

```text
  dataset moved on: clinvar (resolution): drafted from clinvar_2026-06-27, now clinvar_2026-12-08
```

| Flag | Asks |
|---|---|
| `--verify-ref` | does each authored `ref` match the reference sequence? |
| `--verify-clinsig` | does each authored `clin_sig` match ClinVar's own? (warns, never fails) |
| `--verify-rsids` | is each rsID current in dbSNP, or merged, or withdrawn? |
| `--vrs` | mint GA4GH VRS allele ids onto resolved rows |

A disagreement is a finding, not a correction. The enricher will tell you that an authored `ref`
disagrees with the reference sequence; it will not write the reference's value into your file.

The findings are recorded in `verification.json`, and a later `compile --strict` reads that record.
**A record written by an older enricher is not re-examined**, so it carries none of the diagnoses
added since. After upgrading the enricher, re-run `enrich` on a module you mean to compile strictly, so
the record, and the gate reading it, reflect the current checks (S78).

Two 0.13 changes concern alleles a module states without an rsID. A haplotype site authored with `chrom`, `start`
and `ref` and no rsID now gets its authored alleles as ALTs in `resolution.csv`; a row recorded before 0.13 keeps its
empty ALTs until `enrich --rederive` replaces it, and a recompile then carries them (RM601). And an authored precise
`<DEL:n>` is read against GRCh38 and reported as `symbolic_deletion_spellable`, with the deletion spelled out at its
stated anchor; the token itself is left alone ([ENRICHER.md](ENRICHER.md#which-tables-ask-for-a-coordinate)).

### STRchive's grade for each repeat

Run the dedicated pass against a locally provisioned STRchive lane. `enrich` does not run it. On a copy of
`reference_examples/htt_repeat_expansion`, offline:

```bash
just-dna-enricher strchive-validity ./my_module --offline
```

```text
STRchive: 1 matched genes, 0 without a locus
```

```text
gene,gene_id,disease_id,disease_label,moi,classification,classification_raw,classification_date,submitter,assertion_id,report_url,dataset,source,status,fetched_at
HTT,,MONDO:0007739,Huntington disease,autosomal_dominant,definitive,Definitive,,STRchive,HD_HTT,,strchive_v2.29.1,strchive,resolved,2026-12-11T01:05:35Z
```

The pass writes one `gene_validity.csv` row per STRchive locus for the module’s genes, including genes
named only in repeat tables. The source’s locus ID, disease label and evidence word travel together.
The row uses the lane’s release label and records STRchive’s MIT terms at the gene-validity layer.
Run `gene-validity` before or after this command. Each command’s `--rederive` refreshes its own
source’s assertions for the genes it can answer.

## 2. Draft — rows from a source

```bash
just-dna-enricher draft ./my_module --gene CYP2C9 --use non-commercial
just-dna-enricher draft-clinpgx ./my_module --snapshot ./clinpgx --drug warfarin --use non-commercial
just-dna-enricher draft-panel ./my_module --gene BRCA1
just-dna-enricher draft-repeats ./my_module --gene FMR1
```

To declare non-commercial use and take only CPIC's CC0 curation, add `--no-definitions` to
`draft --use non-commercial`. To require the definition tables, pass `--definitions`. The command
refuses that request without a non-commercial declaration. Leave both flags off to keep the previous
behaviour. An earlier declaration still counts and the command never removes existing restrictions.
On a freshly scaffolded module, `draft ./draft_x --gene CYP2C19 --definitions --offline` prints:

```text
DRAFT FAILED (CYP2C19): cpic_definitions forbids sale and no use was declared, so it was skipped. Re-run with --use non-commercial to record a declaration (https://www.pharmvar.org/terms-and-conditions).
```

On a fresh module, CPIC drafts functions, phenotypes and requested drug recommendations under
CC0, including with `--use commercial`. CPIC asks for citation. Without a non-commercial declaration
the draft skips allele definitions and cannot add a reference allele to your filter. CPIC updates
definitions from PharmVar, which bars sale. The same restriction applies to a whole CPIC snapshot.
ClinPGx still requires `--use non-commercial`.

An older draft may already record a restriction under `cpic`. Re-running preserves it and tells you.
New drafts record the restriction for the definition tables separately under `cpic_definitions` in
`licensing.csv`. A commercial draft into a module whose licence table already holds no-sale annotation terms
(an older `cpic` row, `cpic_definitions` or PharmVar) is refused. On a copy of
`reference_examples/cyp2c19_star_alleles`, which carries `cpic_definitions`:

```bash
just-dna-enricher draft ./cyp_draft --gene CYP2C19 --use commercial --offline
```

```text
DRAFT FAILED (CYP2C19): A commercial draft conflicts with existing CPIC restrictions. Review licensing.csv and the origin of both definition tables, or draft the CC0 tables in a fresh spec.
```

For commercial use, start a fresh draft and check the origin of any rows you bring over, especially
in `haplotypes.csv` and `haplotype_open_positions.csv`.

With `--use non-commercial`, the CPIC draft for CYP2C9, into a freshly scaffolded `draft_mod`, reports per table:

```text
CYP2C9:
  haplotypes.csv: 187 added, 0 already present, 0 differing (left unchanged)
  allele_function.csv: 94 added, 0 already present, 0 differing (left unchanged)
  diplotypes.csv: 2850 added, 0 already present, 0 differing (left unchanged)
  …
added 3131 row(s) across 1 gene(s) in draft_mod
```

`draft-repeats` reads the STRchive snapshot `cache status` lists (or `--catalogue <dir>`), and leaves
every band for you to write:

```text
  1 of 1 locus/loci state a fractional ref_copies (the reference allele is not a whole number of motif copies). No authored column carries it, so it was read and not written — it is not rounded anywhere.
added 1 row(s) from 1 strchive locus/loci (strchive_v2.29.1)
  every drafted row needs its bands and its conclusion written; the placeholder is what stops the module compiling until they are
```

Since 0.12 `draft-panel` leaves out of `studies.csv` a paper ClinVar's VCV XML marks only as a submitter's
assertion method (a classification framework such as the ACMG criteria) for that variant, and spends
`--max-citations` on the papers that remain (RM495). It reads the role from the ClinVar lane's citations table,
and a table built before 0.12 carries none. The hub's ClinVar snapshot was still such a one,
`clinvar_2026-11-29`, when this was run, so a draft from it writes the same rows as 0.11 and says why. On a
scratch copy of `reference_examples/pathogenic_clinvar`:

```bash
just-dna-enricher draft-panel ./pc_dry --gene HBB --dry-run
```

```text
  studies.csv: 460 added, 0 already present, 0 differing (left unchanged)
  …
  warning: 2474 citation link(s) kept unjudged: the citations table gives them no assertion-method role, so they were ranked and drafted as before RM495. For this selection the table carries no assertion-method roles. Rebuild with `just-dna-enricher clinvar citations --vcv-xml PATH` or `--download-vcv-xml`.
```

Against a lane rebuilt with the VCV XML (`clinvar_2026-12-08`, passed as `--snapshot DIR`), the same dry run
drafts 443 study rows and reports what it left out and which variants now have no study:

```text
  studies.csv: 443 added, 0 already present, 0 differing (left unchanged)
  …
  warning: 304 method-only citation link(s) left out of this studies.csv draft, covering 5 distinct PMID(s) (25741868, 26467025, 28492532, 33116287, 40093400). ClinVar's VCV XML marks each as a submitter's assertion method (a classification framework), not evidence about the variant.
  warning: 1 citation link(s) kept unjudged: the citations table gives them no assertion-method role, so they were ranked and drafted as before RM495.
  …
  warning: 3 panel variant(s) have no studies.csv row. For the citation links in this snapshot, every link is method-only: 3 (rs2133588176 GGT>G, rs35395625 AG>A, rs63750320 TTC>T). Find a paper or drop the variant. The compile warns about every variant of the module that still has no study (variant_without_study).
```

A study you add by hand clears a variant from that last report on the next run. A re-draft never removes a row
an earlier draft wrote on a method citation. [ENRICHER.md](ENRICHER.md#a-gene-panel-is-drafted-never-decided)
has the rules.

Since 0.13 the four drafters whose column a later check compares (ClinVar, PubMind, ClinPGx and CPIC) also write
`draft_rows.csv`, one digest per row they drafted. Offline, from a built CPIC snapshot, into a freshly scaffolded
`draft_mod`:

```bash
just-dna-enricher draft ./draft_mod --gene CYP2C9 --use non-commercial --offline
head -3 draft_mod/draft_rows.csv
```

```text
source,dataset,row_digest
cpic,cpic_snapshot_b0ffd4c6f010,sha256:00cc3d697931ff75c568496fb357618339e51c42b6f87c9847a62c387f2d462b
cpic,cpic_snapshot_b0ffd4c6f010,sha256:01d258c85e591f5777c6278b6ace63430911171a539ea39d2e5d100236f3bdc0
```

The file had 94 rows, one per drafted `allele_function.csv` row, the table CPIC's check compares. With it the
check can tell a row still as drafted from one somebody edited, skip the copies and count them in the verification
record's `drafted_copies` (RM560). Do not edit it. The compiler does not read it, and publishing and reversing
leave it behind ([SCHEMAS.md](SCHEMAS.md#local-draft-provenance),
[ENRICHER.md](ENRICHER.md#the-clinical-cross-check-clinicalpy-offline)).

Two more 0.13 changes show in what a draft writes. A partial row that repeats a key the same batch already accepted
counts as `repeated_in_batch` rather than `already_present` (RM562). And a definite ClinVar, MITOMAP or PubMind call now
comes with its `direction` and `stat_significance=unknown`, CIViC writes `stat_significance=unknown` beside its
axes, and a PubMind call sets `pathogenic` or `benign` the way ClinVar and MITOMAP already did, so a filled draft is
not born needing an upgrade (RM624, RM640; [ENRICHER.md](ENRICHER.md#a-gene-panel-is-drafted-never-decided)).

Drafting **appends, never mutates** — new rows go at the end, and a partial row validates by omission
and matches on `match_on` rather than the natural key. Where a human must decide something, the
drafter writes a **placeholder** rather than a plausible value, and a generated stub is built so that
it *cannot* compile. Both are deliberate: a tool that guessed would hide the decision.

Every provider writes its own `licensing.csv` row, keyed `(source, layer)`, inside the same atomic
commit as the rows it drafted. The compile gate keys on that file and nothing else, so a module drafted
from a licensed source arrives already carrying what the gate reads. (`sources.csv` is the older
spelling of the same file — still read, deprecated, removed at 1.0; a module carrying both is refused.)

!!! warning "Licensing follows the source, and some of it is research-only"

    ClinPGx, PharmVar and CPIC allele definitions carry no-sale restrictions. PharmVar needs your own key and its
    cache is unpublishable. A source may also publish no licence at all — unknown commercial terms
    **warn**, they do not gate. Read `licensing.csv` before shipping anything commercial.

## Start from the GWAS Catalog, offline (since 0.14)

Two commands read one dated release of the NHGRI-EBI GWAS Catalog from the `gwas_catalog` lane instead
of asking the live service: `gwas --offline` fills `gwas_effects.csv` for the rsIDs a module already
names, and `draft-gwas` starts a module from a gene or a trait. Both find the lane through
`$JUST_DNA_GWAS_CATALOG_CACHE` (the directory holding `release.json` and `data/`), then the cache base.
`gwas-catalog-build` builds the lane from EBI's release folder, and `cache pull --only gwas_catalog`
fetches the published copy where there is one (it reports `not published yet` otherwise).

With no lane on the machine, `gwas --offline` asks nobody, writes nothing and says so:

```text
GWAS pass skipped: --offline and no local GWAS Catalog lane (`just-dna-enricher cache pull --only gwas_catalog`). Nothing was asked and nothing was written.
skipped: --offline (no local GWAS Catalog lane)
```

With the lane, on a copy of `reference_examples/hfe_compound_het`:

```bash
export JUST_DNA_GWAS_CATALOG_CACHE=./gwas_catalog
just-dna-enricher gwas ./hfe_compound_het --offline
```

```text
GWAS pass withheld p_value_num on 7 association(s) whose p-value the Catalog reports below float64's range (it publishes 0.0); the verbatim p_value string is kept and the associations are recorded in full.
gwas: 259 row(s) for 2 variant(s), 0 with no published association, 0 unanswered; 0 request(s), 0 saved by caching, 7 p-value(s) below float64 range, 0 effect string(s) withheld as unreadable, 0 association(s) with no usable id
gwas effects: hfe_compound_het/gwas_effects.csv
```

One row per published association, not per variant, and `0 request(s)`: every row's `dataset` names the
lane's release (`gwas_catalog_2026-11-19` here), and the pass adds its `(gwas_catalog, gwas_effect)` row
to `licensing.csv`. It fills no `weight`. Without `--offline` the pass asks the live Catalog and never
reads the lane, so one run never mixes the two; rows an online run wrote from a later release survive an
offline run, because the merge is keyed on the Catalog's `association_id`
([ENRICHER § GWAS effect sizes](ENRICHER.md#gwas-effect-sizes-gwaspy--rm90-rm607)).

`draft-gwas` appends `variants.csv` stubs for every variant inside a gene (`--gene`), or for every
association naming an exact ontology id (`--trait`), and then runs the same offline pass for the rsIDs it
drew. Into a freshly scaffolded module, counting only genome-wide significant associations:

```bash
just-dna-compiler scaffold ./hfe_gwas
just-dna-enricher draft-gwas ./hfe_gwas --gene HFE --max-p 5e-8
```

```text
GWAS pass withheld p_value_num on 7 association(s) whose p-value the Catalog reports below float64's range (it publishes 0.0); the verbatim p_value string is kept and the associations are recorded in full.
  Associations that name a bare position carry no rsID link and cannot be drawn by gene: the gene reading runs through rsIDs.
  17 association(s) above --max-p 5e-08 drafted nothing.
  17 stub(s) carry the placeholder in genotype, state and conclusion. An association says an allele goes with a trait, never what a genotype means for a person, so those cells are yours to write before the module compiles.
  The gwas pass recorded every association of each handed rsID, as a module-wide run would: other traits and associations above --max-p included.
added 17 stub(s), 0 already in variants.csv, from 429 association(s) (gwas_catalog_2026-11-19)
gwas: 429 row(s) for 17 variant(s), 0 with no association: hfe_gwas/gwas_effects.csv
```

A stub is identity only: `rsid` and `gene`, with the placeholder in `genotype`, `state` and
`conclusion`, so the module cannot compile until a person has written what each genotype means. The first
rows of the drafted `variants.csv`, columns `rsid` to `gene` (the file has more on either side):

```text
rsid,chrom,start,ref,alts,genotype,weight,state,conclusion,negatives,priority,gene
rs12346,,,,,<<REPLACE>>,,<<REPLACE>>,<<REPLACE>>,,,HFE
rs707889,,,,,<<REPLACE>>,,<<REPLACE>>,<<REPLACE>>,,,HFE
```

`--max-p` decides which variants are drafted, never which effects are recorded: the pass writes every
association of each drafted rsID. A trait is matched exactly, with no ontology hierarchy, and a trait
stub names a gene only where the variant lies inside exactly one. `--dry-run` reports the counts and
writes nothing; on a scaffolded module:

```bash
just-dna-enricher draft-gwas ./ferritin --trait EFO_0004459 --max-p 5e-8 --dry-run
```

```text
  EFO_0004459 was matched exactly. The lane holds no ontology hierarchy, so associations naming a child term were not included.
  18 association(s) name no rsID link and drafted nothing.
  36 association(s) above --max-p 5e-08 drafted nothing.
  30 stub(s) leave gene empty: the variant lies inside no single gene by Ensembl's mapping: rs217181, rs411988, rs651007, rs708686, rs744653 and 25 more
  62 stub(s) would carry the placeholder in genotype, state and conclusion. An association says an allele goes with a trait, never what a genotype means for a person, so those cells are yours to write before the module compiles.
would add 62 stub(s), 0 already in variants.csv, from 140 association(s) (gwas_catalog_2026-11-19)
```

A run that would add more than `--max-variants` stubs (200 by default) refuses before writing anything.
`--include-flank` also draws intergenic variants whose closest gene is the one named. Since 0.15 such a stub
leaves `gene` empty, and the run's notes say why it was drawn (RM704). A flank stub drafted by 0.14 still carries
the nearest gene in its `gene` cell, since drafting never changes a row: review those cells. The rest of the
drafter's rules are in
[ENRICHER § Starting a module from a gene or a trait](ENRICHER.md#starting-a-module-from-a-gene-or-a-trait-gwas_draftpy--draft-gwas-014-rm608).

## Bring in a published score

The [CAD metaPRS example](REFERENCE_EXAMPLES.md#15-a-published-prediction-model) carries Lu et al.’s score twice.
Use the supplement route when you want to author the published coefficients locally. Use the Catalog route when
you want to bind a particular PGS accession and retain the base against which to compare future edits.

### From a paper’s supplement

The supplement route drafts an additive score or a [wide or long class model](ENRICHER.md#drafting-a-papers-supplementary-model-terms-012)
such as HIrisPlex’s. For one estimate per row, use `--long-class-column outcome`, repeat
`--long-class` for each equation, bind `--column rsid=variant_id --column coefficient=estimate`
and mark the constant with `--intercept-row offset`. Name the reference class and sign as for
one coefficient column per class. Start with a local copy of the paper’s table. The example used the operator's own transcription of Table S3 (not shipped; a 40-row
slice of it is the test fixture `enricher/tests/fixtures/prs_supplement/metaprs_weights.tsv`) with a coefficient
header named `metaprs_weight`. This command appends the terms, their identity outcome and the paper’s licence row.
Add `--dry-run` to preview or `--offline` to use only local placements.

```bash
just-dna-enricher draft-model-terms reference_examples/metaprs_cad --file metaprs_weights.tsv \
    --model metaprs_cad_supplement --phenotype "coronary artery disease" \
    --source "Lu 2022 Eur Heart J metaPRS, Table S3" --citation pmid:35195259 \
    --use unstated --column coefficient=metaprs_weight
```

```text
540 rows read; 510 terms added; 0 packed cells
forward 335 (including 0 no_witness), flipped 0, stubbed 175, refused 0, zero dropped 30
zero coefficients dropped: 30 (rs6537746, rs1689800, rs312949, rs9854454, rs12493885 and 25 more)
prs_supplement_palindromic: 57 (rs12027135, rs10890238, rs984222, rs11810571, rs9309245 and 52 more) (stub)
prs_supplement_strand_ambiguous: 118 (rs11206510, rs2815752, rs1514175, rs1555543, rs10745332 and 113 more) (stub)
columns dropped: 1 (gene)
frequency withheld: 510 (maf does not establish effect-allele frequency under this declaration)
```

Read **forward** as a term you can keep in the published orientation. A forward term counted under
`no_witness` had only the reported effect allele to check. For a **flipped** term, review the complemented
allele the drafter wrote from a unique reverse match of both published alleles. For an indel, check the
event’s REF and ALTs before compiling. A **stubbed** term keeps its coefficient but leaves the counted allele
for you. If no lookup answered, obtain a placement on the right build. For an absent or multiply placed rsID,
check the paper’s identifier and coordinate. Reconcile a coordinate mismatch before orienting either allele.
At a palindromic site, or any site where both readings fit, seek evidence for the paper’s strand. If neither
reading fits, check the allele pair against the source. If a single allele would require a flip, find the
other published allele to witness it. A **refused** row needs correction in
the input before you draft it again. The [drafter reference](ENRICHER.md#drafting-a-papers-supplementary-model-terms-012)
gives the reasons individually.

Since 0.13 the report also counts the terms the table already held, and the ones whose cells differ (RM611).
Re-run against the example with the 40-row fixture, offline, on a scratch copy in `./metaprs`:

```bash
just-dna-enricher draft-model-terms ./metaprs --file metaprs_weights.tsv \
    --model metaprs_cad_supplement --phenotype "coronary artery disease" \
    --source "Lu 2022 Eur Heart J metaPRS, Table S3" --citation pmid:35195259 \
    --use unstated --column coefficient=metaprs_weight --offline
```

```text
40 rows read; 0 terms added; 0 packed cells
already_present: 38
forward 0 (including 0 no_witness), flipped 0, stubbed 38, refused 0, zero dropped 2
…
```

Offline, with no cached placement, every term is a `prs_supplement_strand_not_asked` stub, and all 38 are already
in the table. With one coefficient changed in the file (rs36096196, 0.0392 to 0.0400) and `--dry-run`, the term is
matched, left as it is, and listed with both values:

```text
40 rows read; 0 terms would be added; 0 packed cells
already_present: 37
differs: 1 (('metaprs_cad_supplement', '', 'rs36096196', '', '', ''): differs — coefficient: authored '0.0392' vs source 0.04 (left unchanged))
…
```

From Python, `SupplementDraftResult.report` holds the same counts and `group_kinds` names each group's kind
(RM615; [the drafter reference](ENRICHER.md#drafting-a-papers-supplementary-model-terms-012)).

Here all 335 decidable terms were forward. The curator took that as evidence for the orientation of this
particular table and filled the 175 stubs with its published effect alleles. The Catalog copy agreed on the
counted alleles. The drafter itself withheld judgement on each ambiguous row. Since 0.13.1 the drafter leaves the
scored outcome’s conclusion empty (RM661); the curator checked the licence row. The transcription’s MIT licence covers
the transcription work. The paper gives no terms for its table.

Leave `maf` out here. It describes the less frequent allele, which may differ from the allele the paper
counted. Copying it as an effect-allele frequency would give the wrong expected dosage wherever the counted
allele is the more common one.

### From a PGS Catalog accession

In `pgs.csv`, give PGS002262 the local model handle `metaprs_cad_catalog`. The example records `training_ancestry=EAS`
and `research_tier=research_only`. The enricher reads the Catalog’s harmonized file for the module’s build and
writes `catalog_score_terms.csv`, preserving its counted alleles, coefficients and zero-weight terms.
Put any edits in authored model terms so the published base remains available for comparison.

```bash
just-dna-enricher enrich reference_examples/metaprs_cad \
    --ensembl-cache /data/just-dna-cache/ensembl_variations --no-gnomad --no-clinvar --use unstated
```

On the first compile, look for the `scoring_digest_unpinned` warning. With the example’s pin left blank it reads

```text
  warning: PGS002262: computed jdf1:97faf936a851a1e0fe86b92f526cba3fd53db1d8648f9e5cb9c65a75949a30e5; pin this value in pgs.csv.scoring_digest.
```

Copy that build-specific fingerprint into the binding’s `scoring_digest` cell. Re-attest the edited module.
The example’s offline run reads back the weight label and counts from the stored terms:

```bash
just-dna-enricher enrich reference_examples/metaprs_cad --offline \
    --ensembl-cache /data/just-dna-cache/ensembl_variations --use unstated
```

```text
1 score(s) report a weight_type this pass does not recognize: PGS002262 (metaPRS). Using the Catalog effect_weight as the additive weight its scoring-file format defines.
…
Term counts for 1 Catalog score(s): PGS002262 unverifiable (unknown hm_match_pos=False, 0 without other_allele)
```

The file calls its weight `metaPRS`. The pass uses the additive `effect_weight` and reports the label so
you can review it. The position-match flag was absent, hence the unknown count. The offline run cannot
verify the upstream file. A full `--rederive` asks the Catalog again. For an academic-use score, pass
`--use non-commercial` when that describes your use. See the [Catalog materializer](ENRICHER.md#materialize-a-bound-pgs-model-with-enrich-rm542-012).

#### Use a local scoring file

For an offline trial from the repository root, use the recorded GRCh38 gzip for PGS000001.
This creates a temporary spec, reads the file, then repeats the import over the stored table.

```bash
spec=$(mktemp -d)
cp reference_examples/pleiotropy_tradeoff/module_spec.yaml "$spec/"
printf 'pgs_id,model\nPGS000001,breast_cancer\n' > "$spec/pgs.csv"
score=enricher/tests/fixtures/pgs/PGS000001_hmPOS_GRCh38.txt.gz
uv run just-dna-enricher enrich "$spec" --offline --pgs-file "$score" --max-score-terms 100
uv run just-dna-enricher enrich "$spec" --offline --pgs-file "$score" --rederive
uv run just-dna-enricher frequencies "$spec" --offline --max-frequency-terms 0
```

The scoring file's name must match the binding and build. A directory of such files
also works. A neighbouring `.md5` is checked when present. With a stored score,
supply `--rederive` to replace its terms. The same options work on `enrich-and-compile`.
The score limit rejects an oversized score whole. The frequency limit counts only model
terms needing gnomAD work. On `enrich-and-compile`, use `--max-frequency-terms` only with
`--frequencies`. The pass checks the limit after enrichment and before its first request.
The last command skips online lookups because it runs offline.

Without a file, the next materialization tries the local `pgs` lane
(`JUST_DNA_PGS_CACHE`), then EBI, then the dated just-prs mirror during an outage.
Offline stops after the local lane. To refresh upstream, use `--rederive` online without
`--pgs-file`. Check the `scoring_digest` record for the source and the score's licence
row for its terms. The mirror's licence does not grant rights to an individual score.

## 3. Caches and snapshots

```bash
just-dna-enricher cache status      # what each lane has, and what it is missing
just-dna-enricher cache pull        # download what is published; --only <lane> for one
just-dna-enricher cache prepare     # pre-provision: pull what is published, build what is not
just-dna-enricher cache rebuild
just-dna-enricher cache verify      # check the installed bytes; --only <lane> for one
just-dna-enricher cache prune       # asks before deleting
```

`cache status` prints one line per lane (three shown, from a scratch cache base holding two lanes). Since 0.13 a
present lane also names when and by which builder version it was built (RM561):

```text
  strchive      present  <base>/strchive  strchive_v2.29.1  built 2026-12-01T03:00:41Z  builder 0.9.0  0.5 MB
  mane          present  <base>/mane  mane_grch38_v1.5  built 2026-12-14T20:48:28Z  builder 0.11.0  2.0 MB
  clinvar_gkm   absent   — ClinVar-GKM indels, the placement witness (RM292's checks, RM267); provision with `cache pull` or `clinvar-gkm build`
```

`cache status` reads only, so it cannot see whether a lane's repository has anything published; a lane
that can be pulled or built names both routes.

`cache verify` checks the files a lane holds: against the digests in its own manifest, or, for a
pulled lane, against the Hub release its pull record names. On the same scratch base:

```bash
just-dna-enricher cache verify --only strchive --only mane
```

```text
strchive: cannot_say=0 differs=0 equal=1 missing=0
mane: cannot_say=3 differs=0 equal=0 missing=0
  cannot_say (3): There is no manifest sha256 and no pull record (built here or pulled before records existed).
total: cannot_say=3 differs=0 equal=1 missing=0
```

With one byte appended to the STRchive file it exits 1:

```text
strchive: cannot_say=0 differs=1 equal=0 missing=0
  differs STRchive-loci.json: The file size differs.
total: cannot_say=0 differs=1 equal=0 missing=0
```

`--repair` moves a differing file aside so a pull can restore it. A full check reads every byte of each lane it
checks, so `--only` keeps it to the lanes you name. A host calls `caches.verify_lanes` for the same answer
([ENRICHER.md](ENRICHER.md#when-something-is-wrong-with-a-cache)).

Since 0.10 `enrich` checks the HLA allele names in `allele_function.csv` against a pinned
IPD-IMGT/HLA release, read from the `ipd_imgt_hla` lane. The lane is **per host** and has no published
snapshot, because the curators ask that their lists not be mirrored: provision it on each machine with
`cache pull --only ipd_imgt_hla`, which fetches the curators' tagged release, or build it with
`cache rebuild --only ipd_imgt_hla --pin ipd_imgt_hla=3.66.0`. A copy elsewhere is named with
`JUST_DNA_IPD_IMGT_HLA_CACHE`, and `cache status` then lists it:

```text
  ipd_imgt_hla  present  <dir>/ipd_imgt_hla  ipd_imgt_hla_3.66.0  1.0 MB — refused: the curators ask hosts not to mirror the lists and apply CC BY-ND.
```

On a copy of `reference_examples/hla_alleles` with two names added, a renamed `HLA-A*01:34N` and an
invented `HLA-B*57:999`, an offline `enrich` against that copy reports both, in either mode:

```text
hla_allele_deleted: 1 deleted HLA allele name(s) in ipd_imgt_hla_3.66.0: A*01:34N ('Sequence shown to be expressed at low levels and renamed A*01:01:38L (March 2011)')
hla_allele_not_assigned: 1 HLA allele name(s) not assigned in release ipd_imgt_hla_3.66.0: B*57:999
…
3 assigned HLA allele name(s) in ipd_imgt_hla_3.66.0: A*02:01, B*57:01, DRB1*15:01
```

The result is a `hla_allele_assignment` record in `verification.json`, and the run writes the curators'
licence and citations into the licence table. [ENRICHER.md](ENRICHER.md#hla-allele-assignments-on-this-host-rm350)
has the matching rules.

Each Hub-backed lane's HuggingFace repository is written in one place, `locations.SNAPSHOT_REPO_IDS`, so
pin a snapshot by reading it there rather than spelling the repo:

```python
from just_dna_enricher.locations import SNAPSHOT_REPO_IDS

SNAPSHOT_REPO_IDS["ensembl"]      # 'just-dna-seq/ensembl_variations_split'
```

`clinvar_gkm` is in that map and has a published snapshot (17 MB), so `cache pull --only clinvar_gkm`
fetches it and ends with what is on disk; `clinvar-gkm build` still builds it locally instead:

```text
  clinvar_gkm: <base>/clinvar_gkm
on disk: clinvar_gkm
```

A lane whose repository holds nothing yet says *not published yet* and leaves nothing on disk, and
`cache prepare` reports the same and does not build a pullable lane.

One lane is built only when you name it: the Ensembl rsID index (`ensembl_rsid_index`), about 42 minutes and
6 GB from the Ensembl core, which makes an rsID lookup a pruned read instead of a scan. `cache prepare` and a
bare `cache rebuild` pass it over, and `cache status` names the command that builds it where it is read:

```text
  ensembl_rsid_index absent   — rsID → (chrom, start) over the Ensembl core, …; built only when named, … ; build it where it is read with `just-dna-enricher cache rebuild --only ensembl_rsid_index --out <base>`
```

Name it to build it, beside the core it indexes. The index pins that core (its release and a digest of its
files), so an index whose core moved under it is **`stale`** (since 0.9): `cache status` says so with the
reason, `cache prepare` leaves it alone and reports it unavailable, and an rsID lookup refuses it with a
warning and scans the core. Run on a scratch base whose fixture-sized core was replaced after its index
was built (paths shortened to `<base>`):

```bash
just-dna-enricher cache status
just-dna-enricher cache prepare --only ensembl_rsid_index
just-dna-enricher cache rebuild --only ensembl_rsid_index --out <base>
```

```text
  ensembl_rsid_index stale    <base>/ensembl_rsid_index  ensembl-variation-2026_07_13-vep116.0  0.0 MB — it pins release ensembl-variation-2026_07_13-vep116.0 over other files than the Ensembl core at <base>/ensembl_variations holds; built only when named, …
  ensembl_rsid_index unavailable stale: it pins release ensembl-variation-2026_07_13-vep116.0 over other files than the Ensembl core at <base>/ensembl_variations holds; …
0 of 1 cache(s) ready (0 pulled, 0 built, 0 already there). Run `cache status` to confirm.
  ensembl_rsid_index built    12 rsID loci of ensembl-variation-2026_07_13-vep116.0, 0 MB in 5 s
rebuilt 1, failed 0, not run 0 of 1 lane(s) into <base>
```

After the rebuild `cache status` says `present` again. On the real core the build is the 42 minutes above.
A host that configures its paths itself passes the index's directory as `rsid_index=` to `lookup_variant`,
`enrich` or `resolver.lookup_loci`, and `caches.lane_status(locations={...})` reports on the paths it
names rather than on the environment.

Since 0.11 a lane whose directory the operating system refused to inspect is **`unreadable`**, with the path and
the error, and `cache status`, `pull` and `prepare` go on with the other lanes; `pull` and `prepare` report the
failed inspection before they provision over a copy they could not check. Run with
`JUST_DNA_PIPELINES_CACHE_DIR` on a scratch base whose `strchive` directory has mode `000`:

```bash
just-dna-enricher cache status
```

```text
  strchive      unreadable — could not inspect snapshot at <base>/strchive/STRchive-loci.json: [Errno 13] Permission denied: '<base>/strchive/STRchive-loci.json'
```

### Merged and unsupported rsIDs offline: the `dbsnp_history` lane

Since 0.11 an rsID the Ensembl snapshot does not hold is asked of a second lane, built from dbSNP build 157's
merged and unsupported archives (the same build as the Ensembl snapshot). Pull it once per box that enriches
offline:

```bash
just-dna-enricher cache pull --only dbsnp_history
just-dna-enricher cache status
```

```text
  dbsnp_history: <base>/dbsnp_history
on disk: dbsnp_history
  dbsnp_history present  <base>/dbsnp_history  dbsnp_157  157.0 MB
```

`dbsnp-history build --source DIR` cuts the
lane from archives you downloaded yourself. On a scratch module of two rows, `rs332` (merged into another rsID)
and `rs2152382691` (unsupported: dbSNP lost every observation behind it), an offline `enrich` places both:

```bash
just-dna-enricher enrich ./history_demo --offline
```

```text
dbSNP history: dbSNP classifies as unsupported (1 rsID(s): rs2152382691)
…
enriched: history_demo/resolution.csv
rows: 2  fully_resolved: True  sources: ['cache']
```

```text
rsid          chrom  start      rsid_current  rsid_status  source_release                         dbsnp_history_release
rs2152382691  6      56464724                 withdrawn    dbsnp_157                              dbsnp_157
rs332         7      117559592  rs121909001   merged       ensembl-variation-2026_07_13-vep116.0  dbsnp_157
```

The merged rsID keeps its authored spelling, names its target in `rsid_current` and takes the target's
coordinates from the Ensembl snapshot. The unsupported one is placed from dbSNP's last GRCh38 record, with
`authority=dbsnp`, and is `withdrawn`. Since 0.12 (RM546) the compiler accepts a withdrawn rsID that has a
placement, in **both** modes, with the warning `rsid_retracted_but_placed` ("dbSNP retracted rs2152382691 (…). The
compile used the archived dbSNP placement."); it refuses only a withdrawn rsID with no placement. The module should
still drop the rsID and keep the coordinates, which is what the warning asks. The block below is what 0.11 printed:

```bash
just-dna-compiler compile ./history_demo ./out
```

```text
…
  error: resolution: rs2152382691: dbSNP has WITHDRAWN rs2152382691 — the variant itself was retracted, so the annotation resting on it may be describing nothing. Remove the row or re-key it onto a coordinate; this refuses in best_effort too, unlike a merged or absent rsid.
…
COMPILE FAILED: history_demo
```

The run also writes a `dbsnp` row into the licence table (public domain; NCBI asks to be cited).
[INTEGRATION_0_11.md § 1.1](history/INTEGRATION_0_11.md#11-offline-placement-of-merged-and-unsupported-rsids-rm501-s181)
has the rest: ambiguous merges, the reasons a miss is given, and a damaged snapshot.

Since 0.12 an online run reads the lane too (RM515). dbSNP's live service still serves `rs2152382691`, with no
placement, and the same module enriched without `--offline` now records it `withdrawn` from `dbsnp_157` as the
offline run did, reporting `stale rsid: rs2152382691: dbSNP classifies as unsupported (dbsnp_157)`.

Also since 0.12, a host that provisioned its own copy of the lane names it for one run with
`--dbsnp-history-cache DIR`, or `enrich(dbsnp_history_cache=...)` in Python (RM514). The run then reads only
that directory. With the path omitted it reads `JUST_DNA_DBSNP_HISTORY_CACHE`, or, if that is unset or empty,
the lane under the cache base, as before:

```bash
just-dna-enricher enrich ./history_demo --offline --dbsnp-history-cache ./hosts_copy/dbsnp_history
```

```text
dbSNP history: dbSNP classifies as unsupported (1 rsID(s): rs2152382691)
…
enriched: history_demo/resolution.csv
rows: 2  fully_resolved: True  sources: ['cache']
…
```

It writes the same table as above. Pointed at an empty directory instead, the same run on a fresh
copy of the module places neither rsID, since the run asks no other copy of the history lane.

```text
enriched: history_demo/resolution.csv
rows: 0  fully_resolved: False  sources: []
  unresolved: 2 (rs2152382691, rs332)
…
```

[ENRICHER.md § Identifier currency](ENRICHER.md#identifier-currency-identifierspy-online) has the order
in which a path is chosen.

That variable, like every lane variable and the cache base `JUST_DNA_PIPELINES_CACHE_DIR`, is taken from the
environment first and otherwise from the nearest `.env`. Since 0.15 reading the file exports nothing from it into
the process (RM710): a host that relied on a cache lookup to export its `.env`, a credential included, calls
`locations.load_env()` itself. Run from a directory whose `.env` names only the cache base, with the variable
unset in the shell:

```python
import os

from just_dna_enricher.locations import default_dbsnp_history_cache_dir

print(default_dbsnp_history_cache_dir())
print("exported:", "JUST_DNA_PIPELINES_CACHE_DIR" in os.environ)
```

```text
<base>/dbsnp_history
exported: False
```

(`<base>` is the directory the `.env` names.) Set in the shell, the variable wins over the file.

### List the Ensembl lane's records in a window

Since 0.12 `resolver.variants_in_region` reads every nucleotide ALT the local Ensembl lane holds in an
inclusive GRCh38 window, so a curator can search the snapshot by gene or region rather than by rsID (RM489).
Pass a gene's MANE span, or any window:

```python
from just_dna_enricher.gene_spans import gene_span
from just_dna_enricher.locations import resolve_ensembl_reference
from just_dna_enricher.resolver import variants_in_region

reference = resolve_ensembl_reference()
span = gene_span("BRCA1").span
window = variants_in_region(reference, span.chrom, span.start, span.end)
print(span.chrom, span.start, span.end, len(window.rows), window.truncated)
print(window.rows[0])
whole = variants_in_region(reference, span.chrom, span.start, span.end, limit=100_000)
print(len(whole.rows), whole.truncated)
```

```text
17 43044295 43125364 10000 True
RegionVariant(id='rs1279709306', chrom='17', start=43044295, ref='T', alt='TG')
60787 False
```

One row per ALT, ordered by start, rsID and ALT, and `start` is the trimmed one, so a stored record anchored
just before the window still counts when its event falls inside. A read stops at `limit` (10,000 by default)
and says so in `truncated`; BRCA1's window holds 60,787 rows. The window is read locally only, from the lane
`cache status` lists. [ENRICHER.md § Cache internals](ENRICHER.md#cache-internals--locations-resolver-download)
has the rest.

### The Ensembl lane's optional column groups

The split Ensembl snapshot keeps every annotation value (consequence, clinical flags, frequencies, CADD and
more) in `groups/<name>/` beside the core, joined to it on `(chrom, row_idx)`, which holds within one
release only. Since 0.9 the lane pulls them, attested by the same manifest and re-pulled with the core
whenever its release moves: `just-dna-enricher cache pull --only ensembl --groups consequence,clinical --use
non-commercial` names two (no docs pass has run that pull, which writes gigabytes into the cache; the two
refusals below were run for 0.9, 0.12, 0.15 and 0.16).

Read a group's directory from `locations.ensembl_group_dir(cache, group)`, which refuses a group of
another release than the core's, never by spelling the path. Each group is licensed by its own licensor:
`cadd` downloads under a `non-commercial` use, is refused under a commercial one and is skipped under an unstated
one. The names come from the manifest, and two mistakes are refused before anything runs:

```text
$ just-dna-enricher cache pull --groups cadd
│ Invalid value for --groups: --groups selects groups of the ensembl lane, so  │
│ it is refused beside any other lane; with no --only every lane is selected.  │
│ Pass --only ensembl.                                                         │
$ just-dna-enricher cache pull --only ensembl --groups core
│ Invalid value for --groups: `core` is not a group name: the core (data/) is  │
│ always pulled, and a group selection names only the optional groups beside   │
│ it.                                                                          │
```

A lane has three stages, and where one is absent the status says **why** as a field rather than
leaving you to guess. A derived lane also names its parents: an absent parent is *could not run*,
never *an empty result*, and a parent that moved and a parent that is gone are different instructions.

Snapshot builders (`clinvar`, `cpic`, `clinpgx`, `civic`, `mane`, `strchive`, `mitomap`, `gnomad`,
`pubmind`, `pharmvar`, `acmg`, `alphagenome`, since 0.8 `clinvar-gkm` and `opentargets`, since 0.10
`ipd-imgt-hla`, since 0.11 `dbsnp-history` and since 0.14 `gwas-catalog-build` and `gtex-eqtl`) are the
operator surface — you build them once and the deployment reads them, rather than every request
reaching the source. Which of them may be *published* is a licence question answered per source, and
the command's help says which.

## Read a lane this machine does not hold

Since 0.9 a host with no local snapshot of a lane can read it remotely: from the registry's proxy, then
from the lane's Hugging Face repository. Nothing does this unless you hold a `RemoteSnapshots`, so every
existing call reads and fetches what it did before, and `--offline` never reads remotely. Install duckdb's
`httpfs` once on the box (`python -c "import duckdb; duckdb.connect().install_extension('httpfs')"`),
because it is loaded with auto-install off.

```python
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.lookup import lookup_variant
from just_dna_enricher.remote import RemoteSnapshots

with RemoteSnapshots(proxy_url="https://module-polygon.just-dna.life") as holder:
    answer = holder.lookup("clinvar", "clinvar", {"rsid": ["rs429358"]})
    print(len(answer.rows), answer.route)
    hint = lookup_variant(rsid="rs429358", clients=LookupClients(snapshots=holder))
print(hint.routes["clinvar"])
print([(l["chrom"], l["start"], l["ref"], l["alts"]) for l in hint.loci])
```

Run against the registry's test server on a box with no ClinVar or Ensembl cache:

```text
1 RemoteRoute(route='proxy', release='clinvar_2026-11-29', served_from='local', revision=None, release_unreadable=False)
RemoteRoute(route='proxy', release='clinvar_2026-11-29', served_from='local', revision=None, release_unreadable=False)
[('19', 44908684, 'T', 'C')]
```

Every answer says where it came from. The proxy is `proxy_url=`, else `$JUST_DNA_SNAPSHOT_PROXY_URL`, and
unset by default; a proxy answer's `release` is what its reply states, here `clinvar_2026-11-29`, and
`release_unreadable` is the proxy's own flag for a `release.json` it could not read. With no proxy, or
when it paces you, Hugging Face answers at a pinned commit with the release it read, and in seconds
rather than tenths:

```text
1 RemoteRoute(route='hf', release='clinvar_2026-11-29', served_from=None, revision='f7cc3cc4b057b5395f5b8cec375e50fbc1375b20', release_unreadable=None)
```

Ensembl is asked remotely by position only, so an rsID alone is placed by ClinVar, asked next. A route
that could not be asked is a finding, never an empty answer (`SnapshotRouteUnavailable`); a wrong
request, or a lookup on a holder already closed, raises. Close a holder you share only after its last
lookup. [INTEGRATION_0_9.md § 1.2](history/INTEGRATION_0_9.md#12-remote-reads-just_dna_enricherremote-rm430-no-break-off-unless-a-caller-holds-one)
has the rest.

## 4. Open Targets: genes, colocalisations and consequences

New in 0.8, the Open Targets lane fills three derived tables from one pinned release:
`locus_to_gene.csv` (the locus-to-gene score of every GWAS credible set a module variant belongs to),
`colocalisations.csv` and `consequences.csv` (per transcript), plus a fine-mapping posterior on
`gwas_effects.csv`. Provision the snapshot once, with `cache pull --only opentargets` (about 5.5 GB) or by
building it from the Platform release with `opentargets build` (about 22 GB of download), then:

```bash
just-dna-enricher opentargets enrich ./ot_mod
```

On a copy of `reference_examples/longevity_studies` in `./ot_mod`, as run for 0.8:

```text
ot_mod/locus_to_gene.csv: 17591 row(s)
ot_mod/colocalisations.csv: 431755 row(s)
ot_mod/consequences.csv: 242 row(s)
dataset: opentargets_26.09  asked: 6  not in release: 1  not read (snapshot not whole): 0  off build: 0  allele-ambiguous: 0
…
```

Since 0.12 the pass asks only about the module's own variants (RM572). On this module that is `asked: 5`, because
`rs4970836` is there only as a study's LD proxy.

Each compiles to its own parquet. Mind the size: the colocalisations of six variants came to 117 MB of
CSV and a 6 MB parquet. `just-dna-enricher ld-pairs` is the other new derived pass, filling
`ld_pairs.csv` from each study's `proxy_rsid` (online only).

`alphagenome expression` fills `expression_effects.csv` from AlphaGenome's Atlas for one gene, and a whole gene
takes most of an hour. Since 0.13 `--plan` checks the inputs and prints the interval and the cost without querying
or writing (RM610). It reads the MANE lane, and works offline. On a scratch copy of
`reference_examples/hfe_hemochromatosis`:

```bash
just-dna-enricher alphagenome expression ./hfe --gene HFE --use non-commercial --plan --offline
```

```text
expression pass: querying 1,034,915 bp ≈ 3,104,745 SNVs; at the measured 1,091 SNVs/s that is about 47 minute(s). A whole gene plus its ±512 kb flanks is around 50 minutes, which is why this pass is not a genome-wide one.
interval: 6:25575429-26610343
plan for HFE  min_score: None  max_rows: 50000
estimated cost: 3,104,745 SNVs, 2845.78 seconds
```

`--dry-run` on its own still queries. From Python the plan is `enrich_expression(..., plan_only=True)`
([ENRICHER.md](ENRICHER.md#alphagenome-expression--the-axis-the-avi-artifact-threw-away-rm194--rm200)).

## 5. One command for the whole loop

```bash
just-dna-enricher enrich-and-compile ./my_module ./out
```

Resolve, then compile, in one call.

## 6. Publish

`upload` sends a compiled module to a HuggingFace dataset. `--dry-run` runs every check the real
publish runs, reading the hub without writing:

```bash
just-dna-enricher upload ./pub_ok --name docs-pass-apoe --dry-run
```

```text
Would upload to just-dna-seq/annotators at data/docs-pass-apoe/:
  • haplotypes.parquet
  • diplotypes.parquet
  • sources.parquet
  • manifest.json
  • README.md
no versioned copy: manifest.json states no identity.version
```

A publish refuses rather than send what its manifest cannot vouch for. `./pub_bad` is the same
compiled module with `diplotypes.parquet` deleted:

```text
UPLOAD FAILED: docs-pass-apoe: manifest.json attests ['diplotypes.parquet'] but the upload would not carry it — `artifact.digest` is computed over the attested files, so what arrived could not be verified against the manifest that describes it. Re-compile pub_bad if the file is missing.
```

Since 0.8 every such refusal is an `upload.PublishRefused`, so a caller in Python catches that one
type: a plan the module cannot satisfy (`ModuleNotPublishable`), a repo that moved since the plan read
it (`RemoteMovedError`), a file that changed since it was hashed (`PlanChangedError`), and a
versioned path already holding something else (`PublishCollisionError`).
[INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 1.27 and § 1.40 have the whole family.

## Look something up without writing anything

```bash
just-dna-enricher hint variant --rsid rs429358
just-dna-enricher hint citation --pmid 12345678
just-dna-enricher hint gene APOE
```

A PMID that exists is not yet the paper you meant, and `hint citation` says so:

```text
  info: PMID 12345678 names: 'Denpasar Declaration on Population and Development.' (Ministerial Meeting on Population of the Non-Aligned Movement (1993: Bali), Integration (Tokyo, Japan), 1994) — existence is not identity, so confirm this is the paper you meant.
```

`hint` reports what is known about a variant or a citation and writes nothing — no authored cell, no
table row. `litvar coverage` answers which papers a variant-literature index holds for a module's
alleles, **and at which tier**, because allele-resolved, position-only and absent are three different
answers to "is there literature on this":

```bash
just-dna-enricher litvar coverage ./my_module --quiet
```

```text
loci: 5 with an rsID (from 3 table(s): studies.csv, variants.csv, resolution.csv)
allele: 2
position: 2
absent: 1
unchecked: 0
papers on a position node that no allele node claims: 4604
allele-level questions answered position-level: rs10455872, rs2802292
```

## Calling it from Python: what 0.16 added

[Integrating 0.16](INTEGRATION_0_16.md#new-public-names-and-fields) lists every new name. A host that calls passes
directly has three things to handle.

**Two species exceptions.** A declaration that contradicts the build raises `SpeciesDeclarationError` from any
human-only pass (RM742), and the direct HLA name checks now refuse a module of another species with
`SpeciesMismatch` before they read a reference (RM743). On the dog module, and on its copy stating `species: 9606`:

```python
from pathlib import Path

from just_dna_enricher.ipd_imgt_hla import check_module_names
from just_dna_enricher.pass_species import SpeciesDeclarationError, SpeciesMismatch

for module in ("dog_stated", "dog_contradicted"):
    try:
        check_module_names(Path(module), offline=True, download=False)
    except SpeciesMismatch as exc:
        print("SpeciesMismatch", exc.cause, exc)
    except SpeciesDeclarationError as exc:
        print("SpeciesDeclarationError", exc)
```

```text
SpeciesMismatch taxon_outside_coverage enrich (check_module_names) cannot use IPD-IMGT/HLA for stated species 9615.
SpeciesDeclarationError dog_contradicted/module_spec.yaml: species 9606 disagrees with genome_build 'ROS_Cfam_1.0' (NCBI taxon 9615).
```

`SpeciesDeclarationError` is an `EnrichmentError` and `SpeciesMismatch` is a `ValueError`, so a handler for one
does not catch the other.

**Withheld animal placements.** `EnrichmentResult.withheld_rsids` and `partially_withheld_rsids` group rsIDs by
reason, as [the top of this page](#resolve-draft-and-enrich) says (RM731). The reasons are
`enrich.outcome.VALID_SPECIES_WITHHELD_REASONS`.

**The literature pass in a script.** Put the call under `if __name__ == "__main__":`. Reading a PDF or matching a
pattern starts a child process, and on Python 3.14 that child imports your script again (RM790,
[the literature pack](ENRICHER.md#the-literature-pack-literaturepy-online-only)).

## Calling it from Python: what 0.15 added

[Integrating 0.15](history/INTEGRATION_0_15.md#new-public-names-and-fields) lists every new name. Two a host meets
first: the CPIC lane's terms now differ by table, and a species refusal says which of its two causes it is.
Run offline, beside the two dog copies from the top of this page:

```python
from pathlib import Path

from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.enrich import enrich
from just_dna_enricher.gene_metrics import enrich_gene_metrics
from just_dna_enricher.pass_species import SpeciesMismatch

cpic = LANES_BY_NAME["cpic"]
for table, _ in cpic.table_terms:
    terms = cpic.terms_for_table(table=table)
    print(table, terms.source, terms.license, terms.commercial_use)
print("allele_definitions", cpic.terms_for_table(table="allele_definitions").source)

try:
    enrich(Path("dog_nospecies"), offline=True)
except SpeciesMismatch as exc:
    print(exc.cause, exc.declined, repr(exc.advice))
try:
    enrich_gene_metrics(Path("dog_stated"), offline=True)
except SpeciesMismatch as exc:
    print(exc.cause, exc.declined, repr(exc.advice))
```

```text
alleles cpic CC0-1.0 True
diplotypes cpic CC0-1.0 True
genes cpic CC0-1.0 True
recommendations cpic CC0-1.0 True
allele_definitions cpic_definitions
species_unstated None ''
taxon_outside_coverage SpeciesDecline(pass_name='enrich_gene_metrics', source='gnomAD', species=9615) ''
```

A keyed read of one CPIC table is gated on `terms_for_table`; the allele definitions, and the whole lane, keep
the no-sale terms (RM721). `SpeciesMismatch.cause` is `species_unstated` for the RM706 refusal above, with
`declined` empty, and `taxon_outside_coverage` for a stated taxon the pass does not cover. `advice` is empty
unless the refusal found earlier output, and `str(exc)` never includes it (RM728,
[ENRICHER.md](ENRICHER.md#which-species-a-pass-covers-014)).

## Calling it from Python: what 0.14 added

**GTEx v8 eQTLs** (RM555). `gtex_eqtl.lookup_eqtl` asks the `gtex_eqtl` lane whether one placed GRCh38
allele is an eQTL. It has no CLI command (`gtex-eqtl` has only `build`). The lane is pulled with `cache pull --only gtex_eqtl` (about
900 MB) or built with `gtex-eqtl build`, and the function takes its directory:

```python
from pathlib import Path

from just_dna_enricher.gtex_eqtl import lookup_eqtl

lane = Path("gtex_eqtl")
# HFE C282Y (rs1800562), GRCh38 6:26092913 G>A
answer = lookup_eqtl(lane, chrom="6", start=26092913, ref="G", alt="A")
print(answer.state, answer.release, answer.tested_pairs, len(answer.significant), answer.effect_allele)
for effect in answer.significant[:3]:
    print(" ", effect.tissue, effect.gene_symbol, effect.slope, effect.pval_nominal)

hfe = lookup_eqtl(lane, chrom="6", start=26092913, ref="G", alt="A", gene_id="ENSG00000010704")
print(hfe.state, hfe.tested_pairs)

unlisted = lookup_eqtl(lane, chrom="6", start=26092913, ref="G", alt="T")
print(unlisted.state, unlisted.tested_pairs)
```

```text
significant gtex_v8 2089 45 A
  Adipose_Subcutaneous U91328.19 -0.875524 1.93883e-24
  Adipose_Visceral_Omentum U91328.19 -0.866904 6.39046e-16
  Adrenal_Gland U91328.22 -0.559487 4.2443e-05
tested_null 49
untested 0
```

The three answers are the three states. `significant`: some (gene, tissue) pair in scope is a GTEx
significant pair, and the answer carries those rows. Here the 45 rows name five nearby genes
(`U91328.19`, `U91328.22`, `TRIM38`, `SLC17A4`, `BTN2A3P`) and never HFE. `tested_null`: narrowed to HFE's Ensembl id, the variant was tested against HFE in all 49
tissues and no pair was significant. `untested`: GTEx never tested that allele, which is a different
answer from tested and null. `tested_pairs` is a count, never a row per null. Every slope is on
`effect_allele` (GTEx's ALT), so orient it to your row's effect allele before reading a direction. The
scope narrows by `gene_id` (an Ensembl id; a symbol is refused, since GTEx repeats symbols) or `tissue`.
A lane that cannot be read raises `GtexEqtlReferenceError`, never `untested`. GTEx v8 is not the
newest GTEx data, and an eQTL is a measured association, not a cause
([ENRICHER § GTEx v8](ENRICHER.md#gtex-v8-single-tissue-cis-eqtls-gtex_eqtl_buildpy--gtex_eqtlpy--rm555)).

## Calling it from Python: what 0.13 added

A host that runs the enricher in-process, rather than through the CLI, has these new surfaces. Each is described
in the reference, and [Integrating 0.13](history/INTEGRATION_0_13.md#built-surfaces-a-consumer-calls) says what a caller
changes:

- `caches.verify_lanes(names, repair=False)`, the call behind `cache verify`, and
  `LaneStatus.built_at` / `builder_version` ([the caches](ENRICHER.md#the-caches)).
- `EnrichmentResult.own_verification_records`, which tells the records a run wrote from those an uploaded
  `verification.json` brought (RM613).
- `GwasResult.unanswered`, the rsIDs whose GWAS Catalog pages still timed out, and `enrich_gwas(client=...)` taking
  any `GwasClient` (RM606, RM616; [GWAS effect sizes](ENRICHER.md#gwas-effect-sizes-gwaspy-online-only--rm90)).
- `enrich_expression(..., plan_only=True)` (RM610, above).
- A malformed JSON reply raises the client's own error, never a bare `TypeError` or `AttributeError`
  (RM646; [the exception contract](ENRICHER.md#exception-contract--what-a-caller-catches-rm97--rm101)).
- `citation_not_open_access`, the code on the finding that Europe PMC lists no open-access text, on the Python
  result of a citation lookup; JSON keeps only the words (RM634;
  [the literature pack](ENRICHER.md#the-literature-pack-literaturepy-online-only)).
- `py.typed` in all three packages, so a type checker reads their hints (RM544;
  [types at the boundaries](ENRICHER.md#types-at-the-reader-and-client-boundaries-013)).

## Where to go next

- **[ENRICHER.md](ENRICHER.md)** — the reference, including the open questions.
- **[Compile a module](COMPILING.md)** — what happens to the `resolution.csv` this produced.
- **[CACHE_SURFACE.md](CACHE_SURFACE.md)** — what a cache lane is, and the checklist for adding one.
- **[CLI reference](https://just-dna.life/just-dna-compiler/cli/)** — every command and
  flag, generated from the tool itself. It is written at build time from the live command tree,
  so it exists on the site and not in this repository.
