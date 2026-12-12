# Decisions

The calls settled with the maintainer, one section each, `## Dn — the call (date)`, newest last: what
was decided, why, and the alternative it rejected. A call is never edited after the fact; a later one
that changes it says which it amends.

## D1 — strict accepts one variant under two rsIDs, with a warning (2026-12-08)

The person, on [desk #645](https://github.com/fogbank-isles/desk/issues/645): "1+warning from compiler". Strict
accepts an `ambiguous` row when every candidate rsID names one and the same variant (one VRS id) and the row was
authored by position. The row stays `ambiguous`, its label is the lowest-numbered rsID, and the compiler warns on it in
both modes. Candidates naming different variants still refuse. Why: two rsIDs for one variant are dbSNP's unmerged
duplicate, not a disagreement about the variant, and the identity the artifact keys on is the same either way. The
registry's strict upgrade of `pathogenic` (14 SURF1 rows) could not otherwise be re-derived without the author's
`overrides.csv`. Rejected: keep refusing (option 2), and a per-run sweep flag (option 3, one flag meaning different
things on different runs). Amends the rule in COMPILER.md, Resolution, that an rsID picked among equals never passes
strict. Built as RM502 part 4, on 0.11.

## D2 — the ClinVar drafter leaves a method-only citation out, and the compiler warns on a variant with no study (2026-12-12)

The person, on [desk #694](https://github.com/fogbank-isles/desk/issues/694): "1+ make compiler warn on missing studies".
Option 1: when the drafter builds `studies.csv` from ClinVar, a citation the record marks only as the submitter's
assertion method (ACMG 2015, a lab's own criteria paper) is left out, and the draft reports every variant left with no
study in one aggregated finding. The "+" is new: the compiler itself warns when a `variants.csv` variant has no
`studies.csv` row naming it, so an author who ignores the draft report is still told at compile time. Why: a method
paper was never evidence about the variant, so leaving it out loses no real grounding, and today grounding is checked
per table only (the file exists and holds a row), so a variant with no study compiles silently. Rejected: option 2, a
new optional `StudyRow` column marking the row as the source's method citation (an authored column, against the rule
to weight proposals toward fewer entities, and the row would still read as a citation to any reader ignoring the
column). The drafter half is RM495 step 3, built on 0.12 on this default; the compiler warning is placed in 0.13 by the
pm, its item filed by the lead.
