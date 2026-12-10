# Integrating 0.12 — what changed against the 0.11 surfaces

**Draft.** Opened on the `0.12` branch when RM515 landed the minor's first old-reader break (2026-12-10); the rest of
the note is written at the cut, in the shape of [INTEGRATION_0_11.md](INTEGRATION_0_11.md), for the same four
consumers: **just-dna-registry**, **just-dna-lite**, **just-dna-pipelines** (inside just-dna-lite) and
**just-module-creator**.

**What 0.12 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
ROADMAP_0_12.md: RM489, RM495, RM514 to RM517.

## 1. The surface delta

### Old-reader breaks

A 0.11 manifest reader refuses the new key in `compilation.warnings_summary`. The table is checked against the
vocabularies at `v0.11.0` by `schema/tests/test_old_reader_breaks.py`, so it lists every new closed member and nothing
else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_served_without_placement` |

### Still to write at the cut

- RM517's correction to `panel_provenance.genes_unmatched`: a 0.11 compiler warns `panel_unmatched_has_rows` once on
  a block written under the new rule.
- The rest of § 1 item by item, the upgrade order, the per-consumer lists and the known issues 0.12 ships with.
