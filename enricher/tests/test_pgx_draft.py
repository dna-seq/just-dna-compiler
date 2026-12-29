"""The CPIC drafting provider (`just_dna_enricher.pgx_draft`, 0.5).

Payloads are trimmed from the real CPIC PostgREST responses, including the shapes that do not map onto
this format — an IUPAC ambiguity code where a nucleotide is expected, and an activity score written as an
inequality — because coercing either of them is the mistake the provider exists to not make. The third
such shape (CYP2D6's `DELTCT` / `AAAGGGGCG(2)` notations, which are *not* ambiguity codes) is exercised
against its classifier with the real values rather than invented into a CYP2C19 fixture. Nothing here
opens a socket.
"""

from pathlib import Path

import httpx
import pytest
from just_dna_compiler.compiler import _load_csv_rows, compile_module, reverse_module, validate_spec
from just_dna_enricher import cpic_notation, pgx_draft
from just_dna_enricher.cli import app
from just_dna_enricher.cpic import (
    CpicClient,
    CpicDefiningVariant,
    CpicDiplotype,
    CpicError,
    CpicRecommendation,
    CpicSnapshotClient,
    map_classification,
    normalize_chrom,
)
from just_dna_enricher.licensing import (
    CLINPGX_TERMS,
    PHARMVAR_TERMS,
    LicenseRefusal,
    SourceTerms,
    read_sources_file,
    write_sources_csv,
)
from just_dna_enricher.pgx_draft import (
    _gene_names,
    _haplotype_rows,
    _open_position_rows,
    _pair_or_reason,
    _recommendation_rows,
    draft_gene,
)
from just_dna_enricher.sequences import verify_reference_alleles
from just_dna_format.base import derive_variant_key
from just_dna_format.pgx import (
    AlleleFunctionRow,
    DiplotypeRow,
    HaplotypeOpenPositionRow,
    HaplotypeRow,
    hla_allele_refusal,
)
from just_dna_format.resolution import ResolutionRow
from typer.testing import CliRunner

from enricher.tests.test_gated_snapshots import _cpic_snapshot
from enricher.tests.test_reference_check import _FakeProxy

_YAML = (
    'schema_version: "1.0"\n'
    "module:\n  name: cyp2c19\n  title: T\n  report_title: T\n  description: d\n"
    "genome_build: GRCh38\n"
)

_ALLELES = [
    {
        "genesymbol": "CYP2C19",
        "name": "*1",
        "activityvalue": "1.0",
        "clinicalfunctionalstatus": "Normal function",
    },
    {
        "genesymbol": "CYP2C19",
        "name": "*2",
        "activityvalue": "0.0",
        "clinicalfunctionalstatus": "No function",
    },
    {
        "genesymbol": "CYP2C19",
        "name": "*17",
        "activityvalue": None,
        "clinicalfunctionalstatus": "Increased function",
    },
]
_DIPLOTYPES = [
    {
        "genesymbol": "CYP2C19",
        "diplotype": "*1/*1",
        "generesult": "Normal Metabolizer",
        "totalactivityscore": "2.0",
    },
    {
        "genesymbol": "CYP2C19",
        "diplotype": "*1/*2",
        "generesult": "Intermediate Metabolizer",
        "totalactivityscore": "1.0",
    },
    # The inequality shape: a bound, not a number.
    {
        "genesymbol": "CYP2C19",
        "diplotype": "*17/*17",
        "generesult": "Ultrarapid Metabolizer",
        "totalactivityscore": "≥3.0",
    },
]
_DEFINITIONS = [
    {"id": 1, "name": "*2", "genesymbol": "CYP2C19"},
    {"id": 2, "name": "*17", "genesymbol": "CYP2C19"},
]
_LOCATIONS = [
    {
        "alleledefinitionid": 1,
        "variantallele": "A",
        "sequence_location": {"genesymbol": "CYP2C19", "dbsnpid": "rs4244285", "position": 94781859},
    },
    # The IUPAC shape: `R` is "A or G", not a definite nucleotide.
    {
        "alleledefinitionid": 1,
        "variantallele": "R",
        "sequence_location": {"genesymbol": "CYP2C19", "dbsnpid": "rs58973490", "position": 94781999},
    },
    {
        "alleledefinitionid": 2,
        "variantallele": "T",
        "sequence_location": {"genesymbol": "CYP2C19", "dbsnpid": "rs12248560", "position": 94761900},
    },
]


# CPIC's `gene` table — where the chromosome actually lives. `sequence_location` has none, which is
# what an earlier probe saw and concluded CPIC publishes none at all; `gene.chr` does, and joining it
# on the symbol the location row already carries is what makes a coordinate-only defining variant
# draftable instead of skipped.
_GENES = [{"symbol": "CYP2C19", "chr": "chr10"}]


def _dispatch(request: httpx.Request) -> httpx.Response:
    """The four tables a gene draft reads. Split out of `_client` so a test can override one route."""
    path = request.url.path
    if path.endswith("/gene"):
        return httpx.Response(200, json=_GENES)
    if path.endswith("/allele"):
        return httpx.Response(200, json=_ALLELES)
    if path.endswith("/diplotype"):
        return httpx.Response(200, json=_DIPLOTYPES)
    if path.endswith("/allele_definition"):
        return httpx.Response(200, json=_DEFINITIONS)
    if path.endswith("/allele_location_value"):
        return httpx.Response(200, json=_LOCATIONS)
    return httpx.Response(404, json=[])


def _client() -> CpicClient:
    return CpicClient(client=httpx.Client(transport=httpx.MockTransport(_dispatch)))


def _spec(tmp_path: Path) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir(parents=True, exist_ok=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    return spec


def _rows(spec: Path, csv_name: str, model):
    rows, errors, _ = _load_csv_rows(spec / csv_name, model, csv_name)
    assert not errors, errors
    return rows


def _site_client(gene: str, sites: dict[str, dict[int, str]], *, chrom: str = "10") -> CpicClient:
    definitions = [{"genesymbol": gene, "id": i, "name": name} for i, name in enumerate(sites)]
    locations = [
        {
            "alleledefinitionid": i,
            "variantallele": value,
            "sequence_location": {
                "genesymbol": gene,
                "dbsnpid": "rs1799853" if pos == 94942290 else None,
                "position": pos,
            },
        }
        for i, values in enumerate(sites.values())
        for pos, value in values.items()
    ]
    tables = {
        "gene": [{"symbol": gene, "chr": f"chr{chrom}"}],
        "allele": definitions,
        "diplotype": [],
        "allele_definition": definitions,
        "allele_location_value": locations,
    }

    def dispatch(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=tables[request.url.path.split("/")[-1]])

    return CpicClient(client=httpx.Client(transport=httpx.MockTransport(dispatch)))


@pytest.mark.parametrize("requested", [[], ["*17"], ["*1"]], ids=["all", "star17", "star1"])
def test_cpic_cyp2c19_reference_comes_from_star38(tmp_path: Path, requested: list[str]) -> None:
    # Three sites from cpic_snapshot_b0ffd4c6f010. Only *38 states the third site.
    sites = {
        "*1": {94842866: "G"},
        "*17": {94761900: "T", 94842866: "G"},
        "*38": {94842866: "A", 94761900: "C", 94762715: "T"},
    }
    spec = _spec(tmp_path)
    draft_gene(
        spec,
        "CYP2C19",
        alleles=requested,
        declared_use="non_commercial",
        client=_site_client("CYP2C19", sites),
        offline=True,
    )
    rows = _rows(spec, "haplotypes.csv", HaplotypeRow)
    assert {(r.haplotype_name, r.start, r.ref) for r in rows} == {
        (name, pos, sites["*38"][pos])
        for name, values in sites.items()
        if not requested or name in {*requested, "*38"}
        for pos in values
    }
    assert all(r.ref != sites["*1"][94842866] for r in rows)
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == (
        {*requested, "*38"} if requested else set(sites)
    )


def test_cpic_tied_reference_warns_once() -> None:
    variants = [
        _variant(gene="ABCG2", allele="*1", rsid="rs2231142", variant_allele="G"),
        _variant(gene="ABCG2", allele="*2", rsid="rs2231142", variant_allele="T"),
    ]
    rows, warnings = _haplotype_rows(variants)
    assert {row.allele: row.ref for row in rows} == {"G": None, "T": None}
    assert warnings == ["ABCG2: multiple CPIC alleles state a value at every site. Left `ref` empty."]


@pytest.mark.parametrize("second_value", ["C", None])
def test_cpic_incomplete_reference_warns_once(second_value: str | None) -> None:
    variants = [
        _variant(allele="*1", rsid="rs1799853", variant_allele="C"),
        _variant(allele="*3", rsid="rs1057910", variant_allele=second_value),
    ]
    rows, warnings = _haplotype_rows(variants)
    assert {row.rsid: row.ref for row in rows} == {v.rsid: None for v in variants if v.variant_allele}
    assert warnings == ["CYP2C9: no CPIC allele states a value at every site. Left `ref` empty."]


def test_cpic_g6pd_reference_can_supply_bases_even_when_filtered_out() -> None:
    reference = [
        _variant(gene="G6PD", allele="B (reference)", rsid="rs1050828", variant_allele="C"),
        _variant(gene="G6PD", allele="B (reference)", rsid="rs1050829", variant_allele="T"),
    ]
    variant = _variant(gene="G6PD", allele="*2", rsid="rs1050828", variant_allele="T")
    [row], warnings = _haplotype_rows([variant], whole_gene=[variant, *reference])
    assert row.ref == reference[0].variant_allele
    assert not warnings


@pytest.mark.parametrize("offline", [False, True])
def test_cpic_reference_bases_survive_drafting_and_reverse(tmp_path: Path, offline: bool) -> None:
    # A CYP2C9-shaped payload, with the reference last so row order cannot supply the answer.
    sites = {
        "*10": {94938719: "G", 94942290: "T"},
        "*12": {94942290: "T", 94942291: "C"},
        "*71": {94942292: "G", 94942293: "C", 94942294: "INSCT"},
        "*1": {
            94938719: "T",
            94942290: "C",
            94942291: "A",
            94942292: "TTGG",
            94942293: "AA",
            94942294: "DELTC",
        },
    }
    spec = _spec(tmp_path)
    client = _site_client("CYP2C9", sites)
    # The recorded T at 94938719 is independent of the CPIC payload. No window covers the delins.
    proxy = _FakeProxy(window="T", first_pos=94938719)
    draft_gene(spec, "CYP2C9", declared_use="non_commercial", client=client, offline=offline, sequences=proxy)
    rows = _rows(spec, "haplotypes.csv", HaplotypeRow)
    expected = {pos: base for pos, base in sites["*1"].items() if len(base) == 1}
    assert {(r.haplotype_name, r.start, r.allele, r.ref) for r in rows} == {
        (name, pos, value, expected.get(pos))
        for name, values in sites.items()
        for pos, value in values.items()
        if not value.startswith(("DEL", "INS"))
    }
    assert {r.variant_key for r in rows} == {
        derive_variant_key(r.rsid, r.chrom, r.start, expected.get(r.start)) for r in rows
    }
    before = (spec / "haplotypes.csv").read_bytes()
    lap = draft_gene(
        spec, "CYP2C9", declared_use="non_commercial", client=client, offline=offline, sequences=proxy
    )
    assert lap.added == 0 and (spec / "haplotypes.csv").read_bytes() == before

    first = compile_module(spec, tmp_path / "first")
    assert first.success, first.errors
    reverse_module(tmp_path / "first", tmp_path / "reverse")
    second = compile_module(tmp_path / "reverse", tmp_path / "second")
    assert second.success, second.errors
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    assert first.manifest.content_signature == second.manifest.content_signature

    site = next(r for r in rows if r.start == 94938719 and r.haplotype_name == "*10")
    claim = ResolutionRow(variant_key=site.variant_key, chrom=site.chrom, start=site.start, ref=site.ref)
    assert verify_reference_alleles([claim], sequences=proxy).subjects == 1
    altered = claim.model_copy(update={"ref": site.allele})
    [finding] = verify_reference_alleles([altered], sequences=proxy).mismatches
    assert (finding.variant_key, finding.claimed, finding.actual) == (site.variant_key, site.allele, site.ref)

    # Widen a legacy module. Its coordinate key lacks the base, so matching only the new
    # key would append the old defining variant a second time.
    table = spec / "haplotypes.csv"
    table.write_text("haplotype_name,chrom,start,allele,gene\n*10,10,94938719,G,CYP2C9\n")
    draft_gene(spec, "CYP2C9", declared_use="non_commercial", client=client, offline=offline, sequences=proxy)
    widened = _rows(spec, "haplotypes.csv", HaplotypeRow)
    assert [(r.haplotype_name, r.ref) for r in widened if r.start == site.start] == [
        ("*10", None),
        ("*1", site.ref),
    ]


def test_cpic_sites_without_a_position_do_not_share_a_reference() -> None:
    reference = _variant(allele="*1", rsid="rs1799853", variant_allele="C")
    second = _variant(allele="*1", rsid="rs1057910", variant_allele="AA")
    variants = [_variant(rsid="rs1799853"), _variant(allele="*3", rsid="rs1057910")]
    rows, _ = _haplotype_rows(variants, whole_gene=[reference, second, *variants])
    assert {r.rsid: r.ref for r in rows} == {reference.rsid: reference.variant_allele, "rs1057910": None}


def test_cpic_reference_is_site_specific_before_the_allele_filter() -> None:
    variant = CpicDefiningVariant("DPYD", "c.1003G>T (*11)", None, "1", 1003, "T")
    reference = CpicDefiningVariant("DPYD", "Reference", None, "1", 1003, "G")
    other = CpicDefiningVariant("DPYD", "Reference", None, "1", 1003, "A")
    second = CpicDefiningVariant("DPYD", "Reference", None, "1", 1004, "C")
    [row], _ = _haplotype_rows([variant], whole_gene=[variant, reference, second])
    assert row.ref == reference.variant_allele
    [row], _ = _haplotype_rows([variant], whole_gene=[variant, reference, second, other])
    assert row.ref is None


def test_drafting_a_gene_produces_a_module_that_validates(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    assert result.added > 0
    assert validate_spec(spec).valid, validate_spec(spec).errors

    functions = {r.allele: r.function_status for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)}
    assert functions == {"*1": "normal_function", "*2": "no_function", "*17": "increased_function"}

    diplotypes = {
        (r.haplotype_a, r.haplotype_b): r.phenotype for r in _rows(spec, "diplotypes.csv", DiplotypeRow)
    }
    assert diplotypes[("*1", "*2")] == "Intermediate Metabolizer"


def test_cpic_coordinates_are_stored_one_based_without_conversion(tmp_path: Path) -> None:
    # CPIC, PharmVar and this pipeline's own resolution independently agree on rs4244285 →
    # chr10:94781859. The instinctive `-1` is an off-by-one.
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    by_rsid = {r.rsid: r for r in _rows(spec, "haplotypes.csv", HaplotypeRow)}
    assert by_rsid["rs4244285"].start == 94781859
    assert by_rsid["rs4244285"].haplotype_name == "*2"
    assert by_rsid["rs4244285"].allele == "A"


def test_an_iupac_ambiguity_code_becomes_an_open_position(tmp_path: Path) -> None:
    # `R` means "A or G". Expanding it to two rows would invent two defining variants where CPIC
    # recorded one statement, and writing `R` would break the nucleotide grammar. Since RM669 it is a row
    # of haplotype_open_positions.csv, decoded at transcription, and no longer reported as skipped.
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    assert not [w for w in result.warnings if "IUPAC" in w], result.warnings
    assert "rs58973490" not in {r.rsid for r in _rows(spec, "haplotypes.csv", HaplotypeRow)}
    [opened] = _rows(spec, "haplotype_open_positions.csv", HaplotypeOpenPositionRow)
    assert (opened.haplotype_name, opened.gene, opened.rsid, opened.allowed) == (
        "*2",
        "CYP2C19",
        "rs58973490",
        "A,G",
    )
    assert (opened.chrom, opened.start) == ("10", 94781999)


#: CYP2C19 `*2` as the cached CPIC snapshot defines it (2026-12-24): rs4244285 A plus three `R`, and `*38`, the
#: one allele stating every site, giving the reference bases (rs28399504 is one `*2` does not state).
_STAR2_SITES = {
    94762706: ("rs28399504", {"*38": "A"}),
    94781859: ("rs4244285", {"*2": "A", "*38": "G"}),
    94775367: ("rs12769205", {"*2": "R", "*38": "A"}),
    94775507: ("rs58973490", {"*2": "R", "*38": "G"}),
    94842866: ("rs3758581", {"*2": "R", "*38": "A"}),
}


def _star2_client() -> CpicClient:
    names = ["*2", "*38"]
    definitions = [{"genesymbol": "CYP2C19", "id": i, "name": name} for i, name in enumerate(names)]
    locations = [
        {
            "alleledefinitionid": names.index(name),
            "variantallele": value,
            "sequence_location": {"genesymbol": "CYP2C19", "dbsnpid": rsid, "position": position},
        }
        for position, (rsid, values) in _STAR2_SITES.items()
        for name, value in values.items()
    ]
    alleles = [
        {"genesymbol": "CYP2C19", "name": name, "activityvalue": None, "clinicalfunctionalstatus": status}
        for name, status in (("*2", "No function"), ("*38", "Normal function"))
    ]
    tables = {
        "gene": [{"symbol": "CYP2C19", "chr": "chr10"}],
        "allele": alleles,
        "diplotype": [],
        "allele_definition": definitions,
        "allele_location_value": locations,
    }

    def dispatch(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=tables[request.url.path.split("/")[-1]])

    return CpicClient(client=httpx.Client(transport=httpx.MockTransport(dispatch)))


def test_star2_is_open_at_three_positions_and_still_defined_by_rs4244285(tmp_path: Path) -> None:
    """PROPOSAL_0_14_PT2 § 5's test: the three `R` are open positions, and the defining row is untouched."""
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_star2_client(), offline=True)
    defining = [r for r in _rows(spec, "haplotypes.csv", HaplotypeRow) if r.haplotype_name == "*2"]
    assert [(r.rsid, r.allele) for r in defining] == [("rs4244285", "A")]
    opened = _rows(spec, "haplotype_open_positions.csv", HaplotypeOpenPositionRow)
    expected = {(rsid, values["*38"]) for rsid, values in _STAR2_SITES.values() if values.get("*2") == "R"}
    assert {(r.rsid, r.ref) for r in opened} == expected
    assert {(r.haplotype_name, r.gene, r.chrom, r.allowed) for r in opened} == {
        ("*2", "CYP2C19", "10", "A,G")
    }
    assert validate_spec(spec).valid


def test_a_second_draft_adds_no_open_position(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_star2_client(), offline=True)
    before = (spec / "haplotype_open_positions.csv").read_bytes()
    again = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_star2_client(), offline=True)
    [report] = [r for r in again.reports if r.csv_name == "haplotype_open_positions.csv"]
    assert report.added == [] and len(report.already_present) == 3
    assert (spec / "haplotype_open_positions.csv").read_bytes() == before


def test_the_allele_filter_reaches_the_open_positions(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    draft_gene(
        spec, "CYP2C19", alleles=["*38"], declared_use="non_commercial", client=_star2_client(), offline=True
    )
    assert not (spec / "haplotype_open_positions.csv").exists()


def test_an_open_position_a_haplotype_already_defines_is_withheld_not_appended(tmp_path: Path) -> None:
    """A module drafted before 0.14 (or curated) may define `*2` by a concrete base where CPIC writes `R`.

    Appending the open row beside it would make the compile refuse a module that compiled, so it is withheld
    and named, and the rest of the gene's open positions are still written."""
    spec = _spec(tmp_path)
    (spec / "haplotypes.csv").write_text(
        "haplotype_name,rsid,start,allele,gene\n*2,rs3758581,94842866,G,CYP2C19\n"
    )
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_star2_client(), offline=True)
    [warning] = [w for w in result.warnings if "open position(s) withheld" in w]
    assert "1 open position(s) withheld" in warning and "*2@rs3758581" in warning
    opened = _rows(spec, "haplotype_open_positions.csv", HaplotypeOpenPositionRow)
    assert {r.rsid for r in opened} == {"rs12769205", "rs58973490"}
    assert validate_spec(spec).valid


def test_a_coordinate_only_open_position_meets_an_rsid_only_definition_through_resolution(
    tmp_path: Path,
) -> None:
    """The compile fills the rsID-only defining row from `resolution.csv` before it checks, so the draft must
    too, or it appends an open row the compile then refuses (CPIC gives two of CYP2D6 `*4`'s none)."""
    spec = _spec(tmp_path)
    (spec / "haplotypes.csv").write_text("haplotype_name,rsid,allele,gene\n*2,rs3758581,G,CYP2C19\n")
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,source,status\n"
        'rs3758581,rs3758581,10,94842866,A,"C,G,T",GRCh38,cache,resolved\n'
    )
    names = ["*2", "*38"]
    sites = {94842866: {"*2": "R", "*38": "A"}, 94781859: {"*2": "A", "*38": "G"}}
    definitions = [{"genesymbol": "CYP2C19", "id": i, "name": name} for i, name in enumerate(names)]
    locations = [
        {
            "alleledefinitionid": names.index(name),
            "variantallele": value,
            "sequence_location": {"genesymbol": "CYP2C19", "dbsnpid": None, "position": position},
        }
        for position, values in sites.items()
        for name, value in values.items()
    ]
    tables = {
        "gene": [{"symbol": "CYP2C19", "chr": "chr10"}],
        "allele": [{"genesymbol": "CYP2C19", "name": n, "activityvalue": None} for n in names],
        "diplotype": [],
        "allele_definition": definitions,
        "allele_location_value": locations,
    }

    def dispatch(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=tables[request.url.path.split("/")[-1]])

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(dispatch)))
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=client, offline=True)
    [warning] = [w for w in result.warnings if "open position(s) withheld" in w]
    assert "*2@10:94842866" in warning
    assert not (spec / "haplotype_open_positions.csv").exists()
    assert "rs3758581,G" in (spec / "haplotypes.csv").read_text()  # loaded rows filled, the file untouched


def test_an_open_position_with_no_locus_is_reported_not_written() -> None:
    variants = [
        _variant(allele="*9", rsid=None, chrom=None, start=94942290, variant_allele="R", unusable="ambiguity")
    ]
    warnings: list[str] = []
    rows = _open_position_rows(
        variants,
        names=_gene_names("CYP2C9", ["*9"]),
        skipped={},
        values_at={},
        reference=None,
        warnings=warnings,
    )
    assert rows == []
    [warning] = warnings
    assert "1 open position(s) not drafted" in warning and "*9@94942290" in warning


def test_an_inequality_activity_score_is_reported_not_invented(tmp_path: Path) -> None:
    # `"≥3.0"` is a bound. Guessing an upper limit for it would put a number in the module that CPIC
    # never stated.
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    # Reported as a *bound*, and distinguished from CPIC's `n/a` — which means "not scored" and is an
    # absence, not an inequality. Both used to get the same (wrong) message, one line per row.
    bounds = [w for w in result.warnings if "≥3.0" in w]
    assert bounds, result.warnings
    assert "bound rather than a value" in bounds[0]
    assert "not scored" not in bounds[0]
    # …and the diplotype row itself still lands, since the phenotype is perfectly usable.
    pairs = {(r.haplotype_a, r.haplotype_b) for r in _rows(spec, "diplotypes.csv", DiplotypeRow)}
    assert ("*17", "*17") in pairs


def test_drafting_twice_is_idempotent(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    before = {p.name: p.read_text(encoding="utf-8") for p in spec.glob("*.csv")}

    again = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client())
    assert again.added == 0
    assert {p.name: p.read_text(encoding="utf-8") for p in spec.glob("*.csv")} == before


def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=_client(), dry_run=True)
    assert result.added > 0
    assert not list(spec.glob("*.csv"))


@pytest.mark.parametrize("use", ["commercial", "unstated"])
def test_curation_never_fetches_definitions_without_permission(tmp_path: Path, use: str) -> None:
    fetched: set[str] = set()

    def handler(request: httpx.Request) -> httpx.Response:
        fetched.add(request.url.path.split("/")[-1])
        return _dispatch(request)

    spec = _spec(tmp_path)
    result = draft_gene(
        spec,
        "CYP2C19",
        declared_use=use,
        client=CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler))),
    )
    assert fetched == {"allele", "diplotype"}
    assert any("allele definitions withheld" in w and "PharmVar" in w for w in result.warnings)
    assert {report.csv_name for report in result.reports} == {"allele_function.csv", "diplotypes.csv"}
    [row] = read_sources_file(spec)
    assert (row.source, row.license, row.declared_use) == ("cpic", "CC0-1.0", use)


@pytest.mark.parametrize("use", ["commercial", "unstated", "non_commercial"])
def test_the_snapshot_draft_carries_the_terms_of_its_tables_through_reverse(tmp_path: Path, use: str) -> None:
    spec = _spec(tmp_path)
    snapshot = _cpic_snapshot(tmp_path / "cache")
    result = draft_gene(
        spec,
        "CYP2C19",
        drugs=["clopidogrel"],
        declared_use=use,
        offline=True,
        cpic_cache=snapshot,
    )
    assert not result.skipped
    recommendations = CpicSnapshotClient(snapshot).recommendations("CYP2C19", "clopidogrel")
    assert recommendations
    assert {r.clinical_context for r in _rows(spec, "diplotypes.csv", DiplotypeRow) if r.drug} == {
        r.population for r in recommendations
    }
    restricted = use == "non_commercial"
    assert (spec / "haplotypes.csv").exists() == restricted
    expected = {"cpic": True}
    if restricted:
        expected["cpic_definitions"] = False
    rows = read_sources_file(spec)
    assert {r.source: r.commercial_use for r in rows} == expected
    assert all(r.layer == "annotation" for r in rows)
    first = compile_module(spec, tmp_path / "first")
    assert first.success, first.errors
    assert first.manifest.sources.commercial_use is (not restricted)
    reverse_module(tmp_path / "first", tmp_path / "reversed")
    assert read_sources_file(tmp_path / "reversed") == rows
    second = compile_module(tmp_path / "reversed", tmp_path / "second")
    assert second.success and second.manifest.artifact.digest == first.manifest.artifact.digest


def test_a_filtered_curation_does_not_claim_to_have_checked_the_reference(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", alleles=["*2"], client=_client())
    assert any("reference not checked" in w for w in result.warnings)
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == {"*2"}


def test_permission_alone_does_not_add_a_definition_restriction(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    names = {r["name"] for r in _ALLELES} - {r["name"] for r in _DEFINITIONS}
    assert names
    result = draft_gene(
        spec, "CYP2C19", client=_client(), alleles=sorted(names), declared_use="non_commercial"
    )
    assert {r.csv_name for r in result.reports} == {"allele_function.csv", "diplotypes.csv"}
    assert {r.source: r.commercial_use for r in read_sources_file(spec)} == {"cpic": True}


def test_a_later_definition_declaration_is_remembered_on_the_next_draft(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", client=_client())
    draft_gene(spec, "CYP2C19", client=_client(), declared_use="non_commercial")
    before = {p.name: p.read_bytes() for p in spec.glob("*.csv")}
    again = draft_gene(spec, "CYP2C19", client=_client())
    assert {r.csv_name for r in again.reports} == {
        "allele_function.csv",
        "diplotypes.csv",
        "haplotypes.csv",
        "haplotype_open_positions.csv",
    }
    assert {p.name: p.read_bytes() for p in spec.glob("*.csv")} == before


@pytest.mark.parametrize("value", ["R", "G"])
def test_either_definition_table_alone_gates_the_draft(tmp_path: Path, value: str) -> None:
    spec = _spec(tmp_path)
    client = _site_client("CYP2C19", {"*2": {94842866: value}})
    draft_gene(spec, "CYP2C19", client=client, declared_use="non_commercial")
    table = "haplotype_open_positions.csv" if value == "R" else "haplotypes.csv"
    assert {p.name for p in spec.glob("haplotype*.csv")} == {table}
    rows = read_sources_file(spec)
    [restricted] = [r for r in rows if r.source == "cpic_definitions"]
    assert restricted.commercial_use is False and "PharmVar" in restricted.notice
    assert restricted.share_alike is True and restricted.redistribution is True
    for use in ("commercial", "unstated"):
        write_sources_csv([r.model_copy(update={"declared_use": use}) for r in rows], spec / "licensing.csv")
        refused = compile_module(spec, tmp_path / "refused")
        assert not refused.success and any("cpic_definitions" in e for e in refused.errors)


@pytest.mark.parametrize("terms", [PHARMVAR_TERMS, CLINPGX_TERMS])
def test_cpic_cannot_clear_another_sources_restriction(tmp_path: Path, terms: SourceTerms) -> None:
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", declared_use="commercial", client=_client())
    rows = [*read_sources_file(spec), terms.row("annotation", declared_use="commercial")]
    write_sources_csv(rows, spec / "licensing.csv")
    refused = compile_module(spec, tmp_path / "refused")
    assert not refused.success and any(terms.source in e and "forbid sale" in e for e in refused.errors)


def test_a_permissive_definition_row_cannot_hide_a_restricted_append(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    row = SourceTerms(source="cpic_definitions", commercial_use=True).row(
        "annotation", declared_use="non_commercial"
    )
    write_sources_csv([row], spec / "licensing.csv")
    with pytest.raises(LicenseRefusal, match="must record commercial_use=false"):
        draft_gene(spec, "CYP2C19", client=_client(), declared_use="non_commercial")
    assert not (spec / "haplotypes.csv").exists()


def test_legacy_cpic_terms_are_preserved_and_explained(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    # Keep the pre-0.15 row from cyp2c19_star_alleles here. The example now teaches fresh drafts.
    old = SourceTerms(
        source="cpic",
        license="CC-BY-SA-4.0",
        license_url="https://www.clinpgx.org/page/dataUsagePolicy",
        attribution="CPIC (https://cpicpgx.org), part of ClinPGx",
        notice="ShareAlike; CPIC/ClinPGx data may not be sold for private or commercial use.",
        share_alike=True,
        commercial_use=False,
        redistribution=True,
    ).row("annotation", declared_use="non_commercial")
    write_sources_csv([old], spec / "licensing.csv")
    result = draft_gene(spec, "CYP2C19", client=_client())
    assert any("kept the earlier CPIC restrictions" in w for w in result.warnings)
    [kept] = [r for r in read_sources_file(spec) if r.source == old.source]
    assert (kept.license, kept.notice, kept.commercial_use) == (old.license, old.notice, False)
    with pytest.raises(LicenseRefusal, match="existing CPIC restrictions"):
        draft_gene(spec, "CYP2C19", client=_client(), declared_use="commercial")


# ── What drafting a real gene exposed (0.5.1) ───────────────────────────────────────────────────
# `draft --gene CYP2C19` looked fine; `--gene CYP2C9` died on an unhandled pydantic error. The
# difference is data CPIC publishes for one gene and not the other, so the tests below are built from
# the shapes rather than from a gene name.


def _variant(**kw) -> CpicDefiningVariant:
    base = {
        "gene": "CYP2C9",
        "allele": "*57",
        "rsid": None,
        "chrom": None,
        "start": None,
        "variant_allele": "T",
        "unusable": None,
    }
    base.update(kw)
    return CpicDefiningVariant(**base)


def test_a_position_without_a_chromosome_is_skipped_not_written() -> None:
    """The crash: the guard accepted a bare `start`, but `HaplotypeRow` needs rsid, or chrom AND start.

    Still refused, and it must be — a bare position identifies no locus. What changed in 0.5.1 is that
    far fewer rows arrive this way: the chromosome those 36 real variants (18 CYP2C9, 14 TPMT, 4
    NUDT15) were missing is published on CPIC's `gene` table, so `defining_variants` now supplies it and
    the row below is the residue rather than the common case. The guard is unchanged.
    """
    rows, warnings = _haplotype_rows([_variant(start=94947907)])
    assert rows == []
    assert warnings and "no usable locus" in warnings[0]


def test_cpic_supplies_the_chromosome_from_its_gene_table(tmp_path: Path) -> None:
    """The 36 coordinate-only defining variants are drafted now, not skipped.

    Demonstrated on the old behaviour: with `gene.chr` withheld — which is what the client used to do
    unconditionally, since it never asked — the row is refused by the very guard above, and with it
    supplied the row is written and validates. Real CYP2C9 shape: a position and no rsID.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/gene"):
            return httpx.Response(200, json=[{"symbol": "CYP2C9", "chr": "chr10"}])
        if path.endswith("/allele"):
            return httpx.Response(
                200,
                json=[
                    {
                        "genesymbol": "CYP2C9",
                        "name": "*57",
                        "activityvalue": None,
                        "clinicalfunctionalstatus": "Uncertain function",
                    },
                ],
            )
        if path.endswith("/diplotype"):
            return httpx.Response(200, json=[])
        if path.endswith("/allele_definition"):
            return httpx.Response(200, json=[{"id": 9, "name": "*57", "genesymbol": "CYP2C9"}])
        if path.endswith("/allele_location_value"):
            return httpx.Response(
                200,
                json=[
                    # CPIC's real shape for these: a position, no dbsnpid.
                    {
                        "alleledefinitionid": 9,
                        "variantallele": "G",
                        "sequence_location": {"genesymbol": "CYP2C9", "dbsnpid": None, "position": 94947907},
                    },
                ],
            )
        return httpx.Response(404, json=[])

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    variants, _ = client.defining_variants("CYP2C9")
    assert [(v.rsid, v.chrom, v.start) for v in variants] == [(None, "10", 94947907)]

    # The old behaviour, reproduced: no chromosome, so the guard refuses and nothing is written.
    without_chrom = [_variant(allele="*57", gene="CYP2C9", start=94947907)]
    assert _haplotype_rows(without_chrom)[0] == []
    # With it, the row exists and the model accepts it.
    drafted, warnings = _haplotype_rows(variants)
    assert [(r.haplotype_name, r.chrom, r.start) for r in drafted] == [("*57", "10", 94947907)]
    assert warnings == []


def test_cpic_chrom_spelling_is_normalized_and_never_guessed() -> None:
    """`chr10` → `10`; a blank cell stays `None` rather than becoming an empty contig."""
    assert normalize_chrom("chr10") == "10"
    assert normalize_chrom("chrX") == "X"
    assert normalize_chrom("22") == "22"
    assert normalize_chrom("") is None and normalize_chrom(None) is None


def test_the_guard_matches_the_models_own_rule() -> None:
    """Derived from `HaplotypeRow` rather than restated: whatever the model accepts, the guard keeps.

    A guard that does not match the model it builds is not a guard — which is exactly how the crash
    got shipped."""
    cases = [
        _variant(rsid="rs1799853"),  # rsid alone: accepted
        _variant(chrom="10", start=94947907),  # full coordinate: accepted
        _variant(start=94947907),  # position only: refused by the model
        _variant(chrom="10"),  # chromosome only: refused by the model
        _variant(),  # nothing: refused by the model
    ]
    for case in cases:
        kept = bool(_haplotype_rows([case])[0])
        try:
            HaplotypeRow(
                haplotype_name=case.allele,
                rsid=case.rsid,
                chrom=case.chrom,
                start=case.start,
                allele=case.variant_allele,
                gene=case.gene,
            )
            model_accepts = True
        except Exception:
            model_accepts = False
        assert kept == model_accepts, f"guard and model disagree for {case}"


def test_an_allele_the_format_cannot_hold_is_still_skipped() -> None:
    # `DELTCT` is spelled since RM253 only with a reference to read; with none (the default reader) it
    # is withheld rather than guessed. `test_cpic_notation` covers the spelling itself.
    for value, reason in (("R", "ambiguity"), ("DELTCT", "notation")):
        rows, _ = _haplotype_rows([_variant(rsid="rs1799853", variant_allele=value, unusable=reason)])
        assert rows == [], value


def test_the_two_unusable_shapes_are_named_for_what_they_are() -> None:
    """`DELTCT` and `AAAGGGGCG(2)` are not ambiguity codes, and saying so was a false claim.

    Real CYP2D6 values, and the distinction decides what an author does next: an ambiguity is an
    uncertainty CPIC recorded and will never be expressible, while a deletion or repeat notation is a
    grammar gap a release could widen (RM5).
    """
    from just_dna_enricher.cpic import unusable_allele_reason

    assert unusable_allele_reason("A") is None
    assert unusable_allele_reason("AT") is None
    assert unusable_allele_reason("") is None
    assert unusable_allele_reason("R") == "ambiguity"  # A or G
    assert unusable_allele_reason("S") == "ambiguity"  # C or G
    assert unusable_allele_reason("DELTCT") == "notation"
    assert unusable_allele_reason("AAAGGGGCG(2)") == "notation"
    assert unusable_allele_reason("GGA(1)") == "notation"


def test_the_unusable_alleles_are_reported_once_per_reason_with_a_count() -> None:
    """A real CYP2D6 draft hits 67 of these; one line each buries every other finding in the run."""
    from just_dna_enricher.cpic import _unusable_warnings

    lines = _unusable_warnings(
        "CYP2D6",
        {
            "symbolic": [f"*{i}=<DEL>" for i in range(5)],
            "ambiguity": ["*4=R"],
            "notation": ["*180=DELTCT"],
        },
    )
    assert len(lines) == 1
    symbolic = next(line for line in lines if "symbolic" in line)
    assert "5 defining allele(s) skipped" in symbolic and "(+2 more)" in symbolic
    # A notation is the drafter's to spell since RM253, and an ambiguity its to write as an open position
    # since RM669, so the client reporting either "skipped" would be a false line for every row the drafter
    # then writes; the drafter reports what it could not place.
    assert not [line for line in lines if "DELTCT" in line or "IUPAC" in line]


def test_variants_with_no_locus_are_reported_once_with_the_count() -> None:
    """Ten lines for CYP2D6 `*1` alone, before this — the third aggregation in this provider."""
    rows, warnings = _haplotype_rows([_variant(rsid=None, chrom=None, start=42126625 + i) for i in range(4)])
    assert rows == []
    assert len(warnings) == 1
    assert "4 defining variant(s) skipped" in warnings[0] and "(+1 more)" in warnings[0]


# ── CPIC prescribing recommendations (0.5.1) ────────────────────────────────────────────────────


def _rec(phenotype: str, population: str, classification: str = "strong") -> CpicRecommendation:
    return CpicRecommendation(
        gene="CYP2C19",
        phenotype=phenotype,
        drug="clopidogrel",
        population=population,
        classification=classification,
        recommendation="Avoid standard dose.",
        implication="Reduced active metabolite.",
    )


_DIPS = [(CpicDiplotype(gene="CYP2C19", diplotype="*2/*2", phenotype="Poor Metabolizer"), ("*2", "*2"))]


def test_every_clinical_context_becomes_its_own_row() -> None:
    """RM29b (0.5.1) dissolved the refusal this test used to pin.

    CPIC scopes a recommendation to a clinical context and the contexts disagree. Without a column
    for it, drafting all of them collided on the duplicate-row key and drafting one asserted a
    context the author never chose, so `draft --drug` refused. `clinical_context` makes them distinct
    rows and hands the choice to the consumer, where it belongs — which indication a patient is being
    treated for is knowable at query time, not at authoring time.
    """
    recs = [_rec("Poor Metabolizer", p) for p in ("NVI", "CVI ACS PCI")]
    rows, warnings = _recommendation_rows(_DIPS, recs, population=None)
    assert {r.clinical_context for r in rows} == {"NVI", "CVI ACS PCI"}
    assert warnings == []


def test_the_contexts_are_distinct_rows_under_the_compilers_own_key() -> None:
    """The point of the column: these must not be duplicates, and the compiler decides that."""
    from just_dna_compiler.compiler import _TABLE_DUPE_KEYS

    recs = [_rec("Poor Metabolizer", "NVI", "moderate"), _rec("Poor Metabolizer", "CVI ACS PCI", "strong")]
    rows, _ = _recommendation_rows(_DIPS, recs, population=None)
    key = _TABLE_DUPE_KEYS[DiplotypeRow]
    assert len({key(r) for r in rows}) == len(rows) == 2
    # And they really disagree — which is why collapsing them would have lost a clinical statement.
    assert {r.recommendation_strength for r in rows} == {"strong", "moderate"}


def test_population_still_filters_for_an_author_who_wants_one_context() -> None:
    recs = [_rec("Poor Metabolizer", "NVI", "moderate"), _rec("Poor Metabolizer", "CVI ACS PCI", "strong")]
    rows, _ = _recommendation_rows(_DIPS, recs, population="NVI")
    assert [(r.clinical_context, r.recommendation_strength) for r in rows] == [("NVI", "moderate")]


def test_a_single_population_needs_no_choice() -> None:
    rows, warnings = _recommendation_rows(_DIPS, [_rec("Poor Metabolizer", "general")], population=None)
    assert len(rows) == 1 and warnings == []
    assert rows[0].drug == "clopidogrel" and rows[0].recommendation_strength == "strong"


def test_the_chosen_population_is_the_one_used() -> None:
    """The populations really differ — this is why the choice cannot be defaulted."""
    recs = [_rec("Poor Metabolizer", "NVI", "moderate"), _rec("Poor Metabolizer", "CVI ACS PCI", "strong")]
    strong, _ = _recommendation_rows(_DIPS, recs, population="CVI ACS PCI")
    moderate, _ = _recommendation_rows(_DIPS, recs, population="NVI")
    assert strong[0].recommendation_strength == "strong"
    assert moderate[0].recommendation_strength == "moderate"


def test_an_unknown_population_is_refused_with_the_real_choices() -> None:
    rows, warnings = _recommendation_rows(_DIPS, [_rec("Poor Metabolizer", "NVI")], population="nope")
    assert rows == [] and "Available" in warnings[0]


def test_a_phenotype_cpic_does_not_cover_gets_no_drug_row_and_is_reported() -> None:
    dips = _DIPS + [
        (CpicDiplotype(gene="CYP2C19", diplotype="*1/*1", phenotype="Indeterminate"), ("*1", "*1"))
    ]
    rows, warnings = _recommendation_rows(dips, [_rec("Poor Metabolizer", "general")], population=None)
    assert len(rows) == 1
    assert warnings and "Indeterminate" in warnings[0]


# ── the allele filter (RM34) ────────────────────────────────────────────────────────────────────


def test_the_allele_filter_applies_to_all_three_tables(tmp_path: Path) -> None:
    """RM34: filtering one table and not the others leaves a module naming alleles it never defines.

    `*17` is dropped here, so its function row goes, its defining variant (`rs12248560`) goes, and every
    diplotype naming it goes — while asking for both alleles keeps `*1/*2` even without a unique reference.
    """
    spec = _spec(tmp_path)
    result = draft_gene(
        spec, "CYP2C19", alleles=["*1", "*2"], declared_use="non_commercial", client=_client()
    )
    assert result.added > 0

    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == {"*1", "*2"}
    assert {r.rsid for r in _rows(spec, "haplotypes.csv", HaplotypeRow)} == {"rs4244285"}
    pairs = {(r.haplotype_a, r.haplotype_b) for r in _rows(spec, "diplotypes.csv", DiplotypeRow)}
    assert pairs == {("*1", "*1"), ("*1", "*2")}
    # The module must still be coherent: nothing names an allele `haplotypes.csv`/`allele_function.csv`
    # does not cover, which is the cross-check that would otherwise fire.
    assert validate_spec(spec).valid, validate_spec(spec).errors


def test_the_filter_keeps_star1_as_the_cyp2c9_reference(tmp_path: Path) -> None:
    sites = {"*80": {94938719: "G"}, "*1": {94938719: "T", 94942290: "C"}, "*2": {94942290: "T"}}
    spec = _spec(tmp_path)
    result = draft_gene(
        spec,
        "CYP2C9",
        alleles=["*80"],
        declared_use="non_commercial",
        client=_site_client("CYP2C9", sites),
        offline=True,
    )
    expected = {"*1", "*80"}
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == expected
    assert {(r.haplotype_name, r.start, r.allele) for r in _rows(spec, "haplotypes.csv", HaplotypeRow)} == {
        (name, pos, base) for name in expected for pos, base in sites[name].items()
    }
    assert any("including CPIC reference *1" in w for w in result.warnings)


@pytest.mark.parametrize(
    "sites",
    [{"*1": {94942290: "C"}, "*2": {94942290: "T"}}, {"*1": {}, "*2": {}}],
    ids=["tie", "empty"],
)
def test_the_filter_withholds_an_uncertain_reference(
    tmp_path: Path, sites: dict[str, dict[int, str]]
) -> None:
    spec = _spec(tmp_path)
    result = draft_gene(
        spec,
        "CYP2C9",
        alleles=["*2"],
        declared_use="non_commercial",
        client=_site_client("CYP2C9", sites),
        offline=True,
    )
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == {"*2"}
    assert any("no unique CPIC reference" in w for w in result.warnings)


@pytest.mark.parametrize(
    ("requested", "has_pairs"), [(["*2"], False), (["*1", "*2"], True)], ids=["zero", "nonzero"]
)
def test_what_the_filter_dropped_is_stated_with_the_count(
    tmp_path: Path, requested: list[str], has_pairs: bool
) -> None:
    """No silent caps. The trimmed payload has no allele covering both *2 and *17 sites."""
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", alleles=requested, declared_use="non_commercial", client=_client())
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == set(requested)
    expected = {d["diplotype"] for d in _DIPLOTYPES if set(d["diplotype"].split("/")) <= set(requested)}
    assert bool(expected) is has_pairs
    if expected:
        assert len(expected) < len(_DIPLOTYPES)
        assert {
            f"{r.haplotype_a}/{r.haplotype_b}" for r in _rows(spec, "diplotypes.csv", DiplotypeRow)
        } == expected
    else:
        assert not (spec / "diplotypes.csv").exists()
    line = next(w for w in result.warnings if "--allele" in w)
    assert f"— {len(expected)} of {len(_DIPLOTYPES)} diplotype(s) drafted" in line
    assert f"--allele kept {len(requested)} allele(s) {', '.join(requested)}" in line
    assert "no unique CPIC reference" in line


def test_filter_lists_every_kept_allele_including_the_reference(tmp_path: Path) -> None:
    example = Path(__file__).resolve().parents[2] / "reference_examples" / "cyp2c19_star_alleles"
    sites: dict[str, dict[int, str]] = {}
    for row in _rows(example, "haplotypes.csv", HaplotypeRow):
        sites.setdefault(row.haplotype_name, {})[row.start] = row.allele
    requested = ["*6", "*5", "*4", "*3", "*2", "*1"]
    result = draft_gene(
        _spec(tmp_path),
        "CYP2C19",
        alleles=requested,
        declared_use="non_commercial",
        client=_site_client("CYP2C19", sites),
        offline=True,
    )
    kept = sorted([*requested, "*38"])
    line = next(w for w in result.warnings if "--allele" in w)
    assert f"--allele kept {len(kept)} allele(s) {', '.join(kept)} (including CPIC reference *38)" in line


@pytest.mark.parametrize(
    ("gene", "chrom", "reference", "requested", "sites", "variant"),
    [
        (
            "G6PD",
            "X",
            "B (reference)",
            "202G>A_376A>G_1264C>G",
            {154532590: "G", 154532046: "A"},
            {154532590: "C"},
        ),
        (
            "CFTR",
            "7",
            "ivacaftor non-responsive CFTR sequence",
            "2789+5G->A",
            {117602868: "G", 117509035: "G"},
            {117602868: "A"},
        ),
    ],
)
def test_filter_writes_the_spaceless_reference_and_requested_name(
    tmp_path: Path,
    gene: str,
    chrom: str,
    reference: str,
    requested: str,
    sites: dict[int, str],
    variant: dict[int, str],
) -> None:
    # Two reference sites and one variant from each gene in cpic_snapshot_b0ffd4c6f010.
    client = _site_client(gene, {reference: sites, requested: variant}, chrom=chrom)
    spec = _spec(tmp_path)
    result = draft_gene(
        spec, gene, alleles=[requested], declared_use="non_commercial", client=client, offline=True
    )
    kept = sorted([reference.replace(" ", ""), requested])
    assert any(f"--allele kept {len(kept)} allele(s) {', '.join(kept)}" in w for w in result.warnings)
    assert {r.allele for r in _rows(spec, "allele_function.csv", AlleleFunctionRow)} == set(kept)
    assert {r.haplotype_name for r in _rows(spec, "haplotypes.csv", HaplotypeRow)} == set(kept)


def test_spaceless_collision_withholds_both_names_before_filtering(tmp_path: Path) -> None:
    sites = {"B (reference)": {154532590: "G"}, "B(reference)": {154532046: "A"}}
    spec = _spec(tmp_path)
    result = draft_gene(
        spec,
        "G6PD",
        alleles=["B(reference)"],
        declared_use="non_commercial",
        client=_site_client("G6PD", sites, chrom="X"),
        offline=True,
    )
    [line] = [w for w in result.warnings if "spaceless collision" in w]
    assert "spaceless collision" in line and all(repr(name) in line for name in sites)
    assert f"{len(sites)} allele(s), {len(sites)} defining row(s)" in line
    assert result.added == 0


def test_allele_help_describes_the_whole_gene_rule() -> None:
    result = CliRunner().invoke(app, ["draft", "--help"])
    assert result.exit_code == 0, result.output
    help_text = " ".join(result.output.replace("│", " ").split())
    assert "reference allele, the one stating every site, is kept too" in help_text
    assert "*38" in help_text and "CYP2C19" in help_text
    assert "always kept" not in help_text


def test_an_unknown_allele_refuses_and_lists_what_cpic_publishes(tmp_path: Path) -> None:
    """A typo must not quietly produce a smaller module."""
    with pytest.raises(CpicError, match=r"publishes no allele"):
        draft_gene(
            _spec(tmp_path),
            "CYP2C19",
            alleles=["*2A"],
            declared_use="non_commercial",
            client=_client(),
        )
    try:
        draft_gene(
            _spec(tmp_path), "CYP2C19", alleles=["*2A"], declared_use="non_commercial", client=_client()
        )
    except CpicError as exc:
        assert "*17" in str(exc) and "*2" in str(exc)


def test_no_filter_drafts_everything_exactly_as_before(tmp_path: Path) -> None:
    """P3: the parameter is additive, so an unfiltered call is byte-identical to the old behaviour."""
    filtered = _spec(tmp_path / "with_arg")
    draft_gene(filtered, "CYP2C19", alleles=[], declared_use="non_commercial", client=_client())
    plain = _spec(tmp_path / "without")
    draft_gene(plain, "CYP2C19", declared_use="non_commercial", client=_client())
    for name in ("haplotypes.csv", "allele_function.csv", "diplotypes.csv"):
        assert (filtered / name).read_text() == (plain / name).read_text()


def test_an_unparsable_diplotype_is_reported_by_its_own_rule_not_hidden_by_the_filter(tmp_path: Path) -> None:
    """CYP2D6's copy-number pairs must never inflate the --allele count (RM5)."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/diplotype"):
            return httpx.Response(200, json=[*_DIPLOTYPES, {**_DIPLOTYPES[0], "diplotype": "*4x≥3/*95"}])
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = draft_gene(
        _spec(tmp_path), "CYP2C19", alleles=["*1"], declared_use="non_commercial", client=client
    )
    assert any("copy-number notation" in line and "*4x≥3/*95" in line for line in result.warnings)
    assert any(f"1 of {len(_DIPLOTYPES)} diplotype(s) drafted" in line for line in result.warnings)


def test_an_unparsable_pair_is_bucketed_by_why_it_did_not_parse() -> None:
    """S106: a haploid call, a separator, a copy bound and a collision have distinct causes."""
    calls = [
        "m.1555A>G",
        "A/B (reference)",
        "B(reference)/A",
        "A&B/A",
        "*4x≥3/*2",
        "A/ ",
        "A/A/A",
        "Mediterranean, Dallas/B (reference)",
        "A- 202A_376G/A",
        "*1x2/*2",
    ]
    names = _gene_names("G6PD", (part.strip() for call in calls for part in call.split("/")))
    buckets: dict[str, list[str]] = {}
    for call in calls:
        result = _pair_or_reason(call, names=names)
        if isinstance(result, str):
            buckets.setdefault(result, []).append(call)
    grammar = cpic_notation._NAME_REFUSALS
    draft = pgx_draft._DRAFT_REFUSALS
    assert buckets == {
        draft["single"]: ["m.1555A>G"],
        draft["collision"]: ["A/B (reference)", "B(reference)/A"],
        grammar["separator"]: ["A&B/A"],
        grammar["copy_number"]: ["*4x≥3/*2"],
        grammar["empty"]: ["A/ "],
        draft["multiple"]: ["A/A/A"],
        grammar["aliases"]: ["Mediterranean, Dallas/B (reference)"],
    }
    assert _pair_or_reason("A- 202A_376G/A", names=names) == ("A-202A_376G", "A")
    assert _pair_or_reason("*1x2/*2", names=names) == ("*1x2", "*2")


def test_every_unparsable_bucket_has_a_sentence() -> None:
    # Include shapes absent from the snapshot, in particular collisions and malformed HLA names.
    raw = [" ", "*4x≥3", "F508C,S1251N", "A&B", "B (reference)", "B(reference)"]
    names = _gene_names("G6PD", raw)
    seen = set(names.refused.values())
    seen.update(_gene_names("HLA-B", ["*5701", "*58"]).refused.values())
    for call in ("m.1555A>G", "A/A/A"):
        reason = _pair_or_reason(call, names=names)
        assert isinstance(reason, str)
        seen.add(reason)
    assert seen == set(cpic_notation._NAME_REFUSALS.values()) | set(pgx_draft._DRAFT_REFUSALS.values())


def test_draft_name_refusal_explains_only_the_name_grammar() -> None:
    for raw in (None, " ", "*4x≥3", "F508C,S1251N", "A&B", "*5701", "B (reference)", "c.1A>T,c.2C>G"):
        refusal = cpic_notation.draft_name_refusal(raw)
        assert (refusal is None) == (cpic_notation.draft_name(raw) is not None)
        if refusal is not None:
            assert refusal in cpic_notation._NAME_REFUSALS.values()


def test_an_hgvs_named_pair_is_drafted_under_its_written_names(tmp_path: Path) -> None:
    """The DPYD shape end to end (RM253): drafted as `c.1003G>T(*11)`/`Reference`, never skipped."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/diplotype"):
            return httpx.Response(
                200,
                json=[
                    {
                        "genesymbol": "CYP2C19",
                        "diplotype": "c.1003G>T (*11)/Reference",
                        "generesult": "Intermediate Metabolizer",
                        "totalactivityscore": "1.0",
                    }
                ],
            )
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", declared_use="non_commercial", client=client)
    assert not [w for w in result.warnings if "diplotype(s)" in w and "skipped" in w]
    # A pair is canonicalized on load, so compared unordered.
    pairs = {frozenset((r.haplotype_a, r.haplotype_b)) for r in _rows(spec, "diplotypes.csv", DiplotypeRow)}
    assert pairs == {frozenset(("c.1003G>T(*11)", "Reference"))}


def test_a_name_that_is_not_hgvs_is_still_told_why_it_was_skipped(tmp_path: Path) -> None:
    """G6PD's alias list is not HGVS: an `&` would claim a compound, so the pair stays skipped, named."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/diplotype"):
            return httpx.Response(
                200,
                json=[
                    {
                        "genesymbol": "CYP2C19",
                        "diplotype": "Mediterranean, Dallas, Panama/B (reference)",
                        "generesult": "Deficient",
                        "totalactivityscore": None,
                    }
                ],
            )
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = draft_gene(_spec(tmp_path), "CYP2C19", declared_use="non_commercial", client=client)
    [line] = [w for w in result.warnings if "diplotype(s)" in w and "skipped" in w]
    assert "Calls: 'Mediterranean, Dallas, Panama/B (reference)'." in line
    assert "comma separates aliases" in line
    assert "copy-number" not in line


def test_classification_maps_onto_the_vocabulary_and_drops_unclassified() -> None:
    from just_dna_format.vocab import VALID_RECOMMENDATION_STRENGTH

    for raw in ("Strong", "Moderate", "Optional", "No Recommendation"):
        assert map_classification(raw) in VALID_RECOMMENDATION_STRENGTH
    # `n/a` is CPIC saying it did not classify — an empty cell, never a vocabulary member
    assert map_classification("n/a") is None
    assert map_classification(None) is None


def test_the_conclusion_carries_cpics_own_two_halves() -> None:
    """Implication (what the genotype does) then recommendation (what to do) — transcribed, not
    summarized."""
    rows, _ = _recommendation_rows(_DIPS, [_rec("Poor Metabolizer", "general")], population=None)
    assert rows[0].conclusion == "Reduced active metabolite. Avoid standard dose."


# ── an incidental failure must not destroy a complete draft (R2-4) ──────────────────────────────
def test_a_pair_keyed_drug_is_explained_by_its_partner_gene_live(tmp_path: Path) -> None:
    """S102: `--drug azathioprine` on TPMT drafted nothing and said CPIC had no single-gene row.

    True, and the wrong thing to say: CPIC's every azathioprine recommendation is keyed on TPMT
    *and* NUDT15, so the guideline exists and is about a subject `diplotypes.csv` cannot hold. The
    empty-drug explanation has a fourth arm now, and it names the partner. Live here, on the
    fixture's gene and a real pair it belongs to (the tricyclics are keyed on CYP2D6 *and*
    CYP2C19); the snapshot half is in `test_gated_snapshots`.
    """
    recommendation = {
        "drugid": "RxNorm:704",
        "lookupkey": {"CYP2D6": "Poor Metabolizer", "CYP2C19": "Normal Metabolizer"},
        "phenotypes": {"CYP2D6": "Poor Metabolizer", "CYP2C19": "Normal Metabolizer"},
        "implications": {},
        "drugrecommendation": "Reduce dose",
        "classification": "Strong",
        "population": "general",
        "activityscore": {},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/drug"):
            return httpx.Response(200, json=[{"drugid": "RxNorm:704", "name": "amitriptyline"}])
        if path.endswith("/recommendation"):
            return httpx.Response(200, json=[recommendation])
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert client.recommendations("CYP2C19", "amitriptyline") == []
    assert client.partner_genes("CYP2C19", "amitriptyline") == ["CYP2D6"]
    assert client.partner_genes("TPMT", "amitriptyline") == []  # no pair row names this gene
    result = draft_gene(
        _spec(tmp_path), "CYP2C19", drugs=("amitriptyline",), declared_use="non_commercial", client=client
    )
    [line] = [w for w in result.warnings if "amitriptyline" in w]
    assert "CYP2C19 together with CYP2D6" in line
    assert "RM28" in line
    assert "does not list" not in line and "no row for it" not in line
    assert not result.skipped


def test_a_drug_with_no_recommendation_rows_at_all_keeps_the_warfarin_arm(tmp_path: Path) -> None:
    """The arm S102's partner arm was carved out of: listed by CPIC, and no recommendation row of
    any arity. Warfarin measures as exactly that on the snapshot, so the sentence still names it."""

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/drug"):
            return httpx.Response(200, json=[{"drugid": "RxNorm:11289", "name": "warfarin"}])
        if path.endswith("/recommendation"):
            return httpx.Response(200, json=[])
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = draft_gene(
        _spec(tmp_path), "CYP2C19", drugs=("warfarin",), declared_use="non_commercial", client=client
    )
    [line] = [w for w in result.warnings if "warfarin" in w]
    assert "publishes no phenotype-keyed recommendation row for it at all" in line
    assert "together with" not in line


def test_an_unanswerable_knows_drug_keeps_the_draft_and_says_it_could_not_ask(tmp_path: Path) -> None:
    """`knows_drug` sharpens a sentence; it must not be able to discard the rows (R2-4).

    By the time it is asked, `alleles_for_gene`, `diplotypes_for_gene`, `defining_variants` and every
    `recommendations` call have already returned — a complete draft is in hand. It is asked at all
    only to tell a typo apart from a real drug CPIC scores in a shape this table cannot hold (F5), so
    a transport failure there used to throw away finished work to improve a message about it. Same
    rule as the gnomAD one: a per-item error must never sink a batch.

    Failure injected on `knows_drug` itself rather than on the `/drug` route, because
    `recommendations` reads that table too — its failure is *not* incidental, it is the query whose
    answer the draft needs, and conflating the two would test a case this fix deliberately leaves
    fatal. Translation from `httpx.HTTPStatusError` to `CpicError` is R2-13's test; what is under
    test here is what `draft_gene` does with the `CpicError`.
    """

    def handler(request: httpx.Request) -> httpx.Response:
        # `/drug` empty is what makes `recommendations` return nothing and `knows_drug` be asked.
        if request.url.path.endswith("/drug"):
            return httpx.Response(200, json=[])
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))

    def _unreachable(drug: str) -> bool | None:
        raise CpicError("CPIC drug could not be read: 503")

    client.knows_drug = _unreachable  # type: ignore[method-assign]

    spec = _spec(tmp_path)
    result = draft_gene(spec, "CYP2C19", drugs=["warfarin"], client=client, declared_use="non_commercial")

    # The draft survived, whole — before the repair this call raised and `spec` was left with nothing.
    assert not result.skipped
    for name in ("haplotypes.csv", "allele_function.csv", "diplotypes.csv"):
        assert (spec / name).is_file(), name
    assert result.added > 0

    # …and the sentence says the question could not be put, rather than asserting either reading.
    could_not_ask = next(w for w in result.warnings if "warfarin" in w)
    assert "could not be asked" in could_not_ask
    assert "typo" in could_not_ask
    # It must NOT reach for the snapshot wording — there is no snapshot here, and the two "could not
    # establish" readings have different remedies.
    assert "snapshot" not in could_not_ask


@pytest.mark.parametrize("asked", ["HLA-B", "hla-b"])
def test_an_hla_allele_the_format_refuses_is_skipped_by_the_drafter_not_raised(
    tmp_path: Path, asked: str
) -> None:
    """The drafter's allele guard follows the model's HLA rule (RM334), rather than a weaker one.

    `STAR_ALLELE_PATTERN` accepts the colon-less pre-2010 spelling `*5701` and the one-field `*58`, and
    since 0.8 `AlleleFunctionRow` refuses both for an `HLA-` gene. Guarded by the star pattern alone, a
    CPIC allele table carrying either ended the whole draft on a pydantic traceback, the
    `draft --gene CYP2C9` failure one rule over. The group quotes the model once, for the first reported name.
    """
    hla_alleles = [
        {"genesymbol": "HLA-B", "name": "*57:01", "activityvalue": None, "clinicalfunctionalstatus": None},
        {"genesymbol": "HLA-B", "name": "*5701", "activityvalue": None, "clinicalfunctionalstatus": None},
        {"genesymbol": "HLA-B", "name": "*58", "activityvalue": None, "clinicalfunctionalstatus": None},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/gene"):
            return httpx.Response(200, json=[{"symbol": "HLA-B", "chr": "chr6"}])
        if path.endswith("/allele"):
            return httpx.Response(200, json=hla_alleles)
        if path.endswith(("/diplotype", "/allele_definition", "/allele_location_value")):
            return httpx.Response(200, json=[])
        return _dispatch(request)

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    spec = _spec(tmp_path)
    result = draft_gene(spec, asked, declared_use="non_commercial", client=client)

    [line] = [w for w in result.warnings if "IPD-IMGT/HLA" in w]
    assert "model requires IPD-IMGT/HLA nomenclature (RM334)" in line
    assert "Names: '*5701', '*58'." in line
    reason = hla_allele_refusal("HLA-B", "*5701")
    assert reason is not None and line.count(reason) == 1 and line.count("Got:") == 1
    [row] = _rows(spec, "allele_function.csv", AlleleFunctionRow)
    assert (row.gene, row.allele, row.activity_value, row.function_status) == ("HLA-B", "*57:01", None, None)

    filtered = draft_gene(spec, asked, alleles=["*58"], declared_use="non_commercial", client=client)
    [line] = [w for w in filtered.warnings if "IPD-IMGT/HLA" in w]
    selected_reason = hla_allele_refusal("HLA-B", "*58")
    assert selected_reason is not None and selected_reason in line
    assert "*5701" not in line


def test_an_hla_name_seen_only_in_a_pair_gets_its_own_example(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/diplotype"):
            return httpx.Response(200, json=[{"genesymbol": "HLA-B", "diplotype": "*57:01/*58"}])
        return httpx.Response(200, json=[])

    client = CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler)))
    result = draft_gene(_spec(tmp_path), "HLA-B", declared_use="non_commercial", client=client)
    [line] = [w for w in result.warnings if "IPD-IMGT/HLA" in w]
    assert line.startswith("HLA-B: 1 diplotype(s) skipped — ")
    reason = hla_allele_refusal("HLA-B", "*58")
    assert reason is not None and reason in line
    assert "Calls: '*57:01/*58'." in line


def test_the_drafter_distinguishes_a_valid_hla_name_from_a_model_error() -> None:
    assert hla_allele_refusal("HLA-B", "*57:01") is None
    names = _gene_names("HLA-B", ["*57:01"])
    assert names.written == {"*57:01": "*57:01"}
    assert not names.refused
    refused = _gene_names("HLA-B", ["*5701", "*58"]).refused
    assert set(refused.values()) == {pgx_draft._DRAFT_REFUSALS["hla"]}
    assert all(name not in reason for name, reason in refused.items())


def test_the_grammar_names_the_separator_and_empty_name_refusals() -> None:
    refused = _gene_names("G6PD", [" ", "A/B", "A;B", "A|B", "A&B"]).refused
    assert "no haplotype name" in refused[" "]
    assert all("reserved separator" in refused[name] for name in ("A/B", "A;B", "A|B", "A&B"))
    assert "not a pair" in str(_pair_or_reason("A", names=_gene_names("G6PD", ["A"])))
    assert "more than one / separator" in str(_pair_or_reason("A/A/A", names=_gene_names("G6PD", ["A"])))


@pytest.mark.parametrize("use", ["unstated", "commercial", "non_commercial"])
def test_no_definitions_preserves_use_and_never_reads_definition_tables(tmp_path: Path, use: str) -> None:
    spec = _spec(tmp_path)
    fetched: set[str] = set()

    def handler(request: httpx.Request) -> httpx.Response:
        fetched.add(request.url.path.split("/")[-1])
        return _dispatch(request)

    result = draft_gene(
        spec,
        "CYP2C19",
        declared_use=use,
        definitions=False,
        client=CpicClient(client=httpx.Client(transport=httpx.MockTransport(handler))),
    )
    assert fetched == {"allele", "diplotype"}
    assert not any("PharmVar bars sale" in w for w in result.warnings)
    assert {r.csv_name for r in result.reports} == {"allele_function.csv", "diplotypes.csv"}
    assert {(r.source, r.declared_use) for r in read_sources_file(spec)} == {("cpic", use)}


@pytest.mark.parametrize(
    ("use", "reason"),
    [
        ("unstated", "forbids sale and no use was declared"),
        ("commercial", "terms forbid offering the data for sale"),
    ],
)
def test_explicit_definitions_refuse_before_acquisition(tmp_path: Path, use: str, reason: str) -> None:
    spec = _spec(tmp_path)
    with pytest.raises(LicenseRefusal, match=reason):
        draft_gene(spec, "CYP2C19", declared_use=use, definitions=True, offline=True)
    result = CliRunner().invoke(
        app, ["draft", str(spec), "--gene", "CYP2C19", "--offline", "--use", use, "--definitions"]
    )
    assert result.exit_code == 1 and reason in result.output
    assert not list(spec.glob("*.csv"))


@pytest.mark.parametrize("flags", [[], ["--definitions"], ["--no-definitions"]])
def test_cli_definition_choice_and_default_round_trip(tmp_path: Path, flags: list[str]) -> None:
    spec = _spec(tmp_path)
    snapshot = _cpic_snapshot(tmp_path / "cache")
    result = CliRunner().invoke(
        app,
        [
            "draft",
            str(spec),
            "--gene",
            "CYP2C19",
            "--offline",
            "--cpic-cache",
            str(snapshot),
            "--use",
            "non-commercial",
            *flags,
        ],
    )
    assert result.exit_code == 0, result.output
    expected = {"cpic"} if "--no-definitions" in flags else {"cpic", "cpic_definitions"}
    rows = read_sources_file(spec)
    assert {(r.source, r.declared_use) for r in rows} == {(name, "non_commercial") for name in expected}
    assert (spec / "haplotypes.csv").exists() == ("cpic_definitions" in expected)
    first = compile_module(spec, tmp_path / "out")
    assert first.success, first.errors
    reverse_module(tmp_path / "out", tmp_path / "reverse")
    assert read_sources_file(tmp_path / "reverse") == rows
    second = compile_module(tmp_path / "reverse", tmp_path / "again")
    assert second.success and first.manifest.artifact.digest == second.manifest.artifact.digest


def test_no_definitions_keeps_prior_restrictions_and_the_remembered_use(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    draft_gene(spec, "CYP2C19", client=_client(), declared_use="non_commercial")
    before = {p.name: p.read_bytes() for p in spec.glob("*.csv")}
    result = draft_gene(spec, "CYP2C19", client=_client(), definitions=False)
    assert {r.csv_name for r in result.reports} == {"allele_function.csv", "diplotypes.csv"}
    assert {p.name: p.read_bytes() for p in spec.glob("*.csv")} == before
