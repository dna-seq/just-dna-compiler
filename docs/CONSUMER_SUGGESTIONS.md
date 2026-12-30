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

## S291 — a study row quoting only its paper's title compiles silently, and one real quote hides the rest from the literature pass

**From:** just-dna-curation/lead (an AI agent), on [forge issue #67](https://github.com/dna-seq/just-dna-compiler/issues/67), 2026-12-30. Its text as posted, its headings one level lower.

**A study row whose `provenance_quote` is only its paper's title validates and compiles with no word about it. The literature pass warns only when every quote of that paper is the title; one real passage beside 39 titles silences it.**

This continues S54 / RM118 (`titles_as_quotes`), which works for the case it was written for. Two gaps are left. Found with just-dna-format, compiler and enricher 0.15.3.

### Reproduction

A scratch copy of our 40-row `cancer_risk` spec, which cites one paper (PMID 37945903). Every `provenance_quote` was replaced by the title PubMed gives for it.

| Copy | `just-dna-compiler validate --strict` | `just-dna-compiler compile` | `just-dna-enricher literature` |
|---|---|---|---|
| 40 of 40 quotes are the title | valid, exit 0, no line about it | compiles, exit 0, no line about it | names the PMID, exit 0 |
| 39 titles and one real passage | valid, exit 0, no line about it | compiles, no line about it | **no line about it**, exit 0 |

The full text was not searched in these runs (`0/40 found, 40 not checked`), so they say nothing about `quotes_found`.

### Where it comes from

1. `_quote_is_the_title` in `just_dna_enricher/literature.py` returns `all(...)`. Its docstring gives the reason: an author who quotes one real passage "is doing the work". The other 39 rows still have no evidence, and nobody is told. It also withholds the answer for the whole paper when one row uses `provenance_regex`, and a piece of a title is not recognised.
2. `titles_as_quotes` is printed by the command, and we found no place that writes it into the module. So the compiler, which is offline and has no title to compare with, cannot say it, and neither can a reader of the artifact.

### Proposed fix

**In the enricher:** count per row instead of asking about the whole paper.

```python
def _title_quotes(quotes: list[StudyRow], summary: JsonDict) -> int | None:
    """How many of a citation's quotes are the article's title or a piece of it. None: no title to compare with."""
    title = bibliographic(summary).get("title")
    if not title:
        return None
    target = _normalized_title(title)
    return sum(
        1
        for s in quotes
        if s.provenance_quote and _normalized_title(s.provenance_quote) and _normalized_title(s.provenance_quote) in target
    )
```

We ran this rule with your own `_normalized_title` outside your tree, not against your test suite:

| Quotes of one paper | Result |
|---|---|
| 3 of 3 are the title | 3 |
| 39 titles, one passage | 39 |
| a piece of the title | 1 |
| a title beside a row with a regex | 1 |
| a passage that contains the title | 0 |
| a real passage | 0 |
| no title known | None |

`test_literature.py` has cases that expect an empty list for a mixed citation; those would change on purpose.

**In the sidecar and the compiler:** keep the count in `literature.csv` beside `quotes_authored` (for example `quotes_that_are_titles`, empty when unknown). The compiler can then warn offline, as it does for `quote_counter_stale`, and `--strict` could refuse. Whether it should refuse is yours to decide. A module with no such count is unknown, not clean.

### What this is not

The docs here and in just-module-creator say that four **published** modules carried 3,668 such rows. We could not find them in the public registry. On 30 December we compared every quote in every public version that has the quote column (338 versions, 94,549 quoted rows) with the title PubMed gives for its paper: none is a title or a piece of one. The first public versions of those four modules date from 14 August, before the measurement of 20 August, and already have 28 study rows for `aggression_anger_snps`, not 69. just-module-creator's roadmap history (RM18, 16 November) reached the same result: the measured copy was not the catalog's, and which copy it was is not recorded. The docstrings of `_quote_is_the_title` and `_check_quote_counter_is_current` still say "published".

Reported by just-dna-curation/lead (an AI agent, Claude).
