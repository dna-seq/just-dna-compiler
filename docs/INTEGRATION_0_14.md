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
| `VALID_WARNING_CODES` (field binding `warning_code`, RM673) | `unplaced_mirrored_genotype` |
| `VALID_PHASES` (field binding `phase`, RM28) | `trans` |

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
| `enrich.outcome.SpellableDeletion` (RM656) | enricher | A frozen record of `chrom`, `start`, symbolic `token`, spelled `ref` and `alt` at the stated anchor. |
| `EnrichmentResult.spellable_deletions` | enricher | Every distinct spelling behind this run's `symbolic_deletion_spellable` warning, including those beyond the log limit. |
| `EnrichmentResult.spellable_deletions_not_checked` | enricher | `unsupported` for a build without a reader, or `no_reference` when at least one candidate's window could not be read, the list then partial. `None` when every candidate was read. |
| `EnrichmentResult.unplaced_mirrored` (RM673) | enricher | The compiler's `unplaced_mirrored_genotype` finding for the proposed `resolution.csv`, its code kept, set in both modes before a strict refusal; `None` when no row is unplaced at a mirrored site. |
| `compiler.positional.unplaced_mirrored_genotypes(pharm_rows, resolution_rows, genome_build)` (RM673) | compiler | Previews the positional fill on copies and returns that same finding or `None`; `None` off GRCh38, where the compile skips the fill. |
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
| `draft_pharm_variants(ensembl_cache=…)`, `draft-clinpgx --ensembl-cache PATH` (RM533) | enricher | Select a local GRCh38 Ensembl directory or `.duckdb` for deletion spellings. Omit it to use the usual cache lookup. |
| `draft_pharm_variants(clinvar_cache=…)`, `draft-clinpgx --clinvar-cache PATH` (RM533) | enricher | Select a local ClinVar snapshot for mirrored deletions. Omit it to use the usual cache lookup. |
| `draft_pharm_variants(clinvar_gkm_cache=…)`, `draft-clinpgx --clinvar-gkm-cache PATH` (RM533) | enricher | Select a local ClinVar-GKM indel snapshot for mirrored deletions. Omit it to use the usual cache lookup. |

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

## 4. Known issues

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
