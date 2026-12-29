# Integrating 0.15 — what changed against the 0.14 surfaces

**Published** to PyPI on 2026-12-27: all three packages published as 0.15.0, tag `v0.15.0` on 6474bf62. The first
patch was published as 0.15.1 (the enricher alone) on 2026-12-27, tag `v0.15.1` on 38568134, and the second as
0.15.2 (all three packages) on 2026-12-28, tag `v0.15.2` on 7aefe84e, and the third as 0.15.3 (all three packages) on
2026-12-29, tag `v0.15.3` on 653ed3bb.
**Complete for the release** (the 0.15.0 cut, 2026-12-27). It was opened with the `0.15` branch on 2026-12-25, the
day 0.14.0 was published, when the first two 0.15 items merged (RM687, RM688), and grew as each item merged (DECISIONS
D25, RELEASE_CYCLE.md § Minors, step 6). The consumers' preview was this note at 11806eca, sent on 2026-12-25; § 4 names
what changed since. It is written in the shape of [INTEGRATION_0_14.md](history/INTEGRATION_0_14.md), for the consumers named
there.

**What 0.15 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_15.md](history/ROADMAP_0_15.md). Everything 0.14 changed is in [INTEGRATION_0_14.md](history/INTEGRATION_0_14.md) and is
not repeated here.

**Versions.** All three packages are 0.15.0, and both other tiers' floors are `>=0.15.0`: the compiler imports
`just_dna_format.sv_extents`, which no 0.14 format carries.

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.14.0 (the `v0.14.0` tag) by
`schema/tests/test_old_reader_breaks.py`, so it lists every new closed member of `just-dna-format`.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM687) | `breed_on_human_module` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM688) | `sv_extent_describes_nothing` |
| `VALID_VERIFICATION_SKIPS` (field binding `verification_skip`, RM689) | `no_credential` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM707) | `resolution_off_primary` |
| `VALID_VERIFICATION_SKIPS` (field binding `verification_skip`, RM711) | `no_client` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM716) | `haplotype_multiple_bases` |

A 0.14 reader rejects `haplotype_multiple_bases` in `compilation.warnings_summary` (RM716).
Upgrade format before reading these manifests. Recompile modules that give one haplotype several
bases at a position in `haplotypes.csv`. The old compiler kept the last base in its ambiguity check
and could miss pairs. The new manifest lists them under `open` when their claims disagree.
Keep the original rows until all consumers read `haplotype_open_positions.csv`.

A 0.14 reader rejects `resolution_off_primary` in `compilation.warnings_summary`. Upgrade format
before reading manifests that carry it.

A 0.14 reader rejects `no_credential` in `VerificationRecord.skipped`, both in `verification.json` and
in a manifest carrying that record. Upgrade format before reading those records. Earlier AlphaGenome
checks used `offline` for a missing key as well as for a run without egress.

`VALID_ERROR_CODES` gains `sv_extent_start_outside_range`, `sv_extent_start_contradicts_variant` and `sv_extent_chrom_contradicts_variant` (RM688) and stays out of this table, by the pm's ruling of
2026-12-24: no manifest, spec or verification field binds it. Its members are in [COMPILER.md § Error
codes](COMPILER.md#error-codes-014-rm378).

| Compiler result only (RM693) | Effect on a 0.14 caller |
| --- | --- |
| `not_utf8` in `VALID_ERROR_CODES` | Validation and compilation report the file and byte offset for unreadable UTF-8 in a table or `module_spec.yaml`. |
| `csv_malformed` in `VALID_ERROR_CODES` | A CSV parser failure now has its own key in `errors_summary`. Neither code occurs in a published file. |

`sv_extents.SV_CALL_REASONS` (RM688, with `widened_only` among its thirteen members) is a new closed set, so it has no
older reader. It is not in this table: it lives in a function result only (`SvCallVerdict.reason`), and no file
carries it.

| RM687 and RM688 surface | What a 0.14 reader does |
| --- | --- |
| `StudyRow.breed` (`studies.csv`'s `breed` column, RM687) | A 0.14 spec reader refuses a `studies.csv` stating `breed` (`extra="forbid"`). The column is in `studies.parquet` only when a row states one. |
| `breed_on_human_module` (RM687) | A 0.14 manifest reader refuses a manifest whose `warnings_summary` carries the code. It fires only on a module that is human by its `species` or its `genome_build` and still states a breed. |
| `sv_extent_describes_nothing` (RM688) | Same as above, for a module whose `sv_extents.csv` names an allele no `variants.csv` row carries. |
| `sv_extents.csv`, `sv_extents.parquet` (RM688) | *Not probed.* A 0.14 compiler does not know the table, and unknown files in a spec directory are tolerated, so we expect it to compile the module without the table. That drops the extents and moves `content_signature`. A 0.14 publisher derives its allow-patterns from `ARTIFACT_PARQUETS`, which has no `sv_extents.parquet`. Upgrade both before you publish a module carrying the table. |

| Enricher result only (RM691) | Effect on a 0.14 reader |
| --- | --- |
| `SUMMARY_STATS_UNREAD_REASONS` on `SummaryStatsResult.unread_reasons` | The eight members are `unreachable`, `retired`, `no_study`, `refused`, `mismatch`, `too_large`, `not_published` and `time_limit`. No file carries them. A 0.14 caller can still read the sentences in `unread`. |

| Enricher exception only (RM728) | Effect on a 0.14 caller |
| --- | --- |
| `species_unstated` in `SPECIES_MISMATCH_CAUSES` | The new RM706 refusal carries this cause and `declined=None`. No file carries the cause. |
| `taxon_outside_coverage` in `SPECIES_MISMATCH_CAUSES` | A caller catching a refusal for a stated taxon still gets the same message and `SpeciesDecline`. |

Upgrade format first, as in every release.

**Measured:** neither item moves an existing module. RM687's build compiled all 26 reference examples to the same files
and digests (`.claude/compare-builds.py` against the `0.14` worktree). A module with no `sv_extents.csv` keeps both
digests (`compiler/tests/test_sv_extents.py`).

### New authored table: structural-variant extents (RM688)

| Table | Compiled file | Consumer action |
| --- | --- | --- |
| `sv_extents.csv` (`sv_extents.SvExtentRow`) | `sv_extents.parquet` | Include the file in storage and integrity checks when present. Join it to a variant by non-null `variant_key` and `keys.key_allele("allele", …)` on both sides (C3). When you match a sample's structural call to the row's allele, call `sv_call_verdict` instead of writing your own rule. |

The table is keyed `(rsid, chrom, start, allele)`. It states how exactly a paper placed a `variants.csv` row's symbolic
allele: a `start_min`–`start_max` range, a `length_min`–`length_max` range, and `contained_counts`. The parquet keeps
the authored cells as the row model stores them (`chrM` is `MT`, as on every table) and adds `variant_key`, `variant_chrom` and `variant_start`. All three stay empty when the
extent describes several distinct rows, or none. The rule and its thresholds are in [SCHEMAS.md § When a sample's
structural call is the row's allele](SCHEMAS.md#when-a-samples-structural-call-is-the-rows-allele-015-rm688). The
consumer recipe is in [CONSUMING.md](CONSUMING.md).

### New public names and fields

| Name | Package | What it answers |
| --- | --- | --- |
| `licensing.CPIC_DEFINITION_TERMS`, `caches.CacheLane.table_terms`, `caches.CacheLane.terms_for_table(table=...)` (RM721) | enricher | The terms of CPIC's allele definitions (source `cpic_definitions`: CC BY-SA, no sale, PharmVar named), beside `licensing.CPIC_TERMS`, now CC0. `table_terms` lists the tables a keyed read may gate on narrower terms than the lane's own; `terms_for_table` answers which terms gate one table. |
| `upload.rehearse_reference_snapshot(..., report=...)`, `upload.publish_reference_snapshot(..., report=...)` (RM714) | enricher | An optional callback receives the local and published ClinVar VCV XML dates, including which date is unknown. An older local XML raises `SnapshotNotPublishable` with both dates. |
| `ensembl_species.SpeciesPlacement.ref_mismatch`, `.ref_unreadable` (RM700) | enricher | How many substitutions a species placement withheld because the assembly's reference base disagreed, or could not be read. Both default to 0. |
| `alphagenome_check.ClientAbsence(skip=..., detail=...)`, `check_variant_impact(..., client_factory=...)` returning one (RM711) | enricher | Why a client factory supplied no Atlas client: `skip` is the `VALID_VERIFICATION_SKIPS` member recorded (`no_credential`, `no_client`, `unreachable`, or `retired` if the connect step reports a retired method; `atlas_client.connect` asks no method today, so that arm is defensive, and a method the Atlas retired shows per variant as `retired` in `unanswered` under a `ran` record) and `detail` names the cause. A factory returning `None` still works and records `no_client`. |
| `compiler.load.spec_csv_reader(path, *, error=None)` (RM693) | compiler | Read raw draft cells with a context manager that raises `CodedRefusal` or the supplied error type on a decoding or CSV parser failure. |
| `drafting.draft_digest(..., error=...)` (RM693) | enricher | Choose the exception type for an unreadable projection. The default is `ValueError`. |
| `pgs.scoring_digest_columns` (RM682) | format | The same `jdf1` pin as `scoring_digest`, from six term columns and the `pgs_id` and `source_build` columns that identify one score on one build. |
| `catalog_scores.effective_terms(base_rows, override_rows)`, `EffectiveScore`, `EffectiveTerm`, `term_locus` (RM680) | format | Which terms a bound identity model sums. Replay the Catalog rows and the model's overrides, then compare the returned `effective_signature` with `BoundScore.effective_signature`. |
| `StudyRow.breed` (RM687) | format | The breeds a non-human study's animals came from, as free text. A cell splits on `;` or `\|` and never on a comma. It enters `content_signature` only when stated. |
| `sv_extents.SvExtentRow` (RM688) | format | One `sv_extents.csv` row. The model refuses § 9's four cases: an allele that is not symbolic or carries no length, a half-stated or inverted range, a range that leaves out the row's own value, and a row that states nothing beyond its key. |
| `sv_extents.sv_call_verdict(start, allele, call, extent=None, *, chrom=None)`, `SvCallVerdict`, `StructuralCall` (RM688) | format | Whether one sample call is the row's allele. `matches` is true, false or `None`, and `reason` is a member of `SV_CALL_REASONS`. |
| `sv_extents.sv_call_matches`, `sv_extents.sv_any_call_matches` (RM688) | format | The answer alone, and Kleene's "or" over several calls. |
| `sv_extents.SV_CALL_REASONS`, `SV_CALL_REASON_ANSWERS` (RM688) | format | Why the verdict answered as it did, one member per arm, and the answer each reason carries. |
| `sv_extents.SV_OVERLAP_MATCH`, `SV_OVERLAP_UNKNOWN`, `SV_INSERTION_START_DISTANCE`, `SV_INSERTION_SIZE_SIMILARITY` (RM688) | format | The default thresholds: 0.7 and 0.5 reciprocal overlap, and truvari's 500 bases and 0.7 size similarity for insertions. Measured for deletions in 0.15.0 and for the other three types since (RM752): duplications move to 0.6 in 0.16. |
| `SV_EXTENTS_CSV`, `SV_EXTENTS_PARQUET` (RM688) | compiler | The table's and the parquet's names. `sv_extents.parquet` is appended last to `ARTIFACT_PARQUETS`, and `sv_extents.csv` is in `_INPUT_FILES`. |
| `sv_extent_checks.check_sv_extents`, `described_variants`, `sv_extent_frame` (RM688) | compiler | The cross-table check that `validate` and `compile` both run, the variant rows an extent describes, and the parquet frame. |
| `gwas_sumstats.SummaryStatsResult.unread_reasons`, `SUMMARY_STATS_UNREAD_REASONS` (RM691) | enricher | One reason for each accession in `unread`. A strict refusal caused entirely by client `SummaryStatsUnavailable` errors (including permanent refusals and retirement) raises that subclass of `SummaryStatsError`. |
| `enrich_gwas_summary_stats(..., run_seconds=..., study_seconds=..., stop=...)` (RM691) | enricher | `--run-seconds` and `--study-seconds` default to `DEFAULT_RUN_SECONDS` (3,600) and `DEFAULT_STUDY_SECONDS` (600). A Python caller can set a `threading.Event` to stop further reads. |
| `EnrichmentResult.subjects` (RM686) | enricher | How many distinct variant keys the run considered, including those already placed. After a species decline, `enrich` reports `no subjects` for zero. An omitted count defaults to `None` (unknown). |
| `pass_species.SpeciesMismatch.cause`, `pass_species.SPECIES_MISMATCH_CAUSES` (RM728) | enricher | Read `cause` on the exception to distinguish a missing species declaration from a stated taxon outside coverage. The two values are listed above. |
| `pass_species.SpeciesMismatch.advice` (review round 2, R2-2) | enricher | Sidecar counts and cleanup advice for an author, empty by default. Show it alongside `str(exc)` only when reporting a species refusal. When `enrich` continues for a stated animal species, its warning and any strict error about unresolved variants omit the advice. |
| `caches.CacheLane.dataset_card`, and `dataset_card=` on `upload.publish_reference_snapshot` / `rehearse_reference_snapshot` (RM724) | enricher | The Hub README for a lane whose terms differ by table (`cpic` today), one row per parquet with its source, licence and commercial use, derived from `CacheLane.terms_for_table`; `None` for every other lane. Pass `dataset_card=LANES_BY_NAME["cpic"].dataset_card` to stage it with `release.json`; a publish without it leaves the Hub's card as it is. |
| `gwas_draft.GwasDraftResult.without_association_flank` (RM704) | enricher | Of `without_association` (rsIDs the gene reading drew with no single-variant association left after the filters), the ones drawn as flank hits (between genes, this gene the closest) rather than inside the gene, sorted. Their stubs carry an empty `gene` cell (§ Behaviour changes). |
| `overrides.NON_OVERRIDABLE_TABLE_REASONS` (RM675) | format | Why `OverrideRow` refuses each derived table outside the overlay, keyed by its CSV name. Both licence filenames use the `sources.csv` key. |

### Behaviour changes

| Call | Behaviour |
| --- | --- |
| `enrich`, `validate` and `compile` on a symbolic deletion (RM747) | Run `just-dna-enricher enrich --rederive` once before a strict compile of a module enriched with 0.14.4. Its `judged_coordinate` omitted the ALT, so its `same_event` cannot establish agreement. A symbolic ALT now binds the whole authored ALT list. A length edit needs a fresh verdict, and strict still refuses an unsettled spelling. Spelled-out insertions keep their keys. |
| `content_signature(spec_dir)`, `just-dna-compiler signature` (RM693, B1-b) | If `load_spec` rejects `module_spec.yaml`, including non-UTF-8 or malformed YAML, the function raises its `SpecError` (a `ValueError`). On any `ValueError` the command prints the diagnosis to stderr and exits 1 without a digest. |
| `sv_extents.sv_call_verdict` (RM688, C2) | A supplied extent for another allele, start or contig raises `ValueError` before the sample call is compared. Only stated coordinates can disagree. Contigs are compared under `fold_chrom`. |
| `validate`, `compile` on a module stating `breed` (RM687) | A module that is human by its `species`, or by its `genome_build` when it states no species, warns `breed_on_human_module` in both modes. An unknown build with no species withholds the warning. |
| `validate`, `compile` on a module with `sv_extents.csv` (RM688) | They refuse two extent rows describing one variant row's allele, one named by rsID and one by position (`duplicate_row_key`), and a row matched by rsID (not stating both `chrom` and `start`) whose start range holds no start of its variant row (`sv_extent_start_outside_range`), or whose lone `start` (stated without `chrom`) is no start of that variant (`sv_extent_start_contradicts_variant`), or whose lone `chrom` (stated without `start`) is no chromosome of it (`sv_extent_chrom_contradicts_variant`). They warn `sv_extent_describes_nothing` for an extent no variant row carries. |
| `validate`, `compile` on an `overrides.csv` row naming a table outside the overlay (RM675) | The refusal names why that table is excluded (`overrides.NON_OVERRIDABLE_TABLE_REASONS`), and for `clin_sig_authority_calls.csv` points to `clin_sig_concordance.csv`. The set of valid overrides does not move. |
| `net.stream_to_file`, every bulk builder (RM690) | A body cut mid-stream resumes at the first missing byte (`Range` with `If-Range`) when the next 206 continues the same file; otherwise the attempt starts over, and the digest covers the whole file. A 206 answering a request for the whole file is a transport fault: retried, then the lane's `*Unavailable` (it was the lane's size mismatch, read off the manifest). A failed GWAS Catalog download names `--source <release folder>`. |
| `enrich` on a non-human module whose `resolution.csv` holds answers from another build (RM699) | The species pass asks again, without `--rederive`, when no recorded answer matches the module's build. Offline or after a decline the old row stays and the rsID stays unresolved; `strict` refuses the gap. |
| `enrich` after a species decline (RM686) | A module with no subjects reads `fully_resolved: True (nothing needed resolving: no subjects; …)`. |
| `ModuleManifest`, `ModuleSpecConfig` given `species_name` and an invalid `species` (RM697) | Only the `species` error is raised; `species_name requires species` is kept for an omitted or null id. A reader matching both errors sees one. |
| `enrich` on a non-human module whose `resolution.csv` holds rows for variants no table names (RM701) | The species pass drops their machine rows and keeps their `source=manual` rows in the file alone, as the human pass does; an old key's rows go when the variant is now named under another. Both are said in the run's log. |
| `module_species`, `species_from_fields` on a module stating no species whose compiler stamp is nonblank and cannot be ordered, `just-dna-compiler unknown` included (RM696) | The species is read from the assembly, so an unrecognized build gives `unknown`; it used to be the legacy human default. An absent or blank stamp still gives that default, and `release_version` still refuses an unreadable stamp. |
| `enrich_clinpgx` after a direct genotype miss (RM703) | A genotype the cited deletion cannot host (at F508del, `A/G`) warns as unmatched in both modes instead of taking the deletion's evidence level; `A/ATCT` and identical single bases such as `G/G` still reach the level check. |
| `catalog_terms.prepare_catalog_terms` called directly on a module stating a non-human taxon (RM702) | Raises `pass_species.SpeciesMismatch` before reading `pgs.csv` or a stored score, and before asking the PGS Catalog or its mirror, offline too. `enrich` declined earlier already, so its runs do not move. |
| Every cache resolver (`resolve_*_reference`, `default_*_cache_dir`, `lane_status`) with a `.env` beside the run (RM710) | The cache base and lane variables are read from the nearest `.env` as before, but no key of it is exported into `os.environ` any more. A host that relied on a resolver call to export its `.env` (a credential, its own setting) calls `locations.load_env()` itself. |
| A credential or cache value in `.env` that interpolates `${VAR}` while `VAR` is exported (RM719) | The exported `VAR` is expanded, even when empty, as `load_dotenv(override=False)` does; an earlier definition in the file supplies it only when `VAR` is unset. Cache paths keep 0.14's directory; a credential read through `env_value` that relied on the file's own `VAR` winning unsets the exported one before the host starts. |
| `draft` (CPIC), `pgx`, a keyed remote read of the `cpic` lane (RM721) | CPIC's own curation (allele function, phenotypes, recommendations) is recorded as `CC0-1.0`, `commercial_use=true`, so `draft` runs under a commercial or unstated declaration where it skipped or refused before, as does `pgx`'s CPIC leg. `pgx --use commercial` still refuses by default on its PharmVar leg, whose terms bar sale, and the refusal does not name the way round it: pass `--no-pharmvar` to run the CPIC leg alone. Offline, that leg needs a built `cpic` snapshot, and `cpic build` and `cache pull cpic` keep the definitions' no-sale gate, so a commercial user reaches CPIC's curation through the live API. `draft` reads the allele definitions (`haplotypes.csv`, `haplotype_open_positions.csv`) only under `--use non-commercial`, and then writes a second annotation row, `cpic_definitions`, with the no-sale terms; otherwise it withholds them and says so. A module whose licence table already records no-sale annotation terms (a pre-0.15 `cpic` row, `cpic_definitions`, PharmVar) is refused by `draft` and `pgx` under a commercial declaration, and its old row is kept on a re-draft. Whole-lane acquisition (`cache rebuild`, `cpic build`) keeps the no-sale gate. `cpic_definitions` is a new value of the open `source` column, not a closed member: an older reader's compile gate reads its `commercial_use=false` as before. |
| Every human-only pass, and `enrich`, on a module stating no `species` whose `genome_build` is a known non-human assembly (RM706) | Raises `pass_species.SpeciesMismatch` (`declined` is `None`) before processing inputs or asking a source, naming the line to add (`species: 9615` for `ROS_Cfam_1.0`). 0.14 warned and wrote human facts. For both this refusal and a refusal for a stated non-human taxon, the CLI prints `advice` when present, listing populated sidecars with row counts and advising deletion of files from human runs (§ 3). `enrich` and `enrich-and-compile` stop `REFUSED`, exit 1, and ask Ensembl nothing when the species is missing. The build never supplies a species declaration. |
| `model_frequencies.model_frequencies(spec, ...)` called directly on a module whose species is not human (RM715) | Raises `pass_species.SpeciesMismatch` before reading a model term or asking gnomAD, as `enrich-frequencies` already refused at the command. 0.14 answered with human gnomAD frequencies for the animal module's placed alleles. A caller that wants the human answer for a human module changes nothing. |
| `key_compare.lane_compare` / the remote holder's declarations for `gwas_catalog` and `gtex_eqtl` (RM692) | Both lanes now declare their keyed columns instead of answering exact: `gwas_catalog`'s `linked_rsid` and `rs_id` as rsIDs, `gene` by the Unicode gene fold, `efo_traits` by `key_curie` per member; `gtex_eqtl`'s gene ids versionless, tissue names case-folded, site columns by the allele key. `read_gene_contexts` now meets a non-ASCII symbol it used to miss. |
| `alphagenome check` with no usable `ALPHAGENOME_API_KEY` (RM689), or with a key and no Atlas client (RM711) | `verification.json` records `skipped="no_credential"` for an unusable key, `no_client` when the `[atlas]` extra, the generated bindings or a supplied client is missing, and `unreachable` for a failed connect (`retired` only if the connect step reports a retired method, which today's `connect` cannot, since it asks none; a method retired later shows per variant under a `ran` record), never `offline`, which is left to a run with no egress (§ 1's old-reader breaks: both members are new). `detail` names the cause. Each straddling label in `VariantImpactResult.unanswered` and the CLI's `no answer` counts use the recorded skip reason (RM727). |
| `base.field_first_seen` for `ModuleManifest.gwas_summary_stats` and `GwasSummaryStats.signature`, `.sources`, `.row_count` (RM698) | Answers `0.14.0`, where 0.14 answered `None` as if the fields had no first release. Model metadata only: no compiled manifest moves. |
| `draft-gwas --include-flank` (RM704) | A variant drawn because the queried gene is only the nearest one gets an empty `gene` cell in `variants.csv`; the run's notes and `GwasDraftResult.drawn = flank` still say why it was drawn. Rows drafted by 0.14 keep their cell, since drafting never mutates: review gene cells an earlier flank draft filled. |
| `gtex-eqtl build --source DIR`, the snapshot publisher and `cache rebuild --source` (RM705) | The local build dates the acknowledgement from the UTC build date before hashing `LICENSE.txt`. Planning, rehearsing or publishing a snapshot whose `release.json` sets `license_sha256` refuses when the licence file is missing. `cache rebuild --source gwas_catalog=DIR` and `gtex_eqtl=DIR` take the release folder their builders read, checked before the run. |
| `enrich_gwas_summary_stats`, `gwas-summary-stats` on a 416 or a 408 (review round 2, R2-1) | A 416 answering a request from byte 0 reads `mismatch` (only an empty file refuses it); a 416 answering a later block or a resume, or a request with no readable range, reads `unreachable`; a 408 reads `unreachable`. Every other 4xx keeps its member (RM691), and no exception type or retry moves. |
| The rsID index lookup with no explicit index, and the published-release check of `cache rebuild --dry-run --publish` (review round 1, lanes L1) | The `ensembl_rsid_index` lane is found through the nearest `.env`, as `cache status` finds it; an explicit index path still wins and is the only place looked. The published-release check authenticates with `HF_TOKEN` from the environment or `.env`, else the hub's stored token. Nothing is exported into the process environment (RM710). |

### Corrected derivations

- **GRCh38 placements from `resolution.csv` (RM707).** Check older modules for alt, patch or decoy
  contigs in the sidecar, particularly answers from live REST before 0.8.1. For example, 0.14 could
  copy a chromosome 17 variant onto `HSCHR17_2_CTG5`. Recompile with 0.15 to remove those extra
  `weights.parquet` rows. A single surviving placement keeps the authored rsID key. The corrected
  bytes change `artifact.digest` while `content_signature` stays the same. Publish the corrected
  artifact as a new version. To refresh the sidecar itself, run `just-dna-enricher enrich --rederive`
  on the spec. If no primary placement remains, an rsID-only variant stays unplaced and strict
  compilation refuses it. Allele membership reads the same placements: a genotype or study effect
  allele that only an off-primary row carried is no longer hosted, so strict compilation refuses it.

- **`diplotype_ambiguities` and its warning counts (RM708, RM717, review round 1 B1-a).** In each shared context
  (trait, drug, clinical context), the compiler compares `phenotype`, `direction`, `clin_sig`, `response` and
  `recommendation_strength`. It compares `conclusion` only where a row states no phenotype. For `phase` and
  `identical`, a context missing from any pair also means the consumer must withhold the call. Early 0.15 builds
  dropped those groups when all shared claims agreed. The `open` kind still compares only shared contexts. Two pairs with
  one phenotype but different drug advice are listed (RM717). 0.14 compared the conclusion text, which CPIC drafts write with the
  pair's own name, so every pair read as disagreeing (0.14's known issue). A module compiled by 0.14 may list ambiguity
  groups that a 0.15 compile drops. Recompile 0.14 and early 0.15 modules to refresh the groups and warning
  counts. This correction leaves `content_signature` unchanged.

- **`mitomap` lane `clin_sig` and `mitomap-miss` drafts (RM285).** MITOMAP's starred `[VUS*]` is the ClinGen panel's
  VUS beside MITOMAP's `Cfrm`, so it now maps to `uncertain_significance` (23 rows of the current lane, 10 in `mmutation`
  and 13 in `rtmutation`) where 0.14 withheld it; APOGEE's `[VUS+]` and `[VUS-]` still withhold. A `[VUS*]` miss is a
  rated miss and `draft-panel --source mitomap-miss` drafts it. Rebuild both lanes (`mitomap build`, then `mitomap miss`),
  or pull the refreshed `mitomap` snapshot once it is published with 0.15.

- **`gwas_summary_stats.csv` rows for indels (RM695).** The matcher reads an indel only in the study's other-then-effect
  order: a deletion's line no longer answers for the mirrored insertion, which is a different event
  (`@hosting-tri-state`). A table 0.14 filled may hold a row for a mirrored indel, and the pass merges rather than
  replaces (`@sidecar-authoritative`): delete `gwas_summary_stats.csv` and re-run `gwas-summary-stats` to correct it. Substitutions are matched in both orders as before.

<!-- no-integration: RM713: the command's printed lists only; `SummaryStatsResult` and the strict refusal are unchanged -->
<!-- no-integration: RM718: the two readers build the same SQL from the key registry; no answer moves (measured on the real lanes) -->
<!-- no-integration: RM709: canceled; a test pins the reachable phased rule and nothing else changed -->

### 0.15.1, the first patch (2026-12-27)

Cut on 2026-12-27 on `main`; published on 2026-12-27, tag `v0.15.1` on 38568134. The rebuilt `cpic` snapshot
(`cpic_snapshot_1e49c41a9993`) is on the Hub since the same evening.

The enricher alone moves to 0.15.1; format and compiler stay at 0.15.0, so no `RELEASE_RECORDS` entry is written and
nothing compiles differently. No closed member is new, so no reader breaks. One public method is added, on both
CPIC clients: `CpicClient.recommendation_scope` and `CpicSnapshotClient.recommendation_scope` (`gene`, `drug`), the
partner genes and whether the drug is keyed on allele status alone (RM754's `draft` read it as a private name). What a
consumer may see:

- **RM754, enricher:** a CPIC recommendation's genes are counted from `lookupkey`, so a row keyed on CYP2C9 **and**
  HLA-B (phenytoin, fosphenytoin) is no longer read as CYP2C9's alone: `draft --gene CYP2C9 --drug phenytoin` drafts no
  drug row and names HLA-B as the partner gene. A drug keyed on allele status only (abacavir) says so. Drafting matches
  a recommendation's activity score within one phenotype and population, and withholds a cell whose advice conflicts,
  warning `conflicting CPIC advice` (and `no matching activity score` where a diplotype's score has no CPIC row), on a
  snapshot built before the fix too. A module that already holds phenytoin or fosphenytoin rows from a CPIC draft keeps
  them, since drafting appends: delete those rows and re-draft.
- **RM753, enricher:** CPIC's live API returns some implications as one text; the reader takes it for the row's one
  `lookupkey` gene and refuses it by recommendation id on a row naming several. `cpic build`, `cache rebuild --only
  cpic` and live CPIC drafts work again.
- **The `cpic` snapshot:** the builder now writes one row per `lookupkey` gene and counts them in `gene_count` (same
  columns). The snapshot is rebuilt and republished after this patch, so a released enricher that pulls it stops
  drafting phenytoin's CYP2C9-only rows too, with no upgrade.

`DERIVATION_RECORDS["0.15.1"]` is examined and empty, so `needs_rederive("0.15.0", "0.15.1", table)` is `False` for
every table.

### 0.15.2, the second patch (2026-12-28)

Cut on 2026-12-28 on `main`; published on 2026-12-28, tag `v0.15.2` on 7aefe84e. All three packages move to 0.15.2. No closed member is new and no public name is added, so
no reader breaks. What a consumer may see:

- **RM758, compiler:** a module read whole whose tables name no variant (a `pgs.csv` alone, say) now draws the existing
  `derived_row_orphan` warning, once per table, for `frequencies.csv`, `clinical_assertions.csv`, `clin_sig_concordance.csv`,
  `clin_sig_authority_calls.csv`, `gwas_effects.csv`, `gwas_summary_stats.csv` and the three Open Targets tables. It is a warning
  under `strict` too. Such a module's `manifest.json` gains the warning; its parquet bytes, `artifact.digest` and signatures do not move.
- **RM756 and RM760, enricher:** when the Atlas rejects the API key, `check_variant_impact` stops at the first request and
  records `skipped: no_credential`, naming the reason, where it recorded a check that ran with one `refused` finding per
  straddling allele. A key restricted to other services or callers reads the same, by Google's published reasons (not observed
  from the Atlas). A key that fails part-way keeps the answers already given. A `verification.json` written with a rejected key
  before 0.15.2 says the check ran: re-run it with a valid key.
- **RM759, format:** `FrequencyRow.faf95`'s description says gnomAD's API reports one value and its VCF one per group, so several
  on one allele are legitimate. Nothing else changes.
- **RM752 part 1, format:** the structural-variant thresholds are now measured for every type, and the texts say so. No
  verdict moves. In 0.16 duplications match from an overlap of 0.6 instead of 0.7.

`DERIVATION_RECORDS["0.15.2"]` is examined and empty, so `needs_rederive("0.15.1", "0.15.2", table)` is `False` for
every table.

### 0.15.3, the third patch (2026-12-28)

Cut on 2026-12-28 on `main`; published on 2026-12-29, tag `v0.15.3` on 653ed3bb. All three packages move to 0.15.3. No closed member is new and no public name is added, so
no reader breaks. What a consumer may see:

- **RM733 and RM765, format:** `pgs.scoring_digest_columns` raises pydantic's `ValidationError` for every invalid cell, as building
  the row does; some were a plain `ValueError`. `ValidationError` is a `ValueError`, so a handler for that still catches it.
  It costs about half the CPU, and a refused `start`, `coefficient` or `rsid` names its index. No pin changes.
- **RM737, format:** `base.field_first_seen` and the manifest's JSON Schema give 0.12.0 for the eleven scoring and
  resolution-miss fields that named no release. A compiled manifest does not change.
- **RM734, compiler:** `draft.append_partial_rows` raises `DraftError` when an existing row has more cells than the header,
  as `append_rows` does. It used to drop the extra cell.
- **RM735, enricher:** `gwas-summary-stats` prints `N of M variant test(s) found`, where it printed `N variant test(s) found`, and names
  the variants it could not read. A script matching the old line needs the `of M`.
- **RM736, enricher:** an `efo_id` cell holding several IDs matches a request spelled the same way again, as in 0.14. For a column
  compared exactly with a normalized key, `KeyCompare.members` now returns the cell as stored. `KeyCompare.described`, the wire
  text a registry compares, does not change.
- **RM738, enricher:** a download resumed on a strong `ETag` starts over when the reply does not repeat it.
- **RM739, enricher:** CPIC's CC0 tables are named, so a table added later is refused to a commercial read until classified. No
  table's terms change today.
- **RM740, enricher:** a snapshot publish refuses a `LICENSE.txt` that differs from `license_sha256`, and `ClientAbsence` refuses an
  unknown `skip` with `ValueError` when it is built. A host with its own `client_factory` should check the word it passes.
- **RM749, enricher:** `~/` at the start of a cache variable or `JUST_DNA_ANSWER_STORE` is the home directory everywhere. A
  deployment that relied on a folder literally named `~` must give its path in full. The answer store and the IPD-IMGT/HLA and
  GWAS Catalog downloads now respect `PYTHON_DOTENV_DISABLED`.

`DERIVATION_RECORDS["0.15.3"]` is examined and empty, so `needs_rederive("0.15.2", "0.15.3", table)` is `False` for
every table.

## 2. Per-consumer check / change lists

### Module authors and compiler operators (including just-module-creator)

- A non-human study can state its breed in `studies.csv`'s `breed` column. Separate several breeds with `;` or `|`,
  never a comma: breed names contain commas.
- A structural `variants.csv` row can carry an `sv_extents.csv` row that says how exact the paper's extent was.
- CPIC's curation is CC0 from 0.15 and its allele definitions stay no-sale (RM721): teach `cpic` as commercially usable
  and `cpic_definitions`, ClinPGx and PharmVar as no-sale. A module drafted before 0.15 keeps its restricted `cpic` row;
  draft afresh to separate the two, never edit the row by hand.

### just-dna-registry (spec storage, catalog, serving)

- Store and serve `sv_extents.csv` and `sv_extents.parquet` with the module, and pin a format of 0.15 or later before
  you validate a spec or a manifest carrying either RM687 or RM688 surface.
- Read every annotation row of a module's licence table at publish: a CPIC-drafted module may carry `cpic` (CC0) and
  `cpic_definitions` (no sale) side by side, and the stricter one decides (RM721). A keyed read of the `cpic` lane gates
  per table through `CacheLane.terms_for_table`; the whole lane keeps the no-sale gate.

### just-dna-lite (the reference consumer)

- Match a sample's structural call through `sv_extents.sv_call_verdict`, passing the allele's `sv_extents.parquet` row
  when one exists, and withhold on `None`.

## 3. Known issues

**Human facts can survive a change of species.** If 0.14 warned about an animal build,
or you ran a pass while the module still looked human, check the spec root and
`derived/` before compiling. Adding `species` leaves earlier rows in place. Even
`compile --strict` can publish a human gnomAD row from `gene_metrics.csv` in a dog
module. A refusal can only point out files the pass you reran writes.

Delete derived files from human runs, including those from passes you never reran.
Save manual and animal placements in `resolution.csv` first. A count for
`verification.json` includes only the refusing pass's records. Deleting that shared
file also removes other checks and any closure, so rerun applicable checks and
close the module again if it was closed.

**`spec_tables` and `content_signature` disagree on a broken spec (RM748, 0.16).** Since 0.15, `content_signature`
raises `SpecError` when `module_spec.yaml` is missing, unreadable or invalid. `spec_tables`, which returns the rows the
signature hashes, still reads such a spec under GRCh38 with no defaults folded. A per-row diff built on `spec_tables`
should call `load_spec` first and stop on its error.

**The `phase` and `identical` warnings overstate a silent pair (RM750, 0.16).** Since 0.15 a group also forms when one
pair states a trait, drug or context the other leaves out. The warnings still say the rows conflict ("different
conclusions", "the rows disagree"). For such a group nothing conflicts: one pair says nothing there. Read the group's
pairs before treating it as a contradiction; withholding a call stays right either way.

**A CPIC draft of phenytoin or fosphenytoin gives CYP2C9-only advice (RM754, fixed in 0.15.1).** CPIC keys these
drugs on CYP2C9 **and** HLA-B, but every released enricher, 0.15.0 included, counts a recommendation's genes from its
`phenotypes` map, which leaves HLA genes out. So `draft --gene CYP2C9 --drug phenytoin` writes CPIC's "no
adjustments needed" for HLA-B*15:02 non-carriers as if it held for everyone, with strength strong, and drops "do not
use phenytoin/fosphenytoin" for carriers. The `cpic` snapshot published before 2026-12-27 evening carried the same
reading. **Fixed:** 0.15.1 and the rebuilt snapshot (`cpic_snapshot_1e49c41a9993`) are out; a module drafted before
them keeps its rows, since drafting appends: delete them and re-draft. No module in the registry carries them (the
consumers' checks of 2026-12-27).

**CPIC's live API refuses most drug lookups (RM753, fixed in 0.15.1).** CPIC now returns `implications` as one text on
some single-gene rows, and the enricher's reader (since 0.13) refuses the whole answer: `cpic build`, `cache rebuild
--only cpic` and a live CPIC draft fail for 73 of CPIC's 109 drugs. **Fixed in 0.15.1**, published 2026-12-27.

The residuals the two merged items left, each in its ROADMAP entry: RM688 describes `variants.csv` only. Its
duplication, inversion and insertion thresholds were unmeasured at 0.15.0; RM752 has measured them since, and
duplications will match at 0.6 instead of 0.7 in 0.16.

## 4. What changed since the preview

The preview was this note at 11806eca on the `0.15` branch, sent on 2026-12-25. The release differs from it, item by
item:

- **The version.** All three packages are 0.15.0. The preview's paragraph on the branch's versions (format 0.15.0,
  the compiler and the enricher at main's last patch) no longer holds.
- **Built after the preview:** RM711's connect arm (`retired` for a method the Atlas retired) and RM714's VCV listing
  fetch, walked as an owner that withholds; RM728, `SpeciesMismatch.cause`; RM727, each unrefined AlphaGenome variant
  takes the recorded skip reason; RM724, the `cpic` dataset card that names each table's terms. Each is in § 1.
- **Review round 1** (on 4cb0af04), seven fixes: B1-a, a pair silent on a context no longer counts as agreeing, so
  `phase` and `identical` groups come back (§ 1, Corrected derivations); B1-b, `signature` refuses an unreadable spec;
  C2, `sv_call_verdict` refuses an extent placed at another variant (§ 1, Behaviour changes); C3's text half, CONSUMING.md's
  recipe selects by `variant_key` and `keys.key_allele`; 0.15 review round 1, species 1: a
  species refusal names the sidecars a human run left behind (`SpeciesMismatch.advice`); 0.15 review round 1, GWAS A: an unread study's
  reason says what happened, with two new members, `no_study` and `refused` (§ 1, the RM691 table); lanes L1, the rsID
  index lookup and `cache rebuild --dry-run --publish`'s published-release check read `.env` as the other lane readers do (§ 1). The round's
  L3 corrections changed this note's and the changelog's text on `pgx`, the Atlas connect arm and `VUS*`.
- **Review round 2** (on 4cb0af04..b719156f, the merged fixes only): R2-1, a 416 takes its unread reason from the request it answered and a
  408 reads `unreachable` (§ 1); R2-2, the species refusal's delete advice moved to `SpeciesMismatch.advice`, printed
  only by a refusal; RM747's symbolic half, a recorded `same_event` for a symbolic allele binds its ALT list, so a
  0.14.4 `resolution.csv` asks for one `enrich --rederive` before a strict compile (§ 1); the registry-stamped key
  refusal names `--strip-identity` on `validate` and `compile` only. RM748 and RM750 are known issues (§ 3).
- **RM723:** the four CPIC reference examples re-drafted under 0.15's terms (CPIC's curation CC0, its definitions
  `cpic_definitions`). `cyp2d6_structural`, whose bins come
  from CPIC's diplotypes alone, now compiles to `sources.commercial_use=true`; the other three carry `cpic_definitions`
  and stay non-commercial, and the warfarin example keeps its `clinpgx` row. Only `sources.parquet` moves in each, so
  `artifact.digest` moves and `content_signature` does not.
- **From `main`:** 0.14.2, 0.14.3 and 0.14.4's patches, listed in [INTEGRATION_0_14](history/INTEGRATION_0_14.md) § 1
  (RM643, RM644, RM681, RM712, RM725, RM726, S280's GWAS Catalog builder, RM729, RM730, RM732 part 1).
