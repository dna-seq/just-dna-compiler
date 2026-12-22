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

### New members of sets that only the enricher holds

A program that branches on one of these meets a value it did not know. No manifest carries them, so no reader refuses a file.

| Set | New member | What it was before |
| --- | --- | --- |
| `PRS_SUPPLEMENT_GROUP_KINDS` | `drafted`, `stub`, `refused`, `dropped`, `note` | Only the group names were available on the result. |

### Corrected derivations

A re-derive or a re-run writes another value where 0.12 wrote one we no longer stand behind (Principle 3).

### Built surfaces a consumer calls

Each item of the row, as it merged into the `0.13` branch.

- **RM606's minor half: `GwasResult.unanswered: list[str]`** (a new field with a default on a dataclass, so code
  that builds or reads a `GwasResult` keeps working). It lists the rsIDs whose GWAS Catalog pages still timed out after
  retries: no row from their partial pages, and never in `missing`, which stays the Catalog's empty answer. 0.12.1
  already warned with these rsIDs and counted them in the CLI; 0.13 puts them on the result, as
  `FrequencyResult.unanswered` does for frequencies. It also appears in `dataclasses.asdict(result)`, so a consumer that
  serialises the result whole gains one key.
- **RM613 (S227)** adds `EnrichmentResult.own_verification_records: list[VerificationRecord]`.
  It also appears in `dataclasses.asdict(result)`. A host such as just-dna-registry compares each whole
  record in the written `verification.json` with this list. An equal record is the host's own. Every
  other record came from the upload, including an earlier answer where the list shows the host's skip.
  The field defaults to an empty list. Direct callers of `record_verification` can supply an empty list
  as `own_records=` and still receive the merged document as the return value. The merge and the
  published format are unchanged.
- **RM611 (S225)** adds `SupplementDraftResult.report: DraftReport | None` for `model_terms.csv`.
  It defaults to `None` and stays so when no term reaches the append. Alongside the terms added,
  `lines()` and the CLI print `already_present: N`, `differs: N` and `invalid: N` for nonzero counts.
  The `differs` line includes bounded examples of matched rows with the cells and both values.
  The supplement drafter compares filled cells by canonical key and leaves existing rows unchanged.
- **RM615 (S228)** adds `SupplementDraftResult.group_kinds: dict[str, str]`, empty by default.
  Look up each name from `groups` here for its kind in `PRS_SUPPLEMENT_GROUP_KINDS`.
  Count `drafted` and `stub` together for terms offered to the append. A `note` repeats a drafted
  term. Both new result fields also appear in `dataclasses.asdict`.

### Planned surfaces a consumer calls

These come from the row's own sizing and are plans, not built behaviour. Each entry is replaced by its built
section when its item merges.

- **RM616's minor half** (S229): every injected `client` gets a typed protocol, and a guard checks that no pass reads
  a private name off one. A stand-in client, such as just-module-creator's, must meet the protocol. The GWAS client
  also gets a public page counter.
- **RM610** (S224): a `plan_only` path for `enrich_expression`.
- **RM612's minor half** (S226): a public `verify_lanes`, which the command itself calls.
- **RM545 part 1**: CURIE and DOI cells are hashed in their key form. This is a declared correction, and some
  reference signatures move.
- **RM604**: a carrier column on `studies.parquet`, which moves `artifact.digest` on every module that carries studies.
