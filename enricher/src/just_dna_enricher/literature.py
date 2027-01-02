"""`enrich-literature` — the fourth pass: citations in, `literature.csv` out.

Closes the reachable part of the compiler's *"does the cited study support the row?"* blind spot. Three
questions, in increasing ambition and decreasing coverage:

1. **Does the citation exist?** PubMed `esummary`, batched. A nonexistent PMID comes back as a record
   carrying an `error` key, so this is a clean yes/no.
2. **Do the identifiers agree?** The DOI and PMCID arrive free in the same response. An *absent*
   authored DOI is filled here in the sidecar; an authored DOI that **contradicts** the registry is a
   finding. Neither is ever written back into `studies.csv` — the enricher does not edit authored files,
   because `content_signature` is defined as reference-independent, and a network fetch that could
   change it would make that documented property false.
3. **Does the quoted passage appear in the article?** Only for the open-access subset, and honestly
   labelled as such.

**All three are attested** (RM45): the pass writes `citation_existence`, `citation_identifier` and
`provenance_quote` into `verification.json` on its way out, including on the offline return, so a
module can say which of the three was put and over how many citations. Until 0.6 the answers reached
a log line and the result object and died there, which left a module whose citations had been checked
indistinguishable from one where the command was never run.

**Coverage is partial by nature, and saying so is part of the check.** A pass that reported "0 quotes
found" for an article it could not read would be describing its own reach as if it were a property of
the module. So the result separates *checked and not found* from *never retrievable* — `quotes_found`
is **null** rather than zero when no fulltext could be read — and, since dogfooding caught the
conflation, also from *nothing to check*: a citation with no authored quote asked no question and is
not counted against coverage. The same distinctions are carried into `manifest.literature`.

**Corrections to the drafted plan, made under probing rather than assumed:**

* The **PMC ID converter is not used**, though the plan budgeted for it. `esummary` already returns
  both `doi` and `pmc` in `articleids`, and Europe PMC's `search` returns `doi`/`pmcid` too — so the
  converter is a third request for data already in hand. Worse, it answers a *different question*: for
  PMID 12345678 (a real, indexed PubMed record) it replies `status: error, "Identifier not found in
  PMC"`, which is about PMC membership, not existence. Wiring it in as an existence check would report
  every paywalled article as a broken citation.
* **Europe PMC is not an existence oracle either.** Asked for three ids where one does not exist, it
  returns two results and simply omits the third — no error, no marker. Absence there is
  indistinguishable from "not indexed", so PubMed decides existence and Europe PMC only decides
  retrievability.

**On running `provenance_regex` here.** The charter requires a linear-time / ReDoS-safe engine for
pattern matching, written when the match was specified as *consumer-side* — arbitrary patterns meeting
arbitrary documents. Here the pattern comes from the module being enriched and the document from a
public archive, on the author's own machine, so the threat model is a curator writing a slow pattern by
accident rather than an attacker. That is worth a bound rather than a compiled dependency — so the
match runs under a wall-clock timeout, and a timeout is recorded as **not checked**.

That bound is enforced with a *child process*, not a thread, and the reason is worth stating because
the thread version looks correct: `re` cannot be interrupted, threads cannot be killed, and the
interpreter joins pool threads at exit — so a thread-based timeout returns on schedule and then hangs
the process on the way out. See `regex_matches`.
"""

import csv
import logging
import multiprocessing
import re
import stat
import tarfile
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing
from dataclasses import dataclass, field
from functools import partial
from io import BytesIO, RawIOBase, StringIO
from multiprocessing.connection import Connection
from multiprocessing.connection import wait as wait_for
from pathlib import Path
from time import monotonic
from typing import IO, Protocol, TypedDict, cast, runtime_checkable
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile, ZipInfo

import httpx
from just_dna_compiler.compiler import (
    authored_input_entries,
    load_citing_rows,
    load_csv_rows,
    load_overlay,
    table_citations,
)
from just_dna_format.keys import RowKey, cell_key, key_of, merge_key
from just_dna_format.layout import VERIFICATION_JSON, atomic_writer, nothing_to_write
from just_dna_format.literature import (
    LiteratureRow,
    TitleComparison,
    compare_quote_titles,
    normalized_quote,
    quote_digest,
    quote_override_digests,
    quote_pin_is_current,
    settled_quotes,
)
from just_dna_format.manifest import VerificationRecord
from just_dna_format.normalize import now_utc_iso
from just_dna_format.overrides import apply_overrides
from just_dna_format.spec import StudyRow, extract_pmcids, extract_pmids
from just_dna_format.spelling import doi_key, doi_token
from just_dna_format.verification import attestation_failure, module_binding, read_verification
from pydantic import BaseModel
from pydantic.config import JsonDict
from tenacity import retry

from just_dna_enricher.eutils import EutilsClient, EutilsError, is_missing
from just_dna_enricher.licensing import article_terms, sidecar_path
from just_dna_enricher.locations import env_value
from just_dna_enricher.net import (
    GONE,
    RETIRED,
    THROTTLED,
    TRANSIENT_STATUS_FLOOR,
    UNREACHABLE,
    EndpointRetired,
    PacingGate,
    UnexpectedJsonShape,
    Withholding,
    _jittered_backoff,
    _json_array,
    _json_bool,
    _json_number,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    attempt_floor,
    batched,
    check_batch_size,
    could_not_ask_reason,
    dedupe,
    raise_if_retired,
    retired_mark,
    retired_message,
    retry_if_transient,
    withheld_reason,
)
from just_dna_enricher.verification import examples, ran, record_verification, resolve_witnesses, skipped

try:
    from openpyxl import load_workbook
    from pypdf import PdfReader
except ImportError:
    _SUPPLEMENTS_AVAILABLE = False
else:
    _SUPPLEMENTS_AVAILABLE = True

#: Download budget for one article, shared by its files, excluding failed attempts (RM496).
DEFAULT_SUPPLEMENT_MAX_BYTES = 100_000_000
#: Wall-clock seconds for all supplement downloads of an article, retries included (RM671, RM801).
#: `timeout` bounds each read, not the transfer: on 2026-12-24 Europe PMC streamed PMC9729111's
#: archive slowly, dropped it part way, and three attempts from scratch held one live test for 28 minutes.
DEFAULT_SUPPLEMENT_SECONDS = 300.0
#: Seconds spent parsing all supplements of one article after worker readiness (RM801).
DEFAULT_SUPPLEMENT_READ_SECONDS = 120.0
#: The longest one supplement read may wait, so the limit above is overrun by one read at most. Long
#: enough for the archive route's first byte, which took 10 to 65 s for seven of eight PMCIDs probed
#: live on 2026-12-24 while the client's 30 s `timeout` failed and restarted them.
SUPPLEMENT_READ_SECONDS = 120.0

logger = logging.getLogger(__name__)

DEFAULT_EUROPEPMC_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest"
#: Europe PMC's preprint full-text repository (RM349). Not the documented REST service: its
#: `/{id}/fullTextXML` answered 500 for every `PPR` id probed on 2026-11-04 (four of four, with and
#: without a full text), while this route, which the europepmc.org reader itself calls, served the
#: JATS. Named on its own because it is a different host, so a test double can route on it.
DEFAULT_EUROPEPMC_REPO_URL = "https://europepmc.org/api/fulltextRepo"
DEFAULT_CROSSREF_BASE = "https://api.crossref.org"
#: The current address of NCBI's PMC ID converter. The long-published
#: `www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/` 301-redirects here (probed 2026-08-13); named rather
#: than relied on as a redirect so a client that follows none still lands in the right place.
DEFAULT_PMC_IDCONV_URL = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/"
#: PMC's BioC service, JSON flavour; the pmcid and the `unicode` encoding are appended per request.
DEFAULT_PMC_BIOC_URL = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_json"

#: Derived from the model, never hand-kept. `SOURCES_FIELDNAMES` was a literal and quietly omitted
#: `redistribution`, so every `sources.csv` ever written recorded *unknown* for an axis the constants
#: state — the same shape this list had, and the same bug it would have grown on the RM46 columns.
#: `LiteratureRow` carries no compiler-stamped fields, so `model_fields` is exactly the authored
#: surface here (the `SourceRow` precedent).
_FIELDNAMES: list[str] = list(LiteratureRow.model_fields)

#: Seconds a single `provenance_regex` match may run before it is recorded as unchecked. The clock starts
#: when the matching process reports it is ready, never when it is asked to start (RM471).
DEFAULT_REGEX_TIMEOUT = 5.0

#: Seconds the matching process may take to start before the match is recorded as unchecked, apart from
#: the match's own timeout (RM471). Under `forkserver` the child imports this module before it can match,
#: which measured 2 to 4 s at a load average of 69 on 16 threads: charged to the match, it made a trivial
#: pattern "exceed" a 5 s bound. Generous on purpose: it bounds a process that never starts, nothing else.
_REGEX_STARTUP_ALLOWANCE = 60.0

#: What the matching process sends first, once its imports are done and before it matches.
_REGEX_READY = "ready"

#: The `source` a row written by this pass carries, and the only value the identifier cross-check
#: will compare against. A merged row spelling anything else — `manual`, a curator's correction —
#: holds the curator's own identifiers, and calling a disagreement with those "the registry's" would
#: be a false attribution. Named once so the writer and the comparison cannot drift apart.
_REGISTRY_SOURCE = "pubmed"

_WHITESPACE = re.compile(r"\s+")

#: The one status a fulltext service answers "no copy" with: an embargoed or author-manuscript-only
#: record is a 404 on Europe PMC. Every other 4xx, a 429 and a 5xx never answered the question (RM361).
FULLTEXT_ABSENT_STATUS = 404
#: How PMC's BioC service opens its 200 "no copy" body, recorded in `assets/pmc_bioc_no_result.txt`.
#: Only this body is an answer; any other 200 that is not JSON (a maintenance page) is not (RM361).
BIOC_NO_RESULT_PREFIX = "[Error] : No result can be found."


class LiteratureEnrichmentError(RuntimeError):
    """Raised in strict mode when a citation does not resolve, or contradicts its own identifiers."""


class LiteratureUnavailable(LiteratureEnrichmentError):
    """PubMed could not be reached, so no citation question was put at all (RM101).

    A subclass rather than a second exception, so every existing `except LiteratureEnrichmentError`
    still catches it (P3 — additive within a major). It separates **the source was asked and never
    answered** from a citation that genuinely does not resolve under `strict`. Only this one means
    nothing was established either way.

    Before RM101 an `EutilsError` travelled straight out of `enrich_literature` through a
    `try/finally` with no `except`, so a caller's `except LiteratureEnrichmentError` was silent for
    exactly the failure it was written for.

    Scoped to the eutils leg on purpose. `EuropePmcClient.fulltext` and `CrossrefClient.exists`
    already answer a transport failure with `None` rather than an exception — the tri-state withhold
    this codebase uses for "could not be retrieved" — and turning either into an error here would
    convert a withheld answer into a failed run.
    """


class FulltextUnavailable(LiteratureUnavailable):
    """A fulltext request never got an answer: a 5xx or a transport failure, after retries (RM258).

    Raised by `EuropePmcClient.fetch_fulltext` and `PmcBiocClient.fetch_fulltext`, the three-way form
    of the question. It is the *unreachable* arm, kept apart from a `None` return, which is *absent*
    (the service holds no copy). The two used to be one `None`, and the pass pinned an outage as an
    abstract-only row that merge-not-clobber never asked about again. A subclass, so an existing
    `except LiteratureUnavailable` still catches it.
    """


class LiteratureRetired(LiteratureUnavailable, EndpointRetired):
    """Europe PMC answered HTTP 410: it retired the endpoint asked (RM354).

    A fact about the source, not an outage, and not retried; a `LiteratureUnavailable` so every
    existing handler still catches it. Raised by `EuropePmcClient.lookup` only: the fulltext routes
    raise `FulltextRetired`, which their callers already catch as `FulltextUnavailable`.
    """


class FulltextRetired(FulltextUnavailable, EndpointRetired):
    """A fulltext service answered HTTP 410 for the route asked (RM361).

    Before RM361 every status below 500 read as *absent*, so a retired route wrote a permanent
    `fulltext_status="absent"` about every article it was asked for. A `FulltextUnavailable`, so the
    pass's handler still catches it; the pass records `retired` and asks again on the next run.
    """


class _SearchHit(TypedDict, total=False):
    id: str
    pmid: str
    source: str
    pmcid: str
    doi: str
    license: str
    abstractText: str
    title: str
    inEPMC: str
    isOpenAccess: str
    hasSuppl: str
    fullTextIdList: dict[str, list[str]]


class _SearchResult(TypedDict, total=False):
    resultList: dict[str, list[_SearchHit]]


def _search_hits(response: httpx.Response) -> list[_SearchHit]:
    """Check the containers shared by all three Europe PMC search methods."""
    payload: _SearchResult = response.json()
    try:
        _json_object(payload, expected="a Europe PMC search result")
        listing = payload.get("resultList")
        if listing is None:
            return []
        _json_object(listing, expected="resultList")
        records = listing.get("result")
        if records is None:
            return []
        for record in _json_array(records, expected="a result list"):
            hit = _json_object(record, expected="a search hit")
            for field_name in ("id", "source", "pmcid", "doi", "license", "abstractText", "title"):
                _json_text(hit.get(field_name), expected=f"Europe PMC {field_name}")
            pmid = hit.get("pmid")
            if not isinstance(pmid, str):
                _json_number(pmid, expected="Europe PMC pmid", integer=True)
        return records
    except UnexpectedJsonShape as exc:
        raise LiteratureUnavailable(f"Europe PMC search: {exc}") from exc


class EuropePmcRecord(TypedDict, total=False):
    """The Europe PMC fields returned by a PMID or DOI lookup."""

    id: str | None
    source: str | None
    pmcid: str | None
    doi: str | None
    license: str | None
    abstract: str | None
    title: str | None
    preprint_id: str | None
    in_epmc: bool | None
    is_open_access: bool | None
    supplementary_files: bool | None


def _yes_no(flag: object) -> bool | None:
    """Europe PMC's `'Y'`/`'N'` flag as a tri-state: `None` when the record does not carry it (RM361).

    `str(flag or "").upper() == "Y"` read a missing flag as `N`, so a record silent about open access
    was written to `literature.csv` as closed, and the pass skipped Europe PMC's fulltext for it.
    """
    try:
        said = (_json_text(flag, expected="a Europe PMC Y/N flag") or "").strip().upper()
    except UnexpectedJsonShape:
        return None
    return {"Y": True, "N": False}.get(said)


def _supplement_presence(flag: object) -> bool | None:
    """Only the affirmative search and preprint flags have been verified against real articles."""
    return True if flag is True else None


def _fulltext_absent_or_raise(exc: httpx.HTTPStatusError, service: str, subject: str) -> None:
    """Return when `exc` is a service's "no copy" answer (a 404); raise the right error otherwise (RM361).

    The one status mapping every fulltext route goes through: a 410 is `FulltextRetired`, and a 429,
    any other 4xx and a 5xx are `FulltextUnavailable`, a question that was never answered. A 429 and a
    5xx reach here only after the transient retries.
    """
    status = exc.response.status_code
    if status == FULLTEXT_ABSENT_STATUS:
        logger.info("No retrievable fulltext for %s from %s (HTTP %s)", subject, service, status)
        return
    if status == GONE:
        raise FulltextRetired(retired_message(service, exc.response)) from exc
    raise FulltextUnavailable(f"{service} answered {status} for {subject}'s fulltext") from exc


@dataclass
class DoiConflict:
    """An authored DOI that disagrees with the one the registry reports for the same PMID."""

    pmid: str
    authored: str
    registry: str

    def __str__(self) -> str:
        return (
            f"PMID {self.pmid}: authored doi {self.authored!r} disagrees with the registry's "
            f"{self.registry!r} — reported, never rewritten; one of the two citations is the wrong "
            f"paper, and only the author knows which"
        )


@dataclass
class PmcidConflict:
    """An authored PMC id that disagrees with the one PubMed reports for the same PMID (RM50).

    The `DoiConflict` shape, for the other cross-registry identifier. It costs no request — the PMC id
    is already in the `esummary` `articleids` block that answered existence — and it catches the case
    the schema guard cannot see: a cell like `21551363 (PMC3110567)` carries a real PubMed id, so
    nothing refuses it, while the two halves name different articles.
    """

    pmid: str
    authored: str
    registry: str

    def __str__(self) -> str:
        return (
            f"PMID {self.pmid}: authored {self.authored} disagrees with the PMC id PubMed reports "
            f"for it, {self.registry} — reported, never rewritten; the two identifiers name "
            f"different articles and only the author knows which one the claim rests on"
        )


@dataclass(frozen=True)
class DoiCitation:
    """What one run learned about a work cited by DOI alone, through `pmid=NONE` (RM349).

    One per distinct DOI (`spelling.doi_key`), however many rows cite it and in whatever spelling.
    **Not written to `literature.csv`**, whose rows are keyed on a PubMed id and feed a published
    parquet the compiler reads by PMID; so it is not pinned either, and every online run asks again.
    What it records goes into `verification.json`, which is the durable half.

    * `exists` is Crossref's tri-state (`None`: not asked under `--no-doi`, or never answered —
      `crossref_asked` tells the two apart), and `title` the work Crossref names for it
      (`@existence-not-identity`). No citing table carries a stated title to compare it with, so it
      is recorded and reported, never compared. `agency` is who registered the DOI when Crossref did
      not (`CrossrefWork.agency`).
    * The quote half has `LiteratureRow`'s columns and meanings: `fulltext_status` is `retrieved`,
      `absent` or `unreachable` (`None` when no quote asked the question), `quote_source` says which
      text was searched, and `quotes_checked()` is the same rule (`settled_quotes`).
    """

    doi: str
    exists: bool | None = None
    crossref_asked: bool = False
    title: str | None = None
    agency: str | None = None
    quotes_authored: int = 0
    quotes_found: int | None = None
    quote_source: str | None = None
    fulltext_status: str | None = None
    europepmc_id: str | None = None
    license: str | None = None
    supplementary_files: bool | None = None

    def quotes_checked(self) -> int:
        return settled_quotes(
            self.quotes_authored,
            self.quotes_found,
            self.quote_source,
            supplementary_files=self.supplementary_files,
        )


@dataclass
class LiteratureResult:
    """What the pass found, and — through `subject_rows` — what it found it *about*.

    **One subject set, read by the report, by the `strict` gates and by the attestation.** The set is
    the citations the module makes *now*, answered by the rows `literature.csv` holds *now*, and it is
    the single rule the whole pass turns on. Three separate defects came from parts of this file
    reading three different sets:

    * the `strict` gates read lists appended inside the fetch loop, so a module enriched once with
      `--best-effort` and then with `--strict` was blessed on a citation PubMed has no record of —
      the refusal depended on the order the two runs happened in, and the attestation written by the
      same run said `findings=1` while the gate beside it said nothing was wrong;
    * the identifier cross-check ran inside that loop too, so an existing `literature.csv` hid every
      DOI/PMC id disagreement;
    * the counts read `rows`, which is everything the sidecar carries and never shrinks, so a
      citation deleted from `studies.csv` went on being counted and no authored edit could clear the
      finding it produced.

    Merge-not-clobber is what makes the distinction real: the sidecar keeps rows for citations the
    module has since dropped, and those rows are still written back (deleting a curator's row is not
    this pass's call) — they are simply not what any of this run's questions were about.
    """

    rows: list[LiteratureRow]
    missing: list[str] = field(default_factory=list)  # PMIDs PubMed has no record of
    #: Why Crossref never answered, when it did not: `retired` once it answered 410 (RM361).
    crossref_unanswered: str = UNREACHABLE
    doi_conflicts: list[DoiConflict] = field(default_factory=list)
    pmcid_conflicts: list[PmcidConflict] = field(default_factory=list)
    cited: list[str] = field(default_factory=list)  # the PMIDs the module cites right now
    existence_checked: int = 0  # of those, the ones carrying a verdict
    unresolved_citations: int = 0  # of those, the ones resolving nowhere
    doi_verdicts_stale: int = 0  # pinned DOI answers about another DOI
    doi_never_checked: int = 0  # cited DOIs no run has resolved
    noncommercial_quoted: list[str] = field(default_factory=list)  # quoted under a no-sale licence
    titles_as_quotes: list[str] = field(default_factory=list)  # PMIDs whose quote IS the title (S54)
    fulltext_requested: bool = True  # --fulltext/--no-fulltext, as run
    quotes_authored: int = 0
    quotes_found: int = 0
    quotes_checked: int = 0  # quotes a retrieved text settled
    quotes_unchecked: int = 0  # unretrievable + never examined
    quotes_unexamined: int = 0  # no row, a changed count or a missing or mismatched locator digest
    quotes_without_pmid: int = 0  # quotes on `pmid=NONE` study rows, which no PMID reaches (RM336)
    citations_without_pmid: int = 0  # `pmid=NONE` rows on any citing table: cited by DOI alone (RM336)
    doi_citations: list[DoiCitation] = field(default_factory=list)  # what this run asked about them (RM349)
    fulltext_checked: list[str] = field(default_factory=list)  # PMIDs whose fulltext was read
    abstract_checked: list[str] = field(default_factory=list)  # PMIDs matched against the abstract only
    doi_missing: list[str] = field(default_factory=list)  # DOIs Crossref has no record of
    identifiers_authored: int = 0  # citations carrying an authored doi/PMC id
    identifiers_compared: int = 0  # of those, the ones PubMed also named one for
    identifiers_conflicting: int = 0  # of those, the ones where the two disagree
    identifiers_unmatched: int = 0  # of those, the ones PubMed named none for
    identifiers_foreign: int = 0  # of those, the ones a curator wrote
    sources: list[str] = field(default_factory=list)
    mode: str = "best_effort"
    skipped_offline: bool = False

    # Current, count- and digest-matched pins with actual body misses, kept for the grouped report.
    fulltext_misses: list[LiteratureRow] = field(default_factory=list)
    title_comparison: TitleComparison = field(default_factory=TitleComparison)

    # Run-only diagnostics. Never carry filenames or extracted text into verification.json.
    _supplement_reports: dict[str, "_SupplementReport"] = field(default_factory=dict, init=False)
    _retry_quotes: list[str] = field(default_factory=list, init=False)
    _lower_counts: list[str] = field(default_factory=list, init=False)
    _override_note: str = field(default="", init=False)
    _body_failures: list[str] = field(default_factory=list, init=False)

    @property
    def unread_supplements(self) -> dict[str, dict[str, list[str]]]:
        """Unread files grouped by citation and reason. An empty list means names were unavailable."""
        return {key: report.unread for key, report in self._supplement_reports.items() if report.unread}

    @property
    def subject_rows(self) -> list[LiteratureRow]:
        """The rows this run's questions were about: a row for a citation the module still makes.

        Not `rows`, which is the whole sidecar — see the class docstring. Not this run's fetch list
        either: `literature.csv` *is* the pin, so a row merged from an earlier run carries a verdict
        that still stands, and counting only what this run looked up would let a no-op re-run replace
        a true attestation with `subjects=0`, which reads as "the check ran and had nothing in scope".
        """
        cited = set(self.cited)
        return [r for r in self.rows if r.pmid in cited]

    @property
    def coverage(self) -> str:
        """The sentence this pass exists to be able to say honestly.

        The denominator is what had **something to check** — a citation with no authored quote was
        not skipped for lack of a fulltext, it simply asked no question. Counting it as unretrievable
        was a real bug found by running this against `reference_examples/pathogenic_clinvar/`, whose
        single citation is open access *and* carries no quote: the old wording claimed its fulltext
        could not be retrieved, which was the opposite of true.

        **Counted in quotes, off the tally, and not in citations off the run's own fetch lists.** The
        earlier wording read `fulltext_checked`, which only ever holds PMIDs *this run* retrieved, so
        a no-op re-run over a pinned open-access citation printed "0 of 1 … 1 with nothing
        retrievable" one line above "1/1 found" — the same false retrievability claim the paragraph
        above records as a bug, arrived at from the other direction. Quotes also partition cleanly
        where citations do not: one citation can carry a settled quote and a never-examined one at
        once, so a citation-granular sentence has to put it in one bucket and be wrong about the
        other.
        """
        parts = []
        if not self.quotes_authored and not self.quotes_without_pmid:
            parts.append(
                f"no provenance quotes authored across {len(self.cited)} citation(s) — nothing to "
                f"check against fulltext"
            )
        if self.quotes_authored:
            parts.append(self._pmid_coverage())
        if self.quotes_without_pmid:
            parts.append(_doi_quote_coverage(self))
        parts.extend(_fulltext_gap_details(self))
        if self._override_note:
            parts.append(self._override_note)
        if self._retry_quotes:
            parts.append(
                f"unanswered search for {len(self._retry_quotes)} PMID(s): "
                f"{examples(sorted(self._retry_quotes, key=int))}. Run online again to retry"
            )
        if self._lower_counts:
            # Name every affected citation, even beyond the examples in the unread-file report.
            parts.append(
                f"quotes_found fell or became unknown for {len(self._lower_counts)} PMID(s): "
                + ", ".join(sorted(self._lower_counts))
            )
            parts.append(
                "Check the locators and restore access to unavailable texts. For unread supplements "
                "install just-dna-enricher[supplements] or raise --supplement-max-bytes or "
                "--supplement-read-seconds as indicated, then run with --rederive"
            )
        if self._body_failures:
            parts.append(
                f"could not fetch body again for {len(self._body_failures)} article(s): {examples(self._body_failures)}. "
                "Run with --rederive to retry"
            )
        store = []
        for subject, report in sorted(self._supplement_reports.items()):
            if report.store_status:
                versions = report.versions
                detail = f" ({len(versions)} versions: {examples(versions)})" if versions else ""
                store.append(f"{subject} [PMC store {report.store_status}{detail}]")
        if store:
            parts.append(f"PMC store search on {len(store)} article(s): {examples(store)}")
        if unread := self.unread_supplements:
            articles = []
            for subject, groups in sorted(unread.items()):
                reasons = [
                    f"{reason} ({len(names)}): {examples(sorted(names))}" if names else reason
                    for reason, names in sorted(groups.items())
                ]
                articles.append(f"{subject} [{'; '.join(reasons)}]")
            parts.append(f"unread supplements on {len(articles)} article(s): {examples(articles)}")
            unanswered = sorted(
                key for key, report in self._supplement_reports.items() if report.retry_download
            )
            if unanswered:
                parts.append(
                    f"unanswered supplement requests for {len(unanswered)} article(s): {examples(unanswered)}. "
                    "Run with --rederive to retry"
                )
        return "; ".join(parts)

    def _missing_pins(self) -> bool:
        """A withheld summary may leave no row at all, so a stale pin cannot explain every gap."""
        return bool(set(self.cited) - {row.pmid for row in self.rows})

    def _pmid_coverage(self) -> str:
        """The coverage sentence for the quotes a PubMed id reaches, as it read before RM349."""
        if not self.fulltext_requested:
            # `--no-fulltext` leaves every quote unchecked, and the generic wording below would call
            # that "nothing retrievable" — a claim about articles nobody tried to fetch, and one the
            # verification record for the same run contradicts by saying `not_requested`.
            return f"{self.quotes_authored} authored quote(s) not matched against anything: --no-fulltext"
        parts = [
            f"checked {self.quotes_checked} of {self.quotes_authored} authored quote(s) against "
            f"retrieved text"
        ]
        unretrievable = self.quotes_unchecked - self.quotes_unexamined - _pmid_fulltext_gap(self)
        if unretrievable:
            # An abstract miss lives here rather than in the checked count, and the clause says so: a
            # hit in an abstract settles a quote, a miss does not, so the two searches are not the
            # same evidence.
            parts.append(
                f"{unretrievable} with nothing retrievable (or only an abstract, where a miss is not "
                f"a verdict, or a search left the count undecided)"
            )
        if self.quotes_unexamined and not self._missing_pins():
            parts.append(
                f"{self.quotes_unexamined} unexamined, because literature.csv pins their citation "
                f"at another quote count or without a matching locator digest — re-run the pass online to re-derive it"
            )
        elif self.quotes_unexamined:
            parts.append(
                f"{self.quotes_unexamined} unexamined because there was no matching literature row "
                f"for the current locators — re-run the pass online"
            )
        return "; ".join(parts)


# ── Europe PMC ──────────────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ArticleText:
    """Normalized article body and the supplement evidence obtained while retrieving it."""

    text: str
    supplementary_files: bool | None = None

    # Names from JATS, or the preprint repository's file names and MIME types.
    _supplement_links: tuple[tuple[str, str], ...] = ()
    _malformed_entries: tuple[str, ...] = ()
    # A preprint listing's own download address per file name, when it names one on a Europe PMC
    # host (RM671): the `type=FILE` request refuses every PDF with a 403 the listed address serves.
    _supplement_urls: tuple[tuple[str, str], ...] = ()
    _figure_names: frozenset[str] = field(default=frozenset(), kw_only=True)
    # Only JATS supplies a second spelling. Keep text and positional construction unchanged.
    _joined_text: str | None = field(default=None, kw_only=True, repr=False)


class _OverCap(FulltextUnavailable):
    """The next file cannot be read in full within this article's budget."""


class _EmptyFile(FulltextUnavailable):
    """A successful download or an archive member contained zero bytes."""


class _RefusedMedia(FulltextUnavailable):
    """The host answered with a content type the supplement reader cannot use."""


class _NotServedThere(FulltextUnavailable):
    """A preprint listing's address refused the file (a 4xx) or redirected (never followed): ask by name."""


class _OutOfTime(FulltextUnavailable):
    """A supplement download outlived `EuropePmcClient.supplement_seconds`. Not retried: a second
    attempt would start again from the first byte with less time than the first one had."""


# poll() converts seconds to a platform-limited millisecond count. Reject oversized
# settings before doing any work, rather than reporting an overflow as an unread file.
_MAX_SECONDS = 86_400


@dataclass
class EuropePmcClient:
    """Open-access lookup and fulltext retrieval. Paced like every other client in this tier."""

    base_url: str = DEFAULT_EUROPEPMC_BASE
    repo_url: str = DEFAULT_EUROPEPMC_REPO_URL
    batch_size: int = 25
    min_request_interval: float = 0.5
    timeout: float = 30.0
    gate: PacingGate | None = None
    _client: httpx.Client | None = None
    # Last, so a caller passing the fields above by position is unaffected (RM671).
    supplement_seconds: float = DEFAULT_SUPPLEMENT_SECONDS
    supplement_read_seconds: float = DEFAULT_SUPPLEMENT_READ_SECONDS

    def __post_init__(self) -> None:
        self._pace()
        self._check()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.min_request_interval)
        return self.gate

    def _check(self) -> None:
        """Refuse a `batch_size` below 1, here and again where `lookup` reads it (RM455), and a time
        limit that would make every supplement `time limit` (or, as NaN, never)."""
        check_batch_size(type(self).__name__, self.batch_size)
        if not 0 < self.supplement_seconds <= _MAX_SECONDS:
            raise ValueError(
                f"{type(self).__name__}.supplement_seconds must be positive and at most {_MAX_SECONDS:,} seconds"
            )
        if not 0 < self.supplement_read_seconds <= _MAX_SECONDS:
            raise ValueError(
                f"{type(self).__name__}.supplement_read_seconds must be positive and finite, "
                f"at most {_MAX_SECONDS:,} seconds"
            )

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout, follow_redirects=True)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "EuropePmcClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _fetch(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        """One paced request to any Europe PMC host, retried on a transport failure, a 5xx or a 429."""
        self._pace().wait()
        response = self._http().get(url, params=params)
        response.raise_for_status()
        return response

    def _get(self, path: str, params: dict[str, str] | None = None) -> httpx.Response:
        return self._fetch(f"{self.base_url.rstrip('/')}/{path}", params)

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _stream_supplement(
        self,
        url: str,
        params: dict[str, str],
        *,
        max_bytes: int,
        deadline: float,
        listed: bool = False,
        listing: bool = False,
    ) -> bytes:
        # A transport failure can arrive after bytes have been received. Never join two
        # attempts or charge a discarded partial file against the retry's allowance.
        if max_bytes <= 0:
            raise _OverCap
        if monotonic() >= deadline:
            raise _OutOfTime
        self._pace().wait()
        # The pacing gate can itself spend the last of the article's time.
        if monotonic() >= deadline:
            raise _OutOfTime
        # A read may wait what is left of the allowance, up to `SUPPLEMENT_READ_SECONDS` and never less
        # than `timeout`, so one read can overrun the deadline by that much and no more.
        wait = max(self.timeout, min(deadline - monotonic(), SUPPLEMENT_READ_SECONDS))
        with self._http().stream(
            "GET",
            url,
            params=params,
            headers={"Accept-Encoding": "identity"},
            timeout=httpx.Timeout(self.timeout, read=wait),
            # A listed address was checked to be on a Europe PMC host; a redirect could leave it.
            follow_redirects=not listed,
        ) as response:
            response.raise_for_status()
            media = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
            if response.status_code != 200:
                raise FulltextUnavailable
            if media in {"text/html", "application/json"} or (
                not listing and media in {"application/xml", "text/xml"}
            ):
                raise _RefusedMedia
            length = response.headers.get("Content-Length", "")
            known = (
                int(length) if length.isdecimal() and not response.headers.get("Content-Encoding") else None
            )
            if known is not None and known > max_bytes:
                raise _OverCap
            with BytesIO() as data:
                for chunk in response.iter_bytes():
                    remaining = max_bytes - data.tell() - len(chunk)
                    # Without a declared length another read to prove EOF might exceed the cap.
                    if remaining < 0 or (remaining == 0 and known is None):
                        raise _OverCap
                    if monotonic() >= deadline:
                        raise _OutOfTime
                    data.write(chunk)
                if known is not None and data.tell() != known:
                    raise FulltextUnavailable
                if not data.tell():
                    raise _EmptyFile
                return data.getvalue()

    def download_supplement(
        self,
        identifier: str,
        *,
        max_bytes: int,
        filename: str | None = None,
        mime_type: str = "",
        url: str | None = None,
    ) -> bytes:
        """Read one bounded archive or listed preprint file, raising FulltextUnavailable on failure.

        A preprint file is read from `url`, the listing's own address for it, when the listing named
        one, and by the repository's `type=FILE` request when it named none or the address refused it
        with a 4xx or redirected, since a redirect is not followed off the checked host (RM671). `type=FILE` answers 403 for every PDF. The whole call, retries and that
        second request included, gets `supplement_seconds`, overrun by one read at most
        (`SUPPLEMENT_READ_SECONDS`); past it raises `_OutOfTime`.
        """
        self._check()  # The field may have been set since the client was built (RM455).
        return self.download_supplement_until(
            identifier,
            max_bytes=max_bytes,
            filename=filename,
            mime_type=mime_type,
            url=url,
            deadline=monotonic() + self.supplement_seconds,
        )

    def download_supplement_until(
        self,
        identifier: str,
        *,
        max_bytes: int,
        deadline: float,
        filename: str | None = None,
        mime_type: str = "",
        url: str | None = None,
    ) -> bytes:
        """`download_supplement` against a caller's clock: the article's one download deadline (RM801)."""
        if filename is None:
            archive = f"{self.base_url.rstrip('/')}/{identifier}/supplementaryFiles"
            return self._supplement(archive, {"includeInlineImage": "false"}, max_bytes, deadline)
        if url is not None:
            try:
                return self._supplement(url, {}, max_bytes, deadline, listed=True)
            except _NotServedThere:
                logger.info("Europe PMC's listed address did not serve %s; asking for it by name", filename)
        by_name = {"pprId": identifier, "type": "FILE", "fileName": filename, "mimeType": mime_type}
        return self._supplement(self.repo_url, by_name, max_bytes, deadline)

    def _supplement(
        self, url: str, params: dict[str, str], max_bytes: int, deadline: float, *, listed: bool = False
    ) -> bytes:
        """`_stream_supplement` with its failures translated: the lane's own types, never httpx's."""
        try:
            return self._stream_supplement(url, params, max_bytes=max_bytes, deadline=deadline, listed=listed)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            # A redirect or a refusal from the listed address, a 410 included: that names one file's
            # address, not the route. An outage there is not a refusal.
            if listed and status < TRANSIENT_STATUS_FLOOR and status != THROTTLED:
                raise _NotServedThere from exc
            if status == GONE:
                raise FulltextRetired(retired_message("Europe PMC", exc.response)) from exc
            raise FulltextUnavailable from exc
        except httpx.HTTPError as exc:
            raise FulltextUnavailable from exc

    def lookup(self, pmids: list[str]) -> dict[str, EuropePmcRecord]:
        """`pmid -> {pmcid, doi, is_open_access, in_epmc, supplementary_files, license, abstract}` for the ids Europe PMC knows.

        Ids it does not know are simply **absent from the result**, with no error marker — which is why
        this is not an existence check. A caller must read a miss here as "not retrievable", never as
        "does not exist".

        **The abstract comes back for paywalled records too**, in this same response, and that is worth
        more than it looks: probed across a mix of non-open-access papers, four of five carried one
        (only a 1994 non-research document did not). It is the difference between checking a quote for
        the open-access minority and checking it for nearly everything.

        **So does the article's `license`** (RM46), which is why per-article terms cost no extra
        request. Probed 2026-08-13 over 100 records: the values are lowercase CC spellings — `cc by`
        (64), `cc by-nc` (28), `cc by-nc-nd` (8). It is **independent of `isOpenAccess`** and must not
        be derived from it: PMID 28546431 comes back `isOpenAccess: N` with `license: cc by`, since
        the flag describes Europe PMC's OA subset while the licence describes the article. Stored
        verbatim; `licensing.article_terms` maps it to rights at read time.
        """
        self._check()  # a field may have been set since the client was built (RM455)
        out: dict[str, EuropePmcRecord] = {}
        for batch in batched(dedupe(pmids), self.batch_size):
            query = " OR ".join(f"EXT_ID:{pmid}" for pmid in batch)
            # **Translate, do not leak** (`@client-exception-contract`, RM230). `_get` retries the
            # transport legs and re-raises what survives; this method used to call it bare and then
            # `.json()` the result, so all three failure legs escaped as their httpx/json types:
            # a persistent 503 as `httpx.HTTPStatusError`, a refused connection as
            # `httpx.ConnectError`, and a 200 that is not JSON as `json.JSONDecodeError`. The last is
            # the exact fourth leg `test_client_exception_contract.py` was written for, and every
            # sibling client in this tier closes it in its own module.
            #
            # It mattered where it landed: `enrich_literature` calls this inside a `try:` whose only
            # companion is `finally:` — no `except` — which is verbatim the shape
            # `test_pass_exception_contract.py` exists to refuse. The pass-level suite never drove
            # this leg because its stub raises earlier, on the eutils call.
            #
            # `fulltext` below is deliberately NOT changed: it catches httpx and returns `None`, the
            # tri-state withhold this tier uses for "could not be retrieved". The two methods answer
            # different questions, which is why the class's contract-suite exemption named `fulltext`
            # and silently covered `lookup` too.
            try:
                response = self._get("search", {"query": query, "resultType": "core", "format": "json"})
                records = _search_hits(response)
            except httpx.HTTPError as exc:
                raise_if_retired(exc, LiteratureRetired, "Europe PMC")
                raise LiteratureUnavailable(f"Europe PMC could not be asked: {exc}") from exc
            except ValueError as exc:
                raise LiteratureUnavailable(
                    f"Europe PMC answered {response.status_code} with a body that is not JSON: {exc}"
                ) from exc
            for record in records:
                pmid = str(record.get("pmid") or "")
                if not pmid:
                    continue
                out[pmid] = {
                    "pmcid": record.get("pmcid"),
                    "doi": record.get("doi"),
                    # The API answers with the strings 'Y'/'N', not booleans.
                    "is_open_access": _yes_no(record.get("isOpenAccess")),
                    "supplementary_files": _supplement_presence(_yes_no(record.get("hasSuppl"))),
                    # `inEPMC` is NOT a fulltext signal: a record can be in Europe PMC with
                    # `isOpenAccess=N`, and `fullTextXML` then answers 404. Probed on PMID 23788249.
                    "in_epmc": _yes_no(record.get("inEPMC")),
                    # Verbatim, and `None` when the field is absent — an article whose terms Europe
                    # PMC does not state is unknown, not unlicensed.
                    "license": (record.get("license") or None),
                    "abstract": record.get("abstractText"),
                }
        return out

    def pmids_for_doi(self, doi: str) -> list[str]:
        """The PubMed ids Europe PMC holds for one DOI, sorted, from its MEDLINE source (RM263).

        Europe PMC's search covers all of PubMed, where NCBI's id converter answers only for articles
        in PMC, so this reaches the paywalled case the converter misses (`10.1038/ng826` is
        `11788828`, Enattah 2002, not in PMC). An empty list is **Europe PMC's** answer that it holds
        no MEDLINE record for the DOI, never a statement about PubMed. More than one id is returned as
        it came, so a caller can report the multiplicity rather than pick. Failures translate to
        `LiteratureUnavailable` on every leg, as `lookup` does (`@client-exception-contract`).
        """
        try:
            response = self._get(
                "search", {"query": f'DOI:"{doi}" AND SRC:MED', "resultType": "lite", "format": "json"}
            )
            records = _search_hits(response)
        except httpx.HTTPError as exc:
            raise LiteratureUnavailable(f"Europe PMC could not be asked about DOI {doi}: {exc}") from exc
        except ValueError as exc:
            raise LiteratureUnavailable(
                f"Europe PMC answered {response.status_code} with a body that is not JSON: {exc}"
            ) from exc
        return sorted({str(r["pmid"]) for r in records if r.get("pmid")}, key=int)

    def fetch_fulltext(self, pmcid: str) -> str | None:
        """Whitespace-normalized article text; `None` when Europe PMC holds no copy; raises
        `FulltextUnavailable` when the request never got an answer (RM258, RM361).

        A 404 is an answer: an embargoed or author-manuscript-only record answers it, which is
        *absent*. A 410 raises `FulltextRetired`. A 429, any other 4xx, a 5xx, a transport failure
        and a 200 whose body does not parse as XML are *unreachable*, and the caller asks again on a
        later run.
        """
        article = self.fetch_article(pmcid)
        return article.text if article is not None else None

    def fetch_article(self, identifier: str, *, preprint: bool = False) -> ArticleText | None:
        """Fetch a PMCID's JATS body and supplement evidence, or a preprint repository ID's with
        `preprint=True`. A missing copy returns `None`; an outage raises `FulltextUnavailable`.
        """
        if preprint:
            return self._preprint_article(identifier)
        pmcid = identifier
        try:
            response = self._get(f"{pmcid}/fullTextXML")
        except httpx.HTTPStatusError as exc:
            _fulltext_absent_or_raise(exc, "Europe PMC", pmcid)
            return None
        except httpx.HTTPError as exc:
            raise FulltextUnavailable(
                f"Europe PMC could not be reached for {pmcid}'s fulltext: {exc}"
            ) from exc
        article = _jats_article(response.text)
        if article is None:
            # A 200 that is not JATS (a maintenance page) is the fourth leg: withheld, never `absent`.
            raise FulltextUnavailable(
                f"Europe PMC answered 200 for {pmcid}'s fulltext with a body that does not parse"
            )
        return article

    def fulltext(self, pmcid: str) -> str | None:
        """`fetch_fulltext` with its two negative answers folded into one `None`, as before 0.8.

        Kept for callers that already treat `None` as "no text either way" (the authoring plugin's
        `fetch_fulltext` tool relies on it for Europe PMC's 500s). A caller that needs to tell an
        outage from an absent copy uses `fetch_fulltext`.
        """
        try:
            return self.fetch_fulltext(pmcid)
        except FulltextUnavailable as exc:
            logger.warning("Fulltext fetch failed for %s (%s)", pmcid, exc)
            return None

    def record_for_doi(self, doi: str) -> EuropePmcRecord | None:
        """Europe PMC's record for one DOI, from any of its sources, or `None` when it holds none (RM349).

        The route to a `pmid=NONE` citation's text. Europe PMC indexes bioRxiv and medRxiv preprints
        (source `PPR`) by DOI, so the same `search` that `pmids_for_doi` restricts to MEDLINE reaches
        them here unrestricted. Only a record whose own `doi` is the one asked about is taken: the
        search is a query, and a query's first hit need not be the work (`@existence-not-identity`).

        Returns `{id, source, pmcid, is_open_access, supplementary_files, license, abstract, title, preprint_id}`.
        `preprint_id` is the `PPR` id when the record says Europe PMC holds the preprint's full text
        (its `fullTextIdList`), and `None` otherwise, so a caller asks the repository only where there
        is something to fetch: probed 2026-11-04, the repository's answer for a preprint with no text
        (`PPR1146237`) is a 500, the same status as an outage. Failures translate to
        `LiteratureUnavailable` on every leg, as `pmids_for_doi` does (`@client-exception-contract`).
        """
        try:
            response = self._get("search", {"query": f'DOI:"{doi}"', "resultType": "core", "format": "json"})
            records = _search_hits(response)
        except httpx.HTTPError as exc:
            raise LiteratureUnavailable(f"Europe PMC could not be asked about DOI {doi}: {exc}") from exc
        except ValueError as exc:
            raise LiteratureUnavailable(
                f"Europe PMC answered {response.status_code} with a body that is not JSON: {exc}"
            ) from exc
        wanted = doi_key(doi)
        matching: list[EuropePmcRecord] = []
        for record in records:
            if not record.get("doi") or doi_key(str(record["doi"])) != wanted:
                continue
            record_id = str(record.get("id") or "")
            try:
                listing = _json_object(
                    record.get("fullTextIdList"), expected="fullTextIdList", null_as_empty=True
                )
                fulltext_ids = _json_array(
                    listing.get("fullTextId"), expected="fullTextId", null_as_empty=True
                )
                for identifier in fulltext_ids:
                    _json_text(identifier, expected="a full text identifier", nullable=False)
            except UnexpectedJsonShape as exc:
                raise LiteratureUnavailable(f"Europe PMC record for DOI {doi}: {exc}") from exc
            preprint = record.get("source") == "PPR" and record_id in fulltext_ids
            matching.append(
                {
                    "id": record_id or None,
                    "source": record.get("source"),
                    "pmcid": record.get("pmcid"),
                    "is_open_access": _yes_no(record.get("isOpenAccess")),
                    "supplementary_files": _supplement_presence(_yes_no(record.get("hasSuppl"))),
                    # Verbatim, and `None` when absent: unknown terms are unknown, never unlicensed.
                    "license": record.get("license") or None,
                    "abstract": record.get("abstractText"),
                    "title": record.get("title"),
                    "preprint_id": record_id if preprint else None,
                }
            )
        # One DOI can have several records (a MEDLINE or AGRICOLA one beside the preprint's), and only
        # some carry a route to the text: the first one that does wins, else the first match, so an
        # earlier text-less hit never makes the answer `absent` while a later one holds the text.
        return next(
            (r for r in matching if r["pmcid"] or r["preprint_id"]), matching[0] if matching else None
        )

    def fetch_preprint_fulltext(self, preprint_id: str) -> str | None:
        """A preprint's JATS body as normalized text; `None` when the repository lists no XML file for
        it; raises `FulltextUnavailable` when a request never got an answer (RM349, the RM258 shape).

        Two requests: the record's file list (`type=METADATA`), then the JATS file it names
        (`type=FILE`). The file name (`EMS…nxml`) is never guessed, and the PDF the list also names is
        never used: its link answered 403 "expired" on 2026-11-04, and on 2026-12-24 `type=FILE` answered
        403 "PDF link has expired or is invalid" for every PDF asked, this one included (RM671). Ask only for a
        preprint whose search record lists a full text (`record_for_doi`'s `preprint_id`), because a
        5xx here then means an outage rather than the repository's "no such copy", which shares it.
        A 200 that is not the list is the fourth leg and withholds too (`@client-exception-contract`).
        """
        article = self.fetch_article(preprint_id, preprint=True)
        return article.text if article is not None else None

    def _preprint_article(self, preprint_id: str) -> ArticleText | None:
        try:
            listing = self._fetch(self.repo_url, {"pprId": preprint_id, "type": "METADATA"})
            payload = _json_object(listing.json(), expected="a preprint listing")
            metadata = _json_object(payload.get("metadata"), expected="preprint metadata", null_as_empty=True)
            flag = (
                _json_bool(metadata["hasSupplements"], expected="hasSupplements")
                if "hasSupplements" in metadata
                else None
            )
            files = _json_array(payload.get("files"), expected="preprint files", null_as_empty=True)
            links: list[tuple[str, str]] = []
            urls: list[tuple[str, str]] = []
            malformed: list[str] = []
            filename = mime_type = ""
            for index, raw in enumerate(files, start=1):
                # A broken file descriptor must not hide the independently named JATS body.
                # An untyped entry might be a supplement, so keep the gap even after finding XML.
                entry = raw if isinstance(raw, dict) else {}
                kind = entry.get("type")
                name, mime = entry.get("filename"), entry.get("mimeType")
                name = name if isinstance(name, str) else ""
                mime = mime if isinstance(mime, str) else ""
                if not isinstance(kind, str) or not kind.strip() or (kind == "xml" and not name.strip()):
                    malformed.append(name.strip() or f"entry {index}")
                    continue
                if kind == "supplement":
                    links.append((name, mime))
                    if (address := _listed_url(entry.get("url"))) is not None:
                        urls.append((name, address))
                elif kind == "xml" and not filename:
                    filename, mime_type = name, mime
            if not filename:
                logger.info("Europe PMC lists no XML full text for %s", preprint_id)
                return None
            response = self._fetch(
                self.repo_url,
                {
                    "pprId": preprint_id,
                    "type": "FILE",
                    "fileName": filename,
                    "mimeType": mime_type or "application/xml",
                },
            )
        except httpx.HTTPStatusError as exc:
            _fulltext_absent_or_raise(exc, "Europe PMC's preprint repository", preprint_id)
            return None
        except httpx.HTTPError as exc:
            raise FulltextUnavailable(
                f"Europe PMC's preprint repository could not be reached for {preprint_id}: {exc}"
            ) from exc
        except (ValueError, UnexpectedJsonShape) as exc:
            raise FulltextUnavailable(
                f"Europe PMC's preprint repository answered for {preprint_id} with no readable file list: {exc}"
            ) from exc
        article = _jats_article(response.text)
        if article is None:
            # A 200 that is not JATS (a maintenance page) is the fourth leg: withheld, never `absent`.
            raise FulltextUnavailable(
                f"Europe PMC's preprint repository answered 200 for {preprint_id}'s JATS with a body that "
                f"does not parse"
            )
        # Keep the flag independent of the filenames: a negative listing cannot settle
        # a miss, and a positive DOI search can still use the links from that listing.
        presence = _supplement_flag(_supplement_presence(flag), article)
        return ArticleText(
            article.text,
            presence,
            _supplement_links=tuple(links),
            _malformed_entries=tuple(malformed),
            _supplement_urls=tuple(urls),
            _joined_text=article._joined_text,
        )


def _listed_url(raw: object) -> str | None:
    """A listing's download address, kept only when it is https on a Europe PMC host (RM671).

    Any other address is ignored rather than followed, so a listing can never send the pass to a
    host whose terms nobody checked; the file is then asked for by name, as before.
    """
    if not isinstance(raw, str):
        return None
    try:
        parsed = httpx.URL(raw.strip())
    except httpx.InvalidURL:
        return None
    host = parsed.host.lower()
    if parsed.scheme != "https" or not (host == "europepmc.org" or host.endswith(".europepmc.org")):
        return None
    return str(parsed)


@dataclass(frozen=True)
class CrossrefWork:
    """What Crossref said about one DOI: whether it exists, and *which work* it names (RM262, S113).

    `exists` is the tri-state `CrossrefClient.exists` has always answered. The four bibliographic
    fields are the same four `bibliographic` pulls out of a PubMed record, so a DOI-only citation can
    be checked for identity and not merely existence. Each is `None` when the record does not carry
    it, never `""`, and all four are `None` whenever `exists` is not `True`.
    """

    exists: bool | None
    title: str | None = None
    journal: str | None = None
    year: str | None = None
    first_author: str | None = None
    #: The registration agency (`crossref`, `datacite`, …) when one answered (RM349). A DOI another
    #: agency minted exists with no Crossref record, so it has no title here: `exists=True`, the four
    #: fields `None`, and this field says why.
    agency: str | None = None


def crossref_bibliographic(message: JsonDict) -> dict[str, str | None]:
    """The four identity fields out of a Crossref `/works/{doi}` `message`, shaped like `bibliographic`.

    The shapes differ from PubMed's and each difference is a place to go wrong. `title` and
    `container-title` are **lists**, empty for much `posted-content`. The year is the leading int of
    `issued.date-parts[0]`, Crossref's earliest-publication date. The first author is the entry marked
    `sequence: "first"`, which need not be at index 0, and is rendered `Family GI` so it reads the same
    as PubMed's `sortfirstauthor`; an organisational author has only a `name`. Title markup (Crossref
    passes JATS tags such as `<i>` through) is kept verbatim: the field is for a person to compare
    against the paper they meant, and rewriting it would be a second opinion about the title.
    """
    out: dict[str, str | None] = {"title": None, "journal": None, "year": None, "first_author": None}
    for key, target in (("title", "title"), ("container-title", "journal")):
        values = _json_array(message.get(key), expected=key, null_as_empty=True)
        if values:
            title = _json_text(values[0], expected=key, nullable=False)
            if title.strip():
                out[target] = " ".join(title.split())
    issued = _json_object(message.get("issued"), expected="issued", null_as_empty=True)
    parts = _json_array(issued.get("date-parts"), expected="date-parts", null_as_empty=True)
    if parts and (date := _json_array(parts[0], expected="date-parts entry")):
        out["year"] = str(_json_number(date[0], expected="date-parts year", integer=True, nullable=False))
    authors = [
        _json_object(a, expected="an author")
        for a in _json_array(message.get("author"), expected="an author list", null_as_empty=True)
    ]
    first = next(
        (a for a in authors if _json_text(a.get("sequence"), expected="author sequence") == "first"),
        authors[0] if authors else None,
    )
    if first is not None:
        family = _json_text(first.get("family"), expected="author family")
        if family and family.strip():
            given = _json_text(first.get("given"), expected="author given") or ""
            initials = "".join(part[0] for part in given.replace("-", " ").split() if part[:1].isalpha())
            out["first_author"] = f"{family.strip()} {initials}".strip()
        elif (name := _json_text(first.get("name"), expected="author name")) and name.strip():
            out["first_author"] = name.strip()
    return out


@dataclass
class CrossrefClient(Withholding):
    """DOI existence, for the citations PubMed does not index.

    PubMed answers "does this article exist" for anything it indexes — **including paywalled work**;
    a paywall governs the *fulltext*, not the record. What it cannot answer for is everything outside
    its scope: preprints, books, theses, datasets, standards. Those have DOIs and no PMID, and Crossref
    is the registry that mints and resolves them (a probed bioRxiv preprint, `10.1101/2024.06.17.599351`,
    returns `type: posted-content`; a fabricated DOI returns a clean 404).

    This is also what makes the 1.0 **doi-first** flip low-risk: once `pmid` becomes optional and a
    citation may carry only a DOI, existence checking has to work without PubMed, and it already does.

    Crossref asks callers to identify themselves in the User-Agent and gives the "polite pool" in
    return; the contact address is sent only when one is configured, for the same reason `eutils` omits
    it rather than inventing one.
    """

    base_url: str = DEFAULT_CROSSREF_BASE
    min_request_interval: float = 0.1
    timeout: float = 30.0
    contact_email: str | None = None
    gate: PacingGate | None = None
    _client: httpx.Client | None = None

    def __post_init__(self) -> None:
        # Same rule as `EutilsSettings` and `PharmVarClient` (RM100, `@credential-where-read`): the
        # contact address lives in `.env`, and reading `os.environ` without loading it meant the
        # `mailto:` in the User-Agent appeared or not depending on whether some unrelated call had
        # resolved a cache path first. Both polite-identification services ask for it by name. Read
        # without exporting the rest of the `.env` (RM301).
        self._pace()
        if self.contact_email is None:
            self.contact_email = env_value("JUST_DNA_CONTACT_EMAIL") or None

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.min_request_interval)
        return self.gate

    def _http(self) -> httpx.Client:
        if self._client is None:
            agent = "just-dna-enricher"
            if self.contact_email:
                agent += f" (mailto:{self.contact_email})"
            self._client = httpx.Client(
                timeout=self.timeout, follow_redirects=True, headers={"User-Agent": agent}
            )
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "CrossrefClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _request(self, doi: str) -> httpx.Response:
        """The retrying half, kept separate so the translation sits **outside** the retry (RM208).

        Same split as `eutils._request`, `cpic._request` and `gnomad._request`, and it was the one
        client in this package that never got it. The decorator asked for three attempts and got
        **one**: the body caught `httpx.HTTPError`, which is the *superclass* of both retried types,
        so a `ConnectError` was turned into `None` before tenacity could see it and
        `attempt_floor(3)` — the knob a deployment is meant to raise — did nothing at all. Measured,
        not argued: one upstream request against a transport that raises every time.

        The gate is waited **inside** here, so each attempt is paced and `PacingGate.spent` counts
        one per upstream attempt, which is the definition RM203 published.
        """
        self._pace().wait()
        return self._http().get(f"{self.base_url.rstrip('/')}/works/{doi}")

    def exists(self, doi: str) -> bool | None:
        """`True`/`False`, or `None` when Crossref could not be asked. `work(doi).exists`."""
        return self.work(doi).exists

    def work(self, doi: str) -> CrossrefWork:
        """Existence **and** identity, from the one request `exists` always made (RM262, S113).

        `exists` used to read the status and throw the body away, so a DOI got an existence answer and
        never the title that says which paper it is — the answer `existence is not identity` exists to
        refuse. The body was already in hand; parsing it costs no request.

        `exists=None` rather than `False` on a transport failure or an unexpected status: "we could not
        check" and "this DOI does not exist" are different claims, and only the second is a finding
        against the module. The translation stays here and the retrying stays in `_request` above —
        `reraise=True` means the last failure arrives back at this `except` after the attempts are
        spent. **A 200 whose body is not a Crossref record withholds too** (`@client-exception-contract`,
        the fourth leg): a maintenance page or a CDN interstitial is not Crossref saying the DOI exists,
        and `exists` used to answer `True` for one because it read only the status.
        """
        try:
            response = self._request(doi)
        except httpx.HTTPError as exc:
            logger.warning("Crossref lookup failed for %s (%s); not checked", doi, exc)
            return CrossrefWork(exists=None)
        if response.status_code == 404:
            return self._registered_elsewhere(doi)
        if response.status_code != 200:
            self.note_retired("Crossref", response)
            logger.warning("Crossref answered HTTP %s for %s; not checked", response.status_code, doi)
            return CrossrefWork(exists=None)
        try:
            payload = _json_object(response.json(), expected="a Crossref reply")
            message = _json_object(payload.get("message"), expected="a Crossref message")
            return CrossrefWork(exists=True, agency="crossref", **crossref_bibliographic(message))
        except (ValueError, UnexpectedJsonShape):
            logger.warning("Crossref answered 200 for %s with no readable record; not checked", doi)
            return CrossrefWork(exists=None)

    def _registered_elsewhere(self, doi: str) -> CrossrefWork:
        """After a `/works` 404: whether **any** agency registered the DOI (RM349).

        `/works` answers 404 for every DOI Crossref did not mint, and a `pmid=NONE` row cites exactly
        the works that are often minted elsewhere: a Zenodo dataset (`10.5281/zenodo.3360392`, DataCite)
        404s there and is real. Reading that 404 as "does not exist" made a real dataset a finding.
        Crossref's own `/works/{doi}/agency` route answers for every agency's DOIs (probed 2026-11-04:
        `datacite` for the Zenodo DOI, 404 for a fabricated one and for an unregistered Zenodo number),
        so the negative is now the registries' and not one registry's. An agency other than Crossref
        means the DOI exists and Crossref names no work for it. Any other answer withholds.
        """
        try:
            response = self._request(f"{doi}/agency")
        except httpx.HTTPError as exc:
            logger.warning("Crossref agency lookup failed for %s (%s); not checked", doi, exc)
            return CrossrefWork(exists=None)
        if response.status_code == 404:
            return CrossrefWork(exists=False)
        self.note_retired("Crossref", response)
        try:
            agency = None
            if response.status_code == 200:
                body = _json_object(response.json(), expected="a Crossref reply")
                message = _json_object(body.get("message"), expected="a Crossref message")
                record = _json_object(message.get("agency"), expected="a Crossref agency")
                agency = _json_text(record.get("id"), expected="an agency id")
        except (ValueError, UnexpectedJsonShape):
            return CrossrefWork(exists=None)
        if not agency or agency == "crossref":
            # `crossref` here contradicts the `/works` 404 one request earlier: withhold, never pick.
            logger.warning("Crossref answered %s on %s's agency; not checked", response.status_code, doi)
            return CrossrefWork(exists=None)
        return CrossrefWork(exists=True, agency=agency)


@dataclass(frozen=True)
class PmcIdRecord:
    """One answer from the PMC id converter. `in_pmc=False` is PMC saying it has no such record;
    an id the request never reached is absent from the result entirely, never one of these."""

    pmcid: str
    pmid: str | None = None
    in_pmc: bool = True
    error: str | None = None


@dataclass
class PmcIdConverterClient(Withholding):
    """PMCID → PMID, for a curator holding the wrong half of the pair (RM50).

    **It reports; it never fills.** The PMID it returns is handed back as an advisory the author types
    themselves, because filling `StudyRow.pmid` from NCBI would make `literature.exists` compare NCBI
    against NCBI — the `hints.REDUNDANCY_BEARING` rule, already argued for `doi` (Crossref is asked
    about the *authored* DOI, since a derived one exists by construction).

    **Why this exists although the pass docstring says the converter is unused.** That statement is
    true of the direction the pass needs — PMID → PMCID arrives free in the `esummary` `articleids`
    block, so calling the converter for it would be a third request for data already in hand, and it
    answers a *different* question (asked about a paywalled PMID it replies "Identifier not found in
    PMC", which is about PMC membership rather than existence). None of that says anything about
    **PMCID → PMID**, which is the direction the converter is actually for and the one a curator has
    no other route to.

    Probed 2026-08-13: the `www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/` path 301-redirects to the
    address below, an absent id comes back as a record with `status: "error"` and
    `errmsg: "Identifier not found in PMC"`, and `pmid` arrives as a JSON **number**.
    """

    base_url: str = DEFAULT_PMC_IDCONV_URL
    batch_size: int = 200
    min_request_interval: float = 0.5
    timeout: float = 30.0
    contact_email: str | None = None
    gate: PacingGate | None = None
    _client: httpx.Client | None = None

    def __post_init__(self) -> None:
        # Same rule as `EutilsSettings` and `PharmVarClient` (RM100, `@credential-where-read`): the
        # contact address lives in `.env`, and reading `os.environ` without loading it meant the
        # `mailto:` in the User-Agent appeared or not depending on whether some unrelated call had
        # resolved a cache path first. Both polite-identification services ask for it by name. Read
        # without exporting the rest of the `.env` (RM301).
        self._pace()
        if self.contact_email is None:
            self.contact_email = env_value("JUST_DNA_CONTACT_EMAIL") or None
        self._check()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.min_request_interval)
        return self.gate

    def _check(self) -> None:
        """Refuse a `batch_size` below 1, here and again where `resolve` reads it (RM455)."""
        check_batch_size(type(self).__name__, self.batch_size)

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout, follow_redirects=True)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "PmcIdConverterClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _get(self, params: dict[str, str]) -> httpx.Response:
        self._pace().wait()
        response = self._http().get(self.base_url, params=params)
        response.raise_for_status()
        return response

    def resolve(self, pmcids: list[str]) -> dict[str, PmcIdRecord]:
        """`PMCID -> PmcIdRecord` for every id the converter answered about.

        **Four outcomes, and none of them is spelled the same way as another.** An id it resolved
        carries a `pmid`; an id it knows with no PubMed id carries `in_pmc=True, pmid=None` (a real
        answer — some PMC records genuinely have none); an id it has no record of carries
        `in_pmc=False` with the service's own `errmsg`; and an id the request never reached is simply
        **absent from the result**. A caller must not read a missing key as "does not exist" — that
        conflation is exactly what S20 was about, one service over.
        """
        self._check()  # a field may have been set since the client was built (RM455)
        out: dict[str, PmcIdRecord] = {}
        for batch in batched(dedupe(pmcids), self.batch_size):
            params = {"ids": ",".join(batch), "format": "json", "tool": "just-dna-enricher"}
            if self.contact_email:
                params["email"] = self.contact_email
            try:
                payload = _json_object(self._get(params).json(), expected="a PMC converter reply")
                records = _json_array(
                    payload.get("records"), expected="converter records", null_as_empty=True
                )
            except httpx.HTTPError as exc:
                self.note_retired("The PMC id converter", exc)
                logger.warning("PMC id converter could not be asked for %s (%s)", batch, exc)
                continue
            except (ValueError, UnexpectedJsonShape) as exc:
                logger.warning("Unreadable PMC id converter reply for %s (%s)", batch, exc)
                continue
            for raw in records:
                try:
                    record = _json_object(raw, expected="a converter record")
                    requested = _json_text(record.get("requested-id"), expected="requested-id") or _json_text(
                        record.get("pmcid"), expected="pmcid"
                    )
                    if not requested:
                        continue
                    pmid = record.get("pmid")
                    if not isinstance(pmid, str):
                        pmid = _json_number(pmid, expected="pmid", integer=True)
                    out[requested] = PmcIdRecord(
                        pmcid=requested,
                        pmid=str(pmid) if pmid is not None else None,
                        in_pmc=_json_text(record.get("status"), expected="status") != "error",
                        error=_json_text(record.get("errmsg"), expected="errmsg"),
                    )
                except UnexpectedJsonShape as exc:
                    logger.warning("Unreadable PMC id converter record (%s)", exc)
                    continue
        return out


@dataclass
class PmcBiocClient(Withholding):
    """PMC's BioC text-mining service: the body text of an article Europe PMC will not serve (RM257, S110).

    **The records this reaches are the ones the Europe PMC rung cannot.** An NIH author manuscript is
    `isOpenAccess: N` in Europe PMC, so the pass never asked it for fulltext, and asking anyway
    answered HTTP 500 for `PMC6463297` on 2026-09-24. PMC serves the same manuscript here for text
    mining — 294 passages, both body tables among them as tab-separated `table` passages, and for a
    GWAS paper the tables are where the per-locus rows live. Probed the same day: an article outside
    the service's set answers **200** with the body `[Error] : No result can be found.`, which is an
    answer (no copy) rather than an outage, so it reads as absent like a 404 does.

    **Retrieval here says nothing about the article's licence.** The service's own infon reads *"This
    file is available for text mining. It may also be used consistent with the principles of fair
    use"*, which names no licence, so the row keeps Europe PMC's `is_open_access` and `license`
    untouched (`@no-named-licence`). It changes how far the quote search reached, which is what
    `quote_source` records, and nothing else.

    `REF` passages are dropped: they are the reference list, most of the document by count (186 of
    294 on the probed article), and a quote located in someone else's title is not located in this
    paper. An NCBI host, so the pass hands it the E-utilities gate rather than giving it a budget of
    its own (`@shared-pacing-gate`).
    """

    base_url: str = DEFAULT_PMC_BIOC_URL
    min_request_interval: float = 0.5
    timeout: float = 60.0
    gate: PacingGate | None = None
    _client: httpx.Client | None = None

    def __post_init__(self) -> None:
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.min_request_interval)
        return self.gate

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout, follow_redirects=True)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "PmcBiocClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _get(self, pmcid: str) -> httpx.Response:
        self._pace().wait()
        response = self._http().get(f"{self.base_url.rstrip('/')}/{pmcid}/unicode")
        response.raise_for_status()
        return response

    def fetch_fulltext(self, pmcid: str) -> str | None:
        """Body text with the reference list removed; `None` when the service holds no copy; raises
        `FulltextUnavailable` when the request never got an answer (RM258).

        **Only the recorded "no copy" 200 is an answer** (RM361). The service's reply for an article
        outside its set is a 200 with a plain-text body opening `BIOC_NO_RESULT_PREFIX`
        (`assets/pmc_bioc_no_result.txt`), so it reads as *absent*, as a 404 does. Any other 200 that
        is not JSON (a maintenance page) is the fourth leg and *unreachable*; a 410 raises
        `FulltextRetired`; a 429, any other 4xx, a 5xx or a transport failure, after the retries, is
        *unreachable*.
        """
        try:
            response = self._get(pmcid)
        except httpx.HTTPStatusError as exc:
            _fulltext_absent_or_raise(exc, "PMC BioC", pmcid)
            return None
        except httpx.HTTPError as exc:
            raise FulltextUnavailable(f"PMC BioC could not be reached for {pmcid}: {exc}") from exc
        try:
            return extract_bioc_text(response.json())
        except UnexpectedJsonShape as exc:
            raise FulltextUnavailable(f"PMC BioC answered for {pmcid} with unreadable text: {exc}") from exc
        except ValueError as exc:
            if response.text.lstrip().startswith(BIOC_NO_RESULT_PREFIX):
                logger.info("No BioC text for %s (the service's 'no result' answer)", pmcid)
                return None
            raise FulltextUnavailable(
                f"PMC BioC answered 200 for {pmcid} with a body that is neither JSON nor its 'no result' "
                f"answer: {' '.join(response.text.split())[:80]!r}"
            ) from exc

    def fulltext(self, pmcid: str) -> str | None:
        """`fetch_fulltext` with its two negative answers folded into one `None`, as before 0.8."""
        try:
            return self.fetch_fulltext(pmcid)
        except FulltextUnavailable as exc:
            if isinstance(exc, FulltextRetired) and isinstance(exc.__cause__, httpx.HTTPStatusError):
                self.note_retired("PMC BioC", exc.__cause__)
            logger.warning("BioC fetch failed for %s (%s)", pmcid, exc)
            return None


def extract_bioc_text(payload: object) -> str | None:
    """BioC JSON → one normalized string of every non-reference passage, or `None` if it holds none.

    The service wraps its collection in a one-element list; a bare collection is accepted too, since
    the BioC format itself does not require the wrapper. BioC has no inline tags, so a body
    regex can find a hit here but cannot rule out a hit in the joined JATS spelling.
    """
    collections = payload if isinstance(payload, list) else [payload]
    texts: list[str] = []
    for raw in collections:
        collection = _json_object(raw, expected="a BioC collection")
        for item in _json_array(collection.get("documents"), expected="documents", null_as_empty=True):
            document = _json_object(item, expected="a BioC document")
            for entry in _json_array(document.get("passages"), expected="passages", null_as_empty=True):
                passage = _json_object(entry, expected="a BioC passage")
                infons = _json_object(passage.get("infons"), expected="infons", null_as_empty=True)
                if _json_text(infons.get("section_type"), expected="section_type") == "REF":
                    continue
                if text := _json_text(passage.get("text"), expected="passage text"):
                    texts.append(text)
    joined = _WHITESPACE.sub(" ", " ".join(texts)).strip()
    return joined or None


def extract_text(xml: str) -> str | None:
    """JATS XML → one normalized string, or `None` if it is not a JATS article.

    `itertext()` rather than a tag-stripping regex: real JATS carries nested inline markup inside
    sentences (`<italic>`, `<xref>`, `<sup>`), and a regex that removes tags without joining their
    text would silently glue words together and break matches that should succeed.

    **A document that parses is not yet an article** (RM361): a maintenance page served as XHTML is
    well-formed XML, and searching it would record misses against a body the pass never read. Only a root element named `article` is JATS.
    """
    article = _jats_article(xml)
    return article.text if article is not None else None


# JATS 1.3 Archiving Tag Library, mixed content of <p> and <styled-content>,
# including funding and citation links, plus the children of <ruby>, <index-term>
# and <institution-wrap>. Keep display objects and <break> as boundaries.
# https://jats.nlm.nih.gov/archiving/tag-library/1.3/element/p.html
_JATS_INLINE: frozenset[str] = frozenset(
    {
        "abbrev",
        "award-id",
        "bold",
        "chem-struct",
        "email",
        "ext-link",
        "fixed-case",
        "funding-source",
        "index-term",
        "index-term-range-end",
        "inline-formula",
        "inline-graphic",
        "inline-media",
        "inline-supplementary-material",
        "institution",
        "institution-id",
        "institution-wrap",
        "italic",
        "milestone-end",
        "milestone-start",
        "monospace",
        "named-content",
        "overline",
        "overline-end",
        "overline-start",
        "private-char",
        "rb",
        "related-article",
        "related-object",
        "roman",
        "rt",
        "ruby",
        "sans-serif",
        "sc",
        "strike",
        "styled-content",
        "sub",
        "sup",
        "target",
        "term",
        "underline",
        "underline-end",
        "underline-start",
        "uri",
        "x",
        "xref",
    }
)


def _jats_article(xml: str) -> ArticleText | None:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        logger.warning("Fulltext did not parse as XML (%s)", exc)
        return None
    if root.tag.rsplit("}", 1)[-1] != "article":
        logger.warning("Fulltext parsed as XML with a <%s> root, not a JATS <article>", root.tag)
        return None
    # An element is positive evidence. Silence in the XML cannot rule out an external supplement.
    materials = [
        node
        for node in root.iter()
        if node.tag.rsplit("}", 1)[-1] in {"supplementary-material", "inline-supplementary-material"}
    ]
    xlink = "{http://www.w3.org/1999/xlink}href"
    # A graphic inside either kind of supplement belongs to that supplement, even
    # when the material itself has no href. Keep the links in document order.
    supplement_nodes = dict.fromkeys(node for material in materials for node in material.iter())
    # Keep permission metadata out of the file list only. It still belongs to the
    # material for figure classification, and the material is still evidence.
    permission_content = {
        descendant
        for node in root.iter()
        if node.tag.rsplit("}", 1)[-1] == "permissions"
        for child in node
        for descendant in child.iter()
    }
    links = tuple(
        (Path(href).name, "")
        for node in supplement_nodes
        if node not in permission_content
        and node.tag.rsplit("}", 1)[-1] != "license"
        and (href := node.get(xlink))
    )
    figures = frozenset(
        Path(href).name
        for node in root.iter()
        if node not in supplement_nodes
        and node.tag.rsplit("}", 1)[-1] in {"graphic", "inline-graphic"}
        and (href := node.get(xlink))
    )
    spaced = _WHITESPACE.sub(" ", " ".join(root.itertext())).strip()
    # With the original spelling saved, mark block boundaries in this local tree.
    # itertext keeps nested text and tails in order without a recursive Python walk.
    # _Body compares the spaces in these two spellings to locate inline-only edges.
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] not in _JATS_INLINE:
            node.text = " " + (node.text or "")
            node.tail = " " + (node.tail or "")
    return ArticleText(
        spaced,
        True if materials else None,
        _joined_text=_WHITESPACE.sub(" ", "".join(root.itertext())).strip(),
        _supplement_links=links,
        _figure_names=figures,
    )


# ── quote / regex matching ──────────────────────────────────────────────────────────────────────


def quote_matches(quote: str, fulltext: str) -> bool:
    """Case-folded containment with whitespace runs collapsed. No engine, so nothing to bound."""
    return normalized_quote(quote) in normalized_quote(fulltext)


@runtime_checkable
class _CitingRow(Protocol):
    pmid: str | None


def _citing_pmid(row: BaseModel) -> str | None:
    if not isinstance(row, _CitingRow):
        raise TypeError(f"{type(row).__name__} lacks the citing column pmid")
    return row.pmid


class _SlowStart(TimeoutError):
    """The child did not signal readiness within the independent start-up allowance."""


def _worker(
    operation: Callable[[], object],
    sink: "Connection[object, object]",
    jobs: "Connection[object, Callable[[], object]]",
) -> None:
    """Say ready for each operation. Module-level so it survives spawn and forkserver."""
    while True:
        sink.send(_REGEX_READY)
        try:
            answer = operation()
        except Exception:
            # Parsers can fail well into iteration. Never send a library-specific exception
            # (which need not even be picklable) through the pipe.
            answer = None
        sink.send(answer)
        del answer, operation
        try:
            operation = jobs.recv()
        except EOFError:
            return


class _BoundedWorker:
    """Reuse one killable child while searching an article, even for hundreds of small files."""

    def __init__(self) -> None:
        self.process: multiprocessing.Process | None = None
        self.verdicts: Connection[object, object]
        self.jobs: Connection[object, object]

    def submit(self, operation: Callable[[], object], *, started: float, startup: float) -> None:
        if self.process is not None and not self.process.is_alive():
            self.close()
        if self.process is None:
            # The platform's own start method, as before RM767: `spawn` would run a host program's
            # top-level code again on 3.13, where the default forks.
            self.verdicts, sink = multiprocessing.Pipe(duplex=False)
            source, self.jobs = multiprocessing.Pipe(duplex=False)
            self.process = multiprocessing.Process(
                target=_worker, args=(operation, sink, source), daemon=True
            )
            with sink, source:
                self.process.start()
            # Only the child holds the sink now, so a child that dies reads as end-of-file.
        else:
            self.jobs.send(operation)
        # Ready, or dead, or neither within the allowance: wait returns on whichever comes first.
        # A child that died has closed its end, so the recv below raises rather than blocks.
        left = startup - (monotonic() - started)
        if not wait_for([self.verdicts, self.process.sentinel], max(0, left)):
            raise _SlowStart
        if self.verdicts.recv() != _REGEX_READY:
            raise EOFError

    def close(self) -> None:
        worker = self.process
        if worker is not None:
            self.process = None
            self.jobs.close()
            self.verdicts.close()
            if worker.pid is not None:
                if worker.is_alive():
                    worker.kill()
                worker.join(1.0)


@dataclass
class _ReadingBudget:
    """All supplement parsers share both clocks. Neither downloads nor matching spend them."""

    reading: float = DEFAULT_SUPPLEMENT_READ_SECONDS
    startup: float = field(default_factory=lambda: _REGEX_STARTUP_ALLOWANCE)
    worker: _BoundedWorker | None = None


def _bounded[T](operation: Callable[[], T], *, timeout: float, budget: _ReadingBudget | None = None) -> T:
    startup = _REGEX_STARTUP_ALLOWANCE if budget is None else budget.startup
    if startup <= 0:
        raise _SlowStart
    if budget is not None:
        timeout = min(timeout, budget.reading)
    if timeout <= 0:
        raise TimeoutError
    shared = budget.worker if budget is not None else None
    worker = shared or _BoundedWorker()
    ready = None
    received = False
    started = monotonic()
    try:
        worker.submit(operation, started=started, startup=startup)
        ready = monotonic()
        try:
            if not worker.verdicts.poll(timeout):
                raise TimeoutError
            answer = cast(T, worker.verdicts.recv())
            received = True
        finally:
            if budget is not None:
                budget.reading -= monotonic() - ready
        # poll() rounds short waits up and can wake on the first bytes of a large result.
        if budget is not None and budget.reading < 0:
            raise TimeoutError
        if answer is None:
            raise ValueError
        return answer
    except _SlowStart:
        if budget is not None:
            budget.startup = 0
        raise
    except TimeoutError:
        if budget is not None:
            budget.reading = 0
        raise
    finally:
        if budget is not None:
            budget.startup -= (monotonic() if ready is None else ready) - started
        if shared is None or not received or (budget is not None and budget.reading <= 0):
            worker.close()


def _regex_match(pattern: str, text: str) -> bool:
    return re.compile(pattern, re.IGNORECASE).search(text) is not None


def regex_matches(pattern: str, fulltext: str, *, timeout: float = DEFAULT_REGEX_TIMEOUT) -> bool | None:
    """`True`/`False`, or **`None` when the match could not be completed in time**.

    The three-way return is the point: a pattern that runs long has not failed to match, it has failed
    to be *checked*, and reporting it as "not found" would send an author to fix a quote that is
    probably there.

    **Why a subprocess and not a thread.** The obvious implementation — submit to a
    `ThreadPoolExecutor` and take `future.result(timeout=...)` — does not work, and fails in a way that
    looks like it works: `re` never releases the GIL to a cancellation, threads cannot be killed, and
    the interpreter joins non-daemon pool threads at exit. So a runaway pattern returns `None` on time
    and then hangs the process on the way out. Verified by writing it that way first and watching the
    test suite stop. A child process is the only bound in the standard library that can actually be
    enforced, and it is cheap here: it runs only for a row that has a `provenance_regex` *and* a
    retrievable fulltext, which is a small subset of a small subset.

    **The timeout is the match's, not the process's** (RM471). The child says when it is ready, and the
    clock starts then: its start-up (under `forkserver`, an interpreter importing this module) has its own
    allowance and its own warning. Counted together, a loaded machine recorded a trivial pattern as having
    exceeded its bound, and a test giving a catastrophic pattern 0.25 s passed without the pattern running.
    """
    if not 0 < timeout <= _MAX_SECONDS:
        raise ValueError(f"regex_timeout must be positive and at most {_MAX_SECONDS:,} seconds")
    try:
        re.compile(pattern)
    except re.error as exc:
        # The compiler already grammar-checks `provenance_regex`, so this is a corrupt sidecar rather
        # than an authoring slip; abstain rather than claiming the quote is absent.
        logger.warning("provenance_regex %r did not compile (%s); not checked", pattern, exc)
        return None

    try:
        return _bounded(partial(_regex_match, pattern, fulltext), timeout=timeout)
    except _SlowStart:
        logger.warning(
            "provenance_regex %r: the matching process did not start within %.0fs; recorded as "
            "NOT CHECKED (never as not-found)",
            pattern,
            _REGEX_STARTUP_ALLOWANCE,
        )
        return None
    except TimeoutError:
        logger.warning(
            "provenance_regex %r exceeded %.1fs against a %d-character fulltext; recorded as "
            "NOT CHECKED (never as not-found)",
            pattern,
            timeout,
            len(fulltext),
        )
        return None
    except Exception as exc:
        logger.warning("provenance_regex %r could not be evaluated (%s); not checked", pattern, exc)
        return None


# ── the pass ────────────────────────────────────────────────────────────────────────────────────


def _citations(studies: list[StudyRow], table_pmids: list[str] | None = None) -> dict[str, list[StudyRow]]:
    """`pmid -> [study rows citing it]`, in first-occurrence order (deterministic emission, P7).

    One study row can carry several PMIDs (`pmid` is free-form and may hold a `;`-joined list), so this
    is a genuine fan-out rather than a re-keying.

    **`studies.csv` is one citation site of several** (RM47, RM132): a `pmid` on a binning row grounds
    the *boundary* it sits on, and one on a `pharm_variants.csv` row grounds that row's own drug and
    genotype claim. A citation reaching us only from such a row maps to an **empty** study list — it is
    a real citation to check for existence and identifiers, and it carries no quote or authored DOI
    because neither row has those columns (`provenance_quote` deliberately did not follow the `pmid`
    to either site), so every per-study loop downstream simply finds nothing to do. Studies go in
    first so a paper cited both ways keeps its study rows.
    """
    out: dict[str, list[StudyRow]] = {}
    for study in studies:
        for pmid in extract_pmids(study.pmid):
            out.setdefault(pmid, []).append(study)
    for pmid in table_pmids or []:
        out.setdefault(pmid, [])
    return out


def _client_article(epmc: EuropePmcClient, identifier: str, *, preprint: bool = False) -> ArticleText | None:
    """Use the public article reader while respecting a caller's 0.10 text-only implementation."""
    if not isinstance(epmc, EuropePmcClient) and hasattr(epmc, "fetch_article"):
        return epmc.fetch_article(identifier, preprint=preprint)
    fetch_text = epmc.fetch_preprint_fulltext if preprint else epmc.fetch_fulltext
    base_fetch = EuropePmcClient.fetch_preprint_fulltext if preprint else EuropePmcClient.fetch_fulltext
    if fetch_text == base_fetch.__get__(epmc):
        return epmc.fetch_article(identifier, preprint=preprint)
    text = fetch_text(identifier)
    return ArticleText(text) if text is not None else None


def _body_failure(exc: FulltextUnavailable) -> str:
    """Translate the client exception at the pass boundary, preserving a route's 410."""
    if isinstance(exc, FulltextRetired):
        return RETIRED
    return UNREACHABLE if _retry_download(exc) else "absent"


def _ask_fulltext(
    epmc: "EuropePmcClient", bioc: "PmcBiocClient", pmcid: str | None, is_open: bool | None
) -> tuple[ArticleText | None, str]:
    """The fulltext question for one article, and how it ended: `(text, fulltext_status)` (RM258).

    Europe PMC first when it calls the article open, then PMC's BioC service, which serves author
    manuscripts Europe PMC calls closed (RM257). `retrieved` when either answered with text;
    `unreachable` when any route may still answer, `retired` for a definitive 410,
    `absent` when neither serves a copy (including a refusal or a missing PMCID).
    """
    if not pmcid:
        return None, "absent"
    failures: list[str] = []
    if is_open:
        try:
            article = _client_article(epmc, pmcid)
        except FulltextUnavailable as exc:
            failures.append(_body_failure(exc))
            if failures[-1] != "absent":
                logger.warning("Europe PMC fulltext for %s was not answered (%s)", pmcid, exc)
        else:
            if article is not None:
                return article, "retrieved"
    try:
        text = bioc.fetch_fulltext(pmcid)
    except FulltextUnavailable as exc:
        failures.append(_body_failure(exc))
        if failures[-1] != "absent":
            logger.warning("BioC text for %s was not answered (%s)", pmcid, exc)
    else:
        if text is not None:
            return ArticleText(text), "retrieved"
    # A refusal on one route cannot close the other route's unanswered request.
    if UNREACHABLE in failures:
        return None, UNREACHABLE
    return None, RETIRED if RETIRED in failures else "absent"


class _NoDtd:
    """Stop at the declaration, before expanding any user-defined entity (including UTF-16)."""

    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ET.ParseError


class _ListingTree(_NoDtd, ET.TreeBuilder):
    """Only the separately bounded store listing needs an element tree."""


class _PmcStoreUnavailable(FulltextUnavailable):
    """An unanswered request or a reply that cannot establish what the store holds."""


class _PmcStoreRetired(_PmcStoreUnavailable, FulltextRetired):
    """PMC's open store answered HTTP 410."""


_STORE_URL = "https://pmc-oa-opendata.s3.amazonaws.com/"
_INLINE_IMAGES = frozenset({".jpg", ".jpeg", ".gif", ".png", ".tif", ".tiff", ".eps", ".svg"})
_ARTICLE_EXTENSIONS = frozenset({".pdf", ".txt", ".xml", ".json"})


def _store_page(data: bytes, prefix: str) -> tuple[dict[str, int], str | None]:
    root = ET.fromstring(data, parser=ET.XMLParser(target=_ListingTree()))
    if root.tag.rsplit("}", 1)[-1] != "ListBucketResult" or root.findtext("{*}Prefix") != prefix:
        raise _PmcStoreUnavailable
    truncated = root.findtext("{*}IsTruncated")
    token = root.findtext("{*}NextContinuationToken")
    if truncated not in ("true", "false") or (truncated == "true") != bool(token):
        raise _PmcStoreUnavailable
    entries: dict[str, int] = {}
    for node in root.findall("{*}Contents"):
        key = node.findtext("{*}Key") or ""
        size = node.findtext("{*}Size") or ""
        if (
            not re.fullmatch(re.escape(prefix) + r"[0-9]+/.+", key)
            or any(part in ("", ".", "..") for part in key.split("/"))
            or not size.isdecimal()
            or key in entries
        ):
            raise _PmcStoreUnavailable
        entries[key] = int(size)
    count = root.findtext("{*}KeyCount")
    if (count is not None and count != str(len(entries))) or root.find("{*}CommonPrefixes") is not None:
        raise _PmcStoreUnavailable
    return entries, token


@dataclass
class _PmcStoreClient:
    """Share the caller's paced, bounded stream and injected transport with the archive route."""

    transport: EuropePmcClient
    deadline: float = field(init=False)

    def __post_init__(self) -> None:
        self.transport._check()
        self.deadline = monotonic() + self.transport.supplement_seconds

    def _request(self, key: str, params: dict[str, str], *, max_bytes: int, deadline: float) -> bytes:
        try:
            return self.transport._stream_supplement(
                _STORE_URL + quote(key),
                params,
                max_bytes=max_bytes,
                deadline=deadline,
                listed=True,
                listing=not key,
            )
        except httpx.HTTPStatusError as exc:
            raise_if_retired(exc, _PmcStoreRetired, "PMC store")
            raise _PmcStoreUnavailable from exc
        except (_OverCap, _OutOfTime, _EmptyFile):
            raise
        except (httpx.HTTPError, FulltextUnavailable) as exc:
            raise _PmcStoreUnavailable from exc

    def listing(self, pmcid: str) -> Iterator[tuple[str, int]]:
        """Expose each validated page so a later outage cannot erase known files."""
        prefix = pmcid + "."
        params = {"list-type": "2", "prefix": prefix}
        seen: set[str] = set()
        keys: set[str] = set()
        while True:
            try:
                # ListObjectsV2 returns at most 1,000 keys per page. Bound the XML independently
                # of the allowance for the files, so even a one-byte limit can report their names.
                data = self._request("", params, max_bytes=10_000_000, deadline=self.deadline)
                page, token = _store_page(data, prefix)
            except (ET.ParseError, ValueError, LookupError, _OverCap, _OutOfTime, _EmptyFile) as exc:
                raise _PmcStoreUnavailable from exc
            if keys.intersection(page) or token in seen:
                raise _PmcStoreUnavailable
            keys.update(page)
            yield from page.items()
            if not token:
                return
            seen.add(token)
            params["continuation-token"] = token

    def download(self, key: str, *, size: int, max_bytes: int) -> bytes:
        if size == 0:
            raise _EmptyFile
        if size > max_bytes:
            raise _OverCap
        data = self._request(key, {}, max_bytes=max_bytes, deadline=self.deadline)
        if len(data) != size:
            raise _PmcStoreUnavailable
        return data


def _store_supplements(
    entries: dict[str, int], names: list[str], *, figures: frozenset[str]
) -> dict[str, int]:
    files = {}
    for key, size in sorted(entries.items()):
        version, name = key.split("/", 1)
        path = Path(name)
        suffix = path.suffix.lower()
        if suffix in _ARTICLE_EXTENSIONS and name == version + suffix:
            continue
        # A JATS supplement link is stronger evidence than an image extension alone.
        # Only a named figure can be excluded. Its href may omit the image extension.
        if (
            suffix in _INLINE_IMAGES
            and path.name not in names
            and (path.name in figures or path.stem in figures)
        ):
            continue
        files[key] = size
    return files


def _pdf_text(data: bytes) -> tuple[str, str | None]:
    with PdfReader(BytesIO(data)) as pdf:
        pages = [page.extract_text() for page in pdf.pages]
        # The attachment list walks the name tree without inflating the files. A
        # page can also carry a file annotation outside that tree.
        attached = next(pdf.attachment_list, None) is not None or "/AF" in pdf.root_object
        kinds: set[str] = set()
        # A checkbox or radio button stores a name (`/Off`, `/Yes`), which is no text.

        def typed(value: object) -> bool:
            return isinstance(value, str) and not str(value).startswith("/") and bool(value.strip())

        filled = any(typed(field.get("/V")) for field in (pdf.get_fields() or {}).values())
        for page in pdf.pages:
            attached |= "/AF" in page
            for ref in page.annotations or ():
                annotation = ref.get_object()
                kind = str(annotation.get("/Subtype"))
                kinds.add(kind)
                if kind == "/Widget" and typed(annotation.get("/V")):
                    filled = True
    gaps = []
    if missing := sum(not page.strip() for page in pages):
        gaps.append(f"no text layer on {missing} of {len(pages)} pages")
    if attached or "/FileAttachment" in kinds:
        gaps.append("PDF attachments left unread")
    if "/FreeText" in kinds:
        gaps.append("PDF FreeText annotations left unread")
    if "/Text" in kinds:
        gaps.append("PDF notes left unread")
    if filled:
        gaps.append("PDF filled form fields left unread")
    return " ".join(pages), "; ".join(gaps) or None


_WORD_NAMESPACES = frozenset(
    {
        "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "http://purl.oclc.org/ooxml/wordprocessingml/main",
    }
)
_WORD_STORIES = frozenset({"hdr", "ftr", "footnotes", "endnotes"})
_OFFICE_FILES = frozenset({".xlsx", ".docx"})
_READABLE_FILES = _OFFICE_FILES | frozenset({".txt", ".csv", ".tsv", ".pdf"})


def _open_member(archive: ZipFile, entry: ZipInfo) -> IO[bytes]:
    # Some supported zipfile versions expand bzip2 blocks without an output
    # limit even on a short read. Check the method before constructing a decoder.
    if entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
        raise BadZipFile
    return archive.open(entry)


def _check_part(member: IO[bytes], *, target: _NoDtd) -> None:
    """Feed XML in chunks so checking an Office part never builds a disposable tree."""
    parser: ET.XMLParser[None] = ET.XMLParser(target=target)
    while block := member.read(_CHUNK):
        parser.feed(block)
    parser.close()


class _DrawingXml(_NoDtd):
    """DrawingML runs and legacy VML text boxes, excluding anchor coordinates."""

    def __init__(self) -> None:
        self.inside = 0
        self.has_text = False

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        local = tag.rsplit("}", 1)[-1]
        if local in {"t", "textbox"}:
            self.inside += 1
        if local == "textpath" and attrs.get("string", "").strip():
            self.has_text = True

    def data(self, text: str) -> None:
        if self.inside and text.strip():
            self.has_text = True

    def end(self, tag: str) -> None:
        if tag.rsplit("}", 1)[-1] in {"t", "textbox"}:
            self.inside -= 1


class _WordXml(_NoDtd):
    """Stream the final view. A style change can split even a single word across runs."""

    def __init__(self, name: str, *, omitted: set[str]) -> None:
        self.name = name
        self.omitted = omitted
        self.text = StringIO()
        self.namespace = ""
        self.depth = 0
        self.skip = 0
        self.in_text = False
        self.body = False
        self.story = False
        # Word commonly stores a modern and a fallback drawing for the very same text box.
        # Keep the first choice carrying Word text, rolling back text and gaps from empty choices.
        self.alternates: list[tuple[int, int, int, set[str]]] = []
        self.runs = 0

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        self.depth += 1
        if self.depth == 1:
            uri, _, local = tag.rpartition("}")
            self.namespace = uri + "}"
            word = uri.removeprefix("{") in _WORD_NAMESPACES
            if self.name == "word/document.xml":
                if not word or local != "document":
                    raise ValueError
            else:
                self.story = word and local in _WORD_STORIES and self.name.startswith("word/")
            return
        local = tag.removeprefix(self.namespace)
        if self.skip:
            # Selection depends on the presence of a Word run, even when the
            # final view excludes it (for example, a tracked deletion).
            if self.alternates and local == "t":
                self.runs += 1
            return
        if not self.story:
            if self.name != "word/document.xml":
                self.in_text = tag.endswith("}t")
            elif self.depth == 2 and local == "body" and not self.body:
                self.body = self.story = True
            return
        if (
            self.alternates
            and self.depth == self.alternates[-1][0] + 1
            and self.runs > self.alternates[-1][1]
        ):
            self.skip = self.depth
            return
        if local in {"del", "delText", "moveFrom", "instrText", "delInstrText"}:
            # Deleted and moved-from text is absent. Fields contribute their displayed results only.
            self.skip = self.depth
        elif local == "t":
            self.in_text = True
            self.runs += 1
        elif local in {"p", "tab", "br", "cr", "ptab"}:
            self.text.write(" ")
        elif local == "noBreakHyphen":
            self.text.write("‑")
        elif local in {"altChunk", "object", "sym", "subDoc"}:
            self.omitted.add(local)
        elif local.endswith("}AlternateContent"):
            self.alternates.append((self.depth, self.runs, self.text.tell(), self.omitted))
            self.omitted = set()
        elif local.endswith(("}oMath", "}t", "}textpath")):
            self.omitted.add(local.rsplit("}", 1)[-1])
            self.skip = self.depth

    def data(self, text: str) -> None:
        if self.in_text and not self.skip:
            if self.story:
                self.text.write(text)
            else:
                self.omitted.add(self.name)

    def end(self, tag: str) -> None:
        if self.skip:
            if self.depth == self.skip:
                self.skip = 0
        elif self.story:
            if tag == self.namespace + "p":
                self.text.write(" ")
            if self.alternates:
                depth, runs, position, previous = self.alternates[-1]
                if self.depth == depth + 1 and self.runs == runs:
                    self.text.seek(position)
                    self.text.truncate()
                    self.omitted.clear()
                if self.depth == depth:
                    self.alternates.pop()
                    if self.runs == runs:
                        previous.add("AlternateContent")
                    else:
                        previous.update(self.omitted)
                    self.omitted = previous
            if self.body and self.depth == 2:
                self.story = False
        self.in_text = False
        self.depth -= 1


def _office_gap(reason: str, *, omitted: set[str]) -> str:
    parts = examples(sorted(map(_display_name, omitted)))
    return f"{reason} ({len(omitted)}): {parts}"


def _docx_text(data: bytes) -> tuple[str, str | None]:
    omitted: set[str] = set()
    stories: list[str] = []
    with ZipFile(BytesIO(data)) as package:
        names = package.namelist()
        if "word/document.xml" not in names or len(set(names)) != len(names):
            raise ValueError
        for name in sorted(names):
            # Parse every XML part, including relationships, before accepting any extracted text.
            # Relationships are never followed outside the package.
            if not name.lower().endswith((".xml", ".rels")):
                if name.startswith(("word/media/", "word/embeddings/")) and not name.endswith("/"):
                    omitted.add(name)
                continue
            target = _WordXml(name, omitted=omitted)
            with _open_member(package, package.getinfo(name)) as member:
                _check_part(member, target=target)
            if name == "word/document.xml" and not target.body:
                raise ValueError
            if target.body or target.story:
                stories.append(target.text.getvalue())
            elif name.startswith(("word/comments.", "word/charts/", "word/diagrams/", "word/embeddings/")):
                omitted.add(name)
    gap = _office_gap("DOCX content left unread", omitted=omitted) if omitted else None
    return " ".join(stories), gap


# Package plumbing, metadata and formatting do not carry worksheet prose. The two
# workbook views read cell values (including shared strings). Other parts default
# to unread, even if a new Office feature uses a name we have never seen.
_WORKBOOK_METADATA: frozenset[str] = frozenset(
    {
        "[Content_Types].xml",
        "docProps/app.xml",
        "docProps/core.xml",
        "xl/workbook.xml",
        "xl/styles.xml",
        "xl/calcChain.xml",
        "xl/theme/theme1.xml",
        ".rels",  # Relationship parts have this suffix under each _rels directory.
        "_rels/.rels",  # The package root relationship has no suffix to pathlib.
    }
)
# Parts Excel itself writes into most workbooks, none with prose of its own: a table part
# repeats its header cells as column names, printer settings are a binary driver blob, the
# metadata part indexes dynamic arrays, and a theme holds fonts and colours. Measured on the
# 15 loose workbooks of RM815's articles: 8 carry one of these, and naming them as gaps would
# leave most real workbook searches open for nothing.
_WORKBOOK_NO_PROSE = re.compile(
    r"xl/(?:tables/table[0-9]+\.xml|printerSettings/printerSettings[0-9]+\.bin|metadata\.xml|theme/theme[0-9]+\.xml)"
)


class _SheetXml(_NoDtd):
    """openpyxl's read-only cell iterator skips sheet headers and footers."""

    def __init__(self, omitted: set[str]) -> None:
        self.omitted = omitted
        self.section: str | None = None

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        local = tag.rsplit("}", 1)[-1]
        if local in {"oddHeader", "evenHeader", "firstHeader", "oddFooter", "evenFooter", "firstFooter"}:
            self.section = local

    def data(self, text: str) -> None:
        if self.section and text.strip():
            self.omitted.add(self.section)

    def end(self, tag: str) -> None:
        if tag.rsplit("}", 1)[-1] == self.section:
            self.section = None


def _checked_workbook(data: bytes, *, omitted: set[str]) -> bytes:
    """Check every XML part before either workbook view opens the package."""
    # The article allowance has already reserved the expanded size. Store the checked
    # bytes without compression so the two views never inflate a member a second time.
    checked = BytesIO()
    with ZipFile(BytesIO(data)) as package, ZipFile(checked, "w") as stored:
        names = package.namelist()
        if len(set(names)) != len(names):
            raise ValueError
        for name in names:
            with _open_member(package, package.getinfo(name)) as member:
                part = member.read()
            target: _NoDtd = _NoDtd()
            if re.fullmatch(r"xl/worksheets/sheet[0-9]+\.xml", name):
                target = _SheetXml(omitted)
            elif re.fullmatch(r"xl/drawings/[^/]+\.(xml|vml)", name):
                target = _DrawingXml()
            elif (
                not name.endswith("/")
                and name != "xl/sharedStrings.xml"
                and name not in _WORKBOOK_METADATA
                and Path(name).suffix not in _WORKBOOK_METADATA
                and not _WORKBOOK_NO_PROSE.fullmatch(name)
            ):
                omitted.add(name)
            # Relationships can select a sheet by path regardless of its suffix. Check
            # XML under other names too (including byte order marks and UTF-16), while
            # leaving binary parts such as printer settings alone.
            if name.lower().endswith((".xml", ".rels", ".vml")) or part.lstrip(b" \t\r\n\x00").startswith(
                (b"<", b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")
            ):
                _check_part(BytesIO(part), target=target)
                if isinstance(target, _DrawingXml) and target.has_text:
                    omitted.add(name)
            stored.writestr(name, part)
    return checked.getvalue()


def _supplement_text(name: str, data: bytes) -> tuple[str, str | None]:
    """Return searchable text and any gap. Tabular quotes may span adjacent cells."""
    suffix = Path(name).suffix.lower()
    if suffix == ".docx":
        return _docx_text(data)
    if suffix == ".xlsx":
        omitted: set[str] = set()
        data = _checked_workbook(data, omitted=omitted)
        # The value-only view cannot distinguish an uncached formula from an empty cell.
        # Walk the formula view alongside it, without evaluating any workbook expressions.
        cells: list[str] = []
        gap = None
        with (
            closing(load_workbook(BytesIO(data), read_only=True, data_only=True)) as book,
            closing(load_workbook(BytesIO(data), read_only=True)) as formulas,
        ):
            for sheet, original in zip(book.worksheets, formulas.worksheets, strict=True):
                # A stale dimension can hide cells or pad every row to the last Excel column.
                sheet.reset_dimensions()
                original.reset_dimensions()
                for row, raw in zip(sheet.iter_rows(values_only=True), original.iter_rows(), strict=True):
                    for value, cell in zip(row, raw, strict=True):
                        if value is not None:
                            cells.append(str(value))
                        elif cell.data_type == "f":
                            gap = "formula without a cached value"
        if omitted:
            detail = _office_gap("XLSX content left unread", omitted=omitted)
            gap = f"{gap}; {detail}" if gap else detail
        return " ".join(cells), gap
    if suffix == ".pdf":
        return _pdf_text(data)
    text = data.decode("utf-8-sig")
    if "\x00" in text or text.lstrip().lower().startswith(("<html", "<!doctype html", "<?xml")):
        raise ValueError
    if suffix == ".txt":
        return text, None
    rows = csv.reader(StringIO(text), delimiter="," if suffix == ".csv" else "\t", strict=True)
    return " ".join(cell for row in rows for cell in row), None


_ARCHIVES = (".zip", ".tgz", ".tar.gz")
_ARCHIVE_FILE_LIMIT = 200
_READ_LIMIT = "article reading time limit"
_CHUNK = 64 * 1024


def _display_name(name: str) -> str:
    """Archive labels are never filesystem paths. Escape controls, including bidi overrides."""
    # Bound the escaped result and the work to produce it, even for a long tar label.
    limit = 160
    label = ""
    for index, ch in enumerate(name):
        token = ch if ch.isprintable() else ascii(ch)[1:-1]
        # Leave room for the ellipsis without splitting a control escape.
        if len(label) + len(token) > limit - int(index + 1 < len(name)):
            return label + "…"
        label += token
    return label


class _TarStream(RawIOBase):
    """Feed tarfile one block at a time, charging even headers, padding and skipped files.

    tarfile's own streaming gzip decoder can expand a compressed chunk without an output
    bound. Limit zlib itself, and keep its trailer check even after tarfile stops at zeroes.
    """

    def __init__(self, data: bytes, *, report: "_SupplementReport") -> None:
        self._source = BytesIO(data)
        self._gzip = zlib.decompressobj(wbits=31)
        self._report = report
        self.last = b""

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            raise ValueError
        block = bytearray()
        while len(block) < size and not self._gzip.eof:
            limit = min(size - len(block), self._report.remaining)
            if not limit:
                raise _OverCap
            chunk = self._gzip.unconsumed_tail or self._source.read(_CHUNK)
            if not chunk:
                raise EOFError
            part = self._gzip.decompress(chunk, limit)
            self._report.remaining -= len(part)
            block.extend(part)
        self.last = bytes(block)
        return self.last

    def finish(self) -> None:
        # TarFile.next also stops silently on a bad subsequent header or a missing end.
        zero = bytes(tarfile.BLOCKSIZE)
        if self.last != zero or self.read(len(zero)) != zero:
            raise ValueError
        while padding := self.read(_CHUNK):
            if any(padding):
                raise ValueError
        if self._gzip.unused_data.strip(b"\0") or self._source.read().strip(b"\0"):
            raise ValueError


@dataclass
class _SupplementReport:
    """Keep only the gaps as the matcher consumes each document separately."""

    remaining: int
    unread: dict[str, list[str]] = field(default_factory=dict)
    searched: bool = False
    pending_preprint_files: bool = False
    store_status: str = ""
    versions: list[str] = field(default_factory=list)
    retry_download: bool = False
    failed_downloads: set[str] = field(default_factory=set)
    archive_files: int = 0
    budget: _ReadingBudget = field(default_factory=_ReadingBudget)

    def _skip(self, name: str, reason: str) -> None:
        self.unread.setdefault(reason, []).append(_display_name(name))

    def _skip_all(self, names: list[str], reason: str) -> None:
        # Even an empty listing owes a reason when the search was incomplete.
        self.unread.setdefault(reason, [])
        for name in names:
            self._skip(name, reason)

    def _accept(self, name: str, *, regular: bool, container: bool = False) -> bool:
        if not regular:
            self._skip(name, "not a regular file")
            return False
        if container:
            return True
        self.archive_files += 1
        if self.archive_files > _ARCHIVE_FILE_LIMIT:
            self._skip(name, "file count cap")
            return False
        return True

    @staticmethod
    def _chunks(read: Callable[[int], bytes], *, size: int) -> bytes:
        data = bytearray()
        while chunk := read(_CHUNK):
            data.extend(chunk)
        if len(data) != size:
            raise EOFError
        return bytes(data)

    def _member(self, archive: ZipFile, entry: ZipInfo) -> bytes:
        # The ZIP itself must fit on the wire. Inside it count the actual files, not the
        # container a second time. Reject large members before opening even a single page.
        if entry.file_size > self.remaining:
            raise _OverCap
        with _open_member(archive, entry) as member:
            # Reserve before inflating. A CRC failure can consume the last chunk without
            # returning it to us, and must not refund that work to another member.
            self.remaining -= entry.file_size
            return self._chunks(member.read, size=entry.file_size)

    def _zip_members(
        self, archive: ZipFile, *, parent: str | None, covered: set[tuple[str, int]] | None = None
    ) -> Iterator[str]:
        # Europe PMC's ZIP delivers the same files as the store. Only the publisher's
        # archive consumes the nesting level. Count a container's files, not the wrapper.
        occurrences: Counter[str] = Counter()
        if covered:
            occurrences.update(
                Path(entry.filename).name
                for entry in archive.infolist()
                if not entry.orig_filename.endswith("/")
            )
        for entry in archive.infolist():
            label = entry.orig_filename
            name = f"{parent}/{label}" if parent else label
            basename = Path(entry.filename).name
            if label.endswith("/") or (
                covered and occurrences[basename] == 1 and (basename, entry.file_size) in covered
            ):
                continue
            regular = stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG) and not (
                entry.external_attr & 0x10
            )
            container = parent is None and label.lower().endswith(_ARCHIVES)
            if not self._accept(name, regular=regular, container=container):
                continue
            yield from self._read(
                name, partial(self._member, archive, entry), parent=parent, from_archive=True
            )

    def _archive(self, name: str, data: bytes) -> Iterator[str]:
        if name.lower().endswith(".zip"):
            with ZipFile(BytesIO(data)) as archive:
                if not any(not entry.orig_filename.endswith("/") for entry in archive.infolist()):
                    raise BadZipFile
                yield from self._zip_members(archive, parent=name)
            return
        with (
            _TarStream(data, report=self) as stream,
            tarfile.open(fileobj=stream, mode="r|", bufsize=tarfile.BLOCKSIZE) as tar,
        ):
            tar.stream = True  # Do not cache the headers of all the files beyond the cap.
            found = False
            while (entry := tar.next()) is not None:
                if entry.isdir():
                    continue
                found = True
                label = f"{name}/{entry.name}"
                if not self._accept(label, regular=entry.isfile() and entry.sparse is None):
                    continue
                if entry.size > self.remaining:
                    self._skip(label, "size cap")
                    raise _OverCap
                # Never resolve a link. tarfile advances past the rest of a skipped member
                # through the same metered stream when it reads the next header.
                member = tar.extractfile(entry)
                if member is None:
                    raise ValueError
                with member:
                    yield from self._read(
                        label,
                        partial(self._chunks, member.read, size=entry.size),
                        parent=name,
                        from_archive=True,
                    )
            if not found:
                raise ValueError
            stream.finish()

    def _read(
        self, name: str, read: Callable[[], bytes], *, parent: str | None = None, from_archive: bool = False
    ) -> Iterator[str]:
        suffix = Path(name).suffix.lower()
        packed = name.lower().endswith(_ARCHIVES)
        # A resumed search may already have spent its last second. Skip the document
        # before downloading or inflating it, but still list archives to name their members.
        if not packed and self.budget.reading <= 0:
            self._skip(name, _READ_LIMIT)
            return
        if packed and parent is not None:
            self._skip(name, "nested archive")
            return
        if not packed and suffix not in _READABLE_FILES:
            self._skip(name, "unsupported type")
            return
        try:
            data = read()
            if not data:
                raise _EmptyFile
            if not from_archive:
                if len(data) > self.remaining:
                    raise _OverCap
                self.remaining -= len(data)
        except FulltextUnavailable as exc:
            self.retry_download |= _retry_download(exc)
            if isinstance(exc, (_PmcStoreUnavailable, _OutOfTime)):
                self.failed_downloads.add(Path(name).name)
            self._skip(name, _download_reason(exc))
            return
        except Exception:
            if parent is not None:
                self._skip(parent, "unreadable archive")
            self._skip(name, "unreadable file")
            return
        if packed:
            try:
                yield from self._archive(name, data)
            except _OverCap:
                self._skip(name, "size cap")
            except Exception:
                self._skip(name, "unreadable archive")
            return
        try:
            if suffix in _OFFICE_FILES:
                # Workbooks and Word files are themselves ZIPs. Reserve their parts once, before
                # either openpyxl view or the Word reader inflates them, against the article allowance.
                with ZipFile(BytesIO(data)) as package:
                    expanded = sum(part.file_size for part in package.infolist())
                if expanded > self.remaining:
                    raise _OverCap
                self.remaining -= expanded
            # One PDF must not hold the whole article for minutes after its bounded download.
            # The same is true of a wide workbook or a Word file full of empty paragraphs.
            text, gap = _bounded(
                partial(_supplement_text, name, data), timeout=self.budget.reading, budget=self.budget
            )
        except _SlowStart:
            self._skip(
                name, "PDF reader did not start" if suffix == ".pdf" else "supplement reader did not start"
            )
            return
        except TimeoutError:
            self._skip(name, _READ_LIMIT)
            return
        except _OverCap as exc:
            self._skip(name, _download_reason(exc))
            return
        except Exception:
            # Both parsers can raise format-specific exceptions well into iteration. A broken
            # member withholds misses without losing the verdicts from its readable neighbours.
            self._skip(name, "unreadable file")
            return
        if gap:
            self._skip(name, gap)
        if not text.strip():
            if not gap:
                self._skip(name, "unreadable file")
            return
        self.searched = True
        yield _WHITESPACE.sub(" ", text).strip()

    def texts(
        self,
        epmc: EuropePmcClient,
        *,
        pmcid: str | None,
        preprint_id: str | None,
        is_open: bool | None,
        article: ArticleText | None,
    ) -> Iterator[str]:
        links = article._supplement_links if article else ()
        urls = dict(article._supplement_urls) if article else {}
        names = [name for name, _ in links if name.strip()]
        if article:
            for malformed in article._malformed_entries:
                self._skip(malformed, "malformed listing entry")
        if is_open is not True:
            self._skip_all(names, "open access unconfirmed")
            return
        if not _SUPPLEMENTS_AVAILABLE:
            self._skip_all(names, "install just-dna-enricher[supplements]")
            return
        if not hasattr(epmc, "download_supplement"):
            self._skip_all(names, "client cannot fetch supplements")
            return
        # An older injected client may only know the archive. Never open a real transport
        # behind it. The standard client lends the store its injected stream for both legs.
        store = None
        if isinstance(epmc, EuropePmcClient) and (
            epmc.download_supplement == EuropePmcClient.download_supplement.__get__(epmc)
        ):
            store = _PmcStoreClient(epmc)
            deadline = store.deadline
        else:
            deadline = monotonic() + getattr(epmc, "supplement_seconds", DEFAULT_SUPPLEMENT_SECONDS)

        def download(identifier: str, **options: str) -> bytes:
            # Keep the override's original signature. Its own transport controls an in-flight
            # request, but a late answer cannot settle a miss or start another download.
            if monotonic() >= deadline:
                raise _OutOfTime
            if store is None:
                data = epmc.download_supplement(identifier, max_bytes=self.remaining, **options)
            else:
                data = epmc.download_supplement_until(
                    identifier, max_bytes=self.remaining, deadline=deadline, **options
                )
            if monotonic() >= deadline:
                raise _OutOfTime
            return data

        if not pmcid:
            if not preprint_id or not links:
                if not (article and article._malformed_entries):
                    self._skip_all(names, "could not fetch file list")
                return
            for index, (name, mime) in enumerate(links, start=1):
                self.pending_preprint_files = index < len(links)
                if not name.strip():
                    self._skip("unnamed supplement", "missing filename")
                    continue
                if not mime.strip():
                    self._skip(name, "unknown file type")
                    continue
                # Passed only when listed, so an injected client written before RM671 keeps working.
                listed = {"url": urls[name]} if name in urls else {}
                documents = self._read(
                    name,
                    partial(
                        download,
                        preprint_id,
                        filename=name,
                        mime_type=mime,
                        **listed,
                    ),
                )
                # A preprint search can stop as soon as every quote matches. Look one
                # document ahead within this download so a hit on its first member
                # cannot claim the whole archive, including an unread or corrupt tail.
                previous = None
                for document in documents:
                    if previous is not None:
                        self.pending_preprint_files = True
                        yield previous
                    previous = document
                self.pending_preprint_files = index < len(links)
                if previous is not None:
                    yield previous
            return
        covered = None
        if store is not None:
            entries: dict[str, int] = {}
            try:
                for key, size in store.listing(pmcid):
                    entries[key] = size
            except _PmcStoreUnavailable as exc:
                # Record the gap before trying the archive. Even a readable ZIP cannot
                # tell us which additional versions the listing would have named.
                self.retry_download |= _retry_download(exc)
                self.store_status = could_not_ask_reason(exc)
                if entries or self.retry_download:
                    self.unread["incomplete PMC store listing"] = []
            self.versions = sorted({key.split("/", 1)[0] for key in entries})
            files = _store_supplements(
                entries, names, figures=article._figure_names if article else frozenset()
            )
            downloaded: set[tuple[str, int]] = set()

            def fetch_object(key: str, *, size: int) -> bytes:
                data = store.download(key, size=size, max_bytes=self.remaining)
                downloaded.add((Path(key).name, len(data)))
                return data

            for key, size in files.items():
                yield from self._read(key, partial(fetch_object, key, size=size))
            # Check JATS against the union of the two routes. A missing versioned object stays
            # unread even if the archive contains a file with the same basename.
            present = {Path(key).name for key in files}
            names = [name for name in names if name not in present]
            if not self.store_status:  # The listing finished, including its last page.
                if not files:
                    self.store_status = "no supplement files" if entries else "absent"
                elif self.failed_downloads or names:
                    # Only a finished listing tells us which basenames are already covered.
                    # Leave out what the store gave, before opening or counting members and never
                    # inside a publisher ZIP. A member the store never listed is still read: a
                    # file nobody opened cannot settle a quote as absent.
                    covered = {pair for pair in downloaded if pair[0] not in self.failed_downloads}
                    self.store_status = "incomplete"
                else:
                    self.store_status = "listed"
                    return
        if self.budget.reading <= 0:
            for name in names:
                self._skip(name, _READ_LIMIT)
            return
        try:
            data = download(pmcid)
            if not data:
                raise _EmptyFile
            archive = ZipFile(BytesIO(data))
        except FulltextUnavailable as exc:
            self.retry_download |= _retry_download(exc)
            self._skip_all(names, _download_reason(exc))
            return
        except (BadZipFile, ValueError, OSError, NotImplementedError):
            self._skip_all(names, "could not fetch a valid archive")
            return
        with archive:
            members = [entry for entry in archive.infolist() if not entry.orig_filename.endswith("/")]
            if not members:
                self._skip_all(names, "could not fetch a valid archive")
                return
            # The archive can contain more than the JATS lists. A listed file missing from
            # the other direction, however, prevents a claim to have searched them all.
            present = {Path(entry.filename).name for entry in members}
            for name in names:
                if name not in present:
                    self._skip(name, "missing from archive")
            yield from self._zip_members(archive, parent=None, covered=covered)


def _retry_download(exc: FulltextUnavailable) -> bool:
    """Refusals and local limits are definite. The store wraps the transport's exception."""
    cause = exc.__cause__
    if isinstance(cause, httpx.HTTPStatusError):
        status = cause.response.status_code
        return not 400 <= status < TRANSIENT_STATUS_FLOOR or status in (408, 425, THROTTLED)
    definite = (_OverCap, _EmptyFile, _RefusedMedia, FulltextRetired)
    return not isinstance(exc, definite) and not isinstance(cause, definite)


def _download_reason(exc: FulltextUnavailable) -> str:
    if isinstance(exc, _EmptyFile):
        return "empty at the source"
    if isinstance(exc, _OverCap):
        return "size cap"
    if isinstance(exc, _OutOfTime):
        return "time limit"
    if isinstance(exc, FulltextRetired):
        return "could not fetch (route retired)"
    return "could not fetch"


@dataclass
class _ArticleSearch:
    """Only articles reached by several citations need to retain text for a second question."""

    shared: bool = False
    body: tuple[ArticleText | None, str] | None = None
    files: tuple[_SupplementReport, list[str], Iterator[str]] | None = None

    def fulltext(
        self, epmc: EuropePmcClient, bioc: PmcBiocClient, pmcid: str | None, is_open: bool | None
    ) -> tuple[ArticleText | None, str]:
        if self.body is None:
            self.body = _ask_fulltext(epmc, bioc, pmcid, is_open)
        return self.body


def _search_quotes(
    quotes: list[StudyRow],
    *,
    article: ArticleText | None,
    abstract: str | None,
    supplements: bool | None,
    epmc: EuropePmcClient,
    pmcid: str | None,
    is_open: bool | None,
    subject: str,
    result: LiteratureResult,
    regex_timeout: float,
    search: _ArticleSearch,
    supplement_max_bytes: int,
    supplement_read_seconds: float,
    preprint_id: str | None = None,
) -> tuple[int | None, str | None]:
    body = article.text if article else None
    text = body or abstract
    source = "fulltext" if body else "abstract" if abstract else None

    def files_to_search() -> Iterator[str]:
        if supplements is not True:
            return
        # The body is matched before this generator starts. Nothing about an earlier
        # citation's search should be attributed to a row settled by its body alone.
        if search.files is not None and is_open is True:
            report, saved, files = search.files
        else:
            report = _SupplementReport(
                remaining=supplement_max_bytes, budget=_ReadingBudget(reading=supplement_read_seconds)
            )
            files = report.texts(epmc, pmcid=pmcid, preprint_id=preprint_id, is_open=is_open, article=article)
            saved = []
        report.budget.worker = worker
        result._supplement_reports[subject] = report
        if search.shared and is_open is True:
            # Replay the prefix, then resume the same iterator only if this citation
            # needs more. Forwarding via yield from files would close it on an early hit.
            search.files = report, saved, files
            yield from saved
            for document in files:
                saved.append(document)
                yield document
        else:
            yield from files

    # A shared preprint iterator can pause on a hit. Keep its clocks, never a waiting child.
    with closing(_BoundedWorker()) as worker:
        found = _quotes_found(
            quotes,
            text=text,
            article=article if body else None,
            files=files_to_search(),
            regex_timeout=regex_timeout,
            stop_on_hits=bool(preprint_id and not pmcid),
        )
    report = result._supplement_reports.get(subject)
    if body and report and report.searched and not report.unread and not report.pending_preprint_files:
        source = "supplement"
    return found, source


def _needs_quote_refresh(row: LiteratureRow, *, count: int, digest: str) -> bool:
    """Does this pin need the full lookup, beyond the independent body retry?"""
    return not quote_pin_is_current(row, count=count, digest=digest)


def _needs_reask(row: LiteratureRow, *, rederive: bool) -> bool:
    """A pinned row whose fulltext question is still open (RM258).

    A weaker search may have reached only an abstract, or no text at all. Explicit
    re-derivation reopens those searches too, so the remedy can restore a body.
    A null status without a fulltext match predates the column and gets one request.
    A null status beside a fulltext match already has an answer. A refusal, including
    a retired route, is definite. Only an open quote needs another body attempt.
    """
    if rederive:
        return True
    if row.fulltext_status is None:
        return row.quote_source not in ("fulltext", "supplement")
    return row.fulltext_status == UNREACHABLE and row.quotes_checked() < (row.quotes_authored or 0)


def _lookup_with_backfill(
    epmc: EuropePmcClient, wanted: list[str], backfill: dict[str, LiteratureRow], fetched_at: str
) -> dict[str, EuropePmcRecord]:
    """Fill spare places in the final required batch. Only a required lookup can fail the pass."""
    if not wanted:
        return {}
    if not backfill or not hasattr(epmc, "batch_size"):
        return epmc.lookup(wanted)
    size = epmc.batch_size
    check_batch_size(type(epmc).__name__, size)
    remainder = len(wanted) % size
    if not remainder:
        return epmc.lookup(wanted)

    complete, last = wanted[:-remainder], wanted[-remainder:]
    indexed = epmc.lookup(complete) if complete else {}
    pins = list(backfill)[: size - remainder]
    try:
        shared = epmc.lookup(last + pins)
    except LiteratureUnavailable:
        # The failure could be specific to an incidental PMID. Keep the earlier batches and ask
        # only what this pass needs. That lookup has the usual outage contract.
        shared = epmc.lookup(last)
    else:
        for pmid in pins:
            if shared.get(pmid, {}).get("supplementary_files") is True:
                backfill[pmid].supplementary_files = True
                backfill[pmid].fetched_at = fetched_at
    indexed.update(shared)
    return indexed


def enrich_literature(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    check_fulltext: bool = True,
    check_doi: bool = True,
    regex_timeout: float = DEFAULT_REGEX_TIMEOUT,
    supplement_max_bytes: int = DEFAULT_SUPPLEMENT_MAX_BYTES,
    supplement_read_seconds: float | None = None,
    rederive: bool = False,
    write: bool = True,
    eutils: EutilsClient | None = None,
    europepmc: EuropePmcClient | None = None,
    crossref: CrossrefClient | None = None,
    bioc: PmcBiocClient | None = None,
) -> LiteratureResult:
    """Fill `literature.csv` from the citations a module makes.

    **`studies.csv` is one citation site of several** (RM47, RM132): `MeasureBinRow.pmid` grounds the
    threshold its row states, and `PharmVariantRow.pmid` grounds the drug/genotype claim its row
    makes — a claim `studies.csv` cannot ground, because a study row attaches to the whole variant. A
    module whose only citations come from those tables is enriched exactly like one with a
    `studies.csv`; reading fewer than all the sites would leave the rest unchecked, which is worse
    than the honest gap the columns replaced. The kinds come from the compiler's own derived registry
    through `load_citing_rows`/`table_citations`, so a kind that gains the column is read here with no
    edit to this tier.

    Existing rows are authoritative and merged, never clobbered — the same rule `enrich()` applies to
    `resolution.csv`, with the same consequence: to regenerate after a machinery change you must delete
    the file first. **That includes the licence columns** (RM46): rows written before 0.6 carry no
    `license`, and re-running will not back-fill them, because merge-not-clobber cannot tell an
    absent value from a curator's deliberate blank. Delete the sidecar to re-derive licence terms.
    Cited pins with an unknown `supplementary_files` flag can share a PMID lookup the pass is
    already making. Only positive supplement evidence fills the flag (RM496). Use `rederive=True`
    to repeat a pinned quote search within `supplement_max_bytes`, keeping identifiers and terms.
    `supplement_read_seconds` overrides the client's per-article parsing budget (120 s by default).

    Offline the pass skips fetching with a warning. There is no offline literature snapshot.
    It reads the same pin as the compiler, compares titles and withholds verdicts whose count
    or locator digest no longer describes the current rows. Online those rows are refreshed.

    **Three checks are attested on the way out** (`_attest`), the offline return included: a run that
    did not put a question has to say so, or the manifest cannot tell it from a run that put one and
    found nothing.
    """
    if supplement_max_bytes < 1:
        raise LiteratureEnrichmentError("supplement_max_bytes must be positive")
    # A client with no question to answer need not expose any registry operations.
    limits = europepmc if isinstance(europepmc, EuropePmcClient) else None
    if supplement_read_seconds is None:
        supplement_read_seconds = (
            limits.supplement_read_seconds if limits else DEFAULT_SUPPLEMENT_READ_SECONDS
        )
    if not 0 < supplement_read_seconds <= _MAX_SECONDS:
        raise LiteratureEnrichmentError(
            f"supplement_read_seconds must be positive and finite, at most {_MAX_SECONDS:,} seconds"
        )
    if limits and not 0 < limits.supplement_seconds <= _MAX_SECONDS:
        raise LiteratureEnrichmentError(
            f"supplement_seconds must be positive and at most {_MAX_SECONDS:,} seconds"
        )
    if not 0 < regex_timeout <= _MAX_SECONDS:
        raise LiteratureEnrichmentError(
            f"regex_timeout must be positive and at most {_MAX_SECONDS:,} seconds"
        )
    spec_dir = Path(spec_dir)
    # `studies.csv` stays a plain join: it is an AUTHORED table and lives in the spec root, and
    # `sidecar_path` is for the machine-written files RM49 allowed under `derived/`.
    studies_path = spec_dir / "studies.csv"
    # Through the resolver, never joined by hand (RM99): a module keeping its sidecars under
    # `derived/` (RM49) has this file there, and a pass with its own literal would read the split copy
    # and write a flat one, leaving the module with both -- the collision RM49 made an error rather
    # than a preference. `@sidecar-name-and-place`: write to the file you read.
    output_path = sidecar_path(spec_dir, "literature.csv", error=LiteratureEnrichmentError)

    studies: list[StudyRow] = []
    if studies_path.exists():
        studies, errors, _ = load_csv_rows(studies_path, StudyRow, "studies.csv")
        if errors:
            raise LiteratureEnrichmentError(f"studies.csv is invalid: {errors[0]}")
    # The table pointers, through the compiler's own loader: importing its private citing-kind tuple
    # or keeping a second list of the kinds here is the RM41 shape, and the copy goes stale the next
    # time a model declares a `pmid`. Its `ValueError` is re-raised as this pass's own error so a bad
    # citing row is diagnosed the way a bad `studies.csv` two lines above already is, rather than
    # tracebacking out of the CLI.
    try:
        citing_rows = load_citing_rows(spec_dir)
    except ValueError as exc:
        raise LiteratureEnrichmentError(f"a citing table is invalid: {exc}") from exc
    table_pmids = table_citations(citing_rows)
    # A `pmid=NONE` row cites by DOI alone (RM336): a citation, so the module is not citation-free, and
    # one no PubMed lookup below can reach, so it is counted apart and said in the records.
    cited_by_doi_only = sum(
        1
        for row in [*studies, *(r for rows in citing_rows.values() for r in rows)]
        if (pmid := _citing_pmid(row)) and not extract_pmids(pmid)
    )
    if not studies and not table_pmids and not cited_by_doi_only:
        raise LiteratureEnrichmentError(
            f"no citations in {spec_dir} — the literature pass checks the citations a module makes, "
            f"and this one has neither studies.csv rows nor a `pmid` on any binning or "
            f"pharm_variants row."
        )

    existing: dict[RowKey, LiteratureRow] = {}
    if output_path.exists():
        rows, errors, _ = load_csv_rows(output_path, LiteratureRow, "literature.csv")
        if errors:
            raise LiteratureEnrichmentError(f"existing literature.csv is invalid: {errors[0]}")
        for row in rows:
            existing[merge_key(row)] = row

    citations = _citations(studies, table_pmids)
    authored_total = sum(
        1 for rows in citations.values() for s in rows if s.provenance_quote or s.provenance_regex
    )
    # A `pmid=NONE` row cites by DOI alone (RM336), so `_citations` has no key for it and its quote is
    # in none of the counts above. Counted apart so the record never says "no quote on any citation"
    # about a module carrying one. Online, the DOI is the key it is asked about instead (RM349).
    without_pmid = sum(
        1 for s in studies if not extract_pmids(s.pmid) and (s.provenance_quote or s.provenance_regex)
    )
    doi_cited = _doi_only_citations(studies, citing_rows)

    if offline:
        logger.warning(
            "Literature enrichment skipped: --offline and there is no offline PubMed/Europe PMC "
            "snapshot. Any existing literature.csv is kept as the pin; compiles stay reproducible."
        )
        out = sorted(existing.values(), key=lambda r: int(r.pmid))
        # Even re-emitting unchanged rows would upgrade a legacy header without asking anything.
        offline_result = LiteratureResult(
            rows=out,
            mode=mode,
            skipped_offline=True,
            sources=sorted({r.source for r in out if r.source}),
            cited=sorted(citations, key=int),
            quotes_authored=authored_total,
            quotes_without_pmid=without_pmid,
            citations_without_pmid=cited_by_doi_only,
            fulltext_requested=check_fulltext,
        )
        _tally_quotes(offline_result, citations)
        _tally_titles(offline_result, studies)
        _report_overrides(offline_result, citations, spec_dir=spec_dir)
        return _attest(
            offline_result, spec_dir, write=write, check_fulltext=check_fulltext, check_doi=check_doi
        )

    # **A pin whose quote count no longer matches `studies.csv` is re-fetched (RM277).** The row's own
    # input changed, so it describes a different set of quotes: its `quotes_found` cannot be paired
    # with the new count (`_tally_quotes` reads exactly that mismatch as "unexamined"), and rewriting
    # the count alone would attach the old verdict to the new quotes. Re-deriving the row is the
    # corrected derivation, and it is what makes the compiler's `quote_counter_stale` remedy, "re-run
    # the literature pass", true. Offline has returned above and keeps the pin.
    # RM809: the same count can describe different quotes. An older pin cannot identify
    # its locators, so fetch it once too. For an empty set only the summary needs backfilling.
    digests = {pmid: quote_digest(group) for pmid, group in citations.items()}
    stale_pins = {
        row.pmid
        for row in existing.values()
        if row.pmid in citations
        and _needs_quote_refresh(row, count=_quote_count(citations[row.pmid]), digest=digests[row.pmid])
    }
    # A summary-only pin from --no-fulltext has no verdict to misattribute.
    # Its PMCID still permits a body retry if PubMed withholds today's summary,
    # and its supplement flag can share a batch even while verdicts are deferred.
    # A title saved during an outage cannot supply a count-only pin's missing PMCID.
    deferred = {
        row.pmid: row
        for row in existing.values()
        if row.pmid in stale_pins
        and row.pmcid
        and row.title
        and row.quotes_authored == _quote_count(citations[row.pmid])
        and row.quote_digest is None
        and row.quotes_found is None
        and row.fulltext_status is None
    }
    if stale_pins and check_fulltext:
        logger.info(
            "Literature: re-fetching %d pinned citation(s) with changed or unverified locators: %s",
            len(stale_pins),
            examples(sorted(stale_pins, key=int)),
        )
    # Against the rows rather than the dict's keys, which are merge-key tuples and not bare PMIDs.
    have = {row.pmid for row in existing.values()} - stale_pins
    # With the check switched off, keep stale verdicts out of both refresh and incidental
    # backfill. The tally still compares the stored locators with today's study rows.
    # A summary can supply the title and clear a count after the last quote goes.
    wanted = [pmid for pmid in citations if pmid not in have and (check_fulltext or pmid not in stale_pins)]
    # A missing source flag is independent of the pinned body, quote counts and identifiers.
    backfill = {
        row.pmid: row
        for row in existing.values()
        if (row.pmid in have or (not check_fulltext and row.pmid in deferred))
        and row.pmid in citations
        and row.supplementary_files is None
    }
    fetched_at = now_utc_iso()
    result = LiteratureResult(
        rows=list(existing.values()),
        mode=mode,
        cited=sorted(citations, key=int),
        quotes_authored=authored_total,
        # Set here, before the coverage line is logged, so the log carries the DOI-only clause (RM349).
        quotes_without_pmid=without_pmid,
        citations_without_pmid=cited_by_doi_only,
        fulltext_requested=check_fulltext,
    )

    # A check inside the fetch loop missed all 3,668 pinned quotes on the four S54 modules.
    # Store the summary once and compare after merging, even offline. An old pin without
    # locators needs no body or identifier refresh. Batch its title with the other summaries
    # so it costs no extra round trip when there is space in an existing request.
    titled = [
        row.pmid
        for row in existing.values()
        if row.pmid in citations
        and (
            (row.pmid in have and row.quote_digest is None and not row.quotes_authored)
            or (
                not check_fulltext
                and (
                    (not row.title and row.exists is not False)
                    or (row.pmid in stale_pins and not _has_quote(citations[row.pmid]))
                )
            )
        )
    ]
    # A current pin can still have an unanswered body request. Plan those retries
    # independently of summary requests, including when no citation needs a lookup.
    reask = [
        row
        for row in sorted(existing.values(), key=lambda r: int(r.pmid))
        if check_fulltext
        and row.pmid in have
        and row.pmid in citations
        and _has_quote(citations[row.pmid])
        and _needs_reask(row, rederive=rederive)
    ]
    # The citations by DOI alone (RM349): Crossref for existence, Europe PMC for the text. Nothing about
    # them is pinned (see `DoiCitation`), so an online run asks again whenever it has a question.
    ask_dois = bool(doi_cited) and (
        check_doi or (check_fulltext and any(_has_quote(rows) for rows in doi_cited.values()))
    )
    result.doi_citations = [
        DoiCitation(doi=key, quotes_authored=_quote_count(doi_cited[key])) for key in sorted(doi_cited)
    ]
    unanswered: list[str] = []
    if wanted or titled or ask_dois or reask:
        owned_eutils = eutils is None
        client = eutils or EutilsClient()
        summaries: dict[str, JsonDict] = {}
        try:
            if wanted or titled:
                summaries = client.esummary("pubmed", wanted + titled)
        except EutilsError as exc:
            raise LiteratureUnavailable(f"PubMed could not be reached: {exc}") from exc
        finally:
            if owned_eutils:
                client.close()

        # A withheld summary cannot replace a pin, even one due for a new quote count.
        # Keep the cited set intact so the attestation still counts unanswered questions.
        unanswered = sorted(set(wanted + titled) - summaries.keys(), key=int)
        if unanswered:
            logger.warning(
                "PubMed left %d PMID(s) unanswered: %s. No new literature row for them. "
                "Re-run the pass to retry.",
                len(unanswered),
                examples(unanswered),
            )
            wanted = [pmid for pmid in wanted if pmid in summaries]
            titled = [pmid for pmid in titled if pmid in summaries]
            # Fulltext retries and supplement backfills use the pin independently of its title.
            if check_fulltext:
                reask.extend(deferred[key] for key in unanswered if key in deferred)
        title_backfill = set(titled)
        for row in result.rows:
            if row.pmid in title_backfill:
                row.title = bibliographic(summaries[row.pmid])["title"]
                if not _has_quote(citations[row.pmid]):
                    if row.quotes_authored:
                        row.quotes_found = row.quote_source = row.fulltext_status = None
                    row.quotes_authored = 0
                    row.quote_digest = digests[row.pmid]

        owned_epmc = europepmc is None
        epmc = europepmc or EuropePmcClient()
        owned_crossref = crossref is None
        crossref = crossref or CrossrefClient()
        # A caller's client may carry an earlier run's 410; only one met from here on is this run's (RM446).
        crossref_mark = retired_mark(crossref)
        # On the E-utilities gate, which outlives the esummary client above: one NCBI budget.
        owned_bioc = bioc is None
        bioc = bioc or PmcBiocClient(gate=client.gate)
        try:
            # A repeat search can lose the body to a definite 404. Ask for its fallback
            # abstract separately so an optional lookup cannot fail the required batch.
            for retry_row in reask:
                backfill.pop(retry_row.pmid, None)
            indexed = _lookup_with_backfill(epmc, wanted, backfill, fetched_at)
            fallback_unanswered = False
            if reask:
                try:
                    indexed.update(epmc.lookup([row.pmid for row in reask]))
                except LiteratureUnavailable:
                    # A pinned PMCID still lets us ask for the body. If that fails too,
                    # the missing abstract cannot disprove an earlier hit.
                    fallback_unanswered = True
            # A PMID and a DOI-only citation can lead to the same PMCID. Resolve identities
            # first so only shared articles keep their documents. Each row still gets a
            # verdict about its own quotes, even when both share a single failed download.
            doi_records = {
                key: _doi_record(epmc, key)
                for key in sorted(doi_cited)
                if check_fulltext and _has_quote(doi_cited[key])
            }
            identifiers = {key: _identifiers(summaries.get(key, {})) for key in wanted}
            pmcids = {
                key: identifiers[key].get("pmcid") or indexed.get(key, {}).get("pmcid") for key in wanted
            }
            frequencies = Counter(pmcids.values())
            frequencies.update(row.pmcid for row in existing.values() if row.pmid in have)
            frequencies.update(
                record.get("pmcid") or record.get("preprint_id")
                for record, _ in doi_records.values()
                if record
            )
            shared = {
                key: _ArticleSearch(shared=True) for key, count in frequencies.items() if key and count > 1
            }
            # Index replacements once. A first run after upgrade can refresh every pin.
            merged = {row.pmid: row for row in result.rows}
            for pmid in wanted:
                summary = summaries[pmid]
                exists = not is_missing(summary)
                ids = identifiers[pmid]
                epmc_record = indexed.get(pmid, {})
                doi = ids.get("doi") or epmc_record.get("doi")
                pmcid = pmcids[pmid]
                previous = existing.get(key_of(cell_key(LiteratureRow, "pmid", pmid)))
                # Costs no request: the title arrived in the same `esummary` response that answered
                # existence. Outside the `check_fulltext` guard deliberately — this compares the quote
                # against metadata already held, so it answers even for a paywalled article whose
                # fulltext was never retrievable, which is where the defect hides. A failed body
                # refresh still contributes the title without replacing the earlier verdict.
                title = bibliographic(summary)["title"]
                if previous is not None and title:
                    previous.title = title
                supplements = epmc_record.get("supplementary_files")
                if supplements is None and previous is not None:
                    supplements = previous.supplementary_files
                is_open = epmc_record.get("is_open_access") if epmc_record else None
                # Verbatim from Europe PMC; rights derived at read time so a mapping correction
                # reaches rows already written (`licensing.article_terms`).
                license_name = epmc_record.get("license") if epmc_record else None
                terms = article_terms(license_name)

                # Nothing is tallied in this loop, and that is the rule rather than a preference:
                # every count this pass reports is taken afterwards over `subject_rows`, so the
                # `strict` gates, the CLI report and the attestation cannot end up reading three
                # different sets. A citation already pinned in `literature.csv` is not fetched here,
                # so a count made in this loop is a count of *this run's requests* — which made the
                # existence gate, the identifier cross-check and the record disagree with each other
                # depending on the order two runs happened in.

                # Crossref checks the **authored** DOI in preference to the derived one. Checking the
                # registry's own DOI would be circular — it exists by construction, since the registry
                # just handed it over. The authored cell is the one nobody has verified, and it is the
                # only one that exists at all for a citation PubMed does not index (a preprint, book or
                # dataset), which is the case this whole client is here for.
                target_doi = _doi_to_check(citations[pmid], doi)
                doi_exists: bool | None = None
                if check_doi and target_doi:
                    doi_exists = crossref.exists(target_doi)

                quotes = [s for s in citations[pmid] if s.provenance_quote or s.provenance_regex]
                found: int | None = None
                quote_source: str | None = None
                fulltext_status: str | None = None
                if check_fulltext and quotes:
                    # PMC serves an author manuscript for text mining where Europe PMC calls it
                    # closed or fails on it (RM257, S110). Any PMCID qualifies: an article outside
                    # the service's set costs one paced request answering "no copy". How the question
                    # ended is recorded, so an outage is asked again rather than pinned (RM258).
                    search = shared.get(pmcid or "", _ArticleSearch())
                    article, fulltext_status = search.fulltext(epmc, bioc, pmcid, is_open)
                    supplements = _supplement_flag(supplements, article)
                    found, quote_source = _search_quotes(
                        quotes,
                        article=article,
                        abstract=epmc_record.get("abstract"),
                        supplements=supplements,
                        epmc=epmc,
                        pmcid=pmcid,
                        is_open=is_open,
                        subject=pmid,
                        result=result,
                        regex_timeout=regex_timeout,
                        search=search,
                        supplement_max_bytes=supplement_max_bytes,
                        supplement_read_seconds=supplement_read_seconds,
                    )
                    if article is not None and article.text:
                        result.fulltext_checked.append(pmid)
                    elif quote_source == "abstract":
                        # Fall back to the abstract, which Europe PMC serves for paywalled records
                        # too. A HIT here is as conclusive as one in the body; a MISS is not, because
                        # the body was never searched — which is what `quote_source` records, and why
                        # this row still counts as unchecked below.
                        result.abstract_checked.append(pmid)
                    report = result._supplement_reports.get(pmid)
                    # Bind a fresh search even if some texts were unreachable. A stale
                    # pin, in contrast, keeps its prior verdict until the search finishes
                    # or every locator has a hit. Neither case needs a completeness column.
                    if found != len(quotes) and (
                        fulltext_status == UNREACHABLE
                        or (previous is not None and report and report.retry_download)
                    ):
                        result._retry_quotes.append(pmid)
                        if previous is not None:
                            previous.quote_digest = None
                            continue
                # What the retrieved text settled is tallied once, after the loop, over every row —
                # see `_tally_quotes`. The per-row facts it reads (`quotes_authored`, `quotes_found`,
                # `quote_source`) are written right here, so the tally is the same arithmetic applied
                # to merged rows as well as fresh ones.
                fresh = LiteratureRow(
                    pmid=pmid,
                    doi=doi,
                    pmcid=pmcid,
                    exists=exists,
                    is_open_access=is_open,
                    supplementary_files=supplements,
                    license=license_name,
                    share_alike=terms.share_alike,
                    commercial_use=terms.commercial_use,
                    redistribution=terms.redistribution,
                    quotes_authored=len(quotes),
                    quotes_found=found,
                    quote_source=quote_source,
                    fulltext_status=fulltext_status,
                    doi_exists=doi_exists,
                    # Which DOI that verdict is about. Without it the pin cannot say, and a
                    # re-run pairs the stored answer with whatever the author writes next.
                    doi_checked=target_doi if doi_exists is not None else None,
                    quote_digest=digests[pmid] if check_fulltext or not quotes else None,
                    title=title,
                    # PubMed is the row's source: it decides existence and supplies the
                    # identifiers. Europe PMC contributes `is_open_access` and the fulltext, but
                    # it cannot originate a row (it silently omits ids it does not know), so it
                    # is not a `source` in the sense the other sidecars use the word.
                    source="pubmed",
                    status="resolved" if exists else "not_found",
                    fetched_at=fetched_at,
                )
                if previous is not None:
                    # Refreshing the search must not erase a pinned licence or reinterpret
                    # a curator's deliberate blank. A manual identifier is their claim too.
                    fresh.license = previous.license
                    fresh.share_alike = previous.share_alike
                    fresh.commercial_use = previous.commercial_use
                    fresh.redistribution = previous.redistribution
                    if previous.source != _REGISTRY_SOURCE:
                        fresh = previous.model_copy(
                            update=fresh.model_dump(
                                include={
                                    "title",
                                    "quote_digest",
                                    "quotes_authored",
                                    "quotes_found",
                                    "quote_source",
                                    "fulltext_status",
                                    "supplementary_files",
                                    "fetched_at",
                                }
                            )
                        )
                merged[pmid] = fresh
            result.rows = list(merged.values())
            # A pin can acquire a positive flag in the shared lookup. The retry reads the
            # updated row, but acquiring that flag never reopens a pin on its own.
            # **Pinned rows whose fulltext question never got an answer are asked that one question again
            # (RM258).** Everything else on the row stays merged, since answered is per field
            # (`@answered-is-not-absent`): existence, identifiers and the licence were answered, and dropping
            # them to get a retry is the refused repair. Only rows with a quote to check, and only when this run
            # checks fulltext at all.
            # Rewrite only where the answer changed the row. An answer overwrites the quote counts,
            # `quote_source` and the status; a request that fails again leaves the row as it was,
            # marked `unreachable`, so the next run asks again.
            for row in reask:
                record = indexed.get(row.pmid, {})
                pmcid = row.pmcid or record.get("pmcid")
                is_open = (
                    row.is_open_access if row.is_open_access is not None else record.get("is_open_access")
                )
                search = shared.get(pmcid or "", _ArticleSearch())
                article, status = search.fulltext(epmc, bioc, pmcid, is_open)
                # A failed retry cannot invalidate evidence about these same locators.
                # Only a pin already awaiting its body will retry on the next plain lap.
                if status == UNREACHABLE or (article is None and fallback_unanswered):
                    if _needs_reask(row, rederive=False):
                        result._retry_quotes.append(row.pmid)
                    else:
                        result._body_failures.append(row.pmid)
                    continue
                supplements = _supplement_flag(
                    record.get("supplementary_files")
                    if row.supplementary_files is None
                    else row.supplementary_files,
                    article,
                )
                quotes = [s for s in citations[row.pmid] if s.provenance_quote or s.provenance_regex]
                found, source = _search_quotes(
                    quotes,
                    article=article,
                    abstract=record.get("abstract"),
                    supplements=supplements,
                    epmc=epmc,
                    pmcid=pmcid,
                    is_open=is_open,
                    subject=row.pmid,
                    result=result,
                    regex_timeout=regex_timeout,
                    search=search,
                    supplement_max_bytes=supplement_max_bytes,
                    supplement_read_seconds=supplement_read_seconds,
                )
                if article is not None and article.text:
                    result.fulltext_checked.append(row.pmid)
                elif source == "abstract":
                    result.abstract_checked.append(row.pmid)
                report = result._supplement_reports.get(row.pmid)
                # Explicit re-derivation protects the current verdict on outage. When
                # an automatic body retry succeeds, pin its hits and close that retry.
                if (
                    report
                    and report.retry_download
                    and found != len(quotes)
                    and (rederive or row.quote_digest is None)
                ):
                    continue
                update: dict[str, object] = {
                    "fulltext_status": status,
                    "supplementary_files": supplements,
                    "quote_source": source,
                    "quotes_found": found,
                    "quote_digest": digests[row.pmid],
                }
                if all(getattr(row, name) == value for name, value in update.items()):
                    continue
                healed = row.model_copy(update={**update, "fetched_at": fetched_at})
                result.rows = [healed if r.pmid == row.pmid else r for r in result.rows]
            if ask_dois:
                result.doi_citations = [
                    _check_doi_citation(
                        key,
                        doi_cited[key],
                        crossref=crossref,
                        epmc=epmc,
                        bioc=bioc,
                        check_doi=check_doi,
                        check_fulltext=check_fulltext,
                        result=result,
                        lookup=doi_records.get(key, (None, "absent")),
                        shared=shared,
                        supplement_max_bytes=supplement_max_bytes,
                        supplement_read_seconds=supplement_read_seconds,
                        regex_timeout=regex_timeout,
                    )
                    for key in sorted(doi_cited)
                ]
            result.crossref_unanswered = withheld_reason(crossref, since=crossref_mark)
        finally:
            if owned_epmc:
                epmc.close()
            if owned_crossref:
                crossref.close()
            if owned_bioc:
                bioc.close()

    _tally_titles(result, studies)
    result.rows.sort(key=lambda r: int(r.pmid))
    result.fulltext_checked = sorted(set(result.fulltext_checked), key=int)
    result.sources = sorted({r.source for r in result.rows if r.source})
    # Every tally runs here, once, over the sorted subject rows — so each list is ordered by PMID
    # rather than by whatever order the fetch took, and the gates below refuse on exactly what the
    # attestation records.
    _tally_existence(result, citations)
    # A DOI no registration agency knows is a cited DOI that does not resolve, whichever kind of row
    # cites it (RM349), so the `strict` gate and the report below name it with the others.
    # Both sides by `doi_key` (RM363): the PubMed path records the registry's DOI as the registry spells it.
    missing = {doi_key(doi) for doi in result.doi_missing}
    result.doi_missing += [
        c.doi for c in result.doi_citations if c.exists is False and doi_key(c.doi) not in missing
    ]
    _tally_quotes(result, citations)
    _report_overrides(result, citations, spec_dir=spec_dir)
    for row in result.subject_rows:
        prior = existing.get(merge_key(row))
        if (
            prior
            and prior.quotes_found is not None
            and (
                prior.quote_digest == row.quote_digest
                if prior.quote_digest is not None
                else prior.quotes_authored == row.quotes_authored
            )
            and (row.quotes_found is None or prior.quotes_found > row.quotes_found)
        ):
            after = row.quotes_found if row.quotes_found is not None else "unknown"
            result._lower_counts.append(f"{row.pmid} ({prior.quotes_found} to {after})")
    _compare_identifiers(result, citations)
    logger.info("Literature: %s", result.coverage)

    if mode == "strict" and unanswered:
        raise LiteratureUnavailable(
            f"strict literature enrichment: PubMed left {len(unanswered)} PMID(s) unanswered: "
            f"{examples(unanswered)}. Retry the pass."
        )
    if mode == "strict" and result.missing:
        raise LiteratureEnrichmentError(
            f"strict literature enrichment: PubMed has no record of {len(result.missing)} cited "
            f"PMID(s): {result.missing}. Either the identifier is a typo or the article was pulled "
            f"from the index; both mean the row's grounding evidence does not resolve. Fix the "
            f"citation, or enrich with mode='best_effort' to record it as a warning."
        )
    if mode == "strict" and result.doi_missing:
        raise LiteratureEnrichmentError(
            f"strict literature enrichment: Crossref has no record of {len(result.doi_missing)} "
            f"cited DOI(s): {result.doi_missing}. A DOI that does not resolve is a citation that "
            f"cannot be followed."
        )
    if mode == "strict" and result.doi_conflicts:
        raise LiteratureEnrichmentError(
            f"strict literature enrichment: {len(result.doi_conflicts)} authored DOI(s) disagree with "
            f"the registry: {[str(c) for c in result.doi_conflicts]}. One of the two identifiers "
            f"points at the wrong paper."
        )
    if mode == "strict" and result.pmcid_conflicts:
        raise LiteratureEnrichmentError(
            f"strict literature enrichment: {len(result.pmcid_conflicts)} authored PMC id(s) disagree "
            f"with PubMed's for the same record: {[str(c) for c in result.pmcid_conflicts]}. One of "
            f"the two identifiers points at the wrong paper."
        )
    # A skipped refresh alone must leave even a pre-0.17 CSV byte-for-byte intact.
    upgrade_header = False
    if write and check_fulltext and not authored_total and output_path.is_file():
        with output_path.open(encoding="utf-8-sig", newline="") as stream:
            upgrade_header = next(csv.reader(stream), []) != _FIELDNAMES
    if write and (wanted or titled or reask or upgrade_header):
        _write_literature_csv(result.rows, output_path)
    if write and not (wanted or titled or reask or ask_dois or unanswered or upgrade_header):
        # A fully pinned lap can still follow an authored edit. Keep the old timestamp
        # only for a valid attestation over these bytes with the same check results.
        path = sidecar_path(spec_dir, VERIFICATION_JSON, error=LiteratureEnrichmentError)
        if path.is_file():
            try:
                doc = read_verification(path)
            except (OSError, ValueError):
                pass  # record_verification diagnoses and replaces an unreadable document.
            else:
                records = _verification_records(result, check_fulltext=check_fulltext, check_doi=check_doi)
                prior_checks = {r.check: r for r in doc.records}

                def unchanged(record: VerificationRecord) -> bool:
                    previous_check = prior_checks.get(record.check)
                    if previous_check is None:
                        return False
                    # A pin records the hits but cannot distinguish a partial supplement
                    # search from one never started. Keep the original, more precise detail
                    # when the actual verdict, subjects, counts and witnesses still agree.
                    omitted = {"checked_at"}
                    if record.check == "provenance_quote" and any(
                        row.supplementary_files is True for row in result.fulltext_misses
                    ):
                        omitted.add("detail")
                    return record.model_dump(exclude=omitted) == previous_check.model_dump(exclude=omitted)

                if attestation_failure(doc, module_binding(authored_input_entries(spec_dir))) is None and all(
                    unchanged(record) for record in resolve_witnesses(records, spec_dir)
                ):
                    return result
    return _attest(result, spec_dir, write=write, check_fulltext=check_fulltext, check_doi=check_doi)


def _doi_only_citations(
    studies: list[StudyRow], citing_rows: dict[str, list[BaseModel]]
) -> dict[str, list[StudyRow]]:
    """`doi_key -> [study rows citing it]` for the rows citing by DOI alone (`pmid=NONE`, RM336, RM349).

    `_citations`' shape, keyed on the DOI because that is the only identifier such a row carries: two
    spellings of one DOI (bare, or a doi.org URL in another case) are one citation (`spelling.doi_key`,
    RM336's duplicate key). A citing-table row maps to an empty list, as there: it is a citation to
    check for existence, with no quote. The predicate is the one `cited_by_doi_only` counts with.
    """
    out: dict[str, list[StudyRow]] = {}
    for study in studies:
        if study.pmid and not extract_pmids(study.pmid) and study.doi:
            out.setdefault(doi_key(study.doi), []).append(study)
    for rows in citing_rows.values():
        for row in rows:
            doi = getattr(row, "doi", None)
            if (pmid := _citing_pmid(row)) and not extract_pmids(pmid) and doi:
                out.setdefault(doi_key(doi), [])
    return out


def _quote_count(studies: list[StudyRow]) -> int:
    return sum(1 for s in studies if s.provenance_quote or s.provenance_regex)


def _check_doi_citation(
    doi: str,
    studies: list[StudyRow],
    *,
    crossref: "CrossrefClient",
    epmc: "EuropePmcClient",
    bioc: "PmcBiocClient",
    check_doi: bool,
    check_fulltext: bool,
    regex_timeout: float,
    result: LiteratureResult,
    lookup: tuple[EuropePmcRecord | None, str],
    shared: dict[str, _ArticleSearch],
    supplement_max_bytes: int,
    supplement_read_seconds: float,
) -> DoiCitation:
    """The two questions for one DOI-only citation (RM349): does the DOI exist, and is the quote there.

    Existence is Crossref's `work`, so the answer names the work it found (`@existence-not-identity`).
    The quote is matched as a PMID's is: against the full text when one is retrieved, else against the
    abstract, where a hit settles and a miss does not. Never writes a PubMed id anywhere, even where
    Europe PMC's record carries one (RM263 reports; it never fills).
    """
    work = crossref.work(doi) if check_doi else CrossrefWork(exists=None)
    quotes = [s for s in studies if s.provenance_quote or s.provenance_regex]
    found: int | None = None
    quote_source: str | None = None
    status: str | None = None
    record: EuropePmcRecord | None = None
    article: ArticleText | None = None
    if check_fulltext and quotes:
        record, status = lookup
        info: EuropePmcRecord = record or {}
        search = shared.get(info.get("pmcid") or info.get("preprint_id") or "", _ArticleSearch())
        if record:
            article, status = _ask_doi_fulltext(epmc, bioc, doi=doi, record=record, search=search)
        found, quote_source = _search_quotes(
            quotes,
            article=article,
            abstract=info.get("abstract"),
            supplements=_supplement_flag(info.get("supplementary_files"), article),
            epmc=epmc,
            pmcid=info.get("pmcid"),
            preprint_id=info.get("preprint_id"),
            is_open=info.get("is_open_access"),
            subject=doi,
            result=result,
            regex_timeout=regex_timeout,
            search=search,
            supplement_max_bytes=supplement_max_bytes,
            supplement_read_seconds=supplement_read_seconds,
        )
    return DoiCitation(
        doi=doi,
        exists=work.exists,
        crossref_asked=check_doi,
        title=work.title,
        agency=work.agency,
        quotes_authored=len(quotes),
        quotes_found=found,
        quote_source=quote_source,
        fulltext_status=status,
        europepmc_id=record.get("id") if record else None,
        supplementary_files=_supplement_flag(record.get("supplementary_files") if record else None, article),
        license=record.get("license") if record else None,
    )


def _supplement_flag(flag: bool | None, article: ArticleText | None) -> bool | None:
    """Positive evidence in either source wins. Only an explicit negative rules out supplements."""
    if article is None or article.supplementary_files is None or flag is True:
        return flag
    return article.supplementary_files


def _doi_record(epmc: EuropePmcClient, doi: str) -> tuple[EuropePmcRecord | None, str]:
    """Keep an unanswered lookup distinct from an absent record before grouping articles."""
    try:
        return epmc.record_for_doi(doi), "absent"
    except LiteratureUnavailable as exc:
        logger.warning("Europe PMC could not be asked for DOI %s (%s)", doi, exc)
        return None, could_not_ask_reason(exc)


def _ask_doi_fulltext(
    epmc: EuropePmcClient, bioc: PmcBiocClient, *, doi: str, record: EuropePmcRecord, search: _ArticleSearch
) -> tuple[ArticleText | None, str]:
    """Ask for a DOI-only citation's text and status once its record is known.

    The status means what it means on a LiteratureRow (RM258). A missing copy is absent,
    while a request that never answered is unreachable. A PMC id goes the PMID route
    (Europe PMC, then BioC). Only a preprint listing full text goes to the repository.
    """
    if search.body is not None:
        return search.body
    if record.get("pmcid"):
        return search.fulltext(epmc, bioc, record["pmcid"], record.get("is_open_access"))
    if not (preprint_id := record.get("preprint_id")):
        return None, "absent"
    try:
        text = _client_article(epmc, preprint_id, preprint=True)
    except FulltextUnavailable as exc:
        status = _body_failure(exc)
        if status != "absent":
            logger.warning("Preprint text for %s was not answered (%s)", doi, exc)
        search.body = None, status
    else:
        search.body = text, "retrieved" if text is not None else "absent"
    return search.body


def _doi_to_check(studies: list[StudyRow], registry_doi: str | None) -> str | None:
    """The DOI Crossref is asked about: the **authored** one, else the registry's.

    Shared by the fetch loop and `_tally_existence` so the run and the tally cannot end up naming
    different identifiers for the same citation. Checking the registry's own DOI is circular — it
    exists by construction, since the registry just handed it over — but it is the only one a
    citation without an authored cell has, and a citation PubMed does not index (a preprint, book or
    dataset) has only the authored one, which is the case the Crossref client is here for.
    """
    authored = next((s.doi for s in studies if s.doi), None)
    return doi_token(authored) if authored else (registry_doi or None)


def _tally_existence(result: LiteratureResult, citations: dict[str, list[StudyRow]]) -> None:
    """Which cited citations resolve nowhere — the `strict` gates' subject, and the record's.

    Taken over `subject_rows` rather than accumulated in the fetch loop. The loop only visits
    citations this run looked up, so on a module already carrying a `literature.csv` both lists came
    out empty and `strict` refused nothing — while the same run's attestation, reading the rows,
    reported the finding. A gate and a record disagreeing about one run is the RM44 class: the module
    would ship a manifest naming a defect its own `--strict` compile had just blessed.

    **A pinned DOI verdict only counts while it is about the DOI the module cites now**
    (`doi_checked`). The PMID half needs no such guard — the row is keyed by the PMID, so a stored
    `exists` cannot be about another one — but the DOI half is a verdict about a cell the author can
    edit, and a re-run does not refetch a pinned row. Without the guard, correcting a bad DOI to a
    good one left `--strict` refusing and the attestation publishing a finding, both now naming the
    *corrected* DOI: a finding no authored edit could clear, which is the class this pass treats as
    a defect wherever else it appears. Same reasoning as `_tally_quotes`' `pinned != authored_now`.
    A row written before the column existed carries no `doi_checked`, so its verdict is unattributable
    and is left out rather than guessed at — re-run after deleting the sidecar to re-derive it.

    **A DOI nothing ever resolved is counted too** (`doi_never_checked`), and it is a different
    absence from a stale verdict. Run the pass once with `--no-doi` and again without: the rows exist
    by then, so Crossref is never asked, and the record would otherwise report a full denominator for
    a check the vocabulary defines over PubMed *and* Crossref with the Crossref half never put for any
    row. Both counts ride in `detail` rather than shrinking the denominator, because the PMID half of
    each of those citations really was answered.
    """
    stale_doi = never_checked = 0
    missing: list[str] = []
    doi_missing: list[str] = []
    checked = unresolved = 0
    for row in result.subject_rows:
        target = _doi_to_check(citations.get(row.pmid) or [], row.doi)
        doi_stands = row.doi_exists is not None and row.doi_checked == target and target is not None
        if row.doi_exists is not None and not doi_stands:
            stale_doi += 1
        elif row.doi_exists is None and target is not None:
            never_checked += 1
        if row.exists is not None or doi_stands:
            checked += 1
        if row.exists is False:
            missing.append(row.pmid)
        if row.exists is False or (doi_stands and row.doi_exists is False):
            unresolved += 1
        if doi_stands and row.doi_exists is False and target is not None:
            doi_missing.append(target)
    result.missing = sorted(missing, key=int)
    result.doi_missing = doi_missing
    result.existence_checked = checked
    result.unresolved_citations = unresolved
    result.doi_verdicts_stale = stale_doi
    result.doi_never_checked = never_checked


def _report_overrides(
    result: LiteratureResult, citations: dict[str, list[StudyRow]], *, spec_dir: Path
) -> None:
    """Project the compiler's coverage without merging a correction into the pass's pin."""
    overrides, errors, _ = load_overlay(spec_dir)
    if errors or not any(change.table == "literature.csv" for change in overrides):
        return
    applied, errors, _ = apply_overrides("literature.csv", result.rows, overrides)
    if errors:
        return
    view = LiteratureResult(
        rows=[row for row in applied if isinstance(row, LiteratureRow)], cited=result.cited
    )
    _tally_quotes(view, citations, override_digests=quote_override_digests(overrides))
    if (view.quotes_found, view.quotes_checked) != (result.quotes_found, result.quotes_checked):
        result._override_note = (
            f"overrides.csv changes manifest quote coverage to "
            f"{view.quotes_found} found, {view.quotes_checked} checked. The pass reports the original pin"
        )


def _tally_quotes(
    result: LiteratureResult,
    citations: dict[str, list[StudyRow]],
    *,
    override_digests: dict[str, str | None] | None = None,
) -> None:
    """Count what a retrieved text actually SETTLED, over the cited rows.

    Four numbers, and the split between the last two is the whole reason this is a function rather
    than a sum: `quotes_found` is the numerator, `quotes_checked` is the denominator a verdict was
    reached over, and the rest is unchecked — for one of **two** reasons that must not be rendered as
    one sentence, since only the second is about the article being unreadable.

    * `quotes_unexamined` — there is no row or the pin does not describe the current quotes.
      Since RM277 an online run re-fetches such a row before this tally, but a withheld
      summary leaves it missing or stale. Calling that "no fulltext could be
      retrieved" would state a retrievability failure that never happened, and for an open-access
      article it is flatly false.
    * the remainder — the article's text could not be read, or only its abstract could, where a
      **hit** settles a quote and a miss does not (`quote_source` records which text was searched).
      A row carrying a count with no `quote_source` is read the same conservative way, since the
      column is null exactly when neither text could be retrieved.

    Running it over the merged rows rather than inside the fetch loop is the same fix as everywhere
    else in this file: the loop's version reported `quotes_unchecked = 0` on a re-run for citations
    whose fulltext had never been retrievable.

    **The pinned count has to MATCH, not merely be non-zero.** A row pinned at `quotes_authored=2,
    quotes_found=1` whose failing quote the author then deletes would otherwise keep publishing
    `subjects=2, findings=1` — a finding about a quote the module no longer makes, clearable by no
    authored edit — which is the defect this same round fixed one level up for whole citations. When
    the counts differ the pin is describing a different set of quotes, so none of its verdicts is
    attributable to these and the whole row goes to `unexamined`: understating rather than
    misattributing, the rule RM4's audit fallback already follows. A count is not a fingerprint.
    The attestation perishes on an edit, but a re-run would bind the inherited answer to the new
    bytes. Compare the locator digest too, even when the counts agree (RM809).
    """
    result.fulltext_misses = []
    found = checked = unchecked = 0
    unexamined = sum(
        _quote_count(citations[pmid]) for pmid in citations.keys() - {r.pmid for r in result.rows}
    )
    noncommercial: list[str] = []
    for row in result.subject_rows:
        authored_now = _quote_count(citations[row.pmid])
        if not authored_now:
            continue
        # The licence notice belongs to the same subject set and the same "now": it is about
        # publisher text sitting in *this* module's annotation layer, so a citation the author has
        # since dropped is not carrying any. Reading the row's pinned `quotes_authored` here would
        # have gone on naming it every run, clearable only by deleting the sidecar.
        if row.commercial_use is False:
            noncommercial.append(row.pmid)
        pinned = row.quotes_authored or 0
        if not quote_pin_is_current(
            row,
            count=authored_now,
            digest=quote_digest(citations[row.pmid]),
            override_digests=override_digests,
        ):
            unexamined += authored_now
            continue
        # The per-row arithmetic is `LiteratureRow.quotes_checked`, shared with the manifest block so
        # the pass report and the published counters cannot disagree about what an abstract settled.
        settled = row.quotes_checked()
        found += row.quotes_found or 0
        if row.quote_source == "fulltext" and row.quotes_found is not None and pinned > settled:
            result.fulltext_misses.append(row)
        checked += settled
        unchecked += pinned - settled
    result.noncommercial_quoted = sorted(noncommercial, key=int)
    result.quotes_found = found
    result.quotes_checked = checked
    result.quotes_unexamined = unexamined
    result.quotes_unchecked = unchecked + unexamined


def _compare_identifiers(result: LiteratureResult, citations: dict[str, list[StudyRow]]) -> None:
    """Authored DOIs and PMC ids against the registry's own, for every row — merged ones included.

    This used to happen inside the fetch loop, which meant it happened only for citations this run
    looked up. A module enriched twice therefore reported no identifier conflicts the second time,
    and since the conflict lists are what `strict` refuses on, running `--best-effort` first and
    `--strict` second blessed a module that the same two commands in the other order refuse. The
    comparison needs no request — both halves are already in hand — so there is no reason to make it
    depend on which rows were fetched.

    **Only a row this pass wrote is compared** (`_REGISTRY_SOURCE`). A curator who hand-corrects a
    row spells `source` something else, and their `doi` is their own claim, not PubMed's; reporting a
    disagreement with it as "the registry's" would put a false attribution in front of an author.

    The counts are collected here, beside the comparison, because they are the denominator of the
    `citation_identifier` attestation: citations that authored an identifier at all, of those the
    ones the registry also named one for, and of those the ones that disagree. A citation counts once
    however many identifiers it carries, which is what keeps findings a subset of subjects. The two
    ways a citation can drop out are counted **apart** — the registry named no identifier, or the row
    is a curator's — because a single "not compared" number reported a hand-corrected row as one
    PubMed reports nothing for, which is a claim about PubMed that the run never established.
    """
    doi_conflicts: list[DoiConflict] = []
    pmcid_conflicts: list[PmcidConflict] = []
    authored = compared = conflicting = unmatched = foreign = 0
    for row in result.subject_rows:
        studies = citations.get(row.pmid) or []
        authored_dois = [s.doi for s in studies if s.doi]
        authored_pmcids = [p for s in studies for p in extract_pmcids(s.pmid)]
        if not authored_dois and not authored_pmcids:
            continue
        authored += 1
        if row.source != _REGISTRY_SOURCE:
            foreign += 1
            continue
        # "Comparable" means both halves exist. PubMed reports no PMC id for a paywalled article and
        # sometimes no DOI at all, and an absent registry value is not a contradiction — the same
        # tri-state `_doi_conflicts` and `_pmcid_conflicts` already apply row by row.
        if not ((authored_dois and row.doi) or (authored_pmcids and row.pmcid)):
            unmatched += 1
            continue
        compared += 1
        found_doi = _doi_conflicts(row.pmid, studies, row.doi)
        found_pmcid = _pmcid_conflicts(row.pmid, studies, row.pmcid)
        doi_conflicts.extend(found_doi)
        pmcid_conflicts.extend(found_pmcid)
        if found_doi or found_pmcid:
            conflicting += 1
    result.doi_conflicts = doi_conflicts
    result.pmcid_conflicts = pmcid_conflicts
    result.identifiers_authored = authored
    result.identifiers_compared = compared
    result.identifiers_conflicting = conflicting
    result.identifiers_unmatched = unmatched
    result.identifiers_foreign = foreign


def _attest(
    result: LiteratureResult,
    spec_dir: Path,
    *,
    write: bool,
    check_fulltext: bool,
    check_doi: bool,
) -> LiteratureResult:
    """Record what this pass checked into `verification.json`, then hand the result back (RM45).

    Called on the offline return as well as the ordinary one, for the reason `clinpgx._attest` gives:
    a pass that records its findings and stays silent about not having run leaves the manifest unable
    to tell "asked and found nothing" from "never asked", which is the collapse the whole item exists
    to undo. Not called on a `strict` refusal — that path raises, so there is no run to attest.
    """
    if write:
        record_verification(
            _verification_records(result, check_fulltext=check_fulltext, check_doi=check_doi),
            spec_dir,
            error=LiteratureEnrichmentError,
        )
    return result


def _verification_records(
    result: LiteratureResult, *, check_fulltext: bool, check_doi: bool
) -> list[VerificationRecord]:
    """The three checks this pass puts, as records `verification.json` can carry.

    Three records rather than one, because they are three questions with three different
    denominators: every citation carries an existence verdict, only some carry an authored identifier
    to compare, and fewer still carry a quote whose article could be read. One record averaging them
    would be a number nothing could act on.

    Every count is read off `result`, over the one subject set the `strict` gates refuse on — see
    `LiteratureResult`. Nothing is recounted here, for the reason `enrich`'s own record builder
    states: a denominator recomputed beside a check is one that can disagree with it.

    **An offline run that has a pin records nothing at all**, and that is the point rather than an
    omission. `--offline` is a documented no-op: it fetches nothing and re-examines nothing, so it
    has put no question and has nothing to say, and a record of having said nothing is worse than
    silence. With no pin at all there is no earlier answer to protect and nothing this run could
    learn, so the three skips are written and say why.

    This paragraph used to carry a second reason — that the skip would *overwrite* a true
    `subjects=5, findings=1` from an earlier online run, because `merge_records` replaced per check.
    RM72 narrowed that: a skip no longer displaces a real answer **while the authored bytes stand
    still**. It still does when they have moved, which is the only way this branch is reached with an
    earlier record in the file at all — the skips here are written when no pinned row covers the
    citations the module makes *now*, and after an online run that is true only because the citations
    changed. So the displacement is deliberate here rather than a defect: the earlier answer is about
    a citation this module no longer makes, and a finding no authored edit could clear is what the
    round before RM72 removed. What is left of the paragraph is the half that never depended on
    either: a no-op has nothing to say.

    `release` is null on all three. PubMed and Europe PMC are continuously updated and publish no
    release a run could pin, and inventing a date here would make a re-run look like a different
    edition of the same source.
    """
    offline = result.skipped_offline
    if offline and result.subject_rows:
        return []

    records: list[VerificationRecord] = []
    unanswered = len(result.cited) - result.existence_checked
    # The DOI-only citations' existence verdicts (RM349), one per distinct DOI: what Crossref answered.
    doi_checked = [c for c in result.doi_citations if c.exists is not None]
    doi_absent = [c for c in doi_checked if c.exists is False]

    # ── does the citation exist ─────────────────────────────────────────────────────────────────
    if offline:
        records.append(
            skipped(
                "citation_existence",
                "offline",
                detail=(
                    # Says what was established, not that the file is absent: `literature.csv` may
                    # be sitting right there and simply pin none of the citations the module makes
                    # now, which is the same "nothing to protect" state and a different sentence.
                    "PubMed and Crossref have no offline snapshot, and no citation this module "
                    "makes carries a pinned answer in literature.csv"
                    + (f"; {_doi_only_clause(result)}" if result.citations_without_pmid else "")
                ),
                source="pubmed",
            )
        )
    elif not result.cited and result.citations_without_pmid:
        # Every citation is DOI-only (RM349): Crossref is the registry that answered, so the record is
        # its, and never `ran(0, 0)`, for the reason the identifier branch below gives. Which way no
        # answer came is the skip: the caller's `--no-doi`, or Crossref never answering. `unsupported`
        # is left for a row whose `doi` carries no DOI token, which no route can ask about (a loaded
        # `NONE` row cannot be one, since `check_citation_pair` requires the token).
        doi_parts = _doi_existence_parts(result)
        if doi_checked:
            if result.doi_missing:
                doi_parts.append(f"{len(result.doi_missing)} cited DOI(s) do not resolve in Crossref")
            records.append(
                ran(
                    "citation_existence",
                    subjects=len(doi_checked),
                    findings=len(doi_absent),
                    source="crossref",
                    detail="; ".join(doi_parts),
                )
            )
        elif result.doi_citations and not any(c.crossref_asked for c in result.doi_citations):
            records.append(
                skipped("citation_existence", "not_requested", detail="; ".join(doi_parts), source="crossref")
            )
        elif result.doi_citations:
            records.append(
                skipped(
                    "citation_existence",
                    result.crossref_unanswered,
                    detail="; ".join(doi_parts),
                    source="crossref",
                )
            )
        else:
            records.append(
                skipped(
                    "citation_existence", "unsupported", detail=_doi_only_clause(result), source="crossref"
                )
            )
    else:
        parts = _doi_existence_parts(result)
        if result.missing:
            parts.append(f"{len(result.missing)} cited PMID(s) have no PubMed record")
        if result.doi_missing:
            parts.append(f"{len(result.doi_missing)} cited DOI(s) do not resolve in Crossref")
        if result.doi_verdicts_stale:
            parts.append(
                f"{result.doi_verdicts_stale} pinned DOI verdict(s) are about a DOI the module no "
                f"longer cites and were not counted — delete literature.csv to re-derive them"
            )
        if result.doi_never_checked:
            parts.append(
                f"{result.doi_never_checked} cited DOI(s) have never been resolved in Crossref — "
                f"their row was pinned by a run that did not ask, and a re-run does not refetch a "
                f"row it already has, so delete literature.csv to put the question"
            )
        if unanswered:
            parts.append(
                f"{unanswered} of {len(result.cited)} citation(s) carry no verdict at all and are "
                f"outside this denominator"
            )
        if not check_doi:
            # Worded for the pin, not for the run. `doi_exists` is a persisted verdict, so a module
            # whose sidecar already carries a failed DOI still counts it here — and saying "only
            # PubMed was asked" beside that count made one published `detail` string contradict its
            # own numbers, on a field RM44 established consumers parse.
            parts.append(
                "--no-doi: no DOI was looked up this run, so any DOI verdict above comes from the "
                "pinned literature.csv and a citation with no pinned verdict went unchecked"
            )
        records.append(
            ran(
                "citation_existence",
                subjects=result.existence_checked + len(doi_checked),
                findings=result.unresolved_citations + len(doi_absent),
                source="pubmed",
                detail="; ".join(parts) or None,
                # RM292: Crossref is a witness only when a DOI verdict it gave is among the subjects;
                # a PMID-only module was put to PubMed alone, and the record says so.
                witness_source=(
                    "crossref+pubmed"
                    if any(row.doi_exists is not None for row in result.subject_rows)
                    else "pubmed"
                ),
            )
        )

    # ── do the authored identifiers agree with the registry's ───────────────────────────────────
    if offline:
        records.append(
            skipped(
                "citation_identifier",
                "offline",
                detail="the registry's own DOI and PMC id arrive with the existence lookup, which "
                "did not run",
                source="pubmed",
            )
        )
    elif result.identifiers_authored == 0:
        records.append(
            skipped(
                "citation_identifier",
                "nothing_to_check",
                detail=(
                    f"none of {len(result.cited)} citation(s) carries an authored DOI or PMC id, so "
                    f"there was nothing to compare against PubMed's own"
                ),
                source="pubmed",
            )
        )
    elif result.identifiers_compared == 0:
        # Authored identifiers, and not one of them had a registry value to sit beside. `ran(0, 0)`
        # would read as "the check ran and had nothing in scope", which is the clean-looking pass
        # this whole item exists to stop — so the two reasons are named instead, and named APART,
        # because "PubMed reports none of its own" is a claim about PubMed that a curator-written
        # row does not license anyone to make.
        reasons = []
        if result.identifiers_unmatched:
            reasons.append(
                f"{result.identifiers_unmatched} citation(s) PubMed reports no identifier of its own for"
            )
        if result.identifiers_foreign:
            reasons.append(
                f"{result.identifiers_foreign} citation(s) whose literature.csv row a curator "
                f"wrote, so its identifiers are that curator's claim rather than the registry's"
            )
        records.append(
            skipped(
                "citation_identifier",
                "no_reference",
                detail=(
                    f"{result.identifiers_authored} authored identifier(s), none with a registry "
                    f"value to compare against: " + "; ".join(reasons)
                ),
                source="pubmed",
            )
        )
    else:
        parts = []
        if result.identifiers_conflicting:
            parts.append(
                f"{len(result.doi_conflicts)} DOI and {len(result.pmcid_conflicts)} PMC id disagreement(s)"
            )
        if result.identifiers_unmatched:
            parts.append(
                f"{result.identifiers_unmatched} citation(s) authored an identifier PubMed reports "
                f"none of its own for"
            )
        if result.identifiers_foreign:
            parts.append(
                f"{result.identifiers_foreign} citation(s) whose row a curator wrote, so the "
                f"registry's own identifier is not in hand for them"
            )
        records.append(
            ran(
                "citation_identifier",
                subjects=result.identifiers_compared,
                findings=result.identifiers_conflicting,
                source="pubmed",
                detail="; ".join(parts) or None,
            )
        )

    # ── does the quoted passage appear in the article ───────────────────────────────────────────
    # Four reasons this can be absent, and the order is not arbitrary: the two that no amount of
    # egress would clear come first. `not_requested` is the caller's own switch (the ordering
    # `enrich._verification_records` uses), and a module with no authored quote asks this question in
    # no mode at all — reporting either as `offline` would send an author looking for a network they
    # are not in fact missing. Only then does connectivity decide, and last comes having looked and
    # got no text back.
    if not check_fulltext and result.quotes_checked:
        # A switched-off check that the pin already answers is the offline case again: this run put
        # no question, so writing `not_requested` would replace a true `subjects=1, findings=0` with
        # "the caller declined to ask" on a run that changed nothing — and the sentence would be
        # false by this run's own tally, since `_tally_quotes` just read those verdicts off the pin.
        pass
    elif not check_fulltext:
        records.append(
            skipped(
                "provenance_quote",
                "not_requested",
                detail="--no-fulltext: no authored quote was matched against any retrieved text",
                source="europepmc",
            )
        )
    elif result.quotes_authored == 0 and result.quotes_without_pmid == 0:
        records.append(
            skipped(
                "provenance_quote",
                "nothing_to_check",
                detail=("no provenance quote or regex on any citation, so none of them asked this question"),
                source="europepmc",
            )
        )
    elif offline:
        # A quote on a `pmid=NONE` row is matched by DOI on an online run (RM349), so offline is the
        # honest reason for it too, never `unsupported`, which would say no run could ask.
        records.append(
            skipped(
                "provenance_quote",
                "offline",
                detail=_with_without_pmid(
                    f"{result.quotes_authored} authored quote(s); an article's text can only come "
                    f"over the network, and there is no offline fulltext archive"
                    if result.quotes_authored
                    else None,
                    result,
                ),
                source="europepmc",
            )
        )
    elif result.quotes_authored == 0 and not result.doi_citations:
        # The residual `unsupported`: quotes on rows whose `doi` carries no DOI token, which no route
        # reaches. A loaded `NONE` row cannot be one (`check_citation_pair`).
        records.append(
            skipped(
                "provenance_quote",
                "unsupported",
                detail=_without_pmid_clause(result),
                source="europepmc",
            )
        )
    elif result.quotes_checked + _doi_quotes_checked(result) == 0:
        # Not `ran(subjects=0)`: with quotes authored and no verdict on any of them, "the check ran
        # and had nothing in scope" would be the false half of the answered-absence/unasked-question
        # collapse. Which of the two ways of having read nothing applies is spelled out rather than
        # smoothed over — saying "could not be retrieved" about a quote nobody went looking for is
        # flatly false when the article is open access and was read on an earlier run.
        records.append(
            skipped(
                "provenance_quote",
                "no_reference",
                detail=(
                    f"{result.quotes_authored + result.quotes_without_pmid} authored quote(s), none of "
                    f"them settled: " + _all_quote_gaps(result)
                ),
                source="europepmc",
            )
        )
    else:
        # The DOI-only quotes join the denominator (RM349): each was put to a text found by its DOI,
        # under the same rule a PMID's is (`settled_quotes`).
        checked = result.quotes_checked + _doi_quotes_checked(result)
        found = result.quotes_found + sum(c.quotes_found or 0 for c in result.doi_citations)
        unchecked = result.quotes_unchecked + _doi_quotes_unsettled(result)
        records.append(
            ran(
                "provenance_quote",
                subjects=checked,
                findings=checked - found,
                source="europepmc",
                detail=(
                    f"{unchecked} further authored quote(s) outside this denominator: "
                    + _all_quote_gaps(result)
                    if unchecked
                    else None
                ),
            )
        )
    return records


def _doi_quotes_checked(result: LiteratureResult) -> int:
    """Quotes on DOI-only citations that a retrieved text settled, found or missed (RM349)."""
    return sum(c.quotes_checked() for c in result.doi_citations)


def _doi_quotes_unsettled(result: LiteratureResult) -> int:
    """Quotes on DOI-only citations no retrieved text settled (RM349)."""
    return sum(c.quotes_authored - c.quotes_checked() for c in result.doi_citations)


def _pmid_fulltext_gap(result: LiteratureResult) -> int:
    return sum((r.quotes_authored or 0) - r.quotes_checked() for r in result.fulltext_misses)


def _fulltext_gap_details(result: LiteratureResult) -> list[str]:
    articles = [(r.pmid, r.supplementary_files) for r in result.fulltext_misses]
    articles.extend(
        (c.doi, c.supplementary_files)
        for c in result.doi_citations
        if c.quote_source == "fulltext"
        and c.quotes_found is not None
        and c.quotes_authored > c.quotes_checked()
    )
    partial = {key for key in result.unread_supplements if result._supplement_reports[key].searched}
    details = []
    for flag, partial_search, reason in (
        (True, False, "supplementary files were not searched for"),
        (None, False, "supplementary file status is unknown for"),
        (True, True, "some supplementary files were unread for"),
    ):
        names = [name for name, answer in articles if answer is flag and (name in partial) == partial_search]
        if names:
            details.append(
                f"fulltext misses remain unchecked because on {len(names)} article(s) {reason} {examples(names)}"
            )
    return details


def _all_quote_gaps(result: LiteratureResult) -> str:
    """The PMID quotes' gaps and the DOI-only quotes' gaps, each named in its own clause."""
    parts = [_quote_gap_detail(result) if result.quotes_unchecked else "", _doi_quote_gap(result)]
    parts.extend(_fulltext_gap_details(result))
    return "; ".join(part for part in parts if part)


def _doi_quote_gap(result: LiteratureResult) -> str:
    """How the unsettled quotes on DOI-only citations ended, by `fulltext_status` (RM349).

    The three ways are named apart, for the reason `_quote_gap_detail` gives: an outage is cleared by
    running again, an absent copy is not, and an abstract miss is no verdict at all.
    """
    unreachable = absent = abstract = 0
    for c in result.doi_citations:
        unsettled = c.quotes_authored - c.quotes_checked()
        if not unsettled:
            continue
        # Unreachable first, whatever the abstract said: it is the one a re-run clears. A retired
        # route is asked again too (RM361), so it is counted with it rather than as absent.
        if c.fulltext_status in (UNREACHABLE, RETIRED):
            unreachable += unsettled
        elif c.quote_source == "fulltext" and c.quotes_found is not None:
            continue  # named with the PMID body misses in _fulltext_gap_details
        elif c.quote_source == "abstract":
            abstract += unsettled
        else:
            absent += unsettled
    parts = []
    if unreachable:
        parts.append(
            f"{unreachable} on pmid NONE citation(s) whose text Europe PMC never answered for "
            f"(unreachable, so only an abstract could be searched, if any; asked again on the next "
            f"online run)"
        )
    if abstract:
        parts.append(
            f"{abstract} on pmid NONE citation(s) searched in the abstract only, where a miss is not "
            f"a verdict"
        )
    if absent:
        parts.append(f"{absent} on pmid NONE citation(s) whose DOI Europe PMC holds no text for")
    return "; ".join(parts)


def _doi_only_clause(result: LiteratureResult) -> str:
    """The citations no PMID reaches, when no DOI was asked about either (RM336, RM349)."""
    return (
        f"{result.citations_without_pmid} citation(s) have pmid NONE and cite by DOI alone; they are "
        f"asked of Crossref by DOI on an online run, and none was asked this run"
    )


def _doi_existence_parts(result: LiteratureResult) -> list[str]:
    """What this run learned about the DOI-only citations' existence, clause by clause (RM349).

    The titles are named (`@existence-not-identity`: a DOI that resolves may still be the wrong work,
    and only the title says which), a bounded few with a count (`verification.examples`). A DOI that
    resolves with no title in hand is said apart, and so is each way of not having an answer, since
    neither is in the denominator.
    """
    if not result.doi_citations:
        return [_doi_only_clause(result)] if result.citations_without_pmid else []
    cites = result.doi_citations
    asked = any(c.crossref_asked for c in cites)
    parts = [
        f"{result.citations_without_pmid} citation(s) have pmid NONE and cite {len(cites)} DOI(s) "
        f"alone" + (", asked of Crossref by DOI" if asked else "")
    ]
    named = [f"{c.doi} as {c.title!r}" for c in cites if c.exists and c.title]
    if named:
        parts.append(f"Crossref names {examples(named)}")
    untitled = [f"{c.doi} ({c.agency or 'no agency'})" for c in cites if c.exists and not c.title]
    if untitled:
        parts.append(
            f"{len(untitled)} DOI(s) resolve with no title in hand (registered with another agency, "
            f"or a record naming none), so which work they name is unconfirmed: {examples(untitled)}"
        )
    unanswered = [c.doi for c in cites if c.crossref_asked and c.exists is None]
    if unanswered:
        parts.append(
            f"Crossref did not answer for {len(unanswered)} DOI(s), outside this denominator: "
            f"{examples(unanswered)}"
        )
    not_asked = [c.doi for c in cites if not c.crossref_asked]
    if not_asked:
        parts.append(f"{len(not_asked)} DOI(s) were not looked up: --no-doi")
    return parts


def _without_pmid_clause(result: LiteratureResult) -> str:
    """The quotes on `pmid=NONE` rows when none was matched this run (RM336, RM349)."""
    return (
        f"{result.quotes_without_pmid} authored quote(s) sit on citation(s) whose pmid is NONE; they "
        f"are matched against the text Europe PMC holds for their DOI on an online run, and none was "
        f"matched this run"
    )


def _doi_quote_coverage(result: LiteratureResult) -> str:
    """The coverage clause for quotes on `pmid=NONE` rows (RM349)."""
    if not any(c.fulltext_status is not None for c in result.doi_citations):
        return _without_pmid_clause(result)
    return (
        f"checked {_doi_quotes_checked(result)} of {result.quotes_without_pmid} quote(s) on pmid NONE "
        f"citation(s) against text Europe PMC holds for their DOI"
    )


def _with_without_pmid(detail: str | None, result: LiteratureResult) -> str | None:
    """`detail`, with the quotes no PMID reaches appended when there are any."""
    if not result.quotes_without_pmid:
        return detail
    return "; ".join(part for part in (detail, _without_pmid_clause(result)) if part)


def _quote_gap_detail(result: LiteratureResult) -> str:
    """The two ways a quote goes unchecked, named apart — never rendered as one sentence.

    An article whose text could not be read and a quote nobody went looking for are different facts
    with different remedies: the first is this pass's honest reach, the second is merge-not-clobber
    keeping an older verdict until the next successful online refresh.
    """
    parts = []
    unretrievable = result.quotes_unchecked - result.quotes_unexamined - _pmid_fulltext_gap(result)
    if unretrievable:
        parts.append(
            f"{unretrievable} in articles whose fulltext could not be read (or only an abstract "
            f"could, where a miss is not a verdict, or a provenance_regex could not be evaluated)"
        )
    if result.quotes_unexamined and not result._missing_pins():
        parts.append(
            f"{result.quotes_unexamined} unexamined, because literature.csv pinned their "
            f"citation at another quote count or without a matching locator digest — re-run the pass online to re-derive it"
        )
    elif result.quotes_unexamined:
        parts.append(
            f"{result.quotes_unexamined} unexamined because there was no matching literature row "
            f"for the current locators — re-run the pass online"
        )
    return "; ".join(parts)


def _identifiers(summary: JsonDict) -> dict[str, str | None]:
    """Pull `doi`/`pmcid` out of an esummary record's `articleids` block.

    Both arrive free with the existence check, which is what makes the PMC ID converter unnecessary.
    Note `pmcid` appears twice in `articleids` under different `idtype`s — as a bare `PMC…` under
    `pmc`, and wrapped as `pmc-id: PMC…;` under `pmcid`. The bare one is the usable form.
    """
    out: dict[str, str | None] = {"doi": None, "pmcid": None}
    try:
        for raw in _json_array(summary.get("articleids"), expected="articleids", null_as_empty=True):
            entry = _json_object(raw, expected="an article identifier")
            idtype = _json_text(entry.get("idtype"), expected="articleids.idtype", nullable=False)
            value = _json_text(entry.get("value"), expected="articleids.value", nullable=False)
            if not value:
                continue
            if idtype == "doi" and out["doi"] is None:
                out["doi"] = value.strip()
            elif idtype == "pmc" and out["pmcid"] is None:
                out["pmcid"] = value.strip()
    except UnexpectedJsonShape as exc:
        raise LiteratureUnavailable(f"PubMed summary: {exc}") from exc
    return out


def bibliographic(summary: JsonDict) -> dict[str, str | None]:
    """Pull the fields that say *which paper this is* out of an esummary record.

    Public, unlike `_identifiers`, because two tiers need it and the alternative is a consumer
    re-implementing a parse of a payload we already hold — the RM41 lesson. `lookup.CitationHint`
    reads it so "does this PMID exist" can become "does this PMID name the paper you meant":
    existence alone cannot catch a fabricated citation, because PMIDs are densely allocated and an
    invented number is usually a real record for a different article.

    Every value is `None` when the field is absent rather than empty-string, so a caller can tell
    "PubMed did not say" from "PubMed said nothing is there" — the house tri-state, applied to
    metadata. `year` is the leading four digits of `pubdate` (which is free-form: `2017 Nov 20`,
    `2017`, `2017 Nov-Dec`), and nothing is invented when it does not start with a year.
    """
    out: dict[str, str | None] = {"title": None, "journal": None, "year": None, "first_author": None}
    for key, target in (
        ("title", "title"),
        ("fulljournalname", "journal"),
        ("sortfirstauthor", "first_author"),
    ):
        value = summary.get(key)
        if isinstance(value, str) and value.strip():
            out[target] = value.strip()
    pubdate = summary.get("pubdate")
    if isinstance(pubdate, str):
        leading = pubdate.strip()[:4]
        if leading.isdigit():
            out["year"] = leading
    return out


def _doi_conflicts(pmid: str, studies: list[StudyRow], registry_doi: str | None) -> list[DoiConflict]:
    """Authored DOIs that disagree with the registry's, de-duplicated and order-stable.

    `StudyRow.doi` is free-form and may be wrapped in a URL, so both sides are reduced to the DOI token
    before comparison — otherwise `https://doi.org/10.1/x` and `10.1/x` would read as a conflict.
    """
    if not registry_doi:
        return []
    expected = doi_token(registry_doi)
    if expected is None:
        return []
    conflicts: list[DoiConflict] = []
    for authored in dedupe(s.doi for s in studies if s.doi):
        token = doi_token(authored)
        if token is not None and token != expected:
            conflicts.append(DoiConflict(pmid=pmid, authored=authored, registry=registry_doi))
    return conflicts


def _pmcid_conflicts(pmid: str, studies: list[StudyRow], registry_pmcid: str | None) -> list[PmcidConflict]:
    """Authored PMC ids that disagree with PubMed's for the same record (RM50).

    Read out of the **authored `pmid` cell**, which is free-form: a curator who writes
    `21551363 (PMC3110566)` has recorded two identifiers, and `extract_pmcids` is the same normalizer
    the schema's refusal uses, so the two cannot drift into different ideas of what spells a PMC id.
    De-duplicated and order-stable, like `_doi_conflicts`.

    Nothing is claimed when PubMed reports no PMC id: a paywalled article legitimately has none, and
    "the registry did not say" is not a contradiction (the same tri-state `_doi_conflicts` applies to
    an absent registry DOI).
    """
    if not registry_pmcid:
        return []
    expected = registry_pmcid.strip().upper()
    conflicts: list[PmcidConflict] = []
    for authored in dedupe(
        authored_pmcid for study in studies for authored_pmcid in extract_pmcids(study.pmid)
    ):
        if authored != expected:
            conflicts.append(PmcidConflict(pmid=pmid, authored=authored, registry=expected))
    return conflicts


def _has_quote(studies: list[StudyRow]) -> bool:
    """Whether any of these citing rows carries a locator at all."""
    return any(s.provenance_quote or s.provenance_regex for s in studies)


def _tally_titles(result: LiteratureResult, studies: list[StudyRow]) -> None:
    """A passage beside a title shows an author doing the work, but only for that passage."""
    result.title_comparison = compare_quote_titles(
        studies, result.rows, doi_titles={doi_key(c.doi): c.title for c in result.doi_citations}
    )
    result.titles_as_quotes = sorted(result.title_comparison.whole_pmids, key=int)


def _compact(text: str) -> tuple[str, set[int]]:
    """Fold before indexing, so an expansion such as ß → ss moves both the hit and its edges."""
    words = text.casefold().split()
    edges = set()
    offset = 0
    for word in words:
        if offset:
            edges.add(offset)
        offset += len(word)
    return "".join(words), edges


@dataclass
class _Body:
    """Positions before characters in the whitespace-free body, shared by all its quotes."""

    text: str
    spaces: set[int]
    inline: set[int]
    joined: str | None

    @classmethod
    def from_article(cls, article: ArticleText) -> "_Body":
        # itertext separates every text node in the original spelling. Only real whitespace
        # and block edges survive in the joined spelling. Their difference is exactly the
        # inline-only edges, including adjacent tags and tails, on preprints as well as PMC.
        text, edges = _compact(article.text)
        if article._joined_text is None:
            return cls(text, edges, set(), None)
        _, spaces = _compact(article._joined_text)
        return cls(text, spaces, edges - spaces, article._joined_text)

    def _sign_changed_role(self, needle: str, spaces: set[int], i: int, pos: int) -> bool:
        # At an inline edge either spelling is faithful. At the start of the quote we
        # cannot compare the leading space, but the quote has no left operand.
        before = i in spaces if i and pos in self.inline else pos in self.spaces
        after = i + 1 in spaces if pos + 1 in self.inline else pos + 1 in self.spaces
        quote_before = i in spaces if i else before
        quote_after = i + 1 in spaces
        if (before, after) == (quote_before, quote_after):
            return False

        def operator(text: str, index: int, left_space: bool, right_space: bool) -> bool:
            if not index or (left_space and not right_space):
                return False
            previous = text[index - 1]
            return previous.isalnum() or previous in ")]%"

        return operator(self.text, pos, before, after) != operator(needle, i, quote_before, quote_after)

    def matches(self, quote: str) -> bool | None:
        needle, spaces = _compact(quote)
        start = self.text.find(needle)
        if start < 0:
            return False
        while start >= 0:
            for i in range(1, len(needle)):
                pos = start + i
                left, right = needle[i - 1], needle[i]
                # Examine the left character so a sign opening the quote is tested too.
                if (
                    left in "-−–‐‑－+"
                    and (
                        right.isdigit() or (right == "." and i + 1 < len(needle) and needle[i + 1].isdigit())
                    )
                    and self._sign_changed_role(needle, spaces, i - 1, pos - 1)
                ):
                    break
                if pos in self.inline:
                    if i not in spaces and left.isdigit() and right.isdigit():
                        break
                elif (pos in self.spaces) != (i in spaces) and (
                    (left.isalnum() and right.isalnum())
                    or (left.isdigit() and right in ".,")
                    or (right.isdigit() and left in ".,")
                ):
                    break
            else:
                return True
            # A clean occurrence can overlap a suspect one.
            start = self.text.find(needle, start + 1)
        return None


def _study_quote_found(
    study: StudyRow, fulltext: str, *, regex_timeout: float, body: _Body | None = None
) -> bool | None:
    """Whether this study's locator appears in the article: `True`, `False`, or `None` for suspect joins,
    a missing regex spelling or a regex that could not be evaluated (a timeout, or a pattern that
    does not compile). A quote and a regex both count, and a literal hit settles it without the regex.

    `None` is never folded into `False` (RM361). It used to be, with a docstring promising that the
    run-level unchecked count would record the gap; it did not, because a quote matched against a
    fulltext counts as settled, so an undecided regex was published as a quote absent from the paper.
    """
    literal: bool | None = False
    if quote := study.provenance_quote:
        literal = body.matches(quote) if body is not None else quote_matches(quote, fulltext)
        if literal is True:
            return True
    if not (pattern := study.provenance_regex):
        return literal

    # Each distinct spelling gets its own bound. A hit settles a timeout, a miss cannot.
    unknown = literal is None
    if body is not None:
        if body.joined is None:
            unknown = True  # A plain-text client cannot supply the second spelling.
        elif body.joined != fulltext:
            joined = regex_matches(pattern, body.joined, timeout=regex_timeout)
            if joined is True:
                return True
            unknown |= joined is None
    spaced = regex_matches(pattern, fulltext, timeout=regex_timeout)
    return None if unknown and spaced is False else spaced


def _quotes_found(
    quotes: list[StudyRow],
    *,
    text: str | None,
    article: ArticleText | None = None,
    files: Iterable[str],
    regex_timeout: float,
    stop_on_hits: bool,
) -> int | None:
    """How many of `quotes` the texts contain, or `None` when any one of them could not be decided.

    The one count every quote tally writes (`quotes_found` on a row, a re-ask's heal, a DOI-only
    citation's). `None` withholds the whole count rather than one member of it: `quotes_found` is one
    cell, and a count missing one undecided quote would be read against fulltext as that quote
    checked and missed (`settled_quotes`). With the count withheld nothing on the row is settled, and
    every quote on it is reported unchecked, which is what an undecided regex is (RM361).
    """
    # Kleene OR per study. A later hit settles an earlier timeout or suspect join, a later miss cannot.
    # Concatenating documents could invent a match across the boundary between two files.
    verdicts: list[bool | None] = [False] * len(quotes)
    searched = bool(text)
    if text:
        body = _Body.from_article(article) if article is not None else None
        verdicts = [
            _study_quote_found(study, text, body=body, regex_timeout=regex_timeout) for study in quotes
        ]
        if all(verdict is True for verdict in verdicts):
            return len(quotes)
    for document in files:
        searched = True
        for index, study in enumerate(quotes):
            if verdicts[index] is True:
                continue
            answer = _study_quote_found(study, document, regex_timeout=regex_timeout)
            if answer is True or verdicts[index] is not None:
                verdicts[index] = answer
        if stop_on_hits and all(verdict is True for verdict in verdicts):
            return len(quotes)
    if not searched or any(verdict is None for verdict in verdicts):
        return None
    return sum(1 for verdict in verdicts if verdict)


def _write_literature_csv(rows: list[LiteratureRow], output_path: Path) -> None:
    """Model column order, canonical cells, byte-stable across runs.

    Generic over the fields rather than a per-column dict literal, for the reason `_FIELDNAMES` gives:
    a hand-kept renderer is the same thing as a hand-kept column list, one edit later.

    **This file is a pure build product since 0.7 (RM124).** Hand-editing it is not expected and
    nothing preserves such an edit — a correction to a derived row belongs in `overrides.csv` beside
    the spec, where the compiler applies it on every build and it travels with the reason it was
    made. That is what makes deleting this file and re-running cost nothing: the author's judgements
    are not in here to lose, including the deliberate blank a merge could never tell from an absent
    value. The re-run itself is unchanged, and still gap-fills rather than re-asking every subject;
    what changed is that leaving a recorded row alone now risks nothing.
    """
    if nothing_to_write(output_path, rows):
        return  # RM370: a pass that answered nothing leaves no table
    with atomic_writer(output_path, newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow({name: _cell(getattr(row, name)) for name in _FIELDNAMES})


def _cell(value: object) -> str:
    """`true`/`false`/empty for a tri-state, the value otherwise — matching the compiler's
    `_scalar_cell`, so reverse and this agree."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
