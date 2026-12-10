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
