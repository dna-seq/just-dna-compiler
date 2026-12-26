"""The ClinPGx snapshot builder and cross-check — network-free.

`assets/clinpgx_annotations_slice/` is cut verbatim from `summaryAnnotations.zip` as ClinPGx published
it on 2026-08-05: the real `LICENSE.txt` and `CREATED_<date>.txt`, four summary annotations and their
eleven genotype rows. Three of them are the rs4149056/simvastatin collision — one variant and one drug
carrying Metabolism/PK, Efficacy and Toxicity annotations at *different* levels, which is what broke
the first version of the cross-check — and the fourth is a real CYP2C19 haplotype annotation whose
subject is not an rsID and must not be mangled into one.

**Every expected value is computed from the slice at runtime.** ClinPGx re-curates, and RM175 is the
item about a number measured off one download outliving the file it was measured on, so a row count or
an evidence level typed into an assertion here would be the same mistake one layer down. The archive
member names and the id column are the source's own vocabulary and come from `clinpgx_build`'s vintage
table, never retyped.

**Both vintages are built from the one slice.** The retired 2025 spelling is the same rows written
under the old member names and the old id-column header, which is precisely what a stale URL serves —
so the refusal is tested against data that would otherwise have parsed perfectly.
"""

import csv
import hashlib
import json
import re
import zipfile
from pathlib import Path

import httpx
import polars as pl
import pytest
from just_dna_enricher.clinpgx import (
    VALID_CLINPGX_WITHHELD_CODES,
    ClinPgxEnrichmentError,
    WithheldLevel,
    _normalize_genotype,
    enrich_clinpgx,
    load_snapshot,
)
from just_dna_enricher.clinpgx_build import (
    CURRENT_ARCHIVE,
    RETIRED_ARCHIVE,
    SIBLING_ARCHIVES,
    STALE_AFTER_DAYS,
    ArchiveVintage,
    ClinPgxArchiveError,
    build_snapshot,
    probe_archive_dates,
    read_created_date,
    read_license,
    staleness_finding,
)
from just_dna_enricher.drafting import draft_digest
from just_dna_enricher.licensing import CLINPGX_TERMS, LicenseRefusal, write_sources_csv
from just_dna_format import verification as verification_module
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.verification import read_verification
from just_dna_format.vrs import PAR_GRCh38

_ROOT = Path(__file__).resolve().parents[2]
_SLICE = _ROOT / "assets" / "clinpgx_annotations_slice"
_LICENSE = (_SLICE / "LICENSE.txt").read_text(encoding="utf-8")


def _slice_rows(member: str) -> list[dict[str, str]]:
    """A fixture TSV read independently of the builder, so an assertion has its own ground truth."""
    with open(_SLICE / member, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _created_date() -> str:
    """The release date from the fixture's own `CREATED_<date>.txt`, never retyped."""
    names = [path.name for path in _SLICE.iterdir() if path.name.startswith("CREATED_")]
    assert len(names) == 1, names
    return names[0].removeprefix("CREATED_").removesuffix(".txt")


def _retitled(text: str, vintage: ArchiveVintage) -> str:
    """The fixture TSV with its id-column header written in `vintage`'s spelling.

    The id column appears once, in the header — a data cell is an integer id, never the column name.
    """
    assert text.count(CURRENT_ARCHIVE.id_column) == 1
    return text.replace(CURRENT_ARCHIVE.id_column, vintage.id_column)


def _archive(tmp_path: Path, vintage: ArchiveVintage = CURRENT_ARCHIVE) -> Path:
    """The fixture directory as a zip in `vintage`'s spelling.

    Zipped here rather than shipped as a binary so the fixture stays readable in the tree and a
    `git diff` on a re-cut slice shows the rows that moved.
    """
    dest = tmp_path / vintage.archive
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(_SLICE.iterdir()):
            if path.name == CURRENT_ARCHIVE.annotations:
                archive.writestr(vintage.annotations, _retitled(path.read_text(), vintage))
            elif path.name == CURRENT_ARCHIVE.alleles:
                archive.writestr(vintage.alleles, _retitled(path.read_text(), vintage))
            else:
                archive.write(path, path.name)
    return dest


_YAML = 'schema_version: "1.0"\nmodule:\n  name: slco\n  title: T\n  report_title: T\n  description: d\n'

_PHARM_COLUMNS = (
    "rsid",
    "gene",
    "genotype",
    "drug",
    "phenotype_category",
    "annotation_id",
    "evidence_level",
    "conclusion",
)


def _spelled(genotype: str) -> str:
    """ClinPGx writes `CC`; this workspace writes `C/C`. Both spellings are in the corpus."""
    return "/".join(genotype) if len(genotype) == 2 else genotype


def _faithful_rows() -> list[dict[str, str]]:
    """One authored row per rsID annotation in the slice, copied faithfully from it.

    Faithful means: every cell is what ClinPGx says, so any conflict the cross-check reports is the
    bug rather than the fixture. The genotype is the first the annotation's child rows carry, spelled
    the way a module author spells it.
    """
    alleles: dict[str, list[str]] = {}
    for row in _slice_rows(CURRENT_ARCHIVE.alleles):
        alleles.setdefault(row[CURRENT_ARCHIVE.id_column], []).append(row["Genotype/Allele"])
    rows = []
    for summary in _slice_rows(CURRENT_ARCHIVE.annotations):
        subject = summary["Variant/Haplotypes"]
        if not re.fullmatch(r"rs\d+", subject):
            continue  # a haplotype subject is not a variant identity; `pharm_variants.csv` wants one
        annotation_id = summary[CURRENT_ARCHIVE.id_column]
        rows.append(
            {
                "rsid": subject,
                "gene": summary["Gene"],
                "genotype": _spelled(alleles[annotation_id][0]),
                "drug": summary["Drug(s)"].split(";")[0],
                "phenotype_category": summary["Phenotype Category"],
                "annotation_id": annotation_id,
                "evidence_level": summary["Level of Evidence"],
                "conclusion": "c",
            }
        )
    return rows


def _csv(rows: list[dict[str, str]]) -> str:
    body = "\n".join(",".join(row[column] for column in _PHARM_COLUMNS) for row in rows)
    return ",".join(_PHARM_COLUMNS) + "\n" + body + "\n"


def _stale(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, str]]:
    """The same rows with one evidence level moved off what ClinPGx reports, and which row moved.

    The wrong level is derived from the right one so the fixture cannot accidentally state the truth.
    """
    moved = dict(rows[-1])
    moved["evidence_level"] = "4" if moved["evidence_level"] != "4" else "1A"
    return rows[:-1] + [moved], moved


def _ambiguous_row() -> dict[str, str]:
    """An authored row naming no category and no id where the slice holds several candidate levels.

    Derived: the (rsid, drug, genotype) the slice gives more than one evidence level for. Without one
    the ambiguity branch is unreachable and the test would be asserting nothing.
    """
    faithful = _faithful_rows()
    levels: dict[tuple[str, str, str], set[str]] = {}
    for row in faithful:
        key = (row["rsid"], row["drug"], row["genotype"])
        levels.setdefault(key, set()).add(row["evidence_level"])
    contested = [key for key, found in levels.items() if len(found) > 1]
    assert contested, f"the slice holds no contested (rsid, drug, genotype): {levels}"
    rsid, drug, genotype = contested[0]
    row = next(r for r in faithful if (r["rsid"], r["drug"], r["genotype"]) == (rsid, drug, genotype))
    return {**row, "phenotype_category": "", "annotation_id": ""}


@pytest.fixture
def archive(tmp_path: Path) -> Path:
    return _archive(tmp_path)


@pytest.fixture
def snapshot(archive: Path, tmp_path: Path) -> Path:
    build_snapshot(archive, tmp_path / "snap")
    return tmp_path / "snap"


def _spec(tmp_path: Path, pharm: str, name: str = "spec") -> Path:
    d = tmp_path / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "module_spec.yaml").write_text(_YAML)
    (d / "pharm_variants.csv").write_text(pharm)
    return d


# ── the builder ─────────────────────────────────────────────────────────────────────────────────
def test_license_is_read_from_the_archive_not_a_table(archive: Path, tmp_path: Path) -> None:
    """The whole point of the licensing design: the terms come from the bytes the data came in."""
    result = build_snapshot(archive, tmp_path / "snap")
    with zipfile.ZipFile(archive) as z:
        assert read_license(z) == _LICENSE
        assert read_created_date(z) == _created_date()
    # The hash is computed from the fixture's own text at runtime, never hardcoded.
    expected = "sha256:" + hashlib.sha256(_LICENSE.encode()).hexdigest()
    assert result.license_sha256 == expected
    assert (tmp_path / "snap" / "LICENSE.txt").read_text() == _LICENSE
    assert json.loads((tmp_path / "snap" / "release.json").read_text())["license_sha256"] == expected


def test_snapshot_grain_is_annotation_times_genotype(snapshot: Path) -> None:
    summaries = _slice_rows(CURRENT_ARCHIVE.annotations)
    known = {row[CURRENT_ARCHIVE.id_column] for row in summaries}
    children = [
        row for row in _slice_rows(CURRENT_ARCHIVE.alleles) if row[CURRENT_ARCHIVE.id_column] in known
    ]
    frame = pl.read_parquet(snapshot / "data" / "annotations.parquet")
    assert frame.height == len(children)  # one row per (annotation, genotype), the joined grain
    assert frame["annotation_id"].n_unique() == len(known)

    # A haplotype subject is not an rsID and must not be mangled into one.
    haplotypes = {
        row[CURRENT_ARCHIVE.id_column]: row["Variant/Haplotypes"]
        for row in summaries
        if not re.fullmatch(r"rs\d+", row["Variant/Haplotypes"])
    }
    assert haplotypes, "the slice must keep a non-rsID subject or this asserts nothing"
    for annotation_id, subject in haplotypes.items():
        rows = frame.filter(pl.col("annotation_id") == annotation_id)
        assert set(rows["rsid"].to_list()) == {None}
        assert set(rows["subject"].to_list()) == {subject}


def test_rebuild_is_byte_identical(archive: Path, tmp_path: Path) -> None:
    """Deterministic sort → a rebuild reproduces the parquet exactly (Principle 7)."""
    a = build_snapshot(archive, tmp_path / "a").parquet_path.read_bytes()
    b = build_snapshot(archive, tmp_path / "b").parquet_path.read_bytes()
    assert a == b


# ── the retired archive (RM175) ─────────────────────────────────────────────────────────────────
def test_the_retired_archive_is_refused_and_the_refusal_names_the_rename(tmp_path: Path) -> None:
    """It parses fine, and that is the whole problem — so the refusal is by *name*.

    `clinicalAnnotations.zip` is a frozen 2025-07-05 object the API still answers 200 through a 303,
    so a stale URL in someone's config is indistinguishable from a live one at the HTTP layer. These
    are the same rows as the current fixture under the old member names: the build would succeed and
    publish a parquet nobody could tell was fourteen months old.
    """
    retired = _archive(tmp_path, RETIRED_ARCHIVE)
    with zipfile.ZipFile(retired) as z:  # it really is readable, hence the guard
        assert RETIRED_ARCHIVE.annotations in z.namelist()

    out = tmp_path / "snap"
    with pytest.raises(ClinPgxArchiveError) as excinfo:
        build_snapshot(retired, out)
    message = str(excinfo.value)
    assert RETIRED_ARCHIVE.annotations in message and RETIRED_ARCHIVE.archive in message
    assert "2025-07-29" in message and "summary annotations" in message
    assert CURRENT_ARCHIVE.archive in message  # the refusal says what to build from instead
    assert not (out / "data" / "annotations.parquet").exists()


def test_an_archive_of_neither_vintage_gets_its_own_diagnosis(tmp_path: Path) -> None:
    """Three arms, three answers: the retired file and a wrong file are not the same problem."""
    neither = tmp_path / "somethingElse.zip"
    with zipfile.ZipFile(neither, "w") as z:
        z.writestr("LICENSE.txt", _LICENSE)
        z.writestr("relationships.tsv", "a\tb\n1\t2\n")

    with pytest.raises(ClinPgxArchiveError) as unknown:
        build_snapshot(neither, tmp_path / "snap")
    with pytest.raises(ClinPgxArchiveError) as retired:
        build_snapshot(_archive(tmp_path, RETIRED_ARCHIVE), tmp_path / "snap2")

    assert str(unknown.value) != str(retired.value)
    # It names both spellings — it looked for both and found neither, which is what makes it the
    # third answer rather than a vaguer version of the second.
    assert CURRENT_ARCHIVE.annotations in str(unknown.value)
    assert RETIRED_ARCHIVE.annotations in str(unknown.value)
    # And it does not reach for the retired archive's remedy, which is the second arm's answer.
    assert RETIRED_ARCHIVE.archive not in str(unknown.value)


def test_the_default_url_names_the_archive_clinpgx_publishes(tmp_path: Path) -> None:
    """The URL and the member names are one fact; a rebuild that moves one must move the other."""
    from just_dna_enricher.clinpgx_build import DEFAULT_CLINPGX_URL

    assert DEFAULT_CLINPGX_URL.endswith("/" + CURRENT_ARCHIVE.archive)
    assert RETIRED_ARCHIVE.archive not in DEFAULT_CLINPGX_URL


# ── the cross-check ─────────────────────────────────────────────────────────────────────────────
def test_three_annotations_for_one_variant_drug_are_not_false_conflicts(
    snapshot: Path, tmp_path: Path
) -> None:
    """Regression: keying the index on (rsid, drug, genotype) alone reported all three as stale.

    rs4149056 + simvastatin is Metabolism/PK, Efficacy AND Toxicity, at levels ClinPGx does not agree
    with itself on. Comparing an authored Efficacy row against whichever annotation was indexed first
    flagged correctly-authored levels — every row here is faithful to the snapshot, so any conflict is
    the bug.
    """
    faithful = _faithful_rows()
    assert len({row["evidence_level"] for row in faithful}) > 1, "the collision must survive a re-cut"
    result = enrich_clinpgx(_spec(tmp_path, _csv(faithful)), snapshot=snapshot, declared_use="non_commercial")
    assert result.conflicts == []
    assert result.unmatched == []


def test_a_genuinely_stale_level_is_still_caught(snapshot: Path, tmp_path: Path) -> None:
    """The fix must not have made the check silent."""
    rows, moved = _stale(_faithful_rows())
    result = enrich_clinpgx(_spec(tmp_path, _csv(rows)), snapshot=snapshot, declared_use="non_commercial")
    assert len(result.conflicts) == 1
    reported = next(
        row["evidence_level"] for row in _faithful_rows() if row["annotation_id"] == moved["annotation_id"]
    )
    assert (result.conflicts[0].authored, result.conflicts[0].reported) == (
        moved["evidence_level"],
        reported,
    )


def test_strict_refuses_a_stale_level(snapshot: Path, tmp_path: Path) -> None:
    """A currency fact, not an opinion — so unlike the allele-function check, strict escalates."""
    rows, _ = _stale(_faithful_rows())
    with pytest.raises(ClinPgxEnrichmentError):
        enrich_clinpgx(
            _spec(tmp_path, _csv(rows)),
            snapshot=snapshot,
            mode="strict",
            declared_use="non_commercial",
        )


def test_an_ambiguous_row_is_reported_not_guessed(snapshot: Path, tmp_path: Path) -> None:
    """No category and no id, several candidate annotations → say so rather than flip a coin."""
    result = enrich_clinpgx(
        _spec(tmp_path, _csv([_ambiguous_row()])), snapshot=snapshot, declared_use="non_commercial"
    )
    assert result.conflicts == []
    assert any("was not checked" in w for w in result.warnings)


def test_genotype_spelling_is_normalized_across_the_two_conventions(snapshot: Path, tmp_path: Path) -> None:
    """ClinPGx writes `CT`; this workspace writes `C/T`. They must match."""
    rows = [{**row, "genotype": _spelled("CT")} for row in _faithful_rows()]
    result = enrich_clinpgx(
        _spec(tmp_path, _csv(rows)),
        snapshot=snapshot,
        declared_use="non_commercial",
    )
    assert result.conflicts == [] and result.unmatched == []


@pytest.mark.parametrize(
    ("published", "authored", "key"),
    [
        ("CT", "C/T", "C/T"),
        ("tc", "T|c", "C/T"),
        ("CTT/CTT", "ctt/CTT", "CTT/CTT"),
        ("CTT/AGG", "ctt|AGG", "AGG/CTT"),
        ("CTT|AGG", "agg/CTT", "AGG/CTT"),
        ("A", "a", "A"),
    ],
)
def test_direct_genotype_key(published: str, authored: str, key: str) -> None:
    assert _normalize_genotype(published, clinpgx=True) == key
    assert _normalize_genotype(authored, clinpgx=False) == key


def test_only_clinpgx_concatenates_two_bases(snapshot: Path, tmp_path: Path) -> None:
    """An authored CT names one allele. Only the phased pair can contradict the level for CT."""
    _, stale = _stale(_faithful_rows())
    calls = [{**stale, "genotype": call} for call in ("t|C", "CT")]
    result = enrich_clinpgx(
        _spec(tmp_path, _csv(calls)), snapshot=snapshot, declared_use="non_commercial", offline=True
    )
    assert [c.genotype for c in result.conflicts] == ["t|C"]
    assert result.unmatched == [f"{stale['rsid']} + {stale['drug']}"]


def _single_allele(snapshot: Path) -> dict[str, str]:
    """Give one real annotation the bare allele ClinPGx publishes at MT-RNR1 rs1556422499."""
    row = _faithful_rows()[0]
    path = snapshot / "data" / "annotations.parquet"
    record = pl.read_parquet(path).filter(pl.col("annotation_id") == row["annotation_id"]).head(1)
    assert not record.is_empty()
    record.with_columns(genotype=pl.lit("CCCCCCC")).write_parquet(path)
    return {**row, "genotype": "ccccccc", "evidence_level": _moved(row["evidence_level"])}


@pytest.mark.parametrize(
    ("chrom", "start", "build", "matches"),
    [
        ("chrM", 961, "GRCh38", True),
        ("X", PAR_GRCh38["X"][0][1] + 1, "GRCh38", False),
        ("12", 961, "GRCh38", False),
        ("Y", None, "GRCh38", False),
        ("Y", PAR_GRCh38["Y"][0][1] + 1, "GRCh37", False),
        *[
            ("Y", pos, "GRCh38", outside)
            for low, high in PAR_GRCh38["Y"]
            for pos, outside in ((low - 1, True), (low, False), (high, False), (high + 1, True))
        ],
    ],
)
def test_bare_allele_needs_a_haploid_locus(
    snapshot: Path, tmp_path: Path, chrom: str, start: int | None, build: str, matches: bool
) -> None:
    row = _single_allele(snapshot)
    spec = _spec(tmp_path, _csv([row]))
    (spec / "module_spec.yaml").write_text(_YAML + f"genome_build: {build}\n")
    (spec / "resolution.csv").write_text(
        "variant_key,chrom,start,genome_build,status\n"
        f"{row['rsid']},{chrom},{start if start is not None else ''},{build},resolved\n"
    )
    result = enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial", offline=True)
    expected = {r["evidence_level"] for r in _faithful_rows() if r["annotation_id"] == row["annotation_id"]}
    assert {c.reported for c in result.conflicts} == (expected if matches else set())
    assert result.unmatched == ([] if matches else [f"{row['rsid']} + {row['drug']}"])
    assert (spec / "pharm_variants.csv").read_text() == _csv([row])


def test_haploid_lookup_uses_the_overlaid_locus_at_every_fallback(snapshot: Path, tmp_path: Path) -> None:
    row = _single_allele(snapshot)
    rows = [
        {**row, "annotation_id": ""},
        {**row, "annotation_id": "", "phenotype_category": ""},
        {**row, "annotation_id": _absent_id([row])},
    ]
    spec = _spec(tmp_path, _csv(rows))
    (spec / "resolution.csv").write_text(
        f"variant_key,chrom,start,genome_build,locus_index\n{row['rsid']},12,961,GRCh38,0\n"
    )
    (spec / "overrides.csv").write_text(
        "table,subject,member,field,operation,value,reason,decided_by,decided_at\n"
        f"resolution.csv,{row['rsid']},0,chrom,update,MT,corrected placement,curator,2026-12-26\n"
    )
    result = enrich_clinpgx(
        spec, snapshot=snapshot, declared_use="non_commercial", offline=True, mode="strict"
    )
    assert result.unmatched == []
    level = _faithful_rows()[0]["evidence_level"]
    assert [(w.annotation_id, w.held) for w in result.withheld] == [
        (r["annotation_id"] or None, (level,)) for r in rows
    ]


def test_two_bases_are_one_allele_only_on_the_haploid_row(snapshot: Path, tmp_path: Path) -> None:
    """Even rows naming the same rsID must not borrow each other's ploidy."""
    placed, unresolved = _faithful_rows()[:2]
    lines = [",".join((*_PHARM_COLUMNS, "chrom", "start"))]
    for row, place, pair in ((placed, "MT,961", "C/T"), (unresolved, ",", "T|C")):
        for call in ("CT", pair):
            stale = {**row, "genotype": call, "evidence_level": _moved(row["evidence_level"])}
            lines.append(",".join(stale[column] for column in _PHARM_COLUMNS) + "," + place)
    spec = _spec(tmp_path, "\n".join(lines) + "\n")
    result = enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial", offline=True)
    assert [c.genotype for c in result.conflicts] == ["CT", "T|C"]
    assert result.unmatched == [f"{r['rsid']} + {r['drug']}" for r in (placed, unresolved)]


def test_the_pinned_licence_hash_reaches_the_source_row(snapshot: Path, tmp_path: Path) -> None:
    result = enrich_clinpgx(
        _spec(tmp_path, _csv(_faithful_rows())), snapshot=snapshot, declared_use="non_commercial"
    )
    row = result.rows[0]
    assert row.license_sha256 == "sha256:" + hashlib.sha256(_LICENSE.encode()).hexdigest()
    assert row.commercial_use is False and row.declared_use == "non_commercial"
    assert row.dataset == f"clinpgx_{_created_date()}"


def test_declared_use_gate_applies_offline_too(snapshot: Path, tmp_path: Path) -> None:
    """The terms were accepted when the snapshot was built; using it is the same act."""
    faithful = _csv(_faithful_rows())
    with pytest.raises(LicenseRefusal):
        enrich_clinpgx(
            _spec(tmp_path, faithful, "commercial"),
            snapshot=snapshot,
            declared_use="commercial",
        )
    result = enrich_clinpgx(_spec(tmp_path, faithful, "unstated"), snapshot=snapshot)  # unstated
    assert result.rows == [] and result.warnings


# ── what the pass records about itself (RM45) ───────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _cheap_proof_of_work(monkeypatch):
    """8 bits instead of 20: these cases are about what is recorded, not about the work."""
    monkeypatch.setattr(verification_module, "VERIFICATION_DIFFICULTY_BITS", 8)


def _records(spec_dir: Path) -> dict:
    return {r.check: r for r in read_verification(spec_dir / VERIFICATION_JSON).records}


def test_a_run_that_compared_levels_records_what_it_compared(snapshot: Path, tmp_path: Path) -> None:
    """The denominator comes from the pass, so the manifest cannot claim more than was looked up."""
    spec = _spec(tmp_path, _csv(_faithful_rows()))
    result = enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")

    record = _records(spec)["pgx_evidence_level"]
    assert record.skipped is None
    assert record.subjects == result.compared > 0
    assert record.findings == len(result.conflicts) == 0
    assert record.source == "clinpgx" and record.release == result.dataset


def test_a_stale_level_is_recorded_as_a_finding(snapshot: Path, tmp_path: Path) -> None:
    rows, _ = _stale(_faithful_rows())
    spec = _spec(tmp_path, _csv(rows))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")

    record = _records(spec)["pgx_evidence_level"]
    assert (record.subjects, record.findings) == (len(rows), 1)


def test_an_ambiguous_row_counts_as_compared_and_not_as_a_finding(snapshot: Path, tmp_path: Path) -> None:
    """It WAS looked up; the answer was "cannot tell". That is a comparison, not an absence of one.

    Recording it as unexamined would understate the denominator and make the pass look like it skipped
    a row it actually paid for.
    """
    spec = _spec(tmp_path, _csv([_ambiguous_row()]))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")

    record = _records(spec)["pgx_evidence_level"]
    assert (record.subjects, record.findings, record.skipped) == (1, 0, None)


def test_a_licensing_skip_is_not_spelled_offline(snapshot: Path, tmp_path: Path) -> None:
    """`not_permitted` is cleared by a declaration, so calling it `offline` misdirects the reader."""
    spec = _spec(tmp_path, _csv(_faithful_rows()), "unstated")
    enrich_clinpgx(spec, snapshot=snapshot)  # declared_use defaults to unstated

    record = _records(spec)["pgx_evidence_level"]
    assert record.skipped == "not_permitted"
    assert record.subjects == 0 and record.detail


def test_no_snapshot_records_the_skip_rather_than_a_clean_pass(tmp_path: Path, monkeypatch) -> None:
    """The case the whole item is about: nothing ran, and the record has to say so.

    Without a record here the module is indistinguishable from one whose levels were all confirmed —
    `result.conflicts` is `[]` either way, which is the first assertion below.

    Reached with no cache and `offline` rather than by passing a bad `snapshot=`: an explicit path is
    the inject-only escape hatch and is never second-guessed, so a missing one raises instead of
    skipping.

    **The env var is pointed at an empty directory, NOT set to `""` — the credential idiom is
    inverted here and copying it silently disables this test.** For a credential, empty means absent:
    every reader does `api_key or os.environ.get(...)`, so `""` reads as "no key". For a *cache path*
    the ladder is `explicit → $env_var → the default dir`, and `os.getenv` returning `""` is falsy, so
    an empty value does not mean "no snapshot" — it means **"fall through to
    `~/.cache/just-dna-pipelines/clinpgx`"**, which is precisely where `just-dna-enricher cache pull`
    puts one. This test therefore passed on CI and failed on any machine that had followed the
    provisioning instructions: `enrich_clinpgx` found the real snapshot, ran the check over three
    subjects, and recorded no skip at all. Same failure shape as the `PHARMVAR_API_KEY` rule and the
    same wrong way round — green where nothing is configured, red where everything is.

    `offline=True` is not the lever either, and correctly so: reading a local parquet is not egress
    (RM38), so an offline run still consults a provisioned snapshot.
    """
    monkeypatch.setenv("JUST_DNA_CLINPGX_CACHE", str(tmp_path / "no-snapshot-here"))
    spec = _spec(tmp_path, _csv(_faithful_rows()))
    result = enrich_clinpgx(spec, declared_use="non_commercial", offline=True)
    assert result.conflicts == []  # the misleading half, on its own

    record = _records(spec)["pgx_evidence_level"]
    assert record.skipped == "offline" and record.subjects == 0


def test_a_module_with_no_pgx_table_attests_nothing_at_all(tmp_path: Path, snapshot: Path) -> None:
    """Not applicable is not the same as applicable-and-skipped, and only the second is worth a record.

    A module with no `pharm_variants.csv` has no PGx claim for this check to have an opinion about, so
    recording "skipped" would answer a question nobody asked — and it would do it by mining a nonce and
    creating a `verification.json` on a module that has nothing to do with ClinPGx. The skip vocabulary
    is for a check that COULD have run on this module; `nothing_to_check` stays reachable for a table
    that is present with no row in scope.
    """
    spec = tmp_path / "bare"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")

    assert not (spec / VERIFICATION_JSON).exists()


def test_two_passes_over_one_module_keep_both_records(snapshot: Path, tmp_path: Path) -> None:
    """The merge is what makes several commands share one attestation.

    A second command must not erase the first's answer — a run that did not put a question has said
    nothing about it, and dropping the earlier record would turn that into "never asked".
    """
    from just_dna_enricher.verification import ran, record_verification

    faithful = _faithful_rows()
    spec = _spec(tmp_path, _csv(faithful))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")
    record_verification(
        [ran("rsid_currency", subjects=4, findings=0, source="dbsnp")],
        spec,
        error=ClinPgxEnrichmentError,
    )

    records = _records(spec)
    assert set(records) == {"pgx_evidence_level", "rsid_currency"}
    assert records["pgx_evidence_level"].subjects == len(faithful)


def test_the_strict_refusal_attests_nothing(snapshot: Path, tmp_path: Path) -> None:
    """A raised pass produced no artifact, so there is nothing to record a check against."""
    rows, _ = _stale(_faithful_rows())
    spec = _spec(tmp_path, _csv(rows))
    with pytest.raises(ClinPgxEnrichmentError):
        enrich_clinpgx(spec, snapshot=snapshot, mode="strict", declared_use="non_commercial")
    assert not (spec / VERIFICATION_JSON).exists()


# ── a row checked against an annotation it never cited (RM297, S122) ─────────────────────────────


def _absent_id(rows: list[dict[str, str]]) -> str:
    """An annotation id the slice does not hold, derived from the ids it does."""
    held = {row[CURRENT_ARCHIVE.id_column] for row in _slice_rows(CURRENT_ARCHIVE.annotations)}
    candidate = str(max(int(i) for i in held) + 1)
    assert candidate not in held
    return candidate


def _moved(level: str) -> str:
    """A level that is not `level`, so the fixture cannot accidentally state the truth."""
    return "4" if level != "4" else "1A"


def _withdrawn_citation() -> tuple[dict[str, str], str]:
    """S122's shape: a row citing an annotation the snapshot no longer holds, at a level another
    annotation sharing its (rsid, drug, genotype, category) does not carry. Returns the row and the
    level the snapshot holds there."""
    row = _faithful_rows()[0]
    held = row["evidence_level"]
    return {**row, "annotation_id": _absent_id([row]), "evidence_level": _moved(held)}, held


def test_an_annotation_the_snapshot_lacks_is_withheld_not_compared(snapshot: Path, tmp_path: Path) -> None:
    """The fall-through used to compare the row against whichever annotation shared its category and
    refuse under strict on a record the row never cited. Now the lookup stops at the cited id."""
    row, held = _withdrawn_citation()
    result = enrich_clinpgx(
        _spec(tmp_path, _csv([row])), snapshot=snapshot, mode="strict", declared_use="non_commercial"
    )
    assert result.conflicts == []
    assert [(w.annotation_id, w.code) for w in result.withheld] == [
        (row["annotation_id"], "clinpgx_annotation_not_in_snapshot")
    ]
    text = str(result.withheld[0])
    for reading in ("withdrew", "mistyped", "never a ClinPGx accession"):
        assert reading in text, text
    assert held in text and row["annotation_id"] in text


def test_a_row_citing_no_annotation_is_reported_but_never_refused(snapshot: Path, tmp_path: Path) -> None:
    """No `annotation_id`: the category match is still reported, but the row claimed no record."""
    row = _faithful_rows()[0]
    uncited = {**row, "annotation_id": "", "evidence_level": _moved(row["evidence_level"])}
    result = enrich_clinpgx(
        _spec(tmp_path, _csv([uncited])), snapshot=snapshot, mode="strict", declared_use="non_commercial"
    )
    assert result.conflicts == []
    assert [(w.code, w.authored, w.held) for w in result.withheld] == [
        ("clinpgx_level_differs_from_uncited_annotation", uncited["evidence_level"], (row["evidence_level"],))
    ]


def test_a_withheld_row_still_counts_as_a_finding(snapshot: Path, tmp_path: Path) -> None:
    """Moving a row out of `conflicts` must not lower the published number for an unchanged module."""
    row, _ = _withdrawn_citation()
    spec = _spec(tmp_path, _csv([row]))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")
    record = _records(spec)["pgx_evidence_level"]
    assert (record.subjects, record.findings) == (1, 1)
    assert "clinpgx_annotation_not_in_snapshot" in (record.detail or "")


def test_a_conflict_through_the_rows_own_annotation_keeps_its_text(snapshot: Path, tmp_path: Path) -> None:
    """`@warning-text-is-api`: the own-id conflict is unchanged, byte for byte, and still refuses."""
    rows, moved = _stale(_faithful_rows())
    reported = next(
        r["evidence_level"] for r in _faithful_rows() if r["annotation_id"] == moved["annotation_id"]
    )
    result = enrich_clinpgx(_spec(tmp_path, _csv(rows)), snapshot=snapshot, declared_use="non_commercial")
    assert result.withheld == []
    assert [str(c) for c in result.conflicts] == [
        f"{moved['rsid']} + {moved['drug']} [{moved['genotype']}]: module says level "
        f"{moved['evidence_level']}, ClinPGx says {reported}"
    ]


def test_each_withheld_code_has_its_own_sentence() -> None:
    """A verdict with several arms owes a reason per arm, pairwise distinct (`@answered-is-not-absent`)."""
    texts = {
        code: str(WithheldLevel(code, "rs1", "d", "A/A", "1A", "1" if "snapshot" in code else None, ("3",)))
        for code in VALID_CLINPGX_WITHHELD_CODES
    }
    assert len(set(texts.values())) == len(VALID_CLINPGX_WITHHELD_CODES) == 2
    assert all("strict does not refuse" in text for text in texts.values())


# ── RM283: when the archive the lane builds from has gone quiet ──────────────────────────────────


def _heads(stamps: dict[str, object]) -> httpx.Client:
    """A client answering `HEAD <name>` from `stamps`: a date string is its `Last-Modified`, `None` a
    200 with no header, an int that status, and an exception class is raised as a transport failure."""

    def handler(request: httpx.Request) -> httpx.Response:
        name = request.url.path.rsplit("/", 1)[-1]
        answer = stamps[name]
        if isinstance(answer, type) and issubclass(answer, Exception):
            raise answer("egress down", request=request)
        if isinstance(answer, int):
            return httpx.Response(answer)
        headers = {"last-modified": answer} if answer else {}
        return httpx.Response(200, headers=headers)

    return httpx.Client(transport=httpx.MockTransport(handler))


_FRESH = "Sat, 05 Sep 2026 08:12:33 GMT"


def test_a_fresh_lane_records_every_date_and_says_nothing(tmp_path: Path) -> None:
    dates = probe_archive_dates(
        _heads({CURRENT_ARCHIVE.archive: _FRESH, **dict.fromkeys(SIBLING_ARCHIVES, _FRESH)})
    )
    result = build_snapshot(_archive(tmp_path), tmp_path / "out", archive_dates=dates)
    release = json.loads((tmp_path / "out" / "release.json").read_text())
    assert release["archive_last_modified"] == dict.fromkeys(
        (CURRENT_ARCHIVE.archive, *SIBLING_ARCHIVES), "2026-09-05T08:12:33Z"
    )
    assert release["dataset"].startswith("clinpgx")  # the label is still the CREATED_ date, not a header
    assert result.staleness is None


def test_a_lane_181_days_behind_its_newest_sibling_is_named(tmp_path: Path) -> None:
    stamps = {
        CURRENT_ARCHIVE.archive: "Mon, 06 Mar 2026 08:00:00 GMT",
        **dict.fromkeys(SIBLING_ARCHIVES, _FRESH),
    }
    result = build_snapshot(
        _archive(tmp_path), tmp_path / "out", archive_dates=probe_archive_dates(_heads(stamps))
    )
    assert result.staleness is not None
    days = int(re.search(r"(\d+) days before", result.staleness).group(1))
    assert days >= STALE_AFTER_DAYS


def test_rm175s_real_incident_is_the_named_fixture() -> None:
    """The retired `clinicalAnnotations.zip` as S3 served it on 2026-09-30: last written 2025-07-05,
    against siblings rebuilt 2026-09-05. Fourteen months, and nothing said so until RM283."""
    stamps = {
        "clinicalAnnotations.zip": "Sat, 05 Jul 2025 07:31:53 GMT",
        "variantAnnotations.zip": "Sat, 05 Sep 2026 08:14:03 GMT",
        "clinicalVariants.zip": "Sat, 05 Sep 2026 07:31:23 GMT",
    }
    finding = staleness_finding(probe_archive_dates(_heads(stamps), lane="clinicalAnnotations.zip"))
    assert finding is not None
    assert (
        "clinicalAnnotations.zip was last written 2025-07-05, 427 days before variantAnnotations.zip"
        in finding
    )


def test_a_sibling_that_does_not_answer_is_named_and_never_aged() -> None:
    stamps = {
        CURRENT_ARCHIVE.archive: "Mon, 06 Mar 2026 08:00:00 GMT",
        SIBLING_ARCHIVES[0]: httpx.ConnectError,
        SIBLING_ARCHIVES[1]: _FRESH,
    }
    dates = probe_archive_dates(_heads(stamps))
    assert dates.unanswered == [SIBLING_ARCHIVES[0]]
    finding = staleness_finding(dates)
    assert finding is not None and f"Not asked: {SIBLING_ARCHIVES[0]}" in finding


def test_a_sibling_missing_its_header_or_failing_leaves_nothing_to_compare() -> None:
    stamps = {CURRENT_ARCHIVE.archive: _FRESH, SIBLING_ARCHIVES[0]: None, SIBLING_ARCHIVES[1]: 503}
    dates = probe_archive_dates(_heads(stamps))
    assert dates.unanswered == sorted(SIBLING_ARCHIVES)
    assert staleness_finding(dates) is None  # withheld, not fresh


def test_a_build_from_a_local_archive_records_no_dates(tmp_path: Path) -> None:
    build_snapshot(_archive(tmp_path), tmp_path / "out")
    assert "archive_last_modified" not in json.loads((tmp_path / "out" / "release.json").read_text())


# ── RM560 repair 2: an edited drafted table's count includes the drafter's copies ─────────────────
def _drafted_from(spec: Path, snapshot: Path, *, dataset: str | None = None) -> str:
    """Stamp the licence row a draft from `snapshot` writes, digest included, and return its release."""
    release = load_snapshot(snapshot)[1].dataset
    row = CLINPGX_TERMS.row("annotation", declared_use="non_commercial", dataset=dataset or release)
    write_sources_csv(
        [row.model_copy(update={"draft_digest": draft_digest(spec, "clinpgx")})], spec / "sources.csv"
    )
    return release


def test_an_edit_after_a_draft_says_the_count_includes_copies(snapshot: Path, tmp_path: Path) -> None:
    """S205's shape: drafted, one level moved, so every row is compared and the rest are still copies."""
    faithful = _faithful_rows()
    spec = _spec(tmp_path, _csv(faithful))
    release = _drafted_from(spec, snapshot)
    untouched = enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")
    assert untouched.not_checked == "tautology", "an untouched draft still skips"

    rows, _moved = _stale(faithful)
    (spec / "pharm_variants.csv").write_text(_csv(rows))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")
    record = _records(spec)["pgx_evidence_level"]
    assert record.skipped is None and record.subjects == len(rows)
    assert release in (record.detail or "") and "how many is not recorded" in (record.detail or "")


def test_an_edit_after_a_draft_from_another_release_says_nothing_of_copies(
    snapshot: Path, tmp_path: Path
) -> None:
    """Rows copied from another release are a genuine comparison against this one."""
    rows, _moved = _stale(_faithful_rows())
    spec = _spec(tmp_path, _csv(_faithful_rows()))
    _drafted_from(spec, snapshot, dataset="clinpgx_1999-01-01")
    (spec / "pharm_variants.csv").write_text(_csv(rows))
    enrich_clinpgx(spec, snapshot=snapshot, declared_use="non_commercial")
    assert "how many is not recorded" not in (_records(spec)["pgx_evidence_level"].detail or "")


def test_unidentified_snapshot_annotations_do_not_match_a_cited_id(snapshot: Path, tmp_path: Path) -> None:
    path = snapshot / "data" / "annotations.parquet"
    frame = pl.read_parquet(path)
    frame.with_columns(pl.lit(None, dtype=pl.String).alias("annotation_id")).write_parquet(path)
    rows = _faithful_rows()
    result = enrich_clinpgx(_spec(tmp_path, _csv(rows)), snapshot=snapshot, declared_use="non_commercial")
    assert {item.annotation_id for item in result.withheld} == {row["annotation_id"] for row in rows}
