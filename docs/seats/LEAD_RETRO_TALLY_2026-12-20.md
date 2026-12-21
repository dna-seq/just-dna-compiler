# Lead's own tally for the retro of 2026-12-20 (rules/RETRO.md step 1)

Written at the handoff of session 3e882355 (2026-12-21 ~02:00 UTC), from its own context, before any reader. The
transcript readers (step 2 onward) are the successor's: `retro-due --seat just-dna-compiler/lead` names the day.

## What could be generalized

1. **A brief's "files this build may edit" never says "no new public name".** Codex added a public field twice in one
   night (`GwasResult.unanswered`, RM606) and private footer metadata once (RM577-579); each cost a revision round. The
   preamble could carry a standing line: a patch adds no public name, field, column, metadata channel or retype; a
   change that needs one is reported, not built.
2. **Codex picks a name convention (`*1`) where the data has a structural answer.** RM595 first used the name `*1` for
   CPIC's reference row; the snapshot showed CYP2C19's is `*38`. A brief touching a source's conventions could say:
   probe the local snapshot for the rule before coding it.
3. **`land-build.sh`'s keep-both merge duplicates a heading** when the two sides' hunks overlap at a heading line (the
   0.12.1 merge left RM606's old heading twice). A check after keep-both for repeated `## ` lines would catch it.
4. **The release record's "declared needs a moved axis" rule** is in a test only; I wrote declarations on still axes and
   found out at the acceptance. `cut-release.py` could say it at `prep` time, with 0.8.5's precedent (off-corpus
   corrections go in the CHANGELOG).
5. **`publish.sh check` needs CI, gates and dists at one commit**, and CI runs only on `main`; a cut on a branch then has
   to rebuild dists and rerun gates at the merge. The publish formula could say "merge first, then build and gate at the
   merge" so the cut branch's dists are never built.
6. **Two acceptance suites started at once** (rm606 beside rm612) breaching the 4-worker rule; `codex-build.sh accept`
   could refuse while another worktree's accept runs.
7. **Committing by path swept another seat's uncommitted RM601 entry** into my RM602/603 commit (shared index file,
   same file). `file-item.py` could warn when ROADMAP.md has hunks it did not write.
8. **A one-off grep over `.worktrees/` hung 2 minutes** (a `grep -rln` from the clone root walked every worktree).
   Habit: grep only tracked paths (`git grep`) in the clone root.

## What went wrong

- RM606's public field reached acceptance before I checked the patch rule (a new field is minor-class); the pm's ruling
  cost a rebuild. Read the brief's output against "a new public name" before acceptance, every build.
- RM606 shipped a regression in 0.12.1: `enrich_gwas` read a private name off an injected client (S229, now RM616). The
  review read the diff for scope, not for what an injection parameter reads off its argument. Habit: for a function
  taking an injected client, grep the diff for `client.<private>` / `catalog._`.
- 0.12.1's first release record declared changes on still axes; the acceptance caught it.
- An example pair sent to the pm (civic sign-off) was wrong: two unrelated rows paired from unordered sets; corrected
  within minutes. Habit: pair by the source's own id before quoting an example.
