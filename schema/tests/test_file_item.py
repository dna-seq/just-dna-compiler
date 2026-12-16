"""`.claude/file-item.py` files an open `RMn` whole, or not at all.

An entry below `# Not format scope` is no open item, and nothing about it looks wrong: the lead placed three there by
hand on 2026-12-15 (desk #845). So the script's placement is run on copies of the real documents, and the question
asked of the result is the release cycle's own one: does the walk over the open region see the new item, and is
everything else where it was? The refusals matter as much, since each is checked before a number is spent.
"""

import importlib.util
import re
import shutil
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


file_item = _load("file_item", _ROOT / ".claude" / "file-item.py")

BODY = """\
## RMNEW — a thing the tool says is not so

**Severity** medium · **Status** open — **a patch, proposed** (S212, just-module-creator,
2026-12-15) · **Owner** enricher (`enrich/orchestration.py`) · *related* RM518, RM523

What was seen, on RMNEW's own case.
"""


_PAGE = max((_ROOT / "docs").glob("RM_TOC_*.md")).name
#: Two numbers of the newest page's hundred that no document names yet, counted down from its end.
FREE, UNRESERVED = [
    n
    for n in range(int(_PAGE[-6:-3]), int(_PAGE[7:10]), -1)
    if not re.search(rf"\bRM{n}\b", "".join(p.read_text() for p in (_ROOT / "docs").glob("R*M*.md")))
][:2]


@pytest.fixture
def docs(tmp_path: Path) -> Path:
    """Copies of the real roadmap and index, with the next number reserved as the allocator leaves it."""
    for path in [_ROOT / "docs" / "ROADMAP.md", *(_ROOT / "docs").glob("RM_TOC*.md")]:
        shutil.copy(path, tmp_path / path.name)
    index = tmp_path / "RM_TOC.md"
    row = f"- 🔷 **reserved** **RM{FREE}** — a note. Claimed by an allocator run.\n"
    head = "## 🔷 Reservations"
    text = index.read_text(encoding="utf-8")
    at = text.index("\n", text.index(head)) + 1
    index.write_text(text[:at] + row + text[at:], encoding="utf-8")
    return tmp_path


def _open_region(roadmap: str) -> str:
    lines = roadmap.splitlines()
    return "\n".join(lines[lines.index("# Active items") : lines.index("# Not format scope")])


def test_the_filed_item_is_open_and_nothing_else_moved(docs: Path) -> None:
    before = {path.name: path.read_text(encoding="utf-8") for path in docs.iterdir()}
    written = file_item.file_item(docs, BODY, FREE, "The tool says it, and it is not so.")
    after = {path.name: path.read_text(encoding="utf-8") for path in docs.iterdir()}

    entry = BODY.replace("RMNEW", f"RM{FREE}").strip()
    assert entry in _open_region(after["ROADMAP.md"])
    assert after["ROADMAP.md"].replace(f"{entry}\n\n", "") == before["ROADMAP.md"]
    assert "RMNEW" not in "".join(after.values())

    added = set(after[_PAGE].splitlines()) - set(before[_PAGE].splitlines())
    assert added == {
        f"- ⏳ **[RM{FREE}](ROADMAP.md#rm{FREE}--a-thing-the-tool-says-is-not-so)** — **open, a patch, proposed** (S212, "
        "just-module-creator, 2026-12-15), owner enricher, severity medium. The tool says it, and it is not so. "
        "· *related* RM518, RM523"
    }
    rows = re.findall(r"^- (⏳|✅) \*\*\[RM(\d+)\]", after[_PAGE], re.MULTILINE)
    last_open = max(i for i, (mark, _) in enumerate(rows) if mark == "⏳")
    assert rows[last_open] == ("⏳", str(FREE)), "the row belongs last among the open ones, above the shipped"

    assert f"RM{FREE}" not in after["RM_TOC.md"], "the reservation is spent by the entry"
    changed = {name for name in after if after[name] != before[name]}
    assert changed == {path.name for path in written}


@pytest.mark.parametrize(
    ("edit", "reason"),
    [
        (("## RMNEW — ", "## RM598 — "), "the first line must read"),
        (("— **a patch, proposed**", "— **decided**"), "the release counter reads nothing else"),
        (("— **a patch, proposed**", "—\n**a patch, proposed**"), "the release counter reads nothing else"),
        (("· **Owner** enricher (`enrich/orchestration.py`) ", ""), "no owner"),
        (("What was seen", "# A heading\n\nWhat was seen"), "would end the entry early"),
    ],
)
def test_a_body_the_documents_cannot_hold_is_refused_before_a_number_is_claimed(edit, reason) -> None:
    body = BODY.replace(*edit)
    assert body != BODY
    with pytest.raises(file_item.Refused, match=re.escape(reason)):
        file_item.check_body(body)


def test_a_comment_inside_a_fence_is_not_a_heading() -> None:
    file_item.check_body(BODY + "\n```python\n# a comment at column 1\n```\n")


def test_a_number_nobody_reserved_is_refused_and_nothing_is_written(docs: Path) -> None:
    before = {path.name: path.read_bytes() for path in docs.iterdir()}
    with pytest.raises(file_item.Refused, match=f"RM{UNRESERVED} is not reserved"):
        file_item.file_item(docs, BODY, UNRESERVED, "x")
    assert {path.name: path.read_bytes() for path in docs.iterdir()} == before
