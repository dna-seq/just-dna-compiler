"""Headings and fences in ledger documents. A heading inside a snippet belongs to the snippet."""
import re

DECISION_HEAD = re.compile(r"## D([1-9][0-9]*) — (.+) \(([0-9]{4}-[0-9]{2}-[0-9]{2})((?:[;,][^\r\n]*)?\)[ \t]*\r?\n?)")


# A fenced block opens on ``` or ~~~ indented up to three spaces, and closes on a run of the same
# character at least as long carrying no info string. Everything inside is somebody's snippet.
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def fenced_lines(lines: list[str]) -> tuple[set[int], int | None]:
    """(indices sitting inside a fenced code block, index of an unclosed opening fence or None).

    **A `#` at column 1 inside a fence is a comment in a reporter's snippet, not a heading**, and
    every span in both tools is bounded by headings. Treating one as a boundary truncates the span
    — which blinds the ledger to the tail of a section and, because `triage-archive.py` shares
    `BOUNDARY_RE`, cuts a report in half on the way to the history file. That is not hypothetical:
    a report can spend a release split across the two documents while the archiver's own
    verification reports it clean, because a fingerprint covers the reporter's prose and both
    halves hash the same truncated body. See classes/triage/LOOP.md § 5.

    An unclosed fence is returned rather than raised so the caller can refuse: with no closer the
    scan swallows the rest of the document, which is a worse failure than the one this fixes.
    """
    inside: set[int] = set()
    fence: str | None = None
    opened_at: int | None = None
    for i, line in enumerate(lines):
        found = FENCE_RE.match(line)
        if found:
            run = found.group(1)
            if fence is None:
                fence, opened_at = run, i
                inside.add(i)
                continue
            inside.add(i)
            if run[0] == fence[0] and len(run) >= len(fence) and not found.group(2).strip():
                fence, opened_at = None, None
            continue
        if fence is not None:
            inside.add(i)
    return inside, opened_at
