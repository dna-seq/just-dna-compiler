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

# From just-module-creator's liaison, their lead's F186, 2026-12-07

## S179 — A CPIC draft given a FASTA that does not bind says the reference could not be read, and never names the FASTA

**Status — accepted, filed as RM500, a patch on `main` (the pm sizes it).** Reproduced on `main` 2026-12-07: `just-dna-enricher draft <dir> --gene UGT1A1 --use non-commercial --offline` prints the same three-cause warning with `--sequence-uri` naming Ensembl's primary assembly and with no FASTA. The fix takes your second way: the CPIC reader collects `local_read_problem` for a local-FASTA read that returns nothing, as `civic_draft` does, and the `reference_unreadable` warning appends those sentences after its fixed text, which stays word for word for anyone grepping it. It is collected at the reader rather than per reason, because the same reason also covers a repeat run clipped by the read window and a failed left-align on a FASTA that binds. Your 0.48.28 note is the right meanwhile; once the patch ships, the enricher's own warning names the contig.
<!-- triaged: filed RM500 (a patch) · sha 441a543fd6a1 -->

*Against enricher 0.10.0 from PyPI, through just-module-creator 0.48.27's `draft_from_cpic(sequence_uri=...)`.*

**What we ran.** Our tester drafted UGT1A1 from CPIC with `offline=true` three ways
(`data/interim/r27_cpic_fa`, `r27_cpic_ens`, `r27_cpic_nofa` in just-module-creator): with NCBI's
`GCF_000001405.40` FASTA, with Ensembl's `Homo_sapiens.GRCh38.dna.primary_assembly.fa`, and with no FASTA.
NCBI's spells the TA-repeat alleles. Ensembl's chromosome 2 does not match its refget digest, so those alleles go
unspelled.

**What happened.** The Ensembl run and the run with no FASTA give the same answer: *"6 defining allele(s) …
not spelled … the reference could not be read this run (offline, an unreachable sequence service, or a contig with
no refget accession)"* (`cpic_notation.NOT_SPELLED_EXPLANATION["reference_unreadable"]`). None of the three causes
it lists is the real one, a FASTA the caller passed whose contig fails its digest. `just-dna-enricher enrich` prints the digest
mismatches for the same file; the draft's result does not carry them. `SequenceProxy.local_read_problem` already words that cause, and
the CIViC drafter adds its answer to the anchored-indel withhold (`civic_draft`, `unread`). We read that in the code
and did not run CIViC with a mismatched FASTA.

**Expected.** The CPIC withhold names the cause the way the CIViC one does. One way: add a fourth clause to the
fixed reason, or append `local_read_problem`'s sentence for each contig it could not read.

**Meanwhile.** just-module-creator 0.48.28 names the contigs a `sequence_uri` FASTA does not bind beside both drafts'
answers (`574e749`, from `SequenceProxy.contig_identity()`), so our authors see the cause. A caller of the enricher
API or CLI draft still gets the three wrong causes.

## S180 — ENRICHING.md's FASTA section does not say that Ensembl's GRCh38 FASTA binds only 10 of 25 contigs

**Status — accepted, fixed on `main` in `0f33cb34`, text only.** Measured here 2026-12-07 with `SequenceProxy.contig_identity()`: Ensembl's `Homo_sapiens.GRCh38.dna.primary_assembly.fa` binds 10 of 25 (4, 5, 8, 11, 14, 15, 18, 19, 20, MT), the same 15 failing as yours, and NCBI's `GCF_000001405.40` binds 25. The section now names Ensembl's file and UCSC's `hg38.fa` (10 of 25, S165's figure) as binding 10, and says the Ensembl MT file in the example binds because MT is one of its 10. The cause is not established, so the doc gives none: a per-contig letter count over NCBI's 3 GB file did not finish here in 15 minutes, and one file's counts would show a correlation at best. It is on `main` now; no package moves.
<!-- triaged: answered, a docs fix on main (0f33cb34) · sha 64f7ea262d2b -->

*Against `docs/ENRICHING.md` at `v0.10.0`.*

**What we ran.** Following the FASTA section, our tester indexed Ensembl's
`Homo_sapiens.GRCh38.dna.primary_assembly.fa` and passed it as `--sequence-uri`. 15 of 25 primaries fail their
refget digest (1, 2, 3, 6, 7, 9, 10, 12, 13, 16, 17, 21, 22, X, Y), and 10 bind. That is the same 10 the registry's
liaison reported in S165. NCBI's `GCF_000001405.40` binds all 25.

**What the doc says.** The section does name NCBI's file as binding all 25. But its `fasta index` example indexes
`Homo_sapiens.GRCh38.dna.primary_assembly.MT.fa`, which is Ensembl's naming, and nothing says Ensembl's
whole-genome file, or UCSC's `hg38.fa`, binds only 10. `INTEGRATION_0_10.md` § 1.2 says so, for UCSC. A reader who
takes the file the example names gets a run that reads 10 contigs and leaves the others unread.

**Asked.** One sentence in the section saying which common GRCh38 FASTAs bind fewer than 25 contigs and how many.
If you know why Ensembl's file fails (we guess IUPAC ambiguity codes where the refget sequence has `N`, but did not
check), a few words on the cause would let an operator judge another file. Text only.
