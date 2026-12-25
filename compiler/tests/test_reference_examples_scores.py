"""RM681: check the reader-visible differences that a successful round trip alone cannot prove."""

import json
from math import sqrt
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module

_ROOT = Path(__file__).resolve().parents[2]
_EXAMPLES = _ROOT / "reference_examples"


def test_bound_override_changes_the_score_but_preserves_the_catalog(tmp_path: Path) -> None:
    out = tmp_path / "edited"
    edited = compile_module(_EXAMPLES / "metaprs_cad_override", out, strict=True)
    assert edited.success and edited.manifest and edited.manifest.scoring, edited.errors

    original = tmp_path / "original"
    plain = compile_module(_EXAMPLES / "metaprs_cad", original, strict=True)
    assert plain.success and plain.manifest and plain.manifest.scoring, plain.errors
    ((model, after),) = edited.manifest.scoring.bound_models.items()
    before = plain.manifest.scoring.bound_models[model]
    assert before.catalog_identical is True and after.catalog_identical is False
    assert after.pgs_id == before.pgs_id
    assert after.scoring_digest == before.scoring_digest
    assert after.effective_signature != before.effective_signature

    base = pl.read_parquet(out / "catalog_score_terms.parquet")
    pristine = pl.read_parquet(original / "catalog_score_terms.parquet")
    assert base.drop("module").equals(pristine.drop("module"))
    edits = pl.read_parquet(out / "model_terms.parquet")
    assert after.alteration == edits.height and after.redundant == 0
    (edit,) = edits.iter_rows(named=True)
    assert edit["model"] == model
    # The supplement transcription and the Catalog count the same allele at different precision.
    supplement = pl.read_parquet(original / "model_terms.parquet")
    locus = pl.col("rsid") == "rs10757274"
    (catalog,) = base.filter(locus).iter_rows(named=True)
    (local,) = supplement.filter(locus).iter_rows(named=True)
    assert edit["rsid"] == catalog["rsid"]
    assert edit["effect_allele"] == catalog["effect_allele"] == local["effect_allele"]
    assert edit["coefficient"] == local["coefficient"] != catalog["coefficient"]


def test_score_references_describe_observed_alt_dosage(tmp_path: Path) -> None:
    out = tmp_path / "dosage"
    result = compile_module(_EXAMPLES / "rs334_dosage", out, strict=True)
    assert result.success, result.errors
    payload = _ROOT / "assets" / "gnomad_v4.1_variant_payload.json"
    variant = json.loads(payload.read_text(encoding="utf-8"))["data"]["sickle"]
    (term,) = pl.read_parquet(out / "model_terms.parquet").iter_rows(named=True)
    chrom, pos, ref, alt = variant["variant_id"].split("-")
    assert term["rsid"] in variant["rsids"]
    assert (term["chrom"], term["start"], term["ref"], term["effect_allele"]) == (chrom, int(pos), ref, alt)
    assert term["coefficient"] == 1

    joint = variant["joint"]
    assert joint["hemizygote_count"] == 0 and joint["an"] % 2 == 0
    n = joint["an"] // 2
    two = joint["homozygote_count"]
    one = joint["ac"] - 2 * two
    zero = n - one - two
    mean = (one + 2 * two) / n
    variance = (zero * mean**2 + one * (1 - mean) ** 2 + two * (2 - mean) ** 2) / n
    expected: dict[tuple[str, float | None], float] = {("mean", None): mean, ("sd", None): sqrt(variance)}
    for level in (0.5, 0.999):
        expected["quantile", level] = next(
            i for i, count in enumerate((zero, zero + one, n)) if count >= level * n
        )

    refs = pl.read_parquet(out / "score_references.parquet")
    assert set(refs.select("model", "cohort").iter_rows()) == {(term["model"], "gnomAD v4.1 joint")}
    assert refs.select("statistic", "level").rows() == list(expected)
    assert refs["value"].to_list() == pytest.approx(list(expected.values()))
