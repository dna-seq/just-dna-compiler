"""RM350 through the operator's commands, the client boundary, and the on-disk attestation."""

import csv
import hashlib
import json
import shutil
from pathlib import Path

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_compiler.compiler.tables import TABLE_KINDS
from just_dna_compiler.draft import stub_template
from just_dna_enricher import ipd_imgt_hla
from just_dna_enricher import ipd_imgt_hla_build as builder
from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import enrich
from just_dna_enricher.licensing import (
    IPD_IMGT_HLA_TERMS,
    TERMS_BY_SOURCE,
    read_sources_file,
    write_sources_csv,
)
from just_dna_format.pgx import DiplotypeRow, validate_haplotype_name
from just_dna_format.snapshot import (
    RELEASE_FILENAME,
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_LICENSE_FILENAME,
    read_release,
)
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from typer.testing import CliRunner

LANE = "ipd_imgt_hla"
EXAMPLE = Path(__file__).resolve().parents[2] / "reference_examples" / "hla_alleles"
LABEL = "ipd_imgt_hla_3.66.0"


def build(out: Path, files: Path) -> None:
    cmd = [
        "cache",
        "rebuild",
        "--only",
        LANE,
        "--out",
        str(out.parent),
        "--source",
        f"{LANE}={files / 'Allelelist.txt'}",
        "--pin",
        f"{LANE}=3.66.0",
    ]
    result = CliRunner().invoke(app, cmd)
    assert result.exit_code == 0, result.output


def records(spec: Path) -> list[dict]:
    (path,) = spec.rglob("verification.json")
    return [r for r in json.loads(path.read_text())["records"] if r["check"] == "hla_allele_assignment"]


def test_a_missing_name_declaration_cannot_silently_skip_a_table(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delattr(DiplotypeRow, "HAPLOTYPE_NAME_COLUMNS")
    with pytest.raises(AttributeError, match="HAPLOTYPE_NAME_COLUMNS"):
        ipd_imgt_hla.authored_names(EXAMPLE, error=ValueError)


def test_operator_build_status_and_terms(
    ipd_files: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    release = read_release(out)
    assert release.dataset == LABEL
    expected = {p.name: p.read_bytes() for p in ipd_files.glob("*.txt")}
    assert {p.name: p.read_bytes() for p in (out / SNAPSHOT_DATA_DIRNAME).iterdir()} == expected
    assert release.source_sha256 == {
        k: "sha256:" + hashlib.sha256(v).hexdigest() for k, v in expected.items()
    }
    lane = LANES_BY_NAME[LANE]
    (source,) = lane.licence_sources
    assert source == IPD_IMGT_HLA_TERMS.source
    assert release.license == TERMS_BY_SOURCE[source].license
    assert lane.publish_repo is None and "mirror" in lane.unpublished
    monkeypatch.setenv(lane.env_var, str(out))
    result = CliRunner().invoke(app, ["cache", "status"])
    assert result.exit_code == 0, result.output
    (line,) = [s for s in result.output.splitlines() if s.strip().startswith(LANE)]
    assert "present" in line and LABEL in line and lane.unpublished in line
    (out / SNAPSHOT_DATA_DIRNAME / "Deleted_alleles.txt").unlink()
    assert lane.resolve() is None


@pytest.fixture(
    params=["truncate", "edit release", "delete", "licence", "unreadable release", "extra digest"]
)
def corrupt_snapshot(
    request: pytest.FixtureRequest,
    ipd_files: Path,
    tmp_path: Path,
    no_ambient_caches: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, str, str]:
    lane = LANES_BY_NAME[LANE]
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv(lane.env_var, str(out))
    assert lane.resolve() == out
    active, deleted = builder.IPD_ALLELE_FILES
    payload = out / SNAPSHOT_DATA_DIRNAME
    record = out / RELEASE_FILENAME
    release = json.loads(record.read_bytes())
    if request.param == "truncate":
        path = payload / active
        path.write_bytes(path.read_bytes()[:-1])
    elif request.param == "edit release":
        path = payload / deleted
        release["source_sha256"][deleted] = release["source_sha256"][active]
        record.write_text(json.dumps(release))
    elif request.param == "delete":
        path = payload / deleted
        path.unlink()
    elif request.param == "licence":
        path = out / SNAPSHOT_LICENSE_FILENAME
        path.write_bytes(path.read_bytes()[:-1])
    elif request.param == "unreadable release":
        path = record
        record.write_text("{")
    else:
        path = payload / "other.txt"
        release["source_sha256"][path.name] = release["source_sha256"][active]
        record.write_text(json.dumps(release))
    return out, path.name, request.param


def test_resolver_withholds_corrupt_payload(corrupt_snapshot: tuple[Path, str, str]) -> None:
    out, _, _ = corrupt_snapshot
    assert LANES_BY_NAME[LANE].resolve(out) is None


def assert_payload_reason(text: str, snapshot: tuple[Path, str, str]) -> None:
    directory, filename, damage = snapshot
    assert f"IPD-IMGT/HLA snapshot at {directory}: " in text
    if damage in {"delete", "unreadable release"}:
        assert f"{filename} is missing or unreadable" in text
    elif damage == "extra digest":
        assert f"{RELEASE_FILENAME} records unexpected list {filename}" in text
    else:
        assert f"{filename} has no matching digest in {RELEASE_FILENAME}" in text


@pytest.mark.parametrize("command", ["status", "pull", "prepare"])
def test_cache_reports_corrupt_payload(command: str, corrupt_snapshot: tuple[Path, str, str]) -> None:
    args = ["cache", command]
    if command != "status":
        args.extend(["--only", LANE])
    result = CliRunner().invoke(app, args)
    (line,) = [s for s in result.output.splitlines() if s.strip().startswith(LANE)]
    assert_payload_reason(line, corrupt_snapshot)
    assert ("occupied" if command == "status" else "FAILED") in line
    assert result.exit_code == (0 if command == "status" else 1)


def test_enrich_withholds_corrupt_payload(corrupt_snapshot: tuple[Path, str, str], tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    result = enrich(spec, offline=True)
    (record,) = records(spec)
    assert_payload_reason(record["detail"], corrupt_snapshot)
    assert record["skipped"] == "no_reference"
    assert result.hla_assignment.findings is None and record["release"] is None
    assert LANE not in {row.source for row in read_sources_file(spec)}


@pytest.mark.parametrize("mode", ["best_effort", "strict"])
def test_enrich_outcomes_and_attribution(
    mode: str,
    ipd_files: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv("JUST_DNA_IPD_IMGT_HLA_CACHE", str(out))
    table = spec / "allele_function.csv"
    with table.open() as stream:
        reference = {r["gene"][4:] + r["allele"] for r in csv.DictReader(stream)}
    assigned = reference | {"A*02:01:09:01", "A*11:03:07L", "A*11:03L"}
    deleted = {"A*03:12"}
    absent = {"A*04:01", "A*11:03N", "A*03:12:01"}
    table.write_text(
        "gene,allele\n"
        + "".join(f"HLA-{n.split('*')[0]},*{n.split('*')[1]}\n" for n in sorted(assigned | deleted | absent))
        + "APOE,e4\n"
    )
    for _ in range(2):
        caplog.clear()
        enrich(spec, offline=True, mode=mode)
        (rec,) = records(spec)
        assert (rec["subjects"], rec["findings"], rec["release"]) == (
            len(assigned | deleted | absent),
            len(deleted | absent),
            LABEL,
        )
        assert "allele_function.csv" in rec["detail"]
        logs = [r.getMessage() for r in caplog.records]
        (missing,) = [s for s in logs if "not assigned in release" in s]
        (withdrawn,) = [s for s in logs if "deleted HLA allele" in s]
        assert missing.startswith(f"hla_allele_not_assigned: {len(absent)} HLA allele")
        assert set(missing.splitlines()[0].rsplit(": ", 1)[1].split(", ")) == absent
        assert withdrawn.startswith(f"hla_allele_deleted: {len(deleted)} deleted HLA allele")
        assert LABEL in missing
        assert "Renamed, after review" in withdrawn and all(name in withdrawn for name in deleted)
        with table.open() as stream:
            for number, row in enumerate(csv.DictReader(stream), start=2):
                name = row["gene"][4:] + row["allele"]
                if name in deleted | absent:
                    location = f"Authored rows for {name}: allele_function.csv row {number}"
                    assert location in (withdrawn if name in deleted else missing)
                    assert location in rec["detail"]
        rows = [r for r in read_sources_file(spec) if r.source == LANE]
        (row,) = rows
        assert row.layer == "annotation" and row.commercial_use is True
        assert (
            row.redistribution is True
            and row.dataset == LABEL
            and row.notice is not None
            and all(f"Paper {p}" in row.notice for p in "ABC")
            and "FUNDING" not in row.notice
            and "mirroring" in row.notice
        )


@pytest.mark.parametrize("table", ["haplotypes.csv", "diplotypes.csv", "all"])
def test_assignment_reads_haplotype_names_and_locates_each_finding(
    table: str,
    ipd_files: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv(LANES_BY_NAME[LANE].env_var, str(out))
    with (EXAMPLE / "allele_function.csv").open() as stream:
        known = {row["gene"]: row["allele"] for row in csv.DictReader(stream)}
    allele = known["HLA-B"]
    missing = allele + ":99"
    deleted = "A*03:12"
    expected_locations: dict[str, list[str]] = {}
    assigned = {"B" + allele}
    if table in {"haplotypes.csv", "all"}:
        (spec / "haplotypes.csv").write_text(
            "gene,haplotype_name,rsid,allele\n"
            f"HLA-B,{allele},rs2395029,G\n"
            f"hla-b,{missing},rs2395029,G\n"
            f",{missing},rs2395029,G\nCYP2C19,{missing},rs2395029,G\nHLA-B,*1,rs2395029,G\n"
        )
        expected_locations["B" + missing] = ["haplotypes.csv row 3"]
    if table in {"diplotypes.csv", "all"}:
        (spec / "diplotypes.csv").write_text(
            "gene,haplotype_a,haplotype_b,conclusion\n"
            f"HLA-B,{allele},{missing},pair\n"
            f"HLA-A,*03:12,{known['HLA-A']},pair\n"
            f"HLA-B,{missing},{missing},pair\n"
            f"HLA-B,*01:99,{allele},pair\n"
        )
        assigned.add("A" + known["HLA-A"])
        expected_locations.setdefault("B" + missing, []).extend(
            ["diplotypes.csv row 2", "diplotypes.csv row 4"]
        )
        expected_locations[deleted] = ["diplotypes.csv row 3"]
        expected_locations["B*01:99"] = ["diplotypes.csv row 5"]
    if table == "all":
        shutil.copyfile(EXAMPLE / "allele_function.csv", spec / "allele_function.csv")
        # RM669's open positions name a haplotype too, so the roster below reaches them.
        (spec / "haplotype_open_positions.csv").write_text(
            f'gene,haplotype_name,rsid,allowed\nHLA-B,{missing},rs1800562,"A,G"\n'
        )
        expected_locations["B" + missing].append("haplotype_open_positions.csv row 2")
        assigned.update(gene[4:] + name for gene, name in known.items())

    enrich(spec, offline=True)
    (rec,) = records(spec)
    # Independently walk the fields whose model validator actually calls the PGx name rule.
    roster = {
        filename
        for filename, _, model in TABLE_KINDS
        if "gene" in model.model_fields
        if any(
            validate_haplotype_name.__name__ in v.func.__code__.co_names
            for v in model.__pydantic_decorators__.field_validators.values()
        )
    }
    published, *details = rec["detail"].splitlines()
    assert published.startswith("Names read from ")
    assert set(published.removeprefix("Names read from ").removesuffix(".").split(", ")) == (
        roster if table == "all" else {table}
    )
    assert set(details[0].split(": ", 1)[1].split(", ")) == assigned
    assert rec["subjects"] == len(assigned | expected_locations.keys())
    assert rec["findings"] == len(expected_locations)
    for name, locations in expected_locations.items():
        prefix = f"Authored rows for {name}: "
        (line,) = [line for line in details if line.startswith(prefix)]
        assert line in caplog.text
        assert sorted(line.removeprefix(prefix).split(", ")) == sorted(locations)


@pytest.mark.parametrize("has_names", [True, False])
def test_offline_absence_and_empty_roster(has_names: bool, tmp_path: Path, no_ambient_caches: Path) -> None:
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    if not has_names:
        (spec / "allele_function.csv").write_text("gene,allele\nAPOE,e4\n")
    enrich(spec, offline=True)
    if has_names:
        (rec,) = records(spec)
        assert "allele_function.csv" in rec["detail"]
        assert rec["skipped"] == "offline" and "could not ask" in rec["detail"]
        assert "not assigned" not in rec["detail"] and rec["release"] is None
    else:
        assert records(spec) == []
    assert LANE not in {r.source for r in read_sources_file(spec)}


@pytest.mark.parametrize("failure", ["version", "wrong header", "extra field", "truncated", "410"])
def test_failed_second_file_preserves_the_snapshot(failure: str, ipd_files: Path, tmp_path: Path) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    before = {p.relative_to(out): p.read_bytes() for p in out.rglob("*") if p.is_file()}

    def upstream(request: httpx.Request) -> httpx.Response:
        name = request.url.path.split("/")[-1]
        assert request.url.path.startswith("/ANHIG/IMGTHLA/v3.66.0-alpha/")
        body = (ipd_files / name).read_bytes()
        if name == "Deleted_alleles.txt":
            if failure == "410":
                return httpx.Response(410)
            if failure == "version":
                body = body.replace(b"3.66.0", b"3.65.0")
            if failure == "wrong header":
                body = b"<html>retired</html>"
            if failure == "extra field":
                body += b"HLA93000,A*32:11,unexpected,field\n"
            if failure == "truncated":
                body = body.split(b"HLA92001")[0]
        return httpx.Response(200, content=body)

    for target in (tmp_path / "fresh", out):
        with pytest.raises(builder.IpdHlaUnavailable):
            builder.build_snapshot(target, transport=httpx.MockTransport(upstream))
        actual = {p.relative_to(target): p.read_bytes() for p in target.rglob("*") if p.is_file()}
        assert actual == (before if target == out else {})


@pytest.mark.parametrize(
    "response,attempts", [(404, 1), (410, 1), (403, 1), (200, 1), (429, 2), (503, 2), ("transport", 2)]
)
def test_client_retry_and_error_contract(response: int | str, attempts: int, ipd_files: Path) -> None:
    calls: list[str] = []

    def upstream(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            if response == "transport":
                raise httpx.ReadError("connection lost", request=request)
            return httpx.Response(response, content=b"unexpected HTML")
        return httpx.Response(200, content=(ipd_files / "Allelelist.txt").read_bytes())

    client = builder.IpdHlaClient(transport=httpx.MockTransport(upstream))
    if attempts == 1:
        with pytest.raises(builder.IpdHlaUnavailable) as exc:
            client.fetch("3.66.0", "Allelelist.txt")
        assert isinstance(exc.value, builder.IpdHlaRetired) == (response in (404, 410))
    else:
        assert client.fetch("3.66.0", "Allelelist.txt") == (ipd_files / "Allelelist.txt").read_bytes()
    assert len(calls) == attempts


@pytest.mark.parametrize("use", ["unstated", "commercial", "non_commercial"])
def test_pull_from_curators_once_per_host(
    use: str,
    no_ambient_caches: Path,
    ipd_files: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def serve(_transport: httpx.HTTPTransport, req: httpx.Request) -> httpx.Response:
        calls.append(str(req.url))
        return httpx.Response(200, content=(ipd_files / req.url.path.split("/")[-1]).read_bytes())

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", serve)
    cmd = ["cache", "pull", "--only", LANE, "--use", use]
    for _ in range(2):
        result = CliRunner().invoke(app, cmd)
        assert result.exit_code == 0, result.output
    root = "https://raw.githubusercontent.com/ANHIG/IMGTHLA/v3.66.0-alpha/"
    assert sorted(calls) == sorted(root + p.name for p in ipd_files.iterdir())
    assert LANES_BY_NAME[LANE].resolve() is not None


def test_builder_command_accepts_a_pin_and_rejects_latest(ipd_files: Path, tmp_path: Path) -> None:
    cmd = [
        "ipd-imgt-hla",
        "build",
        "--out",
        str(tmp_path / "cache"),
        "--source",
        str(ipd_files / "Allelelist.txt"),
    ]
    built = CliRunner().invoke(app, [*cmd, "--pin", "3.66.0"])
    assert built.exit_code == 0 and LABEL in built.output, built.output
    refused = CliRunner().invoke(app, [*cmd, "--pin", "Latest"])
    assert refused.exit_code != 0 and "release" in refused.output


def test_enrich_cli_reports_assigned_and_pins_verbatim_notice(
    ipd_files: Path,
    tmp_path: Path,
    no_ambient_caches: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv(LANES_BY_NAME[LANE].env_var, str(out))
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    result = CliRunner().invoke(app, ["enrich", str(spec), "--strict", "--offline"])
    assert result.exit_code == 0, result.output
    with (spec / "allele_function.csv").open() as stream:
        names = {row["gene"][4:] + row["allele"] for row in csv.DictReader(stream)}
    (line,) = [s for s in result.output.splitlines() if "assigned HLA allele name(s)" in s]
    assert line.startswith(f"{len(names)} assigned") and all(name in line for name in names)
    (row,) = [r for r in read_sources_file(spec) if r.source == LANE]
    assert row.license_sha256 == read_release(out).license_sha256


def test_both_headers_must_agree_with_the_pin(ipd_files: Path, tmp_path: Path) -> None:
    for table in ipd_files.glob("*.txt"):
        table.write_bytes(table.read_bytes().replace(b"3.66.0", b"3.65.0"))
    result = CliRunner().invoke(
        app,
        [
            "ipd-imgt-hla",
            "build",
            "--source",
            str(ipd_files / "Allelelist.txt"),
            "--out",
            str(tmp_path / "out"),
            "--pin",
            "3.66.0",
        ],
    )
    assert result.exit_code != 0 and "3.65.0" in result.output and "3.66.0" in result.output


def test_the_lane_is_documented_with_its_override() -> None:
    root = EXAMPLE.parents[1]
    lane = LANES_BY_NAME[LANE]
    assert f"# {lane.env_var}=" in (root / ".env.template").read_text().splitlines()
    assert any(
        f"`${lane.env_var}`" in line and f"`{lane.ensure.__name__}`" in line
        for line in (root / "docs/ENRICHER.md").read_text().splitlines()
    )


def test_checked_hla_module_round_trips(
    ipd_files: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv(LANES_BY_NAME[LANE].env_var, str(out))
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    (spec / "haplotypes.csv").write_text("gene,haplotype_name,rsid,allele\nHLA-B,*57:01,rs2395029,G\n")
    (spec / "diplotypes.csv").write_text(
        "gene,haplotype_a,haplotype_b,conclusion\nHLA-A,*04:01,*02:01,Pair with an unassigned name\n"
    )
    enrich(spec, offline=True)
    assert "Authored rows for A*04:01: diplotypes.csv row 2" in records(spec)[0]["detail"]
    original = compile_module(spec, tmp_path / "first", strict=True)
    assert original.success, original.errors
    reverse_module(tmp_path / "first", tmp_path / "reverse")
    rebuilt = compile_module(tmp_path / "reverse", tmp_path / "second", strict=True)
    assert rebuilt.success, rebuilt.errors
    assert rebuilt.manifest.artifact.digest == original.manifest.artifact.digest
    assert rebuilt.manifest.content_signature == original.manifest.content_signature
    reversed_spec = tmp_path / "reverse"
    assert read_sources_file(reversed_spec) == read_sources_file(spec)
    enrich(reversed_spec, offline=True)
    for key in ("subjects", "findings", "release", "detail"):
        assert records(reversed_spec)[0][key] == records(spec)[0][key]


def test_online_enrich_provisions_under_the_modules_declaration(
    ipd_files: Path,
    tmp_path: Path,
    no_ambient_caches: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    uses: list[str] = []

    def provision(*, declared_use: str = "unstated") -> Path:
        uses.append(declared_use)
        return out

    monkeypatch.setattr(ipd_imgt_hla, "ensure_ipd_imgt_hla_snapshot", provision)
    spec = tmp_path / "spec"
    shutil.copytree(EXAMPLE, spec)
    write_sources_csv([IPD_IMGT_HLA_TERMS.row("annotation", declared_use="commercial")], spec / "sources.csv")
    enrich(spec, verify_datasets=False, mint_vrs=False, verify_ref=False)
    (row,) = [r for r in read_sources_file(spec) if r.source == LANE]
    # The author's own row wins the merge; the run never rewrites its notice.
    assert row.declared_use == "commercial" and row.notice == IPD_IMGT_HLA_TERMS.notice
    assert uses == ["commercial"]
    assert records(spec)[0]["release"] == LABEL


def test_a_later_section_of_the_deleted_list_is_read_as_withdrawn(ipd_files: Path) -> None:
    # The real Deleted_alleles.txt (3.66.0) carries a second `#` section with its own header row,
    # "# Alleles With Suffix Changes". Found by the lead's live build of 2026-11-28, which refused
    # the whole file at that line.
    data = (ipd_files / "Deleted_alleles.txt").read_bytes()
    _, withdrawn = builder._read_table(data, "Deleted_alleles.txt")
    assert "A*01:159" in withdrawn and "A*01:159Q" in withdrawn["A*01:159"]
    assert "A*03:12" in withdrawn, "the first section is still read"


def test_a_section_line_must_be_followed_by_the_header(ipd_files: Path) -> None:
    path = ipd_files / "Deleted_alleles.txt"
    path.write_text(
        path.read_text(encoding="utf-8").replace("Changes\nAlleleID,Allele,Description\n", "Changes\n")
    )
    with pytest.raises(builder.IpdHlaUnavailable, match="after a section line"):
        builder._read_table(path.read_bytes(), "Deleted_alleles.txt")


def test_section_at_end_of_deleted_list_is_incomplete(ipd_files: Path) -> None:
    path = ipd_files / "Deleted_alleles.txt"
    with pytest.raises(builder.IpdHlaUnavailable, match="after a section line"):
        builder._read_table(path.read_bytes() + b"# New section\n", path.name)


@pytest.mark.parametrize("gene", ["HLA-a", "hla-A"])
def test_mixed_case_gene_is_assigned(
    gene: str, ipd_files: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / LANE
    build(out, ipd_files)
    monkeypatch.setenv(LANES_BY_NAME[LANE].env_var, str(out))
    allele = next(
        name.partition("*")[2] for name in sorted(builder.load_lists(out).assigned) if name.startswith("A*")
    )
    (tmp_path / "allele_function.csv").write_text(f"gene,allele\n{gene},*{allele}\n")
    enrich(tmp_path, offline=True)
    (record,) = records(tmp_path)
    assert record["findings"] == 0 and f"A*{allele}" in record["detail"]


@pytest.mark.parametrize("mode", ["best_effort", "strict"])
def test_scaffold_withholds_hla_assignment(mode: str, tmp_path: Path, no_ambient_caches: Path) -> None:
    table = "allele_function.csv"
    (tmp_path / table).write_text(stub_template(table))
    result = enrich(tmp_path, offline=True, mode=mode)
    (hla,) = records(tmp_path)
    assert hla["skipped"] == "unsupported" and result.hla_assignment.findings is None
    assert table in hla["detail"] and TEMPLATE_PLACEHOLDER in hla["detail"]


def test_unreadable_diplotypes_withholds_the_partial_roster(tmp_path: Path) -> None:
    shutil.copyfile(EXAMPLE / "allele_function.csv", tmp_path / "allele_function.csv")
    (tmp_path / "diplotypes.csv").write_text(stub_template("diplotypes.csv"))
    check = ipd_imgt_hla.check_module_names(tmp_path, offline=True, download=False)
    assert check is not None and check.findings is None and check.skipped == "unsupported"
    assert "Names read from allele_function.csv." in check.detail
    assert "Could not check HLA assignments: diplotypes.csv is invalid" in check.detail
