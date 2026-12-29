# Integrating 0.16 — what changed against the 0.15 surfaces

**A preview, in progress.** Opened with the `0.16` branch on 2026-12-29, the day 0.15.3 was published. It grows as each item
merges (DECISIONS D25, RELEASE_CYCLE.md § Minors, step 6) and is complete only at the 0.16 cut; until then a section here can
still change. It is written in the shape of [INTEGRATION_0_15.md](INTEGRATION_0_15.md), for the consumers named there.

**What 0.16 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
[ROADMAP_0_16.md](ROADMAP_0_16.md). Everything 0.15 changed, its patches included, is in
[INTEGRATION_0_15.md](INTEGRATION_0_15.md) and is not repeated here.

**Versions on the branch.** All three packages stay at 0.15.3 until one needs a surface of another's that no published
version carries; the cut moves all three by one number.

## 1. The surface delta

### Old-reader breaks

The table is checked against the closed vocabularies of 0.15.0 (the `v0.15.0` tag) by
`schema/tests/test_old_reader_breaks.py`, so it lists every new closed member of `just-dna-format`.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM764) | `logo_magic_mismatch` |
| `VALID_WARNING_CODES` (field binding `warning_code`, RM741) | `derived_rows_of_another_species` |

Readers that validate `compilation.warnings_summary` against the closed codes need the 0.16
vocabulary before reading a manifest that carries either code.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

Two other changes matter to readers outside that field-bound vocabulary check.

| Reader | New input | Upgrade |
| --- | --- | --- |
| Identity score consumers (RM757) | One `covariate=constant` row beside local locus terms | Use `just-prs>=0.12.9`. Version 0.12.8 and earlier refuse the entire module. The 0.15 compiler refuses the spec. |
| Compiler result consumers (RM768) | `logo_unreadable` in `VALID_ERROR_CODES` | Accept the new refusal in `errors_summary`. It never appears in a manifest. |

### New public names and fields

`just_dna_format.manifest.IMAGE_MAGIC` maps logo extensions to their leading bytes (RM764).
`just_dna_compiler.compiler.LOG_IMAGE_MAGIC` still names the same dictionary.

Format adds `spelling.module_taxon(species, genome_build)` (RM742), which returns the stated NCBI
taxon, the exact assembly's taxon when unstated, or `None`. Keep using `manifest.module_species`
for a compiled artifact, since it also handles the legacy human default. `spelling.SOURCE_TAXA` and
`spelling.source_taxa(source, *, placement_build=None)` describe derived source coverage (RM741).

### Behaviour changes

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

### Corrected derivations

None yet.

## 2. Per-consumer check / change lists

- Manifest readers should upgrade format before reading the new warning code (RM741).
  Publishers should check the species and remove stale human rows before distributing an animal module.
- Enricher callers should handle `SpeciesDeclarationError` for contradictory declarations (RM742)
  and `SpeciesMismatch` on direct HLA checks outside human coverage (RM743).

## 3. Known issues

INTEGRATION_0_15 § 3's two 0.16 items (RM748, RM750) stand until they merge.
