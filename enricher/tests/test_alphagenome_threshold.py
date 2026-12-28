"""RM658: threshold answers belong to scored alleles, while counts still belong to authored labels."""

import gzip
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from just_dna_enricher import alphagenome_avi_build as ab
from just_dna_enricher import alphagenome_check as ac
from just_dna_enricher import atlas_client, atlas_protos, expression, licensing
from just_dna_enricher.atlas_client import (
    AtlasError,
    AtlasNotScored,
    AtlasRefMismatch,
    AtlasRefused,
    AtlasRetired,
    AtlasUnavailable,
)
from just_dna_enricher.cli import alphagenome_commands
from just_dna_format.layout import SOURCES_CSV, VERIFICATION_JSON, resolve_sidecar, sidecar_spellings
from just_dna_format.verification import read_verification
from just_dna_format.vocab import VALID_DECLARED_USE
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
from enricher.tests.test_expression import _score
from enricher.tests.test_expression import _Stub as ExpressionStub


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

    result = ac.check_variant_impact(
        spec, reference=avi, client=client(), threshold=STRADDLED_THRESHOLD, declared_use="non_commercial"
    )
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
        alphagenome_commands.alphagenome_app,
        [*args, "--threshold", str(STRADDLED_THRESHOLD), "--use", "non-commercial"],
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
        declared_use="non_commercial",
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


def test_rejected_credential_matches_keyless_after_one_request(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = _rows_at(avi, straddling=True)
    spec = _module(tmp_path, [*rows, *_rows_at(avi, straddling=False)])
    monkeypatch.setenv("ALPHAGENOME_API_KEY", "")
    keyless = ac.check_variant_impact(
        spec,
        reference=avi,
        threshold=STRADDLED_THRESHOLD,
        declared_use="non_commercial",
        client_factory=alphagenome_commands._atlas_client_or_none,
    )
    (missing,) = read_verification(spec / VERIFICATION_JSON).records
    stub = _Stub(atlas_client._AtlasCredentialRejected("rejected", reason="API_KEY_IP_ADDRESS_BLOCKED"))
    result = ac.check_variant_impact(
        spec, reference=avi, threshold=STRADDLED_THRESHOLD, declared_use="non_commercial", client=stub
    )
    (record,) = read_verification(spec / VERIFICATION_JSON).records
    assert len(stub.calls) == 1 < len(rows)
    assert result.sides == keyless.sides
    assert (
        result.unanswered == keyless.unanswered == [(label, "no_credential") for label in keyless.straddling]
    )
    assert not result.refined and not result.findings
    assert record.skipped == missing.skipped == "no_credential"
    assert record.subjects == record.findings == 0
    assert record.detail is not None and "Atlas rejected" in record.detail
    assert "API_KEY_IP_ADDRESS_BLOCKED" in record.detail
    assert "ALPHAGENOME_API_KEY" in record.detail
    assert result.warnings == [record.detail]


def test_variant_refusal_keeps_its_finding_and_the_next_request(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True)[:2])
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    first, second = sorted(scores)
    stub = _Stub(AtlasRefused("bad variant"), [_Block(scores[second].phred_lo)])
    result = ac.check_variant_impact(
        spec, reference=avi, threshold=STRADDLED_THRESHOLD, declared_use="non_commercial", client=stub
    )
    assert [(f.variant, f.kind) for f in result.findings] == [(first, "refused")]
    assert result.unanswered == [(first, "refused")]
    assert result.refined == [second]
    (record,) = read_verification(spec / VERIFICATION_JSON).records
    assert record.skipped is None and record.subjects == len(scores)
    assert record.findings == len(result.findings)


def test_credential_rejected_part_way_keeps_answers_and_findings(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    first, second, *rest = sorted(scores)
    stub = _Stub(
        [_Block(scores[first].phred_hi)],
        AtlasRefused("bad variant"),
        atlas_client._AtlasCredentialRejected("rejected", reason="API_KEY_IP_ADDRESS_BLOCKED"),
    )
    result = ac.check_variant_impact(
        spec, reference=avi, threshold=STRADDLED_THRESHOLD, declared_use="non_commercial", client=stub
    )
    assert len(stub.calls) == 3 < len(scores)
    assert result.refined == [first]
    assert [(s.variant, s.phred) for s in result.sides if s.tier == "atlas"] == [
        (first, scores[first].phred_hi)
    ]
    assert [(f.variant, f.kind) for f in result.findings] == [(second, "refused")]
    assert result.unanswered == [(second, "refused")] + [(label, "no_credential") for label in rest]
    (record,) = read_verification(spec / VERIFICATION_JSON).records
    assert record.skipped is None and record.subjects == len(scores)
    assert record.findings == len(result.findings)
    assert record.detail is not None and second in record.detail
    (warning,) = result.warnings
    assert f"{len(rest)} variant(s)" in warning and "Atlas rejected" in warning
    _consistent(result)


def test_cap_refuses_before_requests_with_snapshot_sides(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True)[:2])
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    stub = _Stub()
    with pytest.raises(ac.VariantImpactError, match="over the cap") as exc:
        ac.check_variant_impact(
            spec,
            reference=avi,
            threshold=STRADDLED_THRESHOLD,
            declared_use="non_commercial",
            client=stub,
            refinement_cap=1,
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
        tmp_path,
        reference=reference,
        threshold=STRADDLED_THRESHOLD,
        declared_use="non_commercial",
        client=stub,
    )
    assert result.subjects == 1
    assert result.decided == result.straddling == result.refined == [key for _ in labels]
    monkeypatch.setattr(
        alphagenome_commands, "_atlas_client_or_none", lambda: _Stub(*[[_Block(p)] for p in points.values()])
    )
    checked = CliRunner().invoke(
        alphagenome_commands.alphagenome_app,
        [
            "check",
            str(tmp_path),
            "--reference",
            str(reference),
            "--threshold",
            str(STRADDLED_THRESHOLD),
            "--use",
            "non-commercial",
        ],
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


@pytest.mark.parametrize("cap", [1, ac.DEFAULT_REFINEMENT_CAP])
def test_not_permitted_keeps_the_whole_snapshot(avi: Path, tmp_path: Path, cap: int) -> None:
    rows = _rows_at(avi, straddling=True) + _rows_at(avi, straddling=False)
    spec = _module(tmp_path, rows)
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    expected = sorted(k for k, score in scores.items() if _expected(score) == "straddles")
    assert 1 < len(expected) < len(scores)
    stub = _Stub(AssertionError("undeclared Atlas request"))
    result = ac.check_variant_impact(
        spec, reference=avi, threshold=STRADDLED_THRESHOLD, refinement_cap=cap, client=stub
    )
    assert not stub.calls and not result.refined and not result.findings
    assert set(result.decided) == set(scores)
    assert result.straddling == expected
    assert result.unanswered == [(label, "not_permitted") for label in expected]
    assert {(s.variant, s.side, s.tier, s.phred) for s in result.sides} == {
        (key, _expected(score), "snapshot", None) for key, score in scores.items()
    }
    (warning,) = result.warnings
    assert f"Atlas not asked about {len(expected)} straddling allele(s)" in warning
    assert "forbids sale and no use was declared" in warning and "--use non-commercial" in warning
    assert licensing.ALPHAGENOME_ATLAS_TERMS.license_url in warning
    (record,) = read_verification(spec / VERIFICATION_JSON).records
    assert (record.skipped, record.detail) == ("not_permitted", warning)


def _no_atlas() -> ac.ImpactClient:
    raise AssertionError("opened an Atlas client")


@pytest.mark.parametrize("use", sorted(VALID_DECLARED_USE))
def test_no_threshold_ignores_use(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, use: str
) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    baseline = ac.check_variant_impact(spec, reference=avi, write=False)
    stub = _Stub(AssertionError("no threshold"))
    assert (
        ac.check_variant_impact(spec, reference=avi, client=stub, declared_use=use, write=False) == baseline
    )
    assert baseline.decided and not stub.calls
    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", _no_atlas)
    run = CliRunner().invoke(
        alphagenome_commands.alphagenome_app, ["check", str(spec), "--reference", str(avi), "--use", use]
    )
    assert run.exit_code == 0 and not run.stderr


def test_commercial_use_refuses_before_refinement(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    stub = _Stub(AssertionError("commercial Atlas request"))
    with pytest.raises(licensing.LicenseRefusal, match="commercial declaration"):
        ac.check_variant_impact(
            spec, reference=avi, threshold=STRADDLED_THRESHOLD, client=stub, declared_use="commercial"
        )
    assert not stub.calls and not (spec / VERIFICATION_JSON).exists()


@pytest.mark.parametrize("filename", sidecar_spellings(SOURCES_CSV))
def test_commercial_refusal_names_the_licence_file(avi: Path, tmp_path: Path, filename: str) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    (spec / filename).write_text("source,layer,declared_use\nalphagenome_atlas,annotation,commercial\n")
    with pytest.raises(licensing.LicenseRefusal, match="commercial declaration") as caught:
        ac.check_variant_impact(spec, reference=avi, threshold=STRADDLED_THRESHOLD, client_factory=_no_atlas)
    assert f"Commercial use read from {filename}" in str(caught.value)
    assert not (spec / VERIFICATION_JSON).exists()


def test_skip_advice_declares_use_for_this_run(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    result = ac.check_variant_impact(spec, reference=avi, threshold=STRADDLED_THRESHOLD)
    (warning,) = result.warnings
    assert "--use non-commercial if that describes your use for this run" in warning
    assert "to record a declaration" not in warning
    assert resolve_sidecar(spec, SOURCES_CSV) is None


def test_client_absence_refuses_unknown_skip_at_construction() -> None:
    with pytest.raises(ValueError, match="skip must be one of .*bogus"):
        ac.ClientAbsence(skip="bogus", detail="No key supplied")


def test_client_absence_stores_the_declared_skip() -> None:
    absence = ac.ClientAbsence(skip="no-credential", detail="No key supplied")
    assert absence.skip == "no_credential"


def test_factory_failure_propagates_unless_the_factory_handles_it(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    failure = AtlasUnavailable("connection failed")

    def connect() -> ac.ImpactClient:
        raise failure

    with pytest.raises(AtlasUnavailable) as caught:
        ac.check_variant_impact(
            spec,
            reference=avi,
            threshold=STRADDLED_THRESHOLD,
            declared_use="non_commercial",
            client_factory=connect,
        )
    assert caught.value is failure
    result = ac.check_variant_impact(
        spec,
        reference=avi,
        threshold=STRADDLED_THRESHOLD,
        declared_use="non_commercial",
        client_factory=lambda: None,
    )
    assert result.straddling
    assert result.unanswered == [(label, "no_client") for label in result.straddling]


def _assert_unanswered_skip(spec: Path, avi: Path, skip: str, *, offline: bool = False) -> None:
    """RM727: every straddling label gets the skip written by the same run."""
    result = ac.check_variant_impact(
        spec,
        reference=avi,
        threshold=STRADDLED_THRESHOLD,
        declared_use="non_commercial",
        client_factory=alphagenome_commands._atlas_client_or_none,
        offline=offline,
    )
    (record,) = (r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == ac.CHECK)
    assert record.skipped == skip
    assert result.straddling
    assert result.unanswered == [(label, record.skipped) for label in result.straddling]


def test_cli_missing_key_and_offline_attest_distinct_skips(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RM689: the same straddling alleles need a key in one run and egress in the other."""
    monkeypatch.setenv("ALPHAGENOME_API_KEY", "")
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    args = ["check", str(spec), "--reference", str(avi), "--threshold", str(STRADDLED_THRESHOLD)]
    args.extend(["--use", "non-commercial"])
    runner = CliRunner()
    for flags, skip, advice in (
        (["--offline"], "offline", "--offline"),
        ([], "no_credential", "Pass an ALPHAGENOME_API_KEY"),
    ):
        run = runner.invoke(alphagenome_commands.alphagenome_app, [*args, *flags])
        assert run.exit_code == 0, run.exception
        (record,) = (r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == ac.CHECK)
        assert record.detail and advice in record.detail and record.detail in run.stderr
        assert record.skipped == skip
        _assert_unanswered_skip(spec, avi, skip, offline="--offline" in flags)
        assert skip in run.stdout and "straddles snapshot" in run.stdout
        if skip == "no_credential":
            assert "ALPHAGENOME_API_KEY unusable" in record.detail
            assert "unset ALPHAGENOME_API_KEY" in record.detail


@pytest.mark.parametrize("key", ["", "set-but-no-client"])
@pytest.mark.parametrize("factory", [False, True])
def test_python_no_client_does_not_infer_a_cause_from_the_key(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str, factory: bool
) -> None:
    """RM711: neither an omitted factory nor a bare None says anything about credentials."""
    monkeypatch.setenv("ALPHAGENOME_API_KEY", key)
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    result = ac.check_variant_impact(
        spec,
        reference=avi,
        threshold=STRADDLED_THRESHOLD,
        declared_use="non_commercial",
        client_factory=(lambda: None) if factory else None,
    )
    assert result.straddling
    (record,) = (r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == ac.CHECK)
    assert record.skipped == "no_client"
    assert result.unanswered == [(label, record.skipped) for label in result.straddling]
    assert record.detail and record.detail in result.warnings and "ALPHAGENOME_API_KEY" not in record.detail
    if factory:
        assert "the client factory returned no Atlas client" in record.detail
    else:
        assert "no Atlas client or factory was supplied" in record.detail


@pytest.mark.parametrize("failure", ["extra", "bindings", "protobuf", "import", "connect", "retired"])
def test_cli_client_absence_records_the_factory_diagnosis(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    """Exercise the real lazy factory and its import discriminator without opening a channel."""
    monkeypatch.setenv("ALPHAGENOME_API_KEY", "set-but-no-client")
    spec = _module(tmp_path, _rows_at(avi, straddling=True))

    def unavailable(key: str) -> ac.ImpactClient:
        assert key == "set-but-no-client"
        if failure == "retired":
            raise AtlasRetired("metadata: the Atlas does not implement the method asked (UNIMPLEMENTED)")
        raise AtlasUnavailable("channel timed out")

    if failure in ("connect", "retired"):
        monkeypatch.setattr(atlas_client, "connect", unavailable)
    else:
        monkeypatch.setattr(ac, "ATLAS_CLIENT_AVAILABLE", False)
        monkeypatch.setitem(sys.modules, atlas_client.__name__, None)
        if failure == "extra":
            monkeypatch.setitem(sys.modules, "grpc", None)
        elif failure == "bindings":
            monkeypatch.setattr(atlas_protos, "OUT_DIR", tmp_path)
        elif failure == "protobuf":
            monkeypatch.setattr(atlas_protos, "protobuf_runtime_version", lambda: (0, 0, 0))

    run = CliRunner().invoke(
        alphagenome_commands.alphagenome_app,
        [
            "check",
            str(spec),
            "--reference",
            str(avi),
            "--threshold",
            str(STRADDLED_THRESHOLD),
            "--use",
            "non-commercial",
        ],
    )
    assert run.exit_code == 0, run.exception
    (record,) = (r for r in read_verification(spec / VERIFICATION_JSON).records if r.check == ac.CHECK)
    assert record.skipped == {"connect": "unreachable", "retired": "retired"}.get(failure, "no_client")
    _assert_unanswered_skip(spec, avi, record.skipped)
    assert record.skipped in run.stdout and "straddles snapshot" in run.stdout
    assert record.detail and record.detail in run.stderr and "ALPHAGENOME_API_KEY" not in record.detail
    if failure == "connect":
        assert "the Atlas could not be reached" in record.detail and "channel timed out" in record.detail
    elif failure == "retired":
        assert "the Atlas retired the method asked" in record.detail and "UNIMPLEMENTED" in record.detail
        assert "could not be reached" not in record.detail
    elif failure == "import":
        assert "could not load the Atlas client" in record.detail
    else:
        assert "no Atlas client" in record.detail
        reason = atlas_protos.client_absence()
        assert reason is not None and reason in record.detail


@pytest.mark.parametrize("use", ["unstated", "commercial"])
def test_cli_use_blocks_client(avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, use: str) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", _no_atlas)
    args = ["check", str(spec), "--reference", str(avi), "--threshold", str(STRADDLED_THRESHOLD)]
    if use == "commercial":
        (spec / "sources.csv").write_text(
            "source,layer,declared_use\nalphagenome_atlas,annotation,non_commercial\n"
            f"{expression.SOURCE_NAME},{expression.SOURCE_LAYER},non_commercial\n"
        )
        args.extend(["--use", use])
    run = CliRunner().invoke(alphagenome_commands.alphagenome_app, args)
    if use == "commercial":
        assert run.exit_code == 1 and "commercial declaration" in run.stderr
        assert "read from sources.csv" not in run.stderr
    else:
        assert run.exit_code == 0, run.exception
        assert "not_permitted" in run.stdout and "straddles snapshot" in run.stdout
        assert "--use non-commercial" in run.stderr


@pytest.mark.parametrize("origin", ["flag", "annotation", "expression"])
def test_cli_non_commercial_use_refines(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, origin: str
) -> None:
    rows = _rows_at(avi, straddling=True)
    spec = _module(tmp_path, rows)
    args = ["check", str(spec), "--reference", str(avi), "--threshold", str(STRADDLED_THRESHOLD)]
    if origin == "expression":
        stub_expression = ExpressionStub((_score(26090000),))
        monkeypatch.setattr(expression, "ATLAS_CLIENT_AVAILABLE", True)
        monkeypatch.setattr(expression, "_connect", lambda: stub_expression)
        first = CliRunner().invoke(
            alphagenome_commands.alphagenome_app,
            [
                "expression",
                str(spec),
                "--gene",
                "HFE",
                "--chrom",
                "6",
                "--start",
                "26089000",
                "--end",
                "26091000",
                "--use",
                "non-commercial",
            ],
        )
        assert first.exit_code == 0, first.exception
        (row,) = licensing.read_sources_file(spec)
        assert (row.source, row.layer) == (expression.SOURCE_NAME, expression.SOURCE_LAYER)
    elif origin == "annotation":
        (spec / "sources.csv").write_text(
            "source,layer,declared_use\nalphagenome_atlas,annotation,non_commercial\n"
        )
    else:
        args.extend(["--use", "non-commercial"])
    licence = resolve_sidecar(spec, SOURCES_CSV)
    before = licence.read_bytes() if licence else None
    scores = ac.read_local_scores(avi, ac.load_module_variants(spec))
    stub = _Stub(*[[_Block(scores[key].phred_hi)] for key in sorted(scores)])
    monkeypatch.setattr(alphagenome_commands, "_atlas_client_or_none", lambda: stub)
    run = CliRunner().invoke(alphagenome_commands.alphagenome_app, args)
    assert run.exit_code == 0, run.exception
    assert resolve_sidecar(spec, SOURCES_CSV) == licence
    if licence is not None:
        assert licence.read_bytes() == before
        assert f"Atlas use 'non_commercial' read from {licence.name}" in run.stderr
    else:
        assert "read from" not in run.stderr
    assert {f"{chrom}:{pos} {ref}>{alt}" for chrom, pos, ref, alt in stub.calls} == set(scores)
    for key in scores:
        assert f"{key} above atlas" in run.stdout


@pytest.mark.parametrize("reader", ["expression", "check"])
@pytest.mark.parametrize("reverse", [False, True])
def test_expression_declaration_wins_in_both_passes(
    avi: Path, tmp_path: Path, reader: str, reverse: bool
) -> None:
    # Expression is the Atlas writer. A hand-written annotation is a fallback even when it
    # appears first, and cannot grant access over the writer's commercial declaration.
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    atlas = licensing.ALPHAGENOME_ATLAS_TERMS
    rows = [
        atlas.row("annotation", declared_use="non_commercial"),
        atlas.row(expression.SOURCE_LAYER, declared_use="commercial"),
    ]
    licensing.write_sources_csv(rows[::-1] if reverse else rows, spec / SOURCES_CSV)
    with pytest.raises(licensing.LicenseRefusal, match="commercial declaration"):
        if reader == "expression":
            expression.enrich_expression(spec, "HFE", client=ExpressionStub())
        else:
            ac.check_variant_impact(
                spec, reference=avi, threshold=STRADDLED_THRESHOLD, client_factory=_no_atlas
            )


def test_avi_only_leaves_both_atlas_passes_undeclared(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    avi_row = licensing.ALPHAGENOME_AVI_TERMS.row("annotation", declared_use="non_commercial")
    licensing.write_sources_csv([avi_row], spec / SOURCES_CSV)
    result = ac.check_variant_impact(
        spec, reference=avi, threshold=STRADDLED_THRESHOLD, client_factory=_no_atlas
    )
    assert result.straddling and result.unanswered == [(v, "not_permitted") for v in result.straddling]
    skipped = expression.enrich_expression(spec, "HFE")
    assert skipped.skipped and any("no use was declared" in note for note in skipped.warnings)


def test_unstated_expression_use_still_honours_annotation(avi: Path, tmp_path: Path) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    atlas = licensing.ALPHAGENOME_ATLAS_TERMS
    licensing.write_sources_csv(
        [
            atlas.row(expression.SOURCE_LAYER, declared_use="unstated"),
            atlas.row("annotation", declared_use="commercial"),
        ],
        spec / SOURCES_CSV,
    )
    with pytest.raises(licensing.LicenseRefusal, match="commercial declaration"):
        expression.enrich_expression(spec, "HFE")
    with pytest.raises(licensing.LicenseRefusal, match="commercial declaration"):
        ac.check_variant_impact(spec, reference=avi, threshold=STRADDLED_THRESHOLD, client_factory=_no_atlas)


def test_both_atlas_passes_resolve_use_identically(
    avi: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _module(tmp_path, _rows_at(avi, straddling=True))
    calls: list[tuple[Path, licensing.SourceTerms, str, str | None]] = []

    def resolve(
        path: Path, terms: licensing.SourceTerms, use: str, *, preferred_layer: str | None = None
    ) -> tuple[str, str | None]:
        calls.append((path, terms, use, preferred_layer))
        return licensing.effective_declared_use(path, terms, use, preferred_layer=preferred_layer)

    assert ac.effective_declared_use is expression.effective_declared_use is licensing.effective_declared_use
    for module in (expression, ac):
        monkeypatch.setattr(module, "effective_declared_use", resolve)
    expression.enrich_expression(spec, "HFE", write=False)
    expected = [(spec, licensing.ALPHAGENOME_ATLAS_TERMS, "unstated", expression.SOURCE_LAYER)]
    assert calls == expected
    calls.clear()
    ac.check_variant_impact(spec, reference=avi, threshold=STRADDLED_THRESHOLD, write=False)
    assert calls == expected
