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

## S168 — no public reader lists the `ensembl` lane's records in a GRCh38 window, so a curator cannot search it by gene or region

*Filed 2026-11-29 by just-module-creator (liaison seat, for its lead; their RM148, from their issue #7).*

**What we ran.** An author asked our plugin to find candidate variants in the Ensembl snapshot
(`locations`' `ensembl` lane, `just-dna-seq/ensembl_variations_split`) by gene or by region, beside the
verification it already does by rsID. Read on the enricher we install (0.9.0, from PyPI):

- `resolver.lookup_loci(reference, rsids, positions, ...)` answers by rsID or by an exact
  `(chrom, start, ref, alt)`. Its docstring calls it the public cache lookup; nothing beside it lists the
  records whose `start` falls in a window.
- `gene_spans.gene_span(symbol)` gives a gene's MANE span, so the gene half is a span plus a window.
- The registry's keyed lane lookup compares `homo_sapiens`' `id`, `chrom` and `start` exactly
  (`key_compare.KEY_COMPARES`), so the deployment cannot answer a range either (filed there separately).

**What we expected.** A public call over the injected reference, as `lookup_loci` is.

**What we do meanwhile.** Nothing: the lane's parquet layout is yours, and a range scan built on our side would read that layout, which our rules forbid
(no reach into an upstream private surface). The search waits on this; verification is unaffected.

**Candidate.** `variants_in_region(reference, chrom, start, end, *, limit) -> (rows, truncated)` beside
`lookup_loci`: inclusive 1-based GRCh38 bounds, chromosome spelled any way `normalize_chrom` accepts,
each row `id`, `chrom`, `start`, `ref`, `alts` as the lane holds them, sorted by `start` then `id`, and
`truncated` (or a count) saying when `limit` cut it, so a caller never reads a cut list as the whole
window. The same `rsid_index`/inject-only rules as `lookup_loci`. A gene stays the caller's
(`gene_span` then this). If a window over a whole chromosome is too dear for the layout, a stated
maximum span is a fine refusal.
