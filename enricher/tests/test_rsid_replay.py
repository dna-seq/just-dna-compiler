"""RM633: each completed dbSNP answer keeps the source of its first read."""

from collections.abc import Sequence
from pathlib import Path

import httpx
import pytest
from just_dna_enricher.answer_store import AnswerStore
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.eutils import EutilsClient
from just_dna_enricher.identifiers import _check_rsids_with_history, check_rsids, classify_rsid
from pydantic.config import JsonDict

from enricher.tests.test_answer_store import _SUMMARIES, Eutils
from enricher.tests.test_answer_store import store as store
from enricher.tests.test_dbsnp_history import _UNSUPPORTED, _NeverAsked, targets
from enricher.tests.test_dbsnp_history import history as history
from enricher.tests.test_merge_into_unsupported import _PAYLOAD, _PLACED, _UNPLACED
from enricher.tests.test_placement_witness import GENOTYPES, _Dbsnp, _enrich, _spec


@pytest.mark.parametrize("warm", ["none", "some", "all"])
def test_each_answer_names_its_source(store: Path, warm: str) -> None:
    server = Eutils()
    uids = _SUMMARIES["snp"]["uids"]
    stored = {"none": [], "some": uids[1::2], "all": uids}[warm]
    with server.client() as client:
        client.esummary("snp", stored)
        server.asked.clear()
        answers = check_rsids([f"rs{uid}" for uid in uids], client=client)
    fetched = [uid for uid in uids if uid not in stored]
    assert server.asked == [("einfo.fcgi", "snp", "")] + (
        [("esummary.fcgi", "snp", ",".join(fetched))] if fetched else []
    )
    assert {(s.rsid, s.replayed, s.live_asked) for s in answers} == {
        (f"rs{uid}", uid in stored, True) for uid in uids
    }


def test_summary_returns_only_the_uids_read_from_storage(store: Path) -> None:
    uids = _SUMMARIES["snp"]["uids"]
    with Eutils().client() as client:
        client.esummary("snp", uids[::2])
        result = client.esummary("snp", uids, with_replay=True)
        assert result.replayed_uids == set(uids[::2])
        assert result.records == {uid: _SUMMARIES["snp"][uid] for uid in uids}
        assert client.esummary("snp", [], with_replay=True).replayed_uids == set()


def test_an_injected_client_can_forward_the_replay_request(store: Path) -> None:
    class ForwardingClient(EutilsClient):
        def esummary(
            self, db: str, ids: list[str], *, with_replay: bool = False
        ) -> dict[str, JsonDict] | EutilsClient._Summary:
            return inner.esummary(db, ids, with_replay=with_replay)

    uid = _SUMMARIES["snp"]["uids"][0]
    with Eutils().client() as inner:
        inner.esummary("snp", [uid])
        [status] = check_rsids([f"rs{uid}"], client=ForwardingClient())
    assert status.replayed is True


@pytest.mark.parametrize("offline", [True, False])
def test_no_completed_batch_withholds_even_a_partial_store_hit(
    store: Path, history: Path, offline: bool
) -> None:
    rsids = [_UNSUPPORTED, "rs869312410"]
    server = Eutils()
    with server.client() as client:
        client.esummary("snp", [_UNSUPPORTED.removeprefix("rs")])
        server.asked.clear()
        server.reply = lambda request: httpx.Response(403)
        batch = _check_rsids_with_history(
            rsids,
            client=_NeverAsked() if offline else client,
            dbsnp_history_cache=history,
            ask_live=not offline,
        )
    assert server.asked == (
        [] if offline else [("einfo.fcgi", "snp", ""), ("esummary.fcgi", "snp", rsids[1].removeprefix("rs"))]
    )
    assert batch.statuses.keys() == set(rsids)
    for status in batch.statuses.values():
        assert status.live_asked is (None if offline else False)
        assert status.replayed is None


def test_classification_without_a_batch_has_no_source() -> None:
    uid = _SUMMARIES["snp"]["uids"][0]
    assert classify_rsid(f"rs{uid}", _SUMMARIES["snp"][uid]).replayed is None


@pytest.mark.parametrize("replacement", ["hint", "placement", "recorded withdrawal"])
def test_history_replacements_keep_the_original_source(
    replacement: str, store: Path, history: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(_SUMMARIES, "snp", _PAYLOAD)
    rsids = [_PLACED, _UNPLACED]
    with Eutils().client() as client:
        client.esummary("snp", [_PLACED.removeprefix("rs")])
        batch = _check_rsids_with_history(
            rsids,
            client=client,
            dbsnp_history_cache=history,
            recorded_withdrawn=rsids if replacement == "recorded withdrawal" else (),
        )
    if replacement == "hint":
        for rs in rsids:
            hint, conflict = batch._hint_status(rs)
            assert hint is not None and hint.current == targets(rs)[0] and conflict is None
            assert hint.replayed is (rs == _PLACED)
        return
    batch._placements(
        rsids,
        lambda chrom, pos: None,
        placed=(),
        live_ids=rsids,
        prior=dict.fromkeys(rsids),
        rejected=lambda rs, loci: False,
    )
    assert {(s.rsid, s.state, s.replayed) for s in batch.statuses.values()} == {
        (rs, "withdrawn", rs == _PLACED) for rs in rsids
    }


@pytest.mark.parametrize("warm_witness", [True, False])
def test_merge_check_keeps_the_witness_source_on_a_memo_hit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, store: Path, warm_witness: bool
) -> None:
    # The recorded transport answers both with a missing summary, so both statuses reach stale_rsids.
    indel, snv = "rs72613567", "rs4988235"
    warm, cold = (indel, snv) if warm_witness else (snv, indel)
    spec = _spec(tmp_path, {rs: GENOTYPES[rs] for rs in (indel, snv)})
    server = Eutils()
    dbsnp = _Dbsnp()
    server.reply = dbsnp.handler
    reads: list[list[str]] = []

    class RecordingStore(AnswerStore):
        def read(self, source: str, release: str, keys: Sequence[str]) -> dict[str, object]:
            reads.append(list(keys))
            return super().read(source, release, keys)

    with server.client() as client:
        client.esummary("snp", [warm.removeprefix("rs")])
        dbsnp.requested.clear()
        result = _enrich(
            spec,
            tmp_path,
            monkeypatch,
            verify_rsids=True,
            clients=LookupClients(eutils=client),
            answer_store=RecordingStore(store),
        )
    assert dbsnp.requested == [[cold.removeprefix("rs")]]
    assert reads == [[indel.removeprefix("rs")], [snv.removeprefix("rs")]]
    assert {(s.rsid, s.replayed, s.live_asked) for s in result.stale_rsids} == {
        (warm, True, True),
        (cold, False, True),
    }
