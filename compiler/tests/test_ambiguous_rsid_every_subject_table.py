"""Ambiguous resolution on the authored keys of the whole subject roster."""

import csv
from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.compiler.subjects import RESOLUTION_SUBJECT_KEYS
from just_dna_format.base import derive_variant_key

_SURF1 = Path(__file__).parent / "fixtures/s182/resolution.csv"
_TABLES = {
    "haplotypes.csv": "rsid,gene,haplotype_name,allele\n{rsid},SURF1,*2,{alts}\n",
    "haplotype_open_positions.csv": 'rsid,gene,haplotype_name,allowed\n{rsid},SURF1,*2,"{ref},{alts}"\n',
    "pharm_variants.csv": "rsid,gene,drug,conclusion\n{rsid},SURF1,simvastatin,c\n",
    "model_terms.csv": "rsid,model,effect_allele,coefficient\n{rsid},score,{alts},1\n",
    "heteroplasmy.csv": "rsid,gene,reference_sequence,measure_min,measure_max,conclusion\n{rsid},SURF1,NC_012920.1,0,1,c\n",
    "studies.csv": "chrom,start,ref,pmid,proxy_rsid\n{chrom},{start},{ref},29165669,{rsid}\n",
    "variants.csv": "rsid,genotype,state,conclusion\n{rsid},{ref}/{alts},risk,c\n",
}


def _spec(root: Path, tables: list[str], *, positional: bool = False, withdrawn: bool = False) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: surf1\n  title: SURF1\n  description: d\n  report_title: SURF1\n"
    )
    with _SURF1.open(newline="") as stream:
        [row] = csv.DictReader(stream)
    row["variant_key"] = (
        derive_variant_key(None, row["chrom"], int(row["start"]), row["ref"]) if positional else row["rsid"]
    )
    if withdrawn:
        row["rsid_status"] = "withdrawn"
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    for table in tables:
        template = _TABLES[table]
        if positional:
            template = template.replace("rsid,", "chrom,start,ref,").replace(
                "{rsid},", "{chrom},{start},{ref},"
            )
        (spec / table).write_text(template.format(**row))
    if "model_terms.csv" in tables:
        (spec / "meta.csv").write_text("members,link\nmodel_terms[model=score],identity\n")
    if "studies.csv" in tables and "variants.csv" not in tables:
        (spec / "variants.csv").write_text(
            "chrom,start,ref,alts,genotype,state,conclusion\n{chrom},{start},{ref},{alts},{ref}/{alts},risk,c\n".format(
                **row
            )
        )
    if "variants.csv" in tables and "studies.csv" not in tables:
        (spec / "studies.csv").write_text("rsid,pmid\n{rsid},29165669\n".format(**row))
    return spec


def test_fixture_exercises_registry() -> None:
    assert set(_TABLES) == set(RESOLUTION_SUBJECT_KEYS)


@pytest.mark.parametrize("table", _TABLES)
@pytest.mark.parametrize("strict", [False, True])
def test_every_table(tmp_path: Path, table: str, strict: bool) -> None:
    spec = _spec(tmp_path, [table])
    checked = validate_spec(spec, strict=strict)
    first = compile_module(spec, tmp_path / "first", strict=strict)
    assert checked.warnings == first.warnings
    assert checked.errors == first.errors
    assert checked.valid == first.success == (table != "variants.csv" or not strict), first.errors
    if not first.success:
        assert "rsid_ambiguous" not in first.warnings_summary
        assert any("marks this rsid ambiguous" in error for error in first.errors)
        return
    [warning] = [w for w in first.warnings if "resolved as AMBIGUOUS" in w]
    assert first.warnings_summary["rsid_ambiguous"] == 1
    assert warning in first.manifest.compilation.warnings
    if table != "variants.csv":
        with (spec / table).open(newline="") as stream:
            count = len(list(csv.DictReader(stream)))
        assert warning.endswith(f"Cited by {count} row(s) in {table}; strict refuses this from 1.0.")
    second = compile_module(
        reverse_module(tmp_path / "first", tmp_path / "reverse"), tmp_path / "second", strict=strict
    )
    assert second.success and warning in second.warnings


@pytest.mark.parametrize("strict", [False, True])
def test_positional_acceptance(tmp_path: Path, strict: bool) -> None:
    spec = _spec(tmp_path, ["haplotypes.csv"], positional=True)
    checked = validate_spec(spec, strict=strict)
    built = compile_module(spec, tmp_path / "out", strict=strict)
    assert checked.valid and built.success, built.errors
    [warning] = [w for w in checked.warnings if "dbSNP's unmerged duplicate rsID" in w]
    assert "haplotypes.csv" in warning and warning in built.warnings
    with _SURF1.open(newline="") as stream:
        [locus] = csv.DictReader(stream)
    assert f"({locus['alts']}), label {locus['rsid']}" in warning
    assert built.warnings_summary["rsid_ambiguous_one_variant"] == 1
    second = compile_module(
        reverse_module(tmp_path / "out", tmp_path / "reverse"), tmp_path / "second", strict=strict
    )
    assert second.success and warning in second.warnings


@pytest.mark.parametrize("with_variant", [True, False])
def test_shared_subject(tmp_path: Path, with_variant: bool) -> None:
    tables = ["pharm_variants.csv", "haplotypes.csv"]
    if with_variant:
        tables.append("variants.csv")
    spec = _spec(tmp_path, tables, withdrawn=True)
    with (spec / "haplotypes.csv").open("a") as stream:
        with _SURF1.open() as fixture:
            [row] = csv.DictReader(fixture)
        stream.write("{rsid},SURF1,*3,{alts}\n".format(**row))
    built = compile_module(spec, tmp_path / "out")
    assert built.success, built.errors
    [warning] = [w for w in built.warnings if "resolved as AMBIGUOUS" in w]
    assert any("dbSNP retracted" in w for w in built.warnings)
    if with_variant:
        assert "from 1.0" not in warning
    else:
        count = sum(len((spec / name).read_text().splitlines()) - 1 for name in tables)
        second = compile_module(reverse_module(tmp_path / "out", tmp_path / "reverse"), tmp_path / "second")
        assert second.success and warning in second.warnings
        assert f"{count} row(s) in {', '.join(sorted(tables))}" in warning


@pytest.mark.parametrize("resolve", [False, True])
def test_check_off(tmp_path: Path, resolve: bool) -> None:
    spec = _spec(tmp_path, ["pharm_variants.csv"])
    if resolve:
        with (spec / "module_spec.yaml").open("a") as stream:
            stream.write("genome_build: GRCh37\n")
    for report in (
        validate_spec(spec, resolve_with_ensembl=resolve),
        compile_module(spec, tmp_path / "out", resolve_with_ensembl=resolve),
    ):
        assert "rsid_ambiguous" not in report.warnings_summary
