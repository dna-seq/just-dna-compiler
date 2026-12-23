"""A client's exception type is part of its contract, and every one of them must honour it (RM97).

`@client-exception-contract`: **retry, then translate, both legs.** A caller writes
`except GnomadError` / `except CpicError` because that is what the client documents, and a client
that lets `httpx` types out has no contract at all — the handler was written for exactly the case it
cannot see.

The reason this file walks the clients rather than testing one of them is the shape of the defect it
was written for. `cpic.py` and `pharmvar.py` carried the repair *and* the narrative of why it was
needed (R2-13) for a whole release while `gnomad._post` and `eutils._get` kept the unrepaired shape:
`raise_for_status()` outside the `try`, `httpx.HTTPStatusError` in neither retry list, so a 5xx
escaped raw and unretried. Two live consequences — `enrich()` catches `GnomadError` under the comment
"a last-resort link must not sink the whole enrichment" and a 502 sank it anyway, and the
`check_rsids` call has no handler at all, so a dbSNP 5xx aborted a run with a traceback the CLI
cannot render. A per-client test would have passed on two clients and never been written for the
other two, which is how the gap lasted.

Both legs are exercised because the two escaped by different routes: the status leg was never
retried, and the transport leg *was* retried and then re-raised bare once `reraise=True` exhausted
the attempts.
"""

from __future__ import annotations

import ast
import importlib
import json
import pkgutil
import time
from collections.abc import Callable
from pathlib import Path

import duckdb
import httpx
import just_dna_enricher
import pytest
from just_dna_enricher import gwas, identifiers, literature, net, pgs
from just_dna_enricher.civic_api import CivicApiClient, CivicApiError, CivicApiRetired, CivicApiUnavailable
from just_dna_enricher.clingen_allele import ClingenAlleleClient
from just_dna_enricher.clinvar_gkm import ClinVarGkmClient, ClinVarGkmError, ClinVarGkmRetired
from just_dna_enricher.cpic import CpicClient, CpicError, CpicRetired
from just_dna_enricher.currency import ClinVarReleaseClient, ReleaseRetired, ReleaseUnavailable
from just_dna_enricher.ensembl import EnsemblResolver, EnsemblSettings
from just_dna_enricher.eutils import EutilsClient, EutilsError, EutilsRetired, EutilsSettings
from just_dna_enricher.gnomad import GnomadClient, GnomadError, GnomadRetired, GnomadSettings
from just_dna_enricher.grch37 import Grch37Client
from just_dna_enricher.gwas import GwasCatalogClient, GwasError, GwasRetired
from just_dna_enricher.identifiers import IdentifierRetired, IdentifierUnavailable, OntologyClient
from just_dna_enricher.ipd_imgt_hla_build import DEFAULT_PIN, IpdHlaClient, IpdHlaRetired, IpdHlaUnavailable
from just_dna_enricher.ld_pairs import LdClient, LdError, LdRetired
from just_dna_enricher.literature import (
    CrossrefClient,
    EuropePmcClient,
    FulltextUnavailable,
    LiteratureRetired,
    LiteratureUnavailable,
    PmcBiocClient,
    PmcIdConverterClient,
)
from just_dna_enricher.litvar import LitvarClient, LitvarError, LitvarRetired, LitvarUnavailable
from just_dna_enricher.net import PacingGate, could_not_ask_reason
from just_dna_enricher.pgs import PgsCatalogClient, PgsCatalogRetired, PgsCatalogUnavailable
from just_dna_enricher.pharmvar import PharmVarClient, PharmVarError, PharmVarRetired
from just_dna_enricher.remote import RemoteSnapshots, SnapshotRouteRetired, SnapshotRouteUnavailable
from just_dna_enricher.strchive import StrchiveError, load_strchive_catalogue
from tenacity import BaseRetrying, RetryCallState


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neutralize tenacity's backoff — the retry *count* is the contract here, not the wall-clock.

    Every case below exhausts a client's attempts on purpose, and the exponential jitter these
    clients are tuned with (gnomAD waits up to 30s) turned this file into two minutes of sleeping.
    `retry_attempts` deliberately offers no way to ask for *fewer* attempts (it is a floor, never a
    flat setting), so the wait is the right thing to remove and the persistence is not.
    """
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)


#: A gate that never sleeps, so a retrying test costs no wall-clock either.
def _instant_gate() -> PacingGate:
    return PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None)


def _serve(status: int) -> Callable[[httpx.Request], httpx.Response]:
    return lambda request: httpx.Response(status, json={"detail": "upstream is unwell"})


def _refuse(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection refused", request=request)


def _serve_html(request: httpx.Request) -> httpx.Response:
    """A 200 whose body is a maintenance page — the service answered, and what it said cannot be read."""
    return httpx.Response(
        200,
        text="<html><body>Scheduled maintenance</body></html>",
        headers={"content-type": "text/html"},
    )


def _ipd_imgt_hla(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = IpdHlaClient(transport=httpx.MockTransport(handler))
    return lambda: client.fetch(DEFAULT_PIN, "Allelelist.txt")


def _gnomad(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = GnomadClient(settings=GnomadSettings(), gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client._post("query { x }")


def _eutils(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = EutilsClient(settings=EutilsSettings(), gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client._get("esummary.fcgi", {"db": "snp", "id": "334"})


def _cpic(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    return lambda: client._get("allele", {"select": "*"})


def _cpic_row_count(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """`row_count` is listed as its own client here on purpose: it bypassed `_get` entirely, so it
    was the one method with no retry and no translation — and the one the snapshot builder uses to
    refuse a short read."""
    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    return lambda: client.row_count("allele")


def _currency(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM85's release probe. It *streams* rather than fetching a body, which is the reason it is here
    on its own line: `raise_for_status()` inside a `with client.stream(...)` block is a shape none of
    the others has, and getting it wrong leaks the status leg exactly as `gnomad._post` once did."""
    client = ClinVarReleaseClient(
        client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate()
    )
    return client.current_release


def _clinvar_gkm(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM305's manifest read. Transport and status legs arrive as `ClinVarGkmUnavailable`; a 200 that
    is not a manifest is the parent, `ClinVarGkmError`, which is why the parent is asserted here."""
    client = ClinVarGkmClient(
        client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate()
    )
    return client.parquet_manifest


def _ld_pairs(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM331's Ensembl pairwise LD. A 400 naming a variation is an ANSWER (`LdAnswer.unknown`), so it is
    not what these cases drive; a 404 means the endpoint moved, which is could-not-ask."""
    client = LdClient(client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate())
    return lambda: client.pairwise("rs4970836", "rs646776", "1000GENOMES:phase_3:EUR")


def _ontology(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """OLS4/HGNC. RM97 left this one behind, and the guard below is why nobody noticed (RM101)."""
    client = OntologyClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.trait("HP:0000118")


def _pgs(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """The PGS Catalog (RM163), and it is the counter-example to the 404 row below.

    OLS4 and HGNC answer 404 for "no such term", so `identifiers` reads one as an answer. This service
    says "no such score" with an **empty body on a 200**, so a 404 from it means the request went
    somewhere unexpected — and reading that as an absence would turn an infrastructure problem into a
    permanent negative about an author's accession.
    """
    client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate()
    )
    return lambda: client.score("PGS000001")


def _litvar(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM167. Its *absence* is a return value and every failure is an exception, which is why it is
    here rather than in the exempt set below: a 400 whose body opens `Variant not found` is the index
    answering, and there is a real error type for everything else."""
    client = LitvarClient(client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate())
    return lambda: client.autocomplete("rs1800562")


def _civic_api(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM160's CIViC GraphQL client. It POSTs rather than GETs, which is why it is on its own line:
    a `raise_for_status()` outside the `try` leaks identically either way, and no other client in
    this file exercises the POST leg against a mock transport."""
    client = CivicApiClient(client=httpx.Client(transport=httpx.MockTransport(handler)), gate=_instant_gate())
    return lambda: client.evidence_items(1955)


def _pharmvar(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = PharmVarClient(
        api_key="test-key",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
        gate=_instant_gate(),
    )
    return lambda: client._get("alleles", {"geneSymbol": "CYP2C9"})


def _gwas(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """The GWAS Catalog, joined to the roster by RM208 rather than exempted from it.

    It was exempt on the reasoning that `GwasError` is both the client's type and the pass's, so no
    caller could fall through a cross-module mismatch. True, and it answered the wrong question: the
    exhausted **transport** leg raised no `GwasError` at all. `_get` re-raised bare so tenacity could
    match the type and `reraise=True` then handed the raw `httpx.ConnectError` to a caller told to
    expect the tier's own — measured at three attempts, with the body's own docstring claiming "both
    legs are translated". An exemption argued from the type that *is* raised cannot see a leg that
    raises another one, which is why this row exists instead.
    """
    client = GwasCatalogClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.association_pages("rs1801133")


def _europepmc(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """Europe PMC's `lookup`, joined to the roster by RM230 rather than exempted from it.

    The class was exempt with a note reading "`EuropePmcClient.fulltext` is deliberately *not* a
    leak". That is true of `fulltext`, which catches httpx and returns `None` — the tri-state withhold
    — and it is not true of `lookup`, which called `_get` bare and then `.json()` on the result, so
    all three legs escaped as `httpx.HTTPStatusError`, `httpx.ConnectError` and
    `json.JSONDecodeError`. **An exemption is per class and that justification was per method**, so
    the note exempted a method nobody had looked at.

    `lookup` is the entry point tested rather than `fulltext`, because it is the one a pass calls:
    `enrich_literature` calls it inside a `try:` whose only companion is `finally:`.
    """
    client = EuropePmcClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.lookup(["11111111"])


def _remote(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    """RM430's snapshot holder, on its proxy leg with Hugging Face off, so every failure is the proxy's.

    One error type for every route by decision (`SnapshotRouteUnavailable`, could-not-ask): a status the
    registry lists (429, 503, 504, `lane_not_available`) and a transport failure would fall through to
    Hugging Face, which is off here, and any other status is could-not-ask on the proxy. A 410 is its
    `SnapshotRouteRetired`, under that type, as every client in this file names its 410.
    """
    holder = RemoteSnapshots(proxy_url="http://127.0.0.1:9", huggingface=False)
    holder._proxy = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: holder.lookup("clinvar", "clinvar", {"rsid": ["rs334"]})


#: `(label, builder, the error type this client's callers are told to catch)`.
CLIENTS = [
    ("ipd_imgt_hla_build", _ipd_imgt_hla, IpdHlaUnavailable),
    ("gnomad", _gnomad, GnomadError),
    # `LiteratureUnavailable` rather than its parent: the stronger assertion, and every failure of
    # this probe really is "the source could not be asked" (RM230).
    ("europepmc", _europepmc, LiteratureUnavailable),
    ("eutils", _eutils, EutilsError),
    ("cpic", _cpic, CpicError),
    ("cpic.row_count", _cpic_row_count, CpicError),
    ("pharmvar", _pharmvar, PharmVarError),
    # `IdentifierUnavailable` rather than its parent on purpose: it is strictly the stronger
    # assertion, since passing it also proves an `except IdentifierCheckError` still fires.
    ("identifiers", _ontology, IdentifierUnavailable),
    # `ReleaseUnavailable` rather than its parent, for the reason above it: it is the stronger
    # assertion, and every failure of this probe really is "the source could not be asked".
    ("currency", _currency, ReleaseUnavailable),
    # `PgsCatalogUnavailable` rather than its parent, for the reason above it. Every failure of this
    # client really is "the Catalog could not be asked": its own negative is a 200 with an empty
    # body, which never reaches an exception at all.
    ("pgs", _pgs, PgsCatalogUnavailable),
    # `LitvarUnavailable` rather than its parent, the same stronger assertion as the two above:
    # every transport and status leg of this client means the index could not be asked. `LitvarError`
    # is the parent and covers the *shape* failures — a 200 whose body is neither the JSON nor the
    # Python literal it should be, or a record with no `_id` — which this file does not drive and
    # `test_litvar.py` does. The two must not be confused: the JSON-decode leg was leaking untyped
    # until a review found it, and these three cases could not see it.
    ("litvar", _litvar, LitvarUnavailable),
    # `CivicApiUnavailable` rather than its parent, the same stronger assertion as the four above:
    # every transport and status leg of this client means CIViC could not be asked. `CivicApiError`
    # is the parent and covers the shape failures this file does not drive — a 200 that is not JSON,
    # a GraphQL `errors` block, a status outside the vocabulary — which `test_civic_citations.py`
    # does. Keeping them apart is the point: the service refusing a query and the service being
    # unreachable are cleared by different things.
    ("civic_api", _civic_api, CivicApiUnavailable),
    # `GwasError` is the whole vocabulary here — this client has no `*Unavailable` subclass, so the
    # parent is the exact assertion rather than a weakened one. `GwasNotFound` is the 404 arm, and
    # since v2 (RM354) only `follow` reads it as an answer; `GwasRetired` is the 410 arm.
    ("gwas", _gwas, GwasError),
    # The parent, because one leg this file drives (a 200 HTML page) is an answer the client cannot
    # read rather than an unreachable source; the transport and status legs are the
    # `ClinVarGkmUnavailable` subclass, asserted in `test_clinvar_gkm.py`.
    ("clinvar_gkm", _clinvar_gkm, ClinVarGkmError),
    # The parent, because two legs this file drives are not outages: a 404 means the path moved or the
    # species is wrong (a re-run repeats it), and a 200 HTML page is an answer that cannot be read. The
    # 5xx and transport legs are the `LdUnavailable` subclass, asserted in `test_ld_pairs.py`.
    ("ld_pairs", _ld_pairs, LdError),
    # Could-not-ask on every leg, one type for every route (RM430's decision D).
    ("remote", _remote, SnapshotRouteUnavailable),
]


def test_every_network_client_in_the_tier_is_covered() -> None:
    """Guard the premise: a new client must not be able to ship without joining this file.

    **This guard was itself the RM101 defect.** It read a hand-written tuple of eight modules, and
    `identifiers` was not one of them — so `OntologyClient` was invisible here for RM97's whole
    release while leaking a raw `httpx.HTTPStatusError` from both of its methods. A registry-iterating
    guard is only as complete as its registry (`@registry-completeness`), and a list of modules
    someone has to remember to extend is not a registry. It now walks the package.

    The criterion is the one this docstring always claimed: a class that owns an `httpx` transport.
    That is what separates a network client from `CpicSnapshotClient` / `PharmVarSnapshotClient`,
    which answer the same questions from a built snapshot and never open a socket — so they are absent
    by construction rather than by exemption, and no longer need naming below.
    """
    import importlib
    import inspect
    import pkgutil

    import just_dna_enricher

    discovered: set[str] = set()
    # `cli` and `enrich` are packages since RM260: their submodules hold the definitions each `__init__`
    # only re-exports, and `obj.__module__ == module.__name__` would skip every one of them there.
    for module_info in [
        *pkgutil.iter_modules(list(just_dna_enricher.__path__)),
        *pkgutil.iter_modules(list(importlib.import_module("just_dna_enricher.cli").__path__), prefix="cli."),
        *pkgutil.iter_modules(
            list(importlib.import_module("just_dna_enricher.enrich").__path__), prefix="enrich."
        ),
    ]:
        module = importlib.import_module(f"just_dna_enricher.{module_info.name}")
        for name, obj in vars(module).items():
            if not (inspect.isclass(obj) and obj.__module__ == module.__name__):
                continue
            source = inspect.getsource(obj)
            # Owning a transport is the criterion; the `Client` suffix is only the usual spelling.
            # `EnsemblResolver` constructs its own `httpx.Client` and was invisible here for as long
            # as the name was the test — the RM101 blind spot one more time, on the oldest client
            # in the tier.
            if not (name.endswith("Client") or "httpx.Client(" in source):
                continue
            if "httpx" not in source:
                continue  # a snapshot reader, not a network client
            discovered.add(f"{module_info.name}.{name}")

    covered = {label.split(".")[0] for label, _builder, _error in CLIENTS}

    #: Rows that cover **one class** in a module where the other classes are still exempt.
    #:
    #: The line above keys coverage on the *module*, which was fine while every client in a module
    #: shared a contract. `literature` broke that in RM230: `EuropePmcClient` joined the roster while
    #: `CrossrefClient` and `PmcIdConverterClient` stayed exempt, and a module-level `covered` cannot
    #: say so — it would silently mark all three as covered, which is the same blind spot as an
    #: exemption whose reason names one method (see `_europepmc`). So a per-class row is named here
    #: and subtracted explicitly.
    covered_classes = {"literature.EuropePmcClient"}
    #: Named rather than silently skipped, so each exemption is a decision a reader can dispute.
    exempt = {
        # **`literature.EuropePmcClient` came off this list in RM230, and how it survived on it is the
        # lesson.** The note above said `EuropePmcClient.fulltext` is not a leak, which is true — it
        # catches httpx and returns `None`, the tri-state withhold. But an exemption is per *class*
        # and the reason given was per *method*: `lookup`, on the same class, called `_get` bare and
        # then `.json()`, so all three legs escaped as `httpx.HTTPStatusError`,
        # `httpx.ConnectError` and `json.JSONDecodeError`. A justification that names one method
        # exempts every other method beside it. When adding a name here, say what the **class**
        # promises, or the next reader inherits a blind spot that reads as a decision.
        #
        # `CrossrefClient` promises a withhold, not an error: `exists` and `work` answer `None` (or a
        # `CrossrefWork` with `exists=None`) on every failure leg. Pinned in `WITHHOLDING_CLIENTS`
        # since RM262, which found the HTML leg answering `True` — `exists` read only the status.
        "literature.CrossrefClient",
        # The ID converter withholds an unreadable record by omitting its key (RM646).
        "literature.PmcIdConverterClient",
        # Raises nothing at all: every httpx path returns `None` or `[]`, which is the withhold. A
        # contract test asserting an error type would be asserting the wrong contract — the one in
        # `WITHHOLDING_CLIENTS` below asserts the right one.
        "grch37.Grch37Client",
        # The same contract as `grch37`, one tier older: `resolve_rsid` answers `(None, None)` for
        # could-not-ask on both legs and never raises. Pinned in `WITHHOLDING_CLIENTS` too.
        "ensembl.EnsemblResolver",
        # Same shape and the same reason (RM153). Every httpx path returns an `AlleleIdentity` whose
        # `outcome` carries the failure — `unchecked` for a transport error or a 5xx, `no_identity`
        # for a 404, which is the registry answering. There is no error type for a caller to catch
        # because a caller is never asked to: the three outcomes ARE the contract, and asserting an
        # exception here would pin the opposite of what this client promises.
        "clingen_allele.ClingenAlleleClient",
        # RM257. `fulltext` answers text or `None`, and every failure leg is the `None`: a 404, the
        # service's own 200 "no copy" body, a 5xx and a transport error alike. That one `None` for two
        # answers is RM258's open question, not this roster's; what is pinned below is that no leg
        # raises, since the pass calls it with no handler inside its fetch loop.
        "literature.PmcBiocClient",
    }
    uncovered = {
        name for name in discovered if name.split(".")[0] not in covered and name not in covered_classes
    }
    assert uncovered == exempt, sorted(uncovered.symmetric_difference(exempt))


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_server_error_surfaces_as_the_tiers_own_error(label, builder, error) -> None:
    """A persistent 5xx must arrive as this tier's error type, never as `httpx.HTTPStatusError`."""
    call = builder(_serve(503))
    with pytest.raises(error) as caught:
        call()
    assert not isinstance(caught.value, httpx.HTTPError), (
        f"{label} leaked an httpx exception through its own error type"
    )


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_an_exhausted_transport_failure_surfaces_as_the_tiers_own_error(label, builder, error) -> None:
    """The other leg, and the one that is easy to miss.

    A transport error is deliberately re-raised bare inside the retried half so the decorator can
    match it — which is correct, and means the translation has to happen in the *outer* method or the
    exception escapes raw the moment the attempts run out. `reraise=True` on every one of these
    clients makes that certain rather than unlikely.
    """
    call = builder(_refuse)
    with pytest.raises(error):
        call()


#: Clients for which a 404 is a real answer rather than a failure, with what it answers.
#:
#: This is a per-client fact and not a tier-wide one, which the RM101 pass found by adding a client
#: that disagreed. OLS4 and HGNC answer 404 for "no such term / no such symbol", and both callers
#: read it as `absent` — so raising there would convert an answered question into an unasked one,
#: the collapse this tier refuses everywhere else. Keeping the case in the table rather than dropping
#: the client from it means the *semantics* are asserted either way, and a client that silently
#: changed its mind about 404 fails one of these two tests.
#: `gwas` was in it until RM354 and left with the legacy API. That API was resource-shaped and 404'd
#: on a rare clinical variant, which was the Catalog saying *absent*. v2 is a search: it answers a
#: variant it holds nothing for with a 200 and zero elements, and the only 404 measured on it
#: (2026-11-04) was a path that does not exist — so a 404 there is could-not-ask, and reading it as
#: absent would write `not_found` for every variant the day the path moves.
FOUR_OH_FOUR_IS_AN_ANSWER = {"identifiers"}


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_client_error_is_not_swallowed_into_a_wrong_answer(label, builder, error) -> None:
    """A 404 is a failure, not an empty result — except where it is the source's way of saying absent.

    `row_count` is why this is here: before the repair a 5xx made it return `None`, which the
    snapshot builder reads as "CPIC does not report a count" — a wrong answer rather than an error,
    and the one failure mode a `pytest.raises` on the happy path would never surface.
    """
    call = builder(_serve(404))
    if label in FOUR_OH_FOUR_IS_AN_ANSWER:
        result = call()  # must not raise, and must not be mistaken for an error either
        assert result is not None
        return
    with pytest.raises(error):
        call()


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_200_that_is_not_json_surfaces_as_the_tiers_own_error(label, builder, error) -> None:
    """The third leg, and the one the two above could not see.

    A maintenance page served with a 200 passes `raise_for_status()` and fails at `.json()` — a
    `json.JSONDecodeError`, which is a `ValueError`. Three clients let that out raw for as long as
    this file drove only 5xx, transport failure and 404; and because `cli.py`'s `except ValueError`
    arm sits before its `except IdentifierUnavailable` one, the identifier run was filed as "a module
    whose rows will not load" and skipped the `unreachable` attestation on exactly the run it exists
    for. The service answered with something that cannot be read: could-not-ask, never absent.
    """
    if label in READS_NO_JSON:
        assert builder(_serve_html)() is None, f"{label} must withhold on a body it cannot read"
        return
    call = builder(_serve_html)
    with pytest.raises(Exception) as caught:
        call()
    raised = type(caught.value)
    assert raised.__module__.startswith("just_dna_enricher") and not isinstance(
        caught.value, (ValueError, httpx.HTTPError)
    ), f"{label} leaked {raised.__name__} past its own error type"
    # The tier's type or one of its own ancestors: `litvar` and `civic_api` raise the *parent* here
    # on purpose, since a body that cannot be read is a shape failure rather than unreachability,
    # and their `CLIENTS` rows say so.
    assert issubclass(error, raised), f"{label} raised {raised.__name__}, outside {error.__name__}'s family"


#: Every client's name for a 410 Gone — the source retiring the endpoint (RM354), each a subclass of
#: the client's could-not-ask type so every existing handler still catches it.
#:
#: The GWAS Catalog's legacy API began answering 410 on every path, and the client filed it as the
#: same `GwasError` an outage raises, so a source that MOVED read as one that was down. The class was
#: wider than that lane: no client named a 410, and six retried it — with every other 4xx — three or
#: four times first. Keyed on the `CLIENTS` labels and asserted equal to them below, so a new row
#: cannot join without naming its 410.
RETIRED_IS_NAMED = {
    "ipd_imgt_hla_build": IpdHlaRetired,
    "gnomad": GnomadRetired,
    "europepmc": LiteratureRetired,
    "eutils": EutilsRetired,
    "cpic": CpicRetired,
    "cpic.row_count": CpicRetired,
    "pharmvar": PharmVarRetired,
    "identifiers": IdentifierRetired,
    "currency": ReleaseRetired,
    "pgs": PgsCatalogRetired,
    "litvar": LitvarRetired,
    "ld_pairs": LdRetired,
    "civic_api": CivicApiRetired,
    "clinvar_gkm": ClinVarGkmRetired,
    "gwas": GwasRetired,
    # Under the one type every remote route raises (RM430), so a caller still writes one handler.
    "remote": SnapshotRouteRetired,
}

#: A permanent 4xx answers the same on every attempt. 400 and 404 are here beside 410 because the
#: six predicates that retried one retried all three.
PERMANENT_STATUSES = (400, 404, 410)

#: A (client, status) whose first request is asked once more as a **different** request, never the same
#: one re-sent. The GWAS Catalog's 400 to a page size above its ceiling is asked again with no `size`
#: (RM428): the server decides the ceiling and dropped it once in a week, and its 400 does not name it.
#: ClinVar-GKM asks its line index once when its Parquet manifest answers 404 (RM470).
#: The contract this file pins is that a permanent 4xx is never re-sent; a declared second request is
#: asserted to differ from the first, and to be the last.
ASKED_AGAIN_DIFFERENTLY = {("gwas", 400), ("clinvar_gkm", 404)}


def test_every_client_names_its_410() -> None:
    assert set(RETIRED_IS_NAMED) == {label for label, _builder, _error in CLIENTS}


@pytest.mark.parametrize("status", PERMANENT_STATUSES)
@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_permanent_4xx_is_asked_once(label, builder, error, status) -> None:
    """Never retried, in any client — whatever the status means to that client.

    A 404 is an answer to `identifiers` and a failure to the rest, and a 400 is LitVar's answered
    absence when its body says so; this test reads none of that, only how many times it was asked.
    """
    asked: list[str] = []

    def permanent(request: httpx.Request) -> httpx.Response:
        asked.append(str(request.url))
        return httpx.Response(status, text="This API is no longer available.")

    call = builder(permanent)
    try:
        call()
    except Exception as exc:  # noqa: BLE001 -- the outcome is pinned by the tests beside this one
        assert not isinstance(exc, httpx.HTTPError), f"{label} leaked {type(exc).__name__}"
    expected = 2 if (label, status) in ASKED_AGAIN_DIFFERENTLY else 1
    assert len(asked) == expected, f"{label} asked {len(asked)} times for a {status}"
    assert len(set(asked)) == len(asked), f"{label} re-sent the same request for a {status}: {asked}"


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_410_is_the_clients_named_retired_error(label, builder, error) -> None:
    """The named type arrives, inside the client's own family — never the plain could-not-ask."""

    def gone(request: httpx.Request) -> httpx.Response:
        return httpx.Response(410, text="This legacy API is no longer available. See the v2 guide.")

    with pytest.raises(error) as caught:
        builder(gone)()
    assert isinstance(caught.value, RETIRED_IS_NAMED[label]), type(caught.value).__name__
    assert issubclass(RETIRED_IS_NAMED[label], error)
    assert "410" in str(caught.value) and "v2 guide" in str(caught.value)


@pytest.mark.parametrize("label,builder,error", CLIENTS, ids=[c[0] for c in CLIENTS])
def test_a_handler_reads_a_410_as_retired_and_an_outage_as_unreachable(label, builder, error) -> None:
    """What a handler records is read off the exception it caught, never written as `unreachable` (RM361).

    Every `*Retired` error is its client's could-not-ask type, so the handler that records an outage
    caught a 410 too, and before RM361 wrote `unreachable` about a source that had moved.
    """

    def gone(request: httpx.Request) -> httpx.Response:
        return httpx.Response(410, text="This legacy API is no longer available.")

    for handler, reason in ((gone, "retired"), (_serve(503), "unreachable"), (_refuse, "unreachable")):
        with pytest.raises(error) as caught:
            builder(handler)()
        assert could_not_ask_reason(caught.value) == reason, f"{label}: {type(caught.value).__name__}"


def test_no_retry_policy_in_the_tier_retries_a_permanent_4xx() -> None:
    """The decorator half, over every `@retry` the package defines — walked, never listed.

    The behavioural test above covers the `CLIENTS` rows; this one covers the policies those rows do
    not reach (the withholding clients, the builders' download), by handing each policy's own `retry`
    predicate a synthetic `HTTPStatusError` and asking whether it would try again.
    """
    policies: dict[str, BaseRetrying] = {}
    for info in pkgutil.iter_modules(just_dna_enricher.__path__):
        module = importlib.import_module(f"just_dna_enricher.{info.name}")
        here = module.__name__
        owners = [v for v in vars(module).values() if getattr(v, "__module__", None) == here]
        owners += [
            m
            for v in vars(module).values()
            if isinstance(v, type) and getattr(v, "__module__", None) == here
            for m in vars(v).values()
            if getattr(m, "__module__", None) == here
        ]
        for owner in owners:
            policy = getattr(owner, "retry", None)
            if isinstance(policy, BaseRetrying):
                policies[f"{info.name}.{getattr(owner, '__qualname__', owner)}"] = policy
    assert policies, "the walk found no retry policy at all"

    request = httpx.Request("GET", "https://example.test/x")
    retried = []
    for name, policy in sorted(policies.items()):
        for status in PERMANENT_STATUSES:
            exc = httpx.HTTPStatusError(
                "x", request=request, response=httpx.Response(status, request=request)
            )
            state = RetryCallState(retry_object=policy, fn=None, args=(), kwargs={})
            state.set_exception((type(exc), exc, None))
            if policy.retry(state):
                retried.append(f"{name}:{status}")
    assert retried == []


#: Clients whose answer is not a JSON body at all — `cpic.row_count` reads a `Content-Range` header
#: and `currency` a gzip prefix — so an unreadable body there is the documented `None` withhold ("the
#: source answered and what it said carries no label"), never a decode error to translate.
READS_NO_JSON = {"cpic.row_count", "currency"}


def _grch37(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = Grch37Client(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.variants_at("6", 26093141)


def _ensembl(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    resolver = EnsemblResolver(settings=EnsemblSettings())
    resolver._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: resolver.resolve_rsid("rs334")


def _pmc_bioc(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = PmcBiocClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.fulltext("PMC6463297")


def _pmc_converter(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = PmcIdConverterClient(
        gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return lambda: client.resolve(["PMC6463297"])


def _clingen(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = ClingenAlleleClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    return lambda: client.resolve("CA113795").outcome


def _crossref(handler: Callable[[httpx.Request], httpx.Response]) -> Callable[[], object]:
    client = CrossrefClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return lambda: client.exists("10.1038/ng826")


#: `(label, builder, the value that means could-not-ask)`: the clients whose contract is a withhold
#: rather than an exception. They are exempt from `CLIENTS` for the right reason, and that exemption
#: is what let the non-JSON leg leak from both — a raw `JSONDecodeError` out of a method whose whole
#: contract is three-valued. Asserted here as the *value*, so the exemption above is a decision this
#: table holds to rather than a gap.
WITHHOLDING_CLIENTS = [
    ("grch37", _grch37, None),
    ("ensembl", _ensembl, (None, None)),
    ("pmc_bioc", _pmc_bioc, None),
    ("pmc_converter", _pmc_converter, {}),
    ("clingen_allele", _clingen, "unchecked"),
    ("crossref", _crossref, None),
]


@pytest.mark.parametrize(
    "label,builder,withheld", WITHHOLDING_CLIENTS, ids=[c[0] for c in WITHHOLDING_CLIENTS]
)
@pytest.mark.parametrize("handler", [_serve(503), _refuse, _serve_html], ids=["5xx", "transport", "html"])
def test_a_withholding_client_withholds_on_every_failed_leg(label, builder, withheld, handler) -> None:
    """Every failure leg — status, transport, unreadable body — is the same withheld value, and none
    of them is an exception. `ensembl` is the sharper case: with Ensembl answering HTML the resolver
    used to raise, and `enrich` wraps the call in a `try/finally` with no `except`, so the whole run
    aborted mid-loop."""
    assert builder(handler)() == withheld


type _Handler = Callable[[httpx.Request], httpx.Response]
type _Builder = Callable[[_Handler], Callable[[], object]]

# Recorded wire shapes with one container swapped, including the non-JSON readers. PharmVar
# accepts either a single gene or a list of records, so the swap is inside its list.
_WRONG_SHAPES = {
    "ipd_imgt_hla_build": b"{}",
    "gnomad": b"[]",
    "europepmc": b'{"resultList":{"result":[[]]}}',
    "eutils": b"[]",
    "cpic": b"{}",
    "cpic.row_count": b"{}",
    "pharmvar": b"[[]]",
    "identifiers": b'{"_embedded":{"terms":[[]]}}',
    "currency": b"{}",
    "pgs": b"[]",
    "litvar": b"{}",
    "civic_api": b'{"data":{"evidenceItems":{"nodes":{"id":1955}}}}',
    "gwas": b'{"_embedded":{"associations":{}}}',
    "clinvar_gkm": b"[]",
    "ld_pairs": b"{}",
    "remote": b"[]",
    "grch37": b"{}",
    "ensembl": b'{"mappings":[[]]}',
    "pmc_bioc": b"{}",
    "pmc_converter": b'{"records":[[]]}',
    "clingen_allele": b'{"genomicAlleles":[[]]}',
    "crossref": b'{"message":{"author":{"family":"Enattah"}}}',
}


def test_every_client_has_a_wrong_shape_reply() -> None:
    assert set(_WRONG_SHAPES) == {row[0] for row in [*CLIENTS, *WITHHOLDING_CLIENTS]}


def _once(body: bytes, calls: list[httpx.Request]) -> _Handler:
    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, content=body, headers={"Content-Type": "application/json"})

    return respond


def _cpic_alleles(handler: _Handler) -> Callable[[], object]:
    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    return lambda: client.alleles_for_gene("CYP2C19")


def _pharmvar_alleles(handler: _Handler) -> Callable[[], object]:
    client = PharmVarClient(
        api_key="test-key", gate=_instant_gate(), client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return lambda: client.alleles_for_gene("CYP2C19")


def _doi_record(handler: _Handler) -> Callable[[], object]:
    client = EuropePmcClient(
        gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return lambda: client.record_for_doi("10.1101/2025.11.27.690701")


def _preprint(handler: _Handler) -> Callable[[], object]:
    client = EuropePmcClient(
        gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return lambda: client.fetch_preprint_fulltext("PPR1129025")


def _bioc_article(handler: _Handler) -> Callable[[], object]:
    client = PmcBiocClient(gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(handler)))
    return lambda: client.fetch_fulltext("PMC6463297")


def _hub_listing(handler: _Handler) -> Callable[[], object]:
    def read() -> object:
        with (
            RemoteSnapshots(proxy_url="", hf_base_url="http://127.0.0.1:9") as holder,
            duckdb.connect() as connection,
        ):
            holder._hub.close()
            holder._hub = httpx.Client(transport=httpx.MockTransport(handler))
            return holder._read_pin("clinvar", "clinvar", connection)

    return read


# Same contract at deeper parse sites. Each extra case also pins the offending node in the cause.
_NESTED_REPLIES = [
    ("cpic.alleles", _cpic_alleles, CpicError, b"[[]]", "CPIC row"),
    (
        "cpic.function",
        _cpic_alleles,
        CpicError,
        b'[{"genesymbol":"CYP2C19","name":"*2","clinicalfunctionalstatus":[]}]',
        "clinicalfunctionalstatus",
    ),
    ("cpic.missing_name", _cpic_alleles, CpicError, b'[{"genesymbol":"CYP2C19"}]', "name"),
    ("cpic.phenotypes", _cpic, CpicError, b'[{"phenotypes":[]}]', "phenotypes"),
    ("cpic.location", _cpic, CpicError, b'[{"sequence_location":[]}]', "sequence_location"),
    ("pharmvar.alleles", _pharmvar_alleles, PharmVarError, b'{"alleles":[[]]}', "allele"),
    ("pharmvar.variants", _pharmvar_alleles, PharmVarError, b'{"alleles":[{"variants":[[]]}]}', "variant"),
    (
        "pharmvar.collections",
        _pharmvar_alleles,
        PharmVarError,
        b'[{"variants":[{"referenceCollections":{}}]}]',
        "referenceCollections",
    ),
    (
        "europepmc.doi",
        _doi_record,
        LiteratureUnavailable,
        b'{"resultList":{"result":[{"doi":"10.1101/2025.11.27.690701","fullTextIdList":[1]}]}}',
        "fullTextIdList",
    ),
    (
        "europepmc.ids",
        _doi_record,
        LiteratureUnavailable,
        b'{"resultList":{"result":[{"doi":"10.1101/2025.11.27.690701","source":"PPR","fullTextIdList":{"fullTextId":42}}]}}',
        "fullTextId",
    ),
    ("europepmc.files", _preprint, FulltextUnavailable, b'{"files":42}', "files"),
    ("europepmc.file", _preprint, FulltextUnavailable, b'{"files":[[]]}', "file"),
    ("pmc_bioc.documents", _bioc_article, FulltextUnavailable, b'[{"documents":[[]]}]', "document"),
    (
        "pmc_bioc.infons",
        _bioc_article,
        FulltextUnavailable,
        b'{"documents":[{"passages":[{"infons":[]}]}]}',
        "infons",
    ),
    (
        "pmc_bioc.text",
        _bioc_article,
        FulltextUnavailable,
        b'{"documents":[{"passages":[{"text":["Abstract"]}]}]}',
        "text",
    ),
    (
        "remote.filename",
        _hub_listing,
        SnapshotRouteUnavailable,
        b'{"sha":"main","siblings":[{"rfilename":[]}]}',
        "filename",
    ),
    ("remote.hub", _hub_listing, SnapshotRouteUnavailable, b'{"sha":"main","siblings":[[]]}', "sibling"),
]

_WRONG_SHAPE_CLIENTS = [
    *((label, builder, error, _WRONG_SHAPES[label], None) for label, builder, error in CLIENTS),
    *_NESTED_REPLIES,
]


@pytest.mark.parametrize(
    "label,builder,error,body,node", _WRONG_SHAPE_CLIENTS, ids=[c[0] for c in _WRONG_SHAPE_CLIENTS]
)
def test_wrong_shape_matches_the_unreadable_body(
    label: str, builder: _Builder, error: type[Exception], body: bytes, node: str | None
) -> None:
    calls: list[httpx.Request] = []
    call = builder(_once(body, calls))
    if label in READS_NO_JSON:
        assert call() is None
    else:
        with pytest.raises(Exception) as html:
            builder(_serve_html)()
        expected = type(html.value)
        assert issubclass(error, expected) and not issubclass(expected, TypeError)
        with pytest.raises(expected) as caught:
            call()
        assert type(caught.value) is expected
        if node is not None:
            _check_shape_cause(caught.value, node)
    assert len(calls) == 1


def _agency(handler: _Handler) -> Callable[[], object]:
    client = CrossrefClient(
        gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    return lambda: client._registered_elsewhere("10.5281/zenodo.3360392").exists


_WITHHELD_REPLIES = [
    *((label, builder, withheld, _WRONG_SHAPES[label]) for label, builder, withheld in WITHHOLDING_CLIENTS),
    ("pmc_bioc.passages", _pmc_bioc, None, b'{"documents":[{"passages":[[]]}]}'),
    ("grch37.feature", _grch37, None, b"[[]]"),
    (
        "grch37.alleles",
        _grch37,
        None,
        b'[{"id":"rs334","assembly_name":"GRCh37","source":"dbSNP","alleles":{}}]',
    ),
    ("clingen.dbsnp", _clingen, "unchecked", b'{"externalRecords":{"dbSNP":[[]]}}'),
    (
        "clingen.coordinates",
        _clingen,
        "unchecked",
        b'{"genomicAlleles":[{"referenceGenome":"GRCh38","coordinates":[[]]}]}',
    ),
    ("pmc_converter.records", _pmc_converter, {}, b'{"records":42}'),
    ("crossref.agency", _agency, None, b'{"message":{"agency":[]}}'),
]


@pytest.mark.parametrize(
    "label,builder,withheld,body", _WITHHELD_REPLIES, ids=[c[0] for c in _WITHHELD_REPLIES]
)
def test_wrong_shape_withholds_without_retry(
    label: str, builder: _Builder, withheld: object, body: bytes, caplog: pytest.LogCaptureFixture
) -> None:
    calls: list[httpx.Request] = []
    assert builder(_once(body, calls))() == withheld
    assert len(calls) == 1
    if label.startswith("grch37"):
        assert "returned unreadable JSON" in caplog.text
    if label == "pmc_converter.records":
        assert "Unreadable PMC id converter reply" in caplog.text


def _check_shape_cause(error: Exception, message: str) -> None:
    cause = error.__cause__
    assert isinstance(cause, TypeError) and type(cause) is net.UnexpectedJsonShape
    assert message in str(cause) and str(cause) in str(error)


@pytest.mark.parametrize(
    "body,method,expected",
    [
        (b'{"data":{"v0":["not","an","object"]}}', "resolve", "Expected a variant, received list"),
        (b'{"data":[]}', "resolve", "gnomAD data"),
        (b'{"errors":[[]]}', "resolve", "a GraphQL error"),
        (b'{"data":{"v0":{"joint":{"an":[]}}}}', "frequency", "an allele count"),
        (b'{"data":{"v0":{"joint":{"faf95":[]}}}}', "frequency", "frequency bounds"),
        (b'{"data":{"v0":{"vrs":[]}}}', "frequency", "a VRS record"),
        (b'{"data":{"v0":{"gnomad_constraint":{"flags":{}}}}}', "gene", "constraint flags"),
        (b'{"data":{"v0":[]}}', "resolve", "Expected a variant, received list"),
        (b'{"data":{"v0":{"variant_id":["rs429358"]}}}', "resolve", "a variant identifier, found list"),
        (b'{"data":{"v0":{"rsids":{}}}}', "frequency", "an rsID list, received dict"),
        (b'{"data":{"v0":{"joint":{"populations":[[]]}}}}', "frequency", "population counts, found list"),
        (b'{"data":{"v0":{"gnomad_constraint":[{}]}}}', "gene", "a constraint record, received list"),
    ],
)
def test_wrong_shape_inside_gnomad(body: bytes, method: str, expected: str) -> None:
    calls: list[httpx.Request] = []
    client = GnomadClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(_once(body, calls)))
    with pytest.raises(GnomadError) as caught:
        if method == "resolve":
            client.resolve_rsids(["rs429358"])
        elif method == "frequency":
            client.fetch_frequencies(["11-5227002-T-A"])
        else:
            client.fetch_gene_constraint(["BRCA1"])
    _check_shape_cause(caught.value, expected)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "method,body,error,expected",
    [
        ("esummary", b'{"result":{"uids":["334"],"334":[]}}', EutilsError, "summary"),
        ("pmids", b'{"pmids":{"id":15654913}}', LitvarError, "a PMID list"),
        ("node", b'{"clingen_ids":{"id":"CA113795"}}', LitvarError, "an id list"),
        ("gene", b'{"response":{"docs":[[]]}}', IdentifierUnavailable, "HGNC"),
        ("release", b'{"latest_release":{"date":[]}}', PgsCatalogUnavailable, "date"),
        ("release", b'{"latest_release":[]}', PgsCatalogUnavailable, "latest_release"),
    ],
)
def test_wrong_shape_after_the_request(
    method: str, body: bytes, error: type[Exception], expected: str
) -> None:
    calls: list[httpx.Request] = []
    http = httpx.Client(transport=httpx.MockTransport(_once(body, calls)))
    gate = _instant_gate()
    with pytest.raises(error) as caught:
        if method == "esummary":
            ncbi = EutilsClient(settings=EutilsSettings(), gate=gate)
            ncbi._client = http
            ncbi.esummary("snp", ["334"])
        elif method == "gene":
            ontology = OntologyClient(gate=gate)
            ontology._client = http
            ontology.gene("BRCA1")
        elif method == "release":
            PgsCatalogClient(client=http, gate=gate).release()
        else:
            index = LitvarClient(client=http, gate=gate)
            if method == "pmids":
                index.pmids("litvar@rs1800562##")
            else:
                index.node("litvar@rs1800562##")
    _check_shape_cause(caught.value, expected)
    assert len(calls) == 1


@pytest.mark.parametrize("field", ["gene", "id", "disease", "locus_structure"])
def test_wrong_shape_in_strchive_catalogue(tmp_path: Path, field: str) -> None:
    source = Path(__file__).resolve().parents[2] / "assets" / "strchive_loci_slice.json"
    record = json.loads(source.read_text())[0]
    record[field] = {"bad": record[field]}
    catalogue = tmp_path / source.name
    catalogue.write_text(json.dumps([record]))
    with pytest.raises(StrchiveError) as caught:
        load_strchive_catalogue(catalogue)
    _check_shape_cause(caught.value, "dict")


def test_wrong_shape_in_a_search_hit_is_not_another_retry() -> None:
    calls: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if b"variant_search" in request.content:
            return httpx.Response(200, json={"data": {"v0": [[]]}})
        return httpx.Response(200, json={"errors": [{"message": "Multiple variants found"}]})

    client = GnomadClient(gate=_instant_gate())
    client._client = httpx.Client(transport=httpx.MockTransport(answer))
    with pytest.raises(GnomadError) as caught:
        client.resolve_rsids(["rs334"])
    _check_shape_cause(caught.value, "search hit")
    assert len(calls) == 2 and calls[0].content != calls[1].content


def test_converter_keeps_valid_records_on_both_sides_of_an_unreadable_one(
    caplog: pytest.LogCaptureFixture,
) -> None:
    calls: list[httpx.Request] = []
    body = b'{"records":[{"requested-id":"PMC3110566","pmid":21551363},[],{"requested-id":"PMC9999999999","status":"error"}]}'
    client = PmcIdConverterClient(
        gate=_instant_gate(), _client=httpx.Client(transport=httpx.MockTransport(_once(body, calls)))
    )
    records = client.resolve(["PMC3110566", "PMC6463297", "PMC9999999999"])
    assert "Unreadable PMC id converter record" in caplog.text
    assert "PMC6463297" not in records
    assert records["PMC3110566"].pmid == "21551363"
    assert not records["PMC9999999999"].in_pmc
    assert len(calls) == 1


def test_wrong_shape_in_a_batch_withholds_only_that_record() -> None:
    calls: list[httpx.Request] = []
    resolver = EnsemblResolver(settings=EnsemblSettings(batch_size=2))
    body = b'{"rs334":{"mappings":{}},"rs429358":{"mappings":[]}}'
    resolver._client = httpx.Client(transport=httpx.MockTransport(_once(body, calls)))
    assert dict(resolver.resolve_rsids_batched(["rs334", "rs429358"])) == {
        "rs334": (None, None),
        "rs429358": ([], "ensembl-rest"),
    }
    assert len(calls) == 1


# A handler belongs to a parse site, not to an entire module. Include the parsers of
# the records returned by clients (for instance the GWAS ancestry link and PGS scores).
_SHAPE_SITES = {
    "CpicError": {"cpic.CpicClient._get"},
    "SnapshotRouteUnavailable": {"remote.RemoteSnapshots._read_pin"},
    "FulltextUnavailable": {
        "literature.EuropePmcClient._preprint_article",
        "literature.PmcBiocClient.fetch_fulltext",
    },
    "CivicApiError": {"civic_api.CivicApiClient._fetch_all"},
    "EutilsError": {"eutils.EutilsClient._get", "eutils.EutilsClient.esummary_answers.summary_record"},
    "GnomadError": {
        "gnomad.GnomadClient._post",
        "gnomad.GnomadClient.resolve_rsids",
        "gnomad.GnomadClient.fetch_frequencies",
        "gnomad.GnomadClient.fetch_gene_constraint",
    },
    "GwasError": {
        "gwas.GwasCatalogClient._get",
        "gwas.GwasCatalogClient.association_pages",
        "gwas._first_link",
        "gwas._ancestry",
        "gwas._trait_facts",
        "gwas._build_row",
    },
    "IdentifierUnavailable": {"identifiers.OntologyClient.trait", "identifiers.OntologyClient.gene"},
    "LiteratureUnavailable": {
        "literature._search_hits",
        "literature._identifiers",
        "literature.EuropePmcClient.record_for_doi",
    },
    "LitvarError": {"litvar.LitvarClient.pmids", "litvar._node_ids"},
    "PgsCatalogUnavailable": {
        "pgs.parse_release",
        "pgs.score_ancestries",
        "pgs.score_cohort_names",
        "identifiers.classify_pgs_accession",
    },
    "PharmVarError": {
        "pharmvar.PharmVarClient._get",
        "pharmvar.parse_allele",
        "pharmvar.parse_genomic_variant",
    },
    "StrchiveError": {"strchive.parse_locus"},
    "return (None, None)": {"ensembl.EnsemblResolver._record_answer"},
    "return CrossrefWork(exists=None)": {
        "literature.CrossrefClient.work",
        "literature.CrossrefClient._registered_elsewhere",
    },
    "return None": {"grch37.Grch37Client.variants_at"},
    "continue": {"literature.PmcIdConverterClient.resolve"},
    "result = AlleleIdentity(caid=caid, outcome='unchecked')": {"clingen_allele.ClingenAlleleClient.resolve"},
}


def _shape_handlers(module: str, tree: ast.Module) -> set[tuple[str, str]]:
    names = {"UnexpectedJsonShape"}
    names.update(
        alias.asname
        for alias in ast.walk(tree)
        if isinstance(alias, ast.alias) and alias.name == "UnexpectedJsonShape" and alias.asname
    )
    found: set[tuple[str, str]] = set()

    def visit(node: ast.AST, owner: str) -> None:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            owner = f"{owner}.{node.name}"
        if isinstance(node, (ast.Try, ast.TryStar)):
            shadowed = False
            for handler in node.handlers:
                caught = (
                    {
                        part.id if isinstance(part, ast.Name) else part.attr
                        for part in ast.walk(handler.type)
                        if isinstance(part, (ast.Name, ast.Attribute))
                    }
                    if handler.type
                    else {"BaseException"}
                )
                shadowed |= bool(caught & {"TypeError", "Exception", "BaseException"})
                if caught & names:
                    assert not shadowed, f"{owner} catches the parent before or alongside the shape error"
                    last = handler.body[-1]
                    if isinstance(last, ast.Raise) and isinstance(last.exc, ast.Call):
                        assert isinstance(last.cause, ast.Name) and last.cause.id == handler.name, owner
                        outcome = ast.unparse(last.exc.func)
                    else:
                        outcome = ast.unparse(last)
                    found.add((owner, outcome))
        for child in ast.iter_child_nodes(node):
            visit(child, owner)

    visit(tree, module)
    return found


def test_only_client_parsers_translate_wrong_shapes() -> None:
    root = Path(__file__).resolve().parents[2]
    found: set[tuple[str, str]] = set()
    for path in root.glob("*/src/**/*.py"):
        source = path.read_text()
        if "UnexpectedJsonShape" in source:
            module = ".".join(path.relative_to(root).with_suffix("").parts[2:])
            module = module.removeprefix("just_dna_enricher.")
            found.update(_shape_handlers(module, ast.parse(source)))
    assert found == {(site, outcome) for outcome, sites in _SHAPE_SITES.items() for site in sites}


def test_shape_handler_walk_sees_a_swallow_and_a_shadowed_translation() -> None:
    swallow = "try: parse()\nexcept (ValueError, net.UnexpectedJsonShape): pass"
    assert _shape_handlers("other", ast.parse(swallow)) == {("other", "pass")}
    shadow = (
        "from just_dna_enricher.net import UnexpectedJsonShape as Shape\n"
        "try: parse()\nexcept TypeError: pass\nexcept Shape as exc: raise GnomadError() from exc"
    )
    with pytest.raises(AssertionError, match="catches the parent"):
        _shape_handlers("gnomad", ast.parse(shadow))


@pytest.mark.parametrize(
    "parse,error,node",
    [
        (lambda: gwas._first_link({"_links": {"next": []}}, "next"), GwasError, "next"),
        (lambda: gwas._ancestry({"_embedded": {"ancestries": {}}}), GwasError, "ancestries"),
        (lambda: gwas._trait_facts({"efo_traits": {}}), GwasError, "efo_traits"),
        (lambda: literature._identifiers({"articleids": [[]]}), LiteratureUnavailable, "article identifier"),
        (
            lambda: pgs.score_ancestries({"ancestry_distribution": []}),
            PgsCatalogUnavailable,
            "ancestry_distribution",
        ),
        (
            lambda: pgs.score_cohort_names({"samples_training": [{"cohorts": {}}]}),
            PgsCatalogUnavailable,
            "cohorts",
        ),
        (
            lambda: identifiers.classify_pgs_accession("PGS000001", {"trait_efo": {}}),
            PgsCatalogUnavailable,
            "trait_efo",
        ),
    ],
)
def test_wrong_shape_in_records_parsed_after_fetch(
    parse: Callable[[], object], error: type[Exception], node: str
) -> None:
    with pytest.raises(error) as caught:
        parse()
    _check_shape_cause(caught.value, node)


@pytest.mark.parametrize("field", ["source", "molecularProfile", "id"])
def test_wrong_shape_in_recorded_civic_item(field: str) -> None:
    source = Path(__file__).resolve().parents[2] / "assets" / "civic_api_slice" / "evidence_1955.json"
    payload = json.loads(source.read_text())
    payload["data"]["evidenceItems"]["nodes"][0][field] = []
    calls: list[httpx.Request] = []
    with pytest.raises(CivicApiError) as caught:
        _civic_api(_once(json.dumps(payload).encode(), calls))()
    _check_shape_cause(caught.value, "list")
    assert len(calls) == 1


@pytest.mark.parametrize(
    "compare,field",
    [
        (
            lambda: identifiers._compare_ancestry("PGS000001", ["EUR"], {"ancestry_distribution": []}),
            "ancestry_distribution",
        ),
        (
            lambda: identifiers._compare_cohort("PGS000001", "FIN", {"samples_training": {}}),
            "samples_training",
        ),
    ],
)
def test_wrong_shape_withholds_the_pgs_comparison(
    compare: Callable[[], tuple[object, str | None]], field: str
) -> None:
    drift, reason = compare()
    assert drift is None and reason is not None and field in reason
