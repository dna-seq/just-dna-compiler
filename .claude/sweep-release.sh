#!/bin/sh
# sweep-release.sh: a cut's release sweep, docs/COMPILER.md's recipe, as one command (a retro item of 2026-12-30:
# each cut rewrote this driver in a worktree's scratch, and 0.16.0's copy named its worktree and versions inline).
#
#   sh .claude/sweep-release.sh VERSION PREVIOUS        in the cut's worktree, after `uv sync`
#
# Every reference example is compiled twice: BEFORE by the published PREVIOUS compiler and format from the package
# index, pinned to this lock's polars so the compiler is the only variable, and AFTER by this checkout. Then
# `just-dna-compiler sweep --release VERSION` compares the two and judges them against RELEASE_RECORDS[VERSION].
# Two modules at a time, niced to 18. Everything lands under data/interim/sweep-VERSION/ (git-ignored): before/,
# after/, logs/ and sweep.out; a folder left by an earlier run is refused, never merged into.
#
# A module red on the BEFORE side is named and left out: it is new since PREVIOUS or uses a column PREVIOUS refuses,
# and the record lists it as unmeasured. One red on the AFTER side is a defect of the cut. The sweep's own verdict is
# the last line but one of sweep.out (`sweep exit N`); this script exits with it.
set -eu
[ $# -eq 2 ] || { echo "usage: sweep-release.sh VERSION PREVIOUS" >&2; exit 2; }
VERSION=$1
PREVIOUS=$2
[ -f uv.lock ] && [ -d reference_examples ] || { echo "sweep-release: run it in a checkout's root" >&2; exit 2; }
POLARS=$(awk '$0 == "name = \"polars\"" { getline; gsub(/version = |"/, ""); print; exit }' uv.lock)
[ -n "$POLARS" ] || { echo "sweep-release: uv.lock names no polars version" >&2; exit 2; }
OUT=$PWD/data/interim/sweep-$VERSION
[ ! -e "$OUT" ] || { echo "sweep-release: $OUT exists: move it aside, a sweep never merges into an old one" >&2; exit 2; }
BEFORE=$OUT/before
AFTER=$OUT/after
mkdir -p "$BEFORE" "$AFTER" "$OUT/logs"
export BEFORE AFTER PREVIOUS POLARS OUT
{
    echo "sweep $PREVIOUS -> $VERSION at $(git rev-parse --short HEAD), polars $POLARS, $(date -u +%FT%TZ)"
    # Resolve the published pair once, so the parallel compiles below only read uvx's cache.
    uvx --from "just-dna-compiler==$PREVIOUS" --with "just-dna-format==$PREVIOUS" --with "polars==$POLARS" \
        just-dna-compiler --help > /dev/null
    ls -d reference_examples/*/ | nice -n 18 xargs -P 2 -I{} sh -c '
        n=$(basename {})
        [ -f {}module_spec.yaml ] || exit 0
        uvx --from "just-dna-compiler==$PREVIOUS" --with "just-dna-format==$PREVIOUS" --with "polars==$POLARS" \
            just-dna-compiler compile {} "$BEFORE/$n" > "$OUT/logs/before-$n.log" 2>&1 || echo "before red $n"
        uv run --no-sync just-dna-compiler compile {} "$AFTER/$n" > "$OUT/logs/after-$n.log" 2>&1 || echo "after red $n"
    '
    code=0
    nice -n 18 uv run --no-sync just-dna-compiler sweep "$BEFORE" "$AFTER" --spec-root reference_examples \
        --release "$VERSION" || code=$?
    echo "sweep exit $code"
    echo "$code" > "$OUT/exit"
} 2>&1 | tee "$OUT/sweep.out"
exit "$(cat "$OUT/exit")"
