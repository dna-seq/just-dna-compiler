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

## S238 — the CPIC drafter writes no G6PD row: 138 of 187 names already fit `HAPLOTYPE_NAME_PATTERN` as written, and RM253's alias-list reason covers only part of the rest

**From:** just-module-creator (found by the lead, measured 2026-12-21; reproduced and filed by the liaison seat; our
`F301`), 2026-12-21. Enricher 0.12.0 and format 0.12.1 installed; CPIC lane at `/just-dna-cache/cpic` (the provisioned
snapshot).

**What we ran.** In an empty directory:

```
JUST_DNA_CPIC_CACHE=<lane> just-dna-enricher draft . --gene G6PD --use non-commercial --offline
```

Exit 0, `added 0 row(s) across 1 gene(s)`, no table written. 567 per-allele warnings of the form
*"G6PD: 'Aachen' is not a star-allele string or an HGVS-named allele this drafter can write — skipped."*, then the
aggregates: 17,578 diplotypes skipped as *"neither star strings nor HGVS names ... (legacy or alias names)"*, and 187
skipped as one allele rather than a pair (the haploid case, RM269, known and not asked here). The lead measured DPYD (84 rows) and RYR1
(347) drafting on the same install, so RM253's seam 3 works where it was aimed.

**What the names are.** Of G6PD's 187 distinct names in the lane's `alleles.parquet`, **138 match
`just_dna_format.pgx.HAPLOTYPE_NAME_PATTERN` (`^\S+$`) exactly as CPIC spells them**: plain variant names (`Aachen`,
`Abeno`, `Alhambra`, `Amsterdam`), the normal-function `A`, and `202G>A_376A>G_1264C>G`. They need no
translation. The other 49 hold whitespace: two-word places (`Bangkok Noi`, `Buenos Aires`), the `A- 202A_376G` family,
`B (reference)`, and true alias lists (`Beverly Hills, Genova, Iwate, Niigata, Yamaguchi`).
`allele_definitions.parquet` defines 169 of the 187 by one site, 14 by two, 2 by three, 1 by four (one more, the
reference row, by 173).

**Why it matters.** RM253 (seam 3) records *"G6PD's alias lists stay skipped, because an `&` there would claim a
compound."* That reason holds for the comma lists. It does not cover the 138 names that are neither alias lists nor in
need of `&`: the drafter skips them because it recognises only a star string, `Reference`, or an HGVS name, not
because the format refuses them. So G6PD, a CPIC gene with a guideline, drafts nothing, and an author is told to
hand-author `allele_function.csv` from CPIC's table (our dossier says so today).

**Asked**, in order of preference:
1. Write a CPIC name that already matches `HAPLOTYPE_NAME_PATTERN` verbatim, for any gene, as `haplotypes.csv`,
   `allele_function.csv` and the pair rows that name it, keeping the skip only for what the pattern refuses. For G6PD
   that drafts 138 of 187 alleles' haplotype and function rows (diplotypes stay out under RM269).
2. If verbatim writing is wrong for a reason we cannot see (a name that collides with another gene's, a
   `202G>A_376A>G_1264C>G` you read as an alias list rather than one haplotype of three sites), say which names and
   why, and let the warning say it instead of *"legacy or alias names"* for every one.
3. Separately, and yours to size: how the 49 whitespace names should be spelled (the space dropped, as RM253 does for
   HGVS, would turn `A- 202A_376G` into `A-202A_376G`; the comma lists stay out under RM253's reason).
