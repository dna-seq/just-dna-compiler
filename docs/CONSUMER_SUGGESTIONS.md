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

## S183 — Online, a local FASTA replaces the remote reference for every contig, so a contig it does not bind is read from nowhere

*Against enricher 0.10.0 from PyPI, through just-module-creator 0.48.28's `enrich_module` and
`draft_from_civic(sequence_uri=...)`, online. Related: S165 (which contigs a FASTA binds), S179/RM500 and S180.*

**What we ran.** Our tester ran the same two calls online twice: with no `sequence_uri`, and with Ensembl's
`Homo_sapiens.GRCh38.dna.primary_assembly.fa` (15 of 25 primaries fail their refget digest, as S180 measured).

| call, online | no `sequence_uri` | Ensembl's FASTA |
|---|---|---|
| `enrich` on a CFTR module with a shifted indel (chr7) | `vrs_minted: 3`, `ref_checked: 2`, the indel gets `ga4gh:VA.1XMYiWeH-zAzuRLwPcJGQaQ1MHV5Sf0n` | `vrs_minted: 2`, `ref_checked: 0`, `ref_not_checked: unreachable` ("local FASTA: 7 digest mismatch"), the indel has no VRS id |
| CIViC draft, `--gene VHL` (chr3) | 204 `variants.csv` rows | 170 rows; `anchor_base_unreadable: 39` ("local FASTA: 3 digest mismatch"); the 34 missing rows are all indels |

**What we read.** `SequenceProxy.proxy()` returns `FastaReference(self.uri)` whenever the URI is a local FASTA,
and builds `create_dataproxy` only otherwise. `offline` is not consulted on the FASTA path. So a networked run that
is given a FASTA reads nothing remote, and a contig whose digest fails gets no bases at all. ENRICHING.md's FASTA
section (after `0f33cb34`) says a run given Ensembl's or UCSC's file "leaves the other 15 contigs unread", which
is accurate, but it does not say that this holds online too, where the same run without the file would have read
them.

**Why it matters.** Passing a FASTA reads as "use local bases where I have them". An author who adds it to a
networked run, to save requests or to be safe, loses indel rows and reference checks on exactly the contigs the
file cannot serve, and nothing tells them the run would have done better without it.

**Ask, either way.**
1. Online, read a contig the FASTA does not bind from the remote reference (`DEFAULT_SEQREPO_URI`, or a second
   URI), and name the source per contig in the report, so `ref_checked` and minting match a run with no FASTA on
   those contigs. Offline stays as it is.
2. If one URI meaning one source is deliberate, say so in ENRICHING.md's FASTA section: online, a FASTA replaces
   the remote reference on every contig, so a contig it does not bind is read from nowhere, and a run that can
   reach the network does better without a partial FASTA. RM500's new withhold text could then say the same.

Our own warning says a row on an unread contig is "treated as if no FASTA were given", which is true offline
only; that wording is ours to fix, and is tracked on our side.
