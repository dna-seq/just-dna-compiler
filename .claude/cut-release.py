#!/usr/bin/env python3
"""cut-release: the mechanical half of a release cut, as skeletons for the lead to fill (desk #627).

    python3 .claude/cut-release.py prep VERSION [--packages NAME,...]
    python3 .claude/cut-release.py uncut VERSION                     # a minor opens: test_first_seen's _UNCUT
    python3 .claude/cut-release.py archive-note MINOR            # e.g. 0.10: INTEGRATION_0_10 to docs/history/
    python3 .claude/cut-release.py close VERSION --shipped RMa,RMb,... [--date YYYY-MM-DD]
    python3 .claude/cut-release.py notes VERSION [--out PATH]
    python3 .claude/cut-release.py check [--notes PATH]
    python3 .claude/cut-release.py coverage VERSION                  # every CHANGELOG entry in the upgrade note

A cut rebuilt the same chain of documents by hand each time (2026-11-28: 18 hand edits, two broken links found
afterwards). This writes what follows from the previous state alone and marks every sentence a person must write
with `<!-- cut-release: fill -->`; `check` exits 1 while any marker remains, and so does the suite
(`schema/tests/test_cut_release.py`), so an unfilled skeleton cannot be merged green.

The stages match the cut's commits (docs/RELEASE_CYCLE.md § Minors, steps 8-10):

- `prep`: versions and intra-workspace floors by "one number per cut" (§ Patches), then `uv lock`, and the CHANGELOG
  cut heading. Which packages move is read from what changed under each package's `src/` and `pyproject.toml` since
  the last `v*` tag, a dependent moving with its dependency; `--packages` overrides it. It never writes
  `RELEASE_RECORDS` or `DERIVATION_RECORDS`: those are measured (`sweep --release`), and a stub there would be a
  fabricated value in code. It names them instead, with the record's declared-axis rule and the publish order
  (merge, then dists and gates at the merge commit). It does write the two hand-kept lists of releases, since
  both follow from the version alone: the enricher's `_RELEASES` in `derivation_records.py` and the list in
  `schema/tests/test_first_seen.py` (three cuts moved them by hand, and 0.16.0's notes carried them as a step).
- `uncut` (a minor opens, `0.N.0`): `test_first_seen.py`'s `_UNCUT` names the new open minor, and the one it
  named stays in the list by its own entry.
- `archive-note`: the superseded upgrade note moves to `docs/history/` with `git mv`, its own relative links kept
  pointing where they pointed, every link into it re-pointed, the site's Upgrading group and its `not_in_nav`
  exception updated. Prose that names it as the live note is listed, never rewritten.
- `close` (a minor, `0.N.0`): `docs/ROADMAP_0_N.md` becomes `docs/ROADMAP_0_{N+1}.md` with `git mv` (every block but
  0.N's scope, plus the scope's unshipped items under 0.{N+1}'s scope), and `docs/history/ROADMAP_0_N.md` is written
  as the record (the preamble and 0.N's scope prose). Each `--shipped` item's section moves, from that file or from
  `docs/ROADMAP.md`, to a new `# The 0.N minor` block at the top of `docs/ROADMAP_HISTORY.md`, with a SHIPPED line and
  a `**Residuals**` line to fill where it has none; its RM_TOC row turns ✅ with a SHIPPED status. Every link whose
  heading moved is re-pointed to wherever that heading now is. A bare link to the old file points at the record from
  a dated record (CHANGELOG, the history files, `docs/history/`, probes, audits, proposals) and at the open file, its
  text renamed, from anywhere else; each is listed.
- `notes`: the GitHub release notes skeleton (under `data/`, git-ignored) and the tag and release commands, with each
  package's version read from its `pyproject.toml`.
- `check`: every marker left, in tracked files and in the notes file.
- `coverage`: every CHANGELOG entry headed `for X.Y` must be named in `docs/INTEGRATION_X_Y.md` by its item id
  (its subject when it has none), or exempted there with `<!-- no-integration: KEY: reason -->`. Exit 1 lists the
  rest. RM563's line was missing from the 0.13 note until two later builds flagged it (the retro of 2026-12-19).

Run it in a worktree of its own (`.worktrees/`): the shared checkout nearly always holds another seat's edits, and
every stage that writes refuses a tree with uncommitted changes to tracked files, so a re-run never overwrites a filled
section; a stage already applied says so and writes nothing. It commits nothing and pushes nothing. Exit 0: done (or
nothing to do); 1: `check` found markers; 2: refused, the reason on stderr.

Links are matched and anchors computed by `schema/tests/test_doc_links.py`'s own helpers, loaded from that file, so
what this writes is judged by the rules that guard it. A consumer's quoted prose is never edited (that test's
`_verbatim_lines`).
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
HISTORY = DOCS / "history"
MARK = "<!-- cut-release: fill -->"

_spec = importlib.util.spec_from_file_location("_doc_links", ROOT / "schema" / "tests" / "test_doc_links.py")
assert _spec is not None and _spec.loader is not None
_doc_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_doc_links)

_VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_RM_HEADING = re.compile(r"^## (RM\d+)\b")
_FLOOR = re.compile(r'("just-dna-(format|compiler)(\[[^\]]*\])?>=)([0-9][^",\s]*)(")')
_PROJECT_VERSION = re.compile(r'^(version\s*=\s*")([^"]+)(")', re.MULTILINE)
_DERIVATION_RECORDS = ROOT / "enricher" / "src" / "just_dna_enricher" / "derivation_records.py"
_FIRST_SEEN = ROOT / "schema" / "tests" / "test_first_seen.py"
_ENRICHER_RELEASES = re.compile(
    r"(^_RELEASES = tuple\(\n    Version\(0, minor, patch\)\n    for minor, last_patch in \(\n)(.*?)(^    \)\n)",
    re.MULTILINE | re.DOTALL,
)
_ENRICHER_ROW = re.compile(r"^        \((\d+), (\d+)\),$")
_UNCUT = re.compile(r'^(_UNCUT = ")([^"]+)(")$', re.MULTILINE)
_FIRST_SEEN_END = "        _UNCUT,\n    }\n)\n"
_ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")

# A dated record states where a thing was on the day it was written: a bare link from one to a closed minor's file
# points at that file's record, its text unchanged.
_RECORD_FILES = {"docs/CHANGELOG.md", "docs/ROADMAP_HISTORY.md", "docs/CONSUMER_SUGGESTIONS_HISTORY.md"}
_RECORD_DIRS = ("docs/history/", "docs/probes/", "docs/audit/", "docs/proposals/")


class Refused(Exception):
    """A stage that cannot run; its message is the reason."""


# ---------------------------------------------------------------------------------------------------- git and files


def git(*args: str, check: bool = True) -> str:
    done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if check and done.returncode != 0:
        raise Refused(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def refuse_dirty() -> None:
    dirty = git("status", "--porcelain", "--untracked-files=no").strip()
    if dirty:
        raise Refused(
            "the tree has uncommitted changes to tracked files; commit or set them aside first:\n" + dirty
        )


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def md_files() -> list[Path]:
    return _doc_links._files()


def is_record(path: Path) -> bool:
    r = rel(path)
    return r in _RECORD_FILES or r.startswith(_RECORD_DIRS)


def blank_fences(text: str) -> str:
    """Fenced blocks blanked to spaces, keeping every offset (the test's own blanking keeps only line numbers)."""
    return _doc_links._FENCE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def anchors_of(text: str) -> set[str]:
    return _doc_links._anchors(text)


def slug(title: str) -> str:
    return next(iter(anchors_of(f"# {title}\n")))


def pkg_dirs() -> dict[str, Path]:
    """Distribution name -> package directory, read from the workspace's members."""
    members = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["uv"]["workspace"]["members"]
    out: dict[str, Path] = {}
    for member in members:
        project = tomllib.loads((ROOT / member / "pyproject.toml").read_text())["project"]
        out[project["name"]] = ROOT / member
    return out


def pkg_versions() -> dict[str, str]:
    return {
        name: tomllib.loads((d / "pyproject.toml").read_text())["project"]["version"]
        for name, d in pkg_dirs().items()
    }


def parse_version(text: str) -> tuple[int, int, int]:
    m = _VERSION.match(text)
    if not m:
        raise Refused(f"{text!r} is not a release number X.Y.Z")
    return int(m[1]), int(m[2]), int(m[3])


# ---------------------------------------------------------------------------------------------------- link re-pointing


@dataclass
class Repoint:
    """What a re-pointing pass changed and what it left for a person."""

    changed: list[str] = field(default_factory=list)
    bare: list[str] = field(default_factory=list)
    dead: list[str] = field(default_factory=list)


def repoint_links(
    moves: dict[Path, Path],
    touched: set[Path],
    homes: list[Path],
    bare_live: Path | None = None,
    bare_record: Path | None = None,
) -> Repoint:
    """Re-point every link whose file moved or whose heading left its file.

    `moves` maps an old absolute path to its new one, already moved on disk. `touched` are files (at their new path)
    a heading may have left. A link with an anchor goes to the first of: its file's new place if the heading is there,
    then each of `homes` that holds the heading. A bare link to a moved file goes to its new place; with `bare_live`,
    a bare link from a file that is not a dated record goes there instead, its text renamed when it was the old name,
    and with `bare_record` one from a dated record goes there. Paths inside a moved file are read from where that file
    was.
    """
    report = Repoint()
    back = {new: old for old, new in moves.items()}
    anchor_cache: dict[Path, set[str]] = {}

    def has_anchor(path: Path, fragment: str) -> bool:
        if path not in anchor_cache:
            anchor_cache[path] = anchors_of(path.read_text()) if path.exists() else set()
        return fragment in anchor_cache[path]

    for path in md_files():
        text = path.read_text()
        blanked = blank_fences(text)
        old_self = back.get(path, path)
        exempt = (
            _doc_links._verbatim_lines(blanked)
            if path.name.startswith(_doc_links._CONSUMER_PREFIX)
            else set()
        )
        pieces: list[str] = []
        last = 0
        for match in _doc_links._LINK.finditer(blanked):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            line = text.count("\n", 0, match.start()) + 1
            if line in exempt:
                continue
            filename, _, fragment = target.partition("#")
            old_target = (old_self.parent / filename).resolve() if filename else old_self
            new_target = moves.get(old_target, old_target)
            moved_file = old_target in moves or path in back
            lost_heading = bool(fragment) and new_target in touched and not has_anchor(new_target, fragment)
            if not moved_file and not lost_heading:
                continue
            where = f"{rel(path)}:{line}"
            label_start = match.start() + 1
            label_end = text.index("](", label_start)
            label = text[label_start:label_end]
            bare = not fragment and old_target in moves
            if fragment and not has_anchor(new_target, fragment):
                home = next((h for h in homes if has_anchor(h, fragment)), None)
                if home is None:
                    report.dead.append(f"{where} -> {target}: no file holds #{fragment}")
                else:
                    new_target = home
            elif bare and is_record(path) and bare_record is not None:
                new_target = bare_record
            elif bare and bare_live is not None:
                new_target = bare_live
                if label.strip("`") == old_target.name:
                    label = label.replace(old_target.name, bare_live.name)
            new_rel = (
                "" if new_target == path else os.path.relpath(new_target, path.parent).replace(os.sep, "/")
            )
            new_link = new_rel + (f"#{fragment}" if fragment else "")
            if new_link == target and label == text[label_start:label_end]:
                continue
            start, end = match.span(1)
            pieces += [text[last:label_start], label, text[label_end:start], new_link]
            last = end
            report.changed.append(f"{where}: {target} -> {new_link}")
            if bare:
                report.bare.append(f"{where}: {target} -> {new_link}")
        if pieces:
            pieces.append(text[last:])
            path.write_text("".join(pieces))
            anchor_cache.pop(path, None)
    return report


def git_mv(old: Path, new: Path) -> None:
    new.parent.mkdir(parents=True, exist_ok=True)
    git("mv", rel(old), rel(new))


def mentions(name: str, *, skip_records: bool = True) -> list[str]:
    """Lines outside the dated records that name `name` in prose: listed for a person, never rewritten."""
    out = []
    for path in [*md_files(), ROOT / "mkdocs.yml"]:
        if skip_records and is_record(path):
            continue
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if name in line:
                out.append(f"{rel(path)}:{n}: {line.strip()[:160]}")
    return out


def say(title: str, lines: list[str]) -> None:
    if lines:
        print(f"{title} ({len(lines)}):")
        for line in lines:
            print(f"  {line}")


# ---------------------------------------------------------------------------------------------------- prep


def last_tag() -> str:
    return git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*").strip()


def packages_to_move(explicit: str | None) -> list[str]:
    dirs = pkg_dirs()
    names = list(dirs)
    if explicit:
        wanted = {n.strip() for n in explicit.split(",") if n.strip()}
        unknown = wanted - set(names)
        if unknown:
            raise Refused(
                f"no such package: {', '.join(sorted(unknown))}; the workspace has {', '.join(names)}"
            )
        chosen = wanted
    else:
        tag = last_tag()
        chosen = set()
        for name, d in dirs.items():
            paths = [rel(d / "src"), rel(d / "pyproject.toml")]
            if subprocess.run(
                ["git", "-C", str(ROOT), "diff", "--quiet", tag, "HEAD", "--", *paths]
            ).returncode:
                chosen.add(name)
        print(f"changed since {tag}: {', '.join(n for n in names if n in chosen) or 'nothing'}")
    # A dependent moves with its dependency: its floor is an edit, and a published version takes no second metadata.
    order = ["just-dna-format", "just-dna-compiler", "just-dna-enricher"]
    for i, name in enumerate(order):
        if name in chosen:
            chosen.update(order[i + 1 :])
    return [n for n in names if n in chosen]


def changelog_heading(version: str, moving: list[str], today: str) -> str | None:
    path = DOCS / "CHANGELOG.md"
    text = path.read_text()
    if any(line.startswith("## ") and f"`v{version}`" in line for line in text.splitlines()):
        return None
    major, minor, patch = parse_version(version)
    short = ", ".join(n.removeprefix("just-dna-") for n in moving)
    kind = f"a minor, the `{major}.{minor}` branch" if patch == 0 else "a patch, on `main`"
    versions = pkg_versions()
    floors = []
    for name, d in pkg_dirs().items():
        for m in _FLOOR.finditer((d / "pyproject.toml").read_text()):
            floors.append(f"{name.removeprefix('just-dna-')} `{m[1].strip(chr(34))}{m[4]}`")
    entry = (
        f"## {today} — `v{version}`: {short} {version} ({kind})\n\n"
        f"**Cut on {today}.** {MARK}\n\n"
        f"- **Versions and floors (one number per cut):** "
        + ", ".join(f"{n.removeprefix('just-dna-')} {versions[n]}" for n in versions)
        + "; floors "
        + ", ".join(floors)
        + f". Third-party floors and PyPI's latest at the cut: {MARK}\n"
        f"- **Old-reader breaks:** {MARK}\n"
        f'- **The release record** (`RELEASE_RECORDS["{version}"]`): {MARK}\n'
        f'- **The derivation record** (`DERIVATION_RECORDS["{version}"]`): {MARK}\n'
        + (f"- **Reviews:** {MARK}\n" if patch == 0 else "")
        + f"- **Known issues:** {MARK}\n"
        f"- **Residuals:** {MARK}\n"
        f"- **Gates at the cut:** {MARK}\n\n"
    )
    head, sep, rest = text.partition("\n## ")
    path.write_text(head + "\n" + entry + "## " + rest if sep else text + "\n" + entry)
    return entry


def enricher_releases(text: str, version: str) -> str:
    """`derivation_records.py` with VERSION in `_RELEASES`: a patch raises its minor's last patch by one, a minor
    adds its row. Unchanged when it is there already; refused when the list would skip a release."""
    major, minor, patch = parse_version(version)
    block = _ENRICHER_RELEASES.search(text)
    if major != 0 or not block:
        raise Refused(
            f"derivation_records.py: `_RELEASES` is not the `Version(0, minor, patch)` table {version} fits"
        )
    rows: list[tuple[int, int]] = []
    for line in block[2].splitlines():
        row = _ENRICHER_ROW.match(line)
        if not row:
            raise Refused(
                f"derivation_records.py: `_RELEASES` holds a line that is no `(minor, last_patch),` row: {line!r}"
            )
        rows.append((int(row[1]), int(row[2])))
    last = dict(rows)
    if last.get(minor, -1) >= patch:
        return text
    if patch == 0:
        if not rows or minor != rows[-1][0] + 1:
            raise Refused(
                f"derivation_records.py: `_RELEASES` ends at 0.{rows[-1][0] if rows else '?'}, so 0.{minor}.0 would skip a minor"
            )
        rows.append((minor, 0))
    elif last.get(minor) != patch - 1:
        raise Refused(
            f"derivation_records.py: `_RELEASES` does not hold 0.{minor}.{patch - 1}, the release before {version}"
        )
    else:
        rows = [(m, patch if m == minor else p) for m, p in rows]
    body = "".join(f"        ({m}, {p}),\n" for m, p in rows)
    return text[: block.start(2)] + body + text[block.end(2) :]


def first_seen_list(text: str, version: str, moving: list[str], today: str) -> str:
    """`test_first_seen.py` with VERSION in `_RELEASES` by an entry of its own, commented as its neighbours are.
    Unchanged when it is there already; a minor is refused unless it is the one `_UNCUT` names."""
    major, minor, patch = parse_version(version)
    uncut = _UNCUT.search(text)
    if not uncut or text.count(_FIRST_SEEN_END) != 1:
        raise Refused(
            'test_first_seen.py: no `_UNCUT = "X.Y.Z"` line, or `_RELEASES` does not end with `_UNCUT,`'
        )
    if f'        "{version}",\n' in text:
        return text
    if patch == 0:
        if uncut[2] != version:
            raise Refused(
                f"test_first_seen.py: `_UNCUT` is {uncut[2]}, so {version} is not the open minor "
                f"(`cut-release.py uncut {version}` when its branch opens)"
            )
        comment = f"# Cut {today} (a {'tac' if minor % 2 else 'tic'} minor)."
    else:
        short = [n.removeprefix("just-dna-") for n in moving]
        which = (
            "all three packages"
            if len(short) == 3
            else f"the {short[0]} alone"
            if len(short) == 1
            else "the " + " and the ".join(short)
        )
        nth = _ORDINALS[patch - 1] if patch <= len(_ORDINALS) else f"{patch}th"
        comment = f"# The {nth} patch after {major}.{minor}.0, cut on `main` {today}; it moved {which}."
    entry = f'        {comment}\n        "{version}",\n'
    return text.replace(_FIRST_SEEN_END, entry + _FIRST_SEEN_END)


def first_seen_uncut(text: str, version: str) -> str:
    """`test_first_seen.py` with `_UNCUT` naming VERSION, the minor that opens; the one it named keeps a place in
    the list by an entry of its own, added when no cut wrote one."""
    _, _, patch = parse_version(version)
    uncut = _UNCUT.search(text)
    if patch or not uncut or text.count(_FIRST_SEEN_END) != 1:
        raise Refused(
            f"test_first_seen.py: {version} is no minor, or the file has no `_UNCUT` line and list end"
        )
    if uncut[2] == version:
        return text
    if parse_version(uncut[2]) > parse_version(version):
        raise Refused(f"test_first_seen.py: `_UNCUT` is {uncut[2]}, newer than {version}")
    if f'        "{uncut[2]}",\n' not in text:
        text = text.replace(_FIRST_SEEN_END, f'        "{uncut[2]}",\n' + _FIRST_SEEN_END)
    return _UNCUT.sub(rf"\g<1>{version}\g<3>", text, count=1)


def write_if_moved(path: Path, new: str) -> str:
    if new == path.read_text():
        return "already there"
    path.write_text(new)
    return "written"


def cmd_uncut(args: argparse.Namespace) -> None:
    parse_version(args.version)
    refuse_dirty()
    print(
        f"test_first_seen.py `_UNCUT` = {args.version}: "
        + write_if_moved(_FIRST_SEEN, first_seen_uncut(_FIRST_SEEN.read_text(), args.version))
    )


def cmd_prep(args: argparse.Namespace) -> None:
    parse_version(args.version)
    refuse_dirty()
    moving = packages_to_move(args.packages)
    # Both lists are computed before anything is written: a refusal leaves no version half moved.
    lists = [(_FIRST_SEEN, first_seen_list(_FIRST_SEEN.read_text(), args.version, moving, args.date))]
    if "just-dna-enricher" in moving:
        lists.append((_DERIVATION_RECORDS, enricher_releases(_DERIVATION_RECORDS.read_text(), args.version)))
    dirs = pkg_dirs()
    for name in moving:
        pyproject = dirs[name] / "pyproject.toml"
        text = pyproject.read_text()
        pyproject.write_text(_PROJECT_VERSION.sub(rf"\g<1>{args.version}\g<3>", text, count=1))
    versions = pkg_versions()
    for d in dirs.values():
        pyproject = d / "pyproject.toml"
        text = pyproject.read_text()
        new = _FLOOR.sub(lambda m: f"{m[1]}{versions['just-dna-' + m[2]]}{m[5]}", text)
        if new != text:
            pyproject.write_text(new)
    subprocess.run(["uv", "lock"], cwd=ROOT, check=True)
    for path, new in lists:
        print(f"release list in {rel(path)}: {write_if_moved(path, new)}")
    print("versions: " + ", ".join(f"{n} {v}" for n, v in versions.items()))
    entry = changelog_heading(args.version, moving, args.date)
    print("CHANGELOG cut heading: " + ("written, to fill" if entry else f"already there for v{args.version}"))
    measured = []
    if "just-dna-compiler" in moving:
        measured.append(
            "RELEASE_RECORDS in schema/src/just_dna_format/release_records.py "
            f"(`just-dna-compiler sweep --release {args.version}` against the previous release's wheels)"
        )
    if "just-dna-enricher" in moving:
        measured.append("DERIVATION_RECORDS in enricher/src/just_dna_enricher/derivation_records.py")
    if measured:
        print("measured, never written here: " + "; ".join(measured))
    # Two rules 0.12.1's cut learnt only at its acceptance and its publish (the retro of 2026-12-20, desk #911).
    if "just-dna-compiler" in moving:
        print(
            "a record declares a change only on an axis its measurement reports moved "
            "(test_a_declared_change_names_an_axis_the_record_says_moved); a correction off the corpus, on a still "
            "axis, goes in the CHANGELOG, never `declared` (0.8.5's precedent)"
        )
    print(
        "publish order: merge the cut into main first, then build the dists and run `publish.sh gates` in the main "
        "checkout at the merge commit; CI runs on main only, and `publish.sh check` wants CI, gates and dists at one "
        "commit, so dists built on the cut branch are never the ones published"
    )


# ---------------------------------------------------------------------------------------------------- archive-note


def cmd_archive_note(args: argparse.Namespace) -> None:
    major, minor = (int(x) for x in args.minor.split("."))
    name = f"INTEGRATION_{major}_{minor}.md"
    old, new = DOCS / name, HISTORY / name
    if new.exists() and not old.exists():
        print(f"{name} is already in docs/history/: nothing to do")
        return
    if not old.exists():
        raise Refused(f"no docs/{name}")
    refuse_dirty()
    live = DOCS / f"INTEGRATION_{major}_{minor + 1}.md"
    git_mv(old, new)
    report = repoint_links({old.resolve(): new.resolve()}, set(), [])
    mkdocs = ROOT / "mkdocs.yml"
    text = mkdocs.read_text()
    text = re.sub(
        rf'^(\s*- "[^"]*?)(?: \((?:draft|archived)\))?(": ){re.escape(name)}$',
        rf"\g<1> (archived)\g<2>history/{name}",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    exceptions = list(re.finditer(r"^(\s*)!history/INTEGRATION_[0-9_]+\.md$", text, flags=re.MULTILINE))
    if exceptions and f"!history/{name}" not in text:
        last = exceptions[-1]
        text = text[: last.end()] + f"\n{last.group(1)}!history/{name}" + text[last.end() :]
    mkdocs.write_text(text)
    print(f"moved docs/{name} -> docs/history/{name}; {len(report.changed)} links re-pointed")
    if not live.exists():
        print(f"no docs/{live.name} yet: the site's Upgrading group has no live note until it is written")
    say("dead links left (fix by hand)", report.dead)
    say(f"prose naming {name} as the live note: check each", mentions(name))


# ---------------------------------------------------------------------------------------------------- close


def split_blocks(text: str, level: str) -> list[tuple[str, str]]:
    """(heading line or '' for the preamble, the block's whole text) at one heading level, fences respected."""
    blanked = blank_fences(text)
    depth = len(level)
    starts = [m.start() for m in re.finditer(rf"^#{{1,{depth}}} ", blanked, flags=re.MULTILINE)]
    bounds = [0, *starts, len(text)] if not starts or starts[0] != 0 else [*starts, len(text)]
    out = []
    for a, b in zip(bounds, bounds[1:], strict=False):
        chunk = text[a:b]
        first = chunk.split("\n", 1)[0]
        out.append((first if re.match(rf"^#{{1,{depth}}} ", first) else "", chunk))
    return out


def rm_sections(text: str) -> tuple[str, dict[str, str], list[str]]:
    """A `# ` block's text split into its lead (before the first `## `) and each `## RMn` section, in order."""
    lead = []
    sections: dict[str, str] = {}
    order: list[str] = []
    for heading, chunk in split_blocks(text, "##"):
        m = _RM_HEADING.match(heading)
        if m:
            sections[m[1]] = chunk
            order.append(m[1])
        else:
            lead.append(chunk)
    return "".join(lead), sections, order


def residuals_grammar(content: str) -> bool:
    """`schema/tests/test_closure_residuals.py`'s M1 shape: `none`, or `RMn` / `won't fix — <reason>` items joined
    by ` · `. Whether an `RMn` home carries its source is that test's to judge, not this one's."""
    if content.strip() == "none":
        return True
    for item in content.strip().split(" · "):
        wont = re.match(r"^won['’]t fix — (.+)$", item)
        if not re.fullmatch(r"RM\d+", item) and not (wont and len(wont[1].split()) >= 5):
            return False
    return bool(content.strip())


def mark_shipped(section: str, version: str, today: str) -> str:
    """A SHIPPED line and a `**Residuals**` line to fill under the heading. A build's own `**Residuals**` paragraph
    that is prose rather than the closure grammar is kept, renamed as the build's note, as the 0.11 cut did."""
    lines = section.split("\n")
    head = lines[0]
    body = "\n".join(lines[1:])
    add = []
    if not re.search(r"^\*\*SHIPPED", body, flags=re.MULTILINE):
        add.append(f"**SHIPPED, cut {today} as `v{version}`.** {MARK}")
    residuals = re.search(r"^\*\*Residuals\*\* (.*)$", body, flags=re.MULTILINE)
    pending = residuals is not None and MARK in residuals[1]
    if not pending and (residuals is None or not residuals_grammar(residuals[1])):
        if residuals is not None:
            body = (
                body[: residuals.start()]
                + "**What the build recorded as left.** "
                + body[residuals.start(1) :]
            )
        add.append(f"**Residuals** {MARK}")
    if not add:
        return section
    return head + "\n\n" + "\n\n".join(add) + "\n" + body


def toc_rows(shipped: list[str], version: str, today: str) -> list[str]:
    """Each shipped item's index row turns ✅ with a SHIPPED status and moves to the top of its page's
    `## ✅ Shipped` section, this release's rows highest number first. Returns the items no page holds."""
    missing = []
    for page in sorted(DOCS.glob("RM_TOC*.md")):
        text = page.read_text()
        rows: list[tuple[int, str]] = []
        for rm in shipped:
            pattern = re.compile(rf"^- \S+ \*\*\[{rm}\]\(([^)]*)\)\*\* — \*\*[^*]+\*\*(.*)\n", re.MULTILINE)
            m = pattern.search(text)
            if not m:
                continue
            rows.append(
                (int(rm[2:]), f"- ✅ **[{rm}]({m[1]})** — **SHIPPED, cut {today} as `v{version}`**{m[2]}\n")
            )
            text = text[: m.start()] + text[m.end() :]
        if not rows:
            continue
        block = "".join(row for _, row in sorted(rows, reverse=True))
        heading = re.search(r"^## ✅ Shipped\n\n?", text, flags=re.MULTILINE)
        if heading is None:
            text = text.rstrip("\n") + "\n\n## ✅ Shipped\n\n" + block
        else:
            text = text[: heading.end()] + block + text[heading.end() :]
        page.write_text(text)
    found = {rm for page in DOCS.glob("RM_TOC*.md") for rm in shipped if f"**[{rm}](" in page.read_text()}
    missing = [rm for rm in shipped if rm not in found]
    return missing


def cmd_close(args: argparse.Namespace) -> None:
    major, minor, patch = parse_version(args.version)
    if major != 0 or patch != 0:
        raise Refused(
            "close is for a 0.N.0 minor cut; a patch closes no roadmap file, and a major's is not modelled"
        )
    old = DOCS / f"ROADMAP_0_{minor}.md"
    record = HISTORY / f"ROADMAP_0_{minor}.md"
    nxt = DOCS / f"ROADMAP_0_{minor + 1}.md"
    if record.exists() and not old.exists():
        print(
            f"docs/history/{record.name} exists and docs/{old.name} does not: already closed, nothing to do"
        )
        return
    if not old.exists():
        raise Refused(f"no docs/{old.name}")
    if nxt.exists():
        raise Refused(f"docs/{nxt.name} already exists; a close opens it")
    refuse_dirty()
    shipped = [s.strip().upper() for s in args.shipped.split(",") if s.strip()]
    today = args.date

    old_text = old.read_text()
    blocks = split_blocks(old_text, "#")
    scope_re = re.compile(rf"^# 0\.{minor}\b")
    if not blocks[0][0].startswith("# "):
        raise Refused(f"docs/{old.name} does not open with its `# ` title")
    title, preamble = blocks[0]
    scope_blocks = [chunk for heading, chunk in blocks if scope_re.match(heading)]
    later_blocks = [chunk for heading, chunk in blocks[1:] if heading and not scope_re.match(heading)]
    if not scope_blocks:
        raise Refused(f"docs/{old.name} has no `# 0.{minor}...` scope heading to close")

    moved: dict[str, str] = {}
    scope_prose = []
    carried: list[tuple[str, str]] = []
    for chunk in scope_blocks:
        lead, sections, order = rm_sections(chunk)
        scope_prose.append(lead)
        for rm in order:
            (moved.__setitem__(rm, sections[rm]) if rm in shipped else carried.append((rm, sections[rm])))

    roadmap = DOCS / "ROADMAP.md"
    rm_text = roadmap.read_text()
    kept = []
    from_roadmap: list[str] = []
    for heading, chunk in split_blocks(rm_text, "##"):
        m = _RM_HEADING.match(heading)
        if m and m[1] in shipped and m[1] not in moved:
            moved[m[1]] = chunk
            from_roadmap.append(m[1])
        else:
            kept.append(chunk)
    unknown = [rm for rm in shipped if rm not in moved]
    if unknown:
        raise Refused(
            f"--shipped names {', '.join(unknown)}, found as a `## RMn` section in neither docs/{old.name} "
            "nor docs/ROADMAP.md"
        )

    # The open file: the old one renamed (its history kept), 0.N's scope replaced by what it carries forward.
    git_mv(old, nxt)
    body = preamble.replace(title, f"# Roadmap — 0.{minor + 1} and later minors", 1)
    body = body.replace("\n", f"\n\n{MARK}\n", 1) if MARK not in body else body
    nxt_text = body.rstrip("\n") + "\n\n"
    nxt_text += f"# 0.{minor + 1}'s scope\n\n{MARK}\n\n" + "".join(chunk for _, chunk in carried)
    nxt_text += "".join(later_blocks)
    nxt.write_text(nxt_text.rstrip("\n") + "\n")

    # The record: the preamble and 0.N's scope prose, as they stood, under a closing paragraph to fill.
    record.parent.mkdir(parents=True, exist_ok=True)
    rec_body = preamble.replace(title, f"# Roadmap — 0.{minor} (closed)", 1)
    rec_body = rec_body.replace("\n", f"\n\n**Closed on {today}, when {args.version} was cut.** {MARK}\n", 1)
    # Each item 0.N scoped and did not ship gets the record's `## RMn — how it left 0.N` entry, as every closed
    # minor's record has had (test_closure_residuals: a roadmap file holds at least one `## RMn` entry).
    left = "".join(
        f"\n\n## {rm} — how it left 0.{minor}\n\n{MARK} The item is open in "
        f"[ROADMAP_0_{minor + 1}.md]({nxt.name}#{slug(chunk.split(chr(10), 1)[0][3:])}).\n"
        for rm, chunk in carried
    )
    record.write_text(
        rec_body.rstrip("\n")
        + "\n\n---\n\n"
        + "".join(scope_prose).rstrip("\n")
        + "\n"
        + left.rstrip("\n")
        + "\n"
    )
    # Its own links were written from docs/: re-read from there below, through the move map.

    roadmap.write_text("".join(kept))

    history = DOCS / "ROADMAP_HISTORY.md"
    h_text = history.read_text()
    block = f"# The 0.{minor} minor\n\n{MARK}\n\n" + "".join(
        mark_shipped(moved[rm], args.version, today).rstrip("\n") + "\n\n" for rm in moved
    )
    first = re.search(r"^# The ", h_text, flags=re.MULTILINE)
    if first is None:
        raise Refused("docs/ROADMAP_HISTORY.md has no `# The ...` minor heading to insert before")
    history.write_text(h_text[: first.start()] + block + h_text[first.start() :])

    missing_toc = toc_rows(list(moved), args.version, today)

    mkdocs = ROOT / "mkdocs.yml"
    mk = mkdocs.read_text()
    mk = re.sub(
        rf"^(\s*- [^:\n]*?)0\.{minor}(: ){re.escape(old.name)}$",
        rf"\g<1>0.{minor + 1}\g<2>{nxt.name}",
        mk,
        flags=re.MULTILINE,
    )
    mk = re.sub(
        rf'^(\s*- "[^"]*?) \((?!archived\))[^)]*\)(": INTEGRATION_0_{minor}\.md)$',
        r"\g<1>\g<2>",
        mk,
        flags=re.MULTILINE,
    )
    mkdocs.write_text(mk)

    homes = [
        nxt.resolve(),
        history.resolve(),
        roadmap.resolve(),
        (DOCS / "ROADMAP_1_0.md").resolve(),
        record.resolve(),
    ]
    record_links = _relink_record(record, old)
    report = repoint_links(
        {old.resolve(): nxt.resolve()},
        {nxt.resolve(), roadmap.resolve(), history.resolve(), record.resolve()},
        homes,
        bare_live=nxt.resolve(),
        bare_record=record.resolve(),
    )

    print(
        f"docs/{old.name} -> docs/{nxt.name} (git mv); record written: docs/history/{record.name} (untracked)"
    )
    print(
        f"moved to ROADMAP_HISTORY § The 0.{minor} minor: {', '.join(moved)} ({len(from_roadmap)} from ROADMAP.md)"
    )
    print(f"links re-pointed: {len(report.changed) + record_links}")
    if not carried:
        print(
            f"0.{minor}'s scope carried nothing forward: the record holds no `## RMn` entry, which the suite refuses"
        )
    say("RM_TOC rows not found (edit by hand)", missing_toc)
    say("bare links re-pointed (check each: the open minor, or the record?)", report.bare)
    say("dead links left (fix by hand)", report.dead)
    say(f"prose naming {old.name} (check each)", mentions(old.name))


def _relink_record(record: Path, old: Path) -> int:
    """The record holds prose written in docs/; make each relative link resolve from docs/history/."""
    text = record.read_text()
    pieces: list[str] = []
    last = count = 0
    for match in _doc_links._LINK.finditer(blank_fences(text)):
        target = match.group(1)
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        filename, sep, fragment = target.partition("#")
        absolute = (old.parent / filename).resolve()
        if absolute == old.resolve():
            absolute = record.resolve()
        new = os.path.relpath(absolute, record.parent).replace(os.sep, "/") + sep + fragment
        if new == target:
            continue
        start, end = match.span(1)
        pieces += [text[last:start], new]
        last = end
        count += 1
    pieces.append(text[last:])
    record.write_text("".join(pieces))
    return count


# ---------------------------------------------------------------------------------------------------- notes, check


def cmd_notes(args: argparse.Namespace) -> None:
    major, minor, _ = parse_version(args.version)
    out = Path(args.out) if args.out else ROOT / "data" / "interim" / "release" / f"v{args.version}-notes.md"
    versions = pkg_versions()
    moved = [n for n, v in versions.items() if v == args.version]
    if not moved:
        raise Refused(f"no package is at {args.version}; run prep first")
    if out.exists():
        print(f"{out} exists: left as it is")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        note = f"INTEGRATION_{major}_{minor}.md"
        out.write_text(
            f"## What {args.version} lets a module or a consumer do\n\n{MARK}\n\n"
            f"## What a consumer does at the boundary\n\n"
            f"Pins, caches, re-derivation, which digests move. {MARK}\n\n"
            f"## Known issues\n\n{MARK}\n\n"
            f"The upgrade note is `docs/{note}`; every change is in `docs/CHANGELOG.md`.\n"
        )
        print(f"notes skeleton: {out}")
    message = ", ".join(f"{n} {versions[n]}" for n in versions)
    print("after the publish, on the cut commit:")
    print(f'  git tag -a v{args.version} -m "{message}" <cut commit> && git push origin v{args.version}')
    print(f'  gh release create v{args.version} --title "{args.version} — <one line>" --notes-file {out}')
    print(
        f"  (moving: {', '.join(moved)}; check {out} has no marker first: cut-release.py check --notes {out})"
    )


# ---------------------------------------------------------------------------------------------------- coverage

# A CHANGELOG entry of a release: `## <date> — <subject>: <what> (<class>, for X.Y[.Z])`. Entries with no `for X.Y`
# (docs only, text only on `main`) state their own reason in the heading and are not read.
_ENTRY = re.compile(
    r"^## \d{4}-\d{2}-\d{2} — (?P<subject>[^:\n]+):.*\(.*\bfor (?P<release>\d+\.\d+)(?:\.\d+)?\)\s*$"
)
_ITEM_ID = re.compile(r"\b(?:RM|S)\d+\b")
# A review round's finding is named by its code (`0.12 review round 2, K1` → K1), as the notes name it.
_FINDING_CODE = re.compile(r"\b[A-Z]\d+\b")
# The stated reason an entry needs no upgrade-note line, written into the note itself so it ships with the release
# record: `<!-- no-integration: RM123: why -->`.
_EXEMPT = re.compile(r"<!--\s*no-integration:\s*(?P<key>[^:]+?)\s*:\s*(?P<reason>.*?)\s*-->")


def release_entries(changelog: str, release: str) -> list[tuple[str, list[str]]]:
    """Each CHANGELOG entry `for release` (X.Y), as (heading, keys): its item ids, else its finding codes, else its subject."""
    entries = []
    for line in changelog.splitlines():
        match = _ENTRY.match(line)
        if match is None or match["release"] != release:
            continue
        subject = match["subject"].strip()
        entries.append((line[3:], _ITEM_ID.findall(subject) or _FINDING_CODE.findall(subject) or [subject]))
    return entries


def exemptions(note: str) -> dict[str, str]:
    """The note's `no-integration` comments, key → reason; an empty reason is no exemption."""
    return {m["key"].strip(): m["reason"] for m in _EXEMPT.finditer(note) if m["reason"].strip()}


def uncovered(changelog: str, note: str, release: str) -> list[str]:
    """Each entry of `release` with a key the note neither names nor exempts with a reason (retro of 2026-12-19, b)."""
    exempt = exemptions(note)
    named = _EXEMPT.sub("", note)
    missing = []
    for heading, keys in release_entries(changelog, release):
        left = [
            key
            for key in keys
            if key not in exempt and not re.search(rf"(?<![\w.]){re.escape(key)}(?![\w])", named)
        ]
        if left:
            missing.append(f"{', '.join(left)}: {heading}")
    return missing


def cmd_coverage(args: argparse.Namespace) -> int:
    major, minor, _ = parse_version(args.version)
    release = f"{major}.{minor}"
    note = DOCS / f"INTEGRATION_{major}_{minor}.md"
    if not note.is_file():
        raise Refused(f"no upgrade note at {rel(note)}: nothing to check the {release} entries against")
    changelog = (DOCS / "CHANGELOG.md").read_text()
    entries = release_entries(changelog, release)
    if not entries:
        raise Refused(f"no CHANGELOG entry says `for {release}`: nothing was checked")
    missing = uncovered(changelog, note.read_text(), release)
    if missing:
        say(f"CHANGELOG entries for {release} that {rel(note)} neither names nor exempts", missing)
        print("name each in the note, or add `<!-- no-integration: KEY: reason -->` there")
        return 1
    print(f"every one of {len(entries)} CHANGELOG entries for {release} is named or exempted in {rel(note)}")
    return 0


def markers(notes: Path | None) -> list[str]:
    hits = []
    for name in git("ls-files").splitlines():
        path = ROOT / name
        if (
            path.suffix not in {".md", ".yml", ".py", ".toml"}
            or not path.is_file()
            or path == Path(__file__).resolve()
        ):
            continue
        if rel(path) == "schema/tests/test_cut_release.py":
            continue
        for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if MARK in line:
                hits.append(f"{name}:{n}: {line.strip()[:160]}")
    untracked = git("ls-files", "--others", "--exclude-standard", "--", "docs").splitlines()
    for name in untracked:
        path = ROOT / name
        if path.suffix == ".md":
            for n, line in enumerate(path.read_text().splitlines(), 1):
                if MARK in line:
                    hits.append(f"{name}:{n}: {line.strip()[:160]}")
    if notes is not None and notes.exists():
        for n, line in enumerate(notes.read_text().splitlines(), 1):
            if MARK in line:
                hits.append(f"{notes}:{n}: {line.strip()[:160]}")
    return hits


def cmd_check(args: argparse.Namespace) -> int:
    notes = Path(args.notes) if args.notes else None
    if notes is not None and (not notes.is_file() or not notes.read_text().strip()):
        raise Refused(f"no notes at {notes}, or an empty file: nothing was checked")
    hits = markers(notes)
    if hits:
        say("left to fill", hits)
        return 1
    print("no cut-release marker left")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="cut-release.py", description=(__doc__ or "").split("\n\n")[0])
    sub = parser.add_subparsers(dest="stage", required=True)
    p = sub.add_parser("prep", help="versions, floors, uv lock, the CHANGELOG cut heading")
    p.add_argument("version")
    p.add_argument(
        "--packages", help="comma-separated distribution names; default: what changed since the last tag"
    )
    p.add_argument("--date", default=date.today().isoformat())
    u = sub.add_parser("uncut", help="a minor opens: test_first_seen's _UNCUT names it")
    u.add_argument("version")
    a = sub.add_parser("archive-note", help="move a superseded INTEGRATION file to docs/history/")
    a.add_argument("minor", help="the superseded note's minor, e.g. 0.10")
    c = sub.add_parser("close", help="close a minor's roadmap file and move its shipped items")
    c.add_argument("version")
    c.add_argument("--shipped", required=True, help="comma-separated RM ids that shipped in this minor")
    c.add_argument("--date", default=date.today().isoformat())
    n = sub.add_parser("notes", help="the GitHub release notes skeleton and the tag commands")
    n.add_argument("version")
    n.add_argument("--out")
    k = sub.add_parser("check", help="list every marker left to fill")
    k.add_argument("--notes")
    v = sub.add_parser(
        "coverage", help="every CHANGELOG entry of the release named or exempted in its upgrade note"
    )
    v.add_argument("version")
    args = parser.parse_args(argv)
    try:
        if args.stage == "prep":
            cmd_prep(args)
        elif args.stage == "uncut":
            cmd_uncut(args)
        elif args.stage == "archive-note":
            if not re.match(r"^\d+\.\d+$", args.minor):
                raise Refused(f"{args.minor!r} is not a minor, X.Y")
            cmd_archive_note(args)
        elif args.stage == "close":
            cmd_close(args)
        elif args.stage == "notes":
            cmd_notes(args)
        elif args.stage == "coverage":
            return cmd_coverage(args)
        else:
            return cmd_check(args)
    except Refused as refusal:
        print(f"cut-release: {refusal}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
