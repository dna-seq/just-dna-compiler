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
| `alphagenome_check.THRESHOLD_SIDES` | `above` | new set |
| `alphagenome_check.THRESHOLD_SIDES` | `below` | new set |
| `alphagenome_check.THRESHOLD_SIDES` | `straddles` | new set |
| `alphagenome_check.THRESHOLD_TIERS` | `snapshot` | new set |
| `alphagenome_check.THRESHOLD_TIERS` | `atlas` | new set |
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

| `cpic.recommendation_score(row, gene)` (RM642) | enricher | The requested gene's activity score as trimmed text, or `None` for a missing or blank entry. |

| `ExpressionError.result` (RM665) | enricher | When a plan or query lacks an Atlas client, read the interval, cost estimates and warnings from this `ExpressionResult`. `planned` stays false. Other errors leave `result` at `None`. |

| `alphagenome_check.ThresholdSide` (RM658) | enricher | Frozen record of the positional `variant`, `side`, `tier`, snapshot `phred_lo` and `phred_hi`, and `phred` only for an Atlas answer. |
| `VariantImpactResult.sides` | enricher | One entry per scored ALT in module and placement order, empty without a threshold. The command prints the same answers after the counts. |
| `VariantImpactError.result` | enricher | Snapshot result on refinement cap refusal, otherwise `None`. |
| `check_variant_impact(declared_use=…)` (RM668) | enricher | Declares the Atlas use for this run. Defaults to `"unstated"`. Only `"non_commercial"` permits refinement. |
| `check_variant_impact(client_factory=…)` (RM668) | enricher | Called without arguments only for permitted online refinement within the cap when no `client` was supplied. Return a client or `None` for no client. Handle failures in the factory. A transport exception it raises propagates unchanged. |
| `alphagenome check --use` (RM668) | enricher | CLI spelling of `declared_use`. Pass `--use non-commercial` if it describes your use. The check saves no declaration. |

| `cpic_notation.draft_name_refusal(raw)` (RM625) | enricher | Why the name grammar withholds a spelling, or `None` if it passes. The drafter checks HLA nomenclature and collisions separately. |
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

### Behaviour changes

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

### Registry comparison text

For `dbsnp_history`, read `KEY_COMPARES` for `merged.rs` and `unsupported.rs` (RM647). Both use the
following `KeyCompare.described` wire text, compared byte for byte. The lane stays outside `REMOTE_LANES`.

``as an rsID's number (`RS334` and `334` are 334)``

### Corrected derivations

A re-derive or a re-run writes another value where 0.13 wrote one we no longer stand behind (Principle 3).
