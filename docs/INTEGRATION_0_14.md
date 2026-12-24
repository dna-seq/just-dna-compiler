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
| `VALID_WARNING_CODES` (field binding `warning_code`, RM652) | `unknown_genome_build` |
| `VALID_SPECIES_SOURCES` (field binding `species_source`, RM652) | `stated` |
| `VALID_SPECIES_SOURCES` (field binding `species_source`, RM652) | `genome_build` |
| `VALID_SPECIES_SOURCES` (field binding `species_source`, RM652) | `unknown` |
| `VALID_SPECIES_SOURCES` (field binding `species_source`, RM652) | `pre_0_14_default` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM652) | `missing_species` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM652) | `missing_genome_build` |
| `chromosome` (VariantRow.chrom, RM666) | `23` |
| `chromosome` (VariantRow.chrom, RM666) | `24` |
| `chromosome` (VariantRow.chrom, RM666) | `25` |
| `chromosome` (VariantRow.chrom, RM666) | `26` |
| `chromosome` (VariantRow.chrom, RM666) | `27` |
| `chromosome` (VariantRow.chrom, RM666) | `28` |
| `chromosome` (VariantRow.chrom, RM666) | `29` |
| `chromosome` (VariantRow.chrom, RM666) | `30` |
| `chromosome` (VariantRow.chrom, RM666) | `31` |
| `chromosome` (VariantRow.chrom, RM666) | `32` |
| `chromosome` (VariantRow.chrom, RM666) | `33` |
| `chromosome` (VariantRow.chrom, RM666) | `34` |
| `chromosome` (VariantRow.chrom, RM666) | `35` |
| `chromosome` (VariantRow.chrom, RM666) | `36` |
| `chromosome` (VariantRow.chrom, RM666) | `37` |
| `chromosome` (VariantRow.chrom, RM666) | `38` |
| `chromosome` (VariantRow.chrom, RM666) | `A1` |
| `chromosome` (VariantRow.chrom, RM666) | `A2` |
| `chromosome` (VariantRow.chrom, RM666) | `A3` |
| `chromosome` (VariantRow.chrom, RM666) | `B1` |
| `chromosome` (VariantRow.chrom, RM666) | `B2` |
| `chromosome` (VariantRow.chrom, RM666) | `B3` |
| `chromosome` (VariantRow.chrom, RM666) | `B4` |
| `chromosome` (VariantRow.chrom, RM666) | `C1` |
| `chromosome` (VariantRow.chrom, RM666) | `C2` |
| `chromosome` (VariantRow.chrom, RM666) | `D1` |
| `chromosome` (VariantRow.chrom, RM666) | `D2` |
| `chromosome` (VariantRow.chrom, RM666) | `D3` |
| `chromosome` (VariantRow.chrom, RM666) | `D4` |
| `chromosome` (VariantRow.chrom, RM666) | `E1` |
| `chromosome` (VariantRow.chrom, RM666) | `E2` |
| `chromosome` (VariantRow.chrom, RM666) | `E3` |
| `chromosome` (VariantRow.chrom, RM666) | `F1` |
| `chromosome` (VariantRow.chrom, RM666) | `F2` |

| RM652 and RM666 surface | What a 0.13 reader does |
| --- | --- |
| `species`, `species_name` | Only a module stating a species crosses this field boundary. The writer omits each absent key. A 0.13 spec reader refuses the fields and a 0.13 manifest reader drops them, losing the statement on reverse. |
| `compilation.warnings_summary` | An unknown build produces `unknown_genome_build` even without a species statement. An omitted key produces `missing_species` or `missing_genome_build`. A 0.13 manifest reader refuses all three codes. Upgrade format first. |
| `SpeciesResult.source` | The four new members occur only in the function result. No file carries them. |
| `VariantRow.chrom` | A 0.13 reader refuses a row on a newly accepted contig, including dog `30` and cat `A1`. |

Read the taxon through `manifest.module_species`. At the manifest root, `species` is an integer
NCBI taxon id and `genome_build` names the assembly. Without a stated id, a missing or pre-0.14
compiler stamp means human even on an unfamiliar build. For later compiles an unlisted build
leaves the taxon unknown. Withhold a species-specific match in that case.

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
| `download.VERIFY_CAUSES` | `another_release` | new set |
| `download.VERIFY_CAUSES` | `hub_unavailable` | new set |
| `download.VERIFY_CAUSES` | `local_unreadable` | new set |
| `download.VERIFY_CAUSES` | `no_pull_record` | new set |
| `download.VERIFY_CAUSES` | `release_rewritten` | new set |
| `download.VERIFY_CAUSES` | `unattested` | new set |

### New public names and fields

| Name | Package | What it answers |
| --- | --- | --- |
| `pass_species.PASS_SPECIES`, `pass_species.require_species` (RM667) | enricher | Inspect coverage by pass name or check a spec directory with `require_species(spec_dir, pass_name=...)`. |
| `pass_species.SpeciesMismatch`, `pass_species.SpeciesDeclarationError` (RM667) | enricher | A host's `except ValueError` now catches a species refusal. Catch `SpeciesMismatch` first to report it separately. Unreadable YAML, an unknown top-level key in `module_spec.yaml` or an invalid taxon raises `SpeciesDeclarationError`, a subclass of `pass_species.EnrichmentError` (the same class as `enrich.EnrichmentError`). Neither calls for a retry. The CIViC and MITOMAP drafters now refuse a half-authored spec with flat top-level keys such as `name` and `version`, as `validate` and `compile` already did. |
| `EnrichmentResult.declined`, `SpeciesMismatch.declined`, `pass_species.SpeciesDecline` (RM667) | enricher | Read `pass_name`, `source` and `species` to see what the run declined. A fully resolved `enrich` result can still carry a decline. The field is `None` when the gate allowed the run. Both `enrich` and `enrich-and-compile` report a decline. For all modules, including human ones, `enrich` now prints `unresolved: N (examples)` with a capped list in place of the full list. |
| `ModuleSpecConfig.species`, `ModuleManifest.species` (RM652) | format | Optional NCBI taxon id, included in `integrity.content_signature` via `species=` only when stated and different from 9606. |
| `ModuleSpecConfig.species_name`, `ModuleManifest.species_name` | format | Optional display label for a stated taxon. |
| `spelling.ASSEMBLIES`, `Assembly`, `ASSEMBLY_CONTIGS` (RM666) | format | Taxon, contigs and report accession by exact assembly spelling, and the union of accepted contigs. |
| `manifest.module_species`, `SpeciesResult.species`, `SpeciesResult.source`, `VALID_SPECIES_SOURCES` | format | The stated taxon, the legacy human default, the assembly's taxon or an unknown answer, with its source. |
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

### Corrected derivations

A re-derive or a re-run writes another value where 0.13 wrote one we no longer stand behind (Principle 3).
