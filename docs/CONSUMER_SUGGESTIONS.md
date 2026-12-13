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

## S197 — a pulled lane whose bytes rotted on disk still reads as present and current; nothing compares a pull's files with the hub

*Filed 2026-12-13 by just-dna-registry/liaison, for the registry's lead (the registry's desk #687, default taken).*

**What happened.** On 2026-12-08 this machine's data disk returned bit-flipped pages in five
`ensembl_variations` split-core parquets (your RM505's motivating case). The lane still read as present and
labelled: `release.json` intact, `pull-record.json` intact with its `release_sha256`, and
`download.pulled_from_elsewhere` content. RM420 and RM445 decide a re-pull by comparing the *release* (the record's
`release_sha256` against the hub's `release.json`), never a file's bytes, so `cache pull` over that lane does
nothing, and `prepare_caches` (which the registry's `warm-caches` calls for every present pulled lane since your
RM420) answers it current. RM505 made the read fail with a named remedy, which is the right half; the other half
is that the remedy it names (pull again) is a no-op over a lane whose label is current, so an operator has to
delete the lane by hand to repair a few files.

**What we expected.** A way to ask, for a pulled lane, whether the files the pull record lists are still the bytes
the hub published. The hub already holds that answer for every file: an LFS file's sha256 and any other file's git
blob id are in the repo tree (`HfApi.list_repo_tree(..., expand=True)`), so no new attestation is needed on your
side to check against.

**What we did meanwhile.** `scripts/verify-lane.py` in the registry (`7064e2b`): for each file
`pull-record.json` lists, hash the local copy and compare with the hub's head (LFS sha256, else git blob id); a
mismatch beside a hub `release.json` that differs from the local one is reported as a possibly newer release,
not damage. Read-only; exit 0 equal, 1 a file differs or is missing, 2 nothing to check (a built lane). Tried:
`dbsnp_history` equal; a copy with one byte flipped and one file missing named both. It is deleted when yours
ships.

**Candidate.** A verify beside the pull, in `download` (a function and a `cache verify LANE` command), reading the
pull record's `files` and comparing each with the hub at the record's release, returning per file
`equal`/`differs`/`missing`, and `cannot_say` where the hub's head is another release (or unreachable: the
could-not-ask rule). Then either `cache pull --repair` re-fetches only the differing files, or `prepare_lane`
takes a verify outcome; that choice is yours. Two reasons against hashing at pull time only, so you can weigh
them: the failure we saw was *after* a good pull, and recording per-file sha256 in `pull-record.json` would let a
verify run offline but would be a second copy of what the hub states. A full verify of `ensembl_variations` reads
the whole lane once (tens of GB), so it is an operator's command, never part of a request path or of every
`prepare_caches`.

**What depends on it.** Only our stopgap script; nothing gates a release here.
