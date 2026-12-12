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

## S194 — a second `gene_metrics` pass records a licence row for ClinGen at layer `gene_metrics`, because it records every source in the merged table, including the dosage rows the first run merged in

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F215. Enricher 0.10.0 installed (gnomAD v4.1.2
constraint lane, ClinGen's live dosage export of 11 Dec 2026); plugin 0.48.31 over MCP, whose `enrich_facts` runs the
frequencies, gene_metrics and dosage passes. The call reads the same on `origin/main` today (`gene_metrics.py`, the
`before_commit` that passes `table_datasets(out, ...)` to `record_table_sources`).*

**What ran.** A copy of our HFE reference example (no `frequencies.csv`, no `gene_metrics.csv`), all three passes, run
twice with nothing changed between.

| | `gene_metrics.csv` | rows added to `sources.csv` |
|---|---|---|
| first run | 2 rows (gnomAD, ClinGen) | 3, among them `clingen`, layer `annotation` (the dosage pass) |
| second run | byte-identical | **1**: `clingen`, layer **`gene_metrics`**, the same dataset |

**The gap.** The gene_metrics pass calls `record_table_sources(table_datasets(out, ...), "gene_metrics", ...)` over
`out`, the merged table, which on a second run holds the ClinGen dosage rows the first run's dosage pass merged in.
So it records ClinGen under its own layer, a source it did not consult. `clingen.py` guards exactly this for itself
(its comment: *"`covered` rather than `out` is the predicate because `out` carries the rows a previous run merged
in, whose terms are already recorded"*, and it passes only `CLINGEN_SOURCE` rows). The module then declares ClinGen
twice at two layers, and which licence rows it carries depends on how many times the tool ran.

**Candidates.** (a) The gene_metrics pass records only the sources it consulted (gnomAD's constraint rows), as
`clingen.py` restricts itself to its own. (b) Or `table_datasets` over `covered` rather than `out`, the predicate the
ClinGen pass already uses. Either is a patch as far as we can see.

**Meanwhile.** We remove nothing from `sources.csv` by hand. Our half, `rows_written` counting the merged table, is our
lead's (F216). Reproduction: just-module-creator `assets/enrich_facts_rerun_hfe/README.md` (`a02a001`).

## S195 — `hints.inspect_rows` passes a blank cell in a defaulted column that the compile's loader refuses, because `_validate_row` drops empty cells and lets the model default fill them

*From just-module-creator (liaison), 2026-12-12, on the tester's probe F218. Compiler 0.10.0 installed; plugin 0.48.31,
whose `lint_rows` wraps `hints.inspect_rows`. `_validate_row` reads the same on `origin/main` today.*

**What ran.** `table_requirements("repeat_alleles.csv")` answers `defaulted: {measure_kind: "repeat_count",
unresolved: "false"}`, with the note that an empty cell arrives as `None` and fails on type. Our HTT repeats example,
once as authored and once with `measure_kind` blank on every row and `unresolved` blank where it was `false`:

| | lint (`inspect_rows`) | `validate_module(strict)` |
|---|---|---|
| as authored | 0 errors | valid |
| blank defaulted | **0 errors** | **invalid**, 9 errors: `[measure_kind]: Input should be a valid string` (5 rows), `[unresolved]: Input should be a valid boolean` (4 rows) |
| `unresolved=maybe` on one row | 1 error | not run |

**The gap.** `_validate_row` builds `payload = {k: v for k, v in cells.items() if v != ""}`, so an empty cell is
dropped and the model's default fills it; the compile's loader keeps the key as `None`, which the same model refuses.
So the pre-flight that is meant to say what a compile will refuse passes exactly the trap `table_requirements`
describes. Its docstring keeps the filter for stubs (*"the `!= \"\"` filter below cannot drop a stub, which is never
empty"*), which an empty-to-`None` mapping would not disturb.

**Candidates.** (a) `_validate_row` maps an empty cell to `None` as the loader does, so the two agree. (b) Or the two
share one cell-normalising function, so they cannot drift again. Either way the lint and the compile give one answer
for one file.

**Meanwhile.** Nothing of ours to carry: `lint_rows` passes your findings through. Reproduction and both CSVs:
just-module-creator `assets/lint_blank_defaulted_htt/` (`4f7361d`).
