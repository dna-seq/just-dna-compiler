"""Fetch the Atlas `.proto` sources and generate the gRPC bindings from them (RM192, RM196).

**The repository carries neither the sources nor the bindings, and that is the point.** Both are
upstream's, both are reproducible from a pinned commit, and a copy of somebody else's file in a
repository is a copy that goes stale silently. What is committed is the *pin* — a commit id and a
sha256 per file, below — which is what makes a fetch verifiable rather than merely convenient.

Three stages, and each has its own failure:

1. **Resolve.** `fetch_protos()` downloads the five files from `google-deepmind/alphagenome` at
   `UPSTREAM_COMMIT` and checks each against `UPSTREAM_SHA256`. A hash mismatch is a refusal, not a
   warning: the whole reason to pin a commit *and* a digest is that a commit id proves what git had
   and a digest proves what arrived.
2. **Generate.** `generate()` stages the sources under a private package path, rewrites their
   `import "…"` lines to match, and runs `protoc`. The rewrite is the safety property — see
   `STAGE_PREFIX`.
3. **Build.** `enricher/hatch_build.py` runs both at wheel-build time, so a released artifact
   carries the sources *and* the bindings even though the repository carries neither. The protos are
   git-ignored and deliberately **not** build-ignored.

Run it as `just-dna-enricher atlas generate`, or directly::

    uv run --with grpcio-tools python -m just_dna_enricher.atlas_protos

`grpcio-tools` is build-time only and lives in `[dev]`; the runtime needs `grpcio` and `protobuf`,
which is the claim RM192 rests on.
"""

import hashlib
import importlib.metadata
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

#: `…/enricher/src/just_dna_enricher/atlas_protos.py` → the package, then `src`.
_HERE = Path(__file__).resolve().parent
SRC_ROOT = _HERE.parent

#: The upstream commit the pins below were taken from. Apache-2.0, and the same tree the wheel
#: generates its own bindings from.
UPSTREAM_REPO = "google-deepmind/alphagenome"
UPSTREAM_COMMIT = "aa6fc8f6faadcb8c910fa2b85b57386fbd5c7b5d"
#: Three of upstream's four. `dna_model_service.proto` drives the *model* service and the Atlas
#: surface does not import it, so it is not fetched — a client that carries what it does not use is
#: a client whose dependency claim cannot be checked.
PROTOS = ("atlas_service.proto", "dna_model.proto", "tensor.proto")

#: Upstream's own retry/backoff policy, handed to the channel at connect time.
SERVICE_CONFIG_NAME = "grpc_service_config.json"

#: The licence the fetched files are under. Travels with them into the wheel, because a build
#: artifact carrying somebody's Apache-2.0 source carries their notice too.
#: Deliberately outside hatchling's `LICEN[CS]E*` glob, and the reason is metadata rather than a
#: name clash. Hatchling collects licence files for the **package's own** `License-File` metadata, so
#: a fetched file called `LICENSE` is both added twice (the build fails outright) and, worse,
#: advertised as `just-dna-enricher`'s licence — which it is not. This is upstream's notice,
#: travelling with upstream's source because Apache-2.0 requires it to.
LICENSE_NAME = "alphagenome_apache-2.0.txt"

#: Where each pinned file lives in that tree. Per file rather than one directory, because they are
#: not all in one: the protos and the service config sit under `src/alphagenome/protos/` and the
#: Apache-2.0 `LICENSE` is at the repository root. A single-directory assumption 404s on the licence,
#: which is how this was found.
UPSTREAM_PATHS = {
    "atlas_service.proto": "src/alphagenome/protos/atlas_service.proto",
    "dna_model.proto": "src/alphagenome/protos/dna_model.proto",
    "tensor.proto": "src/alphagenome/protos/tensor.proto",
    SERVICE_CONFIG_NAME: "src/alphagenome/protos/grpc_service_config.json",
    LICENSE_NAME: "LICENSE",
}

#: sha256 per file at `UPSTREAM_COMMIT`. **A commit id says what git had; a digest says what
#: arrived.** Both, because the fetch goes over HTTPS to a CDN and the pin is worth exactly what it
#: can be checked against — this is the same reason `SourceRow.license_sha256` exists.
UPSTREAM_SHA256 = {
    "atlas_service.proto": "037e8ca50171582db7bf63780e87cb37d8dfeb2c078573412bdd71c0d69f1ed9",
    "dna_model.proto": "cce623263fe102712673d79ed861a07388b9841ef8bf310edc9f0d9f1154f6d9",
    "tensor.proto": "07779023b2868377cbfc3c2ce96cd266ae425a0a1116aea755691c263d6238f7",
    SERVICE_CONFIG_NAME: "b0ec8e9ff7447a43f98a73822b23c243ef2bdd0063b0720362c9f82d80508d12",
    LICENSE_NAME: "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30",
}

#: Where the fetched sources land: **git-ignored, and deliberately not build-ignored.** The
#: repository stays free of somebody else's files while a released sdist or wheel carries them, so a
#: consumer building from source needs neither network nor this module's opinion about upstream.
PROTO_DIRNAME = "_atlas_protos"
PROTO_DIR = _HERE / PROTO_DIRNAME

#: Where the bindings land, and the import root their cross-imports resolve against.
OUT_DIR = _HERE / "generated"

#: The staged package directory, and it is deliberately **not** `alphagenome/protos`.
#:
#: protoc derives a binding's module path from the `.proto` file's path, and the generated modules
#: then import each other **absolutely** — stage the sources at upstream's own path and the bindings
#: become a package literally named `alphagenome`, which shadows the real wheel for anyone who has
#: both installed and fails with an import error far from its cause. Staging under the full package
#: path instead makes the cross-imports read
#: `from just_dna_enricher.generated._alphagenome_atlas_protos import …` — unambiguous,
#: unshadowable, and importable without a `sys.path` insertion.
#:
#: **No off-the-shelf build plugin does this.** `hatch-protobuf` was measured against it on
#: 2026-09-10: its options are `generate_grpc`, `generate_pyi`, `generators`,
#: `import_site_packages`, `library_paths`, `output_path` and `proto_paths`, and none rewrites an
#: import. That is why the build hook is thirty lines of our own rather than a dependency.
STAGE_PREFIX = "_alphagenome_atlas_protos"

#: What `import "…"` lines in the upstream sources say. Named so the rewrite fails loudly if
#: upstream moves its own layout, rather than silently producing bindings that import nothing.
UPSTREAM_IMPORT_PREFIX = "alphagenome/protos/"

_RAW = "https://raw.githubusercontent.com"


class ProtoFetchError(RuntimeError):
    """The pinned sources could not be obtained, or arrived as something else."""


def _url(name: str) -> str:
    return f"{_RAW}/{UPSTREAM_REPO}/{UPSTREAM_COMMIT}/{UPSTREAM_PATHS[name]}"


def missing_sources(proto_dir: Path | None = None) -> tuple[str, ...]:
    """Which pinned files are not on disk yet. Empty means `generate()` can run offline."""
    directory = proto_dir or PROTO_DIR
    if not directory.is_dir():
        return tuple(UPSTREAM_SHA256)
    return tuple(name for name in UPSTREAM_SHA256 if not (directory / name).is_file())


def fetch_protos(proto_dir: Path | None = None, *, force: bool = False) -> Path:
    """Download the pinned sources, verifying each against its digest. Idempotent.

    A file already on disk **and matching its pin** is left alone, so a build is offline after the
    first run and a developer's checkout does not re-fetch on every wheel. A file on disk that does
    *not* match is re-fetched rather than trusted: the only thing worse than no pin is a pin nobody
    acts on.
    """
    directory = proto_dir or PROTO_DIR
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in UPSTREAM_SHA256.items():
        target = directory / name
        if not force and target.is_file() and _digest(target) == expected:
            continue
        try:
            with urllib.request.urlopen(_url(name), timeout=60) as response:
                payload = response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ProtoFetchError(
                f"could not fetch {name} from {UPSTREAM_REPO}@{UPSTREAM_COMMIT[:7]}: {exc}. "
                "The Atlas sources are not vendored in this repository (RM196); a build needs "
                "network once, and then never again."
            ) from exc
        got = hashlib.sha256(payload).hexdigest()
        if got != expected:
            raise ProtoFetchError(
                f"{name} does not match its pin: expected {expected}, got {got}. A commit id says "
                "what git had and a digest says what arrived; they disagree, so nothing is written."
            )
        target.write_bytes(payload)
    return directory


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _type_bindings(staged: Path, descriptors: bytes) -> None:
    """Bind grpc-stubs' generic callables to protoc's request and response types (RM644).

    The Python gRPC plugin assigns the methods inside an untyped constructor. Read their
    signatures from the same compilation as the messages, without importing a generated module
    (which could still be cached from the last build). The pinned RPCs use top-level messages.
    """
    if _descriptor_set is None:  # pragma: no cover - grpcio-tools itself requires protobuf
        raise ImportError("Generating Atlas service stubs requires protobuf")
    files = _descriptor_set.FromString(descriptors).file
    messages = {
        f".{source.package}.{message.name}": f"{Path(source.name).stem}_pb2.{message.name}"
        for source in files
        for message in source.message_type
    }
    for source in files:
        path = Path(source.name)
        # protoc accepts field dictionaries alongside nested messages but emits a bare
        # Mapping for them. Supply its key and value types so strict mypy checks the stubs too.
        stub = staged / f"{path.stem}_pb2.pyi"
        stub.write_text(stub.read_text().replace("_Mapping]", "_Mapping[str, object]]"))

        lines = [f"# Generated from {path.name} by atlas_protos.generate."]
        if source.service:
            package = ".".join(path.parent.parts)
            lines.append("import grpc")
            lines.extend(f"from {package} import {Path(file.name).stem}_pb2" for file in files)
        for service in source.service:
            lines.extend(
                [
                    "",
                    f"class {service.name}Stub:",
                    "    def __init__(self, channel: grpc.Channel) -> None: ...",
                ]
            )
            for method in service.method:
                request = messages[method.input_type]
                response = messages[method.output_type]
                send = "Stream" if method.client_streaming else "Unary"
                receive = "Stream" if method.server_streaming else "Unary"
                lines.append(f"    {method.name}: grpc.{send}{receive}MultiCallable[{request}, {response}]")
        (staged / f"{path.stem}_pb2_grpc.pyi").write_text("\n".join(lines) + "\n")


def generate(
    out_dir: Path | None = None,
    *,
    include_root: Path | None = None,
    proto_dir: Path | None = None,
) -> Path:
    """Build the bindings under a private package path, from the pinned sources.

    The fetched `.proto` files stay **byte-identical to upstream** — the rewrite happens on staged
    copies — so a re-pin is a diff against a known digest rather than a merge. Only the `import "…"`
    lines move; the protobuf `package` declaration is untouched, so descriptor names, and therefore
    the wire format, are unchanged.
    """
    out = out_dir or OUT_DIR
    sources = proto_dir or PROTO_DIR
    absent = missing_sources(sources)
    if absent:
        fetch_protos(sources)

    root = include_root or SRC_ROOT
    package_dir = out.relative_to(root) / STAGE_PREFIX
    staged_prefix = f"{package_dir.as_posix()}/"

    staged = root / package_dir
    if out.exists():
        shutil.rmtree(out)
    staged.mkdir(parents=True)
    for name in PROTOS:
        source = (sources / name).read_text()
        rewritten = source.replace(f'import "{UPSTREAM_IMPORT_PREFIX}', f'import "{staged_prefix}')
        if UPSTREAM_IMPORT_PREFIX in source and rewritten == source:  # pragma: no cover
            raise ProtoFetchError(f"{name}: import rewrite did not apply")
        (staged / name).write_text(rewritten)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            descriptor_path = Path(tmp) / "atlas.pb"
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "grpc_tools.protoc",
                    f"-I{root}",
                    f"--python_out={root}",
                    f"--pyi_out={root}",
                    f"--descriptor_set_out={descriptor_path}",
                    f"--grpc_python_out={root}",
                    *(f"{staged_prefix}{name}" for name in PROTOS),
                ],
                check=True,
            )
            descriptors = descriptor_path.read_bytes()
    except FileNotFoundError as exc:  # pragma: no cover - grpcio-tools absent
        raise ProtoFetchError(
            "grpcio-tools is not installed. It is build-time only and lives in the [dev] group: "
            "`uv sync` from a checkout, or `pip install grpcio-tools`."
        ) from exc

    _type_bindings(staged, descriptors)
    for package in (out, staged):
        (package / "__init__.py").touch()
    # The channel reads this at connect time, so it sits where the runtime looks rather than where
    # the sources happen to have been fetched to.
    shutil.copyfile(sources / SERVICE_CONFIG_NAME, out / SERVICE_CONFIG_NAME)
    shutil.copyfile(sources / LICENSE_NAME, out / LICENSE_NAME)
    return out


#: The generated module every Atlas caller ultimately needs. Named once here so the two absences
#: below are decided from the same fact the import itself turns on.
_GENERATED_ENTRY: str = "atlas_service_pb2.py"


# ── What an unusable [atlas] extra raises at import, all of it (RM247, RM254) ────────────────────
# Three types, because the bindings answer "I cannot run here" in three voices and an optional
# dependency must degrade the same way whichever one it uses: `ImportError` when grpc/protobuf are
# absent; `RuntimeError` from `atlas_service_pb2_grpc` when the runtime `grpcio` is older than the
# `grpcio-tools` that stamped it; and protobuf's own `VersionError` from `atlas_service_pb2` when the
# runtime `protobuf` is older than the gencode it stamped — which subclasses `Exception` directly, so
# the first two let it through and a deployment pinning `protobuf<7` beside us (dagster does) lost
# every command in this tier (S107). Bound here, in the one stdlib-only module that stays importable
# when everything it describes is missing, so the guards cannot drift apart again.
try:
    from google.protobuf.runtime_version import VersionError as _VersionError

    _ProtobufVersionError: type[Exception] = _VersionError
except ImportError:  # pragma: no cover - no protobuf at all: the gencode check cannot run either

    class _MissingVersionError(Exception):
        """Stands in for protobuf's gencode/runtime error where no protobuf exists to raise it."""

    _ProtobufVersionError = _MissingVersionError

ATLAS_IMPORT_FAILURES: tuple[type[Exception], ...] = (ImportError, RuntimeError, _ProtobufVersionError)

try:
    from google.protobuf.descriptor_pb2 import FileDescriptorSet as _FileDescriptorSet

    _descriptor_set: type[_FileDescriptorSet] | None = _FileDescriptorSet
except ATLAS_IMPORT_FAILURES:  # descriptor_pb2 itself checks the runtime version at import.
    _descriptor_set = None


if __name__ == "__main__":
    print(f"bindings written to {generate()}")


#: The gencode stamp `protoc` writes as the first statement of `atlas_service_pb2.py`.
_GENCODE_STAMP = re.compile(
    r"ValidateProtobufRuntimeVersion\(\s*_runtime_version\.Domain\.PUBLIC,\s*(\d+),\s*(\d+),\s*(\d+),"
)


def gencode_protobuf_version(entry: Path | None = None) -> tuple[int, int, int] | None:
    """The protobuf version the generated bindings were stamped with, read off the file — or `None`
    when there are no bindings to read. Text, not an import: importing is what fails."""
    path = entry or (OUT_DIR / STAGE_PREFIX / _GENERATED_ENTRY)
    if not path.is_file():
        return None
    match = _GENCODE_STAMP.search(path.read_text(encoding="utf-8"))
    return (int(match[1]), int(match[2]), int(match[3])) if match else None


def protobuf_runtime_version() -> tuple[int, int, int] | None:
    """The installed protobuf, from its distribution metadata — no import, for the reason above."""
    try:
        raw = importlib.metadata.version("protobuf")
    except importlib.metadata.PackageNotFoundError:
        return None
    parts = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?", raw)
    return (int(parts[1]), int(parts[2]), int(parts[3] or 0)) if parts else None


def client_absence() -> str | None:
    """Why `atlas_client` cannot be imported, in the words of the ONE fix that applies — or `None`.

    **Two absences with two different remedies, and folding them sends half the askers to the wrong
    one** (`@specific-rejection`: a generic rejection is a dead end where a specific one is a fix).
    Reported by a consumer through S98's neighbourhood: a wheel user missing the `[atlas]` extra was
    told to *also* run `just-dna-enricher atlas generate`, followed that instruction, and hit
    "grpcio-tools is not installed" — a third error about a fourth thing, none of it their problem.
    Their fix was one `pip install`.

    * **The extra is not installed.** `grpcio`/`protobuf` are absent, so `import grpc` is what fails.
      One `pip install` fixes it, and `atlas generate` would not — there is nothing to generate
      *into* a runtime that cannot load the result.
    * **The bindings have not been generated.** `grpc` imports and the generated package does not
      exist. Only a checkout can fix this, because generating needs `grpcio-tools` (the `[dev]`
      group) and the upstream `.proto` pins — an installed wheel carries neither and ships the
      bindings prebuilt instead, which is RM196.

    Lives here rather than in `atlas_client` for the obvious reason: `atlas_client` is the module
    that fails to import, so it cannot be asked why. This one is stdlib-only on purpose and stays
    importable when everything it describes is missing.

    Checked with `find_spec` and a file test rather than by importing: asking the question must not
    have the side effect of answering it differently, and importing `grpc` to discover whether
    `grpc` is importable costs 19 MB of process to learn something a spec lookup already knows.
    """
    if importlib.util.find_spec("grpc") is None:
        return (
            "the `[atlas]` extra is not installed, so there is no Atlas client. Install it with "
            "`pip install 'just-dna-enricher[atlas]'` — grpcio + protobuf, about 19 MB. Do NOT run "
            "`atlas generate`; that builds bindings for a runtime that could not load them anyway."
        )
    if not (OUT_DIR / STAGE_PREFIX / _GENERATED_ENTRY).is_file():
        return (
            "the Atlas gRPC bindings have not been generated. Run `just-dna-enricher atlas generate` "
            "from a **checkout** of just-dna-format — it needs grpcio-tools, which is in the [dev] "
            "group. An installed wheel carries neither the .proto pins nor grpcio-tools and ships "
            "the bindings prebuilt instead (RM196), so a wheel reporting this is a packaging bug "
            "rather than something to generate your way out of."
        )
    # **The runtime protobuf is older than the gencode** — the third absence (S107, RM254). Neither
    # of the first two: grpc is installed and the bindings exist, and `atlas_service_pb2` refuses at
    # import with protobuf's `VersionError`. The remedy is a version, not a command, and the sentence
    # names both numbers and the usual cause — a co-installed package pinning `protobuf<7`.
    stamped, runtime = gencode_protobuf_version(), protobuf_runtime_version()
    if stamped is not None and runtime is not None and runtime < stamped:
        return (
            f"the installed protobuf {'.'.join(map(str, runtime))} is older than the "
            f"{'.'.join(map(str, stamped))} the Atlas bindings were generated with, so they refuse to "
            f"load (protobuf's gencode/runtime rule). Something else in this environment pins protobuf "
            f"below that — dagster pins `protobuf<7` — and the `[atlas]` extra declares "
            f"`protobuf>={'.'.join(map(str, stamped))}` for exactly this reason: resolve the two in one "
            f"environment, or run the enricher in its own."
        )
    return None
