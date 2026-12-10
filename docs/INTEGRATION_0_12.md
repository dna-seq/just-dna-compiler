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

### RM495 step 2: ClinVar's citations table says which links are a submitter's assertion method

No old-reader break: everything below is a parquet column, keys inside a block `SnapshotRelease` does not type (its
`extra="allow"` carries them), and new enricher names.

- **`citations.parquet`** (the `clinvar` lane's `citations/` sidecar) gains a nullable String column
  `assertion_method`: per (variation, PMID), `only` when every PubMed occurrence of that PMID in the variation's VCV
  record sits in an SCV's assertion-method attribute set, `never` when none does, `partly` when some do, and null when
  the XML was not read or does not hold the pair. Row set, row order and the other two columns are unchanged. A table
  built before 0.12, the hub's snapshot among them, has no such column; the reader answers every role `None` there.
- **`release.json`'s `citations` block** gains `vcv_xml_url`, `vcv_xml_sha256`, `vcv_xml_release_date` and
  `assertion_method_counts` (`only`, `partly`, `never`, `unanswered`). Built without the XML, the three `vcv_xml_*` keys
  are `null` and the counts hold `unanswered` alone.
- **CLI:** `just-dna-enricher clinvar citations` takes `--vcv-xml PATH` or `--download-vcv-xml` (with `--vcv-xml-url`);
  with neither, the column is written null and a yellow line says how to fill it. The lane rebuild fetches the XML as
  a third input (6.1 GB, about an hour's parse) and never publishes it.
- **New names in `just_dna_enricher`:** `clinvar.assertion_method_for`; in `clinvar_build`,
  `read_assertion_method_roles`, `AssertionMethodRoles`, `download_vcv_xml`, `VALID_CLINVAR_ASSERTION_METHOD`,
  `VCV_XML_FILENAME`, `DEFAULT_VCV_XML_URL`; `build_citations` takes `vcv_xml`, `vcv_xml_url` and `vcv_xml_sha256`, and
  `CitationsResult` carries the counts.

### Still to write at the cut

- RM517's correction to `panel_provenance.genes_unmatched`: a 0.11 compiler warns `panel_unmatched_has_rows` once on
  a block written under the new rule.
- The rest of § 1 item by item, the upgrade order, the per-consumer lists and the known issues 0.12 ships with.
