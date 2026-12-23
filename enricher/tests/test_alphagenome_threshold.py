"""RM658: threshold answers belong to scored alleles, while counts still belong to authored labels."""

import gzip
from collections.abc import Iterator
from pathlib import Path

import pytest
from just_dna_enricher import alphagenome_avi_build as ab
from just_dna_enricher import alphagenome_check as ac
from just_dna_enricher.atlas_client import (
    AtlasError,
    AtlasNotScored,
    AtlasRefMismatch,
    AtlasRefused,
    AtlasRetired,
    AtlasUnavailable,
)
from just_dna_enricher.cli import alphagenome_commands
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.verification import read_verification
from typer.testing import CliRunner

from enricher.tests.test_alphagenome_check import (
    _HFE,
    _SLICE,
    _TERMS,
    STRADDLED_THRESHOLD,
    _avi_snapshot,
    _Block,
    _hfe_multiallelic,
    _module,
    _rows_at,
    _Stub,
)


@pytest.fixture(scope="module")
def avi(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The recorded slice has one contig. Feed it whole to the builder even without tabix."""
    out = tmp_path_factory.mktemp("threshold")
    with gzip.open(_SLICE, "rb") as source:
        source.readline()
        data = source.read()
    (chrom,) = {line.split(b"\t", 1)[0].decode() for line in data.splitlines()}

    def blocks(source: Path, contig: str, **kwargs: object) -> Iterator[bytes]:
        assert source == _SLICE and contig == chrom
        yield data

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ab, "list_contigs", lambda source: (chrom,))
        patch.setattr(ab, "_stream_lines", blocks)
        ab.build_snapshot(_SLICE, out, workers=1, hash_source=False, terms_file=_TERMS)
    return out


def _expected(score: ac.LocalScore, point: float | None = None) -> str:
    if point is None and score.phred_lo < STRADDLED_THRESHOLD < score.phred_hi:
        return "straddles"
    value = score.phred_lo if point is None else point
    return "above" if value >= STRADDLED_THRESHOLD else "below"


def _consistent(result: ac.VariantImpactResult, authored: dict[str, str] | None = None) -> None:
    """A positional input labels itself. For an injected ALT the count lists name its rsID."""
    labels = authored or {}
    assert {labels.get(s.variant, s.variant) for s in result.sides} <= set(result.decided + result.straddling)
    assert {labels.get(s.variant, s.variant) for s in result.sides if s.tier == "atlas"} == set(
        result.refined
    )


def test_snapshot_sides_and_no_threshold(avi: Path, tmp_path: Path) -> None:
    rows = _rows_at(avi, straddling=False)
    spec = _module(tmp_path, [*rows, rows[0]])
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    stub = _Stub()
    plain = ac.check_variant_impact(spec, reference=avi, client=stub)
    result = ac.check_variant_impact(spec, reference=avi, client=stub, threshold=STRADDLED_THRESHOLD)
    assert not stub.calls
    assert result.decided == plain.decided
    assert {_expected(score) for score in scores.values()} == {"above", "below"}
    assert plain.sides == []
    assert [(s.variant, s.side, s.tier, s.phred_lo, s.phred_hi, s.phred) for s in result.sides] == [
        (key, _expected(scores[key]), "snapshot", scores[key].phred_lo, scores[key].phred_hi, None)
        for key in dict.fromkeys(plain.decided)
    ]
    _consistent(result)


def test_refined_sides_and_cli_keep_module_order(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = _rows_at(avi, straddling=True)
    local = _rows_at(avi, straddling=False)
    spec = _module(tmp_path, [rows[2], local[0], rows[1], local[1], rows[0]])
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    labels = ac.check_variant_impact(spec, reference=avi, write=False).decided
    first, middle, last = sorted(k for k in labels if _expected(scores[k]) == "straddles")
    points = {first: scores[first].phred_hi, middle: STRADDLED_THRESHOLD, last: scores[last].phred_lo}

    def client() -> _Stub:
        return _Stub(*[[_Block(point)] for point in points.values()])

    result = ac.check_variant_impact(spec, reference=avi, client=client(), threshold=STRADDLED_THRESHOLD)
    assert result.refined == sorted(points)
    assert result.decided == labels
    assert not result.findings and not result.unanswered
    record = next(r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == ac.CHECK)
    assert record.subjects == len(set(labels)) and record.findings == 0
    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", client)
    args = ["check", str(spec), "--reference", str(avi)]
    runner = CliRunner()
    plain = runner.invoke(alphagenome_commands.alphagenome_app, args)
    checked = runner.invoke(
        alphagenome_commands.alphagenome_app, [*args, "--threshold", str(STRADDLED_THRESHOLD)]
    )
    assert plain.exit_code == checked.exit_code == 0, checked.exception
    lines = []
    for key in labels:
        score, point = scores[key], points.get(key)
        tier = "snapshot" if point is None else "atlas"
        suffix = "" if point is None else f" PHRED={point}"
        lines.append(f"  {key} {_expected(score, point)} {tier} [{score.phred_lo}, {score.phred_hi}]{suffix}")
    counts = plain.stdout.splitlines()[-1]
    assert counts.startswith("checked ")
    assert checked.stdout.splitlines()[-len(lines) - 1 :] == [counts, *lines]
    assert [s.variant for s in result.sides] == labels
    for s in result.sides:
        score, point = scores[s.variant], points.get(s.variant)
        assert (s.side, s.phred) == (_expected(score, point), point)
        assert (s.phred_lo, s.phred_hi) == (score.phred_lo, score.phred_hi)
    _consistent(result)


@pytest.mark.parametrize(
    ("reason", "reply"),
    [
        ("offline", None),
        ("no_client", None),
        ("unreachable", AtlasUnavailable("unavailable")),
        ("unreachable", AtlasError("unexpected Atlas failure")),
        ("retired", AtlasRetired("retired")),
        ("refused", AtlasRefused("refused")),
        ("not_scored", AtlasNotScored("indel")),
        ("ref_mismatch", AtlasRefMismatch("reference base: G.")),
        ("not_scored", [_Block(None)]),
        ("not_scored", []),
    ],
)
def test_unresolved_interval(avi: Path, tmp_path: Path, reason: str, reply: object) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True)[:1])
    ((label, score),) = ac.read_local_scores(avi, ac.load_module_variants(spec)).items()
    stub = _Stub(reply)
    result = ac.check_variant_impact(
        spec,
        reference=avi,
        threshold=STRADDLED_THRESHOLD,
        offline=reason == "offline",
        client=None if reason == "no_client" else stub,
        write=False,
    )
    assert result.unanswered == [(label, reason)]
    assert bool(stub.calls) == (reply is not None)
    (s,) = result.sides
    assert (s.variant, s.side, s.tier, s.phred) == (label, _expected(score), "snapshot", None)
    assert (s.phred_lo, s.phred_hi) == (score.phred_lo, score.phred_hi)
    _consistent(result)


def test_cap_refuses_before_requests_with_snapshot_sides(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True)[:2])
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    stub = _Stub()
    with pytest.raises(ac.VariantImpactError, match="over the cap") as exc:
        ac.check_variant_impact(
            spec, reference=avi, threshold=STRADDLED_THRESHOLD, client=stub, refinement_cap=1
        )
    assert not stub.calls and not (spec / VERIFICATION_JSON).exists()
    result = exc.value.result
    assert result is not None
    assert {(s.variant, s.side, s.tier, s.phred) for s in result.sides} == {
        (key, _expected(score), "snapshot", None) for key, score in scores.items()
    }
    _consistent(result)
    refused = CliRunner().invoke(
        alphagenome_commands.alphagenome_app,
        [
            "check",
            str(spec),
            "--reference",
            str(avi),
            "--offline",
            "--threshold",
            str(STRADDLED_THRESHOLD),
            "--refinement-cap",
            "1",
        ],
    )
    assert refused.exit_code == 1 and "over the cap" in refused.stderr
    assert refused.stdout.splitlines() == [
        f"  {k} {_expected(scores[k])} snapshot [{scores[k].phred_lo}, {scores[k].phred_hi}]"
        for k in result.decided
    ]


def test_two_placed_alts_keep_placement_order_and_one_subject(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    locus = _hfe_multiallelic()
    key, pos, ref = locus["variant_key"], int(locus["start"]), locus["ref"]
    alts = locus["alts"].split(",")[::-1]
    (tmp_path / "variants.csv").write_text(
        f"rsid,genotype,state,conclusion\n{key},{'|'.join(alts)},risk,both ALTs\n"
    )
    (tmp_path / "resolution.csv").write_text(
        "variant_key,chrom,start,ref,alts,locus_index,source\n"
        f"""{key},{locus["chrom"]},{pos},{ref},"{",".join(alts)}",0,manual\n"""
    )
    reference = _avi_snapshot(tmp_path, {(pos, ref)})
    labels = [f"{locus['chrom']}:{pos} {ref}>{alt}" for alt in alts]
    probe = _module(tmp_path, [{"chrom": locus["chrom"], "pos": pos, "ref": ref, "alt": a} for a in alts])
    scores = ac.read_local_scores(reference, ac.load_module_variants(probe))
    first, last = sorted(labels)
    points = {first: scores[first].phred_lo, last: scores[last].phred_hi}
    stub = _Stub(*[[_Block(point)] for point in points.values()])
    result = ac.check_variant_impact(
        tmp_path, reference=reference, threshold=STRADDLED_THRESHOLD, client=stub
    )
    assert result.subjects == 1
    assert result.decided == result.straddling == result.refined == [key for _ in labels]
    monkeypatch.setattr(
        alphagenome_commands, "_atlas_client_or_none", lambda: _Stub(*[[_Block(p)] for p in points.values()])
    )
    checked = CliRunner().invoke(
        alphagenome_commands.alphagenome_app,
        ["check", str(tmp_path), "--reference", str(reference), "--threshold", str(STRADDLED_THRESHOLD)],
    )
    assert checked.exit_code == 0, checked.exception
    assert checked.stdout.splitlines()[-len(labels) :] == [
        f"  {k} {_expected(scores[k], points[k])} atlas [{scores[k].phred_lo}, {scores[k].phred_hi}] PHRED={points[k]}"
        for k in labels
    ]
    _consistent(result, dict.fromkeys(labels, key))
    assert [(s.variant, s.side, s.tier, s.phred) for s in result.sides] == [
        (k, _expected(scores[k], points[k]), "atlas", points[k]) for k in labels
    ]


def test_unplaced_and_absent_have_no_side(avi: Path, tmp_path: Path) -> None:
    (tmp_path / "variants.csv").write_bytes((_HFE / "variants.csv").read_bytes())
    result = ac.check_variant_impact(tmp_path, reference=avi, threshold=STRADDLED_THRESHOLD)
    assert {reason for _, reason in result.unanswered} == {"unplaced", "absent_from_snapshot"}
    assert result.sides == []


def test_invalid_threshold_vocabulary() -> None:
    with pytest.raises(ValueError, match="Unknown threshold side"):
        ac.ThresholdSide("rs1", "unknown", "snapshot", 0.0, 1.0, None)
    with pytest.raises(ValueError, match="Unknown threshold tier"):
        ac.ThresholdSide("rs1", "below", "unknown", 0.0, 1.0, None)
