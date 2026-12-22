"""ClinVar → variants.csv (0.5.1, RM26) — gene-panel drafting with the zygosity left to a human.

Real snapshot where one is present, expectations computed. What is pinned: identity is filled whole
or not at all, `genotype` is always a stub, rows land in their gene's block, and a re-run after the
human decides adds nothing.
"""

import csv
import io
from pathlib import Path

import polars as pl
import pytest
from just_dna_compiler.compiler import compile_module, load_csv_rows, reverse_module
from just_dna_compiler.draft import PartialRow, RowOutcome
from just_dna_enricher.clin_sig import STATE_BY_CLIN_SIG
from just_dna_enricher.clinvar_draft import (
    _BROAD_CITATION_VARIATIONS,
    _MATCH_ON,
    DEFAULT_CLIN_SIG,
    ClinVarDraftResult,
    _identity_cells,
    _refusal_summary,
    _row_cells,
    _signature,
    _study_rows,
    _superseded_rsid_rows,
    draft_gene_panel,
    is_indel_record,
    multi_allelic_rsids,
    sole_expressible_genotype,
)
from just_dna_enricher.drafting import draft_digest
from just_dna_format import derive
from just_dna_format.base import authored_field_names
from just_dna_format.layout import SOURCES_CSV, preferred_spelling
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER
from just_dna_format.vrs import in_pseudoautosomal_region
from pydantic import ValidationError

#: The licence sidecar's current filename, derived rather than named: it gained a second
#: spelling in 0.6 (RM51) and the older one retires at 1.0, so a literal here would pin a test
#: to whichever spelling happened to be current when it was written.
_LICENCE_CSV = preferred_spelling(SOURCES_CSV)

_SNAPSHOT = Path(__file__).resolve().parents[2] / "data" / "interim" / "clinvar"
_needs_snapshot = pytest.mark.skipif(
    not (_SNAPSHOT / "data").is_dir(),
    reason="no local ClinVar snapshot (build it with `just-dna-enricher clinvar build`)",
)

_RECORD = {
    "chrom": "1",
    "start": 11796321,
    "ref": "G",
    "alt": "A",
    "rsid": "rs1801133",
    "gene": "MTHFR",
    "clin_sig": "pathogenic",
    "review_stars": 2,
    "condition": "Homocystinuria",
    "variation_id": "3520",
}


def _rows(path: Path) -> list[dict]:
    return list(csv.DictReader(io.StringIO(path.read_text())))


def test_identity_is_the_rsid_or_the_whole_coordinate_never_a_subset() -> None:
    """A lone `alts` on a position-only row mints a VRS id instead of `chrom:start:ref`, so a
    partial coordinate would silently change which variant the row *is*."""
    assert _identity_cells(_RECORD) == {"rsid": "rs1801133"}
    positional = {**_RECORD, "rsid": ""}
    assert _identity_cells(positional) == {"chrom": "1", "start": 11796321, "ref": "G", "alts": "A"}
    assert _identity_cells({**positional, "ref": ""}) is None  # incomplete → refused, not partial


def test_only_the_sources_own_call_is_folded_never_invented() -> None:
    cells = _row_cells(_RECORD)
    assert cells["clin_sig"] == "pathogenic"
    assert cells["state"] == "risk" and cells["pathogenic"] is True
    assert cells["clinvar"] is True
    assert "benign" not in cells
    assert cells["direction"] == cells["state"] and cells["stat_significance"] == "unknown"
    # nothing ClinVar does not publish
    for never in (
        "weight",
        "effect_size",
        "effect_measure",
        "trait_efo_id",
        "acmg_sf",
        "curator",
        "method",
        "genotype",
    ):
        assert never not in cells


def test_an_unmapped_call_leaves_state_to_the_human() -> None:
    cells = _row_cells({**_RECORD, "clin_sig": "uncertain_significance"})
    assert "state" not in cells and "pathogenic" not in cells


@_needs_snapshot
def test_a_real_panel_drafts_stubs_in_gene_blocks(tmp_path: Path) -> None:
    result = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT)
    assert result.added_for("variants.csv") > 0
    rows = _rows(tmp_path / "variants.csv")
    assert len(rows) == result.added_for("variants.csv")
    # grounding evidence is drafted alongside, from ClinVar's own literature links
    assert result.added_for("studies.csv") > 0
    # every drafted row is a stub, for the gene asked for, with an identity
    assert {r["genotype"] for r in rows} == {TEMPLATE_PLACEHOLDER}
    assert {r["gene"] for r in rows} == {"MTHFR"}
    assert all(r["rsid"] or (r["chrom"] and r["start"] and r["ref"]) for r in rows)
    assert {r["clin_sig"] for r in rows} <= DEFAULT_CLIN_SIG
    # a source rows were copied out of must be accounted for
    assert (tmp_path / _LICENCE_CSV).is_file()


@_needs_snapshot
def test_a_second_gene_lands_in_its_own_block_and_a_re_run_adds_nothing(tmp_path: Path) -> None:
    draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT)
    draft_gene_panel(tmp_path, ["BRCA1"], snapshot=_SNAPSHOT)
    genes = [r["gene"] for r in _rows(tmp_path / "variants.csv")]
    blocks = [g for i, g in enumerate(genes) if i == 0 or genes[i - 1] != g]
    assert len(blocks) == len(set(blocks)), "each gene must occupy one contiguous block"

    before = (tmp_path / "variants.csv").read_bytes()
    again = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT)
    assert again.added == 0 and again.already_present > 0
    assert (tmp_path / "variants.csv").read_bytes() == before


@_needs_snapshot
def test_widening_an_earlier_gene_inserts_into_its_block_without_touching_cells(
    tmp_path: Path,
) -> None:
    """The delegated-insertion case: new rows for a gene already drafted must join it, and every
    row they push down keeps its cells byte-for-byte."""
    draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT)
    draft_gene_panel(tmp_path, ["BRCA1"], snapshot=_SNAPSHOT)
    before = _rows(tmp_path / "variants.csv")
    before_cells = {tuple(r.items()) for r in before}

    result = draft_gene_panel(
        tmp_path,
        ["MTHFR"],
        snapshot=_SNAPSHOT,
        clin_sig=frozenset({"benign", "likely_benign"}),
    )
    assert result.added_for("variants.csv") > 0
    report = result.reports[0]
    assert report.shifted, "the later gene's rows should have moved down"

    after = _rows(tmp_path / "variants.csv")
    genes = [r["gene"] for r in after]
    blocks = [g for i, g in enumerate(genes) if i == 0 or genes[i - 1] != g]
    assert len(blocks) == len(set(blocks))
    assert len(after) == len(before) + result.added_for("variants.csv")  # nothing lost or doubled
    assert before_cells <= {tuple(r.items()) for r in after}  # and nothing rewritten


@_needs_snapshot
def test_an_unstated_use_is_fine_because_clinvar_is_public_domain(tmp_path: Path) -> None:
    """Unlike CPIC/ClinPGx, nothing here forbids sale — so the draft proceeds and the terms are
    still recorded, because attribution is asked for even when permission is not."""
    result = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT, declared_use="commercial")
    assert not result.skipped and result.added_for("variants.csv") > 0
    sources = _rows(tmp_path / _LICENCE_CSV)
    assert any(s["source"] == "clinvar" for s in sources)


@_needs_snapshot
def test_dry_run_writes_nothing(tmp_path: Path) -> None:
    result = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT, dry_run=True)
    assert result.added_for("variants.csv") > 0
    assert not (tmp_path / "variants.csv").exists()
    assert not (tmp_path / "studies.csv").exists()
    assert not (tmp_path / _LICENCE_CSV).exists()


# ── finding the snapshot (0.5) ───────────────────────────────────────────────────────────────────
#
# `snapshot` used to be a required argument, so the published snapshot could not reach an author: they
# had to build 4.4M records from a 200 MB VCF, or already know the cache path. Since the citations table
# is what makes a drafted panel compilable — `studies.csv` is mandatory and the VCF carries no PMIDs —
# and that table now travels with the published snapshot, the drafting path has to be able to get it.


def test_an_explicit_snapshot_is_taken_as_given(monkeypatch, tmp_path: Path) -> None:
    """The inject-only escape hatch: an explicit path is never second-guessed and nothing is resolved."""
    from just_dna_enricher import clinvar_draft

    def explode(*_a, **_k):
        raise AssertionError("an explicit --snapshot must not consult the cache or the network")

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", explode)
    monkeypatch.setattr(clinvar_draft, "ensure_clinvar_snapshot", explode)
    reference, warnings = clinvar_draft._resolve_snapshot(tmp_path / "explicit", offline=False, download=True)
    assert reference == tmp_path / "explicit" and warnings == []


def test_a_cached_snapshot_is_used_without_downloading(monkeypatch, tmp_path: Path) -> None:
    from just_dna_enricher import clinvar_draft

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: tmp_path / "cached")
    monkeypatch.setattr(
        clinvar_draft,
        "ensure_clinvar_snapshot",
        lambda *_a, **_k: pytest.fail("provisioned despite a usable cache"),
    )
    reference, warnings = clinvar_draft._resolve_snapshot(None, offline=False, download=True)
    assert reference == tmp_path / "cached" and warnings == []


def test_no_cache_provisions_the_published_snapshot(monkeypatch, tmp_path: Path) -> None:
    from just_dna_enricher import clinvar_draft

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: None)
    monkeypatch.setattr(clinvar_draft, "ensure_clinvar_snapshot", lambda: tmp_path / "fetched")
    reference, warnings = clinvar_draft._resolve_snapshot(None, offline=False, download=True)
    assert reference == tmp_path / "fetched" and warnings == []


def test_offline_without_a_snapshot_refuses_and_says_how_to_get_one(monkeypatch) -> None:
    """Drafting from no snapshot is not a degraded result, it is no result — so it raises rather than
    returning an empty draft that looks like "ClinVar has nothing for this gene"."""
    from just_dna_enricher import clinvar_draft
    from just_dna_enricher.clinvar_draft import ClinVarDraftError

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: None)
    monkeypatch.setattr(
        clinvar_draft,
        "ensure_clinvar_snapshot",
        lambda *_a, **_k: pytest.fail("--offline reached the network"),
    )
    with pytest.raises(ClinVarDraftError, match="no ClinVar snapshot found"):
        clinvar_draft._resolve_snapshot(None, offline=True, download=True)


def test_the_refusal_names_the_switch_that_actually_stopped_it(monkeypatch) -> None:
    """Both `--offline` and `--no-download` close this path, and the message used to name only the
    first — so an author who passed the second was told to drop a flag they had not used, and after a
    failed *provisioning attempt* (neither flag set) it named one nobody could drop."""
    from just_dna_enricher import clinvar_draft
    from just_dna_enricher.clinvar_draft import ClinVarDraftError

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: None)
    monkeypatch.setattr(
        clinvar_draft,
        "ensure_clinvar_snapshot",
        lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("HF unreachable")),
    )
    with pytest.raises(ClinVarDraftError) as offline:
        clinvar_draft._resolve_snapshot(None, offline=True, download=True)
    with pytest.raises(ClinVarDraftError) as no_download:
        clinvar_draft._resolve_snapshot(None, offline=False, download=False)
    with pytest.raises(ClinVarDraftError) as tried_and_failed:
        clinvar_draft._resolve_snapshot(None, offline=False, download=True)

    assert "Drop --offline" in str(offline.value)
    assert "Drop --no-download" in str(no_download.value)
    # Nothing was blocking: the request was made and failed, so no flag is named and the reason is.
    assert "Drop --" not in str(tried_and_failed.value)
    assert "HF unreachable" in str(tried_and_failed.value)


def test_a_failed_provisioning_refuses_with_the_reason_attached(monkeypatch) -> None:
    """HF has gone dark mid-demo; the refusal has to say that is what happened, not just "not found"."""
    from just_dna_enricher import clinvar_draft
    from just_dna_enricher.clinvar_draft import ClinVarDraftError

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: None)

    def boom():
        raise RuntimeError("HF unreachable")

    monkeypatch.setattr(clinvar_draft, "ensure_clinvar_snapshot", boom)
    with pytest.raises(ClinVarDraftError, match="HF unreachable"):
        clinvar_draft._resolve_snapshot(None, offline=False, download=True)


# ── an undecided clinical call: drafted with a second stub, not silently dropped ─────────────────
#
# `--clin-sig uncertain_significance` used to drop **every** row, reporting only a raw
# `state: Field required` — one identical line per row, 26 of them for a two-gene panel. The
# underlying decision was right (`STATE_BY_CLIN_SIG` folds only the four decided calls, because
# `VALID_STATES` has no "undecided" member and every candidate asserts something ClinVar did not);
# what was wrong is that the row was thrown away and the reason never stated.


def test_an_undecided_call_stubs_state_instead_of_refusing_the_row(tmp_path: Path) -> None:
    """The defect, demonstrated on the shape that produced it: the row must survive."""
    record = {**_RECORD, "clin_sig": "uncertain_significance"}
    cells = _row_cells(record)
    # The old path: `state` absent from an otherwise complete row, and `state` is required —
    # so building the row *without* stubbing it is exactly the refusal that used to happen.
    assert "state" not in cells
    with pytest.raises(ValidationError):
        VariantRow(**cells, genotype="A/G")
    # The fix: stub it, like `genotype`, and the row validates by omission.
    partial = PartialRow(
        model=VariantRow,
        cells=cells,
        stubbed=("genotype", "state"),
        match_on=("rsid", "chrom", "start", "ref", "alts"),
    )
    assert partial.validation_errors() == []


def test_a_decided_call_is_not_given_a_state_stub(tmp_path: Path) -> None:
    """Otherwise the fix would make work where the source already answered."""
    partial = PartialRow(
        model=VariantRow,
        cells=_row_cells(_RECORD),
        stubbed=("genotype",),
        match_on=("rsid", "chrom", "start", "ref", "alts"),
    )
    assert partial.validation_errors() == []
    assert _row_cells(_RECORD)["state"] == "risk"


def test_refusals_are_grouped_by_reason_with_a_count_never_one_line_per_row() -> None:
    """The aggregation rule, which this provider family has now needed five times."""
    invalid = [
        RowOutcome(("rs1", "", "", "", ""), "invalid", {"errors": (None, "state: Field required")}),
        RowOutcome(("rs2", "", "", "", ""), "invalid", {"errors": (None, "state: Field required")}),
        RowOutcome(("rs3", "", "", "", ""), "invalid", {"errors": (None, "genotype: bad allele")}),
    ]
    lines = _refusal_summary(invalid)
    assert len(lines) == 2, "one line per reason, not per row"
    by_reason = {line.split(" — ")[1].split(".")[0]: line for line in lines}
    assert by_reason["state: Field required"].startswith("2 row(s) not drafted")
    assert "rs1, rs2" in by_reason["state: Field required"]
    assert by_reason["genotype: bad allele"].startswith("1 row(s) not drafted")


def test_a_long_refusal_list_is_capped_because_it_is_context_not_a_worklist() -> None:
    invalid = [
        RowOutcome((f"rs{i}", "", "", "", ""), "invalid", {"errors": (None, "same reason")})
        for i in range(20)
    ]
    (line,) = _refusal_summary(invalid)
    assert line.startswith("20 row(s) not drafted")
    assert "and 14 more" in line


@_needs_snapshot
def test_an_undecided_panel_drafts_every_row_and_explains_the_state_stub(tmp_path: Path) -> None:
    """End to end on real records. XG has 1★+ uncertain variants; before the fix this drafted zero
    variant rows and emitted one raw pydantic line per record."""
    result = draft_gene_panel(
        tmp_path,
        ["XG"],
        snapshot=_SNAPSHOT,
        clin_sig={"uncertain_significance"},
        min_review_stars=1,
    )
    rows = _rows(tmp_path / "variants.csv")
    assert result.added_for("variants.csv") == len(rows) > 0
    assert result.invalid == 0, "nothing may be refused for a call the provider can stub"
    assert {r["clin_sig"] for r in rows} == {"uncertain_significance"}
    # both columns are stubbed, and nothing else is
    assert {r["genotype"] for r in rows} == {TEMPLATE_PLACEHOLDER}
    assert {r["state"] for r in rows} == {TEMPLATE_PLACEHOLDER}
    assert {r["conclusion"] for r in rows} != {""}, "the transcription still happened"

    # exactly one line explains the state stub, and it names the call rather than repeating per row
    state_lines = [w for w in result.warnings if "`state` placeholder" in w]
    assert len(state_lines) == 1
    assert "uncertain_significance" in state_lines[0]
    assert "no member meaning 'undecided'" in state_lines[0]

    # and the compiler refuses, naming both columns — the stub's whole purpose
    errors = compile_module(tmp_path, tmp_path / "out").errors
    assert any("genotype, state" in e for e in errors), errors


@_needs_snapshot
def test_the_genotype_worklist_covers_the_open_rows_and_no_others(tmp_path: Path) -> None:
    """The same property on a real gene: one line per row that still needs a human, and no more.

    It used to be handed every candidate record, so a "3 row(s) carry a placeholder" header was
    followed by a 27-line worklist naming rows that had been refused or were already present. Since
    RM71 the scope is the file's open stubs rather than a single run's additions — a re-run therefore
    adds nothing and still reports the same worklist, which is the whole point of the widening.
    """
    first = draft_gene_panel(
        tmp_path, ["XG"], snapshot=_SNAPSHOT, clin_sig={"uncertain_significance"}, min_review_stars=1
    )
    worklist = [w for w in first.warnings if w.strip().startswith("genotype for ")]
    assert len(worklist) == first.added_for("variants.csv")

    again = draft_gene_panel(
        tmp_path, ["XG"], snapshot=_SNAPSHOT, clin_sig={"uncertain_significance"}, min_review_stars=1
    )
    assert again.added_for("variants.csv") == 0
    assert [w for w in again.warnings if w.strip().startswith("genotype for ")] == worklist
    assert [w for w in again.warnings if "`state` placeholder" in w] == [
        w for w in first.warnings if "`state` placeholder" in w
    ]


@_needs_snapshot
def test_added_is_reported_per_table_because_a_total_matches_neither(tmp_path: Path) -> None:
    """`draft-panel` writes two tables, so the rolled-up `added` counts rows from both — which is what
    made the CLI print "added 7 row(s)" for 3 variants and 4 studies."""
    result = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT)
    variants, studies = result.added_for("variants.csv"), result.added_for("studies.csv")
    assert variants > 0 and studies > 0
    assert result.added == variants + studies
    assert result.added != variants, "the total is not the variant count — hence the per-table report"
    assert {r.csv_name for r in result.reports} == {"variants.csv", "studies.csv"}


# ── non-diploid contigs: the placeholder protects a decision that does not exist there (S6) ──────


def test_the_mitochondrial_genotype_is_written_because_only_one_is_expressible() -> None:
    """MT is haploid: `A/G` there asserts a second copy that is not present."""
    mt = {**_RECORD, "chrom": "MT", "start": 3243, "ref": "A", "alt": "G", "gene": "MT-TL1"}
    assert sole_expressible_genotype(mt) == "G"
    assert _row_cells(mt)["genotype"] == "G"
    # …and a diploid contig is untouched: the zygosity there is a real judgement.
    assert sole_expressible_genotype(_RECORD) is None
    assert "genotype" not in _row_cells(_RECORD)


def test_chr_y_is_decided_per_locus_because_par1_and_par2_are_diploid() -> None:
    """`XG` and `SPRY3` straddle a PAR boundary, so a contig-wide verdict is wrong for half of either.

    The expectation is computed from the same predicate the compiler's ploidy check uses rather than
    hardcoded, so a corrected PAR interval moves both together.
    """
    par = {**_RECORD, "chrom": "Y", "start": 500_000, "ref": "C", "alt": "T"}  # inside PAR1
    outside = {**_RECORD, "chrom": "Y", "start": 2_787_207, "ref": "G", "alt": "A"}  # SRY
    assert in_pseudoautosomal_region("Y", par["start"]) is True
    assert in_pseudoautosomal_region("Y", outside["start"]) is False

    assert sole_expressible_genotype(par) is None, "diploid here — the author still decides"
    assert sole_expressible_genotype(outside) == "A"


def test_an_undecidable_ploidy_keeps_the_placeholder() -> None:
    """Three-valued, and only `False` writes: `None` means the question could not be put."""
    no_position = {**_RECORD, "chrom": "Y", "start": None, "ref": "G", "alt": "A"}
    assert sole_expressible_genotype(no_position) is None
    multi_allelic = {**_RECORD, "chrom": "MT", "start": 3243, "ref": "A", "alt": "G,T"}
    assert sole_expressible_genotype(multi_allelic) is None


@_needs_snapshot
def test_a_mitochondrial_panel_drafts_compilable_rows_and_says_what_it_committed_to(
    tmp_path: Path,
) -> None:
    """The whole point: no placeholder to expand, so the consumer never writes the impossible pair."""
    result = draft_gene_panel(tmp_path, ["MT-TL1"], snapshot=_SNAPSHOT, min_review_stars=1)
    rows = _rows(tmp_path / "variants.csv")
    assert rows and result.added_for("variants.csv") == len(rows)
    assert TEMPLATE_PLACEHOLDER not in {r["genotype"] for r in rows}
    assert all("/" not in r["genotype"] and r["genotype"] for r in rows)
    # every written genotype is the record's own ALT, matched back through the row's identity
    assert not [w for w in result.warnings if w.strip().startswith("genotype for ")]

    # one aggregated line, naming the contig and the reading — never one per row
    notice = [w for w in result.warnings if "non-diploid contigs" in w]
    assert len(notice) == 1
    assert f"{len(rows)} row(s)" in notice[0] and "MT" in notice[0]
    assert "heteroplasmy.csv" in notice[0]


@_needs_snapshot
def test_the_compiler_accepts_what_the_provider_wrote_for_a_haploid_contig(tmp_path: Path) -> None:
    """The rows the old draft produced were refused (placeholder) or wrong (`A/G` on MT). Neither now.

    Demonstrated against the compiler's own non-diploid guardrail: the drafted rows raise no ploidy
    warning, while the two-allele spelling of the same rows does.
    """
    draft_gene_panel(tmp_path, ["MT-TL1"], snapshot=_SNAPSHOT, min_review_stars=1)
    (tmp_path / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: mt\n  title: MT\n  description: d\n  report_title: MT\n",
        encoding="utf-8",
    )
    drafted = compile_module(tmp_path, tmp_path / "out", resolve_with_ensembl=False)
    assert drafted.success, drafted.errors
    assert not [w for w in drafted.warnings if "not diploid" in w]

    # the same rows written the way a diploid fill would have written them
    text = (tmp_path / "variants.csv").read_text()
    header, *body = text.splitlines()
    genotype_at = header.split(",").index("genotype")
    faked = [header]
    for line in body:
        cells = line.split(",")
        cells[genotype_at] = f"{cells[genotype_at]}/{cells[genotype_at]}"
        faked.append(",".join(cells))
    (tmp_path / "variants.csv").write_text("\n".join(faked) + "\n", encoding="utf-8")
    diploid = compile_module(tmp_path, tmp_path / "out2", resolve_with_ensembl=False)
    assert [w for w in diploid.warnings if "not diploid" in w], "the guardrail must still fire"


# ── ClinVar files non-PMIDs under PubMed, and one used to kill a whole panel ─────────────────────


def test_a_citation_that_is_not_a_pmid_is_skipped_and_counted_not_raised() -> None:
    """Variation 12606 cites `168335863` — nine digits, where PubMed is at eight.

    The refusal is right (`StudyRow.pmid` cannot key on it); raising it out of a panel draft was not.
    The demonstration is the old behaviour on the same input: constructing the row directly still
    raises, so the skip is doing real work rather than describing an impossibility.
    """
    with pytest.raises(ValidationError):
        StudyRow(rsid="rs104894228", pmid="168335863")

    records = [{**_RECORD, "variation_id": "12606", "rsid": "rs104894228"}]
    links = {"12606": ["168335863", "20613862"]}
    result = _study_rows(records, links, 3, set(), roles={})

    assert [r.pmid for r in result.rows] == ["20613862"], "the usable citation still lands"
    assert (result.dropped, result.unusable) == (0, 1)


@_needs_snapshot
def test_the_two_citation_shortfalls_are_reported_apart(tmp_path: Path) -> None:
    """A cap is a choice this run made; an unusable id is a defect in the source. Different sentences."""
    result = draft_gene_panel(tmp_path, ["MTHFR"], snapshot=_SNAPSHOT, max_citations=1)
    # The cap's own sentence: since RM494 the broad-citation warning names --max-citations too.
    capped = [w for w in result.warnings if "further ClinVar citation(s) not drafted (--max-citations" in w]
    unusable = [w for w in result.warnings if "is not a\nPMID" in w or "is not a PMID" in w]
    assert len(capped) == 1
    assert not unusable, "MTHFR has no malformed citation; the sentence must not appear anyway"


# ── the API and the CLI describe the same command (RM4) ──────────────────────────────────────────


#: The two parameters the CLI spells differently, because a repeatable flag reads as the singular and
#: `--use` is the word the licence gate uses. Written out rather than inferred: a rename on either
#: side should fail this test and be looked at, which is the whole point of checking parity at all.
_CLI_SPELLINGS = {"genes": "gene", "declared_use": "use"}


def test_every_draft_panel_parameter_is_reachable_from_the_command_line() -> None:
    """`download` was a parameter of `draft_gene_panel` that `draft-panel` never exposed, so a
    documented behaviour ("provision the published snapshot when there is no local one") could be
    turned off from Python and not from the tool. Checked as a set rather than for that one flag:
    the next parameter added without a flag is the same defect, and this is what notices it.
    """
    import inspect

    from just_dna_enricher.cli import draft_panel_

    api = {_CLI_SPELLINGS.get(name, name) for name in inspect.signature(draft_gene_panel).parameters}
    assert api <= set(inspect.signature(draft_panel_).parameters)


def test_no_download_refuses_instead_of_provisioning(monkeypatch, tmp_path: Path) -> None:
    """The flag reaching the resolver through the command rather than around it."""
    from just_dna_enricher import clinvar_draft
    from just_dna_enricher.cli import app
    from typer.testing import CliRunner

    monkeypatch.setattr(clinvar_draft, "resolve_clinvar_reference", lambda: None)
    monkeypatch.setattr(
        clinvar_draft,
        "ensure_clinvar_snapshot",
        lambda *_a, **_k: pytest.fail("--no-download provisioned a snapshot"),
    )
    result = CliRunner().invoke(app, ["draft-panel", str(tmp_path), "--gene", "HBB", "--no-download"])
    assert result.exit_code == 1
    assert "no ClinVar snapshot found" in result.output


# ── the mirror pair, and why an rsID is flagged (S41) ───────────────────────────────────────────
#
# `multi_allelic_rsids` grouped on `(rsid, chrom, start, ref)` and fired on >1 alt inside the group,
# which is not the "more than one alt at one position" its own docstring claimed: a dup/del mirror
# pair at one position is two groups of one alt each, so the rsID went unflagged, both records
# reduced to the same rsid-only signature, and the second was dropped as `already_present`.

#: A ClinVar duplication beside its reciprocal deletion at one position, under one rsID — the
#: ordinary shape, not an exotic one. `rs80359609` in BRCA2 per the report; the 3★ expert-panel
#: record is the one that was being dropped, because `select_by_gene` orders by `ref` before
#: `review_stars DESC` and the survivor is therefore decided by allele spelling.
_MIRROR_PAIR = [
    {
        **_RECORD,
        "rsid": "rs80359609",
        "chrom": "13",
        "start": 32340301,
        "ref": "A",
        "alt": "AT",
        "gene": "BRCA2",
        "review_stars": 1,
        "condition": "Hereditary breast ovarian cancer syndrome",
        "variation_id": "111111",
    },
    {
        **_RECORD,
        "rsid": "rs80359609",
        "chrom": "13",
        "start": 32340301,
        "ref": "ATT",
        "alt": "A",
        "gene": "BRCA2",
        "review_stars": 3,
        "condition": "Breast-ovarian cancer, familial 2",
        "variation_id": "52138",
    },
]


def _drafted_signatures(records: list[dict]) -> list[tuple]:
    """The identities `draft_gene_panel`'s loop would write for these records, in its own order."""
    ambiguous = multi_allelic_rsids(records)
    out = []
    for record in records:
        rsid = (record.get("rsid") or "").strip()
        cells = _row_cells(record, force_coordinate=rsid in ambiguous or is_indel_record(record))
        out.append(_signature(cells) if cells is not None else None)
    return out


def test_a_dup_del_mirror_pair_does_not_collapse_onto_one_identity() -> None:
    """Two distinct allele events under one rsID must get two distinct rows.

    Asserted as *distinctness* rather than against written-down signatures: what the identity is
    spelled as is `_identity_cells`' business, and what matters here is only that the two records
    cannot land on the same row.
    """
    signatures = _drafted_signatures(_MIRROR_PAIR)
    assert None not in signatures, "both records carry a complete coordinate, so neither is unkeyable"
    assert len(set(signatures)) == len(_MIRROR_PAIR), f"the mirror pair collapsed onto {set(signatures)}"
    assert multi_allelic_rsids(_MIRROR_PAIR) == {"rs80359609"}


def test_the_pair_really_did_collapse_under_the_old_grouping() -> None:
    """The demonstration on the old predicate, rather than an assertion about it.

    Without this the test above proves the identities differ, not that they ever did not — and the
    old rule is three lines, so restating it is cheaper than trusting the claim.
    """

    def _old_predicate(records):
        alts_by_site: dict[tuple, set[str]] = {}
        for record in records:
            rsid = (record.get("rsid") or "").strip()
            if not rsid:
                continue
            site = (rsid, record.get("chrom"), record.get("start"), record.get("ref"))
            alts_by_site.setdefault(site, set()).add((record.get("alt") or "").strip())
        return {site[0] for site, alts in alts_by_site.items() if len(alts) > 1}

    assert _old_predicate(_MIRROR_PAIR) == set(), "the old rule saw nothing to flag"
    old = [
        _signature(_row_cells(r, force_coordinate=False))  # what the unflagged rsID produced
        for r in _MIRROR_PAIR
    ]
    assert len(set(old)) == 1, "both records really did reduce to one identity"


def test_the_same_allele_written_twice_is_still_one_claim() -> None:
    """Distinctness is over the allele event, not over records.

    A re-submission under a second `variation_id` is one claim written twice; flagging it would move
    the row to a coordinate identity that cannot separate the two anyway, so the predicate must not
    fire. This is the half that makes the rule *event*-level rather than merely wider.
    """
    resubmitted = [
        {**_RECORD, "rsid": "rsDUP", "variation_id": "1"},
        {**_RECORD, "rsid": "rsDUP", "variation_id": "2"},
    ]
    assert multi_allelic_rsids(resubmitted) == set()


def test_one_rsid_at_two_positions_is_flagged_too() -> None:
    """The same defect's other face: a differing position, not merely a differing `ref`.

    The old grouping keyed the site on the position as well, so this shape escaped for the same
    reason the mirror pair did — and it is the one that produces the report's second consequence,
    where resolution finds both loci and the compiler pairs the survivor's labels onto the wrong one.
    """
    two_places = [
        {**_RECORD, "rsid": "rsTWO", "chrom": "1", "start": 100, "ref": "C", "alt": "T"},
        {**_RECORD, "rsid": "rsTWO", "chrom": "1", "start": 200, "ref": "G", "alt": "A"},
    ]
    assert multi_allelic_rsids(two_places) == {"rsTWO"}
    assert len(set(_drafted_signatures(two_places))) == 2


def test_the_hfe_case_the_predicate_was_written_for_still_fires() -> None:
    """One position, one `ref`, two alts — the original motivating record. Widening kept it."""
    hfe = [
        {**_RECORD, "rsid": "rs773443949", "chrom": "6", "start": 26090951, "ref": "G", "alt": "A"},
        {**_RECORD, "rsid": "rs773443949", "chrom": "6", "start": 26090951, "ref": "G", "alt": "T"},
    ]
    assert multi_allelic_rsids(hfe) == {"rs773443949"}


@_needs_snapshot
def test_no_identity_collapses_on_a_real_cancer_panel(tmp_path: Path) -> None:
    """The measurement the report was made of, run against the snapshot rather than quoted.

    Every drafted identity must be unique across the whole selection: a repeat means two ClinVar
    records reduced to one row and one of them is about to be dropped by `append_partial_rows`. The
    genes are the report's own, and nothing here is a number read off a dump — the assertion is a
    relationship (identities == keyable records) that holds whatever the snapshot's vintage.
    """
    from just_dna_enricher.clinvar import select_by_gene

    records = select_by_gene(
        _SNAPSHOT,
        ["BRCA1", "BRCA2", "ATM", "MLH1", "MSH2"],
        clin_sig=sorted(DEFAULT_CLIN_SIG),
        min_review_stars=0,
    )
    assert records, "the snapshot must hold these genes or this proves nothing"
    signatures = _drafted_signatures(records)
    keyable = [s for s in signatures if s is not None]
    assert len(set(keyable)) == len(keyable), (
        f"{len(keyable) - len(set(keyable))} record(s) share an identity and would be dropped"
    )


# ── a re-draft is additive, so it cannot retract the collapse (S45) ─────────────────────────────
#
# Fixing the predicate repairs the *omission* for new drafts and does nothing for a module already
# drafted under the old one: `append_partial_rows` adds the coordinate-keyed rows and leaves the
# collapsed rsid-only row in place, because drafting appends and never mutates. The module then
# carries both the replacement rows and the row they replace — and the stale one is the one bearing
# the mislabelled expansion. Nothing in the file distinguishes it, so the drafter says so.


def _old_multi_allelic_rsids(records) -> set[str]:
    """The 0.6.2 predicate, restated: the site key carried `ref`, so a mirror pair never fired."""
    alts_by_site: dict[tuple, set[str]] = {}
    for record in records:
        rsid = (record.get("rsid") or "").strip()
        if not rsid:
            continue
        site = (rsid, record.get("chrom"), record.get("start"), record.get("ref"))
        alts_by_site.setdefault(site, set()).add((record.get("alt") or "").strip())
    return {site[0] for site, alts in alts_by_site.items() if len(alts) > 1}


def test_a_stale_rsid_only_row_is_named_after_a_re_draft(tmp_path: Path) -> None:
    """The remediation an author actually performs, end to end on the mirror pair.

    Drafts under the old predicate, then re-drafts the same directory with the current one — which is
    what "your module needs a re-draft" means to someone holding a spec. The coordinate rows arrive,
    the collapsed row stays, and the run must say which row is now superseded.
    """
    spec_dir = tmp_path / "spec"
    spec_dir.mkdir()

    ambiguous_old = _old_multi_allelic_rsids(_MIRROR_PAIR)
    assert ambiguous_old == set(), "the fixture must be the shape the old rule could not see"
    stale = [
        PartialRow(
            model=VariantRow,
            cells=_row_cells(record, force_coordinate=False),
            stubbed=("genotype", "state"),
            match_on=_MATCH_ON,
        )
        for record in _MIRROR_PAIR[:1]  # the collapse wrote exactly one row for the pair
    ]
    from just_dna_compiler.draft import append_partial_rows

    append_partial_rows(spec_dir, "variants.csv", stale, group_by=("gene",))
    before = _rows(spec_dir / "variants.csv")
    assert len(before) == 1 and before[0]["rsid"] == "rs80359609"
    assert not before[0]["chrom"], "the stale row identifies by rsID alone"

    # now the re-draft, with the current predicate
    ambiguous = multi_allelic_rsids(_MIRROR_PAIR)
    fixed = [
        PartialRow(
            model=VariantRow,
            cells=_row_cells(record, force_coordinate=True),
            stubbed=("genotype", "state"),
            match_on=_MATCH_ON,
        )
        for record in _MIRROR_PAIR
    ]
    report = append_partial_rows(spec_dir, "variants.csv", fixed, group_by=("gene",))
    notices = _superseded_rsid_rows(report.path, ambiguous)

    after = _rows(spec_dir / "variants.csv")
    assert len(after) == 3, "both coordinate rows were added beside the stale one, none removed"
    assert len([r for r in after if r["chrom"]]) == 2
    assert len(notices) == 1, "the superseded row must be reported"
    notice = notices[0]
    assert "rs80359609" in notice
    assert "removed nothing" in notice, "the notice must say the row was kept, not deleted"


def test_the_superseded_check_is_silent_on_a_module_drafted_correctly(tmp_path: Path) -> None:
    """A row is only superseded when *this run* would key that rsID by coordinate.

    The check must not fire on an ordinary rsid-only row, which is the normal identity for the
    overwhelming majority of a panel — a false positive here would tell an author to delete correct
    rows, which is worse than the silence it replaces.
    """
    spec_dir = tmp_path / "spec"
    spec_dir.mkdir()
    from just_dna_compiler.draft import append_partial_rows

    single = [
        PartialRow(
            model=VariantRow,
            cells=_row_cells(_RECORD, force_coordinate=False),
            stubbed=("genotype", "state"),
            match_on=_MATCH_ON,
        )
    ]
    report = append_partial_rows(spec_dir, "variants.csv", single, group_by=("gene",))
    assert _superseded_rsid_rows(report.path, multi_allelic_rsids([_RECORD])) == []
    # and it stays silent when the rsID is ambiguous but the row already carries its coordinate
    assert _superseded_rsid_rows(report.path, {"rs99999999"}) == []


@_needs_snapshot
def test_a_real_re_draft_reports_every_row_the_fix_supersedes(tmp_path: Path) -> None:
    """The reporter's own measurement, on a real gene, asserted as a relationship.

    Every identity a fresh draft produces must be present after a re-draft (nothing is missing), and
    every identity the re-drafted module has *beyond* the fresh one must be an rsid-only row that the
    notice names. That second set is what a count alone would hide, and it is the whole finding.
    """
    import just_dna_enricher.clinvar_draft as module

    def _identity(row: dict) -> tuple:
        return tuple((row.get(c) or "").strip() for c in _MATCH_ON)

    stale_dir, fresh_dir = tmp_path / "stale", tmp_path / "fresh"
    stale_dir.mkdir()
    fresh_dir.mkdir()
    kwargs = {"snapshot": _SNAPSHOT, "min_review_stars": 2, "max_citations": 0}

    # The drafter before S41 and before RM449: an indel record was drafted by rsID too.
    original, original_indel = module.multi_allelic_rsids, module.is_indel_record
    module.multi_allelic_rsids = _old_multi_allelic_rsids
    module.is_indel_record = lambda record: False
    try:
        draft_gene_panel(stale_dir, ["MLH1"], **kwargs)
    finally:
        module.multi_allelic_rsids, module.is_indel_record = original, original_indel

    draft_gene_panel(fresh_dir, ["MLH1"], **kwargs)
    result = draft_gene_panel(stale_dir, ["MLH1"], **kwargs)

    fresh = {_identity(r) for r in _rows(fresh_dir / "variants.csv")}
    redrafted = {_identity(r) for r in _rows(stale_dir / "variants.csv")}
    assert fresh - redrafted == set(), "the re-draft must recover every record the old rule dropped"

    superseded = redrafted - fresh
    assert superseded, "the fixture must actually have collapsed something"
    assert all(i[0] and not i[1] for i in superseded), "each is an rsid-only row"

    notice = [w for w in result.warnings if "identify by rsID alone" in w]
    assert len(notice) == 1, "one aggregated notice, never one line per row"
    assert f"{len(superseded)} row(s)" in notice[0], (
        "the count must be the number of superseded rows, not a sample"
    )


# ── RM71: the worklist is re-requestable from the command that produced it ───────────────────────
#
# The alleles a stubbed `genotype` must be written from live in the warning stream and nowhere else —
# every place they could legally be *written* is the wrong place, which is the decision. So the one
# obligation left is that the stream can be asked again: the worklist covers the file's current
# placeholder rows rather than only this run's additions, and `--dry-run` obtains it without appending.
#
# Synthetic snapshot throughout: these are the tests CI has to run, and CI has neither a ClinVar cache
# nor a network. The real-snapshot tests above still cover the same paths against 4.4M records.

_PANEL_RECORD = {
    "chrom": "16",
    "start": 23603601,
    "ref": "G",
    "alt": "T",
    "rsid": "rs118203998",
    "variation_id": "126595",
    "allele_id": "1",
    "gene": "PALB2",
    "genes": "PALB2",
    "clin_sig": "pathogenic",
    "clin_sig_raw": "Pathogenic",
    "review_status": "criteria_provided,_multiple_submitters,_no_conflicts",
    "review_stars": 2,
    "condition": "Hereditary breast ovarian cancer syndrome",
    "molecular_consequence": None,
    "variant_type": None,
    "origin": None,
}


def _panel_record(**overrides) -> dict:
    return {**_PANEL_RECORD, **overrides}


#: Three PALB2 records, each a distinct locus and rsID, so every one is drafted rsid-only.
_PALB2 = [
    _panel_record(),
    _panel_record(start=23619207, ref="C", alt="A", rsid="rs180177102", variation_id="126596"),
    _panel_record(start=23635291, ref="A", alt="G", rsid="rs587776527", variation_id="126597"),
]


def _snapshot_of(tmp_path: Path, records: list[dict], *, name: str = "clinvar") -> Path:
    """A ClinVar snapshot in the real on-disk layout, built from whatever records a test needs."""
    root = tmp_path / name
    (root / "data").mkdir(parents=True)
    pl.DataFrame(records).write_parquet(root / "data" / "chr.parquet")
    (root / "release.json").write_text(
        f'{{"clinvar_file_date": "2026-06-27", "record_count": {len(records)}}}', encoding="utf-8"
    )
    return root


def _spec_dir(tmp_path: Path, name: str = "spec") -> Path:
    spec = tmp_path / name
    spec.mkdir(parents=True, exist_ok=True)
    return spec


def _worklist(result: ClinVarDraftResult) -> list[str]:
    return [w for w in result.warnings if w.strip().startswith("genotype for ")]


def _named_in(lines: list[str]) -> set[str]:
    """The row each worklist line is about, read back out of the line."""
    return {line.split("genotype for ")[1].split(":")[0] for line in lines}


def _tree(spec: Path) -> dict[str, bytes]:
    """Every byte under a spec directory, so "wrote nothing" is measured rather than sampled."""
    return {str(p.relative_to(spec)): p.read_bytes() for p in sorted(spec.rglob("*")) if p.is_file()}


def test_a_second_run_reprints_the_worklist_because_the_stubs_are_still_open(tmp_path: Path) -> None:
    """The once-only property RM71 removes.

    The worklist used to be built inside `if report.added:` and scoped to the rows *this* run added,
    so a re-run of the command that produced it added nothing and therefore said nothing — and there
    was no other way to ask. It now covers the file's current placeholder rows.
    """
    snapshot = _snapshot_of(tmp_path, _PALB2)
    spec = _spec_dir(tmp_path)

    first = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)
    worklist = _worklist(first)
    assert len(worklist) == first.added_for("variants.csv") == len(_PALB2)

    again = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)
    assert again.added_for("variants.csv") == 0, "a re-draft appends nothing"
    assert _worklist(again) == worklist, "…and still answers the question it answered once"
    assert [w for w in again.warnings if "unreplaced genotype placeholder" in w], (
        "the header the worklist hangs off has to be reprinted too"
    )


def test_the_state_stub_is_reported_off_the_file_too_or_its_denominator_dangles(
    tmp_path: Path,
) -> None:
    """The two stub reports are one decision, not two.

    The `state` line counts rows "of that list", so leaving it scoped to a run while the genotype
    list is scoped to the file would put two different denominators in consecutive lines — and would
    leave half the open work re-requestable and half of it not.
    """
    undecided = [
        _panel_record(clin_sig="uncertain_significance", clin_sig_raw="Uncertain_significance"),
        _panel_record(
            start=23619207,
            ref="C",
            alt="A",
            rsid="rs180177102",
            variation_id="126596",
            clin_sig="uncertain_significance",
            clin_sig_raw="Uncertain_significance",
        ),
    ]
    snapshot = _snapshot_of(tmp_path, undecided)
    spec = _spec_dir(tmp_path)
    calls = frozenset({"uncertain_significance"})

    first = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    for row in _rows(spec / "variants.csv"):
        assert row["state"] == TEMPLATE_PLACEHOLDER
        assert not row.get("direction") and not row.get("stat_significance")
    again = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    assert again.added_for("variants.csv") == 0

    lines = [w for w in again.warnings if "`state` placeholder" in w]
    assert lines == [w for w in first.warnings if "`state` placeholder" in w]
    assert len(lines) == 1, "one line per clinical call, never one per row"
    assert f"{len(undecided)} row(s)" in lines[0]
    assert "uncertain_significance" in lines[0]
    assert "no member meaning 'undecided'" in lines[0]


def test_a_settled_row_leaves_the_worklist_and_a_refused_row_never_enters_it(tmp_path: Path) -> None:
    """The earlier repair's benefit, which the widening could easily have undone.

    Scoping the worklist to `added_records` is what kept refused rows and rows already settled out of
    it. Reading the file back keeps both out for a better reason — a refused row is not in the file,
    and a settled one no longer carries the placeholder.
    """
    refused = _panel_record(
        start=23640000,
        ref="T",
        alt="C",
        rsid="rs2000000001",
        variation_id="126598",
        clin_sig="not_a_clinvar_call",
    )
    snapshot = _snapshot_of(tmp_path, [*_PALB2, refused])
    spec = _spec_dir(tmp_path)
    calls = frozenset({"pathogenic", "not_a_clinvar_call"})

    first = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    assert first.invalid == 1, "the model must actually refuse the bad call, or this proves nothing"
    assert refused["rsid"] not in _named_in(_worklist(first))

    # The human settles one row by hand; drafting never touches the other two.
    settled = _PALB2[0]["rsid"]
    rows = _rows(spec / "variants.csv")
    header = (spec / "variants.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
    with open(spec / "variants.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        for row in rows:
            if row["rsid"] == settled:
                row["genotype"], row["state"] = "G/T", "risk"
            writer.writerow(row)

    again = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    named = _named_in(_worklist(again))
    assert settled not in named, "a settled row is not work"
    assert refused["rsid"] not in named, "a refused row is not in the file"
    assert named == {r["rsid"] for r in _PALB2[1:]}


def test_a_dry_run_writes_nothing_and_still_yields_the_run_s_worklist(tmp_path: Path) -> None:
    """`--dry-run` is how the worklist is obtained without appending, and it must not be a second
    answer: the lines a dry run reports are the lines the real run reports."""
    snapshot = _snapshot_of(tmp_path, _PALB2)
    dry, wet = _spec_dir(tmp_path, "dry"), _spec_dir(tmp_path, "wet")

    before = _tree(dry)
    dry_result = draft_gene_panel(dry, ["PALB2"], snapshot=snapshot, dry_run=True)
    assert _tree(dry) == before, "a dry run appends nothing — bytes, not file names"

    wet_result = draft_gene_panel(wet, ["PALB2"], snapshot=snapshot)
    assert set(_worklist(dry_result)) == set(_worklist(wet_result))

    # …and once the rows are on disk, the dry run reads them back rather than re-adding them.
    after = _tree(wet)
    again = draft_gene_panel(wet, ["PALB2"], snapshot=snapshot, dry_run=True)
    assert again.added_for("variants.csv") == 0
    assert set(_worklist(again)) == set(_worklist(wet_result))
    assert _tree(wet) == after


def test_a_placeholder_row_this_run_cannot_describe_is_named_with_its_alleles_withheld(
    tmp_path: Path,
) -> None:
    """Tri-state, on a file the run only partly covers.

    Drafting gene by gene is the normal way a panel is built, so a run's records cover some of the
    file's placeholder rows and not others. The alleles for the rest are genuinely unknown here —
    withheld, never guessed — but the rows are still work, so they are counted and their genes named.
    """
    other = [
        _panel_record(
            chrom="17",
            start=43045703,
            ref="C",
            alt="T",
            rsid="rs80357906",
            gene="BRCA1",
            genes="BRCA1",
            variation_id="17662",
        ),
    ]
    snapshot = _snapshot_of(tmp_path, [*_PALB2, *other])
    spec = _spec_dir(tmp_path)

    draft_gene_panel(spec, ["BRCA1"], snapshot=snapshot)
    result = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)

    assert _named_in(_worklist(result)) == {r["rsid"] for r in _PALB2}, (
        "only the rows this run holds records for get an allele line"
    )
    uncovered = [w for w in result.warnings if "alleles this run cannot state" in w]
    assert len(uncovered) == 1, "one aggregated line, never one per row"
    assert f"{len(other)} row(s)" in uncovered[0]
    assert "BRCA1" in uncovered[0] and "rs80357906" not in uncovered[0]
    # …and the header counts them, because they will not compile either.
    header = [w for w in result.warnings if "unreplaced genotype placeholder" in w]
    assert f"{len(_PALB2) + len(other)} row(s)" in header[0]


def test_a_haploid_row_is_written_whole_so_it_never_becomes_worklist(tmp_path: Path) -> None:
    """`sole_expressible_genotype` decided that row, so naming it would be work that does not exist —
    the defect the worklist was first narrowed to fix, which the widening must not reintroduce."""
    mito = _panel_record(
        chrom="MT",
        start=3243,
        ref="A",
        alt="G",
        rsid="rs199474657",
        gene="MT-TL1",
        genes="MT-TL1",
        variation_id="9611",
    )
    snapshot = _snapshot_of(tmp_path, [*_PALB2, mito])
    spec = _spec_dir(tmp_path)

    draft_gene_panel(spec, ["PALB2", "MT-TL1"], snapshot=snapshot)
    again = draft_gene_panel(spec, ["PALB2", "MT-TL1"], snapshot=snapshot)
    mito_only = draft_gene_panel(spec, ["MT-TL1"], snapshot=snapshot)

    rows = {r["rsid"]: r for r in _rows(spec / "variants.csv")}
    assert rows[mito["rsid"]]["genotype"] == "G", "the one expressible genotype was written"
    assert _named_in(_worklist(again)) == {r["rsid"] for r in _PALB2}

    # Asked about MT-TL1 alone, the run has no open row of its own: the only placeholders left in the
    # file are the PALB2 ones it cannot state alleles for, and the mitochondrial row is in neither list.
    assert _worklist(mito_only) == [], "nothing this run covers is open"
    header = [w for w in mito_only.warnings if "unreplaced genotype placeholder" in w]
    assert f"{len(_PALB2)} row(s)" in header[0], "the haploid row is not counted as work"
    uncovered = [w for w in mito_only.warnings if "alleles this run cannot state" in w]
    assert "PALB2" in uncovered[0] and "MT-TL1" not in uncovered[0]


def test_a_scaffolded_template_row_is_not_drafting_work(tmp_path: Path) -> None:
    """A file-scoped report has to know what a row in the file *is*.

    `scaffold`/`stub` writes a template row carrying the placeholder in `rsid` as well as in
    `genotype` and `state`. It is open work — the compiler refuses it by name — but it is not
    drafting work: it has no identity, so no run can ever hold its alleles, and counting it here
    would put a row no draft produced into a worklist under the sentinel's own name.
    """
    snapshot = _snapshot_of(tmp_path, _PALB2)
    spec = _spec_dir(tmp_path)
    header = ",".join(authored_field_names(VariantRow))
    template = dict.fromkeys(authored_field_names(VariantRow), "")
    for column in ("rsid", "genotype", "state", "conclusion"):
        template[column] = TEMPLATE_PLACEHOLDER
    (spec / "variants.csv").write_text(
        header + "\n" + ",".join(template[name] for name in authored_field_names(VariantRow)) + "\n",
        encoding="utf-8",
    )

    result = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)

    rows = _rows(spec / "variants.csv")
    assert sum(1 for r in rows if r["rsid"] == TEMPLATE_PLACEHOLDER) == 1, "still there, untouched"
    counts = [w for w in result.warnings if "unreplaced genotype placeholder" in w]
    assert f"{len(_PALB2)} row(s)" in counts[0], "the template row is not counted as drafted work"
    assert not [w for w in result.warnings if "alleles this run cannot state" in w], (
        "and it must not be reported as a row whose alleles some other run could state"
    )
    assert TEMPLATE_PLACEHOLDER not in "".join(w for w in result.warnings if "`state` placeholder" in w), (
        "the sentinel is never a row label"
    )


def test_both_stub_lists_name_a_row_the_same_way(tmp_path: Path) -> None:
    """An rsID naming several alleles is written by coordinate, so the authored row carries no
    `rsid` cell — and a report that read the label off the file would call that row
    `16:23603601` in one line and `rs118203998` in the line above it. Same row, two names, and no
    way to cross-reference the two lists."""
    multi = [
        _panel_record(clin_sig="uncertain_significance", clin_sig_raw="Uncertain_significance"),
        _panel_record(
            ref="G",
            alt="C",
            variation_id="126599",
            clin_sig="uncertain_significance",
            clin_sig_raw="Uncertain_significance",
        ),
    ]
    snapshot = _snapshot_of(tmp_path, multi)
    spec = _spec_dir(tmp_path)
    calls = frozenset({"uncertain_significance"})

    first = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    assert not [r["rsid"] for r in _rows(spec / "variants.csv") if r["rsid"]], (
        "the fixture must actually force the coordinate identity, or this proves nothing"
    )

    again = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls)
    dry = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, clin_sig=calls, dry_run=True)

    def _state_labels(result: ClinVarDraftResult) -> set[str]:
        line = next(w for w in result.warnings if "`state` placeholder" in w)
        return {label.strip() for label in line.split("Affected: ")[1].rstrip(".").split(",")}

    assert _state_labels(again) == _named_in(_worklist(again)), (
        "the two lists must name the same rows in the same words"
    )
    assert _state_labels(dry) == _state_labels(again) == _state_labels(first), (
        "and a dry run is not a second answer"
    )


# ── an indel record is drafted with its coordinate (RM449) ──────────────────────────────────────

#: S158's pair, as ClinVar files it: the insertion under the rsID (VCV 370313) and the deletion at the same
#: position under none (VCV 3653980). Drafted rsID-only, the insertion's `C/CT` was filled on both events.
_S158 = [
    _panel_record(
        rsid="rs1057516393",
        chrom="11",
        start=108256251,
        ref="C",
        alt="CT",
        gene="ATM",
        genes="ATM",
        variation_id="370313",
    ),
    _panel_record(
        rsid="",
        chrom="11",
        start=108256251,
        ref="CT",
        alt="C",
        gene="ATM",
        genes="ATM",
        variation_id="3653980",
    ),
]


def test_an_indel_record_is_drafted_with_its_own_coordinate_and_a_substitution_keeps_its_rsid(
    tmp_path: Path,
) -> None:
    spec = _spec_dir(tmp_path)
    records = [*_S158, _panel_record()]
    result = draft_gene_panel(spec, ["ATM", "PALB2"], snapshot=_snapshot_of(tmp_path, records))
    rows = _rows(spec / "variants.csv")
    identities = sorted((r["rsid"], r["chrom"], r["start"], r["ref"], r["alts"]) for r in rows)
    assert identities == [
        ("", "11", "108256251", "C", "CT"),
        ("", "11", "108256251", "CT", "C"),
        ("rs118203998", "", "", "", ""),
    ]
    assert any("1 indel rsID(s) (rs1057516393)" in w and "(RM449)" in w for w in result.warnings)
    assert is_indel_record(_S158[0]) and is_indel_record(_S158[1]) and not is_indel_record(_panel_record())


# ── RM494: the cap is spent on the narrowest papers first, and a broad one is named ──────────────

#: ACMG/AMP 2015, the framework S173 found drafted as a study on 29 of a SHOX draft's 60 rows.
_ACMG_2015 = "25741868"
#: Two real PALB2 papers stand in for studies of the variant; only their breadth in the fixture matters.
_NARROW = ("31206626", "33471991")


def _cite(snapshot: Path, links: list[tuple[str, str]]) -> None:
    """Write the snapshot's citations table, plus enough other variations citing ACMG 2015 to make it a
    framework by the drafter's bar, as ClinVar's 900,244 are."""
    others = [(str(9_000_000 + i), _ACMG_2015) for i in range(_BROAD_CITATION_VARIATIONS)]
    rows = links + others
    (snapshot / "citations").mkdir()
    pl.DataFrame({"variation_id": [v for v, _ in rows], "pmid": [p for _, p in rows]}).write_parquet(
        snapshot / "citations" / "citations.parquet"
    )


def _studies(spec: Path) -> list[dict]:
    with (spec / "studies.csv").open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_the_cap_takes_the_narrow_paper_and_names_the_framework_it_kept(tmp_path: Path) -> None:
    """Ordered by the PMID string, `25741868` sorts ahead of `31206626` and took the one slot."""
    snapshot = _snapshot_of(tmp_path, _PALB2)
    first, second, third = (r["variation_id"] for r in _PALB2)
    _cite(snapshot, [(first, _ACMG_2015), (first, _NARROW[0]), (second, _ACMG_2015), (third, _NARROW[1])])
    spec = _spec_dir(tmp_path)
    result = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot, max_citations=1)
    cited = {(row["rsid"], row["pmid"]) for row in _studies(spec)}
    by_variation = {r["variation_id"]: r["rsid"] for r in _PALB2}
    assert cited == {
        (by_variation[first], _NARROW[0]),
        (by_variation[second], _ACMG_2015),
        (by_variation[third], _NARROW[1]),
    }, "the narrow paper wins the slot; the framework is kept only where nothing narrower exists"
    (named,) = [w for w in result.warnings if "classification method" in w]
    assert f"{_ACMG_2015} ({_BROAD_CITATION_VARIATIONS + 2:,} variations, 1 row(s))" in named
    assert named.startswith("1 drafted studies.csv row(s)")
    assert [w for w in result.warnings if "--max-citations 1)" in w], "the capped one is still counted"


def test_no_framework_drafted_means_no_sentence(tmp_path: Path) -> None:
    snapshot = _snapshot_of(tmp_path, _PALB2)
    first = _PALB2[0]["variation_id"]
    _cite(snapshot, [(first, _ACMG_2015), (first, _NARROW[0])])
    result = draft_gene_panel(_spec_dir(tmp_path), ["PALB2"], snapshot=snapshot, max_citations=1)
    assert not [w for w in result.warnings if "classification method" in w]


def test_breadth_orders_and_the_pmid_breaks_ties() -> None:
    records = [{**_RECORD, "variation_id": "1"}]
    links = {"1": ["40000000", "30000000", "20000000"]}
    result = _study_rows(records, links, 2, set(), {"40000000": 1, "30000000": 1, "20000000": 5}, roles={})
    assert [r.pmid for r in result.rows] == ["30000000", "40000000"] and result.dropped == 1


# Both ATM variations in S158 link these papers in ClinVar (RM520).
_ATM_PMIDS = ["23807571", "25614872", "28492532"]


def test_atm_study_rows_keep_each_allele_for_each_shared_pmid() -> None:
    links = {record["variation_id"]: _ATM_PMIDS for record in _S158}
    rows = _study_rows(_S158, links, len(_ATM_PMIDS), set(), roles={}).rows
    expected = {(record["ref"], pmid) for record in _S158 for pmid in _ATM_PMIDS}
    assert {(row.ref, row.pmid) for row in rows} == expected
    assert len(rows) == len(expected)


@pytest.mark.parametrize("old_draft", [False, True], ids=["fresh", "old-key"])
def test_atm_studies_append_missing_alleles_once(tmp_path: Path, old_draft: bool) -> None:
    spec = _spec_dir(tmp_path)
    path = spec / "studies.csv"
    first = _S158[0]
    existing = b""
    present: set[tuple[str, str]] = set()
    if old_draft:
        # Both variant rows exist in an affected module, but only the first allele has studies.
        old_snapshot = _snapshot_of(tmp_path, _S158, name="old")
        _cite(old_snapshot, [(first["variation_id"], pmid) for pmid in _ATM_PMIDS])
        draft_gene_panel(spec, ["ATM"], snapshot=old_snapshot)
        present = {(first["ref"], pmid) for pmid in _ATM_PMIDS}
        assert {(row["ref"], row["pmid"]) for row in _studies(spec)} == present
        existing = path.read_bytes()

    snapshot = _snapshot_of(tmp_path, _S158)
    _cite(snapshot, [(record["variation_id"], pmid) for record in _S158 for pmid in _ATM_PMIDS])
    result = draft_gene_panel(spec, ["ATM"], snapshot=snapshot)
    expected = {(record["ref"], pmid) for record in _S158 for pmid in _ATM_PMIDS}
    rows = _studies(spec)
    assert {(row["ref"], row["pmid"]) for row in rows} == expected
    assert len(rows) == len(expected)
    assert result.added_for("studies.csv") == len(expected - present)
    complete = path.read_bytes()
    assert complete.startswith(existing)

    again = draft_gene_panel(spec, ["ATM"], snapshot=snapshot)
    assert again.added_for("studies.csv") == 0
    assert path.read_bytes() == complete


@pytest.mark.parametrize("call", sorted(STATE_BY_CLIN_SIG))
def test_folded_clinvar_row_is_already_upgraded(tmp_path: Path, call: str) -> None:
    record = _panel_record(clin_sig=call, clin_sig_raw=call.capitalize())
    snapshot = _snapshot_of(tmp_path, [record])
    spec = _spec_dir(tmp_path)
    draft_gene_panel(spec, [record["gene"]], snapshot=snapshot, clin_sig=frozenset({call}))
    path = spec / "variants.csv"
    genotype = "/".join(sorted((record["ref"], record["alt"])))
    path.write_text(path.read_text().replace(TEMPLATE_PLACEHOLDER, genotype))
    rows, errors, _ = load_csv_rows(path, VariantRow, path.name)
    assert not errors
    (row,) = rows
    assert row.clin_sig == call and row.state == STATE_BY_CLIN_SIG[call]
    assert row.direction == derive.direction_from_state(row.state)
    assert row.stat_significance == "unknown"
    assert row.needs_upgrade is False
    assert row.upgraded() == row


def test_folded_axes_round_trip_and_a_redraft_preserves_older_rows(tmp_path: Path) -> None:
    snapshot = _snapshot_of(tmp_path, _PALB2)
    _cite(snapshot, [(r["variation_id"], _NARROW[0]) for r in _PALB2])
    spec = _spec_dir(tmp_path)
    (spec / "module_spec.yaml").write_text(
        "schema_version: '1.0'\nmodule:\n  name: palb2\n  title: PALB2\n"
        "  description: ClinVar calls for PALB2\n  report_title: PALB2 variants\n"
    )
    draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)
    path = spec / "variants.csv"
    records = {record["rsid"]: record for record in _PALB2}
    cells = _rows(path)
    assert {row["rsid"] for row in cells} == records.keys()
    for row in cells:
        record = records[row["rsid"]]
        row["genotype"] = "/".join(sorted((record["ref"], record["alt"])))
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)

    first = compile_module(spec, tmp_path / "first", resolve_with_ensembl=False)
    assert first.success, first.errors
    weights = pl.read_parquet(tmp_path / "first" / "weights.parquet")
    assert set(weights.select("rsid", "direction", "stat_significance").rows()) == {
        (r["rsid"], derive.direction_from_state(STATE_BY_CLIN_SIG[r["clin_sig"]]), "unknown") for r in _PALB2
    }
    reverse_module(tmp_path / "first", tmp_path / "reverse")
    second = compile_module(tmp_path / "reverse", tmp_path / "second", resolve_with_ensembl=False)
    assert second.success, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest

    # An older header may even omit the axes. Matching existing identities must not widen it.
    checked = draft_digest(spec, "clinvar")
    assert checked is not None
    old_header = [name for name in cells[0] if name not in {"direction", "stat_significance"}]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=old_header, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cells)
    before = path.read_bytes()
    assert draft_digest(spec, "clinvar") == checked
    again = draft_gene_panel(spec, ["PALB2"], snapshot=snapshot)
    assert path.read_bytes() == before
    (report,) = [r for r in again.reports if r.csv_name == path.name]
    assert {o.status for o in report.outcomes} == {"already_present"}
    old = compile_module(spec, tmp_path / "old", resolve_with_ensembl=False)
    assert old.success, old.errors
    assert old.manifest.content_signature != first.manifest.content_signature
    old_weights = pl.read_parquet(tmp_path / "old" / "weights.parquet")
    assert set(old_weights.select("direction", "stat_significance").rows()) == {(None, None)}
