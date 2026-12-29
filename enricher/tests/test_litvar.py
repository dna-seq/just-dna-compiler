"""RM167 — the tier a locus is answerable at, and the three outcomes the source itself supplies.

Everything below replays **real payloads recorded from LitVar2 and the ClinGen Allele Registry on
2026-09-01** (`assets/litvar_slice/`), through the real client and the real pass, and **every expected
count is recomputed from the fixture at run time**. None of the numbers in the proposal document is
hard-coded here: 3,945 and 328 are what the source served on one day, and quoting one into an
assertion would turn a live index into a permanently failing test. What is pinned is the *arithmetic*
and the *tiering*, which are this lane's contract.

The one live test is opt-in behind `JUST_DNA_NETWORK_TESTS`, and it carries the bound: the four
candidate alleles the CIViC legacy-insertion probe produced have no node at all, which is the proof
that this surface answers *which papers discuss an identified allele* and not *which allele a name
meant*.
"""

from __future__ import annotations

import ast
import csv
import json
import shutil
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
import yaml
from just_dna_compiler.compiler import validate_spec
from just_dna_compiler.compiler.subjects import names_module_sites
from just_dna_enricher.cli import app
from just_dna_enricher.clingen_allele import ClingenAlleleClient
from just_dna_enricher.enrich.subjects import collect_subjects
from just_dna_enricher.litvar import (
    COVERAGE_REASON_TIER,
    VALID_COVERAGE_REASON,
    VALID_COVERAGE_TIER,
    LitvarClient,
    LitvarError,
    LitvarUnavailable,
    LocusCoverage,
    check_literature_coverage,
    coverage_reason,
    module_loci,
    parse_repr_lines,
    rsid_bearing_tables,
    verification_records,
)
from just_dna_enricher.net import PacingGate
from just_dna_enricher.verification import examples
from just_dna_format.base import derive_variant_key
from just_dna_format.keys import key_allele, key_compared, key_rsid
from just_dna_format.vocab import MULTI_SEP
from typer.testing import CliRunner, Result

SLICE = Path(__file__).resolve().parents[2] / "assets" / "litvar_slice"
INDEX: dict[str, dict] = json.loads((SLICE / "index.json").read_text(encoding="utf-8"))

_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: rm167\n  title: RM167\n  description: d\n  report_title: RM167\n"
)


def _body(url: str) -> str:
    return (SLICE / INDEX[url]["file"]).read_text(encoding="utf-8")


def _recorded_pmids(node_id: str) -> frozenset[int]:
    """The PMID set a recorded `publications` response holds, read straight off the fixture."""
    for url, entry in INDEX.items():
        if url.endswith("/publications") and node_id.replace("@", "%40").replace("#", "%23") in url:
            payload = json.loads((SLICE / entry["file"]).read_text(encoding="utf-8"))
            return frozenset(payload["pmids"])
    raise AssertionError(f"no recorded publications response for {node_id}")


def _replay(request: httpx.Request) -> httpx.Response:
    """Serve a recorded response, or refuse loudly — a silent 404 would look like an absent variant."""
    url = str(request.url)
    entry = INDEX.get(url)
    if entry is None:
        raise AssertionError(f"the suite asked for a URL nothing was recorded for: {url}")
    return httpx.Response(entry["status"], text=(SLICE / entry["file"]).read_text(encoding="utf-8"))


def _instant_gate() -> PacingGate:
    return PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)


def _clients(handler=_replay, registry_handler=None) -> tuple[LitvarClient, ClingenAlleleClient]:
    index = LitvarClient(client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate())
    registry = ClingenAlleleClient(
        client=httpx.Client(transport=httpx.MockTransport(registry_handler or handler))
    )
    registry._gate = _instant_gate()
    return index, registry


def _spec(tmp_path: Path, **tables: str) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir(parents=True, exist_ok=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    for name, body in tables.items():
        (spec / name.replace("__", ".")).write_text(body, encoding="utf-8")
    return spec


def _cover(spec: Path, **kwargs):
    index, registry = _clients(**kwargs)
    return check_literature_coverage(spec, client=index, registry=registry)


# ── the payload that is not JSON ────────────────────────────────────────────────────────────────


def test_the_gene_search_payload_is_python_repr_and_json_cannot_read_it() -> None:
    """`.json()` on this endpoint raises. Demonstrated on the real bytes, not asserted about them."""
    text = _body("https://www.ncbi.nlm.nih.gov/research/litvar2-api/variant/search/gene/HFE")
    with pytest.raises(ValueError):
        json.loads(text)
    rows = parse_repr_lines(text)
    assert rows, "the recorded gene payload is empty; this test is reading nothing"
    # Every non-blank line becomes exactly one record: a parser that silently dropped one would make
    # a short answer indistinguishable from a complete one.
    assert len(rows) == len([line for line in text.splitlines() if line.strip()])


def test_the_gene_search_tiers_are_derived_from_the_record_rather_than_from_the_id(
    tmp_path: Path,
) -> None:
    """`search/gene` carries no `flag_*` at all, so the tier comes from the keys each record has.

    The split is the reason to look at this endpoint: an id under a gene with a protein string in the
    last slot is a **text mention**, not a variant, and joining on one is `@existence-not-identity`.
    """
    text = _body("https://www.ncbi.nlm.nih.gov/research/litvar2-api/variant/search/gene/HFE")
    rows = parse_repr_lines(text)
    index, _registry = _clients()
    nodes = index.gene_nodes("HFE")

    assert {node.node_id for node in nodes} == {row["_id"] for row in rows}
    # Recomputed from the fixture, never copied out of the proposal.
    expected = {
        "clingen": {row["_id"] for row in rows if row.get("clingen_id")},
        "rsid": {row["_id"] for row in rows if row.get("rsid") and not row.get("clingen_id")},
        "gene": {
            row["_id"]
            for row in rows
            if not row.get("rsid") and not row.get("clingen_id") and row["_id"].endswith("#")
        },
        "mention": {
            row["_id"]
            for row in rows
            if not row.get("rsid") and not row.get("clingen_id") and not row["_id"].endswith("#")
        },
    }
    for tier, ids in expected.items():
        assert {node.node_id for node in nodes if node.tier == tier} == ids
    # The mention tail is the bulk of it, which is the thing a reader must not mistake for coverage.
    assert len(expected["mention"]) > len(expected["clingen"])


def test_nothing_in_this_lane_calls_json_on_a_response() -> None:
    """The structural half: `httpx`'s `.json()` raises on one of the four endpoints, so it is banned.

    An AST walk rather than a `grep`, and it fails the moment a fifth method reaches for the
    convenience — which is exactly how the defect would come back.

    **It is not the guard against a bad body**, and saying so here because it reads like one: `.json()`
    and `json.loads` raise the identical type, so banning the former protects nothing. `_read_json` is
    what makes an unreadable answer this tier's own error, and the test below is what pins it.
    """
    source = (Path(__file__).resolve().parents[1] / "src" / "just_dna_enricher" / "litvar.py").read_text(
        encoding="utf-8"
    )
    calls = [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "json"
    ]
    assert calls == [], "litvar.py calls .json() — one endpoint serves Python repr() and it raises"


def test_the_parser_is_a_literal_reader_and_never_eval() -> None:
    """A payload that is Python source is the shape where `eval` looks convenient. It is not used.

    Proved on behaviour, not on the source: a line that is a *call* rather than a literal is refused,
    which `eval` would have executed.
    """
    with pytest.raises(Exception) as caught:
        parse_repr_lines("__import__('os').getcwd()\n")
    assert "not a Python literal" in str(caught.value)


# ── the three outcomes ──────────────────────────────────────────────────────────────────────────


def test_an_allele_node_answers_and_the_position_only_residue_is_counted_separately(
    tmp_path: Path,
) -> None:
    """APOE rs429358 — the case the whole item turns on.

    The module names the C allele, the index holds one allele node for it, and the two counts differ
    by more than a factor of ten. Reporting the position node's count as *the* answer would overstate
    the allele; folding the residue into it would lose the fact that most of the locus's literature is
    not allele-resolved at all. Both numbers, plus the residue, side by side.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
    )
    report = _cover(spec)
    (locus,) = report.loci
    position = _recorded_pmids("litvar@rs429358##")
    allele = _recorded_pmids("litvar@CA127512#rs429358##")

    assert (locus.tier, locus.asked_tier, locus.reason) == (
        "allele",
        "allele",
        "allele_node_matched",
    )
    assert locus.matched_caids == ("CA127512",)
    assert locus.allele_pmids == len(allele)
    assert locus.position_pmids == len(position)
    # A set difference rather than a subtraction. In all four recorded loci the allele nodes are
    # strict subsets of the position node, so the two happen to agree here — the difference is what
    # makes the arithmetic right when several allele nodes overlap each other, which the multi-CAID
    # case below is for.
    assert allele <= position
    assert locus.position_only_pmids == len(position - allele)
    assert locus.allele_pmids < locus.position_pmids, (
        "the fixture no longer exercises the case this test is about"
    )
    assert not locus.degraded


def test_a_locus_with_no_allele_node_is_answered_at_position_tier(tmp_path: Path) -> None:
    """rs9366637: the index holds a position node and no ClinGen id at all.

    That is an answer — the literature at this locus is not allele-resolved by the source — and it is
    a *degraded* one, because the module asked at allele level. It is not an absence and not a zero.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs9366637,6,26098474,C,T,C/T,risk,c\n"
        ),
    )
    (locus,) = _cover(spec).loci
    assert (locus.tier, locus.reason) == ("position", "no_allele_node_at_locus")
    assert locus.allele_pmids is None, "a position answer must not be reported as the allele's"
    assert locus.position_pmids == len(_recorded_pmids("litvar@rs9366637##"))
    # No allele node claims anything here, so every paper on the position node is residue.
    assert locus.position_only_pmids == locus.position_pmids
    assert locus.degraded


def test_an_absent_rsid_is_the_third_outcome_and_not_a_zero_pmid_allele_answer(
    tmp_path: Path,
) -> None:
    """rs776994377 — a real rsID from this repository's own HFE module that LitVar holds nothing for.

    `autocomplete` answers 200 with `[]`, which is the index saying *no*. Recording that as an allele
    answer of zero papers would be a claim about an allele node that does not exist.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs776994377,6,26090951,G,C,C/C,risk,c\n"
        ),
    )
    (locus,) = _cover(spec).loci
    assert (locus.tier, locus.reason) == ("absent", "no_node_for_rsid")
    assert (locus.allele_pmids, locus.position_pmids, locus.position_only_pmids) == (
        None,
        None,
        None,
    )
    assert not locus.degraded, "an absence is not an allele question answered at position level"


def test_allele_nodes_that_name_other_alleles_withhold_the_allele_answer(tmp_path: Path) -> None:
    """rs146519482 carries two allele nodes, G>C and G>T. A module naming G>A matches neither.

    `@refutation-withholds`: the answer is withheld at allele level and reported at position level
    with the tier named, never approximated by handing over the position count as the allele's.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs146519482,6,26091475,G,A,A/G,risk,c\n"
        ),
    )
    (locus,) = _cover(spec).loci
    assert (locus.tier, locus.reason) == ("position", "allele_nodes_name_other_alleles")
    assert locus.allele_pmids is None
    assert set(locus.caids_at_locus) == {"CA354214", "CA346923"}
    assert locus.degraded


def test_a_multi_caid_locus_takes_the_residue_over_every_allele_node_not_just_the_matched_one(
    tmp_path: Path,
) -> None:
    """The residue is *papers no allele node claims*, so it comes off the union of all of them.

    rs146519482's two nodes overlap the position node differently; taking the matched node alone would
    report papers as unresolved that the sibling allele node does claim.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs146519482,6,26091475,G,C,C/G,risk,c\n"
        ),
    )
    (locus,) = _cover(spec).loci
    position = _recorded_pmids("litvar@rs146519482##")
    matched = _recorded_pmids("litvar@CA354214#rs146519482##")
    sibling = _recorded_pmids("litvar@CA346923#rs146519482##")

    assert (locus.tier, locus.matched_caids) == ("allele", ("CA354214",))
    assert locus.allele_pmids == len(matched)
    assert locus.position_only_pmids == len(position - (matched | sibling))
    # The distinction this test exists for: the union really is narrower than the matched node alone.
    assert len(position - matched) > len(position - (matched | sibling))


def test_a_module_that_names_no_allele_asks_a_position_level_question(tmp_path: Path) -> None:
    """The asked tier is a property of the module's rows.

    Without it every locus of a purely positional module would be counted as a shortfall, when the
    position node answered exactly the question that was put.
    """
    spec = _spec(
        tmp_path,
        studies__csv="rsid,pmid\nrs429358,25741868\n",
    )
    (locus,) = _cover(spec).loci
    assert (locus.asked_tier, locus.tier, locus.reason) == (
        "position",
        "position",
        "row_names_no_allele",
    )
    assert not locus.degraded
    assert verification_records(_cover(spec))[0].findings == 0


# ── the fourth state: could not ask ─────────────────────────────────────────────────────────────


def test_an_unreachable_registry_is_unchecked_rather_than_a_position_level_answer(
    tmp_path: Path,
) -> None:
    """The collapse `@answered-is-not-absent` names, one tier out.

    LitVar lists CAIDs at this locus and the registry never says what they are, so *none of them is
    this module's allele* was never established. Reporting position level would publish an unasked
    question as an answer.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
    )
    report = _cover(spec, registry_handler=lambda request: httpx.Response(503, json={"detail": "down"}))
    (locus,) = report.loci
    assert (locus.tier, locus.reason) == ("unchecked", "registry_unreachable")
    # The half that is genuinely unknown is withheld; the half that was fetched travels
    # (`@dont-discard-computed`) — the position node WAS read, it is only the tier that is unsettled.
    assert locus.allele_pmids is None
    assert locus.position_pmids == len(_recorded_pmids("litvar@rs429358##"))
    assert locus.caids_with_a_node == ("CA127512",)
    # And it stays out of the denominator: a locus whose tier nothing settled is not a subject.
    assert report.answered == []
    assert verification_records(report)[0].skipped == "unreachable"


def test_an_unreachable_index_is_unchecked_and_says_which_source_was_not_reached(
    tmp_path: Path,
) -> None:
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
    )
    report = _cover(spec, handler=lambda request: httpx.Response(503, json={"detail": "down"}))
    (locus,) = report.loci
    assert (locus.tier, locus.reason) == ("unchecked", "index_unreachable")


def test_offline_asks_nothing_and_records_a_skip_rather_than_an_absence(tmp_path: Path) -> None:
    """`--offline` is nobody-asked, which is a different fact from *the index holds nothing*."""
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
    )
    report = check_literature_coverage(spec, offline=True)
    (locus,) = report.loci
    assert (locus.tier, locus.reason) == ("unchecked", "offline")
    (record,) = verification_records(report)
    # A skip carries no denominator — `VerificationRecord` refuses one — so the count of loci that
    # were *not* asked about lives in `detail`, where a reader can see it was not zero.
    assert record.skipped == "offline" and record.subjects == 0
    assert "1 locus" in record.detail


# ── the client's own contract ───────────────────────────────────────────────────────────────────


def test_a_400_saying_variant_not_found_is_an_answer_and_any_other_400_is_not() -> None:
    """The discriminator is the body, never the status — a malformed query is also a 400.

    Both halves, because reading the status alone would turn a client bug into a permanent negative
    about a variant, and reading nothing would turn an answered absence into an outage.
    """
    absent = LitvarClient(
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(400, json={"detail": "Variant not found: litvar@rs1##"})
            )
        ),
        gate=_instant_gate(),
    )
    assert absent.autocomplete("rs1") == []
    assert absent.pmids("litvar@rs1##") == frozenset()

    broken = LitvarClient(
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(400, json={"detail": "malformed query"})
            )
        ),
        gate=_instant_gate(),
    )
    with pytest.raises(LitvarUnavailable):
        broken.autocomplete("rs1")


def test_autocomplete_is_a_prefix_search_so_a_neighbouring_rsid_never_answers() -> None:
    """`?query=rs429358` really returns `rs42935848` as well — a real node for a different variant.

    Taking `[0]` off that list is how a lookup answers confidently about the wrong thing
    (`@existence-not-identity`). The filter is exact, and the fixture carries the trap.
    """
    index, _registry = _clients()
    hits = index.autocomplete("rs429358")
    assert len({node.rsid for node in hits}) > 1, "the fixture no longer carries the prefix trap"
    node = index.position_node("rs429358")
    assert node is not None and node.rsid == "rs429358"


def test_a_locus_asked_about_twice_is_one_request(tmp_path: Path) -> None:
    """The per-run cache, exercised on the client rather than on the roster's dict.

    An earlier version of this test named one rsID in three tables and asserted no duplicate request —
    which passes with every cache removed, because `LocusRoster.alleles` is a dict and the rsID has
    collapsed to one key before anything goes out. Two calls through the client is what actually
    reaches the cache, so that is what is driven here; the roster's own dedup is asserted below it.
    """
    seen: list[str] = []

    def counting(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return _replay(request)

    index, _registry = _clients(handler=counting)
    first = index.position_node("rs429358")
    assert first is not None
    index.node(first.node_id)
    index.pmids(first.node_id)
    asked = list(seen)
    assert len(asked) == 3, asked

    again = index.position_node("rs429358")
    index.node(first.node_id)
    index.pmids(first.node_id)
    assert seen == asked, "a repeated question went back to the network"
    assert again == first

    # …and the roster half: one rsID in three tables is one subject, so one lap of requests.
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
        studies__csv="rsid,pmid\nrs429358,25741868\n",
        haplotypes__csv="haplotype_name,rsid,chrom,start,ref,allele,gene\ne4,rs429358,19,44908684,T,C,APOE\n",
    )
    seen.clear()
    _cover(spec, handler=counting)
    assert len(seen) == len(set(seen)), sorted(url for url in seen if seen.count(url) > 1)


def test_an_answer_that_is_not_json_arrives_as_this_tiers_own_error() -> None:
    """NCBI serves HTML sometimes — a maintenance page, an interstitial, a truncated body.

    `json.JSONDecodeError` is not a `LitvarError`, so before `_read_json` it walked straight through
    the per-locus handler and took the whole run's report with it: every other locus's answer lost to
    one bad response. All three JSON legs are driven, because each parses its own body.
    """

    def html(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>we are down</html>")

    client = LitvarClient(client=httpx.Client(transport=httpx.MockTransport(html)), gate=_instant_gate())
    for call in (
        lambda: client.autocomplete("rs429358"),
        lambda: client.node("litvar@rs429358##"),
        lambda: client.pmids("litvar@rs429358##"),
    ):
        with pytest.raises(LitvarError):
            call()


def test_a_bad_body_costs_only_its_own_locus(tmp_path: Path) -> None:
    """The pass keeps going: one unreadable response is one `unchecked` locus, not a lost report."""

    def half_broken(request: httpx.Request) -> httpx.Response:
        if "rs9366637" in str(request.url):
            return httpx.Response(200, text="<html>we are down</html>")
        return _replay(request)

    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\n"
            "rs429358,19,44908684,T,C,C/T,risk,c\n"
            "rs9366637,6,26098474,C,T,C/T,risk,c\n"
        ),
    )
    report = _cover(spec, handler=half_broken)
    tiers = {locus.rsid: (locus.tier, locus.reason) for locus in report.loci}
    assert tiers == {
        "rs429358": ("allele", "allele_node_matched"),
        "rs9366637": ("unchecked", "index_unreachable"),
    }


def test_a_pmid_that_is_not_one_raises_rather_than_shortening_the_answer() -> None:
    """Dropping an unreadable member would report a short list as the node's literature."""
    payload = '{"pmids": [1, "2", null], "pmids_count": 3}'
    client = LitvarClient(
        client=httpx.Client(transport=httpx.MockTransport(lambda _r: httpx.Response(200, text=payload))),
        gate=_instant_gate(),
    )
    with pytest.raises(LitvarError) as caught:
        client.pmids("litvar@rs1##")
    assert "which is not one" in str(caught.value)


def test_the_served_set_is_checked_against_the_total_the_same_payload_states(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """`publications` carries `pmids_count` beside `pmids`, so the payload checks itself.

    Both directions. On every recorded response the two agree exactly — that is the premise, asserted
    rather than assumed — and a body that disagrees warns without refusing, because the ids really
    were served and a partial answer is worth more than none.
    """
    for url, entry in INDEX.items():
        if not url.endswith("/publications"):
            continue
        payload = json.loads((SLICE / entry["file"]).read_text(encoding="utf-8"))
        assert payload["pmids_count"] == len(set(payload["pmids"])), url

    short = '{"pmids": [1, 2], "pmids_count": 9}'
    client = LitvarClient(
        client=httpx.Client(transport=httpx.MockTransport(lambda _r: httpx.Response(200, text=short))),
        gate=_instant_gate(),
    )
    with caplog.at_level("WARNING"):
        assert client.pmids("litvar@rs1##") == frozenset({1, 2})
    assert "short of what the index claims" in caplog.text


def test_a_listing_record_with_no_id_is_this_tiers_error_not_a_key_error() -> None:
    """A bare `KeyError` walks past every handler in this tier; the client owes its own type."""
    client = LitvarClient(
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda _r: httpx.Response(200, text='[{"rsid": "rs1", "pmids_count": 2}]')
            )
        ),
        gate=_instant_gate(),
    )
    with pytest.raises(LitvarError):
        client.autocomplete("rs1")


def test_a_non_string_rsid_does_not_crash_the_exact_match_filter() -> None:
    """`(node.rsid or "").lower()` raised `AttributeError` on a numeric field before it was coerced."""
    client = LitvarClient(
        client=httpx.Client(
            transport=httpx.MockTransport(
                lambda _r: httpx.Response(
                    200,
                    text='[{"_id": "litvar@rs1##", "rsid": 1, "flag_rsid_variant": true}]',
                )
            )
        ),
        gate=_instant_gate(),
    )
    # Coerced, so the filter runs — and `1` is not `rs1`, so it correctly answers nothing.
    assert client.position_node("rs1") is None
    assert client.autocomplete("rs1")[0].rsid == "1"


def test_a_one_sided_indel_is_anchored_with_the_modules_own_base(tmp_path: Path) -> None:
    """PALB2 rs515726117 — the registry states a deletion with an empty `allele` and no anchor base.

    Neither side of that is a `ref`/`alts` pair, so the comparison needs the reference base
    immediately before the event, and the module's own row already states it. Anchoring with anything
    else would put a wrong `ref` on a right position, which is a false match rather than a missing
    one — so the second half of this test authors a different deleted base and gets no match.

    The chromosome, the interbase position and the deleted base all come off the recorded registry
    payload; only the anchor base is the module's, which is the whole design.
    """
    registry_payload = json.loads((SLICE / "registry_CA167019.json").read_text(encoding="utf-8"))
    grch38 = next(
        allele for allele in registry_payload["genomicAlleles"] if allele.get("referenceGenome") == "GRCh38"
    )
    coordinate = grch38["coordinates"][0]
    chrom, start = grch38["chromosome"], coordinate["start"]
    deleted = coordinate["referenceAllele"]
    assert coordinate["allele"] == "", "the fixture is no longer the one-sided shape this is about"

    def row(ref: str, alts: str) -> str:
        return (
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\n"
            f"rs515726117,{chrom},{start},{ref},{alts},{alts}/{ref},risk,c\n"
        )

    # The anchor base is the module's; the deleted base is the registry's.
    matched = _cover(_spec(tmp_path / "match", variants__csv=row(f"G{deleted}", "G")))
    (locus,) = matched.loci
    assert (locus.tier, locus.matched_caids) == ("allele", ("CA167019",))
    assert locus.allele_pmids == len(_recorded_pmids("litvar@CA167019#rs515726117##"))

    # A row naming a different deleted base is a different allele, and the REF guard refuses it.
    other = "A" if deleted != "A" else "T"
    refused = _cover(_spec(tmp_path / "refuse", variants__csv=row(f"G{other}", "G")))
    (locus,) = refused.loci
    assert (locus.tier, locus.reason) == ("position", "allele_nodes_name_other_alleles")


def test_a_row_with_no_position_cannot_anchor_and_says_so_rather_than_guessing(
    tmp_path: Path,
) -> None:
    """The corpus's own case: `hboc_palb2` authors this locus as a bare `A/AC` genotype.

    With no `chrom`/`start`/`ref` there is no base to anchor on, and a guessed one would be a false
    match. The tier is undecided — `unchecked`, not `position` — because whether one of the allele
    nodes is this module's allele was never settled.
    """
    spec = _spec(
        tmp_path,
        variants__csv="rsid,genotype,state,conclusion\nrs515726117,A/AC,risk,c\n",
    )
    (locus,) = _cover(spec).loci
    assert (locus.tier, locus.reason) == ("unchecked", "allele_not_comparable")
    # The position node was still read, so its numbers travel.
    assert locus.position_pmids == len(_recorded_pmids("litvar@rs515726117##"))
    assert locus.caids_with_a_node == ("CA167019",)


def test_a_reason_never_names_a_caid_the_index_holds_no_node_for(tmp_path: Path) -> None:
    """A sentence that says "the index holds allele nodes (CA1, CA2)" must mean nodes it holds.

    `clingen_ids` on a position node is what the *locus* names; only some of those have a node, and
    only those were ever consulted. The two lists are kept apart on the record and the sentences read
    the second.
    """
    coverage = LocusCoverage(
        rsid="rs1",
        asked_tier="allele",
        tier="position",
        reason="allele_nodes_name_other_alleles",
        caids_at_locus=("CA1", "CA2"),
        caids_with_a_node=("CA1",),
    )
    sentence = coverage_reason(coverage)
    assert "CA1" in sentence and "CA2" not in sentence


# ── the reasons, the roster and the record ──────────────────────────────────────────────────────


def test_every_tier_has_arms_and_every_arm_has_its_own_sentence() -> None:
    """A verdict function with several arms owes a reason function with the same arms, pairwise
    distinct (`@answered-is-not-absent`). Walked, so an arm added without a sentence fails here."""
    assert set(COVERAGE_REASON_TIER) == VALID_COVERAGE_REASON
    assert set(COVERAGE_REASON_TIER.values()) == VALID_COVERAGE_TIER

    sentences = {
        reason: coverage_reason(
            LocusCoverage(
                rsid="rs1",
                asked_tier="allele",
                tier=COVERAGE_REASON_TIER[reason],
                reason=reason,
                caids_at_locus=("CA1",),
                matched_caids=("CA1",),
            )
        )
        for reason in sorted(VALID_COVERAGE_REASON)
    }
    assert len(set(sentences.values())) == len(sentences), sorted(sentences.values())


def test_the_locus_roster_is_every_rsid_bearing_authored_table(tmp_path: Path) -> None:
    """Derived from `DRAFTABLE`, never restated — a table kind added later joins by existing.

    An equality over the walked set (`@registry-completeness`), not a floor.
    """
    from just_dna_compiler.draft import DRAFTABLE
    from just_dna_format.base import AuthoredModel

    walked = {
        name
        for name, model in DRAFTABLE.items()
        if isinstance(model, type)
        and issubclass(model, AuthoredModel)
        and "rsid" in model.model_fields
        and names_module_sites(model)
    }
    assert set(rsid_bearing_tables()) == walked

    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
        haplotypes__csv=("haplotype_name,rsid,chrom,start,ref,allele,gene\ne4,rs7412,19,44908822,C,C,APOE\n"),
    )
    roster = module_loci(spec)
    # Both tables contributed, and the allele columns came off the models rather than a list here.
    assert set(roster.rsids) == {"rs429358", "rs7412"}
    assert set(roster.alleles["rs429358"]) == {"C", "T"}
    assert roster.alleles["rs7412"] == ["C"]
    assert set(roster.read) >= {"variants.csv", "haplotypes.csv"}


def test_a_score_term_names_the_allele_it_counts(tmp_path: Path) -> None:
    """`model_terms.csv` was on the roster with no allele, so a term's locus could only be matched through
    `resolution.csv` (RM576). The effect allele is the module's own statement and is read like any other."""
    spec = _spec(
        tmp_path,
        model_terms__csv=("model,rsid,effect_allele,coefficient\nm,rs12913832,A,1.5\nm,rs1800407,T,0.5\n"),
    )
    roster = module_loci(spec)
    assert "model_terms.csv" in roster.read
    assert roster.alleles == {"rs12913832": ["A"], "rs1800407": ["T"]}


def test_a_caid_recorded_in_resolution_csv_answers_without_a_registry_lookup(
    tmp_path: Path,
) -> None:
    """RM153 puts the module's own allele identity in `resolution.csv`; that is the shortest route.

    The registry transport refuses every request here, so a pass that reached for it would land on
    `registry_unreachable` rather than an allele answer.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\nrs429358,19,44908684,T,C,C/T,risk,c\n"
        ),
        resolution__csv=(
            "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,caid,source,status\n"
            "rs429358,rs429358,19,44908684,T,C,GRCh38,0,CA127512,manual,resolved\n"
        ),
    )
    report = _cover(spec, registry_handler=lambda request: httpx.Response(503, json={"detail": "down"}))
    (locus,) = report.loci
    assert (locus.tier, locus.matched_caids) == ("allele", ("CA127512",))
    assert "resolution.csv" in report.tables_read


def test_the_record_names_the_tier_and_counts_the_degraded_loci(tmp_path: Path) -> None:
    """A coverage answer that does not say which tier answered is the defect this item is about.

    `findings` is the loci where an allele-level question came back position-level; an absence is an
    answered zero and is not one of those. `subjects` is what was answered, so a locus nothing was
    learned about never lands in the denominator.
    """
    spec = _spec(
        tmp_path,
        variants__csv=(
            "rsid,chrom,start,ref,alts,genotype,state,conclusion\n"
            "rs429358,19,44908684,T,C,C/T,risk,c\n"
            "rs9366637,6,26098474,C,T,C/T,risk,c\n"
            "rs776994377,6,26090951,G,C,C/C,risk,c\n"
        ),
    )
    report = _cover(spec)
    (record,) = verification_records(report)

    tiers = {locus.rsid: locus.tier for locus in report.loci}
    assert tiers == {"rs429358": "allele", "rs9366637": "position", "rs776994377": "absent"}
    assert record.check == "literature_coverage"
    assert record.source == "litvar"
    assert record.subjects == len(report.answered) == 3
    assert record.findings == len(report.degraded) == 1
    for word in ("allele tier", "position tier", "absent"):
        assert word in record.detail
    assert "rs9366637" in record.detail
    assert str(report.position_only_residue) in record.detail
    # The residue is the sum over the loci that have one, not over the loci.
    assert report.position_only_residue == sum(locus.position_only_pmids or 0 for locus in report.loci)


def test_a_module_naming_no_rsid_records_nothing_to_check(tmp_path: Path) -> None:
    """A skip, not a zero: `0 loci, 0 findings` would read as a clean pass over an unasked question."""
    spec = _spec(tmp_path)
    report = check_literature_coverage(spec)
    (record,) = verification_records(report)
    assert report.loci == []
    assert record.skipped == "nothing_to_check"


_REFERENCE = SLICE.parents[1] / "reference_examples"
_HFE = _REFERENCE / "hfe_hemochromatosis"
_RESOLUTION_HEADER = (
    "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status,rsid_alternates\n"
)


def _csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _authored_fixture_rows(spec: Path) -> list[dict[str, str]]:
    return [row for name in rsid_bearing_tables() if (spec / name).exists() for row in _csv_rows(spec / name)]


def _fixture_rsids(rows: list[dict[str, str]]) -> set[str]:
    return {
        key_rsid(token) for row in rows for token in MULTI_SEP.split(row.get("rsid", "")) if token.strip()
    }


@pytest.mark.parametrize("resolved", [True, False])
def test_hfe_asks_each_identifiable_locus_once(tmp_path: Path, resolved: bool) -> None:
    spec = shutil.copytree(_HFE, tmp_path / "hfe")
    variants = _csv_rows(spec / "variants.csv")
    expected = _fixture_rsids(_authored_fixture_rows(spec))
    if resolved:
        expected.add("rs773443949")
    else:
        (spec / "resolution.csv").unlink()
    requests: list[str] = []

    def absent(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.params["query"])
        return httpx.Response(200, json=[])

    report = _cover(spec, handler=absent)
    assert set(requests) == expected and len(requests) == len(expected)
    (record,) = verification_records(report)
    assert record.subjects == len(expected)
    if resolved:
        roster = module_loci(spec)
        assert set(roster.alleles["rs773443949"]) == {row["alts"] for row in variants if not row["rsid"]}
        assert {locus.asked_tier for locus in report.loci if locus.rsid == "rs773443949"} == {"allele"}
        assert report.not_asked == []
    else:
        assert report.not_asked == ["6:26091590:G"]
        assert "1 coordinate locus not asked" in record.detail
        assert record.detail.count("6:26091590:G") == 1


@pytest.mark.parametrize("reason,status", [("offline", None), ("retired", 410), ("unreachable", 403)])
def test_skips_name_the_unasked_coordinates(tmp_path: Path, reason: str, status: int | None) -> None:
    spec = _spec(
        tmp_path, studies__csv="rsid,chrom,start,ref,pmid\nrs429358,,,,16199547\n,6,26091590,G,16199547\n"
    )
    if status is None:
        report = check_literature_coverage(spec, offline=True)
        assert check_literature_coverage(spec, offline=True) == report
    else:
        report = _cover(spec, handler=lambda _: httpx.Response(status))
    (record,) = verification_records(report)
    assert record.skipped == reason
    assert "1 coordinate locus not asked" in record.detail and "6:26091590:G" in record.detail


def test_coordinate_only_studies_report_sorted_loci_and_cap_examples(tmp_path: Path) -> None:
    ordered = ["2:10", "2:20:A", "2:20:G", "10:10:C", "X:10:C", "Y:10:C", "MT:10:C"]
    rows = [name.split(":") for name in reversed(ordered)]
    spec = _spec(
        tmp_path,
        studies__csv="chrom,start,ref,pmid\n"
        + "".join(f"{row[0]},{row[1]},{row[2] if len(row) > 2 else ''},16199547\n" for row in rows)
        + "chr2,20,g,25741868\n",
    )
    report = _cover(spec)
    (record,) = verification_records(report)
    assert record.skipped == "unsupported"
    assert report.not_asked == ordered
    assert f"{len(ordered)} coordinate loci not asked" in record.detail
    assert examples(ordered) in record.detail and ordered[-1] not in record.detail
    assert all(word in record.detail for word in ("enrich", "resolution.csv", "author the rsID"))


@pytest.mark.parametrize("matched", [False, True])
@pytest.mark.parametrize("build", ["GRCh37", "GRCh38"])
def test_coordinate_join_uses_its_own_key_and_build(tmp_path: Path, build: str, matched: bool) -> None:
    key = derive_variant_key(None, "6", 26091590, "G", "A", build=build)
    other = derive_variant_key(None, "6", 26091590, "G", "T", build=build)
    wrong_build = "GRCh37" if build == "GRCh38" else "GRCh38"
    resolutions = (
        _RESOLUTION_HEADER
        + f"{other},rs1800562,6,26091590,G,T,{build},0,manual,resolved,\n"
        + f"{key},rs7412,6,26091590,G,A,{wrong_build},0,manual,resolved,\n"
        + f"{key},rs429358,6,26091590,G,A,{build},1,manual,not_found,\n"
    )
    spec = _spec(
        tmp_path,
        variants__csv="chrom,start,ref,alts,genotype,state,conclusion\n6,26091590,G,A,A/G,risk,c\n",
        resolution__csv=resolutions,
    )
    (spec / "module_spec.yaml").write_text(_YAML + f"genome_build: {build}\n")
    if not matched:
        roster = module_loci(spec)
        assert roster.rsids == []
        assert roster.not_asked == ["6:26091590:G"]
        return
    # Even when one rsID is already asked, the coordinate's genotype adds its reference base to the bag.
    (spec / "studies.csv").write_text("rsid,pmid\nrs773443949,16199547\n")
    (spec / "resolution.csv").write_text(
        resolutions
        + f"{key},rs773443949,6,26091590,G,A,{build},2,manual,ambiguous,rs7412\n"
        + f"{key},rs9366637,6,26091590,G,A,{build},3,manual,resolved,\n"
    )
    roster = module_loci(spec)
    assert set(roster.rsids) == {"rs773443949", "rs9366637"}
    assert all(set(bag) == {"A", "G"} for bag in roster.alleles.values())
    assert roster.not_asked == []


@pytest.mark.parametrize("ref", ["G", "g"])
def test_allele_bearing_haplotype_with_a_position_key_rejects_another_alt(tmp_path: Path, ref: str) -> None:
    spec = _spec(
        tmp_path,
        haplotypes__csv=f"haplotype_name,chrom,start,ref,allele,gene\n*2,6,26091590,{ref},A,HFE\n",
        resolution__csv=_RESOLUTION_HEADER
        + f"6:26091590:{ref},rs773443949,6,26091590,G,T,GRCh38,0,manual,resolved,\n",
    )
    roster = module_loci(spec)
    assert roster.rsids == []
    assert roster.not_asked == ["6:26091590:G"]


def test_coordinate_model_term_asks_only_the_rsid_for_its_authored_alternate(tmp_path: Path) -> None:
    # A counted reference allele and an authored ALT both belong to the term. Its stamped key
    # is position-level even for an indel, and the model marks the counted allele on the field.
    spec = _spec(
        tmp_path,
        model_terms__csv="model,chrom,start,ref,alts,effect_allele,coefficient\n"
        "hirisplex_eye,6,26091590,G,A,G,1\n",
        resolution__csv=_RESOLUTION_HEADER
        + "6:26091590:G,rs773443949,6,26091590,G,A,GRCh38,0,manual,resolved,\n"
        + "6:26091590:G,rs1800562,6,26091590,G,T,GRCh38,1,manual,resolved,\n",
    )
    roster = module_loci(spec)
    assert {rsid: set(bag) for rsid, bag in roster.alleles.items()} == {"rs773443949": {"G", "A"}}
    assert roster.not_asked == []


def test_study_joins_current_build_placements_after_the_overlay(tmp_path: Path) -> None:
    spec = _spec(
        tmp_path,
        studies__csv="chrom,start,ref,pmid\nchr6,26091590,G,16199547\n",
        resolution__csv=_RESOLUTION_HEADER
        + "rs1800562,rs1800562,6,26091590,G,T,GRCh38,0,manual,resolved,\n"
        + "rs7412,rs7412,6,26091590,G,A,GRCh37,0,manual,resolved,\n",
        overrides__csv="table,subject,member,field,operation,value,reason,decided_by,decided_at\n"
        "resolution.csv,rs1800562,0,rsid,update,rs773443949,selected rsID,curator,2026-12-07\n",
    )
    report = _cover(spec, handler=lambda _: httpx.Response(200, json=[]))
    assert [(locus.rsid, locus.asked_tier) for locus in report.loci] == [("rs773443949", "position")]
    assert report.not_asked == []


def test_an_authored_rsid_and_coordinate_account_for_the_position(tmp_path: Path) -> None:
    spec = _spec(
        tmp_path,
        studies__csv="rsid,chrom,start,ref,pmid\n,6,26091590,G,16199547\n"
        "rs773443949,chr6,26091590,G,25741868\n",
    )
    roster = module_loci(spec)
    assert roster.rsids == ["rs773443949"] and roster.not_asked == []


def test_every_reference_coordinate_is_accounted_for() -> None:
    for spec_file in sorted(_REFERENCE.rglob("module_spec.yaml")):
        spec = spec_file.parent
        authored = _authored_fixture_rows(spec)
        places = {
            _place_in_fixture(row)
            for row in authored
            if row.get("chrom") and row.get("start") and not row.get("rsid")
        }
        named = {
            _place_in_fixture(row)
            for row in authored
            if row.get("rsid") and row.get("chrom") and row.get("start")
        }
        build = yaml.safe_load(spec_file.read_text()).get("genome_build", "GRCh38")
        resolution_path = spec / "resolution.csv"
        facts = _csv_rows(resolution_path) if resolution_path.exists() else []
        # These reference placements are at the authored position. The allele-mismatch and
        # cross-build fixtures above separately exercise when position alone would over-ask.
        ties = {
            (_place_in_fixture(row), row["rsid"])
            for row in facts
            if row["genome_build"] == build
            and row.get("chrom")
            and row.get("start")
            and row.get("rsid")
            and row.get("status") != "not_found"
        }
        roster = module_loci(spec)
        assert set(roster.rsids) == _fixture_rsids(authored) | {
            rsid for place, rsid in ties if place in places
        }, spec.name
        assert set(roster.not_asked) == places - named - {place for place, _ in ties}, spec.name


def _place_in_fixture(row: dict[str, str]) -> str:
    place = f"{key_compared('chrom', row['chrom'])}:{int(row['start'])}"
    return f"{place}:{key_allele('ref', row['ref'])}" if row.get("ref") else place


@pytest.mark.parametrize("named", [False, True])
def test_coverage_cli_attests_unasked_coordinates(
    tmp_path: Path, cli_text: Callable[[Result], str], named: bool
) -> None:
    spec = _spec(
        tmp_path,
        studies__csv="rsid,chrom,start,ref,pmid\n,6,26091590,G,16199547\n"
        + ("rs429358,,,,16199547\n" if named else ""),
    )
    result = CliRunner().invoke(app, ["litvar", "coverage", str(spec), "--offline", "--quiet"])
    assert result.exit_code == 0, result.output
    assert "1 coordinate locus not asked" in cli_text(result) and "6:26091590:G" in cli_text(result)
    (record,) = json.loads((spec / "verification.json").read_text())["records"]
    assert record["skipped"] == ("offline" if named else "unsupported")
    assert "6:26091590:G" in record["detail"]


def test_coverage_cli_empty_module_writes_no_attestation(
    tmp_path: Path, cli_text: Callable[[Result], str]
) -> None:
    spec = _spec(tmp_path)
    result = CliRunner().invoke(app, ["litvar", "coverage", str(spec), "--offline"])
    assert result.exit_code == 0
    assert "no authored table names an rsID" in cli_text(result)
    assert not (spec / "verification.json").exists()


# ── live ────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.network
def test_live_the_index_still_tiers_apoe_and_still_holds_nothing_for_the_civic_insertions() -> None:
    """Two live facts, and the second is the bound this lane ships with.

    The first is the shape, not the number: rs429358 has a position node and an allele node beside it,
    and the allele node is the smaller. The second is the refusal — the four candidate alleles the
    CIViC legacy-insertion probe worked out by hand have registered CAIDs and **no LitVar node**,
    because PubTator3 mines titles and abstracts and those alleles live in a table inside a paywalled
    paper. If a node ever appears for one of them this test fails, which is the right outcome: the
    documented bound would have moved and the documentation would need to say so.
    """
    index = LitvarClient()
    node = index.position_node("rs429358")
    assert node is not None
    caids = (index.node(node.node_id) or {}).get("clingen_ids") or []
    assert caids, "rs429358 lost its allele tier"
    allele = index.allele_node(str(caids[0]))
    assert allele is not None
    assert 0 < len(index.pmids(allele.node_id)) < len(index.pmids(node.node_id))

    for caid in ("CA2586965638", "CA2501268513", "CA2573048346", "CA2499307076"):
        assert index.allele_node(caid) is None, (
            f"{caid} now has a LitVar node — the bound in this lane's documentation has moved"
        )


@pytest.mark.parametrize("markers,loadings", [(True, False), (False, True), (True, True)])
def test_panel_has_no_resolution_or_literature_subjects(
    tmp_path: Path, markers: bool, loadings: bool
) -> None:
    spec = _spec(tmp_path, ancestry_groups__csv="population_index,population,source_label\n1,afr,African\n")
    if markers:
        (spec / "ancestry_markers.csv").write_text(
            "rsid,chrom,start,ref,alt,allele_frequencies\nrs429358,19,44908684,T,C,0.5\n"
        )
    if loadings:
        (spec / "ancestry_loadings.csv").write_text(
            "rsid,chrom,start,ref,alt,mean,std,loadings\nrs429358,19,44908684,T,C,1,1,1\n"
        )
        (spec / "ancestry_axes.csv").write_text("axis_index,singular_value\n1,2\n")
        # Made-up reference person.
        (spec / "ancestry_people.csv").write_text("person_id,population,axis_values\nInvented,afr,1\n")
    assert validate_spec(spec).valid
    assert collect_subjects(spec, []) == []
    assert module_loci(spec).rsids == []
    assert not {"ancestry_markers.csv", "ancestry_loadings.csv"} & set(rsid_bearing_tables())
