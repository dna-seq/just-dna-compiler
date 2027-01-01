"""
What a release changed about **compiled output** — the channel Principle 3 names (RM126).

The charter, as amended on 2026-08-21, lets a corrected derivation ship in any release but never
*silently*: each release declares its corrections, readable offline and without recompiling. Until
this module existed the charter named a surface that was not there.

**The question it answers, and the two it does not.** A consumer holding a stored artifact can
already ask *is the stored input still legal?* (`validate_spec` says `ok`) and *was this compiled by
a contract-incompatible compiler?* (compare versions; a patch is compatible). Neither is **would
recompiling this artifact produce different output than the stored one?** — and that question is not
hypothetical. All sixteen `reference_examples/` compiled under `0.6.1` and again under `0.6.6`, from
byte-identical spec inputs across an interval that is entirely patch releases, changed a published
manifest field on every single one; ten moved `artifact.digest`; none moved `content_signature`. Six
changed a published, *indexed* manifest field with **both** hashes byte-identical, which is exactly
the shape a digest comparison, a signature comparison and a `revalidate` all correctly report as *no
change*.

**This is a fact channel, never a verdict.** There is deliberately no `should_rebuild`: the same fact
costs a registry an immutable PATCH and a local cache a free rebuild, so the decision belongs to the
consumer and only the fact is ours. `needs_recompile` is named for the question, and it answers with
the per-axis breakdown plus the declared correction/addition split — the half no diff can compute,
because only the person who fixed the bug knows whether the stored value was *wrong* or merely
*absent*.

**Why this module and not `_ALL_MODELS`.** Every member of `reference._ALL_MODELS` describes module
content — a row an author writes or a compiler emits into a spec directory or an artifact. A release
record describes *this package*, so admitting it would make `authoring_reference()` — the drift-proof
description a consumer renders **instead of** a hand-kept spec dump — advertise a table nobody
authors. The compensating control is the pair of equality guards in
`schema/tests/test_release_records.py`, which walk the same registries the `_ALL_MODELS` guards walk;
and both vocabularies live in `vocab.py`, so `test_vocab_separator.py`'s discovery-by-inspection
covers them exactly as it covers every other closed set. Do not re-file the exclusion as an
oversight.

**Scope, stated because a silence would be read as a claim.** v1 measures **compiler-derived
outputs** — the manifest, the parquet schemas and the parquet bytes. Enricher-side outputs
(`resolution.csv` and the fact sidecars) are **unmeasured**, which is not the same claim as
unchanged.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from just_dna_format.base import vocabulary
from just_dna_format.identity import parse_version
from just_dna_format.manifest import ModuleManifest, compiler_release
from just_dna_format.vocab import (
    VALID_RELEASE_CHANGE_KINDS,
    VALID_RELEASE_OUTPUT_AXES,
    check_vocab,
)

#: The axes a consumer acts on when deciding whether to recompile. `warnings` is the one member of
#: `VALID_RELEASE_OUTPUT_AXES` deliberately left out: `compilation.warnings` is a published manifest
#: field, and a release that rewords a message moves it on essentially every module in a catalogue.
#: Derived from the vocabulary by subtraction rather than restated, so a new axis joins the driving
#: set unless it is explicitly excluded — the safe default for a staleness signal.
NON_RECOMPILE_AXES: frozenset[str] = frozenset({"warnings"})
RECOMPILE_DRIVING_AXES: frozenset[str] = VALID_RELEASE_OUTPUT_AXES - NON_RECOMPILE_AXES

#: Manifest fields the sweep must never count as *a published field changed*, each with the reason.
#: Published here rather than kept inside the compiler's instrument, because a consumer reading a
#: record's `manifest_fields` needs to know what the set excludes before they can read it at all.
#:
#: `compiler_version` is the trap and it is not hypothetical: it moves on **every** release by
#: construction, so counting it would make every record fire on every module and rebuild, inside our
#: own instrument, precisely the false-positive class the interval shape exists to avoid.
EXCLUDED_MANIFEST_FIELDS: dict[str, str] = {
    "compilation.compiled_at": "a wall-clock timestamp; it moves on every recompile of anything",
    "compilation.compiled_by": "who ran the compile — an environment fact, not an output fact",
    "compilation.compiler_version": "moves on every release by construction; it IS the interval key",
    # RM342: the Python and polars that wrote the bytes. It moves whenever the install does, the
    # `compiler_version` trap one field over; the sweep reads it as the reason a `parquet_bytes`
    # movement carries (`ModuleDelta.bytes_reason`), never as a published field that changed.
    "compilation.toolchain": "the environment that wrote the bytes, like `compiled_by`; it explains a "
    "`parquet_bytes` movement as `toolchain_differs` rather than being one",
    "compilation.warnings": "routed to the `warnings` axis, which is outside the recompile drivers",
    # RM131 published two fields DERIVED from `compilation.warnings`, so they move exactly when it
    # does. Left in, they would report *a manifest field changed* on every module in a catalogue for
    # a release that reworded one message — the same false positive the line above exists to prevent,
    # arriving three times over instead of once.
    "compilation.carried": "derived from `compilation.warnings`; routed to the `warnings` axis",
    "compilation.warnings_summary": "derived from `compilation.warnings`; routed to the `warnings` axis",
    "content_signature": "routed to the `content_signature` axis",
    "artifact.digest": "routed to the `parquet_bytes` axis",
    "artifact.files": "routed to the `parquet_bytes` axis (per-file hashes and sizes)",
}


class DeclaredChange(BaseModel):
    """One thing a release changed about compiled output, and whether what we published was WRONG.

    This is the half of the record a measurement cannot produce. A differ sees `stats.genes` move
    from `[]` to `["CYP2C19"]` and `studies.parquet` gain a `curator` column, and the two look
    identical to it: a field changed. They are not the same fact. The first was **wrong** — the
    module always named that gene on 1,332 rows and the published value said otherwise, so every
    artifact holding it is serving a value we no longer stand behind. The second was merely
    **absent** — the column did not exist, and no earlier artifact could have carried it.

    A consumer routes those differently, and only this repo holds the knowledge that separates them.
    """

    model_config = ConfigDict(extra="forbid")

    axis: str = Field(
        json_schema_extra=vocabulary("release_output_axis", VALID_RELEASE_OUTPUT_AXES),
        description="Which axis this change lands on (VALID_RELEASE_OUTPUT_AXES).",
    )
    target: str = Field(
        description=(
            "What moved, spelled the way the axis spells it: a dotted manifest path "
            "(`stats.genes`), a parquet file or `file:column` for the schema axis, or the axis "
            "name itself where the movement has no finer target."
        ),
    )
    kind: str = Field(
        json_schema_extra=vocabulary("release_change_kind", VALID_RELEASE_CHANGE_KINDS),
        description=(
            "`correction` when the value we published was wrong, `addition` when it was absent, "
            "`toolchain` (0.8, `parquet_bytes` only) when the bytes moved with the content unchanged "
            "because the recorded toolchain (`compilation.toolchain`) did. The distinction is "
            "declared, never measured; the release gate accepts `toolchain` only when a sweep with "
            "the compiler held fixed backs it."
        ),
    )
    detail: str = Field(description="The sentence a consumer reads: what moved, and why.")
    item: str | None = Field(
        default=None,
        description="The roadmap item behind it (`RM120`), when there is one.",
    )
    requires: tuple[str, ...] | None = Field(
        default=None,
        description=(
            "Which modules the change can reach, as a NECESSARY condition: dotted manifest paths "
            "(`gene_metrics`, spelled as `manifest_fields` spells them) a module must carry non-null "
            "for the change to apply — all of them. `()` says every module; `None` says the reach "
            "could not be stated in this grammar, and a consumer treats the change as reaching any "
            "module. Presence of a path is the whole grammar: a value or membership predicate "
            "would be a separate field (S90, RM201)."
        ),
    )

    @field_validator("axis")
    @classmethod
    def _check_axis(cls, value: str) -> str:
        return check_vocab(value, VALID_RELEASE_OUTPUT_AXES, "axis")

    @field_validator("requires")
    @classmethod
    def _check_requires(cls, value: tuple[str, ...] | None) -> tuple[str, ...] | None:
        if value is None:
            return None
        for path in value:
            if not path or any(not segment for segment in path.split(".")):
                raise ValueError(f"requires must name dotted manifest paths, got: {path!r}")
        return tuple(value)

    def reaches(self, manifest: ModuleManifest | Mapping[str, object]) -> bool | None:
        """Whether this change can reach the module `manifest` describes — three answers.

        `False` is the certain one and the only one a consumer acts on: the manifest lacks a path
        the change requires, so the value this change corrected or added was never in that module.
        `True` means *not excluded by what the record states* — `requires` is a necessary condition,
        not the exact reach. RM110 is the worked case: it reaches modules whose `gene_metrics` came
        from the snapshot route, and `("gene_metrics",)` over-approximates that in the safe
        direction. `None` means the record does not state the reach at all (RM121's `stats.genes`
        correction reached modules whose lead table named no gene, which presence cannot spell), and
        a consumer keeps the change — the house algebra, where unknown is never `False`.

        The predicate lives here rather than in a consumer because the grammar is ours (S90): a
        registry reading `target`'s first segment would break the day a target is spelled some
        third way, and would be re-deriving the rule from a field's spelling.
        """
        if self.requires is None:
            return None
        return all(manifest_carries(manifest, path) for path in self.requires)

    @field_validator("kind")
    @classmethod
    def _check_kind(cls, value: str) -> str:
        return check_vocab(value, VALID_RELEASE_CHANGE_KINDS, "kind")

    @model_validator(mode="after")
    def _toolchain_explains_bytes_only(self) -> "DeclaredChange":
        """A `toolchain` move is a byte move by definition (RM352).

        The evidence that can back it is a byte measurement with the compiler held fixed, so on any
        other axis the claim could never be backed; refused here rather than left for the release
        gate to find a declaration it could never accept.
        """
        if self.kind == "toolchain" and self.axis != "parquet_bytes":
            raise ValueError(
                f"kind 'toolchain' declares bytes that moved with the content unchanged, so it belongs "
                f"on axis 'parquet_bytes', got axis {self.axis!r}"
            )
        return self


_MISSING = object()


def manifest_carries(manifest: ModuleManifest | Mapping[str, object], path: str) -> bool:
    """Whether a manifest carries `path` non-null — the one predicate `DeclaredChange.requires` uses.

    Walks the dotted path block by block, over the pydantic model a consumer gets from
    `read_manifest` or over the plain mapping they get from `json.load`, so the two spellings of a
    manifest answer alike. A block that is `None` (an optional block the module never carried) fails
    the walk at that segment; a leaf that is `None` is absent too, because the record's `manifest_fields`
    grammar names published values and an unset optional field publishes none.
    """
    cursor: object = manifest
    for segment in path.split("."):
        if isinstance(cursor, Mapping):
            cursor = cursor.get(segment, _MISSING)
        else:
            cursor = getattr(cursor, segment, _MISSING)
        if cursor is _MISSING or cursor is None:
            return False
    return True


class ReleaseRecord(BaseModel):
    """What one release changed about compiled output, over the interval `(previous, version]`.

    **Keyed on an interval, not on a field, and that is load-bearing rather than incidental.** The
    question a consumer has is always *compiled under X, installed Y*, and the interval shape is what
    gives convergence for free: **the interval from a version to itself is empty**, so an automated
    sweep acting on this cannot mint a fresh PATCH every run, forever. A field-keyed table — or a
    "latest known defect" list — would fire for a version compiled by the exact compiler now
    installed and would not have the property. It also bounds a false positive to one wasted version
    number per module, ever, which is what makes acting on it unattended defensible at all.

    **`axes` is tri-state per axis and every member is present.** `True` moved, `False` measured and
    did not move, `None` **not measured on this interval** — which is not `False`. A release that
    adds an axis cannot retroactively measure the ones before it, and a record that quietly reported
    `False` there would be worse than no record, because a consumer would stop recompiling on the
    strength of a silence.

    **A release where nothing moved records a measured zero with its `evidence`, never silence.** An
    absent record and an all-`False` record answer different questions.

    **`unmeasured` is a denominator, not an exemption (RM139).** `axes` is a claim about the modules
    the sweep could compare, and a minor that adds an authored column and exercises it in the corpus
    leaves at least one module the previous release cannot compile at all — so there is no before
    state to compare it against, and no measurement to declare. The 0.7.0 cut stated that fact in
    `evidence` prose, which the gate cannot read, so the tag had to be waved through by hand.
    Naming the modules in a field the gate checks for **equality** is the opposite of an escape
    hatch: it cannot cover a module that compiled on both sides, it cannot cover one this release
    broke, and listing a module the sweep did measure is itself reported.
    """

    model_config = ConfigDict(extra="forbid")

    version: str = Field(description="The release this record describes — the interval's upper end.")
    previous: str = Field(
        description=(
            "The release it was measured against — the interval's *open* lower end. Chaining these "
            "links is what composes an arbitrary interval without storing O(releases²) rows."
        ),
    )
    axes: dict[str, bool | None] = Field(
        description=(
            "Every member of VALID_RELEASE_OUTPUT_AXES, tri-state: moved / did not move / not "
            "measured. `None` is never `False`."
        ),
    )
    manifest_fields: list[str] = Field(
        default_factory=list,
        description=(
            "The published manifest fields that moved, as dotted paths, sorted. The detail under "
            "the `manifest_fields` axis; EXCLUDED_MANIFEST_FIELDS never appear here."
        ),
    )
    declared: list[DeclaredChange] = Field(
        default_factory=list,
        description="The correction / addition / toolchain split — declared by the author, never measured.",
    )
    unmeasured: list[str] = Field(
        default_factory=list,
        description=(
            "Modules the previous release produced no output for, so no like-for-like comparison "
            "exists — a new example, or one whose spec uses a column the previous release refuses. "
            "Sorted. Checked for EQUALITY against the sweep, so it acknowledges a measured fact and "
            "cannot excuse a module the sweep did measure (RM139)."
        ),
    )
    evidence: str = Field(
        description=(
            "How the measurement was taken: what was compiled, under which two releases, and any "
            "module that could not be measured. A record without this is a hand-kept map."
        ),
    )

    @field_validator("version", "previous")
    @classmethod
    def _check_semver(cls, value: str) -> str:
        parse_version(value)  # raises on anything but MAJOR.MINOR.PATCH
        return value

    @field_validator("axes")
    @classmethod
    def _check_axes_are_complete(cls, value: dict[str, bool | None]) -> dict[str, bool | None]:
        """An EQUALITY over the vocabulary, never a subset check.

        A record silent about an axis and a record saying `None` about it are the same claim, and
        making the silence illegal is what forces a new axis to be answered — with `None` if it
        cannot be measured — on every record rather than defaulting to whatever the reader assumes.
        """
        canonical = {
            check_vocab(name, VALID_RELEASE_OUTPUT_AXES, "axes"): moved for name, moved in value.items()
        }
        if set(canonical) != set(VALID_RELEASE_OUTPUT_AXES):
            missing = sorted(VALID_RELEASE_OUTPUT_AXES - set(canonical))
            raise ValueError(f"axes must name every release output axis; missing: {missing}")
        return canonical


def release_version(stamp: str) -> str:
    """The bare `MAJOR.MINOR.PATCH` out of whatever a caller is holding.

    `manifest.compilation.compiler_version` reads `just-dna-compiler 0.6.1`, package name included,
    and that string is what a consumer has in their hand. Making them strip it before they can ask a
    question is the kind of unstated convention that ends up implemented three different ways in
    three different registries, so this accepts either spelling and returns the canonical one.

    A pre-release may lack corrections in the final release, so it cannot identify that release.

    Raises on anything else — `just-dna-compiler unknown` included. A malformed version is a caller
    bug, not an unknown *fact*: the tri-state in this module is about whether the table covers an
    interval, and quietly answering `unknown` here would hide a typo behind the same silence a real
    gap uses. An **absent** stamp is not a malformed one — `needs_recompile` answers unknown for
    `None`/blank before it reaches here (S88), so this function only ever sees a stamp somebody wrote.

    The refusal quotes the **whole** stamp, not the last token: `just-dna-compiler 0.6.6
    (marketplace-server)` used to be refused as `'(marketplace-server)'`, which names nothing the
    caller wrote. The package name is deliberately not checked — one version across the workspace
    is the rule, so `just-dna-format 0.6.6` names the same release.
    """
    return str(compiler_release(stamp, allow_prerelease=False))


@dataclass(frozen=True)
class RecompileAnswer:
    """The facts about an interval. Not a verdict — see this module's docstring.

    `axes` is tri-state per axis under Kleene semantics: a single measured `True` beats any number of
    `None`s (something moved, whatever else is unknown), while a `False` survives only when *every*
    release in the interval was measured and none of them moved.
    """

    compiled_under: str | None
    """`None` when the manifest stamped no compiler version (S88): the interval has no lower bound."""
    current: str
    axes: dict[str, bool | None]
    manifest_fields: tuple[str, ...]
    """Fields that moved **inside** the asked interval. An overshooting link's are withheld here."""
    declared: tuple[DeclaredChange, ...]
    """Declarations attributable to the asked interval. An overshooting link's are withheld here."""
    covered: tuple[str, ...]
    """The releases whose records were folded in, newest first. Empty for a self-interval."""
    complete: bool
    """Whether the chain covered `(compiled_under, current]` exactly, with no gap and no overshoot."""
    span: tuple[str | None, str]
    """The interval the answer actually describes, which an overshooting link makes wider than asked.
    `(None, current)` for an unstamped `compiled_under` — an interval with no lower bound."""
    out_of_span_manifest_fields: tuple[str, ...] = ()
    """Fields a link covering a WIDER span reports, which may have moved outside the asked one."""
    out_of_span_declared: tuple[DeclaredChange, ...] = ()
    """The same for declarations, and the reason both of these exist rather than being folded in.

    `_blunt_to_unknown` already refuses to narrow a `True` axis, so an overshooting link answers
    *cannot say* — and folding that link's `manifest_fields` and `declared` into the main tuples
    anyway would contradict the axis in the same object. A registry acting on `corrections` burns an
    immutable PATCH, and *this moved somewhere in a wider interval* is not a fact about the artifact
    in front of them. Withheld here rather than dropped: they are still the best evidence available,
    and a caller who wants them can read them knowing what they are."""

    @property
    def output_differs(self) -> bool | None:
        """Kleene OR over `RECOMPILE_DRIVING_AXES` — `warnings` is excluded by construction.

        `None` means *cannot say*, and a consumer must read it as such: the whole point of the axis
        being tri-state is that a silence is not a licence to stop recompiling.
        """
        values = [self.axes[axis] for axis in sorted(RECOMPILE_DRIVING_AXES)]
        if any(value is True for value in values):
            return True
        return None if any(value is None for value in values) else False

    @property
    def corrections(self) -> tuple[DeclaredChange, ...]:
        """The declared changes where what we published was **wrong**, not merely absent."""
        return tuple(change for change in self.declared if change.kind == "correction")

    @property
    def additions(self) -> tuple[DeclaredChange, ...]:
        return tuple(change for change in self.declared if change.kind == "addition")

    @property
    def toolchain_moves(self) -> tuple[DeclaredChange, ...]:
        """The declared byte moves the recorded toolchain explains, content unchanged (RM352).

        Nothing published was wrong and nothing was absent, so a registry that spends a PATCH only on
        `corrections` skips these; the bytes still differ, so `output_differs` still says so.
        """
        return tuple(change for change in self.declared if change.kind == "toolchain")

    def declared_for(self, manifest: ModuleManifest | Mapping[str, object]) -> tuple[DeclaredChange, ...]:
        """The declarations that can reach the module `manifest` describes (S90, RM201).

        Drops a change only where `reaches` answers `False` — a stated requirement the manifest
        does not meet. A change whose reach is unstated (`None`) is **kept**, not dropped: the
        registry that filters `corrections` by this spends an immutable PATCH per module it keeps,
        and the cost of keeping one it did not need is one version number, where the cost of
        dropping one it needed is a module serving a value we have said is wrong.
        """
        return tuple(change for change in self.declared if change.reaches(manifest) is not False)


def _unknown_axes() -> dict[str, bool | None]:
    return dict.fromkeys(VALID_RELEASE_OUTPUT_AXES)


def _kleene_or(left: bool | None, right: bool | None) -> bool | None:
    """`True` dominates, then `None`, then `False`. The house algebra, not withhold-on-any-unknown."""
    if left is True or right is True:
        return True
    if left is None or right is None:
        return None
    return False


def _blunt_to_unknown(axes: dict[str, bool | None]) -> dict[str, bool | None]:
    """A link that reaches BELOW the asked-about lower bound answers a wider question than was put.

    `False` survives the narrowing and `True` does not, and the asymmetry is sound rather than
    cautious: if nothing moved across the wider span then nothing moved inside it either, whereas
    something moving across the wider span says nothing about *where* — it may have moved entirely
    outside the interval the caller asked about.
    """
    return {axis: (False if moved is False else None) for axis, moved in axes.items()}


def needs_recompile(
    compiled_under: str | None,
    current: str,
    records: dict[str, ReleaseRecord] | None = None,
) -> RecompileAnswer:
    """What changed about compiled output between the release an artifact was compiled under and now.

    `compiled_under` is `manifest.compilation.compiler_version`; `current` is the release the caller
    is holding. **Both are explicit and neither is defaulted** — this module lives in the format
    tier, which cannot know which compiler is installed, and defaulting to its own version would
    answer with the wrong package's number.

    **An absent stamp is the unknown arm, not a crash (S88).** `Compilation.compiler_version` is
    `str | None`, so a manifest that stamped nothing is well-formed and comes back through
    `read_manifest` as `None`; a registry walking manifests it did not produce will be handed one.
    `None`, `""` and whitespace are one fact — nobody stamped — and answer alike: every axis `None`,
    `complete=False`, `compiled_under=None`, `span=(None, current)`. That is the purest *unknown
    provenance* this table can be asked about, and the answer it already gives for a release it has
    no record of. A stamp that is **present and unreadable** (`"0.7"`, `"v0.7.0"`,
    `"0.6.6+local"`, a trailing note in parentheses) is a different state and still raises: it was
    asked and cannot be read, which is a caller's bug to fix, and the `ValueError` names the whole
    stamp so they can. Absent, malformed, uncovered: three states, two answers, and the middle one
    is the only refusal.

    Composition is a **union over the releases in `(a, b]`**, walked along each record's `previous`
    link. Storage is therefore linear in releases rather than quadratic, and *moved-and-moved-back
    still counts as moved*, which is the right reading for staleness: a consumer asking whether their
    stored bytes match a recompile is not asking whether the difference is interesting.

    Three answers that are not the same and must not collapse into one another:

    * **the self-interval** — `compiled_under == current` — is **empty**, so every axis is `False`
      with `complete=True`, even for a version this table has never heard of. That is the
      convergence property S65 made a hard requirement, and it holds structurally rather than by a
      special case in a caller.
    * **an uncovered interval** answers `None` on every axis nothing measured. Never an empty result,
      never `False`.
    * **a backwards interval** — an artifact compiled under something *newer* than `current`, which
      happens whenever a consumer downgrades — is `None` throughout. The union is not symmetric: a
      correction declared forward is not a correction backward, and this table records what a release
      *did*, not what undoing it would do.
    """
    table = RELEASE_RECORDS if records is None else records
    current = release_version(current)
    if compiled_under is None or not compiled_under.strip():
        return RecompileAnswer(
            compiled_under=None,
            current=current,
            axes=_unknown_axes(),
            manifest_fields=(),
            declared=(),
            covered=(),
            complete=False,
            span=(None, current),
        )
    compiled_under = release_version(compiled_under)
    low = parse_version(compiled_under)
    high = parse_version(current)

    if low == high:
        return RecompileAnswer(
            compiled_under=compiled_under,
            current=current,
            axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
            manifest_fields=(),
            declared=(),
            covered=(),
            complete=True,
            span=(compiled_under, current),
        )
    if low > high:
        return RecompileAnswer(
            compiled_under=compiled_under,
            current=current,
            axes=_unknown_axes(),
            manifest_fields=(),
            declared=(),
            covered=(),
            complete=False,
            span=(current, compiled_under),
        )

    axes: dict[str, bool | None] = dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False)
    fields: set[str] = set()
    outside_fields: set[str] = set()
    declared: list[DeclaredChange] = []
    outside_declared: list[DeclaredChange] = []
    covered: list[str] = []
    cursor = high
    complete = True
    reached = high
    # Walk down the `previous` chain. Each hop is one release's measurement; a missing hop is a gap
    # and folds in as all-unknown rather than being skipped, which is the difference between "we
    # measured nothing there" and "nothing happened there".
    while cursor > low:
        record = table.get(str(cursor))
        if record is None:
            axes = {axis: _kleene_or(axes[axis], None) for axis in axes}
            complete = False
            break
        step = parse_version(record.previous)
        if step >= cursor:
            raise ValueError(
                f"release record {record.version} points at {record.previous}, which is not below "
                "it — the chain would not terminate"
            )
        # A link reaching below the asked bound answers a wider question. Its axes are blunted, and
        # its detail goes to the out-of-span tuples for the same reason — reporting a correction
        # under `corrections` while the axis beside it says *cannot say* would be one object
        # contradicting itself, and `corrections` is the field a registry spends a version number on.
        overshoots = step < low
        contribution = _blunt_to_unknown(record.axes) if overshoots else record.axes
        axes = {axis: _kleene_or(axes[axis], contribution.get(axis)) for axis in axes}
        if overshoots:
            outside_fields.update(record.manifest_fields)
            outside_declared.extend(record.declared)
            complete = False
        else:
            if record.axes.get("manifest_fields") is not False:
                fields.update(record.manifest_fields)
            declared.extend(record.declared)
        covered.append(record.version)
        reached = step
        cursor = step

    return RecompileAnswer(
        compiled_under=compiled_under,
        current=current,
        axes=axes,
        manifest_fields=tuple(sorted(fields)),
        declared=tuple(declared),
        covered=tuple(covered),
        complete=complete,
        span=(str(min(reached, low)), current),
        out_of_span_manifest_fields=tuple(sorted(outside_fields)),
        out_of_span_declared=tuple(outside_declared),
    )


# ── The roster: which manifest fields a consumer can recompute for themselves (S65) ─────────────


@dataclass(frozen=True)
class RosterEntry:
    """One manifest field a consumer can recompute from the authored rows, and when they cannot.

    The roster is the half of RM126 that *shrinks* it. For a field that is a pure function of the
    authored rows, a consumer holding the stored spec can compute the **current** answer directly —
    no enrichment, no parquet, no network, and no need to consult the record table at all. What the
    interval table then has to cover is only what a consumer cannot recompute.
    """

    field: str
    """The dotted manifest path."""
    recompute: str
    """How, in terms of the compiler's public surface."""
    condition: str | None
    """`None` when the equality is unconditional; otherwise the case where it legitimately fails."""


#: The condition that makes the `stats` half of the roster conditional, and it is invisible from
#: outside without the counter that closes it. `validate_spec` computes `stats` over the **full** row
#: set; `compile_module` re-derives them over the survivors **only when the symbolic-allele drop
#: removed something**. So a recomputation from the authored rows is the *pre-drop* side, and
#: `manifest.stats` legitimately disagrees with it — permanently, under any compiler — for a module
#: that lost the sole row naming a gene.
#:
#: A roster claiming "pure function of the authored rows" without saying this would send a consumer
#: to spend version numbers on modules that are perfectly current. It is checkable rather than merely
#: stated because `compilation.dropped_rows` shipped on 2026-08-24: empty means the recomputation and
#: the manifest must agree, and non-empty means the manifest is the post-drop answer and the
#: disagreement is correct.
DROPPED_ROWS_CONDITION: str = (
    "holds only while `compilation.dropped_rows` is empty — a symbolic-allele drop makes "
    "`manifest.stats` the post-drop answer while a recomputation from the authored rows is the "
    "pre-drop one, and the two then disagree permanently and correctly"
)

#: Which manifest fields are pure functions of the authored rows. Ships beside the record table
#: because it is a fact this repo holds and a consumer would otherwise guess at.
#: The recipe every conditional entry shares, spelled against the compiler's public surface. Both
#: halves are public for this reason: `spec_tables` (S53) returns the parsed, `defaults:`-folded rows
#: `content_signature` hashes, and `module_stats` (S57) is the derivation over them. Hashing
#: `load_csv_rows` output directly gives a different answer, because the fold is the part that
#: silently produces a wrong one.
_STATS_RECIPE: str = (
    "rows, _build = spec_tables(spec_dir); module_stats(rows.get('variants.csv', []), rows)[{key!r}]"
)

AUTHORED_ROW_DERIVED_FIELDS: tuple[RosterEntry, ...] = (
    RosterEntry(
        field="content_signature",
        recompute="just_dna_compiler.compiler.content_signature(spec_dir)",
        condition=None,
    ),
    RosterEntry(
        field="stats.study_count",
        # Never re-derived after the symbolic-allele drop, so unlike the `module_stats` facets below
        # this one is the authored-row answer under every compiler.
        recompute="len(spec_tables(spec_dir)[0].get('studies.csv', []))",
        condition=None,
    ),
    *(
        RosterEntry(
            field=f"stats.{key}",
            recompute=_STATS_RECIPE.format(key=key),
            condition=DROPPED_ROWS_CONDITION,
        )
        for key in (
            "variant_count",
            "gene_count",
            "genes",
            "categories",
            "clinvar_count",
            "pathogenic_count",
            "benign_count",
        )
    ),
)


# ── The table ───────────────────────────────────────────────────────────────────────────────────
#
# One record per **published** release, keyed by version. The 0.6 line published three compiler
# releases — 0.6.0, 0.6.1 and 0.6.6 — so those are the only intervals a stored artifact's
# `compiler_version` can name, and the tags in between never reached a consumer. Everything older
# than 0.6.0 is honestly absent rather than recorded as unchanged.
#
# The gate in the release sequence is what keeps this from becoming the hand-kept map everyone agrees
# it must not be: the measurement forces the declaration rather than the author remembering to write
# one. See `just_dna_compiler.sweep` and COMPILER.md § The release-record sweep.
#
# Both records below were **measured** on 2026-08-28 with that instrument, over all sixteen
# `reference_examples/` compiled from one spec root under each release in turn (`just-dna-compiler`
# and `just-dna-format` pinned together, since the workspace cuts all three packages at one number).
# The declarations underneath were then written against what the measurement showed.
RELEASE_RECORDS: dict[str, ReleaseRecord] = {
    "0.6.1": ReleaseRecord(
        version="0.6.1",
        previous="0.6.0",
        # A measured zero, with its denominator in `evidence`. This record exists precisely so that
        # "0.6.0 → 0.6.1 changed nothing" is an answer a consumer can read rather than a silence they
        # have to interpret.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "16 reference module(s) compiled under 0.6.0 and 0.6.1 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/16, "
            "manifest_fields 0/16, parquet_bytes 0/16, parquet_schema 0/16, warnings 0/16"
        ),
    ),
    "0.6.6": ReleaseRecord(
        version="0.6.6",
        previous="0.6.1",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": False,
        },
        manifest_fields=[
            "literature.quotes_unchecked",
            "stats.gene_count",
            "stats.genes",
        ],
        declared=[
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:curator",
                kind="addition",
                detail=(
                    "RM120 added the authored `curator` column to `studies.csv`, so the compiled "
                    "`studies.parquet` gained a column no earlier artifact could have carried. The "
                    "value was absent, never wrong."
                ),
                item="RM120",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="studies.parquet",
                kind="addition",
                detail=(
                    "The same column, measured as bytes: `studies.parquet` grew by 257 bytes on each "
                    "of the ten examples carrying one, which moved `artifact.digest` with it. A "
                    "parquet schema moving across an interval that is entirely patch releases is the "
                    "sharpest form of this whole finding."
                ),
                item="RM120",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="stats.genes",
                kind="correction",
                detail=(
                    "RM121/S57: `genes` was derived from `variants.csv` alone, so a module whose "
                    "lead table is `diplotypes.csv` or `allele_function.csv` published `[]` however "
                    "many of its rows named a gene — 1,332 of them on "
                    "`reference_examples/cyp2c19_star_alleles`. A registry's gene facet is fed from "
                    "this field, so the value we published was WRONG and every artifact holding it "
                    "is serving it still."
                ),
                item="RM121",
                # `requires` stays None on purpose (S90): the wrong value sat on modules whose
                # lead table named no gene while another table did, and presence of a manifest
                # path cannot spell that — every module carries `stats.genes`. Unstated, so a
                # consumer keeps it for every module, which is the conservative arm.
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="stats.gene_count",
                kind="correction",
                detail="The count beside `stats.genes`, wrong for the same reason and on the same modules.",
                item="RM121",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="literature.quotes_unchecked",
                kind="addition",
                detail=(
                    "RM119 added the third counter to the citation block, so a consumer can tell "
                    "`checked and not found` from `never retrievable`. The counter did not exist "
                    "before, so no earlier artifact could have published it."
                ),
                item="RM119",
            ),
        ],
        evidence=(
            "16 reference module(s) compiled under 0.6.1 and 0.6.6 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/16, "
            "manifest_fields 9/16, parquet_bytes 10/16, parquet_schema 10/16, warnings 0/16"
        ),
    ),
    "0.7.0": ReleaseRecord(
        version="0.7.0",
        previous="0.6.6",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=[
            "authority_precedence",
            "clin_sig_concordance",
            "expression_effects",
            "gene_validity.superseded_count",
            "identity.version_coerced_from",
            "verification.checks",
        ],
        declared=[
            DeclaredChange(
                axis="manifest_fields",
                target="expression_effects",
                kind="addition",
                detail=(
                    "RM200's tenth derived-fact sidecar, `expression_effects.csv`, summarised as a "
                    "top-level manifest block beside `gene_metrics` and `gene_validity`. The block "
                    "is `None` on every module that carries no such table — which is every "
                    "reference module — so what moved is the key appearing at all, not a value. "
                    "Absent before, never wrong. Found by the release gate at the cut: the block "
                    "landed after the round's last sweep and nothing else walks the manifest's "
                    "top-level keys against the record."
                ),
                item="RM200",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="clin_sig_concordance",
                kind="addition",
                detail=(
                    "RM130's concordance summary block. A module enriched against a ClinVar snapshot "
                    "now carries the pair of concordance tables even when nothing is contested, so "
                    "the block appears where no earlier artifact had one. Absent before, never wrong."
                ),
                item="RM130",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="authority_precedence",
                kind="addition",
                detail=(
                    "RM134 § B's optional `module_spec.yaml` field, echoed to the manifest so a "
                    "consumer can read the author's stance. Nothing computes with it, so its "
                    "appearance changes no verdict."
                ),
                item="RM134",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="verification.checks",
                kind="addition",
                detail=(
                    "RM85 added `dataset_currency` to VALID_VERIFICATION_CHECKS, so a module whose "
                    "enrich run attested it lists one more member. A new member, not a changed one."
                ),
                item="RM85",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="haplotypes.parquet,pharm_variants.parquet:requires_callable",
                kind="addition",
                detail=(
                    "RM70 put the optional `requires_callable` column on `HaplotypeRow` and "
                    "`PharmVariantRow`, so those parquets gained a column earlier artifacts could "
                    "not carry. A module that never writes the cell hashes as it did."
                ),
                item="RM70",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="pharm_variants.parquet:pmid",
                kind="addition",
                detail=(
                    "RM132 put the optional `pmid` column on `PharmVariantRow`, so that parquet gains "
                    "a SECOND column in this release rather than only RM70's. Listed separately "
                    "because it is a separate item with a separate remediation: one states a "
                    "callability requirement, the other cites the evidence for a drug/genotype claim. "
                    "Absent, never wrong."
                ),
                item="RM132",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="gene_validity.superseded_count",
                kind="addition",
                detail=(
                    "RM108 publishes how many gene-validity rows a later curation of the same claim "
                    "replaced. Derived rather than stored — the row that would carry a `superseded` "
                    "column is the one already in the file, and merge-not-clobber forbids the pass "
                    "editing it — so no parquet or signature moves with it. The counter did not "
                    "exist before, so no earlier artifact could have published it, and 0 is a real "
                    "answer rather than an absence."
                ),
                item="RM108",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="gene_validity.classifications",
                kind="correction",
                detail=(
                    "The same field now spans the CURRENT rows rather than every row, so a module "
                    "carrying a re-curated claim publishes one verdict where it published a pair — "
                    "as far apart as ['definitive', 'refuted'] — with nothing saying which stood. A "
                    "CORRECTION, not an addition: the list we published named a superseded "
                    "classification as though it were live. A group nothing can order (a tie on "
                    "classification_date, or a row stating none) still contributes all of its "
                    "classifications, so the field is unchanged there."
                ),
                item="RM108",
                requires=("gene_validity",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="identity.version_coerced_from",
                kind="addition",
                detail=(
                    "RM103 publishes the `module.version` the author actually wrote whenever the "
                    "model rewrote it — `'v2'` beside `'2.0.0'`, `'abc'` beside `'0.0.0'`. The "
                    "coercion is unchanged and stays (RM17); what changes is that the artifact now "
                    "records what was READ, so an invented `0.0.0` stops being indistinguishable "
                    "from an author who wrote one. Absent on every module whose authored version was "
                    "already canonical SemVer, which is most of them, so this fires on few artifacts."
                ),
                item="RM103",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="gene_metrics.parquet",
                kind="correction",
                detail=(
                    "RM110 normalized gnomAD's flag list, which the snapshot route had stored as a "
                    'JSON array literal — `"[]"` on 17,403 of the published v4.1 snapshot\'s 18,111 '
                    "rows, a real literal on the other 708, and not one row null. The cell changes "
                    "value, so `gene_metrics.parquet` and `artifact.digest` move on any module "
                    "compiled from that snapshot. A CORRECTION, not an addition: the value we "
                    "published contradicted the column's own description and read as *flagged* for "
                    "100% of snapshot rows where 3.9% are. One row in our corpus (`hboc_palb2`)."
                ),
                item="RM110",
                # A necessary condition, not the reach: the snapshot route is what it reaches,
                # and a module whose block came from the live route is kept, not excluded.
                requires=("gene_metrics",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="gene_metrics.signature",
                kind="correction",
                detail=(
                    "`constraint_flags` is inside `GENE_METRICS_FACT_FIELDS`, so the same gene "
                    "fetched two ways was already minting two signatures — which is why RM110 could "
                    "not be fixed by normalizing on the way out. Moves with the cell above, on the "
                    "same modules."
                ),
                item="RM110",
                requires=("gene_metrics",),
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:statistical_test",
                kind="addition",
                detail=(
                    "RM140 added the authored `statistical_test` column to `studies.csv`, so the "
                    "compiled `studies.parquet` gained a column no earlier artifact could have "
                    "carried. Every module in the corpus leaves the cell unset, so the value was "
                    "absent rather than wrong — and `content_signature` does not move, because an "
                    "unset optional cell is omitted from it."
                ),
                item="RM140",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:confidence,confidence_unit",
                kind="addition",
                detail=(
                    "RM160 added the authored `confidence`/`confidence_unit` pair to `studies.csv`, "
                    "so `studies.parquet` gained two more columns no earlier artifact could have "
                    "carried. They travel together — a magnitude with no instrument beside it is "
                    "refused — and every module in the corpus leaves both unset, so the value is "
                    "absent rather than wrong and `content_signature` does not move."
                ),
                item="RM160",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="verification.checks",
                kind="addition",
                detail=(
                    "RM160 added `evidence_status_currency` to VALID_VERIFICATION_CHECKS, so a "
                    "module whose enrich run re-asked CIViC about a recovered citation lists one "
                    "more member. A new member, not a changed one."
                ),
                item="RM160",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="studies.parquet",
                kind="addition",
                detail=(
                    "The column above lands in every `studies.parquet`, so the ten reference modules "
                    "carrying one move their `artifact.digest`. This is the bulk of the measured "
                    "parquet movement in this release and it is the cheapest kind: a new column no "
                    "row fills. RM140 arrived after the round closed and is measured here with "
                    "it, and RM160's two columns land in the same parquet on the same terms — the "
                    "ten digests were already moving."
                ),
                item="RM140",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="clin_sig_concordance.parquet,clin_sig_authority_calls.parquet",
                kind="addition",
                detail=(
                    "The two concordance parquets are new files, so a module carrying them lists "
                    "two more entries in `artifact.files` and its `artifact.digest` moves. An "
                    "addition, not a correction: no value we previously published was wrong. (This "
                    "read `the release's most visible consequence` until RM140 landed after the "
                    "round and moved ten digests to these four — the claim was measured, so it was "
                    "corrected rather than kept.)"
                ),
                item="RM130",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM131 restructured the findings channel and RM130/RM132/RM134 added emission "
                    "sites, so the warning text a module carries moves. The warnings axis is "
                    "deliberately OUTSIDE the set that drives a recompile, for exactly this release: "
                    "acting on it would mint a version across a whole catalogue for a message change. "
                    "`carried` is the discriminator that tells a rewording from a new finding."
                ),
                item="RM131",
            ),
        ],
        # RM139: the same fact its `evidence` sentence already states, in the field the gate reads.
        unmeasured=["cyp2c9_warfarin_grch37"],
        evidence=(
            "15 reference module(s) compiled under 0.6.6 and 0.7.0 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/15, "
            "manifest_fields 15/15, parquet_bytes 14/15, parquet_schema 14/15, warnings 3/15. "
            "Re-measured on 2026-08-31 when RM140 landed after the round closed: the two parquet "
            "axes read 4/15 before it, and its one new `studies.parquet` column moves every module "
            "carrying that table. `content_signature` stayed at 0/15 through it. "
            "`cyp2c9_warfarin_grch37` is unmeasured rather than unchanged: RM70 added "
            "`requires_callable` to its `pharm_variants.csv`, which 0.6.6 refuses under "
            '`extra="forbid"`, so its authored input is not byte-identical across the interval and '
            "no like-for-like comparison exists for it."
        ),
    ),
    # Measured at the 0.8.0 cut (2026-11-05) with the two sweeps COMPILER.md § The release-record sweep
    # describes: the release sweep (published 0.7.2 under polars 1.44.2 → this release under the locked
    # polars 2.1.0) and the fixed-compiler sweep (this release under 1.44.2 → under 2.1.0). Sixteen of the
    # 22 examples commit a 0.8-written `resolution.csv`, which 0.7.2 refuses, so they are `unmeasured`.
    "0.8.0": ReleaseRecord(
        version="0.8.0",
        previous="0.7.2",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": True,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=[
            "colocalisations",
            "compilation.vrs_version",
            "consequences",
            "inputs",
            "ld_pairs",
            "literature.quotes_checked",
            "locus_to_gene",
            "meta_selectors",
            "stats.clin_sig_counts.affects",
            "stats.clin_sig_counts.association",
            "stats.clin_sig_counts.benign",
            "stats.clin_sig_counts.conflicting",
            "stats.clin_sig_counts.drug_response",
            "stats.clin_sig_counts.likely_benign",
            "stats.clin_sig_counts.likely_pathogenic",
            "stats.clin_sig_counts.not_provided",
            "stats.clin_sig_counts.other",
            "stats.clin_sig_counts.pathogenic",
            "stats.clin_sig_counts.protective",
            "stats.clin_sig_counts.risk_factor",
            "stats.clin_sig_counts.uncertain_significance",
            "stats.clin_sig_variant_counts.affects",
            "stats.clin_sig_variant_counts.association",
            "stats.clin_sig_variant_counts.benign",
            "stats.clin_sig_variant_counts.conflicting",
            "stats.clin_sig_variant_counts.drug_response",
            "stats.clin_sig_variant_counts.likely_benign",
            "stats.clin_sig_variant_counts.likely_pathogenic",
            "stats.clin_sig_variant_counts.not_provided",
            "stats.clin_sig_variant_counts.other",
            "stats.clin_sig_variant_counts.pathogenic",
            "stats.clin_sig_variant_counts.protective",
            "stats.clin_sig_variant_counts.risk_factor",
            "stats.clin_sig_variant_counts.uncertain_significance",
            "tier_scale",
            "verification",
            "verification.checks",
            "verification.closure.closed_at",
            "verification.closure.closed_by",
            "verification.closure.signature",
            "verification.module_hash",
            "verification.produced_at",
            "verification.producer",
            "verification.signature",
        ],
        declared=[
            DeclaredChange(
                axis="manifest_fields",
                target="stats.clin_sig_counts",
                kind="addition",
                detail=(
                    "RM300: authored `variants.csv` rows per ClinVar tier, every `VALID_CLIN_SIG` member "
                    "present with zeros included. The sweep walks a mapping, so it moves as one path per "
                    "tier. Absent before, never wrong; empty on an older manifest means not counted."
                ),
                item="RM300",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="stats.clin_sig_variant_counts",
                kind="addition",
                detail="RM300: the same tiers counted as distinct `variant_key`s.",
                item="RM300",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.vrs_version",
                kind="addition",
                detail=(
                    "RM304: the VRS version the module's `vrs_id`s are pinned to, `null` where no allele "
                    "carries an id. The key appears on every manifest."
                ),
                item="RM304",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="literature.quotes_checked",
                kind="addition",
                detail=(
                    "RM256: how many quotes a retrieved text settled, the denominator `quotes_found` is "
                    "read against. Null on an older manifest, which means not counted."
                ),
                item="RM256",
                requires=("literature",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="meta_selectors",
                kind="addition",
                detail=(
                    "RM28: every `meta.csv` member with the rows it matched; `null` on a module with no "
                    "`meta.csv`, so on most modules what moved is the key appearing."
                ),
                item="RM28",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="tier_scale",
                kind="addition",
                detail="RM324: the scale `meta.csv`'s `tier` grades on, copied from `module_spec.yaml`.",
                item="RM324",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="locus_to_gene",
                kind="addition",
                detail=(
                    "RM333's Open Targets lane: three new derived-table blocks, `null` on a module "
                    "carrying none of the tables, so what moved is the key appearing."
                ),
                item="RM333",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="colocalisations",
                kind="addition",
                detail="RM333: the colocalisation block, beside `locus_to_gene`.",
                item="RM333",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="consequences",
                kind="addition",
                detail="RM333: the consequence block, beside `locus_to_gene`.",
                item="RM333",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="ld_pairs",
                kind="addition",
                detail="RM331: the computed LD-pair block, `null` on a module with no `ld_pairs.csv`.",
                item="RM331",
                requires=(),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="inputs",
                kind="addition",
                detail=(
                    "RM28: `meta.csv` (and RM335's `model_organisms.csv`) are compile inputs from 0.8, so a "
                    "module carrying one lists one more input. 0.7.2 tolerates the file as unknown and "
                    "compiles the module without it (`hla_alleles` in the corpus)."
                ),
                item="RM28",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="verification",
                kind="addition",
                detail=(
                    "RM292 and RM267: a verification record now names its witness (`checked_source`, "
                    "`witness_source`, `independence`, `undecided`) and may carry `placement_agreement`. "
                    "0.7.2 refuses such a `verification.json` and compiles with no verification block, so "
                    "the block appears on a module whose record a 0.8 enricher wrote (`hla_alleles`)."
                ),
                item="RM292",
                requires=("verification",),
            ),
            DeclaredChange(
                axis="content_signature",
                target="meta.csv",
                kind="addition",
                detail=(
                    "RM28: a module carrying `meta.csv` hashes its rows from 0.8, where 0.7.2 skipped the "
                    "file as unknown. New content, never a wrong value (`hla_alleles` in the corpus)."
                ),
                item="RM28",
                requires=("meta_selectors",),
            ),
            DeclaredChange(
                axis="content_signature",
                target="studies.csv,haplotypes.csv,pharm_variants.csv,heteroplasmy.csv:chrom",
                kind="correction",
                detail=(
                    "RM363: `studies`, `haplotypes`, `pharm_variants` and `heteroplasmy` store a "
                    "primary-assembly contig as the member (`chr12` → `12`, `chrM` → `MT`), as `variants` "
                    "has since 0.5, so a coordinate study meets its variant. A module that wrote "
                    "`chr`-prefixed contigs on those tables gets a new `content_signature`; no reference "
                    "example the sweep measured writes one."
                ),
                item="RM363",
                # Unstated on purpose (S90): the wrong value sat on modules that wrote `chr` on those
                # four tables, and presence of a manifest path cannot spell that.
                requires=None,
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="studies.parquet,haplotypes.parquet,pharm_variants.parquet,heteroplasmy.parquet",
                kind="correction",
                detail=(
                    "RM363's contig spelling, measured as bytes: the same modules' parquets carry `12` "
                    "where they carried `chr12`."
                ),
                item="RM363",
                requires=None,
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="haplotypes.parquet",
                kind="correction",
                detail=(
                    "RM361: an absent cell is never formatted into a key, so a positional key with no "
                    "`ref` reads `13:48037749`, where it read `13:48037749:None`. The value we published "
                    "was wrong; `haplotypes.parquet` moves on a module keying such rows "
                    "(`cpic_gene_pairs`, nine keys), with `content_signature` unchanged."
                ),
                item="RM361",
                # Unstated on purpose: the reach is a positional row with no `ref`, which no manifest
                # path spells.
                requires=None,
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="artifact.digest",
                kind="addition",
                detail=(
                    "The schema additions below land in every module carrying the parquets they reach, so "
                    "all six measured modules move `artifact.digest`, under polars 1.44.2 as under 2.1.0."
                ),
                requires=(),
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="weights.parquet",
                kind="addition",
                detail=(
                    "RM380: the superseded DuckDB compile path and the resolution-table path agree on "
                    "facts, not bytes: their `weights.parquet` differ only in `resolution_loci`, which the "
                    "DuckDB path does not fill. The DuckDB path is queued for removal at 1.0."
                ),
                item="RM380",
                requires=(),
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="weights.parquet,heteroplasmy.parquet:vrs_id,vrs_spec",
                kind="addition",
                detail=(
                    "RM270: the minted VRS id and its version on the variant parquets, an indel's "
                    "spelling-independent identity. Null where `resolution.csv` records no id."
                ),
                item="RM270",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:proxy_rsid,proxy_loci",
                kind="addition",
                detail=(
                    "RM331: a study measured on an LD proxy names it, and `proxy_loci` carries the proxy's "
                    "resolved loci; `ld_pairs.parquet` is a new file for a module enriched with `ld-pairs`."
                ),
                item="RM331",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="weights.parquet,heteroplasmy.parquet:resolution_loci",
                kind="addition",
                detail=(
                    "RM364: the positional parquets carry the resolution rows behind each key, so "
                    "`reverse` gives back what the compile read."
                ),
                item="RM364",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="resolution_loci,proxy_loci",
                kind="addition",
                detail=(
                    "RM380: the locus struct is derived from `ResolutionRow`, so it gains `authority`, "
                    "`status`, `caid`, `placement_witness`, `placement_verdict`, `left_aligned`, "
                    "`authored_event`, `judged_coordinate` and `source_release`."
                ),
                item="RM380",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="resolution_loci,proxy_loci:source_loci",
                kind="addition",
                detail="RM387: the struct gains `source_loci`, every place the links answered an rsID at.",
                item="RM387",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:sample_size,sample_unit,n_cases",
                kind="addition",
                detail="RM325: the study's size, what it counts, and its case count.",
                item="RM325",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:phenotype_class;weights.parquet:outcome_lifespan,outcome_healthspan,outcome_exceptional",
                kind="addition",
                detail="RM326: the outcome a study measured, and the per-outcome flags it derives.",
                item="RM326",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:ancestry;weights.parquet:eur_only_evidence",
                kind="addition",
                detail="RM328: the ancestry a study was measured in, and the flag for European-only evidence.",
                item="RM328",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:age_min,age_max,age_of",
                kind="addition",
                detail="RM329: an age-stratified estimate's band.",
                item="RM329",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:stratum,stratum_level",
                kind="addition",
                detail="RM330: an estimate measured in one stratum names it.",
                item="RM330",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet,weights.parquet:effect_unit",
                kind="addition",
                detail="RM332: the unit a beta is stated in.",
                item="RM332",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="the binning kinds' parquets,pharm_variants.parquet,gwas_effects.parquet:doi",
                kind="addition",
                detail="RM336: the citing tables carry a `doi` beside `pmid`.",
                item="RM336",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="literature.parquet:fulltext_status",
                kind="addition",
                detail="RM258: how the fulltext question ended, null for not asked.",
                item="RM258",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="meta.parquet,meta_resolved.parquet",
                kind="addition",
                detail="RM28: two new files for a module carrying `meta.csv`.",
                item="RM28",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="model_organisms.parquet",
                kind="addition",
                detail="RM335: a new file for a module carrying `model_organisms.csv`.",
                item="RM335",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="locus_to_gene.parquet,colocalisations.parquet,consequences.parquet",
                kind="addition",
                detail="RM333: three new files for a module the Open Targets pass enriched.",
                item="RM333",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "`hla_alleles` loses two warnings 0.7.2 gave it: its 0.8-written verification record "
                    "read as stale there (0.7.2 hashed the module without `meta.csv`), so no closure was "
                    "read either. The warnings axis stays outside the recompile drivers."
                ),
                item="RM28",
            ),
        ],
        unmeasured=[
            "apoe_epsilon",
            "apoe_klvs_meta",
            "cpic_gene_pairs",
            "cyp2c19_star_alleles",
            "cyp2c9_warfarin_grch37",
            "hboc_palb2",
            "hfe_compound_het",
            "hfe_hemochromatosis",
            "longevity_studies",
            "model_organisms",
            "mt_common_deletion",
            "par_boundary",
            "pathogenic_clinvar",
            "pgx_slco1b1_simvastatin",
            "pleiotropy_tradeoff",
            "shox_par1",
        ],
        evidence=(
            "6 reference module(s) compiled under 0.7.2 and 0.8.0 from one spec root, both under polars "
            "1.44.2 on the BEFORE side, so the compiler is the only variable; modules moved per axis: "
            "content_signature 1/6, manifest_fields 6/6, parquet_bytes 6/6, parquet_schema 6/6, warnings 1/6. "
            "With polars held at 1.44.2 the same six move on every axis they move on here, so every byte "
            "move in this interval is the compiler's. The fixed-compiler sweep (0.8.0 under polars 1.44.2 "
            "and 2.1.0, all 22 examples) moved parquet_bytes 22/22 and nothing else: content_signature "
            "0/22. It explains no measured module on its own, so no `toolchain` change is declared; the "
            "toolchain move is real and lands on every module. `toolchain_differs` is the NORMAL case "
            "between this release and just-dna-lite, which stays on polars 1.x (polars-bio caps "
            "`polars<2`): one compiler, two toolchains, two digests, one content. Unmeasured rather than "
            "unchanged, because each commits a `resolution.csv` (or a `module_spec.yaml` key) written by "
            "0.8, which 0.7.2 refuses: apoe_epsilon, apoe_klvs_meta, cpic_gene_pairs, "
            "cyp2c19_star_alleles, cyp2c9_warfarin_grch37, hboc_palb2, hfe_compound_het, "
            "hfe_hemochromatosis, longevity_studies, model_organisms, mt_common_deletion, par_boundary, "
            "pathogenic_clinvar, pgx_slco1b1_simvastatin, pleiotropy_tradeoff, shox_par1. Example data "
            "moved too, and is not a compiler change: the 16 examples' resolution.csv were regenerated "
            "against ensembl-variation-2026_07_13-vep116.0, pathogenic_clinvar dropped a duplicate "
            "coordinate-only row (11:5226762 C>CAAAG, also authored as rs80356821), and cpic_gene_pairs' "
            "NUDT15 rs1457579126 row was re-anchored from 13:48040982 to 13:48040977."
        ),
    ),
    # Measured at the 0.8.2 cut (2026-11-07). `previous` is 0.8.0: 0.8.1 moved the enricher alone, so
    # 0.8.0 is the newest published compiler, and BEFORE was compiled by it (with format 0.8.0) from this
    # tree's `reference_examples/`. Same lock on both sides, polars 2.1.0, so no toolchain sweep.
    "0.8.2": ReleaseRecord(
        version="0.8.2",
        previous="0.8.0",
        axes={
            "parquet_schema": False,
            "parquet_bytes": False,
            "content_signature": False,
            "manifest_fields": False,
            "warnings": True,
        },
        manifest_fields=[],
        declared=[
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM414 rewords the two repeat-bin warnings (whole-number tiling, overlapping bins) so "
                    "they name the field the module names, `source_field`, where they said a consumer reads "
                    "RUC; RM415 rewords `bins_ungrounded` so it no longer says no bin cites when one does. "
                    "The old texts misstated some modules, so in substance this is a correction of a message. "
                    "It is declared an addition, as RM131's rewording was, because the warnings axis drives "
                    "no recompile and an unscoped `correction` would have a registry spend a PATCH per module "
                    "for a message: no manifest path can scope it to modules with repeat bins."
                ),
                item="RM414",
            ),
        ],
        evidence=(
            "22 reference module(s) compiled under 0.8.0 and 0.8.2 from one spec root, so the compiler is "
            "the only variable; modules moved per axis: content_signature 0/22, manifest_fields 0/22, "
            "parquet_bytes 0/22, parquet_schema 0/22, warnings 2/22. The two are fmr1_cgg_repeat and "
            "htt_repeat_expansion: RM414 rewords both repeat-bin warnings so they name the field the "
            "module names (FORMAT/REPCN) instead of saying a consumer reads RUC; same findings, same "
            "count, new text. RM415's `bins_ungrounded` rewording reaches no reference module. The "
            "warnings axis drives no recompile."
        ),
    ),
    # Measured at the 0.8.3 cut (2026-11-09). `previous` is 0.8.2, the newest published compiler, and
    # BEFORE was compiled by it (with format 0.8.2) from this tree's `reference_examples/`. Same lock on
    # both sides, polars 2.1.0 and Python 3.14.8 recorded by every module, so no toolchain sweep.
    "0.8.3": ReleaseRecord(
        version="0.8.3",
        previous="0.8.2",
        # A measured zero, with its denominator in `evidence`. RM422's new `derived_row_orphan` arm is
        # the one change a compile could print, and no reference module carries an orphaned
        # `resolution.csv` row; RM423 changes what a writer of `verification.json` keeps, which the
        # compiler only reads.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "22 reference module(s) compiled under 0.8.2 and 0.8.3 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/22, "
            "manifest_fields 0/22, parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22"
        ),
    ),
    # Measured at the 0.8.4 cut (2026-11-11). `previous` is 0.8.3, the newest published compiler, and
    # BEFORE was compiled by it (with format 0.8.3) from this tree's `reference_examples/`. The lock
    # moved since 0.8.3 (the weekly dependency bump: 37 versions, huggingface-hub 2.4.0 among them),
    # but not polars, and BEFORE was pinned to the locked polars and Python: every module on both sides
    # records polars 2.1.0 and Python 3.14.8, so no toolchain sweep.
    "0.8.4": ReleaseRecord(
        version="0.8.4",
        previous="0.8.3",
        # A measured zero, with its denominator in `evidence`. The compiler's source did not change
        # (it moves for its format floor only); RM425 rewords one field description, which no compiled
        # output carries, and RM426, RM427 and RM428 are enricher-only.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "22 reference module(s) compiled under 0.8.3 and 0.8.4 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/22, "
            "manifest_fields 0/22, parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22"
        ),
    ),
    # Measured at the 0.8.5 cut (2026-11-12). `previous` is 0.8.4, the newest published compiler, and
    # BEFORE was compiled by it (with format 0.8.4) from this tree's `reference_examples/`, pinned to the
    # locked polars and Python: every module on both sides records polars 2.1.0 and Python 3.14.8, so
    # no toolchain sweep. The lock moved since 0.8.4 only in the enricher's tenacity floor (RM436).
    "0.8.5": ReleaseRecord(
        version="0.8.5",
        previous="0.8.4",
        # A measured zero, with its denominator in `evidence`. The compiler's source did not change
        # (it moves for its format floor only). RM434 rewords `StudyRow.stat_significance`'s
        # description: measured, it moves one line of `describe studies.csv` and appears in no
        # compiled manifest or parquet. RM432, RM436 and RM438 are enricher-only. RM438 corrects the
        # derivation of `resolution.csv`, an enricher output this record does not measure (the sweep
        # compiles the injected table as it stands); the CHANGELOG declares it.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "22 reference module(s) compiled under 0.8.4 and 0.8.5 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/22, "
            "manifest_fields 0/22, parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22"
        ),
    ),
    # Measured at the 0.8.6 cut (2026-11-13). `previous` is 0.8.5, the newest published compiler, and
    # BEFORE was compiled by it (with format 0.8.5) from this tree's `reference_examples/`, pinned to the
    # locked polars and Python: every module on both sides records polars 2.1.0 and Python 3.14.8, so
    # no toolchain sweep. The lock did not move since 0.8.5 beyond the three workspace versions.
    "0.8.6": ReleaseRecord(
        version="0.8.6",
        previous="0.8.5",
        # A measured zero, with its denominator in `evidence`. The compiler's source did not change
        # (it moves for its format floor only). RM439 rewords `VariantRow.stat_significance`'s
        # description: measured, it moves one line of `describe variants.csv` and appears in no
        # compiled manifest or parquet. RM440 is an enricher log line on `enrich --rederive`, and
        # writes nothing to any table.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "22 reference module(s) compiled under 0.8.5 and 0.8.6 from one spec root, so the "
            "compiler is the only variable; modules moved per axis: content_signature 0/22, "
            "manifest_fields 0/22, parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22"
        ),
    ),
    # Measured at the 0.8.9 cut (2026-11-18). `previous` is 0.8.6: 0.8.7 and 0.8.8 moved the enricher
    # alone, so 0.8.6 is the newest published compiler. This entry is the only change to format in 0.8.9
    # (no vocabulary or model moved), and format moves to 0.8.9 to carry it. BEFORE was compiled by
    # compiler 0.8.6 (with format 0.8.6) from this tree's `reference_examples/`, pinned to the locked
    # polars and Python: every module on both sides records polars 2.1.0 and Python 3.14.8, so no
    # toolchain sweep. The lock moved since 0.8.6 (the 2026-11-17 dependency bump, duckdb among it), but
    # not polars and not Python.
    #
    # Two measurements, and the record states both. The gate's sweep compiles this tree's 22 examples
    # under both compilers; 0.8.6 refuses `pathogenic_clinvar` (RM449's restored coordinate row
    # collides with the rsID row's expansion, the loud case), so the one example the correction reaches
    # is unmeasured there. A second sweep, rooted at `v0.8.8`'s `pathogenic_clinvar` spec (before the
    # restore) and compiled by the same two compilers, measures it: that is where the four manifest
    # fields below come from, and why the gate notes them as declared and not seen. RM447 rewords a
    # refusal only (a module refused writes no artifact); RM446, RM448 and RM452 are enricher-only.
    "0.8.9": ReleaseRecord(
        version="0.8.9",
        previous="0.8.6",
        axes={
            "parquet_schema": False,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=[
            "compilation.expanded_keys",
            "compilation.expanded_rows",
            "compilation.resolution_subjects",
            "stats.weights_rows",
        ],
        declared=[
            DeclaredChange(
                axis="parquet_bytes",
                target="weights.parquet",
                kind="correction",
                detail=(
                    "RM449: at one position an insertion and a deletion hold the same allele strings "
                    "(`C/CT` is one inserted T on `C>CT` and one deleted T on `CT>C`), and the fill put "
                    "an rsID row's claim on both events. It now fills only the spellings a second source "
                    "placed as `same_event` in `resolution.csv`; witnessed both ways, asked of no second "
                    "source, or `undecided` on both, both stay as before. A CORRECTION: an artifact "
                    "compiled earlier may "
                    "carry the claim on the event it is not about, and a consumer holding that event "
                    "matches it. Measured on `v0.8.8`'s `pathogenic_clinvar`: `rs80356821` and "
                    "`rs193922563` lose the mirrored insertion, two `weights.parquet` rows fewer. The "
                    "registry found it in 2 of 69 published modules (`superhuman@2.4.1` `rs766212849`, "
                    "`thrombophilia@2.0.1` `rs1572088853`)."
                ),
                item="RM449",
                # A necessary condition: the fill runs only where a resolution table with rows was
                # applied, and `expanded_keys` is null wherever none was. The reach is narrower (an rsID
                # row whose genotype one mirrored site hosts both ways).
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="stats.weights_rows",
                kind="correction",
                detail=(
                    "RM449: the `weights.parquet` row count, which counted the rows the fill no longer "
                    "writes. 338 to 336 on `v0.8.8`'s `pathogenic_clinvar`."
                ),
                item="RM449",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.resolution_subjects",
                kind="correction",
                detail="RM449: counted after the expansion, so it moves with the rows above (338 to 336).",
                item="RM449",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.expanded_keys",
                kind="correction",
                detail=(
                    "RM449: an rsID settled onto one spelling is no longer an expansion, so the count "
                    "of expanded keys falls (11 to 9 on `v0.8.8`'s `pathogenic_clinvar`)."
                ),
                item="RM449",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.expanded_rows",
                kind="correction",
                detail="RM449: the rows those keys became, 22 to 18 on the same module.",
                item="RM449",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="weights.parquet and the positional tables' parquets:resolution_loci",
                kind="addition",
                detail=(
                    "RM451: `resolution_loci` was null both where a row's own cells answer (RM364) and "
                    "where the module's table files nothing under the row's key, and `reverse` read the "
                    "second as the first and wrote a table row the table never had. A module that read "
                    "a table now writes `[]` for a key with no positioned locus on its build. Declared "
                    "an addition, as RM380's `weights.parquet` change in 0.8.0 was: no value a row "
                    "states changes and reverse gives back the same table; the cell gains a state it "
                    "could not express. Measured: `cyp2c9_warfarin_grch37`, 12 `pharm_variants` rows."
                ),
                item="RM451",
                # Unstated, not `expanded_keys`: the cell is written wherever a table was read, a
                # header-only one included, and such a module stamps `expanded_keys` null (measured at
                # the cut: a header-only table writes `[]` beside `expanded_keys: null`).
                requires=None,
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM449's sentence, once per rsID at a mirrored site, in both modes and never "
                    "escalated. No new code: each sentence borrows the existing code of what the row "
                    "became, `rsid_no_hosting_locus` where no position is written and "
                    "`rsid_expanded_to_multiple_loci` where one or more loci are filled, until 0.9 adds "
                    "`rsid_genotype_reads_as_two_events`; meanwhile a site narrowed to one locus counts as "
                    "an expansion in `warnings_summary`. Measured: `hboc_palb2` gains two sentences; on "
                    "`v0.8.8`'s `pathogenic_clinvar` eleven replace two of the expansion sentences, and "
                    "`warnings_summary`'s `rsid_expanded_to_multiple_loci` goes from 11 to 20."
                ),
                item="RM449",
                requires=("compilation.expanded_keys",),
            ),
        ],
        unmeasured=["pathogenic_clinvar"],
        evidence=(
            "22 reference module(s) compiled under 0.8.6 and 0.8.9 from one spec root, so the compiler "
            "is the only variable; 21 measured on both sides, modules moved per axis: content_signature "
            "0/21, manifest_fields 0/21, parquet_bytes 1/21 (cyp2c9_warfarin_grch37, RM451), "
            "parquet_schema 0/21, warnings 1/21 (hboc_palb2, RM449). Unmeasured rather than unchanged: "
            "pathogenic_clinvar, whose restored coordinate row 11:5226762 C>CAAAG 0.8.6 refuses as "
            "`Duplicate (variant, genotype)` beside rs80356821's expansion (RM449's loud case). A second "
            "sweep, the same two compilers over v0.8.8's pathogenic_clinvar spec (before the restore), "
            "measures it: content_signature 0/1, manifest_fields 1/1 (compilation.expanded_keys 11 to 9, "
            "compilation.expanded_rows 22 to 18, compilation.resolution_subjects 338 to 336, "
            "stats.weights_rows 338 to 336), parquet_bytes 1/1, parquet_schema 0/1, warnings 1/1. The "
            "record's manifest_fields and its manifest_fields axis come from that second sweep."
        ),
    ),
    # Measured at the 0.8.10 cut (2026-11-19). `previous` is 0.8.9, the newest published compiler, and
    # BEFORE was compiled by it (with format 0.8.9) from this tree's `reference_examples/`, pinned to the
    # locked polars and Python: every module on both sides records polars 2.1.0 and Python 3.14.8, so no
    # toolchain sweep. The lock did not move since 0.8.9 beyond the three workspace versions. Format's
    # source did not change except this entry, which it carries.
    #
    # Two measurements, and the record states both. The gate's sweep over this tree's 22 examples is a
    # measured zero: the one example RM453 bears on, `pathogenic_clinvar`, records `same_event` on the
    # deletion at its mirrored site (an online table), which 0.8.9 and 0.8.10 read alike. A second sweep,
    # rooted at `v0.8.8`'s `pathogenic_clinvar` spec (no authored coordinate row at the site) with
    # `rs80356821`'s two `placement_verdict` cells set to `unplaced`, as an offline enrich writes them,
    # and compiled by the same two compilers, measures the correction: the axes and manifest fields below
    # come from it, which is why the gate notes them as declared and not seen. RM456 reaches only a
    # `logs/` directory that may be listed but not searched, which no example carries; RM455 is
    # enricher-only.
    "0.8.10": ReleaseRecord(
        version="0.8.10",
        previous="0.8.9",
        axes={
            "parquet_schema": False,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=[
            "compilation.expanded_keys",
            "compilation.expanded_rows",
            "compilation.fully_resolved",
            "compilation.resolution_subjects",
            "stats.weights_rows",
        ],
        declared=[
            DeclaredChange(
                axis="parquet_bytes",
                target="weights.parquet,annotations.parquet",
                kind="correction",
                detail=(
                    "RM453: 0.8.9's RM449 left an rsID row unpositioned where the second source recorded "
                    "`unplaced` on both spellings of a mirrored insertion and deletion, reading it as "
                    "witnessed neither. `unplaced` on every spelling says only that the witness filed no "
                    "counterpart under the rsID (ClinVar files only some variants, and some under an rsID "
                    "dbSNP since merged), so it is no evidence for either spelling. Both are filled again, "
                    "as before 0.8.9, under a sentence naming RM453; a site witnessed `same_event` on one "
                    "spelling still fills only that one. A CORRECTION: an artifact compiled by 0.8.9 may "
                    "carry such a row with no position, so no subject matches its claim. Measured on "
                    "`v0.8.8`'s `pathogenic_clinvar` with `rs80356821`'s verdicts `unplaced`: one row "
                    "becomes two, on `11:5226762` `C>CAAAG` and `CAAAG>C`, in `weights.parquet` and "
                    "`annotations.parquet`. Only a module compiled without `--strict` can hold it, since "
                    "0.8.9 refuses the row under `--strict`."
                ),
                item="RM453",
                # A necessary condition, as for RM449's: the fill runs only where a resolution table with
                # rows was applied. The reach is narrower (an rsID row at a mirrored site with no
                # `same_event` verdict, compiled by 0.8.9 without `--strict`).
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="stats.weights_rows",
                kind="correction",
                detail="RM453: the `weights.parquet` row count, 336 to 337 on the module above.",
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.resolution_subjects",
                kind="correction",
                detail="RM453: counted after the expansion, so it moves with the rows above (336 to 337).",
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.expanded_keys",
                kind="correction",
                detail=(
                    "RM453: an rsID filled on both spellings is an expansion again, so the count of "
                    "expanded keys rises (9 to 10 on the module above)."
                ),
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.expanded_rows",
                kind="correction",
                detail="RM453: the rows those keys became, 18 to 20 on the same module.",
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.fully_resolved",
                kind="correction",
                detail=(
                    "RM453: false while 0.8.9 left the row unpositioned, true once it is filled, on the "
                    "module above and on this tree's `pathogenic_clinvar` with the same two cells."
                ),
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM453's sentence, once per rsID at such a site, in both modes and never escalated, "
                    "under the borrowed `rsid_expanded_to_multiple_loci` until 0.9. It replaces RM449's "
                    '"neither is filled and the position remains unset" sentence, which was counted under '
                    "`rsid_no_hosting_locus`. Measured on the module above: that sentence goes, RM453's and "
                    "an expansion sentence arrive, and `warnings_summary` moves `rsid_no_hosting_locus` 1 "
                    "to 0 and `rsid_expanded_to_multiple_loci` 19 to 21."
                ),
                item="RM453",
                requires=("compilation.expanded_keys",),
            ),
        ],
        evidence=(
            "22 reference module(s) compiled under 0.8.9 and 0.8.10 from one spec root, so the compiler is "
            "the only variable; modules moved per axis: content_signature 0/22, manifest_fields 0/22, "
            "parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22. A second sweep, the same two "
            "compilers over v0.8.8's pathogenic_clinvar spec with rs80356821's two placement_verdict "
            "cells set to unplaced (as an offline enrich writes them), measures RM453's correction: "
            "content_signature 0/1, manifest_fields 1/1 (compilation.expanded_keys 9 to 10, "
            "compilation.expanded_rows 18 to 20, compilation.fully_resolved false to true, "
            "compilation.resolution_subjects 336 to 337, stats.weights_rows 336 to 337), parquet_bytes 1/1 "
            "(weights.parquet and annotations.parquet 336 to 337 rows), parquet_schema 0/1, warnings 1/1. "
            "The same two cells on this tree's pathogenic_clinvar spec move parquet_bytes, warnings and "
            "compilation.fully_resolved only, because its authored coordinate row 11:5226762 C>CAAAG "
            "picks the insertion. The record's manifest_fields and its axes come from the second sweep."
        ),
    ),
    # Measured at the 0.9.0 cut (2026-11-19) and again at the redone cut (2026-11-26, after the rescope;
    # PyPI's latest then 0.8.10, the same result). `previous` is 0.8.10, the newest cut compiler, and BEFORE was compiled by it (with format 0.8.10, at
    # `65cfa25b`) from this tree's `reference_examples/`, pinned to the locked polars and Python: every
    # module on both sides records polars 2.1.0 and Python 3.14.8, so no toolchain sweep. The lock did not
    # move since 0.8.10 beyond the three workspace versions. A measured zero, with its denominator in
    # `evidence`: the compiler's source did not change in 0.9 (it moves for its format floor only), and
    # format's changes are `snapshot.parse_release` and `is_whole_build`, which no compile calls. The record measures compiled
    # output only, so what the enricher writes is stated in `evidence` from a separate measurement (round
    # 2's item B), which no axis here covers.
    "0.9.0": ReleaseRecord(
        version="0.9.0",
        previous="0.8.10",
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "22 reference module(s) compiled under 0.8.10 and 0.9.0 from one spec root, so the compiler "
            "is the only variable; modules moved per axis: content_signature 0/22, manifest_fields 0/22, "
            "parquet_bytes 0/22, parquet_schema 0/22, warnings 0/22. Enrich, measured apart (outside these "
            "axes): on five reference examples (pathogenic_clinvar, apoe_epsilon, hboc_palb2, "
            "hfe_hemochromatosis, shox_par1), online with warm caches, run both as shipped and with "
            "resolution.csv removed, 0.9's `enrich` without the new arguments (no `clients`, `sequences` or "
            "`rsid_index`) wrote byte-identical files to 0.8.10's, clock fields aside. `content_signature` "
            "was equal in all 10 pairs. `artifact.digest` differed in 3 of 5 examples only through enrich "
            "timestamps carried into parquet cells; cross-compiling showed both compilers give the same "
            "digest for the same input. Clock fields set aside: verification.json produced_at and every "
            "record's checked_at, clin_sig_authority_calls.csv and clin_sig_concordance.csv checked_at, "
            "licensing.csv fetched_at. Its limits: the live sources reached were dbSNP and the reference "
            "sequence; no run reached live Ensembl, gnomAD or the GRCh37 diagnosis; no rsID index was "
            "present. Since RM466 a test holds the claim: a fixed offline input reaching the Ensembl "
            "snapshot, the ClinVar witness, dbSNP and the sequence is enriched under a fixed clock and "
            "compared byte for byte with goldens recorded from v0.8.10. The compile half was measured "
            "again at the redone cut (2026-11-26, after the rescope), with the same result."
        ),
    ),
    "0.10.0": ReleaseRecord(
        version="0.10.0",
        previous="0.9.0",
        axes={
            "parquet_schema": False,
            "parquet_bytes": False,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": False,
        },
        manifest_fields=["panel_provenance"],
        declared=[
            DeclaredChange(
                axis="manifest_fields",
                target="panel_provenance",
                kind="addition",
                detail=(
                    "RM265: the manifest carries a module's `panel_provenance:` block (the requested genes, the "
                    "unmatched ones, the significance filter and the reference pin). Every 0.10 manifest has the "
                    "key, null where the module states no block, so the field path appears on every recompile; "
                    "nothing an earlier artifact published changes. A 0.9 reader ignores the key."
                ),
                item="RM265",
            ),
        ],
        evidence=(
            "22 reference module(s) compiled under 0.9.0 and 0.10.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/22, manifest_fields 22/22, parquet_bytes "
            "0/22, parquet_schema 0/22, warnings 0/22. Re-measured at the re-cut (2026-12-04), both sides on "
            "polars 2.2.0, the lock's (the first cut's measurement held 2.1.0 on both sides, after an unpinned "
            "BEFORE had moved every digest under `toolchain_differs`); no digest moved. The panel_provenance key is new, "
            "present as null. No reference module states one of 0.10's new authored fields (`effect_direction`, "
            "the two conclusion registers, `panel_provenance:`), so a module that does moves `content_signature` "
            "by its own edit (RM435, RM302, RM265). RM460 and desk #469 change warning counts on mirrored sites "
            "absent from this corpus. RM294/RM498 and RM350 change enricher inputs, as can RM471. RM385 and "
            "S167 add offline sequence and FASTA index routes, RM468 caches live answers, and RM399/RM441 "
            "describe derived-table changes. None changes these fixed-input compilations."
        ),
    ),
    "0.11.0": ReleaseRecord(
        version="0.11.0",
        previous="0.10.0",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": False,
            "warnings": False,
        },
        manifest_fields=[],
        declared=[
            DeclaredChange(
                axis="parquet_schema",
                target="haplotypes.parquet,heteroplasmy.parquet,pharm_variants.parquet,weights.parquet:resolution_loci",
                kind="addition",
                detail=(
                    "RM501: each placement in the `resolution_loci` struct gains `dbsnp_history_release`, the "
                    "dbSNP history release that placed a merged or unsupported rsID offline. Null on every "
                    "placement the history lane did not make, so an earlier artifact's placements carry no "
                    "value that changes; the struct has one more field."
                ),
                item="RM501",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:proxy_loci",
                kind="addition",
                detail=(
                    "RM501: the same `dbsnp_history_release` field on a study's proxy placements, which share "
                    "the struct."
                ),
                item="RM501",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="literature.parquet:supplementary_files",
                kind="addition",
                detail=(
                    "RM496: `literature.parquet` carries `supplementary_files`, whether the source reports "
                    "supplementary material for the article (a fulltext miss settles a quote only when it is "
                    "false). Null when unknown, as on every row a pre-0.11 enrichment wrote."
                ),
                item="RM496",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="parquet_bytes",
                kind="addition",
                detail=(
                    "The same three additions, measured as bytes: every module carrying a placement struct "
                    "or a literature table moved `artifact.digest` (20 of the 22 reference modules) while "
                    "`content_signature` stayed put. Both sides were compiled on polars 2.2.0, so the "
                    "toolchain played no part."
                ),
                item="RM501",
            ),
        ],
        evidence=(
            "22 reference module(s) compiled under 0.10.0 and 0.11.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/22, manifest_fields 0/22, parquet_bytes "
            "20/22, parquet_schema 20/22, warnings 0/22. Both sides on polars 2.2.0 and Python 3.14.8, the "
            "lock's, the BEFORE side from the published 0.10.0 wheels. The schema moves are exactly the "
            "`dbsnp_history_release` struct field (haplotypes 6, weights 13, pharm_variants 2, heteroplasmy 2, "
            "studies' proxy_loci 14 modules) and `literature.parquet:supplementary_files` (3 modules); "
            "hla_alleles and htt_repeat_expansion carry neither and did not move. RM501's withdrawn refusal, RM502's "
            "ambiguous-pick refusal and RM474's and RM481's compile warnings fire on rows absent from this corpus; "
            "RM501's placements, RM472, RM475, RM505 and RM459 change enricher inputs or checks, not these "
            "fixed-input compilations."
        ),
    ),
    "0.12.0": ReleaseRecord(
        version="0.12.0",
        previous="0.11.0",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=["compilation.resolution_misses", "scoring"],
        declared=[
            DeclaredChange(
                axis="manifest_fields",
                target="scoring",
                kind="addition",
                detail=(
                    "RM542: the manifest gains `scoring`, what a module's prediction models state: a bound model's "
                    "Catalog comparison and effective signature, and the count of analytic references. The key is "
                    "new and null on a module that carries no model, so on every module an earlier release compiled."
                ),
                item="RM542",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.resolution_misses",
                kind="addition",
                detail=(
                    "RM507, taken in at the re-cut (D22): the manifest carries the canonical rsIDs a compile left "
                    "unplaced with the snapshot and dbSNP history answers about them, so strict's refusal survives "
                    "reverse. Present on all 24 reference modules, empty where nothing missed; it sits outside the "
                    "Merkle root, so no parquet and no `artifact.digest` moved."
                ),
                item="RM507",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM539 and RM557, taken in at the re-cut (D22): `variant_without_study` (apoe_klvs_meta, "
                    "cyp2d6_structural, hboc_palb2, shox_par1) and `population_without_ancestry` (apoe_klvs_meta, "
                    "grch37_build, longevity_studies, pleiotropy_tradeoff), seven reference modules in all. Both "
                    "codes are new closed members, so a 0.11 manifest reader refuses such a module "
                    "(INTEGRATION_0_12 § 1). The warnings axis stays outside the recompile drivers."
                ),
                item="RM539",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="haplotypes.parquet,heteroplasmy.parquet,pharm_variants.parquet,weights.parquet:resolution_loci",
                kind="addition",
                detail=(
                    "RM547: each placement in the `resolution_loci` struct gains `rsid_status` and `fetched_at`, "
                    "dbSNP's recorded verdict on the rsID and the date it was read, so a module held only as an "
                    "artifact can repeat a dated withdrawal offline. No value an earlier artifact carried changes."
                ),
                item="RM547",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:proxy_loci",
                kind="addition",
                detail="RM547: the same two fields on a study's proxy placements, which share the struct.",
                item="RM547",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="meta.parquet:link,phenotype,phenotype_id,training_ancestry,versus,weight_coverage_floor",
                kind="addition",
                detail=(
                    "RM542: `meta.parquet` gains the six columns that state a prediction model's outcome, its link "
                    "and what it was trained on. Null on every row that describes no model."
                ),
                item="RM542",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="meta.parquet:members_key",
                kind="correction",
                detail=(
                    "RM543: `members_key` spells each value in its key form (a gene or a phenotype label in one "
                    "case, an unphased genotype sorted, a number written once), so two spellings of one member "
                    "are one key. Three of the four reference modules carrying `meta.csv` hold a value that moved."
                ),
                item="RM543",
                requires=("meta_selectors",),
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="parquet_bytes",
                kind="addition",
                detail=(
                    "The schema additions above, measured as bytes: every module carrying a placement struct or a "
                    "`meta.csv` moved `artifact.digest` (21 of the 22 reference modules) while `content_signature` "
                    "stayed put. Both sides ran polars 2.2.0, so the toolchain played no part."
                ),
                item="RM547",
            ),
        ],
        unmeasured=["hirisplex", "metaprs_cad"],
        evidence=(
            "22 reference module(s) compiled under 0.11.0 and 0.12.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/22, manifest_fields 22/22, parquet_bytes "
            "21/22, parquet_schema 21/22, warnings 0/22; unmeasured rather than unchanged, with no output under "
            "0.11.0: hirisplex and metaprs_cad, which use tables new in 0.12. Both sides on polars 2.2.0 and Python "
            "3.14.8, under the cut lock's third-party versions, the BEFORE side from the published 0.11.0 wheels. "
            "The schema moves are exactly `rsid_status` and `fetched_at` in the placement structs (haplotypes 6, "
            "weights 13, pharm_variants 2, heteroplasmy 2, studies' proxy_loci 14 modules) and six new columns in "
            "`meta.parquet` (4 modules); htt_repeat_expansion carries neither and did not move. The only value "
            "that moved is `meta.parquet:members_key`, on apoe_klvs_meta, cpic_gene_pairs and hla_alleles. RM517 "
            "narrows the compile warning `panel_unmatched_has_rows` to rows under the block's significance, and no "
            "reference module states a `panel_provenance:` block. RM564 withholds the orphan findings of a table "
            "with a load error, which no reference module has. `rsid_retracted_but_placed` (RM546) and "
            "`duplicate_row_by_spelling` (RM543) fire on rows absent from this corpus. Outside it, RM543 hashes a drug "
            "name lower-case, so a module that wrote a drug with a capital gets a new `content_signature` on a "
            "recompile; no reference module does. The re-cut (D22) was measured against the first cut, f98c7a87, with "
            "`.claude/compare-builds.py` over all 24 reference modules: no file and no digest moved; "
            "`compilation.resolution_misses` (RM507) was added on 24 of 24 and the two new warning codes on 7, "
            "which the 0.11.0 side never had, so warnings now moved on 7 of the 22 measured modules. RM536's "
            "placement and RM512's widened `rsid_ambiguous` reach no reference module."
        ),
    ),
    # Measured at the 0.12.1 cut (2026-12-21). `previous` is 0.12.0, the newest published compiler, and BEFORE
    # was compiled by it from this tree's `reference_examples/`, pinned to the lock's third-party versions: every
    # module on both sides records polars 2.2.0 and Python 3.14.8, so no toolchain sweep.
    "0.12.1": ReleaseRecord(
        version="0.12.1",
        previous="0.12.0",
        # A measured zero, with its denominator in `evidence`. A declaration needs an axis the record says
        # moved, and none did here: RM577's position on an `RS…`-keyed row, RM578's `effect_unit`, and the
        # warnings of RM578, RM579, RM590 and RM596 reach modules the corpus does not hold, so the CHANGELOG
        # and INTEGRATION_0_12 declare them, as 0.8.5's CHANGELOG declared RM438.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "24 reference module(s) compiled under 0.12.0 and 0.12.1 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/24, manifest_fields 0/24, parquet_bytes "
            "0/24, parquet_schema 0/24, warnings 0/24. No reference module carries an `RS…`-spelled resolution "
            "key, a study placed only by its lead rsID, a header-only or doubled `resolution.csv`, or a CPIC "
            "haplotype table whose sites lack an authored `ref`, so none of the corrections the CHANGELOG declares "
            "reaches the corpus. RM585, RM591, RM592, RM595, RM597, RM606 and RM612 are enricher-only."
        ),
    ),
    # Measured at the 0.12.3 cut (2026-12-22). No compiler 0.12.2 exists (0.12.2 moved the enricher alone), so
    # `previous` is 0.12.1, the newest published compiler, and BEFORE was compiled by it from this tree's
    # `reference_examples/`, pinned to the lock's third-party versions.
    "0.12.3": ReleaseRecord(
        version="0.12.3",
        previous="0.12.1",
        # A measured zero. RM621 narrows `conclusion_names_other_genotype` on rows the corpus does not hold, and
        # RM619 changes what `scaffold` writes, which no compile reads.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "24 reference module(s) compiled under 0.12.1 and 0.12.3 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/24, manifest_fields 0/24, parquet_bytes "
            "0/24, parquet_schema 0/24, warnings 0/24. RM621's narrowed `conclusion_names_other_genotype` fires "
            "the same findings over the corpus, and RM619 changes only what `scaffold` writes. RM617, RM618, "
            "RM622, RM623, RM626, RM627, RM629, RM630, RM631 and S244 are enricher-only."
        ),
    ),
    # Measured at the 0.13.0 cut (2026-12-23). `previous` is 0.12.3, the newest published compiler; BEFORE was
    # compiled by it from this tree's `reference_examples/` under the lock's third-party versions (polars 2.2.0,
    # Python 3.14.8 on both sides), so no toolchain sweep.
    "0.13.0": ReleaseRecord(
        version="0.13.0",
        previous="0.12.3",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": True,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=["verification.checks"],
        declared=[
            DeclaredChange(
                axis="content_signature",
                target="content_signature",
                kind="correction",
                detail=(
                    "RM545 part 1: a DOI is hashed through `spelling.doi_key` and every `keys.CURIE_COLUMNS` cell "
                    "through `keys.key_curie`, so two spellings of one work or one term are one identity (D5). "
                    "Seven reference modules carry a cell spelled off its key form and moved: grch37_build, "
                    "hirisplex, hla_alleles, htt_repeat_expansion, longevity_studies, metaprs_cad, model_organisms."
                ),
                item="RM545",
            ),
            DeclaredChange(
                axis="parquet_schema",
                target="studies.parquet:variant_loci",
                kind="addition",
                detail=(
                    "RM604: `studies.parquet` gains `variant_loci`, a study lead's placements in `proxy_loci`'s "
                    "struct, so reverse restores them from the artifact when no variant table carries the key. "
                    "Written on every `studies.parquet`, all null where another table carries the key; the 14 "
                    "reference modules carrying `studies.csv` all gained it."
                ),
                item="RM604",
            ),
            DeclaredChange(
                axis="parquet_bytes",
                target="parquet_bytes",
                kind="addition",
                detail=(
                    "The `variant_loci` addition above, measured as bytes: exactly the 14 modules whose "
                    "`studies.parquet` gained the column moved `artifact.digest`; no other parquet moved."
                ),
                item="RM604",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="verification.checks",
                kind="addition",
                detail=(
                    "RM560: each verification record gains `drafted_copies`, the rows a check skipped as copies of "
                    "the release they were drafted from; null where no row provenance applies, which is every "
                    "record in the corpus. 18 modules carry verification records and all 18 moved. A 0.12 reader "
                    '(`extra="forbid"`) refuses them (INTEGRATION_0_13 § 1).'
                ),
                item="RM560",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM593: `haplotype_site_without_ref` names cpic_gene_pairs' NUDT15 and TPMT sites with a null "
                    "`ref` (a new closed member, INTEGRATION_0_13 § 1)."
                ),
                item="RM593",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM605: `study_effect_units_disagree` names longevity_studies' rs10455872, whose study rows "
                    "state four units after whitespace is collapsed (a new closed member)."
                ),
                item="RM605",
            ),
        ],
        evidence=(
            "24 reference module(s) compiled under 0.12.3 and 0.13.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 7/24, manifest_fields 18/24, parquet_bytes "
            "14/24, parquet_schema 14/24, warnings 2/24. The schema and byte moves are exactly "
            "`studies.parquet:variant_loci` on the 14 modules carrying studies; the only manifest field that moved "
            "is `verification.checks`; the warnings are cpic_gene_pairs (RM593) and longevity_studies (RM605). "
            "RM601's ALTs and `symbolic_deletion_spellable`, RM634's code and RM639 reach no reference module. "
            "RM544 and review round 1's C5 retype and replace asserts with the same checks, and moved nothing."
        ),
    ),
    # Measured at the 0.13.1 cut (2026-12-24). `previous` is 0.13.0, the newest published compiler; BEFORE was compiled by
    # it from this tree's `reference_examples/` under the lock's third-party versions, the same on both sides.
    "0.13.1": ReleaseRecord(
        version="0.13.1",
        previous="0.13.0",
        axes={
            "parquet_schema": False,
            "parquet_bytes": False,
            "content_signature": False,
            "manifest_fields": False,
            "warnings": True,
        },
        manifest_fields=[],
        declared=[
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM636: `haplotype_site_without_ref` now fires where a skipped fill leaves a needed reference "
                    'empty, once per module, saying "no fill ran": cyp2c9_warfarin_grch37 names its two CYP2C9 '
                    "sites. The code is not new, so no reader breaks; the warnings axis stays outside the recompile "
                    "drivers."
                ),
                item="RM636",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    'RM649: `diplotype_phase_ambiguous` qualifies "a phased consumer resolves it" with "where the '
                    'sites share one phase set"; hfe_compound_het carries the reworded finding, same code, which the '
                    "sweep reads as one finding removed and one added."
                ),
                item="RM649",
            ),
        ],
        evidence=(
            "24 reference module(s) compiled under 0.13.0 and 0.13.1 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/24, manifest_fields 0/24, parquet_bytes "
            "0/24, parquet_schema 0/24, warnings 2/24. The warnings are cyp2c9_warfarin_grch37 (RM636) and "
            "hfe_compound_het (RM649). RM664 changes only a compile given authority keys to strip, and the sweep "
            "passes none. cyp2c9_warfarin_grch37's `positional_rows_unjoinable` and cpic_gene_pairs' "
            "`haplotype_site_without_ref` findings read the same on both sides (RM632, RM635); no module carries "
            "`source_row_unused` or `source_terms_unrecorded` (RM655). RM657's wording reaches no "
            "`manifest.verification.checks` until a module is re-enriched, and none was. The rest are enricher-only."
        ),
    ),
    # Measured at the 0.14.0 cut (2026-12-25). `previous` is 0.13.1, the newest published compiler (PyPI, format and
    # compiler both at 0.13.1). The spec root is v0.13.1's `reference_examples/` (`git archive v0.13.1`), not this
    # tree's: published 0.13.1 refuses all 26 of this tree's specs, each stating RM652's `species` under
    # `extra="forbid"`, so BEFORE could not be built from them. Both sides compiled the tag's 24 specs under the lock's
    # third-party versions (polars 2.2.0, Python 3.14.8), so the compiler is the only variable and no toolchain sweep.
    # The script is `data/interim/sweep-0.14.0/sweep-run.sh` in the cut worktree.
    "0.14.0": ReleaseRecord(
        version="0.14.0",
        previous="0.13.1",
        axes={
            "parquet_schema": False,
            "parquet_bytes": False,
            "content_signature": False,
            "manifest_fields": True,
            "warnings": True,
        },
        manifest_fields=[
            "compilation.diplotype_ambiguities.hfe.groups",
            "compilation.diplotype_pairs.apoe.placeable",
            "compilation.diplotype_pairs.apoe.total",
            "compilation.diplotype_pairs.cyp2c19.placeable",
            "compilation.diplotype_pairs.cyp2c19.total",
            "compilation.diplotype_pairs.cyp2c9.placeable",
            "compilation.diplotype_pairs.cyp2c9.total",
            "compilation.diplotype_pairs.hfe.placeable",
            "compilation.diplotype_pairs.hfe.total",
            "compilation.diplotype_pairs.kl.placeable",
            "compilation.diplotype_pairs.kl.total",
            "compilation.diplotype_pairs.nudt15.placeable",
            "compilation.diplotype_pairs.nudt15.total",
            "compilation.diplotype_pairs.tpmt.placeable",
            "compilation.diplotype_pairs.tpmt.total",
            "gwas_summary_stats",
        ],
        declared=[
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.diplotype_pairs",
                kind="addition",
                detail=(
                    "RM594: per gene, the distinct diplotype pairs and those placeable from the artifact's reference "
                    "bases alone. Written on the six reference modules carrying `diplotypes.csv` (apoe_epsilon, "
                    "apoe_klvs_meta, cpic_gene_pairs, cyp2c19_star_alleles, cyp2c9_warfarin_grch37, "
                    "hfe_compound_het), absent on the rest. A 0.13 `Compilation` drops it on rewrite "
                    "(INTEGRATION_0_14 § 1)."
                ),
                item="RM594",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="compilation.diplotype_ambiguities",
                kind="addition",
                detail=(
                    "RM266: per gene, every group of diplotype pairs an unphased genotype cannot separate. Written on "
                    "the same six modules; it lists a group only on hfe_compound_het (one `phase` group, the pairs "
                    "its existing `diplotype_phase_ambiguous` warning already named), and is an empty mapping on the "
                    "other five, which the sweep cannot see as a moved path."
                ),
                item="RM266",
            ),
            DeclaredChange(
                axis="manifest_fields",
                target="gwas_summary_stats",
                kind="addition",
                detail=(
                    "RM609: every manifest the 0.14 compiler writes carries `gwas_summary_stats`, null where the module "
                    "has no `gwas_summary_stats.csv`, which is all 24 measured modules. A 0.13 `ModuleManifest` "
                    "allows extra keys and ignores it (INTEGRATION_0_14 § 1)."
                ),
                item="RM609",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM652: `missing_species` on all 24 measured modules, none of whose v0.13.1 specs states "
                    "`species`; the warning says a module published before 0.14 needs no edit, since it reads as "
                    "human (a new closed member, INTEGRATION_0_14 § 1)."
                ),
                item="RM652",
            ),
            DeclaredChange(
                axis="warnings",
                target="compilation.warnings",
                kind="addition",
                detail=(
                    "RM652: `missing_genome_build` on pathogenic_clinvar, the one measured spec stating no "
                    "`genome_build` (this tree's spec now states GRCh38; a new closed member)."
                ),
                item="RM652",
            ),
        ],
        evidence=(
            "24 reference module(s) compiled under 0.13.1 and 0.14.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/24, manifest_fields 24/24, parquet_bytes "
            "0/24, parquet_schema 0/24, warnings 24/24. The spec root is v0.13.1's reference_examples, since 0.13.1 "
            "refuses every current spec's `species`; the two examples added since (hart_2013, fgf5_dog_long_hair) are "
            "in neither tree, so nothing is unmeasured. The manifest moves are RM594's `diplotype_pairs` and RM266's "
            "`diplotype_ambiguities` on the modules carrying `diplotypes.csv` and RM609's null `gwas_summary_stats` "
            "on all 24; the warnings are RM652's `missing_species` on all 24 and `missing_genome_build` on "
            "pathogenic_clinvar. No measured module states a species, opens a position, carries a rule row, "
            "summary statistics or a non-human contig, so RM652's `species`/`species_name` and signature term, "
            "RM669's open positions, RM587's `meta_rules.parquet`, RM609's `gwas_summary_stats.parquet`, RM666, "
            "RM673's `unplaced_mirrored_genotype` and RM679 reach none; RM378's error codes are not in the manifest."
        ),
    ),
    # Measured at the 0.14.1 cut (2026-12-25). `previous` is 0.14.0, the newest published compiler (PyPI, format and
    # compiler both at 0.14.0), and BEFORE was compiled by it from this tree's `reference_examples/`, pinned to the
    # lock's third-party versions. The script is `data/interim/sweep-0.14.1/sweep-run.sh` in the clone.
    "0.14.1": ReleaseRecord(
        version="0.14.1",
        previous="0.14.0",
        # A measured zero. RM678 adds a line `validate` prints and `compile` logs at INFO, naming spec files that
        # are neither read nor carried; it is no warning and reaches no manifest field, parquet or signature.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "26 reference module(s) compiled under 0.14.0 and 0.14.1 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/26, manifest_fields 0/26, parquet_bytes "
            "0/26, parquet_schema 0/26, warnings 0/26. RM678's line names uncarried files at INFO and in "
            "`validate`'s output, never in `compilation.warnings`, so no axis can see it."
        ),
    ),
    # Measured at the 0.14.2 cut (2026-12-25). `previous` is 0.14.1, the newest published compiler (PyPI, format and
    # compiler both at 0.14.1), and BEFORE was compiled by it from this tree's `reference_examples/`, pinned to the
    # lock's third-party versions. The script is `data/interim/sweep-0.14.2/sweep-run.sh` in the clone.
    "0.14.2": ReleaseRecord(
        version="0.14.2",
        previous="0.14.1",
        # A measured zero. RM681's compiler change withholds `meta_selector_matches_nothing` when the table a link
        # selector reads had a refused row; a compile stops at that load error, so only `validate` sees it, and the
        # two new reference examples compile the same under both releases. The other four items are the enricher's.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "28 reference module(s) compiled under 0.14.1 and 0.14.2 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/28, manifest_fields 0/28, parquet_bytes "
            "0/28, parquet_schema 0/28, warnings 0/28. RM681's withholding acts only on a spec with a refused "
            "row, which `compile` refuses before any output, so no axis can see it."
        ),
    ),
    # Measured at the 0.14.4 cut (2026-12-27). `previous` is 0.14.2, the newest published compiler (PyPI, format and
    # compiler both at 0.14.2; 0.14.3 moved the enricher alone), and BEFORE was compiled by it from this tree's
    # `reference_examples/`. The script is `data/interim/sweep-0.14.4/sweep-run.sh` in the clone.
    "0.14.4": ReleaseRecord(
        version="0.14.4",
        previous="0.14.2",
        # A measured zero. RM729 moves `draft_rows.csv` from the uncarried-files count to an info line of its own, and
        # an info line is neither a warning nor a manifest field; RM732 part 1 changes a field description only. RM730
        # is the enricher's (DERIVATION_RECORDS).
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "28 reference module(s) compiled under 0.14.2 and 0.14.4 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/28, manifest_fields 0/28, parquet_bytes "
            "0/28, parquet_schema 0/28, warnings 0/28. RM729 changes an info line that no axis reads, and no "
            "reference module carries a draft record."
        ),
    ),
    # Measured at the 0.15.0 cut (2026-12-27). `previous` is 0.14.4, the newest published compiler (PyPI, format,
    # compiler and enricher all at 0.14.4), and BEFORE was compiled by it from this tree's `reference_examples/`,
    # pinned to the lock's polars (2.2.0), so the compiler is the only variable. The script is
    # `data/interim/sweep-0.15.0/sweep-run.sh` in the clone.
    "0.15.0": ReleaseRecord(
        version="0.15.0",
        previous="0.14.4",
        # A measured zero. 0.15's compiler surfaces are new and optional: RM688's `sv_extents.csv` and its parquet,
        # RM687's `breed`, and four warning codes that fire only on a spec carrying what they diagnose. No reference
        # module carries any of them; RM723's cyp2d6_structural licence rows are a spec edit, the same on both sides.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "28 reference module(s) compiled under 0.14.4 and 0.15.0 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/28, manifest_fields 0/28, parquet_bytes "
            "0/28, parquet_schema 0/28, warnings 0/28. No measured module carries `sv_extents.csv` or states a "
            "`breed` (fgf5_dog_long_hair names breeds in prose only), none gives one haplotype several bases at a "
            "position, and none has an off-primary resolution answer, so RM688's `sv_extents.parquet` and "
            "`sv_extent_describes_nothing`, RM687's `breed_on_human_module`, RM716's `haplotype_multiple_bases` and "
            "RM707's `resolution_off_primary` reach none. RM693's `not_utf8` and `csv_malformed` are error codes, "
            "not in the manifest. The rest of 0.15 is the enricher's (DERIVATION_RECORDS)."
        ),
    ),
    # Measured at the 0.15.2 cut (2026-12-28). `previous` is 0.15.0, the newest published compiler (PyPI, format and
    # compiler both at 0.15.0; 0.15.1 moved the enricher alone), and BEFORE was compiled by it from this tree's
    # `reference_examples/`. The script is `data/interim/sweep-0.15.2/sweep-run.sh` in the clone.
    "0.15.2": ReleaseRecord(
        version="0.15.2",
        previous="0.15.0",
        # A measured zero. RM758 adds a warning only in a module that names no variant and carries facts about some, and
        # no reference module is one; RM759 and RM752 change texts. RM756 and RM760 are the enricher's.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "28 reference module(s) compiled under 0.15.0 and 0.15.2 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/28, manifest_fields 0/28, parquet_bytes "
            "0/28, parquet_schema 0/28, warnings 0/28. RM758's `derived_row_orphan` in a module that names no "
            "variant is outside the corpus: every reference module with variant facts names variants."
        ),
    ),
    # Measured at the 0.15.3 cut (2026-12-28), BEFORE compiled by published 0.15.2 (PyPI, format and compiler) from this
    # tree's `reference_examples/`. The script is `data/interim/sweep-0.15.3/sweep-run.sh` in the clone.
    "0.15.3": ReleaseRecord(
        version="0.15.3",
        previous="0.15.2",
        # A measured zero. RM733 and RM765 keep every digest, RM737 adds JSON Schema metadata and RM734 is a draft's
        # refusal. The other six are the enricher's.
        axes=dict.fromkeys(VALID_RELEASE_OUTPUT_AXES, False),
        manifest_fields=[],
        declared=[],
        evidence=(
            "28 reference module(s) compiled under 0.15.2 and 0.15.3 from one spec root, so the compiler is the "
            "only variable; modules moved per axis: content_signature 0/28, manifest_fields 0/28, parquet_bytes "
            "0/28, parquet_schema 0/28, warnings 0/28."
        ),
    ),
    # Measured at the 0.16.0 cut (2027-01-01). `previous` is 0.15.3, the newest published compiler (PyPI, format,
    # compiler and enricher all at 0.15.3), and BEFORE was compiled by it from this tree's `reference_examples/`,
    # pinned to the lock's polars (2.2.0), so the compiler is the only variable. The script is
    # `data/interim/sweep-0.16.0/sweep-run.sh` in the `0.16` worktree.
    #
    # Two measurements, and the record states both. The gate's sweep compiles this tree's 29 examples under both
    # compilers: 27 compare and none moves on any axis. 0.15.3 compiles neither `gnomad_ancestry_panel` (new in 0.16,
    # and a panel alone is no module to it) nor `rs334_dosage` (its `score_references.csv` states `ancestry` =
    # `multi`, RM732's member), so both are unmeasured there. A second sweep, the same two compilers over
    # `v0.15.3`'s `rs334_dosage` spec, measures the one table the corpus carries that 0.16 writes differently:
    # `score_references.parquet` gains `phenotype` (RM653). That is where the two parquet axes come from.
    "0.16.0": ReleaseRecord(
        version="0.16.0",
        previous="0.15.3",
        axes={
            "parquet_schema": True,
            "parquet_bytes": True,
            "content_signature": False,
            "manifest_fields": False,
            "warnings": False,
        },
        manifest_fields=[],
        declared=[
            DeclaredChange(
                axis="parquet_schema",
                target="score_references.parquet:phenotype",
                kind="addition",
                detail=(
                    "RM653: `score_references.parquet` gains `phenotype`, the class a `statistic=auc` row of a "
                    "multinomial model reports on, null on every other row. Written on every "
                    "`score_references.parquet`; `rs334_dosage` is the one reference module carrying the table. Its "
                    "`artifact.digest` moves with the bytes and its `content_signature` does not."
                ),
                item="RM653",
            ),
        ],
        unmeasured=["gnomad_ancestry_panel", "rs334_dosage"],
        evidence=(
            "29 reference module(s) compiled under 0.15.3 and 0.16.0 from one spec root, so the compiler is the only "
            "variable; 27 measured on both sides, modules moved per axis: content_signature 0/27, manifest_fields "
            "0/27, parquet_bytes 0/27, parquet_schema 0/27, warnings 0/27. Unmeasured rather than unchanged: "
            "gnomad_ancestry_panel, new in 0.16 (0.15.3 answers `no_recognized_table`), and rs334_dosage, whose "
            "`score_references.csv` states `ancestry` = `multi`, which 0.15.3 refuses (`row_rejected`). A second "
            "sweep, the same two compilers over v0.15.3's rs334_dosage spec, measures it: content_signature 0/1, "
            "manifest_fields 0/1, parquet_bytes 1/1, parquet_schema 1/1 (`score_references.parquet` gains "
            "`phenotype`, no column removed or retyped, every other parquet byte-identical), warnings 0/1. The "
            "record's two parquet axes come from that second sweep. No measured module carries `heritability.csv`, "
            "`condition_facts.csv`, an ancestry table, a haplotype-described `sv_extents.csv` row, a logo whose "
            "bytes contradict its extension, derived rows of another species or a constant in an identity score, so "
            "the rest of 0.16's compiler surfaces and its four new warning codes reach none. The module with neither "
            "a variant row nor a gene-bearing table, whose `stats.clin_sig_counts` now carries every tier at zero, "
            "is gnomad_ancestry_panel, unmeasured."
        ),
    ),
}
