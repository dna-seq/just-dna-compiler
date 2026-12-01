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

## S171 — a pseudoautosomal variant authored on Y is judged `different_event`, and strict compile calls it a "reference disagreement"

*Filed 2026-12-01 by just-module-creator (liaison seat; found by its tester as their F183). Severity for us: low.*

**What we ran.** Enricher and compiler 0.9.0 from PyPI. `lookup_variant(rsid="rs137852556")` (SHOX,
PAR1) lists X:640851 and Y:640851 as two equal loci ("a pick among equals"), so an author may take
either. Authored as `Y,640851,C,T`:

- enrich writes `resolution.csv` at X:640851 with `authored_event: different_event`,
  `judged_coordinate: Y:640851:C`;
- `compile(strict=True)` refuses: "rs137852556 authored as Y:640851:C, but the resolution table maps it
  to ['X:640851:C'] (reference disagreement). ... Fix one of the two, or compile without strict." (We
  reproduced this on a copy; the polygon's `registry_check` blocks with the same text, per the tester.)
- best-effort compiles with `rsid_coordinate_disagrees` and keeps the row at Y, the spelling your own log
  says could match nothing in a standard GRCh38 analysis set.

**What we expected.** The refusal is right: X is what a VCF carries. The reason is not: it is one place
spelled on two contigs, as your `resolution.csv` doc says of the Y twin. Read in `events.authored_event`:
the contig is compared by `normalize_chrom` and `names_event` is then asked over the X locus's ALTs with
`chrom="Y"`, so the PAR twin reads as another variant; `vrs.in_pseudoautosomal_region` is not consulted.
Nothing tells the author the fix is the X spelling. The X copy and an rsID-only copy compile strict and
clean.

**What we do meanwhile.** Nothing in code; our enrich report passes the verdict through as written.

**Candidates.** In `authored_event`, when the authored contig is Y and the locus is the X partner inside
a PAR (or the reverse), a verdict of its own (or `same_event` with a PAR note), and in the compiler a
sentence naming the case: "authored on Y inside a pseudoautosomal region; a VCF carries it on X: author
X:640851". Smaller: keep the refusal and change only the wording. Also seen: two rows for the rsID, one
on X and one on Y, are refused by lint as "duplicate of row 0 — same key", which is right for one place;
saying the rows differ only by contig would help.

## S172 — `placement_verdict` reads `unplaced` on every multi-allelic row, though the witness holds the authored allele

*Filed 2026-12-01 by just-module-creator (liaison seat; found by its tester as their F185). Severity for us: low.*

**What we read.** Your own reference example `hfe_hemochromatosis/resolution.csv` (0.9.0): every
single-ALT row reads `same_event` (6) and every multi-ALT row `unplaced` (4), among them rs1800562 at
6:26092913 G>A,T, which ClinVar holds as G>A, 2 stars. Our SHOX probe repeats it: rs137852556 at
X:640851 C>A,G,T reads `unplaced` while ClinVar holds C>T, the allele the row authors.

**The two texts disagree.** `vocab.py` and `ResolutionRow.placement_verdict` say `unplaced` means "the
witness holds no placement of this allele". `placement.compare_placements` says, and does, the other
thing: "a written row reads `same_event` only when every one of its ALTs was placed the same by a
witness — an ALT no witness holds makes the row `unplaced`". So the verdict is about the site's whole
ALT list, and a multi-allelic site (most of them, from the Ensembl lane) can never read `same_event`
when ClinVar holds one allele.

**Why it matters.** Nothing gates on it today. Your RM449 answer proposes `same_event` as a tie-breaker
for an indel genotype two spellings host, which a multi-allelic site would then lose for the wrong
reason, and a reader of the row takes `unplaced` as "no second authority" for the allele the module is
about.

**What we do meanwhile.** Nothing.

**Candidates.** (a) Judge the row on the alleles the subject authored (or whose genotypes it names), with
the whole-site verdict kept if wanted under another name. (b) At least align the vocabulary's sentence
with the code: "`unplaced`: some ALT at this locus has no witness placement".

**Narrower than the title, 2026-12-01 (a control by our tester after filing).** Not every multi-allelic
row: one whose every ALT the witness holds reads `same_event`. rs421016 (GBA1, 1:155235252 A>C,G; ClinVar
holds both A>C and A>G) reads `same_event` on 0.9.0, while rs137852556 (C>A,G,T; ClinVar C>T and C>G, not
C>A) and rs137852552 (X:641037 C>A,T; ClinVar C>T only) read `unplaced`. So the rule is the one
`compare_placements` states, every ALT at the site, and the defect is a row reading `unplaced` because of
an ALT the module does not author. The candidates stand.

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
