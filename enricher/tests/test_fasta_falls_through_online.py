"""Online, a local FASTA reads the contigs it does not bind from seqrepo; offline it reads nothing else (RM504).

The motivating case (S183): Ensembl's GRCh38 FASTA binds 10 of 25 contigs, and an online run given it read
nothing on the other 15, so it minted fewer ids and checked fewer refs than the same run given no FASTA.
The fixture FASTA binds MT only; chromosome 7 stands for a contig it does not bind, and a stub seqrepo
answers it from recorded bases, counting what it was asked.
"""

import shutil
from pathlib import Path
from unittest.mock import Mock

import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_enricher.cpic import CpicDefiningVariant, CpicSnapshotClient
from just_dna_enricher.enrich.orchestration import enrich
from just_dna_enricher.pgx_draft import draft_gene
from just_dna_enricher.sequences import (
    SequenceProxy,
    _OnlineFastaReference,
    held_by_one_run,
    verify_reference_alleles,
)
from just_dna_enricher.vrs import VrsMinter
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vrs import refget_accession

_ROOT = Path(__file__).resolve().parents[2]
_MODULE = _ROOT / "reference_examples/mt_common_deletion"
_CHR7 = "".join("ACGTTGCAAGCT"[(i * 7) % 12] for i in range(6000))
_START = 2001  # 1-based


class _StubSeqrepo:
    """A seqrepo data proxy over recorded bases for chromosome 7, keeping every identifier it was asked."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.contigs = {f"ga4gh:{refget_accession('7')}": _CHR7}

    def get_metadata(self, identifier: str) -> dict[str, int]:
        self.asked.append(identifier)
        return {"length": len(self.contigs[identifier])}

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        self.asked.append(identifier)
        return self.contigs[identifier][start:end]


class _NoSeqrepo:
    """Stands where an online FASTA's seqrepo would; any use of it fails the test."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"seqrepo was reached ({name})")


def _seqrepo(service: object) -> SequenceProxy:
    return SequenceProxy(uri="seqrepo+file:///stub", _proxy=service)


def _online(fasta: Path, remote: object) -> SequenceProxy:
    sequences = SequenceProxy(uri="fasta+" + fasta.as_uri())
    sequences._remote = remote
    return sequences


def _mt_rows() -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(_MODULE / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    return [row for row in rows if row.vrs_id]


def _chr7_row(ref: str | None = None) -> ResolutionRow:
    return _mt_rows()[0].model_copy(
        update={"chrom": "7", "start": _START, "ref": ref or _CHR7[_START - 1], "variant_key": "7:2001"}
    )


def test_an_unbound_contig_is_read_from_seqrepo_and_both_are_named(fasta: Path) -> None:
    service = _StubSeqrepo()
    sequences = _online(fasta, _seqrepo(service))
    assert isinstance(sequences.proxy(), _OnlineFastaReference)
    wrong = "A" if _CHR7[_START - 1] != "A" else "C"
    rows = [*_mt_rows(), _chr7_row(wrong)]

    check = verify_reference_alleles(rows, sequences=sequences)

    assert (check.not_checked, check.subjects, check.unread) == (None, len(rows), 0)
    assert check.source == "fasta+seqrepo"
    assert [(m.chrom, m.claimed, m.actual) for m in check.mismatches] == [("7", wrong, _CHR7[_START - 1])]
    # Only the contig the FASTA does not bind was asked of seqrepo.
    assert set(service.asked) == {f"ga4gh:{refget_accession('7')}"}
    assert sequences.answering_source(refget_accession("MT")) == "fasta"
    assert sequences.answering_source(refget_accession("7")) == "seqrepo"


def test_reads_on_unbound_contigs_alone_are_named_seqrepo(fasta: Path) -> None:
    check = verify_reference_alleles([_chr7_row()], sequences=_online(fasta, _seqrepo(_StubSeqrepo())))
    assert (check.source, check.subjects, check.mismatches) == ("seqrepo", 1, [])


def test_an_indel_on_an_unbound_contig_is_minted_as_seqrepo_alone_mints_it(fasta: Path) -> None:
    ref = _CHR7[_START - 1]
    locus = ("7", _START, ref, ref + "T")
    expected = VrsMinter(sequences=_seqrepo(_StubSeqrepo())).mint(*locus)
    assert expected[0] is not None and expected[1] == "normalized"
    assert VrsMinter(sequences=_online(fasta, _seqrepo(_StubSeqrepo()))).mint(*locus) == expected


def test_a_digest_mismatch_falls_through_online(fasta: Path) -> None:
    with fasta.open("r+b") as stream:
        stream.readline()
        offset = stream.tell()
        first = stream.read(1)
        stream.seek(offset)
        stream.write(b"A" if first != b"A" else b"C")
    service = _StubSeqrepo()
    mt = f"ga4gh:{refget_accession('MT')}"
    service.contigs[mt] = "G" * 16569
    row = _mt_rows()[0]
    check = verify_reference_alleles([row], sequences=_online(fasta, _seqrepo(service)))
    assert (check.source, check.subjects, check.unread) == ("seqrepo", 1, 0)
    assert mt in service.asked


def test_offline_an_unbound_contig_reads_nothing_and_names_the_fasta(fasta: Path) -> None:
    sequences = SequenceProxy(uri="fasta+" + fasta.as_uri(), offline=True)
    sequences._remote = _NoSeqrepo()
    check = verify_reference_alleles([_chr7_row()], sequences=sequences, offline=True)
    assert (check.not_checked, check.subjects, check.source) == ("unreachable", 0, "fasta")
    assert check.unread_reasons == ("local FASTA: no such contig 7",)


def test_an_offline_run_given_an_online_fasta_proxy_never_reaches_seqrepo(fasta: Path) -> None:
    sequences = _online(fasta, _NoSeqrepo())
    view = held_by_one_run(sequences, offline=True)
    assert view.offline and view.local_fasta and view.uri == sequences.uri
    check = verify_reference_alleles([*_mt_rows(), _chr7_row()], sequences=view, offline=True)
    assert (check.source, check.subjects, check.unread) == ("fasta", len(_mt_rows()), 1)
    assert check.unread_reasons == ("local FASTA: no such contig 7",)


@pytest.mark.parametrize("injected", ["plain", "pre-wrapped", "subclass"])
def test_offline_reads_only_the_injected_fasta(fasta: Path, injected: str) -> None:
    class _CustomProxy(SequenceProxy):
        pass

    proxy_type = _CustomProxy if injected == "subclass" else SequenceProxy
    proxy = proxy_type(uri="fasta+" + fasta.as_uri())
    proxy._remote = _NoSeqrepo()
    view = held_by_one_run(held_by_one_run(proxy) if injected == "pre-wrapped" else proxy, offline=True)

    assert view.subsequence(refget_accession("7"), 0, 1) is None
    assert view.local_read_problem("7", "GRCh38", (0, 1)) == "local FASTA: no such contig 7"
    assert view.subsequence(refget_accession("MT"), 0, 1) == fasta.read_text().splitlines()[1][:1]
    assert held_by_one_run(view, offline=True) is view


def test_offline_view_withholds_the_online_runs_cached_answer(fasta: Path) -> None:
    service = _StubSeqrepo()
    online = held_by_one_run(_online(fasta, _seqrepo(service)))
    accession = refget_accession("7")
    assert online.subsequence(accession, 0, 1) == _CHR7[:1]
    offline = held_by_one_run(online, offline=True)
    assert offline.subsequence(accession, 0, 1) is None
    assert online.subsequence(accession, 1, 2) == _CHR7[1:2]


def test_offline_pgx_draft_withholds_notation_outside_the_injected_fasta(fasta: Path) -> None:
    variant = CpicDefiningVariant("UGT1A1", "*28", None, "2", 233760235, "TA(8)", unusable="notation")
    cpic = Mock(spec=CpicSnapshotClient, dataset=None)
    cpic.alleles_for_gene.return_value = []
    cpic.diplotypes_for_gene.return_value = []
    cpic.defining_variants.return_value = ([variant], [])
    result = draft_gene(
        fasta.parent,
        variant.gene,
        client=cpic,
        declared_use="non_commercial",
        sequences=_online(fasta, _NoSeqrepo()),
        offline=True,
    )
    assert any("local FASTA: no such contig 2" in warning for warning in result.warnings)
    assert not (fasta.parent / "haplotypes.csv").exists()


def test_enrich_offline_with_an_online_fasta_proxy_reads_the_file_only(
    fasta: Path, no_ambient_caches: Path
) -> None:
    spec = fasta.parent / "module"
    shutil.copytree(_MODULE, spec)
    result = enrich(spec, sequences=_online(fasta, _NoSeqrepo()), offline=True)
    check = result.ref_check
    assert check is not None
    assert (check.source, check.not_checked, check.mismatches) == ("fasta", None, [])
    assert check.subjects == len(_mt_rows())


def test_seqrepo_unanswered_names_both_sources(fasta: Path) -> None:
    class Silent(_StubSeqrepo):
        def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
            raise OSError("seqrepo is down")

    check = verify_reference_alleles([_chr7_row()], sequences=_online(fasta, _seqrepo(Silent())))
    assert (check.not_checked, check.source, check.unread) == ("unreachable", "fasta", 1)
    assert check.unread_reasons == (
        "local FASTA: no such contig 7, and seqrepo, read for it online, gave no bases",
    )
    minter = VrsMinter(sequences=_online(fasta, _seqrepo(Silent())))
    ref = _CHR7[_START - 1]
    assert minter.mint("7", _START, ref, ref + "T") == (None, None)
    assert "no such contig 7" in minter.why_not("7", _START, ref, ref + "T")
