# Integrating 0.13 — what changed against the 0.12 surfaces

**Draft.** Reopened on the `0.13` branch on 2026-12-21, after the 0.12.0 re-cut (D22) shipped everything the branch
had built. It grows as each item of 0.13's row merges, and it is complete when the last one does, before the first
review round (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6). It is written in the shape of
[INTEGRATION_0_12.md](INTEGRATION_0_12.md), for the same four consumers: **just-dna-registry**, **just-dna-lite**,
**just-dna-pipelines** (inside just-dna-lite) and **just-module-creator**.

**What 0.13 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_13.md](ROADMAP_0_13.md). Its row is being built; each item's section below says what merged. 0.12's patches are already in it: the branch
holds `main`.

**It runs the consumers' preview** (D25, decided by the pm on 2026-12-21). A fix minor normally skips the preview, but
this one changes surfaces that two consumers call. Once this note is complete, the correspondence seat sends it at a
named commit of this branch. What the consumers report goes to the pm's triage until the cut. At the cut this note
gains a section, "What changed since the preview".

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.12.0 by `schema/tests/test_old_reader_breaks.py`, so it lists
every new closed member of `just-dna-format` and nothing else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM593) | `haplotype_site_without_ref` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM601) | `symbolic_deletion_spellable` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM605) | `study_effect_units_disagree` |

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |

### Corrected derivations

A re-derive or a re-run writes another value where 0.12 wrote one we no longer stand behind (Principle 3).

**RM601, coordinate-only haplotypes.** Run `enrich --rederive` on modules with coordinate-only
haplotype sites, supplying the reference sequence for indels, then recompile. Where the site
has a `ref` and the authored branch answers, `resolution.csv` gains the sorted non-reference
alleles, their available IDs and a `left_aligned` verdict when decidable. In `haplotypes.parquet`
`vrs_id` can move from null to the IDs parallel to `alts`. The resolution signature and artifact
digest can change. The authored rows and `content_signature` stay the same.
The membership check skips these copied alleles. Reverse replaces the source with `reversed`,
so a site-only row without an rsID or authority also withholds after reverse, even if a person
originally supplied its ALTs.

**RM605, study effect units.** Recompile modules whose supporting studies state units that differ
only in whitespace. In `weights.parquet`, `effect_unit` moves from null to the first stated spelling
in study order. This changes `artifact.digest` and leaves `content_signature` unchanged. The cut
will declare this correction in the derivation record for `needs_upgrade`. Differences in case
still leave the unit null. Upgrade format before reading a manifest with `study_effect_units_disagree`.

### Built surfaces a consumer calls

Each item of the row, as it merged into the `0.13` branch.

- **RM606's minor half: `GwasResult.unanswered: list[str]`** (a new field with a default on a dataclass, so code
  that builds or reads a `GwasResult` keeps working). It lists the rsIDs whose GWAS Catalog pages still timed out after
  retries: no row from their partial pages, and never in `missing`, which stays the Catalog's empty answer. 0.12.1
  already warned with these rsIDs and counted them in the CLI; 0.13 puts them on the result, as
  `FrequencyResult.unanswered` does for frequencies. It also appears in `dataclasses.asdict(result)`, so a consumer that
  serialises the result whole gains one key.
- **RM593** adds `haplotype_site_without_ref` to `warnings_summary`. Upgrade `just-dna-format` before
  reading a manifest that carries it. After positional fill, `validate` and `compile` warn once per
  gene and reason when an omitted site has no reference base in the artifact. The line gives the
  site total and the count of haplotypes omitting each example. Strict mode still compiles.
  `PositionalFill.ref_gaps` records the reason by input row. The joinability phrase stays unchanged.
- **RM601** adds the actionable enricher warning `symbolic_deletion_spellable`. Its examples
  spell precise deletions at their authored anchors. A consumer checking codes against the
  closed set needs the 0.13 format vocabulary. A symbolic allele still has no VRS ID.

### Planned surfaces a consumer calls

These come from the row's own sizing and are plans, not built behaviour. Each entry is replaced by its built
section when its item merges.

- **RM616's minor half** (S229): every injected `client` gets a typed protocol, and a guard checks that no pass reads
  a private name off one. A stand-in client, such as just-module-creator's, must meet the protocol. The GWAS client
  also gets a public page counter.
- **RM613** (S227): `EnrichmentResult` returns the verification records the run itself wrote, so that a host such as
  just-dna-registry can tell them from an upload's records.
- **RM610** (S224): a `plan_only` path for `enrich_expression`.
- **RM611** (S225) and **RM615** (S228): the supplement drafter reports what it matched, refused and found differing.
  Each supplement group's kind (`drafted`, `stub`, `refused`, `dropped`, `note`) is recorded where the group is
  written, and the counts are derived from it.
- **RM612's minor half** (S226): a public `verify_lanes`, which the command itself calls.
- **RM545 part 1**: CURIE and DOI cells are hashed in their key form. This is a declared correction, and some
  reference signatures move.
- **RM604**: a carrier column on `studies.parquet`, which moves `artifact.digest` on every module that carries studies.
