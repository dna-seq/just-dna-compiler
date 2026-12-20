"""The allele-function check's two legs read the way their sources publish (RM580, RM581, RM582).

* **RM580 (S217).** PharmVar displays CPIC's clinical function (Botton et al. 2021, PMID 32602114, "PharmVar
  displays CPIC allele clinical function"), so where both legs state the same value against an authored cell
  that is one disagreement with the author, reported once and naming both sources. Two different values (a
  release lag) stay two findings.
* **RM581 (S218).** PharmVar's `function not assigned` is an absence, never a value, so an allele no panel
  grades is not compared and not a conflict. A word the check cannot read is withheld and said, aggregated.
* **RM582 (S216).** A name `pgx_draft` writes (`c.1905+1G>A(*2A)`) meets CPIC's own spelling
  (`c.1905+1G>A (*2A)`), so a drafted DPYD module is compared at all.

The snapshots are written in the layout the builders write, with CPIC's and PharmVar's own words verbatim, and
read back through the real snapshot clients: no client is mocked.
"""

import json
from pathlib import Path

import polars as pl
from just_dna_enricher.cpic import CpicSnapshotClient
from just_dna_enricher.cpic_notation import draft_name
from just_dna_enricher.locations import RELEASE_FILENAME, SNAPSHOT_DATA_DIRNAME
from just_dna_enricher.pgx import FunctionConflict, enrich_pgx

_YAML = (
    'schema_version: "1.0"\n'
    "module:\n  name: probe\n  title: T\n  report_title: T\n  description: d\n"
    "genome_build: GRCh38\n"
)

#: CPIC's alleles as its table spells them: DPYD by HGVS with a parenthetical label, two variants joined
#: by a comma, and a name with no label at all.
_CPIC_ALLELES: list[tuple[str, str, str]] = [
    ("CYP2C19", "*1", "Normal function"),
    ("CYP2C19", "*2", "No function"),
    ("CYP2C19", "*17", "Increased function"),
    ("DPYD", "Reference", "Normal function"),
    ("DPYD", "c.1905+1G>A (*2A)", "No function"),
    ("DPYD", "c.1129-5923C>G, c.1236G>A (HapB3)", "Decreased function"),
    ("DPYD", "c.2846A>T", "Decreased function"),
]

#: PharmVar's core alleles and its own `function` words, as its snapshot holds them.
_PHARMVAR_ALLELES: list[tuple[str, str, str]] = [
    ("CYP2C19", "CYP2C19*1", "normal function"),
    ("CYP2C19", "CYP2C19*2", "no function"),
    ("CYP2C19", "CYP2C19*17", "increased function"),
    ("CYP3A4", "CYP3A4*1", "function not assigned"),
    ("CYP3A4", "CYP3A4*22", "function not assigned"),
    ("CYP4F2", "CYP4F2*3", "function not assigned"),
]


def _cpic_snapshot(root: Path, alleles: list[tuple[str, str, str]] = _CPIC_ALLELES) -> Path:
    data = root / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(
        {
            "gene": [g for g, _, _ in alleles],
            "allele": [a for _, a, _ in alleles],
            "activity_value": [None for _ in alleles],
            "clinical_function_status": [f for _, _, f in alleles],
        },
        schema={
            "gene": pl.Utf8,
            "allele": pl.Utf8,
            "activity_value": pl.Float64,
            "clinical_function_status": pl.Utf8,
        },
    ).write_parquet(data / "alleles.parquet")
    (root / RELEASE_FILENAME).write_text(
        json.dumps({"dataset": "cpic_snapshot_deadbeef1234"}), encoding="utf-8"
    )
    return root


def _pharmvar_snapshot(root: Path, alleles: list[tuple[str, str, str]] = _PHARMVAR_ALLELES) -> Path:
    data = root / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(
        {
            "gene": [g for g, _, _ in alleles],
            "allele": [a for _, a, _ in alleles],
            "function": [f for _, _, f in alleles],
            "activity_value": [None for _ in alleles],
            "evidence_level": ["1" for _ in alleles],
        },
        schema={
            "gene": pl.Utf8,
            "allele": pl.Utf8,
            "function": pl.Utf8,
            "activity_value": pl.Float64,
            "evidence_level": pl.Utf8,
        },
    ).write_parquet(data / "alleles.parquet")
    pl.DataFrame(
        {
            "gene": [],
            "allele": [],
            "variant_index": [],
            "rsid": [],
            "chrom": [],
            "start": [],
            "ref": [],
            "alt": [],
        },
        schema={
            "gene": pl.Utf8,
            "allele": pl.Utf8,
            "variant_index": pl.Int64,
            "rsid": pl.Utf8,
            "chrom": pl.Utf8,
            "start": pl.Int64,
            "ref": pl.Utf8,
            "alt": pl.Utf8,
        },
    ).write_parquet(data / "variants.parquet")
    (root / RELEASE_FILENAME).write_text(
        json.dumps({"dataset": "pharmvar_snapshot_cafe12345678", "genome_build": "GRCh38"}), encoding="utf-8"
    )
    return root


def _spec(tmp_path: Path, rows: str) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir(parents=True, exist_ok=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (spec / "allele_function.csv").write_text("gene,allele,function_status\n" + rows, encoding="utf-8")
    return spec


def _run(
    tmp_path: Path,
    rows: str,
    *,
    cpic: list[tuple[str, str, str]] = _CPIC_ALLELES,
    pharmvar: list[tuple[str, str, str]] = _PHARMVAR_ALLELES,
):
    return enrich_pgx(
        _spec(tmp_path, rows),
        offline=True,
        declared_use="non_commercial",
        cpic_cache=_cpic_snapshot(tmp_path / "cpic", cpic),
        pharmvar_cache=_pharmvar_snapshot(tmp_path / "pharmvar", pharmvar),
    )


def _record(spec: Path) -> dict:
    document = json.loads((spec / "verification.json").read_text(encoding="utf-8"))
    (record,) = [r for r in document["records"] if r["check"] == "allele_function"]
    return record


# ── RM580: two legs stating one value are one finding ─────────────────────────────────────────────


def test_two_legs_stating_the_same_value_are_one_finding_naming_both(tmp_path: Path) -> None:
    """S217's CYP2C19 `*17` edited to `normal_function`: CPIC and PharmVar both say `increased_function`,
    and that is one disagreement with the author, whoever copied whom."""
    result = _run(tmp_path, "CYP2C19,*17,normal_function\n")
    assert [(c.allele, c.source, c.also, c.reported) for c in result.conflicts] == [
        ("*17", "cpic", ("pharmvar",), "increased_function")
    ]
    assert str(result.conflicts[0]) == (
        "CYP2C19*17: module says 'normal_function', cpic and pharmvar say 'increased_function'"
    )
    record = _record(tmp_path / "spec")
    assert (record["subjects"], record["findings"]) == (1, 1)


def test_two_legs_stating_different_values_stay_two_findings(tmp_path: Path) -> None:
    """A release lag between the two: the merge keys on the value, so two values are two findings."""
    pharmvar = [(g, a, "decreased function" if a == "CYP2C19*17" else f) for g, a, f in _PHARMVAR_ALLELES]
    result = _run(tmp_path, "CYP2C19,*17,normal_function\n", pharmvar=pharmvar)
    assert sorted((c.source, c.also, c.reported) for c in result.conflicts) == [
        ("cpic", (), "increased_function"),
        ("pharmvar", (), "decreased_function"),
    ]
    assert str(next(c for c in result.conflicts if c.source == "pharmvar")) == (
        "CYP2C19*17: module says 'normal_function', pharmvar says 'decreased_function'"
    )
    # One allele in dispute, whatever the number of findings about it.
    assert _record(tmp_path / "spec")["findings"] == 1


def test_the_merged_findings_keep_the_order_of_their_first_occurrence(tmp_path: Path) -> None:
    result = _run(tmp_path, "CYP2C19,*2,normal_function\nCYP2C19,*17,normal_function\n")
    assert [c.allele for c in result.conflicts] == ["*2", "*17"]
    assert all(c.also == ("pharmvar",) for c in result.conflicts)


def test_a_conflict_built_by_hand_reads_as_before() -> None:
    """`also` defaults to empty, so a caller constructing one finding gets the one-source sentence."""
    conflict = FunctionConflict("CYP2C19", "*2", "normal_function", "no_function", "cpic")
    assert str(conflict) == "CYP2C19*2: module says 'normal_function', cpic says 'no_function'"


def test_the_record_calls_the_pharmvar_leg_cpics_grade_as_pharmvar_displays_it(tmp_path: Path) -> None:
    result = _run(tmp_path, "CYP2C19,*1,normal_function\n")
    assert result.conflicts == []
    detail = _record(tmp_path / "spec")["detail"]
    assert "PharmVar displays CPIC's grade" in detail
    assert "currency check" in detail


def test_a_run_without_the_pharmvar_leg_says_nothing_about_it(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "CYP2C19,*1,normal_function\n")
    enrich_pgx(
        spec,
        offline=True,
        declared_use="non_commercial",
        use_pharmvar=False,
        cpic_cache=_cpic_snapshot(tmp_path / "cpic"),
    )
    assert "PharmVar displays" not in _record(spec)["detail"]


# ── RM581: PharmVar's "function not assigned" is an absence ───────────────────────────────────────


def test_an_allele_no_panel_grades_is_not_compared_and_not_a_conflict(tmp_path: Path) -> None:
    """S218's one-row module: CYP3A4 `*22` is `function not assigned` at PharmVar and absent at CPIC."""
    result = _run(tmp_path, "CYP3A4,*22,decreased_function\n")
    assert result.conflicts == []
    assert result.compared == 0
    record = _record(tmp_path / "spec")
    assert record["subjects"] == 0
    assert (
        "1 authored claim(s) name an allele no consulted authority states a function for" in record["detail"]
    )


def test_a_graded_and_an_ungraded_allele_compare_one(tmp_path: Path) -> None:
    result = _run(tmp_path, "CYP2C19,*2,no_function\nCYP4F2,*3,decreased_function\n")
    assert result.conflicts == []
    assert result.compared == 1


def test_pharmvars_page_spelling_of_the_absence_is_an_absence_too(tmp_path: Path) -> None:
    pharmvar = [*_PHARMVAR_ALLELES, ("CYP2C19", "CYP2C19*35", "Not available")]
    result = _run(tmp_path, "CYP2C19,*35,no_function\n", pharmvar=pharmvar)
    assert result.conflicts == [] and result.compared == 0
    assert not any("cannot read" in w for w in result.warnings)


def test_a_word_the_check_cannot_read_is_withheld_and_said_once_per_word(tmp_path: Path) -> None:
    pharmvar = [
        *_PHARMVAR_ALLELES,
        ("CYP3A4", "CYP3A4*2", "Partially Functional"),
        ("CYP3A4", "CYP3A4*3", "partially functional"),
        ("CYP3A4", "CYP3A4*4", "see comment"),
    ]
    result = _run(tmp_path, "CYP3A4,*2,decreased_function\n", pharmvar=pharmvar)
    assert result.conflicts == [] and result.compared == 0
    notes = [w for w in result.warnings if "cannot read" in w]
    assert notes == [
        "pharmvar: 3 allele(s) carry a function word this check cannot read, so they were not compared: "
        "'partially functional' (2), 'see comment' (1)."
    ]


# ── RM582: a drafted HGVS name meets CPIC's spelling ──────────────────────────────────────────────


def test_every_name_the_drafter_writes_is_found_by_the_cpic_leg(tmp_path: Path) -> None:
    """Set equality over the fixture's CPIC names, each authored as the drafter writes it and graded the
    opposite way from CPIC, so each one compared is a conflict."""
    written = {name: draft_name(name) for gene, name, _ in _CPIC_ALLELES if gene == "DPYD"}
    assert all(written.values())
    rows = "".join(f"DPYD,{name},increased_function\n" for name in written.values())
    result = _run(tmp_path, rows)
    assert {c.allele for c in result.conflicts if c.source == "cpic"} == set(written.values())


def test_the_drafters_translation_is_one_to_one_over_cpics_names() -> None:
    """Keying both sides through it is only sound while two CPIC names never translate to one."""
    names = [name for _, name, _ in _CPIC_ALLELES]
    written = [draft_name(name) or name for name in names]
    assert len(set(written)) == len(set(names))


def test_an_edited_drafted_name_is_a_conflict(tmp_path: Path) -> None:
    """S216: the drafted `c.1905+1G>A(*2A)` edited to `normal_function` against CPIC's `no_function`."""
    result = _run(tmp_path, "DPYD,c.1905+1G>A(*2A),normal_function\n")
    assert [(c.allele, c.source, c.reported) for c in result.conflicts] == [
        ("c.1905+1G>A(*2A)", "cpic", "no_function")
    ]
    assert result.compared == 1


def test_two_source_names_meeting_at_one_key_with_different_values_are_withheld(tmp_path: Path) -> None:
    """Defensive: were CPIC ever to spell one allele twice, with and without a space, and grade them
    differently, neither grade is compared rather than whichever came last."""
    cpic = [
        ("DPYD", "c.2846A>T (*D949V)", "Decreased function"),
        ("DPYD", "c.2846A>T(*D949V)", "No function"),
    ]
    result = _run(tmp_path, "DPYD,c.2846A>T(*D949V),normal_function\n", cpic=cpic)
    assert [c for c in result.conflicts if c.source == "cpic"] == []
    assert CpicSnapshotClient(tmp_path / "cpic").alleles_for_gene("DPYD")
