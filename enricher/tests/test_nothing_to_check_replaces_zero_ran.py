"""RM586. Re-enriching a no-claim module corrects its old empty run in one pass."""

from pathlib import Path

import pytest
from just_dna_enricher import verification
from just_dna_enricher.enrich import enrich
from just_dna_format import verification as attestation
from just_dna_format.layout import VERIFICATION_JSON

from enricher.tests.test_clinical import _attested
from enricher.tests.test_rm518_shifted_indel_clinvar import _spec


def test_re_enrich_replaces_the_empty_run_once(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(attestation, "VERIFICATION_DIFFICULTY_BITS", 8)
    # Compare the entire file with the same checked_at and produced_at on both laps.
    now = verification.now_utc_iso()
    monkeypatch.setattr(verification, "now_utc_iso", lambda: now)
    spec = _spec(tmp_path, clin_sig="")
    path = spec / VERIFICATION_JSON
    old = verification.ran("clinical_significance", subjects=0, findings=0, source="clinvar")
    verification.record_verification([old], spec, error=ValueError)
    before = attestation.read_verification(path)
    assert before.records == [old]

    enrich(spec, offline=True)
    assert attestation.read_verification(path).module_hash == before.module_hash
    assert _attested(spec, old.check).skipped == "nothing_to_check"
    corrected = path.read_bytes()
    enrich(spec, offline=True)
    assert path.read_bytes() == corrected
