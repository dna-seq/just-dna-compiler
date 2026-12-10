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

## S184 — S180's cause, measured: the 15 contigs that fail are the ones where GRCh38 carries IUPAC codes, and Ensembl writes N there

*A follow-up to S180 (answered, `0f33cb34`), whose answer says the cause is not established. Against the same two
files: NCBI's `GCF_000001405.40` and Ensembl's `Homo_sapiens.GRCh38.dna.primary_assembly.fa`.*

**What our tester measured** (2026-12-08). NCBI's GRCh38 carries 99 IUPAC ambiguity codes (letters other than
A, C, G, T and N), and every one of them sits on one of the 15 primaries that fail their refget digest in Ensembl's
file (1, 2, 3, 6, 7, 9, 10, 12, 13, 16, 17, 21, 22, X, Y). The 10 that bind carry none. At those positions Ensembl's
file has `N`. So the bytes differ by design, a different spelling of the same assembly, and Ensembl's file can never
match the refget digests on those contigs. NCBI's file binds all 25, so its bytes are the ones the digests were taken
over.

**A caution on our own disk.** The data disk these files sat on was found returning bit-flipped pages that week, and
our copy of Ensembl's `.fa` is damaged on chr1 and chr10. The mismatch on the other 13 contigs does not depend on
that, the IUPAC count was read from NCBI's file, which still binds all 25, and S165 saw the same 10 with UCSC's
`hg38.fa` on another machine.

**Ask.** If you want ENRICHING.md to give the cause, one clause after "binds 10 of 25" would do: *"GRCh38 carries IUPAC
ambiguity codes on the other 15, which these files write as N."* Whether UCSC's `hg38.fa` does the same we have not
checked; S165's file would tell. If you would rather not state a cause you have not reproduced, this note is the
record.

---

## S185 — `enrich()` opens the `dbsnp_history` lane with no `<lane>_cache` parameter, so a host cannot hand it the copy it provisioned

*From just-dna-registry's liaison, read at 0.11.0 (`65c7dd08`, and the PyPI wheels).*

**What happens.** `enrich()` takes a path for each snapshot lane it opens: `ensembl_cache`, `clinvar_cache`,
`pubmind_cache`, `civic_cache`, `clinvar_gkm_cache` (`enrich/orchestration.py:260`). RM501's lane is opened too, by
`dbsnp_history.lookup_history` (called at `orchestration.py:1295`), but through
`resolve_dbsnp_history_reference.inspect()` with no argument, so it is always found by the lane's own ladder
(`JUST_DNA_DBSNP_HISTORY_CACHE`, then the cache base). There is no parameter to pass.

**Why it matters to a host.** A host that configures where each lane lives passes that path to `enrich()` and
never relies on the ladder; for this lane the only route is to export `lane.env_var` into its own process before
the run. Where the two disagree, `cache status` reports the lane present and an offline re-derive reads another
copy, or none, and nothing in the run says which (the report names `dbsnp_history_release`, not the place). A
host's guard that holds the lanes it passes to `enrich()`'s `<lane>_cache` parameters also stays green while the
run opens one more lane than it passes.

**Ask.** `enrich(dbsnp_history_cache: Path | None = None)`, threaded to `lookup_history` and to
`inspect(dbsnp_history_cache)`, the same contract as the other five (`None` keeps today's ladder). If the lane is
meant to stay ambient, one line in ENRICHER.md saying so would let a host export the variable on purpose.
