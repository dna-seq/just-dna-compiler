"""Authoring lookups — questions about a value, answered without writing one (0.5).

Offline by default. What is pinned: nothing reaches the filesystem, every answer that a later check
cross-examines comes back `applied=False` with a reason, and a check that could not run reports
`unchecked` rather than `absent` (`None` is not `False`).
"""

import json
from pathlib import Path

import httpx
import polars as pl
import pytest
from just_dna_compiler.hints import REDUNDANCY_BEARING
from just_dna_enricher import lookup as lookup_module
from just_dna_enricher.clients import CLIENT_FIELDS, LookupClients
from just_dna_enricher.eutils import NO_SUMMARY
from just_dna_enricher.grch37 import VALID_RECOVERY_OUTCOME
from just_dna_enricher.literature import CrossrefWork, EuropePmcClient
from just_dna_enricher.lookup import (
    CitationHint,
    as_report_rows,
    lookup_citation,
    lookup_variant,
)
from just_dna_format.findings import CodedWarning


class _FakeEutils:
    """An `EutilsClient` stand-in. Records what it was asked, so client reuse can be asserted."""

    def __init__(self, records: dict) -> None:
        self.records = records
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def esummary(self, db: str, ids: list[str]) -> dict:
        self.calls.append((db, tuple(ids)))
        return {uid: self.records[uid] for uid in ids if uid in self.records}

    def close(self) -> None:  # pragma: no cover - nothing to release
        pass


class _FakeEuropePmc:
    def __init__(self, records: dict | None = None, dois: dict[str, list[str]] | None = None) -> None:
        self.records = records or {}
        self.dois = dois or {}
        self.doi_asked: list[str] = []

    def lookup(self, pmids: list[str]) -> dict:
        return {p: self.records[p] for p in pmids if p in self.records}

    def pmids_for_doi(self, doi: str) -> list[str]:
        self.doi_asked.append(doi)
        return list(self.dois.get(doi, []))

    def close(self) -> None:  # pragma: no cover
        pass


class _FakeCrossref:
    def __init__(self, answer: bool | None, work: CrossrefWork | None = None) -> None:
        self.answer = answer
        self.record = work or CrossrefWork(exists=answer)
        self.asked: list[str] = []

    def exists(self, doi: str) -> bool | None:
        return self.work(doi).exists

    def work(self, doi: str) -> CrossrefWork:
        self.asked.append(doi)
        return self.record

    def close(self) -> None:  # pragma: no cover
        pass


def test_offline_says_unchecked_rather_than_absent(tmp_path: Path) -> None:
    """A check that could not run is not a check that failed."""
    hint = lookup_variant(rsid="rs1801133", offline=True, ensembl_cache=tmp_path, clinvar_cache=tmp_path)
    assert hint.rsid_status is None  # not "absent"
    assert any("offline" in f.message for f in hint.findings)


def test_a_lookup_writes_nothing(tmp_path: Path) -> None:
    """The primary MUST-NOT, asserted by bytes."""
    (tmp_path / "sentinel.txt").write_text("untouched")
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    lookup_variant(rsid="rs1801133", offline=True, ensembl_cache=tmp_path, clinvar_cache=tmp_path)
    lookup_citation(pmid="12345678", offline=True)
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_a_missing_snapshot_is_reported_not_raised(tmp_path: Path) -> None:
    hint = lookup_variant(rsid="rs1801133", offline=True, ensembl_cache=tmp_path, clinvar_cache=tmp_path)
    assert hint.loci == []
    assert isinstance(hint.rsid_candidates, list)


class _FakeEnsembl:
    """An `EnsemblResolver` stand-in. `resolve_rsid` returns the same `(loci, source)` shape."""

    def __init__(self, loci: list[dict], source: str = "ensembl-rest", *, unreachable: bool = False) -> None:
        self.loci = loci
        self.source = source
        self.unreachable = unreachable
        self.asked: list[str] = []

    def resolve_rsid(self, rsid: str) -> tuple[list[dict] | None, str | None]:
        self.asked.append(rsid)
        if self.unreachable:
            return None, None  # could not ask — distinct from the empty answer below (S20)
        return list(self.loci), self.source

    def close(self) -> None:  # pragma: no cover - nothing to release
        pass


_H63D = {"chrom": "6", "start": 26090951, "ref": "C", "alts": "G,T"}


def test_a_cache_miss_falls_through_to_live_ensembl(tmp_path: Path) -> None:
    """Found by dogfooding: `hint` searched only the local snapshot and then said "not found in
    Ensembl". rs1799945 (HFE H63D) is served by Ensembl at 6:26090951 and was absent from the
    snapshot, so an advisory tool answered "no locus" where the pass it advises on answers a
    coordinate."""
    ensembl = _FakeEnsembl([_H63D])
    hint = lookup_variant(
        rsid="rs1799945",
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=ensembl, eutils=_FakeEutils({})),
    )
    assert ensembl.asked == ["rs1799945"]
    assert hint.loci == [_H63D]


def test_the_live_locus_is_labelled_live_and_not_as_a_snapshot(tmp_path: Path) -> None:
    """The provenance field is what an author reads to judge reproducibility, and it was hard-coded
    to `snapshot` — so a network answer claimed to come from a pinned file."""
    hint = lookup_variant(
        rsid="rs1799945",
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=_FakeEnsembl([_H63D]), eutils=_FakeEutils({})),
    )
    offered = {row["column"]: row for row in as_report_rows(hint)}
    assert {"chrom", "start", "ref", "alts"} <= set(offered)
    assert {row["source"] for row in offered.values()} == {"ensembl-rest"}
    # Still advisory: a live answer is not a licence to fill a redundancy-bearing cell.
    assert all(row["applied"] is False for row in offered.values())


def test_a_snapshot_hit_does_not_reach_the_network(tmp_path: Path) -> None:
    """Cache first, live only for a miss — `enrich()`'s order, so a provisioned snapshot costs
    nothing and the two surfaces cannot disagree about where an answer came from."""
    ensembl = _FakeEnsembl([_H63D])
    hint = lookup_variant(
        rsid="rs1799945",
        offline=True,
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=ensembl),
    )
    assert ensembl.asked == [] and hint.loci == []


def test_live_ensembl_not_knowing_it_either_is_said_plainly(tmp_path: Path) -> None:
    ensembl = _FakeEnsembl([])
    hint = lookup_variant(
        rsid="rs2000000000",
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=ensembl, eutils=_FakeEutils({})),
    )
    assert hint.loci == []
    assert any("live Ensembl has no GRCh38 locus" in f.message for f in hint.findings)
    # And the snapshot finding no longer claims to speak for Ensembl.
    assert not any("not found in Ensembl" in f.message for f in hint.findings)
    # An answered-empty records which link answered — the missing element that used to be the only
    # trace of a failure is now a present one stating the opposite (S20).
    assert "ensembl-rest" in hint.checked


def test_an_unreachable_ensembl_reports_unchecked_rather_than_absent(tmp_path: Path) -> None:
    """S20. Same call, same rsID, only the transport differs — and the two runs must not produce
    the same finding. `rs6567160` is a real MC4R BMI locus, so the old prose ("has no GRCh38 locus")
    was a false negative about a published variant, at `info`, where nothing draws the eye."""
    ensembl = _FakeEnsembl([], unreachable=True)
    hint = lookup_variant(
        rsid="rs6567160",
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=ensembl, eutils=_FakeEutils({})),
    )
    assert ensembl.asked == ["rs6567160"] and hint.loci == []
    unchecked = [f for f in hint.findings if "could not be reached" in f.message]
    assert len(unchecked) == 1
    assert unchecked[0].level == "warning"  # the caller has to decide whether to re-run
    # The claim that inverted the judgment is gone, and so is the inference-from-absence.
    assert not any("has no GRCh38 locus" in f.message for f in hint.findings)
    assert "ensembl-rest" not in hint.checked


def test_an_unanchorable_ensembl_answer_is_named_as_such_not_as_unreachable(tmp_path: Path) -> None:
    """RM268's fourth outcome, `(None, source)`: Ensembl answered with a one-sided indel whose anchor
    base could not be read. Unchecked, like S20, but the request did not fail and the words say so."""

    class _Unanchorable(_FakeEnsembl):
        def resolve_rsid(self, rsid: str) -> tuple[list[dict] | None, str | None]:
            self.asked.append(rsid)
            return None, "ensembl-rest"

    ensembl = _Unanchorable([])
    hint = lookup_variant(
        rsid="rs8176719",
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=ensembl, eutils=_FakeEutils({})),
    )
    assert ensembl.asked == ["rs8176719"] and hint.loci == []
    unanchored = [f for f in hint.findings if "anchor base could not be read" in f.message]
    assert len(unanchored) == 1 and unanchored[0].level == "warning"
    assert not any("could not be reached" in f.message for f in hint.findings)
    assert not any("has no GRCh38 locus" in f.message for f in hint.findings)


def _snapshot(tmp_path: Path, name: str, rows: dict) -> Path:
    """A **populated** reference that simply lacks the rsID under test.

    Every test above hands `lookup_variant` an empty directory, so `resolve_*_reference` finds no
    snapshot and the per-rsID miss warning is never emitted at all. That is why S61's defect sat in a
    green suite: the only line that could produce it was unreachable from the fixtures.
    """
    data = tmp_path / name / "data"
    data.mkdir(parents=True)
    pl.DataFrame(rows).write_parquet(data / "chr.parquet")
    return tmp_path / name


def _ensembl_snapshot(tmp_path: Path) -> Path:
    return _snapshot(
        tmp_path,
        "ens",
        {"id": ["rs1801133"], "chrom": ["1"], "start": [11856377], "ref": ["G"], "alt": ["A"]},
    )


def _clinvar_snapshot(tmp_path: Path) -> Path:
    return _snapshot(
        tmp_path, "cv", {"rsid": ["rs334"], "chrom": ["11"], "start": [5227002], "ref": ["T"], "alt": ["A"]}
    )


_LCT = {"chrom": "2", "start": 135851076, "ref": "G", "alts": "A"}


def test_a_snapshot_miss_does_not_call_the_position_unset_once_live_fills_it(tmp_path: Path) -> None:
    """S61. The cache link answered a question it could not yet know the answer to.

    `lookup_variant` returned rs4988235 at 2:135851076 *and* a finding saying the position remained
    unset, in one payload — the live leg that filled it runs after the link that spoke. A consumer
    whose reader is an agent is told everywhere to trust findings over bare values, so the two halves
    of one response disagree about whether the lookup succeeded.
    """
    hint = lookup_variant(
        rsid="rs4988235",
        ensembl_cache=_ensembl_snapshot(tmp_path),
        clinvar_cache=_clinvar_snapshot(tmp_path),
        clients=LookupClients(ensembl=_FakeEnsembl([_LCT]), eutils=_FakeEutils({})),
    )
    assert hint.loci == [_LCT]
    assert not any("remains unset" in f.message for f in hint.findings)
    # The miss itself is still on the record: knowing the local snapshot is incomplete is what tells
    # an author whether to warm it, and dropping that was the repair the reporter argued against.
    assert any("not in the injected Ensembl snapshot" in f.message for f in hint.findings)


def test_the_clinvar_link_names_the_snapshot_it_searched_rather_than_clinvar(tmp_path: Path) -> None:
    """The twin of the Ensembl link, and it kept the wording that link was fixed out of.

    `clinvar.lookup_loci` is documented as signature-identical to `resolver.lookup_loci` — "one
    implementation, no drift" — but only the Ensembl half was reworded when it stopped speaking for
    its source. A snapshot that does not carry an rsID is not ClinVar declining to know it.
    """
    hint = lookup_variant(
        rsid="rs4988235",
        ensembl_cache=_ensembl_snapshot(tmp_path),
        clinvar_cache=_clinvar_snapshot(tmp_path),
        clients=LookupClients(ensembl=_FakeEnsembl([_LCT]), eutils=_FakeEutils({})),
    )
    assert any("not in the injected ClinVar snapshot" in f.message for f in hint.findings)
    assert not any("not found in ClinVar" in f.message for f in hint.findings)


@pytest.mark.parametrize(
    "kwargs, clients",
    [
        (
            {"offline": True},
            lambda: LookupClients(ensembl=_FakeEnsembl([])),
        ),
        (
            {},
            lambda: LookupClients(ensembl=_FakeEnsembl([]), eutils=_FakeEutils({})),
        ),
        (
            {},
            lambda: LookupClients(ensembl=_FakeEnsembl([], unreachable=True), eutils=_FakeEutils({})),
        ),
    ],
    ids=["offline", "live-answered-empty", "live-unreachable"],
)
def test_an_rsid_no_link_placed_still_ends_with_the_position_stated_unset(
    tmp_path: Path, kwargs: dict, clients
) -> None:
    """Moving the sentence must not lose it. Each way a run can end unresolved still says so.

    The clause was load-bearing offline, where a snapshot miss really is the end of the road, and the
    reporter's ask was that it stop being asserted early — not that it stop being said.
    """
    hint = lookup_variant(
        rsid="rs4988235",
        ensembl_cache=_ensembl_snapshot(tmp_path),
        clinvar_cache=_clinvar_snapshot(tmp_path),
        clients=clients(),
        **kwargs,
    )
    assert hint.loci == []
    unset = [f for f in hint.findings if f.message == "rs4988235: position remains unset"]
    assert len(unset) == 1 and unset[0].level == "info"


def test_a_position_only_lookup_is_never_told_its_position_is_unset(tmp_path: Path) -> None:
    """The guard on the closing finding. A position-only question fills `rsid_candidates`, never
    `loci`, so an unguarded "position remains unset" would replace one false sentence with another —
    addressed this time to the caller who supplied the position."""
    hint = lookup_variant(
        chrom="1",
        start=11856377,
        ref="G",
        offline=True,
        ensembl_cache=_ensembl_snapshot(tmp_path),
        clinvar_cache=_clinvar_snapshot(tmp_path),
        clients=LookupClients(),
    )
    assert not any("remains unset" in f.message for f in hint.findings)


def test_a_known_pmid_offers_its_doi_but_never_applies_it() -> None:
    """The DOI arrives free with the existence check — and is exactly what
    `literature._doi_conflicts` compares the authored one against, so it stays advisory."""
    eutils = _FakeEutils(
        {
            "12345678": {
                "uid": "12345678",
                "articleids": [
                    {"idtype": "doi", "value": "10.1234/abc"},
                    {"idtype": "pmcid", "value": "PMC123"},
                ],
            }
        }
    )
    clients = LookupClients(eutils=eutils, europepmc=_FakeEuropePmc())
    hint = lookup_citation(pmid="12345678", clients=clients)
    assert hint.pmid_exists is True
    assert hint.registry_doi == "10.1234/abc"
    offered = as_report_rows(hint)
    assert [row["column"] for row in offered] == ["doi"]
    assert offered[0]["applied"] is False
    assert offered[0]["refusal"] == "redundancy_bearing"


def test_a_real_pmid_for_the_wrong_paper_is_catchable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Existence cannot detect fabrication; identity can (S12).

    The failure is demonstrated rather than described: a caller who meant one paper and recalled a
    PMID belonging to another gets `pmid_exists=True` from both, so the *only* thing that separates
    them is what the record says it is — which is why the hint has to carry it. The payload uses the
    real esummary field names (`fulljournalname`, `pubdate`, `sortfirstauthor`), since a parse against
    invented keys would pass this test and fail against PubMed.
    """
    meant, recalled = "29165669", "29165670"
    eutils = _FakeEutils(
        {
            meant: {
                "uid": meant,
                "articleids": [],
                "title": "MTHFR C677T and homocysteine in coronary disease.",
                "fulljournalname": "The New England Journal of Medicine",
                "pubdate": "2017 Nov 20",
                "sortfirstauthor": "Smith J",
            },
            recalled: {
                "uid": recalled,
                "articleids": [],
                "title": "Chloroplast biogenesis in Arabidopsis.",
                "fulljournalname": "Plant Cell",
                "pubdate": "2003",
                "sortfirstauthor": "Okuda T",
            },
        }
    )
    clients = LookupClients(eutils=eutils, europepmc=_FakeEuropePmc())

    both = [lookup_citation(pmid=p, clients=clients) for p in (meant, recalled)]
    assert [h.pmid_exists for h in both] == [True, True], "existence cannot tell these apart"
    assert both[0].title != both[1].title, "identity can"

    hint = both[1]
    assert hint.journal == "Plant Cell"
    assert hint.year == "2003"  # leading four digits of a free-form pubdate
    assert hint.first_author == "Okuda T"
    assert both[0].year == "2017"  # '2017 Nov 20' -> '2017', nothing invented
    named = [f for f in hint.findings if "existence is not identity" in f.message]
    assert len(named) == 1 and named[0].level == "info"
    assert "Chloroplast biogenesis" in named[0].message


def test_metadata_absent_from_the_record_stays_none() -> None:
    """`None` means PubMed did not say — never an empty string, and never an invented year."""
    eutils = _FakeEutils({"1": {"uid": "1", "articleids": [], "title": "  ", "pubdate": "n.d."}})
    hint = lookup_citation(pmid="1", clients=LookupClients(eutils=eutils, europepmc=_FakeEuropePmc()))
    assert hint.pmid_exists is True
    assert (hint.title, hint.journal, hint.year, hint.first_author) == (None, None, None, None)
    assert not [f for f in hint.findings if "existence is not identity" in f.message]


def test_a_pmid_pubmed_does_not_know_is_reported_false_not_none() -> None:
    """Existence was answered — negatively. Distinct from 'could not ask'."""
    eutils = _FakeEutils({"999999999": {"uid": "999999999", "error": NO_SUMMARY}})
    hint = lookup_citation(pmid="999999999", clients=LookupClients(eutils=eutils))
    assert hint.pmid_exists is False
    assert any(f.level == "warning" for f in hint.findings)


def test_a_pmid_that_could_not_be_asked_stays_none() -> None:
    hint = lookup_citation(pmid="12345678", clients=LookupClients(eutils=_FakeEutils({})))
    assert hint.pmid_exists is None


def test_crossref_tri_state_is_carried_through() -> None:
    for answer in (True, False, None):
        crossref = _FakeCrossref(answer)
        hint = lookup_citation(
            doi="10.1234/abc", clients=LookupClients(crossref=crossref, europepmc=_FakeEuropePmc())
        )
        assert hint.doi_exists is answer
        # the AUTHORED doi is what gets checked — a derived one exists by construction
        assert crossref.asked == ["10.1234/abc"]


_ENATTAH = CrossrefWork(
    exists=True,
    title="Identification of a variant associated with adult-type hypolactasia",
    journal="Nature Genetics",
    year="2002",
    first_author="Enattah NS",
)


def test_a_doi_alone_names_the_paper_it_found() -> None:
    """S113: `doi_exists=True` with every identity field null and `findings: []` was the whole answer.

    The fields fill from Crossref's record, and a finding names the paper in prose — the phrase is
    pinned because a caller reading findings rather than fields greps for it (`@warning-text-is-api`).
    """
    crossref = _FakeCrossref(True, _ENATTAH)
    hint = lookup_citation(
        doi="10.1038/ng826", clients=LookupClients(crossref=crossref, europepmc=_FakeEuropePmc())
    )
    assert (hint.title, hint.journal, hint.year, hint.first_author) == (
        _ENATTAH.title,
        _ENATTAH.journal,
        _ENATTAH.year,
        _ENATTAH.first_author,
    )
    [named] = [f for f in hint.findings if f.column == "doi"]
    assert named.level == "info"
    assert named.message.startswith(f"DOI 10.1038/ng826 names: {_ENATTAH.title!r}")
    assert "existence is not identity" in named.message
    assert crossref.asked == ["10.1038/ng826"]


def test_a_record_with_no_title_says_so_rather_than_returning_silent_nulls() -> None:
    """A dataset or preprint may carry a Crossref record and no title — the S113 shape one case
    narrower. The null must not read as "no such paper" or as "not asked"."""
    crossref = _FakeCrossref(True, CrossrefWork(exists=True, year="2024"))
    hint = lookup_citation(
        doi="10.5061/dryad.x", clients=LookupClients(crossref=crossref, europepmc=_FakeEuropePmc())
    )
    assert hint.doi_exists is True and hint.title is None and hint.year == "2024"
    assert any("names no title" in f.message and f.column == "doi" for f in hint.findings)


def test_with_both_identifiers_pubmed_fills_and_the_doi_title_is_reported_beside_it() -> None:
    """Two answers to one question go side by side: the PMID's record fills the fields (`StudyRow` is
    keyed on it), and the DOI's title still arrives as its own finding, so a pair naming two different
    papers shows two titles rather than one silently kept."""
    eutils = _FakeEutils({"1": {"uid": "1", "articleids": [], "title": "A different paper."}})
    crossref = _FakeCrossref(True, _ENATTAH)
    hint = lookup_citation(
        pmid="1",
        doi="10.1038/ng826",
        clients=LookupClients(eutils=eutils, europepmc=_FakeEuropePmc(), crossref=crossref),
    )
    assert hint.title == "A different paper."
    assert hint.journal == _ENATTAH.journal  # PubMed left it unset, so Crossref's fills it
    messages = [f.message for f in hint.findings]
    assert any(m.startswith("PMID 1 names: 'A different paper.'") for m in messages)
    assert any(m.startswith(f"DOI 10.1038/ng826 names: {_ENATTAH.title!r}") for m in messages)


# ── RM263: a DOI's PMID, through Europe PMC ──────────────────────────────────────────────────────


def test_a_doi_alone_gets_its_pmid_as_an_advisory_and_both_titles_side_by_side() -> None:
    """`10.1038/ng826` is PMID 11788828 (Enattah 2002, not in PMC: the case NCBI's converter misses).
    The PMID is offered, never written; PubMed is then asked which paper it is; and Crossref's title
    and PubMed's arrive as two `info` findings that nothing compares."""
    eutils = _FakeEutils(
        {"11788828": {"uid": "11788828", "articleids": [], "title": "Identification of a variant."}}
    )
    europepmc = _FakeEuropePmc(dois={"10.1038/ng826": ["11788828"]})
    hint = lookup_citation(
        doi="10.1038/ng826",
        clients=LookupClients(eutils=eutils, europepmc=europepmc, crossref=_FakeCrossref(True, _ENATTAH)),
    )
    [advisory] = [a for a in hint.alterations if a.column == "pmid"]
    assert (advisory.after, advisory.applied, advisory.refusal, advisory.source) == (
        "11788828",
        False,
        "redundancy_bearing",
        "europepmc",
    )
    assert hint.pmid is None  # never filled
    assert eutils.calls == [("pubmed", ("11788828",))]
    titles = [f for f in hint.findings if " names: " in f.message]
    assert {f.level for f in titles} == {"info"}
    assert any(f.message.startswith("PMID 11788828 names: 'Identification of a variant.'") for f in titles)
    assert any(f.message.startswith(f"DOI 10.1038/ng826 names: {_ENATTAH.title!r}") for f in titles)


def test_several_pmids_for_one_doi_withhold_the_advisory_and_name_them_all() -> None:
    europepmc = _FakeEuropePmc(dois={"10.1/x": ["111", "222"]})
    eutils = _FakeEutils({})
    hint = lookup_citation(
        doi="10.1/x", clients=LookupClients(eutils=eutils, europepmc=europepmc, crossref=_FakeCrossref(True))
    )
    assert not [a for a in hint.alterations if a.column == "pmid"]
    [warned] = [f for f in hint.findings if f.level == "warning" and f.column == "pmid"]
    assert "111" in warned.message and "222" in warned.message
    assert eutils.calls == []  # no PMID was picked, so PubMed is not asked about one


def test_no_pmid_for_a_doi_is_europe_pmcs_answer_not_pubmeds() -> None:
    hint = lookup_citation(
        doi="10.5061/dryad.x", clients=LookupClients(europepmc=_FakeEuropePmc(), crossref=_FakeCrossref(True))
    )
    [said] = [f for f in hint.findings if f.column == "pmid"]
    assert said.level == "info"
    assert "Europe PMC holds no PubMed record" in said.message and "not PubMed's" in said.message


def test_an_authored_pmid_is_not_second_guessed_by_the_doi_route() -> None:
    europepmc = _FakeEuropePmc(dois={"10.1038/ng826": ["11788828"]})
    lookup_citation(
        pmid="1",
        doi="10.1038/ng826",
        clients=LookupClients(
            eutils=_FakeEutils({"1": {"uid": "1", "articleids": []}}),
            europepmc=europepmc,
            crossref=_FakeCrossref(True, _ENATTAH),
        ),
    )
    assert europepmc.doi_asked == []


def test_the_injected_client_is_reused_rather_than_rebuilt() -> None:
    """Each client owns a PacingGate; a fresh one per question would discard the rate-limit state."""
    eutils = _FakeEutils({"1": {"uid": "1", "articleids": []}, "2": {"uid": "2", "articleids": []}})
    clients = LookupClients(eutils=eutils, europepmc=_FakeEuropePmc())
    lookup_citation(pmid="1", clients=clients)
    lookup_citation(pmid="2", clients=clients)
    assert [call[1] for call in eutils.calls] == [("1",), ("2",)]


def _recorded_citation(pmid: str, *, omit_flag: bool = False) -> CitationHint:
    """Let the real Europe PMC client interpret the search reply. Omit unrelated PubMed title findings."""
    path = Path(__file__).resolve().parents[2] / "assets" / "europepmc_search_payload.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    if omit_flag:
        record = next(row for row in payload["resultList"]["result"] if row["pmid"] == pmid)
        del record["isOpenAccess"]
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=payload))
    eutils = _FakeEutils({pmid: {"uid": pmid, "articleids": []}})
    with EuropePmcClient(_client=httpx.Client(transport=transport)) as europepmc:
        return lookup_citation(pmid=pmid, clients=LookupClients(eutils=eutils, europepmc=europepmc))


def test_citation_reports_only_what_europe_pmc_serves() -> None:
    hint = _recorded_citation("31182865")
    assert hint.open_access is False
    assert hint.abstract_available is True
    [finding] = hint.findings
    assert finding.level == "info"
    assert finding.message == "Europe PMC does not list this paper as open access but serves the abstract."


def test_citation_code_reaches_the_python_caller_and_json_keeps_the_text() -> None:
    [finding] = _recorded_citation("31182865").findings
    message = finding.message
    assert isinstance(message, CodedWarning)
    assert message.code == "citation_not_open_access"
    assert message.carried
    assert json.loads(json.dumps(message)) == str(message)


@pytest.mark.parametrize(
    ("pmid", "open_access", "abstract"), [("29165669", True, True), ("12345678", False, False)]
)
def test_open_access_or_no_abstract_has_no_availability_finding(
    pmid: str, open_access: bool, abstract: bool
) -> None:
    hint = _recorded_citation(pmid)
    assert hint.open_access is open_access
    assert hint.abstract_available is abstract
    assert hint.findings == []


def test_unknown_open_access_with_an_abstract_withholds_the_finding() -> None:
    hint = _recorded_citation("31182865", omit_flag=True)
    assert hint.open_access is None
    assert hint.abstract_available is True
    assert hint.findings == []


def test_every_offered_column_is_one_the_compiler_calls_redundancy_bearing() -> None:
    """The two tiers must agree on which cells are the author's; a column offered here that the
    compiler does not protect would be a hole in the partition."""
    eutils = _FakeEutils(
        {"12345678": {"uid": "12345678", "articleids": [{"idtype": "doi", "value": "10.1234/abc"}]}}
    )
    hint = lookup_citation(pmid="12345678", clients=LookupClients(eutils=eutils, europepmc=_FakeEuropePmc()))
    for row in as_report_rows(hint):
        assert row["column"] in REDUNDANCY_BEARING, row["column"]


@pytest.mark.parametrize("kwargs", [{"rsid": "rs1801133"}, {"chrom": "1", "start": 11796321}])
def test_either_identifier_shape_is_accepted(kwargs: dict, tmp_path: Path) -> None:
    hint = lookup_variant(offline=True, ensembl_cache=tmp_path, clinvar_cache=tmp_path, **kwargs)
    assert hint.ambiguous is False  # nothing found, so nothing ambiguous


def test_every_advisory_column_has_its_refusal_stated_rather_than_defaulted() -> None:
    """`_REFUSAL_BY_COLUMN.get(column, "redundancy_bearing")` was a lookup with a default that is
    itself a member of the vocabulary: the next advisory column would have been handed the mildest
    refusal silently, where `identity_bearing` may be the right one, and every output assertion
    would have passed against it (`@lookup-with-a-default-hides-a-new-member`). Indexed strictly
    now, and the columns the module advises on — every literal first argument to `_advisory`, plus
    the ones a loop passes by name — are asserted to be exactly the map's keys."""
    import ast
    import inspect

    from just_dna_enricher import lookup

    tree = ast.parse(inspect.getsource(lookup))
    advised: set[str] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_advisory"):
            continue
        first = node.args[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            advised.add(first.value)
    # The one call passing a Name: `for column in ("chrom", "start", "ref", "alts")`.
    for node in ast.walk(tree):
        if isinstance(node, ast.For) and isinstance(node.target, ast.Name) and node.target.id == "column":
            assert isinstance(node.iter, ast.Tuple)
            advised.update(elt.value for elt in node.iter.elts if isinstance(elt, ast.Constant))
    from just_dna_compiler.hints import REFUSAL_REASONS

    assert advised <= set(lookup._REFUSAL_BY_COLUMN), (
        f"advised on without a stated refusal: {sorted(advised - set(lookup._REFUSAL_BY_COLUMN))}"
    )
    # The map may state a refusal for a column nothing advises on yet (`gene`, `trait_efo_id` since
    # 0.5.0): that is a decision recorded ahead of the lookup that would need it, not a dead entry.
    assert set(lookup._REFUSAL_BY_COLUMN.values()) <= REFUSAL_REASONS
    # And the lookup is a subscript, not a `.get` with a default — asserted on the AST rather than the
    # text, because the text now carries a comment saying exactly that.
    body = ast.parse(inspect.getsource(lookup._advisory))
    assert not [
        n for n in ast.walk(body) if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "get"
    ]


# ── S93 / RM205: labels in the payload, paths in one structured field ───────────────────────────


def test_checked_carries_lane_names_and_the_paths_live_in_snapshots(tmp_path: Path) -> None:
    """A hosted hint API must not have to scrub its directory layout out of the payload (S93).

    `checked` was a mixed set — `ensembl-rest` for the live leg and an absolute path for a snapshot
    — so a host serving it mapped every known path back to a lane name, inside finding prose too, an
    audit that has to be repeated every time a field is added. Now `checked` is labels only and
    `snapshots` is the one field that carries a path, keyed by the same labels."""
    ensembl, clinvar = _ensembl_snapshot(tmp_path), _clinvar_snapshot(tmp_path)
    hint = lookup_variant(rsid="rs1801133", offline=True, ensembl_cache=ensembl, clinvar_cache=clinvar)
    assert hint.loci, "the Ensembl snapshot carries rs1801133"
    # The coordinate links stop at the first snapshot that answers, so only `ensembl` was checked;
    # the ClinVar snapshot was still opened, by the clin_sig leg, so it is in `snapshots`.
    assert hint.checked == {"ensembl"}
    assert not any("/" in name or str(tmp_path) in name for name in hint.checked)
    assert hint.snapshots == {"ensembl": str(ensembl), "clinvar": str(clinvar)}
    assert not any(str(tmp_path) in f.message for f in hint.findings)


def test_an_unreadable_snapshot_is_named_by_its_label_and_its_path_is_still_on_record(
    tmp_path: Path,
) -> None:
    """The finding says which lane could not be read; where that lane's file is stays in `snapshots`."""
    broken = tmp_path / "broken"
    (broken / "data").mkdir(parents=True)
    (broken / "data" / "ensembl.parquet").write_bytes(b"not a parquet file")
    hint = lookup_variant(
        rsid="rs1801133", offline=True, ensembl_cache=broken, clinvar_cache=_clinvar_snapshot(tmp_path)
    )
    unreadable = [f for f in hint.findings if f.message.startswith("ensembl snapshot unreadable:")]
    assert len(unreadable) == 1
    assert "ensembl" not in hint.checked, "a snapshot that could not be read was not checked"
    assert hint.snapshots["ensembl"] == str(broken)
    assert "clinvar" in hint.checked and hint.snapshots["clinvar"] == str(tmp_path / "cv")


# ── S92 / RM206: one lazy path on the bundle, and the bundle closes what it built ────────────────


class _Closable:
    """A client stand-in that records whether it was closed and answers every leg with nothing."""

    def __init__(self) -> None:
        self.closed = 0

    def close(self) -> None:
        self.closed += 1

    def trait(self, curie: str):  # OntologyClient
        return None

    def esummary(self, db: str, ids: list[str]) -> dict:  # EutilsClient
        return {}


def test_every_client_field_is_built_once_kept_and_closed_by_the_bundle() -> None:
    """Walked over `CLIENT_FIELDS`, an equality with the dataclass's own client fields (S92).

    Two legs used to assign back onto the bundle and six built a per-request client they closed in a
    `finally`; the call site could not tell which, and only one of the eight was the leg whose
    unfilled field actually mattered. One path now: built under the lock, stored, closed by `close()`."""
    bundle = LookupClients()
    public_fields = {name for name in bundle.__dataclass_fields__ if not name.startswith("_")}
    assert set(CLIENT_FIELDS) == public_fields - {"answer_store"}
    assert all(getattr(bundle, name) is None for name in CLIENT_FIELDS)
    built: dict[str, _Closable] = {}
    calls: dict[str, int] = dict.fromkeys(CLIENT_FIELDS, 0)

    def factory_for(name: str):
        def factory() -> _Closable:
            calls[name] += 1
            return built.setdefault(name, _Closable())

        return factory

    for name in CLIENT_FIELDS:
        first = bundle.ensure(name, factory_for(name))
        second = bundle.ensure(name, factory_for(name))
        assert first is second is getattr(bundle, name), name
    assert calls == dict.fromkeys(CLIENT_FIELDS, 1)
    bundle.close()
    assert {name: client.closed for name, client in built.items()} == dict.fromkeys(CLIENT_FIELDS, 1)


def test_ensure_refuses_a_name_that_is_not_a_client_field() -> None:
    """A plain dataclass accepts `setattr` on any name, so a typo would build a client per call forever."""
    bundle = LookupClients()
    with pytest.raises(AttributeError, match="no client field 'gnomd'"):
        bundle.ensure("gnomd", _Closable)
    assert not hasattr(bundle, "gnomd")


def test_a_shared_bundle_builds_a_client_once_under_contention() -> None:
    import threading

    bundle = LookupClients()
    built: list[_Closable] = []
    lock = threading.Lock()

    def factory() -> _Closable:
        with lock:
            built.append(_Closable())
        return built[-1]

    threads = [threading.Thread(target=bundle.ensure, args=("gnomad", factory)) for _ in range(32)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(built) == 1 and bundle.gnomad is built[0]


def test_a_bundle_the_call_built_is_closed_by_the_call_and_an_injected_one_is_not(monkeypatch) -> None:
    """Ownership follows construction: the legs no longer close what they build, so the call does."""
    made: list[_Closable] = []
    monkeypatch.setattr(lookup_module, "OntologyClient", lambda: made.append(_Closable()) or made[-1])
    lookup_module.lookup_trait("EFO:0000001")
    assert [client.closed for client in made] == [1], "a one-shot question closes what it opened"

    bundle = LookupClients()
    lookup_module.lookup_trait("EFO:0000001", clients=bundle)
    assert bundle.ontology is made[-1] and made[-1].closed == 0, "an injected bundle stays open"
    lookup_module.lookup_trait("EFO:0000002", clients=bundle)
    assert len(made) == 2, "the second question reused the bundle's client"
    bundle.close()
    assert made[-1].closed == 1


def test_a_leg_that_used_to_close_per_request_now_keeps_the_client_on_the_bundle(monkeypatch) -> None:
    """`_check_pmid` was the per-request shape: `clients.eutils or EutilsClient()` closed in a `finally`.

    A host filling seven fields and leaving `eutils` unset had unpaced egress on that leg alone, and
    nothing at the call site said so. Now the first question fills the field and the second reuses it."""
    made: list[_Closable] = []
    monkeypatch.setattr(lookup_module, "EutilsClient", lambda: made.append(_Closable()) or made[-1])
    bundle = LookupClients()
    lookup_module.lookup_citation(pmid="12345678", clients=bundle)
    lookup_module.lookup_citation(pmid="12345679", clients=bundle)
    assert len(made) == 1 and bundle.eutils is made[0] and made[0].closed == 0


# ── frequencies are asked per allele (S108, RM255) ───────────────────────────────────────────────


class _FakeGnomad:
    """A `GnomadClient` stand-in over `fetch_frequencies`, recording what was asked in one call."""

    def __init__(self, records: dict[str, dict], *, unreachable: bool = False) -> None:
        self.records = records
        self.unreachable = unreachable
        self.calls: list[list[str]] = []

    def fetch_frequencies(self, variant_ids: list[str]) -> dict[str, dict]:
        self.calls.append(list(variant_ids))
        if self.unreachable:
            raise RuntimeError("gnomAD refused (429)")
        return {vid: self.records[vid] for vid in variant_ids if vid in self.records}

    def close(self) -> None:  # pragma: no cover - nothing to release
        pass


def _record(count: int, vrs_id: str) -> dict:
    return {
        "populations": [{"population": "nfe", "allele_count": count, "allele_number": 1000}],
        "vrs_id": vrs_id,
    }


#: The shape S108 was filed on: one rsID, one locus, two ALTs. `_H63D` is exactly this already.
_MULTI = _H63D


def _freq(tmp_path: Path, gnomad: _FakeGnomad, **over):
    return lookup_variant(
        rsid="rs1799945",
        frequencies=True,
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=_FakeEnsembl([_MULTI]), eutils=_FakeEutils({}), gnomad=gnomad),
        **over,
    )


def test_every_allele_of_a_multi_allelic_locus_is_asked_about(tmp_path: Path) -> None:
    """The defect: `6:26090951 C>G,T` made no request and no finding, so an empty `populations`
    read as "gnomAD has nothing" when the question had never been put."""
    gnomad = _FakeGnomad(
        {
            "6-26090951-C-G": _record(12, "ga4gh:VA.G"),
            "6-26090951-C-T": _record(34, "ga4gh:VA.T"),
        }
    )
    hint = _freq(tmp_path, gnomad)

    assert gnomad.calls == [["6-26090951-C-G", "6-26090951-C-T"]], "one batched call, both alleles"
    assert [(p["allele"], p["allele_count"]) for p in hint.populations] == [("G", 12), ("T", 34)]
    assert {p["population"] for p in hint.populations} == {"nfe"}


def test_each_population_row_names_the_allele_it_describes(tmp_path: Path) -> None:
    """Two rows per ancestry group, and nothing else in the row tells them apart."""
    gnomad = _FakeGnomad(
        {"6-26090951-C-G": _record(12, "ga4gh:VA.G"), "6-26090951-C-T": _record(34, "ga4gh:VA.T")}
    )
    hint = _freq(tmp_path, gnomad)

    by_allele = {p["allele"]: p for p in hint.populations}
    assert by_allele["G"]["variant_id"] == "6-26090951-C-G"
    assert by_allele["G"]["vrs_id"] == "ga4gh:VA.G" and by_allele["T"]["vrs_id"] == "ga4gh:VA.T"
    assert by_allele["G"]["allele_frequency"] == 12 / 1000


def test_the_hints_scalar_vrs_id_is_withheld_when_two_alleles_answered(tmp_path: Path) -> None:
    """`@vrsid-per-alt`: one id per ALT, so a scalar can only name a variant when one allele
    answered. First-wins would label the hint with one of two and say which nowhere."""
    both = _FakeGnomad(
        {"6-26090951-C-G": _record(12, "ga4gh:VA.G"), "6-26090951-C-T": _record(34, "ga4gh:VA.T")}
    )
    assert _freq(tmp_path, both).vrs_id is None

    one = _FakeGnomad({"6-26090951-C-T": _record(34, "ga4gh:VA.T")})
    hint = _freq(tmp_path, one)
    assert hint.vrs_id == "ga4gh:VA.T"


def test_a_callers_alt_narrows_the_question_to_that_allele(tmp_path: Path) -> None:
    """Suggestion (2) of the report: an author who names the allele gets that allele's counts."""
    gnomad = _FakeGnomad({"6-26090951-C-T": _record(34, "ga4gh:VA.T")})
    hint = _freq(tmp_path, gnomad, alts="T")

    assert gnomad.calls == [["6-26090951-C-T"]]
    assert [p["allele"] for p in hint.populations] == ["T"]


def test_an_alt_the_locus_does_not_offer_is_a_finding_not_an_empty_answer(tmp_path: Path) -> None:
    """The one case where the author asked about a variant this locus does not have. No request."""
    gnomad = _FakeGnomad({})
    hint = _freq(tmp_path, gnomad, alts="A")

    assert gnomad.calls == []
    [note] = [f.message for f in hint.findings if "frequencies not looked up" in f.message]
    assert "'A'" in note and "G,T" in note
    assert hint.populations == []


def test_an_allele_gnomad_does_not_know_is_named_by_itself(tmp_path: Path) -> None:
    """A `C>G,T` locus whose G is known and whose T is not says exactly that, per allele."""
    gnomad = _FakeGnomad({"6-26090951-C-G": _record(12, "ga4gh:VA.G")})
    hint = _freq(tmp_path, gnomad)

    assert [p["allele"] for p in hint.populations] == ["G"]
    [note] = [f.message for f in hint.findings if "no record" in f.message]
    assert note.endswith("6-26090951-C-T")


def test_a_locus_free_lookup_says_why_it_asked_nothing(tmp_path: Path) -> None:
    """The silent `return` the report found, in its other arm: no locus, so no coordinate to ask."""
    gnomad = _FakeGnomad({})
    hint = lookup_variant(
        rsid="rs1799945",
        frequencies=True,
        ensembl_cache=tmp_path,
        clinvar_cache=tmp_path,
        clients=LookupClients(ensembl=_FakeEnsembl([]), eutils=_FakeEutils({}), gnomad=gnomad),
    )

    assert gnomad.calls == []
    assert any("frequencies not looked up" in f.message for f in hint.findings)


def test_a_gnomad_outage_still_reports_rather_than_raises(tmp_path: Path) -> None:
    """Unchanged by RM255, and pinned because the rewrite moved the call it guards."""
    hint = _freq(tmp_path, _FakeGnomad({}, unreachable=True))
    assert any("frequencies unchecked" in f.message for f in hint.findings)
    assert hint.populations == []


_NETWORK = pytest.mark.network


@_NETWORK
def test_live_a_paywalled_doi_resolves_to_its_pmid() -> None:
    """Enattah 2002 is not in PMC, so NCBI's converter cannot answer; Europe PMC's search does."""
    hint = lookup_citation(doi="10.1038/ng826")
    assert [a.after for a in hint.alterations if a.column == "pmid"] == ["11788828"]


@_NETWORK
def test_live_a_non_english_doi_reports_two_titles_and_warns_on_neither() -> None:
    """Crossref holds the German title and PubMed its bracketed translation; both are `info`."""
    hint = lookup_citation(doi="10.1055/s-0041-111184")
    titles = [f for f in hint.findings if " names: " in f.message]
    assert len(titles) == 2 and {f.level for f in titles} == {"info"}


def test_recovery_levels_cover_the_outcome_vocabulary() -> None:
    assert lookup_module._RECOVERY_LEVEL.keys() == VALID_RECOVERY_OUTCOME
    assert lookup_module._RECOVERY_LEVEL["place_unknown"] == "warning"
