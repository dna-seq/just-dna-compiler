# Upstream ledger — the data sources behind the cache lanes

Kept by the correspondence seat (`docs/seats/CORRESPONDENCE.md`); another seat that meets a symptom here sends it to the
correspondence seat rather than writing in this file. Asked for by the maintainer on 2026-11-07, relayed by the lead: "Is our
liaison watching al these releases? I would rather he to keep a table of built/published/available".

One row per lane in `caches.CACHE_LANES`. The three columns:

- **Available**: the source's own newest release, read off the source (its FTP listing, release index or
  `Last-Modified`), never off our cache.
- **Built**: the release label in this machine's cache, `/data/just-dna-cache/<lane>/release.json`, as
  `just-dna-enricher cache status` prints it.
- **Published**: the label in `release.json` at the root of the lane's HuggingFace repo
  (`locations.SNAPSHOT_REPO_IDS`), the copy every other machine pulls.

A cell is one of three things: a label, `none` (looked, and there is none), or `unchecked` with the reason (the
house algebra: an unknown is never written as a no).

## Marks

- **Last measured:** 2026-11-07, by hand (curl against each source, `cache status`, each HF repo's `release.json`);
  the published column re-read the same evening after the lead's four publishes, and `constraint` on 2026-11-08
  after the 0.8.2 publish. The built column re-read 2026-11-09 (`release.json` and `pull-record.json` in each lane).
- **Re-measured 2026-11-17** (the weekly bump), every column live: the sources by `curl`/`gh`, built by `cache status`,
  published from each HF repo's `release.json`. Two lanes moved at the source: `clinvar` and `mitomap` (below, sent to
  the lead). Nothing else moved; no published label changed since 2026-11-07.
- **Re-measured 2026-11-24** (the weekly bump), the same way. Every source reads as on 2026-11-17 (Ensembl 116,
  ClinVar weekly `20261115`, gnomAD 4.1.2, CIViC `01-Nov-2026`, STRchive v2.28.0, MANE 1.5, Open Targets 26.09)
  except `mitomap`: its dump moved again, `Last-Modified` 2026-11-18 06:01Z, sha256 `f7569c74…` where the published
  `release.json` names the 2026-11-11 dump (`ce7bea0b…`, built 2026-11-17 03:58Z, dataset
  `mitomap_2026-11-09+2026-11-03`). Whether its tables moved, and so its label, only a rebuild says: sent to the lead.
  Built here and published: unchanged since 2026-11-17.
- **`clinvar` re-read 2026-11-29** (the lead saw it in the 0.10.0 docs pass): ClinVar's weekly is `clinvar_20261122`
  (monthly `clinvar.vcf.gz` Last-Modified 2026-11-24), the published lane `clinvar_2026-11-15` (built 2026-11-17).
  One weekly behind, which a weekly source always is between rebuilds: no rebuild now. Re-measured at the 2026-12-01
  bump; two weeklies behind then goes to the lead as a rebuild, as on 2026-11-17.
- **Re-measured 2026-12-01 02:30Z** (the weekly bump), every column live as on 2026-11-24. Three lanes behind their
  source, all sent to the lead as rebuilds: `clinvar`, now **two weeklies behind** (weekly `clinvar_20261129`, the
  monthly's `Last-Modified` 2026-11-30 14:41Z; published and built `clinvar_2026-11-15`); `strchive`, **v2.29.1**
  released 2026-11-30 20:39Z (published `strchive_v2.28.0`; this machine still `v2.26.0`); `mitomap`, its dump
  `Last-Modified` 2026-11-25 06:01Z (published from the 2026-11-11 dump). CIViC answers 403 to `curl` for both
  `01-Dec-2026` and `01-Nov-2026`, so its row is unchecked this week. Ensembl 116, gnomAD 4.1.2, MANE 1.5, Open
  Targets 26.09 unchanged; every published label as on 2026-11-24.
- **Re-measured 2026-12-08** (the weekly bump), every column live as on 2026-12-01. Both uploads that waited on the
  person are on the hub: `clinvar_2026-11-29` and `strchive_v2.29.1` (desk #528, withdrawn as moot on 2026-12-07) and
  `mitomap_2026-11-24+2026-11-03` (desk #495, closed); this machine's cache carries the same three. Moved at the source:
  `mitomap` (dump `Last-Modified` 2026-12-06 06:02Z) and `opentargets` (a 26.12 directory on the FTP since
  2026-12-02, while the platform API still serves 26.09). Both sent to the lead. CIViC answers 403 to `curl` again, so
  its row stays unchecked. Two lanes new to `CACHE_LANES` since the table was drawn now have rows:
  `ensembl_rsid_index` (RM431) and `ipd_imgt_hla`. ClinVar's weekly is still `20261129`; Ensembl 116, gnomAD 4.1.2,
  MANE 1.5, STRchive v2.29.1 and ClinVar-GKM 2026-11-29 unchanged.
- **Re-measured 2026-12-15 ~17:30Z** (the weekly bump), every source and published column live; the built column read
  from `/data/just-dna-cache/*/release.json` only (nothing is pulled onto the failing data disk until it moves, so
  built lags published where another machine built). Moved at the source: `clinvar` (weekly `clinvar_20261208`, the
  monthly's `Last-Modified` 2026-12-09 15:53Z), **published already** as `clinvar_2026-12-08` (built 2026-12-10
  22:29Z, desk #698); `strchive` **v2.30.0** (2026-12-08 23:34Z; published v2.29.1); `civic`, whose `01-Dec-2026`
  files answer **200** now (published `01-Nov-2026`); `clinvar_gkm`, its Parquet set rebuilt from weekly
  **2026-12-08** (`build_date` 2026-12-10 14:08Z, line `v1/1.3` still current; published 2026-11-29). `mitomap`'s
  dump unchanged since 2026-12-06 (still behind, sent 12-08). Open Targets' API still 26.09. Ensembl 116, gnomAD
  4.1.2, MANE 1.5, IPD-IMGT/HLA v3.66.0-alpha, dbSNP 157 unchanged. `dbsnp_history` gets a row (it was missing).
- **Re-measured 2026-12-25 ~03:40Z** (the weekly bump; the 2026-12-20 catch-up bump skipped it), every source and
  published column live. The built column is **unchecked** tonight: `/data` is saturated (the sysadmin, 654869187) and
  nothing reads there that need not; it is as on 2026-12-15 below. Moved at the source: `clinvar` (weekly
  `clinvar_20261221`, the monthly's `Last-Modified` 2026-12-23 04:31Z; published `clinvar_2026-12-08`, so **two
  weeklies behind**); `strchive` **v2.31.0** (2026-12-23 23:07Z; published still v2.29.1, so two releases behind);
  `clinvar_gkm` **2026-12-20** (`ClinVarGkmClient.current_release`; published 2026-11-29). `civic` still serves
  `01-Dec-2026` (200); the hub's `release.json` was rewritten 2026-12-20 20:57Z but still names `01-Nov-2026`.
  `mitomap`'s dump unchanged since 2026-12-06 (still behind). Open Targets' API still 26.09 (FTP 26.12). Ensembl 116,
  gnomAD 4.1.2, MANE 1.5, IPD-IMGT/HLA v3.66.0-alpha, dbSNP 157 unchanged. Sent to the lead. 0.14's new lanes
  (`gtex_eqtl`, published `gtex_v8` 2026-12-24, and the GWAS lanes) join this table when 0.14 reaches `main`.
- **Re-measured 2027-01-01 ~01:20Z** (the weekly bump), every column live, the built one by `cache status`. The hub caught up between 2026-12-25 and
  2026-12-27: `clinvar_2026-12-21`, `strchive_v2.31.0`, `clinvar_gkm_2026-12-20`, `civic_01-Dec-2026`, `mitomap_2026-12-03+2026-11-03` and a new `cpic`
  hash are published. Moved at the source since: `civic` **`01-Jan-2027`** (out an hour before this read, so one monthly behind), and `clinvar`
  (weekly `clinvar_20261228`) and `clinvar_gkm` (**2026-12-28**), one weekly behind each, as a weekly source always is between rebuilds. Open Targets' API
  still answers 26.09 (FTP 26.12). `mitomap`'s dump is unchanged since 2026-12-06. Ensembl 116, gnomAD 4.1.2, MANE 1.5, STRchive v2.31.0,
  IPD-IMGT/HLA v3.66.0-alpha and dbSNP 157 unchanged. **This machine's cache is behind the hub** on `clinvar`, `cpic`, `civic`, `strchive`, `mitomap` and
  `clinvar_gkm`: a `cache pull`, the lead's. `gtex_eqtl` and `gwas_catalog` get their rows. Every published repo is on the hub's storage version 1, and every
  parquet there still lists a sha256. That matters because huggingface-hub 2.9.0 commits to version 2 repos by Xet hash, without computing one, and
  `upload._check_on_the_hub` compares sha256: re-read both before a repo is moved to version 2.
- **Next:** weekly, with the dependency bump; earlier when a lane's builder or a source announces a release.

## The table (2026-11-07, re-measured weekly; last 2027-01-01)

| Lane | Available (source) | Built (this machine) | Published (HF) | Behind? |
| --- | --- | --- | --- | --- |
| `ensembl` | Ensembl **116** (REST `/info/data`; FTP tops at `release-116`) | `ensembl-variation-2026_07_13-vep116.0` | `ensembl-variation-2026_07_13-vep116.0` (`ensembl_variations_split`, `manifest.json`; that repo has no `release.json`) | no |
| `ensembl_rsid_index` | derived from `ensembl` (RM431) | absent here (built only when named: `cache rebuild --only ensembl_rsid_index`) | none (no repo) | follows its parent |
| `dbsnp_history` | dbSNP **build 157** (`snp/latest_release/release_notes.txt`, 2025-01-15; `snp/archive/` tops at `b157/`) | `dbsnp_157` | `dbsnp_157` | no |
| `clinvar` | weekly **`clinvar_20261228.vcf.gz`** (read 2027-01-01; the monthly's `Last-Modified` 2026-12-29 14:59Z) | `clinvar_2026-12-08` | `clinvar_2026-12-21` (built 2026-12-25 14:33Z) | one weekly behind, the usual gap; this machine is behind the hub |
| `constraint` | gnomAD **v4.1.2** (`release/4.1.2/constraint/` exists; so does 4.1.1) | `gnomad_v4.1.2_constraint` (`/data/just-dna-cache/gnomad_constraint/`, pulled 2026-11-09 by the lead, RM420) | `gnomad_v4.1.2_constraint` (published 2026-11-08, builder 0.8.2, 19,511 genes) | no (RM410 moved the builder's default to 4.1.2, `constraint_build.py:61`) |
| `clinpgx` | unchecked: the archive's `Last-Modified` reads 2025-07-05, older than the label we built, so that header is not the release date | `clinpgx_2026-08-05` | `clinpgx_2026-08-05` | unchecked |
| `cpic` | unchecked: the label is a hash of the API's answer, so only a rebuild says whether it moved | `cpic_snapshot_b0ffd4c6f010` | `cpic_snapshot_1e49c41a9993` (built 2026-12-27 17:11Z) | unchecked; this machine is behind the hub |
| `drug_labels` | unchecked (ClinPGx, as above) | `clinpgx_drug_labels_2026-08-05` | `clinpgx_drug_labels_2026-08-05` | unchecked |
| `pharmvar` | unchecked: personal API key, and the label is a hash | `pharmvar_snapshot_9885ab99972d` (built 2026-12-14) | none (no repo: the lane is unpublishable) | unchecked |
| `pubmind` | `hg38_pubmind_db.txt.gz` modified 2026-08-24 | `pubmind_ca224ebf5ef3` (a hash) | none (no repo) | unchecked: a hash label cannot be compared with a date |
| `civic` | **`01-Jan-2027`** (200 to `curl`, `Last-Modified` 2027-01-01 00:20Z) | `civic_01-Nov-2026` | `civic_01-Dec-2026` (built 2026-12-25 16:11Z) | **yes**: one monthly behind since 2027-01-01; this machine two |
| `strchive` | **v2.31.0** (GitHub release `dashnowlab/STRchive`, 2026-12-23 23:07Z) | `strchive_v2.29.1` | `strchive_v2.31.0` (built 2026-12-25 16:07Z) | no; this machine is behind the hub |
| `mitomap` | `mitomap.dump.sql.gz` modified **2026-12-06 06:02Z** (unchanged, read 2027-01-01) | `mitomap_2026-11-24+2026-11-03` | `mitomap_2026-12-03+2026-11-03` (built 2026-12-27 06:10Z, after that dump) | no; this machine is behind the hub |
| `mitomap_miss` | derived from `mitomap` and `clinvar` | no label (`release.json` carries counts only) | none (no repo) | follows its parents |
| `mane` | **v1.5** (`release_1.5/` is the newest directory) | `mane_grch38_v1.5` | none (no repo) | no |
| `acmg` | unchecked: the list is a journal supplement, with no index to poll | SF **v3.3** (DOI 10.1016/j.gim.2025.101454) | none (no repo) | unchecked |
| `opentargets` | **26.12** on the EBI FTP (directory 2026-12-02 16:01, its tables 2026-12-02 14:22), but the platform API still answers `dataVersion` 26.09 (2026-12-08): staged, not yet announced | `opentargets_26.09` | `opentargets_26.09` (published 2026-11-04, readable since 2026-11-07) | **not yet**: behind once the platform serves 26.12; told to the lead as a rebuild to plan |
| `alphagenome_avi` | unchecked: no release index found yet | absent here | `2026-08-27` | unchecked |
| `clinvar_gkm` | Parquet set **2026-12-28** (`ClinVarGkmClient.current_release`, read 2027-01-01) | `clinvar_gkm_2026-11-29` | `clinvar_gkm_2026-12-20` (built 2026-12-25 16:08Z) | one weekly behind, the usual gap; this machine is behind the hub |
| `ipd_imgt_hla` | **v3.66.0-alpha** (GitHub release `ANHIG/IMGTHLA`, 2026-10-14) | `ipd_imgt_hla_3.66.0` | none (no repo: the curators ask hosts not to mirror, CC BY-ND) | no |
| `gtex_eqtl` | GTEx **v8**, the release the lane pins | absent here | `gtex_v8` (built 2026-12-24 22:21Z) | no |
| `gwas_catalog` | **2026-12-08** (`/gwas/api/search/stats`, read 2027-01-01) | absent here | `gwas_catalog_2026-11-19` (built 2026-12-25 09:22Z) | **by date, yes**: one release behind |

## What the table says

1. **On the published copy, no dated lane is behind its source** (2026-11-08). `clinvar`, `civic`, `strchive` and
   `mitomap` were behind when first measured and were published on 2026-11-07; `constraint` followed on 2026-11-08
   with 0.8.2 (RM410).
2. **This machine's shared cache is older than the published copy for one lane** (2026-11-09): `strchive` (no pull
   record, so RM420 leaves it; a move-aside, then a pull, left to the maintainer). `clinvar`, `civic` and `mitomap`
   were pulled on 2026-11-08, `constraint` on 2026-11-09 (the lead, RM420 on real data). Since the lead's 2026-12-01
   rebuild `strchive` is current here too: on 2026-12-08 every lane built here carries its published label.
3. **Three lanes have labels a date cannot be compared with** (`cpic`, `pharmvar`, `pubmind` are hashes). Their
   currency is known only by rebuilding and comparing hashes. Whether that is worth a weekly run is open.
4. **Lanes with a currency command already ask the source**: `clinvar_gkm` (`ClinVarGkmClient.current_release`)
   and ClinVar. The other lanes have none; the probe here is curl by hand.

## Adoption note: gnomAD constraint 4.1 → 4.1.2 (2026-11-07, for the lead)

Asked by the lead before the `constraint` pin moves: the file name, and what changed.

**The files** (bucket listing, `storage/v1/b/gcp-public-data--gnomad/o?prefix=release/<v>/constraint/`):

| Release | Data file | Size | Written | Beside it |
| --- | --- | --- | --- | --- |
| 4.1 (pinned) | `release/4.1/constraint/gnomad.v4.1.constraint_metrics.tsv`, plain TSV | 95.5 MB | 2024-04-18 | `README.txt`, the `.ht` |
| 4.1.1 | `release/4.1.1/constraint/gnomad.v4.1.1.constraint_metrics.tsv.bgz`, **bgzip** | 574.5 MB | 2026-03-25 | `gnomad.v4.1.1.gene_constraint_ht_README.md` (the field list), `gnomad.v4.1.1.loeuf_percentile_thresholds.tsv`, `model/`, the `.ht` |
| 4.1.2 | `release/4.1.2/constraint/gnomad.v4.1.2.constraint_metrics.tsv.bgz`, **bgzip** | 574.5 MB | 2026-09-23 | the `.ht` only (its field list is 4.1.1's README) |

So the `.tsv` name the builder would guess 404s because the newer releases ship only `.tsv.bgz`.

**What changed, from gnomAD's own notes** (the v4.1.1 post, `gnomad.broadinstitute.org/news/2026-03-gnomad-v4-1-1/`,
and the changelog entry for v4.1.2, 2026-09-28):

1. **4.1 → 4.1.1 recomputes the metrics**, on the v4.1 exomes:
   - low-coverage coding loci are now included, by allele number (AN%) as the coverage proxy and a coverage
     model for sites between 20% and 90% AN (sites under 20% excluded);
   - chrX and chrY get constraint metrics for the first time;
   - LOFTEE's `END_TRUNC` flag is revised, and the calculation behind LOEUF is updated, with new LOEUF threshold
     recommendations (the `loeuf_percentile_thresholds.tsv`).

   So **pLI, LOEUF, o/e and the z-scores move for genes that were already covered**, and genes gain rows. That is a
   content change of the snapshot, not a relabel.
2. **4.1.1 → 4.1.2 is constraint-only and fixes ranks**: 4.1.1 counted transcripts with missing values in the rank
   denominator, so `lof.oe_ci.upper_bin_decile` and the other bin fields filled deciles 0–7 only. "The constraint
   metric values themselves (including LOEUF) are unchanged; only the rank and bin fields differ." **Skip 4.1.1;
   take 4.1.2.**

**Against the builder** (`constraint_build.py`), measured on the first MiB of the 4.1.2 file:

- **Every column `_COLUMN_MAP` reads is present** (`gene_id`, `transcript`, `lof.pLI`, `lof.oe_ci.upper`, `lof.oe`,
  `lof.oe_ci.lower`, `lof.z_score`, `mis.oe`, `mis.z_score`, `syn.z_score`, `lof.obs`, `lof.exp`,
  `constraint_flags`), and so are `canonical` and `mane_select`, which the row pick uses. The file has **113
  columns** where 4.1 has 55; the new ones include array-valued cells (`[0,0,1,4,…]`, per-ancestry downsamplings).
- **Missing values are `NA`**, and the RefSeq row still carries `gene_id = 1` (`A1BG 1 NM_130786.4 true true`), so
  the "`mane_select` AND an ENSG-shaped `gene_id`" rule still separates the two MANE rows.
- **Three things the pin move has to carry**: read the `.bgz` (a gzip member stream, so a gzip reader takes it);
  the compressed download alone is six times the old plain file, so the snapshot's declared size (RM229) moves; and the lane label moves (`gnomad_v4.1_constraint` → a 4.1.2 one), which with
  item 1 means every module's `gene_metrics.csv` drafted from the snapshot reads as stale against the new lane.
- **`@constraint-two-releases`** applies: the snapshot and the live API route must stay distinguishable. Check
  which release the live route answers before the snapshot moves past it.

Not measured: the whole file (only its header and first rows), and whether the live API already serves 4.1.1+
values.

## Adoption note: ClinVar-GKM line v1/1.1 → v1/1.2 (2026-11-26, for the lead)

The lead met it first: `v1/1.1/parquet/manifest.json` answers 404 since 2026-11-26, and the lane's opt-in network
test (`test_the_live_manifest_still_reads_and_names_a_release`) went red on 0.8.10 and the 0.9.0 cut alike. Read
live the same day:

- **The line moved.** The root <https://data.clinvar-gkm.org/index.json> says `current: v1/1.2`. `v1/1.1/index.json`
  says `status: frozen`, `superseded_by: v1/1.2`, `parquet: null`, and its notes say a frozen line keeps no weekly
  fulls and no Parquet. So 1.1's Parquet set will not come back. Lines turn over: 1.0 → 1.1 moved every URL once
  already (`clinvar_gkm.py:82`).
- **The 1.2 manifest** keeps `source_release` and `files[]` (`name`, `size`, `sha256`), adds `release` (equal to
  `source_release`, newest `2026-11-22`) and names its builder `gkm-bundle-parquet 2.0.0`, "table spec sections
  2.0".
- **`allele.parquet` changed shape; this breaks the builder.** 1.1 kept the state, the expressions and the location
  inside one JSON column `data` (`docs/probes/LANES_0_8.md`). 1.2 has typed top-level columns: `id`, `type`, `name`,
  `digest`, `expressions` (list of `{syntax, value}`), `location`, `state` (`{type, length, sequence,
  repeatSubunitLength}`). `clinvar_gkm_build.indel_slice` selects `id`, `data` and JSON-decodes it, so a rebuild
  fails. The values are the same: three rows read carry `spdi`, `hgvs.g` and `gnomad` expressions and
  `state.type`.
- **`variation.parquet` is unchanged where we read it**: `id`, `mappings[].coding.{system, code}` and
  `constraints[].{type, allele}`; `constraints` gained `allele_section` and `allele_json` beside `allele`, which is
  still the VA id (two rows read; the dbSNP system is still `https://www.ncbi.nlm.nih.gov/snp/`).
- **A silent wrong answer:** the frozen `v1/1.1/index.json` still answers 200 with `latest_release: 2026-10-31`, so
  `latest_release_or_none` reads a stale "newest weekly" with no error. Nothing reads `status` or `superseded_by`.
- **Not hit:** the published `clinvar_gkm_2026-10-24` snapshot stays readable, so consumers are not affected; only a
  rebuild and the currency check are.

**Sorted: a source move that breaks our builder, patch-class.** The fix is the base URL, `indel_slice` reading the
typed columns, the test slice (`assets/clinvar_gkm_slice`) re-extracted from 1.2 by its README's recipe, and the
docs naming `v1/1.1`. The lasting half, a client that reads the root's `current` or the line's `status` and refuses
naming the new line instead of answering 404, is a design call. Sent to the lead 2026-11-26 (reply to 643876032);
placement (0.9.0 or a patch) is the lead's and the pm's. **Taken as RM470** the same day, both halves (v1/1.2 with the
typed columns, and a refusal naming a superseded line), built off the 0.9.0 cut; placement asked of the pm.

## Source note: PharmVar's allele function is CPIC's (2026-12-19, from S216 to S218)

Read 2026-12-19, offline, on this machine's snapshots (`pharmvar_snapshot_56d4125c2ce4` built 2026-09-03,
`cpic_snapshot_b0ffd4c6f010` built 2026-09-02); counts and vocabulary words only, since the PharmVar snapshot is not
redistributable.

- **What `function` is.** PharmVar's CYP2C19 GeneFocus (PMID 32602114, PMC7769975, section "CYP2C19 Allele function",
  read 2026-12-19): "PharmVar displays CPIC allele clinical function, using respective CPIC terms … Alleles that have not
  been assigned function by CPIC are shown 'not available'." Measured: 436 alleles joined by name with a function on
  both sides, all equal; 81 more DPYD alleles joined by their defining variants (PharmVar names DPYD by rsID, CPIC by
  HGVS), all equal. So the column is a copy of CPIC's and can differ from it only by release.
- **Its words.** In the snapshot's 1,173 core alleles: `function not assigned` 654, `uncertain function` 152, `no
  function` 119, `decreased function` 108, `normal function` 85, `unknown function` 49, `increased function` 6. The
  absence is spelled `function not assigned` in the data and `not available` on the pages.
- **Ungraded genes.** CYP1A2, CYP2A6, CYP2A13, CYP2C8, CYP3A4 and CYP4F2 have no allele with a stated function.
- **What it breaks here**: `enrich-pgx` reads the absence as a value (RM581) and counts PharmVar as a second panel
  (RM580). Re-read at the next PharmVar rebuild: a word outside the seven above is the first sign the map needs a member.

## Source note: gnomAD's GraphQL API drops `path` from "Multiple variants found" (2026-12-22, from S243)

Read live on 2026-12-22 ~03:00 UTC against gnomAD r4 (probes `s243/probe{,2,3}.py` in session f161e7f0's scratchpad). A
`variant(rsid:)` alias for a multi-allelic rsID (`rs334`) now comes back as a `null` node plus
`{"message": "Multiple variants found, query using variant ID to select one."}` with **no `path`**; our recorded fixture
has one. In a seven-alias batch the four pathless errors arrived **out of alias order**, so an error cannot be mapped back
to its alias by position, and an ambiguous `null` looks like an absent one. `variant_search(query:)` is unchanged (`rs334`
gives two ids; an absent rsID gives `[]`). The live API is not a cache lane, so it has no row in the table above; this note
is where its shape changes are kept. Our side: RM631 (`resolve_rsids` raised on it and lost the batch).

## Source note: CPIC's `implications` became a string on single-gene rows (2026-12-27, RM753)

Read live on 2026-12-27 06:08 UTC (`/v1/recommendation?select=id,implications,phenotypes,lookupkey,drugid,classification&implications=not.is.null&limit=5000`). Of 2159 rows, 1646 keep the per-gene object and 513 carry a plain
string. Every string row names one gene (`lookupkey` one key on all 513, the `phenotypes` gene equal on the 505 that
have one, 8 HLA-B rows with `phenotypes` empty), and every two-gene row (1432) is still an object. 73 of 109 drugs are
affected. The published `cpic_snapshot_b0ffd4c6f010` (2026-09-02) predates it. Our side: RM753 (enricher 0.14.4 refuses
the answer, so a rebuild and live drafting for those drugs fail). Reported by the lead (655431919). The `cpic` row in the
table above stays `unchecked`: the lane's label is a hash, and no rebuild can run until RM753 ships.

## Verdicts

- **`constraint`**: filed by the lead as **RM410** (2026-11-07) from the adoption note above, shipped in 0.8.2;
  `gnomad_v4.1.2_constraint` **published 2026-11-08** after enricher 0.8.2 reached PyPI (re-read from the hub).
- **`clinvar`, `civic`, `strchive`, `mitomap`**: rebuild and publish handed by the lead to the maintainer (2026-11-07);
  publishing is theirs. **Published 2026-11-07** on the pm's sign-off (re-read from the hub that evening).
- **This machine's shared cache** (`/data/just-dna-cache`): `clinvar`, `civic`, `mitomap` pulled 2026-11-08;
  `constraint` pulled 2026-11-09; `strchive` (`v2.26.0`) still old, as item 2 above says. Whose call that is, on a cache other seats' runs read, is the lead's.

## Outbound

None.
