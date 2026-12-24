"""`ENRICHER.md`'s three registries are walked against the code, because nothing walked them before.

**This tier's reference was the only one no test read.** `test_counted_prose.py` reads `SCHEMAS.md`
and `COMPILER.md`, `test_warning_codes.py` reads `COMPILER.md`'s warning catalogue, `test_doc_links.py`
walks every markdown file's links, and `test_module_map.py` walks `SCHEMAS.md`'s module map. The
fastest-moving package in the workspace had none of that, and it showed: twenty-six modules had no row
in the module map, `clinvar_build` had two, `locations` claimed "all **seven** snapshots" against
fifteen `CACHE_LANES`, and the check table was missing `variant_impact_agreement` — a vocabulary
member `vocab.py`'s own comment says was audited *against that table*.

That last one is the reason this file exists rather than a re-count. A reader of a module's
`verification.json` sees `variant_impact_agreement` and comes here to learn what put it; for a release
there was no row to find. Nothing walks prose, so prose is what goes stale
(`@registry-completeness`).

**Two assertion shapes, and the difference is load-bearing.**

The module map is an **equality**: one row per module, both directions entailed. A module with no row
is unreachable from the map, and a row naming no module sends a reader to a file that is not there.
Lengths are compared too, because a duplicated row is two claims about one file and a set comparison
reads it as fine — which is exactly how the second `clinvar_build` row survived.

The check table only gets **containment**, and forcing equality there would be the
`@a-record-written-in-two-passes-drifts-between-them` mistake — asserting equality where only one
direction is entailed makes the test demand false claims. Real rows attest nothing: `Declared use` is
an acquisition gate, `Source coverage` and `Article licence` are recording passes, `Drafted vs
authored rows` runs outside `enrich()` entirely. So the invariant is: every emitting member of
`VALID_VERIFICATION_CHECKS` appears in the last column, every `code`-shaped entry in that column is
a member, and the two members the vocabulary marks RESERVED appear nowhere — parsed from `vocab.py`'s
own comments rather than restated here, so retiring a reservation moves one thing.

The licence roster is an **equality** again, for the reason the table states about itself: it says it
is *every* key in `TERMS_BY_SOURCE`, so a row naming something the registry does not hold promises
terms no `SourceRow` can ever carry. It is deliberately not the PGx picture above it, which is scoped
to the PGx sources and dated to its probe.
"""

import ast
import builtins
import re
from pathlib import Path

import just_dna_enricher
from just_dna_enricher import licensing
from just_dna_enricher.verification import CHECK_WITNESSES
from just_dna_format import vocab

_PACKAGE = Path(just_dna_enricher.__file__).resolve().parent
_VOCAB = Path(vocab.__file__).resolve()
_DOC = Path(__file__).resolve().parents[2] / "docs" / "ENRICHER.md"


def _doc() -> str:
    return _DOC.read_text(encoding="utf-8")


def _mapped_modules() -> list[str]:
    """The first cell of every module-map row, in document order, duplicates kept."""
    section = _doc().split("## Module map")[1].split("\n## ")[0]
    return re.findall(r"^\| `(\w+)` \|", section, re.MULTILINE)


def _package_modules() -> set[str]:
    """Top-level modules only. Subpackages are excluded by the glob, so adding one is a decision.

    `cli` is the one taken (RM260 turned `cli.py` into a package with the same import path, so its map
    row still describes one module); `generated/` is protoc output and stays out.
    """
    return ({p.stem for p in _PACKAGE.glob("*.py")} - {"__init__"}) | (
        {p.parent.name for p in _PACKAGE.glob("*/__init__.py")} - {"generated"}
    )


def _attested_in_the_check_table() -> set[str]:
    """The vocabulary members named in the check table's `Attests as` column."""
    header = "| Check | Compares | Where | Reads | Against | Attests as |"
    doc = _doc()
    assert header in doc, f"the check table's header moved or lost a column; looked for {header!r}"
    section = doc.split(header)[1].split("\n\n")[0]
    rows = [line for line in section.split("\n") if line.startswith("| **")]
    assert rows, "the check table lost its rows, or its header moved"
    named: set[str] = set()
    for row in rows:
        cell = row.rstrip().rstrip("|").rsplit("|", 1)[1].strip()
        named |= set(re.findall(r"`(\w+)`", cell.split("*(")[0]))
    return named


def _table_rows() -> list[str]:
    """Every data row of the check table, so a row can be read as a whole rather than one cell."""
    header = "| Check | Compares | Where | Reads | Against | Attests as |"
    doc = _doc()
    assert header in doc, f"the check table's header moved or lost a column; looked for {header!r}"
    section = doc.split(header)[1].split("\n\n")[0]
    rows = [line for line in section.split("\n") if line.startswith("| **")]
    assert rows, "the check table lost its rows, or its header moved"
    return rows


def _emitting_modules() -> dict[str, set[str]]:
    """`{member: {module stem, …}}` for every `ran`/`skipped` call in the workspace's sources.

    Read by AST rather than grepped, because a member appears in prose in half these files and a text
    search cannot tell a call from a sentence about one (`@enumerate-shapes-not-type-sets`). A
    module-level `CHECK` constant is resolved, since `alphagenome_check` names its member that way.
    """
    per: dict[str, set[str]] = {}
    root = Path(just_dna_enricher.__file__).resolve().parents[3]
    for module in sorted(root.glob("*/src/**/*.py")):
        if "generated" in module.parts:
            continue
        tree = ast.parse(module.read_text(encoding="utf-8"))
        constant = next(
            (
                node.value.value
                for node in ast.walk(tree)
                if isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Constant)
                and any(getattr(target, "id", None) == "CHECK" for target in node.targets)
            ),
            None,
        )
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
                continue
            if node.func.id not in {"ran", "skipped"} or not node.args:
                continue
            first = node.args[0]
            named = first.value if isinstance(first, ast.Constant) else constant
            if named in vocab.VALID_VERIFICATION_CHECKS:
                per.setdefault(named, set()).add(module.stem)
    return per


def _reserved_members() -> set[str]:
    """Members `vocab.py` marks RESERVED — read from the source, never restated here."""
    lines = _VOCAB.read_text(encoding="utf-8").split("\n")
    return {m.group(1) for line in lines if (m := re.match(r'\s+"(\w+)",\s+# RESERVED', line))}


def test_the_module_map_names_every_module_and_only_modules() -> None:
    listed = set(_mapped_modules())
    present = _package_modules()
    assert listed == present, f"module map drifted: {listed ^ present}"


def test_no_module_is_mapped_twice() -> None:
    rows = _mapped_modules()
    assert len(rows) == len(set(rows)), f"duplicated rows: {sorted({r for r in rows if rows.count(r) > 1})}"


def test_the_vocabulary_marks_exactly_the_two_members_the_doc_calls_reserved() -> None:
    """The parse is load-bearing for the test below, so it is pinned rather than assumed."""
    assert _reserved_members() == {"gene_disease_validity", "dosage_sensitivity"}


def test_every_emitting_check_has_a_row_in_the_table() -> None:
    """`vocab.py` says the set was audited against this table. Make that sentence stay true."""
    expected = set(vocab.VALID_VERIFICATION_CHECKS) - _reserved_members()
    missing = expected - _attested_in_the_check_table()
    assert not missing, f"checks a reader of verification.json cannot look up: {sorted(missing)}"


def test_the_column_names_no_check_that_is_not_a_member() -> None:
    """The other direction of the same join: a row may attest nothing, never something invented."""
    strays = _attested_in_the_check_table() - set(vocab.VALID_VERIFICATION_CHECKS)
    assert not strays, f"not members of VALID_VERIFICATION_CHECKS: {sorted(strays)}"


def test_a_reserved_member_is_claimed_by_no_row() -> None:
    """A reservation exists because no pass puts the check; a row here would report one that did."""
    claimed = _reserved_members() & _attested_in_the_check_table()
    assert not claimed, f"reserved members shown as attested: {sorted(claimed)}"


def _licence_roster() -> set[str]:
    """The source names in `ENRICHER.md`'s complete-roster table."""
    header = "### The complete roster — `TERMS_BY_SOURCE`, every source this tier has terms for"
    doc = _doc()
    assert header in doc, f"the licence roster's heading moved; looked for {header!r}"
    section = doc.split(header)[1].split("\n### ")[0]
    return set(re.findall(r"^\| `(\w+)` \|", section, re.MULTILINE))


def test_the_licence_roster_names_every_source_with_recorded_terms() -> None:
    """A source whose terms are recorded and unlisted is one a reader cannot check before drafting.

    Equality, not containment: the roster's own sentence says it is *every* key in
    `TERMS_BY_SOURCE`, so a row naming something the registry does not hold is as wrong as a missing
    one — it would promise terms no `SourceRow` can ever carry. This is the table the PGx picture
    above it is deliberately *not*: that one is scoped to the PGx sources and dated to its probe.
    """
    listed = _licence_roster()
    recorded = set(licensing.TERMS_BY_SOURCE)
    assert listed == recorded, f"licence roster drifted: {listed ^ recorded}"


def _error_classes() -> dict[str, type]:
    """Every exception class the package itself defines, by name."""
    import importlib
    import inspect
    import pkgutil

    out: dict[str, type] = {}
    # `cli` and `enrich` are packages since RM260: their submodules hold the definitions each `__init__`
    # only re-exports, and `obj.__module__ == module.__name__` would skip every one of them there.
    for info in [
        *pkgutil.iter_modules(list(just_dna_enricher.__path__)),
        *pkgutil.iter_modules(list(importlib.import_module("just_dna_enricher.cli").__path__), prefix="cli."),
        *pkgutil.iter_modules(
            list(importlib.import_module("just_dna_enricher.enrich").__path__), prefix="enrich."
        ),
    ]:
        module = importlib.import_module(f"just_dna_enricher.{info.name}")
        for name, obj in vars(module).items():
            # A private class is the module's own control flow (`sequences._UnreadableStoredInterval` is caught
            # before any caller sees it), never a type a consumer catches, and the roster's pattern cannot name one.
            if (
                inspect.isclass(obj)
                and issubclass(obj, Exception)
                and obj.__module__ == module.__name__
                and not name.startswith("_")
            ):
                out[name] = obj
    return out


def _rostered_errors() -> set[str]:
    header = "### The complete roster — every error type this tier defines (RM216)"
    doc = _doc()
    assert header in doc, f"the error roster's heading moved; looked for {header!r}"
    section = doc.split(header)[1].split("\n## ")[0]
    named = set(
        re.findall(
            r"`(_[A-Z]\w*|[A-Z]\w*(?:Error|Unavailable|Refused|NotScored|NotFound|Refusal|Mismatch"
            r"|Collision|NotPublished|NotPublishable|Retired|Shape|Unreachable))`",
            section,
        )
    )
    # The prose names `FileNotFoundError` to say what the snapshot readers subclass. A builtin is not
    # a type this tier defines, and dropping it here beats narrowing the pattern — the pattern is what
    # makes a new tier error type join this roster by existing rather than by being remembered.
    return {name for name in named if not hasattr(builtins, name)}


def test_the_error_roster_names_every_error_type_the_tier_defines() -> None:
    """A consumer meeting a type needs somewhere to look it up.

    Fifty-one of eighty-odd were named nowhere in a document whose § is titled *what a caller
    catches*. Equality rather than containment: the table says it is every type this tier defines,
    so a name in it that the package does not define sends a reader looking for a class that is not
    there — as wrong as a missing one, one direction over.
    """
    listed = _rostered_errors()
    defined = set(_error_classes())
    assert listed == defined, f"error roster drifted: {sorted(listed ^ defined)}"


def test_every_rostered_narrowing_really_subclasses_what_it_is_listed_under() -> None:
    """The third column is a ladder, and a wrong rung is worse than none.

    `@client-exception-contract`: a subclass makes a caller's `except` ORDER load-bearing, so a
    reader uses this column to decide which handler comes first. A row claiming a narrowing that is
    not one would have them order handlers against a hierarchy that does not exist.
    """
    classes = _error_classes()
    header = "### The complete roster — every error type this tier defines (RM216)"
    section = _doc().split(header)[1].split("\n## ")[0]
    for line in section.split("\n"):
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 3 or cells[1] == "base type":
            continue
        base = cells[1].strip("`")
        if base not in classes:
            continue
        for name in re.findall(r"`(\w+)`", cells[2]):
            assert name in classes, name
            assert issubclass(classes[name], classes[base]), f"{name} is not under {base}"


def test_every_emitting_member_has_a_row_whose_where_cell_resolves(this_file: None = None) -> None:
    """The check table's `Where` column points at code that exists (RM243).

    **This is the assertion the prose used to make and could not keep.** ENRICHER.md carried four
    per-command counts summing to 17 of the 24 emitting members, in the paragraph that had just refused
    to state a total on the grounds that a number in prose is a registry nothing iterates. Both counted
    figures went stale the same way — `enrich()` gained two members, `check-identifiers` gained the two
    PGS ones with RM163 — and three commands were never in the sentence at all.

    **What is checked is what the column actually promises, which is weaker than "the module that
    writes the record" and was worth discovering rather than assuming.** `Where` names the site of the
    *comparison*: `reference_allele` is compared in `sequences.verify_reference_alleles` and attested by
    `enrich`, so an assertion that the cell names the emitting module fails on five rows that are all
    correct. The invariant that holds is that the pointer **resolves** — every backticked `module.symbol`
    in the cell names a real module of this package — which is the rot a rename actually causes, and it
    is what sends a reader to the code. Which *command* to run is prose in the same cell, because it is
    not derivable from a module name.
    """
    modules = _package_modules() | {"just_dna_compiler", "compiler"}
    emitting = set(_emitting_modules())
    problems: list[str] = []
    for row in _table_rows():
        cells = row.rstrip().rstrip("|").split("|")
        member_cell, where = cells[-1], cells[3]
        if not set(re.findall(r"`(\w+)`", member_cell)) & emitting:
            continue
        pointed = set(re.findall(r"`(\w+)[.:]", where))
        if not pointed:
            problems.append(f"{member_cell.strip()}: `Where` names no module at all — {where.strip()[:80]}")
            continue
        strays = sorted(pointed - modules)
        if strays:
            problems.append(f"{member_cell.strip()}: `Where` names no such module: {strays}")
    assert not problems, "\n".join(problems)


def test_the_prose_states_no_per_command_total(this_file: None = None) -> None:
    """RM243's other half: the sentence that went stale may not come back.

    Pinned on the shape rather than on the old wording, because the defect is a *figure attributed to a
    command* and it would be just as stale spelled `four` or `7`. `test_counted_prose.py` does this for
    `SCHEMAS.md` and `COMPILER.md` and `test_source_counted_prose.py` for `compiler.py`; this tier's
    reference is the third place the same class has been found, so it gets the same guard rather than a
    fourth correction.
    """
    words = r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+"
    claims = re.findall(
        rf"`?(?:enrich|enrich_literature|check-identifiers|pgx|clinpgx)\S*`?\s+attests\s+({words})", _doc()
    )
    assert not claims, f"a per-command attestation count is back in ENRICHER.md: {claims}"


def test_the_reads_and_against_columns_are_the_roster(this_file: None = None) -> None:
    """RM292's two columns are the check roster, cell for cell — an equality per attesting row.

    The roster is the data (`verification.CHECK_WITNESSES`, which `ran()`/`skipped()` read), and this
    table is where a reader of `verification.json` looks it up; a hand-kept copy beside a registry is
    the drift `@registry-completeness` names, so every row that attests a member must show exactly its
    entry's `checked` and `witness`, and a row that attests nothing shows neither.
    """
    problems: list[str] = []
    for row in _table_rows():
        cells = row.rstrip().rstrip("|").split("|")
        member_cell, reads, against = cells[-1], cells[-3], cells[-2]
        members = set(re.findall(r"`(\w+)`", member_cell.split("*(")[0])) & set(CHECK_WITNESSES)
        if not members:
            if reads.strip() != "—" or against.strip() != "—":
                problems.append(f"{cells[1].strip()}: attests nothing, so it states no witness")
            continue
        [member] = members
        entry = CHECK_WITNESSES[member]
        stated_reads = re.findall(r"`(\w+)`", reads)[:1]
        if stated_reads != [entry.checked]:
            problems.append(f"{member}: Reads {stated_reads} != {entry.checked!r}")
        if set(re.findall(r"`([\w-]+)`", against)) != set(entry.witness):
            problems.append(f"{member}: Against {against.strip()!r} != {entry.witness}")
        if bool(entry.tolerance) != ("undecided" in reads):
            problems.append(f"{member}: the Reads cell and the roster disagree about a tolerance")
    assert not problems, "\n".join(problems)
