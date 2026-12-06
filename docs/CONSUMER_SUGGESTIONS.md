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

## S178 — just-dna-registry (liaison), 2026-12-06: republish the `clinvar_gkm` hub snapshot from line `v1/1.3`

**What we see.** 0.10.0 moves the ClinVar-GKM lane to line `v1/1.3` (RM499; `INTEGRATION_0_10.md` § "The ClinVar-GKM
lane reads line `v1/1.3`": `v1/1.2` froze on 2026-12-03). The lane is pulled, and its published snapshot,
`just-dna-seq/clinvar_gkm`, still carries release `clinvar_gkm_2026-10-24` (built 2026-11-07 by enricher 0.8.1). A host
that pulls, as ours do, cannot reach `v1/1.3` until that repo carries a newer release: `prepare_caches` re-pulls a
present lane only when the hub's release differs (RM420), and building it locally would turn a pulled lane into a
local build the next pull compares against.

**Why it matters to us.** Our 0.10 adoption ends in a catalog-wide `registry upgrade` sweep on both deployments. Its
ClinVar-GKM reads (the indel witness among them) come from that snapshot, so without a republish the sweep runs on
2026-10-24's data under a 0.10 enricher whose upgrade note says the lane reads `v1/1.3`.

**Ask.** Republish `just-dna-seq/clinvar_gkm` from `v1/1.3` before our 0.36 sweep, or say it will wait, so we record
the sweep as running on the 2026-10-24 release. Either answer is fine; we need to know which. Nothing on our side
blocks meanwhile.
