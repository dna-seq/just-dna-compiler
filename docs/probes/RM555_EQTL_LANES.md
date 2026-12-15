# RM555 probe: per-tissue eQTL effects, Open Targets 26.09 against GTEx (v8, v10, v11)

**Date:** 2026-12-15, about 00:45 to 01:25 UTC (`date -u` read 01:17 near the end). **Probe:** unattended subagent for the pm seat. Nothing was written
to any repository and nothing was committed.
**Basis:** remote reads only. Parquet footers and single columns were read over HTTP range requests, plus three whole
Open Targets parts (41 MB), GTEx's v8 MAF ≥ 0.01 variant list (52.6 MB) and the 49 v8 eGenes files (133 MB, taken
out of the tar by byte range). In total about 0.85 GB was fetched. The local `/data/just-dna-cache/opentargets` lane
was read and not changed. Scripts and intermediate files are in the overlay's `pm/surveys` branch, `rm555/scripts/` and `rm555/results/` (6e87b8b)
and `…/gtexdata/`.

**Labels:**
- **[code]** read in the repository's code.
- **[file]** read in a file: the croissant, a README, a `description.tsv`, a module CSV.
- **[HEAD]** an HTTP HEAD or a bucket listing (`storage/v1` JSON API, EBI directory index).
- **[M]** measured from the bytes.
- **[API]** a GTEx Portal API v2 answer.
- **[page]** page text. The GTEx portal is a single-page app, so its pages were read from the bundle
  `https://gtexportal.org/js/app.c5f9f113.js` fetched on 2026-12-15; the routes are named below.
- **[I]** inferred. The step that could be wrong is named each time.

---

## (a) The Open Targets route

### a.1 The molQTL part of `credible_set` 26.09, measured over all 200 parts

All 200 parts were scanned [M], reading `studyLocusId`, `studyId`, `studyType` and one leaf of `locus`. The parts hold
2,990,567,440 bytes. part-00000's footer shows one row group (only that footer was printed), and every part mixes study types [M]. The scan reproduces the GWAS numbers
in LANES_0_8 §1.4 exactly (1,519,507 sets, 40,967,780 members), which checks the instrument.

| studyType | credible sets | member rows | distinct member variants |
|---|---|---|---|
| eqtl | 1,718,748 | 37,177,196 | 3,441,640 |
| sqtl | 844,764 | 15,735,182 | 1,622,398 |
| tuqtl | 521,558 | 10,519,074 | 1,548,170 |
| sceqtl | 123,630 | 6,109,118 | 927,343 |
| pqtl | 33,718 | 432,395 | 210,464 |
| **all molQTL** | **3,242,418** | **69,972,965** | **4,158,977** |
| gwas (kept today) | 1,519,507 | 40,967,780 | 3,007,117 |

Distinct counts are exact up to 64-bit hash collisions.

**What "eqtl" contains.** RM555's 1,718,748 is not gene-level expression only [M, scan joined to `study`]:
- It covers 36 projects. GTEx-v10 has 1,092,358 sets and 20,028,852 members; the other 35 projects have 626,390 sets
  and 17,148,344 members.
- GTEx-v10's eqtl sets split by quantification, read from the `studyId` prefix:

  | quantification | sets | members |
  |---|---|---|
  | `ge` (gene) | 389,798 | 7,804,587 |
  | `exon` | 374,627 | 5,980,613 |
  | `tx` | 327,933 | 6,243,652 |

- GTEx-v10 also carries sqtl (`leafcutter` 208,391 sets, `majiq` 554,637) and tuqtl (`txrev` 371,377).

**Gene and biosample.** All 2,838,730 molQTL study rows carry both `geneId` (ENSG) and `biosampleId`; neither has a
null [M, `study` read by column]. The `biosampleId` prefixes are UBERON 2,107,206, CL 520,077 and EFO 211,447 [M].
GTEx-v10 eqtl spans 48 biosamples [M].

**Columns.**
- Every eqtl member carries `beta`, `standardError` and the p-value mantissa and exponent, with no nulls in the sample
  parts [M]. Across all molQTL types, 2,536 sample members lack SE and p.
- The croissant does not say which allele `beta` is on [file: `credible_set.locus` subfields]. "On the ALT of
  `variantId`" is unverified.

**Size of a widened lane [I].** Three median parts (00004, 00090, 00172; 873,918 molQTL members) were built in
today's builder layout, one members file per part [code: `_build_credible_sets`], plus `gene_id`, `biosample_id`, `project_id`, `study_type`,
`beta`, `standard_error` and the p-value. Bytes per row were then multiplied by the exact counts above:

| kept | members × B/row | sets × B/set | total |
|---|---|---|---|
| eqtl, all quantifications | 37,177,196 × 18.29 = 680 MB | 1,718,748 × 34.3 = 59 MB | **≈0.74 GB** |
| GTEx-v10 `ge` only | 7,804,587 × 18.29 = 143 MB | 389,798 × 34.3 = 13 MB | ≈0.16 GB |
| all molQTL | 69,972,965 × 17.40 = 1,218 MB | 3,242,418 × 36.2 = 117 MB | **≈1.34 GB** |
| eqtl, posterior only (today's member shape, pooled) | 37,177,196 × 7.78 = 289 MB | — | — |

Per type, written one file per part as the builder does [I, same three parts]:

| type | B/member | B/set | members | sets | total |
|---|---|---|---|---|---|
| eqtl | 18.33 | 33.3 | 682 MB | 57 MB | 0.739 GB |
| sqtl | 15.69 | 38.4 | 247 MB | 33 MB | 0.279 GB |
| tuqtl | 17.69 | 36.2 | 186 MB | 19 MB | 0.205 GB |
| sceqtl | 22.78 | 39.7 | 139 MB | 5 MB | 0.144 GB |
| pqtl (217 sample sets only, weak) | 24.63 | 101.3 | 11 MB | 3 MB | 0.014 GB |
| all molQTL | 17.51 | 35.0 | 1,225 MB | 114 MB | 1.339 GB |

- **What could be wrong:** the bytes per row come from three median parts. part-00083 alone holds 11.1M members with a
  different type mix, and a full sort compresses differently.
- **The instrument, checked:** the sample writer rebuilt the GWAS members of the same three parts and matched the
  lane's own files `credible_set_members-00004/00090/00172.parquet` byte for byte: same row counts, and 9.39, 10.03
  and 9.61 B/row on both sides [M]. Whole-lane GWAS members average 9.46 B/row (387,644,574 bytes over 40,967,780
  rows [M]). The pooled posterior-only figure of 7.78 is therefore optimistic for a per-part writer; the per-part
  table above is the one to use.
- **Against the lane today:** it holds 5,455,568,981 bytes [M, `du`], so the eqtl half adds about 14% and all molQTL
  about 25%.

### a.2 Does any Open Targets dataset record what a study TESTED?

No. Each place a tested set could live was checked:

- **`output/`** lists 61 datasets [HEAD]. The croissant's record sets have no summary-statistics or tested-variant
  dataset [file].
- **`variant`** holds only variants with "phenotypic information … GWAS or molQTL credible sets, ClinVar, Uniprot or
  ClinPGx" [file: croissant].
- **`input/molqtl/`** holds `credible_set/` and `study/` only [HEAD]. So does `input/gwas/`.
- **`study`** lists nearly only studies that have a signal, so the gene-level tested set is not recoverable either.
  - GTEx-v10 `ge` has 303,152 studies, and 298,871 of them have a credible set; 4,281 do not [M]. The study table is
    close to an eGene list, not a tested-gene list.
  - For scale only, GTEx v8's own eGenes files list 1,207,976 gene×tissue pairs tested [M]. That comparison crosses
    releases (v8 against v10) [I].
- **`excluded/credible_set/`** holds credible sets dropped by QC, in the same 27 columns as `credible_set`. Part-00000
  has 27,721 rows whose flags include "Study not found in the study index" and "Subsignificant p-value" [M]. These are
  rejected signals, not a tested set.
- **`excluded/study/`** is one parquet part [HEAD]; it was not read.
- **`intermediate/variant_partition/`** is VCF-shaped CSV (`CHROM POS ID REF ALT …`) with no study column [M, first
  600 bytes]: the variant list sent to annotation, not a per-study tested set.
- **`study.summarystatsLocation`** points outside the release, and `hasSumstats` is a boolean.
  - For all 1,933,030 GTEx-v10 molQTL studies it points at
    `gs://eqtl_catalogue_processed_otar_internal_data/otar2077/GTEx_v10_majiq/sumstats/QTS000015/QTD0001xx/…cc.parquet`.
    An anonymous read answered **403**, and the bucket listing **401** [HEAD].
  - For other eQTL Catalogue projects it points at `https://ftp.ebi.ac.uk/pub/databases/spot/eQTL/sumstats/…`, which
    is public. For example, `QTS000015/QTD000116/QTD000116.all.tsv.gz` is 3.5 GB for one dataset, dated 2023-04-06
    [HEAD].
  - Those public QTS000015 files predate GTEx v10 and were **not** checked to be v10. They are a third source whose
    terms were not read.

**So absence from a credible set has three readings that Open Targets cannot separate:** not tested; tested with no
association; or associated but not fine-mapped into a 95% set. LANES §0.1 found the `locus` list cut at 95%.

---

## (b) The GTEx route

### b.1 Terms, read whole

Three passages bear on terms.

**`https://gtexportal.org/home/license`** ("GTEx Portal Data License") [page: route `/license` in the bundle,
component `licensePage`]. The page in full, minus markup:

> The GTEx Portal data is made available under the following license: INTRODUCTION Downloading data from the GTEx
> Portal servers indicates your acceptance of the following Terms and Conditions: No charges, usage fees or royalties
> are paid to the GTEx Portal for this data. GENERAL TERMS AND CONDITIONS Users of the data agree to: acknowledge the
> GTEx Portal as the source of the data by including the phrase "The data used for the analyses described in this
> manuscript were obtained from: [insert, where appropriate] the GTEx Portal on MM/DD/YY and/or dbGaP accession number
> phs000424.vN.pN on MM/DD/YYYY." in a clear and conspicuous manner, not indicate or imply that the GTEx Portal has
> endorsed its products/services/applications. Users who republish or redistribute the data (services, products or raw
> data) agree to: maintain the most current version of all distributed data, or make known in a clear and conspicuous
> manner that the products/services/applications do not reflect the most current/accurate data available from the GTEx
> Portal. These data are produced with a reasonable standard of care, but the GTEx Project makes no warranties express
> or implied, including no warranty of merchantability or fitness for particular purpose, regarding the accuracy or
> completeness of the data. Users agree to hold the GTEx Project and the Broad Institute and the U.S. Government
> harmless from any liability resulting from errors in the data. The GTEx Project disclaims any liability for any
> consequences due to use, misuse, or interpretation of information contained or not contained in the data. The GTEx
> Project does not provide legal advice regarding copyright, fair use, or other aspects of intellectual property
> rights. The GTEx Project reserves the right to change the type and format of its machine-readable data. The GTEx
> Project will take reasonable steps to inform users of any changes to the format of the data via the GTEx Portal.

**The documentation page's release policy** [page, route `/documentationPage`]:

> All datasets from phs00424.v5.p1 forward will follow the NIH GDS policy. This means that once released through
> dbGaP, there are no restrictions on use or publication.

and, in the release table: "New policy - once data is released, there are no restrictions on use or publication."

**The download page** [page, route `/downloads/adult-gtex`]: "Explore and download open-access Adult GTEx data …
Users interested in accessing protected data must apply for access separately". The eQTL tars sit under that open
access.

**What the terms say, for `SourceRow`:**
- **No named licence.** The page calls itself a licence but names no SPDX or Creative Commons licence.
- **Commercial use:** neither granted nor forbidden in words, so commercial terms are unknown. Under
  `@no-named-licence`, unknown commercial terms warn and never gate. "no restrictions on use or publication" is stated
  for data released through dbGaP.
- **Attribution required**, with a fixed sentence giving the date accessed and/or the dbGaP accession.
- **No endorsement.**
- **Redistribution is allowed, on one condition:** a redistributor keeps "the most current version of all distributed
  data", or says "clear and conspicuous[ly]" that it does not. A pinned v8 or v10 lane would need the second limb, as
  a stated field or notice.

**The allele a slope is on** [page, FAQ in the bundle]: "The effect sizes of eQTLs are defined as the effect of the
alternative allele (ALT) relative to the reference (REF) … the eQTL effect allele is the ALT allele, not the minor
allele." The v8 methods page says the same of NES.

### b.2 Sizes, from bucket listings and range reads

All files are in the public bucket `gs://adult-gtex`, served at `https://storage.googleapis.com/adult-gtex/…`
[HEAD; JSON API listing, 2026-12-15].

| release | artefact | bytes | how seen |
|---|---|---|---|
| v8 | `bulk-qtl/v8/single-tissue-cis-qtl/GTEx_Analysis_v8_eQTL.tar` (plain tar) | 1,562,828,800 | [HEAD]; members [M, tar headers by range] |
| v8 | of which 49 `*.signif_variant_gene_pairs.txt.gz` | 1,429,435,532 | [M] |
| v8 | of which 49 `*.egenes.txt.gz` (every gene **tested** per tissue, per `description.tsv`) | 133,316,870 | [M] |
| v8 | `references/v8/reference-tables/WGS_Feature_overlap_collapsed_VEP_short_4torus.MAF01.txt.gz` ("variants with MAF ≥ 0.01"), 10,770,860 variants | 52,580,994 | [HEAD], rows [M] |
| v8 | `…/GTEx_Analysis_2017-06-05_v8_WholeGenomeSeq_838Indiv_Analysis_Freeze.lookup_table.txt.gz` (all genotyped; **no frequency column**) | 821,916,072 | [HEAD], header [M] |
| v10 | `bulk-qtl/v10/single-tissue-cis-qtl/GTEx_Analysis_v10_eQTL.tar`, **gzip-compressed** despite the name (magic `1f 8b 08 00`) | 2,561,047,718 | [HEAD], [M] |
| v10 | split between signif pairs and eGenes | **not measured** | members cannot be listed without decompressing all 2.56 GB (over budget) |
| v10 | `bulk-qtl/v10/susie-qtl/GTEx_v10_SuSiE_eQTL.tar` | 174,469,120 | [HEAD] |
| v10 | `references/v10/…/GTEx_Analysis_2021-02-11_v10_WholeGenomeSeq_953Indiv.lookup_table.txt.gz` (no frequency column) | 859,897,187 | [HEAD], header [M] |
| v11 | `bulk-qtl/v11/single-tissue-cis-qtl/GTEx_Analysis_v11_eQTL.tar` (plain tar; dated 2026-01-15; "updates the GTEx V10 data to use GENCODE 47 … no new samples or donors") | 3,288,535,040 | [HEAD], [file] |
| v11 | of which 50 `*.v11.eQTLs.signif_pairs.parquet` | 3,137,102,289 | [M] |
| v11 | of which 50 `*.v11.eGenes.txt.gz` | 151,346,795 | [M] |
| all | all-pairs (every tested variant-gene pair) | **not measured** | see below |

**All-pairs.** Every release's `description.tsv` sends all-pairs to the requester-pays bucket `gtex-resources` [file].
- An anonymous request to `storage/v1/b/gtex-resources/o` answered **404 "The specified bucket does not exist"**
  [HEAD]. A requester-pays bucket that exists answers 400 to the same request, as Open Targets' bucket did.
- A billed GCP project might still reach it; that was not tried.
- The "~690 GB" in those rows names "the subdirectory GTEx_Analysis_v8_sQTL_all_associations". The same sentence is
  pasted under the eQTL rows, so it is **not** an eQTL all-pairs size.

### b.3 The per-tissue tested set without all-pairs

**v8 [M on counts, I on identity].**
- **The rule, from the page:** "Only variants with MAF ≥ 1% across all 838 samples were included … The mapping window
  was defined as 1 megabase up- and downstream of the transcription start site" [page, v8 methods].
- **Applied to the files:** MAF01 variants within ±1 Mb of each gene's TSS (`gene_start` on `+`, `gene_end` on `-`),
  for every gene in each tissue's eGenes file.
- **Result:** the count reproduces the file's `num_var` exactly for **1,207,976 of 1,207,976 gene×tissue rows across
  all 49 tissues** [M].
- **What could be wrong:** equal counts do not prove the same variants, and a per-tissue minor-allele filter would not
  show in a count.
- **Cross-check:** the MAF01 file and the API's `maf01` flag agree on all 171 Longevity Map variants [M against API].
- **So v8's tested set takes 52.6 MB plus 133 MB of open files**, and far less once reduced to gene id and TSS.

**v10 and v11: not established.**
- No v10 or v11 MAF list exists in the bucket. The prefixes `references/`, `variants/` and `annotations/` were listed
  in full [HEAD]; the v10 lookup table has no frequency column [M].
- The portal's methods text describes v8 only.
- The v10 eGenes files sit inside the gzip tar. The API answers `maf01` for v10 per variant, but nothing offline does.

---

## (c) Coverage: the 171 Longevity Map variants

**The survey file was not found.** Searched: `longevity-loci` (all of it, including `docs/longevitymap_v2/`),
`just-dna-lite` (including `docs/ROADMAP.md` RM19, `docs/longevitymap_v2/` and the worktrees), `desk`,
`oakvar-longevity`, `opencravat-longevity` and `longevity_gpts`. The only mentions of "95 of 171 / 23 not in GTEx"
are S199's text and RM19.

**The variant set used instead** [file]: the **171 distinct rsIDs** in
`/data/sources/just-dna-lite/data/modules/longevitymap_v2/variants.csv` (module 2.1.0, 513 rows). They were placed by
that module's `resolution.csv`: 179 GRCh38 loci (four rsIDs resolve to more than one), every one `resolved`, matched
**by chrom, start, ref and alt** against each listed ALT, never by rsID.

**GTEx [API: `dataset/variant?chromosome&pos`, then `association/singleTissueEqtl`, for `gtex_v8` and `gtex_v10`;
sequential].** Counts are rsIDs, allele-level:

| bin | v8 | v10 |
|---|---|---|
| 1. not in GTEx's variant set (no GTEx variant at the position at all) | 20 | 19 |
| 2. in the set, `maf01` false (never tested) | 18 | 18 |
| 3. `maf01` true, **0 significant pairs** (tested and null) | **36** | **22** |
| 4. `maf01` true, ≥1 significant pair | **97** | **112** |
| significant rows (variant × gene × tissue) | 4,404 | 5,861 |

- **Bin 3 for v8 is backed by the files:** the 133 rsIDs in bins 3 and 4 have 193,172 tested (variant, gene, tissue)
  triples by the b.3 rule [M on the v8 files, I on identity].
- **Bin 3 for v10 assumes** v10 tests by the same `maf01`-and-window rule [I, unverified].
- **The instrument check against S199** ("95 significant, 23 not in GTEx", v8) **reproduces exactly when keyed by
  rsID**, so the survey was rsID-keyed.
  - Looking up the 171 rsIDs in `gtex_v8` (`dataset/variant?snpId=`) finds 148 and misses **23** [API].
  - The 23 are this probe's 20 position-absent plus 3 that GTEx holds at the same position under another dbSNP151 id:
    `rs2519093` as rs977371848, `rs371933919` as rs528161076, and `rs10610954` as rs146423901.
  - Two of those three have significant pairs (43 and 11 rows), so 97 − 2 = **95**.
  - None of the 148 found by rsID sits at a position other than `resolution.csv`'s, so there is no placement problem.
  - Placing by alleles, as RM555 requires, recovers 3 variants the rsID survey called "not in GTEx".

**Open Targets [M: member variantIds over all 200 parts, allele-level].**
- 120 of the 171 have an allele in the `variant` index [M, local lane].
- By credible-set membership, by type:

  | membership | rsIDs |
  |---|---|
  | any eqtl credible set | 73 |
  | GTEx-v10 eqtl (any quantification) | 56 |
  | GTEx-v10 `ge` only | 45 |
  | any molQTL | 91 |
  | sqtl / tuqtl / sceqtl / pqtl | 42 / 44 / 17 / 24 |
  | gwas | 109 |

- The 73 eqtl rsIDs carry 1,876 memberships over 1,116 distinct (rsID, gene, biosample).

**Cross-tab: GTEx v10 bin against Open Targets membership** [M against API]:

| v10 bin | n | in an OT eqtl set | in a GTEx-v10 `ge` set | in no OT molQTL set |
|---|---|---|---|---|
| significant (4) | 112 | 68 | 45 | 28 |
| tested, null (3) | 22 | 2 | 0 | 18 |
| not tested (1, 2) | 37 | 3 | 0 | 34 |

The v8 cross-tab:

| v8 bin | n | in an OT eqtl set | not in one |
|---|---|---|---|
| significant | 97 | 61 | 36 |
| tested-null | 36 | 8 | 28 |
| not tested | 38 | 4 | 34 |

The 3 to 4 "not tested in GTEx, but in an OT eqtl set" are in other eQTL Catalogue cohorts.

**What this means for the consumer.**
- Of the variants Open Targets' eqtl sets do not contain (98), the reasons are:

  | reason (v10 bins) | rsIDs |
  |---|---|
  | GTEx-significant, not fine-mapped into a 95% set | 44 |
  | tested and null | 20 |
  | untested | 34 |

  A route-1 lane shows all 98 the same way.
- GTEx-v10 `ge` credible sets name 45 of the 112 rsIDs that GTEx v10 calls significant. The rest are lost to 95%
  fine-mapping, or sit in exon or tx studies.

---

## (d) Which route can tell not-tested from no-association

| | not tested vs tested-null | evidence |
|---|---|---|
| **Route 1, Open Targets** | **No**, for any variant, at any size | no tested-set dataset in the release; `study` lists only studies with a signal; `summarystatsLocation` for GTEx-v10 is 403; absence has three readings (a.2) |
| **Route 2, GTEx v8** | **Yes**, offline, from open files | MAF01 list (52.6 MB) + eGenes (133 MB) + ±1 Mb rule reproduces `num_var` for 1,207,976 of 1,207,976 gene×tissue rows (b.3); 36 of the 171 land in tested-and-null |
| **Route 2, GTEx v10 / v11** | **Not offline with what is public**; per variant only through the live API (`maf01`), and then only if v10 uses v8's rule | no v10 or v11 MAF list in the bucket; all-pairs bucket answers 404; v10 rule unread |

---

## What this decides, against RM555's default

The default is route 1, unless route 1 cannot say tested-and-null for the reporter's variants and GTEx can, at a
holdable size and under holdable terms; then route 2, on v10.

- **Route 1 cannot say tested-and-null**, measured for the whole release and for these variants. Widening costs
  ≈0.74 GB (eqtl) to ≈1.34 GB (all molQTL) [I]. What it gives is fine-mapped 95% members: 45 to 73 of the 171,
  depending on the slice.
- **GTEx can say it, but only on v8** at a holdable size: 1.43 GB of significant pairs plus 186 MB of tested-set
  inputs, all open. The terms are holdable with an attribution sentence and a "not the most current data" notice.
  Commercial terms are unknown, so they warn and do not gate.
- **The default's fallback names v10**, and v10's tested set is not obtainable offline from public files. Its
  significant pairs are a 2.56 GB gzip tar whose split was not measured; v11 is the same samples on GENCODE 47, with
  3.14 GB of significant pairs.
- **So each side loses something the consumer named.**

  | route | loses |
  |---|---|
  | Route 1 | not-tested vs none, for every variant |
  | Route 2 on v10 | the same, except through a live API |
  | Route 2 on v8 | currency: it is the reporter's release but not GTEx's current one, and the redistribution clause bites |

  On currency for any pinned GTEx lane: the newest release in the bucket is v11 (2026-01-15), while the portal says
  "The GTEx Portal displays V10 data" [page]. A v10 lane would owe the same "not the most current data" notice as a v8
  one.

- **Per the RM555 entry, this goes to the desk with both numbers:**

  | variants in | route 1 (OT eqtl sets) | route 2 (GTEx v8) |
  |---|---|---|
  | a positive answer | 73 of 171 | 97 of 171 |
  | the tested-and-null state | none (not available) | 36 of 171 |
  | untested | — | 38 of 171 |
