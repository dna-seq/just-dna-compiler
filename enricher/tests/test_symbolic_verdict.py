"""RM747: keep the judgement about the MSH2 deletion with the allele it judged."""

import csv
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher.enrich import enrich
from just_dna_format.resolution import authored_coordinate_key

# RM730's MSH2 fixture. Stand in for the deleted bases as in that test.
_RSID, _CHROM, _START, _REF, _ALT = "rs1667266283", "2", 47475521, "G", "<DEL:926>"


def _read(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as stream:
        (row,) = csv.DictReader(stream)
    return row


def _write(path: Path, row: dict[str, str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    directory = tmp_path / "spec"
    directory.mkdir()
    (directory / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
        "genome_build: GRCh38\nspecies: 9606\n",
        encoding="utf-8",
    )
    (directory / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene,effect_allele\n"
        f"{_RSID},{_CHROM},{_START},{_REF},{_ALT},{_ALT}/{_REF},risk,MSH2 deletion,MSH2,{_ALT}\n",
        encoding="utf-8",
    )
    (directory / "studies.csv").write_text(f"rsid,pmid\n{_RSID},16199547\n", encoding="utf-8")
    data = tmp_path / "ensembl" / "data"
    data.mkdir(parents=True)
    pl.DataFrame(
        [{"id": _RSID, "chrom": _CHROM, "start": _START, "ref": _REF + "C" * 926, "alt": _REF}]
    ).write_parquet(data / "variants.parquet")
    enrich(directory, offline=True, ensembl_cache=data.parent)
    return directory


def test_enrichment_binds_the_authored_alt(spec: Path) -> None:
    row = _read(spec / "resolution.csv")
    assert row["alts"] == _REF
    assert row["judged_coordinate"] == f"{_CHROM}:{_START}:{_REF}:{_ALT}"


def _assert_stale(spec: Path, tmp_path: Path) -> None:
    refused = compile_module(spec, tmp_path / "stale", strict=True)
    assert not refused.success
    assert "rsid_coordinate_disagrees" in refused.errors_summary
    assert any("enrich --rederive" in error for error in refused.errors), refused.errors


def test_strict_refuses_a_0_14_4_symbolic_verdict(spec: Path, tmp_path: Path) -> None:
    path = spec / "resolution.csv"
    row = _read(path)
    row["authored_event"] = "same_event"
    row["judged_coordinate"] = authored_coordinate_key(_CHROM, _START, _REF)
    _write(path, row)
    _assert_stale(spec, tmp_path)


def test_symbolic_verdict_survives_reverse_but_not_an_alt_edit(spec: Path, tmp_path: Path) -> None:
    path = spec / "resolution.csv"
    row = _read(path)
    # Supply RM730's verdict independently of the local judge. Keep the key exactly as enrich wrote it.
    row["authored_event"] = "same_event"
    _write(path, row)
    first = compile_module(spec, tmp_path / "first", strict=True)
    assert first.success, first.errors
    restored = tmp_path / "restored"
    reverse_module(tmp_path / "first", restored)
    assert _read(restored / "resolution.csv")["judged_coordinate"] == row["judged_coordinate"]
    assert _read(restored / "variants.csv")["alts"] == _ALT
    second = compile_module(restored, tmp_path / "second", strict=True)
    assert second.success, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest

    variant = _read(spec / "variants.csv")
    variant["alts"] = "<DEL:500>"
    _write(spec / "variants.csv", variant)
    _assert_stale(spec, tmp_path)

    enrich(spec, offline=True, ensembl_cache=tmp_path / "ensembl", rederive=True)
    fresh = _read(path)
    assert fresh["judged_coordinate"] == f"{_CHROM}:{_START}:{_REF}:{variant['alts']}"
    assert fresh["authored_event"] == "undecided"
    assert not compile_module(spec, tmp_path / "mismatch", strict=True).success
