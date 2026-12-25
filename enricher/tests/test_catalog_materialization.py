"""Bound PGS models through the HTTP client, enrich transaction and real compiler."""

import csv
import gzip
import hashlib
import io
import json
import logging
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Never

import httpx
import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher import catalog_terms
from just_dna_enricher.caches import CACHE_LANES, LANES_BY_NAME, lane_status
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich
from just_dna_enricher.net import PacingGate
from just_dna_enricher.pgs import PgsCatalogClient, PgsCatalogUnavailable
from just_dna_enricher.pgs_mirror import PgsMirrorClient, PgsMirrorUnavailable
from just_dna_format import verification
from just_dna_format.layout import LICENSING_CSV
from just_dna_format.pgs import CatalogScoreTermRow, scoring_digest
from just_dna_format.verification import read_verification
from pydantic import TypeAdapter, ValidationError
from typer.testing import CliRunner

ROOT = Path(__file__).resolve().parents[2]
SCORE = "PGS000001"
OTHER = "PGS000010"
TABLE = "catalog_score_terms.csv"
ACADEMIC = "Freely available to the academic community for research use"
BASE = {
    "hm_chr": "11",
    "hm_pos": "69516650",
    "hm_rsID": "rs78540526",
    "rsID": "rs1",
    "effect_allele": "T",
    "effect_weight": "0",
    "hm_match_pos": "False",
    "hm_inferOtherAllele": "A/C/G",
    "allelefrequency_effect": "0.25",
}
UNPLACED = {
    **BASE,
    "rsID": "rs75915166",
    "hm_rsID": "",
    "hm_pos": "",
    "hm_chr": "",
    "effect_allele": "CAAA",
    "effect_weight": "-0.5",
}


def scoring_file(score: str, rows: list[dict[str, str]], weight: str = "NR", build: str = "GRCh38") -> bytes:
    stream = io.StringIO()
    stream.write(
        f"###PGS CATALOG SCORING FILE\n#format_version=2.0\n#pgs_id={score}\n"
        f"#genome_build=hg19\n#weight_type={weight}\n#variants_number={len(rows)}\n"
        f"##HARMONIZATION DETAILS\n#HmPOS_build={build}\n"
    )
    writer = csv.DictWriter(stream, list(dict.fromkeys(k for r in rows for k in r)), delimiter="\t")
    writer.writeheader()
    writer.writerows(rows)
    return gzip.compress(stream.getvalue().encode())


class Host:
    def __init__(self) -> None:
        self.files = {SCORE: scoring_file(SCORE, [BASE, UNPLACED])}
        self.requests: list[httpx.URL] = []
        self.fault = ""
        self.http = httpx.Client(transport=httpx.MockTransport(self.respond))
        self.client = PgsCatalogClient(client=self.http, gate=PacingGate(0))

    def respond(self, request: httpx.Request) -> httpx.Response:
        url = request.url
        self.requests.append(url)
        assert url.scheme == "https"
        if "/rest/score/" in url.path:
            score = url.path.split("/")[-1]
            positions = f"https://ftp.ebi.ac.uk/fixture/{score}.gz"
            files = {} if self.fault == "no build" else {"GRCh38": {"positions": positions}}
            return httpx.Response(
                200, json={"id": score, "license": ACADEMIC, "ftp_harmonized_scoring_files": files}
            )
        score = url.path.split("/")[-1].split(".")[0]
        data = self.files[score]
        if self.fault == "refused":
            raise httpx.ConnectError("connection refused", request=request)
        if self.fault == "404":
            return httpx.Response(404)
        if url.path.endswith(".md5"):
            digest = "0" * 32 if self.fault == "md5" else hashlib.md5(data).hexdigest()
            return httpx.Response(200, text=f"{digest}  {score}.gz")
        return httpx.Response(200, content=data)


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> Host:
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)
    monkeypatch.setattr(
        "just_dna_enricher.enrich.orchestration.ensure_snapshot", lambda *args, **kwargs: None
    )
    return Host()


@pytest.fixture
def score_lane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "scores"
    monkeypatch.setenv(LANES_BY_NAME["pgs"].env_var, str(directory))
    return directory


def module(root: Path, scores: tuple[str, ...] = (SCORE,), pin: str = "") -> Path:
    spec = root / "spec"
    spec.mkdir(parents=True, exist_ok=True)
    (spec / "module_spec.yaml").write_bytes(
        (ROOT / "reference_examples/pleiotropy_tradeoff/module_spec.yaml").read_bytes()
    )
    (spec / "pgs.csv").write_text(
        "pgs_id,model,scoring_digest\n"
        + "".join(f"{score},model{i},{pin}\n" for i, score in enumerate(scores))
    )
    return spec


def run(
    spec: Path,
    host: Host,
    *,
    mode: str = "best_effort",
    offline: bool = False,
    rederive: bool = False,
    pgs_file: Path | None = None,
    max_score_terms: int | None = None,
    write: bool = True,
    download: bool = False,
    mirror: PgsMirrorClient | None = None,
) -> EnrichmentResult:
    return enrich(
        spec,
        pgs_file=pgs_file,
        max_score_terms=max_score_terms,
        pgs_client=host.client,
        pgs_mirror=mirror or PgsMirrorClient(transport=httpx.MockTransport(forbidden)),
        declared_use="non_commercial",
        mode=mode,
        offline=offline,
        rederive=rederive,
        download=download,
        write=write,
        use_gnomad=False,
        use_clinvar=False,
        verify_clinsig=False,
        verify_ref=False,
        verify_datasets=False,
        verify_rsids=False,
        answer_store=False,
        mint_vrs=False,
    )


def records(path: Path) -> list[dict[str, str]]:
    with path.open() as stream:
        return list(csv.DictReader(stream))


def test_bound_round_trip_and_licence_gate(
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture
) -> None:
    spec = module(tmp_path)
    result = run(spec, host, mode="strict")
    terms = [
        CatalogScoreTermRow.model_validate({k: v or None for k, v in r.items()})
        for r in records(spec / TABLE)
    ]
    assert {
        (
            r.rsid,
            r.chrom,
            r.start,
            r.coefficient,
            r.effect_allele,
            r.other_allele,
            r.effect_allele_frequency,
            r.source_build,
        )
        for r in terms
    } == {
        ("rs78540526", "11", 69516650, 0.0, "T", None, 0.25, "GRCh38"),
        ("rs75915166", None, None, -0.5, "CAAA", None, 0.25, "GRCh38"),
    }
    assert result.catalog_scores[SCORE].position_disagreements == sum(
        r["hm_match_pos"] == "False" for r in [BASE, UNPLACED]
    )
    assert result.catalog_scores[SCORE].missing_other_alleles == sum(r.other_allele is None for r in terms)
    assert "score(s) report weight_type NR" in caplog.text
    assert "score(s) unverifiable" in caplog.text
    digest = scoring_digest(terms)
    assert digest in caplog.text
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "scoring_digest"
    )
    assert record.undecided == 1 and "unverifiable" in record.detail and digest in record.detail
    licence = spec / LICENSING_CSV
    licences = records(licence)
    assert {(r["source"], r["layer"]) for r in licences} == {
        ("pgs_catalog", "annotation"),
        (f"pgs_catalog:{SCORE}", "annotation"),
    }
    module(tmp_path, pin=digest)
    run(spec, host)
    record = next(
        r for r in read_verification(spec / "verification.json").records if r.check == "scoring_digest"
    )
    assert record.findings == record.undecided == 0 and "verified" in record.detail
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    back = reverse_module(tmp_path / "out", tmp_path / "back")
    again = compile_module(back, tmp_path / "again")
    assert again.success, again.errors
    assert again.manifest.artifact.digest == first.manifest.artifact.digest
    assert again.manifest.content_signature == first.manifest.content_signature
    with licence.open("w") as stream:
        writer = csv.DictWriter(
            stream, [k for k in licences[0] if k != "declared_use"], extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(licences)
    refused = compile_module(spec, tmp_path / "refused")
    assert not refused.success and any("non-commercial declaration" in e for e in refused.errors)


@pytest.mark.parametrize(
    ("row", "reason"),
    [
        *[
            ({k: "tRuE", "effect_allele": "APOE_e4"}, k)
            for k in ("is_haplotype", "is_diplotype", "is_interaction", "is_dominant", "is_recessive")
        ],
        *[({f"dosage_{i}_weight": "0"}, f"dosage_{i}_weight") for i in range(3)],
        *[({"effect_allele": cell}, f"effect_allele={cell!r}") for cell in ("D", "I", "D9", "D10", "P", "")],
        ({"hm_match_pos": "perhaps"}, "hm_match_pos='perhaps'"),
        ({"other_allele": "-"}, "other_allele='-'"),
        ({"rsID": "HLA_DQB1_0303", "hm_rsID": ""}, "rsID='HLA_DQB1_0303'"),
        ({"rsID": "", "hm_rsID": "", "hm_chr": "", "hm_pos": ""}, "unkeyable"),
    ],
)
def test_bad_row_refuses_only_its_score(tmp_path: Path, host: Host, row: dict[str, str], reason: str) -> None:
    host.files[OTHER] = scoring_file(OTHER, [UNPLACED, {**BASE, **row}])
    spec = module(tmp_path, (SCORE, OTHER))
    result = run(spec, host)
    assert reason in result.catalog_scores[OTHER].reason
    assert {r["pgs_id"] for r in records(spec / TABLE)} == {SCORE}
    assert {r["source"] for r in records(spec / LICENSING_CSV)} == {"pgs_catalog", f"pgs_catalog:{SCORE}"}


@pytest.mark.parametrize(
    ("weight", "reason"),
    [
        (w, f"ratio weight_type {w!r}")
        for w in ("OR", "HR", "OR/HR", "odds ratio", "hazard ratio", "Odds Ratio over expected risk")
    ],
)
def test_refused_weight(tmp_path: Path, host: Host, weight: str, reason: str) -> None:
    host.files[SCORE] = scoring_file(SCORE, [BASE], weight)
    spec = module(tmp_path)
    assert reason in run(spec, host).catalog_scores[SCORE].reason
    assert not (spec / TABLE).exists()


@pytest.mark.parametrize("weight", ["beta", "log(OR)", "ln(OR)", "log(HR)", "Log2(OR)", "uNwEiGhTeD"])
def test_additive_weights(tmp_path: Path, host: Host, weight: str) -> None:
    host.files[SCORE] = scoring_file(SCORE, [{**BASE, "is_dominant": "FALSE"}], weight)
    spec = module(tmp_path)
    run(spec, host)
    assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"]}


# Free-text labels the Catalog serves for scores whose effect_weight is still the additive weight
# its scoring-file format defines (measured over all 7,037 scores on 2026-12-15; PGS002262 is "metaPRS").
@pytest.mark.parametrize(
    "weight",
    ["metaPRS", "metaGRS", "Inverse-variance weighting", "posterior beta", "weights.HC132", "Dosage"],
)
def test_unrecognized_weight_is_additive_and_named(
    tmp_path: Path, host: Host, weight: str, caplog: pytest.LogCaptureFixture
) -> None:
    host.files[SCORE] = scoring_file(SCORE, [BASE], weight)
    spec = module(tmp_path)
    with caplog.at_level(logging.WARNING):
        run(spec, host)
    assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"]}
    assert "score(s) report a weight_type this pass does not recognize" in caplog.text
    assert f"{SCORE} ({weight})" in caplog.text
    assert "score(s) report weight_type NR" not in caplog.text


@pytest.mark.parametrize("other", ["A", "G"])
def test_repeat(tmp_path: Path, host: Host, other: str) -> None:
    rows = [{**BASE, "other_allele": "A"}, {**BASE, "effect_allele": "t", "other_allele": other}]
    host.files[SCORE] = scoring_file(SCORE, rows)
    reason = run(module(tmp_path), host).catalog_scores[SCORE].reason
    assert "repeated term" in reason and "rows 1 and 2" in reason


def test_swapped_alleles_count_separately(tmp_path: Path, host: Host) -> None:
    rows = [{**BASE, "other_allele": "C"}, {**BASE, "effect_allele": "C", "other_allele": "T"}]
    host.files[SCORE] = scoring_file(SCORE, rows)
    spec = module(tmp_path)
    run(spec, host)
    assert [(r["effect_allele"], r["other_allele"]) for r in records(spec / TABLE)] == sorted(
        (r["effect_allele"], r["other_allele"]) for r in rows
    )


def test_handwritten_harmonized_file_orders_counted_alleles(tmp_path: Path, host: Host) -> None:
    fixture = Path(__file__).with_name("fixtures") / "two_catalog_alleles.txt"
    host.files[OTHER] = gzip.compress(fixture.read_bytes())
    raw = csv.DictReader(
        (s for s in fixture.read_text().splitlines() if not s.startswith("#")), delimiter="\t"
    )
    spec = module(tmp_path, (OTHER,))
    run(spec, host)
    assert [(r["effect_allele"], float(r["coefficient"])) for r in records(spec / TABLE)] == sorted(
        (r["effect_allele"], float(r["effect_weight"])) for r in raw
    )


@pytest.mark.parametrize(
    ("fault", "reason"), [("404", "404"), ("no build", "GRCh38"), ("header", "GRCh37"), ("gzip", "gzip")]
)
def test_failed_rederive_preserves_rows(
    tmp_path: Path, host: Host, fault: str, reason: str, score_lane: Path
) -> None:
    spec = module(tmp_path)
    run(spec, host)
    assert score_lane.exists()
    host.requests.clear()
    before = (spec / TABLE).read_bytes()
    host.fault = fault
    host.files[SCORE] = b"broken" if fault == "gzip" else scoring_file(SCORE, [BASE], build="GRCh37")
    result = run(spec, host, rederive=True)
    assert result.catalog_scores[SCORE].outcome == "unverifiable"
    assert reason in result.catalog_scores[SCORE].reason
    assert (spec / TABLE).read_bytes() == before
    assert any("/rest/score/" in url.path for url in host.requests)


@pytest.mark.parametrize("mode", ["strict", "best_effort"])
def test_offline_nobody_asked(
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture, mode: str
) -> None:
    spec = module(tmp_path)
    result = run(spec, host, mode=mode, offline=True)
    assert "nobody asked" in caplog.text and "score(s) unverifiable" in caplog.text
    assert host.requests == [] and not (spec / TABLE).exists() and not (spec / LICENSING_CSV).exists()
    assert result.catalog_scores[SCORE].outcome == "unverifiable"


def test_mismatch_transaction(tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture) -> None:
    spec = module(tmp_path, pin="jdf1:" + "0" * 64)
    before = {p.name: p.read_bytes() for p in spec.iterdir()}
    with pytest.raises(EnrichmentError, match="scoring digest mismatch"):
        run(spec, host, mode="strict")
    assert {p.name: p.read_bytes() for p in spec.iterdir() if p.is_file()} == before
    result = run(spec, host)
    assert "scoring digest mismatch" in caplog.text
    assert result.catalog_scores[SCORE].outcome == "mismatch"
    assert (spec / TABLE).is_file()


@pytest.mark.parametrize("fault", ["md5", "refused"])
def test_https_retries_preserve_destination(tmp_path: Path, host: Host, fault: str) -> None:
    host.fault = fault
    target = tmp_path / "terms.gz"
    target.write_bytes(b"earlier complete file")
    with pytest.raises(PgsCatalogUnavailable):
        host.client.download_scoring_file(SCORE, "GRCh38", target)
    assert len([url for url in host.requests if url.host == "ftp.ebi.ac.uk"]) > 1
    assert {url.scheme for url in host.requests} == {"https"}
    assert target.read_bytes() == b"earlier complete file" and set(tmp_path.iterdir()) == {target}


@pytest.mark.network
@pytest.mark.parametrize("score", [SCORE, OTHER, "PGS000007"])
def test_live_harmonized_terms(tmp_path: Path, score: str) -> None:
    host = Host()
    with PgsCatalogClient() as host.client:
        spec = module(tmp_path, (score,))
        run(spec, host)
        terms = records(spec / TABLE)
        assert {r["pgs_id"] for r in terms} == {score}
        downloaded = tmp_path / "basis.gz"
        host.client.download_scoring_file(score, "GRCh38", downloaded)
        with gzip.open(downloaded, "rt", encoding="utf-8") as stream:
            raw = csv.DictReader((line for line in stream if not line.startswith("#")), delimiter="\t")
            expected = {
                (
                    r.get("hm_rsID") or r.get("rsID") or "",
                    r.get("hm_pos") or "",
                    r["effect_allele"],
                    float(r["effect_weight"]),
                )
                for r in raw
            }
        assert {
            (r["rsid"], r["start"], r["effect_allele"], float(r["coefficient"])) for r in terms
        } == expected


def test_reordered_download_keeps_table_and_shared_licence(
    tmp_path: Path, host: Host, score_lane: Path
) -> None:
    spec = module(tmp_path)
    licence = spec / LICENSING_CSV
    licence.write_text("source,layer,dataset\npgs_catalog,annotation,pgs_catalog_2026-08-26\n")
    run(spec, host)
    assert score_lane.exists()
    host.requests.clear()
    before = (spec / TABLE).read_bytes()
    licences = licence.read_bytes()
    host.files[SCORE] = scoring_file(SCORE, [UNPLACED, BASE])
    run(spec, host, rederive=True)
    assert (spec / TABLE).read_bytes() == before
    assert licence.read_bytes() == licences
    assert {r["dataset"] for r in records(licence) if r["source"] == "pgs_catalog"} == {
        "pgs_catalog_2026-08-26"
    }
    assert any("/rest/score/" in url.path for url in host.requests)


def test_offline_reports_the_stored_fingerprint(
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture, score_lane: Path
) -> None:
    spec = module(tmp_path)
    local = tmp_path / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    local.write_bytes(host.files[SCORE])
    first = run(spec, host, pgs_file=local)
    assert not score_lane.exists()
    host.requests.clear()
    caplog.clear()
    result = run(spec, host, offline=True, rederive=True)
    assert "nobody asked" in caplog.text and first.catalog_scores[SCORE].digest in caplog.text
    assert result.catalog_scores[SCORE].outcome == "unverifiable" and host.requests == []


def test_unreadable_digest_is_an_abstention(
    tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable(rows: list[CatalogScoreTermRow]) -> str:
        raise ValueError("no canonical fingerprint")

    monkeypatch.setattr("just_dna_enricher.catalog_terms.scoring_digest", unavailable)
    spec = module(tmp_path, pin="jdf1:" + "0" * 64)
    result = run(spec, host, mode="strict")
    report = result.catalog_scores[SCORE]
    assert report.outcome == "unverifiable" and report.reason == "no canonical fingerprint"
    assert not (spec / TABLE).exists()


def test_midstream_failure_retries_both_files(tmp_path: Path, host: Host) -> None:
    class BrokenBody(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"partial"
            raise httpx.ReadError("connection reset")

    fetched = []

    def interrupt_once(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".gz"):
            fetched.append(request.url)
            if len(fetched) == 1:
                return httpx.Response(200, stream=BrokenBody())
        return host.respond(request)

    client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(interrupt_once)), gate=PacingGate(0)
    )
    target = tmp_path / "score.gz"
    client.download_scoring_file(SCORE, "GRCh38", target)
    assert len(fetched) == 2 and target.read_bytes() == host.files[SCORE]
    assert set(tmp_path.iterdir()) == {target}


def test_stated_variant_count_does_not_discard_harmonized_terms(tmp_path: Path, host: Host) -> None:
    score = "PGS000028"
    rows = [
        {**BASE, "hm_pos": "62518923", "hm_rsID": "rs10995190", "chr_position": "625189923"},
        {**BASE, "hm_match_pos": "True"},
    ]
    contents = gzip.decompress(scoring_file(score, rows))
    declared = sum(r["hm_match_pos"] == "True" for r in rows)
    host.files[score] = gzip.compress(
        contents.replace(f"#variants_number={len(rows)}".encode(), f"#variants_number={declared}".encode())
    )
    spec = module(tmp_path, (score,))
    result = run(spec, host)
    assert {(r["rsid"], r["start"]) for r in records(spec / TABLE)} == {
        (r["hm_rsID"], r["hm_pos"]) for r in rows
    }
    assert result.catalog_scores[score].position_disagreements == len(rows) - declared


def test_malformed_rest_license_withholds_only_the_score(tmp_path: Path, host: Host) -> None:
    host.client.score(SCORE)["license"] = {"text": ACADEMIC}
    spec = module(tmp_path)
    report = run(spec, host).catalog_scores[SCORE]
    assert report.outcome == "unverifiable" and "license" in report.reason
    assert not (spec / TABLE).exists() and not (spec / LICENSING_CSV).exists()


def test_an_undecodable_body_withholds_its_score_and_never_leaks_httpx(tmp_path: Path, host: Host) -> None:
    """A body httpx cannot decode is not a transport error, so the retry never sees it.

    It must still reach the pass as the client's own type and land as that score's `unverifiable`, the
    withhold `test_pass_exception_contract.py` exempts `prepare_catalog_terms` for: an `httpx` type
    escaping `enrich` would turn a Catalog fault into a crash of the whole run.
    """

    class UndecodableBody(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield b"partial"
            raise httpx.DecodingError("incorrect header check")

    def undecodable(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".gz"):
            return httpx.Response(200, stream=UndecodableBody())
        return host.respond(request)

    host.client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(undecodable)), gate=PacingGate(0)
    )
    target = tmp_path / "score.gz"
    with pytest.raises(PgsCatalogUnavailable):
        host.client.download_scoring_file(SCORE, "GRCh38", target)
    assert set(tmp_path.iterdir()) == set()
    result = run(module(tmp_path), host)
    assert result.catalog_scores[SCORE].outcome == "unverifiable"
    assert "incorrect header check" in result.catalog_scores[SCORE].reason


def test_score_report_lines_equal_on_stored_lap(
    tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    rows = [BASE, {**UNPLACED, "other_allele": "C", "hm_match_pos": "True"}]
    host.files[SCORE] = scoring_file(SCORE, rows)
    spec = module(tmp_path)

    def lines() -> list[str]:
        return [r.getMessage() for r in caplog.records if r.name == "just_dna_enricher.catalog_terms"]

    first = run(spec, host).catalog_scores[SCORE]
    first_lines = lines()
    assert any("score(s) report weight_type NR" in line for line in first_lines)
    counts = (sum(r["hm_match_pos"] == "False" for r in rows), sum(not r.get("other_allele") for r in rows))
    assert any(
        f"{counts[0]} hm_match_pos=False, {counts[1]} without other_allele" in line for line in first_lines
    )
    monkeypatch.setattr(host.client, "download_scoring_file", lambda *args: pytest.fail("unexpected fetch"))
    caplog.clear()
    second = run(spec, host).catalog_scores[SCORE]
    assert lines() == first_lines
    assert first.source == "ebi_rest" and second.source == "stored_table"
    assert second == replace(first, source=second.source)


@pytest.mark.parametrize("stored", [True, False])
def test_absent_report_inputs_are_unknown(tmp_path: Path, host: Host, stored: bool) -> None:
    rows = [{k: v for k, v in BASE.items() if k != "hm_match_pos"}]
    body = gzip.decompress(scoring_file(SCORE, rows)).replace(b"#weight_type=NR\n", b"")
    if not stored:
        host.files[SCORE] = gzip.compress(body)
    else:
        rows = [BASE, UNPLACED]
    spec = module(tmp_path)
    result = run(spec, host)
    if stored:
        table = spec / TABLE
        terms = records(table)
        with table.open("w", newline="") as stream:
            writer = csv.DictWriter(
                stream,
                [k for k in terms[0] if k not in {"weight_type", "hm_match_pos"}],
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(terms)
        result = run(spec, host)
    report = result.catalog_scores[SCORE]
    assert report.weight_type is None and report.position_disagreements is None
    detail = next(
        r.detail for r in read_verification(spec / "verification.json").records if r.check == "scoring_digest"
    )
    assert "weight_type unknown" in detail and "unknown hm_match_pos=False" in detail
    assert f"{sum(not r.get('other_allele') for r in rows)} without other_allele" in detail


def test_failed_refresh_reports_the_retained_terms(
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture, score_lane: Path
) -> None:
    spec = module(tmp_path)
    stored = run(spec, host).catalog_scores[SCORE]
    assert score_lane.exists()
    host.requests.clear()
    caplog.clear()
    host.files[SCORE] = scoring_file(SCORE, [{**BASE, "hm_match_pos": "unreadable"}], weight="beta")
    report = run(spec, host, rederive=True).catalog_scores[SCORE]
    assert "hm_match_pos='unreadable'" in report.reason
    assert report.weight_type == stored.weight_type
    assert report.missing_other_alleles == stored.missing_other_alleles
    assert report.position_disagreements == stored.position_disagreements
    assert "score(s) report weight_type NR" in caplog.text
    assert any("/rest/score/" in url.path for url in host.requests)


def test_offline_cli_reports_unknown_position_count(tmp_path: Path, host: Host) -> None:
    rows = [{k: v for k, v in BASE.items() if k != "hm_match_pos"}]
    spec = module(tmp_path)
    host.files[SCORE] = scoring_file(SCORE, rows)
    run(spec, host)
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline", "--no-answer-store"])
    assert result.exit_code == 0, result.output
    assert "Term counts for" in result.stdout
    missing = sum(not row.get("other_allele") for row in rows)
    assert (
        f"{SCORE} unverifiable (unknown hm_match_pos=False, {missing} without other_allele)" in result.stdout
    )


# GRCh38, just-prs mirror revision 6b3c5ba5c8adf6156f41cfe561a80da6e024e392.
# ebi.jdf1 records only the independent EBI results of the 2026-12-23 trial.
# The RM542 and benchmark gzip downloads also exercise both readers from raw inputs.
PGS_FILES = Path(__file__).with_name("fixtures") / "pgs"


def detail(spec: Path) -> str:
    return next(
        r.detail or ""
        for r in read_verification(spec / "verification.json").records
        if r.check == "scoring_digest"
    )


def forbidden(*args: object, **kwargs: object) -> Never:
    pytest.fail("unexpected network request")


@pytest.mark.parametrize("checksum", ["match", "mismatch", "absent", "malformed"])
def test_local_md5(tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch, checksum: str) -> None:
    spec = module(tmp_path)
    path = tmp_path / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    path.write_bytes(host.files[SCORE])
    if checksum != "absent":
        digest = hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()
        if checksum == "mismatch":
            digest = "0" * len(digest)
        Path(f"{path}.md5").write_text("bad" if checksum == "malformed" else f"{digest}  {path.name}\n")
    monkeypatch.setattr(host.client, "score", forbidden)
    result = run(spec, host, offline=True, pgs_file=path)
    if checksum in {"match", "absent"}:
        assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"], UNPLACED["rsID"]}
        assert "local file" in detail(spec)
        assert ("MD5 verified" if checksum == "match" else "MD5 absent") in detail(spec)
        assert result.catalog_scores[SCORE].digest
    else:
        assert ("MD5 mismatch" if checksum == "mismatch" else "invalid scoring file MD5") in detail(spec)
        assert not (spec / TABLE).exists() and not (spec / LICENSING_CSV).exists()


def test_local_wins_and_rejects_without_fallback(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    run(spec, host)
    host.requests.clear()
    path = tmp_path / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    path.write_bytes(scoring_file(SCORE, [BASE]))
    run(spec, host, pgs_file=path, rederive=True)
    assert "local file" in detail(spec)
    assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"]}
    path.write_bytes(scoring_file(SCORE, [BASE], "OR"))
    assert "ratio weight_type" in run(spec, host, pgs_file=path, rederive=True).catalog_scores[SCORE].reason
    assert not host.requests


def test_local_cli(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    path = PGS_FILES / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    result = CliRunner().invoke(app, ["enrich", str(spec), "--offline", "--pgs-file", str(path)])
    assert result.exit_code == 0, result.output
    assert "MD5 absent" in detail(spec)


def test_score_lane(
    tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    lane = LANES_BY_NAME["pgs"]
    assert lane.ensure is lane.rebuild is lane.publish_repo is None
    assert lane.unpublished and "per score" in lane.unpublished and "mirror" in lane.unpublished
    assert lane.unbuilt and "enrich" in lane.unbuilt
    spec = module(tmp_path)
    initial = run(spec, host).catalog_scores[SCORE]
    assert "EBI" in detail(spec)
    assert lane.resolve() is not None
    status = CliRunner().invoke(app, ["cache", "status"])
    assert status.exit_code == 0
    assert any(line.split()[:2] == ["pgs", "present"] for line in status.output.splitlines())
    monkeypatch.setattr(host.client, "score", forbidden)
    monkeypatch.setattr(host.client, "download_scoring_file", forbidden)
    for offline in (False, True):
        (spec / TABLE).unlink()
        (spec / LICENSING_CSV).unlink()
        assert run(spec, host, offline=offline).catalog_scores[SCORE].digest == initial.digest
        assert "local cache" in detail(spec) and "EBI" in detail(spec)
        assert ACADEMIC in (spec / LICENSING_CSV).read_text()
    assert "CIViC snapshot at" not in caplog.text
    assert {item.name for item in CACHE_LANES if item.resolve() is not None} == {"pgs"}
    module(tmp_path, (OTHER,))
    assert "nobody asked" in run(spec, host, offline=True).catalog_scores[OTHER].reason


@pytest.mark.parametrize("declared", [True, False])
def test_materialization_limit(tmp_path: Path, host: Host, declared: bool) -> None:
    spec = module(tmp_path)
    size = len([BASE, UNPLACED])
    host.client.score(SCORE)["variants_number"] = size if declared else size - 1
    report = run(spec, host, max_score_terms=size - 1).catalog_scores[SCORE]
    assert f"{size} terms" in report.reason and "max_score_terms" in report.reason
    assert not (spec / TABLE).exists()
    assert any(r.host == "ftp.ebi.ac.uk" for r in host.requests) is not declared
    assert run(spec, host, max_score_terms=size).catalog_scores[SCORE].digest
    (spec / TABLE).unlink()
    assert "max_score_terms" in run(spec, host, offline=True, max_score_terms=0).catalog_scores[SCORE].reason
    assert not (spec / TABLE).exists()


def mirror_client(fault: str = "") -> PgsMirrorClient:
    def serve(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/datasets/just-dna-seq/pgs-catalog":
            return httpx.Response(
                200,
                json={
                    "sha": "recorded",
                    "lastModified": None if fault == "undated" else "2026-10-27T00:00:00Z",
                },
            )
        assert path.startswith("/datasets/just-dna-seq/pgs-catalog/resolve/recorded/data/scores/")
        if fault == "missing":
            raise httpx.ReadError("interrupted")
        if fault == "absent":
            return httpx.Response(404)
        if fault == "header":
            data = io.BytesIO()
            pl.DataFrame({"rsID": ["rs1"]}).write_parquet(data)
            return httpx.Response(200, content=data.getvalue())
        return httpx.Response(200, content=(PGS_FILES / Path(path).name).read_bytes())

    return PgsMirrorClient(transport=httpx.MockTransport(serve))


def test_missing_mirror_repository_does_not_block_ebi(
    tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(LANES_BY_NAME, "pgs", replace(LANES_BY_NAME["pgs"], mirror_repo=None))
    client = PgsMirrorClient(transport=httpx.MockTransport(forbidden))
    assert run(module(tmp_path), host, download=True, mirror=client).catalog_scores[SCORE].digest
    with pytest.raises(PgsMirrorUnavailable, match="no repository configured"):
        client.revision()


def test_mirror_fingerprints(tmp_path: Path, host: Host) -> None:
    pins = dict(line.split() for line in (PGS_FILES / "ebi.jdf1").read_text().splitlines())
    assert {p.name.split("_")[0] for p in PGS_FILES.glob("*.parquet")} == set(pins)
    gzips = set(PGS_FILES.glob("*.txt.gz"))
    assert PGS_FILES / "PGS000007_hmPOS_GRCh38.txt.gz" in gzips
    for path in gzips:
        score = path.name.split("_")[0]
        with gzip.open(path, "rt") as stream:
            rows, _ = catalog_terms._read_file(stream, score, "GRCh38")
        assert scoring_digest(rows) == pins[score]
        if score == "PGS000007":
            sites = {(r.chrom, r.start) for r in rows if r.start is not None}
            alleles = {(r.chrom, r.start, r.effect_allele) for r in rows if r.start is not None}
            assert len(alleles) > len(sites)

    host.fault = "refused"
    host.files = dict.fromkeys(pins, host.files[SCORE])
    spec = module(tmp_path, tuple(pins))
    result = run(spec, host, download=True, mirror=mirror_client())
    assert {k: r.digest for k, r in result.catalog_scores.items()} == pins
    assert "mirror 2026-10-27" in detail(spec)
    assert {r["source"] for r in records(spec / LICENSING_CSV) if ACADEMIC in r["notice"]} == {
        f"pgs_catalog:{s}" for s in pins
    }
    (spec / TABLE).unlink()
    cached = run(spec, host, offline=True)
    assert {(r.source, r.source_release) for r in cached.catalog_scores.values()} == {
        ("local_cache", "2026-10-27")
    }
    assert "local cache" in detail(spec) and "mirror 2026-10-27" in detail(spec)


def test_cache_failure_keeps_verified_answer(
    tmp_path: Path, host: Host, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def fail(*args: object, **kwargs: object) -> Never:
        raise OSError("disk full")

    monkeypatch.setattr(catalog_terms, "_store", fail)
    assert run(module(tmp_path), host).catalog_scores[SCORE].digest
    assert "Could not cache Catalog score" in caplog.text
    assert LANES_BY_NAME["pgs"].resolve() is None


def test_local_unknown_licence_preserves_existing_terms(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    run(spec, host)
    before = (spec / LICENSING_CSV).read_bytes()
    run(spec, host, offline=True, rederive=True, pgs_file=PGS_FILES)
    assert (spec / LICENSING_CSV).read_bytes() == before


@pytest.mark.parametrize("status", [404, 410])
def test_rest_response_does_not_fall_back(tmp_path: Path, host: Host, status: int) -> None:
    host.client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status))),
        gate=PacingGate(0),
    )
    spec = module(tmp_path)
    assert run(spec, host).catalog_scores[SCORE].outcome == "unverifiable"
    assert not (spec / TABLE).exists()


def test_local_over_limit_names_header_count(tmp_path: Path, host: Host) -> None:
    path = PGS_FILES / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    spec = module(tmp_path)
    limit = 1
    result = run(spec, host, offline=True, pgs_file=path, max_score_terms=limit)
    with gzip.open(path, "rt") as stream:
        declared = next(line.strip().split("=")[1] for line in stream if line.startswith("#variants_number="))
    assert f"{declared} terms exceed max_score_terms" in result.catalog_scores[SCORE].reason
    assert not (spec / TABLE).exists()


def test_wrong_local_name(tmp_path: Path, host: Host) -> None:
    wrong = tmp_path / "wrong.txt.gz"
    wrong.write_bytes(host.files[SCORE])
    with pytest.raises(EnrichmentError, match="expected a harmonized file for a bound score"):
        run(module(tmp_path), host, pgs_file=wrong)
    assert not host.requests


def test_corrupt_cache_withholds(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    run(spec, host)
    root = LANES_BY_NAME["pgs"].resolve()
    assert root is not None
    (cache,) = (root / "data").glob("*.parquet")
    cache.write_bytes((PGS_FILES / cache.name).read_bytes())
    before = (spec / TABLE).read_bytes()
    result = run(spec, host, offline=True, rederive=True)
    assert "invalid cached score or digest" in result.catalog_scores[SCORE].reason
    assert before == (spec / TABLE).read_bytes()


@pytest.mark.parametrize("fault", ["undated", "missing", "header", "limit"])
def test_failed_mirror_leaves_no_partial_score(tmp_path: Path, host: Host, fault: str) -> None:
    host.fault = "refused"
    spec = module(tmp_path)
    reason = (
        run(spec, host, max_score_terms=0, download=True, mirror=mirror_client(fault))
        .catalog_scores[SCORE]
        .reason
    )
    if fault == "undated":
        assert "undated or unpinned PGS mirror" in reason
    elif fault == "missing":
        assert "PGS mirror unavailable" in reason and "interrupted" in reason
    elif fault == "header":
        assert "missing pgs_catalog_header" in reason
    else:
        assert "terms exceed max_score_terms" in reason
    assert not (spec / TABLE).exists() and not (spec / LICENSING_CSV).exists()
    assert LANES_BY_NAME["pgs"].resolve() is None


def test_md5_failure_cannot_use_mirror(tmp_path: Path, host: Host) -> None:
    host.fault = "md5"
    assert "scoring file MD5 mismatch" in run(module(tmp_path), host).catalog_scores[SCORE].reason
    assert LANES_BY_NAME["pgs"].resolve() is None


def test_combined_cli_offline_and_limit(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    path = PGS_FILES / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    args = ["enrich-and-compile", str(spec), str(tmp_path / "out"), "--offline", "--pgs-file", str(path)]
    limited = CliRunner().invoke(app, [*args, "--max-score-terms", "0"])
    assert limited.exit_code == 1 and "max_score_terms=0" in limited.output
    assert "max_score_terms=0" in detail(spec), limited.output
    assert not (spec / TABLE).exists()
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    assert (tmp_path / "out" / "manifest.json").exists()


@pytest.mark.parametrize("directory", [False, True])
def test_file_conflict_before_write(tmp_path: Path, host: Host, directory: bool) -> None:
    spec = module(tmp_path)
    run(spec, host)
    path = tmp_path / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    path.write_bytes(scoring_file(SCORE, [BASE]))
    md5 = Path(f"{path}.md5")
    md5.write_text("0" * 32 + f"  {path.name}")
    before = {p: p.read_bytes() for p in spec.rglob("*") if p.is_file()}
    supplied = tmp_path if directory else path
    with pytest.raises(EnrichmentError) as refused:
        run(spec, host, pgs_file=supplied)
    assert "has a stored table" in str(refused.value) and "--rederive" in str(refused.value)
    assert SCORE in str(refused.value) and str(path) in str(refused.value)
    assert before == {p: p.read_bytes() for p in spec.rglob("*") if p.is_file()}
    assert "MD5 mismatch" in run(spec, host, rederive=True, pgs_file=supplied).catalog_scores[SCORE].reason
    assert before[spec / TABLE] == (spec / TABLE).read_bytes()
    md5.write_text(hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest() + f"  {path.name}")
    result = CliRunner().invoke(
        app,
        [
            "enrich-and-compile",
            str(spec),
            str(tmp_path / "out"),
            "--offline",
            "--rederive",
            "--pgs-file",
            str(supplied),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "MD5 verified" in detail(spec)
    assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"]}


def test_rederive_refreshes_lane_and_keeps_it_on_outage(tmp_path: Path, host: Host, score_lane: Path) -> None:
    spec = module(tmp_path)
    first = run(spec, host).catalog_scores[SCORE]
    host.files[SCORE] = scoring_file(SCORE, [BASE])
    second = run(spec, host, rederive=True).catalog_scores[SCORE]
    assert first.digest != second.digest
    (cache,) = score_lane.rglob("*.parquet")
    assert pl.read_parquet_metadata(cache)["scoring_digest"] == second.digest
    before = cache.read_bytes()
    host.fault = "refused"
    run(spec, host, rederive=True, download=True, mirror=mirror_client("missing"))
    assert cache.read_bytes() == before
    assert {r["rsid"] for r in records(spec / TABLE)} == {BASE["hm_rsID"]}


def test_bad_lane_named_and_replaced(tmp_path: Path, host: Host, score_lane: Path) -> None:
    spec = module(tmp_path)
    first = run(spec, host).catalog_scores[SCORE]
    (spec / TABLE).unlink()
    (cache,) = score_lane.rglob("*.parquet")
    cache.write_bytes(b"truncated")
    run(spec, host, offline=True)
    assert "could not read" in detail(spec) and str(cache) in detail(spec)
    (status,) = lane_status([LANES_BY_NAME["pgs"]])
    assert status.state == "unreadable" and str(cache) in (status.unreadable_reason or "")
    assert run(spec, host).catalog_scores[SCORE].digest == first.digest
    assert str(cache) in detail(spec)
    assert pl.read_parquet_metadata(cache)["scoring_digest"] == first.digest


def test_disabled_write(tmp_path: Path, host: Host, score_lane: Path) -> None:
    result = run(module(tmp_path), host, write=False)
    assert not score_lane.exists()
    assert host.requests and result.catalog_scores[SCORE].digest


@pytest.mark.parametrize("offline", [False, True])
def test_disabled_mirror(tmp_path: Path, host: Host, score_lane: Path, offline: bool) -> None:
    host.fault = "refused"
    spec = module(tmp_path)
    result = run(spec, host, offline=offline, download=offline)
    assert not score_lane.exists()
    report = result.catalog_scores[SCORE]
    assert report.digest is None and report.source is None
    record = next(r for r in result.own_verification_records if r.check == "scoring_digest")
    if offline:
        assert not host.requests and record.skipped == "offline"
        assert "nobody asked (--offline)" in report.reason
    else:
        assert any("/rest/score/" in url.path for url in host.requests)
        assert "EBI could not be asked" in report.reason
        assert "mirror not asked: download=False" in report.reason
        assert record.skipped is None and record.undecided == len(result.catalog_scores)


def test_second_module_recovers_pending_terms(tmp_path: Path, host: Host, score_lane: Path) -> None:
    first = module(tmp_path)
    healthy = host.client
    host.client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(503))),
        gate=PacingGate(0),
    )
    mirrored = run(first, host, download=True, mirror=mirror_client()).catalog_scores[SCORE]
    (cache,) = score_lane.rglob("*.parquet")
    assert pl.read_parquet_metadata(cache)["pending_terms"] == "true"
    host.client = healthy
    second = module(tmp_path / "second")
    cached = run(second, host, download=True).catalog_scores[SCORE]
    assert cached.digest == mirrored.digest
    assert {url.path for url in host.requests} == {f"/rest/score/{SCORE}"}
    assert {r["source"] for r in records(second / LICENSING_CSV) if ACADEMIC in r["notice"]} == {
        f"pgs_catalog:{SCORE}"
    }
    assert pl.read_parquet_metadata(cache)["license"] == ACADEMIC


def test_cached_limit_never_refetches(tmp_path: Path, host: Host, score_lane: Path) -> None:
    spec = module(tmp_path)
    run(spec, host, download=True)
    (cache,) = score_lane.rglob("*.parquet")
    limit = pl.read_parquet(cache).height - 1
    host.requests.clear()
    report = run(module(tmp_path / "second"), host, download=True, max_score_terms=limit).catalog_scores[
        SCORE
    ]
    assert f"terms exceed max_score_terms={limit}" in report.reason
    assert "could not read" not in report.reason and not host.requests
    assert report.digest is None


@pytest.mark.parametrize("local", [False, True])
def test_verified_source_detail_stays_out_of_reason(
    tmp_path: Path, host: Host, score_lane: Path, local: bool
) -> None:
    path = PGS_FILES / f"{SCORE}_hmPOS_GRCh38.txt.gz"
    pins = dict(line.split() for line in (PGS_FILES / "ebi.jdf1").read_text().splitlines())
    if not local:
        host.fault = "refused"
        run(module(tmp_path), host, download=True, mirror=mirror_client())
        (cache,) = score_lane.rglob("*.parquet")
        # Round one's cache held the date in the origin alone.
        metadata = pl.read_parquet_metadata(cache)
        pl.read_parquet(cache).write_parquet(
            cache, metadata={k: metadata[k] for k in ("origin", "scoring_digest", "license")}
        )
    spec = module(tmp_path / "verified", pin=pins[SCORE])
    report = run(spec, host, offline=True, pgs_file=path if local else None).catalog_scores[SCORE]
    assert report.outcome == "verified" and report.reason == ""
    if local:
        assert "MD5 absent" in detail(spec)
    else:
        assert report.source_release == "2026-10-27" and "just-prs mirror 2026-10-27" in detail(spec)


def test_score_source_vocabulary() -> None:
    schema = TypeAdapter(catalog_terms.ScoreReport).json_schema()
    marker = schema["properties"]["source"]["vocabulary"]
    assert marker["closed"] and set(marker["options"]) == catalog_terms.SCORE_SOURCES
    report = catalog_terms.ScoreReport(source="ebi-rest")
    assert report.source == "ebi_rest"
    with pytest.raises(ValidationError, match="source"):
        report.source = "free text"
    with pytest.raises(ValidationError, match="source"):
        catalog_terms.ScoreReport(source="free text")


def test_source_examples_group_different_releases_together(tmp_path: Path, host: Host) -> None:
    releases = {
        p.stem: release
        for p in sorted((ROOT / "assets/pgs_catalog").glob("PGS*.json"))
        if (release := json.loads(p.read_text()).get("date_release"))
    }
    assert len(set(releases.values())) > 1
    for score, release in releases.items():
        host.files[score] = scoring_file(score, [BASE])
        host.client.score(score)["date_release"] = release
    spec = module(tmp_path, tuple(releases))
    reports = run(spec, host).catalog_scores
    assert {key: report.source_release for key, report in reports.items()} == releases
    assert f"{len(releases)} score(s) from EBI" in detail(spec)


def test_score_release_from_rest(tmp_path: Path, host: Host) -> None:
    release = json.loads((ROOT / "assets/pgs_catalog" / f"{SCORE}.json").read_text())["date_release"]
    host.client.score(SCORE)["date_release"] = release
    spec = module(tmp_path)
    report = run(spec, host).catalog_scores[SCORE]
    assert report.source_release == release and report.source == "ebi_rest"
    (spec / TABLE).unlink()
    cached = run(spec, host, offline=True).catalog_scores[SCORE]
    assert cached.source_release == release and cached.source == "local_cache"


def test_sources_grouped_even_after_cap(tmp_path: Path, host: Host) -> None:
    scores = tuple(f"PGS{i:06}" for i in range(1, 8))
    host.files = {score: scoring_file(score, [BASE]) for score in scores}
    local = tmp_path / f"{scores[-1]}_hmPOS_GRCh38.txt.gz"
    local.write_bytes(host.files[scores[-1]])
    spec = module(tmp_path, scores)
    reports = run(spec, host, pgs_file=local).catalog_scores
    assert reports[scores[-1]].source == "pgs_file" and reports[scores[-1]].source_release is None
    assert "local file" in detail(spec) and scores[-1] in detail(spec)
    assert {k for k, v in reports.items() if v.source == "ebi_rest"} == set(scores[:-1])
    assert f"{len(scores) - 1} score(s) from EBI" in detail(spec)


@pytest.mark.parametrize("fault", ["html", "transport", "503", "429", "shape", "nested", "count", "absent"])
def test_rest_outage_and_terms_recovery(tmp_path: Path, host: Host, score_lane: Path, fault: str) -> None:
    requests: list[str] = []

    def serve(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        if fault == "transport":
            raise httpx.ConnectError("refused")
        if fault.isdigit():
            return httpx.Response(int(fault))
        if fault == "count":
            return httpx.Response(200, json={"variants_number": []})
        if fault == "nested":
            return httpx.Response(200, json={"ftp_harmonized_scoring_files": []})
        if fault == "shape":
            return httpx.Response(200, json=[])
        return httpx.Response(200, text="<html>maintenance</html>")

    healthy = host.client
    host.client = PgsCatalogClient(
        client=httpx.Client(transport=httpx.MockTransport(serve)), gate=PacingGate(0)
    )
    spec = module(tmp_path)
    report = run(spec, host, download=True, mirror=mirror_client(fault)).catalog_scores[SCORE]
    assert "EBI could not be asked" in detail(spec)
    assert (len(requests) > 1) == (fault in {"transport", "503", "429"})
    if fault == "absent":
        assert "mirror has no file" in detail(spec) and "mirror unavailable" not in detail(spec)
        assert not score_lane.exists()
        return
    assert report.source == "just_prs_mirror" and report.source_release == "2026-10-27"
    assert f"just-prs mirror {report.source_release}" in detail(spec)
    (cache,) = score_lane.rglob("*.parquet")
    assert pl.read_parquet_metadata(cache)["origin"] == f"just-prs mirror {report.source_release}"

    def licence() -> dict[str, str]:
        return next(r for r in records(spec / LICENSING_CSV) if r["source"] == f"pgs_catalog:{SCORE}")

    unknown = licence()
    assert not any(
        unknown[k] for k in ("license", "license_sha256", "commercial_use", "share_alike", "redistribution")
    )
    assert "score terms unknown" in detail(spec)
    run(spec, host)
    # A malformed file list need not prevent reading the licence field on its own.
    assert ("EBI terms unavailable" in detail(spec)) == (fault != "nested")
    assert "score terms unknown" in detail(spec) and not licence()["license"]
    host.client = healthy
    before = (spec / TABLE).read_bytes()
    run(spec, host)
    assert {url.host for url in host.requests} and all("/rest/score/" in url.path for url in host.requests)
    assert ACADEMIC in licence()["notice"] and (spec / TABLE).read_bytes() == before
    assert pl.read_parquet_metadata(cache)["license"] == ACADEMIC
    assert licence()["license_sha256"]
    if fault == "html":
        pinned = (spec / TABLE).stat()
        host.requests.clear()
        run(spec, host)
        assert not host.requests and (spec / TABLE).stat().st_ino == pinned.st_ino
