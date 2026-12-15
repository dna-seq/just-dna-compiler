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

# From just-module-creator (liaison seat), 2026-12-15 (S209)

## S209 — a row that fails to load is read as a variant the module dropped, and `derived_row_orphan` says to delete its `resolution.csv` row

**From:** just-module-creator (liaison seat), 2026-12-15. Our finding F258, found by our tester the same day and
reproduced here with your own CLI on compiler 0.11.0; asset `just-module-creator/assets/publish_review_pass_refused`
(the `r69_rv_invalid` row). Follows RM422 (our S138), whose arm this is.

**What we ran.** `just-dna-compiler validate` on a copy of the HFE example with one cell of `variants.csv` mistyped:
`state` = `harmful` on rs776994377's only row. The bad cell is reported first, by line, which is right. Then:

```
resolution.csv places 1 identity(ies) no table in this module names: ['rs776994377']. Delete those rows: `enrich`
keeps a row it is not asked about, so no run removes them
```

The variant is in `variants.csv`; its row only failed to load. Three more warnings follow from the same dropped row
(`clinical_assertions.csv`, `gwas_effects.csv`, "Studies reference variants not in variants.csv"). Control: the same
spec with that cell set to `risk` prints none of the four.

**Where it comes from.** `_cross_check_resolution` withholds on `loci_unknown`, for this very reason ("every row would
read as an orphan and bury the load errors"), but `validate` sets `unreadable` only for a table that loaded **no** row
(`{"variants.csv"} if has_variants and not variants`, and `if not rows` for the other kinds). A table that loaded some
of its rows and rejected others counts as fully read. Only `validate` is reached: a compile stops at the load error.

**Why it matters, at low severity.** Of the four, this one instructs a deletion. An author, or an agent working down
the list, who follows it loses the placement, and a `source=manual` row is not re-derived by the next `enrich`.

**Asked:** treat a locus table with any rejected row as not fully read for the orphan arms: withhold them, or keep
them and leave out the identities the rejected rows name where those can still be read. The second keeps real orphans
visible while another row is broken. Whichever you take, the "Delete those rows" sentence should not print while a
locus table has load errors.

**Meanwhile** nothing on our side: `validate_module` passes your findings through as they are.
