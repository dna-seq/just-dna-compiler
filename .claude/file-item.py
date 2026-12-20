#!/usr/bin/env python3
"""file-item: file one open roadmap item whole, from a body file (desk #831, #845).

    python3 .claude/file-item.py BODYFILE --summary "TEXT" [--id RMn] [--dry-run]

Filing an `RMn` by hand is five edits that must agree, and the lead misplaced three entries on 2026-12-15: below the
`# Not format scope` heading an entry is no open item, and nothing about it looks wrong. This does all five or none:
the checks run first, then the number is claimed with the seats kit's allocator, then the entry goes above that
heading in `docs/ROADMAP.md`, its row goes last under *Open* on the index page for its hundred, the reservation row
goes, and the two tests that read these documents run (`test_triage_tools.py`, `test_closure_residuals.py`, niced).

BODYFILE is the entry as it should read, with `RMNEW` wherever its own number goes:

    ## RMNEW — what is wrong, in one line

    **Severity** medium · **Status** open — **a patch, proposed** (S212, who, when) · **Owner** enricher · *related* RM518

    The body.

The index row is built from that header line, and `--summary` is the row's own sentence. The status's bold half must
open `a minor` or `a patch` on the line `**Status**` is on: the release cycle's counter reads nothing else, and an
entry without it turned `main` red on 2026-12-16 (RM545).

`--id RMn` files under a number already reserved (a run that claimed one and then failed says so). `--dry-run` prints
the entry and the row under the number the allocator would give, and writes nothing. It commits nothing: the last line
names the files to commit by path. Exit 0: filed, the tests green; 1: filed, a test red; 2: refused, nothing written.
"""

from __future__ import annotations

import argparse
import fcntl
import importlib.util
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDER = "RMNEW"
OPEN_END = "# Not format scope"
PAGE_OPEN = "## ⏳ Open, no release decided"
TESTS = ("schema/tests/test_triage_tools.py", "schema/tests/test_closure_residuals.py")

_spec = importlib.util.spec_from_file_location("_doc_links", ROOT / "schema" / "tests" / "test_doc_links.py")
assert _spec is not None and _spec.loader is not None
_doc_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_doc_links)

_HEADING = re.compile(rf"^## {PLACEHOLDER} — \S.*$")
# The counter's own spelling (`test_triage_tools._CLASS_RE`), with the parenthesis after it kept for the row.
_STATUS = re.compile(r"\*\*Status\*\* open — \*\*(a (?:minor|patch)\b[^*\n]*)\*\*\s*(.*)", re.DOTALL)
_TOKEN = re.compile(r"\*\*Status\*\* open — \*\*a (?:minor|patch)")


class Refused(Exception):
    """Nothing was written; the message is the reason."""


def slug(title: str) -> str:
    return next(iter(_doc_links._anchors(f"# {title}\n")))


def header_fields(body: str) -> dict[str, str]:
    """The header paragraph's fields by name, each value as written but on one line."""
    parts = body.split("\n\n", 2)
    if len(parts) < 2 or not parts[1].startswith("**Severity** "):
        raise Refused("the paragraph after the heading must open `**Severity** …`")
    fields: dict[str, str] = {}
    for part in re.split(r"\s·\s", parts[1].strip()):
        named = re.match(r"(?:\*\*([^*]+)\*\*|\*([^*]+)\*)\s+(.*)", part, re.DOTALL)
        if named is None:
            raise Refused(f"a header field names no field: {part[:60]!r}")
        fields[(named[1] or named[2]).lower()] = " ".join(named[3].split())
    return fields


def check_body(body: str) -> None:
    """Everything that can refuse, before a number is spent."""
    lines = body.splitlines()
    if not lines or not _HEADING.match(lines[0]):
        raise Refused(f"the first line must read `## {PLACEHOLDER} — <what is wrong, in one line>`")
    others = [line for line in _doc_links._FENCE.sub("", body).splitlines()[1:] if re.match(r"#{1,2} ", line)]
    if others:
        raise Refused(f"a second `#` or `##` heading would end the entry early: {others[0]!r}")
    if len(_TOKEN.findall(body)) != 1:
        raise Refused(
            "the status must read `**Status** open — **a minor, …**` or `**a patch, …**`, once, on one line: "
            "the release counter reads nothing else"
        )
    fields = header_fields(body)
    missing = [name for name in ("severity", "status", "owner") if not fields.get(name)]
    if missing:
        raise Refused(f"the header line has no {', no '.join(missing)}")


def index_row(entry: str, number: int, summary: str) -> str:
    """The item's one-line row, in the shape the index page already carries."""
    title = entry.splitlines()[0].removeprefix("## ")
    fields = header_fields(entry)
    status = _STATUS.search(entry.split("\n\n", 2)[1])
    assert status is not None, "check_body passed this entry"
    said = " ".join(re.split(r"\s·\s", status[2])[0].split())
    owner = re.sub(r"\s*\(.*\)$", "", fields["owner"])
    row = f"- ⏳ **[RM{number}](ROADMAP.md#{slug(title)})** — **open, {status[1]}**"
    row += f" {said}" if said else ""
    row += f", owner {owner}, severity {fields['severity']}. {' '.join(summary.split())}"
    return row + (f" · *related* {fields['related']}" if fields.get("related") else "")


def place_entry(roadmap: str, entry: str) -> str:
    """The entry last among the open items, above the heading that ends them."""
    lines = roadmap.splitlines(keepends=True)
    ends = [i for i, line in enumerate(lines) if line.rstrip("\n") == OPEN_END]
    if len(ends) != 1:
        raise Refused(
            f"docs/ROADMAP.md holds `{OPEN_END}` {len(ends)} times, so the open region's end is unknown"
        )
    return "".join(lines[: ends[0]]).rstrip("\n") + f"\n\n{entry.strip()}\n\n" + "".join(lines[ends[0] :])


def place_row(page: str, row: str) -> str:
    """The row after the last open row of the page's *Open* section."""
    lines = page.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.startswith(PAGE_OPEN)]
    if len(starts) != 1:
        raise Refused(f"the index page holds `{PAGE_OPEN}` {len(starts)} times")
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    rows = [i for i in range(starts[0] + 1, end) if lines[i].startswith("- ")]
    at = rows[-1] + 1 if rows else starts[0] + 1
    return "".join(lines[:at]) + ("" if rows else "\n") + row + "\n" + "".join(lines[at:])


def drop_reservation(index: str, number: int) -> str:
    lead = f"- 🔷 **reserved** **RM{number}**"
    kept = [line for line in index.splitlines(keepends=True) if not line.startswith(lead)]
    if len(kept) == len(index.splitlines()):
        raise Refused(f"RM{number} is not reserved in docs/RM_TOC.md; claim it first, or leave --id out")
    return "".join(kept)


@contextmanager
def locked(directory: Path) -> Iterator[None]:
    """The allocator's own lock (the directory, `@flock-not-a-lockfile`), so a claim cannot land mid-write."""
    handle = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def write(path: Path, text: str) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(text, encoding="utf-8")
    part.replace(path)


def file_item(docs: Path, body: str, number: int, summary: str) -> list[Path]:
    """Write the entry, its row and the reservation's end, every text computed before the first write."""
    page_path = docs / f"RM_TOC_{number // 100 * 100:03d}_{number // 100 * 100 + 99:03d}.md"
    if not page_path.is_file():
        raise Refused(
            f"{page_path.name} does not exist: open the page for this hundred first (docs/RM_TOC.md)"
        )
    entry = body.replace(PLACEHOLDER, f"RM{number}")
    roadmap_path, index_path = docs / "ROADMAP.md", docs / "RM_TOC.md"
    with locked(docs):
        texts = {
            roadmap_path: place_entry(roadmap_path.read_text(encoding="utf-8"), entry),
            page_path: place_row(page_path.read_text(encoding="utf-8"), index_row(entry, number, summary)),
            index_path: drop_reservation(index_path.read_text(encoding="utf-8"), number),
        }
        for path, text in texts.items():
            write(path, text)
    return list(texts)


def allocator(*args: str) -> int:
    kit = os.environ.get("BLUEPRINTS_KIT")
    if not kit:
        raise Refused(
            "BLUEPRINTS_KIT is unset, so the allocator cannot be found; reserve a number and pass --id"
        )
    tool = Path(kit) / "classes" / "triage" / "item-next.py"
    done = subprocess.run([sys.executable, str(tool), *args], capture_output=True, text=True, cwd=ROOT)
    found = re.findall(r"\bRM(\d+)\b", done.stdout)
    if done.returncode != 0 or not found:
        raise Refused(f"the allocator gave no number (exit {done.returncode}): {done.stderr.strip()}")
    return int(found[0])


def main() -> int:
    parser = argparse.ArgumentParser(description="File one open roadmap item whole.", allow_abbrev=False)
    parser.add_argument("body", type=Path, metavar="BODYFILE")
    parser.add_argument("--summary", required=True, help="the index row's own sentence")
    parser.add_argument(
        "--id", type=lambda text: int(re.fullmatch(r"RM(\d+)", text)[1]), help="a reserved number"
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    claimed = None
    try:
        body = args.body.read_text(encoding="utf-8")
        check_body(body)
        title = body.splitlines()[0].split(" — ", 1)[1]
        if args.dry_run:
            number = args.id or allocator("--dry-run")
            print(body.replace(PLACEHOLDER, f"RM{number}").strip())
            print("\n" + index_row(body.replace(PLACEHOLDER, f"RM{number}"), number, args.summary))
            return 0
        number = args.id or (claimed := allocator("--note", title))
        paths = file_item(ROOT / "docs", body, number, args.summary)
    except (Refused, OSError) as why:
        print(f"file-item: {why}", file=sys.stderr)
        if claimed is not None:
            print(
                f"file-item: RM{claimed} is reserved and unwritten; run again with --id RM{claimed}",
                file=sys.stderr,
            )
        return 2
    red = subprocess.run(["nice", "-n", "18", "uv", "run", "pytest", "-q", *TESTS], cwd=ROOT).returncode != 0
    print(f"file-item: RM{number} filed{', A TEST IS RED' if red else ''}; commit by path: ", end="")
    print(" ".join(path.relative_to(ROOT).as_posix() for path in paths))
    return int(red)


if __name__ == "__main__":
    sys.exit(main())
