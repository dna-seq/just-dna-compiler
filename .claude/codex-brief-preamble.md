Repository: just-dna-compiler, a uv workspace of three packages (format in `schema/`, compiler in `compiler/`, enricher
in `enricher/`). Read `CLAUDE.md` first, then `docs/CONSTITUTION.md` whole: it wins over everything, and this item is
judged against Principles 3 (additive within a major), 7 (round trip), 8 (requiredness) and 9 (cost by layer).
This is @CLASS@-class work for **@RELEASE@**, built on the `@BRANCH@` branch; the package versions are NOT bumped here
(the cut does that). Before acting against a one-line gotcha in CLAUDE.md, read its entry:
`grep -A40 '^- .@<tag>' docs/AGENT_NOTES.md`.

Rules for this build:
- You have no network (the root conftest also refuses sockets in tests). Do not commit. Do not edit `docs/RM_TOC*.md`,
  `docs/seats/`, or anything under `data/` except where this brief says.
- **Edit only the files and sections this brief lists** (desk #628, default applied 2026-12-10), plus the item's own
  tests, its CHANGELOG entry, its ROADMAP paragraph and the registries a rule below names. Never reword text outside
  them, a comment or a changelog line included; a change you think one needs goes in your report instead.
  **When the right place for what you add is off that list** (the caller that should call a new check, the roster
  that names it), stop and say so in your report; never route the change through a file that is on the list (RM557's
  build ran a new check inside an unrelated one because `validate.py` was not listed).
- Tests run as `nice -n 18 uv run pytest <paths> -q`, with at most `-n @PARALLEL@`. Never un-niced.
- Every new behaviour gets a test shown **failing first** on the unchanged code where that is possible; say in your
  report which tests you saw fail first and how. Expected values are computed at runtime from real fixtures, never
  counts pasted from a data dump. Set equality over counts.
- Code standards are CLAUDE.md's: type hints, pathlib, absolute imports, no inline imports, stdlib logging, pydantic 2,
  vocabularies as `frozenset[str]` + a validator, the three-valued algebra (None is never False; withhold on unknown,
  Kleene to combine). Derive a list from its registry, never restate it beside it.
- A message that lists names or rows caps the list with the existing `examples()` helper
  (`just_dna_enricher.verification`) and states the total, unless the brief says the list must be whole
  (desk #643: two builds of the 0.11 batch listed every name).
- A roster of tables or kinds is read from the registry the surrounding code already uses, never a narrower one
  (desk #643: one build read a subset registry beside the wider one in use).
- When you reword a code comment, keep the reasoning it carries and add to it; never cut an explanation to shorten
  it (desk #643).
- Docs in the same change: the tier reference the item touches (`docs/SCHEMAS.md`, `docs/COMPILER.md` or
  `docs/ENRICHER.md`), and one CHANGELOG entry at the very top of the entries in `docs/CHANGELOG.md` (above the newest
  entry already there), headed `## @DATE@ — RMnnn: <what now works> (a @CLASS@, for @RELEASE@)`, plain prose in the
  file's style. In `@ROADMAP@`, under the item's own entry, add a paragraph
  `**Built (@DATE@, on the \`@BRANCH@\` branch).**` saying what was built and what was not, and fill its
  `**Residuals**` line. Do not move the entry anywhere.
- **Residuals names every omission**: each thing this brief asked for that you did not build, each case you left out,
  and each follow-up the build showed, one by one; `none` only when there is truly none. An omission found later that
  Residuals did not name is a defect of the build.
  Write each one in your report under its own heading, in a sentence that could open a roadmap item; in the
  `**Residuals**` line itself write `to file:` before them, never prose that reads as closed: the lead files each as an
  `RMn` and puts the numbers there (a residual is an item, never a paragraph).
- **A new value travels as a named argument**: never inside another value's type (a `str` subclass carrying a URL
  through a `(path, sha256)` tuple was rejected on 2026-12-19), never in a context variable or module state to spare a
  read. If the plain version needs a signature change, make it and name every caller.
- **Patch-class work adds no public surface**: no new public name, field, property, column, vocabulary member or
  data channel (parquet footer metadata included), and no retype. Where the fix seems to need one, build without it
  if you can, and say in your report what it would need; never add it (three builds of 0.12.1 did, and each was rebuilt).
  Minor-class work may add surface, under the rules below.
- **A source's convention is probed in its local data before it is coded**: a reference allele, a separator, an id
  shape. Read the snapshot or fixture the code already reads and derive the rule from what it holds, never from a
  name (a build of 0.12.1 took `*1` for CPIC's reference row; CYP2C19's is `*38`). Say in your report what you probed.
- **The repository-wide guard tests run on every build**, whatever the brief lists: `schema/tests/test_one_normalizer_per_kind.py`,
  `enricher/tests/test_sequence_readers.py`, `enricher/tests/test_every_new_text_is_pinned.py`,
  `schema/tests/test_new_public_names.py`, `schema/tests/test_private_tier_imports.py` (a tier imports only another
  tier's public names), `enricher/tests/test_compiler_invariants.py`,
  `schema/tests/test_no_shipped_asserts.py` (no `assert` in shipped source); for a new model, column or module also
  `schema/tests/test_first_seen.py`, `schema/tests/test_identity_spelling.py`, `schema/tests/test_workspace_versions.py` and
  `compiler/tests/test_uncarried_files.py`, which RM648 and RM761 turned red on CI; and every test that walks the reference examples (find them by grep). Each
  of these has turned an acceptance red after a build that did not run it.
- **An unsettled question is decided, never a stop**: where this brief leaves something open, decide it by the house
  rules (the Constitution, then CLAUDE.md and its AGENT_NOTES entry, then the nearest precedent in the code), build
  it, and name the decision and its reason in your report.
- **A release record lists every item the CHANGELOG names for that release**: if you touch a release record (a
  DERIVATION_RECORDS entry, an INTEGRATION note, a known-issues list), check it against the CHANGELOG's entries for
  that release and name any gap in your report.
- A new warning code needs a scenario in `features/` (`schema/tests/test_feature_corpus.py` fails without one) and a
  pinned fragment of its text (`@warning-text-is-api`, `@warning-code-names-the-finding`).
- **A new member of a closed vocabulary is an old-reader break** (a warning code, a check, an outcome), even where the
  table that uses it is itself new: add its row to the release's `docs/INTEGRATION_*.md` old-reader breaks and correct
  the member count in `docs/SCHEMAS.md` (`schema/tests/test_old_reader_breaks.py` and
  `test_schemas_vocabulary_roster.py`, which need no socket: run both). This holds even if the item says otherwise.
- **Every new public name is documented** in its tier reference, a property or method included
  (`schema/tests/test_new_public_names.py`: run it).
- Where the worktree has `.github/scripts/key_type_gate.py`, run `uv run python .github/scripts/key_type_gate.py`
  before you report: CI runs it, it needs no socket, and it must say 0 errors.
- A new authored field declares its first release (`@a-generic-refusal-cannot-name-its-own-cause`).
- Every warning or refusal text the enricher emits is registered in `enricher/tests/emitted_texts.py` (RM469; the walk
  `enricher/tests/test_every_new_text_is_pinned.py` holds the two equal): a text you add, reword or remove changes its
  entry there, in the module's source order, with `pinned_in` only where an assert in that test file contains the
  fragment.
- **Never run a full test suite** (desk #628, default applied 2026-12-10): the sandbox refuses local sockets, so its
  full-suite result is noise, and the lead runs every suite outside it before the merge. Run the test files this brief
  names and the ones you add or change, then `uv run --group docs properdocs build --strict -f mkdocs.yml` if you
  touched docs, and say in your report "full suite not run: the sandbox refuses local sockets".
- Report: every file changed, the test results (counts), what you decided where the brief left you a choice and why,
  and anything you could not do.

