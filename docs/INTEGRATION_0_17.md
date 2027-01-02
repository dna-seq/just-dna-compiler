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
| `VALID_WARNING_CODES` (field binding `warning_code`, RM810) | `quote_is_title` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM810) | `quote_title_unknown` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM791) | `period_prevalence_missing_population` |

A reader on 0.16 that validates a manifest or a verification document carrying any of these codes in a warnings summary rejects it.
Its `extra="forbid"` reader also rejects the new `literature.csv` columns `quote_digest` and `title`.
Upgrade the reader before consuming these files.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

For consumers of compiler results, the additional closed member is listed separately.

| New result code | Vocabulary | Where it appears |
| --- | --- | --- |
| `file_unreadable` | `VALID_ERROR_CODES` | `errors_summary` on validation or compilation failure (RM793) |

### New public names and fields

`LiteratureRow.quote_digest` and `LiteratureRow.title` are optional (RM809, RM810). Both travel
through `literature.parquet` and reverse. Neither enters `content_signature` or `literature_signature`.
The format tier adds `normalized_quote`, `quote_digest`, `quote_pin_is_current`,
`quote_override_digests`, `compare_quote_titles` and `TitleComparison`.
The enricher exposes the counts as `LiteratureResult.title_comparison`.

The enricher adds `EuropePmcClient.supplement_read_seconds` and
`literature --supplement-read-seconds` (RM801). Both default to
`DEFAULT_SUPPLEMENT_READ_SECONDS` (120 seconds). Pass a positive value up to 86,400 seconds to
`enrich_literature(supplement_read_seconds=…)` to override the client for one run.
`EuropePmcClient.download_supplement_until` is `download_supplement` against a deadline the caller holds;
the pass uses it so that an article's downloads share one clock.

### Behaviour changes

**Article body quotes (RM820).** RM809 searches quoted rows without a digest again
on the next online run with full text enabled. Literal searches fold case and remove
whitespace on both sides to find candidates. Joining across whitespace or a block edge,
or inserting a space inside uninterrupted text, is suspect between two letters or digits
in any combination or between a digit and a period or comma. Joining across inline
markup alone is suspect only between digits. One clean occurrence settles a hit, even
after a suspect one. No occurrence gives a body miss. Only suspect occurrences leave
the quote unchecked unless a regex or supplement supplies a hit.

Spacing changes around a sign before a number are suspect when they turn a range
or subtraction into a signed number or vice versa. For example, `0.2 - 0.5` cannot
by itself confirm `-0.5`. Inline markup alone makes no difference.

A JATS regex can match either joined inline text or the earlier spaced spelling. A miss
on BioC or a text-only client stays unchecked because the joined spelling is unavailable.
An undecided quote withholds the row's `quotes_found` count. None of its quotes count
as checked or absent. Read `quotes_authored - quotes_checked` for the unsettled total.
Supplement and abstract matching and the digest spelling are unchanged.

**Supplement filenames (RM821).** F1000Research articles can have fewer unread files
in coverage. The reader skips links on `license` or inside `permissions`, so a Creative
Commons URL no longer contributes a file named `1.0`. A data DOI in an `ext-link` outside
that metadata still counts as unread unless the search covers it.

**Supplement time limits (RM801).** The 300 s default for `supplement_seconds` now covers
the whole article, including the store listing, all objects and any Europe PMC fallback,
or all preprint files. After the deadline no further request starts. Allow for this when
setting a short timeout. All document parsers share one reading budget across loose files
and archive members. Coverage reports `time limit` for downloads and `article reading time limit`
for parsing. Earlier hits still count and unmatched quotes stay unchecked. The reason
`PDF reading time limit` is gone with the separate 60-second PDF limit: a PDF now draws on the article's
budget. Startup has a separate 60 s allowance per article. Exhausting it gives
`supplement reader did not start` (`PDF reader did not start` for a PDF). If a worker
dies during a read, the next file gets a new worker. Supply positive values no greater
than 86,400 seconds for either supplement limit, `regex_timeout` and `regex_matches(timeout=…)`.
The pass rejects larger limits before it starts.

**Supplement searches (RM800, RM802, RM803, RM804).** Run `literature --rederive` to
recheck earlier pins. Unread workbook parts now leave misses unchecked, including
comments, drawings with text, images, charts, embedded files, SmartArt, sheet headers
and footers, pivot caches and unrecognized parts. PDF attachments, FreeText annotations,
notes and filled form fields have the same effect. Links alone do not. Hits in readable text still count.
The reader checks Office XML without building a tree and opens only stored or deflated
ZIP members. After a complete PMC store listing with supplements, the Europe PMC ZIP
skips a file only if its basename occurs once in the ZIP and matches a successful
store download in both name and size. Coverage escapes and shortens all unread names,
including those from the article XML, to at most 160 characters each. The stored counters and download limits keep their meanings.

**Literature pins (RM809, RM810).** Run `just-dna-enricher literature SPEC_DIR` online after
upgrading. A completed search records the current count and digest even for an absent PMID,
no retrievable text or a regex timeout. A null `quotes_found` still settles nothing.
A fresh search counts hits in readable text even if a download fails. Only an unreachable
body with an open quote prompts an automatic retry on a current pin. Repeat unanswered
supplement requests with `--rederive`. A failed store listing remains a gap through the archive
fallback. Refused media and HTTP 4xx except 408, 425 and 429 are definite answers.
A stale pin waits without a digest after an outage unless every quote was found.
A current pin keeps its counts and digest when `--rederive` gets no answer. Failure to
retrieve the abstract does not prevent a body search. The pass refreshes the quote fields
and leaves `source` naming whoever supplied the identifiers. A decrease is reported only
for unchanged locators or an older digestless row with the same count. Restore access,
install `just-dna-enricher[supplements]` or raise the indicated byte or reading limit before
`--rederive`. Offline the pin stays unchanged. With `--no-fulltext`, titles and a zero count
can still be filled. Verdicts requiring a search wait.

Recompilation can change parquet bytes. `quote_is_title` reports whole titles and whole-word
excerpts. The comparison removes tags, decodes entities and compares letters and digits.
A missing or empty title raises `quote_title_unknown` for a literal quote. Run the pass online
to retrieve titles. A PMID PubMed lacks gets only `citation_not_in_pubmed` for that absence.
Regex-only rows stay unjudged. The enricher compares DOI-only titles in memory.

**Quote edits (RM817).** The digest sorts each citation's study rows by normalised quote and
verbatim regex, keeping repeated pairs. Redistributing repeats or splitting or joining a pair
now prompts a fresh search. Swapping rows or respacing a literal leaves the pin current.

**Quote coverage (RM818).** The manifest counts the quotes now in `studies.csv`. A pin with
the wrong count or a missing or stale digest contributes no checked or found quotes.
Read `quotes_authored - quotes_checked` for the unsettled total, including unexamined quotes.
Where the module carries `literature.csv`, `quote_counter_stale` also names any quoted PMID
without a row. Recheck any `quotes_found` or `quote_source` correction and add a `quote_digest`
entry for that PMID to `overrides.csv` using the digest in the warning. Until then the correction
contributes no checked or found quotes and the compiled and reversed rows carry no digest.
The pass shows differing manifest totals separately.

- **Resolution (RM798).** The producer lists dbSNP. A non-human module with a human dbSNP placement
  now draws `derived_rows_of_another_species`. A cache link alone still leaves the authority unknown.
  The licence writer and orphan check still use the committed rows.
- **Score overrides (RM799).** Pass an iterable or an array with `tolist()` as `authored_ident` to
  `catalog_scores.override_rows`. The returned term carries a list. Each member must name an
  identity column. Strings in place of lists, binary buffers and unreadable members raise `ValueError`.
- **Section facts (RM791, RM794).** Both modes warn once for `period_prevalence` figures with empty
  `population`. Name the period there. A duplicate figure with two different intervals still fails
  with `duplicate_row_key`, now naming the intervals across the whole group in either order.
- **Unreadable files (RM793).** Validation and compilation return `file_unreadable` before
  creating output for an unreadable readme, `verification.json` or explicit log. The message names
  the file. Both Python entry points accept `log_files`. The commands still discover logs.
- **Scaffolding (RM795).** With no annotation table planned, requesting `heritability.csv`,
  `condition_facts.csv` or `sv_extents.csv` also plans the missing files of the variants and studies pair.
  An existing lead or one supplied by another companion suffices. Plans still lacking a lead warn.
- **Manifest statistics (RM796).** A missing preflight statistic stops manifest creation. Computed zeros
  and empty lists still publish as before.
- **Panel companions (RM797).** The `duplicate_row_key` summary shows repeated keys alone in its examples.
- **Strict coordinate refusals (RM816).** A blank ALT can point to the sibling whose ALT was judged a
  different event. With no verdict, the refusal suggests `enrich --rederive` if the reference can judge
  the spelling, then correcting a persistent disagreement. A bare verdict can be refreshed for
  a stated ALT. A different event recorded for a list containing it calls for a correction.
  Verdicts and best-effort warnings are unchanged.

**A row whose own cells disagree about the sign is warned about (RM811).** `validate` and `compile` warn, in both modes and
never as an error, when one row states opposite signs: `state` against `direction` (`state_direction_disagree`), or `clin_sig`
against `state`, `direction` or an affirmative `pathogenic` or `benign` flag (`clin_sig_opposite_sign`). Examples give CSV line numbers, including the header. Only cells stated on
both sides are compared; `neutral`, `unknown`, `contested` and an empty cell take no part. The second can be true, a variant
pathogenic for one trait and protective against another, and its message says so. Nothing is filled or changed: a module that
compiled before compiles to the same bytes and digests, with the warning added to its summary.

### Corrected derivations

**Manifest literature coverage (RM818).** A module whose `literature.csv` predates 0.17
publishes a coverage of zero checked quotes when recompiled before one online literature run.
Run `just-dna-enricher literature SPEC_DIR` with full text enabled (the default), then
recompile for the full figure the retrieved texts settle. Published artifacts stay as they
were until recompiled. Coverage alone changes only the manifest. The two new columns in
`literature.parquet` change `artifact.digest` on recompilation without changing `content_signature`.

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

**Signed zero in derived rows (RM792).** Recompiling a table holding `-0.0` can change its
derived sidecar signature and `artifact.digest`. This affects frequencies, gene metrics,
GWAS effects, expression effects, locus-to-gene scores, colocalisations and LD pairs.
Refresh cached signatures on recompilation. This correction leaves `content_signature` alone.

## 2. Per-consumer check / change lists

None yet.

## 3. Known issues

**Mirrored indels (RM674, placed in 0.19).** INTEGRATION_0_16 § 3's item stands: at a mirrored
indel site, a homozygous longer insertion can be filled on the deletion's locus.

**The download deadline was not measured on Europe PMC's archive route (RM822).** An article's
downloads share one deadline, `supplement_seconds` (300 s). It was measured on PMC's store,
where the slowest article took 8.9 s. Europe PMC's archive, asked for when the store lacks a
file, was timed once on a night the route was failing: of 20 articles, 12 archives arrived
(the slowest in 116.7 s), 6 got no answer and 2 were still arriving at 10 minutes. An article
out of time stays open: its unmatched quotes are unchecked, never absent. A longer deadline
would not have settled those two.
