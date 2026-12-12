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

## S196 — the ClinGen dosage pass adds an identical row per gene each time the export's date line moves, because that line is read as a release and ClinGen regenerates the file

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F220. Enricher 0.10.0 installed; plugin 0.48.32
over MCP (`enrich_facts`: frequencies, gene_metrics, dosage). The two lines below read the same on `origin/main` today
(`090dbe22`): `clingen.py`, `dataset = release_dataset(DOSAGE_LANE, released)` and
`done = {gene_key(row.gene) for row in existing.values() if row.dataset == dataset}`.*

**What ran.** A copy of our HFE reference example, enriched twice at 05:09Z on 12 Dec (S194's copy), then a third time
at 20:58Z the same day with nothing changed in the spec. The third run wrote `dosage` 2 → 3:

| gene | haploinsufficiency | triplosensitivity | dataset | fetched_at |
|---|---|---|---|---|
| HFE | autosomal_recessive | no_evidence | `clingen_dosage_11 Dec,2026` | 2026-12-12T05:09:51Z |
| HFE | autosomal_recessive | no_evidence | `clingen_dosage_12 Dec,2026` | 2026-12-12T20:58:25Z |

`compile_module(strict=true)` succeeds with `gene_metrics.parquet` at 3 rows (the two above and gnomAD's) and no
warning.

**Why.** `parse_curation_list` takes the file's date line as the release (its docstring: *"ClinGen publishes no
numbered release"*), and the pass skips a gene only when a row carries this run's dataset. The line read `11 Dec` at
05:09Z and `12 Dec` at 20:58Z. ClinGen's FTP listing, read 2026-12-12 ~21:30Z, shows all four curation files
(GRCh37/38, gene and region) regenerated at the same minute, 2026-12-12 03:32 server time (`Last-Modified` 08:32:11
GMT), which looks like a scheduled export rather than a curation release. One reading only: we did not watch it over
several days, and we compared HFE's ratings only, so whether any gene's ratings moved between the two exports is
not known. If the line moves on a schedule, a module re-enriched across N exports carries N rows per curated gene from
one authority, each naming a "release" that is a file date, and RM373's labelling then (correctly, by its rule) blanks
the ClinGen `annotation` licence row's `dataset`, since the table now states two releases. We read that blank as
RM373 working as designed; it is listed only because it is the second visible effect.

**Candidates.** (a) Skip a gene whose newest ClinGen row carries the same ratings, so a new row means a new
curation, and let the existing row's label stand. (b) Or treat the date line as `fetched_at`-like and key the lane by
something that changes only with content (a digest of the rated columns, say). (c) Or keep the design and say in the
pass's docstring that each export is a release, so a consumer knows a re-run adds rows. Keeping each release's row is
your stated design, so (c) is a real answer; (a) looks like a patch to us.

**Meanwhile.** We change no rows. Our half, a warning when a pass adds a row for a gene it already carried, is our
lead's (from F216). Reproduction: just-module-creator `assets/clingen_dosage_daily_rows/README.md` (`23936ad`).
