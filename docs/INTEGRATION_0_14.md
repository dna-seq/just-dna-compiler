# Integrating 0.14 — what changed against the 0.13 surfaces

**Draft.** Opened with the `0.14` branch (2026-12-23), which was cut from `0.13` before 0.13's own cut and takes 0.13
in as it moves (DECISIONS D28). It grows as each item merges, and is complete when the last planned item merges,
before the first review round (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). It is written in the shape of
[INTEGRATION_0_13.md](INTEGRATION_0_13.md), for the consumers named there.

**What 0.14 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_14.md](ROADMAP_0_14.md), with the build plan in
[PROPOSAL_0_14.md](proposals/PROPOSAL_0_14.md) § 10. Everything 0.13 changed is in
[INTEGRATION_0_13.md](INTEGRATION_0_13.md) and is not repeated here.

## 1. The surface delta

### Old-reader breaks

Every new closed member of `just-dna-format` against 0.13.0. Until 0.13.0 is tagged no test can measure this
table, so each item that adds a member adds its row here as it merges; `schema/tests/test_old_reader_breaks.py`
moves to this note and to the `v0.13.0` tag once 0.13 is cut.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM28) | `meta_count_unreachable` |
| `VALID_PHASES` (field binding `phase`, RM28) | `trans` |

| Optional field | What an older reader does |
| --- | --- |
| `Compilation.diplotype_pairs` (RM594) | A strict reader forbidding extra fields rejects it. The 0.13 format's `Compilation` ignores it and loses the counts on rewrite. Upgrade before relying on coverage. |
| `VerificationRecord.missing_ref_count` (RM592) | The 0.13 record forbids extra fields and rejects the new key in verification documents and manifests. Upgrade format before enriching. |

Upgrade format before reading new specs or warnings. Older `MetaRow` readers forbid
unknown fields and refuse `rule_set`, `rule_rank`, `otherwise`, `min_count`, `phase` and
`call_floor`. For RM653 part 2, read `call_floor` in `meta.parquet` only if the column
exists. The compiler omits it when every row leaves it blank. A multinomial consumer
names no class below the stated probability. A reader older than 0.14 ignores a stated floor
and may name an outcome below it: upgrade before serving a model that states one.

A `rule_set` row satisfies `MetaRow.REQUIRED_ANY_OF` through its set membership and
escapes the “states no finding” refusal. It still needs a rank and phenotype.
Join `meta_selectors.row` to zero-based `meta.parquet` order instead of `meta.csv` order because rules are excluded.

**RM587 and RM28.** Include optional `meta_rules.parquet` in storage and integrity checks.
Existing combination readers see no rule rows in either ordinary file. just-dna-lite renders
combinations and must read the new file separately. Every consumer evaluating rules calls
`just_dna_format.meta.evaluate_rule` on member evidence, or `in_trans` on parsed allele calls
for phase, then `evaluate_rules` once per set. Keep conflicting outcomes and withhold unknown
answers. The [schema reference](SCHEMAS.md#ordered-and-counted-rules-014) gives the inputs.

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `ebi_rest` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `just_prs_mirror` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM552) | `pgs_file` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `local_cache` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `stored_table` | new set |
| `CACHE_LANES`, `lane_status` (RM551) | `pgs` | No local score lane. An empty lane counts as unavailable in `cache prepare` because only a binding can populate it. |
| `download.VERIFY_CAUSES` | `another_release` | new set |
| `download.VERIFY_CAUSES` | `hub_unavailable` | new set |
| `download.VERIFY_CAUSES` | `local_unreadable` | new set |
| `download.VERIFY_CAUSES` | `no_pull_record` | new set |
| `download.VERIFY_CAUSES` | `release_rewritten` | new set |
| `download.VERIFY_CAUSES` | `unattested` | new set |

### New public names and fields

| Name | Package | What it answers |
| --- | --- | --- |
| `Compilation.diplotype_pairs`, `manifest.DiplotypeCounts` (RM594) | format | Per normalized gene, `total` distinct pairs and the subset `placeable` from the artifact alone. A caller reading REF from a VCF can place more. Absent without `diplotypes.csv`. |
| `VerificationRecord.missing_ref_count` (RM592) | format | Located rows stating no reference base. All missing gives the count beside `nothing_to_check`. Older records and unrequested checks give `None`. |
| `verification.ran(..., missing_ref_count=...)`, `verification.skipped(..., missing_ref_count=...)` (RM592) | enricher | Pass the count from `RefCheck` only for `reference_allele`. |
| `enrich.outcome.SpellableDeletion` (RM656) | enricher | A frozen record of `chrom`, `start`, symbolic `token`, spelled `ref` and `alt` at the stated anchor. |
| `EnrichmentResult.spellable_deletions` | enricher | Every distinct spelling behind this run's `symbolic_deletion_spellable` warning, including those beyond the log limit. |
| `EnrichmentResult.spellable_deletions_not_checked` | enricher | `unsupported` for a build without a reader, or `no_reference` when at least one candidate's window could not be read, the list then partial. `None` when every candidate was read. |
| `RsidStatus.replayed` (RM633) | enricher | For this rsID, `True` means the answer store supplied the record and `False` means `esummary.fcgi` did. It is `None` if no batch completed or the client cannot say. Every completed batch still gives `live_asked=True`. |
| `EutilsClient.esummary_answers(db, ids)` (RM633) | enricher | Returns each record with its source. The original `esummary(db, ids)` still returns the records dictionary. |
| `SummaryAnswers` (RM633) | enricher | Frozen dataclass with two mappings keyed by UID. `SummaryAnswers.records` holds the summaries and `SummaryAnswers.replayed` holds the store, request or unknown result for each. |
| `CacheLane.licence_sources` (RM583) | enricher | A host such as just-dna-registry can serve the licence beside the declared-use gate (`terms`). Look up every key in `licensing.TERMS_BY_SOURCE` and retain notices even when `license` is `None`. For Ensembl groups also consult `snapshot_group_terms`. |
| `CacheLane.no_licence_sources_reason` (RM583) | enricher | When the tuple is empty, show this reason and leave permission unknown. Code constructing a lane must supply a nonblank reason exactly when it supplies no keys. |
| `download.published_release(lane)` (RM628) | enricher | The Hub's label, or `None` if unstated. A failed query raises `OSError`. |
| `download.VERIFY_CAUSES` | enricher | The closed set of causes listed above. |
| `CacheFileVerification.cause` | enricher | Why `verify_lane` answered `cannot_say`, otherwise `None`. |
| `CacheFileVerification.published` | enricher | The pinned Hub label for `another_release` and `release_rewritten`, otherwise `None`. |
| `draft_model_terms(packed=…)`, `draft-model-terms --packed FIELD`, `SupplementDraftResult.packed_cells` | enricher | RM626. Name each numeric field that may contain an estimate with its interval. The count covers checked intervals only. Plain numbers still read as usual. |
| `draft_model_terms(class_column=…, reference_class=…)`, `draft-model-terms --class-column CLASS=HEADER --reference-class CLASS` | enricher | RM620. Bind each non-reference class to a wide coefficient column and name the reference outcome. |
| `draft_model_terms(class_sign=…, intercept_row=…)`, `draft-model-terms --class-sign`, `--intercept-row VALUE` | enricher | RM620. State the direction of every equation and optionally identify the intercept row. |
| `SupplementDraftResult.class_counts` | enricher | RM620. Term counts by append status for each non-reference class. Empty for identity scores. |
| `enrich(pgs_file=…)`, `prepare_catalog_terms(pgs_file=…)`, `--pgs-file` (RM552) | enricher | Supply one harmonized gzip or a directory of them to `enrich` or `enrich-and-compile`, including offline. |
| `CACHE_LANES` entry `pgs` (RM551) | enricher | Local scores by accession and build, populated on demand. `locations.PGS_SUBDIR`, `PGS_CACHE_VAR`, `default_pgs_cache_dir` and `resolve_pgs_reference` locate the lane. |
| `enrich(max_score_terms=…)`, `prepare_catalog_terms(max_score_terms=…)`, `--max-score-terms` (RM574) | enricher | Set an optional per-score materialization limit on either command. |
| `ScoreReport.source`, `catalog_terms.SCORE_SOURCES` (RM551, RM552) | enricher | The closed set above distinguishes a module's stored table from a shared lane hit. No answer gives `None`. |
| `ScoreReport.source_release` (RM551) | enricher | The mirror's snapshot date, or EBI's release date for that one score, including on a cache hit where known; otherwise `None`. **The two dates do not compare across sources**: read it beside `source`. |
| `ScoreReport` (RM551) | enricher | Now a pydantic dataclass, so `source` is validated on construction and assignment; a value outside `SCORE_SOURCES` raises. |
| `CacheLane.mirror_repo` (RM551) | enricher | The fallback Hub repository for individual scores. Other lanes return `None`. The mirror has no snapshot entry in `SNAPSHOT_REPO_IDS`. |
| `resolve_pgs_reference(score_file=…)` (RM551) | enricher | Inspect the requested file in the lane independently of other scores. |
| `prepare_catalog_terms(pinned_licenses=…)` (RM551) | enricher | Identify existing licence pins so a stored table can recover missing terms without replacing its pins. |
| Offline `scoring_digest` (RM551, RM552) | enricher | Formerly skipped. A local answer or failed local read now records a run. A miss still skips. |
| `CacheLane.on_demand`, `CacheLane.no_builder_reason`, `locations.pgs_directory` (RM551) | enricher | Distinguish per-file storage and an absent builder. Locate the configured path before a score exists. |
| `PgsCatalogClient.refresh_score`, `PgsCatalogUnreachable`, `pgs.expected_md5` (RM551, RM552) | enricher | Re-ask REST, distinguish outages that permit fallback and parse the checksum sidecar. |
| `PgsMirrorClient.revision`, `PgsMirrorClient.fetch`, `PgsMirrorUnavailable`, `PgsMirrorRetired` (RM551) | enricher | Inject the client with `enrich(pgs_mirror=…)` or `prepare_catalog_terms(mirror=…)`. The latter also accepts `write` and `download`. |
| `enrich-and-compile --rederive` (RM552) | enricher | Required on both commands to replace stored rows with an explicit file. |
| `max_frequency_terms` on `enrich_frequencies` and `model_frequencies` (RM574) | enricher | `--max-frequency-terms` limits uncovered model terms before placement. It defaults to unlimited. |

### Behaviour changes since the first 0.14 build

| Call | Behaviour |
| --- | --- |
| `enrich` (RM574) | No longer takes `max_frequency_terms`. Pass it to `enrich_frequencies`. On `enrich-and-compile`, `--max-frequency-terms` requires `--frequencies`. The pass checks the newly committed rows and leaves enrichment intact on refusal. |
| `enrich(download=False)`, `prepare_catalog_terms(download=False)` (RM551) | For bound scores this withholds only the Hub mirror. EBI can still supply scores and licences. Use `offline=True` to ask neither service. |

### Registry comparison text

For `dbsnp_history`, read `KEY_COMPARES` for `merged.rs` and `unsupported.rs` (RM647). Both use the
following `KeyCompare.described` wire text, compared byte for byte. The lane stays outside `REMOTE_LANES`.

``as an rsID's number (`RS334` and `334` are 334)``

### Corrected derivations

A re-derive or a re-run writes another value where 0.13 wrote one we no longer stand behind (Principle 3).
