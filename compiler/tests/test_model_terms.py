"""Local model compilation (RM542 B). Exercise the public compiler entry points on authored CSVs."""

import csv
import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.subjects import module_subjects
from just_dna_compiler.resolution import PositionalFill, resolve_positional_rows
from just_dna_format.base import authored_field_names
from just_dna_format.meta import MetaRow
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.vrs import VRS_SPEC_VERSION, derive_vrs_allele_id

ROOT = Path(__file__).resolve().parents[2]
LOCI = ("rs12913832", "rs1800407", "rs12896399", "rs16891982", "rs1393350", "rs12203592")
MEMBER = "model_terms[model=irisplex]"
IDENTITY = {"members": MEMBER, "link": "identity"}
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


def test_existing_meta_artifact(tmp_path: Path) -> None:
    # Run the base compiler against the same input with this environment's Polars/Arrow toolchain.
    base = tmp_path / "base"
    archive = subprocess.check_output(["git", "archive", "37e53a52", "compiler/src", "schema/src"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        files.extractall(base, filter="data")
    spec = ROOT / "reference_examples/pleiotropy_tradeoff"
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(str(base / source / "src") for source in ("compiler", "schema")),
    }
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from pathlib import Path; import sys; "
            "from just_dna_compiler.compiler import compile_module; "
            "assert compile_module(Path(sys.argv[1]), Path(sys.argv[2])).success",
            str(spec),
            str(base / "out"),
        ],
        cwd=base,
        env=env,
        check=True,
    )
    expected = json.loads((base / "out/manifest.json").read_text())
    actual = compile_module(spec, tmp_path / "current").manifest
    assert actual.artifact.digest == expected["artifact"]["digest"]
    assert actual.content_signature == expected["content_signature"]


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
        ("identity constant", "identity term cannot state covariate"),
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
    elif defect == "identity constant":
        meta, terms = [IDENTITY], [{"model": "irisplex", "covariate": "constant", "coefficient": "1"}]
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
        ("scoring_digest", "v1:" + "ab" * 32),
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
    result = compile_module(spec, tmp_path / "out", strict=strict)
    assert result.success, result.errors
    assert result.warnings_summary.get("meta_selector_matches_nothing") == 1
    assert result.warnings_summary.get("match_rate_floor_deprecated") == 1
    assert any("removed at 1.0" in w and "weight_coverage_floor applies" in w for w in result.warnings)
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    assert pl.read_csv(back / "pgs.csv").item(0, "match_rate_floor") == 0.5


def test_constants_alone_add_no_subject_or_joinability_finding(tmp_path: Path) -> None:
    term = {"model": "irisplex", "covariate": "constant", "coefficient": "1"}
    spec = _spec(tmp_path, [IDENTITY], [term], pgs=[PGS], resolution=[PLACEMENT])
    result = compile_module(spec, tmp_path / "out")
    assert result.success, result.errors
    assert result.manifest.compilation.positional_rows == 0
    assert "positional_rows_unjoinable" not in result.warnings_summary
    subjects = module_subjects({"model_terms.csv": [ModelTermRow.model_validate(term)]})
    assert subjects.identities == subjects.positions == subjects.placed == frozenset()
    row = pl.read_parquet(tmp_path / "out/model_terms.parquet").row(0, named=True)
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
