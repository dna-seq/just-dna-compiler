# Integrating 0.17 — what changed against the 0.16 surfaces

**A preview, in progress.** Opened with the `0.17` branch on 2027-01-01, the day 0.16.0 was cut. It grows as each item
merges (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6) and is complete only at the 0.17 cut; until then a section here can
still change. It is written in the shape of [INTEGRATION_0_16.md](INTEGRATION_0_16.md), for the consumers named there.

**What 0.17 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_17.md](ROADMAP_0_17.md). Everything 0.16 changed is in [INTEGRATION_0_16.md](INTEGRATION_0_16.md) and is not
repeated here.

**Versions on the branch.** All three packages stay at 0.16.0 until one needs a surface of another's that no published
version carries; the cut moves all three by one number.

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.16.0 (the `v0.16.0` tag) by
`schema/tests/test_old_reader_breaks.py`, so it lists every new closed member of `just-dna-format`.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM811) | `state_direction_disagree` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM811) | `clin_sig_opposite_sign` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM791) | `period_prevalence_missing_population` |

A reader on 0.16 that validates a manifest or a verification document carrying any of these codes in a warnings summary rejects it.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

For consumers of compiler results, the additional closed member is listed separately.

| New result code | Vocabulary | Where it appears |
| --- | --- | --- |
| `readme_unreadable` | `VALID_ERROR_CODES` | `errors_summary` on validation or compilation failure (RM793) |

### New public names and fields

None yet.

### Behaviour changes

- **Resolution (RM798).** The producer lists dbSNP. A non-human module with a human dbSNP placement
  now draws `derived_rows_of_another_species`. A cache link alone still leaves the authority unknown.
  The licence writer and orphan check still use the committed rows.
- **Score overrides (RM799).** Pass an iterable or an array with `tolist()` as `authored_ident` to
  `catalog_scores.override_rows`. The returned term carries a list. Strings and bytes are refused.
- **Section facts (RM791, RM794).** Both modes warn once for `period_prevalence` rows with empty
  `population`. Name the period there. A duplicate figure with two different intervals still fails
  with `duplicate_row_key`, now naming the intervals to choose between.
- **Unreadable readme (RM793).** Validation and compilation return `readme_unreadable` before
  the compiler creates the output directory. Callers can use the same result channel as for an unreadable logo.
- **Scaffolding (RM795).** With no annotation table planned, requesting `heritability.csv`,
  `condition_facts.csv` or `sv_extents.csv` also plans the missing files of the variants and studies pair.
- **Manifest statistics (RM796).** A missing preflight statistic stops manifest creation. Computed zeros
  and empty lists still publish as before.
- **Panel companions (RM797).** The `duplicate_row_key` summary shows repeated keys alone in its examples.
- **Strict coordinate refusals (RM816).** A blank ALT can point to the sibling whose ALT was judged a
  different event. With no verdict, the refusal suggests `enrich --rederive` if the reference can judge
  the spelling, then correcting a persistent disagreement. Verdicts and best-effort warnings are unchanged.

**A row whose own cells disagree about the sign is warned about (RM811).** `validate` and `compile` warn, in both modes and
never as an error, when one row states opposite signs: `state` against `direction` (`state_direction_disagree`), or `clin_sig`
against `state`, `direction` or an affirmative `pathogenic` or `benign` flag (`clin_sig_opposite_sign`). Only cells stated on
both sides are compared; `neutral`, `unknown`, `contested` and an empty cell take no part. The second can be true, a variant
pathogenic for one trait and protective against another, and its message says so. Nothing is filled or changed: a module that
compiled before compiles to the same bytes and digests, with the warning added to its summary.

### Corrected derivations

**Signed zero in authored rows (RM792).** Earlier compilers could store a negative zero that
`reverse` wrote as `0`. The first compile now stores positive zero in all of these fields.

- `VariantRow` — `weight`, `effect_size`, `min_quality`
- `StudyRow` — `effect_size`, `age_min`, `age_max`
- `MeasureBinRow`, `ActivityPhenotypeRow`, `RepeatAlleleRow` and `HeteroplasmyRow` — `measure_min` and `measure_max` on each
- `CopyNumberRow` — `measure_min`, `measure_max`, `modifier_copy_number`
- `AlleleFunctionRow` — `activity_value`
- `PgsRow` — `match_rate_floor`

Only a module authoring `-0.0` there is affected. Expect a different `content_signature` on recompilation
and a different `artifact.digest` where the sign reached parquet. Compare against the new signature
when checking for duplicate content. Neither identity moved on the reference examples.

## 2. Per-consumer check / change lists

None yet.

## 3. Known issues

INTEGRATION_0_16 § 3's items placed in 0.17 (RM674, RM800) stand until they merge.
