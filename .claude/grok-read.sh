#!/bin/sh
# grok-read.sh: the outside pass/fail read of one Codex build, set up the same way every time (desk #649, default
# applied 2026-12-11).
#
#   grok-read.sh WT ITEM S [BASE]   make S/src, the kit's outbound copy of the build (WT's working tree, the build's
#                                   uncommitted files included, as a commit object no ref names), with S/src/_grok/
#                                   holding brief.md (WT/data/interim/brief.md), item.md (ITEM's ROADMAP section),
#                                   build.diff and files.txt; write S/grok-brief.md from grok-read-brief.md and
#                                   S/prep.txt with the outside verdict. BASE defaults to the closest of main and the
#                                   minor branches.
#   grok-read.sh run S              run Grok read-only on S/src with S/grok-brief.md; report in S/grok.txt
#
# The lead still reads the verdict and checks each finding against the code. Nothing in WT changes: the build's
# state is captured with a temporary index. A brief or item text matching .leak_words refuses the run.
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
CLONE=$(cd "$HERE/.." && pwd)
TEMPLATE="$HERE/grok-read-brief.md"
KIT=${BLUEPRINTS_KIT:?BLUEPRINTS_KIT is not set}
MODEL=grok-4.7-medium

die() { printf 'grok-read: %s\n' "$*" >&2; exit 2; }

if [ "${1:-}" = run ]; then
    [ $# -eq 2 ] || die "usage: grok-read.sh run S"
    s=$(cd "$2" && pwd)
    [ -f "$s/grok-brief.md" ] && [ -d "$s/src/_grok" ] || die "$s was not prepared by grok-read.sh"
    head -n 1 "$s/prep.txt" | grep -q '^outside: yes' || die "prep.txt says no: $(head -n 1 "$s/prep.txt")"
    cd "$s/src"
    rc=0
    timeout 1500 cursor-agent -p --trust --mode ask --model "$MODEL" --output-format text \
        "$(cat "$s/grok-brief.md")" > "$s/grok.txt" 2>&1 || rc=$?
    printf 'exit %s, report %s/grok.txt\n' "$rc" "$s"
    grep '^VERDICT:' "$s/grok.txt" | tail -n 1 || true
    exit "$rc"
fi

[ $# -ge 3 ] && [ $# -le 4 ] || die "usage: grok-read.sh WT ITEM S [BASE] | grok-read.sh run S"
wt=$(cd "$1" && pwd) item=$2 s=$3 base=${4:-}
case "$wt" in "$CLONE"/.worktrees/?*) ;; *) die "$wt is not under $CLONE/.worktrees/" ;; esac
case "$item" in RM[0-9]*) ;; *) die "ITEM must be an RMn: $item" ;; esac
[ -f "$wt/data/interim/brief.md" ] || die "no build brief at $wt/data/interim/brief.md"
[ ! -e "$s" ] || [ -z "$(ls -A "$s" 2>/dev/null)" ] || die "$s is not empty"
mkdir -p "$s"
s=$(cd "$s" && pwd)

# Who may read it (repo-prep step 2): a run the lead starts is "anything else", so the repository must be public.
vis=$(gh repo view "$(git -C "$CLONE" remote get-url origin)" --json visibility -q .visibility 2>/dev/null || echo unknown)
if [ "$vis" = PUBLIC ]; then
    echo "outside: yes (public repository, started by the lead)" > "$s/prep.txt"
else
    echo "outside: no (visibility $vis, started by the lead)" > "$s/prep.txt"
fi

# The base: the closest of main and the minor branches, unless given.
if [ -z "$base" ]; then
    best=
    for b in $(git -C "$wt" for-each-ref --format='%(refname:short)' refs/heads/main 'refs/heads/[0-9]*.[0-9]*'); do
        mb=$(git -C "$wt" merge-base HEAD "$b" 2>/dev/null) || continue
        n=$(git -C "$wt" rev-list --count "$mb..HEAD")
        if [ -z "$best" ] || [ "$n" -lt "$best" ]; then best=$n base=$mb; fi
    done
    [ -n "$base" ] || die "no base found; give BASE"
else
    # A given branch is read at its merge-base with the build, never at its tip: a commit landed on the branch
    # after the worktree was cut would read as the build deleting it (RM525's first run, 2026-12-11: the
    # lead's own notes commit on main came back as a forbidden edit to docs/seats/).
    base=$(git -C "$wt" merge-base HEAD "$base") || die "no merge-base of HEAD and $base"
fi

# The build as a commit object, through a temporary index; WT's own index and refs are untouched.
idx=$(mktemp)
trap 'rm -f "$idx"' EXIT
GIT_INDEX_FILE="$idx" git -C "$wt" read-tree HEAD
GIT_INDEX_FILE="$idx" git -C "$wt" add -A
tree=$(GIT_INDEX_FILE="$idx" git -C "$wt" write-tree)
rev=$(git -C "$wt" commit-tree "$tree" -p HEAD -m "grok-read $item")

sh "$KIT/bin/outbound-copy.sh" "$wt" "$s/src" "$rev" 2>> "$s/prep.txt" || die "outbound copy failed (prep.txt)"

g="$s/src/_grok"
mkdir -p "$g"
cp "$wt/data/interim/brief.md" "$g/brief.md"
python3 - "$wt" "$item" "$g/item.md" <<'EOF'
import re
import sys
from pathlib import Path

wt, item, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
head = re.compile(rf"^## {re.escape(item)}\b")
for doc in sorted((wt / "docs").glob("ROADMAP*.md")):
    lines = doc.read_text().splitlines()
    for i, line in enumerate(lines):
        if head.match(line):
            end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
            out.write_text(f"<!-- docs/{doc.name} -->\n" + "\n".join(lines[i:end]) + "\n")
            sys.exit(0)
sys.exit(f"grok-read: no '## {item}' section in docs/ROADMAP*.md")
EOF
if [ -f "$CLONE/.leak_words" ] && grep -q -i -E -f "$CLONE/.leak_words" "$g/brief.md" "$g/item.md"; then
    rm -rf "$s/src"
    die "the brief or the item text matches .leak_words; nothing prepared"
fi

(cd "$s/src" && find . -path ./_grok -prune -o -type f -print | sed 's|^\./||') > "$s/paths"
[ -s "$s/paths" ] || die "the copy is empty"
rc=0
xargs -r -d '\n' -a "$s/paths" git -C "$wt" --literal-pathspecs diff -U8 "$base" "$rev" -- > "$g/build.diff" || rc=$?
[ "$rc" -eq 0 ] || die "git diff failed ($rc)"
[ -s "$g/build.diff" ] || die "the build's diff over the copy is empty"
git -C "$wt" diff --name-only "$base" "$rev" > "$g/files.txt"
echo "diff: $(wc -l < "$g/files.txt") files touched; personal data in them is the lead's to judge before run" >> "$s/prep.txt"

python3 - "$TEMPLATE" "$s/grok-brief.md" "ITEM=$item" "BASE=$(git -C "$wt" rev-parse --short "$base")" \
    "FILES=$(wc -l < "$g/files.txt" | tr -d ' ')" <<'EOF'
import re
import sys
from pathlib import Path

template, out, *pairs = sys.argv[1:]
text = Path(template).read_text()
for pair in pairs:
    key, _, value = pair.partition("=")
    text = text.replace(f"@{key}@", value)
left = sorted(set(re.findall(r"@([A-Z]+)@", text)))
if left:
    sys.exit("grok-read: unfilled placeholders: " + ", ".join(left))
Path(out).write_text(text)
EOF
head -n 1 "$s/prep.txt"
printf 'prepared %s; read %s/_grok/files.txt, then: sh %s run %s\n' "$s" "$s/src" "$0" "$s"
