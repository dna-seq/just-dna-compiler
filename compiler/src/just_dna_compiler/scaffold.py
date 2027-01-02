"""Scaffolding — create a module's authored files from nothing, refusing to touch what exists (0.5).

The de-novo half of the authoring story, beside `draft`'s append-into-an-existing-table half. Nothing
generated `module_spec.yaml` before this: every example and test in the repo hand-wrote one, which is
the same "copy a shape out of the docs" that `blank_template` exists to abolish for CSVs.

Pure and offline (Principle 2) — it writes only into the spec directory it is given, and only files
that are not already there.

**Refusal is file-level here, and row-level in `draft` — the difference is derivable, not stipulated.**
`draft`'s docstring rejects file-level refusal because it "self-defuses after the first gene": you
re-run an append per gene, so refusing a file that exists would make a multi-gene module unbuildable.
Scaffolding has no such re-run: you create a module's tables once. And row-level refusal presupposes a
natural key that decides sameness, which a stub row does not have — its key columns *are* the
placeholder. What it does share with `draft` is the definition of absent: a zero-byte file (a bare
`touch`) counts as not there, so the two never disagree about whether a file exists.

Refusal is also **per file, not per run**: an existing `variants.csv` must not stop a `pgs.csv` from
being scaffolded into the same module, or a module could never gain a second table kind.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from just_dna_format.base import authored_field_names
from just_dna_format.spec import ModuleSpecConfig
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from pydantic import BaseModel

from just_dna_compiler.compiler import _TABLE_KIND_CSVS
from just_dna_compiler.compiler.tables import (
    _AXES_CSV,
    _PANEL_FILES,
    _PEOPLE_CSV,
    META_CSV,
    SCORE_REFERENCES_CSV,
    SV_EXTENTS_CSV,
    _missing_partners,
    _partner_message,
)
from just_dna_compiler.compiler.trait_fact_checks import _TRAIT_TABLES
from just_dna_compiler.draft import DRAFTABLE, field_category, model_for, stub_template

logger = logging.getLogger(__name__)

#: The spec file every module has.
MODULE_SPEC = "module_spec.yaml"


def _panel_additions(present: set[str]) -> tuple[str, ...]:
    """Fill the first unsatisfied requirement and its dependencies. Each step adds a file.
    Prefer the shortest completion, breaking ties by the declared order of alternatives."""
    missing = _missing_partners(present)
    if not missing:
        return ()
    _, options = missing[0]
    return min(((name, *_panel_additions(present | {name})) for name in options), key=len)


# Each needs a lead table. Offer a grounded SNP core only if no lead is already planned.
_CORE_COMPANIONS = frozenset({SV_EXTENTS_CSV, *(table.csv for table in _TRAIT_TABLES)})


#: Table kinds that drag another kind in with them, so a scaffold is never invalid for a reason
#: unrelated to the stubs the author was asked to fill. Pinned against the compiler's real rules by a
#: test rather than trusted.
#:
#: The pair is **symmetric, and both halves were found by that test**: `variants.csv` without
#: `studies.csv` fails with "Grounding evidence is mandatory", and `studies.csv` alone fails with
#: "module has no recognized table" — evidence about nothing is as incomplete as a claim with no
#: evidence. One level only, not transitive: each side pulls in the other exactly once.
#:
#: **One half is conditional, and reading this dict alone gets it wrong (S49).** `studies.csv` needs
#: `variants.csv` only when it is *literally* alone, which is what its half of the comment above
#: always said — but the pull was applied unconditionally, so
#: `scaffold_module(kinds=["copynumbers.csv", "studies.csv"])` invited an empty `variants.csv` into a
#: module that compiles strict-green without one. RM47 made a study row legal with no variant identity,
#: precisely so a binning module can ground its thresholds, and that is the *intended* shape. Ask
#: `companions_for()` rather than this mapping: it applies the condition, and it is what
#: `scaffold_module` itself uses.
#:
#: **The model pair is conditional too (S231).** A local model's terms need its outcome row in
#: `meta.csv` (scoring: "has no outcome row in meta.csv"), and `score_references.csv` describes the scale
#: of a model that is either local (its terms and outcome here) or bound by a `pgs.csv` row. Whether a
#: model is bound is a *cell* (`pgs.model`), which a scaffold cannot see; a `pgs.csv` among the requested
#: kinds is the author's own signal that it will be, and a bound model takes no outcome row and its terms
#: from the enricher's PGS terms pass. So beside `pgs.csv` neither pulls anything, which keeps RM114's
#: rule: never invite an empty table into a module that does not need it.
COMPANION_KINDS: dict[str, tuple[str, ...]] = {
    "variants.csv": ("studies.csv",),
    "studies.csv": ("variants.csv",),
    **dict.fromkeys(sorted(_CORE_COMPANIONS), ("variants.csv", "studies.csv")),
    "model_terms.csv": (META_CSV,),
    SCORE_REFERENCES_CSV: ("model_terms.csv", META_CSV),
    **{name: _panel_additions({name}) for name in _PANEL_FILES},
}

#: The kinds whose companions are a local model's, withheld when the requested kinds say it is bound.
_MODEL_KINDS: frozenset[str] = frozenset({"model_terms.csv", SCORE_REFERENCES_CSV})

#: The table whose rows bind a model to a Catalog score (`PgsRow.model`).
_BINDING_TABLE = "pgs.csv"

#: What actually satisfies the compiler's composition rule — `variants.csv` **or** at least one table
#: kind (`compiler`: `if not has_variants and not kind_row_counts`). Derived from the compiler's own
#: tuple, so a table kind added in a future release counts here without an edit; `sources.csv` is
#: deliberately absent, being a licence ledger rather than a table a module can consist of.
_RECOGNIZED_TABLES: frozenset[str] = frozenset(_TABLE_KIND_CSVS) | {"variants.csv"}


def companions_for(kinds: Sequence[str], *, existing: Sequence[str] = ()) -> list[str]:
    """The kinds to scaffold *beside* those asked for, with `COMPANION_KINDS`' conditional half applied.

    Public because a consumer passing the raw mapping through answers a question it cannot answer
    alone, and would then contradict its own composition advice: never add an empty table to keep
    another company (S49).

    `variants.csv` still pulls `studies.csv` unconditionally — that direction has no condition, since
    the compiler requires grounding evidence for a variant claim however the module is composed.
    `studies.csv` pulls `variants.csv` **only when no lead is present or planned**, which is
    the "alone" its own justification always named: beside a binning table the studies row grounds the
    bins through `pmid` and the module needs no variant at all.

    Section facts and structural extents alone need an annotation table too. Offer the
    same SNP core, including the studies its variants require (RM795).

    `model_terms.csv` and `score_references.csv` pull a local model's companions **unless `pgs.csv` is
    requested or present** beside them, the author's signal that the model is bound (S231).
    Pass the nonempty tables already on disk as `existing` when extending a module.
    """
    requested = list(dict.fromkeys(kinds))
    present = set(requested).union(existing)
    panel = _panel_additions(present) if not set(requested).isdisjoint(_PANEL_FILES) else ()
    bound = _BINDING_TABLE in present
    companions: list[str] = []
    fallback: list[str] = []
    for kind in requested:
        if kind in _PANEL_FILES or (kind in _MODEL_KINDS and bound):
            continue
        # Defer the SNP core until even a lead supplied by a companion counts.
        target = fallback if kind == "studies.csv" or kind in _CORE_COMPANIONS else companions
        for companion in COMPANION_KINDS.get(kind, ()):
            # Keep an existing required companion in the per-file refusal report.
            if companion not in requested and companion not in target:
                target.append(companion)
    if _RECOGNIZED_TABLES.isdisjoint(present.union(companions, panel)):
        companions.extend(fallback)
    return [*companions, *panel]


def _outcome_stub(rows: int) -> str:
    """`meta.csv`'s stub as a model's outcome row: `members` and `link` are the author's to decide.

    The plain `meta.csv` stub is a *claim* row (a `conclusion` to write, no `link`), so an author who
    filled its placeholders beside a model still met "has no outcome row in meta.csv" (S231). An outcome
    row states a `link` and asserts no finding, so here `link` is the placeholder and `conclusion` is
    empty. `members` stays a whole-cell placeholder: a placeholder inside a selector
    (`model_terms[model=<<REPLACE>>]`) is not one `reject_template_placeholders` can see.
    """
    lines = stub_template(META_CSV, rows=rows).splitlines()
    header = lines[0].split(",")
    link, conclusion = header.index("link"), header.index("conclusion")
    body: list[str] = []
    for line in lines[1:]:
        cells = line.split(",")
        cells[link], cells[conclusion] = TEMPLATE_PLACEHOLDER, ""
        body.append(",".join(cells))
    return "\n".join([lines[0], *body]) + "\n"


@dataclass
class ScaffoldPlan:
    """What a scaffold run created, and what it refused to touch."""

    spec_dir: Path
    created: list[Path] = field(default_factory=list)
    refused: list[tuple[Path, str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    written: bool = False

    def __str__(self) -> str:
        verb = "created" if self.written else "to create"
        return f"{self.spec_dir}: {len(self.created)} {verb}, {len(self.refused)} left untouched"


def _exists(path: Path) -> bool:
    """Absent means missing *or* zero-byte — the same rule `draft.append_rows` applies."""
    return path.exists() and path.stat().st_size > 0


def _stub_value(model: type[BaseModel], name: str) -> object:
    """The scaffold cell for one field of a YAML block, by the same three-way split the CSVs use."""
    category = field_category(model, name)
    if category == "required":
        return TEMPLATE_PLACEHOLDER
    return model.model_fields[name].get_default(call_default_factory=True)


def module_spec_template(*, name: str | None = None) -> str:
    """A `module_spec.yaml` skeleton generated from the live models.

    Required scalars carry the placeholder, so the file cannot compile until a human has filled them;
    defaulted ones carry their real default, so the author sees the values that will apply. Optional
    blocks (`panel`, `license`) are left out entirely rather than emitted empty — `panel: null` would
    fail typing, and an empty `authorship: []` would quietly claim the module has no authors.
    """
    spec: dict[str, object] = {}
    for field_name in ModuleSpecConfig.model_fields:
        category = field_category(ModuleSpecConfig, field_name)
        # D31: state the human default in a new scaffold even though species is optional.
        if field_name == "species":
            spec[field_name] = 9606
            continue
        if category == "optional":
            continue
        annotation = ModuleSpecConfig.model_fields[field_name].annotation
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            spec[field_name] = {
                inner: _stub_value(annotation, inner)
                for inner in authored_field_names(annotation)
                if field_category(annotation, inner) != "optional"
            }
        else:
            value = _stub_value(ModuleSpecConfig, field_name)
            # An empty collection default is dropped rather than emitted: `authorship: []` is valid
            # but states "this module has no contributors", which is a claim, not a starting point.
            # The author adds the block when there is someone to name (RM14).
            if isinstance(value, (list, dict, tuple)) and not value:
                continue
            spec[field_name] = value
    if name is not None and isinstance(module := spec.get("module"), dict):
        module["name"] = name
    return yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, default_flow_style=False)


def scaffold_module(
    spec_dir: Path,
    *,
    kinds: Sequence[str] = (),
    name: str | None = None,
    rows: int = 1,
    dry_run: bool = False,
) -> ScaffoldPlan:
    """Create `module_spec.yaml` plus a stub CSV per requested kind, skipping whatever exists.

    Never overwrites, never deletes, never edits: an existing file is reported and left byte-for-byte
    alone. `dry_run` reports the same plan and writes nothing.
    """
    requested = list(dict.fromkeys(kinds))
    for kind in requested:
        model_for(kind)  # raises DraftError for a kind this format does not define

    existing = [kind for kind in DRAFTABLE if _exists(spec_dir / kind)]
    companions = companions_for(requested, existing=existing)
    plan = ScaffoldPlan(spec_dir=spec_dir)
    planned = requested + companions
    present = set(planned).union(existing)
    local_model = bool(_MODEL_KINDS & set(planned)) and _BINDING_TABLE not in present
    targets: list[tuple[Path, str]] = [(spec_dir / MODULE_SPEC, module_spec_template(name=name))]
    for kind in planned:
        text = _outcome_stub(rows) if kind == META_CSV and local_model else stub_template(kind, rows=rows)
        if kind == _AXES_CSV and _PEOPLE_CSV in present:
            # An axis alone has no required scale. With people every axis needs one.
            header, *body = text.splitlines()
            index = header.split(",").index("singular_value")
            lines = [header]
            for line in body:
                cells = line.split(",")
                cells[index] = TEMPLATE_PLACEHOLDER
                lines.append(",".join(cells))
            text = "\n".join(lines) + "\n"
        targets.append((spec_dir / kind, text))

    for path, content in targets:
        if _exists(path):
            plan.refused.append((path, "already exists — scaffolding never overwrites"))
            continue
        plan.created.append(path)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    plan.written = bool(plan.created) and not dry_run

    # Explain each addition from the tables which prompted it. Later additions may
    # also depend on it, but citing them here can make the explanation circular.
    present = set(requested).union(existing)
    if requested and _RECOGNIZED_TABLES.isdisjoint(present.union(companions)):
        plan.warnings.append("These tables cannot form a module alone. Add an annotation table.")
    action = "planned" if dry_run else "added"
    trigger = next((kind for kind in requested if kind in _CORE_COMPANIONS), None)
    for companion in companions:
        if spec_dir / companion not in plan.created:
            present.add(companion)
            continue
        if companion in _PANEL_FILES:
            users, options = _missing_partners(present)[0]
            present.add(companion)
            plan.warnings.append(f"{companion} {action}. {_partner_message(users, options)}")
            continue
        if companion == "variants.csv" and trigger is not None:
            plan.warnings.append(
                f"variants.csv {action}: {trigger} is a companion and the request has no annotation table."
            )
            continue
        if companion == "studies.csv" and trigger is not None:
            plan.warnings.append(f"studies.csv {action}: variants.csv requires grounding evidence.")
            continue
        reason = next(k for k in requested if companion in COMPANION_KINDS.get(k, ()))
        plan.warnings.append(f"{companion} {action}: a module carrying {reason} does not compile without it.")

    return plan
