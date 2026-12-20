"""RM527. A missing claim, a withheld question and an answered question leave distinct records."""

from pathlib import Path

import pytest
from just_dna_enricher.enrich import enrich
from just_dna_enricher.verification import ran, record_verification
from just_dna_format import verification

from enricher.tests.test_clinical import _attested
from enricher.tests.test_rm518_shifted_indel_clinvar import (
    LEFTMOST,
    _assertion_spec,
    _snapshot,
    _spec,
    _variant,
)


@pytest.fixture(autouse=True)
def _easy_work(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)


@pytest.mark.parametrize("provisioned", [True, False])
def test_no_claim_needs_no_reference(tmp_path: Path, provisioned: bool) -> None:
    spec = _spec(tmp_path, clin_sig="")
    enrich(spec, offline=True, clinvar_cache=_snapshot(tmp_path) if provisioned else None)
    record = _attested(spec, "clinical_significance")
    assert (record.skipped, record.source, record.release) == ("nothing_to_check", "clinvar", None)


def test_all_withheld_names_the_claim(tmp_path: Path) -> None:
    spec = _assertion_spec(tmp_path)
    enrich(spec, offline=True, clinvar_cache=_snapshot(tmp_path))
    record = _attested(spec, "clinical_significance")
    assert record.skipped == "unsupported"
    assert record.detail and _variant().variant_key in record.detail


@pytest.mark.parametrize("column,claim", [("clin_sig", "benign"), ("benign", "true")])
def test_a_compared_claim_counts_even_when_legacy(tmp_path: Path, column: str, claim: str) -> None:
    spec = _spec(tmp_path)
    chrom, pos, ref, alt = LEFTMOST
    (spec / "variants.csv").write_text(
        f"chrom,start,ref,alts,genotype,state,conclusion,{column}\n"
        f"{chrom},{pos},{ref},{alt},{alt}/{ref},risk,c,{claim}\n"
    )
    result = enrich(spec, offline=True, clinvar_cache=_snapshot(tmp_path))
    record = _attested(spec, "clinical_significance")
    assert record.skipped is None
    assert {c.variant_key for c in result.clin_sig_conflicts} == {_variant(locus=LEFTMOST).variant_key}
    assert record.subjects == record.findings == len(result.clin_sig_conflicts)


def test_old_empty_run_is_replaced_even_while_the_authored_bytes_bind(tmp_path: Path) -> None:
    spec = _spec(tmp_path, clin_sig="")
    snapshot = _snapshot(tmp_path)
    old = ran("clinical_significance", subjects=0, findings=0, source="clinvar", release="clinvar_2026-12-08")
    record_verification([old], spec, error=ValueError)
    enrich(spec, offline=True, clinvar_cache=snapshot)
    # RM586 lets RM527 correct the empty run without waiting for an authored edit.
    assert _attested(spec, "clinical_significance").skipped == "nothing_to_check"
    path = spec / "variants.csv"
    path.write_text(path.read_text().replace(",risk,c,", ",risk,edited,"))
    enrich(spec, offline=True, clinvar_cache=snapshot)
    assert _attested(spec, "clinical_significance").skipped == "nothing_to_check"
