#!/bin/sh
# publish.sh: the lead's own PyPI publishes under D3, for just-dna-format, just-dna-compiler and just-dna-enricher
# (desk #787, closed on its default 2026-12-19; the grant is docs/seats/LEAD.md § Grant).
#
#   publish.sh gates WT DIST            run the cache-lane gates (RELEASE_CYCLE § Patches) in the worktree WT at the
#                                       nice level the seat uses, and on a pass append `prerelease-gates COMMIT passed
#                                       DATE` to DIST/GATES, COMMIT being WT's HEAD. A red writes nothing.
#   publish.sh check VERSION DIST COMMIT
#                                       print every gate below, each `ok` or `REFUSED`; exit 0 only when all are ok.
#   publish.sh publish VERSION DIST COMMIT [--dry-run]
#                                       `check`, then upload every package of DIST at VERSION not already on PyPI, in
#                                       the order format, compiler, enricher, and read PyPI back. --dry-run uploads
#                                       nothing and needs no token.
#
# The gates `check` reads, all of them, none skipped:
#   1. VERSION is D3's to publish: a patch (z >= 1) or an odd minor (0.x.0, x odd). An even minor and a major are the
#      person's (RELEASE_CYCLE § Tic/tac), save 0.14.0, given to the seats by D32 ("for 0.14 only").
#   2. DIST/SHA256SUMS exists and every file it lists is whole.
#   3. DIST holds, besides SHA256SUMS and GATES, only just_dna_{format,compiler,enricher}-VERSION wheels and sdists,
#      each package's pair complete, each listed in SHA256SUMS, and each wheel's METADATA and each sdist's PKG-INFO says Version: VERSION.
#   4. CI's workflow ci.yml has a successful run at COMMIT (the full sha the dists were built from).
#   5. DIST/GATES records the cache-lane gates passed at that same COMMIT (written by `gates`).
#
# The token: read from ~/.pypirc's one UV_PUBLISH_TOKEN= line, in code that prints nothing, into the environment of
# the uv publish calls only, and unset after them. Never echo it, never run this script under `sh -x`.
# A published version can never be replaced on PyPI, only yanked; a re-run skips the files PyPI already holds.
# Exit 0 done; 1 a gate refused or an upload or read-back failed; 2 a usage error.
set -eu

PACKAGES="format compiler enricher"

die() { printf 'publish: %s\n' "$*" >&2; exit 2; }

d3_version() { # 0 when VERSION is a patch or an odd minor
    printf '%s\n' "$1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || return 1
    minor=$(printf '%s' "$1" | cut -d. -f2); patch=$(printf '%s' "$1" | cut -d. -f3)
    [ "$patch" -ge 1 ] && return 0
    [ $((minor % 2)) -eq 1 ]
}

present() { # the packages DIST holds at VERSION
    for p in $PACKAGES; do
        if [ -e "$1/just_dna_$p-$2-py3-none-any.whl" ] || [ -e "$1/just_dna_$p-$2.tar.gz" ]; then printf '%s ' "$p"; fi
    done
}

check() {
    version=$1; dist=$2; commit=$3; bad=0
    say() { printf '%-8s %s\n' "$1" "$2"; [ "$1" = ok ] || bad=1; }

    if d3_version "$version"; then say ok "1 $version is a patch or an odd minor: the lead's to publish (D3)"
    elif [ "$version" = 0.14.0 ]; then say ok "1 0.14.0 is the one even minor given to the seats (D32: once its cut and the pm's audit pass)"
    else say REFUSED "1 $version is an even minor, a major or not X.Y.Z: the person publishes it"; fi

    if [ -f "$dist/SHA256SUMS" ] && (cd "$dist" && sha256sum --quiet -c SHA256SUMS >/dev/null 2>&1); then
        say ok "2 every file SHA256SUMS lists is whole"
    else say REFUSED "2 $dist/SHA256SUMS is missing or a file it lists does not match"; fi

    pkgs=$(present "$dist" "$version"); why=""
    [ -n "$pkgs" ] || why="no package at $version"
    for f in "$dist"/*; do
        n=$(basename "$f")
        case "$n" in SHA256SUMS|GATES) continue;; esac
        ok_name=0
        for p in $pkgs; do
            case "$n" in "just_dna_$p-$version-py3-none-any.whl"|"just_dna_$p-$version.tar.gz") ok_name=1;; esac
        done
        [ $ok_name = 1 ] || why="$why; a stray file $n"
        [ -f "$dist/SHA256SUMS" ] && grep -q " \*\?$n\$" "$dist/SHA256SUMS" || why="$why; $n not in SHA256SUMS"
    done
    for p in $pkgs; do
        whl="$dist/just_dna_$p-$version-py3-none-any.whl"
        sdist="$dist/just_dna_$p-$version.tar.gz"
        if [ -e "$sdist" ]; then
            v=$(tar -xzOf "$sdist" "just_dna_$p-$version/PKG-INFO" 2>/dev/null | sed -n 's/^Version: //p' | head -1)
            [ "$v" = "$version" ] || why="$why; the $p sdist's PKG-INFO says '${v}'"
        else why="$why; no sdist for $p"; fi
        if [ -e "$whl" ]; then
            v=$(unzip -p "$whl" '*.dist-info/METADATA' 2>/dev/null | sed -n 's/^Version: //p' | head -1)
            [ "$v" = "$version" ] || why="$why; the $p wheel's METADATA says '${v}'"
        else why="$why; no wheel for $p"; fi
    done
    if [ -z "$why" ]; then say ok "3 the dists are ${pkgs% } at $version, each pair whole, nothing else"
    else say REFUSED "3 the dists:${why#;}"; fi

    printf '%s\n' "$commit" | grep -Eq '^[0-9a-f]{40}$' || die "COMMIT must be a full 40-character sha, not '$commit'"
    ci=$(gh run list --workflow ci.yml --commit "$commit" --json conclusion --jq '[.[] | select(.conclusion=="success")] | length' 2>/dev/null || echo error)
    if [ "$ci" != error ] && [ "$ci" -ge 1 ]; then say ok "4 ci.yml succeeded at $commit"
    else say REFUSED "4 no successful ci.yml run at $commit (gh answered: $ci)"; fi

    if [ -f "$dist/GATES" ] && grep -q "^prerelease-gates $commit passed " "$dist/GATES"; then
        say ok "5 the cache-lane gates passed at $commit"
    else say REFUSED "5 $dist/GATES records no cache-lane gates passed at $commit: run publish.sh gates WT $dist"; fi

    return $bad
}

cmd=${1:-}; [ $# -gt 0 ] && shift
case "$cmd" in
gates)
    [ $# -eq 2 ] || die "usage: publish.sh gates WT DIST"
    wt=$1; dist=$2
    [ -d "$dist" ] || die "no folder $dist"
    git -C "$wt" diff --quiet HEAD || die "$wt has uncommitted changes: the gates must run at a commit"
    commit=$(git -C "$wt" rev-parse HEAD)
    (cd "$wt" && JUST_DNA_NETWORK_TESTS=1 nice -n 18 uv run pytest -q enricher/tests/test_prerelease_gates.py) \
        || { echo "publish: the cache-lane gates are red at $commit: nothing recorded" >&2; exit 1; }
    printf 'prerelease-gates %s passed %s\n' "$commit" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$dist/GATES"
    echo "recorded in $dist/GATES: the cache-lane gates passed at $commit"
    ;;
check)
    [ $# -eq 3 ] || die "usage: publish.sh check VERSION DIST COMMIT"
    check "$1" "$2" "$3"
    ;;
publish)
    [ $# -eq 3 ] || [ $# -eq 4 ] || die "usage: publish.sh publish VERSION DIST COMMIT [--dry-run]"
    version=$1; dist=$2; commit=$3; dry=${4:-}
    [ -z "$dry" ] || [ "$dry" = --dry-run ] || die "unknown flag $dry"
    check "$version" "$dist" "$commit" || { echo "publish: a gate refused: nothing uploaded" >&2; exit 1; }
    pkgs=$(present "$dist" "$version")
    up() { uv publish --trusted-publishing never --check-url https://pypi.org/simple/ "$@"; }
    if [ "$dry" = --dry-run ]; then
        for p in $pkgs; do (cd "$dist" && up --dry-run --token rehearsal just_dna_"$p"-"$version"*); done
        echo "dry run done, nothing uploaded"; exit 0
    fi
    [ -r "$HOME/.pypirc" ] || { echo "publish: no ~/.pypirc" >&2; exit 1; }
    UV_PUBLISH_TOKEN=$(sed -n 's/^UV_PUBLISH_TOKEN=//p' "$HOME/.pypirc"); export UV_PUBLISH_TOKEN
    [ -n "$UV_PUBLISH_TOKEN" ] || { unset UV_PUBLISH_TOKEN; echo "publish: no UV_PUBLISH_TOKEN line in ~/.pypirc" >&2; exit 1; }
    for p in $pkgs; do
        (cd "$dist" && up just_dna_"$p"-"$version"*) || { unset UV_PUBLISH_TOKEN; echo "publish: the upload of $p failed" >&2; exit 1; }
    done
    unset UV_PUBLISH_TOKEN
    for p in $pkgs; do
        i=0
        until curl -fs -o /dev/null "https://pypi.org/pypi/just-dna-$p/$version/json"; do
            i=$((i + 1)); [ $i -lt 24 ] || { echo "publish: just-dna-$p $version does not show on PyPI after 2 minutes" >&2; exit 1; }
            sleep 5
        done
        echo "just-dna-$p $version is on PyPI"
    done
    echo "published $version: tag v$version on $commit next (RELEASE_CYCLE step 10)"
    ;;
*) die "usage: publish.sh gates WT DIST | check VERSION DIST COMMIT | publish VERSION DIST COMMIT [--dry-run]";;
esac
