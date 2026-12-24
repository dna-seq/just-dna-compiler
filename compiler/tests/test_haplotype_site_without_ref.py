"""RM593 — a sparse definition needs the compiled reference at every site it omits."""

import csv
import json
import shutil
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import UNJOINABLE_PHRASE, compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.reverse import reconstructed_projection
from just_dna_compiler.resolution import resolve_positional_rows
from just_dna_format.manifest import Compilation, read_manifest
from just_dna_format.pgx import HaplotypeRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spelling import gene_key

_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_STARS = _EXAMPLES / "cyp2c19_star_alleles"
_PAIRS = _EXAMPLES / "cpic_gene_pairs"
_CODE = "haplotype_site_without_ref"
_PHRASE = "haplotypes that omit each site lack a reference base in the artifact"


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _check(spec: Path, out: Path, strict: bool) -> list[str]:
    checked = validate_spec(spec, strict=strict)
    built = compile_module(spec, out, strict=strict)
    assert checked.valid, checked.errors
    assert built.success and built.manifest is not None, built.errors
    lines = [w for w in checked.warnings if _PHRASE in w]
    assert len(lines) == len(set(lines))
    for result in (checked, built, built.manifest.compilation):
        assert [w for w in result.warnings if _PHRASE in w] == lines
        assert result.warnings_summary.get(_CODE, 0) == len(lines)
        assert not any(UNJOINABLE_PHRASE in w for w in result.warnings)
    return lines


def _expected(spec: Path, gene: str, reason: str, sites: dict[str, str]) -> str:
    rows = [r for r in _read(spec / "haplotypes.csv") if gene_key(r["gene"]) == gene_key(gene)]
    names = {r["haplotype_name"] for r in rows}
    details = []
    for site, rsid in sorted(sites.items()):
        listed = {r["haplotype_name"] for r in rows if f"{r['chrom']}:{r['start']}" == site}
        assert listed and names - listed
        label = f"{site} {rsid}" if rsid else site
        details.append(f"{label} ({len(names - listed)} of {len(names)})")
    shown = "; ".join(details[:3])
    extra = f" (+{len(details) - 3} more)" if len(details) > 3 else ""
    return (
        f"haplotypes.csv: {gene}: {len(sites)} site(s) with null ref ({reason}) — "
        f"{_PHRASE}: e.g. {shown}{extra}"
    )


@pytest.mark.parametrize("strict", [False, True])
def test_two_hosting_loci_with_both_coordinates_authored(tmp_path: Path, strict: bool) -> None:
    spec = shutil.copytree(_STARS, tmp_path / "spec")
    loci = _read(spec / "resolution.csv")
    (locus,) = [r for r in loci if r["rsid"] == "rs12769205"]
    rows = _read(spec / "haplotypes.csv")
    for row in rows:
        row["chrom"] = locus["chrom"]
    rows[0]["gene"] = "Cyp2c19"
    _write(spec / "haplotypes.csv", rows)
    second = dict(locus, start=str(int(locus["start"]) + 5), locus_index="1", vrs_id="", vrs_spec="")
    _write(spec / "resolution.csv", [*loci, second])
    out = tmp_path / "out"
    lines = _check(spec, out, strict)
    nulls = pl.read_parquet(out / "haplotypes.parquet").filter(pl.col("ref").is_null())
    assert set(nulls["rsid"]) == {locus["rsid"]}
    site = f"{locus['chrom']}:{locus['start']}"
    assert lines == [_expected(spec, rows[0]["gene"], "several hosting loci", {site: locus["rsid"]})]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("verdict", ["undecided", "same_event"])
def test_missing_bases_group_by_gene_and_spelling(tmp_path: Path, strict: bool, verdict: str) -> None:
    spec = shutil.copytree(_PAIRS, tmp_path / "spec")
    loci = _read(spec / "resolution.csv")
    (indel,) = [r for r in loci if r["rsid"] == "rs761191455"]
    indel["authored_event"] = verdict
    _write(spec / "resolution.csv", loci)
    rows = _read(spec / "haplotypes.csv")
    bare = {r["variant_key"]: r["rsid"] for r in loci if not r["ref"]}
    expected = set()
    for gene in {r["gene"] for r in rows}:
        sites = {f"{r['chrom']}:{r['start']}" for r in rows if r["gene"] == gene} & bare.keys()
        expected.add(_expected(spec, gene, "no base on the resolution row", {s: bare[s] for s in sites}))
    site = indel["judged_coordinate"]
    reason = (
        "spelling recorded as undecided" if verdict == "undecided" else "another spelling of the same event"
    )
    expected.add(_expected(spec, "NUDT15", reason, {site: indel["rsid"]}))
    out = tmp_path / "out"
    lines = _check(spec, out, strict)
    assert set(lines) == expected
    reverse_module(out, tmp_path / "reverse")
    assert _check(tmp_path / "reverse", tmp_path / "second", strict) == lines


def test_no_haplotype_needs_an_implied_base(tmp_path: Path) -> None:
    assert _check(_STARS, tmp_path / "filled", True) == []
    spec = shutil.copytree(_PAIRS, tmp_path / "spec")
    rows = _read(spec / "haplotypes.csv")
    _write(spec / "haplotypes.csv", [r for r in rows if r["haplotype_name"] == "*1"])
    assert _check(spec, tmp_path / "dense", True) == []
    assert pl.read_parquet(tmp_path / "dense" / "haplotypes.parquet")["ref"].null_count()


def test_fill_distinguishes_no_answer_no_host_and_a_conflict() -> None:
    """A missing base need not mean the selected resolution row lacked a ref."""
    (source,) = [r for r in _read(_STARS / "resolution.csv") if r["rsid"] == "rs12248560"]
    locus = ResolutionRow.model_validate({k: v for k, v in source.items() if v})
    assert locus.start is not None
    rows = [
        HaplotypeRow.model_validate(row)
        for row in _read(_STARS / "haplotypes.csv")
        if row["rsid"] == locus.rsid
    ]
    missing = resolve_positional_rows(rows, {})
    assert missing.ref_gaps == dict.fromkeys(range(len(rows)), "no usable resolution row")
    shifted = locus.model_copy(update={"start": locus.start + 5})
    conflict = resolve_positional_rows(rows, {locus.variant_key: [shifted]})
    assert conflict.ref_gaps == dict.fromkeys(range(len(rows)), "authored identity conflicts with resolution")
    # Neither copy of this site offers G. The other alleles have two hosts.
    unhosted = rows[0].model_copy(update={"allele": "G"})
    report = resolve_positional_rows([unhosted, *rows], {locus.variant_key: [locus, shifted]})
    assert report.ref_gaps == {
        0: "no hosting locus",
        **dict.fromkeys(range(1, len(rows) + 1), "several hosting loci"),
    }


def _pair_counts(spec: Path, out: Path) -> dict[str, tuple[int, int]]:
    """Read the emitted artifact independently. Each definition must list every bare site."""
    built = compile_module(spec, out)
    assert built.success, built.errors
    pairs = pl.read_parquet(out / "diplotypes.parquet").to_dicts()
    path = out / "haplotypes.parquet"
    definitions = pl.read_parquet(path).to_dicts() if path.exists() else []
    expected = {}
    for gene in {gene_key(p["gene"]) for p in pairs}:
        rows = [r for r in definitions if not r["gene"] or gene_key(r["gene"]) == gene]
        bare = set()
        listed: dict[str, set[tuple[str, int] | str]] = {}
        for row in rows:
            site = (
                (row["chrom"], row["start"])
                if row["chrom"] is not None and row["start"] is not None
                else row["rsid"].casefold()
            )
            if row["ref"] is None:
                bare.add(site)
            listed.setdefault(row["haplotype_name"].casefold(), set()).add(site)
        placeable = {name for name, sites in listed.items() if bare <= sites}
        distinct = {
            tuple(sorted((p["haplotype_a"].casefold(), p["haplotype_b"].casefold())))
            for p in pairs
            if gene_key(p["gene"]) == gene
        }
        reachable = {pair for pair in distinct if set(pair) <= placeable}
        expected[gene] = (len(distinct), len(reachable))
    manifest = read_manifest(out / "manifest.json")
    counts = manifest.compilation.diplotype_pairs
    assert counts is not None
    assert list(counts) == sorted(expected)
    assert {g: (c.total, c.placeable) for g, c in counts.items()} == expected
    assert reconstructed_projection(manifest)["compilation.diplotype_pairs"] == {
        gene: {"total": total, "placeable": placeable} for gene, (total, placeable) in expected.items()
    }
    return expected


@pytest.mark.parametrize("example", [_STARS, _PAIRS, _EXAMPLES / "cyp2c9_warfarin_grch37"])
def test_diplotype_pairs_from_the_artifact_alone(tmp_path: Path, example: Path) -> None:
    _pair_counts(example, tmp_path / "out")


def test_one_missing_site_strands_only_pairs_that_need_it(tmp_path: Path) -> None:
    spec = shutil.copytree(_STARS, tmp_path / "spec")
    loci = _read(spec / "resolution.csv")
    (site,) = [r for r in loci if r["rsid"] == "rs12769205"]
    site.update(ref="", vrs_id="", vrs_spec="")
    _write(spec / "resolution.csv", loci)
    out = tmp_path / "out"
    counts = _pair_counts(spec, out)
    assert _CODE in read_manifest(out / "manifest.json").compilation.warnings_summary
    ((total, placeable),) = counts.values()
    assert 0 < placeable < total
    assert _pair_counts(_STARS, tmp_path / "filled") == dict.fromkeys(counts, (total, total))
    reverse_module(out, tmp_path / "reverse")
    assert "diplotype_pairs" not in (tmp_path / "reverse" / "module_spec.yaml").read_text()
    assert _pair_counts(tmp_path / "reverse", tmp_path / "second") == counts


def test_diplotypes_without_definitions_are_unplaceable(tmp_path: Path) -> None:
    spec = shutil.copytree(_PAIRS, tmp_path / "spec")
    (spec / "haplotypes.csv").unlink()
    counts = _pair_counts(spec, tmp_path / "out")
    assert all(total and not placeable for total, placeable in counts.values())


def test_no_diplotypes_omits_the_manifest_field(tmp_path: Path) -> None:
    out = tmp_path / "out"
    built = compile_module(_EXAMPLES / "hfe_hemochromatosis", out)
    assert built.success, built.errors
    path = out / "manifest.json"
    assert "diplotype_pairs" not in json.loads(path.read_text())["compilation"]
    manifest = read_manifest(path)
    assert manifest.compilation.diplotype_pairs is None
    assert reconstructed_projection(manifest)["compilation.diplotype_pairs"] is None


def test_unfilled_rsid_sites_and_unstated_gene(tmp_path: Path) -> None:
    source = _EXAMPLES / "hfe_compound_het"
    spec = tmp_path / "spec"
    spec.mkdir()
    shutil.copy(source / "module_spec.yaml", spec)
    pairs = _read(source / "diplotypes.csv")
    pairs[0]["gene"] = pairs[0]["gene"].lower()
    pairs[0]["haplotype_a"] = pairs[0]["haplotype_a"].lower()
    _write(spec / "diplotypes.csv", pairs)
    rows = [
        r for r in _read(source / "haplotypes.csv") if r["allele"] != r["ref"] or r["haplotype_name"] == "wt"
    ]
    for row in rows:
        row.update(chrom="", start="", ref="", gene="")
    _write(spec / "haplotypes.csv", rows)
    ((total, placeable),) = _pair_counts(spec, tmp_path / "out").values()
    assert 0 < placeable < total


@pytest.mark.parametrize("total, placeable", [(-1, 0), (1, -1), (1, 2)])
def test_diplotype_counts_require_a_subset(total: int, placeable: int) -> None:
    with pytest.raises(ValueError, match="diplotype_pairs"):
        Compilation.model_validate({"diplotype_pairs": {"hfe": {"total": total, "placeable": placeable}}})


@pytest.mark.parametrize("defect", ["parse", "symbolic", "coordinate", "duplicate", "withdrawn"])
def test_refused_definition_does_not_count(tmp_path: Path, defect: str) -> None:
    spec = shutil.copytree(_PAIRS, tmp_path / "spec")
    table = spec / "haplotypes.csv"
    rows = _read(table)
    (single,) = [r for r in rows if r["gene"] == "TPMT" and r["haplotype_name"] == "*2"]
    if defect == "duplicate":
        # A gene-less duplicate of NUDT15's *3 would add a name to TPMT too.
        refused = dict(next(r for r in rows if r["haplotype_name"] == "*3"), gene="")
    else:
        rows.remove(single)
        refused = dict(single)
        if defect == "coordinate":
            refused["chrom"] = "MT"
        elif defect == "parse":
            refused["allele"] = ""
        elif defect == "symbolic":
            refused["allele"] = "<DEL>"
    _write(table, rows)
    clean = validate_spec(spec)
    assert clean.valid, clean.errors
    expected = [w for w in clean.warnings if _PHRASE in w]
    assert any("TPMT" in line for line in expected)
    if defect == "withdrawn":
        loci = _read(spec / "resolution.csv")
        locus = next(r for r in loci if r["rsid"] == refused["rsid"])
        locus.update(
            rsid_status="withdrawn", chrom="", start="", ref="", alts="", vrs_id="", status="not_found"
        )
        _write(spec / "resolution.csv", loci)
    _write(table, [*rows, refused])
    checked = validate_spec(spec)
    reason = "WITHDRAWN" if defect == "withdrawn" else "haplotypes.csv"
    assert not checked.valid and any(reason in e for e in checked.errors), checked.errors
    assert [w for w in checked.warnings if _PHRASE in w] == expected


@pytest.mark.parametrize("route", ["absent", "disabled", "cross_build", "header_only"])
@pytest.mark.parametrize("strict", [False, True])
def test_no_fill_warns_once_across_genes(tmp_path: Path, route: str, strict: bool) -> None:
    example = _EXAMPLES / "cyp2c9_warfarin_grch37" if route == "cross_build" else _PAIRS
    spec = shutil.copytree(example, tmp_path / "spec")
    rows = _read(spec / "haplotypes.csv")
    if route == "absent":
        (spec / "resolution.csv").unlink()

    if route == "header_only":
        resolution = spec / "resolution.csv"
        resolution.write_text(resolution.read_text().splitlines(keepends=True)[0])

    resolve = route != "disabled"
    checked = validate_spec(spec, strict=strict, resolve_with_ensembl=resolve)
    built = compile_module(spec, tmp_path / "out", strict=strict, resolve_with_ensembl=resolve)
    assert checked.valid, checked.errors
    assert built.success and built.manifest is not None, built.errors
    sites = []
    for gene in sorted({r["gene"] for r in rows}):
        definitions = [r for r in rows if r["gene"] == gene]
        names = {r["haplotype_name"] for r in definitions}
        for site in sorted({f"{r['chrom']}:{r['start']}" for r in definitions}):
            at_site = [r for r in definitions if f"{r['chrom']}:{r['start']}" == site]
            missing = names - {r["haplotype_name"] for r in at_site}
            if missing:
                label = f"{site} {at_site[0]['rsid']}".rstrip()
                sites.append(f"{gene}: {label} ({len(missing)} of {len(names)})")
    for result in (checked, built, built.manifest.compilation):
        assert result.warnings_summary.get(_CODE) == 1
        (line,) = [w for w in result.warnings if _PHRASE in w]
        reason = "resolution.csv was read and holds no rows" if route == "header_only" else "no fill ran"
        assert f"{len(sites)} site(s) with null ref ({reason})" in line
        extra = f" (+{len(sites) - 3} more)" if len(sites) > 3 else ""
        assert line.endswith("; ".join(sites[:3]) + extra)
        assert "no usable resolution row" not in line
    if route == "cross_build":
        assert "resolution_skipped_cross_build" in checked.warnings_summary


def test_withdrawn_definition_shared_with_snp_core(tmp_path: Path) -> None:
    spec = shutil.copytree(_PAIRS, tmp_path / "spec")
    rows = _read(spec / "haplotypes.csv")
    (star,) = [r for r in rows if r["gene"] == "TPMT" and r["haplotype_name"] == "*2"]
    key = star["rsid"]
    loci = _read(spec / "resolution.csv")
    locus = next(r for r in loci if r["rsid"] == key)
    (spec / "variants.csv").write_text(
        f"rsid,genotype,state,conclusion\n{key},{locus['ref']}/{star['allele']},risk,TPMT\n"
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{key},30447069\n")
    locus.update(rsid_status="withdrawn", chrom="", start="", ref="", alts="", vrs_id="", status="not_found")
    _write(spec / "resolution.csv", loci)
    accepted = [r for r in rows if r["gene"] == star["gene"] and r["rsid"] != key]
    names = {r["haplotype_name"] for r in accepted}
    bare = {r["variant_key"]: r["rsid"] for r in loci if not r["ref"]}
    sites = {f"{r['chrom']}:{r['start']}" for r in accepted} & bare.keys()
    assert sites
    for result in (validate_spec(spec), compile_module(spec, tmp_path / "out")):
        assert len([e for e in result.errors if "WITHDRAWN" in e and key in e]) == 1, result.errors
        (line,) = [w for w in result.warnings if _PHRASE in w and star["gene"] in w]
        assert key not in line
        assert f"{len(sites)} site(s) with null ref (no base on the resolution row)" in line
        for site in sorted(sites)[:3]:
            listed = {r["haplotype_name"] for r in accepted if f"{r['chrom']}:{r['start']}" == site}
            assert f"{site} {bare[site]} ({len(names - listed)} of {len(names)})" in line
