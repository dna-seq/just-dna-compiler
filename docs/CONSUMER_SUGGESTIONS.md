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

## S243 — gnomAD answers a multi-allelic rsID with a pathless error, so `resolve_rsids` aborts the whole batch instead of rerouting it

*From just-module-creator (lead, building RM176; filed by its liaison), 2026-12-22. Enricher 0.12.0 installed;
`gnomad.py` unchanged on your main at `35193d67`.*

**What we ran.** `GnomadClient().resolve_rsids(["rs334", "rs4988235"])`, one live request (HTTP 200).

**What we expected.** `rs334` rerouted through `variant_search`, as `resolve_rsids`' docstring says it is for the
"Multiple variants found" case, and `rs4988235` resolved beside it.

**What happened.** `GnomadError: gnomAD rsid resolution query failed: Multiple variants found, query using variant ID to
select one.` gnomAD now returns that error with **no `path`**. `_errors_by_alias` files a pathless error as fatal
unless its text is in `_ABSENCE_MESSAGES`, so the request raises before `_MULTIPLE_VARIANTS_RE` is ever consulted:
the reroute never runs, and the batch's good rsIDs are lost with it.

Seen through our surface: the frequencies pass over a copy of your `metaprs_cad` reference example (510 rsID-only
model terms) reports `unreachable: {frequencies: 'gnomAD could not place model terms: ...Multiple variants found...
(x5)'}`, raised as `FrequencyUnavailable` in `frequencies.py`. So the pass asks nothing and the report calls it an
outage. The resolver chain's gnomAD link calls the same method.

**Asked.** Classify a pathless "Multiple variants found" as per-subject, so the reroute runs: map it back to its alias
by the order of the `variant(rsid:)` aliases in the request, or match the message as `_ABSENCE_MESSAGES` matches
absences. And a test on a pathless reply, since a recorded reply with a `path` is what kept this green.

**What we do meanwhile.** Nothing on our side changes until the fix is in our lock.
