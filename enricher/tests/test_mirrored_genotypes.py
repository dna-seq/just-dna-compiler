"""RM785. Every called allele at the NUDT15 mirror survives enrichment and strict compilation."""

import csv
from itertools import combinations_with_replacement
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher.enrich import enrich
from just_dna_enricher.enrich.resolution_csv import _write_resolution_csv
from just_dna_enricher.placement import PlacementCheck
from just_dna_enricher.sequences import SequenceProxy, per_alt_loci
from just_dna_format.resolution import ResolutionRow
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME

_RSID = "rs746071566"
_SLICE = Path(__file__).resolve().parents[2] / "assets" / "clinpgx_f508del"


def _events(lane: str, column: str) -> pl.DataFrame:
    return pl.read_csv(
        _SLICE / f"{lane}_mirrors.tsv", separator="\t", schema_overrides={"chrom": pl.String}
    ).filter(pl.col(column) == _RSID)


_ENSEMBL = _events("ensembl", "id")
_CLINVAR = _events("clinvar", "rsid")
_WITNESSED = set(_CLINVAR.select("ref", "alt").rows())
_INSERTION, _DELETION = per_alt_loci(_ENSEMBL.select("chrom", "start", "ref", "alt").rows())
_START = int(_ENSEMBL["start"].unique().item())
_REF = str(_INSERTION["ref"])
_SHORT, _LONG = str(_INSERTION["alts"]).split(",")
_CALLS = list(combinations_with_replacement((_REF, _SHORT, _LONG), 2))


class _Repeat(SequenceProxy):
    """The review's stand-in window, with the repeat anchored at the reported position."""

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        bases = "T" * 20 + _SHORT + "CA" + "T" * 33
        offset = _START - 1 - 20
        return bases[start - offset : end - offset] if offset <= start <= end <= offset + len(bases) else None


def _spec(root: Path, call: tuple[str, str]) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: nudt15\n  title: NUDT15\n  description: NUDT15\n"
        "  report_title: NUDT15\ngenome_build: GRCh38\nspecies: 9606\n"
    )
    (spec / "variants.csv").write_text(
        f"rsid,genotype,state,conclusion,gene\n{_RSID},{'/'.join(call)},risk,repeat,NUDT15\n"
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{_RSID},30447069\n")
    return spec


def _loci(spec: Path) -> set[tuple[str, ...]]:
    with (spec / "resolution.csv").open() as stream:
        return {
            tuple(row[k] for k in ("variant_key", "chrom", "start", "ref", "alts", "locus_index"))
            for row in csv.DictReader(stream)
        }


def _compile(root: Path, spec: Path) -> set[tuple[str, tuple[str, ...]]]:
    first = compile_module(spec, root / "out", strict=True)
    assert first.success and first.manifest, first.errors
    reverse_module(root / "out", root / "back")
    assert _loci(root / "back") == _loci(spec)
    second = compile_module(root / "back", root / "again", strict=True)
    assert second.success and second.manifest, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    weights = pl.read_parquet(root / "out" / "weights.parquet")
    return {(ref, tuple(alts)) for ref, alts in weights.select("ref", "alts").rows()}


def _enrich(root: Path, spec: Path, *, readable: bool, rederive: bool = False) -> None:
    for lane, events in (("ensembl", _ENSEMBL), ("clinvar", _CLINVAR)):
        data = root / lane / SNAPSHOT_DATA_DIRNAME
        data.mkdir(parents=True)
        events.write_parquet(data / "mirror.parquet")
    enrich(
        spec,
        offline=True,
        rederive=rederive,
        ensembl_cache=root / "ensembl",
        clinvar_cache=root / "clinvar",
        clinvar_gkm_cache=root / "missing",
        download=False,
        verify_rsids=False,
        verify_clinsig=False,
        sequences=_Repeat(offline=True) if readable else None,
    )


@pytest.mark.parametrize("readable", [False, True])
@pytest.mark.parametrize("call", _CALLS, ids="/".join)
def test_called_alleles_survive(tmp_path: Path, call: tuple[str, str], readable: bool) -> None:
    spec = _spec(tmp_path, call)
    _enrich(tmp_path, spec, readable=readable)
    with (spec / "resolution.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    written = {(r["ref"], tuple(r["alts"].split(",")), r["placement_verdict"]) for r in rows}
    assert set(call) <= {a for ref, alts, _ in written for a in (ref, *alts)}
    filled = _compile(tmp_path, spec)
    assert set(call) <= {a for ref, alts in filled for a in (ref, *alts)}
    if set(call) == {_SHORT, _LONG}:
        assert written == {(_REF, (_SHORT, _LONG), "unplaced")}
        assert filled == {(_REF, (_SHORT, _LONG))}
    elif _LONG in call:
        assert filled == {(_REF, (_LONG,))}
        assert {alts for ref, alts, _ in written if ref == _REF} == {(_LONG,)}
    elif set(call) == {_REF, _SHORT}:
        assert filled == {(ref, (alt,)) for ref, alt in _WITNESSED}


def _record(spec: Path, events: list[tuple[str, str]], *, ordinary: tuple[str, str] | None = None) -> None:
    _write_resolution_csv(
        [
            ResolutionRow(
                variant_key=_RSID,
                rsid=_RSID,
                chrom=_INSERTION["chrom"],
                start=_START if index < len(events) else _START + 5000,
                ref=ref,
                alts=alt,
                genome_build="GRCh38",
                locus_index=index,
                source="cache",
                authority="ensembl",
                status="resolved",
                placement_witness="clinvar",
                placement_verdict="same_event" if (ref, alt) in _WITNESSED else "unplaced",
            )
            for index, (ref, alt) in enumerate(events if ordinary is None else [*events, ordinary])
        ],
        spec / "resolution.csv",
    )


@pytest.mark.parametrize("grouped", [True, False])
def test_exact_before_witness_in_recorded_table(tmp_path: Path, grouped: bool) -> None:
    """Both the 0.15 whole insertion and the early 0.16 pieces compete with a witnessed deletion."""
    spec = _spec(tmp_path, (_LONG, _LONG))
    insertion = (_SHORT, _LONG) if grouped else (_LONG,)
    events = [(_SHORT, _REF)] if grouped else sorted(_WITNESSED)
    _record(spec, [*events, (_REF, ",".join(insertion))])
    assert _compile(tmp_path, spec) == {(_REF, insertion)}


def test_rederive_replaces_the_short_insertion(tmp_path: Path) -> None:
    spec = _spec(tmp_path, (_SHORT, _LONG))
    _record(spec, [(_REF, _SHORT)])
    _enrich(tmp_path, spec, readable=False, rederive=True)
    assert _compile(tmp_path, spec) == {(_REF, (_SHORT, _LONG))}


@pytest.mark.parametrize(("first", "second"), [(_SHORT, _LONG), (_LONG, _SHORT)])
def test_two_rows_share_the_mirror(tmp_path: Path, first: str, second: str) -> None:
    spec = _spec(tmp_path, (first, first))
    with (spec / "variants.csv").open("a") as stream:
        stream.write(f"{_RSID},{second}/{second},risk,other repeat,NUDT15\n")
    _enrich(tmp_path, spec, readable=False)
    assert _compile(tmp_path, spec) == {(ref, (alt,)) for ref, alt in (*_WITNESSED, (_REF, _LONG))}
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet")
    for genotype, ref, alts in weights.select("genotype", "ref", "alts").rows():
        assert set(genotype) <= {ref, *alts}


def test_pieces_for_calls_without_a_split() -> None:
    check = PlacementCheck()
    assert check.pieces_for_calls(_RSID, _INSERTION, constraints=[None]) == (_INSERTION,)


def _with_calls(root: Path, calls: list[tuple[str, str]]) -> Path:
    spec = _spec(root, calls[0])
    with (spec / "variants.csv").open("a") as stream:
        for call in calls[1:]:
            stream.write(f"{_RSID},{'/'.join(call)},risk,other repeat,NUDT15\n")
    return spec


@pytest.mark.parametrize("readable", [False, True])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("spanning", [False, True])
def test_one_rows_size_check_cannot_discard_anothers_exact_piece(
    tmp_path: Path, reverse: bool, readable: bool, spanning: bool
) -> None:
    short, long, both = (_REF, _SHORT), (_LONG, _LONG), (_SHORT, _LONG)
    calls = [short, long]
    if spanning:
        calls.append(both)
    spec = _with_calls(tmp_path, calls[::-1] if reverse else calls)
    _enrich(tmp_path, spec, readable=readable)
    expected = {(short, ref, (alt,)) for ref, alt in _WITNESSED}
    expected.add((long, _REF, (_LONG,)))
    if spanning:
        expected.add((both, _REF, (_SHORT, _LONG)))
    assert {(r[3], r[4]) for r in _loci(spec)} == {(ref, ",".join(alts)) for _, ref, alts in expected}
    _compile(tmp_path, spec)
    weights = pl.read_parquet(tmp_path / "out" / "weights.parquet")
    assert {
        (tuple(gt), ref, tuple(alts)) for gt, ref, alts in weights.select("genotype", "ref", "alts").rows()
    } == expected


@pytest.mark.parametrize("ordinary", [("C", "G"), (_REF, _LONG)])
def test_mirror_does_not_relax_another_position(tmp_path: Path, ordinary: tuple[str, str]) -> None:
    # Neither row fits the substitution. Only the long homozygote fits the
    # second insertion. In either case the rejection at that position stands.
    short, long = (_REF, _SHORT), (_LONG, _LONG)
    spec = _with_calls(tmp_path, [short, long])
    _record(spec, [*sorted(_WITNESSED), (_REF, _LONG)], ordinary=ordinary)
    best = compile_module(spec, tmp_path / "best")
    assert best.success, best.errors
    weights = pl.read_parquet(tmp_path / "best" / "weights.parquet").filter(pl.col("start") == _START)
    assert {
        (tuple(gt), ref, tuple(alts)) for gt, ref, alts in weights.select("genotype", "ref", "alts").rows()
    } == {(short, ref, (alt,)) for ref, alt in _WITNESSED} | {(long, _REF, (_LONG,))}
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    assert not strict.success
    assert strict.errors_summary == {"locus_cannot_host_genotype": 1}
    (error,) = strict.errors
    assert f":{_START + 5000} {ordinary[0]}>{ordinary[1]} cannot host" in error
    assert "after mirror selection" not in error
    assert {w.split(" maps to ")[1].split(", which")[0] for w in strict.warnings if "cannot host" in w} == {
        f"{_INSERTION['chrom']}:{_START} {_REF}>{_LONG}"
    }


def test_unused_locus_refuses_once_for_the_keys_genotypes(tmp_path: Path) -> None:
    calls = [(_REF, _SHORT), (_REF, _LONG)]
    spec = _with_calls(tmp_path, calls)
    # Both calls have their own insertion. Neither can describe a substitution.
    _record(spec, [*sorted(_WITNESSED), (_REF, _LONG), (_REF, "T")])
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert not result.success
    refusals = [e for e in result.errors if "cannot host the authored genotype" in e]
    assert len(refusals) == 1
    assert result.errors_summary.get("locus_cannot_host_genotype") == 1
    # Other loci survive on a sibling and still warn, but the lost substitution
    # is on the error channel alone.
    assert {w.split(f":{_START} ")[1].split(", which")[0] for w in result.warnings if "cannot host" in w} == {
        f"{ref}>{alt}" for ref, alt in (*_WITNESSED, (_REF, _LONG))
    }
    assert f"{_REF}>T" in refusals[0]
    assert f"{len(calls)} calls" in refusals[0]
    assert all("/".join(call) in refusals[0] for call in calls)


def test_row_without_a_host_still_refuses(tmp_path: Path) -> None:
    spec = _with_calls(tmp_path, [(_REF, _SHORT), (_REF, _LONG), (_REF, "G")])
    events = [*sorted(_WITNESSED), (_REF, _LONG)]
    _record(spec, events)
    result = compile_module(spec, tmp_path / "out", strict=True)
    assert not result.success
    assert any("rejected every locus for the genotype" in e for e in result.errors)
    message = f"none of its {len(events)} loci can host the authored genotype {_REF}/G"
    assert any(message in w for w in result.warnings)
    assert not any("cannot host the authored genotype" in e for e in result.errors)
    assert not any("see the refusal above" in e for e in result.errors)


def test_unhosted_locus_counts_all_calls_but_caps_examples(tmp_path: Path) -> None:
    calls = [call for call in _CALLS if call != (_REF, _REF)]
    spec = _with_calls(tmp_path, calls)
    _record(spec, [(_REF, f"{_SHORT},{_LONG}"), (_REF, "T")])
    best = compile_module(spec, tmp_path / "best")
    assert best.success, best.errors
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    assert not strict.success
    for messages in (best.warnings, strict.errors):
        (finding,) = [m for m in messages if "cannot host the authored genotype" in m]
        assert f"{len(calls)} calls" in finding
        assert all("/".join(call) in finding for call in calls[:3])
        assert all("/".join(call) not in finding for call in calls[3:])
        assert f"and {len(calls) - 3} more" in finding


def test_hostable_mirror_dropped_from_every_fill_still_refuses(tmp_path: Path) -> None:
    # The heterozygote contradicts both shorter events. The homozygote's
    # loose matches survive hosting, then lose to its exact insertion.
    calls = [(_REF, _LONG), (_LONG, _LONG)]
    spec = _with_calls(tmp_path, calls)
    _record(spec, [*sorted(_WITNESSED), (_REF, _LONG)])
    best = compile_module(spec, tmp_path / "best")
    assert best.success, best.errors
    weights = pl.read_parquet(tmp_path / "best" / "weights.parquet")
    assert {
        (tuple(gt), ref, tuple(alts)) for gt, ref, alts in weights.select("genotype", "ref", "alts").rows()
    } == {(gt, _REF, (_LONG,)) for gt in calls}
    strict = compile_module(spec, tmp_path / "strict", strict=True)
    assert not strict.success
    assert strict.errors_summary.get("locus_cannot_host_genotype") == len(_WITNESSED)
    assert "locus_cannot_host_genotype" not in strict.warnings_summary
    assert {e.split(f":{_START} ")[1].split()[0] for e in strict.errors if f":{_START} " in e} == {
        f"{ref}>{alt}" for ref, alt in _WITNESSED
    }
