"""Start a module from a gene or a trait from the GWAS Catalog lane (RM608, PROPOSAL_0_14_PT2 § 2).

The lane is RM607's, built here by RM607's own builder (`gwas_catalog_build.build_snapshot`) from a
release folder written in the experimental export's schema (`test_gwas_catalog.ASSOCIATIONS_SCHEMA`
and `CONTEXTS_SCHEMA`), so the reader the drafter calls is the one that checks every real lane:
`release.json`'s per-file row counts, its `dataset`, the columns. The rows are made up to carry the
cases the real slice has none of (a gene with both inside and flank hits, an unstated `is_intergenic`,
an unstated p-value, a p-value below float64's range, a bare-position link beside an rsID one).
The flank command and the one-shape test at the end run on the real slice.

Expected sets are derived from the fixture's own rows at runtime, never typed as counts.
"""

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.validate import validate_spec
from just_dna_enricher import drafting, gwas, gwas_catalog_build
from just_dna_enricher.cli import app
from just_dna_enricher.drafting import DRAFT_PROVIDERS
from just_dna_enricher.gwas import GwasError, enrich_gwas
from just_dna_enricher.gwas_catalog import GwasCatalogLaneError
from just_dna_enricher.gwas_draft import DEFAULT_MAX_VARIANTS, GwasDraftError, draft_from_gwas
from just_dna_enricher.licensing import sources_path
from just_dna_format.gwas import GwasEffectRow
from just_dna_format.snapshot import read_release
from just_dna_format.sources import SourceRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from typer.testing import CliRunner

from enricher.tests.test_gwas_catalog import ASSOCIATIONS_SCHEMA, CONTEXTS_SCHEMA, PIN, _asset
from enricher.tests.test_gwas_catalog import _build as _build_slice

_RELEASE = PIN
_DATASET = f"gwas_catalog_{_RELEASE}"
_LDL = "EFO_0004611"
_ALZ = "EFO_0000249"


@dataclass(frozen=True)
class _Association:
    association_id: int
    rsids: tuple[str, ...]
    trait: str
    p: tuple[float, int] | None
    accession: str
    haplotype: bool = False
    interaction: bool = False
    #: A second SNP row whose link names a bare position, with neither shape flag set.
    bare_snp: bool = False


_ASSOCIATIONS: tuple[_Association, ...] = (
    # A p-value below float64's range: `p_value` reads 0.0, the pair still says 3e-493.
    _Association(101, ("rs429358",), _LDL, (3.0, -493), "GCST001"),
    _Association(102, ("rs7412",), _LDL, (2.0, -8), "GCST001"),
    _Association(103, ("rs7412",), _ALZ, (1.0, -3), "GCST002"),
    _Association(104, ("rs429358", "rs7412"), _ALZ, (5.0, -12), "GCST002", haplotype=True),
    _Association(105, (), _LDL, (1.0, -9), "GCST001"),  # a bare position: no rsID link
    _Association(106, ("rs405509",), _LDL, (4.0, -9), "GCST003"),
    _Association(107, ("rs4149056",), _LDL, None, "GCST003"),  # no p-value stated
    _Association(108, ("rs4149056",), "EFO_0004570", (7.0, -13), "GCST004"),
    _Association(109, ("rs1111",), "EFO_0004612", (1.0, -10), "GCST004"),
    _Association(110, ("rs2222", "rs3333"), _LDL, (1.0, -9), "GCST005", interaction=True),
    _Association(111, ("rs4444",), _LDL, (1.0, -9), "GCST005"),
    _Association(112, ("rs5555",), _ALZ, (1.0, -9), "GCST005"),
    _Association(113, ("rs7777",), _ALZ, (1.0, -9), "GCST005", bare_snp=True),
)

#: (rs_id, gene, is_intergenic, is_closest_gene)
_CONTEXTS: tuple[tuple[str, str, bool | None, bool | None], ...] = (
    ("rs429358", "APOE", False, True),
    ("rs7412", "APOE", False, True),
    ("rs405509", "APOE", True, True),
    ("rs405509", "TOMM40", True, False),
    ("rs4149056", "SLCO1B1", False, True),
    ("rs4444", "GENEA", False, True),
    ("rs4444", "GENEB", False, False),
    ("rs5555", "APOE", None, None),
    ("rs6666", "APOE", False, True),
    ("rs1111", "LDLR", False, True),
    ("rs2222", "PCSK9", False, True),
    ("rs7777", "MIXED", False, True),
)

_ANCESTRY = {"GCST001": ["European"], "GCST002": ["European", "East Asian"]}


_SNP = "https://www.ebi.ac.uk/gwas/rest/api/v2/single-nucleotide-polymorphisms/"
_TSV_HEADER = (
    "STUDY ACCESSION\tPUBMEDID\tFIRST AUTHOR\tDATE\tINITIAL SAMPLE DESCRIPTION\tREPLICATION SAMPLE "
    "DESCRIPTION\tSTAGE\tNUMBER OF INDIVDUALS\tBROAD ANCESTRAL CATEGORY\tCOUNTRY OF ORIGIN\tCOUNTRY OF "
    "RECRUITMENT\tADDITONAL ANCESTRY DESCRIPTION"
)


def _export_rows() -> list[dict[str, object]]:
    """The associations as the experimental export holds them: one row each, its SNPs in `_links.snp`."""
    rows: list[dict[str, object]] = []
    for a in _ASSOCIATIONS:
        mantissa, exponent = a.p or (None, None)
        links = [f"{_SNP}{r}" for r in a.rsids]
        if a.bare_snp or not a.rsids:
            links.append(f"{_SNP}chr11:10407656")
        rows.append(
            {
                "association_id": a.association_id,
                "multi_snp_haplotype": a.haplotype,
                "snp_interaction": a.interaction,
                "efo_traits": [{"efo_id": a.trait, "efo_trait": f"trait {a.trait}"}],
                "p_value": float(f"{mantissa}e{exponent}") if a.p else None,
                "pvalue_mantissa": mantissa,
                "pvalue_exponent": exponent,
                "accession_id": a.accession,
                "snp_effect_allele": [f"{r}-C" for r in a.rsids] or ["chr11:10407656-C"],
                "beta": "0.2 mg/dl increase",
                "or_per_copy_num": None,
                "range": "[0.1-0.3]",
                "risk_frequency": "0.15",
                "pubmed_id": "19414484",
                "mapped_genes": [],
                "_links": {"self": None, "loci": None, "snp": [{"href": href} for href in links]},
            }
        )
    return rows


def _export_contexts() -> list[dict[str, object]]:
    return [
        {
            "rs_id": rsid,
            "source": "Ensembl",
            "gene": {"gene_name": gene, "ensembl_gene_ids": [], "entrez_gene_ids": []},
            "is_intergenic": intergenic,
            "is_closest_gene": closest,
        }
        for rsid, gene, intergenic, closest in _CONTEXTS
    ]


def _build_lane(root: Path) -> Path:
    """RM607's lane, built by RM607's builder from a release folder holding these rows."""
    folder = root.joinpath("release", *_RELEASE.split("-"))
    parquet = folder / "experimental" / "parquet"
    parquet.mkdir(parents=True)
    pl.DataFrame(_export_rows(), schema=ASSOCIATIONS_SCHEMA).write_parquet(parquet / "associations.parquet")
    pl.DataFrame(_export_contexts(), schema=CONTEXTS_SCHEMA).write_parquet(
        parquet / "genomic-contexts.parquet"
    )
    stages = [
        f"{accession}\t\t\t\t\t\tinitial\t1000\t{', '.join(groups)}\tNR\tNR\t"
        for accession, groups in _ANCESTRY.items()
    ]
    (folder / "gwas-catalog-ancestry.tsv").write_text(
        "\n".join([_TSV_HEADER, *stages]) + "\n", encoding="utf-8"
    )
    lane = root / "gwas_catalog"
    assert gwas_catalog_build.build_snapshot(lane, source=folder) == _DATASET
    return lane


@pytest.fixture
def lane(tmp_path: Path) -> Path:
    return _build_lane(tmp_path / "cache")


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    spec = tmp_path / "spec"
    spec.mkdir()
    return spec


def _variants(spec: Path) -> list[dict[str, str]]:
    with (spec / "variants.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _effects(spec: Path) -> list[GwasEffectRow]:
    rows, errors, _ = load_csv_rows(spec / "gwas_effects.csv", GwasEffectRow, "gwas_effects.csv")
    assert not errors
    return rows


def _licence(spec: Path) -> list[SourceRow]:
    rows, errors, _ = load_csv_rows(sources_path(spec, error=AssertionError), SourceRow, "sources.csv")
    assert not errors
    return rows


def _tree(directory: Path) -> dict[str, str]:
    return {
        str(path.relative_to(directory)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def _linked_ids(rsids: set[str]) -> set[str]:
    """Every association the lane links to one of `rsids`: what the pass must record for them."""
    return {str(a.association_id) for a in _ASSOCIATIONS if set(a.rsids) & rsids}


def _single_ids(rsid: str) -> set[int]:
    return {a.association_id for a in _ASSOCIATIONS if a.rsids == (rsid,)}


# ── a gene ────────────────────────────────────────────────────────────────────────────────────


def test_a_gene_drafts_stubs_inside_it_and_the_pass_writes_their_effects(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, gene="apoe", reference=lane)

    inside = {r for r, g, intergenic, _ in _CONTEXTS if g == "APOE" and intergenic is False}
    drafted = {r for r in inside if any(not a.haplotype and a.rsids == (r,) for a in _ASSOCIATIONS)}
    rows = _variants(spec)
    assert {row["rsid"] for row in rows} == drafted
    for row in rows:
        assert row["gene"] == "APOE", "the lane's spelling, not the author's"
        assert (row["genotype"], row["state"], row["conclusion"]) == (TEMPLATE_PLACEHOLDER,) * 3
        assert not row.get("chrom") and not row.get("alts")
    assert set(result.drawn) == drafted and set(result.drawn.values()) == {"inside"}
    assert result.without_association == sorted(inside - drafted)
    assert result.multi_snp == ["104"]
    assert result.context_unknown == ["rs5555"]
    assert result.dataset == _DATASET

    # One writer for the table: the pass, every association of each handed rsID.
    assert result.handed == sorted(drafted, key=lambda r: int(r[2:]))
    effects = _effects(spec)
    assert {row.association_id for row in effects} == _linked_ids(drafted)
    assert {row.dataset for row in effects} == {_DATASET}
    assert {row.variant_key for row in effects} <= drafted
    ancestry = {row.association_id: row.ancestry for row in effects}
    assert ancestry["103"] == "East Asian, European"

    licence = {(row.source, row.layer): row for row in _licence(spec)}
    assert licence[("gwas_catalog", "annotation")].dataset == _DATASET
    assert licence[("gwas_catalog", "gwas_effect")].dataset == _DATASET
    assert any("cannot be drawn by gene" in note for note in result.notes)
    assert any("haplotype or interaction association(s) drafted nothing" in note for note in result.notes)
    assert any("does not say whether" in note for note in result.notes)
    assert any("no single-variant association left" in note for note in result.notes)
    assert any("never what a genotype means for a person" in note for note in result.notes)
    assert any("recorded every association of each handed rsID" in note for note in result.notes)


def test_lap_two_adds_nothing_anywhere(spec: Path, lane: Path) -> None:
    draft_from_gwas(spec, gene="APOE", reference=lane, include_flank=True)
    before = _tree(spec)
    again = draft_from_gwas(spec, gene="APOE", reference=lane, include_flank=True)
    assert again.added == 0
    assert again.already_present == len(again.drawn)
    assert _tree(spec) == before
    assert any("already carries were not stubbed again" in note for note in again.notes)


def test_the_flank_is_drawn_only_when_asked_and_named(spec: Path, lane: Path) -> None:
    plain = draft_from_gwas(spec, gene="APOE", reference=lane, dry_run=True)
    flank = draft_from_gwas(spec, gene="APOE", reference=lane, include_flank=True, dry_run=True)
    closest = {
        r for r, g, intergenic, near in _CONTEXTS if g == "APOE" and intergenic is True and near is True
    }
    assert not closest & set(plain.drawn)
    assert {r for r, reading in flank.drawn.items() if reading == "flank"} == closest
    assert any("drawn by the flank reading" in note for note in flank.notes)


def test_max_p_reads_the_curated_pair_not_the_underflowed_number(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, gene="APOE", reference=lane, max_p=1e-300, dry_run=True)
    # 101's p_value is 0.0 in the lane and its pair says 3e-493: it passes, the others do not.
    assert set(result.drawn) == {"rs429358"}
    assert result.above_max_p == len(_single_ids("rs7412"))
    assert any("above --max-p" in note for note in result.notes)


def test_a_dry_run_writes_nothing_and_runs_no_pass(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, gene="APOE", reference=lane, dry_run=True)
    assert result.added == len(result.drawn) > 0
    assert result.effects is None and result.handed == []
    assert _tree(spec) == {}
    assert any("would carry the placeholder" in note for note in result.notes)


# ── a trait ───────────────────────────────────────────────────────────────────────────────────


def test_a_trait_matches_its_exact_id_in_any_spelling(spec: Path, lane: Path) -> None:
    spellings = (_LDL, "efo:0004611", f"http://www.ebi.ac.uk/efo/{_LDL}")
    results = [draft_from_gwas(spec, trait=t, reference=lane, dry_run=True) for t in spellings]
    single = {
        r for a in _ASSOCIATIONS if a.trait == _LDL and len(a.rsids) == 1 and not a.haplotype for r in a.rsids
    }
    for result in results:
        assert set(result.drawn) == single
        assert set(result.drawn.values()) == {"trait"}
        assert result.unlinked == sum(1 for a in _ASSOCIATIONS if a.trait == _LDL and not a.rsids)
        assert result.multi_snp == [
            str(a.association_id) for a in _ASSOCIATIONS if a.trait == _LDL and a.interaction
        ]
    assert "rs1111" not in results[0].drawn, "EFO_0004612 is another id, and no hierarchy is read"
    assert any("no ontology hierarchy" in note for note in results[0].notes)
    assert any("name no rsID link and drafted nothing" in note for note in results[0].notes)


def test_a_trait_stub_names_a_gene_only_where_the_variant_lies_in_one(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, trait=_LDL, reference=lane)
    genes = {row["rsid"]: row.get("gene", "") for row in _variants(spec)}
    assert genes["rs429358"] == "APOE" and genes["rs4149056"] == "SLCO1B1"
    assert genes["rs405509"] == "" and genes["rs4444"] == ""
    assert result.no_single_gene == ["rs4444", "rs405509"]
    assert any("leave gene empty" in note for note in result.notes)


def test_an_unstated_p_value_is_withheld_from_max_p_never_passed(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, trait=_LDL, reference=lane, max_p=1e-7, dry_run=True)
    assert "rs4149056" not in result.drawn
    assert result.p_unknown == sum(1 for a in _ASSOCIATIONS if a.trait == _LDL and a.p is None)
    assert any("state no p-value the lane can read" in note for note in result.notes)


def test_over_the_limit_refuses_with_the_count_and_leaves_every_file(spec: Path, lane: Path) -> None:
    (spec / "variants.csv").write_text(
        "rsid,genotype,state,conclusion\nrs999,A/A,risk,kept\n", encoding="utf-8"
    )
    before = _tree(spec)
    wanted = draft_from_gwas(spec, trait=_LDL, reference=lane, dry_run=True).added
    with pytest.raises(
        GwasDraftError, match=f"{wanted} variant\\(s\\) would be drafted, over --max-variants 2"
    ):
        draft_from_gwas(spec, trait=_LDL, reference=lane, max_variants=2)
    assert _tree(spec) == before
    assert DEFAULT_MAX_VARIANTS == 200


# ── what the module already names ─────────────────────────────────────────────────────────────


def test_an_rsid_the_module_names_is_reported_and_not_added(spec: Path, lane: Path) -> None:
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        "rs7412,19,44908822,C,T,C/T,risk,authored,APOE\n",
        encoding="utf-8",
    )
    (spec / "haplotypes.csv").write_text(
        "haplotype_name,rsid,allele,gene\ne4,rs429358,C,APOE\n", encoding="utf-8"
    )
    result = draft_from_gwas(spec, gene="APOE", reference=lane)
    rows = _variants(spec)
    assert [row["rsid"] for row in rows] == ["rs7412"], "the authored row stays alone, its cells untouched"
    assert rows[0]["conclusion"] == "authored"
    assert result.already_present == 1
    assert result.named_elsewhere == ["rs429358"]
    assert set(result.handed) == {"rs429358", "rs7412"}
    assert any("another table of this module already names" in note for note in result.notes)


def test_the_stubs_do_not_compile(spec: Path, lane: Path) -> None:
    draft_from_gwas(spec, gene="APOE", reference=lane)
    validation = validate_spec(spec)
    assert not validation.valid
    assert any("placeholder" in error for error in validation.errors)


def test_filled_stubs_give_a_module_wide_pass_the_rows_the_draft_wrote(spec: Path, lane: Path) -> None:
    draft_from_gwas(spec, gene="APOE", reference=lane)
    drafted = {row.association_id: row.model_dump(exclude={"fetched_at"}) for row in _effects(spec)}
    rows = _variants(spec)
    for row in rows:
        row.update(genotype="C/C", state="risk", conclusion="filled by a person")
    with (spec / "variants.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Regenerated from scratch, so the merge cannot hide a different `variant_key` behind an id.
    (spec / "gwas_effects.csv").unlink()
    enrich_gwas(spec, offline=True, gwas_catalog_cache=lane)
    enriched = {row.association_id: row.model_dump(exclude={"fetched_at"}) for row in _effects(spec)}
    assert enriched == drafted


def test_the_licence_row_commits_with_the_stubs_or_neither_lands(
    spec: Path, lane: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(*args: object, **kwargs: object) -> None:
        raise GwasDraftError("licence write refused")

    monkeypatch.setattr(drafting, "record_source_terms", refused)
    with pytest.raises(GwasDraftError, match="licence write refused"):
        draft_from_gwas(spec, gene="APOE", reference=lane)
    assert not (spec / "variants.csv").exists()
    assert not (spec / "gwas_effects.csv").exists()


def test_the_licence_row_is_refused_before_any_stub(spec: Path, lane: Path) -> None:
    (spec / "sources.csv").write_text("source,layer\n<<REPLACE>>,annotation\n", encoding="utf-8")
    before = _tree(spec)
    with pytest.raises(GwasDraftError):
        draft_from_gwas(spec, gene="APOE", reference=lane)
    assert _tree(spec) == before


# ── the lane ──────────────────────────────────────────────────────────────────────────────────


def test_no_lane_is_nobody_asked(spec: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JUST_DNA_GWAS_CATALOG_CACHE", str(tmp_path / "absent"))
    monkeypatch.setenv("JUST_DNA_PIPELINES_CACHE_DIR", str(tmp_path / "base"))
    with pytest.raises(GwasDraftError, match="Nobody-asked is not the Catalog holding nothing"):
        draft_from_gwas(spec, gene="APOE")
    assert _tree(spec) == {}


def test_a_lane_without_its_contexts_file_cannot_answer_a_gene(spec: Path, lane: Path) -> None:
    (lane / "data" / "genomic-contexts.parquet").unlink()
    with pytest.raises(GwasDraftError, match="has no genomic-contexts.parquet"):
        draft_from_gwas(spec, gene="APOE", reference=lane)


def test_a_lane_whose_record_disagrees_with_its_file_refuses_naming_the_reason(
    spec: Path, lane: Path
) -> None:
    """RM607's reader decides what a lane is; the draft refuses with its reason and writes nothing."""
    record = lane / "release.json"
    stated = json.loads(record.read_text(encoding="utf-8"))
    stated["row_counts"]["associations.parquet"] += 1
    record.write_text(json.dumps(stated), encoding="utf-8")
    with pytest.raises(GwasDraftError, match="cannot answer.*associations.parquet holds .* row\\(s\\)"):
        draft_from_gwas(spec, gene="APOE", reference=lane)
    assert _tree(spec) == {}


def test_the_draft_names_the_release_the_lane_records(lane: Path, spec: Path) -> None:
    release = read_release(lane)
    assert release is not None and release.dataset == _DATASET
    assert draft_from_gwas(spec, gene="APOE", reference=lane, dry_run=True).dataset == release.dataset


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({}, "exactly one of --gene and --trait"),
        ({"gene": "APOE", "trait": _LDL}, "exactly one of --gene and --trait"),
        ({"trait": _LDL, "include_flank": True}, "needs --gene"),
        ({"gene": "APOE", "max_p": 0.0}, "must be a p-value"),
        ({"gene": "APOE", "max_variants": 0}, "at least 1"),
        ({"trait": "LDL cholesterol"}, "one ontology id"),
    ],
)
def test_a_malformed_query_refuses(spec: Path, lane: Path, kwargs: dict[str, object], message: str) -> None:
    with pytest.raises(GwasDraftError, match=message):
        draft_from_gwas(spec, reference=lane, **kwargs)  # type: ignore[arg-type]


def test_the_provider_matches_on_rsid_alone() -> None:
    assert DRAFT_PROVIDERS["gwas_catalog"].match_on == ("rsid",)


# ── the pass's explicit subjects ──────────────────────────────────────────────────────────────


def test_explicit_rsids_never_read_the_module(spec: Path, lane: Path) -> None:
    (spec / "variants.csv").write_text(
        f"rsid,genotype,state,conclusion\nrs429358,{TEMPLATE_PLACEHOLDER},{TEMPLATE_PLACEHOLDER},{TEMPLATE_PLACEHOLDER}\n",
        encoding="utf-8",
    )
    with pytest.raises(GwasError, match="variants.csv is invalid"):
        enrich_gwas(spec, offline=True, gwas_catalog_cache=lane)
    result = enrich_gwas(spec, offline=True, gwas_catalog_cache=lane, rsids=["RS429358"])
    assert {row.association_id for row in result.rows} == _linked_ids({"rs429358"})
    assert {row.variant_key for row in result.rows} == {"rs429358"}


def test_an_empty_explicit_list_asks_for_nothing(spec: Path, lane: Path) -> None:
    result = enrich_gwas(spec, offline=True, gwas_catalog_cache=lane, rsids=[])
    assert result.rows == [] and result.covered == [] and result.missing == []
    assert not (spec / "gwas_effects.csv").exists()


def test_an_explicit_value_that_is_not_an_rsid_refuses(spec: Path, lane: Path) -> None:
    with pytest.raises(GwasError, match="explicit GWAS subjects"):
        enrich_gwas(spec, offline=True, gwas_catalog_cache=lane, rsids=["chr11:10407656"])


def test_the_lane_directory_is_an_offline_knob_only(spec: Path, lane: Path) -> None:
    with pytest.raises(GwasError, match="the online pass and an injected client never read it"):
        enrich_gwas(spec, gwas_catalog_cache=lane, rsids=["rs429358"])
    client = gwas.GwasCatalogClient()
    try:
        with pytest.raises(GwasError, match="the online pass and an injected client never read it"):
            enrich_gwas(spec, offline=True, client=client, gwas_catalog_cache=lane, rsids=[])
    finally:
        client.close()


def test_a_lane_flag_naming_no_lane_says_which_directory(spec: Path, tmp_path: Path) -> None:
    empty = tmp_path / "not_a_lane"
    empty.mkdir()
    with pytest.raises(
        GwasDraftError, match=f"no GWAS Catalog lane at {empty}: it holds no readable payload"
    ):
        draft_from_gwas(spec, gene="APOE", reference=empty)
    assert _tree(spec) == {}


# ── the command ───────────────────────────────────────────────────────────────────────────────


def test_the_command_drafts_and_reports(spec: Path, lane: Path) -> None:
    result = CliRunner().invoke(app, ["draft-gwas", str(spec), "--gene", "APOE", "--lane", str(lane)])
    assert result.exit_code == 0, result.output
    stubs = len(_variants(spec))
    assert f"added {stubs} stub(s), 0 already in variants.csv" in result.output
    effects = _effects(spec)
    assert f"gwas: {len(effects)} row(s)" in result.output


def test_the_command_names_the_nearest_gene_only_in_the_flank_note(spec: Path, tmp_path: Path) -> None:
    lane = _build_slice(tmp_path / "cache")
    gene = "H4C3"
    closest = {
        row["rs_id"]
        for row in _asset("genomic-contexts.json")
        if row["source"] == "Ensembl"
        and row["gene"]["gene_name"] == gene
        and row["is_intergenic"] is True
        and row["is_closest_gene"] is True
    }
    assert closest
    run = CliRunner().invoke(
        app, ["draft-gwas", str(spec), "--gene", gene, "--include-flank", "--lane", str(lane)]
    )
    assert run.exit_code == 0, run.output
    assert f"between genes with {gene} the closest" in run.output
    assert {row.variant_key for row in _effects(spec)} == closest
    assert {row["rsid"]: row["gene"] for row in _variants(spec)} == dict.fromkeys(closest, "")


def test_the_command_refuses_over_the_limit(spec: Path, lane: Path) -> None:
    result = CliRunner().invoke(
        app, ["draft-gwas", str(spec), "--trait", _LDL, "--lane", str(lane), "--max-variants", "1"]
    )
    assert result.exit_code == 1
    assert "over --max-variants 1" in result.output
    assert _tree(spec) == {}


def test_only_a_stub_written_now_is_reported_as_leaving_gene_empty(spec: Path, lane: Path) -> None:
    draft_from_gwas(spec, gene="APOE", reference=lane, include_flank=True)
    result = draft_from_gwas(spec, trait=_LDL, reference=lane)
    carried = {row["rsid"]: row.get("gene", "") for row in _variants(spec)}
    assert carried["rs405509"] == "", "the flank draft's empty cell is kept"
    assert carried["rs429358"] == "APOE", "an inside stub still names its gene"
    assert result.no_single_gene == ["rs4444"]


def test_a_bare_position_snp_row_makes_an_association_multi_snp(spec: Path, lane: Path) -> None:
    result = draft_from_gwas(spec, gene="MIXED", reference=lane, dry_run=True)
    assert result.drawn == {}
    assert result.multi_snp == [str(a.association_id) for a in _ASSOCIATIONS if a.bare_snp]


def test_a_lane_read_that_fails_refuses_before_any_stub(
    spec: Path, lane: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every read the draft makes precedes the first write, so a lane that fails mid-draft moves nothing."""

    def unreadable(*args: object, **kwargs: object) -> None:
        raise GwasCatalogLaneError("The gwas_catalog lane's associations could not be read: torn page")

    monkeypatch.setattr("just_dna_enricher.gwas_draft.read_association_links", unreadable)
    with pytest.raises(GwasDraftError, match="cannot answer, so nothing was drafted: .*torn page"):
        draft_from_gwas(spec, gene="APOE", reference=lane)
    assert _tree(spec) == {}


def test_a_pass_that_asked_nobody_fails_the_run_and_lap_two_asks_again(
    spec: Path, lane: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pass reads after the stubs commit; a skipped pass is a failed run, never zero effects."""

    def gone(*args: object, **kwargs: object) -> None:
        raise GwasCatalogLaneError("The gwas_catalog lane at X has no associations.parquet")

    with monkeypatch.context() as patched:
        patched.setattr(gwas._LaneClient, "reading", gone)
        first = draft_from_gwas(spec, gene="APOE", reference=lane)
    assert first.added > 0 and first.effects is None
    assert first.effects_error is not None and "has no associations.parquet" in first.effects_error
    assert not (spec / "gwas_effects.csv").exists()
    assert any("the gwas pass then failed" in note for note in first.notes)

    second = draft_from_gwas(spec, gene="APOE", reference=lane)
    assert second.added == 0 and second.effects_error is None
    assert second.handed == first.handed
    assert {row.association_id for row in _effects(spec)} == _linked_ids(set(second.handed))


# ── one reader, one shape ─────────────────────────────────────────────────────────────────────


def test_a_draft_writes_the_rows_gwas_offline_writes_alone(tmp_path: Path) -> None:
    """On the real slice: the draft's effects are the offline pass's, byte for byte bar `fetched_at`.

    HFE draws rs1800562, whose associations carry the two cells a second reader got wrong: 35793892's
    Float32 odds ratio (read as its shortest decimal) and 17836's two traits. 19317440 names rs1800562
    in its risk-allele text but links rs1408272, so neither route may record it.
    """
    lane = _build_slice(tmp_path / "cache")
    drafted_spec = tmp_path / "drafted"
    drafted_spec.mkdir()
    drafted = draft_from_gwas(drafted_spec, gene="HFE", reference=lane)
    assert drafted.handed == ["rs1800562"] and drafted.effects is not None
    assert drafted.effects.requests_made == 0

    alone = tmp_path / "alone"
    alone.mkdir()
    (alone / "variants.csv").write_text(
        "rsid,genotype,state,conclusion,gene\nrs1800562,A/A,risk,authored,HFE\n", encoding="utf-8"
    )
    passed = enrich_gwas(alone, offline=True, gwas_catalog_cache=lane)
    assert passed.requests_made == 0

    def rows(spec: Path) -> list[dict[str, object]]:
        return [row.model_dump(exclude={"fetched_at"}) for row in _effects(spec)]

    assert rows(drafted_spec) == rows(alone)
    ids = {row["association_id"] for row in rows(alone)}
    assert {"35793892", "17836"} <= ids and "19317440" not in ids


def test_a_flank_hit_left_without_an_association_is_not_said_to_lie_in_the_gene(
    spec: Path, lane: Path
) -> None:
    """RM704's residual: a flank rsID lies between genes with this one closest, so the note says so."""
    result = draft_from_gwas(
        spec, gene="APOE", reference=lane, include_flank=True, max_p=1e-300, dry_run=True
    )
    closest = {
        r for r, g, intergenic, near in _CONTEXTS if g == "APOE" and intergenic is True and near is True
    }
    assert closest and set(result.without_association_flank) == closest & set(result.without_association)
    [note] = [n for n in result.notes if "no single-variant association left" in n]
    assert f"have it as their closest gene ({len(result.without_association_flank)} of them)" in note
    plain = draft_from_gwas(spec, gene="APOE", reference=lane, max_p=1e-300, dry_run=True)
    [note] = [n for n in plain.notes if "no single-variant association left" in n]
    assert "rsID(s) lie in APOE but" in note and not plain.without_association_flank
