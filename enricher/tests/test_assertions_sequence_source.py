"""RM523. A caller's sequence source reaches the ClinVar lookup, including offline."""

from collections.abc import Callable
from pathlib import Path

import pytest
from just_dna_enricher.assertions import enrich_clinical_assertions
from just_dna_enricher.cli import app
from just_dna_enricher.clinical import compare_clin_sig, verify_clin_sig
from just_dna_enricher.enrich import enrich
from just_dna_enricher.sequences import SequenceProxy
from typer.testing import CliRunner

from enricher.tests.test_local_fasta import _bases, _mt_deletion, _proxy
from enricher.tests.test_rm518_shifted_indel_clinvar import (
    LEFTMOST,
    RecordedSequences,
    _assertion_spec,
    _assertions,
    _row,
    _snapshot,
    _spec,
    _variant,
)


@pytest.mark.parametrize("already_offline", [False, True])
def test_offline_sets_aside_a_non_fasta_proxy(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, already_offline: bool
) -> None:
    # This proxy can answer F508del, so reading it would turn the withheld question into a hit.
    spec = _assertion_spec(tmp_path)
    result = enrich_clinical_assertions(
        spec,
        offline=True,
        clinvar_cache=_snapshot(tmp_path),
        sequences=RecordedSequences(offline=already_offline),
    )
    assert "offline ignores the supplied non-FASTA sequence proxy" in caplog.text
    assert result.not_asked == [_variant().variant_key]
    assert not result.missing and not result.rows


def test_pass_reads_the_supplied_proxy(tmp_path: Path, recorded_alignment_window: None) -> None:
    spec = _assertion_spec(tmp_path)
    result = enrich_clinical_assertions(
        spec, download=False, clinvar_cache=_snapshot(tmp_path), sequences=RecordedSequences()
    )
    assert result.covered == [_variant().variant_key]


@pytest.mark.parametrize("conflicts_only", [False, True], ids=["compare", "verify"])
def test_standalone_checks_use_only_the_supplied_source(
    tmp_path: Path, recorded_alignment_window: None, conflicts_only: bool
) -> None:
    snapshot = _snapshot(tmp_path)
    variant = _variant()
    rows = [_row(variant, left_aligned=False)]
    # Without a run to supply sequence the legacy lookup asks at the recorded coordinate.
    if conflicts_only:
        assert verify_clin_sig([variant], rows, reference=snapshot) == []
        conflicts = verify_clin_sig([variant], rows, reference=snapshot, sequences=RecordedSequences())
    else:
        prior = compare_clin_sig([variant], rows, reference=snapshot)
        assert prior is not None and prior.no_record == len(rows) and not prior.not_asked
        audit = compare_clin_sig([variant], rows, reference=snapshot, sequences=RecordedSequences())
        assert audit is not None
        conflicts = audit.conflicts
    assert {(c.chrom, c.start, c.ref, c.alt) for c in conflicts} == {LEFTMOST}


def test_injected_unreadable_sequence_withholds_instead_of_reporting_absence(tmp_path: Path) -> None:
    variant = _variant()
    audit = compare_clin_sig(
        [variant],
        [_row(variant, left_aligned=False)],
        reference=_snapshot(tmp_path),
        sequences=SequenceProxy(offline=True),
    )
    assert audit is not None and not audit.no_record and not audit.compared
    assert audit.not_asked_reasons == [(variant.variant_key, "not_asked")]


@pytest.mark.parametrize("command", [True, False], ids=["cli", "pass"])
def test_offline_fasta_matches_the_enrich_cross_check(
    tmp_path: Path, fasta: Path, build_clinvar_mt: Callable[[str], Path], clinvar_mt_vcf: str, command: bool
) -> None:
    # The GKM deletion m.7639del spans a run of two As. File the test call at its VCF
    # anchor only, and author the same deletion one base to the right in the real MT bases.
    left, _ = _mt_deletion()
    chrom, pos, ref, alt = left
    shifted_ref = _bases(fasta)[pos : pos + len(ref)].decode()
    assert shifted_ref == ref[1:] * 2
    shifted_alt = shifted_ref[0]
    snapshot = build_clinvar_mt(
        clinvar_mt_vcf + f"{chrom}\t{pos}\t587691\t{ref}\t{alt}\t.\t.\tCLNSIG=Pathogenic\n"
    )
    spec = _spec(tmp_path)
    (spec / "variants.csv").write_text(
        "chrom,start,ref,alts,genotype,state,conclusion,clin_sig\n"
        f"{chrom},{pos + 1},{shifted_ref},{shifted_alt},{shifted_alt}/{shifted_ref},risk,c,benign\n"
    )
    authored = (spec / "variants.csv").read_bytes()
    run = enrich(spec, offline=True, clinvar_cache=snapshot, sequences=_proxy(fasta))
    [conflict] = run.clin_sig_conflicts
    assert (conflict.chrom, conflict.start, conflict.ref, conflict.alt) == left
    if command:
        invocation = CliRunner().invoke(
            app,
            [
                "assertions",
                str(spec),
                "--offline",
                "--clinvar-cache",
                str(snapshot),
                "--sequence-uri",
                _proxy(fasta).uri,
            ],
        )
        assert invocation.exit_code == 0, invocation.output
    else:
        enrich_clinical_assertions(spec, offline=True, clinvar_cache=snapshot, sequences=_proxy(fasta))
    [row] = _assertions(spec)
    assert (row["variant_key"], row["clin_sig"]) == (conflict.variant_key, conflict.authority_clin_sig)
    assert (row["chrom"], int(row["start"]), row["ref"], row["alt"]) == (
        chrom,
        pos + 1,
        shifted_ref,
        shifted_alt,
    )
    assert (spec / "variants.csv").read_bytes() == authored
