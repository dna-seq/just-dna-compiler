"""Bound PGS models through the HTTP client, enrich transaction and real compiler."""

import csv
import gzip
import hashlib
import io
import logging
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich
from just_dna_enricher.net import PacingGate
from just_dna_enricher.pgs import PgsCatalogClient, PgsCatalogUnavailable
from just_dna_format import verification
from just_dna_format.layout import LICENSING_CSV
from just_dna_format.pgs import CatalogScoreTermRow, scoring_digest
from just_dna_format.verification import read_verification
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
    monkeypatch.setattr(verification, "VERIFICATION_DIFFICULTY_BITS", 8)
    return Host()


def module(root: Path, scores: tuple[str, ...] = (SCORE,), pin: str = "") -> Path:
    spec = root / "spec"
    spec.mkdir(exist_ok=True)
    (spec / "module_spec.yaml").write_bytes(
        (ROOT / "reference_examples/pleiotropy_tradeoff/module_spec.yaml").read_bytes()
    )
    (spec / "pgs.csv").write_text(
        "pgs_id,model,scoring_digest\n"
        + "".join(f"{score},model{i},{pin}\n" for i, score in enumerate(scores))
    )
    return spec


def run(
    spec: Path, host: Host, *, mode: str = "best_effort", offline: bool = False, rederive: bool = False
) -> EnrichmentResult:
    return enrich(
        spec,
        pgs_client=host.client,
        declared_use="non_commercial",
        mode=mode,
        offline=offline,
        rederive=rederive,
        download=False,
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
def test_failed_rederive_preserves_rows(tmp_path: Path, host: Host, fault: str, reason: str) -> None:
    spec = module(tmp_path)
    run(spec, host)
    before = (spec / TABLE).read_bytes()
    host.fault = fault
    host.files[SCORE] = b"broken" if fault == "gzip" else scoring_file(SCORE, [BASE], build="GRCh37")
    result = run(spec, host, rederive=True)
    assert result.catalog_scores[SCORE].outcome == "unverifiable"
    assert reason in result.catalog_scores[SCORE].reason
    assert (spec / TABLE).read_bytes() == before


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


def test_reordered_download_keeps_table_and_shared_licence(tmp_path: Path, host: Host) -> None:
    spec = module(tmp_path)
    licence = spec / LICENSING_CSV
    licence.write_text("source,layer,dataset\npgs_catalog,annotation,pgs_catalog_2026-08-26\n")
    run(spec, host)
    before = (spec / TABLE).read_bytes()
    licences = licence.read_bytes()
    host.files[SCORE] = scoring_file(SCORE, [UNPLACED, BASE])
    run(spec, host, rederive=True)
    assert (spec / TABLE).read_bytes() == before
    assert licence.read_bytes() == licences
    assert {r["dataset"] for r in records(licence) if r["source"] == "pgs_catalog"} == {
        "pgs_catalog_2026-08-26"
    }


def test_offline_reports_the_stored_fingerprint(
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture
) -> None:
    spec = module(tmp_path)
    first = run(spec, host)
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
    assert second == first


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
    tmp_path: Path, host: Host, caplog: pytest.LogCaptureFixture
) -> None:
    spec = module(tmp_path)
    stored = run(spec, host).catalog_scores[SCORE]
    caplog.clear()
    host.files[SCORE] = scoring_file(SCORE, [{**BASE, "hm_match_pos": "unreadable"}], weight="beta")
    report = run(spec, host, rederive=True).catalog_scores[SCORE]
    assert "hm_match_pos='unreadable'" in report.reason
    assert report.weight_type == stored.weight_type
    assert report.missing_other_alleles == stored.missing_other_alleles
    assert report.position_disagreements == stored.position_disagreements
    assert "score(s) report weight_type NR" in caplog.text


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
