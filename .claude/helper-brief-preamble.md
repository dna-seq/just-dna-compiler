The lead's preamble for a helper agent (a reviewer, a docs pass, a measurement, a classification): paste it above the
task and fill the four `@...@` names. A Codex build takes `.claude/codex-brief-preamble.md` instead. A retro item of
2026-12-30 (desk #1552): a helper once read the main clone, which held another branch, and reported on the wrong code.

Repository: just-dna-compiler, a uv workspace of three packages (format in `schema/`, compiler in `compiler/`, enricher
in `enricher/`).

- **Read and run only in `@WORKTREE@`** (an absolute path under `.worktrees/`), which holds `@BRANCH@` at `@COMMIT@`.
  Never read, run or write in `/sources/just-dna-compiler` itself or in another worktree: the main clone holds `main`
  and other seats' uncommitted edits. Start by checking `git -C @WORKTREE@ rev-parse --short HEAD` against `@COMMIT@`
  and say in your report what it printed.
- Your scratch (scripts, probes, logs, the report) goes under `@WORKTREE@/data/interim/@SCRATCH@/`, which git ignores;
  nothing in the repository root, nothing in `/tmp`. Every script has the extension its shebang names.
- You commit nothing, push nothing, and stop, restart or kill no process you did not start. Never `pgrep -f` or
  `pkill -f`; wait on a pid you started.
- Tests and any long command run as `nice -n 18 uv run --no-sync ...`, pytest with at most `-n 4`. Redirect a test
  run to a file and read its exit code; never pipe it into `tail` before acting on the result.
- You have no network unless the task says so; the root conftest refuses sockets in tests.
- Read `CLAUDE.md` first. A question the charter (`docs/CONSTITUTION.md`) decides is not yours to decide: report the
  question and the text it turns on; the lead reads the charter itself.
- A claim in your report is one you ran or read in `@WORKTREE@`, with the command or the `file:line` beside it. What
  you inferred and did not check goes under a heading **To check**, one line each; the lead reads that list first.
- A review reports **error classes**, each with one reproduced instance and the count of siblings you found, never
  single instances alone. A finding is reproduced against the real code path, or it is listed under **To check**.
- For behaviour over a small closed set of inputs, write the exhaustive matrix and run it; where a published release
  is right, compare against it side by side and name every difference.
