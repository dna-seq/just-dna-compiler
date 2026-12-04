#!/bin/sh
# land-build.sh: land one Codex build into its target branch (desk #488, default applied 2026-12-01).
#
#   land-build.sh WT TARGET_WT MSGFILE PATH...
#
# 1. In the build worktree WT (under the clone's .worktrees/), stages exactly the PATHs named, shows what is staged,
#    and commits it on WT's branch with MSGFILE as the message. Never a blind stage: a path not named stays out, and
#    anything left unstaged afterwards is printed.
# 2. In TARGET_WT (the worktree holding the target branch, e.g. .worktrees/010, or the primary checkout for main),
#    which must be clean, merges WT's branch with --no-ff. A conflict in docs/CHANGELOG.md or a docs/ROADMAP*.md
#    file is resolved by keeping both sides (.claude/keep-both.py); a conflict anywhere else aborts the merge and
#    exits 4 with the files named, the target left as it was.
# 3. Unlocks WT and prints the line that removes it, for the person.
#
# It never pushes and never runs the tests: the lead reads the merged CHANGELOG top and the diff, runs the suite at
# nice 18, and pushes. Exit 0 landed; 2 a refusal before anything changed; 4 a conflict it would not resolve.
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
CLONE=$(cd "$HERE/.." && pwd)

die() { printf 'land-build: %s\n' "$*" >&2; exit 2; }

[ $# -ge 4 ] || die "usage: land-build.sh WT TARGET_WT MSGFILE PATH..."
wt=$(cd "$1" && pwd) target=$(cd "$2" && pwd) msg=$3
shift 3
case "$wt" in "$CLONE"/.worktrees/?*) ;; *) die "$wt is not under $CLONE/.worktrees/" ;; esac
[ -f "$msg" ] || die "no message file $msg"
msg=$(cd "$(dirname "$msg")" && pwd)/$(basename "$msg")
branch=$(git -C "$wt" symbolic-ref --short HEAD) || die "$wt has a detached HEAD"
tbranch=$(git -C "$target" symbolic-ref --short HEAD) || die "$target has a detached HEAD"
[ "$branch" != "$tbranch" ] || die "WT and TARGET_WT are on the same branch $branch"
[ -z "$(git -C "$target" status --porcelain --untracked-files=no)" ] || die "$target has uncommitted changes"
[ -z "$(git -C "$wt" diff --cached --name-only)" ] || die "$wt already has staged changes; land-build stages only the paths it is given"

# 1. commit the named paths on the build branch
git -C "$wt" add -- "$@"
echo "== staged in $wt ($branch):"
git -C "$wt" diff --cached --stat
[ -n "$(git -C "$wt" diff --cached --name-only)" ] || die "nothing staged from the named paths"
git -C "$wt" commit -q -F "$msg"
git -C "$wt" log --oneline -1
left=$(git -C "$wt" status --porcelain)
if [ -n "$left" ]; then
    echo "== left out of the commit in $wt (not named):"
    printf '%s\n' "$left"
fi

# 2. merge into the target
echo "== merging $branch into $tbranch in $target"
if git -C "$target" merge -q --no-ff --no-edit "$branch"; then
    :
else
    conflicted=$(git -C "$target" diff --name-only --diff-filter=U)
    others=$(printf '%s\n' "$conflicted" | grep -v -E '^docs/(CHANGELOG\.md|ROADMAP[A-Z0-9_]*\.md)$' || true)
    if [ -n "$others" ]; then
        git -C "$target" merge --abort
        printf 'land-build: conflicts outside the CHANGELOG and roadmap files; merge aborted, nothing landed:\n%s\n' "$others" >&2
        exit 4
    fi
    for f in $conflicted; do
        if ! python3 "$HERE/keep-both.py" "$target/$f"; then
            git -C "$target" merge --abort
            echo "land-build: keep-both refused $f; merge aborted" >&2
            exit 4
        fi
        git -C "$target" add -- "$f"
    done
    git -C "$target" commit -q --no-edit
    echo "== resolved by keeping both sides (read the top of each before pushing):"
    printf '%s\n' "$conflicted"
fi
git -C "$target" log --oneline -1

# 3. unlock the build worktree for the person
git -C "$CLONE" worktree unlock "$wt" 2>/dev/null || true
rel=${wt#"$CLONE"/}
echo "unlocked: to delete git -C $CLONE worktree remove $rel && git -C $CLONE branch -d $branch"
