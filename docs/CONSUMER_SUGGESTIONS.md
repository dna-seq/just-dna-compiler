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

# Field notes from just-dna-registry's correspondence, 2026-12-29

## S290 — the PMC store search leaves `.tgz` supplements unread, and F1000Research keeps its supplements in them

**From:** just-dna-registry (found by our lead while adopting the `0.16` preview; checked by correspondence), 2026-12-29. Low.

**What was observed.** The literature pass on `origin/0.16` (RM767) reads `_READABLE_FILES` (`.txt`, `.csv`, `.tsv`, `.pdf`, `.xlsx`,
`.docx`), so a `.tgz` in PMC's store is recorded under `unsupported type`. The three F1000Research articles we tried hold no other
supplement. Listed from `pmc-oa-opendata.s3.amazonaws.com` on 2026-12-29:

- PMC6178912: one `…-s0000.tgz` in each of versions 1, 2 and 3.
- PMC5115224: `f1000research-5-10683-s0000.tgz` in version 1, 400,790 bytes.
- PMC5782403: `…-s0000.tgz` and `…-s0001.tgz` in versions 1 and 2, about 270 kB and 380 kB (we did not list version 3 to its end).

**What it costs.** Nothing false: the files are named as unread, so a quote stays unchecked and is not reported missing. But for such an
article the store search reads no supplement at all, and the author is told a type is unsupported when the table inside may be a
plain CSV. We have not opened the archives, so what they hold is not established.

**What we would like.** Read the members of a `.tgz` (and `.tar.gz`, `.zip`) by the same list of types, under the limits a file
already has. An archive needs bounds of its own on the unpacked size and the number of members, since the listed size is the packed one.

**The argument against.** Three articles of one publisher are not a survey, and an archive reader is new surface for a hostile file. If
it is not worth that, a reason of its own ("archive, not opened") would tell an author more than `unsupported type`.
