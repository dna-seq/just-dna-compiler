"""Each declared snapshot key answers under the spelling its reader accepts (RM454)."""

import ast
import csv
import json
import re
from pathlib import Path

import duckdb
import pytest
from just_dna_enricher import clinvar_build, key_compare
from just_dna_enricher.ensembl_rsid_index_build import build_rsid_index
from just_dna_enricher.resolver import lookup_loci
from just_dna_enricher.verification import examples
from just_dna_format.keys import key_curie
from just_dna_format.spelling import gene_key

from enricher.tests.test_gtex_eqtl import _ANKRD65, _KIDNEY

_ASSETS = Path(__file__).resolve().parents[2] / "assets"


@pytest.fixture(scope="module")
def fixture_keys(tmp_path_factory: pytest.TempPathFactory) -> dict[str, str]:
    """One real key of each kind, from the ClinVar, PharmGKB and Open Targets slices."""
    root = tmp_path_factory.mktemp("clinvar_keys")
    clinvar_build.build_snapshot(_ASSETS / "clinvar_GRCh38_slice.vcf.gz", root)
    with duckdb.connect() as con:
        cursor = con.execute(
            "SELECT rsid, chrom, start, ref, alt, variation_id FROM read_parquet(?) "
            "WHERE rsid IS NOT NULL AND variation_id IS NOT NULL ORDER BY ALL LIMIT 1",
            [str(root / "data" / "*.parquet")],
        )
        keys = {d[0]: str(v) for d, v in zip(cursor.description, cursor.fetchone(), strict=True)}
        keys["variant_id"] = con.execute(
            "SELECT min(variant_id) FROM read_parquet(?)",
            [str(_ASSETS / "opentargets_slice" / "data" / "variants.parquet")],
        ).fetchone()[0]
    with (_ASSETS / "clinpgx_annotations_slice" / "summary_annotations.tsv").open() as f:
        annotation = next(row for row in csv.DictReader(f, delimiter="\t") if row["Gene"] == "SLCO1B1")
    keys.update(gene=annotation["Gene"], drug=annotation["Drug(s)"])
    return keys


@pytest.mark.parametrize(
    ("lane", "table", "column"),
    [
        (lane, table, column)
        for lane, tables in key_compare.KEY_COMPARES.items()
        for table, columns in tables.items()
        for column in columns
    ],
)
def test_every_declared_compare_matches_a_fixture_key(
    lane: str, table: str, column: str, fixture_keys: dict[str, str]
) -> None:
    compare = key_compare.KEY_COMPARES[lane][table][column]
    assert compare.parameter([None]) == []
    # Long s casefolds to s but lower() leaves it alone. Keep it in the stored member,
    # where folding only the caller's spelling cannot rescue the lookup.
    if column in {"gene", "genes", "symbol"}:
        gene = fixture_keys["gene"]
        stored = f"\t{gene.replace('S', 'ſ')}\u00a0"
        canonical, raw = gene_key(gene), f" {gene.title()}\t"
        if compare.separator:
            stored = f"KLC1{compare.separator}{stored}"
    elif column == "rs":
        canonical = fixture_keys["rsid"]
        stored = canonical.removeprefix("rs")
        raw = f"\t{canonical.upper()} "
    elif column == "efo_traits":
        rows = json.loads((_ASSETS / "gwas_catalog_slice" / "parquet_associations.json").read_text())
        traits = next(row["efo_traits"] for row in rows if len(row["efo_traits"]) > 1)
        raw = traits[-1]["efo_id"].lower().replace("_", ":")
        with duckdb.connect() as con:
            sql = f"SELECT 1 FROM (SELECT ? AS cell) WHERE {compare.predicate('cell')}"
            assert con.execute(sql, [traits, compare.parameter([raw])]).fetchall() == [(1,)]
        assert compare.key(raw) == key_curie(raw)
        return
    elif column == "gene_id":
        stored = _ANKRD65
        canonical, raw = stored.split(".")[0], f" {stored.lower()} "
    elif column == "tissue":
        stored = _KIDNEY
        canonical, raw = stored.lower(), f" {stored.upper()} "
    elif lane == "gtex_eqtl" and column in {"ref", "alt"}:
        stored = canonical = fixture_keys[column]
        raw = f" {stored.lower()} "
    elif column in {"rsid", "id", "rs_id", "linked_rsid"}:
        stored = canonical = fixture_keys["rsid"]
        raw = f"\t{canonical.upper()} "
    elif column == "chrom":
        stored = canonical = fixture_keys["chrom"]
        raw = f"\tchr{canonical.lower()} "
    elif column == "drug":
        stored = canonical = fixture_keys["drug"]
        raw = f" {canonical.title()}\t"
    elif column == "variant_id":
        stored = canonical = fixture_keys["variant_id"]
        raw = f" {canonical}\t"
    else:
        assert compare.exact
        stored = canonical = raw = fixture_keys["start" if column in {"pos", "position"} else column]
    with duckdb.connect() as con:
        dtype = "BIGINT" if column == "rs" else "VARCHAR"
        sql = f"SELECT cell::VARCHAR FROM (SELECT unnest(?::{dtype}[]) AS cell) WHERE {compare.predicate('cell')}"
        for key in [canonical, raw]:
            found = con.execute(sql, [[stored, None], compare.parameter([None, key])]).fetchall()
            assert found == [(stored,)]


@pytest.mark.parametrize(("column", "stored"), [("gene_id", _ANKRD65), ("tissue", _KIDNEY)])
def test_gtex_scope_compares_the_versionless_gene_and_folded_tissue(column: str, stored: str) -> None:
    for table in ("significant", "tested_genes"):
        compare = key_compare.lane_compare("gtex_eqtl", table, column)
        assert not compare.cell_exact
        assert compare.members(stored) == (compare.key(stored.partition(".")[0].lower()),)


def _compare_corpus(
    compare: key_compare.KeyCompare, column: str, keys: dict[str, str]
) -> tuple[str, list[object], list[str]]:
    if isinstance(compare, key_compare._RsidNumber):
        number = int(keys["rsid"][2:])
        return "BIGINT", [number, 0, None], [f" RS0{number} ", "rs0", "rs1.2", "9" * 30]
    if compare.exact and column in {"start", "position", "pos", "variation_id"}:
        numbers = [int(keys["start"]), int(keys["variation_id"])]
        return "BIGINT", [*numbers, None], [*(str(n) for n in numbers), f" {numbers[0]} "]

    gene = keys["gene"]
    text = [
        gene,
        f"\t{gene.lower()}\u00a0",
        _ANKRD65,
        f" {_ANKRD65.lower()} ",
        _KIDNEY,
        "whole blood",
        " Whole  Blood ",
        "Whole\u2003\tBlood",
        "STRAẞE",
        "strasse",
        "ß",
        "ss",
        "İ",
        "I\u0307",
        f"{gene};KLC1",
        "KLC1",
        " .1",
        "",
        "  ",
        keys["rsid"],
        keys["rsid"].upper(),
        "chr1",
        "chr",
        "1",
    ]
    cells: list[object]
    if isinstance(compare, key_compare._TraitIds):
        rows = json.loads((_ASSETS / "gwas_catalog_slice" / "parquet_associations.json").read_text())
        traits = next(row["efo_traits"] for row in rows if len(row["efo_traits"]) > 1)
        first, second = (item["efo_id"] for item in traits[:2])
        text.extend(
            [
                first,
                second,
                f"{first},{second}",
                f" {second.lower()} ; {first} ",
                f"|{first}||{second}|",
                f"{first}|{first}",
                "EFO_0004611,EFO_1",
                "efo:Ab",
                "EFO_ab",
                "efo:A\u00a0B",
                "efo:a\u00a0b",
                ";|,",
            ]
        )
        cells = [[{"efo_id": value}] for value in text]
        cells.extend([[{"efo_id": first}, {"efo_id": second}], [{"efo_id": None}], [], None])
        return "STRUCT(efo_id VARCHAR)[]", cells, text
    return "VARCHAR", [*text, None], text


@pytest.mark.parametrize(
    ("lane", "table", "column"),
    [
        (lane, table, column)
        for lane, tables in key_compare.KEY_COMPARES.items()
        for table, columns in tables.items()
        for column in columns
    ],
)
def test_predicate_agrees_with_members(
    lane: str, table: str, column: str, fixture_keys: dict[str, str]
) -> None:
    compare = key_compare.KEY_COMPARES[lane][table][column]
    dtype, cells, probes = _compare_corpus(compare, column, fixture_keys)
    differences: list[str] = []
    with duckdb.connect(config={"threads": 2}) as con:
        for negated in (False, True):
            sql = (
                f"SELECT i FROM unnest(?::{dtype}[]) WITH ORDINALITY t(cell, i) "
                f"WHERE {compare.predicate('cell', negated=negated)}"
            )
            for probe in probes:
                bound = compare.parameter([probe])
                expected = {
                    i
                    for i, cell in enumerate(cells, 1)
                    if cell is not None and set(bound).isdisjoint(compare.members(cell)) == negated
                }
                actual = {i for (i,) in con.execute(sql, [cells, bound]).fetchall()}
                for i in sorted(actual ^ expected):
                    differences.append(f"{negated=}, {probe=!r}, cell={cells[i - 1]!r}")
    if differences:
        pytest.fail(f"{len(differences)} disagreements: {examples(differences)}")


def test_joined_trait_matches_itself() -> None:
    compare = key_compare.lane_compare("gwas_catalog", "associations", "efo_traits")
    value = "EFO_0004611,EFO_1"
    sql = f"SELECT 1 FROM (SELECT ? AS cell) WHERE {compare.predicate('cell')}"
    with duckdb.connect() as con:
        assert con.execute(sql, [[{"efo_id": value}], compare.parameter([value])]).fetchall() == [(1,)]


def test_folded_sql_uses_the_formats_unicode_key() -> None:
    """Case folding may expand one character. Interior whitespace remains significant."""
    cells = ["\u2003Straße\t", " STRASSE ", "Stra ße", "\tİ", "I\u0307", "Σ", "ς", None]
    compare = key_compare.lane_compare("constraint", "gnomad_constraint", "gene")
    sql = f"SELECT cell FROM unnest(?::VARCHAR[]) WITH ORDINALITY t(cell, i) WHERE {compare.predicate('cell')} ORDER BY i"
    with duckdb.connect() as con:
        for raw in cells[:-1]:
            expected = [cell for cell in cells if cell is not None and gene_key(cell) == gene_key(raw)]
            assert [
                cell for (cell,) in con.execute(sql, [cells, compare.parameter([raw])]).fetchall()
            ] == expected


def test_numeric_rsid_predicate_withholds_null_cells_and_ignores_unreadable_keys() -> None:
    compare = key_compare.lane_compare("dbsnp_history", "merged", "rs")
    keys = compare.parameter([" RS012345 ", "rs345.1", "rs" + "9" * 30])
    with duckdb.connect() as con:
        for negated, expected in [(False, 12345), (True, 345)]:
            sql = f"SELECT rs FROM unnest(?::BIGINT[]) t(rs) WHERE {compare.predicate('rs', negated=negated)}"
            assert con.execute(sql, [[345, 12345, None], keys]).fetchall() == [(expected,)]


def test_rsid_spelling_reaches_the_pinned_index(
    tmp_path: Path, ensembl_split_core, no_ambient_caches
) -> None:
    core = ensembl_split_core(tmp_path / "core")
    index = build_rsid_index(core, tmp_path / "index").out_dir
    rsid = "rs1555461597"
    expected = lookup_loci(core, [rsid], [])[0][rsid]
    aliases = [f"\t{rsid.upper()} ", rsid[2:]]
    got, _, warnings = lookup_loci(core, aliases, [], rsid_index=index)
    assert got == dict.fromkeys(aliases, expected)
    assert not warnings


def test_each_declared_compare_pins_its_wire_description() -> None:
    declared = {
        (compare.fold, compare.separator, compare.rsid, compare.normalize is not None, compare.described)
        for tables in key_compare.KEY_COMPARES.values()
        for columns in tables.values()
        for compare in columns.values()
    }
    assert declared == {
        (False, None, False, False, "exactly"),
        (False, None, False, True, "with the key normalized"),
        (False, None, False, True, "by key_curie on each efo_id"),
        (False, None, False, True, "by stable Ensembl gene ID"),
        (False, None, False, True, "by tissue name using key_text"),
        (False, None, True, False, "as an rsID (`RS334` is `rs334`)"),
        (False, None, True, False, "as an rsID's number (`RS334` and `334` are 334)"),
        (True, None, False, False, "by gene_key"),
        (True, ";", False, False, "by gene_key, member by member of a ';'-joined cell"),
    }


_SQL_LAMBDA_FUNCTIONS = re.compile(r"\blist_(?:transform|filter|apply|reduce|sort)\(")
_ARROW_LAMBDA = re.compile(r"\b[A-Za-z_]\w*\s*->")


def _literal_text(node: ast.Constant | ast.JoinedStr) -> str:
    """A string literal's text, an f-string's placeholders as `{}`."""
    if isinstance(node, ast.Constant):
        return str(node.value)
    return "".join(str(part.value) if isinstance(part, ast.Constant) else "{}" for part in node.values)


def test_no_sql_lambda_uses_the_arrow_that_duckdb_2_refuses() -> None:
    """duckdb 2.0 refuses `x -> ...` in a list lambda (RM629); `lambda x: ...` reads from 1.3.0 on, the floor."""
    package = Path(key_compare.__file__).resolve().parent
    arrows: list[str] = []
    for path in sorted(package.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr) or (
                isinstance(node, ast.Constant) and isinstance(node.value, str)
            ):
                text = _literal_text(node)
                if _SQL_LAMBDA_FUNCTIONS.search(text) and _ARROW_LAMBDA.search(text):
                    arrows.append(f"{path.name}:{node.lineno}")
    assert arrows == []
