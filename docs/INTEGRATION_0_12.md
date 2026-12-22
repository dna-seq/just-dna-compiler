# Integrating 0.12 — what changed against the 0.11 surfaces

Finished at the 0.12.0 cut (2026-12-16), re-cut on 2026-12-20 under D22 at `62f9664e`, and published as 0.12.0 on
2026-12-20 (tag `v0.12.0`), in the shape of [INTEGRATION_0_11.md](history/INTEGRATION_0_11.md) and for the
same four consumers: **just-dna-registry**, **just-dna-lite**, **just-dna-pipelines** (inside just-dna-lite) and
**just-module-creator**.

**What 0.12 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_12.md](history/ROADMAP_0_12.md): RM489, RM495, RM514 to RM517, and RM519, which joined it, and RM542, a new optional authored table
for a multi-SNP prediction model (IrisPlex, S198), which joined it on 2026-12-14 as the last train (D4).

**The re-cut (D22).** The first cut waited on its publish while fixes were built, so 0.12.0 was cut again on
2026-12-20 with every one of them: the twenty-six items built on the `0.13` branch (§ 1, "Folded in from the `0.13`
branch") and the patches built after the first cut (§ 1, "The patches built after the first cut"). 0.13 opens again
with only what was not built.

## 1. The surface delta

### Old-reader breaks

A 0.11 manifest reader refuses a `compilation.warnings_summary` naming any new key below. A placed withdrawal writes
`rsid_retracted_but_placed` into the manifest. The other two rsID currency codes are emitted by the enricher.
The warning `duplicate_row_by_spelling` (RM543, D9) is written by a compile of a module carrying one
key spelled two ways on a table older than 0.8, so raise the format floor first (§ 2, upgrade order). So is
`match_rate_floor_deprecated` (RM542, D15), by a compile of any module whose `pgs.csv` states `match_rate_floor`, a
column 0.11 modules carry; `model_term_strand_ambiguous` only by one carrying the new `model_terms.csv`. The table is checked against the
vocabularies at `v0.11.0` by `schema/tests/test_old_reader_breaks.py`, so it lists every new closed member and nothing
else. The last two came with the re-cut: a compile writes `variant_without_study` (RM539) for any module with a variant
no `studies.csv` row names, and `population_without_ancestry` (RM557) for any with a `population` and no `ancestry`.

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
| `VALID_WARNING_CODES` (field binding `warning_code`, RM539) | `variant_without_study` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM557) | `population_without_ancestry` |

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
- `authority` gains the member `dbsnp` (an open vocabulary, so no old-reader break). Two kinds of row carry it, and
  `source` tells them apart, never `authority` alone (S236): a row a live dbSNP placement wrote over the history
  lane's withdrawal (review round 1, O1), `source=dbsnp`, its release withheld because the `esummary` record names no
  dbSNP build; and the history lane's own placement of an id dbSNP archived as unsupported, `source=cache`,
  `dbsnp_history_release` named, written offline too. A consumer that branches on `authority` sees one new value.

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

### The patches built after the first cut

Built and accepted on `main` while the first cut waited on its publish (D22). None adds a closed vocabulary member.

- **RM344:** an Ensembl cache directory answers from its parquet snapshot when DuckDB cannot open
  `ensembl_variations.duckdb`, warning once with DuckDB's message; with no parquet the resolver raises
  `EnsemblReferenceUnavailable`, and `enrich` reads it as a cache it could not ask.
- **RM312 and RM321, text and a test:** the reserved flags are described as names held for future use, with no behaviour.
- **RM545 part 2 and RM571:** a study draft compares citations as the compile does (a bracketed PMID and its digits, a
  multi-PMID cell in either order, a preprint by its DOI) and keeps two analyses of one paper the compile tells apart.
- **RM569:** `enrich` keeps a `source=manual` row of `resolution.csv` for a variant no table names, and names every row
  it drops. **RM572:** the frequency, ClinVar and Open Targets passes ask about the module's own variants only.
- **RM573:** a leftover Open Targets row is one more arm of `derived_row_orphan`, so `warnings_summary` may count it.
- **RM576:** a `model_terms.csv` term whose structural allele nothing can match warns with the existing code
  `symbolic_allele_unusable`, in both modes; nothing is dropped.
- **RM560, RM561 and RM562, text halves:** a check over an edited draft says its count includes the drafter's copies;
  the MITOMAP-miss note names the builder of its lane and `cache status` its label; `append_partial_rows` says it
  compares no cells.
- **RM570, a corrected derivation:** CIViC and PubMind find an indel at every anchored spelling, so a re-run can change
  `clin_sig_concordance.csv`, `clin_sig_authority_calls.csv`, their parquets and the CIViC findings in
  `verification.json`.
- **RM580 to RM582, three corrected derivations:** `enrich-pgx` reads PharmVar's function as CPIC's grade, its
  "function not assigned" as an absence, and the drafter's DPYD names; a re-run moves the allele-function findings.

### Folded in from the `0.13` branch

- **RM509.** `locations.resolve_*_reference` and every other `LaneResolver` now raise `LaneInspectionError` (an `OSError`) when inspection fails, where they logged and returned `None`. Call the resolver directly (`.inspect` is gone) and catch `LaneInspectionError` before `OSError` if you relied on `None` there.
- **RM589.** If you match messages, a failed inspection now includes `could not inspect snapshot at <path>: <OS error>`.
  In concordance, `no PubMind snapshot was provisioned` becomes `PubMind snapshot inspection failed`,
  and `no ClinVar snapshot was provisioned, or the one present would not answer` becomes
  `ClinVar snapshot inspection failed`. The other ClinVar cases now say `no ClinVar snapshot was provisioned`
  or `the ClinVar snapshot is present and would not answer`. The `published_refutation` detail changes from
  `a CIViC snapshot was located but could not be read` to `CIViC snapshot inspection failed`.
  In `assertions`, `skipped: no ClinVar snapshot reachable (provision one with` becomes
  `skipped: fix access to the ClinVar snapshot` for inspection errors and
  `skipped: ClinVar reference at <path> is present but not usable` for a failed read.
  The `enrich` summary changes from `clin_sig cross-check not run: the ClinVar snapshot is present but not queryable`
  to `clin_sig cross-check not run: ClinVar snapshot inspection failed` on inspection errors.
- **RM521.** Catch `ClinVarReferenceUnavailable` for a failed citation lookup, before any
  broader `ClinVarReferenceError` handler. The drafter warns once and keeps the variants.
- **RM522.** Readers that required URL strings in the `release.json` citations block must
  accept null for either `source_url` or `vcv_xml_url`. Use the corresponding SHA-256 to
  identify a local input.
  A caller of `clinvar_build.build_citations` that downloaded its inputs itself now passes
  `source_url` and `vcv_xml_url`: both default to `None` (they defaulted to ClinVar's two URLs),
  so a call that names neither records a local input.
- **RM575.** Read `ClinVarDraftResult.withheld` by `CLINVAR_WITHHELD_REASONS`. An empty
  mapping means no counts. Without role information the method-only count is `None`.
  `unjudged_links` counts links of unknown role before the cap and PMID check.
- **RM541.** Operators can run `just-dna-enricher cache verify [--only LANE]...` to check payload
  integrity. It exits 1 for a differing or missing file. Add `--repair` to move damaged files
  aside, then run the indicated pull to restore them.
- **RM523.** Pass `sequences=` to `enrich_clinical_assertions`, `compare_clin_sig` and
  `verify_clin_sig` to use the same reference as `enrich` for shifted indels. The CLI accepts
  `assertions --offline --sequence-uri fasta+file:///abs/path.fa`. Omitting the source keeps
  each entry point's previous lookup.
- **RM528.** For an rsID listed as unsupported, `lookup_variant` now gives the placement
  a fresh `enrich` run selects. Read `VariantHint.source` or the coordinate offer's source for
  the winning link. A live dbSNP placement carries `dbsnp`, a snapshot placement from Ensembl
  or dbSNP history carries `cache`, and a ClinVar placement carries `clinvar`.
- **RM529.** Check `RsidStatus.live_asked is False` to detect history answers returned by
  `check_rsids` during an eutils outage. `True` means the live batch answered and `None` means
  there was no live batch. Incomplete history coverage during an outage still raises
  `IdentifierUnavailable`.

- **RM558.** Read an obsolete trait's candidate successors from `TraitStatus.consider` (a list of
  CURIEs, empty when the record names none). Never treat them as `replaced_by`: OBO's `consider` names
  terms to review, and several may be listed.
- **RM563.** An `enrich` run that rewrites `clin_sig_authority_calls.csv` now logs one warning when
  the rewrite drops rows of authorities the concordance pass does not consult, counted per authority.
  A tool that keeps such a row by hand moves it to an `overrides.csv` row against
  `clin_sig_concordance.csv`. The warning has no code, so no manifest changes.

#### Reverse

**RM507.** Recompile to retain snapshot and dbSNP history misses in
`compilation.resolution_misses`. An older format reader ignores this optional key.
The manifest sits outside the Merkle root, so every module keeps its parquets and
`artifact.digest`, including a module with a miss.

**RM531.** A library caller can read `just_dna_compiler.compiler.reverse_loss_notice` before
reversing an artifact. It returns the finished verification warning or `None` for a missing
manifest or verification block. Pass the destination to name it in the remedy. An unreadable
manifest raises. `reverse_module` keeps its path return.

#### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `VALID_RECOVERY_OUTCOME` (RM559) | `place_unknown` | `none` |

A program that treats an unknown outcome as `none` reads a wrong contig as an absence.

#### Compiler warnings

- **RM511.** A consumer displaying the candidates for `rsid_ambiguous` or `rsid_ambiguous_one_variant`
  can read them from the enricher's `resolution.csv` in `rsid_alternates`. Both warning texts now point
  there on every lap.
- **RM512.** Validation and compilation also issue `rsid_ambiguous` for a pick cited only by positional
  tables or study proxies. Both modes warn, naming the tables and counting the rows. From 1.0, strict
  refuses the pick. A position-authored duplicate label for one known allele gets `rsid_ambiguous_one_variant`.
- **RM588.** An `update` override on a `resolution.csv` miss the manifest carries (`compilation.resolution_misses`,
  RM507) no longer gets `overlay_update_target_unreachable`: reverse restores that row, so an artifact does carry
  it. Where the row is absent the update now reads `overlay_update_unmatched`, the short-table finding. A miss on
  another build, or of a subject the module does not carry, is still unreachable.
- **RM513.** `rsid_genotype_reads_as_two_events` at a mixed-fill mirrored site is longer: after the per-genotype
  list it names each genotype still filled on both events, why, and the remedy. The pinned phrases are unchanged,
  so a consumer matching on them needs nothing; one comparing the whole sentence sees it move.
- **RM557.** In both modes, `population_without_ancestry` counts `studies.csv` rows with
  `population` text and no `ancestry` code. Expect one warning per affected module in
  `warnings_summary`. The message gives the row count and up to three examples.
- **RM584.** The strict refusal keeps its head through “A partial artifact would not be
  byte-reproducible;” and its code `unresolved_positions`. Consumers quoting “inject a complete
  Ensembl reference (ensembl_cache=) or compile without strict.” verbatim must update the blocking
  line in the authoring tool and the registry's error list. Match “have unresolved genomic positions
  after resolution” and display the full message. It now says “drop --no-resolve”, “the resolution
  table is not read for this build” (author coordinates), “no resolution.csv was supplied. For GRCh38,
  run just-dna-enricher enrich on the module.” or “the deprecated Ensembl reference supplied no position
  for these rows.” Several can apply. “no row for the key in resolution.csv” gives the four possible
  causes and says “Run just-dna-enricher enrich --strict, which refuses with the reason.” The snapshot
  and history clauses stay. Other entries can say “resolution.csv records not_found”, “only on another
  build” or “incomplete coordinate”. A rejected placement points to “see the refusal above”, distinct
  from “authored coordinate rows already claim every matching event”. All end with “Compiling without
  strict publishes these rows unplaced. That is an author's choice, not a fix.”

#### Corrected derivations

A re-derive or a re-run writes another value where 0.11 wrote one we no longer stand behind (Principle 3).

- **RM506.** Re-derive `resolution.csv` with the Ensembl and dbSNP history snapshots. When
  Ensembl places none of a merged rsID's final targets and dbSNP withdrew a target, enrichment
  marks the authored rsID `withdrawn` and uses the target's archived GRCh38 placement. Without
  a placement the row stays `not_found` and both compile modes refuse it.

- **RM527.** Expect `clinical_significance.skipped` to read `nothing_to_check` when no
  effective clinical claim is in scope. Regenerating the check or replacing a different
  skip changes the `verification.json` bytes once and recomputes the signature and nonce. Re-enriching
  unchanged authored bytes preserves a previous `ran`, even one with zero subjects.
  A real lookup with only answered absences still records `ran` with zero subjects.

- **RM586.** This supersedes RM527's rule for a previous empty run. Re-enriching unchanged
  authored bytes changes `verification.json` once when `nothing_to_check` replaces a
  `ran` with zero subjects and zero findings. The writer recomputes the signature and nonce.
  This applies to every check. Other skips preserve the earlier run.

- **RM556.** Re-run `litvar coverage` on a module with coordinate-keyed loci. Each newly
  identified rsID that LitVar answers increases the `literature_coverage` record's `subjects`.
  An rsID already asked counts once. The detail reports any coordinate loci still lacking an
  rsID, and a module with only such loci now records the `unsupported` skip.

- **RM536.** Recompile with the existing `resolution.csv` to place pharm variants, haplotype
  definitions and score terms whose allele fits a mirrored insertion and deletion when the
  second source identifies a single remaining locus. Each row that gains a coordinate increases
  `compilation.positional_rows_placed`. The warning names the filled and omitted spellings.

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
  `replaced_by` never takes one. The public field came with the re-cut (RM558, above).
- **RM559, repair 1, text and one request:** `recover_rsid`'s `none` says when GRCh37 has no such place (a contig it
  lacks, a position past the end, hg19's `chrM`), at the cost of one more paced request on an empty answer.
- **RM564:** `validate` withholds the orphan findings (`derived_row_orphan`, `study_variant_orphan`) while any row of
  a table they read did not load, so a mistyped cell no longer reads as every sidecar row being an orphan.
- **RM566:** `enrich_expression` stops at the page that passes `max_rows`, and the refusal reads "at least N rows
  would be written". A caller matching the old exact count changes its match.

### 0.12.1, the first patch (2026-12-21)

Published as 0.12.1 on 2026-12-21, tag `v0.12.1` on `6be71aa0`.

All three packages move to 0.12.1; no closed member is new, so no reader breaks. What a consumer may see:

- **RM577, a corrected derivation:** a `resolution.csv` key spelled `RS…` now places its row; a recompile gives such a
  row its position, and reverse writes the key back canonical.
- **RM578, a corrected derivation:** a study naming a coordinate-authored variant by its lead rsID is joined to it, so
  the weights row's `effect_unit` is filled and the false orphan warnings go. Reverse still drops a placement filed
  only under the lead rsID: RM604, 0.13.
- **RM579 and RM590, text:** `resolution_not_injected` is withheld beside a refusal for two copies of
  `resolution.csv`, and says "present but places nothing" for a header-only table; the missing-file sentence is
  unchanged.
- **RM596, a corrected derivation of `compilation.warnings`:** `diplotype_phase_ambiguous` runs after the positional
  fill, so it fires on a CPIC draft whose sites get `ref` from `resolution.csv`.
- **RM585, RM591, RM592, text:** the ClinVar draft's "kept unjudged" sentence says where it counted; an unreadable
  CIViC lane no longer also logs "no snapshot provisioned"; the `reference_allele` record's `detail` names resolved
  rows with no reference base, and a run where none states one reads `nothing_to_check`.
- **RM595:** a new CPIC draft writes `haplotypes.csv` `ref` from CPIC's reference row (the allele stating every site
  of the gene), so a new draft's coordinate-only keys carry the base; a module drafted earlier keeps its nulls.
- **RM597, a corrected derivation of `sources.csv`:** a full `--rederive` keeps the licence row of a source only a kept
  `source=manual` resolution row names.
- **RM606, a corrected derivation of `gwas_effects.csv`:** one slow page no longer fails the `gwas` pass; its rsID is
  named as unanswered and the others are written.
- **RM612:** `cache verify` reads the directory `cache status` reports, `.env` included.

`RELEASE_RECORDS["0.12.1"]` is a measured zero: no reference module moved, so `needs_recompile(stamp, "0.12.1")`
answers no move. RM577, RM578 and RM596 are corrections it cannot see, declared here: recompile a module that carries
an `RS…`-spelled resolution key, a study placed only by its lead rsID, or a CPIC haplotype table with no authored `ref`.
`needs_rederive("0.12.0", "0.12.1", table)` is `True` for `sources.csv` and `gwas_effects.csv`.

### 0.12.2, the second patch (2026-12-21)

Published as 0.12.2 on 2026-12-22, tag `v0.12.2` on `5952e197`.

Only the enricher moves, to 0.12.2; format and compiler stay at 0.12.1, and no closed member is new. What a consumer
may see:

- **RM616, the 0.12.1 regression S229 found:** `enrich_gwas(client=...)` again accepts a client that is not a
  `GwasCatalogClient`, as 0.12.0 did; 0.12.1 read a private counter off it and raised `AttributeError` before the first
  variant. For such a client `requests_made` counts the pages it returned and the size refusals it reports, as in
  0.12.0; for ours it counts every page attempt. A test that replaces `gwas.GwasCatalogClient` with a factory keeps
  working too.
- **RM614:** `gwas --strict` refuses an unusable association, an underflowing p-value or an unreadable effect before it
  writes, so a refused run leaves `gwas_effects.csv` and its licence row as they were; 0.12.1 wrote both, then
  refused. Best effort is unchanged.

`DERIVATION_RECORDS["0.12.2"]` is examined and empty, so `needs_rederive("0.12.1", "0.12.2", table)` is `False` for
every table, and no module needs a recompile.

### 0.12.3, the third patch (2026-12-22)

Published as 0.12.3 on 2026-12-22, tag `v0.12.3` on `192a2c51`.

All three packages move to 0.12.3. Format moves only because its release record gained this release's entry; no
closed member is new, so no reader breaks. The enricher's floor on duckdb rises to `duckdb>=1.3.0`, and duckdb 2 is supported from this release (RM629).
What a consumer may see:

- **RM629, duckdb 2:** the enricher's gene-keyed lookups read on duckdb 2.0 (they failed with `BinderException:
  Deprecated lambda arrow`), and a damaged parquet or `.duckdb` file still falls back or names its repair there, as on
  1.x. `parquet_reads.is_database_open_failure` is new beside `is_parquet_read_failure`.
- **RM631, a corrected derivation of `resolution.csv`:** a multi-allelic rsID (`rs334`) in a gnomAD rsID batch no
  longer fails the whole gnomAD link; the batch is answered and an absent rsID stays "not found". The frequency and
  constraint passes still raise on it.
- **RM630:** `alphagenome check` scores an rsID-only row through the module's `resolution.csv` (with `overrides.csv`
  applied) instead of skipping it; rerun the check to refresh its verification record.
- **S244, text:** the missing-AVI-snapshot warning names `cache pull --only alphagenome_avi` first. It lands in a skip
  record's `detail`, which no signature covers.
- **RM617, text:** a refused `gwas --strict` run reports its counts once, in `GwasError`, and no longer warns that it
  recorded rows.
- **RM618:** a local Ensembl or ClinVar snapshot missing columns raises `EnsemblReferenceError` or
  `ClinVarReferenceError` at open, naming the columns and the pull, where it raised DuckDB's `BinderException` on the
  first query.
- **RM623:** offline `lookup` reads the bundle's local FASTA, so a dbSNP-history indel it can anchor no longer reads
  "needs a reference anchor".
- **RM621, compiler:** `conclusion_names_other_genotype` no longer fires on a genotype the conclusion names as its
  comparison group ("compared with people who carry C/C"). Its code and text are unchanged; over 874,939 rows the same
  ten findings fire before and after.
- **RM619, compiler:** `scaffold.COMPANION_KINDS` maps `model_terms.csv` to `meta.csv` and `score_references.csv` to
  `model_terms.csv` and `meta.csv`, unless `pgs.csv` is requested beside them, and the scaffolded `meta.csv` of a local
  model is an outcome row.
- **RM622, RM626, RM627, `draft-model-terms`:** a workbook (`.xlsx`, `.ods`, `.xls`) is refused by name, read from its
  bytes; a typeset minus sign (U+2212) reads as `-`; `--column chrom= --column start=` leaves the paper's coordinates
  unread.

`RELEASE_RECORDS["0.12.3"]` is a measured zero against 0.12.1 (no compiler 0.12.2 exists): no reference module
moved, so `needs_recompile(stamp, "0.12.3")` answers no move, and nothing in this patch needs a recompile.
`DERIVATION_RECORDS["0.12.3"]` declares one corrected derivation, `resolution.csv` (RM631), so
`needs_rederive("0.12.2", "0.12.3", "resolution.csv")` is `True` and every other table answers `False`.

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

- **No `content_signature` moved** on any of them, and at the first cut no warning did. The re-cut added two
  warnings: `variant_without_study` (RM539) and `population_without_ancestry` (RM557) fire on seven of them, as the
  record's declared warnings change names.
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
3. **If you branch on `resolution.csv`'s `authority`:** it gains `dbsnp` (RM519), on two kinds of row: a live placement
   written over the history lane's withdrawal (`source=dbsnp`, O1), and the history lane's placement of a withdrawn id
   (`source=cache`, release named, offline too). Read `source` to tell them apart; `authority=dbsnp` alone does not
   mean live (S236).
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

- **Two hand-kept rosters**, the ClinVar miss reasons and `CARRIED_WARNING_CODES` (O5; RM524, parked).

From 0.12's review round 2:

- **An empty SPDI writes the dbSNP row with no alleles**, and the clin_sig plan counts it as having no coordinate;
  no real run reaches it today: of 8,523 records eutils served, every placed one carried both fields, and the
  shape can appear only once eutils serves a dbSNP build newer than the lane (OP3; RM530, parked).
- **`rsid_currency_disagrees` reaches no `warnings_summary`** either, like `rsid_served_without_placement` (OP4;
  RM524, parked).

Filed since round 2, open at the cut:

- **`clinpgx_draft` drafts no row for a deletion ClinPGx spells `del`**; 0.12 ships only the skip warning's words and
  rsIDs (RM533's rows half, 0.13).

From RM542 to RM548, the late additions:

- **A DOI's case and a CURIE's form still count in `content_signature`**, and so does a draft's pmid key (RM545).
- **Two reverse-path edges replay a dated withdrawal differently** from the online run (RM549).
- **A bound Catalog score is fetched live on every run that materializes it**; no cache lane holds it (RM551), and it
  cannot be bound from a file already on disk (RM552).

Found after the re-cut, open at the publish, each fixed in 0.12.1 (RM578's reverse half stays open as RM604):

- **A `resolution.csv` key spelled `RS…` places nothing**, and reverse drops the row (RM577).
- **A placement filed only under a study's lead rsID** reaches RM539's join but not the orphan check, the weights'
  `effect_unit` or reverse (RM578).
- **The phase-ambiguity check reads only an authored `ref`**, so on a CPIC draft it misses CYP2C9's `*1/*71` against
  `*10/*12` (RM596).

Found in 0.12.1, fixed in 0.12.2:

- **`enrich_gwas(client=...)` reads a private counter off the client it is handed**, so a stand-in client that ran
  on 0.12.0 raises `AttributeError` (S229, RM616).
- **A refused `gwas --strict` run writes the table and its licence row first** (RM614). Its warnings still say the
  rows were recorded (RM617, fixed in 0.12.3).

Carried from 0.11, each re-read against 0.12's code at the cut (2026-12-12) and still present:

- **Two threads and a FASTA replaced mid-run** (RM510, parked until a real run hits it).
- Placement readers that bypass `usable_loci` (RM388, parked); the enricher does not say what compile will refuse
  (RM390, parked).
