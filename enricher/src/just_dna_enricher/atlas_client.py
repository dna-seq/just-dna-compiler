"""The AlphaGenome Atlas client — precomputed variant scores over gRPC, on two packages (RM192).

**The `[atlas]` extra, not core.** `uv add alphagenome` costs **550 MB and 47 packages** against a tier
whose entire runtime list is httpx/tenacity/huggingface-hub, and six of the twenty dependencies that
wheel declares are never imported on any scoring path. The `.proto` sources are Apache-2.0, so
`grpcio` + `protobuf` reach every Atlas RPC — **19 MB** (`pyproject.toml` carries the measurement;
22 MB was the grpcio release current at the design round), with score payloads decoding through
`struct.unpack` from the standard library. Measured in
[ALPHAGENOME_ATLAS.md § 6.2](../../../docs/probes/ALPHAGENOME_ATLAS.md), and pinned by
`test_imports_stay_within_the_declared_floor` rather than left as a claim in prose.

The bindings are **generated, not committed**, and neither are the sources they come from:
`just-dna-enricher atlas generate` fetches the `.proto` files from `google-deepmind/alphagenome` at
the commit and per-file sha256 `atlas_protos.py` pins, then builds them into a git-ignored
`generated/` package. So this module's import is guarded, and a checkout that has not run the
generator gets a message naming the command instead of a traceback from protobuf. The repository
carries the pin and the distribution carries the files — `hatch_build.py` runs the same fetch at
wheel-build time, which is what made an installed wheel work at all. That is RM196, and
`docs/vendor/alphagenome_protos/README.md` is where the vendored copy used to be.

Three house rules shape the code rather than the wire format:

* **A client leaking its transport library's exception has no contract** (`@client-exception-contract`).
  Every `grpc.RpcError` is translated at the boundary into an `AtlasError` subclass, and the
  distinction that matters is *which kind of no*: a transport failure is retryable, a refusal is
  not, and "this variant is not in the precomputed set" is neither — it is an answer.
* **The house algebra is three-valued** and `None` is never `False`. An indel is not scored zero,
  it is not scored at all, and `score_variant` says so by raising rather than returning a number.
* **A verdict function with several arms owes a reason function with the same arms**
  (`@answered-is-not-absent`), which is why every refusal carries the server's own words.

**One retry layer, and it is ours** (RM280). The vendored `grpc_service_config.json` asks grpc to
retry, and grpc 1.83.1 caps service-config retries at five attempts, which is what upstream already
asks for — so `JUST_DNA_HTTP_RETRY_ATTEMPTS` could not raise it, and a `tenacity` layer stacked on
top would have multiplied attempts (5 x N) rather than set a floor. The channel therefore gets
grpc's retry switched off (`channel_options`), and `AtlasClient._call` retries with upstream's own
budget and backoff under `net.attempt_floor`, like every other client in this tier
(`@retry-attempt-floor`). What it retries is **derived from `_translate`**: exactly the statuses
that become `AtlasUnavailable`, so `INTERNAL`, which the contract always called retryable and
upstream's config never retried, is now asked again.

**A gate, and its interval is zero because the service measured none** (RM307). The Atlas publishes
no rate budget, so it was measured on 2026-09-29 with the stub called directly (no retry layer to
hide a throttle): 479 sequential calls in 90 s (5.3/s), then 1,493 calls from four threads in 70 s
(21/s, about 1,270 a minute) came back `OK`, with no `RESOURCE_EXHAUSTED` anywhere. What did move
was concurrency: sixteen threads on one channel got *less* through (16.7/s) and 32 of 1,600 calls sat
until the 30 s deadline. So `ATLAS_REQUEST_INTERVAL` is `0.0`, stated rather than defaulted, and the
gate is still there for the two things a gate does besides waiting: it counts `spent`, one per
attempt, so a host metering egress sees Atlas calls like every other upstream's (S95), and a host
running several clients can inject one shared `gate=` with whatever interval it wants.

`ListDenseVariantScores` **is** here — `score_interval` — and the reason it took a second attempt is
recorded in `_interval`: the blocker was `Interval.strand` having no zero member, not the
`x-goog-fieldmask` header or 32 bp chunking that this docstring blamed for a day.
"""

import json
import math
import struct
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict, overload, runtime_checkable

import grpc
from tenacity import retry, retry_if_exception, wait_random_exponential

from just_dna_enricher.atlas_protos import OUT_DIR, SERVICE_CONFIG_NAME
from just_dna_enricher.net import EndpointRetired, PacingGate, _log_give_up, _log_retry, attempt_floor

# The one guarded module-level import the house rules allow, and the reason it is guarded is that
# the bindings are a build product rather than source: `generated/` is git-ignored, so a fresh
# checkout has none until the generator runs. Re-raised with the command to run, because
# `ModuleNotFoundError: just_dna_enricher.generated…` names a package nobody wrote and sends the
# reader looking for a typo.
try:
    from just_dna_enricher.generated._alphagenome_atlas_protos import (
        atlas_service_pb2,
        atlas_service_pb2_grpc,
        dna_model_pb2,
    )
except ImportError as _exc:  # pragma: no cover - exercised by a subprocess test, not in-process
    raise ImportError(
        "the Atlas gRPC bindings have not been generated. Run `just-dna-enricher atlas generate` "
        "from a checkout of just-dna-format (it needs grpcio-tools, which is in the [dev] group). "
        "An installed package carries no docs/vendor tree and cannot generate them — RM196."
    ) from _exc

#: The service. Named here rather than inline so a test can point at a fake.
DEFAULT_ADDRESS = "dns:///gdmscience.googleapis.com:443"

#: Retry/backoff policy, taken verbatim from upstream. It sits **beside the generated bindings**
#: rather than in `docs/vendor/`, because the channel reads it at connect time and a runtime that
#: has the bindings must have the policy too — one directory the client needs, not two. The
#: generator copies it there.
SERVICE_CONFIG_PATH = OUT_DIR / SERVICE_CONFIG_NAME


class _RetryPolicy(TypedDict):
    maxAttempts: int
    initialBackoff: str
    maxBackoff: str
    backoffMultiplier: float
    retryableStatusCodes: list[str]


class _MethodConfig(TypedDict, total=False):
    name: list[dict[str, str]]
    timeout: str
    retryPolicy: _RetryPolicy


class _ServiceConfig(TypedDict):
    methodConfig: list[_MethodConfig]


#: The vendored config, parsed once. Present whenever the bindings are: the generator writes both.
#: Read at import since RM280 (it was read at `connect` before), so a tree holding bindings without
#: it raises `ImportError` like the missing bindings above: every module-scope importer degrades on
#: that type (RM247), and a bare `FileNotFoundError` would take the whole CLI down with it.
try:
    _SERVICE_CONFIG: _ServiceConfig = json.loads(SERVICE_CONFIG_PATH.read_text())
except FileNotFoundError as _exc:  # pragma: no cover - a half-generated tree, not a state tests build
    raise ImportError(
        f"{SERVICE_CONFIG_PATH} is missing beside the Atlas bindings. Re-run `just-dna-enricher atlas generate`."
    ) from _exc
#: Upstream's retry policy for the service. **Read, not obeyed by the channel** — `channel_options`
#: strips it and switches grpc's retry off — so that `AtlasClient._call` can spend the same budget
#: under the house floor. One method config today; a second with a different policy would need its
#: own retried method, so this refuses to guess rather than pick one.
(_UPSTREAM_RETRY,) = [m["retryPolicy"] for m in _SERVICE_CONFIG["methodConfig"] if "retryPolicy" in m]

#: Upstream's `maxAttempts` (5), which `JUST_DNA_HTTP_RETRY_ATTEMPTS` may raise and never lower.
RETRY_DEFAULT_ATTEMPTS: int = int(_UPSTREAM_RETRY["maxAttempts"])


def _seconds(duration: str) -> float:
    """A protobuf-JSON `Duration` (`"1s"`, `"0.5s"`) as seconds — the only spelling the format has."""
    if not duration.endswith("s"):
        raise ValueError(f"not a protobuf JSON duration: {duration!r}")
    return float(duration[:-1])


def channel_options() -> tuple[tuple[str, object], ...]:
    """The options `connect` opens its channel with: upstream's config minus its retry policy.

    **Two retry layers multiply, they do not floor.** grpc retries under the service config and caps
    that at five attempts, so a `tenacity` layer over it would make 5 x N attempts per call while the
    knob could still not raise grpc's five. So grpc's retry is off twice over: `grpc.enable_retries`
    is `0`, and the config the channel receives carries no `retryPolicy` at all, so neither a flipped
    grpc default nor a dropped option turns it back on unnoticed. Everything else in the method config
    — the per-attempt `timeout` in particular, which is a deadline and not a retry — is kept verbatim.
    """
    config = {
        **_SERVICE_CONFIG,
        "methodConfig": [
            {key: value for key, value in method.items() if key != "retryPolicy"}
            for method in _SERVICE_CONFIG["methodConfig"]
        ],
    }
    return (("grpc.service_config", json.dumps(config)), ("grpc.enable_retries", 0))


#: The largest `float32` strictly below 1.0, and therefore the largest quantile the wire format can
#: carry. It caps a derived Phred at ~72.247 — while the **published AVI artifact reaches 89.451**,
#: so for the most extreme rows the API saturates to exactly 1.0 and the Phred value is
#: unrecoverable from it (ALPHAGENOME_ATLAS.md § 6.3 measures this: about 1,300 rows genome-wide).
#: Named so a caller can tell "off the top of the float32 scale" from "wrong".
#:
#: There is deliberately **no** clamp at the FAQ's 0.999990 / Phred 50. That cap describes the
#: API's `quantile_score` for the recommended per-modality scorers; the AVI column measurably does
#: not obey it, and clamping to a bound the data exceeds would silently rewrite real values.
MAX_FLOAT32_QUANTILE = 1.0 - 2.0**-24
MAX_REPRESENTABLE_PHRED = 72.24719895935549


#: The response field mask the SDK sends. **Optional, measured** — the RPC answers without it — so it
#: is a bandwidth choice rather than a protocol requirement: it trims the per-track metadata that a
#: caller reading `scores`/`calibrated_scores` never looks at.
LIST_FIELD_MASK: tuple[str, ...] = (
    "interval",
    "next_page_token",
    "variant_scores.variant",
    "variant_scores.scores.variant_scorer",
    "variant_scores.scores.metadata.gene_scorers",
    "variant_scores.scores.shape",
    "variant_scores.scores.scores",
    "variant_scores.scores.calibrated_scores",
)

#: How many variants one page carries, measured: a 1,024 bp interval comes back as 512 scores plus a
#: `next_page_token`. Named so the pagination loop below is readable, never used as an assumption —
#: the token is what decides whether there is more.
OBSERVED_PAGE_SIZE = 512


def wire_contig(chrom: str) -> str:
    """`22` → `chr22`, and `chr22` unchanged — the spelling the Atlas wire expects.

    **This module already owns one coordinate convention and this is the second.** `_interval`'s
    docstring says the 0-based/1-based conversion happens here so callers pass VCF positions
    throughout; contig spelling is exactly the same class of fact, and leaving it to callers is what
    let a pass send `22` and get back a bare `NOT_FOUND: Chromosome 22 not found` — a live failure
    that no offline test could have produced, because a stub answers whatever it is asked.

    **One normalizer, not two** (`@one-normalizer-two-spellings`). `alphagenome_check` had a private
    `_chr` doing this for the snapshot join, which is the shape where a private name keeps the second
    caller from finding the first: the same conversion was needed at the RPC boundary and nothing
    pointed there. `VariantRow` normalizes through `vrs.normalize_chrom` and stores `22`; AlphaGenome
    is UCSC-style `chr22` on the wire and in its tabix index alike. One direction only, at the
    boundary — the prefixed spelling is the source's, so the conversion belongs to the code crossing
    into it rather than to either model.
    """
    value = str(chrom).strip()
    return value if value.lower().startswith("chr") else f"chr{value}"


# Protobuf populates these modules at import time. Keep the wire names here so the
# generated files stay replaceable and a missing binding fails at the call that needs it.
class _Message(Protocol):
    def SerializeToString(self) -> bytes: ...


class _PageRequest(Protocol):
    page_token: str


@runtime_checkable
class _DnaMessages(Protocol):
    STRAND_UNSTRANDED: int
    ORGANISM_HOMO_SAPIENS: int

    def Interval(self, *, chromosome: str, start: int, end: int, strand: int) -> _Message: ...
    def Variant(
        self, *, chromosome: str, position: int, reference_bases: str, alternate_bases: str
    ) -> _Message: ...


@runtime_checkable
class _Requests(Protocol):
    def GetDenseVariantScoresRequest(self, *, variant: _Message, organism: int, filter: str) -> _Message: ...
    def ListDenseVariantScoresRequest(
        self, *, interval: _Message, organism: int, filter: str
    ) -> _PageRequest: ...
    def ListVariantScoresMetadataRequest(self, *, organism: int) -> _Message: ...


class _Name(Protocol):
    name: str


class _Gene(_Name, Protocol):
    gene_id: str


class _Genes(Protocol):
    metadata: Sequence[_Gene]


class _Metadata(Protocol):
    gene_scorers: _Genes

    def WhichOneof(self, name: str) -> str | None: ...


class _Scorer(Protocol):
    variant_scorer: _Name


class _Block(_Scorer, Protocol):
    scores: bytes
    calibrated_scores: bytes
    shape: Sequence[int]
    metadata: Sequence[_Metadata]


class _Variant(Protocol):
    chromosome: str
    position: int
    reference_bases: str
    alternate_bases: str


class _Scores(Protocol):
    scores: Sequence[_Block]


class _Entry(_Scores, Protocol):
    variant: _Variant


class _Page(Protocol):
    variant_scores: Sequence[_Entry]
    next_page_token: str


class _Scorers(Protocol):
    variant_scorer_metadata: Sequence[_Scorer]


type _Headers = tuple[tuple[str, str], ...]


class _Rpc[T, R](Protocol):
    def __call__(self, request: T, /, *, metadata: _Headers) -> R: ...


@runtime_checkable
class _Get(Protocol):
    GetDenseVariantScores: _Rpc[_Message, _Scores]


@runtime_checkable
class _ListScores(Protocol):
    ListDenseVariantScores: _Rpc[_PageRequest, _Page]


@runtime_checkable
class _ListScorers(Protocol):
    ListVariantScoresMetadata: _Rpc[_Message, _Scorers]


@runtime_checkable
class _Transport(Protocol):
    def AtlasServiceStub(self, *, channel: grpc.Channel) -> object: ...


def _dna() -> _DnaMessages:
    if not isinstance(dna_model_pb2, _DnaMessages):
        raise TypeError("dna_model_pb2 lacks the Interval, Variant or enum bindings")
    return dna_model_pb2


def _requests() -> _Requests:
    if not isinstance(atlas_service_pb2, _Requests):
        raise TypeError("atlas_service_pb2 lacks an Atlas request binding")
    return atlas_service_pb2


def _interval(chrom: str, start: int, end: int) -> _Message:
    """A proto `Interval`, with `strand` set to a real member — and that is the whole trick.

    **`Strand` has no zero member.** `STRAND_UNSPECIFIED = 0` is the proto3 default, so an `Interval`
    that simply omits `strand` goes on the wire with a value the server rejects, and it rejects it as
    a bare `INVALID_ARGUMENT: Request contains an invalid argument.` naming no field. That is what
    made `ListDenseVariantScores` look unreachable from a hand-built client: the blueprint attributed
    it to the missing field mask and to 32 bp chunking, and measurement on 2026-09-10 refuted both —
    the mask is optional and a 128 bp interval answers in one call. Only the strand was wrong.

    `start`/`end` are **0-based**, unlike `Variant.position` next door, which is the 1-based VCF one
    (`@start-1based`). Two coordinate conventions in one proto file, so the conversion happens here
    and callers of this module pass VCF positions throughout.
    """
    return _dna().Interval(
        chromosome=chrom,
        start=start,
        end=end,
        strand=_dna().STRAND_UNSTRANDED,
    )


class AtlasError(RuntimeError):
    """Base for every failure this client reports. No `grpc.RpcError` escapes past it."""


class AtlasUnavailable(AtlasError):
    """The service could not be reached or did not answer. Retryable; says nothing about the variant."""


class AtlasRefused(AtlasError):
    """The service understood the request and declined it. Not retryable."""


class AtlasRefMismatch(AtlasRefused):
    """`REF` does not match the assembly at that position.

    Worth its own type because it is a *finding about the caller's data*, not about the service —
    the Atlas validates against GRCh38 and names the real base, which is the check a local file
    lookup cannot make (`@va-omits-ref`: a VA does not encode `ref`).
    """


class AtlasRetired(AtlasUnavailable, EndpointRetired):
    """The Atlas answered UNIMPLEMENTED for a method it was asked to run on a question it does score
    (RM361): gRPC's word for a method the server does not have, its 410. Not `AtlasNotScored`, which
    is the same status on an indel the precomputed set leaves out; a handler records `retired`."""


class AtlasNotScored(AtlasError):
    """The variant is outside the precomputed set — indels, today.

    Deliberately **not** an `AtlasRefused`: the request was legal and the answer is "unknown",
    which is the third state. Callers that treat this as zero are the bug this type exists to
    prevent (`@unreachable-not-absent`).
    """


@dataclass(frozen=True)
class GeneRef:
    """One gene a scorer attributed a score to — **the source's own attribution, not ours**.

    `gene_id` is kept **verbatim, version included**. Upstream's proto comment says the field is the
    "ENSEMBL gene identifier without version number, e.g. ENSG00000100342" and the live service
    returns `ENSG00000040608.14`, so the comment is wrong and the bytes are not
    (`@verbatim-except-order`). A caller joining on bare accessions truncates deliberately; one who
    believed the comment would have written a join that silently matches nothing.
    """

    gene_id: str
    name: str | None


def _gene_refs(block: _Block) -> tuple[GeneRef, ...]:
    """The `gene_scorers` payload of a block's metadata, or empty for a scorer with no gene axis.

    `DenseVariantScore.metadata` is **repeated** and each entry is a `oneof` — a gene-axis scorer
    comes back carrying both a `gene_scorers` payload matching `shape[0]` and a `tracks` payload
    matching `shape[1]`. Only the first is read here; the track vocabulary is the one RM200 measured
    and refused to rank (`EFO` cancer cell lines, `UBERON` anatomical structures and `CL` cell types
    under one ordering are not one axis).
    """
    out: list[GeneRef] = []
    for entry in block.metadata:
        if entry.WhichOneof("payload") != "gene_scorers":
            continue
        out.extend(GeneRef(gene_id=g.gene_id, name=g.name or None) for g in entry.gene_scorers.metadata)
    return tuple(out)


@dataclass(frozen=True)
class VariantScore:
    """One scorer's answer for one variant.

    `raw` is the magnitude on the scorer's own scale; `quantile` is its empirical rank against a
    background of common variants (MAF > 0.01 in any gnomAD v3 population). Both are `None` when
    the server returned the block but not that field — absent is not zero here either.
    """

    scorer: str
    raw: tuple[float, ...] | None
    quantile: tuple[float, ...] | None
    shape: tuple[int, ...]
    #: The genes this block is attributed to, in the order `shape[0]` indexes them. Empty for the
    #: twenty-one scorers with no gene axis. `RNA_SEQ` is the only one that fills it, which is
    #: precisely why RM200 adopted that one and refused the rest.
    genes: tuple[GeneRef, ...] = ()

    @property
    def phred(self) -> float | None:
        """The Phred-scaled quantile, or `None` when there is no quantile to scale.

        Reproduces the `PHRED` column of the published AVI artifact from its `calibrated_scores`.
        Scalar scorers only — a multi-valued block has no single Phred value to report.
        """
        if self.quantile is None or len(self.quantile) != 1:
            return None
        if self.quantile[0] >= 1.0:
            return None  # saturated; the property withholds where the function refuses
        return phred_from_quantile(self.quantile[0])


@dataclass(frozen=True)
class IntervalScore:
    """One variant inside an interval, with the scorer block that came back for it."""

    chrom: str
    position: int
    ref: str
    alt: str
    scores: tuple[VariantScore, ...]


def phred_from_quantile(quantile: float) -> float:
    """`-10 log10(1 - q)`, the transform the published AVI file's `PHRED` column is.

    A saturated quantile — exactly 1.0, which is what the API returns for the most extreme variants
    — raises rather than returning infinity or a clamped stand-in. The honest answer there is "this
    surface cannot tell you", and a number would be a worse answer than a refusal: the file has the
    real value and the API does not (`@unreachable-not-absent`, at the resolution of one float).
    """
    if not 0.0 <= quantile <= 1.0:
        raise ValueError(f"quantile must be in [0, 1], got {quantile!r}")
    if quantile >= 1.0:
        raise AtlasNotScored(
            "quantile saturated at 1.0: the float32 wire format caps a derived Phred at "
            f"{MAX_REPRESENTABLE_PHRED:.3f} and the published artifact goes above it. "
            "Read PHRED from the downloaded file for this variant."
        )
    return -10.0 * math.log10(1.0 - quantile)


def unpack_float32(payload: bytes) -> tuple[float, ...] | None:
    """Decode a score field. `None` for an absent field, never an empty tuple silently.

    The wire format is little-endian `float32`, unpacked with the standard library because the
    whole point of this blueprint is that no array package is required to read a score.
    """
    if not payload:
        return None
    if len(payload) % 4:
        raise AtlasError(f"score payload is not a whole number of float32: {len(payload)} bytes")
    return struct.unpack(f"<{len(payload) // 4}f", payload)


def scorer_filter(*scorers: str) -> str:
    """The AIP-160 filter string selecting one or more scorers.

    A string, not a message — the one piece of the request that does not come from the protos, and
    the reason a hand-built client is possible at all.
    """
    if not scorers:
        return ""
    return " OR ".join(f'scores.variant_scorer.name = "{s}"' for s in scorers)


def interval_filter(*, scorers: tuple[str, ...] = (), gene_names: tuple[str, ...] = ()) -> str:
    """The AIP-160 filter an interval query needs, over scorers and/or attributed genes.

    Two clauses ANDed, each an OR over its own members — the shape the SDK builds, reproduced here
    because the filter is a *string* and is therefore the one part of the request a hand-built client
    has to know rather than derive from the protos.

    The gene clause is what makes a gene-scoped slice possible at all: the Atlas attributes a variant
    to genes across the model's whole input window, so filtering by gene name is a server-side
    selection rather than a coordinate range the caller guesses at.
    """
    clauses = []
    if scorers:
        clauses.append(" OR ".join(f'scores.variant_scorer.name = "{s}"' for s in scorers))
    if gene_names:
        clauses.append(" OR ".join(f'scores.metadata.gene_scorers.metadata.name = "{g}"' for g in gene_names))
    return " AND ".join(f"({c})" for c in clauses)


def _translate(error: grpc.RpcError, *, variant: str, indel: bool = False) -> AtlasError:
    """One place where a transport exception becomes this module's contract.

    Keyed on the status code, and the server's own text is carried through rather than
    paraphrased: a refusal that cannot quote its reason is a refusal the caller cannot act on.

    UNIMPLEMENTED is two answers (RM361): on a single-variant request for an indel it is the Atlas
    saying the precomputed set leaves indels out (`AtlasNotScored`); anywhere else — an SNV, an
    interval, the metadata — it is the server not having the method asked (`AtlasRetired`), which
    reading as "no score for this variant" would hide.
    """
    code = error.code()
    details = error.details() or ""
    if code is grpc.StatusCode.UNIMPLEMENTED:
        if indel:
            return AtlasNotScored(
                f"{variant} is not in the precomputed Atlas (indels are not scored): {details}"
            )
        return AtlasRetired(
            f"{variant}: the Atlas does not implement the method asked (UNIMPLEMENTED): {details}"
        )
    if code is grpc.StatusCode.INVALID_ARGUMENT:
        if "reference base" in details:
            return AtlasRefMismatch(f"{variant}: {details}")
        return AtlasRefused(f"{variant}: {details}")
    if code in (
        grpc.StatusCode.UNAVAILABLE,
        grpc.StatusCode.DEADLINE_EXCEEDED,
        grpc.StatusCode.RESOURCE_EXHAUSTED,
        grpc.StatusCode.INTERNAL,
    ):
        return AtlasUnavailable(f"{variant}: {code.name}: {details}")
    return AtlasRefused(f"{variant}: {code.name}: {details}")


def _retryable(exc: BaseException) -> bool:
    """Retry exactly what `_translate` calls retryable — derived from it, never restated beside it.

    `AtlasUnavailable`'s docstring says "Retryable", and before RM280 nothing made that true for
    `INTERNAL`: upstream's config retries three codes and the translation names four. Asking the
    translation keeps the two from drifting apart again when a code moves between its arms.
    """
    if not isinstance(exc, grpc.RpcError):
        return False
    translated = _translate(exc, variant="")
    # A retired method answers the same on every attempt (RM361, as RM354 for HTTP's 410).
    return isinstance(translated, AtlasUnavailable) and not isinstance(translated, AtlasRetired)


#: Seconds between Atlas attempts. Zero on a measurement, not by default: no throttle up to 21/s
#: (the module docstring has the numbers). Raise it on the injected gate, never here per call.
ATLAS_REQUEST_INTERVAL: float = 0.0


def _interval_score(entry: _Entry) -> IntervalScore:
    """One `DenseVariantScores` message of an interval page, unpacked."""
    return IntervalScore(
        chrom=entry.variant.chromosome,
        position=entry.variant.position,
        ref=entry.variant.reference_bases,
        alt=entry.variant.alternate_bases,
        scores=tuple(
            VariantScore(
                scorer=block.variant_scorer.name,
                raw=unpack_float32(block.scores),
                quantile=unpack_float32(block.calibrated_scores),
                shape=tuple(block.shape),
                genes=_gene_refs(block),
            )
            for block in entry.scores
        ),
    )


class AtlasClient:
    """The three Atlas RPCs, with the transport's exceptions kept inside."""

    def __init__(self, stub: object, *, api_key: str, gate: PacingGate | None = None) -> None:
        self._stub = stub
        self._metadata: _Headers = (("x-goog-api-key", api_key),)
        self._gate = gate if gate is not None else PacingGate(ATLAS_REQUEST_INTERVAL)

    @property
    def gate(self) -> PacingGate:
        """The gate every attempt waits on; its `spent` is this client's upstream attempts."""
        return self._gate

    @overload
    def _call(self, rpc: _Rpc[_Message, _Scores], request: _Message, metadata: _Headers) -> _Scores: ...
    @overload
    def _call(self, rpc: _Rpc[_PageRequest, _Page], request: _PageRequest, metadata: _Headers) -> _Page: ...
    @overload
    def _call(self, rpc: _Rpc[_Message, _Scorers], request: _Message, metadata: _Headers) -> _Scorers: ...

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(RETRY_DEFAULT_ATTEMPTS),
        # Upstream's own backoff, in the form grpc applies it: a uniform draw below
        # `initialBackoff * backoffMultiplier ** (n - 1)`, capped at `maxBackoff`.
        wait=wait_random_exponential(
            multiplier=_seconds(_UPSTREAM_RETRY["initialBackoff"]),
            max=_seconds(_UPSTREAM_RETRY["maxBackoff"]),
            exp_base=_UPSTREAM_RETRY["backoffMultiplier"],
        ),
        retry=retry_if_exception(_retryable),
        # Load-bearing: the spent attempt re-raises the `grpc.RpcError` itself, so each caller's
        # `except grpc.RpcError` translates it. Without it tenacity raises `RetryError`, which no
        # caller catches — the leak `@client-exception-contract` exists to prevent.
        reraise=True,
    )
    def _call[T, R](self, rpc: _Rpc[T, R], request: T, metadata: _Headers) -> R:
        """The retried half: one RPC, re-asked while `_retryable`. The callers translate (retry, then translate).

        The gate is waited on here, inside the retry, so one admission is one upstream attempt."""
        self._gate.wait()
        return rpc(request, metadata=metadata)

    def score_variant(
        self, chrom: str, position: int, ref: str, alt: str, *, scorers: tuple[str, ...] = ()
    ) -> tuple[VariantScore, ...]:
        """Precomputed scores for one SNV. Raises rather than inventing a number.

        `position` is the 1-based VCF position, passed through unchanged (`@start-1based`).
        """
        chrom = wire_contig(chrom)
        label = f"{chrom}:{position} {ref}>{alt}"
        if not isinstance(self._stub, _Get):
            raise TypeError(f"{type(self._stub).__name__} lacks GetDenseVariantScores")
        request = _requests().GetDenseVariantScoresRequest(
            variant=_dna().Variant(
                chromosome=chrom,
                position=position,
                reference_bases=ref,
                alternate_bases=alt,
            ),
            organism=_dna().ORGANISM_HOMO_SAPIENS,
            filter=scorer_filter(*scorers),
        )
        try:
            response: _Scores = self._call(self._stub.GetDenseVariantScores, request, self._metadata)
        except grpc.RpcError as exc:
            raise _translate(exc, variant=label, indel=len(ref) != 1 or len(alt) != 1) from exc
        return tuple(
            VariantScore(
                scorer=block.variant_scorer.name,
                raw=unpack_float32(block.scores),
                quantile=unpack_float32(block.calibrated_scores),
                shape=tuple(block.shape),
                genes=_gene_refs(block),
            )
            for block in response.scores
        )

    def score_interval(
        self,
        chrom: str,
        start: int,
        end: int,
        *,
        scorers: tuple[str, ...] = (),
        gene_names: tuple[str, ...] = (),
        field_mask: bool = True,
    ) -> tuple[IntervalScore, ...]:
        """Every scored variant in `[start, end]`, following `next_page_token` to the last page.

        `start`/`end` are **1-based VCF positions, both inclusive**, converted to the proto's 0-based
        half-open `[start - 1, end)` here so this module speaks one coordinate convention throughout
        (`@start-1based`). The window is `end - start + 1` positions: 20002001-20002032 is 32 (RM659).

        **A filter is effectively required, and that is a size limit rather than a rule.** Measured:
        an unfiltered 32 bp interval answers with a 43 MB message and dies on the 4 MB client
        default — `RESOURCE_EXHAUSTED: Received message larger than max`. So an unfiltered request is
        not "slower", it fails, and the caller is told which knob to turn rather than left to read
        a transport error.

        Pagination, not chunking, is what bounds a page: a 1,024 bp interval comes back as 512
        scores and a token. The SDK's 32 bp sub-intervals are its *parallelism* strategy, not a
        protocol requirement — a 128 bp interval answers in one call.

        **The token cannot be trusted on its own**, and that is upstream's bug rather than a
        precaution: the server returns one on an *exactly-full final page*, and the next request
        comes back `INVALID_ARGUMENT`. So the walk also stops once the requested interval is
        covered. `iter_interval` has the measurement. A caller reading only this docstring would
        otherwise re-derive the crash.

        Everything is held until the last page: a whole gene is gigabytes (S210).
        """
        pages = self.iter_interval(
            chrom, start, end, scorers=scorers, gene_names=gene_names, field_mask=field_mask
        )
        return tuple(score for page in pages for score in page)

    @overload
    def iter_interval(
        self,
        chrom: str,
        start: int,
        end: int,
        *,
        scorers: tuple[str, ...] = (),
        gene_names: tuple[str, ...] = (),
        field_mask: bool = True,
        rows: Literal[False] = False,
    ) -> Iterator[tuple[IntervalScore, ...]]: ...

    @overload
    def iter_interval(
        self,
        chrom: str,
        start: int,
        end: int,
        *,
        scorers: tuple[str, ...] = (),
        gene_names: tuple[str, ...] = (),
        field_mask: bool = True,
        rows: Literal[True],
    ) -> Iterator[IntervalScore]: ...

    @overload
    def iter_interval(
        self,
        chrom: str,
        start: int,
        end: int,
        *,
        scorers: tuple[str, ...] = (),
        gene_names: tuple[str, ...] = (),
        field_mask: bool = True,
        rows: bool,
    ) -> Iterator[IntervalScore | tuple[IntervalScore, ...]]: ...

    def iter_interval(
        self,
        chrom: str,
        start: int,
        end: int,
        *,
        scorers: tuple[str, ...] = (),
        gene_names: tuple[str, ...] = (),
        field_mask: bool = True,
        rows: bool = False,
    ) -> Iterator[IntervalScore | tuple[IntervalScore, ...]]:
        """Read `score_interval` in service order, requesting each page only when needed (RM566).

        The coordinates and filters are the same as for `score_interval`. By default each page
        is a tuple of scores, as in 0.13. With `rows=True`, decode and yield one score at a time
        so a caller can stop even within a page. The RPC still transfers a whole page at once.
        """
        if not scorers and not gene_names:
            raise AtlasRefused(
                f"{chrom}:{start}-{end}: an interval query needs a filter. Unfiltered, the Atlas "
                "answers with every scorer for every variant — measured at 43 MB for 32 bp, against "
                "a 4 MB default receive limit. Pass `scorers` and/or `gene_names`."
            )
        chrom = wire_contig(chrom)
        label = f"{chrom}:{start}-{end}"
        metadata = self._metadata
        if field_mask:
            metadata = (*metadata, ("x-goog-fieldmask", ",".join(LIST_FIELD_MASK)))

        if not isinstance(self._stub, _ListScores):
            raise TypeError(f"{type(self._stub).__name__} lacks ListDenseVariantScores")
        request = _requests().ListDenseVariantScoresRequest(
            interval=_interval(chrom, start - 1, end),
            organism=_dna().ORGANISM_HOMO_SAPIENS,
            filter=interval_filter(scorers=scorers, gene_names=gene_names),
        )
        last_position = 0
        while True:
            try:
                response: _Page = self._call(self._stub.ListDenseVariantScores, request, metadata)
            except grpc.RpcError as exc:
                raise _translate(exc, variant=label) from exc
            token = response.next_page_token
            page: list[IntervalScore] = []
            for score in map(_interval_score, response.variant_scores):
                last_position = max(last_position, score.position)
                if rows:
                    yield score
                else:
                    page.append(score)
            # Neither the wire reply nor a second copy of the page is this frame's to keep
            # while the caller works through the page or the next request is in flight.
            del response
            if not rows:
                batch = tuple(page)
                del page
                yield batch
                del batch
            if not token:
                return
            # **The server hands back a token on an exactly-full final page, and following it 400s.**
            # Measured on 2026-09-10: a 1,000 bp interval is 3,000 variants over six pages and the
            # short last page correctly omits the token, while a 1,024 bp interval is 3,072 — exactly
            # six full pages of 512 — and page six carries a token whose seventh request comes back
            # `INVALID_ARGUMENT`. That is AIP-158 violated in the one place a faithful client cannot
            # survive it, and the SDK's own loop has the same shape; it never trips because the SDK
            # only ever sends 32 bp sub-intervals, which cannot fill a page.
            #
            # So the token is followed but not *trusted* as the sole terminator: reaching the last
            # base the caller asked for ends the walk too. Deriving it from the request rather than
            # from a page-size constant keeps it right if the server's page size ever moves.
            if last_position >= end:
                return
            request.page_token = token

    def scorer_names(self) -> tuple[str, ...]:
        """Every scorer the Atlas serves. 22 of them at the time of writing."""
        if not isinstance(self._stub, _ListScorers):
            raise TypeError(f"{type(self._stub).__name__} lacks ListVariantScoresMetadata")
        request = _requests().ListVariantScoresMetadataRequest(organism=_dna().ORGANISM_HOMO_SAPIENS)
        try:
            response: _Scorers = self._call(self._stub.ListVariantScoresMetadata, request, self._metadata)
        except grpc.RpcError as exc:
            raise _translate(exc, variant="<metadata>") from exc
        return tuple(entry.variant_scorer.name for entry in response.variant_scorer_metadata)


def connect(
    api_key: str,
    *,
    address: str = DEFAULT_ADDRESS,
    timeout: float = 30.0,
    gate: PacingGate | None = None,
) -> AtlasClient:
    """Open a channel and hand back a client, translating a failed handshake like any other error.

    `gate` is also how a caller stops a long interval query: its `wait()` runs before every attempt, so
    before every page, and an exception it raises is not retried or translated and leaves the call at
    once (S210). What was already collected is dropped with it.
    """
    channel = grpc.secure_channel(
        address,
        grpc.ssl_channel_credentials(),
        options=channel_options(),
    )
    try:
        grpc.channel_ready_future(channel).result(timeout)
    except grpc.FutureTimeoutError as exc:
        raise AtlasUnavailable(f"channel to {address} not ready within {timeout}s") from exc
    transport: object = atlas_service_pb2_grpc
    if not isinstance(transport, _Transport):
        raise TypeError("atlas_service_pb2_grpc lacks AtlasServiceStub")
    return AtlasClient(transport.AtlasServiceStub(channel=channel), api_key=api_key, gate=gate)
