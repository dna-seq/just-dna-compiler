"""RM601, S222. The two spellings are CYP2C9 g.94942213_94942222del on GRCh38."""

import csv
import json
from dataclasses import FrozenInstanceError
from pathlib import Path

import polars as pl
import pytest
from ga4gh.vrs.dataproxy import _DataProxy
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_compiler.compiler.allele_checks import _resolved_allele_verdict
from just_dna_enricher.enrich import enrich
from just_dna_enricher.enrich.outcome import SpellableDeletion
from just_dna_enricher.sequences import SequenceProxy, _grch38_window, contig_length
from just_dna_enricher.verification import DETAIL_LIMIT
from just_dna_enricher.vrs import VrsMinter
from just_dna_format import verification
from just_dna_format.findings import CodedWarning
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vrs import refget_accession, split_vrs_ids

_CPIC = (94942212, "AAGAAATGGAA", "A")
_LEFT = (94942205, "CAATGGAAAGA", "C")
_CODE = "symbolic_deletion_spellable"


@pytest.fixture(autouse=True)
def _cheap_proof(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)


_ROOT = Path(__file__).resolve().parents[2]
_WINDOW = json.loads((_ROOT / "assets" / "grch38_rm601_cyp2c9_window.json").read_text(encoding="utf-8"))
_FIRST, _BASES = _WINDOW["windows"][0]["start"], _WINDOW["windows"][0]["bases"]
_ACCESSION = refget_accession("10")


class _RecordedBases(_DataProxy):
    """A `ga4gh.vrs` data proxy holding only the recorded chr10 window; any read outside it raises."""

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        lo, hi = int(start or 0) - (_FIRST - 1), int(end or 0) - (_FIRST - 1)
        if identifier != f"ga4gh:{_ACCESSION}" or lo < 0 or hi > len(_BASES) or hi < lo:
            raise ValueError(f"{identifier}:[{start},{end}) is outside the recorded window")
        return _BASES[lo:hi]

    def get_metadata(self, identifier: str) -> dict[str, object]:
        if identifier != f"ga4gh:{_ACCESSION}":
            raise KeyError(identifier)
        return {"length": contig_length("10"), "aliases": [identifier], "alphabet": "ACGT"}


class _RecordedSequences(SequenceProxy):
    """The run's own proxy class, reading the recorded GRCh38 window as a local FASTA would, so an offline run reads it."""

    @property
    def local_fasta(self) -> bool:
        return True

    def proxy(self) -> _DataProxy:
        return _RecordedBases()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        lo, hi = start - (_FIRST - 1), end - (_FIRST - 1)
        if accession != _ACCESSION or lo < 0 or hi > len(_BASES) or hi < lo:
            return None
        return _BASES[lo:hi]


@pytest.fixture
def grch38() -> SequenceProxy:
    """GRCh38 around S222's deletion, recorded from a refget-verified FASTA, so the round trip runs everywhere."""
    return _RecordedSequences(offline=True)


def test_the_recorded_window_holds_both_spellings(grch38: SequenceProxy) -> None:
    read = _grch38_window(grch38.subsequence)
    for start, ref, _ in (_CPIC, _LEFT):
        assert read("10", start, start + len(ref) - 1) == ref


def _spec(root: Path, rows: str, *, build: str = "GRCh38") -> Path:
    spec = root / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: cyp2c9\n  title: CYP2C9\n  description: d\n"
        f"  report_title: CYP2C9\ngenome_build: {build}\n",
        encoding="utf-8",
    )
    (spec / "haplotypes.csv").write_text(
        "haplotype_name,rsid,chrom,start,ref,allele,gene\n" + rows, encoding="utf-8"
    )
    return spec


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _findings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        record.getMessage()
        for record in caplog.records
        if isinstance(record.msg, CodedWarning) and record.msg.code == _CODE
    ]


@pytest.mark.parametrize(
    ("start", "ref", "alt"), [_CPIC, _LEFT, (94942212, "A", "<DEL:10>"), (94942213, "A", "<DEL:10>")]
)
def test_cyp2c9_round_trip(
    tmp_path: Path, start: int, ref: str, alt: str, grch38: SequenceProxy, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path, f"*1,,10,{start},{ref},{alt},CYP2C9\n")
    before = compile_module(spec, tmp_path / "before")
    assert before.success and before.manifest
    [row] = enrich(spec, offline=True, sequences=grch38).rows
    if alt.startswith("<"):
        [warning] = _findings(caplog)
        bases = _grch38_window(grch38.subsequence)("10", start, start + 10)
        assert bases and f"10:{start} {alt} {bases}>{bases[0]}" in warning
        if start == _CPIC[0]:
            assert bases == _CPIC[1], "at CPIC's anchor the reference spells CPIC's own deletion"
        assert "the reference spells" in warning
        assert row.vrs_id is None and row.left_aligned is None
    else:
        assert not _findings(caplog)
        minter = VrsMinter(offline=True, sequences=grch38)
        expected, _ = minter.mint("10", *_CPIC, build="GRCh38")
        assert expected and row.vrs_id == expected == minter.mint("10", *_LEFT, build="GRCh38")[0]
        assert row.left_aligned is (start == _LEFT[0])
    assert (row.source, row.alts) == ("authored", alt)
    first = compile_module(spec, tmp_path / "first")
    assert first.success and first.manifest, first.errors
    [placed] = pl.read_parquet(tmp_path / "first/haplotypes.parquet").to_dicts()
    assert (placed["alts"], placed["vrs_id"]) == (alt, row.vrs_id)
    rev = tmp_path / "reverse"
    reverse_module(tmp_path / "first", rev)
    [original] = _read(spec / "haplotypes.csv")
    [restored] = _read(rev / "haplotypes.csv")
    assert "alts" not in restored
    assert {k: restored.get(k, "") for k in original} == original
    [resolution] = _read(rev / "resolution.csv")
    reversed_row = row.model_copy(update={"source": resolution["source"]})
    assert _resolved_allele_verdict(alt, row.variant_key, {row.variant_key: [reversed_row]}) is None
    assert (resolution["alts"], resolution["vrs_id"]) == (alt, row.vrs_id or "")
    second = compile_module(rev, tmp_path / "second")
    assert second.success and second.manifest, second.errors
    assert (
        before.manifest.content_signature
        == first.manifest.content_signature
        == second.manifest.content_signature
    )
    assert first.manifest.artifact.digest == second.manifest.artifact.digest


def test_site_union_is_sorted_normalized_and_parallel(tmp_path: Path) -> None:
    rows = [
        "*1,,19,44908684,T,t,APOE",
        "*2,,chr19,44908684,T,g,APOE",
        "*3,,19,44908684,T,C,APOE",
        "*4,,19,44908684,T,G,APOE",
    ]
    for index, order in enumerate((rows, rows[::-1])):
        spec = _spec(tmp_path / str(index), "\n".join(order) + "\n")
        [row] = enrich(spec, offline=True).rows
        assert row.alts == "C,G" and row.left_aligned is True
        assert split_vrs_ids(row.vrs_id) == [
            VrsMinter(offline=True).mint("19", 44908684, "T", alt, build="GRCh38")[0] for alt in ("C", "G")
        ]


def test_membership_withholds_self_evidence() -> None:
    row = ResolutionRow(
        variant_key="19:44908684:T",
        chrom="19",
        start=44908684,
        ref="T",
        alts="C",
        source="authored",
        status="resolved",
        genome_build="GRCh38",
    )
    assert _resolved_allele_verdict("C", row.variant_key, {row.variant_key: [row]}) is None
    independent = row.model_copy(update={"source": "cache", "alts": "G"})
    assert _resolved_allele_verdict("C", row.variant_key, {row.variant_key: [row, independent]}) is False


@pytest.mark.parametrize(("build", "reason"), [("GRCh38", "no_reference"), ("GRCh37", "unsupported")])
def test_no_sequence_no_spelling(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, build: str, reason: str
) -> None:
    spec = _spec(tmp_path, "*1,,10,94942212,A,<DEL:10>,CYP2C9\n", build=build)
    result = enrich(spec, offline=True)
    [row] = result.rows
    assert not _findings(caplog)
    assert row.alts == "<DEL:10>" and row.vrs_id is None
    assert result.spellable_deletions_not_checked == reason
    assert result.spellable_deletions == []


def test_no_deletion_needs_no_reference(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    spec = _spec(tmp_path, "*1,,10,94942212,A,<DUP:10>,CYP2C9\n")
    result = enrich(spec, offline=True)
    assert not _findings(caplog)
    assert result.spellable_deletions == []
    assert result.spellable_deletions_not_checked is None


def test_spellable_deletions_match_the_warning(
    tmp_path: Path, grch38: SequenceProxy, caplog: pytest.LogCaptureFixture
) -> None:
    starts = (_CPIC[0], _LEFT[0])
    refs = {pos: _BASES[pos - _FIRST : pos - _FIRST + 11] for pos in starts}
    rows = "".join(
        f"*{i},,10,{pos},{ref[0]},<del:10>,CYP2C9\n" for i, (pos, ref) in enumerate(refs.items(), 1)
    )
    result = enrich(_spec(tmp_path, rows), offline=True, sequences=grch38, write=False)
    details = ", ".join(f"10:{pos} <DEL:10> {ref}>{ref[0]}" for pos, ref in refs.items())
    assert _findings(caplog) == [
        f"{len(refs)} symbolic deletion(s) the reference spells at the stated anchor. "
        f"Check POS and use the spelled alleles: {details}"
    ]
    assert result.spellable_deletions == [
        SpellableDeletion(chrom="10", start=pos, token="<DEL:10>", ref=ref, alt=ref[0])
        for pos, ref in refs.items()
    ]
    assert result.spellable_deletions_not_checked is None
    for name in ("start", "ref"):  # every field is frozen; through setattr so the type check lets it be tried
        with pytest.raises(FrozenInstanceError):
            setattr(result.spellable_deletions[0], name, 0)


def test_one_capped_finding(tmp_path: Path, fasta: Path, caplog: pytest.LogCaptureFixture) -> None:
    # The shared MT FASTA also exercises the finding where the chromosome 10 file is absent.
    proxy = SequenceProxy(uri="fasta+" + fasta.as_uri(), offline=True)
    bases = _grch38_window(proxy.subsequence)("MT", 8470, 8470 + DETAIL_LIMIT + 2)
    assert bases
    lengths = range(1, DETAIL_LIMIT + 3)
    rows = "".join(f"*{n},,MT,8470,{bases[0]},<DEL:{n}>,MT-ATP8\n" for n in lengths)
    rows += f"*20,,MT,8470,{bases[0]},<del:1>,MT-ATP8\n*21,,MT,8470,{bases[0]},<DUP:2>,MT-ATP8\n"
    spec = _spec(tmp_path, rows)
    result = enrich(spec, offline=True, sequences=proxy, mint_vrs=False)
    [line] = _findings(caplog)
    details = ", ".join(f"MT:8470 <DEL:{n}> {bases[: n + 1]}>{bases[0]}" for n in lengths[:DETAIL_LIMIT])
    assert line == (
        f"{len(lengths)} symbolic deletion(s) the reference spells at the stated anchor. "
        f"Check POS and use the spelled alleles: {details} (+{len(lengths) - DETAIL_LIMIT} more)"
    )
    assert [(d.chrom, d.start, d.token, d.ref, d.alt) for d in result.spellable_deletions] == [
        ("MT", 8470, f"<DEL:{n}>", bases[: n + 1], bases[0]) for n in lengths
    ]
    assert result.spellable_deletions_not_checked is None


def test_an_unread_candidate_marks_the_list_partial(
    tmp_path: Path, fasta: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # The MT FASTA reads MT; chromosome 10's window has no file behind it, so that candidate goes unread.
    proxy = SequenceProxy(uri="fasta+" + fasta.as_uri(), offline=True)
    bases = _grch38_window(proxy.subsequence)("MT", 8470, 8471)
    assert bases
    rows = f"*1,,MT,8470,{bases[0]},<DEL:1>,MT-ATP8\n*2,,10,{_CPIC[0]},{_CPIC[2]},<DEL:10>,CYP2C9\n"
    result = enrich(_spec(tmp_path, rows), offline=True, sequences=proxy, mint_vrs=False, write=False)
    assert [(d.chrom, d.start) for d in result.spellable_deletions] == [("MT", 8470)]
    assert result.spellable_deletions_not_checked == "no_reference"


def test_a_read_candidate_the_reference_cannot_spell_is_checked(
    tmp_path: Path, fasta: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # Read, and answered: the deleted interval runs past the end of MT, so no spelling exists.
    proxy = SequenceProxy(uri="fasta+" + fasta.as_uri(), offline=True)
    length = contig_length("MT")
    assert length is not None
    bases = _grch38_window(proxy.subsequence)("MT", length - 1, length - 1)
    assert bases
    rows = f"*1,,MT,{length - 1},{bases[0]},<DEL:5>,MT-ATP8\n"
    result = enrich(_spec(tmp_path, rows), offline=True, sequences=proxy, mint_vrs=False, write=False)
    assert not _findings(caplog)
    assert result.spellable_deletions == []
    assert result.spellable_deletions_not_checked is None


@pytest.fixture
def cache(tmp_path: Path) -> Path:
    data = tmp_path / "cache/data"
    data.mkdir(parents=True)
    pl.DataFrame(
        {"id": ["rs429358"], "chrom": ["19"], "start": [44908684], "ref": ["T"], "alt": ["C"]}
    ).write_parquet(data / "chr.parquet")
    return data.parent


def test_coordinate_backfill_does_not_attribute_module_alts_to_the_cache(tmp_path: Path, cache: Path) -> None:
    spec = _spec(tmp_path, "*2,,19,44908684,T,C,APOE\n")
    [row] = enrich(spec, offline=True, ensembl_cache=cache, verify_rsids=False).rows
    assert (row.rsid, row.source) == ("rs429358", "cache")
    assert row.alts is None and row.left_aligned is None


def test_rsid_pair_keeps_the_reference_answer(tmp_path: Path, cache: Path) -> None:
    spec = _spec(tmp_path, "*2,rs429358,19,44908684,T,C,APOE\n")
    [row] = enrich(spec, offline=True, ensembl_cache=cache, verify_rsids=False).rows
    assert (row.source, row.alts) == ("cache", "C")
    baseline = (spec / "resolution.csv").read_bytes()
    first = compile_module(spec, tmp_path / "first")
    assert first.success
    enrich(spec, offline=True, ensembl_cache=cache, verify_rsids=False, rederive=True)
    second = compile_module(spec, tmp_path / "second")
    assert second.success
    assert baseline == (spec / "resolution.csv").read_bytes()
    assert (tmp_path / "first/haplotypes.parquet").read_bytes() == (
        tmp_path / "second/haplotypes.parquet"
    ).read_bytes()
