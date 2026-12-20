# Integrating 0.13 — what changed against the 0.12 surfaces

**Draft.** Opened with the `0.13` branch (2026-12-16); the rest of the note is written at the cut, in the shape of
[INTEGRATION_0_12.md](INTEGRATION_0_12.md), for the same four consumers: **just-dna-registry**, **just-dna-lite**,
**just-dna-pipelines** (inside just-dna-lite) and **just-module-creator**.

**What 0.13 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_13.md](ROADMAP_0_13.md).

## 1. The surface delta

- **RM509.** `locations.resolve_*_reference` and every other `LaneResolver` now raise `LaneInspectionError` (an `OSError`) when inspection fails, where they logged and returned `None`. Call the resolver directly (`.inspect` is gone) and catch `LaneInspectionError` before `OSError` if you relied on `None` there.
- **RM589.** If you match messages, a failed inspection now includes `could not inspect snapshot at <path>: <OS error>`.
  In concordance, `no PubMind snapshot was provisioned` becomes `PubMind snapshot inspection failed`,
  and `no ClinVar snapshot was provisioned, or the one present would not answer` becomes
  `ClinVar snapshot inspection failed`. The other ClinVar cases now say `no ClinVar snapshot was provisioned`
  or `the ClinVar snapshot is present and would not answer`. The `published_refutation` detail changes from
  `a CIViC snapshot was located but could not be read` to `CIViC snapshot inspection failed`.
  In `assertions`, `skipped: no ClinVar snapshot reachable (provision one with` becomes
  `skipped: fix access to the ClinVar snapshot` for inspection errors and
  `skipped: ClinVar reference at <path> is present but not usable` for a failed read.
  The `enrich` summary changes from `clin_sig cross-check not run: the ClinVar snapshot is present but not queryable`
  to `clin_sig cross-check not run: ClinVar snapshot inspection failed` on inspection errors.
- **RM521.** Catch `ClinVarReferenceUnavailable` for a failed citation lookup, before any
  broader `ClinVarReferenceError` handler. The drafter warns once and keeps the variants.
- **RM522.** Readers that required URL strings in the `release.json` citations block must
  accept null for either `source_url` or `vcv_xml_url`. Use the corresponding SHA-256 to
  identify a local input.
  A caller of `clinvar_build.build_citations` that downloaded its inputs itself now passes
  `source_url` and `vcv_xml_url`: both default to `None` (they defaulted to ClinVar's two URLs),
  so a call that names neither records a local input.
- **RM575.** Read `ClinVarDraftResult.withheld` by `CLINVAR_WITHHELD_REASONS`. An empty
  mapping means no counts. Without role information the method-only count is `None`.
  `unjudged_links` counts links of unknown role before the cap and PMID check.
- **RM541.** Operators can run `just-dna-enricher cache verify [--only LANE]...` to check payload
  integrity. It exits 1 for a differing or missing file. Add `--repair` to move damaged files
  aside, then run the indicated pull to restore them.
- **RM523.** Pass `sequences=` to `enrich_clinical_assertions`, `compare_clin_sig` and
  `verify_clin_sig` to use the same reference as `enrich` for shifted indels. The CLI accepts
  `assertions --offline --sequence-uri fasta+file:///abs/path.fa`. Omitting the source keeps
  each entry point's previous lookup.
- **RM528.** For an rsID listed as unsupported, `lookup_variant` now gives the placement
  a fresh `enrich` run selects. Read `VariantHint.source` or the coordinate offer's source for
  the winning link. A live dbSNP placement carries `dbsnp`, a snapshot placement from Ensembl
  or dbSNP history carries `cache`, and a ClinVar placement carries `clinvar`.
- **RM529.** Check `RsidStatus.live_asked is False` to detect history answers returned by
  `check_rsids` during an eutils outage. `True` means the live batch answered and `None` means
  there was no live batch. Incomplete history coverage during an outage still raises
  `IdentifierUnavailable`.

- **RM558.** Read an obsolete trait's candidate successors from `TraitStatus.consider` (a list of
  CURIEs, empty when the record names none). Never treat them as `replaced_by`: OBO's `consider` names
  terms to review, and several may be listed.
- **RM563.** An `enrich` run that rewrites `clin_sig_authority_calls.csv` now logs one warning when
  the rewrite drops rows of authorities the concordance pass does not consult, counted per authority.
  A tool that keeps such a row by hand moves it to an `overrides.csv` row against
  `clin_sig_concordance.csv`. The warning has no code, so no manifest changes.

### Reverse

**RM507.** Recompile to retain snapshot and dbSNP history misses in
`compilation.resolution_misses`. An older format reader ignores this optional key.
The manifest sits outside the Merkle root, so every module keeps its parquets and
`artifact.digest`, including a module with a miss.

**RM531.** A library caller can read `just_dna_compiler.compiler.reverse_loss_notice` before
reversing an artifact. It returns the finished verification warning or `None` for a missing
manifest or verification block. Pass the destination to name it in the remedy. An unreadable
manifest raises. `reverse_module` keeps its path return.

### Old-reader breaks

The table is checked against the closed vocabularies of 0.12.0 by `schema/tests/test_old_reader_breaks.py`, so it lists
every new closed member of `just-dna-format` and nothing else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM539) | `variant_without_study` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM557) | `population_without_ancestry` |

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `VALID_RECOVERY_OUTCOME` (RM559) | `place_unknown` | `none` |

A program that treats an unknown outcome as `none` reads a wrong contig as an absence.

### Compiler warnings

- **RM511.** A consumer displaying the candidates for `rsid_ambiguous` or `rsid_ambiguous_one_variant`
  can read them from the enricher's `resolution.csv` in `rsid_alternates`. Both warning texts now point
  there on every lap.
- **RM512.** Validation and compilation also issue `rsid_ambiguous` for a pick cited only by positional
  tables or study proxies. Both modes warn, naming the tables and counting the rows. From 1.0, strict
  refuses the pick. A position-authored duplicate label for one known allele gets `rsid_ambiguous_one_variant`.
- **RM588.** An `update` override on a `resolution.csv` miss the manifest carries (`compilation.resolution_misses`,
  RM507) no longer gets `overlay_update_target_unreachable`: reverse restores that row, so an artifact does carry
  it. Where the row is absent the update now reads `overlay_update_unmatched`, the short-table finding. A miss on
  another build, or of a subject the module does not carry, is still unreachable.
- **RM513.** `rsid_genotype_reads_as_two_events` at a mixed-fill mirrored site is longer: after the per-genotype
  list it names each genotype still filled on both events, why, and the remedy. The pinned phrases are unchanged,
  so a consumer matching on them needs nothing; one comparing the whole sentence sees it move.
- **RM557.** In both modes, `population_without_ancestry` counts `studies.csv` rows with
  `population` text and no `ancestry` code. Expect one warning per affected module in
  `warnings_summary`. The message gives the row count and up to three examples.
- **RM584.** The strict refusal keeps its head through “A partial artifact would not be
  byte-reproducible;” and its code `unresolved_positions`. Consumers quoting “inject a complete
  Ensembl reference (ensembl_cache=) or compile without strict.” verbatim must update the blocking
  line in the authoring tool and the registry's error list. Match “have unresolved genomic positions
  after resolution” and display the full message. It now says “drop --no-resolve”, “the resolution
  table is not read for this build” (author coordinates), “no resolution.csv was supplied. For GRCh38,
  run just-dna-enricher enrich on the module.” or “the deprecated Ensembl reference supplied no position
  for these rows.” Several can apply. “no row for the key in resolution.csv” gives the four possible
  causes and says “Run just-dna-enricher enrich --strict, which refuses with the reason.” The snapshot
  and history clauses stay. Other entries can say “resolution.csv records not_found”, “only on another
  build” or “incomplete coordinate”. A rejected placement points to “see the refusal above”, distinct
  from “authored coordinate rows already claim every matching event”. All end with “Compiling without
  strict publishes these rows unplaced. That is an author's choice, not a fix.”

### Corrected derivations

A re-derive or a re-run writes another value where 0.12 wrote one we no longer stand behind (Principle 3).

- **RM506.** Re-derive `resolution.csv` with the Ensembl and dbSNP history snapshots. When
  Ensembl places none of a merged rsID's final targets and dbSNP withdrew a target, enrichment
  marks the authored rsID `withdrawn` and uses the target's archived GRCh38 placement. Without
  a placement the row stays `not_found` and both compile modes refuse it.

- **RM527.** Expect `clinical_significance.skipped` to read `nothing_to_check` when no
  effective clinical claim is in scope. Regenerating the check or replacing a different
  skip changes the `verification.json` bytes once and recomputes the signature and nonce. Re-enriching
  unchanged authored bytes preserves a previous `ran`, even one with zero subjects.
  A real lookup with only answered absences still records `ran` with zero subjects.

- **RM586.** This supersedes RM527's rule for a previous empty run. Re-enriching unchanged
  authored bytes changes `verification.json` once when `nothing_to_check` replaces a
  `ran` with zero subjects and zero findings. The writer recomputes the signature and nonce.
  This applies to every check. Other skips preserve the earlier run.

- **RM556.** Re-run `litvar coverage` on a module with coordinate-keyed loci. Each newly
  identified rsID that LitVar answers increases the `literature_coverage` record's `subjects`.
  An rsID already asked counts once. The detail reports any coordinate loci still lacking an
  rsID, and a module with only such loci now records the `unsupported` skip.

- **RM536.** Recompile with the existing `resolution.csv` to place pharm variants, haplotype
  definitions and score terms whose allele fits a mirrored insertion and deletion when the
  second source identifies a single remaining locus. Each row that gains a coordinate increases
  `compilation.positional_rows_placed`. The warning names the filled and omitted spellings.
