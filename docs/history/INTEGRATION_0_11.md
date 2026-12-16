# Integrating 0.11 — what changed against the 0.10 surfaces

For the repos that consume this one: **just-dna-registry**, **just-dna-lite**, **just-dna-pipelines** (inside
just-dna-lite) and **just-module-creator**. It answers one question: *given a working 0.10.0 integration, what do I
have to check, and what do I have to change?* § 1 is the surface delta, item by item. § 2 is the upgrade order and
the changes it implies, by surface. § 3 is the same list cut per consumer. § 4 lists the known issues 0.11 ships with.

**What 0.11 is.** An odd minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac): the known issues 0.10 shipped
with (RM472 to RM482), RM469's wider warning-text walk, RM459's proxy gene lookups, RM486's report lines for a
bypassed answer store, RM496's honest half (a body miss no longer settles a quote that may sit in a supplement), and
RM501, a new reference lane of dbSNP's merged and unsupported rsIDs that offline enrichment reads when the Ensembl
snapshot has no record. The cut also includes the patches built on `main` after the 0.10.0 publish
(RM500, RM502 parts 1 to 3, and RM503). RM505 and RM508 handle unreadable Ensembl and ClinVar snapshots.
All three packages move.

**Status: published as 0.11.0 on 2026-12-10** (cut the same day from the branch `0.11`; tag `v0.11.0` on
16c0734f). All three packages are `0.11.0`, every intra-workspace floor is `>=0.11.0`, and no third-party floor
moved. The `dbsnp_history` snapshot is on the hub (`just-dna-seq/dbsnp_history`, `dbsnp_157`).

**Pin the release:**

```toml
dependencies = [
    "just-dna-format>=0.11.0",
    "just-dna-compiler>=0.11.0",
    "just-dna-enricher>=0.11.0",
]
```

**Raise the format floor first.** 0.11 adds a warning code to the closed manifest vocabulary and two optional
fields to models that forbid unknown fields (§ 1.0): a 0.10 reader refuses a `resolution.csv` or `literature.csv`
written by 0.11 that fills them. Any service that reads derived tables moves to format 0.11 before anything it reads
is enriched by 0.11. A manifest reader also needs format 0.11 before reading a module that emits the new code.

**No consumers' preview ran.** It is optional for an odd minor (RELEASE_CYCLE § Minors step 6). Two review rounds
ran on the branch; round 2's blockers are built (d1a10155, 277e1f83), and its known issues are § 4.

[RM_TOC.md](../RM_TOC.md) is the per-item record, and the [CHANGELOG](../CHANGELOG.md)'s 0.11 headings carry every change
in detail; this file says what a consumer does about them.

---

## 1. The surface delta

### 1.0 What a 0.10 reader refuses

### Old-reader breaks

A 0.10 manifest reader refuses the new key in `compilation.warnings_summary`. The table is checked against the vocabularies at
`v0.10.0` by `schema/tests/test_old_reader_breaks.py`, so it lists every new closed member and nothing else.

| Closed vocabulary and field binding | New member |
| --- | --- |
| `VALID_WARNING_CODES` (field binding `warning_code`) | `rsid_ambiguous_one_variant` |

**New fields on models that forbid unknown fields.** A 0.10 format reader refuses a row that fills one of them, as
`extra="forbid"` refuses any column it does not know:

- **`ResolutionRow.dbsnp_history_release`** (RM501): the dbSNP history snapshot read for an Ensembl miss. It is
  outside `resolution_signature`. Only an offline run that reads the new lane fills it, but the compiler carries it
  in the `resolution_loci` struct of every parquet that has one (so reverse restores merge provenance, round 2's
  K1), filled or not: **a recompile moves `artifact.digest` for every module with resolution loci**, while
  `content_signature` and `resolution_signature` hold (§ 1.8).
- **`LiteratureRow.supplementary_files`** (RM496): whether the source reports supplementary files for the article.
  It is outside `literature_signature` and enters `literature.parquet`, so it moves `artifact.digest` where it is
  stated.

A 0.11 reader accepts the rows an early 0.11 build wrote, before round 2 moved the history label out of
`source_release`: a validator rewrites a placed merge of that spelling once, on load.

**Enricher vocabularies a consumer may pin.** Two closed sets in `just-dna-enricher` gain a member. Nothing in the
format validates them, so they break only a consumer that hard-codes the set:

- `caches.LANE_STATES` gains `unreadable` (round 1's (c)): `cache status`, `pull` and `prepare` report a lane
  whose directory the operating system refused to inspect, with the path and the error, and go on with the others.
- `enrich.rederive_words.DRIFT_CASES` gains `lost_placement` (round 2's K3): a re-derivation whose fresh answer has
  no position, where the recorded row had one.

### 1.1 Offline placement of merged and unsupported rsIDs (RM501, S181)

An rsID the Ensembl snapshot does not hold is now asked of a new lane, `dbsnp_history`, built from dbSNP build 157's
`refsnp-merged` and `refsnp-unsupported` archives (the same dbSNP build as the Ensembl snapshot).

- **A merged rsID** keeps its authored spelling. The row records `rsid_status=merged`, the final target in
  `rsid_current`, and the target's coordinates from the Ensembl snapshot; `source_release` names the Ensembl release
  and `dbsnp_history_release` the history snapshot. A merge with several placed targets is `ambiguous` among them,
  under RM502's rules (§ 1.3). A target the snapshot lacks stays `not_found` with that reason.
- **An unsupported rsID** (dbSNP lost every observation behind it) is placed from dbSNP's last GRCh38 record and
  marked `rsid_status=withdrawn`, with `authority=dbsnp`. That is a behaviour change (§ 1.2).
- **Misses name their cause.** An rsID absent from both archives gets its own reason, distinct from a failed lookup.
  Under `strict`, `unresolved_positions` now says "dbSNP may have merged or retired them. Re-derive with the dbSNP
  history snapshot." for misses with no recorded history read, and "dbSNP history was read and supplied no
  placement" for the others, each group with its count and examples (COMPILER.md's catalogue).
- **A damaged or partial snapshot** (a member missing) holds no snapshot: `cache status` says the place is
  `occupied`, `cache prepare` pulls over it, and an offline enrichment treats its misses as could-not-ask, so a
  re-derivation keeps the placements it recorded.
- **Provisioning:** `just-dna-enricher cache pull --only dbsnp_history` from the hub (`just-dna-seq/dbsnp_history`),
  or `JUST_DNA_DBSNP_HISTORY_CACHE` naming a local copy. `dbsnp-history build --source DIR` cuts the lane from local
  archives, checking both archives' published checksums before downloading either, and `dbsnp-history publish`
  uploads a built snapshot (publisher only). NCBI places no restriction on use; `sources.csv` gets a `dbsnp` row
  when a run reads the lane.

### 1.2 Behaviour change: a module citing a dbSNP-unsupported rsID refuses in both modes

`withdrawn` refuses under `best_effort` as well as `strict` (RM207's rule). 0.10 never produced it automatically, so
it fired only where a curator recorded a retraction. From 0.11 an offline enrichment records it for every rsID dbSNP
lists as unsupported, and a module citing one now refuses under `best_effort` too, where 0.10 offline warned on a
`not_found`. The check reads every resolution subject table: `variants.csv`, each positional table's `variant_key`,
and a study's `proxy_rsid` (round 2's D1).

**The remedy is the module's:** drop the rsID and keep the coordinates. The registry's `pathogenic@2.0.0` is the
known case (rs2152382691); its strict sweep refused before, and now refuses for the true reason.

### 1.3 An ambiguous rsID keeps its recorded pick, and strict names the overlay (RM502)

A re-derivation keeps a recorded `ambiguous` candidate rather than re-picking in string order, and otherwise takes
the lowest rs-number. Strict's refusal now names the remedy a sweep can apply: two `update` rows in `overrides.csv`
targeting `resolution.csv` (`field=rsid` to the chosen candidate, `field=status` to `resolved`), or, for an ambiguous
dbSNP merge, keep the authored rsID and record the verified target in `rsid_current` with its placement. The
refusal's pinned phrases are in COMPILER.md. Merge provenance (`dbsnp_history_release`, the Ensembl
`source_release`) survives reverse, so a recompile credits both sources and gives the same remedy.

Strict now accepts a position-authored `variants.csv` row that 0.10 refused when its candidate rsIDs
share one recorded VRS allele. An authored rsID, a different allele ID or an unknown one still follows
the refusal above. Consumers grepping `rsid_ambiguous` should also read `rsid_ambiguous_one_variant`
for these duplicate labels. Both modes publish the new code once across all affected rows.

### 1.4 A body miss settles a quote only when the article has no supplementary files (RM496)

The literature pass records the source's answer in `supplementary_files` and names articles whose supplements it did
not search. `manifest.literature.quotes_checked` now counts hits from either text, and a fulltext miss only when
`supplementary_files` is false.

- **A row written by 0.10 or earlier has a blank flag**, so a 0.11 reader settles only its hits until literature
  enrichment is re-run. An online run back-fills the flag without refetching the article.
- **Manifests compiled before 0.11 may overstate `literature.quotes_checked`.** Re-run literature enrichment, then
  recompile, to publish the corrected denominator.
- **Upgrade the reader (format) before writing the column** (§ 1.0).
- A complete literature pin needs no separate supplement lookup (round 1’s (a)). It can pick up the flag
  from a search for new PMIDs in the same run.
- Europe PMC's `hasSuppl=N` is not trusted as a negative (round 1's (b)): it leaves the flag blank and keeps an
  earlier `true` on re-derivation. Only an authored `false` settles a body miss.

### 1.5 Cache lanes and readers report what they could not inspect

- **An unreadable lane** (round 1's (c)) is `unreadable` in `cache status` with its path and the operating system's
  error; pull and prepare report the failed inspection before provisioning over a copy they could not check. An
  enrich run with HLA names completes when it cannot list the IPD-IMGT/HLA directory, and its verification record
  says why the check was skipped. `draft-panel`, `civic reproduce` and `hint variant` report an unreadable ClinVar,
  CIViC or PubMind table the same way and finish, where they raised.
- **A damaged IPD-IMGT/HLA snapshot** (RM473) is checked against the digests in its `release.json` each time the
  enricher resolves it; `cache status`, `pull` and `prepare` name the file that failed, and `enrich` withholds the
  HLA check with the same reason.
- **A corrupt Ensembl or ClinVar core file** (RM505) no longer ends `enrich` in DuckDB's traceback. The two local
  locus readers, `resolver.lookup_loci` and ClinVar's, raise their lane's new `EnsemblReferenceUnavailable` or
  `ClinVarReferenceUnavailable`, subclasses of `EnsemblReferenceError` and `ClinVarReferenceError` (so of
  `FileNotFoundError`), where they let `duckdb.InvalidInputException` and its kin through. The message names the file
  DuckDB named and the repair: remove it, then `cache pull --only ensembl` (or `clinvar`). A pull alone keeps a
  damaged file of the listed size, and `cache status` does not read data pages. In `enrich` the subjects the failed
  Ensembl read would have placed are could-not-ask: online the next link is asked; offline no row is written, a re-derivation
  keeps the recorded rows, and `strict` refuses them as any unresolved subject. A check-only run records its
  rsID↔coordinate comparison as unrun.
- **ClinVar as the only offline reference** (RM508). If the locus read fails, `enrich` names the
  subjects in the repair warning and reports the unplaced rsIDs in `unreachable_rsids`. A fresh run
  leaves those keys out of `resolution.csv`. A re-derivation preserves their recorded bytes. Strict
  refuses if any key still lacks a placement.

### 1.6 Smaller changes

- **Gene lookups through the registry's proxy** (RM459): folded and joined gene lookups on clinpgx, cpic,
  drug_labels and civic use the proxy when every reply describes the comparison the local reader uses. A reply that
  omits it sends the lookup to Hugging Face, and with Hugging Face off the run says could-not-ask with the reason.
  Whole-cell exact lookups still work with registries older than 0.35.
- **CPIC drafting with a local FASTA** (RM500) includes the failed read’s reason in the
  `reference_unreadable` warning when it cannot spell a notation.
- **The answer store replays anchored Ensembl indels** without a sequence read (RM472); a raw-only 0.10 entry gains
  its anchor on the first successful read.
- **HLA names** are checked in `allele_function.csv`, `haplotypes.csv` and both diplotype members (RM475); the
  verification record lists the tables read, and a name counts once.
- **The genotype-mismatch check reads `conclusion_lay` and `conclusion_concise`** as well as `conclusion` (RM474).
  `conclusion_names_other_genotype` text gains "Register: {field}." at the end; the same slip in two fields gives
  two warnings.
- **One fill warning per mirrored site** (RM481): `rsid_genotype_reads_as_two_events` counts each mirrored position
  under an rsID once, and the sentence gives each genotype's fill (COMPILER.md's catalogue).
- **Report lines a reader may grep:** with the answer store off, `Live lookups (answer store off)` replaces the
  `Answer store … stored=0` lines (RM486).
- **FASTA reads** (RM479, RM480): a FASTA removed mid-run withholds the affected reads with the file and the error
  class, and the identity cache re-hashes a contig when the file's change time or inode moves.
- **Concurrency** (RM476): release probes and FASTA hashes run in parallel, and a busy SQLite transaction is retried
  once before the store turns off.
- **Sidecar permissions** (RM477): `layout.atomic_writer` gives a new file `0o666 & ~umask` and keeps the mode of the
  file it replaces. A sidecar 0.10 wrote is `0600` and stays so; `chmod` it once to share it.
- **Removed:** `just_dna_compiler.resolution.MirroredSettlement`, an unused record of the compiler's internals (C4).
  It is not restored (round 2's D6).
- **Tests only:** the warning-text walk covers every enricher module (RM469); CI fails on a checkout without release
  tags (RM478); the public-name walk checks constants and type aliases (RM482); no enricher test reads the
  developer's cache base unless it says so (RM503).

### 1.7 Names added, documented

The tier references name every public definition added since `v0.10.0`, constants and type aliases included (RM482's
walk). The new lane's are in [ENRICHER.md](../ENRICHER.md).

### 1.8 What a recompile moves

`release_records.RELEASE_RECORDS["0.11.0"]`, measured against compiler 0.10.0 on the 22 reference modules with polars
2.2.0 on both sides, records two axes moving, both additions: `parquet_schema` and `parquet_bytes`, on 20 of the 22.
Every placement struct (`resolution_loci` in haplotypes, heteroplasmy, pharm_variants and weights, `proxy_loci` in
studies) gains `dbsnp_history_release` (RM501, § 1.0), null where the history lane placed nothing, and
`literature.parquet` gains `supplementary_files` (RM496, § 1.4), null on every row a 0.10 enrichment wrote. No
`content_signature`, manifest field or warning moves. So a recompile under 0.11 moves `artifact.digest` and adds those
columns while the content a 0.10 artifact published stays the same; `needs_recompile(stamp, "0.11.0")` names the four
declarations. A module that hits one of 0.11's new refusals (§ 1.2, § 1.3) moves because it now refuses, not because a
recompile changed it.

For derived tables, `needs_rederive("0.10.0", "0.11.0", table)` answers `True` for `resolution.csv` (RM501's offline
history placements and withdrawals, RM502's lowest-number pick, RM508's false cache misses), `sources.csv` (a placed
merge credits dbSNP, and an RM508 miss could have credited Ensembl) and `literature.csv` (RM496’s new column,
which an online run fills without refetching). It answers `False` for the rest.
RM472, RM459 and RM505 answer lookups 0.10 withheld or failed on, which a plain run fills; nothing 0.10 wrote through
them is wrong. For a cache `not_found` recorded during a ClinVar-only read failure, repair the snapshot
and run `enrich --offline --rederive` so the recorded answer and its source credit are checked again.

---

## 2. What to change

### Upgrade order

1. **Format first, everywhere a derived table is read** (§ 1.0): raise `just-dna-format>=0.11.0` in every reader
   before any 0.11-enriched `resolution.csv` or `literature.csv` reaches it.
2. **Then the compiler and the enricher**, all on `>=0.11.0`.
3. **`uv lock`**, regenerated, committed with the floors.
4. **Ask both release questions for what you hold**: `needs_recompile(stamp, "0.11.0")` and
   `needs_rederive(from, "0.11.0", table)` (§ 1.8).
5. **Per box that enriches offline:** `cache pull --only dbsnp_history` (§ 1.1).

### Changes, by surface

1. **If you enrich offline:** pull `dbsnp_history`, then re-derive `resolution.csv` where the Ensembl snapshot missed
   rsIDs (§ 1.1). Without the lane, those misses stay as 0.10 left them, and strict says so.
2. **If you sweep published modules under `best_effort`:** a module citing a dbSNP-unsupported rsID now refuses
   (§ 1.2). Drop the rsID and keep the coordinates.
3. **If you settle ambiguous rsIDs:** use the overlay rows strict's refusal names (§ 1.3), not an edit to the derived
   table.
4. **If you show `literature.quotes_checked`:** re-run literature enrichment and recompile (§ 1.4).
5. **If you hard-code `LANE_STATES` or `DRIFT_CASES`:** add `unreadable` and `lost_placement` (§ 1.0).

---

## 3. Per-consumer check / change lists

Written from this repository's own record of each consumer (the liaison's notes, the consumers' suggestions in
[CONSUMER_SUGGESTIONS_HISTORY.md](../CONSUMER_SUGGESTIONS_HISTORY.md)); no consumer checkout was re-read for this file.

### just-dna-registry (spec storage, catalog, serving)

The consumer RM501 (S181) and RM459 were built for.

**Change**

1. **Raise the format floor on every server first** (§ 1.0): its re-derive writes `resolution.csv` rows a 0.10
   reader refuses once it reads the new lane.
2. **Pull `dbsnp_history` on its offline re-derive hosts** (§ 1.1), and re-derive the modules whose rsIDs the Ensembl
   snapshot missed.
3. **Edit `pathogenic@2.0.0`** (§ 1.2): drop rs2152382691 and keep its coordinates. The liaison tells the registry
   before the cut.

**Check**

4. Its proxy gene lookups describe the comparison (§ 1.6, RM459); a reply that does not is asked of Hugging Face.
5. Strict sweeps over ambiguous rsIDs name the overlay remedy (§ 1.3).

### just-dna-lite (reference consumer, the annotating engine)

**Change**

1. **Raise the floors together**, format first (§ 2).

**Check**

2. A renderer of `literature.quotes_checked` reads a smaller, corrected number after a re-derive and recompile (§ 1.4).

### just-dna-pipelines (inside just-dna-lite)

**Check**

1. Its wrapped enricher CLI gains `dbsnp-history build` and `dbsnp-history publish`, and `cache pull --only
   dbsnp_history` (§ 1.1).
2. `cache status` may report `unreadable` for a lane (§ 1.5).

### just-module-creator (the MCP authoring plugin)

**Change**

1. **Teach the withdrawn remedy** (§ 1.2) and the overlay remedy for an ambiguous rsID (§ 1.3).

**Check**

2. `conclusion_names_other_genotype` now fires per register (§ 1.6); a hand-kept list of warnings does not see it.

---

## 4. Known issues

What 0.11 ships with, known and not fixed. Each line names its review finding and the `RMn` that carries it into
0.13, the next odd minor (0.12 is an even one, RELEASE_CYCLE § Tic/tac); RM510 is parked until a real run hits it.

- **A merge into a target that later became unsupported** has no Ensembl target placement, and the history pass does
  not follow it into the unsupported archive (round 2's D2, the chain case; RM506).
- **The ambiguous refusal reads `variants.csv` only**, so an rsID recorded `ambiguous` in another subject table
  compiles unchallenged (round 2's D1, its ambiguous half; RM512, from RM502's Residuals).
- **`rsid_ambiguous_one_variant`'s text is not lap-stable:** lap 1 names the other rsIDs from `rsid_alternates`, which
  reverse does not carry, so lap 2 says they are not recorded; the code and the count hold (RM502's Residuals; RM511).
- **At a mixed-fill mirrored site** the unclaimed genotype's sentence omits the placement verdict and the
  coordinate-row remedy (RM481's Residuals, left by its review for a separate decision; RM513).
- **The CIViC, ClinVar, PubMind, MITOMAP-miss and CPIC readers still call `LaneResolver.__call__`** in `enrich` and
  the drafters, so an unreadable lane can read as "no snapshot" (round 1's (c), carried; RM509).
- **Two threads and a FASTA replaced mid-run:** a local FASTA read whose proxy was rebuilt meanwhile is discarded,
  and the interval is pinned unread for the run with a misleading reason (round 1's G1, read and not yet run;
  older than 0.11; RM510).
- **After reverse, strict's refusal for a history miss names no history cause**, because reverse writes no row for a
  miss (round 2's item 4, from the Grok read; never the wrong advice; RM507).
- **Carried, unchanged:** placement readers that bypass `usable_loci` (RM388, parked); the enricher does not say what
  compile will refuse (RM390, parked).
