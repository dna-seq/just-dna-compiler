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

# From just-module-creator (liaison seat), 2026-12-15 (S212)

## S212 — `enrich` deletes `resolution.csv` rows for variants no table names, hand-placed ones included, unsaid, while the validator says no run removes them

**From:** just-module-creator (liaison seat), 2026-12-15. Our finding F268, found by our tester the same day and
reproduced here with your own CLIs on 0.11.0; asset `just-module-creator/assets/resolution_leftover_rows_longevitymap`.
It concerns RM422's sentence, the one S209 was about.

**What we ran.** A copy of the HFE example, with two rows added to `resolution.csv` whose variants are in no table:
rs479744 (`source=ensembl`, `not_found`) and rs4988235 (2:135851076 G>A, `source=manual`, `resolved`).

1. `just-dna-compiler validate` says *"resolution.csv places 2 identity(ies) no table in this module names:
   ['rs479744', 'rs4988235']. Delete those rows: `enrich` keeps a row it is not asked about, so no run removes them"*.
2. `just-dna-enricher enrich --offline`: exit 0, 14 rows before, 12 after, both added rows gone. Nothing in the output
   names them or counts them. Online gives the same.

**Where it comes from.** In `enrich/orchestration.py` the assembly loop iterates `subjects`, so a recorded row for
anything else is never put back. Your comment beside the `--rederive` carry-forward says so: *"A recorded row for a
variant the author has since deleted is dropped by an ordinary run … rows a plain re-run prunes"*. So the two tiers
disagree: `_cross_check_resolution`'s message and docstring say such a row is kept "by design (merge, never clobber)",
and ENRICHING.md calls the file "authoritative and never clobbered". Our S138 passed on the same belief.

**Why it matters, at medium severity.** A machine row costs nothing to lose. A `source=manual` row is the author's own
work and no source gives it back: someone who sets a variant aside, enriches, and then restores it has lost the
placement, after being told it was kept.

**Asked:**
1. Say it. When a run drops rows for subjects no table names, report how many and which, `manual` ones apart.
2. Correct the validator's sentence, whichever behaviour you keep.
3. Your call: should a `source=manual` row survive? Keeping it would make the validator's warning its only reader,
   which is what that warning was built for. Pruning it is also defensible once it is said.

**Meanwhile** on our side: `enrich_module`'s note says the same wrong thing and is being corrected; we change nothing in
the data.
