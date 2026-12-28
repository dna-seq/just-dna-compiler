"""The Atlas client's contract — the dependency floor, the decode, and the three refusals (RM192).

Moved into the suite from `docs/probes/alphagenome_poc/`, where it was written to make one claim
falsifiable before anything was adopted: **the Atlas is reachable without the `alphagenome` wheel**.
`test_imports_stay_within_the_declared_floor` is the test that actually pins it; the rest keep the
decode and the error contract honest.

Most of it is offline. The live tests need `ALPHAGENOME_API_KEY` **and** the repo's opt-in network
switch, `JUST_DNA_NETWORK_TESTS=1` (`@network-tests-optin`), and they are the only ones that touch
Google's service.

The bindings are a build product: `generated/` is git-ignored, so this module generates them on
first run if they are absent, exactly as a developer would. That needs `grpcio-tools` and
`mypy-protobuf`, both in the workspace development environment.
"""

import ast
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

import just_dna_enricher
import pytest
from just_dna_enricher import atlas_protos
from just_dna_enricher.expression import ExpressionError, enrich_expression
from just_dna_enricher.net import PacingGate

#: The tests read the client's own source for the AST walk, so they need where it lives — asked of
#: the package rather than composed from this file's location, which would break if either moved.
CLIENT_SOURCE = Path(just_dna_enricher.__file__).resolve().parent / "atlas_client.py"

pytest.importorskip("grpc", reason="the [atlas] extra is what makes the Atlas reachable")
import grpc  # noqa: E402
from google.protobuf import any_pb2  # noqa: E402

if not (atlas_protos.OUT_DIR / atlas_protos.STAGE_PREFIX).exists():  # pragma: no cover - first run
    pytest.importorskip(
        "grpc_tools", reason="run `just-dna-enricher atlas generate`, or install grpcio-tools"
    )
    atlas_protos.generate()

from just_dna_enricher import atlas_client as ac  # noqa: E402
from just_dna_enricher.generated._alphagenome_atlas_protos import (  # noqa: E402
    atlas_service_pb2,
    dna_model_pb2,
)
from just_dna_enricher.net import RETRY_ATTEMPTS_ENV, attempt_floor, retry_attempts  # noqa: E402

NETWORK = os.environ.get("JUST_DNA_NETWORK_TESTS") == "1"
API_KEY = os.environ.get("ALPHAGENOME_API_KEY") or ""
live = pytest.mark.skipif(
    not (NETWORK and API_KEY),
    reason="set JUST_DNA_NETWORK_TESTS=1 and ALPHAGENOME_API_KEY to run the live leg",
)

# Two rows read from the published AVI artifact,
# `alphagenome_variant_impact_score_snvs.tsv.gz` (2026-08-27). Domain constants, not counts read
# off a dump — they are what the file says, and the point of quoting them is that the API and the
# download must agree.
BULK_AVI = {
    ("chr1", 10001, "T", "A"): (-0.03868, 1.06466),
    ("chr1", 10001, "T", "C"): (-0.03200, 1.31140),
}


# ── the dependency claim ────────────────────────────────────────────────────────────────────────


def test_imports_stay_within_the_declared_floor():
    """The client imports nothing beyond the standard library, `grpc`, `protobuf`, core `tenacity` and this package.

    An AST walk rather than a runtime check on `sys.modules`, because by the time the module is
    imported a heavier package pulled in by some other test would already be resident and the
    assertion would pass for the wrong reason. This is the test that makes "19 MB, not 550 MB" a
    property of the code instead of a claim in prose.
    """
    tree = ast.parse(CLIENT_SOURCE.read_text())

    # Count google.protobuf specifically: allowing the whole google namespace would
    # silently permit google.rpc bindings, which the extra does not install.
    def root(name: str) -> str:
        return (
            "google.protobuf"
            if name == "google.protobuf" or name.startswith("google.protobuf.")
            else name.split(".")[0]
        )

    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(root(alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(root(node.module))
    third_party = roots - set(sys.stdlib_module_names)
    # `tenacity` since RM280: the house retry layer. It is a core dependency of this tier, already
    # installed by every `just-dna-enricher`, so the `[atlas]` extra is still grpcio + protobuf.
    assert third_party == {"google.protobuf", "grpc", "just_dna_enricher", "tenacity"}, (
        f"the Atlas client's dependency floor moved: {sorted(third_party)}. "
        "`just_dna_enricher` is this package (the generated protos and the generator) and "
        "`tenacity` is core to it; anything else is a new runtime dependency and moves the "
        "[atlas] extra off two packages."
    )


def test_the_resolved_protos_are_exactly_what_the_atlas_surface_needs():
    """Three of upstream's four, and the fourth is absent rather than unused.

    Equality over the walked directory, not a floor: a file nobody needs is a file nobody re-pins
    when it changes, and one that is needed but missing fails the build far from here.
    """
    resolved = {p.name for p in atlas_protos.PROTO_DIR.glob("*.proto")}
    assert resolved == set(atlas_protos.PROTOS), resolved
    assert "dna_model_service.proto" not in resolved, "that one drives the model service, not Atlas"


def test_every_pinned_file_is_on_disk_and_matches_its_digest():
    """The pin is worth what it is checked against, so check it (RM196).

    The repository carries no copy of upstream's sources — it carries a commit id and a sha256 per
    file. That is only better than vendoring if something actually verifies it, so this walks the
    pins rather than sampling them, and compares against the **file the build used**.
    """
    import hashlib

    assert not atlas_protos.missing_sources(), "the pinned sources were never fetched"
    for name, expected in atlas_protos.UPSTREAM_SHA256.items():
        got = hashlib.sha256((atlas_protos.PROTO_DIR / name).read_bytes()).hexdigest()
        assert got == expected, f"{name}: {got} != pinned {expected}"

    # Equality over the walked set, so a pin added without a file (or the reverse) fails here.
    assert set(atlas_protos.UPSTREAM_SHA256) == {p.name for p in atlas_protos.PROTO_DIR.iterdir()}
    assert set(atlas_protos.UPSTREAM_PATHS) == set(atlas_protos.UPSTREAM_SHA256)


def test_a_file_that_does_not_match_its_pin_is_refused_rather_than_used(tmp_path, monkeypatch):
    """A pin nobody acts on is worse than no pin, so the mismatch path is exercised.

    Offline: the fetch is monkeypatched to return bytes that are not what the digest says. What is
    asserted is that nothing is written — a half-verified tree would be the worst outcome, since the
    next build would find the files present and skip the check.
    """
    monkeypatch.setattr(
        atlas_protos.urllib.request,
        "urlopen",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not fetch after a mismatch")),
    )
    target = tmp_path / "protos"
    target.mkdir()
    for name in atlas_protos.UPSTREAM_SHA256:
        (target / name).write_bytes(b"not what the pin says")

    # Every file is present but wrong, so the fetch is attempted — and our urlopen refuses.
    with pytest.raises(AssertionError):
        atlas_protos.fetch_protos(target)


def test_the_generated_bindings_do_not_shadow_the_upstream_package():
    """The staged prefix must not be `alphagenome`, or having both installed breaks one of them.

    protoc bakes the staged path into every cross-import, so this is decided at generation time and
    is invisible until someone installs the real wheel alongside. Pinned here rather than left as a
    comment.
    """
    assert atlas_protos.STAGE_PREFIX != "alphagenome"
    assert not (atlas_protos.OUT_DIR / "alphagenome").exists()
    binding = (atlas_protos.OUT_DIR / atlas_protos.STAGE_PREFIX / "atlas_service_pb2.py").read_text()
    assert "from alphagenome.protos import" not in binding
    # The cross-import is fully qualified from `enricher/src`, which is both why it cannot shadow
    # the wheel and why the client imports it without touching `sys.path`.
    assert "from just_dna_enricher.generated._alphagenome_atlas_protos import" in binding


def test_the_resolved_sources_are_byte_identical_to_what_protoc_was_given_minus_the_prefix():
    """The rewrite happens on the staged copy; the fetched `.proto` keeps upstream's own text.

    That asymmetry is what makes re-pinning a newer release a two-line diff rather than a merge, so
    it is worth a test rather than a promise in a docstring.
    """
    for name in atlas_protos.PROTOS:
        committed = (atlas_protos.PROTO_DIR / name).read_text()
        staged = (atlas_protos.OUT_DIR / atlas_protos.STAGE_PREFIX / name).read_text()
        assert staged == committed.replace(
            'import "alphagenome/protos/',
            'import "just_dna_enricher/generated/_alphagenome_atlas_protos/',
        )
        assert "package google.gdm.gdmscience.alphagenome" in staged, (
            "the protobuf package must not move — descriptor names are the wire format"
        )


def test_bindings_regenerate_from_the_vendored_sources(tmp_path):
    """The committed `.proto` files, not a wheel, are what the bindings come from.

    Regenerating into a scratch directory proves the repository carries a reproducible input —
    which is the difference between vendoring sources and vendoring generated code.
    """
    pytest.importorskip("grpc_tools")
    out = atlas_protos.generate(tmp_path / "generated", include_root=tmp_path)
    produced = {p.name for p in (out / atlas_protos.STAGE_PREFIX).glob("*_pb2*.py")}
    expected = {
        f"{stem}_pb2{suffix}.py"
        for stem in ("atlas_service", "dna_model", "tensor")
        for suffix in ("", "_grpc")
    }
    assert produced == expected, produced


def test_regeneration_types_the_messages_and_service(tmp_path: Path) -> None:
    """The same build supplies both halves, including every message a service imports."""
    out = atlas_protos.generate(tmp_path / "generated", include_root=tmp_path)
    bindings = out / atlas_protos.STAGE_PREFIX
    assert {path.stem for path in bindings.glob("*_pb2*.pyi")} == {
        path.stem for path in bindings.glob("*_pb2*.py")
    }
    # The release check rejects duplicate wheel members, even for protos without services.
    by_content = {path.read_bytes(): path.stem for path in bindings.glob("*_pb2_grpc.pyi")}
    assert set(by_content.values()) == {path.stem for path in bindings.glob("*_pb2_grpc.py")}


def test_regeneration_types_a_nested_rpc_response(tmp_path: Path) -> None:
    """A re-pin can nest a response without changing the RPC or the fields it returns."""
    sources = shutil.copytree(atlas_protos.PROTO_DIR, tmp_path / "sources")
    service = sources / "atlas_service.proto"
    response = "ListVariantScoresMetadataResponse"
    text = service.read_text().replace(f"returns ({response})", f"returns (MetadataPage.{response})")
    declaration = f"message {response} {{"
    service.write_text(text.replace(declaration, f"message MetadataPage {{\n{declaration}") + "}\n")

    out = atlas_protos.generate(tmp_path / "generated", include_root=tmp_path, proto_dir=sources)
    probe = tmp_path / "nested_response.py"
    probe.write_text(
        "from typing import assert_type\n"
        f"from generated.{atlas_protos.STAGE_PREFIX} import atlas_service_pb2 as pb\n"
        f"from generated.{atlas_protos.STAGE_PREFIX} import atlas_service_pb2_grpc as rpc\n"
        "def check(stub: rpc.AtlasServiceStub) -> None:\n"
        "    page = stub.ListVariantScoresMetadata(pb.ListVariantScoresMetadataRequest())\n"
        f"    assert_type(page, pb.MetadataPage.{response})\n"
    )
    result = subprocess.run(
        [sys.executable, "-m", "mypy", str(out), str(probe)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_mypy_rejects_atlas_schema_drift(tmp_path: Path) -> None:
    """A changed response field and the wrong request must both fail through the real client."""
    probe = tmp_path / "atlas_schema_probe.py"
    probe.write_text(
        "from just_dna_enricher import atlas_client as ac\n"
        "from just_dna_enricher.generated._alphagenome_atlas_protos import atlas_service_pb2 as pb\n"
        "def check(client: ac.AtlasClient) -> None:\n"
        "    rpc = client._stub.ListDenseVariantScores\n"
        "    page = client._call(rpc, pb.ListDenseVariantScoresRequest(), ())\n"
        "    _ = page.renamed_page_token\n"
        "    rpc(pb.GetDenseVariantScoresRequest())\n"
    )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "mypy",
            "--output=json",
            str(CLIENT_SOURCE),
            str(atlas_protos.OUT_DIR),
            str(probe),
        ],
        cwd=Path(__file__).resolve().parents[2],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1, result.stdout + result.stderr
    errors = [json.loads(line) for line in result.stdout.splitlines()]
    # Mypy can replay the same probe's diagnostics with a previous pytest temp directory.
    assert {Path(error["file"]).name for error in errors} == {probe.name}, errors
    assert {error["code"] for error in errors} == {"attr-defined", "arg-type"}, errors
    messages = {error["code"]: error["message"] for error in errors}
    assert "ListDenseVariantScoresResponse" in messages["attr-defined"]
    assert "renamed_page_token" in messages["attr-defined"]
    assert "GetDenseVariantScoresRequest" in messages["arg-type"]
    assert "ListDenseVariantScoresRequest" in messages["arg-type"]


# ── decode and the Phred transform ──────────────────────────────────────────────────────────────


def test_unpack_float32_round_trips_and_distinguishes_absent_from_empty():
    values = (-0.03868196, 0.21739846, 5.799)
    packed = struct.pack(f"<{len(values)}f", *values)
    decoded = ac.unpack_float32(packed)
    assert decoded is not None
    assert all(math.isclose(a, b, rel_tol=1e-6) for a, b in zip(decoded, values, strict=True))
    # An absent field is `None`, never `()` — the tri-state rule at the smallest possible scale.
    assert ac.unpack_float32(b"") is None
    with pytest.raises(ac.AtlasError):
        ac.unpack_float32(b"\x00\x00\x00")


@pytest.mark.parametrize(("key", "expected"), sorted(BULK_AVI.items()))
def test_phred_transform_reproduces_the_published_column(key, expected):
    """`PHRED = -10 log10(1 - quantile)` against the bytes the download actually contains.

    The quantile is recomputed from the file's own Phred rather than hardcoded, so the test pins
    the *relationship* the two published columns stand in — which is the finding — instead of
    re-asserting a number copied from an API response.
    """
    _, phred = expected
    quantile = 1.0 - 10.0 ** (-phred / 10.0)
    assert ac.phred_from_quantile(quantile) == pytest.approx(phred, abs=1e-4)


def test_a_saturated_quantile_refuses_rather_than_inventing_a_ceiling():
    """The wire format runs out before the data does, and the client says so.

    An earlier version clamped at the FAQ's 0.999990 / Phred 50. The published AVI artifact reaches
    **89.451**, so that clamp would have rewritten real values as 50 — a bound taken from prose
    about a different scorer, silently applied to data that exceeds it. What actually bounds the
    API is `float32`: the largest representable quantile below 1.0 caps a derived Phred at 72.247,
    and above that the API returns exactly 1.0. That is unknown, not fifty.
    """
    assert ac.MAX_REPRESENTABLE_PHRED == pytest.approx(72.247, abs=1e-3)
    assert ac.phred_from_quantile(ac.MAX_FLOAT32_QUANTILE) == pytest.approx(
        ac.MAX_REPRESENTABLE_PHRED, abs=1e-6
    )
    assert ac.phred_from_quantile(0.0) == 0.0
    # Saturation is an absence of information, so it raises the "unknown" type, not ValueError.
    with pytest.raises(ac.AtlasNotScored):
        ac.phred_from_quantile(1.0)
    with pytest.raises(ValueError):
        ac.phred_from_quantile(1.5)
    # 50 must not be reachable as a magic clamp any more.
    assert ac.phred_from_quantile(0.99999) == pytest.approx(50.0, abs=1e-6), (
        "0.99999 really is Phred 50 — the point is that nothing *above* it is also 50"
    )
    assert ac.phred_from_quantile(0.999999) == pytest.approx(60.0, abs=1e-6)


def test_the_property_withholds_where_the_function_refuses():
    """`VariantScore.phred` returns `None` on saturation instead of propagating the refusal.

    A verdict function with several arms owes a reason function with the same arms
    (`@answered-is-not-absent`): the property is the verdict and returns the third state, while
    `phred_from_quantile` is the reason and says why.
    """
    saturated = ac.VariantScore("AVI_SCORE", raw=(4.626,), quantile=(1.0,), shape=(1, 1))
    assert saturated.phred is None


def test_variant_score_withholds_phred_for_a_multi_valued_block():
    """367 splice-track values have no single Phred, and `None` says so rather than picking one."""
    scalar = ac.VariantScore("AVI_SCORE", raw=(-0.038,), quantile=(0.2174,), shape=(1, 1))
    assert scalar.phred == pytest.approx(1.0646, abs=1e-3)
    wide = ac.VariantScore("CHIP_TF", raw=(0.1, 0.2), quantile=(0.5, 0.6), shape=(1, 2))
    assert wide.phred is None
    unscored = ac.VariantScore("AVI_SCORE", raw=(-0.038,), quantile=None, shape=(1, 1))
    assert unscored.phred is None


def test_scorer_filter_builds_the_aip160_string():
    assert ac.scorer_filter() == ""
    assert ac.scorer_filter("AVI_SCORE") == 'scores.variant_scorer.name = "AVI_SCORE"'
    assert ac.scorer_filter("AVI_SCORE", "CHIP_TF") == (
        'scores.variant_scorer.name = "AVI_SCORE" OR scores.variant_scorer.name = "CHIP_TF"'
    )


# ── the error contract ──────────────────────────────────────────────────────────────────────────


@pytest.fixture
def no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neutralize the retry layer's backoff: the attempt *count* is the contract, not the wall-clock.

    Upstream's backoff is 1s doubling to a 60s cap, so a retryable status exhausting five attempts
    would otherwise sleep up to fifteen seconds per case. `tenacity` sleeps through `time.sleep`,
    resolved at call time, which is the same neutralizer `test_client_exception_contract.py` uses.
    """
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)


class _RpcError(grpc.RpcError):
    def __init__(self, code, details):
        self._code, self._details = code, details

    def code(self):
        return self._code

    def details(self):
        return self._details


class _WithTrailer(_RpcError):
    def __init__(self, code: grpc.StatusCode, trailer: bytes) -> None:
        super().__init__(code, "server explanation")
        self._trailer = trailer

    def trailing_metadata(self) -> tuple[tuple[str, bytes], ...]:
        return (("grpc-status-details-bin", self._trailer),)


def _detail(payload: bytes, type_url: str = "type.googleapis.com/google.rpc.ErrorInfo") -> bytes:
    # One short google.rpc.Status.details entry (field 3). The Atlas extra includes
    # protobuf's Any but no generated classes for the two google.rpc messages.
    detail = any_pb2.Any(type_url=type_url, value=payload).SerializeToString()
    assert len(detail) < 128
    return b"\x1a" + bytes([len(detail)]) + detail


# S285's observed ErrorInfo.reason (field 1) and domain (field 2).
_INVALID_KEY = b"\x0a\x0fAPI_KEY_INVALID\x12\x0egoogleapis.com"


@pytest.mark.parametrize("code", [grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.UNAVAILABLE])
def test_credential_reason_overrides_status(code: grpc.StatusCode) -> None:
    trailer = _detail(b"", "type.googleapis.com/google.rpc.Help") + _detail(_INVALID_KEY)
    error = _WithTrailer(code, trailer)
    translated = ac._translate(error, variant="SNV")
    assert isinstance(translated, ac._AtlasCredentialRejected)
    assert isinstance(translated, ac.AtlasRefused)
    assert "server explanation" in str(translated)
    assert not ac._retryable(error)


def _error_info(reason: str, domain: str = "googleapis.com") -> bytes:
    """An `ErrorInfo` in the shape S285 recorded: reason (field 1), then domain (field 2)."""
    return b"".join(bytes([tag, len(text)]) + text.encode() for tag, text in ((0x0A, reason), (0x12, domain)))


#: Google's published reasons for a denied API key, written out here so the test is not the code's own set.
_PUBLISHED_KEY_REASONS = {
    "API_KEY_INVALID",
    *(
        f"API_KEY_{limit}_BLOCKED"
        for limit in ("SERVICE", "HTTP_REFERRER", "IP_ADDRESS", "ANDROID_APP", "IOS_APP")
    ),
}


def test_the_key_reasons_are_the_published_ones() -> None:
    assert ac._KEY_REJECTIONS == _PUBLISHED_KEY_REASONS
    assert _error_info("API_KEY_INVALID") == _INVALID_KEY


@pytest.mark.parametrize("reason", sorted(_PUBLISHED_KEY_REASONS))
def test_each_key_reason_is_read_and_carried(reason: str) -> None:
    error = _WithTrailer(grpc.StatusCode.PERMISSION_DENIED, _detail(_error_info(reason)))
    translated = ac._translate(error, variant="SNV")
    assert isinstance(translated, ac._AtlasCredentialRejected)
    assert translated.reason == reason


@pytest.mark.parametrize(
    "info",
    [
        *(
            _error_info(r)
            for r in ("SERVICE_DISABLED", "BILLING_DISABLED", "CONSUMER_SUSPENDED", "SOMETHING_NEW")
        ),
        _error_info("API_KEY_SERVICE_BLOCKED", domain="example.org"),
    ],
)
def test_a_reason_not_about_the_key_stays_a_refusal(info: bytes) -> None:
    error = _WithTrailer(grpc.StatusCode.PERMISSION_DENIED, _detail(info))
    assert type(ac._translate(error, variant="SNV")) is ac.AtlasRefused


def test_unauthenticated_rejects_the_credential_without_a_trailer() -> None:
    error = _RpcError(grpc.StatusCode.UNAUTHENTICATED, "")
    translated = ac._translate(error, variant="SNV")
    assert isinstance(translated, ac._AtlasCredentialRejected)
    assert translated.reason == "UNAUTHENTICATED"
    assert not ac._retryable(error)


@pytest.mark.parametrize(
    "trailer",
    [
        b"\xff",
        _detail(b"\x0a\xff"),
        _detail(_INVALID_KEY, "google.rpc.ErrorInfo"),  # No URL prefix or slash.
        _detail(_INVALID_KEY, "type.googleapis.com/other.ErrorInfo"),
        _detail(b"\x12\x0fAPI_KEY_INVALID"),
    ],
)
def test_bad_or_unrelated_credential_trailer_keeps_the_status(trailer: bytes) -> None:
    refused = _WithTrailer(grpc.StatusCode.INVALID_ARGUMENT, trailer)
    assert type(ac._translate(refused, variant="SNV")) is ac.AtlasRefused
    assert ac._retryable(_WithTrailer(grpc.StatusCode.UNAVAILABLE, trailer))


def test_credential_words_alone_do_not_identify_a_bad_key() -> None:
    error = _RpcError(grpc.StatusCode.INVALID_ARGUMENT, "API key not valid. Please pass a valid API key.")
    assert type(ac._translate(error, variant="SNV")) is ac.AtlasRefused


@pytest.mark.network
def test_live_atlas_rejects_a_made_up_credential() -> None:
    client = ac.connect("rm756-not-a-real-api-key")
    with pytest.raises(ac._AtlasCredentialRejected):
        client.score_variant(*next(iter(BULK_AVI)), scorers=("AVI_SCORE",))


class _RaisingStub:
    def __init__(self, error):
        self._error = error

    def GetDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        raise self._error

    def ListVariantScoresMetadata(self, request, metadata=None):  # camelCase: the proto's own method name
        raise self._error


@pytest.mark.parametrize(
    ("code", "details", "expected"),
    [
        # On an SNV, which the precomputed set covers, UNIMPLEMENTED is the method missing (RM361).
        (grpc.StatusCode.UNIMPLEMENTED, "Operation is not implemented", ac.AtlasRetired),
        (
            grpc.StatusCode.INVALID_ARGUMENT,
            "reference base does not match the expected reference base: G.",
            ac.AtlasRefMismatch,
        ),
        (grpc.StatusCode.INVALID_ARGUMENT, "Request contains an invalid argument.", ac.AtlasRefused),
        (grpc.StatusCode.UNAVAILABLE, "connection refused", ac.AtlasUnavailable),
        (grpc.StatusCode.DEADLINE_EXCEEDED, "", ac.AtlasUnavailable),
        (grpc.StatusCode.RESOURCE_EXHAUSTED, "quota", ac.AtlasUnavailable),
        (grpc.StatusCode.PERMISSION_DENIED, "bad key", ac.AtlasRefused),
    ],
)
def test_every_transport_error_becomes_this_modules_contract(code, details, expected, no_backoff):
    """No `grpc.RpcError` reaches a caller, and each arm lands on the type its remedy needs.

    The three remedies are genuinely different — retry, fix the request, or accept that the answer
    does not exist — so collapsing them into one exception type would make the client's word
    useless (`@client-exception-contract`).
    """
    client = ac.AtlasClient(_RaisingStub(_RpcError(code, details)), api_key="x")
    with pytest.raises(expected) as caught:
        client.score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert not isinstance(caught.value, grpc.RpcError)
    if details:
        assert details.split(":")[0][:20] in str(caught.value), "the server's own words are dropped"


def test_unimplemented_on_an_indel_is_not_scored_and_is_never_retried(no_backoff):
    """The indel arm of UNIMPLEMENTED, and the SNV arm's `AtlasRetired` asked exactly once (RM361)."""
    calls: list[str] = []

    class _Counting(_RaisingStub):
        def GetDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
            calls.append(request.variant.alternate_bases)
            raise self._error

    client = ac.AtlasClient(
        _Counting(_RpcError(grpc.StatusCode.UNIMPLEMENTED, "not implemented")), api_key="x"
    )
    with pytest.raises(ac.AtlasNotScored):
        client.score_variant("chr22", 1, "AC", "A")
    with pytest.raises(ac.AtlasRetired):
        client.score_variant("chr22", 1, "A", "C")
    assert calls == ["A", "C"]


def test_not_scored_is_not_a_refusal():
    """An indel is unknown, not rejected — the two must not share a handler.

    `AtlasNotScored` deriving from `AtlasRefused` would let `except AtlasRefused` swallow it, and a
    caller would then record "no score" for a variant the service never claimed to have scored.
    """
    assert not issubclass(ac.AtlasNotScored, ac.AtlasRefused)
    assert issubclass(ac.AtlasRefMismatch, ac.AtlasRefused)
    assert issubclass(ac.AtlasNotScored, ac.AtlasError)


def test_handler_order_is_not_load_bearing_by_accident():
    """`AtlasRefMismatch` is a subclass, so an `except` ladder that catches its parent first hides it.

    Enumerated here rather than left to a reviewer, because a subclass makes a caller's handler
    *order* load-bearing (`@client-exception-contract`), and this is the one place the shape is
    documented.
    """
    ladder = (
        ac.AtlasRefMismatch,
        ac._AtlasCredentialRejected,
        ac.AtlasRefused,
        ac.AtlasNotScored,
        ac.AtlasUnavailable,
    )
    for i, earlier in enumerate(ladder):
        for later in ladder[i + 1 :]:
            # A later arm that is a *subclass* of an earlier one can never be reached: the earlier
            # `except` swallows it. The reverse — an earlier arm being the subclass — is exactly
            # what a correct ladder looks like, which is why this is one-directional.
            assert not issubclass(later, earlier), (
                f"{later.__name__} is unreachable: {earlier.__name__} catches it first"
            )


# ── the live leg ────────────────────────────────────────────────────────────────────────────────


@live
def test_the_api_reproduces_the_downloaded_file():
    """The 88.5 GB artifact is the API's float32 printed to five decimals — the § 6.3 finding.

    If this ever fails, the two surfaces have diverged and every claim in § 6.4 about them being
    one source needs re-measuring.
    """
    client = ac.connect(API_KEY)
    for (chrom, pos, ref, alt), (raw, phred) in BULK_AVI.items():
        (block,) = client.score_variant(chrom, pos, ref, alt, scorers=("AVI_SCORE",))
        assert block.scorer == "AVI_SCORE"
        assert block.raw is not None and block.raw[0] == pytest.approx(raw, abs=5e-6)
        assert block.phred == pytest.approx(phred, abs=1e-4)


@live
def test_an_indel_is_unknown_and_a_wrong_ref_is_a_finding():
    """The two refusals that separate the Atlas from a local file lookup.

    A file simply misses on both; the service distinguishes "not scored" from "your REF is wrong"
    and names the real base for the second.
    """
    client = ac.connect(API_KEY)
    with pytest.raises(ac.AtlasNotScored):
        client.score_variant("chr22", 36201698, "AC", "A", scorers=("AVI_SCORE",))
    with pytest.raises(ac.AtlasRefMismatch, match="G"):
        client.score_variant("chr22", 36200000, "A", "T", scorers=("AVI_SCORE",))


@live
def test_the_api_saturates_where_the_download_still_has_a_value():
    """The one place the two surfaces are **not** one source — measured, not assumed.

    `chr22:30339156 C>A` is `PHRED 84.10132` in the published artifact. `calibrated_scores` is a
    float32, so the API returns exactly 1.0 and the rank is gone; `raw_score` still agrees. About
    1,300 rows genome-wide, and they are the highest-impact ones, which is why this is a test and
    not a footnote.
    """
    client = ac.connect(API_KEY)
    (block,) = client.score_variant("chr22", 30339156, "C", "A", scorers=("AVI_SCORE",))
    assert block.raw is not None and block.raw[0] == pytest.approx(4.626, abs=1e-3)
    assert block.quantile == (1.0,), "if this stops saturating, the wire format widened"
    assert block.phred is None, "a saturated quantile has no Phred to report"


@live
def test_the_scorer_roster_is_a_superset_of_what_is_downloadable():
    """Every published artifact corresponds to a scorer, and the roster carries more than three.

    Asserted as a subset relation rather than a count: a count would break on the next scorer they
    add, which is not a regression (`@registry-completeness` — equality over a walked set where one
    is owed, a relation where the roster is someone else's).
    """
    names = set(ac.connect(API_KEY).scorer_names())
    downloadable = {"AVI_SCORE", "AVI_SCORE_FEATURE_IMPORTANCE"}
    assert downloadable <= names
    assert {"CHIP_TF", "SPLICE_SITES", "SPLICE_SITE_USAGE", "SPLICE_JUNCTIONS"} <= names
    assert len(names) > len(downloadable), "the API would add nothing over the files"


# ── the interval RPC (RM194's blocker, cleared) ─────────────────────────────────────────────────


def test_the_interval_filter_builds_both_clauses_and_ands_them():
    """Scorers and genes are two ORs joined by an AND, and the parentheses matter.

    The filter is a *string*, so it is the one piece of an interval request a hand-built client has
    to know rather than derive from the protos — which makes it worth pinning here rather than
    discovering against the live service.
    """
    assert ac.interval_filter(scorers=("AVI_SCORE",)) == '(scores.variant_scorer.name = "AVI_SCORE")'
    assert ac.interval_filter(gene_names=("HFE",)) == ('(scores.metadata.gene_scorers.metadata.name = "HFE")')
    both = ac.interval_filter(scorers=("RNA_SEQ",), gene_names=("HFE", "TFR2"))
    assert both == (
        '(scores.variant_scorer.name = "RNA_SEQ") AND '
        '(scores.metadata.gene_scorers.metadata.name = "HFE" OR '
        'scores.metadata.gene_scorers.metadata.name = "TFR2")'
    )
    assert ac.interval_filter() == ""


def test_an_unfiltered_interval_is_refused_before_it_is_sent():
    """Unfiltered is not slow, it fails — 43 MB for 32 bp against a 4 MB receive limit.

    Refused locally so the caller gets the knob to turn rather than a transport error about a
    message size, which is `RESOURCE_EXHAUSTED` and reads like a quota problem.
    """
    client = ac.AtlasClient(_RaisingStub(_RpcError(grpc.StatusCode.UNKNOWN, "")), api_key="x")
    with pytest.raises(ac.AtlasRefused, match="needs a filter"):
        client.score_interval("chr22", 20002001, 20002033)


def test_the_interval_carries_a_real_strand_member_rather_than_the_proto_default():
    """`Strand` has no zero member, and that single fact is what made this RPC look unreachable.

    `STRAND_UNSPECIFIED = 0` is the proto3 default, so an `Interval` that omits `strand` goes on the
    wire with a value the server rejects — as a bare `INVALID_ARGUMENT` naming no field. The
    blueprint attributed the failure to the missing `x-goog-fieldmask` and to 32 bp chunking;
    measurement refuted both. Asserted on the constructed message rather than against the service,
    so the regression is caught offline.
    """
    interval = ac._interval("chr22", 20002000, 20002032)
    assert interval.strand != 0, "the proto3 default is STRAND_UNSPECIFIED and the server refuses it"
    assert interval.strand == dna_model_pb2.STRAND_UNSTRANDED
    assert (interval.start, interval.end) == (20002000, 20002032)


def test_the_interval_request_converts_from_one_based_to_the_protos_zero_based_start():
    """Two coordinate conventions in one proto file, reconciled at this boundary.

    `Variant.position` is the 1-based VCF position; `Interval.start` is 0-based. A caller passing VCF
    positions throughout is what `@start-1based` asks for, so the `-1` lives here and exactly here —
    and a single-base interval cannot reveal an off-by-one, which is why this asserts on a width.
    """
    captured = {}

    class _Recorder:
        def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
            captured["interval"] = request.interval
            captured["filter"] = request.filter
            return atlas_service_pb2.ListDenseVariantScoresResponse()

    client = ac.AtlasClient(_Recorder(), api_key="x")
    assert client.score_interval("chr22", 20002001, 20002032, scorers=("AVI_SCORE",)) == ()
    assert captured["interval"].start == 20002000, "1-based 20002001 is 0-based 20002000"
    assert captured["interval"].end == 20002032
    assert captured["filter"] == '(scores.variant_scorer.name = "AVI_SCORE")'


def test_pagination_follows_the_token_rather_than_assuming_a_page_size():
    """A 1,024 bp interval comes back as 512 scores plus a token, and the token is what decides.

    Pinned against a fake that hands out two pages, because the alternative — stopping at
    `OBSERVED_PAGE_SIZE` — would silently truncate the day the server changed its page size, and a
    truncated interval is indistinguishable from a sparsely-scored one.
    """

    def _entry(position: int):
        entry = atlas_service_pb2.DenseVariantScores()
        entry.variant.chromosome = "chr22"
        entry.variant.position = position
        entry.variant.reference_bases = "A"
        entry.variant.alternate_bases = "T"
        block = entry.scores.add()
        block.variant_scorer.name = "AVI_SCORE"
        block.scores = struct.pack("<f", 0.5)
        block.calibrated_scores = struct.pack("<f", 0.75)
        return entry

    class _Paged:
        def __init__(self):
            self.tokens = []

        def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
            self.tokens.append(request.page_token)
            response = atlas_service_pb2.ListDenseVariantScoresResponse()
            if not request.page_token:
                response.variant_scores.append(_entry(1))
                response.next_page_token = "more"
            else:
                response.variant_scores.append(_entry(2))
            return response

    stub = _Paged()
    out = ac.AtlasClient(stub, api_key="x").score_interval("chr22", 1, 33, scorers=("AVI_SCORE",))
    assert stub.tokens == ["", "more"], "the second call must carry the token from the first"
    assert [s.position for s in out] == [1, 2]
    assert out[0].scores[0].raw == pytest.approx((0.5,))
    assert out[0].scores[0].phred == pytest.approx(6.0206, abs=1e-3)


@live
def test_the_interval_rpc_answers_on_the_two_package_tier():
    """The claim RM194 needed and the blueprint could not make: this RPC is reachable hand-built.

    32 bp of chr22 is 96 variants — three ALTs at each of 32 positions — and the count is derived
    from the width rather than quoted, so a re-run against a different window still checks the
    relationship instead of a number.
    """
    client = ac.connect(API_KEY)
    width = 32
    scores = client.score_interval("chr22", 20002001, 20002000 + width, scorers=("AVI_SCORE",))
    assert len(scores) == width * 3, "three ALTs per position"
    assert {s.chrom for s in scores} == {"chr22"}
    assert min(s.position for s in scores) == 20002001, "the 0-based conversion is off by one"
    assert all(s.scores and s.scores[0].scorer == "AVI_SCORE" for s in scores)


@live
def test_the_field_mask_is_a_bandwidth_choice_and_not_a_requirement():
    """Measured rather than assumed: the same interval answers identically with and without it.

    The blueprint recorded the mask as one of two reasons hand-built requests failed. It is neither
    — asserted as **equality of the answers**, because "both succeeded" would pass even if the
    unmasked call quietly returned less.
    """
    client = ac.connect(API_KEY)
    masked = client.score_interval("chr22", 20002001, 20002032, scorers=("AVI_SCORE",))
    plain = client.score_interval("chr22", 20002001, 20002032, scorers=("AVI_SCORE",), field_mask=False)
    assert [(s.position, s.ref, s.alt) for s in masked] == [(s.position, s.ref, s.alt) for s in plain]


@live
def test_an_interval_wider_than_one_page_is_followed_to_the_end():
    """1,024 bp is 3,072 variants and the server pages at 512 — so the token has to be followed.

    The other half of the chunking claim: 32 bp sub-intervals are the SDK's parallelism strategy,
    not a protocol requirement. A 1,024 bp request is legal and simply arrives in pages.
    """
    client = ac.connect(API_KEY)
    width = 1024
    scores = client.score_interval("chr22", 20002001, 20002000 + width, scorers=("AVI_SCORE",))
    assert len(scores) > ac.OBSERVED_PAGE_SIZE, "this interval must span more than one page"
    assert len(scores) == width * 3
    assert len({(s.position, s.alt) for s in scores}) == len(scores), "a page was repeated"


@pytest.mark.parametrize(
    ("given", "expected"),
    [("22", "chr22"), ("chr22", "chr22"), ("CHR22", "CHR22"), ("X", "chrX"), (" 22 ", "chr22")],
)
def test_a_bare_contig_reaches_the_wire_in_the_spelling_the_service_wants(given, expected) -> None:
    """The regression for a bug **only the live leg could produce**, now pinned offline.

    A stub answers whatever it is asked, so every offline test here passed while `expression` sent
    `22` and the real service replied `NOT_FOUND: Chromosome 22 not found`. The fix is that the
    client owns the spelling — it already owns the 0-based/1-based conversion for exactly this
    reason — and the guard has to assert what goes **onto the request**, not what comes back, because
    what comes back is the fixture's own opinion.

    `CHR22` is left alone deliberately: the check is a prefix test, not a case normalizer, and
    inventing a canonical case would be this workspace rewriting a source's own token.
    """

    class _Recording:
        def __init__(self):
            self.seen = None

        def ListDenseVariantScores(self, request, metadata=None):  # the proto's own method name
            self.seen = request.interval.chromosome
            return atlas_service_pb2.ListDenseVariantScoresResponse()

    stub = _Recording()
    ac.AtlasClient(stub, api_key="x").score_interval(given, 1, 33, scorers=("AVI_SCORE",))
    assert stub.seen == expected


def test_both_rpcs_normalise_the_contig_and_not_just_the_one_that_broke() -> None:
    """`score_variant` was never the reported failure, and fixing only the reported one is how a
    normalizer ends up applied on one side (`@one-normalizer-two-spellings`)."""

    class _Recording:
        def __init__(self):
            self.seen = None

        def GetDenseVariantScores(self, request, metadata=None):  # the proto's own method name
            self.seen = request.variant.chromosome
            return atlas_service_pb2.DenseVariantScores()

    stub = _Recording()
    ac.AtlasClient(stub, api_key="x").score_variant("7", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert stub.seen == "chr7"


def test_a_token_on_an_exactly_full_final_page_does_not_send_a_seventh_request():
    """The upstream AIP-158 bug, pinned offline so it cannot come back as a live-only surprise.

    Measured against the real service on 2026-09-10: a 1,000 bp interval (3,000 variants, a short
    last page) correctly omits the token, while 1,024 bp (3,072 — exactly six pages of 512) carries
    one on the **last** page, and the seventh request comes back `INVALID_ARGUMENT`. The SDK's loop
    has the same shape and never trips only because it sends 32 bp sub-intervals, which cannot fill
    a page.

    The fake here reproduces exactly that: a full page, covering the whole requested interval, plus
    a token. A client that trusts the token alone makes a second call — which is the assertion.
    """

    class _LyingServer:
        def __init__(self):
            self.calls = 0

        def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
            self.calls += 1
            response = atlas_service_pb2.ListDenseVariantScoresResponse()
            if self.calls == 1:
                # The whole interval, in one page, and a token that should not be here.
                for position in range(1, 5):
                    entry = response.variant_scores.add()
                    entry.variant.chromosome = "chr22"
                    entry.variant.position = position
                    entry.variant.reference_bases = "A"
                    entry.variant.alternate_bases = "T"
                response.next_page_token = "this token is a lie"
            return response

    stub = _LyingServer()
    out = ac.AtlasClient(stub, api_key="x").score_interval("chr22", 1, 4, scorers=("AVI_SCORE",))

    assert stub.calls == 1, "the walk must stop once the requested interval is covered"
    assert [s.position for s in out] == [1, 2, 3, 4]


# ── RM280: one retry layer, ours, reading the house floor ───────────────────────────────────────

#: The vendored service config, read as bytes on disk rather than through the client, so a test
#: pinning the client against it compares two independent readings.
VENDORED = json.loads(ac.SERVICE_CONFIG_PATH.read_text())
UPSTREAM_RETRY = VENDORED["methodConfig"][0]["retryPolicy"]


class _CountingStub:
    """Fails every RPC with one status and counts how many times each was asked."""

    def __init__(self, code):
        self.code = code
        self.calls: dict[str, int] = {}

    def _fail(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1
        raise _RpcError(self.code, "fake")

    def GetDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        self._fail("GetDenseVariantScores")

    def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        self._fail("ListDenseVariantScores")

    def ListVariantScoresMetadata(self, request, metadata=None):  # camelCase: the proto's own method name
        self._fail("ListVariantScoresMetadata")


def _is_retryable_per_translate(code) -> bool:
    """What `_translate` says about a status — the classification the retry layer must follow."""
    translated = ac._translate(_RpcError(code, ""), variant="")
    # A retired method is could-not-ask and permanent: never retried (RM361).
    return isinstance(translated, ac.AtlasUnavailable) and not isinstance(translated, ac.AtlasRetired)


@pytest.mark.parametrize(
    "code", [c for c in grpc.StatusCode if c is not grpc.StatusCode.OK], ids=lambda c: c.name
)
def test_every_status_translate_calls_retryable_is_retried_and_no_other(code, no_backoff, monkeypatch):
    """The retry set is `_translate`'s `AtlasUnavailable` arm, derived rather than restated beside it.

    Walked over **every** status code, so a code moved between arms moves the retry with it. Before
    RM280 `INTERNAL` was classified retryable and nothing retried it: upstream's service config
    retries three codes, and the client's own contract named four.
    """
    monkeypatch.setenv(RETRY_ATTEMPTS_ENV, "")
    stub = _CountingStub(code)
    with pytest.raises(ac.AtlasError):
        ac.AtlasClient(stub, api_key="x").score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    expected = retry_attempts(ac.RETRY_DEFAULT_ATTEMPTS) if _is_retryable_per_translate(code) else 1
    assert stub.calls == {"GetDenseVariantScores": expected}


def test_internal_is_retried_because_translate_calls_it_retryable(no_backoff, monkeypatch):
    """The named case of the gap: `INTERNAL` is `AtlasUnavailable`, and it is now asked again."""
    monkeypatch.setenv(RETRY_ATTEMPTS_ENV, "")
    assert _is_retryable_per_translate(grpc.StatusCode.INTERNAL)
    stub = _CountingStub(grpc.StatusCode.INTERNAL)
    with pytest.raises(ac.AtlasUnavailable):
        ac.AtlasClient(stub, api_key="x").score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert stub.calls["GetDenseVariantScores"] == ac.RETRY_DEFAULT_ATTEMPTS > 1


def test_all_three_rpcs_go_through_the_retry_layer(no_backoff, monkeypatch):
    """One retried method, three callers — and each caller still translates after the last attempt."""
    monkeypatch.setenv(RETRY_ATTEMPTS_ENV, "")
    stub = _CountingStub(grpc.StatusCode.UNAVAILABLE)
    client = ac.AtlasClient(stub, api_key="x")
    for call in (
        lambda: client.score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",)),
        lambda: client.score_interval("chr22", 1, 33, scorers=("AVI_SCORE",)),
        client.scorer_names,
    ):
        with pytest.raises(ac.AtlasUnavailable) as caught:
            call()
        assert isinstance(caught.value.__cause__, grpc.RpcError), "the transport error is the cause"
    n = ac.RETRY_DEFAULT_ATTEMPTS
    assert stub.calls == {
        "GetDenseVariantScores": n,
        "ListDenseVariantScores": n,
        "ListVariantScoresMetadata": n,
    }


@pytest.mark.parametrize(("configured", "expected"), [("", 5), ("2", 5), ("1", 5), ("0", 5), ("8", 8)])
def test_the_attempt_count_follows_the_house_floor(configured, expected, no_backoff, monkeypatch):
    """`JUST_DNA_HTTP_RETRY_ATTEMPTS` reaches this client like every other (`@retry-attempt-floor`).

    The disabling and low values are run, not read (`@off-switch-needs-a-probe`): the knob is a floor,
    so `1`, `2` and `0` leave upstream's five in place, and `8` raises it to eight. Under grpc's own
    retry the service config capped attempts at five and no environment variable could reach it.
    """
    monkeypatch.setenv(RETRY_ATTEMPTS_ENV, configured)
    stub = _CountingStub(grpc.StatusCode.UNAVAILABLE)
    with pytest.raises(ac.AtlasUnavailable):
        ac.AtlasClient(stub, api_key="x").score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert stub.calls == {"GetDenseVariantScores": expected}


def test_the_retry_policy_is_upstreams_budget_under_the_house_floor():
    """Default attempts and backoff are the vendored config's numbers, read off the file independently."""
    assert ac.RETRY_DEFAULT_ATTEMPTS == UPSTREAM_RETRY["maxAttempts"] == 5
    policy = ac.AtlasClient._call.retry
    assert isinstance(policy.stop, attempt_floor)
    assert policy.stop.default == UPSTREAM_RETRY["maxAttempts"]
    assert policy.wait.multiplier == float(UPSTREAM_RETRY["initialBackoff"].removesuffix("s"))
    assert policy.wait.max == float(UPSTREAM_RETRY["maxBackoff"].removesuffix("s"))
    assert policy.wait.exp_base == UPSTREAM_RETRY["backoffMultiplier"]


def test_grpcs_own_retry_is_off_in_the_options_the_channel_gets():
    """Two retry layers multiply (5 x N), they do not floor — so grpc's is switched off, twice over.

    `grpc.enable_retries = 0` disables the channel's retry machinery, and the service config the
    channel receives carries no `retryPolicy`, so neither a grpc default flip nor a dropped option
    re-enables it silently. The per-attempt `timeout` is kept: it is a deadline, not a retry.
    """
    options = dict(ac.channel_options())
    assert options["grpc.enable_retries"] == 0
    config = json.loads(options["grpc.service_config"])
    assert [m for m in config["methodConfig"] if "retryPolicy" in m] == []
    assert [m.get("timeout") for m in config["methodConfig"]] == [
        m.get("timeout") for m in VENDORED["methodConfig"]
    ]
    assert [m["name"] for m in config["methodConfig"]] == [m["name"] for m in VENDORED["methodConfig"]]


def test_connect_hands_the_channel_those_options(monkeypatch):
    """Probed at the outermost caller (`@off-switch-needs-a-probe`), since that is what a host calls."""
    seen: dict = {}

    def fake_secure_channel(address, credentials, options=None):
        seen["options"] = options
        return object()

    class _Ready:
        def result(self, timeout):
            return None

    monkeypatch.setattr(ac.grpc, "secure_channel", fake_secure_channel)
    monkeypatch.setattr(ac.grpc, "channel_ready_future", lambda channel: _Ready())
    monkeypatch.setattr(ac.atlas_service_pb2_grpc, "AtlasServiceStub", lambda channel: object())
    ac.connect("x")
    assert tuple(seen["options"]) == tuple(ac.channel_options())
    assert dict(seen["options"])["grpc.enable_retries"] == 0


class _FlakyStub:
    """Fails `failures` times with a retryable status, then answers with no scores."""

    def __init__(self, failures: int):
        self.calls = 0
        self._failures = failures

    def GetDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        self.calls += 1
        if self.calls <= self._failures:
            raise _RpcError(grpc.StatusCode.UNAVAILABLE, "flap")
        return atlas_service_pb2.DenseVariantScores()


def test_the_gate_counts_every_attempt_not_every_call(no_backoff):
    """RM307: `spent` is one per upstream attempt, so a host metering egress sees the retries too (S95)."""
    stub = _FlakyStub(failures=2)
    client = ac.AtlasClient(stub, api_key="x")
    client.score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert stub.calls == 3
    assert client.gate.spent == stub.calls


def test_an_injected_gate_is_the_one_waited_on_and_can_be_shared():
    """Two clients handed one gate draw slots from it, spaced by its interval, on its clock."""
    now = [0.0]
    slept: list[float] = []

    def sleeper(seconds: float) -> None:
        slept.append(seconds)
        now[0] += seconds

    gate = PacingGate(interval=2.0, clock=lambda: now[0], sleeper=sleeper)
    first = ac.AtlasClient(_FlakyStub(failures=0), api_key="x", gate=gate)
    second = ac.AtlasClient(_FlakyStub(failures=0), api_key="x", gate=gate)
    first.score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    second.score_variant("chr1", 10001, "T", "A", scorers=("AVI_SCORE",))
    assert first.gate is second.gate is gate
    assert gate.spent == 2
    assert slept == [2.0]


def test_the_default_interval_is_the_measured_zero():
    """Stated, not defaulted: ALPHAGENOME_ATLAS.md § 6.7 found no throttle up to 21 calls/s."""
    assert ac.ATLAS_REQUEST_INTERVAL == 0.0
    assert ac.AtlasClient(_FlakyStub(failures=0), api_key="x").gate.interval == ac.ATLAS_REQUEST_INTERVAL


# ── RM566 (S210): the interval is read page by page, and a run over the cap stops where it passes it ──


class _PagedRpc:
    """The list RPC, `pages` pages of `per_page` scored positions from 6:1, so the real walk runs.

    Every third position scores 0.001, for `min_score` to drop; the rest score 0.5. `fail_at` is the page
    whose request the service refuses outright."""

    def __init__(self, pages: int, per_page: int, *, fail_at: int | None = None) -> None:
        self.pages, self.per_page, self.fail_at = pages, per_page, fail_at
        self.served = 0

    def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        page = int(request.page_token or 0)
        if page == self.fail_at:
            raise _Refusal()
        self.served += 1
        response = atlas_service_pb2.ListDenseVariantScoresResponse()
        for number in range(page * self.per_page, (page + 1) * self.per_page):
            entry = response.variant_scores.add()
            entry.variant.chromosome, entry.variant.position = "chr6", number + 1
            entry.variant.reference_bases, entry.variant.alternate_bases = "G", "A"
            block = entry.scores.add()
            block.variant_scorer.name = "RNA_SEQ"
            block.shape.extend([1, 2])
            block.scores = struct.pack("<2f", *([0.001 if number % 3 == 0 else 0.5] * 2))
            gene = block.metadata.add().gene_scorers.metadata.add()
            gene.gene_id, gene.name = "ENSG00000010704.19", "HFE"
        if page + 1 < self.pages:
            response.next_page_token = str(page + 1)
        return response


class _Refusal(grpc.RpcError):
    def code(self):
        return grpc.StatusCode.INVALID_ARGUMENT

    def details(self):
        return "refused"


def _expression_spec(tmp_path: Path) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        'schema_version: "1.0"\nmodule:\n  name: paged\n  title: Paged\n  description: fixture\n'
        "  report_title: Paged\ngenome_build: GRCh38\n"
    )
    return spec


def _expression_run(spec: Path, rpc, **kw):
    args = {"chrom": "6", "start": 1, "end": 10_000, "declared_use": "non_commercial"}
    args.update(kw)
    return enrich_expression(
        spec, "HFE", client=ac.AtlasClient(rpc, api_key="x"), mane_cache=spec / "no-mane-lane", **args
    )


def test_a_run_over_the_cap_stops_at_the_page_that_passes_it(tmp_path: Path) -> None:
    """50 pages were all fetched and held before the refusal; the caller killed it at 8.9 GB."""
    rpc = _PagedRpc(50, 6)
    spec = _expression_spec(tmp_path)
    with pytest.raises(ExpressionError, match="over the 10 cap"):
        _expression_run(spec, rpc, max_rows=10)
    assert rpc.served == 2, "six rows a page: the second page passes ten"
    assert not (spec / "expression_effects.csv").exists()


def test_the_cap_counts_only_rows_that_would_be_kept(tmp_path: Path) -> None:
    """After `min_score`, and after what the file already records: a run that fits must not be refused."""
    spec = _expression_spec(tmp_path)
    rpc = _PagedRpc(5, 6)
    first = _expression_run(spec, rpc, min_score=0.1, max_rows=20)
    assert rpc.served == 5
    assert (first.candidates, first.written, first.withheld) == (30, 20, {"below_min_score": 10})
    again = _expression_run(spec, _PagedRpc(5, 6), min_score=0.1, max_rows=20)
    assert (again.written, again.withheld) == (0, {"below_min_score": 10, "already_recorded": 20})


def test_no_page_is_held_once_its_rows_are_read() -> None:
    """The memory half: when the walk asks for a page, the one before it has been handed over."""
    rpc = _PagedRpc(4, 6)
    pages = ac.AtlasClient(rpc, api_key="x").iter_interval("6", 1, 10_000, scorers=("RNA_SEQ",))
    assert rpc.served == 0
    for number, page in enumerate(pages, start=1):
        assert (rpc.served, len(page)) == (number, rpc.per_page)
    assert rpc.served == rpc.pages


def test_the_collected_form_is_the_pages_in_order() -> None:
    client = ac.AtlasClient(_PagedRpc(4, 6), api_key="x")
    scores = client.score_interval("6", 1, 10_000, scorers=("RNA_SEQ",))
    assert [score.position for score in scores] == list(range(1, 25))


def test_a_refusal_on_a_later_page_is_the_passs_own_error_and_writes_nothing(tmp_path: Path) -> None:
    spec = _expression_spec(tmp_path)
    with pytest.raises(ExpressionError, match="refused the query for HFE"):
        _expression_run(spec, _PagedRpc(4, 6, fail_at=2))
    assert not (spec / "expression_effects.csv").exists()


def test_a_gate_that_raises_stops_the_walk_between_pages() -> None:
    """The way a caller cancels: `wait()` runs before every attempt, and what it raises is not retried."""

    class _Cancelled(Exception):
        pass

    class _Gate(PacingGate):
        def wait(self) -> None:
            if rpc.served == 3:
                raise _Cancelled
            super().wait()

    rpc = _PagedRpc(50, 6)
    client = ac.AtlasClient(rpc, api_key="x", gate=_Gate(0.0))
    with pytest.raises(_Cancelled):
        client.score_interval("6", 1, 10_000, scorers=("RNA_SEQ",))
    assert rpc.served == 3


# ── RM659 (S255): the plan prices the window the client actually sends ──


class _EveryPositionRpc:
    """Answers three SNVs at every position of the proto interval it receives, the live Atlas's density.

    The expected side comes from the wire request, never from the pass's own arithmetic: the plan of a
    window must equal what a query of that window is answered with."""

    def ListDenseVariantScores(self, request, metadata=None):  # camelCase: the proto's own method name
        response = atlas_service_pb2.ListDenseVariantScoresResponse()
        for zero_based in range(request.interval.start, request.interval.end):
            for alt in "ACT":
                entry = response.variant_scores.add()
                entry.variant.chromosome, entry.variant.position = "chr6", zero_based + 1
                entry.variant.reference_bases, entry.variant.alternate_bases = "G", alt
        return response


@pytest.mark.parametrize(
    ("start", "end"),
    [(26092903, 26092923), (26092903, 26092903)],
    ids=["S255's 21-base HFE window", "one base"],
)
def test_the_plan_prices_the_window_the_query_is_answered_for(tmp_path: Path, start: int, end: int) -> None:
    spec = _expression_spec(tmp_path)
    plan = _expression_run(spec, _EveryPositionRpc(), start=start, end=end, plan_only=True)
    query = _expression_run(spec, _EveryPositionRpc(), start=start, end=end, write=False)
    assert plan.planned and query.candidates > 0
    assert plan.estimated_snvs == query.estimated_snvs == query.candidates
