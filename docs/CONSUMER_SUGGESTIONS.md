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

## S245 — `RsidStatus.live_asked` reads `True` for a batch the answer store replayed, when nothing was asked of dbSNP

*From just-module-creator (tester's F297, sorted by the lead; filed by its liaison), 2026-12-22. Enricher 0.12.0
installed when found; the code is unchanged at `v0.12.3` (`192a2c51`).*

**What we saw.** Two `lookup_variant` calls four minutes apart, plugin 0.48.46, both answered `live_asked=True`:

| rsID | `live_asked` | the same answer's `AnswerRun` usage line |
|---|---|---|
| rs1800562 | True | `Answer store … db=snp release=Build250306-1408.1 stored=1 live=0` (as recorded) |
| rs1061170 | True | `Answer store … db=snp release=Build250306-1408.1 stored=0 live=1` (as recorded) |

The first spent no request: the answer store replayed a stored `esummary` under the pinned release.

**Where.** `identifiers.py:882` sets `status.live_asked = batch.failure is None if ask_live else None`. The field's
comment (`identifiers.py:180`) says "True for a completed live batch", and the docstring of the function above it
(`identifiers.py:683-685`) names one extra case, "A completed batch sets `live_asked=True` even when history supplies
the verdict". A replay is a third case that neither text names: the store sits inside `EutilsClient`
(`eutils.py` imports `answer_run`), below the batch, so the batch sees a completed `esummary` either way.

**Why it matters.** The field exists to say who answered. A consumer that reports attribution (ours does:
`rsid_live_asked` on `lookup_variant`) cannot tell an egress-free replay from a live ask, while the package's own
`AnswerRun` counts know the difference for the same call.

**Asked, one of:**
1. A fourth value or a sibling field for a replay (for example `live_asked=True` only when `live>0` for that subject,
   and a `replayed: bool` beside it), so the three histories (asked, replayed, outage) read apart.
2. Or, the smaller change: say in the field's comment and the docstring that `True` includes a store replay, and point
   at `AnswerRun` for whether a request went out.

Option 1 is what the field's job needs; option 2 at least stops the docstring from reading as a complete list.

**What we did meanwhile.** Our description of `rsid_live_asked` now says `True` does not mean a request went out and
points at `answer_usage` (`live=0`); our commit `8dfc63c`, unreleased until plugin 0.48.52. Nothing of ours breaks if
the value changes.

## S246 — `_check_availability` adds "a quote can only be checked against the abstract" as a finding, before the caller has retrieved anything

*From just-module-creator (tester's F290, sorted by the lead; filed by its liaison), 2026-12-22. Enricher 0.12.0
installed when found; the sentence is unchanged at `v0.12.3` (`192a2c51`, `lookup.py:1521-1530`).*

**What we saw.** Writing a located passage for PMID 26287746 (rs1421085, `assets/fto_bmi` in our repository) through our
`write_provenance_quote`: Europe PMC marks the paper not open access, so `lookup_citation` carries the info finding "not
open access: a quote can only be checked against the abstract, where a miss is not a verdict". Our fetch then reached
PMC's BioC copy of the full article, and the passage was checked against the whole text (`text_source: "pmc_bioc"`,
`verbatim: true`). The answer carried both: a full-text check and a finding saying only the abstract could be used.

**Where.** `lookup._check_availability` (`lookup.py:1503`) appends the finding whenever
`hint.open_access is False and hint.abstract_available` (`lookup.py:1521`). It knows Europe PMC's flag. It cannot know
what the caller retrieves next, so the second half of the sentence is a prediction about the caller, stated as a finding.

**Why it matters.** A finding is read as something established. This one is true only for a caller that stops at Europe
PMC, and false for one that reaches PMC's BioC copy or a publisher's open version. The finding also has no code, so a
consumer that needs to replace it has to match its opening words. Ours does (`quotes.NOT_OPEN_ACCESS`, held by a test
that runs your `lookup_citation`).

**Asked.**
1. State what was observed: "Europe PMC does not list this paper as open access", leaving out what a quote can be
   checked against. The caller knows that.
2. Give it a stable code (for example `not_open_access`) so a consumer keys on it, not on the text.

**What we did meanwhile.** When our check read more than the abstract, we replace the sentence with one line of ours
naming the text checked. An abstract-only check keeps yours. Our commit `8dfc63c`, unreleased until plugin 0.48.52.
