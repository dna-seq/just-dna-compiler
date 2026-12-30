"""RM671. Both Europe PMC supplement routes against live responses, with the supplements extra.

Each test asserts what its route promises: the files Europe PMC lists are the files fetched, each
download keeps to the byte allowance and the time limit, every listed file is searched (nothing
unread), and a passage the body does not contain is found in a supplement. No test pins bytes
or a passage, which a re-upload could move.
"""

import re
from contextlib import closing
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from just_dna_enricher import literature
from just_dna_enricher.literature import DEFAULT_SUPPLEMENT_MAX_BYTES, ArticleText, EuropePmcClient
from just_dna_format.spec import PMID_NONE, StudyRow

#: The live limit for these tests, under the pass's default: the chosen supplements are small, but
#: PMC10638443's archive took 26 to 34 s to its first byte and about 65 s in all on 2026-12-24, so
#: this leaves it room to be slow that day again while a stalled route still fails in minutes.
_SECONDS = 240.0


@dataclass
class _ObservedClient(EuropePmcClient):
    """Observe the bounded downloads the pass makes, without requesting a second copy to inspect."""

    supplement_seconds: float = _SECONDS
    members: set[str] = field(default_factory=set)
    downloads: dict[tuple[str, str], int] = field(default_factory=dict)
    addresses: dict[str, str | None] = field(default_factory=dict)

    def download_supplement(
        self,
        identifier: str,
        *,
        max_bytes: int,
        filename: str | None = None,
        mime_type: str = "",
        url: str | None = None,
    ) -> bytes:
        data = super().download_supplement(
            identifier, max_bytes=max_bytes, filename=filename, mime_type=mime_type, url=url
        )
        assert 0 < len(data) <= max_bytes <= DEFAULT_SUPPLEMENT_MAX_BYTES
        if filename is None:
            with ZipFile(BytesIO(data)) as archive:
                files = [item for item in archive.infolist() if not item.is_dir()]
                self.members = {Path(item.filename).name for item in files}
                assert sum(item.file_size for item in files) <= max_bytes
        else:
            key = (filename, mime_type)
            self.downloads[key] = self.downloads.get(key, 0) + len(data)
            self.addresses[filename] = url
        return data


def _check_search(
    client: EuropePmcClient,
    article: ArticleText,
    study: StudyRow,
    *,
    pmcid: str | None = None,
    preprint_id: str | None = None,
) -> None:
    assert article.text and article.supplementary_files is True
    assert article._supplement_links and not article._malformed_entries
    report = literature._SupplementReport(remaining=DEFAULT_SUPPLEMENT_MAX_BYTES)
    documents = list(
        report.texts(client, pmcid=pmcid, preprint_id=preprint_id, is_open=True, article=article)
    )
    # An unread file names its reason here, so a failure says which leg of the route broke.
    assert report.unread == {} and report.searched and documents, (pmcid or preprint_id, report.unread)
    assert 0 <= report.remaining < DEFAULT_SUPPLEMENT_MAX_BYTES
    # Require evidence the body alone cannot supply, without pinning a passage that may move
    # when the authors replace the supplement.
    passages = (text[start : start + 96] for text in documents for start in range(0, len(text), 96))
    quote = next(
        (part for part in passages if part.strip() and not literature.quote_matches(part, article.text)), None
    )
    assert quote is not None, pmcid or preprint_id
    study.provenance_quote = quote
    assert (
        literature._quotes_found(
            [study],
            text=article.text,
            files=documents,
            regex_timeout=literature.DEFAULT_REGEX_TIMEOUT,
            stop_on_hits=preprint_id is not None,
        )
        == 1
    )


@pytest.mark.network
def test_live_pmc_supplementary_files() -> None:
    """Xu et al. (2023), PMID 37950049, PMC10638443 (Sci Rep, cc by): a Mendelian randomisation study
    whose JATS lists one supplement, a PDF, and whose archive holds exactly that file (255 kB zipped).
    Chosen on 2026-12-24 for size: the first choice, PMC9729111 (Aragam et al. 2022, three PDFs and
    a GWAS workbook), took over half an hour without finishing that day, its archive restarting
    after a read timeout and a dropped stream. This archive's first byte came after 26 to 34 s, so
    it also exercises the read that must outlast the client's 30 s `timeout`.
    """
    assert literature._SUPPLEMENTS_AVAILABLE, "install just-dna-enricher[supplements]"
    # The observed client's download override keeps this test on the live archive route.
    with closing(_ObservedClient()) as client:
        pmid, pmcid = "37950049", "PMC10638443"
        record = client.lookup([pmid])[pmid]
        assert record["is_open_access"] is True and record["pmcid"] == pmcid
        article = client.fetch_article(pmcid)
        assert article is not None
        with pytest.raises(literature._OverCap):
            client.download_supplement(pmcid, max_bytes=1)
        _check_search(client, article, StudyRow(pmid=pmid), pmcid=pmcid)
        assert client.members == {name for name, _ in article._supplement_links}


@pytest.mark.network
def test_live_preprint_supplement_files() -> None:
    """PPR1355706 (doi 10.64898/2026.10.30.763114, cc by): its listing names one small supplement,
    `EMS222053-supplement-Appendix.pdf`. It is the preprint the first live run of this test failed
    on (2026-12-24): the repository's `type=FILE` request answers 403 "PDF link has expired or is
    invalid" for every PDF, 11 of 11 sampled that day, while the listing's own `url` serves it. So
    the pass must take each PDF from its listed address. PPR1129025's listed Word file then checks
    that the request by name still answers, for a listing that names no address.
    """
    assert literature._SUPPLEMENTS_AVAILABLE, "install just-dna-enricher[supplements]"
    with closing(_ObservedClient()) as client:
        doi = "10.64898/2026.10.30.763114"
        record = client.record_for_doi(doi)
        assert record and record["is_open_access"] is True and record["preprint_id"] == "PPR1355706"
        identifier = record["preprint_id"]
        article = client.fetch_article(identifier, preprint=True)
        assert article is not None
        listed = dict(article._supplement_urls)
        assert {name for name, _ in article._supplement_links} == set(listed), listed
        _check_search(client, article, StudyRow(pmid=PMID_NONE, doi=doi), preprint_id=identifier)
        assert set(client.downloads) == set(article._supplement_links)
        assert client.addresses == listed
        assert sum(client.downloads.values()) <= DEFAULT_SUPPLEMENT_MAX_BYTES

        # The request by name: the pass previously skipped Word (RM670). A one-byte allowance lets us see
        # the repository answer 200 with bytes (a refusal would raise `FulltextUnavailable` instead)
        # without moving the 20 MB file.
        word = client.fetch_article("PPR1129025", preprint=True)
        assert word is not None
        name, mime = next((n, m) for n, m in word._supplement_links if n.lower().endswith(".docx"))
        with pytest.raises(literature._OverCap):
            client.download_supplement("PPR1129025", max_bytes=1, filename=name, mime_type=mime)


@pytest.mark.network
def test_live_store_host_serves_an_unsigned_object() -> None:
    """The pm's probe downloaded this Word supplement from the public HTTPS endpoint."""
    with EuropePmcClient() as client:
        store = literature._PmcStoreClient(client)
        entries = dict(store.listing("PMC5632818"))
        key = next(k for k in entries if k.endswith("/gim201737x6.docx"))
        data = store.download(key, size=entries[key], max_bytes=DEFAULT_SUPPLEMENT_MAX_BYTES)
        assert len(data) == entries[key] and literature._docx_text(data)[0].strip()


@pytest.mark.network
def test_live_store_prefixes() -> None:
    """PMC9126806 had multiple prefixes in the measurement. Neither version outranks the other."""
    with EuropePmcClient() as client:
        entries = dict(literature._PmcStoreClient(client).listing("PMC9126806"))
        assert all(re.fullmatch(r"PMC9126806\.[0-9]+/.+", key) for key in entries)
        assert len({key.partition("/")[0] for key in entries}) > 1
        assert any(key.endswith("/EMS140784-supplement-Supplemental_methods.docx") for key in entries)


@pytest.mark.network
def test_live_store_article_names_and_figures() -> None:
    """Compare the selection with the same JATS links used in the live archive test."""
    with EuropePmcClient() as client:
        pmcid = "PMC10638443"
        article = client.fetch_article(pmcid)
        assert article and article._supplement_links
        names = [name for name, _ in article._supplement_links]
        entries = dict(literature._PmcStoreClient(client).listing(pmcid))
        versions = {key.partition("/")[0] for key in entries}
        assert versions and all(f"{v}/{v}.xml" in entries for v in versions)
        assert any(Path(key).suffix.lower() in literature._INLINE_IMAGES for key in entries)
        files = literature._store_supplements(entries, names, figures=article._figure_names)
        assert {Path(key).name for key in files} == set(names)


@pytest.mark.network
def test_live_store_missing_prefix_returns_an_empty_listing() -> None:
    with EuropePmcClient() as client:
        assert dict(literature._PmcStoreClient(client).listing("PMC999999999999999999")) == {}
