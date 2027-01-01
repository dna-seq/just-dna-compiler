#!/bin/sh
# codex-build.sh: the lead's one launch for a Codex build of a roadmap item (desk #487, default applied 2026-12-01).
#
#   codex-build.sh prepare NAME BASE        make .worktrees/NAME on branch build/NAME off BASE, lock it,
#                                           create data/interim, sync the workspace with the docs group (niced; desk #651)
#   codex-build.sh brief WT ITEMFILE KEY=VALUE...
#                                           write WT/data/interim/brief.md: codex-brief-preamble.md with its
#                                           @KEY@ placeholders filled, then ITEMFILE; refuses an unfilled one
#   codex-build.sh run WT BRIEF OUT         start `codex exec` detached (setsid nohup, so a session restart
#                                           does not kill it); log OUT/codex-build.log, final message
#                                           OUT/codex-build.txt, and a last line `codex exit N` in the log; OUT is
#                                           written to WT/data/interim/codex-out, where .claude/watch-builds.sh
#                                           reads it and says the build's end to the lead (as it says an `accept`'s)
#                                           A used OUT (one holding a log) is never overwritten: the run goes to
#                                           OUT-2, OUT-3, ..., and says which
#   codex-build.sh wait OUT [SECONDS]       wait up to SECONDS (default 540) for that line; exit 0 when it is
#                                           there, 3 when still running
#   codex-build.sh accept WT [--known-red NODEID]...
#                                           start the acceptance below detached, as `run` does, from a copy of this
#                                           script (sh reads a script as it goes, so an edit here mid-run once broke
#                                           one); log WT/data/interim/accept.out, last line `accept exit N`. One at
#                                           a time on the machine: refused while any worktree's acceptance runs.
#                                           WT is a path, or a name under .worktrees/
#   codex-build.sh accept-wait WT [SECONDS]
#                                           wait up to SECONDS (default 540) for that line and print the log; exit
#                                           N, or 3 when still running
#   codex-build.sh probe URL                ask a service five times, five seconds apart, and print how many answered
#                                           below 400: one failed probe is not an outage (desk #831)
#   codex-build.sh accept-run WT ...        what `accept` runs, in the foreground:
#                                           the one acceptance every build gets (desk #705, default applied
#                                           2026-12-14), outside the sandbox, every step run whatever the one before
#                                           said, each red with its output whole, the cheap ones first: `ruff check` and `ruff format
#                                           --check`, CI's key type gate where the worktree carries it
#                                           (.github/scripts/key_type_gate.py, RM543), `uv run mypy` where the worktree's pyproject carries
#                                           `[tool.mypy]` (RM544), the full suite at nice 18 (`-n 4`; the schema
#                                           tests are its first testpath, so they are not run twice), the strict docs build. Then, red or green, the files the build
#                                           touched whose path its brief (WT/data/interim/brief.md) never names, by
#                                           path, basename, a partial path with a folder in it, or a named
#                                           directory. Each step has a time limit (ACCEPT_SUITE_SECS, default
#                                           7200, for the suite; ACCEPT_STEP_SECS, default 1200, for the others);
#                                           one that runs past it is stopped and reads RED. A --known-red test (a cut branch's
#                                           unfilled skeleton) is deselected and printed, never silently skipped.
#                                           Logs in WT/data/interim/accept-*.log; exit 0 green, 1 red
#
# Placeholders the preamble takes: RELEASE (0.11), BRANCH (0.11 or main), CLASS (minor or patch), ROADMAP
# (docs/ROADMAP_0_11.md), DATE (2026-12-01), PARALLEL (2 when several builds run at once).
#
# The run stays inside the kit's auto-mode rule 30 (the person's word of 2026-11-26 on delegating to Codex):
# `-p secrets-denied` always, no `--add-dir`, `-o` outside the worktree (the seat's scratchpad), the working folder
# a worktree under the clone's .worktrees/. No `service_tier=fast` (the person, 2026-11-28: only seats get fast).
# `nice -n 18` (DeepVariant holds 19). UV_CACHE_DIR inside WT's git-ignored data/interim and UV_NO_SYNC=1, since
# the shared uv cache is outside the sandbox and `prepare` already synced. If the classifier refuses a command
# here, report its reason; never reshape the command to get past it. Stopgap: the kit's own launcher replaces
# this once released (desk #487's update).
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
# The main clone, whichever worktree's copy of this script runs and from whatever folder: its .worktrees/ is the only one.
CLONE=${CODEX_BUILD_CLONE:-$(dirname "$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)")}
PREAMBLE="$HERE/codex-brief-preamble.md"
MODEL=gpt-6.3-astra  # the kit's implementation tier, classes/base/seatmodels.py (6.2 refused on this account from 2026-12-19)

die() { printf 'codex-build: %s\n' "$*" >&2; exit 2; }

in_worktrees() {
    case "$1" in "$CLONE"/.worktrees/?*) return 0 ;; *) return 1 ;; esac
}

worktree() {
    case "$1" in
        */*) cd "$1" 2> /dev/null && pwd ;;
        *) cd "$CLONE/.worktrees/$1" 2> /dev/null && pwd ;;
    esac
}

# The `--extra` flags CI's workflow syncs, read from WT's own copy, so a base that predates an extra (main has no
# `supplements`, which RM496 added on 0.14) syncs without it instead of failing (2026-12-24, a reviewer's finding).
ci_extras() {
    sed -n 's/.*uv sync[^#]*\(--extra [a-z0-9_-]*\).*/\1/p' "$1/.github/workflows/ci.yml" 2>/dev/null | sort -u | tr '\n' ' '
}
USAGE="prepare|brief|run|wait|accept|accept-wait|accept-run|probe"
cmd=${1:-}
[ -n "$cmd" ] || die "usage: codex-build.sh $USAGE ..."
shift

case "$cmd" in
prepare)
    [ $# -eq 2 ] || die "usage: codex-build.sh prepare NAME BASE"
    name=$1 base=$2
    case "$name" in */* | .* | '') die "NAME must be a plain folder name: $name" ;; esac
    wt="$CLONE/.worktrees/$name"
    [ ! -e "$wt" ] || die "$wt exists already"
    # Two prepares at once raced on .git/config (2026-12-26: `worktree add -b` writes the branch's upstream there,
    # and the second one's "could not lock config file" left a branch with no worktree). Serialized on the
    # .worktrees directory itself, never a lockfile (`@flock-not-a-lockfile`); the sync below runs unlocked.
    mkdir -p "$CLONE/.worktrees"
    flock "$CLONE/.worktrees" sh -c '
        git -C "$1" worktree add -q -b "build/$2" "$3" "$4" &&
            git -C "$1" worktree lock --reason "just-dna-compiler/lead: Codex build $2" "$3"
    ' prepare "$CLONE" "$name" "$wt" "$base"
    mkdir -p "$wt/data/interim"
    # The extras CI installs (`.github/workflows/ci.yml`: `--extra supplements`), so mypy and the suite see pypdf.
    (cd "$wt" && nice -n 18 uv sync -q --all-packages $(ci_extras "$wt") --group dev --group docs)
    printf '%s\n' "$wt"
    ;;
brief)
    [ $# -ge 2 ] || die "usage: codex-build.sh brief WT ITEMFILE KEY=VALUE..."
    wt=$(cd "$1" && pwd) item=$2
    shift 2
    in_worktrees "$wt" || die "$wt is not under $CLONE/.worktrees/"
    [ -f "$item" ] || die "no item file $item"
    out="$wt/data/interim/brief.md"
    mkdir -p "$wt/data/interim"
    python3 - "$PREAMBLE" "$item" "$out" "$@" <<'EOF'
import re
import sys
from pathlib import Path

preamble, item, out, *pairs = sys.argv[1:]
text = Path(preamble).read_text()
for pair in pairs:
    key, sep, value = pair.partition("=")
    if not sep or not re.fullmatch(r"[A-Z]+", key):
        sys.exit(f"codex-build: not KEY=VALUE: {pair}")
    text = text.replace(f"@{key}@", value)
left = sorted(set(re.findall(r"@([A-Z]+)@", text)))
if left:
    sys.exit("codex-build: unfilled placeholders: " + ", ".join(left))
Path(out).write_text(text + "\n" + Path(item).read_text())
print(out)
EOF
    ;;
run)
    [ $# -eq 3 ] || die "usage: codex-build.sh run WT BRIEF OUT"
    wt=$(cd "$1" && pwd) brief=$2 out=$3
    in_worktrees "$wt" || die "$wt is not under $CLONE/.worktrees/"
    [ -f "$brief" ] || die "no brief $brief"
    # Refused before anything is made: an OUT inside the worktree once left an empty directory where the
    # pointer file data/interim/codex-out goes, and the next run could not write it (2026-12-23).
    out=$(realpath -m "$out")
    case "$out" in "$wt" | "$wt"/*) die "OUT must be outside the worktree (the seat's scratchpad)" ;; esac
    # And outside the clone: a relative OUT resolves against the cwd, and `codex-out` given from the clone root
    # once wrote the log into the repository's root (2026-12-25), where nothing a command makes belongs.
    case "$out" in "$CLONE" | "$CLONE"/*) die "OUT must be outside the clone (the seat's scratchpad): $out" ;; esac
    mkdir -p "$out"
    [ -d "$wt/data/interim" ] || die "$wt/data/interim is missing: run prepare first"
    # One build per OUT: a retry into a used OUT goes to OUT-2, OUT-3, ..., the first without a log, so the
    # earlier attempt's log stays readable (the lead's retro of 2026-12-19: a retry was refused here).
    if [ -e "$out/codex-build.log" ]; then
        n=2
        while [ -e "$out-$n/codex-build.log" ]; do n=$((n + 1)); done
        printf '%s holds an earlier build: this one logs to %s-%s\n' "$out" "$out" "$n"
        out="$out-$n"
        mkdir -p "$out"
    fi
    brief=$(cd "$(dirname "$brief")" && pwd)/$(basename "$brief")
    # Where the build logs, for .claude/watch-builds.sh, which says once when it ends.
    printf '%s\n' "$out" > "$wt/data/interim/codex-out"
    WT="$wt" BRIEF="$brief" OUT="$out" MODEL="$MODEL" setsid nohup sh -c '
        cd "$WT" || exit 1
        # Every credential the enricher reads is blanked for the build (RM526: a pytest diagnostic printed the
        # NCBI key from .env into a Codex session). An exported "" wins over .env (`@credential-where-read`).
        NCBI_API_KEY= PHARMVAR_API_KEY= ALPHAGENOME_API_KEY= HF_TOKEN= JUST_DNA_SNAPSHOT_PROXY_TOKEN= \
        UV_CACHE_DIR="$WT/data/interim/uv-cache" UV_NO_SYNC=1 nice -n 18 codex exec -p secrets-denied \
            -m "$MODEL" -s workspace-write -C "$WT" --ephemeral -o "$OUT/codex-build.txt" \
            "$(cat "$BRIEF")" > "$OUT/codex-build.log" 2>&1
        echo "codex exit $?" >> "$OUT/codex-build.log"
    ' > /dev/null 2>&1 < /dev/null &
    printf 'started: log %s/codex-build.log\n' "$out"
    ;;
wait)
    [ $# -ge 1 ] || die "usage: codex-build.sh wait OUT [SECONDS]"
    log="$1/codex-build.log" secs=${2:-540}
    end=$(( $(date +%s) + secs ))
    while [ "$(date +%s)" -lt "$end" ]; do
        if [ -f "$log" ] && grep -q '^codex exit' "$log"; then
            grep '^codex exit' "$log" | tail -n 1
            exit 0
        fi
        sleep 15
    done
    printf 'still running: %s\n' "$log"
    exit 3
    ;;
accept)
    [ $# -ge 1 ] || die "usage: codex-build.sh accept WT [--known-red NODEID]..."
    wt=$(worktree "$1") || die "no worktree $1"
    shift
    in_worktrees "$wt" || die "$wt is not under $CLONE/.worktrees/"
    logs="$wt/data/interim"
    mkdir -p "$logs"
    if [ -f "$logs/accept.pid" ] && kill -0 "$(cat "$logs/accept.pid")" 2> /dev/null; then
        die "an acceptance of $wt is running (pid $(cat "$logs/accept.pid")): accept-wait it"
    fi
    # One acceptance on the machine at a time, any worktree's (retro of 2026-12-20, desk #911): two suites side by
    # side ran 8 workers against the 4-worker limit, and nothing but the lead's memory stood between them.
    for other in "$CLONE"/.worktrees/*/data/interim/accept.pid; do
        [ -f "$other" ] || continue
        if kill -0 "$(cat "$other")" 2> /dev/null; then
            owt=${other%/data/interim/accept.pid}
            die "another acceptance is running, in $owt (pid $(cat "$other")): accept-wait it first"
        fi
    done
    cp "$HERE/codex-build.sh" "$logs/accept-run.sh"
    : > "$logs/accept.out"
    CODEX_BUILD_CLONE="$CLONE" LOGS="$logs" WT="$wt" setsid nohup sh -c '
        echo $$ > "$LOGS/accept.pid"
        # The first line names this run, so .claude/watch-builds.sh keys its ending on the run, not on the
        # log'"'"'s mtime (2026-12-22: a finished red log was said again, as new, when the next acceptance began).
        echo "accept start $(date -u +%Y-%m-%dT%H:%M:%SZ) pid $$" > "$LOGS/accept.out"
        sh "$LOGS/accept-run.sh" accept-run "$WT" "$@" >> "$LOGS/accept.out" 2>&1
        echo "accept exit $?" >> "$LOGS/accept.out"
        rm -f "$LOGS/accept.pid"
    ' sh "$@" > /dev/null 2>&1 < /dev/null &
    printf 'started: log %s/accept.out\n' "$logs"
    ;;
accept-wait)
    [ $# -ge 1 ] || die "usage: codex-build.sh accept-wait WT [SECONDS]"
    wt=$(worktree "$1") || die "no worktree $1"
    log="$wt/data/interim/accept.out" secs=${2:-540}
    [ -f "$log" ] || die "no acceptance was started in $wt"
    end=$(( $(date +%s) + secs ))
    while :; do
        code=$(sed -n '$s/^accept exit //p' "$log")
        if [ -n "$code" ]; then
            cat "$log"
            exit "$code"
        fi
        pid=$(cat "$wt/data/interim/accept.pid" 2> /dev/null || true)
        if [ -n "$pid" ] && ! kill -0 "$pid" 2> /dev/null; then
            cat "$log"
            die "the acceptance (pid $pid) died before its exit line: start it again"
        fi
        [ "$(date +%s)" -lt "$end" ] || break
        sleep 5
    done
    printf 'still running: %s\n' "$log"
    exit 3
    ;;
probe)
    [ $# -eq 1 ] || die "usage: codex-build.sh probe URL"
    answered=0
    for try in 1 2 3 4 5; do
        [ "$try" = 1 ] || sleep 5
        status=$(curl -sL -o /dev/null -m 20 -w '%{http_code}' "$1" || true)
        case "$status" in 2?? | 3??) answered=$((answered + 1)) ;; esac
        printf 'try %s: %s\n' "$try" "$status"
    done
    printf 'answered %s of 5: %s\n' "$answered" "$1"
    [ "$answered" -gt 0 ]
    ;;
accept-run)
    [ $# -ge 1 ] || die "usage: codex-build.sh accept-run WT [--known-red NODEID]..."
    wt=$(worktree "$1") || die "no worktree $1"
    shift
    deselect=""
    while [ $# -gt 0 ]; do
        [ "$1" = --known-red ] && [ $# -ge 2 ] || die "usage: codex-build.sh accept-run WT [--known-red NODEID]..."
        printf 'accept: known red, deselected: %s\n' "$2"
        deselect="$deselect --deselect $2"
        shift 2
    done
    in_worktrees "$wt" || die "$wt is not under $CLONE/.worktrees/"
    logs="$wt/data/interim"
    mkdir -p "$logs"
    red=0
    step() {
        name=$1
        shift
        secs=$1
        shift
        printf 'accept: %s ... ' "$name"
        # A time limit on each step (retro of 2026-12-16, item 3): on the failing /data a test call once sat in
        # disk wait with no end. GNU timeout runs the step in its own process group and signals the whole group,
        # so pytest-xdist's workers go with it; a minute after TERM it sends KILL.
        (cd "$wt" && timeout --kill-after=60 "$secs" "$@") > "$logs/accept-$name.log" 2>&1
        code=$?
        if [ "$code" = 0 ]; then
            printf 'green\n'
            return 0
        fi
        if [ "$code" = 124 ] || [ "$code" = 137 ]; then
            printf 'RED: no end after %s s, stopped (%s); look at the disk before running it again\n' \
                "$secs" "$logs/accept-$name.log"
            tail -n 20 "$logs/accept-$name.log"
            return 1
        fi
        printf 'RED (%s)\n' "$logs/accept-$name.log"
        # The log stays whole on disk; the screen gets pytest's failure sections and summary, not its
        # progress dots (the first real run, on RM546, printed ten thousand of them). A log with no such
        # section (ruff, the docs build) is printed whole.
        awk '/^=+ (FAILURES|ERRORS|short test summary info) =+$/ {on=1} on' "$logs/accept-$name.log" > "$logs/accept-$name.red"
        if [ -s "$logs/accept-$name.red" ]; then cat "$logs/accept-$name.red"; else cat "$logs/accept-$name.log"; fi
        return 1
    }
    suite_secs=${ACCEPT_SUITE_SECS:-7200} step_secs=${ACCEPT_STEP_SECS:-1200}
    # Its own --basetemp: pytest keeps only the three newest /tmp/pytest-of-USER/pytest-N folders, so another session's
    # run started meanwhile deletes this one's under it (2026-12-23: RM628's acceptance lost 8538 tests that way).
    # Outside every checkout: a test that chdirs to tmp_path and reads a credential walks up for a `.env`, and from
    # WT/data/interim it reached the clone root's real one (2026-12-23: `test_no_key_anywhere_refuses` red in every
    # acceptance since the basetemp moved into the worktree, green alone).
    basetemp="${XDG_CACHE_HOME:-$HOME/.cache}/just-dna-accept/$(basename "$wt")/pytest-basetemp"
    # Sync as CI does before any step (2026-12-24: the first full 0.14 run would have gone red on mypy alone, for
    # want of the `supplements` extra CI installs; `uv run` syncs inexactly, so the extra stays for every step).
    (cd "$wt" && nice -n 18 uv sync -q --all-packages $(ci_extras "$wt") --group dev --group docs) || die "uv sync with the CI extras failed in $wt"
    mkdir -p "$(dirname "$basetemp")"
    # The cheap steps first, and every step runs whatever the one before it said (the retro of 2026-12-30: on five
    # days of one week a suite of 45 to 110 minutes ended, and only then did lint, a format or a type error show;
    # each time the lead ran the remaining steps by hand). The last line still says red when any step was.
    step lint "$step_secs" nice -n 18 uv run ruff check . || red=1
    step format "$step_secs" nice -n 18 uv run ruff format --check . || red=1
    if [ -f "$wt/.github/scripts/key_type_gate.py" ]; then
        step keytypes "$step_secs" nice -n 18 uv run python .github/scripts/key_type_gate.py || red=1
    fi
    if grep -q '^\[tool\.mypy\]' "$wt/pyproject.toml"; then
        step mypy "$step_secs" nice -n 18 uv run mypy || red=1
    fi
    # shellcheck disable=SC2086
    step suite "$suite_secs" nice -n 18 uv run pytest -n 4 -q $deselect -p no:cacheprovider -o addopts=--import-mode=importlib \
        --basetemp "$basetemp" || red=1
    step docs "$step_secs" nice -n 18 uv run --group docs properdocs build --strict -f mkdocs.yml \
        -d "$logs/accept-site" || red=1
    brief="$logs/brief.md"
    if [ -f "$brief" ]; then
        unnamed=$(git -C "$wt" status --porcelain --untracked-files=all -- . ':!data' | cut -c4- \
            | sed 's/.* -> //' | while read -r path; do
                named=""
                grep -qF "$path" "$brief" && named=1
                grep -qF "\`$(basename "$path")\`" "$brief" && named=1
                dir=$(dirname "$path")
                [ "$dir" != . ] && grep -qF "\`$dir/\`" "$brief" && named=1
                # A brief's partial path, from some folder down (retro of 2026-12-16, item 4: a brief naming
                # `cli/pass_commands.py` for enricher/src/just_dna_enricher/cli/pass_commands.py). At least
                # one folder stays in it, so a bare basename still needs its backticks.
                tail=${path#*/}
                while [ -z "$named" ] && [ "$tail" != "${tail#*/}" ]; do
                    grep -qF "$tail" "$brief" && named=1
                    tail=${tail#*/}
                done
                [ -n "$named" ] || printf '%s\n' "$path"
            done)
        if [ -n "$unnamed" ]; then
            printf 'accept: touched, never named in the brief (read each against the item):\n%s\n' "$unnamed"
        else
            printf 'accept: every touched file is named in the brief\n'
        fi
    else
        printf 'accept: no brief at %s, so the touched-files check did not run\n' "$brief"
    fi
    exit $red
    ;;
*)
    die "unknown command $cmd: $USAGE"
    ;;
esac
