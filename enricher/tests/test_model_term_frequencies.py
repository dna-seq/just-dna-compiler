"""Same-allele comparisons through the frequency pass and the gnomAD HTTP client."""

import csv
import gzip
import inspect
import json
import re
from pathlib import Path

import httpx
import pytest
import yaml
from just_dna_enricher.catalog_terms import _read_file
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import enrich
from just_dna_enricher.frequencies import FrequencyEnrichmentError, enrich_frequencies
from just_dna_enricher.gnomad import FREQUENCY_DATASET_LABEL, GnomadClient
from just_dna_enricher.model_frequencies import model_frequencies
from just_dna_enricher.net import PacingGate
from just_dna_enricher.pass_species import SpeciesDeclarationError, SpeciesDecline, SpeciesMismatch
from typer.testing import CliRunner

ASSETS = Path(__file__).resolve().parents[2] / "assets"


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@pytest.mark.parametrize("populations", [None, ["afr"]])
@pytest.mark.parametrize("mode", ["strict", "best_effort"])
@pytest.mark.parametrize("source", ["authored", "catalog", "catalog_no_rsid"])
def test_frequency_roster_and_comparison(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, source: str, mode: str, populations: list[str] | None
) -> None:
    data = json.loads((ASSETS / "gnomad_v4.1_variant_payload.json").read_text())["data"]
    nodes = {
        node["variant_id"]: node for node in data.values() if isinstance(node, dict) and node.get("joint")
    }
    requested: set[str] = set()

    def respond(request: httpx.Request) -> httpx.Response:
        query = json.loads(request.content)["query"]
        result = {}
        for alias, field, value in re.findall(r'(v\d+): variant\((rsid|variantId): "([^"]+)"', query):
            if field == "rsid":
                result[alias] = next((n for n in nodes.values() if value in n["rsids"]), None)
            else:
                requested.add(value)
                result[alias] = nodes.get(value)
        return httpx.Response(200, json={"data": result})

    rows = []
    expected = set()
    for vid, node in nodes.items():
        chrom, pos, ref, alt = vid.split("-")
        rsid = node["rsids"][0]
        frequency = node["joint"]["ac"] / node["joint"]["an"]
        # Both a real palindromic ALT that differs and a counted REF that agrees.
        effect, stated = (alt, 1 - frequency) if {ref, alt} == {"A", "T"} else (ref, 1 - frequency)
        if effect == alt:
            expected.add((chrom, pos, effect))
        row = {
            "rsid": rsid,
            "chrom": chrom,
            "start": pos,
            "effect_allele": effect,
            "effect_allele_frequency": str(stated),
        }
        if source == "authored":
            row.update(model="score", ref=ref, alts=alt, coefficient="1")
        else:
            row.update(
                pgs_id="PGS000001",
                rsid=rsid if source == "catalog" else "",
                source="pgs_catalog:PGS000001",
                source_build="GRCh38",
                other_allele=alt if effect == ref else ref,
                coefficient="1",
            )
        rows.append(row)
    write_rows(tmp_path / ("model_terms.csv" if source == "authored" else "catalog_score_terms.csv"), rows)
    (tmp_path / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,source,status\n"
    )
    client = GnomadClient(gate=PacingGate(0), _client=httpx.Client(transport=httpx.MockTransport(respond)))
    result = enrich_frequencies(tmp_path, mode=mode, client=client, populations=populations)
    if populations:
        assert {r.population for r in result.rows} <= set(populations)
    assert set(nodes) <= requested
    assert {(r.chrom, str(r.start), r.ref, r.alt) for r in result.rows} == {
        tuple(v.split("-")) for v in nodes
    }
    assert expected and {k for k in expected if ":".join(k) in caplog.text} == expected
    assert "stated effect-allele frequency differs" in caplog.text
    assert "strand-ambiguous" in caplog.text
    assert len(result.model_frequency_differences) == len(expected)
    if populations:
        return
    client._client.close()
    repeated = enrich_frequencies(tmp_path, client=client, populations=populations, max_frequency_terms=0)
    assert repeated.model_frequency_differences == result.model_frequency_differences


def test_offline_pinned_frequency_only_compares_identified_alleles(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    resolution = {
        "chrom": "11",
        "start": "5227002",
        "rsid": "rs334",
        "ref": "T",
        "alts": "A,G",
        "status": "resolved",
        "source": "cache",
        "variant_key": "rs334",
        "genome_build": "GRCh38",
    }
    write_rows(tmp_path / "resolution.csv", [resolution])
    terms = [
        {
            "rsid": "rs334",
            "effect_allele": effect,
            "effect_allele_frequency": "0.9",
            "coefficient": "1",
            "model": model,
        }
        for model, effect in (("alt", "A"), ("reference", "T"), ("missing", "C"))
    ]
    write_rows(tmp_path / "model_terms.csv", terms)
    write_rows(
        tmp_path / "frequencies.csv",
        [
            {
                "chrom": "11",
                "start": "5227002",
                "ref": "T",
                "alt": "A",
                "population": "global",
                "variant_key": "rs334",
                "source": "gnomad",
                "dataset": FREQUENCY_DATASET_LABEL,
                "status": "resolved",
                "allele_count": "1",
                "allele_number": "10",
            }
        ],
    )
    result = enrich_frequencies(tmp_path, offline=True)
    assert len(result.model_frequency_differences) == 1
    assert "11:5227002:A" in caplog.text and "11:5227002:T" not in caplog.text


def test_terms_without_a_frequency_still_enter_the_roster(tmp_path: Path) -> None:
    row = {
        "chrom": "11",
        "start": "5227002",
        "ref": "T",
        "alts": "A",
        "effect_allele": "A",
        "coefficient": "1",
        "model": "score",
    }
    write_rows(tmp_path / "model_terms.csv", [row])
    (tmp_path / "resolution.csv").write_text("variant_key,chrom,start,ref,alts\n")
    data = json.loads((ASSETS / "gnomad_v4.1_variant_payload.json").read_text())["data"]
    node = next(
        n
        for n in data.values()
        if isinstance(n, dict) and n.get("joint") and n["variant_id"] == "11-5227002-T-A"
    )
    http = httpx.Client(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"data": {"v0": node}}))
    )
    client = GnomadClient(gate=PacingGate(0), _client=http)
    with pytest.raises(FrequencyEnrichmentError, match="max_frequency_terms=0"):
        enrich_frequencies(tmp_path, client=client, max_frequency_terms=0)
    assert "max_frequency_terms" not in inspect.signature(enrich).parameters
    assert not (tmp_path / "frequencies.csv").exists()
    refusal = CliRunner().invoke(app, ["frequencies", str(tmp_path), "--max-frequency-terms", "0"])
    assert refusal.exit_code == 1 and "max_frequency_terms=0" in refusal.output
    result = enrich_frequencies(tmp_path, client=client, max_frequency_terms=1)
    http.close()
    assert enrich_frequencies(tmp_path, client=client, max_frequency_terms=0).rows == result.rows
    assert {(r.chrom, str(r.start), r.ref, r.alt) for r in result.rows} == {
        (row["chrom"], row["start"], row["ref"], row["alts"])
    }
    assert result.model_frequency_differences == []


@pytest.mark.parametrize("frequencies", [False, True])
def test_combined_frequency_limit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, frequencies: bool) -> None:
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.ensure_snapshot", lambda *args: None)
    monkeypatch.setattr(
        "just_dna_enricher.enrich.orchestration.ensure_clinvar_snapshot", lambda *args, **kwargs: None
    )
    monkeypatch.setattr("just_dna_enricher.sequences.SequenceProxy.proxy", lambda *args, **kwargs: None)
    data = json.loads((ASSETS / "gnomad_v4.1_variant_payload.json").read_text())["data"]
    node = next(n for n in data.values() if isinstance(n, dict) and n.get("joint"))
    chrom, start, ref, alt = node["variant_id"].split("-")
    write_rows(
        tmp_path / "model_terms.csv",
        [
            {
                "chrom": chrom,
                "start": start,
                "ref": ref,
                "alts": alt,
                "model": "score",
                "effect_allele": alt,
                "coefficient": "1",
            }
        ],
    )
    args = [
        "enrich-and-compile",
        str(tmp_path),
        str(tmp_path / "out"),
        "--no-clinvar",
        "--no-gnomad",
        "--max-frequency-terms",
        "0",
    ]
    if frequencies:
        args.append("--frequencies")
    refusal = CliRunner().invoke(app, args)
    if frequencies:
        assert refusal.exit_code == 1 and "max_frequency_terms=0" in refusal.output
        assert (tmp_path / "resolution.csv").exists()
    else:
        assert refusal.exit_code == 2
        assert "--max-frequency-terms requires --frequencies" in refusal.output
        assert not (tmp_path / "resolution.csv").exists()
    assert not (tmp_path / "frequencies.csv").exists() and not (tmp_path / "out").exists()


def test_enrich_has_no_frequency_limit(tmp_path: Path) -> None:
    refusal = CliRunner().invoke(app, ["enrich", str(tmp_path), "--max-frequency-terms", "0", "--offline"])
    assert refusal.exit_code == 2 and "--max-frequency-terms" in refusal.output


def test_direct_model_frequencies_refuses_before_gnomad(tmp_path: Path) -> None:
    dog = ASSETS.parent / "reference_examples" / "fgf5_dog_long_hair"
    declaration = yaml.safe_load((dog / "module_spec.yaml").read_text())
    with (dog / "variants.csv").open() as stream:
        variant = next(csv.DictReader(stream))
    (tmp_path / "module_spec.yaml").write_text(yaml.safe_dump(declaration))
    write_rows(
        tmp_path / "model_terms.csv",
        [
            {
                "model": variant["gene"],
                "rsid": variant["rsid"],
                "effect_allele": variant["alts"],
                "coefficient": "1",
            }
        ],
    )

    def unexpected(request: httpx.Request) -> httpx.Response:
        pytest.fail(f"asked gnomAD about {variant['rsid']}")

    with httpx.Client(transport=httpx.MockTransport(unexpected)) as http:
        client = GnomadClient(gate=PacingGate(0), _client=http)
        with pytest.raises(SpeciesMismatch, match=r"frequencies \(model_frequencies\)") as refused:
            model_frequencies(tmp_path, [], client, FrequencyEnrichmentError)
        # GRCh38 lets an unplaced rsID reach gnomAD unless the declaration is checked first.
        declaration["genome_build"] = "GRCh38"
        (tmp_path / "module_spec.yaml").write_text(yaml.safe_dump(declaration))
        with pytest.raises(SpeciesDeclarationError, match="disagrees with genome_build"):
            model_frequencies(tmp_path, [], client, FrequencyEnrichmentError)
    assert refused.value.declined == SpeciesDecline(
        model_frequencies.__name__, "gnomAD", declaration["species"]
    )


def test_limit_before_any_catalog_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = Path(__file__).with_name("fixtures") / "pgs" / "PGS000028_hmPOS_GRCh38.txt.gz"
    with gzip.open(path, "rt") as stream:
        terms, _ = _read_file(stream, "PGS000028", "GRCh38")
    write_rows(tmp_path / "catalog_score_terms.csv", [row.model_dump(mode="json") for row in terms])
    client = GnomadClient()
    calls: set[str] = set()

    def record(rsids: list[str]) -> dict[str, list[dict[str, str]]]:
        calls.update(rsids)
        return {}

    monkeypatch.setattr(client, "resolve_rsids", record)
    limit = len(terms) - 1
    with pytest.raises(
        FrequencyEnrichmentError,
        match=f"{len(terms)} uncovered model terms exceed max_frequency_terms={limit}",
    ) as caught:
        model_frequencies(tmp_path, [], client, FrequencyEnrichmentError, max_frequency_terms=limit)
    assert "gnomAD was not asked" in str(caught.value) and not calls
    assert model_frequencies(
        tmp_path, [], client, FrequencyEnrichmentError, max_frequency_terms=len(terms)
    ) == model_frequencies(tmp_path, [], client, FrequencyEnrichmentError)
    assert calls == {r.rsid for r in terms if r.rsid}
    model_frequencies(tmp_path, [], None, FrequencyEnrichmentError, max_frequency_terms=0)
