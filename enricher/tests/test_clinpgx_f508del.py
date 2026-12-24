"""RM533. Draft the record's deletion in the frame that a consumer queries."""

import ast
import csv
import shutil
from collections import Counter
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_enricher.cli import app
from just_dna_enricher.clinpgx import ClinPgxEnrichmentError, ClinPgxResult, enrich_clinpgx
from just_dna_enricher.clinpgx_draft import ClinPgxDraftResult, draft_pharm_variants
from just_dna_enricher.clinvar_gkm import WITNESS_PARQUET
from just_dna_enricher.currency import check_dataset_currency
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich
from just_dna_enricher.enrich.orchestration import _split_by_layer
from just_dna_enricher.licensing import read_sources_file
from just_dna_enricher.locations import (
    CLINVAR_CACHE_VAR,
    CLINVAR_GKM_CACHE_VAR,
    ENSEMBL_CACHE_VAR,
    resolve_clinpgx_reference,
    resolve_clinvar_gkm_reference,
    resolve_clinvar_reference,
    resolve_ensembl_reference,
)
from just_dna_enricher.resolver import lookup_loci
from just_dna_format.findings import CodedWarning
from just_dna_format.layout import SOURCES_CSV, preferred_spelling
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME, SNAPSHOT_LICENSE_FILENAME
from typer.testing import CliRunner

_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: cftr\n  title: CFTR\n  description: d\n  report_title: CFTR\n"
)

_SLICE = Path(__file__).resolve().parents[2] / "assets" / "clinpgx_f508del"
_RSID = "rs113993960"
_CALLS = {"CTT/CTT": "CTT/CTT", "CTT/del": "A/ATCT", "del/del": "A/A"}


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _sources(spec: Path) -> set[str]:
    return {row["source"] for row in _read(spec / preferred_spelling(SOURCES_CSV))}


@pytest.fixture
def records() -> pl.DataFrame:
    return pl.read_csv(_SLICE / "clinpgx.tsv", separator="\t", infer_schema=False)


@pytest.fixture
def events() -> pl.DataFrame:
    return pl.read_csv(_SLICE / "ensembl.tsv", separator="\t", schema_overrides={"chrom": pl.String})


@pytest.fixture
def spec(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, events: pl.DataFrame) -> Path:
    path = tmp_path / "spec"
    path.mkdir()
    (path / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    monkeypatch.setenv(ENSEMBL_CACHE_VAR, str(tmp_path / "ensembl"))
    monkeypatch.setenv(CLINVAR_CACHE_VAR, str(tmp_path / "clinvar"))
    _witness(path, events.filter(pl.col("alt") == "A"))
    return path


def _witness(spec: Path, events: pl.DataFrame) -> None:
    """Supply placement facts through the snapshot reader. Only enrich writes resolution."""
    data = spec.parent / "clinvar" / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True, exist_ok=True)
    events.rename({"id": "rsid"}).write_parquet(data / "loci.parquet")


@pytest.mark.parametrize(
    "case", ["missing", "unreadable", "unplaced", "insertion", "undecided", "both", "disputed"]
)
def test_mirror_requires_a_unique_deletion_witness(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame, case: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    if case == "disputed":
        # A second ALT on the deletion locus is disputed. A substitution to the
        # same bases at another position can be judged even without a FASTA.
        substitution = events.head(1).with_columns(alt=pl.lit("GTCA"))
        events = pl.concat([events, substitution])
        _witness(
            spec,
            pl.concat(
                [events.head(1), substitution.with_columns(start=pl.col("start") + 1, ref=pl.lit("TCTT"))]
            ),
        )
    elif case == "missing":
        monkeypatch.setenv(CLINVAR_CACHE_VAR, str(spec.parent / "missing"))
    elif case == "unreadable":
        (spec.parent / "clinvar" / SNAPSHOT_DATA_DIRNAME / "loci.parquet").write_bytes(b"PAR1")
    elif case == "unplaced":
        _witness(spec, events.clear())
    elif case == "insertion":
        _witness(spec, events.filter(pl.col("alt") != "A"))
    elif case == "undecided":
        # The right-shifted F508del spelling needs sequence to settle it (RM518).
        _witness(spec, events.head(1).with_columns(start=117559591, ref=pl.lit("TCTT"), alt=pl.lit("T")))
    else:
        _witness(spec, events)
    _install(spec, events)
    result = _draft(spec, records)
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == {"CTT/CTT"}
    assert _sources(spec) == {"clinpgx"}
    [warning] = result.warnings
    skipped = records.filter(pl.col("genotype").str.contains("del"))
    assert f"{len(skipped)} annotation(s) skipped:" in warning
    assert f"1 rsID(s): {_RSID} ×{len(skipped)}" in warning
    if case in {"missing", "unreadable"}:
        assert "placement witness was not asked" in warning
        assert "use --clinvar-cache or --clinvar-gkm-cache" in warning
        assert "unplaced" not in warning
    elif case == "disputed":
        assert "mirrored deletion placement withheld by disagreement" in warning
    elif case == "both":
        assert "same_event on both the deletion and its mirrored insertion (clinvar)" in warning
    elif case == "undecided":
        assert "mirrored deletion placement verdict: undecided (clinvar)" in warning
    else:
        assert "mirrored deletion placement verdict: unplaced (clinvar)" in warning


def test_gkm_alone_can_witness_the_deletion(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(spec, events)
    monkeypatch.setenv(CLINVAR_CACHE_VAR, str(spec.parent / "missing"))
    root = spec.parent / "clinvar_gkm"
    monkeypatch.setenv(CLINVAR_GKM_CACHE_VAR, str(root))
    data = root / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True)
    # F508del as recorded by the ClinVar-GKM 2026-11-29 indel slice.
    events.filter(pl.col("alt") == "A").rename({"start": "pos", "id": "rsid"}).with_columns(
        vrs_id=pl.lit("ga4gh:VA.1XMYiWeH-zAzuRLwPcJGQaQ1MHV5Sf0n"),
        gnomad=pl.lit("7-117559590-ATCT-A"),
        spdi=pl.lit("NC_000007.14:117559590:TCTT:T"),
        state_type=pl.lit("ReferenceLengthExpression"),
        clinvar_variation_id=pl.lit("clinvar:7105"),
    ).write_parquet(data / WITNESS_PARQUET)
    label = "clinvar_gkm_2026-11-29"
    (root / "release.json").write_text(f'{{"dataset":"{label}"}}', encoding="utf-8")
    result = _draft(spec, records)
    assert not result.warnings
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == set(_CALLS.values())
    assert _sources(spec) == {"clinpgx", "ensembl"}


def test_unmirrored_deletion_needs_no_witness(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(CLINVAR_CACHE_VAR, str(spec.parent / "missing"))
    _install(spec, events.filter(pl.col("alt") == "A"))
    result = _draft(spec, records)
    assert not result.warnings
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == set(_CALLS.values())
    assert _sources(spec) == {"clinpgx", "ensembl"}


def _assert_carrier_refs(spec: Path, calls: pl.DataFrame) -> None:
    """A homozygous reference at the insertion can share the entire deletion genotype."""
    resolution = _read(spec / "resolution.csv")
    assert not calls.is_empty()
    for row in calls.iter_rows(named=True):
        site = [
            locus
            for locus in resolution
            if (locus["rsid"], locus["chrom"], int(locus["start"]))
            == (row["rsid"], row["chrom"], row["start"])
        ]
        [deletion] = [locus for locus in site if locus["placement_verdict"] == "same_event"]
        [insertion] = [
            locus
            for locus in site
            if locus["ref"] == deletion["alts"] and deletion["ref"] in locus["alts"].split(",")
        ]
        assert len(deletion["ref"]) > len(insertion["ref"])
        assert row["ref"] == deletion["ref"] and row["ref"] != insertion["ref"]
        if len(set(row["genotype"].split("/"))) == 1:
            assert row["genotype"] == "/".join([insertion["ref"]] * 2)


def _install(spec: Path, events: pl.DataFrame) -> Path:
    root = spec.parent / "ensembl"
    data = root / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True)
    events.write_parquet(data / f"homo_sapiens-chr{events['chrom'][0]}.parquet")
    return root


def _snapshot(spec: Path, records: pl.DataFrame) -> Path:
    snapshot = spec.parent / "clinpgx"
    data = snapshot / SNAPSHOT_DATA_DIRNAME
    data.mkdir(parents=True, exist_ok=True)
    records.write_parquet(data / "annotations.parquet")
    shutil.copy(_SLICE.parent / "clinpgx_annotations_slice" / SNAPSHOT_LICENSE_FILENAME, snapshot)
    (snapshot / "release.json").write_text('{"dataset":"clinpgx_2026-08-05"}', encoding="utf-8")
    return snapshot


def _draft(spec: Path, records: pl.DataFrame) -> ClinPgxDraftResult:
    return draft_pharm_variants(
        spec, snapshot=_snapshot(spec, records), genes=["CFTR"], declared_use="non_commercial"
    )


def test_draft_all_calls_in_source_order(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    _install(spec, events)
    result = _draft(spec, records)
    assert set(records["genotype"]) == set(_CALLS)
    expected = [
        (
            r["rsid"],
            r["gene"],
            _CALLS[r["genotype"]],
            r["drugs"],
            r["annotation_id"],
            r["phenotype_category"].lower(),
            r["evidence_level"],
            r["annotation_text"].strip(),
        )
        for r in records.iter_rows(named=True)
    ]
    columns = (
        "rsid",
        "gene",
        "genotype",
        "drug",
        "annotation_id",
        "phenotype_category",
        "evidence_level",
        "conclusion",
    )
    rows = _read(spec / "pharm_variants.csv")
    assert [tuple(r[c] for c in columns) for r in rows] == expected, result.warnings
    assert not any(r.get(c) for r in rows for c in ("chrom", "start", "ref"))
    assert not result.warnings
    assert _sources(spec) == {"clinpgx", "ensembl"}


@pytest.mark.parametrize("call", ["CTT/del", "DEL/CTT"])
def test_cell_alone_supplies_the_bases(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame, call: str
) -> None:
    _install(spec, events)
    result = _draft(spec, records.filter(pl.col("genotype") == "CTT/del").with_columns(genotype=pl.lit(call)))
    assert result.added, result.warnings
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == {"A/ATCT"}


def test_sibling_can_follow_the_call(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    _install(spec, events)
    pair = records.filter(pl.col("genotype") != "CTT/del").reverse()
    _draft(spec, pair)
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == {"CTT/CTT", "A/A"}


def test_no_bases_at_this_rsid(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    _install(spec, events)
    hom = records.filter(pl.col("genotype") == "del/del")
    unrelated = records.filter(pl.col("genotype") == "CTT/CTT").with_columns(rsid=pl.lit("rs1801178"))
    result = _draft(spec, pl.concat([hom, unrelated]))
    assert {r["rsid"] for r in _read(spec / "pharm_variants.csv")} == {"rs1801178"}
    assert any(
        f"naming a deletion whose length ClinPGx does not state ({_RSID} ×{len(hom)})" in w
        for w in result.warnings
    )
    assert _sources(spec) == {"clinpgx"}


@pytest.mark.parametrize("case", ["duplication", "wrong_bases", "two", "absent", "off_build"])
def test_refusal_names_the_reason_and_rsid(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame, case: str
) -> None:
    if case == "duplication":
        events = events.filter(pl.col("alt") != "A")
    elif case == "wrong_bases":
        events = events.with_columns(ref=pl.lit("ATGT"))
    elif case == "two":
        events = pl.concat([events, events.with_columns(chrom=pl.lit("8"))])
    elif case == "off_build":
        (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh37\n", encoding="utf-8")
    if case != "absent":
        _install(spec, events)
    result = _draft(spec, records)
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == {"CTT/CTT"}
    assert _sources(spec) == {"clinpgx"}
    skipped = records.filter(pl.col("genotype").str.contains("del"))
    [warning] = result.warnings
    assert f"{len(skipped)} annotation(s) skipped:" in warning and " rsID(s): " in warning
    assert f"{_RSID} ×{len(skipped)}" in warning
    if case == "duplication" or case == "wrong_bases":
        assert "no matching deletion" in warning
    elif case == "two":
        assert "multiple matching deletions" in warning
    elif case == "absent":
        assert "no local Ensembl snapshot, use --ensembl-cache" in warning
    else:
        assert "requires GRCh38" in warning


def test_redraft_only_appends_carriers(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    _draft(spec, records)
    table = spec / "pharm_variants.csv"
    before = table.read_bytes()
    old = compile_module(spec, spec.parent / "old", strict=True)
    assert old.success and old.manifest, old.errors
    _install(spec, events)
    unchanged = compile_module(spec, spec.parent / "unchanged", strict=True)
    assert unchanged.manifest and unchanged.manifest.content_signature == old.manifest.content_signature
    result = _draft(spec, records)
    assert table.read_bytes().startswith(before)
    assert result.added == len(records.filter(pl.col("genotype").str.contains("del")))
    updated = compile_module(spec, spec.parent / "new", strict=True)
    assert updated.manifest and updated.manifest.content_signature != old.manifest.content_signature
    after = table.read_bytes()
    assert _draft(spec, records).added == 0
    assert table.read_bytes() == after


def test_strict_join_distinguishes_the_mirror_and_round_trips(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    reference = _install(spec, events)
    _draft(spec, records)
    enrich(spec, offline=True, ensembl_cache=reference)
    out = spec.parent / "out"
    first = compile_module(spec, out, strict=True)
    assert first.success and first.manifest, first.errors
    rows = pl.read_parquet(out / "pharm_variants.parquet")
    calls = rows.filter(pl.col("genotype") != "CTT/CTT")
    keys = ["chrom", "start", "ref", "alts", "genotype"]
    expected = {
        (r["annotation_id"], "7", 117559590, "ATCT", "A", _CALLS[r["genotype"]])
        for r in records.iter_rows(named=True)
        if "del" in r["genotype"]
    }
    # Both events host the heterozygote and A/A. Only the ordered ref/ALTs on the compiled
    # rows separate the deletion from the duplication in a consumer's join.
    assert set(calls.select("annotation_id", *keys).iter_rows()) == expected
    _assert_carrier_refs(spec, calls)
    back = reverse_module(out, spec.parent / "back")
    lap = compile_module(back, spec.parent / "lap", strict=True)
    assert lap.success and lap.manifest, lap.errors
    assert lap.manifest.content_signature == first.manifest.content_signature
    assert lap.manifest.artifact.digest == first.manifest.artifact.digest


def test_conflicting_siblings_withhold_only_the_unidentified_deletion(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    _install(spec, events)
    # As at rs1799752, two annotations under one rsID disagree on the sequence.
    conflict = records.head(1).with_columns(genotype=pl.lit("TGT/TGT"))
    hom = records.filter(pl.col("genotype") == "del/del").tail(1)
    same_cell = records.filter(pl.col("genotype") == "CTT/del").head(1)
    result = _draft(spec, pl.concat([hom, same_cell, conflict]))
    assert any("conflicting deleted bases" in w and _RSID in w for w in result.warnings)
    assert {r["genotype"] for r in _read(spec / "pharm_variants.csv")} == {"TGT/TGT", "A/ATCT"}


def test_unreadable_snapshot_does_not_claim_absence(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    root = _install(spec, events)
    (root / SNAPSHOT_DATA_DIRNAME / "homo_sapiens-chr7.parquet").write_bytes(b"PAR1")
    result = _draft(spec, records)
    assert any("could not read the local Ensembl snapshot" in w and _RSID in w for w in result.warnings)
    assert _sources(spec) == {"clinpgx"}


def test_filtered_carriers_do_not_add_a_source(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    _install(spec, events)
    filtered = records.with_columns(
        gene=pl.when(pl.col("genotype") != "CTT/CTT").then(pl.lit("MT-RNR1")).otherwise(pl.col("gene"))
    )
    result = _draft(spec, filtered)
    assert result.added and _sources(spec) == {"clinpgx"}


@pytest.mark.parametrize("by_drug", [True, False])
def test_out_of_scope_deletions_need_no_lookup(spec: Path, records: pl.DataFrame, by_drug: bool) -> None:
    _draft(spec, records)
    # An unavailable snapshot must not produce a refusal for a call the user didn't ask for.
    result = draft_pharm_variants(
        spec,
        snapshot=spec.parent / "clinpgx",
        drugs=["simvastatin"] if by_drug else [],
        min_evidence_level=None if by_drug else "1A",
        declared_use="non_commercial",
    )
    selected = records.filter(pl.col("genotype").str.contains("del") & (pl.col("evidence_level") == "1A"))
    if by_drug:
        assert not any("no local Ensembl snapshot" in w for w in result.warnings)
    else:
        assert any(
            w.startswith(f"{len(selected)} annotation(s) skipped: no local Ensembl snapshot")
            for w in result.warnings
        )


def _check(spec: Path, mode: str = "best_effort") -> ClinPgxResult:
    return enrich_clinpgx(
        spec,
        snapshot=spec.parent / "clinpgx",
        offline=True,
        write=False,
        mode=mode,
        declared_use="non_commercial",
    )


def _relabel(spec: Path) -> None:
    (spec.parent / "clinpgx" / "release.json").write_text('{"dataset":"relabeled"}', encoding="utf-8")


def test_edited_annotation_checks_every_genotype(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    _install(spec, events)
    _draft(spec, records)
    assert _check(spec).not_checked == "tautology"
    annotation = records["annotation_id"][0]
    original = records["evidence_level"][0]
    changed = next(level for level in records["evidence_level"] if level != original)
    table = spec / "pharm_variants.csv"
    rows = pl.read_csv(table, infer_schema=False)
    rows.with_columns(
        evidence_level=pl.when(pl.col("annotation_id") == annotation)
        .then(pl.lit(changed))
        .otherwise(pl.col("evidence_level"))
    ).write_csv(table)
    result = _check(spec)
    expected = {
        (_CALLS[r["genotype"]], changed, r["evidence_level"])
        for r in records.iter_rows(named=True)
        if r["annotation_id"] == annotation
    }
    assert {(c.genotype, c.authored, c.reported) for c in result.conflicts} == expected
    assert result.compared == len(expected) and not result.unmatched
    with pytest.raises(ClinPgxEnrichmentError, match=f"strict: {len(expected)} authored"):
        _check(spec, "strict")


def test_relabelled_snapshot_checks_every_call(
    spec: Path, records: pl.DataFrame, events: pl.DataFrame
) -> None:
    _install(spec, events)
    _draft(spec, records)
    _relabel(spec)
    result = _check(spec, "strict")
    assert result.compared == len(records)
    assert not result.conflicts and not result.unmatched and not result.withheld
    assert not any("no matching genotype in the ClinPGx snapshot" in w for w in result.warnings)


def test_stale_carrier_alone_refuses_strict(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    _install(spec, events)
    _draft(spec, records)
    _relabel(spec)
    table = spec / "pharm_variants.csv"
    row = next(r for r in _read(table) if r["genotype"] == "A/ATCT")
    row["evidence_level"] = next(
        level for level in records["evidence_level"] if level != row["evidence_level"]
    )
    pl.DataFrame([row]).write_csv(table)
    with pytest.raises(ClinPgxEnrichmentError, match="A/ATCT"):
        _check(spec, "strict")
    result = _check(spec)
    assert not result.unmatched and not any(
        "no matching genotype in the ClinPGx snapshot" in w for w in result.warnings
    )
    assert [c.genotype for c in result.conflicts] == [row["genotype"]]


@pytest.mark.parametrize("case", ["uncited", "no_del", "ambiguous"])
def test_carrier_needs_a_cited_deletion_with_one_level(spec: Path, records: pl.DataFrame, case: str) -> None:
    first = records.row(0, named=True)
    group = records.filter(pl.col("annotation_id") == first["annotation_id"])
    other = next(level for level in records["evidence_level"] if level != first["evidence_level"])
    if case == "no_del":
        group = group.filter(pl.col("genotype") == "CTT/CTT")
    elif case == "ambiguous":
        group = group.with_columns(
            evidence_level=pl.when(pl.col("genotype") == "del/del")
            .then(pl.lit(other))
            .otherwise(pl.col("evidence_level"))
        )
    _snapshot(spec, group)
    citation = "" if case == "uncited" else first["annotation_id"]
    (spec / "pharm_variants.csv").write_text(
        "rsid,drug,genotype,annotation_id,evidence_level,conclusion\n"
        f"{_RSID},{first['drugs']},A/ATCT,{citation},{other},carrier\n",
        encoding="utf-8",
    )
    result = _check(spec, "strict")
    assert result.compared == 1 and not result.conflicts and not result.withheld
    if case == "ambiguous":
        assert not result.unmatched
        assert any("has multiple evidence levels" in w and citation in w for w in result.warnings)
    else:
        assert result.unmatched == [f"{_RSID} + {first['drugs']}"]
        assert any("no matching genotype in the ClinPGx snapshot" in w for w in result.warnings)
        if case == "uncited":
            assert any(
                "A miss is not a defect" in w and "a curator may annotate what ClinPGx has not" in w
                for w in result.warnings
            )
        else:
            assert not any("curator may annotate" in w for w in result.warnings)


def test_mixed_misses_only_reassure_the_uncited_row(spec: Path, records: pl.DataFrame) -> None:
    siblings = records.filter(pl.col("genotype") == "CTT/CTT")
    _snapshot(spec, siblings)
    cited, uncited = siblings.head(2).iter_rows(named=True)
    (spec / "pharm_variants.csv").write_text(
        "rsid,drug,genotype,annotation_id,evidence_level,conclusion\n"
        f"{_RSID},{cited['drugs']},A/ATCT,{cited['annotation_id']},{cited['evidence_level']},carrier\n"
        f"{_RSID},{uncited['drugs']},A/A,,{uncited['evidence_level']},carrier\n",
        encoding="utf-8",
    )
    result = _check(spec, "strict")
    assert result.unmatched == [f"{_RSID} + {r['drugs']}" for r in (cited, uncited)]
    cited_warning, uncited_warning = [w for w in result.warnings if "no matching genotype" in w]
    assert cited["drugs"] in cited_warning and "A miss is not a defect" not in cited_warning
    assert uncited["drugs"] in uncited_warning and "A miss is not a defect" in uncited_warning


@pytest.fixture
def witnesses(spec: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    clinvar, gkm = spec.parent / "cv", spec.parent / "gkm"
    for root, source, filename, label in (
        (clinvar, "clinvar", "loci.parquet", "clinvar_2026-12-08"),
        (gkm, "clinvar_gkm", WITNESS_PARQUET, "clinvar_gkm_2026-11-29"),
    ):
        data = root / SNAPSHOT_DATA_DIRNAME
        data.mkdir(parents=True)
        pl.read_csv(
            _SLICE / f"{source}_mirrors.tsv", separator="\t", schema_overrides={"chrom": pl.String}
        ).write_parquet(data / filename)
        (root / "release.json").write_text(f'{{"dataset":"{label}"}}', encoding="utf-8")
    monkeypatch.setenv(CLINVAR_CACHE_VAR, str(clinvar))
    monkeypatch.setenv(CLINVAR_GKM_CACHE_VAR, str(gkm))
    return clinvar, gkm


def _mirror_snapshots(spec: Path, rsid: str) -> tuple[pl.DataFrame, Path, Path]:
    suffix = rsid if rsid == "rs3832043" else "mirrors"
    records = pl.read_csv(_SLICE / f"clinpgx_{suffix}.tsv", separator="\t", infer_schema=False).filter(
        pl.col("rsid") == rsid
    )
    events = pl.read_csv(
        _SLICE / f"ensembl_{suffix}.tsv", separator="\t", schema_overrides={"chrom": pl.String}
    ).filter(pl.col("id") == rsid)
    return records, _snapshot(spec, records), _install(spec, events)


def test_witness_releases_only_age_resolution(spec: Path, witnesses: tuple[Path, Path]) -> None:
    _, snapshot, reference = _mirror_snapshots(spec, "rs56392308")
    draft = draft_pharm_variants(spec, snapshot=snapshot, declared_use="non_commercial")
    assert draft.added and not draft.warnings
    probes = {"clinvar": lambda: "clinvar_2026-12-15", "clinvar_gkm": lambda: "clinvar_gkm_2026-12-06"}
    currency = check_dataset_currency(read_sources_file(spec), probes=probes)
    assert not currency.behind
    assert _sources(spec) == {"clinpgx", "ensembl"}
    enrich(spec, offline=True, ensembl_cache=reference)
    result = enrich(
        spec,
        mode="strict",
        download=False,
        use_gnomad=False,
        mint_vrs=False,
        verify_ref=False,
        verify_clinsig=False,
        verify_rsids=False,
        release_probes=probes,
    )
    assert result.dataset_currency is not None
    drafted, derived = _split_by_layer(result.dataset_currency.behind)
    assert not drafted
    assert {(leg.source, leg.layer) for leg in derived} == {(name, "resolution") for name in probes}


@pytest.mark.parametrize("both", [False, True])
def test_rs3832043_has_no_witness_record(spec: Path, witnesses: tuple[Path, Path], both: bool) -> None:
    records, snapshot, _ = _mirror_snapshots(spec, "rs3832043")
    cv, gkm = witnesses
    draft = draft_pharm_variants(
        spec,
        snapshot=snapshot,
        declared_use="non_commercial",
        clinvar_cache=cv if both else spec.parent / "absent",
        clinvar_gkm_cache=gkm,
    )
    [warning] = draft.warnings
    if both:
        assert "mirrored deletion placement verdict: unplaced (clinvar+clinvar_gkm)" in warning
    else:
        assert "mirrored deletion placement verdict: unplaced (clinvar_gkm)" in warning
    assert [(r["annotation_id"], r["genotype"]) for r in _read(spec / "pharm_variants.csv")] == [
        (r["annotation_id"], "T/T") for r in records.iter_rows(named=True) if r["genotype"] == "TT"
    ]


def test_multi_alt_mirror_verdict_is_for_the_whole_locus(spec: Path, witnesses: tuple[Path, Path]) -> None:
    records, snapshot, reference = _mirror_snapshots(spec, "rs746071566")
    # Both sources hold A>AGGAGTC as well as its deletion, but neither holds the longer ALT.
    for root in witnesses:
        evidence = pl.read_parquet(root / SNAPSHOT_DATA_DIRNAME / "*.parquet")
        assert set(evidence.filter(pl.col("rsid") == "rs746071566").select("ref", "alt").iter_rows()) == {
            ("A", "AGGAGTC"),
            ("AGGAGTC", "A"),
        }
    draft = draft_pharm_variants(spec, snapshot=snapshot, declared_use="non_commercial")
    assert not draft.warnings
    enriched = enrich(spec, offline=True, ensembl_cache=reference)
    assert enriched.unplaced_mirrored is None
    assert {
        (r["ref"], frozenset(r["alts"].split(",")), r["placement_verdict"])
        for r in _read(spec / "resolution.csv")
    } == {
        ("AGGAGTC", frozenset({"A"}), "same_event"),
        ("A", frozenset({"AGGAGTC", "AGGAGTCGGAGTC"}), "unplaced"),
    }
    out = spec.parent / "out"
    compiled = compile_module(spec, out, strict=True)
    assert compiled.success, compiled.errors
    assert _UNPLACED not in compiled.warnings_summary
    rows = pl.read_parquet(out / "pharm_variants.parquet")
    carriers = rows.filter(pl.col("genotype") != "GGAGTC/GGAGTC")
    assert set(carriers.select("annotation_id", "drug", "genotype").iter_rows()) == {
        (r["annotation_id"], drug, "A/A" if r["genotype"] == "del/del" else "A/AGGAGTC")
        for r in records.iter_rows(named=True)
        if "del" in r["genotype"]
        for drug in r["drugs"].split(";")
    }
    _assert_carrier_refs(spec, carriers)


@pytest.mark.parametrize("flag", ["--clinvar-cache", "--clinvar-gkm-cache"])
def test_cli_drafts_one_base_mirror_twice(
    spec: Path, monkeypatch: pytest.MonkeyPatch, witnesses: tuple[Path, Path], flag: str
) -> None:
    records, snapshot, root = _mirror_snapshots(spec, "rs56392308")
    for variable in (ENSEMBL_CACHE_VAR, CLINVAR_CACHE_VAR, CLINVAR_GKM_CACHE_VAR):
        monkeypatch.setenv(variable, str(spec.parent / "absent"))
    cv, gkm = witnesses
    args = [
        "draft-clinpgx",
        str(spec),
        "--snapshot",
        str(snapshot),
        "--ensembl-cache",
        str(root),
        flag,
        str(cv if flag == "--clinvar-cache" else gkm),
        "--use",
        "non-commercial",
    ]
    runner = CliRunner()
    first = runner.invoke(app, args)
    assert first.exit_code == 0, first.output
    table = spec / "pharm_variants.csv"
    calls = {"del/del": "C/C", "g/del": "C/CG", "gg": "G/G"}
    assert [(r["annotation_id"], r["genotype"]) for r in _read(table)] == [
        (r["annotation_id"], calls[r["genotype"].lower()]) for r in records.iter_rows(named=True)
    ]
    before = table.read_bytes()
    lap = runner.invoke(app, args)
    assert lap.exit_code == 0 and "added 0 row(s)" in lap.output
    assert table.read_bytes() == before
    # The snapshot also contains a two-base deletion. Only the one-base
    # deletion and its mirror host these calls and reach resolution.csv.
    loci, _, _ = lookup_loci(root, ["rs56392308"], [])
    assert {(r["chrom"], r["start"], r["ref"], r["alts"]) for r in loci["rs56392308"]} == {
        ("9", 133255669, "CG", "C"),
        ("9", 133255669, "C", "CG"),
        ("9", 133255669, "CGG", "C"),
    }
    enrich(spec, offline=True, ensembl_cache=root, clinvar_cache=cv, clinvar_gkm_cache=gkm)
    assert {(r["ref"], r["alts"], r["placement_verdict"]) for r in _read(spec / "resolution.csv")} == {
        ("CG", "C", "same_event"),
        ("C", "CG", "unplaced"),
    }
    out = spec.parent / "out"
    compiled = compile_module(spec, out, strict=True)
    assert compiled.success and compiled.manifest, compiled.errors
    assert _UNPLACED not in compiled.warnings_summary
    rows = pl.read_parquet(out / "pharm_variants.parquet")
    carriers = rows.filter(pl.col("genotype") != "G/G")
    assert set(carriers["genotype"]) == {"C/C", "C/CG"}
    back = reverse_module(out, spec.parent / "back")
    recompiled = compile_module(back, spec.parent / "lap", strict=True)
    assert recompiled.success and recompiled.manifest, recompiled.errors
    assert recompiled.manifest.content_signature == compiled.manifest.content_signature
    _assert_carrier_refs(spec, carriers)
    _relabel(spec)
    result = _check(spec, "strict")
    assert result.compared == len(records) and not result.unmatched and not result.withheld


def test_ensembl_credits_its_own_dataset(spec: Path, records: pl.DataFrame, events: pl.DataFrame) -> None:
    root = _install(spec, events)
    label = "ensembl-variation-2026_07_13-vep116.0"
    (root / "release.json").write_text(f'{{"dataset":"{label}"}}', encoding="utf-8")
    _draft(spec, records)
    assert {(r["source"], r["dataset"]) for r in _read(spec / preferred_spelling(SOURCES_CSV))} == {
        ("ensembl", label),
        ("clinpgx", "clinpgx_2026-08-05"),
    }


@pytest.mark.ambient_caches(
    reason="compare the mirrored ClinPGx sites with the provisioned placement witnesses"
)
def test_mirrored_snapshot_carriers_are_placed_on_the_deletion(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    snapshot = resolve_clinpgx_reference()
    reference = resolve_ensembl_reference()
    if (
        snapshot is None
        or reference is None
        or not (resolve_clinvar_reference() or resolve_clinvar_gkm_reference())
    ):
        pytest.skip("needs local ClinPGx, Ensembl and a placement witness")
    # The mirrored sites in the 2026-08-05 ClinPGx probe. Derive which carriers
    # survive from this run's resolution, including the multi-ALT insertion loci.
    sites = {
        "rs111618861",
        "rs113993960",
        "rs11572078",
        "rs144854329",
        "rs28363170",
        "rs3215400",
        "rs35068180",
        "rs3832043",
        "rs3834939",
        "rs56392308",
        "rs60282872",
        "rs71486745",
        "rs746071566",
    }
    records = pl.read_parquet(snapshot / SNAPSHOT_DATA_DIRNAME / "annotations.parquet").filter(
        pl.col("rsid").is_in(sites)
    )
    assert set(records["rsid"]) == sites
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    source = _snapshot(spec, records)
    draft_pharm_variants(spec, snapshot=source, ensembl_cache=reference, declared_use="non_commercial")
    unwitnessed = shutil.copytree(spec, tmp_path / "unwitnessed")
    enrich(spec, offline=True, ensembl_cache=reference)
    out = tmp_path / "out"
    result = compile_module(spec, out, strict=True)
    assert result.success, result.errors
    rows = pl.read_parquet(out / "pharm_variants.parquet")
    assert set(rows["rsid"]) == sites
    resolution = _read(spec / "resolution.csv")
    expected = {
        r["rsid"]
        for r in resolution
        if r["placement_verdict"] == "same_event" and len(r["ref"]) > len(r["alts"])
    }
    # Match the original sentences to avoid assuming any particular spelling of del.
    claims = records.filter(pl.col("genotype").str.to_lowercase().str.contains("del")).select(
        "rsid", "annotation_id", pl.col("annotation_text").str.strip_chars().alias("conclusion")
    )
    carriers = rows.join(claims, on=claims.columns, how="semi")
    assert set(carriers.select(claims.columns).iter_rows()) == set(
        claims.filter(pl.col("rsid").is_in(expected)).iter_rows()
    )
    assert set(carriers["rsid"]) == expected
    _assert_carrier_refs(spec, carriers)
    assert _UNPLACED not in result.warnings_summary
    assert not any(_DANGER in line for line in caplog.messages)
    # Same draft on a machine without either witness. The placed run above supplies the
    # exact carrier rows, including the separate annotation for each drug.
    _without_witnesses(unwitnessed, reference)
    _assert_carrier_warning(unwitnessed, carriers, caplog)


_UNPLACED = "unplaced_mirrored_genotype"
_DANGER = "matched on rsID and genotype, a non-carrier reads as homozygous for the deletion"


def _without_witnesses(spec: Path, reference: Path, *, strict: bool = False) -> EnrichmentResult:
    return enrich(
        spec,
        offline=True,
        ensembl_cache=reference,
        clinvar_cache=spec.parent / "absent-cv",
        clinvar_gkm_cache=spec.parent / "absent-gkm",
        mode="strict" if strict else "best_effort",
    )


def _assert_carrier_warning(spec: Path, carriers: pl.DataFrame, caplog: pytest.LogCaptureFixture) -> None:
    counts = Counter(carriers.select("rsid", "genotype").iter_rows())
    assert counts
    groups = []
    for label, homo in (("homozygous for the insertion's reference", True), ("heterozygous", False)):
        selected = {k: n for k, n in counts.items() if (len(set(k[1].split("/"))) == 1) == homo}
        details = ", ".join(f"{rsid} {gt} ×{n}" for (rsid, gt), n in sorted(selected.items()))
        groups.append(f"{sum(selected.values())} {label} ({details})")
        if homo:
            groups.append("0 homozygous for the longer string")
    expected = f"pharm_variants.csv: {len(carriers)} unplaced row(s) at mirrored sites, " + ", ".join(groups)
    for strict in (False, True):
        check = validate_spec(spec, strict=strict)
        assert check.valid, check.errors
        [warning] = [w for w in check.warnings if _DANGER in w]
        assert warning.startswith(expected + ".")
        assert check.warnings_summary[_UNPLACED] == 1
        out = spec.parent / f"out-{strict}"
        result = compile_module(spec, out, strict=strict)
        assert result.success and result.manifest, result.errors
        manifest = result.manifest.compilation
        assert [w for w in manifest.warnings if _DANGER in w] == [warning]
        assert manifest.warnings_summary[_UNPLACED] == 1
    back = reverse_module(out, spec.parent / "reversed")
    lap = compile_module(back, spec.parent / "recompiled", strict=True)
    assert lap.success and lap.manifest, lap.errors
    assert [w for w in lap.manifest.compilation.warnings if _DANGER in w] == [warning]
    assert lap.manifest.compilation.warnings_summary[_UNPLACED] == 1
    assert lap.manifest.content_signature == result.manifest.content_signature
    [logged] = [line for line in caplog.messages if _DANGER in line]
    assert warning in logged
    assert "run enrich with the witness lanes and --rederive" in logged
    assert (
        "If they answer unplaced, author the event's chrom, start and ref on the pharm_variants.csv rows "
        in logged
    )
    assert "(the compiler fills alts), or remove the rows." in logged


def test_unplaced_multi_alt_carriers(
    spec: Path, witnesses: tuple[Path, Path], caplog: pytest.LogCaptureFixture
) -> None:
    records, snapshot, reference = _mirror_snapshots(spec, "rs746071566")
    draft_pharm_variants(spec, snapshot=snapshot, declared_use="non_commercial")
    result = _without_witnesses(spec, reference)
    finding = result.unplaced_mirrored
    assert finding is not None and finding.code == _UNPLACED
    assert [w for w in validate_spec(spec).warnings if _DANGER in w] == [finding]
    assert any("," in r["alts"] for r in _read(spec / "resolution.csv"))
    expected = (
        records.filter(pl.col("genotype").str.contains("del"))
        .with_columns(
            genotype=pl.when(pl.col("genotype") == "del/del")
            .then(pl.lit("A/A"))
            .otherwise(pl.lit("A/AGGAGTC")),
            drugs=pl.col("drugs").str.split(";"),
        )
        .explode("drugs")
    )
    _assert_carrier_warning(spec, expected, caplog)


@pytest.mark.parametrize("recorded", [True, False])
def test_strict_refuses_unplaced_before_commit(
    recorded: bool, spec: Path, events: pl.DataFrame, records: pl.DataFrame, caplog: pytest.LogCaptureFixture
) -> None:
    reference = _install(spec, events)
    _draft(spec, records)
    if recorded:
        _without_witnesses(spec, reference)
    assert (spec / "resolution.csv").exists() == recorded

    def contents() -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in spec.rglob("*") if p.is_file()}

    before = contents()
    caplog.clear()
    with pytest.raises(EnrichmentError) as caught:
        _without_witnesses(spec, reference, strict=True)
    assert _DANGER in str(caught.value)
    # The refusal keeps the finding's code through `restated` (F4 of the round-6 review).
    assert isinstance(caught.value.args[0], CodedWarning)
    assert caught.value.args[0].code == "unplaced_mirrored_genotype"
    assert "run enrich with the witness lanes and --rederive" in str(caught.value)
    assert (spec / "resolution.csv").exists() == recorded
    assert not any(_DANGER in line for line in caplog.messages)
    assert contents() == before


def test_authored_deletion_clears_the_finding(
    spec: Path, events: pl.DataFrame, records: pl.DataFrame
) -> None:
    reference = _install(spec, events)
    _draft(spec, records.filter(pl.col("genotype").str.contains("del")))
    _without_witnesses(spec, reference)
    assert _UNPLACED in validate_spec(spec).warnings_summary
    table = spec / "pharm_variants.csv"
    deletion = events.filter(pl.col("alt") == "A").row(0, named=True)
    pl.read_csv(table, infer_schema=False).with_columns(
        **{k: pl.lit(deletion[k]) for k in ("chrom", "start", "ref")}
    ).write_csv(table)
    _without_witnesses(spec, reference, strict=True)
    result = compile_module(spec, spec.parent / "out", strict=True)
    assert result.success and _UNPLACED not in result.warnings_summary, result.errors


def test_enricher_imports_no_compiler_privates() -> None:
    src = Path(__file__).resolve().parents[1] / "src"
    imports = {
        (path.relative_to(src), node.lineno, name.name)
        for path in src.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.ImportFrom)
        and node.module
        and node.module.split(".")[0] == "just_dna_compiler"
        for name in node.names
        if name.name.startswith("_")
    }
    assert not imports


def test_strict_unresolved_precedes_mirror_refusal(
    spec: Path, events: pl.DataFrame, records: pl.DataFrame
) -> None:
    reference = _install(spec, events)
    _draft(spec, records)
    # The other site is absent from this CFTR-only Ensembl slice.
    other = pl.read_csv(_SLICE / "clinpgx_rs3832043.tsv", separator="\t", infer_schema=False)
    draft_pharm_variants(spec, snapshot=_snapshot(spec, other), declared_use="non_commercial")
    with pytest.raises(EnrichmentError, match="unresolved after the chain") as caught:
        _without_witnesses(spec, reference, strict=True)
    assert "rs3832043" in str(caught.value)
    assert not (spec / "resolution.csv").exists()
