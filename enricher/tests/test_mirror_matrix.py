"""RM674/RM785. Keep every strict acceptance, place whole calls and reproduce both identities."""

import csv
import itertools
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple
from unittest.mock import patch
from zipfile import ZipFile

import just_dna_compiler
import just_dna_enricher
import just_dna_format
import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, content_signature, reverse_module
from just_dna_enricher.enrich import enrich
from just_dna_enricher.enrich.outcome import EnrichmentResult
from just_dna_enricher.sequences import SequenceProxy
from just_dna_enricher.verification import examples
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

_ROOT = Path(__file__).resolve().parents[2]
_TAG = "v0.15.3"
_RSID = "rs746071566"
_START = 48037782
_A, _M, _L = "A", "AGGAGTC", "AGGAGTCGGAGTC"


class _Reference(SequenceProxy):
    """The reviewer's readable window around the NUDT15 repeat."""

    flank = 20

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        window = "T" * self.flank + _M + "CA" + "T" * 33
        offset = _START - 1 - self.flank
        return (
            window[start - offset : end - offset] if offset <= start <= end <= offset + len(window) else None
        )


class _AlignmentReference(_Reference):
    flank = 2048  # Include the preceding window the placement comparison needs to decide.


class _Case(NamedTuple):
    variants: tuple[str, ...] = ()
    pharm: tuple[str, ...] = ()
    haplotypes: tuple[str, ...] = ()
    reference: bool = False

    @property
    def longer(self) -> bool:
        return any(_L in call.split("/") for call in (*self.variants, *self.pharm, *self.haplotypes))


def _batches() -> dict[str, list[_Case]]:
    aa, am, al, mm, ml, ll = calls = tuple(
        "/".join(pair) for pair in itertools.combinations_with_replacement((_A, _M, _L), 2)
    )
    # Keep one archive and one interpreter startup per batch.
    pairs = list(itertools.permutations(calls, 2))
    orders = pairs + [
        order for triple in ((aa, am, mm), (aa, al, ll)) for order in itertools.permutations(triple)
    ]
    batches = {
        "pairs-triples-positional": [_Case(order) for order in orders]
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
    batches["drug"] = [_Case(pharm=order) for order in orders]
    batches["junctions"] = [
        _Case(haplotypes=tuple(a for g in order for a in g.split("/"))) for order in orders
    ]
    batches["mixed"] = [_Case(order[:1], order[1:], tuple(order[-1].split("/"))) for order in orders]
    return batches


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


def _enrich(root: Path, spec: Path, *, reference: bool = False, selected: bool = False) -> EnrichmentResult:
    # Leave out only the unrelated verification.json write on both sides. Its per-module
    # attestation dominates this sweep. Resolution and the compiler run in full.
    with patch("just_dna_enricher.enrich.orchestration.record_verification", return_value=None):
        return enrich(
            spec,
            offline=True,
            download=False,
            verify_rsids=False,
            verify_clinsig=False,
            ensembl_cache=root / "ensembl",
            clinvar_cache=root / "clinvar",
            clinvar_gkm_cache=root / "absent",
            sequences=_Reference(offline=True) if reference else None,
            rederive_subjects=[_RSID] if selected else None,
        )


def _run_archive(root: Path, revision: str, batch: str) -> None:
    roots = ("schema/src", "compiler/src", "enricher/src")
    archive = root / "sources.zip"
    subprocess.run(["git", "archive", "-o", archive, revision, *roots], cwd=_ROOT, check=True)
    with ZipFile(archive) as source:
        source.extractall(root)
    subprocess.run(
        [sys.executable, __file__, str(root), batch],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(str(root / src) for src in roots)},
        check=True,
    )


def _check_fills(case: _Case, out: Path) -> None:
    # The three parquets store lists differently. Compare the actual calls, including
    # multiplicity, so neither a missing junction nor an extra expansion can pass.
    for table, calls, column in (
        ("weights", case.variants, "genotype"),
        ("pharm_variants", case.pharm, "genotype"),
        ("haplotypes", case.haplotypes, "allele"),
    ):
        if not calls:
            continue
        seen = []
        for row in pl.read_parquet(out / f"{table}.parquet").iter_rows(named=True):
            call = row[column]
            tokens = call if isinstance(call, list) else call.split("/")
            seen.append("/".join(tokens))
            assert (row["chrom"], row["start"]) == ("13", _START), table
            alts = row["alts"] if isinstance(row["alts"], list) else row["alts"].split(",")
            assert set(tokens) <= {row["ref"], *alts}, (table, tokens, row["ref"], alts)
            if case.longer:
                assert (row["ref"], set(alts)) == (_A, {_M, _L}), (table, tokens)
        assert sorted(seen) == sorted(calls), table


def _lap(spec: Path, work: Path, *, strict: bool) -> Path:
    out = work / "first"
    first = compile_module(spec, out, strict=strict)
    assert first.success and first.manifest, first.errors
    rev = reverse_module(out, work / "reverse")
    second = compile_module(rev, work / "second", strict=strict)
    assert second.success and second.manifest, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert content_signature(rev) == content_signature(spec)
    return out


@pytest.mark.parametrize("batch", _batches())
def test_mirrored_site_matches_release(batch: str, tmp_path: Path, release_tags: list[str]) -> None:
    _snapshots(tmp_path)
    if _TAG in release_tags:
        _run_archive(tmp_path, _TAG, batch)
    failures = []
    previous_passes: set[tuple[int, str]] = set()
    current_passes: set[tuple[int, str]] = set()
    for index, case in enumerate(_batches()[batch]):
        work = tmp_path / "current" / str(index)
        spec = work / "spec"
        _write_spec(spec, case)
        _enrich(tmp_path, spec, reference=case.reference)
        previous = tmp_path / "previous" / str(index)
        inputs = {"fresh": spec}
        if case.longer:
            with (spec / "resolution.csv").open(newline="") as stream:
                assert [(r["ref"], set(r["alts"].split(","))) for r in csv.DictReader(stream)] == [
                    (_A, {_M, _L})
                ], case
        if _TAG in release_tags:
            # Compile the shipped table as well, without re-enriching. The tag can have
            # recorded both directions where fresh enrichment now writes one.
            recorded = previous / "spec"
            if (recorded / "resolution.csv").read_bytes() != (spec / "resolution.csv").read_bytes():
                inputs["recorded"] = recorded
        for source, authored in inputs.items():
            for strict in (True, False):
                mode = "strict" if strict else "best_effort"
                if (previous / mode / "manifest.json").exists():
                    previous_passes.add((index, mode))
                try:
                    out = _lap(authored, work / source / mode, strict=strict)
                    if source == "fresh":
                        current_passes.add((index, mode))
                    _check_fills(case, out)
                except AssertionError as error:
                    failures.append(f"{index} {case} {source} {mode}: {error}")
    lost = [f"{index} {mode}" for index, mode in sorted(previous_passes - current_passes)]
    assert not lost, f"{len(lost)} lost {_TAG} acceptances: {examples(lost)}"
    assert not failures, f"{len(failures)} failed comparisons: {examples(failures)}"


def test_withheld_insertion_does_not_fall_back_to_deletion(tmp_path: Path) -> None:
    _snapshots(tmp_path)
    # Dispute the shorter insertion with a different six-base insertion, leaving
    # the witnessed deletion untouched. The whole insertion is then withheld.
    path = tmp_path / "clinvar" / SNAPSHOT_DATA_DIRNAME / "loci.parquet"
    pl.read_parquet(path).with_columns(
        pl.when(pl.col("ref") == _A).then(pl.lit(_M[:-1] + "G")).otherwise(pl.col("alt")).alias("alt")
    ).write_parquet(path)
    spec = tmp_path / "spec"
    _write_spec(spec, _Case((f"{_L}/{_L}",)))
    # Offline runs set aside caller-supplied proxies. Give the run's own
    # offline reader the local window, leaving the witness comparison real.
    with patch(
        "just_dna_enricher.enrich.orchestration.SequenceProxy", return_value=_AlignmentReference(offline=True)
    ):
        result = _enrich(tmp_path, spec)
    assert result.placement and result.placement.contested == [_RSID]
    assert result.placement.withheld == []  # Only the insertion was disputed.
    assert result.unresolved == [_RSID]
    with (spec / "resolution.csv").open(newline="") as stream:
        assert not list(csv.DictReader(stream))


@pytest.mark.parametrize("claim", ["haplotype", "term"])
def test_new_allele_moves_sibling_on_selected_rederive(tmp_path: Path, claim: str) -> None:
    _snapshots(tmp_path)
    spec = tmp_path / "spec"
    case = _Case((f"{_A}/{_M}",))
    _write_spec(spec, case)
    _enrich(tmp_path, spec)
    first = _lap(spec, tmp_path / "before", strict=True)
    assert pl.read_parquet(first / "weights.parquet")["ref"].to_list() == [_M]
    if claim == "haplotype":
        (spec / "haplotypes.csv").write_text(f"haplotype_name,rsid,allele,gene\n*2,{_RSID},{_L},NUDT15\n")
    else:
        (spec / "meta.csv").write_text("members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n")
        (spec / "model_terms.csv").write_text(
            f"model,rsid,ref,alts,effect_allele,coefficient,gene\ndosage,{_RSID},{_A},{_L},{_L},1,NUDT15\n"
        )
    _enrich(tmp_path, spec, selected=True)
    with (spec / "resolution.csv").open(newline="") as stream:
        assert [row["ref"] for row in csv.DictReader(stream)] == [_A]
    out = _lap(spec, tmp_path / "after", strict=True)
    assert pl.read_parquet(out / "weights.parquet")["ref"].to_list() == [_A]
    table = "haplotypes" if claim == "haplotype" else "model_terms"
    assert pl.read_parquet(out / f"{table}.parquet")["ref"].to_list() == [_A]


def _ordinary(root: Path, work: Path) -> None:
    for i, order in enumerate(itertools.permutations(("T/T", "G/G"))):
        spec = work / str(i) / "spec"
        _write_spec(spec, _Case(order))
        with patch("just_dna_enricher.licensing.now_utc_iso", return_value="2027-01-01T00:00:00Z"):
            _enrich(root, spec)
        assert not compile_module(spec, spec.parent / "strict", strict=True).success
        assert compile_module(spec, spec.parent / "out").success


def test_different_positions_keep_branch_bytes(tmp_path: Path, git_output: Callable[..., str | None]) -> None:
    # RM807's two orders, against this branch immediately before RM674. Compare
    # parquets under one toolchain and the sidecar, excluding the manifest clock.
    before = "8114133be9428f51a50159dd1be024b6b252d98d"
    if not git_output("rev-parse", "--verify", before + "^{commit}"):
        pytest.skip("branch baseline absent from shallow history")
    data = tmp_path / "ensembl" / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True)
    pl.DataFrame(
        {
            "chrom": ["13", "13"],
            "start": [_START, _START + 5000],
            "ref": ["A", "C"],
            "alt": ["T", "G"],
            "id": [_RSID, _RSID],
        }
    ).write_parquet(data / "loci.parquet")
    _run_archive(tmp_path, before, "ordinary")
    _ordinary(tmp_path, tmp_path / "current")

    def outputs(directory: Path) -> dict[Path, bytes]:
        return {
            p.relative_to(directory): p.read_bytes()
            for pattern in ("*/spec/resolution.csv", "*/out/*.parquet")
            for p in directory.glob(pattern)
        }

    previous = outputs(tmp_path / "previous")
    assert previous and previous == outputs(tmp_path / "current")


def test_fresh_choice_preserves_a_coordinate_claim_on_expansion(tmp_path: Path) -> None:
    _snapshots(tmp_path)
    # Repeat the insertion at a second position. This makes the rsID an
    # expansion, so its first member would take the coordinate row's key.
    path = tmp_path / "ensembl" / SNAPSHOT_DATA_DIRNAME / "loci.parquet"
    site = pl.read_parquet(path)
    other = site.filter(pl.col("alt") != _A).with_columns((pl.col("start") + 5000).alias("start"))
    pl.concat([site, other]).write_parquet(path)
    spec = tmp_path / "spec"
    _write_spec(spec, _Case((f"A/{_M}", f"{_L}/{_L}")))
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        f"{_RSID},,,,,A/{_M},risk,shared,NUDT15\n"
        f"{_RSID},,,,,{_L}/{_L},risk,long,NUDT15\n"
        f',13,{_START},A,"{_M},{_L}",A/{_M},risk,coordinate,NUDT15\n'
    )
    _enrich(tmp_path, spec)
    out = _lap(spec, tmp_path / "compile", strict=True)
    weights = pl.read_parquet(out / "weights.parquet")
    assert sorted(weights.select("start", "ref").rows()) == [
        (pos, _A) for pos in (_START, _START, _START + 5000, _START + 5000)
    ]


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    # A fallback to the editable workspace would compare this checkout with itself.
    for package in (just_dna_format, just_dna_compiler, just_dna_enricher):
        assert Path(package.__file__).is_relative_to(directory), package.__file__
    if sys.argv[2] == "ordinary":
        _ordinary(directory, directory / "previous")
    else:
        for i, item in enumerate(_batches()[sys.argv[2]]):
            folder = directory / "previous" / str(i)
            _write_spec(folder / "spec", item)
            _enrich(directory, folder / "spec", reference=item.reference)
            for is_strict in (True, False):
                compile_module(
                    folder / "spec", folder / ("strict" if is_strict else "best_effort"), strict=is_strict
                )
