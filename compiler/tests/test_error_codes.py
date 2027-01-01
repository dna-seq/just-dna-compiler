"""RM378 — every error carries a code, and `errors_summary` counts them.

`errors` on `ValidationResult`, `CompilationResult` and `ClosureResult` stayed prose when RM131 coded
the warnings, so a consumer grading a spec told one refusal from another by its wording (S129, S213).
Each error is now a `CodedError` (or a `CodedWarning` that `strict` raised, keeping its warning code),
and `errors_summary` beside `warnings_summary` counts the channel by code — whole, or empty, never
partial. The messages are unchanged.

The guards here are RM131's, on the other channel:

* a walk over the source finds no error built without a code, as an **equality** (an empty list of
  uncoded sites), never a floor;
* the codes the source names equal the published set, and the error and warning sets share no member;
* every code is reached by a test below, as an equality between the reached set and the vocabulary;
* plain strings passed by an outside caller still build a result, with an empty summary.
"""

import ast
import copy
import csv
import os
import pickle
import re
import shutil
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.cli import app
from just_dna_compiler.compiler import (
    BUILD_AGREEMENT_CHECK,
    close_module,
    compile_module,
    reverse_module,
    validate_spec,
)
from just_dna_compiler.compiler.allele_checks import _emptied_table_errors
from just_dna_compiler.compiler.catalog_scores import _check_scores
from just_dna_compiler.compiler.fact_checks import _check_frequency_arithmetic
from just_dna_compiler.compiler.load import (
    SpecError,
    _load_yaml,
    load_authored_table,
    load_csv_rows,
    load_spec,
)
from just_dna_compiler.compiler.manifest import (
    _check_license_gate,
    ancillary_errors,
    build_disagreement_error,
)
from just_dna_compiler.compiler.meta import meta_scale_errors
from just_dna_compiler.compiler.resolution_step import unplaced_refusal
from just_dna_compiler.compiler.scoring import _check_scoring
from just_dna_compiler.compiler.sv_extent_checks import check_sv_extents
from just_dna_compiler.compiler.table_checks import _cross_validate_open_positions, _validate_table_kind
from just_dna_compiler.compiler.tables import _locate_sidecar, _reference_group_errors
from just_dna_compiler.compiler.variant_checks import (
    _check_build_coordinates,
    _check_variant_contigs,
    _CoordinateTable,
    _cross_validate_variants,
)
from just_dna_compiler.compiler.vrs_checks import _verify_vrs_ids
from just_dna_compiler.draft import DraftError, append_partial_rows, append_rows
from just_dna_compiler.ladder import LadderFinding, route
from just_dna_compiler.models import ClosureResult, CompilationResult, ValidationResult
from just_dna_compiler.resolution import withdrawn_key_refusals
from just_dna_format.binning import CopyNumberRow
from just_dna_format.findings import CodedError, CodedRefusal, CodedWarning, error_code, restate_error
from just_dna_format.frequency import FrequencyRow
from just_dna_format.manifest import Verification, VerificationRecord
from just_dna_format.meta import MetaRow
from just_dna_format.overrides import OverrideRow, apply_overrides, overlay_coherence_errors
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow
from just_dna_format.pgx import HaplotypeOpenPositionRow, HaplotypeRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.sources import SourceRow
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.sv_extents import SvExtentRow
from just_dna_format.vocab import RETIRED_ERROR_CODES, VALID_ERROR_CODES, VALID_WARNING_CODES
from typer.testing import CliRunner

_REPO = Path(__file__).resolve().parents[2]
_EXAMPLES = _REPO / "reference_examples"
_SOURCE_ROOTS = (
    _REPO / "schema" / "src" / "just_dna_format",
    _REPO / "compiler" / "src" / "just_dna_compiler",
    _REPO / "enricher" / "src" / "just_dna_enricher",
)
#: The names that build a coded error-channel sentence: the two classes, and the two restating routes.
_CODED_CALLS = frozenset({"CodedError", "CodedWarning", "restate_error", "restate"})
_YAML = (
    "schema_version: '1.0'\n"
    "module:\n  name: codes\n  title: Codes\n  description: d\n  report_title: Codes\n"
    "genome_build: GRCh38\n"
)


# ── the registry: every error site names a code ────────────────────────────────────────────────────


def _is_error_name(name: str) -> bool:
    return "error" in name or "refus" in name


def _receiver(node: ast.AST) -> bool:
    """A local or an attribute that collects refusals: `errors`, `all_errors`, `out.errors`, `refusals`."""
    if isinstance(node, ast.Name):
        return _is_error_name(node.id)
    return isinstance(node, ast.Attribute) and _is_error_name(node.attr)


#: The tiers whose errors reach the three result types. The enricher's own `errors` lists feed its own
#: reports (`EnrichmentResult`, a builder's refusal), not this channel.
_ERROR_ROOTS = _SOURCE_ROOTS[:2]


def _participating_modules() -> list[Path]:
    """Modules that build into the error channel, i.e. the ones naming a coded class or route.

    Derived as `test_warning_codes._participating_modules` is: a module cannot put a coded sentence into
    the channel without naming `CodedError`, `CodedRefusal`, `restate_error`, or `CodedWarning` (a
    strict-raised warning keeps its own code), so this is the set of emitters. A helper living in a
    module outside it is what `test_no_error_producer_lives_outside_the_walked_modules` catches.
    """
    found = []
    for root in _ERROR_ROOTS:
        for path in sorted(root.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if any(name in text for name in ("CodedError", "CodedRefusal", "restate_error", "CodedWarning")):
                found.append(path)
    return found


def _callees(node: ast.AST) -> set[str]:
    """The functions whose RESULT is this expression's sentences — never a call nested inside an f-string.

    `errors.append(f"{label}: … ({_examples(found)})")` puts one sentence in the channel, and
    `_examples` builds a fragment of it, not a sentence of its own: walking every nested call would make
    each fragment helper a producer and report its returned fragment as an uncoded refusal. So only a
    call that is the value, a member of a collection value, a comprehension's source, or either side
    of a list concatenation counts.
    """
    if isinstance(node, ast.Call):
        func = node.func
        name = (
            func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
        )
        if name in {"list", "tuple", "sorted"} and node.args:
            return _callees(node.args[0])
        return {name} if name is not None else set()
    if isinstance(node, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
        return _callees(node.elt) | {n for g in node.generators for n in _callees(g.iter)}
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return {n for e in node.elts for n in _callees(e.value if isinstance(e, ast.Starred) else e)}
    if isinstance(node, ast.BinOp):
        return _callees(node.left) | _callees(node.right)
    if isinstance(node, ast.IfExp):
        return _callees(node.body) | _callees(node.orelse)
    if isinstance(node, ast.BoolOp):
        return {n for value in node.values for n in _callees(value)}
    return set()


def _trees() -> dict[Path, ast.Module]:
    return {path: ast.parse(path.read_text(encoding="utf-8")) for path in _participating_modules()}


def _error_slots(trees: dict[Path, ast.Module]) -> dict[str, int]:
    """For a function returning a tuple, which slot is the error list, read off every unpack of it.

    `rows, errors, warnings = load_csv_rows(...)` says slot 1. Kept only where every unpack agrees.
    """
    agreed: dict[str, set[int]] = {}
    for tree in trees.values():
        aliases = {
            alias.asname: alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for alias in node.names
            if alias.asname
        }
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)):
                continue
            for target in node.targets:
                if not isinstance(target, ast.Tuple):
                    continue
                func = node.value.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
                if name is None:
                    continue
                name = aliases.get(name, name)
                for index, element in enumerate(target.elts):
                    if isinstance(element, ast.Name) and _is_error_name(element.id):
                        agreed.setdefault(name, set()).add(index)
    return {name: next(iter(slots)) for name, slots in agreed.items() if len(slots) == 1}


def _producers(
    trees: dict[Path, ast.Module], slots: dict[str, int], defining: dict[Path, ast.Module] | None = None
) -> dict[str, list[Path]]:
    """`{function: [modules defining it]}` for every function whose result reaches an error receiver,
    closed over the returns of those already found.

    Seeded, in `trees`, from what is appended, extended or assigned into a refusal-named target, from a
    tuple unpack naming one, and from an `errors=`/`refusals=` keyword. Definitions are looked up in
    `defining` (default: `trees` itself), which is how the guard below sees a helper that lives in a
    module the participating set does not reach.
    """
    seeds: set[str] = set(slots)
    for tree in trees.values():
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"append", "extend", "insert"}
                and _receiver(node.func.value)
                and node.args
            ):
                seeds |= _callees(node.args[-1])
            elif (
                isinstance(node, (ast.Assign, ast.AnnAssign))
                and node.value is not None
                and any(
                    isinstance(target, ast.Name) and _is_error_name(target.id) for target in _targets(node)
                )
                or isinstance(node, ast.keyword)
                and node.arg in {"errors", "refusals"}
            ):
                seeds |= _callees(node.value)
    defined: dict[str, list[tuple[Path, ast.FunctionDef]]] = {}
    for path, tree in (defining or trees).items():
        for function in ast.walk(tree):
            if isinstance(function, ast.FunctionDef):
                defined.setdefault(function.name, []).append((path, function))
    producers = seeds & set(defined)
    while True:
        grown = set(producers)
        for name in producers:
            for _path, function in defined[name]:
                for statement in ast.walk(function):
                    if isinstance(statement, ast.Return) and statement.value is not None:
                        for returned in _returned(statement.value, slots.get(name)):
                            grown |= _callees(returned) & set(defined)
        if grown == producers:
            return {name: [path for path, _function in defined[name]] for name in sorted(producers)}
        producers = grown


def _targets(node: ast.Assign | ast.AnnAssign) -> list[ast.expr]:
    return node.targets if isinstance(node, ast.Assign) else [node.target]


def _returned(value: ast.expr, slot: int | None) -> list[ast.expr]:
    """What a return puts into the error channel: the whole value, or for a tuple its error slot only."""
    if not isinstance(value, ast.Tuple):
        return [value]
    return [value.elts[slot]] if slot is not None and slot < len(value.elts) else []


def _binding(function: ast.FunctionDef, node: ast.AST, *, before: int) -> ast.AST:
    """`node`, or the nearest assignment to it in effect at line `before` (`msg = …; return [msg]`)."""
    if not isinstance(node, ast.Name):
        return node
    candidates = [
        candidate.value
        for candidate in ast.walk(function)
        if isinstance(candidate, (ast.Assign, ast.AnnAssign))
        and candidate.value is not None
        and candidate.lineno <= before
        and any(isinstance(target, ast.Name) and target.id == node.id for target in _targets(candidate))
    ]
    return max(candidates, key=lambda value: value.lineno, default=node)


def _elements(value: ast.AST) -> Iterator[ast.AST]:
    """The sentences a collection expression contributes: a list's members, a comprehension's element."""
    if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
        for element in value.elts:
            yield element.value if isinstance(element, ast.Starred) else element
    elif isinstance(value, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
        yield value.elt
    elif isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
        yield from _elements(value.left)
        yield from _elements(value.right)


def _coded(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id in _CODED_CALLS) or (
        isinstance(func, ast.Attribute) and func.attr == "restated"
    )


def _string_shaped(node: ast.AST) -> bool:
    """A sentence built here and not wrapped: an f-string, a literal, a concatenation, `str(...)`."""
    if isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str)):
        return True
    if isinstance(node, ast.BinOp):
        return _string_shaped(node.left) or _string_shaped(node.right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "str":
        return True
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"format", "join"}
    )


def _error_sites() -> list[tuple[Path, int, str, bool]]:
    """`(module, line, text, coded)` for every sentence put into the error channel, by four shapes.

    An append onto a refusal-named target; an extend with a literal collection; an `errors=` keyword
    with one; and a producer's return (its slot, for a tuple), which reaches a helper that builds the
    sentence into a returned list or returns one alone (`_extension_error`, `build_disagreement_error`).
    A site passing a name or a call through carries what that expression carries: the producer's own
    returns are walked, and the name is resolved to its nearest binding.
    """
    trees = _trees()
    slots = _error_slots(trees)
    producers = _producers(trees, slots)
    sites: list[tuple[Path, int, str, bool]] = []

    def judge(path: Path, function: ast.FunctionDef, node: ast.AST, line: int) -> None:
        resolved = _binding(function, node, before=line)
        if _coded(resolved) or _string_shaped(resolved):
            sites.append((path, line, ast.unparse(resolved), _coded(resolved)))

    for path, tree in trees.items():
        for function in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and _receiver(node.func.value)
                    and node.args
                ):
                    if node.func.attr in {"append", "insert"}:
                        judge(path, function, node.args[-1], node.lineno)
                    elif node.func.attr == "extend":
                        for element in _elements(node.args[0]):
                            judge(path, function, element, node.lineno)
                elif isinstance(node, ast.keyword) and node.arg in {"errors", "refusals"}:
                    for element in _elements(node.value):
                        judge(path, function, element, node.value.lineno)
                elif function.name in producers and isinstance(node, ast.Return) and node.value is not None:
                    for returned in _returned(node.value, slots.get(function.name)):
                        members = list(_elements(returned))
                        for element in members or [returned]:
                            judge(path, function, element, node.lineno)
    return sites


def _named_codes() -> dict[str, list[str]]:
    """`{code: [module:line]}` for every `CodedError(...)`/`CodedRefusal(...)` naming a literal code."""
    found: dict[str, list[str]] = {}
    for root in _SOURCE_ROOTS:
        for path in sorted(root.rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id in {"CodedError", "CodedRefusal"}
                    and node.args
                ):
                    first = node.args[0]
                    if isinstance(first, ast.Constant) and isinstance(first.value, str):
                        found.setdefault(first.value, []).append(f"{path.name}:{node.lineno}")
    return found


def test_the_walk_finds_the_error_surface_it_claims_to() -> None:
    """The premise of the equality below, which is worthless over an empty walk. Floors on the
    INSTRUMENT only: both tiers that refuse are reached, and the producer closure finds the helpers an
    append walk cannot see (a returned list, a returned lone sentence)."""
    sites = _error_sites()
    assert sum(coded for *_rest, coded in sites) > 80
    tiers = {root.name for root in _SOURCE_ROOTS for path, *_rest in sites if root in path.parents}
    assert {"just_dna_format", "just_dna_compiler"} <= tiers
    trees = _trees()
    producers = _producers(trees, _error_slots(trees))
    assert {
        "_class_errors",
        "_emptied_table_errors",
        "_check_license_gate",
        "_extension_error",
        "build_disagreement_error",
        "meta_scale_errors",
        "unplaced_refusal",
        "withdrawn_key_refusals",
    } <= set(producers)


def test_no_error_producer_lives_outside_the_walked_modules() -> None:
    """Close the walk's one blind spot, as an equality: the offending list is empty.

    The walked set is the modules that name a coded route, so a helper whose result reaches an error
    list but which lives in a module naming none (a new module, a sibling build's) would be walked by
    nobody, and its plain sentence would reach `classify_errors` at run time. So every function whose
    result reaches a receiver in a walked module is looked up across the whole format and compiler
    trees, and each must have a definition inside the walked set.
    """
    walked = _trees()
    everything = {
        path: ast.parse(path.read_text(encoding="utf-8"))
        for root in _ERROR_ROOTS
        for path in sorted(root.rglob("*.py"))
    }
    producers = _producers(walked, _error_slots(walked), defining={**everything, **walked})
    outside = sorted(
        f"{name} ({', '.join(str(path.relative_to(_REPO)) for path in paths)})"
        for name, paths in producers.items()
        if not set(paths) & set(walked)
    )
    assert outside == [], "error producers defined only in modules the walk does not reach"


def test_every_error_site_names_a_code_rather_than_a_bare_message() -> None:
    """The registry guard, as an equality: the list of uncoded sites is empty.

    A plain sentence anywhere in the channel makes `classify_errors` raise (mixed) or withhold
    (uniformly plain), and a `len(...) >= N` here would pass on the day one is added.
    """
    uncoded = [f"{path.name}:{line} {text[:90]}" for path, line, text, coded in _error_sites() if not coded]
    assert uncoded == [], "error sites with no code"


#: Members whose emission site another 0.14 build adds, each with the build that carries it (the pm's
#: read, 2026-12-24). The codes are published here so the table the pm read is whole; the site is never
#: invented on this branch. At the merge the walk names each one, the test below goes red, and the entry
#: comes out in the same commit as its `_REACHES` way.
_SITE_ON_ANOTHER_BRANCH: dict[str, str] = {}


def test_every_error_code_declared_is_a_code_some_site_names() -> None:
    """Both directions: a declared code nothing names is a key a consumer waits for forever."""
    assert set(_named_codes()) == VALID_ERROR_CODES - set(RETIRED_ERROR_CODES) - set(_SITE_ON_ANOTHER_BRANCH)


def test_a_code_whose_site_is_on_another_branch_is_named_by_nothing_here() -> None:
    """The pending entries are published, unretired, named by no site and reached by nothing, and the
    reference's emission-site column says which build adds the site. The day a merge brings the site,
    the walk names the code and this fails until the entry is removed and a reach added."""
    pending = set(_SITE_ON_ANOTHER_BRANCH)
    assert pending <= VALID_ERROR_CODES
    assert not pending & set(RETIRED_ERROR_CODES)
    assert not pending & set(_named_codes())
    assert not pending & set(_REACHES)
    assert _documented_sites(pending) == {
        code: f"({build})" for code, build in _SITE_ON_ANOTHER_BRANCH.items()
    }


def test_the_error_and_warning_vocabularies_share_no_member() -> None:
    """A strict-raised warning keeps its warning code in `errors_summary`, so a key comes from either
    set, and a shared spelling would make one key mean two findings."""
    assert not VALID_ERROR_CODES & VALID_WARNING_CODES
    assert set(RETIRED_ERROR_CODES) <= VALID_ERROR_CODES


# ── the channel ────────────────────────────────────────────────────────────────────────────────────


def test_plain_strings_from_an_outside_caller_build_a_result_with_an_empty_summary() -> None:
    """`errors=["..."]` has been legal since 0.6 (Principle 3); it is withheld on, never refused."""
    for model in (
        ValidationResult(valid=False, errors=["a refusal in a consumer's words"]),
        CompilationResult(success=False, errors=["a refusal in a consumer's words"]),
        ClosureResult(closed=False, errors=["a refusal in a consumer's words"]),
    ):
        assert model.errors == ["a refusal in a consumer's words"]
        assert model.errors_summary == {}


def test_a_part_coded_channel_is_refused_rather_than_summarised_partly() -> None:
    with pytest.raises(ValueError, match="carry no code"):
        ValidationResult(valid=False, errors=[CodedError("row_rejected", "x"), "plain"])


def test_a_supplied_summary_is_checked_against_the_channel() -> None:
    with pytest.raises(ValueError, match="accounts for the whole channel"):
        CompilationResult(success=False, errors=["a", "b"], errors_summary={"row_rejected": 1})
    with pytest.raises(ValueError, match="no vocabulary publishes"):
        CompilationResult(success=False, errors=["a"], errors_summary={"not_a_code": 1})
    rebuilt = CompilationResult(success=False, errors=["a", "b"], errors_summary={"row_rejected": 2})
    assert rebuilt.errors_summary == {"row_rejected": 2}


def test_a_strict_refusal_keeps_its_warning_code() -> None:
    """PT2 § 7: a warning raised to an error by `--strict` keeps its warning code, refusal text and all."""
    finding = LadderFinding(CodedWarning("rsid_ambiguous", "the warning"), refusal="the longer refusal")
    errors, warnings = route([finding], strict=True)
    assert errors == ["the longer refusal"] and warnings == []
    assert [error_code(e) for e in errors] == ["rsid_ambiguous"]
    summary = ValidationResult(valid=False, errors=errors).errors_summary
    assert summary == {"rsid_ambiguous": 1}


def test_a_coded_error_is_a_string_and_survives_copy_and_pickle() -> None:
    made = CodedError("row_rejected", "studies.csv line 2 [pmid]: Field required")
    assert made == "studies.csv line 2 [pmid]: Field required" and isinstance(made, str)
    for again in (copy.deepcopy(made), pickle.loads(pickle.dumps(made))):  # noqa: S301 - our own bytes
        assert isinstance(again, CodedError) and again.code == "row_rejected" and again == made


def test_a_code_that_is_not_published_cannot_be_built() -> None:
    with pytest.raises(ValueError, match="is not an error code"):
        CodedError("rsid_ambiguous", "a warning code is not an error code")


def test_a_reformatted_error_keeps_its_code_and_a_plain_one_is_refused() -> None:
    built = CodedError("rsid_withdrawn", "rs1: dbSNP has WITHDRAWN rs1")
    restated = restate_error(built, f"resolution: {built}")
    assert error_code(restated) == "rsid_withdrawn" and restated == f"resolution: {built}"
    with pytest.raises(ValueError, match="cannot restate an unclassified error"):
        restate_error("plain", "prefix: plain")


def test_a_coded_refusal_is_still_a_value_error() -> None:
    """Every existing `except ValueError` around `validate_bins` and the Catalog terms still catches it."""
    raised = CodedRefusal("bins_overlap", "overlapping bins for key x")
    assert isinstance(raised, ValueError) and str(raised) == "overlapping bins for key x"
    assert raised.error.code == "bins_overlap" and raised.error == "overlapping bins for key x"


# ── every code is reached ─────────────────────────────────────────────────────────────────────────


def _codes(errors: list[str]) -> set[str]:
    named = {error_code(e) for e in errors}
    assert None not in named, f"an uncoded error arrived: {errors}"
    return {code for code in named if code is not None}


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fields = list(dict.fromkeys(name for row in rows for name in row))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _palb2(tmp: Path) -> Path:
    """A copy of `hboc_palb2`, which carries variants, studies, resolution, licensing and frequencies."""
    spec = tmp / "spec"
    shutil.copytree(_EXAMPLES / "hboc_palb2", spec)
    return spec


def _variant(**cells: str) -> VariantRow:
    return VariantRow.model_validate({"genotype": "A/G", "state": "risk", "conclusion": "c", **cells})


def _validated(spec: Path, *, strict: bool = False) -> set[str]:
    result = validate_spec(spec, strict=strict)
    assert result.errors and sum(result.errors_summary.values()) == len(result.errors), result.errors
    return set(result.errors_summary)


def _yaml_file(tmp: Path, text: str) -> Path:
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "module_spec.yaml").write_text(text, encoding="utf-8")
    return tmp / "module_spec.yaml"


def _meta(**cells: str) -> MetaRow:
    return MetaRow.model_validate({"members": "model_terms[model=eye]", **cells})


def _term(**cells: str) -> ModelTermRow:
    return ModelTermRow.model_validate({"model": "eye", "coefficient": "0.5", **cells})


def _locus_term(**cells: str) -> ModelTermRow:
    return _term(rsid="rs12913832", chrom="15", start="28120472", effect_allele="A", **cells)


def _scoring(
    meta: list[MetaRow],
    terms: list[ModelTermRow],
    pgs: list[PgsRow] | None = None,
    refs: list[ScoreReferenceRow] | None = None,
) -> set[str]:
    errors, _ = _check_scoring(meta, terms, pgs or [], refs or [])
    return _codes(errors)


_PGS = {"pgs_id": "PGS000135", "model": "eye"}
_CATALOG = {
    "pgs_id": "PGS000135",
    "source": "pgs_catalog:PGS000135",
    "source_build": "GRCh38",
    "rsid": "rs12913832",
    "chrom": "15",
    "start": "28120472",
    "effect_allele": "A",
    "other_allele": "G",
    "coefficient": "0.5",
}


def _catalog(
    catalog: list[dict[str, str]],
    terms: list[ModelTermRow] | None = None,
    meta: list[MetaRow] | None = None,
    refs: list[ScoreReferenceRow] | None = None,
) -> set[str]:
    built = _check_scores(
        meta or [],
        terms or [],
        [PgsRow.model_validate(_PGS)],
        refs or [],
        [CatalogScoreTermRow.model_validate(row) for row in catalog],
        "GRCh38",
        strict=False,
    )
    return _codes(built.errors)


def _ref(**cells: str) -> ScoreReferenceRow:
    return ScoreReferenceRow.model_validate({"model": "eye", **cells})


def _overlay(**cells: str) -> OverrideRow:
    return OverrideRow.model_validate(
        {"table": "frequencies.csv", "subject": "rs1", "reason": "curator", **cells}
    )


def _frequency(**cells: str) -> FrequencyRow:
    return FrequencyRow.model_validate(
        {"variant_key": "rs1", "population": "global", "dataset": "d", **cells}
    )


def _bins(*spans: tuple[str, str], **cells: str) -> list[str]:
    rows = [
        CopyNumberRow.model_validate(
            {"gene": "CYP2D6", "measure_min": lo, "measure_max": hi, "conclusion": "c", **cells}
        )
        for lo, hi in spans
    ]
    errors, _ = _validate_table_kind("copynumbers.csv", CopyNumberRow, rows)
    return errors


def _reach_species(tmp: Path) -> set[str]:
    spec = _palb2(tmp)
    yaml_path = spec / "module_spec.yaml"
    yaml_path.write_text(yaml_path.read_text().replace("species: 9606", "species: 10090"))
    return _validated(spec)


def _reach_species_without_build(tmp: Path) -> set[str]:
    """RM679: a non-human species with no genome_build stops before any row is read on the human default."""
    spec = _palb2(tmp)
    yaml_path = spec / "module_spec.yaml"
    text = yaml_path.read_text().replace("species: 9606", "species: 9615")
    yaml_path.write_text(
        "".join(line for line in text.splitlines(True) if not line.startswith("genome_build:"))
    )
    return _validated(spec)


def _reach_no_table(tmp: Path) -> set[str]:
    _yaml_file(tmp, _YAML)
    return _validated(tmp)


def _reach_studies_missing(tmp: Path) -> set[str]:
    spec = _palb2(tmp)
    (spec / "studies.csv").unlink()
    return _validated(spec)


def _reach_missing_condition_source(tmp: Path) -> set[str]:
    spec = _palb2(tmp)
    (spec / "condition_facts.csv").write_text(
        "category,status,kind,source\nBreast cancer,unknown,prevalence,Synthetic\n"
    )
    return _validated(spec)


def _reach_table_empty(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "meta.csv").write_text("members\n", encoding="utf-8")
    return _codes(load_authored_table(tmp, "meta.csv")[1])


def _reach_two_copies(tmp: Path) -> set[str]:
    spec = _palb2(tmp)
    shutil.copy(spec / "licensing.csv", spec / "sources.csv")
    return _codes(_locate_sidecar(spec, "sources.csv")[2])


def _reach_extra_cells(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "studies.csv").write_text("pmid\n12345678,extra\n", encoding="utf-8")
    return _codes(load_csv_rows(tmp / "studies.csv", StudyRow, "studies.csv")[1])


def _reach_row_rejected(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "variants.csv").write_text("rsid,genotype\nrs1,A/G\n", encoding="utf-8")
    return _codes(load_csv_rows(tmp / "variants.csv", VariantRow, "variants.csv")[1])


def _reach_unreadable_table(tmp: Path, tail: bytes) -> set[str]:
    path = _palb2(tmp) / "variants.csv"
    path.write_bytes(path.read_bytes() + tail)
    rows, errors, warnings = load_csv_rows(path, VariantRow, path.name)
    assert not rows and not warnings
    return _codes(errors)


@pytest.mark.parametrize("name", ["module_spec.yaml", "variants.csv", "studies.csv"])
def test_not_utf8_names_the_absolute_byte_and_refuses_the_whole_file(tmp_path: Path, name: str) -> None:
    spec = _palb2(tmp_path)
    path = spec / name
    # Cross multiple decoder buffers, with multibyte text, CRLF and a truncated final character.
    prefix = path.read_bytes() + ("# " + "ε" * 9000 + "\r\n").encode()
    path.write_bytes(prefix + b"\xe2\x82")
    message = f"{name} is not UTF-8 (the first byte that does not decode is at offset {len(prefix)})"
    if name == "module_spec.yaml":
        with pytest.raises(SpecError) as raised:
            load_spec(path)
        assert str(raised.value) == message
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert result.errors_summary.get("not_utf8") == 1
        assert message in result.errors
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("header", [True, False])
@pytest.mark.parametrize("encoding", [True, False])
def test_drafts_refuse_unreadable_existing_cells(tmp_path: Path, header: bool, encoding: bool) -> None:
    spec = _palb2(tmp_path)
    path = spec / "variants.csv"
    prefix = b"" if header else path.read_bytes()
    data = prefix + (b"\xff" if encoding else b"x" * (csv.field_size_limit() + 1))
    path.write_bytes(data)
    with pytest.raises(DraftError) as partial:
        append_partial_rows(spec, path.name, [])
    with pytest.raises(DraftError) as complete:
        append_rows(spec, path.name, [])
    assert path.read_bytes() == data
    rows, errors, _ = load_csv_rows(path, VariantRow, path.name)
    assert not rows and _codes(errors) == ({"not_utf8"} if encoding else {"csv_malformed"})
    assert path.name in errors[0]
    if encoding:
        assert f"offset {len(prefix)})" in errors[0]
    else:
        assert "field larger than field limit" in errors[0]
    assert str(partial.value) == str(complete.value) == errors[0]
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert errors[0] in result.errors
        assert result.errors_summary.get("not_utf8" if encoding else "csv_malformed") == 1


def _reach_header_missing(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "studies.csv").write_text("", encoding="utf-8")
    return _codes(load_csv_rows(tmp / "studies.csv", StudyRow, "studies.csv")[1])


def _reach_sentinel(tmp: Path) -> set[str]:
    rows = [
        CopyNumberRow.model_validate({"gene": "CYP2D6", "unresolved": "true", "conclusion": "c"})
        for _ in range(2)
    ]
    return _codes(_validate_table_kind("copynumbers.csv", CopyNumberRow, rows)[0])


def _reach_defining_and_open(tmp: Path) -> set[str]:
    """RM669: one haplotype requires G at rs3758581 and leaves the same position open."""
    defining = HaplotypeRow(haplotype_name="*2", gene="CYP2C19", rsid="rs3758581", allele="G")
    opened = HaplotypeOpenPositionRow(haplotype_name="*2", gene="CYP2C19", rsid="rs3758581", allowed="A,G")
    return _codes(_cross_validate_open_positions([defining], [opened])[0])


def _reach_sv_extent_start(tmp: Path) -> set[str]:
    """RM688: an extent named by rsID alone, its start range far from the variant row's start."""
    variant = _variant(
        rsid="rs1667266283", chrom="2", start="47475521", ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"
    )
    extent = SvExtentRow(rsid="rs1667266283", allele="<DEL:926>", start_min=1, start_max=2)
    return _codes(check_sv_extents([extent], [variant])[0])


def _reach_sv_extent_lone_chrom(tmp: Path) -> set[str]:
    """RM688: an extent named by rsID, its lone `chrom` no chromosome of the variant row."""
    variant = _variant(
        rsid="rs1667266283", chrom="2", start="47475521", ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"
    )
    extent = SvExtentRow(rsid="rs1667266283", chrom="7", allele="<DEL:926>", contained_counts=True)
    return _codes(check_sv_extents([extent], [variant])[0])


def _reach_sv_extent_lone_start(tmp: Path) -> set[str]:
    """RM688: an extent named by rsID, its lone `start` no start of the variant row."""
    variant = _variant(
        rsid="rs1667266283", chrom="2", start="47475521", ref="G", alts="<DEL:926>", genotype="<DEL:926>/G"
    )
    extent = SvExtentRow(rsid="rs1667266283", start=995, allele="<DEL:926>", contained_counts=True)
    return _codes(check_sv_extents([extent], [variant])[0])


def _reach_wording(tmp: Path) -> set[str]:
    first = _variant(rsid="rs1", conclusion_lay="one wording")
    second = _variant(rsid="rs1", conclusion_lay="another wording")
    return _codes(_cross_validate_variants([first, second])[0])


def _reach_vrs_mismatch(tmp: Path) -> set[str]:
    row = ResolutionRow.model_validate(
        {
            "variant_key": "rs118203998",
            "chrom": "16",
            "start": "23603471",
            "ref": "G",
            "alts": "A",
            "vrs_id": "ga4gh:VA.FN6Bzqt2MnYkNlIh6XKJue7SuZorzDh6",
        }
    )
    return _codes(_verify_vrs_ids([row])[0])


def _reach_vrs_incomplete(tmp: Path) -> set[str]:
    row = ResolutionRow.model_validate(
        {"variant_key": "rs118203998", "vrs_id": "ga4gh:VA.FN6Bzqt2MnYkNlIh6XKJue7SuZorzDh6"}
    )
    return _codes(_verify_vrs_ids([row])[0])


def _reach_enricher_missing(tmp: Path) -> set[str]:
    spec = _palb2(tmp)
    (spec / "resolution.csv").unlink()
    reference = tmp / "reference.duckdb"
    reference.write_bytes(b"")
    with pytest.MonkeyPatch.context() as patch, pytest.warns(DeprecationWarning):
        patch.setitem(sys.modules, "just_dna_enricher.resolver", None)
        result = compile_module(spec, tmp / "out", ensembl_cache=reference)
    assert sum(result.errors_summary.values()) == len(result.errors), result.errors
    return set(result.errors_summary)


def _reach_license(tmp: Path) -> set[str]:
    row = SourceRow.model_validate(
        {"source": "clinpgx", "layer": "annotation", "commercial_use": "false", "declared_use": "unstated"}
    )
    return _codes(_check_license_gate([row]))


def _reach_build_disagreement(tmp: Path) -> set[str]:
    record = VerificationRecord(check=BUILD_AGREEMENT_CHECK, subjects=1, findings=1, source="ensembl-grch37")
    built = build_disagreement_error(Verification(checks=[record]))
    assert built is not None
    return _codes([built])


def _reach_provenance_invalid(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "provenance.json").write_text("not a JSON document", encoding="utf-8")
    return _codes(ancillary_errors(tmp))


def _reach_provenance_unreadable(tmp: Path) -> set[str]:
    if os.geteuid() == 0:
        pytest.skip("root reads a file whatever its mode")
    tmp.mkdir()
    (tmp / "provenance.json").write_text("{}", encoding="utf-8")
    (tmp / "provenance.json").chmod(0)
    try:
        return _codes(ancillary_errors(tmp))
    finally:
        (tmp / "provenance.json").chmod(0o644)


def _reach_logo_unreadable(tmp: Path) -> set[str]:
    if os.geteuid() == 0:
        pytest.skip("root reads a file whatever its mode")
    tmp.mkdir()
    (tmp / "logo.png").touch(mode=0)
    return _codes(ancillary_errors(tmp, warnings_out=[]))


def _reach_readme_unreadable(tmp: Path) -> set[str]:
    if os.geteuid() == 0:
        pytest.skip("root reads a file whatever its mode")
    tmp.mkdir()
    (tmp / "README.md").touch(mode=0)
    return _codes(ancillary_errors(tmp))


def _reach_extension(tmp: Path) -> set[str]:
    tmp.mkdir()
    (tmp / "logo.bmp").write_bytes(b"BM")
    return _codes(ancillary_errors(tmp, logo_file=tmp / "logo.bmp"))


def _reach_overlay_spelled_twice(tmp: Path) -> set[str]:
    rows = [_frequency(allele_count="1", allele_number="10")]
    overlay = [
        _overlay(subject="rs1", member="global", operation="update", field="allele_count", value="2"),
        _overlay(subject="RS1", member="global", operation="update", field="allele_count", value="3"),
    ]
    return _codes(apply_overrides("frequencies.csv", rows, overlay)[1])


def _reach_overlay_update_invalid(tmp: Path) -> set[str]:
    rows = [_frequency(allele_count="1", allele_number="10")]
    overlay = [_overlay(member="global", operation="update", field="allele_count", value="many")]
    return _codes(apply_overrides("frequencies.csv", rows, overlay)[1])


def _reach_overlay_insert_invalid(tmp: Path) -> set[str]:
    rows = [_frequency(allele_count="1", allele_number="10")]
    overlay = [
        _overlay(subject="rs2", member="global", operation="insert", field="allele_count", value="many")
    ]
    return _codes(apply_overrides("frequencies.csv", rows, overlay)[1])


def _meta_module(tmp: Path, *rows: dict[str, str]) -> Path:
    spec = tmp / "spec"
    spec.mkdir(parents=True)
    for name in ("module_spec.yaml", "variants.csv", "resolution.csv", "studies.csv"):
        shutil.copy(_EXAMPLES / "hboc_palb2" / name, spec)
    _write_csv(
        spec / "meta.csv", [{"members": "variants[gene=PALB2]", "conclusion": "Listed", **r} for r in rows]
    )
    return spec


def _reach_rule_set(tmp: Path) -> set[str]:
    rule = {"rule_set": "Screen", "rule_rank": "1", "phenotype": "found"}
    return _validated(
        _meta_module(
            tmp, {**rule, "otherwise": "clear"}, {**rule, "members": "variants[state=risk]", "otherwise": "x"}
        )
    )


def _reach_phase_gene(tmp: Path) -> set[str]:
    spec = _meta_module(tmp, {"members": "variants[state=risk]", "min_count": "2", "phase": "trans"})
    path = spec / "variants.csv"
    path.write_text(path.read_text().replace(",PALB2,", ",other,", 1))
    return _validated(spec)


def _reach_phase_contig(tmp: Path) -> set[str]:
    spec = _meta_module(tmp, {"members": "variants[state=risk]", "min_count": "2", "phase": "trans"})
    rows = _read_csv(spec / "resolution.csv")
    rows[0].update(chrom="MT", start="12000")
    _write_csv(spec / "resolution.csv", rows)
    return _validated(spec)


_MULTI = [
    _meta(link="multinomial_logit", phenotype="blue", versus="brown"),
    _meta(link="multinomial_logit", phenotype="brown"),
]


def _panel_codes(tmp: Path, cells: str | None = ",,0.5", groups: str | None = "1,afr,African,1") -> set[str]:
    _yaml_file(tmp, _YAML)
    if groups is not None:
        (tmp / "ancestry_groups.csv").write_text(
            "population_index,population,source_label,n_people\n" + groups + "\n"
        )
    if cells is not None:
        (tmp / "ancestry_markers.csv").write_text(
            "chrom,start,ref,alt,allele_counts,allele_numbers,allele_frequencies\n16,23603657,AC,A,"
            + cells
            + "\n"
        )
    return _validated(tmp)


def _pca_codes(
    tmp: Path, *, loading: str | None = "A", scale: str | None = "2", population: str = "afr"
) -> set[str]:
    """The reference person is invented."""
    tmp.mkdir(parents=True, exist_ok=True)
    if loading is not None:
        (tmp / "ancestry_loadings.csv").write_text(
            f"chrom,start,ref,alt,mean,std,loadings\n16,23603657,AC,{loading},1,1,0.5\n"
        )
    if scale is not None:
        (tmp / "ancestry_axes.csv").write_text(f"axis_index,singular_value\n1,{scale}\n")
    (tmp / "ancestry_people.csv").write_text(f"person_id,population,axis_values\nInvented,{population},1\n")
    return _panel_codes(tmp)


def _reach_partial_source_group(tmp: Path) -> set[str]:
    _panel_codes(tmp, ",,0.5", "1,afr,A,1\n2,ami,B,1")
    (tmp / "ancestry_groups.csv").write_text(
        "population_index,population,source_label,source_group\n1,afr,A,AFRICA\n2,ami,B,\n"
    )
    return _validated(tmp)


#: One way to reach each published error code. The equality test below holds this to the vocabulary,
#: so a new code needs a way here before the suite passes.
_REACHES: dict[str, Callable[[Path], set[str]]] = {
    "spec_dir_missing": lambda tmp: set(validate_spec(tmp / "absent").errors_summary),
    "module_spec_missing": lambda tmp: _codes(_load_yaml(tmp / "module_spec.yaml")[1]),
    "module_spec_malformed": lambda tmp: _codes(_load_yaml(_yaml_file(tmp, "module: [\n"))[1]),
    "module_spec_rejected": lambda tmp: _codes(_load_yaml(_yaml_file(tmp, _YAML + "bogus: 1\n"))[1]),
    "species_disagrees_with_build": _reach_species,
    "species_without_genome_build": _reach_species_without_build,
    "no_recognized_table": _reach_no_table,
    "studies_missing": _reach_studies_missing,
    "table_empty": _reach_table_empty,
    "sidecar_two_copies": _reach_two_copies,
    "table_file_missing": lambda tmp: _codes(load_csv_rows(tmp / "absent.csv", StudyRow, "absent.csv")[1]),
    "table_header_missing": _reach_header_missing,
    "not_utf8": lambda tmp: _reach_unreadable_table(tmp, b"\xff"),
    "csv_malformed": lambda tmp: _reach_unreadable_table(tmp, b"x" * (csv.field_size_limit() + 1)),
    "row_extra_cells": _reach_extra_cells,
    "row_rejected": _reach_row_rejected,
    "duplicate_row_key": lambda tmp: _codes(
        _cross_validate_variants([_variant(rsid="rs1"), _variant(rsid="rs1")])[0]
    ),
    "bin_sentinel_repeated": _reach_sentinel,
    "bins_overlap": lambda tmp: _codes(_bins(("0", "2"), ("1", "3"))),
    "bin_tiling_conflict": lambda tmp: _codes(
        _validate_table_kind(
            "copynumbers.csv",
            CopyNumberRow,
            [
                CopyNumberRow.model_validate(
                    {
                        "gene": "G",
                        "measure_min": "0",
                        "measure_max": "1",
                        "conclusion": "c",
                        "measure_tiling": t,
                    }
                )
                for t in ("quantised", "continuous")
            ],
        )[0]
    ),
    "haplotype_position_defining_and_open": _reach_defining_and_open,
    "variant_position_inconsistent": lambda tmp: _codes(
        _cross_validate_variants(
            [
                _variant(rsid="rs1", chrom="1", start="100"),
                _variant(rsid="rs1", chrom="1", start="200", genotype="G/G"),
            ]
        )[0]
    ),
    "variant_ref_inconsistent": lambda tmp: _codes(
        _cross_validate_variants(
            [
                _variant(rsid="rs1", chrom="1", start="100", ref="A"),
                _variant(rsid="rs1", chrom="1", start="100", ref="C", genotype="G/G"),
            ]
        )[0]
    ),
    "conclusion_wording_conflict": _reach_wording,
    "contig_not_in_build": lambda tmp: _codes(
        _check_variant_contigs([_variant(chrom="30", start="1000", ref="G")], "GRCh38")
    ),
    "coordinate_beyond_contig": lambda tmp: _codes(
        _check_build_coordinates(
            [_CoordinateTable("variants.csv", "GRCh38", True, [_variant(chrom="1", start="999999999")])]
        )
    ),
    "condition_source_missing": _reach_missing_condition_source,
    "ancestry_axes_missing": lambda tmp: _pca_codes(tmp, scale=None),
    "ancestry_axis_not_unit": lambda tmp: _pca_codes(tmp),
    "ancestry_source_group_partial": _reach_partial_source_group,
    "ancestry_loadings_missing": lambda tmp: _pca_codes(tmp, loading=None),
    "ancestry_singular_value_missing": lambda tmp: _pca_codes(tmp, scale=""),
    "ancestry_population_missing": lambda tmp: _pca_codes(tmp, population="absent"),
    "ancestry_alleles_disagree": lambda tmp: _pca_codes(tmp, loading="C"),
    "ancestry_markers_missing": lambda tmp: _panel_codes(tmp, None),
    "ancestry_groups_missing": lambda tmp: _panel_codes(tmp, groups=None),
    "ancestry_index_gap": lambda tmp: _panel_codes(tmp, groups="2,afr,African,1"),
    "ancestry_population_repeated": lambda tmp: _panel_codes(tmp, ",,0|1", "1,afr,A,1\n2,afr,B,1"),
    "ancestry_repeated_position": lambda tmp: _panel_codes(tmp, ",,0.5\n16,23603657,AC,C,,,0.1"),
    "ancestry_site_allele": lambda tmp: _panel_codes(tmp, ",,0.5\n19,44908684,T,t,,,0.5"),
    "ancestry_marker_shape": lambda tmp: _panel_codes(tmp, "1,2,0.5"),
    "ancestry_mixed_shapes": lambda tmp: _panel_codes(tmp, "1,2,\n19,44908684,T,C,,,0.5"),
    "ancestry_list_length": lambda tmp: _panel_codes(tmp, ",,0|1"),
    "ancestry_half_known_count": lambda tmp: _panel_codes(tmp, "1|,2|2,"),
    "ancestry_count_above_number": lambda tmp: _panel_codes(tmp, "3,2,"),
    "ancestry_number_above_people": lambda tmp: _panel_codes(tmp, "0,3,"),
    "sv_extent_start_outside_range": _reach_sv_extent_start,
    "sv_extent_chrom_contradicts_variant": _reach_sv_extent_lone_chrom,
    "sv_extent_start_contradicts_variant": _reach_sv_extent_lone_start,
    "table_emptied_by_drop": lambda tmp: _codes(
        _emptied_table_errors({"variants.csv": [_variant(rsid="rs1")]}, {"variants.csv": {0}})
    ),
    "rsid_withdrawn": lambda tmp: _codes(
        withdrawn_key_refusals(
            ["rs1"],
            {
                "rs1": [
                    ResolutionRow.model_validate(
                        {"variant_key": "rs1", "rsid": "rs1", "rsid_status": "withdrawn"}
                    )
                ]
            },
            "GRCh38",
        )
    ),
    "unresolved_positions": lambda tmp: _codes(
        unplaced_refusal([_variant(rsid="rs1")], None, no_table_reasons=frozenset({"missing"}))
    ),
    "vrs_id_mismatch": _reach_vrs_mismatch,
    "vrs_id_on_incomplete_row": _reach_vrs_incomplete,
    "enricher_not_installed": _reach_enricher_missing,
    "frequency_counts_impossible": lambda tmp: _codes(
        _check_frequency_arithmetic([_frequency(allele_count="5", allele_number="2")])[0]
    ),
    "no_sale_terms_undeclared": _reach_license,
    "genome_build_disagreement": _reach_build_disagreement,
    "provenance_invalid": _reach_provenance_invalid,
    "provenance_unreadable": _reach_provenance_unreadable,
    "logo_unreadable": _reach_logo_unreadable,
    "readme_unreadable": _reach_readme_unreadable,
    "ancillary_extension_unsupported": _reach_extension,
    "overlay_operations_mixed": lambda tmp: _codes(
        overlay_coherence_errors(
            [
                _overlay(member="global", operation="update", field="allele_count", value="2"),
                _overlay(member="global", operation="suppress"),
            ]
        )
    ),
    "overlay_field_stated_twice": _reach_overlay_spelled_twice,
    "overlay_update_invalid": _reach_overlay_update_invalid,
    "overlay_insert_invalid": _reach_overlay_insert_invalid,
    "meta_tier_without_scale": lambda tmp: _codes(
        meta_scale_errors([MetaRow.model_validate({"members": "variants[gene=PALB2]", "tier": "A"})], None)
    ),
    "meta_rule_set_disagrees": _reach_rule_set,
    "meta_phase_needs_one_gene": _reach_phase_gene,
    "meta_phase_impossible_contig": _reach_phase_contig,
    "score_rows_disagree": lambda tmp: _scoring(
        [_meta(link="identity", trait_efo_id="EFO_1"), _meta(link="identity", trait_efo_id="EFO_2")],
        [_locus_term()],
    ),
    "pgs_model_bound_twice": lambda tmp: _scoring(
        [], [], [PgsRow.model_validate(_PGS), PgsRow.model_validate({**_PGS, "pgs_id": "PGS000136"})]
    ),
    "score_identity_outcome_count_invalid": lambda tmp: _scoring(
        [_meta(link="identity", phenotype="a"), _meta(link="identity", phenotype="b")], [_locus_term()]
    ),
    "score_outcome_reference_class_invalid": lambda tmp: _scoring(
        [_meta(link="multinomial_logit", phenotype="blue", versus="brown")], [_locus_term(phenotype="blue")]
    ),
    "score_terms_missing": lambda tmp: _scoring([_meta(link="identity")], []),
    "score_term_zero_coefficient": lambda tmp: _scoring(
        [_meta(link="identity")], [_locus_term(coefficient="0")]
    ),
    "score_identity_term_extra_field": lambda tmp: _scoring(
        [_meta(link="identity")], [_locus_term(phenotype="blue")]
    ),
    "score_term_phenotype_unmatched": lambda tmp: _scoring(_MULTI, [_locus_term(phenotype="green")]),
    "score_term_locus_repeated": lambda tmp: _scoring(
        [_meta(link="identity")],
        [_locus_term(), _term(rsid="rs1", chrom="15", start="28120472", effect_allele="G")],
    ),
    "score_equation_incomplete": lambda tmp: _scoring(_MULTI, [_locus_term(phenotype="blue")]),
    "score_model_undeclared": lambda tmp: _scoring([], [_locus_term()]),
    "score_field_on_bound_model": lambda tmp: _scoring(
        [_meta(link="identity", training_ancestry="EUR")], [], [PgsRow.model_validate(_PGS)]
    ),
    "score_link_not_identity": lambda tmp: _scoring(_MULTI, [], refs=[_ref(statistic="mean", value="1")]),
    "score_auc_phenotype_unmatched": lambda tmp: _scoring(
        _MULTI, [], refs=[_ref(statistic="auc", value="0.5", phenotype="missing")]
    ),
    "score_identity_auc_phenotype": lambda tmp: _scoring(
        [_meta(link="identity")], [], refs=[_ref(statistic="auc", value="0.5", phenotype="blue")]
    ),
    "score_reference_non_autosomal": lambda tmp: _scoring(
        [_meta(link="identity")],
        [_term(rsid="rs1", chrom="X", start="1000", effect_allele="A")],
        refs=[_ref(statistic="mean", value="1")],
    ),
    "catalog_terms_missing": lambda tmp: _catalog([]),
    "catalog_terms_wrong_build": lambda tmp: _catalog([{**_CATALOG, "source_build": "GRCh37"}]),
    "catalog_terms_repeated": lambda tmp: _catalog([_CATALOG, {**_CATALOG, "coefficient": "0.7"}]),
    "score_override_unappliable": lambda tmp: _catalog([_CATALOG], [_term(covariate="constant")]),
    "score_reference_mean_sd_unpaired": lambda tmp: _codes(
        _reference_group_errors([_ref(statistic="mean", value="1")])
    ),
    "score_reference_quantiles_decreasing": lambda tmp: _codes(
        _reference_group_errors(
            [
                _ref(statistic="quantile", level="0.1", value="5"),
                _ref(statistic="quantile", level="0.9", value="1"),
            ]
        )
    ),
    "closure_spec_invalid": lambda tmp: set(close_module(_yaml_file(tmp, _YAML).parent).errors_summary),
}


@pytest.mark.parametrize("code", sorted(_REACHES))
def test_every_error_code_is_reached(code: str, tmp_path: Path) -> None:
    """Each published code, built by the check that owns it — through the public entry point where that
    is cheap, through the check's own function where a whole module would be noise."""
    assert code in _REACHES[code](tmp_path / "case")


def test_every_published_error_code_has_a_reach() -> None:
    """The equality PT2 § 7 asks for: every code is reached by a test, and nothing here is unpublished."""
    assert set(_REACHES) == VALID_ERROR_CODES - set(RETIRED_ERROR_CODES) - set(_SITE_ON_ANOTHER_BRANCH)


# ── where a wrong-build contig is counted (the pm's read, 2026-12-24) ─────────────────────────────


def _with_variant_on(spec: Path, chrom: str) -> None:
    rows = _read_csv(spec / "variants.csv")
    rows.append(
        {**rows[0], "rsid": "", "chrom": chrom, "start": "1000", "ref": "G", "alts": "T", "genotype": "G/T"}
    )
    _write_csv(spec / "variants.csv", rows)


def test_an_authored_contig_another_build_names_is_counted_as_not_in_the_build(tmp_path: Path) -> None:
    """`32` is a dog contig: the row model accepts it, and the module's human build refuses it. A
    consumer looking for a wrong build finds the authored case under the same code as the filled one."""
    spec = _palb2(tmp_path)
    _with_variant_on(spec, "32")
    result = validate_spec(spec)
    assert result.errors_summary == {"contig_not_in_build": 1}, result.errors
    assert "line 18 [chrom]" in result.errors[0]


def test_an_authored_contig_no_build_names_stays_a_rejected_row(tmp_path: Path) -> None:
    spec = _palb2(tmp_path)
    _with_variant_on(spec, "99")
    assert validate_spec(spec).errors_summary == {"row_rejected": 1}


@pytest.mark.parametrize(
    ("chrom", "build", "code"),
    [
        ("GL000209.1", "GRCh38", "contig_not_in_build"),  # a scaffold only GRCh37 names
        ("GL000209.1", "GRCh37", "row_rejected"),  # its own build's scaffold: refused as a scaffold
        ("GL000194.1", "GRCh38", "row_rejected"),  # a scaffold both builds carry settles no build
    ],
)
def test_an_authored_scaffold_is_a_wrong_build_only_when_another_build_alone_names_it(
    chrom: str, build: str, code: str, tmp_path: Path
) -> None:
    """The row model refuses every scaffold in variants.csv, so this refusal arrives as a field error;
    the loader codes it as the wrong build only where `sole_build_naming_contig` names another build."""
    _write_csv(
        tmp_path / "variants.csv",
        [
            {
                "chrom": chrom,
                "start": "1000",
                "ref": "G",
                "genotype": "G/T",
                "state": "risk",
                "conclusion": "c",
            }
        ],
    )
    _rows, errors, _ = load_csv_rows(
        tmp_path / "variants.csv", VariantRow, "variants.csv", genome_build=build
    )
    assert [error_code(e) for e in errors] == [code], errors


#: rs118203998's primary locus is 16:23603471 in `hboc_palb2`'s resolution.csv. A second locus on a
#: GRCh38 alt contig is the shape live REST wrote before RM400 (0.8.1): the dogfood
#: `aggression_anger_snps` line is `rs2261201,rs2261201,HSCHR17_1_CTG5,509430,C,"G,A",GRCh38,1,…`.
_FILLED_RSID = "rs118203998"


def _fill_second_locus(spec: Path, chrom: str) -> None:
    """Append a resolution.csv row placing `_FILLED_RSID` on `chrom` too, beside its primary locus."""
    rows = _read_csv(spec / "resolution.csv")
    primary = next(row for row in rows if row["rsid"] == _FILLED_RSID)
    rows.append(
        {
            **dict.fromkeys(primary, ""),
            "variant_key": _FILLED_RSID,
            "rsid": _FILLED_RSID,
            "chrom": chrom,
            "start": "509430",
            "ref": primary["ref"],
            "alts": primary["alts"],
            "genome_build": "GRCh38",
            "locus_index": "1",
            "source": "ensembl-rest",
            "authority": "ensembl",
            "status": "resolved",
            "rsid_status": "live",
        }
    )
    _write_csv(spec / "resolution.csv", rows)


@pytest.mark.parametrize("strict", [False, True])
def test_a_filled_contig_no_build_names_compiles_and_round_trips(strict: bool, tmp_path: Path) -> None:
    """0.14 review C1: a GRCh38 alt-locus placement from a pre-RM400 resolution.csv is on the right
    build, so it is not refused as a wrong one. 0.13.1 compiled the shape, the expansion copying the
    variant onto the alt locus. 0.14 did the same in both modes. From 0.15 the recorded fact still
    round-trips, but only the primary locus places the row (RM707)."""
    spec = _palb2(tmp_path)
    expected = {
        (row["chrom"], int(row["start"]))
        for row in _read_csv(spec / "resolution.csv")
        if row["rsid"] == _FILLED_RSID
    }
    _fill_second_locus(spec, "HSCHR17_1_CTG5")
    validation = validate_spec(spec, strict=strict)
    first = compile_module(spec, tmp_path / "out", strict=strict)
    assert validation.valid, validation.errors
    assert first.success, first.errors
    assert first.manifest is not None
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet").filter(pl.col("rsid") == _FILLED_RSID)
    assert set(weights.select("chrom", "start").rows()) == expected
    assert set(weights["variant_key"]) == {_FILLED_RSID}
    for report in (validation, first, first.manifest.compilation):
        assert report.warnings_summary["resolution_off_primary"] == 1
        [warning] = [w for w in report.warnings if "off the GRCh38 primary assembly" in w]
        assert "resolution.csv" in warning and "enrich --rederive" in warning

    reverse_module(tmp_path / "out", tmp_path / "rev")
    again = compile_module(tmp_path / "rev", tmp_path / "again", strict=strict)
    assert again.success, again.errors
    assert again.manifest is not None
    assert again.manifest.content_signature == first.manifest.content_signature
    assert again.manifest.artifact.digest == first.manifest.artifact.digest
    assert again.manifest.compilation.resolution_signature == first.manifest.compilation.resolution_signature
    assert again.warnings_summary["resolution_off_primary"] == 1


@pytest.mark.parametrize(
    ("chrom", "authored", "filled"),
    [
        ("32", {"contig_not_in_build"}, {"contig_not_in_build"}),  # a dog contig the tables list
        ("GL000209.1", {"contig_not_in_build"}, {"contig_not_in_build"}),  # a scaffold only GRCh37 names
        ("HSCHR17_1_CTG5", {"row_rejected"}, set()),  # a GRCh38 alt locus no build's table names
    ],
)
def test_a_contig_codes_alike_authored_and_filled(
    chrom: str, authored: set[str], filled: set[str], tmp_path: Path
) -> None:
    """The authored path and the filled path ask one predicate (`_another_build_names_contig`): where the
    fill is refused it is under the authored code, and a name no build carries is a malformed authored
    row but no refusal as a fill. Before C1 the alt locus filled was `contig_not_in_build`."""
    written = _palb2(tmp_path / "authored")
    _with_variant_on(written, chrom)
    placed = _palb2(tmp_path / "filled")
    _fill_second_locus(placed, chrom)
    assert set(validate_spec(written).errors_summary) == authored
    validation = validate_spec(placed)
    compiled = compile_module(placed, tmp_path / "out")
    assert set(validation.errors_summary) == filled, validation.errors
    assert validation.errors == compiled.errors
    if filled:
        assert any(f"filled by resolution.csv (e.g. {_FILLED_RSID})" in e for e in validation.errors)


def test_a_contig_only_another_build_names_is_counted_as_not_in_the_build() -> None:
    """The site that was `contig_of_other_build` before the pm merged it: same fix, so the same code."""
    errors = _check_build_coordinates(
        [
            _CoordinateTable(
                "studies.csv",
                "GRCh38",
                True,
                [StudyRow.model_validate({"pmid": "8696333", "chrom": "GL000209.1", "start": "1000"})],
            )
        ]
    )
    assert [error_code(e) for e in errors] == ["contig_not_in_build"]
    assert "top-level sequence of" in errors[0]


def test_a_species_name_the_model_refuses_is_a_rejected_module_spec(tmp_path: Path) -> None:
    """A `species_name` refusal is the model's, so it travels as `module_spec_rejected` (the pm's read);
    RM679's other-taxon refusal joins it there at the merge."""
    yaml_path = _yaml_file(tmp_path, _YAML + "species_name: Canis lupus familiaris\n")
    assert _codes(_load_yaml(yaml_path)[1]) == {"module_spec_rejected"}


# ── the pydantic boundary and the CLI ─────────────────────────────────────────────────────────────


def test_a_refused_compile_counts_every_error_its_pre_flight_found(tmp_path: Path) -> None:
    """`compile_module` returns the pre-flight's errors, which pydantic has already made plain `str`; the
    summary travels beside them, so a refused compile is not silently withheld."""
    spec = _palb2(tmp_path)
    (spec / "studies.csv").unlink()
    validated = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert not compiled.success and compiled.errors == validated.errors
    assert compiled.errors_summary == validated.errors_summary == {"studies_missing": 1}


def test_a_refused_close_counts_its_own_refusal_and_the_pre_flights(tmp_path: Path) -> None:
    _yaml_file(tmp_path, _YAML)
    closed = close_module(tmp_path)
    assert not closed.closed
    assert closed.errors_summary == {"closure_spec_invalid": 1, "no_recognized_table": 1}


def test_a_refused_close_withholds_where_its_pre_flight_withheld(tmp_path: Path) -> None:
    """`close_module` adds its own code to the pre-flight's summary only when that summary is complete:
    a pre-flight that withheld (`{}`) leaves nothing to add a count to without claiming the rest."""
    _yaml_file(tmp_path, _YAML)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            "just_dna_compiler.compiler.pipeline._validate_spec",
            lambda spec_dir: (ValidationResult(valid=False, errors=["a host's plain refusal"]), []),
        )
        closed = close_module(tmp_path)
    assert not closed.closed and len(closed.errors) == 2
    assert closed.errors_summary == {}


def test_a_strict_compile_counts_a_raised_warning_under_its_warning_code(tmp_path: Path) -> None:
    """End to end: a `p_value` disagreement is a warning in `best_effort` and an error under `strict`,
    and the error is counted under the warning's own code."""
    spec = _palb2(tmp_path)
    rows = _read_csv(spec / "studies.csv")
    rows[0]["p_value"] = "5e-8"
    rows[0]["p_value_num"] = "5e-3"
    _write_csv(spec / "studies.csv", rows)
    assert "p_value_encodings_disagree" in validate_spec(spec).warnings_summary
    assert _validated(spec, strict=True) == {"p_value_encodings_disagree"}


def test_the_cli_prints_each_code_after_the_unchanged_error_lines(tmp_path: Path) -> None:
    spec = _palb2(tmp_path)
    (spec / "studies.csv").unlink()
    result = CliRunner().invoke(app, ["validate", str(spec)])
    assert result.exit_code == 1
    assert "  error: studies.csv is missing. Grounding evidence is mandatory" in result.output
    assert "  error codes: studies_missing=1" in result.output


# ── the reference ─────────────────────────────────────────────────────────────────────────────────


def _documented_codes() -> set[str]:
    """The codes in COMPILER.md's error-code table, the reference a consumer reads."""
    text = (_REPO / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    section = text.split("### Error codes (0.14, RM378)", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
    return set(re.findall(r"^\| `([a-z0-9_]+)` \|", section, flags=re.MULTILINE))


def _documented_sites(codes: set[str]) -> dict[str, str]:
    """`{code: emission-site cell}` for the named rows of COMPILER.md's error-code table."""
    text = (_REPO / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    section = text.split("### Error codes (0.14, RM378)", 1)[1].split("\n## ", 1)[0].split("\n### ", 1)[0]
    rows = re.findall(r"^\| `([a-z0-9_]+)` \|.*\| ([^|]+) \|$", section, flags=re.MULTILINE)
    return {code: cell.strip() for code, cell in rows if code in codes}


def test_the_reference_lists_every_published_error_code() -> None:
    assert _documented_codes() == VALID_ERROR_CODES


def test_the_published_refusal_phrases_each_have_a_code() -> None:
    """S129 and S213: the three refusals published by phrase before codes existed carry the code their
    table names, so a consumer keying on the phrase can move to the code."""
    text = (_REPO / "docs" / "COMPILER.md").read_text(encoding="utf-8")
    named = set(re.findall(r"^\| `([a-z_]+)` \| `[^`]+` \|", text, flags=re.MULTILINE))
    assert {"unresolved_positions", "genome_build_disagreement", "catalog_terms_missing"} <= named
    assert {"unresolved_positions", "genome_build_disagreement", "catalog_terms_missing"} <= VALID_ERROR_CODES
