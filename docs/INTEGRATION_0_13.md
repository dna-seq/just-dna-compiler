# Integrating 0.13 — what changed against the 0.12 surfaces

**Published** to PyPI on 2026-12-23 as 0.13.0, all three packages, tag `v0.13.0` on 7c204034; 0.13.1, the first patch, published 2026-12-24 (tag `v0.13.1`), is in § 1. **Complete for the release** (the 0.13.0 cut); it was complete for the preview at the merge of the row's last item, RM646, into the `0.13` branch, and § 5 names what changed since. It was
reopened there on 2026-12-21, after the 0.12.0 re-cut (D22) shipped everything the branch had built, and grew as
each item merged (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). It is written in the shape of
[INTEGRATION_0_12.md](history/INTEGRATION_0_12.md), for the four consumers named there, **just-dna-registry**,
**just-dna-lite**, **just-dna-pipelines** (inside just-dna-lite) and **just-module-creator**, and for
**just-dna-curation**, which reported two of its items.

**What 0.13 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_13.md](history/ROADMAP_0_13.md), closed at the cut. Its whole row is built; each item's section below says what merged. 0.12's patches are already in it: the branch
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
  The 0.13.0 cut measured it again against published 0.12.3 and found the same seven
  (`RELEASE_RECORDS["0.13.0"]`).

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
in study order. This changes `artifact.digest` and leaves `content_signature` unchanged. The 0.13.0
release record declares it for `needs_recompile`; a recompile makes the change, so the derivation record holds no
entry for it. Differences in case
still leave the unit null. Upgrade format before reading a manifest with `study_effect_units_disagree`.
On the deprecated `ensembl_cache` path this code can appear twice in one compile (RM639).
The first count covers pre-flight findings and the second covers only new sites after placement.

### Built surfaces a consumer calls

Each item of the row, as it merged into the `0.13` branch.

- **RM646.** If you caught `TypeError` or `AttributeError` on a malformed JSON reply, catch the
  client's own error instead. The client chains `just_dna_enricher.net.UnexpectedJsonShape` (a
  `TypeError` subclass) as the cause or withholds the answer. The PMC ID converter omits unreadable
  records and withholds the batch on invalid JSON. This includes checks on individual values.
  A malformed GWAS paging link raises `GwasError`. An unreadable ClinVar-GKM index raises
  `ClinVarGkmError` or leaves the lag unknown with a warning. A corrupt Ensembl answer in the
  store is withheld on replay (LD raises `LdError`), including on repeat lookups in that run.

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
  CIViC already writes `direction` and `state` (`risk` or `protective`) and now writes
  `stat_significance=unknown` alongside them. It leaves `clin_sig` blank. For all four sources,
  these additions change `content_signature` for fresh drafts of the same records. Re-drafting
  leaves existing rows untouched. Once placeholders are filled, rows with a direction supplied
  by the drafter report `needs_upgrade=False`.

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

### 0.13.1, the first patch (2026-12-24)

Published as 0.13.1 on 2026-12-24, tag `v0.13.1` on `12949e7a`.

All three packages move to 0.13.1. Format moves only because its release record gained this release's entry; no
closed member is new and no public name is added, so no reader breaks. What a consumer may see:

- **RM664, compiler:** `compile_module` hashes the authored rows under the build and defaults it validated once the
  supplied authority keys are stripped. A registry-stamped module (one carrying `module.namespace` beside a
  non-default build or variant defaults) hashed them under GRCh38 or the format's defaults, so its
  `content_signature` differed from the unstamped spec's. Recompile such a module to recover the unstamped
  signature; its parquet bytes do not move.
- **RM602, a corrected derivation of `resolution.csv`:** where a study names a variant by rsID and the variant is
  authored by coordinate, a repeated `enrich --offline` keeps the placement filed under the study's rsID, and keeps
  the `not_found` row an `overrides.csv` correction applies to. 0.13.0 dropped both on the next run. If a run
  already dropped one, restore the row from an earlier copy, then re-enrich.
- **RM651, enricher clients (0.13.0's known issue):** one malformed subject in a gnomAD or E-utilities reply is
  withheld alone; the call raises the client's own error only when nothing in it was readable. The frequency pass
  names unanswered alleles apart from absent ones, and the gene pass names unanswered requests apart from confirmed
  absences (`GeneMetricsUnavailable` under `strict`). The literature pass warns in both modes and refuses a partial
  PubMed reply under `strict`. A non-text seqrepo interval in the answer store warns and leaves the VRS id unset,
  where it raised a bare `TypeError`.
- **RM632, RM635, RM636, RM649, RM655, compiler warning text (codes unchanged):** `positional_rows_unjoinable` still
  says "have no chrom+start" and now counts each cause apart; `haplotype_site_without_ref` leaves refused rows out
  and says "no fill ran" once per module, or "resolution.csv was read and holds no rows" for a header-only table;
  `diplotype_phase_ambiguous` adds "where the sites share one phase set"; `source_row_unused` and
  `source_terms_unrecorded` name the roster read (`licensing.csv` or the deprecated `sources.csv`) and up to three
  names. A consumer grepping a fragment should check it against COMPILER.md's catalogue.
- **RM657 and RM662 (S256), verification `detail`:** an unchecked release reads `source/layer release` (`clinvar/resolution
  clinvar_2026-06-27`); the online `rsid_currency` record and `variant_impact` now name their rows. `detail` is
  outside every signature. Re-enrich, then recompile, to carry the new text into `manifest.verification.checks`.
- **RM603, `draft --allele`:** a filtered CYP2C19 draft keeps `*38`, CPIC's allele stating every site, and keeps `*1`
  only on request; CYP2C9's reference stays `*1`. A kept name that cannot be written as an allele name warns once.
- **RM661, `draft-model-terms`:** the `identity` outcome's `conclusion` is left empty instead of `<<REPLACE>>`, so a
  complete draft validates without that edit.
- **RM659 (S255), `enrich_expression`:** the plan counts the window inclusively (`end - start + 1`), so each estimate rises by
  three SNVs; S255's HFE window plans 63, as the Atlas answers.
- **RM419, RM654, RM645:** the Ensembl resolver and LD client share one pacing gate per host at their default interval;
  `hint gene` and `hint trait` name an unavailable HGNC or OLS4 in one line on stderr and exit 1. RM645 changes tests only.
- **The 0.13.0 derivation record:** `DERIVATION_RECORDS["0.13.0"]` now names RM601's `resolution.csv` correction, so
  `needs_rederive("0.12.3", "0.13.1", "resolution.csv")` answers `True`; the 0.13.0 wheel answers from its empty
  record.

`RELEASE_RECORDS["0.13.1"]` declares one moved axis, `warnings`, in two reference modules: cyp2c9_warfarin_grch37
(RM636's new finding) and hfe_compound_het (RM649's rewording). The warnings axis is outside the recompile drivers,
so `needs_recompile(stamp, "0.13.1")` reports `warnings` moved with `output_differs` `False`. RM664 is invisible to
the sweep, which passes no authority keys: recompile a module compiled with them (`--strip-identity` or
`authority_keys=`) to recover its unstamped signature.
`DERIVATION_RECORDS["0.13.1"]` declares one corrected derivation, `resolution.csv` (RM602), so
`needs_rederive("0.13.0", "0.13.1", "resolution.csv")` is `True` and every other table answers `False`.

---

## 2. What to change

### Upgrade order

1. **Format first, in every reader of a 0.13 manifest or verification record** (§ 1, old-reader breaks): raise
   `just-dna-format>=0.13.0` first. A 0.12 format refuses every `VerificationRecord` a 0.13 enricher writes (its
   `drafted_copies` field, RM560) and every manifest whose summary carries one of the four new warning codes.
   An enricher or compiler still at 0.12.x keeps importing under a 0.13 format (and a 0.12.x enricher under a 0.13
   compiler): the six private names 0.12.x imports across the tiers, renamed public by RM544, stay as aliases until
   the next major, and `schema/tests/test_last_release_cross_tier_imports.py` checks every cross-tier name the newest
   release imports (0.13 review round 1, C1).
2. **Then the compiler and the enricher**, all on `>=0.13.0`.
3. **`uv lock`**, regenerated, committed with the floors.
4. **Ask both release questions for what you hold**: `needs_recompile(stamp, "0.13.0")` and
   `needs_rederive(from, "0.13.0", table)`. § 1's corrected derivations say what each moves: `content_signature` on
   modules with a DOI or CURIE cell spelled off its key form (RM545 part 1), `artifact.digest` on every module
   carrying studies (RM604), and the units and haplotype ALTs a recompile or a re-derive now fills (RM605, RM601).
   RM601's re-derive is recorded from 0.13.1: on the 0.13.0 wheel `needs_rederive` does not name it, so re-derive a
   module with coordinate-only haplotype sites on your own judgement.
5. **If you run a strict type checker over code calling these packages**, expect new findings: all three now ship
   `py.typed` (RM544), so their hints are read where they were skipped.

### Changes, by surface

1. **If you match a warning or finding by its words:** match its code. RM634's not-open-access finding is the newest
   to carry one (`citation_not_open_access`), on the Python result only.
2. **If you catch `TypeError` or `AttributeError` from a network client:** catch the client's own error (RM646).
3. **If you build `HintReport` positionally:** construct it by keyword; `requirements` is required (RM544).
4. **If you inject a client:** `enrich_gwas(client=...)` takes a `GwasClient`-shaped object (RM616), and
   `enrich_expression` a client that may offer `iter_interval` (optional).
5. **If you read `pathogenic`/`benign` as ClinVar's:** read `clinvar` for ClinVar membership; the flags mirror the
   row's `clin_sig` from whichever source made the call (RM640, RM641).
6. **If you read result dataclasses whole** (`dataclasses.asdict`): `GwasResult`, `ExpressionResult`,
   `EnrichmentResult`, `SupplementDraftResult` and `LaneStatus` each gain defaulted keys (§ 1, built surfaces).
7. **If you branch on `VariantImpactResult.unanswered` reasons:** handle `unplaced` (RM630).

---

## 3. Per-consumer check / change lists

Written from this repository's own record of each consumer (the correspondence seat's notes, the consumers'
suggestions in [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md)); no consumer checkout was re-read
for this file. 0.13 is the release D24 holds until just-dna-registry, just-module-creator and just-dna-lite have each
integrated 0.12.0.

### just-dna-registry (spec storage, catalog, serving)

The consumer RM613 (S227) and RM624 (S237) were built for.

**Change**

1. **Raise the format floor on every server first** (§ 2, upgrade order): it reads the verification records a 0.13
   enricher writes.
2. **Tell its own verification records from an upload's** with `EnrichmentResult.own_verification_records`: an equal
   whole record is the host's own, every other one came with the upload (RM613).

**Check**

3. Fill the placeholders in a fresh ClinVar, MITOMAP, PubMind or CIViC row with a drafted direction.
   Check that `needs_upgrade` is false (RM624, RM640). Re-drafting in place preserves existing rows
   and their upgrade status.
4. `content_signature` moves on modules with a DOI or CURIE cell spelled off its key form (RM545 part 1): a module it
   serves may read as changed on recompile with no authored edit.
5. Its `just_dna_compiler.compiler._TABLE_KINDS` import still works; `TABLE_KINDS` is the public name (RM544).

### just-dna-lite (reference consumer, the annotating engine)

**Change**

1. **Raise the floors together**, format first (§ 2).

**Check**

2. Ask both release questions for the modules it serves (§ 2, upgrade order).
3. `studies.parquet` gains `variant_loci` (RM604); a reader projecting the old columns is unaffected.
4. `weights.parquet`'s `effect_unit` may move from null to a stated unit (RM605).

### just-dna-pipelines (inside just-dna-lite)

**Check**

1. Its wrapped enricher CLI gains `alphagenome expression --plan` (RM610); `--dry-run` alone still queries.
2. A failed network reply of the wrong shape now surfaces as the client's own error in its logs, never a bare
   `TypeError` (RM646).

### just-module-creator (the MCP authoring plugin)

The consumer RM593 (S221), RM610 (S224), RM611 (S225), RM612 (S226), RM615 (S228), RM616 (S229), RM630 (S242) and
RM634 (S246) were built for.

**Change**

1. **Match `citation_not_open_access` on the finding's code** in place of `quotes.NOT_OPEN_ACCESS`, on the Python
   result of `lookup_citation`; JSON keeps the text only (RM634).
2. **Its stand-in GWAS client provides the `GwasClient` protocol** (`release`, `association_pages`, `follow`,
   `study_ancestries_url`, `size_refusals`, `close`; RM616).
3. **Plan an expression run with `plan_only=True`** instead of an empty client (RM610).
4. **Read supplement groups' kinds from `group_kinds`** and the append's report from `report` (RM611, RM615).
5. **Call `verify_lanes`** where it inferred where `cache verify` reads (RM612).

**Check**

6. `check_variant_impact` files an rsID-only row nothing places under `unplaced` (RM630).
7. A haplotype site with a null `ref` is named in `haplotype_site_without_ref` (RM593).
8. Drafting reports a batch's own repeated key as `repeated_in_batch` (RM562), and a fresh PubMind draft carries the
   `pathogenic`/`benign` flag of its call (RM640).

### just-dna-curation

The consumer RM601 (S222) and RM605 (S223) were built for. It runs the enricher over its own modules.

**Check**

1. A precise `<DEL:n>` record is named by `symbolic_deletion_spellable` with its spelled form (RM601).
2. A site whose studies disagree on `effect_unit` warns `study_effect_units_disagree` (RM605).

---

## 4. Known issues

Each line names the `RMn` that carries it. Filed while 0.13 was built, open at the preview:

- **After reverse, a manual coordinate-only placement cannot be told from RM601's copied haplotype ALTs**, so the
  membership union withholds on both (RM637).
- **A live CPIC recommendation carries the whole per-gene activity-score map** where the snapshot route carries the
  gene's score as text (RM642).
- **`placement.locus_key` reads a missing `ref` or `alts` as the text `None`** (RM643).
- **`dbsnp_history` declares no rsID compare in `KEY_COMPARES`** (RM647 parts 2 and 3, planned for 0.14). Part 1, its
  reader taking a bare number such as `12345` for rs345, is fixed in 0.13: it landed on `main` as a patch and the
  branch holds `main`.
- **`RsidStatus.live_asked` reads `True` for an rsID the answer store replayed** (RM633, planned for 0.14).
- **One malformed reply for one variant can make the frequency pass report gnomAD as unreachable**, losing the other
  variants' answers in that call; an E-utilities summary batch behaves the same, and a corrupt stored seqrepo interval
  raises a bare `TypeError`. A rerun asks again. No such reply has been seen from either service (RM651, review round
  2's R2-A and R2-B; **fixed in 0.13.1**, § 1).

## 5. What changed since the preview

The preview went out at d537508f on the `0.13` branch (2026-12-23). The release adds, item by item:

- **RM646, finished (review round 1, K1 with C2 and C3).** Every network client now reads each value inside a JSON reply,
  not only the containers: a number where text belongs, a null list member or a boolean read as a number raises the
  client's own error, or withholds that one subject where the client withholds. A malformed GWAS paging link raises
  `GwasError` instead of ending a download early. The ClinVar-GKM index and manifest refuse a non-object instead of
  reading it as unstated. A corrupt answer-store entry raises the Ensembl client's own error and is remembered as
  rejected for the rest of that run only, so a repaired entry is read by the next run. A host that catches each
  client's error type needs no change; one that relied on a stringified value now sees the refusal.
- **RM624, CIViC too (review round 1, C4).** CIViC drafts now write `stat_significance=unknown` beside `direction` and
  `state`, so a filled CIViC draft is not born `needs_upgrade`. Fresh CIViC drafts move `content_signature`;
  existing rows are untouched.
- **No `assert` in shipped code (review round 1, C5).** The twelve left became explicit raises with the same
  condition, so `python -O` no longer removes a check.
- **From `main`:** RM647 part 1 (above, § 4) and S249's reworded `conclusion_lay` and `conclusion_concise`
  descriptions (no value, check or key changes).
- **Review round 2** found no blocker; its three classes go to the first patch (RM651, § 4).
