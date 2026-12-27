"""RM642: replay the same recommendation through the live client and the snapshot builder."""

import json
from pathlib import Path

import httpx
import pytest
from just_dna_enricher.cpic import CpicClient, CpicRecord, CpicSnapshotClient
from just_dna_enricher.cpic_build import build_snapshot

# Reconstructed from the local amitriptyline snapshot and the drug lookup in test_pgx_draft.
_RESPONSE = Path(__file__).parent / "fixtures" / "cpic_recommendation.json"


@pytest.mark.parametrize(
    ("gene", "case"),
    [("CYP2D6", "recorded"), ("CYP2C19", "recorded"), ("CYP2D6", "absent"), ("CYP2C19", "blank")],
)
def test_recommendation_score_matches_snapshot(tmp_path: Path, gene: str, case: str) -> None:
    rows: list[CpicRecord] = json.loads(_RESPONSE.read_text())
    [row] = rows
    # Both routes exclude joint phenotypes. Ask about one phenotype at a time while keeping
    # the other gene's score in the response, even when the requested gene has no score.
    row["phenotypes"] = {gene: row["phenotypes"][gene]}
    scores = row["activityscore"] or {}
    expected: str | None = scores[gene]
    if case == "absent":
        del scores[gene]
        expected = None
    elif case == "blank":
        scores[gene] = "  "
        expected = None
    else:
        scores[gene] = f" {expected} "

    drug = "amitriptyline"
    tables = {
        "drug": [{"drugid": row["drugid"], "name": drug}],
        "recommendation": [{**row, "lookupkey": row["phenotypes"]}],
    }

    def respond(request: httpx.Request) -> httpx.Response:
        records = tables.get(request.url.path.rsplit("/", 1)[-1], [])
        return httpx.Response(200, json=records, headers={"Content-Range": f"*/{len(records)}"})

    with httpx.Client(transport=httpx.MockTransport(respond)) as transport:
        client = CpicClient(client=transport)
        [live] = client.recommendations(gene, drug)
        build_snapshot(tmp_path, client=client)
    [snapshot] = CpicSnapshotClient(tmp_path).recommendations(gene, drug)
    assert snapshot.activity_score == expected
    assert live == snapshot
    assert live.activity_score is None or isinstance(live.activity_score, str)
