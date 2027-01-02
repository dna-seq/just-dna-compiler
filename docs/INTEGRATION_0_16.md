# Integrating 0.16 — what changed against the 0.15 surfaces

**Complete for the release** (the 0.16.0 cut, 2027-01-01). It was opened with the `0.16` branch on 2026-12-29, the day
0.15.3 was published, and grew as each item merged (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). The consumers'
preview was this note at 89b727aa, sent on 2026-12-30; § 4 names what changed since. It is written in the shape of
[INTEGRATION_0_15.md](history/INTEGRATION_0_15.md), for the consumers named there.

**What 0.16 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_16.md](history/ROADMAP_0_16.md). Everything 0.15 changed, its patches included, is in
[INTEGRATION_0_15.md](history/INTEGRATION_0_15.md) and is not repeated here.

**Versions.** All three packages are 0.16.0, and both other tiers' floors are `>=0.16.0`: the compiler imports
`just_dna_format.ancestry_panel` and `trait_facts`, and the enricher imports `subjects.names_module_sites` from the
compiler, none of which a 0.15 version carries.

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.15.0 (the `v0.15.0` tag) by
`schema/tests/test_old_reader_breaks.py`, so it lists every new closed member of `just-dna-format`.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_STATISTICS` (field binding `statistic`, RM653) | `auc` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM764) | `logo_magic_mismatch` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM741) | `derived_rows_of_another_species` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM648 and RM763) | `trait_category_unused` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM763) | `condition_source_terms_unknown` |
| `VALID_CONDITION_INTERVALS` (field binding `condition_interval`) | `confidence_95` |
| `VALID_CONDITION_INTERVALS` (field binding `condition_interval`) | `middle_half` |
| `VALID_CONDITION_INTERVALS` (field binding `condition_interval`) | `reported_range` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `age_at_diagnosis` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `age_at_first_record` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `age_at_onset` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `cumulative_incidence` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `ever_had` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `period_prevalence` |
| `VALID_CONDITION_KINDS` (field binding `condition_kind`) | `prevalence` |
| `VALID_CONDITION_STATISTICS` (field binding `condition_statistic`) | `mean` |
| `VALID_CONDITION_STATISTICS` (field binding `condition_statistic`) | `median` |
| `VALID_CONDITION_UNITS` (field binding `condition_unit`) | `per_1000` |
| `VALID_CONDITION_UNITS` (field binding `condition_unit`) | `per_10000` |
| `VALID_CONDITION_UNITS` (field binding `condition_unit`) | `per_100000` |
| `VALID_CONDITION_UNITS` (field binding `condition_unit`) | `percent` |
| `VALID_CONDITION_UNITS` (field binding `condition_unit`) | `years` |
| `VALID_HERITABILITY_KINDS` (field binding `heritability_kind`) | `common_variants` |
| `VALID_HERITABILITY_KINDS` (field binding `heritability_kind`) | `one_region` |
| `VALID_HERITABILITY_KINDS` (field binding `heritability_kind`) | `share_of_heritable` |
| `VALID_HERITABILITY_KINDS` (field binding `heritability_kind`) | `twin_or_family` |
| `VALID_TRAIT_BOUNDS` (field binding `trait_bound`) | `at_least` |
| `VALID_TRAIT_BOUNDS` (field binding `trait_bound`) | `at_most` |
| `VALID_TRAIT_MATCHES` (field binding `trait_match`) | `broader` |
| `VALID_TRAIT_MATCHES` (field binding `trait_match`) | `close` |
| `VALID_TRAIT_MATCHES` (field binding `trait_match`) | `narrower` |
| `VALID_TRAIT_MATCHES` (field binding `trait_match`) | `same` |
| `VALID_TRAIT_STATUSES` (field binding `trait_status`) | `estimated` |
| `VALID_TRAIT_STATUSES` (field binding `trait_status`) | `not_applicable` |
| `VALID_TRAIT_STATUSES` (field binding `trait_status`) | `not_estimated` |
| `VALID_TRAIT_STATUSES` (field binding `trait_status`) | `unknown` |
| `VALID_TRAIT_STATUSES` (field binding `trait_status`) | `withheld` |

Readers that validate `compilation.warnings_summary` against the closed codes need the 0.16
vocabulary before reading a manifest that carries any of these codes.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

Five other changes matter to readers outside that field-bound vocabulary check.

| Reader | New input | Upgrade |
| --- | --- | --- |
| Identity score consumers (RM757) | One `covariate=constant` row beside local locus terms | Use `just-prs>=0.12.9`. Version 0.12.8 and earlier refuse the entire module. The 0.15 compiler refuses the spec. |
| Score reference consumers (RM732) | `multi` in `score_references.csv` and its parquets, column `ancestry`, for a pooled cohort | Accept it, and match it to no single ancestry. A 0.15 model refuses the row. An empty cell is unstated, and in an older module may also be a pooled cohort. |
| Score reference consumers (RM653) | Optional `phenotype` in `score_references.csv` and both reference parquets | Accept the class as part of the key when present. Older row models reject the new field. |
| Compiler result consumers (RM653) | `score_auc_phenotype_unmatched` and `score_identity_auc_phenotype` in `VALID_ERROR_CODES` | Handle the two class refusals in `errors_summary`. Neither appears in a manifest. |
| Compiler result consumers (RM768) | `logo_unreadable` in `VALID_ERROR_CODES` | Accept the new refusal in `errors_summary`. It never appears in a manifest. |

### New public names and fields

`ScoreReferenceRow.phenotype` names an outcome for a multinomial AUC (RM653).
The nullable parquet column changes the artifact digest of `rs334_dosage` on recompilation.
All existing examples keep their content signatures.

**RM731.** The enricher adds `EnrichmentResult.withheld_rsids` and
`EnrichmentResult.partially_withheld_rsids`, each a dictionary of sorted rsID lists keyed by
`enrich.outcome.VALID_SPECIES_WITHHELD_REASONS`. This new local vocabulary has no format
or manifest binding. Check the second dictionary even when all subjects resolved.

**RM660.** `draft_model_terms` accepts `long_class_column` and `long_class`.
In `draft-model-terms` use `--long-class-column HEADER`, repeat `--long-class CLASS` in equation
order and bind both `--column rsid=HEADER` and `--column coefficient=HEADER`. Supply
`--reference-class`, `--class-sign` and `--intercept-row`. Keep `--class-column` for wide input.

`just_dna_format.trait_facts.HeritabilityRow` and `ConditionFactRow` model the optional authored
`heritability.csv` and `condition_facts.csv` (RM648 and RM763). Their new `vocab` sets appear
above. Neither CSV can form a module alone. Each adds its own parquet and contributes to
authored identity. The compiler refuses `condition_source_missing` for an undeclared dataset source.
`condition_kind` carries two more members from RM773: `period_prevalence`, for a count over a stated
window rather than at one moment, and `age_at_diagnosis`, which a source records separately from
`age_at_first_record`. Neither reading can be inferred from the other, so a row states which it is.

`just_dna_format.manifest.IMAGE_MAGIC` maps logo extensions to their leading bytes (RM764).
`just_dna_compiler.compiler.LOG_IMAGE_MAGIC` still names the same dictionary.

Format adds `spelling.module_taxon(species, genome_build)` (RM742), which returns the stated NCBI
taxon, the exact assembly's taxon when unstated, or `None`. Keep using `manifest.module_species`
for a compiled artifact, since it also handles the legacy human default. `spelling.SOURCE_TAXA` and
`spelling.source_taxa(source, *, placement_build=None)` describe derived source coverage (RM741).

`sv_extents.SV_DUPLICATION_OVERLAP_MATCH` is that type's match threshold, 0.6 (RM752). `SV_OVERLAP_MATCH` keeps its value, 0.7, and
now speaks for deletions and inversions only: a consumer that applies it to duplications by itself should call `sv_call_verdict`.

`catalog_scores.override_rows(artifact_rows)` turns `model_terms.parquet` rows into the `ModelTermRow`s that `effective_terms`
replays, so a consumer no longer clears a filled `ref` by hand (RM746).

`just_dna_compiler.compiler.table_checks.SILENT_PAIR_PHRASE` is the sentence RM750 adds to two warnings.

**RM761 and RM762.** Format adds `ancestry_panel.AncestryMarkerRow`, `AncestryGroupRow` (including
optional `source_group`), `AncestryParameterRow`, `AncestryLoadingRow`, `AncestryAxisRow` and
`AncestryPersonRow`. The compiler accepts `ancestry_markers.csv` with `ancestry_groups.csv`,
or `ancestry_loadings.csv` with `ancestry_axes.csv`, `ancestry_people.csv` and groups.
A combined panel can omit people. Both halves can use `ancestry_parameters.csv`. Each yields a parquet of the same stem. The compiler's
`subjects.names_module_sites(model)` excludes reference sites from subject discovery.
See the [compiler refusal catalogue](COMPILER.md#error-codes-014-rm378) for the new `ancestry_` codes.
In both modes, `ancestry_site_allele` refuses a marker or loading unless `ref` and `alt` are
distinct sequences of A, C, G and T after case folding (RM781).
For the genome being placed, multiply each coordinate by its axis's `correction` when present
(RM782, [Reading an ancestry panel](CONSUMING.md#reading-an-ancestry-panel-016)).
`reference_examples/gnomad_ancestry_panel/` is the worked example to read and compile against:
markers and groups, no `variants.csv`, and it round-trips under `strict`
([REFERENCE_EXAMPLES § 18](REFERENCE_EXAMPLES.md)).

### Behaviour changes

- **New CSV names (RM776).** The 0.16 compiler reads `heritability.csv`, `condition_facts.csv`,
  `ancestry_markers.csv`, `ancestry_groups.csv`, `ancestry_parameters.csv`, `ancestry_loadings.csv`,
  `ancestry_axes.csv` and `ancestry_people.csv` as tables. A spec with a private file of the same name
  and different columns passed under 0.15 with a notice that the file was not carried. 0.16 refuses
  that spec. Rename the private file or convert it to the 0.16 columns.
- **Publishing with 0.15.** A 0.15 compiler names these files in an info line and compiles without them
  if the remaining tables form a module. Its `content_signature` differs. A standalone ancestry panel
  leaves it no lead table. Upgrade before publishing a module that uses any of these files.

  When converting section facts, use the [field meanings](SCHEMAS.md#cited-facts-about-a-section-016-rm648-and-rm763)
  (RM780). Keep a range that has no central estimate as `reported_range` (RM771). Only a central age
  needs a `statistic` (RM775). Name the trait for a match other than `same` and identify the source
  of a withheld count (RM777). The compiler checks section names only where an annotation table can
  use them (RM778). Both tables store negative zero as zero (RM779).

- **RM744.** Coordinate queries from `resolution.csv` now skip and count GRCh38 loci off the primary
  assembly. Check previously generated sidecars for retained off-primary rows before publishing.
  A merge keeps earlier answers and their source obligations.
- **RM745.** Recheck animal rsID placements with `enrich --rederive` to test multi-base substitutions.
  A failed or incomplete reference read gives no verdict. Inspect warnings even for a resolved rsID,
  since another locus may have been withheld.
  A re-derivation drops a refuted locus only beside a surviving one. A row whose only locus was refuted is kept
  and named in `withheld_rsids`: delete that row from `resolution.csv` and run again.
- **RM755.** `draft --no-definitions` requests CPIC curation alone. `--definitions` requires a
  non-commercial declaration. The Python equivalent is `draft_gene(..., definitions=False)` or
  `definitions=True`. Omit the choice to retain the previous behaviour.

- **RM747, RM783.** For each ALT list judged `same_event`, the enricher records in
  `judged_coordinate` only the members that also agree individually, including spelled alleles.
  A row at that coordinate can omit ALTs or share any one recorded member. Losing the last
  match leaves a coordinate disagreement unresolved and `strict` refuses the variant. A pre-0.16
  coordinate-only key still works for a spelled row. Ordinary enrichment preserves it.
- **RM751.** `sv_extents.csv` can describe a symbolic `haplotypes.csv` allele. The existing range,
  chromosome and duplicate checks now include those rows. `sv_extent_describes_nothing` names
  both tables. The parquet columns and `sv_call_verdict` are unchanged.
- **RM784.** An extent that describes a `variants.csv` row keeps its 0.15 key and position even
  when a haplotype places the rsID elsewhere. Two extents for one haplotype allele, one by rsID
  and one by position, compiled under 0.15.3 with `sv_extent_describes_nothing`. In 0.16 the
  compiler refuses them with `duplicate_row_key` because they state two tolerances for one allele.
  Keep one extent for that allele.
- **RM786.** Species placement reports `other_assembly` only if no locus survives on the module's
  assembly. A mapping elsewhere beside a good placement no longer triggers a withholding warning
  or an entry in `partially_withheld_rsids`.
- **RM748.** `spec_tables` raises `SpecError` where `module_spec.yaml` is missing, unreadable or invalid, as `content_signature` has since
  0.15. It used to return rows read under GRCh38 with no defaults folded. `SpecError` is a `ValueError`, so a caller that already
  catches that for a bad table needs no change.
- **RM750.** The texts of `diplotype_phase_ambiguous` and `diplotype_definitions_identical` say "different conclusions" and "the rows disagree"
  only of groups whose rows conflict. A group where one pair is merely silent on a trait, drug or context is counted apart, under "nothing
  conflicts". Where every group conflicts the text is unchanged. Codes, counts and `diplotype_ambiguities` do not move.
- **RM752.** `sv_extents.sv_call_verdict` matches a duplication from a reciprocal overlap of 0.6, not 0.7. A `DUP` call whose overlap lies
  from 0.6 up to 0.7, and which was *unknown* in 0.15, is now a match. No answer becomes a no, and deletions, inversions and insertions keep
  their numbers. An app that stored its answers should recompute those of `DUP` rows.

- **RM757.** Start an unbound identity sum, including a partial sum, at the constant or zero
  if absent. Add it once to a computed mean. Published means and quantiles already include
  it. SD and weight coverage depend only on loci. Catalog bindings still refuse a constant.
- **RM768.** An unreadable selected logo stops both commands in either mode before output.
  Fix its permissions or replace it. A readable logo with the wrong prefix still ships.
- **RM770.** A workbook containing a DTD or entity declaration now appears under
  `unreadable file`. A missed quote stays unsettled. Use `literature --rederive` to repeat a pinned search.

`validate` and `compile` each warn once when the selected logo lacks the prefix its extension
requires (RM764). Even under `strict` the compiler ships and hashes the original bytes. Neither
`artifact.digest` nor `content_signature` changes. A matching prefix cannot establish that the
image decodes. A mismatch becomes a refusal at 1.0.

- RM742. Human-only passes warn and continue when a spec gives no verifiable taxon. A conflicting
  species and assembly stop them. The compiler withholds human-specific advice on an unknown taxon.
- RM741. Both compiler modes warn once per derived table with facts outside the module's species.
  The check leaves rows intact and excludes `verification.json`.
- RM743. Direct IPD-IMGT/HLA name checks now refuse animal modules before reading a reference.

- **RM767.** Allow unsigned HTTPS to `pmc-oa-opendata.s3.amazonaws.com` for the literature pass.
  It tries every version of an open article's supplements before falling back to Europe PMC.
  Coverage names the versions and distinguishes an absent article from a failed listing.
  PDF extraction has a separate 60-second limit. Empty files get their own reason.
- **RM670.** The supplements extra now searches Word `.docx` files, including text split
  across runs. No new dependency or schema change. Use `literature --rederive` to repeat
  a pinned search with both changes.

- **RM774.** The literature pass searches one level of publisher archives (`.tgz`,
  `.tar.gz`, `.zip`) on both PMC routes and for preprints. Coverage can now name
  `ARCHIVE/MEMBER`. The 200-file limit and the two PDF clocks apply across all
  archives of one article. Loose files in Europe PMC's delivery ZIP count toward
  the same 200 files as publisher archive members. Use `literature --rederive` to repeat a pinned search.
- **RM787, RM788 and RM789.** A store image leaves a miss open unless JATS identifies
  it as an article figure. The pass recognizes inline supplements, skips tar directories
  and searches worksheet cells beyond a mistaken declared range. Repeat a pinned search
  with `literature --rederive` if the old reader could have missed a quote.
- **RM790.** In a script, put the literature pass and any one-time setup under
  `if __name__ == "__main__":`. Reading a PDF or matching a regular expression runs in a
  child process. On Python 3.14 the default start method (`forkserver` on Linux)
  imports the caller's main module again, repeating any unguarded side effects.

### Corrected derivations

**RM783.** Run `enrich --rederive` with the reference available and recompile to replace
earlier 0.16 verdicts. The first row could leave a sibling without a verdict or a scoring
term without its chromosome. A bare key or a key recording a whole list could also let
an edit pass after the only agreeing allele was removed. Ordinary enrichment keeps the old key.
A module with a respelled variant row without ALTs and a positionless scoring term for the
same rsID, refused by an earlier 0.16 build, compiles again under `strict` after
`enrich --rederive` (RM808).

**Two variants at one coordinate (RM747, RM783, RM808).** When two `variants.csv`
rows share an rsID and a respelled coordinate, 0.15.3 could compile both under
`strict` on the first row's verdict even when the second row stated an ALT for a
different event. With a fresh resolution table, 0.16 refuses that second row.
For example, at rs761191455 the first row can leave the ALT blank or state `GG`
at `13:48041104 G`. Neither covers a second row stating `GA` or `GGG`.
Check the second row against the reference and correct its ALT or coordinate
in `variants.csv`, then run `enrich --rederive` and recompile. Re-deriving alone
leaves a wrong ALT refused. When the first row's ALT is blank, both rows are refused
on that one cause, and only the second row's message names the ALT: correcting it and re-deriving clears both.
The same refusal happens when a scoring term of the
rsID agrees at another spelling of the coordinate: the table then records the term's
verdict, and the refusal says that a wrong ALT is still refused after re-deriving.

**`manifest.stats` tier maps (found by RM761's example).** A module with neither a variant row nor
a gene-bearing table used to publish `clin_sig_counts` and `clin_sig_variant_counts` as `{}`, where
every `VALID_CLIN_SIG` member is promised as a key. Recompiled under 0.16 it carries every tier at
zero. A reader that treated an absent key as zero sees no difference; one that treated `{}` as
"not counted" should stop. No parquet moves.

## 2. Per-consumer check / change lists

- **Score readers (RM653)** placing people on a distribution must skip `statistic=auc`.
  Read it separately as the area under the ROC curve for the cohort, per class for multinomial models.
  An altered Catalog score loses its published AUC along with its distribution.
- **Publishers (RM747)** should upgrade the compiler before refreshing verdicts with the 0.16
  enricher. A 0.15 compiler cannot recognize a spelled ALT in the key and may refuse a strict build.
  Run `enrich --rederive` to refresh old verdicts or after an ALT edit. A fresh answer can still disagree.
- **Structural call readers (RM751, RM784)** join `sv_extents.parquet` to `haplotypes.parquet` by
  matching non-null `variant_chrom` and `variant_start` to `chrom` and `start`, plus the case-folded
  defining `allele`. Never join a haplotype by `variant_key`. Several definitions can share one extent.
- Report readers can display `heritability.parquet` and `condition_facts.parquet` by section.
  Respect the source unit and show numbers only for `estimated`, including zero. A `condition_facts` row whose `interval` is
  `reported_range` can have no `value`: draw its two ends, never a midpoint.

- **Discovery and registry readers (RM761 and RM762)** should accept either `ancestry_markers.parquet` or
  `ancestry_loadings.parquet` as a lead table even when the module has nothing to report about a
  person's variants. Join marker lists by population index and PCA lists by axis index.
- Manifest readers should upgrade format before reading the new warning code (RM741).
  Publishers should check the species and remove stale human rows before distributing an animal module.
- Enricher callers should handle `SpeciesDeclarationError` for contradictory declarations (RM742)
  and `SpeciesMismatch` on direct HLA checks outside human coverage (RM743).

## 3. Known issues

INTEGRATION_0_15 § 3's two items that waited for 0.16 (RM748, RM750) are fixed on this branch.

**Mirrored indels (RM674, placed in 0.19).** At a mirrored indel site, a homozygous
longer insertion can be filled on the deletion's locus, as in 0.15.3.

**Supplement searches in 0.16 (RM800, placed in 0.17).** The pass skips workbook cell comments,
text boxes, images, charts and embedded files, and files attached to PDFs, without naming
them as unread. An otherwise complete search records a quote present only there as absent.
RM800 names these gaps. A check of 132 workbooks and 87 PDFs from 50 cited
articles found one workbook with an image and one with a chart. None had comments, text
in drawings or a cell lost to the worksheet range. No PDF had an attachment.

**A quote that crosses inline markup (RM820, placed in 0.17).** The article body is searched
with a space at every tag, so a quote copied from the page is missed where it crosses italics,
a link, a subscript or a superscript: `(Table 1) were` is searched as `(Table 1 ) were`. Where
every supplement of the article was read the miss is settled, and 0.16 records a quote that is
in the paper as absent. Of 289 quotes found in an article body in a check of 135 cited
articles, 82 were missed this way. 0.17 compares with white space left out of both sides and
searches every such row again on its next online run.

**Limit of the PDF search.** A table printed as an image on a page that also has text
is outside the search and will not be reported as a gap. Of the 87 PDFs, 52 had a page
with both text and an image in the first 60 pages. Even a logo would keep a search open
under such a rule, affecting most of those PDFs.

## 4. What changed since the preview

RM674 and RM785 are out of 0.16 after review round 2. Splitting the mirror could put a
row on a locus without its allele, duplicate a fill or cause both compile modes to
refuse a module that 0.15.3 accepts.

The preview's note did not carry the entry "Two variants at one coordinate" (RM747, RM783,
RM808) under Corrected derivations. Under `strict`, 0.16 refuses a second `variants.csv` row
that states a wrong ALT at the first row's coordinate, where 0.15.3 compiled it. Correct the
row's ALT or coordinate: re-deriving alone leaves it refused.

If a preview build of 0.16 enriched your `resolution.csv`, run `enrich --rederive` with
the witness snapshots available and recompile. For the other changes since the preview
at `89b727aa`, see the entries marked RM775 to RM790 and RM808.
