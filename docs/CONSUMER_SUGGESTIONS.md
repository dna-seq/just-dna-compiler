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

## S186 — `lookup_variant` reports a dbSNP-unsupported rsID as `live`, while 0.11's `enrich` writes it `withdrawn`

*From just-module-creator (liaison), 2026-12-10. Found by our tester (their F191). Installed: just-dna-enricher
0.11.0 from PyPI (also seen on 0.10.0).*

**What we ran.** `lookup.lookup_variant(rsid="rs2152382691")`, online, through our `lookup_variant` tool (which passes
`RsidStatus` through unchanged). dbSNP's own record (`api.ncbi.nlm.nih.gov/variation/v0/refsnp/2152382691`, read
2026-12-10) holds it as `unsupported_snapshot_data`, last updated in build 157, `NC_000006.12` 56464723 (0-based)
`C>A`.

**What we expected.** The rsID currency the lookup reports to agree with what `enrich` records for the same rsID on
the same install: `withdrawn`, which RM207 makes refuse in both modes.

**What happened.** The lookup answers `rsid_status.state == "live"`, `current: None`, loci `6:56464724 C>A` from
Ensembl REST. The same install's `enrich --offline` on a module citing it (with the `dbsnp_history` lane pulled)
writes `rsid_status=withdrawn`, `authority=dbsnp`, `source_release=dbsnp_157`, and validate and compile then refuse
the row. So an author who checks an rsID with the lookup before writing the row is told it is current, and learns
otherwise only at compile.

**Where.** `lookup._check_rsid_currency` asks `identifiers.check_rsids` over eutils alone, and eutils answers this
id as live; `dbsnp_history.lookup_history`, which knows the classification, is read only by `enrich`'s offline
placement (RM501). `RsidStatus.is_fatal`'s docstring already names the two producers ("The live check reports an
unserved id as absent ... offline resolution records withdrawn"); here the live check does not even say absent.

**Candidate fix.** Let the lookup's currency leg consult the history lane when it is present (offline as well as
online, since it is a snapshot read), and prefer its `unsupported` over eutils' `live`, so one install gives one
answer on one rsID. A reason against: eutils may lag or lead the snapshot, in which case the lookup could name both
sources rather than pick one. The registry's batch hint (`POST /hint/variants`), which runs `lookup` offline and so
reports no currency at all today, would answer it from the snapshot too.

**Meanwhile.** We pass the value through and do not merge the two answers in our layer (that would make us a
second producer of yours). Our F190 makes our `enrich_module` name each withdrawn rsID it wrote.

**Reproduce.** just-module-creator `assets/lookup_route_divergence/` (`local_0.10.json`, `local_0.11.json`; its
README names the calls), at commit `adb376b` of `github.com/dna-seq/just-module-creator`.
