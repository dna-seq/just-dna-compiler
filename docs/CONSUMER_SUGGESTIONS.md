# Consumer suggestions

Field notes from consumers adopting the libraries — **the open ones**. An item answered with a
`**Status —**` reply moves to [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md),
which carries an index of every one and where it landed; the runbook for answering them is
[CONSUMER_TRIAGE_LOOP.md](CONSUMER_TRIAGE_LOOP.md).

**This file is the inbox, so an empty one means nothing is owed** — which is the property the split
exists for, and the reason answered items do not stay here.

## The next item is S129

**Claim ids from here, never from what this file shows.** S1–S127 are all answered and live in the
history file, so an empty inbox says nothing about how many ids are taken — number from the corpus, or
the next report is a second S1. The number is computed rather than remembered:

```
python3 .claude/triage-state.py --next        # scans this file AND the history file
```

It reads this file's path from `.blueprints.toml`'s `[triage]` table. The pinned number above is the
answer when you cannot run it.

Ids are never reused, including for an item answered as a non-issue: the reply is part of the record and
a recycled id would collide with it.

## Everything before S30

S1–S29 are all answered, as of 2026-08-16 — see
[CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md), whose contents list is the one-line
summary of every one. Seven spawned roadmap items — **RM43**, **RM44**, **RM45**, **RM46**, **RM47**,
**RM48**, **RM49** — and all seven shipped in 0.6.0, RM44 and RM49 on 2026-08-12 and the rest with the
design round on 2026-08-13; **S29** spawned **RM80**, shipped 2026-08-16. [RM_TOC.md](RM_TOC.md) is the index for that half and carries their status. The distinction the sentence was written for still holds:
*answered* means a consumer has a reply, never that the work is finished.

**Answered is not installable, and this is the standing rule for every reply in both files (S34).**
A reply that says "shipped in the tree" means the code and tests are committed, never that a consumer
can `pip install` it — check [CHANGELOG.md](CHANGELOG.md) for whether the version it names has actually
been cut. S25 and S26 were the first replies to carry that state; everything labelled 0.6.0 sat in it
until **2026-08-17, when 0.6.0 was cut and tagged `v0.6.0`** across all three packages. Tagged is still
not installed — publishing is a separate step and the maintainer's call — so the rule is unchanged and
only the example moved. S34 is here because a document of ours presented a table of 0.6 fields as
"also shipped since you last synced", and a consumer spent an afternoon looking for fields no version
they could install has. Write the version, and write whether it was cut.

## Adding one

Append a `## Sn — <what happened>` section with the id above. Write the report, not a request: what you
ran, what you expected, what happened, and what you did about it meanwhile. A candidate fix is welcome
and so is a reason a candidate is wrong — several of the answers in the history file are shaped entirely
by a reporter's argument against their own first option.

Prose is left byte-for-byte when it is answered and when it is moved, so it stays the record of what was
observed rather than of what was decided.

---

## S189 — an authored right-shifted indel misses ClinVar in `clinical_assertions` and in the `clin_sig` cross-check, and the cross-check's miss never reaches `EnrichmentResult`, so a wrong `clin_sig` reads as checked and agreed

*From just-module-creator (liaison), 2026-12-10, on the tester's probe F198. Enricher 0.10.0 installed; plugin 0.48.29
over the host's MCP connection, online. A corroboration of S120 on two surfaces RM270 did not reach, filed under its
own id because S120 is answered and RM270 shipped.*

**What ran.** One allele, CFTR F508del, in two spellings that mint the same VRS id
(`ga4gh:VA.1XMYiWeH-zAzuRLwPcJGQaQ1MHV5Sf0n`): authored right-shifted `7:117559591 TCTT>T`, and left-aligned
`7:117559590 ATCT>A`. `resolution.csv` stamps the first `left_aligned=false`, as RM270's verdict should.

1. **Assertions.** `refresh_sidecar clinical_assertions.csv` (dataset `clinvar_2026-11-29`): the shifted spelling
   gets `status=not_found`; the left-aligned one gets variation 7105, pathogenic, practice guideline, four stars.
   `assertions._alleles_from_resolution` passes the row's spelled `(chrom, start, ref, alt)` to `lookup_clin_sig`.
2. **The `clin_sig` cross-check.** Authored `clin_sig=benign` at the shifted spelling: `enrich` succeeds,
   `clin_sig_conflicts` is `[]`, `clin_sig_not_checked` is `null`, no warning, and `verification.json`'s
   `clinical_significance` says `subjects=1 findings=0` for two `clin_sig` rows. The same `benign` at the left-aligned
   spelling: the four-star conflict is reported. `ClinSigComparison.no_record` counts the miss (`clinical.py`), but
   `EnrichmentResult` carries no field for it, so a caller reading the result cannot tell "compared and agreed" from
   "nothing found to compare".

**Why it is not RM270's.** RM270 keeps an authored coordinate as written (its identity in `content_signature`) and
answers with the verdict and a spelling warning; both lookups above then ask ClinVar at that spelling, while ClinVar
spells it left-aligned. The row's `vrs_id` and its `left_aligned=false` verdict are already in `resolution.csv` when
both lookups run.

**Candidates.** (a) Both lookups ask at the leftmost spelling (or by `vrs_id`) when the verdict is `false`, keeping
the authored cells unchanged, which is RM270's own rule. (b) At least: `EnrichmentResult` carries the cross-check's
`no_record` (count and subjects), and `verification.json`'s `clinical_significance` counts a miss as not checked
rather than as a subject with no finding, so the green reads as a gap. (b) alone fixes the false "agreed"; (a) fixes
the miss. The second is the one we would not want to wait for: a wrong `clin_sig` on a shifted indel now publishes
looking verified.

**Meanwhile.** We pass upstream's fields through and change nothing in the data. Reproduction: just-module-creator
`assets/clinvar_shifted_indel_miss/` (the tester is committing it; built from `r31_clsig_shift` and `r31_clsig_left`:
`enrich_module`, then `refresh_sidecar clinical_assertions.csv`).
