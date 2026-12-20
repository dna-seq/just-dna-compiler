"""rs-number recovery from an old coordinate, and the wrong-build diagnosis (RM48, online half).

Every payload replayed here is a **real recorded response** from `grch37.rest.ensembl.org`, taken at
7:140453136 — BRAF V600E's hg19 position — because the quirks being handled are all visible in that
one region and a fabricated fixture would have omitted every one of them:

* seven features overlap a single base, and only one of them *starts* there as a substitution;
* one is an HGMD-PUBLIC record (`CM112509`) with no rs-number at all;
* four dbSNP records do start at the position, differing only in how far right they extend, which is
  what makes the position-only query genuinely ambiguous rather than merely under-specified.

The reference bases are real too: `7:140453135..140453137` is `CAC` on GRCh37 and `GTT` on GRCh38,
which is what lets one request discriminate the builds outright.

No credential is involved anywhere in this module — the GRCh37 service is unauthenticated — so the
`.env`-neutralizing fixture the keyed clients need has no counterpart here.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from just_dna_enricher.answer_store import AnswerStore, answer_run
from just_dna_enricher.cli import app
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.grch37 import (
    GRCH37_BUILD,
    VALID_RECOVERY_OUTCOME,
    BuildDiagnosis,
    Grch37Client,
    RsidRecovery,
    diagnose_wrong_build,
    recover_rsid,
    summarize_build_diagnoses,
)
from just_dna_enricher.lookup import lookup_old_assembly
from just_dna_enricher.net import PacingGate
from just_dna_enricher.sequences import RefMismatch
from typer.testing import CliRunner

#: The real `/overlap/region/human/7:140453136-140453136?feature=variation` payload, trimmed to the
#: fields this module reads and otherwise verbatim (recorded 2026-08-13).
_BRAF_OVERLAP = [
    {
        "id": "rs397516897",
        "start": 140453134,
        "end": 140453136,
        "alleles": ["TCA", "-"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
    {
        "id": "rs121913377",
        "start": 140453135,
        "end": 140453136,
        "alleles": ["CA", "AT", "GT", "TT"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
    {
        "id": "CM112509",
        "start": 140453136,
        "end": 140453136,
        "alleles": ["HGMD_MUTATION"],
        "assembly_name": "GRCh37",
        "source": "HGMD-PUBLIC",
    },
    {
        "id": "rs113488022",
        "start": 140453136,
        "end": 140453136,
        "alleles": ["A", "C", "G", "T"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
    {
        "id": "rs121913227",
        "start": 140453136,
        "end": 140453137,
        "alleles": ["AC", "CG", "CT", "TG", "TT"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
    {
        "id": "rs2128998293",
        "start": 140453136,
        "end": 140453138,
        "alleles": ["ACT", "CTC"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
    {
        "id": "rs2128998296",
        "start": 140453136,
        "end": 140453139,
        "alleles": ["ACTG", "TTTA"],
        "assembly_name": "GRCh37",
        "source": "dbSNP",
    },
]

#: GRCh37 6:26093141 is `G` (HFE C282Y's hg19 reference base); GRCh38 has `A` there, and the real
#: variant is 228 bases away at 6:26092913. Both checked live, 2026-08-13.
_HFE_GRCH37_BASE = "G"


def _client(handler, *, interval: float = 0.0) -> Grch37Client:
    """A client whose transport is a recording and whose gate never really sleeps."""
    client = Grch37Client(gate=PacingGate(interval=interval, sleeper=lambda _s: None))
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def _overlap_handler(payload=None, status: int = 200):
    """The overlap answer asked for. A real place's base answers the follow-up an empty one asks (RM559)."""

    def handler(request: httpx.Request) -> httpx.Response:
        is_sequence = "/sequence/region/human/" in request.url.path
        assert is_sequence or "/overlap/region/human/" in request.url.path
        if is_sequence and status == 200:
            return httpx.Response(200, text="A")
        if status != 200:
            return httpx.Response(status, json={"error": "boom"})
        return httpx.Response(200, json=_BRAF_OVERLAP if payload is None else payload)

    return handler


class TestRecoveryOutcomes:
    """The service can answer, fail to answer, or be skipped.

    The decision names three — *recovered*, *none*, *ambiguous* — because that is where a liftover
    library goes wrong: `pyliftover` fuses the last two, answering "no result" both for a position
    that maps nowhere and for one that maps to several. Those three are all **answers**, and S20
    established in this same resolution path that an unreachable source is *unchecked* rather than
    absent. So `unchecked` sits beside them on the other axis. A missing place is a separate
    answer, and an offline run never asked. The cases below cover the whole vocabulary.
    """

    def test_an_allele_exact_query_recovers_exactly_one(self) -> None:
        recovery = recover_rsid("7", 140453136, ref="A", alts="T", client=_client(_overlap_handler()))
        assert recovery.outcome == "recovered"
        assert recovery.rsids == ["rs113488022"]

    def test_a_position_only_query_is_ambiguous_and_names_every_candidate(self) -> None:
        """Four dbSNP records start at that base. Reported, never picked."""
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler()))
        assert recovery.outcome == "ambiguous"
        assert recovery.rsids == ["rs113488022", "rs121913227", "rs2128998293", "rs2128998296"]

    def test_a_reachable_service_with_nothing_there_answers_none(self) -> None:
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler(payload=[])))
        assert recovery.outcome == "none"
        assert recovery.rsids == []
        assert "padded spelling" in recovery.note, "an indel spelling gap is the likeliest cause"

    def test_a_4xx_is_an_answer_not_a_failure(self) -> None:
        """The service 400s on an unknown contig and on a position past the end of one, and both of
        those really are "GRCh37 has nothing for you here" — stated by the service, not guessed."""
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler(status=400)))
        assert recovery.outcome == "place_unknown"
        assert "has no such place" in str(recovery)

    def test_a_5xx_is_unchecked_rather_than_absent(self) -> None:
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler(status=503)))
        assert recovery.outcome == "unchecked"
        assert recovery.starting_here == []
        assert recovery.service_error is None
        assert "unchecked rather than" in str(recovery)

    def test_a_transport_failure_is_unchecked_too(self) -> None:
        def handler(_request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("no route to host")

        assert recover_rsid("7", 140453136, client=_client(handler)).outcome == "unchecked"

    def test_offline_is_a_first_class_answer_and_makes_no_request(self) -> None:
        def handler(_request: httpx.Request) -> httpx.Response:
            raise AssertionError("offline must not reach the network")

        recovery = recover_rsid("7", 140453136, client=_client(handler), offline=True)
        assert recovery.outcome == "skipped_offline"
        assert recovery.starting_here == []
        assert recovery.service_error is None
        assert recovery.rsids == []

    def test_every_outcome_it_can_produce_is_in_the_vocabulary(self) -> None:
        produced = {
            recover_rsid("7", 140453136, client=_client(_overlap_handler()), offline=offline).outcome
            for offline in (True, False)
        } | {
            recover_rsid("7", 140453136, ref="A", alts="T", client=_client(_overlap_handler())).outcome,
            recover_rsid("7", 140453136, client=_client(_overlap_handler(payload=[]))).outcome,
            recover_rsid("7", 140453136, client=_client(_overlap_handler(status=503))).outcome,
        }
        produced.add(recover_rsid("chrM", 3243, client=_client(_place_handler())).outcome)
        assert produced == VALID_RECOVERY_OUTCOME


class TestWhatRecoveryRefusesToMatch:
    def test_a_record_that_merely_overlaps_is_not_the_variant_asked_about(self) -> None:
        """`rs397516897` and `rs121913377` span the position without starting at it.

        Anchoring on the authored position is what keeps this honest: handing back an rs-number for a
        variant that merely overlaps would name an event the author never meant.
        """
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler()))
        assert "rs397516897" not in recovery.rsids
        assert "rs121913377" not in recovery.rsids

    def test_a_non_dbsnp_record_is_not_an_rs_number(self) -> None:
        """HGMD-PUBLIC's `CM112509` starts at exactly that base and is still not what this recovers."""
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler()))
        assert all(r.startswith("rs") for r in recovery.rsids)
        assert "CM112509" not in recovery.rsids

    def test_a_wrong_reference_allele_excludes_a_candidate(self) -> None:
        assert recover_rsid("7", 140453136, ref="C", client=_client(_overlap_handler())).rsids == []

    def test_an_alt_the_record_does_not_carry_excludes_it(self) -> None:
        """`rs113488022` names A>C/G/T, so an authored `A>AT` is a different event."""
        assert (
            recover_rsid("7", 140453136, ref="A", alts="AT", client=_client(_overlap_handler())).rsids == []
        )

    def test_a_feature_from_another_assembly_is_ignored(self) -> None:
        """The host implies the build; the payload is asserted anyway, because one day it may not."""
        foreign = [{**_BRAF_OVERLAP[3], "assembly_name": "GRCh38"}]
        assert recover_rsid("7", 140453136, client=_client(_overlap_handler(payload=foreign))).rsids == []


def _f508del_feature(rsid: str, start: int, end: int, alleles: list[str], source: str = "dbSNP") -> dict:
    return {
        "id": rsid,
        "start": start,
        "end": end,
        "alleles": alleles,
        "assembly_name": "GRCh37",
        "source": source,
    }


#: The shared part of the real `/overlap/region/human/7:N-N?feature=variation` answers around CFTR
#: F508del (rs113993960), recorded 2026-11-14 at N = 117199644, 117199645 and 117199646: four dbSNP
#: deletions spanning all three positions, none starting at any of them.
_F508DEL_SPANNING = [
    _f508del_feature("rs121908745", 117199641, 117199646, ["ATCATC", "ATC"]),
    _f508del_feature("rs1554384407", 117199642, 117199649, ["TCATCTTT", "T"]),
    _f508del_feature("rs1554384410", 117199643, 117199646, ["CATC", "-"]),
    _f508del_feature("rs879896183", 117199643, 117199649, ["CATCTTT", "A", "G"]),
]
#: At 117199644, VCF's left-aligned position for the deletion (`ATCT>A`): the record starting there is
#: rs1801178, an SNV at the anchor base, and the deletion itself does not overlap at all.
_F508DEL_AT_VCF_ANCHOR = [
    *_F508DEL_SPANNING,
    _f508del_feature("CD900275", 117199644, 117199644, ["HGMD_MUTATION"], "HGMD-PUBLIC"),
    _f508del_feature("CM068683", 117199644, 117199644, ["HGMD_MUTATION"], "HGMD-PUBLIC"),
    _f508del_feature("rs1801178", 117199644, 117199644, ["A", "G", "T"]),
]
#: At 117199645, Ensembl's own anchor: its record for the deletion is padded too (`TCTT/T/TCTTCTT`).
_F508DEL_AT_ENSEMBL_ANCHOR = [
    *_F508DEL_SPANNING,
    _f508del_feature("CM147279", 117199645, 117199645, ["HGMD_MUTATION"], "HGMD-PUBLIC"),
    _f508del_feature("rs869189980", 117199645, 117199647, ["TCT", "TCTCT"]),
    _f508del_feature("rs113993960", 117199645, 117199648, ["TCTT", "T", "TCTTCTT"]),
]
#: At 117199646, the first deleted base (HGVS's position): no dbSNP record starts there.
_F508DEL_AT_HGVS_POSITION = [
    *_F508DEL_SPANNING,
    _f508del_feature("rs869189980", 117199645, 117199647, ["TCT", "TCTCT"]),
    _f508del_feature("rs113993960", 117199645, 117199648, ["TCTT", "T", "TCTTCTT"]),
    _f508del_feature("CD890142", 117199646, 117199646, ["HGMD_MUTATION"], "HGMD-PUBLIC"),
]


class TestWhatTheRecoveryTextClaims:
    """RM444 (S155): the match is right, and what the result *says* must not claim more than it.

    One deletion, CFTR F508del, asked at the three positions its spellings put it on. Only Ensembl's own
    anchor, which is neither VCF's left-aligned position nor HGVS's, finds it.
    """

    def test_the_deletion_is_found_only_at_ensembls_anchor(self) -> None:
        handler = _overlap_handler(payload=_F508DEL_AT_ENSEMBL_ANCHOR)
        recovery = recover_rsid("7", 117199645, ref="TCTT", alts="T", client=_client(handler))
        assert recovery.outcome == "recovered"
        assert recovery.rsids == ["rs113993960"]

    def test_a_none_beside_overlapping_records_does_not_say_dbsnp_records_nothing(self) -> None:
        handler = _overlap_handler(payload=_F508DEL_AT_VCF_ANCHOR)
        recovery = recover_rsid("7", 117199644, ref="ATCT", alts="A", client=_client(handler))
        assert recovery.outcome == "none"
        text = str(recovery)
        assert "records nothing here" not in text
        assert "no GRCh37 dbSNP record starts here with the alleles given" in text
        assert "5 dbSNP record(s) overlap the position" in text
        assert "neighbouring anchor" in text, "an overlap is a reason to retry, not a statement of absence"

    def test_an_empty_answer_still_says_dbsnp_records_nothing(self) -> None:
        recovery = recover_rsid("7", 117199644, client=_client(_overlap_handler(payload=[])))
        assert recovery.outcome == "none"
        assert "records nothing here" in str(recovery)

    def test_the_note_names_no_alleles_when_none_were_given(self) -> None:
        handler = _overlap_handler(payload=_F508DEL_AT_HGVS_POSITION)
        recovery = recover_rsid("7", 117199646, client=_client(handler))
        assert recovery.outcome == "none"
        assert "alleles given" not in str(recovery)
        assert "6 dbSNP record(s) overlap the position" in str(recovery)

    def test_a_position_only_recovery_says_it_matched_on_position_alone(self) -> None:
        handler = _overlap_handler(payload=_F508DEL_AT_VCF_ANCHOR)
        recovery = recover_rsid("7", 117199644, client=_client(handler))
        assert recovery.outcome == "recovered"
        assert recovery.rsids == ["rs1801178"], "the SNV at the deletion's anchor base"
        text = str(recovery)
        assert "position alone" in text
        assert "anchor base" in text
        # The advice to author it stays, but only on a condition: the old text gave it outright.
        assert "is rs1801178 — author" not in text
        assert "If the variant you mean is the one that starts here, author that rs-number" in text

    def test_an_allele_exact_recovery_keeps_its_advice(self) -> None:
        recovery = recover_rsid("7", 140453136, ref="A", alts="T", client=_client(_overlap_handler()))
        assert "author that rs-number instead of the coordinate" in str(recovery)
        assert "position alone" not in str(recovery)

    def test_the_ambiguous_text_names_the_arguments_not_cli_flags(self) -> None:
        """Every library caller passes `str()` on; only `hint recover` has `--ref`/`--alts`."""
        recovery = recover_rsid("7", 140453136, client=_client(_overlap_handler()))
        assert recovery.outcome == "ambiguous"
        assert "--ref" not in str(recovery)
        assert "`ref`/`alts`" in str(recovery)


#: The real GRCh37 `/overlap/region/human/6:26093141-26093141?feature=variation` and `6:26091179` payloads
#: (HFE C282Y and H63D), trimmed to the fields this module reads, recorded 2026-12-12. The HGMD-PUBLIC
#: records the service lists beside them are kept: the client drops them, and the test should see it do so.
_HFE_C282Y_OVERLAP = [
    {
        "id": "CM004391",
        "assembly_name": "GRCh37",
        "start": 26093141,
        "end": 26093141,
        "alleles": ["HGMD_MUTATION"],
        "source": "HGMD-PUBLIC",
    },
    {
        "id": "CM960828",
        "assembly_name": "GRCh37",
        "start": 26093141,
        "end": 26093141,
        "alleles": ["HGMD_MUTATION"],
        "source": "HGMD-PUBLIC",
    },
    {
        "id": "rs1800562",
        "assembly_name": "GRCh37",
        "start": 26093141,
        "end": 26093141,
        "alleles": ["G", "A"],
        "source": "dbSNP",
    },
]
_HFE_H63D_OVERLAP = [
    {
        "id": "CM960827",
        "assembly_name": "GRCh37",
        "start": 26091179,
        "end": 26091179,
        "alleles": ["HGMD_MUTATION"],
        "source": "HGMD-PUBLIC",
    },
    {
        "id": "rs1799945",
        "assembly_name": "GRCh37",
        "start": 26091179,
        "end": 26091179,
        "alleles": ["C", "G", "T"],
        "source": "dbSNP",
    },
]


@pytest.mark.parametrize(
    "chrom,start,payload,ref,alts,outcome",
    [
        ("6", 26093141, _HFE_C282Y_OVERLAP, "C", "T", "none"),
        ("6", 26091179, _HFE_H63D_OVERLAP, "G", "C", "none"),
        ("7", 117199644, _F508DEL_AT_VCF_ANCHOR, "ATCT", "A", "none"),
        ("7", 117199645, _F508DEL_AT_ENSEMBL_ANCHOR, "TCTT", "T", "recovered"),
        ("7", 117199646, _F508DEL_AT_HGVS_POSITION, "T", "C", "none"),
        ("7", 140453136, _BRAF_OVERLAP, "C", "T", "none"),
        ("7", 140453136, _BRAF_OVERLAP, None, None, "ambiguous"),
    ],
)
def test_starting_here_reports_only_other_alleles(
    chrom: str, start: int, payload: list[dict], ref: str | None, alts: str | None, outcome: str
) -> None:
    recovery = recover_rsid(chrom, start, ref=ref, alts=alts, client=_client(_overlap_handler(payload[::-1])))
    assert recovery.outcome == outcome
    expected = [
        {"rsid": row["id"], "start": start, "end": row["end"], "alleles": row["alleles"]}
        for row in payload
        if row["source"] == "dbSNP" and row["start"] == start and row["id"] not in recovery.rsids
    ]
    assert recovery.starting_here == sorted(expected, key=lambda row: row["rsid"])
    assert recovery.service_error is None
    if outcome == "none":
        assert set(re.findall(r"rs\d+", recovery.note)) == {row["rsid"] for row in recovery.starting_here}
    else:
        assert all(row["rsid"] not in str(recovery) for row in expected)


class TestANoneNamesTheRecordThatStartsHere:
    """RM532 (S192): an allele miss at a record that starts at the position is not an anchor problem.

    The old note sent every miss to a neighbouring anchor. Followed for HFE C282Y asked on the other strand,
    it landed one base right on rs1177377262, a different variant, which `recovered` then told the author to
    use. Each test was red on the old note (it named no record and always gave the anchor advice).
    """

    def _ask(self, start: int, payload: list[dict], ref: str | None, alts: str | None):
        handler = _overlap_handler(payload=payload)
        recovery = recover_rsid("6", start, ref=ref, alts=alts, client=_client(handler))
        assert recovery.outcome == "none", "the strand is the author's call, so a flip never recovers"
        return str(recovery)

    def test_the_complement_is_named_as_a_possible_strand_flip(self) -> None:
        text = self._ask(26093141, _HFE_C282Y_OVERLAP, "C", "T")
        assert "rs1800562 starts here as G/A; the alleles given were C/T." in text
        assert "other strand of rs1800562's" in text
        assert "neighbouring anchor" not in text, "the advice that sent S192 one base right"
        assert "none starting at it" not in text, "a record does start at it, with other alleles"

    def test_a_wrong_alt_names_the_record_and_says_no_flip(self) -> None:
        text = self._ask(26093141, _HFE_C282Y_OVERLAP, "G", "T")
        assert "rs1800562 starts here as G/A; the alleles given were G/T." in text
        assert "strand" not in text
        assert "neighbouring anchor" not in text

    def test_a_flip_both_readings_fit_is_not_claimed(self) -> None:
        """H63D is `C>G`; its complement `G>C` already fits `C/G/T` raw, so no flip is established."""
        text = self._ask(26091179, _HFE_H63D_OVERLAP, "G", "C")
        assert "rs1799945 starts here as C/G/T; the alleles given were G/C." in text
        assert "strand" not in text

    def test_an_allele_that_cannot_be_complemented_withholds_the_flip(self) -> None:
        text = self._ask(26093141, _HFE_C282Y_OVERLAP, "C", "R")
        assert "rs1800562 starts here as G/A" in text
        assert "strand" not in text

    def test_hgmd_records_are_not_named(self) -> None:
        text = self._ask(26093141, _HFE_C282Y_OVERLAP, "C", "T")
        assert "CM004391" not in text and "CM960828" not in text
        assert "1 dbSNP record(s) overlap the position" in text

    def test_an_indel_given_keeps_the_anchor_advice_beside_the_record(self) -> None:
        """F508del asked at VCF's anchor: rs1801178 starts there, and the anchor advice is still right."""
        handler = _overlap_handler(payload=_F508DEL_AT_VCF_ANCHOR)
        text = str(recover_rsid("7", 117199644, ref="ATCT", alts="A", client=_client(handler)))
        assert "rs1801178 starts here as" in text
        assert "neighbouring anchor" in text

    def test_no_record_starting_here_keeps_the_anchor_advice(self) -> None:
        handler = _overlap_handler(payload=_F508DEL_AT_HGVS_POSITION)
        text = str(recover_rsid("7", 117199646, ref="T", alts="C", client=_client(handler)))
        assert "starts here as" not in text
        assert "neighbouring anchor" in text


#: What `grch37.rest.ensembl.org` answers, recorded 2026-12-15: `{place: (overlap, sequence)}`, each a
#: `(status, body)`. The service has no `chrM` or `M` and 400s past a contig's end, while
#: `1:122000000` is a real place in a gap, where dbSNP really records nothing.
_PLACES = {
    "chrM:3243": (
        (400, '{"error":"No slice found for location chrM:3243-3243"}'),
        (400, '{"error":"No slice found for location chrM:3243..3243"}'),
    ),
    "M:3243": (
        (400, '{"error":"No slice found for location M:3243-3243"}'),
        (400, '{"error":"No slice found for location M:3243..3243"}'),
    ),
    "2:999999999": (
        (
            400,
            '{"error":"Cannot request a slice whose start (999999999) is greater than 243199373 for 2."}',
        ),
        (
            400,
            '{"error":"Cannot request a slice whose start (999999999) is greater than 243199373 for 2."}',
        ),
    ),
    "1:122000000": ((200, "[]"), (200, "N")),
}


def _place_handler(
    sequence_status: int | httpx.TransportError | None = None, asked: list[str] | None = None
) -> Callable[[httpx.Request], httpx.Response]:
    """Replays `_PLACES`; `sequence_status` fails the sequence leg alone, `asked` records the paths."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if asked is not None:
            asked.append(path)
        if path == "/info/data":
            return httpx.Response(200, json={"releases": [115]})
        is_sequence = path.startswith("/sequence/")
        span = path.rsplit("/", 1)[1]
        overlap, sequence = _PLACES[span.split(".." if is_sequence else "-")[0]]
        if is_sequence and sequence_status is not None:
            if isinstance(sequence_status, httpx.TransportError):
                raise sequence_status
            return httpx.Response(sequence_status)
        status, body = sequence if is_sequence else overlap
        return httpx.Response(status, text=body)

    return handler


class TestANoneSaysWhetherTheServiceHasThePlace:
    """RM559 (S204): a place GRCh37's service lacks read as "dbSNP records nothing here"."""

    @pytest.mark.parametrize(("chrom", "start"), [("chrM", 3243), ("M", 3243), ("2", 999999999)])
    def test_a_place_the_service_lacks_makes_no_claim_about_dbsnp(self, chrom: str, start: int) -> None:
        recovery = recover_rsid(chrom, start, client=_client(_place_handler()))
        text = str(recovery)
        assert recovery.outcome == "place_unknown"
        error = json.loads(_PLACES[f"{chrom}:{start}"][1][1])["error"]
        assert recovery.service_error == error
        assert f'"{error}"' in text
        assert recovery.starting_here == []
        assert "records nothing here" not in text
        assert "has no such place" in text
        assert "anchor" not in text, "no neighbouring position helps where the contig or place is missing"

    @pytest.mark.parametrize("chrom", ["chrM", "M"])
    def test_hg19s_chrm_is_said_to_be_another_sequence(self, chrom: str) -> None:
        text = str(recover_rsid(chrom, 3243, client=_client(_place_handler())))
        assert "NC_001807" in text and "NC_012920" in text

    def test_a_position_past_a_contigs_end_gets_no_mitochondrial_sentence(self) -> None:
        assert "NC_001807" not in str(recover_rsid("2", 999999999, client=_client(_place_handler())))

    def test_a_real_empty_place_still_says_dbsnp_records_nothing(self) -> None:
        recovery = recover_rsid("1", 122000000, client=_client(_place_handler()))
        assert recovery.outcome == "none"
        assert "dbSNP records nothing here" in str(recovery)
        assert "no such place" not in str(recovery)
        assert recovery.service_error is None
        assert recovery.starting_here == []

    @pytest.mark.parametrize(("chrom", "start"), [("chrM", 3243), ("1", 122000000)])
    @pytest.mark.parametrize("failure", [404, 503, httpx.ConnectError("connection refused")])
    def test_a_place_that_could_not_be_checked_claims_neither(
        self, chrom: str, start: int, failure: int | httpx.TransportError
    ) -> None:
        recovery = recover_rsid(chrom, start, client=_client(_place_handler(sequence_status=failure)))
        assert recovery.outcome == "none"
        assert recovery.service_error is None
        text = str(recovery)
        assert "records nothing here" not in text
        assert "has no such place" not in text
        assert "could not be checked" in text

    def test_an_injected_sequence_reader_still_decides_the_place(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        client = _client(_overlap_handler(payload=[]))
        asked: list[tuple[str, int, int]] = []

        def missing(chrom: str, start: int, end: int) -> str:
            asked.append((chrom, start, end))
            return ""

        monkeypatch.setattr(client, "reference_bases", missing)
        recovery = recover_rsid("chrM", 3243, client=client)
        assert asked == [("chrM", 3243, 3243)]
        assert recovery.outcome == "place_unknown"
        assert recovery.service_error is None

    def test_a_record_found_asks_no_second_question(self) -> None:
        asked: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            asked.append(request.url.path)
            return httpx.Response(200, json=_BRAF_OVERLAP)

        recover_rsid("7", 140453136, client=_client(handler))
        assert [path.split("/")[1] for path in asked] == ["overlap"]

    @pytest.mark.parametrize(("chrom", "start"), [("chrM", 3243), ("2", 999999999), ("1", 122000000)])
    def test_the_recovery_is_the_same_when_both_answers_are_kept(
        self, tmp_path: Path, chrom: str, start: int
    ) -> None:
        """The overlap answer is kept as `[]` for both readings, so only the sequence leg can tell them."""
        store = AnswerStore(tmp_path / "answers")
        laps: list[RsidRecovery] = []
        asked: list[str] = []
        with answer_run(store) as run:
            for _ in range(2):
                asked.clear()
                laps.append(recover_rsid(chrom, start, client=_client(_place_handler(asked=asked))))
        (usage,) = run.report()
        assert usage.stored == usage.live == 2
        status, body = _PLACES[f"{chrom}:{start}"][1]
        expected_error = json.loads(body)["error"] if status == 400 else None
        assert laps[0].service_error == expected_error
        assert laps[0] == laps[1]
        assert asked == [], "the second lap reads both answers back"
        assert str(laps[0]) == str(laps[1])


@pytest.mark.parametrize("chrom,start,ref,alts", [("chrM", 3243, None, None), ("7", 140453136, "A", "T")])
def test_hint_recover_json_carries_the_recovery_fields(
    monkeypatch: pytest.MonkeyPatch, chrom: str, start: int, ref: str | None, alts: str | None
) -> None:
    handler = _place_handler() if chrom == "chrM" else _overlap_handler()
    client = _client(handler)
    monkeypatch.setattr(Grch37Client, "_http", lambda self: client._client)
    args = ["--no-answer-store", "hint", "recover", "--chrom", chrom, "--start", str(start), "--json"]
    if ref and alts:
        args.extend(["--ref", ref, "--alts", alts])
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    recovery = recover_rsid(chrom, start, ref=ref, alts=alts, client=client)
    assert payload["service_error"] == recovery.service_error
    assert payload["starting_here"] == recovery.starting_here
    if chrom == "chrM":
        assert payload["outcome"] == "place_unknown"
        assert payload["findings"] == [f"warning: {recovery}"]


class TestTheWrongBuildDiagnosis:
    """Only rows the reference check already rejected, and three tiers of evidence.

    The tiers matter because the weakest one really is weak: one base in four agrees by chance, and
    VCF 4.4 §1.6.1.4 requires an ambiguous reference base to be reduced to the first alphabetically,
    so an authored `A` may be a lossily reduced `R`. Saying "this is GRCh37" on that evidence alone
    would be a false accusation dressed as a finding.
    """

    def _mismatch(self, claimed: str = "G", *, shift: int | None = None) -> RefMismatch:
        return RefMismatch(
            variant_key="6:26093141:G",
            chrom="6",
            start=26093141,
            claimed=claimed,
            actual="A",
            shift=shift,
        )

    def _handler(self, bases: str, overlap=None):
        def handler(request: httpx.Request) -> httpx.Response:
            if "/sequence/region/" in request.url.path:
                return httpx.Response(200, text=bases)
            return httpx.Response(200, json=overlap if overlap is not None else [])

        return handler

    def test_a_single_base_match_is_reported_as_suggestive_only(self) -> None:
        result = diagnose_wrong_build([self._mismatch()], client=_client(self._handler(_HFE_GRCH37_BASE)))
        (diagnosis,) = result.diagnoses
        assert diagnosis.reason == "single_base_match"
        (line,) = summarize_build_diagnoses(result.diagnoses)
        assert "one base in four agrees by chance" in line
        assert "§1.6.1.4" in line, "the competing explanation must travel with the hypothesis"

    def test_a_multi_base_match_is_not_explained_by_chance(self) -> None:
        result = diagnose_wrong_build([self._mismatch("GATC")], client=_client(self._handler("GATC")))
        assert result.diagnoses[0].reason == "multi_base_match"

    def test_a_dbsnp_record_at_the_position_is_the_strongest_tier_and_names_the_rsid(self) -> None:
        record = [
            {
                "id": "rs1800562",
                "start": 26093141,
                "end": 26093141,
                "alleles": ["G", "A"],
                "assembly_name": "GRCh37",
                "source": "dbSNP",
            }
        ]
        result = diagnose_wrong_build(
            [self._mismatch()], client=_client(self._handler(_HFE_GRCH37_BASE, record))
        )
        (diagnosis,) = result.diagnoses
        assert diagnosis.reason == "dbsnp_corroborated"
        assert diagnosis.rsids == ["rs1800562"]
        assert "rs1800562" in summarize_build_diagnoses(result.diagnoses)[0]

    def test_a_grch37_base_that_disagrees_too_yields_no_hypothesis(self) -> None:
        """GRCh37 does not explain this row either, so nothing is claimed — the mismatch stands alone."""
        result = diagnose_wrong_build([self._mismatch()], client=_client(self._handler("C")))
        assert result.diagnoses == []
        assert result.not_checked is None, "the pass ran; only its answer was negative"

    def test_an_unreachable_service_leaves_the_row_unchecked_rather_than_cleared(self) -> None:
        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(502, text="bad gateway")

        result = diagnose_wrong_build([self._mismatch()], client=_client(handler))
        assert [d.reason for d in result.diagnoses] == ["unchecked"]
        assert "unchecked rather than cleared" in summarize_build_diagnoses(result.diagnoses)[0]

    def test_a_4xx_from_the_sequence_endpoint_is_an_answer_not_a_failure(self) -> None:
        """And the wrong-build case itself reaches it, which is why this is not a corner.

        `20:63500000` is inside GRCh38's chromosome 20 (64,444,167) and past the end of GRCh37's
        (63,025,520), so the service 400s: it has no such place. That is an answer — GRCh37 does not
        explain the row — and rendering it as "could not be asked" would tell an author to re-run for
        a verdict already given, which is the S20 inversion in the same resolution path.
        """

        def handler(request: httpx.Request) -> httpx.Response:
            assert "/sequence/region/" in request.url.path
            return httpx.Response(400, json={"error": "Cannot request a slice whose start …"})

        mismatch = RefMismatch("k", "20", 63_500_000, "G", "A")
        result = diagnose_wrong_build([mismatch], client=_client(handler))
        assert result.diagnoses == []
        assert result.not_checked is None, "the pass ran and reached a verdict"

    def test_an_empty_answer_reads_as_bases_and_never_as_a_missing_read(self) -> None:
        """The distinction lives on the client, so it is pinned there too."""

        def handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(400, json={"error": "no such region"})

        assert _client(handler).reference_bases("20", 63_500_000, 63_500_000) == ""

        def failing(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(503, text="unavailable")

        assert _client(failing).reference_bases("20", 63_500_000, 63_500_000) is None

    def test_the_strong_tiers_supersede_a_neighbour_shift_reading(self) -> None:
        """The real HFE pair is why this exists.

        Authored from the GRCh37 literature into a GRCh38 module, `6:26093141` and `6:26091179` are
        both read by the ±1 neighbour check as "shifted 1 base to the right" — confidently, and
        wrongly: the true variants are 228 and 411 bases away. Two explanations printed side by side
        with nothing to order them is the shape this codebase keeps fixing.
        """
        record = [
            {
                "id": "rs1800562",
                "start": 26093141,
                "end": 26093141,
                "alleles": ["G", "A"],
                "assembly_name": "GRCh37",
                "source": "dbSNP",
            }
        ]
        result = diagnose_wrong_build(
            [self._mismatch(shift=1)], client=_client(self._handler(_HFE_GRCH37_BASE, record))
        )
        (line,) = summarize_build_diagnoses(result.diagnoses)
        assert "supersedes that" in line
        assert "one-in-four coincidence" in line

    def test_a_single_base_match_does_NOT_supersede_a_shift(self) -> None:
        """Both readings rest on one agreeing base, so ordering them would invent a verdict."""
        result = diagnose_wrong_build(
            [self._mismatch(shift=1)], client=_client(self._handler(_HFE_GRCH37_BASE))
        )
        assert "supersedes" not in summarize_build_diagnoses(result.diagnoses)[0]


class TestWhyItDidNotRun:
    """An empty list otherwise says both "asked, nothing points elsewhere" and "never asked"."""

    def test_offline_says_so_and_makes_no_request(self) -> None:
        result = diagnose_wrong_build([RefMismatch("k", "6", 26093141, "G", "A")], offline=True)
        assert result.not_checked == "skipped_offline"
        assert result.diagnoses == []

    def test_nothing_to_diagnose_is_its_own_reason(self) -> None:
        result = diagnose_wrong_build([])
        assert result.not_checked == "no_ref_mismatches"

    def test_a_bounded_pass_says_it_was_a_sample(self) -> None:
        """A panel authored wholesale on hg19 mismatches on every row and answers the same each time.

        Two paced requests per row is fine for a handful and is not fine unbounded, so the pass is
        capped — and it publishes the denominator rather than letting the count imply a census (RM44).
        """
        requested: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requested.append(str(request.url))
            return (
                httpx.Response(200, text="C")
                if "/sequence/" in request.url.path
                else (httpx.Response(200, json=[]))
            )

        mismatches = [RefMismatch(f"k{n}", "6", 26093141 + n, "G", "A") for n in range(20)]
        result = diagnose_wrong_build(mismatches, client=_client(handler), limit=5)
        assert (result.examined, result.total) == (5, 20)
        assert result.sampled
        assert len(requested) == 5, "it must stop asking, not merely stop reporting"

    def test_a_row_costs_two_requests_even_where_dbsnp_records_nothing(self) -> None:
        """The bases already read prove the place exists, so RM559's place question is not asked again."""
        requested: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requested.append(request.url.path.split("/")[1])
            return (
                httpx.Response(200, text="G")
                if "/sequence/" in request.url.path
                else (httpx.Response(200, json=[]))
            )

        result = diagnose_wrong_build([RefMismatch("k", "6", 26093141, "G", "A")], client=_client(handler))
        assert [d.reason for d in result.diagnoses] == ["single_base_match"]
        assert requested == ["sequence", "overlap"]

    def test_an_unbounded_pass_reports_no_sample(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return (
                httpx.Response(200, text="C")
                if "/sequence/" in request.url.path
                else (httpx.Response(200, json=[]))
            )

        result = diagnose_wrong_build([RefMismatch("k", "6", 26093141, "G", "A")], client=_client(handler))
        assert (result.examined, result.total) == (1, 1)
        assert not result.sampled

    def test_a_run_that_happened_records_no_reason(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return (
                httpx.Response(200, text="C")
                if "/sequence/" in request.url.path
                else (httpx.Response(200, json=[]))
            )

        result = diagnose_wrong_build([RefMismatch("k", "6", 26093141, "G", "A")], client=_client(handler))
        assert result.not_checked is None


class TestGrouping:
    def test_a_whole_panel_of_one_cause_is_one_line(self) -> None:
        """Grouped by reason, never by row — the `summarize_ref_mismatches` shape."""
        diagnoses = [BuildDiagnosis(f"k{n}", "6", 26093141 + n, "G", "single_base_match") for n in range(40)]
        (line,) = summarize_build_diagnoses(diagnoses)
        assert line.startswith("40 row(s)")
        assert "and 37 more" in line

    def test_two_causes_are_two_lines(self) -> None:
        diagnoses = [
            BuildDiagnosis("a", "6", 1, "G", "single_base_match"),
            BuildDiagnosis("b", "6", 2, "GATC", "multi_base_match"),
        ]
        assert len(summarize_build_diagnoses(diagnoses)) == 2


class TestPolitenessAndPacing:
    def test_every_request_goes_through_the_gate(self) -> None:
        """Ensembl publishes 15 requests/second and enforces it by blocking the caller's IP.

        Proven on an injectable clock rather than by really waiting: the gate hands out slots one
        interval apart, so N requests reserve N slots.
        """
        slept: list[float] = []
        client = Grch37Client(gate=PacingGate(interval=2.0, clock=lambda: 0.0, sleeper=slept.append))
        client._client = httpx.Client(transport=httpx.MockTransport(_overlap_handler()))
        for _ in range(3):
            client.variants_at("7", 140453136)
        # The first caller takes the slot it is standing on and waits for nothing; the next two are
        # spaced one interval apart. A gate that recorded a zero-length sleep first would be measuring
        # its own bookkeeping rather than the pace.
        assert slept == [2.0, 4.0]

    def test_a_client_builds_its_own_gate_at_the_published_interval(self) -> None:
        """Nobody should have to remember to pass one; a gate omitted is a budget not enforced."""
        client = Grch37Client()
        assert client.gate is not None
        assert client.gate.interval == client.settings.interval


@pytest.mark.integration
@pytest.mark.network
def test_the_live_service_recovers_a_real_hg19_coordinate() -> None:
    """7:140453136 is BRAF V600E on hg19, and GRCh37 dbSNP records rs113488022 there.

    The end-to-end proof that no chain file is needed: one unauthenticated request against a permanent
    public service turns an old coordinate into the rs-number an author should write instead. Opt-in.
    """

    recovery = recover_rsid("7", 140453136, ref="A", alts="T")
    assert recovery.outcome == "recovered"
    assert recovery.rsids == ["rs113488022"]

    client = Grch37Client()
    try:
        # The same coordinates read `CAC` on GRCh37 and `GTT` on GRCh38 — one request discriminates
        # the builds outright, which is what the diagnosis rests on.
        assert client.reference_bases("7", 140453135, 140453137) == "CAC"
        assert client.reference_bases("6", 26093141, 26093141) == _HFE_GRCH37_BASE
    finally:
        client.close()
    assert GRCH37_BUILD == "GRCh37"


class _Releases:
    """The recorded dbSNP features appear at release 117 after an absence at 116."""

    def __init__(self) -> None:
        self.release = 116
        self.requests: list[str] = []
        self.overlap = "/overlap/region/human/7:140453136-140453136"
        #: Asked only where the overlap is empty: does the service have the place at all (RM559)?
        self.sequence = "/sequence/region/human/7:140453136..140453136"

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url.path)
        if request.url.path == "/info/data":
            return httpx.Response(200, json={"releases": [self.release]})
        if request.url.path == self.sequence:
            return httpx.Response(200, text="A")
        assert request.url.path == self.overlap
        return httpx.Response(200, json=[] if self.release == 116 else _BRAF_OVERLAP)


def test_reused_lookup_clients_follow_the_serving_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "default.sqlite3"
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(path))
    server = _Releases()
    grch37 = _client(server)
    clients = LookupClients(grch37=grch37)
    assert lookup_old_assembly(chrom="7", start=140453136, clients=clients).recovery.rsids == []
    server.release = 117
    result = lookup_old_assembly(chrom="7", start=140453136, clients=clients)
    records = [row for row in _BRAF_OVERLAP if row["source"] == "dbSNP"]
    assert set(result.recovery.rsids) == {row["id"] for row in records if row["start"] == 140453136}
    assert server.requests == ["/info/data", server.overlap, server.sequence, "/info/data", server.overlap]
    store = AnswerStore(path)
    key = server.overlap + "?feature=variation"
    for release, expected in [(116, []), (117, records)]:
        assert store.read(grch37.settings.endpoint, f"ensembl_{release}", [key]) == {key: expected}


@pytest.mark.parametrize("setting", ["path", "store", "off"])
def test_lookup_store_setting_overrides_the_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, setting: str
) -> None:
    default = tmp_path / "default.sqlite3"
    monkeypatch.setenv("JUST_DNA_ANSWER_STORE", str(default))
    server = _Releases()
    path = tmp_path / "s.sqlite3"
    clients = LookupClients(
        grch37=_client(server),
        answer_store={"path": path, "store": AnswerStore(path), "off": False}[setting],
    )
    for _ in range(2):
        assert lookup_old_assembly(chrom="7", start=140453136, clients=clients).recovery.outcome == "none"
    if setting == "off":
        assert server.requests == [server.overlap, server.sequence] * 2
        assert set(tmp_path.iterdir()) == set()
    else:
        assert server.requests == ["/info/data", server.overlap, server.sequence, "/info/data"]
        assert set(tmp_path.iterdir()) == {path}


def test_host_run_owns_three_lookup_calls(tmp_path: Path) -> None:
    server = _Releases()
    clients = LookupClients(grch37=_client(server), answer_store=False)
    with answer_run(tmp_path / "batch.sqlite3") as batch:
        for _ in range(3):
            assert lookup_old_assembly(chrom="7", start=140453136, clients=clients).recovery.outcome == "none"
        assert server.requests == ["/info/data", server.overlap, server.sequence]
        assert [(u.release, u.live, u.stored) for u in batch.report()] == [("ensembl_116", 2, 4)]
    lookup_old_assembly(chrom="7", start=140453136, clients=clients)
    assert server.requests == ["/info/data", *[server.overlap, server.sequence] * 2]
