"""Live gnomAD v4.1 queries — the third source in the network tier, and the first *rate-limited* one.

One GraphQL endpoint serves all three roles gnomAD plays here:

* `resolve_rsids`         — the resolver-chain link (rsID → loci), appended after live Ensembl;
* `fetch_frequencies`     — the frequency pass (coordinate → per-ancestry-group AC/AN);
* `fetch_gene_constraint` — the gene pass's live fallback (symbol → pLI/LOEUF/Z scores).

**Rate limiting is the design constraint, not an afterthought.** gnomAD allows 10 requests per IP per
60 seconds, so one request per variant is unusable — a forty-variant module would take four minutes.
Everything here is therefore *batched*: GraphQL field aliasing puts many `variant(...)` lookups in one
POST. Probed live, batches of 20 and 25 both succeeded while 29 returned HTTP 400, so the batch size is
**20** with a **6 second** pacing gate — one request per 6s is exactly the 10/minute budget, and about
200 variants/minute.

Pacing comes *before* retry on purpose. `tenacity` retries transport errors, timeouts and 429s, but a
blind retry spends the same budget that caused the 429; the gate is what keeps us inside the limit, and
the retry is only for the genuinely transient case.

**Partial failures are normal and must not sink a batch.** GraphQL reports per-alias failures in
`errors[]` while still returning `data` for every alias that worked — a probed 20-alias batch came back
`resolved=17, errors=3`. Treating a non-empty `errors[]` as total failure would discard 17 good rows, so
every parser here reads both halves.

The query shapes and field names were checked against the live schema by introspection rather than
recalled: `variant(variantId:|rsid:|vrsId:, dataset:)`, `variant_search(query:, dataset:)`,
`gene(gene_symbol:, reference_genome:)`, and a `VariantPopulation` that carries `ac`/`an` but
deliberately **no `af`** — the frequency is ours to compute.
"""

import logging
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import NotRequired, TypedDict

import httpx
from just_dna_format.gene_metrics import normalize_constraint_flags as normalize_constraint_flags
from just_dna_format.vocab import normalize_population, population_sort_key
from just_dna_format.vrs import in_pseudoautosomal_region, normalize_chrom
from pydantic.config import JsonDict
from tenacity import retry

from just_dna_enricher.net import (
    UNREACHABLE,
    EndpointRetired,
    PacingGate,
    UnexpectedJsonShape,
    _jittered_backoff,
    _json_array,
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
    retry_if_transient,
)
from just_dna_enricher.sequences import ResolvedLocus, per_alt_loci

logger = logging.getLogger(__name__)

DEFAULT_GNOMAD_ENDPOINT = "https://gnomad.broadinstitute.org/api"
# The v4 dataset id the GraphQL API expects (a `DatasetId` enum literal, so it is interpolated
# unquoted), and the frequency subset we read. `joint` combines the exome and genome callsets — the
# widest denominator, and what the gnomAD browser shows by default, so a curator comparing our number
# against the website sees the same one.
DEFAULT_DATASET = "gnomad_r4"
DEFAULT_FREQUENCY_SET = "joint"
# The `dataset` FACT stamped onto every emitted row: the release the numbers describe, not the API we
# happened to call. A v4.1 count and a v2.1.1 count are different facts, so this is inside the fact set.
FREQUENCY_DATASET_LABEL = "gnomad_v4.1_joint"
# The two constraint routes get different labels, because nothing makes them the same release: the
# snapshot is the release it was built from, and the API is whatever gnomAD serves today. In August they
# did differ, which is the opposite of what the plan expected (a test asserting the snapshot and the live
# API agree for BRCA1 within float tolerance):
#
#   BRCA1   bulk v4.1 TSV: pLI 1.55e-34, LOEUF 0.885, mis_z 2.338
#           live API     : pLI 5.52e-38, LOEUF 0.928, mis_z 1.734
#   MYH7    bulk v4.1 TSV: LOEUF 0.644, mis_z 6.806
#           live API     : LOEUF 0.662, mis_z 7.379
#
# Same gene, same MANE transcript (ENST00000357654 for BRCA1) — so this is not a transcript-pick
# difference. **What it is a difference between was misread at 0.5.0, and corrected by RM417
# (2026-11-07).** The note read the live numbers as "the widely-cited v2.1.1 LOEUFs" and labelled every
# API row `gnomad_v2.1.1_constraint`; that was a recall, never a measurement. gnomAD 4.1.1 (2026-03-25)
# recomputed constraint, and 4.1.2's bulk file gives BRCA1 exactly 5.5171e-38 / 0.92759 / 1.7336 and
# MYH7 0.66247 / 7.3787, the pairs above; asked on 2026-11-07, the API answered chrX's DMD, which no
# release before 4.1.1 has constraint for, with 4.1.2's numbers to every digit. So the two columns
# above are 4.1 against 4.1.1+, and the API serves 4.1.1 or later.
#
# The API's answer names no release, so its rows carry a **route label that claims none** (the pm's
# ruling on RM417): a measured "4.1.2" is true only until gnomAD moves the API without notice, and this
# lane broke once already by naming a release it had recalled. `dataset` stays inside
# `GENE_METRICS_FACT_FIELDS`, so the two routes still hash apart.
#: The snapshot lane's default release (RM410: 4.1.2, the one `cache pull` brings), used only until a
#: snapshot is provisioned; a provisioned snapshot's rows say its own `release.json` label (RM373).
CONSTRAINT_DATASET_LABEL = "gnomad_v4.1.2_constraint"
API_CONSTRAINT_DATASET_LABEL = "gnomad_api_constraint"
#: The label API rows carried from 0.5.0 to RM417. Read only: a row still holding it is the pass's own
#: (a re-run adds nothing), and it holds whatever the API served on its `fetched_at`, v4.x, never v2.1.1.
_RETIRED_API_CONSTRAINT_DATASET_LABEL = "gnomad_v2.1.1_constraint"

# The assembly gnomAD v4 coordinates are on. A source convention, so it lives here beside `covers_locus`
# rather than in the pass that queries — and it is a *constant*, not a parameter, because there is one
# v4 and it is GRCh38-only (v2.1.1 was GRCh37, and asking this API for a GRCh37 position does not
# request a GRCh37 answer, it requests a GRCh38 one at that number).
#
# Named because the frequency pass has to compare against it. `chrom-pos-ref-alt` carries no build, so a
# GRCh37 coordinate is a perfectly well-formed request that returns whatever GRCh38 variant sits at that
# number — a wrong-variant fact rather than an error, which is the worst shape a fetch can have.
FREQUENCY_GENOME_BUILD = "GRCh38"

# The exact message gnomAD returns for an rsID mapping to more than one variant — matched to trigger
# the `variant_search` fallback. Any other message is a genuine failure for that alias.
_MULTIPLE_VARIANTS_RE = re.compile(r"multiple variants found", re.IGNORECASE)
# Sex-stratified population ids (`XX`, `XY`, `nfe_XX`, ...). Sex is a second axis, orthogonal to
# ancestry group (Principle 5), so this pass drops them rather than folding them into `population`.
_SEX_SUFFIX_RE = re.compile(r"(^|_)(XX|XY)$")
# A gnomAD variantId is `chrom-pos-ref-alt`.
_VARIANT_ID_RE = re.compile(r"^(?P<chrom>[^-]+)-(?P<pos>\d+)-(?P<ref>[A-Za-z]+)-(?P<alt>[A-Za-z]+)$")


def covers_locus(chrom: str | None, start: int | None, *, build: str = "GRCh38") -> bool | None:
    """Is this locus inside gnomAD's callset at all? **Three-valued**, and `None` means "cannot say".

    gnomAD excludes the **Y pseudoautosomal region**: like a standard GRCh38 analysis set it hard-masks
    the Y PAR, because those bases are a duplicate of the X PAR and reads there cannot be placed. Probed
    live 2026-08-04 — `region(chrom:"X", 640000-641500)` serves **880** variants and the identical
    interval on Y serves **none**, while a single-variant lookup for `Y-640851-C-T` returns
    `Variant not found` where `X-640851-C-T` resolves.

    That matters because "the source has no such allele" and "the source does not look here" are
    different answers, and only the first is a fact. Without this, the one-to-many expansion of a PAR
    rsID handed the frequency pass a Y locus, gnomAD said nothing, and the pass recorded `not_found` —
    an absence nobody established. Three-valued so an unknown build withholds rather than asserting
    coverage it cannot vouch for (PAR intervals are per-assembly — RM15).

    **This is a source convention and it lives here, in the network tier.** The PAR *geometry* is an
    assembly constant and belongs to the format tier (`vrs.in_pseudoautosomal_region`); "gnomAD masks
    it" is a fact about gnomAD, and Principle 2 makes the enricher the only tier permitted to hold one.
    """
    if build != "GRCh38":
        return None
    in_par = in_pseudoautosomal_region(chrom, start, build=build)
    # Left uncollapsed on purpose: `return not (...)` would read as a two-valued answer, and the
    # `None` above is the third. Keeping the branches apart keeps the three outcomes visible.
    if normalize_chrom(chrom) == "Y" and in_par is True:  # noqa: SIM103
        return False
    return True


class GnomadError(RuntimeError):
    """A gnomAD query failed outright (transport, HTTP status, or a malformed response body)."""


class RateLimitedError(GnomadError):
    """gnomAD answered HTTP 429. Retried with backoff; the pacing gate should normally prevent it."""


class GnomadRetired(GnomadError, EndpointRetired):
    """gnomAD answered HTTP 410: it retired the endpoint asked (RM354). A fact about the source, not an
    outage, and not retried; a `GnomadError` so every existing handler still catches it."""


@dataclass
class GnomadSettings:
    endpoint: str = DEFAULT_GNOMAD_ENDPOINT
    dataset: str = DEFAULT_DATASET
    frequency_set: str = DEFAULT_FREQUENCY_SET
    reference_genome: str = "GRCh38"
    #: Aliases per POST. 20 is inside the probed ceiling (25 worked; 29 was rejected with HTTP 400).
    batch_size: int = 20
    #: Seconds between requests — 6.0 is exactly gnomAD's stated 10-per-60s budget.
    min_request_interval: float = 6.0
    timeout: float = 30.0

    def __post_init__(self) -> None:
        self._check()

    def _check(self) -> None:
        """Refuse a `batch_size` below 1, here and again where the batched reads read it (RM455)."""
        check_batch_size(type(self).__name__, self.batch_size)


def _alias(index: int) -> str:
    """A GraphQL-legal alias for batch slot `index`. Positional, so mapping a response back is index
    arithmetic rather than string surgery on ids that may contain any character (`11-5227002-T-A` is
    not a legal alias, and neither is a gene symbol with a hyphen)."""
    return f"v{index}"


def _gql_string(value: str) -> str:
    """Escape a Python string into a GraphQL string literal.

    These are rsIDs, variant ids and gene symbols from a spec file — not free-form user input — but a
    stray quote or backslash would silently corrupt the *whole batch* (every alias in it), so escaping
    is cheap insurance against one bad cell taking twenty good lookups down with it.
    """
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


#: Pathless error messages that are a **record being absent**, not the request being wrong.
#:
#: gnomAD answers an unknown `variantId` with `{"message": "Variant not found"}` and **no `path`
#: key at all**, while still returning `data` with a `null` at that alias. So the absence is already
#: fully represented in `data` — the error is commentary on it — and treating a pathless error as a
#: broken query made one missing variant abort the whole `frequencies` pass with a traceback, taking
#: the batch's good rows with it. A module carrying a variant gnomAD lacks is ordinary (that is what
#: `VALID_FREQUENCY_STATUS`'s `not_found` member is for), so this was every real module.
#:
#: Matched on the message because there is nothing else to match on: with no path, the error cannot
#: be attributed to an alias, and it does not need to be — the null node is the per-row answer.
_ABSENCE_MESSAGES: frozenset[str] = frozenset({"variant not found"})
#: An alias error that is gnomAD's answer that the record is absent (RM361): "Variant not found",
#: "Gene not found". Any other alias error is a question that went unanswered.
_NOT_FOUND = re.compile(r"\bnot found\b", re.IGNORECASE)


class _QueryError(TypedDict, total=False):
    """Fields read from a single QueryError record."""

    message: str
    path: list[str | int]


class _QueryResult(TypedDict, total=False):
    """Fields read from a single QueryResult record."""

    errors: list[_QueryError]
    data: dict[str, JsonDict | list[JsonDict] | None]


def _errors_by_alias(
    payload: _QueryResult, per_subject: tuple[re.Pattern[str], ...] = ()
) -> tuple[dict[str, str], list[str], list[str], list[str]]:
    """Split GraphQL `errors[]` into per-alias failures, absences, per-subject answers and whole-request failures.

    An error carrying a `path` names the alias that failed. One with no path is *usually* a
    whole-request problem — a syntax error, an unknown field — and those must raise: swallowing a
    broken query and returning "nothing found" would hide our own bug behind an innocent-looking
    empty table. The exception is a pathless error that says a record is simply absent
    (`_ABSENCE_MESSAGES`), which gnomAD reports alongside a `null` node for exactly that alias.

    A caller may name pathless messages that are an answer about some subject of the batch rather than
    a broken request (`per_subject`): since 2026-12 gnomAD sends "Multiple variants found" for a
    multi-allelic rsID with no `path`, and out of alias order (RM631), so it can be attributed to no
    alias. Those come back on their own, for the caller to act on its `null` nodes.

    Telling these apart is what lets a batch keep its 17 good rows while reporting its 3 bad ones,
    and keeps a variant gnomAD has never heard of from being an error at all.
    """
    by_alias: dict[str, str] = {}
    absences: list[str] = []
    answers: list[str] = []
    fatal: list[str] = []
    for err in payload.get("errors") or []:
        path = err.get("path") or []
        message = str(err.get("message", "unknown error"))
        if path:
            by_alias[str(path[0])] = message
        elif message.strip().lower() in _ABSENCE_MESSAGES:
            absences.append(message)
        elif any(pattern.search(message) for pattern in per_subject):
            answers.append(message)
        else:
            fatal.append(message)
    return by_alias, absences, answers, fatal


def _loci_from_variant_ids(variant_ids: Iterable[str]) -> list[ResolvedLocus]:
    """Fold `chrom-pos-ref-alt` ids into the resolver's locus shape, one entry per (chrom,pos,ref).

    Through `sequences.per_alt_loci`, the one regroup every link uses (RM381): each ALT in its own
    trimmed spelling, alts at one locus in a sorted comma-joined cell, loci sorted by
    `(chrom, start, ref)` (P7). gnomAD's ids are already one minimal allele each, so the trim is the
    shared mechanism rather than a repair here.
    """
    alleles: list[tuple[str, int, str, str]] = []
    for variant_id in variant_ids:
        match = _VARIANT_ID_RE.match(variant_id.strip())
        if match is None:
            logger.warning("gnomAD returned an unparseable variant id %r; skipping", variant_id)
            continue
        alleles.append((match["chrom"], int(match["pos"]), match["ref"].upper(), match["alt"].upper()))
    return per_alt_loci(alleles)


class PopulationCounts(TypedDict):
    """Counts for one ancestry or the joint population, including unknown counts."""

    population: str
    allele_count: int | None
    allele_number: int | None
    homozygote_count: int | None
    hemizygote_count: int | None
    faf95: NotRequired[float | None]


class FrequencyAnswer(TypedDict):
    """One gnomAD variant answer with its identifiers and population counts."""

    populations: list[PopulationCounts]
    caid: str | None
    vrs_id: str | None
    rsid: str | None


def _populations_from_joint(joint: Mapping[str, object]) -> list[PopulationCounts]:
    """Reduce a `joint` block to one deterministic row per ancestry group.

    Three things the raw payload does that this undoes, all probed on `11-5227002-T-A`:

    - it carries **sex splits** (`nfe_XX`, `XY`) beside ancestry groups — a second axis, dropped here;
    - it lists `XX`/`XY` **twice** — so a naive pass would double-count;
    - it names the whole-dataset row with a **bare empty id** — mapped to `global`.

    Server order is not preserved: it is not promised and the emitted table must be byte-stable
    (Principle 7), so `population_sort_key` imposes the canonical order instead.
    """
    rows: dict[str, PopulationCounts] = {}
    populations = joint.get("populations")
    if populations is None:
        populations = []
    if not isinstance(populations, list):
        raise UnexpectedJsonShape(f"Expected a population list, found {type(populations).__name__}")
    for entry in populations:
        if not isinstance(entry, dict):
            raise UnexpectedJsonShape(f"Expected population counts, found {type(entry).__name__}")
        raw_id = _json_text(entry.get("id"), expected="population id", nullable=False)
        if _SEX_SUFFIX_RE.search(raw_id):
            continue
        population = normalize_population(raw_id)
        if population in rows:  # the duplicated-entry case; first occurrence wins
            continue
        rows[population] = {
            "population": population,
            "allele_count": _json_number(
                entry.get("ac"), expected="an allele count (entry.ac)", integer=True
            ),
            "allele_number": _json_number(
                entry.get("an"), expected="an allele count (entry.an)", integer=True
            ),
            "homozygote_count": _json_number(
                entry.get("homozygote_count"),
                expected="an allele count (entry.homozygote_count)",
                integer=True,
            ),
            "hemizygote_count": _json_number(
                entry.get("hemizygote_count"),
                expected="an allele count (entry.hemizygote_count)",
                integer=True,
            ),
        }
    # The whole-dataset row: gnomAD usually supplies it as the bare-id entry, but fall back to the
    # top-level joint counts so `global` is never missing (a consumer's denominator of first resort).
    if "global" not in rows and joint.get("an") is not None:
        rows["global"] = {
            "population": "global",
            "allele_count": _json_number(
                joint.get("ac"), expected="an allele count (joint.ac)", integer=True
            ),
            "allele_number": _json_number(
                joint.get("an"), expected="an allele count (joint.an)", integer=True
            ),
            "homozygote_count": _json_number(
                joint.get("homozygote_count"),
                expected="an allele count (joint.homozygote_count)",
                integer=True,
            ),
            "hemizygote_count": _json_number(
                joint.get("hemizygote_count"),
                expected="an allele count (joint.hemizygote_count)",
                integer=True,
            ),
        }
    # The API reports ONE faf95 with a named owning group (gnomAD's VCF has one per group, which this
    # client does not read: RM759), so it lands on that group's row and stays null
    # everywhere else — no extra column, no field meaning different things on different rows.
    faf95 = joint.get("faf95")
    if faf95 is None:
        faf95 = {}
    if not isinstance(faf95, dict):
        raise UnexpectedJsonShape(f"Expected frequency bounds, found {type(faf95).__name__}")
    owner = (
        normalize_population(_json_text(faf95.get("popmax_population"), expected="popmax_population") or "")
        if faf95
        else None
    )
    bound = _json_number(faf95.get("popmax"), expected="faf95.popmax")
    if owner and owner in rows and bound is not None:
        rows[owner]["faf95"] = bound
    return sorted(rows.values(), key=lambda r: population_sort_key(r["population"]))


@dataclass
class GnomadClient:
    """Batched, paced gnomAD GraphQL client. Reused across a pass, so one gate covers every request."""

    settings: GnomadSettings = field(default_factory=GnomadSettings)
    gate: PacingGate | None = None
    _client: httpx.Client | None = None
    #: `subject -> reason` for every subject a batch answered with an error rather than a record or an
    #: absence (RM361): a per-alias timeout or internal error. Such a subject is missing from the
    #: method's result exactly as an absent one is, so a caller that writes `not_found` for a missing
    #: subject reads this first; the reason is `net.UNREACHABLE`. Accumulates over the client's life.
    unanswered: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.settings.min_request_interval)
        return self.gate

    def _note_unanswered(
        self, errors: dict[str, str], subjects: list[str], *, also_answers: tuple[re.Pattern[str], ...] = ()
    ) -> None:
        """Record every subject whose alias carries an error that is neither an absence nor, for the
        caller, an answer of its own (`also_answers`, e.g. "Multiple variants found")."""
        for i, subject in enumerate(subjects):
            # The latest answer for a subject wins: an error on an earlier call is not this one's.
            self.unanswered.pop(subject, None)
            message = errors.get(_alias(i))
            if message is None or _NOT_FOUND.search(message):
                # gnomAD's absence, pathless ("Variant not found") or on the alias ("Gene not found").
                continue
            if any(pattern.search(message) for pattern in also_answers):
                continue
            self.unanswered[subject] = UNREACHABLE

    def _raise_if_unreadable(
        self, wanted: list[str], failure: tuple[str, UnexpectedJsonShape] | None
    ) -> None:
        # An empty result need not mean failure. A readable absence is an answer, even if the
        # only other subject was malformed. Check this call's subjects across all its batches.
        if failure is not None and all(subject in self.unanswered for subject in wanted):
            detail, cause = failure
            raise GnomadError(f"{detail}: {cause}") from cause

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.settings.timeout)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "GnomadClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # ── transport ──────────────────────────────────────────────────────────────────────────────
    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(4),
        wait=_jittered_backoff(base=2.0, cap=30.0),
        # A 5xx or a 429 only (RM354): a permanent 4xx answers the same on every attempt.
        retry=retry_if_transient(RateLimitedError),
        reraise=True,
    )
    def _request(self, query: str) -> _QueryResult:
        """The retrying half, kept separate so the translation below sits *outside* the retry.

        Wrapping inside would defeat the decorator, exactly as `cpic._request` records: the retry
        predicate tests `httpx.HTTPStatusError`, and a `GnomadError` raised here would be a
        first-and-final attempt.

        A 429 is retried with backoff *on top of* the pacing gate — the gate is what should normally
        prevent it, so one getting through means the server is stricter than advertised or another
        process shares this IP, and backing off is the only correct response. That branch stays
        **inside** this method and **before** `raise_for_status()`: `RateLimitedError` is what the
        predicate above matches, and it carries the diagnosis a bare 429 status does not.
        """
        self._pace().wait()
        response = self._http().post(self.settings.endpoint, json={"query": query})
        if response.status_code == 429:
            raise RateLimitedError("gnomAD returned HTTP 429 (rate limited)")
        response.raise_for_status()
        result: _QueryResult = response.json()
        return result

    def _post(self, query: str) -> _QueryResult:
        """Every way this client can fail, spelled as `GnomadError` (RM97).

        `@client-exception-contract`: retry, then translate, **both legs**. This method used to be
        the retrying one, and it leaked twice over. `raise_for_status()` sat outside its `try`, so a
        persistent 5xx left as a raw `httpx.HTTPStatusError` — and `HTTPStatusError` was in neither
        retry list, so it was not even retried first. The transport leg was re-raised bare on purpose,
        for the decorator to see, and then escaped just as raw once `reraise=True` exhausted the
        attempts. `response.json()` could raise `ValueError` past both.

        What that cost is one caller down: `enrich()` catches `GnomadError` under the comment "a
        last-resort link must not sink the whole enrichment", and a 502 sank it anyway. The repair is
        `cpic.py`/`pharmvar.py`'s, which carried it with the R2-13 narrative for a release while these
        two did not.
        """
        try:
            payload = self._request(query)
            _json_object(payload, expected="a gnomAD reply")
            _json_object(payload.get("data"), expected="gnomAD data", null_as_empty=True)
            for error in _json_array(payload.get("errors"), expected="GraphQL errors", null_as_empty=True):
                entry = _json_object(error, expected="a GraphQL error")
                path = _json_array(entry.get("path"), expected="an error path", null_as_empty=True)
                if path:
                    _json_text(path[0], expected="GraphQL error path alias", nullable=False)
                _json_text(
                    entry.get("message", "unknown error"), expected="GraphQL error message", nullable=False
                )
            return payload
        except (httpx.TransportError, httpx.HTTPStatusError, ValueError, UnexpectedJsonShape) as exc:
            raise_if_retired(exc, GnomadRetired, "gnomAD")
            raise GnomadError(f"gnomAD request failed: {exc}") from exc

    def _post_batch(
        self, fields: list[str], *, what: str, per_subject: tuple[re.Pattern[str], ...] = ()
    ) -> tuple[dict[str, JsonDict | list[JsonDict] | None], dict[str, str], list[str]]:
        """Run one aliased batch, returning `(data, per-alias errors, pathless per-subject answers)`.

        The per-alias errors are handed back rather than swallowed because they are *data* to the
        caller: `resolve_rsids` reads them to spot the "Multiple variants found" case and reroute those
        rsIDs through `variant_search`. A whole-request error IS raised — that is a bug in our query,
        not a missing record, and returning "nothing found" would hide it behind an innocent-looking
        empty table. A pathless *absence* is neither (see `_ABSENCE_MESSAGES`): the null node at that
        alias already says it, so it is logged and the batch carries on. A pathless message the caller
        names in `per_subject` is handed back too, since only the caller knows what it answers (RM631);
        for every other caller it still raises.
        """
        payload = self._post("{\n" + "\n".join(fields) + "\n}")
        by_alias, absences, answers, fatal = _errors_by_alias(payload, per_subject)
        if fatal:
            raise GnomadError(f"gnomAD {what} query failed: {'; '.join(fatal)}")
        if absences:
            logger.info(
                "gnomAD %s: %d/%d of the batch are not in %s (recorded as not found)",
                what,
                len(absences),
                len(fields),
                self.settings.dataset,
            )
        if by_alias:
            logger.info(
                "gnomAD %s: %d/%d aliases returned an error (partial results kept)",
                what,
                len(by_alias),
                len(fields),
            )
        return payload.get("data") or {}, by_alias, answers

    # ── role 1: the resolver-chain link ────────────────────────────────────────────────────────
    def resolve_rsids(self, rsids: list[str]) -> dict[str, list[ResolvedLocus]]:
        """`rsid -> [{chrom, start, ref, alts}, ...]`, shaped exactly like the cache links' output.

        A **multi-allelic rsID cannot be looked up by rsID**: gnomAD answers `rs334` with "Multiple
        variants found, query using variant ID to select one." rather than a record. That is not an
        error to swallow — `rs334` is sickle-cell, a variant a module is very likely to carry — so those
        rsIDs are collected and retried through `variant_search`, which does return every matching
        variant id, and the alleles are aggregated into one locus. An rsID that returns nothing at all
        is simply absent from the result (the caller falls through to "not found").

        gnomAD now sends that message with no `path` and out of alias order (RM631), and an ambiguous
        rsID's `null` node looks like an absent one's. So in a batch carrying a pathless "Multiple
        variants found", every `null` node with no error of its own is rerouted: an absent rsID costs
        one place in the batched search and comes back empty, still "not found".
        """
        self.settings._check()  # a field may have been set since the settings were built (RM455)
        wanted = dedupe(r for r in rsids if r)
        if not wanted:
            return {}
        out: dict[str, list[ResolvedLocus]] = {}
        failure: tuple[str, UnexpectedJsonShape] | None = None
        ambiguous: list[str] = []
        for batch in batched(wanted, self.settings.batch_size):
            fields = [
                f"{_alias(i)}: variant(rsid: {_gql_string(rsid)}, dataset: {self.settings.dataset}) "
                f"{{ variant_id }}"
                for i, rsid in enumerate(batch)
            ]
            data, errors, pathless = self._post_batch(
                fields, what="rsid resolution", per_subject=(_MULTIPLE_VARIANTS_RE,)
            )
            self._note_unanswered(errors, batch, also_answers=(_MULTIPLE_VARIANTS_RE,))
            for i, rsid in enumerate(batch):
                alias = _alias(i)
                message = errors.get(alias)
                try:
                    node = _json_object(data.get(alias), expected="a variant", null_as_empty=True)
                    variant = _json_text(node.get("variant_id"), expected="a variant identifier")
                except UnexpectedJsonShape as exc:
                    self.unanswered[rsid] = could_not_ask_reason(exc)
                    failure = (f"gnomAD variant for {rsid}", exc)
                    continue
                if variant:
                    out[rsid] = _loci_from_variant_ids([variant])
                elif (message is not None and _MULTIPLE_VARIANTS_RE.search(message)) or (
                    message is None and pathless
                ):
                    ambiguous.append(rsid)
        for batch in batched(ambiguous, self.settings.batch_size):
            fields = [
                f"{_alias(i)}: variant_search(query: {_gql_string(rsid)}, "
                f"dataset: {self.settings.dataset}) {{ variant_id }}"
                for i, rsid in enumerate(batch)
            ]
            data, errors, _ = self._post_batch(fields, what="rsid search")
            self._note_unanswered(errors, batch)
            for i, rsid in enumerate(batch):
                try:
                    hits = data.get(_alias(i))
                    if hits is None:
                        continue
                    if not isinstance(hits, list):
                        raise UnexpectedJsonShape(f"Expected search hits, found {type(hits).__name__}")
                    ids = []
                    for hit in hits:
                        item = _json_object(hit, expected="a search hit")
                        variant = _json_text(item.get("variant_id"), expected="a variant identifier")
                        if variant:
                            ids.append(variant)
                except UnexpectedJsonShape as exc:
                    self.unanswered[rsid] = could_not_ask_reason(exc)
                    failure = (f"gnomAD search for {rsid}", exc)
                    continue
                if ids:
                    out[rsid] = _loci_from_variant_ids(ids)
        self._raise_if_unreadable(wanted, failure)
        return out

    # ── role 2: the frequency pass ─────────────────────────────────────────────────────────────
    def fetch_frequencies(self, variant_ids: list[str]) -> dict[str, FrequencyAnswer]:
        """`variantId -> {populations: [...], caid, vrs_id}` for already-resolved coordinates.

        The multi-allelic-rsID problem does not arise here: this pass keys on `chrom-pos-ref-alt`,
        which names exactly one allele. Each population entry carries AC/AN — never a frequency, which
        the API does not expose per group and which we compute from the counts instead.
        """
        self.settings._check()  # a field may have been set since the settings were built (RM455)
        wanted = dedupe(v for v in variant_ids if v)
        if not wanted:
            return {}
        subset = self.settings.frequency_set
        out: dict[str, FrequencyAnswer] = {}
        failure: tuple[str, UnexpectedJsonShape] | None = None
        for batch in batched(wanted, self.settings.batch_size):
            fields = [
                f"{_alias(i)}: variant(variantId: {_gql_string(vid)}, dataset: {self.settings.dataset}) "
                f"{{ variant_id caid rsids vrs {{ _id }} "
                f"{subset} {{ ac an homozygote_count hemizygote_count "
                f"faf95 {{ popmax popmax_population }} "
                f"populations {{ id ac an homozygote_count hemizygote_count }} }} }}"
                for i, vid in enumerate(batch)
            ]
            data, errors, _ = self._post_batch(fields, what="frequency")
            self._note_unanswered(errors, batch)
            for i, vid in enumerate(batch):
                node = data.get(_alias(i))
                if node is None:
                    continue
                try:
                    node = _json_object(node, expected="frequency data")
                    if not node:
                        continue
                    joint = _json_object(node.get(subset), null_as_empty=True, expected="a frequency record")
                    vrs = _json_object(node.get("vrs"), null_as_empty=True, expected="a VRS record")
                    rsids = [
                        _json_text(rsid, expected="a variant identifier (rsids)", nullable=False)
                        for rsid in _json_array(
                            node.get("rsids"), null_as_empty=True, expected="an rsID list"
                        )
                    ]
                    out[vid] = {
                        "populations": _populations_from_joint(joint),
                        "caid": _json_text(node.get("caid"), expected="caid"),
                        "vrs_id": _json_text(vrs.get("_id"), expected="vrs._id"),
                        # One rsID only when gnomAD reports exactly one: several means the id is
                        # position-level over multiple alleles, and picking one would mis-attribute it.
                        "rsid": rsids[0] if len(rsids) == 1 else None,
                    }
                except UnexpectedJsonShape as exc:
                    self.unanswered[vid] = could_not_ask_reason(exc)
                    failure = (f"gnomAD frequency for {vid}", exc)
                    continue
        self._raise_if_unreadable(wanted, failure)
        return out

    # ── role 3: the gene pass's live fallback ──────────────────────────────────────────────────
    def fetch_gene_constraint(self, symbols: list[str]) -> dict[str, JsonDict]:
        """`gene symbol -> constraint metrics dict` (empty entry omitted).

        A module has tens of genes at most, so this is one or two batched requests — which is why the
        gene pass can fall back to the live API without the rate limit mattering, while the frequency
        pass cannot go the other way and ship an offline snapshot.
        """
        self.settings._check()  # a field may have been set since the settings were built (RM455)
        wanted = dedupe(s for s in symbols if s)
        if not wanted:
            return {}
        out: dict[str, JsonDict] = {}
        failure: tuple[str, UnexpectedJsonShape] | None = None
        for batch in batched(wanted, self.settings.batch_size):
            fields = [
                f"{_alias(i)}: gene(gene_symbol: {_gql_string(symbol)}, "
                f"reference_genome: {self.settings.reference_genome}) "
                f"{{ gene_id symbol mane_select_transcript {{ ensembl_id }} "
                f"gnomad_constraint {{ pli oe_lof oe_lof_lower oe_lof_upper oe_mis "
                f"lof_z mis_z syn_z obs_lof exp_lof flags }} }}"
                for i, symbol in enumerate(batch)
            ]
            data, errors, _ = self._post_batch(fields, what="gene constraint")
            self._note_unanswered(errors, batch)
            for i, symbol in enumerate(batch):
                node = data.get(_alias(i))
                if node is None:
                    continue
                try:
                    node = _json_object(node, expected="gene data")
                    constraint = node.get("gnomad_constraint")
                    if constraint is None:
                        continue
                    mane = _json_object(
                        node.get("mane_select_transcript"), null_as_empty=True, expected="a transcript record"
                    )
                    constraint = _json_object(constraint, expected="a constraint record")
                    if not constraint:
                        continue
                    flags = _json_array(
                        constraint.get("flags"), expected="constraint flags", null_as_empty=True
                    )
                    for flag in flags:
                        _json_text(flag, expected="a constraint flags entry", nullable=False)
                    transcript = _json_text(mane.get("ensembl_id"), expected="ensembl_id")
                    out[symbol] = {
                        "gene": _json_text(node.get("symbol"), expected="symbol") or symbol,
                        "gene_id": _json_text(node.get("gene_id"), expected="gene_id"),
                        "transcript": transcript,
                        # The live route returns the gene's MANE Select transcript alongside its
                        # constraint, so when both are present the metrics are the MANE ones by
                        # construction — unlike the bulk TSV, where the row has to be picked.
                        "mane_select": bool(transcript) or None,
                        "pli": _json_number(constraint.get("pli"), expected="gnomad_constraint.pli"),
                        "loeuf": _json_number(
                            constraint.get("oe_lof_upper"), expected="gnomad_constraint.oe_lof_upper"
                        ),
                        "oe_lof": _json_number(constraint.get("oe_lof"), expected="gnomad_constraint.oe_lof"),
                        "oe_lof_lower": _json_number(
                            constraint.get("oe_lof_lower"), expected="gnomad_constraint.oe_lof_lower"
                        ),
                        "lof_z": _json_number(constraint.get("lof_z"), expected="gnomad_constraint.lof_z"),
                        "mis_z": _json_number(constraint.get("mis_z"), expected="gnomad_constraint.mis_z"),
                        "syn_z": _json_number(constraint.get("syn_z"), expected="gnomad_constraint.syn_z"),
                        "oe_mis": _json_number(constraint.get("oe_mis"), expected="gnomad_constraint.oe_mis"),
                        "obs_lof": _json_number(
                            constraint.get("obs_lof"), expected="gnomad_constraint.obs_lof"
                        ),
                        "exp_lof": _json_number(
                            constraint.get("exp_lof"), expected="gnomad_constraint.exp_lof"
                        ),
                        "constraint_flags": normalize_constraint_flags(flags),
                    }
                except UnexpectedJsonShape as exc:
                    self.unanswered[symbol] = could_not_ask_reason(exc)
                    failure = (f"gnomAD constraint for {symbol}", exc)
                    continue
        self._raise_if_unreadable(wanted, failure)
        return out
