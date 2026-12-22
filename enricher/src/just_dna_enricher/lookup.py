"""Authoring lookups — answer an author's question about a variant or a citation (0.5).

The network half of the authoring surface. `just_dna_compiler.hints` inspects rows using nothing but
the module's own bytes; this module adds the facts that need a reference, in the same report shape.

Live lookups may cache answers in the host's answer store. They leave the module's authored
cells and sidecars untouched. Advisory answers come back as `hints.Alteration`s with `applied=False` and a `refusal`
naming why the value is the author's to type.

That refusal is not fastidiousness. Almost every fact here is cross-examined later by a check that
only works because the author wrote the value *independently*: `resolution._verify` compares an
authored coordinate against the table, `sequences.verify_reference_alleles` compares an authored
`ref` against the genome, `literature._doi_conflicts` compares an authored DOI against the registry.
Supplying the cell from the same oracle the checker consults turns each into a tautology — and for an
rsid-only row `_verify` does not run at all, so the row would go from honestly unverified to
apparently verified. `literature` already reasons this way about one field: it asks Crossref about
the **authored** DOI because the derived one "exists by construction".

**Clients are injected and reused.** Each carries its own `PacingGate` — gnomAD is one request per
six seconds, ten per minute — so constructing a client per question throws away both the pacing state
and the connection pool. Hold one `LookupClients` for a session.

Offline is a first-class answer, not a failure: a check that could not run reports `unchecked`, never
`absent`. `None` is not `False` anywhere in this file.
"""

import functools
import logging
from collections.abc import Iterator, Mapping, Sequence
from contextlib import closing, contextmanager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict

import duckdb
from just_dna_compiler.hints import Alteration, Finding
from just_dna_compiler.resolution import pseudoautosomal_twin
from just_dna_format.vrs import normalize_chrom

from just_dna_enricher import clinvar, resolver
from just_dna_enricher.answer_store import answer_run

# Re-exported so `lookup.LookupClients` and `lookup.CLIENT_FIELDS` stay importable (P3); the home is `clients`.
from just_dna_enricher.clients import CLIENT_FIELDS as CLIENT_FIELDS
from just_dna_enricher.clients import LookupClients as LookupClients
from just_dna_enricher.clinvar import ClinicalCall, lookup_clin_sig
from just_dna_enricher.clinvar import lookup_loci as clinvar_lookup_loci
from just_dna_enricher.ensembl import EnsemblResolver, _capture_replay_reasons, _grch38_base_reader
from just_dna_enricher.eutils import EutilsClient, is_missing
from just_dna_enricher.gnomad import GnomadClient, PopulationCounts
from just_dna_enricher.grch37 import GRCH37_BUILD, Grch37Client, RsidRecovery, recover_rsid
from just_dna_enricher.identifiers import (
    GeneStatus,
    OntologyClient,
    RsidStatus,
    TraitStatus,
    _check_rsids_with_history,
)
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import resolution_authority
from just_dna_enricher.literature import (
    CrossrefClient,
    EuropePmcClient,
    PmcIdConverterClient,
    _identifiers,
    bibliographic,
)
from just_dna_enricher.locations import (
    resolve_clinvar_reference,
    resolve_ensembl_reference,
    resolve_pubmind_reference,
)
from just_dna_enricher.net import dedupe
from just_dna_enricher.parquet_reads import SnapshotRow, _integer_cell, _required_text
from just_dna_enricher.pubmind_draft import PubMindDraftError, select_by_positions
from just_dna_enricher.remote import (
    REMOTE_LANES,
    RemoteAnswer,
    RemoteRoute,
    RemoteSnapshots,
    SnapshotRouteUnavailable,
)
from just_dna_enricher.resolver import lookup_loci
from just_dna_enricher.sequences import ResolvedLocus, SequenceProxy, held_by_one_run

logger = logging.getLogger(__name__)


def _brief(exc: Exception) -> str:
    """Keep the OS reason without the local path, or the first line of a query error."""
    cause = exc.__cause__
    while cause is not None:
        if isinstance(cause, OSError) and cause.strerror:
            return cause.strerror
        cause = cause.__cause__
    return str(exc).strip().splitlines()[0]


#: Why each looked-up column is reported rather than written. Mirrors `hints.REDUNDANCY_BEARING`,
#: which names the check that would be spent; this names the reason in the report's own vocabulary.
_REFUSAL_BY_COLUMN: dict[str, str] = {
    "rsid": "identity_bearing",
    "chrom": "redundancy_bearing",
    "start": "redundancy_bearing",
    "ref": "redundancy_bearing",
    "alts": "redundancy_bearing",
    "clin_sig": "redundancy_bearing",
    "doi": "redundancy_bearing",
    "pmid": "redundancy_bearing",
    "trait_efo_id": "intent_bearing",
    "gene": "intent_bearing",
}


class PopulationHint(PopulationCounts):
    """One population answer with the queried allele and the derived frequency."""

    allele: str
    variant_id: str
    vrs_id: str | None
    allele_frequency: float | None


@dataclass
class VariantHint:
    """What is known about one variant, and what of it is the author's to write.

    `loci` is the uniform locus shape every link in this package returns —
    `{chrom, start, ref, alts}` with `start` 1-based and `alts` comma-joined."""

    rsid: str | None = None
    rsid_status: RsidStatus | None = None
    loci: list[ResolvedLocus] = field(default_factory=list)
    rsid_candidates: list[str] = field(default_factory=list)
    populations: list[PopulationHint] = field(default_factory=list)
    clin_sig: list[ClinicalCall] = field(default_factory=list)
    #: PubMind's records at each resolved allele — every PVID, never one winner. Empty means
    #: either that the corpus holds nothing there or that no snapshot was consulted, and the two
    #: are told apart by the findings rather than by this list.
    pubmind: list[SnapshotRow] = field(default_factory=list)
    vrs_id: str | None = None
    findings: list[Finding] = field(default_factory=list)
    alterations: list[Alteration] = field(default_factory=list)
    #: What was consulted, by **label**: a cache lane's name (`ensembl`, `clinvar`) or a live source
    #: (`ensembl-rest`, `ensembl-live`). Never a filesystem path (S93): a host serving this over HTTP
    #: must not have to scrub its own directory layout out of a set, and a lane name is the thing a
    #: reader can act on. Which files those labels resolved to is `snapshots`.
    checked: set[str] = field(default_factory=set)
    #: Label → the snapshot path it resolved to, for every snapshot this lookup opened or tried to
    #: (`ensembl`, `clinvar`, `pubmind`). A host that keeps its layout private drops this field.
    #: Ordinary findings and `checked` use labels. Inspection failures include the failed path
    #: so the operator can fix permissions, so the host must also redact those findings.
    snapshots: dict[str, str] = field(default_factory=dict)
    #: Lane → where its answer came from, for every lane answered **remotely** (0.9, RM430): the route
    #: (`proxy`, `hf`), the release label that route states, the proxy's `served_from` and the Hub
    #: revision. `None` when no lane was answered remotely, which is every lookup without a
    #: `LookupClients.snapshots` holder; a lane answered from local disk is in `snapshots` instead.
    routes: dict[str, RemoteRoute] | None = None
    #: The resolution link supplying the final loci. Other links can still appear in checked.
    source: str | None = None

    @property
    def ambiguous(self) -> bool:
        """More than one locus, or more than one rsID at a position — the author must choose."""
        return len(self.loci) > 1 or len(self.rsid_candidates) > 1

    def __str__(self) -> str:
        where = f"{len(self.loci)} locus/loci" if self.loci else "no locus found"
        return f"{self.rsid or '(position)'}: {where}, {len(self.findings)} finding(s)"


@dataclass
class CitationHint:
    """What is known about one citation. Every existence answer is tri-state.

    **Existence is not identity, which is why the bibliographic fields are here** (S12). PMIDs are
    densely allocated, so a recalled or invented 8-digit number is very likely to be a real record —
    for a different paper — and `pmid_exists=True` alone therefore cannot catch a fabricated citation.
    Fabrication is a failure of *identity*, so the answer has to name the paper it found and let the
    caller compare it against the one they meant. `title`/`journal`/`year`/`first_author` arrive in the
    response that answers existence — PubMed's `esummary` for a PMID, Crossref's `/works` record for a
    DOI (RM262) — so neither costs an extra request. With both identifiers, PubMed's fill the fields.
    """

    pmid: str | None = None
    doi: str | None = None
    pmid_exists: bool | None = None
    doi_exists: bool | None = None
    registry_doi: str | None = None
    pmcid: str | None = None
    open_access: bool | None = None
    abstract_available: bool | None = None
    # What the record says it is. `None` means the field was absent or the record was never fetched —
    # never "untitled".
    title: str | None = None
    journal: str | None = None
    year: str | None = None
    first_author: str | None = None
    findings: list[Finding] = field(default_factory=list)
    alterations: list[Alteration] = field(default_factory=list)

    def __str__(self) -> str:
        return f"pmid={self.pmid} exists={self.pmid_exists} doi={self.doi} exists={self.doi_exists}"


def _advisory(column: str, value: str, source: str, note: str) -> Alteration:
    """An answer the author must type themselves. `applied=False`, always."""
    return Alteration(
        row=0,
        column=column,
        before="",
        after=value,
        kind="advisory",
        applied=False,
        source=source,
        # Indexed, never `.get(column, <member>)`: a default that is itself a member of the refusal
        # vocabulary hands the next advisory column the MILDEST refusal silently, where
        # `identity_bearing` may be the right one (`@lookup-with-a-default-hides-a-new-member`).
        # A column the map does not know is a KeyError at the call, which is the loud failure.
        refusal=_REFUSAL_BY_COLUMN[column],
        note=note,
    )


@dataclass
class _ClinVarSites:
    """Complete position answers held only for this hint, including positions answered empty."""

    covered: set[tuple[str, int]] = field(default_factory=set)
    rows: list[dict[str, object]] = field(default_factory=list)
    route: RemoteRoute | None = None

    def read(self, hint: VariantHint, remote: RemoteSnapshots, sites: list[tuple[str, int]]) -> None:
        """Fetch only the positions a previous complete reply has yet to cover."""
        canonical = dict.fromkeys((normalize_chrom(c) or c, s) for c, s in sites)
        missing = [site for site in canonical if site not in self.covered]
        if missing:
            keys: dict[str, Sequence[object]] = {
                "chrom": [c for c, _ in missing],
                "start": [s for _, s in missing],
            }
            answer = _ask_remote(remote, "clinvar", keys)
            _record_route(hint, "clinvar", answer)
            self.rows.extend(answer.rows)
            self.covered.update(missing)
            self.route = self.route or answer.route


@contextmanager
def _lookup_clients(clients: LookupClients | None) -> Iterator[LookupClients]:
    """Scope answers to the lookup and close any bundle the lookup owns."""
    session = closing(LookupClients()) if clients is None else nullcontext(clients)
    with session as bundle, answer_run(bundle.answer_store):
        yield bundle


def lookup_variant(
    *,
    rsid: str | None = None,
    chrom: str | None = None,
    start: int | None = None,
    ref: str | None = None,
    alts: str | None = None,
    ambiguity: bool = False,
    frequencies: bool = False,
    offline: bool = False,
    ensembl_cache: Path | None = None,
    clinvar_cache: Path | None = None,
    pubmind_cache: Path | None = None,
    dbsnp_history_cache: Path | None = None,
    clients: LookupClients | None = None,
    rsid_index: Path | None = None,
) -> VariantHint:
    """Answer "what is this variant?" — validity, coordinates, alleles, frequencies, clinical calls.

    Give an `rsid`, a coordinate, or both. A one-to-many rsID returns every locus,
    and a position matching several rsIDs returns
    every candidate. `ambiguity=True` adds the explicit warning; the candidates are always returned,
    because hiding them would be a decision too.

    `frequencies=True` is opt-in because it costs a paced gnomAD round trip (one per six seconds).

    **A lane with no local snapshot is asked remotely when `clients.snapshots` holds a
    `remote.RemoteSnapshots`** (0.9, RM430), in the local snapshot's place and before live Ensembl
    REST: the proxy, then Hugging Face, read by the same SQL the local reader runs. Ensembl is asked
    by position only; ClinVar by rsID and by position, and for its clinical calls. Each lane answered
    remotely says where in `routes`. Never under `offline=True`.

    `rsid_index` is the `ensembl_rsid_index` lane's directory, beside `ensembl_cache` (0.9, RM431), for a
    host that passes its lanes' paths explicitly (the registry's hints): handed to `resolver.lookup_loci`,
    so given it is the only place an index is looked for, never the environment; `None` keeps the lane's
    ladder. An index is read only when it pins the core, and the answer is the scan's either way. A route that could not be asked is a
    `warning` finding; a request a route refuses as wrong (a 422, an unknown table or column, a closed
    holder) raises its `ValueError`, since it is wrong on every route.
    """
    hint = VariantHint(rsid=rsid)
    with _lookup_clients(clients) as clients:
        remote = None if offline else clients.snapshots
        clinvar_sites = _ClinVarSites()
        unreadable: set[str] = set()
        cache_placement = _lookup_from_cache(
            hint,
            rsid,
            chrom,
            start,
            ref,
            alts,
            ensembl_cache,
            clinvar_cache,
            remote,
            clinvar_sites,
            unreadable=unreadable,
            rsid_index=rsid_index,
        )
        if cache_placement is not None:
            hint.source = "cache" if cache_placement == "ensembl" else cache_placement
        no_local_snapshot = not hint.checked and not unreadable
        if not offline:
            # The live coordinate link, in `enrich()`'s own order: caches first, live Ensembl for what
            # they missed. Without it this surface was *silently weaker than the pass it advises on* —
            # `hint variant --rsid rs1799945` answered "not found in Ensembl, position remains unset"
            # for a variant live Ensembl serves at 6:26090951, because the only thing it had ever
            # searched was a local snapshot that did not contain it. An advisory tool that answers "no"
            # where the pass it advises on answers "6:26090951" is worse than one that answers nothing.
            _lookup_live_loci(hint, rsid, clients)
        _check_rsid_currency(
            hint,
            rsid,
            clients,
            offline=offline,
            dbsnp_history_cache=dbsnp_history_cache,
        )
        if no_local_snapshot and "dbsnp_history" not in hint.checked:
            hint.findings.append(
                Finding(
                    None,
                    None,
                    "info",
                    "no local snapshot found: nothing was looked up offline (see `just-dna-enricher "
                    "clinvar build` / the Ensembl cache)",
                )
            )
        if frequencies and not offline:
            _lookup_frequencies(hint, clients, alts)
        if offline:
            hint.findings.append(
                Finding(None, None, "info", "offline: live dbSNP currency and frequencies were not checked")
            )

        _lookup_clin_sig(hint, clinvar_cache, remote, clinvar_sites, (chrom, start, ref, alts))
        _lookup_pubmind(hint, pubmind_cache, (chrom, start, ref, alts))
        if hint.ambiguous and ambiguity:
            hint.findings.append(
                Finding(
                    None,
                    None,
                    "warning",
                    f"ambiguous: {len(hint.loci)} locus/loci and {len(hint.rsid_candidates)} rsID "
                    f"candidate(s). Reported, never picked — a pick among equals is not a finding",
                )
            )
        _note_pseudoautosomal_twins(hint)
        _offer_coordinates(hint)
        _state_position_outcome(hint, rsid)
    return hint


def _state_position_outcome(hint: VariantHint, rsid: str | None) -> None:
    """Say once, at the end, whether the rsID ended with a position — the thing no single link knows.

    Each link reports what *it* searched and stops there, because whether the position remains unset
    depends on legs that run after it: a snapshot miss falls through to live Ensembl online and is the
    end of the road offline. The links used to answer that question for themselves, so a payload could
    carry a locus and a finding saying the position was unset in the same breath (S61) — and a reader
    told everywhere to trust findings over bare values reads that run as a failure. At emission time
    the answer is genuinely unknown, which is the third state, so the link withholds it.

    Only `lookup_variant` has both halves, so the consequence is stated here and nowhere else. Guarded
    on `rsid` because a position-only lookup fills `rsid_candidates` and never `loci`: announcing an
    unset position to a caller who supplied one would be the same false sentence with a new subject.
    """
    if not rsid or hint.loci:
        return
    hint.findings.append(Finding(None, None, "info", f"{rsid}: position remains unset"))


def _lookup_from_cache(
    hint: VariantHint,
    rsid: str | None,
    chrom: str | None,
    start: int | None,
    ref: str | None,
    alts: str | None,
    ensembl_cache: Path | None,
    clinvar_cache: Path | None,
    remote: RemoteSnapshots | None,
    clinvar_sites: _ClinVarSites,
    *,
    unreadable: set[str],
    rsid_index: Path | None = None,
) -> str | None:
    """The snapshot links: the Ensembl snapshot, then ClinVar, in `enrich()`'s own order.

    Each reference gets **its own** lookup — the two are signature-identical but read different
    tables, and pointing the Ensembl one at a ClinVar snapshot asks for columns that are not there.

    A lane with no local snapshot is asked through `remote` when a holder is given (RM430): the same
    reader SQL over the rows the remote route answered, so the link reads alike on every route."""
    positions: list[tuple[str | None, int | None, str | None, str | None]] = (
        [(chrom, start, ref, alts)] if chrom is not None and start is not None else []
    )
    links = (
        (functools.partial(lookup_loci, rsid_index=rsid_index), "ensembl"),
        (clinvar_lookup_loci, "clinvar"),
    )
    for lookup, label in links:
        try:
            reference = (
                resolve_ensembl_reference(ensembl_cache)
                if label == "ensembl"
                else resolve_clinvar_reference(clinvar_cache)
            )
        except LaneInspectionError as exc:
            unreadable.add(label)
            reference = None
            hint.findings.append(
                Finding(
                    None,
                    None,
                    "warning",
                    f"{label} was not consulted locally: snapshot could not be read: {exc}",
                )
            )
        if reference is None and remote is None:
            continue
        # A snapshot that is present but not the shape this link expects is a normal condition for an
        # advisory lookup (a half-built or older cache), so it becomes a finding rather than an
        # exception at the author. Nothing here is load-bearing enough to fail a question.
        try:
            if reference is not None:
                hint.snapshots[label] = str(reference)
                by_rsid, by_position, warnings = lookup(reference, [rsid] if rsid else [], positions)
            else:
                if remote is None:
                    raise ValueError("A remote locus read needs a snapshot client")
                answered = _remote_loci(
                    hint, label, rsid, positions, remote, clinvar_sites, local_unreadable=label in unreadable
                )
                if answered is None:
                    continue
                by_rsid, by_position, warnings = answered
        except SnapshotRouteUnavailable as exc:
            # Could not ask is not an absence (`@unreachable-not-absent`): no locus, and said so.
            hint.findings.append(
                Finding(
                    None,
                    None,
                    "warning",
                    f"{label}: the snapshot could not be asked remotely, so its answer is unchecked "
                    f"rather than empty ({exc})",
                )
            )
            continue
        except (duckdb.Error, resolver.EnsemblReferenceError, clinvar.ClinVarReferenceError) as exc:
            # The label, not the path: the path is in `snapshots` for whoever wants it, and the prose
            # stays free of the server's directory layout (S93). duckdb's own first line may still
            # name the file — that is upstream's sentence, kept as evidence.
            hint.findings.append(Finding(None, None, "info", f"{label} snapshot unreadable: {_brief(exc)}"))
            continue
        hint.checked.add(label)
        for locus in by_rsid.get(rsid or "", []):
            if locus not in hint.loci:
                hint.loci.append(locus)
        for candidates in by_position.values():
            for candidate in candidates:
                if candidate not in hint.rsid_candidates:
                    hint.rsid_candidates.append(candidate)
        hint.findings.extend(Finding(None, None, "info", w) for w in warnings)
        if hint.loci:
            return label  # first hit wins, the same order `enrich()` uses
    return None


#: The table each snapshot link asks a remote route for: its `data/` payload, named as the registry
#: names it (`remote.table_name`).
_REMOTE_TABLES = {"ensembl": "homo_sapiens", "clinvar": "clinvar"}


def _remote_loci(
    hint: VariantHint,
    label: str,
    rsid: str | None,
    positions: list[tuple[str | None, int | None, str | None, str | None]],
    remote: RemoteSnapshots,
    clinvar_sites: _ClinVarSites | None = None,
    *,
    local_unreadable: bool = False,
) -> (
    tuple[
        dict[str, list[ResolvedLocus]],
        dict[tuple[str | None, int | None, str | None, str | None], list[str]],
        list[str],
    ]
    | None
):
    """One link's answer from `remote`, through the link's own reader SQL; `None` when it asks nothing.

    Raises `SnapshotRouteUnavailable` when no route could answer. Ensembl is asked by position only
    (an rsID alone is never sent remotely), so an rsID-only question skips it, saying why.
    """
    chrom, start = (positions[0][0], positions[0][1]) if positions else (None, None)
    position_key: dict[str, Sequence[object]] | None = (
        {"chrom": [chrom], "start": [start]} if positions else None
    )
    if REMOTE_LANES[label].needs_position and position_key is None:
        if rsid and not local_unreadable:
            hint.findings.append(
                Finding(
                    None,
                    None,
                    "info",
                    f"{label}: no local snapshot, and an rsID alone is never asked remotely (it needs "
                    "chrom + start)",
                )
            )
        return None
    if label == "ensembl":
        if position_key is None:
            raise ValueError("Ensembl requires a position key")
        answer = _ask_remote(remote, label, position_key)
        _record_route(hint, label, answer)
        return resolver._loci_from_rows(answer.rows, [], positions)
    if not rsid and not positions:
        return None
    if clinvar_sites is None:
        clinvar_sites = _ClinVarSites()
    rows: list[dict[str, object]] = []
    route: RemoteRoute | None = None
    sites = [(chrom, start)] if chrom is not None and start is not None else []
    if rsid:
        # The proxy matches every column it is given (AND), so the rsID and the position stay two
        # questions; a combined read on Hugging Face would lose the keyed row-group pruning (RM462).
        answer = _ask_remote(remote, label, {"rsid": [rsid]})
        _record_route(hint, label, answer)
        rows.extend(answer.rows)
        route = answer.route
        placed, _, _ = clinvar._loci_from_rows(answer.rows, [rsid], [], "")
        sites.extend(
            (_required_text(locus["chrom"]), _integer_cell(locus["start"])) for locus in placed.get(rsid, [])
        )
    if positions:
        # One read of the question's position and the rsID's placements together, so the clinical calls
        # at the resolved alleles read the same reply (`_lookup_clin_sig`). Only when the question has a
        # position: this read is then the link's own, and its failure fails the link as it always did. An
        # rsID-only question leaves the placements to the clinical-call read, whose failure is a finding.
        clinvar_sites.read(hint, remote, sites)
        rows.extend(clinvar_sites.rows)
        route = route or clinvar_sites.route
    searched = (
        f"the ClinVar snapshot read over {route.route} (release {route.release or 'unstated'})"
        if route
        else ""
    )
    return clinvar._loci_from_rows(rows, [rsid] if rsid else [], positions, searched)


def _ask_remote(remote: RemoteSnapshots, label: str, keys: Mapping[str, Sequence[object]]) -> RemoteAnswer:
    """`remote.lookup` for a link's table.

    A request a route refuses as wrong (a 422, an unknown lane, table or column, a closed holder) raises
    its `ValueError` out of `lookup_variant` (the pm, 2026-11-18): it is wrong on every route, a
    caller's or our own defect, and an `unchecked` finding would report it as an outage. Only
    `SnapshotRouteUnavailable`, a route that could not be asked, becomes a finding.
    """
    return remote.lookup(label, _REMOTE_TABLES[label], keys)


def _record_route(hint: VariantHint, label: str, answer: RemoteAnswer) -> None:
    """Note where `label` was answered; a second route in the same lookup is said, never folded."""
    route = answer.route
    hint.routes = hint.routes if hint.routes is not None else {}
    known = hint.routes.setdefault(label, route)
    if known != route:
        hint.findings.append(
            Finding(
                None, None, "info", f"{label} answered over two routes in one lookup: {known} and {route}"
            )
        )


def _lookup_live_loci(hint: VariantHint, rsid: str | None, clients: LookupClients) -> None:
    """Live Ensembl (REST) for an rsID no local snapshot resolved.

    Runs **only** on a cache miss, so a provisioned snapshot still answers without egress and the
    order matches `enrich()`'s. Reports the source it came from, because a locus from the network and
    a locus from a pinned snapshot are not equally reproducible and the author should know which they
    have. A failure is a finding, never an exception — nothing here is load-bearing enough to fail a
    question.

    **An unreachable Ensembl is reported as unchecked, never as absent (S20).** `resolve_rsid` returns
    `None` for "could not ask" against `[]` for "asked, nothing there", and the two get different
    findings at different severities: `warning` for the failure, because the caller has to decide
    whether to re-run, and `info` for the genuine absence, which is a finished answer. `checked` records
    the source whenever Ensembl actually answered — including when it answered nothing — so the set says
    what was consulted rather than leaving a caller to infer it from a missing element.
    """
    if not rsid or hint.loci:
        return
    with _capture_replay_reasons() as reasons:
        loci, source = clients.ensure("ensembl", EnsemblResolver).resolve_rsid(rsid)
    if reasons:
        for reason in reasons:
            hint.findings.append(Finding(None, None, "warning", reason))
        if loci is None:
            return
    if loci is None and source is not None:
        hint.findings.append(
            Finding(
                None,
                None,
                "warning",
                f"{rsid}: live {source} answered with an indel whose anchor base could not be read, "
                f"so no position is given — re-run with the sequence service reachable",
            )
        )
        return
    if loci is None:
        hint.findings.append(
            Finding(
                None,
                None,
                "warning",
                f"{rsid}: live Ensembl could not be reached, so its answer is unchecked rather than "
                f"empty — re-run before reading this as an rsID Ensembl does not have",
            )
        )
        return
    hint.checked.add(source or "ensembl-live")
    if not loci:
        hint.findings.append(
            Finding(None, None, "info", f"{rsid}: live Ensembl has no GRCh38 locus for it either")
        )
        return
    hint.loci.extend(loci)
    hint.source = source or "ensembl"
    hint.findings.append(
        Finding(
            None,
            None,
            "info",
            f"{rsid}: {len(loci)} locus/loci from live {source} — not from a pinned snapshot, so "
            f"re-running may differ as Ensembl advances",
        )
    )


def _check_rsid_currency(
    hint: VariantHint,
    rsid: str | None,
    clients: LookupClients,
    *,
    offline: bool,
    dbsnp_history_cache: Path | None,
) -> None:
    """dbSNP is the oracle for merge status — Ensembl 400s on some merged ids and would misreport."""
    if not rsid:
        return
    placed = (rsid,) if resolution_authority(hint.source) == "ensembl" else ()
    batch = _check_rsids_with_history(
        [rsid],
        client=None if offline else clients.ensure("eutils", EutilsClient),
        dbsnp_history_cache=dbsnp_history_cache,
        placed=placed,
        ask_live=not offline,
    )
    if batch.failure is not None:
        hint.findings.append(Finding(None, "rsid", "warning", f"eutils could not be asked: {batch.failure}"))
    if batch.history is not None:
        hint.checked.add("dbsnp_history")
        hint.snapshots["dbsnp_history"] = str(batch.history.path)
    # RM623 (S235): the bundle's source is read offline too, as `enrich()` reads it: a local FASTA is the one
    # source the offline gate admits, so it is kept through `held_by_one_run`, which turns an online FASTA proxy
    # into an offline one on the same file. Any other proxy is set aside offline, as the assertions pass does.
    sequences = getattr(clients.ensembl, "sequences", None)
    if offline and sequences is not None and not getattr(sequences, "local_fasta", False):
        sequences = None
    if sequences is None:
        sequences = SequenceProxy(offline=offline)
    sequences = held_by_one_run(sequences, offline=offline)
    replacements = batch._placements(
        [rsid], _grch38_base_reader(sequences.subsequence), placed=placed, live_ids=[rsid]
    )
    if rsid in batch.live_records:
        hint.checked.add("dbsnp")
    if replacement := replacements.get(rsid):
        hint.loci = replacement.loci or []
        hint.source = replacement.source if hint.loci else None
        if replacement.loci is None:
            hint.findings.append(
                Finding(None, "rsid", "warning", f"{rsid}: dbSNP indel needs a reference anchor")
            )
        elif hint.source == "cache":
            # Keep the archive's classification and release alongside the placed-withdrawal warning.
            hint.findings.append(
                Finding(None, "rsid", "info", f"{batch.statuses[rsid]}. The alleles come from dbSNP history.")
            )
    status, historical = batch._hint_status(rsid)
    if status is None:
        return
    hint.rsid_status = status
    if (warning := status.warning) is not None:
        hint.findings.append(Finding(None, "rsid", "warning", warning))
    if historical is not None:
        hint.findings.append(
            Finding(
                None,
                "rsid",
                "warning",
                f"eutils reports {rsid} as {status.state} ({status}). dbsnp_history reports: {historical}.",
            )
        )
        return
    if hint.rsid_status.is_current or hint.rsid_status.warning is not None:
        return
    hint.findings.append(Finding(None, "rsid", "warning", str(hint.rsid_status)))
    if hint.rsid_status.current:
        hint.alterations.append(
            _advisory(
                "rsid",
                hint.rsid_status.current,
                "dbsnp",
                "reported, never written: rewriting an rsID is an identity migration performed by a "
                "network lookup — variant_key would change with no authored edit anywhere",
            )
        )


def _lookup_frequencies(hint: VariantHint, clients: LookupClients, alts: str | None = None) -> None:
    """Population allele counts for **every** resolved allele. gnomAD serves no `af`; it is ac/an here.

    **Asked per allele, because that is what the question is** (S108, RM255). This leg used to keep
    `[locus for locus in hint.loci if "," not in locus["alts"]][0]` — so a multi-allelic rsID, which
    is what a common GWAS lead SNP usually is (`rs3752246` is `19:1056493 G>C,T`), made **no request
    at all** and appended **no finding**, and an empty `populations` read exactly like "gnomAD has
    nothing here". The two neighbouring exits both say what happened; this one said nothing, which is
    the silent-pass shape the whole package is written against. The `[0]` was a second defect inside
    the first: a one-to-many rsID with two single-allele loci had its second locus dropped in silence
    too.

    `fetch_frequencies` keys on `chrom-pos-ref-alt` and batches twenty ids per request, so asking
    about every allele of every locus costs the same one paced round trip the old single-allele
    question did.

    `alts` is the caller's own filter, honoured here: a caller who names an allele gets that allele's
    frequencies. An `alts=` naming something no resolved locus offers is a **finding**, not an empty
    answer — it is the one case where the author asked about a variant this locus does not have.
    """
    wanted = {a.strip() for a in str(alts).split(",") if a.strip()} if alts else None
    #: `variant_id -> (locus, alt)`, in resolution order, so a row can name the allele it describes.
    asked: dict[str, tuple[ResolvedLocus, str]] = {}
    offered: list[str] = []
    for locus in hint.loci:
        if not (locus.get("ref") and locus.get("alts")):
            continue
        for alt in str(locus["alts"]).split(","):
            alt = alt.strip()
            if not alt:
                continue
            offered.append(alt)
            if wanted is not None and alt not in wanted:
                continue
            asked.setdefault(f"{locus['chrom']}-{locus['start']}-{locus['ref']}-{alt}", (locus, alt))
    if not asked:
        # Three reasons the question cannot be put, each naming its own remedy rather than returning
        # an empty list that reads as an answer.
        if not hint.loci:
            reason = "no locus was resolved, so there is no coordinate to ask gnomAD about"
        elif not offered:
            reason = "the resolved locus carries no ref/alts, and gnomAD is keyed on an allele"
        else:
            reason = (
                f"alts={alts!r} names no allele this locus offers ({','.join(dedupe(offered))}) — "
                f"drop the filter to ask about all of them"
            )
        hint.findings.append(Finding(None, None, "info", f"frequencies not looked up: {reason}"))
        return
    client = clients.ensure("gnomad", GnomadClient)
    try:
        found = client.fetch_frequencies(list(asked))
    except Exception as exc:  # a lookup is advisory; a gnomAD outage must not raise at the author
        hint.findings.append(Finding(None, None, "info", f"frequencies unchecked: {exc}"))
        return
    answered: list[str] = []
    for variant_id, (_locus, alt) in asked.items():
        record = found.get(variant_id)
        if record is None and variant_id in getattr(client, "unanswered", {}):
            # gnomAD answered this allele with an error, not an absence (RM361).
            hint.findings.append(Finding(None, None, "info", f"frequencies unchecked for {variant_id}"))
            continue
        if record is None:
            # Per allele, and the id carries the allele — so a `G>C,T` locus whose `C` is known and
            # whose `T` is not says exactly that, rather than one sentence about the pair.
            hint.findings.append(Finding(None, None, "info", f"gnomAD has no record for {variant_id}"))
            continue
        answered.append(alt)
        for population in record.get("populations", []):
            allele_count, allele_number = population.get("allele_count"), population.get("allele_number")
            hint.populations.append(
                {
                    **population,
                    # **The row carries its allele**, because a multi-allelic locus produces two rows
                    # per ancestry group and nothing else in the row tells them apart — a cell key
                    # carries the value when two rows may state two claims.
                    "allele": alt,
                    "variant_id": variant_id,
                    "vrs_id": record.get("vrs_id"),
                    # gnomAD deliberately exposes no per-group frequency, so it is computed here rather
                    # than read. `None` when the denominator is absent or zero — never a silent 0.0.
                    "allele_frequency": (
                        allele_count / allele_number if allele_count is not None and allele_number else None
                    ),
                }
            )
    # **One id per ALT** (`@vrsid-per-alt`): the hint's scalar `vrs_id` can only name a variant when
    # exactly one allele answered. With two, a first-wins scalar would label the hint with one of
    # them and the reader could not tell which — the ids ride on the population rows instead.
    if len(answered) == 1:
        hint.vrs_id = found[next(k for k, (_l, a) in asked.items() if a == answered[0])].get("vrs_id")


def _note_pseudoautosomal_twins(hint: VariantHint) -> None:
    """Say which loci are one pseudoautosomal place, and which spelling to author (RM492).

    Ensembl lists a PAR variant on X and on Y, so the ambiguity line reads the two as a pick among
    equals, and an author who took Y was then refused at a strict compile for a "reference
    disagreement". They are one place on two contigs; the X spelling is the one a GRCh38 analysis set
    calls and the one enrich records (`@par-one-place`). `ambiguous` and `loci` do not move: the payload
    still reports what the source answered, and this only reads it.
    """
    for locus in hint.loci:
        twin = pseudoautosomal_twin(
            locus.get("chrom"),
            locus.get("start"),
            locus.get("ref"),
            [(other.get("chrom"), other.get("start"), other.get("ref")) for other in hint.loci],
        )
        if twin is None:
            continue
        y_place, x_place = f"Y:{locus.get('start')}", f"{twin[0]}:{twin[1]}"
        hint.findings.append(
            Finding(
                None,
                None,
                "info",
                f"{y_place} and {x_place} are one pseudoautosomal place spelled on two contigs, not two "
                f"variants to choose between: author {x_place}, the spelling a GRCh38 analysis set calls and "
                f"enrich records",
            )
        )


def _alleles_of(loci: list[ResolvedLocus]) -> list[tuple[str, int, str, str]]:
    """One `(chrom, start, ref, alt)` per ALT of each locus that states both alleles."""
    return [
        (_required_text(locus["chrom"]), _integer_cell(locus["start"]), _required_text(locus["ref"]), alt)
        for locus in loci
        if locus.get("ref") and locus.get("alts")
        for alt in str(locus["alts"]).split(",")
        if alt
    ]


def _lookup_clin_sig(
    hint: VariantHint,
    clinvar_cache: Path | None,
    remote: RemoteSnapshots | None,
    clinvar_sites: _ClinVarSites,
    authored: tuple[str | None, int | None, str | None, str | None],
) -> None:
    """ClinVar's own call at each resolved allele and at the authored one — advisory in the strongest sense.

    Three outcomes, each said (RM490): no allele to ask (an `info` naming the way to ask), the calls
    held, or none held at the alleles asked (an `info` naming them, and saying when one was read only at
    the author's spelling).

    Writing it would have the format adopt ClinVar's clinical opinion, and the charter forbids the
    format arbitrating a clinical dispute (which is why `verify_clin_sig` warns in *both* modes).

    With a remote holder the same query reads the position replies already held for this hint.
    A resolved allele at a position first learned from live Ensembl can need another read."""
    try:
        reference = resolve_clinvar_reference(clinvar_cache)
    except LaneInspectionError as exc:
        hint.findings.append(
            Finding(None, "clin_sig", "warning", f"ClinVar snapshot could not be read: {exc}")
        )
        reference = None
    if reference is None and remote is None:
        return
    if reference is not None:
        hint.snapshots["clinvar"] = str(reference)
    resolved = _alleles_of(hint.loci)
    # The authored allele is asked too (RM490, S169), as `_lookup_pubmind` asks it: a position key
    # fills `rsid_candidates` and never `loci` (RM125), so a leg reading `loci` alone asked ClinVar at
    # nothing for every coordinate-keyed lookup, and said nothing. The lane is allele-exact, so the
    # author's allele is as good a question as a resolved one; it is only unchecked against Ensembl.
    chrom, start, ref, alts = authored
    typed = (
        _alleles_of([{"chrom": chrom, "start": start, "ref": ref, "alts": alts}])
        if chrom and start is not None and ref and alts
        else []
    )
    # One question per allele, whatever the contig's spelling: the reader answers `chr11` and `11`
    # alike, so asking both would list each of ClinVar's records twice.
    asked: dict[tuple[str, int, str, str], tuple[str, int, str, str]] = {}
    for allele in [*resolved, *typed]:
        asked.setdefault((normalize_chrom(allele[0]) or allele[0], *allele[1:]), allele)
    alleles = list(asked.values())
    if not alleles:
        # Nobody asked is the third state: an empty `clin_sig` beside `clinvar` in `checked` read as
        # "ClinVar has nothing here" (S169). `checked` names the coordinate links that answered.
        candidates = f": {', '.join(hint.rsid_candidates)}" if hint.rsid_candidates else ""
        hint.findings.append(
            Finding(
                None,
                "clin_sig",
                "info",
                f"clin_sig unchecked: no allele to ask ClinVar at (give ref and alts, or ask by rsid{candidates})",
            )
        )
        return
    try:
        if reference is not None:
            found = lookup_clin_sig(reference, alleles)
        else:
            if remote is None:
                raise ValueError("A remote ClinVar read needs a snapshot client")
            clinvar_sites.read(hint, remote, [(a[0], a[1]) for a in alleles])
            found = clinvar._clin_sig_from_rows(clinvar_sites.rows, alleles)
    except SnapshotRouteUnavailable as exc:
        hint.findings.append(
            Finding(
                None, "clin_sig", "warning", f"ClinVar could not be asked remotely, clin_sig unchecked: {exc}"
            )
        )
        return
    except (duckdb.Error, clinvar.ClinVarReferenceError) as exc:
        hint.findings.append(
            Finding(
                None, "clin_sig", "info", f"ClinVar snapshot unreadable, clin_sig unchecked: {_brief(exc)}"
            )
        )
        return
    for allele in alleles:
        hint.clin_sig.extend(found.get(allele, []))
    unheld = [allele for allele in alleles if not found.get(allele)]
    if unheld and not hint.clin_sig:
        resolved_keys = {(normalize_chrom(a[0]) or a[0], *a[1:]) for a in resolved}
        spelling = (
            ""
            if all((normalize_chrom(a[0]) or a[0], *a[1:]) in resolved_keys for a in unheld)
            else ", read at the spelling you gave and not checked against Ensembl, so a differently "
            "padded or normalized spelling of the same event is not ruled out"
        )
        named = ", ".join(f"{c}:{s} {r}>{a}" for c, s, r, a in unheld)
        hint.findings.append(
            Finding(None, "clin_sig", "info", f"clin_sig: ClinVar holds no record at {named}{spelling}")
        )
    for record in hint.clin_sig:
        call = record.get("clin_sig")
        if call:
            hint.alterations.append(
                _advisory(
                    "clin_sig",
                    str(call),
                    "clinvar",
                    "ClinVar's own call. Yours is cross-checked against it and the two are allowed "
                    "to differ — the format never arbitrates a clinical dispute",
                )
            )


def _lookup_pubmind(
    hint: VariantHint,
    pubmind_cache: Path | None,
    authored: tuple[str | None, int | None, str | None, str | None],
) -> None:
    """What PubMind's corpus says at each resolved allele — reported, never written (RM134 § D).

    **It may not fill `clin_sig`, and the reason is sharper here than for ClinVar.** That cell is
    cross-examined by the concordance check, and a hint that filled it from one of the authorities
    being compared would make the check agree with the source it is checking (`@hint-redundancy-bearing`).
    So every call comes back as an `Alteration` with `applied=False` and the redundancy-bearing
    refusal, exactly as ClinVar's does — the same defect `@draft-digest` handles one layer down, and
    here there is no digest to rescue it.

    **Three states, not two.** No snapshot is *nobody asked* — the snapshot is operator-built and
    there is deliberately nothing to download — and it says so rather than answering silently, because
    an empty answer would otherwise read as "PubMind states nothing here". An absence *in* the corpus
    is the third state and is also reported: no paper survived their triage, which is not a benign
    call and not a disagreement.

    A contested coordinate returns every record. Picking one would need an ordering nobody has
    defined, and a hint that picked would be answering a question the snapshot refuses to.
    """
    #: The coordinate the caller typed counts as well as one a lookup resolved, which is a
    #: difference from the ClinVar leg and follows from the source rather than from taste: `hint.loci`
    #: is filled by an **rsID** lookup, and PubMind's channel is coordinate-keyed with most of its
    #: rows carrying no rs-number at all. Asking by coordinate is the case this surface exists for,
    #: so answering nothing there would make the leg unreachable for most of the corpus.
    loci = [*hint.loci]
    chrom, start, ref, alts = authored
    if chrom and start is not None and ref and alts:
        authored_locus: ResolvedLocus = {"chrom": chrom, "start": start, "ref": ref, "alts": alts}
        if authored_locus not in loci:
            loci.append(authored_locus)
    alleles = _alleles_of(loci)
    if not alleles:
        return
    try:
        reference = resolve_pubmind_reference(pubmind_cache)
    except LaneInspectionError as exc:
        hint.findings.append(
            Finding(None, "clin_sig", "warning", f"PubMind snapshot could not be read: {exc}")
        )
        return
    if reference is None:
        hint.findings.append(
            Finding(
                None,
                "clin_sig",
                "info",
                "PubMind was not consulted: no snapshot found ($JUST_DNA_PUBMIND_CACHE, or "
                "--pubmind-cache). It is operator-built and there is none to download, so this is "
                "nobody-asked rather than an absence in their corpus — build one with "
                "`just-dna-enricher pubmind build`",
            )
        )
        return
    hint.snapshots["pubmind"] = str(reference)
    # Normalized on BOTH sides, and on every axis the comparison reads. `select_by_positions`
    # normalizes the chromosome at the query and again at its own filter, so the records come back
    # for `chr1` as readily as for `1` — and then this filter compared them against the caller's own
    # spelling, matched nothing, and the branch below reported that as an established absence in
    # PubMind's corpus. A fabricated negative in the exact case this leg exists for: `hint.loci` is
    # filled by an rsID lookup, and PubMind's channel is coordinate-keyed with most of its rows
    # carrying no rs-number, so a coordinate-only query has no normalized locus to fall back on.
    # Bases are upper-cased for the same reason — a lowercase `ref` is the same allele.
    wanted = {
        (normalize_chrom(str(chrom)), start, str(ref).upper(), str(alt).upper())
        for chrom, start, ref, alt in alleles
    }
    try:
        found = select_by_positions(reference, [(chrom, start) for chrom, start, _, _ in alleles])
    except (duckdb.Error, PubMindDraftError) as exc:
        hint.findings.append(
            Finding(
                None,
                "clin_sig",
                "info",
                f"PubMind snapshot unreadable, its verdict unchecked: {_brief(exc)}",
            )
        )
        return
    hint.pubmind.extend(
        record
        for record in found
        if (
            normalize_chrom(str(record["chrom"])),
            _integer_cell(record["start"]),
            str(record["ref"]).upper(),
            str(record["alt"]).upper(),
        )
        in wanted
    )
    if not hint.pubmind:
        hint.findings.append(
            Finding(
                None,
                "clin_sig",
                "info",
                "PubMind's corpus holds no record at this allele — no paper survived their triage "
                "stage, which is not a benign call and not a disagreement with anybody",
            )
        )
        return
    for record in hint.pubmind:
        call = record.get("clin_sig")
        if not call:
            continue
        hint.alterations.append(
            _advisory(
                "clin_sig",
                str(call),
                "pubmind",
                f"PubMind {record.get('pvid')}: an LLM's reading of the literature "
                f"(confidence {record.get('confidence')}, derivation {record.get('derivation')}). "
                f"Yours is cross-examined against it, so filling it from here would have the check "
                f"agree with the source it is checking",
            )
        )
    calls = {str(r.get("clin_sig") or "") for r in hint.pubmind}
    if len(calls) > 1:
        hint.findings.append(
            Finding(
                None,
                "clin_sig",
                "warning",
                f"PubMind's own records disagree here: {', '.join(sorted(calls))} across "
                f"{len(hint.pubmind)} record(s). Their record id keys on the text a model extracted "
                f"rather than on the coordinate, so one position can carry several — every one is "
                f"reported and none is picked",
            )
        )


def _offer_coordinates(hint: VariantHint) -> None:
    """Offer the resolved coordinate as advisory, and say plainly why it is not filled in.

    The `source` is whichever link actually answered. It was hard-coded to `"snapshot"`, which became
    a lie the moment the live link landed: a coordinate from live Ensembl was labelled as coming from
    a pinned snapshot, in the one field an author reads to decide how reproducible the answer is.
    """
    if len(hint.loci) != 1:
        return  # more than one locus is a choice, not an answer; zero is nothing to offer
    locus = hint.loci[0]
    if hint.source is None:
        return
    source = hint.source
    for column in ("chrom", "start", "ref", "alts"):
        value = locus.get(column)
        if value in (None, ""):
            continue
        hint.alterations.append(
            _advisory(
                column,
                str(value),
                source,
                "resolution fills this into resolution.csv, which is where it belongs: authoring it "
                "instead would make the compiler's rsid-vs-coordinate check compare a source with "
                "itself, and for an rsid-only row that check would not run at all",
            )
        )


_RECOVERY_LEVEL: dict[str, str] = {
    "recovered": "info",
    "ambiguous": "warning",
    "none": "info",
    "place_unknown": "warning",
    "unchecked": "warning",
    "skipped_offline": "info",
}


@dataclass
class OldAssemblyHint:
    """What GRCh37 dbSNP records at an old coordinate, and why it is not written for you (RM48)."""

    recovery: RsidRecovery
    findings: list[Finding] = field(default_factory=list)
    alterations: list[Alteration] = field(default_factory=list)

    def __str__(self) -> str:
        return str(self.recovery)


def lookup_old_assembly(
    *,
    chrom: str,
    start: int,
    ref: str | None = None,
    alts: str | None = None,
    offline: bool = False,
    clients: LookupClients | None = None,
) -> OldAssemblyHint:
    """Answer "I have an hg19 coordinate — what is its rs-number?".

    The authoring answer to a paper that predates GRCh38. It is **recovery, not liftover**, and the
    difference is the whole design: an rs-number authored into `variants.csv` resolves through the
    ordinary chain into a coordinate `resolution._verify` can cross-examine, while a lifted-over
    position becomes the row's sole identity with nothing to check it against — an
    unverifiable-by-construction identity, which is the hazard class behind this tree's 3,038-row
    off-by-one.

    The module stays untouched. The refusal for `rsid` in `_REFUSAL_BY_COLUMN` is
    `identity_bearing`, so a machine filling it would be performing an identity migration by network
    lookup, exactly as `_check_rsid_currency` refuses to do for a merged id.

    Several candidates are **reported, never picked** — `ref`/`alts` narrow them, and a pick among
    equals is not a finding.
    """
    with _lookup_clients(clients) as clients:
        client = None if offline else clients.ensure("grch37", Grch37Client)
        recovery = recover_rsid(chrom, start, ref=ref, alts=alts, client=client, offline=offline)
    hint = OldAssemblyHint(recovery=recovery)
    level = _RECOVERY_LEVEL[recovery.outcome]
    hint.findings.append(Finding(None, None, level, str(recovery)))
    for candidate in recovery.candidates:
        hint.alterations.append(
            _advisory(
                "rsid",
                candidate["rsid"],
                f"dbsnp-{GRCH37_BUILD.lower()}",
                "reported, never written: an rs-number is the row's identity, and filling one from a "
                "lookup migrates variant_key with no authored edit anywhere. Type it into "
                "variants.csv and drop the old coordinate — resolution will place it on the build "
                "the module declares",
            )
        )
    return hint


def lookup_citation(
    *,
    pmid: str | None = None,
    doi: str | None = None,
    pmcid: str | None = None,
    offline: bool = False,
    clients: LookupClients | None = None,
) -> CitationHint:
    """Answer "does this citation exist, and what is its other identifier?".

    A paywall hides the *fulltext*, never the PubMed record, so existence is answerable for
    paywalled work. Crossref covers what PubMed does not index at all (preprints, books, datasets),
    and a DOI's answer names the work it found as a PMID's does (RM262, S113).

    **`pmcid=` is the reverse direction, and it reports rather than fills** (RM50). PubMed and PubMed
    Central number articles independently, `StudyRow.pmid` requires the PubMed one, and a curator
    holding only a PMC id previously had no route to it — the schema refused the cell and named no
    remedy. The resolved PMID comes back as an **advisory** (`applied=False`) the author types
    themselves: writing it into `pmid` would make `literature.exists` compare NCBI against NCBI, the
    same argument that keeps `doi` unfilled. When both are given, the PMC id is additionally checked
    against the PMID's own record, which is where a mismatched pair shows up.
    """
    hint = CitationHint(pmid=pmid, doi=doi)
    if pmcid:
        hint.pmcid = pmcid.strip().upper()
    if offline:
        hint.findings.append(Finding(None, None, "info", "offline: citation existence was not checked"))
        return hint
    with _lookup_clients(clients) as clients:
        resolved_pmid: str | None = None
        if pmcid:
            resolved_pmid = _check_pmcid(hint, hint.pmcid or pmcid, clients, authored_pmid=pmid)
        # A DOI with no PMID beside it has a route to one through Europe PMC (RM263), the same
        # advisory shape as the PMC id's. Only when nothing else supplied a PMID: an authored one wins,
        # and a PMC id's resolution already named the paper.
        if doi and not pmid and not resolved_pmid:
            resolved_pmid = _check_doi_pmid(hint, doi, clients)
        # The resolved id is then put to PubMed, so the answer names the *paper* rather than only a
        # number: a converter reply a curator cannot check against the article they meant is
        # exactly the existence-is-not-identity failure (S12). The authored `pmid` still wins when
        # there is one.
        if pmid or resolved_pmid:
            _check_pmid(hint, pmid or resolved_pmid or "", clients)
        if doi:
            # The **authored** DOI, never a derived one: a DOI the registry just handed over exists
            # by construction, so checking it would answer a question nobody asked.
            _check_doi(hint, doi, clients)
    return hint


def _check_doi(hint: CitationHint, doi: str, clients: LookupClients) -> None:
    """Crossref existence, plus which work the DOI names (RM262, S113).

    The DOI branch used to stop at existence, so a DOI-only citation came back with every identity
    field null and no finding saying the title had not been asked for — and four of four authoring
    runs in one consumer round then pasted the DOI into a free-text search to learn what it was.

    The fields fill only where the PMID branch left them `None`. With both identifiers given, the
    PMID's record is the one `StudyRow` is keyed on, and the DOI's title is still *reported*, in its
    own finding beside the PMID's, so a pair naming two different papers shows up as two titles side
    by side rather than as one silently kept.
    """
    work = clients.ensure("crossref", CrossrefClient).work(doi)
    hint.doi_exists = work.exists
    if work.exists is False:
        hint.findings.append(Finding(None, "doi", "warning", f"Crossref has no record of {doi}"))
        return
    if work.exists is None:
        hint.findings.append(Finding(None, "doi", "info", "Crossref could not be asked"))
        return
    for name in ("title", "journal", "year", "first_author"):
        if getattr(hint, name) is None:
            setattr(hint, name, getattr(work, name))
    if work.title is None and work.agency not in (None, "crossref"):
        # Registered with another agency (a DataCite dataset, RM349): it exists, and Crossref holds no
        # record that could name it, so "Crossref has a record" below would be false.
        hint.findings.append(
            Finding(
                None,
                "doi",
                "info",
                f"DOI {doi} is registered with {work.agency}, not Crossref, so no title is in hand — "
                f"existence is not identity, so confirm this is the work you meant from the DOI's "
                f"landing page.",
            )
        )
        return
    if work.title is None:
        # Datasets and some preprints carry a record and no title. Said, so a null title is not read
        # as "no such paper" or as "nobody asked" — the S113 shape, one case narrower.
        hint.findings.append(
            Finding(
                None,
                "doi",
                "info",
                f"Crossref has a record for DOI {doi} but it names no title — existence is not "
                f"identity, so confirm this is the work you meant from the DOI's landing page.",
            )
        )
        return
    named = ", ".join(part for part in (work.first_author, work.journal, work.year) if part)
    hint.findings.append(
        Finding(
            None,
            "doi",
            "info",
            f"DOI {doi} names: {work.title!r}"
            + (f" ({named})" if named else "")
            + " — existence is not identity, so confirm this is the paper you meant.",
        )
    )


def _check_doi_pmid(hint: CitationHint, doi: str, clients: LookupClients) -> str | None:
    """DOI → PMID through Europe PMC's search (RM263). Reports; never fills.

    One PMID becomes an **advisory** the author types (`pmid` is redundancy-bearing, as for a PMC
    id), and the caller then asks PubMed which paper it is, so a DOI-only lookup ends with two titles,
    Crossref's and PubMed's. **They are reported side by side as two `info` findings and never
    compared**: a DOI names one paper, yet its two title records can differ while naming it, because
    PubMed bracket-translates a non-English title (`10.1055/s-0041-111184` is *Agitation und
    Aggression in der Psychiatrie* at Crossref and *[Agitation and Agression in Psychiatric
    Patients].* at PubMed), and a string comparison would warn on every such paper.

    Several PMIDs for one DOI withhold the advisory and name them all (`@multiplicity-is-a-finding`).
    None is Europe PMC saying it holds no MEDLINE record, which is not PubMed saying it has none
    (`@absence-is-weighted-by-the-base-rate`). A request that failed leaves everything `None`.
    """
    europepmc = clients.ensure("europepmc", EuropePmcClient)
    try:
        pmids = europepmc.pmids_for_doi(doi)
    except Exception as exc:
        hint.findings.append(
            Finding(None, "pmid", "info", f"Europe PMC could not be asked for DOI {doi}'s PMID: {exc}")
        )
        return None
    if not pmids:
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "info",
                f"Europe PMC holds no PubMed record for DOI {doi}. That is Europe PMC's answer, not "
                f"PubMed's; a work PubMed does not index (a preprint, book or dataset) is cited by `doi` "
                f"alone, which studies.csv accepts",
            )
        )
        return None
    if len(pmids) > 1:
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "warning",
                f"Europe PMC holds {len(pmids)} PubMed records for DOI {doi}: {', '.join(pmids)}. None "
                f"is offered as the PMID, because picking one would be a guess; check which paper you "
                f"meant against each",
            )
        )
        return None
    [pmid] = pmids
    hint.alterations.append(
        _advisory(
            "pmid",
            pmid,
            "europepmc",
            f"the PubMed id Europe PMC holds for DOI {doi}. Not written, because the citation check "
            f"compares the pmid you wrote against PubMed's record — filling it from a registry would "
            f"compare the registry with itself",
        )
    )
    return pmid


def _check_pmid(hint: CitationHint, pmid: str, clients: LookupClients) -> None:
    """PubMed existence, plus the DOI and PMC id that arrive free in the same response."""
    eutils = clients.ensure("eutils", EutilsClient)
    try:
        records = eutils.esummary("pubmed", [pmid])
    except Exception as exc:
        hint.findings.append(Finding(None, "pmid", "info", f"PubMed could not be asked: {exc}"))
        return
    record = records.get(pmid)
    if record is None:
        hint.pmid_exists = None  # not asked-and-absent; simply not answered
        return
    hint.pmid_exists = not is_missing(record)
    if not hint.pmid_exists:
        hint.findings.append(Finding(None, "pmid", "warning", f"PubMed has no record for PMID {pmid}"))
        return
    identifiers = _identifiers(record)
    hint.registry_doi = identifiers.get("doi")
    registry_pmcid = identifiers.get("pmcid")
    # An authored PMC id is compared, never overwritten (RM50). A caller who supplied both has two
    # identifiers in mind and the disagreement is the finding; silently replacing one with the other
    # would answer a question nobody asked and hide the one that matters.
    if hint.pmcid and registry_pmcid and hint.pmcid != registry_pmcid.strip().upper():
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "warning",
                f"PMID {pmid} is {registry_pmcid} in PMC, not {hint.pmcid} — the two identifiers "
                f"name different articles",
            )
        )
    elif registry_pmcid:
        hint.pmcid = registry_pmcid
    # Which paper this actually is, from the response that just answered existence (S12). Reported as
    # an `info` finding as well as on the fields, because the caller most likely to have recalled a
    # PMID from memory is the one reading prose rather than JSON.
    citation = bibliographic(record)
    hint.title = citation["title"]
    hint.journal = citation["journal"]
    hint.year = citation["year"]
    hint.first_author = citation["first_author"]
    if hint.title:
        named = ", ".join(part for part in (hint.first_author, hint.journal, hint.year) if part)
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "info",
                f"PMID {pmid} names: {hint.title!r}"
                + (f" ({named})" if named else "")
                + " — existence is not identity, so confirm this is the paper you meant.",
            )
        )
    _check_availability(hint, pmid, clients)
    if hint.registry_doi and not hint.doi:
        hint.alterations.append(
            _advisory(
                "doi",
                hint.registry_doi,
                "pubmed",
                "PubMed's DOI for this PMID. Not written, because the citation check compares the "
                "DOI you wrote against the registry's — filling it from the registry would compare "
                "the registry with itself",
            )
        )


def _check_pmcid(
    hint: CitationHint, pmcid: str, clients: LookupClients, *, authored_pmid: str | None
) -> str | None:
    """PMCID → PMID through NCBI's id converter (RM50). Reports; never fills.

    Returns the resolved PMID so the caller can go on to ask PubMed *which paper that is* — a
    converter that hands back a number and stops is the same existence-is-not-identity failure S12
    was about, one registry over.

    Three outcomes, as everywhere. A resolved id becomes an **advisory** the author types themselves
    (the `registry_doi` idiom), unless they already supplied a `pmid`, in which case the two are
    compared and a disagreement is the finding. An id PMC answers about with no PubMed id is a real
    negative and is said as one. An id the request never reached leaves everything `None`, because
    "could not ask" and "PMC has no such record" are different claims.
    """
    converter = clients.ensure("pmc_idconv", PmcIdConverterClient)
    try:
        resolved = converter.resolve([pmcid])
    except Exception as exc:
        hint.findings.append(Finding(None, "pmid", "info", f"the PMC id converter could not be asked: {exc}"))
        return None
    record = resolved.get(pmcid)
    if record is None:
        hint.findings.append(
            Finding(None, "pmid", "info", f"the PMC id converter did not answer about {pmcid}")
        )
        return None
    if not record.in_pmc:
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "warning",
                f"PMC has no record of {pmcid}" + (f" ({record.error})" if record.error else ""),
            )
        )
        return None
    pmid = record.pmid
    if pmid is None:
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "warning",
                f"{pmcid} is in PMC but carries no PubMed id, so there is no `pmid` to write for it. "
                f"Cite it by `doi` instead, which studies.csv also accepts",
            )
        )
        return None
    if authored_pmid and authored_pmid.strip() != pmid:
        hint.findings.append(
            Finding(
                None,
                "pmid",
                "warning",
                f"{pmcid} is PMID {pmid}, not the {authored_pmid} written beside it — the two "
                f"identifiers name different articles",
            )
        )
        return None
    hint.alterations.append(
        _advisory(
            "pmid",
            pmid,
            "pmc-idconv",
            f"the PubMed id for {pmcid}. Not written, because the citation check compares the pmid "
            f"you wrote against PubMed's record — filling it from NCBI would compare NCBI with "
            f"itself",
        )
    )
    return pmid


def _check_availability(hint: CitationHint, pmid: str, clients: LookupClients) -> None:
    """How far a quote check could reach for this paper: fulltext, abstract, or neither.

    Worth answering before an author writes a `provenance_quote`, because a hit and a miss are not
    symmetric — an abstract miss is not a verdict, it is a shorter search. Europe PMC is **not** an
    existence oracle (unknown ids are silently absent), so a miss here leaves the tri-states `None`
    rather than `False`; existence was already settled by PubMed above."""
    europepmc = clients.ensure("europepmc", EuropePmcClient)
    try:
        found = europepmc.lookup([pmid])
    except Exception as exc:
        hint.findings.append(Finding(None, None, "info", f"Europe PMC could not be asked: {exc}"))
        return
    record = found.get(pmid)
    if record is None:
        return
    hint.open_access = record.get("is_open_access")
    hint.abstract_available = bool(record.get("abstract"))
    if hint.open_access is False and hint.abstract_available:
        hint.findings.append(
            Finding(
                None,
                None,
                "info",
                "not open access: a quote can only be checked against the abstract, where a miss is "
                "not a verdict",
            )
        )


def lookup_trait(curie: str, *, clients: LookupClients | None = None) -> TraitStatus:
    """Is this trait CURIE current, obsolete, or unknown? (OLS4; `unchecked` when it cannot be asked.)"""
    with _lookup_clients(clients) as clients:
        return clients.ensure("ontology", OntologyClient).trait(curie)


def lookup_gene(symbol: str, *, clients: LookupClients | None = None) -> GeneStatus:
    """Is this gene symbol approved or retired? (HGNC exact endpoints, never the fuzzy search.)"""
    with _lookup_clients(clients) as clients:
        return clients.ensure("ontology", OntologyClient).gene(symbol)


class AdvisoryRow(TypedDict):
    """An advisory alteration as exported by a lookup."""

    column: str
    value: str
    source: str
    applied: bool
    refusal: str | None
    note: str


def as_report_rows(hint: VariantHint | CitationHint | OldAssemblyHint) -> list[AdvisoryRow]:
    """A hint's advisory alterations as plain dicts, for a JSON surface or a table.

    Deliberately not a `HintReport`: that type carries `csv_out`, and a lookup has no CSV to emit —
    it answers a question about a value, not about a row a caller handed over."""
    try:
        alterations = hint.alterations
    except AttributeError:
        return []
    return [
        {
            "column": alteration.column,
            "value": alteration.after,
            "source": alteration.source,
            "applied": alteration.applied,
            "refusal": alteration.refusal,
            "note": alteration.note,
        }
        for alteration in alterations
    ]
