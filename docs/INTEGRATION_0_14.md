# Integrating 0.14 — what changed against the 0.13 surfaces

**Published** to PyPI on 2026-12-25: all three packages published as 0.14.0, tag `v0.14.0` on 55c22f85. The first patch was published as 0.14.1 on 2026-12-25 (tag `v0.14.1` on e3c083e9) and is at the end of § 1, followed by 0.14.2, the second patch, published on 2026-12-25 (tag `v0.14.2` on 00ebe0a9), and 0.14.3, the third patch (the enricher alone), published on 2026-12-26 (tag `v0.14.3` on d7e6b036), and 0.14.4, the fourth patch (all three packages), published on 2026-12-27 (tag `v0.14.4` on 7d41e73b).
**Complete for the release** (the 0.14.0 cut, 2026-12-25). It was opened with the `0.14` branch
(2026-12-23), which was cut from `0.13` before 0.13's own cut and took 0.13 in as it moved (DECISIONS D28), and grew as
each item merged (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). The consumers' preview was the early page
[PREVIEW_0_14.md](PREVIEW_0_14.md) (D34), sent on 2026-12-24 while seven features were still unbuilt; § 5 names what
changed since. It is written in the shape of [INTEGRATION_0_13.md](history/INTEGRATION_0_13.md), for the consumers named there.

**What 0.14 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_14.md](history/ROADMAP_0_14.md), closed at the cut, with the build plan in
[PROPOSAL_0_14.md](proposals/PROPOSAL_0_14.md) § 10. Everything 0.13 changed is in
[INTEGRATION_0_13.md](history/INTEGRATION_0_13.md) and is not repeated here.

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.13.0 (the `v0.13.0` tag; 0.13.1 added none) by
`schema/tests/test_old_reader_breaks.py`, so it lists every new closed member of `just-dna-format`.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM28) | `meta_count_unreachable` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM673) | `unplaced_mirrored_genotype` |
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
| `VALID_QUOTE_SOURCE` (field binding `quote_source`, RM496) | `supplement` |
| `VALID_DIPLOTYPE_AMBIGUITY_KINDS` (field binding `diplotype_ambiguity_kind`, RM266) | `phase` |
| `VALID_DIPLOTYPE_AMBIGUITY_KINDS` (field binding `diplotype_ambiguity_kind`, RM266) | `identical` |
| `VALID_DIPLOTYPE_AMBIGUITY_KINDS` (field binding `diplotype_ambiguity_kind`, RM266) | `open` |

| RM652 and RM666 surface | What a 0.13 reader does |
| --- | --- |
| `species`, `species_name` | Only a module stating a species crosses this field boundary. The writer omits each absent key. A 0.13 spec reader refuses the fields and a 0.13 manifest reader drops them, losing the statement on reverse. |
| `compilation.warnings_summary` | An unknown build produces `unknown_genome_build` even without a species statement. An omitted key produces `missing_species` or `missing_genome_build`, except that a stated non-human species with no `genome_build` is refused (RM679). A 0.13 manifest reader refuses all three codes. Upgrade format first. |
| `SpeciesResult.source` | The four new members occur only in the function result. No file carries them. |
| `VariantRow.chrom` | A 0.13 reader refuses a row on a newly accepted contig, including dog `30` and cat `A1`. |

Read the taxon through `manifest.module_species`. At the manifest root, `species` is an integer
NCBI taxon id and `genome_build` names the assembly. Without a stated id, a missing or pre-0.14
compiler stamp means human even on an unfamiliar build. For later compiles an unlisted build
leaves the taxon unknown. Withhold a species-specific match in that case.

| Optional field | What an older reader does |
| --- | --- |
| `Compilation.diplotype_ambiguities` (RM266) | Present on every compile with `diplotypes.csv`, empty when nothing was found. A strict reader forbidding extra fields rejects it. The 0.13 format's `Compilation` ignores it and loses the groups on rewrite. The phase warnings do not change until RM669's open positions are loaded. |
| `Compilation.diplotype_pairs` (RM594) | A strict reader forbidding extra fields rejects it. The 0.13 format's `Compilation` ignores it and loses the counts on rewrite. Upgrade before relying on coverage. |
| `VerificationRecord.missing_ref_count` (RM592) | The 0.13 record forbids extra fields and rejects the new key in verification documents and manifests. Upgrade format before enriching. |

`VALID_ERROR_CODES` (RM378) is a new closed set left out of this table, by the pm's ruling (2026-12-24): no
manifest, spec or verification field binds it, since `errors_summary` is a compiler result field and a
refused compile writes no manifest; its members are in [COMPILER.md § Error
codes](COMPILER.md#error-codes-014-rm378), and a host that validates `errors_summary` keys reads the set
from the format it pins.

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

### New derived tables

| Table | Compiled file | Consumer action |
| --- | --- | --- |
| `gwas_summary_stats.csv` (RM609) | `gwas_summary_stats.parquet` | Include the file in integrity checks when present. Join by study and module variant, checking both alleles in order. Read each study's licence separately. |

Every manifest the 0.14 compiler writes includes `gwas_summary_stats`. Its value is `null` when
the module has no such table. The 0.13.0 reader ignores the key because `ModuleManifest` allows
extra keys. For a module without the table, RM609 changes neither the parquets nor `content_signature`.

### New authored table: open positions of a star allele (RM669)

| Table | Compiled file | Consumer action |
| --- | --- | --- |
| `haplotype_open_positions.csv` (`pgx.HaplotypeOpenPositionRow`) | `haplotype_open_positions.parquet` | Include the file in storage and integrity checks when present. A star-allele matcher reads it beside `haplotypes.parquet` (below). |

**The matcher's half.** A row says that at one position the named haplotype accepts any base in `allowed`,
or no call. A base outside `allowed` still rules the haplotype out. CPIC writes these positions as IUPAC
codes (53 positions in 21 haplotypes of five genes; CYP2C19 `*2` is open at rs12769205, rs58973490 and
rs3758581), and until 0.14 the drafter dropped them, so a matcher read each as the reference base. Match a
position as `haplotypes.parquet`'s rows are matched: by rsID, or by `chrom` and `start` (filled from
`resolution.csv` where the author gave an rsID only). `allowed` is plain bases, comma-separated, sorted; it never holds a code letter.

**A consumer that does not read the table keeps today's answer while the module's `haplotypes.csv` keeps
its rows.** Adding the table changes no cell of `haplotypes.csv`, and a position is never both defining and
open for one haplotype (the compiler refuses that). A module without the table is unchanged: the same
parquets and both digests.

**That does not hold for a module that deletes defining rows to take an open row** (RM694). The format
refuses a code letter, so some modules state CPIC's either-base as two `haplotypes.csv` lines for one
haplotype and position (CYP2C19 `*2` at rs3758581 as `A` and as `G`). To take CPIC's open row the author
deletes both lines (see *CPIC re-drafts* below), and `haplotypes.csv` then no longer names the position. A
consumer that does not read `haplotype_open_positions.parquet` reads the reference base there (`A` at
rs3758581) and rules a G/G `*2` carrier out, which it did not do before. Deleting a single defining line
changes that consumer's answer too. Publish such a module only once its consumers read the table.

**Older readers.** No closed vocabulary gains a member, and the undefined-haplotype warning reuses
`star_allele_undefined`. A 0.13 compiler ignores the file (an unknown file in a spec directory is
tolerated) and compiles the module without it, which is today's answer for a module whose `haplotypes.csv`
kept its rows (above). A 0.13 reader of a 0.14 artifact
sees one more parquet in `artifact.files`. `TABLE_KINDS`, `LEAD_PARQUETS`, `ARTIFACT_PARQUETS`,
`DRAFTABLE` and `MODULE_LOCUS_TABLES` each gain the table, so a directory carrying only it now counts as a
module by `LEAD_PARQUETS`, the rule `model_terms.csv` already follows. The CPIC drafter writes it, so a
re-draft of a CPIC module adds the file: a mirror keeping its own copy of the authored file names (S35) must
add it.

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `alphagenome_check.THRESHOLD_SIDES` | `above` | new set |
| `alphagenome_check.THRESHOLD_SIDES` | `below` | new set |
| `alphagenome_check.THRESHOLD_SIDES` | `straddles` | new set |
| `alphagenome_check.THRESHOLD_TIERS` | `snapshot` | new set |
| `alphagenome_check.THRESHOLD_TIERS` | `atlas` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `ebi_rest` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `just_prs_mirror` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM552) | `pgs_file` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `local_cache` | new set |
| `catalog_terms.SCORE_SOURCES` on `ScoreReport.source` (RM551) | `stored_table` | new set |
| `CACHE_LANES`, `lane_status` (RM551) | `pgs` | No local score lane. An empty lane counts as unavailable in `cache prepare` because only a binding can populate it. |
| `CACHE_LANES`, `lane_status` (RM607) | `gwas_catalog` | No GWAS Catalog lane. The lane is published (`just-dna-seq/gwas_catalog`, release `gwas_catalog_2026-11-19`), so `cache pull --only gwas_catalog` fetches it. |
| `gtex_eqtl.GTEX_EQTL_STATES` on `GtexEqtlAnswer.state` (RM555) | `significant` | new set |
| `gtex_eqtl.GTEX_EQTL_STATES` on `GtexEqtlAnswer.state` (RM555) | `tested_null` | new set |
| `gtex_eqtl.GTEX_EQTL_STATES` on `GtexEqtlAnswer.state` (RM555) | `untested` | new set |
| `CACHE_LANES`, `lane_status` (RM555) | `gtex_eqtl` | No eQTL lane. The lane is published (`just-dna-seq/gtex_eqtl`, release `gtex_v8`), so `cache pull --only gtex_eqtl` fetches it. |
| `download.VERIFY_CAUSES` | `another_release` | new set |
| `download.VERIFY_CAUSES` | `hub_unavailable` | new set |
| `download.VERIFY_CAUSES` | `local_unreadable` | new set |
| `download.VERIFY_CAUSES` | `no_pull_record` | new set |
| `download.VERIFY_CAUSES` | `release_rewritten` | new set |
| `download.VERIFY_CAUSES` | `unattested` | new set |
| `ensembl_species.SPECIES_LINK_OUTCOMES` on `SpeciesLink.outcome` (RM683) | `asked` | new set |
| `ensembl_species.SPECIES_LINK_OUTCOMES` on `SpeciesLink.outcome` (RM683) | `other_build` | new set |
| `ensembl_species.SPECIES_LINK_OUTCOMES` on `SpeciesLink.outcome` (RM683) | `not_asked` | new set |
| `ensembl_species.SPECIES_LINK_OUTCOMES` on `SpeciesLink.outcome` (RM683) | `unreachable` | new set |

### New public names and fields

| Name | Package | What it answers |
| --- | --- | --- |
| `EnrichmentResult.species_link`, `ensembl_species.SpeciesLink` (RM683) | enricher | What `enrich` did with an animal module's Ensembl species in place of the declined human links: `species`, `genome_build`, the `served` assembly (`None` when not asked) and `outcome`. Only `asked` wrote `resolution.csv`. `None` for a human module or when no rsID needed placing. `declined` is still set. |
| `ensembl_species.EnsemblSpeciesClient`, `EnsemblSpeciesError`, `EnsemblSpeciesUnavailable`, `EnsemblSpeciesRetired` (RM683) | enricher | Ensembl REST for one species on one assembly: `served_assembly()`, `variation(rsid)` (`None` is the answered absence), `variations(rsids)`, `placement(record)`, `place(rsid)`, `data_release()`. Catch `EnsemblSpeciesError`; the subclasses say could-not-ask and retired. |
| `ensembl_species.ENSEMBL_SPECIES`, `ensembl_species.ensembl_species(genome_build)`, `ServedAssembly`, `SpeciesPlacement` (RM683) | enricher | Taxon → Ensembl species for every non-human taxon in `ASSEMBLIES`; the served assembly as Ensembl names it; one record read for an assembly, with why each mapping placed nothing. |
| `enrich.species_placement.place_species_rsids`, `SPECIES_LINK` (RM683) | enricher | The pass `enrich` runs for an animal module; rows are written under `source=ensembl-rest`, `authority=ensembl`. |
| `pass_species.PASS_SPECIES`, `pass_species.require_species` (RM667) | enricher | Inspect coverage by pass name or check a spec directory with `require_species(spec_dir, pass_name=...)`. |
| `pass_species.SpeciesMismatch`, `pass_species.SpeciesDeclarationError` (RM667) | enricher | A host's `except ValueError` now catches a species refusal. Catch `SpeciesMismatch` first to report it separately. Unreadable YAML, an unknown top-level key in `module_spec.yaml` or an invalid taxon raises `SpeciesDeclarationError`, a subclass of `pass_species.EnrichmentError` (the same class as `enrich.EnrichmentError`). Neither calls for a retry. The CIViC and MITOMAP drafters now refuse a half-authored spec with flat top-level keys such as `name` and `version`, as `validate` and `compile` already did. |
| `EnrichmentResult.declined`, `SpeciesMismatch.declined`, `pass_species.SpeciesDecline` (RM667) | enricher | Read `pass_name`, `source` and `species` to see what the run declined. A fully resolved `enrich` result can still carry a decline. The field is `None` when the gate allowed the run. Both `enrich` and `enrich-and-compile` report a decline. For all modules, including human ones, `enrich` now prints `unresolved: N (examples)` with a capped list in place of the full list. |
| `ModuleSpecConfig.species`, `ModuleManifest.species` (RM652) | format | Optional NCBI taxon id, included in `integrity.content_signature` via `species=` only when stated and different from 9606. |
| `ModuleSpecConfig.species_name`, `ModuleManifest.species_name` | format | Optional display label for a stated taxon. Both models refuse a name `spelling.SPECIES_NAMES` gives to another taxon (RM679), so a `manifest.json` stating `species: 9615` with `species_name: Felis catus` raises `ValidationError` on read. No published module states a species. |
| `spelling.SPECIES_NAMES` (RM679) | format | Exact scientific names and NCBI synonyms by taxon id, for the six assembly taxa. Only an exact match is evidence; a name outside it passes. |
| `VariantRow.validate_chrom(v, genome_build=…)` (RM666) | format | Check and fold a variant contig against the specified build, or the union with `None`. |
| `spelling.ASSEMBLIES`, `Assembly`, `ASSEMBLY_CONTIGS` (RM666) | format | Taxon, contigs and report accession by exact assembly spelling, and the union of accepted contigs. |
| `Assembly.same_as`, `ASSEMBLIES["T2T-CHM13v2.0"]` (RM679) | format | `T2T-CHM13v2.0` is a known human build, stored as written; its `same_as` is `T2T-CHM13`, `None` elsewhere. Compare builds with `ASSEMBLIES[b].same_as or b` on known builds; never rewrite the stored spelling, which `content_signature` covers. `Assembly` gained a fourth field, so unpack it by name, not by position. |
| `manifest.compiler_release(stamp, *, allow_prerelease)` (RM652) | format | Parse the compiler stamp as a `Version`. Only species lookup accepts a pre-release as its release. Release comparisons still refuse it. |
| `compiler.load.surplus_cells(raw_row)` (RM652) | compiler | The nonblank cells beyond the header that make a row unsafe to interpret by column. |
| `manifest.module_species`, `SpeciesResult.species`, `SpeciesResult.source`, `VALID_SPECIES_SOURCES` | format | The stated taxon, the legacy human default, the assembly's taxon or an unknown answer, with its source. |
| `manifest.species_from_fields(*, species, genome_build, compiler_version)` (RM679) | format | The same answer as `module_species` from the three values a registry card holds. `module_species` calls it. |
| `restamp_for_build(variants, genome_build, *, species=None)` (RM679) | compiler | Pass the stated taxon so a non-human module's `non_grch38_variant_keys` omits the gnomAD/ClinVar advice. `load_spec_variants` passes it. |
| `Compilation.diplotype_ambiguities`, `manifest.DiplotypeAmbiguities`, `manifest.DiplotypeAmbiguityGroup`, `manifest.VALID_DIPLOTYPE_AMBIGUITY_KINDS` (RM266) | format | Per normalized gene, every group of diplotype pairs whose rows disagree and that an unphased genotype cannot separate, by `kind` (`phase`, `identical`, `open`), listed whole; `open_complete` says whether the `open` groups are. Withhold a call between the pairs of any group. Absent without `diplotypes.csv`. |
| `table_checks.OPEN_PAIR_LIMIT`, `table_checks.OPEN_POSITIONS_PHRASE` (RM266) | compiler | The 5,000-pair limit on one gene's `open` groups, and the phrase the `open` sentence of `diplotype_phase_ambiguous` carries. |
| `Compilation.diplotype_pairs`, `manifest.DiplotypeCounts` (RM594) | format | Per normalized gene, `total` distinct pairs and the subset `placeable` from the artifact alone. A caller reading REF from a VCF can place more. Absent without `diplotypes.csv`. |
| `VerificationRecord.missing_ref_count` (RM592) | format | Located rows stating no reference base. All missing gives the count beside `nothing_to_check`. Older records and unrequested checks give `None`. |
| `verification.ran(..., missing_ref_count=...)`, `verification.skipped(..., missing_ref_count=...)` (RM592) | enricher | Pass the count from `RefCheck` only for `reference_allele`. |
| `pgx.HaplotypeOpenPositionRow`, `pgx.ALLOWED_SEP` (RM669) | format | One position a haplotype leaves open, and the separator of its `allowed` bases. See the table above. |
| `alleles.IUPAC_BASES` (RM669) | format | The plain bases each IUPAC code stands for. Its keys are `IUPAC_AMBIGUITY_CODES`. |
| `table_checks.open_positions(rows)`, `table_checks.OpenSite` (`keys`, `allowed`, `ref`, `names(row)`), `table_checks.site_keys(row)`, `table_checks.open_position_conflict(opened, defining)`, `table_checks.HaplotypeKey` (RM669) | compiler | The one accessor for loaded open positions: `(gene, name)` → one `OpenSite` per position, its `keys` (`site_keys`: the rsID and the folded contig with `start`, each when stated) and its `allowed` bases as `keys.KeyAllele`. `OpenSite.names(row)` says whether a defining row names that position, by either half. The name is case-folded (`keys.key_text`). A row stating no gene sits under `None` and applies to that name in every gene; laying it over a gene's list is the caller's step. `open_position_conflict` is the compiler's refusal rule, which the CPIC drafter asks too. |
| `cpic.recommendation_score(row, gene)` (RM642) | enricher | The requested gene's activity score as trimmed text, or `None` for a missing or blank entry. |
| `ValidationResult.errors_summary`, `CompilationResult.errors_summary`, `ClosureResult.errors_summary` (RM378) | compiler | `errors` counted by code, summing to `len(errors)`, or empty for plain strings. Keys come from `VALID_ERROR_CODES`, or from `VALID_WARNING_CODES` for a warning `strict` raised to an error. Not in the manifest. |
| `findings.CodedError`, `findings.CodedRefusal`, `findings.restate_error`, `findings.error_code`, `findings.classify_errors`, `vocab.VALID_ERROR_CODES`, `vocab.RETIRED_ERROR_CODES` (RM378) | format | A coded error sentence (a `str`), a `ValueError` carrying one, the restating route, the code of either kind of coded sentence, and the summary derivation. The table is [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378). `pgs.scoring_digest` and `binning.validate_bins` now raise `CodedRefusal`, still a `ValueError`. |
| `ExpressionError.result` (RM665) | enricher | When a plan or query lacks an Atlas client, read the interval, cost estimates and warnings from this `ExpressionResult`. `planned` stays false. Other errors leave `result` at `None`. |
| `alphagenome_check.ThresholdSide` (RM658) | enricher | Frozen record of the positional `variant`, `side`, `tier`, snapshot `phred_lo` and `phred_hi`, and `phred` only for an Atlas answer. |
| `VariantImpactResult.sides` | enricher | One entry per scored ALT in module and placement order, empty without a threshold. The command prints the same answers after the counts. |
| `VariantImpactError.result` | enricher | Snapshot result on refinement cap refusal, otherwise `None`. |
| `check_variant_impact(declared_use=…)` (RM668) | enricher | Declares the Atlas use for this run. Defaults to `"unstated"`. Only `"non_commercial"` permits refinement. |
| `check_variant_impact(client_factory=…)` (RM668) | enricher | Called without arguments only for permitted online refinement within the cap when no `client` was supplied. Return a client or `None` for no client. Handle failures in the factory. A transport exception it raises propagates unchanged. |
| `alphagenome check --use` (RM668) | enricher | CLI spelling of `declared_use`. Pass `--use non-commercial` if it describes your use. The check saves no declaration. |
| `cpic_notation.draft_name_refusal(raw)` (RM625) | enricher | Why the name grammar withholds a spelling, or `None` if it passes. The drafter checks HLA nomenclature and collisions separately. |
| `producers.TABLES_AWAITING_A_PRODUCER` (RM609) | enricher | Empty again since the pass landed: `gwas_summary_stats.csv` now has its producer, `gwas-summary-stats`. |
| `gwas_sumstats.enrich_gwas_summary_stats(spec_dir, studies, …)`, `gwas_sumstats.SummaryStatsResult` (RM609) | enricher | The pass and what it reports: rows, the studies `read` (indexed or streamed) and `unread` with a reason, `found`, `unreadable`, `other_alleles`, `not_in_study`, `off_build`, `unplaced`, `withheld`, `p_value_underflows`, `bytes_read`. |
| `gwas-summary-stats SPEC --study GCST… [--strict] [--offline] [--use] [--max-stream-mb]` (RM609) | enricher | The command (`gwas_summary_stats_`). `--offline` is a no-op; `--strict` refuses, writing nothing, when a study cannot be read. |
| `gwas_sumstats.SummaryStatsClient` (`study`, `harmonised_files`, `read_bytes`, `read_range`, `iter_bytes`, `close`), `gwas_sumstats.StudyRecord` (RM609) | enricher | The client for the Catalog's study records and the FTP host's files. Inject one with `client=`. |
| `gwas_sumstats.SummaryStatsError`, `SummaryStatsUnavailable`, `SummaryStatsRetired`, `SummaryStatsMismatch`, `SummaryStatsStreamRefused` (RM609) | enricher | Around `enrich_gwas_summary_stats` catch the first only: the pass writes each unreadable study's cause into `unread` and raises none of the others, and a `strict` refusal is a plain `SummaryStatsError`. The others are what `SummaryStatsClient` raises: the second is could-not-ask, the third a 410 under it. |
| `gwas_sumstats.TabixIndex` (`parse`, `contig`, `chunks`), `gwas_sumstats.canonical_contig` (RM609) | enricher | A standard-library tabix reader; `X`/`23`, `Y`/`24` and `MT`/`M`/`25` are one contig. |
| `gwas_sumstats.study_terms(accession, terms_of_license)`, `gwas_sumstats.study_source(accession)` (RM609) | enricher | One study's `SourceTerms`, and its `gwas_catalog:<accession>` source. |
| `gwas_sumstats.SUMMARY_STATS_TABLE`, `SUMMARY_STATS_GENOME_BUILD`, `SUMMARY_STATS_LAYER`, `DEFAULT_MAX_STREAM_MB`, `DEFAULT_REQUEST_INTERVAL` (RM609) | enricher | The table, `GRCh38`, the `gwas_effect` licence layer, 1,000 MB and 0.5 s. |
| `licensing.record_table_sources(…, source_terms=)` (RM609) | enricher | Per-row terms for a table whose rows each name a work with its own licence. |
| `PASS_SPECIES["enrich_gwas_summary_stats"]` (RM609) | enricher | Human only. |
| `gwas.GwasSummaryStatRow` (RM609) | format | One harmonised study test, with its own orientation and optional statistics. |
| `gwas.GWAS_SUMMARY_STAT_FACT_FIELDS`, `integrity.gwas_summary_stat_signature(rows)` (RM609) | format | The facts and their order-independent hash, excluding the licence link. |
| `manifest.GwasSummaryStats`, `ModuleManifest.gwas_summary_stats` (RM609) | format | Optional summary with `signature`, `sources` and `row_count`. |
| `enrich.outcome.SpellableDeletion` (RM656) | enricher | A frozen record of `chrom`, `start`, symbolic `token`, spelled `ref` and `alt` at the stated anchor. |
| `EnrichmentResult.spellable_deletions` | enricher | Every distinct spelling behind this run's `symbolic_deletion_spellable` warning, including those beyond the log limit. |
| `EnrichmentResult.spellable_deletions_not_checked` | enricher | `unsupported` for a build without a reader, or `no_reference` when at least one candidate's window could not be read, the list then partial. `None` when every candidate was read. |
| `EnrichmentResult.unplaced_mirrored` (RM673) | enricher | The compiler's `unplaced_mirrored_genotype` finding for the proposed `resolution.csv`, its code kept, set in both modes before a strict refusal; `None` when no row is unplaced at a mirrored site. |
| `compiler.positional.unplaced_mirrored_genotypes(pharm_rows, resolution_rows, genome_build)` (RM673) | compiler | Previews the positional fill on copies and returns that same finding or `None`; `None` off GRCh38, where the compile skips the fill. |
| `RsidStatus.replayed` (RM633) | enricher | For this rsID, `True` means the answer store supplied the record and `False` means `esummary.fcgi` did. It is `None` if no batch completed or the client cannot say. Every completed batch still gives `live_asked=True`. |
| `EutilsClient.esummary_answers(db, ids)` (RM633) | enricher | Returns each record with its source. The original `esummary(db, ids)` still returns the records dictionary. |
| `SummaryAnswers` (RM633) | enricher | Frozen dataclass with two mappings keyed by UID. `SummaryAnswers.records` holds the summaries and `SummaryAnswers.replayed` holds the store, request or unknown result for each. |
| `gtex_eqtl.lookup_eqtl(reference, *, chrom, start, ref, alt, gene_id=None, tissue=None)` (RM555) | enricher | One placed GRCh38 allele → `GtexEqtlAnswer`: `state`, the significant rows, `tested_pairs` (a count, never a row per null), `effect_allele` (GTEx's ALT, the slope's allele) and `other_allele`. A swapped substitution finds the variant (a swapped indel does not: it is the mirrored event); a chrY PAR locus is asked at its X partner. Orient the slope by `effect_allele`. |
| `gtex_eqtl.GtexEqtlAnswer`, `gtex_eqtl.GtexEqtlEffect`, `gtex_eqtl.GTEX_EQTL_STATES` (RM555) | enricher | The answer, one significant pair (`gene_id, gene_symbol, tissue, slope, slope_se, pval_nominal`), and the three states. |
| `gtex_eqtl.GtexEqtlReferenceError` (RM555) | enricher | A lane that cannot be read: absent, incomplete, or a file whose row count differs from `release.json`. Never treat it as `untested`. |
| `gtex_eqtl_build.build_snapshot`, `GtexEqtlError`, `GtexEqtlUnavailable`, `GtexEqtlRetired`, `TESTED_SET_CHECK`, `gtex-eqtl build` (RM555) | enricher | Build the lane; the build refuses unless its recount reproduces GTEx's `num_var` for every gene and tissue. |
| `CACHE_LANES` entry `gtex_eqtl`, `locations.GTEX_EQTL_SUBDIR`, `GTEX_EQTL_CACHE_VAR`, `GTEX_EQTL_FILES`, `GTEX_EQTL_SIGNIFICANT`, `GTEX_EQTL_TESTED_GENES`, `GTEX_EQTL_TESTED_VARIANTS`, `GTEX_EQTL_TISSUES`, `GTEX_EQTL_WINDOW`, `default_gtex_eqtl_cache_dir`, `resolve_gtex_eqtl_reference`, `download.ensure_gtex_eqtl_snapshot`, `upload.DEFAULT_GTEX_EQTL_REPO_ID`, `licensing.GTEX_EQTL_TERMS` (RM555) | enricher | Locate, pull and license the lane. `$JUST_DNA_GTEX_EQTL_CACHE` overrides the path. |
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
| `CACHE_LANES` entry `gwas_catalog` (RM607) | enricher | One dated GWAS Catalog release: `data/associations.parquet` and `data/genomic-contexts.parquet` (`locations.GWAS_CATALOG_ASSOCIATIONS_FILE`, `GWAS_CATALOG_CONTEXTS_FILE`). `GWAS_CATALOG_SUBDIR`, `GWAS_CATALOG_CACHE_VAR`, `default_gwas_catalog_cache_dir`, `resolve_gwas_catalog_reference` locate it; `download.ensure_gwas_catalog_snapshot` pulls it from `upload.DEFAULT_GWAS_CATALOG_REPO_ID` (`just-dna-seq/gwas_catalog`). |
| `gwas_catalog.open_gwas_catalog`, `GwasCatalogLane`, `GwasCatalogLaneError`, `read_associations`, `read_gene_contexts`, `GenomicContext` (RM607) | enricher | The lane's reader. `None` is no lane; the error is a lane that cannot answer, never an empty answer. `GWAS_CATALOG_LANE`, `ASSOCIATION_COLUMNS`, `ASSOCIATIONS_SCHEMA`, `LINKED_RSID_COLUMN`, `ANCESTRAL_GROUPS_COLUMN`, `CONTEXT_COLUMNS` name the columns. |
| `gwas_catalog_build.build_snapshot`, `discover_release`, `download_gwas_catalog_file`, `GWAS_CATALOG_RELEASES_URL`, `GwasCatalogBuildError`, `GwasCatalogRetired`; `gwas-catalog-build` (RM607) | enricher | Build the lane from the newest release folder holding the experimental parquet, a pinned one (`--release`), or a local folder (`--source`). |
| `GwasResult.skipped_reason` (RM607) | enricher | Why an offline run asked nobody: no lane, or one that cannot answer. `None` when `skipped_offline` is false. |
| `draft-gwas`, `gwas_draft.draft_from_gwas`, `GwasDraftResult`, `GwasDraftError`, `DEFAULT_MAX_VARIANTS` (RM608) | enricher | Start a module from `--gene` or `--trait` off the `gwas_catalog` lane: `variants.csv` stubs (`rsid`, `gene`, placeholders in `genotype`, `state`, `conclusion`), then the `gwas` pass over their rsIDs. Over `--max-variants` (200) it raises with the count and writes nothing. `GwasDraftResult.drawn` names the reading behind each rsID (`READING_INSIDE`, `READING_FLANK`, `READING_TRAIT`); `effects_error` is a pass failure after the stubs committed. |
| `gwas_catalog.read_rsid_contexts`, `read_association_links`, `read_trait_association_links`; `enrich_gwas(gwas_catalog_cache=…)` (RM608) | enricher | The drafter reads RM607's lane through these and nothing else: contexts by rsID, and every link row (bare-position links included) of each association an rsID links or that names an ontology id exactly. `gwas_catalog_cache` names the lane an offline pass reads, so `draft-gwas --lane` reaches it; online or beside an injected client it raises `GwasError`. |
| `enrich_gwas(rsids=…)` (RM608) | enricher | Ask for exactly these rsIDs and read no authored table, so a module holding stubs can be enriched. Each rsID is its own `variant_key`; an empty list asks for nothing; a value that is not an rsID raises `GwasError`. Omitted, the pass reads the module as before. |
| `DRAFT_PROVIDERS["gwas_catalog"]` (RM608) | enricher | A `variants.csv` provider matched on `rsid` alone. A registry walk over `variants.csv` providers now meets one that never states `state`. |
| `DEFAULT_SUPPLEMENT_MAX_BYTES`, `enrich_literature(supplement_max_bytes=…)`, `--supplement-max-bytes` | enricher | RM496. Per-article limit on downloads and uncompressed files, 100 MB by default. |
| `EuropePmcClient.download_supplement` | enricher | RM496. Read a bounded Europe PMC archive or listed preprint file. |
| `LiteratureResult.unread_supplements` | enricher | RM496. Unread files grouped by citation and reason. |
| `enrich_literature(rederive=True)`, `literature --rederive` | enricher | RM496. Repeat pinned quote searches. |
| `draft_pharm_variants(ensembl_cache=…)`, `draft-clinpgx --ensembl-cache PATH` (RM533) | enricher | Select a local GRCh38 Ensembl directory or `.duckdb` for deletion spellings. Omit it to use the usual cache lookup. |
| `draft_pharm_variants(clinvar_cache=…)`, `draft-clinpgx --clinvar-cache PATH` (RM533) | enricher | Select a local ClinVar snapshot for mirrored deletions. Omit it to use the usual cache lookup. |
| `draft_pharm_variants(clinvar_gkm_cache=…)`, `draft-clinpgx --clinvar-gkm-cache PATH` (RM533) | enricher | Select a local ClinVar-GKM indel snapshot for mirrored deletions. Omit it to use the usual cache lookup. |

### Behaviour changes since the first 0.14 build

| Call | Behaviour |
| --- | --- |
| `enrich`, `enrich-and-compile` on an animal module (RM683) | On the assembly Ensembl serves for its species, the rsIDs are now placed and `resolution.csv` written; the CLI prints `Ensembl <species>: asked …` and the write in place of `resolution unchanged`. On an older build the run declines it by name and writes nothing; under `--offline` the rsIDs are reported as nobody-asked. The compiler's fill is still GRCh38-bound and does not apply these rows. |
| `enrich` (RM574) | No longer takes `max_frequency_terms`. Pass it to `enrich_frequencies`. On `enrich-and-compile`, `--max-frequency-terms` requires `--frequencies`. The pass checks the newly committed rows and leaves enrichment intact on refusal. |
| `enrich(download=False)`, `prepare_catalog_terms(download=False)` (RM551) | For bound scores this withholds only the Hub mirror. EBI can still supply scores and licences. Use `offline=True` to ask neither service. |
| `gwas --offline`, `enrich_gwas(offline=True)` (RM607) | Was a no-op with a warning. Now reads the `gwas_catalog` lane and writes rows labelled with its release, or skips with `skipped_reason` when no lane can answer. Online runs are unchanged: they ask the live Catalog and never read the lane. |
| `enrich` on a module stating a non-human species and binding a PGS score (RM685) | The PGS Catalog step now runs only after the species decision lets the run through, so a declined run asks neither the Catalog nor its Hub mirror and reads neither `pgs.csv` nor `catalog_score_terms.csv`. On an allowed run an invalid `resolution.csv` refuses before the Catalog is asked. No field, printed line or manifest change. |
| `enrich`'s `fully_resolved` line and `compile`'s `(over N variant row(s))` line (RM684) | After a species decline the flag keeps its value and says what it rests on: `fully_resolved: True (nothing needed resolving: no subject lacked an authored position; sources declined for species 9615)`, or `fully_resolved: False (left unresolved: sources declined for species 9615)`. A run the species gate allowed prints the flag bare. `compile` appends `, every position authored, so nothing needed resolving` inside the parenthesis when no resolution table and no `--ensembl-cache` filled a position. A grep for `fully_resolved: True` or `(over N variant row(s)` still matches. |
| The literature pass's supplement search on a preprint (RM671) | A preprint's PDF supplement is read from the address Europe PMC's file listing gives, when that is https on a Europe PMC host, where a request by name was refused with a 403 and the file left `could not fetch`. One supplement download, its retries included, stops at `EuropePmcClient.supplement_seconds` (300 s by default) and the file is reported unread as `time limit`. |

### Changed diagnostics for RM652 and RM666

| Earlier text | Replacement |
| --- | --- |
| `variants.csv: chrom must be one of 1-22, X, Y, MT, got: '30'` | `variants.csv line 2 [chrom]: Value error, chrom must be one of 1-22, X, Y, MT, got: 'chr30'` followed by the prefix, primary assembly and applicable build diagnosis. Each row quotes its own spelling. A filled coordinate retains the `variants.csv:` prefix and gains the same diagnosis, then ``The contig was filled by resolution.csv (e.g. rs…)``, naming up to five subjects placed there, and the remedy, re-deriving `resolution.csv` for the module's build. |
| `variants.csv: chrom must be a contig of 'ARS-UCD2.0', got: '30'` | `variants.csv line 2 [chrom]: Value error, chrom must be a contig of 'ARS-UCD2.0', got: '30'` |
| `chrom must be one of the known assembly contigs, got: '39'` | `chrom must be one of 1-22, X, Y, MT, got: '39'. A non-human module may also use the contigs of its genome_build.` The prefix and primary assembly advice follows. |
| `module_spec.yaml: missing species. Add 'species: 9606' or the NCBI taxon id for your organism.` on GRCh37 | `module_spec.yaml: missing species. Add 'species: 9606' or the NCBI taxon id for your organism. If the module was closed, run 'close' again after the edit. A module published before 0.14 needs no edit because it already reads as human.` Known non-human builds use their own taxon id and end after `run 'close' again after the edit.` |
| On an unknown build, `missing species. Add 'species: 9606' or the NCBI taxon id for your organism.` and later `module_spec.yaml: missing species. Add the NCBI taxon id of your organism.` | `module_spec.yaml: missing species. Add the NCBI taxon id of your organism. If the module was closed, run 'close' again after the edit.` |
| `Known spellings (15): e.g. … (+12 more)` | `Known spellings (15):` followed by every name, preceded by `did you mean 'GRCh38'?` for a case match such as `grch38`. |
| `version must be MAJOR.MINOR.PATCH, got: '(marketplace-server)'` | `a compiler version stamp must end in MAJOR.MINOR.PATCH` with the entire stamp after `got:`. |
| `whether this locus is diploid could not be decided. Outside PAR1/PAR2 …` on a non-human Y | `whether two alleles are valid here could not be decided.` Human advice stays unchanged. |

### Changed diagnostics for RM679

| Earlier text | Replacement |
| --- | --- |
| A stated non-human species with no `genome_build`: `species 9615 disagrees with genome_build 'GRCh38'`, a `chrom` refusal per row on a contig humans lack, and `missing genome_build. Add 'genome_build: GRCh38'` | One error, `module_spec.yaml: the module states species 9615 and no genome_build. The default is human GRCh38. State the assembly in genome_build. Known assemblies (3): CanFam3.1, ROS_Cfam_1.0, UU_Cfam_GSD_1.0.` No `missing_genome_build` beside it. Human and unstated species keep the warning. |
| A refused `module_spec.yaml`: the rows were loaded on GRCh38 whatever the file stated, so a dog module also drew a `chrom` refusal per row on a dog contig | The rows are loaded on the build and taxon the file states, for any species: a dog module gets the refusal alone, and a module stating a build other than GRCh38 now also draws that build's `non_grch38_variant_keys` beside the refusal. A stated non-human species with no `genome_build` adds the missing-build error. |
| `non_grch38_variant_keys`: `N variant(s)` counted rows whose key changed on re-stamping | `N` counts every coordinate-keyed row, so a human GRCh37 module with an indel or a row on a contig without a VRS id may report a higher number, or the warning where it had none. For a stated non-human species the closing `Publish GRCh38 coordinates …` sentence is omitted. |
| `population_without_ancestry` on a stated non-human species | Not emitted. The 1000 Genomes codes describe human cohorts. |

### Behaviour changes

**Behaviour change (RM666): a 0.13 module on a known non-human build can now be refused.** In 0.13
every `genome_build` accepted the 25 human contigs (`1`-`22`, `X`, `Y`, `MT`). 0.14 holds each
`variants.csv` row's `chrom` to its build's own contigs (`VariantRow.validate_chrom(v, genome_build=…)`),
in `validate` and `compile`, in both modes. The check turns on `genome_build`, not on `species`. A
module stating one of the builds below with a row on a contig that assembly lacks validated and
compiled under 0.13, `strict` included. Under 0.14 it is refused as `contig_not_in_build`, with
`chrom must be a contig of '<build>', got: '<cell>'`. Such a row names a chromosome the assembly does
not have. Human builds, and every build spelled other than exactly as below (`canfam3.1` included),
keep the 25 contigs and lose none.

| `genome_build` | Human contigs it lacks |
| --- | --- |
| `UU_Cfam_GSD_1.0`, `CanFam3.1` (dog); `ARS-UCD1.2`, `UMD3.1` (cattle); `EquCab3.0`, `EquCab2.0` (horse) | `Y` |
| `F.catus_Fca126_mat1.0`, `Felis_catus_9.0` (cat) | `1`-`22`, `Y` |
| `GRCm39`, `GRCm38` (mouse) | `20`, `21`, `22` |
| `ROS_Cfam_1.0` (dog), `ARS-UCD2.0` (cattle) | none |

The table is `VALID_CHROMOSOMES - ASSEMBLIES[build].contigs` at this release. Reading such a 0.13
artifact still works, and `module_species` reads it as human (`pre_0_14_default`); recompiling it is
what refuses. The refusal is legal under Principle 3 because no existing module is hit: the pm
measured on 2026-12-25 that all 664 module versions the registry and polygon list, and the 15
manifests in `just-dna-seq/annotators`, are GRCh38.

- **RM642.** `CpicRecommendation.activity_score` narrows to `str | None`. The live client now returns
  the requested gene's score, as the snapshot client already did. Read the field directly and remove
  any lookup by gene on the returned value.

**just-dna-registry** can read each scored allele's side and tier from `VariantImpactResult.sides`
for `/check?variant_impact=`. Keep `straddles` unknown. Verification counts still use authored labels.

**Behaviour change (RM668).** On `/check?variant_impact=`, **just-dna-registry** should pass
the caller's declaration as `declared_use`. Pass `"non_commercial"` only when declared.
Handle `licensing.LicenseRefusal` for commercial use. With no declaration and intervals that
straddle the threshold, an online run now records `skipped`/`not_permitted` in `verification.json`
where 0.13 recorded `ran`. The local comparison still runs in full. Each such allele stays
`straddles` at tier `snapshot` with reason `not_permitted`.

With no explicit use from `--use` or `declared_use`, both Atlas passes now read the
`alphagenome_atlas` declaration that expression records at `expression_effect` before falling
back to `annotation`, so the check can refine on a recorded non-commercial use (RM672).

### CPIC re-drafts (RM625)

**RM669.** A CPIC draft now writes `haplotype_open_positions.csv` where it used to report "N defining
allele(s) skipped — CPIC records an IUPAC ambiguity code". That warning is gone; the rows are in the new
table, and `--allele` filters it with the other three. Re-drafting a module drafted before 0.14 appends the
open positions and changes no existing row. Where a curated `haplotypes.csv` already defines the haplotype by one
base at such a position (the `cyp2c19_star_alleles` example's `*2` holds rs12769205 and rs3758581 as `G`),
the draft withholds that open row and names it ("open position(s) withheld"), since the compiler refuses a
position both defining and open: delete the concrete row (both rows, where the module states the position
as one line per base) and re-draft to take CPIC's statement. Publish the module re-drafted that way only
once its consumers read `haplotype_open_positions`: after the deletion `haplotypes.csv` no longer names the
position, so a consumer that does not read the table reads the reference base there. For a module that
stated `*2` at rs3758581 as both `A` and `G`, that consumer then rules a G/G carrier out (RM694).

Re-running `draft --gene G6PD` or `draft --gene CFTR` can append allele functions, defining
variants and diplotypes for plain names. Match on the spelling without whitespace, including
`B(reference)` and `ivacaftornon-responsiveCFTRsequence`. Existing rows stay in place.
Comma-separated aliases remain out. Draft warnings now count skips by reason across the three
tables. These are enricher messages and add no manifest warning code.

On `cpic_snapshot_b0ffd4c6f010`, a re-draft appends `allele_function.csv` rows for HLA-A
(`*31:01`) and HLA-B (`*15:02`, `*57:01`, `*58:01`). Only `gene` and `allele` are filled.
Positive and negative calls still lack a second allele.

For consumers matching warning text, each line now gives nonzero counts followed by
`skipped —`, the reason and a few quoted examples.

| Retired text | What to look for now |
| --- | --- |
| “is not a star-allele string or an HGVS-named allele this drafter can write” | Plain names are written. For skips, match the specific reason, such as `skipped — a comma separates aliases` or `skipped — the model requires IPD-IMGT/HLA nomenclature (RM334)`. |
| “name alleles that are neither star strings nor HGVS names … (legacy or alias names)” | Pairs of writable names are drafted. An alias list gives `skipped — a comma separates aliases, and writing & would claim an HGVS compound`. |
| “carry copy-number notation and were skipped — CPIC writes `x≥3`” | `skipped — copy-number notation (≥) has no defining nucleotide event` |
| “name one allele rather than a pair … haploid gene” | `skipped — one call, not a pair for diplotypes.csv` |

### Re-drafting a ClinPGx module (RM533)

Recompiling an existing module keeps its `content_signature`. Re-drafting changes it
when it appends rows. ClinPGx must state the bases and a single local GRCh38 Ensembl
deletion must match. At a mirrored site, the drafter also requires that the deletion's
locus is `same_event` and the mirrored insertion's locus is not (RM536). With `clinpgx_2026-08-05` and
`ensembl-variation-2026_07_13-vep116.0`, 114 candidate rows span 27 rsIDs. With
`clinvar_2026-12-08` and `clinvar_gkm_2026-11-29`, four of the 13 mirrored sites pass,
bringing the total to **82 new carrier rows at 18 rsIDs**. At CFTR F508del, the seven `CTT/CTT`
rows stay as written alongside fourteen new carrier rows spelling `A/ATCT` or `A/A`.

Run `enrich` with the same witness lanes before compiling. It records their releases
at the `resolution` layer. The draft credits ClinPGx and Ensembl for cell content.
**Compare `ref` as well as the genotype** at the resolved position. An unplaced carrier
row in `pharm_variants.parquet` has no `chrom`, `start` or `ref`. No column marks a carrier.
**Never match an unplaced carrier row on rsID and genotype.** Matching one that way
can report a non-carrier as homozygous for the deletion.
F508del's `A/ATCT` fits both `7:117559590 ATCT>A` and the duplication `A>ATCT`. At
rs3832043, `A/A` spells both `del/del` on `2:233671807 AT>A` and homozygous reference
on the insertion `A>AT`. The snapshots above leave this deletion unplaced.

When the genotype spelling differs, `clinpgx check` uses the single level of a cited
annotation containing a `del` allele. A stale carrier level can now fail `strict`.
Uncited rows still need a matching genotype.

### Registry comparison text

For `dbsnp_history`, read `KEY_COMPARES` for `merged.rs` and `unsupported.rs` (RM647). Both use the
following `KeyCompare.described` wire text, compared byte for byte. The lane stays outside `REMOTE_LANES`.

``as an rsID's number (`RS334` and `334` are 334)``

### Corrected derivations

A re-derive or a re-run writes another value where 0.13 wrote one we no longer stand behind (Principle 3).

`gwas_effects.csv` (RM607): `trait_efo_id` and `trait` of a multi-trait association are now sorted by EFO id,
the label kept with its id, on both the online and the offline route. A table written before 0.14 with such a row
can change `gwas_effect_signature` on a fresh run; a merge keeps the old rows, so delete the file and re-run.

A non-variant `chrom` cell spelled `chr23`–`chr38` or in cat style (`chrA1`, `a1`) now stores
the folded member and can change `content_signature`, though no module in `reference_examples/`
or `assets/` contains such a cell (RM666).

The reference examples were re-verified online for RM652 (live `rsid_status`, ClinVar
`clinvar_2026-12-08`, `placement_witness` naming `clinvar+clinvar_gkm`). That moves the `artifact.digest` of 18 of
the 25 examples and no `content_signature`; no code change moves a byte. The same 18 now carry a
`dataset_currency` finding, so `validate` and `compile` print one more warning line on them.

### 0.14.1, the first patch (2026-12-25)

Published as 0.14.1 on 2026-12-25, tag `v0.14.1` on `e3c083e9`.

All three packages move to 0.14.1. Format moves only because its release record gained this release's entry, and the
enricher only to carry the compiler floor; no closed member is new and no public name is added, so no reader breaks.
What a consumer may see:

- **RM678 (S261), compiler:** `validate` prints one info line, and `compile` logs it at INFO, naming every file directly
  in the spec root or `derived/` that is neither read nor carried into the artifact, hidden files left out:
  `Files not carried into the artifact and not uploaded (2): heritability.csv, notes.md`. The files still stay local,
  as before. The `compile` command prints no INFO line, so at a terminal the line is read from `validate`. Warnings,
  the manifest and every digest are unchanged; a consumer reading `ValidationResult.info` gains one entry on such a
  spec.

`RELEASE_RECORDS["0.14.1"]` is a measured zero: 26 reference modules compiled under 0.14.0 and 0.14.1 moved on no
axis, so for a 0.14.0 stamp `needs_recompile(stamp, "0.14.1")` reports nothing moved; an older stamp gets 0.14.0's
moved axes, as before. `DERIVATION_RECORDS["0.14.1"]` corrects no
derivation, so `needs_rederive("0.14.0", "0.14.1", table)` is `False` for every table. § 4's known issues stand; RM700
was added there after 0.14.0 was published and is not fixed by this patch.

### 0.14.2, the second patch (2026-12-25)

Cut on 2026-12-25 on `main`, published to PyPI on 2026-12-25, tag `v0.14.2`.

All three packages move to 0.14.2. Format moves only because its release record gained this release's entry. No
closed member is new and no public name is added, so no reader breaks. What a consumer may see:

- **RM643, enricher:** the placement check behind `resolution.csv` no longer keys a missing position as VCF position
  0, or a missing chromosome or allele as the text `None`, so such a row can no longer take another locus's witness
  verdict. The key now also folds chromosome aliases and allele case, so a second spelling of a disputed locus is
  withheld like the first. The columns are unchanged. `DERIVATION_RECORDS["0.14.2"]` records this as a correction, so
  `needs_rederive("0.14.1", "0.14.2", "resolution.csv")` is `True`.
- **RM712, enricher:** `clinpgx check` compares the two alleles of a genotype whole, so `CTC/TTT` no longer takes the
  level published for `CTT/CTT`. ClinPGx's two-base `CT` still matches `C/T`. A longer concatenation, such as the
  single `CCCCCCC` allele at MT-RNR1 `rs1556422499`, gives no direct match and is counted by the existing warning
  (RM725 tracks that allele). Re-run `clinpgx check` to refresh a recorded comparison; the authored tables are
  unchanged.
- **RM720, enricher:** the `mitomap miss` warning on a rated indel miss says both sides are left-aligned against rCRS
  and that the miss is either absent from the ClinVar snapshot or a spelling left-alignment cannot reconcile. A
  `mitomap draft` note is qualified the same way for a lane built by 0.7.3 or later. A consumer grepping the old
  sentence ("neither side is left-aligned here") must change it.
- **RM644, enricher:** `atlas generate` and the wheel build write type stubs beside the Atlas bindings, and strict mypy
  now checks the generated package. A checkout that still holds bindings generated before 0.14.2 must run
  `just-dna-enricher atlas generate` again before type checking; a wheel user needs nothing. The `[atlas]` extra and
  the requests on the wire are unchanged. The local service-stub generator it adds is RM726.
- **RM681 (S265), reference examples and compiler:** two new examples, `reference_examples/metaprs_cad_override` (a
  bound PGS002262 with one replaced coefficient, so `catalog_identical` is false while the Catalog `scoring_digest`
  holds) and `reference_examples/rs334_dosage` (`score_references.parquet` with a mean, SD and two quantiles from
  recorded gnomAD v4.1 counts). A consumer compiles them from the `v0.14.2` tag with the matching compiler; no release
  asset carries them. The compiler's `validate` no longer also warns `meta_selector_matches_nothing` for a `meta.csv`
  selector over `model_terms.csv` when a row of that table was refused.

`RELEASE_RECORDS["0.14.2"]` is a measured zero: 28 reference modules compiled under 0.14.1 and 0.14.2 moved on no
axis, so `needs_recompile(stamp, "0.14.2")` reports nothing moved. § 4's known issues stand; none is fixed by this
patch.

### 0.14.3, the third patch (2026-12-26)

Cut on 2026-12-26 on `main`; published on 2026-12-26, tag `v0.14.3` on d7e6b036.

The enricher alone moves to 0.14.3; format and compiler stay at 0.14.2, so no `RELEASE_RECORDS` entry is written and
nothing compiles differently. No closed member is new and no public name is added, so no reader breaks. What a
consumer may see:

- **RM725, enricher:** `clinpgx check` reads an unseparated nucleotide call as one allele on `MT`, and on `Y` where the
  module's build places the row outside both PARs, so the single `CCCCCCC` allele at MT-RNR1 `rs1556422499` that
  0.14.2 left unmatched now matches. On `X`, on a diploid contig and on a row with no resolved locus the check reads as
  in 0.14.2: `CT` is `C/T`, a longer call stays unsplit and unmatched. Re-run `clinpgx check` to refresh a recorded
  comparison; the authored tables are unchanged.
- **RM726, enricher:** `atlas generate` and the wheel build write the Atlas message and service stubs with
  `mypy-protobuf`, so a nested RPC message no longer stops the build. A build from the sdist now needs `mypy-protobuf`
  among its build requirements (fetched by the build frontend); a wheel user needs nothing. The `[atlas]` extra and the
  requests on the wire are unchanged.
- **S280, enricher:** the GWAS Catalog builder passes `empty_as_null=True` to polars' `explode`, so a build on polars
  1.x no longer prints a DeprecationWarning. The built tables are unchanged.

`DERIVATION_RECORDS["0.14.3"]` is examined and empty, so `needs_rederive("0.14.2", "0.14.3", table)` is `False` for
every table. § 4's known issues stand.

### 0.14.4, the fourth patch (2026-12-27)

Cut on 2026-12-27 on `main`; published on 2026-12-27, tag `v0.14.4` on 7d41e73b.

All three packages move to 0.14.4, one number per cut: format for RM732's field description, the compiler for RM729,
the enricher for RM730. No closed member is new and no public name is added, so no reader breaks. What a consumer may
see:

- **RM729, compiler:** `validate` and `compile` report the enricher's `draft_rows.csv`, at the spec root or under
  `derived/`, on an info line of its own that opens "Kept beside the spec, never carried (the enricher's draft record)".
  The count on "Files not carried into the artifact and not uploaded" no longer includes it. A host that grepped that
  count sees one fewer file on a drafted module; nothing is carried or uploaded that was not before.
- **RM730, enricher:** an authored `<DEL:n>` with its rsID now reads `authored_event=same_event` in `resolution.csv`
  when the rsID's spelled-out deletion has that length at the authored anchor (a reference read may confirm another
  anchor inside a repeat), so `compile --strict` no longer refuses it. A missing or different length still reads
  `undecided`. Run `enrich --rederive` to refresh a verdict 0.14.3 wrote; the authored token survives the round trip.
- **RM732 part 1, format:** an empty `ancestry` on a `score_references.csv` row is described as "the reference
  population is not stated as one superpopulation": a pooled cohort and an unstated one read alike, and neither matches
  a sample's ancestry. No validation changes; telling the two apart is RM732's part 2, placed in 0.16.

`DERIVATION_RECORDS["0.14.4"]` corrects `resolution.csv` for RM730, so `needs_rederive("0.14.3", "0.14.4",
"resolution.csv")` is `True` and every other table `False`. `RELEASE_RECORDS["0.14.4"]` is a measured zero
against 0.14.2: 28 reference modules compile byte for byte the same. § 4's known issues stand.

## 2. Per-consumer check / change lists

### Module authors and compiler operators (including just-module-creator)

If you add `species` to a closed module, run `just-dna-compiler close <spec-dir>` again
after the edit. A human module published before 0.14 already reads as human and needs no edit.

### just-dna-registry (spec storage, catalog, serving)

Modules published before 0.14 read as human whatever their build. Human modules need no edit.
If an author adds `species` to a closed module, ask them to run `close` again after the edit.

A host grading a spec can key on `errors_summary` instead of an error's wording (RM378, S129, S213). The
three published phrases keep working and carry `unresolved_positions`, `genome_build_disagreement` and
`catalog_terms_missing`. A host validating the keys reads `VALID_ERROR_CODES` from the format it pins,
plus `VALID_WARNING_CODES` for a warning `strict` raised to an error. A contig some build names and the
module's build lacks is `contig_not_in_build` whether the author wrote it or `resolution.csv` filled it;
an authored contig no build names, or a scaffold both builds carry, stays `row_rejected`. Filled, a
contig no build names (a GRCh38 alt or patch locus in a `resolution.csv` written before 0.8.1) is not
refused, as under 0.13.1; this check adds and drops no rows (the two dogfood modules affected compile
to 0.13.1's `artifact.digest`).

## 3. Per-consumer check / change lists for the supplement search (RM496)

- **just-dna-registry and just-dna-lite**. Upgrade format before accepting `literature.csv`
  rows carrying `quote_source=supplement` (RM496). Use `LiteratureRow.quotes_checked()`
  for coverage. The new value means the body and every file were searched.
- **just-dna-pipelines**. Install `just-dna-enricher[supplements]` where the literature pass runs.
  Pass `supplement_max_bytes` to raise the per-article limit and show the unread-file report.
- **just-module-creator and just-dna-curation**. Accept the new source when displaying quote
  checks. A flagged `fulltext` miss remains unchecked. Rerun with `--rederive` after supplying
  missing readers or increasing the cap.

## 4. Known issues

**The `gtex_eqtl` lane's size is inferred (RM555).** The lane is published (`just-dna-seq/gtex_eqtl`, release
`gtex_v8`, signed off by the pm on 2026-12-24), so `cache pull --only gtex_eqtl` fetches it. Its `approx_mb` (1,070)
was inferred from one tissue; the published build is about 900 MB.

**A mirrored indel can match one summary-statistics line both ways (RM695).** The `gwas-summary-stats` pass accepts a
study line in either allele order, indels included, so a module holding a deletion and the mirrored insertion at one
anchor gets the same line for both. No such common pair was found in GTEx v8's 762,535 indels, so a real module is
unlikely to meet it. Until 0.15 swaps only alleles of equal length, read a `found` indel row against its
`effect_allele` and `other_allele` before trusting the event.

**A recorded `resolution.csv` row counts as placed whatever its build (RM699).** The species placement pass treats any
recorded row for a variant as covered, so a GRCh38 row left from a run made before the module stated its species keeps
the pass from asking Ensembl's animal species. Run `enrich --rederive` after stating `species:` on a module that was
enriched before.

**An animal substitution is placed without its reference base read (RM700).** The species placement pass reads a base
from Ensembl's sequence endpoint only to anchor an insertion or a deletion. A single-base substitution is written with
the reference taken from Ensembl's own allele string, never compared with the assembly, although RM683 was sized to
check it and to write no row on a mismatch. That allele string is the assembly's reference by construction, so a wrong
`ref` needs a mapping Ensembl itself got wrong, and none has been seen. Until 0.15 reads one base per substitution and
withholds the row on a mismatch, check a placed animal SNV's `ref` against the assembly where it matters.

**A ClinPGx check can pass a genotype the deletion cannot produce (RM703).** For a row citing a deletion annotation,
`clinpgx check` takes the annotation's evidence level for any authored genotype spelling, where 0.13 reported a spelling
ClinPGx never published as `unmatched`. It reaches only rows citing a deletion annotation (42 rsIDs). Check such a row's
genotype against the annotation's own records.

**`draft-gwas --include-flank` writes the nearest gene into `gene` (RM704).** A stub drafted for a variant outside every
gene carries the nearest gene in `variants.csv`'s `gene` cell, the same cell an in-gene stub fills, and the run's notes
are not kept. Review the `gene` cell of stubs drafted with `--include-flank`.

**An animal module that states no species gets human facts from the gene-symbol passes (0.14 review S1).**
A module whose `genome_build` is a dog, cat, cattle, horse or mouse assembly but which has no `species:`
line is not refused. `gene-metrics`, `dosage`, `gene-validity`, `check-identifiers`, `strchive-validity`,
`ld-pairs`, `gwas` and the other human-only passes still look its genes up by symbol in human sources
and write human rows. Each pass now warns once, naming the build and its taxon, and says which line to
add. State the species, as in `species: 9615`; the human passes then refuse the module. 0.15 will
refuse such a module until it states its species.


**An unplaced carrier can pass strict compilation (RM673).** At a mirrored site a
carrier row stays placed only while `resolution.csv` records `same_event` on the
deletion locus and the mirrored insertion locus lacks that verdict. An `enrich` run
without the witness lanes, or after a witness release drops the supporting record,
can leave the row unplaced. The authored row remains. `compile --strict` still passes
and now reports `unplaced_mirrored_genotype` in the manifest alongside “have no chrom+start”.
Check this code before matching RM533 rows by rsID and genotype. A non-carrier can match
a homozygous deletion. Run `enrich --strict --rederive` with the witness lanes. If the row
still lacks a placement, [identify the event or remove the row](ENRICHER.md).
Without a prior `enrich` run there is no `resolution.csv` to judge, so only “have no chrom+start”
is reported for these rows — run `enrich` with the witness lanes before compiling.

**The verdict covers the whole locus (RM674).** At rs746071566 both witnesses above
hold the deletion and its mirror. Neither holds the second ALT at the insertion locus,
so that locus is `unplaced` and the drafter accepts the deletion.

**A `diplotype_ambiguities` group can list pairs that differ only in `conclusion` (0.14 review C2).**
Two pairs count as disagreeing when their rows differ in `conclusion`, `phenotype`, `direction` or
`clin_sig`, and a CPIC draft writes the pair's own name into `conclusion` (`CYP2C19 *1/*2: Intermediate
Metabolizer`). So a group of any kind (`phase`, `identical`, `open`) can join pairs whose `phenotype`,
`direction` and `clin_sig` agree. Until
this is fixed in 0.15, a consumer compares `phenotype`, `direction` and `clin_sig` across a group's pairs
before withholding a call on it. The fault only withholds too often: it never produces a wrong call.

## 5. What changed since the preview

The preview was [PREVIEW_0_14.md](PREVIEW_0_14.md), sent on 2026-12-24 at 99eb40de with the install commits 20068926
(`0.14`), 242dc246 (`build/014-rm652`) and 29e8eb90 (`build/014-rm667`). The release differs from it, item by item:

- **The version.** All three packages are 0.14.0, so the preview's § 2.5 no longer holds: a module compiled by 0.14
  that states no species reads by its build (`genome_build`) or as `unknown`, never as `pre_0_14_default`.
- **Not built at the preview, built now:** the `gtex_eqtl` lane and `lookup_eqtl` (RM555, published as
  `just-dna-seq/gtex_eqtl`, release `gtex_v8`); the offline `gwas_catalog` lane behind `gwas --offline` (RM607);
  `draft-gwas --gene/--trait` (RM608); `haplotype_open_positions.csv` (RM669); `Compilation.diplotype_ambiguities`
  (RM266, reading RM669's open positions); `errors_summary` and `VALID_ERROR_CODES` (RM378); and RM609's
  `gwas-summary-stats` pass, which fills the table the preview listed as built.
- **Built and in review at the preview, landed now:** RM533 with `unplaced_mirrored_genotype` (RM673), RM668, RM672 and
  RM658, RM609's table, RM496's supplement search (with RM671's preprint route and time limit, § 1), RM594 and RM592,
  RM551, RM552 and RM574, RM642, RM625 and RM665. Each is in § 1 as it shipped.
- **From consumers' reports since the preview:** RM679's five corrections to the species block (`T2T-CHM13v2.0` is a known
  build, one error for a stated non-human species with no build, `spelling.SPECIES_NAMES`,
  `manifest.species_from_fields`, no human ancestry advice for another species); RM683 part 1, so `enrich` now places an
  animal module's rsIDs through Ensembl's own species, where the preview's § 2.8 said only the literature pass runs;
  RM684's `fully_resolved` wording (§ 1); RM694, the open-positions sentence scoped (§ 1). RM687 and RM688 are 0.15.
- **From RM684's build review:** RM685, a declined run asks no human source (§ 1).
- **The species block's proof module**, `reference_examples/fgf5_dog_long_hair/`: the FGF5 variant the preview named, as
  a dog module that compiles under `--strict` and round-trips.
- **The review round** (D39, one round, on 3553ff68): C1, a contig filled from `resolution.csv` is refused only when
  another build names it, so the two dogfood modules on GRCh38 alt loci compile to 0.13.1's `artifact.digest`; F1, the
  contig table in § 1's RM666 behaviour change; S1, a human-only pass warns once on an animal build with no species
  (§ 4); F2, `GwasSummaryStatRow` lower-cases its rsID, refuses a value that is no rsID and refuses two equal alleles. The
  round's other classes are 0.15 items (RM695 to RM709); the ones a user can meet are in § 4.
- **From `main`:** 0.13.1's patches (listed in [INTEGRATION_0_13](history/INTEGRATION_0_13.md) § 1) and RM676's
  SCHEMAS paragraph on how a `jdf1` coefficient is spelled.

<!-- no-integration: RM663: tests only, the phase rule's 17 probe cases in the format suite; no surface moves -->
<!-- no-integration: RM677: tests only, the enricher's import guard over compiler privates; no surface moves -->
