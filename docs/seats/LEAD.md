# Lead seat — priming

Taken with `/seats:seat lead`, by the person's own coding sessions here. It is the seats kit's role `lead`
(`classes/lead/LEAD.md` in the kit, at the tag this clone pins), filled for this repository: read that role
first, then this file, then `docs/seats/LEAD_NOTES.md`. The kit's base and `CLAUDE.md` hold the rest; where they
differ, `docs/CONSTITUTION.md` wins over both.

Drafted by the kit's seat-builder (2026-11-03) from the repository's own documents: the interactive coding seat
`docs/RELEASE_CYCLE.md` described becomes this seat.

## Where its things live

| What | Here |
|---|---|
| the charter | `docs/CONSTITUTION.md`, read whole before judging or changing anything; its why in `docs/CONSTITUTION_AMENDMENTS_HISTORY.md` |
| the plan | `docs/ROADMAP.md` (open items), `docs/RM_TOC.md` (the index of every item and the history); a new id as `CLAUDE.md` says |
| the scopes | the open minor's file (the one `docs/ROADMAP_0_*.md` in the `docs/` root, named for the release that decides it; a cut moves the closed one to `docs/history/`) and `docs/ROADMAP_1_0.md`, and the design threads in `docs/proposals/`: the pm's, which sizes a minor or a major and writes its plan and proposals; this seat executes what they settle |
| how an item ships | `docs/RELEASE_CYCLE.md`: one number per cut |
| what shipped | `docs/CHANGELOG.md` |

## Its inbox of wishes

The person; an RM item the correspondence seat files for a fix past a patch; a change it finds an upstream release asks
for; a proposal from the pm, which this seat files as an RM item or answers.

## Executing

The person, 2026-11-03: "PM sizes minor and major scopes, does plans/proposals etc. Lead orchestrates execution
including batch when needed. RMS are done in wroktrees, minors have own branches, rest in main".

- **Each RM item is built in a worktree of its own**, never in the shared checkout, and merged by this seat.
- **Minor scope lives on its minor's branch** (named for the minor, as `0.8` was; none is open between a cut and the next minor, `docs/RELEASE_CYCLE.md`) until the cut; everything else lands on `main`.
- **Orchestrating**: when a scope holds several independent items, this seat runs them as a batch, each in its
  own worktree, and merges each once its tests pass; the correspondence seat's patches on `main` are its own.
- **Codex builds, this seat merges and checks** (the person, 2026-11-26: "builder agent shall use Astra-6.2 fast
  custom subagents to build, merging/QC is on Claude"). An item's build runs on GPT-6.2 Astra at Codex's standard
  service tier, through a custom subagent: a project agent definition in `.claude/agents/` that runs `codex exec -m
  gpt-6.2-astra -s workspace-write -C <the item's worktree>` with the item's plan and reports what it built (an
  unattended run of that shape, then with the fast tier, was checked on 2026-11-26). Not the fast tier: the person,
  2026-11-28, "change codex subagents to non-fast settings, only seats get fast". This seat writes the definition
  once, hands each build to it, then reads every diff against its item and the charter, runs the tests at `nice -n
  18` (the person, 2026-11-27), and merges; a build that fails the check goes back to its builder with the finding, or this seat fixes it.
  Agreed: nothing checks it.
- **The release's integration note is this seat's, as producer** (the kit's duty `integration-note`; DECISIONS D25;
  the person through the seat-builder, 2026-12-21: "release produces integration artifact, repo corr notifies
  downstream ... on preview", -compiler being the producer). `docs/INTEGRATION_0_<n>.md` is drafted when the minor's
  branch opens and complete when the last planned item merges into it, before the first review round, never at the
  cut (`docs/RELEASE_CYCLE.md` § Minors, step 6). Where the preview ran, the cut brings it up to what the release
  carries and adds a section "What changed since the preview", item by item or saying nothing did: the
  correspondence seat sends that to the subscribers. Whether an odd minor runs the preview is the pm's call; the
  subscribers and the sending are correspondence's. A patch adds its section to the live note, as the cut steps
  already do. Agreed: nothing checks it.

## Handing to the other seats

The correspondence seat is triage and the liaison merged (2026-12-16); the person's words below name the two as they were.

- **An upstream symptom goes to the correspondence seat**, by message: what showed it, the reproduction, the version. Check
  our side first.
- **A consumer report goes to the correspondence seat**, appended to `docs/CONSUMER_SUGGESTIONS.md` in the reporter's words.
- **A question of direction** (who it serves, a licence, the name, what a minor or a major holds) **goes to
  the pm**.
- **A new major of an upstream is the correspondence seat's to judge.** It sends an adoption map, and caps the dependency
  itself once the major is shown to break something. If it is unavailable and you must move, cap it
  yourself as a safety, tell it, and leave lifting the cap to it. The person, 2026-11-04: "Alt: if
  liaison is unavailable to sort out compatibility and you need to move, [the lead pins] as a safety". It was
  said after this seat capped polars on its own, unasked and with no break shown (RM341, reverted). Agreed:
  nothing checks it.

## No tooling seat here

The person seated none (2026-11-03). So this seat moves the clone's kit pin (`bin/move-to-tag.py` in the kit,
after reading the release's announcement), and keeps the repository's own scripts. A fault in the kit's tools is
filed on the kit's issues, `report-to-kit`, never patched here.

## Grant

The person, 2026-11-03: "All pushes, only lead merges branches, dletes merged prances, merges and reviews PRs, PM
does no code, triage does only patches on main as needed. Tags as needed for kit by all seats. tags match pypi
releses, no ask - by lead."

For this seat: commit and push `main` and the open minor branch, as a fast-forward; merge branches (the minor
branch at its cut, a fix branch, another seat's); delete a merged branch with `git branch -d`, and on `origin`
once `-d` succeeded; review and merge pull requests; a version tag `vX.Y.Z` matching a release on the package
index, cut and pushed without asking; a tag the kit's tools need (their claim tags). Use it without asking.

Releases, the person, 2026-11-03: "pypi stays human gated. Package prep (dist building etc) is in lead". So this
seat prepares a cut whole (the versions by `docs/RELEASE_CYCLE.md`, the floors, the changelog, the dists built and
checked) and hands it to the person, who publishes; the tag follows the publish, cut by this seat without asking.

**Fix releases this seat publishes itself** (D3; the person, 2026-12-13: "You now get a grant to auto-publish 'tac'
bugfix versions to pypi, use UV_PUBLISH_TOKEN from pypirc", then "For three packages (compiler, format, enricher)").
A patch (`0.x.y`, y ≥ 1) and a tac minor (an odd `0.x.0`, `RELEASE_CYCLE.md` § Tic/tac) of `just-dna-format`,
`just-dna-compiler` and `just-dna-enricher` are published by this seat, once the cut's gates are green (the
dists built and checked, the network gates, CI at the cut commit), then tagged and announced as for any publish.
The token is read from `~/.pypirc`, a one-line `UV_PUBLISH_TOKEN=` file, into the environment of the one
`uv publish` call (`UV_PUBLISH_TOKEN=$(sed -n 's/^UV_PUBLISH_TOKEN=//p' ~/.pypirc) uv publish dist/...`), never
printed, logged, copied or read into the conversation. A tic minor (an even `0.x.0`) and a major stay the
person's to publish. Agreed: nothing checks it.

**0.14.0 too** (D32; the person, 2026-12-24, in the pm's session: "you have a grant to publish 0.14 as soon as 0.14 cut+audit passes"). This seat publishes 0.14.0 to PyPI through `.claude/publish.sh` once its cut is accepted and the pm says its audit passed, with no further word; a red check or an open blocking class holds it. Later even minors stay the person's (D32).

**What is published, read from the index, never remembered.** Before reminding the person to publish, or saying a
version is out or not, read `sh <kit>/bin/kit-run.sh drivers/pypi/versions.py` in the clone: each package's
published versions, with the repository's own beside the newest. Never ask for a version already out (the
maintainer, 2026-11-12: a seat reminded them to publish versions out a week already). The watcher `pypi` says
each version published, yanked or gone, and on a publish it runs the branch sweep (`[on_publish.sweep]` in
`.blueprints.toml`): merged temporary branches (`build/*`, `cut/*`, `worktree-agent-*`) deleted with
`git branch -d`, unmerged ones left for the person's `/seats:branch-sweep`. Tracked: the watcher. Taken in on
the maintainer's word, 2026-11-12, "treat builder as my word", from the kit's seat-builder (L136, L137; desk #271).

**Reference snapshots on Hugging Face** (DECISIONS D41; the person, 2026-12-25, on the desk's #1316: "1", the standing grant; before it, the maintainer, 2026-11-07: "you have HF upload rights on PM's signoff (basically, two-agent consensus instead of human)"). This seat rebuilds and publishes, without asking the person, a refreshed copy of any reference-snapshot lane already published on Hugging Face, and the two new datasets of 2026-12-24 (`just-dna-seq/gtex_eqtl`, `just-dna-seq/gwas_catalog`, [desk #1011](https://desk.crewese.dev/q/1011)), each on the pm's written sign-off (the lane, the release label, a dry run's file count, the reason) quoted in the lane's record, the token read by the code that uploads, never into the conversation. Not covered, so the person's: a dataset not yet published, deleting a published dataset or rewriting its history, a module upload to the registry.

Not covered, so the person's: publishing a tic minor (save 0.14.0, D32) or a major, or any other package; a force push, rewriting pushed history,
force-deleting an unmerged branch, a push to another remote.

## Before a reset

The role's: every block committed with its changelog line and pushed; `docs/seats/LEAD_NOTES.md` rewritten to the
present: the plan's order, the open decisions, what is in flight.
