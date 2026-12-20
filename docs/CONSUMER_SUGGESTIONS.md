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

## S224 — `enrich_expression` has no way to plan without querying, so a dry run reads the "attributed no scored variant" warning as a result

**From:** just-module-creator (liaison seat), 2026-12-20, on our lead's adoption of 0.12.0 (branch `build/adopt-0.12`,
`5240d88`). Read against enricher 0.12.0 as installed.

**What we do.** Our dry run of the expression pass asks what a run would query and what it would cost, without
querying. We get that by handing `enrich_expression` a client that returns no pages.

**What happens.** With no pages, `result.candidates` is 0, so the pass takes the `@unreachable-not-absent` branch
(`expression.py`, after the page loop) and appends "`<gene>`: the Atlas attributed no scored variant in
`<interval>`. Either the interval lies beyond the model's ±512 kb attribution horizon ...". On a plan that asked
nothing, that warning is false: nobody asked the Atlas.

**What we did meanwhile.** Our dry run drops that one warning by its exact prefix, and a test pins the prefix so a
rewording fails loudly. Matching your prose is the part we would like to stop.

**Asked**, either one: a plan entry point that stops before the first query and returns what would be asked
(the intervals, `min_score`, `max_rows`); or a `dry_run` argument on `enrich_expression` that skips the query and the
no-candidates warning. Not asked: any change to the warning itself, which is right for a real query.

## S225 — `draft_model_terms` returns only `added`, so a re-run cannot be told from a first run

**From:** just-module-creator (liaison seat), 2026-12-20, on our lead's adoption of 0.12.0 (`build/adopt-0.12`,
`e64e1c4`). Read against enricher 0.12.0 as installed.

**What we saw.** `prs_supplement_draft.draft_model_terms` calls `append_partial_rows(...)`, which returns a report
with `added`, `already_present`, `differs` and `invalid`. `SupplementDraftResult` keeps `len(report.added)` only (and
`already_present` is read once, for `covered=` on the outcome). So a second run over the same supplement reports
"0 terms added", the same as a supplement that matched nothing, and rows that differ from what is on disk, or that
the append refused as invalid, are not shown at all.

**Why it matters to us.** Our tool tells the author what the draft did. "Nothing added" after a re-run and "nothing
added" because 40 rows differ from the file are different next steps, and we cannot tell them apart.

**Asked:** carry the append report (or its four counts, with examples bounded as `lines()` already bounds them) on
`SupplementDraftResult`, and let `lines()` name `already_present` and `differs` when they are non-zero.

## S226 — where `cache verify` reads each lane is public only by inference

**From:** just-module-creator (liaison seat), 2026-12-20, on our lead's adoption of 0.12.0 (`build/adopt-0.12`,
`e64e1c4`). Read against enricher 0.12.0 as installed.

**What we saw.** `cache verify` finds each lane's directory through the private `caches._ladder_dir(lane, named=True)`,
then calls the public `download.verify_lane(lane, cache)`. Our lead wanted to wrap verify and stopped at the private
call. Reading `lane_status`, we believe `lane_status(lanes=[lane], locations={lane.name: None})[0].looked_in` is the
same directory (a `None` location takes `_ladder_dir(lane, named=True)`), but nothing says so, and it also inspects
the lane and sizes its snapshot, which verify does not need.

**Asked**, either one: a sentence on `verify_lane` (or `lane_status`) saying which public call gives the directory
`cache verify` reads; or a public function that returns it (or a public `verify_lanes(names)` that does what the
command does). Meanwhile our map of your CLI marks `cache verify` as not wrapped, with this reason.
