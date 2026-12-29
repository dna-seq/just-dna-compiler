"""Headings and fences in ledger documents. A heading inside a snippet belongs to the snippet."""
import re

DECISION_HEAD = re.compile(r"## D([1-9][0-9]*) — (.+) \(([0-9]{4}-[0-9]{2}-[0-9]{2})((?:[;,][^\r\n]*)?\)[ \t]*\r?\n?)")


# Top-level fences also serve the desk when it must close an unfinished example.
FENCE_RE = re.compile(r" {0,3}(`{3,}(?!.*`)|~{3,})(.*)$")
LIST_RE = re.compile(r" {0,3}(?:[-+*]|[0-9]{1,9}[.)]) {1,4}")
LABEL_RE = re.compile(r"(?:\[[ xX]\] +)?(?:[^`~\n:]+: +)?")


def fence_blocks(lines: list[str]):
    """Yield opener, end of content and first line after the block (None for an open document fence).
    A list ends at dedent or EOF. Its first content column excludes any task box or introductory label.
    Work in columns throughout, keeping the original lines for edits and diagnostics.
    """
    columns = [0]
    i = 0
    while i < len(lines):
        line = lines[i].expandtabs(4)
        if not line.strip():
            i += 1
            continue
        indent = len(line) - len(line.lstrip(" "))
        while indent < columns[-1]:
            columns.pop()
        while marker := LIST_RE.match(line, columns[-1]):
            columns.append(marker.end())
        column = columns[-1]
        start = LABEL_RE.match(line, column).end() if column else 0
        found = FENCE_RE.match(line, start)
        opening = i
        i += 1
        if not found:
            continue
        fence = found[1]
        while i < len(lines):
            line = lines[i].expandtabs(4)
            rest = line.lstrip(" ")
            depth = len(line) - len(rest)
            if rest.strip() and depth < column:
                yield opening, i, i
                break
            if depth <= column + 3 and rest.startswith(fence) and not rest.rstrip().strip(fence[0]):
                yield opening, i, i + 1
                i += 1
                break
            i += 1
        else:
            yield opening, i, i if column else None


def fenced_lines(lines: list[str]) -> tuple[set[int], int | None]:
    """Indices inside examples and the opener of any unfinished document fence."""
    inside = set()
    for opening, _, stop in fence_blocks(lines):
        if stop is None:
            inside.update(range(opening, len(lines)))
            return inside, opening
        inside.update(range(opening, stop))
    return inside, None
