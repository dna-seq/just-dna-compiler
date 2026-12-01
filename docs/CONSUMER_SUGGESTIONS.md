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

## S173 — `clinvar_draft` drafts the ACMG interpretation guideline as a study for the variant

*Filed 2026-12-01 by just-module-creator (liaison seat; found by its tester as their F184; our lead's call is that
this belongs in the drafter, not a filter on our side, since which citations are assertion-method papers is the
drafter's knowledge). Severity for us: medium.*

**What we ran.** Enricher 0.9.0 from PyPI, `draft_clinvar(genes=["SHOX"], min_review_stars=1)`: 60
`studies.csv` rows for 54 variants. 29 cite PMID 25741868 (Richards et al. 2015, "Standards and guidelines for
the interpretation of sequence variants") and 5 cite 26467025 (Karbassi et al. 2016, "A Standardized DNA
Variant Scoring System for Pathogenicity Assessments in Mendelian Disorders"). Both are methods papers a
submitter cites for how it classified, not evidence about the variant; the ACMG full text (98,087 characters,
PMC BioC) contains neither `SHOX` nor the rsIDs. Your own reference example
`hfe_hemochromatosis/studies.csv` carries 25741868 on 7 of its 33 rows.

**Why it matters.** Such a row reads as cited while witnessing nothing about the variant: the literature pass
confirms the PMID exists, and a reviewer counts it as evidence, the same shape as the title-as-quote of S54.
It also takes one of the `--max-citations` slots (default 3) a paper about the variant could have had; the
draft says "25 further ClinVar citation(s) not drafted".

**What we do meanwhile.** Nothing; we pass the drafter's rows through.

**Candidates.** (a) If ClinVar's own data tells assertion-method citations apart from evidence citations,
draft only the second at the citations step (`clinvar citations`). (b) Otherwise a short curated list of
classification-method PMIDs (ACMG/AMP 2015, its ClinGen refinements, Karbassi 2016 and the like) dropped and
counted, as the unusable-id citations already are, so the cap is spent on papers about the variant.
(c) At minimum, a warning naming how many drafted rows cite a methods paper.
