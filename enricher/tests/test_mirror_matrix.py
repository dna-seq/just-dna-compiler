"""RM674/RM785. Keep every strict acceptance, place whole calls and reproduce both identities."""

import csv
import itertools
import json
import os
import random
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Iterable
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


def _findings(out: Path) -> dict[str, int]:
    return json.loads((out / "manifest.json").read_text())["compilation"]["warnings_summary"]


def _lap(spec: Path, work: Path, *, strict: bool) -> Path:
    out = work / "first"
    first = compile_module(spec, out, strict=strict)
    assert first.success and first.manifest, first.errors
    rev = reverse_module(out, work / "reverse")
    second = compile_module(rev, work / "second", strict=strict)
    assert second.success and second.manifest, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert second.manifest.content_signature == first.manifest.content_signature
    assert content_signature(rev) == content_signature(spec)
    return out


@pytest.mark.parametrize("batch", _batches())
def test_mirrored_site_matches_release(batch: str, tmp_path: Path, release_tags: list[str]) -> None:
    _snapshots(tmp_path)
    assert _TAG in release_tags, f"missing comparison tag {_TAG}"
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
                    if not case.longer:
                        baseline = json.loads((previous / f"{mode}.json").read_text())
                        assert baseline == _findings(out)
                        for parquet in (previous / mode).glob("*.parquet"):
                            if parquet.stem in {"weights", "pharm_variants", "haplotypes"}:
                                fields = ("chrom", "start", "ref", "alts")
                                assert (
                                    pl.read_parquet(parquet)
                                    .select(fields)
                                    .equals(pl.read_parquet(out / parquet.name).select(fields))
                                )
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
def test_selected_rederive_distinguishes_a_vote_from_a_named_event(tmp_path: Path, claim: str) -> None:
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
        # The term names its event. Only the haplotype casts a new vote.
        assert [row["ref"] for row in csv.DictReader(stream)] == ([_A] if claim == "haplotype" else [_A, _M])
    out = _lap(spec, tmp_path / "after", strict=True)
    assert pl.read_parquet(out / "weights.parquet")["ref"].to_list() == (
        [_A] if claim == "haplotype" else [_M]
    )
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


_Locus = tuple[int, str, str, str]
_Files = dict[str, list[str]]
_HEADERS = {
    "variants": "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene",
    "pharm_variants": "rsid,chrom,start,ref,drug,genotype,conclusion,gene",
    "haplotypes": "haplotype_name,rsid,chrom,start,ref,allele,gene",
    "model_terms": "model,rsid,chrom,start,ref,alts,effect_allele,coefficient,gene",
    "studies": "rsid,pmid,effect_allele,effect_size,effect_measure",
}
_MIRROR = [(_START, _M, _A, "same_event"), (_START, _A, f"{_M},{_L}", "unplaced")]
_SPLIT = [(_START, _M, _A, ""), (_START, _A, _L, "")]


def _variant(call: str, cells: str = ",,,", rsid: str = _RSID) -> str:
    return f"{rsid},{cells},{call},risk,c {call},NUDT15"


def _drug(call: str, cells: str = ",,") -> str:
    return f"{_RSID},{cells},mercaptopurine,{call},c {call},NUDT15"


def _hap(i: int, allele: str, cells: str = ",,") -> str:
    return f"*{i},{_RSID},{cells},{allele},NUDT15"


def _term(ea: str, cells: str) -> str:
    return f"dosage,{_RSID},{cells},{ea},1,NUDT15"


def _review() -> dict[str, tuple[_Files, list[_Locus]]]:
    am, al, ll = f"A/{_M}", f"A/{_L}", f"{_L}/{_L}"
    pos = f"13,{_START},"
    deletion = _variant(am, f"{pos}{_M},A")
    ins = _variant(al, f"{pos}A,{_L}")
    coord = {"variants": [deletion]}
    cases = {
        "1a-deletion-first": ({"variants": [deletion, _variant(ll)]}, _MIRROR),
        "1a-deletion-last": ({"variants": [_variant(ll), deletion]}, _MIRROR),
        "1b-haplotype": ({**coord, "haplotypes": [_hap(3, _L)]}, _MIRROR),
        "1b-drug": ({**coord, "pharm_variants": [_drug(ll)]}, _MIRROR),
        "1b-term": ({**coord, "model_terms": [_term(_L, f',,A,"{_M},{_L}"')]}, _MIRROR),
        "1c-insertion": ({"variants": [ins], "pharm_variants": [_drug(am)]}, _SPLIT),
        "1d-deletion": ({"pharm_variants": [_drug(al), _drug(am, pos + _M)]}, _MIRROR),
        "1d-insertion": ({"pharm_variants": [_drug(am), _drug(al, pos + _A)]}, _SPLIT),
        "2-start-only": ({"haplotypes": [_hap(2, _M), _hap(3, _L, f",{_START},")]}, _SPLIT),
        "2-chrom-start": ({"haplotypes": [_hap(2, _M), _hap(3, _L, pos)]}, _SPLIT),
        "2-drug": ({"pharm_variants": [_drug(am), _drug(al, pos)]}, _SPLIT),
        "2-shared": ({"pharm_variants": [_drug(al), _drug(am, pos)]}, _MIRROR),
        "2-hap-shared": (
            {"haplotypes": [_hap(2, _M), _hap(3, _L, f",{_START},"), _hap(4, _A, f",{_START},")]},
            _MIRROR,
        ),
        "ref-only": ({"pharm_variants": [_drug(al)], "model_terms": [_term(_A, f",,{_M},A")]}, _MIRROR),
        "agree": ({"variants": [_variant(am, f'{pos}A,"{_M},{_L}"'), _variant(ll)]}, _MIRROR),
        "no-rsid": ({"variants": [_variant(am, f"{pos}{_M},A", ""), _variant(ll)]}, _MIRROR),
        "3-1213": (
            {"variants": [_variant("ATT/ATT")]},
            [
                (1000, "AG", "AGG", "undecided"),
                (1000, "AG", "AGG,ATT", "same_event"),
                (1000, "AGG", "A,AG", "undecided"),
            ],
        ),
        # Same two insertion references as the review's 455, with the
        # witness on the other side of the vote.
        "witness-on-excluded-deletion": (
            {"variants": [_variant("A/A")]},
            [(1000, "A", "AGG", "unplaced"), (1000, "AG", "AGG", ""), (1000, "AGG", "AG", "same_event")],
        ),
        "3-455": (
            {"variants": [_variant("A/A")]},
            [(1000, "A", "AGG", "same_event"), (1000, "AG", "AGG", ""), (1000, "AGG", "AG", "unplaced")],
        ),
    }
    second = _START + 5000
    calls = {"variants": [_variant(am), _variant(al)]}
    cases.update(
        {
            "study-effect": (
                {"variants": [_variant(al)], "studies": [f"{_RSID},30447069,C,1.2,odds_ratio"]},
                [(_START, "AC", "A", ""), (_START, "A", _L, "")],
            ),
            "second-position": (calls, _MIRROR + [(second, _M, _A, ""), (second, _A, _L, "")]),
            "opposite": ({"variants": [_variant(am)]}, _SPLIT + [(second, _A, _M, ""), (second, _L, _A, "")]),
            "shared-ref": ({"variants": [_variant(am)]}, [_SPLIT[0], (_START, _A, _M, ""), _SPLIT[1]]),
            "substitution": ({"variants": [_variant(al)]}, _MIRROR + [(_START, _A, "T", "")]),
            "undecided": (
                {"variants": [_variant(al), _variant(am)]},
                [_MIRROR[0], (_START, _A, f"{_M},{_L}", "undecided")],
            ),
            "mixed": (
                {"variants": [_variant(f"{_M}/{_L}")]},
                [(_START, _M, f"A,{_L}", "same_event"), _MIRROR[1]],
            ),
            "fresh-unwitnessed": (
                cases["1a-deletion-first"][0],
                [(_START, _M, _A, ""), (_START, _A, f"{_M},{_L}", "")],
            ),
            "fresh-study": (
                {"variants": [_variant(al)], "studies": [f"{_RSID},30447069,AC,1.2,odds_ratio"]},
                [(_START, "AC", "A", ""), (_START, "A", _L, "")],
            ),
            "fresh-other-position": (calls, [_SPLIT[0], (second, _A, _M, ""), (second, _A, _L, "")]),
        }
    )
    for verdict in ("unplaced", "same_event"):
        cases[f"3-two-refs-{verdict}"] = (
            {"variants": [_variant("A/AGG")]},
            [(1000, "A", "AGG", "same_event"), (1000, "AG", "AGGG", "unplaced"), (1000, "AG", "A", verdict)],
        )
    return cases


def _write_review(spec: Path, files: _Files, loci: list[_Locus] | None) -> None:
    _write_spec(spec, _Case())
    if "variants" in files:
        files = {"studies": [f"{_RSID},30447069,,,"], **files}
    if "model_terms" in files:
        (spec / "meta.csv").write_text("members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n")
    for table, lines in files.items():
        (spec / f"{table}.csv").write_text("\n".join([_HEADERS[table], *lines, ""]))
    if loci is not None:
        with (spec / "resolution.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(
                [
                    "variant_key",
                    "rsid",
                    "chrom",
                    "start",
                    "ref",
                    "alts",
                    "locus_index",
                    "placement_witness",
                    "placement_verdict",
                ]
            )
            for i, (start, ref, alts, verdict) in enumerate(loci):
                writer.writerow(
                    (_RSID, _RSID, "13", start, ref, alts, i, "clinvar" if verdict else "", verdict)
                )


def _generated(seed: int) -> Iterable[tuple[_Files, list[_Locus]]]:
    """Review fuzz.py and mf.py. Keep arbitrary loci as well as guaranteed mirrors."""
    rng = random.Random(seed)
    seqs = ["A", "AG", "AGG", "AGGG", "ATT"]

    def verdict() -> str:
        return rng.choice(["", "same_event", "unplaced", "undecided"])

    def gt() -> str:
        return "/".join(sorted(rng.choices(seqs, k=2)))

    for _ in range(48):
        loci: list[_Locus] = []
        n = rng.randint(2, 4)
        if seed != 785:
            a, b = sorted(rng.sample(seqs[:4], 2), key=len)
            al = {b, rng.choice([s for s in seqs if len(s) > len(a)])} if rng.randrange(2) else {b}
            loci = [(1000, a, ",".join(sorted(al)), verdict()), (1000, b, a, verdict())]
        while len(loci) < n:
            ref = rng.choice(seqs[:3])
            alts = rng.sample([s for s in seqs if s != ref], rng.choice([1, 1, 1, 2]))
            start = 1000 if rng.random() < 0.9 else 6000
            locus = (start, ref, ",".join(sorted(alts, key=lambda s: (len(s), s))))
            if not any(lo[:3] == locus for lo in loci):
                loci.append((*locus, verdict()))
        if seed == 785:
            calls = list(dict.fromkeys(gt() for _ in range(rng.randint(1, 3))))
            rows = [_variant(g) for g in calls]
            if rng.random() < 0.2:
                start, ref, alt, _v = rng.choice(loci)
                rows.append(_variant(rng.choice(calls), f'13,{start},{ref},"{alt}"', ""))
            yield {"variants": rows}, loci
            continue
        rng.shuffle(loci)
        files: _Files = {}
        for table in ("variants", "pharm_variants", "haplotypes", "model_terms"):
            if rng.random() < 0.5:
                continue
            rows = []
            seen: set[str] = set()
            for i in range(rng.randint(1, 3)):
                start, ref, alt, _v = rng.choice(loci)
                full = f'13,{start},{ref},"{alt}"'
                if table == "model_terms":
                    rows.append(
                        _term(rng.choice([ref, *alt.split(",")]), rng.choice([full, f',,{ref},"{alt}"']))
                    )
                    break
                cells = rng.choice([",,", ",,", f"13,{start},", f"13,{start},{ref}", f",,{ref}"])
                if table == "haplotypes":
                    rows.append(_hap(i + 2, rng.choice(seqs), rng.choice([cells, f",{start},"])))
                    continue
                g = gt()
                if g not in seen:
                    seen.add(g)
                    rows.append(
                        _variant(g, rng.choice([",,,", full])) if table == "variants" else _drug(g, cells)
                    )
            files[table] = rows
        yield files or {"variants": [_variant(gt())]}, loci


def _placements(out: Path) -> list[tuple[str, str, str, int | None, str | None, tuple[str, ...]]]:
    placements = []
    for table, field in (
        ("weights", "genotype"),
        ("haplotypes", "allele"),
        ("pharm_variants", "genotype"),
        ("model_terms", "effect_allele"),
    ):
        path = out / f"{table}.parquet"
        if path.exists():
            for row in pl.read_parquet(path).iter_rows(named=True):
                call, alts = row[field], row["alts"] or []
                placements.append(
                    (
                        table,
                        row.get("haplotype_name", ""),
                        "/".join(call) if isinstance(call, list) else call,
                        row["start"],
                        row["ref"],
                        tuple(alts.split(",") if isinstance(alts, str) else alts),
                    )
                )
    return placements


def _bad_fills(out: Path) -> Counter[tuple[str, str, str, int | None, str | None, tuple[str, ...]]]:
    return Counter(
        row
        for row in _placements(out)
        if row[3] is not None and row[4] and not set(row[2].split("/")) <= {row[4], *row[5]}
    )


def _baseline(directory: Path) -> None:
    for spec in sorted((directory / "previous").glob("*/spec")):
        if (spec.parent / "fresh").exists():
            _enrich(spec.parent, spec)
        for strict in (True, False):
            out = spec.parent / str(strict)
            result = compile_module(spec, out, strict=strict)
            out.with_suffix(".json").write_text(
                json.dumps([result.success, result.warnings_summary, result.errors_summary])
            )


@pytest.fixture(scope="module")
def review_baseline(tmp_path_factory: pytest.TempPathFactory, release_tags: list[str]) -> Path:
    assert _TAG in release_tags, f"missing comparison tag {_TAG}"
    root = tmp_path_factory.mktemp("mirror")
    for name, (files, loci) in _all_cases().items():
        work = root / "previous" / name
        fresh = name.startswith("fresh-")
        _write_review(work / "spec", files, None if fresh else loci)
        if fresh:
            (work / "fresh").touch()
            _source(work, loci)
    _run_archive(root, _TAG, "review")
    return root / "previous"


def _source(work: Path, loci: list[_Locus]) -> None:
    if loci == _MIRROR:
        _snapshots(work)
        return
    witness = (
        [(9999, "A", "C", "")]
        if work.name in {"fresh-unwitnessed", "fresh-study", "fresh-2-start-only"}
        else loci[:1]
    )
    for source, key, rows in (("ensembl", "id", loci), ("clinvar", "rsid", witness)):
        data = work / source / SNAPSHOT_DATA_DIRNAME
        data.mkdir(parents=True)
        pl.DataFrame(
            [
                {key: _RSID, "chrom": "13", "start": s, "ref": r, "alt": a}
                for s, r, alts, _ in rows
                for a in alts.split(",")
            ]
        ).write_parquet(data / "loci.parquet")


def _all_cases() -> dict[str, tuple[_Files, list[_Locus]]]:
    cases = _review()
    cases.update(
        {
            f"fresh-{name}": cases[name]
            for name in ("1c-insertion", "1a-deletion-first", "1a-deletion-last", "2-start-only")
        }
    )
    for seed in (785, 43):
        cases.update({f"seed-{seed}-{i}": case for i, case in enumerate(_generated(seed))})
    return cases


@pytest.mark.parametrize("name,case", _all_cases().items(), ids=list(_all_cases()))
def test_review_gate(
    name: str, case: tuple[_Files, list[_Locus]], review_baseline: Path, tmp_path: Path
) -> None:
    files, loci = case
    previous = review_baseline / name
    spec = tmp_path / "spec"
    fresh = name.startswith("fresh-")
    _write_review(spec, files, None if fresh else loci)
    if fresh:
        _source(tmp_path / name, loci)
        _enrich(tmp_path / name, spec)
    for strict in (False, True):
        old = previous / str(strict)
        passed, warnings, errors = json.loads(old.with_suffix(".json").read_text())
        out = tmp_path / str(strict)
        result = compile_module(spec, out, strict=strict)
        assert not passed or result.success, (strict, case, result.errors)
        if name.startswith(("1", "ref-only", "2-start", "2-chrom", "2-drug", "fresh-1a")):
            assert passed, (name, errors, result.errors)
            assert (result.warnings_summary, result.errors_summary) == (warnings, errors)
            assert _placements(out) == _placements(old)
        # A compound call on two individually rejected candidates was
        # previously expanded in best effort. Its strict refusal must now
        # also name the missing position. Compare both changes explicitly.
        split_call = files == {"variants": [_variant("AG/AGGG")]} and {
            (ref, alt) for _, ref, alt, _ in loci
        } == {("A", "AG"), ("A", "AGGG"), ("AGGG", "A")}
        if split_call:
            if strict:
                assert not result.success
                assert set(result.errors_summary) == set(errors) | {"unresolved_positions"}
            else:
                assert {r[3] for r in _placements(out)} == {None}
                assert set(result.warnings_summary) == (
                    set(warnings) - {"rsid_expanded_to_multiple_loci"}
                ) | {"rsid_no_hosting_locus"}
        elif not result.success:
            assert result.errors_summary.keys() == errors.keys(), (case, result.errors)
        elif passed and name.startswith("seed-"):
            # A homozygote that lost its second, undecidable spelling
            # no longer has a mirror or an expansion to report.
            old_rows = _placements(old)
            if len(old_rows) == 2 and len(_bad_fills(old)) == 1 and len(_placements(out)) == 1:
                assert _placements(out) == [row for row in old_rows if row not in _bad_fills(old)]
                assert set(warnings) - set(result.warnings_summary) == {
                    "locus_hosting_undecidable",
                    "rsid_expanded_to_multiple_loci",
                    "rsid_genotype_reads_as_two_events",
                }
                assert not set(result.warnings_summary) - set(warnings)
            else:
                assert result.warnings_summary.keys() == warnings.keys(), case
        if not result.success:
            continue
        assert not (_bad_fills(out) - _bad_fills(old)), (strict, case, _placements(old), _placements(out))
        if name.startswith("1a"):
            assert {
                "rsid_genotype_reads_as_two_events",
                "locus_hosting_undecidable",
            } <= result.warnings_summary.keys()
            assert [row[4] for row in _placements(out)] == [_M, _M]
        if name.startswith("3-"):
            assert [(r[4], r[5]) for r in _placements(out)] == [
                (loci[1][1], ("AGG", "ATT")) if name == "3-1213" else ("A", ("AGG",))
            ]
        if name == "fresh-1c-insertion":
            with (spec / "resolution.csv").open() as stream:
                assert {(row["ref"], row["alts"]) for row in csv.DictReader(stream)} == {
                    (r, a) for _, r, a, _ in loci
                }
            assert not _bad_fills(out)
        if name in {"agree", "no-rsid"}:
            assert _placements(out)[-1][4] == _A
        assert result.manifest
        rev = reverse_module(out, tmp_path / f"reverse-{strict}")
        again = compile_module(rev, tmp_path / f"again-{strict}", strict=strict)
        assert again.success and again.manifest, (case, again.errors)
        assert again.manifest.artifact.digest == result.manifest.artifact.digest
        assert again.manifest.content_signature == result.manifest.content_signature


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    # A fallback to the editable workspace would compare this checkout with itself.
    for package in (just_dna_format, just_dna_compiler, just_dna_enricher):
        assert Path(package.__file__).is_relative_to(directory), package.__file__
    if sys.argv[2] == "review":
        _baseline(directory)
    elif sys.argv[2] == "ordinary":
        _ordinary(directory, directory / "previous")
    else:
        for i, item in enumerate(_batches()[sys.argv[2]]):
            folder = directory / "previous" / str(i)
            _write_spec(folder / "spec", item)
            _enrich(directory, folder / "spec", reference=item.reference)
            for is_strict in (True, False):
                mode = "strict" if is_strict else "best_effort"
                result = compile_module(folder / "spec", folder / mode, strict=is_strict)
                (folder / f"{mode}.json").write_text(json.dumps(result.warnings_summary))
