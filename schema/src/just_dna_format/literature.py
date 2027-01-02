"""The source-independent literature table (0.5).

`literature.csv` is the third derived-fact sidecar, and the first that is **not keyed on a variant**.
`frequencies.csv` describes an allele and `gene_metrics.csv` describes a gene; a literature row
describes a *citation* — the paper itself, not any variant that happens to cite it. Filled by
`just-dna-enricher`'s literature pass (PubMed esummary, the PMC ID converter, Europe PMC), consumed
and hashed by the compiler, never fetched by it.

**Why the citation is the grain.** A DOI, a PMCID and "does PubMed have this record" are properties of
the article. A module with three hundred variants citing five papers carries five rows here, not three
hundred with the same DOI repeated — the same argument that put gene constraint in its own table
rather than on every variant row (Principle 5, and the one-CSV-one-concern rule). It also keeps the
file legible to the human author the DSL exists for: five lines they can read.

**Two departures from the drafted column set, both decided by probing rather than by taste.**

*No `dataset`.* Every other fact table carries one because gnomAD ships numbered releases and a v4.1
count is a different fact from a v2.1.1 count. PubMed and Europe PMC publish no release identifier at
all — they are continuously updated — so the column could only ever be null or a fabricated label.
`fetched_at` is this table's currency marker instead.

**The article's licence lives here, per article, and there is deliberately no `pubmed` row in the
licence table** (0.6, RM46). The pass that writes this file introduces `pubmed` as a source and the
tier has no terms constant for it — because a literature source's terms are *per article, not per
source*. PubMed's metadata is one thing; the article belongs to its publisher, and Europe PMC's open
subset spans CC-BY, CC-BY-NC and bronze. A single `sources.csv` row reading "pubmed, fine" would be
right for a module citing only ids and **wrong** for one carrying a `provenance_quote` lifted from a
CC-BY-NC article — wrong in the dangerous direction, since that quote is publisher text in the
module's own *annotation* layer, which is exactly where the compile gate bites. So the terms are
recorded on the row that names the article, and the compiler reads them from here rather than joining
`sources.csv`. Quoting a non-commercial article **warns and never gates**: the format arbitrating
copyright is the same class of overreach as it arbitrating a clinical dispute.

*Quote checking is two counts, not one boolean.* A quote is authored per *study row*, while this table's
grain is the citation, and two study rows may cite one paper with different quotes. A single
`quote_found` flag would therefore have to lie about one of them. Integers round-trip through CSV
exactly — the same reasoning that keeps `allele_count`/`allele_number` integral in `frequencies.csv`
rather than storing a float.
"""

import hashlib
import html
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from just_dna_format.base import since, vocabulary
from just_dna_format.keys import cell_key, render
from just_dna_format.normalize import normalize_utc_timestamp
from just_dna_format.spec import StudyRow, extract_pmids
from just_dna_format.spelling import doi_key, doi_token
from just_dna_format.vocab import (
    VALID_FULLTEXT_STATUS,
    VALID_QUOTE_SOURCE,
    VALID_RESOLUTION_STATUS,
    check_vocab,
)

if TYPE_CHECKING:
    from just_dna_format.overrides import OverrideRow

# Fact columns feeding `integrity.literature_signature`. Deliberately narrow, and the exclusions carry
# the argument:
#
# `is_open_access` is **out** — an embargo lifting is the outside world changing, not the module. In
# the fact set it would move the signature with no authored edit anywhere, which is exactly the
# property that makes a fact-hash worth having.
#
# `license` / `share_alike` / `commercial_use` / `redistribution` are **out for the same reason**
# (0.6, RM46): a publisher re-licensing an article, or Europe PMC learning terms it did not hold last
# month, changes the world rather than the module. They sit beside `is_open_access`, not beside the
# identifiers.
#
# `quotes_authored` / `quotes_found` are **out** for two reasons: the first is derivable from
# `studies.csv` (so storing it as a fact duplicates one fact in two files), and the second depends on
# whether a fulltext happened to be retrievable on the day the pass ran.
#
# `fulltext_status` (0.8, RM258) is **out** for the same reason: it records how a fetch ended on the
# day it ran, so a re-ask that turns `unreachable` into `retrieved` changes the run, not the article.
#
# `quote_source` is **out** with `quotes_found`, whose denominator it labels: which text was searched
# (abstract, fulltext or fulltext with supplements) is what was retrievable on the day. `source`/`status`/`fetched_at` are the
# provenance columns, out as they are in every sibling.
#
# `doi_exists` / `doi_checked` are **out, and no reason was ever recorded** (RM365 found them so). They
# are the DOI half of the existence verdict beside `exists`, which is inside: `doi_exists` since 0.5.0,
# and `doi_checked`, which names the DOI it is a verdict about, since the 0.6 dogfood round. Neither
# ever joined this tuple. Adding them now would move every literature
# signature on disk — a correction a release has to declare — so the question is named here rather
# than settled by a test fix.
#
# `supplementary_files` is outside the signature: it records the archive's coverage at lookup time.
#
# `quote_digest` stays outside the fact hash because it names the inputs of a verdict (RM809).
# `title` stays outside because PubMed can correct it (RM810). Neither changes which article was cited.
#
# What remains is stable identity: which article this is, and whether the registry has it.
LITERATURE_FACT_FIELDS: tuple[str, ...] = (
    "pmid",
    "doi",
    "pmcid",
    "exists",
)


class LiteratureRow(BaseModel):
    """One cited article, keyed by its PubMed id.

    Standalone (not an `AuthoredModel`) for the same reason `ResolutionRow`/`FrequencyRow`/
    `GeneMetricsRow` are — a machine-produced reference fact rather than an authored annotation — with
    `extra="forbid"` so a typo'd column is caught rather than silently dropped.

    **An article that was read and not used belongs here too, uncited (S82).** A row no study, bin or
    pharm row names is kept in this CSV and dropped from the artifact with `literature_row_uncited` —
    which reads as bookkeeping for a citation the author deleted, and is also the home for the
    opposite case: a paper someone went and looked at, and did not build a row from. The record of the
    looking is the row; the compiler's dropping it is right, because nothing in the module joins to it.

    That case reached us as five `licensing.csv` rows at `layer=literature` naming Crossref, Europe
    PMC, OpenAlex, PubMed and Unpaywall, each saying no article text was taken. Those are the wrong
    home twice over: a literature source's terms are per **article** and live on this row (RM46), and
    a pass that contributed no row records no source (RM142). The consultation is a fact about a
    *paper*, not about a service — and a service consulted for a paper that yielded nothing has no
    obligation to record. Nothing is owed to `sources.csv` for reading an abstract.
    """

    #: What makes two rows the same row — the key the literature pass merges on. One article, one
    #: row: the PMID is the article's identity, and this table describes articles rather than the
    #: citations pointing at them (S51).
    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("pmid",)

    model_config = ConfigDict(extra="forbid")

    # ── identity ──
    pmid: str = Field(
        json_schema_extra=since("0.5.0"),
        description=(
            "PubMed id, digits only. Normalized from `StudyRow.pmid`, which is free-form and may "
            "carry several ids or a `[PMID: N]` wrapper (`spec.extract_pmids` does the extraction)."
        ),
    )

    # ── cross-registry identifiers (facts: which article this is) ──
    doi: str | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description=(
            "Digital Object Identifier for this PMID, as the registry reports it. Filled here rather "
            "than written back into `studies.csv`: the enricher does not edit authored files, because "
            "`content_signature` is defined as reference-independent."
        ),
    )
    pmcid: str | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description="PubMed Central id (`PMC…`) when the article is in PMC — the key to fulltext.",
    )
    exists: bool | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description=(
            "Whether PubMed returned a document summary for this id. False is a FACT (the citation "
            "does not resolve), distinct from null (never checked)."
        ),
    )

    # ── provenance and time-varying state (excluded from the fact hash) ──
    is_open_access: bool | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description=(
            "Whether Europe PMC reports retrievable open-access fulltext. Outside the fact set: "
            "embargoes lift, so this describes the world's state rather than the module's."
        ),
    )
    license: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The article's own licence, verbatim as the source spells it (Europe PMC writes `cc by`, "
            "`cc by-nc`, `cc by-nc-nd`, `cc0`). Per ARTICLE, never per source: PubMed's metadata and "
            "the publisher's text are different property, and the open subset spans all of those."
        ),
    )
    share_alike: bool | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Whether the article's licence is viral (the `-SA` family). Null when the terms could "
            "not be established — never false, which would state that they permit something."
        ),
    )
    commercial_use: bool | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Whether the article's licence permits commercial reuse (`-NC` makes it false). This is "
            "what a module quoting the article in `provenance_quote` has to answer for, since that "
            "quote is publisher text sitting in the module's own annotation layer."
        ),
    )
    redistribution: bool | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "Whether the article's licence permits passing the text on. A third axis, not a reading "
            "of the other two: CC BY-NC forbids sale and allows sharing."
        ),
    )
    quotes_authored: int | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        ge=0,
        description=(
            "How many study rows cite this article with a `provenance_quote`/`provenance_regex`. "
            "Derivable from studies.csv; carried here so the coverage figure is readable in one place."
        ),
    )
    quotes_found: int | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        ge=0,
        description=(
            "How many of those were located. **Null means not checked** (nothing retrievable), which "
            "is materially different from 0 (something was read and the quote was not in it). Read it "
            "with `quote_source`: a 0 against `abstract` means only the abstract was searched, so the "
            "quote may still be in the body."
        ),
    )
    quote_source: str | None = Field(
        default=None,
        description=(
            "How far the search reached: abstract, fulltext, or supplement (body and every file). "
            "Hits always settle. Misses settle for supplement, or for "
            "fulltext when `supplementary_files` is false."
        ),
        json_schema_extra={**vocabulary("quote_source", VALID_QUOTE_SOURCE), **since("0.5.0")},
    )
    supplementary_files: bool | None = Field(
        default=None,
        json_schema_extra=since("0.11.0"),
        description=(
            "Whether the source reports supplementary material for this article. Null when unknown. "
            "A fulltext miss settles a quote only when this is false."
        ),
    )
    fulltext_status: str | None = Field(
        default=None,
        description=(
            "How the fulltext question ended: retrieved|absent|unreachable|retired (RM258, RM361). "
            "`unreachable` means the request never got an answer, so the next run asks again while a quote is still open; "
            "`retired` means the service answered 410 for the route asked, which the next run asks "
            "again too; `absent` means no service holds a copy, which is permanent. Null means the question was not asked: no "
            "quote to check, or a row written before 0.8, which the next run asks once. Provenance "
            "about the fetch rather than a fact about the article, so it is outside "
            "`literature_signature` and a re-ask that heals a row moves no signature."
        ),
        json_schema_extra={**vocabulary("fulltext_status", VALID_FULLTEXT_STATUS), **since("0.8.0")},
    )
    doi_exists: bool | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description=(
            "Whether the authored/derived DOI resolves in Crossref. Independent of `exists`, which is "
            "PubMed's answer: a preprint, book or dataset has a DOI and no PMID, so this is the check "
            "that covers citations PubMed does not index at all. Read it with `doi_checked`, which "
            "names which DOI it is about."
        ),
    )
    doi_checked: str | None = Field(
        json_schema_extra=since("0.6.0"),
        default=None,
        description=(
            "The DOI `doi_exists` is a verdict about — the authored one where a study row supplied "
            "it, else the registry's. Recorded because this table is a **pin**: a re-run does not "
            "refetch a row it already has, so without it a stored 'does not resolve' would be "
            "re-attributed to whatever DOI the author writes next, and correcting the citation "
            "could not clear the finding. Null when Crossref was not asked."
        ),
    )
    quote_digest: str | None = Field(
        json_schema_extra=since("0.17.0"),
        default=None,
        pattern=r"^sha256:[0-9a-f]{64}$",
        description="Digest of the sorted quote and regex pairs, including repeats. Absent on older pins.",
    )
    title: str | None = Field(
        json_schema_extra=since("0.17.0"),
        default=None,
        description="PubMed summary title for comparison with each current quote. Empty means unknown.",
    )
    source: str | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description=(
            "Who supplied the identifiers (open vocabulary, e.g. pubmed, pmc-idconv, europepmc or manual). "
            "A quote refresh leaves this name unchanged. On a row with a quote_digest, "
            "the quote fields record the pass's search unless explicitly corrected by an override."
        ),
    )
    status: str | None = Field(
        default=None,
        description="Lookup outcome: resolved|not_found|ambiguous",
        json_schema_extra={**vocabulary("resolution_status", VALID_RESOLUTION_STATUS), **since("0.5.0")},
    )
    fetched_at: str | None = Field(
        json_schema_extra=since("0.5.0"),
        default=None,
        description="ISO-8601 UTC timestamp, second resolution (e.g. '2026-08-03T02:03:23Z'). Canonicalized on load; records when this row was last written by a pass, not when the source published anything",
    )

    @field_validator("pmid")
    @classmethod
    def _validate_pmid(cls, v: str) -> str:
        v = str(v).strip()
        if not v.isdigit():
            raise ValueError(
                f"pmid must be digits only here (the free-form authored form belongs in "
                f"studies.csv; use spec.extract_pmids to normalize it), got: {v!r}"
            )
        return v

    @field_validator("doi")
    @classmethod
    def _validate_doi(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip()
        if doi_token(v) is None:
            raise ValueError(f"doi must contain a DOI token (10.<registrant>/<suffix>), got: {v!r}")
        return v

    @field_validator("pmcid")
    @classmethod
    def _validate_pmcid(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip().upper()
        if not v.startswith("PMC") or not v[3:].isdigit():
            raise ValueError(f"pmcid must look like 'PMC1234567', got: {v!r}")
        return v

    @field_validator("status")
    @classmethod
    def _validate_status(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_RESOLUTION_STATUS, "status")

    @field_validator("quote_source")
    @classmethod
    def _validate_quote_source(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_QUOTE_SOURCE, "quote_source")

    @field_validator("fulltext_status")
    @classmethod
    def _validate_fulltext_status(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_FULLTEXT_STATUS, "fulltext_status")

    @field_validator("fetched_at", mode="before")
    @classmethod
    def _canonical_fetched_at(cls, v: object) -> str | None:
        """One spelling, enforced on load — see `normalize.normalize_utc_timestamp`."""
        return normalize_utc_timestamp(v if v is None or isinstance(v, str) else str(v))

    def quotes_checked(self) -> int:
        """How many of this citation's quotes a retrieved text SETTLED, found or missed (RM256, S109).

        Hits settle anywhere. A miss settles after a body and supplement search, or a fulltext search of an article
        explicitly recorded as having no supplementary files. A null count settles nothing.

        **One rule for both tiers.** The enricher's pass report and the compiler's manifest block both
        read it from here; the manifest once summed `quotes_found` over rows without it, so an
        abstract-only citation with twenty-four misses published as twenty-four quotes checked and
        missed while the enricher, one command earlier, had called all twenty-four unchecked.

        It reads the row as written. Whether `quotes_authored` still matches the quotes `studies.csv`
        carries is a staleness question answered elsewhere — the compiler's `quote_counter_stale`
        warning, and the enricher's `unexamined` count — and a stale row settles what it recorded.
        """
        return settled_quotes(
            self.quotes_authored,
            self.quotes_found,
            self.quote_source,
            supplementary_files=self.supplementary_files,
        )


def settled_quotes(
    quotes_authored: int | None,
    quotes_found: int | None,
    quote_source: str | None,
    *,
    supplementary_files: bool | None = None,
) -> int:
    """Count quotes that the searched text settled, including for a DOI-only citation.

    A hit anywhere settles. A miss settles for `supplement` (body and every file searched),
    or for `fulltext` with explicit evidence of no supplements. Omitting `supplementary_files`
    means unknown, as on a pre-0.11 row. A null found count leaves every quote undecided.
    """
    if quotes_found is None:
        return 0
    if quote_source == "supplement" or (quote_source == "fulltext" and supplementary_files is False):
        return quotes_authored if quotes_authored is not None else quotes_found
    return quotes_found


def normalized_quote(text: str) -> str:
    """Literal search spelling, also used for the verdict's input digest."""
    return " ".join(text.split()).casefold()


def quote_digest(studies: Sequence[StudyRow]) -> str:
    """Bind a citation's verdict to its sorted study-row pairs, keeping repeats (RM809, RM817).

    Either locator can settle a row, so splitting a pair or redistributing repeats can change the
    number found. Ignore rows with neither locator, just as the search does. The engine receives
    the pattern verbatim. Folding even its case can turn \\S into \\s.
    """
    locators = [
        (normalized_quote(study.provenance_quote or ""), study.provenance_regex or "")
        for study in studies
        if study.provenance_quote or study.provenance_regex
    ]
    payload = json.dumps(sorted(locators), ensure_ascii=False, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()


def quote_override_digests(overrides: Sequence["OverrideRow"]) -> dict[str, str | None]:
    """Index corrected verdicts by PMID. A missing binding must not inherit the pass's digest."""
    corrected = set()
    bindings = {}
    for change in overrides:
        if change.table != "literature.csv":
            continue
        pmid = render(cell_key(LiteratureRow, "pmid", change.subject))
        if change.field in {"quotes_found", "quote_source"}:
            corrected.add(pmid)
        elif change.field == "quote_digest":
            bindings[pmid] = change.value
    return {pmid: bindings.get(pmid) for pmid in sorted(corrected)}


def quote_pin_is_current(
    row: LiteratureRow, *, count: int, digest: str, override_digests: Mapping[str, str | None] | None = None
) -> bool:
    """A completed search binds the current locators even when it settled no verdict (RM809)."""
    if (row.quotes_authored or 0) != count:
        return False
    if not count:
        return True
    if override_digests is not None and override_digests.get(row.pmid, digest) != digest:
        return False
    return row.quote_digest == digest


def _title_words(text: str) -> str:
    # Crossref can carry inline JATS, including inside a word. Decode escaped markup first.
    plain = re.sub(r"</?[A-Za-z][^<>]*>", "", html.unescape(text))
    return " ".join(re.findall(r"[^\W_]+", plain.casefold()))


@dataclass
class TitleComparison:
    """Counts in study rows. A row citing several papers contributes at most once (RM810)."""

    compared: int = 0
    whole: int = 0
    partial: int = 0
    unknown: int = 0
    regex_only: int = 0
    whole_pmids: set[str] = field(default_factory=set)
    subjects: set[str] = field(default_factory=set)
    matched_subjects: set[str] = field(default_factory=set)
    unknown_subjects: set[str] = field(default_factory=set)


def compare_quote_titles(
    studies: Sequence[StudyRow],
    rows: Sequence[LiteratureRow],
    *,
    doi_titles: Mapping[str, str | None] | None = None,
) -> TitleComparison:
    """Compare current literal quotes to titles, including DOI-only answers when supplied.

    A minimum length cannot distinguish a sentence from a title. As in RM118, ignore case, spacing and a
    trailing period. Ignore other punctuation and registry markup too. A longer passage naming the
    paper is not the title. A shorter quote can occur in the body too, so count whole-word excerpts
    separately from full titles.

    A title normally occurs in its own fulltext. The four modules behind RM118 had 3,668
    rows quoting one title per PMID. A title match can make coverage look complete without
    locating evidence. A regex is just as copyable, but cannot be judged as a literal.
    """
    titles = {row.pmid: _title_words(row.title or "") for row in rows}
    absent = {row.pmid for row in rows if row.exists is False}
    result = TitleComparison()
    for study in studies:
        pmids = extract_pmids(study.pmid)
        if pmids:
            cited = {pmid: titles.get(pmid, "") for pmid in pmids if pmid not in absent}
        elif doi_titles is not None and study.doi:
            doi = doi_key(study.doi)
            cited = {doi: _title_words(doi_titles.get(doi) or "")}
        else:
            continue
        if not study.provenance_quote:
            if study.provenance_regex:
                # Counted, never a subject: a regex cannot be judged, so it alone raises no finding.
                result.regex_only += 1
            continue
        quote = _title_words(study.provenance_quote)
        whole = partial = unknown = compared = False
        for key, target in cited.items():
            if not target:
                unknown = True
                result.unknown_subjects.add(key)
                result.subjects.add(key)
                continue
            compared = True
            if quote.replace(" ", "") == target.replace(" ", ""):
                whole = True
                if pmids:
                    result.whole_pmids.add(key)
            elif quote and f" {quote} " in f" {target} ":
                partial = True
            else:
                continue
            result.matched_subjects.add(key)
            result.subjects.add(key)
        # A whole title settles the row even when a second citation has no title.
        # Still disclose the missing comparison for that citation.
        if unknown:
            result.unknown += 1
        if compared:
            result.compared += 1
        if whole:
            result.whole += 1
        elif partial:
            result.partial += 1
    return result
