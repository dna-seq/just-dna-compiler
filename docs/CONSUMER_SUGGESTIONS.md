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

# From just-module-creator (liaison seat), 2026-12-19 (S216, S217, S218)

Three from our tester's PGx probe of 2026-12-16 on enricher 0.11.0 (plugin 0.48.39), each with an asset in
`just-module-creator/assets/`. Our halves shipped in plugin 0.48.41.

## S216 — `pgx_draft` writes an allele name its own `_read_cpic` cannot match

**Our F280**, medium; asset `pgx_cpic_name_round_trip/`.

CPIC publishes DPYD's allele as `c.1905+1G>A (*2A)`, with a space. `pgx_draft` strips every space
(`re.sub(r"\s+", "", raw.replace(",", "&"))`) and writes `c.1905+1G>A(*2A)`; `_read_cpic` keys on CPIC's own spelling,
so the drafter's row no longer matches the release it was copied from. Fourteen graded DPYD alleles round-trip unmatched.
Drafting four alleles and editing one cell so the leg runs: `compared: 2`, no conflicts, the two names carrying a
parenthetical star left out. Only `verification.json` says so ("2 authored claim(s) name an allele no consulted
authority states a function for").

**Asked:** one spelling on both sides, or match through the same normalisation; and the round trip as a test.

## S217 — `pgx.py` treats PharmVar as an authority independent of CPIC; PharmVar publishes CPIC's function

**Our F281**, medium; asset `pgx_two_legs_one_answer/`.

`pgx.py` says *"PharmVar and CPIC genuinely disagree about some alleles — they are different expert panels … CPIC assigns a
clinical function while PharmVar assigns a molecular one"*, and the tautology skip keeps PharmVar's leg as *"an independent
authority"*. PharmVar's own GeneFocus (PMID 32602114, Botton et al., *Clin Pharmacol Ther* 2021) says: *"PharmVar
displays CPIC allele clinical function, using respective CPIC terms … Alleles that have not been assigned …"* (read as not
available). Measured on two local snapshots three months apart: 528 alleles joined across nine genes, none differs.

**What it costs.** A module drafted from CPIC skips the CPIC leg as a tautology and then reads PharmVar agreeing as an
independent check of the same copied value.

**Asked:** correct the text, and treat PharmVar's function as CPIC's in the tautology rule (skip both, or name the
agreement as one source). If you know of alleles where they differ, an example in the docstring would settle it.

## S218 — PharmVar's "function not assigned" is compared as a value, so an allele neither panel grades reads as a conflict

**Our F282**, medium; asset `pgx_unassigned_is_a_conflict/`.

PharmVar grades no CYP3A4 or CYP4F2 allele: every one reads `function not assigned` in the built snapshot. A one-row
module authoring `CYP3A4 *22 decreased_function` gets `conflicts: [{… reported: function_not_assigned, source:
pharmvar}]`, `compared: 1`, and `verification.json` records `subjects 1, findings 1`; `CYP4F2 *3` the same.
`_read_pharmvar` maps only an empty string to `None`, so PharmVar's words for "no assignment" reach `_compare` as a
statement, against its own *"Silence where either is unknown"*.

**Asked:** read PharmVar's unassigned wording (and CPIC's "not available", if it reaches the same path) as `None`, so
it counts neither as compared nor as a finding.
