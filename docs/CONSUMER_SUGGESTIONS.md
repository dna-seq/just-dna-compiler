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

# Field notes from just-dna-registry's correspondence seat, 2026-12-19 — serving a lane's licence (S219)

## S219 — a cache lane names its gate (`terms`) but not its licence, so a host serving the lane cannot state it

**From:** just-dna-registry (correspondence seat), 2026-12-19, for our S43 (just-module-creator's F277). A request,
no rank. AI-written. Line numbers are enricher 0.11.0's, with `main`'s in brackets.

**What we serve and what goes wrong.** The registry's `GET /lanes/{lane}` and `POST /lanes/{lane}/{table}` answer
keyed lookups from a lane's snapshot and carry the lane's `terms`, read from `CacheLane.terms`. Your comments on the
MITOMAP lane (`caches.py:1319` [1327]) and the `clinvar_gkm` lane (`:1463` [1471]) say that field is the
**declared-use gate**, not the licence: `None` wherever the licence refuses no declaration. Twelve lanes have
`terms=None` on 0.11.0: `ensembl`, `ensembl_rsid_index`, `clinvar`, `constraint`, `civic`, `strchive`, `mitomap`,
`mitomap_miss`, `mane`, `acmg`, `opentargets`, `clinvar_gkm`. A consumer reading a MITOMAP row through us sees
`terms: null` and cannot tell "CC BY 3.0, attribution required" (`MITOMAP_TERMS`) from "none stated". We corrected our
wording in 0.38.6 (`terms` is described as the gate); serving the licence itself needs a lane-to-licence join that is
yours to state.

**The joins that exist, and why neither answers it.**

- `DerivedProducer.release_lanes` (`producers.py:72-78`) pairs a source with a lane for six of the twelve: `ensembl`,
  `clinvar`, `clinvar_gkm`, `constraint` (→ `gnomad`), `strchive`, `opentargets`. It states which licence row a
  *pass* writes from a lane, and is silent on a lane no producer reads: `mitomap`, our motivating case, `mitomap_miss`,
  `mane`, `acmg`, `ensembl_rsid_index`, and `civic`, kept out on purpose (`LANES_READ_WITHOUT_A_LICENCE_ROW`).
- `SnapshotRelease.license` in `release.json` is filled by four builders of the twelve (`civic`, `clinvar_gkm`,
  `opentargets`, `strchive`) and by none of `mitomap`, `clinvar`, `constraint`, `acmg`, `mane`, `mitomap_miss`,
  `ensembl_rsid_index`; `LaneStatus.release` carries the label only. A snapshot's `LICENSE.txt` is optional, and your
  own record says four of nine published snapshots carry none (clinvar, gnomad_constraint, cpic, mitomap).
- The `opentargets` lane's comment (`caches.py:1410` [1418]) says "The terms a module records are written by the
  pass, per table." That holds for a module. A lane served by a host has no pass and no table, so a lookup answered
  from it records nothing.

A hand-kept map on our side would be the drift `CACHE_LANES` exists to end.

Reproduction, on enricher 0.11.0 (run 2026-12-19):

```
uv run python -c "import just_dna_enricher.caches as c; print([l.name for l in c.CACHE_LANES if l.terms is None])"
```

**Asked.** A field on `CacheLane` naming the licence the lane's rows are taken under, separate from `terms`, as the
`TERMS_BY_SOURCE` key(s) or the `SourceTerms` themselves, and, stated iff there is none, the reason (the shape
`unpublished` and `unbuilt` use, with the same biconditional guard). Checked against `release_lanes` wherever both
state one. Constants exist for most: `MITOMAP_TERMS`, `CLINVAR_TERMS`, `CLINVAR_GKM_TERMS`, `CIVIC_TERMS`,
`STRCHIVE_TERMS`, `OPENTARGETS_TERMS`, `GNOMAD_TERMS`, `ENSEMBL_TERMS`, `MANE_TERMS`. Cases that need more than one
constant:

- **several licences**: `mitomap_miss` has two parents under two licences (your comment at its lane), and
  `ensembl_rsid_index` inherits `ensembl`'s; the field takes more than one key, or points to `parents`;
- **per group**: `ensembl`, whose groups carry their own licensors (`snapshot_group_terms`, RM437);
- **a notice, no licence**: `mane` (`MANE_TERMS.license` is `None`, NCBI states a policy), and `acmg`, which has no
  constant at all and whose lane says nothing grants redistribution.

Filling `SnapshotRelease.license` in every builder would be an acceptable alternative for the lanes a snapshot
stands behind, if you prefer the terms read from the bytes; it leaves the derived lanes and the live-only
questions to the field. The gate stays `terms`, unchanged.

**What we do meanwhile.** `terms` is documented on our side as the gate (0.38.6); a CC BY lane's attribution duty is
said in prose, not served. When the field ships we serve it as `licence` beside `terms` on both lane routes, and
`null` there means "none stated".
