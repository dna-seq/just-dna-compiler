"""RM131 — the warnings channel says what each finding is and whether an author can clear it.

`manifest.compilation.warnings` was a flat `list[str]`: no code, no count, and no way to tell a
finding an author *can* clear from one they cannot. A compile of a 190-row module returned roughly
14 kB of it. The channel already shipped and already sat outside `artifact.digest`, so what this adds
is structure beside the prose: `carried` (the unclearable subset) and `warnings_summary` (counts by
code), with `warnings` itself unchanged down to the byte.

The tests here are the guards that keep it honest. The registry one is the load-bearing one: the
whole design fails the moment an emission site can be added without naming a code, because
`warnings_summary` would then quietly under-count and a reader would take the digest as complete.
Asserted as an **equality over a walked set** — a floor would pass unchanged on the day a new site
slips through, which is the only day it matters.
"""

import ast
import csv
import functools
import io
import sys
from pathlib import Path

import pytest
from just_dna_compiler.compiler import (
    UNCLOSED_PHRASE,
    close_module,
    compile_module,
    load_csv_rows,
    validate_spec,
)
from just_dna_compiler.compiler.fact_checks import _check_gene_validity_currency
from just_dna_compiler.compiler.manifest import _findings_warning
from just_dna_compiler.compiler.validate import _validate_spec
from just_dna_compiler.compiler.variant_checks import _check_contig_ploidy
from just_dna_compiler.resolution import resolve_from_table
from just_dna_compiler.sweep import ModuleOutput, compare_module
from just_dna_format.findings import CodedWarning, classify, restate
from just_dna_format.gene_validity import GeneValidityRow
from just_dna_format.manifest import Verification, VerificationRecord
from just_dna_format.overrides import SUPPRESSED_PHRASE, apply_overrides
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import (
    ACTIONABLE_WARNING_CODES,
    CARRIED_WARNING_CODES,
    RETIRED_WARNING_CODES,
    VALID_WARNING_CODES,
)

_REPO = Path(__file__).resolve().parents[2]
_EXAMPLES = _REPO / "reference_examples"
#: Every module in the tree that emits into this channel. Walked, not listed, so a package added to
#: the workspace is covered without editing this file.
_SOURCE_ROOTS = (
    _REPO / "schema" / "src" / "just_dna_format",
    _REPO / "compiler" / "src" / "just_dna_compiler",
    _REPO / "enricher" / "src" / "just_dna_enricher",
)

_YAML = (
    "schema_version: '1.0'\n"
    "module:\n  name: codes\n  title: Codes\n  description: d\n  report_title: Codes\n"
    "genome_build: GRCh38\n"
)


# ── the registry: every emission site names a code, and every code has a site ────────────────────


def _coded_calls() -> dict[Path, list[tuple[int, str | None]]]:
    """`{module: [(line, code_or_None)]}` for every `CodedWarning(...)` construction in the tree.

    `code_or_None` is the literal first argument or its module constant. Only `CodedWarning.restated`
    forwards the incoming code (`None` in the walk).
    """
    found: dict[Path, list[tuple[int, str | None]]] = {}
    for root in _SOURCE_ROOTS:
        for path in sorted(root.rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            constants = {
                target.id: assignment.value
                for assignment in tree.body
                if isinstance(assignment, (ast.Assign, ast.AnnAssign))
                for target in (
                    assignment.targets if isinstance(assignment, ast.Assign) else [assignment.target]
                )
                if isinstance(target, ast.Name)
            }
            for node in ast.walk(tree):
                if not (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "CodedWarning"
                    and node.args
                ):
                    continue
                first = node.args[0]
                if isinstance(first, ast.Name):
                    first = constants.get(first.id, first)
                literal = first.value if isinstance(first, ast.Constant) else None
                assert literal in VALID_WARNING_CODES or (
                    path.name == "findings.py" and ast.unparse(node.args[0]) == "self.code"
                ), f"unrecognised warning code at {path}:{node.lineno}"
                found.setdefault(path, []).append((node.lineno, literal))
    return found


#: The local names this workspace gives a warning list. DECLARED, and guarded by an equality against
#: the names a `CodedWarning` is actually appended to (`test_the_channel_receivers_are_exactly_the_ones
#: _declared`), which is what makes a declared list safe here rather than the stale thing it would
#: otherwise be. A typed list on its own WAS stale: it omitted `lines` — `_carried_vrs_warnings`
#: collects into one — and a mutation proved the guard then passed on an uncoded site.
#:
#: The equality catches both directions of drift. A new receiver name that carries a coded finding
#: fails it until it is declared here; and stripping the last wrapper from a declared receiver also
#: fails it, because the name then appears in no coded append. Neither is circular, which the
#: alternative derivations were.
#:
#: `errors` is deliberately absent, and that absence is what exempts `_check_license_gate` and
#: `_check_build_coordinates` by shape rather than by a list: a refusal is a different channel. It is
#: also why the return SHAPE cannot be the derivation — `tuple[list[str], list[str]]` hands back
#: errors and warnings together, and nothing in the annotation says which is which.
_CHANNEL_LOCALS = frozenset(
    {
        "warnings",
        "all_warnings",
        "warnings_out",
        "warns",
        "findings",
        "messages",
        "lines",
        # RM246: a ladder check collects `LadderFinding`s, each wrapping the coded warning
        # `best_effort` emits. It is a channel receiver rather than an error one — the refusal it may
        # also carry is a bare `str`, so nothing coded ever lands on the error side through it.
        "ladders",
    }
)

#: The other half of the same classification: locals that collect REFUSALS. Declared beside the
#: channel names rather than assumed absent, because one builder can serve both —
#: `errors.extend(_symbolic_allele_messages(droppable))` is real, so a derivation over what a producer
#: feeds finds `errors` too and no shape tells the two apart. Their union is what the equality below
#: checks, which is what forces a new receiver name to be classified instead of silently landing on
#: whichever side the guard happened to assume.
_ERROR_LOCALS = frozenset({"errors"})


def _channel_receivers() -> set[str]:
    """Every local name that holds a warning list, by the two shapes a receiver can take.

    Both are derived, because either alone leaves a name out and the omission is a blind spot rather
    than an inconvenience:

    * a name a **`CodedWarning` is appended to** — the ordinary emitter;
    * a name a **producer's result is `.extend`-ed or `.append`-ed into** — `warns` is only ever this
      shape, collecting `_cross_check_frequencies` and friends, so a coded-append derivation cannot
      see it, and leaving it undeclared would blind the uncoded-site check to `warns.append("...")`.

    Not derived from the return annotation, which was tried and is wrong: `tuple[list[str], list[str]]`
    hands back errors and warnings together and nothing in the annotation says which is which, so every
    `errors` local came back as a channel.
    """
    found: set[str] = set()
    for path in _participating_modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        producers = _warning_producers(_producer_tree(path))
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"append", "extend"}
                and isinstance(node.func.value, ast.Name)
                and node.args
            ):
                continue
            payload = ast.unparse(node.args[0])
            calls = {
                n.func.id
                for n in ast.walk(node.args[0])
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            }
            if "CodedWarning" in payload or calls & producers:
                found.add(node.func.value.id)
    return found


@functools.cache
def _channel_slots() -> dict[str, int]:
    """For a function returning a tuple, which slot is the warnings channel.

    Read off the **unpack at every call site** rather than declared: `rows, errors, warnings =
    load_csv_rows(...)` says slot 2 is the channel and slot 1 is not, and `variants, resolve_warnings
    = _legacy_resolve(...)` says slot 1 is. A name is recorded only when every unpack of it agrees,
    so a function two callers destructure differently is left out rather than guessed at — the guard
    then falls back to seeing no emission there, which is the direction that fails loudly the moment
    somebody codes one of its siblings.

    Scanned over the same modules `_emission_sites` walks plus the compiler, because the caller and
    the producer are often in different files — and **through the import alias**, because the one
    cross-file case is exactly that: `resolve_variants` lives in the enricher and `compiler.py`
    unpacks it as `_legacy_resolve`. Keying on the name at the call site alone would record a slot
    nothing looks up, which is how the first version of this widening passed while still not seeing
    the defect it was written for.
    """
    agreed: dict[str, set[int]] = {}
    for path in {*_participating_modules(), *_coded_calls()}:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        #: `asname -> real name`, so a slot learned at an aliased call site is filed under the name
        #: the defining module actually uses.
        aliases = {
            alias.asname: alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
            if alias.asname
        }
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Assign)
                and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Tuple)
                and isinstance(node.value, ast.Call)
            ):
                continue
            func = node.value.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if name is None:
                continue
            name = aliases.get(name, name)
            for index, element in enumerate(node.targets[0].elts):
                if not isinstance(element, ast.Name):
                    continue
                local = element.id
                if local in _CHANNEL_LOCALS or "warning" in local or "finding" in local:
                    agreed.setdefault(name, set()).add(index)
    return {name: next(iter(slots)) for name, slots in agreed.items() if len(slots) == 1}


def _binding(function: ast.FunctionDef, node: ast.AST, *, before: int) -> ast.AST:
    """`node`, or the assignment to it that is in effect at line `before`.

    An emission site does not have to be written inline. `resolve_variants` builds its message into
    `msg` and returns `[msg]`, and a walk recognising only a literal inside the returned list saw
    nothing there.

    **The nearest PRECEDING assignment, not the first one found.** `resolve_variants` rebinds `msg`
    at each of its three early exits, so taking the first match credits every one of them with
    whatever the first happens to hold — which made an uncoded site look coded because a sibling
    twelve lines up was coded. A guard that reads one site's evidence off another is worse than no
    guard: it is one that reports green for the wrong reason.
    """
    if not isinstance(node, ast.Name):
        return node
    candidates = [
        candidate.value
        for candidate in ast.walk(function)
        if isinstance(candidate, ast.Assign)
        and candidate.lineno <= before
        and any(isinstance(target, ast.Name) and target.id == node.id for target in candidate.targets)
    ]
    return max(candidates, key=lambda value: value.lineno, default=node)


def _participating_modules() -> list[Path]:
    """Modules that import `CodedWarning`, i.e. the ones that emit into this channel.

    Derived rather than listed, and the derivation is the honest one: a module cannot put a coded
    finding into the channel without importing the class, so this set is exactly the set of emitters
    at any moment. What it does *not* cover is a brand-new module emitting a bare string — nothing
    static can, since the channel is a `list[str]` by design — and that is what the corpus test below
    is for: `classify` refuses an uncoded message wherever it came from.
    """
    found = []
    for root in _SOURCE_ROOTS:
        for path in sorted(root.rglob("*.py")):
            if any("CodedWarning" in sibling.read_text(encoding="utf-8") for sibling in _unit(path)):
                found.append(path)
    return found


def _unit(path: Path) -> list[Path]:
    """The modules that count as ONE module for this guard: a subpackage's files together, else the file.

    The `compiler` package was a single `compiler.py` until RM260 split it, and everything here that
    reads "one module" — the producer closure above all — was sound only because the caller and the
    helper it calls sat in one file. After a split, `warnings.extend(_closure_warning(...))` is in one
    submodule and `def _closure_warning` in another, so a per-file closure finds the producer in
    neither, and every `return [...]` site behind it stops being walked while the suite stays green.
    Treating a subpackage as one unit keeps the closure exactly as wide as it was before the split.
    A tier's root package is not a unit: its modules were always separate files.
    """
    if path.parent in _SOURCE_ROOTS or not (path.parent / "__init__.py").is_file():
        return [path]
    return sorted(path.parent.glob("*.py"))


def _producer_tree(path: Path) -> ast.Module:
    """`path`'s unit (`_unit`) as one parsed module, which is what `_warning_producers` reads."""
    body = [
        statement
        for member in _unit(path)
        for statement in ast.parse(member.read_text(encoding="utf-8")).body
    ]
    return ast.Module(body=body, type_ignores=[])


def _warning_producers(tree: ast.Module) -> set[str]:
    """Function names in one module whose result reaches a warning list, by a two-pass closure.

    A helper that builds its finding straight into a returned list literal (`return [f"..."]`) is an
    emission site exactly like an append — `_closure_warning`, `_findings_warning` and
    `_unmatched_warnings` are all that shape — and a walk over `.append` alone cannot see one. What
    tells such a function apart from an error builder is where its result *goes*, which is readable:

    * seeded from every call whose result is put into a channel-named local, whether by an
      `extend`/`append` onto one, by an assignment to one, or by a tuple unpack naming one;
    * then closed over the returns of the functions already in the set, which is what reaches a
      helper called only from inside another producer's returned list.

    `_check_license_gate` fails both rules — its result only ever reaches `all_errors` — so it stays
    out without being named, which is the property that keeps this from becoming a hand-kept list.
    """
    seeds: set[str] = set()

    def callees(node: ast.AST) -> set[str]:
        return {n.func.id for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}

    for node in ast.walk(tree):
        into_channel = False
        payload: ast.AST | None = None
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"extend", "append"}
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in _CHANNEL_LOCALS
            and node.args
        ):
            into_channel, payload = True, node.args[0]
        elif isinstance(node, ast.Assign):
            names = {n.id for target in node.targets for n in ast.walk(target) if isinstance(n, ast.Name)}
            if names & _CHANNEL_LOCALS or any("warn" in n or "finding" in n for n in names):
                into_channel, payload = True, node.value
        if into_channel and payload is not None:
            seeds |= callees(payload)

    defined = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    producers = seeds & set(defined)
    while True:
        grown = set(producers)
        for name in producers:
            for statement in ast.walk(defined[name]):
                if isinstance(statement, ast.Return) and statement.value is not None:
                    grown |= callees(statement.value) & set(defined)
        if grown == producers:
            return producers
        producers = grown


def _emission_sites() -> list[tuple[Path, int, str]]:
    """Every place a message is put into this channel, across the participating modules.

    Two shapes: an append onto a channel-named local, and a returned list literal inside a function
    whose result reaches one. The second is derived by `_warning_producers` rather than assumed, so a
    helper that starts feeding the channel is covered the moment it does.
    """
    sites: list[tuple[Path, int, str]] = []
    for path in _participating_modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        channel_slots = _channel_slots()
        # `_warning_producers` reads one module at a time, so it can only see a function whose result
        # is put into a channel **in the same file**. `resolve_variants` is the one that is not: it
        # lives here and is unpacked in `compiler.py`, so it was in nobody's producer set and its
        # returns were never walked — which is the second half of why three uncoded early exits
        # shipped. The cross-file unpack is already recorded by `_channel_slots`, so seed from it too.
        producers = _warning_producers(_producer_tree(path)) | set(channel_slots)
        for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "append"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in _CHANNEL_LOCALS
                    and node.args
                ):
                    sites.append((path, node.lineno, ast.unparse(node.args[0])))
                elif function.name in producers and isinstance(node, ast.Return):
                    # A producer may return the channel bare (`return [msg]`) or beside something
                    # else (`return variants, [msg]`), and only the first shape was matched — which
                    # is how `resolve_variants` shipped three early exits returning plain strings
                    # into a channel whose every in-loop append had already been coded. `compile
                    # --ensembl-cache <bad path>` then raised out of `classify` where the design
                    # promises a warning, and this guard could not see it.
                    #
                    # Unwrapping a tuple needs the SLOT, not just the shape: `load_csv_rows` returns
                    # `(rows, errors, warnings)`, so matching every list element in a returned tuple
                    # reports its two early `return [], [msg], []` sites as uncoded warnings when
                    # they are errors, a different channel with a different rule. The slot is read
                    # off the unpack that names a channel local at the call site, so it stays derived
                    # rather than hardcoded per function.
                    if isinstance(node.value, ast.Tuple):
                        slot = channel_slots.get(function.name)
                        returned = (
                            [node.value.elts[slot]]
                            if slot is not None and slot < len(node.value.elts)
                            else []
                        )
                    else:
                        returned = [node.value]
                    for value in returned:
                        if not isinstance(value, ast.List):
                            continue
                        for element in value.elts:
                            # A returned element is often a local bound a few lines up
                            # (`msg = (...)` then `return variants, [msg]`), so match the shape
                            # after resolving the binding — matching only inline literals is how a
                            # message assigned to a name first stayed invisible.
                            resolved = _binding(function, element, before=node.lineno)
                            if isinstance(resolved, (ast.JoinedStr, ast.Constant, ast.Call)):
                                sites.append((path, node.lineno, ast.unparse(resolved)))
    return sites


def test_the_walk_finds_the_emission_surface_it_claims_to() -> None:
    """Guard the premise of the two tests below, which are worthless over an empty walk.

    Every number here is a floor on the *instrument*, never on the property — the properties below
    are equalities. What this asserts is that the walk reaches all three tiers and finds real work, so
    a refactor that renamed `CodedWarning` or moved the emitters cannot make the guards vacuous. The
    named functions are the three return-literal shapes a `.append` walk cannot see, so their
    presence is what proves the producer closure did its job.
    """
    calls = _coded_calls()
    tiers = {p.name for p in _SOURCE_ROOTS if any(str(c).startswith(str(p)) for c in calls)}
    assert tiers == {"just_dna_format", "just_dna_compiler", "just_dna_enricher"}
    assert sum(len(v) for v in calls.values()) > 50

    sites = _emission_sites()
    assert len(sites) > 50
    by_module = {path: _warning_producers(_producer_tree(path)) for path in _coded_calls()}
    # The `compiler` package (one `compiler.py` until RM260) is one unit, so any of its modules answers.
    package = _SOURCE_ROOTS[1] / "compiler"
    compiler_producers = next(v for k, v in by_module.items() if k.parent == package)
    assert {"_closure_warning", "_findings_warning"} <= compiler_producers
    assert "_check_license_gate" not in compiler_producers, "a refusal is a different channel"


def test_the_channel_receivers_are_exactly_the_ones_declared() -> None:
    """An EQUALITY over the walked set, and the guard that makes a declared name list safe.

    `_CHANNEL_LOCALS` is what the uncoded-site check below looks for, so a receiver missing from it is
    a blind spot rather than an inconvenience — that is not hypothetical: the list omitted `lines`,
    which `_carried_vrs_warnings` collects into, and removing that site's wrapper passed the guard.

    Both directions of drift fail here. A coded finding appended to a name nobody declared shows up on
    the left; and stripping the last wrapper from a declared receiver removes it from the left too, so
    the receiver cannot quietly stop being a channel while the check still trusts the declaration. A
    subset check either way round would pass on one of those.

    The two receiver shapes are both derived — see `_channel_receivers` — because `warns` is only ever
    `.extend`-ed with a producer's result and a coded-append derivation cannot see it. What the walk
    cannot decide is which side a receiver is ON, since one builder feeds both
    (`errors.extend(_symbolic_allele_messages(droppable))`), so the equality is against the UNION of
    the two declarations and the split stays a human judgement the guard forces somebody to make.
    """
    assert _CHANNEL_LOCALS.isdisjoint(_ERROR_LOCALS)
    assert _channel_receivers() == _CHANNEL_LOCALS | _ERROR_LOCALS


def test_every_warning_code_declared_is_a_code_some_check_actually_builds() -> None:
    """An EQUALITY over the walked set, in both directions, because both failures are real.

    A declared member nobody emits is a published key a consumer can wait for forever — the
    `VALID_VERIFICATION_CHECKS` reserved-member shape is legitimate there and deliberately not
    borrowed here, because a warning code exists to *count* something and a code that counts nothing
    is not reserved, it is wrong. A code emitted but undeclared cannot happen at runtime
    (`CodedWarning.__new__` refuses it), and is asserted anyway so the failure arrives at a source
    walk rather than at whichever compile first reaches that branch.
    """
    emitted = {code for sites in _coded_calls().values() for _line, code in sites if code is not None}
    assert emitted == VALID_WARNING_CODES - set(RETIRED_WARNING_CODES)


def test_a_retired_code_is_declared_with_its_reason_and_emitted_nowhere() -> None:
    """RM313. A retired code stays a member (removing one is major) and is subtracted by declaration,
    never by an exemption: it is a subset of the vocabulary, disjoint from every emission site the walk
    finds, and it says why it was retired."""
    emitted = {code for sites in _coded_calls().values() for _line, code in sites if code is not None}
    assert set(RETIRED_WARNING_CODES) <= VALID_WARNING_CODES
    assert not set(RETIRED_WARNING_CODES) & emitted
    assert all(len(reason.split()) >= 5 for reason in RETIRED_WARNING_CODES.values())


def test_every_emission_site_names_a_code_rather_than_a_bare_message() -> None:
    """The registry guard: no site may put a plain string into a warning list.

    Written as an equality between *the sites that emit* and *the sites that emit a coded warning*,
    with the error naming the offenders — a `len(...) >= N` here would pass on the day a site is added
    uncoded, which is the only day the guard is doing anything.

    An error-only builder is exempt by shape rather than by a list: `_check_license_gate` and
    `_check_build_coordinates` return refusals, and a refusal is not in this channel. They are
    recognised by where their result goes, which `_warning_producers` reads off the source.
    """
    coded = {(path, line) for path, sites in _coded_calls().items() for line, _code in sites}
    uncoded = [
        f"{path.name}:{line} {text[:90]}"
        for path, line, text in _emission_sites()
        if "CodedWarning" not in text
        and "restate" not in text
        # A site that appends a variable built elsewhere carries whatever that expression carries;
        # the code is named where the message is built, and the corpus test proves the pairing.
        and not text.isidentifier()
        and (path, line) not in coded
    ]
    assert uncoded == [], "warning sites with no code"


def test_the_carried_set_is_a_subset_of_the_vocabulary_and_actionable_is_its_complement() -> None:
    """Derived by subtraction, never restated — a new code defaults to actionable, the safe side.

    Claiming a finding is unclearable when it is not tells an author to stop looking at the one thing
    they could have fixed, so the default has a direction and this pins it.
    """
    assert CARRIED_WARNING_CODES < VALID_WARNING_CODES
    assert ACTIONABLE_WARNING_CODES == VALID_WARNING_CODES - CARRIED_WARNING_CODES
    assert not CARRIED_WARNING_CODES & ACTIONABLE_WARNING_CODES


# ── the derivation ───────────────────────────────────────────────────────────────────────────────


# Imperatives used in compiler findings to change an authored row, cell, list or file.
# Suggestions about reading a result, recording provenance or choosing a reference build
# are not edits that resolve the reported finding.
_AUTHORED_EDITS = (
    "replace the rsid row",
    "replace it with",
    "author the vcf pos",
    "correct the row's",
    "correct the requested or unmatched list",
    "give the row one symbol",
    "drop the override rows",
    "move it to",
    "delete the vrs_id cell",
    "spell the length into the allele",
    "spell the bases out",
)


def _exercise_carried_findings() -> None:
    for spec in _every_example():
        _validate_spec(spec)

    # Exercise the alternatives the published examples do not record: a different or
    # missing witness, an unobservable genotype, a build with no PAR map, and a second curation.
    spec = _EXAMPLES / "pathogenic_clinvar"
    variants, errors, _ = load_csv_rows(spec / "variants.csv", VariantRow, "variants.csv")
    assert not errors
    placements, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    rsid = "rs80356821"
    loci = [row for row in placements if row.variant_key == rsid]
    variants = [
        row
        for row in variants
        if row.rsid == rsid or (row.chrom, row.start) == (loci[0].chrom, loci[0].start)
    ]
    for verdict in (None, "undecided", "unplaced"):
        witness = "clinvar" if verdict else None
        judged = [
            row.model_copy(update={"placement_verdict": verdict, "placement_witness": witness})
            for row in loci
        ]
        resolve_from_table(variants, {rsid: judged})
    # A dbSNP withdrawal recorded on a row Ensembl places (RM546, D13): warned, never refused.
    withdrawn = [row.model_copy(update={"rsid_status": "withdrawn"}) for row in loci]
    resolve_from_table(variants, {rsid: withdrawn})
    # Reclosing an example after a species edit retires its old verification records.
    # Exercise the recorded finding on the withdrawal above, independently of that history.
    subjects = {row.rsid for row in variants if row.rsid}
    findings = {row.rsid for row in withdrawn if row.rsid in subjects}
    record = VerificationRecord(check="rsid_currency", subjects=len(subjects), findings=len(findings))
    _findings_warning(Verification(checks=[record]))
    unobservable = next(row for row in variants if row.rsid == rsid).model_copy(update={"genotype": "*/*"})
    resolve_from_table([unobservable], {rsid: loci})
    resolve_from_table(variants, {rsid: loci}, genome_build="GRCh37")
    _check_contig_ploidy(
        [VariantRow(chrom="Y", start=359845, genotype="A/G", state="risk", conclusion="SHOX")], "T2T"
    )

    source = _EXAMPLES / "hboc_palb2" / "gene_validity.csv"
    curations, errors, _ = load_csv_rows(source, GeneValidityRow, source.name)
    assert not errors
    row = curations[0]
    for date in (None, curations[1].classification_date):
        _check_gene_validity_currency([row, row.model_copy(update={"classification_date": date})])


@pytest.mark.parametrize("legacy", [False, True], ids=["spec", "ensembl-cache"])
def test_no_carried_warning_proposes_an_authored_edit(monkeypatch: pytest.MonkeyPatch, legacy: bool) -> None:
    """Check the rendered sentences and require the fixtures to visit every carried construction site."""
    expected = {
        (path, line, code)
        for path, sites in _coded_calls().items()
        if path.is_relative_to(_SOURCE_ROOTS[2]) == legacy
        for line, code in sites
        if code in CARRIED_WARNING_CODES
    }
    seen: set[tuple[Path, int, str]] = set()
    edits: set[tuple[str, int, str, str]] = set()
    construct = CodedWarning.__new__

    def record(cls: type[CodedWarning], code: str, message: str) -> CodedWarning:
        warning = construct(cls, code, message)
        if warning.carried:
            caller = sys._getframe(1)
            path = Path(caller.f_code.co_filename)
            if caller.f_code is not CodedWarning.restated.__code__:
                seen.add((path, caller.f_lineno, code))
            for phrase in _AUTHORED_EDITS:
                if phrase in message.casefold():
                    edits.add((path.name, caller.f_lineno, code, phrase))
        return warning

    monkeypatch.setattr(CodedWarning, "__new__", staticmethod(record))
    if legacy:
        resolver = pytest.importorskip("just_dna_enricher.resolver")
        cache = _REPO / "assets" / "ensembl_split_multialt" / "split"
        row = VariantRow(rsid="rs1569493663", genotype="C/CAG", state="risk", conclusion="SHOX")
        for build in ("GRCh38", "GRCh37"):
            resolver.resolve_variants([row], cache, genome_build=build)
        # A live dbSNP placement for an id the history lane lists unsupported (0.12 review round 1, O1).
        identifiers = pytest.importorskip("just_dna_enricher.identifiers")
        dbsnp_history = pytest.importorskip("just_dna_enricher.dbsnp_history")
        lane = dbsnp_history.HistoryRecords(Path("dbsnp_history"), "dbsnp_history_b157", {}, {"rs1": []})
        identifiers._status_from_lane("rs1", lane, {"snp_id": 1, "chrpos": "6:1"}, placed=True)
        # Europe PMC serves this abstract but marks the paper outside its open-access set (RM634).
        lookup = pytest.importorskip("just_dna_enricher.lookup")
        httpx = pytest.importorskip("httpx")
        payload = (_REPO / "assets" / "europepmc_search_payload.json").read_bytes()
        transport = httpx.MockTransport(lambda request: httpx.Response(200, content=payload))
        with lookup.EuropePmcClient(_client=httpx.Client(transport=transport)) as europepmc:
            hint = lookup.CitationHint(pmid="31182865")
            lookup._check_availability(hint, hint.pmid, lookup.LookupClients(europepmc=europepmc))
    else:
        _exercise_carried_findings()
    # A restatement (table prefix) is also checked for edit language. Only constructors
    # that choose a code have a fixed (site, code) pair in the source walk.
    assert seen == expected
    assert not edits, sorted(edits)


def test_the_summary_accounts_for_every_warning_and_carried_is_a_subset_of_them() -> None:
    """Two invariants a reader depends on, and the first is what makes the digest readable at all.

    `sum(summary.values()) == len(warnings)` is the claim *this summary is complete*; without it a
    consumer reading `{"module_not_closed": 1}` beside forty warnings would take thirty-nine of them
    as not existing. And `carried ⊆ warnings` is what makes the subtraction meaningful — the
    actionable set is defined as a difference, so a member of neither list would be invisible.
    """
    findings = [
        CodedWarning("module_not_closed", "a"),
        CodedWarning("vrs_id_unverifiable", "b"),
        CodedWarning("vrs_id_unverifiable", "c"),
    ]
    carried, summary = classify(findings)
    assert sum(summary.values()) == len(findings)
    assert set(carried) <= set(findings)
    assert [str(w) for w in carried] == ["b", "c"]
    assert [w for w in findings if w not in carried] == ["a"]
    assert summary == {"module_not_closed": 1, "vrs_id_unverifiable": 2}


def test_an_unclassified_message_is_refused_rather_than_bucketed() -> None:
    """The rejected repair, pinned: a catch-all key would make the summary silently partial.

    `classify` raising is what turns *somebody forgot a code* into a failure at the first compile that
    reaches the branch, rather than into a digest that quietly omits it.
    """
    with pytest.raises(ValueError, match="carry no code"):
        classify([CodedWarning("module_not_closed", "a"), "a bare message"])
    with pytest.raises(ValueError, match="cannot restate"):
        restate("a bare message", "prefixed: a bare message")


def test_a_result_supplying_one_derived_half_and_not_the_other_is_refused() -> None:
    """Both halves come from one classification, so half-supplied would publish a disagreement.

    `sum(warnings_summary.values()) == len(warnings)` is the claim *this summary is complete*. A caller
    that filled `carried` and let the summary default would break it silently, and which half they
    meant to own is not knowable from inside the validator — so it refuses rather than half-derives.
    Both together is the legitimate case (a result rebuilt from a dump of itself) and stands.
    """
    from just_dna_compiler.models import ValidationResult

    rebuilt = ValidationResult(
        valid=True, warnings=["prose"], carried=[], warnings_summary={"module_not_closed": 1}
    )
    assert rebuilt.warnings == ["prose"]
    for half in ({"carried": []}, {"warnings_summary": {"module_not_closed": 1}}):
        with pytest.raises(ValueError, match="both derived halves or neither"):
            ValidationResult(valid=True, warnings=["prose"], **half)


def test_a_consumer_passing_plain_prose_still_gets_a_result_it_can_build() -> None:
    """Principle 3: these are public result types and `warnings=["..."]` was legal in 0.6.

    A consumer wrapping our results, or constructing one in their own tests, passes prose. Refusing it
    would be a breaking change inside a minor — and it *was* refused, until `classify` learned to
    withhold. The withheld answer is an empty pair, which reads as *not classified* rather than as a
    complete-and-short digest.
    """
    from just_dna_compiler.models import (
        ClosureResult,
        CompilationResult,
        ValidationResult,
    )

    prose = ["a plain sentence", "another"]
    for built in (
        ValidationResult(valid=True, warnings=prose),
        CompilationResult(success=True, warnings=prose),
        ClosureResult(closed=True, warnings=prose),
    ):
        assert list(built.warnings) == prose, "the channel is kept verbatim"
        assert (built.carried, built.warnings_summary) == ([], {}), "withheld, not guessed"


def test_a_supplied_pair_that_disagrees_with_the_channel_is_refused() -> None:
    """A caller claiming to have derived the halves and getting it wrong is worse than withholding.

    Two ways to disagree, and both are checked over the coerced strings so a result rebuilt from a
    dump of itself is held to the same rule: `carried` naming a message the channel does not hold
    (the subtraction a consumer performs would then leave a phantom), and a non-empty summary counting
    a different number of findings than the channel carries (the digest would look complete and be
    short). An empty pair stays legal throughout — that is the withheld answer.
    """
    from just_dna_compiler.models import ValidationResult

    with pytest.raises(ValueError, match="not in warnings"):
        ValidationResult(valid=True, warnings=["a"], carried=["b"], warnings_summary={})
    with pytest.raises(ValueError, match="accounts for the whole channel"):
        ValidationResult(
            valid=True,
            warnings=["a", "b"],
            carried=[],
            warnings_summary={"module_not_closed": 1},
        )
    consistent = ValidationResult(
        valid=True, warnings=["a", "b"], carried=["a"], warnings_summary={"module_not_closed": 2}
    )
    assert consistent.carried == ["a"]


def test_a_compile_never_leaves_parquets_without_a_manifest_beside_them(tmp_path: Path) -> None:
    """The ordering finding: classification happens where a raise would strand a half-written build.

    `_build_manifest` runs after every parquet is on disk, so anything that can refuse there breaks
    the discipline stated at `compile_module`'s own `output_dir.mkdir()` — a refusal must leave nothing
    written. Since `classify` withholds on prose and only refuses a part-classified channel, which the
    registry guard makes unreachable, the manifest is always written. Asserted over the whole corpus
    rather than argued, and by the observable property rather than by the call order.
    """
    for spec in _every_example():
        out = tmp_path / spec.name
        result = compile_module(spec, out)
        assert result.success, (spec.name, result.errors)
        parquets = sorted(p.name for p in out.glob("*.parquet"))
        assert parquets, spec.name
        assert (out / "manifest.json").is_file(), (
            f"{spec.name}: {len(parquets)} parquet(s) written and no manifest beside them"
        )


def test_a_reformatted_message_keeps_the_code_the_check_gave_it() -> None:
    """Reformatting is the one operation that silently loses a code, so it goes through `restate`.

    Three real sites prefix a table name onto a message another tier built. Every other string
    operation on a `CodedWarning` returns a plain `str` by construction, which is exactly why this
    needs its own route rather than a convention.
    """
    built = CodedWarning("bin_coverage_gap", "no bin covers (1, 2)")
    prefixed = restate(built, f"repeat_alleles.csv: {built}")
    assert prefixed.code == built.code
    assert prefixed == "repeat_alleles.csv: no bin covers (1, 2)"
    assert not isinstance(f"prefix: {built}", CodedWarning), "an f-string is the trap, not the route"


def test_a_coded_warning_is_a_string_everywhere_the_compiler_already_treats_it_as_one() -> None:
    """The de-duplication the compile path runs on is `w not in all_warnings`, on the message.

    Two sides emitting the same sentence must still collapse to one line — that is the whole reason
    `validate_spec`'s findings can be re-run inside `compile_module`. A transport that compared by
    identity, or by code, would publish both.
    """
    left = CodedWarning("module_not_closed", "the same sentence")
    right = CodedWarning("module_not_closed", "the same sentence")
    channel: list[str] = [left]
    channel.extend(w for w in [right] if w not in channel)
    assert channel == ["the same sentence"]
    assert left == "the same sentence" and hash(left) == hash("the same sentence")
    assert "same" in left and left.startswith("the")


def test_a_finding_survives_being_copied_and_pickled() -> None:
    """`str.__getnewargs__` hands back only the text, so the two-argument `__new__` raised.

    Not hypothetical: `_validate_spec` hands its classified list to a caller and tells it to keep
    building, so the list outlives the function and a caller is entitled to `copy.deepcopy` it. Both
    routes reconstruct through `__new__`, and both raised `TypeError` until `__getnewargs__` existed.
    """
    import copy
    import pickle

    built = CodedWarning("vrs_id_unverifiable", "a carried finding")
    for made in (copy.deepcopy(built), pickle.loads(pickle.dumps(built))):
        assert isinstance(made, CodedWarning)
        assert (made, made.code, made.carried) == (built, built.code, True)


def test_an_uncoded_bin_finding_is_not_filed_as_a_bin_overlap_refusal() -> None:
    """Two `ValueError`s meaning different things met in one `try`, and the wrong one won.

    `validate_bins` raises for an overlapping resolved bin; `restate` raises for a finding that
    arrived with no code. A `try` around the whole loop turned the second into
    `f"{csv_name}: {exc}"` on the errors list — a false diagnosis, and a silencing of the one failure
    the codes exist to make loud. The scopes are separate now, and this drives the checker directly
    because reaching it through a spec would need a deliberately broken emitter.
    """
    from just_dna_compiler.compiler import _validate_table_kind
    from just_dna_format.binning import RepeatAlleleRow

    overlapping = [
        RepeatAlleleRow(
            gene="HTT",
            repeat_unit="CAG",
            measure_kind="repeat_count",
            measure_min=6,
            measure_max=30,
            phenotype="normal",
            conclusion="no expansion",
        ),
        RepeatAlleleRow(
            gene="HTT",
            repeat_unit="CAG",
            measure_kind="repeat_count",
            measure_min=20,
            measure_max=40,
            phenotype="full",
            conclusion="penetrant",
        ),
    ]
    errors, warnings = _validate_table_kind("repeat_alleles.csv", RepeatAlleleRow, overlapping)
    assert errors and all(e.startswith("repeat_alleles.csv: ") for e in errors)
    # The refusal is the bin overlap, and nothing about a warning code leaked into it.
    assert not any("VALID_WARNING_CODES" in e or "restate" in e for e in errors)
    # And whatever warnings a bin table does produce still arrive coded.
    assert all(isinstance(w, CodedWarning) for w in warnings)


def test_a_code_that_is_not_published_cannot_be_built() -> None:
    """The vocabulary is closed at the point of construction, not only at the manifest boundary."""
    with pytest.raises(ValueError, match="is not a warning code"):
        CodedWarning("a_code_nobody_declared", "…")


# ── end to end, over the real reference corpus ───────────────────────────────────────────────────


def _every_example() -> list[Path]:
    return sorted(p for p in _EXAMPLES.iterdir() if (p / "module_spec.yaml").is_file())


@pytest.mark.parametrize("spec", _every_example(), ids=lambda p: p.name)
def test_the_channel_classifies_on_every_reference_example(spec: Path, tmp_path: Path) -> None:
    """The half a source walk cannot reach: a message that lost its code on the way through.

    The static guard proves every *site* names a code. This proves every *message that arrives* still
    carries one, over the whole corpus and both entry points — which is what catches a new f-string
    rewrap, an extend from a tier nobody thought about, or a seed read back off a pydantic model that
    flattened the subclass away.

    Every expectation is computed from the run rather than written down: the corpus changes, and a
    hard-coded warning count here would be a number read off a data dump.
    """
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    published = result.manifest.compilation

    assert list(published.warnings) == list(result.warnings)
    assert sum(published.warnings_summary.values()) == len(published.warnings)
    assert set(published.carried) <= set(published.warnings)
    assert set(published.warnings_summary) <= VALID_WARNING_CODES
    # Nothing in `carried` is a code the vocabulary calls actionable, and vice versa — the two lists
    # partition the channel rather than overlapping it.
    actionable = [w for w in published.warnings if w not in set(published.carried)]
    assert len(actionable) + len(published.carried) == len(published.warnings)

    pre_flight = validate_spec(spec)
    assert sum(pre_flight.warnings_summary.values()) == len(pre_flight.warnings)
    assert set(pre_flight.carried) <= set(pre_flight.warnings)


def test_the_published_warning_text_is_unchanged_by_the_codes(tmp_path: Path) -> None:
    """`@warning-text-is-api`: a consumer grepping a phrase must see exactly what it saw before.

    Read off a real compile and compared against the phrases the catalogue publishes, rather than
    against a stored copy of the prose — the point is that the *text* still reaches the channel, not
    that some particular sentence was preserved verbatim in a fixture.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text(
        "rsid,genotype,conclusion,gene,state\nrs1801133,C/C,a conclusion,MTHFR,neutral\n"
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs1801133,12345678\n")
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    unclosed = [w for w in result.warnings if UNCLOSED_PHRASE in w]
    assert len(unclosed) == 1, result.warnings
    # The exact string reaches the published manifest, and its code says which finding it is.
    assert unclosed[0] in result.manifest.compilation.warnings
    assert result.manifest.compilation.warnings_summary.get("module_not_closed") == 1
    assert unclosed[0] not in result.manifest.compilation.carried, "an author can run `close`"


def test_a_failed_compile_publishes_the_same_classified_channel_as_a_successful_one(
    tmp_path: Path,
) -> None:
    """The failure path seeds from the pre-flight, and it must not arrive unclassified.

    `compile_module` returns early on an invalid spec, carrying the pre-flight's warnings. Reading
    them off the *model* rather than off the classified list would hand `classify` plain strings — the
    exact shape pydantic's coercion creates and the reason the internal entry point exists.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs1801133,C/C,risk,\n")
    (spec / "notes.csv").write_text("a stray near-miss file\n")
    result = compile_module(spec, tmp_path / "out")
    assert not result.success and result.errors
    assert sum(result.warnings_summary.values()) == len(result.warnings)


def test_closing_a_module_carries_the_classified_channel_too(tmp_path: Path) -> None:
    """`ClosureResult` is the third result type on this seam and the one easiest to forget.

    It filters the pre-flight's own reminder to run this very command, which is a filter over the
    findings list rather than over the model's copy — the same handoff the compile path needs.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs1801133,C/C,risk,\n")
    refused = close_module(spec)
    assert not refused.closed
    assert sum(refused.warnings_summary.values()) == len(refused.warnings)
    assert not [w for w in refused.warnings if UNCLOSED_PHRASE in w]


# ── the suppression record (RM124 × RM131) ───────────────────────────────────────────────────────


def test_a_suppression_is_reported_once_per_reason_with_a_count(tmp_path: Path) -> None:
    """A `suppress` leaves no trace in the build product, so it gets one aggregated line.

    Aggregated by **reason** and not per row, which is what `reason` being a required column buys: a
    module suppressing many rows for one cause produces one sentence saying how many. The counts are
    computed from the overlay this test writes rather than written down.
    """
    reasons = {"the source lists a retired locus": 3, "a duplicate ClinVar submission": 1}
    rows = [
        ResolutionRow(variant_key=f"rs{i}", locus_index=0, chrom="6", start=i, source="cache")
        for i in range(1, sum(reasons.values()) + 1)
    ]
    overlay_rows: list[dict[str, str]] = []
    subject = 1
    for reason, count in reasons.items():
        for _ in range(count):
            overlay_rows.append(
                {
                    "table": "resolution.csv",
                    "subject": f"rs{subject}",
                    "member": "0",
                    "operation": "suppress",
                    "reason": reason,
                }
            )
            subject += 1

    from just_dna_format.overrides import OverrideRow

    overlay = [OverrideRow.model_validate(r) for r in overlay_rows]
    after, errors, warnings = apply_overrides("resolution.csv", rows, overlay)
    assert errors == []
    assert after == [], "every row named was suppressed"

    lines = [w for w in warnings if SUPPRESSED_PHRASE in w]
    assert len(lines) == len(reasons), "one line per reason, never one per row"
    for reason, count in reasons.items():
        matching = [w for w in lines if w.endswith(reason)]
        assert len(matching) == 1 and f" {count} " in matching[0]
    assert {w.code for w in lines} == {"overlay_rows_suppressed"}
    assert not any(w.carried for w in lines), "the author owns the overlay and can delete the row"


def test_a_suppression_record_survives_the_compile_reverse_compile_lap(tmp_path: Path) -> None:
    """The lap-stability property, proved against the real compile path rather than argued.

    After `reverse_module` the derived table is already post-overlay, so the suppress matches nothing
    on the second lap. A record counted over the rows *removed* would say a number on lap 1 and
    vanish on lap 2, moving a published manifest field between a module and its own round trip. This
    one is counted over the overlay, so both laps publish the identical line.
    """
    from just_dna_compiler.compiler import reverse_module

    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,genotype,state,conclusion\nrs1801133,1,11796321,G,A/A,risk,a conclusion\n"
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs1801133,12345678\n")
    (spec / "resolution.csv").write_text(
        "variant_key,locus_index,rsid,chrom,start,ref,alts,source,genome_build\n"
        "rs1801133,0,rs1801133,1,11796321,G,A,manual,GRCh38\n"
        "rs1801133,1,rs1801133,1,11796322,G,A,manual,GRCh38\n"
    )
    (spec / "overrides.csv").write_text(
        "table,subject,member,field,operation,value,reason\n"
        "resolution.csv,rs1801133,1,,suppress,,the second locus is a mapping artefact\n"
    )
    first = compile_module(spec, tmp_path / "out1")
    assert first.success, first.errors
    suppressed = [w for w in first.manifest.compilation.warnings if SUPPRESSED_PHRASE in w]
    assert len(suppressed) == 1, first.manifest.compilation.warnings

    back = tmp_path / "back"
    reverse_module(tmp_path / "out1", back)
    (back / "overrides.csv").write_text((spec / "overrides.csv").read_text())
    second = compile_module(back, tmp_path / "out2")
    assert second.success, second.errors
    again = [w for w in second.manifest.compilation.warnings if SUPPRESSED_PHRASE in w]
    assert again == suppressed, "a lap must publish the line the previous lap published"


# ── the RM126 seam ───────────────────────────────────────────────────────────────────────────────


def _output(name: str, warnings: list[str], carried: list[str]) -> ModuleOutput:
    return ModuleOutput(
        name=name,
        manifest={
            "compilation": {
                "compiler_version": "just-dna-compiler 0.7.0",
                "warnings": warnings,
                "carried": carried,
            },
            "artifact": {"digest": "sha256:same"},
            "content_signature": "sha256:same",
        },
        parquet_schemas={},
    )


def test_the_sweep_splits_a_new_warning_by_whether_an_author_can_clear_it() -> None:
    """RM126's second consumer for the split — the seam its own comment said would land here.

    A carried finding appearing is usually this repository saying more about a limit it always had; an
    actionable one appearing is work arriving at somebody's door. The `warnings` axis still fires on
    any movement, deliberately: narrowing it would change what a published axis means, and every
    record already written claims the wider reading.
    """
    before = _output("m", ["kept"], [])
    after = _output("m", ["kept", "a tier limit", "a thing to fix"], ["a tier limit"])
    delta = compare_module(before, after)
    assert delta.axes["warnings"] is True
    assert delta.warnings_added == ("a thing to fix", "a tier limit")
    assert delta.carried_added == ("a tier limit",)
    assert delta.actionable_added == ("a thing to fix",)
    assert set(delta.carried_added) | set(delta.actionable_added) == set(delta.warnings_added)


def test_a_manifest_with_no_carried_field_reports_every_addition_as_actionable() -> None:
    """A pre-0.7 manifest said nothing about actionability, and the safe reading is the loud one.

    Calling an unrecorded finding *carried* would tell a reader that something they could fix is
    unfixable. The other direction only over-reports, which is what a sweep is for.
    """
    before = ModuleOutput(name="m", manifest={"compilation": {"warnings": []}}, parquet_schemas={})
    after = ModuleOutput(name="m", manifest={"compilation": {"warnings": ["something"]}}, parquet_schemas={})
    delta = compare_module(before, after)
    assert delta.carried_added == ()
    assert delta.actionable_added == ("something",)


# ── the published field, read back ───────────────────────────────────────────────────────────────


def test_the_two_derived_manifest_fields_are_routed_to_the_warnings_axis() -> None:
    """They move exactly when `compilation.warnings` moves, so counting them is a false positive.

    A release that reworded one message would otherwise fire `manifest_fields` three times over on
    every module in a catalogue, which is the failure `EXCLUDED_MANIFEST_FIELDS` exists to prevent.
    """
    from just_dna_format.release_records import EXCLUDED_MANIFEST_FIELDS

    for path in ("compilation.carried", "compilation.warnings_summary"):
        assert "routed" in EXCLUDED_MANIFEST_FIELDS[path].lower()
        assert "warnings" in EXCLUDED_MANIFEST_FIELDS[path]


def test_a_stored_manifest_reads_its_channel_back_without_reclassifying_it(tmp_path: Path) -> None:
    """A published manifest holds plain JSON strings, and reading one must not try to code them.

    This is why the derivation sits on the write side rather than in a `Compilation` validator: the
    same model is how a consumer loads a stored artifact, and a validator there would either raise on
    every published manifest or silently rewrite what the consumer holds.
    """
    from just_dna_format.manifest import read_manifest

    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs1801133,C/C,risk,a conclusion\n")
    (spec / "studies.csv").write_text("rsid,pmid\nrs1801133,12345678\n")
    out = tmp_path / "out"
    written = compile_module(spec, out)
    assert written.success, written.errors

    reloaded = read_manifest(out / "manifest.json")
    assert reloaded.compilation.warnings == written.manifest.compilation.warnings
    assert reloaded.compilation.carried == written.manifest.compilation.carried
    assert reloaded.compilation.warnings_summary == written.manifest.compilation.warnings_summary
    assert all(type(w) is str for w in reloaded.compilation.warnings)


def test_the_summary_keys_accept_the_other_separator_and_store_the_declared_one() -> None:
    """The third part of the vocabulary idiom, on a field whose vocabulary binds a mapping's KEYS.

    `check_vocab` is RETURNED, not merely called, so `module-not-closed` lands as `module_not_closed`
    rather than surviving as a second spelling of one code inside a published field.
    """
    from just_dna_format.manifest import Compilation

    block = Compilation(warnings_summary={"module-not-closed": 2, "module_not_closed": 1})
    assert block.warnings_summary == {"module_not_closed": 3}, "two spellings are one count"
    with pytest.raises(ValueError, match="must be one of"):
        Compilation(warnings_summary={"not_a_code": 1})


def test_a_binning_table_finding_keeps_its_own_code_through_the_table_prefix(
    tmp_path: Path,
) -> None:
    """The schema tier builds it, the compiler prefixes the table name, and the code survives both.

    The three `validate_bins` findings are not one kind — an inferred tiling, a contradicted
    declaration and a coverage gap have three different remedies — so a prefix that flattened them
    into one bucket would be the summary lying about what it counted.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "repeat_alleles.csv").write_text(
        "gene,repeat_unit,measure_kind,measure_min,measure_max,phenotype,conclusion\n"
        "HTT,CAG,repeat_count,6,26,normal,no expansion\n"
        "HTT,CAG,repeat_count,40,,full,fully penetrant\n"
    )
    result = validate_spec(spec)
    gaps = [w for w in result.warnings if "coverage gap" in w]
    assert gaps and all(w.startswith("repeat_alleles.csv: ") for w in gaps)
    assert result.warnings_summary["bin_coverage_gap"] == len(gaps)


def test_the_channel_survives_a_table_whose_findings_two_tiers_both_report(tmp_path: Path) -> None:
    """Both passes reach the same sentence, the existing dedup collapses it, and the count is 1.

    Re-running a check on both sides is the normal case here — `validate_spec` runs inside
    `compile_module` — and the summary must count the published line rather than the emissions behind
    it, or a consumer reading `sum(values) == len(warnings)` would find it false.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion\n"
        "rs2469808710,2,120926480,A,<DEL>,A/A,risk,a lengthless deletion\n"
        # A second row that survives: emptying the table is a refusal in both modes, and this test is
        # about the surviving warning rather than about that error.
        "rs1801133,1,11796321,G,A,A/A,risk,a conclusion\n"
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs2469808710,12345678\n")
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    published = result.manifest.compilation
    dropped = [w for w in published.warnings if "DROPPED from the compiled artifact" in w]
    assert len(dropped) == 1, "the pre-flight and the compile emit one sentence, deduped to one line"
    assert published.warnings_summary["symbolic_allele_unusable"] == 1
    assert sum(published.warnings_summary.values()) == len(published.warnings)


def test_no_two_codes_share_an_identical_message_across_the_corpus(tmp_path: Path) -> None:
    """De-duplication is by message, so one sentence under two codes would be order-dependent.

    Two emissions of the identical text under different codes would collapse to one line and the
    summary would then depend on which side ran first — a published field decided by evaluation
    order. Checked over every message the whole reference corpus actually produces.
    """
    by_message: dict[str, set[str]] = {}
    for spec in _every_example():
        # The internal entry point, because it hands back the classified list — the public one's
        # `warnings` has been through pydantic and is prose again, which is the very trap below.
        _result, findings = _validate_spec(spec)
        for warning in findings:
            by_message.setdefault(str(warning), set()).add(warning.code)
    assert by_message, "the corpus must produce findings for this to mean anything"
    ambiguous = {message: codes for message, codes in by_message.items() if len(codes) > 1}
    assert ambiguous == {}


def test_the_catalogue_in_the_reference_lists_every_published_code() -> None:
    """The doc a consumer greps must name the whole vocabulary, and it rots silently otherwise.

    An equality over the walked set, not a floor: a doc listing most of the codes is the shape that
    sends a reader looking for the one it omits. COMPILER.md is where the warning-text catalogue
    already lives, so the codes join it rather than starting a second home.
    """
    catalogue = (_REPO / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    listed = {code for code in VALID_WARNING_CODES if f"`{code}`" in catalogue}
    assert listed == VALID_WARNING_CODES, sorted(VALID_WARNING_CODES - listed)


def test_the_reference_marks_which_codes_are_carried() -> None:
    """The other half of the catalogue: which findings an author cannot clear.

    Without it the doc publishes a vocabulary and withholds the one thing the split exists for.
    """
    catalogue = (_REPO / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    start = catalogue.index("**Carried findings**")
    section = catalogue[start : catalogue.index("**Every published code**", start)]
    marked = {code for code in VALID_WARNING_CODES if f"`{code}`" in section}
    assert marked == CARRIED_WARNING_CODES


def test_a_warning_list_read_off_a_result_model_is_plain_prose(tmp_path: Path) -> None:
    """Stated as a test because it is the trap the whole handoff exists around.

    Pydantic flattens the subclass into `list[str]`, which is right for the published surface and
    fatal for a caller that keeps building on it: re-classifying a model's own warnings **withholds**
    — an empty pair, because prose gives nothing to classify — so a caller that seeded from there
    would publish an unclassified channel and no error would say so. That is the whole reason
    `compile_module` and `close_module` take the list beside the result instead, and why this is
    pinned rather than left as a comment.

    Withholding rather than raising is deliberate and is the same decision that keeps
    `CompilationResult(warnings=["..."])` legal for a 0.6 consumer under Principle 3.
    """
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    (spec / "variants.csv").write_text("rsid,genotype,state,conclusion\nrs1801133,C/C,risk,a conclusion\n")
    (spec / "studies.csv").write_text("rsid,pmid\nrs1801133,12345678\n")
    result = validate_spec(spec)
    assert result.warnings, "the fixture must produce at least one finding"
    assert all(type(w) is str for w in result.warnings)
    assert classify(result.warnings) == ([], {}), "prose classifies to nothing, and says so"
    # …and the derived halves are on the model precisely so nobody has to re-derive them.
    assert sum(result.warnings_summary.values()) == len(result.warnings)

    # The one case that cannot come from a legitimate caller: a channel part classified. Nothing in
    # the repository produces it, so it raises rather than withholding.
    with pytest.raises(ValueError, match="part classified"):
        classify([CodedWarning("module_not_closed", "coded"), "bare"])


def test_a_csv_round_trip_of_the_summary_keeps_it_readable_by_a_consumer(tmp_path: Path) -> None:
    """A summary is a mapping a consumer will flatten; nothing in the keys needs escaping."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerows(sorted((code, 1) for code in VALID_WARNING_CODES))
    parsed = {row[0] for row in csv.reader(io.StringIO(buffer.getvalue())) if row}
    assert parsed == VALID_WARNING_CODES
