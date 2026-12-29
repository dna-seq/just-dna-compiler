# The release steps as a beads run (a pilot, kit item B51)

`patch-release.formula.toml` is a patch from the cut worktree to the publish (the page's "Patches", with "Minors" step 9),
in the order the lead ran 0.13.1; `after-publish.formula.toml` is step 10, what follows the publish. A step is a row only
where an outside check exists (acceptance, the merge, the gates and CI at the publish commit, the publish, the tag, the
notes' claims, CI on the docs refresh, the announcement after it); the rest is a checklist in the run's root description,
done in order and named in the last close reason (the B51 verdict, agents-kit/builder 655568565, 2026-12-27). The
page is the authority. Without bd, read a file from top to bottom and do what it says.

**The store** is a folder of its own in the home directory, `~/.local/state/just-dna-compiler/release-runs`, never inside
the clone. Tried on 2026-12-16 with bd 1.3.4: `bd init` inside a clone changed `.gitignore`, hid every `SESSION*.md` from
git and set the clone's origin as the store's push remote. On the NTFS disk, beside two heavy readers, it took about four
minutes; in the home directory, 5 seconds.

Once per machine (CLONE is this repository's folder, written out):

    mkdir -p ~/.local/state/just-dna-compiler/release-runs
    cd ~/.local/state/just-dna-compiler/release-runs && bd init -p jdcrel --skip-hooks --skip-agents --non-interactive --role maintainer
    mkdir -p .beads/formulas && ln -s CLONE/.claude/molecules/*.formula.toml .beads/formulas/

On this machine the store exists since 2026-12-16 with after-publish linked; a new formula needs only its own `ln -s`.

`B` stands for `bd -C ~/.local/state/just-dna-compiler/release-runs`. Each patch, before the cut worktree:

    B mol pour patch-release --var version=X.Y.Z --var minor=0_N --var previous=vX.Y.W
    B update RUN --title "Patch X.Y.Z"

Each release, when the `pypi` watcher says the version is out:

    B mol pour after-publish --var version=X.Y.Z --var minor=0_N --var commit=ON_MAIN --var built=BUILT_FROM --var dists=FOLDER
    B update RUN --title "After the publish of X.Y.Z"

`commit` is the commit on `main` where the gates and CI passed (the merge, or a docs-only commit after it), `built` the one the files were built from, both as full
40-character ids; they are the same when the files were built on `main`.

    # find the open run, after a reset
    B list --type molecule --status open
    # its steps in order, each with its state
    B list --parent RUN --status all --limit 0 --json | jq -r 'sort_by(.title)[]|"\(.status) \(.id) \(.title)"'
    # read one step, its commands intact
    B show STEP --json | jq -r '.[0].description'
    # take it: refused when another seat has it
    B update STEP --claim
    # finish it: refused before its turn, and then never --force
    B close STEP --reason "WHAT THE CHECK PRINTED"
    # undo a step found wrong
    B reopen STEP --reason "WHY"

`B mol current RUN` lists the steps out of order, and `B show STEP` without `--json` wraps long commands and drops
backslashes: read a command the raw way.
