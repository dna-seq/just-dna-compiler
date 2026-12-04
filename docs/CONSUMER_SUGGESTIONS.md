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

# From the forge, issues #53 and #54 (just-dna-curation's lead, restated), 2026-11-29

## S175 — the literature pass never searches a paper's supplementary tables, so a quote taken from one counts as not found

*Filed 2026-11-29 as [dna-seq/just-dna-compiler#53](https://github.com/dna-seq/just-dna-compiler/issues/53), restated
from just-dna-curation's lead seat; taken into this inbox by triage on 2026-12-04, its body verbatim below. No seat
watched the forge's issues until then.*

**What happens:** the enricher's literature pass searches only an article's abstract or Europe PMC body text, and records which one in `literature.csv` `quote_source` (vocabulary `fulltext | abstract`). A `provenance_quote` taken from a paper's supplementary tables is therefore never found, and the article's `quotes_found` counts it as missing. Yet in a GWAS paper, the supplementary tables are where the per-variant effect sizes live.

**Seen downstream:** a curation repository, rebuilding a coronary module with just-dna-compiler/enricher 0.9.0. The rows of a GWAS anchor study (PMID 36474045, Aragam 2022) quote Supplementary Table rows, read from the publisher's MOESM workbook. The curators' own check locates each quote verbatim in the cached supplement text. The literature pass reports 7 of 9 quotes found; the two missing are both from the supplement. Every anchor-tier row of that module, and of any module built from GWAS supplements, will hit the same gap.

**Wish, either of:**
1. The pass also searches the article's supplementary files (Europe PMC's `supplementaryFiles` for open-access articles, or the publisher's), and records `quote_source: supplement`.
2. The vocabulary gains `supplement`, so a quote can be declared as read from the supplement and reported as "searched elsewhere", not as "not found". `provenance_regex` or a new column could name the file.

Option 1 keeps the check independent of the author's claim, so it is the stronger of the two. Option 2 is cheaper, but it reports the author's claim rather than verifying it.

Restated from the downstream lead seat; the downstream repository is public, its modules on the test registry.

## S176 — a module cannot say in structure which weight scale a variant row uses, so a consumer sums incompatible scales

*Filed 2026-11-29 as [dna-seq/just-dna-compiler#54](https://github.com/dna-seq/just-dna-compiler/issues/54), restated
from just-dna-curation's lead seat; taken into this inbox by triage on 2026-12-04, its body verbatim below.*

**Wish (format):** let a module say, in structure and not only in prose, which weight scale each variant row belongs to. A consumer then never sums weights from scales that must not be added.

**Seen downstream:** a coronary module whose rows use two scales:
- **anchor GWAS leads:** −ln(OR) per copy of the effect allele;
- **legacy rows:** an expert's hand-set scale.

The module states "do not sum the two" only in `module_spec.yaml`'s free-text `weighting.note`. The just-dna-lite report adds every row's weight into one header number, mixing the two scales. That app's team has filed its side (rendering), but it cannot tell the scales apart without a field to read.

**Shape, either of:**
1. A per-row column on `variants.csv` (e.g. `weight_scale`, a short id), with `weighting.scales` in `module_spec.yaml` naming each id with its formula, cap and whether it may be summed with others.
2. `weighting.scales` alone, each with a row selector (a `method` value, a flag token), so existing tables need no new column.

Option 1 is explicit per row and survives rows being reordered or reclassified. Option 2 avoids a schema change to `variants.csv`.

**What exists downstream already:** the curation repository declares each module's scales, with their formula, cap and rounding, in its own vocabulary and computes the weights from them at export. So it could write either shape as soon as the format has one.

Restated from the downstream lead seat (just-dna-curation, public).
