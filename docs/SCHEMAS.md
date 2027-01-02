# `just-dna-format` — the schema tier

The package reference for **`just-dna-format`**: the pydantic contract for the authored spec DSL
(`module_spec.yaml` + CSVs) and the compiled `manifest.json`, plus the integrity/identity helpers.
It is the lightest tier — `pydantic` + `cryptography` only (the latter solely for Ed25519 sign/verify)
— so any verify-only consumer can depend on it without pulling polars/duckdb/network. It **never
fetches** (CONSTITUTION Principle 2) and holds no transform logic; compilation lives in
[`just-dna-compiler`](COMPILER.md), fetching in [`just-dna-enricher`](ENRICHER.md).

> Companion docs: **[COMPILER.md](COMPILER.md)** (the transform), **[ENRICHER.md](ENRICHER.md)** (the
> network tier), **[CONSTITUTION.md](CONSTITUTION.md)** (the invariants every model upholds).
> `__init__.py` carries no re-exports by design — import from the submodule where a symbol lives.

The C6 test compares public Python definitions in each tier's source with the same module at
`v0.9.0`. A new class, function or public method needs its own docstring and a mention in
inline code or a code block in the tier reference. For a new module-level assignment or type
alias, a reference mention, a standalone `#:` comment on the line above, or a string literal
on the line below the complete definition suffices. Source documentation must contain text.
When two modules in a tier define the same name, qualify it with the module in the reference.

## Read beside this: the 2026-09-11 code-first re-derivation

**A second reading of this tier, written from the code alone on 2026-09-11, is in
[audit/SCHEMAS_FROM_CODE.md](audit/SCHEMAS_FROM_CODE.md)** — field-by-field over every row model, the
hash family with what bytes enter each, and the tri-state inventory. The 2026-08-18 round of the same
exercise found RM95 and RM96, both fixed in 0.6.1. Evidence, not contract: this document is the
maintained one, and where the two disagree this one is what a consumer may rely on. The method is
[BLIND_REDERIVATION.md](BLIND_REDERIVATION.md).

## Module map (dependency tiers, leaf → aggregate)

| Module | Purpose | Imports (intra-package) |
|---|---|---|
| `vocab` | Constrained vocabularies, id grammars, reusable validators | — (stdlib leaf) |
| `identity` | `namespace/name` rules, SemVer `Version`, `canonical_id` | — (stdlib leaf) |
| `derive` | Legacy→0.3 column derivations + read-time aliases | — (stdlib leaf) |
| `normalize` | Inject-only authority-key stripper, `normalize_version` | — (stdlib leaf) |
| `vrs` | GA4GH VRS allele ids: `derive_vrs_allele_id`, the GRCh38 refget table, the `vrs_id` cell codec and the PAR geometry (stdlib only) | — (stdlib leaf) |
| `spelling` | One comparison per compared kind (RM363): `gene_key`, `drug_key`, `doi_key`/`doi_token`, `COMPARISON_KEYS` + `comparison_key`, and the `chrom` input fold `ChromCell` every model with a `chrom` declares; also `VALID_CHROMOSOMES` and `DOI_PATTERN` (0.8) | `vrs` |
| `alleles` | Reference-free allele algebra: `parsimony_reduce`, `event_profile` — what two spellings of one indel have in common (0.5, RM31) — plus `split_genotype`, the genotype cell → allele list rule every tier and every consumer reads (0.6, S30) | — (stdlib leaf) |
| `layout` | Where a module's machine-written sidecars live, what they may be called, and the atomic write that puts one there (S66) | — (stdlib leaf) |
| `snapshot` | The reference-snapshot layout (`data/`, sidecars, `LICENSE.txt`, `release.json`), the `SnapshotRelease` record, `read_release`/`write_release` and the content parser `parse_release` (0.9), the write order (`begin_snapshot_write`/`begin_block_write`, RM369), the block reader `release_block` (0.12) and the payload predicate (0.8, RM303) | `layout` |
| `base` | `AuthoredModel` + `derive_variant_key` | `vocab`, `vrs` |
| `manifest` | The `manifest.json` contract | `identity`, `vocab` |
| `findings` | `CodedWarning` — a `str` subclass carrying the code its emission site named, and the carried/actionable split (0.7, RM131). Its error-channel twin `CodedError` over `VALID_ERROR_CODES` (`CodedError.restated` for a reformat), with `CodedRefusal` (a `ValueError` carrying one), `restate_error`, `error_code` and `classify_errors`, the `errors_summary` derivation (0.14, RM378) | `vocab` |
| `release_records` | What each release changed about compiled output + `needs_recompile` + the recomputation roster (0.7, RM126) | `base`, `identity`, `vocab` |
| `resolution` | `ResolutionRow` (the 0.5 resolution table) | `spelling`, `vocab`, `vrs` |
| `frequency` | `FrequencyRow` (the 0.5 allele-frequency table) | `spelling`, `vocab`, `vrs` |
| `gene_metrics` | `GeneMetricsRow` (the 0.5 gene-constraint table) | `vocab` |
| `literature` | `LiteratureRow` (the 0.5 citation table) | `base`, `normalize`, `spelling`, `vocab` |
| `sources` | `SourceRow` (the 0.5 data-source licensing table) | `vocab` |
| `gene_validity` | `GeneValidityRow` (the 0.6 gene–disease validity table, RM24) | `base`, `normalize`, `vocab` |
| `assertions` | `ClinicalAssertionRow` (the 0.6 clinical-assertion table, RM25) | `base`, `normalize`, `spelling`, `vocab` |
| `gwas` | `GwasEffectRow` (the 0.6 GWAS-effect table, RM90), `GwasSummaryStatRow` (harmonised tests, RM609) | `base`, `keys`, `normalize`, `spec`, `vocab` |
| `concordance` | `ClinSigConcordanceRow` + `AuthorityCallRow` (the 0.7 paired concordance record, RM130) | `base`, `normalize`, `vocab` |
| `expression` | `ExpressionEffectRow` (the 0.7 expression-effect table, RM194/RM200) | `base`, `normalize`, `spelling`, `vocab` |
| `locus_genes` | `LocusToGeneRow`, `ColocalisationRow` (the 0.8 Open Targets study-locus tables, RM333) | `base`, `normalize`, `vocab` |
| `consequences` | `ConsequenceRow` (the 0.8 per-transcript consequence table, RM236) | `base`, `normalize`, `vocab` |
| `ld_pairs` | `LdPairRow` (the 0.8 computed LD pair behind a proxy-measured study, RM331) | `base`, `normalize`, `vocab` |
| `spec` | Authored DSL — `ModuleSpecConfig`, `VariantRow`, `StudyRow` | `base`, `derive`, `identity`, `manifest`, `spelling`, `vocab` |
| `binning` | Measure→phenotype binning rows (the binning table kinds) | `base`, `spec`, `spelling`, `vocab` |
| `pgx` | PGx star-allele rows (the PGx table kinds) | `base`, `spec`, `spelling`, `vocab` |
| `scoring` | `ModelTermRow` and `ScoreReferenceRow` for published model coefficients, distributions and discrimination | `base`, `spec`, `spelling`, `vocab` |
| `pgs` | `PgsRow` (Catalog declaration), `CatalogScoreTermRow` and the `jdf1` fingerprint | `base`, `keys`, `scoring`, `spelling`, `vocab` |
| `overrides` | `OverrideRow` + `OVERRIDABLE_TABLES` + `apply_overrides` — the 0.7 authored overlay over the covered derived tables (RM124); `overlay_key` puts an overlay's raw subject or member in its target column's key form (RM543) | `base`, `normalize`, `vocab`, and the covered derived row models |
| `keys` | The keying layer (RM543, D5, D6): the normalized key types (`KeyText`, `KeyCompared`, `KeyVocab`, `KeyRsid`, `KeyVariant`, `KeyAllele`, `KeyNumber`, `KeyInt`, `KeyBool`, `RowKey`), their normalizers (`key_text`, `key_compared`, `key_rsid`, `key_variant`, `key_allele`, `key_number`, `key_int`, `key_bool`), `cell_key` (a column's rule, read off the model; free text case- and whitespace-folded, an ontology CURIE through `key_curie`), `key_of`, `row_key`, `merge_key` (a derived table's merge identity, every cell canonical, moved here from `base`), `key_fields_of` (a model's declared `_KEY_FIELDS`, the one reader of them; a model declaring none raises `AttributeError`), `render`, and `identity_spelling` with `IDENTITY_SPELLINGS` (how `content_signature` hashes a drug in lower case, a DOI through `spelling.doi_key` and every column in `CURIE_COLUMNS` through `key_curie`). A raw value reaching `key_of` is a static type error that CI's key type gate refuses | `base`, `spelling`, `vocab` |
| `meta` | `MetaRow` + the member grammar (`parse_members`, `normalize_members`, `canonical_value`, `member_rank`) — the 0.8 meta-table (RM28/RM323/RM324) | `base`, `keys`, `pgs`, `pgx`, `scoring`, `spec`, `vocab` |
| `model_organisms` | `ModelOrganismRow` + `VALID_MODEL_ORGANISM_CONCORDANCE` — the 0.8 model-organism evidence table (RM335) | `base`, `spec`, `vocab` |
| `trait_facts` | `HeritabilityRow` and `ConditionFactRow`, cited claims about a report section (0.16) |
| `ancestry_panel` | One ancestry reference panel per module, with group frequencies, PCA data or both (0.16, RM761 and RM762). | `base`, `findings`, `keys`, `spec`, `spelling`, `vocab` |
| `sv_extents` | `SvExtentRow` (`sv_extents.csv`), `StructuralCall`, `SvCallVerdict`, `sv_call_verdict`, `sv_call_matches`, `sv_any_call_matches` and the named default thresholds — when a sample's structural call is a row's allele (0.15, RM688) | `alleles`, `base`, `keys`, `spelling` |
| `integrity` | SHA-256 hashing, the signatures, Ed25519 verify | `manifest`, `resolution`, `frequency`, `gene_metrics`, `literature`, `sources`, `cryptography` |
| `catalog_scores` | `effective_terms` replays a bound model's overrides and returns its terms and signature; `override_rows` reads them from `model_terms.parquet` (0.16, RM746); `term_locus` is the key an override addresses a term by (0.15, RM680) | `findings`, `integrity`, `keys`, `pgs`, `scoring` |
| `signing` | Ed25519 private-key signing (over `artifact.digest`) | `integrity`, `manifest`, `cryptography` |
| `verification` | `verification.json` — the attestation's binding, its proof-of-work and the table's fact hash (0.6, RM45) | `integrity`, `layout`, `manifest`, `signing` |
| `draft_rows` | `DraftRow` — `draft_rows.csv`, the local record of which projected rows a drafter wrote; never compiled, never published (0.13, RM560) | `base` |
| `reference` | Drift-proof authoring reference generated from live models | spec/binning/pgx/pgs/manifest/normalize/vocab |
| `aggregate` | Cross-version log/provenance union | `manifest` |

`layout.atomic_writer` and `layout.atomic_write_text` keep the mode bits of an existing file
when they replace it. A new file gets `0o666 & ~umask`, so a process with umask `022` writes
a `0644` file. The writer sets the mode on the staged file before the atomic rename.

## The authored surface — one CSV = one concern

A module is a directory. `module_spec.yaml` carries identity/display/defaults; each data CSV is one
concern, and a module includes **only** the CSVs it uses (RM2 — `variants.csv` is not mandatory). The
SNP core is `variants.csv` + `studies.csv` (studies required *iff* variants present). Everything else
is an optional table kind.

**Where grounding evidence goes, and the line between the citation sites (S19/RM47/RM132).**
`studies.csv` identifies its subject the way a variant is identified — by `rsid`, or by
`chrom`(+`start`) — so it grounds `variants.csv` row by row, and it grounds any table whose rows carry
a variant identity: `pharm_variants.csv`, `haplotypes.csv`, and `heteroplasmy.csv` when its optional
`rsid`/`chrom`/`start` columns are filled (`reference_examples/mt_heteroplasmy` is the worked case). It
is **accepted in a module carrying no `variants.csv`** — it loads, validates and compiles to
`studies.parquet` — so a binning or PGx module can cite its literature.

What it could not do before 0.6 was name a *gene-keyed* row: a `repeat_alleles.csv` bin is keyed
`(gene, repeat_unit)` and no study row could point at one, so a citation there grounded the module and
never the boundary — which is the number a reader actually wants to check. **RM47 closed that with a
second citation site and one rule for reading it: the bin row cites, the citation table describes.**
0.7 reached the same rule for `pharm_variants.csv` (RM132), and the set of citing tables is now
**derived from the models** — a kind is a citation site exactly when it declares a `pmid` — so the
compiler and the enricher cannot come to read different halves of it.

- **`MeasureBinRow.pmid` is a pointer on the row that states the threshold** — one optional column on
  the binning base, so it reaches every binning kind. Free-form like `StudyRow.pmid` and validated by the
  same grammar.
- **The citation table's subject requirement is relaxed**: a `studies.csv` row may now exist without
  naming a variant, so the paper behind a threshold can be described honestly instead of an author
  writing a bare `chrom=4` for HTT — an assertion about a locus the paper is not about. Widening an
  either-or rule only makes previously-*invalid* rows valid, so no published module breaks.
- **The bin carries the pointer and nothing else.** Population, `p_value_num`, `effect_size` and
  `provenance_quote` stay on `StudyRow`. Copying them onto the bin one column at a time would restate
  the bin inside its own evidence, which is what ruled out the alternative designs (a `bin_evidence.csv`
  join table has to key on the thresholds, and they are floats — re-authoring `40` as `40.0` orphans
  the evidence with nothing able to notice).

The compiler still reports a threshold with no evidence at all — a binning table with no bin `pmid`
in a module with no study rows warns in both modes — and both the enricher's literature pass and the
compiler's literature cross-check read the new site, so a bin-grounded citation is checked for
existence and identifiers exactly like a study-grounded one. `sources.csv` does not substitute for
either: it records a *dataset's* terms and attribution, which answers where a table came from, never
why a bound is where it is. `resolution.csv` is compiler *input*, produced by the enricher, not authored
annotation (see [§ resolution table](#the-resolution-table-05-provisional)) — and the same is true of
the **sixteen** derived-fact sidecars `frequencies.csv` / `gene_metrics.csv` / `literature.csv` /
`gene_validity.csv` / `clinical_assertions.csv` / `gwas_effects.csv` / `gwas_summary_stats.csv` / `clin_sig_concordance.csv` /
`clin_sig_authority_calls.csv` / `expression_effects.csv` / `locus_to_gene.csv` /
`colocalisations.csv` / `consequences.csv` / `ld_pairs.csv` / `catalog_score_terms.csv` / `sources.csv`, which are therefore absent
from the table below. **The number is `len(_FACT_TABLES)`** — stated here so a release that lands a
sidecar moves it by one, rather than left to be recounted off a list that has gone stale twice.
Since 0.7 an author corrects them through `overrides.csv`, which *is* authored and therefore *is* in
the table — with the following exceptions. `sources.csv` the overlay deliberately does not cover: it has its own
merge path and is the one derived table a human is told to write. `clin_sig_authority_calls.csv` is
excluded for the opposite reason: it records what each archive published, and an author answers the
question a conflict asks rather than rewriting the answer an archive gave. `ld_pairs.csv` (0.8, RM331)
is out because there is nothing of the author's to correct: it is a reference panel's r², and a wrong
`ancestry` is fixed on the study row, after which the pass asks again.
`gwas_summary_stats.csv` likewise preserves the study's published numbers.
A Catalog score takes its overrides from `model_terms.csv`. `resolution.csv` *is*
covered — see [§ the authored overlay](#the-authored-overlay-07-rm124--overridescsv).

**`sources.csv` is the one of those sixteen a human is expected to write, and 0.5.4 stopped pretending
otherwise (S21).** The others are machine-written, including `gwas_summary_stats.csv`, which the
`gwas-summary-stats` pass writes since 0.14. An author writes `sources.csv` because a source read
**by hand** leaves no `source` cell
anywhere for the compiler's coverage check to find, so declaring it as a row here is the only route
(`vocab.MISPLACED_COLUMN_REASONS['source']` says exactly that), and the compile licence gate reads this
file and nothing else. It is therefore in `just_dna_compiler.draft.DRAFTABLE` with `(source, layer)` as
its key, and its two vocabulary fields carry their markers so `authoring_reference()` describes it. It
stays out of the table below because its rows are *facts about a dataset*, not annotation — the same
reason its `source` column is inside its fact set while everywhere else `source` is provenance.

| File | Model (module) | Role |
|---|---|---|
| `module_spec.yaml` | `spec.ModuleSpecConfig` (`ModuleInfo`, `Defaults`) | identity / display / defaults / `panel` (deprecated, RM4) / `panel_provenance` (0.10, RM265) / `authorship` / `license` / `weighting` (0.6, RM92) / `authority_precedence` (0.7, RM134) |
| `variants.csv` | `spec.VariantRow` | SNP-core annotations (the weights table) |
| `studies.csv` | `spec.StudyRow` | grounding evidence (PMID/DOI + provenance) |
| `resolution.csv` | `resolution.ResolutionRow` | injected rsid↔coord facts (0.5; enricher-produced) |
| `activity_phenotype.csv` | `binning.ActivityPhenotypeRow` | PGx metabolizer activity-score bins |
| `copynumbers.csv` | `binning.CopyNumberRow` | copy-number → phenotype (SMN1/SMA) |
| `repeat_alleles.csv` | `binning.RepeatAlleleRow` | repeat-count bins (VNTR/STR, HTT CAG) |
| `heteroplasmy.csv` | `binning.HeteroplasmyRow` | mtDNA allele-fraction bins |
| `haplotypes.csv` | `pgx.HaplotypeRow` | variant↔star-allele junction |
| `haplotype_open_positions.csv` | `pgx.HaplotypeOpenPositionRow` | positions a star allele leaves open: any of two or more plain bases fits (0.14, RM669) — see [§ open positions](#open-positions-of-a-star-allele-014-rm669) |
| `allele_function.csv` | `pgx.AlleleFunctionRow` | star-allele function status |
| `diplotypes.csv` | `pgx.DiplotypeRow` | canonicalized diplotype pair → phenotype |
| `pharm_variants.csv` | `pgx.PharmVariantRow` | single-variant drug response (PharmGKB) |
| `pgs.csv` | `pgs.PgsRow` | PGS-Catalog-ID manifest + ancestry-validity fields |
| `overrides.csv` | `overrides.OverrideRow` | the authored overlay over the covered derived tables (0.7, RM124) — the set is `OVERRIDABLE_TABLES`, and it has grown once already |
| `meta.csv` | `meta.MetaRow` | the meta-table: combinations, per-locus and per-trait facts, a row's `sex` condition and `drug` (0.8) — see [§ the meta-table](#the-meta-table-08--metacsv) |
| `model_terms.csv` | `scoring.ModelTermRow` | per-allele coefficients and class constants for a scored outcome |
| `score_references.csv` | `scoring.ScoreReferenceRow` | published score distributions and areas under the ROC curve (AUCs) |
| `model_organisms.csv` | `model_organisms.ModelOrganismRow` | model-organism lifespan evidence about a human gene (0.8, RM335) — annotation only, never a lead table |
| `heritability.csv` | `trait_facts.HeritabilityRow` | a share, range, limit or stated absence for a trait (0.16, RM648) |
| `condition_facts.csv` | `trait_facts.ConditionFactRow` | one population figure or stated absence for a condition (0.16, RM763) |
| `sv_extents.csv` | `sv_extents.SvExtentRow` | how exactly a paper placed one structural allele in `variants.csv` or `haplotypes.csv`, and whether a larger call covering it counts (0.15, RM688) — never a lead table |
| `ancestry_markers.csv` | `ancestry_panel.AncestryMarkerRow` | one reference site per `chrom`, `start` |
| `ancestry_groups.csv` | `ancestry_panel.AncestryGroupRow` | group labels keyed by `population_index` |
| `ancestry_parameters.csv` | `ancestry_panel.AncestryParameterRow` | fitted values keyed by `method`, `parameter` |
| `ancestry_loadings.csv` | `ancestry_panel.AncestryLoadingRow` | one PCA site per `chrom`, `start` |
| `ancestry_axes.csv` | `ancestry_panel.AncestryAxisRow` | one axis per `axis_index` |
| `ancestry_people.csv` | `ancestry_panel.AncestryPersonRow` | one published reference person per `person_id` |

## Ancestry reference panels (0.16, RM761)

A frequency panel needs `ancestry_markers.csv` and `ancestry_groups.csv`. A panel can constitute a module on its own. Each marker gives a
chromosome, a VCF position, `ref` and one `alt` in the module's build. Its `rsid` is optional. A second
alternate at that position would let a reader count one absent site twice. Use the same shape throughout
the file, with one pipe-separated member per group in increasing `population_index` order.

- Give `allele_counts` (copies of the alternate) and `allele_numbers` (alleles called) as non-negative integers.
  Leave both members empty for an unknown pair. Counts cannot exceed calls. A pair of zeros records no calls,
  so the frequency is unknown. A stated group size limits calls to twice `n_people`.
- Where the source gives only frequencies, use `allele_frequencies` with finite values from zero to one.
  An empty member is unknown. In a three-group panel, `|0.5|` has just one known member and `||` has none.
  A row with every list cell empty states neither shape and is refused.

In both markers and loadings, spell `ref` and `alt` as nonempty sequences of A, C, G and T.
They must differ after case folding. Insertions and deletions can use as many bases as needed.

Number the groups from one without gaps. Give each a unique `population` token as in `frequencies.csv`
and keep the original spelling in `source_label`. Leave `ancestry` empty if no member of
`VALID_SUPERPOPULATIONS` fits. Keep the source’s broader label verbatim in the optional `source_group`,
even if the group has no fold onto those five, and state it for every group or for none. Leave `n_people` empty if the group size is unknown.
A parameter row gives an open method name, a parameter name, a finite `value` and its `basis`
(measured on what, or chosen). A refit changes the panel's content.

### Principal component analysis (RM762)

A PCA panel pairs `ancestry_loadings.csv` with `ancestry_axes.csv`. It also needs reference people
or markers. Either half can use `ancestry_parameters.csv`. Groups require markers or people.

- A loading row identifies a site just as a marker does. Where the two tables share a position,
  both must agree on `ref` and `alt`. A diploid genome carries zero, one or two copies of `alt`,
  so the centring `mean` lies in [0, 2]. The scale `std` must be positive.
- Number axes from one without gaps. Each axis can carry a positive `singular_value` and an optional
  positive projection `correction`. With `ancestry_people.csv`, every axis needs a singular value.
  Each `loadings` and `axis_values` cell holds one number per axis in increasing `axis_index` order,
  separated by pipes. Empty members are refused. All PCA numbers must be finite.
- Reference people require loadings and groups. Each row holds only the published `person_id`,
  a `population` found in the groups table after the same normalization, and `axis_values`.
  IDs retain their spelling after the usual cell trim. Uniqueness ignores case and collapses whitespace
  runs as for other text keys. Each vector entry times its axis's singular value gives the person's
  position on that axis.
- Multiply the coordinate of the genome being placed on each axis by that axis's `correction`.
  Never apply it to a group's centroid or a reference person's position. It is independent of
  `singular_value`. An empty cell means no correction is published, so leave the coordinate unchanged.
- With people present, `loadings` and `axis_values` are the two factors of one decomposition. On every axis the
  squares sum to 1 over all sites, and to 1 over all people. A panel off by more than 1e-6 is refused, since a table that lost
  rows or was scaled otherwise places people wrongly with no error. Loadings without people are not held to it.

### Cited facts about a section (0.16, RM648 and RM763)

Both tables are optional companions to a module. A row needs a `category` and a `status`.
Leave `trait` empty when the section itself names what was measured. A missing row says nothing.
Both tables use `CitationPair`, including `pmid=NONE` with a DOI for work outside PubMed.
A row without a figure may still cite a paper.

- **Status.** Use `estimated` for a reported figure, including a measured zero. Otherwise say why
  the figure is absent. With `not_estimated` nobody has published an estimate. With `not_applicable`
  the measure does not apply to the group. Use `unknown` when a search left the reason unclear.
  Only a condition fact can be `withheld`, meaning the source hid a small count.
- **Limits.** For a single figure, `at_most` gives an upper bound and `at_least` a lower bound.
  Leave `bound` empty for a point or a range.

**Heritability** has key `(category, trait, population, kind, pmid, doi)`. A figure needs its
kind and citation. Give both ends of a share between zero and one, in ascending order.
Repeat a single figure in both cells. Keep these kinds apart when comparing estimates.

- **Variation between people.** `twin_or_family` gives the share estimated from twins or families.
  `common_variants` gives the share explained by common variants.
- **Denominator and scope.** `share_of_heritable` takes a share of the inherited part alone.
  `one_region` covers a single stretch of the genome.

**Condition facts** have key `(category, trait, population, kind, statistic, sex, age_min, age_max,
source, dataset, endpoint, pmid, doi)`. Each row needs a kind. A figure or a withheld count needs
a citation or a named source. An empty sex means no split by sex. The optional age limits are in
years and may be open at either end.

- **Trait match.** Compare the source condition with the section. Use `same` for the same condition
  and `close` for a near match. The source may be `broader` (any dementia beside Alzheimer's disease)
  or `narrower` (the reverse). State `trait_match` with `trait`. Only `same` can stand without it.
  Ontology IDs always describe the section.
- **Frequency.** The three prevalences count different people and are never added or compared (RM773).
  `prevalence` counts those who have the condition now, `period_prevalence` those with it on record
  during the period named in `population`, and `ever_had` those who have ever had it.
  `cumulative_incidence` counts those who develop it between two ages. Leave the upper end open
  for lifetime incidence.
- **Age.** The three ages in `trait_facts.CONDITION_AGE_KINDS` distinguish the first entry in the
  source's records (`age_at_first_record`), the diagnosis (`age_at_diagnosis`) and the beginning
  of the condition (`age_at_onset`). For an age with a `value`, state the `statistic` the source
  reports, `median` for the middle age or `mean` for the average age. It is optional on an age row
  without a `value` and refused for every other kind.
- **Units.** Ages alone use `years`. Keep a share on the source scale, up to a full share.
  `percent` is per 100, `per_1000` per 1,000, `per_10000` per 10,000 and `per_100000` per 100,000.
- **Intervals.** A limit takes just `value`. An interval takes both ends and their meaning.
  The `middle_half` contains half the people. `confidence_95` gives a 95% confidence interval
  for the estimate. Both need a central value. Use `reported_range` when the source gives two
  ends without further explanation. Only this range can omit `value`. Its ends still need a unit
  and a citation or source. With a central value, `value_low <= value <= value_high`.

Both tables store `-0.0` as zero before hashing and writing the parquet, so reversing a zero
leaves the digest and `content_signature` unchanged on recompilation.

## Conventions (the idioms every model obeys)

- **`AuthoredModel` (`base.py`).** Every authored *annotation* row inherits it — never `BaseModel`
  directly. It carries `model_config = ConfigDict(extra="forbid")`, the `reject_reserved` before-validator
  (a reserved-namespace name fails with a *specific* diagnosis; any other unknown column gets the generic
  `extra="forbid"` rejection), and the shared field validators (`rsid`, `trait_efo_id`, `direction`,
  `clin_sig`, `stat_significance`, `evidence_level`, finite-`effect_size`) declared `check_fields=False`
  so each runs only for a field the subclass actually declares — per-field rules cannot drift model to
  model. (`ResolutionRow` is the deliberate exception — it is a fact, not an annotation; see below.)
- **Signed zero (0.17, RM792).** An authored or derived float that admits zero stores `-0.0` as `0.0` on load,
  before hashing or writing parquet. For example, reversing a variant with a negative zero `weight`
  writes `0`, which now recompiles to the same `content_signature` and `artifact.digest`.
  A derived row likewise keeps its sidecar signature through reverse. Strictly positive fields
  still reject both signs.
- **Vocabulary idiom (Principle 6).** A constrained vocabulary is a `frozenset[str]` + a validator,
  never `Enum`/`Literal` — additive and inspectable. Live sets in `vocab.py`: `VALID_DIRECTIONS`,
  `VALID_SIGNIFICANCE`, `VALID_CLIN_SIG`, `VALID_EVIDENCE_LEVELS`, `VALID_RESOLUTION_STATUS`,
  `VALID_FREQUENCY_STATUS`, `VALID_RSID_STATUS`, `VALID_AUTHOR_ROLES`, `VALID_DOSAGE_SENSITIVITY`,
  `VALID_PHENOTYPE_CATEGORIES`, `VALID_QUOTE_SOURCE`, `VALID_RECOMMENDATION_STRENGTH`,
  `VALID_SOURCE_LAYERS`, `VALID_DECLARED_USE`, `VALID_ACTIONABILITY` (which shipped under the name
  `ACTIONABILITY_SEED`, still a working alias); plus the one open seed `RECOMMENDED_AUTHOR_KINDS`. (The rest live with the models that own them — `pgs.VALID_TRAINING_ANCESTRY`,
  `pgx.VALID_FUNCTION_STATUS` — which is why `authoring_reference()` reads the fields' own markers
  rather than this module.)
- **`derive_variant_key(rsid, chrom, start, ref, alts=None)` (`base.py`).** The single source of a
  variant's natural identity: the rsid when present, else `chrom:start:ref`, or `chrom:start:ref:alts`
  (alts normalized/sorted) when an alt is given — so distinct alleles at one locus don't collide. Never
  hand-build the coord key. Position-level *matching* (studies, verify) calls it without `alts`.
- **Frozen `variant_key`.** On `VariantRow` it is a **stored, compiler-managed** column, stamped once
  at load by `_freeze_identity` (authored values ignored) and never re-derived — so resolution can
  fill a coord/rsid or expand a row without ever re-keying it (Principle 7). Since 0.6 the three
  **positional** tables stamp it the same way (see below); it remains a derived read-only *property*
  on `StudyRow`, which is never resolved or expanded. It is excluded from the authoring reference.
  Note the asymmetry that makes a name-based exclusion wrong: `FrequencyRow` declares a `variant_key`
  that is genuinely **authored and required**, so what is compiler-managed is the *field*, not the name.
- **Frozen `authored_ident`.** Stamped by the same validator: which of `{rsid, chrom, start, ref, alts}`
  the author actually supplied. Also compiler-managed and materialized to `weights.parquet`, and it is
  what makes resolution *reversible* — `variant_key` answers "which variant is this", not "what did the
  author write", so it cannot tell an rsid-only row from an rsid+coordinate pair, nor an expanded locus
  from an authored coordinate. Without it reverse materialized resolved coordinates back into
  `variants.csv` and `content_signature` moved on every round-trip of an rsid-authored module. See
  [COMPILER.md § Resolution](COMPILER.md).
- **Stamped `locus_index` + `locus_count` on `VariantRow` (RM87, 0.6).** The two columns that say a
  weights row is one member of a one-to-many expansion rather than something an author wrote once:
  `locus_count > 1` is the predicate, `locus_index` is the 0-based ordinal that lines the row up with
  `resolution.csv`. Declared through `base.stamped_identity_field`, so unlike the two bullets above
  they are `exclude=True` and reach **no** `content_signature` — that helper's `default` is the
  caller's precisely so `locus_count` can default to `1` while the positional tables' stamped columns
  default to `None`. Read them together and read the full contract in
  [the consumer join contract](#a-row-asserts-something-about-a-locus-genotype-pair--and-one-rsid-can-produce-rows-for-pairs-the-author-never-wrote-06-s33)
  below; `_build_weights` is hand-listed twice (a record dict *and* a polars schema), which is why
  this pair is the one place a new weights column is two edits rather than none.
- **Stamped identity on the positional tables (RM43, 0.6).** `PharmVariantRow`, `HaplotypeRow` and
  `HeteroplasmyRow` — the three tables that declare both `chrom` and `start` — each stamp
  `variant_key` **and** `authored_ident`, because the compiler now fills a resolved coordinate into
  them and reverse has to re-emit the authored shape rather than the filled one. `PharmVariantRow` and
  `HaplotypeRow` also gain a stamped **`alts`**, filled as *data, not identity*: the key is still
  derived without it (a pharm annotation matches a variant at `chrom:start:ref` regardless of allele),
  and what the column buys is a direct VCF join. `AuthoredModel._KEY_INCLUDES_ALTS` is the tri-state
  that opts a model in and says whether its key carries `alts` — `None` for every model that stamps
  nothing, `True` only for `HeteroplasmyRow`, whose key always did.

  A **compiler-filled** identity column is refused rather than ignored (`base.reject_compiler_filled`,
  the same `mode="before"`-diagnosis shape as `reject_misplaced`): writing `alts` on a
  `pharm_variants.csv` row by analogy with `variants.csv` failed loudly before the column existed, and
  a new column may not turn a loud failure into a quiet one — accepted silently, the value entered
  `authored_ident` and then vanished on reverse, so the round trip stopped being a fixed point. The
  guard is scoped to `IDENTITY_FIELDS`, which is what leaves `variant_key`/`authored_ident` accepted
  and overwritten: those are *stamped*, so ignoring an authored value loses nothing, and `VariantRow`
  has tolerated exactly that since 0.5 on the no-foot-gun rule.

  Two mechanics to keep straight. The key is derived from the **authored subset**, so the fill can run
  any number of times without re-keying a row; and `with_genome_build` re-derives it when the loader
  injects the build, which is this tier's answer to the problem `restamp_for_build` solves for
  `VariantRow` one tier up (`VariantRow` keeps its own restamp, and stays out of the hook). These six
  fields are declared `exclude=True`, so they are absent from `model_dump()` and therefore from
  `content_signature` — a stamped value is a pure function of the authored cells, so it says nothing a
  *content* identity does not already have, and including it would have moved the signature of every
  already-published module carrying one of these tables. `VariantRow`'s two *are* in
  `content_signature`; that is grandfathered, not a precedent, since changing it in either direction
  moves published signatures. `_build_table` reads fields off the row rather than through
  `model_dump()`, which is how the columns still reach parquet.
- **Both carry the `COMPILER_MANAGED` marker (`base.py`), and every generator over the authored
  surface reads `base.authored_field_names(model)` rather than `model_fields`.** A generator that
  walks `model_fields` directly offers these two as columns an author writes, which is wrong twice
  over: the compiler overwrites whatever is in them, and `authored_ident` is a `list[str]`, so a
  rendered cell (`rsid`) does not reload as one. The marker exists because the two hand-kept
  exclusion lists that preceded it both drifted — one named only `variant_key` and never learned
  about `authored_ident`; the other did not exist at all, so `draft.append_rows` wrote a
  `variants.csv` the compiler then refused to load.
- **Vocabulary binding (`base.vocabulary` / `field_vocabularies`, 0.5).** A field drawn from a
  constrained vocabulary carries its **members** on its own `json_schema_extra`, the same way
  `COMPILER_MANAGED` rides on the field. The marker holds the options rather than a name to look up,
  because the vocabularies live in the leaves that own them (`vocab`, `spec`, `binning`, `pgx`,
  `pgs`, `manifest`) and a central registry would either need `vocab` to import `pgx` — the cycle
  `base`'s dependency note exists to avoid — or be a second hand-kept list, which is the thing being
  fixed. Since 0.13 `field_vocabularies` returns each marker as the typed dict `Vocabulary`
  (`name`, `options`, `closed`, optional `notes`) and raises `TypeError` on a marker in any other shape.
  `authoring_reference()["vocabularies"]` is generated from these markers, so its size is whatever
  the models declare and no number here states it. It replaced a hand-kept dict that had already
  drifted twice.
  `closed=False` marks a *recommended* set, and that flag is load-bearing: `actionability` was
  published as an open seed while `VariantRow` rejected non-members, so a tool offering a novel value
  got a rejection it had been told to expect. Keyed by **vocabulary name**, not field name, which is
  what keeps `PgsRow.training_ancestry` (1000G superpopulations) from merging with gnomAD's
  population list — two ancestry vocabularies `vocab.py` explicitly forbids folding together.

  **The roster of `vocab`'s own sets (RM217).** The bullet above describes the *mechanism*; this is the
  registry, because eight of these were named nowhere in this document and two —
  `RECOMMENDED_ANCESTRY_GROUPS` and `VALID_EFFECT_DIRECTIONS` — were named in no maintained document at
  all. The rest appeared only in release-scoped files (INTEGRATION, ROADMAP_HISTORY), which are a record
  of one release rather than the tier's reference. **Member lists are deliberately not repeated here** —
  they are `authoring_reference()` and the constants themselves (`@fieldnames-from-model`); what a
  hand-kept table can carry without rotting is the count, the openness and what the set is *for*.
  Walked by `test_schemas_vocabulary_roster.py`, so a new vocabulary joins by existing.
  For the members added since v0.15.0 and the records an older reader rejects, see the
  [0.16 upgrade note](INTEGRATION_0_16.md); for 0.15's, 0.14's, 0.13's, 0.12's, 0.11's and 0.10's, the archived
  [0.15 upgrade note](history/INTEGRATION_0_15.md), [0.14 upgrade note](history/INTEGRATION_0_14.md), [0.13 upgrade note](history/INTEGRATION_0_13.md), [0.12 upgrade note](history/INTEGRATION_0_12.md), [0.11 upgrade note](history/INTEGRATION_0_11.md) and [0.10 upgrade note](history/INTEGRATION_0_10.md).

  | constant | members | what it constrains |
  |---|---|---|
  | `RECOMMENDED_ANCESTRY_GROUPS` | 11 (open) | gnomAD's population labels — **open**, and deliberately not merged with `PgsRow.training_ancestry`'s 1000G superpopulations |
  | `RECOMMENDED_AUTHOR_KINDS` | 7 (open) |  |
  | `RECOMMENDED_PHENOTYPE_CLASSES` | 12 (open) | which outcome a `StudyRow` measured — longevitymap v2's twelve classes; a token outside them warns (`phenotype_class_unrecognized`) and is kept (RM326) |
  | `RECOMMENDED_EFFECT_MEASURES` | 7 (open) | the units a `StudyRow` effect size is usually in — **open**, since a real study may report another |
  | `RECOMMENDED_QTL_STUDY_TYPES` | 6 (open) | what the right-hand study of a colocalisation measured, as Open Targets spells it (RM333) — **open**, since the source adds QTL kinds |
  | `VALID_AGE_OF` | 2 (closed) | whose age a `StudyRow` age band is — the participant's, or a parent's (RM329) |
  | `VALID_ACTIONABILITY` | 7 (closed) | what a consumer's return-of-results policy may act on. Shipped as `ACTIONABILITY_SEED`, which survives as a working alias — the `_SEED` name and a comment beside it both read as open while the validator refuses a non-member (RM225) |
  | `VALID_AUTHORED_POSITION` | 5 (closed) | what an `overrides.csv` row claims about the author's own standing on the value |
  | `VALID_AUTHORITY_CALL_STATUS` | 3 (closed) | whether an authority was asked, answered, or not consulted |
  | `VALID_AUTHORITY_CONCORDANCE` | 5 (closed) | how a module's call stands against the authorities consulted |
  | `VALID_AUTHOR_ROLES` | 4 (closed) |  |
  | `VALID_CLIN_SIG` | 13 (closed) |  |
  | `VALID_DECLARED_USE` | 3 (closed) |  |
  | `VALID_DIRECTIONS` | 5 (closed) |  |
  | `VALID_DOSAGE_SENSITIVITY` | 6 (closed) |  |
  | `VALID_EFFECT_DIRECTIONS` | 2 (closed) | which way a study, GWAS or expression effect moves its measured trait; `increase`/`decrease` only, with absence as the third state |
  | `VALID_ELEMENT_RULES` | 8 (closed) | the composition rules a `Display` element may declare |
  | `VALID_EVIDENCE_LEVELS` | 6 (closed) |  |
  | `VALID_FREQUENCY_STATUS` | 3 (closed) |  |
  | `VALID_FULLTEXT_STATUS` | 4 (closed) | how the literature pass's fulltext question ended (RM258; `retired`, a 410, RM361); a null cell is the fourth reading, *not asked* |
  | `VALID_GENE_VALIDITY` | 10 (closed) | `provisional` is STRchive’s pending curation |
  | `VALID_IMPACTS` | 4 (closed) | VEP's impact class on one transcript, `consequences.csv.impact` (RM236) |
  | `VALID_INHERITANCE_MODE` | 9 (closed) |  |
  | `VALID_LD_PAIR_STATUS` | 6 (closed) | what `ld_pairs.csv.status` says about a (proxy, lead, panel) pair; only `resolved` carries an r² (RM331) |
  | `VALID_PHENOTYPE_CATEGORIES` | 6 (closed) |  |
  | `VALID_QUOTE_SOURCE` | 3 (closed) |  |
  | `VALID_PLACEMENT_VERDICTS` | 3 (closed) | what a second authority answered about a `resolution.csv` row's placement — `same_event`, `undecided`, `unplaced`; no `different_event`, because a contradicted placement is withheld (RM267) |
  | `VALID_AUTHORED_EVENT_VERDICTS` | 3 (closed) | whether a module's authored coordinate spells the same event as the `resolution.csv` locus written for it, judged by the enricher against the reference — `same_event`, `different_event`, `undecided` (RM375) |
  | `VALID_RECOMMENDATION_STRENGTH` | 4 (closed) |  |
  | `VALID_RELEASE_CHANGE_KINDS` | 3 (closed) |  |
  | `VALID_RELEASE_OUTPUT_AXES` | 5 (closed) |  |
  | `VALID_RESOLUTION_STATUS` | 3 (closed) |  |
  | `VALID_RSID_STATUS` | 4 (closed) |  |
  | `VALID_SAMPLE_UNITS` | 2 (closed) | what a `StudyRow.sample_size` counts — people, or lives where a study counts each participant's parents (RM325) |
  | `VALID_SIGNIFICANCE` | 4 (closed) |  |
  | `VALID_SUPERPOPULATIONS` | 5 (closed) | the 1000 Genomes superpopulation codes: what `StudyRow.ancestry` binds, and — plus `multi` — `pgs.VALID_TRAINING_ANCESTRY`, derived from it so the codes are one list (RM328) |
  | `VALID_SOURCE_LAYERS` | 14 (closed) | |
  | `VALID_VERIFICATION_CHECKS` | 29 (closed) |  |
  | `VALID_VERIFICATION_SKIPS` | 11 (closed) |  |
  | `VALID_VERIFICATION_INDEPENDENCE` | 2 (closed) | `VerificationRecord.independence`, derived from the record's two sources and never typed (RM292) |
  | `VALID_CONDITION_INTERVALS` | 3 (closed) | meaning of the two interval ends |
  | `VALID_CONDITION_KINDS` | 7 (closed) | which condition measure the source reports |
  | `VALID_CONDITION_STATISTICS` | 2 (closed) | summary of an age distribution |
  | `VALID_CONDITION_UNITS` | 5 (closed) | reported scale of a condition figure |
  | `VALID_HERITABILITY_KINDS` | 4 (closed) | what the share measures |
  | `VALID_TRAIT_BOUNDS` | 2 (closed) | which way a single figure limits the estimate |
  | `VALID_TRAIT_MATCHES` | 4 (closed) | relation of the measured trait to the section |
  | `VALID_TRAIT_STATUSES` | 5 (closed) | whether a section has a figure and why one is absent |
  | `VALID_WARNING_CODES` | 126 (closed) | codes for compiler and enricher findings, including `state_direction_disagree` and `clin_sig_opposite_sign` for opposite signs on one row (members in `RETIRED_WARNING_CODES` are no longer emitted). The catalogue with texts is in [COMPILER.md](COMPILER.md) |
  | `VALID_ERROR_CODES` | 94 (closed) | one code per refusal in a result's `errors`, keyed by `errors_summary`, including `file_unreadable` for an unreadable readme, verification file or explicit log (RM793); disjoint from `VALID_WARNING_CODES`, and members in `RETIRED_ERROR_CODES` are no longer emitted (0.14, RM378). The table, with each code's remediation and emission sites, is [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378) |

  Vocabularies owned by a leaf rather than by `vocab` (`spec`, `binning`, `pgx`, `pgs`, `manifest`,
  `sources`) are reached through the field markers above and not listed here, for the reason the bullet
  gives: a central registry would need `vocab` to import `pgx`.

  The compiler owns a separate six-member vocabulary for `RowOutcome.status`. In 0.13
  `repeated_in_batch` joins `added`, `already_present`, `differs`, `appended_unkeyed` and `invalid`
  (RM562). These outcomes travel in [draft reports](COMPILER.md), outside the authored and compiled schemas.

  **The guard that keeps this honest discovers enforcement by behaviour, and it was still defeated by a
  hand-kept list (S21, 0.5.4).** `test_every_enforced_vocabulary_field_declares_its_options` feeds each
  field an invented value and requires a marker wherever the model refuses one — no list of which fields
  are constrained. But it iterates `reference._ALL_MODELS`, and `SourceRow` was not in it, so
  `SourceRow.layer` and `.declared_use` ran closed validators with no marker and `authoring_reference()`
  described `sources.csv` not at all. One omission hid the other, and the cost landed on the one fact
  sidecar a human writes: an author reconstructing that table from its filename has to guess that
  `share_alike`/`commercial_use`/`redistribution` are three orthogonal tri-states, which is not a
  guessable shape. Both markers are on the fields now and the model is in the registry — demonstrated by
  stripping the markers and watching the guard name both fields, not asserted. **Add a new model to
  `_ALL_MODELS` in the same commit that declares it.**
- **`REQUIRED_ANY_OF` (`AuthoredModel`, 0.5).** Alternative identity groups, any one of which
  satisfies the row: `VariantRow` is `({rsid}, {chrom, start})`. Pydantic's `is_required()` is
  field-local and cannot say this — the rule is a `model_validator` — so a tool listing required
  columns used to report that a `variants.csv` row needs no identifier at all. A `ClassVar` rather
  than a per-field marker because `{chrom, start}` is one group meaning "both together", which no
  annotation on `chrom` alone expresses; a test derives cases from the declaration and checks them
  against the validator, so the two cannot drift.
- **`_PAIRED_FIELDS` (`base.PairedFields`, 0.8, RM366).** The columns a row may not state without a
  companion: a statistic and its method, a witness and its verdict, a magnitude and its instrument, a
  qualifier and what it qualifies. Each entry is a `base.Companion` — *`field` stated ⇒ one of `needs`
  stated* — so *both or neither* is two entries and *a unit with no magnitude* is simply not declared
  (it names an instrument nothing was measured on, which is harmless). One validator on the
  `PairedFields` mixin reads every model's declaration; `AuthoredModel` inherits it, and so do the fact
  rows that carry a pair (`ResolutionRow`, `GwasEffectRow`, `ColocalisationRow`,
  `ClinSigAuthorityCallRow`). `paired_fields(model)` is the reader, and it adds the element-rule pairs
  derived from `VCF_POINTER_COMPANIONS` rather than restating them. An entry marked `refuse=False`
  keeps the row and reports `paired_field_half_stated`. This preserves published rows stating
  `effect_size` without `effect_measure` and study evidence stating a direction without an effect allele.
  Every refusing entry on an authored model either was refused before RM366 declared it or names only
  0.8 columns, and `test_paired_fields.py` asserts that set as an equality, so a new refusal on a
  published column fails there rather than in a consumer's module.
- **`vocab.TEMPLATE_PLACEHOLDER` (`<<REPLACE>>`, 0.5).** The cell a generated template writes where a
  human must decide. Refused by a recursive `mode="before"` guard on every authored row and on
  `module_spec.yaml`, so an unreplaced stub is diagnosed by column and row instead of surfacing as a
  type error, and can never reach a compiled module. A *value* sentinel rather than a marker column,
  so replacement happens one row at a time; and deliberately not `MeasureBinRow.unresolved`, which
  means "no measurement at read time" and is designed to compile — two opposite lifecycles on one
  field would be the overloaded-axis anti-pattern (P5).
- **`trait_efo_id` is a general ontology-CURIE column, and the name is a misnomer.** It accepts **any**
  `PREFIX:LOCAL` or `PREFIX_LOCAL` token — `EFO_0004340`, `MONDO:0005265`, `OBA:2040158`,
  **`HP:0000006`**, **`DOID:1612`** — and the cell is **multi-valued**, comma/semicolon/pipe-separated
  (`HP:0000006,EFO_0004340`), because a row legitimately carries a disease id and a phenotype id at
  once. `validate_trait_ids` enforces the CURIE shape and nothing else: it does not check the prefix
  against a registry, does not resolve the id, and does not prefer one ontology. It appears on
  `VariantRow`, `StudyRow`, `PgsRow` and the binning tables, with `VariantRow.phenotype` holding the
  human-readable **label** beside it.

  **The name says EFO because it matches just-prs's column, not because the column is EFO-only.** That
  is worth stating here rather than leaving to the field description, because reading the name as a
  restriction is a mistake that has been made in this tree: the CIViC provider withheld a `DOID:` id
  from the column on the reasoning that "a DOID in an EFO column would be a wrong identifier", and
  buried it in `conclusion` prose instead — losing a joinable id on **every** row it drafted, since
  every CIViC germline row carries a DOID. Renaming the column is queued for 1.0, because a rename is
  a removal-and-add and removal is major-only (P3/P8).

  Two consequences for a provider filling it. **Emit a CURIE, never a bare local id**: sources publish
  DOIDs as bare integers (`1612`) and HPO ids sometimes as bare labels, and a bare token fails the
  validator *and* leaves a reader unable to tell which ontology it came from — add the prefix at the
  boundary. And **a label is not an id**: CIViC's bulk download serves HPO *names*
  (`Hemangioblastoma`) where its API serves `HP:` CURIEs, so a provider reading the download can fill
  the disease id and must not invent phenotype ids from names.

- **Reserved namespace (`vocab.RESERVED_NAMES_0_4`).** Only names expected to become real module
  columns later (P5). Each has a reason in `RESERVED_NAME_REASONS`. The reserved name `language`
  distinguishes the language of a text from its register. A German lay explanation has register
  `lay` and language `de`. (`tradeoff` was reserved from 2026-11-03 until 0.8 computed it on
  `meta_resolved.parquet`; it moved to `MISPLACED_COLUMN_REASONS`, the map for a column real on a
  generated table and never authored.) It is *not* a catalogue of barred names (`extra="forbid"` already
  rejects any unknown column). (`callable_from` was reserved for RM6 and is now **built**, so it left
  the set: a reserved name is refused at author time, which would make the built column unwritable.)

## Where the three-valued algebra actually lands

The house rule is *true / false / unknown, and `None` is never `False`* — combined with **Kleene**
semantics rather than withhold-on-any-unknown, because `unknown AND false` really is `false`. Stated as
a principle it is easy to agree with and easy to violate; this is the inventory of concrete sites, which
is what makes it checkable. **When adding a field that answers a question, find its row here first.**

| Site | What the third state means |
| --- | --- |
| `SourceRow.share_alike` / `.commercial_use` / `.redistribution` | `None` = terms could not be established. Never rendered as "does not forbid" |
| `Sources.commercial_use` / `.redistribution` (manifest) | `null` = undetermined, never permitted |
| `LiteratureRow.exists`, `.doi_exists` | `False` is a fact — the citation does not resolve. `None` is never-checked |
| `LiteratureRow.quotes_found` | `None` = nothing retrievable to check against; `0` = something *was* read and the quote was not in it |
| `LiteratureRow.quote_source`, `.supplementary_files` | A hit settles anywhere. A miss settles for `supplement` or for `fulltext` with `supplementary_files=false`. A blank flag means the source has given no answer. |
| `VALID_FREQUENCY_STATUS` | `not_found` (locus covered, allele absent) vs `not_covered` (the source's scope excludes the locus) |
| `CatalogScoreTermRow.hm_match_pos` | `False` records a disagreement. An empty flag leaves the score’s disagreement count unknown. |
| `FrequencyRow.allele_frequency` | `None` when `AN` is 0 — "no information", not "frequency zero" |
| `vrs.in_pseudoautosomal_region` / `.par_partner` / `.contig_length` / `.sole_build_naming_contig` | `None` = cannot say; a caller must not read it as `False` |
| `vocab.vcf_field_number` | `None` for a key the reserved tables do not carry, **and** for a bare colliding key whose two namespaces disagree |
| `vocab.is_multi_valued_number` | `None` is not "multi-valued" — withhold, never negate |
| `alleles.event_profile` | `None` = cannot say (no frame, a symbolic member, RM537, or a `.` missing call, RM538; a `*` is dropped first), which is not "the profile is empty"; a `None` on either side of a comparison is never "different" |
| `sv_extents.sv_call_verdict` / `SvExtentRow.contained_counts` | `None` = cannot say: a call with no length, a type that cannot be compared (`CNV`, a breakend, `DUP` against `INS`), an overlap from 0.5 up to the type's match threshold (0.7, or 0.6 for `DUP`), unless the call covers the row and the row counts that, a covering call the row does not rule on, or an answer only the call's `CIPOS`/`CIEND` reach on a part no stated range replaces. Never "absent"; several calls combine by Kleene's "or" (`sv_any_call_matches`) |
| `binning.DEFAULT_MEASURE_TILING["activity_score"]` | `None` = neither dense nor gap-checked |
| `AuthoredModel._KEY_INCLUDES_ALTS` | `None` = stamps nothing, distinguishable from `False` = stamps without `alts` |
| `Compilation.expanded_keys` / `.expanded_rows` / `.positional_rows` / `.positional_rows_placed` | `None` = this compiler did not say; `0` = it said zero. **Do not coalesce** — it is how the eras are told apart |
| `ReleaseRecord.axes[axis]` / `RecompileAnswer.axes[axis]` | `None` = this interval was not measured on that axis. Never `False`, or a consumer stops recompiling on a silence |
| `RecompileAnswer.output_differs` | Kleene OR over the recompile-driving axes; `None` = *cannot say*, which is not *nothing moved* |
| `ClinicalAssertions.min_review_stars` / `.max_review_stars`, `ClinicalAssertionRow.review_stars` | `null` = no rated record; `0` = the real rating *"no assertion criteria provided"* |
| `derive.pathogenic_from_clin_sig` / `benign_from_clin_sig` | returns `True` or `None` — never a fabricated `False` |
| `weights.parquet.likely_pathogenic` / `.likely_benign` | **the exception, and it is a known wart (S43)**: hardcoded `False`, never `None` and never `True`. Read `clin_sig` instead |
| `MeasureBinRow.unresolved` vs "no matching bin" | measurement **absent** and measurement **present but unbinned** are different states |
| `ClinSigAuthorityCallRow.status` | `no_record` = the archive was consulted and has nothing here; `unchecked` = it could not be consulted at all. Neither is agreement, and only the first can make a record's concordance `none` |
| `ClinSigConcordanceRow.authority_concordance` = `unchecked` | the authorities' agreement could not be established. **Kleene, not withhold-on-any-unknown**: an authority that could not be asked does not unmake a disagreement two others already witnessed, so `discordant` wins over it |
| `ClinSigConcordanceRow.authored_position` = `unchecked` | the ∀ claims (`matches_all`, `matches_none`) need the set closed. `matches_some` survives an unreachable sibling, because both halves of it are witnessed by authorities that did speak |
| `ClinSigConcordanceRow.opposed` | `None` = the camps were never established, which is **not** `False`: a subject nobody could be asked about has not been shown to be uncontroversial |
| `check_vocab(None, …)` | absent = unknown, and never becomes a member |

The pattern worth extracting: in almost every row the `0`/`False` case is a *real observation* and the
`None` case is *the question was not put*. Collapsing them is not a rounding error — it converts silence
into evidence, which is the failure `@unreachable-not-absent` names on the enricher side and
`@tautology-zero` names on the compiler side.

**`likely_pathogenic` / `likely_benign` are the two columns that break that pattern, and they have
broken it since 0.1.0 — a consumer keying on either gets `False` on every row of every module ever
compiled (S43).** They are parquet columns with **no authored field behind them**: `VariantRow`
declares `pathogenic` and `benign` and nothing else, so `extra="forbid"` refuses `likely_pathogenic`
in a CSV, and the compiler writes the literal `False` into the parquet. Nothing reads them back —
`reverse` does not, and no derivation consults them.

The four-tier distinction is carried by **`clin_sig`**, which is the orthogonal 0.3 axis and holds
`pathogenic` / `likely_pathogenic` / `benign` / `likely_benign` / `uncertain_significance` verbatim.
The legacy booleans are a lossy mirror of the row's `clin_sig` from any source. Only `clinvar`
says whether ClinVar carries the variant. `derive.pathogenic_from_clin_sig` folds both pathogenic
tiers to `True` and `derive.benign_from_clin_sig` does the same for both benign tiers. Each returns
`None` otherwise. The reverse fold, `clin_sig_from_booleans`, cannot recover the likely tiers.
The two always-`False` parquet columns above cannot recover the missing distinction.

**Who may set `pathogenic` and `benign`** (the maintainer, 2026-12-23: the flags repeat the row's clinical call,
whoever made it, and the docs record who may set them):

- **The author**, with any value. An authored flag is authoritative under P8, and nothing overwrites it.
- **A drafter that writes a `clin_sig` call**, and only from that call, through `derive.pathogenic_from_clin_sig`
  and `derive.benign_from_clin_sig`, so the flags can never say more than the call: `clinvar_draft` (ClinVar's
  aggregate call), `mitomap_draft` (MITOMAP's status) and, since 0.13, `pubmind_draft` (PubMind's mined call). A
  drafter writes no `False`, since both functions answer `True` or `None`.
- **`VariantRow.upgraded()`**, which fills only a flag left unset, from the row's effective `clin_sig`, whatever its
  source.

No other drafter or pass sets either flag, and the compiler carries the authored value into `weights.parquet` as it
is. A provider added later that writes `clin_sig` writes the flags the same way and joins the list above:
`enricher/tests/test_clin_sig_flag_writers.py` holds the list equal to the enricher modules that call the two
functions. Whose call a row carries is not in the row: `clinvar` says only whether ClinVar carries the variant, and
the module's `sources.csv` names the sources it was drafted from.

**`manifest.stats.pathogenic_count` counts the boolean and therefore counts both tiers.** That is
consistent with the boolean's meaning rather than a second bug, but it is not what "pathogenic" reads
as: a module of 400k pathogenic and 215k likely-pathogenic rows reports 615k. **Since 0.8 (RM300) the
split is in the manifest:** `stats.clin_sig_counts` gives authored rows per tier and
`stats.clin_sig_variant_counts` distinct `variant_key`s per tier, each keyed on every `VALID_CLIN_SIG`
member in sorted order with zeros included, from the effective `clin_sig`. A row with no derivable tier
is in no key, so its count is a total minus the sum rather than a stored field. Note also that it counts **authored `variants.csv` rows**, not parquet rows — the two
diverge wherever resolution expanded one authored row onto several loci, so it is not the number of
rows a consumer reading `weights.parquet` will find.

Filling the two columns is **not** a repair available inside a major: they are published columns, and
writing `True`/`None` into what has always read `False` changes what an existing reader is told without
any way for it to know. Removing them is major-only for the same reason (Principle 3). So the honest
statement for the 0.x line is the one above — *they are permanently unwritten; use `clin_sig`* — which
is what the reporter asked for as their second option.

## The allele grammar — bases, and the five structural types (RM5, 0.6)

An allele is a nucleotide string, or a **symbolic/structural allele carrying its length**:
`<DEL:1500>`, `<CNV:TR:30>`, `<DUP:TANDEM:120>`. The first level is VCF 4.4's **closed five** —
`DEL`, `INS`, `DUP`, `INV`, `CNV` (`alleles.SYMBOLIC_ALLELE_TYPES`); subtypes are colon-separated and
**open**, because the standard leaves them to the implementation
(`alleles.RECOMMENDED_SYMBOLIC_SUBTYPES` seeds the four it recommends).

**Spelling the bases out stays the default**, and that is the standard's own instruction: *"when the
exact sequence is known, the variant can be represented as a non-symbolic ALT allele"*. So 5-HTTLPR —
a ~43 bp indel whose sequence is known — is authored as a plain indel, not as a named `<S>`/`<L>`
pair. Symbolic notation is for imprecision.

**The length rides inside the token, not in a column beside it.** VCF carries it as `INFO/SVLEN`,
which this DSL has no equivalent of, so the choice was a new authored column or the allele string.
The column loses three ways: SVLEN is `Number=A` — *one value per ALT* — so a scalar column cannot
describe `alts=<DEL:5>,<DUP:9>` and a parallel-array column is the desync shape `ResolutionRow.vrs_id`
needed two guards for; `genotype` names two alleles at once and `HaplotypeRow.allele` /
`VariantRow.effect_allele` are single cells on rows about something else, so three of the columns that
hold an allele have no row-level home for it at all; and an authored column is **full cost** under the
0.6 charter amendment, on every table that can carry an allele, forever.

**Where the grammar bites — three sites.** `vocab.validate_allele` (two users:
`HaplotypeRow.allele` and `VariantRow.effect_allele`) and the shared diploid grammar
`AuthoredModel._validate_genotype` (`VariantRow`, required; `PharmVariantRow`, optional), whose
per-allele decision is the one helper `base.genotype_allele_ok`. `ref`/`alt`/`alts` still have **no**
grammar — eleven columns across six models — and adding one stays refused: it would reject `N`, which
is real, and break P3 for a module that already carries an odd cell.

**What is deliberately not here.** No `##ALT=<ID=…,Description="…">` declaration mechanism and no
arbitrary named IDs: it is what VCF offers and it is unasked extendability in the one layer a human
reads, so it stays gated behind a real consumer report. No readable alias carrying its own sequence
either — it would create two spellings of one allele that the comparison and identity paths would both
have to resolve. CPIC's IUPAC codes (`R`) and its `DELTCT`/`AAAGGGGCG(2)` notations are
not VCF symbolic alleles and never an `allele` here: a code is an open position since 0.14 (RM669, a row
of `haplotype_open_positions.csv`), and a notation is spelled as a plain indel by the drafter (RM253). And `<*>` is **not** one of the five — it makes an *observability*
claim rather than naming a variant, which is a different axis.

**That different axis is `*`, and it is a `genotype` member since 0.6 (RM59).** VCF's *"allele missing
due to overlapping deletion"* is not a symbolic allele and shares none of the machinery above: it has
no first-level type, no length, and `is_symbolic_allele('*')` is `False`, so RM5's checks say nothing
about it — correctly, because there is no variant there to be unspelled. It is the one member of the
genotype grammar that describes the *sample's call* rather than the variant, which is why it is
admitted in `genotype` alone: `vocab.validate_allele` still refuses it for `HaplotypeRow.allele` and
`VariantRow.effect_allele`, since those name the allele a **rule** is about and a rule about an allele
nobody observed states nothing. `alleles.non_nucleotide_reason` reports it as `"unobservable"`, kept
apart from `"notation"` on purpose — a grammar gap is a release away, and this one is permanent. What
a consumer must do with it is in *The consumer join contract* below.

**`*` and `.` are the two markers that name no allele, and they must not be conflated** — the pair
landed one item apart in 0.6 and reads like one thing. `.` (RM58, `"missing"`) asserts that **no
alternate allele exists**, a claim about the *variant*, and it is an identity defect: `derive_variant_key`
folds the cell in, so `alts=.` and an empty cell describe one monomorphic site under two keys. `*`
(RM59, `"unobservable"`) asserts that an allele **could not be observed**, a claim about the *sample's
call*, and it is not a defect at all — the cell is right and nothing wants editing. So only `*` is a
legal `genotype` member, only `.` has an authored repair, and merging the two would either accuse a
correct row or silence a real collision.

**Two consequences that follow rather than being chosen.** A symbolic allele mints no
content-addressed identity — a VRS allele id is a digest of a sequence, and there is none — so it
falls through to the coordinate key exactly as an indel does. And comparing it against a spelled
allele is **undecided**, never "no match": it has no flank for `alleles.parsimony_reduce`, so
`hosting_verdict` returns `None` (see [COMPILER.md](COMPILER.md)).

**Where a symbolic allele's record sits, and what normalises it (S222).** The grammar takes VCF 4.4's
position rule along with its notation (§1.6.1, item 4): with a symbolic ALT the padding base is required,
and POS is the base *before* the event. `start` is that POS, and `ref` is the padding base. So a
`<DEL:1>` removing the base at 100 is written at `start` 99, with `ref` the base at 99, and a reader takes
`start + 1` as the first deleted base. **Nothing checks the anchor.** The reference-allele check compares
the one padding base, which also matches the reference one position along, so a row placed on the deleted
base compiles clean and names a different deletion. **Nothing normalises a symbolic allele either.** It
has no sequence to left-align or to digest, so it carries no `vrs_id` and no `left_aligned` verdict, and
its `variant_key` is the coordinate as written. The format matches nothing itself. It records the
spelling as written, and `vrs_id` is minted only for a spelled allele. For a `haplotypes.csv` site
named by coordinate alone even a spelled one gets none yet (RM601). A deletion at a known position is
spellable from the reference, since its bases are the reference's, so the paragraph on spelling above
applies: write the bases, left-aligned, which is the spelling `bcftools norm` gives a caller's VCF.
Symbolic notation is for an event whose bounds or sequence are imprecise.

**A lengthless `<DEL>` loads and the compiler refuses it**, which is forced rather than chosen: a
model-level rejection is a load error, fatal in *both* modes, while the decided behaviour is
warn-and-drop under `best_effort`. The schema says what the DSL can spell; the compiler says what
makes a usable rulebook. `alleles.symbolic_allele_defect` is the shared classifier, and
`AuthoredModel.ALLELE_COLUMNS` — declared on each model beside `REQUIRED_ANY_OF` — is what tells the
compiler which columns to read.

`alleles.is_symbolic_allele` tests for the **opening** bracket alone, deliberately: requiring the
closing one let `<DEL` — the likeliest typo of the lot — read as an ordinary allele string, so it
slipped past the guard in `hosting_verdict` and reached character arithmetic over a token that spells
no sequence. Nothing legal in an allele column begins with `<`, so the looser test costs nothing and
buys a diagnosis where there would otherwise be a generic rejection.

## When a sample's structural call is the row's allele (0.15, RM688)

A small variant matches a sample by position and alleles. A structural one rarely does: a deletion in a
person's file seldom has the start and length a paper states, so the format states one rule, and
`just_dna_format.sv_extents` implements it once so no consumer writes its own. It is a pure function:
`sv_call_verdict(start, allele, call, extent=None, *, chrom=None) -> SvCallVerdict` takes the row's `start`
(VCF POS) and the symbolic ALT asked about, the allele's `sv_extents.csv` row if the module has one, and one
`StructuralCall` (`sv_type`, `start` as VCF POS, `length`, the call's own `cipos`/`ciend`, an optional
`chrom`). It returns `(matches, reason)`: `matches` is `True`, `False` or `None`, and `reason` is one member of
`SV_CALL_REASONS` (`SV_CALL_REASON_ANSWERS` says which answer each carries). `sv_call_matches` returns the
answer alone, and `sv_any_call_matches` combines several calls by Kleene's "or": one match is enough, and an
unknown is never turned into a no. A row with `alts=<DEL:5>,<DUP:9>` is asked once per allele. The call's
length is `FORMAT/LEN` first (a sample's own extent, as RM314 reads it), else `abs(INFO/SVLEN)`, else
`END - POS`.

Before comparing the call, `sv_call_verdict` raises `ValueError` if the extent describes a different
allele or position. The extent's `start`, when present, must equal the variant row's `start`. When both
rows state `chrom`, their contigs must agree under `fold_chrom` (`chr2` and `2` agree). These checks
compare the extent with the variant row. A sample call on another contig still gives `other_contig`.

**The rule, for an allele with no `sv_extents.csv` row:**

1. **Type.** The first-level types must agree; subtypes are not compared (`<DEL:ME>` is a `DEL`). `CNV`, a
   breakend or any other type outside the five, or `DUP` against `INS`, is **unknown**; any other difference
   is false.
2. **Length.** A call with no length is **unknown**, never absent.
3. **`DEL`, `DUP` and `INV`.** Reciprocal overlap of the affected bases at least `SV_OVERLAP_MATCH` (0.7), or
   for `DUP` at least `SV_DUPLICATION_OVERLAP_MATCH` (0.6, since 0.16), is a match; from
   `SV_OVERLAP_UNKNOWN` (0.5) up to that threshold is **unknown**. The affected bases start one after `start`
   on both sides, since `start` is the padding base.
4. **`INS`.** It has no span on the reference, so: starts within `SV_INSERTION_START_DISTANCE` (500) bases and
   size similarity (shorter over longer) at least `SV_INSERTION_SIZE_SIMILARITY` (0.7).
5. **A call covering the row's whole extent** is a match at any overlap when `contained_counts` is true.
   Below 0.5 such a call follows `contained_counts`: false, or **unknown** when the cell is empty or there is
   no extent row. Any other call is false. From 0.5 up to the match threshold a covering call the row does not count, or does
   not rule on, stays **unknown**: it may be the row's own event, measured loosely.

**The call's own `cipos` and `ciend` never turn "could be there" into yes.** The call is first read as
written. That answer stands when it is yes or unknown, and a no stands when the call widened inside its
intervals (the placement closest to the row) misses too. When only the widened call matches, or only the
widened call covers the row, the answer is **unknown** (`widened_only`). This holds for `INS` as for the
spanning types, for an extent row that states only `contained_counts`, and for every part a row stating one
range leaves to the default (below). A call on another contig, when
both sides name one, is false. (PROPOSAL_0_14_PT2 § 9's addendum of 2026-12-25 made both of these changes to
the rule as first designed.)

**Which numbers were measured, and which were not.** PROPOSAL_0_14_PT2 § 9 (2026-12-24) compared seven
common gnomAD v4.1 deletions (at LCE3B/C, GSTM1, UGT2B17, APOBEC3B, IRGM, NEGR1 and HBA) with the 1,802
distinct dbVar regions overlapping them by at least half. Ensembl returned **regions of every type**.
Truvari's defaults accepted 126 (7 %) and reciprocal overlap at 0.7 accepted 1,163 (65 %). On **calls of
the same type** at the same loci the shares were **23 % and 73 %** respectively. These shares compare
rules on extents already selected by overlap, so they cannot measure recall. On chr22, 0.7 matched 4 of
193 common deletions under 1 kb and 17 of 85 at least 1 kb long to a *different* one. At CYP2D6 no published
extent reached 0.7, so a whole-gene deletion beside a near-copy of the gene stays hard under any rule.

The [RM752 probe](probes/SV_EXTENT_THRESHOLDS.md) (2026-12-28) also tested the other three types.
The evidence for 0.7 on **inversions** holds but is thin (43 events). For **insertions** the probe
supports truvari's pair (`refdist` 500 bases and `pctsize` 0.7) on 393 events. For **duplications**,
0.7 missed too many published extents. On ten held-out chromosomes it accepted 51.9 % against 70.7 %
for deletions. At 0.6 it accepted 73.0 %, but the share of duplications matching a different event rose
from 9.3 % to 12.6 %. **Duplications match from 0.6 since 0.16** (0.7 in 0.15), one number for every length.

**The single-range readings remain unmeasured.** When a deletion, duplication or inversion row states
one range (below), the other part alone takes the type's own thresholds: a different number there could turn
a matching duplication unknown because its row states more. The numbers are named constants
because a per-module tolerance would give one row two meanings in two modules.

**`sv_extents.csv` replaces a part of the rule with the paper's own precision.** `SvExtentRow` names the
variant by `rsid` or `chrom` + `start` and the allele by its token (e.g. `<DEL:1500>`). Since 0.16 (RM751)
the token can also come from the defining `allele` in `haplotypes.csv`. Several haplotypes and a
`variants.csv` row can share one extent. The key folds the allele's case. `start_min`/`start_max` is the range
the paper gives for `start` and `length_min`/`length_max` the range for the length, each both-or-neither; the
call must fall inside a stated range after its own `cipos`/`ciend` widen it. For `INS` each range replaces its
own default part. For `DEL`/`DUP`/`INV` both ranges together replace step 3. With one range alone, the call
must fall inside it and the other part is held to step 3's thresholds by itself: a stated start leaves the
length to size similarity (shorter over longer), a stated length leaves the place to the overlap of two
intervals of the row's length. Where the stated ranges say no, step 5 decides as it does below an overlap
of 0.5. **One stated range widens only its own part**: the stated part is met by the widened call, since the
paper's range and the call's interval meet or do not, while the other part (the length, or the place, or an
insertion's start distance) and step 5's cover stay under the default and are read as written first. Met only
by widening, they answer **unknown** (`widened_only`); otherwise stating a start range would loosen the
length. A row stating both ranges has both parts met by the widened call; its cover is still read as
written first. An insertion's length is its own:
`cipos`/`ciend` widen its start only. (The pm ruled the one-range case on 2026-12-25, PROPOSAL_0_14_PT2 § 9.)
`contained_counts` is the author's call for step 5. **Refused** (by the model, so `validate` and `compile`
refuse alike): an allele that is not symbolic, names no type of the five, or carries no length; a half-stated
range; min above max; a range that leaves out the row's own `start` or the token's length (for a row matched by
`rsid`, one not stating both `chrom` and `start`, it is the described variant row's `start`, checked by the compiler); for a row matched by `rsid`, a lone `start` that is no start of the variant its rsID names (the compiler, `sv_extent_start_contradicts_variant`: a lone `start` places nothing, and one that agrees is valid), and a lone `chrom` naming no chromosome of it (`sv_extent_chrom_contradicts_variant`, the same reading); a row stating nothing
beyond its key (`REQUIRED_ANY_OF` spells that as six groups: the variant, and one of `contained_counts`, the
start range or the length range). **Warned** (`sv_extent_describes_nothing`, both modes): an extent whose allele no
`variants.csv` or `haplotypes.csv` row carries at that variant. Copy-number rows have no site to
describe (RM65).

In `sv_extents.parquet`, `variant_key`, `variant_chrom` and `variant_start` come from the matching
`variants.csv` rows alone. Only when none matches does the compiler use the matching `haplotypes.csv`
rows. Distinct keys or positions within the chosen table leave all three cells null, as does no match.
An unplaced rsID can supply the key alone. Join a haplotype by the two coordinates and its case-folded
`allele`, never by `variant_key`.

## Row models — key fields

Only the load-bearing fields are listed; read the model for the full set and validators. `?` = optional.

On variants, diplotypes, pharmacogenomic variants and every measure bin, `conclusion` is the required
detailed wording of the report's claim. An author may write the same claim for a lay reader in
`conclusion_lay` or for a table cell in `conclusion_concise`. Both optional fields come from `base.ConclusionRegisters`
and can be set independently. "The same claim" means the same finding, never a softer or stronger one: a register may
leave out what its reader does not act on. A lay wording may give an action the detailed one directs at a
professional (a prescriber's dose) as a referral to that professional, and a table cell leaves detail to the detailed
wording (S249).
Blank cells leave it unstated, and tools never supply the prose. Both registers are authored text
inside `content_signature` and neither participates in a key. A module that omits both keeps its
existing content signature and artifact digest. A study's `conclusion` records the study's own finding.
Meta-conclusions have their own scope under RM28.

**`VariantRow` → `variants.csv`.** Required `genotype`, `state`, `conclusion`.

**`direction` and `stat_significance` are one pair, and the description says what that means
(RM148).** `direction` is the sign of the reported estimate — a non-significant or borderline trend
still has one — and `stat_significance` is how far to lean on it. `unknown` on `direction` means *no
sign to record* (not assessed, or the sources conflict), never *a sign you may not act on*: writing it
for a weak trend discards the sign the paper reports and leaves `stat_significance` speaking about
nothing. Two runs of one prompt over one paper split `risk` against `unknown` on exactly that, both
green and both defensible against the older text. There is deliberately **no** member meaning *looked,
and no sign established* — that state is the pair itself, and a member for it would be a second
spelling, which is P5's overloading arriving as a synonym rather than as a conflation.

**`state`'s six members do not have equal standing, and since 0.7 the field description says so
(RM145).** `risk`/`protective`/`neutral` are current. `significant` is a significance claim rather than
a direction — write `stat_significance`. `alt`/`ref` are genotype descriptors carrying no direction at
all, which is why `derive.py` maps both to `direction=unknown` and calls them the retired descriptors.
All three stay valid and are still read: published modules carry them and the `effective_*` aliases
derive from them, so removal is major-only. The grouping is by **which axis a value was really on**,
because `state` is the Principle 5 overloading the charter names by hand — grouping `significant` with
`alt`/`ref` would say it means nothing, when it means something this column is the wrong place for. The
standing lives in the field description rather than only here, so every surface rendering
`model_fields` carries it: a consumer that passes our descriptions through verbatim is doing the right
thing, and it only works while the description is complete.
 Identity: `rsid?`,
`chrom?`, `start? (ge=0)`, `ref?`, `alts?` (needs rsid **or** chrom+start), plus the frozen `variant_key`.
Annotation: `weight?`, `negatives?`, `priority?`, `gene?`, `phenotype?`, `category?`,
`clinvar?/pathogenic?/benign?` (tri-state bool). 0.3 axes: `direction?`, `stat_significance?`,
`effect_size?`, `effect_measure?`, `effect_allele?`, `flags?` (open list, reserved names
`conditional|phased|pleiotropic` with no behaviour today), `trait_efo_id?`, `clin_sig?`. 0.4 axes: `requires_callable?`,
`acmg_sf?`, `actionability?` (`ACTIONABILITY_SEED`). 0.5: `callable_from?` — the VCF field(s) a consumer
establishes callability from (`FORMAT/DP`, `FORMAT/GQ`, `FORMAT/FT`, or `FORMAT/DP|FORMAT/GQ`), the
RM6 pointer half of `requires_callable`; same pointer grammar as `source_field`, validated on
`AuthoredModel` since the two share it. 0.5 (RM29a): `quality_from?` + `min_quality?` — the call-confidence cofactor, a
pointer at the VCF confidence field plus an **inclusive** floor below which the row's conclusion is
withheld. **Both-or-neither** (a model validator): a bound with no field does not say what must clear
it, and a field with no bound is no threshold at all, so either half alone reads as a gate that is not
one. `quality_from` shares the same pointer validator as the two above — three columns, one grammar.
Orthogonal to `requires_callable`/`callable_from`, which ask whether the position was *seen*; this
asks whether what was seen is good enough to act on. A consumer that cannot read the field
**withholds** — an unevaluable floor is unknown, never satisfied. Genotype grammar: phased `A|G` (order kept),
unphased `A/G` (must be sorted), or a single allele (hemizygous/homoplasmic). Read-time upgrade aliases:
`effective_direction`/`effective_stat_significance`/`effective_clin_sig`/`effective_pathogenic`/
`effective_benign`, `needs_upgrade`, and a materializing `upgraded()`.

**`StudyRow` → `studies.csv`.** Required `pmid` (must contain a PubMed token, or be the sentinel `NONE` with a `doi` — kept verbatim; see *The pmid/doi pair* below). Optional
`rsid`/`chrom`/`start`/`ref` — **all of them, since 0.6**: a citation row may name no variant at all
and ground the module or a binning bound instead (RM47), in which case `variant_key` is `None` and the
compiler's orphan check skips it. `population`, `p_value`, `conclusion`,
`study_design`, `stat_significance`, `effect_size`, `effect_measure`, `trait_efo_id`, and the RM11/RM12
provenance columns `doi?` (DOI grammar), `provenance_quote?`, `provenance_regex?` (must `re.compile` at
author time — a declarative pattern grammar, Principle 1). 0.5 adds the **queryable p-value**:
`p_value_num?`, the same number typed, constrained to (0, 1] — an exact `0` is a source's own
underflow rather than a probability, so it is rejected instead of stored as a confident zero.
0.6 adds **`curator?`** — who located that passage: a name, handle, or model id resolvable against
the manifest's `authorship` (S55). 0.7 adds **`statistical_test?`** — which *analysis* produced this
row's `p_value`/`effect_size`, free text like `study_design` beside it (RM140) — and
**`confidence?`/`confidence_unit?`**, how far the *citing source* stands behind this evidence link, in
that source's own units (RM160).
0.8 adds the facts longevitymap v2 tiers and sorts its evidence by (PROPOSAL_0_8_PT2 §3 items 11–17),
each optional and declared after every 0.7 column: **`sample_size?`/`sample_unit?`/`n_cases?`**
(RM325) — `sample_size` is the total analysed, cases included, and is refused without its unit
(`VALID_SAMPLE_UNITS`: `individuals`, or `lives` where a study counts each participant's parents); a
row whose `n_cases` exceeds its `sample_size` is refused. **`phenotype_class?`** (RM326) — which
*outcome* the study measured, a different axis from `study_design`; open over
`RECOMMENDED_PHENOTYPE_CLASSES` (v2's twelve), and a token outside them draws
`phenotype_class_unrecognized` once per module, naming each token with its row count.
**`ancestry?`** (RM328) — the 1000 Genomes superpopulation code(s) the estimate was measured in,
multi-valued and closed over `VALID_SUPERPOPULATIONS` (`AFR`, `AMR`, `EAS`, `EUR`, `SAS`); a
trans-ethnic study lists its codes, never `multi`, and `population` stays free text beside it.
Text alone draws `population_without_ancestry` in both modes (RM557) only for a module whose
stated or inferred taxon is human (0.16, RM742). The warning clears when `ancestry` lists the codes the paper states.
`PgsRow.training_ancestry`'s set is now derived from the same constant plus `multi`.
**`age_min?`/`age_max?`/`age_of?`** (RM329) — the age band an age-stratified estimate covers, in years
(finite, ≥ 0; either bound may be empty for an open band), and whose age it is (`VALID_AGE_OF`:
`participant`, `parent`). No refusal ties the three together. **`stratum?`/`stratum_level?`**
(RM330, the study's half) — the modifier an estimate was measured within and its level, free text,
written both or neither (`sex`/`male`, `parent_sex`/`father`). A conclusion that *depends* on sex is
`meta.csv`'s `sex` condition, a different thing. **`proxy_rsid?`** (RM331, the author's half) — the
variant the study measured when it is an LD proxy of the row's lead; the row stays filed under the lead,
`effect_allele` is the proxy's allele, and the compiler checks it against the proxy's resolved alleles.
A proxy on a row naming no variant, or equal to the row's own `rsid`, is refused. Authors never write
the r² or its population: that pair is computed. **`effect_unit?`** (RM332) — the unit of `effect_size`,
free text and verbatim, as on `gwas_effects.csv`; `StudyRow` only (the `VariantRow` half was cut), and
`weights.parquet` carries it per variant when every supporting study row that states one agrees.
For this comparison `keys.key_effect_unit` strips outer whitespace and collapses each run of Unicode
whitespace to one space, keeping case. The first stating row supplies the spelling. Disagreement
leaves the column null and raises `study_effect_units_disagree` (RM605).
`weights.parquet` also derives `eur_only_evidence` (from `ancestry`) and the outcome strip
`outcome_healthspan`/`outcome_lifespan`/`outcome_exceptional` (from `phenotype_class` through
`vocab.OUTCOME_STRIP_CELLS`), both Kleene and neither authored; COMPILER.md § Locus-level columns has
the rules.

**`effect_direction?` (0.10, RM435).** A study can record whether its `effect_allele` increases
or decreases the measured trait even when the paper gives no effect size. The closed vocabulary
is the same `increase`/`decrease` used by `GwasEffectRow`. A direction with no allele draws
`paired_field_half_stated` and the row survives. With a stated size and measure,
`study_effect_direction_disagrees_with_size` warns when the estimate points the other way.
The null is zero for `beta`, `log(OR)` and `log(HR)`, and one for `OR`, `HR` and `RR`.
An estimate at the null, `NR` or another measure with no known scale yields no verdict.

**`breed?` (0.15, RM687, S269).** The breed(s) a non-human study's animals were drawn from: free text,
multi-valued, no closed vocabulary (registries disagree, a landrace is in none and a mixed animal belongs
to none). The cell splits on `;` or `|` and **never on a comma**, so it does not use the shared
`MULTI_SEP`: 15,336 of the 19,977 names in the Vertebrate Breed Ontology hold one ("Broholmeren, Denmark
(Dog)"). Authored order is kept, blanks drop, an exact repeat is stated once, and a cell with nothing
left is unstated. `studies.parquet` carries it as a list column only when some row states one, and
reverse writes it `|`-joined. It enters `content_signature` only when stated. It is context and never a
filter: an animal's breed is what its owner says. Absent means unstated, never "any breed", and a strain
or inbred line is not a breed. A breed on a module that is human, by its stated `species` or else by its
`genome_build`'s taxon, draws `breed_on_human_module` in both modes; an unknown build with no species
withholds it.

**The pmid/doi pair (0.8, RM336) — one rule on every table that cites.** `pmid` never holds a DOI: a
cell whose only identifier is a DOI is refused, naming the DOI, the way RM50 refuses a PMC id, because
`10.1101/2025.03.01.640000` used to parse as six PubMed ids (`10`, `1101`, …) that the literature pass
looked up as the row's citations; `extract_pmids` now skips a DOI's digits, so a cell carrying a PMID
beside a DOI keeps the PMID. A work PubMed does not index (a preprint, a book, a dataset) is cited as
`pmid=NONE` — exactly that spelling; `NA`, `n/a`, `-` and `none` stay refused, with a pointer to it —
and then `doi` is **mandatory** and must carry a DOI token (`spec.DOI_PATTERN`), the same check a
stated `doi` gets anywhere. The rule lives once, as `spec.CitationPair` (a mixin carrying the `doi`
check and the pair check, with `spec.check_citation_pair` the plain function behind it); the `pmid`
grammar stays `validate_pmid_cell` on each model, because whether `pmid` is required differs between
them. Every model with a `pmid` inherits it — `StudyRow`, the binning kinds, `PharmVariantRow` and the
derived `GwasEffectRow`, the last three gaining `doi?` in 0.8 — and a test walks the model registry
and asserts that equality, with `LiteratureRow` the one named exemption (its `pmid` is the article's
digit identity, not a citation). `pmid` stays required on `StudyRow`: the sentinel is a value in the
cell, so the change is additive (P8). Two `NONE` study rows on one variant are told apart by their DOI
in the duplicate-citation check. The literature pass asks Crossref whether a `NONE` row's DOI exists
and matches its quote against the text Europe PMC holds for it (RM349), and writes neither answer to
`literature.csv`, whose rows stay keyed on a PubMed id; `just-dna-enricher hint citation --doi` reports
a PMID where PubMed has one (RM263).

- **Row-level, because the work is mixed at row granularity.** A human may read a review while an
  agent traverses its citations, in one module, in one pass, and a module-level contributor list
  cannot say which of the two located row 1400. `VariantRow.curator` exists for exactly that reason
  one table over, and the asymmetry it left was backwards: a variant row could name who decided it
  while a quote could not name who located it, though the quote is the attestation.

- **`study_design` describes the study; `statistical_test` describes the analysis, and one study runs
  several.** The two are separate axes under Principle 5, not two spellings of one. The motivating
  case is one paper reporting `OR 1.4, p 0.36` from an allelic Fisher's exact test and `OR 1.42,
  p 0.75` from a univariate logistic regression of the same variant: without the column, a row taking
  its magnitude from one analysis and its p-value from the other is byte-indistinguishable from a
  correct one, and no check can reach it — the facts it would compare are not recorded. Free text,
  open, no `RECOMMENDED_*` set, and **no gate**: requiring the pair to come from one analysis is
  unwritable until the column exists, and shipping both at once would make every published row
  retroactively incomplete. Absent means the analysis was not recorded, never that the paper ran one.
  The one behaviour it does change is the duplicate-citation warning — see
  [COMPILER § the analysis grain](COMPILER.md#one-paper-several-analyses-and-the-dedup-key-rm140).
- **`confidence` carries a source's review state unconverted, and `confidence_unit` names the
  ladder.** The case is a citation recovered from a curated source that publishes several levels of
  review of its own: CIViC serves `accepted` and `submitted` evidence on one variant, and a module
  holding both must not render them as the same row. There is no house grade for *an editor signed
  this off* — CIViC's status, ClinVar's gold stars and a miner's evidence depth are three instruments
  measuring three things — so the value is the source's own word and the column beside it says which
  instrument it is on, exactly as `ClinSigAuthorityCallRow` does one table over. A string rather than
  a number, because a number invites an arithmetic across instruments nobody can justify, and an open
  column rather than a vocabulary, because every source with a review ladder would otherwise be a
  schema bump. **A `confidence` with no `confidence_unit` is refused at the model** — `@weight-has-no-unit`,
  the standing example of a magnitude shipped without its instrument — while a unit with no magnitude
  is merely an instrument nothing was measured on, and is allowed. What acts on the pair is
  `evidence_status_currency`, the enricher check that re-asks the source whether its own judgement has
  moved; that check compares a **field** for equality, which is why the state could not stay in
  `conclusion` prose.
- **Free text, never a `machine_located: bool`.** Two-valued collapses the case that actually occurs
  — a passage an agent found and a human then confirmed — into one of two lies, and it cannot name
  *which* agent or *which* human. `Contribution.who` already reads "a name, handle, or model id".
- **It records labour, not responsibility.** An AI is not a subject of right, so the human author
  holds responsibility entirely whatever this cell says. What the column buys is that a reviewer can
  route scrutiny — the axis `Contribution.kind`'s own docstring exists for.
- **An AI curator is the documented default, not an edge case**: `Defaults.curator` is the literal
  string `ai-module-creator`.

- **`neg_log10_p` is derived, not authored.** It is materialized into `studies.parquet` (the scale a
  consumer filters and plots on — `7.3` is genome-wide significance) and absent from the CSV, the same
  "store the number, materialize the convenience" split as `allele_frequency` = AC/AN. Authoring it
  would make the human compute a logarithm to write a row down.
- **A mantissa/exponent pair was drafted and dropped.** It is the GWAS Catalog's own representation and
  it survives p-values past float64's range (subnormal below ~1e-308, exactly `0.0` below ~5e-324) —
  but that is a catalogue-of-millions problem, not a curated-module one, and two columns plus a
  both-or-neither rule is a cost every author pays for it. A value that small now reads as
  *indefinite*, not as zero.
- The verbatim `p_value` string stays (retyping or removing it is a 1.0 item), and the compiler
  cross-checks the two at 1% relative tolerance, skipping any cell that is not one definite value.

**`variant_key` is derived against the module's declared build (0.5).** `derive_variant_key`'s
`build` argument always existed and was never passed: `VariantRow._freeze_identity` stamps at row
construction, where no module is in scope, so a `genome_build: GRCh37` module minted GRCh38 VRS ids
for GRCh37 coordinates — HFE C282Y at 6:26093141 (GRCh37) got the identical `ga4gh:VA.…` as a GRCh38
module claiming that coordinate, a locus 228 bp away. `just_dna_compiler` now re-stamps after load
(`restamp_for_build`), falling back to the coordinate key and **warning that the key is
build-relative**. A no-op on GRCh38.

**`effect_allele` names which allele the effect is about, and nothing reconciles orientation.** `ref`
and `alts` plus the sign of `weight` cannot recover it — that is why the column exists — so a row whose
effect is not obvious from its genotype should carry it. Since 0.5 the compiler checks that the value is
one of the alleles the locus actually has (membership in `{ref} ∪ alts`, error under `strict`), which
catches a strand-flipped spelling; it does **not** complement an allele and rewrite it, and that blind
spot is permanent by charter — see [COMPILER.md](COMPILER.md)'s *what the compiler cannot validate*.
The sharper case is a coordinate an author carried across builds by hand: where the reference base
itself differs between assemblies, an ALT-only representation silently mis-orients, and the module then
says the wrong allele carries the effect with no error anywhere in this tier. Only a check holding the
real sequence can see it — `sequences.verify_reference_alleles` in the enricher, or, when two rows
share a key and disagree, the compiler's *inconsistent reference allele* error. So orient by an
explicit anchor, never by position alone; [RM48](RM_TOC.md) tracks the missing authoring path for an
hg19 coordinate, whose remedy is rsID recovery rather than a liftover.

**Binning rows** (`binning.py`, all subclass `MeasureBinRow`). Shared: `measure_kind` (must match the
row type), inclusive `[measure_min, measure_max]` (finite; `unresolved=True` carries no bounds — the
no-call sentinel, expected on every table but enforced only one-sidedly; see below), `conclusion`, plus `direction?`/`clin_sig?`/`phenotype?`/`trait_efo_id?`
and the `source_field?` VCF pointer plus its `source_element?` rule, plus **`pmid?` — the boundary
citation added in 0.6 (RM47)**, a free-form PubMed pointer under the same grammar as `StudyRow.pmid`,
and its **`doi?`** (0.8, RM336) under the pmid/doi pair rule above (`pmid=NONE` makes it mandatory),
plus **`measure_tiling?` — how the axis is divided, added in 0.6 (RM55)**, described below.
The bin row cites; the citation table describes, which is what keeps `StudyRow`'s provenance column set
from migrating here one column at a time. Per-kind key fields: `ActivityPhenotypeRow`→`(gene)`;
`CopyNumberRow`→`(gene, modifier_gene, effective_modifier_copy_number)`; `RepeatAlleleRow`→`(gene,
repeat_unit)`; `HeteroplasmyRow`→`(gene, reference_sequence, tissue, variant_key)` (rejects the legacy
`NC_001807` mtDNA lineage, fraction ∈ [0,1]). `validate_bins()` is a table-level check: overlapping
resolved ranges in a key group are a compile error; interior coverage gaps are warnings.

**Where a citation attaches, table by table, and the rule that decides it (S73).** *A row cites when
its claim is finer-grained than `studies.csv`' key.* `studies.csv` keys on `(variant_key, pmid)`, so a
study row attaches to a **variant** — which is right for `variants.csv`, whose rows are per
`(variant_key, genotype)` and whose claims a per-variant citation covers. It is wrong wherever a table
makes several distinct claims about one variant, because one study row would then attach to all of
them indiscriminately. That is why RM47 put `pmid` on the **bin row** rather than widening
`studies.csv`, and the same reasoning reaches one table it has not yet been applied to:

| table | its claims are per | cites through |
|---|---|---|
| `variants.csv` | `(variant_key, genotype)` | `studies.csv` — full provenance: `pmid`, `provenance_quote`, `curator`, population, effect size |
| the binning kinds | the bin's own key + `[measure_min, measure_max]` | `MeasureBinRow.pmid` on the row (RM47), with `literature.csv` describing the article |
| `pharm_variants.csv` | `(variant_key, drug, genotype, phenotype_category, annotation_id)` | `PharmVariantRow.pmid` on the row (RM132, 0.7), with `literature.csv` describing the article |

`evidence_level` is **not** the provenance handle and never was: it points at somebody else's
**grading of** evidence rather than at the evidence, and the licence row's `source`/`dataset` state
redistribution terms rather than grounding a claim. Using `studies.csv` fails on the keys exactly as
it looks like it does, which is the reason RM47 exists rather than a gap RM47 left — widening
`studies.csv`'s key would make a study row's subject depend on which table read it.

**`provenance_quote` does not follow the pointer to either site, and the omission is deliberate rather
than pending.** The row cites; `studies.csv` and `literature.csv` describe. That line is what stops
`StudyRow`'s whole provenance column set — population, `p_value_num`, `effect_size`,
`provenance_quote`, `curator` — migrating onto a citing row one column at a time. A body of clinical
claims the size of a ClinPGx draft is exactly where the question gets asked next, which is why it is
stated here rather than left implied.

**What the sentinel rule actually enforces — one side of it.** The contract is that a missing
measurement selects the `unresolved` row, so a table without one leaves a consumer with nothing to
match. The compile path enforces only the **upper** bound of that: `_validate_table_kind` counts
sentinels per bin group and refuses a *second* one in a group, and no check anywhere on the compile
path refuses **zero**. Measured: a binning table with its sentinel row deleted compiles green under
`--strict`. The presence half lives on the authoring surface — `hints._check_bins` warns *"no
unresolved sentinel row"* — and it is `not any(...)` **over the whole table**, so it is satisfied by a
single sentinel anywhere in the file. That matters wherever the key fields fragment one CSV into
several bin groups: `CopyNumberRow`'s modifier columns are part of the group key, so each distinct
`(modifier_gene, modifier dosage)` pair is its own tiling needing its own sentinel, and a file that has
one for the null-modifier group is silent about the rest. Nothing on either surface catches that — the
compile rule is per-group but one-sided, the hint is table-level. Write a sentinel per group by hand.

**`measure_tiling` — how the axis is divided, which is not what is measured (RM55, 0.6).** A closed
two-member vocabulary (`VALID_MEASURE_TILINGS` = `{quantised, continuous}`), optional, on the binning
base so it reaches every binning kind. `quantised` means the axis is a grid: two bins may not share an
endpoint, and a hole narrower than one step is not a hole. `continuous` means it is dense: adjacent
bins share an endpoint and the higher one owns it, and any positive hole is reported. It is a separate
column rather than a sixth `measure_kind` because kind answers *what is measured* and tiling answers
*how the axis is divided* — folding them is the overloaded-field anti-pattern (P5), and a product
rather than a sum.

**Absent means the kind's default, never a value** — which is what makes the column additive, so every
module published before 0.6 keeps its exact meaning:

| `measure_kind` | default tiling | shared endpoint | interior hole |
| --- | --- | --- | --- |
| `copy_number` | `quantised` | overlap error | reported only when wider than one |
| `repeat_count` | `quantised` | overlap error | reported only when wider than one |
| `allele_fraction` | `continuous` | boundary, higher bin owns it | any positive hole reported |
| `prs_percentile` | `continuous` | boundary, higher bin owns it | any positive hole reported |
| `activity_score` | *neither* (`None`) | overlap error | never reported |

`activity_score`'s third answer is deliberate and unchanged: the score is consumer-summed onto a grid
whose step this schema does not know, so an interior hole is not a claim this tier can make.
`binning.DEFAULT_MEASURE_TILING` is the table in code, derived from the three kind sets rather than
restated beside them; a consumer implementing the lookup rule reads it.

Two limits of the vocabulary, both deliberate. `quantised`'s step is **hardcoded to whole numbers** —
right for `copy_number`/`repeat_count`, which is the only place its default applies, and a limit
everywhere else: declaring it on a bounded domain like `allele_fraction` switches interior gap
reporting *off* rather than tightening it, since no hole can exceed 1. A `measure_step` column would
close it and is a full-cost authored column nobody has asked for, so it waits for the demand that
would fix its shape (P5's one-way door); a fractional bound still raises the contradiction warning, so
the realistic case is loud. And a kind that genuinely answered the two underlying questions apart —
dense but coarsely gapped — would need a third vocabulary member, which is additive and a deliberate
act.

**The tiling is per bin group, and a fractional bound settles it.** Two rows of one group declaring
different tilings are an **error** — the rules run per group, so a group has one tiling or none it can
run under — while an empty cell beside a declared one is absence, not disagreement. Where a kind would
default to `quantised` and the group carries a **bound** no grid of whole numbers can hold
(`measure_min` or `measure_max`), the group is read as `continuous` anyway and the compiler **says
that it did**, naming the group and the triggering value.

**The modifier dosage is not evidence here, and "it is a copy number too" is the wrong repair.**
`modifier_gene` and the modifier copy number are *group-key* columns: they say which table you are in,
not where a point sits on the axis being tiled. On `copynumbers.csv` the tiled axis is the SMN1 copy
number and the SMN2 dosage is the condition the bins are read under, so a fractional SMN2 value
contradicts nothing about how the SMN1 axis is divided. Letting it vote produced a **legality flip**
(one identical pair of bins refused at `modifier_copy_number=2.0` and accepted at `2.5`) and
**invented coverage gaps** on genuinely integral bounds — the same false-positive class
`activity_score` is protected from. A group whose dosage is fractional and whose axis really is
continuous declares `measure_tiling`, like any other group departing from its default.

The inference runs one way only:
fractional-ness contradicts a stated grid, integer-ness contradicts nothing, since `[0,1] [2,3]` is
what a continuous measure looks like when its author has only seen whole-number data. It fires only
against a `quantised` default for the same reason — that is the only reading a fraction falsifies;
`continuous` already agrees and `activity_score`'s `None` asserts nothing about the grid. An explicit
`measure_tiling: quantised` beside a fractional value **stands** and warns that the data contradicts
it: neither side silently overrides the other.

**`modifier_copy_number` replaces `modifier_cn`, which is deprecated (RM55, 0.6; removed at 1.0).**
VCF 4.4 §7.2 redefined `CN` to support non-integer copy numbers, so an `int` cannot hold a real
modifier dosage — and retyping is major-only, which is what the companion exists to avoid. Everything
reads `CopyNumberRow.effective_modifier_copy_number`, which returns `modifier_copy_number` if set, else
`float(modifier_cn)` if set, else `None` (`is not None`, not `or` — SMN2 = 0 copies is a real dosage).
**Setting both is an error**, not a precedence rule. `_KEY_FIELDS` keys on the effective value, so a
coalesced dosage is one spelling by the time grouping and dedup see it and the key never holds the
ambiguity. `modifier_cn` still reads and behaves exactly as before; the warning is emitted once per
table, and 1.0 inherits a removal rather than a retype.

`HeteroplasmyRow`'s **`variant_key` joined the key in 0.5** and closed a blocking gap. A mitochondrial
gene carries several pathogenic variants with different thresholds — MT-TL1 has m.3243A>G *and*
m.3271T>C, both causing MELAS — and keyed on the gene alone their bins collided and `validate_bins`
**errored**, so the module could not compile. `trait_efo_id` is in the group key but could only have
separated them by giving one disease two ontology ids. The row therefore carries optional
`rsid`/`chrom`/`start`/`ref`/`alts` mirroring `PharmVariantRow`, entering the key through `variant_key`;
optional means a single-variant table groups exactly as before (P3/P8), and `alts` is in the derivation
because MT-ATP6 m.8993T>G and m.8993T>C are one base with two alleles. (That `variant_key` was a
*property* until 0.6, when RM43 made it a stamped field so the compiler could fill a resolved
coordinate without re-keying the row; the value is unchanged.)

**On a continuous kind two bins may share an endpoint, and the higher one owns it (RM35, 0.5).** The
lookup rule a consumer implements once: *select the row with the greatest `measure_min ≤ x`* within the
group. So `allele_fraction` bins `0.0–0.1`, `0.1–0.3`, `0.3–1.0` tile exactly, a measurement of `0.1`
selects the middle row, and `1.0` selects the top one. Before this, inclusive bounds +
overlap-is-an-error + any-hole-is-a-warning were jointly **unsatisfiable** on `allele_fraction` /
`prs_percentile` — adjacent bins either shared an endpoint (error) or left a hole (warning), for any
epsilon — so every such table carried a finding forever. `measure_max` stays inclusive on **every**
kind: half-open for continuous kinds only would make one column's meaning depend on `measure_kind` (P5)
and would put the domain's top value (AF `1.0` is homoplasmy) out of reach of a closed top bin.
Since 0.6 the rule keys on the group's **effective `measure_tiling`** rather than on the kind, so a
`copy_number` or `repeat_count` table that declares itself continuous — or that carries a fractional
bound — tiles the same way; left at its default it is still a grid, so a shared endpoint there is
still a real overlap and an error. Two bins sharing a *lower* bound refuse whatever the tiling: the
tie-break has nothing to order.

**PGx rows** (`pgx.py`). `HaplotypeRow` (variant↔`allele` junction; the allele is bases or a symbolic
structural allele — see *The allele grammar* above);
`AlleleFunctionRow` (`gene`+star `allele` verbatim identity, `function_status` in `VALID_FUNCTION_STATUS`,
`activity_value?`, CN/SV conveniences; an `HLA-` gene's `allele` follows IPD-IMGT/HLA's grammar, 0.8); `DiplotypeRow` (`gene`+`haplotype_a`/`haplotype_b` canonicalized
`a ≤ b`, `conclusion`, `negatives?`/`category?` (0.8, RM322), PharmGKB `drug?`/`response?`/
`evidence_level?`, CPIC `recommendation_strength?` and `clinical_context?`); `PharmVariantRow` (`drug`+
`conclusion`, single-variant, `evidence_level?` 1A…4, `genotype?`, `phenotype_category?`,
`annotation_id?`, and **`pmid?` — the claim citation added in 0.7 (RM132)**, free-form under the same
grammar as `StudyRow.pmid`, a separate axis from `evidence_level` because one points at the evidence
and the other grades it, with its **`doi?`** (0.8, RM336) under the pmid/doi pair rule).
`HaplotypeRow` and `PharmVariantRow` also carry a **compiler-filled `alts`** since 0.6 — parquet-only,
never authored, outside the key; see *Stamped identity on the positional tables* above.

#### Open positions of a star allele (0.14, RM669)

`HaplotypeOpenPositionRow` (`haplotype_open_positions.csv`) is the second half of a haplotype's
definition: a position where any base in `allowed`, or no call, fits the named haplotype. A base outside
`allowed` still rules the haplotype out. CPIC writes an IUPAC code there (`R` at three of CYP2C19 `*2`'s
positions, 53 positions in 21 haplotypes of five genes in the 2026-12-24 snapshot), which
`HaplotypeRow.allele` cannot hold. Before 0.14 the CPIC drafter dropped those positions, and a matcher
read each as the reference base, the one convention it has for a site a haplotype does not list.

- **Columns.** `haplotype_name` (required, the haplotype-name rule), `gene?` (as on `haplotypes.csv`),
  `rsid?` or `chrom?` with `start?` (one of the two, `REQUIRED_ANY_OF`), `ref?`, and `allowed`
  (required): plain bases separated by `pgx.ALLOWED_SEP` (`,`), at least two distinct, stored
  upper-cased and sorted, so `G,A` and `a, g` are the cell `A,G` (D5). A code letter is refused, naming
  the bases it stands for (`alleles.IUPAC_BASES`, the code → bases map the drafter decodes with too);
  anything else that is not one base is refused. Like `HaplotypeRow` it carries the stamped
  `variant_key`, `authored_ident` and the compiler-filled `alts`, so a position is filled from
  `resolution.csv` and `reverse` gives the authored cells back. Every field is `since 0.14.0`.
- **Key.** `(haplotype_name, variant_key)`, with `gene` telling two rows apart only when both state it
  (RM356's rule). One row per position: two rows giving one position two base sets are two answers to
  one question. The key compares canonically (`keys.row_key`), as every table new since 0.8 does.
- **Refused across tables:** a position both defining (`haplotypes.csv`) and open for one haplotype, a
  shared rsID or coordinate where the defining row is a single-base event (an indel anchored there, or a
  symbolic allele, is another `variant_key` and no conflict). Asked by `validate` (and so by `compile`,
  through its pre-flight) after the positional fill, so an rsID-only row and a coordinate-only row at one
  place meet.
- **Warned:** a haplotype given open positions that `haplotypes.csv` does not define, under the existing
  code `star_allele_undefined`, and only when `haplotypes.csv` has rows, the existing check's rule.
- **The matcher's rule**, which is the consumer's to apply (just-dna-lite): at a listed position the
  haplotype accepts any base in `allowed`, or no call. A reader that does not read the table keeps
  today's answer (the reference base at an unlisted site) while `haplotypes.csv` keeps its rows: the
  table changes no old cell. A module that deletes defining rows to take an open row changes that
  reader's answer, one row or two; one that stated either base as two rows (CYP2C19 `*2` at rs3758581
  as `A` and `G`) makes it worse, since the reader then reads the reference `A` there and rules a G/G
  carrier out. Either such module is published once its consumers read the table (RM694).
- **Reading it.** `just_dna_compiler.compiler.table_checks.open_positions(rows)` is the one accessor:
  `(gene, name)` (the `HaplotypeKey` type, the gene through `keys.key_compared` and `None` for a row
  stating none, which reaches that name in every gene and which the caller lays over each gene's list; the
  name through `keys.key_text`, so case-folded) → a list of `table_checks.OpenSite`, one per position:
  `keys` (the row's `table_checks.site_keys(row)`, its rsID and its folded contig with `start`, each when
  stated), `allowed` (a frozenset of `keys.KeyAllele`) and `ref` (the row's reference base as a `KeyAllele`,
  stated or filled, else `None`; not part of `keys`). A reader comparing definitions (RM266) iterates
  the list to count positions and asks `OpenSite.names(defining_row)` to find the one a defining row names,
  under whichever half the two share. `table_checks.open_position_conflict(opened, defining)` is the
  refusal's rule, which the CPIC drafter asks too.
- **Why a table and not a widened `allele`.** A 0.13 reader compares `HaplotypeRow.allele` literally,
  so a code there would stop it calling the haplotype for everyone; a boolean "open" column beside a
  code fails the same way. A new table is the one shape an old reader never meets.

**`requires_callable?` on `HaplotypeRow` and `PharmVariantRow` (0.7, RM70)** — the tri-state bool
`VariantRow` has carried since 0.4, on the two PGx tables that **name a locus**, so the claim is about
a position the row itself states. It is what lets a star-allele module write down the assumption CPIC
makes and states only in prose: *a position that was not called is reference*, which is literally
`requires_callable=false` and is the whole basis of a `*1` call. It is sharpest on
`pharm_variants.csv`, which is keyed on `genotype`: the row naming the reference homozygote is
unmatchable from a variant-only callset, where absence of an ALT record is not evidence of that call.
Optional, outside the key, and `None` is not `False` as everywhere else.

Two omissions, both deliberate. **Not on `DiplotypeRow`**, which names a star-allele *pair* rather
than a locus — the same column there could only mean "the variants defining these two haplotypes were
callable", a fact about `haplotypes.csv` restated one table over where it drifts the moment a
definition is edited. One concept, one home. And **`callable_from` does not travel with it**: the two
are different axes, one saying a proof is required and the other saying where the proof lives, and a
row may require one without knowing where the evidence sits. Declaring it once in `module_spec.yaml`
was rejected for the reason RM36 and RM32 already paid for — the verdict is per locus, and CYP2D6
holds a SNP-defined allele beside a structurally-defined one inside one gene.

**The two tables may disagree at one locus, and nothing compares them — deliberately.** That is not
the `DiplotypeRow` drift the paragraph above rules out, because the questions differ: a
`HaplotypeRow` claim is about assigning the *reference haplotype* there, a `PharmVariantRow` claim is
about matching *that row's genotype*. `reference_examples/cyp2c9_warfarin_grch37` holds exactly that
shape — a haplotype defaulting to reference beside a reference-homozygote genotype that needs a
proof — so a check asserting the two agree would refuse a correct module. Do not add one; a test
compiles the disagreeing pair clean to keep it from being added.

`PharmVariantRow.genotype` (0.5) carries the axis PharmGKB actually publishes on: a clinical
annotation is stated **per genotype**, and the calls can be opposed (rs4149056/simvastatin reads
"decreased" for CC and CT, "increased" for TT). It is therefore in the dedup key
`(variant_key, drug, genotype)` — without it the real corpus was rejected as duplicate rows. The
grammar is the shared `AuthoredModel` one, so a genotype means the same thing here as on a
`VariantRow`; a haplotype-keyed annotation (`*1`) belongs on `DiplotypeRow` instead. A structural
allele (`del/del`) is now spellable — RM5 shipped in 0.6 — but ClinPGx publishes no **length** for it,
and a lengthless symbolic allele is a rule the compiler drops, so `clinpgx_draft` still declines to
write those rows and now says which of the two reasons it is.

**The HLA nomenclature grammar on `AlleleFunctionRow` (0.8, RM334).** An HLA allele is an
`allele_function.csv` row; there is no HLA table. Where `gene` starts with `HLA-`, `allele` must match
`pgx.HLA_ALLELE_PATTERN` in full: `*`, then two to four colon-separated numeric fields of at least two
digits each, then an optional expression suffix from `N`, `L`, `S`, `C`, `A`, `Q`
(`*15:01`, `*57:01:01`, `*02:01:01:02N`). "At a stated resolution" is read off the name: its field
count is the resolution, so no column states it, and a one-field name (`*15`) or the pre-2010
colon-less spelling (`*1501`) is **refused** at the model, so `validate` and `compile` refuse alike, in
both modes. The gene decides, never the name's shape: every other gene keeps the permissive
haplotype-name rule. The refusal was legal under Principle 3 because the published-module scan of
2026-11-04 found no `allele_function.csv` row with an `HLA-` gene (INTEGRATION_0_8 records it). G and P
group designations (`*01:01:01G`, `*01:01P`) are outside the grammar PT2 decided and are refused too.
In 0.10 the enricher recognizes the gene prefix case-insensitively and checks IPD-form names against
a pinned IPD-IMGT/HLA release. Earlier releases accepted general haplotype names under a lowercase or
mixed-case prefix, so those rows still validate.
Every optional authored table kind declares `HAPLOTYPE_NAME_COLUMNS` on its row model. An empty
tuple means the table has no haplotype-name fields. The PGx name validators and the enricher’s
assignment check use the same declaration. In 0.11 the check also
reads IPD-form names from haplotype definitions and diplotype pairs. These tables retain their
general haplotype-name grammar and their existing compile and reverse behavior.
See [the enricher reference](ENRICHER.md#hla-allele-assignments-on-this-host-rm350).

**`negatives?` and `category?` on `DiplotypeRow` (0.8, RM322)** are `VariantRow`'s columns of the same
names, copied with their descriptions: free text, outside the key, and `category` binds no vocabulary
on either table. They exist because a scored diplotype is often a module's headline finding (APOE ε is
scored once, as a pair) and could state neither its trade-off nor its report group. Both are authored
content, so a stated cell moves `content_signature`; an absent or empty one does not. The item was cut
to these two by the maintainer: `priority`, `actionability` and `flags` were cut, not deferred.

`DiplotypeRow.clinical_context` (0.5, RM29b) is the same shape of fix one table over: CPIC scopes a
gene/drug recommendation to a **setting**, and the settings disagree. Clopidogrel carries three
(`CVI ACS PCI`, `CVI non-ACS non-PCI`, `NVI`) where the same Poor Metabolizer diplotype is graded
`strong` in one and `moderate` in the others. It is in the dedup key
`(gene, haplotype_a, haplotype_b, trait_efo_id, drug, clinical_context)`, so the settings coexist as
distinct rows and the consumer selects its own. Deliberately **not** called `population`:
`FrequencyRow.population` is an ancestry group, and CPIC's real values are indication, age band,
prior-treatment status and dose band — one name for two axes across two tables is the P5 mistake.
Open rather than a vocabulary (every guideline body scopes differently) and whitespace-stripped on
load, since three of CPIC's live values carry a trailing space and the column is part of the key.

`phenotype_category` and `annotation_id` complete the key, and both were earned by real data. One
variant and one drug carry **several distinct annotations**: rs4149056 + simvastatin is
Metabolism/PK at level 1A, Efficacy at 3 *and* Toxicity at 1A, each with its own three genotypes.
1,199 of 17,380 (variant, drug, genotype) triples in the release map to more than one annotation —
839 separated by category, and 283 by neither category nor level, which is what `annotation_id` is
for. A source accession as identity is not novel here: `PgsRow` keys on `pgs_id` the same way. The
full duplicate key is `(variant_key, drug, genotype, phenotype_category, annotation_id)`.

**`PgsRow` → `pgs.csv`.** Required `pgs_id` (`^PGS\d+$`). Optional `trait_efo_id`, `note`, `group`,
`training_ancestry?` (list, `VALID_TRAINING_ANCESTRY`), `training_cohort`, `match_rate_floor?` ([0,1]),
`research_tier?` (`VALID_RESEARCH_TIERS`), `model`, `scoring_digest` and `weight_coverage_floor`.
The local `model` handle binds a Catalog score. Its optional `scoring_digest` pins that score: a
fingerprint of its terms, written `<algorithm>:<64 lowercase hex>`, the algorithm one of the closed
`VALID_SCORING_DIGEST_ALGORITHMS`. 0.12 defines one, `jdf1`, the format's own logical fingerprint of the
terms as the enricher materializes them; another algorithm joins as a member, never as a rename.
The weight-based floor takes precedence when both floors are set. The count-based `match_rate_floor`
is deprecated in 0.12 and scheduled for removal at 1.0.

## The consumer join contract — three states, and the one that gets collapsed

A module supplies the annotation; the consumer supplies the measurement it is joined against. That
split leaves one obligation on the consumer's side of the seam, and it is normative rather than
advisory, because getting it wrong turns a correct annotation into a wrong report:

**A conforming consumer MUST distinguish a covered reference call from a no-call before asserting any
reference or absence interpretation, and MUST NOT read "absent from a variant-only callset" as
hom-reference.** Absence from such a callset means *either* that the site was callable and matched the
reference *or* that it was never callable at all. Collapsing the two fabricates a confident reference
genotype the data does not support — and for a recessive carrier row, or for the reassurance that a
pathogenic variant is absent, that fabrication runs in the dangerous direction: it is the difference
between "screened negative" and "not screened".

This is the tri-state rule the rest of the schema already obeys (`None` is never `False`), one level
down and pointed at the consumer. Five columns exist so a module can say where it applies, and none
of them measures anything:

| Column | Says |
|---|---|
| `VariantRow.requires_callable` | the *absence* of this variant is the informative call, so a consumer without callability data withholds the conclusion rather than asserting the reference one |
| `HaplotypeRow.requires_callable` / `PharmVariantRow.requires_callable` (0.7) | the same claim on the two PGx tables that name a locus. `false` is the one CPIC's star-allele system makes — an uncalled position is read as reference, which is what a `*1` call rests on — and writing it down is the point: the assumption existed only in the upstream's prose. Blank is not `false`. Not on `DiplotypeRow`, which names a pair rather than a locus |
| `VariantRow.callable_from` | which VCF field(s) the proof of callability lives in (`FORMAT/DP`, `FORMAT/GQ`, `FORMAT/FT`, `FORMAT/DP\|FORMAT/GQ`) — a pointer, never an expression |
| `VariantRow.quality_from` + `min_quality` | the floor below which what *was* seen is not good enough to act on. A consumer that cannot read the field **withholds** — an unevaluable floor is unknown, never satisfied |
| `MeasureBinRow.unresolved` | the no-call sentinel on every binning table: a missing measurement selects it and **never** the lowest or reference bin. Contractually expected, but only the authoring hints enforce its presence — see the binning note below |

### A row asserts something about a (locus, genotype) PAIR — and one rsID can produce rows for pairs the author never wrote (0.6, S33)

The second obligation on the consumer's side, and the one a reader of `weights.parquet` alone cannot
infer: **a row states its conclusion about the pair of (that locus, that genotype), and where a
one-to-many rsID expanded, only the member whose alleles can carry the genotype asserts anything at
all.** The others are not markers, flags or malformed rows. They are ordinary rows — real coordinate,
real reference allele, the module's own conclusion — describing a pair the module never made a claim
about.

The mechanism is the expansion described in [COMPILER.md](COMPILER.md) § Resolution: an rsID that
resolves onto N loci is paired with each of them, so K authored genotypes at that rsID become K×N
rows. ClinVar's reciprocal duplication/deletion pairs are the common instance — one rsID over
`T→TA` and `TA→T` at one position — and there a genotype written for the duplication lands beside the
deletion's `ref=TA` as a **well-formed reference homozygote**. A consumer joining by position is
unaffected, which is why this went unnoticed: nothing matches that row. A consumer doing anything else
— classifying rows, counting them, or asking "what does this module say about someone who is reference
here" — reads it as a statement, and it is a false one. The reporting consumer that found this had
2,579 such rows queued into a genome's pathogenic section, caught before rendering.

**The expansion is not going to be filtered, and the reason is in the source data.** `alts` comes from
a source that publishes submitted alleles, so a genotype not fitting a locus is at least as often a
gap in that source as a defect in the module — which is why the membership check unions `{ref} ∪ alts`
across the loci rather than testing each one. Dropping the non-fitting member would also change what
`reverse_module` reads back, which Principle 7 forbids. So the rows stay, and this paragraph is the
contract instead.

**What an artifact tells you, at two levels.** `manifest.compilation.expanded_keys` and
`expanded_rows` say whether a module contains expansion rows and how many (both `None` where
resolution did not run — never `0`, which would mean "looked and found none"), and
`manifest.compilation.warnings` carries a sentence per expanded rsID. That is the artifact-level
answer, and it deliberately does not substitute for the row-level one.

**The row-level answer is two columns on `weights.parquet`: `locus_index` and `locus_count` (0.6,
RM87).** `locus_count` is how many loci the authored key resolved onto — `1` on any row that was not
expanded, `N` on every member of an `N`-way expansion — so **`locus_count > 1` is the predicate**, and
a consumer holding one row can apply it without looking anywhere else. `locus_index` is that row's
0-based ordinal within its expansion, which lines a weights row up with its `resolution.csv` row so
the parquet and the lookup table are jointly readable — **on a `strict` compile**, where the two
numberings coincide by construction. Under `best_effort` a locus the genotype contradicts is dropped
before the ordinal is taken (that drop is itself a `strict` refusal), so the ordinal counts within
what survived. Read the pair together: `locus_index` alone is `0` on a non-expanded row *and* on the
first member of every expansion, which is exactly the under-determination the pair exists to remove.

**And read the predicate against a run that resolved.** `locus_count` defaults to `1`, so a module
compiled with no `resolution.csv` reads as "nothing expanded" when the honest answer is "nothing was
checked". `manifest.compilation.expanded_keys` is the tri-state that separates them — `None` where
resolution did not run — and a consumer scanning for expansion rows should gate on it, exactly as it
already gates the artifact-level counts. The rows in that case carry no coordinate at all, so a
position join excludes them anyway; the gate matters to anything that counts or classifies rows.

Both are `pl.UInt32`, compiler-managed and stamped at the expansion — no author writes either, an
authored cell of that name is overwritten, and `reverse_module` does not re-emit them into
`variants.csv`. Both are **outside `content_signature`**: they record what resolution did, not what a
human wrote, so adding them moved no module's authored identity (only a recompile's `artifact.digest`,
which Principle 4 already scopes to a fixed `compiler_version` and recorded toolchain).

The consumer-side workaround this replaces — withholding on a locus whose `ref` differs from its
siblings' — was **partial**: it catches the ClinVar dup/del shape and nothing else. A same-`ref`
expansion is real: `--keep-par-twin` records a pseudoautosomal locus on both X and Y with identical
alleles, and a paralogous rsID can name two positions carrying the same reference base. The column
does not have that gap.

### `*` in a call — the same rule arriving as a spelling (0.6, RM59)

The obligation above is usually met by reading `DP`/`GQ`/`FT`. There is one case where the callset
states it outright, in the genotype itself, and it is easy to drop: VCF's `*` — *"allele missing due
to overlapping deletion"* (§1.6.1.5). It is what any joint-called VCF writes at a site some deletion
called elsewhere overlaps, so `ALT=A,*` with `GT=0/2` is ordinary data rather than an edge case.

Since 0.6 a `genotype` may name it, so a module can carry a row about such a call
(`base.genotype_allele_ok`; `alleles.UNOBSERVABLE_ALLELE`). The unphased pair is written sorted like
every other, and `*` sorts first — `*/A`, not `A/*`.

**A conforming consumer MUST NOT drop a `*` from a call and read what remains as the whole genotype.**
Dropping it turns `*/A` into a single observed `A`, which reads as reference-like at a heterozygous
site and takes the reference conclusion — the same "not screened" reported as "screened negative" that
the paragraph above forbids, arriving through a spelling instead of through a missing record. And
because it is a spelling, `requires_callable` does not catch it: the row *is* present, so nothing looks
absent.

**The rule is the house algebra applied at the join.** A `*` member is **unknown**, never reference and
never a mismatch:

- Matching a module's `genotype` against a call carrying `*`, the `*` member matches **nothing** and
  contradicts **nothing** — it withholds. The observable members are still matched normally, so
  `*/A` against a row about `A/A` is *unknown*, and against a row about `C/C` it is decidably **false**
  (Kleene: `unknown AND false` is `false` — the observed `A` already settles it).
- A call whose members are **all** `*` observed nothing at that position; treat it exactly as a no-call.
- A module that says nothing about `*` — which is nearly all of them, since it describes a *sample* and
  a module carries none — leaves a `*`-bearing call **unresolved for that row**. Withhold the
  conclusion; do not fall through to the reference one.

The compiler applies the same reading internally, which is where the rule is enforceable rather than
merely stated: `resolution.hosting_verdict` drops a `*` member before comparing a genotype to a locus —
on **both** sides, so a `*` in the record's own ALT list is ignored the same way — and the *rest* of the
call is still judged, so `*` never reads as a contradiction and never masks one (see
[COMPILER.md](COMPILER.md)). `*` is deliberately **not** a symbolic allele — those name a variant whose
sequence is unspelled, and `*` names no variant at all — so none of RM5's machinery touches it, it
carries no length, and it mints no VRS allele id.

Two corollaries worth stating because each is a real collapse someone has shipped. A measurement that
is *present but matches no bin* is a third thing again — "no matching bin", not `unresolved` — and the
remedy is authoring the reference bin explicitly, since the compiler cannot detect a missing edge bin
without a domain floor (see `binning.validate_bins`). And combining these states uses **Kleene**
semantics, not withhold-on-any-unknown: `unknown AND false` really is `false`, so an ε4-gated
conclusion is decidably false at ref/ref whatever the call quality was.

The format carries no per-sample coverage and never will — the three-state call is derivable from
standard VCF fields (`DP`/`GQ`/`FT`, or a gVCF reference block), which is why this is a contract on the
consumer and a set of pointers in the module rather than a table.

### Reading the VCF the pointers point at (0.6, from the VCF 4.4 audit)

Four columns above name fields in a file this format never sees, so the rules for reading that file are
part of the same contract. Each of these is a real way to get a well-formed number and a wrong answer,
and none of them is detectable by any offline gate.

**A QUAL floor cannot be read on the evidence a `requires_callable` row is decided from (RM313).** VCF
§1.6.1 item 6 (the same in 4.4 and 4.5) makes QUAL the Phred-scaled confidence in whatever ALT asserts:
where ALT is `.` it is `−10log10 P(variant)`, so a high QUAL there is a confident *reference* call, and
QUAL does not invert. A `requires_callable` row is decided from a reference record, usually a gVCF `<*>`
block, and such a block conventionally carries QUAL `.`. So `quality_from=QUAL, min_quality=30` there is
a check that **cannot run**: the row either always withholds or, if the consumer skips a missing value,
is never gated. On a joint-called site record QUAL is also a site-level number, not this sample's. No
replacement field is named, because what a caller writes on its reference blocks varies and the spec
reserves no per-sample reference-confidence key; `GQ`, which this paragraph used to recommend, is
conditioned on the site being variant. The compiler warns (`qual_floor_on_reference_evidence`) and does
not refuse. **Until 0.8 this paragraph said the opposite** (RM57's reading, that a high QUAL on the
reference record means "probably variant"); the 4.4 audit carries the dated correction.

**Reference evidence is a block, so callability is interval containment and the depth field is
`MIN_DP` (RM57).** A gVCF states reference confidence as one `<*>` record spanning a range, not one
record per base. A consumer joining `callable_from` on position equality will find nothing at most
covered positions and read it as a no-call. And `DP` on such a record is the block *average*: a DP of 25
over 14 bases is compatible with an uncovered base inside them, which is precisely the case
`requires_callable` exists to catch. `MIN_DP` is the block floor and is what a callability threshold
should be stated against.

**A block's extent is per sample: `FORMAT/LEN` first, `INFO/END` only where `LEN` is absent (RM314).**
VCF 4.5 moved the extent to FORMAT `LEN` (§5.5, Table 2) and made INFO `END` *"the maximum end reference
position"* over every sample's `LEN` (§1.6.1), keeping END only as the fallback when LEN is missing. In
`1 100 . A <*> . . END=199 GT:MIN_DP:LEN 0/0:30:100 0/0:30:10`, sample one called 100–199 and sample two
called 100–109. Read from `END`, sample two is credited with position 150, and a `requires_callable` row
there reports a confident absence at a position nobody called, the dangerous direction. A single-sample
gVCF, and every 4.4 file, has `END` equal to the sample's own extent, so the rule changes nothing there.
§5.5 also sets `GT` to `.` (and drops every other FORMAT field but `LAA`) at a position a sample's own
earlier `<*>` block already called. A `.` inside that sample's block is the block's call, so the
evidence to read is the block's, not a no-call.

**A measurement that spans several bins has no state, and the placeholder is to withhold (RM56).**
`RUC` travels with `CIRUC` and `CN` with `CICN`, and a missing bound on either means *unbounded*
(§3) — so a repeat or copy-number measurement is an interval, and `reference_examples/
htt_repeat_expansion` has three thresholds inside a 14-count window for it to cross. The three states
above do not cover it. Until a policy vocabulary lands (0.7, with the rest of the repeat work), a
conforming consumer that reads an interval touching two or more bins **withholds**: it does not pick
among them, and it does not fall back to `unresolved`, which claims that no measurement was available.
The compiler warns on any such table.

**Compare in float32, not float64 (RM62).** §1.3 makes every VCF `Float` a 32-bit IEEE-754 value, while
every bound and floor here is a Python float64 parsed from the decimal the author typed. Widening a
float32 is exact but not value-preserving against that decimal, and **which way it moves depends on the
decimal**: a VCF `0.1` widens to `0.100000001490116…`, strictly **above** an authored `0.1`, while a VCF
`0.9` widens to `0.899999976158142…`, strictly **below** one. Both directions lose a row. Upward, an
**inclusive `measure_max`** (`0.1`, `0.3`, the `mt_heteroplasmy` boundaries) is missed by a value that
reads as equal in the source file; downward, a `measure_min` drops that value into the bin beneath, so
neither bound is the safe one and `min_quality` against a float32 QUAL is the same shape again. The rule
is to **compare in float32** — narrow the bound the same way the measurement was narrowed
(`struct.unpack("f", struct.pack("f", bound))[0]`, or `numpy.float32`) and compare the two. Rounding to
float32 is monotone, so where the measurement really is a float32 read — the case the spec describes —
that comparison is exact whichever way the decimal moved. Against a value that never went through
float32 it is a *narrowing* rather than an identity: it errs toward admitting the boundary
(`float32(0.30000000000000004) == float32(0.3)`), which is the direction to err in for an inclusive
bound. Narrowing only the bound is **not** the rule, and that is the direction that loses a row:
a consumer parsing the text cell straight to float64 meets a narrowed downward-rounding upper bound
that rejects a value the naive comparison would have matched, which is this defect pointed the other
way. Nor is an epsilon the rule: that is a guess about magnitude and this is an exactly-known
representation. The schema keeps decimal bounds deliberately: the DSL exists for the human, and the
parquet already carries the machine form.

**A pipe in a `variants.csv` genotype means "phase recorded but unaddressable" (RM63).**
VCF defines allele order only *within* a phase set — §1.6.2 adds PSL precisely because with PS a
genotype "isn't connected to any specific haplotype (i.e. first or second)" — and there is no global
first homolog. This format has no phase-set column, so an authored `A|G` and an authored `G|A` are
distinguishable to the schema and indistinguishable to any consumer, and two rows both written `A|G`
assert nothing about being in cis. The order is still preserved byte-for-byte through the round trip
(Principle 7) and `flags: phased` still records that the call was phased; neither says which homolog.
A module that genuinely needs cis/trans says so with `diplotypes.csv`, which names haplotypes. The
claim is about the **homolog**, not about zygosity: `1|1` is an ordinary phased homozygous call and the
grammar accepts its transcription, so "a pipe means heterozygous" — which this passage used to say, and
which the comment above `_validate_genotype` still says — is false of `C|C`. The printed column
descriptions carry the narrower reading; the comment is due the same edit.

**Splitting a genotype cell is `alleles.split_genotype`, and a consumer must not sort the result
(S30).** `weights.parquet` stores `genotype` as the allele **list** this function returns, in authored
order; the 0.4-family tables store the cell verbatim as a string, so a consumer joining either family
to a VCF meets two representations of one concept and the split is invisible until the join raises.
The rule therefore lives in one place rather than being re-derived from the paragraph above: it was
private to the compiler until 0.6, and a consumer reimplementing it from prose got it wrong twice in
opposite directions, with no failing run either time to say which was right — sorting raises nothing,
it just matches a quietly larger set on phased data. Note which argument decides it. Whatever a pipe
*means*, the compiler does not sort, so a reader that does is the one giving the artifact two
spellings; self-consistency settles it and is stable under RM63. The parquet asymmetry itself is
[RM81](ROADMAP_1_0.md#rm81--one-artifact-spells-a-genotype-two-ways) — unifying the representation is a
retype of a published column, so it waits for 1.0.

**Two alleles is the ceiling, and VCF's is not (RM67).** §7.2 permits any ploidy and adds *partial*
phasing on top of it — `GT |0|0/1/2`, where the leading indicator is optional and each separator says
whether that allele is phased with the one before it. The genotype grammar here caps at two and
refuses a mixed separator, which is a deliberate generalization rather than an oversight: a module
annotates human loci where diploid is the upper bound, and the two narrower directions are already
carried (the single-allele arm spells a haploid or hemizygous call, and the compiler warns when a
two-allele genotype lands on MT or non-PAR Y). Nothing is queued against it; the spec's own polyploid
example is a tandem duplication carrying SNVs, so a CNV-aware consumer meeting one is what would
reopen the question. The three refusals say all of this in-line — an author holding a real triploid
call should be able to tell a decision from a typo.

**The VCF `ID` column is a list, and `rsid` is one variant (RM64).** §1.6.1.3 defines ID as a
"semicolon-separated list of unique identifiers", so a real record may carry `rs123;rs456`, or an rsID
beside a COSMIC id. `validate_rsid` accepts exactly one, which is right for the authored side — a row
should name one variant — but it means a consumer joining on `ID` must split on `;` first. Joining the
raw column matches nothing on any multi-id record.

### The VCF pointer columns — namespace and cardinality (RM53/RM54/RM61, 0.6)

Three authored columns point into a VCF: `MeasureBinRow.source_field`, `VariantRow.callable_from` and
`VariantRow.quality_from`. Until 0.6 all three took a **bare token**, and a bare token does not
identify a VCF field.

**A VCF field is identified by its namespace.** INFO and FORMAT are two reserved-key tables that
overlap deliberately, and they collide on `DP`, `AD`, `ADF`, `ADR`, `MQ`, `AF`, `CICN` and — new in 4.4 — `CN`.
`INFO/DP` is the cohort's combined depth and `FORMAT/DP` is this sample's; `INFO/AF` is the cohort
allele frequency of an ALT and `FORMAT/AF` is this sample's fraction of it; `INFO/CN` is
allele-specific copy number where `FORMAT/CN` is the sample's total, so the two differ by a factor of
the ploidy. Where both readings are type-compatible — and for `DP`, `AF` and `CN` they are — nothing
detects the confusion: the consumer reads a well-formed number of the wrong kind and bins it without
error. Both shipped reference examples that used these columns were wrong this way, and
`mt_heteroplasmy`'s `source_field=AF` would have reported a carrier as asymptomatic on the strength of
how rare the variant is in a reference panel.

So the pointer grammar now accepts the **qualified** form (`INFO/DP`, `FORMAT/REPCN`,
`INFO/DP|FORMAT/DP`). A bare key is still legal and still means *unqualified* — widening only, so
nothing published breaks — and the compiler **warns** whenever a bare key is one of the known
collisions. Nothing is defaulted: reading `callable_from` as FORMAT and `source_field` as INFO would
convert *unstated* into a *stated* answer, and it would have been wrong for `mt_heteroplasmy` on the
very first module. The same release also widened the key charset to the spec's own
(`^([A-Za-z_][0-9A-Za-z_.]*|1000G)$`), which the old grammar refused: a dot is legal inside a key and
`1000G` is a key the spec reserves by name.

**A VCF field is described by its cardinality.** `Number` says how many values come back and what each
one is *of*: `A` is one per ALT, `R` one per allele **reference first**, `G` one per genotype, `P` one
per GT allele, `.` unbounded. A pointer at `AD` therefore returns *n+1* integers of which none is the
answer. `MeasureBinRow.source_element` (0.6) says which one, from a closed set of **named rules** —
`largest`, `largest_alt`, `smallest`, `smallest_alt`, `sum`, `sum_alt`, `annotated_alt`, `reference` —
applied by the consumer. An **index** (`AD[1]`, `REPCN[max]`) was refused: it is the first line of an
expression grammar, which is what Principle 1 exists to keep out and the reason these pointers were a
bare token to begin with. A named rule is data, it terminates, and it needs no evaluator.

**"Element" is one of the values the field carries for a record, which is wider than a `Number` slot
and deliberately so.** A caller may pack several values into a single cell — ExpansionHunter reports
both repeat alleles in one `REPCN` cell as `17/42` — and a rule that only spoke about `Number` would
have had nothing to say about the case it was built for. How multiplicity is encoded is the caller's
business and this tier holds no opinion on it (P2); which of the values the annotation means is the
module's, and that is all `source_element` states.

**A local-allele field is resolved through `LAA` before any rule is applied (RM316).** VCF 4.5 gives
every `A`/`R`/`G` FORMAT field a local equivalent (`LAD`, `LPL`, …, `Number` `LA`/`LR`/`LG`) whose values
follow the sample's `LAA` list rather than the ALT list (§1.6.2). With ALT `A,C,T,<*>` and `LAA=2,4`,
`LAD=20,30,10` is REF, `C`, `<*>`, so ALT `C` (ALT index 2) is `LAD` element 1. A module keeps pointing
at the global field (`FORMAT/AD`). A consumer whose merged file carries only `LAD` resolves it to `AD`
through `LAA`, as the spec itself recommends, and applies the rule to that. Applied to `LAD` directly,
`annotated_alt` reads another allele's depth, well-formed and wrong. A `local_annotated_alt` rule is
refused: it would make the module describe how the consumer's file was merged (P2).

The reference-inclusion trap is written into the vocabulary rather than left to a footnote. On a
`Number=R` field the reference is element zero, so "the larger of the two" has two answers; every
ranging rule therefore comes in a pair — the bare name counts the reference element, the `_alt` name
does not — and on a field with no reference element (including a packed cell of the sample's own
alleles) the two coincide. Per-member prose lives in `vocab.ELEMENT_RULE_MEANINGS` and reaches an
author through the vocabulary marker, which means through every generated surface at once: the
whole-schema `authoring_reference()["vocabulary_notes"]` block, the `notes` key beside the members on
each field that binds the vocabulary, and `just-dna-compiler describe <kind>`, which is the command an
author filling one table actually runs. `htt_repeat_expansion` now authors
`FORMAT/REPCN` + `largest`, which is the clinical rule for a dominant repeat expansion: *the longer of
the two alleles*, whichever of them happens to be reference-length.

**`callable_from` and `quality_from` have no companion column, deliberately.** Both can name a
multi-valued field (`FORMAT/AD`), and no module does; under the 0.6 charter amendment a `variants.csv`
column is the most expensive kind of addition this format makes, so the two names are **reserved**
(`vocab.RESERVED_NAMES_0_4`) against a real case rather than built against a hypothetical one. Adding
one later is additive and minor-legal, and everything that reads the relation
(`vocab.VCF_POINTER_COMPANIONS`) is generic over it. The compiler's cardinality warning is scoped to
pointers that *have* a companion for the same reason: telling an author to fill a column the schema
does not have is a finding no edit could clear.

**What the compiler declines to say.** `vocab.VCF_FIELD_NUMBER` transcribes the spec's own reserved keys
and nothing else, and the spec is **VCF 4.5**: Table 1, Table 2, and the keys §3 and §4 reserve for
structural variants, copy number and tandem repeats (`RUC` among them), including 4.5's `LEN`, the
local-allele family and the named base-modification aliases. A key a later version adds is unknown
until it is transcribed, and unknown withholds (RM315). A caller's private key — `REPCN` is ExpansionHunter's, not the spec's — has no
cardinality this tier is entitled to assert, and a bare key whose two namespaces disagree (`CN`) has
none either. Unknown withholds; asserting one would be a source convention wearing a fact (P2). Two
consequences worth naming. `FORMAT/AF` is emitted by every caller and reserved by none, so the
heteroplasmy pointer earns no cardinality warning even though it really is `Number=A` in practice —
which is why the reference example authors `annotated_alt` explicitly. And an element rule sitting on
a field the spec calls **single**-valued is *not* warned about either, which looks like the mirror of
the check and is not: a `Number=1 String` cell is exactly how a packed multi-value field is declared,
so the flag would fire on the correct authoring of the flagship case. The distinction turns on `Type`,
which this tier does not model, and where it cannot decide it withholds.

### The measure lookup a conforming consumer implements — the second normative obligation (0.6, S58)

The genotype half above tells a consumer what to do with a *call*. The binning family —
`repeat_alleles.csv`, `copynumbers.csv`, `heteroplasmy.csv`, `activity_phenotype.csv`, all four built
on `MeasureBinRow` — needs the other half: the consumer supplies a **measured quantity** and the module
supplies the row that quantity falls in. One lookup serves all four, and it is stated here because
until it was, an author could write a correct heteroplasmy module and have no way to learn that nothing
downstream would read it.

**Be plain about the state of play: this is specified ahead of its consumers.** As of 2026-08-20 no
consumer we can check implements it — `just-dna-lite`, the reference consumer, reads the four tables
only to count their rows. Authoring one of these tables is still worth doing (the module is the durable
artifact and the lookup is thirty lines), but until a renderer exists, prose in the README is what
reaches a reader, and an author should be told so rather than left to discover it.

**The rule.** Given a measured value `x` of a known `measure_kind`:

1. **Scope to the group.** Bins partition by the table's own key columns plus `trait_efo_id` —
   `(gene, repeat_unit)` for repeats, `(gene, modifier_gene, effective_modifier_copy_number)` for copy
   numbers, `(gene, reference_sequence, tissue, variant_key)` for heteroplasmy, `(gene,)` for activity
   phenotype. `just_dna_format.binning.bin_groups` is that partition, and `validate_bins` enforces
   non-overlap **within** a group only, so scoping wrongly is how a consumer meets an overlap the
   compiler passed.
2. **Select the row whose `[measure_min, measure_max]` contains `x`.** Both bounds are **inclusive on
   every `measure_kind`**; a null bound is open (`-inf` / `+inf`); `measure_min == measure_max` is a
   sharp value and legal.
3. **Where two rows contain `x`, take the greater `measure_min`.** This is reachable only under
   `continuous` tiling, where adjacent bins share an endpoint and the higher one owns it. Under
   `quantised` a shared endpoint is an overlap error, and so it is for `activity_score`, which tiles as
   neither — so on those the containing row is unique. Equal *lower* bounds are refused on every kind,
   because this tie-break has nothing to order.
4. **Compare in float32**, per RM62 — the rule and the reason it is not "narrow the bound" are in
   [*Reading the VCF the pointers point at*](#reading-the-vcf-the-pointers-point-at-06-from-the-vcf-44-audit)
   above. It bites hardest here, because a bin boundary is exactly the round decimal an author picks.
5. **A missing measurement selects the `unresolved` sentinel row** — the row with `unresolved=true`,
   which carries no range at all — and **never** the lowest bin, the reference bin, or nothing. This
   is the tri-state rule again: no measurement is unknown, and unknown is not zero.
6. **No row contains `x` → withhold.** Do not fall back to the nearest bin. Under `quantised` this is
   expected at a value off the grid; under `continuous` `validate_bins` reports interior holes as
   warnings, so a gap that reaches a consumer is one the author was told about.
7. **`trait_efo_id` multiplies the answer, it does not disambiguate it.** Overlap *across* traits is
   legal and means pleiotropy, so a measurement legitimately selects one row **per trait**. A lookup
   returning a single row is wrong on the pleiotropic case.

**Where the measurement comes from is the module's hint, not its claim.** `source_field` names the VCF
field to read (`FORMAT/REPCN`, `FORMAT/AF`, `INFO/CN|FORMAT/DS`) and `source_element` says which of its
values when the field carries several (`largest_alt`, `sum`, `annotated_alt`, …) — a named rule, never
an index, and never an expression. Both are pointers: the measurement is the consumer's, and a consumer
that cannot read the named field withholds rather than substituting one it can.

**What the module still never contains** is the measurement itself. That is the data-agnostic line, and
it is why this is a contract rather than a feature: the bins are the annotation, the value is the
sample, and only the consumer holds both.

## Allele identity — the VRS allele id (0.5)

`vrs.derive_vrs_allele_id(chrom, start, ref, alt, *, build="GRCh38") -> str | None` mints a GA4GH VRS
**allele id** (`ga4gh:VA.<32-char digest>`) — a *content-addressed* name for one allele at one place on
one reference sequence.

**It names its build.** The sequence is addressed by its **refget accession**, which is the digest of
the reference sequence itself, so GRCh38 and GRCh37 mint distinct, correctly non-colliding ids. That is
the property RM15's parking note demanded before coordinate identity could be reconsidered, which is why
this is not another entry on the parked pile — see [ROADMAP.md](ROADMAP.md).

**Stdlib only.** The digest is `sha512t24u` over a compact canonical JSON — about twenty lines of
`hashlib` + `base64` + `json`. The format tier gains **no dependency** (it stays pydantic + cryptography),
and a verify-only consumer can recompute the identity offline. Verified rather than assumed: the ids this
mints are byte-identical to the ones `ga4gh.vrs` 2.3.3 computes *and* the ones the live gnomAD API
returns, asserted against a committed ground-truth table.

**Substitutions only, on purpose.** It returns `None` for an indel, an MNV, a multi-allelic cell, a row
with no coordinate, and a contig outside the primary assembly. A VRS allele id is defined over the
*fully justified* allele; for a single-base substitution justification is a provable no-op, but for an
indel it needs the reference *sequence*, which this tier has no access to and will never fetch
(Principle 2). Minting an unjustified indel id would emit a `ga4gh:VA.…` that *looks* interoperable and
silently is not — worse than minting nothing. Indel ids are minted upstream in the enricher and passed
through as data.

`REFGET_GRCh38` (the 24 primary contigs + MT) and `REFGET_GRCh38_LENGTHS` are committed constants, so
minting needs no `seqrepo`, no sequence store and no network. They are remote-*sourced* reference data
frozen into the schema tier, which would normally be a staleness hazard — here it is not, because a
refget accession is the **digest of a sequence that cannot change**: GRCh38's primary contigs are
immutable, so the correct value is fixed forever and the only possible defect is a typo. That is what
the `@integration` re-derivation guards, and it is what makes this unlike a ClinVar snapshot, which
genuinely ages. An `@integration` test re-derives them from
the public seqrepo REST, because a mistyped accession would mint well-formed ids for the *wrong sequence*
and nothing downstream could detect it. Asking for a build with no table raises `UnsupportedBuildError`
rather than quietly answering in GRCh38.

`just_dna_format.vrs.REFSEQ_GRCh38` maps versioned RefSeq accessions to the chromosome names used
as keys in `REFGET_GRCh38`. For example, `NC_000001.11` maps to `1` and `NC_012920.1` maps to
`MT`. A host that accepts RefSeq contig names can use the same table as the enricher's FASTA reader
with only the format package installed.

### The rest of the module's public surface

`derive_vrs_allele_id` mints **one** id, but `resolution.csv`'s `vrs_id` is a *cell* — a comma-joined
parallel array of `alts`, one member per ALT, empty where nothing was minted. That codec is public,
because every consumer that reads the column has to agree on it and a second implementation of
"split on commas, keep the holes" is a second chance to lose the alignment:

- **`split_vrs_ids(value) -> list[str | None]`** — the cell → one entry per ALT, `None` for a hole.
  `join_vrs_ids` is the inverse. The pairing with `alts` is positional, so a member is only
  interpretable beside the ALT at the same index; this is what lets the compiler's verify pass give
  each ALT its own verdict, and what makes a swapped pair a mismatch rather than an invisible desync.
  A consumer counting identity coverage counts **slots**, not rows: a two-ALT row where only the
  substitution minted is `(2, 1)`.
- **`validate_vrs_id` / `validate_vrs_allele_id` / `validate_vrs_id_list` / `validate_caid`** — the
  grammars, shared by every model that declares one of these columns, so `ga4gh:VA.…` means the same
  thing in every table. **The first two answer different questions and the split is deliberate**:
  `validate_vrs_id` is well-formedness alone (`ga4gh:<TYPE>.<digest>`, any of the five identifiable
  VRS types) and stays lenient, so it rejects the *malformed* rather than the unfamiliar;
  `validate_vrs_allele_id` additionally requires `ga4gh:VA.`, and is what
  `ResolutionRow.vrs_id`/`FrequencyRow.vrs_id` run. Those columns name **one allele per ALT** and
  their value is recomputed with `derive_vrs_allele_id`, so a location (`SL`) or sequence (`SQ`) id
  there could never verify — it used to load and then surface downstream as a *mismatch*, i.e. as
  corruption, which is the right severity with the wrong explanation.
- **`is_substitution(ref, alt)`** — the predicate behind minting's "substitutions only" rule, exposed
  so a caller can ask *before* getting a `None` back and having to guess which of the several reasons
  applied.
- **`VRS_SPEC_VERSION` and `vrs_spec_release(value)`** (0.8, RM304) — which VRS rule an id was minted
  under. The id rule changes at a VRS **minor** (2.1 re-ids some ambiguous insertions), so a version is
  compared at `major.minor`: `vrs_spec_release` reads `"2.0.1"` (the library's spelling) as `"2.0"`,
  answers `None` for an unstated cell, and hands back an unreadable value untouched so it equals no pin
  and is quoted whole. The enricher stamps `ResolutionRow.vrs_spec` through it and the compiler's verify
  pass compares through it; `VRS_SPEC_VERSION` is the rule `derive_vrs_allele_id` implements and the
  module's pin (`manifest.compilation.vrs_version`).
- **`normalize_chrom` / `refget_accession`** — contig spelling and the accession lookup.
  `refget_accession` **raises** `UnsupportedBuildError` for a build with no table rather than
  returning `None` — including for `None` or `""`, since the GRCh38 default lives in the signature and
  an explicitly empty build is a caller who has not established one; `refget_supports_build` is the
  yes/no form of exactly that question and reads the same predicate, so the two cannot disagree; a caller that treats one unaddressable row as a finding rather than a failure has
  to catch it (the compiler's verify pass learned this the expensive way — the exception escaped and
  aborted a whole compile over a single row it could not check).
- **`PAR_GRCh38` / `in_pseudoautosomal_region` / `par_partner`** — the pseudoautosomal *geometry*,
  here rather than in the enricher because it is a fact about the assembly. The pairing is an offset,
  not an equality: PAR1 shares coordinates between X and Y and PAR2 does not, so a "same base on both
  contigs" shortcut passes a PAR1 module and silently fails a PAR2 one. Which contig a *source*
  publishes is a different question and stays in the enricher (P2).

### The identity switch — `variant_key` derives from the VA

`base.derive_variant_key` has three cases, in precedence order:

1. **rsid** — an rsid row keeps its rsid, unchanged.
2. **A resolved single-base substitution** — the key **is** its `ga4gh:VA.…` id (new in 0.5).
3. **Everything else** — `chrom:start:ref`, or `chrom:start:ref:alts` when an alt is present.

Why this was legal now rather than at 1.0: `variant_key` is **derived and frozen, never authored**
(`_COMPILER_MANAGED_FIELDS`), so changing its derivation touches no authored schema, no DSL, and no human
author — the human-authorability gate is untouched. What makes it major-class is not the digest but the
**re-keying**: the same authored row acquires a different `variant_key`, so anything that stored the old
one no longer joins. When this shipped, 0.4 was the published line and 0.5.0 had never been cut, so it
rode the same one-time pre-publication re-baseline the alt-carrying key already rode and no published
artifact moved. **A further identity change is a 1.0 item**, and that holds independently of the 2026-08-11
amendment — an additive optional column is minor-legal now, but changing what an existing key *means*
never was.

> **A VA does not encode `ref`.** VRS addresses the place and the alt; the reference base is *determined*
> by the accession plus the interval (`sequence[start:end]` has exactly one answer), so storing it would
> store a derived value — and a redundant field is a way for one allele to acquire two ids, which is what
> a content-addressed identity exists to prevent. Correct semantics, but it costs two guarantees, and
> each is bought back where it can be: two rows at one position claiming different reference bases used
> to be two keys and are now one, so the **compiler** carries an explicit "inconsistent reference allele"
> error (internal contradiction, catchable offline); and the authored `ref` is otherwise unchecked, so
> the **enricher** — the only tier with sequence access — compares it against the real bases
> (`sequences.verify_reference_alleles`, see [ENRICHER.md](ENRICHER.md)).

Position-level **matching** helpers (studies, the reverse pos→rsid lookup, haplotype dedup) call
`derive_variant_key` **without** `alts` and therefore never mint a VA — a study matches its variant at
`chrom:start:ref` regardless of allele. Mixing those up would orphan every study.

## The derived-fact tables (0.5–0.7, **provisional**)

Siblings of `resolution.csv`, each at its own grain (the complete roster is the derived-fact sidecar list above; these are the ones this paragraph describes) — `frequency.FrequencyRow` →
`frequencies.csv` per **allele**, `gene_metrics.GeneMetricsRow` → `gene_metrics.csv` per **gene**,
`literature.LiteratureRow` → `literature.csv` per **citation**, `gene_validity.GeneValidityRow` →
`gene_validity.csv` per **(gene, disease, inheritance mode, submitter)** (0.6, RM24),
`assertions.ClinicalAssertionRow` → `clinical_assertions.csv` per **(allele, archive record)**
(0.6, RM25), `concordance.ClinSigConcordanceRow` → `clin_sig_concordance.csv` per
**(variant, genotype)** and its paired `concordance.ClinSigAuthorityCallRow` →
`clin_sig_authority_calls.csv` per **(variant, genotype, authority)** (0.7, RM130), and
`sources.SourceRow` → `sources.csv` per **(data source, layer)**. All are reference
facts rather than annotation: injected, hashed by facts, and compiled into their own optional
parquets. All are standalone `BaseModel`s with `extra="forbid"`, for the same reason `ResolutionRow`
is.

**An article read and not used belongs in `literature.csv`, uncited (RM147).** A row no study, bin
or pharm row cites is kept in the CSV and dropped from the artifact with `literature_row_uncited` —
shipped for a citation the author deleted, and the same shape answers the opposite case: a paper
someone went and looked at that did not become a row. That record is structured, checked by the same
pass as a cited one, and **cannot make a licence claim**. It is deliberately *not* a `sources.csv` row:
a literature source's terms are per **article** and live on the literature row (RM46), a pass that
contributed nothing records no source (RM142), and the consultation is a fact about the paper rather
than about the service the author reached it through. Nothing is owed to the licensing table for
reading an abstract.

Most are machine-produced and human-*overridable* through `overrides.csv`. The exceptions include
the reference panel’s r² in `ld_pairs.csv`. `sources.csv` is
machine-produced and human-**authored**, because a source a curator read by hand has no pass to write
its row (see above) — which is why it is the only one with a `draft`/`template` route and a natural
key. `clin_sig_authority_calls.csv` is another exception and a different one: it records what an
archive published, and an author does not get to rewrite that. Its parent **is** overridable, because
an overlay row against a contested subject is precisely how an author answers the question the record
asks.

**Why this many tables is not sprawl, stated once because the instinct recurs.** The 0.6 charter amendment
prices a schema addition by the layer it lands in: a parquet column is approximately free, a *derived*
CSV is half, and an **authored** schema is full cost. The "one CSV, one concern, do not burden the
rare author" gate is a rule about the authored layer — nobody hand-writes `gene_validity.csv`, so its
column count costs the rare author nothing. What a derived table still costs is the half a human pays
when they open one, which is why each of these documents its grain in its own module docstring and why
none of them may be hand-edited into a claim its source never made.

**Three tables sound like they are about the same thing, and they are three different levels.** The
names do not separate them — `studies`, `literature`, `sources` all read as "references" — so read them
by grain and by who writes them:

| | grain | asks | written by |
|---|---|---|---|
| `studies.csv` | a variant, a binning bound, or the module + a claim | *why do I believe this row?* | the curator |
| `literature.csv` | a `pmid` — an article | *does that citation check out, and on what terms?* | an enricher pass |
| `sources.csv` / `licensing.csv` | a `(source, layer)` — a dataset | *where did the bytes come from, on what terms?* | a pass **or** the curator |

They stack rather than overlap, and the reason they cannot merge is that **a paper is not a data
source**. `studies.csv` is authored annotation and feeds `content_signature`; `literature.csv` is a
verification record *over* those citations, and its facts are hashed separately so an embargo lifting
or a re-run cannot move the module's content identity; `sources.csv` is one level up again, describing
the *datasets* consulted.

**PubMed is deliberately not one of them (RM46).** The literature pass writes `source="pubmed"` into
every row it produces, and there is no `pubmed` row in the licence table and will not be one: a
literature source's terms are **per article, not per source**. PubMed's metadata is one thing; the
article belongs to its publisher, and Europe PMC's open subset spans CC-BY, CC-BY-NC and bronze — so
one `pubmed` row would be right for a module citing only ids and a false all-clear for one carrying a
`provenance_quote` lifted from a CC-BY-NC article, since that quote is publisher text sitting in the
module's own *annotation* layer. The terms therefore live on the literature row that names the article
(`license`, `share_alike`, `commercial_use`, `redistribution`), and the compiler excludes
`literature.csv`'s `source` from the values `sources.csv` has to account for. Quoting a non-commercial
article **warns and never gates**, the same call as the ClinVar `clin_sig` cross-check: refusing would
make the format arbitrate a copyright question. A consequence worth stating: nothing in any fact table
can corroborate a `literature`-layer declaration any more, so that layer is unconditionally exempt from
the stale-source check. They are also consumed by
different things — the compile licence gate reads `sources.csv` and no other file — and each hashes its
own fact set with its own exclusions, which one merged table could not do.

The naming is the weakest part of this: `sources.csv` is a licensing and attribution ledger whose name
collides with the `source` *column* that means "which link answered" in other tables. The better
name is `licensing.csv`, and the rename splits.

**The input half landed in 0.6** (RM51): `licensing.csv` is a second accepted spelling, `sources.csv`
is deprecated (warn-only, read exactly as before) and is removed at 1.0 — the cadence the 0.6 charter
amendment settled, and this is the case that prompted it. Write either; the compiler reads whichever
the module carries and refuses if it carries both. Since 0.6 the file may also sit under a `derived/`
subdirectory (RM49); see [COMPILER.md](COMPILER.md) for the layout rules. `reverse_module` resolves
the name through `layout` rather than joining one on: it regenerates a spec, so it emits the
*preferred* spelling on a fresh tree, migrating a module off the old name across one round trip while
moving none of its four identities. **`draft.append_rows` / `append_partial_rows` resolve it too, since
0.6** — through `draft._draft_path`, which is deliberately *narrower* than `layout.sidecar_write_path`:
it consults `SIDECAR_SPELLINGS` and every other table (`variants.csv`, `studies.csv`, each table kind)
takes the fall-through unchanged. That is the point. `layout`'s general resolver is name-agnostic, so
applying it wholesale there would hand `variants.csv` a second home and reintroduce the asymmetry RM49
exists to protect; and where the caller *names* the file, an absent one is created under the name they
asked for, because silently redirecting `draft sources.csv` elsewhere answers a different question than
the one put. Only the collision is repaired.

Two lanes reached this from opposite ends in the same release, which is worth recording because the
disagreement was real and one side was wrong: one measured the collision (`append_rows(<module carrying
sources.csv>, "licensing.csv", …)` writes a second file and the next compile refuses naming both) and
declined to fix it, on the correct objection that the general resolver would over-reach; the other built
exactly the narrow, spelling-set-gated form that objection implies. The gate on `SIDECAR_SPELLINGS`
membership *is* the "sidecar-name set `layout` owns" the first lane asked for.

**The output half waits for the major.** `sources.parquet` is inside `artifact.digest` and consumers
read it by name, and `manifest.sources` is a published key, so renaming either is a *removal*
([ROADMAP § The 1.0 cleanup](ROADMAP.md#the-10-cleanup-candidate-tracker)). For the whole 0.x tail a
module therefore reads `licensing.csv` → `sources.parquet` → `manifest.sources`. That is a real
legibility regression against today's single consistent (bad) name, and it is the price of not paying
for the rename twice.

**`FrequencyRow` — one row per (allele, ancestry group).** Facts: `variant_key` (coordinate-derived, the
allele's own identity and **not** the weights key: a weights row authored by rsID keeps the rsID, so the
join to weights is `chrom`/`start`/`ref`/`alt`, or `vrs_id` where both carry one; S191), `rsid?`, `chrom?`/`start?`/`ref?`, `alt?` (**one** alt, not
`resolution.csv`'s comma-joined `alts` — a frequency is per-allele), `population`, `allele_count` (AC),
`allele_number` (AN), `homozygote_count?`, `hemizygote_count?`, `faf95?`, `dataset`, `genome_build`.
Provenance (excluded): `source?`, `status?`, `fetched_at?`. Cross-references `vrs_id?`/`caid?` are also
outside the fact set.

- **`status` is a closed vocabulary with THREE members, and the third is not redundant.**
  `VALID_FREQUENCY_STATUS = {resolved, not_found, not_covered}`. `not_found` means the source was asked and
  has no such allele — a fact about a locus it *does* cover. `not_covered` means the locus is outside the
  source's callset, so it has no answer and none can be inferred: gnomAD hard-masks the Y pseudoautosomal
  region, and recording an absence there stated something nobody established (`None` ≠ `False`). Not
  `unchecked`, which is this codebase's word for a question never *put*. The column was free text until
  0.5, which is how the false absence reached a fact table in the first place.

- **`allele_frequency` is a derived property, never a stored column.** Integers round-trip through CSV
  exactly; a stored float invites formatting drift, which is a Principle 7 idempotency hazard, for the
  price of duplicating one fact in two columns. The **parquet** materializes it as a real `Float64`, so a
  consumer does no arithmetic — the usual "parquet absorbs the precision, the DSL keeps the human shape"
  split. `AN = 0` yields `None`, not zero: no coverage means *no information*, not "frequency zero".
- **`dataset` is inside the fact set on purpose** — a v4.1 number and a v2.1.1 number are different facts
  about the world, not two spellings of one, so a table that swapped releases must hash differently.
- `faf95` is the one stored float; it is written with `str()`, which since Python 3.1 is the shortest
  representation that reloads to the identical double — exact *and* deterministic, unlike a fixed `%g`.
  It belongs to its row's own group. gnomAD's API reports only the largest one, with its owning group, while its VCF
  publishes one per group, so several on one allele are legitimate; the BA1 lint reads the largest (RM759).

**`GeneMetricsRow` — one row per gene.** `gene` (matching `variants.csv`'s column), `gene_id?` (`ENSG…`,
the stable identity behind the mutable symbol), `transcript?`, `mane_select?`, `pli?`, `loeuf?`, `oe_lof?`,
`oe_lof_lower?`, `lof_z?`, `mis_z?`, `syn_z?`, `oe_mis?`, `obs_lof?`, `exp_lof?`, `constraint_flags?`,
`haploinsufficiency?`, `triplosensitivity?` (`VALID_DOSAGE_SENSITIVITY`), `dataset`. `loeuf` is stored under that name rather than `oe_lof_upper` because it is the number clinical
readers ask for by name, with `oe_lof`/`oe_lof_lower` beside it so the interval is not lost. Gene-level
and variant-level facts are **separate tables** rather than gene metrics repeated on every variant row
(Principle 5, and one CSV = one concern).

- **Two authorities, two rows, one gene (0.5).** gnomAD says how intolerant of variation a gene looks
  in a population sample; ClinGen says whether a curated panel found evidence that losing or gaining a
  copy causes disease. Different questions, so a gene carries a row per `dataset` rather than one row
  with both — merging them would put a statistical estimate and a curated verdict under one provenance.
- **Dosage ratings are stored as TERMS, not ClinGen's numeric codes**, and this is a deliberate
  exception to the keep-the-source-value-verbatim rule. The codes look ordinal and are not: `0`–`3`
  grade increasing evidence, but `30` means "gene associated with autosomal recessive phenotype" and
  `40` means "dosage sensitivity unlikely", so sorting the raw number ranks `40` above `3` — the
  reverse of the meaning. Verbatim is right for an identity; it is wrong for a code that lies about its
  own order. `vocab.DOSAGE_SENSITIVITY_BY_CODE` holds the total, lossless mapping.

**`LiteratureRow` — one row per cited article, keyed by `pmid`.** The first sidecar not keyed on a
variant, and deliberately so: a DOI, a PMCID and "does PubMed have this record" are properties of the
*paper*. A module with three hundred variants citing five papers carries five rows here, not three
hundred with the same DOI repeated — the same argument that put gene constraint in its own table, and
the one that keeps the file readable by the human the DSL exists for. Facts: `pmid`, `doi?`, `pmcid?`,
`exists?`. Everything else is provenance or time-varying state: `doi_exists?`, `doi_checked?`,
`quote_digest?`, `title?` (both 0.17),
`is_open_access?`, `license?`, `share_alike?`, `commercial_use?`, `redistribution?`,
`quotes_authored?`, `quotes_found?`, `quote_source?`, `supplementary_files?` (0.11), `fulltext_status?` (0.8), `source?`, `status?`,
`fetched_at?`.

- **No `dataset` column**, unlike its two siblings. gnomAD ships numbered releases; PubMed and Europe
  PMC are continuously updated and publish no release identifier, so the column could only ever be null
  or a fabricated label. `fetched_at` is this table's currency marker.
- **`is_open_access` is outside the fact set** because an embargo lifting is the world changing, not the
  module. Inside it, a module's `literature_signature` would move with no authored edit anywhere —
  exactly the property that makes a fact-hash worth having.
- **The four licence columns are outside it for the same reason (0.6, RM46).** A publisher
  re-licensing an article, or Europe PMC learning terms it did not hold last month, changes the world
  rather than the module. `license` is stored **verbatim** as the source spells it (Europe PMC writes
  `cc by`, `cc by-nc`, `cc by-nc-nd`) and the three rights are derived from it at read time, so a
  mapping correction reaches rows already written. They are **three orthogonal axes** and `None` is
  never `False`: CC BY-NC forbids sale while expressly allowing sharing, and a licence the tier has not
  read is undetermined rather than forbidding. The licence is **independent of `is_open_access`** and
  must not be derived from it — PMID 28546431 comes back `isOpenAccess: N` with `license: cc by`,
  because one describes Europe PMC's OA subset and the other describes the article.
- **`pmcid` is the derived home for a PubMed Central id, and there is no authored one (RM50).**
  `StudyRow.pmid` refuses a cell whose only identifier is a PMC id — in any spacing, naming the id it
  saw, because `PMC 3110566` used to be read as PMID 3110566, a real record for an unrelated article.
  A curator holding only a PMC id gets the PubMed one from `just-dna-enricher hint citation --pmcid`,
  which **reports it and never writes it**: filling `pmid` from NCBI would make the existence check
  compare NCBI with itself.
- **`exists` is PubMed's answer and `doi_exists` is Crossref's, and they are different questions.**
  A paywall does not hide a record from PubMed — it hides the *fulltext* — so `exists` is answered for
  paywalled work. What PubMed cannot answer for is a citation it does not index at all: a preprint,
  book, thesis or dataset has a DOI and no PMID, which is what Crossref covers. Two registries, two
  columns (Principle 5), never one overloaded `exists`.
- **`doi_checked` names which DOI `doi_exists` is a verdict about (0.6), and it exists because this
  table is a PIN.** A re-run does not refetch a row it already holds, so a stored "does not resolve"
  outlives the cell that caused it: without the column it was re-paired with whatever the author wrote
  next, and *correcting* a bad DOI left `--strict` refusing while naming the corrected one — a finding
  no authored edit could clear. `exists` needs no such column because the row is keyed by the PMID it
  answers for. Rows written before 0.6 carry no `doi_checked`, so their DOI verdict is unattributable
  and is left out of the counts rather than guessed at; delete the sidecar to re-derive.
- **`LiteratureRow.quote_digest` identifies the study rows behind the counts (RM809, RM817).**
  For one PMID, `literature.quote_digest(studies)` sorts the pairs `[normalized_quote, regex]`
  and keeps repeats. Each row with either locator contributes one pair, with an empty string
  for an absent locator. It hashes the list as compact UTF-8 JSON with non-ASCII characters
  unescaped. The result is
  `sha256:` followed by lowercase hex. `normalized_quote` folds case and collapses whitespace
  for literal search. Regex patterns retain their spelling because escapes and spaces matter.
  A fresh search records this digest even if `quotes_found` is null or some text was
  unavailable. It identifies the locators, without promising a complete search.
  `LiteratureRow.source` names the supplier of the identifiers. Refreshing the quote
  fields leaves that name alone, even when the pass searches a curator's row. Both tiers call
  `quote_pin_is_current(row, count=…, digest=…, override_digests=…)` before counting a verdict.
  The count must agree and a quoted citation needs the matching digest. For post-overlay rows,
  pass `quote_override_digests(overrides)`, which maps each PMID with corrected `quotes_found`
  or `quote_source` to the overlay's own digest or null. A missing or stale binding withholds
  the verdict and clears the compiled row's digest. The compiler reports
  `quote_counter_stale` for these gaps and for a missing
  quoted PMID in an existing literature table.
- **`LiteratureRow.title` holds the PubMed summary title (RM810).** `compare_quote_titles` reads
  today's study rows, the pinned titles and optionally `doi_titles` for DOI-only rows. Its
  `TitleComparison` counts `whole` titles and `partial` whole-word excerpts among `compared` rows,
  with `unknown` marking rows missing a title and `regex_only` counting unjudged rows.
  A row needs at least one known title and a literal to enter the denominator.
  The comparison removes markup, decodes entities and compares letters and digits without case.
  `whole_pmids` names full matches. `subjects` combines `matched_subjects` (`quote_is_title`)
  and `unknown_subjects` (`quote_title_unknown`). A row citing several papers counts once,
  with a whole match taking precedence. A title left empty is unknown. A PMID PubMed lacks
  is excluded because `citation_not_in_pubmed` already reports it. PubMed can correct a title,
  and the digest describes the check's inputs. Neither column enters either signature.
- **`quote_source` records how far the search reached**, because a hit and a miss are not symmetric: a
  phrase found in an abstract is in the paper, while a phrase absent from a 200-word abstract says
  nothing about the body. Without the column a `quotes_found` of 0 would read as a verdict when it was
  only a partial look. The closed values are `abstract`, `fulltext` and, since 0.14, `supplement`.
  The last records a search of the body and every supplementary file. One unread file leaves a
  body search at `fulltext` with `supplementary_files=true`, even if another file supplied a hit.
- **`fulltext_status` records how the fulltext question ended** (0.8, RM258): `retrieved`, `absent` (no
  available copy), `retired` (HTTP 410) or `unreachable` (asked again while a quote
  remains open). Null means *not asked*. Outside `literature_signature`, like every other column here but the four
  identity facts, so a re-ask that heals a row moves no signature.
- **Quote coverage is two integer counts, not a boolean.** A quote is authored per *study row* while
  this table's grain is the citation, and two study rows may cite one paper with different quotes, so a
  single flag would have to lie about one of them. `quotes_found` is **null when no fulltext could be
  retrieved** and `0` when a fulltext was read and the quote was not in it — a distinction the manifest
  block preserves, because collapsing it would report an unread paper as a wrong citation. **An
  abstract-only `0` is the third state, and the manifest missed it until RM256** (S109): it is neither
  null nor a verdict, so `quotes_unchecked`, which counts null *citations*, could not see it. The block
  now publishes `quotes_checked`, the quotes a retrieved text settled, from the one rule both tiers read
  (`LiteratureRow.quotes_checked`, via `settled_quotes`). A hit anywhere counts once per study.
  A miss settles for `quote_source=supplement` or for `quote_source=fulltext` with
  `supplementary_files=false`. A null found count settles nothing.
  From 0.17 the manifest takes `quotes_authored` from current study rows, once per cited PMID
  per row with a locator. Only matching counts and digests contribute to `quotes_checked` and
  `quotes_found` (RM818). Subtract checked from authored to count unsettled quotes.
- **`supplementary_files` records what the source says about the article** (0.11, RM496). True means
  the source flags supplementary material, false means it explicitly reports none, and a blank means
  unknown, including on rows written before 0.11. The flag is independent of which text was searched
  and is outside `literature_signature`.

**`GeneValidityRow` — one row per curated gene–disease assertion (0.6, RM24).** The question
`gene_metrics.csv` cannot answer: constraint says how intolerant of variation a gene looks and dosage
sensitivity says whether losing a copy causes disease, while this says whether variation in *this*
gene causes *this* disease and how sure a curating body is. Facts: `gene`, `gene_id?` (`HGNC:…`),
`disease_id?` (a CURIE, stored verbatim), `moi?` (`VALID_INHERITANCE_MODE`),
`classification?` (`VALID_GENE_VALIDITY`), `classification_raw?`, `classification_date?`, `submitter?`,
`assertion_id?`, `dataset`. Outside the fact set: `disease_label?` and `report_url?` plus the usual
`source?`/`status?`/`fetched_at?`.

- **STRchive (0.10, RM498)** supplies one assertion per matching gene and locus, with `submitter=STRchive`
  and the catalogue ID in `assertion_id`. Distinct loci remain separate currency groups even for the same
  disease. A single MONDO ID or inheritance mode fills its cell. Several values or none leave it empty.
  `provisional` means STRchive has yet to curate the locus. It sits outside the strength ladder. ClinGen and
  GenCC never write it. An unrecognised grade leaves `classification` empty and its word in `classification_raw`.
- **A table, not columns on `gene_metrics.csv`, because the grain is `gene × disease × inheritance
  mode`.** Dosage sensitivity went the other way in 0.5 for exactly that reason — a haploinsufficiency
  rating is one value per gene — while *RYR1* carries a definitive assertion for malignant hyperthermia
  and a separate one for a congenital myopathy, and neither is a property of the gene alone.
- **`moi` is part of the KEY, established by probe rather than assumed.** 59 (gene, disease) pairs in
  ClinGen's 2026-08-13 release carry two rows differing only by mode of inheritance; keying without it
  keeps one and leaves the module claiming the survivor covers both. `(gene, disease, moi)` has zero
  collisions in that release.
- **`submitter` is in the key too, because GenCC is an aggregate.** Nineteen submitters, and one
  gene–disease pair routinely carries several at different strengths — the disagreement is the data.
  Reducing it to one row is the bare-triple mistake `PharmVariantRow` already paid for once.
- **Both vocabularies are mapped at the enricher boundary, never stored verbatim.** ClinGen writes
  `Disputed` where GenCC writes `Disputed Evidence`, and `AD` where GenCC writes `Autosomal dominant`;
  a consumer filtering on one spelling would silently miss the other's rows. The submitter's wording
  survives in `classification_raw`, so the mapping stays auditable — the `clin_sig`/`clin_sig_raw`
  shape, and the builders-store-verbatim/readers-map rule the dosage codes already follow.
- **`VALID_GENE_VALIDITY` is a set with a published ladder beside it, not an integer column.**
  `vocab.ORDERED_GENE_VALIDITY` names the four members that really are ordered (limited → definitive);
  `disputed`, `refuted` and `no_known_disease_relationship` are the *opposite* claim rather than points
  on the ladder, and `supportive` is an assertion made off it. This is the ClinGen-dosage argument
  inverted: those codes looked ordered and were not, so they were decoded; these are ordered, so the
  order is published rather than left for each consumer to hardcode.
- **An empty `classification` is an ungraded assertion, not a negative verdict.** A submitter may state
  an association without grading it; that is this codebase's ordinary "withhold when unknown", and it
  is materially different from `no_known_disease_relationship`, which is a graded verdict against.
- **A column that *locates or describes* an assertion is not the assertion**, which is why
  `disease_label` sits outside the fact hash beside `report_url`. It is the ontology's current wording
  for a term the CURIE already names, and it churns on its own: one real export carries
  **MONDO:0017146** under two labels at once — `"sickle cell disease and related diseases"` from
  ClinGen and `"obsolete sickle cell disease and related diseases"` from GenCC. Inside the fact set,
  two submitters recording the same disease would hash differently on label vintage alone.

**`ClinicalAssertionRow` — one row per (allele, archive record) (0.6, RM25).** What a clinical archive
says about an allele **and how much review sits behind it**. Facts: `variant_key`,
`chrom?`/`start?`/`ref?`/`alt?` (one alt, like `FrequencyRow`), `genome_build`, `clin_sig?`
(`VALID_CLIN_SIG`), `clin_sig_raw?`, `review_status?`, `review_stars?` (0–4), `condition?`,
`variation_id?`, `dataset`. Excluded: `rsid?` (see below) and `source?`, `status?`, `fetched_at?`.

- **The number this workspace was computing and discarding.** `clinical.ClinSigFinding.confidence`
  rendered the star rating into a warning string and `draft_gene_panel` used it as a filter (default 2
  — multiple submitters, no conflicts); neither kept it, so a compiled module flattened a one-star
  single submission and a practice guideline to the same `clin_sig`. A number recomputed by every
  consumer is a place to drift, which is the RM40/RM41 argument applied a fourth time.
- **It records; it does not adjudicate.** Whether the module's own `clin_sig` agrees with the archive's
  is `enricher.clinical.verify_clin_sig`'s question, and that check warns in **both** modes on purpose,
  because failing would make the format arbitrate a clinical dispute. Nothing here escalates it; the
  compiler's own check over this table is a position-orphan check and nothing more.
- **`review_stars` is a stored column and not a derived property**, which inverts the house pattern for
  a convenience number (`allele_frequency`, `neg_log10_p`). The derivation — CLNREVSTAT prose to a
  0-to-4 rating — is a **ClinVar convention**, and Principle 2 keeps source conventions out of this
  tier entirely. The enricher owns the mapping (`clinvar_build.review_stars`); the schema holds only
  the bound.
- **Null stars and zero stars are different answers.** `0` is the rating ClinVar gives a submission
  with no assertion criteria; `None` means the record states no review status for anything to be rated.
  Collapsing the second into the first reports an unread record as the weakest evidence available.
- **One row per record, not per variant**, because the archive genuinely holds several records for one
  allele under different conditions — `clinvar.lookup_clin_sig` returns a list and orders it
  best-reviewed first. Collapsing them would pick a condition on the author's behalf.
- **`rsid` is outside the fact set, and the `FrequencyRow` precedent deliberately does not transfer.**
  There the rsID arrives in gnomAD's own payload, so it is part of what the source said. Here the
  lookup is allele-exact on `(chrom, start, ref, alt)` and returns no rsID at all — the column is
  filled from the module's own `resolution.csv`. Inside the hash it would make two modules holding the
  *same ClinVar records* hash differently according to whether their resolver attached an rsID, which
  is precisely the producer-dependence a fact hash exists to exclude.
- **`genome_build` is load-bearing here.** The archive's lookup key is `(chrom, start, ref, alt)` and
  carries no assembly, so a coordinate from another build is a well-formed query returning a different
  variant's clinical call. The pass skips such rows rather than asking (the fourth build confusion in
  this codebase; `assertions.ASSERTION_GENOME_BUILD` is the named constant).

**Ancestry groups** (`vocab.RECOMMENDED_ANCESTRY_GROUPS`) are an **open, seeded** vocabulary in the
`RECOMMENDED_AUTHOR_KINDS` idiom rather than a closed `frozenset` — deliberately, even though Principle 6
makes closed the default. The table must stay source-independent, and TOPMed / ALFA / 1000G bring their
own labels; a closed set would turn a source swap into a schema change. What makes a label interpretable
is the row's `dataset`, not membership. `POPULATION_ORDER` + `population_sort_key` pin the emission order.
This is **not** `pgs.VALID_TRAINING_ANCESTRY` and must never be merged with it: those are 1000G
superpopulations describing *which cohort a score was trained on*, a different axis that happens to share
three letters.

> **Not yet frozen** — the same provisional status as `resolution.csv` below, and for the same reason.

**`SourceRow` — one row per (data source, layer).** Facts: `source`, `layer`
(`VALID_SOURCE_LAYERS`), `license?`, `license_url?`, `license_sha256?`, `attribution?`, `notice?`,
`share_alike?`, `commercial_use?`, `redistribution?`, `declared_use?` (`VALID_DECLARED_USE`),
`dataset?`. Provenance (excluded): `fetched_at?`.

- **`source` is INSIDE this fact set, inverting the other tables.** Everywhere else `source` is
  provenance — which link happened to answer — and is excluded so a human-filled and a machine-filled
  table hash equal. Here the source *is* the subject: "ClinPGx, at the annotation layer, is CC BY-SA
  and forbids sale" is the fact. Drop it and the row loses its key.
- **Every row model carrying a `source` column is machine-written, except `SourceRow` itself** (S17).
  The rest are the enricher-produced sidecars (resolution, frequencies, gene metrics, literature and
  the derived fact tables), where a pass records which link answered; in `SourceRow` it is the subject
  as above. The rule is the claim here, not a count: a new derived table adds a member without making
  this sentence false. **No hand-authored fact table has one**, by design: a curated annotation's provenance is the
  module's, not a per-row link. The consequence is worth stating because it is structural rather than a
  matter of care — the compiler's `used_sources` coverage check is built from those columns, so a source
  an author read **by hand** is invisible to it no matter how carefully they work, and the remedy is to
  add the `sources.csv` row directly. There is nothing to fill in the fact table, which is why writing
  `source` onto one now fails with a message that says so (`vocab.MISPLACED_COLUMN_REASONS`) rather than
  with the bare "extra inputs are not permitted" that sent a consumer to read the models.
- **`share_alike` / `commercial_use` / `redistribution` are tri-state.** `None` means the terms could
  not be established, never "does not forbid". A source not shown to permit anything must not read as
  permissive, so `None` and `False` hash differently and are handled differently everywhere.
- **`redistribution` is a third axis, not a shade of `commercial_use` (0.5).** CC BY-NC forbids sale
  and expressly allows sharing; an academic-use-only source (OMIM, dbNSFP) permits neither, and a
  module embedding one cannot be published at all, free or not. Recording the second as merely
  non-commercial understates it. Summarized module-wide on the same most-restrictive-wins ladder
  (`sources.taints_redistribution`) and, since RM27 settled in 0.6, **recorded and never gated here**
  — see the ask below.

### The redistribution verdict is recorded here and enforced downstream — an ask, addressed (RM27)

`manifest.sources.redistribution` is the module-wide answer to *may this module be passed on at all*:
`false` when an `annotation`-layer source forbids it, `null` when any source's terms could not be
established, `true` only when every one of them is known and permits it. `null` is undetermined and
**never** a permission. `nonredistributable_layers` names which layers carry the bar, the same way
`noncommercial_layers` pairs with `commercial_use`.

**None of these four packages gates on it, and none of them will.** The compile gate reads
`commercial_use` and nothing else, deliberately: a *distribution right is not a use*, so
`declared_use` (`unstated` / `non_commercial` / `commercial`) cannot express the verdict, and asking
the author a second build-time question about an act that has not happened yet is the wrong shape —
the answer is a property of the publish, not of the build. Gating on the act is right; the act is
downstream.

> **To the registry, concretely: enforce `manifest.sources.redistribution` at publish, at 0.6
> integration.** A module whose verdict is `false` must not be served to third parties, and one whose
> verdict is `null` must not be treated as clear — undetermined terms have not been shown to permit
> anything. The verdict is in the manifest already, computed by `_sources_block` on the same
> most-restrictive-wins ladder the sale verdict uses, so the enforcement is a read rather than a
> derivation, and no re-derivation from source names is needed or wanted. Publishing a verdict nobody
> is told to act on is the status quo RM27 was filed about; this paragraph is the difference.
- **`layer` decides what taints.** Only `annotation` — the module's own authored tables, where curated
  prose is embedded — carries a derivative-work obligation. A source consulted purely for a coordinate
  contributed a fact that Ensembl reports identically, so it is recorded without marking the module.
  `sources.taints_commercial_use(row)` is the shared predicate, so the compiler's gate and the manifest
  summary cannot drift apart.
- **The licence travels as data, not as a lookup table.** The enricher reads it from the bytes it
  downloaded where a source ships one, and pins it with `license_sha256`. A source→licence map in the
  compiler would be an un-injected reference (Principle 2) and would go stale — both halves of one did,
  inside a single release.

## The concordance record (0.7, RM130) — `clin_sig_concordance.csv` and its paired detail table

The clinical cross-check has always counted its findings and kept none of them: it reports *twenty of
141,616* and the twenty reach a logger. This is those rows, named, in a form something can join to.

**A conflict is a question, and an `overrides.csv` row is the answer.** That is the whole lifetime.
The record is machine-written and never hand-edited; an author who has read a contested subject and
decided records the decision as an overlay row against this table, carrying the `reason` the overlay
makes mandatory. Two things follow. The decision travels with the module instead of living in a
curator's head, and the terminal state becomes visible for free — an overlay row that stops changing
anything means the archive caught up with the author, which is evidence a judgement was vindicated
and is available nowhere else in this format.

**It names `overrides.csv` and never `provenance.json`'s `outranks`.** The two are the same idea one
table apart, 0.7 settled the overlap as a dated succession in the overlay's favour, and steering a new
author onto the side that survives 1.0 costs a sentence.

**`clin_sig_authority_calls.csv` is the only table in this format that records what a source said at
the time**, and that accident of shape is load-bearing (RM151). Every other derived sidecar holds the
source's *current* answer, so *has the value this correction was written about changed?* is a question
nothing can put about them — an overlay row against `frequencies.csv` or `resolution.csv` has no
recorded baseline at all. Here `clin_sig`, the verbatim `clin_sig_raw` and the `dataset` release are
all on the row, so the enricher can compare the previous run's file against a fresh consultation and
tell an author that the disagreement their `reason` describes is no longer the one on record. That
comparison lives in the enricher because it needs a fetch, and it **names this table** rather than
speaking generally, precisely because the others cannot answer it.

### Two tables, and why the split is the design

| table | key | carries |
| --- | --- | --- |
| `clin_sig_concordance.csv` | `(variant_key, genotype)` | the agreement state: `authority_concordance`, `authored_position`, `opposed`, and the module's own call |
| `clin_sig_authority_calls.csv` | `(variant_key, genotype, authority)` | what each authority said — its normalized `clin_sig`, its raw token, and its confidence in its own units |

The agreement state belongs to the subject and each authority's words belong to the authority, and one
row cannot hold both without either nesting a cell or keying on the authority. Keying on the authority
gives N rows per variant and leaves the state with nowhere to live.

**The key cannot be a bare `variant_key`.** The comparison is of an authored call for a *genotype*,
and `annotations.parquet` keys on genotype for the same reason; a table keyed on the variant alone
collapses two authored calls that disagree with the archive differently.

**The parent's key is stable at any number of authorities**, and that is what the shape buys. The
record was first decided in a ClinVar-shaped form whose finding named its authority in a *field*
(`ClinSigConflict.clinvar`), which would have cost a rename — major-only work under Principle 3 — the
moment a second archive arrived, one item later in the same release.

### The two vocabularies, and the stress test that produced them

| field | members |
| --- | --- |
| `authority_concordance` | `concordant` / `discordant` / `single` / `none` / `unchecked` |
| `authored_position` | `matches_all` / `matches_some` / `matches_none` / `absent` / `unchecked` |

A single vocabulary was drafted and failed at five authorities: its members named the authority inside
themselves (`clinvar_only`, `pubmind_only`), so a third source needed a third member and five needed
every subset. The root cause was one field carrying two axes — *do the authorities agree with each
other* and *where does the module's own call sit* — which is the Principle 5 anti-pattern, and the
combinatorial growth was its symptom. Split, both sets are five members at two authorities and five at
five, and *which* authority spoke is data in the detail table.

Both are camp-level, the same coarseness the check itself uses: `pathogenic` against
`likely_pathogenic` is a difference of confidence within one conclusion, not a position against it.
Only `pathogenic` and `benign` are opinionated camps, so an `uncertain_significance` call opposes
nothing and cannot on its own put a module in dispute.

### Nothing resolves a split

With five authorities in a two-against-three disagreement, a declared precedence order names one
winner and a majority names another, and choosing between those rules is a judgement about how rank
trades against agreement count — a weighting model. This workspace has declined to invent one three
times, and the same refusal applies here: **no `majority` column, no consensus call, no resolved
winner**, in the tables or in the manifest block. `authored_position` is a relation to the *set*,
which is computable with no weights and true under either rule, and a consumer holding its own model
has the detail rows to apply it to.

**`module_spec.yaml`'s `authority_precedence:` is the stance, and it is computed with by nothing**
(0.7, RM134). An optional ordered list of authority names beside `weighting:`/`authorship:`, saying
whose call the curator weighted while deciding this module's `clin_sig` column — machine-readable so
a consumer can see the stance instead of inferring it by reading every contested row, and **never an
input any tier resolves with**. Nothing keys on it: no check consults it, no verdict and no emitted
row depends on it, and two modules differing only in this field compile to byte-identical parquets
with the same `content_signature` and the same `artifact.digest`. It is priced at the authored
layer's full rate under Principle 9 and pays for itself by making a methodological position readable;
and because nothing resolves with it, it has no arity to outgrow. Advisory in the same class as
`weighting:`/`authorship:`/`license:` — copied into the manifest, out of both identity halves, and
written back by `reverse_module` from there (RM241). A per-variant exception is an `overrides.csv` row
rather than a second mechanism.

The vocabulary is **open**, because `authority` is open wherever else it appears. The two things it
refuses are about the list being an *order*: a blank entry ranks nothing, and a name appearing twice
states two ranks for one authority.

**Confidence is not normalized across authorities** for the same reason at one level down. A
gold-star count and a literature miner's evidence-depth count are different instruments, so the detail
row carries the value the authority published with `confidence_unit` naming the instrument beside it —
a magnitude with no unit is the defect `weight` has carried since 0.1, and this table refuses one at
the model boundary.

### What is written, and what is only reachable

A row is written when a disagreement is **established**: the module's call and an authority's sit in
opposite camps, or two authorities that spoke disagree with each other. Where only one authority was
consulted the second clause cannot fire, so the emitted set is exactly the conflicts the two-way
check reports — which is what keeps the three-way check a superset of the two-way rather than a
second opinion beside it, and keeps an author from meeting one disagreement twice. The second clause
became live in 0.7, when RM134 § B added PubMind as a second authority; a deployment holding no
PubMind snapshot still sees exactly the degenerate case, with that authority's call reading
`unchecked`.

An authority that could not be consulted never produces a row on its own. It cannot unmake a
disagreement two others already witnessed, but a question nobody could put is not a finding.

Several vocabulary members are therefore **reachable by the classifier and not by today's producer** —
`absent` needs a subject the module makes no clinical claim about, `none` needs every archive to have
been asked and come back empty, and neither is a contested subject. They are kept for the reason
`VALID_RSID_STATUS.withdrawn` is kept: a member is permanent within a major under Principle 3, so
reserving one now is free and adding one later is not.

## The authored overlay (0.7, RM124) — `overrides.csv`

Every derived sidecar above was **merge-not-clobber**: an existing row is authoritative and a re-run
adds to it rather than replacing it. The rule existed because these tables are human-overridable by
design, and its consequence was the single most important operational fact about a second pass — *to
re-derive a sidecar you delete it first, and deleting it discards every hand-curated row along with
the stale ones.* `reference_examples/cyp2c9_warfarin_grch37/` carries three hand-authored
`source="manual"` rows in `resolution.csv` that no re-run reproduces; `literature.csv`'s loss includes
a curator's deliberate blank, which a merge cannot tell from an absent value in the first place.

The 2026-08-12 cost amendment (CONSTITUTION Principle 9) names this class in its own words — *a
derived table that is both machine-written and human-overridable can be edited into a state that is
not merely stale but a false claim, which wants a mechanism rather than a convention.* RM45 discharged
it for exactly one table by making `verification.json` unwritable by hand. `overrides.csv` discharges
it for every table in `overrides.OVERRIDABLE_TABLES`, the ones where overriding **is** the intended
feature.

**The overlay lies on top of a derived table and is never merged into it.** The derived files become
pure build products — `derived = f(source, overlay)` — and four things follow. Nothing is hand-edited,
so re-derivation is non-destructive by construction rather than by a wrapper being careful. A
difference between a fresh row and a previous one means the source revised, full stop. The reason for
a correction travels with the module. And the terminal state becomes detectable, because an overlay
row that no longer changes anything means the source caught up.

### The columns, and the key

`table`, `subject`, `member`, `field`, `operation`, `value`, `reason`, `decided_by`, `decided_at`.
**`reason` is required, and that is what makes this a record rather than a knob.** `decided_by` and
`decided_at` are optional; `decided_at` is canonicalized to UTC on load like every other timestamp
that reaches `artifact.digest`, and a bare date reads as midnight.

**The key is `(table, subject, member, field)`**, where `subject` names the group a derived row
belongs to and `member` discriminates within it. One `member` column serves every covered table — a
key that differs by table is a rule every reader re-derives, differently, which is why a per-table key
grammar was rejected. The meaning of both is the named table's own:

| `table` | `subject` is | `member` is |
|---|---|---|
| `resolution.csv` | `variant_key` | `locus_index` |
| `frequencies.csv` | `variant_key` | `population` |
| `gene_metrics.csv` | `gene` | `dataset` |
| `gene_validity.csv` | `gene` | `assertion_id` |
| `clinical_assertions.csv` | `variant_key` | `variation_id` |
| `literature.csv` | `pmid` | — |
| `gwas_effects.csv` | `association_id` | — |
| `clin_sig_concordance.csv` | `variant_key` | `genotype` |
| `expression_effects.csv` | `variant_key` | `gene` |
| `locus_to_gene.csv` | `study_locus_id` | `gene_id` |
| `colocalisations.csv` | `study_locus_id` | `right_study_locus_id` |
| `consequences.csv` | `variant_key` | `transcript` |

Each derived sidecar outside `OVERRIDABLE_TABLES` is out for its own reason.
`catalog_score_terms.csv` preserves the published score. Only authored `model_terms.csv` rows override it.
`sources.csv` /
`licensing.csv` has its own merge path and is the one derived table the schema tells a human to
hand-write, so an overlay over it would put a second spelling of the licence position beside the first.
`clin_sig_authority_calls.csv` is excluded for the opposite reason: it records what each archive
published, and an author answers the question a conflict asks rather than rewriting the answer an
archive gave. Its parent record — `clin_sig_concordance.csv`, the row that *asks* — is in.
`ld_pairs.csv` (0.8, RM331) is a reference panel's r², with nothing of the author's in it: a wrong
`ancestry` is fixed on the study row, after which the pass asks again.
`gwas_summary_stats.csv` records the study's published results. An update by study and variant could
give opposite allele pairs the same signed effect.

Since 0.15, `overrides.NON_OVERRIDABLE_TABLE_REASONS` maps each excluded table's key to the reason
`OverrideRow` gives when an author names it (RM675). Both licence filenames use the `sources.csv`
key. An unknown name still gets the list of allowed tables. A test checks that each derived CSV
appears in exactly one of this map and `overrides.OVERRIDABLE_TABLES`.
`test_counted_prose.py` compares the table above to `OVERRIDABLE_TABLES` as a set (RM392).
**Derive the set from that registry, never from this table**: the table read seven for a release
after the eighth landed, and read nine over twelve until RM392.

### Which release a column appeared in (0.7, RM146)

`extra="forbid"` makes an unknown column an error, which is right — it catches the typo and the
near-miss table name. What it cannot do is tell a typo apart from a column **newer than the reader**:
`[curator]` and `[curatr]` produce the byte-identical *Extra inputs are not permitted*, and the two
want opposite actions from an author. That is not a wording problem; the information was not in the
model.

**Every authored field now declares its first release**, via `base.since("0.6.5")` in
`json_schema_extra`, read back with `base.field_first_seen(model)` as `{field: release}`. It rides on
the field rather than in a roster for the reason `vocabulary()` does: a hand-kept list beside a model
is a second statement of one fact and it is the copy that rots. The two markers compose in one dict.

For `ModuleManifest` and the models nested inside it, `base.field_first_seen` covers every field
introduced in 0.10.0 or later. For example, it reports 0.12.0 for `ModuleManifest.scoring`,
every field of `Scoring` and `BoundScore`, and `Compilation.resolution_misses`. Some older
fields also declare a release. The markers appear in JSON Schema and add nothing to `manifest.json`.

**The answer is per `(model, field)`**, and `curator` is why: it is on `VariantRow` from 0.2.0 and
gains its `StudyRow` twin only in 0.6.5, so a roster keyed by column name would give one answer for two
facts. `stamped_identity_field` takes `first_seen` as a **required** argument, since a compiler-stamped
column is still one an older reader refuses and the guard walks `model_fields`, which does not
distinguish them.

The first-seen tests measure each declaration against the model at its release tag. A shallow
checkout can make an old field look new, so the tests skip that measurement locally. CI requires
full history and release tags for the comparison. [Release cycle](RELEASE_CYCLE.md#minors)

A consumer still cannot be told *which* release it is missing without also knowing its own — that
pairing is theirs. This supplies the half nobody outside this repo can compute.

**A patch can add an authored column, so pinning a minor does not fix the authored schema** (S81).
The parquet contract and `artifact.digest` hold within a minor; the authored row schema does not,
because a new optional column breaks no existing module and so needs no minor. Under
`extra="forbid"`, a spec written against the newer patch is refused by the older one. It has
happened: `StudyRow.curator` is `since("0.6.5")`. A tool that reads authored CSVs should pin the
patch it validates against, or read `field_first_seen` to name the column it is missing.

### Which curation is current, and where nothing can say (0.7, RM108)

ClinGen's `assertion_id` **embeds the curation timestamp**
(`CGGV:assertion_…-2019-08-18T160312.829Z`), so a re-curated assertion arrives under a different id,
misses the merge key, and is appended beside the row it replaces. That is correct — both rows are true
records of what a curating body published — but until 0.7 nothing said which stood, and
`manifest.gene_validity.classifications` published pairs as far apart as `["definitive", "refuted"]`.

**The newest `classification_date` is current, and nothing is deleted.** The date decides *ordering*
and nothing else: it never says a classification is right, both rows stay in the file so the drift is
visible, and a consumer wanting the history still has it.

**Nothing is stored, and that is forced rather than economical.** A `superseded` column would have to
be written onto the row *already in the file*, which merge-not-clobber forbids — so the marker would be
correct on every run except the one that created the ambiguity. Currency is instead derived at every
read by `gene_validity.classify_currency`, which both the enricher and the compiler call. **No column
changed, so `gene_validity.signature` does not move and no existing module recompiles to new bytes.**

The group is `(gene, disease_id, moi, submitter)` — the source's grain **minus `dataset`**, because a
re-curation is by definition a later release of the same claim and including it would answer "nothing
was superseded" every time. STRchive groups also include its locus ID because distinct loci can share that whole tuple. Two edges **withhold**: a tie on `classification_date`, or any member of
the group stating none, leaves no row current and none superseded. A group of one is current, dated or
not. The manifest then publishes the current rows' classifications, an unorderable group contributes
all of its own, and `manifest.gene_validity.superseded_count` says how many rows a later curation
replaced — derived like the rest, and asserted to survive the round trip.

Both findings are warnings in both modes, in both tiers, and are in `CARRIED_WARNING_CODES`: the only
edit available to an author is deleting a row, which falsifies the record rather than repairing it.

`gene_validity.csv` is the table whose key has two levels (`assertion_id`, else the gene's grain). A
row the source published no `assertion_id` for can only be reached **group-scoped, by `gene`**, and
not more finely. That is a stated limit rather than an oversight — spelling the five-column grain into
`subject` would be the per-table key grammar this design exists to avoid.

### The three operations, and the asymmetry between them

`update` corrects one field of a derived row. `insert` supplies a row the source has no answer for,
written as several overlay rows sharing `(table, subject, member)`, one per field, so the table has
one shape rather than two. `suppress` removes a derived row the author rejects.

**An empty `member` on a grouped table is group-scoped for `update`, and refused for `insert` and
`suppress`.** A group-scoped correction is a coherent thing to want — *every locus this key resolves
to has the wrong `source`* — and it is recoverable if wrong. A group-scoped suppression silently drops
every locus for one `variant_key` when one was almost certainly meant, and is not recoverable by
reading the result. A group-scoped insert is worse than destructive: the row it would create carries
no member value, so nothing could ever match it again. An author who wants a whole group gone writes
one row per member, and the count is small by construction.

**The dead end that asymmetry leaves, stated rather than papered over.** A derived row whose *member
column is null* cannot be named by any override, because an empty `member` cell already means "the
whole group". A `gene_validity.csv` row the source published no `assertion_id` for, and a
`clinical_assertions.csv` `not_found` row — whose null `variation_id` that model's own description
calls a **value**, the record that the archive was consulted and holds nothing — are both reachable by
a group-scoped `update` and unreachable by a `suppress`. A sentinel spelling for null was not invented
for it: that would be a second key grammar inside the one column whose whole purpose is that there is
only one. The refusal message names the case, and the remedy an author has is to correct the row or
re-derive the table.

**Key cells are matched as the target model *stores* them, not as the author spelled them.** The
overlay carries raw author text and the derived rows carry canonical values, so the comparison is
canonicalized by writing the cell onto a row of the table being corrected and reading back what the
model kept. `FrequencyRow.population` is why: `normalize_population` lowercases, so a member `AFR`
matched nothing in a table of `afr` — and the `insert` that followed believed its row was absent and
appended a duplicate, once per `compile → reverse → compile` lap. Nothing caught it, since
`frequencies.csv` has no duplicate-key check. `locus_index` is the same shape one type over (`01` is
`1`). Canonicalizing through the model rather than through a table of per-column rules is deliberate:
a table of rules is a second copy of every validator, and `population` was only the first of them.

Two more refusals, both structural:

- **`field` may not name the table's own `subject` or `member` column.** Re-keying a derived row is a
  suppress plus an insert, not a correction — and an update that moved a key would leave its own
  overlay row matching nothing on the next lap, so the warning would appear on a module's round trip
  and not on the module.
- **`suppress` names a row, so it carries neither `field` nor `value`**, and one `(table, subject,
  member)` group carries exactly one operation. **A group is the key as the table stores it**, not as
  the author spelled it: `member=AFR` and `member=afr` over a `frequencies.csv` full of `afr` are
  one group, so an `update` under one spelling beside a `suppress` under the other is refused, and
  two `update`s of one field under two spellings are refused rather than letting the later row win.
  The model-free pre-flight cannot see this (it has no table to canonicalize against), so the
  refusal comes from `apply_overrides`, which both `validate` and `compile` reach.

An `insert` places its row **at the end of its subject's group, in the order the overlay rows appear**
— at the end of the table when the subject has no group yet. Row order is load-bearing (parquet bytes
depend on it), so placement is a function of the overlay's own authored order, which the round trip
already preserves, rather than of a sort over values a corrected cell could move.

### What is deliberately silent, and what is not

**No operation reports its own no-op.** `reverse_module` emits the post-overlay derived table *plus*
the overlay, so on a recompile update-already-equal, insert-already-present and suppress-already-absent
are all three true of a perfectly healthy module. Reporting any of them would make a module and its own
round trip disagree on `manifest.compilation.warnings`, which is a published field. The consequence to
know about is that a **`suppress` with a typo'd subject does nothing, forever, and cannot warn** —
check a suppression by reading the compiled table, not by waiting for a message.

The one mismatch an overlay operation cannot manufacture for itself is an `update` reaching no row,
because an update never creates one. It warns in both modes and names **three** readings — the subject
may be mistyped, the source may have stopped publishing the row, or the compiler dropped the row before
the parquet — because nothing in the compiler can separate them.

**It is not stable across both laps, and this section said it was.** The overlay is stable; the derived
table under it is not, for the two tables rebuilt from something narrower than the file the compiler
read. `literature.csv` loses its uncited rows before the parquet and `reverse_module` rebuilds it from
that parquet; `resolution.csv` has no parquet and is rebuilt from the SNP core. An `update` naming such
a row matches on lap 1 and warns on lap 2. Applying the overlay after the drop is not the repair — the
checks must see what the module asserts — so the third reading is named instead.

An overlay row naming a table the module does not carry warns too, in both modes: **the overlay lies
on top of a derived table and never creates one.**

### Identity, and why the round trip needs no `previous_value` column

The overlay is authored input, so it is inside `content_signature` and byte-hashed into
`manifest.inputs` (and therefore inside the verification binding — editing a correction un-closes a
module, correctly). **No published module's `content_signature` moves**, because an absent optional
table contributes nothing, exactly as an unset optional column does. It also carries an
`overrides.parquet`, which is forced rather than chosen: `reverse` has nothing else to read the
corrections back from. Its position in `ARTIFACT_PARQUETS` is **not** what keeps published digests
still — `artifact_digest` sorts the file listing by name before hashing, so a tuple position is invisible to it — what protects an already-published module is that it carries no `overrides.csv`, so the file is absent from its listing entirely.

**Inside it by its value cells only (S87, RM180).** `table`/`subject`/`member`/`field`/
`operation`/`value` say what the correction is; `reason`/`decided_by`/`decided_at` say why, who and
when, and are marked `OUTSIDE_CONTENT_IDENTITY` (`base.content_identity_exclusions`), which
`integrity.content_signature` alone reads. Rewording a reason is therefore a patch, as fixing a
README caveat is (S25), while the byte-hashed `manifest.inputs` entry, the verification binding,
`overrides.parquet` and `artifact.digest` all still move — the README shape exactly. Two consequences
are stated rather than hidden. A reader that dedups on `content_signature` and then opens
`overrides.parquet` can find two modules with one signature whose overlay prose differs. And
`curator`/`method` on `variants.csv` stay inside the signature (folded from `defaults:` as content,
RM37), so who-decided is content on one authored table and provenance on the other — carried, because
moving those re-keys every published module. The marker is deliberately not `exclude=True`: that is
the stamped-column idiom, and an excluded *authored* cell comes out empty of every `model_dump()`
writer, `draft` included, which the model then refuses. Decided before the 0.7 cut, when no published
module carried an overlay and excluding the three moved nothing.

The fact signatures and `resolution_signature` are over the derived tables **as they stand**,
therefore post-overlay — a signature should describe what the module actually asserts.

Reverse emitting the post-overlay table means the overlay applies twice, and the fixed point is
**checked by test rather than assumed** (`compiler/tests/test_overrides_overlay.py`). It holds because
all three operations are idempotent set operations by construction. The alternative — reverse emitting
the *pre*-overlay table so the apply happens exactly once — would need the overlay to record the value
it replaced, which is a derived cell inside an authored table and rots the moment the source moves.

### The `outranks` succession, stated rather than hidden

`manifest.ProvenanceItem.outranks: dict[str, str]` — `{column: why}`, an authored cell outranking a
source, with prose — is the same concept one table over. **Both mechanisms stand in 0.7**, the
duplication is stated here rather than left to be discovered, and the unification is filed as **RM135**
on the 1.0 cleanup tracker. The rule that survives is the simpler one: the existence of an override in
an authored table auto-beats the derived value, with no separate declaration to write.

**0.7 emits no deprecation warning, and that is a Principle 3 decision rather than caution.** A
deprecation belongs in a minor only where its audience can *act* on it. `outranks` covers an authored
cell beating a source; the overlay covers derived tables. Until the overlay's semantics reach authored
tables — the 1.0 work — an author warned off `outranks` has nowhere to go, and a warning nobody can
clear is noise rather than notice. Merging the two now was rejected: it is legal only if the old form
survives as a working derived alias, which means shipping the unification *and* its compatibility shim
in a release where the overlay has no users yet.

## The meta-table (0.8) — `meta.csv`

One authored table holds the combinations RM28 left open, the per-locus facts RM323 had no home for,
RM324's `tier`, RM327's per-trait judgements and RM330's `sex` condition (the maintainer's "go with C",
2026-11-04), and the `drug` a row is about (the lead, 2026-11-04). `MetaRow` (`just_dna_format.meta`) is an `AuthoredModel`; what the compiler does with it is
[COMPILER.md § The meta-table](COMPILER.md#the-meta-table-08--expansion-precedence-and-the-two-parquets).

### The member grammar

A row's `members` cell is one or more members joined by `&` at bracket depth 0, each
`table[column=value, column=value]`:

- the existential member tables are `variants`, `diplotypes`, `pharm_variants` and `allele_function`
  (`META_MEMBER_TABLES`); `haplotypes.csv` defines alleles and is not one, and `studies.csv` is out of
  bounds;
- a column is any authored column of that table, plus `variant_key`;
- conditions are AND-ed, and on a list column (`flags`) `=` means contains;
- a value may not contain `[`, `]`, `,` or `=`, and is refused naming the character; `&` and `|` inside a
  value are data (a DPYD haplotype name, a phased genotype). The shared `MULTI_SEP` splitter never
  touches this cell.

Out of bounds, each refused with its own message: negation (`!=`, `NOT`), OR (`|` or `OR` between
members), numeric ranges (`<`, `>`), joins across tables (`table.column`), and selectors over
`studies.csv`. Rows are already a disjunction. There is no bare-rsID shorthand.

A concrete row is a member naming its table's full key (`variants[variant_key=rs429358,
genotype=C/C]`), a locus is `variants[variant_key=rs10455872]`, a named allele is
`allele_function[gene=APOE, allele=ε4]` (the module needs that `allele_function.csv` row, every other
column may be empty), and a tag set is `variants[flags=legacy_longevitymap]`. **The locus form is
`variant_key=`**: `variants[rsid=…]` is legal but ranks as a one-condition selector, so against another
one-condition selector (the legacy tag) it is incomparable and a disagreeing fact is withheld.

### The key, and what a row must say

The key is `(members_key, trait_efo_id, sex, drug)` with `phenotype`, `rule_set`, `min_count` and `phase` appended only where stated. `members_key` is stamped from `members`: members
sorted, conditions sorted within each, so `A & B` and `B & A` are one key and are refused as a duplicate.
Since 0.12 (RM543, D5) each value is in its column's canonical shape too (`canonical_value`, through
`MetaMember.key`, `MetaMember.as_stored` and `MetaMember.swapped`): a closed vocabulary's declared member, a gene, drug or contig
through its comparison, an rsID lower-cased, an allele cell upper-cased with an unphased genotype's alleles
sorted (a phased one keeps its order), and a number or boolean parsed by the field's type, so
`genotype=G/A` and `A/G`, `rsid=RS123` and `rs123`, `weight=0.50` and `0.5` are one key, and a diplotype
member naming both halves is one key in either order and matched both ways, since `DiplotypeRow` orders a pair on the
raw names. The matcher compares the stored cell through the
same function, so a member matches the rows its key says it does. A value the column would refuse stays as
written and is named by the matches-nothing finding. The cell itself stays verbatim. `sex` and `drug` are in the key because each scopes the whole row: a
`male` and a `female` row for one member set are two statements, and so are an `azathioprine` and a
`mercaptopurine` row for one TPMT × NUDT15 phenotype pair, which CPIC answers once per thiopurine.
`drug` is free text, as `DiplotypeRow.drug` and `PharmVariantRow.drug` are, and means what it means
there: the drug the statement is about. It is not a member condition: `diplotypes[drug=…]` selects the
diplotype rows that carry that drug, while the row's `drug` scopes what the row itself says.

A row must state at least one of `conclusion`, `link`, `rule_set`, `direction`, `negatives`, `tier`, `age_of_action`,
`age_of_action_confidence` or `flags` (`REQUIRED_ANY_OF`). `trait_role` (closed: `mediator`; empty means
the trait is an effect) needs `trait_efo_id`. `sex` is closed: `male`, `female`. `direction` is the shared
vocabulary, and every member of a row stating one must fix an allele (`allele_bearing`, three-valued): a
`genotype` condition, a `diplotypes` member naming either haplotype, or any `allele_function` member, is
`true`; a bare `variants[variant_key=…]` locus is `None`, decided at compile by whether every row of the
locus states one `effect_allele` (if not, the warning `meta_member_allele_ambiguous` and the direction is
withheld); anything else is `false` and refused. `tier` is open text graded on the scale
`module_spec.yaml` names once as `tier_scale`; a `tier` with no scale is refused. `pmid` and `doi` follow
the citing tables' rules: `MetaRow` inherits `spec.CitationPair`, so `pmid=NONE` makes `doi` mandatory
(RM336).

### Ordered and counted rules (0.14)

The five optional `MetaRow` fields in `meta.RULE_COLUMNS` are for unscored rows only.
`rule_set` names one classifier. Each row in it names its outcome in `phenotype` and gives
a positive integer `rule_rank`. Every row has the same sex and drug scope. An optional
`otherwise` gives the outcome when every rule is false. One statement suffices and all
statements must agree. Neither rank nor fallback can stand without a set. Put outcomes
the source leaves unordered in separate sets.

Group the parquet rows by `just_dna_format.keys.cell_key(MetaRow, "rule_set", value)`.
The file preserves the author's spelling for reverse, so `Screen` and `SCREEN` can occur in
one set. A set row already states a finding through its required outcome. Since 0.14
`rule_set` satisfies `MetaRow.REQUIRED_ANY_OF` and exempts the row from the “states no
finding” refusal even without a conclusion or per-locus fact.

`min_count` is an integer of at least two, with or without a set. All members must select
variants. Pool their matches by authored variant key, counting overlapping selectors,
genotypes of one variant and placements of one rsID only once. A count above the distinct
matched variants raises `meta_count_unreachable` (an error in strict mode). This counts
listed variants only. A homozygote can miss a heterozygote-only list and never counts twice.

The artifact roster adds `meta_rules.parquet` only for rows stating `rule_set` or `min_count`.
Those rows appear exclusively there, with the ordinary match information, rule fields,
zero-based `authored_row` and `counted_alleles` parallel to matches for a phase condition.
The two ordinary files can both be empty. Old readers therefore cannot display a later
rank as an independent finding.

**Querying a set.** The functions live in `just_dna_format.meta`. No sample belongs in the module.

1. Give `evaluate_rule(members, min_count=…)` one mapping per member, from canonical site key
   to truth. Combine matching rows at a site by OR. A carried match is true, a called miss
   false and a no-call unknown (`None`). A member needs one true match. Without a count, any
   false member settles the conjunction as false. With a count, enough true variants settle
   it as true and too few even including unknowns settle it as false. The return pair holds
   truth and the unresolved site keys needed for an unknown answer. Both evaluators return
   site keys normalized by `just_dna_format.keys.key_variant`.
2. Give `evaluate_rules(rules, otherwise=…)` the triples (rank, phenotype, return pair) for
   **one** set. Read ranks in ascending order through the first with a true rule, keeping
   every true outcome there. If none fires, use the fallback if supplied. An additional
   outcome supported only by unknown evidence withholds the answer. So does an earlier
   unknown that could prevent a later conflict from being reached. The result is the set of
   labels and a set of missing sites. An empty label set means no rule fired, multiple labels
   mean conflict and `None` means withhold. A counted row outside a set uses its truth directly.

**Gene copies.** `phase` has one closed member, `trans` (`VALID_PHASES`). It needs
`min_count=2` and a single gene. In this case use `in_trans(calls)` instead of the variant
count. Supply one record per site, pairing the counted allele with a sequence of
(allele, haplotype name) pairs, one per copy, including missing values. Use `None` for
unknown alleles and unnamed copies. A null counted allele leaves that target unknown.
For a ranked row pass its truth and unresolved site keys to `evaluate_rules`.

Use the allele's own PSL name, or (chromosome, PS or None, slot) for a phased GT
without PSL. Unphased alleles have no name. All haploid gives false, other non-diploid
or mixed ploidy gives unknown. In diploids a listed allele on both copies suffices,
even unphased. Equal names mean one copy. Different names prove opposite copies only
if they occur together on one diploid record. A single hit with the rest called is false.
Withhold if missing calls or incomparable names could change the answer.
For example, with `PSL=A,B` on `1|2` and `PSL=B,A` on `0|1`, both hits for allele `1`
carry the name `A`. They occupy different slots on the same copy, so `in_trans` returns
`False`. See [the 17 phase cases](probes/VCF_PHASING.md#the-17-cases) for the full set of examples.

### Published prediction models (0.12)

A scored outcome binds a single `model_terms[model=X]` member. Its `link` chooses the prediction
scale (`VALID_LINKS`, checked by `validate_link`). For `multinomial_logit`, each row names its
`phenotype`, optionally identified by one ontology CURIE in `phenotype_id`. Each equation names the
reference class in `versus`, and the reference class leaves that cell empty. An `identity` link
describes an additive score. Either can state sorted, unique `training_ancestry` and a
`weight_coverage_floor`, the matched share of total absolute weight excluding the constant.
An empty floor means full coverage. A multinomial model requires every term.
Agreement on `weight_coverage_floor` and on `call_floor` includes every row, a blank
counting as a value: every outcome row of a model states the same floor, or none does.

Since 0.14, `MetaRow.call_floor` optionally sets the minimum class probability for a
`multinomial_logit` set. Name no outcome below it. Equality qualifies. Values are finite
numbers in [0, 1]. Every outcome row of the model states the same number, or every row
leaves it blank (no call floor); a mix is refused, since a consumer reading the blank row
would name an outcome below its sibling's floor. This is independent of coverage.
The compiler adds the `call_floor` column to `meta.parquet` only if some row states it.
Omitting the column otherwise preserves the bytes of every existing module.

A term is matched when its genotype was observed, or when the site is proven callable and the reference is known.
It is never matched by frequency fill, an LD proxy or an assumed homozygous reference. Its dosage is the number of
copies of the effect allele at the sample's ploidy there. No absolute risk follows from a reference distribution.

Since 0.16 an unbound `identity` model can start at a nonzero value (RM757). Give it at least
one locus term and at most one `covariate=constant` row. Leave `phenotype` empty on every term.
Omit the constant for a start of zero. A model bound in `pgs.csv` still refuses a constant.

A consumer may report an identity score between its floor and full coverage as the observed partial sum,
labelled partial. The sum starts at the same constant, which contributes no weight to coverage.
The consumer withholds every published reference (mean, SD, quantile, AUC) from that sum. A reference it
recomputes over exactly the matched terms is allowed, from their training frequencies or from its own panel
scored over the same terms, labelled with its basis and the coverage it was computed at (D12, D14). The module
declares this rule and checks nothing.

`ModelTermRow` in `model_terms.csv` holds a coefficient per counted allele or an intercept
(`covariate`, from `VALID_COVARIATES`). A locus term states its `effect_allele` and can carry its
training frequency. `ScoreReferenceRow` in `score_references.csv` names the model and a published
`statistic` from the four members of `VALID_STATISTICS`. A quantile states its probability level, and a standard
deviation must be positive. A published `mean` or `quantile` already includes the constant. Add it
once when computing an analytic mean or a mean over matched terms. The `sd` is unchanged.

Since 0.16 (RM653), `auc` gives the area under the ROC curve in [0, 1]. It is unitless and has no
`level`. The optional `ScoreReferenceRow.phenotype` extends the key (model, ancestry, cohort,
statistic, level) when stated. For `multinomial_logit` the only statistic is `auc`. Name one
`meta.csv` phenotype per row, including the class with empty `versus` if measured. Each AUC
describes how well that class's probability separates its members from everyone else in the cohort.
For `identity` leave the class empty, including for `auc`. Only identity scores take distributions.

Ancestry, cohort and citation identify the reference population and source.
`ancestry` takes one superpopulation, or `multi` for a cohort pooled over several (since 0.16, RM732; the set is
`pgs.VALID_TRAINING_ANCESTRY`). Empty is unstated, and before 0.16 could also be a pooled cohort. Neither `multi` nor an empty
cell matches any one person's ancestry.
`canonical_double` rejects non-finite numbers and folds signed zero. `validate_unit_double` also
checks that proportions fall in [0, 1].

A `pgs.csv` row with a `model` binds an identity score. Each `CatalogScoreTermRow` in
`catalog_score_terms.csv` carries one counted allele for that score, build and locus. Its key is
`(pgs_id, source_build, chrom, start, rsid, effect_allele)`, with the effect allele in canonical
uppercase. Two different counted alleles at one site are separate terms. Zero weights
and unplaced rsIDs survive. Optional `weight_type` repeats the score file’s header value and
`hm_match_pos` carries the row’s position-match flag. An absent input leaves its cell empty.
Both are reporting facts in the table signature, outside the scoring digest and effective signature.
The licensed source name is `pgs_catalog:<pgs_id>` at the existing
annotation layer. The [enricher](ENRICHER.md) reports which input answered separately in
`ScoreReport.source`, a closed vocabulary (`SCORE_SOURCES`). This run detail adds no
column to the table or field to the manifest.

The optional manifest block `scoring` (type `Scoring`) records the table’s
fact signature, a `BoundScore` comparison for each bound model, and the number of models with
analytic references.

`pgs.scoring_digest(rows)` takes terms for one score and build. For `jdf1` each row is a fixed
array of strings in the order rsID, chromosome, start, effect allele, other allele, coefficient.
The key layer folds the chromosome (`chr15` is `15`), lowercases the rsID and uppercases the alleles.
`start` is written as a plain integer (`28120472`). The coefficient is read as a float and written as
Python's float repr, which is not the shortest decimal a reader might expect: 0 and -0 are `0.0`, 1 is
`1.0`, 0.50 is `0.5`, 0.00001 is `1e-05` and 1e16 is `1e+16`. An absent cell is the empty string. Sort
the arrays lexicographically and encode them as a compact JSON array in UTF-8 without whitespace or
ASCII escaping. Prefix the lowercase SHA-256 hex of those bytes with `jdf1:`. The pinned vector
(`schema/tests/test_catalog_score_terms.py`, one placed and one unplaced term) is these exact bytes,
and a test hashes them from this page:

<!-- jdf1-vector -->
```text
[["rs12913832","15","28120472","A","G","0.5"],["rs1800407","","","AT","","0.0"]]
```

Their digest is `jdf1:4f3dfe93b66b2e8d1a513acdf6b57c223cc8749238c7b21ada773a7915b6c1b1`. `jdf1` is
frozen: these spellings are its contract, and a pin published under it stands. A duplicate canonical
term refuses. Positions make the fingerprint build-specific. Frequency and provenance do not
enter it. The effective signature in `scoring.bound_models` uses `fact_signature` over the same
six canonical fields plus the counted allele’s frequency, with native numeric types. An authored
event with several non-counted alleles represents them in sorted, comma-separated order.

#### Computing the same pin from columns (0.15, RM682)

`just_dna_format.pgs.scoring_digest_columns` takes eight equal-length Python sequences by keyword.
Pass the six term columns `rsid`, `chrom`, `start`, `effect_allele`, `other_allele` and `coefficient`,
plus `pgs_id` and `source_build` for every term. The last two columns must identify one score on
one build and stay outside the hash. A caller with those labels in a file header can repeat each
label for the length of the file. Use `to_list()` on a Polars column or `to_pylist()` on an Arrow column.

The inputs are the cells of `CatalogScoreTermRow`. Use `None` for a missing rsID or other allele.
An unplaced term needs an rsID and `None` for both chromosome and start. Numeric cells can be numbers
or their string spellings. The function validates cells and uses the same key rules, sort and JSON
encoding as `scoring_digest`, without building a row model per term. An empty score, a partial
placement, a term without a key, an invalid cell or a repeated canonical term refuses the whole call.
Since 0.15.3 (RM733) an invalid cell or placement raises pydantic's `ValidationError` here too, as building
the row does. Before, an allele, a non-finite coefficient or a half placement raised a plain `ValueError`.
For `start`, `coefficient` and `rsid`, the function validates a whole column at once and the error
location gives the zero-based index of the first invalid cell in that column (0.15.3, RM765).

#### Replaying a bound identity score (0.15, RM680)

`just_dna_format.catalog_scores.effective_terms(base_rows, override_rows)` returns an immutable
`EffectiveScore`. Its `terms` tuple holds one `EffectiveTerm` per counted allele, with the seven
canonical fields above. Its `effective_signature` covers those terms, including any stated frequency.
`redundant` counts edits that leave the scoring fields unchanged, including a deletion that found
nothing. A change to frequency alone is redundant for scoring but changes the signature.
`shared_sites` counts loci that still have several counted alleles after all edits.

Select `CatalogScoreTermRow` rows for the binding's `pgs_id` and build, and `ModelTermRow` rows
for its local model (compare handles with `keys.key_text`). Pass an empty sequence for no edits.
When reading the artifact, pass the model's `model_terms.parquet` rows through `override_rows`
(0.16, RM746). It keeps the resolved positions and drops a `ref` that resolution filled alone, since
only an authored pair supplies the event's alleles. A row without `authored_ident` raises `ValueError`.
Since 0.17 (RM799), the reader can supply `authored_ident` as an iterable or an array with `tolist()`.
The returned term keeps the identifiers as a list. Each member must be text naming one of
`IDENTITY_FIELDS`. A string in place of the list, a binary buffer, a nested list or an unknown
name raises the same error as a missing cell. An empty list still means no identity cells were authored.
For the base, select `CatalogScoreTermRow`'s `model_fields` and validate each row.

```python
from just_dna_format.catalog_scores import effective_terms, override_rows
from just_dna_format.pgs import scoring_digest

bound = manifest.scoring.bound_models[model]
if scoring_digest(base_rows) != bound.scoring_digest:
    raise ValueError("Catalog base differs from the manifest")
replay = effective_terms(base_rows, override_rows(model_term_rows))
if replay.effective_signature != bound.effective_signature:
    raise ValueError("Effective terms differ from the manifest")
```

Every edit addresses the pristine base by chromosome and start, or by rsID if unplaced.
At a single-term locus the counted allele may change. At a shared locus it selects the term
to edit. A zero override deletes that term, while a zero in the base survives until edited.
A new locus can add one term per counted allele. Loci keep first-seen order. Within each locus
the untouched terms precede replacements in edit order. Input rows are left intact.

An empty base, mixed scores or builds, or edits for several models raise `ValueError`.
Replay refusals raise `findings.CodedRefusal`. Read `exc.error.code` for `catalog_terms_repeated`
(a repeated base allele at a locus) or `score_override_unappliable` (a non-locus or phenotype
term, missing counted allele, ambiguous rsID, unknown allele at a shared site, or two edits
to one target). The compiler prefixes the same message with the bound model and score ID.

### Precedence, from the conditions

`member_rank(member, target)` is `(3, 0)` for a concrete row key, `(2, 0)` for a locus, `(1, n)` for a
selector of `n` conditions, compared as tuples; equal ranks are incomparable. Across tables, a diplotype
outranks the alleles it contains, and a row scoped by `sex` or `drug` outranks the same key without that
scope, for that sex or drug (one scoped on both outranks either).
Two incomparable rows that state different values withhold the column. The compiler applies it.

## The model-organism table (0.8, RM335) — `model_organisms.csv`

One row is one model-organism lifespan finding about a **human gene**: `gene` (required, the human HGNC
symbol), `orthologue`, `species`, `model_type`, `sex`, `diet`, `lifespan_effect`, `concordance`, `pmid`,
`doi`. `ModelOrganismRow` (`just_dna_format.model_organisms`) is an `AuthoredModel` and inherits
`spec.CitationPair`.

- **The key is every column except the finding's two**, `lifespan_effect` and `concordance`: one gene,
  orthologue, species, intervention, sex, diet and citation are one experiment, so the same experiment
  stated twice is refused as a duplicate. A male and a female cohort are two rows.
- **`concordance` is closed** (`concordant`, `discordant`, `nonmonotone`). Empty is unstated, never a
  fourth member: it is what a source's "unclear" becomes.
- **`pmid` and `doi` are optional, and an uncited row draws no warning.** A row that does cite follows the
  pair's rules (`pmid=NONE` makes `doi` mandatory, RM336). Its `pmid` is a citation site the literature
  checks read (`_CITING_TABLE_KINDS`).
- **`sex` is the animals' sex, free text** (`female`, `both`, `hermaphrodite`). It is not `meta.csv`'s
  `sex`, which is a closed condition a consumer matches against a person's karyotype; the two share a word
  and not an axis.
- **Annotation only.** Nothing here reaches an effect column, a weight, a tier or a meta-table member, and
  the table is not a lead table: `model_organisms.parquet` is in `ARTIFACT_PARQUETS` and not in
  `LEAD_PARQUETS`, and a module carrying only this file is refused as having no recognized table. Its
  genes do not enter `manifest.stats.genes`, which counts the genes a module's findings are about.
- **`gene` has no model-level grammar**, like `VariantRow.gene`; the enricher's `check-identifiers`
  reads it for HGNC currency because the table is in `DRAFTABLE`.

## Local draft provenance

Since 0.13 the drafter writes `draft_rows.csv` (`layout.DRAFT_ROWS_CSV`) at the module root or in `derived/`. Each
`just_dna_format.draft_rows.DraftRow` records one occurrence, sorted by its three columns in order.

| Column | Meaning |
|---|---|
| `source` | The provider. Its entry in `DRAFT_PROJECTIONS` determines the table and columns. |
| `dataset` | The release the provider read. A blank cannot establish a copy. |
| `row_digest` | SHA-256 with the `sha256:` prefix over the UTF-8 identity and checked cells, in projection order. Strip each raw CSV cell, treat missing as empty and join with U+001F. |

Equal projections appear as many times as the drafter wrote them. This file stays local, outside
`manifest.derived`, `content_signature`, `source_signature` and `artifact.digest`. The compiler
does not read it. Publishing and reversing leave it behind.

**Do not edit this file.** Principle 9 prices a machine-written CSV at half cost because a person
can open it. Adding a digest by hand can silence a comparison, as can changing
`SourceRow.draft_digest`. A row can suppress a comparison only when the provider's annotation
licence row and the recorded row both name the release being checked.

## The verification attestation (0.6) — `verification.json`

A downloaded manifest is detailed about how rs-numbers were *resolved* and, until 0.6, silent about
whether any claim was ever *checked*. A module whose clinical calls were cross-checked against ClinVar
and one where the check never ran shipped **identical** manifests — not through an oversight in some
path, but because no field existed that could differ. `verification.json` is the field, one layer down
from the fix 0.5.2 made on `EnrichmentResult` (S4: an empty conflict list says both "compared
everything" and "never compared"). The layer that outlives the run had inherited none of it.

**Shape.** `manifest.VerificationDoc` — an attestation over `VerificationRecord`s, one per check:
`check` (`VALID_VERIFICATION_CHECKS`), `subjects`, `findings`, `skipped?`
(`VALID_VERIFICATION_SKIPS`), `detail?`, `source?`, `release?`, `checked_at?`, and since 0.8
`checked_source?`, `witness_source?`, `independence?` (`VALID_VERIFICATION_INDEPENDENCE`) and
`undecided?`, with `drafted_copies?` added in 0.13 and `missing_ref_count?` in 0.14. The facts are
`check`/`subjects`/`findings`/`skipped`/`source`/`release`/`checked_source`/`witness_source`/`undecided`/
`drafted_copies`/`missing_ref_count`. Prose, the timestamp and the derived `independence` are out. The compiler
confirms it and stamps `manifest.verification`.

- **`VerificationRecord.skipped` (RM689, RM711, 0.15)** gains `no_credential` for a check that
  needs a credential the run did not supply and `no_client` for one that needs a client the run
  could not load or was not given. A failed Atlas connection records `unreachable`. `offline`
  means the check needed egress and the run had none. Earlier AlphaGenome records that used
  `offline` for all these cases still read unchanged.

- **`VerificationRecord.missing_ref_count` (RM592, 0.14)** counts located rows outside
  `reference_allele`'s `subjects` because they lack a reference base. An all-missing input
  carries the count beside `nothing_to_check`. An older record or an unrequested check
  reads as `None`. A reported zero enters the verification signature. An omitted count
  leaves an older record's signature unchanged.

- **`VerificationRecord.drafted_copies` (RM560, 0.13)** counts claim rows excluded as copies
  of the release checked. Zero means the check found no copies. Null covers older records, checks
  without row provenance and whole-leg skips. ClinVar counts copies by row and independent
  comparisons by answered locus. For allele functions only CPIC contributes copies, while
  `subjects` counts the union of allele keys compared by CPIC and PharmVar. The optional count
  joins `VERIFICATION_FACT_FIELDS`. Dropping nulls preserves existing signatures.

- **A check names its witness (RM292, 0.8).** `checked_source` is where the values the check read came
  from — `authored` (`vocab.AUTHORED_SOURCE`) for cells the module's author wrote, or a source key when
  the run established they are that source's copy — and `witness_source` is what they were compared
  against. When the checked side is the witness the record's `independence` reads `self_consistent`,
  never `independent`: agreement with the source a value was copied from proves nothing about the value
  (a disagreement still says the source moved). It is derived on the model
  (`VerificationRecord.derived_independence`), so a record cannot state one its two sources contradict,
  and it is withheld when either side is unknown or the checked side is one of several witnesses. `witness_source` is not `source`: `source` is a single licence-table
  join key and stays null on a check with two authorities, where `witness_source` names them all,
  `+`-joined in sorted order. **`undecided`** is the count a tolerance abstained on, outside `subjects`
  (`@tautology-zero`): null for a check with no tolerance class, 0 for one whose class was empty, and
  allowed on a skip, because a check that reached a verdict on nothing may still have abstained on
  something. The values each check states, and why, are the enricher's roster
  ([ENRICHER.md](ENRICHER.md), the check table). All four are optional and `None` on every record
  written before 0.8, and `fact_signature` drops a `None`, so no attestation already on disk moved.

- **A JSON document, not a fifth fact CSV, and the reason is structural.** The object has two levels —
  one attestation over many records — and a CSV expresses that only with a non-data service row (the
  shape RM36 rejected) or by repeating the attestation on every row, where two rows can then disagree
  about a per-run fact. `provenance.json` is the precedent for exactly this shape. It also keeps the
  attestation out of the family whose **human-overridability is a designed feature**: a curator
  editing `frequencies.csv` is doing the intended thing, while editing an attestation is writing a
  claim nobody put — the case the 0.6 charter amendment says "wants a mechanism rather than a
  convention".
- **Two counts, never a boolean.** `subjects=0` with no `skipped` means the check ran and had nothing
  in scope; a `skipped` key means it did not run. Those are different statements and cannot share a
  value. `vrs_alleles`/`vrs_alleles_identified` is the precedent.
- **Both vocabularies are closed, and fixed for the major.** Free-string check names would recreate
  RM44 one level down — one spelling from the enricher, another from a registry, a substring match
  from a consumer. Skip reasons are closed for a second reason: backfill triage branches on *why*, so
  prose there relocates the substring matching rather than ending it. The human sentence rides in
  `detail`, **beside** the key.
- **The binding covers the AUTHORED bytes only** (`compiler.authored_input_entries` — `module_spec.yaml`,
  `variants.csv`, `studies.csv`, the table kinds). Every check compares something a human wrote, so
  those are what the claim is about; the derived sidecars carry a `fetched_at` per row and binding to
  them would perish the attestation on a re-enrichment that changed nothing anyone claimed. The cost is
  real and stated rather than hidden: re-running the enricher against a fresher ClinVar leaves the
  attestation matching, so read **currency off each record's `release`**, never off the binding.
- **Line endings are outside it too, and nothing else about the bytes is (RM82, 0.6).** The binding
  reads `\r\n` as `\n`, so an editor that normalizes newlines — or a checkout with `core.autocrlf` —
  no longer un-closes a module in which no value moved. It stops there on purpose: a BOM, trailing
  whitespace and a missing final newline are things a human typed, so they remain edits. The transform
  is `integrity.newline_normalized_file_entry`, used by this binding and by nothing else, and it
  normalizes the **size** as well as the digest — `artifact_digest` hashes `size` beside `sha256`, so
  normalizing only the bytes would have moved the binding on exactly the files the change exists for.
  `manifest.inputs[]` and `artifact.digest` keep following every byte: they answer *are these the exact
  bytes*, which is a different question and keeps a different answer.
- **The proof-of-work is one per document per run, ~0.7s at 20 bits, and the nonce is the smallest one
  counting up from zero.** Smallest, never random: a random nonce gives the file different bytes every
  run for the same content. Per row or per check it would turn a ClinVar-scale build into days.
- **A stale or non-matching attestation warns and the block is DROPPED**; the compile succeeds and the
  manifest says nothing, which is the correct reading. Making a mismatch fatal was considered and
  rejected: the goal is that a stale record never becomes a published *claim*, not that it be
  impossible to write while editing.
- **`reverse_module` does not re-emit it**, and must not. Reverse rebuilds a spec from the artifact,
  where the document is not — the same structural reason `rsid_alternates` is unrecoverable. A
  reversed module carries no block, which is the honest *says nothing*; re-attesting means re-running
  the checks.

### The closure (RM73) — the authoring phase, ended

`VerificationDoc.closure` is an optional `Closure` — `closed_at`, `closed_by?`, `signature?` — written
by `just-dna-compiler close` and by nothing else. It answers a different question from the records
beside it: they say *these checks were put against these bytes*, it says *a human declared these bytes
final*. A module may legitimately carry either alone.

- **It rides this document rather than a file of its own, and that is the entire design.** Everything
  a phase boundary needs was already here: `module_hash` binds the authored set, and the compiler
  recomputes it and drops the block on any mismatch. So an edit after closing un-closes the module for
  free, with no second binding, no second staleness rule and no second transport to keep in step. A
  free-standing `closure.json` would also be dropped silently by `reverse` — the RM51 class.
- **Outside `pow_digest`'s payload**, which stays `module_hash|signature|nonce`. Closing an attested
  document therefore re-mines nothing, and every attestation written before 0.6 still verifies against
  a reader that knows about closures.
- **Deliberate, never a side effect.** `validate` stays read-only however cleanly it passes: a record
  stamped by whatever happened to execute says only *someone ran a tool*, which is the defect RM73
  levels at an attestation produced as a by-product. Closing refuses a spec that does not validate —
  an authored set the compiler will not accept is not finished — and does **not** refuse on warnings,
  or a module carrying a finding no authored edit can clear could never be closed at all.
- **`closed_by` is untrusted; the signature is not.** An Ed25519 signature over `module_hash` (the same
  `signing.sign_digest` the artifact signature uses) makes the act attributable. Unsigned is legal and
  still change-evident — this format offers tamper-*evidence*, never tamper-proofing. But a **present**
  signature that fails to verify drops the whole document: absence is a limit, a claim is a claim.
- **It moves no identity.** `verification.json` is a derived sidecar, in neither `content_signature`
  nor `artifact.digest` — measured by compiling all sixteen reference examples before and after
  closing them, with every digest and signature byte-identical.
- **An enricher run leaves a closed module closed**, since enrichment writes only derived sidecars,
  which are outside the binding. Where the authored bytes *have* moved, `record_verification` drops the
  closure rather than re-binding it: only the author may make that claim again.
- **Absent is the ordinary state and it warns**, in both modes, in `validate` and `compile` alike.
  Requiring it is filed for 1.0 and is **blocked** there — reverse cannot re-emit the document, so
  under a gate `compile → reverse → compile` would refuse on step 3. See ROADMAP_1_0 § RM73 (gate
  half); the asymmetry is free today only because warnings feed no digest and no signature.

**Nothing in `manifest.verification` is trusted, and the block's every field description says so.**
`compiled_by` has carried that warning for one field since the beginning; here it has to be on all of
them. A **forged pass is worse than silence** — a consumer that reads "the clinical calls were
cross-checked" off a manifest it did not produce, and believes it, is worse off than one that reads
nothing at all. The binding hash and the proof-of-work do not change this: they defend against a
**stale** record on an honestly-produced module, which is the accidental case, and nothing here is
built to resist a deliberate one. A holder of the module's own bytes can confirm the block by
recomputing `module_binding(authored_input_entries(spec_dir))` and comparing it with
`verification.module_hash`; a holder of only the manifest cannot, and should treat each record as a
claim by whoever **that record's** `producer` names. The real guarantee in this format is
`manifest.signature`, a detached Ed25519 signature over `artifact.digest` made by a party the client
pins.

**`verification.merge_records` keeps one record per check.** While the authored bytes still
bind, a check omitted from the new run keeps its record. A fresh `ran` replaces the old record
and a fresh skip replaces an older skip. A skip preserves a prior run (RM72) with one exception
for every check (RM586, 0.12). The skip `nothing_to_check` replaces a run when `subjects` and
`findings` are both zero. Even then, `offline` leaves the earlier run in place.
When the binding changes, only the fresh records survive (RM423).

**`producer` is on the record as well as on the block, and the two answer different questions
(S71).** `VerificationRecord.producer` names who put *that* check, beside the `source`, `release` and
`checked_at` that already describe that one piece of work; `Verification.producer` names what last
**wrote the file**, pairing with `produced_at`. The split exists because `merge_records` deliberately
carries an older run's record across rather than letting a newer run's silence delete it, so the
document-level field is restamped over records the naming release did not produce — a module carrying
a 0.6.4 `clinical_significance` record came back attributing it to 0.6.6. Read the per-record field
when asking *does this check predate that fix*, which is the question `checked_at` alone answers only
by hand-mapping a timestamp to a release. Both are outside the fact set for the same reason
`checked_at` is — who ran a check is a fact about the run, not about the module — so the field is
additive and moved no published `verification.signature`. It is `str | None`, and `None` on a record
written before the field existed reads as *not recorded*, never as a particular release.

## The resolution table (0.5, **provisional**)

`resolution.ResolutionRow` → `resolution.csv` — persisted, source-independent rsid↔coordinate facts the
compiler consumes *instead of* querying any reference, so the compiler owns no Ensembl/DuckDB convention.
Produced by [`just-dna-enricher`](ENRICHER.md); a human may hand-author or edit it.

**It is a build-time artifact, and it gets no parquet — deliberately.** Every other table here is either
authored input or a published fact table with a parquet beside it; this one is neither. Its only two
consumers are the compiler, which reads it to resolve a key, and the enricher's own update run, which
merges into it. Promoting it to a published table would make it a consumer contract it was never designed
to be — its provenance columns are explicitly outside the fact set, `reverse_module` leaves the
time-varying ones to the enricher, and a downstream reader keying on it would be reading the *lookup* rather than the *answer*,
which is materialized into `weights.parquet` and the positional tables where it belongs. This is written
down here because "publish it as a parquet" is the first repair anyone proposes on finding a table that
does not carry a coordinate, and it is the wrong one — RM43 (0.6) is the right one, and it is what makes
"materialized into the positional tables where it belongs" true rather than aspirational. What does ride
a parquet is the answer **per row**, beside the row it answers. On `weights.parquet` and every
positional parquet, `resolution_loci` (RM364) holds the loci the table files under the row's authored
key, so `reverse` can rebuild the table even when the fill left the row's own cells alone.

On `studies.parquet`, `proxy_loci` (RM331) holds the LD proxy's placements. Beside it, the optional
`variant_loci` (RM604, 0.13) holds the placements filed under the study's own `variant_key` when
neither weights nor a positional table carries that key. It is null for a key already carried,
a citation naming no variant, or a key with no positioned answer on the module's build. Both columns
are compiler-filled `pl.List(RESOLUTION_LOCUS_DTYPE)` in `locus_index` order. Neither is authored.

- **Join key:** `variant_key` (the frozen authored identity). **Facts** (feed `resolution_signature`):
  `rsid?`, `chrom?`, `start? (ge=0)`, `ref?`, `alts?`, `genome_build="GRCh38"` (the RM15 forward hook),
  `locus_index=0` (0 for 1:1; `0..N-1` for a one-to-many rsid expansion). **Provenance** (excluded from
  the signature): `source?`, `authority?`, `status?` (`VALID_RESOLUTION_STATUS = {resolved, not_found, ambiguous}`;
  `not_found` = "looked, genuinely absent"; `ambiguous` = a reverse position→rsid back-fill hit several
  rsids for the exact allele — a dbSNP merge), `rsid_alternates?` (the full candidate list when
  `ambiguous`, with the recorded candidate or otherwise the lowest rs-number in `rsid`), `rsid_current?` / `rsid_status?`
  (`VALID_RSID_STATUS = {live, merged, absent, withdrawn}` — what dbSNP says about `rsid` today),
  `fetched_at?`, `placement_witness?`, `placement_verdict?`, `left_aligned?`, `authored_event?`, `judged_coordinate?`, `source_release?`, `source_loci?` (0.8, below).
- **`source` names the link; `authority` names the licensed source it speaks for (RM33).** `source` is
  `ensembl-rest`/`ensembl-graphql`/`cache`/`clinvar`/`gnomad`/`authored`/`reversed`/`manual` — *which link
  answered* (`ensembl-graphql` is no longer written since its leg was retired in 0.8, and still reads), which matters for diagnosing a compile and has no other home. `authority` is the thing
  `sources.csv.source` joins on (`ensembl`, `clinvar`, `gnomad`), and it is **empty** where there is no
  external source to name: `authored` is the module's own bytes, `manual` is a human. A `reversed` row
  keeps the authority of the row it was reversed from, since its facts are still that source's (RM380). Before the split, the compiler compared the link against `sources.csv` by string and every
  enriched module was told `ensembl-rest` has no terms recorded. The link→authority map lives in the
  **enricher**, the only tier permitted a source convention (P2) — never in the compiler.
  Every *other* fact table's `source` already names the licensed source directly, so only this table
  needs the second column; where a route needs distinguishing there, `dataset` does it.
- **`rsid_current`/`rsid_status` are provenance, and the exclusion is load-bearing.** They describe
  *time-varying external state*: inside the fact set, `resolution_signature` would change the day dbSNP
  merged something, with no change to the module, and would stop being reproducible from the module's
  own content. The value is also **recorded, never substituted** — `weights.parquet` carries `rsid` as
  identity, so writing a merged-into label into the artifact would migrate `variant_key` by network
  lookup and break the round-trip fixed point (see ROADMAP § *the stale-identifier collision*).
  The live check reports an unserved id as `absent` because its response cannot distinguish a
  never-assigned id from a retraction. A curator can record an established retraction as `withdrawn`.
  Offline enrichment also writes `withdrawn` when dbSNP's unsupported record supplies a last GRCh38
  placement. Both compile modes warn on a placed withdrawal and refuse an unplaced one. For a merge with several placed targets,
  `rsid_alternates` lists the candidates and `rsid_current` records the selected target.
  `ResolutionRow.placed_at_merge_target` identifies the rows for which a dbSNP history read is
  recorded beside coordinates Ensembl supplied: a placed merge **and** a placed withdrawal (RM546).
  It is the placement half only and cannot tell the two apart; a reader that must asks
  `ResolutionRow.placed_withdrawal`, true for the withdrawal reading alone (RM548). Since 0.11 the optional derived `dbsnp_history_release`
  records the history snapshot read for the subject, including a lookup that yielded no placement.
  A placed merge carries `authority=ensembl`, its coordinate release in `source_release`, and the
  history release for the dbSNP licence row. Reverse preserves all three. An empty history release
  means the row records no history read. A pre-round placed merge with only the dbSNP release
  retains that release at load and leaves the Ensembl release unknown. These releases are outside
  the resolution fact signature.
- **Reverse gives back every column a parquet's locus carries (RM380).** Each variant parquet's
  `resolution_loci` (and each of `studies.parquet`'s `proxy_loci` and `variant_loci`) carries every
  `ResolutionRow` column but the ones
  `parquets.RESOLUTION_LOCUS_EXCLUDED` names with a reason, the struct is derived from the model, and a
  test asserts the model's fields equal the carried ones plus the excluded ones. So `authority`,
  `placement_witness`/`placement_verdict`, `left_aligned`, `source_release`, `caid`, `vrs_id`/`vrs_spec`
  `authored_event`/`judged_coordinate` and `status` survive the round trip (an `ambiguous` pick stays one;
  a row rebuilt from a parquet row's own cells reads `resolved`). Reverse stamps `source=reversed`.
  A stated non-`live` `rsid_status` keeps a positioned locus for offline replay (RM547). Any kept locus
  returns its recorded `rsid_status` and `fetched_at`, including a `live` observation. A cell rebuild
  leaves both blank. A fetch date alone never keeps a locus. Re-running the enricher recovers the
  omitted `rsid_alternates` and `rsid_current`, which describe the reference at the time of the lookup. Before
  RM380 the struct was a hand-kept list and every 0.8 provenance column the enricher began to write was
  dropped by the first round trip, so the second lap's compile read a table that said less than the first.
- It is a **standalone `BaseModel`** (not `AuthoredModel`) with `extra="forbid"` — a resolution fact is
  not an annotation and must not inherit VariantRow's annotation validators; it reuses only the shared
  `rsid` grammar and the `status` vocabulary.
- **Cross-references (0.5, outside the fact set):** `vrs_id?` (`ga4gh:VA.…`), `vrs_spec?` (`"2.0"`),
  `caid?` (`CA\d+`); `vrs_id` and `caid` with a grammar validator. Three registries, three columns — never one
  overloaded `identifier` field (Principle 5). They stay out of `RESOLUTION_FACT_FIELDS` so adding them
  moves no existing `resolution_signature`; the identity they carry reaches the artifact through
  `variant_key` for a resolved substitution, and since 0.8 `vrs_id` itself reaches every variant parquet
  (RM270), so the fact set does not need them.
- **`vrs_spec` is the per-row VRS version, and since 0.8 it is read (RM304).** It records the VRS minor
  the row's ids were minted under, written by the run that minted them and by no later one — an empty
  cell is *unstated*, never the current version, because merge-not-clobber forbids a later pass writing
  into an earlier pass's row. The module-wide half is the pin, `manifest.compilation.vrs_version`:
  the rule this compiler verifies against, `None` when no allele carries an id. A row whose `vrs_spec`
  differs from the pin is reported as `vrs_version_differs`, beside each allele's own verdict; only a
  substitution under another VRS **major**, whose digest serialization differs, is counted there instead
  of being a mismatch.
  Both halves exist because a pin alone cannot describe a table mixing runs, and a per-row value alone
  cannot say which version is intended. RM304 was filed believing nothing recorded a version; the
  per-row half had shipped in 0.5 under this name, and 0.8 added the pin, the comparison and the
  minter reading its version off `ga4gh.vrs`. **Since RM270 (0.8) both reach the artifact**: every
  variant parquet carries `vrs_id` and `vrs_spec`, copied from this table by allele (COMPILER.md § *The
  VRS ids on the variant parquets*), and `reverse` writes them back, so they survive a round trip.
  `frequencies.parquet`'s `vrs_id` is gnomAD's and gets no `vrs_spec`.
- **`placement_witness` and `placement_verdict` say who else placed the row, and what they said (0.8,
  RM267).** Provenance, outside the fact set: which second authority the enricher asked where this rsID
  sits (`clinvar`, `clinvar_gkm`, and on an online run `ensembl` for a snapshot indel neither of those
  holds, `+`-joined), and its
  answer (`VALID_PLACEMENT_VERDICTS`, about **every ALT the row lists**: `same_event` — one VRS id, or
  one left-aligned spelling, for each ALT; `undecided` — another spelling nothing this run held could
  settle, an offline run; `unplaced` — some ALT has no placement by the witness, which may hold the
  others, so the row has one witness only). A multi-allelic row whose witness holds only the allele a
  module is about reads `unplaced` (RM493: HFE's `rs1800562` at G>A,T, ClinVar G>A only); the per-ALT
  answer is formed and then discarded, so no reader can recover it from the row. `ensembl` is Ensembl
  REST, the snapshot's own authority: its `same_event` is self-consistent rather than independent, and
  the row still has one independent witness only. Both empty means nobody was asked: none was loaded,
  the row's own link is ClinVar's, or REST could not be reached. Two columns, not
  one, because who was asked and what they answered are two axes (P5). There is no `different_event`:
  a placement two authorities give as two events is **withheld** — that locus gets no row, and an rsID
  left with none is unresolved — so that answer never reaches a written row. `same_event` means every
  ALT of the row was placed the same; one ALT no witness holds makes the row `unplaced`. Before 0.8 every coordinate here had one
  witness and `authority=ensembl` read the same whether a second authority agreed, disagreed or was
  never asked (S117, S121). Reverse cannot emit them, for `authority`'s reason above.
- **`left_aligned` is the spelling verdict the enricher stamps (0.8, RM270).** Tri-state, outside the
  fact set: `true` when the row's spelling was checked to be the leftmost parsimonious one ALT by ALT
  (the spelling a caller's `bcftools norm -m -any` writes), `false` when it was checked and is not,
  empty when unknown (no reference read, a non-nucleotide allele, a row written before 0.8). A coordinate
  the enricher fills from an rsID is written left-aligned, so it reads `true` wherever a read was made;
  a coordinate a module authored, and a pair's recorded reference locus, are recorded as given and only
  judged. A stamped verdict rather than an authored `coordinate_normalization` key: an author's claim of
  a convention is one no offline tier can check. A `false` row's indel joins a caller's spelling only
  through `vrs_id`. Reverse cannot emit it, for `authority`'s reason above.
- **`authored_event` is the enricher's verdict on the authored spelling (0.8, RM375).** Outside the fact
  set, `VALID_AUTHORED_EVENT_VERDICTS`: `same_event` — the coordinate the module authored for this subject
  is another spelling of this row's event (an indel anchored elsewhere in its repeat, NUDT15's
  `13:48041104 G>GG` against `13:48041103 T>TG`); `different_event` — it is not; `undecided` — nothing the
  run held could tell (no reference read, a padded `ref`, a position inside the event that is no
  anchor). Written only where the authored `chrom`, `start` or `ref` differs from the row's; empty where
  they agree, and on a row written before 0.8. **`judged_coordinate`** beside it (a pair: both or
  neither) is the coordinate judged. `authored_coordinate_key(chrom, start, ref, alts=None)` gives
  `chrom:start[:ref]` without ALTs (the contig empty for a half coordinate). With ALTs it gives
  `chrom:start:ref:alts`, since 0.15 for lists containing a symbolic allele and since 0.16 for spelled
  alleles too (RM747). Each comma-separated member is trimmed and uppercased and the list sorted.
  The verdict is shared by rows under the same key. From 0.16 the enricher judges each distinct
  list first. For `same_event` it records only members of agreeing lists that individually spell
  the locus's event at the judged coordinate (RM783), once each. A row there with no ALT needs
  only the coordinate. A row stating ALTs needs at least one in the record. An older record with
  the coordinate alone still applies to a spelled row at that coordinate, even after an ALT edit.
  The compiler reads `same_event` as agreement only for a row covered by that record and judges nothing
  itself (P2). Unlike the two verdicts above, **reverse carries it**: the parquets'
  `resolution_loci` struct has both fields, so the second lap reads the verdict the first did.
- **`source_release` names the release that answered the row (0.8, RM373).** Provenance beside the
  claim, so outside the fact set (`@provenance-beside-a-claim-is-outside-content-identity`): two releases
  agreeing on a placement hash equal, and a release that moves a fact moves a fact column, which the
  signature already sees. `source` names the link and `authority` the licensed source, and neither named
  the release, so an old-release answer and a new-release one read alike to every tier (the 0.8 Ensembl
  migration probe). The value is the release as the answering source states it: an Ensembl snapshot's
  `manifest.json` `release_id` (`ensembl-variation-2026_07_13-vep116.0`) or `release.json` `dataset`, a
  ClinVar snapshot's `clinvar_<date>`, live REST's data release from `/info/data` (`ensembl_116`, never
  `/info/rest`, which is the REST software's version). Written only by the run
  that answered the row: a row a later run carries forward keeps it, a row written before 0.8 keeps
  none, and nothing back-fills one (`@sidecar-authoritative`); `enrich --rederive` re-answers every row
  and stamps each. **Empty is "not recorded", never "current"**: the old Ensembl repo states no release,
  the retired GraphQL link stated none, gnomAD's dataset id (`gnomad_r4`) names a release line rather than a release, an
  authored or `manual` row has no source that answered, and an
  answer seeded from an interrupted run's journal never had its release written down. Per row rather
  than per table because merge-not-clobber makes a table two releases answered the normal case. Reverse
  writes it back from the parquets' resolution loci (RM380), as it does `authority`. The licence rows `enrich` writes take their `dataset`
  from it (ENRICHER.md § *Which release answered*).
- **`source_loci` is the source's whole answer beside the narrowed one (0.8, RM387).** The rows under an
  rsID's own key are the loci its authored genotype can sit on: the hosting filter, a disputed placement
  (RM267) and the pseudoautosomal choice all run before they are written. A
  positional row's rsID is back-filled from the source's unfiltered answer. So the rows were never every
  place the source put the rsID, and RM374's check read them as if they were. `source_loci` records every
  place the links answered the rsID at in the run that wrote the row (`chrom:start`, comma-joined, sorted:
  `5:500,6:600`; `resolution.source_loci_cell` writes it and `split_source_loci` reads it, and a malformed
  cell is refused at load). It is written on the rows under the rsID's own key, and only where that set
  holds a place they stand for nowhere (a respelled piece stands for its source locus and a Y
  pseudoautosomal twin for its X partner, the compiler's fold), so a cleanly resolved rsID carries nothing
  new. The finding's sentence names the offered places when it fires against a recorded set. **Empty means the rows
  place the whole answer, or the row predates the column**, and the compiler reads either as the whole
  answer, which keeps RM374's stale case firing; `enrich --rederive` writes the column. Outside the fact
  set: it records what was offered beside the placement chosen. **Reverse carries it** on the parquets'
  `resolution_loci` struct, and a key whose locus records it always keeps its loci, so the second lap reads
  the answer the first did.
- **`RESOLUTION_FACT_FIELDS`** names the fact columns; `integrity.resolution_signature` hashes only
  those (provenance deliberately excluded), so a human-filled and an Ensembl-filled table with identical
  facts hash equal.

> **Bound by the major since 0.5.0.** `resolution.csv` was new in 0.5, and while 0.5 was in
> development its shape (columns, keying, the `status` vocabulary, how expansion is encoded) was free to
> be refactored wholesale, because no published module carried it. 0.5.0 shipped it, so the
> additive-within-a-major and requiredness obligations (Principles 3/8) hold for it as for every other
> published table: a new optional column is a minor, and removing, promoting or retyping one waits for
> the major. The stable parts of the contract (`variant_key` identity, `artifact.digest`,
> `content_signature`) were never affected by resolution's shape.

## The hash family — the complete roster

Twenty-three functions, in three groups. The fact-signature family is now **eighteen**, with
one function per derived sidecar, including resolution, plus the shared `fact_signature`.
The remaining five cover content and byte identity and verification.

**Content and byte identity** — `content_signature` (`integrity.py`) over the authored rows,
independent of the reference that resolved them and of the module's name and display metadata; and
`artifact.digest`, the Merkle root the *compiler* builds over `ARTIFACT_PARQUETS`. These are the two
halves of Principle 4 and they answer different questions: *this data, however compiled* versus *these
bytes, from this compiler*.

**The fact-signature family** — one shared discipline, `fact_signature`, and the per-table functions
built on it: `frequency_signature`, `gene_metrics_signature`, `literature_signature`,
`gene_validity_signature`, `clinical_assertion_signature`, `gwas_effect_signature`, `gwas_summary_stat_signature`,
`clin_sig_concordance_signature`, `clin_sig_authority_call_signature`, `expression_effect_signature`,
`locus_to_gene_signature`, `colocalisation_signature`, `consequence_signature`, `ld_pair_signature`,
`catalog_score_term_signature`, `source_signature`, `resolution_signature`. Each hashes a **normalized fact tuple** rather than raw bytes, which is the
whole point — these tables are multi-producer (enricher, human, `reverse`), so a raw-bytes hash would be
unstable across producers writing the same facts. It is also why none of them appears in
`manifest.inputs`, which *is* raw-bytes hashed.

**The verification side** (`verification.py`, 0.6) — `module_binding` over the attested `FileEntry`
list, `verification_signature` over the records, and `pow_digest(module_hash, signature, nonce)`. These
bind an attestation to the bytes it was made about; `@binding-normalizes-newlines` is the rule that the
binding hashes newline-normalized bytes and their normalized `size` while `manifest.inputs[]` stays raw,
and the two must not be conflated.

Beside them `verify_signature` is not a hash at all — it is the Ed25519 *verify*, and its hardcoded
failure message is a known wrinkle where `attestation_failure` reuses it for a closure signature.

## Identity & integrity

Two structural hashes — `artifact_digest` and `content_signature` — plus **one per injected table**,
each a different job; see [COMPILER.md](COMPILER.md) and the CONSTITUTION for how they compose. The
rule is what is stated, not the total: the family is exactly as long as the list of derived sidecars,
so a release that adds one adds a row below and nothing anywhere else needs re-counting. (It read
"nine" while there were seven sidecars, went stale twice — at 0.6, which added two, and at 0.7's
RM130, which added two more — and the count is gone rather than corrected a third time.)

| Hash (`integrity.py`) | Over | Order | Reference-dependent | Purpose |
|---|---|---|---|---|
| `artifact_digest(files)` | compiled parquet file set (Merkle root of `{name,sha256,size}`) | row order preserved in each file | yes (GRCh38 coords) | the version's immutable **byte** identity — *these bytes, from this compiler* (P4). Not its content identity; that is the row below, and conflating the two is what sends a reader hunting a content change that did not happen |
| `content_signature(tables, genome_build, *, species=None)` | raw authored rows, `model_dump(mode="json", exclude_none=True)` minus any column marked `OUTSIDE_CONTENT_IDENTITY` (the overlay's `reason`/`decided_by`/`decided_at`, RM180), with any column marked `CASE_INSENSITIVE_ALLELE` upper-cased (RM215), drugs in lower case (RM543) and DOIs and ontology CURIEs in key form (RM545), plus `genome_build` when non-default and `species` when stated and different from `9606` | order-independent (sorted) | no (pre-resolution) | content-dedup key surviving recompile/metadata-strip. **Reference-independent, not build-independent** (RM36): identical rows on two assemblies are two different loci, so the declared build is content. Omitting the default build and the human taxon preserves earlier signatures. **Allele case is canonicalized, not preserved** (RM215): `ALLELE_PATTERN` is case-insensitive and the cell is stored verbatim, so `A/G`/`a/G`/`A/g`/`a/g` used to be four content identities for one heterozygote. The fold reaches the four columns whose validator *is* that grammar — walk `base.case_insensitive_allele_fields`, never a list — and deliberately not `ref`/`alts`, which are not grammar-checked at all. Upper-case preserved every published signature at RM215. **DOIs and ontology CURIEs** (RM545, 0.13) use the bare lower-case DOI token and sorted, comma-joined `PREFIX:accession` tokens. The prefix is upper-cased and its separator is always `:`. This [corrected derivation](history/INTEGRATION_0_13.md#corrected-derivations) changes signatures where the authored spelling differs. Only the hash input changes. Gene symbols keep their case. |
| `resolution_signature(rows)` | resolution **facts** only (`RESOLUTION_FACT_FIELDS`) | order-independent | n/a | pins the resolved facts; producer-independent |
| `frequency_signature(rows)` | frequency **facts** (`FREQUENCY_FACT_FIELDS`) | order-independent | n/a | pins the allele-frequency table |
| `gene_metrics_signature(rows)` | gene-constraint **facts** (`GENE_METRICS_FACT_FIELDS`) | order-independent | n/a | pins the gene-constraint table |
| `literature_signature(rows)` | citation **facts** (`LITERATURE_FACT_FIELDS`) | order-independent | n/a | pins which articles the module cites — over the rows that reach the artifact, so a `literature.csv` row for a citation the module no longer makes is outside it (RM79) |
| `gene_validity_signature(rows)` | gene–disease **facts** (`GENE_VALIDITY_FACT_FIELDS`) | order-independent | n/a | pins which curated assertions the module carries, at which strength |
| `clinical_assertion_signature(rows)` | archive-record **facts** (`CLINICAL_ASSERTION_FACT_FIELDS`) | order-independent | n/a | pins the clinical calls **and the review behind them** |
| `gwas_summary_stat_signature(rows)` | harmonised tests (`GWAS_SUMMARY_STAT_FACT_FIELDS`) | order-independent | n/a | includes the ordered allele pair, reported rsID and harmonisation code. Excludes the licence link. |
| `gwas_effect_signature(rows)` | published-association **facts** (`GWAS_FACT_FIELDS`) | order-independent | n/a | pins the effect sizes **and the unit each is in** — `effect_unit` is inside, `trait` (a churning label) is not |
| `clin_sig_concordance_signature(rows)` | contested-subject **facts** (`CLIN_SIG_CONCORDANCE_FACT_FIELDS`) | order-independent | n/a | pins which subjects are contested and how — `opposed` is inside, because a record whose disagreements cross the pathogenic/benign line asserts something the two verdict columns do not say |
| `clin_sig_authority_call_signature(rows)` | per-authority **facts** (`CLIN_SIG_AUTHORITY_CALL_FACT_FIELDS`) | order-independent | n/a | pins what each authority said, in its own units — `confidence` and `confidence_unit` are inside together, because a magnitude and its instrument are one fact in two cells |
| `source_signature(rows)` | licensing **facts** (`SOURCE_FACT_FIELDS`) | order-independent | n/a | pins what the module was built from, and on what terms |

Every row but the first two shares one body, `fact_signature(rows, fact_fields)` — every injected table under one
hashing discipline, so the rule cannot drift between them as more sidecars land. What differs is only
each table's fact set, and the exclusions are where the thinking is: provenance is always out, and so is
any column describing the *outside world's* current state rather than the module's content
(`is_open_access`, `rsid_current`/`rsid_status`). A signature that moved because dbSNP merged an rsID or
an embargo lifted would no longer be reproducible from the module alone.

Reproducibility identity is **`(content_signature, resolution_signature, compiler_version,
compilation.toolchain) ⟹ artifact.digest`** — a holder of the two small CSVs reproduces the artifact
byte-for-byte, offline, under the same compiler and toolchain. The CSVs mean the whole files, not only the
columns the signatures hash: a carried locus also holds provenance outside `resolution_signature`
(`authority`, the witness, `rsid_status`, `fetched_at`, ...), so two tables with equal signatures can still
compile to different bytes.

**The toolchain is the fourth term since 0.8 (RM342).** From polars 2 the parquet footer names the
polars release that wrote it, so one `compiler_version` beside two polars releases mints two digests
for equal content. `compilation.toolchain` records the libraries that wrote the bytes as one map,
`{"polars": …, "python": …}` (a library added later is a new key), outside `artifact.digest` like
`compiler_version`. `None` on a manifest compiled before 0.8 means *not recorded*, never an empty
toolchain. `manifest.toolchains_differ(before, after)` is the one comparison every reader shares: `True`
when a library both manifests name stands at two releases, `False` when both name the same libraries at
the same releases, and `None` otherwise (either side unrecorded, or a library only one side names).
Where a fresh compile meets a recorded digest — the publish collision check and the release sweep — a
digest difference with `toolchains_differ(...) is True` carries the reason `TOOLCHAIN_DIFFERS`
(`"toolchain_differs"`) instead of the plain mismatch; `verify_manifest` re-hashes files and never
names it.

**A moved `artifact.digest` beside an unmoved `content_signature` is the intended reading of a
provenance-only change, not a puzzle** (CONSUMER_SUGGESTIONS_HISTORY § S7, where a registry spent an
afternoon looking for the content change that had not happened). `fetched_at` is the usual one: it is
outside every fact set, so no signature sees it, but it is a column in `sources.parquet`, so the Merkle
root over the shipped files does — correctly, because those bytes differ. **Key a dedup or
find-by-hash surface on `content_signature`, and a "these exact bytes" claim on `artifact.digest`.**
`just-dna-compiler signature <spec>` computes the former without compiling, which is also what makes it
the usable change-signal in CI. Blanking a column before hashing would not be a tidier digest, it would
be an unverifiable one — `verify_manifest` re-hashes each `artifact.files[]` entry straight from disk
before recomputing the root, so a digest over anything but the bytes on disk cannot be checked by the
consumer it is for.

- **Signing (`signing.py` / `integrity.verify_signature`).** Ed25519 over the `artifact.digest` *string*.
  Private keys are PKCS#8 PEM (`generate_private_key_pem`, `sign_digest`); the public key travels as raw
  base64 in `manifest.signature`. `verify_manifest(public_key=...)` enforces a pinned key.
- **`verify_manifest(...)`** — the verify-then-install path (SPEC §5): re-hash `artifact.files[]`,
  recompute `artifact_digest`, check trust (`compiled_by == "marketplace-server"`), optionally re-hash
  `inputs`/`logs`/`provenance`/`logo`/`readme`/`derived`, and verify the signature. It does **not**
  re-check `content_signature`/`resolution_signature` (sibling identities, out of the digest).
- **`identity.py`** — `NAME_PATTERN` `^[a-z][a-z0-9_]*$`, `NAMESPACE_PATTERN` `^[a-z0-9]+(-[a-z0-9]+)*$`,
  the ordered `Version` dataclass, `canonical_id(namespace, name, version)` → `namespace/name@version`,
  and the legacy `vN → N.0.0` coercion.

### Module species (0.14, RM652)

`ModuleSpecConfig` and `ModuleManifest` accept two optional fields beside `genome_build`.
`species` is a positive integer NCBI taxon id, such as `9606` for human. `species_name` requires
a stated id. Write a capitalized genus and lower-case epithet, optionally followed by a
lower-case subspecies, with single spaces (`Homo sapiens`, `Canis lupus familiaris`).
Both models refuse a label that `spelling.SPECIES_NAMES` assigns to a different id (RM679).
The table maps each assembly taxon to a set of exact scientific names: NCBI Taxonomy's
scientific name and those of its synonyms that fit the label's form (read 2026-12-24). For dog,
`Canis lupus familiaris`, `Canis familiaris` and four older synonyms name 9615. A well-formed
name outside the table passes. Neither model infers an id from a label.

With a label present, both models report `species_name requires species` if the id is omitted
or null. If the id fails validation, both report the error on `species` and skip the label
check (0.15, RM697).

A stated id other than `9606` contributes to
`content_signature` even when the assembly implies the same id. The literal human id and
an absent id hash alike, independently of the assembly table. The label never contributes.
Neither field changes `artifact.digest`, which covers the parquet files.

`manifest.write_manifest` omits each unstated key from the JSON. Only a module stating a
species needs a newer reader to retain it. A 0.13 spec reader refuses the new fields and
its manifest reader silently drops them. Reverse writes back only what the author stated.

An unstated species draws `missing_species` in either mode. Only a known assembly supplies
a suggested taxon id. Omitting the build draws `missing_genome_build` and defaults to
`GRCh38` for a human or unstated species. For a stated non-human species the compiler
refuses that default and asks for the assembly.

The two causes in the enricher's `pass_species.SPECIES_MISMATCH_CAUSES` (0.15, RM728)
appear only on `SpeciesMismatch.cause`. Neither enters the spec or manifest.

`spelling.ASSEMBLIES` maps each exact build spelling to an `Assembly`. Its `taxon` is an
integer, its `contigs` are the accepted names, and its `accession` identifies the NCBI
Datasets v2 assembled-molecule report for each animal assembly (2026-12-24). The human
sets follow the existing format contract and have no report accession here.
For build comparisons use `ASSEMBLIES[build].same_as or build` on known builds.
`Assembly.same_as` names the equivalent spelling `T2T-CHM13` for `T2T-CHM13v2.0`
and is otherwise `None`. The manifest, reverse and `content_signature` keep the authored
spelling. Changing it changes the signature.

| Genome build | Taxon | Contigs |
| --- | --- | --- |
| `GRCh38`, `GRCh37`, `T2T-CHM13`, `T2T-CHM13v2.0` | 9606 | 1–22, X, Y, MT |
| `ROS_Cfam_1.0` | 9615 | 1–38, X, Y, MT |
| `UU_Cfam_GSD_1.0`, `CanFam3.1` | 9615 | 1–38, X, MT |
| `F.catus_Fca126_mat1.0`, `Felis_catus_9.0` | 9685 | A1–A3, B1–B4, C1–C2, D1–D4, E1–E3, F1–F2, X, MT |
| `ARS-UCD2.0` | 9913 | 1–29, X, Y, MT |
| `ARS-UCD1.2`, `UMD3.1` | 9913 | 1–29, X, MT |
| `EquCab3.0`, `EquCab2.0` | 9796 | 1–31, X, MT |
| `GRCm39`, `GRCm38` | 10090 | 1–19, X, Y, MT |

MT is always accepted, even when a report omits it. `spelling.VALID_CHROMOSOMES` remains
the human set. `spelling.ASSEMBLY_CONTIGS` is the union for `VariantRow.chrom` before the
build is known. It stores `chr30` as `30` and both `chrA1` and `a1` as `A1`. A module
must use its assembly's set in `variants.csv`, with the human set for an unknown build.
Every table and coordinate key uses `spelling.fold_chrom` for those spellings. Other tables
still accept an unrecognized name as written. `VariantRow.validate_chrom(v, genome_build=…)`
returns the folded member or raises `ValueError`. Pass `None` for the build to check the union
before the module is known, or a build string to check the module's set.

`spelling.module_taxon(species, genome_build)` (0.16, RM742) returns the stated integer NCBI taxon,
otherwise the taxon of an exact `ASSEMBLIES` key, otherwise `None`. Pass `None` for the species to
check the assembly independently. This lookup never writes an inferred id into the module.

`spelling.SOURCE_TAXA` (0.16, RM741) maps a licence source to the set of NCBI taxa its derived
facts cover. `None` leaves coverage open, as for the bibliographic registries.
`spelling.source_taxa(source, *, placement_build=None)` also recognises the licence keys
`pgs_catalog:PGS…` and `gwas_catalog:GCST…`. An unknown key returns `None`. Ensembl LD is
human-only. For an Ensembl placement pass the row's assembly in `placement_build`, since the
animal service also records Ensembl as its authority. An unknown placement build then withholds.
Since 0.17 (RM798), `dbsnp` covers human placements (taxon 9606). A cache link with no stated
authority still gives no basis for a species warning.

`manifest.module_species(manifest)` returns a `SpeciesResult` without changing the manifest.
It calls `manifest.species_from_fields(*, species, genome_build, compiler_version)`.
A registry card can call this function directly with the stated id or `None`, the stored
build and the compiler stamp or `None`. Both entry points use the same precedence.
`SpeciesResult.source` is bound to the four closed members of `VALID_SPECIES_SOURCES`
(`species_source`). Read the first applicable row.

| Evidence | `SpeciesResult.source` | `SpeciesResult.species` |
| --- | --- | --- |
| The author stated an id | `stated` | The author's id |
| `compilation.compiler_version` absent, blank or earlier than 0.14.0 | `pre_0_14_default` | 9606, whatever the build |
| The assembly is known | `genome_build` | The id from the table |
| Neither supplies an id | `unknown` | `None` |

`manifest.compiler_release(stamp, *, allow_prerelease)` reads a bare or package-prefixed
compiler stamp and returns a `Version`. Only `species_from_fields` passes `allow_prerelease=True`.
It counts `0.14.0rc1` and `0.14.0.dev2` as 0.14.0 when choosing the species rule.
If the parser raises `ValueError` for a nonblank stamp, the species reader skips the
legacy default. It uses the assembly's taxon or returns `None` with source `unknown`.
This covers the compiler's fallback `just-dna-compiler unknown` when package metadata
is missing, as well as versions such as `0.14.0.post1` and `0.14.0+g1234`.

`release_records.release_version` passes `False` because a pre-release can lack corrections
that shipped in the final release. Both it and `needs_recompile` refuse a pre-release with
`ValueError`, quoting the whole stamp as they do for any unreadable nonblank stamp.

## The output half — manifest models

`manifest.py` holds the `manifest.json` contract. `ModuleManifest` is the root: `manifest_version` /
`schema_version` (both `"1.0"`), `identity`, `display`, `genome_build`, `species?`, `species_name?`, curator/method/license/owner,
`authors` + `authorship` (`Contribution`: `who`/`role`/`kind`), timestamps, `stats`, `compilation`,
`inputs`, `content_signature?`, `artifact`, `logs`, `derived`, `provenance?`, `verification?`,
`panel?`, `logo?`, `readme?`, `signature?`, and
one block per derived-fact sidecar the module carries — `frequency?`, `gene_metrics?`,
`gene_validity?`, `clinical_assertions?`, `literature?`, `sources?`. Each carries `signature` /
`sources` / `row_count` plus whatever its own table makes answerable: `datasets` on the four that
have releases to name (gnomAD, ClinGen/GenCC and ClinVar all ship them; PubMed and the licence table
do not), `populations`/`variant_count` on `frequency`, `genes` on `gene_metrics`,
`genes`/`diseases`/`classifications`/`submitters` on `gene_validity`, the star range plus
`unrated_count`/`not_found_count` on `clinical_assertions`, the quote and open-access counters on
`literature`, and the licence roll-up on `sources` (`licenses`, `attributions`, the per-layer facets
and the derived `commercial_use` / `redistribution`). All six are out of `artifact.digest`.
`compilation.toolchain` (0.8, RM342) records the Python and polars that wrote the bytes; see
§ identity & integrity for how a comparison reads it.

`compilation.carried` contains the warning sentences that no edit to the spec directory clears.
In 0.10, `rsid_genotype_reads_as_two_events` counts in `compilation.warnings_summary` and its
sentences are actionable. The author can identify the event by coordinate.

**`stats` describes the module, not `variants.csv`.** `Stats` is the card/detail block a catalog
facets on — `variant_count`, `study_count`, `gene_count`/`genes`, `categories` and the three ClinVar
counters. The gene facets are a **union over every authored table kind carrying a `gene` column**, and
the registry above lists eight besides `variants.csv`, seven of which make `gene` required. Until
RM121 they were derived from `variants.csv` alone, so a module whose lead table was `diplotypes.csv`
or `allele_function.csv` published `genes: []` however many of its rows named a gene, and a gene
search fed from that field could not reach it. A **derived** sidecar's genes are deliberately not in
the union: a gene reaches `gene_metrics.csv` because a pass looked it up, not because the author said
the module is about it — `gene_metrics.genes` is where that set lives, one block down. `stats` is
outside both identities (`manifest.json` is not a hashed artifact file, and `content_signature` is over
authored rows), so correcting it moved no published digest.

`verification?` (RM45) is the seventh block and the one that is **not** a sidecar summary: it carries
no `row_count` and no `sources` union, because its records are few and are embedded whole rather than
left in the table. It has its own section above, including the reason nothing in it is trusted.

### `provenance.json` and the outrank record (S52)

`ProvenanceDoc` is the file authored beside the spec — `generator` / `model` / `agent_version` plus a
`ProvenanceItem` per variant — and the compiler copies it, hashes it and records the lean `Provenance`
summary in the manifest. **It reads `len(doc.items)` and nothing else**: `rationale`,
`reviewer_verdict`, `confidence`, `human_reviewed` and `outranks` reach no check and no manifest field.
That is honest rather than accidental — the document is carried and attested, and read by humans.

`outranks` is `{column: why}` on the item, and it is the answer to a question a consumer asked (S52):
where a module deliberately disagrees with a source — a retraction, a refuting meta-analysis, a
reclassification an archive has not absorbed — the mismatch is not a defect, and something has to be
able to say *who decided that, and why*. **Per column, because a row may outrank an archive on
`clin_sig` while its `direction` is ordinary and unjustified**, and a single `rationale` string cannot
tell those apart.

Three properties, and the last two are the ones a design is likely to get wrong:

- **The presence of a key is the machine-readable bit, never the prose.** A parser over freeform text
  whose whole justification is that the judgement is not formalizable would defeat the point.
- **An item stays per *variant*.** Putting the column on `ProvenanceItem` instead — making items
  per-(variant, field) — was refused because `Provenance.item_count` is a published number meaning
  *variants carrying a record*, and redefining what it counts is an S14-shaped break: the addition
  would be legal and the redefinition is not.
- **Neither identity moves.** `content_signature` and `artifact.digest` are equal across a pair of
  modules differing only by an outrank record, so recording the disagreement costs nothing. Pinned.

**Settled in 0.7: no check reads `outranks`, and the overlay is the record a check reads.** RM124's
`overrides.csv` became the machine-readable response to a finding, and RM136 wired the enricher to
read it per field. `outranks` stays carried and attested and folds into the overlay at 1.0 (RM135,
§ The `outranks` succession). The paragraph below is the question as S52 left it, kept for the
argument that decided it. The proposal it came from asks that a
filled record downgrade a source-mismatch warning from WARNING to INFO — never to silence, never to a
pass, since the record is an author's assertion and not evidence. That is a live question and this
field does not answer it; what the field settles is that the record has somewhere to live. The
argument that decides it is the reporter's two-pathway one: a hallucinated value and a correctly
outranked one both start as a mismatch, so the warning must not be pre-emptible — a record is a
*response* to a warning, never a filter filed ahead of one.

`ClinicalAssertions` publishes `min_review_stars` / `max_review_stars` as **two counts and not an
average**, for the reason `vrs_alleles` sits beside `vrs_alleles_identified`: an average is a number
describing no record, while the pair tells a catalog that a module is mixing a practice guideline with
a single submitter. Both are `None` — never `0` — when no record states a review status at all, and
`unrated_count` publishes the size of that gap, because a range over an unstated fraction is not
something anything can filter on.

The 0.5 additions on **`Compilation`** are two groups, and they answer different questions.
Resolution *policy and outcome*: `resolution_mode?` (`strict`/`best_effort`), `fully_resolved`
(outcome — orthogonal axis, P5), `resolution_subjects` (0.6), `expanded_keys?`/`expanded_rows?` (0.6),
`resolution_signature?`, `resolution_sources`. Allele-identity *coverage*: `vrs_alleles` and `vrs_alleles_identified`, the
counts `_vrs_coverage_warnings` reports, so a consumer can read how completely the identity scheme
names this module's alleles instead of inferring it from the absence of warnings. "Complete" is
`identified == alleles`, derived rather than stored twice. Beside them, `vrs_version?` (0.8, RM304): the
VRS minor those ids are pinned to, the rule the compiler verified against, `None` when no allele carries
an id; a row stating another version in `resolution.csv`'s `vrs_spec` is `vrs_version_differs`.

**Diplotype coverage (RM594, 0.14).** `Compilation.diplotype_pairs` maps each normalized
`gene_key`, in sorted order, to a `DiplotypeCounts` record. `total` counts distinct unordered
pairs across all drugs, traits and contexts. `placeable` counts the subset placeable from
the artifact alone. Both haplotypes must be defined and each must list every site of that
gene where a compiled row lacks `ref`. At every omitted site the haplotype carries the
reference. A caller reading REF from a VCF can place more. Without `diplotypes.csv` the
compiler omits the field. Older manifests also read back as `None`.

**Confusable diplotype pairs (RM266, 0.14).** `Compilation.diplotype_ambiguities` maps each
normalized `gene_key`, in sorted order, to a `DiplotypeAmbiguities` record: `groups`, a list of
`DiplotypeAmbiguityGroup`, and `open_complete?`. A group has a `kind`, bound to the closed
`VALID_DIPLOTYPE_AMBIGUITY_KINDS` (field binding `diplotype_ambiguity_kind`), and `pairs`, at
least two haplotype pairs, each a two-element list. `phase` means the same unphased genotype from
different definitions, so phase settles it. `identical` means the module defines the pairs the
same way, so nothing settles it. `open` means the first pair names a haplotype with an open
position (RM669) and each later pair fits it at every site, so phase may not settle it. The later
pairs of an `open` group are not said to fit one another. Only pairs whose rows disagree are
listed. `open_complete` is true when the `open` groups are whole, false when they would exceed the
5,000-pair limit and none is listed, and absent when no haplotype the gene's diplotypes name has an
open position. An `open` group is refused unless `open_complete` is true. The field is empty when
nothing was found, absent without `diplotypes.csv`, and `None` on older manifests. It is derived,
so `reverse` writes none of it. COMPILER.md says how it is computed.

`Compilation.resolution_misses` (0.12) maps canonical unplaced rsIDs to the dbSNP history
release that supplied no placement on the module's build. A null value records a snapshot miss
without a history read. The compiler writes an empty map when it has no such answer to replay.
An older manifest can omit the field.

**Read `fully_resolved` with `resolution_subjects` or you will trust the wrong modules (RM44, 0.6).**
The flag is `all(...)` over the module's variant rows, so on a module with no `variants.csv` it is
`all()` over an empty list — **vacuously `true`**, and the rule
`resolution_mode == "strict" or fully_resolved` then grants a verdict to a module that resolves
nothing. A registry followed exactly that rule and had to migrate a stored projection. The safe rule
is **`resolution_subjects > 0 and (resolution_mode == "strict" or fully_resolved)`**; a `0` there
means nothing was attempted, which is not the same as nothing achieved. The count is taken after the
one-to-many rsID expansion, because that is the list the flag iterates. `Stats.weights_rows` happens
to equal it today — do not key on that: `Stats` is card/detail display facets and promises no such
relationship.

**And the reader of that rule is a CATALOG, not the annotating consumer (S34, 0.6).** Worth stating
because the paragraph above and the model's own comment both said *a consumer*, and one went looking
for a read path it had deliberately not built. Asked directly, the reference consumer reads a
registry-projected verdict where it wants one at all; for the question its engine actually puts —
*can this table join to a VCF by position* — it reads **the artifact's own null coordinates**, which
is authoritative for the bytes in hand, needs no trust rule, and is answerable on a module whose
manifest was never fetched (on a path-discovery install, all of them). By the same argument it does
not expect to need `positional_rows_placed == positional_rows`: that is the manifest-side twin of a
test it already runs against the data. Neither field is thereby wrong to publish — a server
projecting a badge over many modules cannot open every artifact, and that is who they are for.

**How much of that denominator is expansion — `expanded_keys` / `expanded_rows` (S33, 0.6).**
`resolution_subjects` is counted after the one-to-many expansion, so on a ClinVar-derived panel it
exceeds the authored row count and nothing said by how much or why. These two say it: how many
authored identities resolved onto several loci, and how many `weights.parquet` rows they became. Two
numbers because neither implies the other — one key over three loci and three keys over two are
different situations — and **`expanded_rows - expanded_keys` is not the count of unmatchable rows**,
which needs the per-key authored genotype count this block does not carry. `None` on both where
resolution did not run (no `variants.csv`, no injected table, or a non-GRCh38 module), which is not
`0`: a catalog must be able to tell "no expansion" from "no measurement". What they are *for* is the
read-side contract above — an artifact with `expanded_keys > 0` contains rows that assert nothing, and
one with `expanded_keys == 0` does not.

**And the 0.4 families have their own denominator since 0.6 — `positional_rows` /
`positional_rows_placed` (S31).** `fully_resolved` is about `variants.csv` only, so it says nothing
whatever about a module whose rows all live in `pharm_variants.csv`; those tables gained coordinates in
RM43, and these two counts are what publish how far the fill got. Same parts-not-a-ratio shape:
"this table joins to a VCF by position" is `positional_rows_placed == positional_rows`. Both are
**`int | None`** rather than defaulting to `0`, because `0` is a real answer — the module carries no
positional table — and a legacy manifest defaulting to it would report "no positional rows" for a
1,482-row artifact compiled before the fill existed, which is the vacuous-`fully_resolved` failure
above re-made inside the field written to close it. `None` is *this compiler did not count*, the
reading `resolution_mode`'s own "None = legacy/skipped" already uses, and it is how a consumer tells
a pre-0.6 artifact from a module with nothing to place.

**`derived` is a BYTE hash of the sidecar CSVs, and it is not their identity.** The derived-fact
tables — `resolution.csv` plus `frequencies`/`gene_metrics`/`literature`/`sources` — are deliberately
excluded from `inputs[]`, because they are multi-producer (the enricher, a human override and
`reverse_module` all legitimately emit different bytes for the same content) and are therefore hashed by
**facts**: `compilation.resolution_signature` and each sidecar block's own `signature`. That left them
attested by no *byte* hash at all, so a registry serving only what the manifest attests could not hand
back the table that produced a parquet, and a consumer could not diff the two (S26). `derived[]` fills
that gap and nothing more. It is out of `artifact.digest` and `content_signature`, so re-running
enrichment against a fresher gnomAD mints no new content identity; entries are hashed **where the files
live, beside the spec**, and not copied into the module dir, since each is its own parquet's content in
another encoding. An absent entry is skipped by `verify_manifest(check_derived=True)` rather than
failing — `logs`' rule, not `inputs`' — because a consumer holding only the artifact has none of them.
**Two hashes over one file answering two questions: read the fact hash for identity and this one for
transport, never the reverse**, or a legitimate re-emission looks like tampering.

**`logo?` and `readme?` are the two *shipped assets*, and both are outside both identities.** Each is
a hashed `FileEntry` naming a file the compiler copies into the module dir from beside the spec —
`logo.{png,jpg,jpeg}`, and the first of `README_CANDIDATES` (`README.md`, then the other stems and
`md`/`rst`/`txt` in a fixed order, so two readmes on disk cannot resolve by luck). Neither is in
`artifact.files`, so neither moves `artifact.digest`; neither is authored data, so neither moves
`content_signature`. That is what makes correcting a caveat a **patch** rather than a new version, and
it is why the alternative of listing `README.md` in `artifact.files` was rejected: on an immutable
registry a fixed typo would cost a version number and the corrected module would then collide with its
own predecessor under a name-independent content-dedup check.

`just_dna_format.manifest.IMAGE_MAGIC` maps each lowercase extension in `LOGO_EXTENSIONS` (without
the dot) to its required leading bytes. The two JPEG spellings share a prefix. Since 0.16 a mismatch
draws `logo_magic_mismatch` (RM764). A read failure instead refuses the module with
`logo_unreadable` (RM768). A match says nothing about whether the rest of the file decodes.

The field exists because *attestation is what makes a file usable downstream* (S25). A registry that
declines to serve files whose hash nothing records — the right policy — cannot serve a readme the
manifest does not list, and neither can an installer, a mirror or a second registry; keeping the prose
in one catalog's own database makes that catalog the source of truth for something no manifest
consumer can reach. Inlining the text into `display` was rejected too: a readme is unbounded (a small
module's can outweigh its data) while `display` is inlined into every card a catalog serves.
`verify_manifest(check_readme=True)` re-hashes it, and `just-dna-compiler verify --check-readme` is
the CLI surface.

`Display` is the base of `spec.ModuleInfo`; `GenePanelSpec`, `PanelProvenance` and `Contribution` are authored via
`ModuleSpecConfig`. Everything else in `manifest.py` is manifest-only, never authored into a CSV.

**`GenePanelSpec` is deprecated in 0.6 and removed at 1.0 (RM4).** The compile-time materialization it
was the interface for is dropped rather than deferred — the compiler must not create rows no curator
wrote — and drafting (`just-dna-enricher draft-panel`) writes those rows as authored bytes instead. Its
last machine reader was the enricher's ClinVar `clin_sig` cross-check, which now reads the drafted-from
release out of the `dataset` column of the module's licence row, written by the drafting pass itself: a
provenance claim belongs with the tool that copied the data, not in a block an author has to keep in
step by hand. A module carrying `panel:` still validates and still compiles, with a deprecation warning,
and deleting the block moves neither `artifact.digest` nor `content_signature`.

**Panel provenance (0.10, RM265).** The optional top-level `panel_provenance:` block in
`module_spec.yaml` records the gene selection used to draft a panel. A module migrating from
`panel:` can copy `genes`, `significance` and `reference_sha256` directly. The licence row
carries the source and release label in `source` and `dataset`.

| Key | Meaning | Default |
|---|---|---|
| `genes` | Requested gene symbols, including genes that yielded no row | `[]` |
| `genes_unmatched` | Requested genes with no `variants.csv` row under the block’s `significance`. `under_panel_significance` compares the effective call (the cell, else the legacy flags) with the predicate. A row without an effective call decides nothing under a nonempty filter. An empty filter admits every row naming the gene. | `[]` |
| `significance` | The significance calls used to select rows | `[]` |
| `reference_sha256` | Digest of the exact reference resource used for drafting | `null` (unknown) |

The compiler copies the block into `manifest.panel_provenance`, and reverse restores it to the
spec. It sits outside both `content_signature` and `artifact.digest`. The 0.9 manifest reader
ignores this top-level field. A manifest carrying either new panel warning code needs a 0.10
reader because 0.9 validates the keys in `compilation.warnings_summary`.

## Generated authoring reference & aggregation

- **`reference.authoring_reference()` / `json_schemas()`** (RM8) — the field-lists, vocabularies,
  reserved names, and recommended palette generated *from the live models*, so an MCP server / authoring
  agent renders the current schema instead of a hand-maintained summary that drifts. Compiler-managed
  columns are excluded via the fields' own `COMPILER_MANAGED` marker (`base.authored_field_names`),
  never a name list — the list this replaced named `variant_key` and never learned about
  `authored_ident`.
  Since 0.13 its return is typed: `AuthoringReference` for the whole, `FieldDescription` for one
  entry of `models` (the vocabulary keys present only on a bound field). The keys are unchanged.

  **Reachable from the CLI since 0.5: `just-dna-compiler reference [--summary|--schemas]`.** This
  package ships no CLI of its own (Typer would breach the pydantic-plus-cryptography floor), so the
  consumer that most needs the reference had to import this module and write Python. Same reasoning
  put `verify`, `sign` and now `keygen` on the compiler's command list.

  Each field carries **`category`** (`required` / `defaulted` / `optional`) beside pydantic's two-way
  `required`. The middle one is the trap: `MeasureBinRow.measure_kind` and `unresolved` have defaults
  so `is_required()` is `False`, but `load_csv_rows` turns an empty cell into `None` and keeps the
  key, so the model receives `None` instead of its default and fails on type. `just_dna_compiler.draft`
  was fixed to the three-way split; this surface was not, until both were pointed at one definition in
  **`base.field_category`** — which lives here because the format tier is the only one both can import
  from. `required` stays beside it: it is insufficient on its own, not wrong, and removing a published
  key would break consumers.

  **The three-way field-ownership boundary is machine-readable here, which is what `extra="forbid"`
  made necessary** (CONSUMER_SUGGESTIONS § S2). A key is authored, compiler-stamped, or
  registry-stamped, and each lands in a different place in the same payload: `models` lists **only**
  the authored fields; a compiler-managed one is excluded from `models` and present in
  `json_schemas()` (the honest complete materialized shape); and **`registry_stamped_keys`** names the
  `module:` keys a publishing registry fills, mapped to why each is not authored
  (`normalize.IDENTITY_AUTHORITY_KEYS` / `IDENTITY_AUTHORITY_REASONS`). `module.version` is
  deliberately in the first group, not the third — it is a genuine advisory authored field, coerced to
  SemVer (RM17) rather than stripped. Beside `reserved_names`, **`misplaced_columns`** (0.8, RM327) maps
  each name real on a generated table, or only on a compiled parquet, to the reason an authored table
  refuses it (`vocab.MISPLACED_COLUMN_REASONS`): `source`, and `tradeoff` since it left the reserved set.

  **The registry-owned half is two families, not one, and 0.7 adds the second** (RM133).
  `IDENTITY_AUTHORITY_KEYS` (`namespace`, `owner`, `canonical_id`) says *which module this is*;
  `PRESENTATION_AUTHORITY_KEYS` (`short_description`) says *how it is shown*. They are separate
  `frozenset`s because those are different reasons for a key to be registry-owned and a consumer may
  stamp one without the other, and `strip_authority_keys` takes either or their union — one stripper,
  since removing a key from the `module:` block is the same act whichever family it came from. The
  reasons maps mirror the split (`PRESENTATION_AUTHORITY_REASONS`), so a caller can name what it
  dropped without first working out where the key came from. Injecting the union is the realistic
  registry call: `strip_authority_keys(block, IDENTITY_AUTHORITY_KEYS | PRESENTATION_AUTHORITY_KEYS)`.
  The compiler's `--strip-identity` flag still means identity and nothing else; the CLI route to the
  second family is `--authority-key short_description`.

  **Why the subtitle lives beside the module rather than inside it.** Rewriting `module.description`
  moves no `content_signature`, no `artifact.digest` and no fact signature, and yet drops the closure,
  because `manifest.inputs` covers the raw bytes of `module_spec.yaml` and `verification.json`'s
  `module_hash` binds them — so the shortest fixable prose in the system was the one that could not be
  fixed, while `README.md` sits outside `inputs` and is freely amendable. The binding is **not** where
  that gets repaired and that question is closed: an attestation answers *is this the same document a
  named person signed off*, and a partition drawn along `content_signature`'s line excludes name,
  version and namespace too, which would make a closure transferable across a rename. So the registry
  holds `short_description` in its own record, hands us a `module:` block carrying it, the stripper
  removes it before validation, and the stored bytes never move — `manifest.inputs` still matches,
  `verify_manifest` still passes, the closure still stands. A `short_description` field on
  `spec.ModuleInfo` is the natural-looking route and is deliberately **not** taken: every key in
  `module_spec.yaml` is on the un-amendable side of that binding, so it would reproduce the defect in
  a new place. An authored `short_description:` is still refused by `extra="forbid"` — the validator
  validates, it does not fix. That refusal is currently the **generic** one:
  `normalize.reject_authority_keys` names the identity family and does not yet reach this one, so an
  author who pastes a registry-served block gets a dead end where `namespace:` gets a fix. Tracked, not
  shipped — the compiler test pins the current shape so it cannot pass silently once that changes.

  **It is an override, not a replacement, and the two surfaces do not both claim the role.**
  `Display.description` is still the authored subtitle and still says so in its own field description;
  a module with no registry-held override shows it, unchanged, which is every module published to
  date. `short_description` is what a registry may hold *instead*, for the one case the authored field
  cannot serve — amending it after the fact. Note that `authoring_reference()`'s
  `registry_stamped_keys` still enumerates the identity family only, so a surface built from it will
  not mention `short_description` yet.

  **`SHORT_DESCRIPTION_MAX_CHARS = 120` ships as a constant and refuses nothing.** A field that exists
  to fit a fixed layout is *specified* by that layout, so the calibration belongs beside the key rather
  than in each consumer's head; it is drawn from the live catalog, where 71 characters reads
  comfortably in a card and 467 is the subtitle that prompted the item. Enforcement is the storing
  authority's, not ours: no model here carries it as a `max_length`, `Display.description` stays
  unbounded on purpose (a ceiling would refuse a merely verbose spec after its prose was written, and
  retroactively invalidate published modules that met every requirement that existed), and absent the
  key everything behaves exactly as it did before.

  **What that coercion does with a version holding no digits at all: it returns `0.0.0` (S42).**
  `normalize_version` strips every non-digit and pads to three parts, so `abc`, `draft` and
  `unreleased` all become `0.0.0` — and that value reaches `manifest.identity.version` on a real
  compile. It is the documented behaviour rather than a slip, but `0.0.0` is a legal SemVer and reads
  as a deliberate pre-release, so an unparseable string arrives downstream as a confident claim.
  **`compile` and `validate` both warn**, naming the authored string and the coerced result
  (`module.version 'abc' was read as SemVer '0.0.0'`), and `ModuleInfo.version_coerced_from` holds the
  original for a caller that wants to report it.

  **Since 0.7 the artifact carries it too — `manifest.identity.version_coerced_from`, beside
  `identity.version` (RM103).** A warning lives in a build log somebody had to have kept; the manifest
  is what a consumer holds, and until this shipped an invented `0.0.0` was indistinguishable there
  from an author who wrote one. Absent means the authored value was already canonical SemVer, never
  that nothing was authored. **`reverse_module` re-emits the pre-coercion string** rather than
  `identity.version`, so the field is a fixed point across a round trip — re-emitting the coerced one
  leaves the next compile nothing to coerce, and the field would come back absent on lap 2, which is a
  module disagreeing with itself on a published field. That also repairs a quieter loss: reverse used
  to drop `module.version` entirely unless a caller supplied one.

  **A sentinel was rejected and stays rejected**: every three-number string is somebody's real
  version, so nothing can be coerced *to* that could not be mistaken for one — publishing what was
  read is the only honest repair. Whether the digitless case should additionally **refuse** is a
  separate question and sits on [ROADMAP § The 1.0 cleanup](ROADMAP.md#the-10-cleanup-candidate-tracker):
  it is a tightening, and the two readings of the charter genuinely disagree about whether that is a
  minor. Every
  digit-bearing case (`v2` → `2.0.0`, `3` → `3.0.0`, `v1.2.3-beta` → `1.2.3`) is working as intended
  and is not in question; a **float** is refused outright, because YAML reads `1.10` as `1.1` and the
  authored text is gone before any validator sees it.

  There is deliberately **no enumeration of "what 0.4 newly rejects"**, because the newly-rejected set
  is the *complement* of a finite set rather than a finite set: pre-0.4 dropped every unknown key
  silently, so "what moved from warn to reject" is every name a model does not declare. What is
  enumerable is the other side — **every authored surface closes its namespace**: the `module_spec.yaml`
  blocks (`ModuleSpecConfig` top level, `ModuleInfo`, `Defaults`, `GenePanelSpec` for `panel:`, `PanelProvenance` for `panel_provenance:`,
  `Contribution` for an `authorship:` entry) and every row model, whether it inherits `extra="forbid"`
  from `AuthoredModel` or sets it directly as the generated sidecars do (`ResolutionRow`, `SourceRow`,
  `FrequencyRow`, `GeneMetricsRow`, `LiteratureRow`). The legal key list for each is what this payload
  generates, so it cannot drift from the models the way a prose migration table would.
- **`signing.generate_private_key_pem()` / `public_key_b64_from_pem()`** — key bootstrap, surfaced as
  `just-dna-compiler keygen`. Unencrypted PKCS#8, which is what `sign_digest` reads; this bootstraps a
  key rather than managing one.
- **`aggregate.aggregate_logs` / `aggregate_provenance`** — the deduplicated union of logs/provenance
  across a set of version manifests ("v3 provenance = v1+v2+v3"), first-occurrence order.

## The reference-snapshot contract (0.8, RM303) — `release.json`

`just_dna_format.snapshot` defines the second on-disk format this package owns, beside the module: a
**reference snapshot**, the directory the enricher's builders cut and its passes read. A snapshot is
`data/*.parquet` (or one named payload file at the root: `acmg_sf.csv`, `STRchive-loci.json`),
optional parquet sidecar directories beside `data/` (`SNAPSHOT_SIDECAR_DIRNAMES`, today `citations/`),
and the root files `SNAPSHOT_ROOT_FILENAMES` in publish order: `LICENSE.txt`, `avi_knots.parquet`,
and `release.json` **last**, so the description never arrives before the bytes it describes.

The names were constants in the enricher until 0.8, so any other repository that wanted the layout had
to import the network tier. They live here now, pydantic + stdlib, reading no environment; where a
snapshot sits on a given machine (the cache base, the per-lane variables, the pull record) stays in the
enricher's `locations`, which imports these names rather than restating them.

**`SnapshotRelease`** is the model of `release.json`. A key some reader reads is a typed optional
field; every other key rides in `extra="allow"` and survives a rewrite unchanged.

| Field | Type | Read by |
|---|---|---|
| `dataset` | `str` | the release label: `cache status`, every pass that stamps `SourceRow.dataset` |
| `source_url`, `source_sha256` | `str`, or `dict[str, str \| None]` per input (MANE) | ACMG, STRchive, the ClinVar label's digest fallback, `mitomap_miss`'s parent pin |
| `built_at`, `builder_version` | `str` | ACMG's verification record (`built_at`); every builder writes both |
| `license`, `license_sha256` | `str` | ClinPGx's licence-hash stamp (`license_sha256`) |
| `row_count`, `row_counts` | `int`, `dict[str, int]` | `mitomap_miss`'s parent pin |
| `record_count` | `int` | `mitomap_miss`'s parent pin |
| `genome_build` | `str` | PharmVar |
| `parents` | `dict[str, dict]` | `mitomap_miss` (staleness, its own label) |
| `clinvar_file_date` | `str` | the ClinVar label, `clinical_assertions.csv`'s `dataset`, the parent pin |
| `status_basis` | `str` | CIViC drafting and refutation |
| `sf_version` | `str` | ACMG |
| `parts_read`, `parts_total` | `dict[str, int]` | the Open Targets pass (partial snapshot, `strict` refuses; RM369) |
| `source_release`, `vrs_version` | `str` | ClinVar-GKM's currency check and its VRS comparability (RM369) |

**A key a reader acts on is a typed field (RM369).** Open Targets' part counts and ClinVar-GKM's two
keys were read out of `extra` (`getattr`, a `model_dump()` and `.get`), where a misspelt key reads as
absent and a value of the wrong kind reaches the reader unchecked: a `parts_total` of `"seven"` raised a
`TypeError` in the pass. Typed, an old value is read through the field's validator (`"3"` reads as `3`,
pydantic's lax mode, the rule every typed key already had) and one of the wrong kind costs that key and
never the record. An AST walk over all three tiers' sources refuses `getattr`, `.get`, subscripts and
`model_extra` on a release, an attribute that is not a typed field, and a computed key into its dump
(`enricher/tests/test_release_json_through_the_model.py`).

**Unstated is `None`, never a default.** `write_release` dumps with `exclude_unset`: a key the builder
never set is not written, and a key it set to `None` is written as `null`, because a recorded `null`
is a stated unknown (pubmind's `source_url` on a local build). Values are verbatim: `source_sha256` is
`sha256:`-prefixed by some builders and bare in others, and the model normalizes spellings, not values.

**Old spellings are read on input and never written.** Snapshots already published keep their keys,
and a republish writes the canonical one rather than anyone editing a published file:

| Old key | Read as |
|---|---|
| `licence` (CIViC) | `license` |
| `rows` holding an int (AlphaGenome AVI) | `row_count` |
| `rows` holding a per-file map (MANE, MITOMAP) | `row_counts` (CPIC's spelling) |
| no `dataset`, `clinvar_file_date` present (ClinVar before 0.8) | `dataset` = `clinvar_release_label(clinvar_file_date, source_sha256)` |

The canonical key wins when a file states both. The ClinVar row is the one lane-shaped rule: ClinVar's
builder wrote its release as `clinvar_file_date` and no `dataset`, so `cache status` printed a blank
label for it, and the repair was a per-lane reader in the enricher. The builder now writes `dataset`
through the same `clinvar_release_label` the model uses to read an older snapshot, so the label is one
formula on both sides and the per-lane reader is gone. `builder` (ACMG's, a module path) is not a
version and is not an alias of `builder_version`; it rides in extra.

**`snapshot.is_whole_build(record) -> bool | None`** checks the dataset part counts. It returns
`True` when every named dataset has matching counts, `False` when any dataset is short, and
`None` when the record has insufficient counts to decide. Malformed counts or reads above the
stated total raise `ValueError`. Pass the decoded JSON object for the same strict check the
publisher makes. A `SnapshotRelease` answers for its already-parsed counts. Callers that need to
name the short datasets can pass an empty dictionary as `short_reads=` to collect their
`(read, total)` pairs.

`snapshot.release_from_object` reads a decoded record and treats a reported read problem as an unstated release.
`read_release` and `parse_release` also accept `short_reads={}`. Passing this dictionary checks the
decoded counts with `is_whole_build` before model coercion, collects each short dataset, and raises
the predicate's `ValueError` for a malformed count or an overcount. Omitting it keeps the lenient read.

**`read_release(dir) -> SnapshotRelease | None`** answers `None` for an absent file and for an
unreadable one (does not parse, or is not an object), with a warning for the second. A typed key holding
the wrong kind of value costs that key and never the record: it is dropped, read as unstated, with a
warning naming it, and every other key is read (`release_is_unreadable` is `True` for such a file). **`parse_release(data, *, source="release.json") -> SnapshotRelease | None`**
(0.9, RM430) is that reading of the content, and `read_release` calls it with the file's bytes: it takes
the record's bytes or text, never a path, so a reader that fetched `release.json` from a remote snapshot
gets the same answer from the same bytes. It is as lenient as `read_release`: content that is not JSON
or not an object is `None` with a warning, and a mistyped key is dropped with a warning naming it;
`source` names where the bytes came from in those warnings. The strict reading `release_is_unreadable`
needs stays private. **`write_release(dir, release)`** writes the record:
atomic, sorted keys, newline-terminated.

**A builder never calls it; it opens a write (RM369).** The order is **withdraw the record, move the
bytes, describe them**. `begin_snapshot_write(dir)` removes `release.json` and returns a `SnapshotWrite`
whose `commit(release)` is the only route a builder has to the writer, so describing a snapshot without
having withdrawn the old description is not expressible. Every builder used to swap its payload in and
write the record after, so a crash between the two left new bytes under the previous build's record,
which every reader believed. Now the worst a crash leaves is a payload with no record, which reads as
an unstated release and is withheld. The write is opened immediately before the first byte of the
live payload moves, never at the top of a build: a download or a parse that fails earlier leaves the
old snapshot whole and still described. A build that fails after it is not given its old record back,
because that record would describe bytes the failed build may have changed. A second half that owns
one **block** of another build's record (ClinVar's `citations`) uses `begin_block_write(dir, name)`
instead: it withdraws that block only, and its `commit(block)` merges the new one back, leaving an
unreadable record alone (`False`).

Two guards hold it. An AST walk over the enricher's `*_build.py` asserts that the builders opening a
write are exactly the builders, that none names `write_release`, and that none spells `release.json`
outside an import or an `.unlink` (`enricher/tests/test_release_json_through_the_model.py`). And every
builder is run offline against a directory that already holds a described snapshot, with the describe
step made to fail: nothing a reader globs may have moved when the record is withdrawn, and no
`release.json` may be left (`enricher/tests/test_a_build_withdraws_its_description_first.py`).
**`holds_snapshot_payload(dir, *, payload_filename=None)`** is the payload predicate: a directory holding
only `release.json`, or nothing, is not a snapshot. **`release_label(dir)`** is the one reader of the
label (`dataset`, stripped, `None` when blank or unstated), and **`release_is_unreadable(dir)`** tells a
present-and-unreadable record from an absent one, for the caller that reports or must not overwrite it.

## The release record (0.7, RM126) — what a release changed about compiled output

`just_dna_format.release_records`. Principle 3, as amended on 2026-08-21, lets a corrected derivation
ship in any release but **never silently**: each release declares its corrections, readable offline and
without recompiling. This module is that declaration. It is the one item of its round that is owed
rather than offered — until it existed the charter named a surface that was not there.

**The question it answers.** A consumer holding a stored artifact can already ask *is the stored input
still legal?* (`validate_spec` says `ok`) and *was this compiled by a contract-incompatible compiler?*
(compare versions; a patch is compatible). Neither is **would recompiling this artifact produce
different output than the stored one?** — and the numbers say that is not hypothetical. All sixteen
`reference_examples/` compiled under `0.6.1` and again under `0.6.6` from **one** spec root, across an
interval that is entirely patch releases:

| axis | modules moved |
| --- | --- |
| `parquet_schema` | 10 / 16 |
| `parquet_bytes` | 10 / 16 |
| `manifest_fields` | 9 / 16 |
| `content_signature` | **0 / 16** |
| `warnings` | 0 / 16 |

Six of the sixteen moved a published, indexed manifest field with **both** hashes byte-identical —
`apoe_epsilon` went `genes: []` → `["APOE"]` at the same `artifact.digest` and the same
`content_signature`. That is exactly the shape a digest comparison, a signature comparison and a
`revalidate` all correctly report as *no change*, which is why no existing surface could see it.
Authored identity held throughout, which is the charter working as designed.

**It is a fact channel and deliberately not a verdict.** There is no `should_rebuild`: the same fact
costs a registry an immutable PATCH and a local cache a free rebuild, so the decision is the consumer's
and only the fact is ours. `needs_recompile(compiled_under, current)` is named for the question and
answers with the per-axis breakdown plus the declared split underneath it.

### The two vocabularies

`VALID_RELEASE_OUTPUT_AXES` (`vocab.py`) — `parquet_schema`, `parquet_bytes`, `content_signature`,
`manifest_fields`, `warnings`. `VALID_RELEASE_CHANGE_KINDS` — `correction` or `addition`, and that
split is the half **no diff can compute**: `stats.genes` was *wrong* and `curator` was merely *absent*,
and only the person who fixed the bug knows which. Both are closed sets with a marker and a validator
on `DeclaredChange`, so `describe`-style surfaces and the separator canonicalisation reach them like
any other vocabulary.

**`toolchain` is the third kind (0.8, RM352)**: nothing was wrong and nothing was absent; the bytes
moved with the content unchanged because the recorded toolchain (`compilation.toolchain`, RM342) did.
polars 1 → 2 is the case, since from 2.0 every parquet footer names its polars release. A model
validator refuses it on any axis but `parquet_bytes`, and the release gate accepts it only when a sweep
with the compiler held fixed backs it ([COMPILER § The release-record sweep](COMPILER.md#the-release-record-sweep-rm126)).
`RecompileAnswer.toolchain_moves` reads them beside `corrections` and `additions`; a toolchain move
still sets `parquet_bytes`, so `output_differs` still says the bytes differ.

`warnings` is a member and is **outside** `RECOMPILE_DRIVING_AXES`, derived by subtraction from
`NON_RECOMPILE_AXES`. `compilation.warnings` is a published manifest field, so folding it into
`manifest_fields` would report *a manifest field changed* on essentially every module in a release
that reworded a message — and a registry acting on that mints an immutable PATCH across a whole
catalogue for prose. It cannot join `compilation.compiled_at` in `EXCLUDED_MANIFEST_FIELDS` either,
because a **new** warning can be a real signal. RM131's `carried` split is the discriminator that will
make the two decidable (a finding the author cannot clear moving is noise; one they can clear
appearing is not); the seam is `sweep.compare_module`, which already keeps `warnings_added` and
`warnings_removed` apart for it.

### Intervals compose as a union over `(a, b]`

A record is keyed on a release and carries `previous`, so an arbitrary interval is a walk down the
chain and storage is linear rather than O(releases²). Three consequences, and the first is
load-bearing rather than incidental:

- **The interval from a version to itself is empty**, so an automated sweep cannot mint a fresh PATCH
  every run, forever. A field-keyed or *latest known defect* shape would not have the property, which
  is why the interval shape was chosen and why this sentence is here rather than in a commit message.
- **Moved-and-moved-back still counts as moved.** A consumer asking whether their stored bytes match a
  recompile is not asking whether the difference is interesting.
- **A link reaching below the asked-about lower bound blunts `True` to `unknown` and keeps `False`.**
  If nothing moved across the wider span then nothing moved inside it; something moving across the
  wider span says nothing about *where*.

### Unknown is a state, never an empty result

`axes` is tri-state per axis on both the record and the answer, folded with **Kleene** semantics: a
measured `True` beats any number of `None`s, and `False` survives only when every release in the
interval was measured and none moved. An uncovered interval answers `None` on every axis it could not
reach, and a **downgrade** — an artifact compiled under something newer than the installed release —
answers `None` throughout, because the union is not symmetric. Without that, the surface would be worse
than nothing: a consumer would stop recompiling on the strength of a silence.

**An unstamped `compiled_under` is the same arm (S88, RM183).** `Compilation.compiler_version` is
`str | None`, so a manifest that stamped nothing is well-formed, and `needs_recompile(None, current)` —
or `""`, or whitespace — answers every axis `None` with `complete=False`, `compiled_under=None` and
`span=(None, current)`: an interval with no lower bound. It used to raise `AttributeError` from a
`.strip()`, which a registry walking manifests it did not produce cannot catch by type. A stamp that is
present and unreadable is a different state and still raises `ValueError`, quoting the whole stamp:
absent is unknown, malformed is a caller's bug.

**A declaration states which modules it can reach (S90, RM201).** `DeclaredChange.requires` is a tuple
of dotted manifest paths, spelled as `manifest_fields` spells them, that a module must carry non-null
for the change to apply — a **necessary** condition, never the exact reach. `("gene_metrics",)` on
RM110's two corrections over-approximates *the snapshot route* in the safe direction; `()` says every
module; `None` says the reach could not be stated in this grammar at all, which is what RM121's
`stats.genes` correction is — every module carries the field, and the wrong value sat on the ones whose
lead table named no gene. Presence of a path is the whole grammar, and a value or membership predicate
would be a separate field rather than a second spelling of this one. The predicate is ours rather than
the consumer's: `DeclaredChange.reaches(manifest)` answers `False` (a required path is absent — the
certain answer, the one a registry acts on), `True` (not excluded by what the record states) or `None`
(unstated), over the pydantic manifest or the mapping `json.load` returns alike, and
`RecompileAnswer.declared_for(manifest)` drops only the `False`s, because a correction kept needlessly
costs one version number and a correction dropped wrongly leaves a module serving a value we have said
is wrong. A test asserts, as an equality, which shipped corrections leave `requires` unstated — so a
correction added without deciding its reach fails rather than defaulting to unstated.

A record must answer **every** axis (the validator asserts an equality over the vocabulary, not a
subset), and may answer `None` where a release could not measure one — which is how an axis added
later stays honest about the intervals before it.

The blunting reaches the **detail**, not only the axes: an overshooting link's `manifest_fields` and
`declared` land in `out_of_span_manifest_fields` / `out_of_span_declared` rather than in the main
tuples. `corrections` is the field a registry spends an immutable PATCH on, so reporting one there
while the axis beside it says *cannot say* would be one object contradicting itself. Withheld, not
dropped — a caller who wants the wider-span evidence can read it knowing what it is.

### The roster — what a consumer can recompute instead of asking

`AUTHORED_ROW_DERIVED_FIELDS` names which manifest fields are pure functions of the authored rows, so a
consumer can compute the *current* answer from stored inputs with `spec_tables` (S53) and
`module_stats` (S57) rather than consulting the table at all. This is the half that shrinks the item.

**Its boundary is conditional and the condition ships with it**, on the entry rather than in prose
somewhere else. `validate_spec` computes `stats` over the full row set while `compile_module`
re-derives over the survivors **only when the symbolic-allele drop removed something**, so a
recomputation from authored rows is the *pre-drop* side and `manifest.stats` legitimately disagrees
with it — permanently, under any compiler — for a module that lost the sole row naming a gene. The
condition is **checkable** rather than merely stated because `compilation.dropped_rows` shipped on
2026-08-24: empty means the two must agree, non-empty means the manifest is the post-drop answer.
`content_signature` and `stats.study_count` are unconditional; the seven `module_stats` facets are not.

### `unmeasured` — the denominator, in the field the gate reads (RM139)

A record's `axes` is a claim about the modules the sweep could **compare**, and a minor that adds an
authored column and exercises it in the corpus leaves at least one module the previous release cannot
compile at all: 0.6.6 refuses `reference_examples/cyp2c9_warfarin_grch37/` because RM70 put the
optional `requires_callable` column on its `pharm_variants.csv`. There is no before state, so no
like-for-like comparison exists and there is nothing measurable to declare. A brand-new example is the
same shape. `unmeasured` names those modules, and the 0.7.0 record carries the one it had.

It is a **denominator, not an exemption**, and the equality is what makes that true: the gate checks
the list against what the sweep actually could not measure, so listing a module measured on both sides
is reported rather than obeyed, a module *this* release broke is fatal however it is listed, and a
movement on a measured module gates regardless. The fact lived in the `evidence` sentence until the
first real cut, where the gate could not read it and the tag went through by hand — the same
counted-prose shape that has gone blind here before. Records written before the field read `[]`,
which is the correct claim for them: their evidence states a denominator of sixteen over a
sixteen-module corpus.

### Scope, said out loud because a silence reads as a claim

v1 measures **compiler-derived** outputs — the manifest, the parquet schemas and the parquet bytes.
Enricher-side outputs stay **unmeasured**, which is not the same claim as unchanged. The table covers
the *published* releases only (`0.6.0`, `0.6.1`, `0.6.6` in the 0.6 line — the tags in between never
reached PyPI, so no artifact can name one), and everything older is honestly absent.

**It coexists with a consumer's own recomputation probes rather than replacing them**, at the
reporter's request: we state what a release did, they check what a specific stored artifact says, and
the two fail differently.

The instrument that produces a record, and the gate that refuses an undeclared one, are in the compiler
— see [COMPILER § The release-record sweep](COMPILER.md#the-release-record-sweep-rm126).

**Why it is not in `reference._ALL_MODELS`.** Every member of that registry describes *module content*
— a row someone authors or a compiler emits into a spec directory or an artifact. A release record
describes the package, so admitting it would make `authoring_reference()` advertise a table nobody
authors. The compensating controls are real and were chosen deliberately: both vocabularies live in
`vocab.py`, where `test_vocab_separator.py` discovers them by inspection, and
`schema/tests/test_release_records.py` walks the vocabulary, the shipped records, the roster and the
excluded set asserting an **equality** over each. Do not re-file the exclusion as an oversight.

## Testing

`uv run pytest schema/tests` (part of the workspace suite). Real fixtures, runtime-computed expected
values, round-trip/idempotency proven (not asserted). Vocabularies may be hardcoded (domain constants);
row/unique counts read off a data dump may not.

## The GWAS-effect table (0.6, RM90)

`gwas_effects.csv` → `gwas_effects.parquet` is the seventh derived-fact sidecar: one row per
**published association**, keyed on the Catalog's own `association_id`, filled by the enricher's
`gwas` pass and never fetched by the compiler. `just_dna_format.gwas.GwasEffectRow`.

**It exists because the obvious repair is barred.** A consumer asked for the enricher to fill an empty
`weight` from a GWAS effect ([S36](CONSUMER_SUGGESTIONS_HISTORY.md)). `MODULE_LIFECYCLE` § Stage 3 names
`weight` and `effect_size` among the cells no tool fills. The drafting exceptions for `direction`
(CIViC evidence and a definite clinical call's `state` fold) supply neither. Every check in the tier reports
rather than repairs — a null `weight` says *the author has not modelled this*, which is the house
algebra. So the effect sits beside the authored column instead of inside it, and a consumer chooses one
or the other **wholesale**: `weights.parquet.weight` remains 100% authored, and no row is ever a blend.

**`effect_unit` is the load-bearing column.** `effect_size` alone reproduces the very defect S36
reports, one layer down. Measured on `reference_examples/hfe_hemochromatosis`: rs1800562 carries 186
published associations spanning **12 distinct units**, of which `SD units`, `SD` and `s.d.` are three
spellings of one and `g/dL`/`g/dl` differ only in case, while 138 rows carry the Catalog's
uninformative `unit`. Those betas are not poolable, and the manifest's `gwas_effects.units` is what
makes that visible without reading the parquet.

**`effect_direction` is not `direction`.** It is the Catalog's `betaDirection` (the last word of `beta`
since its REST API v2, RM354) — which way the effect allele moves the *measured trait* — while `VariantRow.direction` is a clinical judgement
(protective|risk|neutral|unknown|contested). Increasing HDL and increasing LDL are both `increase`; one field
carrying both axes is the Principle 5 overloading `state` is being unwound for.

**A null `effect_allele` is a fact, not a gap.** The Catalog writes `rs4149056-?` when a study never
established which allele carries the effect — 42 of 195 rows on that one module. Such a row cannot be
used as a weight in any direction, so it is **kept and counted** (`with_effect_allele` /
`without_effect_allele` in the manifest) rather than filtered: a consumer that silently dropped them
and one that silently kept them would both be wrong, invisibly.

**The row carries no coordinates**, deliberately: the association payload has none (they live on the
SNP object behind a link), and one copied from the module's own `resolution.csv` would be the module's
fact rather than the source's. `variant_key` joins it to the weights rows.

`rsid` is **inside** `GWAS_FACT_FIELDS` — the inverse of `CLINICAL_ASSERTION_FACT_FIELDS`, and not by
oversight. There the archive lookup is allele-exact and returns no rsID, so the column comes from the
module's own resolution and would make two modules holding the same records hash differently. Here the
Catalog is *queried* by rsID and echoes it back inside `riskAlleleName` (`snp_effect_allele` on v2), so it is part of what the
source said. `trait` is outside, on `gene_validity`'s rule: a label that churns between releases for an
unchanged `trait_efo_id` describes the association rather than being it.

**The fine-mapping pair (0.8, RM239): `posterior_probability` and `fine_mapping_method`.** A second
writer fills them: `opentargets enrich` reads Open Targets' GWAS credible sets and sets both on a row
when exactly one value answers for its `(variant_key, study_accession)`. The posterior means nothing
without its method (SuSiE, SuSiE-inf and PICS stand behind one column, the method spelled as the source
spells it), the rule a magnitude and its unit follow. There is **no credible-set level beside them**:
the release publishes the 95% set only (`is95 = is99 = true` on all 40,967,780 GWAS member rows,
`probes/LANES_0_8.md` § 0), so a level column would have no case. **Empty is never zero**: the study has
no credible set in the release, the variant is not in the study's set, or it sits in several of the
study's sets with different values; the pass counts each, and the manifest's `gwas_effects.with_posterior`
counts the filled rows. Both are inside `GWAS_FACT_FIELDS` (a module without them hashes as before, since
an unset cell is dropped). Their release is **not** the row's `dataset`, which names the Catalog's: it is
the `(opentargets, gwas_effect)` row of `sources.csv`.

## Harmonised GWAS summary statistics (0.14, RM609)

`gwas_summary_stats.csv` → `gwas_summary_stats.parquet` records a study's test of a module variant,
including non-significant results. A missing row says nothing about whether the study tested the variant.
The compiler reads the table whoever wrote it. The enricher's `gwas-summary-stats` pass writes it from the
studies an author names (ENRICHER.md, *Harmonised summary statistics*).

`gwas.GwasSummaryStatRow` requires a `study_accession` (uppercase `GCST` followed by digits, preserving leading
zeros), the module's `variant_key`, both harmonised alleles and a nonblank `source` linking to the
study's own licence row. A host's terms alone cannot establish the terms for a study.
The key is **`(study_accession, variant_key, effect_allele, other_allele)`**. An rsID can name more
than one allele pair. Both alleles follow the format's allele grammar. Keys and fact hashes use
uppercase alleles, while the parquet and reverse preserve their spelling. The order tells a reader
which allele the estimate and frequency describe. A pair naming one allele twice (`C`/`c` included)
is refused, since it is a test of nothing.
The compiler preserves the reported orientation even when the curated association uses the opposite
allele. For HFE C282Y in GCST90476442, the harmonised file gives A and beta +0.4635 while the
curated association reports a decrease for G.

The file may supply `rsid`, `beta`, `odds_ratio`, `standard_error`, `effect_allele_frequency` and an
integer `hm_code` recording how the Catalog harmonised the test. All may be absent. The `rsid` is
inside the fact hash, so it is stored in its one canonical spelling (`RS7412` loads as `rs7412`), and a
value that is not `rs<digits>` in any case is refused (`vocab.validate_rsid`). Keep the raw
`p_value` even when it underflows and leave `p_value_num` empty in that case. A stated number must
be in (0, 1]. A consumer joining `gwas_effects.csv` must check orientation before interpreting either
estimate. Compilation never copies a standard error across tables.

`ModuleManifest.gwas_summary_stats` holds a `GwasSummaryStats` block with `row_count`, sorted distinct
`sources` and `signature` for the injected rows. The block is `null` when there are no tests.
`base.field_first_seen` reports `0.14.0` for the block on `ModuleManifest` and for each of its fields
on `GwasSummaryStats`.
`integrity.gwas_summary_stat_signature` hashes the fields in `gwas.GWAS_SUMMARY_STAT_FACT_FIELDS`
using normalized key spellings. Only the licence link `source` lies outside the fact set.
Repeated keys warn under `fact_rows_contradict` only where both rows state different facts.

Only tables in `overrides.VALID_OVERRIDE_TABLES` accept corrections through `overrides.csv`.
The study owns these results, so the overlay refuses this table.

The eight reasons in the enricher's `gwas_sumstats.SUMMARY_STATS_UNREAD_REASONS` (0.15, RM691) appear
only in `SummaryStatsResult.unread_reasons`. An unread study supplies no new row, and its reason
enters neither the CSV nor the manifest.

## The Open Targets tables (0.8, RM333 + RM236)

Three derived-fact sidecars filled by `opentargets enrich` from one release of the Open Targets Platform
(CC0-marked; `sources.csv` records its terms with the third-party-rights clause in `notice`). They are
the **inputs** to a causal or effector judgement, never the judgement: no C or E label is authored or
computed by the format (RM323's cut), and a curator's correction to an input goes in `overrides.csv`.

| table | model (`locus_genes`, `consequences`) | key | what one row says |
|---|---|---|---|
| `locus_to_gene.csv` | `LocusToGeneRow` | `(study_locus_id, gene_id, variant_key)` | the L2G score Open Targets gives one candidate gene of one credible set the module's variant is a member of |
| `colocalisations.csv` | `ColocalisationRow` | `(study_locus_id, right_study_locus_id, variant_key)` | that credible set colocalises with a molecular-QTL credible set: `h4`, `clpp`, the right study's type, gene and tissue |
| `consequences.csv` | `ConsequenceRow` | `(variant_key, transcript)` | VEP's consequence (Sequence Ontology accessions) and impact class on one transcript |

**The study locus is the grain, and several per variant are kept.** A variant sits in one credible set per
study that fine-mapped its region, each with its own candidate genes and scores. A row per variant would
pick a study for the module (`@multiplicity-is-a-finding`).

**Members, not lead-only.** A row exists for every set the module's variant is a **member** of, whether or
not it leads it: HFE C282Y sits in 82 GWAS sets of the 26.09 release and leads none, so a lead-only table
would be empty for it. `variant_key` is the module's own key for the member asked about and is part of both
keys, because two module variants in one set each get its rows; the rows join the weights directly.
`lead_variant_id` keeps the source's spelling of the set's lead, which names another variant when the
module's is a member only. The member's own weight in the set is its posterior on `gwas_effects.csv`. A
heavily fine-mapped variant makes coloc large: rs646776's 2,061 sets carry 309,634 coloc rows. An
`overrides.csv` correction keys on `(study_locus_id, gene_id)` / `(study_locus_id, right_study_locus_id)` and
reaches every member's row of the pair; it may not `update` `variant_key`, an `insert` matches on the
`variant_key` it supplies, and a `suppress` removes every member's row.

**Coloc is a sibling table, not columns on the L2G row**, because the probe found many right-hand study
loci per `(study locus, gene)` pair (one per tissue and QTL kind): `h4` on the L2G row would have to pick a
tissue. `right_gene_id` is what joins a colocalisation to an L2G row.

**`consequences.csv` settles RM23's grain too.** One consequence per transcript is the shape RM236 chose
over a MANE-only column (lossy, and a column cannot later be retyped into a table) and a most-severe
column (a ranking policy). The transcript set is Open Targets' choice, one Ensembl-canonical transcript
per nearby gene, which `canonical` records; `mane_select` names the MANE transcript where there is one.
`consequence_so_ids` holds accessions (`SO_0001583`), verbatim; the name `consequence` stays free for a
term label.

## The LD-pair table (0.8, RM331)

`ld_pairs.csv` → `ld_pairs.parquet` is the derived half of a study measured on an LD proxy. The author
writes only `StudyRow.proxy_rsid`; r² means nothing without the population it was computed in, so r² and
its population are a pair, and `just-dna-enricher ld-pairs` computes it from a reference panel (Ensembl's
pairwise LD over the 1000 Genomes phase 3 superpopulations) instead of an author typing it.

| key | what one row says |
|---|---|
| `(proxy_rsid, variant_key, ld_population)` | r² and \|D′\| between the proxy a study measured and the study row's lead, in one reference panel, or the reason they are withheld |

**`ld_population` is the panel's own name** (`1000GENOMES:phase_3:EUR`), not the study's code (`EUR`): it
says which reference the number came from, and another panel is another key rather than the same word
meaning two things. It is null on a row whose study names several superpopulations or none.

**Withheld is a `status`, never a zero** (`VALID_LD_PAIR_STATUS`). Only `resolved` carries `r2` and
`d_prime`, and the model refuses a number on any other row and a resolved row without one. `not_reported`
is Ensembl's `200 []`, which it serves both for a pair on two chromosomes and for a pair below an internal
floor (the APOE pair in AFR): below the floor or not in LD, unknown which. `rsid_unknown` is the reference
not knowing one of the two ids. `ancestry_mixed` and `ancestry_unstated` are a study naming several
superpopulations or none: the pass never picks a panel for it. `lead_has_no_rsid` is a coordinate-authored
lead with no rsID known, since the endpoint takes rsIDs.

`answered_rsid` is the proxy as the reference named it (a merged id answers under its current one), kept
beside the key the author wrote and outside `ld_pair_signature`; `dataset` (`ensembl_116`) is inside it,
since r² is recomputed from each release's genotypes. `manifest.ld_pairs` summarises the table:
`{signature, sources, datasets, populations, row_count, with_r2}`, the last two differing by the withheld
rows. No compile check reads it, and the overlay does not cover it: an author has no correction to make to
a reference panel's r², and a wrong `ancestry` is fixed on the study row.

## The expression-effect table (0.7, RM194 + RM200)

`expression_effects.csv` → `expression_effects.parquet` is the tenth derived-fact sidecar: one row
per **`(variant, gene)` pair**, keyed on `(variant_key, gene)`, filled by the enricher's
`alphagenome expression` pass and never fetched by the compiler.
`just_dna_format.expression.ExpressionEffectRow`.

**It exists because the artifact next door threw the sign away.** RM191 adopted AlphaGenome's AVI
scores, whose eighteen features are all `MAX_ABS_*` — so the artifact can say a variant matters and
cannot say which way it moves anything. The Atlas API has the direction that artifact discards, and
RM200 measured all twenty-two scorers to find which of it is recordable. Exactly one survived:
`RNA_SEQ` is the only scorer with a gene axis, the only one whose disagreement across tracks is
meaningful rather than flat, and the only one that **attributes its own claim to a gene** — which is
what `@gene-map-is-another-sources-attribution` requires. The rest either restate `AVI_SCORE` or rank
noise: `CAGE`'s top-5 of 546 tracks carry 2–7% of the effect, and the concentration runs *backwards*
to effect size.

**Why a sidecar and not an authored column.** Atlas Output is non-commercial, and RM193's position is
that non-commercial Output enters as a finding and never as a stored value. A derived sidecar keeps
that rule literally — nothing here is authored, nothing enters `content_signature`, and the compile
gate still reads `sources.csv` and nothing else — while carrying an axis a finding cannot: per-gene
direction survives, where a finding would collapse it to prose. Half cost under Principle 9 rather
than full.

**One row is one `(variant, gene)` pair, and the gene axis is the point.** A variant genuinely raises
one gene and lowers another, which is also why `RNA_SEQ` never reaches consensus across its tracks
(52–61% throughout, measured over six variants spanning four decades of effect size). A summary that
collapsed genes would destroy the thing that makes this scorer worth having. And not one row per
*track*: 371 tissue tracks per gene is lossless and unreadable.

**`distance_to_gene` is the load-bearing column, and null is one of its values.** AlphaGenome
attributes a variant to genes across the model's whole 1 Mb input window — reaching ±512 kb and
stopping dead beyond — and distal scores run about **10× lower** than scores at the gene. So a flat
`--min-score` silently keeps only the proximal rows while looking like it filtered on effect, which is
the failure this item exists to prevent. The distance comes from the MANE lane; a deployment without
that lane records the absence rather than an interval edge, and `manifest.expression_effects.
without_distance` is what makes a whole table of them visible without reading the parquet.

**`tracks_agreeing` is a count and never a confidence.** RM200 tested consensus-as-confidence and
killed it: `CAGE` and `PROCAP` are near-unanimous at *every* variant, 97% agreement at a `PHRED` of
0.007. Agreement does not separate a consequential variant from an inconsequential one. The count is
recorded because a reader may want it; nothing in this tier gates on it, and no threshold withholds a
direction.

**`effect_size` and `effect_direction` answer different questions and may disagree.** The first is the
single strongest tissue effect *keeping its sign* — the number AVI discards. The second is the
majority sign across all tracks, a claim about consensus. One tissue moving hard against a mild
general trend produces a `decrease` size under an `increase` direction, and that is real rather than
an inconsistency to smooth away.

**`effect_unit` is null on every AlphaGenome row, stated rather than invented.** The service publishes
no unit for a scorer's output, so these scores are comparable within the scorer and across nothing
else. `@weight-has-no-unit` says a magnitude needs its unit beside it; where no unit exists the honest
record is the absence plus the name of what produced the number, which is `effect_measure`.

**`gene` and `gene_id` are two columns and both are inside the signature.** The HGNC symbol is what
every authored `gene` column joins against; the Ensembl accession is stable across the renames a
symbol undergoes. `gene_id` is stored **verbatim including the version** — upstream's own proto
comment says the field is "without version number" and the live service returns
`ENSG00000040608.14`, so the bytes are kept and the comment is recorded as wrong.

**The rows are locus-wide by design, and no orphan check fires.** `_cross_check_gwas_effects` warns
when a row names an identity no variant in the module carries; that check deliberately does not
transfer. A `GwasEffectRow` is module-scoped by construction — the pass queries the Catalog with the
module's own rsIDs — whereas this pass queries an interval and the service answers for every scored
variant in it. Most of those name variants the module does not author, and finding the distal ones is
the entire point.
