# Integrating 0.12 — what changed against the 0.11 surfaces

Finished at the 0.12.0 cut (2026-12-16), in the shape of [INTEGRATION_0_11.md](history/INTEGRATION_0_11.md) and for the
same four consumers: **just-dna-registry**, **just-dna-lite**, **just-dna-pipelines** (inside just-dna-lite) and
**just-module-creator**.

**What 0.12 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_12.md](history/ROADMAP_0_12.md): RM489, RM495, RM514 to RM517, and RM519, which joined it, and RM542, a new optional authored table
for a multi-SNP prediction model (IrisPlex, S198), which joined it on 2026-12-14 as the last train (D4).

## 1. The surface delta

### Old-reader breaks

A 0.11 manifest reader refuses a `compilation.warnings_summary` naming any new key below. A placed withdrawal writes
`rsid_retracted_but_placed` into the manifest. The other two rsID currency codes are emitted by the enricher.
The warning `duplicate_row_by_spelling` (RM543, D9) is written by a compile of a module carrying one
key spelled two ways on a table older than 0.8, so raise the format floor first (§ 2, upgrade order). So is
`match_rate_floor_deprecated` (RM542, D15), by a compile of any module whose `pgs.csv` states `match_rate_floor`, a
column 0.11 modules carry; `model_term_strand_ambiguous` only by one carrying the new `model_terms.csv`. The table is checked against the
vocabularies at `v0.11.0` by `schema/tests/test_old_reader_breaks.py`, so it lists every new closed member and nothing
else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_served_without_placement` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_currency_disagrees` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_retracted_but_placed` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `duplicate_row_by_spelling` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `match_rate_floor_deprecated` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `multiple_counted_alleles_at_site` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `model_term_strand_ambiguous` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `scoring_digest_unpinned` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `scoring_digest_mismatch` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `catalog_term_overrides` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `altered_score_reference_withheld` |
| `VALID_VERIFICATION_CHECKS` (field binding `verification_check`) | `scoring_digest` |
| `VALID_LINKS` (field binding `link`) | `identity` |
| `VALID_LINKS` (field binding `link`) | `multinomial_logit` |
| `VALID_COVARIATES` (field binding `covariate`) | `constant` |
| `VALID_STATISTICS` (field binding `statistic`) | `mean` |
| `VALID_STATISTICS` (field binding `statistic`) | `sd` |
| `VALID_STATISTICS` (field binding `statistic`) | `quantile` |
| `VALID_SCORING_DIGEST_ALGORITHMS` (field binding `scoring_digest_algorithm`, the prefix of a pgs.csv scoring digest) | `jdf1` |

### RM542 piece C1 — consuming a bound score

Read the optional `scoring` block for Catalog identity, effective signatures and analytic
reference counts. Older manifest readers ignore this field. The four new score warnings above
require a reader that recognizes their codes. Score licences use the existing annotation layer.
Read usable calibration from `score_references.parquet` and the independently derived HWE
summaries from `analytic_score_references.parquet`. A consumer applying an altered model
must combine the Catalog base with the authored overrides described in COMPILER.md.

### RM515: an rsID dbSNP serves without a placement is judged against the history snapshot

- When eutils serves an rsID with no GRCh38 placement, the currency check reads the installed `dbsnp_history`
  snapshot. An id the snapshot lists unsupported is `withdrawn`, online and offline alike (rs2152382691 under
  build 157 gets the same withdrawal verdict in both modes). An id it does not list stays live and carries the new
  warning code `rsid_served_without_placement`, one of the old-reader breaks above.
- `lookup_variant` reads the history snapshot offline too, and records it in the hint's `checked` and `snapshots`
  as `dbsnp_history`. Online, when eutils serves the id without a placement and the snapshot judges it differently,
  an unsupported record supplies the withdrawal. When Ensembl places the id, the hint carries
  `rsid_retracted_but_placed` with the same text as enrichment. The offline info line now reads "offline: live dbSNP currency and
  frequencies were not checked"; a consumer matching the 0.11 wording ("offline: rsID currency and frequencies
  were not checked") sees the new one.
- `lookup_variant` takes `dbsnp_history_cache: Path | None = None`, with the meaning RM514 gives it below.

### RM515 review round 1 — offline withdrawal over an Ensembl placement

Under RM546 (D13), enrichment keeps Ensembl's coordinate and records the dated dbSNP withdrawal in `resolution.csv`.
Both compile modes warn once per placed rsID. A hand-recorded `withdrawn` on a placed row now warns where it refused.
A live dbSNP placement supersedes the archive and produces the enricher's warning `rsid_currency_disagrees`.

### RM495 step 2: ClinVar's citations table says which links are a submitter's assertion method

No old-reader break: everything below is a parquet column, keys inside a block `SnapshotRelease` does not type (its
`extra="allow"` carries them), and new enricher names.

- **`citations.parquet`** (the `clinvar` lane's `citations/` sidecar) gains a nullable String column
  `assertion_method`: per (variation, PMID), `only` when every PubMed occurrence of that PMID in the variation's VCV
  record sits in an SCV's assertion-method attribute set, `never` when none does, `partly` when some do, and null when
  the XML was not read or does not hold the pair. Row set, row order and the other two columns are unchanged. A table
  built before 0.12, the hub's snapshot among them, has no such column; the reader answers every role `None` there.
- **`release.json`'s `citations` block** gains `vcv_xml_url`, `vcv_xml_sha256`, `vcv_xml_release_date` and
  `assertion_method_counts` (`only`, `partly`, `never`, `unanswered`). Built without the XML, the three `vcv_xml_*` keys
  are `null` and the counts hold `unanswered` alone.
- **CLI:** `just-dna-enricher clinvar citations` takes `--vcv-xml PATH` or `--download-vcv-xml` (with `--vcv-xml-url`);
  with neither, the column is written null and a yellow line says how to fill it. The lane rebuild fetches the XML as
  a third input (6.1 GB, about an hour's parse) and never publishes it.
- **New names in `just_dna_enricher`:** `clinvar.assertion_method_for`; in `clinvar_build`,
  `read_assertion_method_roles`, `AssertionMethodRoles`, `download_vcv_xml`, `VALID_CLINVAR_ASSERTION_METHOD`,
  `VCV_XML_FILENAME`, `DEFAULT_VCV_XML_URL`; `build_citations` takes `vcv_xml`, `vcv_xml_url` and `vcv_xml_sha256`, and
  `CitationsResult` carries the counts.

### RM495 step 3: `draft-panel` leaves a submitter's assertion-method citation out of `studies.csv`

Built on the default of 0.12's one interview question (leave the citation out, rather than keep it marked), which
was still open when it landed. No schema moves and no authored column is added.

- A (variation, PMID) the citations table marks `only` drafts no `studies.csv` row. `partly`, `never` and an
  unanswered role are drafted as before, ranked by RM494's breadth order, and the `--max-citations` cap counts the
  kept citations only. A re-draft never removes a row an earlier draft wrote on such a citation.
- New draft warnings: the method citations left out (links and distinct PMIDs); every panel variant with no
  `studies.csv` row after the run, by reason (every link a method citation; ClinVar links no PMID; links kept that
  wrote no row); and, where roles are missing, the citations kept unjudged, with the rebuild command when the table
  carries no roles at all. **A ClinVar snapshot pulled before 2026-12-11 carries no roles**: a draft from it writes the
  same rows as 0.11, with the "kept unjudged" line and the no-study finding beside them. Pull the lane again (§ 2).
- **The rebuilt hub snapshot, `clinvar_2026-12-08`**, carries the roles (NCBI's weekly 20261208 VCF, `var_citations.txt`
  and VCV XML). Its `release.json` names `builder_version` 0.11.0 because it was built from the `0.12` branch at
  187b021d, before the cut bumped the versions; 0.11.0 cannot build the `assertion_method` column. No reader gates on
  that field, the record is left as built, and the next rebuild stamps the right version.
- A consumer that counted or matched `draft-panel`'s warnings sees the new lines.

### RM517: `panel_provenance.genes_unmatched` counts only the rows under the block's significance (a corrected derivation)

- A requested gene now leaves the list only for a `variants.csv` row whose effective `clin_sig` (the cell, else the
  legacy booleans) is under the block's `significance`. A row with no effective significance decides nothing; an
  empty `significance` admits every row, as before. The list is written at draft time, so a recompile moves
  nothing: a block changes only when `draft-panel` runs again.
- The compiler's `panel_unmatched_has_rows` applies the same test and names the significance it read. Its code and
  the catalogued fragment "already appear in variants.csv" are unchanged; the significance follows the fragment.
- **A 0.11 compiler reading a block drafted under the new rule** warns `panel_unmatched_has_rows` once for a gene whose
  only rows are off the predicate (a plain warning, never a refusal, `strict` included). Compile with 0.12 to clear it.
- New format name: `just_dna_format.derive.under_panel_significance(effective, significance)`, which both tiers call.

### RM514: a host names the dbSNP history snapshot it supplies

- `enrich(..., dbsnp_history_cache: Path | None = None)` and the CLI's `just-dna-enricher enrich
  --dbsnp-history-cache DIR`. A path given is the only directory searched; `None` keeps 0.11's search
  (`JUST_DNA_DBSNP_HISTORY_CACHE`, then the lane under the cache base).
- A given directory that holds no snapshot is an unreachable source, never an empty answer: a `--rederive` keeps the
  recorded rows of the rsIDs it would have asked about (`@rederive-never-shortens`).

### RM519: `resolution.csv` credits dbSNP's history lane with a licence row

No behaviour moves; the registry now says what the code did.

- `DerivedProducer.release_lanes` for `resolution.csv` names `(dbsnp, dbsnp_history)`, and RM515's stopgap entry in
  `LANES_READ_WITHOUT_A_LICENCE_ROW` is gone. A row the lane placed, or a placed merge, writes the `dbsnp` row in
  `sources.csv` with the lane's release; a status cell alone writes none.
- `authority` gains the member `dbsnp` (an open vocabulary, so no old-reader break): a row a live dbSNP placement
  wrote over the history lane's withdrawal (review round 1, O1), `source=dbsnp`, its release withheld because the
  `esummary` record names no dbSNP build. A consumer that branches on `authority` sees one new value.

### RM516: the GRCh38 RefSeq accession map is in the format package

- `just_dna_format.vrs.REFSEQ_GRCh38`: a versioned RefSeq primary accession (`NC_000001.11`, …, `NC_012920.1`) to its
  chromosome. A host accepting the contig names the enricher's FASTA reader accepts no longer needs the enricher;
  the enricher's private `_refseq` now imports the table from there.

### RM489: Ensembl variants in a GRCh38 window

- New in `just_dna_enricher.resolver`: `variants_in_region(reference, chrom, start, end, *, limit=10_000) ->
  RegionVariants`, reading an inclusive 1-based window from a local Ensembl reference (no network). Each
  `RegionVariant` (`id`, `chrom`, `start`, `ref`, `alt`) is one nucleotide ALT in its trimmed spelling, kept when its
  trimmed start falls in the window, including records stored upstream of it. Rows come ordered by start, id, ALT,
  then ref; `RegionVariants.truncated` says whether the window holds more than `limit`.
- Bad bounds raise `ValueError`; an unreadable reference raises `EnsemblReferenceUnavailable`.

### Review round 1, C1

- `EnrichmentResult.clin_sig_comparison` and the CLI distinguish `compared`, `no_record` and `not_asked`. The last is the length of `ClinSigComparison.not_asked_reasons`, a default-empty list of (variant key, reason) pairs on the in-memory result.
- `ClinicalAssertionResult.not_asked` (default empty) lists the `variant_key`s the clinical-assertion pass could not ask ClinVar about (RM518's unreadable leftmost spelling), apart from `missing` and `covered`.
- `clinical_significance` in `verification.json`: `subjects` still counts compared values, as in 0.11. A run whose authored values were all withheld (none asked) now writes an `unsupported` skip with its reasons, so the merge keeps an earlier record's finding; before, it wrote an empty `ran` that replaced it. A module with no authored `clin_sig` writes the same record as before (RM527 asks whether that should be a skip).
- Concordance counts subjects asked by at least one leg. A contested subject withheld by ClinVar has an `unchecked` ClinVar call. `clin_sig_concordance(..., clinvar_unusable=True)` carries a failed lookup forward without querying the snapshot again.
- New format name: `just_dna_format.snapshot.release_block(release, name)`, the reader of a block a second half wrote into `release.json`.
- `draft-panel` checks `release.json`’s `citations.vcv_xml_sha256` for unjudged links. A recorded digest means the XML left the links without a role. Rebuild advice requires a readable release with no XML digest and a selection without roles.

### Review round 2, K1: a recorded live dbSNP answer is carried by a lap that cannot ask dbSNP

- A `resolution.csv` row recorded `live` for an rsID the history lane lists as unsupported (O1's live placement,
  `source=dbsnp`, or Ensembl's placement kept when dbSNP placed the id off the primary assembly) is carried verbatim,
  with its licence rows, by a merge or a `--rederive` during an eutils outage, offline, or with rsID verification off.
  Before, any such lap stamped it `withdrawn` (keeping dbSNP's coordinate on a merge) and validate and compile refused
  the module. A live check that confirms the withdrawal replaces the coordinate and the status together.
- New carry reason `resupport_undecided` (log text only, `rederive_words.CARRY_REASONS`; no schema vocabulary, no
  warning code): nobody asked dbSNP. A failed live request carries under `unreachable`.
- `lookup_variant` returns the live status `check_rsids` returns when live dbSNP places an id the lane says merged,
  and still reports the historical merge as a finding; before, `rsid_status` was `None`.

### The patches that landed after 0.11.0

No 0.11 patch was published, so these reach a consumer first in 0.12.0. None adds a field, a vocabulary member or a
warning code.

- **RM520, a corrected derivation:** the ClinVar drafter keys a shared citation on `ref` too, so an insertion and a
  deletion at one position each get their study rows. Re-run the draft on an affected module; it appends the missing
  `studies.csv` rows and keeps the existing ones in order.
- **RM532, text:** `recover_rsid`'s `none` note names a record that starts at the position with its alleles, and says
  where the alleles given are its other strand. The outcome stays `none`.
- **RM538:** `alleles.event_profile` drops VCF's `*` and returns `None` when `.` is among the alleles; a caller
  comparing profiles of joint-caller output gets one event where it got two.
- **RM540:** the ClinGen dosage pass adds no row for a gene whose newest ClinGen ratings did not change, and the
  `dosage` count line reads `genes with a new row: N` (it read `genes curated:`). Rows already duplicated stay.
- **RM558, repair 1, text:** an obsolete trait term's status names the terms its OLS4 record suggests considering;
  `replaced_by` never takes one. The public field is 0.13's.
- **RM559, repair 1, text and one request:** `recover_rsid`'s `none` says when GRCh37 has no such place (a contig it
  lacks, a position past the end, hg19's `chrM`), at the cost of one more paced request on an empty answer.
- **RM564:** `validate` withholds the orphan findings (`derived_row_orphan`, `study_variant_orphan`) while any row of
  a table they read did not load, so a mistyped cell no longer reads as every sidecar row being an orphan.
- **RM566:** `enrich_expression` stops at the page that passes `max_rows`, and the refusal reads "at least N rows
  would be written". A caller matching the old exact count changes its match.

### What a recompile and a re-derive move

**RM543 (D5): `content_signature` hashes a drug lower-case.** A module whose `drug` cells are spelled otherwise gets
a new `content_signature` on recompile, the corrected derivation of the identity two spellings of one drug used to
split. A gene keeps its case in the signature (HGNC symbols are mixed case, `C9orf72`; RM545). All 22 reference modules keep theirs byte for byte
(measured before and after). **`meta.parquet` moves**: its stamped `members_key` is now the canonical member set, every
value in its key form (a gene, a phenotype label, a haplotype name case-folded; an unphased genotype sorted; a number
written once), so a recompile of a module carrying `meta.csv` gets a new `artifact.digest`. Measured on the reference
corpus, compiled at the commit before RM543 and after it: `apoe_klvs_meta`, `cpic_gene_pairs` and `hla_alleles`, the
three carrying `meta.csv`, move `meta.parquet` and nothing else; the other 19 are byte-identical. On `meta.csv` and
`model_organisms.csv` (tables new in 0.8) two rows that are one key spelled two ways are now refused as a duplicate,
and a member matches the rows its key names in any spelling (`gene=apoe` the row stored `APOE`, `genotype=G/A` the
one stored `A/G`). On a table older than 0.8 such a pair compiles with the warning `duplicate_row_by_spelling` (D9).

`release_records.RELEASE_RECORDS["0.12.0"]`, measured at the cut against the published compiler 0.11.0 wheels, polars
2.2.0 and Python 3.14.8 on both sides, over the 22 reference modules both releases compile:

- **No `content_signature` and no warning moved** on any of them.
- **The parquet schema, and so `artifact.digest`, moved on 21.** `resolution_loci` (on `weights.parquet` and the
  positional parquets) and `studies.parquet`'s `proxy_loci` gain `rsid_status` and `fetched_at` (RM547), and
  `meta.parquet` gains `link`, `phenotype`, `phenotype_id`, `training_ancestry`, `versus` and `weight_coverage_floor`
  (RM542). `htt_repeat_expansion` carries neither table and did not move.
- **The only value that moved is `meta.parquet`'s `members_key`** (RM543, above), on three modules.
- **The manifest gains `scoring`** (RM542), null on a module with no prediction model.

`metaprs_cad` and `hirisplex`, the two prediction-model examples, are listed as unmeasured: 0.11.0 compiles neither.

With RM547 a reverse-only copy replays a dated withdrawal offline; the two edges it does not cover are RM549.
Two compile warnings change outside that corpus. `panel_unmatched_has_rows` counts only rows under the block's
significance and names the filter (RM517), so a module stating a `panel_provenance:` block may see it fire for fewer
genes, or not at all. A recompile of a placed withdrawal now writes `rsid_retracted_but_placed`.

**RM550: compiling into a directory that already holds an artifact now gives the same artifact as a clean one.** Until
0.12 the parquet of a table removed from the spec stayed in the directory, in `manifest.artifact.files` and in
`artifact.digest`. If you reuse output directories, compare each stored artifact's file list with its spec's tables: a
parquet with no table behind it is a leftover, and a recompile removes it. The compiler deletes only the artifact's own
parquet names from the directory, and only once nothing can refuse the compile.

For derived tables, `needs_rederive("0.11.0", "0.12.0", table)` answers `True` for:

- `resolution.csv`: RM546 keeps Ensembl's placement for an rsID dbSNP retracted and records the retraction beside it.
  RM515 judges an rsID dbSNP serves without a placement, or one the history lane lists unsupported,
  against the lane online as offline (D13 and K1 settle which answer wins), so a re-derive may write `withdrawn` alongside
  Ensembl's placement, or a live dbSNP placement with `authority` `dbsnp`. RM504 reads an online contig a
  partial local FASTA does not bind from seqrepo, and RM525 keeps an offline run's reads local, so the
  sequence-derived cells move for runs that used either.
- `sources.csv` (and its old name `licensing.csv`): the `dbsnp` licence row a live dbSNP placement now writes (RM515), and no
  `clingen` row at layer `gene_metrics` from a second gnomAD constraint pass (RM534, a patch from `main`; a merge keeps
  a stray row already written, so delete it or the sidecar and re-run).
- `clinical_assertions.csv`, `clin_sig_concordance.csv` and `clin_sig_authority_calls.csv`: RM518 asks ClinVar at a
  right-shifted indel's leftmost spelling, and C1's corrections to it drop a subject no authority was asked about from
  the concordance and record an unasked leg as `unchecked` rather than `no_record`.

It answers `False` for the rest. RM495 and RM517 change what `draft-panel` writes, which is authored: a re-draft
appends and never removes, so a study row an earlier draft wrote on a method-only citation stays until an author
removes it. RM514, RM489, RM516, RM519 and RM526 move no derived row. RM542 adds rows to `frequencies.csv` and
`sources.csv`, and the new `catalog_score_terms.csv`, only for a module that carries a prediction model, which no module
from 0.11 does.

---

## 2. What to change

### Upgrade order

1. **Format first, in every reader of a 0.12 manifest** (§ 1, old-reader breaks): raise `just-dna-format>=0.12.0`
   before a 0.12-compiled manifest reaches it. The summary counts the compiler's coded warnings
   (`findings.classify`), including `rsid_retracted_but_placed` and `duplicate_row_by_spelling`.
   The other two new rsID codes appear only in enricher findings.
2. **Then the compiler and the enricher**, all on `>=0.12.0`. A 0.11 compiler reading a panel block a 0.12 `draft-panel`
   wrote warns `panel_unmatched_has_rows` for genes whose rows sit off the block's significance (RM517).
3. **`uv lock`**, regenerated, committed with the floors.
4. **Ask both release questions for what you hold**: `needs_recompile(stamp, "0.12.0")` and
   `needs_rederive(from, "0.12.0", table)`. From 0.11.0 a recompile
   moves `artifact.digest` on nearly every module and corrects one value, `members_key`, on a module carrying
   `meta.csv`; a module that wrote a drug with a capital also gets a new `content_signature`. The re-derive answers are
   in § 1 (What a recompile and a re-derive move).
5. **Per box that drafts panels from the hub's ClinVar snapshot:** `cache pull --only clinvar`, which brings
   `clinvar_2026-12-08` with the citation roles (RM495 step 3). Until a box pulls it, a draft there writes 0.11's rows
   and says the roles are missing.

### Changes, by surface

1. **If you host the dbSNP history lane yourself:** pass it as `enrich(..., dbsnp_history_cache=)` or
   `--dbsnp-history-cache DIR` (RM514). A directory given that holds no snapshot is unreachable, never empty.
2. **If you read `lookup_variant`'s `rsid_status`:** an unsupported record can establish a withdrawal when eutils
   serves the id without a placement. The status carries `rsid_retracted_but_placed` when Ensembl places it (RM546). The offline info line
   now reads "offline: live dbSNP currency and frequencies were not checked".
3. **If you branch on `resolution.csv`'s `authority`:** it gains `dbsnp`, for a live placement written over the history
   lane's withdrawal (RM519, O1).
4. **If you read `clin_sig_comparison` or `verification.json`'s `clinical_significance`:** `not_asked` is now apart
   from `no_record`, and a run that could ask nothing writes a skip instead of an empty `ran` (C1).
5. **If you draft panels:** a ClinVar link whose every PMID occurrence is a submitter's assertion method drafts no
   `studies.csv` row, and `genes_unmatched` counts only rows under the block's significance (RM495, RM517).
6. **If you imported `just_dna_enricher._refseq`:** import `just_dna_format.vrs.REFSEQ_GRCh38` instead (RM516).
7. **If you annotate a genome and want prediction models:** a module may now carry one (RM542). A local model's terms
   are in `model_terms.parquet` and its classes in `meta.parquet`; a bound PGS Catalog score is in `pgs.parquet` with
   its terms in `catalog_score_terms.parquet`. The module gives the terms, and you evaluate them: how to count the
   alleles, what to report at partial coverage and when a reference distribution applies is in
   [SCHEMAS.md](SCHEMAS.md#published-prediction-models-012), worked through in
   [CONSUMING.md](CONSUMING.md#read-a-compiled-prediction-model). `multinomial_logit` gives one equation per
   non-reference class.
8. **If you write `pgs.csv`'s `match_rate_floor`:** it still compiles and now warns `match_rate_floor_deprecated` (D15).

---

## 3. Per-consumer check / change lists

Written from this repository's own record of each consumer (the liaison's notes, the consumers' suggestions in
[CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md)); no consumer checkout was re-read for this file.
The 0.12 preview, by the two askers, found nothing (2026-12-11).

### just-dna-registry (spec storage, catalog, serving)

The consumer RM514 (S185), RM515's lane and RM516 (S187) were built for. Its main was still on format 0.10 when the
preview closed.

**Change**

1. **Raise the format floor on every server first** (§ 2, upgrade order).
2. **Pass its provisioned history snapshot** as `dbsnp_history_cache` on every `enrich()` call; exporting
   `JUST_DNA_DBSNP_HISTORY_CACHE` into its process is no longer the only route (RM514).
3. **Import `REFSEQ_GRCh38` from the format** for its seqrepo-style endpoint, in place of the private enricher table
   (RM516).

**Check**

4. A re-derive with the history lane keeps Ensembl's coordinate for an unsupported rsID and records the
   withdrawal, date and history release. Validate and compile warn in both modes. Without a placement the withdrawal
   still refuses. A live dbSNP record placing the id again clears the withdrawal (RM546, D13).
5. A placed row may now credit `dbsnp` in `sources.csv`, and `authority=dbsnp` may appear (RM519).

### just-dna-lite (reference consumer, the annotating engine)

**Change**

1. **Raise the floors together**, format first (§ 2). Its lock was on 0.10.0 when 0.11.0 shipped.

**Check**

2. Ask both release questions for the modules it serves (§ 2, upgrade order).
3. Prediction models are new to read (§ 2, item 7): `hirisplex` (three multinomial models with intercepts) is the
   shape its IrisPlex request needs (S198), and `metaprs_cad` the additive one.

### just-dna-pipelines (inside just-dna-lite)

**Check**

1. Its wrapped enricher CLI gains `enrich --dbsnp-history-cache` and `clinvar citations --vcv-xml`,
   `--download-vcv-xml` and `--vcv-xml-url` (RM514, RM495 step 2).
2. `enrich`'s ClinVar cross-check output names `not_asked` beside `compared` and `no_record` (C1).

### just-module-creator (the MCP authoring plugin)

The consumer RM489 (S168), RM495 (S174), RM515 (S186) and RM517 (S188) were built for.

**Change**

1. **Its region and gene search of the Ensembl lane can read `variants_in_region`** (RM489), the public reader it
   asked for.
2. **Pass `rsid_status=None` through as withheld**, never as live, and match the new offline info line (RM515).
3. **Offer the new authoring surfaces** where it lists tables and commands: `model_terms.csv`, `score_references.csv`,
   the model columns on `meta.csv`, `pgs.csv`'s `model` and `scoring_digest`, and `draft-model-terms` (RM542).

**Check**

4. `draft-panel` leaves method-only citations out and says so in new warning lines; a hand-kept list of its warnings
   does not see them (RM495 step 3). With the hub's snapshot before the rebuilt lane is pulled, the "kept unjudged"
   line appears.
5. `genes_unmatched` keeps a gene whose only rows are off the block's significance (RM517), and a 0.11 compiler warns
   on such a block.

---

## 4. Known issues

Each line names the `RMn` that carries it. 0.13, the next odd minor, holds the decided fixes (RELEASE_CYCLE § Tic/tac).

From 0.12's review round 1:

- **A corrupt ClinVar citations sidecar escapes the drafter** as a `duckdb.Error` after `variants.csv` is written: the
  optional citation readers translate none (S3; RM521, 0.13).
- **A citations build from a local VCV XML records the `latest` URL** as its source (O3; RM522, 0.13).
- **`enrich_clinical_assertions` takes no sequence source**, so offline it asks no right-shifted indel (O4, RM518's
  Residuals; RM523, 0.13).
- **A module with no authored `clin_sig` records `clinical_significance` as `ran` with zero subjects**, where C1 made
  an all-unasked run a skip (C1's residual; RM527, 0.13).
- **Two hand-kept rosters**, the ClinVar miss reasons and `CARRIED_WARNING_CODES` (O5; RM524, parked).

From 0.12's review round 2:

- **`lookup_variant` reports Ensembl's position for an id where `enrich` writes dbSNP's** (a hint, never the compiled
  row), online and offline (K1; RM528, 0.13).
- **`check_rsids` during an eutils outage returns the history lane's answers** with no sign that dbSNP was not asked
  (K1; RM529, 0.13).
- **An empty SPDI writes the dbSNP row with no alleles**, and the clin_sig plan counts it as having no coordinate;
  no real run reaches it today: of 8,523 records eutils served, every placed one carried both fields, and the
  shape can appear only once eutils serves a dbSNP build newer than the lane (OP3; RM530, parked).
- **`rsid_currency_disagrees` reaches no `warnings_summary`** either, like `rsid_served_without_placement` (OP4;
  RM524, parked).

Filed since round 2, open at the cut:

- **`reverse_module` returns a bare `Path`**, so the attestation it drops reaches a library caller only as a log line
  (RM531, 0.13).
- **`clinpgx_draft` drafts no row for a deletion ClinPGx spells `del`**; 0.12 ships only the skip warning's words and
  rsIDs (RM533's rows half, 0.13), and those rows wait on a `pharm_variants` row with a mirrored insertion and deletion
  at one position being placed (RM536, 0.13).
- **A ClinVar draft can leave a variant with no study row**: RM495 step 3 leaves out a submitter's
  assertion-method citation, and when that was a variant's only citation no `studies.csv` row names it. Only the
  draft report says so; the compiler warns on such a variant from 0.13 (desk #694's answer, D2; RM539, 0.13).

From RM542 to RM548, the late additions:

- **A DOI's case and a CURIE's form still count in `content_signature`**, and so does a draft's pmid key (RM545).
- **Two reverse-path edges replay a dated withdrawal differently** from the online run (RM549).
- **A bound Catalog score is fetched live on every run that materializes it**; no cache lane holds it (RM551), and it
  cannot be bound from a file already on disk (RM552).

Carried from 0.11, each re-read against 0.12's code at the cut (2026-12-12) and still present; O1 widened RM509:

- **A merge into a target that later became unsupported** has no Ensembl target placement, and the history pass does
  not follow it (RM506, 0.13).
- **After reverse, strict's refusal for a history miss names no history cause** (RM507, 0.13).
- **Readers that still call the lane resolver directly**, now including O1's check of whether the dbSNP history
  lane is installed, so an unreadable lane can read as "no snapshot" or as nobody-asked (RM509, 0.13).
- **`rsid_ambiguous_one_variant`'s text is not lap-stable** (RM511, 0.13).
- **The ambiguous refusal reads `variants.csv` only** (RM512, 0.13).
- **At a mixed-fill mirrored site** the unclaimed genotype's sentence omits the placement verdict and the remedy
  (RM513, 0.13).
- **Two threads and a FASTA replaced mid-run** (RM510, parked until a real run hits it).
- Placement readers that bypass `usable_loci` (RM388, parked); the enricher does not say what compile will refuse
  (RM390, parked).
