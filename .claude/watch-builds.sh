#!/bin/sh
# watch-builds.sh: one watcher line when a Codex build or an acceptance under .worktrees/ ends (retro of
# 2026-12-16, item 2: an acceptance that ended while the lead was idle waited for its next prompt).
#
#   watch-builds.sh [--every SECONDS] [--once]
#
# Run in the clone's root, under the lead (the kit's D42): `[seat.lead.watch.builds] cmd = "sh
# .claude/watch-builds.sh"`. It reads, in each worktree under .worktrees/:
#
#   data/interim/accept.out      `codex-build.sh accept`'s log, whose last line is `accept exit N` once it ends
#   data/interim/codex-out       the OUT folder `codex-build.sh run` wrote there, whose codex-build.log ends
#                                `codex exit N`
#
# and says each ending once, a pointer and never the log:
#
#   accept: 013-rm541 ended, exit 0 (green): sh .claude/codex-build.sh accept-wait 013-rm541 0
#   codex build: 013-rm541 ended, exit 0: /path/to/OUT/codex-build.txt
#   codex build: 013-rm541 ended, exit 0, NO FILE CHANGED (an empty build): /path/to/OUT/codex-build.txt
#
# What was said is kept in the clone's git directory (watch-builds.said), one key a line: the log's path and
# the run it holds. An acceptance log names its run on its first line (`accept start <UTC> pid <N>`, written by
# `codex-build.sh accept`), and that line is the key; an older log without one, and a Codex build log (each run
# has an OUT folder of its own), are keyed on their modification time. So a restart says only what ended while
# it was down, a log rewritten by the next run is said again once that run ends, and a finished log touched
# later is never said twice (2026-12-22: rm544p3's red was said again as a second acceptance began). The first
# start ever records what has already ended and says nothing of it.
#
# --every is the poll interval (default 20 s); --once polls once and exits (a look by hand).
set -u
EVERY=20
ONCE=""
while [ $# -gt 0 ]; do
    case "$1" in
    --every) EVERY=$2; shift 2 ;;
    --once) ONCE=1; shift ;;
    *) echo "usage: watch-builds.sh [--every SECONDS] [--once]" >&2; exit 2 ;;
    esac
done
gitdir=$(git rev-parse --git-common-dir 2> /dev/null) || { echo "watch-builds: not in a git clone" >&2; exit 2; }
said="$gitdir/watch-builds.said"
first=""
[ -f "$said" ] || { first=1; : > "$said"; }

# ended LOG PATTERN: the exit code on the log's last line matching PATTERN, or nothing while it runs
ended() {
    [ -f "$1" ] || return 0
    tail -n 1 "$1" | sed -n "s/^$2 \\([0-9][0-9]*\\)\$/\\1/p"
}

poll() {
    for wt in .worktrees/*/; do
        wt=${wt%/}
        name=${wt#.worktrees/}
        log="$wt/data/interim/accept.out"
        code=$(ended "$log" "accept exit")
        if [ -n "$code" ]; then
            run=$(head -n 1 "$log" | sed -n 's/^accept start //p')
            [ -n "$run" ] || run=$(stat -c %Y "$log")
            key="$log $run"
            if ! grep -qxF "$key" "$said"; then
                printf '%s\n' "$key" >> "$said"
                if [ -z "$first" ]; then
                    verdict=red
                    [ "$code" = 0 ] && verdict=green
                    printf 'accept: %s ended, exit %s (%s): sh .claude/codex-build.sh accept-wait %s 0\n' \
                        "$name" "$code" "$verdict" "$name"
                fi
            fi
        fi
        pointer="$wt/data/interim/codex-out"
        [ -f "$pointer" ] || continue
        out=$(cat "$pointer")
        log="$out/codex-build.log"
        code=$(ended "$log" "codex exit")
        if [ -n "$code" ]; then
            key="$log $(stat -c %Y "$log")"
            if ! grep -qxF "$key" "$said"; then
                printf '%s\n' "$key" >> "$said"
                # Codex commits nothing, so a build that wrote anything leaves the worktree dirty. A clean one
                # built nothing (it stopped at the brief's scope rule, 2027-01-01, and read as a finished build).
                empty=""
                [ -n "$(git -C "$wt" status --porcelain 2> /dev/null)" ] || empty=", NO FILE CHANGED (an empty build)"
                [ -n "$first" ] || printf 'codex build: %s ended, exit %s%s: %s/codex-build.txt\n' \
                    "$name" "$code" "$empty" "$out"
            fi
        fi
    done
    first=""
}

while :; do
    poll
    [ -z "$ONCE" ] || exit 0
    sleep "$EVERY"
done
