"""Paper-only scores, from the supplement's bytes through the public command and compiler."""

import csv
import gzip
from collections.abc import Iterator, Sequence
from dataclasses import asdict, fields
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, reverse_module, validate_spec
from just_dna_compiler.draft import DraftError, PartialRow, append_partial_rows
from just_dna_enricher import download, ensembl, licensing, prs_supplement_draft
from just_dna_enricher.cli import app
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.drafting import DRAFT_PROVIDERS
from just_dna_enricher.licensing import sources_path
from just_dna_enricher.prs_supplement_draft import (
    PRS_SUPPLEMENT_STUB_REASONS,
    SupplementDraftResult,
    draft_model_terms,
)
from just_dna_enricher.verification import examples
from just_dna_format.alleles import reverse_complement
from just_dna_format.scoring import ModelTermRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from typer.testing import CliRunner

type Sites = dict[str, tuple[str, str] | None]

# First 40 consecutive records from dianguan0105/Custom-Personal-Genome-Interpretation at 15fe28a.
FIXTURE = Path(__file__).parent / "fixtures/prs_supplement/metaprs_weights.tsv"
PAPER = "European Heart Journal Table S3"
HEADER = "rsid,effect_allele,other_allele,weight,eaf\n"


@pytest.fixture
def spec(tmp_path: Path) -> Path:
    path = tmp_path / "spec"
    path.mkdir()
    template = Path(__file__).resolve().parents[2] / "reference_examples/pleiotropy_tradeoff/module_spec.yaml"
    (path / "module_spec.yaml").write_bytes(template.read_bytes())
    return path


@pytest.fixture
def sites(monkeypatch: pytest.MonkeyPatch) -> Sites:
    """An omitted key is an answered absence. None is an unreachable request."""
    records: Sites = {}

    def answer(
        self: ensembl.EnsemblResolver, rsids: Sequence[str]
    ) -> Iterator[tuple[str, ensembl.RsidAnswer]]:
        for rsid in rsids:
            if rsid not in records:
                yield rsid, ([], "ensembl-rest")
            elif (site := records[rsid]) is None:
                yield rsid, (None, None)
            else:
                yield (
                    rsid,
                    (
                        [{"chrom": "1", "start": int(rsid[2:]), "ref": site[0], "alts": site[1]}],
                        "ensembl-rest",
                    ),
                )

    monkeypatch.setattr(download, "ensure_snapshot", lambda *args, **kwargs: None)
    monkeypatch.setattr(ensembl.EnsemblResolver, "resolve_rsids_batched", answer)
    return records


def invoke(spec: Path, path: Path, *opts: str, success: bool = True) -> str:
    result = CliRunner().invoke(
        app,
        [
            "draft-model-terms",
            str(spec),
            "--file",
            str(path),
            "--model",
            "metaPRS",
            "--source",
            PAPER,
            "--use",
            "non-commercial",
            *opts,
        ],
    )
    if success:
        assert result.exit_code == 0, (result.output, result.exception)
    else:
        assert result.exit_code != 0
    return result.output


def read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def write(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def contents(path: Path) -> dict[str, bytes]:
    return {f.name: f.read_bytes() for f in path.iterdir()}


@pytest.mark.parametrize(
    ("effect", "other", "site", "reason", "written", "alts"),
    [
        ("A", "C", None, "prs_supplement_strand_not_asked", TEMPLATE_PLACEHOLDER, ""),
        ("A", "C", (), "prs_supplement_locus_absent", TEMPLATE_PLACEHOLDER, ""),
        ("A", "T", ("A", "T"), "prs_supplement_palindromic", TEMPLATE_PLACEHOLDER, ""),
        ("A", "C", ("A", "C"), "forward", "A", ""),
        ("A", "C", ("T", "G"), "flipped", "T", ""),
        ("A", "C", ("A", "C,G,T"), "prs_supplement_strand_ambiguous", TEMPLATE_PLACEHOLDER, ""),
        ("A", "C", ("A", "G"), "prs_supplement_alleles_not_at_site", TEMPLATE_PLACEHOLDER, ""),
        ("A", "", ("A", "C"), "no_witness", "A", ""),
        ("A", "", ("A", "T"), "prs_supplement_palindromic", TEMPLATE_PLACEHOLDER, ""),
        ("A", "", ("T", "C"), "prs_supplement_no_witness", TEMPLATE_PLACEHOLDER, ""),
        ("AC", "A", ("AC", "A"), "forward", "AC", "A"),
        # The counted allele is the ALT, which is how a score usually counts an insertion.
        ("AC", "A", ("A", "AC"), "forward", "AC", "AC"),
        ("A", "AC", ("AC", "A"), "forward", "A", "A"),
        ("GT", "T", ("AC", "A"), "flipped", "AC", ""),
    ],
)
def test_strand(
    spec: Path,
    sites: Sites,
    effect: str,
    other: str,
    site: tuple[str, str] | tuple[()] | None,
    reason: str,
    written: str,
    alts: str,
) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + f"rs1,{effect},{other},0.1200,0.87\n")
    if site is None or len(site) == 2:
        sites["rs1"] = site
    output = invoke(spec, path)
    assert f"{reason}: 1 (rs1)" in output
    if reason == "flipped":
        assert "flipped: 1" in output and "rs1" in output
    (row,) = read(spec / "model_terms.csv")
    assert (row["effect_allele"], row["alts"], row["coefficient"], row["effect_allele_frequency"]) == (
        written,
        alts,
        "0.12",
        "0.87",
    )
    assert row["ref"] == (site[0] if alts and site else "")
    assert row["chrom"] == row["start"] == row["covariate"] == ""
    assert "other_allele" not in row
    assert not (spec / "resolution.csv").exists()


def test_published_slice(spec: Path, sites: Sites) -> None:
    path = spec.parent / FIXTURE.name
    # The transcription has neither an indel nor a malformed witness. Exercise both
    # alongside the unedited slice, in exactly the paper's six-column shape.
    path.write_bytes(FIXTURE.read_bytes() + b"rs1\tAC\tA\t0.1230\tNA\t0.2\nrs2\tT\tN\t-0.1\t\t0.3\n")
    with path.open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    groups: dict[str, list[str]] = {}
    for index, row in enumerate(rows):
        rsid, effect, other = (row[k] for k in ("# rsid", "effect_allele", "other_allele"))
        if other == "N":
            group = "refused"
        elif len(effect) > 1:
            group = "forward"
            sites[rsid] = (effect, other)
        elif float(row["metaprs_weight"]) == 0:
            group = "zero"
        elif index % 5 == 0:
            group = "absent"
        elif reverse_complement(effect) == other:
            group = "palindromic"
            sites[rsid] = (effect, other)
        elif index % 2:
            group = "flipped"
            flipped_effect, flipped_other = reverse_complement(effect), reverse_complement(other)
            assert flipped_effect is not None and flipped_other is not None
            sites[rsid] = (flipped_effect, flipped_other)
        else:
            group = "forward"
            sites[rsid] = (effect, other)
        groups.setdefault(group, []).append(rsid)
    assert set(groups) == {"zero", "forward", "flipped", "palindromic", "absent", "refused"}
    opts = ("--column", "coefficient=metaprs_weight", "--citation", "pmid:12345")
    output = invoke(spec, path, *opts)
    terms = read(spec / "model_terms.csv")
    assert {r["rsid"] for r in terms if r["effect_allele"] == TEMPLATE_PLACEHOLDER} == set(
        groups["palindromic"] + groups["absent"]
    )
    assert {r["rsid"] for r in terms if r["effect_allele"] != TEMPLATE_PLACEHOLDER} == set(
        groups["forward"] + groups["flipped"]
    )
    assert len(terms) + len(groups["zero"]) + len(groups["refused"]) == len(rows)
    assert all(not r["gene"] and not r["effect_allele_frequency"] for r in terms)
    assert (
        f"forward {len(groups['forward'])} (including 0 no_witness), flipped {len(groups['flipped'])}, stubbed {len(groups['absent']) + len(groups['palindromic'])}, refused {len(groups['refused'])}, zero dropped {len(groups['zero'])}"
        in output
    )
    assert f"zero coefficients dropped: {len(groups['zero'])}" in output
    assert f"frequency withheld: {len(terms)}" in output and "maf" in output
    assert "columns dropped: 1 (gene)" in output
    assert f"prs_supplement_locus_absent: {len(groups['absent'])}" in output and "only Ensembl" in output
    assert examples(groups["flipped"]) in output
    (outcome,) = read(spec / "meta.csv")
    assert (outcome["link"], outcome["members"], outcome["conclusion"], outcome["pmid"]) == (
        "identity",
        "model_terms[model=metaPRS]",
        "",
        "12345",
    )
    before = contents(spec)
    assert "0 terms added" in invoke(spec, path, *opts)
    assert contents(spec) == before


def test_typeset_minus_in_published_weights(spec: Path) -> None:
    with FIXTURE.open() as handle:
        weights = {
            row["# rsid"]: float(row["metaprs_weight"])
            for row in csv.DictReader(handle, delimiter="\t")
            if float(row["metaprs_weight"]) != 0
        }
    path = spec.parent / FIXTURE.name
    path.write_text(FIXTURE.read_text().replace("-", "−"))
    invoke(spec, path, "--offline", "--column", "coefficient=metaprs_weight")
    assert {r["rsid"]: float(r["coefficient"]) for r in read(spec / "model_terms.csv")} == weights


@pytest.mark.parametrize(
    ("beta", "eaf", "bp"),
    [("−0.12", "0.12", "0"), ("-0.12", "1.2e−1", "0"), ("-0.12", "0.12", "−0")],
)
def test_typeset_minus_in_numeric_cells(spec: Path, beta: str, eaf: str, bp: str) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(f"chr,bp,ea,beta,eaf\n1,{bp},A,{beta},{eaf}\n")
    output = invoke(spec, path, "--offline")
    assert "refused 0" in output
    (row,) = read(spec / "model_terms.csv")
    assert (row["coefficient"], row["effect_allele_frequency"], row["start"]) == ("-0.12", "0.12", "0")


@pytest.mark.parametrize(
    ("beta", "eaf", "bp", "field", "rejected"),
    [
        ("1", "−0.12", "1", "effect_allele_frequency", "-0.12"),
        ("1", "", "−1", "start", "-1"),
        ("–0.12", "", "1", "coefficient", "–0.12"),
        ("-0.12 (-0.14, -0.097)", "", "1", "coefficient", "-0.12 (-0.14, -0.097)"),
    ],
)
def test_numeric_refusals_after_minus_fold(
    spec: Path, beta: str, eaf: str, bp: str, field: str, rejected: str
) -> None:
    path = spec.parent / "terms.tsv"
    path.write_text(f"rsid\tchr\tbp\tea\tbeta\teaf\nrs1\t1\t{bp}\tA\t{beta}\t{eaf}\n")
    output = invoke(spec, path, "--offline")
    assert f"invalid {field}: 1 (rs1 {rejected!r})" in output
    assert not (spec / "model_terms.csv").exists()


@pytest.mark.parametrize(
    "cell",
    [
        "-0.12 (-0.14, -0.097)",
        "-0.12 [-0.14; -0.097]",
        "-0.12 (-0.14 to -0.097)",
        "-0.12 [-0.14 - -0.097]",
        "-0.12 (-0.14--0.097)",
        "−0.12 [−0.14–−0.097]",
        "-0.12 (95% CI: -0.14, -0.097)",
        "-0.12 [90% CI -0.14 to -0.097]",
        "-0.12 99% CI (-0.14, -0.097)",
        "-1.2e−1(-1.4e-1--9.7e-2)",
        "-.12 [-.12, -.12]",
    ],
)
def test_packed_estimate(spec: Path, cell: str) -> None:
    path = spec.parent / "terms.tsv"
    path.write_text(f"rsid\tea\tbeta\nrs1\tA\t{cell}\n")
    result = draft_model_terms(
        spec,
        path,
        model="metaPRS",
        source=PAPER,
        declared_use="unstated",
        packed=["coefficient"],
        offline=True,
    )
    assert result.packed_cells == 1 and result.refused == 0
    (row,) = read(spec / "model_terms.csv")
    assert float(row["coefficient"]) == -0.12


def test_packed_plain_numbers(spec: Path) -> None:
    with FIXTURE.open() as handle:
        weights = {
            row["# rsid"]: float(row["metaprs_weight"])
            for row in csv.DictReader(handle, delimiter="\t")
            if float(row["metaprs_weight"]) != 0
        }
    result = draft_model_terms(
        spec,
        FIXTURE,
        model="metaPRS",
        source=PAPER,
        declared_use="unstated",
        column=["coefficient=metaprs_weight"],
        packed=["coefficient"],
        offline=True,
    )
    assert result.packed_cells == 0
    assert {r["rsid"]: float(r["coefficient"]) for r in read(spec / "model_terms.csv")} == weights


def test_packed_refusals(spec: Path) -> None:
    cells = [
        "0.12 ± 0.01",
        "0.12 (0.003)",
        "0.12 (0.13, 0.14)",
        "0.12 [0.1, 0.11]",
        "0.12 (0.10, 0.14]",
        "0.12 (0.10, 0.14) (0.11, 0.13)",
        "0.12 (0.1—0.2)",
        "0.12 (0.10, 0.14) text",
        "0.12 (0.1, inf)",
        "0.12 (0.120000000000000001, 0.13)",
        "0.12 (0.14, 0.10)",
        "text",
    ]
    path = spec.parent / "terms.tsv"
    rows = {f"rs{i}": cell for i, cell in enumerate(cells, 1)}
    path.write_text("rsid\tea\tbeta\n" + "".join(f"{rsid}\tA\t{cell}\n" for rsid, cell in rows.items()))
    result = draft_model_terms(
        spec,
        path,
        model="metaPRS",
        source=PAPER,
        declared_use="unstated",
        packed=["coefficient"],
        offline=True,
    )
    reason = "coefficient not an estimate with its interval"
    rejected = [f"{rsid} {cell!r}" for rsid, cell in rows.items()]
    assert result.groups == {reason: rejected}
    assert result.group_kinds == {reason: "refused"}
    assert result.refused == len(rows) and result.packed_cells == 0
    assert [line for line in result.lines() if "not an estimate with its interval" in line] == [
        f"{reason}: {len(rows)} ({examples(rejected)})"
    ]
    assert not (spec / "model_terms.csv").exists()


def test_packed_cli(spec: Path) -> None:
    path = spec.parent / "bell.tsv"
    path.write_text(
        "rsid\tchr\tbp\tea\tEffect in SD (95% CI) #4\teaf\n"
        "rs1\t1\t12 [11,13]\tA\t-0.12 (-0.14, -0.097)\t0.3 (0.2 to 0.4)\n"
        "rs2\t1\t13\tA\t0.21\t\n"
    )
    opts = ("--offline", "--column", "coefficient=Effect in SD (95% CI) #4")
    packed = ("--packed", "coefficient", "--packed", "frequency", "--packed", "start")
    output = invoke(spec, path, *opts, *packed)
    assert "3 packed cells" in output.splitlines()[0]
    assert {
        (r["rsid"], r["coefficient"], r["effect_allele_frequency"], r["start"])
        for r in read(spec / "model_terms.csv")
    } == {("rs1", "-0.12", "0.3", "12"), ("rs2", "0.21", "", "13")}
    before = contents(spec)
    assert "0 terms added" in invoke(spec, path, *opts, *packed)
    assert contents(spec) == before


def test_packed_only_named_fields_and_withheld_frequency(spec: Path) -> None:
    path = spec.parent / "terms.tsv"
    path.write_text("rsid\tea\tbeta\tmaf\nrs1\tA\t-0.12 (-0.14, -0.097)\t0.3\nrs2\tA\t1\t0.3 [0.2,0.4]\n")
    output = invoke(spec, path, "--offline", "--packed", "frequency")
    assert "invalid coefficient: 1" in output and "frequency withheld: 1" in output
    (row,) = read(spec / "model_terms.csv")
    assert row["rsid"] == "rs2" and row["effect_allele_frequency"] == ""


def test_unknown_packed_field_before_read(spec: Path) -> None:
    with pytest.raises(DraftError, match="unknown --packed field") as error:
        draft_model_terms(
            spec,
            spec.parent / "absent.tsv",
            model="metaPRS",
            source=PAPER,
            declared_use="unstated",
            packed=["coefficient", "rsid"],
        )
    assert "'rsid'" in str(error.value) and "coefficient, frequency, start" in str(error.value)
    path = spec.parent / "empty.tsv"
    path.touch()
    output = invoke(spec, path, "--packed", "beta", success=False)
    assert "unknown --packed field 'beta'" in output


def test_packed_help() -> None:
    help_text = CliRunner().invoke(app, ["draft-model-terms", "--help"])
    assert "Read an estimate with its interval" in " ".join(help_text.output.replace("│", " ").split())


def test_rows_before_strand(spec: Path, sites: Sites) -> None:
    path = spec.parent / "bad.csv"
    path.write_text(
        HEADER
        + ",A,G,1,\nrs2,X,A,1,\nrs3,A,N,1,\nrs4,,T,1,\nrs5,A,C,nope,\nrs6,A,C,-0.0,\nrs7,A,C,2,\nRS7,C,A,3,\n"
    )
    output = invoke(spec, path, "--offline")
    assert {r["rsid"] for r in read(spec / "model_terms.csv")} == {"rs7"}
    assert all(
        fragment in output
        for fragment in (
            "missing locus",
            "non-ACGT allele",
            "'X'",
            "'N'",
            "empty effect_allele",
            "invalid coefficient",
            "'nope'",
            "repeated locus",
            "zero coefficients dropped: 1",
        )
    )


@pytest.mark.parametrize(
    ("header", "options", "message"),
    [
        ("rsid,ea,beta,weight", (), "beta, weight"),
        ("rsid,a1,weight", (), "missing effect_allele"),
        ("rsid,ea,metaprs_weight", (), "missing coefficient"),
        ("rsid,ea,beta", ("--column", "weight"), "FIELD=HEADER"),
    ],
)
def test_header_refusal(spec: Path, header: str, options: tuple[str, ...], message: str) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(header + "\n")
    before = contents(spec)
    output = invoke(spec, path, "--offline", *options, success=False)
    assert message in output
    if options:
        assert "FIELD=HEADER" in output
    if "beta,weight" in header:
        assert "ambiguous" in output
    assert contents(spec) == before


def test_column_help() -> None:
    help_text = CliRunner().invoke(app, ["draft-model-terms", "--help"])
    assert "An empty header leaves the field unread" in " ".join(help_text.output.replace("│", " ").split())


@pytest.mark.parametrize("name", ["effect_allele", "coefficient"])
def test_required_column_cannot_be_unread(spec: Path, name: str) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER)
    before = contents(spec)
    output = invoke(spec, path, "--column", f"{name}=", success=False)
    assert f"{name} is required. Use --column {name}=HEADER" in output
    assert contents(spec) == before


@pytest.mark.parametrize("options", [("unknown=",), ("start=", "start="), ("start=", "start=Position")])
def test_invalid_unread_override(spec: Path, options: tuple[str, ...]) -> None:
    path = spec.parent / "terms.csv"
    path.write_text("SNP,Position,EA,Beta\n")
    output = invoke(spec, path, *(arg for opt in options for arg in ("--column", opt)), success=False)
    assert "one --column FIELD=HEADER per field" in output and repr(options[-1]) in output


def test_unread_field_skips_even_ambiguous_aliases(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text("rsID,EA,Beta,MAF,EAF\nrs1,A,1,0.2,0.8\n")
    output = invoke(spec, path, "--offline", "--column", "frequency=")
    assert "fields left unread: 1 (frequency)" in output
    assert "columns dropped: 2 (MAF, EAF)" in output
    assert read(spec / "model_terms.csv")[0]["effect_allele_frequency"] == ""


@pytest.fixture
def supplement(spec: Path, sites: Sites) -> tuple[Path, dict[str, str]]:
    """Give a published term Cho's headers and a position that disagrees with its GRCh38 placement."""
    with FIXTURE.open() as handle:
        term = next(csv.DictReader(handle, delimiter="\t"))
    rsid = term["# rsid"]
    reference = Path(__file__).resolve().parents[2] / "reference_examples/metaprs_cad/resolution.csv"
    locus = next(row for row in read(reference) if row["rsid"] == rsid)
    sites[rsid] = (locus["ref"], locus["alts"])
    path = spec.parent / "terms.csv"
    write(
        path,
        [
            {
                "SNP": rsid,
                "Chromosome": locus["chrom"],
                "Position": str(int(locus["start"]) + 1),
                "EA": term["effect_allele"],
                "OA": term["other_allele"],
                "Beta": term["metaprs_weight"],
            }
        ],
    )
    return path, locus


@pytest.mark.parametrize("option", ["start=", "start=   "])
def test_unread_position(spec: Path, supplement: tuple[Path, dict[str, str]], option: str) -> None:
    path, locus = supplement
    result = draft_model_terms(
        spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial", column=[option]
    )
    assert result.dropped_columns == ["Chromosome", "Position"]
    assert "fields left unread: 1 (start)" in result.lines()
    # A patch adds no data channel: the unread list is no dataclass field, so `asdict()` is unchanged (RM627).
    assert not any("unread" in f.name for f in fields(result)) and not any(
        "unread" in k for k in asdict(result)
    )
    (row,) = read(spec / "model_terms.csv")
    assert (row["rsid"], row["chrom"], row["start"]) == (locus["rsid"], "", "")


@pytest.mark.parametrize("header", ["Chromosome", "Chr"])
def test_draft_by_rsid_alone(spec: Path, supplement: tuple[Path, dict[str, str]], header: str) -> None:
    path, locus = supplement
    path.write_text(path.read_text().replace("Chromosome", header))
    output = invoke(spec, path, "--column", "chrom=", "--column", "start=")
    assert f"columns dropped: 2 ({header}, Position)" in output
    assert "fields left unread: 2 (chrom, start)" in output
    (row,) = read(spec / "model_terms.csv")
    assert (row["rsid"], row["chrom"], row["start"]) == (locus["rsid"], "", "")
    assert row["effect_allele"] == read(path)[0]["EA"]


@pytest.mark.parametrize("placement", ["absent", "agrees", "disagrees"])
def test_default_half_coordinate(spec: Path, supplement: tuple[Path, dict[str, str]], placement: str) -> None:
    path, locus = supplement
    (published,) = read(path)
    if placement == "agrees":
        published["Position"] = locus["start"]
        write(path, [published])
    output = invoke(spec, path)
    assert "columns dropped: 1 (Chromosome)" in output and "fields left unread" not in output
    (term,) = read(spec / "model_terms.csv")
    assert (term["rsid"], term["chrom"], term["start"]) == (locus["rsid"], "", published["Position"])
    assert term["effect_allele"] == published["EA"]

    if placement != "absent":
        write(spec / "resolution.csv", [locus])
    checked = validate_spec(spec, strict=True)
    assert checked.valid, checked.errors
    out = spec.parent / "out"
    compiled = compile_module(spec, out, strict=True)
    assert compiled.success, compiled.errors
    for report in (checked, compiled):
        assert ("positional_identity_contradicted" in report.warnings_summary) == (placement == "disagrees")
        assert ("positional_rows_unjoinable" in report.warnings_summary) == (placement != "agrees")
    placed = pl.read_parquet(out / "model_terms.parquet")
    assert placed.item(0, "chrom") == (locus["chrom"] if placement == "agrees" else None)
    assert placed.item(0, "start") == int(published["Position"])
    back = spec.parent / "back"
    reverse_module(out, back)
    (restored,) = read(back / "model_terms.csv")
    assert (restored["chrom"], restored["start"]) == ("", published["Position"])


@pytest.mark.parametrize(
    ("header", "option", "expected"),
    [
        ("maf", (), ""),
        ("maf", ("--frequency-of", "effect"), "0.39"),
        ("EAF", ("--frequency-of", "minor"), ""),
        ("allelefrequency_effect", (), "0.39"),
        ("freq", (), ""),
    ],
)
def test_gzip_and_frequency(spec: Path, header: str, option: tuple[str, ...], expected: str) -> None:
    path = spec.parent / "terms.csv.gz"
    with gzip.open(path, "wt") as handle:
        handle.write(f" # SNP,A1,A2,BETA,{header},traits\nrs1,T,C,1,0.3900,cad\n")
    output = invoke(
        spec, path, "--offline", "--column", "effect_allele=A1", "--column", "other_allele=A2", *option
    )
    assert "columns dropped: 1 (traits)" in output
    assert read(spec / "model_terms.csv")[0]["effect_allele_frequency"] == expected


def test_laps_and_compile(spec: Path, sites: Sites) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,0.1000,\nrs2,C,A,0.2,\n")
    before = contents(spec)
    opts = ("--phenotype", "CAD", "--citation", "doi:10.1234/test")
    invoke(spec, path, "--offline", "--dry-run", *opts)
    assert contents(spec) == before
    first_lap = invoke(spec, path, "--offline", *opts)
    assert "2 terms added" in first_lap and "prs_supplement_strand_not_asked: 2" in first_lap
    before = contents(spec)
    second_lap = invoke(spec, path, "--offline", *opts)
    path.write_text(path.read_text().replace("0.2,", "0.3,"))
    third_lap = invoke(spec, path, "--offline", *opts)
    assert "differs: 1" in third_lap
    assert "already_present: 2" in second_lap and "differs:" not in second_lap
    assert "already_present: 1" in third_lap
    difference = next(line for line in third_lap.splitlines() if line.startswith("differs: 1"))
    assert "rs2" in difference and "coefficient" in difference and "0.2" in difference and "0.3" in difference
    assert contents(spec) == before
    (source,) = read(sources_path(spec, error=DraftError))
    assert (source["source"], source["layer"], source["declared_use"]) == (
        PAPER,
        "annotation",
        "non_commercial",
    )
    assert source["license"] == source["commercial_use"] == source["redistribution"] == ""
    sites.update(rs1=("A", "C"), rs2=("A", "C"))
    path.write_text(path.read_text().replace("0.3,", "0.20,"))
    before = contents(spec)
    assert "already_present: 2" in invoke(spec, path, *opts)
    assert contents(spec) == before
    (meta,) = read(spec / "meta.csv")
    assert meta["phenotype"] == "CAD" and meta["doi"] == "10.1234/test"
    refused = compile_module(spec, spec.parent / "out")
    assert not refused.success and any(
        TEMPLATE_PLACEHOLDER in str(e) and "model_terms" in str(e) for e in refused.errors
    )
    row, other = read(spec / "model_terms.csv")
    assert other["coefficient"] == "0.2"
    row["effect_allele"] = "C"  # Deliberately different from the online drafter's answer.
    other["effect_allele"] = "C"
    write(spec / "model_terms.csv", [row, other])
    before = contents(spec)
    assert "outcome already exists" in invoke(spec, path, *opts)
    assert contents(spec) == before
    first = compile_module(spec, spec.parent / "out")
    assert first.success and first.manifest, first.errors
    back = spec.parent / "back"
    reverse_module(spec.parent / "out", back)
    second = compile_module(back, spec.parent / "again")
    assert second.success and second.manifest, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest
    # A curator establishes the paper's restriction. Only then is stripping the declaration a refusal.
    source["commercial_use"] = "false"
    write(sources_path(spec, error=DraftError), [source])
    assert compile_module(spec, spec.parent / "licensed").success
    source["declared_use"] = ""
    write(sources_path(spec, error=DraftError), [source])
    refused = compile_module(spec, spec.parent / "refused")
    assert not refused.success and any("no non-commercial declaration" in str(e) for e in refused.errors)


def test_report_compares_only_supplied_cells_by_canonical_match(spec: Path, sites: Sites) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,0.2,0.5\nrs2,AC,A,1,\nrs3,A,,1,\n")
    sites.update(rs1=("A", "C"), rs2=("A", "AC"), rs3=("A", "C"))
    first = draft_model_terms(spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial")
    table = spec / "model_terms.csv"
    rows = read(table)
    assert first.report and first.report.written and first.report.path == table
    assert len(first.report.added) == first.added == len(rows)
    rows[0].update(rsid="RS1", model="METAPRS", coefficient="0.20", effect_allele="a", gene="APOE")
    rows[2].update(effect_allele_frequency="0.1")
    write(table, list(reversed(rows)))
    path.write_text(HEADER + "rs1,A,C,0.2,0\nrs2,A,AG,1,\nrs3,A,,1,\n")
    sites["rs2"] = ("AG", "A")
    before = contents(spec)
    result = draft_model_terms(
        spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial", dry_run=True
    )
    assert result.report and not result.report.written
    assert result.group_kinds["no_witness"] == "drafted"
    assert [o.status for o in result.report.outcomes] == ["differs", "differs", "already_present"]
    frequency, event = result.report.differs
    assert frequency.differences == {"effect_allele_frequency": ("0.5", 0.0)}
    assert event.differences == {"effect_allele": ("AC", "A"), "ref": ("A", "AG"), "alts": ("AC", "A")}
    assert contents(spec) == before


def test_difference_examples_are_bounded(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    with FIXTURE.open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    path.write_text(HEADER + "".join(f"{r['# rsid']},A,C,1,\n" for r in rows))
    invoke(spec, path, "--offline")
    path.write_text(path.read_text().replace(",1,", ",2,"))
    result = draft_model_terms(
        spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial", offline=True
    )
    assert result.report and not result.report.already_present
    assert len(result.report.differs) == len(rows)
    shown = examples([str(row) for row in result.report.differs])
    assert "more" in shown and f"differs: {len(rows)} ({shown})" in result.lines()


def test_invalid_append_line(spec: Path) -> None:
    # The drafter validates before handing off. Exercise the renderer with a real rejected append.
    provider = DRAFT_PROVIDERS["prs_supplement"]
    partial = PartialRow(ModelTermRow, {"rsid": "rs1"}, (), provider.match_on)
    result = SupplementDraftResult()
    result.report = append_partial_rows(spec, provider.table, [partial])
    assert "invalid: 1" in result.lines()


def test_no_contribution(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,-0.00,\n")
    before = contents(spec)
    assert "0 terms added" in invoke(spec, path, "--offline")
    result = draft_model_terms(spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial")
    assert result.report is None
    assert contents(spec) == before


def test_registered_judgement() -> None:
    provider = DRAFT_PROVIDERS["prs_supplement"]
    assert provider.kind == "judgement"
    assert provider.match_on == ("model", "phenotype", "rsid", "chrom", "start", "covariate")


def test_snapshot_by_position_and_id(spec: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = spec.parent / "cache/data"
    data.mkdir(parents=True)
    pl.DataFrame(
        {
            "id": ["rs1801133", "rs429358"],
            "chrom": ["1", "19"],
            "start": [11856377, 44908683],
            "ref": ["G", "T"],
            "alt": ["A", "C"],
        }
    ).write_parquet(data / "chr.parquet")
    monkeypatch.setenv("JUST_DNA_ENSEMBL_CACHE", str(data.parent))
    path = spec.parent / "terms.csv"
    path.write_text("rsid,chr,bp,ea,oa,beta\n,chr1,011856377,G,A,1\n,1,11856377,A,G,2\nrs429358,,,A,G,3\n")
    output = invoke(spec, path, "--offline")
    assert "repeated locus" in output
    assert {
        (r["rsid"], r["chrom"], r["start"], r["effect_allele"]) for r in read(spec / "model_terms.csv")
    } == {("", "1", "11856377", "G"), ("rs429358", "", "", "T")}


def test_injected_client(spec: Path, sites: Sites, monkeypatch: pytest.MonkeyPatch) -> None:
    resolver = ensembl.EnsemblResolver()
    clients = LookupClients(ensembl=resolver)
    calls = []

    def answer(rsids: Sequence[str]) -> Iterator[tuple[str, ensembl.RsidAnswer]]:
        calls.append(list(rsids))
        for rsid in rsids:
            yield rsid, (None, None)

    monkeypatch.setattr(resolver, "resolve_rsids_batched", answer)
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\nrs2,A,G,0,\n")
    try:
        draft_model_terms(spec, path, model="s", source=PAPER, declared_use="commercial", clients=clients)
    finally:
        clients.close()
    assert calls == [["rs1"]]
    assert read(sources_path(spec, error=DraftError))[0]["declared_use"] == "commercial"


@pytest.mark.parametrize(
    ("opts", "message"),
    [
        (("--citation", "9781"), "--citation must be pmid:N or doi:X"),
        (("--frequency-of", "reference"), "--frequency-of"),
        (("--source", TEMPLATE_PLACEHOLDER), "paper name"),
        (("--model", "bad]"), "invalid outcome"),
    ],
)
def test_invalid_options_leave_spec_untouched(spec: Path, opts: tuple[str, ...], message: str) -> None:
    before = contents(spec)
    output = invoke(
        spec, FIXTURE, "--column", "coefficient=metaprs_weight", "--offline", *opts, success=False
    )
    assert message in output
    if opts[0] == "--citation":
        assert "--citation must be pmid:N or doi:X" in output
    if opts[0] == "--source":
        assert "paper name" in output
    if opts[0] == "--model":
        assert "invalid outcome" in output
    assert contents(spec) == before


def test_a_bound_handle_cannot_be_drafted_as_local(spec: Path) -> None:
    (spec / "pgs.csv").write_text("pgs_id,model\nPGS000135,METAPRS\n")
    before = contents(spec)
    assert "bound to a Catalog score" in invoke(
        spec, FIXTURE, "--column", "coefficient=metaprs_weight", "--offline", success=False
    )
    assert contents(spec) == before


def test_failure_after_a_partial_batch_is_unknown(
    spec: Path, sites: Sites, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupted(
        self: ensembl.EnsemblResolver, rsids: Sequence[str]
    ) -> Iterator[tuple[str, ensembl.RsidAnswer]]:
        yield rsids[0], ([], "ensembl-rest")
        raise ensembl.EnsemblError("temporary outage")

    monkeypatch.setattr(ensembl.EnsemblResolver, "resolve_rsids_batched", interrupted)
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\nrs2,A,C,2,\n")
    output = invoke(spec, path)
    assert "prs_supplement_locus_absent: 1 (rs1)" in output
    assert "prs_supplement_strand_not_asked: 1 (rs2)" in output


def test_keeps_curated_event_and_source_on_later_laps(spec: Path, sites: Sites) -> None:
    # Neither published allele is the REF, so the pair names no REF/ALT event by itself.
    sites["rs1"] = ("A", "AC,ACC")
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,AC,ACC,1,\n")
    assert "indel event needs review" in invoke(spec, path)
    (row,) = read(spec / "model_terms.csv")
    assert row["effect_allele"] == "AC" and row["alts"] == row["ref"] == ""
    row.update(ref="A", alts="AC")
    write(spec / "model_terms.csv", [row])
    before = contents(spec)
    assert "0 terms added" in invoke(spec, path)
    assert contents(spec) == before


def test_terms_account_for_every_row(spec: Path, sites: Sites) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,,1,\nrs2,A,C,2,\nrs3,A,C,3,\nrs4,A,C,nope,\nrs5,A,C,0,\n")
    sites.update(rs1=("A", "C"), rs2=("T", "G"))
    output = invoke(spec, path)
    assert "forward 1 (including 1 no_witness), flipped 1, stubbed 1, refused 1, zero dropped 1" in output
    assert "The supplement supplies no licence terms" in output


def test_recuration_with_unknown_release_withdraws_old_label(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\n")
    invoke(spec, path, "--offline")
    licence = sources_path(spec, error=DraftError)
    (source,) = read(licence)
    source["dataset"] = "earlier edition"
    write(licence, [source])
    path.write_text(HEADER + "rs1,A,C,1,\nrs2,A,C,2,\n")
    assert "release label was withdrawn" in invoke(spec, path, "--offline")
    assert read(licence)[0]["dataset"] == ""


def test_messages_explain_row_and_header_refusals(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,T,C,0.1,outside\nrs2,T,C\n")
    output = invoke(spec, path, "--offline")
    assert "invalid effect_allele_frequency" in output and "'outside'" in output
    assert "wrong column count" in output
    assert "selected for two fields" in invoke(
        spec, path, "--offline", "--column", "other_allele=effect_allele", success=False
    )
    path.write_text("rsid,,effect_allele,weight\n")
    assert "header; use --column" in invoke(
        spec, path, "--offline", "--column", "coefficient=typo", success=False
    )
    path.write_text("")
    assert "empty supplement" in invoke(spec, path, "--offline", success=False)
    path.write_text("rsid effect_allele beta\n")
    assert "tab- or comma-delimited" in invoke(spec, path, "--offline", success=False)


def test_existing_outcome_by_normalized_binding(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,T,C,0.1,\n")
    meta = spec / "meta.csv"
    meta.write_text("members,phenotype,link\nmodel_terms[model= METAPRS ],CAD,identity\n")
    before = meta.read_bytes()
    assert "outcome already exists" in invoke(spec, path, "--phenotype", "cad", "--offline")
    assert meta.read_bytes() == before
    assert "identity model has one outcome" in invoke(
        spec, path, "--phenotype", "other", "--offline", success=False
    )


def test_registered_group_kinds() -> None:
    assert prs_supplement_draft.PRS_SUPPLEMENT_GROUP_KINDS == {
        "drafted",
        "stub",
        "refused",
        "dropped",
        "note",
    }


def test_group_requires_a_known_kind() -> None:
    result = SupplementDraftResult()
    with pytest.raises(ValueError, match="group kind"):
        result._group("new reason", "rs1", kind="")
    assert result.groups == {}
    assert result.group_kinds == {}
    result._group("new reason", "rs1", kind="note")
    with pytest.raises(ValueError, match="group kind"):
        result._group("new reason", "rs2", kind="refused")
    assert result.groups == {"new reason": ["rs1"]}


def test_group_kinds_account_for_terms_once(spec: Path, sites: Sites) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\nrs2,GT,T,2,\nrs3,A,C,0,\nrs4,N,C,1,\nrs5,A,C,1,\n")
    sites.update(rs1=("A", "C"), rs2=("AC", "A"))
    result = draft_model_terms(spec, path, model="metaPRS", source=PAPER, declared_use="non-commercial")
    assert result.group_kinds == {
        "forward": "drafted",
        "flipped": "drafted",
        "zero coefficients dropped": "dropped",
        "non-ACGT allele": "refused",
        "prs_supplement_locus_absent": "stub",
        "indel event needs review": "note",
    }
    assert result.groups.keys() == result.group_kinds.keys()
    assert set(result.group_kinds.values()) == prs_supplement_draft.PRS_SUPPLEMENT_GROUP_KINDS
    by_kind = {
        kind: {
            term.split()[0]
            for name, terms in result.groups.items()
            if result.group_kinds[name] == kind
            for term in terms
        }
        for kind in prs_supplement_draft.PRS_SUPPLEMENT_GROUP_KINDS
    }
    drafted = by_kind["drafted"] | by_kind["stub"]
    assert drafted == {row["rsid"] for row in read(spec / "model_terms.csv")}
    assert by_kind["note"] == {"rs2"} <= by_kind["drafted"]
    assert by_kind["refused"] == {"rs4"} and by_kind["dropped"] == {"rs3"}
    assert len(drafted) + len(by_kind["refused"]) + len(by_kind["dropped"]) == result.rows_read
    assert drafted | by_kind["refused"] | by_kind["dropped"] == {r["rsid"] for r in read(path)}


def test_a_late_refusal_leaves_no_indel_note(spec: Path, sites: Sites) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs2,GT,T,2,\n")
    sites["rs2"] = ("AC", "A")
    result = SupplementDraftResult()
    terms = prs_supplement_draft._read(path, "metaPRS", (), None, result)
    placements = prs_supplement_draft._sites(terms, offline=False, clients=None)
    # The parser already rejects non-finite coefficients. Invalidate the parsed row at the
    # handoff so the real second validation, rather than the first, refuses this flipped indel.
    terms[0].row = terms[0].row.model_copy(update={"coefficient": float("inf")})
    assert prs_supplement_draft._draft_rows(terms, placements, result) == []
    assert set(result.groups) == {"invalid term"}
    assert result.group_kinds == {"invalid term": "refused"}


def test_registered_stub_reasons_are_reported_separately() -> None:
    assert PRS_SUPPLEMENT_STUB_REASONS == {
        "prs_supplement_strand_not_asked",
        "prs_supplement_locus_absent",
        "prs_supplement_locus_ambiguous",
        "prs_supplement_locus_mismatch",
        "prs_supplement_palindromic",
        "prs_supplement_strand_ambiguous",
        "prs_supplement_alleles_not_at_site",
        "prs_supplement_no_witness",
    }


def test_unreadable_and_off_build_inputs(spec: Path) -> None:
    path = spec.parent / "terms.csv.gz"
    path.write_bytes(b"not gzip")
    assert "could not read supplement" in invoke(spec, path, "--offline", success=False)
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\n")
    spec_yaml = spec / "module_spec.yaml"
    spec_yaml.write_text(spec_yaml.read_text().replace("GRCh38", "GRCh37"))
    assert "prs_supplement_strand_not_asked" in invoke(spec, path)


def test_zero_position_is_a_stable_locus(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text("chr,bp,ea,beta\nchr1,000,A,0.50\n")
    invoke(spec, path, "--offline")
    before = contents(spec)
    assert "0 terms added" in invoke(spec, path, "--offline")
    assert contents(spec) == before


def test_failed_snapshot_and_live_miss_is_unknown(
    spec: Path, sites: Sites, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable() -> Path:
        raise OSError("snapshot unavailable")

    monkeypatch.setattr(download, "ensure_snapshot", unavailable)
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + "rs1,A,C,1,\nrs2,A,C,2,\n")
    sites["rs2"] = ("C", "A")
    output = invoke(spec, path)
    assert "prs_supplement_strand_not_asked: 1 (rs1)" in output
    assert {(r["rsid"], r["effect_allele"]) for r in read(spec / "model_terms.csv")} == {
        ("rs1", TEMPLATE_PLACEHOLDER),
        ("rs2", "A"),
    }


def test_reported_position_selects_one_of_several_rsid_placements(
    spec: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = spec.parent / "cache/data"
    data.mkdir(parents=True)
    pl.DataFrame(
        {
            "id": ["rs1", "rs1", "rs2", "rs2", "rs3"],
            "chrom": ["1"] * 5,
            "start": [10, 20, 11, 21, 12],
            "ref": ["A", "T", "A", "T", "A"],
            "alt": ["C", "G", "C", "G", "C"],
        }
    ).write_parquet(data / "chr.parquet")
    monkeypatch.setenv("JUST_DNA_ENSEMBL_CACHE", str(data.parent))
    path = spec.parent / "terms.csv"
    path.write_text("rsid,chr,bp,ea,oa,beta\nrs1,1,20,A,C,1\nrs2,,,A,C,1\nrs3,1,99,A,C,1\n")
    output = invoke(spec, path, "--offline")
    assert "flipped: 1 (rs1)" in output
    assert "prs_supplement_locus_ambiguous: 1 (rs2)" in output
    assert "prs_supplement_locus_mismatch: 1 (rs3)" in output
    assert {r["rsid"]: r["effect_allele"] for r in read(spec / "model_terms.csv")} == {
        "rs1": "T",
        "rs2": TEMPLATE_PLACEHOLDER,
        "rs3": TEMPLATE_PLACEHOLDER,
    }


# The leading bytes of each container, as a publisher's file starts (S233).
_WORKBOOKS = {
    "xlsx": (b"PK\x03\x04\x14\x00\x06\x00", "ZIP container"),
    "ods": (b"PK\x03\x04\x0a\x00\x00\x00", "ZIP container"),
    "xls": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "OLE2 container"),
}


@pytest.mark.parametrize("suffix", ["xlsx", "ods", "xls", "tsv", "csv.gz"])
@pytest.mark.parametrize("kind", sorted(_WORKBOOKS))
def test_a_workbook_is_refused_by_its_bytes_before_decoding(spec: Path, kind: str, suffix: str) -> None:
    """S233: a workbook failed in the UTF-8 decoder ("can't decode byte 0xa6"). It is named by its leading
    bytes, whatever its suffix says, gzipped or not, with what the drafter reads, and nothing is written."""
    magic, container = _WORKBOOKS[kind]
    path = spec.parent / f"supplement.{suffix}"
    payload = magic + bytes(range(256))
    path.write_bytes(gzip.compress(payload) if suffix.endswith(".gz") else payload)
    before = sorted(p.name for p in spec.iterdir())
    output = invoke(spec, path, "--offline", success=False)
    assert container in output and "tab- or comma-delimited" in output and "can't decode" not in output
    assert sorted(p.name for p in spec.iterdir()) == before


def test_a_text_table_is_not_taken_for_a_workbook(spec: Path) -> None:
    """The signature check reads bytes, so a delimited table whose first cell starts with `PK` still drafts."""
    path = spec.parent / "terms.tsv"
    path.write_text("PK_rsid\teffect_allele\tweight\nrs1\tA\t1\n")
    assert "ZIP container" not in invoke(spec, path, "--offline", "--column", "rsid=PK_rsid")


_HIRISPLEX = Path(__file__).resolve().parents[2] / "reference_examples/hirisplex"
_EYE_COLUMNS = ("intermediate=I", "brown=B")
_EYE_FLAGS = (
    "--class-column",
    "intermediate=I",
    "--class-column",
    "brown=B",
    "--reference-class",
    "blue",
    "--class-sign",
    "class-vs-reference",
)
_EYE_HEADER = "variant_id\tea\toa\tI\tB\n"


@pytest.fixture
def wide(spec: Path, sites: Sites) -> Path:
    path = spec.parent / "eye.tsv"
    # The workbook's T at rs12913832 is counted as A on the forward strand.
    path.write_text(
        _EYE_HEADER
        + "offset\t\t\t-2.3640093\t-2.6415884\n"
        + "rs12913832\tT\tC\t3.1627512\t5.412669\n"
        + "rs1800407\tT\tC\t-0.3869865\t-1.3480642\n"
    )
    for locus in read(_HIRISPLEX / "resolution.csv"):
        sites[locus["rsid"]] = (locus["ref"], locus["alts"])
    return path


def _draft_eye(spec: Path, path: Path, sign: str = "class-vs-reference") -> SupplementDraftResult:
    return draft_model_terms(
        spec,
        path,
        model="hirisplex_eye",
        source="Walsh 2014",
        citation="pmid:24528593",
        declared_use="non-commercial",
        class_column=_EYE_COLUMNS,
        reference_class="blue",
        class_sign=sign,
        intercept_row="offset",
    )


@pytest.mark.parametrize("whole", [False, True])
def test_class_draft_matches_eye_and_round_trips(spec: Path, wide: Path, whole: bool) -> None:
    terms = [r for r in read(_HIRISPLEX / "model_terms.csv") if r["model"] == "hirisplex_eye"]
    if whole:
        # Complete the same two equations with the remaining published loci and forward witnesses.
        with wide.open("a") as handle:
            for rsid, witness in (
                ("rs12896399", "G"),
                ("rs16891982", "A"),
                ("rs1393350", "G"),
                ("rs12203592", "C"),
            ):
                i, b = [r for r in terms if r["rsid"] == rsid]
                handle.write(
                    f"{rsid}\t{i['effect_allele']}\t{witness}\t{i['coefficient']}\t{b['coefficient']}\n"
                )
    else:
        terms = [r for r in terms if r["rsid"] in {"", "rs12913832", "rs1800407"}]
    result = _draft_eye(spec, wide)
    # Gene, training ancestry and ontology annotations do not come from this supplement.
    assert read(spec / "model_terms.csv") == [dict(r, gene="") for r in terms]
    outcomes = [
        r for r in read(_HIRISPLEX / "meta.csv") if r["members"] == "model_terms[model=hirisplex_eye]"
    ]
    actual = read(spec / "meta.csv")
    assert actual == [
        {
            k: r.get(k, "") if k not in {"training_ancestry", "trait_efo_id", "phenotype_id"} else ""
            for k in actual[0]
        }
        for r in outcomes
    ]
    expected = {
        r["phenotype"]: sum(t["phenotype"] == r["phenotype"] for t in terms) for r in outcomes if r["versus"]
    }
    assert "class outcomes:" in (result.outcome or "")
    assert result.class_counts == {k: {"added": n} for k, n in expected.items()}
    assert result.rows_read == len(wide.read_text().splitlines()) - 1
    assert result.dropped_columns == [] and result.refused == 0
    before = contents(spec)
    again = _draft_eye(spec, wide)
    assert again.class_counts == {k: {"already_present": n} for k, n in expected.items()}
    assert again.added == 0 and contents(spec) == before
    checked = validate_spec(spec, strict=True)
    assert checked.valid, checked.errors
    out, back = spec.parent / "out", spec.parent / "back"
    first = compile_module(spec, out, strict=True)
    assert first.success and first.manifest, first.errors
    reverse_module(out, back)
    second = compile_module(back, spec.parent / "again", strict=True)
    assert second.success and second.manifest, second.errors
    assert second.manifest.artifact.digest == first.manifest.artifact.digest


def test_class_sign_inverts_constants_and_loci(spec: Path, wide: Path) -> None:
    _draft_eye(spec, wide)
    other = spec.parent / "opposite"
    other.mkdir()
    (other / "module_spec.yaml").write_bytes((spec / "module_spec.yaml").read_bytes())
    with wide.open() as handle:
        rows = list(csv.reader(handle, delimiter="\t"))
    for row in rows[1:]:
        row[-2:] = [str(-float(value)) for value in row[-2:]]
    wide.write_text("".join("\t".join(row) + "\n" for row in rows))
    _draft_eye(other, wide, "reference-vs-class")
    for table in ("model_terms.csv", "meta.csv"):
        assert (spec / table).read_bytes() == (other / table).read_bytes()


def test_class_cli_packed_differs_and_refuses_by_reason(spec: Path, wide: Path) -> None:
    opts = (*_EYE_FLAGS, "--intercept-row", "offset", "--packed", "coefficient")
    wide.write_text(
        wide.read_text().replace("-2.3640093", "-2.3640093 [-3,-2]").replace("5.412669", "5.412669 (5,6)")
    )
    before = contents(spec)
    assert "would be added" in invoke(spec, wide, *opts, "--dry-run")
    assert contents(spec) == before
    output = invoke(spec, wide, *opts)
    assert "2 packed cells" in output and "class terms" in output and "brown" in output
    before = contents(spec)
    wide.write_text(wide.read_text().replace("5.412669", "5.5") + "rs1\tA\tC\t?\t?\n")
    output = invoke(spec, wide, *opts)
    assert "differs: 1" in output and "brown" in output and "5.5" in output
    assert output.count("coefficient not an estimate with its interval: 2") == 1
    assert contents(spec) == before


def test_class_intercept_is_never_guessed(spec: Path, wide: Path) -> None:
    output = invoke(spec, wide, *_EYE_FLAGS)
    assert "no intercept drafted" in output and "--intercept-row" in output
    assert all(not row["covariate"] for row in read(spec / "model_terms.csv"))
    invoke(spec, wide, *_EYE_FLAGS, "--intercept-row", "offset")
    assert {r["phenotype"] for r in read(spec / "model_terms.csv") if r["covariate"]} == {
        "intermediate",
        "brown",
    }


def test_class_declarations(spec: Path, wide: Path) -> None:
    before = contents(spec)

    def refused(*options: str) -> str:
        output = invoke(spec, wide, *options, success=False)
        assert contents(spec) == before
        return output

    assert "--reference-class is required" in refused(*_EYE_FLAGS[:4], *_EYE_FLAGS[6:])
    assert "--class-sign is required" in refused(*_EYE_FLAGS[:6])
    assert "--class-sign must be one of" in refused(*_EYE_FLAGS[:-1], "guess")
    missing = refused(*_EYE_FLAGS, "--class-column", "dark=Gone")
    assert "missing --class-column header" in missing and "Gone" in missing
    assert "expected --class-column CLASS=HEADER" in refused(*_EYE_FLAGS, "--class-column", "dark")
    assert "duplicate class" in refused(*_EYE_FLAGS, "--class-column", "Blue=other")
    assert "duplicate class" in refused(*_EYE_FLAGS, "--class-column", "BROWN=other")
    assert "selected for two fields" in refused(*_EYE_FLAGS, "--class-column", "dark=i")
    assert "requires --class-column" in refused("--reference-class", "blue")
    assert "cannot use --phenotype" in refused(*_EYE_FLAGS, "--phenotype", "eye")
    assert "cannot use --column coefficient" in refused(*_EYE_FLAGS, "--column", "coefficient=I")
    assert "expected exactly one --intercept-row" in refused(*_EYE_FLAGS, "--intercept-row", "constant")
    wide.write_text(wide.read_text() + "offset\t\t\t1\t2\n")
    assert "expected exactly one --intercept-row" in refused(*_EYE_FLAGS, "--intercept-row", "offset")
    wide.write_text(wide.read_text().replace("variant_id", "unknown"))
    assert "--intercept-row needs" in refused(*_EYE_FLAGS, "--intercept-row", "offset")
    wide.write_text(wide.read_text().replace("\tI\tB", "\tI\ti"))
    assert "ambiguous --class-column header" in refused(*_EYE_FLAGS)


def test_class_existing_reference_conflict(spec: Path, wide: Path) -> None:
    invoke(spec, wide, *_EYE_FLAGS, "--intercept-row", "offset")
    before = contents(spec)
    output = invoke(spec, wide, *_EYE_FLAGS[:-3], "green", *_EYE_FLAGS[-2:], success=False)
    assert "conflicts with the existing outcome" in output and contents(spec) == before


def test_class_shared_fields_and_partial_coefficients(spec: Path, wide: Path) -> None:
    wide.write_text(
        "marker\tea\teaf\tbeta\tweight\n"
        "offset\t\t\t-1\t2\n"
        "rs1800407\tT\t0.2 (0.1,0.3)\tbad\t3\n"
        "rs12913832\tA\t0.4\t-1\t0\n"
    )
    result = draft_model_terms(
        spec,
        wide,
        model="eye",
        source="Walsh",
        declared_use="unstated",
        column=["rsid=marker"],
        class_column=["first=beta", "second=weight"],
        reference_class="base",
        class_sign="class-vs-reference",
        intercept_row="offset",
        packed=["frequency"],
    )
    assert result.packed_cells == 1
    assert result.groups["invalid coefficient"] == ["first rs1800407 'bad'"]
    assert result.groups["zero coefficients dropped"] == ["second rs12913832"]
    assert {
        (r["phenotype"], r["rsid"], r["effect_allele_frequency"])
        for r in read(spec / "model_terms.csv")
        if r["rsid"]
    } == {("second", "rs1800407", "0.2"), ("first", "rs12913832", "0.4")}


def test_class_cli_help() -> None:
    output = CliRunner().invoke(app, ["draft-model-terms", "--help"]).output
    assert "CLASS=HEADER" in output and "reference-vs-class" in output


def test_identity_keeps_packed_field_order(spec: Path) -> None:
    path = spec.parent / "terms.csv"
    path.write_text(HEADER + 'rs1,A,C,"0.2 (0.1,0.3)",bad\nrs2,T,C,bad,bad\n')
    output = invoke(spec, path, "--packed", "frequency", "--packed", "coefficient", "--offline")
    assert "1 packed cells" in output
    assert "coefficient not an estimate with its interval: 1" in output
    assert "frequency not an estimate with its interval: 1" in output


def test_class_preview_caps_names_and_marks_proposed_appends(spec: Path, wide: Path) -> None:
    unused = [f"unused{i}" for i in range(10)]
    wide.write_text(
        _EYE_HEADER.strip()
        + "\t"
        + "\t".join(unused)
        + "\n"
        + "rs1800407\tT\tC\t-1\t2"
        + "\t" * len(unused)
        + "\n"
    )
    output = invoke(spec, wide, *_EYE_FLAGS, "--dry-run")
    assert f"columns dropped: {len(unused)} ({examples(unused)})" in output
    counts = next(line for line in output.splitlines() if line.startswith("class terms:"))
    assert "would be added" in counts and "intermediate" in counts and "brown" in counts


_LONG = (
    "--long-class-column",
    "outcome",
    "--long-class",
    "intermediate",
    "--long-class",
    "brown",
    "--column",
    "rsid=variant_id",
    "--column",
    "coefficient=estimate",
    *_EYE_FLAGS[4:],
    "--intercept-row",
    "offset",
)


@pytest.fixture
def long_eye(wide: Path) -> Path:
    path = wide.with_name("long.tsv")
    with wide.open() as source, path.open("w", newline="") as target:
        rows = csv.DictReader(source, delimiter="\t")
        writer = csv.writer(target, delimiter="\t")
        writer.writerow(["variant_id", "ea", "oa", "outcome", "estimate"])
        for row in rows:
            for binding in reversed(_EYE_COLUMNS):
                label, header = binding.split("=")
                if row["variant_id"] != "offset":
                    label = label.upper()
                writer.writerow([row["variant_id"], row["ea"], row["oa"], label, row[header]])
    return path


@pytest.mark.parametrize("sign", ["class-vs-reference", "reference-vs-class"])
def test_long_draft_is_the_wide_draft(
    spec: Path, wide: Path, long_eye: Path, sign: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    stamp = licensing.now_utc_iso()
    monkeypatch.setattr(licensing, "now_utc_iso", lambda: stamp)
    other = spec.parent / "other"
    other.mkdir()
    (other / "module_spec.yaml").write_bytes((spec / "module_spec.yaml").read_bytes())
    expected = _draft_eye(spec, wide, sign)
    long_eye.write_text(long_eye.read_text().replace("5.412669", "5.412669 (5,6)"))
    for lap in range(2):
        result = draft_model_terms(
            other,
            long_eye,
            model="hirisplex_eye",
            source="Walsh 2014",
            citation="pmid:24528593",
            declared_use="non-commercial",
            reference_class="blue",
            class_sign=sign,
            intercept_row="offset",
            long_class_column="outcome",
            long_class=["intermediate", "brown"],
            column=["rsid=variant_id", "coefficient=estimate"],
            packed=["coefficient"],
        )
        assert result.packed_cells == 1 and not result.dropped_columns
        assert result.rows_read == len(long_eye.read_text().splitlines()) - 1
        assert result.added == (expected.added if lap == 0 else 0)
        assert contents(spec) == contents(other)


def test_long_declarations(spec: Path, long_eye: Path) -> None:
    before = contents(spec)

    def refused(*options: str) -> str:
        output = invoke(spec, long_eye, *options, success=False)
        assert contents(spec) == before
        return output

    assert "would be added" in invoke(spec, long_eye, *_LONG, "--dry-run")
    assert "cannot mix" in refused(*_LONG, *_EYE_FLAGS[:2])
    assert "--reference-class is required" in refused(*_LONG[:10], *_LONG[12:])
    assert "--class-sign is required" in refused(*_LONG[:12], *_LONG[14:])
    assert "duplicate class" in refused(*_LONG, "--long-class", "BROWN")
    assert "missing --long-class-column" in refused(_LONG[0], "missing", *_LONG[2:])
    assert "requires --long-class" in refused(*_LONG[:2], *_LONG[6:])
    assert "explicit --column" in refused(*_LONG[:6], *_LONG[8:])
    assert "requires --intercept-row" in refused(*_LONG[:-2])
    assert "no rows for class" in refused(*_LONG, "--long-class", "green")
    assert "undeclared class" in refused(*_LONG[:4], *_LONG[6:])
    assert "one intercept per class" in refused(*_LONG[:-1], "missing")


@pytest.mark.parametrize("case", ["absent", "twice", "duplicate", "invalid"])
def test_long_class_refuses_incomplete_equations(spec: Path, long_eye: Path, case: str) -> None:
    lines = long_eye.read_text().splitlines()
    if case == "absent":
        lines.pop(1)
    elif case == "twice":
        lines.append(lines[1])
    elif case == "duplicate":
        lines.append(lines[-1].lower().replace("rs", "RS"))
    else:
        lines[1] = lines[1].rsplit("\t", 1)[0] + "\t?"
    long_eye.write_text("\n".join(lines) + "\n")
    before = contents(spec)
    output = invoke(spec, long_eye, *_LONG, success=False)
    assert contents(spec) == before
    if case == "duplicate":
        assert "duplicate variant" in output
    elif case == "invalid":
        assert "invalid intercept" in output
    else:
        assert "one intercept per class" in output
