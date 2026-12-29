"""Drafting — append validated rows into an authored CSV without ever clobbering one (0.5).

The mechanism half of the drafting story. A source that publishes a table (CPIC's star-allele
definitions, a ClinVar gene slice) can hand its rows to `append_rows` and they land in the authored
CSV a human then owns; the fetching half lives in `just-dna-enricher`, which is the only tier allowed
to go to the network. This module is pure: rows in, CSV appended, report out.

**It lives in the compiler because the compiler already does this.** `reverse_module` writes authored
CSVs from parquet, and `_TABLE_DUPE_KEYS` already defines what makes two rows the same row. Building a
second, parallel notion of either in the enricher is how they drift.

**Append-only, at row granularity.** A file-level "refuse if it exists" rule self-defuses after the
first gene and makes a multi-gene module unbuildable, so the granularity is the row:

* a row whose natural key is not present is **appended**;
* a row whose key IS present is **never rewritten** — it is reported as `already_present`, or as
  `differs` when the incoming cells disagree with the authored ones, and the run continues. That holds
  for `append_rows`. `append_partial_rows` compares only the `match_on` signature. A valid partial
  matching the file is `already_present`. A signature first accepted in this batch is
  `repeated_in_batch` on subsequent valid partials. Neither match reports `differs` (RM562).

That is the line between this and the enricher-co-authoring idea the roadmap parks: appending rows a
source publishes leaves `content_signature` a function of the authored bytes exactly as before, while
*mutating* a cell a human wrote would make the content identity depend on a network fetch. Drift on
rows that already exist is the cross-check passes' job to report, not this module's to fix.

**Existing cells are never touched.** New rows are appended to the open file; the table is rewritten
whole only when the header must grow or when placement is delegated, and a rewrite re-reads existing
rows **as text** (`_render_existing`), so it can never reformat `1.0` into `1`. Rows gain an empty
cell in a new column — value-neutral, and `content_signature` ignores unset optional columns by
construction.

**Where a row lands: the end by default, or its group when asked** (`group_by`, 0.5.1). Appending at
the end makes a re-drafted file chronological rather than logical, so a gene's rows scatter as a
module grows; delegated insertion puts a row after the last member of its block instead. The tool
chooses *where*, never *what* — there is deliberately no `at=N`, because an index is the caller
deciding and buys nothing a text editor does not. Moving a row's line number is safe: a pure reorder
moves `artifact.digest` but leaves `content_signature` untouched (it is order-independent), the
round-trip fixed point still holds, and duplicate keys are rejected so order can disambiguate
nothing. `DraftReport.shifted` names every row whose line moved.
"""

import csv
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict

from just_dna_format.base import authored_field_names
from just_dna_format.base import field_category as base_field_category
from just_dna_format.binning import MeasureBinRow
from just_dna_format.keys import KeyPart, cell_key
from just_dna_format.layout import (
    SIDECAR_SPELLINGS,
    SOURCES_CSV,
    SidecarCollision,
    atomic_writer,
    resolve_sidecar,
    sidecar_key,
    sidecar_spellings,
)
from just_dna_format.scoring import ModelTermRow
from just_dna_format.sources import SourceRow
from just_dna_format.spec import StudyRow, VariantRow, citation_key
from just_dna_format.spelling import comparison_key
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from pydantic import BaseModel

from just_dna_compiler.compiler import (
    _TABLE_DUPE_KEYS,
    AUTHORED_NON_KIND_TABLES,
    TABLE_KINDS,
    _key_of,
    _list_cell,
    _list_fields,
    _load_csv_rows,
    _scalar_cell,
)
from just_dna_compiler.compiler.load import _unreadable_csv, spec_csv_reader, surplus_cells
from just_dna_compiler.compiler.table_checks import _distinct_study_rows
from just_dna_compiler.compiler.tables import _RowKey, same_row

#: Every authored CSV a draft can target: the SNP core, the optional table kinds, and the one fact
#: sidecar a human writes.
#:
#: `sources.csv` is the exception among the fact tables and it earns the exception (S21): the other
#: three are produced by an enricher pass, so an author never starts one by hand, while this one the
#: schema explicitly tells them to hand-write and the compile licence gate reads it and nothing else.
#: Excluding it meant `blank_template("sources.csv")` answered *"is not an authored table of this
#: format"* — a false claim, and the surface that says it is the one an author reaches for instead of
#: reading our source. Which is what the consumer who reported it ended up doing.
#: Both spellings of the licence table are keys (RM51). The map is keyed on the *filename* a caller
#: names, so leaving the new one out would make `blank_template("licensing.csv")` deny that a table the
#: compiler reads is a table of this format — the same false claim excluding `sources.csv` used to make.
#: `overrides.csv` (0.7, RM124) is here for the same reason `sources.csv` is, one step further along:
#: it is the table an author writes *instead of* editing a derived one, so `describe`/`template`/
#: `requirements`/`stub`/`hint` must answer for it. Leaving it out would have every one of those
#: surfaces tell an author following the documented route that the file they were told to write "is
#: not an authored table of this format" — the exact false claim excluding `sources.csv` used to make.
#: It has **one** legal spelling and one legal place (the spec root), so no `sidecar_spellings` here.
DRAFTABLE: dict[str, type[BaseModel]] = {
    "variants.csv": VariantRow,
    "studies.csv": StudyRow,
    **{csv_name: model for csv_name, _, model in TABLE_KINDS},
    **dict.fromkeys(sidecar_spellings(SOURCES_CSV), SourceRow),
    # The authored tables that are not table kinds (RM357), each by its one legal name: authored, so every
    # authoring surface answers for them. Being here is also what puts the model-organism table's
    # `gene` column in front of the enricher's `check-identifiers` HGNC currency roster.
    **{table.csv: table.model for table in AUTHORED_NON_KIND_TABLES},
}

# The SNP core's natural keys, the two `_TABLE_DUPE_KEYS` does not carry because the compiler checks
# them inline instead (`_cross_validate_variants` / `_cross_validate_studies`). Same keys, so a draft
# can never append a row the compiler would then reject as a duplicate.
# Derived from each model's `_KEY_FIELDS`, like `_TABLE_DUPE_KEYS` (S48) — the columns and the key
# were two statements of one fact.
# `SourceRow` sat here too until RM107, borrowed because drafting needed the key and the compiler had
# none; now that the compiler dupe-checks `sources.csv` itself, it belongs in `_TABLE_DUPE_KEYS` with
# the other keyed tables and listing it twice would only invite the two copies to drift.
_CORE_DUPE_KEYS: dict[type[BaseModel], Callable[[BaseModel], _RowKey]] = dict.fromkeys(
    (VariantRow, StudyRow), _key_of
)


class DraftError(RuntimeError):
    """A draft could not be attempted — an unknown table kind, or an unreadable existing file."""


_COVERED: frozenset[str] = frozenset({"added", "already_present", "repeated_in_batch"})
_ROW_STATUSES: frozenset[str] = _COVERED | {"differs", "appended_unkeyed", "invalid"}


@dataclass
class RowOutcome:
    """What happened to one incoming row."""

    key: _RowKey | None
    status: str
    differences: dict[str, tuple[object, object]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status not in _ROW_STATUSES:
            raise ValueError(f"unknown draft outcome {self.status!r}")

    @property
    def covered(self) -> bool:
        """Whether a partial's key was accepted in this batch or matched the file."""
        return self.status in _COVERED

    def __str__(self) -> str:
        if self.status == "differs":
            shown = ", ".join(
                f"{name}: authored {authored!r} vs source {incoming!r}"
                for name, (authored, incoming) in sorted(self.differences.items())
            )
            return f"{self.key}: differs — {shown} (left unchanged)"
        return f"{self.key}: {self.status}"


@dataclass
class DraftReport:
    csv_name: str
    path: Path
    outcomes: list[RowOutcome]
    written: bool
    header_extended: list[str] = field(default_factory=list)
    #: Authored indices of rows whose *line number* moved because a new row was placed into their
    #: group. Their cells are byte-identical; only the offset changed. Empty for a plain append.
    shifted: list[int] = field(default_factory=list)

    @property
    def added(self) -> list[RowOutcome]:
        return [o for o in self.outcomes if o.status in {"added", "appended_unkeyed"}]

    @property
    def already_present(self) -> list[RowOutcome]:
        return [o for o in self.outcomes if o.status == "already_present"]

    @property
    def repeated_in_batch(self) -> list[RowOutcome]:
        """Valid partials matching a key first accepted by this batch."""
        return [o for o in self.outcomes if o.status == "repeated_in_batch"]

    @property
    def differs(self) -> list[RowOutcome]:
        return [o for o in self.outcomes if o.status == "differs"]

    @property
    def invalid(self) -> list[RowOutcome]:
        return [o for o in self.outcomes if o.status == "invalid"]

    def __str__(self) -> str:
        repeats = len(self.repeated_in_batch)
        repeated = f", {repeats} repeated in batch" if repeats else ""
        placed = f", {len(self.shifted)} existing row(s) shifted" if self.shifted else ""
        return (
            f"{self.csv_name}: {len(self.added)} added, {len(self.already_present)} already present{repeated}, "
            f"{len(self.differs)} differing (left unchanged){placed}"
        )


def model_for(csv_name: str) -> type[BaseModel]:
    """The row model for an authored CSV name, or `DraftError` for one this format does not define."""
    model = DRAFTABLE.get(csv_name)
    if model is None:
        raise DraftError(f"{csv_name!r} is not an authored table of this format. Known: {sorted(DRAFTABLE)}")
    return model


def _placeholder_lines(path: Path) -> list[int]:
    """The 1-based line numbers of rows still carrying `TEMPLATE_PLACEHOLDER` in any cell.

    Read raw rather than off the validation error, because the error's text is a sentence and the
    stub is a fact about the bytes: a row whose every key cell is the placeholder is the scaffold's,
    whatever the model complained about first."""
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        next(reader, None)
        return [
            n
            for n, row in enumerate(reader, start=2)
            if any(cell.strip() == TEMPLATE_PLACEHOLDER for cell in row)
        ]


def _draft_path(spec_dir: Path, csv_name: str) -> Path:
    """Where a draft should be written: the copy the module already carries, else the name asked for.

    **Write to the file you read.** Drafting needed this rule the moment a table gained a second
    accepted spelling (RM51): `DRAFTABLE` takes both names as keys, so a caller may legitimately ask
    for `licensing.csv` on a module carrying `sources.csv`, and the literal `spec_dir / csv_name` join
    then left **two** copies behind — the collision `compile_module` refuses, arrived at by following
    the documented surface rather than by misusing it. A `derived/` copy is found for the same reason
    (RM49), so a split module gets its draft appended where the compiler will read it.

    **Deliberately narrower than `layout.sidecar_write_path`.** That one creates the *preferred*
    spelling when a module carries nothing, which is right for an enricher pass writing a machine
    table under a fixed name. Here the name is the caller's own argument, so an absent file is created
    under the name they asked for: silently redirecting `draft sources.csv` to another filename would
    answer a different question than the one put. Only the collision is repaired.

    Tables with one spelling — every table kind, `variants.csv`, `studies.csv` — take the fall-through
    and behave exactly as before.
    """
    spec_dir = Path(spec_dir)
    if sidecar_key(csv_name) not in SIDECAR_SPELLINGS:
        return spec_dir / csv_name  # one spelling, one place: created under the name asked for
    try:
        # `resolve_sidecar` takes either spelling since RM224, so the filename-to-key walk this
        # loop used to do by hand is `layout`'s — one map, read in one place.
        existing = resolve_sidecar(spec_dir, csv_name)
    except SidecarCollision as exc:
        # Appending to a module that already carries two copies would make a third claim about
        # the same table. Refuse as this surface's own error, the way every reader refuses.
        raise DraftError(str(exc)) from exc
    return existing if existing is not None else spec_dir / csv_name


def natural_key(row: BaseModel) -> _RowKey | None:
    """The declared key reported for this row, or `None` when the kind has none.

    For a study, drafting and the hints lint compare the citation through `citation_key` in
    `_comparison_bucket`. The reported key keeps the row's own PMID spelling.

    Reuses the compiler's own `_TABLE_DUPE_KEYS` so an append can never produce a row the compiler
    would then reject as a duplicate. The binning kinds return `None` on purpose: their duplicate rule
    is *overlap*, not equality (`validate_bins`), and two bins can conflict while sharing no key — so
    they are appended and the overlap is caught at compile, where it can actually be judged."""
    for table, keyfn in (*_CORE_DUPE_KEYS.items(), *_TABLE_DUPE_KEYS.items()):
        if isinstance(row, table):
            return keyfn(row)
    return None


def _comparison_bucket(row: BaseModel) -> _RowKey | None:
    """The key two rows must share before `append_rows` and the hints lint compare them.

    A study's is its variant and the work it cites (`spec.citation_key`), as `_cross_validate_studies` groups them
    (RM545): on the raw `pmid`, `[PMID: 1]` beside `1` was two rows, and two preprints (`NONE`, two DOIs) were one, so
    the second was dropped. `natural_key` stays the declared columns, which `hints.key_fields` publishes."""
    if isinstance(row, StudyRow):
        return row.variant_key, citation_key(row.pmid, row.doi)
    return natural_key(row)


def _matching_row(row: BaseModel, earlier: list[BaseModel]) -> BaseModel | None:
    """Match within a comparison bucket, preferring a study that agrees on all incoming stated cells."""
    if not isinstance(row, StudyRow):
        return same_row(row, earlier)

    first = None
    for candidate in earlier:
        if isinstance(candidate, StudyRow) and not _distinct_study_rows(row, candidate):
            if len(earlier) == 1 or not _compare(candidate, row):
                return candidate
            if first is None:
                first = candidate
    return first


def blank_template(csv_name: str) -> str:
    """A header-only CSV for one table kind, with columns in the model's own field order.

    Generated from the model, never a hand-kept list — the same drift-proof route
    `reference.authoring_reference()` takes. Starting a new table currently means copying a header out
    of the docs, which is exactly the thing that goes stale.

    Compiler-managed columns are left out (`base.authored_field_names`): `variant_key` and
    `authored_ident` are stamped at load and never written back by `reverse_module`, so offering them
    would invite an author to fill a column the compiler overwrites — and `authored_ident` is a list,
    so a rendered cell would not even reload."""
    return ",".join(authored_field_names(model_for(csv_name))) + "\n"


def required_fields(csv_name: str) -> list[str]:
    """The columns an author must fill for this kind — everything without a default.

    Field-local only, and deliberately unchanged (it is shipped API). It does **not** answer "what
    must I fill to get a valid row": see `authoring_requirements`, which adds the columns that have a
    default but reject an empty cell, and the alternative identity groups a model validator enforces."""
    model = model_for(csv_name)
    authored = set(authored_field_names(model))
    return [name for name, f in model.model_fields.items() if f.is_required() and name in authored]


#: Re-bound from `just_dna_format.base`, where the three-way split now lives so that this module and
#: `reference.authoring_reference` cannot answer the same question differently — they did, and the
#: reference was the one still emitting pydantic's two-way `is_required()`. Kept as a name here
#: because it is part of this module's documented surface.
field_category = base_field_category


class AuthoringRequirements(TypedDict):
    """`authoring_requirements`' answer: one key per shape of requiredness, plus the table it is for."""

    csv: str
    always: list[str]
    any_of: list[list[str]]
    defaulted: dict[str, str]
    optional: list[str]


def authoring_requirements(csv_name: str) -> AuthoringRequirements:
    """What an author actually has to supply for one table kind, machine-readably.

    Three parts, because requiredness has three shapes here and only the first is visible to
    pydantic's `is_required()`:

    * `always`   — columns with no default;
    * `any_of`   — alternative identity groups, any ONE of which satisfies the row (`rsid`, or
      `chrom`+`start`). Enforced by a model validator, so no per-field flag can express it;
    * `defaulted` — `{column: rendered default}` for columns that have a default but reject an empty
      cell. A template writes these out; see `field_category`.
    """
    model = model_for(csv_name)
    categories = {name: field_category(model, name) for name in authored_field_names(model)}
    groups = getattr(model, "REQUIRED_ANY_OF", ())
    if model is ModelTermRow:
        # The alternatives describe the identity. A locus also needs the allele whose copies are counted.
        groups = tuple(group if "covariate" in group else group | {"effect_allele"} for group in groups)
    return {
        "csv": csv_name,
        "always": [n for n, c in categories.items() if c == "required"],
        "any_of": [sorted(group) for group in groups],
        "defaulted": {
            n: _scalar_cell(model.model_fields[n].get_default(call_default_factory=True))
            for n, c in categories.items()
            if c == "defaulted"
        },
        "optional": [n for n, c in categories.items() if c == "optional"],
    }


def stub_template(csv_name: str, *, rows: int = 1) -> str:
    """A header plus `rows` stub rows: the sentinel where a human must decide, defaults written out.

    The point of the sentinel over a blank cell is that an unreplaced stub **cannot compile** —
    `vocab.reject_template_placeholders` refuses it by name and row, in both modes. A blank required
    cell would also fail, but a blank *optional* one would silently become a real row asserting
    nothing, and the binning kinds' `unresolved` sentinel could not be used for this at all: it is
    real data designed to compile.

    For a binning kind the mandatory `unresolved` companion row is emitted too, because a binning
    table without one is incomplete by contract and the author would otherwise meet that rule as a
    compile error about a row they never wrote."""
    model = model_for(csv_name)
    fieldnames = authored_field_names(model)
    requirements = authoring_requirements(csv_name)
    # Only the FIRST identity group, not the union: the groups are alternatives, so stubbing all of
    # them would tell an author to supply an rsid *and* a coordinate. First is the declaration order,
    # which puts the cheapest identity (`rsid`) in front.
    identity = list(requirements["any_of"][0]) if requirements["any_of"] else []
    stubbed = set(requirements["always"]) | set(identity)
    defaults = requirements["defaulted"]

    def cell(name: str) -> str:
        if name in defaults:
            return defaults[name]
        return TEMPLATE_PLACEHOLDER if name in stubbed else ""

    lines = [",".join(fieldnames)]
    lines.extend(",".join(cell(f) for f in fieldnames) for _ in range(rows))
    if issubclass(model, MeasureBinRow):
        lines.append(",".join(_unresolved_cell(model, f, defaults) for f in fieldnames))
    return "\n".join(lines) + "\n"


def _unresolved_cell(model: type[BaseModel], name: str, defaults: dict[str, str]) -> str:
    """One cell of the mandatory `unresolved` companion row for a binning kind.

    It carries no bounds (`_validate_range` forbids them on the sentinel) and only `conclusion` is
    left for the human — the row's whole content is "what to say when nothing was measured"."""
    if name == "unresolved":
        return "true"
    if name in ("measure_min", "measure_max"):
        return ""
    if name in defaults:
        return defaults[name]
    return TEMPLATE_PLACEHOLDER if model.model_fields[name].is_required() else ""


def _authored_dump(row: BaseModel) -> dict[str, object]:
    """`model_dump()` restricted to the columns a human authors.

    Compiler-managed fields are dropped here rather than at each call site, so a drafted cell, a
    widened header and a difference report all agree on what the authored surface is."""
    dumped = row.model_dump()
    return {name: dumped.get(name) for name in authored_field_names(type(row))}


def _list_value(name: str, value: object) -> list[object] | None:
    """A list column's value as `_list_cell` takes it, checked: a list of strings or nullable numbers, or nothing.

    A model or provider supplies strings or positional numbers with unknown members. Anything else
    is refused by name rather than joined character by character."""
    if value is None:
        return None
    if isinstance(value, (list, tuple)) and all(
        item is None or isinstance(item, (str, int, float)) for item in value
    ):
        return list(value)
    raise TypeError(f"list column {name!r} holds {type(value).__name__}, not a list of strings or numbers")


def _render(row: BaseModel, fieldnames: list[str], list_fields: set[str]) -> dict[str, str]:
    # `.get` (not `[]`): a pre-existing file may carry a compiler-managed column, and a new row leaves
    # it empty rather than stamping a value the compiler re-derives anyway.
    dumped = _authored_dump(row)
    return {
        name: (
            _list_cell(_list_value(name, dumped.get(name)))
            if name in list_fields
            else _scalar_cell(dumped.get(name))
        )
        for name in fieldnames
    }


def _compare(authored: BaseModel, incoming: BaseModel) -> dict[str, tuple[object, object]]:
    """Which set cells the source disagrees with the author about.

    Only fields the *source* actually set are compared: a scaffold that fills three of twelve columns
    is not claiming the other nine are empty, so treating its `None`s as contradictions would report a
    disagreement on every hand-annotated row. An empty list counts as unset for the same reason.
    Compiler-managed columns are out of scope entirely — `authored_ident` differs whenever the source
    names a variant by fewer identity columns than the author did, which is not a disagreement about
    the row's content."""
    a, b = _authored_dump(authored), _authored_dump(incoming)
    differences = {
        name: (a.get(name), value)
        for name, value in b.items()
        if value is not None and value != [] and a.get(name) != value
    }
    if isinstance(authored, StudyRow) and isinstance(incoming, StudyRow):
        if "pmid" in differences and citation_key(authored.pmid, authored.doi) == citation_key(
            incoming.pmid, incoming.doi
        ):
            del differences["pmid"]
        if "doi" in differences and comparison_key("doi", authored.doi) == comparison_key(
            "doi", incoming.doi
        ):
            del differences["doi"]
    return differences


def append_rows(
    spec_dir: Path,
    csv_name: str,
    rows: list[BaseModel],
    *,
    group_by: Sequence[str] = (),
    dry_run: bool = False,
    before_commit: Callable[[], None] | None = None,
) -> DraftReport:
    """Append `rows` to `spec_dir/csv_name`, skipping rows already there by their comparison key.

    Creates the file when absent. Returns a `DraftReport` describing every incoming row, so a caller
    can show what a run would do (`dry_run=True` writes nothing and reports the same thing).

    `group_by` turns the append into a **delegated insertion**: each new row lands after the last
    existing row sharing those columns (its gene, its haplotype) instead of at the end of the file.
    The tool picks the position; the caller never supplies an index. Existing cells are still never
    rewritten — only their line number can move, and `DraftReport.shifted` names every row it did.

    `before_commit` is handed straight to `layout.atomic_writer`, so it runs after this table's bytes
    are down and **before** the rename (RM232). It is what lets a drafter's licence row land inside
    the commit of the table it licenses, the way an enrichment pass's already does (S98, RM231): the
    enricher records the row only once a table has rows in it, so without this the drafted rows were
    on disk first and a refused merge left them with nothing to say what licensed them.

    **It fires only when this call actually writes**, which is the grain the caller wants: a run whose
    every row is `already_present` or `differs` adds nothing to this table and reaches no writer, so
    no licence row is claimed for a table this run did not change. A drafter appending several tables
    passes the same callable to each — the merge is never-clobber, so N firings record one row, and
    binding it to only the first or only the last would leave a table committed unlicensed whenever
    that particular one was the no-op.
    """
    spec_dir = Path(spec_dir)
    path = _draft_path(spec_dir, csv_name)
    model = model_for(csv_name)

    existing_rows: list[BaseModel] = []
    existing_header: list[str] = []
    # A zero-byte file (a bare `touch`) is treated as absent rather than as an invalid table: it has
    # no header to key against and no rows to preserve, so refusing it would only mean the author has
    # to delete a file that says nothing.
    if path.exists() and path.stat().st_size > 0:
        existing_rows, errors, _ = _load_csv_rows(path, model, csv_name)
        if _unreadable_csv(errors):
            raise DraftError(errors[0])
        if errors:
            stub_lines = _placeholder_lines(path)
            if stub_lines:
                # The scaffold's own stub (S103): `scaffold --kind haplotypes.csv` then `draft` refused
                # on the template row the first command wrote, with a sentence that read as a broken
                # file. A stub row has no natural key — its key cells *are* the placeholder — so it is
                # never merged over; it is deleted, or never made. Diagnosed, not applied: the drafter
                # appends and does not rewrite an existing row, however machine-written.
                lines = ", ".join(str(n) for n in stub_lines)
                raise DraftError(
                    f"existing {csv_name} still carries the scaffold's template row (line {lines}), so a "
                    f"draft cannot be keyed against it. Delete that row — a drafter writes real rows and "
                    f"the stub is only a column guide — or scaffold without `--kind {csv_name}` when a "
                    f"drafter will write the table. ({errors[0]})"
                )
            raise DraftError(
                f"existing {csv_name} does not validate, so a draft cannot be keyed against it: {errors[0]}"
            )
        with open(path, encoding="utf-8", newline="") as handle:
            existing_header = next(csv.reader(handle), [])

    # Every row under a key, in file order, not just the first: since RM356 two rows may share a key
    # and still be two rows (two genes' `*2` on one variant), so "already there" uses the compiler's
    # predicate within the bucket. An append therefore respects its key refusals and, for studies,
    # keeps separate analyses of one paper wherever the compiler distinguishes them.
    by_key: dict[_RowKey, list[BaseModel]] = {}
    for row in existing_rows:
        bucket = _comparison_bucket(row)
        if bucket is not None:
            by_key.setdefault(bucket, []).append(row)

    outcomes: list[RowOutcome] = []
    to_write: list[BaseModel] = []
    for row in rows:
        bucket = _comparison_bucket(row)
        if bucket is None:
            outcomes.append(RowOutcome(key=None, status="appended_unkeyed"))
            to_write.append(row)
            continue
        key = natural_key(row)
        earlier = by_key.setdefault(bucket, [])
        authored = _matching_row(row, earlier)
        if authored is None:
            outcomes.append(RowOutcome(key=key, status="added"))
            earlier.append(row)  # so a duplicate inside `rows` itself is caught too
            to_write.append(row)
            continue
        differences = _compare(authored, row)
        outcomes.append(
            RowOutcome(
                key=key,
                status="differs" if differences else "already_present",
                differences=differences,
            )
        )

    # Which columns the file needs: whatever it already has, plus every column the new rows actually
    # set. A column no incoming row fills is not added — a scaffold should not widen a hand-authored
    # table with empties it has nothing to put in.
    field_order = authored_field_names(model)
    filled = {
        name
        for row in to_write
        for name, value in _authored_dump(row).items()
        if value is not None and value != []
    }
    header = existing_header or [f for f in field_order if f in filled or f in set(required_fields(csv_name))]
    extended = [f for f in field_order if f in filled and f not in header]
    fieldnames = header + extended

    if dry_run or not to_write:
        return DraftReport(csv_name, path, outcomes, written=False, header_extended=extended)

    list_fields = _list_fields(model)
    rendered = [_render(row, fieldnames, list_fields) for row in to_write]
    shifted: list[int] = []
    if extended or not existing_header or group_by:
        # The table is written whole when the header has to grow, when there is none yet (the file is
        # absent, or present but empty — a bare `touch`), or when placement is delegated and a row may
        # land mid-file. Existing rows keep their **cells**: `_render_existing` re-reads them as text,
        # so a rewrite can never reformat `1.0` to `1`; only their line number can change.
        previous = _render_existing(path, fieldnames) if existing_header else []
        merged, shifted = place_rows(previous, rendered, group_by)
        # Atomic, on both branches: this is the author's own file, the one class of file this module
        # promises never to damage, and a kill between `open(.., "w")` and the last `writerows` left
        # it truncated to a valid short CSV that nothing downstream could tell from a shorter table.
        with atomic_writer(path, newline="", before_commit=before_commit) as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(merged)
    else:
        # The common case: the header already fits, so existing bytes are literally untouched — bar a
        # final newline the file may be missing. A hand-authored CSV often has none (plenty of editors
        # do not add one), and appending straight onto it would glue the first new row to the author's
        # last one, corrupting a row this module promises never to touch. The existing bytes are
        # copied through verbatim rather than re-rendered, so the atomic rewrite changes none of them.
        existing_text = path.read_text(encoding="utf-8", newline="")
        with atomic_writer(path, newline="", before_commit=before_commit) as handle:
            handle.write(existing_text)
            if not _ends_with_newline(path):
                handle.write(csv.excel.lineterminator)
            csv.DictWriter(handle, fieldnames=fieldnames).writerows(rendered)

    return DraftReport(csv_name, path, outcomes, written=True, header_extended=extended, shifted=shifted)


def _ends_with_newline(path: Path) -> bool:
    """Does the file already end in a line break? (An empty file counts as terminated.)"""
    with open(path, "rb") as handle:
        if handle.seek(0, 2) == 0:
            return True
        handle.seek(-1, 2)
        return handle.read(1) in (b"\n", b"\r")


# ── Partial rows (0.5.1) ────────────────────────────────────────────────────────────────────────
# A source that publishes *most* of a row. ClinVar is the case that forced it: `VariantRow.genotype`
# is required and ClinVar publishes **alleles, not genotypes** — whether a pathogenic allele is
# informative het or hom-alt is zygosity interpretation (dominant vs recessive vs carrier) that the
# source cannot supply and a provider must not invent. So the provider writes what is published and
# leaves the rest carrying `TEMPLATE_PLACEHOLDER`, which no mode compiles.


@dataclass
class PartialRow:
    """Cells a source published, plus the columns only a human can decide.

    `match_on` is what makes a re-draft safe. A partial row cannot be keyed the usual way — its
    natural key runs through a column that is still a placeholder — so sameness is decided on the
    columns that *are* filled. Once the human replaces the stub, a re-run matches on those same
    columns and reports `already_present` instead of appending the stub again.
    """

    model: type[BaseModel]
    cells: dict[str, object]
    stubbed: tuple[str, ...]
    match_on: tuple[str, ...]

    def rendered(self, fieldnames: list[str], list_fields: set[str]) -> dict[str, str]:
        """The CSV cells for this row: what the source gave, the placeholder where it could not."""
        out: dict[str, str] = {}
        for name in fieldnames:
            if name in self.stubbed:
                out[name] = TEMPLATE_PLACEHOLDER
                continue
            value = self.cells.get(name)
            out[name] = _list_cell(_list_value(name, value)) if name in list_fields else _scalar_cell(value)
        return out

    def validation_errors(self) -> list[str]:
        """What is wrong with the cells the source *did* publish.

        The stubbed columns are validated by omission: the row is built without them and any error
        located on one is discarded. That avoids the alternative — a per-column table of plausible
        dummy values — which would be exactly the hand-kept list this module keeps abolishing.
        """
        payload = {
            name: value
            for name, value in self.cells.items()
            if name not in self.stubbed and value is not None and value != ""
        }
        try:
            self.model.model_validate(payload)
        except Exception as exc:  # pydantic ValidationError
            return [
                f"{(error.get('loc') or ('?',))[0]}: {error.get('msg')}"
                for error in getattr(exc, "errors", list)()
                if (error.get("loc") or ("?",))[0] not in self.stubbed
            ]
        return []


_PartialSignature = tuple[KeyPart | tuple[str, ...], ...]


def partial_signature(
    model: type[BaseModel], cells: Mapping[str, object], match_on: tuple[str, ...]
) -> _PartialSignature:
    """The canonical `match_on` signature `append_partial_rows` decides sameness on.

    One function for a row already in the file, a partial of the incoming batch, and a provider that
    groups its own candidates before appending (`civic_draft`), so the three never key a row apart.
    """
    parts: list[KeyPart | tuple[str, ...]] = []
    for column in match_on:
        value = str(cells.get(column) or "").strip() or None
        if model is StudyRow and column == "pmid":
            doi = str(cells.get("doi") or "").strip() or None
            parts.append(citation_key(value, doi))
        else:
            parts.append(cell_key(model, column, value))
    return tuple(parts)


def append_partial_rows(
    spec_dir: Path,
    csv_name: str,
    partials: list[PartialRow],
    *,
    group_by: Sequence[str] = (),
    dry_run: bool = False,
    before_commit: Callable[[], None] | None = None,
) -> DraftReport:
    """Append rows a source could only partly fill, leaving the rest as stubs a human must replace.

    Same promises as `append_rows`: never rewrites a cell, never removes a row, and a row already
    covered is reported rather than duplicated. Sameness is decided differently — see
    `PartialRow.match_on` — because a row whose key column is a placeholder has no usable key yet.

    **No cells are compared for differences.** After validation, a match in the file is always
    `already_present`. For a new signature the first valid partial wins and later ones are
    `repeated_in_batch`, even if their other cells disagree. Neither reports `differs`: a human can
    fill a stub and a release label can change without changing the identity (RM562).

    `before_commit` behaves exactly as it does in `append_rows`, and for the same reason (RM232).
    """
    spec_dir = Path(spec_dir)
    path = _draft_path(spec_dir, csv_name)
    model = model_for(csv_name)
    fieldnames = authored_field_names(model)
    list_fields = _list_fields(model)

    existing_header: list[str] = []
    previous: list[dict[str, str]] = []
    if path.exists() and path.stat().st_size > 0:
        with spec_csv_reader(path, error=DraftError) as reader:
            existing_header = list(reader.fieldnames or [])
            if existing_header:
                for line_num, row in enumerate(reader, start=2):
                    # The rewrite below keeps the header's columns alone, so a cell past them would be
                    # lost without a word (RM734). Refused as `append_rows` refuses it, on a dry run too.
                    surplus = surplus_cells(row)
                    if surplus:
                        raise DraftError(
                            f"existing {csv_name} does not validate, so a draft cannot be keyed against "
                            f"it: {csv_name} line {line_num}: more values than header columns "
                            f"(surplus: {surplus}) — check for a shifted or extra column"
                        )
                    previous.append({name: row.get(name, "") for name in existing_header})

    # The header grows to fit what this batch fills, the same way `append_rows` does — and, as there,
    # what the batch fills is decided over the rows that will actually be WRITTEN, after the loop
    # below has rejected the invalid ones and the ones already covered. Computed over every partial
    # up front, a column an invalid row filled, or an already-present row filled, widened the
    # author's header with a column no written row had anything to put in; and a raw `""` counted
    # as filled where `append_rows`' `_authored_dump` already reads a blank as `None`. The header the
    # existing rows are re-rendered against is settled before that rewrite for the reason
    # `@specific-rejection` records: rendered against the model's full field list and written under
    # the file's narrower header, `csv.DictWriter` raised a raw `ValueError: dict contains fields not
    # in fieldnames`, on every shipped example whose CSV predates a column the model has since gained.
    header = existing_header or fieldnames
    model_fieldnames = fieldnames

    # The covered-set is built from ONE `match_on`, so every partial in a batch must share it. A
    # provider computing `match_on` per row from whichever identity cells that row happened to carry
    # produces signatures of different arities, none of which can match the covered-set — and the
    # symptom appears only on the second lap, as a file that grows by the same rows every run. Caught
    # here rather than documented, because the silent version is indistinguishable from working.
    distinct_match_on = {partial.match_on for partial in partials}
    if len(distinct_match_on) > 1:
        raise ValueError(
            f"every PartialRow in one batch must share a match_on, because sameness is decided "
            f"against a single covered-set; got {sorted(distinct_match_on)}. Use one constant tuple "
            f"and let absent cells compare as empty."
        )

    outcomes: list[RowOutcome] = []
    accepted: list[PartialRow] = []
    # Both sides through the keying layer (RM543): an existing row's raw CSV text (`chr12`, `RS7412`) and a
    # drafted row's cells are one row when their cells are one value, so a re-draft never appends it twice.
    existing = (
        {partial_signature(partials[0].model, row, partials[0].match_on) for row in previous}
        if partials
        else set()
    )
    batch: set[_PartialSignature] = set()

    for partial in partials:
        errors = partial.validation_errors()
        # The report names the row as the source spelled it; sameness is decided on the key form.
        signature = tuple(str(partial.cells.get(column) or "").strip() for column in partial.match_on)
        if errors:
            outcomes.append(RowOutcome(signature, "invalid", {"errors": (None, "; ".join(errors))}))
            continue
        canonical = partial_signature(partial.model, partial.cells, partial.match_on)
        if canonical in existing:
            outcomes.append(RowOutcome(signature, "already_present"))
            continue
        if canonical in batch:
            outcomes.append(RowOutcome(signature, "repeated_in_batch"))
            continue
        batch.add(canonical)
        outcomes.append(RowOutcome(signature, "added"))
        accepted.append(partial)

    filled = {
        name
        for partial in accepted
        for name in (*partial.cells, *partial.stubbed)
        if name in partial.stubbed or partial.cells.get(name) not in (None, "", [])
    }
    extended = [name for name in model_fieldnames if name in filled and name not in header]
    fieldnames = header + extended
    to_write = [partial.rendered(fieldnames, list_fields) for partial in accepted]

    if dry_run or not to_write:
        return DraftReport(csv_name, path, outcomes, written=False, header_extended=extended)

    # DictWriter fills the newly added columns with empty cells on every existing row.
    merged, shifted = place_rows(previous, to_write, group_by)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic: the author's own file, see `append_rows`.
    with atomic_writer(path, newline="", before_commit=before_commit) as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(merged)
    return DraftReport(csv_name, path, outcomes, written=True, header_extended=extended, shifted=shifted)


# ── Delegated placement (0.5.1) ─────────────────────────────────────────────────────────────────
# Where a new row lands. Appending at the end was the first cut and stays the default, but it makes a
# re-drafted file *chronological* rather than logical: draft a gene, come back when upstream adds an
# allele, and the new rows sit hundreds of lines from their siblings. That taxes the human half of the
# human-authorable/machine-precise duality this DSL is gated on.
#
# The tool chooses **where**, never **what** — hence "delegated": there is no `at=N`, because an index
# is the caller deciding, and an index buys nothing a text editor does not already do. A row joins the
# block that shares its group columns, or goes to the end when no such block exists.
#
# Moving an existing row's *line number* is safe, and the objection that looked strongest turns out
# not to be: a pure reorder moves `artifact.digest` but leaves `content_signature` untouched (it is
# order-independent by construction), the compile → reverse → compile fixed point still holds, and
# duplicate keys are rejected outright so order can disambiguate nothing. An author reordering rows in
# an editor is already legal and already moves the digest. The report still names every shifted row,
# because that is cheap and makes the diff legible.


def group_of(cells: dict[str, str], columns: Sequence[str]) -> tuple[str, ...] | None:
    """The block a row belongs to, or `None` when it declares no group (then it goes to the end)."""
    values = tuple((cells.get(column) or "").strip() for column in columns)
    return values if any(values) else None


def place_rows(
    existing: list[dict[str, str]], incoming: list[dict[str, str]], group_by: Sequence[str]
) -> tuple[list[dict[str, str]], list[int]]:
    """Merge `incoming` into `existing`, each row after the last member of its group.

    Returns the final row list and the **original indices** of existing rows whose line moved. With no
    `group_by` this is a plain append and nothing shifts. Incoming rows keep their relative order
    within a group, so a provider's own ordering survives.
    """
    if not group_by:
        return existing + incoming, []
    merged = list(existing)
    original_index = {id(row): position for position, row in enumerate(existing)}
    for row in incoming:
        group = group_of(row, group_by)
        insert_at = len(merged)
        if group is not None:
            for position in range(len(merged) - 1, -1, -1):
                if group_of(merged[position], group_by) == group:
                    insert_at = position + 1
                    break
        merged.insert(insert_at, row)
    shifted = [
        original_index[id(row)]
        for position, row in enumerate(merged)
        if id(row) in original_index and original_index[id(row)] != position
    ]
    return merged, shifted


def _render_existing(path: Path, fieldnames: list[str]) -> list[dict[str, str]]:
    """Re-read the file's own cells verbatim for a header-widening rewrite.

    Deliberately re-reads the TEXT rather than re-rendering the parsed models: a rewrite triggered by
    a new column must not also reformat cells the author wrote (`1.0` → `1`, `TRUE` → `true`), which
    would turn "add a column" into a diff across every row."""
    with open(path, encoding="utf-8", newline="") as handle:
        return [{name: row.get(name, "") for name in fieldnames} for row in csv.DictReader(handle)]
