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

## S242 — `check_variant_impact` reads only authored coordinates, so rsID-only rows read as "absent from the snapshot" under one shared label

*From just-module-creator (lead, building RM175's wrapper; filed by its liaison), 2026-12-22. Enricher 0.12.0 installed;
`alphagenome_check.py` unchanged on your main at `855f08ce`.*

**What we ran.** A copy of `assets/reference_examples/hfe_hemochromatosis` (13 variant rows, 11 of them rsID-only,
`rs1800562` / C282Y among them; its `resolution.csv` places 12 of the 13 on chr6), against this machine's built
`alphagenome_avi` lane (dataset 2026-08-27), `check_variant_impact(spec_dir)` with no threshold.

**What we expected.** The rows `resolution.csv` places looked up at those placements, as `check_identifiers` reads
placement (the F135 precedent); a row nothing places reported as unplaced; one finding per row.

**What happened.**
- `decided` holds the 2 rows that carry authored `chrom`/`start`/`ref`/`alts`.
- The 11 rsID-only rows are never looked up: `read_local_scores` skips a row without coordinates
  (`if not (row.chrom and row.start and row.ref and alt): continue`), and `check_variant_impact` then files each as
  `absent_from_snapshot`, a reason whose docstring means "the local artifact has no row". Nobody looked.
- `_label` carries no rsID, so all 11 share one label, `None:None >`. `VariantImpactResult.subjects` counts a set of
  labels, so it is **3**, and `verification.json` attests `subjects=3` for a 13-row module: a denominator that reads as
  coverage nobody had, the case the `subjects` docstring itself warns of.

**Asked.**
1. Read placement from `resolution.csv` for a row without authored coordinates, as `check_identifiers` does.
2. A distinct reason for a row with no placement at all (not `absent_from_snapshot`), so the four-histories rule holds.
3. A label that keeps rows apart when coordinates are missing (the rsID, or the row's index), so `subjects` counts rows.

**What we do meanwhile.** Our wrapper (RM175, unreleased) says this limit in its report and attempts no workaround:
no coordinates are filled in from our side.
