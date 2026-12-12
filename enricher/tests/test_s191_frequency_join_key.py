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
    authored_by_rsid = {key for key, rsid in weights.select("variant_key", "rsid").iter_rows() if key == rsid}
    assert authored_by_rsid
    assert not authored_by_rsid & {key for key, *_ in alleles}


def test_the_descriptions_name_the_coordinate_join() -> None:
    for model in (FrequencyRow, ClinicalAssertionRow):
        description = model.model_fields["variant_key"].description or ""
        assert "post-expansion weights key" not in description
        assert "Not the weights key" in description
        assert "Join to weights on `chrom`" in description
