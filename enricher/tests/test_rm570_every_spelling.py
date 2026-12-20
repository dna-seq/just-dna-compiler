"""RM570. The bases and the PubMind allele are recorded GRCh38.

The CIViC snapshot puts a refutation at either spelling of E55fs. Its evidence and the API
responses are test cases for the join, not a claim that CIViC published a refutation of E55fs.
"""

import csv
import json
from pathlib import Path

import polars as pl
import pytest
from just_dna_enricher.civic_build import CIVIC_PARQUET
from just_dna_enricher.civic_citations import (
    check_evidence_status_currency,
    draft_civic_citations,
    plan_subjects,
    read_studies,
)
from just_dna_enricher.civic_draft import draft_panel_from_civic
from just_dna_enricher.civic_identities import CIVIC_NAME_IDENTITIES
from just_dna_enricher.civic_refutation import compare_refutations
from just_dna_enricher.cli import app
from just_dna_enricher.clinical import clin_sig_concordance, concordance_notes
from just_dna_enricher.enrich import enrich
from just_dna_enricher.sequences import SequenceProxy, indel_spellings
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import VariantRow
from just_dna_format.vrs import refget_accession
from typer.testing import CliRunner

from enricher.tests.test_civic_citations import MOTIVATING_VARIANT, _authored, _body, _client, _spec
from enricher.tests.test_pubmind_concordance import _pubmind
from enricher.tests.test_rm518_shifted_indel_clinvar import _F508DEL, _NoLiveEnsembl

_Locus = tuple[str, int, str, str]
_WINDOWS = json.loads((Path(__file__).parents[2] / "assets/grch38_rm570_windows.json").read_text())["windows"]
_PM = (("1", 1014263, "AC", "A"), ("1", 1014264, "CC", "C"))
_E55 = next(i for i in CIVIC_NAME_IDENTITIES if i.name == "E55fs (c.163delG)")
_VHL = (("3", 10142008, "TG", "T"), ("3", 10142009, "GG", "G"))


def _read(chrom: str, start: int, end: int) -> str:
    for window in _WINDOWS:
        offset = start - window["start"]
        if window["chrom"] == chrom and offset >= 0 and start <= end < window["start"] + len(window["bases"]):
            return window["bases"][offset : offset + end - start + 1]
    raise AssertionError(f"outside recorded GRCh38: {chrom}:{start}-{end}")


class _Bases(SequenceProxy):
    def subsequence(self, accession: str, start: int, end: int) -> str:
        chrom = next(w["chrom"] for w in _WINDOWS if refget_accession(w["chrom"]) == accession)
        return _read(chrom, start + 1, end)


def _rows(locus: _Locus) -> tuple[VariantRow, ResolutionRow]:
    chrom, start, ref, alt = locus
    v = VariantRow(
        chrom=chrom,
        start=start,
        ref=ref,
        alts=alt,
        genotype="/".join(sorted((ref, alt))),
        clin_sig="benign",
        state="risk",
        direction="risk",
        conclusion="c",
    )
    return v, ResolutionRow(
        variant_key=v.variant_key,
        chrom=chrom,
        start=start,
        ref=ref,
        alts=alt,
        status="resolved",
        left_aligned=locus in (_PM[0], _VHL[0]),
    )


def _civic(directory: Path, locus: _Locus, *, refuting: bool = True) -> Path:
    chrom, start, ref, alt = locus
    row = {
        "chrom": chrom,
        "start": start,
        "ref": ref,
        "alt": alt,
        "variant_id": _E55.variant_id,
        "variant_name": _E55.name,
        "gene": "VHL",
        "evidence_id": 10949,
        "evidence_direction_raw": "Does Not Support" if refuting else "Supports",
        "direction": None if refuting else "risk",
        "evidence_status": "submitted",
        "rsid": None,
        "pmid": None,
        "disease": None,
        "doid": None,
        "rating": None,
        "evidence_level": "B",
        "significance_raw": "Predisposition",
        "allele_registry_id": None,
        "identity_derivation": "curated_name",
    }
    (directory / "data").mkdir(parents=True)
    pl.DataFrame([row]).write_parquet(directory / "data" / CIVIC_PARQUET)
    (directory / "release.json").write_text('{"status_basis":"accepted_and_submitted"}')
    return directory


def _clinvar(directory: Path, locus: _Locus) -> Path:
    chrom, start, ref, alt = locus
    (directory / "data").mkdir(parents=True)
    pl.DataFrame([dict(_F508DEL, chrom=chrom, start=start, ref=ref, alt=alt)]).write_parquet(
        directory / "data/chr.parquet"
    )
    return directory


@pytest.mark.parametrize("index", [0, 1])
def test_pubmind_real_call_at_either_spelling(tmp_path: Path, index: int) -> None:
    v, r = _rows(_PM[index])
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance([v], [r], reference=None, pubmind_reference=pm, read_window=_read)
    assert record is not None
    assert {(c.variant_key, c.clin_sig, c.confidence) for c in record.calls if c.authority == "pubmind"} == {
        (v.variant_key, "pathogenic", "1")
    }


@pytest.mark.parametrize("index", [0, 1])
def test_refutation_at_either_spelling(tmp_path: Path, index: int) -> None:
    snap = _civic(tmp_path, _VHL[index])
    expected_ids = pl.read_parquet(snap / "data" / CIVIC_PARQUET)["evidence_id"].to_list()
    for locus in _VHL:
        v, r = _rows(locus)
        result = compare_refutations([v], [r], reference=snap, read_window=_read)
        assert result is not None
        assert {
            (s.variant_key, e.evidence_id) for f in result.findings for s in f.subjects for e in f.refuting
        } == {(v.variant_key, str(eid)) for eid in expected_ids}


@pytest.mark.parametrize("index", [0, 1])
def test_citations_at_either_spelling(tmp_path: Path, index: int) -> None:
    snap = _civic(tmp_path / "snapshot", _VHL[index])
    body = _body(MOTIVATING_VARIANT)
    for locus in _VHL:
        v, r = _rows(locus)
        spec = _spec(tmp_path / str(v.start))
        result = draft_civic_citations(
            spec,
            variants=[v],
            resolution_rows=[r],
            reference=snap,
            client=_client({_E55.variant_id: body}),
            read_window=_read,
        )
        assert {(s.variant_id, s.route) for s in result.subjects} == {
            (_E55.variant_id, "snapshot_coordinate")
        }
        studies = read_studies(spec)
        assert studies
        assert {(s.start, s.ref, s.pmid) for s in studies} == {
            (v.start, v.ref, str(n["source"]["citationId"])) for n in body["data"]["evidenceItems"]["nodes"]
        }


@pytest.mark.parametrize("same_id", [False, True])
@pytest.mark.parametrize("opposed", [False, True])
def test_pvid_identity_and_contradiction(tmp_path: Path, same_id: bool, opposed: bool) -> None:
    v, r = _rows(_PM[0])
    rows = [
        (*_PM[0], "PVID497279", "Pathogenic", "1", "1"),
        (*_PM[1], "PVID497279" if same_id else "PV2", "Benign" if opposed else "Pathogenic", "1", "1"),
    ]
    record = clin_sig_concordance(
        [v],
        [r],
        reference=_clinvar(tmp_path / "cv", _PM[0]),
        pubmind_reference=_pubmind(tmp_path, rows),
        read_window=_read,
    )
    assert record is not None
    [call] = [c for c in record.calls if c.authority == "pubmind"]
    multi = len({(row[4], row[5]) for row in rows}) > 1
    assert (record.multi_record_subjects, record.internally_contested) == (int(multi), int(opposed))
    assert (call.clin_sig, call.confidence) == (
        "conflicting" if opposed else "pathogenic",
        None if multi else "1",
    )


def test_incomplete_lookup_is_named(tmp_path: Path) -> None:
    v, r = _rows(_PM[0])
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance([v], [r], reference=_clinvar(tmp_path / "cv", _PM[0]), pubmind_reference=pm)
    assert record is not None
    assert {c.status for c in record.calls if c.authority == "pubmind"} == {"unchecked"}
    assert any("1" in n and "not fully asked" in n for n in concordance_notes(record))
    snap = _civic(tmp_path / "snap", _VHL[1])
    result = compare_refutations([v], [r], reference=snap)
    assert result is not None and result.unmatched == 0
    assert result.not_fully_asked_keys == [v.variant_key] and result.not_fully_asked == 1
    spec = _spec(tmp_path / "spec")
    citations = draft_civic_citations(spec, variants=[v], resolution_rows=[r], reference=snap, offline=True)
    assert citations.unmapped_rows == 0
    assert any(
        "CIViC citation mapping was incomplete" in w and "not fully asked" in w and v.variant_key in w
        for w in citations.warnings
    )
    held = draft_civic_citations(
        spec,
        variants=[v],
        resolution_rows=[r],
        reference=_civic(tmp_path / "held", _PM[0]),
        client=_client({_E55.variant_id: _body(MOTIVATING_VARIANT)}),
    )
    assert held.added
    check = check_evidence_status_currency([v], [r], read_studies(spec), reference=snap)
    assert "not fully asked" in check.detail() and v.variant_key in check.detail()


def test_all_curated_indels_are_leftmost() -> None:
    for identity in CIVIC_NAME_IDENTITIES:
        locus = (identity.chrom, identity.start, identity.ref, identity.alt)
        if len(identity.ref) == len(identity.alt):
            assert identity.former_spelling is None
            continue
        spellings = indel_spellings(*locus, _read)
        if spellings is not None:
            assert locus == spellings[0], identity.name
        if identity.former_spelling is not None:
            assert spellings and identity.former_spelling in spellings[1:]


@pytest.mark.parametrize("index", [0, 1])
@pytest.mark.parametrize("bases", [False, True])
def test_redraft_preserves_existing_bytes(tmp_path: Path, index: int, bases: bool) -> None:
    spec = _spec(tmp_path / "spec")
    held = _civic(tmp_path / "old", _VHL[index], refuting=False)
    incoming = _civic(tmp_path / "new", _VHL[1 - index], refuting=False)
    reader = _Bases(offline=True) if bases else SequenceProxy(offline=True)
    first = draft_panel_from_civic(spec, snapshot=held, offline=True, sequences=reader)
    assert first.reports[0].added
    before = (spec / "variants.csv").read_bytes()
    second = draft_panel_from_civic(spec, snapshot=incoming, offline=True, sequences=reader)
    assert {o.status for o in second.reports[0].outcomes} == {"already_present"}
    assert (spec / "variants.csv").read_bytes() == before
    chrom, start, ref, alt = _VHL[0]
    different = _civic(
        tmp_path / "different", (chrom, start, _read(chrom, start, start + len(ref)), alt), refuting=False
    )
    third = draft_panel_from_civic(spec, snapshot=different, offline=True, sequences=reader)
    assert third.reports[0].added and not any("possible second spelling" in w for w in third.warnings)


def test_unresolved_redraft_names_only_a_possible_second_spelling(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    old = _civic(tmp_path / "old", _PM[1], refuting=False)
    new = _civic(tmp_path / "new", _PM[0], refuting=False)
    draft_panel_from_civic(spec, snapshot=old, offline=True)
    result = draft_panel_from_civic(spec, snapshot=new, offline=True)
    assert result.reports[0].added
    assert any("possible second spelling" in w and str(_PM[0][1]) in w for w in result.warnings)


@pytest.mark.parametrize("locus", _VHL)
def test_old_and_new_curated_coordinates_map_without_sequence(locus: _Locus) -> None:
    v, r = _rows(locus)
    subjects, unmapped = plan_subjects([v], [r], reference=None)
    assert not unmapped
    assert {s.variant_id for s in subjects} == {
        i.variant_id for i in CIVIC_NAME_IDENTITIES if i.name.startswith("E55fs")
    }


def test_uncurated_redraft_matches_by_reference(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    reader = _Bases(offline=True)
    for i, locus in enumerate(_PM):
        result = draft_panel_from_civic(
            spec, snapshot=_civic(tmp_path / str(i), locus, refuting=False), offline=True, sequences=reader
        )
    assert {o.status for o in result.reports[0].outcomes} == {"already_present"}


def test_two_curated_names_at_one_event_both_answer_without_sequence() -> None:
    names = [i for i in CIVIC_NAME_IDENTITIES if i.name in {"N150fs (c.448delA)", "N150fs (c.449del)"}]
    for i in names:
        for locus in indel_spellings(i.chrom, i.start, i.ref, i.alt, _read) or []:
            v, r = _rows(locus)
            subjects, _ = plan_subjects([v], [r], reference=None)
            assert {s.variant_id for s in subjects} == {i.variant_id for i in names}


def test_recorded_pubmind_hit_needs_no_reference(tmp_path: Path) -> None:
    v, r = _rows(_PM[1])
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance([v], [r], reference=None, pubmind_reference=pm)
    assert record is not None
    assert {(c.status, c.confidence) for c in record.calls if c.authority == "pubmind"} == {("recorded", "1")}
    assert not any("not fully asked" in note for note in concordance_notes(record))


@pytest.mark.parametrize("name", ["V155L (c.463G>C)", "F91* (c.272_273delinsAA)", "F148* (c.443_455delinsA)"])
def test_substitutions_mnvs_and_delins_need_no_bases(tmp_path: Path, name: str) -> None:
    identity = next(i for i in CIVIC_NAME_IDENTITIES if i.name == name)
    locus = (identity.chrom, identity.start, identity.ref, identity.alt)
    v, r = _rows(locus)

    def no_reads(chrom: str, start: int, end: int) -> str:
        raise AssertionError(f"{name} requested reference {chrom}:{start}-{end}")

    snap = _civic(tmp_path / "civic", locus)
    result = compare_refutations([v], [r], reference=snap, read_window=no_reads)
    assert result is not None and result.subjects == 1
    subjects, misses = plan_subjects([v], [r], reference=snap, read_window=no_reads)
    assert not misses and {s.variant_id for s in subjects} == {_E55.variant_id}
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance(
        [v], [r], reference=_clinvar(tmp_path / "cv", locus), pubmind_reference=pm, read_window=no_reads
    )
    assert record is not None
    assert {c.status for c in record.calls if c.authority == "pubmind"} == {"no_record"}


def test_a_repeat_extending_beyond_the_window_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("just_dna_enricher.sequences._LEFT_ALIGN_WINDOW", 1)
    v, r = _rows(_PM[0])
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance(
        [v], [r], reference=_clinvar(tmp_path / "cv", _PM[0]), pubmind_reference=pm, read_window=_read
    )
    assert record is not None
    assert {c.status for c in record.calls if c.authority == "pubmind"} == {"unchecked"}
    assert any("repeat extended beyond the reference window" in n for n in concordance_notes(record))


def test_locus_wide_pools_answered_alts_and_names_an_incomplete_miss(tmp_path: Path) -> None:
    chrom, start, ref, deletion = _PM[0]
    mnv = _read(chrom, start + 3, start + 4)
    v = VariantRow(
        chrom=chrom,
        start=start,
        ref=ref,
        alts=f"{deletion},{mnv}",
        genotype=f"{ref}/{ref}",
        direction="risk",
        state="risk",
        conclusion="c",
        clin_sig="benign",
    )
    r = ResolutionRow(variant_key=v.variant_key, chrom=chrom, start=start, ref=ref, alts=v.alts)
    snapshot = _civic(tmp_path / "civic", (chrom, start, ref, mnv))
    comparison = compare_refutations([v], [r], reference=snapshot)
    assert comparison is not None
    assert comparison.not_fully_asked_keys == [v.variant_key] and comparison.unmatched == 0
    # A refutation with the other ALT unknown cannot establish "without claim".
    assert comparison.findings == []
    spec = _spec(tmp_path / "spec")
    citations = draft_civic_citations(
        spec,
        variants=[v],
        resolution_rows=[r],
        reference=snapshot,
        client=_client({_E55.variant_id: _body(MOTIVATING_VARIANT)}),
    )
    assert citations.added and citations.unmapped_rows == 0
    assert any("not fully asked" in w and v.variant_key in w for w in citations.warnings)
    empty = _body(MOTIVATING_VARIANT)
    empty["data"]["evidenceItems"].update(nodes=[], totalCount=0)
    check = check_evidence_status_currency(
        [v], [r], read_studies(spec), reference=snapshot, client=_client({_E55.variant_id: empty})
    )
    assert not check.findings and "not fully asked" in check.detail()

    pm = _pubmind(tmp_path / "pm", [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance([v], [r], reference=None, pubmind_reference=pm, read_window=_read)
    assert record is not None
    assert {(c.variant_key, c.clin_sig) for c in record.calls if c.authority == "pubmind"} == {
        (v.variant_key, "pathogenic")
    }


def test_civic_evidence_ids_survive_pooling_and_currency(tmp_path: Path) -> None:
    v, r = _rows(_VHL[0])
    snap = _civic(tmp_path / "snap", _VHL[1])
    parquet = snap / "data" / CIVIC_PARQUET
    row = pl.read_parquet(parquet).row(0, named=True)
    shifted = dict(row, start=v.start, ref=v.ref, alt=v.alts)
    second_id = MOTIVATING_VARIANT
    second = dict(
        shifted, evidence_id=7134, direction="risk", evidence_direction_raw="Supports", variant_id=second_id
    )
    pl.DataFrame([row, shifted, second]).write_parquet(parquet)
    comparison = compare_refutations([v], [r], reference=snap, read_window=_read)
    assert comparison is not None
    [finding] = comparison.findings
    assert [e.evidence_id for e in finding.refuting] == [str(row["evidence_id"])]
    assert [e.evidence_id for e in finding.supporting] == [str(second["evidence_id"])]

    # Both variant ids return one of the same items. A second item for the same paper disagrees.
    original = _body(MOTIVATING_VARIANT)
    alternative = _body(MOTIVATING_VARIANT)
    nodes = alternative["data"]["evidenceItems"]["nodes"]
    nodes[1]["source"] = nodes[0]["source"]
    clients = {_E55.variant_id: original, second_id: alternative}
    spec = _spec(tmp_path / "spec")
    result = draft_civic_citations(
        spec, variants=[v], resolution_rows=[r], reference=snap, client=_client(clients), read_window=_read
    )
    assert {s.variant_id for s in result.subjects} == set(clients)
    studies = read_studies(spec)
    assert studies is not None
    pmid = nodes[0]["source"]["citationId"]
    shared = next(s for s in studies if s.pmid == pmid)
    assert shared.confidence is None
    for node in nodes:
        assert shared.conclusion.count(f"EID {node['id']} ") == 1
    assert f"CIViC variant {second_id}" in shared.conclusion
    check = check_evidence_status_currency(
        [v], [r], studies, reference=snap, client=_client(clients), read_window=_read
    )
    assert check.subjects == 1 and not check.findings


def test_clinvar_fallback_does_not_expand_pubminds_targets(tmp_path: Path) -> None:
    v, r = _rows(_PM[0])
    pm = _pubmind(tmp_path, [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    record = clin_sig_concordance(
        [v], [r], reference=_clinvar(tmp_path / "cv", _PM[1]), pubmind_reference=pm, read_window=_read
    )
    assert record is not None
    assert {(c.authority, c.status) for c in record.calls} == {
        ("pubmind", "recorded"),
        ("clinvar", "no_record"),
    }


@pytest.mark.parametrize("bases", [False, True])
def test_enrich_persists_refutation_detail_and_uses_its_run_reader(tmp_path: Path, bases: bool) -> None:
    v, _ = _rows(_PM[0])
    spec = _spec(
        tmp_path / "spec",
        variants=(
            "chrom,start,ref,alts,genotype,state,direction,conclusion,clin_sig\n"
            f"{v.chrom},{v.start},{v.ref},{v.alts},{v.genotype},risk,risk,c,benign\n"
        ),
    )
    civic = _civic(tmp_path / "snap", _PM[1])
    pm = _pubmind(tmp_path / "pm", [(*_PM[1], "PVID497279", "Pathogenic", "1", "1")])
    enrich(
        spec,
        sequences=_Bases(offline=True) if bases else None,
        offline=not bases,
        download=False,
        mint_vrs=False,
        verify_ref=False,
        use_gnomad=False,
        verify_rsids=False,
        verify_datasets=False,
        resolver=_NoLiveEnsembl() if bases else None,
        civic_cache=civic,
        pubmind_cache=pm,
        clinvar_cache=_clinvar(tmp_path / "cv", _PM[0]),
    )
    records = json.loads((spec / "verification.json").read_text())["records"]
    record = next(r for r in records if r["check"] == "published_refutation")
    assert record["findings"] == int(bases)
    assert v.variant_key in record["detail"]
    if not bases:
        assert (
            "1 subject(s) not fully asked because no complete reference window was readable"
            in record["detail"]
        )
    with (spec / "clin_sig_authority_calls.csv").open(newline="") as handle:
        assert {
            (r["variant_key"], r["status"]) for r in csv.DictReader(handle) if r["authority"] == "pubmind"
        } == {(v.variant_key, "recorded" if bases else "unchecked")}


def test_civic_cli_uses_existing_offline_switch_for_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    locus = _PM[0]
    variants, resolution = _authored(*locus)
    spec = _spec(tmp_path / "spec", variants=variants, resolution=resolution)
    snap = _civic(tmp_path / "snap", _PM[1])

    def read(self: SequenceProxy, accession: str, start: int, end: int) -> str:
        assert self.offline
        return _Bases.subsequence(self, accession, start, end)

    monkeypatch.setattr(SequenceProxy, "subsequence", read)
    run = CliRunner().invoke(app, ["civic", "citations", str(spec), "--snapshot", str(snap), "--offline"])
    assert run.exit_code == 0, run.output
    assert "1 CIViC variant(s) in scope, 0 asked" in run.output


def test_disjoint_curated_repeats_do_not_report_a_possible_second_spelling(tmp_path: Path) -> None:
    spec = _spec(tmp_path / "spec")
    first = _civic(tmp_path / "first", _VHL[0], refuting=False)
    draft_panel_from_civic(spec, snapshot=first, offline=True)
    other = next(i for i in CIVIC_NAME_IDENTITIES if i.name == "D143fs (c.430delG)")
    assert other.former_spelling
    second = _civic(tmp_path / "second", other.former_spelling, refuting=False)
    result = draft_panel_from_civic(spec, snapshot=second, offline=True)
    assert result.reports[0].added
    assert not any("possible second spelling" in w for w in result.warnings)


def test_one_pvid_with_two_depths_has_no_single_confidence(tmp_path: Path) -> None:
    v, r = _rows(_PM[0])
    rows = [(*_PM[0], "PVID497279", "Pathogenic", "1", "1"), (*_PM[1], "PVID497279", "pathogenic", "1", "2")]
    record = clin_sig_concordance(
        [v], [r], reference=None, pubmind_reference=_pubmind(tmp_path, rows), read_window=_read
    )
    assert record is not None and record.multi_record_subjects == 0
    [call] = [c for c in record.calls if c.authority == "pubmind"]
    assert call.confidence is None
    assert set(call.clin_sig_raw.split("|")) == {row[5] for row in rows}
