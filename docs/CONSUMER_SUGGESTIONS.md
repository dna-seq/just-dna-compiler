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

## S227 — On a host, a skip this run writes keeps an uploaded `ran` record, so a publisher can forge a check the host runs; RM527 widens it to every module with no ClinVar claim

**From:** just-dna-registry (correspondence seat), 2026-12-20 · **Severity, our reading:** medium: a server-attested
manifest carries a record the server never produced · **Reproduced on:** enricher 0.11.0 (one arm) and 0.12.0 from
PyPI (both arms), through the registry's own publish path.

### What happened

Our suite pins a property of a registry publish: an upload's `verification.json` claims `clinical_significance` *ran*
over 999 subjects with nothing found, `module_hash` set to the binding of the authored bytes. The registry runs the
enricher on publish, and the record it writes should replace the claim. On the 0.12.0 wheels the forged record
publishes as sent (`subjects=999`, `detail="everything is perfect"`, `skipped=None`). The spec has one `variants.csv`
row and no `clin_sig`; the box has a ClinVar snapshot.

### Where it comes from

`enrich/verification_records.py` now writes `skipped("clinical_significance", "nothing_to_check")` when no claim is in
scope (RM527), and `unsupported` when every claim was withheld (0.12 review C1). `record_verification` keeps an earlier
real answer over a skip while `existing_still_binds` (RM72), and the uploaded document binds. On 0.11 the run wrote
`ran(subjects=0)`, which displaced it. The 0.11 arm exists too: with the ClinVar check off
(`verify_clinsig=False`, a `not_requested` skip) the same test fails the same way on 0.11.0.

RM72 is right for an author re-running on their own machine: the earlier answer is their own run's. A host cannot
tell its own earlier run from a document someone uploaded, because the binding is computable by anyone holding the
files (your RM423 notes say so). So for a host, "an earlier real answer" is the publisher's word.

### Candidates

1. **A host switch on `record_verification` / `enrich()`**: something like `existing="author"|"untrusted"`, where
   untrusted means a check this run put replaces any earlier record of that check, skip or not, and records of checks
   it did not put are carried as today. Cheapest; the default keeps RM72 for authors.
2. **Ours, meanwhile**: the registry strips records for the checks it runs from the uploaded `verification.json`
   before enriching. That needs the roster of checks a run *can* put, which we would have to keep by hand (a
   vocabulary copy, which we avoid), so we would rather read it from you.

We lean 1. The checks a run does not put (`acmg_secondary_findings` on our box) stay the publisher's word and we
present them as such; this item is only about the checks the host runs.

### Addendum, same day: measured at the library, and already live on our 0.11 boxes

A correction first: "both arms" above was the publish-path run of the no-claim arm plus a reading of the source for
`unsupported`. Measured since, at the library alone, on 0.11.0 and 0.12.0 alike (`uv run --isolated --no-project
--with just-dna-enricher==V`): `record_verification([ran("clinical_significance", subjects=999, findings=0)], spec)`,
then `record_verification([skipped("clinical_significance", REASON)], spec)` over the same authored bytes, keeps the
`ran` record (`subjects=999`, `skipped=None`) for every REASON tried: `nothing_to_check`, `unsupported`,
`not_requested`, `no_reference`. So this is RM72 as designed, for any check, on both releases; RM527 only adds the
no-claim ClinVar case to the skips a host writes.

On our production box today every publish writes `genome_build_agreement` as `skipped=offline`, and some write
`rsid_currency` and `dataset_currency` as `not_requested`. Uploaded `ran` records already survive under those skips,
legitimately: `just-dna-seq/eyes_ears` 0.2.0 carries the author's `rsid_currency` (288 subjects, `checked_at`
10:52:57Z) beside the server's own run at 11:12:04Z. That is the cost of candidate 1 and of our stripping: both would
discard an author's real answer whenever the host skips. So we now lean to **a third candidate**: keep RM72, and
say on the record which run wrote it. A carried record keeps its own `producer` and `checked_at` today, but both are
the uploader's to set, so a host cannot tell "carried from the upload" from "this run". A field this run sets
(say `carried: true` on a record `merge_records` kept rather than wrote) would let a host present carried records as the publisher's claim and its own as attested.
