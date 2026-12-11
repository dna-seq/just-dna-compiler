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
#                                           OUT/codex-build.txt, and a last line `codex exit N` in the log
#   codex-build.sh wait OUT [SECONDS]       wait up to SECONDS (default 540) for that line; exit 0 when it is
#                                           there, 3 when still running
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
CLONE=$(cd "$HERE/.." && pwd)
PREAMBLE="$HERE/codex-brief-preamble.md"
MODEL=gpt-6.2-astra

die() { printf 'codex-build: %s\n' "$*" >&2; exit 2; }

in_worktrees() {
    case "$1" in "$CLONE"/.worktrees/?*) return 0 ;; *) return 1 ;; esac
}

cmd=${1:-}
[ -n "$cmd" ] || die "usage: codex-build.sh prepare|brief|run|wait ..."
shift

case "$cmd" in
prepare)
    [ $# -eq 2 ] || die "usage: codex-build.sh prepare NAME BASE"
    name=$1 base=$2
    case "$name" in */* | .* | '') die "NAME must be a plain folder name: $name" ;; esac
    wt="$CLONE/.worktrees/$name"
    [ ! -e "$wt" ] || die "$wt exists already"
    git -C "$CLONE" worktree add -q -b "build/$name" "$wt" "$base"
    git -C "$CLONE" worktree lock --reason "just-dna-compiler/lead: Codex build $name" "$wt"
    mkdir -p "$wt/data/interim"
    (cd "$wt" && nice -n 18 uv sync -q --all-packages --group dev --group docs)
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
    mkdir -p "$out"
    out=$(cd "$out" && pwd)
    case "$out" in "$wt" | "$wt"/*) die "OUT must be outside the worktree (the seat's scratchpad)" ;; esac
    [ -d "$wt/data/interim" ] || die "$wt/data/interim is missing: run prepare first"
    [ ! -e "$out/codex-build.log" ] || die "$out/codex-build.log exists: one build per OUT"
    brief=$(cd "$(dirname "$brief")" && pwd)/$(basename "$brief")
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
*)
    die "unknown command $cmd: prepare|brief|run|wait"
    ;;
esac
