# D23 probe: the GWAS Catalog's bulk downloads against what the `gwas` pass writes

The pm's probe, run 2026-12-20 on the person's word, for D23: the GWAS Catalog's bulk downloads
(https://www.ebi.ac.uk/gwas/docs/file-downloads) become an offline lane for the enricher's `gwas` pass, with a query by
gene or trait and the harmonised summary statistics, in 0.14. The question: can the bulk files reproduce the rows the
pass writes from the REST API v2, field by field, and what do they add?

Nothing in the repository was changed. The scripts, the small outputs and the running notes (`FINDINGS.md`, F1–F15) are
on the private overlay, branch `pm/surveys`, folder `gwas_offline/`, at c763118. No
bulk data is there; §7 says how to fetch it again.

## 1. What was found, in short

- **The curated associations can be reproduced offline, but not from the TSV alone.** Neither association TSV carries an
  association id, and `GwasEffectRow._KEY_FIELDS` is `("association_id",)`. TSV rows cannot carry the key online rows
  carry, so the two could not merge in one `gwas_effects.csv`. The **experimental parquet export** does carry it: it is
  the v2 association payload column for column, and its rows go through the pass's own `_build_row` unchanged.
  Apart from the key, the 12-08 TSV built one row per API row for every probed rsID, and on 2,960 paired rows allele,
  size, p-value, frequency, PMID, accession and ancestry are all equal.
- **Through the parquet, every field matched on every shared key after two normalisations.** The probe covered three
  modules and 2,985 API associations. The key sets differed only by release drift (the parquet is 2026-11-19, the API
  2026-12-08). The two normalisations: `effect_size` on 134 OR rows is stored as Float32, and reading it back through
  its shortest float32 decimal recovers the published value. The order of multi-trait `trait_efo_id` differs on 222 rows,
  and sorting removes all of them. Both columns are in `GWAS_FACT_FIELDS`, so unnormalised they hash differently.
- **The parquet is experimental and lags.** It is in `releases/2026/11/19/experimental/parquet/` only, not in the
  2026-12-08 release; the Catalog says "This export is experimental" and "a regular update schedule is not yet
  established". Its planned `ancestries.parquet` is not out, so ancestry comes from the ancestry TSV, which folds to
  what `_ancestry` returns on every row once the split respects one group name that contains a comma.
- **The TSV cannot say OR or beta on every row.** One `OR or BETA` column; the kind is read off the CI text. Over the
  whole 2026-11-19 release, paired with the parquet, the rule "CI ends in increase/decrease ⇒ beta" is right 840,442
  times and wrong 310 (associations carrying both an OR and a log-OR beta). The unit survives verbatim, U+2009
  included, but it shares a cell with the interval, the direction, a leading `NR` and trailing qualifiers.
- **The online pass could not fetch the longevity module at all.** A 500-row page for rs10455872 took 33 s against the
  client's 30 s timeout, three times running, and the run wrote nothing. With a 180 s timeout it took 39 minutes and
  2,204 requests. An offline lane has neither problem.
- **The files add** gene and trait selection (the TSV's mapped and reported genes, the trait URIs), a per-study licence
  field, and summary statistics with standard errors, both alleles, positions and the nulls a curated table cannot hold.
- **The summary statistics are not uniformly CC0.** By the study records, 27,683 of 196,925 studies with summary
  statistics (14%) are under EBI's Terms of Use, and 11 say only "Please Refer to ReadMe File". The metadata YAMLs carry
  no licence field at all.

## 2. What was run

| What | Where | Size / rows |
|---|---|---|
| Associations v1.0 (`gwas-catalog-download-associations-v1.0-full.tsv` in `gwas-catalog-associations-full.zip`) | `releases/2026/12/08/` | 69 MB zip, 613 MB TSV, 34 columns, 1,213,683 rows |
| Associations v1.0.2 "ontology-annotated" (`…-alt-full.tsv`) | `releases/2026/12/08/` and `2026/11/19/` | 74 MB zip, 756 MB TSV, 38 columns, 1,213,683 rows (11-19: 1,206,717) |
| Ancestry v1.0 (`gwas-catalog-ancestry.tsv`) | `releases/2026/12/08/` | 54 MB, 316,362 rows, 247,773 studies |
| Studies v1.0, v1.0.3.1; ancestries v1.0.3.1; EFO mappings | `releases/2026/12/08/` | 82 MB, 138 MB, 56 MB, 19 MB |
| Experimental parquet (associations, studies, SNPs, genes, publications, efo-traits, …) | `releases/2026/11/19/experimental/parquet/` | associations 52 MB, 1,206,717 rows; studies 6.8 MB, 247,699 rows |
| `harmonised_list.txt` | `summary_statistics/` | 13 MB, 169,575 files, 169,012 studies |
| Harmonised sumstats GCST90448601, GCST006696, GCST90476442 | `summary_statistics/…/harmonised/` | 174 MB, 473 MB, 594 MB |

The release: `releases/latest/` is `2026/12/08`; the API's `/gwas/api/search/stats` and `/gwas/rest/api/v2/metadata`
both answered `2026-12-08` the same day, so the pass labelled its rows `gwas_catalog_2026-12-08` and the release dates
agree. No file states its release in-band (no parquet key-value metadata, no TSV header or zip comment); only the
directory path says it.

The live pass ran from the repository root against copies of three reference examples in the scratchpad:
`pgx_slco1b1_simvastatin` (rs4149056 via `pharm_variants.csv`), `hfe_hemochromatosis` (10 rsIDs, 9 of them rare), and
`longevity_studies` (5 subject rsIDs, among them APOE's rs429358; rs7412 is in the module's other tables but is not asked). The first two ran through `just-dna-enricher gwas`. The third failed
twice through the CLI (§5) and was run through `enrich_gwas(spec, client=GwasCatalogClient(timeout=180))`, which
changes only the timeout.

The file side was built two ways (`scripts/compare.py`):

- **parquet lane**: each parquet association whose `_links.snp` names a module rsID goes through `gwas._build_row`
  itself; the ancestry request is answered from the ancestry TSV in v2's shape, so `gwas._ancestry` does the fold.
- **TSV lane** (2026-12-08, the API's release): rows whose `SNPS` names a module rsID, put into the v2 field names and
  sent through the same `_build_row`. The OR/beta call and the CI split are this probe's rules. Rows were paired with
  API rows on a natural tuple (accession, rsID, effect allele, p-value, EFO set), and non-unique tuples were counted.

## 3. Online against offline, field by field

API rows: 2,995 over 16 rsIDs, 2,985 associations and 10 `not_found` (live pass, release 2026-12-08). SLCO1B1 382
rows, 368 requests; HFE 200, 190 requests; longevity 2,413, 2,204 requests in 39 minutes at the pass's one request a second.

**Keys.** Parquet lane: 2,946 shared `association_id`s, 39 API-only, 4 parquet-only. All 43 are release drift: the 39
are rs429358 neuropathology associations added in 12-08 (GCST90856800–10), and the 4 are rs4149056 testosterone
associations removed in 12-08. Both sets were checked against the 11-19 and 12-08 TSVs. TSV lane: no key. Per rsID it
built exactly the API's row count. The natural tuple pairs 2,960 rows uniquely and is non-unique 11 times on each side.

**Limits of the comparison.** None of the 2,985 selected rows is a haplotype or interaction row, and none matched on
`SNP_ID_CURRENT` alone (a merged rsID). "Equal" below covers neither case; the separators those rows use are measured
over the whole file further down, not compared with the API.

| field | from the TSV (2,960 pairs) | from the parquet (2,946 shared keys) |
|---|---|---|
| `association_id` | **absent: no column** | equal |
| `rsid`, `variant_key` | equal (select on `SNPS`) | equal (select on `_links.snp`) |
| `effect_allele` | equal; `-?` spelled the same (241,330 `rsN-?` parts in the file) | equal |
| `effect_size` | equal (text) | 134 differ: Float32. 0 after the shortest-float32 read |
| `effect_measure` | 6 differ (CI text outside the probe's rule: `unit increase novel`, `1.12-1.21`), and 310 per release are undecidable (both an OR and a beta) | equal |
| `effect_unit` | 6 differ (the same 6 rows); verbatim otherwise, U+2009 included, once a leading `NR` is read as the interval | equal |
| `effect_direction` | 6 differ (same rows as `effect_measure`) | equal |
| `standard_error` | none in either form, as in the API | none |
| `confidence_interval` | equal, once the bracket (or a leading `NR`) is split from the unit and direction that share its cell | equal |
| `risk_allele_frequency` | equal | equal |
| `p_value` | equal once `E` is written `e`; the pair survives past float64 (`2E-28539`) | equal (`pvalue_mantissa`/`_exponent`) |
| `p_value_num` | equal | equal |
| `trait` | 347 differ: order, case, and two label spellings (`Alzheimer's`/`Alzheimers`) | 222 differ: order |
| `trait_efo_id` | 217 differ: order only; URIs in the file, bare ids in the API | 222 differ: order only |
| `pmid`, `study_accession` | equal (`STUDY ACCESSION` only in the v1.0.2 file) | equal |
| `ancestry` | equal, from the ancestry TSV with a parenthesis-aware comma split (a plain split differs on 8) | equal, same source |
| `dataset` | from the directory path only | from the directory path only (11-19) |

Whole-file, same release (11-19 TSV against 11-19 parquet, 1,088,818 uniquely paired rows):

| TSV number + CI text | parquet | rows |
|---|---|---|
| number, CI ends `increase`/`decrease` | beta | 840,442 |
| number, CI ends `increase`/`decrease` | **OR** (and a beta) | **310** |
| number, bracket only / empty / other | OR | 69,304 |
| number, other CI text | beta | 11 |
| no number | neither | 178,751 |

Beta units match verbatim on 840,433 rows, and all 287 U+2009 rows match. The parquet's Float32 matches the TSV's
decimal on 1,066 of 69,614 OR rows as stored, and on all but 2 of 465,261 distinct values once read through the
shortest float32 decimal.

**What the rows look like.** Multi-SNP rows use ` x ` for an interaction (3,288 rows) and `; ` for a haplotype (1,956),
in `SNPS`, the risk-allele column, `CHR_ID`, `CHR_POS` and `MAPPED_GENE` alike, position by position. `CHR_POS` is on
GRCh38: the file does not say, but rs1800562, rs4149056 and rs429358 sit at `6:26092913`, `12:21178615` and
`19:44908684`, the GRCh38 positions the harmonised files give (FAQ E2: GRCh38.p14). It holds one position on 991,347 rows, none on 217,098
(coordinate-only `chrN:pos` variants and unmapped ones) and several on 5,238. The parquet's `locations` is a list.

## 4. What the files add

**Gene queries.** `MAPPED_GENE` is the Catalog's Ensembl mapping: comma-separated when the SNP lies in several genes,
`UP - DOWN` when it is intergenic, and `; ` or ` x ` between the SNPs of a haplotype or interaction row.
`REPORTED GENE(S)` is the author's and is empty on 78% of rows (curated until 2021). The three readings disagree:

| gene | mapped (in gene) | intergenic flank only | reported | any of the three | distinct rsIDs (in gene) | distinct rsIDs (any) |
|---|---|---|---|---|---|---|
| APOE | 3,068 | 1,611 | 407 | 4,821 | 20 | 85 |
| CYP2C9 | 57 | 56 | 20 | 120 | 25 | 64 |
| HFE | 429 | 0 | 149 | 468 | 17 | 39 |
| SLCO1B1 | 993 | 55 | 101 | 1,066 | 109 | 143 |
| MTHFR | 128 | 0 | 65 | 141 | 16 | 21 |

A query reading `MAPPED_GENE` as text counts APOE's 1,611 flank rows as APOE's. Rows per gene follow the number of
studies, not loci: APOE's 3,068 in-gene associations name 20 rsIDs.

**Trait queries.** By EFO id in `MAPPED_TRAIT_URI` (full URIs, `, `-joined; the API serves bare ids):
LDL cholesterol EFO_0004611 18,422 associations, 4,736 rsIDs, 353 studies (8,502 rows carry a second trait); type 2
diabetes MONDO_0005148 9,656, 5,523 rsIDs, 239 studies; eye colour EFO_0003949 201, 161 rsIDs, 16 studies. At ~250
bytes a row, LDL drafted whole is ~4.6 MB of `gwas_effects.csv`, and also a 4,736-variant `variants.csv`. The files hold
no ontology closure (`gwas-efo-trait-mappings.tsv` gives one broad parent per term), so "a trait and its children"
cannot be answered offline.

**The p-value's context.** The TSV's `P-VALUE (TEXT)` is filled on ~73k associations where the parquet and the live API
leave `pvalue_description` empty (association 55417143: TSV `(3-methyladipate; pimelate)`, API `""`). It is not a
`GwasEffectRow` column today, and it is the one curated fact found only in the TSV.

**Summary statistics.** 169,012 studies have harmonised files; a 40-file seeded sample averages 554 MB (median 497 MB),
so the tree is on the order of 90 TB. It can only be fetched per study. Two layouts are in use:

- **GWAS-SSF v1.0** (GCST90448601, GCST90476442): `chromosome, base_pair_location, effect_allele, other_allele, beta,
  standard_error, effect_allele_frequency, p_value, variant_id, rsid, hm_coordinate_conversion, hm_code`, sometimes with
  extra columns (`n, r2, q_pval, i2, direction`). `variant_id` is `<chr>_<pos>_<other>_<effect>`.
- **Legacy harmonised** (GCST006696, `file_type: ''`): `hm_variant_id, hm_rsid, hm_chrom, hm_pos, hm_other_allele,
  hm_effect_allele, hm_beta, hm_odds_ratio, hm_ci_*, hm_effect_allele_frequency, hm_code` beside the submitted columns.

All three are GRCh38, 1-based by their YAML, harmonised against Ensembl 95. Harmonisation flips alleles in place
(`hm_code` 11), so the curated row and the harmonised row can state one effect in opposite orientations: HFE C282Y in
GCST90476442 is curated as `G`, `0.4635 unit decrease` and harmonised as effect `A`, beta +0.4635, SE 0.01237, EAF 0.0669.
Coverage of the 16 subject rsIDs, per module (SLCO1B1 / HFE / longevity): GCST90448601 1/1, 0/10, 1/5; GCST006696 and
GCST90476442 1/1, 1/10, 4/5. Every common subject is present in the two European studies, and none of the ten rare ones
is in any. Many present rows are nulls (FOXO3 rs2802292 at p = 0.58 for parental longevity), which the
curated table cannot hold.

**Open Targets overlap.** The local snapshot (`/just-dna-cache/opentargets`, `opentargets_26.09`) has 57,675 GCST
studies in its credible sets. Of the 2,676 studies the three modules' API rows cite, 2,199 have credible sets there, 1,631 have harmonised summary statistics, and 1,235 have both. Of the 169,012 harmonised studies, 36,900 have
credible sets there. All three summary-statistics studies probed are in it. Open Targets publishes credible sets, not per-variant statistics, so the two lanes do not substitute for each other.

## 5. What contradicts gwas.py's docstring, or the pass

- "The v2 API states none" (the release, lines 101–102): `/gwas/rest/api/v2/metadata` now states
  `data_release_date`, Ensembl, dbSNP, EFO versions and the terms-of-service URL. `/api/search/stats` still answers the
  same date.
- rs4149056 "carries 386 associations" (2026-11-04): 382 on 2026-12-20. The four that left are testosterone studies
  present in the 11-19 release and gone from 12-08.
- The page size: 500 is accepted (no 400), but on 2026-12-20 a 500-row page for rs10455872 took 33 s, over the client's
  30 s read timeout. `--offline`'s help says there is no snapshot; for the longevity module the online path failed. It
  failed on its first subject here (rs10455872 sorts first); by the code, a failure on a later subject would discard the
  subjects already fetched too, since nothing commits before the end. rs429358 (1,468 associations) was never tried at
  30 s; its failure is expected, not observed.
- The `rs_id=` search matches the linked SNP, not the risk-allele text (association 19317440 names `rs1800562-?` but
  links rs1408272; `rs_id=rs1408272` returns it). The docstring does not say which. A file lane must select on `SNPS` or `_links.snp`.
- `standard_error` "v2 publishes none": true of the API, the parquet and the TSV. The summary statistics do publish it.
- `UPSTREAM_GENE_ID`/`DOWNSTREAM_GENE_ID` in the TSV are Ensembl ids, where the Catalog's fileheaders page says
  Entrez. Not the pass's claim, but anyone reading that page will be misled.

## 6. Terms (read 2026-12-20)

- https://www.ebi.ac.uk/gwas/docs/about: "The NHGRI-EBI GWAS Catalog and all its contents are available under the
  general Terms of Use for EMBL-EBI Services." and "Summary statistics are made available under CC0 unless otherwise
  stated."
- https://www.ebi.ac.uk/gwas/docs/faq: "GWAS Catalog summary statistics are released under the Creative Commons CC0
  1.0 Public Domain Dedication," "unless otherwise specified on the individual study page and summary statistics
  download page."; "Data submitted before March 2021 remains under the EBI Terms of Use, which already allow open reuse
  but are less explicit."; "A small number of datasets may have other license terms".
- https://www.ebi.ac.uk/about/terms-of-use (revised 14 October 2026): EMBL-EBI "places no additional restrictions on the
  use or redistribution of the data available via its Data Resources and Tools" "other than those provided by the
  original data owners"; "EMBL-EBI expects attribution".

So the curated tables, in any form, are under the same EBI terms `GWAS_CATALOG_TERMS` already records. Summary
statistics are licensed per study, and the licence is a field on the study record (`studies.parquet`
`terms_of_license`, three values seen), not in the file's YAML. GCST90476442 (published 2024-07-19, added to the Catalog
2026-10-29) is under EBI terms, so the licence cannot be read off a study's dates either.

## 7. How to re-derive

Everything is under `gwas_offline/` on the overlay; paths below are relative to it. Download into a fresh tree with
`scripts/download.sh`, `scripts/download_experimental.sh`, `scripts/download_1119.sh` and
`scripts/download_sumstats.sh RANGE GCST` (each file in its own directory, retried, then checked against
`Content-Length` by `scripts/verify_downloads.sh`). Live runs: `scripts/run_api.sh` and `scripts/run_api_timeout.py`
(from the repository root, against copies of the reference examples). Then, with `uv run python -I` from the repository
root:

| Script | Output | Section |
|---|---|---|
| `tsv_shapes.py TSV` | `out/tsv_shapes.txt` | separators, grammar, p-values, coordinates (F3) |
| `compare.py OUT TSV_1208 TSV_1119 PARQUET ANCESTRY API_DIR…` | `out/cmp_3mod/compare.txt`, `*_diffs.json` | §3 |
| `same_release_tsv_vs_parquet.py TSV_1119 PARQUET` | `out/same_release_tsv_vs_parquet.txt` | OR/beta, units (F13) |
| `float32_roundtrip.py PARQUET TSV_1119` | `out/float32_roundtrip.txt` | Float32 (F13) |
| `snp_vs_riskallele.py TSV PARQUET` | `out/snp_vs_riskallele.txt` | F9 |
| `gene_trait_counts.py TSV` | `out/gene_trait_counts.md` | §4 |
| `release_drift.py TSV_1208 TSV_1119` | `out/release_drift.txt` | F11 |
| `study_licences.py STUDIES_PARQUET [GCST…]` | `out/study_licences.txt` | §6 |
| `sumstats_probe.py FILE RSID…` | `out/sumstats_*.txt` | §4 |
| `ot_overlap.py OT_DIR HARMONISED_LIST API_DIR…` | `out/ot_overlap.txt` | §4 |
| `sample_tree_size.sh 40` | `out/tree_size_sample.txt` | §4 |

## 8. What it means for the design

These are the probe's readings for the 0.14 interview, not decisions.

1. **The key decides the lane's source.** Only the parquet carries `association_id`. A TSV lane would need a second
   identity: a content tuple (2,960 of 2,985 probed rows pair uniquely; over a whole release it is non-unique 205 times on the TSV
   side and 2,354 on the parquet side) or a
   release-scoped row number. Either changes what `GwasEffectRow` is keyed on, and an online row and an offline row for
   the same association would then be two rows. The three shapes, in the probe's order of preference:
   (a) read the parquet and accept that it is experimental, a release behind and unscheduled;
   (b) read the TSV of the stated release and take `association_id` from the parquet by joining on the content tuple.
   Rows newer than the parquet get no id and have to be withheld, never keyed some other way. The join has to leave the
   p-value text out: the TSV fills `P-VALUE (TEXT)` on ~73k rows where the parquet and the API leave
   `pvalue_description` empty, and with it in the key ~117k tuples a side never meet; without it 99.9% do;
   (c) ask EBI for an association id in the TSV or a scheduled parquet. (c) is worth doing beside (a) or (b).
2. **Offline and online rows hash equal only if both sides normalise.** Sort the joined `trait_efo_id`, and `trait` in
   the same order. Today the pass joins in served order, and the forms serve different orders. That changes the online
   pass too, and moves `gwas_effect_signature` on any committed table with a multi-trait row. Read the parquet's Float32
   through its shortest decimal. Build `p_value` from the mantissa/exponent pair, which the TSV's text also carries
   (`2E-28539` survives; capital `E`).
3. **The TSV's effect columns need rules the API does not.** The OR/beta call is undecidable from the file on the 310
   both-OR-and-beta rows per release. The CI cell mixes the interval, the unit, the direction, a leading `NR` and
   trailing qualifiers. A TSV lane has to withhold `effect_measure` where the CI text cannot decide, or take it from the
   parquet.
4. **Ancestry is solved by the ancestry TSV.** Split `BROAD ANCESTRAL CATEGORY` on `,`, union over stages, drop `NR`,
   sort, and it equals the API on every probed row. The parquet's `discovery_ancestry` is a different thing (sample
   descriptions such as "2104 European (Australia, …)").
5. **The release label has to come from the path, or from `/v2/metadata` asked when the lane is built.** No file
   states it, so the snapshot's `release.json` would be the only place a row's `dataset` can come from offline.
6. **Gene and trait queries need a stated reading.** In-gene mapped, intergenic flank, or author-reported: they give
   APOE 3,068, 1,611 and 407 rows. Trait queries are exact-id only, with no ontology closure in the files. A whole trait
   is thousands of rows and thousands of variants. A drafted table of that size is a different object from a module's
   `gwas_effects.csv` keyed to the module's own variants.
7. **Summary statistics are per-study fetches with per-study terms.** ~500 MB a study, two layouts, alleles reoriented by
   harmonisation, and a licence that lives on the study record and is CC0 for only 86% of studies with summary
   statistics (11 say no licence at all, which is the unknown arm). A sumstats row has no association id and states
   nulls. It is not a `GwasEffectRow`, so it means a new table kind, priced at the authored or derived layer as the
   interview decides. The one column the existing table already has room for is `standard_error`, which only sumstats
   fill.
8. **The online pass has a defect regardless of D23.** A 30 s read timeout against a 500-row page that takes 33 s means
   no variant with more than ~450 associations can be fetched today (rs429358 and rs10455872 among the probed subjects).
   And one failure discards every subject the run had already fetched. That is patch scope for the pm to file, not 0.14's.
