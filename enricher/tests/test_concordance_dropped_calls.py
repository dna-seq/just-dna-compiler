"""RM563: only a committed rewrite can drop a call from an unconsulted authority."""

import csv
import gzip
import logging
from collections import Counter
from pathlib import Path

import pytest
from just_dna_enricher.clinical import AUTHORITY_ORDER
from just_dna_enricher.concordance import AUTHORITY_CALLS_CSV, CONCORDANCE_CSV, read_recorded_calls
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.verification import DETAIL_LIMIT, examples
from just_dna_format.base import derive_variant_key
from just_dna_format.concordance import ClinSigAuthorityCallRow
from just_dna_format.layout import DERIVED_SUBDIR

from enricher.tests.test_clinical import _CHROM, _REF, _START, FIXTURE, _spec
from enricher.tests.test_clinical import snapshot as snapshot


def _record(path: Path, rows: list[ClinSigAuthorityCallRow]) -> None:
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ClinSigAuthorityCallRow.model_fields)
        if new:
            writer.writeheader()
        writer.writerows(row.model_dump() for row in rows)


def _call(key: str, genotype: str, authority: str) -> ClinSigAuthorityCallRow:
    return ClinSigAuthorityCallRow(
        variant_key=key, genotype=genotype, authority=authority, status="recorded", clin_sig="benign"
    )


def _drops(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.levelno == logging.WARNING and "dropped calls from unconsulted authorities" in r.getMessage()
    ]


@pytest.mark.parametrize("split", [False, True], ids=["root", "derived"])
def test_s208_warns_once_on_the_lap_that_drops_manual(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, split: bool
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    directory = spec / DERIVED_SUBDIR if split else spec
    directory.mkdir(exist_ok=True)
    path = directory / AUTHORITY_CALLS_CSV
    row = _call(derive_variant_key(None, _CHROM, _START, _REF, "A"), "A/T", "manual")
    _record(path, [row])

    first = enrich(spec, offline=True, clinvar_cache=snapshot)
    assert first.clin_sig_record is not None and first.clin_sig_record.calls
    assert read_recorded_calls(spec) == first.clin_sig_record.calls
    assert {r.authority for r in first.clin_sig_record.calls} == set(AUTHORITY_ORDER)
    assert {(r.variant_key, r.genotype) for r in first.clin_sig_record.calls} == {
        (row.variant_key, row.genotype)
    }
    (warning,) = _drops(caplog)
    assert "dropped calls from unconsulted authorities" in warning
    assert "manual=1" in warning and f"{row.variant_key} {row.genotype}" in warning
    assert f"overrides.csv row against {CONCORDANCE_CSV}" in warning
    assert path.is_file() and (not split or not (spec / AUTHORITY_CALLS_CSV).exists())

    caplog.clear()
    enrich(spec, offline=True, clinvar_cache=snapshot)
    assert _drops(caplog) == []


def test_counts_each_authority_and_caps_distinct_subjects(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    with gzip.open(FIXTURE, "rt") as handle:
        subjects = []
        for line in handle:
            if not line.startswith("#"):
                chrom, pos, _, ref, alt = line.split("\t")[:5]
                subjects.append((f"{chrom}:{pos}:{ref}:{alt}", f"{ref}/{alt}"))
    rows = [_call(key, genotype, "reviewer") for key, genotype in subjects]
    rows.append(_call(*subjects[0], "manual"))
    _record(spec / AUTHORITY_CALLS_CSV, rows)

    enrich(spec, offline=True, clinvar_cache=snapshot)
    (warning,) = _drops(caplog)
    assert f"{len(rows)} row(s)" in warning
    counts = Counter(r.authority for r in rows)
    assert ", ".join(f"{a}={counts[a]}" for a in sorted(counts)) in warning
    labels = sorted({f"{key} {genotype}" for key, genotype in subjects})
    assert len(labels) > DETAIL_LIMIT
    assert f"{len(labels)} subject(s) ({examples(labels)})" in warning
    assert all(label not in warning for label in labels[DETAIL_LIMIT:])


def test_a_consulted_authoritys_departure_is_silent(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "pathogenic", "A/T")
    rows = [
        _call(derive_variant_key(None, _CHROM, _START, _REF, "A"), "A/T", a.title()) for a in AUTHORITY_ORDER
    ]
    _record(spec / AUTHORITY_CALLS_CSV, rows)
    enrich(spec, offline=True, clinvar_cache=snapshot)
    assert read_recorded_calls(spec) == []
    assert _drops(caplog) == []


def test_scoped_rewrite_keeps_a_hand_row_for_a_carried_subject(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    first = enrich(spec, offline=True, clinvar_cache=snapshot)
    assert first.clin_sig_record is not None
    prior = first.clin_sig_record.calls
    manual = _call(prior[0].variant_key, prior[0].genotype, "manual")
    _record(spec / AUTHORITY_CALLS_CSV, [manual])
    with (spec / "variants.csv").open("a") as handle:
        handle.write(f"{_CHROM},{_START},{_REF},G,G/T,risk,c,likely_benign\n")
    scoped = enrich(spec, offline=True, clinvar_cache=snapshot, verify_written_only=True)
    assert scoped.clin_sig_record is not None
    assert read_recorded_calls(spec) == [*prior, manual]
    assert _drops(caplog) == []


@pytest.mark.parametrize("run", ["dry", "no_record", "strict"])
def test_a_run_without_a_commit_leaves_the_bytes_and_is_silent(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, run: str
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    path = spec / AUTHORITY_CALLS_CSV
    _record(path, [_call(derive_variant_key(None, _CHROM, _START, _REF, "A"), "A/T", "manual")])
    before = path.read_bytes()
    if run == "strict":
        variants = spec / "variants.csv"
        variants.write_text(
            variants.read_text()
            .replace("chrom,start", "rsid,chrom,start")
            .replace(f"\n{_CHROM},", f"\nrs334,{_CHROM},")
            + "rs999999999,,,,,A/G,risk,c,benign\n"
        )
        with pytest.raises(EnrichmentError, match="unresolved"):
            enrich(spec, offline=True, clinvar_cache=snapshot, mode="strict")
    else:
        result = enrich(
            spec, offline=True, clinvar_cache=snapshot, verify_clinsig=run != "no_record", write=run != "dry"
        )
        assert (result.clin_sig_record is None) == (run == "no_record")
    assert path.read_bytes() == before
    assert _drops(caplog) == []


def test_an_answered_scoped_rewrite_still_names_what_it_drops(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    first = enrich(spec, offline=True, clinvar_cache=snapshot)
    assert first.clin_sig_record is not None
    prior = first.clin_sig_record.calls[0]
    path = spec / AUTHORITY_CALLS_CSV
    _record(path, [_call(prior.variant_key, prior.genotype, "manual")])
    (spec / "overrides.csv").write_text(
        "table,subject,member,field,operation,value,reason\n"
        f"{CONCORDANCE_CSV},{prior.variant_key},{prior.genotype},opposed,update,false,reviewed\n"
    )
    result = enrich(
        spec,
        offline=True,
        clinvar_cache=snapshot,
        verify_written_only=True,
        rederive_subjects=[prior.variant_key],
    )
    assert result.answered_calls is not None and result.answered_calls.subjects == 1
    (warning,) = _drops(caplog)
    assert "manual=1" in warning


@pytest.mark.parametrize("scoped", [False, True])
def test_unreadable_calls_warn_once_and_never_report_a_partial_drop(
    snapshot: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture, scoped: bool
) -> None:
    spec = _spec(tmp_path / "spec", "benign", "A/T")
    key = derive_variant_key(None, _CHROM, _START, _REF, "A")
    (spec / "overrides.csv").write_text(
        "table,subject,member,field,operation,value,reason\n"
        f"{CONCORDANCE_CSV},{key},A/T,opposed,update,false,reviewed\n"
    )
    path = spec / AUTHORITY_CALLS_CSV
    _record(path, [_call(key, "A/T", "manual")])
    with path.open("a") as handle:
        handle.write("invalid\n")
    before = path.read_bytes()
    if scoped:
        with pytest.raises(EnrichmentError, match="line 3"):
            enrich(spec, offline=True, clinvar_cache=snapshot, verify_written_only=True)
        assert path.read_bytes() == before
    else:
        enrich(spec, offline=True, clinvar_cache=snapshot)
        assert path.read_bytes() != before
    assert len([message for message in caplog.messages if "is present but unreadable" in message]) == 1
    assert _drops(caplog) == []
