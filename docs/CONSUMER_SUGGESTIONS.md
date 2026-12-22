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

## S244 — `check_variant_impact`'s no-snapshot warning says the AVI snapshot is never fetched, but `cache pull` fetches it

*From just-module-creator (lead, auditing RM178; filed by its liaison), 2026-12-22. Enricher 0.12.0 installed; the
sentence unchanged on your main at `591360bc` (`alphagenome_check.py:451`).*

**What we read.** With no AVI snapshot provisioned, `alphagenome_check.check_variant_impact` takes the
`skip = "no_reference"` branch and warns: "AlphaGenome variant-impact check skipped: no AVI snapshot is provisioned.
Build one with `just-dna-enricher alphagenome build --input <the artifact you downloaded>`; it is never fetched,
because the source is behind an eligibility gate."

**What the package does.** The snapshot *is* fetched: `download.ensure_alphagenome_avi_snapshot` (RM198) pulls the
re-encoded snapshot from the Hub ("A pull, never a build", its docstring), and the `alphagenome_avi` `CacheLane` carries
`ensure=ensure_alphagenome_avi_snapshot` and `publish_repo='just-dna-seq/alphagenome_avi'`, with
`ensure_takes_declared_use=False`. So `just-dna-enricher cache pull --only alphagenome_avi` (about 30 GB by the lane's
`approx_mb`) provisions it with no download under the sign-in. Only the 88.5 GB source artifact is never fetched, which
is what `CacheLane.unbuilt` says.

**Why it matters.** The warning is the one place an author meets the gap, and it routes every reader to the path
only an eligible holder of the source can take. A reader who cannot accept the sign-in concludes the check is
unavailable to them, while the published lane would serve them.

**Asked.** Name the pull in that sentence (`cache pull --only alphagenome_avi`, or `cache prepare`), keep the
`alphagenome build --input` route as the alternative for a holder of the artifact, and say that only the source is
behind the gate.

**What we did meanwhile.** Our `check_variant_impact` reading names `provision_caches(lanes=["alphagenome_avi"])` and
says only the source artifact is never fetched (our `d9afa3a`). Our next step names your sentence as the older one, so
nothing of ours breaks when the wording changes.
