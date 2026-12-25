"""Ordered, counted and scored rows through both entry points and the inverse."""

import csv
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_format.keys import cell_key
from just_dna_format.meta import MetaRow, evaluate_rule, evaluate_rules, in_trans, split_members
from just_dna_format.vrs import par_partner

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_MEMBER = "variants[gene=PALB2]"
_OTHER = "variants[state=risk]"
_RULE = {"rule_set": "Screen", "rule_rank": "1", "phenotype": "found"}
_SCORE = {"members": "model_terms[model=eye]", "link": "multinomial_logit", "phenotype": "blue"}


def _write(spec: Path, rows: list[dict[str, str]]) -> Path:
    fields = list(dict.fromkeys(name for row in rows for name in row))
    with (spec / "meta.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)
    return spec


def _module(tmp_path: Path, *rows: dict[str, str]) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir()
    for name in ("module_spec.yaml", "variants.csv", "resolution.csv", "studies.csv"):
        shutil.copy(_EXAMPLES / "hboc_palb2" / name, spec)
    return _write(spec, [dict({"members": _MEMBER, "conclusion": "Listed matches"}, **r) for r in rows])


def _refused(spec: Path, message: str, *, strict: bool = False) -> None:
    out = spec.parent / "bad"
    check = validate_spec(spec, strict=strict)
    built = compile_module(spec, out, strict=strict)
    assert not check.valid and not built.success and not out.exists()
    errors = [e for e in check.errors if message in e]
    assert errors and set(errors) <= set(built.errors), (check.errors, built.errors)


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ({"rule_rank": "1"}, "rule_rank requires rule_set"),
        ({"otherwise": "none"}, "otherwise requires rule_set"),
        ({"rule_set": "eye"}, "rule_set requires rule_rank"),
        ({"rule_set": "eye", "rule_rank": "1"}, "rule_set requires phenotype"),
        (dict(_RULE, rule_rank="0"), "greater than or equal to 1"),
        ({"min_count": "1"}, "greater than or equal to 2"),
        ({"min_count": "2", "members": "diplotypes[gene=APOE]"}, "min_count requires variants"),
        *(
            (dict(_SCORE, **{k: v}), f"a scored row cannot state {k}")
            for k, v in {"rule_set": "eye", "rule_rank": "2", "otherwise": "none", "min_count": "2"}.items()
        ),
        ({"call_floor": "0"}, "call_floor requires multinomial_logit"),
        (dict(_SCORE, link="identity", call_floor="1"), "call_floor requires multinomial_logit"),
        (dict(_SCORE, call_floor="-0.1"), "call_floor must be within"),
        (dict(_SCORE, call_floor="1.1"), "call_floor must be within"),
    ],
)
def test_refusals(tmp_path: Path, row: dict[str, str], message: str) -> None:
    _refused(_module(tmp_path, row), message)


@pytest.mark.parametrize("name", ["sex", "drug", "otherwise"])
def test_set_agreement(tmp_path: Path, name: str) -> None:
    first = dict(_RULE, otherwise="clear")
    second = dict(_RULE, members=_OTHER, rule_set="SCREEN", **{name: "male" if name == "sex" else "other"})
    _refused(_module(tmp_path, first, second), f"disagrees on {name}")


def _round_trip(spec: Path) -> Path:
    out = spec.parent / "out"
    first = compile_module(spec, out, strict=True)
    assert first.success and first.manifest, first.errors
    rev = reverse_module(out, spec.parent / "rev")
    second = compile_module(rev, spec.parent / "again", strict=True)
    assert second.success and second.manifest, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert first.manifest.content_signature == second.manifest.content_signature
    return out


def test_call_floor(tmp_path: Path) -> None:
    spec = shutil.copytree(_EXAMPLES / "hirisplex", tmp_path / "spec")
    rows = list(csv.DictReader((spec / "meta.csv").read_text().splitlines()))
    eye = [i for i, r in enumerate(rows) if r["members"] == "model_terms[model=hirisplex_eye]"]
    shade = [i for i, r in enumerate(rows) if r["members"] == "model_terms[model=hirisplex_hair_shade]"]
    assert len(eye) > 2 and shade
    for i in eye:
        rows[i]["call_floor"] = "0.7"
    rows[eye[1]]["call_floor"] = "0.71"
    _refused(_write(spec, rows), "disagrees on call_floor")
    # A blank beside a stated floor is a second value, not silence (the pm, 2026-12-23).
    rows[eye[1]]["call_floor"] = ""
    _refused(_write(spec, rows), "disagrees on call_floor")
    rows[eye[1]]["call_floor"] = "0.70"
    for i in shade:
        rows[i]["call_floor"] = "0"
    out = _round_trip(_write(spec, rows))
    assert pl.read_parquet(out / "meta.parquet")["call_floor"].to_list() == [
        float(r["call_floor"]) if "call_floor" in r else None for r in rows
    ]
    assert not (out / "meta_rules.parquet").exists()


def test_interleaved(tmp_path: Path) -> None:
    spec = _module(
        tmp_path,
        {},
        dict(_RULE, otherwise="none"),
        {"members": _OTHER},
        {"min_count": "2"},
        dict(_RULE, rule_set="other"),
        {"min_count": "3"},
    )
    out = _round_trip(spec)
    rules = pl.read_parquet(out / "meta_rules.parquet")
    assert rules["authored_row"].to_list() == [1, 3, 4, 5]
    assert pl.read_parquet(out / "meta.parquet")["members"].to_list() == [_MEMBER, _OTHER]
    assert all(
        indices == [0, 1] for indices in pl.read_parquet(out / "meta_resolved.parquet")["meta_rows"].to_list()
    )
    for path in (spec, tmp_path / "rev"):
        rows = list(csv.DictReader((path / "meta.csv").read_text().splitlines()))
        assert [r["rule_set"] for r in rows] == ["", "Screen", "", "", "other", ""]


def test_unreachable(tmp_path: Path) -> None:
    # A real mirrored insertion/deletion expands twice and both members select the one authored key.
    key = "rs587776418"
    spec = _module(
        tmp_path, {"members": f"variants[variant_key={key}] & variants[rsid={key}]", "min_count": "2"}
    )
    phrase = "min_count=2 exceeds the 1 distinct matched variant"
    _refused(spec, phrase, strict=True)
    out = tmp_path / "warn"
    result = compile_module(spec, out)
    assert result.success and result.manifest, result.errors
    assert result.manifest.compilation.warnings_summary["meta_count_unreachable"] == 1
    assert any(phrase in w for w in result.manifest.compilation.warnings)
    matches = pl.read_parquet(out / "meta_rules.parquet").row(0, named=True)["matches"]
    assert {m["member"] for m in matches} == {0, 1}
    assert {m["key"][0] for m in matches} == {key}
    assert pl.read_parquet(out / "weights.parquet").filter(pl.col("rsid") == key).height > 1


@pytest.mark.parametrize("phase", ["", "trans"])
def test_hart_one_site_can_hit_both_copies(tmp_path: Path, phase: str) -> None:
    spec = shutil.copytree(_EXAMPLES / "hart_2013", tmp_path / "spec")
    rows = list(csv.DictReader((spec / "meta.csv").read_text().splitlines()))
    site = "rs12913832"
    members = " & ".join(f"variants[variant_key={site}, genotype={gt}]" for gt in ("A/G", "G/G"))
    rows.append({"members": members, "phase": phase, "min_count": "2", "conclusion": "Both copies"})
    _write(spec, rows)
    checked = validate_spec(spec)
    out = tmp_path / "best_effort"
    built = compile_module(spec, out)
    assert checked.valid and built.success and built.manifest, (checked.errors, built.errors)
    rule = pl.read_parquet(out / "meta_rules.parquet").row(-1, named=True)
    assert {m["member"] for m in rule["matches"]} == {0, 1}
    assert {m["key"][0] for m in rule["matches"]} == {site}
    code = "meta_count_unreachable"
    if phase == "trans":
        (target,) = set(rule["counted_alleles"])
        assert in_trans([(target, [("G", None), ("G", None)])]) is True
        assert in_trans([(target, [("A", None), ("G", None)])]) is False
        for result in (checked, built, built.manifest.compilation):
            assert code not in result.warnings_summary
        assert validate_spec(spec, strict=True).valid
        _round_trip(spec)
    else:
        for result in (checked, built, built.manifest.compilation):
            assert result.warnings_summary[code] == 1
        _refused(spec, "min_count=2 exceeds the 1 distinct matched variant", strict=True)


@pytest.mark.parametrize(
    ("cells", "message"),
    [
        ({"phase": "cis", "min_count": "2"}, "phase must be one of"),
        ({"phase": "trans"}, "phase requires min_count=2"),
        ({"phase": "trans", "min_count": "3"}, "phase requires min_count=2"),
    ],
)
def test_phase_refused(tmp_path: Path, cells: dict[str, str], message: str) -> None:
    _refused(_module(tmp_path, cells), message)


@pytest.mark.parametrize(
    ("chrom", "gene", "message"),
    [
        ("MT", "PALB2", "phase cannot hold on MT"),
        ("Y", "PALB2", "phase cannot hold on Y outside PAR"),
        ("16", "other", "phase requires one gene"),
    ],
)
def test_phase_loci(tmp_path: Path, chrom: str, gene: str, message: str) -> None:
    spec = _module(tmp_path, {"members": _OTHER, "min_count": "2", "phase": "trans"})
    if gene == "other":
        path = spec / "variants.csv"
        path.write_text(path.read_text().replace(",PALB2,", ",other,", 1))
    else:
        path = spec / "resolution.csv"
        rows = list(csv.DictReader(path.read_text().splitlines()))
        rows[0].update(chrom=chrom, start="12000" if chrom == "MT" else "12000000")
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    _refused(spec, message)


def test_phase_allele(tmp_path: Path) -> None:
    spec = _module(tmp_path, {"min_count": "2", "phase": "trans"})
    out = _round_trip(spec)
    rule = pl.read_parquet(out / "meta_rules.parquet").row(0, named=True)
    assert rule["phase"] == "trans"
    actual = {m["key"][0]: allele for m, allele in zip(rule["matches"], rule["counted_alleles"], strict=True)}
    loci = list(csv.DictReader((spec / "resolution.csv").read_text().splitlines()))
    for v in csv.DictReader((spec / "variants.csv").read_text().splitlines()):
        refs = {r["ref"] for r in loci if r["rsid"] == v["rsid"]}
        alts = set(v["genotype"].split("/")) - refs
        assert actual[v["rsid"]] == (next(iter(alts)) if len(alts) == 1 else None)
    assert pl.read_parquet(out / "meta_resolved.parquet").is_empty()


def test_one_target_is_enough_for_trans(tmp_path: Path) -> None:
    site = "rs118203998"
    spec = _module(tmp_path, {"members": f"variants[variant_key={site}]", "phase": "trans", "min_count": "2"})
    variant = next(
        r for r in csv.DictReader((spec / "variants.csv").read_text().splitlines()) if r["rsid"] == site
    )
    refs = {
        r["ref"]
        for r in csv.DictReader((spec / "resolution.csv").read_text().splitlines())
        if r["rsid"] == site
    }
    (target,) = set(variant["genotype"].split("/")) - refs
    out = _round_trip(spec)
    assert pl.read_parquet(out / "meta_rules.parquet").row(0, named=True)["counted_alleles"] == [target]


def test_phase_in_y_par(tmp_path: Path) -> None:
    spec = _module(tmp_path, {"members": "variants[gene=SHOX]", "phase": "trans", "min_count": "2"})
    source = _EXAMPLES / "shox_par1"
    variant = next(csv.DictReader((source / "variants.csv").read_text().splitlines()))
    locus = next(
        r
        for r in csv.DictReader((source / "resolution.csv").read_text().splitlines())
        if r["rsid"] == variant["rsid"]
    )
    twin = par_partner(locus["chrom"], int(locus["start"]))
    assert twin is not None and twin[0] == "Y"
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        f'{variant["rsid"]},Y,{twin[1]},{locus["ref"]},"{locus["alts"]}",{variant["genotype"]},risk,SHOX input,SHOX\n'
    )
    (spec / "resolution.csv").unlink()
    study = next(
        r
        for r in csv.DictReader((source / "studies.csv").read_text().splitlines())
        if r["rsid"] == variant["rsid"]
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{variant['rsid']},{study['pmid']}\n")
    _round_trip(spec)


def test_selector_counts_join_ordinary_rows(tmp_path: Path) -> None:
    single = "variants[variant_key=rs118203998]"
    spec = _module(
        tmp_path, _RULE, {"members": single}, {"min_count": "2"}, {"members": f"{_OTHER} & {single}"}
    )
    out = tmp_path / "out"
    built = compile_module(spec, out, strict=True)
    assert built.success and built.manifest, built.errors
    counts = built.manifest.meta_selectors
    assert counts is not None
    assert [(item.row, item.selector, item.matches) for item in counts] == [
        (index, text, sum(match["member"] == position for match in row["matches"]))
        for index, row in enumerate(pl.read_parquet(out / "meta.parquet").to_dicts())
        for position, text in enumerate(split_members(row["members"]))
    ]


def test_count_and_trans_are_distinct(tmp_path: Path) -> None:
    spec = _module(tmp_path, {"min_count": "2"}, {"min_count": "2", "phase": "trans"})
    rules = pl.read_parquet(_round_trip(spec) / "meta_rules.parquet")
    assert rules["phase"].to_list() == [None, "trans"]


def test_one_set_with_two_spellings(tmp_path: Path) -> None:
    spec = _module(tmp_path, _RULE, dict(_RULE, rule_set="SCREEN", members=_OTHER, min_count="2"))
    rules = pl.read_parquet(_round_trip(spec) / "meta_rules.parquet").to_dicts()
    assert [r["rule_set"] for r in rules] == ["Screen", "SCREEN"]
    assert {cell_key(MetaRow, "rule_set", r["rule_set"]) for r in rules} == {"screen"}
    site, other = sorted(set.intersection(*[{m["key"][0] for m in r["matches"]} for r in rules]))[:2]
    evidence = []
    for row in rules:
        member = (
            {site.upper(): None}
            if row["min_count"] is None
            else {site: None, site.upper(): None, other: True}
        )
        result = evaluate_rule([member], min_count=row["min_count"])
        assert result == (None, {site})
        evidence.append((row["rule_rank"], row["phenotype"], result))
    assert evaluate_rules(evidence) == (None, {site})
