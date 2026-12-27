"""RM607: the `gwas_catalog` lane, and the `gwas` pass answering from it under `--offline`.

**The fixture is cut from the real release, not modelled on it** (`assets/gwas_catalog_slice/`):

* `parquet_associations.json`: ten rows of `releases/2026/11/19/experimental/parquet/associations.parquet`,
  every column, read on 2026-12-24 by HTTP range requests over the file's first and last row groups.
  The Float32 columns (`or_per_copy_num`, `ci_lower`, `ci_upper`) are stored as their shortest decimals
  and written back as Float32 by `release_tree`, so the build sees the export's own bytes.
* `api_associations.json`: the same ten associations as REST v2 served them the same day, verbatim.
  The two forms differ as the probe recorded: v2 omits null keys, serves a single `_links.snp` as an
  object, and orders multi-trait `efo_traits` differently (17836 and 34656695).
* `api_ancestries.json`: v2's `/studies/<accession>/ancestries` for the ten studies, trimmed to the keys
  the pass reads, and `gwas-catalog-ancestry.tsv` the same stages in the real TSV's twelve columns. One
  stage is **constructed**: GCST006926's replication `European, Other (Australia, New Zealand)`, so the
  comma inside parentheses is exercised; no study in the slice publishes one.
* `genomic-contexts.json`: rs7772063's contexts from the contexts file's first row group, and
  rs1800562's from v2's `/genomic-contexts` (whose ids are null), Ensembl and NCBI rows both.

The ten carry what the probe's comparison did not: a haplotype (34656695, nine SNPs, two traits), an
interaction (35787921), a row whose risk-allele text names another rsID than the one it links
(19317440 names rs1800562, links rs1408272: the merged-rsID shape) and a bare-position row (229824788).
"""

import copy
import json
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import duckdb
import httpx
import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, load_csv_rows, reverse_module
from just_dna_enricher import gwas, gwas_catalog, gwas_catalog_build
from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.cli import app
from just_dna_enricher.gwas import DEFAULT_GWAS_ENDPOINT, GwasCatalogClient, GwasError, enrich_gwas
from just_dna_enricher.gwas_catalog import (
    CONTEXT_COLUMNS,
    GwasCatalogLaneError,
    open_gwas_catalog,
    read_associations,
    read_gene_contexts,
)
from just_dna_enricher.key_compare import EXACT, KEY_COMPARES, lane_compare
from just_dna_enricher.licensing import SourceTerms, sources_path
from just_dna_enricher.net import PacingGate
from just_dna_enricher.upload import (
    SnapshotNotPublishable,
    plan_reference_snapshot,
    publish_reference_snapshot,
)
from just_dna_format.gwas import GwasEffectRow
from just_dna_format.integrity import gwas_effect_signature, sha256_file
from just_dna_format.keys import key_curie, key_rsid
from just_dna_format.snapshot import SNAPSHOT_LICENSE_FILENAME, read_release
from typer.testing import CliRunner

from enricher.tests.test_cache_pull_follows_the_hub import _Hub
from enricher.tests.test_gwas import _YAML, _page
from enricher.tests.test_rebuild_route_lanes_publish_alone import _Api

_ASSET = Path(__file__).resolve().parents[2] / "assets" / "gwas_catalog_slice"
PIN = "2026-11-19"
_LABEL = f"gwas_catalog_{PIN}"
_LANE_VAR = "JUST_DNA_GWAS_CATALOG_CACHE"

_STRUCT_HREF = pl.Struct({"href": pl.String})
_TRAIT = pl.Struct({"efo_id": pl.String, "efo_trait": pl.String})
#: The experimental export's schema, column for column, as the 2026-11-19 footer states it.
ASSOCIATIONS_SCHEMA = pl.Schema(
    {
        "association_id": pl.Int64,
        "risk_frequency": pl.String,
        "pvalue_description": pl.String,
        "pvalue_mantissa": pl.Int32,
        "pvalue_exponent": pl.Int32,
        "multi_snp_haplotype": pl.Boolean,
        "snp_interaction": pl.Boolean,
        "range": pl.String,
        "or_per_copy_num": pl.Float32,
        "or_value": pl.String,
        "beta": pl.String,
        "ci_lower": pl.Float32,
        "ci_upper": pl.Float32,
        "accession_id": pl.String,
        "pubmed_id": pl.String,
        "first_author": pl.String,
        "snp_effect_allele": pl.List(pl.String),
        "snp_allele": pl.List(pl.Struct({"rs_id": pl.String, "effect_allele": pl.String})),
        "mapped_genes": pl.List(pl.String),
        "locations": pl.List(pl.String),
        "reported_trait": pl.List(pl.String),
        "efo_traits": pl.List(_TRAIT),
        "bg_efo_traits": pl.List(_TRAIT),
        "_links": pl.Struct({"self": _STRUCT_HREF, "loci": _STRUCT_HREF, "snp": pl.List(_STRUCT_HREF)}),
        "p_value": pl.Float64,
    }
)
#: `genomic-contexts.parquet`'s schema, from the same footer.
CONTEXTS_SCHEMA = pl.Schema(
    {
        "genomic_context_id": pl.Int64,
        "rs_id": pl.String,
        "is_upstream": pl.Boolean,
        "is_downstream": pl.Boolean,
        "is_intergenic": pl.Boolean,
        "is_closest_gene": pl.Boolean,
        "distance": pl.Int64,
        "source": pl.String,
        "mapping_method": pl.String,
        "gene": pl.Struct(
            {
                "gene_name": pl.String,
                "ensembl_gene_ids": pl.List(pl.String),
                "entrez_gene_ids": pl.List(pl.String),
            }
        ),
        "location": pl.Struct(
            {
                "chromosome_name": pl.String,
                "chromosome_position": pl.Int32,
                "region": pl.Struct({"name": pl.String}),
            }
        ),
        "_links": pl.Struct({"self": _STRUCT_HREF}),
    }
)

#: Each fixture case, the rsID a module would name for it.
_HAPLOTYPE, _INTERACTION, _MERGED, _MULTI_TRAIT, _FLOAT32 = 34656695, 35787921, 19317440, 17836, 35793892
_RSIDS = ("rs1800562", "rs1799945", "rs1408272", "rs10066908", "rs4793773", "rs362535", "rs111033563")


def _asset(name: str) -> list[dict]:
    return json.loads((_ASSET / name).read_text())


def release_tree(root: Path, pin: str = PIN) -> Path:
    """`root/YYYY/MM/DD/` laid out as EBI publishes a release, written from the fixture."""
    folder = root.joinpath(*pin.split("-"))
    parquet = folder / "experimental" / "parquet"
    parquet.mkdir(parents=True)
    pl.DataFrame(_asset("parquet_associations.json"), schema=ASSOCIATIONS_SCHEMA).write_parquet(
        parquet / "associations.parquet"
    )
    pl.DataFrame(_asset("genomic-contexts.json"), schema=CONTEXTS_SCHEMA).write_parquet(
        parquet / "genomic-contexts.parquet"
    )
    (folder / "gwas-catalog-ancestry.tsv").write_bytes((_ASSET / "gwas-catalog-ancestry.tsv").read_bytes())
    return folder


def _build(root: Path) -> Path:
    out = root / "gwas_catalog"
    run = CliRunner().invoke(
        app, ["gwas-catalog-build", "--source", str(release_tree(root)), "--out", str(out)]
    )
    assert run.exit_code == 0, (run.output, run.exception)
    return out


def _spec(root: Path, rsids: tuple[str, ...] = _RSIDS) -> Path:
    spec = root / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML)
    lines = ["rsid,genotype,state,conclusion"] + [f"{rsid},A/A,risk,fixture" for rsid in rsids]
    (spec / "variants.csv").write_text("\n".join(lines) + "\n")
    return spec


def _links_rsid(record: dict, rsid: str) -> bool:
    snp = record["_links"]["snp"]
    return any(link["href"].rsplit("/", 1)[1] == rsid for link in (snp if isinstance(snp, list) else [snp]))


def _api_client(calls: list[str] | None = None) -> GwasCatalogClient:
    """A real `GwasCatalogClient` over the fixture's v2 answers: `rs_id=` matches the linked SNP, as v2 does."""
    records = _asset("api_associations.json")
    ancestries = json.loads((_ASSET / "api_ancestries.json").read_text())

    def handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(request.url.path)
        path = request.url.path
        if path.endswith("/stats"):
            return httpx.Response(200, json={"date": PIN})
        if path.endswith("/associations"):
            rsid = request.url.params["rs_id"]
            return httpx.Response(200, json=_page([r for r in records if _links_rsid(r, rsid)])(request))
        if path.endswith("/ancestries"):
            return httpx.Response(200, json=copy.deepcopy(ancestries.get(path.split("/")[-2], {})))
        return httpx.Response(404, json={"status": 404})

    client = GwasCatalogClient(gate=PacingGate(0.0))
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


# ── the build ───────────────────────────────────────────────────────────────────────────────────


def test_slice_documents_its_release_inputs_and_terms() -> None:
    readme = (_ASSET / "README.md").read_text(encoding="utf-8")
    terms_url = gwas.GWAS_CATALOG_TERMS.license_url
    assert PIN in readme and terms_url and terms_url in readme
    for path in _ASSET.iterdir():
        if path.suffix in {".json", ".tsv"}:
            assert f"`{path.name}`" in readme


def test_the_build_keeps_every_association_and_reads_float32_as_published(tmp_path: Path) -> None:
    out = _build(tmp_path)
    source = tmp_path.joinpath(*PIN.split("-"))
    built = pl.read_parquet(out / "data" / "associations.parquet")
    raw = _asset("parquet_associations.json")
    assert built.columns == list(gwas_catalog.ASSOCIATIONS_SCHEMA)
    assert built.get_column("association_id").unique().sort().to_list() == sorted(
        r["association_id"] for r in raw
    )
    rows: dict[int, list[dict]] = {}
    for row in built.iter_rows(named=True):
        rows.setdefault(row["association_id"], []).append(row)
    for record in raw:
        tails = [link["href"].rsplit("/", 1)[1].lower() for link in record["_links"]["snp"]]
        expected = sorted(
            (t if t.startswith("rs") else None for t in tails), key=lambda r: (r is None, r or "")
        )
        held = rows[record["association_id"]]
        assert [row["linked_rsid"] for row in held] == expected  # one row per SNP link, in a total order
        assert {row["or_per_copy_num"] for row in held} == {record["or_per_copy_num"]}
    # The bare position links no rsID and is still a row, its rsID null, for a drafter to count.
    assert [row["linked_rsid"] for row in rows[229824788]] == [None]
    assert len(rows[_HAPLOTYPE]) == 9
    assert rows[_FLOAT32][0]["groups"] == ["European", "Other (Australia, New Zealand)"]
    release = read_release(out)
    assert release is not None
    assert (release.dataset, release.source_release, release.source_url) == (_LABEL, PIN, None)
    assert release.license == gwas.GWAS_CATALOG_TERMS.license
    # EBI ships no licence file, so the snapshot writes one from the terms it was built under: the notice,
    # the attribution and the URL, each read off the constant, pinned by `license_sha256` (the pm's upload
    # condition, 2026-12-24).
    terms = gwas.GWAS_CATALOG_TERMS
    notice = out / SNAPSHOT_LICENSE_FILENAME
    lines = notice.read_text(encoding="utf-8").splitlines()
    assert lines == [terms.notice, terms.attribution, terms.license_url]
    assert all(line.strip() for line in lines)
    assert release.license_sha256 == sha256_file(notice)
    assert release.source_sha256 == {
        name: sha256_file(source / path)
        for name, path in (
            ("associations.parquet", "experimental/parquet/associations.parquet"),
            ("genomic-contexts.parquet", "experimental/parquet/genomic-contexts.parquet"),
            ("gwas-catalog-ancestry.tsv", "gwas-catalog-ancestry.tsv"),
        )
    }
    assert release.row_counts == {
        p.name: pl.scan_parquet(p).select(pl.len()).collect().item() for p in (out / "data").glob("*.parquet")
    }
    assert release.row_count == sum(release.row_counts.values())


def test_terms_with_nothing_to_say_write_no_licence_file() -> None:
    """A blank `LICENSE.txt` would hash to a pin of the empty string; the renderer refuses instead."""
    with pytest.raises(ValueError, match="no notice, attribution or URL"):
        SourceTerms(source="probe", notice=" ", attribution="").license_file_text()


def test_the_contexts_are_reduced_to_ensembls_reading(tmp_path: Path) -> None:
    out = _build(tmp_path)
    built = pl.read_parquet(out / "data" / "genomic-contexts.parquet")
    assert tuple(built.columns) == CONTEXT_COLUMNS
    expected = {
        (r["rs_id"], r["gene"]["gene_name"], r["is_intergenic"], r["is_closest_gene"])
        for r in _asset("genomic-contexts.json")
        if r["source"] == "Ensembl"
    }
    assert set(built.iter_rows()) == expected
    assert {row[2] for row in built.iter_rows()} == {True, False}  # one inside a gene, one between genes
    lane = open_gwas_catalog(out)
    assert lane is not None
    hfe = read_gene_contexts(lane, ["hfe"])
    assert [(c.rs_id, c.is_intergenic) for c in hfe] == [("rs1800562", False)]
    flank = read_gene_contexts(lane, ["CFB"])
    assert [(c.rs_id, c.is_intergenic, c.is_closest_gene) for c in flank] == [("rs7772063", True, True)]
    # NCBI says rs7772063 lies near ZBTB12; the lane carries Ensembl's reading only.
    assert read_gene_contexts(lane, ["ZBTB12"]) == []


def test_gene_contexts_fold_the_stored_symbol_and_keep_its_spelling(tmp_path: Path) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    frame = pl.read_parquet(lane.contexts)
    symbol = frame["gene"][0]
    padded = f"\t{symbol}\u00a0"
    frame.with_columns(pl.col("gene").replace(symbol, padded)).write_parquet(lane.contexts)
    expected = {(padded, row["rs_id"]) for row in frame.to_dicts() if row["gene"] == symbol}
    assert {(c.gene, c.rs_id) for c in read_gene_contexts(lane, [symbol.lower()])} == expected


@pytest.mark.parametrize("links", [False, True])
def test_contexts_and_links_read_bare_rsids_once(tmp_path: Path, links: bool) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    rsid = next(r["rs_id"] for r in _asset("genomic-contexts.json") if r["gene"]["gene_name"] == "HFE")
    read = gwas_catalog.read_association_links if links else gwas_catalog.read_rsid_contexts
    expected = read(lane, [rsid])
    assert expected
    assert read(lane, [rsid[2:]]) == read(lane, [rsid.upper(), rsid[2:]]) == expected


def test_trait_compare_reads_each_id_and_preserves_accession_case(tmp_path: Path) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    compare = lane_compare("gwas_catalog", "associations", "efo_traits")
    rows = pl.read_parquet(lane.associations).to_dicts()
    traits = next(row["efo_traits"] for row in rows if len(row["efo_traits"]) > 1)
    assert compare.members(traits) == tuple(key_curie(t["efo_id"]) for t in traits)
    assert not compare.cell_exact
    raw = traits[-1]["efo_id"].lower().replace("_", ":")
    expected = {
        (r["association_id"], r["linked_rsid"])
        for r in rows
        if any(key_curie(t["efo_id"]) == key_curie(raw) for t in r["efo_traits"])
    }
    assert {
        (r["association_id"], r["linked_rsid"]) for r in gwas_catalog.read_trait_association_links(lane, raw)
    } == expected
    # An alphabetic suffix belongs to the accession. Only the prefix folds.
    cells = [traits, [{"efo_id": raw + "a"}], [{"efo_id": raw + "A"}], [], None]
    with duckdb.connect() as con:
        for negated, indices in [(False, [2]), (True, [1, 3, 4])]:
            sql = (
                "SELECT i FROM unnest(?::STRUCT(efo_id VARCHAR)[][]) WITH ORDINALITY t(cell, i) "
                f"WHERE {compare.predicate('cell', negated=negated)} ORDER BY i"
            )
            assert [
                i for (i,) in con.execute(sql, [cells, compare.parameter([raw + "a"])]).fetchall()
            ] == indices


@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("genomic-contexts", "gene"),
        ("genomic-contexts", "rs_id"),
        ("associations", "linked_rsid"),
        ("associations", "efo_traits"),
    ],
)
def test_gwas_query_uses_its_own_declaration(
    tmp_path: Path, table: str, column: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    rsid = next(r["rs_id"] for r in _asset("genomic-contexts.json") if r["gene"]["gene_name"] == "HFE")
    trait = next(r["efo_traits"][0]["efo_id"] for r in _asset("parquet_associations.json") if r["efo_traits"])
    compare = lane_compare("gwas_catalog", table, column)
    assert not compare.exact
    monkeypatch.setitem(KEY_COMPARES["gwas_catalog"][table], column, EXACT)
    if column == "gene":
        assert not read_gene_contexts(lane, ["hfe"])
    elif column == "rs_id":
        assert not gwas_catalog.read_rsid_contexts(lane, [rsid.upper()])
    elif column == "linked_rsid":
        assert not gwas_catalog.read_association_links(lane, [rsid.upper()])
        assert not read_associations(lane, [rsid.upper()])
    else:
        assert not gwas_catalog.read_trait_association_links(lane, trait)


def test_a_failed_build_leaves_the_previous_snapshot_whole(tmp_path: Path) -> None:
    out = _build(tmp_path)
    before = {p: p.read_bytes() for p in out.rglob("*") if p.is_file()}
    source = tmp_path.joinpath(*PIN.split("-"))

    def damage_ancestry() -> None:
        (source / "gwas-catalog-ancestry.tsv").write_text("wrong\n")

    def drop_contexts() -> None:
        (source / "experimental/parquet/genomic-contexts.parquet").unlink()

    def drop_a_column() -> None:
        raw = source / "experimental/parquet/associations.parquet"
        pl.read_parquet(raw).drop("efo_traits").write_parquet(raw)

    for pin, damage in (("latest", None), ("2026-12-08", None), (PIN, damage_ancestry), (PIN, drop_contexts)):
        if damage is not None:
            damage()
        run = CliRunner().invoke(
            app, ["gwas-catalog-build", "--source", str(source), "--release", pin, "--out", str(out)]
        )
        assert run.exit_code != 0, run.output
        assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before
    release_tree(tmp_path / "again")
    source = (tmp_path / "again").joinpath(*PIN.split("-"))
    drop_a_column()
    run = CliRunner().invoke(app, ["gwas-catalog-build", "--source", str(source), "--out", str(out)])
    assert run.exit_code != 0 and "efo_traits" in run.output
    assert {p: p.read_bytes() for p in out.rglob("*") if p.is_file()} == before


# ── release discovery and the download, on a fake FTP shaped like the 2026-12-24 probe ──────────


def _ftp(tree: Path, *, refuse: dict[str, int] | None = None) -> Callable[..., httpx.Response]:
    """Index pages and files under `releases/`, served from `tree` the way EBI's Apache serves them."""
    base = gwas_catalog_build.GWAS_CATALOG_RELEASES_URL + "/"

    def get(url: str, **_: object) -> httpx.Response:
        request = httpx.Request("GET", url)
        status = (refuse or {}).get(url)
        if status is not None:
            return _raised(httpx.Response(status, request=request))
        path = tree / url.removeprefix(base)
        if not path.is_dir():
            return _raised(httpx.Response(404, request=request))
        entries = sorted(f"{p.name}/" if p.is_dir() else p.name for p in path.iterdir())
        body = "".join(f'<a href="{e}">{e}</a>' for e in ["../", *entries])
        return httpx.Response(200, text=f"<html><body>{body}</body></html>", request=request)

    return get


def _raised(response: httpx.Response) -> httpx.Response:
    response.raise_for_status()
    return response


def _ftp_tree(root: Path) -> Path:
    """The probe's shape: 2026/12/08 has the TSVs and no experimental folder, 2026/11/19 has all three."""
    tree = root / "ftp"
    release_tree(tree)
    december = tree / "2026" / "12" / "08"
    december.mkdir(parents=True)
    (december / "gwas-catalog-ancestry.tsv").write_bytes((_ASSET / "gwas-catalog-ancestry.tsv").read_bytes())
    return tree


def test_discovery_takes_the_newest_folder_holding_the_parquet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    tree = _ftp_tree(tmp_path)
    monkeypatch.setattr(httpx, "get", _ftp(tree))
    with caplog.at_level("INFO", logger="just_dna_enricher.gwas_catalog_build"):
        assert gwas_catalog_build.discover_release() == PIN
    assert "2026-12-08 has no experimental parquet folder; trying older" in caplog.text


@pytest.mark.parametrize(
    ("status", "error"),
    [(503, gwas_catalog_build.GwasCatalogBuildError), (410, gwas_catalog_build.GwasCatalogRetired)],
)
def test_a_listing_that_cannot_be_read_refuses_rather_than_falling_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, status: int, error: type[Exception]
) -> None:
    """A newer folder nobody could list is not a folder without the parquet: no fallback to 2026-11-19."""
    tree = _ftp_tree(tmp_path)
    url = f"{gwas_catalog_build.GWAS_CATALOG_RELEASES_URL}/2026/12/08/experimental/parquet/"
    monkeypatch.setattr(httpx, "get", _ftp(tree, refuse={url: status}))
    # A 503 is retried (transport, 5xx and 429 are); the backoff is skipped, the attempts are not.
    monkeypatch.setattr(gwas_catalog_build._get_listing.retry, "sleep", lambda _seconds: None)
    with pytest.raises(error):
        gwas_catalog_build.discover_release()


def test_a_download_builds_what_a_local_folder_builds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tree = _ftp_tree(tmp_path)
    base = gwas_catalog_build.GWAS_CATALOG_RELEASES_URL + "/"
    requested: list[str] = []

    @contextmanager
    def stream(method: str, url: str, **_: object) -> Iterator[httpx.Response]:
        requested.append(url)
        content = (tree / url.removeprefix(base)).read_bytes()
        yield httpx.Response(200, content=content, request=httpx.Request(method, url))

    monkeypatch.setattr(httpx, "get", _ftp(tree))
    monkeypatch.setattr(httpx, "stream", stream)
    run = CliRunner().invoke(
        app, ["cache", "rebuild", "--only", "gwas_catalog", "--out", str(tmp_path / "remote")]
    )
    assert run.exit_code == 0, (run.output, run.exception)
    remote = read_release(tmp_path / "remote" / "gwas_catalog")
    folder = f"{base}{PIN.replace('-', '/')}/"
    expected = {
        "associations.parquet": f"{folder}experimental/parquet/associations.parquet",
        "genomic-contexts.parquet": f"{folder}experimental/parquet/genomic-contexts.parquet",
        "gwas-catalog-ancestry.tsv": f"{folder}gwas-catalog-ancestry.tsv",
    }
    assert remote is not None and remote.source_url == expected
    assert sorted(requested) == sorted(expected.values())
    # A pin naming the folder without the parquet is refused before anything downloads.
    requested.clear()
    run = CliRunner().invoke(
        app,
        [
            "cache",
            "rebuild",
            "--only",
            "gwas_catalog",
            "--pin",
            "gwas_catalog=2026-12-08",
            "--out",
            str(tmp_path / "pinned"),
        ],
    )
    assert "does not hold" in run.output and not requested, run.output
    # The operator's no-network route: `cache rebuild --source` takes a file, the folder's ancestry TSV.
    requested.clear()
    tsv = tree.joinpath(*PIN.split("-")) / "gwas-catalog-ancestry.tsv"
    run = CliRunner().invoke(
        app,
        [
            "cache",
            "rebuild",
            "--only",
            "gwas_catalog",
            "--source",
            f"gwas_catalog={tsv}",
            "--out",
            str(tmp_path / "held"),
        ],
    )
    assert run.exit_code == 0 and not requested, (run.output, run.exception)
    held_by_rebuild = read_release(tmp_path / "held" / "gwas_catalog")
    assert held_by_rebuild is not None and held_by_rebuild.source_sha256 == remote.source_sha256
    local = _build(tmp_path / "local")
    held = read_release(local)
    assert held is not None and held.source_sha256 == remote.source_sha256 and held.dataset == remote.dataset
    for name in ("associations.parquet", "genomic-contexts.parquet"):
        assert pl.read_parquet(local / "data" / name).equals(
            pl.read_parquet(tmp_path / "remote/gwas_catalog/data" / name)
        )


# ── the pass ────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("study_facts", [True, False])
def test_on_and_off_the_lane_give_equal_rows_and_one_signature(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, study_facts: bool
) -> None:
    monkeypatch.setenv(_LANE_VAR, str(_build(tmp_path)))
    monkeypatch.setattr(gwas, "now_utc_iso", lambda: "2026-12-24T10:00:00Z")
    live = enrich_gwas(_spec(tmp_path / "api"), client=_api_client(), study_facts=study_facts)
    spec = _spec(tmp_path / "lane")
    local = enrich_gwas(spec, offline=True, study_facts=study_facts)

    assert local.rows == live.rows
    assert gwas_effect_signature(local.rows) == gwas_effect_signature(live.rows)
    assert (local.requests_made, local.requests_saved, local.skipped_offline) == (0, 0, False)
    assert local.covered == live.covered and local.missing == live.missing == ["rs111033563"]
    by_id = {row.association_id: row for row in local.rows}
    assert {str(a) for a in (_HAPLOTYPE, _INTERACTION, _MERGED, _MULTI_TRAIT, _FLOAT32)} <= set(by_id)
    assert (by_id[str(_HAPLOTYPE)].rsid, by_id[str(_HAPLOTYPE)].effect_allele) == ("rs10066908", "A")
    assert (by_id[str(_INTERACTION)].rsid, by_id[str(_INTERACTION)].effect_allele) == ("rs4793773", "A")
    # Linked to rs1408272, naming rs1800562: listed under the link, its allele withheld, never under rs1800562.
    assert (by_id[str(_MERGED)].variant_key, by_id[str(_MERGED)].effect_allele) == ("rs1408272", None)
    assert by_id[str(_MULTI_TRAIT)].trait_efo_id == "EFO_0004461, EFO_0006334"
    assert by_id[str(_FLOAT32)].effect_size == 1.95
    assert {row.dataset for row in local.rows} == {_LABEL}
    if study_facts:
        assert by_id[str(_FLOAT32)].ancestry == "European, Other (Australia, New Zealand)"
    assert _LABEL in sources_path(spec, error=GwasError).read_text()
    data = (spec / "gwas_effects.csv").read_bytes()
    assert enrich_gwas(spec, offline=True, study_facts=study_facts).rows == live.rows
    assert (spec / "gwas_effects.csv").read_bytes() == data
    with pytest.raises(GwasError, match="contradicts"):
        enrich_gwas(spec, offline=True, dataset="gwas_catalog_2026-12-08")


def test_online_never_reads_the_lane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """PROPOSAL_0_14_PT2 § 8: the lane is weeks behind, so a run without `--offline` asks the live Catalog."""
    monkeypatch.setenv(_LANE_VAR, str(_build(tmp_path)))
    calls: list[str] = []
    client = _api_client(calls)
    monkeypatch.setattr(gwas, "GwasCatalogClient", lambda: client)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("an online run opened the gwas_catalog lane")

    monkeypatch.setattr(gwas, "open_gwas_catalog", refuse)
    result = enrich_gwas(_spec(tmp_path), study_facts=False)
    assert result.requests_made > 0 and any(path.endswith("/associations") for path in calls)


def test_no_lane_is_nobody_asked(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    spec = _spec(tmp_path)
    result = enrich_gwas(spec, offline=True)
    assert (result.skipped_offline, result.skipped_reason, result.rows) == (
        True,
        "no local GWAS Catalog lane",
        [],
    )
    assert "GWAS pass skipped: --offline and" in caplog.text
    assert not (spec / "gwas_effects.csv").exists()
    run = CliRunner().invoke(app, ["gwas", str(spec), "--offline"])
    assert run.exit_code == 0 and "skipped: --offline (no local GWAS Catalog lane)" in run.output


def _drop_release(out: Path) -> None:
    (out / "release.json").unlink()


def _relabel(out: Path) -> None:
    record = json.loads((out / "release.json").read_text())
    record["dataset"] = "gwas_catalog_2026-12-08"
    (out / "release.json").write_text(json.dumps(record))


def _drop_contexts(out: Path) -> None:
    (out / "data" / "genomic-contexts.parquet").unlink()


def _foreign(out: Path) -> None:
    pl.DataFrame({"linked_rsid": ["rs1800562"], "association_id": [1]}).write_parquet(
        out / "data/associations.parquet"
    )


def _short(out: Path) -> None:
    path = out / "data" / "associations.parquet"
    pl.read_parquet(path).head(3).write_parquet(path)


@pytest.mark.parametrize("damage", [_drop_release, _relabel, _drop_contexts, _foreign, _short])
def test_a_lane_that_cannot_answer_is_nobody_asked(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    damage: Callable[[Path], None],
) -> None:
    """The third row of § 1's table: no row, and never `not_found` for an rsID nobody could look up."""
    out = _build(tmp_path)
    damage(out)
    monkeypatch.setenv(_LANE_VAR, str(out))
    with pytest.raises(GwasCatalogLaneError):
        open_gwas_catalog()
    spec = _spec(tmp_path)
    result = enrich_gwas(spec, offline=True)
    assert result.skipped_offline and result.rows == []
    assert result.skipped_reason and result.skipped_reason.startswith(
        "the local GWAS Catalog lane cannot answer"
    )
    assert "GWAS pass skipped: --offline and the local GWAS Catalog lane cannot answer" in caplog.text
    assert not (spec / "gwas_effects.csv").exists()


def test_an_offline_run_keeps_rows_of_a_later_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """§ 1's rederive sentence, as far as this pass reaches: it has no `--rederive`, and a merge keeps every row."""
    spec = _spec(tmp_path)
    later = enrich_gwas(spec, client=_api_client(), dataset="gwas_catalog_2026-12-08")
    assert {row.dataset for row in later.rows} == {"gwas_catalog_2026-12-08"}
    monkeypatch.setenv(_LANE_VAR, str(_build(tmp_path)))
    again = enrich_gwas(spec, offline=True)
    assert again.rows == later.rows
    rows, errors, _ = load_csv_rows(spec / "gwas_effects.csv", GwasEffectRow, "gwas_effects.csv")
    assert not errors and {row.dataset for row in rows} == {"gwas_catalog_2026-12-08"}


def test_explicit_rsids_ask_only_those(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_LANE_VAR, str(_build(tmp_path)))
    spec = _spec(tmp_path, rsids=("rs7412",))
    result = enrich_gwas(spec, offline=True, rsids=["RS10066908", "rs1408272", "rs10066908"])
    assert result.covered == ["rs10066908", "rs1408272"]
    assert {(row.variant_key, row.association_id) for row in result.rows} == {
        ("rs10066908", str(_HAPLOTYPE)),
        ("rs1408272", str(_MERGED)),
    }
    assert enrich_gwas(spec, offline=True, rsids=[]).rows == result.rows
    with pytest.raises(GwasError, match="explicit GWAS subjects"):
        enrich_gwas(spec, offline=True, rsids=["chr21:19483180"])


def test_an_association_linking_one_rsid_twice_is_one_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nothing in the export forbids a repeated `_links.snp` entry; the reader and the pass see one record."""
    source = release_tree(tmp_path)
    raw = source / "experimental/parquet/associations.parquet"
    records = _asset("parquet_associations.json")
    doubled = next(r for r in records if r["association_id"] == _FLOAT32)
    doubled["_links"]["snp"] = doubled["_links"]["snp"] * 2
    pl.DataFrame(records, schema=ASSOCIATIONS_SCHEMA).write_parquet(raw)
    out = tmp_path / "gwas_catalog"
    gwas_catalog_build.build_snapshot(out, source=source)
    lane = open_gwas_catalog(out)
    assert lane is not None
    found = read_associations(lane, ["rs1800562"])
    ids = [r["association_id"] for r in found["rs1800562"]]
    assert ids.count(_FLOAT32) == 1 and ids == sorted(ids)
    monkeypatch.setenv(_LANE_VAR, str(out))
    rows = enrich_gwas(_spec(tmp_path, rsids=("rs1800562",)), offline=True).rows
    assert [row.association_id for row in rows].count(str(_FLOAT32)) == 1


def test_associations_agree_with_the_original_join(tmp_path: Path) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    columns = gwas_catalog.ASSOCIATIONS_SCHEMA
    old = (
        f"SELECT DISTINCT ON (asked, a.association_id) p.rsid AS asked, {', '.join(f'a.{c}' for c in columns)} "
        "FROM read_parquet(?) a JOIN (SELECT unnest(?::VARCHAR[]) AS rsid) p ON a.linked_rsid = p.rsid "
        "ORDER BY asked, a.association_id"
    )
    with duckdb.connect() as con:
        for rsids in (["1800562"], [" RS10066908 ", "rs10066908", "1800562", *_RSIDS[1:]], list(_RSIDS)):
            probe = sorted({key_rsid(rsid) for rsid in rsids})
            rows = con.execute(old, [str(lane.associations), probe]).fetchall()
            expected: dict[str, list[dict[str, object]]] = {}
            for asked, *values in rows:
                expected.setdefault(asked, []).append(dict(zip(columns, values, strict=True)))
            assert read_associations(lane, rsids) == expected


def test_the_lane_reader_hashes_its_probe(tmp_path: Path) -> None:
    lane = open_gwas_catalog(_build(tmp_path))
    assert lane is not None
    found = read_associations(lane, ["RS10066908", "rs4702795", "rs111033563"])
    assert {key: [r["association_id"] for r in rows] for key, rows in found.items()} == {
        "rs10066908": [_HAPLOTYPE],
        "rs4702795": [_HAPLOTYPE],
    }
    with duckdb.connect() as con:
        column = gwas_catalog.LINKED_RSID_COLUMN
        compare = lane_compare(gwas_catalog.GWAS_CATALOG_LANE, lane.associations.stem, column)
        query = gwas_catalog._ASSOCIATIONS_QUERY.format(predicate=compare.predicate(column))
        plan = con.execute("EXPLAIN " + query, [str(lane.associations), compare.parameter(_RSIDS)]).fetchall()
    assert "HASH_JOIN" in re.sub(r"\s+", "_", str(plan).upper())


def test_publish_refuses_a_missing_pinned_licence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = _build(tmp_path)
    lane = LANES_BY_NAME["gwas_catalog"]
    notice = out / SNAPSHOT_LICENSE_FILENAME
    release = read_release(out)
    assert release and release.license_sha256 == sha256_file(notice)
    notice.unlink()
    with pytest.raises(SnapshotNotPublishable) as refused:
        plan_reference_snapshot(out, lane.publish_repo)
    assert "license_sha256 pins" in str(refused.value)
    assert SNAPSHOT_LICENSE_FILENAME in str(refused.value)
    monkeypatch.setattr("huggingface_hub.HfApi", _Api)
    with pytest.raises(SnapshotNotPublishable) as publish:
        publish_reference_snapshot(out, lane.publish_repo)
    assert str(publish.value) == str(refused.value)
    run = CliRunner().invoke(
        app, ["cache", "rebuild", "--only", lane.name, "--out", str(tmp_path), "--publish", "--dry-run"]
    )
    assert run.exit_code == 0 and f"WOULD BE REFUSED: {refused.value}" in run.output, run.output


def test_the_lane_is_built_pulled_published_and_reported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lane = LANES_BY_NAME["gwas_catalog"]
    out = _build(tmp_path)
    files = {str(p.relative_to(out)): p.read_bytes() for p in out.rglob("*") if p.is_file()}
    assert set(files) == {
        "data/associations.parquet",
        "data/genomic-contexts.parquet",
        SNAPSHOT_LICENSE_FILENAME,
        "release.json",
    }
    monkeypatch.setattr("huggingface_hub.HfApi", _Api)
    plan = plan_reference_snapshot(out, lane.publish_repo)
    assert set(plan.files) == set(files)
    run = CliRunner().invoke(
        app, ["cache", "rebuild", "--only", lane.name, "--out", str(tmp_path), "--publish", "--dry-run"]
    )
    assert run.exit_code == 0 and f"would upload {len(plan.files)} file(s)" in run.output, run.output
    hub = _Hub(f"datasets/{lane.publish_repo}", files)
    monkeypatch.setattr("huggingface_hub.HfFileSystem", lambda token=None: hub)
    monkeypatch.setattr("huggingface_hub.get_token", lambda: None)
    pulled = tmp_path / "pulled"
    assert lane.ensure is not None
    lane.ensure(pulled)
    assert set(hub.fetched) == set(files)
    assert (pulled / SNAPSHOT_LICENSE_FILENAME).read_bytes() == files[SNAPSHOT_LICENSE_FILENAME]
    monkeypatch.setenv(_LANE_VAR, str(pulled))
    report = CliRunner().invoke(app, ["cache", "status"])
    assert report.exit_code == 0
    assert any("present" in line and _LABEL in line for line in report.output.splitlines()), report.output
    spec = _spec(tmp_path)
    run = CliRunner().invoke(app, ["gwas", str(spec), "--offline"])
    assert run.exit_code == 0 and "0 request(s)" in run.output, run.output


def test_an_offline_table_round_trips(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(_LANE_VAR, str(_build(tmp_path)))
    spec = _spec(tmp_path, rsids=("rs1800562",))
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\nrs1800562,6,26092913,G,A,A/A,risk,fixture,HFE\n"
    )
    (spec / "studies.csv").write_text("rsid,pmid\nrs1800562,19084217\n")
    assert enrich_gwas(spec, offline=True).covered == ["rs1800562"]
    first = compile_module(spec, tmp_path / "first", resolve_with_ensembl=False)
    assert first.success, first.errors
    reverse_module(tmp_path / "first", tmp_path / "reversed")
    second = compile_module(tmp_path / "reversed", tmp_path / "second", resolve_with_ensembl=False)
    assert second.success, second.errors
    assert first.manifest.gwas_effects.signature == second.manifest.gwas_effects.signature
    assert (tmp_path / "first/gwas_effects.parquet").read_bytes() == (
        tmp_path / "second/gwas_effects.parquet"
    ).read_bytes()


# ── the live release, opt-in ────────────────────────────────────────────────────────────────────


def _remote_schema(url: str, scratch: Path) -> pl.Schema:
    """A remote parquet's schema from its footer alone, by two range requests (no full download)."""
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        size = int(client.head(url).headers["content-length"])
        tail = client.get(url, headers={"Range": f"bytes={size - 8}-{size - 1}"}).content
        footer_length = int.from_bytes(tail[:4], "little")
        start = size - 8 - footer_length
        footer = client.get(url, headers={"Range": f"bytes={start}-{size - 1}"}).content
    path = scratch / Path(url).name
    with path.open("wb") as handle:
        handle.write(b"PAR1")
        handle.truncate(size)
        handle.seek(start)
        handle.write(footer)
    return pl.read_parquet_schema(path)


@pytest.mark.network
def test_the_fixture_schema_is_the_live_releases(tmp_path: Path) -> None:
    """The newest release with the parquet folder, and its two files' schemas equal to this fixture's."""
    release = gwas_catalog_build.discover_release()
    folder = (
        f"{gwas_catalog_build.GWAS_CATALOG_RELEASES_URL}/{release.replace('-', '/')}/experimental/parquet"
    )
    assert _remote_schema(f"{folder}/associations.parquet", tmp_path) == ASSOCIATIONS_SCHEMA
    assert _remote_schema(f"{folder}/genomic-contexts.parquet", tmp_path) == CONTEXTS_SCHEMA


@pytest.mark.network
def test_a_merged_rsid_query_matches_the_literal_link_rule() -> None:
    """RM705: challenge the offline rule with the dbSNP merge recorded under @ncbi-merge-oracle."""
    old, current = "rs77121243", "rs334"
    client = GwasCatalogClient(timeout=120)
    try:
        control = [row for page in client.association_pages(current) for row in page]
        queried = [row for page in client.association_pages(old) for row in page]
    finally:
        client.close()
    # A miss proves nothing unless there are rows a current-id lookup would add.
    current_only = {
        row["association_id"] for row in control if _links_rsid(row, current) and not _links_rsid(row, old)
    }
    assert current_only, "No current-only associations to distinguish the two lookup rules"
    returned = {row["association_id"] for row in queried}
    assert not returned.intersection(current_only), "REST follows the merge to rs334"
    assert returned == {row["association_id"] for row in queried if _links_rsid(row, old)}


@pytest.mark.network
def test_the_live_api_answers_the_fixture_rows_alike() -> None:
    """The v2 half of the fixture still matches the service on the merged-rsID row (19317440)."""
    response = httpx.get(
        f"{DEFAULT_GWAS_ENDPOINT}/associations", params={"rs_id": "rs1408272", "size": 500}, timeout=120
    )
    live = {a["association_id"]: a for a in response.json()["_embedded"]["associations"]}
    recorded = next(a for a in _asset("api_associations.json") if a["association_id"] == _MERGED)
    assert live[_MERGED]["snp_effect_allele"] == recorded["snp_effect_allele"]
    assert live[_MERGED]["_links"]["snp"] == recorded["_links"]["snp"]


def test_ancestry_drops_a_cell_with_no_group_under_either_polars_default(tmp_path: Path) -> None:
    """S280: `_ancestry` states `empty_as_null` rather than leaning on polars 1.x's default, which 2.x flips.

    A category cell that splits into no group (`" , "`) gives its study no ancestral group, and the study with real
    groups keeps both, in sorted order; the same answer under either default, now pinned by the explicit argument.
    """
    studies = tmp_path / "studies.tsv"
    studies.write_text(
        "STUDY ACCESSION\tBROAD ANCESTRAL CATEGORY\nGCST1\tEuropean, East Asian\nGCST2\t , \nGCST3\t\n",
        encoding="utf-8",
    )
    groups = {
        row["STUDY ACCESSION"]: row[gwas_catalog_build.ANCESTRAL_GROUPS_COLUMN]
        for row in gwas_catalog_build._ancestry(studies).collect().to_dicts()
    }
    assert groups == {"GCST1": ["East Asian", "European"]}
