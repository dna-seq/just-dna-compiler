"""RM674, round 2. Compare the actual fills, including duplicates and unplaced rows.

The oracle is the last shipped release, including its known longer-insertion misplacement.
There are no exceptions for these inputs. RM783's judged coordinate needs an authored
coordinate, and all these rows ask by rsID alone.
"""

import csv
import itertools
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple
from unittest.mock import patch
from zipfile import ZipFile

import just_dna_compiler
import just_dna_enricher
import just_dna_format
import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module
from just_dna_enricher.enrich import enrich
from just_dna_enricher.sequences import SequenceProxy
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

_ROOT = Path(__file__).resolve().parents[2]
_TAG = "v0.15.3"
_RSID = "rs746071566"
_START = 48037782
_A, _M, _L = "A", "AGGAGTC", "AGGAGTCGGAGTC"


class _Reference(SequenceProxy):
    """The reviewer's readable window around the NUDT15 repeat."""

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        window = "T" * 20 + _M + "CA" + "T" * 33
        offset = _START - 1 - 20
        return (
            window[start - offset : end - offset] if offset <= start <= end <= offset + len(window) else None
        )


class _Case(NamedTuple):
    variants: tuple[str, ...] = ()
    pharm: tuple[str, ...] = ()
    haplotypes: tuple[str, ...] = ()
    reference: bool = False


def _batches() -> dict[str, list[_Case]]:
    aa, am, al, mm, ml, ll = calls = tuple(
        "/".join(pair) for pair in itertools.combinations_with_replacement((_A, _M, _L), 2)
    )
    # Two similarly sized batches keep one archive and one interpreter startup per worker.
    pairs = list(itertools.permutations(calls, 2))
    return {
        "pairs-triples-positional": [_Case(pair) for pair in pairs]
        + [
            _Case(order)
            for triple in ((aa, am, mm), (aa, al, ll))
            for order in itertools.permutations(triple)
        ]
        + [_Case(haplotypes=order) for order in ((_M, _L), (_L, _M), (_A, _L, _M), (_M, _L, _A), (_L,))]
        + [
            _Case(variants, pharm=order)
            for order in ((am, al), (al, am), (al, ll), (mm, ml, ll))
            for variants in ((), (am,))
        ],
        "reference-pairs-and-haplotypes": [_Case(pair, reference=True) for pair in pairs]
        + [
            _Case(variants, haplotypes=(allele,))
            for variants in ((), (am,), (al,), (ll,), (ml,), (am, ml), (ml, am), (ml, ll))
            for allele in (_M, _L, _A)
        ],
    }


def _snapshots(root: Path) -> None:
    # The Ensembl slice has padded ALTs. The real reader trims these to M>A and A>M,L.
    for source, key in (("ensembl", "id"), ("clinvar", "rsid")):
        path = _ROOT / "assets" / "clinpgx_f508del" / f"{source}_mirrors.tsv"
        data = root / source / SNAPSHOT_DATA_DIRNAME
        data.mkdir(parents=True)
        rows = pl.read_csv(path, separator="\t", schema_overrides={"chrom": pl.String})
        rows.filter(pl.col(key) == _RSID).write_parquet(data / "loci.parquet")


def _write_spec(spec: Path, case: _Case) -> None:
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: nudt15\n  title: NUDT15\n  description: Mirrored indels\n"
        "  report_title: NUDT15\ngenome_build: GRCh38\nspecies: 9606\n"
    )
    if case.variants:
        (spec / "variants.csv").write_text(
            "rsid,genotype,state,conclusion,gene\n"
            + "".join(f"{_RSID},{g},risk,c {g},NUDT15\n" for g in case.variants)
        )
        (spec / "studies.csv").write_text(f"rsid,pmid\n{_RSID},30447069\n")
    if case.pharm:
        (spec / "pharm_variants.csv").write_text(
            "rsid,drug,genotype,conclusion,gene\n"
            + "".join(f"{_RSID},mercaptopurine,{g},c {g},NUDT15\n" for g in case.pharm)
        )
    if case.haplotypes:
        (spec / "haplotypes.csv").write_text(
            "haplotype_name,rsid,allele,gene\n"
            + "".join(f"*{i},{_RSID},{a},NUDT15\n" for i, a in enumerate(case.haplotypes, 2))
        )


def _outcome(root: Path, work: Path, case: _Case) -> dict[str, object]:
    spec = work / "spec"
    _write_spec(spec, case)
    # Leave out only the unrelated verification.json write on both sides. Its per-module
    # attestation dominates this sweep. Resolution and the compiler run in full.
    with patch("just_dna_enricher.enrich.orchestration.record_verification", return_value=None):
        enrich(
            spec,
            offline=True,
            download=False,
            verify_rsids=False,
            verify_clinsig=False,
            ensembl_cache=root / "ensembl",
            clinvar_cache=root / "clinvar",
            clinvar_gkm_cache=root / "absent",
            sequences=_Reference(offline=True) if case.reference else None,
        )
    with (spec / "resolution.csv").open(newline="") as stream:
        loci = [
            [row[key] for key in ("chrom", "start", "ref", "alts", "placement_verdict")]
            for row in csv.DictReader(stream)
        ]
    assert loci, case
    answer: dict[str, object] = {"resolution": loci}
    for strict in (True, False):
        mode = "strict" if strict else "best_effort"
        out = work / mode
        result = compile_module(spec, out, strict=strict)
        fills = {}
        if result.success:
            for table, calls, keys in (
                ("weights", case.variants, ["genotype"]),
                ("pharm_variants", case.pharm, ["genotype"]),
                ("haplotypes", case.haplotypes, ["haplotype_name", "allele"]),
            ):
                if calls:
                    rows = pl.read_parquet(out / f"{table}.parquet")
                    fills[table] = rows.select(*keys, "chrom", "start", "ref", "alts").to_dicts()
        answer[mode] = [result.success, result.errors_summary, result.warnings_summary, fills]
    return answer


@pytest.mark.parametrize("batch", _batches())
def test_mirrored_site_matches_release(batch: str, tmp_path: Path, release_tags: list[str]) -> None:
    if _TAG not in release_tags:
        pytest.skip(f"no full history with {_TAG} here; nothing to measure")
    roots = ("schema/src", "compiler/src", "enricher/src")
    archive = tmp_path / "sources.zip"
    subprocess.run(["git", "archive", "-o", archive, _TAG, *roots], cwd=_ROOT, check=True)
    with ZipFile(archive) as source:
        source.extractall(tmp_path)
    _snapshots(tmp_path)
    subprocess.run(
        [sys.executable, __file__, str(tmp_path), batch],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(str(tmp_path / root) for root in roots)},
        check=True,
    )
    expected = json.loads((tmp_path / "expected.json").read_text())
    for index, (case, previous) in enumerate(zip(_batches()[batch], expected, strict=True)):
        assert _outcome(tmp_path, tmp_path / "current" / str(index), case) == previous, case


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    # A fallback to the editable workspace would compare this checkout with itself.
    for package in (just_dna_format, just_dna_compiler, just_dna_enricher):
        assert Path(package.__file__).is_relative_to(directory), package.__file__
    outcomes = [
        _outcome(directory, directory / "previous" / str(i), case)
        for i, case in enumerate(_batches()[sys.argv[2]])
    ]
    (directory / "expected.json").write_text(json.dumps(outcomes))
