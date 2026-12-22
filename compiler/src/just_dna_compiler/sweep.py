"""
The instrument behind the release record (RM126): measure what a release changed about compiled
output, and fail a release whose measurement carries no declaration.

`just_dna_format.release_records` holds the table and the pure function a consumer reads. This module
holds the half that cannot live in the format tier, because producing a record means **compiling**.

**Why a measurement and not a hand-kept map.** The map was the first thing everybody proposed and the
first thing rejected: it is the defect wearing a public name. Five of the six RM104–RM111 fixes were a
derived value restated by hand, and a per-release map of what a release changed is that shape exactly.
So the sweep measures, the gate refuses a measured change nobody declared, and the declaration is
forced by the measurement rather than remembered by the author.

**What it compares.** Two trees of *compiled output* — one produced by the previous release, one by
this one, from **the same spec inputs**. Feeding each side its own tree's `reference_examples/` would
measure spec drift as compiler drift; the discipline is one spec root, two compilers. The comparison
itself needs only this tier: a manifest is JSON and a parquet schema is a polars read.

**Scope, and it is narrower than "what a release changed".** Compiler-derived outputs only. The
enricher's sidecars are **unmeasured**, which is not the same claim as unchanged, and
`release_records` says so in the record it publishes.

Run it in the release sequence, not as an ordinary test: it needs the previous release actually
installed. COMPILER.md § The release-record sweep carries the exact command sequence.
"""

import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from pathlib import Path
from typing import NotRequired, TypedDict

import polars as pl
from just_dna_format.manifest import TOOLCHAIN_DIFFERS, recorded_toolchain, toolchains_differ
from just_dna_format.release_records import (
    EXCLUDED_MANIFEST_FIELDS,
    RELEASE_RECORDS,
    ReleaseRecord,
    release_version,
)
from just_dna_format.vocab import VALID_RELEASE_OUTPUT_AXES

from just_dna_compiler.compiler import compile_module

logger = logging.getLogger(__name__)

# ── Gate findings a caller keys on. A phrase is an API here for the same reason a warning's is:
# the release sequence greps them, and a CI job that pins one must not break on a reword. ─────────
NO_RECORD_PHRASE = "has no release record"
UNDECLARED_AXIS_PHRASE = "moved and the release record does not record it moving"
UNDECLARED_FIELD_PHRASE = "moved and the release record does not list it"
UNDECLARED_KIND_PHRASE = "moved and nothing declares it a correction or an addition"
WRONG_PREVIOUS_PHRASE = "was measured against a release the record does not name"
WRONG_VERSION_PHRASE = "did not measure the release being gated"
DEGENERATE_INTERVAL_PHRASE = "measured one release against itself, so it measured nothing"
UNMEASURED_MODULE_PHRASE = "could not be measured on both sides, so the sweep says nothing about it"
NO_MODULES_PHRASE = "measured no module at all"
OVERDECLARED_NOTE_PHRASE = "is declared and this sweep did not see it move"
# RM139 split *one side only* by direction, because the two directions are facts about different
# releases. `UNMEASURED_MODULE_PHRASE` stays in both messages — a script grepping it still catches
# both — and these say which side, for a script that needs to tell them apart.
REGRESSED_MODULE_PHRASE = "compiled under the previous release and does not compile under this one"
UNDECLARED_UNMEASURED_PHRASE = "has no output from the previous release and the record does not list it"
OVERDECLARED_UNMEASURED_NOTE_PHRASE = "is declared unmeasured and this sweep measured it on both sides"
# RM352: a `toolchain` declaration is backed by a SECOND sweep, the release's compiler held fixed and
# only the toolchain varied. One phrase per remediation, each naming what that sweep failed to show.
TOOLCHAIN_UNBACKED_PHRASE = "is declared a toolchain move and no fixed-compiler sweep backs it"
TOOLCHAIN_ACROSS_COMPILERS_PHRASE = (
    "compares two compiler versions, so it cannot separate the toolchain from the compiler"
)
TOOLCHAIN_WRONG_COMPILER_PHRASE = "held fixed a compiler other than the release being gated"
TOOLCHAIN_NOT_DIFFERENT_PHRASE = "does not record two different toolchains, one per side"
TOOLCHAIN_CONTENT_MOVED_PHRASE = "moved its content_signature, so a toolchain move cannot cover it"
TOOLCHAIN_UNEXPLAINED_PHRASE = (
    "moved its bytes across the release and the toolchain alone does not explain it, so a toolchain "
    "move does not cover it"
)
TOOLCHAIN_OTHER_AFTER_PHRASE = (
    "does not share the release sweep's AFTER tree, so it says nothing about the bytes being released"
)
TOOLCHAIN_EXPLAINS_NOTHING_PHRASE = (
    "is declared a toolchain move and the toolchain alone explains no module's bytes"
)
TOOLCHAIN_SWEEP_UNUSED_NOTE_PHRASE = (
    "was passed and no toolchain declaration on a moved parquet_bytes reads it"
)


class _Compilation(TypedDict, total=False):
    compiler_version: str
    warnings: list[str]
    carried: list[str]
    toolchain: dict[str, str]


class _Artifact(TypedDict, total=False):
    digest: str


class _Manifest(TypedDict, total=False):
    artifact: _Artifact
    compilation: _Compilation
    content_signature: str


@dataclass(frozen=True)
class ModuleOutput:
    """One compiled module as the sweep reads it: the manifest, and every parquet's column types."""

    name: str
    manifest: _Manifest
    parquet_schemas: dict[str, dict[str, str]]

    @property
    def compiler_version(self) -> str | None:
        compilation = self.manifest.get("compilation")
        return compilation.get("compiler_version") if isinstance(compilation, dict) else None


@dataclass(frozen=True)
class ModuleDelta:
    """What moved for one module across the interval, per axis."""

    name: str
    axes: dict[str, bool]
    manifest_fields: tuple[str, ...]
    warnings_added: tuple[str, ...]
    warnings_removed: tuple[str, ...]
    #: Of `warnings_added`, the ones the *after* manifest calls `carried` — findings no edit to the
    #: spec can clear (RM131). Kept apart because the two read differently to a person deciding what a
    #: release did: a carried finding appearing is usually this repository saying more about a limit
    #: it always had, while an actionable one appearing is work arriving at somebody's door. Empty on
    #: a manifest compiled before the split, which reads correctly as *not recorded*.
    carried_added: tuple[str, ...] = ()
    actionable_added: tuple[str, ...] = ()
    #: Whether the two manifests' recorded toolchains differ (RM342), read whether or not the bytes
    #: moved: `None` when either side recorded none (a manifest compiled before 0.8), which is the
    #: unknown arm and never a "same".
    toolchain_differs: bool | None = None

    @property
    def bytes_reason(self) -> str | None:
        """`TOOLCHAIN_DIFFERS` when `parquet_bytes` moved and the recorded toolchains differ, else None.

        The reason names a co-occurring difference, not a proven cause: across a sweep the compiler
        version differs too by construction, so a release that moves polars and changes the compiler
        labels every moved module this way. With no movement there is no reason, and an unrecorded
        toolchain explains nothing, so that case is the plain movement it always was.
        """
        if self.axes.get("parquet_bytes") and self.toolchain_differs is True:
            return TOOLCHAIN_DIFFERS
        return None


@dataclass(frozen=True)
class SweepMeasurement:
    """The union across every module the sweep could measure, plus the ones it could not.

    A module present on one side only is a module this sweep says nothing about, and rolling it
    silently into an all-`False` result would be the silence the record exists to replace. **Which
    side it is missing from is a different fact about a different release (RM139)**, so the two are
    kept apart and `unmeasured` is their union rather than a third stored field:

    * `only_before` — the previous release compiled it and this one does not. That is a regression in
      the release being cut, and it is fatal however it is declared. A stale reused BEFORE directory
      holding a module the spec root no longer has lands here too, which is the fail-safe direction;
      the runbook's answer is a fresh tree every time.
    * `only_after` — the previous release produced no output for it, so no before state exists to
      compare against. A module added since the last release, or one whose spec now uses a column the
      previous release refuses under `extra="forbid"`, which happens in every minor that adds an
      authored column and exercises it in the corpus. Nothing failed and nothing is measurable, so
      the record names it in `unmeasured` and the gate checks that list for equality.
    """

    before: str
    after: str
    axes: dict[str, bool]
    manifest_fields: tuple[str, ...]
    modules: tuple[str, ...]
    only_before: tuple[str, ...]
    only_after: tuple[str, ...]
    per_module: tuple[ModuleDelta, ...]
    #: Why a spec under `--spec-root` did not compile under THIS release, keyed by module. Populated
    #: by `build_outputs` and empty when the AFTER side was read from a tree, where nothing recorded
    #: it. Carried so the fatal finding names the error instead of sending the operator to a log.
    build_failures: dict[str, str]
    #: The one toolchain every module on each side recorded (RM342's `compilation.toolchain`), or
    #: `None` when any module on that side recorded none or the side mixes two: the unknown arm,
    #: never a "same". A field because the release gate checks it for a `toolchain` declaration
    #: (RM352), and a reason the gate acts on is never a sentence in `evidence`.
    before_toolchain: dict[str, str] | None = None
    after_toolchain: dict[str, str] | None = None
    #: Each module's `artifact.digest` on each side, keyed by module. The gate compares them across
    #: the release sweep and the fixed-compiler sweep (RM352): the two must share one AFTER tree, and a
    #: module's move is the toolchain's only where the previous compiler and this one wrote the same
    #: bytes under the previous toolchain.
    before_digests: dict[str, str | None] = dataclass_field(default_factory=dict)
    after_digests: dict[str, str | None] = dataclass_field(default_factory=dict)

    @property
    def is_toolchain_sweep(self) -> bool:
        """One compiler on both sides and two recorded toolchains that differ: RM352's backing sweep."""
        return self.before == self.after and _toolchains_differ_sides(
            self.before_toolchain, self.after_toolchain
        )

    @property
    def unmeasured(self) -> tuple[str, ...]:
        """Every module measured on one side only, derived rather than stored beside the two halves."""
        return tuple(sorted(self.only_before + self.only_after))

    @property
    def moved_under_other_toolchain(self) -> tuple[str, ...]:
        """The modules whose `bytes_reason` is `TOOLCHAIN_DIFFERS` (RM342): bytes moved, toolchains differ.

        Named apart from `ModuleDelta.toolchain_differs`, which is the tri-state toolchain comparison
        alone, whether or not anything moved (`@flag-means-same`).
        """
        return tuple(delta.name for delta in self.per_module if delta.bytes_reason == TOOLCHAIN_DIFFERS)

    @property
    def moved_counts(self) -> dict[str, int]:
        """How many of the measured modules moved on each axis — the denominator is `modules`.

        Computed and **published**, not computed and discarded: an axis that reads `False` on the
        record is a measured zero, and a zero with no denominator beside it is the shape a consumer
        cannot check.
        """
        return {axis: sum(1 for delta in self.per_module if delta.axes[axis]) for axis in sorted(self.axes)}

    @property
    def evidence(self) -> str:
        """The sentence a `ReleaseRecord.evidence` carries — what was compiled, and what was not."""
        counts = ", ".join(f"{axis} {moved}/{len(self.modules)}" for axis, moved in self.moved_counts.items())
        if self.is_toolchain_sweep:
            # RM352's fixed-compiler sweep: one compiler on both sides, only the toolchain varied. A
            # degenerate release sweep (both sides one compiler, one toolchain) keeps the sentence below,
            # which DEGENERATE_INTERVAL_PHRASE then refuses.
            setup = (
                f"{len(self.modules)} reference module(s) compiled by {self.after} under the toolchains "
                f"{self.before_toolchain} and {self.after_toolchain} from one spec root, so the "
                f"toolchain is the only variable"
            )
        else:
            setup = (
                f"{len(self.modules)} reference module(s) compiled under {self.before} and {self.after} "
                f"from one spec root, so the compiler is the only variable"
            )
        parts = [
            setup,
            f"modules moved per axis: {counts}",
        ]
        if self.moved_under_other_toolchain:
            parts.append(
                f"parquet_bytes moved under a different recorded toolchain ({TOOLCHAIN_DIFFERS}): "
                f"{', '.join(self.moved_under_other_toolchain)}"
            )
        if self.only_after:
            parts.append(
                f"unmeasured rather than unchanged — no output under {self.before}, so no "
                f"like-for-like comparison exists: {', '.join(self.only_after)}"
            )
        if self.only_before:
            parts.append(
                f"compiled under {self.before} and not under {self.after}: {', '.join(self.only_before)}"
            )
        return "; ".join(parts)

    def as_record(self, version: str, previous: str) -> ReleaseRecord:
        """The measured half of a record, ready for the declared half to be written onto it.

        Produces a record with an **empty** `declared` list on purpose: the gate then refuses it
        until somebody says whether each moved value was wrong or merely absent, which is the whole
        mechanism that keeps this from becoming a map somebody maintains by memory.

        Refuses to stamp an interval this measurement did not take. A record whose `version` and
        `previous` disagree with its own `evidence` sentence is the hand-kept map again, one field
        smaller.
        """
        if (
            release_version(version) != self.after
            or release_version(previous) != self.before
            or self.before == self.after
        ):
            raise ValueError(
                f"this sweep measured {self.before} -> {self.after}, so it cannot mint a record for "
                f"{previous} -> {version}"
            )
        if self.only_before:
            # `only_after` becomes a declared denominator below; `only_before` never does. A module
            # the previous release compiled and this one cannot is a regression, and minting a record
            # over its surviving neighbours would publish the false green the gate exists to refuse.
            raise ValueError(
                f"{', '.join(self.only_before)} compiled under {self.before} and not under "
                f"{self.after}, so this measurement cannot mint a record for {version}"
            )
        return ReleaseRecord(
            version=version,
            previous=previous,
            axes=dict(self.axes),
            manifest_fields=list(self.manifest_fields),
            declared=[],
            unmeasured=list(self.only_after),
            evidence=self.evidence,
        )


def _parquet_schema(path: Path) -> dict[str, str]:
    """`{column: dtype}` for one parquet, read without materialising a row."""
    schema = pl.scan_parquet(path).collect_schema()
    return {name: str(dtype) for name, dtype in schema.items()}


def read_output(module_dir: Path) -> ModuleOutput:
    """Read one compiled module directory — `manifest.json` plus every parquet beside it."""
    manifest: _Manifest = json.loads((module_dir / "manifest.json").read_text(encoding="utf-8"))
    schemas = {path.name: _parquet_schema(path) for path in sorted(module_dir.glob("*.parquet"))}
    return ModuleOutput(name=module_dir.name, manifest=manifest, parquet_schemas=schemas)


def read_outputs(root: Path) -> dict[str, ModuleOutput]:
    """Every compiled module under `root`, keyed by directory name."""
    found = {
        child.name: read_output(child)
        for child in sorted(root.iterdir())
        if child.is_dir() and (child / "manifest.json").is_file()
    }
    if not found:
        raise ValueError(f"no compiled modules found under {root}")
    return found


def build_outputs(spec_root: Path, out_root: Path) -> tuple[dict[str, ModuleOutput], dict[str, str]]:
    """Compile every spec under `spec_root` into `out_root/<name>/` with THIS compiler, and what broke.

    Discovery rather than a list, the same rule `test_reference_examples_roundtrip` follows: a spec
    added without being added here is a spec nobody sweeps, and adding one is precisely when a new
    shape arrives.

    The second half of the pair is the compiler's own errors per spec that did not compile. Returned
    rather than only logged (RM139): the module lands in `only_before`, which is fatal, and a fatal
    finding that names the error is the difference between a release an operator can fix and one they
    have to go looking for.
    """
    specs = sorted(d for d in spec_root.iterdir() if (d / "module_spec.yaml").is_file())
    if not specs:
        raise ValueError(f"no module specs found under {spec_root}")
    built: dict[str, ModuleOutput] = {}
    failures: dict[str, str] = {}
    for spec in specs:
        result = compile_module(spec, out_root / spec.name)
        if not result.success:
            # Not silently skipped: the module lands outside `built`, so it reaches `only_before` and
            # the gate refuses the release. A sweep that quietly measured the modules that still work
            # is the silence this whole surface exists to replace.
            failures[spec.name] = "; ".join(result.errors)
            logger.warning("sweep: %s did not compile: %s", spec.name, failures[spec.name])
            continue
        built[spec.name] = read_output(out_root / spec.name)
    if not built:
        raise ValueError(
            f"no spec under {spec_root} compiled — nothing to measure (this is a broken compiler, "
            "not a release that changed nothing)"
        )
    return built, failures


def _flatten(value: object, prefix: str = "") -> dict[str, object]:
    """A manifest as `{dotted path: leaf}`, with a **list treated as a leaf**.

    Indexing into a list would make an inserted element rename every path after it, so a list is
    compared whole — which is also what a consumer keying on `stats.genes` actually reads.
    """
    if isinstance(value, dict):
        flat: dict[str, object] = {}
        for key, inner in value.items():
            flat.update(_flatten(inner, f"{prefix}.{key}" if prefix else str(key)))
        return flat
    return {prefix: value}


def _is_excluded(path: str) -> bool:
    return any(path == excluded or path.startswith(f"{excluded}.") for excluded in EXCLUDED_MANIFEST_FIELDS)


#: `None` is a legitimate manifest value — an unset optional block reads as `null` — so a missing key
#: must be a *different* value from a present `null`. `dict.get(path)` cannot tell them apart, and
#: with it a block appearing where there was a `null` (`literature: null` → the RM119 counters) reads
#: as unchanged on the `literature` path itself. `None` is never absent, the same way it is never
#: `False`.
_ABSENT: object = object()


def changed_manifest_fields(before: Mapping[str, object], after: Mapping[str, object]) -> tuple[str, ...]:
    """The published manifest paths that moved, with `EXCLUDED_MANIFEST_FIELDS` never among them."""
    flat_before = _flatten(before)
    flat_after = _flatten(after)
    paths = set(flat_before) | set(flat_after)
    moved = {
        path
        for path in paths
        if not _is_excluded(path) and flat_before.get(path, _ABSENT) != flat_after.get(path, _ABSENT)
    }
    return tuple(sorted(moved))


def _warning_lists(manifest: _Manifest) -> list[str]:
    compilation = manifest.get("compilation")
    return list(compilation.get("warnings", [])) if isinstance(compilation, dict) else []


def _carried_list(manifest: _Manifest) -> set[str]:
    """`compilation.carried`, read off the stored manifest rather than re-derived (RM131).

    Re-deriving would mean re-classifying prose, which is precisely the thing the codes exist to make
    unnecessary. A manifest compiled before the field existed returns an empty set, and the caller
    reads that as *this side said nothing about actionability* rather than as *nothing is carried* —
    which is why the split is reported beside `warnings_added` and never instead of it.
    """
    compilation = manifest.get("compilation")
    return set(compilation.get("carried", [])) if isinstance(compilation, dict) else set()


def compare_module(before: ModuleOutput, after: ModuleOutput) -> ModuleDelta:
    """The per-axis movement for one module.

    **The `warnings` axis is computed apart and reported apart**, and it is not folded into
    `manifest_fields` however published `compilation.warnings` is. A release that reworks the warning
    channel would otherwise report *a manifest field changed* on every module in a catalogue, and a
    registry acting on that mints an immutable PATCH for a message change.

    **RM131's `carried` split is now that discriminator**, and it is reported rather than acted on.
    `axes["warnings"]` still fires on any change to the set — narrowing it here would make a
    published axis mean something different from what every record already written claims about it,
    and the axis is outside `RECOMPILE_DRIVING_AXES` anyway, so nothing keys a rebuild on it. What the
    split buys is the reading: `carried_added` is a finding no author can clear appearing, usually
    this repository saying more about a limit it always had; `actionable_added` is work arriving at
    somebody's door. A manifest with no `carried` field reports every addition as actionable, which
    is the safe direction — it never tells a reader that a finding they could fix is unfixable.
    """
    before_warnings = set(_warning_lists(before.manifest))
    after_warnings = set(_warning_lists(after.manifest))
    carried_after = _carried_list(after.manifest)
    fields = changed_manifest_fields(before.manifest, after.manifest)
    axes = {
        "parquet_schema": before.parquet_schemas != after.parquet_schemas,
        "parquet_bytes": (
            before.manifest.get("artifact", {}).get("digest")
            != after.manifest.get("artifact", {}).get("digest")
        ),
        "content_signature": (
            before.manifest.get("content_signature") != after.manifest.get("content_signature")
        ),
        "manifest_fields": bool(fields),
        "warnings": before_warnings != after_warnings,
    }
    added = tuple(sorted(after_warnings - before_warnings))
    return ModuleDelta(
        name=after.name,
        axes=axes,
        manifest_fields=fields,
        warnings_added=added,
        warnings_removed=tuple(sorted(before_warnings - after_warnings)),
        carried_added=tuple(w for w in added if w in carried_after),
        actionable_added=tuple(w for w in added if w not in carried_after),
        toolchain_differs=toolchains_differ(before.manifest, after.manifest),
    )


def _release_of(outputs: dict[str, ModuleOutput], side: str) -> str:
    """The compiler version every module on one side was stamped with, refusing a mixed tree.

    A tree compiled by two different releases is not a side of an interval, and averaging it would
    put a version number on the record that nothing actually produced.
    """
    stamped = {output.compiler_version for output in outputs.values()}
    if len(stamped) != 1 or None in stamped:
        raise ValueError(
            f"the {side} tree is stamped with {sorted(str(v) for v in stamped)} — a sweep side must "
            "be one release"
        )
    # `compiler_version` is stamped as `just-dna-compiler 0.6.1`; the record table is keyed on the
    # bare SemVer, and one helper in the format tier decides which is which for every caller.
    version = stamped.pop()
    assert version is not None
    return release_version(version)


def _toolchain_of(outputs: dict[str, ModuleOutput]) -> dict[str, str] | None:
    """The one toolchain every module on a side recorded, else `None` (unrecorded, or a mixed side).

    Unlike `_release_of` this does not refuse a mixed side: the release sweep's BEFORE tree at the
    0.8 cut is a 0.7 tree that records no toolchain at all, and a side's toolchain is only ever read
    as evidence for a `toolchain` declaration, where the unknown arm fails the gate with its own
    finding.
    """
    recorded = [recorded_toolchain(output.manifest) for output in outputs.values()]
    if not recorded or any(toolchain is None for toolchain in recorded):
        return None
    distinct = {tuple(sorted(toolchain.items())) for toolchain in recorded if toolchain is not None}
    return dict(distinct.pop()) if len(distinct) == 1 else None


def _toolchains_differ_sides(before: dict[str, str] | None, after: dict[str, str] | None) -> bool:
    """`manifest.toolchains_differ` over two sides' toolchains, with its unknown arm read as not-True."""
    differ = toolchains_differ(
        {"compilation": {"toolchain": before}},
        {"compilation": {"toolchain": after}},
    )
    return differ is True


def _digests(outputs: dict[str, ModuleOutput]) -> dict[str, str | None]:
    """Each module's `artifact.digest`, `None` where a manifest carries none."""
    return {
        name: output.manifest.get("artifact", {}).get("digest") for name, output in sorted(outputs.items())
    }


def compare_outputs(
    before: dict[str, ModuleOutput],
    after: dict[str, ModuleOutput],
    build_failures: dict[str, str] | None = None,
) -> SweepMeasurement:
    """Union the per-module deltas into the measurement one release record carries.

    `build_failures` is what `build_outputs` saw refusing to compile under THIS release, so a module
    in `only_before` can be reported with the compiler's own error rather than as a bare absence.
    """
    shared = sorted(set(before) & set(after))
    deltas = tuple(compare_module(before[name], after[name]) for name in shared)
    axes = {axis: any(delta.axes[axis] for delta in deltas) for axis in sorted(VALID_RELEASE_OUTPUT_AXES)}
    fields: set[str] = set()
    for delta in deltas:
        fields.update(delta.manifest_fields)
    return SweepMeasurement(
        before=_release_of(before, "before"),
        after=_release_of(after, "after"),
        axes=axes,
        manifest_fields=tuple(sorted(fields)),
        modules=tuple(shared),
        only_before=tuple(sorted(set(before) - set(after))),
        only_after=tuple(sorted(set(after) - set(before))),
        per_module=deltas,
        build_failures=dict(build_failures or {}),
        before_toolchain=_toolchain_of(before),
        after_toolchain=_toolchain_of(after),
        before_digests=_digests(before),
        after_digests=_digests(after),
    )


def _toolchain_findings(
    measurement: SweepMeasurement,
    version: str,
    toolchain_measurement: SweepMeasurement | None,
    sole_kind: bool,
) -> tuple[list[str], list[str]]:
    """What stops a `toolchain` declaration on `parquet_bytes` being accepted (RM352). No findings accepts.

    A `toolchain` move says the bytes moved with the content unchanged because the toolchain did. The
    release sweep cannot show that: at a cut the compiler version moves together with the toolchain,
    so a toolchain difference co-occurs with every move, and a compiler bug moves bytes without
    moving content too. The only clean separation is `toolchain_measurement`, a second sweep with
    this release's compiler on both sides and only the toolchain varied. Its fields are checked,
    never a sentence in `evidence`:

    * both sides stamped with the release being gated (one compiler, and the right one);
    * both sides recording one toolchain each, and the two differing. Unrecorded is unknown, and
      unknown does not satisfy the gate;
    * its AFTER side is the release sweep's AFTER tree, digest for digest, so it speaks about the
      bytes being released.

    **Which modules the toolchain explains is per module, and it is a digest equality.** The fixed-
    compiler sweep alone shows the toolchain is *enough* to move a module's bytes, never that the
    compiler did not move them as well: polars 2 writes its version into every footer, so every module
    moves under it whatever else changed. A module's release move is the toolchain's only when the
    previous compiler and this one wrote **the same bytes under the previous toolchain** (the release
    sweep's BEFORE digest equals the fixed-compiler sweep's BEFORE digest). With one AFTER tree shared,
    the whole move then lies between the two toolchains. On every module so explained,
    `content_signature` must not move across the release, and on every module the toolchain moved it
    must not move under the toolchain either.

    When `toolchain` is the axis's only kind, every module whose bytes moved must be explained. One
    that is not moved for a compiler reason, a correction or an addition, and is declared as one; beside
    such a declaration it is covered, and the `toolchain` declaration must then still explain at least
    one module, or it claims nothing true. Returns `(findings, notes)`.
    """
    if toolchain_measurement is None:
        return [
            f"axis 'parquet_bytes' {TOOLCHAIN_UNBACKED_PHRASE}: pass the tree this release compiled "
            "under the previous toolchain (`sweep --toolchain-before`)"
        ], []
    findings: list[str] = []
    notes: list[str] = []
    backing = toolchain_measurement
    if backing.before != backing.after:
        findings.append(
            f"the toolchain sweep {TOOLCHAIN_ACROSS_COMPILERS_PHRASE}: measured {backing.before} → "
            f"{backing.after}; both sides must be compiled by {version}"
        )
    elif backing.after != version:
        findings.append(
            f"the toolchain sweep {TOOLCHAIN_WRONG_COMPILER_PHRASE}: it held {backing.after} fixed, "
            f"gating {version}"
        )
    if not _toolchains_differ_sides(backing.before_toolchain, backing.after_toolchain):
        findings.append(
            f"the toolchain sweep {TOOLCHAIN_NOT_DIFFERENT_PHRASE}: BEFORE records "
            f"{backing.before_toolchain}, AFTER records {backing.after_toolchain} (`None` is "
            "unrecorded or a side mixing two, which is unknown and never a difference)"
        )
    if backing.after_digests != measurement.after_digests:
        findings.append(
            f"the toolchain sweep {TOOLCHAIN_OTHER_AFTER_PHRASE}: its AFTER side must be the release "
            "sweep's AFTER tree"
        )

    moved = [delta.name for delta in measurement.per_module if delta.axes["parquet_bytes"]]
    moved_by_toolchain = {delta.name for delta in backing.per_module if delta.axes["parquet_bytes"]}
    why_not: dict[str, str] = {}
    for name in moved:
        previous_bytes = measurement.before_digests.get(name)
        if name not in backing.modules:
            why_not[name] = "the toolchain sweep did not measure it"
        elif name not in moved_by_toolchain:
            why_not[name] = "its bytes did not move under the toolchain"
        elif previous_bytes is None or previous_bytes != backing.before_digests.get(name):
            why_not[name] = (
                "the previous compiler and this one wrote different bytes under the previous toolchain"
            )
    explained = [name for name in moved if name not in why_not]

    content_moved = {delta.name for delta in backing.per_module if delta.axes["content_signature"]} & (
        moved_by_toolchain
    )
    content_moved |= {
        delta.name
        for delta in measurement.per_module
        if delta.axes["content_signature"] and delta.name in explained
    }
    findings.extend(f"{name} {TOOLCHAIN_CONTENT_MOVED_PHRASE}" for name in sorted(content_moved))
    if sole_kind:
        findings.extend(f"{name} {TOOLCHAIN_UNEXPLAINED_PHRASE}: {why_not[name]}" for name in sorted(why_not))
    elif not explained:
        findings.append(f"axis 'parquet_bytes' {TOOLCHAIN_EXPLAINS_NOTHING_PHRASE}")
    elif why_not:
        notes.append(
            f"parquet_bytes on {', '.join(sorted(why_not))} is not the toolchain's, and is covered by the "
            "other kind(s) declared on the axis"
        )
    return findings, notes


def gate_findings(
    measurement: SweepMeasurement,
    version: str,
    records: dict[str, ReleaseRecord] | None = None,
    toolchain_measurement: SweepMeasurement | None = None,
) -> tuple[list[str], list[str]]:
    """`(findings, notes)` — the release gate. A non-empty `findings` fails the release.

    A finding is a measured movement no declaration covers, **or a sweep that did not measure what
    the caller thinks it did**. The second half is not decoration: the likeliest operator error in
    the documented sequence is running the sweep before `uv sync` has propagated the version bump,
    which builds the AFTER tree with the *previous* release still installed. Both sides are then one
    compiler, every axis reads `False`, and a gate checking only the lower end of the interval passes
    a release it never measured — a false green in the one mechanism the whole item rests on. So the
    interval's **upper** end is checked against the version being gated, a degenerate interval is
    refused outright, and a module that compiled on one side only fails rather than vanishing into an
    all-`False` result over its surviving neighbours.

    **Which side a module is missing from decides which of those it is (RM139).** *One side only* was
    read as *a compile failed* until the first real cut, where it was wrong: RM70 put an optional
    column on `pharm_variants.csv`, one reference example uses it, and 0.6.6 refuses that spec under
    `extra="forbid"`. Nothing failed — the previous release simply cannot produce a before state, and
    that recurs in every minor that adds an authored column and exercises it in the corpus, as it does
    for any example added since the last release. So:

    * a module in the BEFORE tree and not the AFTER one is a **regression in the release being
      gated** and fails unconditionally, with the compiler's own error beside it where the AFTER side
      was built here;
    * a module in the AFTER tree and not the BEFORE one fails **unless the record's `unmeasured`
      names it**, and a record naming one the sweep did measure is reported as a note.

    That is the same forcing shape as `declared`, not an exemption bolted beside it: `as_record`
    mints the measured half and the gate refuses until the author commits it to the published record.
    It cannot silence anything, because it reaches neither direction that carries a measurement — a
    movement on a measured module still gates however `unmeasured` reads, and a regression is fatal
    however it is listed.

    A **note** is the other direction — a declaration this sweep did not see move — and it is
    deliberately not a failure: the reference corpus is sixteen modules and a real correction can land
    on a shape none of them has.

    **A `toolchain` declaration on `parquet_bytes` is backed, never trusted (RM352).**
    `toolchain_measurement` is the second sweep that backs it (this release's compiler on both sides,
    only the toolchain varied), and `_toolchain_findings` lists what it must show. The degenerate-
    interval check is deliberately not applied to it: one compiler on both sides is that sweep's point.

    The gate runs in the bump → `uv sync` → tag sequence rather than as an ordinary test, because it
    needs the previous release actually installed.
    """
    table = RELEASE_RECORDS if records is None else records
    version = release_version(version)
    findings: list[str] = []
    notes: list[str] = []

    # The interval checks come first and are unconditional, because every one of them describes a
    # sweep that did not measure what the caller thinks it measured — and a record cannot cover a
    # measurement that was never taken.
    if measurement.before == measurement.after:
        findings.append(
            f"the sweep {DEGENERATE_INTERVAL_PHRASE}: both trees are stamped {measurement.after}. "
            "The likeliest cause is the documented sequence run before `uv sync` propagated the "
            "version bump, so the AFTER tree was built by the previous release"
        )
    if measurement.after != version:
        findings.append(
            f"the sweep {WRONG_VERSION_PHRASE}: measured {measurement.before} → "
            f"{measurement.after}, gating {version}"
        )
    if not measurement.modules:
        findings.append(f"the sweep {NO_MODULES_PHRASE}: the two trees share no module")
    for name in measurement.only_before:
        reason = measurement.build_failures.get(name)
        findings.append(
            f"{name} {UNMEASURED_MODULE_PHRASE} — it {REGRESSED_MODULE_PHRASE}"
            + (f": {reason}" if reason else "")
        )

    record = table.get(version)
    # Read before the `record is None` return so an unmeasured module is reported alongside the
    # missing record rather than behind it — an author minting the record needs both in one pass.
    declared_unmeasured = set(record.unmeasured) if record is not None else set()
    for name in measurement.only_after:
        if name not in declared_unmeasured:
            findings.append(
                f"{name} {UNMEASURED_MODULE_PHRASE} — it {UNDECLARED_UNMEASURED_PHRASE} as "
                "unmeasured. Nothing failed if its spec uses a column the previous release refuses, "
                "or if it is new since that release, but the record must say so"
            )
    for name in sorted(declared_unmeasured - set(measurement.only_after)):
        notes.append(f"{name} {OVERDECLARED_UNMEASURED_NOTE_PHRASE}")

    if record is None:
        findings.append(
            f"{version} {NO_RECORD_PHRASE}: a release that changed compiled output must declare "
            "what it changed, and a release where nothing moved must record the measured zero "
            "with its evidence"
        )
        return findings, notes

    if record.previous != measurement.before:
        findings.append(
            f"the sweep {WRONG_PREVIOUS_PHRASE}: measured {measurement.before} → "
            f"{measurement.after}, record {version} names {record.previous}"
        )

    declared_axes = {change.axis for change in record.declared}
    for axis in sorted(VALID_RELEASE_OUTPUT_AXES):
        if measurement.axes[axis] and record.axes.get(axis) is not True:
            findings.append(f"axis {axis!r} {UNDECLARED_AXIS_PHRASE}")
        if measurement.axes[axis] and axis not in declared_axes:
            # The phrase is grepped and stays as it is; the bytes axis names the third kind beside it.
            hint = " (or, on this axis, a toolchain move)" if axis == "parquet_bytes" else ""
            findings.append(f"axis {axis!r} {UNDECLARED_KIND_PHRASE}{hint}")
        if record.axes.get(axis) is True and not measurement.axes[axis]:
            notes.append(f"axis {axis!r} {OVERDECLARED_NOTE_PHRASE}")

    # `DeclaredChange` refuses `toolchain` on any other axis, so this is the only place it can sit.
    byte_kinds = {change.kind for change in record.declared if change.axis == "parquet_bytes"}
    if "toolchain" in byte_kinds and measurement.axes["parquet_bytes"]:
        toolchain_findings, toolchain_notes = _toolchain_findings(
            measurement, version, toolchain_measurement, sole_kind=byte_kinds == {"toolchain"}
        )
        findings.extend(toolchain_findings)
        notes.extend(toolchain_notes)
    elif toolchain_measurement is not None:
        # Said rather than silent, so an operator who passed the sweep does not believe it was read.
        notes.append(f"the toolchain sweep {TOOLCHAIN_SWEEP_UNUSED_NOTE_PHRASE}")

    listed = set(record.manifest_fields)
    for field in measurement.manifest_fields:
        if field not in listed:
            findings.append(f"manifest field {field!r} {UNDECLARED_FIELD_PHRASE}")
    for field in sorted(listed - set(measurement.manifest_fields)):
        notes.append(f"manifest field {field!r} {OVERDECLARED_NOTE_PHRASE}")
    return findings, notes


class _ModuleJSON(TypedDict):
    name: str
    axes: dict[str, bool]
    manifest_fields: list[str]
    warnings_added: list[str]
    warnings_removed: list[str]
    carried_added: list[str]
    actionable_added: list[str]
    toolchain_differs: bool | None
    bytes_reason: str | None


class _MeasurementJSON(TypedDict):
    before: str
    after: str
    axes: dict[str, bool]
    manifest_fields: list[str]
    modules: list[str]
    unmeasured: list[str]
    only_before: list[str]
    only_after: list[str]
    build_failures: dict[str, str]
    moved_under_other_toolchain: list[str]
    before_toolchain: dict[str, str] | None
    after_toolchain: dict[str, str] | None
    before_digests: dict[str, str | None]
    after_digests: dict[str, str | None]
    evidence: str
    per_module: list[_ModuleJSON]
    toolchain_sweep: NotRequired["_MeasurementJSON"]


def measurement_json(measurement: SweepMeasurement) -> _MeasurementJSON:
    """The measurement as plain JSON, so a release script can diff or archive it."""
    return {
        "before": measurement.before,
        "after": measurement.after,
        "axes": dict(measurement.axes),
        "manifest_fields": list(measurement.manifest_fields),
        "modules": list(measurement.modules),
        # The union stays under its original key — a release script piping this to `jq` predates the
        # split — with the two halves beside it rather than in place of it.
        "unmeasured": list(measurement.unmeasured),
        "only_before": list(measurement.only_before),
        "only_after": list(measurement.only_after),
        "build_failures": dict(measurement.build_failures),
        "moved_under_other_toolchain": list(measurement.moved_under_other_toolchain),
        "before_toolchain": measurement.before_toolchain,
        "after_toolchain": measurement.after_toolchain,
        "before_digests": dict(measurement.before_digests),
        "after_digests": dict(measurement.after_digests),
        "evidence": measurement.evidence,
        "per_module": [
            {
                "name": delta.name,
                "axes": dict(delta.axes),
                "manifest_fields": list(delta.manifest_fields),
                "warnings_added": list(delta.warnings_added),
                "warnings_removed": list(delta.warnings_removed),
                "carried_added": list(delta.carried_added),
                "actionable_added": list(delta.actionable_added),
                "toolchain_differs": delta.toolchain_differs,
                "bytes_reason": delta.bytes_reason,
            }
            for delta in measurement.per_module
        ],
    }
