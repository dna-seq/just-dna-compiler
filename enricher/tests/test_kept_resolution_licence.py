"""RM597. A hand placement can be the last row that still needs a source's terms."""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.manifest import sources_in_use
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.licensing import record_source_terms, sources_path
from just_dna_format.resolution import ResolutionRow

from enricher.tests.test_leftover_resolution_rows import _HAND, _add, _hfe, _read, _rows_of, _same_cells


@pytest.mark.parametrize(
    "credit",
    [
        {"authority": "gnomad"},
        {"placement_witness": "clinvar_gkm", "placement_verdict": "same_event"},
    ],
)
def test_a_full_rederive_keeps_only_the_licences_the_committed_rows_name(
    tmp_path: Path, credit: dict[str, str]
) -> None:
    spec = _hfe(tmp_path)
    resolution = spec / "resolution.csv"
    sources = sources_path(spec, error=EnrichmentError)
    source = credit["authority"] if "authority" in credit else credit["placement_witness"]
    if source == "clinvar_gkm":
        # Since RM652's online re-derive every example row names ClinVar-GKM as a second witness, so
        # the hand row would not be the last row needing its terms. Put the rows back to ClinVar alone.
        resolution.write_text(resolution.read_text().replace(",clinvar+clinvar_gkm,", ",clinvar,"))
    before, errors, _ = load_csv_rows(resolution, ResolutionRow, resolution.name)
    assert not errors
    assert source not in sources_in_use(before, {}), "the hand row must be the only one naming the source"
    (hand,) = _add(spec, _HAND | credit)
    # A genuinely unused licence beside the hand row's, so suppressing retirement cannot pass.
    record_source_terms(
        {source, "dbsnp"},
        "resolution",
        spec,
        error=EnrichmentError,
        datasets={source: "gnomad_r4"} if source == "gnomad" else None,
    )
    prior = [row for row in _read(sources) if row["layer"] == "resolution"]
    assert {source, "dbsnp"} <= {row["source"] for row in prior}
    licence = next(row for row in prior if row["source"] == source)

    result = enrich(spec, offline=True, rederive=True)
    (kept,) = _rows_of(spec, hand["variant_key"])
    assert _same_cells(hand, kept)
    assert hand["variant_key"] not in {row.variant_key for row in result.rows}
    assert source not in sources_in_use(result.rows, {})
    committed, errors, _ = load_csv_rows(resolution, ResolutionRow, resolution.name)
    assert not errors
    after = [row for row in _read(sources) if row["layer"] == "resolution"]
    assert {row["source"] for row in after} == sources_in_use(committed, {})
    assert licence in after

    first = resolution.read_bytes(), sources.read_bytes()
    enrich(spec, offline=True, rederive=True)
    assert (resolution.read_bytes(), sources.read_bytes()) == first
