"""RM596 — an explicit reference base and an omitted site agree after positional resolution."""

from pathlib import Path

import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec

_PHASE = "diplotype_phase_ambiguous"


def _cyp2c9(spec: Path, *, authored: bool = False, injected: bool = True) -> None:
    """The two sites that distinguish *10 from *12 in the CYP2C9 probe. *71 carries both."""
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: cyp2c9\n  title: CYP2C9\n"
        "  description: CYP2C9 phase ambiguity\n  report_title: CYP2C9\n"
        # Both keys stated (RM652): reverse writes the build back, so an unstated one would warn on
        # lap 1 only and the lap comparison below would be about the yaml, not the phase finding.
        "genome_build: GRCh38\nspecies: 9606\n",
        encoding="utf-8",
    )
    haplotypes = ["haplotype_name,rsid,chrom,start,allele,gene,ref"]
    resolution = ["variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status"]
    for name, rsid, start, ref, alt in (
        ("*10", "rs9332130", 94949280, "A", "G"),
        ("*12", "rs9332239", 94989020, "C", "T"),
    ):
        for haplotype, allele in (("*1", ref), (name, alt), ("*71", alt)):
            haplotypes.append(f"{haplotype},{rsid},10,{start},{allele},CYP2C9,{ref if authored else ''}")
        resolution.append(f"{rsid},{rsid},10,{start},{ref},{alt},GRCh38,0,manual,resolved")
    (spec / "haplotypes.csv").write_text("\n".join(haplotypes) + "\n", encoding="utf-8")
    (spec / "diplotypes.csv").write_text(
        "gene,haplotype_a,haplotype_b,conclusion\nCYP2C9,*1,*71,in cis\nCYP2C9,*10,*12,in trans\n",
        encoding="utf-8",
    )
    if injected:
        (spec / "resolution.csv").write_text("\n".join(resolution) + "\n", encoding="utf-8")


def _phase(warnings: list[str]) -> list[str]:
    return [w for w in warnings if "indistinguishable without phase" in w]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("source", ["filled", "absent", "authored", "disabled"])
def test_phase_uses_only_known_references(tmp_path: Path, source: str, strict: bool) -> None:
    spec = tmp_path / "spec"
    _cyp2c9(spec, authored=source == "authored", injected=source in {"filled", "disabled"})
    resolve = source != "disabled"
    checked = validate_spec(spec, strict=strict, resolve_with_ensembl=resolve)
    built = compile_module(spec, tmp_path / "out", strict=strict, resolve_with_ensembl=resolve)
    assert checked.valid, checked.errors
    assert built.success and built.manifest is not None, built.errors
    published = built.manifest.compilation
    phase = _phase(checked.warnings)
    assert phase == _phase(built.warnings) == _phase(published.warnings)
    for result in (checked, built, published):
        assert result.warnings_summary.get(_PHASE, 0) == len(phase)
    if source in {"absent", "disabled"}:
        assert phase == []
    else:
        (warning,) = phase
        assert "*1/*71" in warning and "*10/*12" in warning


def test_filled_phase_warning_survives_reverse(tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    _cyp2c9(spec)
    first = compile_module(spec, tmp_path / "first")
    assert first.success, first.errors
    reverse_module(tmp_path / "first", tmp_path / "reverse")
    second = compile_module(tmp_path / "reverse", tmp_path / "second")
    assert second.success, second.errors
    assert set(first.warnings) == set(second.warnings)
    assert _phase(first.warnings)


def test_resolved_cyp2c19_stays_quiet(tmp_path: Path) -> None:
    """The empty phase set pinned by test_the_other_pgx_examples_stay_quiet with resolution off."""
    spec = Path(__file__).resolve().parents[2] / "reference_examples" / "cyp2c19_star_alleles"
    built = compile_module(spec, tmp_path / "out")
    assert built.success, built.errors
    assert set(_phase(built.warnings)) == set()
    assert _PHASE not in built.warnings_summary


def test_only_the_final_collision_count_is_published(tmp_path: Path) -> None:
    """The extra pair of rows collides even before the fill. Only the final count may travel."""
    spec = tmp_path / "spec"
    _cyp2c9(spec)
    with (spec / "haplotypes.csv").open("a", encoding="utf-8") as haplotypes:
        haplotypes.write(
            "*2,rs1799853,10,94942290,T,CYP2C9,C\n"
            "*2+*10,rs1799853,10,94942290,T,CYP2C9,C\n"
            "*2+*10,rs9332130,10,94949280,G,CYP2C9,A\n"
        )
    with (spec / "diplotypes.csv").open("a", encoding="utf-8") as diplotypes:
        diplotypes.write("CYP2C9,*2,*71,together\nCYP2C9,*2+*10,*12,apart\n")
    checked = validate_spec(spec)
    built = compile_module(spec, tmp_path / "out")
    assert checked.valid, checked.errors
    assert built.success and built.manifest is not None, built.errors
    (warning,) = _phase(built.manifest.compilation.warnings)
    assert _phase(checked.warnings) == _phase(built.warnings) == [warning]
    groups = {"*1/*71, *10/*12", "*12/*2+*10, *2/*71"}
    assert f"{len(groups)} group(s)" in warning
    assert all(group in warning for group in groups)


def test_one_missing_reference_still_hides_the_collision(tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    _cyp2c9(spec)
    table = spec / "resolution.csv"
    header, first, _second = table.read_text(encoding="utf-8").splitlines()
    table.write_text(f"{header}\n{first}\n", encoding="utf-8")
    checked = validate_spec(spec)
    built = compile_module(spec, tmp_path / "out")
    assert checked.valid, checked.errors
    assert built.success, built.errors
    assert _phase(checked.warnings) == _phase(built.warnings) == []


def test_a_partly_read_resolution_table_withholds_the_count(tmp_path: Path) -> None:
    spec = tmp_path / "spec"
    _cyp2c9(spec, authored=True)
    with (spec / "resolution.csv").open("a", encoding="utf-8") as table:
        table.write("invalid\n")
    checked = validate_spec(spec)
    assert any(error.startswith("resolution.csv") for error in checked.errors)
    assert _phase(checked.warnings) == []
