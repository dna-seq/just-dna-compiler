"""RM753/754. Replay the two shapes measured on 2026-12-27 without a socket.

The phenotype rows use the September snapshot's text and scores. Reconstruct lookupkey
membership and the string cases from the probe in ROADMAP. IDs are local fixture labels.
"""

import ast
import csv
import inspect
import json
import textwrap
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path

import httpx
import polars as pl
import pytest
from just_dna_enricher import cpic, cpic_build
from just_dna_enricher.cpic import CpicClient, CpicDiplotype, CpicError, CpicSnapshotClient
from just_dna_enricher.pgx_draft import _recommendation_rows, draft_gene

from enricher.tests.test_pgx_draft import _spec

_FIXTURE = Path(__file__).parent / "fixtures" / "cpic_lookupkey.json"


@pytest.fixture
def tables() -> dict[str, list[dict[str, object]]]:
    records = json.loads(_FIXTURE.read_text())
    records["diplotype"] = [
        {
            "genesymbol": "CYP2C9",
            "diplotype": "*1/*1",
            "generesult": "Normal Metabolizer",
            "totalactivityscore": "2.0",
        },
        {
            "genesymbol": "CYP2C9",
            "diplotype": "*1/*2",
            "generesult": "Intermediate Metabolizer",
            "totalactivityscore": "1.5",
        },
        {
            "genesymbol": "CYP2C9",
            "diplotype": "*1/*3",
            "generesult": "Intermediate Metabolizer",
            "totalactivityscore": "1.0",
        },
    ]
    return records


@pytest.fixture
def live(tables: dict[str, list[dict[str, object]]]) -> Iterator[CpicClient]:
    def respond(request: httpx.Request) -> httpx.Response:
        rows = tables.get(request.url.path.rsplit("/", 1)[-1], [])
        params = request.url.params
        for key in ("name", "drugid", "genesymbol"):
            if key in params:
                rows = [r for r in rows if r[key] == params[key].removeprefix("eq.")]
        selected = params["select"].split(",")
        return httpx.Response(
            200,
            json=[{k: r[k] for k in selected if k in r} for r in rows],
            headers={"Content-Range": f"*/{len(rows)}"},
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as transport:
        yield CpicClient(client=transport)


def test_every_lookup_gene_survives_flattening(
    tables: dict[str, list[dict[str, object]]], live: CpicClient, tmp_path: Path
) -> None:
    cpic_build.build_snapshot(tmp_path, client=live)
    stored = pl.read_parquet(tmp_path / "data" / cpic_build.RECOMMENDATIONS_PARQUET)
    drugs = {r["drugid"]: r["name"] for r in tables["drug"]}
    for row in tables["recommendation"]:
        genes = row["lookupkey"]
        assert isinstance(genes, dict)
        assert cpic._recommendation_genes(row) == set(genes)
        matching = stored.filter(
            pl.col("drug") == drugs[row["drugid"]],
            pl.col("recommendation").eq_missing(row.get("drugrecommendation")),
        )
        assert set(matching.select("gene", "gene_count").rows()) == {(g, len(genes)) for g in genes}
        for gene in genes:
            implication = row["implications"]
            expected = implication.get(gene) if isinstance(implication, dict) else implication
            assert matching.filter(pl.col("gene") == gene)["implication"].to_list() == [expected]


@pytest.mark.parametrize("snapshot", [False, True])
def test_draft_keeps_score_specific_advice_and_names_hla_partner(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path, snapshot: bool
) -> None:
    # Keep this regression independent of the string shape.
    tables["recommendation"] = [r for r in tables["recommendation"] if isinstance(r["implications"], dict)]
    client: CpicClient | CpicSnapshotClient = live
    if snapshot:
        cpic_build.build_snapshot(tmp_path, client=live)
        client = CpicSnapshotClient(tmp_path)
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C9", client=client, drugs=["phenytoin", "ibuprofen"])
    with (spec / "diplotypes.csv").open() as handle:
        rows = [r for r in csv.DictReader(handle) if r["drug"]]
    assert {r["drug"] for r in rows} == {"ibuprofen"}
    assert any("phenytoin" in w and "CYP2C9 together with HLA-B" in w for w in result.warnings)
    assert any("partner gene(s)" in w for w in result.warnings)
    assert client.recommendations("CYP2C9", "phenytoin") == []
    assert client.partner_genes("HLA-B", "phenytoin") == ["CYP2C9"]
    scores = {d.diplotype: d.activity_score for d in client.diplotypes_for_gene("CYP2C9")}
    expected = {
        r.activity_score: f"{r.implication} {r.recommendation}"
        for r in client.recommendations("CYP2C9", "ibuprofen")
    }
    assert {f"{r['haplotype_a']}/{r['haplotype_b']}": r["conclusion"] for r in rows} == {
        pair: expected[score] for pair, score in scores.items() if score in expected
    }


@pytest.mark.parametrize("snapshot", [False, True])
def test_one_string_and_an_allele_only_drug(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path, snapshot: bool
) -> None:
    client: CpicClient | CpicSnapshotClient = live
    if snapshot:
        cpic_build.build_snapshot(tmp_path, client=live)
        client = CpicSnapshotClient(tmp_path)
    [answer] = client.recommendations("CYP2D6", "tamoxifen")
    drug_id = next(d["drugid"] for d in tables["drug"] if d["name"] == answer.drug)
    assert answer.implication == next(
        r["implications"] for r in tables["recommendation"] if r["drugid"] == drug_id
    )
    assert client.recommendations("HLA-B", "abacavir") == []
    result = draft_gene(_spec(tmp_path), "HLA-B", client=client, drugs=["abacavir"])
    [line] = [w for w in result.warnings if "abacavir" in w]
    assert "keyed on allele status only" in line and "HLA-B" in line
    assert "no row for it" not in line


@pytest.mark.parametrize("genes", [[], ["CYP2C9", "HLA-B"]])
def test_a_string_without_one_owner_names_the_row(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], genes: list[str]
) -> None:
    row = tables["recommendation"][0]
    row.update(implications="Normal phenytoin metabolism", lookupkey=dict.fromkeys(genes))
    with pytest.raises(CpicError) as exc:
        live.recommendations("CYP2C9", "phenytoin")
    assert "CPIC implications is one text for" in str(exc.value)
    assert f"{len(genes)} genes" in str(exc.value) and f"id {row['id']}" in str(exc.value)


def test_old_snapshot_conflicts_are_withheld_in_either_order(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path
) -> None:
    tables["recommendation"] = [r for r in tables["recommendation"] if isinstance(r["implications"], dict)]
    cpic_build.build_snapshot(tmp_path, client=live)
    path = tmp_path / "data" / cpic_build.RECOMMENDATIONS_PARQUET
    old = (
        pl.read_parquet(path).filter(pl.col("gene") == "CYP2C9").with_columns(gene_count=pl.lit(1, pl.Int64))
    )
    for i, frame in enumerate((old, old.reverse())):
        frame.write_parquet(path)
        spec = _spec(tmp_path / str(i))
        result = draft_gene(spec, "CYP2C9", offline=True, cpic_cache=tmp_path, drugs=["phenytoin"])
        with (spec / "diplotypes.csv").open() as handle:
            assert not any(r.get("drug") for r in csv.DictReader(handle))
        [line] = [w for w in result.warnings if "conflicting CPIC advice" in w]
        assert all(s in line for s in ("CYP2C9", "phenytoin", "PHT naive", "Normal Metabolizer", "2.0"))


def test_scores_separate_cells_and_a_spelling_does_not(live: CpicClient) -> None:
    recs = live.recommendations("CYP2C9", "ibuprofen")
    a, b = sorted(recs, key=lambda r: r.activity_score or "")
    entry = CpicDiplotype(a.gene, "*1/*3", a.phenotype, a.activity_score)
    pairs = [(entry, ("*1", "*3"))]
    for order in ([a, b], [b, a]):
        rows, warnings = _recommendation_rows(pairs, [*order, b], population=None)
        assert [r.conclusion for r in rows] == [f"{a.implication} {a.recommendation}"]
        assert not warnings
    conflict = replace(b, activity_score=f"{a.activity_score}0")
    rows, warnings = _recommendation_rows(
        pairs, [a, conflict, a, replace(a, population="other")], population=None
    )
    assert [r.clinical_context for r in rows] == ["other"]
    assert any("conflicting CPIC advice" in w for w in warnings)


def test_readers_share_the_gene_and_implication_rules() -> None:
    def calls(func: Callable[..., object]) -> set[str]:
        tree = ast.parse(textwrap.dedent(inspect.getsource(func)))
        return {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}

    for reader in (CpicClient.recommendations, cpic_build.build_snapshot):
        assert {"_recommendation_genes", "_recommendation_implication"} <= calls(reader)
    for reader in (CpicSnapshotClient.recommendations, cpic._recommendation_implication):
        assert "_recommendation_genes" in calls(reader)


def test_missing_lookupkey_cannot_promote_a_phenotype(
    live: CpicClient, tables: dict[str, list[dict[str, object]]]
) -> None:
    del tables["recommendation"][0]["lookupkey"]
    with pytest.raises(CpicError) as exc:
        live.recommendations("CYP2C9", "phenytoin")
    assert "Expected CPIC lookupkey" in str(exc.value)


def test_a_diplotype_without_a_matching_score_cannot_pick_advice(live: CpicClient) -> None:
    recs = live.recommendations("CYP2C9", "ibuprofen")
    entry = CpicDiplotype("CYP2C9", "*1/*3", recs[0].phenotype)
    rows, warnings = _recommendation_rows([(entry, ("*1", "*3"))], recs, population=None)
    assert rows == []
    assert any("no matching activity score" in w for w in warnings)


@pytest.mark.parametrize("snapshot", [False, True])
def test_allele_status_is_independent_of_implication_shape(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path, snapshot: bool
) -> None:
    for row in tables["recommendation"]:
        row["implications"] = {}
    client: CpicClient | CpicSnapshotClient = live
    if snapshot:
        cpic_build.build_snapshot(tmp_path, client=live)
        client = CpicSnapshotClient(tmp_path)
    result = draft_gene(_spec(tmp_path), "HLA-B", client=client, drugs=["abacavir"])
    assert any("keyed on allele status only" in w for w in result.warnings)


def test_lookup_order_cannot_decide_the_snapshot_or_draft(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path
) -> None:
    first = cpic_build.build_snapshot(tmp_path / "first", client=live)
    tables["recommendation"].reverse()
    second = cpic_build.build_snapshot(tmp_path / "second", client=live)
    assert first.dataset == second.dataset
    specs = [_spec(root) for root in (first.out_dir, second.out_dir)]
    for spec in specs:
        draft_gene(spec, "CYP2C9", offline=True, cpic_cache=spec.parent, drugs=["ibuprofen"])
    assert (specs[0] / "diplotypes.csv").read_bytes() == (specs[1] / "diplotypes.csv").read_bytes()


def test_an_older_snapshot_cannot_exclude_an_allele_only_guideline(
    live: CpicClient, tables: dict[str, list[dict[str, object]]], tmp_path: Path
) -> None:
    tables["recommendation"] = [r for r in tables["recommendation"] if r["phenotypes"]]
    cpic_build.build_snapshot(tmp_path, client=live)
    result = draft_gene(_spec(tmp_path), "HLA-B", offline=True, cpic_cache=tmp_path, drugs=["abacavir"])
    [line] = [w for w in result.warnings if "abacavir" in w]
    assert "older snapshots omit allele-only recommendations" in line
    assert "does not list" not in line


@pytest.mark.parametrize("implications", [" Lower exposure. ", {"CYP2C9": " Lower exposure. "}])
def test_an_implication_is_stripped_in_either_shape(implications: object) -> None:
    """Both readers and the builder stripped the text before RM753; neither shape may change that."""
    row = {"lookupkey": {"CYP2C9": "Intermediate Metabolizer"}, "implications": implications}
    assert cpic._recommendation_implication(row, "CYP2C9") == "Lower exposure."
    assert cpic._recommendation_implication({**row, "implications": "  "}, "CYP2C9") is None
