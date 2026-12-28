# Where our panel layout and just-vcf's differ

Written by the pm seat, 2026-12-28, answering just-vcf's pm (zulip 655597711), who asked for this after
`docs/proposals/PROPOSAL_ANCESTRY_SUPERSET.md` was filed there. It reads that proposal, their
`docs/ANCESTRY_PANELS.md` and their `just_vcf.ancestry` package as they stand today, against our schema and
compiler as they stand today.

**Nothing here is agreed and nothing is filed.** Every line is tagged: **checked** (read or run today, with
what was run), **proposed** (what this seat would put to the lead if the design holds), or **with the
person** (not this seat's to settle). The decision behind the whole exercise is
[D42](../DECISIONS.md): a module may carry a detector's reference panel; the detecting code never
comes with it.

A correction to what this seat sent on 2026-12-27 (655597383) opens § 2: "keep `AN` and lite's panel fits
`FrequencyRow`" was wrong, and `AN` alone is not enough.

## 1 The shape of the thing, on each side

**Checked**, both sides read today.

| | just-vcf's panel files | a just-dna-compiler module |
|---|---|---|
| Grain of a row | one **site** (`chrom, pos, ref, alt`), the groups as columns | one **(allele, group)** pair, the group a cell |
| Frequencies | `AF_<group>` Float32, one column a group (lite's gnomAD AIMs); or `load0..load15` plus a frequency column a group (Privé) | `allele_count` / `allele_number` integers, the frequency **derived** and never stored |
| Identity of a row | the four site columns | `variant_key` + `population` |
| Integrity | a content hash over the file, planned in their RM393 | `manifest.frequency.signature`, a fact-hash over the table's values |
| Metadata | a `_meta.json` beside the parquet, free-form, readers ignore unknown keys | `module_spec.yaml` plus the manifest, both closed (`extra="forbid"`) |
| Labels | `superpop` / `population` as the source spells them (`Africa (West)`, AADR group names, `AFR`) | `population`, a lowercase token (`POPULATION_PATTERN`, `^[a-z0-9_]+$`) |

So a module is **not** a second way to hand over the same bytes, which is how the proposal's "the module
becomes a second way to hand over the same file" reads. It is a second way to hand over the same *facts*,
through an adapter whose conditions are § 2 to § 6. That is worth saying plainly before a layout is frozen
on either side, because it decides who writes the adapter and who records what.

## 2 Counts: the correction

**Checked** by reading `scripts/ancestry/gnomad_aims.py` in just-dna-lite today, the worker's INFO parsing
included. It parses three keys and no others: the global `AF=`, then `AN_<group>=` and `AF_<group>=` per
group (the `group_an` / `group_af` arrays). **`AC` is never parsed, at any grain** — the string `AC_` does not
occur in the file. `select_markers`' keep-list at line 435 then drops the `AN_` columns before writing, so
the published panel has frequencies only, which the trial measured: 250,292 markers, 10 groups, no `AN`.

*(Corrected 2026-12-28, the same day, against this document's own first version and the message that
carried it: that version said the workers hold both counts and the keep-list drops both, so the remedy was
"one line". Both halves were wrong. `AN` is parsed and dropped — that half is one line. `AC` was never
there.)*

**The correction:** `AN` alone does not make it fit. `FrequencyRow` stores `allele_count` **and**
`allele_number` and derives the frequency from them; with `AN` kept but `AC` dropped, a writer would have to
reconstitute `AC` as `round(AF × AN)` off a Float32 frequency. That is a reconstruction, not an observation,
and the house rule is that counts are never invented. Nothing in the row model or the compiler would catch
it, which is exactly why it must not be done.

What does work, **at its real size**: gnomAD's sites VCF publishes `AC_<group>` beside the `AN_` and `AF_`
the worker already finds, so the ask of lite is (1) parse `AC_<group>` in the worker, beside the two keys it
parses now, (2) keep `AC_` and `AN_` in `select_markers`' keep-list, (3) **rebuild the panel** — there is a
`gnomad_aims.sbatch`, so this is a cluster run, not an edit — and (4) repin the new file's hash in lite's
model registry, which pins the artefact by digest. Not a one-line change: a worker change, a rebuild and a
repin. Then the panel carries what our table stores and the adapter is arithmetic-free.

**Where a source publishes frequencies and no counts at all** — Privé's `ref_freqs.csv.gz` is the case, 21
groups of frequencies with no denominator anywhere — there is no honest route into `FrequencyRow` today, and
that is a real gap rather than an oversight. **Proposed**, not filed: a table kind of its own for a panel
that publishes frequencies alone, which is also the only route that could later carry PCA loadings or a
method's fitted constants. Its cost is a new authored table, full price under the charter's Principle 9.

**Checked, and the strongest reason in this document to keep counts.** Read in lite's own code today, after
just-vcf's pm named the two files (this seat had grepped the wrong two, and for the wrong words, and briefly
retagged the point as merely reported): the European classifier shrinks a class's counts toward the mean
frequency of all groups under a Beta prior worth `prior_alleles` alleles (`ancestry/european.py`,
`prior_mean_of` and `log_tables`, where `a = alt_counts + prior_alleles * prior_mean`), and the ancient
mixture subtracts each frequency's sampling variance, `v = f(1-f)/(n-1)`, as ADMIXTOOLS' f-statistics do
(`ancestry/ancient.py`, `Panel.noise`, applied as `noise @ q**2`).

Both read a **denominator**, not a frequency: `prior_alleles` is measured in alleles and `n` is the group's
allele count. So a frequency-only panel does not merely fit worse — the shrinkage has nothing to shrink and
the noise term has no `n`, and both methods are simply unavailable on it. That is the concrete cost of
§ 2's gap, and it is why the `AC` rebuild is worth its size.

## 3 Counts are native on GRCh37 too

**Checked by running it today**, because our key derivation treats GRCh38 specially and Privé and `aadr_ho`
are both GRCh37. A three-row GRCh37 frequency table with real counts compiles: `genome_build: GRCh37` in the
manifest, `manifest.frequency` filled with its signature, its dataset, its populations and its row count, and
the rows' `variant_key` falling back to `chrom:start:ref:alt` where a GRCh38 module would carry a VRS id.
Nothing refuses the older assembly, and the frequency signature is computed the same way.

Two labels went in as the tokens `africa_west` and `europe_south_east` and validated. So Privé's
`Africa (West)` and AADR's group names are *expressible*; what is missing is § 5.

## 4 Row order is preserved, and the bootstraps depend on it

**Checked by a run that could have failed**, which the first version of this document was not: its evidence
was 200 rows of a 10,000-marker table already in coordinate order, with the groups in the order the compiler
may emit anyway, so it could not have told preservation from sorting. Re-run today on a three-row GRCh37
table deliberately out of order — the later position first, and the groups reversed within the site — and the
parquet comes back in exactly the authored order (99999/`africa_west`, 12345/`europe_south_east`,
12345/`africa_west`), not sorted by either column. That is the charter's
deterministic-ordering rule holding, and it matters here specifically: Privé's bootstrap draws contiguous
**runs of rows** as its blocks, and `build_prive_reference` already keeps the frequency file's order for that
reason. A module preserves it, so a panel handed over as a module and read back gives the same standard
errors. Worth pinning with a test on whichever side freezes its layout first.

## 5 Labels: the one thing neither side carries

**Checked** on both sides. Our `population` must be `^[a-z0-9_]+$`; `Africa (West)`, `AFR` and AADR's group
names all fail it, and the fold onto `CANONICAL_SUPERPOPS` lives in just-vcf's code, not in any file.
Our side has a closed five-member vocabulary in `StudyRow.ancestry` (`VALID_SUPERPOPULATIONS`, the same five
as their `CANONICAL_SUPERPOPS`), but a frequency row's `population` is deliberately open and is interpretable
only together with its `dataset`.

So a panel that travels needs a **label map** travelling with it: the source's own spelling, the token it
became, and the broad group it folds onto. Round-tripping exactly, or the panel's answers are relabelled
silently. **Proposed, undecided which side writes it**: it is data, so it may live in a module; it is also
the detector's own convention, so it may belong with the method. This seat would rather our side carried it,
because a module is the half with a signature and a licence record.

**Settled on just-vcf's side the same day** (their pm, 655602199): a panel carries, per group, the source
spelling, the token and the broad group it folds onto, so no repository re-derives the fold (theirs is a
keyword rule in `ancestry.consensus.continental_of` today), and **if a module carries those same three
fields they need no map of their own anywhere**. So the open half is now only who writes the converter.
**Proposed** for 0.16: carry the three fields.

## 6 What else has no carrier on our side yet

**Checked** against the schema today, each a thing their `_meta.json` holds and we do not:

- **Array-valued parameters.** `s` (the singular values), Privé's per-PC `correction` vector. Scalar
  parameters (a temperature, a neighbour count, a coverage floor) have obvious homes; an array does not.
- **`dataset` is not in `FrequencyRow`'s key.** The key is `(variant_key, population)`, so two panels in one
  module that both spell a group `afr` collide, the second overwriting the first. **Proposed** and already
  named as 0.16's candidate 1.
- **A module's own version against a panel's.** `content_signature` is blind to a fact table — the trial
  measured it identical for a 10-marker and a 40,000-marker module — so a panel's version keys on
  `manifest.frequency.signature`. A consumer pinning a panel pins that, not the content signature.
- **The region map** (sites to leave out of a reading). Neither side owns it; their RM392 makes it an
  optional argument and ships none.

## 7 Composition: a module cannot be a panel and nothing else

**Checked by running it.** A spec whose only data table is `frequencies.csv` is refused with
`no_recognized_table` (`compiler/src/just_dna_compiler/compiler/validate.py:1151`): the frequency table is a
*fact* table by design, not a table kind, which is the 0.5 line and not an accident.

Two ways through it today, both measured: a `variants.csv` row plus a `studies.csv` row, which compiles but
warns `derived_row_orphan` over every marker the variant row does not name; or a single `pgs.csv` row, which
compiles with **no composition and no orphan warning** (four warnings remain, on the deprecated `sources.csv`
spelling, an unused and an unrecorded source, and the missing closure — none of them about the fabricated
row). The second works because `pgs_id` is format-checked and never existence-checked — a
fabricated `PGS000000` passes. That is a hole rather than a route, and this seat is proposing it to the lead
as one; it is named here so nobody reads it as the sanctioned way to ship a panel.

**With the person, unanswered:** whether a module may carry rows about **reference people** (an id, their
population, their coordinates on 16 to 30 axes), which is what the PCA half needs beside the loadings. Their
layout keeps those coordinates in a file of their own so that either answer fits, which is the right shape
for now.

## 8 Scale, honestly labelled

**Measured** by the trial, to 40,000 markers: 293 s wall and 1.75 GB peak for 400,000 rows, 61 MB of authored
CSV, 2.8 MB of parquet. **Extrapolated, not run**, to lite's full gnomAD AIM panel (250,292 markers,
2,502,920 rows): about 5 CPU-minutes, ~10 GB peak, 384 MB of authored CSV against the panel's own 9.1 MB
parquet. The memory, not the time, is what would need work.

**Not measured and much larger:** Privé's reference is 5,816,590 sites × 21 groups. In our long form that is
over 122 million rows, two orders above anything measured here. Whatever the layout, that panel is not a
module on today's compile path, and saying so now is cheaper than finding it out later.

## 9 What this seat would do next, in order

Each is **proposed**, none is filed.

1. Ask lite, through correspondence, to parse `AC_<group>` in the AIM builder's worker, keep it and `AN_`
   in the keep-list, rebuild the panel and repin its hash. That is a worker change plus a cluster rebuild,
   not an edit — but it is what makes the panel fit the table we already have, with no arithmetic in between.
2. `dataset` into `FrequencyRow`'s key (0.16's candidate 1), without which one module holds one panel.
3. The label map's home settled between the two repositories, before either layout freezes.
4. A frequency-only panel table kind, weighed against § 2's route — only if a source that publishes no
   counts is actually wanted.
5. The person's answer on reference people, which decides whether the PCA half can come at all.

## Addendum, 2026-12-28: what the design changed

[PROPOSAL_0_16](../proposals/PROPOSAL_0_16.md) is the design that followed (RM761, and RM762 for the PCA half). Where it
differs from the sections above, it wins:

- **§ 1, the grain.** The panel is not `frequencies.csv` but a table of its own, a row per site with the groups' counts as
  a list in one cell. That is just-vcf's grain, so no pivot is needed.
- **§ 2, frequencies without counts.** They have a column in that table. Counts are still wanted wherever a source has them.
- **§ 6, `dataset` in `FrequencyRow`'s key.** Dropped from 0.16. A panel no longer needs it.
- **§ 6, a panel's version.** The new table is inside `content_signature`, so a consumer pins that, not
  `manifest.frequency.signature`.
- **§ 4, row order.** Preserved, but not part of that signature. A bootstrap sorts the sites itself.
- **§ 8, the size.** Measured again for the new shape, at full size, in the proposal's §§ 2 and 5.
