"""RM506: the requested rsID merged, and its final target lost support in dbSNP."""

import json
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.dbsnp_history import lookup_history
from just_dna_enricher.eutils import EutilsClient
from just_dna_format.snapshot import read_release
from just_dna_format.vrs import REFSEQ_GRCh38

from enricher.tests.test_dbsnp_history import (
    SAMPLE,
    _EnsemblMiss,
    _SnpOutage,
    records,
    sources,
    spec_for,
    targets,
)
from enricher.tests.test_dbsnp_history import history as history
from enricher.tests.test_dbsnp_history import merged_rsid_case as merged_rsid_case
from enricher.tests.test_enrich_takes_clients import _online
from enricher.tests.test_split_snapshot_per_alt import SPLIT

_PLACED = "rs698551"
_UNPLACED = "rs39616"
_PAYLOAD = json.loads((SAMPLE.parent / "dbsnp_esummary_merge_into_unsupported_payload.json").read_text())[
    "result"
]


class _RecordedMerges(EutilsClient):
    def esummary(self, db: str, ids: list[str]) -> dict[str, dict]:
        assert db == "snp"
        return {uid: _PAYLOAD[uid] for uid in ids}


def _spec(root: Path, rs: str) -> Path:
    [target] = targets(rs)
    assert str(_PAYLOAD[rs[2:]]["snp_id"]) == target[2:]
    genotype = _PAYLOAD[target[2:]]["docsum"].removeprefix("SEQ=[").removesuffix("]")
    spec = spec_for(root, rs, genotype="/".join(sorted(genotype.split("/"))))
    # The history tests' grounding citation applies to the test module. Neither target
    # supplies a study in the recorded response.
    (spec / "studies.csv").write_text("pmid\n9545397\n")
    return spec


@pytest.mark.parametrize("rs", [_PLACED, _UNPLACED])
@pytest.mark.parametrize("offline", [True, False])
def test_merge_into_unsupported(
    tmp_path: Path, history: Path, caplog: pytest.LogCaptureFixture, rs: str, offline: bool
) -> None:
    [target] = targets(rs)
    spec = _spec(tmp_path, rs)
    clients = LookupClients(ensembl=_EnsemblMiss(), eutils=_RecordedMerges())
    [row] = _online(
        spec,
        tmp_path,
        offline=offline,
        ensembl_cache=SPLIT,
        dbsnp_history_cache=history,
        clients=clients,
        verify_rsids=True,
    ).rows
    if rs == _PLACED:
        alleles = records("unsupported")[target]["unsupported_snapshot_data"]["alleles_from_previous_support"]
        [alt] = [a for a in alleles if a["inserted_sequence"] != a["deleted_sequence"]]
        assert (row.status, row.chrom, row.start, row.ref, row.alts) == (
            "resolved",
            REFSEQ_GRCh38[alt["seq_id"]],
            alt["position"] + 1,
            alt["deleted_sequence"],
            alt["inserted_sequence"],
        )
        assert (row.authority, row.source_release) == ("dbsnp", read_release(history).dataset)
        assert sources(spec)["dbsnp"] == read_release(history).dataset
    else:
        assert (row.status, row.chrom, row.start, row.ref, row.alts) == ("not_found", None, None, None, None)
    assert row.rsid_status == "withdrawn"
    # Both modes name the withdrawn target, placed or not.
    assert row.rsid_current == target
    assert (row.variant_key, row.rsid, row.source, row.dbsnp_history_release) == (
        rs,
        rs,
        "cache",
        read_release(history).dataset,
    )
    assert any(
        "dbSNP merged it into an unsupported rsID" in message and f"(1 rsID(s): {rs})" in message
        for message in caplog.messages
    )
    assert "dbSNP classifies as unsupported" not in caplog.text
    if not offline:
        other = _spec(tmp_path / "offline", rs)
        [baseline] = _online(
            other, tmp_path, offline=True, ensembl_cache=SPLIT, dbsnp_history_cache=history
        ).rows
        assert baseline == row


@pytest.mark.parametrize("rs", [_PLACED, _UNPLACED])
@pytest.mark.parametrize("strict", [False, True])
def test_compile_merge_into_unsupported(tmp_path: Path, history: Path, rs: str, strict: bool) -> None:
    spec = _spec(tmp_path, rs)
    _online(spec, tmp_path, offline=True, ensembl_cache=SPLIT, dbsnp_history_cache=history)
    built = compile_module(spec, tmp_path / "built", strict=strict)
    if rs == _UNPLACED:
        # withdrawn_key_refusals and test_withdrawn_parity require refusal in both modes.
        assert not built.success
        assert any(f"WITHDRAWN {rs}" in e for e in built.errors)
        return
    assert built.success, built.errors
    assert "rsid_retracted_but_placed" in built.warnings_summary
    assert any(rs in w and "archived dbSNP placement" in w for w in built.warnings)
    reversed_spec = reverse_module(tmp_path / "built", tmp_path / "reversed")
    again = compile_module(reversed_spec, tmp_path / "again", strict=strict)
    assert again.success, again.errors
    assert again.manifest.artifact.digest == built.manifest.artifact.digest
    assert "rsid_retracted_but_placed" in again.warnings_summary


def test_ensembl_still_places_an_ordinary_merge(
    tmp_path: Path, history: Path, merged_rsid_case: tuple[Path, Path, str, str]
) -> None:
    spec, snap, rs, target = merged_rsid_case
    [row] = _online(spec, tmp_path, offline=True, ensembl_cache=snap, dbsnp_history_cache=history).rows
    assert (row.rsid, row.rsid_current, row.rsid_status, row.status) == (rs, target, "merged", "resolved")
    assert (row.source, row.authority, row.chrom, row.start, row.ref, row.alts) == (
        "cache",
        "ensembl",
        "X",
        101398784,
        "C",
        "A",
    )


def test_targets_are_evidence_only_unless_requested(history: Path) -> None:
    asked = {_PLACED, _UNPLACED}
    answers = lookup_history(
        SPLIT,
        dict.fromkeys(sorted(asked)),
        None,
        read_base=lambda chrom, start: None,
        rejected=lambda rs, loci: False,
        dbsnp_history_cache=history,
    )
    assert answers.current == {rs: targets(rs)[0] for rs in asked}
    assert answers.withdrawn == answers.consulted == asked
    assert set(answers.loci) == {_PLACED}
    assert not answers.unanswered


@pytest.mark.parametrize("live", [False, True], ids=["outage", "confirmed-merge"])
def test_rederive_keeps_the_archived_placement(tmp_path: Path, history: Path, live: bool) -> None:
    spec = _spec(tmp_path, _PLACED)
    [first] = _online(spec, tmp_path, offline=True, ensembl_cache=SPLIT, dbsnp_history_cache=history).rows
    clients = LookupClients(ensembl=_EnsemblMiss(), eutils=_RecordedMerges() if live else _SnpOutage())
    result = _online(
        spec,
        tmp_path,
        ensembl_cache=SPLIT,
        dbsnp_history_cache=history,
        clients=clients,
        verify_rsids=True,
        rederive=True,
    )
    assert result.rows == [first]
    assert first.rsid_status == "withdrawn"
