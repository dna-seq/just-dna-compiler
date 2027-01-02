"""Local model compilation (RM542 B). Exercise the public compiler entry points on authored CSVs."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.subjects import module_subjects
from just_dna_compiler.resolution import PositionalFill, resolve_positional_rows
from just_dna_format.base import authored_field_names
from just_dna_format.catalog_scores import effective_terms, override_rows
from just_dna_format.meta import MetaRow
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.vrs import VRS_SPEC_VERSION, derive_vrs_allele_id

ROOT = Path(__file__).resolve().parents[2]
LOCI = ("rs12913832", "rs1800407", "rs12896399", "rs16891982", "rs1393350", "rs12203592")
MEMBER = "model_terms[model=irisplex]"
IDENTITY = {"members": MEMBER, "link": "identity"}
START = {"model": "irisplex", "covariate": "constant", "coefficient": "1.012"}
TERM = {"model": "irisplex", "rsid": LOCI[0], "effect_allele": "A", "coefficient": "0.50"}
PLACEMENT = {
    "variant_key": LOCI[0],
    "rsid": LOCI[0],
    "chrom": "15",
    "start": "28120472",
    "ref": "G",
    "alts": "A",
}
PGS = {"model": "irisplex", "pgs_id": "PGS000135"}
MEAN = {"model": "irisplex", "statistic": "mean", "value": "1"}
SD = {**MEAN, "statistic": "sd"}
Row = dict[str, str]

CATALOG_CSV = "catalog_score_terms.csv"
CATALOG_TERM = {
    "pgs_id": PGS["pgs_id"],
    "source": "pgs_catalog:" + PGS["pgs_id"],
    "source_build": "GRCh38",
    "rsid": TERM["rsid"],
    "chrom": PLACEMENT["chrom"],
    "start": PLACEMENT["start"],
    "effect_allele": "a",
    "other_allele": "G",
    "coefficient": "0.50",
    "effect_allele_frequency": "0.125",
}


def _irisplex() -> tuple[list[Row], list[Row]]:
    meta = [
        {
            "members": MEMBER,
            "link": "multinomial_logit",
            "phenotype": label,
            "versus": "BROWN" if label != "brown" else "",
        }
        for label in ("blue", "intermediate", "brown")
    ]
    # Synthetic coefficients and counted alleles. Piece E checks the published parameter values.
    terms = []
    for outcome in meta[:-1]:
        equation = {"model": "IrisPlex", "phenotype": outcome["phenotype"].upper()}
        terms.append({**equation, "covariate": "constant", "coefficient": "-0.25"})
        terms.extend(
            {**TERM, **equation, "rsid": rsid, "coefficient": str(i / 10)} for i, rsid in enumerate(LOCI, 1)
        )
    return meta, terms


def _write(spec: Path, table: str, rows: list[Row]) -> None:
    if rows:
        with (spec / table).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
            writer.writeheader()
            writer.writerows(rows)


def _spec(
    root: Path,
    meta: list[Row],
    terms: list[Row],
    refs: list[Row] | None = None,
    pgs: list[Row] | None = None,
    resolution: list[Row] | None = None,
) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_bytes(
        (ROOT / "reference_examples/pleiotropy_tradeoff/module_spec.yaml").read_bytes()
    )
    for name, rows in (
        ("meta", meta),
        ("model_terms", terms),
        ("score_references", refs),
        ("pgs", pgs),
        ("resolution", resolution),
    ):
        _write(spec, name + ".csv", rows or [])
    return spec


@pytest.mark.parametrize("link", ["identity", "multinomial_logit"])
def test_authored_rows_and_identities_round_trip(tmp_path: Path, link: str) -> None:
    meta, terms = _irisplex() if link == "multinomial_logit" else ([IDENTITY], [{**TERM, "gene": "HERC2"}])
    refs = (
        []
        if link != "identity"
        else [
            SD,
            MEAN,
            *[
                {**MEAN, "statistic": "quantile", "level": level, "value": level}
                for level in ("0.9", "0.1", "0.5")
            ],
        ]
    )
    spec = _spec(tmp_path, meta, terms, refs, resolution=[PLACEMENT])
    out = tmp_path / "out"
    first = compile_module(spec, out)
    assert first.success and first.manifest, first.errors
    assert first.manifest.artifact.digest == compile_module(spec, tmp_path / "twice").manifest.artifact.digest
    frame = pl.read_parquet(out / "model_terms.parquet")
    assert frame["coefficient"].to_list() == [float(t["coefficient"]) for t in terms]
    assert frame.schema["coefficient"] == frame.schema["effect_allele_frequency"] == pl.Float64
    assert frame["variant_key"].to_list() == [t.get("rsid") for t in terms]
    assert {"vrs_id", "vrs_spec"} <= set(frame.columns)
    placed = frame.filter(pl.col("rsid") == LOCI[0])
    assert set(placed.select("chrom", "start", "ref", "alts", "effect_allele").iter_rows()) == {
        (PLACEMENT["chrom"], int(PLACEMENT["start"]), PLACEMENT["ref"], None, TERM["effect_allele"])
    }
    counts = [
        sum(link == "identity" or t.get("phenotype", "").lower() == row["phenotype"] for t in terms)
        for row in meta
    ]
    assert [(s.row, s.matches) for s in first.manifest.meta_selectors] == list(enumerate(counts))
    assert pl.read_parquet(out / "meta.parquet")["match_count"].to_list() == counts
    assert pl.read_parquet(out / "meta_resolved.parquet").is_empty()
    assert "meta_selector_matches_nothing" not in first.warnings_summary
    assert first.manifest.compilation.positional_rows == sum("rsid" in t for t in terms)
    assert first.manifest.compilation.positional_rows_placed == placed.height
    assert set(first.manifest.stats.genes) == {t["gene"] for t in terms if "gene" in t}
    back = reverse_module(out, tmp_path / "back")
    for name, model, rows in (
        ("model_terms", ModelTermRow, terms),
        ("meta", MetaRow, meta),
        ("score_references", ScoreReferenceRow, refs),
    ):
        if rows:
            with (back / (name + ".csv")).open() as stream:
                reader = csv.DictReader(stream)
                assert reader.fieldnames == list(authored_field_names(model))
                assert [model.model_validate({k: v for k, v in row.items() if v}) for row in reader] == [
                    model.model_validate({k: v for k, v in row.items() if v}) for row in rows
                ]
    second = compile_module(back, tmp_path / "again")
    assert second.success and second.manifest, second.errors
    assert second.manifest.content_signature == first.manifest.content_signature
    assert second.manifest.artifact.digest == first.manifest.artifact.digest


def test_identity_start_round_trip(tmp_path: Path) -> None:
    # Slavney shape only. These five loci, weights and frequencies are made up.
    loci = [
        {
            **TERM,
            "chrom": "1",
            "start": str(i),
            "ref": "G",
            "alts": "A",
            "rsid": "",
            "effect_allele_frequency": str(i / 10),
        }
        for i in range(1, 6)
    ]
    terms = [*loci[:2], START, *loci[2:]]
    spec = _spec(tmp_path, [{**IDENTITY, "training_ancestry": "EUR"}], terms, [MEAN, SD])
    out = tmp_path / "out"
    first = compile_module(spec, out)
    assert first.success and first.manifest, first.errors
    assert first.manifest.compilation.positional_rows == len(loci)
    values = [(float(t["effect_allele_frequency"]), float(t["coefficient"])) for t in loci]
    mean, sd = pl.read_parquet(out / "analytic_score_references.parquet").select("mean", "sd").row(0)
    assert mean == pytest.approx(float(START["coefficient"]) + sum(2 * p * w for p, w in values))
    assert sd == pytest.approx(sum(2 * p * (1 - p) * w**2 for p, w in values) ** 0.5)
    assert dict(pl.read_parquet(out / "score_references.parquet").select("statistic", "value").rows()) == {
        r["statistic"]: float(r["value"]) for r in (MEAN, SD)
    }
    back = reverse_module(out, tmp_path / "back")
    with (back / "model_terms.csv").open() as stream:
        assert [
            ModelTermRow.model_validate({k: v for k, v in row.items() if v}) for row in csv.DictReader(stream)
        ] == [ModelTermRow.model_validate({k: v for k, v in row.items() if v}) for row in terms]
    again = compile_module(back, tmp_path / "again")
    assert again.success and again.manifest, again.errors
    assert again.manifest.content_signature == first.manifest.content_signature
    assert again.manifest.artifact.digest == first.manifest.artifact.digest


@pytest.mark.parametrize(
    ("terms", "code", "fragment"),
    [
        ([START], "score_equation_incomplete", "at least one locus term"),
        ([START, TERM, {**START, "coefficient": "2"}], "duplicate_row_key", "duplicate row for key"),
        ([TERM, {**START, "phenotype": "blue"}], "score_identity_term_extra_field", "cannot state phenotype"),
        ([TERM, {**START, "coefficient": "0"}], "score_term_zero_coefficient", "coefficient 0"),
    ],
)
def test_invalid_identity_start(tmp_path: Path, terms: list[Row], code: str, fragment: str) -> None:
    spec = _spec(tmp_path, [IDENTITY], terms)
    _refused(spec, fragment)
    assert validate_spec(spec).errors_summary == {code: 1}


def _refused(spec: Path, fragment: str, strict: bool = False) -> None:
    output = spec.parent / "out"
    validation = validate_spec(spec, strict=strict)
    compiled = compile_module(spec, output, strict=strict)
    assert not validation.valid and not compiled.success
    assert validation.errors == compiled.errors
    assert any(fragment in error for error in compiled.errors), compiled.errors
    assert not output.exists()


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("link", "identity"),
        ("trait_efo_id", "EFO:0004340"),
        ("sex", "male"),
        ("drug", "aspirin"),
        ("training_ancestry", "EUR"),
        ("weight_coverage_floor", "1"),
    ],
)
def test_model_facts_agree(tmp_path: Path, column: str, value: str) -> None:
    meta, terms = _irisplex()
    meta[-1][column] = value
    _refused(_spec(tmp_path, meta, terms), f"disagrees on {column}")


@pytest.mark.parametrize(
    ("defect", "fragment"),
    [
        ("no reference", "phenotype 'blue' versus 'BROWN'"),
        ("wrong versus", "versus"),
        ("two references", "reference class"),
        ("empty phenotype", "term phenotype"),
        ("reference term", "term phenotype"),
        ("unknown phenotype", "term phenotype"),
        ("missing constant", "exactly one constant"),
        ("no locus", "at least one locus"),
        ("two identity outcomes", "phenotype values: e.g. None; 'second'"),
        ("identity phenotype", "identity term cannot state phenotype"),
        ("unowned terms", "no outcome row"),
        ("orphan member", "has no terms"),
        ("local zero", "deletion only on a bound model"),
        ("colliding loci", "placed locus"),
    ],
)
def test_local_rules(tmp_path: Path, defect: str, fragment: str) -> None:
    meta, terms = _irisplex()
    if defect == "no reference":
        meta[-1]["versus"] = "blue"
    elif defect == "wrong versus":
        meta[0]["versus"] = "green"
    elif defect == "two references":
        meta[0]["versus"] = ""
    elif defect in ("empty phenotype", "reference term", "unknown phenotype"):
        terms[0]["phenotype"] = {
            "empty phenotype": "",
            "reference term": "brown",
            "unknown phenotype": "red",
        }[defect]
    elif defect == "missing constant":
        terms = terms[1:]
    elif defect == "no locus":
        terms = [t for t in terms if t["phenotype"] != "BLUE" or "covariate" in t]
    elif defect == "two identity outcomes":
        meta, terms = [IDENTITY, {**IDENTITY, "phenotype": "second"}], [TERM]
    elif defect == "identity phenotype":
        meta, terms = [IDENTITY], [{**TERM, "phenotype": "blue"}]
    elif defect == "unowned terms":
        meta = []
    elif defect == "orphan member":
        meta.append({"members": "model_terms[model=missing]", "link": "identity"})
    elif defect == "local zero":
        terms[0]["coefficient"] = "0"
    else:
        terms.append({**terms[1], "rsid": "", "chrom": PLACEMENT["chrom"], "start": PLACEMENT["start"]})
    _refused(_spec(tmp_path, meta, terms, resolution=[PLACEMENT]), fragment)


@pytest.mark.parametrize(
    ("refs", "fragment"),
    [
        ([MEAN], "mean and sd"),
        ([SD], "mean and sd"),
        ([MEAN, {**SD, "cohort": "other"}], "mean and sd"),
        (
            [
                {**MEAN, "statistic": "quantile", "level": "0.2"},
                {**MEAN, "statistic": "quantile", "level": "0.8", "value": "0"},
            ],
            "non-decreasing",
        ),
        ([{**MEAN, "model": "other"}, {**SD, "model": "other"}], "no outcome row"),
    ],
)
def test_reference_groups(tmp_path: Path, refs: list[Row], fragment: str) -> None:
    _refused(_spec(tmp_path, [IDENTITY], [TERM], refs), fragment)


def test_reference_on_a_bound_model_needs_no_outcome_row(tmp_path: Path) -> None:
    # D10: a model a pgs.csv row binds may carry a reference with no meta.csv row; the same rows
    # for a model nothing binds stay refused (test_reference_groups' last case).
    spec = _spec(tmp_path, [], [], [MEAN, SD], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    validation = validate_spec(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert validation.valid and compiled.success, (validation.errors, compiled.errors)
    assert (tmp_path / "out" / "score_references.parquet").exists()


def test_reference_for_softmax(tmp_path: Path) -> None:
    _refused(_spec(tmp_path, *_irisplex(), [MEAN, SD]), "requires link identity")


@pytest.mark.parametrize("chrom", ["X", "Y", "MT"])
def test_reference_ploidy_behind_resolution(tmp_path: Path, chrom: str) -> None:
    spec = _spec(
        tmp_path, [IDENTITY], [TERM], [MEAN, SD], resolution=[{**PLACEMENT, "chrom": chrom, "start": "10001"}]
    )
    assert validate_spec(spec, resolve_with_ensembl=False).valid
    _refused(spec, "sex and X dosage coding")


@pytest.mark.parametrize("column", ["effect_allele", "ref", "alts"])
def test_resolved_allele_ladder(tmp_path: Path, column: str) -> None:
    term = {
        **TERM,
        "chrom": PLACEMENT["chrom"],
        "start": PLACEMENT["start"],
        **{
            "effect_allele": {"effect_allele": "T"},
            "ref": {"ref": "C", "alts": "A"},
            "alts": {"ref": "A", "alts": "C"},
        }[column],
    }
    spec = _spec(tmp_path, [IDENTITY], [term], resolution=[PLACEMENT])
    validation = validate_spec(spec)
    assert validation.valid and any(
        f"{column} " in w and "resolved alleles" in w for w in validation.warnings
    )
    _refused(spec, f"{column} ", strict=True)


@pytest.mark.parametrize("strict", [False, True])
def test_strand_ambiguity(tmp_path: Path, strict: bool) -> None:
    terms = [{**TERM, "rsid": rsid, "ref": "A", "alts": "T"} for rsid in LOCI]
    terms[0].update(effect_allele_frequency="0")
    spec = _spec(tmp_path, [IDENTITY], terms)
    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert result.success, result.errors
    assert result.warnings_summary.get("model_term_strand_ambiguous") == 1
    (warning,) = (w for w in result.warnings if "strand-ambiguous" in w)
    assert f"{len(terms) - 1} strand-ambiguous" in warning
    assert LOCI[0] not in warning


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("model", "another"),
        ("training_ancestry", "EUR"),
        ("match_rate_floor", "0.5"),
        ("weight_coverage_floor", "0.5"),
        ("scoring_digest", "jdf1:" + "ab" * 32),
    ],
)
def test_pgs_agreement(tmp_path: Path, field: str, value: str) -> None:
    _refused(
        _spec(tmp_path, [], [], pgs=[PGS, {**PGS, "trait_efo_id": "EFO:0004340", field: value}]),
        f"disagrees on {field}",
    )


def test_binding_unique(tmp_path: Path) -> None:
    _refused(_spec(tmp_path, [], [], pgs=[PGS, {**PGS, "pgs_id": "PGS000136"}]), "multiple pgs_id")


@pytest.mark.parametrize(("field", "value"), [("training_ancestry", "EUR"), ("weight_coverage_floor", "0.6")])
def test_bound_outcome_inherits(tmp_path: Path, field: str, value: str) -> None:
    _refused(_spec(tmp_path, [{**IDENTITY, field: value}], [], pgs=[PGS]), f"takes {field} from pgs.csv")


@pytest.mark.parametrize("strict", [False, True])
def test_deprecation_and_bound_zero_matches(tmp_path: Path, strict: bool) -> None:
    pgs = [{**PGS, "match_rate_floor": "0.5", "weight_coverage_floor": "0.6"}]
    spec = _spec(tmp_path, [IDENTITY], [], pgs=pgs)
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert result.success, result.errors
    assert result.warnings_summary.get("meta_selector_matches_nothing") == 1
    assert result.warnings_summary.get("match_rate_floor_deprecated") == 1
    assert any("removed at 1.0" in w and "weight_coverage_floor applies" in w for w in result.warnings)
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert pl.read_csv(back / "pgs.csv").item(0, "match_rate_floor") == 0.5


def test_constants_alone_add_no_subject_or_joinability_finding(tmp_path: Path) -> None:
    term = {"model": "irisplex", "covariate": "constant", "coefficient": "1"}
    # A local multinomial equation permits a constant; a bound Catalog score is identity.
    meta = [
        {**IDENTITY, "link": "multinomial_logit", "phenotype": "blue", "versus": "brown"},
        {**IDENTITY, "link": "multinomial_logit", "phenotype": "brown"},
    ]
    terms = [{**t, "phenotype": "blue"} for t in (term, TERM)]
    spec = _spec(tmp_path, meta, terms, resolution=[PLACEMENT])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.manifest.compilation.positional_rows == sum("rsid" in t for t in terms)
    assert "positional_rows_unjoinable" not in result.warnings_summary
    subjects = module_subjects({"model_terms.csv": [ModelTermRow.model_validate(term)]})
    assert subjects.identities == subjects.positions == subjects.placed == frozenset()
    row = (
        pl.read_parquet(tmp_path / "out/model_terms.parquet")
        .filter(pl.col("covariate") == "constant")
        .row(0, named=True)
    )
    assert all(
        row[k] is None
        for k in ("chrom", "start", "ref", "alts", "variant_key", "vrs_id", "vrs_spec", "resolution_loci")
    )


def test_pre_binding_pleiotropic_score_keeps_its_legacy_floors(tmp_path: Path) -> None:
    old = {"pgs_id": PGS["pgs_id"], "training_ancestry": "EUR", "match_rate_floor": "0.8"}
    pgs = [old, {**old, "trait_efo_id": "EFO:0004340", "training_ancestry": "AFR", "match_rate_floor": "0.6"}]
    spec = _spec(tmp_path, [], [], pgs=pgs)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert result.success, result.errors
    (warning,) = (w for w in result.warnings if "removed at 1.0" in w)
    assert f"{len(pgs)} row" in warning and "weight_coverage_floor applies" not in warning


def test_decimal_spellings_are_one_value(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [IDENTITY], [TERM, {**TERM, "rsid": LOCI[1], "coefficient": "0.5"}])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert set(pl.read_parquet(tmp_path / "out/model_terms.parquet")["coefficient"]) == {
        float(TERM["coefficient"])
    }


def test_term_uses_effect_allele_to_choose_placement_and_membership_uses_union(tmp_path: Path) -> None:
    loci = [
        {**PLACEMENT, "locus_index": "0"},
        {**PLACEMENT, "start": "100", "locus_index": "1", "ref": "C", "alts": "T"},
    ]
    # The counted allele picks the first locus. Another authored alternate occurs only at the sibling.
    spec = _spec(tmp_path, [IDENTITY], [{**TERM, "ref": "G", "alts": "A,T"}], resolution=loci)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert result.success, result.errors
    assert pl.read_parquet(tmp_path / "out/model_terms.parquet").item(0, "start") == int(PLACEMENT["start"])


def test_ambiguity_from_resolution(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [IDENTITY], [TERM], resolution=[{**PLACEMENT, "ref": "T"}])
    assert (
        "model_term_strand_ambiguous" not in validate_spec(spec, resolve_with_ensembl=False).warnings_summary
    )
    assert validate_spec(spec).warnings_summary.get("model_term_strand_ambiguous") == 1


def test_score_references_alone_are_not_a_module(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], [MEAN, SD])
    assert not validate_spec(spec).valid
    assert not compile_module(spec, tmp_path / "out").success


def test_public_positional_fill_skips_constants() -> None:
    constant = ModelTermRow(model="irisplex", coefficient=1.0, covariate="constant")
    assert resolve_positional_rows([constant], {}) == PositionalFill()


def test_unplaced_term_withholds_position_checks(tmp_path: Path) -> None:
    loci = [
        {**PLACEMENT, "ref": "C", "alts": "T", "locus_index": str(i), "start": str(start)}
        for i, start in enumerate((100, 200))
    ]
    spec = _spec(tmp_path, [IDENTITY], [TERM], [MEAN, SD], resolution=loci)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert result.success, result.errors
    assert result.warnings_summary.get("positional_rows_unjoinable") == 1
    assert result.manifest.compilation.positional_rows_placed == 0


def test_term_vrs_columns_are_parallel_to_authored_alts(tmp_path: Path) -> None:
    allele_id = derive_vrs_allele_id(
        PLACEMENT["chrom"], int(PLACEMENT["start"]), PLACEMENT["ref"], PLACEMENT["alts"]
    )
    assert allele_id is not None
    locus = {**PLACEMENT, "vrs_id": allele_id, "vrs_spec": VRS_SPEC_VERSION}
    term = {**TERM, "ref": locus["ref"], "alts": locus["alts"]}
    spec = _spec(tmp_path, [IDENTITY], [term], resolution=[locus])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    frame = pl.read_parquet(tmp_path / "out/model_terms.parquet")
    assert frame.select("vrs_id", "vrs_spec").row(0) == (locus["vrs_id"], locus["vrs_spec"])


def test_bound_agreement_uses_canonical_handles_and_ancestry(tmp_path: Path) -> None:
    pgs = [
        {**PGS, "model": " IrisPlex ", "training_ancestry": "EUR;AFR;EUR", "weight_coverage_floor": "0.50"},
        {
            **PGS,
            "trait_efo_id": "EFO:0004340",
            "training_ancestry": "AFR;EUR",
            "weight_coverage_floor": "0.5",
        },
    ]
    spec = _spec(tmp_path, [IDENTITY], [{**TERM, "coefficient": "0"}], pgs=pgs)
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert [s.matches for s in result.manifest.meta_selectors] == [1]
    assert (
        not {"match_rate_floor_deprecated", "meta_selector_matches_nothing"} & result.warnings_summary.keys()
    )


def test_scored_outcomes_keep_ordinals_among_ordinary_statements(tmp_path: Path) -> None:
    meta, terms = _irisplex()
    ordinary = {"members": "allele_function[gene=HERC2]", "conclusion": "One allele"}
    spec = _spec(tmp_path, [meta[0], ordinary, *meta[1:]], terms)
    _write(spec, "allele_function.csv", [{"gene": "HERC2", "allele": "*1"}])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    frame = pl.read_parquet(tmp_path / "out/meta_resolved.parquet")
    assert frame["meta_rows"].to_list() == [[1]]
    assert pl.read_parquet(tmp_path / "out/meta.parquet")["members"].to_list() == [
        MEMBER,
        ordinary["members"],
        MEMBER,
        MEMBER,
    ]


def test_resolution_fact_shared_with_a_haplotype_keeps_the_term_digest(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [IDENTITY], [TERM], resolution=[PLACEMENT])
    _write(
        spec, "haplotypes.csv", [{"gene": "HERC2", "haplotype_name": "*1", "rsid": LOCI[0], "allele": "A"}]
    )
    out = tmp_path / "out"
    first = compile_module(spec, out)
    assert first.success, first.errors
    restored = reverse_module(out, tmp_path / "back")
    again = compile_module(restored, tmp_path / "again")
    assert again.success, again.errors
    assert first.manifest.artifact.digest == again.manifest.artifact.digest
    assert first.manifest.content_signature == again.manifest.content_signature


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("other_present", [False, True])
def test_bound_base_required_per_score(tmp_path: Path, strict: bool, other_present: bool) -> None:
    spec = _spec(tmp_path, [], [], pgs=[PGS])
    if other_present:
        _write(
            spec, CATALOG_CSV, [{**CATALOG_TERM, "pgs_id": "PGS000136", "source": "pgs_catalog:PGS000136"}]
        )
    _refused(spec, "the enricher's PGS terms pass", strict)


def test_unbound_catalog_terms_affect_only_artifact_identity(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], pgs=[{"pgs_id": PGS["pgs_id"]}])
    first = compile_module(spec, tmp_path / "before").manifest
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    result = compile_module(spec, tmp_path / "after")
    assert result.success and result.warnings_summary.get("derived_row_orphan") == 1
    assert any("no pgs.csv row binds" in w for w in result.warnings)
    assert first.content_signature == result.manifest.content_signature
    assert first.artifact.digest != result.manifest.artifact.digest


@pytest.mark.parametrize("altered", [True, False])
def test_bound_overlay_round_trip(tmp_path: Path, altered: bool) -> None:
    unplaced = {**CATALOG_TERM, "rsid": LOCI[1], "chrom": "", "start": ""}
    terms = [{**TERM, "effect_allele_frequency": CATALOG_TERM["effect_allele_frequency"]}]
    if altered:
        terms[0].update(effect_allele="G", coefficient="-0.2", effect_allele_frequency="0.3")
        terms.extend(
            [
                {**TERM, "rsid": LOCI[1], "coefficient": "0"},
                {**TERM, "rsid": LOCI[2], "effect_allele_frequency": "0.75"},
            ]
        )
    spec = _spec(
        tmp_path, [], terms, [MEAN, SD], pgs=[{**PGS, "training_ancestry": "EUR"}], resolution=[PLACEMENT]
    )
    (spec / "derived").mkdir()
    _write(spec / "derived", CATALOG_CSV, [CATALOG_TERM, unplaced])
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    block = result.manifest.scoring
    entry = block.bound_models[PGS["model"]]
    # A consumer sees the filled positions. A ref filled alone by resolution is not an
    # authored allele pair, so omit just that cell when validating the model rows.
    base = pl.read_parquet(out / "catalog_score_terms.parquet").select(*CatalogScoreTermRow.model_fields)
    edits = override_rows(pl.read_parquet(out / "model_terms.parquet").iter_rows(named=True))
    replay = effective_terms(
        [CatalogScoreTermRow.model_validate(r) for r in base.iter_rows(named=True)], edits
    )
    assert replay.effective_signature == entry.effective_signature
    assert replay.redundant == entry.redundant
    assert entry.pgs_id == PGS["pgs_id"] and entry.catalog_identical is (not altered)
    assert (entry.redundant, entry.alteration) == ((0, len(terms)) if altered else (len(terms), 0))
    assert sum("authored override(s)" in w for w in result.warnings) == 1
    assert any(entry.scoring_digest in w and "pin this value" in w for w in result.warnings)
    assert any("published reference(s) withheld" in w for w in result.warnings) is altered
    assert pl.read_parquet(out / "score_references.parquet").is_empty() == altered
    effective = [terms[0], terms[-1]] if altered else [CATALOG_TERM, unplaced]
    values = [(float(r["effect_allele_frequency"]), float(r["coefficient"])) for r in effective]
    analytic = pl.read_parquet(out / "analytic_score_references.parquet").row(0, named=True)
    assert (analytic["model"], analytic["ancestry"], analytic["basis"]) == (
        TERM["model"],
        "EUR",
        "analytic_hwe",
    )
    assert analytic["mean"] == pytest.approx(sum(2 * p * w for p, w in values))
    assert analytic["sd"] == pytest.approx(sum(2 * p * (1 - p) * w * w for p, w in values) ** 0.5)
    assert block.analytic_models == 1
    back = reverse_module(out, tmp_path / "back")
    assert not (back / "analytic_score_references.csv").exists()
    assert set(pl.read_csv(back / "score_references.csv")["statistic"]) == {
        MEAN["statistic"],
        SD["statistic"],
    }
    second = compile_module(back, tmp_path / "again")
    assert second.success, second.errors
    assert second.manifest.scoring == block
    assert second.manifest.content_signature == result.manifest.content_signature
    assert second.manifest.artifact.digest == result.manifest.artifact.digest


def test_score_digest_ladder(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    computed = (
        compile_module(spec, tmp_path / "before").manifest.scoring.bound_models[PGS["model"]].scoring_digest
    )
    _write(spec, "pgs.csv", [{**PGS, "scoring_digest": computed}])
    assert not any("scoring_digest" in w for w in validate_spec(spec, strict=True).warnings)
    wrong = "jdf1:" + "ab" * 32
    _write(spec, "pgs.csv", [{**PGS, "scoring_digest": wrong}])
    result = compile_module(spec, tmp_path / "loose")
    assert result.success and any(computed in w and wrong in w for w in result.warnings)
    _refused(spec, computed, strict=True)


@pytest.mark.parametrize(
    ("ancestry", "frequency", "eligible"),
    [
        ("EUR", "0", True),
        ("", "0.25", False),
        ("multi", "0.25", False),
        ("EUR,AFR", "0.25", False),
        ("EUR", "", False),
    ],
)
def test_local_analytic_preconditions(tmp_path: Path, ancestry: str, frequency: str, eligible: bool) -> None:
    spec = _spec(
        tmp_path,
        [{**IDENTITY, "training_ancestry": ancestry}],
        [{**TERM, "effect_allele_frequency": frequency}],
    )
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert result.manifest.scoring.analytic_models == int(eligible)
    assert (out / "analytic_score_references.parquet").exists() == eligible


@pytest.mark.parametrize(
    ("defect", "fragment"),
    [
        ("build", "source_build"),
        ("repeated base", "repeated locus"),
        ("repeated override", "repeated locus"),
        ("phenotype", "a Catalog-bound score"),
        ("covariate", "a Catalog-bound score"),
        ("nonidentity", "identity"),
    ],
)
def test_bound_term_integrity(tmp_path: Path, defect: str, fragment: str) -> None:
    base = [dict(CATALOG_TERM)]
    terms = [dict(TERM)]
    meta = []
    if defect == "build":
        base[0]["source_build"] = "GRCh37"
    elif defect == "repeated base":
        base.append({**CATALOG_TERM, "rsid": LOCI[1]})
    elif defect == "repeated override":
        terms.append({**TERM, "chrom": PLACEMENT["chrom"], "start": PLACEMENT["start"], "effect_allele": "G"})
    elif defect == "phenotype":
        terms[0]["phenotype"] = "blue"
    elif defect == "covariate":
        terms = [{"model": TERM["model"], "covariate": "constant", "coefficient": "1"}]
    else:
        meta, _ = _irisplex()
    spec = _spec(tmp_path, meta, terms, pgs=[PGS], resolution=[PLACEMENT])
    _write(spec, CATALOG_CSV, base)
    _refused(spec, fragment)


def test_reusing_output_drops_removed_catalog_base(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], pgs=[{"pgs_id": PGS["pgs_id"]}])
    out = tmp_path / "out"
    plain = compile_module(spec, out).manifest
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    enriched = compile_module(spec, out).manifest
    assert enriched.content_signature == plain.content_signature
    assert enriched.artifact.digest != plain.artifact.digest
    (spec / CATALOG_CSV).unlink()
    again = compile_module(spec, out).manifest
    assert again.artifact.digest == plain.artifact.digest
    assert not (reverse_module(out, tmp_path / "back") / CATALOG_CSV).exists()


@pytest.mark.parametrize("start", [None, START])
def test_hwe_mean_handles_cancellation_at_double_limit(tmp_path: Path, start: Row | None) -> None:
    weights = ["1e308", "1e308", "-1e308", "-1e308"]
    terms = [
        {**TERM, "rsid": rsid, "coefficient": weight, "effect_allele_frequency": "1"}
        for rsid, weight in zip(LOCI[: len(weights)], weights, strict=True)
    ]
    if start is not None:
        terms.append(start)
    spec = _spec(tmp_path, [{**IDENTITY, "training_ancestry": "EUR"}], terms)
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    expected = float(start["coefficient"]) if start is not None else 0
    assert pl.read_parquet(out / "analytic_score_references.parquet").select("mean", "sd").row(0) == (
        expected,
        0,
    )


def test_effective_signature_matches_independent_materialization(tmp_path: Path) -> None:
    # The override names the allele through its position only. Keep the base rsID on the
    # replacement and retain a separate zero-weight Catalog term in the effective inventory.
    changed = {
        **TERM,
        "rsid": "",
        "chrom": PLACEMENT["chrom"],
        "start": PLACEMENT["start"],
        "effect_allele": "G",
        "coefficient": "-0.25",
        "effect_allele_frequency": "0.375",
    }
    zero = {**CATALOG_TERM, "rsid": LOCI[1], "chrom": "", "start": "", "coefficient": "0"}
    spec = _spec(tmp_path, [], [changed], pgs=[PGS])
    _write(spec, CATALOG_CSV, [zero, CATALOG_TERM])
    first = compile_module(spec, tmp_path / "edited")
    assert first.success, first.errors
    edit = first.manifest.scoring.bound_models[PGS["model"]]
    (spec / "model_terms.csv").unlink()
    corrected = {
        **CATALOG_TERM,
        "effect_allele": "g",
        "other_allele": "a",
        "coefficient": "-0.250",
        "effect_allele_frequency": "0.3750",
    }
    _write(spec, CATALOG_CSV, [corrected, zero])
    fresh = compile_module(spec, tmp_path / "independent").manifest.scoring.bound_models[PGS["model"]]
    assert fresh.catalog_identical and not edit.catalog_identical
    assert fresh.scoring_digest != edit.scoring_digest
    assert fresh.effective_signature == edit.effective_signature
    _write(spec, CATALOG_CSV, [corrected])
    fewer = compile_module(spec, tmp_path / "fewer").manifest.scoring.bound_models[PGS["model"]]
    assert fewer.effective_signature != fresh.effective_signature


@pytest.mark.parametrize("strict", [False, True])
def test_withholding_is_per_model_and_reverses_interleaved_statistics(tmp_path: Path, strict: bool) -> None:
    second = {"model": "second", "pgs_id": "PGS000136"}
    refs = [MEAN, {**MEAN, "model": "second"}, SD, {**SD, "model": "second"}]
    spec = _spec(tmp_path, [], [{**TERM, "coefficient": "-1"}], refs, pgs=[PGS, second])
    _write(
        spec,
        CATALOG_CSV,
        [
            CATALOG_TERM,
            {**CATALOG_TERM, "pgs_id": second["pgs_id"], "source": "pgs_catalog:" + second["pgs_id"]},
        ],
    )
    out = tmp_path / "out"
    validation = validate_spec(spec, strict=strict)
    result = compile_module(spec, out, strict=strict)
    assert result.success and validation.valid
    (finding,) = (w for w in result.warnings if "published reference(s) withheld" in w)
    assert PGS["model"] in finding and finding in validation.warnings
    assert set(
        pl.read_parquet(out / "score_references.parquet").select("model", "statistic").iter_rows()
    ) == {(r["model"], r["statistic"]) for r in refs if r["model"] == second["model"]}
    back = reverse_module(out, tmp_path / "back")
    assert pl.read_csv(back / "score_references.csv").select("model", "statistic").rows() == [
        (r["model"], r["statistic"]) for r in refs
    ]

    (spec / "score_references.csv").unlink()
    rebuilt = compile_module(spec, out, strict=strict)
    assert rebuilt.success, rebuilt.errors
    for name in ("score_references.parquet", "authored_score_references.parquet"):
        assert not (out / name).exists()
    assert not (reverse_module(out, tmp_path / "without-reference") / "score_references.csv").exists()


def test_catalog_terms_reach_licensing(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    licence = {"layer": "annotation", "source": "pgs_catalog:PGS000136", "commercial_use": "true"}
    _write(spec, "licensing.csv", [licence])
    checked = validate_spec(spec)
    assert any(CATALOG_TERM["source"] in w and "their terms are unrecorded" in w for w in checked.warnings)
    _write(spec, "licensing.csv", [{**licence, "source": CATALOG_TERM["source"], "commercial_use": "false"}])
    _refused(spec, "non-commercial declaration")


def test_distinct_allele_sets_at_an_indel_are_distinct_effective_terms(tmp_path: Path) -> None:
    base = {**CATALOG_TERM, "effect_allele": "AT", "other_allele": ""}
    edit = {
        **TERM,
        "chrom": PLACEMENT["chrom"],
        "start": PLACEMENT["start"],
        "ref": "A",
        "alts": "AT,AG",
        "effect_allele": "AT",
        "effect_allele_frequency": CATALOG_TERM["effect_allele_frequency"],
    }
    spec = _spec(tmp_path, [], [edit], pgs=[PGS])
    _write(spec, CATALOG_CSV, [base])
    first = compile_module(spec, tmp_path / "out").manifest.scoring.bound_models[PGS["model"]]
    assert not first.catalog_identical
    _write(spec, "model_terms.csv", [{**edit, "alts": "ag,at"}])
    respelled = compile_module(spec, tmp_path / "respelled").manifest.scoring.bound_models[PGS["model"]]
    assert respelled == first
    _write(spec, "model_terms.csv", [{**edit, "alts": "AT,AC"}])
    second = compile_module(spec, tmp_path / "changed").manifest.scoring.bound_models[PGS["model"]]
    assert second.effective_signature != first.effective_signature


def test_one_unplaced_name_cannot_count_twice_in_hwe(tmp_path: Path) -> None:
    term = {**TERM, "effect_allele_frequency": "0.5"}
    spec = _spec(
        tmp_path,
        [{**IDENTITY, "training_ancestry": "EUR"}],
        [term, {**term, "effect_allele": "G", "chrom": PLACEMENT["chrom"], "start": PLACEMENT["start"]}],
    )
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.manifest.scoring.analytic_models == 0


def test_reusing_output_reverses_only_current_bindings_and_edits(tmp_path: Path) -> None:
    meta = [{**IDENTITY, "members": "model_terms[model=local]"}]
    local = {**TERM, "model": "local"}
    spec = _spec(tmp_path, [], [{**TERM, "coefficient": "-1"}], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    out = tmp_path / "out"
    first = compile_module(spec, out)
    assert first.success, first.errors
    # With just the Catalog binding left there are no authored terms to reverse.
    (spec / "model_terms.csv").unlink()
    unedited = compile_module(spec, out)
    assert unedited.success, unedited.errors
    assert not (out / "model_terms.parquet").exists()
    # With just the local model left there is no Catalog binding to reverse.
    _write(spec, "model_terms.csv", [local])
    _write(spec, "meta.csv", meta)
    (spec / "pgs.csv").unlink()
    (spec / CATALOG_CSV).unlink()
    unbound = compile_module(spec, out)
    assert unbound.success, unbound.errors
    assert not (reverse_module(out, tmp_path / "back") / "pgs.csv").exists()


def test_bound_published_reference_checks_the_effective_loci(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], [MEAN, SD], pgs=[PGS])
    _write(spec, CATALOG_CSV, [{**CATALOG_TERM, "chrom": "X"}])
    _refused(spec, "sex and X dosage coding")
    _write(spec, "model_terms.csv", [{**TERM, "coefficient": "0"}])
    altered = compile_module(spec, tmp_path / "altered", strict=True)
    assert altered.success, altered.errors
    assert any("published reference(s) withheld" in w for w in altered.warnings)


@pytest.mark.parametrize("weights,frequency", [(["1e308"], "1"), (["1.7e308", "-1.7e308", "1.7e308"], "0.5")])
def test_unrepresentable_analytic_reference_is_withheld(
    tmp_path: Path, weights: list[str], frequency: str
) -> None:
    terms = [
        {**TERM, "rsid": rsid, "coefficient": weight, "effect_allele_frequency": frequency}
        for rsid, weight in zip(LOCI[: len(weights)], weights, strict=True)
    ]
    spec = _spec(tmp_path, [{**IDENTITY, "training_ancestry": "EUR"}], terms)
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.manifest.scoring.analytic_models == 0
    assert not (tmp_path / "out" / "analytic_score_references.parquet").exists()


def test_restating_a_catalog_term_without_its_frequency_is_redundant(tmp_path: Path) -> None:
    """The frequency feeds no score, so leaving it out alters nothing a published calibration describes."""
    spec = _spec(
        tmp_path, [], [TERM], [MEAN, SD], pgs=[{**PGS, "training_ancestry": "EUR"}], resolution=[PLACEMENT]
    )
    (spec / "derived").mkdir()
    _write(spec / "derived", CATALOG_CSV, [CATALOG_TERM])
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    entry = result.manifest.scoring.bound_models[PGS["model"]]
    assert (entry.catalog_identical, entry.redundant, entry.alteration) == (True, 1, 0)
    assert not any("published reference(s) withheld" in w for w in result.warnings)
    assert not pl.read_parquet(out / "score_references.parquet").is_empty()


@pytest.mark.parametrize("edited", [False, True])
def test_two_catalog_alleles_round_trip(tmp_path: Path, edited: bool) -> None:
    g = {**CATALOG_TERM, "effect_allele": "G", "other_allele": "a"}
    terms = [{**TERM, "effect_allele": "g", "coefficient": "-0.25"}] if edited else []
    spec = _spec(tmp_path, [], terms, pgs=[{**PGS, "training_ancestry": "EUR"}])
    _write(spec, CATALOG_CSV, [CATALOG_TERM, g])
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert result.warnings_summary["multiple_counted_alleles_at_site"] == 1
    sites = {(row["chrom"], row["start"]) for row in [CATALOG_TERM, g]}
    assert any(
        PGS["pgs_id"] in w and f"{len(sites)} site(s) with multiple counted alleles" in w
        for w in result.warnings
    )
    assert not (out / "analytic_score_references.parquet").exists()
    again = compile_module(reverse_module(out, tmp_path / "back"), tmp_path / "again")
    assert again.success, again.errors
    assert result.manifest.artifact.digest == again.manifest.artifact.digest
    assert result.manifest.content_signature == again.manifest.content_signature
    if edited:
        (spec / "model_terms.csv").unlink()
        _write(
            spec,
            CATALOG_CSV,
            [CATALOG_TERM, {**g, "coefficient": terms[0]["coefficient"], "effect_allele_frequency": ""}],
        )
        equivalent = compile_module(spec, tmp_path / "independent")
        assert equivalent.success, equivalent.errors
        assert (
            equivalent.manifest.scoring.bound_models[PGS["model"]].effective_signature
            == result.manifest.scoring.bound_models[PGS["model"]].effective_signature
        )


def test_override_must_choose_a_base_allele_at_a_shared_site(tmp_path: Path) -> None:
    g = {**CATALOG_TERM, "effect_allele": "G", "other_allele": "A"}
    spec = _spec(tmp_path, [], [{**TERM, "effect_allele": "c"}], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM, g])
    _refused(spec, f"{g['chrom']}:{g['start']} has 2 base effect alleles: e.g. A; G")


def test_catalog_reporting_facts_in_parquet_and_outside_score_signatures(tmp_path: Path) -> None:
    spec = _spec(tmp_path, [], [], pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    plain = compile_module(spec, tmp_path / "plain").manifest.scoring
    _write(spec, CATALOG_CSV, [{**CATALOG_TERM, "weight_type": "NR", "hm_match_pos": "False"}])
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert result.manifest.scoring.bound_models == plain.bound_models
    assert result.manifest.scoring.catalog_terms_signature != plain.catalog_terms_signature
    assert pl.read_parquet(out / "catalog_score_terms.parquet").select("weight_type", "hm_match_pos").row(
        0
    ) == ("NR", False)
    again = compile_module(reverse_module(out, tmp_path / "back"), tmp_path / "again")
    assert again.success and again.manifest.artifact.digest == result.manifest.artifact.digest


def test_deleting_one_counted_allele_restores_the_analytic_reference(tmp_path: Path) -> None:
    g = {**CATALOG_TERM, "effect_allele": "G", "other_allele": "A"}
    edit = {**TERM, "chrom": g["chrom"], "start": g["start"], "effect_allele": "g", "coefficient": "0"}
    spec = _spec(tmp_path, [], [edit], pgs=[{**PGS, "training_ancestry": "EUR"}])
    _write(spec, CATALOG_CSV, [CATALOG_TERM, g])
    out = tmp_path / "out"
    result = compile_module(spec, out)
    assert result.success, result.errors
    assert "multiple_counted_alleles_at_site" not in result.warnings_summary
    p = float(CATALOG_TERM["effect_allele_frequency"])
    w = float(CATALOG_TERM["coefficient"])
    assert pl.read_parquet(out / "analytic_score_references.parquet").select("mean", "sd").row(
        0
    ) == pytest.approx((2 * p * w, abs(w) * (2 * p * (1 - p)) ** 0.5))


def test_bound_score_can_add_two_counted_alleles_at_a_new_site(tmp_path: Path) -> None:
    new = {**TERM, "rsid": LOCI[1], "chrom": "15", "start": "28356859"}
    terms = [new, {**new, "effect_allele": "G", "coefficient": "-0.25"}]
    spec = _spec(tmp_path, [], terms, pgs=[PGS])
    _write(spec, CATALOG_CSV, [CATALOG_TERM])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.manifest.scoring.bound_models[PGS["model"]].alteration == len(terms)
    assert "multiple_counted_alleles_at_site" in result.warnings_summary


# RM653. All AUC figures here are made up, including those for the IrisPlex classes.
_AUC = {"model": TERM["model"], "statistic": "auc", "value": "0.71"}


@pytest.mark.parametrize("altered", [False, True])
def test_auc_round_trip_and_withholding(tmp_path: Path, altered: bool) -> None:
    meta, terms = _irisplex()
    classes = [
        {**_AUC, "ancestry": "multi", "phenotype": row["phenotype"].upper(), "value": str(i / 10)}
        for i, row in enumerate(reversed(meta), 1)
    ]
    identity = {**_AUC, "model": "other"}
    refs = [classes[0], identity, *classes[1:]]
    if altered:
        pgs = [{**PGS, "model": "other"}]
        terms.append({**TERM, "model": "other", "coefficient": "-1"})
    else:
        pgs = []
        meta.append({"members": "model_terms[model=other]", "link": "identity"})
        terms.append({**TERM, "model": "other"})
    spec = _spec(tmp_path, meta, terms, refs, pgs=pgs)
    if altered:
        _write(spec, CATALOG_CSV, [CATALOG_TERM])
    out = tmp_path / "out"
    check = validate_spec(spec)
    assert check.valid, check.errors
    first = compile_module(spec, out)
    assert first.success and first.manifest, first.errors
    assert ("altered_score_reference_withheld" in first.warnings_summary) is altered

    def claims(rows: list[Row]) -> list[tuple[str, str | None, float]]:
        return [(r["model"], r.get("phenotype"), float(r["value"])) for r in rows]

    columns = ("model", "phenotype", "value")
    usable = pl.read_parquet(out / "score_references.parquet")
    assert usable.select(columns).rows() == claims(classes if altered else refs)
    if altered:
        authored = pl.read_parquet(out / "authored_score_references.parquet")
        assert authored.select(columns).rows() == claims(refs)
    back = reverse_module(out, tmp_path / "back")
    assert pl.read_csv(back / "score_references.csv").select(columns).rows() == claims(refs)
    second = compile_module(back, tmp_path / "again")
    assert second.success and second.manifest, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest


@pytest.mark.parametrize("phenotype", ["", "other"])
def test_auc_needs_a_class_of_this_model(tmp_path: Path, phenotype: str) -> None:
    spec = _spec(tmp_path, *_irisplex(), [{**_AUC, "phenotype": phenotype}])
    _refused(spec, "auc needs a phenotype declared for this model")


@pytest.mark.parametrize("bound", [False, True])
def test_identity_auc_names_no_class(tmp_path: Path, bound: bool) -> None:
    refs = [{**_AUC, "phenotype": "blue"}]
    if bound:
        spec = _spec(tmp_path, [], [], refs, pgs=[PGS])
        _write(spec, CATALOG_CSV, [CATALOG_TERM])
    else:
        spec = _spec(tmp_path, [IDENTITY], [TERM], refs)
    _refused(spec, "identity auc cannot state phenotype")


def test_auc_class_spellings_are_one_key(tmp_path: Path) -> None:
    meta, terms = _irisplex()
    meta[-1]["phenotype"] = "dark brown"
    for row in meta[:-1]:
        row["versus"] = "dark brown"
    refs = [{**_AUC, "phenotype": name} for name in ("dark brown", "DARK  Brown")]
    _refused(_spec(tmp_path, meta, terms, refs), "duplicate row for key")


@pytest.mark.parametrize("chrom", ["X", "Y", "MT"])
@pytest.mark.parametrize("bound", [False, True])
def test_only_a_distribution_needs_autosomal_terms(tmp_path: Path, chrom: str, bound: bool) -> None:
    if bound:
        spec = _spec(tmp_path, [], [], [_AUC], pgs=[PGS])
        _write(spec, CATALOG_CSV, [{**CATALOG_TERM, "chrom": chrom, "start": "10001"}])
    else:
        placement = {**PLACEMENT, "chrom": chrom, "start": "10001"}
        spec = _spec(tmp_path, [IDENTITY], [TERM], [_AUC], resolution=[placement])
    result = compile_module(spec, tmp_path / "auc")
    assert result.success and validate_spec(spec).valid, result.errors
    _write(spec, "score_references.csv", [_AUC, MEAN, SD])
    _refused(spec, "sex and X dosage coding")


def test_auc_does_not_join_distribution_checks(tmp_path: Path) -> None:
    quantiles = [{**MEAN, "statistic": "quantile", "level": level} for level in ("0.1", "0.9")]
    spec = _spec(tmp_path, [IDENTITY], [TERM], [MEAN, SD, _AUC, *quantiles])
    result = compile_module(spec, tmp_path / "valid")
    assert result.success, result.errors
    _write(spec, "score_references.csv", [_AUC, MEAN])
    _refused(spec, "mean and sd must occur together")
    _write(spec, "score_references.csv", [quantiles[0], _AUC, {**quantiles[1], "value": "0"}])
    _refused(spec, "quantile value must be non-decreasing")
    _write(spec, "score_references.csv", [{**_AUC, "phenotype": "blue"}, *quantiles])
    meta, terms = _irisplex()
    _write(spec, "meta.csv", meta)
    _write(spec, "model_terms.csv", terms)
    _refused(spec, "requires link identity")


@pytest.mark.parametrize("stamp", [pl.Series([["ref", "alts"]]), pl.Series(["ref,alts"])])
def test_override_rows_refuses_an_unreadable_series(stamp: pl.Series) -> None:
    with pytest.raises(ValueError, match="row 0 has no authored_ident, so its authored alleles are unknown"):
        override_rows([{**TERM, **PLACEMENT, "authored_ident": stamp}])
