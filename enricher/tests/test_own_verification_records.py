"""RM613. A host can distinguish the answers it kept from the checks it put itself."""

from dataclasses import asdict
from pathlib import Path

import pytest
from just_dna_compiler.compiler import authored_input_entries
from just_dna_enricher import verification as writer
from just_dna_enricher.enrich import enrich
from just_dna_format import verification
from just_dna_format.layout import VERIFICATION_JSON

from enricher.tests.test_rm518_shifted_indel_clinvar import _spec


@pytest.mark.parametrize(
    "claim,verify_clinsig,reason", [("", True, "nothing_to_check"), ("benign", False, "not_requested")]
)
def test_own_records_match_a_run_without_the_upload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, claim: str, verify_clinsig: bool, reason: str
) -> None:
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)
    # Compare whole records, including checked_at, even if the two runs straddle a second.
    now = writer.now_utc_iso()
    monkeypatch.setattr(writer, "now_utc_iso", lambda: now)
    spec = _spec(tmp_path, clin_sig=claim)
    # As in hfe_hemochromatosis, a ClinVar annotation without a draft digest withholds
    # independence. Even the skip the merge hides must have its witness settled.
    (spec / "sources.csv").write_text("source,layer\nclinvar,annotation\n", encoding="utf-8")
    binding = verification.module_binding(authored_input_entries(spec))
    upload = verification.attest(
        writer.resolve_witnesses(
            [
                writer.ran("clinical_significance", subjects=999, findings=0),
                writer.ran("acmg_secondary_findings", subjects=5, findings=0),
            ],
            spec,
        ),
        binding,
        producer=writer.producer_label(),
    )
    path = spec / VERIFICATION_JSON
    bare = enrich(spec, offline=True, verify_clinsig=verify_clinsig)
    expected = verification.read_verification(path).records
    [clinical] = [r for r in expected if r.check == "clinical_significance"]
    assert clinical.skipped == reason
    assert clinical.checked_source is None

    verification.write_verification(upload, path)
    assert verification.attestation_failure(verification.read_verification(path), binding) is None
    host = enrich(spec, offline=True, verify_clinsig=verify_clinsig)
    merged = verification.read_verification(path)
    assert verification.attestation_failure(merged, binding) is None
    # Ordered equality also pins one record per check and the writer's order.
    assert host.own_verification_records == bare.own_verification_records == expected
    assert asdict(host)["own_verification_records"] == expected
    # The models are mutable, so use their complete JSON values for set subtraction.
    written = {r.model_dump_json() for r in merged.records}
    own = {r.model_dump_json() for r in host.own_verification_records}
    assert written - own == {r.model_dump_json() for r in upload.records}
    assert own - written == {clinical.model_dump_json()}

    # The same upload over a different conclusion no longer binds. Only the merge changes.
    verification.write_verification(upload, path)
    variants = spec / "variants.csv"
    variants.write_text(
        variants.read_text(encoding="utf-8").replace(",risk,c,", ",risk,edited,"), encoding="utf-8"
    )
    assert verification.module_binding(authored_input_entries(spec)) != binding
    moved = enrich(spec, offline=True, verify_clinsig=verify_clinsig)
    assert moved.own_verification_records == expected == verification.read_verification(path).records


def test_read_only_run_puts_no_records(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    result = enrich(spec, offline=True, write=False)
    assert result.own_verification_records == []
    assert not (spec / VERIFICATION_JSON).exists()
