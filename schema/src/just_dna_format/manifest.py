"""
The `manifest.json` contract — the single source of truth for a compiled annotation module.

Mirrors SPEC §4. Fields known at compile time (display, stats, compilation, inputs, artifact)
are filled by the compiler; marketplace-level fields (namespace, version, owner, published_at,
canonical_id) are `Optional` and filled by the marketplace on publish. `license` reads like one of
them and is not: since 0.5 an author declares it in `module_spec.yaml`, the compiler copies it through
and cross-checks it against the licensing table, and no registry stamps over it. `version` is the field
that really is advisory-then-stamped, and describing the two as one pattern was a claim nothing
performed (RM111).

This module is intentionally dependency-light (Pydantic + stdlib only) so both
`just-dna-pipelines` (which emits the manifest) and `just-dna-marketplace` (which consumes and
extends it) can share one definition without pulling heavy transitive dependencies.
"""

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from just_dna_format.base import since, vocabulary
from just_dna_format.identity import (
    Version,
    is_valid_version,
    parse_version,
    validate_name,
    validate_namespace,
)
from just_dna_format.spelling import ASSEMBLIES, SPECIES_NAMES
from just_dna_format.vocab import (
    RECOMMENDED_AUTHOR_KINDS,
    VALID_AUTHOR_ROLES,
    VALID_CLIN_SIG,
    VALID_VERIFICATION_CHECKS,
    VALID_VERIFICATION_INDEPENDENCE,
    VALID_VERIFICATION_SKIPS,
    VALID_WARNING_CODES,
    check_vocab,
)

MANIFEST_VERSION: str = "1.0"
SCHEMA_VERSION: str = "1.0"

# The only `compiled_by` value a downloader trusts (SPEC §5).
MARKETPLACE_COMPILED_BY: str = "marketplace-server"

# Mirrors just-dna-pipelines ModuleInfo.color validation (module_compiler/models.py).
COLOR_PATTERN: re.Pattern[str] = re.compile(r"^#[0-9a-fA-F]{6}$")

# Icon families a module may draw its no-logo fallback glyph from.
VALID_ICON_SETS: frozenset[str] = frozenset({"fomantic", "awesome"})
# Required leading bytes for logos and images under logs/. A match says nothing about the remaining bytes.
IMAGE_MAGIC: dict[str, bytes] = {
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
    "jpeg": b"\xff\xd8\xff",
}
# Accepted raster logo extensions (lowercase, no dot).
LOGO_EXTENSIONS: frozenset[str] = frozenset(IMAGE_MAGIC)

# Accepted readme extensions (lowercase, no dot). The markup is not parsed anywhere in this
# workspace — the extension travels in `FileEntry.name` so a consumer *rendering* the prose can tell
# markdown from plain text without sniffing the bytes.
README_EXTENSIONS: frozenset[str] = frozenset({"md", "txt", "rst"})
# Stems, in discovery precedence: the conventional uppercase spelling first.
README_STEMS: tuple[str, ...] = ("README", "readme")
# The full candidate set in discovery order, defined **once** because three parties must agree on it:
# the compiler discovers a readme, the enricher's publisher decides whether to upload it, and a
# registry decides what it may serve. A hand-kept second copy is the `locations` failure mode — every
# disagreement there was silent (a sidecar built and never published), and this file is on the same
# path. Stem is the outer loop, so `README.txt` beats `readme.md`; extensions sort `md` first.
README_CANDIDATES: tuple[str, ...] = tuple(
    f"{stem}.{ext}" for stem in README_STEMS for ext in sorted(README_EXTENSIONS)
)

# A curated authoring palette (RM9): recommended `Display.color`/`icon` values by semantic use, so an
# authoring UI / LLM picks from one shared set instead of inventing its own (just-dna-agents' MCP
# `list_colors`/`list_icons` are the drift this replaces). Recommendation only — NOT enforced: `color`
# is validated by `COLOR_PATTERN` and `icon` is free-form within `icon_set`. Icons name Fomantic UI
# glyphs (the default `icon_set`); colours are the Fomantic semantic hexes.
RECOMMENDED_COLORS: dict[str, str] = {
    "risk": "#db2828",
    "protective": "#21ba45",
    "neutral": "#767676",
    "pharmacogenomic": "#6435c9",
    "cardiometabolic": "#00b5ad",
    "cancer": "#f2711c",
    "neuro": "#a333c8",
    "info": "#2185d0",
    "reproductive": "#e03997",
}
RECOMMENDED_ICONS: dict[str, str] = {
    "default": "database",
    "dna": "dna",
    "cardiometabolic": "heartbeat",
    "cancer": "ribbon",
    "pharmacogenomic": "pills",
    "neuro": "brain",
    "lab": "flask",
    "protective": "shield",
    "reproductive": "baby",
}


class Identity(BaseModel):
    """Module identity. `namespace`/`version`/`canonical_id` are filled by the marketplace.

    Identity rules are validated here using the shared `just_dna_format.identity` helpers, so
    the contract enforces exactly what just-dna-pipelines enforces on `module_spec.yaml`.
    """

    namespace: str | None = Field(default=None, description="Owning account/org slug")
    name: str = Field(description="Machine name, matches ^[a-z][a-z0-9_]*$")
    version: str | None = Field(default=None, description="SemVer MAJOR.MINOR.PATCH")
    # RM103. The coercion itself is settled and stays (RM17: the pre-0.4 corpus is full of `v2` and
    # `3`, and 0.6 widened it after 26 of 61 foreign modules refused on an unquoted integer). What was
    # missing is that the artifact recorded only the *result*: `ModuleInfo.version_coerced_from` held
    # the authored text, the compiler warned naming both values, and neither reached the published
    # bytes — so `identity.version: "0.0.0"` from a digitless string was indistinguishable from an
    # author who really wrote `0.0.0`, unless somebody had kept the build log.
    version_coerced_from: str | None = Field(
        default=None,
        description=(
            "The `module.version` the author actually wrote, when it is not what `version` says — "
            "`'v2'` beside `'2.0.0'`, `'abc'` beside `'0.0.0'`. **Absent means the authored value "
            "was already canonical SemVer**, never that nothing was authored. It exists because the "
            "digitless case invents a version rather than reading one: every three-number string is "
            "a legal SemVer and somebody's real release, so no sentinel could mark the fabrication "
            "and the only honest fix is publishing what was read. Advisory, like `version` itself — "
            "the registry stamps the canonical identity on publish — and out of `artifact.digest`."
        ),
    )
    canonical_id: str | None = Field(default=None, description="namespace/name@version")

    @field_validator("name")
    @classmethod
    def _check_name(cls, v: str) -> str:
        return validate_name(v)

    @field_validator("namespace")
    @classmethod
    def _check_namespace(cls, v: str | None) -> str | None:
        return None if v is None else validate_namespace(v)

    @field_validator("version")
    @classmethod
    def _check_version(cls, v: str | None) -> str | None:
        if v is not None and not is_valid_version(v):
            raise ValueError(f"version must be MAJOR.MINOR.PATCH, got: {v!r}")
        return v


class Display(BaseModel):
    """Shared display metadata for a module. The authoring DSL's `spec.ModuleInfo` extends this
    (adding `name`), so the fields and their validation are defined here once."""

    # These three carried no description at all until S63 — the only fields in the block that did,
    # and the three an author *must* replace before a spec validates. So the surface that tells an
    # author what `icon_set` accepts said nothing whatever about the line a browsing consumer reads
    # first. What each one is for is stated here; how long it should be is a norm rather than a rule,
    # and deliberately not a `max_length` (see below).
    title: str = Field(
        json_schema_extra=since("0.2.0"),
        description="Human-readable module name — the heading a consumer shows for this module.",
    )
    description: str = Field(
        json_schema_extra=since("0.2.0"),
        description=(
            "One short sentence — roughly 5–15 words — saying what this module is *about*. It is the "
            "subtitle beside the title wherever a module is listed, so its job is to tell this module "
            "apart from the ones next to it. **Methodology does not belong here**: how the rows were "
            "curated, validated or weighted has homes that persist and are meant for it — `weighting:`, "
            "`authorship:` and `README.md`. A sentence several of your modules share describes none of "
            "them. Not length-checked, because verbosity is a matter of taste rather than of "
            "correctness and a ceiling would refuse a spec after the prose was written."
        ),
    )
    report_title: str = Field(
        json_schema_extra=since("0.2.0"),
        description=(
            "Heading for the rendered per-consumer report, where that differs from `title` — `title` "
            "names the module in a catalog, this names the section a reader sees in their own results."
        ),
    )
    icon: str = Field(
        json_schema_extra=since("0.2.0"),
        default="database",
        description="Icon name within `icon_set` — the no-logo fallback glyph",
    )
    icon_set: str = Field(
        default="fomantic",
        json_schema_extra={**vocabulary("icon_set", VALID_ICON_SETS), **since("0.2.0")},
        description="Icon family for `icon`: 'fomantic' or 'awesome' (FontAwesome)",
    )
    color: str = Field(
        json_schema_extra=since("0.2.0"), default="#6435c9", description="Hex color for UI theming"
    )

    @field_validator("color")
    @classmethod
    def _check_color(cls, v: str) -> str:
        if not COLOR_PATTERN.match(v):
            raise ValueError(f"color must be a 6-digit hex code like #21ba45, got: {v!r}")
        return v

    @field_validator("icon_set")
    @classmethod
    def _check_icon_set(cls, v: str) -> str:
        if v not in VALID_ICON_SETS:
            raise ValueError(f"icon_set must be one of {sorted(VALID_ICON_SETS)}, got: {v!r}")
        return v


class Stats(BaseModel):
    """Card/detail stats derived from the spec at compile time — from **the spec**, not from one table.

    `clinvar_count`/`pathogenic_count`/`benign_count` summarize the per-row ClinVar quality flags
    that `weights.parquet` already carries, so consumers can facet on them without reading the
    artifact (SPEC ROADMAP item 5). They are additive and default to 0 for older manifests. Each
    counts the legacy boolean, so a count spans a tier pair (`pathogenic` + `likely_pathogenic`),
    and counts authored rows, one per genotype, never distinct variants.

    `gene_count`/`genes` are a **union over every authored table kind with a `gene` column**, which is
    what the first sentence has always said and what the compiler did not do until RM121: they were
    read off `variants.csv` alone, so a star-allele or copy-number module published `[]` while every
    one of its rows named a gene, and a registry gene index fed from this field could not find it.
    Derived fact tables are excluded on purpose — `gene_metrics.genes` carries those.
    """

    variant_count: int = 0
    weights_rows: int = 0
    study_count: int = 0
    gene_count: int = 0
    genes: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    # RM299 (S123): each count is of authored `variants.csv` rows carrying the legacy boolean, which
    # folds a ClinVar tier pair into one flag. A description that says only "pathogenic" was read by a
    # catalog as a count of pathogenic variants, a third of which were likely pathogenic.
    clinvar_count: int = Field(
        default=0,
        description="Authored variants.csv rows whose legacy `clinvar` flag is true. Rows, not variants.",
    )
    pathogenic_count: int = Field(
        default=0,
        description=(
            "Authored variants.csv rows whose legacy `pathogenic` flag is true, which covers both "
            "`pathogenic` and `likely_pathogenic` (the flag cannot tell them apart). Rows, not variants: "
            "one variant counts once per genotype row. Facet on `clin_sig` to split the tiers."
        ),
    )
    benign_count: int = Field(
        default=0,
        description=(
            "Authored variants.csv rows whose legacy `benign` flag is true, which covers both `benign` "
            "and `likely_benign` (the flag cannot tell them apart). Rows, not variants: one variant "
            "counts once per genotype row. Facet on `clin_sig` to split the tiers."
        ),
    )
    # RM300 (S123): the tiers the two folded counts above cannot split. A mapping rather than a field per
    # tier, so a tier added to the vocabulary is a new key rather than a new field.
    clin_sig_counts: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "Authored variants.csv rows per ClinVar tier, keyed on every `VALID_CLIN_SIG` member in "
            "sorted order, zeros included, so an absent key never has to be read as zero. The tier is "
            "the row's effective `clin_sig` (a row with only the legacy booleans counts where they "
            "imply one). Rows, not variants, the grain of `pathogenic_count`. A row with no derivable "
            "tier is counted in no key: that count is `weights_rows` minus the sum, where no row was "
            "dropped or expanded. Empty on a manifest compiled before 0.8, which means not counted."
        ),
    )
    clin_sig_variant_counts: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "Distinct `variant_key`s per ClinVar tier, keyed like `clin_sig_counts`. A variant whose "
            "genotype rows carry two tiers counts under both. Variants with no derivable tier are "
            "counted in no key; `variant_count` is the total. Empty on a manifest compiled before 0.8."
        ),
    )

    @field_validator("clin_sig_counts", "clin_sig_variant_counts")
    @classmethod
    def _check_tier_counts(cls, value: dict[str, int]) -> dict[str, int]:
        unknown = sorted(set(value) - VALID_CLIN_SIG)
        if unknown:
            raise ValueError(f"tier counts are keyed on VALID_CLIN_SIG members, got: {unknown}")
        if any(count < 0 for count in value.values()):
            raise ValueError("a tier count is never negative")
        return value


class DiplotypeCounts(BaseModel):
    """Distinct pairs for one gene and the subset placeable from the artifact alone."""

    model_config = ConfigDict(extra="forbid")

    total: int = Field(ge=0, json_schema_extra=since("0.14.0"))
    placeable: int = Field(ge=0, json_schema_extra=since("0.14.0"))

    @model_validator(mode="after")
    def _check_subset(self) -> "DiplotypeCounts":
        if self.placeable > self.total:
            raise ValueError("placeable diplotype pairs cannot exceed the total")
        return self


#: What separates the haplotype pairs of one `DiplotypeAmbiguityGroup` (RM266): nothing in the module
#: (`identical`), phase (`phase`), or possibly neither, because a haplotype has open positions (`open`).
VALID_DIPLOTYPE_AMBIGUITY_KINDS: frozenset[str] = frozenset({"phase", "identical", "open"})


class DiplotypeAmbiguityGroup(BaseModel):
    """Haplotype pairs an unphased genotype cannot tell apart, and what separates them (RM266).

    `phase` and `identical` list a whole group, sorted. For `open`, the first pair names a haplotype
    with open positions, and each pair after it fits that pair at every site. The relation is not
    transitive, so the pairs after the first are not said to fit one another.
    """

    model_config = ConfigDict(extra="forbid")

    kind: str = Field(
        json_schema_extra={
            **vocabulary("diplotype_ambiguity_kind", VALID_DIPLOTYPE_AMBIGUITY_KINDS),
            **since("0.14.0"),
        }
    )
    pairs: list[tuple[str, str]] = Field(min_length=2, json_schema_extra=since("0.14.0"))

    @field_validator("kind")
    @classmethod
    def _check_kind(cls, value: str) -> str:
        checked = check_vocab(value, VALID_DIPLOTYPE_AMBIGUITY_KINDS, "kind")
        if checked is None:
            raise ValueError("kind is required")
        return checked


class DiplotypeAmbiguities(BaseModel):
    """One gene's diplotype pairs that an unphased file cannot tell apart, listed whole (RM266)."""

    model_config = ConfigDict(extra="forbid")

    groups: list[DiplotypeAmbiguityGroup] = Field(default_factory=list, json_schema_extra=since("0.14.0"))
    open_complete: bool | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Whether the `open` groups are listed whole. False when they would exceed the pair limit, "
            "and then none is listed. Absent when no haplotype of the gene has an open position."
        ),
    )

    @model_validator(mode="after")
    def _check_open(self) -> "DiplotypeAmbiguities":
        if self.open_complete is not True and any(group.kind == "open" for group in self.groups):
            raise ValueError("open diplotype ambiguity groups require open_complete to be true")
        return self


class Compilation(BaseModel):
    """Provenance of the compile that produced this artifact (SPEC §5 trust fields)."""

    compile_success: bool = False
    compiled_by: str | None = Field(
        default=None, description="e.g. 'marketplace-server'; foreign values are untrusted"
    )
    compiler_version: str | None = None
    ensembl_reference: str | None = Field(
        default=None, description="Pinned Ensembl reference, e.g. org/repo@<rev>"
    )
    compiled_at: str | None = Field(default=None, description="ISO-8601 UTC timestamp")
    warnings: list[str] = Field(default_factory=list)
    # ── RM131: the same channel, readable. Both fields are DERIVED from `warnings` and neither
    # replaces it — `warnings` stays the complete list, with its exact text, so nothing that greps a
    # phrase breaks. `artifact.digest` is a Merkle root over the parquet `FileEntry` list, so the
    # manifest sits outside it and these two moved no hash.
    carried: list[str] = Field(
        default_factory=list,
        description=(
            "The subset of `warnings` no edit to the spec directory can clear — a limit of this tier "
            "(no reference sequence is ever fetched, VRS identity is GRCh38-only) or a fact of a "
            "source (dbSNP maps this rsID onto four loci). Subtract it from `warnings` to get the "
            "findings an author still owes work on. Empty is a real answer: it means every finding "
            "here is actionable, not that nothing was classified."
        ),
    )
    warnings_summary: dict[str, int] = Field(
        default_factory=dict,
        json_schema_extra=vocabulary("warning_code", VALID_WARNING_CODES),
        description=(
            "`warnings` counted by kind — keys are members of VALID_WARNING_CODES. Either it is "
            "**empty**, meaning this compile did not classify the channel, or its values sum to "
            "`len(warnings)` and it accounts for the whole of it; it is never complete-looking and "
            "short, because a partial digest is one a reader would trust and be wrong about. Codes "
            "name the finding, never the function that built it, so a refactor cannot rename a "
            "published key."
        ),
    )
    dropped_rows: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "Authored rows this compile discarded, per table — today only the unusable-symbolic-allele "
            "drop (RM5). Empty means nothing was dropped, which is a real answer rather than an "
            "absence: the check runs on every compile. It exists because a drop from `variants.csv` "
            "moves `stats.variant_count` while a drop inside a *kind* table moved **no** published "
            "counter at all, so from outside it was indistinguishable from a spec that had changed "
            "(S65). Reverse does not re-emit a dropped row, so this is also the number that says why a "
            "round-trip is short."
        ),
    )

    # ── 0.5 resolution provenance (all optional, out of artifact.digest) ──
    # Policy vs outcome are orthogonal axes (Principle 5), not one overloaded flag: `resolution_mode`
    # is what was *requested*, `fully_resolved` is what was *achieved*. The trust rule over the pair is
    # `resolution_subjects > 0 and (resolution_mode == "strict" or fully_resolved)` — the count is not
    # optional, for the reason the RM44 comment below gives; the "half-baked" product is
    # `best_effort and not fully_resolved`.
    #
    # **The reader of that rule is a CATALOG, not the annotating consumer** (S34, 2026-08-16). Asked
    # directly, the reference consumer reads a registry-projected verdict where it wants one at all, and
    # for the question its engine actually puts — *can this table join to a VCF by position* — it reads
    # the artifact's own null coordinates instead: authoritative for the bytes in hand, needing no trust
    # rule, and answerable on a module whose manifest was never fetched, which on a path-discovery
    # install is all of them. Both fields are still right to publish; the audience is a server projecting
    # a badge over many modules. Saying "a consumer" here sent one hunting for a read path they had
    # deliberately not built. Same correction applies to `positional_rows`/`positional_rows_placed`.
    resolution_misses: dict[str, str | None] = Field(
        default_factory=dict,
        json_schema_extra=since("0.12.0"),
        description=(
            "Unplaced rsIDs with an answered miss on the module's build, sorted by canonical rsID. "
            "A value names the dbSNP history release that missed. Null means the snapshot missed "
            "without a recorded history read. Empty when there is no such answer to restore."
        ),
    )
    resolution_mode: str | None = Field(
        default=None, description="Resolution policy used: 'strict' | 'best_effort' (None = legacy/skipped)"
    )
    fully_resolved: bool = Field(
        default=False, description="Every in-scope VariantRow resolved to a genomic position (chrom+start)"
    )
    # The denominator `fully_resolved` quantifies over (RM44). That flag is `all(...)` over the module's
    # `VariantRow`s, so on a module carrying no `variants.csv` it is `all()` over an empty list —
    # **vacuously true**, and the pre-0.6 rule (`resolution_mode == "strict" or fully_resolved`, with no
    # denominator) then reads as a verdict about a module that resolves nothing. It is not wrong; it
    # simply cannot say which question it answered. Recording the
    # count beside it makes `fully_resolved=true, resolution_subjects=0` self-evidently vacuous, with no
    # new vocabulary and nothing for a consumer to parse out of prose.
    #
    # Same shape as `vrs_alleles`/`vrs_alleles_identified` below, whose comment already argues it: keep
    # the parts, compute the convenience. `0` means nothing was attempted, which is not the same as
    # nothing achieved — and the two are what a `bool` alone cannot separate.
    #
    # Deliberately additive rather than making `fully_resolved` tri-state: it is typed `bool`, consumers
    # branch on it directly, and a `None` would be a breaking read for every one of them.
    #
    # **It restates a number `Stats.weights_rows` also carries today, on purpose.** Measured across the
    # eleven reference examples, the two are equal everywhere, because the materializer emits exactly
    # one weights row per in-scope variant row. That equality is a property of the current transform,
    # not a contract — and `Stats` is documented as *card/detail stats*, i.e. display facets, so a
    # consumer deciding trust would be keying it on a coincidence in a block that does not promise one.
    # A denominator belongs beside the flag it qualifies. `compiler/tests/test_resolution_subjects.py`
    # pins the two together, so if they ever diverge that is a decision someone makes, not a drift.
    #
    # Counted **after** the one-to-many rsID expansion, because that is what `fully_resolved` iterates:
    # `pathogenic_clinvar` authors 328 rows and resolution applies to 337 loci.
    resolution_subjects: int = Field(
        default=0,
        description="Variant rows fully_resolved was evaluated over, after rsID expansion (0 = nothing attempted)",
    )
    # How much of `resolution_subjects` is one-to-many expansion (S33, 0.6). A rsID that resolves to
    # several loci is paired with each of them, so an authored genotype reaches N rows of which **one**
    # can match; the others are well-formed rows beside a locus whose alleles cannot carry that
    # genotype. That is deliberate and stays — the alleles a source publishes are routinely incomplete,
    # so a genotype not fitting a locus is at least as often a gap in the source as a defect in the
    # module, and dropping rows on that evidence would also break Principle 7's fixed point. What was
    # missing is any way to know an artifact *contains* such rows: a reporting consumer read 2,579 of
    # them as reference genotypes their subject carried, caught before rendering.
    #
    # Two counts, RM44's shape, and neither is derivable from the other: `expanded_keys` says how many
    # authored identities did it, `expanded_rows` how many `weights.parquet` rows they became. One key
    # of three loci and three keys of two are different situations and a single number cannot tell
    # them apart. `expanded_rows - expanded_keys` is **not** the count of non-matching rows — that
    # needs the authored genotype count per key, which is per-row information this block does not
    # carry.
    #
    # **`None` is not `0`.** `0` is a module the compiler resolved and found no expansion in; `None` is
    # a module where resolution did not run, or ran through the deprecated `ensembl_cache` path that
    # does not report the split. The house tri-state, and the reason the pair is typed `int | None`
    # while `resolution_subjects` beside it is a plain `int` — that one has a meaningful zero.
    #
    # **This is the artifact-level answer, not the row-level one.** A consumer that wants to know
    # *which* row is which member needs `locus_index` in the parquet, which these counts deliberately
    # do not substitute for — see ROADMAP_0_7 § RM87, where the premise that it must wait for 1.0 is
    # corrected rather than accepted.
    expanded_keys: int | None = Field(
        default=None,
        description="Authored keys expanded onto >1 locus (None = resolution skipped or legacy path)",
    )
    expanded_rows: int | None = Field(
        default=None,
        description="weights.parquet rows those keys produced; only one member per genotype can match",
    )
    resolution_signature: str | None = Field(
        default=None,
        description="Fact-hash of resolution.csv (integrity.resolution_signature); out of artifact.digest",
    )
    resolution_sources: list[str] = Field(
        default_factory=list, description="Sorted union of ResolutionRow.source values that filled the table"
    )

    # VA coverage, recorded as the two counts rather than a ratio or a bool. `fully_resolved` above is
    # the precedent and the analogy is exact: policy vs outcome, and this is the outcome for the
    # *content-addressed* identity where that one is the outcome for the coordinate. Two counts because
    # a consumer deciding whether it can key on the VA needs the shortfall's size, not just its
    # existence, and "complete" is then `vrs_alleles_identified == vrs_alleles` — derived, never stored
    # twice (the house pattern: keep the parts, compute the convenience). Both `0` means no resolution
    # table was present, i.e. nothing was attempted, which is not the same as nothing achieved.
    vrs_alleles: int = Field(
        default=0, description="Allele slots in resolution.csv (a multi-allelic site counts once per ALT)"
    )
    vrs_alleles_identified: int = Field(
        default=0, description="Of those, how many carry a ga4gh:VA. allele id"
    )
    diplotype_pairs: dict[str, DiplotypeCounts] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Distinct pairs per normalized gene and how many are placeable from the artifact alone. "
            "Both haplotypes must be defined and list every site with a missing ref. "
            "A caller reading REF from a VCF can place more. Absent without diplotypes.csv."
        ),
    )
    diplotype_ambiguities: dict[str, DiplotypeAmbiguities] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Per normalized gene, every group of diplotype pairs whose rows disagree and that an "
            "unphased genotype cannot tell apart: `phase`, `identical` or `open`. The data behind "
            "the `diplotype_phase_ambiguous` and `diplotype_definitions_identical` warnings. Empty "
            "when none were found; absent without diplotypes.csv."
        ),
    )
    # RM304, the module-wide half of "which VRS minted this id"; the per-row half is
    # `ResolutionRow.vrs_spec`. A pin alone cannot survive a merge-not-clobber table mixing runs, and a
    # per-row column alone cannot say which version is intended — so both. The compiler cannot import
    # `ga4gh.vrs` (P2, Goal 2), so the pin is the rule this tier itself implements and verifies against,
    # and the verify pass compares each row against this same constant: consistent by construction.
    vrs_version: str | None = Field(
        default=None,
        description=(
            "The VRS spec version, at its minor ('2.0'), this module's `vrs_id`s are pinned to: the rule "
            "this compiler verifies against. A `resolution.csv` row stating another version in "
            "`vrs_spec` is reported as `vrs_version_differs`. None = no allele in "
            "resolution.csv carries an id, so there is nothing to pin (RM304)."
        ),
    )

    # ── 0.6: how much of the 0.4 families a consumer can join by position (S31) ──
    # The counterpart of `resolution_subjects` for the three positional table kinds
    # (`pharm_variants.csv`, `haplotypes.csv`, `heteroplasmy.csv`), and the same parts-not-a-ratio
    # shape: "complete" is `positional_rows_placed == positional_rows`, derived rather than stored.
    #
    # **This is the structured field `compiler.UNJOINABLE_PHRASE`'s comment has been promising.** RM44
    # published `resolution_subjects` for `variants.csv` and recorded that the *positional* count
    # belonged with RM43; RM43 then shipped the fill without it, so the only surviving record of how
    # much of a PGx table joins to a VCF was still a **sentence** in `compilation.warnings`, which a
    # catalog substring-matches. A count is what a catalog wanted, and it says more than the phrase
    # ever did: the phrase says *some rows do not join*, these two say how many of how many.
    #
    # **`None` rather than `0` for both, and the distinction is the field's second job.** `0` is a real
    # answer — a module carrying no positional table at all — so a legacy manifest defaulting to it
    # would say "this module has no positional rows" about a 1,482-row `pharm_variants` artifact
    # compiled before the fill existed. That is the vacuous-`fully_resolved` failure one block up,
    # re-made in a field written to close it. `None` means *this compiler did not say*, which is what
    # every pre-0.6 manifest honestly is (`resolution_mode`'s "None = legacy/skipped" is the
    # precedent), and it lets a consumer tell the two eras apart from the manifest instead of probing
    # the parquet for nulls — which is exactly how the reporting consumer had to find out.
    #
    # Making these `None`-able costs nothing the way it would have for `fully_resolved`: that flag is
    # typed `bool` and consumers already branch on it, while nothing downstream reads a field that
    # does not exist yet.
    #
    # Counted **after** the positional fill and over the authored rows, so the two are the same
    # denominator the joinability warning uses. Not in `artifact.digest`, like every sibling here.
    positional_rows: int | None = Field(
        default=None,
        description=(
            "Rows naming a locus across pharm_variants/haplotypes/heteroplasmy and, since 0.12, model_terms, "
            "whose intercepts name none (None = compiled before 0.6, which did not fill or count them; 0 = the "
            "module carries no such row)"
        ),
    )
    positional_rows_placed: int | None = Field(
        default=None,
        description="Of those, how many carry chrom+start, hence join to a VCF by position",
    )
    # ── RM342: the environment that wrote the bytes. From polars 2 the parquet footer names the
    # polars release that wrote it, so one `compiler_version` installed beside two polars releases
    # mints two `artifact.digest`s for equal content. Outside the digest like `compiler_version`
    # (the manifest is not one of the Merkle root's files); `toolchains_differ` below is how a
    # comparison reads it. One map rather than a field per library, so a library added later is a
    # new key, never a new field.
    toolchain: dict[str, str] | None = Field(
        default=None,
        description=(
            "The library releases that wrote this artifact's bytes, keyed by name: `python` and "
            "`polars` today, a new key for a library added later. None = compiled before 0.8, which "
            "recorded nothing — an unknown, never an empty toolchain."
        ),
    )

    @field_validator("warnings_summary")
    @classmethod
    def _check_warning_codes(cls, v: dict[str, int]) -> dict[str, int]:
        """Every key is a published code, and the value it carries is a count.

        The vocabulary's three parts on a dict field: the `frozenset` lives in `vocab`, the marker
        sits in `json_schema_extra` on the field above, and this RETURNS `check_vocab` per key so a
        `-`-for-`_` slip resolves to the declared spelling rather than surviving as a second one.
        Rebuilt rather than mutated in place, since a canonicalized key may collide with one already
        present — two spellings of one code are one count, not two entries.
        """
        rebuilt: dict[str, int] = {}
        for code, count in v.items():
            checked = check_vocab(code, VALID_WARNING_CODES, "warnings_summary key")
            if checked is None:
                raise ValueError("a warnings_summary key is required")
            if count < 0:
                raise ValueError(f"warnings_summary[{checked}] is a count and may not be negative")
            rebuilt[checked] = rebuilt.get(checked, 0) + count
        return {code: rebuilt[code] for code in sorted(rebuilt)}


#: The reason a digest difference carries when both manifests recorded a toolchain and the two
#: differ (RM342). Read by the publish collision check (`ToolchainDiffersError.reason`) and the release
#: sweep (`ModuleDelta.bytes_reason`), the two places a fresh compile meets a recorded digest.
#: `verify_manifest` never names it: it re-hashes files on disk, and no toolchain moves that answer.
TOOLCHAIN_DIFFERS: str = "toolchain_differs"


def recorded_toolchain(manifest: Mapping[str, object] | None) -> dict[str, str] | None:
    """`compilation.toolchain` read out of a manifest's JSON, or `None` when it records none.

    Field by field rather than through `ModuleManifest`, for the reason the publisher's own readers
    give: an unrelated defect elsewhere in a published manifest must not withhold a value that is
    right there. Anything that is not a non-empty map of strings is *not recorded*, the unknown arm.
    """
    compilation = manifest.get("compilation") if isinstance(manifest, Mapping) else None
    toolchain = compilation.get("toolchain") if isinstance(compilation, Mapping) else None
    if not isinstance(toolchain, Mapping) or not toolchain:
        return None
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in toolchain.items()):
        return None
    return dict(toolchain)


def toolchains_differ(before: Mapping[str, object] | None, after: Mapping[str, object] | None) -> bool | None:
    """Whether two manifests were written by different toolchains — `None` when it cannot be said.

    Three-valued, combined the Kleene way: one library both sides name at different releases is
    `True` whatever else is unknown; `False` needs both sides to name the same libraries at the same
    releases; anything else — either side unrecorded, or a library only one side names with the
    shared ones agreeing — is `None`. A key one side lacks is absent, never different
    (`@absent-is-not-different`).
    """
    left = recorded_toolchain(before)
    right = recorded_toolchain(after)
    if left is None or right is None:
        return None
    if any(left[name] != right[name] for name in left.keys() & right.keys()):
        return True
    return False if left.keys() == right.keys() else None


class Frequency(BaseModel):
    """Summary of a module's injected allele-frequency sidecar (0.5), out of `artifact.digest`.

    A separate block rather than extra fields on `Compilation`/`Resolution`: `Resolution` is about
    rsID↔coordinate resolution and nothing else, and a frequency table has its own producer, its own
    release, and its own fact-hash. Absent on a module that carries no `frequencies.csv`.
    """

    signature: str | None = Field(
        default=None,
        description="Fact-hash of frequencies.csv (integrity.frequency_signature); out of artifact.digest",
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of FrequencyRow.source values that filled the table"
    )
    datasets: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of FrequencyRow.dataset values, e.g. ['gnomad_v4.1_joint'] — which releases "
            "these numbers are from. A consumer reproducing an ACMG BA1/BS1 filter needs this to know "
            "it is filtering against the frequencies the curator saw."
        ),
    )
    populations: list[str] = Field(
        default_factory=list,
        description="Ancestry groups present in the table, in the canonical emission order",
    )
    row_count: int = Field(default=0, description="Number of frequency rows")
    variant_count: int = Field(
        default=0, description="Distinct alleles covered (rows are one per allele × ancestry group)"
    )


class GeneMetrics(BaseModel):
    """Summary of a module's injected gene-constraint sidecar (0.5), out of `artifact.digest`."""

    signature: str | None = Field(
        default=None,
        description="Fact-hash of gene_metrics.csv (integrity.gene_metrics_signature); out of artifact.digest",
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of GeneMetricsRow.source values"
    )
    datasets: list[str] = Field(
        default_factory=list, description="Sorted union of GeneMetricsRow.dataset values"
    )
    row_count: int = Field(default=0, description="Number of gene-metrics rows (one per gene)")
    genes: list[str] = Field(default_factory=list, description="Sorted gene symbols covered")


class GeneValidity(BaseModel):
    """Summary of a module's injected gene–disease validity sidecar (0.6, RM24).

    Out of `artifact.digest`, like every sibling block. `classifications` is emitted **sorted** rather
    than in strength order, for the reason `Frequency.populations` is emitted in canonical order and
    everything else sorted: a set-like facet has no order of its own, and a sorted list is the only one
    that cannot drift. A consumer that wants the ladder reads `vocab.ORDERED_GENE_VALIDITY`, which is
    published precisely so this block does not have to encode it.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of gene_validity.csv (integrity.gene_validity_signature); out of artifact.digest"
        ),
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of GeneValidityRow.source values"
    )
    datasets: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of GeneValidityRow.dataset values, e.g. "
            "['clingen_gene_validity_2026-08-13'] — which curation releases these verdicts are from."
        ),
    )
    row_count: int = Field(default=0, description="Number of assertions recorded")
    genes: list[str] = Field(default_factory=list, description="Sorted gene symbols covered")
    diseases: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted disease CURIEs asserted against, so a catalog can index a module by condition "
            "without opening the parquet."
        ),
    )
    classifications: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of the classifications present **on the current rows** — a claim whose curation "
            "was superseded by a later one contributes only the later verdict (RM108). Before 0.7 "
            "this spanned every row, so a re-curated claim published a pair as far apart as "
            "['definitive', 'refuted'] and nothing said which stood. A group nothing can order (a tie "
            "on classification_date, or a row stating none) still contributes all of its "
            "classifications, deliberately: picking one would name a winner the data does not. Read "
            "it as a set, not a verdict — a list containing 'refuted' carries a gene somebody has "
            "argued against, which is information rather than a defect."
        ),
    )
    superseded_count: int = Field(
        default=0,
        description=(
            "How many rows a later curation of the same claim replaced (RM108). Derived, never "
            "stored: `superseded` could not be a column, because the row that must be marked is the "
            "one already in the file and merge-not-clobber forbids editing it. **0 is a real answer** "
            "— every claim here carries one curation, or the several it carries cannot be ordered. "
            "The rows are all still in `gene_validity.parquet`; this says the drift exists so a "
            "reader holding only the manifest can see it where the published pair used to."
        ),
    )
    submitters: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of who made the assertions — an expert panel on ClinGen, a laboratory on "
            "GenCC. Published because on an aggregate the submitter is half the claim."
        ),
    )


class ClinicalAssertions(BaseModel):
    """Summary of a module's injected clinical-assertion sidecar (0.6, RM25).

    The counters exist for the same reason `Literature`'s do: the point of the table is that a
    one-star single submission and a practice guideline are not the same claim, so a summary that
    reported only a row count would throw away exactly what was gained. `max_review_stars` and
    `min_review_stars` are the two ends a catalog can filter on without reading the parquet —
    published as the two counts rather than an average, which would be a number describing no record.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of clinical_assertions.csv (integrity.clinical_assertion_signature); out of "
            "artifact.digest"
        ),
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of ClinicalAssertionRow.source values"
    )
    datasets: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of the archive releases these records are from, e.g. ['clinvar_2026-06-27']."
        ),
    )
    row_count: int = Field(default=0, description="Number of archive records recorded")
    variant_count: int = Field(
        default=0,
        description=(
            "Distinct alleles covered. Lower than `row_count` whenever the archive holds several "
            "records for one allele under different conditions, which is ordinary."
        ),
    )
    clin_sigs: list[str] = Field(
        default_factory=list,
        description="Sorted union of the clinical calls present, in the module vocabulary",
    )
    min_review_stars: int | None = Field(
        default=None,
        description=(
            "Lowest star rating any recorded record carries, or null when none states a review status. "
            "Null is not zero: 0 is the rating 'no assertion criteria provided', and a module with no "
            "rated record at all has made no such claim."
        ),
    )
    max_review_stars: int | None = Field(
        default=None,
        description=(
            "Highest star rating any recorded record carries, or null when none states one. Read the "
            "pair together — a module spanning 0 to 4 is mixing evidence tiers, which is the thing "
            "this table was built to make visible."
        ),
    )
    unrated_count: int = Field(
        default=0,
        description=(
            "Records whose review status the archive did not state (`review_stars` is null). Reported "
            "separately from a 0-star record for the reason above."
        ),
    )
    not_found_count: int = Field(
        default=0,
        description=(
            "Alleles the archive was consulted about and has no record for (`status` is 'not_found'). "
            "A fact about the archive, not a gap in the pass — an allele nobody asked about has no row."
        ),
    )


class OpenTargetsTable(BaseModel):
    """Summary of one of the Open Targets lane's three derived tables (0.8, RM333/RM236).

    One shape for `locus_to_gene`, `colocalisations` and `consequences` because a consumer asks the same
    two questions of each before reading the parquet: which release is this, and how many of my variants
    does it reach. `variant_count` against the module's own variant count is the second answer; the
    table holds rows only for variants the release covers, so a low count is a fact about the release,
    not a defect.
    """

    signature: str | None = Field(
        default=None,
        description="Fact-hash of the table (integrity.<table>_signature); out of artifact.digest",
    )
    sources: list[str] = Field(default_factory=list, description="Sorted union of the rows' `source` values")
    datasets: list[str] = Field(
        default_factory=list,
        description="Sorted union of the releases these rows are from, e.g. ['opentargets_26.09']",
    )
    row_count: int = Field(default=0, description="Rows in the table")
    variant_count: int = Field(default=0, description="Distinct `variant_key`s the rows reach")


class LdPairs(BaseModel):
    """Summary of a module's computed LD-pair sidecar (0.8, RM331).

    `with_r2` beside `row_count` is the one number a consumer needs before reading the parquet: a row
    with no r² is a withheld pair carrying its reason, never a zero, so the two counts differ by design.
    """

    signature: str | None = Field(
        default=None,
        description="Fact-hash of the table (integrity.ld_pair_signature); out of artifact.digest",
    )
    sources: list[str] = Field(default_factory=list, description="Sorted union of the rows' `source` values")
    datasets: list[str] = Field(
        default_factory=list,
        description="Sorted union of the reference releases that answered, e.g. ['ensembl_116']",
    )
    populations: list[str] = Field(
        default_factory=list,
        description="Sorted union of the reference panels r² was asked in, e.g. ['1000GENOMES:phase_3:EUR']",
    )
    row_count: int = Field(default=0, description="Rows in the table")
    with_r2: int = Field(
        default=0,
        description=(
            "Rows carrying an r² (`status` resolved). The rest are withheld with their reason: not "
            "reported by the reference, an rsID it does not know, or a study naming no single population."
        ),
    )


class ExpressionEffects(BaseModel):
    """Summary of a module's injected expression-effect sidecar (0.7, RM194/RM200).

    The facets answer one question without reading the parquet: **can these effects be thresholded
    at all?** For this table that is a real question with a frequently unwelcome answer, the same
    way `GwasEffects.units` is.

    `without_distance` is the one that matters most. AlphaGenome attributes a variant to genes across
    a 1 Mb window, and scores at the far edge run about an order of magnitude lower than scores at
    the gene — so a consumer filtering on magnitude alone keeps only the proximal rows and believes
    it has filtered on effect. `distance_to_gene` is what makes a distance-aware threshold possible,
    it is filled from the MANE lane, and a deployment without that lane provisioned produces a table
    where it is null throughout. Published as a count so that case is visible here rather than
    discovered after a join.

    `without_direction` is the other. A row whose tracks split evenly carries a magnitude and no
    direction, which is real evidence about a locus and **cannot be used as a directional claim**.
    Counted beside its complement rather than filtered out, because a consumer that silently dropped
    those rows and one that silently kept them would both be wrong in ways nothing could see.

    `genes` is published in full rather than as a count. The rows are locus-wide by design — most
    name variants the module does not author — so the gene list is what says *what this table is
    about*, and it is bounded by what was queried rather than by what was scored.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of expression_effects.csv (integrity.expression_effect_signature); out of "
            "artifact.digest"
        ),
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of ExpressionEffectRow.source values"
    )
    datasets: list[str] = Field(
        default_factory=list,
        description="Sorted union of the queries these rows are from, e.g. ['alphagenome_atlas_2026-09-11']",
    )
    row_count: int = Field(default=0, description="Number of (variant, gene) pairs recorded")
    variant_count: int = Field(
        default=0,
        description=(
            "Distinct variants covered. Lower than `row_count` wherever a variant is attributed to "
            "more than one gene, which is the case this table exists to keep."
        ),
    )
    genes: list[str] = Field(
        default_factory=list,
        description="Sorted union of the genes these effects are attributed to, as the source named them",
    )
    measures: list[str] = Field(
        default_factory=list,
        description="Sorted union of `effect_measure` values present — which scorers produced these rows",
    )
    with_direction: int = Field(
        default=0, description="Pairs whose tracks agreed enough to name an increase or a decrease"
    )
    without_direction: int = Field(
        default=0,
        description=(
            "Pairs carrying a magnitude and no direction. Real evidence, unusable as a directional "
            "claim; counted rather than dropped so neither reading of the silence can be made by "
            "accident."
        ),
    )
    without_distance: int = Field(
        default=0,
        description=(
            "Pairs with no `distance_to_gene`. Equal to `row_count` means no gene span was available "
            "at all, so no distance-aware threshold is possible over this table — the failure RM194 "
            "exists to prevent, made visible before a consumer trips on it."
        ),
    )
    max_distance_to_gene: int | None = Field(
        default=None,
        description=(
            "The farthest recorded variant, in base pairs. Bounded by the model's half-window at "
            "512,000; a value near it means this table reaches genuinely distal regulatory sequence "
            "rather than just the gene body."
        ),
    )


class GwasSummaryStats(BaseModel):
    """Harmonised GWAS tests carried by this module, including non-significant results."""

    signature: str = Field(
        description="Fact hash of the harmonised summary statistics.", json_schema_extra=since("0.14.0")
    )
    sources: list[str] = Field(
        description="Sorted distinct licence sources named by these tests.", json_schema_extra=since("0.14.0")
    )
    row_count: int = Field(
        ge=0, description="Number of harmonised tests in the table.", json_schema_extra=since("0.14.0")
    )


class GwasEffects(BaseModel):
    """Summary of a module's injected GWAS-effect sidecar (0.6, RM90).

    The facets are chosen so a consumer can decide *whether these effects are usable at all* without
    reading the parquet, because for this table that is a real question with a frequently unwelcome
    answer.

    `units` is the one that matters most. The whole reason the table exists is that a magnitude
    without its unit is the defect S36 reported one layer down, so the manifest publishes the set of
    units present: a module whose GWAS effects span `umol/l`, `cm` and the Catalog's uninformative
    `unit` is one whose effects cannot be pooled, and that is visible here rather than only after a
    join.

    `without_effect_allele` is the other. The Catalog writes `rs4149056-?` when a study did not
    establish which allele carries the effect, and such a row is real evidence about a locus but
    **cannot be used as a weight**. Published as a count beside its complement rather than filtered
    out, because a consumer that silently dropped those rows and one that silently kept them would
    both be wrong in ways nothing could see.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of gwas_effects.csv (integrity.gwas_effect_signature); out of artifact.digest"
        ),
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of GwasEffectRow.source values"
    )
    datasets: list[str] = Field(
        default_factory=list,
        description="Sorted union of the Catalog releases these rows are from",
    )
    row_count: int = Field(default=0, description="Number of published associations recorded")
    variant_count: int = Field(
        default=0,
        description=(
            "Distinct loci covered. Far lower than `row_count` in practice — one well-studied variant "
            "carries dozens of associations across different traits and papers."
        ),
    )
    with_effect_allele: int = Field(
        default=0, description="Associations that name the allele their effect is relative to"
    )
    without_effect_allele: int = Field(
        default=0,
        description=(
            "Associations where the source wrote `-?`. Real evidence, unusable as a weight; counted "
            "rather than dropped so neither reading of the silence can be made by accident."
        ),
    )
    measures: list[str] = Field(
        default_factory=list,
        description="Sorted union of `effect_measure` values present, e.g. ['OR', 'beta']",
    )
    units: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of `effect_unit` values present. More than one entry means the betas here "
            "are on different scales and must not be pooled."
        ),
    )
    with_posterior: int = Field(
        default=0,
        json_schema_extra=since("0.8.0"),
        description=(
            "Associations carrying a fine-mapping `posterior_probability` (RM239). The rest were left "
            "empty, never zeroed: the study had no credible set, the variant was not in it, or it sat "
            "in several with different posteriors."
        ),
    )
    traits: list[str] = Field(default_factory=list, description="Sorted union of the EFO trait ids present")
    not_found_count: int = Field(
        default=0,
        description=(
            "Variants the Catalog was consulted about and reports no association for (`status` is "
            "'not_found'). A fact about the Catalog, not a gap in the pass."
        ),
    )


class Literature(BaseModel):
    """Summary of a module's injected citation sidecar (0.5), out of `artifact.digest`.

    No `datasets` field, unlike its two siblings: PubMed and Europe PMC publish no release identifier,
    so there would be nothing true to put in it. The coverage counters take its place — and they are
    what a reader actually needs, because the fulltext check is *partial by nature* and a summary that
    hid that would read as "all citations verified" when most of them were never retrievable.
    """

    signature: str | None = Field(
        default=None,
        description="Fact-hash of literature.csv (integrity.literature_signature); out of artifact.digest",
    )
    sources: list[str] = Field(
        default_factory=list, description="Sorted union of LiteratureRow.source values"
    )
    row_count: int = Field(
        default=0,
        description=(
            "Number of citations covered (one row each). **The module's current citations**, not "
            "every row in literature.csv: that table is merge-not-clobber, so it keeps a row for a "
            "citation since deleted from studies.csv, and the compiler leaves such a row out of the "
            "artifact (RM79). Every count below shares this denominator."
        ),
    )
    resolved_count: int = Field(
        default=0, description="Citations PubMed returned a record for (`exists` is true)"
    )
    missing_count: int = Field(
        default=0,
        description=(
            "Citations PubMed has no record for (`exists` is false) — a nonexistent PMID, which is a "
            "defect in the module rather than a gap in coverage. Counted over `row_count`, so it "
            "agrees with the `citation_existence` verification record by construction; before RM79 "
            "it counted the whole table and the two could differ with nothing wrong in the module."
        ),
    )
    open_access_count: int = Field(default=0, description="Citations with retrievable open-access fulltext")
    abstract_only_count: int = Field(
        default=0,
        description=(
            "Citations whose quotes could only be matched against the abstract. A hit there is "
            "conclusive; a miss is not, because the body was never searched."
        ),
    )
    quotes_authored: int = Field(
        default=0, description="Provenance quotes/regexes authored across all study rows"
    )
    quotes_found: int = Field(
        default=0,
        description=(
            "Of those, how many were located — in a fulltext, or in an abstract where that was all "
            "that could be read. Read it against `quotes_checked`, never against `quotes_authored` "
            "alone: an unfound quote in a paywalled article was never checked, not checked and missing."
        ),
    )
    quotes_checked: int | None = Field(
        default=None,
        ge=0,
        description=(
            "Of `quotes_authored`, how many a retrieved text settled, found or missed — the "
            "denominator `quotes_found` is read against, in the same unit (quotes). Hits settle in either "
            "source. A fulltext miss settles only when the article explicitly has no supplementary "
            "files. Nothing retrievable settles none. So `quotes_authored - quotes_checked` "
            "is how many quotes nothing established either way (RM256, S109). Null on a manifest "
            "compiled before this field existed — unknown, never zero; there, `abstract_only_count > "
            "0` is the only sign that a `quotes_found` of 0 includes unsettled abstract misses (RM264)."
        ),
    )
    quotes_unchecked: int = Field(
        default=0,
        description=(
            "Citations whose `quotes_found` is null — the fulltext was never retrievable, so nothing "
            "was established either way. `quotes_found` is a sum over the rows that DID answer, so "
            "without this number a module where nothing was checked is indistinguishable from one "
            "where every quote was checked and missed: both report zero (S56). **A count of "
            "citations, not quotes**, and an abstract-only citation is not in it, since its "
            "`quotes_found` is 0 rather than null; the quote-level answer is `quotes_checked`."
        ),
    )


class ClinSigConcordance(BaseModel):
    """Summary of a module's clinical-significance concordance record (0.7, RM130).

    The two counters that matter are `opposed_count` and `unchecked_count`, and they answer different
    questions from `row_count`. A record of forty subjects where every disagreement is a
    pathogenic-against-benign pair is a very different module from one where forty rows differ by a
    confidence step, and the split is the same one the check itself draws.

    `unchecked_count` is published beside them because a run that could not reach an authority is not
    a run that found agreement. Absent it, a shrinking record would read as an improving module when
    it may only mean a snapshot went missing.

    **No consensus field, and the omission is the decision.** Nothing here says which authority is
    right when two disagree: resolving a split needs a weighting model this format does not have, and
    precomputing one would publish a judgement as though it were a fact.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of clin_sig_concordance.csv (integrity.clin_sig_concordance_signature); out "
            "of artifact.digest"
        ),
    )
    calls_signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of the paired clin_sig_authority_calls.csv "
            "(integrity.clin_sig_authority_call_signature). Two hashes because they are two tables: "
            "a corrected normalization moves the detail rows without moving a single verdict."
        ),
    )
    authorities: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted union of the authorities consulted, e.g. ['clinvar']. The length is the N the "
            "record was built at, and it is data here rather than a member name in a vocabulary."
        ),
    )
    datasets: list[str] = Field(
        default_factory=list,
        description="Sorted union of the authority releases the calls were read from",
    )
    row_count: int = Field(
        default=0, description="Contested subjects recorded, one row per (variant_key, genotype)"
    )
    call_count: int = Field(
        default=0,
        description=(
            "Rows in the paired detail table. Higher than `row_count` once more than one authority "
            "is consulted, and equal to it at one — which is the arithmetic that makes the record's "
            "growth with N visible without a reader counting files."
        ),
    )
    opposed_count: int = Field(
        default=0,
        description=(
            "Subjects where two calls in play sit in opposite camps (pathogenic-class against "
            "benign-class) rather than merely differing. The finding worth acting on."
        ),
    )
    unchecked_count: int = Field(
        default=0,
        description=(
            "Subjects where at least one authority could not be consulted, so the comparison is "
            "incomplete rather than clean. Counted separately because an unreachable archive must "
            "never read as an archive that agreed."
        ),
    )
    concordance_states: list[str] = Field(
        default_factory=list,
        description="Sorted union of `authority_concordance` values present in the record",
    )
    authored_positions: list[str] = Field(
        default_factory=list,
        description="Sorted union of `authored_position` values present in the record",
    )


class Sources(BaseModel):
    """Summary of a module's data-source licensing sidecar (0.5), out of `artifact.digest`.

    **The per-layer facets are lists, and collapsing them to booleans would be a defect.** A module
    that used CPIC only to resolve a coordinate and one that embeds ClinPGx annotation prose would
    render identically under a single `share_alike: bool`, falsely marking the first as viral. The
    lists say *which layer* carries the obligation, so a reader can tell those apart.

    `commercial_use` is the one derived scalar, because it is the one question with a single answer
    for the module as a whole: most-restrictive-wins. One restricted source at the annotation layer
    makes the whole module non-sellable, and mixing in a permissive source cannot launder it.
    """

    signature: str | None = Field(
        default=None,
        description="Fact-hash of sources.csv (integrity.source_signature); out of artifact.digest",
    )
    sources: list[str] = Field(default_factory=list, description="Sorted union of SourceRow.source values")
    layers: list[str] = Field(
        default_factory=list, description="Sorted union of the layers any source contributed to"
    )
    licenses: list[str] = Field(default_factory=list, description="Sorted union of SourceRow.license values")
    attributions: list[str] = Field(
        default_factory=list,
        description="Sorted union of required credit lines — what a redistributor must reproduce",
    )
    notices: list[str] = Field(
        default_factory=list,
        description="Sorted union of use restrictions stated in the terms (e.g. not for diagnostic use)",
    )
    share_alike_layers: list[str] = Field(
        default_factory=list,
        description="Sorted layers carrying a ShareAlike obligation (empty ≠ 'no obligation known')",
    )
    noncommercial_layers: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted layers whose source forbids sale. Read it WITH `commercial_use`, not instead of "
            "it: only an 'annotation' entry makes the module non-sellable, so a list of "
            "['resolution'] beside `commercial_use: true` is consistent and is the point — a source "
            "used purely to look up a coordinate contributed a fact, not expression."
        ),
    )
    unknown_terms_sources: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted sources whose terms could not be established (commercial_use is null). Reported "
            "separately from the forbidding ones: unknown is not permission, and not a finding either."
        ),
    )
    nonredistributable_layers: list[str] = Field(
        default_factory=list,
        description=(
            "Sorted layers whose source forbids passing the data on at all (academic-use-only terms). "
            "Read WITH `redistribution`, the same way noncommercial_layers pairs with commercial_use."
        ),
    )
    declared_uses: list[str] = Field(
        default_factory=list, description="Sorted union of SourceRow.declared_use values"
    )
    commercial_use: bool | None = Field(
        default=None,
        description=(
            "Derived module-wide verdict, most-restrictive-wins: false when ANY annotation-layer "
            "source forbids sale, else null when any source's terms are unknown, else true. Null "
            "means undetermined, never permitted."
        ),
    )
    redistribution: bool | None = Field(
        default=None,
        description=(
            "Derived module-wide verdict on whether the module may be passed on at all, on the same "
            "most-restrictive-wins ladder as `commercial_use`. Distinct from it: a module can be "
            "freely shareable but unsellable (CC BY-NC), or sellable-in-principle but unshareable "
            "under an academic-use-only source. Null means undetermined, never permitted."
        ),
    )
    row_count: int = Field(default=0, description="Number of (source, layer) rows")


class FileEntry(BaseModel):
    """One hashed file — used for both `inputs[]` and `artifact.files[]` (SPEC §5)."""

    name: str
    sha256: str = Field(description="Lowercase hex digest, prefixed 'sha256:'")
    size: int = Field(description="Byte size of the file")


class Artifact(BaseModel):
    """The compiled output set plus its Merkle-root digest (the content identity)."""

    digest: str = Field(description="sha256: over the canonical file listing (SPEC §5)")
    files: list[FileEntry] = Field(default_factory=list)


class GenePanelSpec(BaseModel):
    """Declares a module derived from a *gene set + significance predicate* over a reference,
    rather than an enumerated variant table (SPEC ROADMAP item 7).

    **Deprecated in 0.6, removed at 1.0 (RM4).** Compile-time materialization was dropped rather than
    built: the compiler must not create rows no curator wrote, and expanding a declaration at compile
    would make a module's content depend on an external file while leaving `reverse` to choose between
    re-emitting the declaration (rows lost) and the rows (declaration lost) — neither a fixed point.
    The want is served by enricher draft-scaffolding, where the rows are authored bytes before the
    compiler sees them and the author's no-op over the drafted subset is still an authorial act. The
    block's one remaining machine reader — the enricher's ClinVar `clin_sig` cross-check, deciding
    whether a drafted module is being compared against its own source — now reads the licence row's
    `dataset` column instead, which the drafting pass writes itself.

    This is the authored *interface* only: the compiler records it verbatim but does not
    materialize it (an app-level adapter enumerates the matching variants into `variants.csv`
    today). Optional and backwards-compatible — absent on ordinary variant modules.

    `extra="forbid"` so a typo in the authored `panel:` block is caught, not silently dropped.
    """

    model_config = ConfigDict(extra="forbid")

    source: str = Field(
        json_schema_extra=since("0.2.0"), description="Reference the panel resolves against, e.g. 'clinvar'"
    )
    reference: str | None = Field(
        json_schema_extra=since("0.2.0"),
        default=None,
        description="Reference release/version id, e.g. a ClinVar release date",
    )
    reference_sha256: str | None = Field(
        json_schema_extra=since("0.2.0"),
        default=None,
        description="Digest pinning the exact reference resource (sha256:...)",
    )
    genes: list[str] = Field(
        json_schema_extra=since("0.2.0"),
        default_factory=list,
        description="Panel gene symbols; empty = genome-wide (no gene filter)",
    )
    significance: list[str] = Field(
        json_schema_extra=since("0.2.0"),
        default_factory=list,
        description="Significance predicate, e.g. ['pathogenic', 'likely_pathogenic']",
    )


class PanelProvenance(BaseModel):
    """Records the requested gene panel, its unmatched genes, selection predicate and reference pin.

    Move the gene list, significance predicate and digest from deprecated `panel:` here. The
    licence row records the source and release label. Compilation copies this block to the
    manifest and reverse restores it to the spec.
    """

    model_config = ConfigDict(extra="forbid")

    genes: list[str] = Field(
        default_factory=list, json_schema_extra=since("0.10.0"), description="Requested panel gene symbols"
    )
    genes_unmatched: list[str] = Field(
        default_factory=list,
        json_schema_extra=since("0.10.0"),
        description=(
            "Requested genes with no variants.csv row under this block's significance. A row with no effective "
            "significance decides nothing unless the filter is empty, when every named row matches."
        ),
    )
    significance: list[str] = Field(
        default_factory=list, json_schema_extra=since("0.10.0"), description="Significance predicate"
    )
    reference_sha256: str | None = Field(
        default=None, json_schema_extra=since("0.10.0"), description="Digest of the exact reference resource"
    )


class ProvenanceItem(BaseModel):
    """One per-variant provenance record (SPEC ROADMAP item 1). Lives in the full `provenance.json`
    document, not in the manifest — the manifest carries only the `Provenance` summary pointer.

    **An item stays per *variant*, and `outranks` is what carries per-*field* judgement** (S52). A row
    may outrank an archive on `clin_sig` while its `direction` is ordinary and unjustified, so a
    single `rationale` string cannot say which field a justification is about — and a check keyed on
    *an item exists for this variant* would downgrade every field's mismatch on the row at once. Of
    the three shapes the reporter put up, a `field` **on the item** was refused for a reason outside
    their list: `Provenance.item_count` is a published manifest number meaning *variants with a
    record*, and making items per-(variant, field) would silently change what it counts for every
    consumer already reading it — an S14-shaped break, where the addition is legal and the
    redefinition is not. Accepting the bluntness was refused on the reporter's own argument.

    **Presence is the machine-readable bit; the prose is for a human.** A key in `outranks` says a
    justification exists for that column, and that is all a check may act on — never a parse of the
    text, whose whole justification is that the judgement is not formalizable. Nothing in this format
    reads `outranks` today: the capture half is the authoring layer's, and whether a check downgrades
    a mismatch to INFO is an open question this field does not settle. What it settles is that the
    record has somewhere to live that is not a string per variant."""

    variant_key: str = Field(description="rsid or chrom:start:ref, matching VariantRow.variant_key")
    rationale: str | None = Field(default=None, description="Why this annotation was made")
    reviewer_verdict: str | None = Field(default=None, description="Reviewer's verdict, if any")
    confidence: float | None = Field(default=None, description="Author/model confidence 0..1")
    human_reviewed: bool = Field(default=False, description="A human reviewed this item")
    outranks: dict[str, str] = Field(
        default_factory=dict,
        description=(
            "Per-column justification for this row deliberately disagreeing with a source: "
            "{column: why}. A key's presence is what a tool may read; the prose is for a human."
        ),
    )


class ProvenanceDoc(BaseModel):
    """The full `provenance.json` authored beside the spec: a header plus per-variant items. The
    compiler reads and hashes it, then records the lean `Provenance` summary in the manifest so
    catalog cards can flag 'AI-authored · rationale available' without inlining the full text."""

    generator: str | None = Field(default=None, description="Tool/pipeline that produced items")
    model: str | None = Field(default=None, description="Model id, if AI-authored")
    agent_version: str | None = Field(default=None, description="Agent/framework version")
    items: list[ProvenanceItem] = Field(default_factory=list)


class Provenance(BaseModel):
    """Lean summary pointer to a version's `provenance.json` (SPEC ROADMAP item 1). The full items
    live in the hashed file (kept out of `artifact.digest`, like `logs`); this rides in the manifest."""

    generator: str | None = None
    model: str | None = None
    agent_version: str | None = None
    item_count: int = 0
    file: str | None = Field(
        default=None, description="Path to the provenance document relative to the module dir"
    )
    sha256: str | None = Field(default=None, description="sha256: of the provenance document")


#: The untrusted-value warning every verification field repeats. `compiled_by`'s description has said
#: it since the beginning for one field; here it has to be said on every one, because a *forged pass is
#: worse than silence* — a consumer that reads "the clinical calls were cross-checked" off a manifest
#: it did not produce, and believes it, is worse off than one that reads nothing at all. Neither the
#: binding hash nor the proof-of-work below changes that: they defend against a **stale** record on an
#: honestly-produced module, which is the accidental case, and nothing here is built to resist a
#: deliberate one.
UNTRUSTED_NOTE: str = (
    "Foreign values are untrusted: this records what a producer SAYS it checked, and only a "
    "consumer holding the module's own bytes can confirm it."
)


class Signature(BaseModel):
    """Optional detached signature over `artifact.digest` (SPEC §5 'future'). Defends against a
    compromised storage backend: a client that pins the marketplace's public key can prove the
    digest was signed by the trusted party.

    Declared here rather than beside `ModuleManifest`, where it sat until 0.6, because `Closure`
    below signs a different hash with the identical shape. Nothing about it is artifact-specific:
    the signed message is whichever digest string the caller hands `signing.sign_digest`.
    """

    algorithm: str = Field(default="ed25519", description="Signature algorithm")
    public_key: str = Field(description="Base64 (raw) Ed25519 public key")
    signature: str = Field(description="Base64 signature over the artifact.digest string bytes")
    signed_at: str | None = Field(default=None, description="ISO-8601 UTC timestamp")


class Closure(BaseModel):
    """The author's statement that this authored set is **finished** (RM73).

    Authoring is a process and until 0.6 it had no end. Every check that needed to know where a value
    came from had to guess, and each guessed differently, because a flat CSV row records nothing about
    how it came to be. The provenance half of RM73 answered *did this cell move* by hashing what a
    drafting provider wrote; this answers the other question — *is the author done* — and the two are
    genuinely different, which is why one is a column on a licence row and this is a signable act.

    **What it binds is the document's `module_hash`, and nothing here re-derives it.** The closure
    rides inside `VerificationDoc`, whose binding the compiler already recomputes and drops on
    mismatch, so an author who edits a row after closing loses the closure *for free* — the same
    perishability the check records have, arrived at by carrying no second copy of the hash. That is
    the whole mechanism: no new file, no new binding, and no entry in `verification.pow_digest`, whose
    payload is deliberately unchanged so that closing a document re-mines nothing and every
    attestation written before this still verifies.

    **`closed_by` is untrusted and `signature` is not.** A name in a JSON file is a claim anyone can
    type; the Ed25519 signature over `module_hash` is what makes the act attributable, using the same
    `signing.sign_digest` / `integrity.verify_signature` pair the artifact signature uses. Signing is
    optional — an unsigned closure is still change-evident, which is the guarantee this format offers
    (tamper-*evidence*, never tamper-proofing) — and a **present** signature that does not verify
    drops the whole block, because a false claim is worse than silence.
    """

    model_config = ConfigDict(extra="forbid")

    closed_at: str = Field(description="ISO-8601 UTC timestamp of the closing act")
    closed_by: str | None = Field(
        default=None,
        description=(
            "Who closed authoring, as free text. Legibility only — the signature below is what makes "
            f"this attributable. {UNTRUSTED_NOTE}"
        ),
    )
    signature: Signature | None = Field(
        default=None,
        description=(
            "Optional Ed25519 signature over the document's `module_hash` string bytes. Verified by "
            "`verification.attestation_failure`, which drops the block when a present one fails."
        ),
    )


class VerificationRecord(BaseModel):
    """One check, and what putting it produced — the row grain of `verification.json` (RM45).

    A module whose clinical-significance calls were cross-checked against ClinVar and one where that
    check never ran used to ship **identical** manifests: not through an oversight in some path, but
    because no field existed that could differ. This is the record that can.

    **Two counts, never a boolean, and never one union-typed slot.** `subjects` is what the check was
    evaluated over and `findings` is what it turned up, so *ran against nothing* (`subjects=0`,
    `skipped=None`) and *did not run* (`skipped` set) can never occupy the same value.
    `vrs_alleles`/`vrs_alleles_identified` is the precedent and the argument is the same one: an
    unstated denominator is the defect, because coverage of an unknown fraction is not something
    anything can key on.

    **`skipped` is a closed vocabulary with the sentence beside it, not instead of it.** Backfill
    triage branches on *why* a pass did not run, so prose in that slot would relocate the substring
    matching RM44 documents rather than end it. `detail` is where the good sentence goes —
    `clinical.tautology_reason` already writes one, and it stays exactly as it is.
    """

    model_config = ConfigDict(extra="forbid")

    check: str = Field(
        json_schema_extra={**vocabulary("verification_check", VALID_VERIFICATION_CHECKS), **since("0.6.0")},
        description=f"Which question was put (VALID_VERIFICATION_CHECKS). {UNTRUSTED_NOTE}",
    )
    subjects: int = Field(
        json_schema_extra=since("0.6.0"),
        default=0,
        description=(
            "Rows the check was evaluated over — the denominator. 0 with no `skipped` means the "
            f"check ran and had nothing in scope, which is not the same as not running. {UNTRUSTED_NOTE}"
        ),
    )
    findings: int = Field(
        json_schema_extra=since("0.6.0"),
        default=0,
        description=f"Of those, how many disagreed with the source. {UNTRUSTED_NOTE}",
    )
    skipped: str | None = Field(
        default=None,
        json_schema_extra={**vocabulary("verification_skip", VALID_VERIFICATION_SKIPS), **since("0.6.0")},
        description=(
            f"Why the check did not run (VALID_VERIFICATION_SKIPS), or null when it did. {UNTRUSTED_NOTE}"
        ),
    )
    detail: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The human sentence beside the machine key — the reason in full, or a note about what "
            f"was compared. Outside the fact set, so rewording it moves no signature. {UNTRUSTED_NOTE}"
        ),
    )
    source: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Which source answered, joining to the `source` column the licensing table keys on "
            f"(e.g. 'clinvar', 'hgnc', 'pubmed'). Null when the check needed none. {UNTRUSTED_NOTE}"
        ),
    )
    release: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Which release of that source it was checked against, as the source states it (a "
            "snapshot's `release.json`, a list version). Null when the source publishes none — "
            f"PubMed is continuously updated and has nothing true to put here. {UNTRUSTED_NOTE}"
        ),
    )
    checked_at: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "ISO-8601 UTC timestamp of the run that put this check. Producer noise, so it is outside "
            f"the fact set. {UNTRUSTED_NOTE}"
        ),
    )
    producer: str | None = Field(
        json_schema_extra=since("0.7.0"),
        default=None,
        description=(
            "Tool and version that put **this** check, beside the `source`/`release`/`checked_at` "
            "that also describe this one piece of work. Null on a record written before this field "
            "existed, which "
            "reads correctly as *not recorded* rather than as any particular release. Producer noise "
            "like `checked_at`, so it is outside the fact set and adding it moved no signature. Read "
            "this rather than the block-level `producer` when asking whether a record predates a fix "
            f"— a merge rewrites that one and cannot rewrite this. {UNTRUSTED_NOTE}"
        ),
    )

    checked_source: str | None = Field(
        json_schema_extra=since("0.8.0"),
        default=None,
        description=(
            "Where the values this check read came from (RM292): `authored` for cells the module's "
            "author wrote, or a source key when the run established they are a copy of that source "
            "(a drafter's digest still matching, or a currency check reading a value the source "
            "itself published). Null when nothing could establish it — a licence table naming the "
            "witness without a matching digest, an unreadable one, or a record written before 0.8. "
            f"{UNTRUSTED_NOTE}"
        ),
    )
    witness_source: str | None = Field(
        json_schema_extra=since("0.8.0"),
        default=None,
        description=(
            "The source the values were compared against (RM292), stated even where `source` cannot "
            "be: `source` is a single join key into the licence table and stays null on a check with "
            "two authorities, while this names them all, `+`-joined in sorted order. Null on a "
            f"record written before 0.8. {UNTRUSTED_NOTE}"
        ),
    )
    independence: str | None = Field(
        json_schema_extra={
            **vocabulary("verification_independence", VALID_VERIFICATION_INDEPENDENCE),
            **since("0.8.0"),
        },
        default=None,
        description=(
            "Derived from the two fields above, never typed (RM292): `self_consistent` when "
            "`checked_source` is the witness — agreement with the source a value was copied from "
            "proves nothing about the value, though a disagreement still says the source moved — "
            "`independent` when it is not among the witnesses, null when either side is unstated or "
            "the checked source is one of several witnesses. A record stating a value its two sources "
            f"contradict is refused. Outside the fact set, since it restates two facts in it. {UNTRUSTED_NOTE}"
        ),
    )
    undecided: int | None = Field(
        json_schema_extra=since("0.8.0"),
        default=None,
        description=(
            "Rows a tolerance left without a verdict (RM292, `@tautology-zero`) — outside `subjects`, "
            "since no verdict was reached on them, and published so an abstention cannot read as "
            "agreement. `rsid_coordinate_agreement` counts the indel pairs whose position differs, "
            "which a re-anchoring can explain (RM31). Null for a check with no tolerance class; 0 "
            f"when it has one and it was empty. {UNTRUSTED_NOTE}"
        ),
    )

    missing_ref_count: int | None = Field(
        default=None,
        ge=0,
        exclude_if=lambda value: value is None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Located rows outside reference_allele subjects because they state no reference base. "
            "This count is a fact in the verification signature, including a reported zero. "
            "Includes the all-missing case (nothing_to_check). Unset when the check did not run "
            f"or the producer did not record this count. {UNTRUSTED_NOTE}"
        ),
    )

    drafted_copies: int | None = Field(
        json_schema_extra=since("0.13.0"),
        default=None,
        ge=0,
        description=(
            "Claim rows excluded from independent comparisons as copies of this release. "
            "For allele_function this counts CPIC rows only. Zero means no copies, null means "
            f"no partition was reported, including a whole-leg skip. {UNTRUSTED_NOTE}"
        ),
    )

    @field_validator("check")
    @classmethod
    def _check_name(cls, v: str) -> str:
        checked = check_vocab(v, VALID_VERIFICATION_CHECKS, "check")
        if checked is None:
            raise ValueError("check is required")
        return checked

    @field_validator("skipped")
    @classmethod
    def _check_skip(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_VERIFICATION_SKIPS, "skipped")

    @field_validator("subjects", "findings")
    @classmethod
    def _check_counts(cls, v: int) -> int:
        if v < 0:
            raise ValueError("a count must not be negative")
        return v

    @field_validator("undecided")
    @classmethod
    def _check_undecided(cls, v: int | None) -> int | None:
        if v is not None and v < 0:
            raise ValueError("a count must not be negative")
        return v

    @field_validator("independence")
    @classmethod
    def _check_independence(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_VERIFICATION_INDEPENDENCE, "independence")

    @model_validator(mode="after")
    def _check_consistent(self) -> "VerificationRecord":
        # A record that says both "this did not run" and "it looked at 12 rows" contradicts itself,
        # which is the class the compiler treats as fatal wherever else it appears (an id recorded
        # against no coordinate, two rows disagreeing about `ref`). Refusing at load keeps the two
        # fields' meanings from blurring into "how far did it get".
        if self.missing_ref_count is not None and (
            self.check != "reference_allele" or self.skipped not in (None, "nothing_to_check")
        ):
            raise ValueError("missing_ref_count requires a reference_allele run or nothing_to_check")
        if self.skipped is not None and (self.subjects or self.findings):
            raise ValueError(
                f"check {self.check!r} is recorded as skipped ({self.skipped!r}) and also as having "
                f"looked at {self.subjects} row(s) with {self.findings} finding(s) — a skipped check "
                f"has no subjects. Record the skip, or record the counts, not both."
            )
        if self.findings > self.subjects:
            raise ValueError(
                f"check {self.check!r} reports {self.findings} finding(s) out of {self.subjects} "
                f"subject(s); a finding is one of the rows the check was evaluated over."
            )
        # RM292. Derived, so it cannot disagree with the two facts it restates: filled when both sides
        # are stated, refused when a stated value contradicts them, and refused where the derivation
        # withholds — an independence with nothing under it is a claim, not a derivation.
        derived = self.derived_independence()
        if self.independence is None:
            self.independence = derived
        elif self.independence != derived:
            raise ValueError(
                f"check {self.check!r} reads its {self.checked_source!r} values against "
                f"{self.witness_source!r}, which makes its independence {derived!r} (derived from "
                f"`checked_source` and `witness_source`, withheld when either is unknown), not "
                f"{self.independence!r}."
            )
        return self

    def derived_independence(self) -> str | None:
        """`self_consistent`, `independent`, or `None` — the one place the rule is written (RM292).

        The witness may name several authorities (`cpic+pharmvar`). The checked side being one of them
        and the only one is `self_consistent`; being none of them is `independent`; being one of
        several is **withheld**, because part of the comparison read the values against their own
        source and part did not, and neither word is true of the whole record.
        """
        if self.checked_source is None or self.witness_source is None:
            return None
        witnesses = self.witness_source.split("+")
        if self.checked_source not in witnesses:
            return "independent"
        return "self_consistent" if witnesses == [self.checked_source] else None


class VerificationDoc(BaseModel):
    """The full `verification.json` beside the spec: an attestation over a list of check records.

    **Why this is a document and not a fifth fact CSV.** The object has two levels — one attestation
    covering many records — and a CSV can express that only by carrying a non-data service row (the
    shape RM36 rejected on `genome_build`, for exactly the reason it applies here: a data table would
    hold a row that is not data) or by repeating the attestation on every row, where two rows can then
    disagree about a per-run fact. `provenance.json` is the standing precedent for the shape that
    fits: a JSON document beside the spec, read and hashed by the compiler, summarized into a manifest
    block.

    There is a second reason, and the charter names it. The 0.6 amendment observes that a derived
    table which is **both machine-written and human-overridable** can be edited into a state that is
    not merely stale but is a false claim, and that this "wants a mechanism rather than a convention".
    Every CSV sidecar is overridable on purpose — a curator correcting a row the enricher wrote is the
    designed path. An attestation is the one derived thing where that must not silently pass, so it is
    deliberately not in the family whose overridability is a feature.

    **The mechanism, and its exact modesty.** `module_hash` binds the record to the authored bytes it
    was computed over, and `nonce` is a proof-of-work over that binding plus the records' own
    signature. Both exist to stop an **accidental** forgery — an attestation left behind by an edit,
    or copied between modules — and nothing here is built as though the library were hack-resistant,
    because it is not and does not claim to be. A reader who wants a guarantee wants
    `manifest.signature`, which is a real one.
    """

    model_config = ConfigDict(extra="forbid")

    module_hash: str = Field(
        description=(
            "The authored bytes this attestation was computed over, read with `\\r\\n` as `\\n` "
            "(`verification.module_binding`). The compiler recomputes it and drops the whole block "
            "when it no longer matches. Line endings are normalized out because rewriting them "
            "changes no value an attestation could be about (RM82); every other byte counts."
        )
    )
    signature: str = Field(description="Fact-hash of `records` (`verification.verification_signature`)")
    difficulty: int = Field(
        description=(
            "Leading zero bits the proof-of-work meets. Recorded rather than assumed so a document "
            "written under one difficulty is still checkable after the constant moves; a reader "
            "requires at least its own minimum."
        )
    )
    nonce: int = Field(
        description=(
            "The SMALLEST nonce counting up from zero that meets `difficulty`. Smallest, never a "
            "random search: a random one would give the file different bytes on every run for the "
            "same content, which is the determinism the round-trip tests pin everywhere else."
        )
    )
    producer: str | None = Field(
        default=None,
        description=f"Tool and version that put the checks, e.g. 'just-dna-enricher 0.6.0'. {UNTRUSTED_NOTE}",
    )
    produced_at: str | None = Field(
        default=None, description="ISO-8601 UTC timestamp of the run that wrote this document"
    )
    closure: Closure | None = Field(
        default=None,
        description=(
            "The author's statement that this authored set is finished (RM73). Absent on a module "
            "still being authored, which is the ordinary state and the one every module was in "
            "before 0.6. Carried here rather than in a file of its own so it inherits this "
            "document's binding, its staleness check and its transport."
        ),
    )
    records: list[VerificationRecord] = Field(
        default_factory=list, description="One record per check, at most one per check name"
    )

    @model_validator(mode="after")
    def _check_unique(self) -> "VerificationDoc":
        names = [r.check for r in self.records]
        duplicated = sorted({name for name in names if names.count(name) > 1})
        if duplicated:
            raise ValueError(
                f"verification records must be one per check; {duplicated} appear more than once. "
                f"A second record for one check is a re-run, and a re-run replaces rather than "
                f"accumulates — merge before writing."
            )
        return self


class Verification(BaseModel):
    """What a module can say about whether anything it asserts was ever CHECKED (RM45).

    **Absent on a module nothing verified, and absent on one whose attestation no longer matches its
    bytes.** Both read correctly as *says nothing*, which is the only safe default: a block that
    survived an edit would say a check passed over rows it never saw.

    On `Frequency`'s precedent — a separate block rather than fields on `Compilation`, because this
    has its own producer, its own releases and its own fact-hash. It departs from that sibling in one
    way, deliberately: `Frequency` carries derived facets (`sources`, `datasets`, `populations`)
    because its rows stay in the sidecar and never reach the manifest, while these records are few and
    are embedded whole, so a union list here would restate what is already two lines below it. Keep
    the parts, compute the convenience.

    **Nothing in this block is trusted.** Every field repeats it, because the first consumer to read a
    pass off an untrusted manifest will otherwise believe it, and a forged pass is worse than silence.
    """

    signature: str | None = Field(
        default=None,
        description=(
            "Fact-hash of the check records (`verification.verification_signature`); out of "
            f"artifact.digest. {UNTRUSTED_NOTE}"
        ),
    )
    module_hash: str | None = Field(
        default=None,
        description=(
            "The authored bytes the checks were put against. The compiler confirmed this matched the "
            "spec it compiled — that is what presence of this block means, and it is the whole of "
            f"what it means. {UNTRUSTED_NOTE}"
        ),
    )
    producer: str | None = Field(
        default=None,
        description=(
            "Tool and version that last **wrote this file**, pairing with `produced_at`. It is not a "
            "claim about the checks: `merge_records` deliberately carries an older run's record "
            "across, so this is restamped over records it did not produce (S71). The per-record "
            f"`VerificationRecord.producer` is the one that answers *who put this check*. {UNTRUSTED_NOTE}"
        ),
    )
    produced_at: str | None = Field(
        default=None,
        description=f"ISO-8601 UTC timestamp of the verifying run. {UNTRUSTED_NOTE}",
    )
    closure: Closure | None = Field(
        default=None,
        description=(
            "The author's statement that authoring was finished over these bytes (RM73), when the "
            "module carries one. Its presence here means the compiler confirmed the binding and, if "
            f"the closure was signed, that the signature verifies. {UNTRUSTED_NOTE}"
        ),
    )
    checks: list[VerificationRecord] = Field(
        default_factory=list,
        description=(
            "One record per check put, carrying its counts, its skip reason, and the source release "
            f"it was checked against. {UNTRUSTED_NOTE}"
        ),
    )


class Contribution(BaseModel):
    """One authorship contribution to *this version* of a module (RM14; docs/USE_CASES.md §5a).

    Three orthogonal axes (Principle 5), unbundling the flat `authors`/free-form `curator`:
    `who` (identity), `role` (what they did — closed vocab), and `kind` (a multi-valued tag set
    describing the contributor: a human ladder of assurance `human` → `human_expert` →
    `human_certified`, or `ai` with a scale tag `agent`/`team`/`swarm` — open, so new tags may be
    coined). A joint contribution is two entries (a human and an ai), each with its own `kind`, so
    the mix is always spelled out and there is no lossy `hybrid` tag.

    Module metadata: carried in the manifest, **out of `artifact.digest`** (like `provenance`/`logs`),
    so two versions with identical annotation content but different authorship share a content
    identity. A consumer (the network validator, a review queue, a human auditor) routes its scrutiny
    by `kind` — the format carries the kind, the consumer picks the profile (the data-agnostic north
    star). `extra="forbid"` keeps the record's namespace closed."""

    model_config = ConfigDict(extra="forbid")

    who: str = Field(
        json_schema_extra=since("0.4.0"), description="Contributor identity: a name, handle, or model id"
    )
    role: str = Field(
        json_schema_extra={**vocabulary("author_role", VALID_AUTHOR_ROLES), **since("0.4.0")},
        description="What this contributor did (created|edited|audited|reviewed)",
    )
    kind: list[str] = Field(
        default_factory=list,
        json_schema_extra={
            **vocabulary("author_kind", RECOMMENDED_AUTHOR_KINDS, closed=False),
            **since("0.4.0"),
        },
        description=(
            "Multi-valued tag set describing the contributor — human ladder {human, human_expert, "
            "human_certified} or {ai} + scale {agent, team, swarm}. Open (recommended seed); route "
            "scrutiny by it."
        ),
    )
    at: str | None = Field(
        json_schema_extra=since("0.4.0"),
        default=None,
        description="ISO-8601 date/timestamp of the contribution",
    )

    @field_validator("who")
    @classmethod
    def _check_who(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("who must not be empty")
        return v

    @field_validator("role")
    @classmethod
    def _check_role(cls, v: str) -> str:
        # A closed vocabulary (Principle 6); reuse the shared checker's message format. **Return its
        # result**, which canonicalizes a `-`/`_` separator slip to the declared member -- this line
        # discarded it and was latent only because no member of `VALID_AUTHOR_ROLES` contains a
        # separator today, which is a property of the current members and not of the code (RM95).
        return check_vocab(v, VALID_AUTHOR_ROLES, "role")  # raises if outside; role is required

    @field_validator("kind")
    @classmethod
    def _check_kind(cls, v: list[str]) -> list[str]:
        # OPEN tag set: normalise to non-empty lowercase tokens, de-duplicated in order. Unknown tags
        # (outside RECOMMENDED_AUTHOR_KINDS) are kept, not rejected — new AI topologies may be coined.
        cleaned: list[str] = []
        for tag in v:
            tok = tag.strip().lower()
            if not tok:
                raise ValueError("kind tags must be non-empty")
            if tok not in cleaned:
                cleaned.append(tok)
        if not cleaned:
            raise ValueError(
                f"kind must list at least one tag (recommended: {sorted(RECOMMENDED_AUTHOR_KINDS)})"
            )
        return cleaned


class Weighting(BaseModel):
    """What a module's authored `weight` column means, in the author's own words (0.6, RM92).

    `VariantRow.weight` is a bare `float | None` described only as "Score (positive=protective)". It
    has no unit column — unlike `effect_size`, which has `effect_measure` beside it — so nothing in
    the artifact says what scale it runs on, how it was arrived at, or whether two modules' weights
    are on one scale. A consumer reported the consequence: the weights "construct nonsense" across a
    corpus, because every module means something different by the column and the artifact cannot say
    so ([S36](../docs/CONSUMER_SUGGESTIONS_HISTORY.md)).

    **Free text on purpose, all three fields.** A closed vocabulary would have to enumerate scales
    nobody has surveyed, and the one-way-door rule (P5) says do not fix a shape on a guess. More
    pointedly, the typed field this block deliberately does **not** carry is a *precedence* rule —
    something saying "use the GWAS effect where `weight` is null". That would put two methodologies in
    one summable column, which is the defect the report is about; the module states what its weights
    are, and a consumer chooses a table wholesale rather than blending row by row.

    Advisory metadata, exactly like `license`: out of `artifact.digest` and out of `content_signature`
    (the identity/display half of `module_spec.yaml` is excluded by design). `reverse_module` writes it
    back from the manifest, like every other spec field the artifact carries (RM241).
    """

    model_config = ConfigDict(extra="forbid")

    scale: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "What the numbers mean and over what range, e.g. '0-1, curator-set, arbitrary' or "
            "'log(OR), from the cited meta-analyses'. Free text."
        ),
    )
    method: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "How the weights were arrived at, e.g. 'literature triage, no GWAS input'. Distinct from "
            "`defaults.method`, which is the *annotation* method rather than the weighting one. "
            "Free text."
        ),
    )
    note: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Anything a consumer must know before combining these weights — most usefully whether "
            "they are comparable with another module's, which by default they are not. Free text."
        ),
    )


class MetaSelectorCount(BaseModel):
    """How many rows one member of one `meta.parquet` row matched at compile (0.8, RM28).

    The compiler expands every selector into the rows it matches and would otherwise discard the count
    (`@dont-discard-computed`); a consumer or a catalog reads it here without opening `meta.parquet`. A
    zero is the `meta_selector_matches_nothing` finding, stated as a number.
    """

    model_config = ConfigDict(extra="forbid")

    row: int = Field(description="0-based row index in `meta.parquet`, excluding rules.")
    selector: str = Field(description="The member, verbatim as authored in the row's `members` cell.")
    matches: int = Field(ge=0, description="How many rows of the member's table it matched.")


class BoundScore(BaseModel):
    """A bound model compared against its pristine Catalog terms."""

    pgs_id: str = Field(json_schema_extra=since("0.12.0"))
    catalog_identical: bool = Field(json_schema_extra=since("0.12.0"))
    redundant: int = Field(ge=0, json_schema_extra=since("0.12.0"))
    alteration: int = Field(ge=0, json_schema_extra=since("0.12.0"))
    scoring_digest: str = Field(json_schema_extra=since("0.12.0"))
    effective_signature: str = Field(json_schema_extra=since("0.12.0"))


class Scoring(BaseModel):
    """Compiled models, with the identity of the injected table and the analytic reference count."""

    bound_models: dict[str, BoundScore] = Field(json_schema_extra=since("0.12.0"))
    analytic_models: int = Field(ge=0, json_schema_extra=since("0.12.0"))
    catalog_terms_signature: str | None = Field(default=None, json_schema_extra=since("0.12.0"))


#: Which evidence answered module_species, including the case where neither source answered.
VALID_SPECIES_SOURCES: frozenset[str] = frozenset({"stated", "pre_0_14_default", "genome_build", "unknown"})


def _species_name(value: str, info: ValidationInfo[object]) -> str:
    # Both models declare species first so a label can only qualify an author's statement.
    # An omitted id gets the default None. A missing key means the id already failed validation.
    if "species" not in info.data:
        return value
    species = info.data["species"]
    if species is None:
        raise ValueError("species_name requires species (the NCBI taxon id)")
    if not re.fullmatch(r"[A-Z][a-z]+ [a-z]+(?: [a-z]+)?", value):
        raise ValueError(
            "species_name must have a capitalized genus, a lower-case epithet and optionally "
            "a lower-case subspecies, separated by single spaces"
        )
    for taxon, names in SPECIES_NAMES.items():
        if value in names and species != taxon:
            raise ValueError(f"species_name {value!r} (NCBI taxon {taxon}) disagrees with species {species}")
    return value


_TaxonId = Annotated[int, Field(strict=True, gt=0)]
_SpeciesName = Annotated[str, AfterValidator(_species_name)]


class SpeciesResult(BaseModel):
    """The module's NCBI taxon and the source of that reading, never written back."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    species: _TaxonId | None
    source: str = Field(json_schema_extra=vocabulary("species_source", VALID_SPECIES_SOURCES))

    @field_validator("source")
    @classmethod
    def _check_source(cls, value: str) -> str:
        return check_vocab(value, VALID_SPECIES_SOURCES, "source")


class ModuleManifest(BaseModel):
    """Full module manifest (SPEC §4). Written next to the parquets as `manifest.json`."""

    manifest_version: str = MANIFEST_VERSION
    schema_version: str = SCHEMA_VERSION

    identity: Identity
    display: Display

    genome_build: str = Field(
        default="GRCh38",
        description=(
            "Reference genome build. The reference compiler is GRCh38-bound — the digest is "
            "GRCh38-relative; other builds are recorded but not honored (RM15)."
        ),
    )
    species: _TaxonId | None = Field(
        default=None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Positive NCBI taxon id (9606 for human). Omitted from manifest.json when unstated "
            "so only modules stating a species need a species-aware reader for this field."
        ),
    )
    species_name: _SpeciesName | None = Field(
        default=None,
        json_schema_extra=since("0.14.0"),
        description=(
            "Optional binomial label for species, with an optional subspecies. A known name "
            "must agree with the taxon id. Omitted from manifest.json when unstated."
        ),
    )
    curator: str | None = None
    method: str | None = None
    license: str | None = Field(
        default=None,
        description=(
            "Module-wide licence. Author-declared via `module_spec.yaml`'s `license:` and copied "
            "through by the compiler, which cross-checks it against the annotation-layer sources "
            "and warns on a contradiction rather than overwriting it — nothing downstream stamps "
            "this field. The per-source detail lives in `sources`, which is where a redistributor "
            "should look."
        ),
    )
    authority_precedence: list[str] = Field(
        default_factory=list,
        description=(
            "The annotation authorities this module's curator weighted while deciding its clinical calls, most-trusted first (RM134). Author-declared via `module_spec.yaml`'s `authority_precedence:` and copied through; empty means the module has not said, which is not the same as saying its curator weighted them equally. **Nothing computes with it**, here or in any tier: it records a stance so a consumer can see it, and resolving a disagreement between authorities needs a weighting model this format does not have. Out of `artifact.digest` and `content_signature`."
        ),
    )
    weighting: Weighting | None = Field(
        default=None,
        description=(
            "What this module's authored `weight` column means — scale, method, and any caveat on "
            "combining it (RM92). Author-declared via `module_spec.yaml`'s `weighting:` and copied "
            "through; absent means the module has not said, which is not the same as saying its "
            "weights are comparable. Out of `artifact.digest` and `content_signature`."
        ),
    )
    tier_scale: str | None = Field(
        default=None,
        description=(
            "The scale `meta.csv`'s `tier` column grades on (0.8, RM324), author-declared once via "
            "`module_spec.yaml`'s `tier_scale:` and copied through. Absent on a module stating no "
            "tier. Out of `artifact.digest` and `content_signature`."
        ),
    )
    scoring: Scoring | None = Field(
        default=None,
        json_schema_extra=since("0.12.0"),
        description="Catalog bindings and derived analytic references.",
    )
    meta_selectors: list[MetaSelectorCount] | None = Field(
        default=None,
        description=(
            "Every member in `meta.parquet` with the number of rows it matched at compile, in "
            "authored order (0.8, RM28). Empty for rules alone, `None` without meta.csv."
        ),
    )

    owner: str | None = None
    authors: list[str] = Field(default_factory=list)
    authorship: list[Contribution] = Field(
        default_factory=list,
        description=(
            "Structured per-version authorship (RM14): who created/edited/audited this version, and "
            "whether each is AI or a human expert — so a consumer routes scrutiny by author-kind. "
            "Optional, out of `artifact.digest`. Supersedes the flat `authors`/`curator` (kept for "
            "compat; folding them in is a 1.0-cleanup item)."
        ),
    )
    created_at: str | None = None
    published_at: str | None = None

    stats: Stats = Field(default_factory=Stats)
    compilation: Compilation = Field(default_factory=Compilation)
    frequency: Frequency | None = Field(
        default=None,
        description=(
            "Summary of the injected allele-frequency sidecar (0.5), when the module carries one. "
            "The compiled `frequencies.parquet` is in `artifact.digest`; this block is not — it is "
            "the producer-independent fact-hash plus the release/ancestry-group facets a catalog "
            "needs without reading the artifact."
        ),
    )
    gene_metrics: GeneMetrics | None = Field(
        default=None,
        description="Summary of the injected gene-constraint sidecar (0.5), when the module carries one.",
    )
    gene_validity: GeneValidity | None = Field(
        default=None,
        description=(
            "Summary of the injected gene–disease validity sidecar (0.6), when the module carries one. "
            "Beside `gene_metrics` rather than folded into it because the grain differs: constraint is "
            "one value per gene, a validity assertion is one per gene × disease × inheritance mode."
        ),
    )
    clinical_assertions: ClinicalAssertions | None = Field(
        default=None,
        description=(
            "Summary of the injected clinical-assertion sidecar (0.6), when the module carries one. "
            "Carries the star-rating range as well as the fact-hash, because the distinction between a "
            "single-submitter call and a practice guideline is the whole reason the table exists and a "
            "row count alone would discard it."
        ),
    )
    gwas_summary_stats: GwasSummaryStats | None = Field(
        default=None,
        description="Harmonised GWAS tests, null when the module carries none.",
        json_schema_extra=since("0.14.0"),
    )
    gwas_effects: GwasEffects | None = Field(
        default=None,
        description=(
            "Summary of the injected GWAS-effect sidecar (0.6), when the module carries one. Publishes "
            "the set of `effect_unit` values and the count of associations naming no effect allele, "
            "because both decide whether these effects can be used at all — and neither is visible "
            "from a row count."
        ),
    )
    expression_effects: ExpressionEffects | None = Field(
        default=None,
        description=(
            "Summary of the injected expression-effect sidecar (0.7), when the module carries one. "
            "Publishes the count of pairs with no `distance_to_gene` and the count naming no "
            "direction, because both decide whether these effects can be thresholded at all — and "
            "neither is visible from a row count."
        ),
    )
    locus_to_gene: OpenTargetsTable | None = Field(
        default=None,
        json_schema_extra=since("0.8.0"),
        description="Summary of the locus-to-gene sidecar (0.8, RM333), when the module carries one.",
    )
    colocalisations: OpenTargetsTable | None = Field(
        default=None,
        json_schema_extra=since("0.8.0"),
        description="Summary of the colocalisation sidecar (0.8, RM333), when the module carries one.",
    )
    consequences: OpenTargetsTable | None = Field(
        default=None,
        json_schema_extra=since("0.8.0"),
        description="Summary of the per-transcript consequence sidecar (0.8, RM236), when the module carries one.",
    )
    ld_pairs: LdPairs | None = Field(
        default=None,
        json_schema_extra=since("0.8.0"),
        description="Summary of the computed LD-pair sidecar (0.8, RM331), when the module carries one.",
    )
    literature: Literature | None = Field(
        default=None,
        description=(
            "Summary of the injected citation sidecar (0.5), when the module carries one. Carries the "
            "coverage counters as well as the fact-hash, because the fulltext check is partial by "
            "nature and a consumer must be able to tell 'checked and found' from 'never retrievable'."
        ),
    )
    clin_sig_concordance: ClinSigConcordance | None = Field(
        default=None,
        description=(
            "Summary of the clinical-significance concordance record (0.7), when the module carries "
            "one. Publishes the opposed and unchecked counts beside the row count, because a "
            "disagreement that crosses the pathogenic/benign line and one that does not are the "
            "distinction an author acts on, and an unreachable archive is not an archive that agreed."
        ),
    )
    sources: Sources | None = Field(
        default=None,
        description=(
            "Summary of the data-source licensing sidecar (0.5), when the module carries one. The "
            "one place a consumer can read what terms a compiled module was built under — which "
            "attributions must be reproduced, whether a ShareAlike obligation attaches, and whether "
            "the module may be sold — without re-deriving any of it from source names."
        ),
    )
    verification: Verification | None = Field(
        default=None,
        description=(
            "What was CHECKED, when the module carries an attestation that still matches its own "
            "authored bytes (RM45). Absent on a module nothing verified AND on one whose attestation "
            "went stale — both mean *says nothing*, which is the reading a consumer must land on. "
            "Out of `artifact.digest` and out of `content_signature`: evidence about a compile is not "
            "the authored data, so re-running a check must not mint a new content identity. Nothing "
            "in it is trusted; see the block's own field descriptions."
        ),
    )
    inputs: list[FileEntry] = Field(default_factory=list)
    content_signature: str | None = Field(
        default=None,
        description=(
            "Stable content identity over the RAW authored data rows (variants/studies + 0.4 table "
            "kinds), name- and Ensembl-independent (see `integrity.content_signature`). Unlike "
            "`artifact.digest` (compiled-parquet bytes, which move on recompile against a different "
            "reference), this survives import/recompile and metadata-strip — so a registry can dedup "
            "content across those paths. Optional and out of `artifact.digest`."
        ),
    )
    artifact: Artifact
    logs: list[FileEntry] = Field(
        default_factory=list,
        description=(
            "Optional per-version run/provenance log files, hashed like inputs. Each `name` is a "
            "path relative to the module dir, so both a top-level aggregate log (e.g. `run.log`) "
            "and per-role files under a `logs/` folder (e.g. `logs/researcher.log`, "
            "`logs/reviewer.log`) are supported. Absent logs do NOT invalidate a module. Kept out "
            "of `artifact.digest` so identical compiled data stays dedup-equal regardless of logs; "
            "full cross-version provenance is the union of every version's logs."
        ),
    )
    derived: list[FileEntry] = Field(
        default_factory=list,
        description=(
            "Optional byte hashes of the derived-fact sidecar CSVs beside the spec — "
            "`resolution.csv` plus the 0.5 fact tables (`frequencies`/`gene_metrics`/`literature`/"
            "`sources`). Kept OUT of `artifact.digest` and `content_signature`: these are evidence "
            "*about* a compile, not the authored data identity is built from, so re-running "
            "enrichment against a fresher source must not mint a new content identity. Absent "
            "entries do NOT invalidate a module. This is a BYTE hash for transport only — the "
            "authoritative identity of these tables stays the FACT hash "
            "(`compilation.resolution_signature`, and each sidecar block's own `signature`), which "
            "is what makes a human override and an enricher rewrite of the same content compare "
            "equal. Two hashes over one file, answering two questions; do not read this one as an "
            "identity."
        ),
    )
    provenance: Provenance | None = Field(
        default=None,
        description=(
            "Optional summary of a version's structured per-variant provenance (SPEC ROADMAP item "
            "1). The full items live in a hashed `provenance.json` (kept out of `artifact.digest`, "
            "like `logs`); this field carries only the generator/model/count/hash pointer."
        ),
    )
    panel: GenePanelSpec | None = Field(
        default=None,
        description=(
            "Set when the module was authored as a gene panel (SPEC ROADMAP item 7). Descriptive "
            "only in this version — the variant set is still enumerated in the artifact."
        ),
    )
    panel_provenance: PanelProvenance | None = Field(
        default=None,
        json_schema_extra=since("0.10.0"),
        description="Authored panel provenance, outside content_signature and artifact.digest",
    )
    logo: FileEntry | None = Field(
        default=None,
        description=(
            "Optional module logo image (png/jpg/jpeg), hashed like `inputs`. Kept OUT of "
            "`artifact.digest` so a logo swap is a PATCH (metadata only), not a new content "
            "identity. Consumers fall back to `display.icon`/`icon_set` when absent."
        ),
    )
    readme: FileEntry | None = Field(
        default=None,
        description=(
            "Optional module readme (md/txt/rst), hashed like `logo` and kept OUT of both identity "
            "halves — `artifact.digest` and `content_signature` — so correcting a caveat is a PATCH "
            "and never mints a new content identity. Prose ABOUT the module, never part of its "
            "content: the reason it is a `FileEntry` rather than text inlined into `display` is that "
            "a readme is unbounded (a small module's readme can outweigh its data) while `display` "
            "is inlined into every card and listing a catalog serves. Being listed and hashed here "
            "is what lets a registry, an installer or a mirror serve and verify the file at all; "
            "prose that only a catalog database knows is prose no manifest consumer can reach."
        ),
    )
    signature: Signature | None = Field(
        default=None,
        description="Optional detached Ed25519 signature over `artifact.digest` (SPEC §5).",
    )


def compiler_release(stamp: str, *, allow_prerelease: bool) -> Version:
    """Read a compiler stamp once for both species and release records, which import this module.

    Species lookup needs the release line, so it accepts 0.14.0rc1 and 0.14.0.dev2 as
    0.14.0. Release records need the exact release and refuse both. Authored versions
    keep their strict grammar.
    """
    token = stamp.strip().rsplit(" ", 1)[-1]
    if allow_prerelease:
        token = re.sub(r"(?:(?:a|b|rc)\d+(?:\.dev\d+)?|\.dev\d+)$", "", token)
    try:
        return parse_version(token)
    except ValueError as exc:
        raise ValueError(
            f"a compiler version stamp must end in MAJOR.MINOR.PATCH "
            f"(`0.7.0` or `just-dna-compiler 0.7.0`), got: {stamp!r}"
        ) from exc


def module_species(manifest: ModuleManifest) -> SpeciesResult:
    """Read the species evidence from a manifest using the same rule as a registry card."""
    return species_from_fields(
        species=manifest.species,
        genome_build=manifest.genome_build,
        compiler_version=manifest.compilation.compiler_version,
    )


def species_from_fields(
    *, species: int | None, genome_build: str, compiler_version: str | None
) -> SpeciesResult:
    """Prefer a statement, then the legacy human default, then the assembly, else withhold."""
    if species is not None:
        return SpeciesResult(species=species, source="stated")
    if compiler_version is None or not compiler_version.strip():
        use_default = True
    else:
        try:
            release = compiler_release(compiler_version, allow_prerelease=True)
        except ValueError:
            # A present stamp such as "just-dna-compiler unknown" cannot establish a legacy release.
            use_default = False
        else:
            use_default = release.as_tuple < (0, 14, 0)
    if use_default:
        return SpeciesResult(species=9606, source="pre_0_14_default")
    assembly = ASSEMBLIES.get(genome_build)
    taxon = assembly.taxon if assembly is not None else None
    return SpeciesResult(species=taxon, source="genome_build" if taxon is not None else "unknown")


def read_manifest(path: Path) -> ModuleManifest:
    """Load and validate a `manifest.json` from disk."""
    return ModuleManifest.model_validate_json(Path(path).read_text(encoding="utf-8"))


def write_manifest(manifest: ModuleManifest, path: Path) -> Path:
    """Write a manifest to disk as indented JSON. Returns the path written."""
    path = Path(path)
    # Reverse restores the authored keys, including an explicitly unknown digest. Preserve
    # which keys were omitted when the manifest crosses the JSON boundary.
    panel = manifest.panel_provenance
    exclude: dict[str, set[str] | bool] = {}
    if panel is not None:
        exclude["panel_provenance"] = set(PanelProvenance.model_fields) - panel.model_fields_set
    # Only the two new keys disappear when absent. Older fields retain their explicit nulls.
    if manifest.species is None:
        exclude["species"] = True
    if manifest.species_name is None:
        exclude["species_name"] = True
    path.write_text(manifest.model_dump_json(indent=2, exclude=exclude) + "\n", encoding="utf-8")
    return path
