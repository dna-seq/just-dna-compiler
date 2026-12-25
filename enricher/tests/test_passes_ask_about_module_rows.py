"""RM572: the passes that read `resolution.csv` as the module's own loci ask about no other row.

`enrich` keeps a hand-placed row of a variant no table names any more (RM569), and a study's LD proxy has a
row for the compiler's allele check alone (RM331). Neither is a locus of the module, so a pass that asks its
source about one spends a request and writes a fact row the compile calls an orphan. Each pass runs here
over a real example with a stand-in for its source, and what it asked is read off that stand-in.
"""

import ast
import csv
import json
import shutil
from collections.abc import Callable
from pathlib import Path

import httpx
import polars as pl
import pytest
from just_dna_compiler.compiler import load_csv_rows, load_spec_variants, validate_spec
from just_dna_enricher.assertions import ClinicalAssertionError, enrich_clinical_assertions
from just_dna_enricher.enrich import EnrichmentError
from just_dna_enricher.enrich import subjects as subjects_module
from just_dna_enricher.enrich.subjects import module_resolution_rows, study_proxy_rsids
from just_dna_enricher.frequencies import FrequencyEnrichmentError, enrich_frequencies
from just_dna_enricher.gnomad import GnomadClient
from just_dna_enricher.licensing import sidecar_path
from just_dna_enricher.net import PacingGate
from just_dna_enricher.opentargets import OpenTargetsError, enrich_opentargets
from just_dna_format.resolution import ResolutionRow
from just_dna_format.sources import SourceRow

_ROOT = Path(__file__).resolve().parents[2]
_EXAMPLES = _ROOT / "reference_examples"
_SLICE = _ROOT / "assets" / "opentargets_slice"
_ALL = sorted(p.parent.name for p in _EXAMPLES.glob("*/resolution.csv"))

#: TOMM40 rs2075650, GRCh38 19:44892362 A>G: in the Open Targets slice, and in no table of the HFE example.
_LEFT = {
    "variant_key": "rs2075650",
    "rsid": "rs2075650",
    "chrom": "19",
    "start": "44892362",
    "ref": "A",
    "alts": "G",
    "genome_build": "GRCh38",
    "locus_index": "0",
    "source": "manual",
    "status": "resolved",
}
#: The same, as `enrich` writes a study's LD proxy.
_PROXY = _LEFT | {"source": "ensembl"}


_OPENTARGETS_TABLES = ("locus_to_gene.csv", "colocalisations.csv", "consequences.csv")


def _append(path: Path, row: dict[str, str]) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle))
    with path.open("a", newline="", encoding="utf-8") as handle:
        csv.DictWriter(handle, header, extrasaction="ignore").writerow(dict.fromkeys(header, "") | row)


def _hfe(tmp_path: Path) -> Path:
    spec = tmp_path / "hfe"
    shutil.copytree(_EXAMPLES / "hfe_hemochromatosis", spec)
    return spec


def _name_as_proxy(spec: Path) -> None:
    """Make `_LEFT`'s rsID the LD proxy of the module's first study."""
    path = spec / "studies.csv"
    studies = pl.read_csv(path, infer_schema=False)
    if "proxy_rsid" not in studies.columns:
        studies = studies.with_columns(pl.lit(None, dtype=pl.String).alias("proxy_rsid"))
    first = pl.int_range(pl.len()) == 0
    studies.with_columns(
        pl.when(first).then(pl.lit(_LEFT["rsid"])).otherwise(pl.col("proxy_rsid")).alias("proxy_rsid")
    ).write_csv(path)


def _rows(spec: Path) -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    return rows


# ── what each pass asked its source ──────────────────────────────────────────────────────────────


def _asked_gnomad(spec: Path, _tmp: Path, write: bool = False) -> set[int]:
    asked: set[int] = set()

    def respond(request: httpx.Request) -> httpx.Response:
        lines = [ln for ln in json.loads(request.content)["query"].splitlines() if "variant(" in ln]
        asked.update(int(line.split('"')[1].split("-")[1]) for line in lines)
        return httpx.Response(200, json={"data": {f"v{i}": None for i in range(len(lines))}})

    client = GnomadClient(gate=PacingGate(0), _client=httpx.Client(transport=httpx.MockTransport(respond)))
    enrich_frequencies(spec, client=client, write=write)
    return asked


def _asked_clinvar(spec: Path, tmp: Path, write: bool = False) -> set[int]:
    """Every allele of the table is in the snapshot, so the rows that come back are the rows asked about."""
    data = tmp / "clinvar" / "data"
    data.mkdir(parents=True, exist_ok=True)
    text = ("rsid", "gene", "genes", "clin_sig", "clin_sig_raw", "review_status", "condition")
    records = [
        {
            "chrom": r.chrom,
            "start": r.start,
            "ref": r.ref,
            "alt": alt,
            "variation_id": str(n),
            "allele_id": "1",
        }
        | dict.fromkeys(text, "pathogenic")
        | {"review_stars": 1, "molecular_consequence": None, "variant_type": None, "origin": None}
        for n, r in enumerate(_rows(spec))
        if r.start is not None
        for alt in (r.alts or "").split(",")
        if alt
    ]
    pl.DataFrame(records).write_parquet(data / "chr.parquet")
    (tmp / "clinvar" / "release.json").write_text(
        json.dumps({"clinvar_file_date": "2026-06-27", "record_count": len(records)}), encoding="utf-8"
    )
    result = enrich_clinical_assertions(
        spec, clinvar_cache=tmp / "clinvar", offline=True, download=False, write=write
    )
    return {row.start for row in result.rows if row.start is not None}


def _asked_opentargets(spec: Path, _tmp: Path, write: bool = False) -> set[int]:
    result = enrich_opentargets(spec, snapshot=_SLICE, write=write)
    places = {row.variant_key: row.start for row in _rows(spec)}
    return {start for key in result.asked if (start := places[key]) is not None}


_PASSES = pytest.mark.parametrize("asked_by", [_asked_gnomad, _asked_clinvar, _asked_opentargets])
_Asked = Callable[..., set[int]]


@_PASSES
def test_a_kept_hand_placement_no_table_names_is_not_asked_about(tmp_path: Path, asked_by: _Asked) -> None:
    spec = _hfe(tmp_path)
    own = {row.start for row in _rows(spec) if row.start is not None and row.alts}
    _append(spec / "resolution.csv", _LEFT)
    assert asked_by(spec, tmp_path) == own


@_PASSES
def test_a_study_proxy_is_not_asked_about(tmp_path: Path, asked_by: _Asked) -> None:
    spec = _hfe(tmp_path)
    own = {row.start for row in _rows(spec) if row.start is not None and row.alts}
    _append(spec / "resolution.csv", _PROXY)
    _name_as_proxy(spec)
    assert study_proxy_rsids(spec) == {_LEFT["rsid"]}
    assert asked_by(spec, tmp_path) == own


@_PASSES
def test_a_rejected_variant_row_withholds_the_filter(tmp_path: Path, asked_by: _Asked) -> None:
    """A row that did not load names a variant nobody can read, so which rows are left over is unknown: the
    pass asks about every row, as before, rather than quietly leaving the rejected row's variant out."""
    spec = _hfe(tmp_path)
    _append(spec / "resolution.csv", _LEFT)
    _append(spec / "variants.csv", {"rsid": _LEFT["rsid"], "genotype": "not a genotype"})
    _variants, errors, _ = load_spec_variants(spec)
    assert errors
    assert int(_LEFT["start"]) in asked_by(spec, tmp_path)


@pytest.mark.parametrize(
    ("asked_by", "table"),
    [
        (_asked_gnomad, "frequencies.csv"),
        (_asked_clinvar, "clinical_assertions.csv"),
        *((_asked_opentargets, table) for table in _OPENTARGETS_TABLES),
    ],
)
def test_a_fact_row_written_before_the_variant_left_stays(
    tmp_path: Path, asked_by: _Asked, table: str
) -> None:
    """Not asking is not an answer, so it removes nothing (`@rederive-never-shortens`); the validator names
    the row in every one of these tables (RM573 for the Open Targets three)."""

    def about_it() -> list[str]:
        lines = (spec / table).read_text(encoding="utf-8").splitlines()
        return [line for line in lines if _LEFT["start"] in line or _LEFT["rsid"] in line]

    spec = _hfe(tmp_path)
    without = (spec / "variants.csv").read_bytes()
    _append(spec / "resolution.csv", _LEFT)
    claim = {
        "rsid": _LEFT["rsid"],
        "genotype": "A/G",
        "state": "neutral",
        "conclusion": "Named, then removed.",
    }
    _append(spec / "variants.csv", claim)
    asked_by(spec, tmp_path, write=True)
    written = about_it()
    assert written

    (spec / "variants.csv").write_bytes(without)
    asked_by(spec, tmp_path, write=True)
    assert about_it() == written
    said = [w for w in validate_spec(spec).warnings if w.startswith(table)]
    assert any(_LEFT["start"] in w or _LEFT["rsid"] in w for w in said), said


def test_a_kept_open_targets_row_withholds_the_tables_release_until_it_is_deleted(tmp_path: Path) -> None:
    """RM373's rule, reached by a module enriched before RM572: its rows about an LD proxy are answered by no
    later run, so which release they are from is unknown. Deleting them brings the label back."""

    def labels() -> set[str | None]:
        path = sidecar_path(spec, "sources.csv", error=RuntimeError)
        rows, errors, _ = load_csv_rows(path, SourceRow, path.name)
        assert not errors
        layers = {"locus_to_gene", "colocalisation", "consequence"}
        found = {r.layer: r.dataset for r in rows if r.layer in layers}
        assert set(found) == layers
        return set(found.values())

    spec = _hfe(tmp_path)
    without = (spec / "variants.csv").read_bytes()
    _append(spec / "resolution.csv", _PROXY)
    claim = {
        "rsid": _LEFT["rsid"],
        "genotype": "A/G",
        "state": "neutral",
        "conclusion": "Named, then removed.",
    }
    _append(spec / "variants.csv", claim)
    enrich_opentargets(spec, snapshot=_SLICE)
    (release,) = labels()
    assert release is not None

    (spec / "variants.csv").write_bytes(without)
    _name_as_proxy(spec)
    enrich_opentargets(spec, snapshot=_SLICE)
    assert labels() == {None}

    for table in _OPENTARGETS_TABLES:
        kept = pl.read_csv(spec / table, infer_schema=False).filter(pl.col("variant_key") != _LEFT["rsid"])
        kept.write_csv(spec / table)
    enrich_opentargets(spec, snapshot=_SLICE)
    assert labels() == {release}


# ── the rule, held to the two that already judge it ──────────────────────────────────────────────


@pytest.mark.parametrize("example", _ALL)
def test_what_is_left_out_is_what_the_validator_names_and_the_proxies(example: str, tmp_path: Path) -> None:
    """The other side is the compiler's finding over its own roster of tables, not this package's collector,
    so a table one of them learns to read and the other does not turns this red."""
    spec = tmp_path / example
    shutil.copytree(_EXAMPLES / example, spec)
    its_own = {r.variant_key for r in _rows(spec)}  # two examples do name rs2075650
    _append(spec / "resolution.csv", _LEFT)
    rows = _rows(spec)
    asked = module_resolution_rows(spec, rows)
    assert asked == [r for r in rows if r in asked], "the order given"
    left_out = {r.variant_key for r in rows} - {r.variant_key for r in asked}

    named: set[str] = set()
    for finding in validate_spec(spec).warnings:
        if finding.startswith("resolution.csv places"):
            named |= set(ast.literal_eval(finding[finding.index("[") : finding.index("]") + 1]))
    assert named == {_LEFT["variant_key"]} - its_own
    assert left_out == named | (study_proxy_rsids(spec) & {r.variant_key for r in rows})


#: Every file of the package that loads `resolution.csv`, and what it does with a row that is no locus of the
#: module. A new reader has to say which it is.
_READERS = {
    "alphagenome_check.py": "looks a placement up by a module variant's key",
    "assertions.py": "asks about module_resolution_rows",
    "frequencies.py": "asks about module_resolution_rows; places model terms through every row",
    "gwas_sumstats.py": "asks about module_resolution_rows",
    "opentargets.py": "asks about module_resolution_rows",
    "enrich/orchestration.py": "keeps or drops it by name (`_leftovers`) and reads it in no check",
    "cli/authoring_commands.py": "`vrs mint` stamps the file's own rows and writes no fact about a variant",
    "civic_citations.py": "starts from variants.csv and looks each variant up",
    "identifiers.py": "looks a chromosome up by a module variant's key",
    "ld_pairs.py": "looks a study lead's rsID up by its place",
    "litvar.py": "skips a row whose rsID no table names",
}


def test_every_reader_of_the_table_is_accounted_for() -> None:
    package = Path(subjects_module.__file__).parents[1]
    readers = {
        str(path.relative_to(package))
        for path in package.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call)
        and ast.unparse(node.func) != "cell_key"  # keys one cell, reads no file
        and any(isinstance(arg, ast.Name) and arg.id == "ResolutionRow" for arg in node.args)
    }
    assert readers == set(_READERS)
    filtered = {name for name in readers if "module_resolution_rows(" in (package / name).read_text("utf-8")}
    assert filtered == {name for name, why in _READERS.items() if "module_resolution_rows" in why}


def test_a_module_naming_no_variant_at_all_keeps_its_rows(tmp_path: Path) -> None:
    """Nothing to compare with, so nothing is judged: the compiler's fact checks withhold there too."""
    (tmp_path / "resolution.csv").write_text(",".join(_LEFT) + "\n", encoding="utf-8")
    _append(tmp_path / "resolution.csv", _LEFT)
    rows = _rows(tmp_path)
    assert rows and module_resolution_rows(tmp_path, rows) == rows


def test_a_hand_placement_still_places_a_catalog_term(tmp_path: Path) -> None:
    """A Catalog score term is no subject of the module, yet the table is where an rsID-only one finds its
    coordinate. The filter is on what is asked about; the lookup reads the whole table."""
    spec = _hfe(tmp_path)
    _append(spec / "resolution.csv", _LEFT)
    term = {
        "pgs_id": "PGS000001",
        "rsid": _LEFT["rsid"],
        "effect_allele": "G",
        "other_allele": "A",
        "effect_allele_frequency": "0.14",
        "coefficient": "1",
        "source": "pgs_catalog:PGS000001",
        "source_build": "GRCh38",
    }
    (spec / "catalog_score_terms.csv").write_text(",".join(term) + "\n", encoding="utf-8")
    _append(spec / "catalog_score_terms.csv", term)
    assert int(_LEFT["start"]) in _asked_gnomad(spec, tmp_path)


@pytest.mark.parametrize(
    ("asked_by", "error"),
    [
        (_asked_gnomad, FrequencyEnrichmentError),
        (_asked_clinvar, ClinicalAssertionError),
        (_asked_opentargets, OpenTargetsError),
    ],
)
def test_an_unreadable_locus_table_is_the_passs_own_error(
    tmp_path: Path, asked_by: _Asked, error: type[Exception]
) -> None:
    spec = _hfe(tmp_path)
    (spec / "haplotypes.csv").write_text("gene,haplotype_name,rsid\nHFE,*2,not-an-rsid\n", encoding="utf-8")
    with pytest.raises(error, match=r"haplotypes\.csv is invalid") as raised:
        asked_by(spec, tmp_path)
    assert not isinstance(raised.value, EnrichmentError)
