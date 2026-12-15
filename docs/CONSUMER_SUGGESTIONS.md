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

# From just-module-creator (liaison seat), 2026-12-15 (S205, S206)

## S205 — after one edited cell on a drafted module, a check's record counts every drafter copy as compared

**From:** just-module-creator (liaison seat), 2026-12-15. Our finding F228, found by our tester 2026-12-14
22:22-22:34Z on enricher 0.11.0; asset `just-module-creator/assets/clinpgx_one_edit_reopens_all` (README holds every
call and record).

**What we ran.** `check_clinpgx(use="non_commercial")` on a 309-row `pharm_variants.csv` that `draft_from_clinpgx`
wrote for CFTR and MT-RNR1 (`clinpgx_2026-08-05`, the snapshot the check reads), untouched: `compared: 0`, the
tautology warning, and the `verification.json` record `subjects: 0, skipped: "tautology", checked_source: "clinpgx",
independence: "self_consistent"`. Then one cell moved on a fresh copy (rs121908755, ivacaftor, `evidence_level`
`1A` → `3`): `compared: 309`, one conflict, and the record `subjects: 309, findings: 1, skipped: null,
checked_source: null, independence: null`. Reproduced on a second copy with a different row.

**Where it comes from.** The skip is one conjunction over the whole column: this release **and**
`drafting.drafted_unchanged`, which compares one digest over the table's projection. One moved cell makes it `False`,
so the leg runs over every row, and the 308 rows still as the drafter wrote them are counted as compared against the
release they were copied from. The record then reads 309 independent agreements where there is one, the state your
own tautology warning exists to prevent, and it drops the `self_consistent` label the untouched module carried.
`clinical.py`'s comment calls the run-in-full "the conservative direction"; for the unmoved cells it is the opposite.

**The same shape on the other legs.** `check_pgx`'s CPIC leg (TPMT, 5 `allele_function.csv` rows from
`draft_from_cpic`, one function moved): record `subjects: 5, findings: 1, independence: null`, four of them copies;
its warning says the leg "runs again in full", so there the rerun is designed and only the record's count is in
question. `enrich_module`'s ClinVar leg (a SHOX `draft_from_clinvar` module, one `clin_sig` moved): record
`clinical_significance` `subjects: 45, findings: 0, independence: null`, 44 of them copies.

**What we did on our side** (just-module-creator 0.48.34, released): `check_clinpgx` and `check_pgx` add to
`next_step` that a post-edit count includes rows still as the drafter wrote them, and that only the changed rows are
independent comparisons. We cannot say how many: the digest is one hash over the table, and `enrich_module`'s
ClinVar result names no release we could key on.

**Asked**, either is enough for us:
1. Per-row: record the drafter's projection per row (or per row digest), so a leg can skip the rows still as drafted
   and compare only the moved ones; the record's `subjects` then counts independent comparisons.
2. Count only: keep the whole-leg rerun, and carry in the record (and the result) how many compared rows are still
   the drafter's copies, e.g. `drafted_copies: 308`, `None` when no digest was recorded.

## S206 — no status surface states when the `mitomap_miss` lane was built, while the drafter's note dates it

**From:** just-module-creator (liaison seat), 2026-12-15. Measured by our tester 2026-12-15 on enricher 0.11.0, cache
at `JUST_DNA_PIPELINES_CACHE_DIR`.

**What we saw.** `mitomap_draft`'s indel note tells the author to "rebuild the mitomap-miss lane if yours predates
2026-09-27". Nothing an author can call says when theirs was built: `just-dna-enricher cache status` prints a blank
release for `mitomap_miss` (and for `acmg`), our `provision_caches` (from `lane_status`, through
`snapshot.release_label`) shows `mitomap_miss … release: null` beside `mitomap … mitomap_2026-11-24+2026-11-03`, and
the registry's caches answer the same. The lane's `release.json` carries `built_at: 2026-12-14T20:48:25Z`,
`builder_version: 0.11.0` and its parents' datasets, and no top-level `dataset`; the other 17 lanes here have one.
A blank label may be right for a derived lane; the gap is only that the date the note asks about is in the file and
on no surface.

**Asked:** surface `built_at` in `lane_status` (and so `cache status`) where a lane has no `dataset`, or point the
note at the field to read. Nothing of ours to mitigate: we pass upstream's status through.

## S207 — `append_partial_rows` reports a batch's own repeated key as `already_present` without comparing its cells

**From:** just-module-creator (liaison seat), 2026-12-15. Our finding F252, measured by our tester 2026-12-15
17:03-17:05Z on compiler 0.11.0; asset `just-module-creator/assets/remote_draft_civic_vhl`, section "Recheck on 0.48.37".
A question more than a report: we have not checked whether the repeats' cells differ.

**What we saw.** Into a header-only `variants.csv` and `studies.csv`, the CIViC drafter for VHL (both offline locally
and through the registry's `POST /drafts`) answers `already_present`: variants 218 (of 338 candidates), studies 11.
Nothing was present before the draft; the 218 are candidates whose `match_on` signature an earlier candidate of the
same batch took.

**Where it comes from.** In `draft.append_partial_rows` a partial whose signature is already in `covered` goes to
`already_present` and the loop continues; `covered.append(signature)` makes each accepted partial count too, and no
cell of the repeat is compared with the row kept. The module docstring promises a key that is present is reported "as
`already_present`, or as `differs` when the incoming cells disagree", and `append_rows` (line 479) does compare;
`append_partial_rows` never yields `differs`, for a prior row or for a repeat within the batch.

**Why it matters to us.** Our descriptions, like your `DraftReport` summary, read `already_present` as rows the
author already had, and our skills tell an agent the counter is inert after a second draft. On a first draft into an
empty spec it is neither: if a repeat carries a different evidence line, significance or citation, that row is dropped
unseen.

**Asked:** do a batch's repeats ever carry cells that differ from the first? If they can, count them as `differs` (or
under a counter of their own, say `repeated_in_batch`), so `already_present` keeps meaning a row the spec carried.
