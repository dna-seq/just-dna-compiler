"""RM539 counts authored variants once, even when a compile expands their genotypes."""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
import yaml
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.base import derive_variant_key
from just_dna_format.keys import key_variant
from just_dna_format.layout import DERIVED_SUBDIR
from just_dna_format.spelling import fold_chrom

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_SOURCE = _EXAMPLES / "apoe_klvs_meta"
_CODE = "variant_without_study"
_PHRASE = "variants have no studies.csv row naming them"
_Row = dict[str, str]


def _rows(path: Path) -> list[_Row]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(path: Path, rows: list[_Row]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=dict.fromkeys(k for r in rows for k in r))
        writer.writeheader()
        writer.writerows(rows)


def _spec(path: Path, variants: list[_Row], studies: list[_Row], resolution: list[_Row]) -> None:
    shutil.copyfile(_SOURCE / "module_spec.yaml", path / "module_spec.yaml")
    _write(path / "variants.csv", variants)
    _write(path / "studies.csv", studies)
    if resolution:
        _write(path / "resolution.csv", resolution)


def _messages(warnings: list[str]) -> list[str]:
    return [w for w in warnings if _PHRASE in w]


def _panel() -> tuple[list[_Row], list[_Row], list[_Row]]:
    variants = _rows(_SOURCE / "variants.csv")
    keys = {r["rsid"] for r in variants}
    study = next(r for r in _rows(_SOURCE / "studies.csv") if r["rsid"] in keys)
    loci = [r for r in _rows(_SOURCE / "resolution.csv") if r["variant_key"] in keys]
    # Only the placement cells are inputs here. The VRS attestations in the corpus describe
    # its original alleles and assembly, whereas several cases deliberately change those cells.
    columns = (
        "variant_key",
        "rsid",
        "chrom",
        "start",
        "ref",
        "alts",
        "genome_build",
        "locus_index",
        "source",
        "status",
    )
    return variants, [study], [{k: r[k] for k in columns} for r in loci]


@pytest.mark.parametrize("strict", [False, True])
def test_genotypes_count_once_through_validate_compile_and_reverse(tmp_path: Path, strict: bool) -> None:
    variants, studies, loci = _panel()
    _spec(tmp_path, variants, studies, loci)
    keys = {r["rsid"] for r in variants}
    missing = keys - {s["rsid"] for s in studies}
    assert len(missing) == 1 and len(keys) < len(variants)
    checked = validate_spec(tmp_path, strict=strict)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert f"{len(missing)} of {len(keys)} {_PHRASE}" in message
    assert missing.pop() in message and "Find a paper or drop the variant" in message
    for lap, source in enumerate((tmp_path, tmp_path / "reversed")):
        out = tmp_path / f"out-{lap}"
        compiled = compile_module(source, out, strict=strict)
        assert compiled.success and compiled.manifest, compiled.errors
        manifest = compiled.manifest.compilation
        assert _messages(compiled.warnings) == _messages(manifest.warnings) == [message]
        assert checked.warnings_summary[_CODE] == manifest.warnings_summary[_CODE] == 1
        if lap == 0:
            reverse_module(out, tmp_path / "reversed")


@pytest.mark.parametrize(
    "handle",
    ["rsid", "study_position", "variant_position", "resolved_rsid", "indel", "other_alt", "key_spelling"],
)
def test_shared_identifier_grounds_only_the_named_variant(tmp_path: Path, handle: str) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    place = {k: locus[k] for k in ("chrom", "start", "ref")}
    lead_rows = [r for r in variants if r["rsid"] == lead]
    (other,) = {r["rsid"] for r in variants} - {lead}
    if handle == "key_spelling":
        locus["variant_key"] = lead.upper()
    if handle in {"study_position", "other_alt", "indel", "key_spelling"}:
        study.pop("rsid")
        study.update(place, chrom="chr" + place["chrom"])
    if handle in {"variant_position", "resolved_rsid", "other_alt"}:
        for r in lead_rows:
            r.pop("rsid")
            r.update(place, alts=locus["alts"])
        if handle == "resolved_rsid":
            locus["variant_key"] = derive_variant_key(
                None, place["chrom"], int(place["start"]), place["ref"], locus["alts"]
            )
        if handle == "other_alt":
            variants.append({**lead_rows[0], "alts": "T", "genotype": "T/T"})
    if handle == "indel":
        # A second (right-shifted) spelling filed under the same rsID.
        for r in lead_rows:
            r.update(place, start=str(int(place["start"]) + 1), alts=place["ref"] * 2)
        locus["alts"] = place["ref"] * 2
    _spec(tmp_path, variants, studies, loci)
    checked = validate_spec(tmp_path)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert f"1 of {2 + (handle == 'other_alt')} {_PHRASE}" in message and other in message
    assert "could not be compared" not in message
    _write(
        tmp_path / "studies.csv",
        [study, {"rsid": other, "pmid": study["pmid"]}],
    )
    assert _CODE not in validate_spec(tmp_path).warnings_summary


def test_proxy_and_module_citation(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    (proxy,) = {r["rsid"] for r in variants} - {study["rsid"]}
    study["proxy_rsid"] = proxy
    _spec(tmp_path, variants, [study, {"pmid": study["pmid"]}], loci)
    checked = validate_spec(tmp_path)
    assert checked.valid, checked.errors
    [message] = _messages(checked.warnings)
    assert "1 of 2" in message and proxy in message
    assert "1 module-level citation" in message


@pytest.mark.parametrize("mode", ["off", "absent", "GRCh37"])
def test_incomparable_is_unknown_in_both_directions(tmp_path: Path, mode: str) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    place = {k: locus[k] for k in ("chrom", "start", "ref")}
    for side in ("variant", "study"):
        vs = [dict(r) for r in variants]
        ss = [dict(study)]
        if side == "variant":
            for r in vs:
                if r["rsid"] == lead:
                    r.pop("rsid")
                    r.update(place)
        else:
            ss = [{**place, "pmid": study["pmid"]}]
            for r in vs:
                if r["rsid"] != lead:
                    other = next(lo for lo in loci if lo["rsid"] == r["rsid"])
                    r.update({k: other[k] for k in place})
        if mode == "GRCh37":
            for lo in loci:
                lo["genome_build"] = mode
        _spec(tmp_path, vs, ss, [] if mode == "absent" else loci)
        if mode == "GRCh37":
            shutil.copyfile(_EXAMPLES / "grch37_build/module_spec.yaml", tmp_path / "module_spec.yaml")
        checked = validate_spec(tmp_path, resolve_with_ensembl=mode != "off")
        assert checked.valid, checked.errors
        [message] = _messages(checked.warnings)
        assert f"1 of 2 {_PHRASE}" in message and "1 could not be compared" in message


@pytest.mark.parametrize("unread", ["variants", "studies", "resolution", "missing", "empty"])
def test_load_error_withholds_the_finding(tmp_path: Path, unread: str) -> None:
    _spec(tmp_path, *_panel())
    studies = tmp_path / "studies.csv"
    if unread == "missing":
        studies.unlink()
    elif unread == "empty":
        studies.write_text("pmid\n")
    else:
        path = tmp_path / f"{unread}.csv"
        rows = _rows(path)
        _write(path, [*rows, {**rows[0], "rsid": "invalid"}])
    checked = validate_spec(tmp_path)
    assert not checked.valid and any(
        (unread if unread not in {"missing", "empty"} else "studies") + ".csv" in e for e in checked.errors
    )
    assert _CODE not in checked.warnings_summary


def test_two_copies_leave_the_resolution_table_unread(tmp_path: Path) -> None:
    _spec(tmp_path, *_panel())
    (tmp_path / DERIVED_SUBDIR).mkdir()
    shutil.copyfile(tmp_path / "resolution.csv", tmp_path / DERIVED_SUBDIR / "resolution.csv")
    checked = validate_spec(tmp_path)
    assert not checked.valid and any("same table in two places" in e for e in checked.errors)
    assert _CODE not in checked.warnings_summary
    compiled = compile_module(tmp_path, tmp_path / "out")
    assert not compiled.success and any("same table in two places" in e for e in compiled.errors)
    for result in (checked, compiled):
        assert "resolution_not_injected" not in result.warnings_summary
        assert not any("No resolution.csv" in w for w in result.warnings)


def test_absent_resolution_still_reports_unplaced_variants(tmp_path: Path) -> None:
    variants, studies, _ = _panel()
    _spec(tmp_path, variants, studies, [])
    for result in (validate_spec(tmp_path), compile_module(tmp_path, tmp_path / "out")):
        assert "resolution_not_injected" in result.warnings_summary
        assert any("No resolution.csv" in w for w in result.warnings)


def test_expansion_keeps_its_authored_denominator_on_both_laps(tmp_path: Path) -> None:
    source = _EXAMPLES / "pathogenic_clinvar"
    rsid = "rs1554917888"
    variants = [r for r in _rows(source / "variants.csv") if r["rsid"] == rsid]
    loci = [r for r in _rows(source / "resolution.csv") if r["variant_key"] == rsid]
    pmid = next(r["pmid"] for r in _rows(source / "studies.csv") if r["rsid"] == rsid)
    _spec(tmp_path, variants, [{"pmid": pmid}], loci)
    first = compile_module(tmp_path, tmp_path / "out")
    assert first.success and first.manifest, first.errors
    assert first.manifest.compilation.expanded_keys
    [message] = _messages(first.warnings)
    assert f"1 of 1 {_PHRASE}" in message and rsid in message
    second = compile_module(reverse_module(tmp_path / "out", tmp_path / "lap2"), tmp_path / "out2")
    assert second.success and _messages(second.warnings) == [message]
    # One placement names the authored rsID, even though the table also places it elsewhere.
    locus_study = {k: loci[-1][k] for k in ("chrom", "start", "ref")}
    other_variants, other_studies, other_loci = _panel()
    other = other_studies[0]["rsid"]
    _spec(
        tmp_path,
        variants + [r for r in other_variants if r["rsid"] == other],
        [{**locus_study, "pmid": pmid}],
        loci + [r for r in other_loci if r["rsid"] == other],
    )
    [remaining] = _messages(validate_spec(tmp_path).warnings)
    assert f"1 of 2 {_PHRASE}" in remaining and other in remaining
    assert "could not be compared" not in remaining


def _raw_counts(spec: Path) -> tuple[set[str], dict[str, str]]:
    """Nested join over CSV cells, independent of the compiler's row indexes and placement helpers."""
    build = yaml.safe_load((spec / "module_spec.yaml").read_text()).get("genome_build", "GRCh38")
    placements = _rows(spec / "resolution.csv") if build == "GRCh38" else []

    def identity(row: _Row) -> str:
        return derive_variant_key(
            row.get("rsid") or None,
            fold_chrom(row.get("chrom")),
            int(row["start"]) if row.get("start") else None,
            row.get("ref") or None,
            row.get("alts") or None,
            build=build,
        )

    def handles(row: _Row) -> tuple[set[str], set[tuple[str | None, int, str]]]:
        rsids = {row["rsid"]} if row.get("rsid") else set()

        def positions(rows: list[_Row]) -> set[tuple[str | None, int, str]]:
            return {
                (fold_chrom(r["chrom"]), int(r["start"]), r.get("ref", "")) for r in rows if r.get("start")
            }

        key = identity(row)
        placed = [
            r
            for r in placements
            if r["variant_key"] == key
            and r["status"] != "not_found"
            and r["genome_build"] == build
            and r.get("start")
        ]
        own, others = positions([row]), positions(placed)
        if not rsids:
            rsids.update(r["rsid"] for r in placed if r.get("rsid"))
        return rsids, own | others if not own or len(others) == 1 else own

    studies = [handles(row) for row in _rows(spec / "studies.csv") if row.get("rsid") or row.get("start")]
    named_or_unknown: set[str] = set()
    variants: dict[str, str] = {}
    for row in _rows(spec / "variants.csv"):
        key = identity(row)
        label = row.get("rsid") or f"{fold_chrom(row['chrom'])}:{row['start']} {row.get('ref', '')}"
        if not row.get("rsid") and row.get("alts"):
            label += f">{row['alts']}"
        variants.setdefault(key, label.strip())
        ids, places = handles(row)
        for sids, sites in studies:
            if ids & sids or places & sites or not ((ids and sids) or (places and sites)):
                named_or_unknown.add(key)
                break
    return set(variants) - named_or_unknown, variants


def _assert_corpus_count(spec: Path, *, authored: Path | None = None) -> None:
    missing, variants = _raw_counts(authored or spec)
    checked = validate_spec(spec)
    assert checked.valid, checked.errors
    messages = _messages(checked.warnings)
    expected_findings = int(bool(missing))
    assert checked.warnings_summary.get(_CODE, 0) == len(messages) == expected_findings, spec.name
    if missing:
        [message] = messages
        assert f"{len(missing)} of {len(variants)} {_PHRASE}" in message
        shown = sorted(variants[key] for key in missing)[:3]
        assert message.split("(e.g. ", 1)[1].split(")", 1)[0].split(" (+", 1)[0].split("; ") == shown
        if len(missing) > len(shown):
            assert f"(+{len(missing) - len(shown)} more)" in message


@pytest.mark.parametrize(
    "spec", sorted(p.parent for p in _EXAMPLES.glob("*/module_spec.yaml")), ids=lambda p: p.name
)
def test_reference_corpus(spec: Path) -> None:
    _assert_corpus_count(spec)


def test_multimorbidity_aging(tmp_path: Path) -> None:
    # The consumer fixture is available beside both ordinary checkouts and linked worktrees.
    relative = Path("just-dna-lite/data/modules/generated/multimorbidity_aging")
    for parent in _EXAMPLES.parents:
        spec = parent / relative
        if (spec / "variants.csv").is_file():
            # Older consumer copies store a DOI in the PMID column. Keep every study
            # and every handle, changing only the citation spelling in the temporary copy.
            studies = _rows(spec / "studies.csv")
            legacy = [s for s in studies if s["pmid"].startswith("DOI:")]
            if legacy:
                original = validate_spec(spec)
                assert not original.valid and _CODE not in original.warnings_summary
                for s in legacy:
                    s["doi"] = s["pmid"].removeprefix("DOI:")
                    s["pmid"] = "NONE"
            shutil.copytree(spec, tmp_path, dirs_exist_ok=True)
            _write(tmp_path / "studies.csv", studies)
            _assert_corpus_count(tmp_path, authored=spec)
            return
    pytest.skip("the just-dna-lite multimorbidity_aging fixture is absent")


def test_coordinate_example_can_be_found_in_the_authored_csv(tmp_path: Path) -> None:
    source = _EXAMPLES / "mt_common_deletion"
    rows = _rows(source / "variants.csv")
    variant = next(r for r in rows if len(r["ref"]) == len(r["alts"]) == 1)
    pmid = next(r["pmid"] for r in _rows(source / "studies.csv") if r["start"] == variant["start"])
    _spec(tmp_path, [variant], [{"pmid": pmid}], [])
    [message] = _messages(validate_spec(tmp_path).warnings)
    assert f"{fold_chrom(variant['chrom'])}:{variant['start']} {variant['ref']}>{variant['alts']}" in message


def test_a_dropped_rule_does_not_change_the_sentence_after_reverse(tmp_path: Path) -> None:
    source = _EXAMPLES / "mt_common_deletion"
    variants = _rows(source / "variants.csv")
    deletion = next(r for r in variants if r["alts"].startswith("<DEL:"))
    deletion.update(alts="<DEL>", genotype="<DEL>")
    pmid = next(r["pmid"] for r in _rows(source / "studies.csv") if r["start"] == deletion["start"])
    _spec(tmp_path, variants, [{"pmid": pmid}], [])
    first = compile_module(tmp_path, tmp_path / "out")
    assert first.success and "symbolic_allele_unusable" in first.warnings_summary, first.errors
    second = compile_module(reverse_module(tmp_path / "out", tmp_path / "lap2"), tmp_path / "out2")
    [message] = _messages(second.warnings)
    assert second.success and _messages(first.warnings) == [message], second.errors


@pytest.mark.parametrize("spelling", ["study_only", "uppercase_key"])
def test_reverse_keeps_the_placement_used_to_name_a_variant(tmp_path: Path, spelling: str) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    place = {k: locus[k] for k in ("chrom", "start", "ref")}
    if spelling == "study_only":
        for row in variants:
            if row["rsid"] == lead:
                row.pop("rsid")
                row.update(place, alts=locus["alts"])
    else:
        locus["variant_key"] = lead.upper()
        study.pop("rsid")
        study.update(place)
    _spec(tmp_path, variants, studies, loci)
    first = compile_module(tmp_path, tmp_path / "out")
    assert first.success, first.errors
    [message] = _messages(first.warnings)
    second = compile_module(reverse_module(tmp_path / "out", tmp_path / "lap2"), tmp_path / "out2")
    assert second.success, second.errors
    assert _messages(second.warnings) == [message]
    third = compile_module(reverse_module(tmp_path / "out2", tmp_path / "lap3"), tmp_path / "out3")
    assert third.success, third.errors
    assert (tmp_path / "lap3/resolution.csv").read_bytes() == (tmp_path / "lap2/resolution.csv").read_bytes()
    assert {p.name: p.read_bytes() for p in (tmp_path / "out3").glob("*.parquet")} == {
        p.name: p.read_bytes() for p in (tmp_path / "out2").glob("*.parquet")
    }


def _assert_resolution_round_trip(spec: Path) -> None:
    keys = {key_variant(r["variant_key"]) for r in _rows(spec / "resolution.csv")}
    first = compile_module(spec, spec / "out")
    assert first.success and first.manifest, first.errors
    lap = reverse_module(spec / "out", spec / "lap2")
    assert {r["variant_key"] for r in _rows(lap / "resolution.csv")} == keys
    second = compile_module(lap, spec / "out2")
    assert second.success and second.manifest, second.errors
    assert second.warnings == first.warnings
    assert second.manifest.content_signature == first.manifest.content_signature
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    assert second.manifest.compilation.resolution_signature == first.manifest.compilation.resolution_signature
    third_spec = reverse_module(spec / "out2", spec / "lap3")
    assert (third_spec / "resolution.csv").read_bytes() == (lap / "resolution.csv").read_bytes()
    third = compile_module(third_spec, spec / "out3")
    assert third.success and third.manifest, third.errors
    assert third.manifest.artifact.digest == second.manifest.artifact.digest


def test_study_loci_are_null_for_variant_table_keys(tmp_path: Path) -> None:
    # The before/after byte measurement for this module is in INTEGRATION_0_13.
    leads = {s["rsid"] for s in _rows(_SOURCE / "studies.csv")}
    variants = {v["rsid"] for v in _rows(_SOURCE / "variants.csv")}
    haplotypes = {h["rsid"] for h in _rows(_SOURCE / "haplotypes.csv")}
    assert leads - variants and leads <= variants | haplotypes
    result = compile_module(_SOURCE, tmp_path / "out")
    assert result.success, result.errors
    frame = pl.read_parquet(tmp_path / "out/studies.parquet")
    assert set(frame["rsid"]) == leads
    assert frame.schema["variant_loci"] == frame.schema["proxy_loci"]
    assert frame["variant_loci"].is_null().all()


@pytest.mark.parametrize("resolve", [True, False])
def test_study_loci_keep_the_lead_before_its_proxy(tmp_path: Path, resolve: bool) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study["rsid"]
    placement = next(r for r in loci if r["rsid"] == lead)
    placement["variant_key"] = lead.upper()
    proxy = next(r["rsid"] for r in loci if r["rsid"] != lead)
    study["proxy_rsid"] = proxy
    rows = [r for r in variants if r["rsid"] == lead]
    for row in rows:
        row.pop("rsid")
        row.update({k: placement[k] for k in ("chrom", "start", "ref", "alts")})
    _spec(tmp_path, rows, [study, {"pmid": study["pmid"]}], loci)
    if resolve:
        _assert_resolution_round_trip(tmp_path)
        assert [r["variant_key"] for r in _rows(tmp_path / "lap2/resolution.csv")] == [lead, proxy]
    else:
        result = compile_module(tmp_path, tmp_path / "out", resolve_with_ensembl=False)
        assert result.success, result.errors
    frame = pl.read_parquet(tmp_path / "out/studies.parquet")
    for column, rsid in (("variant_loci", lead), ("proxy_loci", proxy)):
        carried, citation = frame[column].to_list()
        assert citation is None
        if resolve:
            assert [r["rsid"] for r in carried] == [rsid]
        else:
            assert carried is None


def test_study_loci_use_the_coordinate_key_when_no_rsid_is_authored(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study.pop("rsid")
    placement = next(r for r in loci if r["rsid"] == lead)
    study.update({k: placement[k] for k in ("chrom", "start", "ref")})
    placement["variant_key"] = derive_variant_key(None, study["chrom"], int(study["start"]), study["ref"])
    _spec(tmp_path, variants, studies, loci)
    _assert_resolution_round_trip(tmp_path)


@pytest.mark.parametrize("prefix", ["RS", "Rs"])
def test_resolution_key_spelling_places_and_round_trips(tmp_path: Path, prefix: str) -> None:
    variants, studies, loci = _panel()
    lead = studies[0]["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    original = next(r for r in _rows(_SOURCE / "resolution.csv") if r["rsid"] == lead)
    locus.update(variant_key=prefix + lead[2:], vrs_id=original["vrs_id"], vrs_spec=original["vrs_spec"])
    _spec(tmp_path, variants, studies, loci)
    checked = validate_spec(tmp_path)
    assert checked.valid, checked.errors
    assert not any("not in the resolution table" in w for w in checked.warnings)
    _assert_resolution_round_trip(tmp_path)
    for out in ("out", "out2"):
        weights = pl.read_parquet(tmp_path / out / "weights.parquet").filter(pl.col("rsid") == lead)
        assert set(weights.select("chrom", "start").rows()) == {(locus["chrom"], int(locus["start"]))}
        assert set(weights["vrs_id"].explode()) == {original["vrs_id"]}


def test_unpositioned_miss_uses_the_same_canonical_key(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    lead = studies[0]["rsid"]
    miss = next(r for r in loci if r["rsid"] == lead)
    for cell in ("chrom", "start", "ref", "alts"):
        miss.pop(cell)
    miss.update(variant_key=lead.upper(), status="not_found", source="cache")
    _spec(tmp_path, variants, studies, loci)
    _assert_resolution_round_trip(tmp_path)
    restored = next(r for r in _rows(tmp_path / "lap2/resolution.csv") if r["variant_key"] == lead)
    assert restored["status"] == "not_found"


def test_positional_table_uses_the_same_resolution_key(tmp_path: Path) -> None:
    source = _EXAMPLES / "cyp2c19_star_alleles"
    shutil.copytree(source, tmp_path, dirs_exist_ok=True, ignore=shutil.ignore_patterns("verification.json"))
    loci = _rows(source / "resolution.csv")
    lead = _rows(source / "haplotypes.csv")[0]["rsid"]
    locus = next(r for r in loci if r["variant_key"] == lead)
    locus["variant_key"] = lead.upper()
    _write(tmp_path / "resolution.csv", loci)
    _assert_resolution_round_trip(tmp_path)
    placed = pl.read_parquet(tmp_path / "out/haplotypes.parquet").filter(pl.col("rsid") == lead)
    assert set(placed["chrom"]) == {locus["chrom"]}


@pytest.mark.parametrize(
    ("coordinate", "check"),
    [
        ("variant", "orphans"),
        ("study", "orphans"),
        ("variant", "weights"),
        ("study", "weights"),
        ("variant", "reverse"),
        ("study", "reverse"),
    ],
)
def test_study_placement_joins_both_ways(tmp_path: Path, coordinate: str, check: str) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    study["effect_unit"] = "SD"
    lead = study["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    place = {k: locus[k] for k in ("chrom", "start", "ref")}
    _spec(tmp_path, variants, studies, loci)
    baseline = compile_module(tmp_path, tmp_path / "baseline")
    assert baseline.success, baseline.errors
    if coordinate == "study":
        study.pop("rsid")
        study.update(place)
    else:
        for row in variants:
            if row["rsid"] == lead:
                row.pop("rsid")
                row.update(place, alts=locus["alts"])
    _spec(tmp_path, variants, studies, loci)
    if check == "reverse":
        _assert_resolution_round_trip(tmp_path)
    elif check == "orphans":
        for result in (validate_spec(tmp_path), compile_module(tmp_path, tmp_path / "out")):
            assert not result.errors
            assert not [
                w
                for w in result.warnings
                if "Studies reference variants not in" in w or "no table in this module names" in w
            ]
    else:
        result = compile_module(tmp_path, tmp_path / "out")
        assert result.success, result.errors

        def facts(out: str) -> set[tuple[str, bool | None]]:
            weights = pl.read_parquet(tmp_path / out / "weights.parquet")
            rows = weights.filter(pl.col("start") == int(place["start"]))
            return set(rows.select("effect_unit", "outcome_lifespan").rows())

        expected = facts("baseline")
        assert expected and all(unit is not None for unit, _ in expected)
        assert facts("out") == expected


@pytest.mark.parametrize("repeat_index", [False, True])
def test_each_expanded_locus_uses_the_canonical_key(tmp_path: Path, repeat_index: bool) -> None:
    source = _EXAMPLES / "pathogenic_clinvar"
    rsid = "rs1554917888"
    variants = [r for r in _rows(source / "variants.csv") if r["rsid"] == rsid]
    loci = [r for r in _rows(source / "resolution.csv") if r["variant_key"] == rsid]
    loci[0]["variant_key"] = rsid.upper()
    if repeat_index:
        # A hand-filled table can leave both at the default ordinal.
        loci[-1]["locus_index"] = loci[0]["locus_index"]
    study = next(r for r in _rows(source / "studies.csv") if r["rsid"] == rsid)
    _spec(tmp_path, variants, [{"pmid": study["pmid"], "rsid": rsid}], loci)
    _assert_resolution_round_trip(tmp_path)
    assert pl.read_parquet(tmp_path / "out/studies.parquet")["variant_loci"].is_null().all()
    returned = _rows(tmp_path / "lap2/resolution.csv")
    assert [(r["variant_key"], r["locus_index"]) for r in returned] == [
        (rsid, r["locus_index"]) for r in loci
    ]


def test_placed_study_can_rule_out_a_coordinate_without_naming_it(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    lead = studies[0]["rsid"]
    locus = next(r for r in loci if r["rsid"] != lead)
    others = [r for r in variants if r["rsid"] == locus["rsid"]]
    for row in others:
        row.pop("rsid")
        row.update({k: locus[k] for k in ("chrom", "start", "ref", "alts")})
    placement = next(r for r in loci if r["rsid"] == lead)
    placement["variant_key"] = lead.upper()
    _spec(tmp_path, others, studies, [placement])
    checked = validate_spec(tmp_path)
    assert checked.valid, checked.errors
    assert {_CODE, "study_variant_orphan"} <= checked.warnings_summary.keys()
    assert "derived_row_orphan" not in checked.warnings_summary
    compiled = compile_module(tmp_path, tmp_path / "out")
    assert compiled.success, compiled.errors
    assert compiled.warnings_summary == checked.warnings_summary


def test_disabled_resolution_counts_keys_by_identity(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    _spec(tmp_path, variants, studies, [*loci, {**loci[0], "variant_key": loci[0]["variant_key"].upper()}])
    result = validate_spec(tmp_path, resolve_with_ensembl=False)
    assert result.valid, result.errors
    expected = {r["variant_key"] for r in loci}
    assert any(f"covering {len(expected)} variant key(s)" in w for w in result.warnings)


@pytest.mark.parametrize("also_by_lead", [False, True])
def test_coordinate_resolution_key_uses_the_canonical_contig(tmp_path: Path, also_by_lead: bool) -> None:
    variants, studies, loci = _panel()
    lead = studies[0]["rsid"]
    locus = next(r for r in loci if r["rsid"] == lead)
    place = {k: locus[k] for k in ("chrom", "start", "ref")}
    for row in variants:
        if row["rsid"] == lead:
            row.pop("rsid")
            row.update(place)
    if also_by_lead:
        # Filling the rsID into weights does not carry a second placement filed under that rsID.
        loci.append(dict(locus))
    locus["variant_key"] = "chr" + derive_variant_key(None, place["chrom"], int(place["start"]), place["ref"])
    _spec(tmp_path, variants, studies, loci)
    _assert_resolution_round_trip(tmp_path)
    weights = pl.read_parquet(tmp_path / "out/weights.parquet")
    assert set(weights.filter(pl.col("start") == int(place["start"]))["rsid"]) == {lead}
    (carried,) = pl.read_parquet(tmp_path / "out/studies.parquet")["variant_loci"].to_list()
    assert (carried is not None) == also_by_lead


def test_reverse_writes_the_canonical_proxy_key_last(tmp_path: Path) -> None:
    variants, studies, loci = _panel()
    (study,) = studies
    lead = study["rsid"]
    proxy = next(r for r in loci if r["rsid"] != lead)
    study["proxy_rsid"] = proxy["rsid"]
    proxy["variant_key"] = proxy["rsid"].upper()
    rows = [r for r in variants if r["rsid"] == lead]
    _spec(tmp_path, rows, studies, loci)
    _assert_resolution_round_trip(tmp_path)
    assert [r["variant_key"] for r in _rows(tmp_path / "lap2/resolution.csv")] == [lead, proxy["rsid"]]
