"""The typed readers keep the runtime contracts exercised by their callers."""

from dataclasses import replace
from pathlib import Path

import pytest
from just_dna_compiler import compiler
from just_dna_compiler.compiler.tables import TABLE_KINDS
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, _provisionable
from just_dna_enricher.ensembl import EnsemblResolver
from just_dna_enricher.eutils import EutilsClient, EutilsSettings
from just_dna_enricher.lookup import _alleles_of
from just_dna_enricher.net import PacingGate
from just_dna_enricher.remote import REMOTE_LANES, _read_keys
from just_dna_enricher.vrs import VrsMinter


def test_marketplace_spelling_shares_the_table_registry() -> None:
    assert compiler._TABLE_KINDS is TABLE_KINDS


def test_every_registered_provisioner_accepts_its_lane_keywords() -> None:
    assert {lane.name for lane in CACHE_LANES if _provisionable(lane)} == {
        lane.name for lane in CACHE_LANES if lane.ensure is not None
    }


def test_lane_flags_have_to_match_the_provisioner() -> None:
    plain = LANES_BY_NAME["clinvar"]
    grouped = LANES_BY_NAME["ensembl"]
    direct = LANES_BY_NAME["ipd_imgt_hla"]
    assert not _provisionable(replace(plain, ensure_takes_declared_use=True))
    assert not _provisionable(replace(grouped, per_host=True))
    assert not _provisionable(replace(direct, ensure_takes_declared_use=False))
    assert not _provisionable(replace(direct, per_host=False))


def test_provisioner_must_accept_the_actual_call() -> None:
    def needs_another_argument(required: str, *, _follow_hub: object = None) -> Path:
        return Path(required)

    assert not _provisionable(replace(LANES_BY_NAME["clinvar"], ensure=needs_another_argument))


def test_gate_can_be_replaced_and_reset() -> None:
    resolver = EnsemblResolver()
    assert resolver.gate is not None
    resolver.gate = PacingGate(0, clock=lambda: 0)
    resolver._resume_at = 1
    assert resolver._held()
    resolver.gate = None
    resolver._held()
    assert resolver.gate is not None and resolver.gate.interval == resolver.settings.interval


def test_eutils_settings_supply_the_interval_again_after_reset() -> None:
    settings = EutilsSettings(api_key="", email="")
    expected = settings.min_request_interval
    settings.min_request_interval = None
    client = EutilsClient(settings=settings)
    assert client.gate is not None and client.gate.interval == expected


def test_offline_minter_restores_its_run_proxy_after_reset() -> None:
    minter = VrsMinter(offline=True)
    minter.sequences = None
    assert minter._data_proxy() is None
    assert minter.sequences is not None and minter.sequences.offline


def test_blank_remote_chromosome_does_not_displace_a_paired_start() -> None:
    lane = REMOTE_LANES["clinvar"]
    assert _read_keys(lane, {"chrom": [" ", "chr17"], "start": [1, 2]}).positions == {"17": [2]}


def test_lane_comparison_never_turns_a_missing_chromosome_into_a_request() -> None:
    lane = REMOTE_LANES["clinvar"]
    assert _read_keys(lane, {"chrom": [None, "17"], "start": [1, 2]}, "clinvar").positions == {"17": [2]}
    with pytest.raises(ValueError, match="chrom holds only blanks"):
        _read_keys(lane, {"chrom": [" "], "start": [1]}, "clinvar")


def test_lookup_withholds_a_locus_missing_its_chromosome() -> None:
    assert _alleles_of([{"chrom": None, "start": 1, "ref": "A", "alts": "G"}]) == []
