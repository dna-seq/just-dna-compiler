"""`overrides.csv` — the overlay's own rules, decision by decision (RM124).

Every derived sidecar was merge-not-clobber because a curator's edits lived inside it, and the price
was that re-deriving one meant deleting it and losing them. The overlay moves the edits beside the
table so the table becomes a pure build product. What that costs is a set of rules a single row has
to obey before anything is applied, and the rules are the interesting part rather than the mechanism:
which operations may go group-scoped, which column an override may not name, and what a no-op is.

**A test per decision, not per rule-line.** The two that carry the most weight are the refusals — an
empty `member` on a destructive operation, and a `field` naming the table's own key — because each of
them exists to stop a silent wrong answer rather than a crash.
"""

from __future__ import annotations

import pytest
from just_dna_format.base import authored_field_names, content_identity_exclusions, field_category
from just_dna_format.frequency import FrequencyRow
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.integrity import content_signature
from just_dna_format.overrides import (
    OVERRIDABLE_TABLES,
    SUPPRESSED_PHRASE,
    VALID_OVERRIDE_OPERATIONS,
    OverrideRow,
    apply_overrides,
    overlay_coherence_errors,
    overlay_key,
    update_targets,
)
from just_dna_format.reference import _ALL_MODELS
from just_dna_format.resolution import ResolutionRow
from pydantic import ValidationError


def _row(**kwargs: object) -> OverrideRow:
    """An overlay row with the boilerplate filled, so a test names only what it is about."""
    data = {"reason": "checked against the source by hand"}
    data.update(kwargs)
    return OverrideRow.model_validate(data)


# ── the registry itself ─────────────────────────────────────────────────────────────────────────


def test_every_covered_table_names_columns_its_own_model_actually_has() -> None:
    """The registry is walked, never trusted (`@registry-completeness`).

    `subject_field` and `member_field` are column names on another model, so a rename one file over
    turns them into a lookup that silently matches nothing — an overlay that applies to no row and
    warns about it, which reads as an author's typo rather than as our bug.
    """
    for table, target in OVERRIDABLE_TABLES.items():
        assert target.subject_field in target.model.model_fields, (
            f"{table}: subject column {target.subject_field!r} is not on {target.model.__name__}"
        )
        if target.member_field is not None:
            assert target.member_field in target.model.model_fields, (
                f"{table}: member column {target.member_field!r} is not on {target.model.__name__}"
            )


def test_the_reason_column_is_required_and_the_rest_of_the_record_is_not() -> None:
    """`reason` is what makes the overlay a record rather than a knob, so its requiredness is the
    schema's claim and not a convention. `decided_by`/`decided_at` are deliberately optional — a
    correction with no attributable person is still a correction with a reason."""
    categories = {name: field_category(OverrideRow, name) for name in OverrideRow.model_fields}
    assert categories["reason"] == "required"
    assert categories["table"] == "required"
    assert categories["subject"] == "required"
    assert categories["operation"] == "required"
    assert {categories["decided_by"], categories["decided_at"]} == {"optional"}


def test_a_blank_reason_is_refused_by_name_rather_than_generically() -> None:
    """A present-but-empty `reason` is the authoring case: `load_csv_rows` keeps the key and maps the
    cell to `None`, so the row arrives carrying the column and nothing in it."""
    with pytest.raises(ValidationError) as exc:
        OverrideRow.model_validate(
            {
                "table": "literature.csv",
                "subject": "8696333",
                "field": "doi",
                "operation": "update",
                "value": "10.1/a",
                "reason": None,
            }
        )
    assert "needs a `reason`" in str(exc.value)


# ── the key, and the asymmetry between the operations ───────────────────────────────────────────


@pytest.mark.parametrize("operation", sorted(VALID_OVERRIDE_OPERATIONS - {"update"}))
def test_a_grouped_table_refuses_a_wildcard_member_for_everything_but_update(
    operation: str,
) -> None:
    """The decision the operations made sharp: `resolution.csv` keys a `variant_key` onto a *group*
    of loci ordered by `locus_index`, so an empty member means "all of them".

    A group-scoped *correction* is coherent and recoverable. A group-scoped *suppression* silently
    drops every locus for one key when the author almost certainly meant one, and is not recoverable
    by reading the result — the rows are simply absent. A group-scoped *insert* is worse than
    destructive, it is incoherent: the row it would create carries no member value, so nothing could
    ever match it again.
    """
    with pytest.raises(ValidationError) as exc:
        _row(
            table="resolution.csv",
            subject="rs1800562",
            operation=operation,
            **({"field": "chrom", "value": "6"} if operation == "insert" else {}),
        )
    assert "needs a member" in str(exc.value)


def test_a_wildcard_member_is_accepted_for_update_and_corrects_the_whole_group() -> None:
    """The other half of the asymmetry, and it has to be shown working rather than merely allowed."""
    override = _row(
        table="resolution.csv",
        subject="rs1800562",
        field="source",
        operation="update",
        value="manual",
    )
    rows = [
        ResolutionRow(variant_key="rs1800562", locus_index=0, chrom="6", start=1, source="cache"),
        ResolutionRow(variant_key="rs1800562", locus_index=1, chrom="6", start=2, source="cache"),
        ResolutionRow(variant_key="rs1799945", locus_index=0, chrom="6", start=3, source="cache"),
    ]
    after, errors, warnings = apply_overrides("resolution.csv", rows, [override])
    assert errors == [] and warnings == []
    assert [r.source for r in after] == ["manual", "manual", "cache"]


def test_a_table_whose_subject_identifies_one_row_refuses_a_member_at_all() -> None:
    """`literature.csv` keys on `pmid`, so there is no group to discriminate within and a member
    would be a value nothing could ever be compared against."""
    with pytest.raises(ValidationError) as exc:
        _row(
            table="literature.csv",
            subject="8696333",
            member="2",
            field="doi",
            operation="update",
            value="10.1/a",
        )
    assert "member is not used by literature.csv" in str(exc.value)


def test_an_override_may_not_write_the_column_it_keys_on() -> None:
    """Re-keying a derived row is a suppress plus an insert, not a correction.

    The failure this prevents is invisible on the first lap and appears only after a round trip: an
    update that moved `variant_key` would apply once, and then its own overlay row would match
    nothing on the recompile — a warning that shows up on a module's round trip and not on the
    module, which is precisely the disagreement `manifest.compilation.warnings` must never carry.
    """
    for field in ("variant_key", "locus_index"):
        with pytest.raises(ValidationError) as exc:
            _row(
                table="resolution.csv",
                subject="rs1800562",
                member="0",
                field=field,
                operation="update",
                value="whatever",
            )
        assert "keys ON" in str(exc.value)


def test_a_field_that_is_not_a_column_of_the_named_table_is_refused_with_the_column_list() -> None:
    """`@specific-rejection`: a typo'd column would otherwise apply to nothing, forever, silently."""
    with pytest.raises(ValidationError) as exc:
        _row(
            table="resolution.csv",
            subject="rs1800562",
            member="0",
            field="chromosome",
            operation="update",
            value="6",
        )
    message = str(exc.value)
    assert "'chromosome' is not a column of resolution.csv" in message
    assert "'chrom'" in message


def test_suppress_names_a_row_so_it_carries_neither_field_nor_value() -> None:
    for extra in ({"field": "chrom"}, {"value": "6"}):
        with pytest.raises(ValidationError):
            _row(
                table="resolution.csv",
                subject="rs1800562",
                member="0",
                operation="suppress",
                **extra,
            )


def test_one_key_group_carries_one_operation() -> None:
    """An insert is written as several rows sharing `(table, subject, member)`, one per field, so the
    key names one decision. Mixing operations under it has no defined order."""
    rows = [
        _row(table="literature.csv", subject="8696333", field="doi", operation="update", value="10.1/a"),
        _row(table="literature.csv", subject="8696333", operation="suppress"),
    ]
    errors = overlay_coherence_errors(rows)
    assert len(errors) == 1
    assert "more than one operation" in errors[0]


# ── applying it ─────────────────────────────────────────────────────────────────────────────────


def test_an_inserted_row_lands_at_the_end_of_its_subjects_group_in_overlay_order() -> None:
    """Row order is load-bearing — parquet bytes depend on it — so `insert` owes a placement rule,
    and the rule is a function of the overlay's own authored order rather than of a sort over values
    a later correction could move.

    Two inserts under one subject, and a third subject already present after it, so the assertion can
    tell "end of the group" from "end of the table"."""
    rows = [
        ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1),
        ResolutionRow(variant_key="rs2", locus_index=0, chrom="6", start=2),
    ]
    overlay = [
        _row(table="resolution.csv", subject="rs1", member="1", field="chrom", operation="insert", value="6"),
        _row(
            table="resolution.csv", subject="rs1", member="1", field="start", operation="insert", value="11"
        ),
        _row(table="resolution.csv", subject="rs1", member="2", field="chrom", operation="insert", value="6"),
        _row(
            table="resolution.csv", subject="rs1", member="2", field="start", operation="insert", value="12"
        ),
    ]
    after, errors, warnings = apply_overrides("resolution.csv", rows, overlay)
    assert errors == [] and warnings == []
    assert [(r.variant_key, r.locus_index, r.start) for r in after] == [
        ("rs1", 0, 1),
        ("rs1", 1, 11),
        ("rs1", 2, 12),
        ("rs2", 0, 2),
    ]


def test_a_subject_with_no_group_yet_is_appended_at_the_end_of_the_table() -> None:
    """The other half of the placement rule, which the group case cannot show."""
    rows = [ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1)]
    overlay = [
        _row(table="resolution.csv", subject="rs9", member="0", field="chrom", operation="insert", value="6"),
    ]
    after, errors, _ = apply_overrides("resolution.csv", rows, overlay)
    assert errors == []
    assert [r.variant_key for r in after] == ["rs1", "rs9"]


def test_all_three_operations_are_fixed_points_when_applied_to_their_own_result() -> None:
    """The property the round trip is bought with, asserted directly rather than only through a
    compile: `reverse_module` emits the post-overlay table plus the overlay, so the overlay applies
    twice and the second application must change nothing."""
    rows = [
        ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1, source="cache"),
        ResolutionRow(variant_key="rs2", locus_index=0, chrom="6", start=2, source="cache"),
    ]
    overlay = [
        _row(
            table="resolution.csv",
            subject="rs1",
            member="0",
            field="source",
            operation="update",
            value="manual",
        ),
        _row(table="resolution.csv", subject="rs3", member="0", field="chrom", operation="insert", value="6"),
        _row(table="resolution.csv", subject="rs2", member="0", operation="suppress"),
    ]
    once, errors, warnings_once = apply_overrides("resolution.csv", rows, overlay)
    assert errors == []
    twice, errors_again, warnings_again = apply_overrides("resolution.csv", once, overlay)
    assert errors_again == []
    assert [r.model_dump() for r in once] == [r.model_dump() for r in twice]
    # **Equality, not emptiness**, since RM131 gave the suppression its record: the second lap must
    # report exactly what the first did, which is the property `manifest.compilation.warnings` needs
    # and the one emptiness was standing in for. A finding counted off the *overlay* satisfies it; one
    # counted off the rows removed would not, because by the second lap there are none.
    assert list(warnings_again) == list(warnings_once), "a lap must report what the previous lap did"


def test_no_operation_reports_its_own_no_op() -> None:
    """The finding that must not exist, and the reason is structural rather than a matter of taste.

    After `reverse_module` the derived table is post-overlay, so update-already-equal,
    insert-already-present and suppress-already-absent are all three true of a perfectly healthy
    module. Any of them reported would make a module and its own round trip disagree on
    `manifest.compilation.warnings`, which is a published field.

    **The `suppress` case is where the rule is easiest to break and is checked one step further.**
    RM131 gave a suppression a record — a row removed from the build product leaves no other trace of
    why — and that record is deliberately counted over the *overlay's* rows rather than over the rows
    it removed. So it says the same thing whether or not the target is still there, which is what the
    paragraph above demands; the sentence names no row and no count of rows.
    """
    rows = [ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1, source="manual")]
    overlay = [
        _row(
            table="resolution.csv",
            subject="rs1",
            member="0",
            field="source",
            operation="update",
            value="manual",
        ),
        _row(table="resolution.csv", subject="rs1", member="0", field="chrom", operation="insert", value="6"),
        _row(table="resolution.csv", subject="rs4", member="0", operation="suppress"),
    ]
    # Split, because one key group carries one operation: the update and the insert share a key.
    for single in ([overlay[0]], [overlay[1]]):
        after, errors, warnings = apply_overrides("resolution.csv", rows, single)
        assert errors == [], single[0].operation
        assert warnings == [], f"{single[0].operation} reported its own no-op"

    # The suppress names a row this table does not carry, so it removes nothing — and still reports
    # exactly what it reports when it does remove something, because the record is about the
    # correction rather than about its effect.
    reaching_nothing, errors, absent = apply_overrides("resolution.csv", rows, [overlay[2]])
    assert (errors, [r.variant_key for r in reaching_nothing]) == ([], ["rs1"])
    hit = [_row(table="resolution.csv", subject="rs1", member="0", operation="suppress")]
    emptied, errors, removing = apply_overrides("resolution.csv", rows, hit)
    assert (errors, emptied) == ([], [])
    assert list(absent) == list(removing)
    assert len(removing) == 1 and SUPPRESSED_PHRASE in removing[0]


def test_a_key_cell_is_matched_as_the_model_stores_it_not_as_the_author_spelled_it() -> None:
    """The overlay's key cells are raw author text; the derived rows are canonical. Comparing the two
    directly compares a spelling against a value, and `FrequencyRow.population` is where that shows:
    `normalize_population` lowercases, so an overlay `member=AFR` matched nothing in a table of `afr`.

    All three operations went wrong, differently, and the **insert** went wrong silently: it believed
    the row was absent and appended a duplicate, so each `compile → reverse → compile` lap appended
    another copy. `FrequencyRow` is in neither `_TABLE_DUPE_KEYS` nor the frequency checks, so the
    duplicate reached the parquet and `frequency_signature` with no error and no warning — the
    Principle 7 fixed point the whole design rests on, broken by a capital letter.
    """
    rows = [FrequencyRow(variant_key="rs1", population="afr", dataset="gnomad_v4.1")]

    inserted, errors, warnings = apply_overrides(
        "frequencies.csv",
        rows,
        [
            _row(
                table="frequencies.csv",
                subject="rs1",
                member="AFR",
                field="dataset",
                operation="insert",
                value="gnomad_v4.1",
            )
        ],
    )
    assert (errors, warnings) == ([], [])
    assert len(inserted) == 1, "an insert of a row already present is a no-op whatever its spelling"

    updated, errors, warnings = apply_overrides(
        "frequencies.csv",
        rows,
        [
            _row(
                table="frequencies.csv",
                subject="rs1",
                member="AFR",
                field="dataset",
                operation="update",
                value="gnomad_v4.2",
            )
        ],
    )
    assert (errors, warnings) == ([], []), "the row is plainly there; nothing should warn"
    assert [r.dataset for r in updated] == ["gnomad_v4.2"]

    suppressed, errors, _ = apply_overrides(
        "frequencies.csv",
        rows,
        [_row(table="frequencies.csv", subject="rs1", member="AFR", operation="suppress")],
    )
    assert errors == []
    assert suppressed == [], "a suppress that silently removes nothing is the worst of the three"


def test_the_insert_no_op_holds_across_laps_for_a_normalized_member() -> None:
    """The lap-over-lap form of the bug above, which is how a reader would meet it: `reverse_module`
    emits the post-overlay table, so the overlay is re-applied to its own output every recompile. A
    match that fails on a canonical value grows the table by one row per lap, forever."""
    rows = [FrequencyRow(variant_key="rs1", population="afr", dataset="gnomad_v4.1")]
    overlay = [
        _row(
            table="frequencies.csv",
            subject="rs1",
            member="AFR",
            field="dataset",
            operation="insert",
            value="gnomad_v4.1",
        )
    ]
    lap = rows
    for _ in range(3):
        lap, errors, _ = apply_overrides("frequencies.csv", lap, overlay)
        assert errors == []
        assert [r.model_dump() for r in lap] == [r.model_dump() for r in rows]


def test_an_int_member_matches_whatever_way_the_author_spelled_the_number() -> None:
    """`locus_index` is the one integer a `member` carries, so the same canonicalization covers a
    leading zero — narrower than the `population` case in practice, identical in shape."""
    rows = [ResolutionRow(variant_key="rs1", locus_index=1, chrom="6", start=1, source="cache")]
    after, errors, warnings = apply_overrides(
        "resolution.csv",
        rows,
        [
            _row(
                table="resolution.csv",
                subject="rs1",
                member="01",
                field="source",
                operation="update",
                value="manual",
            )
        ],
    )
    assert (errors, warnings) == ([], [])
    assert [r.source for r in after] == ["manual"]


def test_an_insert_under_a_normalized_subject_lands_in_its_own_group() -> None:
    """Placement reads the BUILT row's subject, not the overlay's spelling. Reading the raw one would
    put the row at the end of the table rather than at the end of its group — a row-order difference,
    and parquet bytes follow row order."""
    rows = [
        FrequencyRow(variant_key="rs1", population="afr", dataset="d"),
        FrequencyRow(variant_key="rs2", population="afr", dataset="d"),
    ]
    after, errors, _ = apply_overrides(
        "frequencies.csv",
        rows,
        [
            _row(
                table="frequencies.csv",
                subject="rs1",
                member="NFE",
                field="dataset",
                operation="insert",
                value="d",
            )
        ],
    )
    assert errors == []
    assert [(r.variant_key, r.population) for r in after] == [
        ("rs1", "afr"),
        ("rs1", "nfe"),
        ("rs2", "afr"),
    ]


def test_an_update_that_reaches_no_row_warns_and_names_every_reading() -> None:
    """The one mismatch that is stable across both laps, because an update never creates a row.

    Every reading, because nothing here can separate them — a mistyped subject, a source that stopped
    publishing the row, and a row the compiler dropped before the parquet all look identical from
    inside the compiler, and the house algebra withholds a verdict it cannot reach.

    It named two until the 0.7 audit. The third was found by running the round trip on a module with
    an uncited `literature.csv` row under an overlay: the correction matched on lap 1 and warned on
    lap 2, and the message told the author their subject was mistyped when it was not.
    """
    rows = [ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1)]
    overlay = [
        _row(
            table="resolution.csv",
            subject="rs_typo",
            member="0",
            field="chrom",
            operation="update",
            value="6",
        ),
    ]
    after, errors, warnings = apply_overrides("resolution.csv", rows, overlay)
    assert errors == []
    assert [r.variant_key for r in after] == ["rs1"]
    assert len(warnings) == 1
    assert "Three readings and nothing here separates them" in warnings[0]
    assert "dropped the row before the parquet" in warnings[0]


def test_an_update_producing_a_row_the_target_model_refuses_is_an_error() -> None:
    """The correction goes through the target model's own validators, which is the same net a hand
    edit went through — including the cross-field ones. `ResolutionRow` keeps `vrs_id` positionally
    aligned with `alts`, so correcting one without the other is refused here rather than reaching a
    parquet."""
    rows = [
        ResolutionRow(
            variant_key="rs1",
            locus_index=0,
            chrom="6",
            start=1,
            ref="G",
            alts="A",
            vrs_id="ga4gh:VA.__fXj0w0NCSkOLYF79GvSLtpDji99L42",
        )
    ]
    overlay = [
        _row(
            table="resolution.csv", subject="rs1", member="0", field="alts", operation="update", value="A,T"
        ),
    ]
    after, errors, _ = apply_overrides("resolution.csv", rows, overlay)
    assert len(errors) == 1
    assert "produces a row the table refuses" in errors[0]
    assert after[0].alts == "A", "a refused correction leaves the derived row alone"


def test_a_group_scoped_update_that_refuses_reports_once_per_reason_not_once_per_row() -> None:
    """A `variant_key` can resolve to many loci, so a group-scoped update reaches many rows — and a
    refusal that is the same refusal on every one of them is one finding, not N.

    Deliberately built with **two** rows that refuse for the same reason and one that cannot, so the
    assertion distinguishes "aggregated" from "only the first row was tried".
    """
    vrs = "ga4gh:VA.__fXj0w0NCSkOLYF79GvSLtpDji99L42"
    rows = [
        ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1, ref="G", alts="A", vrs_id=vrs),
        ResolutionRow(variant_key="rs1", locus_index=1, chrom="6", start=2, ref="G", alts="A", vrs_id=vrs),
        ResolutionRow(variant_key="rs2", locus_index=0, chrom="6", start=3, ref="G", alts="A", vrs_id=vrs),
    ]
    overlay = [
        _row(table="resolution.csv", subject="rs1", field="alts", operation="update", value="A,T"),
    ]
    after, errors, _ = apply_overrides("resolution.csv", rows, overlay)
    assert len(errors) == 1, errors
    assert "on 2 of 2 row(s) it reaches" in errors[0]
    assert [r.alts for r in after] == ["A", "A", "A"]


def test_an_insert_missing_a_required_column_is_an_error_rather_than_a_dropped_row() -> None:
    overlay = [
        _row(
            table="frequencies.csv",
            subject="rs1",
            member="global",
            field="allele_count",
            operation="insert",
            value="7",
        ),
    ]
    after, errors, _ = apply_overrides("frequencies.csv", [], overlay)
    assert after == []
    assert len(errors) == 1 and "does not make a valid row" in errors[0]


def test_overrides_for_another_table_are_left_alone() -> None:
    """A caller hands the whole file to each table; each picks its own rows out."""
    overlay = [
        _row(table="literature.csv", subject="8696333", field="doi", operation="update", value="10.1/a"),
    ]
    rows = [ResolutionRow(variant_key="rs1", locus_index=0, chrom="6", start=1)]
    after, errors, warnings = apply_overrides("resolution.csv", rows, overlay)
    assert (after, errors, warnings) == (rows, [], [])


def test_a_decision_date_is_canonicalized_on_load() -> None:
    """It reaches `overrides.parquet` and so `artifact.digest`, where two spellings of one instant
    would be two identities for one overlay. A bare date is accepted and reads as midnight UTC."""
    assert (
        _row(
            table="literature.csv",
            subject="8696333",
            field="doi",
            operation="update",
            value="10.1/a",
            decided_at="2026-08-28",
        ).decided_at
        == "2026-08-28T00:00:00Z"
    )


# ── the refusal texts, pinned ───────────────────────────────────────────────────────────────────
#
# Audit finding F8 on the 0.7 build: five refusals shipped with no test holding their wording, in a
# module whose whole job is to refuse a wrong correction clearly. A refusal a caller greps is an API
# the same way a warning is (`@warning-text-is-api`), and one of these — `needs a field naming the
# column it writes` — was not exercised at all, so nothing proved the branch was reachable.


@pytest.mark.parametrize(
    ("kwargs", "phrase"),
    [
        pytest.param(
            {
                "table": "frequencies.csv",
                "subject": "rs1801133",
                "operation": "suppress",
                "member": "afr",
                "field": "dataset",
            },
            "suppress names a ROW, not a cell, so field must be empty",
            id="suppress-may-not-name-a-cell",
        ),
        pytest.param(
            {
                "table": "frequencies.csv",
                "subject": "rs1801133",
                "operation": "suppress",
                "member": "afr",
                "value": "gnomad_v4.1",
            },
            "suppress writes nothing, so value must be empty",
            id="suppress-may-not-carry-a-value",
        ),
        pytest.param(
            {
                "table": "frequencies.csv",
                "subject": "rs1801133",
                "operation": "update",
                "value": "gnomad_v4.1",
            },
            "needs a field naming the column it writes",
            id="update-must-name-its-column",
        ),
        pytest.param(
            {
                "table": "frequencies.csv",
                "subject": "   ",
                "operation": "update",
                "field": "dataset",
                "value": "gnomad_v4.1",
            },
            "may not be blank",
            id="a-whitespace-only-subject-is-blank",
        ),
    ],
)
def test_each_refusal_states_why_rather_than_only_that(kwargs: dict[str, object], phrase: str) -> None:
    """Each refusal fires, and says the thing a caller greps for.

    A generic rejection is a dead end where a specific one is a fix (`@specific-rejection`), so the
    assertion is on the sentence and not merely on `ValidationError` — which pydantic would raise for
    a dozen unrelated reasons and which therefore proves nothing about this branch.
    """
    with pytest.raises(ValidationError) as caught:
        _row(**kwargs)
    assert phrase in str(caught.value), f"expected {phrase!r} in: {caught.value}"


def test_the_three_readings_of_an_unmatched_update_are_all_named() -> None:
    """The warning names every reading, because nothing in the compiler separates them.

    It named two until the 0.7 audit: a mistyped subject, and a source that stopped publishing the
    row. The third is that the compiler dropped the row before the parquet — `literature.csv` loses
    its uncited rows and `resolution.csv` has no parquet at all — so on a recompile of a reversed
    module the correction is fine and the *table* is short. Naming two made the message assert the
    author was wrong in the one case where they are not.
    """
    rows = [FrequencyRow(variant_key="rs1801133", population="afr", dataset="gnomad_v4.1")]
    override = _row(
        table="frequencies.csv",
        subject="rs9999999",
        operation="update",
        field="dataset",
        value="gnomad_v4.2",
    )
    _, _, warnings = apply_overrides("frequencies.csv", rows, [override])

    assert len(warnings) == 1, warnings
    assert "Three readings and nothing here separates them" in warnings[0]
    for reading in ("may be mistyped", "stopped publishing", "dropped the row before the parquet"):
        assert reading in warnings[0], f"{reading!r} missing from: {warnings[0]}"


def test_a_key_column_is_stored_the_way_it_is_compared() -> None:
    """`member` and `field` are stripped on the model, because that is where they are keyed.

    `subject` and `reason` were stripped and these two were not, while `apply_overrides` groups on
    `(row.member or "").strip()` and the duplicate check keys on the raw value. Two rows differing
    only by a trailing space were therefore two keys to the duplicate check and one group to the
    apply, where the second silently won: no error, no warning, and the losing correction simply
    absent from the build product.

    `load_csv_rows` strips every cell, so an authored file never reached it — but that is a property
    of one caller, and `OverrideRow` is public. Wave-1 audit F9.
    """
    padded = _row(
        table="frequencies.csv",
        subject="rs1801133",
        member=" afr ",
        field=" dataset ",
        operation="update",
        value="gnomad_v4.1",
    )
    assert padded.member == "afr"
    assert padded.field == "dataset"

    # And a member that is only whitespace is the empty member, not a distinct one — otherwise it
    # would read as naming a group member spelled "   ".
    blank = _row(
        table="literature.csv",
        subject="12345678",
        member="   ",
        field="doi",
        operation="update",
        value="10.1000/x",
    )
    assert blank.member is None


# ── the identity line (S87) ─────────────────────────────────────────────────────────────────────


_PROVENANCE = {"reason", "decided_by", "decided_at"}


def _signature(**kwargs: object) -> str:
    data: dict[str, object] = {
        "table": "frequencies.csv",
        "subject": "rs1",
        "member": "global",
        "field": "faf95",
        "operation": "update",
        "value": "0.0001",
    }
    data.update(kwargs)
    return content_signature({"overrides.csv": [_row(**data)]})


def test_the_provenance_cells_are_outside_content_signature_and_the_value_cells_inside() -> None:
    """Rewording a `reason`, correcting a `decided_by`, or two curators recording one correction
    on different days: one content identity. Changing what is written: another (S87).

    Both directions are asserted, because a signature that ignored the whole row would pass the
    first half on its own — the value edit is what proves the row is still hashed at all.
    """
    base = _signature(reason="probe", decided_by="x", decided_at="2026-09-03")
    assert _signature(reason="probe, reworded", decided_by="x", decided_at="2026-09-03") == base
    assert _signature(reason="probe", decided_by="y", decided_at="2026-09-02") == base
    assert _signature(reason="probe", decided_by="x", decided_at="2026-09-03", value="0.0002") != base


def test_the_excluded_set_is_exactly_the_provenance_columns_and_they_stay_authored() -> None:
    """Equality over the walked registry, never a floor (`@registry-completeness`).

    Three properties. The marked columns across **every** model are exactly the overlay's three
    provenance cells — a fourth would silently leave the signature, a missing one would silently
    re-enter it, and a marker on any other model is a decision this test makes visible. They stay
    authored: offered in every template and re-emitted by `reverse`. And `model_dump()` still
    carries them, which is the property the `exclude=True` candidate lacked — `draft._authored_dump`
    and every writer serialize a row through it, and an emptied `reason` is a row the model refuses.
    """
    marked = {
        (name, column) for name, model in _ALL_MODELS.items() for column in content_identity_exclusions(model)
    }
    assert marked == {("OverrideRow", column) for column in _PROVENANCE}
    assert _PROVENANCE <= set(authored_field_names(OverrideRow))
    row = _row(
        table="frequencies.csv",
        subject="rs1",
        member="global",
        field="faf95",
        operation="update",
        value="0.0001",
        decided_by="x",
    )
    dumped = row.model_dump(mode="json", exclude_none=True)
    assert {k: dumped[k] for k in ("reason", "decided_by")} == {
        "reason": "checked against the source by hand",
        "decided_by": "x",
    }


def test_two_spellings_of_one_key_are_one_key_group() -> None:
    """The other half of the spelling defect above. Matching went through the model, so `AFR` and
    `afr` each reached the same `afr` row — but *grouping* did not, so they were two key groups with
    one operation each, and the file-level "one operation per key group" rule had nothing to refuse.
    Before the repair: an `update` under one spelling beside a `suppress` under the other applied
    both (row corrected, then deleted, zero rows left, no error), and two `update`s of one field
    under two spellings let the second silently win — `faf95=0.3` with the author's `0.2` absent
    from the build product and nothing said."""
    rows = [FrequencyRow(variant_key="rs1", population="afr", dataset="gnomad_v4.1", faf95=0.1)]

    def spelled(member: str, **kwargs: object) -> OverrideRow:
        return _row(table="frequencies.csv", subject="rs1", member=member, **kwargs)

    twice = [
        spelled("AFR", field="faf95", operation="update", value="0.2"),
        spelled("afr", field="faf95", operation="update", value="0.3"),
    ]
    # The model-free pre-flight cannot see it: it has no table to canonicalize against.
    assert overlay_coherence_errors(twice) == []
    kept, errors, warnings = apply_overrides("frequencies.csv", rows, twice)
    assert warnings == []
    assert len(errors) == 1 and "field='faf95' is stated by 2 rows" in errors[0]
    assert "member='AFR'" in errors[0] and "member='afr'" in errors[0]
    assert [r.faf95 for r in kept] == [0.1], "a refused overlay changes nothing"

    mixed = [
        spelled("AFR", field="faf95", operation="update", value="0.2"),
        spelled("afr", operation="suppress"),
    ]
    assert overlay_coherence_errors(mixed) == []
    kept, errors, _ = apply_overrides("frequencies.csv", rows, mixed)
    assert len(errors) == 1 and "more than one operation (suppress, update)" in errors[0]
    assert len(kept) == 1, "neither the update nor the suppress may apply"

    # Two spellings that carry ONE operation on DIFFERENT fields are one coherent group, not an
    # error: the rule is about contradiction, never about the author's capitalisation.
    complementary = [
        spelled("AFR", field="faf95", operation="update", value="0.2"),
        spelled("afr", field="dataset", operation="update", value="gnomad_v4.2"),
    ]
    updated, errors, warnings = apply_overrides("frequencies.csv", rows, complementary)
    assert (errors, warnings) == ([], [])
    assert [(r.faf95, r.dataset) for r in updated] == [(0.2, "gnomad_v4.2")]
    # And `update_targets` sees one target for the group, not one per spelling.
    assert update_targets("frequencies.csv", rows, complementary) == [(("rs1", "AFR"), True)]


# RM543 (D5): the overlay matches a key cell through the keying layer, so a spelling the model would store
# as written (a gene's case on a sidecar that keeps the source's spelling) still meets the stored row.
@pytest.mark.parametrize(("stored", "authored"), [("APOE", "apoe"), ("apoe", "APOE"), ("APOE", " Apoe ")])
def test_a_gene_subject_matches_the_stored_gene_in_any_case(stored: str, authored: str) -> None:
    rows = [GeneMetricsRow(gene=stored, dataset="gnomad_v4.1")]
    suppressed, errors, warnings = apply_overrides(
        "gene_metrics.csv",
        rows,
        [_row(table="gene_metrics.csv", subject=authored, member="gnomad_v4.1", operation="suppress")],
    )
    assert errors == []
    assert suppressed == [], "a suppress that silently removes nothing is the worst of the three"
    assert not any("is not carried" in w for w in warnings)
    lap = rows
    insert = [
        _row(
            table="gene_metrics.csv",
            subject=authored,
            member="gnomad_v4.1",
            field="pli",
            operation="insert",
            value="0.5",
        )
    ]
    for _ in range(3):
        lap, errors, _ = apply_overrides("gene_metrics.csv", lap, insert)
        assert errors == []
        assert len(lap) == 1, "an insert of a row already present is a no-op whatever its spelling"


@pytest.mark.parametrize(
    ("table", "part", "spelling", "stored"),
    [
        ("resolution.csv", "subject", "RS7412", "rs7412"),
        ("resolution.csv", "subject", "chr19:44908822:C", "19:44908822:C"),
        ("clin_sig_concordance.csv", "member", "T/C", "C/T"),
        ("gene_metrics.csv", "subject", "apoe", "APOE"),
    ],
)
def test_an_overlay_key_meets_the_stored_cell_in_key_form(
    table: str, part: str, spelling: str, stored: str
) -> None:
    # RM543: the enricher's answered sets compare an overlay's raw subject or member against stored rows.
    assert overlay_key(table, part, spelling) == overlay_key(table, part, stored)
