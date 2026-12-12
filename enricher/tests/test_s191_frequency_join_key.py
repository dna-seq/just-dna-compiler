"""S191: `FrequencyRow.variant_key` is the allele's own key, not the weights key, and the coordinate joins.

The field description used to say the key "matches the post-expansion weights key". On the HFE reference
example it matches 2 of 16 frequency alleles: a weights row authored by rsID keeps the rsID as its
`variant_key`, and only the rows the compiler keyed by coordinate (one member of an rsID expanded onto
several loci) agree. The description now names the coordinate as the join, and this test holds both
halves of that claim on the real compile and the real allele expansion the frequency pass runs. No
gnomAD call: the keys are the pass's own `_alleles_from_resolution` over the module's `resolution.csv`.
"""

from pathlib import Path

import polars as pl
from just_dna_compiler.compiler import compile_module, load_csv_rows
from just_dna_enricher.frequencies import _alleles_from_resolution
from just_dna_format.assertions import ClinicalAssertionRow
from just_dna_format.frequency import FrequencyRow
from just_dna_format.gwas import GwasEffectRow
from just_dna_format.resolution import ResolutionRow

_ROOT = Path(__file__).resolve().parents[2]
_HFE = _ROOT / "reference_examples" / "hfe_hemochromatosis"


def _frequency_alleles() -> list[tuple[str, str, int, str, str]]:
    path = _HFE / "resolution.csv"
    rows, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
    assert not errors
    alleles, off_build = _alleles_from_resolution(rows)
    assert not off_build
    return alleles


def test_the_coordinate_joins_every_allele_and_the_key_does_not(tmp_path: Path) -> None:
    compile_module(_HFE, tmp_path / "out", strict=True)
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet")
    weight_keys = set(weights["variant_key"].to_list())
    weight_coords = {
        (chrom, start, ref, alt)
        for chrom, start, ref, alts in weights.select("chrom", "start", "ref", "alts").iter_rows()
        for alt in alts or []
    }
    alleles = _frequency_alleles()
    assert alleles

    by_coordinate = [
        key for key, chrom, start, ref, alt in alleles if (chrom, start, ref, alt) in weight_coords
    ]
    by_key = [key for key, *_ in alleles if key in weight_keys]

    # The join the description names is total.
    assert len(by_coordinate) == len(alleles)
    # The join it used to name is not: an rsID-authored weights row keeps its rsID.
    assert len(by_key) < len(alleles)


def test_the_gwas_key_is_the_module_rows_and_rsid_joins_an_expanded_one(tmp_path: Path) -> None:
    """`GwasEffectRow.variant_key` is the module row's own key, not a coordinate-derived one.

    HFE's `gwas_effects.csv` keys every row by its rsID, and each is a weights key. The expanded rsID
    (rs773443949, two loci) has weights rows re-keyed by coordinate, so a GWAS row for it would match by
    `rsid` and not by key: the case the description sends to `rsid`.
    """
    compile_module(_HFE, tmp_path / "out", strict=True)
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet")
    weight_keys = set(weights["variant_key"].to_list())
    weight_rsids = set(weights["rsid"].drop_nulls().to_list())
    gwas = pl.read_csv(_HFE / "gwas_effects.csv", infer_schema=False)
    pairs = set(gwas.select("variant_key", "rsid").iter_rows())
    assert pairs
    assert all(key == rsid for key, rsid in pairs)
    assert all(key in weight_keys for key, _ in pairs)
    assert all(rsid in weight_rsids for _, rsid in pairs)

    expanded = weights.filter(pl.col("variant_key") != pl.col("rsid"))
    assert expanded.height
    assert set(expanded["rsid"].to_list()) <= weight_rsids
    assert not set(expanded["rsid"].to_list()) & weight_keys


def test_the_descriptions_name_the_coordinate_join() -> None:
    for model in (FrequencyRow, ClinicalAssertionRow):
        description = model.model_fields["variant_key"].description or ""
        assert "post-expansion weights key" not in description
        assert "Not the weights key" in description
        assert "Join to weights on `chrom`" in description
    gwas = GwasEffectRow.model_fields["variant_key"].description or ""
    assert "Coordinate-derived" not in gwas
    assert "`rsid` joins those" in gwas
