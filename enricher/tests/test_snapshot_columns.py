"""RM618: a readable snapshot with the wrong columns is a reference error, even on the first query."""

import ast
import re
from collections.abc import Callable
from pathlib import Path

import duckdb
import polars as pl
import pytest
from just_dna_enricher import clinvar, resolver
from just_dna_enricher.cli import app
from just_dna_enricher.clinvar_build import build_snapshot
from just_dna_enricher.enrich import enrich
from just_dna_enricher.locations import ENSEMBL_CACHE_VAR
from just_dna_enricher.lookup import lookup_variant
from just_dna_enricher.verification import examples
from just_dna_format.spec import VariantRow
from typer.testing import CliRunner

from enricher.tests.test_clinvar import FIXTURE
from enricher.tests.test_prs_supplement_draft import HEADER, invoke
from enricher.tests.test_split_snapshot_per_alt import SPLIT, _spec


@pytest.fixture(scope="module")
def placements() -> pl.DataFrame:
    return pl.read_parquet(SPLIT / "data/*.parquet").filter(
        (pl.col("ref").str.len_chars() == 1) & (pl.col("alt").str.len_chars() == 1)
    )


@pytest.fixture(scope="module")
def records(tmp_path_factory: pytest.TempPathFactory) -> pl.DataFrame:
    root = build_snapshot(FIXTURE, tmp_path_factory.mktemp("clinvar")).out_dir
    return pl.read_parquet(root / "data/*.parquet").drop_nulls(["rsid", "gene"])


def _database(root: Path, frame: pl.DataFrame | None) -> Path:
    db = root / "core.duckdb"
    with duckdb.connect(str(db)) as con:
        if frame is not None:
            source = root / "input.parquet"
            frame.write_parquet(source)
            con.execute("CREATE TABLE ensembl_variations AS SELECT * FROM read_parquet(?)", [str(source)])
    return db


@pytest.mark.parametrize("shape", ["no-table", "chrom-pos", "no-ref", "parquet"])
@pytest.mark.parametrize("reader", ["region", "loci"])
def test_ensembl_wrong_schema(tmp_path: Path, placements: pl.DataFrame, shape: str, reader: str) -> None:
    frame = placements.drop("ref") if shape == "no-ref" else placements.select("chrom", pos="start")
    if shape == "parquet":
        frame.write_parquet(tmp_path / "core.parquet")
        reference = tmp_path
    else:
        reference = _database(tmp_path, None if shape == "no-table" else frame)
    chrom, start, rsid = placements.select("chrom", "start", "id").row(0)
    with pytest.raises(resolver.EnsemblReferenceError) as caught:
        if reader == "region":
            resolver.variants_in_region(reference, chrom, start, start)
        else:
            resolver.lookup_loci(reference, [rsid], [])
    assert type(caught.value) is resolver.EnsemblReferenceError
    message = str(caught.value)
    assert str(reference) in message and "cache pull --only ensembl" in message
    if shape == "no-table":
        assert "no ensembl_variations table" in message
    else:
        missing = sorted(dict(resolver._ENSEMBL_READ_COLUMNS).keys() - set(frame.columns))
        assert f"ensembl_variations is missing {len(missing)} column(s): {examples(missing)}." in message


# Resolve declarations inside the tests, so the reproductions also run on the pre-fix reader.
_CLINVAR_COLUMNS: dict[str, Callable[[], frozenset[str]]] = {
    "loci": lambda: clinvar._LOCI_COLUMNS,
    "clinical": lambda: clinvar._CLIN_SIG_COLUMNS,
    "gene": lambda: clinvar._GENE_COLUMNS,
}


def _read_clinvar(reader: str, reference: Path, records: pl.DataFrame) -> object:
    rsid, gene, chrom, start, ref, alt = records.select("rsid", "gene", "chrom", "start", "ref", "alt").row(0)
    if reader == "loci":
        return clinvar.lookup_loci(reference, [rsid], [(chrom, start, ref, alt)])[:2]
    if reader == "clinical":
        return clinvar.lookup_clin_sig(reference, [(chrom, start, ref, alt)])
    assert reader == "gene"
    return clinvar.select_by_gene(reference, [gene])


@pytest.mark.parametrize("reader", sorted(_CLINVAR_COLUMNS))
def test_clinvar_wrong_schema(tmp_path: Path, records: pl.DataFrame, reader: str) -> None:
    narrow = records.select("chrom", pos="start")
    narrow.write_parquet(tmp_path / "core.parquet")
    with pytest.raises(clinvar.ClinVarReferenceError) as caught:
        _read_clinvar(reader, tmp_path, records)
    assert type(caught.value) is clinvar.ClinVarReferenceError
    message = str(caught.value)
    assert str(tmp_path) in message and "cache pull --only clinvar" in message
    missing = sorted(_CLINVAR_COLUMNS[reader]() - set(narrow.columns))
    assert f"clinvar is missing {len(missing)} column(s): {examples(missing)}." in message


@pytest.mark.parametrize("reader", sorted(_CLINVAR_COLUMNS))
def test_clinvar_sql_binds_with_only_its_declared_columns(
    tmp_path: Path, records: pl.DataFrame, reader: str
) -> None:
    path = tmp_path / "core.parquet"
    records.write_parquet(path)
    expected = _read_clinvar(reader, tmp_path, records)
    assert expected
    records.select(sorted(_CLINVAR_COLUMNS[reader]())).write_parquet(path)
    assert _read_clinvar(reader, tmp_path, records) == expected


def test_ensembl_sql_binds_with_only_its_declared_columns(tmp_path: Path, placements: pl.DataFrame) -> None:
    columns = dict(resolver._ENSEMBL_READ_COLUMNS)
    minimal = placements.select(*columns)
    minimal.rename({"ref": "REF"}).write_parquet(tmp_path / "core.parquet")
    rsid, chrom, start, ref, alt = minimal.select("id", "chrom", "start", "ref", "alt").row(0)
    forward, reverse, _ = resolver.lookup_loci(tmp_path, [rsid], [(chrom, start, ref, alt)])
    assert set(forward) == {rsid}
    assert rsid in reverse[chrom, start, ref, alt]
    assert rsid in {row.id for row in resolver.variants_in_region(tmp_path, chrom, start, start).rows}


def test_enrich_stops_for_missing_coordinates(tmp_path: Path, placements: pl.DataFrame) -> None:
    db = _database(tmp_path, placements.drop("ref"))
    rsid, ref = placements.select("id", "ref").row(0)
    spec = _spec(tmp_path, [f"{rsid},{ref}/{ref},risk,c"])
    with pytest.raises(resolver.EnsemblReferenceError, match="missing 1 column.*ref"):
        enrich(spec, offline=True, ensembl_cache=db)
    assert not (spec / "resolution.csv").exists()


def test_enrich_warns_for_pair_check_alone(
    tmp_path: Path, placements: pl.DataFrame, caplog: pytest.LogCaptureFixture
) -> None:
    db = _database(tmp_path, placements.drop("ref"))
    rsid, chrom, start, ref = placements.select("id", "chrom", "start", "ref").row(0)
    spec = _spec(
        tmp_path,
        [f"{rsid},{chrom},{start},{ref},{ref}/{ref},risk,c"],
        header="rsid,chrom,start,ref,genotype,state,conclusion",
    )
    result = enrich(spec, offline=True, ensembl_cache=db, mode="strict")
    assert result.rsid_coordinates.not_checked == "no_reference"
    assert {(row.rsid, row.source) for row in result.rows} == {(rsid, "authored")}
    (warning,) = [message for message in caplog.messages if "check is recorded as unrun" in message]
    assert "missing 1 column(s): ref" in warning and "cache pull --only ensembl" in warning


def test_legacy_resolver_warns_and_keeps_the_input(tmp_path: Path, placements: pl.DataFrame) -> None:
    db = _database(tmp_path, placements.drop("ref"))
    rsid, ref = placements.select("id", "ref").row(0)
    row = VariantRow(rsid=rsid, genotype=f"{ref}/{ref}", state="risk", conclusion="c")
    resolved, warnings = resolver.resolve_variants([row], db)
    assert resolved == [row] and resolved[0].chrom is None
    (warning,) = warnings
    assert "Ensembl resolution skipped" in warning and "missing 1 column(s): ref" in warning


def test_prs_draft_withholds_strand_on_wrong_schema(
    tmp_path: Path, placements: pl.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = _database(tmp_path, placements.drop("ref"))
    monkeypatch.setenv(ENSEMBL_CACHE_VAR, str(db))
    rsid, ref, alt = placements.select("id", "ref", "alt").row(0)
    terms = tmp_path / "terms.csv"
    terms.write_text(HEADER + f"{rsid},{ref},{alt},1,\n")
    spec = _spec(tmp_path, [])
    assert "prs_supplement_strand_not_asked: 1" in invoke(spec, terms, "--offline")


def test_panel_refuses_a_missing_gene_column(tmp_path: Path, records: pl.DataFrame) -> None:
    records.drop("gene").write_parquet(tmp_path / "core.parquet")
    gene = records["gene"][0]
    result = CliRunner().invoke(
        app, ["draft-panel", str(tmp_path), "--gene", gene, "--snapshot", str(tmp_path), "--offline"]
    )
    assert result.exit_code == 1
    assert "DRAFT FAILED" in result.output and "missing 1 column(s): gene" in result.output


def test_lookup_reports_the_problem_without_putting_paths_in_findings(
    tmp_path: Path, placements: pl.DataFrame
) -> None:
    db = _database(tmp_path, placements.drop("ref"))
    placements.select("chrom", pos="start").write_parquet(tmp_path / "core.parquet")
    hint = lookup_variant(rsid=placements["id"][0], offline=True, ensembl_cache=db, clinvar_cache=tmp_path)
    assert hint.snapshots == {"ensembl": str(db), "clinvar": str(tmp_path)}
    for lane in hint.snapshots:
        assert lane not in hint.checked
        (message,) = [
            f.message for f in hint.findings if f.message.startswith(f"{lane} snapshot unreadable:")
        ]
        assert "missing" in message and str(tmp_path) not in message


def test_every_snapshot_projection_binds_to_the_declared_columns(
    tmp_path: Path, placements: pl.DataFrame, records: pl.DataFrame
) -> None:
    """Include new and conditional queries even before a public-reader test reaches the branch.

    Ask DuckDB to bind the SELECT list, including expressions and the shared reverse lookup.
    Leave off joins to probe tables, predicates and ordering, which need the live query parameters.
    """
    projection = re.compile(
        r"\bSELECT\s+.*?\s+FROM\s+(ensembl_variations\b|clinvar\b|\{table\})(?:\s+[ct]\b)?",
        re.IGNORECASE | re.DOTALL,
    )
    queries: set[str] = set()
    for module in (resolver, clinvar):
        source = Path(module.__file__).read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                sql = ast.get_source_segment(source, node)
                assert sql is not None
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                sql = node.value
            else:
                continue
            queries.update(match.group() for match in projection.finditer(sql))
    lanes = {
        "ensembl_variations": (placements, set(dict(resolver._ENSEMBL_READ_COLUMNS)), "id"),
        "clinvar": (
            records,
            frozenset().union(*(columns() for columns in _CLINVAR_COLUMNS.values())),
            "rsid",
        ),
    }
    with duckdb.connect() as con:
        for table, (frame, columns, identifier) in lanes.items():
            path = tmp_path / f"{table}.parquet"
            frame.select(sorted(columns)).write_parquet(path)
            con.read_parquet(str(path)).create_view(table)
            assert any(f"FROM {table}" in query for query in queries)
            for query in sorted(queries):
                if table in query or "{table}" in query:
                    sql = query.format(table=table, id_col=identifier)
                    # Fetched: duckdb 2.0's streaming results refuse a connection with one still open (RM629).
                    con.execute(f"DESCRIBE {sql}").fetchall()
