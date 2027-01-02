"""Section facts from the curators, Kuan et al. 2019 (PMID 31650125, CC BY 4.0) and synthetic cases."""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module, validate_spec
from just_dna_format.trait_facts import CONDITION_AGE_KINDS
from just_dna_format.vocab import VALID_CONDITION_KINDS

_H = "heritability.csv"
_C = "condition_facts.csv"
_POINT = {
    "category": "Lipids",
    "status": "estimated",
    "trait": "LDL",
    "kind": "twin_or_family",
    "low": "0.655",
    "high": "0.655",
    "pmid": "30498476",
}
_RATE = {
    "category": "Osteoarthritis",
    "status": "estimated",
    "kind": "prevalence",
    "value": "12720",
    "unit": "per_100000",
    "pmid": "31650125",
}
# Made up in the shape of the Finnish registry. No Finnish values.
_FAKE = {
    "category": "Osteoarthritis",
    "status": "estimated",
    "source": "Synthetic",
    "dataset": "R14",
    "kind": "ever_had",
    "endpoint": "EXAMPLE",
    "unit": "percent",
    "value": "1.2",
    "note": "Made up",
}


#: Melanoma in women in the curators' index: "4 to 5 in 100", with no middle value and no word on what the ends are.
_RANGE = {
    "category": "Melanoma",
    "status": "estimated",
    "kind": "prevalence",
    "unit": "percent",
    "value_low": "4",
    "value_high": "5",
    "interval": "reported_range",
    "sex": "female",
    "pmid": "31650125",
}


def _spec(path: Path) -> Path:
    path.mkdir()
    (path / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: traits\n  title: Traits\n  description: Traits\n"
        "  report_title: Traits\ngenome_build: GRCh38\n"
    )
    (path / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,category\n"
        "rs1800562,6,26092913,G,A,A/A,risk,HFE,lipids\n"
    )
    (path / "studies.csv").write_text("rsid,pmid\nrs1800562,8696333\n")
    return path


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)


def test_facts_keep_their_values_order_and_citations(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    plain = compile_module(spec, tmp_path / "plain")
    assert plain.success, plain.errors
    h = [
        _POINT,
        dict(_POINT, trait="HDL", low="0.266", high="0.266"),
        dict(_POINT, trait="Triglycerides", low="0.54", high="0.65", pmid="32161301"),
        dict(_POINT, category="Acne", trait="", low="0.85", high="0.85", bound="at_most", pmid="36922633"),
        *[
            {"category": status, "status": status}
            for status in ("unknown", "not_estimated", "not_applicable")
        ],
    ]
    _write(spec / _H, h)
    signature = content_signature(spec)
    assert signature != plain.manifest.content_signature
    c = [
        _RATE,
        dict(
            _RATE,
            kind="age_at_first_record",
            statistic="median",
            value="61.0",
            unit="years",
            value_low="53.0",
            value_high="71.0",
            interval="middle_half",
        ),
        {
            "category": "Osteoarthritis",
            "status": "withheld",
            "kind": "prevalence",
            "age_min": "0.0",
            "age_max": "9.0",
            "pmid": "31650125",
        },
        _FAKE,
        dict(_FAKE, dataset="R11"),
        dict(_FAKE, endpoint="OTHER"),
        dict(_FAKE, kind="age_at_onset", value="42.0", unit="years", statistic="mean"),
        dict(
            _FAKE,
            kind="cumulative_incidence",
            value="0.0",
            age_max="60.0",
            sex="male",
            trait="Any  arthritis",
            population="Trial cohort",
            caption="A, B",
            trait_match="broader",
            trait_efo_id="EFO_0004340|MONDO:0005265",
            note="Made up",
        ),
        {"category": "Prostate cancer", "kind": "ever_had", "status": "not_applicable", "sex": "female"},
    ]
    _write(spec / _C, c)
    assert content_signature(spec) != signature
    (spec / "literature.csv").write_text(
        "pmid,exists,source,status\n30498476,true,pubmed,resolved\n31650125,true,pubmed,resolved\n"
    )
    (spec / "licensing.csv").write_text("source,layer\nsynthetic,annotation\n")
    valid = validate_spec(spec)
    first = compile_module(spec, tmp_path / "out")
    assert valid.valid and first.success, first.errors
    for messages in (valid.warnings, first.warnings, first.manifest.compilation.warnings):
        for name in (_H, _C):
            unused = [w for w in messages if name in w and "unused category" in w]
            assert len(unused) == 1 and "Lipids" not in unused[0]
        assert not any("no study, bin or pharm" in w or "no table in this module uses" in w for w in messages)
    assert first.manifest.compilation.warnings_summary["trait_category_unused"] == 2
    assert first.manifest.sources.unknown_terms_sources == ["synthetic"]
    assert "condition_source_terms_unknown" in first.manifest.compilation.warnings_summary
    assert all(
        sum("commercial terms are unknown" in w for w in messages) == 1
        for messages in (valid.warnings, first.warnings)
    )
    assert set(pl.read_parquet(tmp_path / "out" / "literature.parquet")["pmid"]) == {
        _RATE["pmid"],
        _POINT["pmid"],
    }
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    for name, rows in ((_H, h), (_C, c)):
        frame = pl.read_parquet(tmp_path / "out" / Path(name).with_suffix(".parquet"))
        with (back / name).open() as stream:
            reversed_rows = list(csv.DictReader(stream))
        for original, stored, returned in zip(rows, frame.to_dicts(), reversed_rows, strict=True):
            for key, value in original.items():
                if isinstance(stored[key], float):
                    assert float(returned[key]) == stored[key] == float(value)
                else:
                    assert returned[key] == value
                    assert (stored[key] or "") == value
            if original["status"] != "estimated":
                assert stored["value" if name == _C else "low"] is None
    second = compile_module(back, tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)


@pytest.mark.parametrize(
    ("name", "base", "change", "fragment"),
    [
        (_H, _POINT, {"status": "withheld", "low": "", "high": ""}, "small count"),
        (_H, _POINT, {"low": ""}, "low"),
        (_H, _POINT, {"high": "0.6"}, "low"),
        (_H, _POINT, {"high": "1.1"}, "less than or equal"),
        (_H, _POINT, {"low": "-0.1"}, "greater than or equal"),
        (_H, _POINT, {"high": "0.8", "bound": "at_least"}, "range"),
        (_H, _POINT, {"low": "", "high": "", "status": "unknown", "bound": "at_most"}, "bound"),
        (_H, _POINT, {"low": "", "high": ""}, "estimated"),
        (_H, _POINT, {"kind": ""}, "kind"),
        (_H, _POINT, {"pmid": ""}, "pmid"),
        (_C, _RATE, {"pmid": ""}, "source"),
        (_C, _RATE, {"source": "Synthetic"}, "licensing.csv"),
        (_C, _RATE, {"dataset": "R14"}, "source"),
        (_C, _RATE, {"trait": "Any"}, "trait_match"),
        (_C, _RATE, {"trait_efo_id": "EFO_0004340|bad"}, "CURIE"),
        (_C, _RATE, {"kind": "age_at_first_record", "statistic": "median", "unit": "percent"}, "years"),
        *[
            (_C, _RATE, {"kind": kind, **cells}, fragment)
            for kind in sorted(CONDITION_AGE_KINDS)
            for cells, fragment in (
                ({"unit": "years", "value": "61"}, "statistic"),
                ({"statistic": "mean", "value": "61"}, "years"),
            )
        ],
        *[
            (_C, _RATE, {"kind": kind, **cells}, fragment)
            for kind in sorted(VALID_CONDITION_KINDS - CONDITION_AGE_KINDS)
            for cells, fragment in (({"unit": "years"}, "years"), ({"statistic": "mean"}, "statistic"))
        ],
        (_C, _RATE, {"statistic": "mean"}, "statistic"),
        (_C, _RATE, {"unit": "years"}, "years"),
        (_C, _RATE, {"unit": ""}, "unit"),
        (_C, _RATE, {"value": ""}, "value"),
        (_C, _RATE, {"status": "withheld", "value": "0"}, "estimated"),
        (_C, _RATE, {"unit": "percent", "value": "101"}, "100"),
        (_C, _RATE, {"value": "100001"}, "100000"),
        (_C, _RATE, {"value": "-1"}, "greater than or equal"),
        (_C, _RATE, {"value": "NaN"}, "finite"),
        (_C, _RATE, {"value_low": "100", "value_high": "13000"}, "interval"),
        (_C, _RATE, {"value_low": "100", "interval": "confidence_95"}, "value_high"),
        (_C, _RATE, {"value_high": "13000", "interval": "confidence_95"}, "value_low"),
        (
            _C,
            _RATE,
            {"value_high": "13000", "value_low": "100", "interval": "confidence_95", "bound": "at_least"},
            "bound",
        ),
        (_C, _RATE, {"value_high": "13000", "value_low": "12800", "interval": "confidence_95"}, "value_low"),
        (_C, _RATE, {"value_high": "1300", "value_low": "100", "interval": "confidence_95"}, "value_high"),
        (_C, _RATE, {"unit": "per_1000", "value": "1001"}, "1000"),
        (_C, _RATE, {"unit": "per_10000", "value": "10001"}, "10000"),
        # RM771: two ends without a middle value are a reported_range and nothing else.
        (_C, _RANGE, {"interval": "middle_half"}, "reported_range"),
        (_C, _RANGE, {"interval": "confidence_95"}, "reported_range"),
        (_C, _RANGE, {"interval": ""}, "reported_range"),
        (_C, _RANGE, {"value_high": ""}, "together"),
        (_C, _RANGE, {"unit": ""}, "unit"),
        (_C, _RANGE, {"pmid": ""}, "source"),
        (_C, _RANGE, {"value_low": "6"}, "value_low must not exceed value_high"),
        (_C, _RANGE, {"value_high": "101"}, "100"),
        (_C, _RANGE, {"status": "withheld"}, "estimated"),
        (_C, _RANGE, {"bound": "at_most"}, "bound"),
        (_C, _RANGE, {"value": "7"}, "value_low"),
        (_C, _RATE, {"status": "withheld", "value": ""}, "unit"),
        (_C, _RATE, {"age_min": "30", "age_max": "20"}, "age_min"),
        (_C, _RATE, {"kind": "lifetime_risk"}, "kind"),
        *[(name, base, {"pmid": "NONE"}, "doi") for name, base in ((_H, _POINT), (_C, _RATE))],
        *[(name, base, {"status": "unknown"}, "estimated") for name, base in ((_H, _POINT), (_C, _RATE))],
    ],
)
def test_refusals(
    tmp_path: Path, name: str, base: dict[str, str], change: dict[str, str], fragment: str
) -> None:
    spec = _spec(tmp_path / "spec")
    _write(spec / name, [{**base, **change}])
    for report in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert any(fragment in e for e in report.errors), report.errors
    assert not (tmp_path / "out").exists()


def test_every_scale_and_a_range_without_a_middle_value_survive_the_round_trip(tmp_path: Path) -> None:
    """RM771: the cell holds the source's own scale, and a range gets no invented midpoint."""
    spec = _spec(tmp_path / "spec")
    scales = {"percent": 100, "per_1000": 1000, "per_10000": 10000, "per_100000": 100000}
    rows = [dict(_RATE, category=unit, unit=unit, value=str(full)) for unit, full in scales.items()]
    _write(spec / _C, [*rows, _RANGE, dict(_RANGE, sex="male", value="4.4")])
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    stored = pl.read_parquet(tmp_path / "out" / "condition_facts.parquet").to_dicts()
    assert {r["unit"]: r["value"] for r in stored[: len(scales)]} == scales
    ends = [(r["value_low"], r["value"], r["value_high"], r["interval"]) for r in stored[len(scales) :]]
    assert ends == [(4.0, None, 5.0, "reported_range"), (4.0, 4.4, 5.0, "reported_range")]
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    second = compile_module(back, tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)


def test_every_kind_is_kept_apart_through_the_round_trip(tmp_path: Path) -> None:
    """RM773: one section, population and source, one figure per kind. No two kinds are one group."""
    spec = _spec(tmp_path / "spec")
    age = {"unit": "years", "value": "61.0", "statistic": "mean"}
    rows = [
        dict(
            _RATE,
            kind=kind,
            population="England, NHS, 2010 to 2015",
            **(age if kind in CONDITION_AGE_KINDS else {}),
        )
        for kind in sorted(VALID_CONDITION_KINDS)
    ]
    _write(spec / _C, rows)
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    stored = pl.read_parquet(tmp_path / "out" / "condition_facts.parquet")
    assert stored["kind"].to_list() == sorted(VALID_CONDITION_KINDS)
    second = compile_module(reverse_module(tmp_path / "out", tmp_path / "back"), tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest


def test_units_do_not_split_a_group(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    _write(spec / _C, [_RATE, dict(_RATE, category="OSTEOARTHRITIS", unit="percent", value="12.72")])
    assert any("duplicate" in e and "Unit does not split a group" in e for e in validate_spec(spec).errors)


@pytest.mark.parametrize("name", [_H, _C])
def test_facts_alone_cannot_make_a_module(tmp_path: Path, name: str) -> None:
    spec = _spec(tmp_path / "spec")
    (spec / "variants.csv").unlink()
    (spec / "studies.csv").unlink()
    _write(
        spec / name, [{"category": "Lipids", "status": "unknown", "kind": "prevalence" if name == _C else ""}]
    )
    assert not validate_spec(spec).valid


@pytest.mark.parametrize("path", ["derived/licensing.csv", "sources.csv"])
def test_annotation_terms_govern_the_figure(tmp_path: Path, path: str) -> None:
    spec = _spec(tmp_path / "spec")
    _write(spec / _C, [_FAKE])
    licence = spec / path
    licence.parent.mkdir(exist_ok=True)
    declared = {"source": "Synthetic", "layer": "annotation", "commercial_use": "false"}
    _write(licence, [dict(declared, layer="frequency")])
    assert "condition_source_missing" in validate_spec(spec).errors_summary
    _write(licence, [declared])
    assert "no_sale_terms_undeclared" in validate_spec(spec).errors_summary
    _write(licence, [dict(declared, declared_use="non_commercial")])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert not {"condition_source_terms_unknown", "source_row_unused"} & set(
        result.manifest.compilation.warnings_summary
    )


@pytest.mark.parametrize("name", [_H, _C])
def test_diplotype_category_and_content_identity(tmp_path: Path, name: str) -> None:
    spec = _spec(tmp_path / "spec")
    (spec / "diplotypes.csv").write_text(
        "gene,haplotype_a,haplotype_b,phenotype,conclusion,category\n"
        "APOE,e3,e3,APOE ε3/ε3,Reference,Memory and ageing\n"
    )
    row = {"category": "MEMORY  AND AGEING", "status": "unknown", "pmid": "30498476"}
    if name == _C:
        row["kind"] = "prevalence"
    _write(spec / name, [row])
    signature = content_signature(spec)
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert "trait_category_unused" not in result.manifest.compilation.warnings_summary
    for column in ("caption", "note"):
        _write(spec / name, [dict(row, **{column: "A qualification"})])
        assert content_signature(spec) != signature


def test_onset_range_round_trips_without_a_statistic(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    row = dict(_RANGE, kind="age_at_onset", unit="years", value_low="20", value_high="40")
    _write(spec / _C, [row])
    valid = validate_spec(spec)
    first = compile_module(spec, tmp_path / "out")
    assert valid.valid and first.success, first.errors
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    with (back / _C).open() as stream:
        (returned,) = csv.DictReader(stream)
    assert returned["value"] == returned["statistic"] == ""
    for field in ("value_low", "value_high", "unit", "interval"):
        assert returned[field] == row[field]
    second = compile_module(back, tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)


@pytest.mark.parametrize(
    "example",
    [
        "htt_repeat_expansion",
        "metaprs_cad",
        "hla_alleles",
        "pgx_slco1b1_simvastatin",
        "rs334_dosage",
        "hirisplex",
    ],
)
def test_no_category_check_without_a_category_table(tmp_path: Path, example: str) -> None:
    spec = shutil.copytree(
        Path(__file__).resolve().parents[2] / "reference_examples" / example, tmp_path / "spec"
    )
    _write(spec / _H, [_POINT])
    _write(spec / _C, [_RATE])
    valid = validate_spec(spec)
    result = compile_module(spec, tmp_path / "out")
    assert valid.valid and result.success, result.errors
    assert not any("unused category" in w for w in valid.warnings)
    assert "trait_category_unused" not in result.manifest.compilation.warnings_summary
    _write(spec / _C, [_FAKE])
    assert "condition_source_missing" in validate_spec(spec).errors_summary


def test_category_table_with_no_section_names_still_warns(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    variants = spec / "variants.csv"
    variants.write_text(variants.read_text().replace(",lipids", ","))
    _write(spec / _H, [_POINT])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert "trait_category_unused" in result.manifest.compilation.warnings_summary


@pytest.mark.parametrize(
    ("name", "row", "fields"),
    [
        (_H, _POINT, ("low", "high")),
        (_C, dict(_RATE, interval="middle_half"), ("value", "value_low", "value_high", "age_min", "age_max")),
    ],
)
def test_negative_zero_round_trips_as_zero(
    tmp_path: Path, name: str, row: dict[str, str], fields: tuple[str, ...]
) -> None:
    spec = _spec(tmp_path / "spec")
    _write(spec / name, [{**row, **dict.fromkeys(fields, "-0.0")}])
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    second = compile_module(back, tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert content_signature(back) == content_signature(spec)
    stored = pl.read_parquet(tmp_path / "out" / Path(name).with_suffix(".parquet"))
    assert {field: str(stored[field][0]) for field in fields} == dict.fromkeys(fields, "0.0")


@pytest.mark.parametrize("strict", [False, True])
def test_rm791_period_prevalence_needs_a_period_hint(tmp_path: Path, strict: bool) -> None:
    spec = _spec(tmp_path / "spec")
    period = dict(_RATE, kind="period_prevalence")
    missing = [period, dict(period, sex="female", population="")]
    controls = [_RATE, dict(period, population="England")]
    _write(spec / _C, missing + controls)
    checked = validate_spec(spec, strict=strict)
    out = tmp_path / "out"
    compiled = compile_module(spec, out, strict=strict)
    assert checked.valid and compiled.success, compiled.errors
    back = reverse_module(out, tmp_path / "back")
    again = compile_module(back, tmp_path / "again", strict=strict)
    assert again.success and again.manifest.artifact.digest == compiled.manifest.artifact.digest
    phrase = f"{len(missing)} period_prevalence row(s) have no population. Name the period in population."
    for result in (checked, compiled, compiled.manifest.compilation, again.manifest.compilation):
        assert [w for w in result.warnings if "period_prevalence" in w] == [f"{_C}: {phrase}"]
        assert result.warnings_summary["period_prevalence_missing_population"] == 1
    _write(spec / _C, controls)
    assert "period_prevalence_missing_population" not in validate_spec(spec, strict=strict).warnings_summary


def test_rm794_interval_advice_belongs_to_the_repeated_age(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    age = dict(
        _RATE,
        kind="age_at_first_record",
        statistic="median",
        value="61",
        unit="years",
        value_low="53",
        value_high="71",
        interval="middle_half",
    )
    other = dict(
        age, category=age["category"].upper(), interval="confidence_95", value_low="60", value_high="62"
    )
    _write(spec / _C, [age, _RATE, other, dict(_RATE, unit="percent", value="12.72")])
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert result.errors_summary == {"duplicate_row_key": 2}
        interval, unit = result.errors
        assert "Choose one interval" in interval and "Unit does not split" not in interval
        assert age["interval"] in interval and other["interval"] in interval
        assert "Unit does not split a group" in unit and "Choose one interval" not in unit


def test_only_period_figures_need_population(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    unknown = {"category": "lipids", "kind": "period_prevalence", "status": "unknown"}
    figures = [dict(_RANGE, kind=unknown["kind"]), dict(_RATE, kind=unknown["kind"], value="0")]
    _write(spec / _C, [unknown, *figures])
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert not result.errors
        assert any(f"{len(figures)} period_prevalence row(s)" in w for w in result.warnings)
    _write(spec / _C, [unknown])
    assert "period_prevalence_missing_population" not in validate_spec(spec).warnings_summary


def test_interval_advice_uses_the_whole_duplicate_group(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    age = dict(_RATE, kind="age_at_first_record", statistic="median", value="61", unit="years")
    middle = dict(age, value_low="53", value_high="71", interval="middle_half")
    confidence = dict(age, value_low="60", value_high="62", interval="confidence_95")
    advice = set()
    for rows in ([age, middle, confidence], [middle, age, confidence]):
        _write(spec / _C, rows)
        errors = validate_spec(spec).errors
        assert len(errors) == len(rows) - 1
        for error in errors:
            assert "Choose one interval" in error and "Unit does not split" not in error
            assert middle["interval"] in error and confidence["interval"] in error
            advice.add(error.split("Choose one interval")[1])
    assert len(advice) == 1
