"""`overrides.csv` — the authored overlay that lies on top of a derived table (RM124, 0.7).

Every derived sidecar this workspace writes is machine-produced and, until 0.7, also hand-editable:
the enricher merges rather than clobbers, so an existing row is authoritative and a re-run adds to it
instead of replacing it. That rule exists because these tables are human-overridable by design, and
its consequence is the single most important operational fact about a second pass — **to re-derive a
sidecar you delete it first, and deleting it discards every hand-curated row along with the stale
ones.** The 2026-08-12 cost amendment (CONSTITUTION Principle 9) names the class in its own words: a
derived table that is both machine-written and human-overridable can be edited into a state that is
not merely stale but a false claim, which wants a mechanism rather than a convention.

This is the mechanism. An overlay row records a correction *beside* the derived table rather than
inside it, so the derived files become pure build products — `derived = f(source, overlay)` — and
four things follow. Nothing is hand-edited, so re-derivation is non-destructive by construction
rather than by a wrapper being careful. A difference between a fresh row and a previous one means the
source revised, full stop. The **reason** for a correction travels with the module, which is what
makes this a record rather than a knob. And the terminal state becomes detectable: an overlay row
that no longer changes anything means the source caught up.

**The key is `(table, subject, member, field)`.** `subject` names the group a derived row belongs to
and `member` discriminates within it — `locus_index` for `resolution.csv`, `population` for
`frequencies.csv`, `assertion_id` for `gene_validity.csv`, empty for a table whose subject already
identifies exactly one row. One `member` column serves every covered table; a key that differs by
table is a rule every reader re-derives, differently.

**Empty `member` on a grouped table is group-scoped for `update`, and refused for `insert` and
`suppress`.** The asymmetry is deliberate. A group-scoped correction is a coherent thing to want —
*every locus this key resolves to has the wrong `source`* — and it is recoverable if wrong. A
group-scoped suppression silently drops every locus for one `variant_key` when the author almost
certainly meant one, and it is not recoverable by reading the result, because the rows are simply
absent. An `insert` under an empty member on a grouped table is not merely destructive but
incoherent: the row it would create has no member value to carry, so nothing could ever match it
again. The destructive and the incoherent operations refuse the wildcard; an author who genuinely
wants a whole group gone writes one row per member, and the count is small by construction.

**The dead end that asymmetry leaves, stated rather than papered over.** A derived row whose member
column is *null* cannot be named by any override, because an empty `member` cell already means "the
whole group". A `gene_validity.csv` row the source published no `assertion_id` for, and a
`clinical_assertions.csv` `not_found` row — whose null `variation_id` that model's own docstring calls
a **value**, the record that the archive was consulted and holds nothing — are both reachable by a
group-scoped `update` and unreachable by a `suppress`. A sentinel spelling for null was not invented
for it: that is a second key grammar in the column whose whole purpose is that there is only one, and
the remedy an author actually has (correct the row, or re-derive the table) costs them nothing. The
refusal message names the case rather than advising the impossible.

Dependency-light like every other module here: pydantic plus the leaf vocabularies, no polars.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import ClassVar

from pydantic import BaseModel, Field, ValidationError, ValidationInfo, field_validator, model_validator

from just_dna_format.assertions import ClinicalAssertionRow
from just_dna_format.base import OUTSIDE_CONTENT_IDENTITY, AuthoredModel, since, vocabulary
from just_dna_format.concordance import ClinSigConcordanceRow
from just_dna_format.consequences import ConsequenceRow
from just_dna_format.expression import ExpressionEffectRow
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.frequency import FrequencyRow
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.gene_validity import GeneValidityRow
from just_dna_format.gwas import GwasEffectRow
from just_dna_format.keys import cell_key, render
from just_dna_format.layout import SOURCES_CSV, sidecar_key
from just_dna_format.literature import LiteratureRow
from just_dna_format.locus_genes import ColocalisationRow, LocusToGeneRow
from just_dna_format.normalize import normalize_utc_timestamp
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vocab import check_vocab

#: What an `update` that reaches no row can say about the source having caught up with the author
#: (RM290). Closed (Principle 6), and three-valued like every answer here:
#:
#: * `sole` — the table holds a subject only while it is in question and is rewritten whole, so a
#:   subject leaving it has one reading: the question closed. Reported as `overlay_answer_vindicated`.
#: * `withheld` — the member can leave while the source agrees with the author (a re-derivation that
#:   renumbers the group), and it can leave for reasons that are not agreement, or be mistyped.
#:   Nothing here separates them, so the generic finding names every reading and claims none.
#: * `none` — the key is stable and the table is merged, so a source adopting the author's value
#:   leaves the row in place and the update keeps matching. Absence is never agreement.
VINDICATION_READINGS: frozenset[str] = frozenset({"sole", "withheld", "none"})


@dataclass(frozen=True)
class OverlayTarget:
    """What an overlay row means when it names one derived table.

    `subject_field` is the column whose value an overlay's `subject` carries; `member_field` is the
    within-group discriminator, or `None` for a table whose subject already identifies exactly one
    row. Both are **column names on `model`**, checked by a walked test rather than trusted — a
    registry is only as good as the guard that walks it (`@registry-completeness`).

    `vindication` is a member of `VINDICATION_READINGS`, and `vindication_reason` says why, as a field
    rather than a comment, so the decision for each table travels with the table (RM290).
    """

    model: type[BaseModel]
    subject_field: str
    member_field: str | None
    vindication: str
    vindication_reason: str

    def __post_init__(self) -> None:
        check_vocab(self.vindication, VINDICATION_READINGS, "OverlayTarget.vindication")
        if not self.vindication_reason.strip():
            raise ValueError(f"{self.model.__name__}: a vindication reading needs its reason")


_MERGED = (
    "none",
    "the key is the source's own stable identity and a pass merges rather than rewrites, so a source "
    "adopting the author's value still carries the row and the update still matches; an absent row "
    "was never written, was withdrawn, or is mistyped, and none of those is agreement",
)


#: The derived tables an overlay may correct, and how each one is keyed.
#:
#: **Membership is a decision rather than a count**: the merge-not-clobber derived sidecars settled on
#: 2026-08-28, the concordance record RM130 added the same day, and each sidecar a later release added
#: with its own entry below. The proposal that carries RM124 never enumerated its set, so the set is
#: stated here rather than counted, and the compiler's own test asserts an **equality** against its
#: table tuples, so a new sidecar landing without a decision here fails rather than shipping as a table
#: nobody can correct. This sentence opened with a number once, and the number went stale (RM392).
#:
#: `clin_sig_concordance.csv` is in for a *different* reason from the merge-not-clobber ones, and the
#: difference is worth keeping. It is not merge-not-clobber and never carried hand-curation to lose;
#: it is here because **an overlay row is the answer to the question it asks.** An author who has read a
#: contested subject and decided records that decision as an overlay row against it, carrying the
#: `reason` this table makes mandatory — which is what turns a finding into a record, and what makes
#: the vindication signal work: when the archive later moves, that row stops changing anything.
#:
#: The member column per table, and why each is the one it is:
#:
#: * `resolution.csv` — `locus_index`. RM115 published the merge rule as `subject`, not a uniqueness
#:   constraint: one `variant_key` legitimately resolves onto several loci and a pass replaces the
#:   group whole, so the subject names a *group of rows*.
#: * `frequencies.csv` — `population`. One variant carries a row per ancestry group.
#: * `gene_metrics.csv` — `dataset`. One gene carries a row per constraint release.
#: * `gene_validity.csv` — `assertion_id`, the source's own per-curation identity. Its key has two
#:   levels (`assertion_id` else the gene's grain), so a row the source published no id for can only
#:   be reached group-scoped, by `gene`. That is a real limit rather than an oversight: spelling the
#:   five-column grain into `subject` would be the per-table key grammar this design exists to avoid.
#: * `clinical_assertions.csv` — `variation_id`. One variant carries a row per ClinVar record.
#: * `literature.csv` / `gwas_effects.csv` — none. `pmid` and `association_id` each identify one row.
#: * `clin_sig_concordance.csv` — `genotype`. The record is per `(variant_key, genotype)` because the
#:   comparison is of an authored call for a genotype, so one variant carries a row per genotype the
#:   module annotates and the subject alone does not reach one of them.
#: * `expression_effects.csv` — `gene`. The record is per `(variant_key, gene)` because one variant is
#:   attributed to every gene within the model's window and genuinely moves them in different
#:   directions, so the subject alone reaches a group rather than a row. It reaches rows
#:   naming variants the module does not author — an overlay here corrects a claim about
#:   a locus, not about an annotation.
#: * `locus_to_gene.csv` / `colocalisations.csv` — `gene_id` / `right_study_locus_id` under the subject
#:   `study_locus_id`, the source's own grain (RM333). One variant is a member of several study loci, so
#:   a correction names the credible set it corrects; the corrected value is an input to the module's
#:   effector rubric, never a label (RM323's cut). Both tables also key on `variant_key` (members, not
#:   lead-only, 2026-11-04), and the overlay deliberately does not: a score or a colocalisation is a
#:   fact of the set and gene, whichever member asked, so an `update` reaches every member's row of
#:   that pair and may not write `variant_key` itself (it is a key column). An `insert` matches on the
#:   `variant_key` it supplies too, so it can add a second member's row to a pair. The limit is
#:   `suppress`: it removes every member's row of the pair, and cannot withdraw one member's. And two
#:   inserts of one pair for two members share the overlay's own key, so only one is accepted.
#: * `consequences.csv` — `transcript`. One variant carries a row per transcript (RM236).
#:
#: Both field descriptions below enumerate which column an overlay's `subject` and `member` land in,
#: and both are **derived from the registry rather than restated beside it** (`@registry-completeness`,
#: and the same rule `SOURCES_FIELDNAMES` follows one package over). They were hand-written prose and
#: had already lost `clin_sig_concordance.csv` — added to the registry in the same release that wrote
#: the sentence — which is the failure mode exactly: a description is a claim, it is not walked by any
#: test, and nothing tells a reader it is a table short.
OVERRIDABLE_TABLES: dict[str, OverlayTarget] = {
    "resolution.csv": OverlayTarget(
        ResolutionRow,
        "variant_key",
        "locus_index",
        "withheld",
        "a re-derivation replaces a subject's locus group whole (RM115) and `locus_index` is a position "
        "in that group, so the author's corrected locus can come back under another index, the "
        "source can have moved it elsewhere, or the key is mistyped",
    ),
    "frequencies.csv": OverlayTarget(FrequencyRow, "variant_key", "population", *_MERGED),
    "gene_metrics.csv": OverlayTarget(GeneMetricsRow, "gene", "dataset", *_MERGED),
    # A source adopting the author's classification here does not remove a row: it adds a newer
    # curation to the currency group and the corrected one stays, still matched. That is a value
    # comparison against the group's CURRENT row, not an absence, and it is RM311.
    "gene_validity.csv": OverlayTarget(GeneValidityRow, "gene", "assertion_id", *_MERGED),
    "clinical_assertions.csv": OverlayTarget(ClinicalAssertionRow, "variant_key", "variation_id", *_MERGED),
    "literature.csv": OverlayTarget(LiteratureRow, "pmid", None, *_MERGED),
    "gwas_effects.csv": OverlayTarget(GwasEffectRow, "association_id", None, *_MERGED),
    "clin_sig_concordance.csv": OverlayTarget(
        ClinSigConcordanceRow,
        "variant_key",
        "genotype",
        "sole",
        "the record holds contested subjects only and is rewritten whole, so a subject leaving it means "
        "the disagreement ended (RM117)",
    ),
    "expression_effects.csv": OverlayTarget(ExpressionEffectRow, "variant_key", "gene", *_MERGED),
    # The Open Targets lane (0.8, RM333/RM236): where longevitymap v2's hand-curated causal and
    # effector inputs go, as corrections to a derived input rather than an authored label (RM323's cut).
    "locus_to_gene.csv": OverlayTarget(LocusToGeneRow, "study_locus_id", "gene_id", *_MERGED),
    "colocalisations.csv": OverlayTarget(
        ColocalisationRow, "study_locus_id", "right_study_locus_id", *_MERGED
    ),
    "consequences.csv": OverlayTarget(ConsequenceRow, "variant_key", "transcript", *_MERGED),
}


#: Why an author cannot correct each of these derived tables through `overrides.csv` (RM675).
#: Use the table key even when the file has another spelling. The licence gate reads only the
#: licence table, which has its own merge path (`just_dna_enricher.licensing.merge_sources_file`).
NON_OVERRIDABLE_TABLE_REASONS: dict[str, str] = {
    SOURCES_CSV: (
        "Edit the licence terms directly in the module's licence file. The compiler checks that file, "
        "and an overlay would give a second version of the same terms."
    ),
    "clin_sig_authority_calls.csv": (
        "Record your response in an override of clin_sig_concordance.csv. Changing an archive's "
        "published call could attribute a classification to ClinVar that it never made."
    ),
    "ld_pairs.csv": (
        "This r² belongs to the reference panel. Substituting a cohort's r² would attribute it "
        "to the panel. If the study's ancestry is wrong, correct it in studies.csv and rerun enrichment."
    ),
    "gwas_summary_stats.csv": (
        "These tests are the study's published results. A study and variant can have several ordered "
        "allele pairs. One update could assign the same signed effect to opposite orientations "
        "and pass it off as the study's result."
    ),
    "catalog_score_terms.csv": (
        "This table preserves the published Catalog score. Only authored rows in model_terms.csv "
        "can override its terms for a bound model."
    ),
}


def _by_column(field: str) -> str:
    """`\u0060col\u0060 for a/b/c, \u0060col\u0060 for d` — the registry's own grouping, spelled for a field description."""
    groups: dict[str, list[str]] = {}
    for csv_name, target in OVERRIDABLE_TABLES.items():
        column = getattr(target, field)
        if column is not None:
            groups.setdefault(column, []).append(csv_name.removesuffix(".csv"))
    return ", ".join(f"`{column}` for {'/'.join(tables)}" for column, tables in groups.items())


#: The tables an overlay may name — a closed vocabulary (Principle 6), read off the registry so the
#: two cannot disagree.
VALID_OVERRIDE_TABLES: frozenset[str] = frozenset(OVERRIDABLE_TABLES)

#: What an overlay row does to the derived table. Closed (Principle 6).
#:
#: All three are **idempotent set operations by construction**, and that is what buys the round trip
#: rather than a `previous_value` column: `update` to a value already present is a no-op, `insert` of
#: a row already keyed `(subject, member)` is a no-op, `suppress` of a row already absent is a no-op.
#: `reverse_module` emits the post-overlay derived table plus the overlay, so the overlay applies
#: twice — and the fixed point is checked by test rather than assumed.
VALID_OVERRIDE_OPERATIONS: frozenset[str] = frozenset({"update", "insert", "suppress"})

#: Per-member prose the marker carries into `authoring_reference()` — the member *name* does not
#: carry the whole rule for any of the three.
_OPERATION_MEANINGS: dict[str, str] = {
    "update": (
        "correct one field of a derived row. The only operation that may go group-scoped: an empty "
        "`member` on a grouped table corrects every row under the subject"
    ),
    "insert": (
        "supply a row the source has no answer for, written as several overlay rows sharing "
        "(table, subject, member), one per field, so the table has one shape rather than two. The "
        "row is appended at the END of its subject's group, in the order the overlay rows appear"
    ),
    "suppress": (
        "remove a derived row the author rejects. Refuses an empty `member` on a grouped table: "
        "dropping a whole group is not recoverable by reading the result"
    ),
}


class OverrideRow(AuthoredModel):
    """One authored correction to one cell (or one row) of one derived table.

    An `AuthoredModel` and not a fact model, which is the whole distinction: a human writes this,
    every other row in the tables it names is machine-written. So it carries the reserved-
    namespace guard and the shared field validators, and it is inside `content_signature` — a
    correction is part of what the module says.

    **Inside it by its first six columns only (S87).** `table`/`subject`/`member`/`field`/
    `operation`/`value` say *what* the correction is, and two modules differing in any of them
    assert different things. `reason`/`decided_by`/`decided_at` say why, who and when — provenance
    beside the claim, which nothing in the compiler or enricher reads and which is exactly the cell
    an author improves on a second pass. They are marked `OUTSIDE_CONTENT_IDENTITY`, which
    `content_signature` alone reads: rewording a reason is a patch, as fixing a README caveat is
    (S25), rather than a new content identity for byte-identical data. Everything else still
    carries them — `overrides.parquet`, the raw-bytes hash of `overrides.csv` in `manifest.inputs`
    and therefore the verification binding (editing a reason still un-closes a module, and still
    moves `artifact.digest`), `reverse`, and every `model_dump()` writer. **Not `exclude=True`**:
    the consumer's candidate was the stamped-column mechanism, and it would have emptied `reason`
    in `draft._authored_dump` and every other writer that serializes a row through `model_dump()`
    — a drafted overlay row the compiler then refuses for the blank it itself wrote.

    The line is drawn here and not on `variants.csv`, where `curator`/`method` are inside the
    signature: those are folded from `defaults:` as content (RM37) and moving them would re-key
    every published module, so that asymmetry is carried rather than repaired. Decided with the
    maintainer on 2026-09-03, before 0.7 was cut, because no published module carries an overlay
    and the window in which excluding these moves nothing is the release.
    """

    #: `(table, subject, member, field)` — what makes two overlay rows the same overlay row, so a
    #: duplicate is caught by the compiler's ordinary duplicate-key check rather than by silently
    #: letting the later row win.
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("table", "subject", "member", "field")

    table: str = Field(
        description=(
            "The derived table this row corrects, by its authored filename (e.g. 'resolution.csv'). "
            "The overlay lies on a table the module CARRIES — it never creates one."
        ),
        json_schema_extra={**vocabulary("overridable_table", VALID_OVERRIDE_TABLES), **since("0.7.0")},
    )
    subject: str = Field(
        json_schema_extra=since("0.7.0"),
        description=(
            "The value identifying the group of derived rows this corrects, in the named table's own "
            f"subject column: {_by_column('subject_field')}."
        ),
    )
    member: str | None = Field(
        json_schema_extra=since("0.7.0"),
        default=None,
        description=(
            "The within-group discriminator, in the named table's own member column — "
            f"{_by_column('member_field')}. Empty for a table whose subject already identifies one "
            "row, and empty on a grouped table means group-scoped, which only `update` accepts."
        ),
    )
    field: str | None = Field(
        json_schema_extra=since("0.7.0"),
        default=None,
        description=(
            "The column being written, for `update` and `insert`. Empty (and required empty) for "
            "`suppress`, which names a row rather than a cell. It may not name the table's own "
            "subject or member column: re-keying a row is a suppress plus an insert, not a "
            "correction."
        ),
    )
    operation: str = Field(
        description="What this row does: update|insert|suppress",
        json_schema_extra={
            **vocabulary("override_operation", VALID_OVERRIDE_OPERATIONS, notes=_OPERATION_MEANINGS),
            **since("0.7.0"),
        },
    )
    value: str | None = Field(
        json_schema_extra=since("0.7.0"),
        default=None,
        description=(
            "The value to write, read with the target column's own type (so '5' lands in an int "
            "column as 5). Empty on an `update` clears the cell to absent, which the target model "
            "refuses where the column is required. Required empty for `suppress`."
        ),
    )
    # The three provenance columns are marked `OUTSIDE_CONTENT_IDENTITY` — outside
    # `content_signature`, inside every other surface. The class docstring has the rule (S87).
    reason: str = Field(
        json_schema_extra={**OUTSIDE_CONTENT_IDENTITY, **since("0.7.0")},
        description=(
            "Why this correction was made, in a sentence. REQUIRED, and that is what makes the "
            "overlay a record rather than a knob: a derived cell that disagrees with its source is a "
            "claim, and a claim with no reason beside it is indistinguishable from a mistake."
        ),
    )
    decided_by: str | None = Field(
        json_schema_extra={**OUTSIDE_CONTENT_IDENTITY, **since("0.7.0")},
        default=None,
        description="Who decided it (a curator, a panel, a tool run)",
    )
    decided_at: str | None = Field(
        json_schema_extra={**OUTSIDE_CONTENT_IDENTITY, **since("0.7.0")},
        default=None,
        description=(
            "When it was decided — ISO-8601, canonicalized to UTC on load. A bare date is accepted "
            "and reads as midnight UTC."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _reason_is_the_point(cls, data: object) -> object:
        """A `reason` column that is **present and blank** gets its own sentence.

        `@specific-rejection`: a generic rejection is a dead end where a specific one is a fix, and
        this is the column an author is most likely to leave empty and the one the whole table exists
        for. Runs on the RAW dict, before coercion, like every other guard on an authored model.

        **Keyed on the column being present**, which is the precise reading and not a hedge. A CSV
        row always carries every header key (`_load_csv_rows` maps a blank cell to `None` and keeps
        it), so this is exactly the authoring case. A dict with no `reason` key at all is a *missing
        column*, which pydantic's own "Field required" already names correctly — and it is also the
        shape every registry guard uses when it validates one field at a time to discover what a
        model enforces, so raising there would blind them (`@registry-completeness`).
        """
        if isinstance(data, dict) and "reason" in data and not str(data["reason"] or "").strip():
            raise ValueError(
                "an override needs a `reason`. It is required on purpose: an overlay row is a "
                "recorded judgement that a derived value is wrong, and a judgement with no reason "
                "beside it cannot be told from a mistake by anyone reading the module later — "
                "including you. One sentence naming what you checked is enough."
            )
        return data

    @field_validator("table")
    @classmethod
    def _validate_table(cls, v: str) -> str:
        reason = NON_OVERRIDABLE_TABLE_REASONS.get(sidecar_key(v))
        if reason is not None:
            raise ValueError(f"{v!r} cannot be overridden through overrides.csv. {reason}")
        return check_vocab(v, VALID_OVERRIDE_TABLES, "table")

    @field_validator("operation")
    @classmethod
    def _validate_operation(cls, v: str) -> str:
        return check_vocab(v, VALID_OVERRIDE_OPERATIONS, "operation")

    @field_validator("subject", "reason")
    @classmethod
    def _require_content(cls, v: str, info: ValidationInfo[object]) -> str:
        text = v.strip()
        if not text:
            raise ValueError(f"{info.field_name} may not be blank")
        return text

    @field_validator("member", "field")
    @classmethod
    def _strip_key_columns(cls, v: str | None) -> str | None:
        """`member` and `field` are key columns, so they are stored the way they are compared.

        `subject` was stripped and these two were not, while `apply_overrides` groups on
        `(row.member or "").strip()` and `_TABLE_DUPE_KEYS` keys on the raw value. Two rows differing
        only by a trailing space in `member` were therefore distinct to the duplicate check and one
        group to the apply, where the second silently won — no error, no warning, and the losing
        correction simply absent from the build product.

        Not reachable from an authored file today, because `load_csv_rows` strips every cell before
        the model sees it. That is a property of one caller and not of the model, and this class is
        public: a consumer building an `OverrideRow` in memory meets the raw value.
        """
        if v is None:
            return None
        return v.strip() or None

    @field_validator("decided_at", mode="before")
    @classmethod
    def _canonical_decided_at(cls, v: object) -> str | None:
        """One spelling, enforced on load — `normalize.normalize_utc_timestamp`.

        The value reaches `overrides.parquet` and therefore `artifact.digest`, where two spellings of
        one instant would be two identities for one overlay.
        """
        return normalize_utc_timestamp(v if v is None or isinstance(v, str) else str(v))

    @model_validator(mode="after")
    def _operation_and_key_agree(self) -> "OverrideRow":
        """The rules that need `table`, `operation`, `member` and `field` in hand at once.

        Every one of them is structural — it reads the overlay row and the registry and nothing
        else — which is what makes each **stable across the round trip**. `reverse_module` emits the
        post-overlay derived table, so on the second lap every override is a no-op by construction;
        a rule that consulted the derived rows would refuse (or warn) on a module and stay silent on
        its own round trip, and `manifest.compilation.warnings` is a published field.
        """
        target = OVERRIDABLE_TABLES[self.table]
        member = (self.member or "").strip()
        field = (self.field or "").strip()

        if target.member_field is None and member:
            raise ValueError(
                f"member is not used by {self.table}: its subject column "
                f"{target.subject_field!r} already identifies exactly one row, so there is no group "
                f"to discriminate within. Leave member empty."
            )
        if target.member_field is not None and not member and self.operation != "update":
            raise ValueError(
                f"{self.operation} on {self.table} needs a member: {self.table} keys a subject onto "
                f"a GROUP of rows ordered by {target.member_field!r}, and only `update` may go "
                f"group-scoped. A group-scoped suppress drops every row under {self.subject!r} when "
                f"one was almost certainly meant, and is not recoverable by reading the result; a "
                f"group-scoped insert would create a row with no member value to match on. Write "
                f"one row per member instead — unless the row you mean carries NO "
                f"{target.member_field!r} at all, which no override can name: correct it with a "
                f"group-scoped `update`, or re-derive the table."
            )

        if self.operation == "suppress":
            if field:
                raise ValueError(
                    f"suppress names a ROW, not a cell, so field must be empty (got {field!r}). To "
                    f"correct one column, use operation=update."
                )
            if self.value is not None and self.value.strip():
                raise ValueError(f"suppress writes nothing, so value must be empty (got {self.value!r}).")
            return self

        if not field:
            raise ValueError(f"{self.operation} needs a field naming the column it writes.")
        if field not in target.model.model_fields:
            raise ValueError(
                f"{field!r} is not a column of {self.table}. Its columns are "
                f"{sorted(target.model.model_fields)}."
            )
        if field in {target.subject_field, target.member_field}:
            raise ValueError(
                f"{field!r} is {self.table}'s own "
                f"{'subject' if field == target.subject_field else 'member'} column, which is what "
                f"an overlay row keys ON. Re-keying a derived row is a suppress plus an insert, not "
                f"a correction — writing it here would leave this overlay row matching nothing the "
                f"moment it applied."
            )
        # A key column the overlay does not key on (`variant_key` on the two study-locus tables, RM333)
        # is re-keying too: an update reaching several members' rows would give them one key.
        if self.operation == "update" and field in getattr(target.model, "_KEY_FIELDS", ()):
            raise ValueError(
                f"{field!r} is part of {self.table}'s row key, so writing it re-keys the rows the "
                f"update reaches (every row under subject and member, possibly several) rather than "
                f"correcting them. Re-keying a derived row is a suppress plus an insert."
            )
        return self


def _rebuild(row: BaseModel, changes: dict[str, str | None]) -> BaseModel:
    """`row` with `changes` written into it, re-validated through its own model.

    Re-validating rather than `setattr`-ing is the point: the string an author wrote lands in the
    column's own type, every field validator runs against it, and so does every cross-field one — a
    `ResolutionRow` whose `alts` is corrected without its parallel `vrs_id` is refused here, which is
    the same net a hand-edit would have gone through.
    """
    model = type(row)
    data: dict[str, object] = {name: getattr(row, name) for name in model.model_fields}
    data.update(changes)
    return model.model_validate(data)


def _key_cell(row: BaseModel, name: str) -> str:
    """A derived row's column as a key compares it: through the keying layer (RM543, D5), so a stored
    `APOE` and an overlay's `apoe`, or a stored `A/G` and an overlay's `G/A`, are one key."""
    return render(cell_key(type(row), name, getattr(row, name, None)))


def _canonical_key_cell(sample: BaseModel | None, field_name: str | None, value: str) -> str:
    """`value` as the target model would actually *store* it in `field_name`.

    **The overlay's key cells are raw author text and the derived rows are canonical**, so comparing
    the two directly is comparing a spelling against a value. `FrequencyRow.population` is the case
    that proves it: `normalize_population` lowercases, so an overlay `member=AFR` matched no row of a
    table full of `afr`. Every operation went wrong differently, and the worst went wrong silently —
    an `insert` believed the row was absent and appended a duplicate, so **each `compile → reverse →
    compile` lap appended another copy** and the Principle 7 fixed point this whole design rests on
    was broken by a capital letter. Nothing caught it: `FrequencyRow` is in neither `_TABLE_DUPE_KEYS`
    nor the frequency checks. A `suppress` silently removed nothing, and an `update` warned that a row
    plainly present "is not carried".

    The canonicalization runs through the model itself rather than through a table of per-column
    rules, because a table of rules is a second copy of every validator — and `population` was only
    the first: `locus_index` is an `int`, so `"01"` has the same shape. Writing the cell onto a real
    row of the table is what makes it the model's own answer.

    Falls back to the raw value when there is no row to write onto (an empty table matches nothing
    anyway) or when the model refuses it (an unholdable value matches nothing either, and an `update`
    then reports that honestly).
    """
    if sample is None or field_name is None or not value:
        return value
    try:
        return _key_cell(_rebuild(sample, {field_name: value}), field_name)
    except ValidationError:
        # Refused by the model: keyed by the column's rule all the same, so `G/A` meets a stored `A/G`
        # on a table whose validator refuses the unsorted spelling (RM543).
        return render(cell_key(type(sample), field_name, value))


def overlay_key(table: str, part: str, value: str | None) -> str:
    """An overlay's raw `subject` or `member` (`part`) for `table` in its column's canonical key form (RM543).

    For a caller comparing an overlay's answer against rows of the target table, which must key both sides alike:
    `RS123` and `chr12:5:A` name the rows stored `rs123` and `12:5:A`, `G/A` the genotype stored `A/G`. A table
    the overlay does not cover, or a part with no column (a subject-only table's member), is returned as given.
    """
    if value is None or value == "":
        return value or ""
    target = OVERRIDABLE_TABLES.get(table)
    column = None if target is None else (target.subject_field if part == "subject" else target.member_field)
    if target is None or column is None:
        return value
    return render(cell_key(target.model, column, value))


def overlay_coherence_errors(overrides: Sequence[OverrideRow]) -> list[str]:
    """The file-level rules, which no single row can answer: one operation per key group.

    A duplicate `(table, subject, member, field)` is the model's own `_KEY_FIELDS` and is caught by
    the compiler's ordinary duplicate-row check, so it is not repeated here.
    """
    errors: list[str] = []
    operations: dict[tuple[str, str, str], set[str]] = {}
    order: list[tuple[str, str, str]] = []
    for row in overrides:
        key = (row.table, row.subject, (row.member or "").strip())
        if key not in operations:
            operations[key] = set()
            order.append(key)
        operations[key].add(row.operation)
    for key in order:
        if len(operations[key]) > 1:
            table, subject, member = key
            errors.append(
                CodedError(
                    "overlay_operations_mixed",
                    f"overrides.csv: {table} subject={subject!r} member={member!r} carries more than "
                    f"one operation ({sorted(operations[key])}). An insert is written as several rows "
                    f"sharing that key, one per field, so a key names one decision — mixing operations "
                    f"under it has no defined order.",
                )
            )
    return errors


#: One key group of an overlay as the TABLE stores its key: the spelling the author used first (the
#: label every message names), the canonical `(subject, member)` pair, the rows in authored order, and
#: every spelling the group was written under.
_KeyGroup = tuple[tuple[str, str], tuple[str, str], list[OverrideRow], list[tuple[str, str]]]


def _key_groups(
    target: OverlayTarget, sample: BaseModel | None, mine: Sequence[OverrideRow]
) -> list[_KeyGroup]:
    """Group `mine` by key **as the target model stores it**, in first-seen order.

    Grouping by the raw authored key was the second half of the `_canonical_key_cell` defect: the
    *match* went through the model, so `member=AFR` and `member=afr` each reached the same `afr` row,
    but the *grouping* did not — so they were two groups, each with one operation, and the
    file-level "one operation per key group" rule had nothing to refuse. An `update` under one
    spelling beside a `suppress` under the other applied both (row corrected, then deleted, no
    error), and two `update`s of one field under two spellings let the second silently win, which
    is exactly the outcome `_strip_key_columns` describes as repaired for trailing whitespace.

    Canonicalized against `sample` once, up front: the merge needs every key before the first
    operation runs. With no row to canonicalize against (an empty table) the raw spelling stands,
    which is also what the match would fall back to.
    """
    raw_order: list[tuple[str, str]] = []
    raw_groups: dict[tuple[str, str], list[OverrideRow]] = {}
    for row in mine:
        raw = (row.subject, (row.member or "").strip())
        if raw not in raw_groups:
            raw_groups[raw] = []
            raw_order.append(raw)
        raw_groups[raw].append(row)
    merged: dict[tuple[str, str], _KeyGroup] = {}
    order: list[tuple[str, str]] = []
    for raw in raw_order:
        subject, member = raw
        canonical = (
            _canonical_key_cell(sample, target.subject_field, subject),
            _canonical_key_cell(sample, target.member_field, member),
        )
        if canonical not in merged:
            merged[canonical] = (raw, canonical, [], [])
            order.append(canonical)
        merged[canonical][2].extend(raw_groups[raw])
        merged[canonical][3].append(raw)
    return [merged[canonical] for canonical in order]


def _spelling_errors(table: str, groups: Sequence[_KeyGroup]) -> list[str]:
    """The file-level rules again, over the groups the model sees rather than the ones the author
    spelled — only where the two differ, since `overlay_coherence_errors` has already ruled on a
    group written one way and a second copy of its message would be a rerun (`@no-rerun-with-counts`)."""
    errors: list[str] = []
    for _label, canonical, rows, spellings in groups:
        if len(spellings) < 2:
            continue
        spelled = ", ".join(f"subject={s!r} member={m!r}" for s, m in spellings)
        stored = f"subject={canonical[0]!r} member={canonical[1]!r}"
        operations = sorted({row.operation for row in rows})
        if len(operations) > 1:
            errors.append(
                CodedError(
                    "overlay_operations_mixed",
                    f"overrides.csv: {table} {stored} is written under more than one spelling "
                    f"({spelled}) and the spellings carry more than one operation ({', '.join(operations)}). "
                    f"The table stores the key as {stored}, so they are one key group, and a key group "
                    f"carries exactly one operation.",
                )
            )
            continue
        fields: dict[str, int] = {}
        for row in rows:
            if row.operation == "update":
                fields[row.field or ""] = fields.get(row.field or "", 0) + 1
        for field_name, count in fields.items():
            if count > 1:
                errors.append(
                    CodedError(
                        "overlay_field_stated_twice",
                        f"overrides.csv: {table} {stored} field={field_name!r} is stated by {count} rows "
                        f"under different spellings of the key ({spelled}). The table stores the key as "
                        f"{stored}, so the later row would silently win; state each cell once.",
                    )
                )
    return errors


def apply_overrides(
    table: str,
    rows: Sequence[BaseModel],
    overrides: Sequence[OverrideRow],
    *,
    defer_unmatched: bool = False,
) -> tuple[list[BaseModel], list[str], list[str]]:
    """Lay the overlay rows naming `table` over its derived `rows`. Returns `(rows, errors, warnings)`.

    The returned list is the table **as the module asserts it**, which is what every downstream
    reader wants: the parquet is built from it, the fact signatures and `resolution_signature` are
    over it, and `reverse_module` emits it. Overlay rows naming another table are ignored, so a
    caller passes the whole file and this picks its own out.

    **Order is load-bearing** (parquet bytes depend on it), so:

    * `update` edits a row in place and moves nothing;
    * `suppress` removes a row and reorders nothing that remains;
    * `insert` appends at the **end of its subject's group** — after the last row already carrying
      that subject, or at the end of the table when the subject has no group yet — in the order the
      overlay rows appear. Placement is a function of the overlay's own authored order, which the
      round trip already preserves, rather than of a sort over values a corrected cell could move.

    **A no-op is not a finding, and that is forced rather than tidy.** After `reverse_module` the
    derived table is post-overlay, so on the second lap update-already-equal, insert-already-present
    and suppress-already-absent are *all three* true of a perfectly healthy module. Reporting any of
    them would make a module and its own round trip disagree on `manifest.compilation.warnings`, a
    published field. An `update` matching no row is the one mismatch an overlay operation cannot
    manufacture for itself, because an update never creates a row.

    **Two warnings come out of here, and the second is a record rather than a mismatch.** A `suppress`
    removes a row and leaves no trace of the removal anywhere in the build product, so RM131 has it
    say so — counted over the *overlay's* rows and aggregated by reason, which is what keeps it from
    being the lap-1-only line the paragraph above rules out. `_suppression_warnings` argues both.

    **The overlay is stable; the derived table under it was not, and RM137 is that repair.** For the
    two tables in `LOSSY_OVERLAY_TABLES` the compiler rebuilds from something narrower than the file
    it read, so an `update` naming a dropped row matched on lap 1 and reported on lap 2 — the exact
    disagreement this function exists to avoid, arriving through the derivation rather than the
    overlay. Applying the overlay after the drop is still refused (the checks must see what the module
    asserts) and reverse still has no source for rows the artifact does not hold. What changed is the
    *finding*: `defer_unmatched=True` suppresses the warning here, and the caller splits it with
    `update_targets` + `classify_update_targets` once it can answer **could this module carry that row
    at all** — a property of the module, so it says the same thing on both laps. The six other tables
    rebuild whole and keep the message below unchanged.
    """
    target = OVERRIDABLE_TABLES[table]
    mine = [row for row in overrides if row.table == table]
    result: list[BaseModel] = list(rows)
    errors: list[str] = []
    unmatched: list[tuple[str, str]] = []
    if not mine:
        return result, errors, []

    groups = _key_groups(target, result[0] if result else None, mine)
    errors.extend(_spelling_errors(table, groups))
    if errors:
        return result, errors, []

    for key, _canonical, group, _spellings in groups:
        subject, member = key
        operation = group[0].operation
        # Canonicalized against a row of the table being corrected, and re-read **per group** rather
        # than once: an `insert` earlier in this loop may be the only row there is to ask.
        sample = result[0] if result else None
        subject_key = _canonical_key_cell(sample, target.subject_field, subject)
        member_key = _canonical_key_cell(sample, target.member_field, member)
        matched = [
            index
            for index, row in enumerate(result)
            if _key_cell(row, target.subject_field) == subject_key
            and (
                target.member_field is None or not member or _key_cell(row, target.member_field) == member_key
            )
        ]

        if operation == "update":
            if not matched:
                unmatched.append(key)
                continue
            changes = {row.field or "": (row.value or None) for row in group}
            # Aggregated **by reason**, not per row, which matters exactly where it is easiest to
            # miss: a group-scoped update over a `variant_key` that resolves to fifty loci would
            # otherwise print one identical refusal fifty times. Insertion order is the order the
            # reasons were first met, so the report is deterministic.
            refusals: dict[str, int] = {}
            for index in matched:
                try:
                    result[index] = _rebuild(result[index], changes)
                except ValidationError as exc:
                    refusals[str(exc)] = refusals.get(str(exc), 0) + 1
            errors.extend(
                CodedError(
                    "overlay_update_invalid",
                    f"overrides.csv: update of {table} subject={subject!r} member={member!r} produces "
                    f"a row the table refuses, on {count} of {len(matched)} row(s) it reaches: {reason}",
                )
                for reason, count in refusals.items()
            )
        elif operation == "suppress":
            for index in reversed(matched):
                del result[index]
        else:  # insert
            # A key column beyond subject and member (`variant_key` on the study-locus tables) narrows
            # the match, so an insert of a second member's row of a pair is not taken for the first's.
            extra_keys = {
                row.field or "": row.value or ""
                for row in group
                if (row.field or "") in getattr(target.model, "_KEY_FIELDS", ())
                and (row.field or "") not in {target.subject_field, target.member_field}
            }
            matched = [
                index
                for index in matched
                if all(
                    _key_cell(result[index], name) == _canonical_key_cell(sample, name, value)
                    for name, value in extra_keys.items()
                )
            ]
            if matched:
                continue  # already present — the idempotent no-op the round trip depends on
            data: dict[str, str | None] = {target.subject_field: subject}
            if target.member_field is not None:
                data[target.member_field] = member
            for row in group:
                data[row.field or ""] = row.value or None
            try:
                built = target.model.model_validate(data)
            except ValidationError as exc:
                errors.append(
                    CodedError(
                        "overlay_insert_invalid",
                        f"overrides.csv: insert into {table} subject={subject!r} member={member!r} "
                        f"does not make a valid row: {exc}. An insert supplies every column the table "
                        f"requires, one overlay row per field.",
                    )
                )
                continue
            # Off the BUILT row, not off the overlay's raw `subject`: the model has just canonicalized
            # it, so this is the one place the answer needs no re-derivation. Placing an insert by a
            # spelling the table does not use would put it at the end of the table instead of at the
            # end of its group — a row-order difference, and parquet bytes follow row order.
            built_subject = _key_cell(built, target.subject_field)
            tail = [
                index
                for index, row in enumerate(result)
                if _key_cell(row, target.subject_field) == built_subject
            ]
            result.insert(tail[-1] + 1 if tail else len(result), built)

    return (
        result,
        errors,
        ([] if defer_unmatched else _unmatched_warnings(table, unmatched))
        + _suppression_warnings(table, mine),
    )


def update_targets(
    table: str,
    rows: Sequence[BaseModel],
    overrides: Sequence[OverrideRow],
) -> list[tuple[tuple[str, str], bool]]:
    """Every `update` target on `table`, with whether it reached a row — the raw finding (RM137).

    **Matched targets are returned too, and that is the whole point.** The unreachable finding has to
    fire whether or not the row is there today, or it is lap-dependent all over again: on lap 1 an
    uncited literature row is present and the update *matches*, and on lap 2 the row is gone. Reporting
    only the unmatched ones reproduces exactly the defect this item is about.

    Exists so a caller can classify the finding **where the inputs to do so are in scope**, which is
    not where the overlay is applied. `apply_overrides` runs early, before any check reads a row; the
    question *could the artifact ever have carried this row* needs `studies.csv` and the citing tables,
    which both `validate_spec` and `compile_module` load later. Pass `defer_unmatched=True` to
    `apply_overrides` and call this instead, on the **pre-overlay** rows — apply rebinds its input, and
    an `insert` earlier in the same overlay would otherwise make a later update look matched.

    Matching is `apply_overrides`' own, through the same `_canonical_key_cell`/`_cell` pair rather than
    restated here: two statements of one rule drift, and this one would drift silently — the caller
    would report a subject as unreached that the apply had just corrected.
    """
    target = OVERRIDABLE_TABLES[table]
    result = list(rows)
    targets: list[tuple[tuple[str, str], bool]] = []
    mine = [row for row in overrides if row.table == table]
    for key, _canonical, group, _spellings in _key_groups(target, result[0] if result else None, mine):
        subject, member = key
        if group[0].operation != "update":
            continue
        sample = result[0] if result else None
        subject_key = _canonical_key_cell(sample, target.subject_field, subject)
        member_key = _canonical_key_cell(sample, target.member_field, member)
        matched = any(
            _key_cell(row, target.subject_field) == subject_key
            and (
                target.member_field is None or not member or _key_cell(row, target.member_field) == member_key
            )
            for row in result
        )
        targets.append((key, matched))
    return targets


#: The two overridable tables `reverse_module` rebuilds from something NARROWER than the file the
#: compiler read, which is the whole of RM137. `literature.csv` loses its uncited rows before the
#: parquet (`@uncited-literature-dropped`) and is rebuilt *from* that parquet; `resolution.csv` has no
#: parquet at all and is rebuilt from the SNP core, which re-emits only positioned rows. The other six
#: rebuild whole, so an `update` reaching nothing there is unmatched on **both** laps already and
#: needs none of this — the predicate is only defined where the loss is.
LOSSY_OVERLAY_TABLES: frozenset[str] = frozenset({"literature.csv", "resolution.csv"})


#: The tables where an `update` reaching no row has a **known** meaning rather than an ambiguous one
#: (RM117): those whose `vindication` is `sole`. Read off the registry (RM290), so a table earns the
#: reading by a decision recorded beside its key, never by being named here. Today that is
#: `clin_sig_concordance.csv` alone, and a test pins the set.
VINDICATING_OVERLAY_TABLES: frozenset[str] = frozenset(
    name for name, target in OVERRIDABLE_TABLES.items() if target.vindication == "sole"
)


def classify_vindicated_answers(table: str, targets: Sequence[tuple[tuple[str, str], bool]]) -> list[str]:
    """An overlay answer whose conflict the archive has since resolved — the author was right (RM117).

    **This is the one trust signal in the format that is available nowhere else, and it costs nobody a
    decision.** An author records a judgement against a contested subject; later the authorities agree,
    the enricher stops writing that subject into the record, and the overlay row reaches nothing. On
    every other table that state is ambiguous. Here it is not: the record holds contested subjects
    only and is rewritten whole, so leaving it means the contest ended.

    **It replaces a message that was actively misleading**, which is why it is worth a code of its own.
    The generic finding offers *the subject may be mistyped, or the correction may be aimed at a row
    the compiler drops* — put to an author in the one case where their judgement was vindicated.

    **It says nothing about who was right about the biology**, and the wording is careful: the
    authorities agreed, and the author's row is now unnecessary. That the archive moved toward the
    author is an observation about the record, not a verdict — the same restraint the concordance
    tables keep everywhere else.
    """
    # `_render_keys` takes `(subject, member)` pairs, so the pair is passed through rather than the
    # whole `(key, matched)` tuple — which rendered as a Python repr with the member appended twice.
    resolved = [key for key, matched in targets if not matched]
    if table not in VINDICATING_OVERLAY_TABLES or not resolved:
        return []
    return [
        CodedWarning(
            "overlay_answer_vindicated",
            f"overrides.csv: {len(resolved)} answered subject(s) are no longer contested — the "
            f"authorities now agree where they disagreed when the correction was written: "
            f"{_render_keys(resolved)}. The record holds contested subjects only and is rewritten whole, "
            f"so a subject leaving it means the disagreement ended. The overlay row can be retired; "
            f"nothing forces it, and keeping it costs only this line.",
        )
    ]


def classify_update_targets(
    table: str,
    targets: Sequence[tuple[tuple[str, str], bool]],
    target_survives: Callable[[str], bool] | None = None,
) -> list[str]:
    """Split "this correction reached no row" into its two answerable readings (RM137).

    **The problem this solves is that the old single warning was not stable across a round trip.** An
    `update` naming a row the compiler drops matched on lap 1 and reported on lap 2, so a module and
    its own `compile → reverse → compile` disagreed on `manifest.compilation.warnings` — a published
    field, and one RM126 has since made load-bearing.

    **"Count it over the overlay's own rows" is the decision, and this is what that means in code.**
    Counting the overlay's `update` rows outright is a tautology that fires on every healthy module
    (`@tautology-zero`); counting the ones that *reached nothing* is the lap-dependent original. The
    stable quantity is a property of the **target**: can an artifact of this module carry that row at
    all? That is computable from data which survives the round trip — `studies.csv` for a citation,
    the positioned rows for a locus — so it answers the same on both laps whether or not the row is
    there to be matched.

    `target_survives` is the caller's predicate over the subject, and it is **three-valued by absence**:
    `None` means the caller could not ask, and then this behaves exactly as before — one warning naming
    every reading, withholding rather than accusing. That is the path the six non-lossy tables take.

    **Neither reading is "a typo", and that is the correction this makes to the entry's own framing.**
    A mistyped pmid is also an uncited one and a mistyped `variant_key` is also an unpositioned one, so
    a mistake lands in the *unreachable* bucket rather than the reachable one. What the reachable
    bucket really means is narrower and more useful: the subject **is** cited or positioned, so the
    artifact could carry the row, and the sidecar simply does not have it — re-run the enricher.
    """
    if not targets:
        return []
    if target_survives is None:
        return _unmatched_warnings(table, [key for key, matched in targets if not matched])
    # **Unreachable fires matched-or-not; short-table fires only when it also missed.** That
    # asymmetry is the stability: reachability is a property of the module, so it answers the same on
    # both laps, while "did it match" is exactly the quantity a reverse moves.
    unreachable = [key for key, _matched in targets if not target_survives(key[0])]
    reachable = [key for key, matched in targets if target_survives(key[0]) and not matched]
    findings: list[str] = []
    if reachable:
        findings.append(
            CodedWarning(
                "overlay_update_unmatched",
                f"overrides.csv: {len(reachable)} update override(s) name a row {table} does not carry, "
                f"though this module could carry it: {_render_keys(reachable)}. The subject is cited or "
                f"positioned, so the table is short rather than the correction wrong — re-run the "
                f"enrichment pass that writes {table}. Neither an insert nor a suppress reports this: an "
                f"insert creates the row and a suppress is satisfied by its absence.",
            )
        )
    if unreachable:
        findings.append(
            CodedWarning(
                "overlay_update_target_unreachable",
                f"overrides.csv: {len(unreachable)} update override(s) name a {table} row no artifact of "
                f"this module can carry: {_render_keys(unreachable)}. Two readings and nothing here "
                f"separates them — the subject may be mistyped, or the correction may be aimed at a row "
                f"the compiler drops before the parquet (an uncited citation, an unresolved locus), in "
                f"which case the correction is fine and simply has nothing to reach. Reported the same "
                f"way whether or not the row is present today, so a module and its own round trip agree.",
            )
        )
    return findings


def _render_keys(keys: Sequence[tuple[str, str]]) -> str:
    """A bounded, ordered rendering — the message is a published field, so it must not grow."""
    shown = ", ".join(f"{subject}" + (f"[{member}]" if member else "") for subject, member in keys[:5])
    return shown + ("" if len(keys) <= 5 else f" (+{len(keys) - 5} more)")


def _unmatched_warnings(table: str, unmatched: Sequence[tuple[str, str]]) -> list[str]:
    """One aggregated line for the updates that reached no row, naming all three readings of it.

    Aggregated by **reason** rather than per row, the way every repeated finding in this workspace
    is, and it names every reading because nothing here can separate them: the subject may be
    mistyped, the source may have stopped publishing the row the correction was about, or — on a
    recompile of a reversed module — the compiler may have dropped the row before the parquet, so
    reverse could not rebuild it and the correction had no target to reach. Withholding the verdict
    is the house algebra: an unknown answer is neither reported as a fault nor negated.

    The third reading was missing while only two were named, which made the message assert that a
    correction was wrong in the one case where the correction is fine and the *table* is short.
    """
    if not unmatched:
        return []
    shown = ", ".join(f"{subject}" + (f"[{member}]" if member else "") for subject, member in unmatched[:5])
    more = "" if len(unmatched) <= 5 else f" (+{len(unmatched) - 5} more)"
    return [
        CodedWarning(
            "overlay_update_unmatched",
            f"overrides.csv: {len(unmatched)} update override(s) name a row {table} does not carry: "
            f"{shown}{more}. Three readings and nothing here separates them — the subject/member may be "
            f"mistyped, the source may have stopped publishing the row the correction was about, or the "
            f"compiler dropped the row before the parquet so a reversed module cannot carry it. "
            f"Neither an insert nor a suppress reports this: an insert creates the row and a suppress "
            f"is satisfied by its absence.",
        )
    ]


#: The fragment a consumer keys on to find the suppression record, for the reason every named phrase
#: in this workspace exists: a published `manifest.json` carries the prose, and matching a substring
#: is what a reader without the compiler installed can do.
SUPPRESSED_PHRASE: str = "suppress override(s) remove"


def _suppression_warnings(table: str, overrides: Sequence[OverrideRow]) -> list[str]:
    """One line per suppression REASON, with a count — the trace a suppressed row otherwise leaves.

    A `suppress` is the one overlay operation whose effect is invisible in the build product: the row
    is simply absent, with nothing anywhere saying it was removed or why. `update` leaves the changed
    cell, `insert` leaves the new row, and both are readable from the artifact alone; a suppression is
    readable only from `overrides.csv`, which a consumer holding the compiled bytes does not have.

    **Counted over the overlay's own rows, never over the rows removed**, and that is the difference
    between a stable published field and one a module disagrees with its own round trip about. After
    `reverse_module` the derived table is already post-overlay, so on the second lap the same suppress
    matches nothing and removes nothing — an effect-based count would say `12` on lap 1 and vanish on
    lap 2, moving `manifest.compilation.warnings`. The overlay file round-trips unchanged, so a count
    over it says the same number both times. A `suppress` names exactly one row, so on the first lap
    the two counts agree anyway.

    Aggregated by **reason** rather than one line per row, which is why `reason` is a required column:
    a module suppressing forty rows for one cause produces one line saying forty. Insertion order is
    the order the reasons were first met, so the report is deterministic; the count and every reason
    survive, so this is an aggregation and not a cap.

    **Actionable rather than carried**, deliberately: the author owns the overlay and deleting the row
    clears the finding. It is a record of a decision, not a defect, and it stays in the actionable set
    because it is the author's to revisit — nobody else can.
    """
    reasons: dict[str, int] = {}
    for row in overrides:
        if row.table == table and row.operation == "suppress":
            reasons[row.reason] = reasons.get(row.reason, 0) + 1
    return [
        CodedWarning(
            "overlay_rows_suppressed",
            f"overrides.csv: {count} {SUPPRESSED_PHRASE} {table} row(s) from the compiled artifact, "
            f"where nothing else records the removal: {reason}",
        )
        for reason, count in reasons.items()
    ]
