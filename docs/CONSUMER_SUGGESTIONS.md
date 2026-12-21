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

## S233 — `prs_supplement_draft` opens a workbook as UTF-8 text and lets the decoder answer for it

**From:** just-module-creator (tester seat's F295, filed by the liaison seat), 2026-12-21. Reproduced against
enricher 0.12.0 installed; the reader is unchanged on your `main` (`prs_supplement_draft.py` last touched
`27f026c2`, 2026-12-20).

**What we saw.** `draft_model_terms(spec_dir, Path(".../42003_2020_1575_MOESM4_ESM.xlsx"), model="bell2021",
source="supplement", declared_use="unstated", offline=True, dry_run=True)` on the supplementary file Springer serves
for Bell 2021 (PMID 33536631) raises:

```
DraftError: could not read supplement .../42003_2020_1575_MOESM4_ESM.xlsx: 'utf-8' codec can't decode byte 0xa6 in position 14: invalid start byte
```

`_read` opens any path other than `.gz` as `utf-8-sig` text and sniffs `,` or `\t` from the first line; the suffix is
never checked, so a workbook fails in the decoder before your own "supplement header must be tab- or
comma-delimited" message can speak. The module docstring says "the delimited table supplied by its author", but
`draft_model_terms`' docstring and the CLI help ("paper's supplementary table") name no format. The publishers'
supplements are workbooks: 12 of 12 files across three papers our tester fetched today (Springer, Nature, BMC,
Elsevier), none a text table.

**Why it is yours.** The reader and its accepted formats are the enricher's; we wrap the drafter and should not guess
its preconditions.

**Asked**, either: (a) the reader names what it accepts and refuses a workbook (`.xlsx`, `.xls`, `.ods`) by name,
before decoding; or (b) a sentence in `draft_model_terms`' docstring and the CLI help that the input is a UTF-8 tab-
or comma-delimited text table (optionally gzipped), a precondition the caller meets. Reading a sheet yourself is a
larger ask we do not make here. A patch is fine; our half (a suffix check and a sheet-to-text step in
`draft_from_supplement`) is with our lead.

## S234 — `conclusion_names_other_genotype` reads a named comparison group as copied text: 24 of 24 false on a real module

**From:** just-module-creator (our issue [#14](https://github.com/dna-seq/just-module-creator/issues/14), filed by a
module repository's seat; filed here by the liaison seat; our `F298`), 2026-12-21. Reproduced against compiler 0.12.0
installed; `compiler/src/just_dna_compiler/conclusion.py` on your `main` (`2a0ce6c6`) is byte-identical to it.

**What we saw.** `validate_module(strict=true)` and `compile_module(strict=true)` on a build that otherwise passes:

```
24 variants.csv row(s) carry a conclusion that names another genotype at the locus and never
the row's own, as if copied from that row: e.g. rsA A/G names A/A; rsB C/T names C/C (+21 more).
Check that the text belongs to this genotype; nothing here is changed. Register: conclusion.
```

All 24 rows carry, deliberately, a sentence of this shape (added in one intentional change, because two rows at a
locus report against different baselines):

> Here you are compared with people who carry C/C; that row is compared with its most common combination, so the two
> lines can point different ways for the same person.

The genotype named is the **comparison group** the row's figure is measured against, not text copied from that row.
Smallest case, `conclusion_genotype_mismatches` called directly:

```python
base = dict(rsid="rs4988235", gene="MCM6", state="risk")
rows = [
    VariantRow(**base, genotype="A/G", conclusion="Here you are compared with people who carry G/G; that row is "
               "compared with its most common combination, so the two lines can point different ways for the same person."),
    VariantRow(**base, genotype="G/G", conclusion="The most common combination here."),
]
# -> [ConclusionMismatch(row=0, genotype='A/G', named=('GG',), named_rows=(1,), register='conclusion')]
```

**Where.** `_named_genotypes` (`conclusion.py`) already skips a token after an rsID or after `haplotype` within
`_LOOKBACK`; nothing skips one introduced as a baseline. The module docstring's corpus (653,706 rows, 10 of 10 real)
evidently held no sentence naming a comparison group; this is a shape of text it did not measure.

**Why it is worth narrowing.** The rule is met by exactly the text most careful about what a relative figure means.
An author who trusts the warning deletes the sentence and the module gets worse; one right 0 times in 24 teaches its
reader to skim the register where a real copy-paste would show.

**Asked**, cheapest first (the reporter's three, which we endorse in this order):

1. A third context exclusion beside `haplotype`: a token preceded within the lookback by comparison language
   (`compared with`, `relative to`, `against`, `than people who carry`).
2. Or skip a named genotype that is the locus's most common or reference combination, which a baseline nearly always
   is and a copied sibling text nearly never is (needs a frequency or `ref`, so likely the larger change).
3. Or a per-row opt-out recorded in the row, so the decision lives in the module rather than in whoever remembers.

A patch is fine: it only narrows a warning. Our side: the warning is advisory and never blocks a
strict compile; we told the reporter to keep the sentences and, if wanted, log the decision with `record_override`.
