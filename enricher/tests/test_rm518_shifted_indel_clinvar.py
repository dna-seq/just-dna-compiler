"""RM518 (S189): a right-shifted indel is asked of ClinVar at its leftmost spelling, and a miss is named.

CFTR F508del authored right-shifted, `7:117559591 TCTT>T`, is one event with ClinVar's
`7:117559590 ATCT>A`, which carries a four-star pathogenic record. Before RM518 both the clin_sig
cross-check and the clinical-assertion pass asked at the authored spelling, found nothing, and an
authored `benign` drew no conflict while `verification.json` read as if every value had been compared.

The bases are real GRCh38, recorded in `assets/grch38_rm518_cftr_window.json`; the ClinVar record is a
snapshot in the on-disk layout `clinvar_build` writes, read through the same reader the passes use.
"""

import csv
import io
import json
import logging
from pathlib import Path

import polars as pl
import pytest
from ga4gh.vrs.dataproxy import _DataProxy
from just_dna_enricher.assertions import enrich_clinical_assertions
from just_dna_enricher.clinical import _compare_clin_sig, _leftmost_spelling, _misses_detail, compare_clin_sig
from just_dna_enricher.enrich import enrich
from just_dna_enricher.sequences import SequenceProxy, _grch38_window
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vrs import refget_accession

_ROOT = Path(__file__).resolve().parents[2]
_WINDOW = json.loads((_ROOT / "assets" / "grch38_rm518_cftr_window.json").read_text(encoding="utf-8"))
_FIRST, _BASES = _WINDOW["windows"][0]["start"], _WINDOW["windows"][0]["bases"]
_ACCESSION = refget_accession("7")

#: The two spellings of F508del (domain constants): as S189 authored it, and as ClinVar files it.
SHIFTED = ("7", 117559591, "TCTT", "T")
LEFTMOST = ("7", 117559590, "ATCT", "A")

#: ClinVar's F508del record, VCV000007105, in the snapshot's columns.
_F508DEL = {
    "chrom": "7",
    "start": 117559590,
    "ref": "ATCT",
    "alt": "A",
    "rsid": "rs113993960",
    "variation_id": "7105",
    "allele_id": "22164",
    "gene": "CFTR",
    "genes": "CFTR",
    "clin_sig": "pathogenic",
    "clin_sig_raw": "Pathogenic",
    "review_status": "practice_guideline",
    "review_stars": 4,
    "condition": "Cystic fibrosis",
    "molecular_consequence": None,
    "variant_type": None,
    "origin": None,
}

_YAML = """\
schema_version: "1.0"
module:
  name: f508del_shifted
  title: F508del
  description: fixture
  report_title: Report
genome_build: GRCh38
"""


def read(chrom: str, start: int, end: int) -> str | None:
    """1-based inclusive GRCh38 bases from the recorded window, clipped at the left edge only."""
    if chrom != "7" or end < _FIRST or end > _FIRST + len(_BASES) - 1:
        return None
    return _BASES[max(start, _FIRST) - _FIRST : end - _FIRST + 1]


class _RecordedBases(_DataProxy):
    """A `ga4gh.vrs` data proxy holding only the recorded window; any read outside it raises."""

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        lo, hi = int(start or 0) - (_FIRST - 1), int(end or 0) - (_FIRST - 1)
        if identifier != f"ga4gh:{_ACCESSION}" or lo < 0 or hi > len(_BASES) or hi < lo:
            raise ValueError(f"{identifier}:[{start},{end}) is outside the recorded window")
        return _BASES[lo:hi]

    def get_metadata(self, identifier: str) -> dict:
        if identifier != f"ga4gh:{_ACCESSION}":
            raise KeyError(identifier)
        return {"length": 10**9, "aliases": [identifier], "alphabet": "ACGT"}


class RecordedSequences(SequenceProxy):
    """The run's own proxy class, reading the recorded window instead of seqrepo or a FASTA."""

    def proxy(self) -> _DataProxy:
        return _RecordedBases()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        return read("7", start + 1, end) if accession == _ACCESSION else None


class NoSequences(SequenceProxy):
    """A run with no readable reference: every read answers nothing."""

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        return None


def _snapshot(tmp_path: Path) -> Path:
    root = tmp_path / "clinvar"
    (root / "data").mkdir(parents=True)
    pl.DataFrame([_F508DEL]).write_parquet(root / "data" / "chr.parquet")
    (root / "release.json").write_text(
        '{"clinvar_file_date": "2026-12-08", "record_count": 1}', encoding="utf-8"
    )
    return root


def _variant(clin_sig: str = "benign") -> VariantRow:
    chrom, start, ref, alt = SHIFTED
    return VariantRow(
        chrom=chrom, start=start, ref=ref, alts=alt, genotype=f"{alt}/{ref}", state="risk", conclusion="c",
        clin_sig=clin_sig,
    )  # fmt: skip


def _row(variant: VariantRow, *, left_aligned: bool | None) -> ResolutionRow:
    chrom, start, ref, alt = SHIFTED
    return ResolutionRow(
        variant_key=variant.variant_key, chrom=chrom, start=start, ref=ref, alts=alt, genome_build="GRCh38",
        source="authored", status="resolved", left_aligned=left_aligned,
    )  # fmt: skip


# ── the cross-check on its own ───────────────────────────────────────────────────────────────────


def test_the_recorded_window_holds_both_spellings_of_one_event() -> None:
    """The fixture is what the test says: deleting either spelling leaves the same sequence."""
    lo, hi = LEFTMOST[1] - 1, LEFTMOST[1] + 6
    here = read("7", lo, hi)
    assert here is not None
    for _chrom, start, ref, alt in (SHIFTED, LEFTMOST):
        i = start - lo
        assert here[i : i + len(ref)] == ref
        assert here[:i] + alt + here[i + len(ref) :] == here[:1] + "A" + "TTG", (start, ref)
    assert (
        _leftmost_spelling(_grch38_window(RecordedSequences(offline=True).subsequence))(*SHIFTED) == LEFTMOST
    )


def test_a_shifted_benign_draws_clinvars_four_star_conflict(tmp_path: Path) -> None:
    variant = _variant("benign")
    spelling = _leftmost_spelling(_grch38_window(RecordedSequences(offline=True).subsequence))
    comparison, misses = _compare_clin_sig(
        [variant], [_row(variant, left_aligned=False)], reference=_snapshot(tmp_path), spelling=spelling
    )
    assert comparison is not None
    assert (comparison.compared, comparison.no_record, misses) == (1, 0, [])
    [conflict] = comparison.conflicts
    assert (conflict.authority_clin_sig, conflict.review_stars, conflict.opposed) == ("pathogenic", 4, True)
    assert (conflict.chrom, conflict.start, conflict.ref, conflict.alt) == LEFTMOST
    assert conflict.variant_key == variant.variant_key, "the finding is about the authored row"


def test_with_no_readable_sequence_the_row_is_not_asked_and_never_compared(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    variant = _variant("benign")
    with caplog.at_level(logging.WARNING, logger="just_dna_enricher"):
        comparison, misses = _compare_clin_sig(
            [variant],
            [_row(variant, left_aligned=False)],
            reference=_snapshot(tmp_path),
            spelling=_leftmost_spelling(None),
        )
    assert any(
        "ClinVar clin_sig cross-check did not ask about 1 authored value(s)" in r.getMessage()
        for r in caplog.records
    ), "warned in both modes: nobody asked is not an archive with no record"
    assert comparison is not None
    assert (comparison.compared, comparison.no_record, comparison.conflicts) == (0, 1, [])
    assert misses == [(variant.variant_key, "not_asked")]
    detail = _misses_detail(misses)
    assert (
        detail is not None
        and "were not asked about" in detail
        and "no reference sequence was readable" in detail
    )
    assert "had no ClinVar record" not in detail, "nobody asked is not an archive with no record"


def test_an_unjudged_spelling_is_asked_as_written(tmp_path: Path) -> None:
    """Only a row the enricher judged not left-aligned is respelled; `None` is unknown, never `False`."""
    variant = _variant("benign")
    spelling = _leftmost_spelling(_grch38_window(RecordedSequences(offline=True).subsequence))
    comparison, misses = _compare_clin_sig(
        [variant], [_row(variant, left_aligned=None)], reference=_snapshot(tmp_path), spelling=spelling
    )
    assert comparison is not None and comparison.conflicts == []
    assert misses == [(variant.variant_key, "none_held")]
    assert "had no ClinVar record at their resolved coordinate" in (_misses_detail(misses) or "")


def test_the_public_comparison_still_asks_at_the_written_spelling(tmp_path: Path) -> None:
    """`compare_clin_sig` takes no sequence source and is unchanged: RM518 moves `enrich()`'s leg only."""
    variant = _variant("benign")
    comparison = compare_clin_sig(
        [variant], [_row(variant, left_aligned=False)], reference=_snapshot(tmp_path)
    )
    assert comparison is not None and (comparison.compared, comparison.no_record) == (0, 1)


# ── through enrich(): the conflict and the record ───────────────────────────────────────────────


def _spec(tmp_path: Path, clin_sig: str = "benign") -> Path:
    spec = tmp_path / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    chrom, start, ref, alt = SHIFTED
    (spec / "variants.csv").write_text(
        "chrom,start,ref,alts,genotype,state,conclusion,clin_sig\n"
        f"{chrom},{start},{ref},{alt},{alt}/{ref},risk,c,{clin_sig}\n",
        encoding="utf-8",
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs113993960,2475911\n", encoding="utf-8")
    return spec


def _record(spec: Path, check: str) -> dict:
    doc = json.loads((spec / VERIFICATION_JSON).read_text(encoding="utf-8"))
    return {r["check"]: r for r in doc["records"]}[check]


class _NoLiveEnsembl:
    def resolve_rsid(self, rsid: str):
        raise AssertionError(f"live Ensembl asked about {rsid}")

    def resolve_rsid_rest(self, rsid: str):
        return None, None

    def close(self) -> None:
        return None


def _enrich(spec: Path, clinvar: Path, monkeypatch: pytest.MonkeyPatch):
    """Online, so the run reads its proxy (`offline` outranks an injected one, RM404), with every fetch off."""
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", RecordedSequences)
    return enrich(
        spec, clinvar_cache=clinvar, download=False, use_gnomad=False, verify_ref=False, verify_rsids=False,
        verify_datasets=False, resolver=_NoLiveEnsembl(),
    )  # fmt: skip


def test_s189_through_enrich_the_shifted_benign_is_a_conflict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _spec(tmp_path, "benign")
    result = _enrich(spec, _snapshot(tmp_path), monkeypatch)
    [row] = list(csv.DictReader(io.StringIO((spec / "resolution.csv").read_text(encoding="utf-8"))))
    assert (row["start"], row["ref"], row["alts"], row["left_aligned"]) == (
        "117559591",
        "TCTT",
        "T",
        "false",
    ), "the authored spelling is recorded as written and judged not left-aligned"
    [conflict] = result.clin_sig_conflicts
    assert (conflict.authority_clin_sig, conflict.review_stars, conflict.opposed) == ("pathogenic", 4, True)
    record = _record(spec, "clinical_significance")
    assert (record["subjects"], record["findings"]) == (1, 1)
    assert "1 opposed" in record["detail"] and "no ClinVar record" not in record["detail"]


def test_a_value_clinvar_holds_nothing_for_is_named_in_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Part 1: `subjects` counts the compared values, so a miss is said in `detail` or nowhere."""
    spec = _spec(tmp_path, "benign")
    empty = tmp_path / "empty"
    (empty / "data").mkdir(parents=True)
    pl.DataFrame([_F508DEL]).clear().write_parquet(empty / "data" / "chr.parquet")
    (empty / "release.json").write_text(
        '{"clinvar_file_date": "2026-12-08", "record_count": 0}', encoding="utf-8"
    )
    _enrich(spec, empty, monkeypatch)
    record = _record(spec, "clinical_significance")
    assert (record["subjects"], record["findings"]) == (0, 0)
    variant_key = _variant().variant_key
    assert record["detail"] == (
        "1 authored clin_sig value(s) had no ClinVar record at their resolved coordinate, so they were not "
        f"compared: {variant_key}"
    )


# ── the clinical-assertion pass ─────────────────────────────────────────────────────────────────


def _assertion_spec(tmp_path: Path, *, existing: str | None = None) -> Path:
    spec = _spec(tmp_path)
    chrom, start, ref, alt = SHIFTED
    key = _variant().variant_key
    (spec / "resolution.csv").write_text(
        "variant_key,chrom,start,ref,alts,genome_build,locus_index,source,status,fetched_at,left_aligned\n"
        f"{key},{chrom},{start},{ref},{alt},GRCh38,0,authored,resolved,,false\n",
        encoding="utf-8",
    )
    if existing is not None:
        (spec / "clinical_assertions.csv").write_text(existing, encoding="utf-8")
    return spec


def _assertions(spec: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO((spec / "clinical_assertions.csv").read_text(encoding="utf-8"))))


def test_the_assertion_pass_finds_the_record_and_keeps_the_authored_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("just_dna_enricher.assertions.SequenceProxy", RecordedSequences)
    spec = _assertion_spec(tmp_path)
    result = enrich_clinical_assertions(spec, offline=True, clinvar_cache=_snapshot(tmp_path))
    [row] = _assertions(spec)
    assert (row["status"], row["clin_sig"], row["review_stars"], row["variation_id"]) == (
        "resolved", "pathogenic", "4", "7105",
    )  # fmt: skip
    assert (row["variant_key"], row["start"], row["ref"], row["alt"]) == (
        _variant().variant_key, "117559591", "TCTT", "T",
    ), "the row joins the module as authored; only the question moved"  # fmt: skip
    assert result.covered == [_variant().variant_key] and result.missing == []


def test_a_recorded_not_found_is_withdrawn_once_the_record_is_found(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The consumer's real prior state: 0.10 asked at the shifted spelling and wrote `not_found`."""
    monkeypatch.setattr("just_dna_enricher.assertions.SequenceProxy", RecordedSequences)
    key = _variant().variant_key
    spec = _assertion_spec(
        tmp_path,
        existing=(
            "variant_key,chrom,start,ref,alt,genome_build,dataset,source,status\n"
            f"{key},7,117559591,TCTT,T,GRCh38,clinvar_2026-12-08,clinvar,not_found\n"
        ),
    )
    enrich_clinical_assertions(spec, offline=True, clinvar_cache=_snapshot(tmp_path))
    assert [(r["status"], r["variation_id"]) for r in _assertions(spec)] == [("resolved", "7105")]


def test_with_no_sequence_a_first_run_writes_no_row(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("just_dna_enricher.assertions.SequenceProxy", NoSequences)
    spec = _assertion_spec(tmp_path)
    result = enrich_clinical_assertions(spec, offline=True, clinvar_cache=_snapshot(tmp_path))
    assert result.rows == [] and result.missing == [] and result.covered == []
    assert not (spec / "clinical_assertions.csv").exists(), "never a `not_found` nobody established"


def test_with_no_sequence_nothing_is_asked_and_lap_one_rows_survive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr("just_dna_enricher.assertions.SequenceProxy", RecordedSequences)
    spec = _assertion_spec(tmp_path)
    snapshot = _snapshot(tmp_path)
    enrich_clinical_assertions(spec, offline=True, clinvar_cache=snapshot)
    lap_one = (spec / "clinical_assertions.csv").read_bytes()

    monkeypatch.setattr("just_dna_enricher.assertions.SequenceProxy", NoSequences)
    with caplog.at_level(logging.WARNING, logger="just_dna_enricher"):
        result = enrich_clinical_assertions(spec, offline=True, clinvar_cache=snapshot)
    assert (spec / "clinical_assertions.csv").read_bytes() == lap_one
    assert result.missing == [], "not asked is not missing"
    assert any(
        "Clinical-assertion pass did not ask ClinVar about 1 allele(s)" in r.getMessage()
        for r in caplog.records
    )
