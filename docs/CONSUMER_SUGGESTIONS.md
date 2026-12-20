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

# From the forge, issue #57 (just-dna-curation), 2026-12-20

# From the forge, issue #58 (just-dna-curation), 2026-12-20

## S223 — a site whose studies disagree on `effect_unit` gets a null unit in `weights.parquet`, with no warning

*Filed 2026-12-20 as [dna-seq/just-dna-compiler#58](https://github.com/dna-seq/just-dna-compiler/issues/58) by
antonkulaga for just-dna-curation; taken into this inbox by triage on 2026-12-20, its body verbatim below.*

On 0.11.0, a variant whose study rows carry two or more distinct `effect_unit` strings comes out of the compile with a **null** unit in `weights.parquet` (`compiler/parquets.py`, around lines 86–96). Nothing in the build output says it happened.

That is data loss a module cannot see from its own side, and it is not hypothetical: a module of ours added a second trait's studies to sites that already had one, and **25 sites that carried a unit in the previous production build silently lost it**, with 349 more new sites affected in the same build (375 null-unit sites in total). The authored rows and `studies.parquet` still hold the original unit; only the weights table drops it.

How it surfaced: a downstream report checker flagged three rows per genome where a finding said "per copy" while the study unit stated no per-copy model — two steps away from the cause, and only because that checker exists. A curator reading the build output would have had no reason to look.

Two different cases hide behind the same silence, and only the module can tell them apart:

- the same unit written differently across a discovery and a replication study, which wants standardising on our side;
- genuinely different endpoints on one site (a per-copy odds unit for one trait beside two measurements in mmHg for another), where dropping the unit is defensible but silence is not.

**What would help, in order of value to a consumer:**

1. **A warning naming the site and the competing unit strings** whenever the unit is dropped for this reason. That alone turns an evening's tracing into one line of build output, and it is the whole ask — everything below is optional.
2. If a supported way to state which study's effect is primary for a site already exists, a pointer to it in the warning's text; if it does not, that is a feature request we are happy to make separately rather than assume.

We are not asking for the selection behaviour to change: dropping the unit when sources genuinely disagree is a reasonable default. The silence is the defect.

Reproduced on `just-dna-format`/`just-dna-compiler` 0.11.0 with `just-dna-curation`'s `eyes_ears` 0.3.0 (polygon digest 9d1c7e3f) against production 0.2.0; happy to supply the two artifacts or a minimal pair of study rows if that is useful.


