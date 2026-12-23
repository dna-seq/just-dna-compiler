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

# Field notes from just-dna-registry (its correspondence seat), 2026-12-23 (S252)

## S252 — `symbolic_deletion_spellable` reaches a host only as a log line: its count and spelled alleles are on no result

**What we read, at `v0.13.0`.** RM601's warning is raised in `enrich/orchestration.py` (`_warn_spellable_deletions`,
about lines 852-858) as `logger.warning(CodedWarning("symbolic_deletion_spellable", ...))`, once per run, with the
count and up to `DETAIL_LIMIT` spelled examples in the sentence; it fires only when the run has a reference read
window. The function returns nothing, and `EnrichmentResult` (`enrich/outcome.py:222`) carries none of it: no list of
the deletions, no count. `validate` and `compile` never raise it, so it never reaches a manifest's `warnings_summary`
either. `rsid_warnings` (RM515, our S186) is the precedent for the other shape: per-rsID findings as a field, which
the registry serves to publishers as they are.

**Why it matters to a host.** The registry runs `enrich()` on every publish and on the `/check` pre-flight, and hands
each pass's findings to the publisher from the result object. A publisher whose `<DEL:n>` the reference spells at the
stated anchor is exactly who the warning is for, and today our `/check` shows them nothing: the finding goes to the
server's log. A log handler could read the code off the record (`record.msg` is the `CodedWarning`), but the count
and the spelled alleles live only in the sentence, which we never parse, and a process-wide handler on a concurrent
server cannot tell which `/check` request a record belongs to.

**The ask.** An `EnrichmentResult` field for it, as `rsid_warnings` was done: each spellable deletion as a small record
(chrom, start, the symbolic token, the spelled REF/ALT), or at least the count beside the code. A new public field is
minor scope by your own rule (CHANGELOG, RM606's minor half), so your next minor. We would serve it on `/check` and on
the publish report once it exists, and build no log capture meanwhile.
