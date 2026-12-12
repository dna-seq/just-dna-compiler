# Integrating 0.12 — what changed against the 0.11 surfaces

**Draft.** Opened on the `0.12` branch when RM515 landed the minor's first old-reader break (2026-12-10); the rest of
the note is written at the cut, in the shape of [INTEGRATION_0_11.md](INTEGRATION_0_11.md), for the same four
consumers: **just-dna-registry**, **just-dna-lite**, **just-dna-pipelines** (inside just-dna-lite) and
**just-module-creator**.

**What 0.12 is.** An even minor (features and the maintainer's decisions, RELEASE_CYCLE.md § Tic/tac), scoped in
ROADMAP_0_12.md: RM489, RM495, RM514 to RM517, and RM519, which joined it.

## 1. The surface delta

### Old-reader breaks

A 0.11 manifest reader refuses the new key in `compilation.warnings_summary`. The table is checked against the
vocabularies at `v0.11.0` by `schema/tests/test_old_reader_breaks.py`, so it lists every new closed member and nothing
else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_served_without_placement` |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_currency_disagrees` |

### RM515: an rsID dbSNP serves without a placement is judged against the history snapshot

- When eutils serves an rsID with no GRCh38 placement, the currency check reads the installed `dbsnp_history`
  snapshot. An id the snapshot lists unsupported is `withdrawn`, online and offline alike (rs2152382691 under
  build 157 writes the same resolution row in both modes). An id it does not list stays live and carries the new
  warning code `rsid_served_without_placement`, the first of the two old-reader breaks above.
- `lookup_variant` reads the history snapshot offline too, and records it in the hint's `checked` and `snapshots`
  as `dbsnp_history`. Online, when eutils serves the id without a placement and the snapshot judges it differently,
  the hint's `rsid_status` stays `None` (withheld, where 0.11 always set eutils' answer) and a warning names both
  answers. Agreeing answers set the snapshot's status. The offline info line now reads "offline: live dbSNP currency and
  frequencies were not checked"; a consumer matching the 0.11 wording ("offline: rsID currency and frequencies
  were not checked") sees the new one.
- `lookup_variant` takes `dbsnp_history_cache: Path | None = None`, with the meaning RM514 gives it below.

### RM515 review round 1 — offline withdrawal over an Ensembl placement

Offline `enrich` now writes `withdrawn` when the dbSNP history lane lists an rsID as unsupported,
even when the Ensembl snapshot places it. After re-derivation, validate and compile refuse that
module offline as they already did online. A live dbSNP placement supersedes the archive and
produces the carried warning `rsid_currency_disagrees`.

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

### RM495 step 3: `draft-panel` leaves a submitter's assertion-method citation out of `studies.csv`

Built on the default of 0.12's one interview question (leave the citation out, rather than keep it marked), which
was still open when it landed. No schema moves and no authored column is added.

- A (variation, PMID) the citations table marks `only` drafts no `studies.csv` row. `partly`, `never` and an
  unanswered role are drafted as before, ranked by RM494's breadth order, and the `--max-citations` cap counts the
  kept citations only. A re-draft never removes a row an earlier draft wrote on such a citation.
- New draft warnings: the method citations left out (links and distinct PMIDs); every panel variant with no
  `studies.csv` row after the run, by reason (every link a method citation; ClinVar links no PMID; links kept that
  wrote no row); and, where roles are missing, the citations kept unjudged, with the rebuild command when the table
  carries no roles at all. **The hub's ClinVar snapshot carries no roles until the lane is rebuilt with the VCV XML
  and published**, so until then a draft from it writes the same rows as 0.11, with the "kept unjudged" line
  and the no-study finding beside them.
- **The rebuilt hub snapshot, `clinvar_2026-12-08`**, carries the roles (NCBI's weekly 20261208 VCF, `var_citations.txt`
  and VCV XML). Its `release.json` names `builder_version` 0.11.0 because it was built from the `0.12` branch at
  187b021d, before the cut bumped the versions; 0.11.0 cannot build the `assertion_method` column. No reader gates on
  that field, the record is left as built, and the next rebuild stamps the right version.
- A consumer that counted or matched `draft-panel`'s warnings sees the new lines.

### RM517: `panel_provenance.genes_unmatched` counts only the rows under the block's significance (a corrected derivation)

- A requested gene now leaves the list only for a `variants.csv` row whose effective `clin_sig` (the cell, else the
  legacy booleans) is under the block's `significance`. A row with no effective significance decides nothing; an
  empty `significance` admits every row, as before. The list is written at draft time, so a recompile moves
  nothing: a block changes only when `draft-panel` runs again.
- The compiler's `panel_unmatched_has_rows` applies the same test and names the significance it read. Its code and
  the catalogued fragment "already appear in variants.csv" are unchanged; the significance follows the fragment.
- **A 0.11 compiler reading a block drafted under the new rule** warns `panel_unmatched_has_rows` once for a gene whose
  only rows are off the predicate (a plain warning, never a refusal, `strict` included). Compile with 0.12 to clear it.
- New format name: `just_dna_format.derive.under_panel_significance(effective, significance)`, which both tiers call.

### RM514: a host names the dbSNP history snapshot it supplies

- `enrich(..., dbsnp_history_cache: Path | None = None)` and the CLI's `just-dna-enricher enrich
  --dbsnp-history-cache DIR`. A path given is the only directory searched; `None` keeps 0.11's search
  (`JUST_DNA_DBSNP_HISTORY_CACHE`, then the lane under the cache base).
- A given directory that holds no snapshot is an unreachable source, never an empty answer: a `--rederive` keeps the
  recorded rows of the rsIDs it would have asked about (`@rederive-never-shortens`).

### RM519: `resolution.csv` credits dbSNP's history lane with a licence row

No behaviour moves; the registry now says what the code did.

- `DerivedProducer.release_lanes` for `resolution.csv` names `(dbsnp, dbsnp_history)`, and RM515's stopgap entry in
  `LANES_READ_WITHOUT_A_LICENCE_ROW` is gone. A row the lane placed, or a placed merge, writes the `dbsnp` row in
  `sources.csv` with the lane's release; a status cell alone writes none.
- `authority` gains the member `dbsnp` (an open vocabulary, so no old-reader break): a row a live dbSNP placement
  wrote over the history lane's withdrawal (review round 1, O1), `source=dbsnp`, its release withheld because the
  `esummary` record names no dbSNP build. A consumer that branches on `authority` sees one new value.

### RM516: the GRCh38 RefSeq accession map is in the format package

- `just_dna_format.vrs.REFSEQ_GRCh38`: a versioned RefSeq primary accession (`NC_000001.11`, …, `NC_012920.1`) to its
  chromosome. A host accepting the contig names the enricher's FASTA reader accepts no longer needs the enricher;
  the enricher's private `_refseq` now imports the table from there.

### RM489: Ensembl variants in a GRCh38 window

- New in `just_dna_enricher.resolver`: `variants_in_region(reference, chrom, start, end, *, limit=10_000) ->
  RegionVariants`, reading an inclusive 1-based window from a local Ensembl reference (no network). Each
  `RegionVariant` (`id`, `chrom`, `start`, `ref`, `alt`) is one nucleotide ALT in its trimmed spelling, kept when its
  trimmed start falls in the window, including records stored upstream of it. Rows come ordered by start, id, ALT,
  then ref; `RegionVariants.truncated` says whether the window holds more than `limit`.
- Bad bounds raise `ValueError`; an unreadable reference raises `EnsemblReferenceUnavailable`.

### Review round 1, C1

- `EnrichmentResult.clin_sig_comparison` and the CLI distinguish `compared`, `no_record` and `not_asked`. The last is the length of `ClinSigComparison.not_asked_reasons`, a default-empty list of (variant key, reason) pairs on the in-memory result.
- `ClinicalAssertionResult.not_asked` (default empty) lists the `variant_key`s the clinical-assertion pass could not ask ClinVar about (RM518's unreadable leftmost spelling), apart from `missing` and `covered`.
- `clinical_significance` in `verification.json`: `subjects` still counts compared values, as in 0.11. A run whose authored values were all withheld (none asked) now writes an `unsupported` skip with its reasons, so the merge keeps an earlier record's finding; before, it wrote an empty `ran` that replaced it. A module with no authored `clin_sig` writes the same record as before (RM527 asks whether that should be a skip).
- Concordance counts subjects asked by at least one leg. A contested subject withheld by ClinVar has an `unchecked` ClinVar call. `clin_sig_concordance(..., clinvar_unusable=True)` carries a failed lookup forward without querying the snapshot again.
- New format name: `just_dna_format.snapshot.release_block(release, name)`, the reader of a block a second half wrote into `release.json`.
- `draft-panel` checks `release.json`’s `citations.vcv_xml_sha256` for unjudged links. A recorded digest means the XML left the links without a role. Rebuild advice requires a readable release with no XML digest and a selection without roles.

### Still to write at the cut

- § 1 holds every scoped item (RM489, RM495, RM514 to RM517, RM519) and review round 1's O1 and C1; round 2's blockers, if any, join it as they land.
- The upgrade order, what a recompile and a re-derive move, the per-consumer lists and the known issues 0.12 ships with.
