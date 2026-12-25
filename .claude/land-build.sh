#!/bin/sh
# land-build.sh: land one Codex build into its target branch (desk #488, default applied 2026-12-01).
#
#   land-build.sh WT TARGET_WT MSGFILE PATH...
#
# 1. In the build worktree WT (under the clone's .worktrees/), stages exactly the PATHs named, shows what is staged,
#    and commits it on WT's branch with MSGFILE as the message. Never a blind stage: a path not named stays out, and
#    anything left unstaged afterwards is printed. When none of the PATHs has a change and WT is clean (a re-run after
#    resolving step 2's conflict by hand, or a build already committed), the commit is skipped, and MSGFILE becomes
#    step 3's merge message instead, so it is never dropped.
# 2. Merges the target branch into WT's branch first, inside WT, when another build landed on the target since WT
#    branched (desk #642, default applied 2026-12-10). The CHANGELOG, roadmap and upgrade-note files are resolved by keeping both
#    sides; any other conflict is left in WT for the lead, with the files named, and the script exits 4: resolve and
#    commit in WT, re-run the touched tests, then run this script again with the same arguments.
# 3. In TARGET_WT (the worktree holding the target branch, e.g. .worktrees/010, or the primary checkout for main),
#    which must be clean, merges WT's branch with --no-ff. A conflict in docs/CHANGELOG.md, a docs/ROADMAP*.md or a docs/INTEGRATION_*.md
#    file is resolved by keeping both sides (.claude/keep-both.py); a conflict anywhere else aborts the merge and
#    exits 4 with the files named, the target left as it was.
# 4. Checks that every `**Built` paragraph the merge added to docs/ROADMAP.md sits under one of the items the branch
#    names (.claude/built-under.py; desk #911, retro item 2) and that no docs/INTEGRATION_*.md has a table a blank line
#    cuts in two (.claude/split-tables.py), then unlocks WT and prints the line that removes it.
# 5. Names the desk items MSGFILE cites (`desk #N`), so their Taken line is posted in the same turn (desk #650).
#
# It never pushes and never runs the tests: the lead reads the merged CHANGELOG top and the diff, runs the suite at
# nice 18, and pushes. Exit 0 landed; 2 a refusal before anything changed; 4 a conflict it would not resolve; 3 landed,
# but a Built paragraph sits under another item or a table is split: fix it, commit, then push.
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

# 1. commit the named paths on the build branch; with nothing to commit, MSGFILE is the landing merge's message
msg_on_merge=0
git -C "$wt" add -- "$@"
if [ -z "$(git -C "$wt" diff --cached --name-only)" ]; then
    [ -z "$(git -C "$wt" status --porcelain --untracked-files=no)" ] || die "nothing staged from the named paths"
    echo "== nothing to commit in $wt: landing $branch as it stands, MSGFILE as the merge message"
    msg_on_merge=1
else
    echo "== staged in $wt ($branch):"
    git -C "$wt" diff --cached --stat
    git -C "$wt" commit -q -F "$msg"
fi
git -C "$wt" log --oneline -1
left=$(git -C "$wt" status --porcelain)
if [ -n "$left" ]; then
    echo "== left out of the commit in $wt (not named):"
    printf '%s\n' "$left"
fi

# Resolve the CHANGELOG and roadmap conflicts of a merge in DIR by keeping both sides and print them (status 0), or
# print the conflicted files it will not resolve (status 1).
keep_both_in() {
    dir=$1
    conflicted=$(git -C "$dir" diff --name-only --diff-filter=U)
    others=$(printf '%s\n' "$conflicted" | grep -v -E '^docs/(CHANGELOG\.md|ROADMAP[A-Z0-9_]*\.md|INTEGRATION_[0-9_]+\.md)$' || true)
    [ -z "$others" ] || { printf '%s\n' "$others"; return 1; }
    for f in $conflicted; do
        python3 "$HERE/keep-both.py" "$dir/$f" || { printf '%s (keep-both refused)\n' "$f"; return 1; }
        git -C "$dir" add -- "$f"
    done
    printf '%s\n' "$conflicted"
    return 0
}

# 2. bring the target into the build branch first, in WT
if ! git -C "$wt" merge-base --is-ancestor "$tbranch" "$branch"; then
    echo "== merging $tbranch into $branch in $wt first (another build landed)"
    if ! git -C "$wt" -c merge.conflictStyle=diff3 merge -q --no-ff --no-edit "$tbranch"; then
        if listed=$(keep_both_in "$wt"); then
            git -C "$wt" commit -q --no-edit
            echo "== resolved in $wt by keeping both sides (read the top of each):"
            printf '%s\n' "$listed"
        else
            printf 'land-build: merging %s into %s left conflicts in %s; resolve and commit there, re-run the touched tests, then run land-build again:\n%s\n' \
                "$tbranch" "$branch" "$wt" "$listed" >&2
            exit 4
        fi
    fi
    git -C "$wt" log --oneline -1
fi

# 3. merge into the target
echo "== merging $branch into $tbranch in $target"
# The landing merge's message: MSGFILE when step 1 committed nothing, else git's own (the build commit carries MSGFILE).
if [ "$msg_on_merge" = 1 ]; then set -- -F "$msg"; else set -- --no-edit; fi
if git -C "$target" -c merge.conflictStyle=diff3 merge -q --no-ff "$@" "$branch"; then
    :
else
    conflicted=$(git -C "$target" diff --name-only --diff-filter=U)
    others=$(printf '%s\n' "$conflicted" | grep -v -E '^docs/(CHANGELOG\.md|ROADMAP[A-Z0-9_]*\.md|INTEGRATION_[0-9_]+\.md)$' || true)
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
    git -C "$target" commit -q "$@"
    echo "== resolved by keeping both sides (read the top of each before pushing):"
    printf '%s\n' "$conflicted"
fi
git -C "$target" log --oneline -1

# 4. each Built paragraph the merge added sits under its own item
built_home=0
python3 "$HERE/built-under.py" "$target" "$branch" || built_home=3
# 4b. no upgrade note has a table a blank line cut in two (a keep-both of two appended rows leaves one)
python3 "$HERE/split-tables.py" "$target" || built_home=3

# 4. unlock the build worktree for the person
git -C "$CLONE" worktree unlock "$wt" 2>/dev/null || true
rel=${wt#"$CLONE"/}
echo "unlocked: to delete git -C $CLONE worktree remove $rel && git -C $CLONE branch -d $branch"

# 5. desk items the landed message cites: post their Taken line in this same turn (desk #650, default applied).
desk=$(grep -o -i -E 'desk #[0-9]+' "$msg" 2>/dev/null | grep -o -E '[0-9]+' | sort -un | tr '\n' ' ')
if [ -n "$desk" ]; then
    echo "desk: this landing cites desk item(s) $desk: post each one's **Taken:** line now (classes/desk/post.py), where the step was the lead's"
fi
if [ "$built_home" != 0 ]; then
    echo "land-build: landed, but a Built paragraph sits under another item or a table is split (above): fix it, commit, then push" >&2
    exit 3
fi
