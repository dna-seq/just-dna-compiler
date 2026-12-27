# Release cycle

How an `RMn` becomes a release. Stated by the maintainer on 2026-09-25, because the implicit version
of this had stopped working. The triage runbook ([CONSUMER_TRIAGE_LOOP.md](CONSUMER_TRIAGE_LOOP.md))
and the roadmap files follow this page; where one of them disagrees, this page is newer.

## Seats

Work runs in Claude Code sessions, each holding one seat for its whole run, on the seats kit since
2026-11-03. [seats/README.md](seats/README.md) lists the four with their primings. For a release:

- the **pm** sizes each minor and major scope: what goes in, its plan and its proposals
  ([ROADMAP_0_16.md](ROADMAP_0_16.md), [ROADMAP_1_0.md](ROADMAP_1_0.md), `proposals/`). It writes no code;
- the **lead** executes what the pm settled, working with the maintainer: each `RMn` in a worktree of its
  own, a minor's scope on that minor's branch, everything else on `main`. It merges, prepares a cut
  whole, and tags it once the maintainer has published (publishing stays theirs);
- **triage** turns inbound `Sn` into replies and `RMn`, and ships the patch fixes on `main`;
- the **liaison** reads each upstream release against what the code uses.

A seat does not take another seat's work or offer to.

## How an item gets its version

1. Triage files the item as **open**.
2. Its release is decided **by omission**. Every patch-class item that is not blocked goes into the
   next patch batch on `main` by default, and nobody asks.
3. An item with an undecided part gets an **interview with the maintainer** before a version is
   assigned to it. Legality under the Constitution still sizes the release; the interview settles the
   design question, not the class.

## Closing an item

An entry that moves to [ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) states what it did **not** fix, in one
`**Residuals**` paragraph after its Status/Owner/Motivating block:

```
**Residuals** none
**Residuals** RM272 · won't fix — the beta endpoint 301s and answers no bare rsID
```

Items are separated by ` · `. Each one is an `RMn` or `won't fix — <reason>`, and nothing else:

- **An `RMn` counts only if that item's own entry mentions this one**, by number or by this entry's
  motivating `Sn`. File the residual first, with the seats kit's `item-next.py`, and write the back-reference
  into it. Pointing at an item that is merely open is not enough, and pointing at one that is closed
  never was. RM38 pointed at RM27 and RM50's tracker line pointed at RM50; both targets closed without
  a word about what pointed at them.
- **An idea-book bullet, a parked list, a probe, a code comment or a reference doc is not a home.**
  RM31's residual pointed at the parked "enricher co-authoring" bullet and at a workaround no consumer
  document carried, and a defect nobody chose to leave went unowned for three minors.
- **"Filed" means an `RMn` in the same sentence.** RM192 said *"filed rather than improvised"* and
  filed nothing.
- **`won't fix` needs a reason of at least five words**, and beyond that it is reviewed prose. Decided
  2026-09-27: a longer minimum, or a required citation, would make the escape hatch cost more than
  filing the RM and push authors toward vaguer residuals rather than none.

`schema/tests/test_closure_residuals.py` enforces this. Entries closed before the rule are listed in
`schema/tests/data/residuals_legacy.txt`, which is asserted exact, so it can only shrink: give a legacy
entry its line and delete it from the list in the same commit. The why is
[POSTMORTEM_2026_09_27.md](POSTMORTEM_2026_09_27.md).

**A cut rewrites the lead paragraph of every CHANGELOG heading that names its version**, to say it was
cut and tagged. A reply never cites a heading as *the record* of a state that will change; it cites
the tag. The 0.7.0 heading said *"being built … not yet cut"* for a month after `v0.7.0`, while six
replies (S75–S80) pointed consumers at it. `test_closure_residuals.py` refuses a present-tense uncut
claim under any version that has a release record or is older than the newest versioned heading.

## Patches

Patches are built and cut on `main`. A patch carries however many fixes the latest wave of usage
produced; there is no count to reach. Patches keep coming until the minor roadmap holds enough to be
worth doing.

**A commit on `main` is patch scope only.** Anything that sizes as a minor under Principle 3 (a new
field, table, public function, method or CLI surface) never lands on `main`, not even uncut: it goes on
the open minor branch (named for the minor, as `0.8` and `0.9` were; normally none is open between a cut and the next minor; none is open since the 0.15.0 cut on 2026-12-27, until the pm opens `0.16`), or it is filed and waits for one. Everything on `main` must be
cuttable as a patch at any moment, because the next patch is cut from whatever `main` holds.

This was implicit until 2026-09-25 and broke the day before: the triage seat committed RM256, RM257,
RM259, RM260 and RM262 to `main` as "shipped, uncut, sizes as a minor", which left `main` unable to cut
a patch. 0.7.2 then had to be cut off a revived `0.7` branch, and RM264 had no line to ship on. `main`
was rebuilt from `v0.7.2` with the patch-scope commits only, and the five moved to the `0.8` branch.

**One number per cut (from `v0.7.4`).** A cut's tag names the release, `vX.Y.Z`, and **every package
that changed since the previous tag takes that same number**, skipping whatever its own line never
used; a package that did not change keeps its version and is not built. Every intra-workspace floor
names its dependency's current version, as `test_workspace_versions` requires: the release number for a
dependency that moved in this cut, its old version for one that did not. **A floor that moves is a change**:
it edits the dependent's `pyproject.toml`, and a published version cannot take a second set of metadata, so
the dependent moves too. In practice the compiler moves whenever format does, and the enricher whenever
either does. Worked example: after `v0.7.3` (format 0.7.1, compiler 0.7.2, enricher 0.7.3), a cut changing
the enricher alone is `v0.7.4` with enricher **0.7.4**, format and compiler keeping 0.7.1 and 0.7.2, and the
enricher's floors `format>=0.7.1, compiler>=0.7.2`; a cut changing format moves all three. `v0.8.4` was the
first cut where this decided it: the compiler's source had not changed, and it moved to 0.8.4 for its floor
on format (desk #259 records the choice; until 2026-11-11 the example here showed a compiler staying behind a
moved format, which the test refuses).
A skipped number is legal SemVer and legal on PyPI. The gain is that the tag and every moved package
say one number, so "which versions are in this release" has one answer. `v0.7.3` was the last cut that
bumped each package by one on its own line (format 0.7.1, compiler 0.7.2, enricher 0.7.3), already
published when the rule was set on 2026-09-27.

**Every cut, patch or minor, passes the cache-lane gates first** (RM413; the maintainer, 2026-11-07, after
0.8.0 shipped the Open Targets lane with a builder and no repository: "No hf publish thus blocks release").
`JUST_DNA_NETWORK_TESTS=1 uv run pytest enricher/tests/test_prerelease_gates.py`, green, at the cut commit:

- **Parity**: a lane this tier publishes can be pulled, a pulled lane is published by someone, every
  publish command has a `--dry-run`, and a lane built here and published nowhere names its bar
  (`refused:`, `unestablished:`, `derived,`). "No repository yet" is not a bar.
- **Idempotency**: `cache status`, `cache rebuild --dry-run` over every lane and every `publish --dry-run`
  leave the disk as it was and answer the same twice.
- **Published**: every lane with a repository states a release in it. A red here **blocks the cut** until the
  lane is published, and *could not ask* is red too.

**The lead publishes reference snapshots to HuggingFace on the pm's sign-off** (the maintainer, 2026-11-07:
"you have HF upload rights on PM's signoff (basically, two-agent consensus instead of human)"). The lead asks
the pm in the repo's channel, naming the lane, the release label, the dry run's file count and why; the pm's
written yes is the sign-off, and the commit or note that follows quotes it. A module upload to the registry
stays the maintainer's, and so does the PyPI publish of an even minor or a major. The lead publishes patches and odd
minors itself once the gates are green (DECISIONS D3).

**A patch's steps**, in order: the items on `main` are the scope; the version, the floors, `uv lock` and the CHANGELOG entry in one
commit; the full suite, D7's static checks and the cache-lane gates green on that commit; CI green; the lead publishes (D3);
then the tag and the rest of step 10 of § Minors. A patch has no interview, no proposal and no review round.

**The item counts in the triage runbook's §4 are a "worth doing" lamp, not a start pistol.** They are
reported, never asked about, and they never freeze scope.

## Minors

1. **Interview** on the planned items: some are deferred, some go into scope.
2. **Proposal**: a plan with detailed implementation notes per item and every decision already made,
   so the build can run without asking.
3. **Branch**, then **batch implementation**, mostly unattended.
   Before merging a change to the format's keys, models or parquets, `uv run python .claude/compare-builds.py
   BEFORE_WT AFTER_WT OUT` names what moved in every reference example's manifest and parquets (about 20 s); the item's
   note states that, never `content_signature` alone (desk #831: RM543's note missed three modules).
4. **Second pass**: items that emerge during implementation join the same release automatically,
   unless they need a major.
5. **Review wave and dogfooding wave.** What they find becomes new items, interviewed on their
   decisions and implemented. Repeat until the pm finds no new blocker (below), **at most twice**. The correspondence seat
   monitors the branch meanwhile and processes whatever arrived during the build.
   - **At most two review rounds per minor** (the maintainer, 2026-11-26, after 0.9's trial of the rule: "iterative
     release audits aren't really productive. Stalling is real, and the result is 10 patches after that anyway. I
     propose to limit the iterations to 2 max per minor even with triage in place"; and of what the rounds are: "I meant
     post-build audits... despite serious firepower and multi-model runs, these find some obscure bugs, yet the real ones
     crept into 0.8.x"). After the second round the pm
     places its classes once more: a blocker is fixed in the release, checked by its builder's tests and the lead's
     review at the merge, with no third round; the rest is a known issue filed for the next minor, or a patch on
     `main` where it is patch class. Triage working the branch adds no round. Agreed: nothing checks it.
   - **A review reports error classes, never single instances** (the maintainer, 2026-11-04: "so that the
     same error in a second module is not found as a separate item"). Each finding names the rule broken,
     lists every instance across packages, tables, lanes and clients, and names the mechanism that catches
     the whole class (a registry-walking equality test, one shared helper, an AST guard). One item per
     class, fixed as a class.
   - **The pm triages every review's classes before any fix is built** (the maintainer, 2026-11-05): each class
     is placed as *blocks the cut*, or deferred to the next minor. A defect the release itself introduced on a
     surface consumers gate on (a strict refusal of a valid module, a round-trip loss) blocks; a defect that was
     already there is weighed by how often a real run hits it. **A built branch is never deferred**: "if branch is
     built, what's the sense to defer then? Defer unbuilt items."
   - **Deferred items ship as known issues**, listed in the release's INTEGRATION file and its CHANGELOG cut entry,
     each with its `RMn` in the next minor's roadmap. **The review loop ends when the pm finds no new blocker**
     ("If PM finds no new blockers we ship"), or after the second round, not when a review comes back with nothing at
     all. The next review
     runs on the merged candidate after the blockers' fixes land, and gets the known issues so it does not
     report them again.
   - **A builder's finding outside its unit is filed as a class the same way**, and checked against the
     review's classes before filing, so one defect is never two items.
   - **Changed charter wording is shown to the maintainer, old to new, before the cut.** Deciding that an
     amendment happens is not approving its sentences; the acceptance is recorded in
     CONSTITUTION_AMENDMENTS_HISTORY.md.
6. **The consumers' preview runs beside steps 5 to 9, never as a step the cycle waits on** (DECISIONS D25, 2026-12-21;
   the person: "place intergration + preview not as separate round, but as asynchronous"). The release's INTEGRATION
   file is **written by the time the last planned item merges** into the minor branch, not at the cut; it stays the
   lead's. The correspondence seat sends it to the three consumers (just-dna-registry, just-module-creator,
   just-dna-lite) as soon as it is ready, before the first review round, and they try the unreleased version from then
   until the cut, while the review rounds and their fixes go on. **What a consumer reports is taken in until the cut
   and goes through the pm's triage** as a review's class does: *blocks the cut* (built into this release) or the next
   fix minor's, where D24's gate holds that minor until it is built; a defect already in a published version is a
   patch on `main` where it is patch-sized. **At the release the correspondence seat names what changed since the
   preview**, item by item, or says nothing did.
   **By the minor's parity**: an **even** minor (features) runs it. An **odd** minor (fixes) normally skips it; the pm
   decides, by the stage before the first review round, whether this one needs it, which it does when the minor
   carries a feature or a fix that makes a consumer move something (D25). Skipping it in an even minor is the
   maintainer's call only, recorded in the release's CHANGELOG cut entry and its INTEGRATION file; the skip at 0.8.0 was
   a one-time call, not a precedent (the maintainer, 2026-11-26). Rejected by D25: the preview as its own step before
   the first review round, and an INTEGRATION file due only at the cut.
7. **Release-gate sweep**: the release's INTEGRATION file covers every new warning code, manifest field,
   parquet and verify reason; every new code has a `features/` scenario; every closed item states its
   `**Residuals**`; the docs site builds under `--strict`.
   Both Python jobs in CI check out full history and tags and set `JUST_DNA_REQUIRE_TAGS=1`.
   If the checkout is shallow or has no `vX.Y.Z` tags, the shared `release_tags` fixture fails
   each test that requests it. With the flag unset, a local run skips comparisons that need the
   missing history and still runs checks it can make from the working tree.
8. **Docs pass** (added 2026-11-04): every command in the user guides (GETTING_STARTED, COMPILING,
   CONSUMING, ENRICHING, index) is re-run against the release branch, and the release's new surfaces are
   added to them with commands that were run. The doc map in `CLAUDE.md` and the docs-site navigation are
   checked against the files. Builders update the reference docs for their own change; nobody else
   re-reads the user guides, so this step does.
   **A re-run works on copies:** a scratch spec directory and a scratch cache base, never a tracked example
   under `reference_examples/` and never the enricher's real cache base or answer store (desk #627: on
   2026-11-28 a guide re-run wrote into a tracked example). The superseded upgrade note moves to
   `docs/history/` here: `python3 .claude/cut-release.py archive-note 0.N` moves it, re-points every link to
   it and updates the site's Upgrading group, and lists the prose that still calls it the live note.
9. **The cut**, at **zero active items**: versions and floors, the lock, the CHANGELOG cut heading, the
   release record (measured by sweeps; a toolchain move is declared only from a sweep that holds the
   compiler fixed), the INTEGRATION file finished (where the preview ran, the file sent at the last planned merge,
   step 6, brought up to what the cut carries, so the correspondence seat can name the changes since the preview),
   the branch merged into `main`, the dists built and
   checked, and the cache-lane gates green (§ Patches; a lane with a repository and nothing published in
   it blocks the cut). Publishing an even minor to PyPI stays the maintainer's (0.14's alone was given to the lead, DECISIONS D32), an odd minor's, 0.15's next, is the lead's (D3); step 10 follows the publish.
   Write the enricher's `DERIVATION_RECORDS` entry for this release.
   **An odd (fix) minor cuts only once the three consumers have integrated the latest even minor** (D24, § Tic/tac):
   just-dna-registry, just-module-creator and just-dna-lite, with each minor-sized defect they reported while integrating
   it built into this minor. The correspondence seat keeps, per consumer, whether it has integrated and which `Sn` came
   of it; the lead reads that before the cut, and a consumer not yet integrated holds the cut.
   **The sweep's BEFORE side runs the third-party versions `uv.lock` names** (polars above all), installed
   beside the previous release's wheels. A BEFORE built under another polars moves every parquet's bytes
   and reads as this release's change (desk #627: on 2026-11-28 every result moved until it was rebuilt).
   **The mechanical half is a script**, `.claude/cut-release.py` (desk #627). `prep VERSION` sets the
   versions and floors by one number per cut, regenerates the lock and writes the CHANGELOG cut heading.
   `close VERSION --shipped RMa,RMb,…` closes the minor's roadmap file into `docs/history/`, opens the
   next one, moves each shipped item to ROADMAP_HISTORY and its index row to ✅, and re-points every
   link that moved. Every sentence a person writes is left marked with an HTML comment reading
   `cut-release: fill`, and `check` lists them. `schema/tests/test_cut_release.py` fails while one is left. It never writes the
   release or derivation record, which are measured.
   `coverage VERSION` lists each CHANGELOG entry headed `for X.Y` that the release's INTEGRATION file neither names
   nor exempts with `<!-- no-integration: KEY: reason -->`; run it before the note is called finished.
   - **A minor absorbs what lands while its cut is open, and waits only for minor-sized fixes in progress** (the
     maintainer, 2026-12-04, at the 0.10.0 re-cut): "Rule is: if a minor sized fix lands or is inprogress during
     minor cut open, minor absorbs it (due to cost of minor), patches can land separately, but if also landed during
     - also absorbed. In short, minor waits for inprogress minor fixes and absorbs, isn't delayed for patches". A
     patch already landed (on `main`, merged into the minor branch) rides the cut. Refined the same day: "Do not hold
     cut if I named release urgent, hold otherwise." So an unbuilt patch holds the cut too, built into it first,
     unless the maintainer named the release urgent; then it goes in the first patch after. "Open" runs until the publish: a cut built and not yet published is
     redone to take a minor-sized fix (0.10.0 was cut again on 2026-12-04 for RM498 and desk #469).
   - **Built fixes drop into a cut feature minor still waiting on its publish, when the maintainer asks** (DECISIONS
     D22, 2026-12-20, at the 0.12.0 re-cut): fixes built while a cut even minor waits on its publish (the open fix
     minor's merged items and the patches held for after the publish) are re-cut into it on the maintainer's request,
     and only then. The lead names the new cut commit on the publish's desk question.
10. **After the publish** (added 2026-11-05: at 0.8.0 the tag, the GitHub release and the docs refresh were
    all missing hours after the publish). Once the maintainer has published, the lead does all three
    without asking (`python3 .claude/cut-release.py notes X.Y.Z` writes the notes skeleton and prints the
    tag and release commands):
    - **The tag**: `vX.Y.Z` on the commit on `main` that brought the cut in, never a later head. Where the files were
      built on the cut's branch, its package sources are theirs: `git diff --quiet BUILT TAGGED -- schema compiler enricher
      ':(exclude)*/tests/*'` exits 0. Annotated, naming each package's version
      (`just-dna-format 0.8.0, just-dna-compiler 0.8.0, just-dna-enricher 0.8.0`), and pushed.
    - **The GitHub release** on that tag (`gh release create vX.Y.Z --title "X.Y.Z — <one line>"
      --notes-file …`). The lead writes the notes: what the release lets a module or a consumer do, in plain
      words; what a consumer must do at the boundary (pins, caches, re-derivation, which digests move); a
      pointer to the INTEGRATION file and the CHANGELOG; the known issues. Every claim is checked against
      the code, not copied from an entry's title. The 0.7.0 release is the model.
    - **Around them** (2026-12-16; each was done by hand at 0.11.0 but the last CI read). Before the tag: the index serves
      the version for every package that moved, and its files are the tested ones by SHA-256. After the docs refresh: the
      schema tests with `JUST_DNA_REQUIRE_TAGS=1`, and a green CI run on `main` at a commit that holds the refresh (a
      later run answers the same question, so nobody holds a push). Last: the pm told, the announcement posted, the
      release's desk questions marked, the cut's worktrees unlocked, the lead's notes at the present.
    - **The same steps** are `.claude/molecules/after-publish.formula.toml` (a row only where an outside check exists,
      the rest a checklist on the run's root), readable top to bottom or poured
      as a beads run that a fresh session can pick up (its README, beside it, says how). A pilot: its first run is
      the first patch after 0.12.0. This page is the authority.
    - **The docs refresh**, by a subagent on a branch off `main`, merged by the lead. The previous release's
      INTEGRATION file has already moved to `docs/history/` at step 8 (since the 0.10.0 cut); the refresh
      sets the live note's status line to published, with the tag, and refreshes every live sentence about the present (the current release, the current upgrade note, the
      open minor) in README, the user guides, the tier references and `CLAUDE.md`'s doc map. Dated
      records stay as they are. The strict docs build and the doc-link tests run before the merge. The
      docs site publishes from `main` on every push (`.github/workflows/pages.yml`), so the merge is what
      updates the site.

**The failure this sequence guards against** is an urgently needed feature pushed into a release that
has not been cut yet. It resets the cycle, and in earlier lines it produced the `PROPOSAL_*_PT2`/`PT3`
rounds and branches of around 400 commits that were hard to follow and maintain.

## Tic/tac: even minors carry features, odd minors carry fixes (in force from 0.9)

The maintainer, 2026-11-26: "from now on even versions are features + opinionated RMs needing my decisions, while odd
are like 0.9 - with fixes and mostly decided stuff (minimum blockers, batched fixes, pin movements and such)".

- **An even minor** (0.10, 0.12, …) carries features and the items that need the maintainer's decisions. Its
  interview (§ Minors, step 1) is where those decisions are taken, before its branch. It runs the consumers' preview:
  its INTEGRATION file is due when its last planned feature merges, and the preview runs beside the review rounds
  until the cut (§ Minors, step 6; D25).
- **An odd minor** (0.9, 0.11, …) carries fixes and decided work: batched fixes, few blockers, dependency pin
  movements, the residuals the previous minor left. Nothing in it waits on a decision of the maintainer's. Its consumers'
  preview is normally skipped, there being little to integrate; the pm runs it when the minor makes a consumer move
  something, decided by the stage before the first review round (§ Minors, step 6; D25). **0.13 ran it** (the pm,
  2026-12-21: RM616's typed `client` protocol, RM613's records, RM610, RM611 and RM615's new fields), so
  `INTEGRATION_0_13.md` was due when the last item of its row merged, not at its cut.
- **The pm sorts each item by this when it is filed or placed**: one that needs the maintainer's decision goes to the
  next even minor, one already decided may go to the next odd one. A patch on `main` stays a patch.
- **Two fix minors in a row skip the even number between them** (the maintainer, the same day: "If we would need two
  fixes minors, then you just skip the even ver. in between"): 0.11 is followed by 0.13 when no feature minor is due.
- **When a fix minor starts is the pm's call, batched by judgement**, with 10 to 20 decided items as the trigger:
  nearer 10 when the items are severe or a consumer or upstream is waiting on them, nearer 20 when they are not (the
  maintainer: "Batch on your judgement, rough trescholds from old stays, 10-20 items in minor as trigger. Closer to
  lower or upper - you decide by severity/upstream demand"). For a fix minor this count is the start signal; the
  triage runbook's §4 counts stay a lamp for everything else.
- **When a fix minor may cut is the consumers' integration** (D24; the person, 2026-12-20: "-tac releases come out
  after -registry -creator and -lite all integrate the latest feature release and submit the minor-sized bugs that pop up
  during. (it cuts after these fixes are built into it)"). An odd minor cuts only after just-dna-registry,
  just-module-creator and just-dna-lite have each integrated the latest even minor, and each minor-sized defect they
  reported while doing so is built into it. A patch-sized one ships as a patch on `main` and does not wait. The 10–20
  count says when a fix minor **starts**; this gate says when it may **cut**. In force from 0.13, which waited on the
  three integrating 0.12.0.

This replaces the earlier intent, written for after 1.0 and never in force, which had it the other way round (even
minors bugfix only, odd minors features). Agreed: nothing checks it.

## Majors

Roughly as minors. None has been done yet, so the differences are not known.
