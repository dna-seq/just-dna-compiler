"""The old assembly: rs-number recovery and a wrong-build diagnosis (RM48).

An author curating from older literature has hg19/GRCh37 coordinates and the module must be GRCh38.
Nothing in these four packages converts, so the conversion happens off-tool and lands as an ordinary
authored coordinate carrying no provenance at all. This module is the *online* half of the answer;
the offline half (a position past the end of its contig, a contig only one build names) lives in the
compiler, where it needs neither network nor sequence.

**Recovery, never liftover — and the reporter argued their own request down.** If the paper gives an
rs-number, liftover is unnecessary *and strictly worse*: authoring the rs-number **produces** the
independent second value `resolution._verify` cross-examines. So liftover is only reachable where
there is no rs-number and only an old coordinate — and in exactly that case the lifted coordinate
becomes the row's **sole identity with nothing to check it against**, which is a generator of
unverifiable-by-construction identities: the hazard class behind the 3,038-variant off-by-one this
tree has already paid for once. Recovering the rs-number converts an unverifiable coordinate into a
verifiable one, using machinery the enricher already has.

**No chain file, no provisioned asset, no new licence.** The roadmap's stated blocker was that
rs-number recovery needs "either an hg19-keyed dbSNP surface or a chain file … i.e. the whole
snapshot apparatus for one authoring convenience". Probed 2026-08-13 and false: Ensembl runs a
permanent GRCh37 REST service at `grch37.rest.ensembl.org`, same API shape, serving both dbSNP
variants (`/overlap/region`) and reference bases (`/sequence/region`). The same request that answers
"which rs-numbers sit here on GRCh37" also discriminates the builds outright — `7:140453135..140453137`
is `CAC` on GRCh37 and `GTT` on GRCh38.

**Live-only, skipped offline.** This is an authoring-time convenience; nothing in a compile depends
on it, and a second whole-genome variant snapshot in the old assembly is exactly the apparatus worth
not building. `--offline` reports `skipped_offline`, which is a first-class answer and never a pass.

**It reports; it writes nothing.** Filling the recovered rs-number would make resolution verify a
value against the very service that produced it (`hints.REDUNDANCY_BEARING`, and `rsid` is
`identity_bearing` in `lookup._REFUSAL_BY_COLUMN`). The author types the rs-number; a later `enrich`
resolves it through the ordinary chain and `resolution.csv`'s `source` column records which link
answered. Provenance goes there, never into an authored coordinate.
"""

import logging
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import NotRequired, TypedDict

import httpx
from just_dna_format.alleles import strand_flip_explains
from pydantic import JsonValue
from tenacity import retry

from just_dna_enricher.answer_store import AnswerRun, SourceAnswers
from just_dna_enricher.ensembl import ENSEMBL_RELEASE_PREFIX, _RejectedReplays, ensembl_data_release
from just_dna_enricher.net import (
    PacingGate,
    UnexpectedJsonShape,
    Withholding,
    _jittered_backoff,
    _json_array,
    _json_number,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    _service_gate,
    attempt_floor,
    retry_if_transient,
)
from just_dna_enricher.sequences import RefMismatch

logger = logging.getLogger(__name__)

#: The one status the GRCh37 REST host answers "nothing here" with: a contig it lacks, or a position
#: past a contig's end (`20:63500000`). Every other status answered nothing about the place (RM361).
GRCH37_NOTHING_THERE_STATUS = 400

#: Ensembl's permanent GRCh37 service. Same paths and same payload shapes as `rest.ensembl.org`;
#: only the assembly differs, which is why `assembly_name` is asserted on every parsed feature rather
#: than assumed from the host.
GRCH37_REST_ENDPOINT = "https://grch37.rest.ensembl.org"

#: The build this module speaks for, named rather than spelled inline. Fourth build-confusion guard
#: in this package — `gnomad.FREQUENCY_GENOME_BUILD` and `pharmvar.PHARMVAR_GENOME_BUILD` are the
#: precedent, and every one of those bugs was a literal that read as decoration.
GRCH37_BUILD = "GRCh37"

#: Ensembl publishes 15 requests/second; a tenth of a second keeps a whole panel comfortably inside
#: it while a paced client is still fast enough to be interactive.
_REQUEST_INTERVAL = 0.1

#: What one recovery attempt concluded.
#:
#: **`unchecked` is not padding.** The decision names three answers — *recovered*, *none*,
#: *ambiguous* — because that is where a liftover library goes wrong: `pyliftover` fuses the last two,
#: reporting "no result" both for a position that maps nowhere and for one that maps to several. But
#: those three are all answers, and S20 established in this exact resolution path that an
#: **unreachable** source is unchecked rather than absent: `([], None)` collapsed a failed request
#: into a definite negative and put two published variants in a consumer's "fabricated" pile. So
#: `unchecked` sits beside them on the other axis. A 400 is an answer — the GRCh37 service 400s on an
#: unknown contig and on a position past the end of one. An empty sequence there yields `place_unknown`.
#: Other HTTP failures, a transport error and a timeout leave the overlap `unchecked`.
#: `skipped_offline` is the run that did not ask, under `--offline`.
VALID_RECOVERY_OUTCOME: frozenset[str] = frozenset(
    {"recovered", "ambiguous", "none", "place_unknown", "unchecked", "skipped_offline"}
)


@dataclass
class Grch37Settings:
    endpoint: str = GRCH37_REST_ENDPOINT
    timeout: float = 15.0
    interval: float = _REQUEST_INTERVAL


class OverlapFeature(TypedDict):
    """Fields read from an Ensembl variation overlap on the GRCh37 service."""

    id: str
    source: str
    assembly_name: str
    start: int
    end: NotRequired[int | None]
    alleles: NotRequired[list[str] | None]


@dataclass
class Grch37Client(Withholding):
    """Paced, retrying access to the GRCh37 REST service. Every read is three-valued.

    Hold one per session, the way `LookupClients` says to, to keep the connection pool. Even a client
    built per question now shares the host's default `PacingGate`, which keeps a panel-sized run
    inside Ensembl's published budget.
    """

    settings: Grch37Settings = field(default_factory=Grch37Settings)
    gate: PacingGate | None = None
    _client: httpx.Client | None = None
    _rejected: _RejectedReplays = field(
        default_factory=_RejectedReplays, init=False, repr=False, compare=False
    )
    _region_errors: dict[str, str | None] = field(default_factory=dict, init=False, repr=False)

    def _release(self) -> str | None:
        try:
            payload: JsonValue = self._get("/info/data", "application/json").json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.info("GRCh37 data release unavailable: %s", exc)
            return None
        number = ensembl_data_release(payload)
        return f"{ENSEMBL_RELEASE_PREFIX}{number}" if number is not None else None

    def _source_answers(self) -> SourceAnswers:
        run = AnswerRun.current()
        source = self.settings.endpoint.rstrip("/")
        release = run.release(source, self._release) if run.store is not None else None
        return SourceAnswers(run, source, release)

    def __post_init__(self) -> None:
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = _service_gate(httpx.URL(self.settings.endpoint).host, self.settings.interval)
        return self.gate

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.settings.timeout)
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=0.5, cap=8.0),
        retry=retry_if_transient(),
        reraise=True,
    )
    def _get(self, path: str, accept: str, params: dict[str, str] | None = None) -> httpx.Response:
        self._pace().wait()
        response = self._http().get(
            f"{self.settings.endpoint}{path}", params=params or {}, headers={"Accept": accept}
        )
        response.raise_for_status()
        return response

    def variants_at(self, chrom: str, start: int) -> list[OverlapFeature] | None:
        """dbSNP variants overlapping `chrom:start` on GRCh37, or `None` for could-not-ask.

        `[]` is an answer — the service was reached and records nothing there — while `None` means the
        question never completed. A 400 counts as an answer: this service 400s on a contig it does not
        have and on a position past the end of one, and both of those really are "GRCh37 has nothing
        for you here", stated by the service rather than guessed at by us. Any other status — a 429, a
        403, a 404, a 410 — answered nothing, and is `None` (RM361: every 4xx was `[]` before).

        Only dbSNP features with an `rs` id are returned. The endpoint also serves HGMD-PUBLIC records
        (`CM112509` at 7:140453136), and an id that is not an rs-number is not what this recovers.
        """
        key = f"/overlap/region/human/{chrom}:{start}-{start}?feature=variation"
        answers = self._source_answers()
        if self._rejected.reason(answers, key) is not None:
            return None
        found = answers.read([key])
        if key in found:
            try:
                return _overlap_features(found[key])
            except UnexpectedJsonShape as exc:
                self._rejected.reject(answers, key, exc)
                logger.warning("Unreadable stored GRCh37 overlap for %s:%d: %s", chrom, start, exc)
                return None
        answers.asked()
        try:
            response = self._get(
                f"/overlap/region/human/{chrom}:{start}-{start}",
                "application/json",
                {"feature": "variation"},
            )
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != GRCH37_NOTHING_THERE_STATUS:
                self.note_retired("The GRCh37 REST service", exc)
                logger.warning("GRCh37 overlap for %s:%d failed (%s)", chrom, start, exc)
                return None
            logger.info("GRCh37 has no region %s:%d (%s)", chrom, start, exc)
            _keep_missing_region(answers, key, [], exc.response)
            return []
        except (httpx.TransportError, httpx.TimeoutException, httpx.HTTPError) as exc:
            logger.warning("GRCh37 overlap for %s:%d could not be reached: %s", chrom, start, exc)
            return None
        try:
            features = _overlap_features(response.json())
        except (ValueError, UnexpectedJsonShape) as exc:
            # A 200 that is not JSON — a maintenance page — is the service answering with something
            # that cannot be read: could-not-ask, never "nothing there". Left raw it was a bare
            # `JSONDecodeError` out of a method whose whole contract is three-valued.
            logger.warning("GRCh37 overlap for %s:%d returned unreadable JSON: %s", chrom, start, exc)
            return None
        kept = [
            feature
            for feature in features
            if feature.get("assembly_name") == GRCH37_BUILD
            and feature.get("source") == "dbSNP"
            and str(feature.get("id", "")).startswith("rs")
        ]
        answers.write({key: (kept, not kept)})
        return kept

    def reference_bases(self, chrom: str, start: int, end: int) -> str | None:
        """The GRCh37 bases over the 1-based inclusive span `chrom:start..end`. **Three-valued.**

        Bases are an answer; `""` is *also* an answer — the service was reached and has no sequence
        there — and `None` means the question never completed. Collapsing the middle case into `None`
        is precisely the S20 inversion this module's docstring cites as its design rule, and it is
        reachable with ordinary data rather than only under an outage: `20:63500000` sits inside
        GRCh38's chromosome 20 and past the end of GRCh37's, so **the wrong-build case itself** 400s
        here. Reported as "could not be asked", it would tell an author to re-run for an answer the
        service had already given.

        `start`/`end` are the 1-based VCF convention this whole codebase stores, passed through
        unconverted — the instinctive `-1` is the off-by-one that cost 3,038 rows once already.
        """
        key = f"/sequence/region/human/{chrom}:{start}..{end}"
        answers = self._source_answers()
        if self._rejected.reason(answers, key) is not None:
            return None
        found = answers.read([key])
        if key in found:
            try:
                bases = _json_text(found[key], expected="stored GRCh37 bases", nullable=False)
                if not bases:
                    error_key = key + "#error"
                    companion = answers.read([error_key], count_subjects=False)
                    self._region_errors[key] = (
                        _json_text(companion[error_key], expected="stored region error", nullable=False)
                        if error_key in companion
                        else None
                    )
                return bases
            except UnexpectedJsonShape as exc:
                self._rejected.reject(answers, key, exc)
                logger.warning("Unreadable stored GRCh37 sequence for %s:%d-%d: %s", chrom, start, end, exc)
                return None
        answers.asked()
        try:
            response = self._get(key, "text/plain")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != GRCH37_NOTHING_THERE_STATUS:
                self.note_retired("The GRCh37 REST service", exc)
                logger.warning("GRCh37 sequence for %s:%d-%d failed (%s)", chrom, start, end, exc)
                return None
            logger.info("GRCh37 has no sequence at %s:%d-%d (%s)", chrom, start, end, exc)
            self._region_errors[key] = _keep_missing_region(answers, key, "", exc.response)
            return ""
        except (httpx.TransportError, httpx.TimeoutException, httpx.HTTPError) as exc:
            logger.warning("GRCh37 sequence for %s:%d-%d could not be reached: %s", chrom, start, end, exc)
            return None
        bases = response.text.strip().upper()
        if bases and all(base in "ACGTN" for base in bases):
            answers.write({key: (bases, False)})
        return bases

    def region_error(self, chrom: str, start: int, end: int) -> str | None:
        """The service's own words for the `""` `reference_bases` last returned for this span (RM559).

        `None` when it gave none, when a kept answer predates them, or when nobody asked. Read beside
        the bases rather than returned with them, so that method's three values keep their shape.
        """
        return self._region_errors.get(f"/sequence/region/human/{chrom}:{start}..{end}")


#: Spellings of the mitochondrial contig the service does not have; its own name is `MT`.
_HG19_MITOCHONDRIAL_NAMES: frozenset[str] = frozenset({"chrm", "m"})


def _overlap_features(value: object) -> list[OverlapFeature]:
    if not isinstance(value, list):
        raise UnexpectedJsonShape(f"Expected an overlap list, received {type(value).__name__}")
    for raw in value:
        entry = _json_object(raw, expected="an overlap feature")
        for field_name in ("assembly_name", "source", "id"):
            _json_text(entry.get(field_name), expected=f"overlap {field_name}", nullable=False)
        for allele in _json_array(entry.get("alleles"), expected="overlap alleles", null_as_empty=True):
            _json_text(allele, expected="an overlap allele", nullable=False)
        _json_number(entry.get("start"), expected="overlap start", integer=True, nullable=False)
        _json_number(entry.get("end"), expected="overlap end", integer=True)
    return value


def _keep_missing_region(
    answers: SourceAnswers, key: str, empty: list[OverlapFeature] | str, response: httpx.Response
) -> str | None:
    """Return the service's words live, but persist only an explicit missing/out-of-range region."""
    try:
        payload = _json_object(response.json(), expected="a region refusal")
        error = _json_text(payload.get("error"), expected="region error")
    except (ValueError, UnexpectedJsonShape):
        return None
    if not isinstance(error, str):
        return None
    if _missing_region(error):
        answers.write({key: (empty, True), key + "#error": (error, False)})
    return error


def _missing_region(error: str) -> bool:
    return error.lower().startswith(
        ("no such region", "no slice found", "cannot request a slice whose start")
    )


def _has_place(client: Grch37Client, chrom: str, start: int) -> tuple[bool | None, str | None]:
    """Whether the GRCh37 service has `chrom:start` at all; `None` is could-not-ask (RM559).

    Asked of the sequence, because `variants_at` answers `[]` both for a real place with no record and
    for one the service lacks, and the answer store keeps both as the same `[]`. A base, a gap's `N`
    included, is a place; `""` is the service saying it has none.
    """
    bases = client.reference_bases(chrom, start, start)
    if bases == "":
        return False, client.region_error(chrom, start, start)
    if bases is None or len(bases) != 1 or not bases.isalpha():
        return None, None
    return True, None


def _missing_place_note(chrom: str) -> str:
    """What to check when the service has no such place. No neighbouring anchor helps here."""
    if chrom.strip().lower() in _HG19_MITOCHONDRIAL_NAMES:
        return (
            f"hg19's chrM is NC_001807, a different sequence from {GRCH37_BUILD}'s MT (the rCRS, "
            f"NC_012920), so an hg19 chrM position cannot be asked as the same position on MT. Check which "
            f"sequence your source numbers."
        )
    return (
        "Either it does not know the contig by this name or the position is past the contig's end: check the "
        "contig's name and the build your source used."
    )


class OverlapCandidate(TypedDict):
    """A GRCh37 overlap with the reported rsID and alleles in source order."""

    rsid: str
    start: int
    end: int | None
    alleles: list[str]


@dataclass
class RsidRecovery:
    """What the GRCh37 service said about one old coordinate. Advisory; nothing is written."""

    chrom: str
    start: int
    outcome: str
    ref: str | None = None
    alts: str | None = None
    #: Every candidate, in the order the service listed them, deterministically re-sorted by id.
    #: Several are **reported, never picked** — the same rule `_lookup_rsid_candidates` follows.
    rsids: list[str] = field(default_factory=list)
    candidates: list[OverlapCandidate] = field(default_factory=list)
    note: str = ""
    #: How many dbSNP records the service listed as overlapping the position, whether or not one starts
    #: there. Private on a patch line (RM444): it decides whether a `none` may say "records nothing".
    _overlapping: int = 0
    #: Whether the service has this place at all, asked only when no record overlaps it; `None` is
    #: could-not-ask. Private on a patch line (RM559): only a place it has may say "records nothing".
    _place: bool | None = None
    #: The service's own error for a missing place, when its sequence answer supplied a string.
    service_error: str | None = None
    #: Records starting at this position with other alleles. They are reported for comparison, never candidates.
    starting_here: list[OverlapCandidate] = field(default_factory=list)

    def __str__(self) -> str:
        where = f"{GRCH37_BUILD} {self.chrom}:{self.start}"
        if self.outcome == "recovered":
            advice = (
                "author that rs-number instead of the coordinate: it names the variant without naming "
                "a build, so resolution places it on whichever one the module declares and the "
                "compiler can then cross-examine the coordinate it produced. A converted position is "
                "its own only witness. Reported, never written"
            )
            if self.ref is None:
                # RM444: a match on position alone is only as good as the position. At a padded indel's
                # VCF position the record starting there is the anchor base's (rs1801178 under F508del).
                matched_on = "position and alt" if self.alts else "position alone"
                return (
                    f"{where} is {self.rsids[0]}, matched on {matched_on}, with no reference allele "
                    f"given. If the variant you mean is the one that starts here, {advice}. At an "
                    f"indel's padded position the record starting there is the anchor base's, a "
                    f"different variant: give `ref` and `alts` to check"
                )
            return f"{where} is {self.rsids[0]} — {advice}"
        if self.outcome == "ambiguous":
            return (
                f"{where} carries {len(self.rsids)} dbSNP records ({', '.join(self.rsids)}) — "
                f"reported, never picked. Narrow it with `ref`/`alts`, or take the one your source "
                f"names"
            )
        if self.outcome == "none":
            if self._overlapping:
                given = " with the alleles given" if self.ref or self.alts else ""
                return f"{where}: no {GRCH37_BUILD} dbSNP record starts here{given}. {self.note}".strip()
            if self._place is None:
                return (
                    f"{where}: the {GRCH37_BUILD} service listed no dbSNP record here, and whether it has "
                    f"this place at all could not be checked. {self.note}"
                ).strip()
            return f"{where}: {GRCH37_BUILD} dbSNP records nothing here. {self.note}".strip()
        if self.outcome == "place_unknown":
            message = (
                f"{where}: the {GRCH37_BUILD} service has no such place, so this says nothing about "
                f"dbSNP. {self.note}"
            ).strip()
            return (
                f'{message} The service said "{self.service_error}".'
                if self.service_error is not None
                else message
            )
        if self.outcome == "skipped_offline":
            return f"{where}: not looked up — this run is offline, and there is no local GRCh37 data"
        return (
            f"{where}: the GRCh37 service could not be asked, so its answer is unchecked rather than "
            f"empty — re-run before reading this as a coordinate dbSNP does not know"
        )


def recover_rsid(
    chrom: str,
    start: int,
    *,
    ref: str | None = None,
    alts: str | None = None,
    client: Grch37Client | None = None,
    offline: bool = False,
) -> RsidRecovery:
    """Which rs-number GRCh37 dbSNP records at this old coordinate.

    The match is **anchored on the authored position**: a candidate must start exactly at `start`, and
    must carry the authored `ref` (and every authored alt) when those are given. Anchoring is what
    keeps this honest — a variant that merely *overlaps* the position is a different event, and
    accepting one would hand back an rs-number for a variant the author never meant.

    The consequence to know: an indel is recorded at one anchor, Ensembl's, and that anchor may be
    neither VCF's left-aligned spelling nor HGVS's first changed base. Ensembl pads a record whose
    alleles mix a deletion and an insertion at its own anchor: CFTR F508del (rs113993960) is
    `TCTT/T/TCTTCTT` at GRCh37 7:117199645, one base right of VCF's `ATCT>A` at 117199644 and one left of
    HGVS's 117199646. Asked at either of those, it comes back `none` rather than wrong. A `none` whose
    note counts overlapping records is therefore never a statement that dbSNP records nothing; for an
    indel, or where no record starts at the position, it is a reason to retry at a neighbouring anchor.
    A record that does start there with other alleles is named with them instead, and a strand flip
    said where the alleles given are its complement (RM532: a flipped SNV was sent one base right). And without `ref`, a padded indel's VCF position recovers
    whatever record starts there, which is the anchor base's (rs1801178 under F508del): the text says
    so. That is RM31's one-indel-several-spellings problem, and this reports the shorter search rather
    than reconciling frames it was not given (RM444).

    Where no record overlaps the position, the service is asked once more, for the base there: it answers
    the same emptiness for a place it does not have (`chrM`, a position past a contig's end), and
    `place_unknown` there says so and claims nothing about dbSNP (RM559).
    """
    return _recover(chrom, start, ref=ref, alts=alts, client=client, offline=offline)


def _recover(
    chrom: str,
    start: int,
    *,
    ref: str | None,
    alts: str | None,
    client: Grch37Client | None,
    offline: bool = False,
    place: bool | None = None,
) -> RsidRecovery:
    """`recover_rsid`, for a caller that may already know the service has the place and spares the request."""
    query = RsidRecovery(chrom=str(chrom), start=int(start), outcome="none", ref=ref, alts=alts, _place=place)
    if offline:
        query.outcome = "skipped_offline"
        return query
    owned = client is None
    client = client or Grch37Client()
    try:
        features = client.variants_at(query.chrom, query.start)
        if features == [] and query._place is None:
            query._place, query.service_error = _has_place(client, query.chrom, query.start)
    finally:
        if owned:
            client.close()
    if features is None:
        query.outcome = "unchecked"
        return query

    if not features and query._place is False:
        query.outcome = "place_unknown"
        query.note = _missing_place_note(query.chrom)
        return query

    wanted_ref = ref.strip().upper() if ref else None
    wanted_alts = {a.strip().upper() for a in (alts or "").split(",") if a.strip()}
    for feature in features:
        alleles = [str(a).strip().upper() for a in feature.get("alleles") or []]
        if not alleles or feature.get("start") != query.start:
            continue
        record: OverlapCandidate = {
            "rsid": str(feature["id"]),
            "start": feature.get("start"),
            "end": feature.get("end"),
            "alleles": alleles,
        }
        if (wanted_ref is None or alleles[0] == wanted_ref) and wanted_alts <= set(alleles[1:]):
            query.candidates.append(record)
        else:
            query.starting_here.append(record)
    # Sorted, never first-met: the emitted order is what a caller reads back and what a test compares,
    # and Ensembl does not promise one (Principle 7's ordering rule). Both lists use the same order.
    for records in (query.candidates, query.starting_here):
        records.sort(key=lambda record: record["rsid"])
    query.rsids = [c["rsid"] for c in query.candidates]
    if len(query.rsids) == 1:
        query.outcome = "recovered"
    elif len(query.rsids) > 1:
        query.outcome = "ambiguous"
    else:
        query.outcome = "none"
        query._overlapping = len(features)
        query.note = (
            "The search is anchored on the exact position, and an indel is recorded at Ensembl's anchor "
            "only, which may be neither VCF's padded spelling nor HGVS's: a record that is really "
            "there can start a base or more away."
            if not features
            else _overlap_note(query._overlapping, query.starting_here, wanted_ref, alts)
        )
    return query


def _overlap_note(
    overlapping: int, starting_here: list[OverlapCandidate], wanted_ref: str | None, alts: str | None
) -> str:
    """The `none` note when records overlap the position: what overlapped, split by the miss it is (RM532).

    **Two misses had one sentence.** A record that starts at the position with other alleles, and records
    that overlap without starting there, both got the neighbouring-anchor advice, SNVs included. Followed
    for a strand-flipped SNV (HFE C282Y asked as `C>T` at its GRCh37 position), it sent the author one base
    right, where a different variant answers and `recovered` then tells them to author it (S192). So a
    record that starts here is named with its alleles, and where the alleles given are its other strand
    the note says a flip may explain it, as `strand_flip_explains` decides it: withheld when an allele
    cannot be complemented. The outcome stays `none`: which strand the source printed is the author's
    call. The anchor advice stays for what it is about: an indel given, or no record starting here.
    """
    given_alts = [a.strip().upper() for a in (alts or "").split(",") if a.strip()]
    given = ([wanted_ref] if wanted_ref is not None else []) + given_alts
    asked = bool(given)
    # "None starting at it" is false of a record that starts here with other alleles (S192's first
    # point), so that sentence is kept for the case it describes, and the record is named otherwise.
    head = f"{overlapping} dbSNP record(s) overlap the position" + (
        "." if starting_here else ", none starting at it" + (" with the alleles given." if asked else ".")
    )
    parts = [head]
    if starting_here:
        named = "; ".join(
            f"{record['rsid']} starts here as {'/'.join(record['alleles'])}" for record in starting_here
        )
        given_text = (
            f"the alleles given were {'/'.join(given)}"
            if wanted_ref is not None
            else f"the alt(s) given were {'/'.join(given)}, with no reference allele"
        )
        parts.append(f"{named}; {given_text}.")
        flipped = [
            record["rsid"]
            for record in starting_here
            if strand_flip_explains("/".join(given), record["alleles"][0], ",".join(record["alleles"][1:]))
        ]
        if flipped:
            parts.append(
                f"The alleles given are the other strand of {', '.join(flipped)}'s: a strand flip in the "
                f"source may explain the miss. Whether it does is the source's to say, so this stays "
                f"`none`."
            )
    indel_given = any(len(allele) != 1 for allele in given)
    if not starting_here or indel_given:
        parts.append(
            "An indel is recorded at one anchor only: retry at a neighbouring anchor before reading "
            "this as absence."
        )
    return " ".join(parts)


@dataclass
class BuildDiagnosis:
    """One ref-mismatched row, and what GRCh37 says about the same coordinate.

    Only produced for rows that **already failed** the reference-base check, which is what bounds the
    cost: `verify_reference_alleles` is the filter, and a module whose refs all agree with GRCh38
    makes no request here at all.
    """

    variant_key: str
    chrom: str
    start: int
    claimed: str
    reason: str
    grch37_bases: str | None = None
    rsids: list[str] = field(default_factory=list)
    #: What the ±1 neighbour check made of the same row, carried so the summary can say which reading
    #: wins. It is not idle: on the real HFE pair (`6:26093141`, `6:26091179` authored from the GRCh37
    #: literature into a GRCh38 module) the neighbour check reports "shifted 1 base to the right" for
    #: **both**, confidently and wrongly — the true variants are 228 and 411 bases away, and a
    #: neighbouring base equal to the authored ref is a one-in-four event. Two explanations printed
    #: side by side with nothing to order them is the shape this codebase keeps fixing.
    shift_claimed: int | None = None

    def __str__(self) -> str:
        head = f"{self.variant_key} at {self.chrom}:{self.start}"
        if self.reason == "unchecked":
            return f"{head}: {GRCH37_BUILD} could not be asked, so this row's build is unchecked"
        if self.rsids:
            return (
                f"{head}: the authored ref {self.claimed!r} is the {GRCH37_BUILD} base here, and "
                f"{GRCH37_BUILD} dbSNP records {', '.join(self.rsids)} at it — author the rs-number "
                f"rather than the coordinate"
            )
        return f"{head}: the authored ref {self.claimed!r} is the {GRCH37_BUILD} base at this position"


@dataclass
class BuildDiagnosisResult:
    """The wrong-build pass's answer, with a reason when it did not run and what it looked at.

    An empty `diagnoses` list otherwise says two opposite things — "asked, and nothing pointed at
    another build" and "never asked" — which is the same defect `clin_sig_not_checked` exists to
    prevent. `not_checked` is `None` exactly when the pass ran.

    `examined`/`total` are the denominator, published for the reason RM44 states: a finding that
    quantifies over a subset has to say what the subset was, or a reader takes it for the whole.
    """

    diagnoses: list[BuildDiagnosis] = field(default_factory=list)
    not_checked: str | None = None
    #: How many mismatched rows were actually asked about, against how many there were. They differ
    #: only when `limit` truncated the pass.
    examined: int = 0
    total: int = 0

    @property
    def sampled(self) -> bool:
        return self.examined < self.total


#: How many mismatched rows one pass will ask about. Two paced requests per row is fine for the
#: handful a real module produces and is not fine unbounded: a panel authored wholesale on hg19
#: mismatches on *every* row, and the answer is the same one over and over — that is the premise
#: grouping-by-reason already rests on. So a bounded sample gives the identical actionable finding,
#: and `BuildDiagnosisResult.sampled` says it was a sample rather than letting the count imply a
#: census.
DEFAULT_DIAGNOSIS_LIMIT = 50


#: Reason classes, weakest evidence first, each with what it does and does not license. Grouping is
#: by *reason* and never by row — a wrong-build panel produces one finding per variant, and 2,400 of
#: those read as hopeless where "2,400 rows are GRCh37" is a one-line fix (`summarize_ref_mismatches`
#: is the shape).
_DIAGNOSIS_NOTES: dict[str, str] = {
    "single_base_match": (
        "a single base agrees with GRCh37 at this position, which is suggestive and not conclusive — "
        "one base in four agrees by chance, and VCF 4.4 §1.6.1.4 requires an ambiguous reference base "
        "to be reduced to the first alphabetically, so an authored 'A' may be a lossily reduced 'R'"
    ),
    "multi_base_match": (
        "several consecutive bases agree with GRCh37 at this position, which chance does not explain"
    ),
    "dbsnp_corroborated": (
        "the authored ref is the GRCh37 base AND GRCh37 dbSNP records a variant starting there — the "
        "strongest of the three, and the one that names the rs-number to author instead"
    ),
    "unchecked": ("the GRCh37 service could not be asked, so these rows are unchecked rather than cleared"),
}


def diagnose_wrong_build(
    mismatches: Sequence[RefMismatch],
    *,
    client: Grch37Client | None = None,
    offline: bool = False,
    limit: int = DEFAULT_DIAGNOSIS_LIMIT,
) -> BuildDiagnosisResult:
    """Do these ref-mismatched rows read as GRCh37 coordinates in a GRCh38 module?

    **Runs only on rows the reference-base check already rejected**, which is the whole cost control:
    the expensive question is asked of a set someone else has already narrowed to the suspicious rows.

    The asymmetry is worth stating rather than implying generality: `verify_reference_alleles` skips
    any build `refget_accession` has no table for, so a `RefMismatch` only ever exists for a GRCh38
    module — which makes "the other assembly" always GRCh37 here, not a parameter.

    Three tiers of evidence, and the message says which one it has. Neither the mismatch nor this
    diagnosis is repaired: an authored `ref` and an authored coordinate are the evidence that
    something upstream went wrong, and rewriting either destroys it.
    """
    if offline:
        return BuildDiagnosisResult(not_checked="skipped_offline", total=len(mismatches))
    if not mismatches:
        return BuildDiagnosisResult(not_checked="no_ref_mismatches")
    owned = client is None
    client = client or Grch37Client()
    examined = mismatches[:limit]
    diagnoses: list[BuildDiagnosis] = []
    try:
        for mismatch in examined:
            width = len(mismatch.claimed)
            bases = client.reference_bases(mismatch.chrom, mismatch.start, mismatch.start + width - 1)
            if bases is None:
                diagnoses.append(
                    BuildDiagnosis(
                        variant_key=mismatch.variant_key,
                        chrom=mismatch.chrom,
                        start=mismatch.start,
                        claimed=mismatch.claimed,
                        reason="unchecked",
                    )
                )
                continue
            if bases != mismatch.claimed:
                # GRCh37 does not explain this row either — including `""`, where GRCh37 answered that
                # it has no such place at all (a contig it lacks, or a position past the end of one).
                # Withhold: the mismatch stands on its own, and inventing a build hypothesis with no
                # evidence would be a false accusation.
                continue
            # `place`: the bases just read are the proof the service has it, so no third request a row.
            recovery = _recover(
                mismatch.chrom, mismatch.start, ref=mismatch.claimed, alts=None, client=client, place=True
            )
            reason = (
                "dbsnp_corroborated"
                if recovery.rsids
                else ("multi_base_match" if width > 1 else "single_base_match")
            )
            diagnoses.append(
                BuildDiagnosis(
                    variant_key=mismatch.variant_key,
                    chrom=mismatch.chrom,
                    start=mismatch.start,
                    claimed=mismatch.claimed,
                    reason=reason,
                    grch37_bases=bases,
                    rsids=list(recovery.rsids),
                    shift_claimed=mismatch.shift,
                )
            )
    finally:
        if owned:
            client.close()
    return BuildDiagnosisResult(diagnoses=diagnoses, examined=len(examined), total=len(mismatches))


#: The reason classes whose evidence outranks a ±1 neighbour reading. A single agreeing base does
#: not: one base in four agrees by chance either way, so where the only evidence is one base the two
#: readings really are undecided and this withholds rather than ordering them.
_SUPERSEDES_SHIFT: frozenset[str] = frozenset({"dbsnp_corroborated", "multi_base_match"})


def summarize_build_diagnoses(diagnoses: Sequence[BuildDiagnosis], *, examples: int = 3) -> list[str]:
    """One line per reason class, with a count, a few named rows, and which reading wins.

    Grouped by *reason* and never by row: a panel authored from pre-GRCh38 literature produces one of
    these per variant, and the shared cause is the only actionable thing in the pile.
    """
    grouped: dict[str, list[BuildDiagnosis]] = {}
    for diagnosis in diagnoses:
        grouped.setdefault(diagnosis.reason, []).append(diagnosis)
    lines: list[str] = []
    for reason, found in grouped.items():
        named = ", ".join(
            f"{d.chrom}:{d.start}" + (f" → {d.rsids[0]}" if d.rsids else "") for d in found[:examples]
        )
        more = f", and {len(found) - examples} more" if len(found) > examples else ""
        shifted = [d for d in found if d.shift_claimed is not None]
        supersedes = (
            f" {len(shifted)} of these were also read as a ±1 coordinate shift, and this supersedes "
            f"that: a neighbouring base equal to the authored ref is a one-in-four coincidence, and "
            f"the true variant is hundreds of bases away rather than one."
            if shifted and reason in _SUPERSEDES_SHIFT
            else ""
        )
        lines.append(f"{len(found)} row(s) — {_DIAGNOSIS_NOTES[reason]} ({named}{more}).{supersedes}")
    return lines
