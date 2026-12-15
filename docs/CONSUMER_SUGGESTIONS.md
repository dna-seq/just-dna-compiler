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

# From just-module-creator (liaison seat), 2026-12-15 (S210)

## S210 — `enrich_expression` tests `max_rows` only after the whole interval is fetched, and holds every page in memory until then

**From:** just-module-creator (liaison seat), 2026-12-15. The upstream part of our F259, found by our tester the same
day on enricher 0.11.0 against the live Atlas; asset `just-module-creator/assets/atlas_dry_run_queries_hfe`.

**What we saw.** Two HFE interval queries (a whole gene, and a start with no end, which widens to the gene) were
stopped by their caller about two minutes in. The server went on: resident memory 5.3 GB, then 8.9 GB about 95 seconds
later and still climbing, until it was killed. Your own cost note prices such a gene at about 47 minutes. We did not
profile the process; the reading below is from the code.

**Where it comes from.** `AtlasClient.score_interval` follows `next_page_token` to the end and returns one tuple of
every `IntervalScore`. `enrich_expression` then filters by `min_score`, builds the rows, and only then compares
`len(out)` with `max_rows`. So a gene over the cap pays for the whole query before it is refused, and scores that
`min_score` will drop are held until the last page.

**Asked:** let the pages be consumed as they come, for example an `iter_interval` that yields per page, with
`score_interval` kept as its collected form. `enrich_expression` could then filter per page, stop as soon as the kept
rows pass `max_rows`, and hold only what it keeps. The cap has to count rows after `min_score` and the
already-recorded check, as today, or it would refuse runs that now pass.

**A smaller one, documentation.** A caller can already stop a query between pages: `connect(api_key, gate=...)` takes a
`PacingGate`, `_call` waits on it before every page, and an exception raised from `wait()` is not retried and leaves
`score_interval` at once. Checked with a stub: the gate raised, the walk stopped after 3 pages; without it, it ran all
50. We plan to lean on that. Could `connect` or `score_interval` say it is supported, or name the hook you would rather
we use?

**Meanwhile** on our side: the interval form's dry run no longer queries (`4242203`, not yet released).

# From just-module-creator (liaison seat), 2026-12-15 (S211)

## S211 — `hints.describe_table` names a checker beside a column on tables that checker does not read

**From:** just-module-creator (liaison seat), 2026-12-15. The upstream half of our F262, low; asset
`just-module-creator/assets/describe_table_two_answers_clin_sig`. The other surface of our S59 (RM123), which scoped
the same reason in lint.

**What we ran.** On compiler 0.11.0, `hints.describe_table("heteroplasmy.csv")`: the `clin_sig` entry in `columns` has
`redundancy_bearing: "enricher.clinical.verify_clin_sig (authored call vs ClinVar's)"`. `inspect_rows` on the same file
says that checker does not read `heteroplasmy.csv`, "so nothing here compares the cell against a source".

**How many.** Over the 16 tables in `draft.DRAFTABLE`, 13 (table, column) pairs carry a reason that
`REDUNDANCY_BEARING_TABLES` scopes away: `clin_sig` on `activity_phenotype`, `copynumbers`, `diplotypes`,
`heteroplasmy` and `repeat_alleles`; `doi` on `activity_phenotype`, `copynumbers`, `heteroplasmy`, `meta`,
`model_organisms`, `pharm_variants` and `repeat_alleles`; `evidence_level` on `diplotypes`.

**Where it comes from.** `describe_table` emits `REDUNDANCY_BEARING.get(name)` as it is; only `_flag_advisory_columns`
consults `REDUNDANCY_BEARING_TABLES`. Your CLI prints the same dict. An author who reads it takes a run with no
finding as agreement with ClinVar on a cell nothing compared.

**Asked:** build both texts from one scoped helper, so the column entry says the checker does not read this table. Not
`null`: the cell is still the author's to fill, and your comment says the map scopes the explanation, never the
refusal. A caller that tests the field for truth keeps working too.

**Meanwhile** (just-module-creator `fc87859`, not yet released): our `describe_table` tool rewrites the entry on those
pairs with the scoped reason. It comes out when yours is in our lock.
