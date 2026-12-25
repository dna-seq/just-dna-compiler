# 0.14, part 2: the seven features not yet built

**Status: concluded 2026-12-25, at the 0.14.0 cut; opened 2026-12-24 by the pm.** §§ 1 to 7 shipped in 0.14.0. § 9 is
RM688's design, which 0.15 builds, and it stays in force until that lands in a release. The person: "make a proposal for all unbuilt features into 0.14". So all seven
stay in 0.14 ([desk #999](https://github.com/fogbank-isles/desk/issues/999)). Each section says what a user gets, the shape, the three answers, the tests and
what is refused. It wins over [PROPOSAL_0_14](PROPOSAL_0_14.md) § 10 and over an item's entry where they differ. The facts
marked *measured* were run on 2026-12-24.

| § | Item | What a user gets | Touches an authored table |
|---|---|---|---|
| 1 | RM607 | the GWAS Catalog pass works offline, from a stated release | no |
| 2 | RM608 | a module started from a gene or a trait | writes `variants.csv` stubs |
| 3 | RM609, the pass | one study's full statistics for the module's variants, nulls included | no |
| 4 | RM555 | which gene's activity a variant moves, in which tissue, or that it was tested and does not | no |
| 5 | RM669 | "either base is fine here" on a star allele | a new optional table |
| 6 | RM266 | the full list of gene-copy combinations an unphased file cannot tell apart | no |
| 7 | RM378 | a fixed code on every error | no |

**Charter.** Everything is additive: optional tables, columns and manifest fields, new lanes, new public names (Principles 3
and 8). Only § 5 adds an authored table, at full price (Principle 9). Every fetch is in the enricher (Principle 2).

**Already specified elsewhere, so not repeated:** RM671 (live supplement runs), RM677 (the import guard) and RM679
(just-dna-lite's species fixes) in their entries; the dog example in PROPOSAL_0_14 § 12.

## 1. RM607: the `gwas_catalog` lane

**Inputs, all from one release folder** (`https://ftp.ebi.ac.uk/pub/databases/gwas/releases/YYYY/MM/DD/`):

| File | For |
|---|---|
| `experimental/parquet/associations.parquet` (52 MB) | the rows; the only file with `association_id` |
| `gwas-catalog-ancestry.tsv` (51 MB) | `ancestry` |
| `experimental/parquet/genomic-contexts.parquet` (98 MB) | **new**: whether a variant lies inside a gene or beside it, for § 2 |

- **The builder takes the newest release that has the parquet folder**, and names that release. On 2026-12-24 it is
  2026-11-19: the 2026-12-08 folder has none. It never mixes files of two releases.
- **The contexts are reduced on the way in** to `rs_id`, gene name, `is_intergenic` and `is_closest_gene`, Ensembl's rows
  only: 2,405,441 rows, 20 MB. *Measured.* They are needed because `mapped_genes` is a bare list in the parquet: a variant
  inside two genes and one between two genes look the same there (380,387 associations carry such a list).
- **The rows go through the pass's own `_build_row`**, as the probe did, with its two normalisations: multi-trait cells
  sorted, and a Float32 read through its shortest decimal. The sort changes the online pass too, a declared corrected derivation.
- **Publishable.** The EBI terms allow redistribution with attribution. The upload needs the pm's sign-off on the artifact.

**How the pass uses it.** `gwas --offline` reads the lane. Without `--offline` the pass asks the API, as today, because the
lane lags. A run never mixes the two.

| The lane holds | The row |
|---|---|
| associations linked to the rsID | written, `dataset` naming the lane's release |
| none | `not_found` at that release |
| no lane on this machine, or a payload that cannot be read | no row, reported as not asked |

An offline `--rederive` does not replace a row whose `dataset` is a later release than the lane's; it names the rows it kept.

**Tests.** One fixture release run through the API stand-in and through the lane gives equal rows and one
`gwas_effect_signature`, over a set holding a haplotype, an interaction, a multi-trait row and a merged rsID (the four the probe
did not cover). A release without the parquet folder is skipped. `CACHE_SURFACE.md`'s checklist whole.

**Refused:** building from the TSV (no id, so its rows could not merge); a column for `P-VALUE (TEXT)`.

## 2. RM608: start a module from a gene or a trait

`draft-gwas SPEC --gene APOE` or `--trait EFO_0003949`, reading the § 1 lane only.

**It writes `variants.csv` stubs, then hands their rsIDs to the § 1 pass.** `gwas_effects.csv` keeps one writer, so a drafted
module and one enriched later hold the same rows. The pass needs a new parameter naming the rsIDs to ask for: run on a
module holding a stub, today's pass refuses it (`unreplaced template placeholder`, *checked*). A stub carries `rsid` and `gene`; `genotype`, `state` and `conclusion` hold
the placeholder, which no mode compiles. An association says an allele goes with a trait, never what a genotype
means for a person, as with ClinVar.

**What `--gene` means.** The variant lies inside the gene by Ensembl's mapping (`is_intergenic` false). *Measured against the probe's counts:*

| Gene | Inside: rsIDs | Associations | The probe's count (2026-12-08) |
|---|---|---|---|
| APOE | 20 | 3,029 | 3,068, 39 of them added after this release |
| HFE | 17 | 429 | 429 |
| CYP2C9 | 25 | 57 | 57 |
| MTHFR | 16 | 128 | 128 |
| SLCO1B1 | 105 | 997 | 993; the probe counted 109 rsIDs, and the four are not traced |

- `--include-flank` adds variants between genes whose closest gene is this one. The report says which reading drew each variant.
- **The author-reported reading is dropped from 0.14.** The parquet does not carry it, and it is empty on 78% of rows.
- `--trait` matches the exact id. The files hold no hierarchy, so children are not included, and the report says so.
- `--max-p` is optional and has no default. It is applied to associations before variants are counted.
- **`--max-variants`, default 200**, refuses with the count and writes nothing. LDL cholesterol is 4,736 variants.
- **An association with no rsID link drafts nothing** and is counted: 204,050 of 1,206,717 name a bare position such as
  `chr11:10407656`. For a gene they cannot be found at all, since only 19 of them carry a mapped gene, and the report says so.
- A haplotype or interaction association drafts nothing. It is counted and named, since one stub per SNP would lose that they
  act together.

This last rule replaces § 10's "drafted when every SNP is placeable".

**Tests.** Lap 2 adds nothing. An over-limit run leaves every file untouched. The stubs do not compile. An rsID the module
already names is reported and not added. The licence row is written in the same commit.

## 3. RM609: the summary-statistics pass

The table, its parquet and its checks are built. This is the pass: `gwas-summary-stats SPEC --study GCST90448601` (repeatable).

**Read by index, not by download.** *Measured:* the study's file is 166 MB. Its `.h.tsv.gz.tbi` index plus one block for
each of three variants came to 2.3 MB in 2.8 seconds. The rows for rs429358 and rs4149056 were found, and the third variant was not in
the study. The standard library reads the format, so there is no new dependency.

| Layout | Files (of 170,775 harmonised) | How |
|---|---|---|
| GWAS-SSF, index present (45 of 46 sampled) | about 151,000 | range reads |
| GWAS-SSF without one, and the legacy layout (0 of 14 sampled had one) | about 19,600 legacy | streamed whole, filtered, never kept |

`--max-stream-mb`, default 1,000, bounds a streamed file and refuses before the first byte. A server that ignores the
range request is treated as a stream, under the same limit.

**Matching.** By GRCh38 position from `resolution.csv`, then by the unordered allele pair, trimmed as every reader here trims
(`per_alt_loci`). The stored row keeps the file's effect and other allele, and `hm_code`. Nothing is flipped to agree with a
curated row.

| The study | The result |
|---|---|
| has the variant with these alleles | a row, a null result included |
| has the position with other alleles | no row, reported apart |
| does not have it | no row, reported as not in the study, which is never "no effect" |
| could not be read | no row, reported as not asked; an error under `--strict` |

**Licence.** One `sources.csv` row per study, from `terms_of_license` on the Catalog's live study record (*checked:*
GCST90448601 answers CC0). A record that cannot be read withholds that study's rows, and is not the unknown licence. The values are CC0, the EBI terms, or unknown for the 11 that
say "Please Refer to ReadMe File". Unknown warns and never gates. The row is written only for a study that gave a row.

**Tests.** The indexed and the streamed path give equal rows on one file. A variant beside a block edge is found. A truncated
range, a wrong content range and an index that does not match its file are each "could not be read". One live test per layout,
marked `network`.

**Refused:** filling `standard_error` on `gwas_effects.csv`; keeping a whole file; guessing a study from a trait.

## 4. RM555: the `gtex_eqtl` lane

GTEx release 8 (D19), for a consumer to read at report time. No module table and no format change. Both source files still answer
at the probe's sizes (2026-12-24).

**Three files in the snapshot:**

| File | Holds | From |
|---|---|---|
| `significant` | `chrom, start, ref, alt, gene_id, gene_symbol, tissue, slope, slope_se, pval_nominal` | the 49 significant-pairs files (1.43 GB) |
| `tested_genes` | `gene_id, tissue, chrom, tss` | the 49 eGenes files (133 MB) |
| `tested_variants` | `chrom, start, ref, alt` | the MAF ≥ 0.01 list (53 MB, 10,770,860 variants) |

**The reader** takes a placed allele, and optionally a gene and a tissue, and returns one of three states with its evidence:

| State | When |
|---|---|
| `significant` | the pair is in `significant`: the rows, the slope on the alternate allele, which is named |
| `tested_null` | the variant is in `tested_variants`, a gene tested in that tissue starts within 1 Mb, and no row is significant |
| `untested` | the variant is not on the list, or no tested gene is within reach |

With no gene and tissue named it returns the significant rows and the count of (gene, tissue) pairs tested, never one row for
each null. A lane that cannot be read is an error of its own, never `untested`.

**The build proves its tested set.** It recounts the variants within 1 Mb for all 1,207,976 gene and tissue pairs, compares each
with the file's own `num_var`, and refuses to write on any difference. `release.json` says that this is an equality of
counts, not proof that the variants are the same ones.

**Placement by alleles**, trimmed as every reader here trims; an rsID is never the key. Three Longevity Map variants called "not
in GTEx" by rsID are in it.

**Terms.** `terms` carries GTEx's required sentence and the notice that release 8 is not its most current data. Commercial use is
unknown, so it warns and never gates. Publishable under those two conditions; the upload needs the pm's sign-off.

**Tests.** The three states on real rows; an indel spelled two ways; the slope's allele after a swapped query; a build with one
gene's count changed refuses. The probe's 97, 36 and 38 of the 171 Longevity Map variants, reproduced by hand on the built lane
before the sign-off.

**Refused:** release 10 or 11, which publish no list of tested variants; showing Open Targets' credible sets as the same thing.

## 5. RM669: open positions of a star allele

CPIC writes "either base" at 53 positions in 21 haplotypes. The drafter skips them, and a caller then reads them as the
reference base. *Measured:* all 51 that have an rsID sit where another haplotype of the same gene is defined, so each can
change a call, and CYP2D6 `*4` alone has 20.

**A new optional table, `haplotype_open_positions.csv`:**

| Column | Required | Says |
|---|---|---|
| `haplotype_name` | yes | the star allele |
| `gene` | no, as on `haplotypes.csv` | the gene |
| `rsid`, or `chrom` with `start` | one of the two | the position |
| `ref` | no | the reference base |
| `allowed` | yes | the plain bases that fit, e.g. `A,G`; at least two, stored sorted |

- **Key:** haplotype, position and, when both rows state it, gene. One row per position.
- **The rule for a matcher:** at a listed position this haplotype accepts any base in `allowed`, or no call. A base outside
  `allowed` still rules it out.
- **Refused:** a code letter such as `R` in `allowed`, naming the bases it stands for; one position both defining and open for one haplotype.
- **Warned:** a haplotype `haplotypes.csv` does not define, with the code that case already has.
- **The CPIC drafter writes it** where it skips today. An author rarely types one. Two of the 53 have no rsID and go by position.
- **Compile:** a parquet of its own, positions filled from `resolution.csv` like `haplotypes.csv`'s, and `reverse` gives the authored cells back.
- **For consumers:** a module without the table is unchanged. A consumer that does not read it keeps today's answer.

**Tests.** The round trip. Each refusal by `validate` as by `compile`. CYP2C19 drafted from CPIC has `*2` open at three positions
and still defined by rs4244285. A module without the table keeps both digests.

## 6. RM266: the combinations phase alone can separate, as data

An optional manifest field beside `compilation.diplotype_pairs`, keyed by gene: `compilation.diplotype_ambiguities`. Each
gene holds `groups`, and `open_complete` (empty when no haplotype of the gene has an open position). A group has a `kind` and its
whole list of haplotype pairs, each pair a two-element list; for `open`, the first pair is the one the others fit.

| `kind` | Meaning | Today |
|---|---|---|
| `phase` | same unphased genotype, different definitions: phase settles it | a warning, three examples |
| `identical` | the module defines them the same way: nothing settles it | a warning, three examples |
| `open` | the first pair has an open position (§ 5) and each other pair fits it: phase may not settle it | not seen |

- **A pair naming a haplotype with open positions is listed only under `open`.** The other two kinds compare definitions for
  equality, and an open position is not one definition. So `phase` and `identical` cover the remaining pairs, and there
  their number equals the warnings' own. A module without § 5's table is unchanged.
- **Each list is whole.** `phase` includes the pairs that the warning's example drops because another pair has the same definition.
- **`open` compares site by site.** Two pairs are confusable when, at every site, some choice of allowed bases gives both
  the same two alleles. It is **not** built by listing every choice: `*4`'s 20 open positions alone would make 1,048,576
  definitions. The relation is not transitive: two pairs that each fit a third need not fit each other. So an entry has one
  named pair, `with` the others. A link between two open pairs appears once, under the first in sorted order.
- **It says so in the warnings too**, as a sentence of its own under the existing code `diplotype_phase_ambiguous`: the reader
  must withhold, as there. A new code would make a 0.13 reader refuse the module.
- **Limit: 5,000 pairs in one gene's `open` lists.** Over it none is listed, and that gene's `open_complete` is false, never a
  shortened list. *Measured:* CYP2D6 has 172 haplotypes, 14,878 possible pairs and 2,475 with an open position; the other four
  genes gave 3 entries between them.
- Bucket the pairs by their sites outside the open set, and compare inside a bucket. A script comparing too widely ran past
  45 seconds on CYP2D6. The build may add at most 10 seconds to that compile.
- Only pairs whose rows disagree are listed, as today. An absent field means no `diplotypes.csv`; an empty one means none were found.

**Tests.** `hfe_compound_het` lists the pair the warning names. On a drafted CYP2D6 the counts equal the warnings' own, with and without § 5's table.
A brute-force expansion on a small gene agrees with the site-by-site answer. Reverse leaves the field out, as it is derived.
A CYP2D6 compile gets a time and manifest-size measurement before and after.

**Needs § 5 first.**

## 7. RM378: a code on every error

`errors_summary`, beside `warnings_summary`, on `ValidationResult`, `CompilationResult` and `ClosureResult`: errors counted
by code, summing to `len(errors)` or empty, never partial. The messages do not change.

- **Not in the manifest**: a failed compile writes none. So no older reader is affected, and INTEGRATION needs one line, not a break.
- **`CodedError`** is to `errors` what `CodedWarning` is to `warnings`, over a new closed set `VALID_ERROR_CODES`.
- **A warning raised to an error by `--strict` keeps its warning code.** So a key comes from either set, and the two sets share
  no member, which a test asserts.
- **`row_rejected` covers every row the model refused**, whatever the column. The message says which.
- **One code per thing to fix**, never per place in the code. There are about 120 sites that add errors, in 16 files
  (0.14 at 537133a5). A code used once is fine when its fix is its own.
- **The pm reads the list of codes before it merges.** It is permanent until 1.0. The build hands over a table: code, sites, the fix.

**The table is read (the pm, 2026-12-24, on 18a3d9d9): approved with changes.** A row on a contig its build lacks is
`contig_not_in_build` whether the author or `resolution.csv` placed it, since the row model accepts it and the build check
refuses it; `contig_of_other_build` merges into it. `module_spec_rejected` stands beside `row_rejected`, as the file to fix
differs. Four names changed so that each says the finding. The set is exempt from INTEGRATION § 1's table, with its reason asserted: no
published field binds it. Added for the sibling builds: `species_without_genome_build` and `haplotype_position_defining_and_open`.

**Last to be built**, since it touches every place that adds an error and the other six add some.

**Tests.** A walk over the source finds no error added without a code, with equality rather than a minimum. Every code is reached by a test.
Plain strings passed by an outside caller are still accepted, and give an empty summary. The two published phrases (S129, S213) each have a code.

**Refused:** a catch-all code; a field sorting errors by module or row, which is one consumer's split.

## 8. Order

| Step | Items | Why |
|---|---|---|
| 1, together | RM607, RM555, RM669 | independent of each other |
| 2, together | RM608 (after RM607), RM609's pass, RM266 (after RM669) | |
| 3 | RM378 | touches every error site |

They land by [D36](../DECISIONS.md): merged, then one full run. The two lane uploads wait on the pm's sign-off, and no cut goes out with
an unpublished lane.

**Nothing here waits on the person.** The pm set these, and any of them can be changed:

- § 1: without `--offline` the pass still asks the live Catalog, though the lane is far faster, because the lane is weeks behind.
- § 2: the author-reported gene reading is dropped, and haplotype and interaction associations draft nothing. Both change what
  PROPOSAL_0_14 § 10 said. 200 variants at most unless raised.
- § 3: 1,000 MB at most for a streamed study.
- § 6: 5,000 pairs at most for one gene.

## 9. RM688: a structural variant's extent, and when a sample's call is that variant

Added 2026-12-24 after § 8's order was set. It is built in 0.15, not 0.14 ([D39](../DECISIONS.md)); the design stands
as written.

**The rule everyone would copy is too strict here.** Truvari's defaults (both ends within 500 bases, size similarity 0.7)
compare two sets of calls. *Measured* 2026-12-24 on seven common deletions (at LCE3B/C, GSTM1, UGT2B17, APOBEC3B, IRGM, NEGR1 and HBA):
gnomAD v4.1's called extent, against the 1,802 distinct extents in dbVar (by Ensembl) that overlap it by at least half.

| Rule | Published extents it accepts, of 1,802 |
|---|---|
| truvari's defaults | 126 (7 %) |
| reciprocal overlap at least 0.8 | 876 (49 %) |
| **reciprocal overlap at least 0.7** | **1,163 (65 %)** |
| reciprocal overlap at least 0.6 | 1,472 (82 %) |

The other side, on chr22 20–50 Mb: passing deletions with allele frequency at least 1 % that match a *different* one.

| Rule | 50 to 999 bases, of 193 | 1 kb and over, of 85 |
|---|---|---|
| truvari's defaults | 15 | 15 |
| overlap 0.8 | 0 | 14 |
| **overlap 0.7** | **4** | **17** |
| overlap 0.5 | 12 | 25 |

**What this does not show.** The 1,802 are chosen by overlap, so the shares are relative and not a recall. Many dbVar extents come from
arrays, coarser than a paper's breakpoints. Some "different" pairs may be one event called twice. gnomAD is a merged callset, not one person's file.
CFHR3/1 (its top call failed a filter) and CYP2D6 were run and left out: at CYP2D6 no published extent reached 0.7, so a
whole-gene deletion beside a near-copy of the gene stays hard under any rule. Only deletions were measured.

**The default rule**, for a row that states no interval. It answers true, false or unknown:

1. **Type.** The first-level types agree. `CNV`, a breakend, or `DUP` against `INS` is **unknown**; any other difference is false.
2. **Length.** A call with no length is **unknown**, never absent.
3. **Extent, for `DEL`, `DUP` and `INV`.** Reciprocal overlap at least 0.7 is a match, and from 0.5 up to 0.7 is **unknown**. Below 0.5,
   step 5 decides. Overlap is read on the affected bases, which start one after the row's `start` (the padding base).
4. **Extent, for `INS`.** It has no span on the reference, so: `start` within 500 bases and size similarity at least 0.7. These are
   truvari's numbers, taken over and not measured here.
5. **A larger call that covers the row's whole extent** follows `contained_counts`: true, false, or **unknown** when unset.
   Any other call is false.

Several calls combine by Kleene's "or": one match is enough, and an unknown is never turned into a no.

**A new optional table, `sv_extents.csv`:**

| Column | Required | Says |
|---|---|---|
| `rsid`, or `chrom` with `start` | one of the two | the variant, as on `variants.csv` |
| `allele` | yes | the symbolic allele, with its length, e.g. `<DEL:1500>` |
| `start_min`, `start_max` | no, both or neither | the range the paper gives for `start`, in the same convention |
| `length_min`, `length_max` | no, both or neither | the range the paper gives for the length |
| `contained_counts` | no | whether a larger call covering this one counts as carrying it |

- **Key:** variant and allele. The length is in the token, so two deletions at one position are two rows.
- **A stated range replaces that part of step 3 or 4.** The call must fall inside it, after its own `CIPOS` and `CIEND` widen it. A part
  with no stated range is held to the default.
- **Refused:** an allele that is not symbolic or has no length; a range that leaves out the row's own value; min above max; a row
  stating nothing beyond its key.
- **Warned:** an allele no `variants.csv` row carries at that position.
- **Compile:** a parquet of its own, positions filled from `resolution.csv`, and `reverse` gives the authored cells back.

**One function in the format package** takes the row, the optional extent row and one call's type, start, length and intervals, and
returns `bool | None`, so consumers do not each write the rule. It reads no file. The numbers are named constants
beside it, and SCHEMAS.md states the rule in words.

**First for `variants.csv` only.** The key does not depend on the table, so `haplotypes.csv` (CYP2D6 `*5`) and RM65's
copy-number rows can join later under the same rule.

**Refused:** truvari's numbers as the default for deletions, for the 7 % above; columns on the variant row, since a tolerance is per
allele; a module-level tolerance, which would give one module two meanings of the same row.

**Tests.** Each arm of the rule, unknowns included, with real extents from the seven deletions; the padding base; each refusal by
`validate` as by `compile`; the round trip; a module without the table keeps both digests.

**Addendum, 2026-12-25: what the build showed.** Read on `build/014-rm688` (6d4c3677). Two changes to the rule above:

1. **A covering call that the row counts is a match at any overlap.** As written, step 5 applies only below 0.5. With
   `contained_counts` true, a covering call at an overlap of 0.4 then answers yes, at 0.6 unknown and at 0.75 yes. The
   author has already said that such a call counts, so from 0.5 up to 0.7 it is **true** as well. With `contained_counts`
   false or unset that band stays **unknown**: the call may be the row's own event, measured loosely.
2. **An answer reached only by widening the call is unknown.** The build moves a call inside its `CIPOS` and `CIEND` to
   the place closest to the row, and compares that. Under the default rule this turns "could be there" into yes. So the
   call is first read as written, and that answer stands when it is yes. When only the widened call matches, or only the
   widened call covers the row, the answer is **unknown**. When even the widened call misses, it is no. A stated range keeps
   the rule above: there the paper's range and the call's interval meet or do not.

Three choices of the build are accepted:

- With one stated range on a `DEL`, `DUP` or `INV`, the other part is held to 0.7 and 0.5 by itself.
- `CIPOS` and `CIEND` never widen an insertion's length.
- Two extent rows describing one variant row's allele, one by rsID and one by position, are refused.

**How change 2 reads in four cases** (the builder's questions, 66fa1076):

- One exception to change 2: a cover reached only by widening, with `contained_counts` false, is **no**. As written the call
  misses, and as widened it is a cover the author does not count, so both readings say no.
- **With one stated range, each part follows its own rule.** The stated part may be met by the widened call. The other part is
  still under the default, so if only the widened call meets it the answer is unknown. Otherwise stating a start range
  would loosen the length.
- A call that is unknown as written keeps its own reason, even when the widened call would match.
- Insertions follow change 2 as well: their start can be widened.

**Names.** The warning code `sv_extent_describes_nothing` stays: it names the finding. `sv_call_matches` (one call) stays, and
`sv_calls_match` becomes **`sv_any_call_matches`**. One letter apart, the two were easy to swap, and the new name says how several
calls combine.

The thresholds for duplications and inversions, and those for insertions, stay as they are, and stay marked as not measured.

**Tests for the two changes:** one covering call at overlaps of 0.4, 0.6 and 0.75 under each value of `contained_counts`;
one call that matches as written, one that matches only when widened, and one that misses even then.
