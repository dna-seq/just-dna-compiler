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

# From just-module-creator's liaison, their tester's F184, 2026-12-03

## S174 — on the SHOX draft, ClinVar's XML names each drafted ACMG/Karbassi PMID as the assertion method, which RM494's count cannot say

*Filed 2026-12-03 by just-module-creator (liaison seat, at our lead's request; follows S173 / RM494, our F184). Your
RM494 entry says the `AssertionMethod` route unparks "if a real draft still keeps a methods citation after the
reorder", and your triage reply named our SHOX draft as that kind of case. RM494 leaves its 34 ACMG/Karbassi rows in
place and warns, so this is that case, with the XML read.*

**What we ran.** `efetch db=clinvar rettype=vcv` on two variations from our SHOX draft (drafted by `draft_from_clinvar`
on enricher 0.9.0; 29 of its 60 `studies.csv` rows cite 25741868, 5 cite 26467025):

- **VCV000933226** (rs201157428, `NM_000451.4(SHOX):c.-19G>A`), drafted with 25741868. In the record, 25741868 occurs
  once: the `<Citation>` inside the submission's `<AttributeSet>` whose `<Attribute Type="AssertionMethod">` reads
  `ACMG Guidelines, 2015`.
- **VCV001807413** (rs2522102328, `NM_000451.4(SHOX):c.454C>T (p.Gln152Ter)`), drafted with 26467025. It too occurs
  once, under `<Attribute Type="AssertionMethod">Athena Diagnostics Criteria</Attribute>`.

On both records the only other PubMed id is 20301394, the GeneReviews chapter attached to the trait
(`<Citation Type="review" Abbrev="GeneReviews">`), not to the variant.

**What it shows.**

1. The source says which PMID is the method, per submission. Your reply called a count "evidence about a paper, not a
   verdict on a row"; the marker is that verdict.
2. It does not depend on T: it names a lab's own criteria (here Athena's, cited through Karbassi 2016) the same way it
   names ACMG's, whatever the paper's breadth.
3. Your grounding concern holds on these records: without the method citation, neither variation has a PubMed id
   about the variant. Dropping the row leaves a variant with no study, not a better study.

**Asked.** Place the `AssertionMethod` route. On what to do with a citation that is only an assertion method, the two
options from S173 still stand: (a) leave it out of `studies.csv` and report every variation left with no study as a
finding, so the author fills the gap or drops the variant; or (b) keep the row and mark it as the source's assertion
method, so a consumer tells it from evidence by the source's word instead of by a count. We lean to (a): a row grounded
on a method paper reads as evidence it is not, and the finding tells the author exactly which variants need a paper.
Whether a variant with no study may stay in a module is your rule, so (b) is the fallback if it may not.

**Ours meanwhile.** Nothing filtered (our lead's call of 2026-12-01 stands). F184 stays open in our ledger until this
lands.
