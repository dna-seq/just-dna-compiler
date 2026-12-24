"""A local reference must earn the GRCh38 accession before any caller can read it (RM385)."""

import ast
import gzip
import hashlib
import json
import os
import shutil
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from stat import S_IMODE
from typing import BinaryIO, TextIO
from unittest.mock import Mock

import polars as pl
import pytest
from ga4gh.core import digests
from just_dna_compiler.compiler import load_csv_rows
from just_dna_enricher.civic_build import GRCH38_REFSEQ_ACCESSIONS, CivicDownload
from just_dna_enricher.civic_draft import CivicDraftResult
from just_dna_enricher.cli import app
from just_dna_enricher.clinvar_gkm_build import GRCH38_ACCESSIONS
from just_dna_enricher.cpic import CpicDefiningVariant
from just_dna_enricher.cpic_notation import NOT_SPELLED_EXPLANATION, Notation, spell
from just_dna_enricher.enrich.orchestration import _grch38_window, enrich
from just_dna_enricher.ensembl import _grch38_base_reader
from just_dna_enricher.fasta import FastaConfigurationError, FastaReference, _Entry
from just_dna_enricher.pgx_draft import PgxDraftResult, _haplotype_rows, _reference_reader
from just_dna_enricher.placement import compare_placements
from just_dna_enricher.sequences import (
    SequenceProxy,
    _deletion_spelling,
    _left_align,
    _OnlineFastaReference,
    _read_exact_window,
    held_by_one_run,
    indel_spellings,
    left_normalize,
    normalize_locus,
    spelling_verdict,
    verify_reference_alleles,
)
from just_dna_enricher.verification import DETAIL_LIMIT, examples
from just_dna_enricher.vrs import VrsMinter, _WindowedReference
from just_dna_format import vrs
from just_dna_format.resolution import ResolutionRow
from just_dna_format.verification import read_verification
from just_dna_format.vrs import REFGET_GRCh38, refget_accession
from typer.testing import CliRunner

_ROOT = Path(__file__).resolve().parents[2]
_MODULE = _ROOT / "reference_examples/mt_common_deletion"


def _proxy(path: Path, *, offline: bool = True) -> SequenceProxy:
    return SequenceProxy(uri="fasta+" + path.as_uri(), offline=offline)


def _bases(path: Path) -> bytes:
    return b"".join(path.read_bytes().splitlines()[1:]).upper()


def _rows() -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(_MODULE / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    return [row for row in rows if row.vrs_id]


def _mt_deletion() -> tuple[tuple[str, int, str, str], str]:
    alleles = pl.read_parquet(_ROOT / "assets/clinvar_gkm_slice/allele.parquet").to_dicts()
    allele = next(a for a in alleles if a["name"].startswith("NC_012920") and "del" in a["name"])
    spelling = next(e["value"] for e in allele["expressions"] if e["syntax"] == "gnomad")
    chrom, start, ref, alt = spelling.split("-")
    return (chrom, int(start), ref, alt), allele["id"]


def _change_one_base(fasta: Path) -> None:
    with fasta.open("r+b") as stream:
        stream.readline()
        offset = stream.tell()
        first = stream.read(1)
        stream.seek(offset)
        stream.write(b"A" if first != b"A" else b"C")


def _mt_with_headers(fasta: Path, headers: list[str]) -> None:
    """Write the real wrapped MT bases under each header, with matching FAI byte offsets."""
    body = fasta.read_bytes().split(b"\n", 1)[1]
    index = Path(f"{fasta}.fai")
    _, length, _, bases, width = index.read_text().split()
    entries = []
    with fasta.open("wb") as stream:
        for header in headers:
            stream.write(f">{header}\n".encode())
            entries.append(f"{header.split()[0]}\t{length}\t{stream.tell()}\t{bases}\t{width}\n")
            stream.write(body)
    index.write_text("".join(entries))


@pytest.mark.parametrize("changed", [False, True], ids=["bound", "digest_mismatch"])
def test_contig_identity_and_local_read_problem(fasta: Path, changed: bool) -> None:
    sequences = _proxy(fasta)
    if changed:
        _change_one_base(fasta)
    digest = "SQ." + digests.sha512t24u(_bases(fasta))
    records = sequences.contig_identity(["chrM", "chr1"])
    assert set(records) == {"MT", "1"}
    mt = records["MT"]
    expected = REFGET_GRCh38["MT"]
    assert (mt.chrom, mt.fasta_name, mt.expected_accession, mt.found_digest) == ("MT", "MT", expected, digest)
    assert mt.status == ("digest_mismatch" if changed else "bound")
    assert (mt.found_digest == mt.expected_accession) == (not changed)
    with pytest.raises(FrozenInstanceError):
        mt.status = "absent"
    with pytest.raises(ValueError, match="status"):
        replace(mt, status="unknown")
    if changed:
        assert sequences.local_read_problem("MT", "GRCh38") == (
            f"local FASTA: MT digest mismatch (found {digest}, expected {expected})"
        )
    else:
        assert sequences.local_read_problem("MT", "GRCh38") == (
            "local FASTA: could not read the requested interval on MT"
        )
    absent = records["1"]
    assert (
        absent.chrom,
        absent.fasta_name,
        absent.expected_accession,
        absent.found_digest,
        absent.status,
    ) == (
        "1",
        None,
        REFGET_GRCh38["1"],
        None,
        "absent",
    )
    assert sequences.local_read_problem("1", "GRCh38") == "local FASTA: no such contig 1"


def test_contig_identity_full_pass_and_cache(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    counted = Mock(wraps=digests.sha512t24u)
    monkeypatch.setattr(digests, "sha512t24u", counted)
    reader = FastaReference(_proxy(fasta).uri)
    assert set(reader.contig_identity("10")) == {"10"}
    assert reader.contig_identity([]) == {}
    counted.assert_not_called()
    records = reader.contig_identity()
    assert set(records) == set(REFGET_GRCh38)
    assert {chrom for chrom, r in records.items() if r.status == "absent"} == set(REFGET_GRCh38) - {"MT"}
    assert {chrom for chrom, r in records.items() if r.status == "bound"} == {"MT"}
    assert _proxy(fasta).contig_identity() == records
    counted.assert_called_once()
    with pytest.raises(ValueError, match="outside the GRCh38 refget table"):
        reader.contig_identity(["GL000205.2"])


def test_refseq_header_binds_real_mt(fasta: Path) -> None:
    bases = _bases(fasta)
    name = "NC_012920.1"
    _mt_with_headers(fasta, [f"{name} Homo sapiens mitochondrion, complete genome"])
    proxy = _proxy(fasta)
    assert proxy.subsequence(REFGET_GRCh38["MT"], 0, len(bases)) == bases.decode()
    mt = proxy.contig_identity("MT")["MT"]
    assert (mt.fasta_name, mt.status, mt.found_digest) == (name, "bound", "SQ." + digests.sha512t24u(bases))


def test_refseq_header_and_short_name_are_ambiguous(fasta: Path) -> None:
    _mt_with_headers(fasta, ["MT", "NC_012920.1"])
    with pytest.raises(FastaConfigurationError, match="ambiguous .fai entries for MT"):
        _proxy(fasta).proxy()


def test_readers_use_the_format_refseq_table() -> None:
    assert GRCH38_ACCESSIONS is vrs.REFSEQ_GRCh38
    assert GRCH38_REFSEQ_ACCESSIONS == {
        accession: chrom for accession, chrom in vrs.REFSEQ_GRCh38.items() if chrom != "MT"
    }


def test_refseq_header_recognition_is_version_specific(fasta: Path) -> None:
    # Reuse MT sequence under every header. Only MT should bind, though every primary is present.
    _mt_with_headers(fasta, [*GRCH38_ACCESSIONS, "NC_000002.11", "GL000205.2", "KI270728.1"])
    records = _proxy(fasta).contig_identity()
    assert {r.fasta_name: r.chrom for r in records.values()} == GRCH38_ACCESSIONS
    assert {r.chrom for r in records.values() if r.status == "digest_mismatch"} == set(REFGET_GRCh38) - {"MT"}


@pytest.mark.parametrize("uri", ["seqrepo+https://example.invalid", "seqrepo+file:///unused"])
def test_non_fasta_contig_identity_withheld_without_opening_seqrepo(
    uri: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    builder = Mock(side_effect=AssertionError("identity is local FASTA only"))
    monkeypatch.setattr("just_dna_enricher.sequences.create_dataproxy", builder)
    sequences = SequenceProxy(uri=uri)
    assert sequences.contig_identity() is None
    assert sequences.contig_identity([]) is None
    builder.assert_not_called()


@pytest.mark.parametrize("offline", [True, False])
def test_real_mt_indels_and_ref(fasta: Path, offline: bool) -> None:
    sequences = held_by_one_run(_proxy(fasta, offline=offline))
    accession = refget_accession("chrM")
    bases = _bases(fasta)
    assert accession == "SQ." + digests.sha512t24u(bases)
    assert sequences.subsequence(accession, 57, 124) == bases[57:124].decode()
    rows = _rows()
    check = verify_reference_alleles(rows, sequences=sequences, offline=offline)
    assert (check.subjects, check.not_checked, check.mismatches) == (len(rows), None, [])
    minter = VrsMinter(offline=offline, sequences=sequences)
    window = _grch38_window(sequences.subsequence)
    alleles = pl.read_parquet(_ROOT / "assets/clinvar_gkm_slice/allele.parquet").to_dicts()
    expected = {}
    observed = {}
    for allele in alleles:
        expressions = {e["syntax"]: e["value"] for e in allele["expressions"] or []}
        if not expressions.get("gnomad", "").startswith("MT-"):
            continue
        chrom, pos, ref, alt = expressions["gnomad"].split("-")
        locus = (chrom, int(pos), ref, alt)
        expected[locus] = (allele["id"], "normalized")
        # SPDI supplies an independently recorded right-shifted spelling of the repeat deletion.
        _, start, deleted, inserted = expressions["spdi"].split(":")
        if deleted and inserted:
            assert left_normalize(chrom, int(start) + 1, deleted, inserted, window) == locus
        assert left_normalize(*locus, window) == locus
        observed[locus] = minter.mint(*locus)
    assert expected and observed == expected


@pytest.mark.parametrize(
    ("chrom", "reason"),
    [("MT", "digest mismatch"), ("1", "no such contig"), ("GL000205.2", "outside"), ("MT", "GRCh37")],
)
def test_local_failures_name_contig_in_check_and_minter(fasta: Path, chrom: str, reason: str) -> None:
    build = "GRCh37" if reason == "GRCh37" else "GRCh38"
    if reason == "digest mismatch":
        _change_one_base(fasta)
    sequences = _proxy(fasta)
    row = _rows()[0].model_copy(update={"chrom": chrom, "genome_build": build})
    if build == "GRCh38" and (accession := refget_accession(chrom)):
        assert sequences.subsequence(accession, row.start - 1, row.start) is None
    check = verify_reference_alleles([row], sequences=sequences, offline=True)
    assert check.not_checked == ("unsupported" if build == "GRCh37" else "unreachable")
    assert check.subjects == 0 and not check.mismatches
    detail = " ".join(check.unread_reasons)
    assert chrom in detail and reason in detail
    minter = VrsMinter(sequences=sequences, offline=True)
    assert minter.mint(chrom, row.start, row.ref, row.ref * 2, build=build) == (None, None)
    why = minter.why_not(chrom, row.start, row.ref, row.ref * 2, build=build)
    assert chrom in why and reason in why and "FASTA" in why


@pytest.mark.parametrize("fault", ["missing index", "gzip", "relative"])
def test_bad_configuration_refused_at_build(fasta: Path, fault: str) -> None:
    uri = "fasta+" + fasta.as_uri()
    if fault == "missing index":
        Path(f"{fasta}.fai").unlink()
        match = r"\.fai"
    elif fault == "gzip":
        fasta.write_bytes(gzip.compress(fasta.read_bytes()))
        match = "compressed|gzip"
    else:
        uri = "fasta+file://relative/local.fa"
        match = "absolute"
    with pytest.raises((ValueError, OSError), match=match):
        SequenceProxy(uri=uri, offline=True).proxy()


def test_bad_fasta_uri_still_refuses_a_subsequence() -> None:
    sequences = SequenceProxy(uri="fasta+file://relative/local.fa")
    with pytest.raises(FastaConfigurationError, match="expected a local absolute path"):
        sequences.subsequence(REFGET_GRCh38["MT"], 0, 1)


@pytest.mark.parametrize("compared, unread", [(True, False), (True, True), (False, False), (False, True)])
def test_reference_record_accounts_for_missing_bases(fasta: Path, compared: bool, unread: bool) -> None:
    spec = fasta.parent / "module"
    spec.mkdir()
    shutil.copy(_MODULE / "module_spec.yaml", spec)
    positions = [3243] if compared else list(range(3243, 3243 + DETAIL_LIMIT + 2))
    rows = [f"*2,MT,{pos},,G" for pos in positions]
    if compared:
        rows.extend([f"*1,MT,8993,{_bases(fasta)[8992:8993].decode()},T", "*3,MT,8470,N,G"])
    if unread:
        rows.append("*4,10,94938719,T,G")  # the local FASTA binds only MT
    (spec / "haplotypes.csv").write_text("haplotype_name,chrom,start,ref,allele\n" + "\n".join(rows) + "\n")
    result = enrich(spec, sequences=_proxy(fasta), offline=True)
    records = {r.check: r for r in read_verification(spec / "verification.json").records}
    record = records["reference_allele"]
    keys = [row.variant_key for row in result.rows if row.start in positions]
    assert {row.start for row in result.rows if not row.ref} == set(positions)
    assert (
        record.detail
        and f"{len(keys)} resolved row(s) carry no reference base and were not compared" in record.detail
    )
    assert result.ref_check and result.ref_check.missing_ref_count == len(keys)
    assert all(r.missing_ref_count is None for r in records.values() if r.check != "reference_allele")
    if not compared and unread:
        assert record.missing_ref_count is None
    else:
        assert record.missing_ref_count == len(keys)
        assert f"{record.missing_ref_count} resolved row(s)" in record.detail
    assert examples(keys) in record.detail
    assert all(key not in record.detail for key in keys[DETAIL_LIMIT:])
    if compared:
        assert (record.skipped, record.subjects, record.findings) == (None, 1, 0)
        if unread:
            assert "1 row(s) outside this denominator: their reference read failed" in record.detail
    else:
        assert record.skipped is not None
        assert "no authored ref disagreed" not in (records["genome_build_agreement"].detail or "")
        if unread:
            assert record.skipped == "unreachable" and "no such contig 10" in record.detail
        else:
            assert record.missing_ref_count == len(result.rows)
            assert record.subjects == 0
            assert record.skipped == "nothing_to_check"
            assert "no row states a reference base, so nothing was compared" in record.detail


@pytest.mark.parametrize("build, reason", [("GRCh38", "offline"), ("GRCh37", "unsupported")])
def test_missing_bases_are_known_even_without_sequence_access(build: str, reason: str) -> None:
    rows = [row.model_copy(update={"genome_build": build}) for row in _rows()]
    missing = rows[0].model_copy(update={"ref": None})
    unplaced = rows[0].model_copy(update={"ref": None, "start": None})
    check = verify_reference_alleles([*rows, missing, unplaced], offline=True)
    assert check.not_checked == reason
    assert check.missing_ref_keys == (missing.variant_key,)


def test_enrich_withholds_when_its_open_fasta_is_unlinked(fasta: Path, no_ambient_caches: Path) -> None:
    spec = fasta.parent / "module"
    shutil.copytree(_MODULE, spec)
    # The example's own record ran; a skip never displaces an earlier answer (RM72), so start without it.
    (spec / "verification.json").unlink(missing_ok=True)
    sequences = _proxy(fasta)
    assert sequences.proxy() is not None
    fasta.unlink()

    result = enrich(spec, sequences=sequences, offline=True)
    check = result.ref_check
    assert check is not None
    assert (check.source, check.not_checked, check.subjects, check.mismatches) == (
        "fasta",
        "unreachable",
        0,
        [],
    )
    assert check.unread == len(_rows())
    assert all(str(fasta) in reason and "FileNotFoundError" in reason for reason in check.unread_reasons)
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "reference_allele"
    )
    assert record.skipped == "unreachable" and "FileNotFoundError" in record.detail


def test_indel_mint_withholds_when_its_open_fasta_is_unlinked(fasta: Path) -> None:
    locus, expected = _mt_deletion()
    sequences = _proxy(fasta)
    minter = VrsMinter(sequences=sequences, offline=True)
    assert minter.mint(*locus) == (expected, "normalized")
    fasta.unlink()
    assert minter.mint(*locus) == (None, None)
    why = minter.why_not(*locus)
    assert str(fasta) in why and "FileNotFoundError" in why


@pytest.mark.parametrize("stage", ["index-stat", "first-open", "reopen", "read"])
def test_fasta_io_error_withholds_only_that_read(
    fasta: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, stage: str
) -> None:
    sequences = _proxy(fasta)
    run = held_by_one_run(sequences)
    accession = REFGET_GRCh38["MT"]
    expected = _bases(fasta).decode()
    if stage != "first-open":
        assert sequences.subsequence(accession, 0, 1) == expected[:1]
    path = Path(f"{fasta}.fai") if stage == "index-stat" else fasta
    if stage == "reopen":
        stamp = fasta.stat()
        os.utime(fasta, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 1_000_000_000))
    index_bytes = path.read_bytes() if stage == "index-stat" else None
    with monkeypatch.context() as patch:
        if stage == "index-stat":
            path.unlink()
            error = FileNotFoundError
        elif stage == "read":
            error = OSError
            patch.setattr(_Entry, "read", Mock(side_effect=error("device error")))
        else:
            error = PermissionError
            patch.setattr(Path, "open", Mock(side_effect=error("access denied")))
        start = 1 if stage == "read" else 0
        assert run.subsequence(accession, start, start + 1) is None
        assert any(
            "local FASTA read failed" in msg and str(path) in msg and error.__name__ in msg
            for msg in caplog.messages
        )
    if index_bytes is not None:
        path.write_bytes(index_bytes)
    reason = run.local_read_problem("MT", "GRCh38", (start, start + 1))
    assert str(path) in reason and error.__name__ in reason
    assert run.subsequence(accession, start, start + 1) is None
    assert run.subsequence(accession, 2, 3) == expected[2:3]
    assert sequences.subsequence(accession, start, start + 1) == expected[start : start + 1]


def test_fasta_programming_error_propagates(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sequences = _proxy(fasta)
    monkeypatch.setattr(_Entry, "read", Mock(side_effect=RuntimeError("unexpected read defect")))
    with pytest.raises(RuntimeError, match="unexpected read defect"):
        sequences.subsequence(REFGET_GRCh38["MT"], 0, 1)


def test_indel_mint_reports_the_original_metadata_error(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    locus, _ = _mt_deletion()
    sequences = _proxy(fasta)
    minter = VrsMinter(sequences=sequences, offline=True)
    with monkeypatch.context() as patch:
        patch.setattr(sequences.proxy(), "get_metadata", Mock(side_effect=PermissionError("denied")))
        assert minter.mint(*locus) == (None, None)
    why = minter.why_not(*locus)
    assert str(fasta) in why and "PermissionError" in why


def test_digests_persist_and_expire(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    counted = Mock(wraps=digests.sha512t24u)
    monkeypatch.setattr(digests, "sha512t24u", counted)
    bases = _bases(fasta)
    # Lowercase input and the UCSC spelling in the index must bind to the same GRCh38 accession.
    header, sep, body = fasta.read_bytes().partition(b"\n")
    fasta.write_bytes(header.replace(b">MT ", b">chrM ") + sep + body.lower())
    index = Path(f"{fasta}.fai")
    _, length, offset, width, stride = index.read_text().split()
    index.write_text(f"chrM\t{length}\t{int(offset) + 2}\t{width}\t{stride}\n")
    accession = refget_accession("MT")
    proxy = _proxy(fasta)
    with ThreadPoolExecutor(max_workers=4) as pool:
        slices = list(pool.map(lambda i: proxy.subsequence(accession, i, i + 5), range(70)))
    assert slices == [bases[i : i + 5].decode() for i in range(70)]
    cache = Path(f"{fasta}.refget.json")
    cache.chmod(0o644)
    first_write = cache.read_bytes()
    assert counted.call_count == 1
    assert _proxy(fasta).subsequence(accession, 5, 8) == bases[5:8].decode()
    assert counted.call_count == 1
    stat = fasta.stat()
    os.utime(fasta, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
    assert proxy.subsequence(accession, 0, 5) == bases[:5].decode()
    assert counted.call_count == 2
    assert cache.read_bytes() != first_write
    assert oct(S_IMODE(cache.stat().st_mode)) == oct(0o644)


@pytest.mark.parametrize("replace_file", [False, True], ids=["in-place", "replace"])
def test_identity_after_edit_with_restored_mtime(fasta: Path, replace_file: bool) -> None:
    uri = _proxy(fasta).uri
    reader = FastaReference(uri)
    original = reader.contig_identity("MT")["MT"]
    assert original.status == "bound"
    before = fasta.stat()
    if replace_file:
        replacement = fasta.with_suffix(".new")
        shutil.copyfile(fasta, replacement)
        _change_one_base(replacement)
        replacement.replace(fasta)
    else:
        _change_one_base(fasta)
    os.utime(fasta, ns=(before.st_atime_ns, before.st_mtime_ns))
    after = fasta.stat()
    if not replace_file and after.st_ctime_ns == before.st_ctime_ns:
        # Give a coarse filesystem clock a tick before restoring the mtime again.
        time.sleep(1.1)
        os.utime(fasta, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = fasta.stat()
        if after.st_ctime_ns == before.st_ctime_ns:
            pytest.skip("filesystem preserves ctime across this in-place edit and mtime restore")
    assert (after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns)
    assert (after.st_ino != before.st_ino) == replace_file

    observed = FastaReference(uri).contig_identity("MT")["MT"]
    assert observed.status == "digest_mismatch"
    assert observed.found_digest != original.found_digest
    assert observed.found_digest == "SQ." + digests.sha512t24u(_bases(fasta))
    assert not reader.current()


def test_old_identity_cache_rehashes_once(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    uri = _proxy(fasta).uri
    reader = FastaReference(uri)
    digest = "SQ." + digests.sha512t24u(_bases(fasta))
    stamps = {}
    for key, path in (("fasta", fasta), ("fai", reader.index)):
        stat = path.stat()
        stamps[key] = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino]
    cached = {REFGET_GRCh38["MT"]: digest}
    old_stamps = {key: stamp[:2] for key, stamp in stamps.items()}
    reader.cache.write_text(json.dumps(old_stamps | {"digests": cached}))
    counted = Mock(wraps=digests.sha512t24u)
    monkeypatch.setattr(digests, "sha512t24u", counted)

    assert FastaReference(uri).contig_identity("MT")["MT"].found_digest == digest
    counted.assert_called_once()
    assert json.loads(reader.cache.read_bytes()) == stamps | {"digests": cached}
    assert FastaReference(uri).contig_identity("MT")["MT"].found_digest == digest
    counted.assert_called_once()


def test_read_only_reference_works_in_memory(
    fasta: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    orig = fasta.parent.stat().st_mode
    fasta.parent.chmod(0o555)
    try:
        if os.access(fasta.parent, os.W_OK):
            monkeypatch.setattr("just_dna_enricher.fasta.atomic_writer", Mock(side_effect=PermissionError))
        counted = Mock(wraps=digests.sha512t24u)
        monkeypatch.setattr(digests, "sha512t24u", counted)
        bases = _bases(fasta)
        for i in (0, 1):
            assert _proxy(fasta).subsequence(refget_accession("MT"), i, i + 1) == bases[i : i + 1].decode()
        assert counted.call_count == 1
        assert not Path(f"{fasta}.refget.json").exists()
        assert len([line for line in caplog.messages if "in memory" in line]) == 1
    finally:
        fasta.parent.chmod(orig)


@pytest.mark.parametrize("uri", ["seqrepo+https://example.invalid", "seqrepo+file:///unused"])
def test_seqrepo_still_switched_off(uri: str, monkeypatch: pytest.MonkeyPatch) -> None:
    builder = Mock(side_effect=AssertionError("offline must not even build seqrepo"))
    monkeypatch.setattr("just_dna_enricher.sequences.create_dataproxy", builder)
    proxy = held_by_one_run(SequenceProxy(uri=uri, offline=True))
    assert proxy.subsequence(refget_accession("MT"), 0, 1) is None
    builder.assert_not_called()


def test_enrich_cli_attests_to_the_answering_source(fasta: Path, no_ambient_caches: Path) -> None:
    spec = fasta.parent / "module"
    shutil.copytree(_MODULE, spec)
    run = CliRunner().invoke(app, ["enrich", str(spec), "--offline", "--sequence-uri", _proxy(fasta).uri])
    assert run.exit_code == 0, (run.output, run.exception)
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "reference_allele"
    )
    assert (record.source, record.witness_source, record.subjects, record.skipped) == (
        "fasta",
        "fasta",
        len(_rows()),
        None,
    )
    assert record.missing_ref_count == 0
    assert "FASTA" in run.output and "wrong-build diagnosis" in run.output
    assert "both need a live" not in run.output


def test_unrequested_reference_check_withholds_missing_count(fasta: Path) -> None:
    spec = shutil.copytree(_MODULE, fasta.parent / "module")
    # As above: without the example's earlier record, the record read back is this run's skip.
    (spec / "verification.json").unlink(missing_ok=True)
    enrich(spec, sequences=_proxy(fasta), offline=True, verify_ref=False)
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "reference_allele"
    )
    assert record.skipped == "not_requested"
    assert record.missing_ref_count is None


def test_civic_panel_cli_passes_the_selected_sequence_source(
    fasta: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = Mock(return_value=CivicDraftResult())
    monkeypatch.setattr("just_dna_enricher.cli.panel_commands.draft_panel_from_civic", draft)
    uri = _proxy(fasta).uri
    run = CliRunner().invoke(
        app,
        [
            "draft-panel",
            str(fasta.parent),
            "--source",
            "civic",
            "--gene",
            "BRCA1",
            "--sequence-uri",
            uri,
            "--offline",
        ],
    )
    assert run.exit_code == 0, (run.output, run.exception)
    source = draft.call_args.kwargs["sequences"]
    assert (source.uri, source.offline) == (uri, True)


def test_cpic_draft_cli_shares_the_selected_sequence_source(
    fasta: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = Mock(return_value=PgxDraftResult())
    monkeypatch.setattr("just_dna_enricher.cli.authoring_commands.draft_gene", draft)
    uri = _proxy(fasta).uri
    run = CliRunner().invoke(
        app,
        [
            "draft",
            str(fasta.parent),
            "--gene",
            "CYP2C9",
            "--gene",
            "CYP2C19",
            "--sequence-uri",
            uri,
            "--offline",
        ],
    )
    assert run.exit_code == 0, (run.output, run.exception)
    first, second = (call.kwargs["sequences"] for call in draft.call_args_list)
    assert first is second and (first.uri, first.offline) == (uri, True)


def test_cpic_reads_notation_bases_from_the_local_fasta_offline(fasta: Path) -> None:
    read = _reference_reader(_proxy(fasta), offline=True)
    assert read("MT", 1, 10) == _bases(fasta)[:10].decode()


def _cpic_insertion(chrom: str, start: int, allele: str = "*2") -> CpicDefiningVariant:
    """A CPIC `INS<bases>` value, which needs the reference's anchor base to be spelled."""
    return CpicDefiningVariant("TESTG", allele, None, chrom, start, "INSA", unusable="notation")


def _not_spelled_line(warnings: list[str]) -> str:
    (line,) = [w for w in warnings if "not spelled" in w]
    return line


@pytest.mark.parametrize(
    ("variants", "changed", "reasons"),
    [
        ([_cpic_insertion("MT", 100)], True, ["MT digest mismatch"]),
        ([_cpic_insertion("2", 233760235)], False, ["no such contig 2"]),
        (
            [_cpic_insertion("MT", 100), _cpic_insertion("2", 233760235, "*3")],
            True,
            ["MT digest mismatch", "no such contig 2"],
        ),
    ],
    ids=["digest_mismatch", "absent", "two_contigs"],
)
def test_cpic_unreadable_names_what_the_local_fasta_could_not_serve(
    fasta: Path, variants: list[CpicDefiningVariant], changed: bool, reasons: list[str]
) -> None:
    """RM500 (S179): the withhold names the FASTA's own reason, after its fixed text, as CIViC's does."""
    if changed:
        _change_one_base(fasta)
    sequences = _proxy(fasta)
    unread: set[str] = set()
    rows, warnings = _haplotype_rows(
        variants, _reference_reader(sequences, offline=True, unread=unread), unread=unread
    )
    assert not rows
    line = _not_spelled_line(warnings)
    fixed, _, detail = line.partition(" The local FASTA could not serve the read: ")
    assert f"{NOT_SPELLED_EXPLANATION['reference_unreadable']}. e.g. " in fixed
    expected = sorted(
        sequences.local_read_problem(v.chrom, "GRCh38", (v.start - 1, v.start)) for v in variants
    )
    assert detail == ", ".join(expected) + "."
    assert [r for r in reasons if r in detail] == reasons
    assert [detail.index(e) for e in expected] == sorted(detail.index(e) for e in expected)


def test_cpic_unreadable_without_a_fasta_reads_as_before() -> None:
    """Offline with no FASTA nothing is read, so the line is the fixed text and nothing more."""
    variant = _cpic_insertion("2", 233760235)
    unread: set[str] = set()
    read = _reference_reader(SequenceProxy(offline=True), offline=True, unread=unread)
    _, warnings = _haplotype_rows([variant], read, unread=unread)
    assert not unread
    assert _not_spelled_line(warnings) == (
        f"TESTG: 1 defining allele(s) in CPIC's notation not spelled — "
        f"{NOT_SPELLED_EXPLANATION['reference_unreadable']}. e.g. *2=INSA."
    )


def test_cpic_spelling_on_a_bound_fasta_collects_nothing(fasta: Path) -> None:
    unread: set[str] = set()
    rows, warnings = _haplotype_rows(
        [_cpic_insertion("MT", 100)],
        _reference_reader(_proxy(fasta), offline=True, unread=unread),
        unread=unread,
    )
    assert rows and not unread
    assert not [w for w in warnings if "not spelled" in w]


def test_civic_reproduce_checks_placed_refs_through_the_selected_source(
    fasta: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def download(dest: Path, url: str) -> CivicDownload:
        shutil.copyfile(_ROOT / "assets/civic_slice" / dest.name, dest)
        return CivicDownload(dest, hashlib.sha256(dest.read_bytes()).hexdigest(), url)

    monkeypatch.setattr("just_dna_enricher.civic_build.download_civic_file", download)
    # Online, the MT-only FASTA hands the slice's other contigs to seqrepo (RM504); here it is unreachable.
    monkeypatch.setattr(
        "just_dna_enricher.sequences.create_dataproxy", Mock(side_effect=OSError("no network in this test"))
    )
    verify = Mock(wraps=verify_reference_alleles)
    monkeypatch.setattr("just_dna_enricher.cli.civic_commands.verify_reference_alleles", verify)
    uri = _proxy(fasta).uri
    run = CliRunner().invoke(
        app,
        [
            "civic",
            "reproduce",
            "--out",
            str(fasta.parent / "reproduce"),
            "--sequence-uri",
            uri,
        ],
    )
    assert run.exit_code == 0, (run.output, run.exception)
    verify.assert_called_once()
    assert verify.call_args.args[0] and verify.call_args.kwargs["sequences"].uri == uri


def test_unreachable_seqrepo_advice_differs_from_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "just_dna_enricher.sequences.create_dataproxy", Mock(side_effect=OSError("unreachable"))
    )
    minter = VrsMinter()
    assert minter.mint("MT", 7637, "GA", "G") == (None, None)
    assert "unreachable" in minter.why_not("MT", 7637, "GA", "G")
    reason = VrsMinter(offline=True).why_not("MT", 7637, "GA", "G")
    assert "--offline" in reason and "--sequence-uri" in reason


def test_vrs_mint_cli_reads_the_local_indel(fasta: Path) -> None:
    (chrom, start, ref, alt), expected_id = _mt_deletion()
    spelling = f"{chrom}-{start}-{ref}-{alt}"
    spec = fasta.parent / "module"
    shutil.copytree(_MODULE, spec)
    path = spec / "resolution.csv"
    path.write_text(
        f"variant_key,chrom,start,ref,alts,genome_build\n{spelling},{chrom},{start},{ref},{alt},GRCh38\n"
    )
    run = CliRunner().invoke(
        app, ["vrs", "mint", str(spec), "--offline", "--sequence-uri", _proxy(fasta).uri]
    )
    assert run.exit_code == 0, (run.output, run.exception)
    rows, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
    assert not errors and {row.vrs_id for row in rows} == {expected_id}
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "vrs_allele_id"
    )
    assert record.witness_source == "fasta"


def test_built_but_unreachable_sequence_service_names_the_failed_read() -> None:
    service = Mock()
    service.get_metadata.side_effect = ConnectionError("service unreachable")
    minter = VrsMinter(sequences=SequenceProxy(_proxy=service))
    assert minter.mint("MT", 7637, "GA", "G") == (None, None)
    assert "unreachable" in minter.why_not("MT", 7637, "GA", "G")


def test_changed_fasta_cannot_answer_from_a_minters_memo(fasta: Path) -> None:
    minter = VrsMinter(sequences=_proxy(fasta), offline=True)
    locus, expected_id = _mt_deletion()
    assert minter.mint(*locus) == (expected_id, "normalized")
    _change_one_base(fasta)
    assert minter.mint(*locus) == (None, None)
    assert "digest mismatch" in minter.why_not(*locus)


def test_a_partial_ref_at_the_contig_end_is_unread(fasta: Path) -> None:
    bases = _bases(fasta)
    row = _rows()[0].model_copy(update={"start": len(bases), "ref": bases[-2:].decode()})
    check = verify_reference_alleles([row], sequences=_proxy(fasta), offline=True)
    assert (check.not_checked, check.unread, check.mismatches) == ("unreachable", 1, [])


class _NoSeqrepo:
    """Stands where an online FASTA's seqrepo would; any use of it fails the test (RM504)."""

    def __getattr__(self, name: str) -> object:
        raise AssertionError(f"a bound contig reached seqrepo ({name})")


# Each raw reader and the entry point through which its caller requests a window.
_DATA_READERS = {
    SequenceProxy._subsequence: SequenceProxy.subsequence,
    _WindowedReference.get_sequence: _WindowedReference.get_sequence,
    _OnlineFastaReference.get_sequence: _OnlineFastaReference.get_sequence,
}
_WINDOW_CONSUMERS = (_left_align, indel_spellings, spell, _deletion_spelling)


def test_every_window_reader_has_a_boundary_case() -> None:
    """Cover raw data-proxy calls and functions that consume an injected window themselves."""
    source = _ROOT / "enricher/src"
    raw: set[str] = set()
    windows: set[str] = set()

    def visit(node: ast.AST, owner: str, takes_window: bool = False) -> None:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            owner = f"{owner}.{node.name}"
            takes_window = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(
                arg.arg == "read_window" for arg in (*node.args.args, *node.args.kwonlyargs)
            )
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr == "get_sequence":
                raw.add(owner)
            if (
                takes_window
                and isinstance(node.func, ast.Name)
                and node.func.id in {"read_window", "_read_exact_window"}
            ):
                windows.add(owner)
        for child in ast.iter_child_nodes(node):
            visit(child, owner, takes_window)

    for path in source.rglob("*.py"):
        module = ".".join(path.relative_to(source).with_suffix("").parts)
        visit(ast.parse(path.read_text()), module)
    assert raw == {f"{fn.__module__}.{fn.__qualname__}" for fn in _DATA_READERS}
    assert windows == {
        f"{fn.__module__}.{fn.__qualname__}" for fn in (*_WINDOW_CONSUMERS, _read_exact_window)
    }


@pytest.mark.parametrize("reader", _DATA_READERS.values(), ids=lambda fn: fn.__qualname__)
def test_every_data_proxy_reader_requires_the_whole_interval(
    fasta: Path, reader: Callable[..., object]
) -> None:
    sequences = _proxy(fasta)
    accession = REFGET_GRCh38["MT"]
    alias = f"ga4gh:{accession}"
    bases = _bases(fasta).decode()
    length = len(bases)
    invalid = ((length - 5, length + 20), (length + 29, length + 30), (-1, 1), (2, 1))
    if reader is SequenceProxy.subsequence:
        assert reader(sequences, accession, length - 5, length) == bases[-5:]
        for lo, hi in invalid:
            assert reader(sequences, accession, lo, hi) is None
        assert set(sequences._cache) == {(accession, length - 5, length)}
    elif reader is _OnlineFastaReference.get_sequence:
        # A contig the FASTA binds stays its answer online, an interval outside it included (RM504).
        online = _proxy(fasta, offline=False)
        online._remote = _NoSeqrepo()
        raw = online.proxy()
        assert isinstance(raw, _OnlineFastaReference)
        assert reader(raw, alias, length - 5, length) == bases[-5:]
        assert reader(raw, alias, length, None) == ""
        for lo, hi in invalid:
            with pytest.raises(ValueError) as exc:
                reader(raw, alias, lo, hi)
            assert "MT" in str(exc.value) and str(length) in str(exc.value)
    else:
        raw = sequences.proxy()
        window = _WindowedReference(raw, alias, 0, None, {})
        assert reader(window, alias, length - 5, length) == bases[-5:]
        assert reader(window, alias, length, None) == ""
        for lo, hi in invalid:
            with pytest.raises(ValueError) as exc:
                reader(window, alias, lo, hi)
            assert "MT" in str(exc.value) and str(length) in str(exc.value)


def test_a_short_service_read_is_retried_on_the_same_proxy(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    service = Mock()
    service.get_sequence.side_effect = [bases[-5:], bases[-25:]]
    proxy = SequenceProxy(uri="seqrepo+file:///local", _proxy=service)
    interval = (REFGET_GRCh38["MT"], len(bases) - 25, len(bases))
    assert proxy.subsequence(*interval) is None
    assert not proxy._cache
    assert proxy.subsequence(*interval) == bases[-25:]
    assert proxy.subsequence(*interval) == bases[-25:]
    assert service.get_sequence.call_count == 2


@pytest.mark.parametrize("offset", [30, 1, 0], ids=["MT-16599", "first-missing-base", "straddling-ref"])
def test_unread_mt_indel_has_no_spelling_or_placement(
    fasta: Path, offset: int, caplog: pytest.LogCaptureFixture
) -> None:
    bases = _bases(fasta).decode()
    length = len(bases)
    start = length + offset
    ref, alt = ("A", "AA") if offset else (bases[-1] + "A", bases[-1])
    sequences = _proxy(fasta)
    read = _grch38_window(sequences.subsequence)
    assert left_normalize("MT", start, ref, alt, read) is None
    assert any("MT" in msg and str(length) in msg for msg in caplog.messages)
    assert spelling_verdict("MT", start, ref, alt, read).verdict is None
    locus = {"chrom": "MT", "start": start, "ref": ref, "alts": alt}
    normalized = normalize_locus(locus, read)
    assert (normalized.loci, normalized.aligned) == ([locus], None)
    witness = {**locus, "start": start - 1}
    checked = compare_placements(
        {"rs1": [locus]},
        {"rs1": "ensembl"},
        {"clinvar": {"rs1": [witness]}},
        mint=lambda *_: None,
        read_window=read,
    )
    assert {verdict for _, verdict in checked.rows.values()} == {"undecided"}


def test_mt_reference_check_and_mint_at_the_last_base(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    length = len(bases)
    anchor = bases[-1]
    sequences = _proxy(fasta)
    row = _rows()[0].model_copy(update={"chrom": "MT", "start": length, "ref": anchor})
    over = row.model_copy(update={"ref": anchor + "A"})
    checked = verify_reference_alleles([row, over], sequences=sequences)
    assert (checked.subjects, checked.unread, checked.mismatches) == (1, 1, [])
    assert any("MT" in msg and str(length) in msg for msg in checked.unread_reasons)
    minter = VrsMinter(sequences=sequences)
    assert minter.mint("MT", length, anchor, anchor + "A")[1] == "normalized"


def test_mt_anchor_and_repeat_readers_at_the_last_base(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    length = len(bases)
    sequences = _proxy(fasta)
    read_base = _grch38_base_reader(sequences.subsequence)
    read = _reference_reader(sequences, offline=True)
    assert read_base("MT", length) == bases[-1] and read_base("MT", length + 1) is None
    assert read("MT", length - 4, length) == bases[-5:]
    assert read("MT", length - 4, length + 20) is None
    assert spell(Notation("deletion", bases[-1] + "A"), "MT", length, read) == "reference_unreadable"
    anchor = bases[-2]
    # A rightward repeat window straddles the end even though the anchor exists.
    assert indel_spellings("MT", length - 1, anchor, anchor + "A", read) is None
    assert left_normalize("MT", length, bases[-1], bases[-1] + "A", read) == (
        "MT",
        length,
        bases[-1],
        bases[-1] + "A",
    )


def test_a_short_injected_alignment_window_withholds(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    start = len(bases) - 1

    def short_read(chrom: str, first: int, last: int) -> str:
        return bases[first - 1 : last - 1]

    anchor = bases[start - 1]
    assert left_normalize("MT", start, anchor, anchor * 2, short_read) is None


def test_minter_withholds_an_unread_mt_allele_span(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    minter = VrsMinter(sequences=_proxy(fasta))
    for start, ref, alt in ((len(bases), bases[-1] + "A", bases[-1]), (len(bases) + 30, "A", "AA")):
        assert minter.mint("MT", start, ref, alt) == (None, None)
        why = minter.why_not("MT", start, ref, alt)
        assert "MT" in why and str(len(bases)) in why


def test_vrs_fallback_withholds_a_short_service_response(fasta: Path) -> None:
    bases = _bases(fasta).decode()
    alias = "ga4gh:" + REFGET_GRCh38["MT"]
    service = Mock()
    service.get_sequence.return_value = bases[-5:]
    window = _WindowedReference(service, alias, 0, None, {alias: {"length": len(bases)}})
    with pytest.raises(ValueError) as caught:
        window.get_sequence(alias, len(bases) - 5, len(bases) + 20)
    assert "MT" in str(caught.value) and str(len(bases)) in str(caught.value)


@pytest.mark.parametrize("consumer", _WINDOW_CONSUMERS)
def test_an_injected_short_window_withholds(fasta: Path, consumer: Callable[..., object]) -> None:
    bases = _bases(fasta).decode()
    start = len(bases) - 1
    anchor = bases[start - 1]

    def read_window(chrom: str, first: int, last: int) -> str:
        return bases[first - 1 : last]

    if consumer is spell:
        assert consumer(Notation("repeat", anchor, 2), "MT", start, read_window) == "reference_unreadable"
    elif consumer is indel_spellings:
        assert consumer("MT", start, anchor, anchor + "A", read_window) is None
    elif consumer is _deletion_spelling:
        assert consumer("MT", start, 1, read_window) == ((bases[-2:], anchor), True)
        assert consumer("MT", start, 1, lambda chrom, first, last: read_window(chrom, first, last - 1)) == (
            None,
            False,
        )
        assert consumer("MT", start, 2, read_window) == (None, True)
    else:
        assert consumer("MT", len(bases) + 30, "A", "AA", read_window) is None


def test_run_view_withholds_a_short_injected_subsequence(fasta: Path) -> None:
    bases = _bases(fasta).decode()

    class ClippingProxy(SequenceProxy):
        def subsequence(self, accession: str, start: int, end: int) -> str:
            return bases[start:end]

    run = held_by_one_run(ClippingProxy())
    end = len(bases)
    assert run.subsequence(REFGET_GRCh38["MT"], end - 2, end) == bases[-2:]
    assert run.subsequence(REFGET_GRCh38["MT"], end - 2, end + 1) is None


def test_parallel_contigs_hash_once_across_readers(fasta: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    expected = "SQ." + digests.sha512t24u(_bases(fasta))
    chroms = ["MT", "1"]
    _mt_with_headers(fasta, chroms)
    readers = [FastaReference(_proxy(fasta).uri) for _ in range(2)]
    together = threading.Barrier(len(chroms))
    called = []
    digest = _Entry.digest

    def concurrent(entry: _Entry, stream: BinaryIO) -> str:
        called.append(entry.name)
        together.wait(3)
        return digest(entry, stream)

    monkeypatch.setattr(_Entry, "digest", concurrent)
    with ThreadPoolExecutor(max_workers=4) as pool:
        lookups = [pool.submit(reader.contig_identity, chrom) for reader in readers for chrom in chroms]
        for lookup in lookups:
            (record,) = lookup.result().values()
            assert record.found_digest == expected
    assert sorted(called) == sorted(chroms)
    assert json.loads(readers[0].cache.read_bytes())["digests"] == {
        REFGET_GRCh38[chrom]: expected for chrom in chroms
    }


@pytest.mark.parametrize("work", ["local-build", "current", "remote-build"])
def test_proxy_memo_lock_is_free_during_reference_io(
    fasta: Path, monkeypatch: pytest.MonkeyPatch, work: str
) -> None:
    proxy = SequenceProxy() if work == "remote-build" else _proxy(fasta)
    reference = FastaReference(_proxy(fasta).uri)
    entered, resume = threading.Event(), threading.Event()

    def pause(*_: object) -> FastaReference | bool:
        entered.set()
        assert resume.wait(10)
        return True if work == "current" else reference

    if work == "current":
        reference = proxy.proxy()
        monkeypatch.setattr(reference, "current", pause)
    else:
        factory = "create_dataproxy" if work == "remote-build" else "FastaReference"
        monkeypatch.setattr("just_dna_enricher.sequences." + factory, pause)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(proxy.proxy)
        try:
            assert entered.wait(3)
            assert proxy._lock.acquire(blocking=False), work
            proxy._lock.release()
        finally:
            resume.set()
        assert result.result(3) is reference


def test_another_contig_can_hash_while_the_sidecar_is_being_written(
    fasta: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mt_with_headers(fasta, ["MT", "1"])
    reader = FastaReference(_proxy(fasta).uri)
    writing, other_hash, resume = threading.Event(), threading.Event(), threading.Event()
    dump, digest = json.dump, _Entry.digest

    def pause(value: object, handle: TextIO) -> None:
        writing.set()
        assert resume.wait(10)
        dump(value, handle)

    def observed(entry: _Entry, stream: BinaryIO) -> str:
        if entry.name == "1":
            other_hash.set()
        return digest(entry, stream)

    monkeypatch.setattr(json, "dump", pause)
    monkeypatch.setattr(_Entry, "digest", observed)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(reader.contig_identity, "MT")
        assert writing.wait(3)
        other = pool.submit(reader.contig_identity, "1")
        try:
            assert other_hash.wait(3)
        finally:
            resume.set()
        results = first.result() | other.result()
    assert json.loads(reader.cache.read_bytes())["digests"] == {
        r.expected_accession: r.found_digest for r in results.values()
    }


def test_fresh_reader_rehashes_after_removing_a_writable_sidecar(fasta: Path) -> None:
    reader = FastaReference(_proxy(fasta).uri)
    assert reader.contig_identity("MT")["MT"].status == "bound"
    stamp = fasta.stat()
    _change_one_base(fasta)
    os.utime(fasta, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    reader.cache.unlink()
    fresh = FastaReference(_proxy(fasta).uri)
    record = fresh.contig_identity("MT")["MT"]
    assert record.status == "digest_mismatch"
    assert record.found_digest == "SQ." + digests.sha512t24u(_bases(fasta))
