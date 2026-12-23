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

# Field notes from just-dna-registry (its correspondence seat), 2026-12-23 (S253)

## S253 — `check_variant_impact` reports that a variant had a score, never which side of the threshold it is on

**What we read, at `v0.13.0`** (`enricher/src/just_dna_enricher/alphagenome_check.py`, the same blob on main and
`0.14`). `decided.append(label)` (about line 595) runs whenever the snapshot holds a score, before and regardless of
`threshold`; a straddling variant then also lands in `refined` or `unanswered`. `LocalScore.above()` (line 365) has
no caller anywhere. `_refine` (line 463) asks the Atlas, checks `block.phred is None` (line 512), and appends only the
label to `refined` (line 518): the PHRED `atlas_client._Block.phred` returned is dropped. `VariantImpactResult`
(line 155) has no field for a side or a score, the attestation records counts only, and the CLI
(`cli/alphagenome_commands.py` about 238-250) prints counts. So with a threshold set, a caller learns how many
variants were scored, never on which side any of them falls, and a refinement is an Atlas request whose answer is
discarded. RM193(a)'s design said the opposite (`PROPOSAL_0_7_PT4.md`: "Where a caller needs a point and the interval
straddles their threshold, the Atlas resolves it").

**Why it matters to a host.** The registry runs this check offline on `/check?variant_impact=`. We cancelled our own
Atlas leg (registry branch `0.43`, `docs/ROADMAP.md`): a request made on our key, holding our one enrichment permit,
that returns only a count. We reopen it when a refined variant carries its outcome. A host cannot recover the side
itself for every row: `read_local_scores` and `LocalScore` are public, so authored coordinates work, but an rsID-only
row is placed by the private `_placements`/`_score_targets` (lines 217, 252), and a refined row would take a second
Atlas request.

**The ask.** When `threshold` is set, the outcome per scored allele, keyed by the positional label `read_local_scores`
uses (`_score_targets` expands one rsID into one target per placed ALT, which can fall on opposite sides): `above`,
`below`, or `straddles` (unresolved) from the snapshot, and the Atlas's side for a refined one. Where the terms allow
it, the number too: the snapshot's `[phred_lo, phred_hi]` (`alphagenome_avi`, Permissive) and the refined PHRED (Atlas
Output, `alphagenome_atlas` terms, non-commercial; RM193's "never as values" was about the Atlas's other scorers). We
found no recorded reason the side is withheld; if there is one, say so and we drop the ask. A per-variant
`ImpactFinding` kind would do as well as a field. A new public field, so your next minor; nothing on our side blocks on
it. Low priority: the lane holds 2,001 interval scores out of 41,474, the widest 0.0007 PHRED wide.
