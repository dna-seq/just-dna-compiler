# Integrating 0.13 — what changed against the 0.12 surfaces

**Draft.** Reopened on the `0.13` branch on 2026-12-21, after the 0.12.0 re-cut (D22) shipped everything the branch
had built. It grows as each item of 0.13's row merges, and it is complete when the last one does, before the first
review round (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). It is written in the shape of
[INTEGRATION_0_12.md](INTEGRATION_0_12.md), for the same four consumers: **just-dna-registry**, **just-dna-lite**,
**just-dna-pipelines** (inside just-dna-lite) and **just-module-creator**.

**What 0.13 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_13.md](ROADMAP_0_13.md). Its row is being built; each item's section below says what merged. 0.12's patches are already in it: the branch
holds `main`.

**It runs the consumers' preview** (D25, decided by the pm on 2026-12-21). A fix minor normally skips the preview, but
this one changes surfaces that two consumers call. Once this note is complete, the correspondence seat sends it at a
named commit of this branch. What the consumers report goes to the pm's triage until the cut. At the cut this note
gains a section, "What changed since the preview".

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.12.0 by `schema/tests/test_old_reader_breaks.py`, so it lists
every new closed member of `just-dna-format`. The field row also identifies a strict reader break.

| Closed vocabulary or model | New member or field |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM593) | `haplotype_site_without_ref` |
| Compiler `RowOutcome.status` (RM562) | `repeated_in_batch` for a valid partial repeating a key first accepted in this batch. Consumers branching on `already_present` should count file matches and batch repeats separately. |
| `VerificationRecord` (RM560, `extra="forbid"`) | Optional `drafted_copies` appears even when null. A 0.12 reader refuses every verification record a 0.13 enricher writes, on drafted and undrafted modules alike. Upgrade format first. |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM634) | `citation_not_open_access` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM601) | `symbolic_deletion_spellable` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM605) | `study_effect_units_disagree` |

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| Reasons in `VariantImpactResult.unanswered` (RM630) | `unplaced` | 0.12.3 used `absent_from_snapshot` even when the check had no allele to look up. Handle `unplaced` separately and read the warning for the cause. The verification record carries no per-variant reasons. |
| `PRS_SUPPLEMENT_GROUP_KINDS` | `drafted`, `stub`, `refused`, `dropped`, `note` | Only the group names were available on the result. |

### Corrected derivations

A re-derive or a re-run writes another value where 0.12 wrote one we no longer stand behind (Principle 3).

**RM562.** A fresh CIViC draft from the same records can differ from a pre-0.13 draft. Each
variant and each rsID–PMID pair now carries all its evidence in `conclusion` and all distinct
DOID CURIEs in `trait_efo_id`. The variant's `phenotype` keeps all distinct diseases. Even a
single-item study now names its rating, variant id and release. Existing modules stay untouched.
To recover missing evidence, draft into empty tables and review the differences against the
authored rows. Re-drafting in place leaves matched rows as they are.

- **RM545 part 1.** Recomputing `content_signature` changes the result for a module with an authored
  DOI or ontology CURIE cell that differs from its key form. The hash uses the bare lower-case DOI
  and sorts CURIE tokens as `PREFIX:accession`, with upper-case prefixes, joining them with commas.
  Authored cells and gene case stay intact. The comparison against the previous spelling rules moved
  seven of 24 reference modules on 2026-12-22 — `grch37_build`, `hirisplex`, `hla_alleles`,
  `htt_repeat_expansion`, `longevity_studies`, `metaprs_cad` and `model_organisms`.
  The release cut will measure the set again.

**RM601, coordinate-only haplotypes.** Run `enrich --rederive` on modules with coordinate-only
haplotype sites, supplying the reference sequence for indels, then recompile. Where the site
has a `ref` and the authored branch answers, `resolution.csv` gains the sorted non-reference
alleles, their available IDs and a `left_aligned` verdict when decidable. In `haplotypes.parquet`
`vrs_id` can move from null to the IDs parallel to `alts`. The resolution signature and artifact
digest can change. The authored rows and `content_signature` stay the same.
The membership check skips these copied alleles. Reverse replaces the source with `reversed`,
so a site-only row without an rsID or authority also withholds after reverse, even if a person
originally supplied its ALTs.

**RM605, study effect units.** Recompile modules whose supporting studies state units that differ
only in whitespace. In `weights.parquet`, `effect_unit` moves from null to the first stated spelling
in study order. This changes `artifact.digest` and leaves `content_signature` unchanged. The cut
will declare this correction in the derivation record for `needs_upgrade`. Differences in case
still leave the unit null. Upgrade format before reading a manifest with `study_effect_units_disagree`.
On the deprecated `ensembl_cache` path this code can appear twice in one compile (RM639).
The first count covers pre-flight findings and the second covers only new sites after placement.

### Built surfaces a consumer calls

Each item of the row, as it merged into the `0.13` branch.

- **RM646.** If you caught `TypeError` or `AttributeError` on a malformed JSON reply, catch the
  client's own error instead. The client chains `just_dna_enricher.net.UnexpectedJsonShape` (a
  `TypeError` subclass) as the cause or withholds the answer. The PMC ID converter omits unreadable
  records and withholds the batch on invalid JSON.

<!-- no-integration: RM638: a test-only change (the strand test's stub narrowing); nothing a consumer calls moved -->

- **RM544, slice 3.** Strict mypy covers all three packages. The following enricher hints describe
  the arguments the workspace passes and the records it reads.
  The compiler now exposes `placed_withdrawals`, `retracted_but_placed`, `restamp_for_build` and
  `TABLE_KINDS`, the format package exposes `bin_groups` and `release_from_object`, and
  `just_dna_compiler.compiler` keeps `_TABLE_KINDS` as an alias for the same roster.
  Hosts implementing `RsidResolver` or `RestWitness` or constructing `RsidAnswer` will see
  `list[ResolvedLocus]` for the loci in their type checker.
  `ResolvedLocus` is the locus in `lookup_history`'s rejection callback, `select_par_representative`,
  `authored_event`, `locus_key`, `PlacementCheck.keeps`, `PlacementCheck.row_columns`, `compare_placements`,
  `live_witness_subjects`, `coordinate_verdict`, `coordinate_disagreement`, `disagreement_message`,
  `check_rsid_coordinates`, `normalize_locus` and `ResolutionJournal.record`.
  `lookup_loci_with_candidates` spells out the position key. `probe_table` takes SQL parameter tuples.
  `multi_allelic_rsids`, `is_indel_record`
  and `sole_expressible_genotype` take `SnapshotRow`. `variant_rsids` reads text cells,
  `civic_draft.identity_refused_by_model` and `fold_authority_records` read mappings with column names,
  `overlaid_input_rows` takes model rows, `compare_bands` takes a bin group key and `to_long` takes a
  Polars frame. `anchor_indel` takes a base reader. `check_variant_impact` takes an `ImpactClient`,
  `enrich_expression` an `ExpressionClient`, and `check_publish_orphans_no_sidecar` and `plan_prune`
  a Hub API client. `classify_rsid`, `classify_pgs_accession`, `compare_pgs_metadata`,
  `crossref_bibliographic`, `bibliographic`, `node_tier`, `LitvarNode.parse`, `parse_release`,
  `score_ancestries`, `score_cohort_names` and `parse_locus` read JSON objects.
  `parse_genomic_variant` and `parse_allele` read `PharmVarChange` and `PharmVarRecord`.
  `as_report_rows` takes a variant, citation or old-assembly hint and returns a list of `AdvisoryRow`.
  Other public record types are `CitationIdentity`, `ClinicalCall`, `CpicLocation`, `CpicRecord`,
  `PopulationCounts`, `FrequencyAnswer`, `OverlapFeature`, `OverlapCandidate`, `EuropePmcRecord`, `PopulationHint`,
  `OpenTargetsSummary` and `PubMindCall`. The other client and callback contracts are
  `SequenceReference` (returning `SequenceMetadata`), `DraftBaseline`, `CacheResolver`, `CacheDirectory`, `HubProvisioner`,
  `HubComparison` and `HostProvisioner`. The corresponding constructor hints are explicit on
  `CacheLane`, `HistoryAnswers`, `RsidRecovery`, `LdAnswer`, `VariantHint`, `MitomapDraftResult`,
  `MissBuildResult`, `RemoteAnswer`, `NormalizedLocus`, `BandFinding`, `RepeatBandResult`,
  `ResolutionJournal`, `VrsMinter` and `SequenceProxy`. `CpicRecommendation.activity_score` also describes
  the per-gene map returned by the live client.

- **RM544, slice 2.** The format package passes the same strict check. `field_vocabularies` returns
  the typed dict `Vocabulary` per field and raises `TypeError` on a `vocabulary` marker in any other
  shape; `authoring_reference()` returns `AuthoringReference`, keys unchanged. `key_fields_of(model)`
  reads a model's `_KEY_FIELDS`. `reject_compiler_filled` takes the model's `model_fields`.
  `normalize_utc_timestamp` raises `TypeError` on a non-text value, where it raised `AttributeError`.

- **RM544, slice 1.** All three packages now ship `py.typed`. A consumer's type checker reads
  their hints instead of treating the packages as untyped. A strict check that passed against
  0.12 may now flag calls that pass values outside the declared parameter types.
  `authoring_requirements` returns the typed dict `AuthoringRequirements`, with unchanged keys.
  `HintReport.requirements` is required and follows `csv_out`; construct a `HintReport` by keyword.

- **RM562** adds `DraftReport.repeated_in_batch` and `RowOutcome.covered`. ClinVar and PubMind
  results total `repeated_in_batch` separately. `CivicDraftResult` adds two defaulted counts,
  `folded_variants` and `folded_studies`, for additional evidence items sharing each table's keys.

- **RM560** adds the local `draft_rows.csv` (`DraftRow`) to drafting. It stays outside the artifact
  and does not travel on publish or reverse. When row provenance applies, `drafted_copies` counts
  claim rows excluded from the independent comparison, CPIC only for the combined PGx check.
  ClinVar still supplies calls for all compared loci to concordance. A null count leaves the
  verification signature unchanged and serializes as `"drafted_copies": null`.

- **RM561, repair 3** adds `built_at` and `builder_version` to `just_dna_enricher.caches.LaneStatus`.
  Both are trailing `str | None` fields with a default of `None`. Existing constructors still work.
  Consumers that serialise the whole dataclass gain two keys. For a present lane, `lane_status()`
  returns each value as written in `release.json`, or `None` for an unstated value. Both are `None`
  if the file is missing, `release_unreadable` is true or the lane is in any other state.

- **RM606's minor half: `GwasResult.unanswered: list[str]`** (a new field with a default on a dataclass, so code
  that builds or reads a `GwasResult` keeps working). It lists the rsIDs whose GWAS Catalog pages still timed out after
  retries: no row from their partial pages, and never in `missing`, which stays the Catalog's empty answer. 0.12.1
  already warned with these rsIDs and counted them in the CLI; 0.13 puts them on the result, as
  `FrequencyResult.unanswered` does for frequencies. It also appears in `dataclasses.asdict(result)`, so a consumer that
  serialises the result whole gains one key.

- **RM604 adds `studies.parquet.variant_loci`.** This optional list has the same struct as
  `proxy_loci`. It lets reverse restore a study lead's placements from the artifact when no variant
  table carries the key. Readers projecting the old columns can keep doing so. Reverse accepts
  older parquets, but recovering a placement the old compiler dropped requires recompiling from
  the spec with its original `resolution.csv`.

  The compiler writes the column on every `studies.parquet`, so **`artifact.digest` moves on every
  module carrying studies**, even when the column is all null. In `reference_examples/apoe_klvs_meta`
  every study key already appears in weights or haplotypes. Compiling that module before and after
  RM604 with Polars 2.2.0 grew `studies.parquet` from 17,184 to 23,447 bytes. The existing cells
  compared equal, all other parquets were byte-identical, and `content_signature` stayed the same.

- **RM593** adds `haplotype_site_without_ref` to `warnings_summary`. Upgrade `just-dna-format` before
  reading a manifest that carries it. After positional fill, `validate` and `compile` warn once per
  gene and reason when an omitted site has no reference base in the artifact. The line gives the
  site total and the count of haplotypes omitting each example. Strict mode still compiles.
  `PositionalFill.ref_gaps` records the reason by input row. The joinability phrase stays unchanged.

- **RM601** adds the actionable enricher warning `symbolic_deletion_spellable`. Its examples
  spell precise deletions at their authored anchors. A consumer checking codes against the
  closed set needs the 0.13 format vocabulary. A symbolic allele still has no VRS ID.

- **RM610 (S224)** adds `plan_only=False` to `enrich_expression`. A consumer that matched the no-candidates
  warning in a dry run can drop its empty client and call `enrich_expression(..., plan_only=True)` with an
  available Atlas client. Check `result.planned` to see whether the plan reached the query, even offline.
  A successful plan stops before connecting or writing, with `skipped=False` and `candidates=0`. A refusal
  still skips or raises. `ExpressionResult` gains three defaulted fields, also keys in
  `dataclasses.asdict(result)` — `planned` (default false), `estimated_snvs` and `estimated_seconds` (both
  `None` until a plan or query resolves the interval). The CLI equivalent is `alphagenome expression --plan`.
  `--dry-run` alone still queries.

- **RM616's minor half (S229).** `enrich_gwas(client=...)` now accepts `just_dna_enricher.gwas.GwasClient`.
  A stand-in such as just-module-creator's must provide `release`, `association_pages`, `follow`,
  `study_ancestries_url`, `size_refusals` and `close`. To count retries and incomplete answers too,
  expose a cumulative count of association-page attempts like `GwasCatalogClient.page_requests`.
  Without that optional counter the pass still counts returned pages and size refusals. Both paths
  add uncached study follows to `GwasResult.requests_made`.
  With the answer store enabled, `enrich_ld_pairs` uses the public `LdClient.endpoint` and
  `LdClient.release()` to share the release observed by `pairwise`. The labels on stored and
  live answers are unchanged.
  `AtlasClient.iter_interval` takes the same arguments as `score_interval` and yields one tuple
  of scores per page. `score_interval` still returns all scores in order. An injected expression
  client can offer `iter_interval` so `enrich_expression` stops fetching as soon as a page takes
  the table over the row cap. Clients with only `score_interval` need no change.

- **RM613 (S227)** adds `EnrichmentResult.own_verification_records: list[VerificationRecord]`.
  It also appears in `dataclasses.asdict(result)`. A host such as just-dna-registry compares each whole
  record in the written `verification.json` with this list. An equal record is the host's own. Every
  other record came from the upload, including an earlier answer where the list shows the host's skip.
  The field defaults to an empty list. Direct callers of `record_verification` can supply an empty list
  as `own_records=` and still receive the merged document as the return value. The merge and the
  published format are unchanged.

- **RM611 (S225)** adds `SupplementDraftResult.report: DraftReport | None` for `model_terms.csv`.
  It defaults to `None` and stays so when no term reaches the append. Alongside the terms added,
  `lines()` and the CLI print `already_present: N`, `differs: N` and `invalid: N` for nonzero counts.
  The `differs` line includes bounded examples of matched rows with the cells and both values.
  The supplement drafter compares filled cells by canonical key and leaves existing rows unchanged.

- **RM615 (S228)** adds `SupplementDraftResult.group_kinds: dict[str, str]`, empty by default.
  Look up each name from `groups` here for its kind in `PRS_SUPPLEMENT_GROUP_KINDS`.
  Count `drafted` and `stub` together for terms offered to the append. A `note` repeats a drafted
  term. Both new result fields also appear in `dataclasses.asdict`.

- **RM612's minor half (S226)**. Hosts can call `just_dna_enricher.caches.verify_lanes(names, repair=False)`
  directly. This is the call behind `cache verify`, including its nearest `.env` lookup. Each
  `LaneVerification` gives the registered `lane`, the directory `looked_in` and the tuple of file verdicts
  in `files`. An absent lane keeps its path and has an empty tuple. A failed lookup that yielded no path
  gives `None` and a `cannot_say` row. Unknown names raise `ValueError` before any repair.

- **RM624 (S237).** ClinVar, MITOMAP and PubMind now write `direction` (`risk` or `neutral`) and
  `stat_significance=unknown` alongside a definite call's `state`. A stubbed `state` carries neither.
  A fresh draft with folded calls has a different `content_signature` from a pre-0.13 draft of the
  same records. Re-drafting leaves existing rows untouched. Once placeholders are filled, definite
  calls from all three sources report `needs_upgrade=False`.

- **RM640 and RM641.** If you display `pathogenic=True` as “ClinVar says so”, change that label.
  Both `pathogenic` and `benign` mirror the row's `clin_sig` from whichever source made the call.
  Read `clinvar` for membership in ClinVar. Membership alone does not identify who made the call.
  MITOMAP already writes these flags for alleles missing from the ClinVar snapshot. From 0.13,
  fresh PubMind drafts also set the matching flag on definite calls and leave `clinvar` blank.
  That authored flag changes `content_signature` compared with a 0.12 draft of the same rows.
  Recompiling existing rows leaves their flags as authored.

- **RM634 (S246).** In just-module-creator, replace the `quotes.NOT_OPEN_ACCESS` text comparison with
  `isinstance(finding.message, CodedWarning) and finding.message.code == "citation_not_open_access"`.
  Import `CodedWarning` from `just_dna_format.findings`. Upgrade format first because older readers
  reject the new code. Match it on the Python result of `lookup_citation` before JSON serialization,
  which keeps the text and drops the code.

### Planned surfaces a consumer calls

These come from the row's own sizing and are plans, not built behaviour. Each entry is replaced by its built
section when its item merges.

