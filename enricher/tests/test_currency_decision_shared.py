"""RM528: the hint and the fresh resolution row weigh the same dbSNP evidence."""

from pathlib import Path
from typing import cast

import pytest
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.ensembl import EnsemblResolver
from just_dna_enricher.lookup import lookup_variant
from just_dna_enricher.sequences import SequenceProxy

from enricher.tests.test_a_position_rsid_is_narrowed_by_the_genotype import _snapshot
from enricher.tests.test_dbsnp_history import (
    _ESUMMARY,
    _UNSUPPORTED,
    _EnsemblMiss,
    _NeverAsked,
    _RecordedSnp,
    _SnpOutage,
    spec_for,
)
from enricher.tests.test_dbsnp_history import history as history
from enricher.tests.test_dbsnp_history import resupported_source as resupported_source
from enricher.tests.test_enrich_takes_clients import _online
from enricher.tests.test_lookup import _clinvar_snapshot, _FakeEnsembl


@pytest.mark.parametrize("caller", ["enrich", "lookup_variant"])
@pytest.mark.parametrize("mode", ["up", "down", "offline"])
@pytest.mark.parametrize("resupported_source", ["dbsnp"], indirect=True)
def test_currency_placement(
    tmp_path: Path, history: Path, mode: str, caller: str, resupported_source: str
) -> None:
    site = ("6", 56464724, "T", "A")
    snap = _snapshot(tmp_path / "ens", [(*site, "rs334")])
    eutils = {"up": _RecordedSnp, "down": _SnpOutage, "offline": _NeverAsked}[mode]()
    options = {
        "offline": mode == "offline",
        "clients": LookupClients(eutils=eutils),
        "ensembl_cache": snap,
        "dbsnp_history_cache": history,
    }
    spec = spec_for(tmp_path, "rs334", genotype="A/A")
    result = _online(spec, tmp_path, verify_rsids=True, **options)
    [row] = result.rows
    expected = (row.chrom, row.start, row.ref, row.alts, row.source, row.rsid_status)
    if caller == "enrich":
        if mode == "up":
            chrom, start = _ESUMMARY["334"]["chrpos"].split(":")
            alleles = [s.split(":") for s in _ESUMMARY["334"]["spdi"].split(",")]
            alts = ",".join(sorted(a[-1] for a in alleles))
            assert expected == (chrom, int(start), alleles[0][-2], alts, resupported_source, "live")
        else:
            assert expected == (*site, "cache", "withdrawn")
        return

    hint = lookup_variant(rsid="rs334", **options)
    [locus] = hint.loci
    assert hint.rsid_status is not None
    [source] = {a.source for a in hint.alterations if a.column in locus}
    assert (
        *[locus[k] for k in ("chrom", "start", "ref", "alts")],
        source,
        hint.rsid_status.state,
    ) == expected
    assert hint.source == row.source
    assert hint.rsid_status.live_asked is {"up": True, "down": False, "offline": None}[mode]
    assert all(not a.applied for a in hint.alterations)
    [finding] = result.rsid_warnings
    assert hint.rsid_status.warning == finding.warning


@pytest.mark.parametrize("offline", [True, False])
def test_archive_supplies_missing_placement(tmp_path: Path, history: Path, offline: bool) -> None:
    options = {
        "offline": offline,
        "clients": LookupClients(ensembl=_EnsemblMiss(), eutils=_NeverAsked() if offline else _SnpOutage()),
        "dbsnp_history_cache": history,
        "ensembl_cache": _snapshot(tmp_path / "ens", [("X", 101398784, "C", "A", "rs868923658")]),
    }
    result = _online(spec_for(tmp_path, _UNSUPPORTED), tmp_path, verify_rsids=True, **options)
    [row] = result.rows
    hint = lookup_variant(rsid=_UNSUPPORTED, **options)
    assert hint.loci == [{"chrom": row.chrom, "start": row.start, "ref": row.ref, "alts": row.alts}]
    assert hint.source == row.source == "cache"
    assert any("The alleles come from dbSNP history" in f.message for f in hint.findings)
    assert hint.rsid_status is not None and hint.rsid_status.state == row.rsid_status
    [finding] = result.rsid_warnings
    assert hint.rsid_status.warning == finding.warning


def test_live_placement_shape(
    tmp_path: Path, history: Path, resupported_source: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    # With no SPDI a primary chrpos alone replaces the snapshot. An off-primary SPDI cannot.
    if resupported_source == "dbsnp":
        monkeypatch.setitem(_ESUMMARY["334"], "spdi", "")
    snap = _snapshot(tmp_path / "ens", [("6", 56464724, "T", "A", "rs334")])
    options = {
        "ensembl_cache": snap,
        "dbsnp_history_cache": history,
        "clients": LookupClients(eutils=_RecordedSnp()),
    }
    [row] = _online(spec_for(tmp_path, "rs334", genotype="A/A"), tmp_path, verify_rsids=True, **options).rows
    hint = lookup_variant(rsid="rs334", **options)
    assert hint.loci == [{"chrom": row.chrom, "start": row.start, "ref": row.ref, "alts": row.alts}]
    assert hint.source == row.source == resupported_source
    assert hint.rsid_status is not None and hint.rsid_status.state == row.rsid_status == "live"


def test_archive_indel_without_anchor_is_unchecked(history: Path) -> None:
    hint = lookup_variant(rsid="rs16636", dbsnp_history_cache=history, offline=True)
    assert not hint.loci
    assert any("dbSNP indel needs a reference anchor" in f.message for f in hint.findings)
    assert hint.source is None


def test_clinvar_source_without_a_currency_override(tmp_path: Path) -> None:
    hint = lookup_variant(rsid="rs334", clinvar_cache=_clinvar_snapshot(tmp_path), offline=True)
    assert {a.source for a in hint.alterations if a.column == "start"} == {"clinvar"}
    assert hint.source == "clinvar"


@pytest.mark.parametrize("resupported_source", ["dbsnp"], indirect=True)
def test_live_ensembl_is_checked_but_dbsnp_supplies_the_offer(history: Path, resupported_source: str) -> None:
    ensembl = _FakeEnsembl([{"chrom": "6", "start": 56464724, "ref": "T", "alts": "A"}])
    hint = lookup_variant(
        rsid="rs334",
        dbsnp_history_cache=history,
        clients=LookupClients(ensembl=ensembl, eutils=_RecordedSnp()),
    )
    assert {"ensembl-rest", "dbsnp_history", "dbsnp"} <= hint.checked
    assert {a.source for a in hint.alterations if a.column == "start"} == {resupported_source}
    assert hint.source == resupported_source


# RM623 (S235): rs16636's history record is an insertion of CTATC at NC_000006.12 interbase 26270456, so the anchor
# is the one GRCh38 base before it, read by chr6's refget id. A recorded local-FASTA proxy answers that base only.
_ANCHOR = ("SQ.0iKlIQk2oZLoeOG9P1riRU6hvL5Ux8TV", 26270455, 26270456)


class _RecordedFasta(SequenceProxy):
    """A local FASTA as the bundle carries one, recorded: it answers the anchor base only."""

    @property
    def local_fasta(self) -> bool:
        return True

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        return "A" if (accession, start, end) == _ANCHOR else None


class _Resolver:
    """What `lookup_variant` reads off a bundle's resolver: its sequence source."""

    def __init__(self, sequences: SequenceProxy) -> None:
        self.sequences = sequences


@pytest.mark.parametrize("fasta", [True, False], ids=["local-fasta", "seqrepo"])
def test_offline_lookup_reads_the_bundles_local_fasta(history: Path, fasta: bool) -> None:
    """Offline, a bundle's local FASTA anchors a history indel, as `enrich()` reads it; any other source is set
    aside, so the finding stands. Red before RM623: the bundle was never read offline."""
    proxy = _RecordedFasta(offline=True) if fasta else SequenceProxy()
    clients = LookupClients(ensembl=cast(EnsemblResolver, _Resolver(proxy)))
    hint = lookup_variant(rsid="rs16636", dbsnp_history_cache=history, offline=True, clients=clients)
    anchored = not any("dbSNP indel needs a reference anchor" in f.message for f in hint.findings)
    assert anchored is fasta
    assert bool(hint.loci) is fasta
