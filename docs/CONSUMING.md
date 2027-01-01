# Use a compiled module

You have a module directory and want to report on somebody's genotype. This page is the consumer's
side of the seam: what is in the artifact, what you must check before trusting it, and the two
obligations the format puts on you rather than on the module.

The authoritative field-by-field reference is [SCHEMAS.md](SCHEMAS.md); this is the working order.

## What you received

```text
apoe_epsilon/
├── haplotypes.parquet     one parquet per table kind the module uses
├── diplotypes.parquet
├── sources.parquet        the licence table (authored as licensing.csv)
├── manifest.json          identity, build, licence, stats, digests, warnings
└── README.md              optional, authored
```

A module carries **only the kinds it uses**. There is no fixed file list and no empty parquet standing
in for a domain the module has nothing to say about, so read `manifest.json` first and let it tell you
what is there.

Three parquets form the SNP core (`variants`, `weights`, `studies`) when a module is variant-shaped;
a PGx module like this one is haplotype-shaped instead. `manifest.artifact.files[]` is the complete
list, and it is the same list `verify` hashes.

## 1. Verify before you install

```bash
just-dna-compiler verify ./apoe_epsilon --public-key <base64-raw-ed25519>
```

Exit 0 or exit 1, nothing to parse. It re-hashes every file in `artifact.files[]`, recomputes
`artifact.digest` over the set, and checks the Ed25519 signature against the key you pin. Omit
`--public-key` and it reports `signature: absent` (unsigned) or `signature: present, self-consistent only`
(signed) rather than fail — pinning is how you demand one.

Add `--no-require-marketplace` for anything you compiled yourself; the default demands
`compiled_by=marketplace-server`.

If you would rather not shell out, `just-dna-format` is the dependency-light way to do the same thing
in-process — that is the whole reason the tier exists, and it costs you pydantic plus cryptography.

### The two digests answer different questions

| Field | Covers | Moves when |
|---|---|---|
| `artifact.digest` | the emitted **bytes** | a recompile, a codec change, a compiler upgrade |
| `content_signature` | the **claims** | an authored value changes — and not otherwise |

Cache on `artifact.digest`. Decide *whether the module actually says something new* with
`content_signature`. Confusing the two is the most common integration bug here, and
[the FAQ](FAQ.md) leads with it.

## 2. Read the tables

Plain parquet, no custom container. Anything that reads parquet reads a module.

```python
import json
from pathlib import Path

import polars as pl

module = Path("apoe_epsilon")
manifest = json.loads((module / "manifest.json").read_text())

build = manifest["genome_build"]          # 'GRCh38' — use the manifest to interpret module coordinates
haplotypes = pl.read_parquet(module / "haplotypes.parquet")
```

!!! warning "`genome_build` names the module’s coordinate system"

    Read coordinates in the build the manifest names. Catalog terms also carry the scoring file’s
    `source_build`. A pipeline that joins two modules must read both manifests — mixing a GRCh37 module
    into a GRCh38 join produces coordinates that look fine and are wrong by thousands of bases.

`start` is the **1-based VCF position**, not a 0-based offset. Do not subtract one.

### Reading an ancestry panel (0.16)

Discovery can return a module led by `ancestry_markers.parquet` or `ancestry_loadings.parquet`
with no personal variant findings. Join marker list members to `ancestry_groups.parquet` by the one-based `population_index`, regardless of
file order. Withhold a frequency for a null member or zero called alleles. A reader needing counts
cannot recover them from the frequency-only shape. Check `ref` against the declared build when you
have its sequence. Read any fitted numbers from `ancestry_parameters.parquet` by method and parameter.

Read both PCA lists in `axis_index` order from `ancestry_axes.parquet`. The mean and scale apply
to the count of `alt`. When `ancestry_people.parquet` is present, multiply each `axis_values` member
by that axis's `singular_value` for the reference person's position. Join people to groups by
`population`. A source's `source_group` may still identify a broader group when `ancestry` is null; it is on every group or on none.

For the genome you are placing, multiply its coordinate on each axis by that axis's `correction`.
Never apply this factor to a group's centroid or a reference person's position. It is independent
of `singular_value`. A null `correction` means none was published, so leave the coordinate unchanged.

A genome counts two copies of `alt` and a frequency in `ancestry_markers.parquet` is per copy. To place
a group from its frequencies, use twice the frequency as its count, then centre and scale it with the
same `mean` and `std` as the genome.

`reference_examples/gnomad_ancestry_panel` is a marker panel: 78 sites of chromosome 22 and ten gnomAD groups,
with no `variants.csv`. Compiled to `./gnomad_ancestry_panel`, it is read like this:

```python
import json
from pathlib import Path

import polars as pl

module = Path("gnomad_ancestry_panel")
manifest = json.loads((module / "manifest.json").read_text())
print([f["name"] for f in manifest["artifact"]["files"]], manifest["genome_build"])

groups = pl.read_parquet(module / "ancestry_groups.parquet")
label = dict(groups.select("population_index", "population").rows())

site = pl.read_parquet(module / "ancestry_markers.parquet").row(0, named=True)
print(site["rsid"], site["chrom"], site["start"], site["ref"], site["alt"], site["allele_frequencies"])
for index, (count, number) in enumerate(zip(site["allele_counts"], site["allele_numbers"]), start=1):
    called = count is not None and number
    print(f"{label[index]:<10}", round(count / number, 4) if called else "withheld")
```

```text
['ancestry_markers.parquet', 'sources.parquet', 'ancestry_groups.parquet'] GRCh38
rs2072467 22 16808098 T C None
afr        0.0094
ami        0.08
amr        0.0407
asj        0.1109
eas        0.0486
fin        0.0357
mid        0.0775
nfe        0.0566
remaining  0.055
sas        0.0787
```

This panel publishes counts, so `allele_frequencies` is null and the frequency is yours to compute. One window of
one chromosome shows the tables' shape; it is too small to place anybody
([REFERENCE_EXAMPLES § 18](REFERENCE_EXAMPLES.md)).

### Identity

`variant_key` is the join key, minted as rsID → VRS allele id → `chrom:start:ref[:alts]`, in that
order. It is a string, it is stable across recompiles, and it is what the derived tables key on.

!!! warning "An indel's coordinates are left-aligned only where the enricher filled them"

    The compiler cannot normalize an indel: left-alignment reads the reference sequence around the
    event, and the compile path has none. Since 0.8 the enricher writes a coordinate it **fills** from
    an rsID in its leftmost parsimonious spelling, ALT by ALT — the spelling `bcftools norm -m -any -f
    <reference>` writes — so those rows join a normalized VCF exactly. Offline the enricher cannot
    left-align, but it still trims each ALT against its ref (RM381), so a split-snapshot site is written
    per ALT, never in the snapshot's padded multi-ALT frame. A coordinate the module's
    **author** wrote keeps its author's spelling, and VCF allows several spellings of one event: the
    Ensembl snapshot often writes an indel one base right of the left-aligned form your caller emits
    (CCR5-Δ32, `rs333`: `3:46373453 ACAGT…CCAGA>A` against `3:46373452 TACAGT…CCAG>T` in a GATK or
    DeepVariant VCF). `resolution.csv`'s `left_aligned` says which rows were checked, and a module
    built before 0.8 carries no such guarantee at all.

    **Join indels on `vrs_id` where you can mint VRS**, or normalize both sides before joining. Every
    variant parquet carries the GA4GH VRS allele id per ALT (`weights.parquet` `vrs_id`, a list
    parallel to `alts`), minted over the fully justified allele, so both spellings of one event carry
    one id and a different event carries another. Otherwise left-align and trim both sides the way
    `bcftools norm -f <reference>` does, or join on the rsID where the row has one. Substitutions are
    unaffected, since a single-base change has only one spelling. This was
    [RM270](ROADMAP_HISTORY.md#rm270--an-indels-artifact-key-is-its-sources-spelling-a-left-aligned-vcf-misses-a-respelled-row-and-the-spelling-independent-id-the-enricher-mints-never-reaches-the-artifact).

    **The genotype cell can be in a third spelling.** A row's `genotype` keeps its author's frame
    while `ref`/`alts` take the resolver's, so they can differ on one row: before RM270
    `reference_examples/shox_par1` carried `rs1569493663` as `genotype C/CAG` (ClinVar's frame) beside
    `ref=AGAG`, `alts=[AG, AGAGAG]` (Ensembl's). Comparing the genotype's alleles with your VCF's by
    string equality misses such a row. Reduce both sides first with
    `just_dna_format.alleles.parsimony_reduce`, which is pure Python with no dependencies: it strips the
    flank a set of alleles shares, so `{C, CAG}` and `{AGAG, AG}` both become `{'', 'AG'}`. It cannot
    reconcile a homozygous indel call, because one allele has no flank to strip (see
    `alleles.event_profile`, which returns `None` there, for a symbolic member such as `<DEL:3>` and for a `.` missing call, and
    drops a joint caller's `*`;
    compare two profiles only when both are stated, since a `None` is *cannot say*, never a different
    variant). This is RM31's consumer half, which until 2026-09-27 lived only in its
    closing entry.

### What one row is: read the key, never restate it

Every table declares what makes two of its rows the same row, and the compiler publishes it:
`just_dna_compiler.hints.key_fields(csv_name)` returns a `TableKey` whose `columns` are that identity and
whose `rule` says how to read them. Read it by the table's CSV name: each lead parquet `X.parquet` is
compiled from `X.csv`, except `weights.parquet`, which comes from `variants.csv`.

```python
from just_dna_compiler.hints import key_fields

key_fields("pharm_variants.csv").columns
# ('variant_key', 'drug', 'genotype', 'phenotype_category', 'annotation_id')
key_fields("variants.csv").columns     # weights.parquet
# ('variant_key', 'genotype')
```

Three things the key is not:

- **Not an order.** It says which rows are one row, nothing about their sequence. A streaming join emits
  ties in whatever order its batches arrive, so a sort that must be total has to cover the whole key: a
  restated key that missed `drug`, `phenotype_category` and `annotation_id` reordered a `pharm_variants`
  module's drug rows from run to run (S159).
- **Not the parquet's grain where resolution expanded a row.** An rsID that resolves onto several loci
  becomes one parquet row per locus (the section below), so those rows share the key and differ in
  `chrom`, `start`, `ref` and `alts`. Add those columns to make a sort total. Position alone is not
  enough, since an insertion and a deletion can share one position.
- **Not unique when `rule` is `"overlap"`.** The binning kinds (`activity_phenotype`, `copynumbers`,
  `repeat_alleles`, `heteroplasmy`) name grouping columns, and their rows within a group are told apart by
  their bounds, which must not overlap.

A public read keyed by the lead parquet, answering its full grain, is
[RM457](ROADMAP.md#rm457--no-public-read-answers-a-lead-parquets-row-grain-so-a-consumer-maps-parquet-to-csv-and-adds-the-locus-columns-by-hand).

## 3. The join contract — two obligations that are yours

A module supplies the annotation; you supply the measurement. Two things the module cannot do for you:

### Absence is not reference

> A conforming consumer **MUST** distinguish a covered reference call from a no-call before asserting
> any reference or absence interpretation, and **MUST NOT** read "absent from a variant-only callset"
> as hom-reference.

Absence from a variant-only callset means the site matched the reference **or** was never callable.
Collapsing those two fabricates a confident reference genotype, and it fails in the dangerous
direction: for a carrier row, or for the reassurance that a pathogenic variant is absent, it is the
difference between *screened negative* and *not screened*.

The module tells you where this bites:

| Column | Says |
|---|---|
| `requires_callable` | the *absence* of this variant is the informative call. Without callability data, withhold the conclusion rather than assert the reference one. Blank is not `false` |
| `callable_from` | which VCF field carries the proof (`FORMAT/DP`, `FORMAT/GQ`, `FORMAT/FT`) — a pointer, never an expression |
| `quality_from` + `min_quality` | the floor below which what *was* seen is not good enough to act on. A floor you cannot evaluate is unknown, never satisfied |
| `unresolved` (binning tables) | the no-call sentinel. A missing measurement selects it, and never the lowest or reference bin |

Every one of those columns has three states, not two: **true, false, and unknown — and a blank cell is
unknown, never false.** When the answer is unknown, withhold it. Do not report it and do not report
its opposite. The same rule runs through the rest of the schema, so a consumer that collapses blanks
to `false` anywhere will be wrong in the same direction everywhere.

### A row is about a (locus, genotype) pair, and some pairs were never authored

An rsID that resolves onto several loci is paired with each of them, so K authored genotypes at one
rsID become K×N rows. ClinVar's reciprocal duplication/deletion pairs are the usual instance: a
genotype written for the duplication lands beside the deletion's `ref` as a **well-formed reference
homozygote** that the author never claimed anything about.

Joining by position is unaffected — nothing matches those rows, which is why this went unnoticed for a
release. Classifying rows, counting them, or asking "what does this module say about someone who is
reference here" reads them as statements, and they are false ones. A reporting consumer found this
with 2,579 such rows queued into a genome's pathogenic section, caught before rendering.

`manifest.compilation.expanded_keys` and `expanded_rows` tell you whether a module contains expansion
rows and how many. Both are `None` where resolution did not run — never `0`, which would claim someone
looked and found none.

## Choosing between diplotypes

Two rows can give different conclusions for the same unphased genotype. To choose between them,
check that the sites that distinguish the pairs share a phase set. A pipe in each call alone
cannot link two sets. Compare **haplotype names** for the sample, assigning a name to each phased
allele. With `PSL`, read the allele's own name even if it changes slots. With `PS`, use the
chromosome, phase set and genotype slot together. Phased calls without `PS` share an implicit set
on that chromosome. An unphased allele has no name. Keep the two naming systems separate.

For a diploid call, ask whether the variants occur on opposite copies.

1. The same name at both sites puts the variants on the same copy (cis).
2. Two names seen together in the two slots of one diploid record establish opposite copies (trans).
3. Otherwise the relationship is unknown. Withhold any conclusion that depends on it.
4. A variant present on both copies of a diploid genotype counts on both, even without phase.
5. If every site is haploid, there is only one copy and trans is false. For other departures
   from diploidy, including mixed ploidy, withhold the two-copy conclusion.

See the [phasing examples](probes/VCF_PHASING.md#2-what-our-plan-said-run-against-it) for calls
where comparing slots alone reverses the answer.

## Matching a structural call (0.15)

A `variants.csv` row can carry a structural allele with its length, `<DEL:926>`. A sample's deletion seldom
has exactly the paper's start and length, so equality would read almost every real call as absent. Do not
write a rule of your own: `just_dna_format.sv_extents.sv_call_verdict` is the format's, and it answers true,
false or unknown with the reason.

```python
from just_dna_format.sv_extents import StructuralCall, sv_call_verdict

# The module row: the 926 bp MSH2 deletion at 2:47475521, no sv_extents.csv row.
# A sample's call: SVTYPE=DEL, POS=47475530, SVLEN=-800, CIPOS=-10,10, CIEND=-10,10.
call = StructuralCall("DEL", 47475530, abs(-800), cipos=(-10, 10), ciend=(-10, 10), chrom="chr2")
print(sv_call_verdict(47475521, "<DEL:926>", call, chrom="2"))
# SvCallVerdict(matches=True, reason='overlap')
```

Pass the call's POS, not its first deleted base, and its length as `FORMAT/LEN` (the sample's own extent),
else `abs(INFO/SVLEN)`, else `END - POS`.

When the module carries `sv_extents.parquet`, select the row with the same non-null `variant_key` as the
`weights.parquet` row and the same allele. Skip a null key, which may mean that several keys or
placements matched.

For `haplotypes.parquet` (since 0.16), match the extent's non-null `variant_chrom` and `variant_start`
to the haplotype's `chrom` and `start` and match its defining `allele` even when `alts` lists several
possibilities. Never join a haplotype on `variant_key`. Several haplotypes can share one extent,
and a matching `variants.csv` row supplies the key and position even if a haplotype places the rsID
elsewhere.

For either join, compare `keys.key_allele("allele", row["allele"])` with
`keys.key_allele("allele", allele)` for the single ALT you are asking about (`from just_dna_format import keys`).
The parquet keeps the author's spelling, so `<del:926>` can describe `<DEL:926>`. The row's
`variant_chrom` and `variant_start` give the described position when known. Pass the matching row's
authored columns through `SvExtentRow.model_validate` and supply the result as `extent`.

No reference module carries the table yet. This is a scratch module, compiled to `./sv_star`, whose `haplotypes.csv`
gives `*5` and `*5.001` the MSH2 deletion above and whose one `sv_extents.csv` row spells it `<del:926>`, by position
and with no rsID:

```python
import polars as pl
from just_dna_format import keys
from just_dna_format.sv_extents import StructuralCall, SvExtentRow, sv_call_verdict

haplotypes = pl.read_parquet("sv_star/haplotypes.parquet")
extents = pl.read_parquet("sv_star/sv_extents.parquet")
print(extents.select("variant_chrom", "variant_start", "allele", "length_min", "length_max").rows())


def extent_for(hap: dict) -> SvExtentRow | None:
    for row in extents.iter_rows(named=True):
        placed = row["variant_chrom"] is not None and row["variant_start"] is not None
        if placed and (row["variant_chrom"], row["variant_start"]) == (hap["chrom"], hap["start"]):
            if keys.key_allele("allele", row["allele"]) == keys.key_allele("allele", hap["allele"]):
                authored = {k: v for k, v in row.items() if k in SvExtentRow.model_fields and v is not None}
                return SvExtentRow.model_validate(authored)
    return None


call = StructuralCall("DEL", 47475530, 800, cipos=(-10, 10), ciend=(-10, 10), chrom="chr2")
for hap in haplotypes.iter_rows(named=True):
    extent = extent_for(hap)
    print(hap["haplotype_name"], sv_call_verdict(hap["start"], hap["allele"], call, extent=extent, chrom=hap["chrom"]))
```

```text
[('2', 47475521, '<del:926>', 800, 1100)]
*5 SvCallVerdict(matches=True, reason='within_stated_extent')
*5.001 SvCallVerdict(matches=True, reason='within_stated_extent')
```

Several calls in one region go through
`sv_any_call_matches`, which never turns an unknown into a no. An unknown (`None`) is withheld like every other
unknown in the schema: no length, a `CNV` or breakend call, an overlap from 0.5 up to 0.7, or 0.6 for a duplication (a larger call
the row counts is a match there), a larger call the row does not rule on, or a call that meets a part no stated
range replaces only once its `CIPOS`/`CIEND` widen it. The thresholds were measured: 0.7 holds for deletions and inversions,
and duplications have matched from 0.6 since 0.16 ([SCHEMAS.md](SCHEMAS.md#when-a-samples-structural-call-is-the-rows-allele-015-rm688)).

## 4. Check what you are allowed to do with it

Licensing is **data**, carried in the module's own licence table and summarised in the manifest — it is
never a compiler flag and never a mode. Three axes, and they are independent:

- **`declared_use`** — what the module was compiled for. Three states, not a boolean.
- **`redistribution`** — recorded, and deliberately *not* gated yet.
- unknown terms — a source may publish no licence at all. That **warns**; it does not gate.

A module built from ClinPGx or PharmVar, or holding CPIC's allele definitions, is research-only and
no-sale; CPIC's own curation (functions, phenotypes, recommendations) is CC0 since 0.15. If you are building a
commercial product, read the per-source rows rather than the headline licence: a host's terms are not
its contents' terms, so the licence at the top is a floor each record may override.

In a **compiled** module those rows are `sources.parquet` and `manifest.sources` — the authored file is
named `licensing.csv` (older spelling `sources.csv`), but the artifact keeps the old name for the whole
0.x line, because both are inside `artifact.digest` and renaming them waits for the major.

## 5. What 0.8 added to the artifact

Most additions are a new parquet, a new column or a new manifest key, which a 0.7 reader ignores. The
exceptions are the old-reader breaks in [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 1 (a 0.7
`just-dna-format` refuses a manifest carrying a warning code it does not know), so upgrade the format
tier first. The additions a reporting consumer meets:

- **`meta.parquet` and `meta_resolved.parquet`**, from an authored `meta.csv`. A `meta.parquet` row
  whose `replaces` is true is a finding about a combination: when every member matches the sample, it
  replaces the findings of the rows in its `matches`. `meta_resolved.parquet` gives each row's `tier`,
  `age_of_action` and flags after precedence, looked up by `(table, key, sex, drug)`. The manifest's
  `tier_scale` names the scale `tier` grades on.
- **`model_organisms.parquet`**: model-organism lifespan findings about a gene. Annotation only, never
  a weight.
- **`studies.parquet`** gains the study's size, ancestry, age band, stratum, LD proxy and effect unit.
  A `pmid` of `NONE` means the work has no PubMed record, and `doi` then names it: skip `NONE` when you
  parse PubMed ids.
- **`weights.parquet`** gains derived cells: `effect_unit`, `eur_only_evidence`, and three `outcome_*`
  cells that are true or null and never false.
- **`resolution_loci`**, on the variant and positional parquets, keeps the lookup's whole answer per
  locus, including `source_release` (the snapshot or service release that answered) and `source_loci`.
  Read its fields by name. It is not a join key: join on the row's own `chrom`/`start`/`ref`/`alts`,
  or on `vrs_id`.
- **Open Targets** (`locus_to_gene.parquet`, `colocalisations.parquet`, `consequences.parquet`) and
  **`ld_pairs.parquet`** appear only in a module the enricher's passes filled.

Run against three reference examples compiled into the working directory
(`just-dna-compiler compile reference_examples/<name> ./<name>`):

```python
import polars as pl

# A combination row, and what it replaces
meta = pl.read_parquet("apoe_klvs_meta/meta.parquet")
print(meta.filter(pl.col("replaces")).select("members", "tier", "match_count", "matches"))

# The per-row statements after precedence: look a row up by (table, key, sex, drug)
resolved = pl.read_parquet("apoe_klvs_meta/meta_resolved.parquet")
print(resolved.select("table", "key", "sex", "drug", "tier", "age_of_action").head(3))

# A study with no PubMed record is cited by its DOI
studies = pl.read_parquet("longevity_studies/studies.parquet")
print(studies.filter(pl.col("pmid") == "NONE").select("rsid", "pmid", "doi", "ancestry"))

# Which release answered each locus, kept inside resolution_loci
weights = pl.read_parquet("longevity_studies/weights.parquet")
loci = weights.select("variant_key", "resolution_loci").explode("resolution_loci").unnest("resolution_loci")
print(loci.select("variant_key", "chrom", "start", "source_release").unique(maintain_order=True).head(3))
```

```text
┌─────────────────────────────────┬──────┬─────────────┬─────────────────────────────────┐
│ members                         ┆ tier ┆ match_count ┆ matches                         │
╞═════════════════════════════════╪══════╪═════════════╪═════════════════════════════════╡
│ diplotypes[gene=KL, haplotype_… ┆ C    ┆ 4           ┆ [{0,"diplotypes",["KL", "KL-VS… │
└─────────────────────────────────┴──────┴─────────────┴─────────────────────────────────┘
┌──────────┬───────────────────────┬──────┬──────┬──────┬───────────────┐
│ table    ┆ key                   ┆ sex  ┆ drug ┆ tier ┆ age_of_action │
╞══════════╪═══════════════════════╪══════╪══════╪══════╪═══════════════╡
│ variants ┆ ["rs10455872", "A/A"] ┆ null ┆ null ┆ A    ┆ MIDLIFE       │
│ variants ┆ ["rs10455872", "A/G"] ┆ null ┆ null ┆ A    ┆ MIDLIFE       │
│ variants ┆ ["rs10455872", "G/G"] ┆ null ┆ null ┆ A    ┆ MIDLIFE       │
└──────────┴───────────────────────┴──────┴──────┴──────┴───────────────┘
┌────────────┬──────┬─────────────────────────────┬───────────┐
│ rsid       ┆ pmid ┆ doi                         ┆ ancestry  │
╞════════════╪══════╪═════════════════════════════╪═══════════╡
│ rs75571981 ┆ NONE ┆ 10.21203/rs.3.rs-6869504/v1 ┆ ["EAS"]   │
└────────────┴──────┴─────────────────────────────┴───────────┘
┌─────────────┬───────┬───────────┬─────────────────────────────────┐
│ variant_key ┆ chrom ┆ start     ┆ source_release                  │
╞═════════════╪═══════╪═══════════╪═════════════════════════════════╡
│ rs10455872  ┆ 6     ┆ 160589086 ┆ ensembl-variation-2026_07_13-v… │
│ rs429358    ┆ 19    ┆ 44908684  ┆ ensembl-variation-2026_07_13-v… │
│ rs646776    ┆ 1     ┆ 109275908 ┆ ensembl-variation-2026_07_13-v… │
└─────────────┴───────┴───────────┴─────────────────────────────────┘
```

(Shapes and dtypes trimmed from polars' output.) [INTEGRATION_0_8.md](history/INTEGRATION_0_8.md) § 2 lists
every change by surface, and [SCHEMAS.md](SCHEMAS.md) holds the columns.

## 6. What 0.10 added, and what to re-derive

A recompile under 0.10 moves no `artifact.digest` and no `content_signature`: every manifest gains
`panel_provenance`, null where unstated. 0.10 does have
old-reader breaks ([INTEGRATION_0_10.md](history/INTEGRATION_0_10.md) § 1.0): a 0.9 `just-dna-format` refuses a
manifest counting one of the new warning codes, so raise the format tier first again. What a module
can now carry:

- **`conclusion_lay` and `conclusion_concise`** beside `conclusion` (for a variant module, in
  `annotations.parquet`): the same claim for a lay reader and for a table cell. Either may be null; fall
  back to `conclusion`.
- **`effect_direction`** in `studies.parquet` (`increase` or `decrease`), where a study states one. The
  column is absent when no row does.
- **`gene_validity.parquet`** carries STRchive locus assertions. Filter on `submitter=STRchive`, identify
  the locus by `assertion_id`, and read its original grade in `classification_raw`. The normalized
  `provisional` member means STRchive has yet to curate the locus. A 0.9 row reader refuses this member.
- **`manifest.panel_provenance`**: the genes a panel was drafted from, including the ones that yielded
  no row.

If you hold derived tables an enricher wrote, `just_dna_enricher.derivation_records` says, offline,
whether an enricher upgrade changes how one is derived. It is the enricher-side partner of
`just_dna_format.release_records.needs_recompile`, which answers for compiled output; ask both:

```python
from just_dna_enricher.derivation_records import needs_rederive, rederive_reasons

for table in ("sources.csv", "gene_validity.csv", "literature.csv", "resolution.csv"):
    print(table, needs_rederive("0.9.0", "0.10.0", table))
print(rederive_reasons("0.9.0", "0.10.0", "sources.csv").changes[0][1].items)
```

```text
sources.csv True
gene_validity.csv False
literature.csv True
resolution.csv False
('RM350',)
```

The answer is three-valued: `None` means a release in the interval has no record, so keep whatever
rule you used before for that case.

## 7. What 0.11 added, and what to re-derive

0.11 is a fixes release. A recompile under it moves `artifact.digest` but no `content_signature`: every placement
struct (`resolution_loci`, and `proxy_loci` in `studies.parquet`) gains `dbsnp_history_release`, and
`literature.parquet` gains `supplementary_files`. Both are null on everything a 0.10 enrichment wrote
([INTEGRATION_0_11.md](history/INTEGRATION_0_11.md) § 1.8). A 0.10 `just-dna-format` refuses a `resolution.csv` or
`literature.csv` that fills either column, so raise the format tier first, as before. What a module can now carry:

- **`dbsnp_history_release`** on a placement: the dbSNP history release that placed an rsID dbSNP merged into another
  (the coordinates are the merge target's) or no longer supports. Null on every other placement.
- **`supplementary_files`** in `literature.parquet`: whether the source reports supplementary material for the
  article. A quote missed in the article's body counts as checked only when this is false, so
  `literature.quotes_checked` can be smaller than a 0.10 manifest said.

What to re-derive, asked offline as for 0.10:

```python
from just_dna_enricher.derivation_records import needs_rederive, rederive_reasons

for table in ("resolution.csv", "sources.csv", "literature.csv", "gene_validity.csv"):
    print(table, needs_rederive("0.10.0", "0.11.0", table))
print(rederive_reasons("0.10.0", "0.11.0", "resolution.csv").changes[0][1].items)
```

```text
resolution.csv True
sources.csv True
literature.csv True
gene_validity.csv False
('RM501', 'RM502', 'RM508')
```

## 8. What 0.12 added, and what to re-derive

For the measured effects of recompiling an older module, see [the 0.12 integration note](history/INTEGRATION_0_12.md#what-a-recompile-and-a-re-derive-move).
For modules carrying prediction models, see [Read a compiled prediction model](#read-a-compiled-prediction-model).

- **Enricher warning codes** include `rsid_served_without_placement` and `rsid_currency_disagrees`.
  A 0.11 `just-dna-format` refuses either name in `compilation.warnings_summary`. Raise the format tier first.
- **`panel_provenance.genes_unmatched`** keeps a gene until a row under the block's `significance` names it, where
  0.11 took one off for any row (RM517). The list is written when the panel is drafted, so a recompile moves no
  block.
- **`just_dna_format.vrs.REFSEQ_GRCh38`** maps a versioned RefSeq accession to the chromosome name the modules
  use, so a host reading a VCF whose contigs are spelled `NC_000017.11` can join it with the format tier alone
  (RM516):

```python
from just_dna_format.vrs import REFSEQ_GRCh38

print(REFSEQ_GRCh38["NC_000017.11"], REFSEQ_GRCh38["NC_012920.1"], len(REFSEQ_GRCh38))
print(REFSEQ_GRCh38.get("NC_000017.10"))
```

```text
17 MT 25
None
```

The table holds GRCh38's 25 primary accessions only, so a GRCh37 accession such as `NC_000017.10` answers
`None`. [SCHEMAS.md](SCHEMAS.md#allele-identity--the-vrs-allele-id-05) has it beside `REFGET_GRCh38`.

What to re-derive, asked offline as before:

```python
from just_dna_enricher.derivation_records import needs_rederive, rederive_reasons

for table in ("resolution.csv", "sources.csv", "clinical_assertions.csv", "literature.csv"):
    print(table, needs_rederive("0.11.0", "0.12.0", table))
print(rederive_reasons("0.11.0", "0.12.0", "resolution.csv").changes[0][1].items)
```

```text
resolution.csv True
sources.csv True
clinical_assertions.csv True
literature.csv False
('RM504', 'RM506', 'RM515', 'RM525', 'RM546', 'RM569')
```

`clin_sig_concordance.csv` and `clin_sig_authority_calls.csv` answer `True` too, for the same ClinVar change as
`clinical_assertions.csv` (RM518); the integration note says what each correction moves.

## 9. What 0.13 adds, and what to re-derive

0.13 is a fixes release. [Integrating 0.13](history/INTEGRATION_0_13.md) lists every change by surface. Raise the format
tier first again: a 0.12 `just-dna-format` refuses every verification record a 0.13 enricher writes, because each
carries the new `drafted_copies` field, and it refuses a manifest whose `compilation.warnings_summary` names one of
the new warning codes ([old-reader breaks](history/INTEGRATION_0_13.md#old-reader-breaks)). What a recompile moves:

- **`studies.parquet` gains `variant_loci`** (RM604): a study lead's placements, in the same struct as
  `proxy_loci`, so `reverse` can restore them when no variant table carries the key. The column is written on
  every `studies.parquet`, null where another table carries the key, so `artifact.digest` moves on every module
  with studies. A reader that projects the old columns is unaffected.
- **`content_signature` moves on a module with a DOI or ontology CURIE cell spelled other than its key form**
  (RM545 part 1). The authored cells stay as written; only the hashed form is canonical now. Seven of the 24
  reference modules moved.
- **`weights.parquet.effect_unit`** can move from null to a stated unit where a site's studies spell it
  differently only in whitespace (RM605). Where they really disagree the unit stays null and the compile warns
  `study_effect_units_disagree`.
- **`haplotype_site_without_ref`** (RM593) names haplotype sites whose omitted positions have no reference base in
  the artifact. The module still compiles under `strict`.

On a scratch copy of `reference_examples/longevity_studies`:

```bash
just-dna-compiler compile ./longevity_studies ./longevity_out
```

```python
import json
from pathlib import Path

import polars as pl

module = Path("longevity_out")
manifest = json.loads((module / "manifest.json").read_text())
studies = pl.read_parquet(module / "studies.parquet")

print(manifest["compilation"]["warnings_summary"])
print(studies.schema["variant_loci"] == studies.schema["proxy_loci"], studies["variant_loci"].null_count(), studies.height)
```

```text
{'population_without_ancestry': 1, 'study_effect_units_disagree': 1, 'verification_findings_recorded': 1}
True 13 13
```

Every study key in this module is also in `variants.csv`, so all 13 `variant_loci` cells are null, and the column
is still there. (The third warning is the example's `dataset_currency` record, re-verified for 0.14; a 0.13.0
compile of the example as it stood then printed only the first two.) For a module compiled under 0.12.0,
`needs_recompile` names the five items behind the 0.13 move:

```python
from just_dna_format.release_records import needs_recompile

answer = needs_recompile("just-dna-compiler 0.12.0", "0.13.0")
print(answer.complete, answer.manifest_fields)
print(sorted(axis for axis, moved in answer.axes.items() if moved))
print(sorted({change.item for change in answer.declared}))
```

```text
True ('verification.checks',)
['content_signature', 'manifest_fields', 'parquet_bytes', 'parquet_schema', 'warnings']
['RM545', 'RM560', 'RM593', 'RM604', 'RM605']
```

Two readings change without a recompile. `pathogenic` and `benign` repeat the row's `clin_sig`, whoever made the
call, so do not label them as ClinVar's: `clinvar` is the column that says whether ClinVar carries the variant, and
from 0.13 a fresh PubMind draft sets the flags too (RM640, RM641; [SCHEMAS.md](SCHEMAS.md#where-the-three-valued-algebra-actually-lands)
says who may set them). And all three packages now ship `py.typed`, so a strict type checker over your code reads
their hints and may report calls it skipped before (RM544).

What to re-derive, asked offline as before. This is what the 0.13.0 wheel prints:

```python
from just_dna_enricher.derivation_records import needs_rederive, rederive_reasons

for table in ("resolution.csv", "sources.csv", "clinical_assertions.csv", "literature.csv", "gene_validity.csv"):
    print(table, needs_rederive("0.12.0", "0.13.0", table))
for release, change in rederive_reasons("0.12.0", "0.13.0", "resolution.csv").changes:
    print(release, change.items)
print(needs_rederive("0.12.3", "0.13.0", "resolution.csv"))
```

```text
resolution.csv True
sources.csv True
clinical_assertions.csv False
literature.csv False
gene_validity.csv False
0.12.3 ('RM631',)
False
```

From 0.12.0 both `True` answers come from 0.12's patches (RM631 for `resolution.csv`). 0.13.0 also changed one
derivation that the wheel's record leaves out: `enrich --rederive` on a coordinate-only haplotype site (no rsID)
now writes its authored alleles as ALTs into `resolution.csv`, with their ids where available and a `left_aligned`
verdict, and a recompile can then fill `vrs_id` in `haplotypes.parquet` (RM601,
[corrected derivations](history/INTEGRATION_0_13.md#corrected-derivations)). So asked from 0.12.3, the 0.13.0 wheel answers
`False`. The record names RM601 from 0.13.1, where the same script prints a `0.13.0 ('RM601',)` line and `True` on
the last line. On the 0.13.0 wheel, make that call yourself: re-derive and recompile any module with
coordinate-only haplotype sites.

## 10. What 0.14 adds, and what to re-derive

[Integrating 0.14](history/INTEGRATION_0_14.md) lists every change by surface and the old-reader breaks. Raise the format
tier first: a 0.13 `just-dna-format` refuses a manifest whose `compilation.warnings_summary` names one of the new
species codes, and drops the new fields on rewrite. Three things a consumer reads differently.

**Which organism a module annotates.** A module can state an NCBI taxon id in `species` at the manifest root,
beside `genome_build`. Do not read the key yourself: a module that states none still has an answer, from its
compiler stamp or its assembly. Ask `module_species`, which returns the id and where it came from. Here on the
dog module compiled in [Compile a module](COMPILING.md#say-which-organism-since-014) and on a copy of
`apoe_epsilon` compiled without its `species:` line:

```python
import json
from pathlib import Path

from just_dna_format.manifest import ModuleManifest, module_species

for artifact in ("fgf5_out", "apoe_out"):
    manifest = ModuleManifest.model_validate(json.loads(Path(artifact, "manifest.json").read_text()))
    print(artifact, manifest.genome_build, module_species(manifest))
```

```text
fgf5_out ROS_Cfam_1.0 species=9615 source='stated'
apoe_out GRCh38 species=9606 source='genome_build'
```

A module compiled before 0.14 reads as human whatever its build (`pre_0_14_default`). A later module on an
assembly the format does not know reads `unknown` with `species=None`: withhold a species-specific match then
([SCHEMAS § Module species](SCHEMAS.md#module-species-014-rm652)). Since 0.15 a compiler stamp the format cannot
read, such as `just-dna-compiler unknown`, no longer counts as pre-0.14: the species comes from the assembly, so
a `ROS_Cfam_1.0` module with that stamp reads `species=9615 source='genome_build'` (RM696). A missing or blank
stamp still reads as human.

**Positions a star allele leaves open.** A PGx module can carry `haplotype_open_positions.parquet` beside
`haplotypes.parquet`. Each row says that at one position the named haplotype accepts any base in `allowed`, or no
call; a base outside `allowed` still rules it out. CPIC writes these positions as IUPAC codes, and before 0.14 the
drafter dropped them, so a matcher read each as the reference base. No reference module carries the table yet, so
this is a scratch copy of `cyp2c19_star_alleles` edited the way [the CPIC re-draft note](history/INTEGRATION_0_14.md#cpic-re-drafts-rm625)
describes: `*2`'s two concrete rows deleted and CPIC's three open positions (its `R`, A or G) written in their
place, then compiled to `cyp_open`:

```python
import polars as pl

open_positions = pl.read_parquet("cyp_open/haplotype_open_positions.parquet")
print(open_positions.select("haplotype_name", "gene", "rsid", "chrom", "start", "ref", "allowed"))
```

```text
shape: (3, 7)
┌────────────────┬─────────┬────────────┬───────┬──────────┬─────┬─────────┐
│ haplotype_name ┆ gene    ┆ rsid       ┆ chrom ┆ start    ┆ ref ┆ allowed │
│ ---            ┆ ---     ┆ ---        ┆ ---   ┆ ---      ┆ --- ┆ ---     │
│ str            ┆ str     ┆ str        ┆ str   ┆ i64      ┆ str ┆ str     │
╞════════════════╪═════════╪════════════╪═══════╪══════════╪═════╪═════════╡
│ *2             ┆ CYP2C19 ┆ rs12769205 ┆ 10    ┆ 94775367 ┆ A   ┆ A,G     │
│ *2             ┆ CYP2C19 ┆ rs58973490 ┆ 10    ┆ 94775507 ┆ G   ┆ A,G     │
│ *2             ┆ CYP2C19 ┆ rs3758581  ┆ 10    ┆ 94842866 ┆ A   ┆ A,G     │
└────────────────┴─────────┴────────────┴───────┴──────────┴─────┴─────────┘
```

Match an open position as you match `haplotypes.parquet`'s rows, by rsID or by `chrom` and `start` (here filled from
`resolution.csv`, since the rows name only the rsID). `allowed` is plain bases, comma-separated and sorted. A
module that keeps its concrete `haplotypes.csv` rows and only adds the table gives a reader that ignores the table
the same answer as before. A module that deleted concrete rows to take an open one, as this copy did, does not:
`haplotypes.csv` no longer names the position, so that reader takes the reference base there, and at rs3758581 it
would rule out a G/G `*2` carrier. Read the table before you match such a module (RM694).

**Diplotype pairs a genotype cannot tell apart.** Every compile with `diplotypes.csv` now publishes
`compilation.diplotype_ambiguities`: per gene, the groups of haplotype pairs whose rows disagree and that one
unphased genotype could match. A `phase` group shares one unphased genotype, so phase settles it; an `identical`
group is defined the same way, so nothing settles it; an `open` group names a pair with an open position first and
then every pair that fits it at every site, so phase may not settle it. The map is empty when nothing was found.
`hfe_compound_het` compiles to one `phase` group, `C282Y/H63D` beside `C282Y-H63D/wt`: the compound heterozygote
and the two variants in cis. The `cyp_open` copy above has three `open` groups.

Since 0.15 a listed group is a call to withhold. Within each shared combination of `trait_efo_id`, `drug` and
`clinical_context`, the compiler compares `phenotype`, `direction`, `clin_sig`, `response` and
`recommendation_strength`, and reads `conclusion` only where neither row states a phenotype (RM708, RM717). A
CPIC draft writes the pair's own name into `conclusion` (`CYP2C19 *1/*2: Intermediate Metabolizer`), and 0.14
compared that text, so it listed pairs that make the same call. A module compiled by 0.14 can still carry those
groups: recompile it under 0.15 or later before you act on them. Printing each pair's phenotype shows why the `cyp_open`
groups stand:

```python
import json
from pathlib import Path

import polars as pl

artifact = Path("cyp_open")
manifest = json.loads((artifact / "manifest.json").read_text())
rows = pl.read_parquet(artifact / "diplotypes.parquet")

for gene, record in manifest["compilation"]["diplotype_ambiguities"].items():
    for group in record["groups"]:
        phenotypes = []
        for a, b in group["pairs"]:
            pair = rows.filter(
                ((pl.col("haplotype_a") == a) & (pl.col("haplotype_b") == b))
                | ((pl.col("haplotype_a") == b) & (pl.col("haplotype_b") == a))
            )
            phenotypes.append(f"{a}/{b}: {', '.join(pair['phenotype'].unique(maintain_order=True))}")
        print(gene, group["kind"], " | ".join(phenotypes))
```

```text
cyp2c19 open *1/*2: Intermediate Metabolizer | *2/*35: Poor Metabolizer
cyp2c19 open *11/*2: Intermediate Metabolizer | *2/*35: Poor Metabolizer
cyp2c19 open *2/*35: Poor Metabolizer | *2/*38: Intermediate Metabolizer
```

`*1/*2`, `*11/*2` and `*2/*38` are all Intermediate Metabolizers, so they have not been grouped with each other since 0.15;
`*2/*35` is a Poor Metabolizer, and that is the real ambiguity. An `open` group names one pair first and then the
pairs that fit it, and only the contexts both pairs state count. In a `phase` or `identical` group every pair
shares the genotype, and a context one pair states and another leaves out also puts the group on the list, since
the silent pair's call there is unknown. Since 0.16 the warning counts such groups apart and says
"nothing conflicts" for them (RM750); withholding is right either way. The
HFE group above differs in `phenotype` itself (compound heterozygous against cis). Which pairs a sample's calls
fit is the matcher's own work, under the [diplotype rules](#choosing-between-diplotypes) above. SCHEMAS.md
describes the field (`Compilation.diplotype_ambiguities`) and COMPILER.md how it is computed.

## 11. What 0.15 changes for a reader

0.15 is a fixes release; [Integrating 0.15](history/INTEGRATION_0_15.md) lists every change by surface. Raise the format
tier first: a 0.14 `just-dna-format` refuses a manifest whose `compilation.warnings_summary` names one of the new
codes (`breed_on_human_module`, `sv_extent_describes_nothing`, `resolution_off_primary`,
`haplotype_multiple_bases`), a verification record skipped as `no_credential` or `no_client` (in
`verification.json` or in a manifest carrying the record), and a `studies.csv` stating `breed`. What a reader meets:

- **`sv_extents.parquet`**, when an author said how exact a structural row's extent is. Match a sample's call
  through `sv_call_verdict`, as in [Matching a structural call](#matching-a-structural-call-015).
- **`breed` in `studies.parquet`**, the breeds a non-human study's animals came from, a list of free-text
  names per row. The column is there only when a row states one.
- **Corrected placements and ambiguity groups.** A recompile under 0.15 can change `weights.parquet` and
  `diplotype_ambiguities` while `content_signature` stays; [the corrected derivations](history/INTEGRATION_0_15.md#corrected-derivations)
  say which modules move.
- **`diplotype_ambiguities` lists only real disagreements**, as the section above shows. Recompile a module
  compiled by 0.14 to refresh it.
- **CPIC's own curation is CC0**, while its allele definitions stay no-sale under the source `cpic_definitions`
  ([licensing](#4-check-what-you-are-allowed-to-do-with-it)). Read every annotation row of the licence table:
  a module can carry both.

## 12. Read section facts (0.16)

Look up `heritability.parquet` and `condition_facts.parquet` by section and keep separate
rows for each trait and population. A condition ID may occur in several sections and a
section may have several IDs. Read `trait_match` before labelling a figure with the section
name. Keep endpoints, releases and age bands distinct.

Display a number only for `estimated`. Preserve zero, show a stated limit in its direction,
and keep missing and withheld figures blank. Heritability uses shares from zero to one.
Say which `kind` a condition figure is: `prevalence`, `period_prevalence` and `ever_had` count different people. Condition figures use the supplied unit. A `reported_range` can have two ends and no `value`: draw the ends, never a midpoint. Neither table estimates an individual's risk.

No reference module carries either table yet. On a scratch module compiled to `./section_facts`, whose four
`condition_facts.csv` rows are adapted from the compiler's own tests:

```python
import polars as pl

for row in pl.read_parquet("section_facts/condition_facts.parquet").iter_rows(named=True):
    what = f"{row['category']}, {row['kind']}"
    if row["status"] != "estimated":
        print(what, "->", row["status"])
    elif row["value"] is None:
        print(what, "->", row["value_low"], "to", row["value_high"], row["unit"], f"({row['interval']})")
    else:
        print(what, "->", row["value"], row["unit"])
```

```text
Osteoarthritis, prevalence -> 12720.0 per_100000
Melanoma, prevalence -> 4.0 to 5.0 percent (reported_range)
Osteoarthritis, age_at_first_record -> 61.0 years
Osteoarthritis, prevalence -> withheld
```

The last row is an age band whose count the source suppressed. A real report also prints the row's `population`,
`sex`, ages, `bound` and citation, which this loop leaves out.
[SCHEMAS.md](SCHEMAS.md#cited-facts-about-a-section-016-rm648-and-rm763) defines every field.

## 13. What 0.16 changes for a reader

0.16 is a feature release; [Integrating 0.16](INTEGRATION_0_16.md) lists every change by surface. Raise the format
tier first: a 0.15 `just-dna-format` refuses a manifest whose `compilation.warnings_summary` names one of the new
codes (`derived_rows_of_another_species`, `logo_magic_mismatch`, `trait_category_unused`,
`condition_source_terms_unknown`). What a reader meets:

- **Lead tables with no finding about a person.** A module can consist of an ancestry panel alone, led by
  `ancestry_markers.parquet` or `ancestry_loadings.parquet`. Discovery should accept either
  ([Reading an ancestry panel](#reading-an-ancestry-panel-016)). The manifest's
  `stats.clin_sig_counts` now carries every tier at zero for a module with no variant row and no gene-bearing
  table, where it used to be `{}`: do not read `{}` in an older manifest as a tier that was not counted.
- **`heritability.parquet` and `condition_facts.parquet`**, cited figures about a report section, beside the
  module's other tables ([Read section facts](#12-read-section-facts-016)).
- **`statistic=auc` in `score_references.parquet`.** Skip it when you place a person on a distribution
  ([Interpret the scale](#read-a-compiled-prediction-model)). The same table's `ancestry` can now say `multi`, a
  pooled cohort: match it to no single ancestry.
- **A constant in a local identity score.** One `covariate=constant` row in `model_terms.parquet` starts the sum.
  `just-prs` reads such a module from 0.12.9; earlier versions refuse all of it.
- **`sv_extents.parquet` can describe a haplotype's allele**, joined by position and allele, never by `variant_key`
  ([Matching a structural call](#matching-a-structural-call-015)).
- **Duplications match from an overlap of 0.6.** If you stored answers for `DUP` rows, recompute them: some that
  were unknown are now a match. None becomes a no.

## Read a compiled prediction model

Choose the model by name. The [CAD metaPRS example](REFERENCE_EXAMPLES.md#15-a-published-prediction-model)
contains two versions of Lu et al.’s score. Compute them separately.

- For `metaprs_cad_supplement`, read the outcome and its `link` in `meta.parquet` and select that
  model’s rows from `model_terms.parquet`. A scored outcome contributes no finding to `meta_resolved.parquet`.
- For `metaprs_cad_catalog`, read the binding in `pgs.parquet` and the terms for PGS002262 and its build
  in `catalog_score_terms.parquet`. Apply only authored edits for the bound model from `model_terms.parquet`.
  The [compiler reference](COMPILER.md#the-compile-pipeline) describes how to match, replace, add or delete
  a term. The local supplement rows belong to a different model.

Here is the `scoring` block from the example’s compiled `manifest.json`:

```json
{
  "scoring": {
    "bound_models": {
      "metaprs_cad_catalog": {
        "pgs_id": "PGS002262",
        "catalog_identical": true,
        "redundant": 0,
        "alteration": 0,
        "scoring_digest": "jdf1:97faf936a851a1e0fe86b92f526cba3fd53db1d8648f9e5cb9c65a75949a30e5",
        "effective_signature": "sha256:a8c99026944819226f41ee2d3159bb6ccc020880fff0c834644bffe354ac6617"
      }
    },
    "analytic_models": 0,
    "catalog_terms_signature": "sha256:ca519dc88cda453613111d79195602074621fcf656126ccf4f5ec734ed8cf407"
  }
}
```

`catalog_identical` compares the effective bound model with its Catalog base. Here there are no edits.
The `jdf1` value identifies that base on this build. The effective signature also accounts for the
counted allele’s frequency. Neither comparison measures agreement with the supplement.

**Match the genotype, then count the effect allele.** For a local term authored by rsID alone, use
`resolution_loci` for the placement and site alleles in the manifest’s build. Establish which allele in
the call corresponds to the counted allele. Multiply its copy count at the sample’s ploidy by the signed
coefficient. For these diploid CAD loci the count is 0, 1 or 2. With `identity`, sum those contributions,
starting from the model’s `covariate=constant` row where it has one (since 0.16, RM757) and from zero otherwise.
For `multinomial_logit`, form each non-reference class’s sum with its intercept, give the reference class a
linear predictor of zero and apply one softmax across the classes.

Report a missing genotype as missing. An absent call in a variant-only file gives no dosage without evidence
of callability and a known reference. Never impute from a training frequency. A multinomial prediction needs
every term. For an identity score, check the matched share of total absolute weight against the outcome’s or
binding’s `weight_coverage_floor` (full coverage when empty). Label a permitted incomplete sum as partial and
withhold the paper’s published statistics from it. You may compare it with a reference recomputed over exactly
the matched terms, labelled with its basis and coverage. See the
[model contract](SCHEMAS.md#published-prediction-models-012).

**Interpret the scale.** Read usable published statistics for the matching model, ancestry and cohort from
`score_references.parquet`. Skip `statistic=auc` when placing a person on a distribution. Since 0.16
this unitless value describes discrimination in a cohort. For a multinomial model, match the
model handle in `meta.parquet`’s `members` selector and the outcome’s `phenotype`, folding case and
whitespace. The reference class can have an AUC too. An identity AUC has no class.
A mean and SD, or a published quantile, place a full score on the paper’s scale.
They do not give the person’s disease risk. An altered Catalog score loses its published reference.
`analytic_score_references.parquet`, when present, estimates a mean and SD from training frequencies under
Hardy–Weinberg equilibrium and independent loci. The example has no analytic reference (`analytic_models` is
zero). Through 0.16 there is no composite model or calibration procedure beyond that analytic reference. Two
counted alleles at one site have dependent dosages. The format has no covariance for them, so the compiler
withholds the analytic reference for a score that retains both.

## Where to go next

- **[SCHEMAS.md](SCHEMAS.md)** — every model, every column, the vocabularies and the hash family.
- **[MODULE_LIFECYCLE.md](MODULE_LIFECYCLE.md)** — where a module comes from and what a second version
  moves.
- **[FAQ.md](FAQ.md)** — settled questions, keyed by the question you would actually ask.
- **[Upgrading to 0.16](INTEGRATION_0_16.md)** — the 0.15 → 0.16 surface delta, the old-reader breaks, what each
  consumer checks or changes, and the known issues 0.16 ships with.
- **[Upgrading to 0.15](history/INTEGRATION_0_15.md)** (archived) — the 0.14 → 0.15 surface delta, the old-reader
  breaks, the corrected derivations and the known issues 0.15.0 shipped with.
- **[Upgrading to 0.14](history/INTEGRATION_0_14.md)** (archived) — the 0.13 → 0.14 surface delta, the old-reader breaks, the species
  block and the known issues 0.14.0 shipped with.
- **[Upgrading to 0.13](history/INTEGRATION_0_13.md)** (archived) — the 0.12 → 0.13 surface delta, the old-reader breaks,
  the upgrade order and the known issues 0.13.0 shipped with.
- **[Upgrading to 0.12](history/INTEGRATION_0_12.md)** (archived) — the 0.11.0 → 0.12 surface delta, the old-reader
  breaks and the known issues 0.12.0 shipped with.
- **[Upgrading to 0.11](history/INTEGRATION_0_11.md)** (archived) — the 0.10.0 → 0.11 surface delta, the
  old-reader breaks and the known issues 0.11.0 shipped with.
- **[Upgrading to 0.10](history/INTEGRATION_0_10.md)** (archived) — the 0.9.0 → 0.10 surface delta, the
  old-reader breaks and the known issues 0.10.0 shipped with.
- **[Upgrading to 0.9](history/INTEGRATION_0_9.md)** — the 0.8.10 → 0.9 surface delta, the upgrade order, and
  the known issues. Nothing a compiled module carries moved.
- **[Upgrading to 0.8](history/INTEGRATION_0_8.md)** (archived) — the 0.7 → 0.8 surface delta, the upgrade
  order, and the old-reader breaks.
- **[Upgrading to 0.7](history/INTEGRATION_0_7.md)** (archived) — the 0.6.6 → 0.7 surface delta,
  including the one break for an old reader. Read it first if you are still on 0.6.
