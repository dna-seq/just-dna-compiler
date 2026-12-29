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

None yet.

`VALID_ERROR_CODES` stays out of this table, by the pm's ruling of 2026-12-24: no manifest, spec or verification field binds
it. Its members are in [COMPILER.md § Error codes](COMPILER.md#error-codes-014-rm378).

### New public names and fields

None yet.

### Behaviour changes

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

None yet.

## 3. Known issues

INTEGRATION_0_15 § 3's two 0.16 items (RM748, RM750) stand until they merge.
