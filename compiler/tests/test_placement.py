"""Delegated placement and partial rows (0.5.1).

Two mechanisms with one rule between them: the tool chooses **where** a row goes and **what cells it
can honestly state**, and never chooses what a human must decide. What is pinned here is that a
placed row moves only line numbers (never cells), that nothing is lost or duplicated, and that a
partial row stops being re-added the moment its stub is filled.
"""

import csv
import io
from pathlib import Path

import pytest
from just_dna_compiler.compiler import _load_csv_rows, validate_spec
from just_dna_compiler.draft import (
    DraftError,
    PartialRow,
    append_partial_rows,
    append_rows,
    group_of,
    place_rows,
)
from just_dna_format.pgx import AlleleFunctionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER


def _rows(path: Path) -> list[dict]:
    return list(csv.DictReader(io.StringIO(path.read_text())))


# ── placement ───────────────────────────────────────────────────────────────────────────────────


def test_place_rows_joins_the_matching_block() -> None:
    existing = [{"gene": "A", "n": "1"}, {"gene": "B", "n": "2"}, {"gene": "B", "n": "3"}]
    incoming = [{"gene": "A", "n": "4"}]
    merged, shifted = place_rows(existing, incoming, ("gene",))
    assert [r["n"] for r in merged] == ["1", "4", "2", "3"]
    assert shifted == [1, 2]  # the two B rows moved down; their cells are untouched


def test_no_group_by_is_a_plain_append_and_shifts_nothing() -> None:
    existing = [{"gene": "A", "n": "1"}, {"gene": "B", "n": "2"}]
    merged, shifted = place_rows(existing, [{"gene": "A", "n": "3"}], ())
    assert [r["n"] for r in merged] == ["1", "2", "3"]
    assert shifted == []


def test_a_row_with_no_group_goes_to_the_end() -> None:
    merged, shifted = place_rows([{"gene": "A"}], [{"gene": ""}], ("gene",))
    assert merged[-1]["gene"] == ""
    assert shifted == []
    assert group_of({"gene": ""}, ("gene",)) is None


def test_incoming_rows_keep_their_relative_order_within_a_group() -> None:
    merged, _ = place_rows(
        [{"gene": "A", "n": "1"}], [{"gene": "A", "n": "2"}, {"gene": "A", "n": "3"}], ("gene",)
    )
    assert [r["n"] for r in merged] == ["1", "2", "3"]


def test_a_grouped_append_moves_lines_but_never_cells(tmp_path: Path) -> None:
    """The promise that makes placement safe: an existing row's bytes are identical afterwards."""
    append_rows(
        tmp_path,
        "allele_function.csv",
        [
            AlleleFunctionRow(gene="CYP2C19", allele="*2", function_status="no_function"),
            AlleleFunctionRow(gene="CYP2D6", allele="*4", function_status="no_function"),
        ],
    )
    before = {tuple(r.items()) for r in _rows(tmp_path / "allele_function.csv")}

    report = append_rows(
        tmp_path,
        "allele_function.csv",
        [
            AlleleFunctionRow(gene="CYP2C19", allele="*17", function_status="increased_function"),
        ],
        group_by=("gene",),
    )

    after = _rows(tmp_path / "allele_function.csv")
    assert [r["gene"] for r in after] == ["CYP2C19", "CYP2C19", "CYP2D6"]  # joined its block
    assert report.shifted == [1]  # the CYP2D6 row moved
    assert before <= {tuple(r.items()) for r in after}  # cells untouched
    assert len(after) == 3  # nothing lost or doubled


def test_a_grouped_append_still_round_trips(tmp_path: Path) -> None:
    """Placement changes order, and order is digest-visible — but P7 is about reproducing the module
    you have, and a placed module still reproduces itself."""
    append_rows(
        tmp_path,
        "allele_function.csv",
        [
            AlleleFunctionRow(gene="A", allele="*1"),
            AlleleFunctionRow(gene="B", allele="*1"),
        ],
    )
    append_rows(
        tmp_path, "allele_function.csv", [AlleleFunctionRow(gene="A", allele="*2")], group_by=("gene",)
    )
    rows, errors, _ = _load_csv_rows(
        tmp_path / "allele_function.csv", AlleleFunctionRow, "allele_function.csv"
    )
    assert errors == []
    assert [(r.gene, r.allele) for r in rows] == [("A", "*1"), ("A", "*2"), ("B", "*1")]


# ── partial rows ────────────────────────────────────────────────────────────────────────────────


def _header(path: Path) -> list[str]:
    with open(path, encoding="utf-8", newline="") as handle:
        return next(csv.reader(handle), [])


def _partial(rsid: str, **extra) -> PartialRow:
    return PartialRow(
        model=VariantRow,
        cells={"rsid": rsid, "state": "risk", "conclusion": "c", **extra},
        stubbed=("genotype",),
        match_on=("rsid", "chrom", "start", "ref"),
    )


def test_a_partial_row_is_written_with_its_stub_and_cannot_load(tmp_path: Path) -> None:
    append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133")])
    cells = _rows(tmp_path / "variants.csv")[0]
    assert cells["genotype"] == TEMPLATE_PLACEHOLDER
    assert cells["rsid"] == "rs1801133"
    rows, errors, _ = _load_csv_rows(tmp_path / "variants.csv", VariantRow, "variants.csv")
    assert rows == [] and errors and TEMPLATE_PLACEHOLDER in errors[0]


def test_a_partial_append_into_a_header_that_predates_a_column(tmp_path: Path) -> None:
    """A shipped module's CSV is as old as the release that drafted it, and the model has moved since.

    The existing rows were re-rendered against the model's **full** field list and then written under
    the file's narrower header, so `csv.DictWriter` raised a bare
    `ValueError: dict contains fields not in fieldnames` — `draft-repeats` into any spec whose
    `repeat_alleles.csv` predates `pmid`/`measure_tiling` died on it. The batch fills none of the
    newer columns, so the header must stay exactly as the author wrote it.
    """
    narrow = ["rsid", "state", "conclusion", "genotype"]
    path = tmp_path / "variants.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=narrow)
        writer.writeheader()
        writer.writerow({"rsid": "rs1801131", "state": "risk", "conclusion": "c", "genotype": "AA"})

    report = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133")])

    assert report.written and report.header_extended == []
    assert _header(path) == narrow, "an untouched column may not be added to the author's header"
    rows = _rows(path)
    assert [row["rsid"] for row in rows] == ["rs1801131", "rs1801133"]
    assert rows[0]["genotype"] == "AA", "the existing row keeps its cells"


@pytest.mark.parametrize("dry_run", [False, True])
@pytest.mark.parametrize("extra", [{}, {"gene": "MTHFR"}], ids=["same header", "widened header"])
def test_a_partial_append_refuses_a_row_longer_than_the_header(
    tmp_path: Path, extra: dict[str, str], dry_run: bool
) -> None:
    """RM734: the rewrite keeps the header's columns alone, so the surplus cell vanished without a word.

    `append_rows` refuses the same file through the loader, and both name the line."""
    path = tmp_path / "variants.csv"
    path.write_text(
        "rsid,state,conclusion,genotype\nrs1801131,risk,c,A/A\nrs1801132,risk,c,A/A,surplus\n",
        encoding="utf-8",
    )
    before = path.read_bytes()
    with pytest.raises(DraftError, match=r"variants\.csv line 3: more values than header columns") as partial:
        append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133", **extra)], dry_run=dry_run)
    row = VariantRow(rsid="rs1801133", state="risk", conclusion="c", genotype="A/A")
    with pytest.raises(DraftError) as full:
        append_rows(tmp_path, "variants.csv", [row], dry_run=dry_run)
    assert str(partial.value) == str(full.value)
    assert path.read_bytes() == before


def test_a_partial_append_accepts_blank_cells_past_the_header(tmp_path: Path) -> None:
    """A trailing comma holds nothing to lose, and the loader accepts it too."""
    path = tmp_path / "variants.csv"
    path.write_text("rsid,state,conclusion,genotype\nrs1801131,risk,c,A/A,\n", encoding="utf-8")
    assert append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133")]).written
    assert [row["rsid"] for row in _rows(path)] == ["rs1801131", "rs1801133"]


def test_a_partial_append_grows_the_header_for_a_column_it_fills(tmp_path: Path) -> None:
    """The other half of the same rule: a column the batch *does* fill has to reach the file.

    Silently dropping it would be the quiet version of the crash above — the row would be written
    missing the one cell the provider had an answer for.
    """
    narrow = ["rsid", "state", "conclusion", "genotype"]
    path = tmp_path / "variants.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=narrow)
        writer.writeheader()
        writer.writerow({"rsid": "rs1801131", "state": "risk", "conclusion": "c", "genotype": "AA"})

    report = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133", gene="MTHFR")])

    assert report.header_extended == ["gene"]
    assert _header(path)[: len(narrow)] == narrow and "gene" in _header(path)
    assert _rows(path)[1]["gene"] == "MTHFR"


def test_a_partial_row_is_not_re_added_once_the_human_fills_the_stub(tmp_path: Path) -> None:
    """The rule that makes a re-draft safe — and the one thing a natural key could not do here,
    because that key runs straight through the column still holding the placeholder."""
    append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133")])
    rows = _rows(tmp_path / "variants.csv")
    header = list(rows[0])
    rows[0]["genotype"] = "A/G"
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=header)
    writer.writeheader()
    writer.writerows(rows)
    (tmp_path / "variants.csv").write_text(buf.getvalue())

    report = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133")])
    assert report.added == []
    assert len(report.already_present) == 1
    assert not report.written
    filled = _rows(tmp_path / "variants.csv")
    assert len(filled) == 1 and filled[0]["genotype"] == "A/G"


def test_a_duplicate_inside_one_batch_is_caught(tmp_path: Path) -> None:
    report = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133"), _partial("rs1801133")])
    assert len(report.added) == 1 and len(report.repeated_in_batch) == 1 and not report.already_present


def test_bad_published_cells_are_reported_not_written(tmp_path: Path) -> None:
    """The stubbed column is validated by omission; everything else still has to be real."""
    bad = _partial("rs1801133", clin_sig="not_a_clin_sig")
    report = append_partial_rows(tmp_path, "variants.csv", [bad])
    assert len(report.invalid) == 1
    assert "clin_sig" in report.invalid[0].differences["errors"][1]
    assert not (tmp_path / "variants.csv").exists()


def test_a_filled_partial_module_compiles(tmp_path: Path) -> None:
    """End to end: draft partial rows, fill the stubs, and the module is real."""
    (tmp_path / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: panel\n  title: P\n  description: d\n  report_title: P\n"
    )
    (tmp_path / "studies.csv").write_text("rsid,pmid\nrs1801133,12345678\n")
    append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133", gene="MTHFR")], group_by=("gene",))
    assert not validate_spec(tmp_path).valid

    rows = _rows(tmp_path / "variants.csv")
    header = list(rows[0])
    rows[0]["genotype"] = "A/G"
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=header)
    writer.writeheader()
    writer.writerows(rows)
    (tmp_path / "variants.csv").write_text(buf.getvalue())
    result = validate_spec(tmp_path)
    assert result.valid, result.errors


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    report = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1")], dry_run=True)
    assert len(report.added) == 1 and not report.written
    assert not (tmp_path / "variants.csv").exists()


def test_a_batch_mixing_match_on_tuples_is_refused_rather_than_silently_mismatching(
    tmp_path: Path,
) -> None:
    """Sameness is decided against ONE covered-set, so one `match_on` must serve the whole batch.

    Found by dogfooding the CIViC provider, which computed `match_on` per row from whichever identity
    cells that row carried — rsID-only for some, coordinates for others. The covered-set is built from
    `partials[0].match_on` and every signature compared against it, so the mixed arities could never
    match and those rows were re-added on every lap. The symptom appears only on the second run, as a
    file that grows by the same rows each time, which is why the mixed batch is refused outright
    rather than left to be discovered.
    """
    uniform = [_partial("rs1801133"), _partial("rs5030821")]
    append_partial_rows(tmp_path, "variants.csv", uniform)
    assert len(_rows(tmp_path / "variants.csv")) == 2

    mixed = [
        _partial("rs1801133"),
        PartialRow(
            model=VariantRow,
            cells={"chrom": "3", "start": 10142010, "ref": "G", "state": "risk", "conclusion": "c"},
            stubbed=("genotype",),
            match_on=("chrom", "start", "ref"),
        ),
    ]
    with pytest.raises(ValueError, match="must share a match_on"):
        append_partial_rows(tmp_path, "variants.csv", mixed)


def test_a_uniform_batch_matches_on_a_second_lap_even_where_cells_are_empty(tmp_path: Path) -> None:
    """The fix's other half: one constant tuple, with absent cells comparing as empty.

    A row carrying only an rsID and one carrying a full coordinate share the same `match_on`; the
    columns a row does not fill compare as `""` on both sides, so the second lap recognises both.
    """
    batch = [
        _partial("rs1801133"),
        _partial("rs5030821", chrom="3", start=10149823, ref="G"),
    ]
    first = append_partial_rows(tmp_path, "variants.csv", batch)
    assert len(first.added) == 2
    second = append_partial_rows(tmp_path, "variants.csv", batch)
    assert second.added == [] and len(second.already_present) == 2
    assert len(_rows(tmp_path / "variants.csv")) == 2, "a second lap must not grow the file"


def test_a_rejected_partial_may_not_widen_the_authors_header(tmp_path: Path) -> None:
    """The header grows to fit what the batch WRITES, not what it was handed. `filled` was computed
    over every partial before the loop rejected any, so a column an invalid row filled — or an
    already-present row filled, or a raw `""` — widened the author's header with a column no written
    row had anything to put in. Reproduced: one invalid partial filling `gene` beside one valid partial
    filling nothing new rewrote `rsid,state,conclusion,genotype` as `...,gene`, empty in every row."""
    narrow = ["rsid", "state", "conclusion", "genotype"]
    path = tmp_path / "variants.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=narrow)
        writer.writeheader()
        writer.writerow({"rsid": "rs1801131", "state": "risk", "conclusion": "c", "genotype": "AA"})

    invalid = _partial("not-an-rsid", gene="MTHFR")  # rejected, and the only row filling `gene`
    present = _partial(
        "rs1801131", clin_sig="pathogenic"
    )  # already there, and the only row filling `clin_sig`
    blank = _partial("rs1801133", gene="")  # a raw blank is not a filled cell
    report = append_partial_rows(tmp_path, "variants.csv", [invalid, present, blank])

    assert [o.status for o in report.outcomes] == ["invalid", "already_present", "added"]
    assert report.written and report.header_extended == []
    assert _header(path) == narrow, "a column only a rejected row filled was added to the header"
    assert [row["rsid"] for row in _rows(path)] == ["rs1801131", "rs1801133"]

    # And a dry run of a batch that would extend reports the extension it did not make, while a
    # batch with nothing to write reports none — the report names what happened, not what was asked.
    dry = append_partial_rows(tmp_path, "variants.csv", [_partial("rs1801133", gene="MTHFR")], dry_run=True)
    assert dry.written is False and dry.header_extended == [], "the row is present, so nothing would extend"
    dry = append_partial_rows(tmp_path, "variants.csv", [_partial("rs2228570", gene="VDR")], dry_run=True)
    assert dry.written is False and dry.header_extended == ["gene"]
    assert _header(path) == narrow


def test_the_authors_csv_is_never_truncated_in_place() -> None:
    """Both drafting writers rewrite the author's own file — the one class of file this module
    promises never to damage — and did so through `open(path, "w")`, so a kill between the open and
    the last `writerows` left a valid short CSV nothing downstream could tell from a shorter table.
    Walked by AST, the same guard the enricher keeps over its sidecar writers."""
    import ast
    import inspect

    from just_dna_compiler import draft

    for name in ("append_rows", "append_partial_rows"):
        tree = ast.parse(inspect.getsource(getattr(draft, name)))
        truncating = [
            ast.unparse(node)
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and (getattr(node.func, "id", None) == "open" or getattr(node.func, "attr", None) == "open")
            and any(
                isinstance(arg, ast.Constant) and isinstance(arg.value, str) and set(arg.value) & {"w", "a"}
                for arg in (*node.args, *(kw.value for kw in node.keywords if kw.arg == "mode"))
            )
        ]
        assert not truncating, f"{name} writes the author's file in place: {truncating}"
        assert "atomic_writer" in inspect.getsource(getattr(draft, name))


def test_a_re_draft_matches_a_row_the_author_spelled_another_way(tmp_path: Path) -> None:
    # RM543 (D5): the covered-set compares in key form, so `chr12` and `RS…` in the file name the drafted row.
    (tmp_path / "variants.csv").write_text(
        "rsid,chrom,start,ref,genotype,state,conclusion\nRS1801133,chr1,11796321,G,A/G,risk,c\n",
        encoding="utf-8",
    )
    drafted = PartialRow(
        model=VariantRow,
        cells={
            "rsid": "rs1801133",
            "chrom": "1",
            "start": 11796321,
            "ref": "G",
            "state": "risk",
            "conclusion": "c",
        },
        stubbed=("genotype",),
        match_on=("rsid", "chrom", "start", "ref"),
    )
    report = append_partial_rows(tmp_path, "variants.csv", [drafted])
    assert [o.status for o in report.outcomes] == ["already_present"]
    assert len(_rows(tmp_path / "variants.csv")) == 1
