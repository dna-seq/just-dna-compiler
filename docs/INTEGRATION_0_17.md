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

A reader on 0.16 that validates a manifest or a verification document carrying either code in a warnings summary rejects it.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

### New public names and fields

`just_dna_compiler.resolution.mirror_exclusions` returns the indices of whole loci excluded
per rsID. Its `claims` keyword takes all authored rows before deduplication. The optional
`stopped` set collects vetoed rsIDs. The positional preview
`just_dna_compiler.compiler.positional.unplaced_mirrored_genotypes` accepts the same optional
`claims` keyword. Omit it to preview the supplied drug rows alone (RM674, RM785).

### Behaviour changes

**A row whose own cells disagree about the sign is warned about (RM811).** `validate` and `compile` warn, in both modes and
never as an error, when one row states opposite signs: `state` against `direction` (`state_direction_disagree`), or `clin_sig`
against `state`, `direction` or an affirmative `pathogenic` or `benign` flag (`clin_sig_opposite_sign`). Only cells stated on
both sides are compared; `neutral`, `unknown`, `contested` and an empty cell take no part. The second can be true, a variant
pathogenic for one trait and protective against another, and its message says so. Nothing is filled or changed: a module that
compiled before compiles to the same bytes and digests, with the warning added to its summary.

**One direction per rsID at a mirrored indel (RM674, RM785).** When a row gains a longer allele
that only the insertion spells, its siblings can move from the deletion to the insertion, even
across tables. Enrichment and compilation use the whole module's allele statements, including
on a selected `--rederive`. A start limits a vote to its own position. A stated REF never
votes and can veto the choice even without a coordinate. In that case enrichment keeps
placements usable by any sibling and the compiler applies the previous witness rules.
Otherwise a disputed insertion cannot send those rows back to the excluded deletion.

### Corrected derivations

At rs746071566 a recompile can move `AGGAGTCGGAGTC/AGGAGTCGGAGTC` from the deletion to the
whole insertion (RM674, RM785). The filled `ref` and `alts` in weights, drug and haplotype rows
and any VRS identifiers selected from the locus can therefore change, as can `artifact.digest`.
A surviving candidate still has to host the row. An unhosted call can therefore lose a fill.
Score terms retain their authored ALTs. The authored `content_signature` is unchanged.

## 2. Per-consumer check / change lists

None yet.

## 3. Known issues

RM800 from INTEGRATION_0_16 § 3 stands until it merges.
