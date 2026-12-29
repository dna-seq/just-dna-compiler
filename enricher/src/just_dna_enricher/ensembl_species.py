"""Ensembl's own variation database for an animal module's rsIDs (RM683 part 1).

The human resolution chain (`ensembl.EnsemblResolver`, the `ensembl` snapshot lane) is GRCh38-bound in
three places: the mapping's assembly, the primary-contig table and the refget accession that anchors a
one-sided indel. A dog's rsID asked there is either absent or, worse, another variant's. Ensembl serves
the same REST shape per species (`/variation/<species>/<rsid>`), so this module asks the species the
module states, on the one assembly Ensembl serves for it, and places nothing anywhere else.

Probed by hand on 2026-12-24 (`/info/assembly/<species>`, Ensembl release 116), every served assembly a
key of the format's `ASSEMBLIES` with the same accession:

    canis_lupus_familiaris  ROS_Cfam_1.0           GCA_014441545.1
    felis_catus             F.catus_Fca126_mat1.0  GCA_018350175.1
    bos_taurus              ARS-UCD2.0             GCA_002263795.4
    equus_caballus          EquCab3.0              GCA_002863925.1
    mus_musculus            GRCm39                 GCA_000001635.9

Which assembly is served is read **in band**, from `/info/assembly`, on every run that asks: a module on
an older build (CanFam3.1, ARS-UCD1.2, GRCm38) is declined by name, and nothing is lifted
(`@published-identity-not-liftover`). The mapping's own `assembly_name` is checked too, so the day Ensembl
moves a species to a new assembly the answer is a named decline rather than an rsID read as absent.

What the probe also showed, each with the arm it takes here:

* a record names its mappings exactly as the human one does (`assembly_name`, `seq_region_name`,
  `start`, `allele_string`, `strand`), and its `source` reads "Short variant data imported from EVA";
* an rsID the species does not hold is a **400** whose body is `<rsid> not found for <species>`. That
  body, and only that body, is the answered absence: a misspelled species is a 400 too ("Can not find
  internal name for species"), and a batch POST to one answers `200 {}`, so any other 400 is could-not-ask;
* the batch POST answers as the human one does (an absent rsID is left out), so `ensembl._batch_records`
  reads it, and an omission is asked again by GET for its verdict;
* `/sequence/region/<species>/<region>?coord_system_version=CanFam3.1` answered from ROS_Cfam_1.0 without
  an error. A base read for an indel's anchor or a substitution's reference is kept only when the
  reply's `id` names the module's assembly.
"""

import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

import httpx
from just_dna_format.spelling import ASSEMBLIES, fold_chrom, module_taxon
from pydantic.config import JsonDict
from tenacity import retry

from just_dna_enricher.ensembl import (
    _REQUEST_INTERVAL,
    _REST_BATCH_CEILING,
    _REST_BATCH_SIZE,
    _REST_BATCH_TIMEOUT,
    DEFAULT_REST_ENDPOINT,
    ENSEMBL_RELEASE_PREFIX,
    _anchor_rest_alleles,
    _batch_records,
    _placeable_alleles,
    ensembl_data_release,
)
from just_dna_enricher.net import (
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
    _service_gate,
    attempt_floor,
    raise_if_retired,
    retry_if_transient_within,
    wait_retry_after,
)
from just_dna_enricher.sequences import ResolvedLocus, per_alt_loci

#: This module's log channel.
logger = logging.getLogger(__name__)

#: NCBI taxon → Ensembl's production name for the species, for every non-human taxon the format's
#: assembly table names. The one hand-kept fact here: which assembly each serves is asked of Ensembl.
ENSEMBL_SPECIES: Mapping[int, str] = {
    9615: "canis_lupus_familiaris",
    9685: "felis_catus",
    9913: "bos_taurus",
    9796: "equus_caballus",
    10090: "mus_musculus",
}

#: `SpeciesLink.outcome`'s members: the species' rsIDs were asked (`asked`); Ensembl serves the species on
#: another assembly, so nothing was asked (`other_build`); the run was `--offline` (`not_asked`); or which
#: assembly is served could not be learned (`unreachable`).
SPECIES_LINK_OUTCOMES: frozenset[str] = frozenset({"asked", "other_build", "not_asked", "unreachable"})


def ensembl_species(genome_build: str) -> str | None:
    """The Ensembl species a non-human assembly belongs to, read through the assembly table, or `None`."""
    taxon = module_taxon(None, genome_build)
    return ENSEMBL_SPECIES.get(taxon) if taxon is not None else None


class EnsemblSpeciesError(RuntimeError):
    """Ensembl answered a species question with something this client cannot use (a moved path, a
    body that is not JSON or not a variation record)."""


class EnsemblSpeciesUnavailable(EnsemblSpeciesError):
    """Ensembl could not be asked: a transport failure, or a 5xx/429 that outlasted the retries.

    A subclass so an `except EnsemblSpeciesError` keeps catching it (`@client-exception-contract`).
    """


class EnsemblSpeciesRetired(EnsemblSpeciesUnavailable, EndpointRetired):
    """Ensembl answered HTTP 410: it retired the endpoint asked (RM354). Not retried."""


class ServedAssembly(NamedTuple):
    """The assembly Ensembl serves a species on, as `/info/assembly` names it."""

    name: str
    accession: str | None


@dataclass(frozen=True)
class SpeciesLink:
    """What a run did with an animal module's Ensembl species (RM683), carried on `EnrichmentResult`.

    `served` is the assembly Ensembl answered it serves, `None` when it was not asked (`not_asked`,
    `unreachable`). `outcome` is a `SPECIES_LINK_OUTCOMES` member.
    """

    species: str
    genome_build: str
    served: str | None
    outcome: str

    def __post_init__(self) -> None:
        if self.outcome not in SPECIES_LINK_OUTCOMES:
            raise ValueError(
                f"SpeciesLink.outcome {self.outcome!r} is not one of {sorted(SPECIES_LINK_OUTCOMES)}"
            )


@dataclass(frozen=True)
class SpeciesPlacement:
    """One record's mappings read for the module's assembly.

    `loci` are the placements on a chromosome the assembly table names, each ALT in its own spelling.
    The counts say why a mapping placed nothing: it named another assembly (`other_assemblies`, the
    names), a contig the table does not name (`off_contig`), the reverse strand (`other_strand`), an
    indel whose anchor base could not be read (`unanchored`), or no nucleotide allele (`non_nucleotide`).
    """

    loci: tuple[ResolvedLocus, ...]
    other_assemblies: tuple[str, ...] = ()
    off_contig: int = 0
    other_strand: int = 0
    unanchored: int = 0
    non_nucleotide: int = 0
    # Substitutions withheld (RM700): a reference base the assembly contradicts, and one it could not read.
    ref_mismatch: int = 0
    ref_unreadable: int = 0


@dataclass
class EnsemblSpeciesClient:
    """Ensembl REST for one species on one assembly, with the client contract's four legs.

    A 200 is an answer; a 400 naming the rsID as not found for the species is the answered absence
    (`None` from `variation`); every other 4xx is `EnsemblSpeciesError`, a 410 `EnsemblSpeciesRetired`;
    5xx, 429 and transport failures are retried and then `EnsemblSpeciesUnavailable`; a 200 that is not a
    readable record is `EnsemblSpeciesError`.
    """

    species: str
    genome_build: str
    endpoint: str = DEFAULT_REST_ENDPOINT
    timeout: float = 15.0
    batch_size: int = _REST_BATCH_SIZE
    batch_timeout: float = _REST_BATCH_TIMEOUT
    client: httpx.Client | None = None
    gate: PacingGate | None = None
    # One client per species run. Cache unknowns too, so conflicting claims on
    # one span are judged against the same answer, even across rsIDs.
    _spans: dict[tuple[str, int, int], str | None] = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    _absent: re.Pattern[str] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not 1 <= self.batch_size <= _REST_BATCH_CEILING:
            raise ValueError(
                f"EnsemblSpeciesClient.batch_size={self.batch_size} is outside 1..{_REST_BATCH_CEILING}; "
                "a batch size is never clamped"
            )
        self._absent = re.compile(rf"\b(rs\d+) not found for {re.escape(self.species)}\b", re.IGNORECASE)
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            # The human resolver's gate for the same host, so every Ensembl client paces as one (RM419).
            self.gate = _service_gate(httpx.URL(self.endpoint).host, _REQUEST_INTERVAL)
        return self.gate

    def _http(self) -> httpx.Client:
        if self.client is None:
            self.client = httpx.Client(timeout=self.timeout)
        return self.client

    def close(self) -> None:
        """Close the HTTP client this instance owns or was handed."""
        if self.client is not None:
            self.client.close()
            self.client = None

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=wait_retry_after(_jittered_backoff(base=0.5, cap=8.0)),
        retry=retry_if_transient_within(),
        reraise=True,
    )
    def _send(
        self, method: str, path: str, body: JsonDict | None, timeout: httpx.Timeout | None
    ) -> httpx.Response:
        self._pace().wait()
        headers = {"Accept": "application/json"}
        if body is None:
            response = self._http().get(
                f"{self.endpoint}/{path}", params={"content-type": "application/json"}, headers=headers
            )
        else:
            response = self._http().request(
                method,
                f"{self.endpoint}/{path}",
                json=body,
                headers={**headers, "Content-Type": "application/json"},
                timeout=timeout if timeout is not None else httpx.USE_CLIENT_DEFAULT,
            )
        # A 400 is read by the caller: one body is an answer, every other is a refusal.
        if response.status_code != 400:
            response.raise_for_status()
        return response

    def _request(
        self, path: str, body: JsonDict | None = None, *, timeout: httpx.Timeout | None = None
    ) -> httpx.Response:
        try:
            return self._send("GET" if body is None else "POST", path, body, timeout)
        except httpx.HTTPStatusError as exc:
            raise_if_retired(exc, EnsemblSpeciesRetired, "Ensembl REST")
            if exc.response.status_code == 429 or exc.response.status_code >= 500:
                raise EnsemblSpeciesUnavailable(f"Ensembl could not be asked ({path}): {exc}") from exc
            # A 404/401/405 is the service answering a request this client got wrong (a moved path):
            # a re-run repeats it, so it is no outage, and still never an answer.
            raise EnsemblSpeciesError(
                f"Ensembl answered {exc.response.status_code} for {path}: {exc}"
            ) from exc
        except httpx.HTTPError as exc:
            raise EnsemblSpeciesUnavailable(f"Ensembl could not be reached ({path}): {exc}") from exc

    def _object(self, response: httpx.Response, what: str) -> JsonDict:
        try:
            return _json_object(response.json(), expected=what)
        except UnexpectedJsonShape as exc:
            raise EnsemblSpeciesError(
                f"Ensembl answered {what} in a shape this client cannot read: {exc}"
            ) from exc
        except ValueError as exc:
            raise EnsemblSpeciesError(f"Ensembl answered {what} with a body that is not JSON: {exc}") from exc

    def served_assembly(self) -> ServedAssembly:
        """The assembly Ensembl serves `species` on, from `/info/assembly/<species>`."""
        path = f"info/assembly/{self.species}"
        response = self._request(path)
        if response.status_code == 400:
            raise EnsemblSpeciesError(f"Ensembl refused {path}: {response.text[:200]}")
        payload = self._object(response, "an assembly record")
        try:
            name = _json_text(payload.get("assembly_name"), expected="assembly_name", nullable=False)
            accession = _json_text(payload.get("assembly_accession"), expected="assembly_accession")
        except UnexpectedJsonShape as exc:
            raise EnsemblSpeciesError(f"Ensembl answered {path} without a readable assembly: {exc}") from exc
        return ServedAssembly(name, accession)

    def data_release(self) -> str | None:
        """The data release answering (`ensembl_116`), or `None` when it will not say: the rows are
        written either way, and only the label goes unrecorded."""
        try:
            response = self._request("info/data")
        except EnsemblSpeciesError as exc:
            logger.warning("Ensembl did not state its data release (%s); recorded as unknown.", exc)
            return None
        release = None if response.status_code == 400 else _release(response)
        return f"{ENSEMBL_RELEASE_PREFIX}{release}" if release is not None else None

    def variation(self, rsid: str) -> JsonDict | None:
        """The species' record for `rsid`, or `None` when Ensembl answered that the species has none."""
        path = f"variation/{self.species}/{rsid}"
        response = self._request(path)
        if response.status_code == 400:
            match = self._absent.search(response.text)
            if match is not None and match.group(1).lower() == rsid.lower():
                return None
            raise EnsemblSpeciesError(f"Ensembl refused {path}: {response.text[:200]}")
        return self._object(response, "a variation record")

    def variations(self, rsids: Sequence[str]) -> dict[str, JsonDict]:
        """`rsid -> record` for each rsID one batch POST settles; an omitted rsID is for `variation` to ask.

        An omission does not say why (`200 {}` answers a misspelled species too), so it is never read as
        an absence (`@unreachable-not-absent`).
        """
        path = f"variation/{self.species}"
        response = self._request(
            path,
            {"ids": list(rsids)},
            timeout=httpx.Timeout(self.timeout, read=max(self.timeout, self.batch_timeout)),
        )
        if response.status_code == 400:
            raise EnsemblSpeciesError(f"Ensembl refused a batch for {path}: {response.text[:200]}")
        settled = _batch_records(self._object(response, "a batch of variation records"), rsids)
        return {rsid: record for rsid, record in settled.items() if record is not None}

    def place(self, rsid: str) -> SpeciesPlacement | None:
        """`variation`, read for the module's assembly; `None` is the answered absence."""
        record = self.variation(rsid)
        return None if record is None else self.placement(record)

    def placement(self, record: JsonDict) -> SpeciesPlacement:
        """Mappings on the module's assembly, with one-sided indels anchored and substitutions checked."""
        try:
            return self._placement(record)
        except UnexpectedJsonShape as exc:
            raise EnsemblSpeciesError(
                f"Ensembl answered a variation record this client cannot read: {exc}"
            ) from exc

    def _placement(self, record: JsonDict) -> SpeciesPlacement:
        contigs = ASSEMBLIES[self.genome_build].contigs
        placed: list[tuple[str, int, str, str]] = []
        other: set[str] = set()
        off_contig = other_strand = unanchored = non_nucleotide = 0
        for raw in _json_array(record.get("mappings"), expected="a mapping list"):
            mapping = _json_object(raw, expected="a mapping")
            assembly = _json_text(
                mapping.get("assembly_name"), expected="mapping assembly_name", nullable=False
            )
            if assembly != self.genome_build:
                # Read nothing else of a foreign mapping: its shape cannot cost the module's own locus.
                other.add(assembly)
                continue
            alleles = _json_text(
                mapping.get("allele_string"), expected="mapping allele_string", nullable=False
            )
            region = _json_text(
                mapping.get("seq_region_name"), expected="mapping seq_region_name", nullable=False
            )
            start = _json_number(mapping.get("start"), expected="mapping start", integer=True, nullable=False)
            strand = _json_number(mapping.get("strand"), expected="mapping strand", integer=True)
            chrom = fold_chrom(region)
            if chrom is None or chrom not in contigs:
                off_contig += 1
                continue
            if strand is not None and strand != 1:
                # The probe saw forward-strand mappings only; a reverse one would need its alleles
                # complemented, and a guess there writes another event at the right place.
                other_strand += 1
                continue
            sides = alleles.split("/")
            if not sides[0]:
                non_nucleotide += 1
                continue
            if "-" in sides:
                anchored = _anchor_rest_alleles(chrom, start, sides, self._base)
                if anchored is None:
                    unanchored += 1
                    continue
                start, sides = anchored
            kept = _placeable_alleles(sides[0], sides[1:])
            if kept is None:
                non_nucleotide += 1
                continue
            ref, alts = kept
            placed.extend((chrom, start, ref, alt) for alt in alts)
        # Check the position we would write. Trimming a shared flank can move a substitution,
        # and several ALTs can share one reference base (RM700).
        checked: list[ResolvedLocus] = []
        mismatch = unreadable = 0
        for locus in per_alt_loci(placed):
            ref_span = locus.get("ref")
            if ref_span and any(len(alt) == len(ref_span) for alt in (locus.get("alts") or "").split(",")):
                chrom, pos = locus["chrom"], locus["start"]
                actual = (
                    self._span(chrom, pos, length=len(ref_span))
                    if chrom is not None and pos is not None
                    else None
                )
                if actual is None:
                    unreadable += 1
                    continue
                if actual != ref_span.upper():
                    mismatch += 1
                    continue
            checked.append(locus)
        return SpeciesPlacement(
            loci=tuple(checked),
            other_assemblies=tuple(sorted(other)),
            off_contig=off_contig,
            other_strand=other_strand,
            unanchored=unanchored,
            non_nucleotide=non_nucleotide,
            ref_mismatch=mismatch,
            ref_unreadable=unreadable,
        )

    def _base(self, chrom: str, pos: int) -> str | None:
        return self._span(chrom, pos, length=1)

    def _span(self, chrom: str, pos: int, *, length: int) -> str | None:
        key = (chrom, pos, length)
        if key not in self._spans:
            self._spans[key] = self._read_span(chrom, pos, length=length)
        return self._spans[key]

    def _read_span(self, chrom: str, pos: int, *, length: int) -> str | None:
        """One span of the module's assembly at a 1-based position, or `None` when it cannot be read.

        `None` also for a reply from another assembly: Ensembl answers a `coord_system_version` it does
        not serve from the one it does, with no error. Could-not-ask withholds the anchor rather than
        failing the record, as the human resolver's anchor does (RM268); the pass names every rsID left
        unanchored in one warning. A substitution needs a positive match, so an unreadable base
        withholds that placement too, separately from a known disagreement.
        """
        if pos < 1:
            return None
        path = f"sequence/region/{self.species}/{chrom}:{pos}..{pos + length - 1}:1"
        try:
            response = self._http_sequence(path)
        except EnsemblSpeciesError:
            return None
        if response is None:
            return None
        try:
            payload = _json_object(response.json(), expected="a sequence record")
            seq = _json_text(payload.get("seq"), expected="sequence", nullable=False)
            region = _json_text(payload.get("id"), expected="sequence id", nullable=False)
        except (UnexpectedJsonShape, ValueError):
            return None
        if (
            f":{self.genome_build}:" not in region
            or len(seq) != length
            or not set(seq.upper()) <= set("ACGT")
        ):
            return None
        return seq.upper()

    def _http_sequence(self, path: str) -> httpx.Response | None:
        """The sequence GET with the assembly named; a 400 (a position past the contig) reads nothing."""
        try:
            response = self._send_sequence(path)
        except httpx.HTTPStatusError as exc:
            raise_if_retired(exc, EnsemblSpeciesRetired, "Ensembl REST")
            raise EnsemblSpeciesUnavailable(f"Ensembl could not be asked ({path}): {exc}") from exc
        except httpx.HTTPError as exc:
            raise EnsemblSpeciesUnavailable(f"Ensembl could not be reached ({path}): {exc}") from exc
        return None if response.status_code == 400 else response

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=wait_retry_after(_jittered_backoff(base=0.5, cap=8.0)),
        retry=retry_if_transient_within(),
        reraise=True,
    )
    def _send_sequence(self, path: str) -> httpx.Response:
        self._pace().wait()
        response = self._http().get(
            f"{self.endpoint}/{path}",
            params={"coord_system_version": self.genome_build, "content-type": "application/json"},
            headers={"Accept": "application/json"},
        )
        if response.status_code != 400:
            response.raise_for_status()
        return response


def _release(response: httpx.Response) -> int | None:
    try:
        payload: object = response.json()
    except ValueError:
        return None
    return ensembl_data_release(payload)
