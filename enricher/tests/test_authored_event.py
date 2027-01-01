"""The enricher judges whether an authored spelling and a resolved one are one event (RM375).

**The red case is real.** `reference_examples/cpic_gene_pairs/haplotypes.csv` authors NUDT15's
`rs761191455` at `13:48041104` (no `ref`), the old Ensembl snapshot's right-shifted spelling
`G>GG`; the new snapshot (`ensembl_variations_split`, dbSNP 157) places it left-aligned at
`13:48041103 T>TG`. GRCh38 reads `…GAGCCT G AAAAAA…` with the `T` at 48041103, so the inserted `G` slides
one base right and no further: the two are one event. Until RM375 compile called the row
`positional_identity_contradicted`, the rsid↔coordinate pass called it a disagreement (an insertion's
one-base `ref` read as a substitution), and `--rederive` called a respelling a source change whenever
a row had no VRS id.

The reference window is recorded once from seqrepo (`assets/grch38_rm375_nudt15_window.json`), so
nothing here needs the network; the one opt-in test reads seqrepo itself
(`JUST_DNA_NETWORK_TESTS=1`).
"""

import ast
import csv
import io
import json
import re
from pathlib import Path
from unittest.mock import Mock

import polars as pl
import pytest
from ga4gh.vrs.dataproxy import _DataProxy
from just_dna_compiler.compiler import compile_module, reverse_module
from just_dna_compiler.compiler.subjects import MODULE_LOCUS_TABLES, VARIANTS_CSV
from just_dna_compiler.compiler.tables import TABLE_KINDS
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.enrich.outcome import SubjectDrift, _drift_case
from just_dna_enricher.enrich.rederive_words import RESPELLED_BY_CASE
from just_dna_enricher.enrich.subjects import collect_subjects
from just_dna_enricher.events import (
    AUTHORED_EVENT_VERDICT,
    Allele,
    authored_event,
    names_event,
    same_allele_sets,
    same_event,
)
from just_dna_enricher.placement import compare_placements
from just_dna_enricher.resolver import check_rsid_coordinates, coordinate_verdict
from just_dna_enricher.sequences import ResolvedLocus, SequenceProxy, indel_spellings
from just_dna_enricher.vrs import VrsMinter
from just_dna_format.base import authored_field_names
from just_dna_format.keys import key_allele
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.vocab import VALID_AUTHORED_EVENT_VERDICTS
from just_dna_format.vrs import refget_accession

_ROOT = Path(__file__).resolve().parents[2]
_WINDOW = json.loads((_ROOT / "assets" / "grch38_rm375_nudt15_window.json").read_text(encoding="utf-8"))
_FIRST, _BASES = _WINDOW["windows"][0]["start"], _WINDOW["windows"][0]["bases"]
_ACCESSION = refget_accession("13")

RSID = "rs761191455"
#: The new snapshot's spelling and the old one's, as each snapshot holds them (domain constants).
NEW = ("13", 48041103, "T", "TG")
OLD = ("13", 48041104, "G", "GG")


def read(chrom: str, start: int, end: int) -> str | None:
    """1-based inclusive GRCh38 bases from the recorded window, clipped at the left edge only."""
    if chrom != "13" or end < _FIRST or end > _FIRST + len(_BASES) - 1:
        return None
    return _BASES[max(start, _FIRST) - _FIRST : end - _FIRST + 1]


class _RecordedBases(_DataProxy):
    """A `ga4gh.vrs` data proxy holding only the recorded window; any read outside it raises."""

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        lo, hi = int(start or 0) - (_FIRST - 1), int(end or 0) - (_FIRST - 1)
        if identifier != f"ga4gh:{_ACCESSION}" or lo < 0 or hi > len(_BASES) or hi < lo:
            raise ValueError(f"{identifier}:[{start},{end}) is outside the recorded window")
        return _BASES[lo:hi]

    def get_metadata(self, identifier: str) -> dict:
        if identifier != f"ga4gh:{_ACCESSION}":
            raise KeyError(identifier)
        return {"length": 10**9, "aliases": [identifier], "alphabet": "ACGT"}


class RecordedSequences(SequenceProxy):
    """The run's own proxy class, reading the recorded window instead of seqrepo."""

    def proxy(self) -> _DataProxy:
        return _RecordedBases()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        return read("13", start + 1, end) if accession == _ACCESSION else None


def _mint(minter: VrsMinter):
    return lambda chrom, start, ref, alt: minter.mint(chrom, start, ref, alt)[0]


OFFLINE = _mint(VrsMinter(offline=True))


# ── the judge on its own ─────────────────────────────────────────────────────────────────────────


def test_the_window_holds_both_spellings_and_the_walk_finds_exactly_them() -> None:
    assert read("13", NEW[1], NEW[1] + 1) == "TG", "the recorded bases are the ones the spellings name"
    assert indel_spellings(*NEW, read) == [NEW, OLD]
    assert indel_spellings(*OLD, read) == [NEW, OLD], "either spelling walks to the same anchors"
    assert indel_spellings(*NEW, lambda *_: None) is None


#: `(authored chrom, start, ref, alts)`, the read window, and the answer the one judge owes, against the
#: new snapshot's `13:48041103 T>TG`. The corpus every registered judge is run over.
CORPUS: list[tuple[str, tuple, bool, bool | None]] = [
    ("the cpic row: old anchor, no ref", ("13", OLD[1], None, None), True, True),
    ("the old anchor and its base", ("13", OLD[1], "G", None), True, True),
    ("the old spelling whole", OLD, True, True),
    ("a half coordinate (no chrom)", (None, OLD[1], None, None), True, True),
    ("no reference read", ("13", OLD[1], None, None), False, None),
    ("the old spelling whole, offline", OLD, False, None),
    ("outside every base the event touches", ("13", NEW[1] + 40, None, None), True, False),
    ("another contig", ("12", OLD[1], None, None), True, False),
    ("a padded ref, no alt", ("13", NEW[1] - 1, "CT", None), True, None),
]


@pytest.mark.parametrize(
    ("authored", "reads", "expected"), [c[1:] for c in CORPUS], ids=[c[0] for c in CORPUS]
)
def test_names_event_answers_three_ways(authored: tuple, reads: bool, expected: bool | None) -> None:
    window = read if reads else None
    assert names_event(*authored, Allele(*NEW), mint=OFFLINE, read_window=window) is expected


def test_an_insertion_touches_its_anchor_and_the_next_base_only() -> None:
    """A 3 bp insertion `GAC` after the `T` slides through `GAAA` to anchor 48041105, and sits between
    that anchor and 48041106. A position past that is outside the event however long the payload."""
    ins = Allele("13", NEW[1], "T", "TGAC")
    assert [s[1] for s in indel_spellings(*ins.spelling, read)] == [NEW[1], NEW[1] + 1, NEW[1] + 2]
    assert names_event("13", NEW[1] + 3, None, None, ins, mint=OFFLINE, read_window=read) is None
    assert names_event("13", NEW[1] + 4, None, None, ins, mint=OFFLINE, read_window=read) is False


def test_a_moved_substitution_is_a_different_event_with_no_reference() -> None:
    """A substitution cannot slide, so no read is needed to call another position another event."""
    snv = Allele("2", 135851076, "G", "A")
    assert names_event("2", 135851077, None, None, snv, mint=OFFLINE, read_window=None) is False
    assert names_event("2", 135851076, None, None, snv, mint=OFFLINE, read_window=None) is True


# ── the class: every judge of two spellings answers what the one judge answers ──────────────────
#
# A registry, walked: each entry adapts one site that compares two spellings for event identity onto
# the corpus. `test_the_registry_is_every_caller_of_the_judge` asserts it is every site that calls the
# judge, so a new comparer cannot join the tier without joining the corpus.


def _locus(spelling: tuple, **extra: object) -> dict[str, object]:
    chrom, start, ref, alt = spelling
    return {"chrom": chrom, "start": start, "ref": ref, "alts": alt, **extra}


def _rows(spelling: tuple) -> list[ResolutionRow]:
    chrom, start, ref, alt = spelling
    return [
        ResolutionRow(
            variant_key=RSID, rsid=RSID, chrom=chrom, start=start, ref=ref, alts=alt, status="resolved"
        )
    ]


_VERDICT = {"same_event": True, "different_event": False, "undecided": None}


def _via_authored_event(authored: tuple, window) -> bool | None:
    judged = authored_event(authored, _locus(NEW), mint=OFFLINE, read_window=window)
    return None if judged is None else _VERDICT[judged[0]]


def _via_coordinate_verdict(authored: tuple, window) -> bool | None:
    chrom, start, ref, _alts = authored
    return coordinate_verdict(chrom or NEW[0], start, ref, [_locus(NEW)], mint=OFFLINE, read_window=window)


def _same_events(before, after, *, mint, read_window) -> bool | None:
    """The drift's tri-state, read off its case (RM394): `True` respelled, `None` undecided, else `False`."""
    return RESPELLED_BY_CASE[_drift_case(before, after, mint=mint, read_window=read_window)]


def _via_same_events(authored: tuple, window) -> bool | None:
    if authored[2] is None or authored[3] is None:
        pytest.skip("a recorded row is a whole spelling")
    return _same_events(_rows(authored), _rows(NEW), mint=OFFLINE, read_window=window)


def _via_compare_placements(authored: tuple, window) -> bool | None:
    if authored[2] is None or authored[3] is None:
        pytest.skip("a placement is a whole spelling")
    check = compare_placements(
        {RSID: [_locus(NEW)]},
        {RSID: "ensembl"},
        {"clinvar": {RSID: [_locus(authored)]}},
        mint=OFFLINE,
        read_window=window,
    )
    if check.contested:
        return False
    return {"same_event": True, "undecided": None}[check.rows[(RSID, (NEW[0], NEW[1], NEW[2], NEW[3]))][1]]


JUDGES = {
    ("events", "authored_event"): _via_authored_event,
    ("resolver", "coordinate_verdict"): _via_coordinate_verdict,
    ("enrich.outcome", "_drift_case"): _via_same_events,
    ("placement", "compare_placements"): _via_compare_placements,
}


@pytest.mark.parametrize(
    ("authored", "reads", "expected"), [c[1:] for c in CORPUS], ids=[c[0] for c in CORPUS]
)
@pytest.mark.parametrize("site", list(JUDGES), ids=[".".join(k) for k in JUDGES])
def test_every_judge_answers_the_corpus_as_the_one_judge_does(
    site: tuple[str, str], authored: tuple, reads: bool, expected: bool | None
) -> None:
    if site == ("placement", "compare_placements") and authored[0] != NEW[0]:
        pytest.skip("a witness on another contig is no counterpart: unplaced, never compared")
    assert JUDGES[site](authored, read if reads else None) is expected


#: The judge's entry points, and the functions allowed to call them: the registry above plus the judge's
#: own internals and the run that stamps the verdict on a row.
_ENTRY_POINTS = {"same_event", "names_event", "authored_event", "same_allele_sets", "covers"}
_INTERNAL = {
    ("events", "names_event"),
    ("events", "same_allele_sets"),
    ("events", "covers"),
    ("enrich.orchestration", "_run_enrichment"),
}


def test_the_registry_is_every_caller_of_the_judge() -> None:
    """An AST walk over the enricher: every function calling the judge is registered or internal."""
    src = _ROOT / "enricher" / "src" / "just_dna_enricher"
    callers: set[tuple[str, str]] = set()
    for path in src.rglob("*.py"):
        module = ".".join(path.relative_to(src).with_suffix("").parts)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.FunctionDef):
                continue
            for call in ast.walk(node):
                if isinstance(call, ast.Call):
                    name = getattr(call.func, "id", None) or getattr(call.func, "attr", None)
                    if name in _ENTRY_POINTS:
                        callers.add((module, node.name))
    assert callers == set(JUDGES) | _INTERNAL


def test_the_cell_is_a_closed_vocabulary_and_the_judge_writes_only_its_members() -> None:
    assert set(AUTHORED_EVENT_VERDICT.values()) == VALID_AUTHORED_EVENT_VERDICTS
    with pytest.raises(ValueError):
        ResolutionRow(variant_key=RSID, authored_event="respelled")


# ── the drift canary: respelled / moved / unknown ────────────────────────────────────────────────


def test_rederive_drift_is_three_valued() -> None:
    same = _same_events(_rows(OLD), _rows(NEW), mint=OFFLINE, read_window=read)
    unknown = _same_events(_rows(OLD), _rows(NEW), mint=OFFLINE, read_window=None)
    moved = _same_events(
        _rows(("2", 135851077, "G", "A")), _rows(("2", 135851076, "G", "A")), mint=OFFLINE, read_window=None
    )
    assert (same, unknown, moved) == (True, None, False)
    texts = [str(SubjectDrift(RSID, "a", "b", respelled)) for respelled in (True, None, False)]
    assert "respelled" in texts[0] and "undecided" in texts[1] and "moved" in texts[2]
    assert len(set(texts)) == 3


def test_an_offline_locus_kept_whole_against_its_online_pieces_is_unknown_never_moved() -> None:
    """RM376's case, `rs746071566`: offline the hosting filter cannot settle an indel ALT and keeps the
    whole locus; online RM270 splits it and keeps the piece the genotype names. The source answered
    once; the two runs kept different indel ALTs of it, so the drift is undecided, not a move."""
    whole = [Allele("X", 100, "AG", "A"), Allele("X", 100, "AG", "AGGG"), Allele("X", 100, "AG", "AGGGG")]
    piece = [Allele("X", 100, "AG", "A")]
    assert same_allele_sets(whole, piece, mint=OFFLINE, read_window=None) is None
    assert (
        same_allele_sets(
            [Allele("X", 100, "G", "A"), Allele("X", 100, "G", "T")],
            [Allele("X", 100, "G", "A")],
            mint=OFFLINE,
            read_window=None,
        )
        is False
    )
    assert same_event(Allele(*OLD), Allele(*NEW), mint=OFFLINE, read_window=read) is True


# ── end to end: the real row, enriched against the new spelling, compiled, reversed ─────────────


_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)


def _spec(root: Path, start: int = OLD[1]) -> Path:
    """The cpic_gene_pairs row, verbatim but for `start` where a test moves it."""
    spec = root / "spec"
    spec.mkdir(parents=True)
    (spec / "module_spec.yaml").write_text(_YAML, encoding="utf-8")
    (spec / "haplotypes.csv").write_text(
        f"haplotype_name,rsid,chrom,start,allele,gene\n*1,{RSID},13,{start},G,NUDT15\n", encoding="utf-8"
    )
    return spec


def _snapshot(root: Path) -> Path:
    """An Ensembl snapshot placing the rsID as the new release does."""
    data = root / "ensembl" / "data"
    data.mkdir(parents=True)
    chrom, start, ref, alt = NEW
    pl.DataFrame([{"id": RSID, "chrom": chrom, "start": start, "ref": ref, "alt": alt}]).write_parquet(
        data / "variants.parquet"
    )
    return root / "ensembl"


class _NoLiveEnsembl:
    def resolve_rsid(self, rsid: str):
        raise AssertionError(f"live Ensembl asked about {rsid}")

    def resolve_rsid_rest(self, rsid: str):
        return None, None

    def close(self) -> None:
        return None


def _enrich(spec: Path, root: Path, monkeypatch: pytest.MonkeyPatch, *, recorded: bool = True, **kwargs):
    if recorded:
        monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", RecordedSequences)
    options = {
        "ensembl_cache": _snapshot(root),
        "download": False,
        "use_gnomad": False,
        "verify_ref": False,
        "verify_clinsig": False,
        "verify_rsids": False,
        "verify_datasets": False,
        "resolver": _NoLiveEnsembl(),
    }
    options.update(kwargs)
    return enrich(spec, **options)


def _resolution(spec: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO((spec / "resolution.csv").read_text(encoding="utf-8"))))


# RM730: the MSH2 row from compiler/tests/test_symbolic_alleles.py. Only its length and anchor
# matter here. Stand in for the deleted bases with C and the flanks with T so it cannot slide.
_MSH2 = ("rs1667266283", "2", 47475521, "G", "<DEL:926>")
_MSH2_REF = _MSH2[3] + "C" * 926


class _DeletionReference(SequenceProxy):
    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        if accession != refget_accession(_MSH2[1]):
            return None
        anchor = _MSH2[2] - 1
        return "".join(
            _MSH2_REF[i] if 0 <= i < len(_MSH2_REF) else "T" for i in range(start - anchor, end - anchor)
        )


def test_symbolic_deletion_with_rsid_compiles_strictly_and_round_trips(tmp_path: Path) -> None:
    rsid, chrom, start, ref, alt = _MSH2
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n", encoding="utf-8")
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene,effect_allele\n"
        f"{rsid},{chrom},{start},{ref},{alt},{alt}/{ref},risk,a 926 bp MSH2 deletion,MSH2,{alt}\n",
        encoding="utf-8",
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{rsid},16199547\n", encoding="utf-8")
    snapshot = tmp_path / "ensembl"
    (snapshot / "data").mkdir(parents=True)
    pl.DataFrame([{"id": rsid, "chrom": chrom, "start": start, "ref": _MSH2_REF, "alt": ref}]).write_parquet(
        snapshot / "data" / "variants.parquet"
    )
    enrich(spec, offline=True, ensembl_cache=snapshot, sequences=_DeletionReference(offline=True))
    first = compile_module(spec, tmp_path / "a1", strict=True)
    assert first.success, first.errors
    (row,) = _resolution(spec)
    assert (row["rsid"], row["ref"], row["alts"], row["authored_event"], row["judged_coordinate"]) == (
        rsid,
        _MSH2_REF,
        ref,
        "same_event",
        f"{chrom}:{start}:{ref}:{alt}",
    )
    restored = tmp_path / "rev"
    reverse_module(tmp_path / "a1", restored)
    with (restored / "variants.csv").open(encoding="utf-8") as stream:
        (variant,) = csv.DictReader(stream)
    assert (variant["rsid"], variant["ref"], variant["alts"], variant["genotype"]) == (
        rsid,
        ref,
        alt,
        f"{alt}/{ref}",
    )
    second = compile_module(restored, tmp_path / "a2", strict=True)
    assert second.success, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest

    # A 0.14.4 verdict has no ALT. A fresh judgement restores agreement on this same snapshot.
    path = spec / "resolution.csv"
    row["judged_coordinate"] = f"{chrom}:{start}:{ref}"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    old = compile_module(spec, tmp_path / "old", strict=True)
    assert not old.success and any("enrich --rederive" in error for error in old.errors)
    enrich(spec, offline=True, ensembl_cache=snapshot, rederive=True)
    assert compile_module(spec, tmp_path / "renewed", strict=True).success

    variants = spec / "variants.csv"
    variants.write_text(variants.read_text().replace(alt, "<DEL:500>", 1))
    stale = compile_module(spec, tmp_path / "stale", strict=True)
    assert not stale.success and any("enrich --rederive" in error for error in stale.errors)
    enrich(spec, offline=True, ensembl_cache=snapshot, rederive=True)
    assert _resolution(spec)[0]["authored_event"] == "undecided"
    assert not compile_module(spec, tmp_path / "unsettled", strict=True).success

    # A fresh answer of the edited length can now establish agreement.
    pl.DataFrame(
        [{"id": rsid, "chrom": chrom, "start": start, "ref": ref + "C" * 500, "alt": ref}]
    ).write_parquet(snapshot / "data" / "variants.parquet")
    enrich(spec, offline=True, ensembl_cache=snapshot, rederive=True)
    assert _resolution(spec)[0]["authored_event"] == "same_event"
    fresh = compile_module(spec, tmp_path / "fresh", strict=True)
    assert fresh.success, fresh.errors


@pytest.mark.parametrize(
    ("alts", "expected"),
    [
        (_MSH2[4], "same_event"),
        (f"A,{_MSH2[4]}", "same_event"),
        ("<DEL:ME:926>", "undecided"),
        ("<DEL:925>", "undecided"),
        ("<DEL>", "undecided"),
        ("<DUP:926>", "undecided"),
    ],
)
def test_symbolic_deletion_at_the_resolved_anchor_without_a_reference(alts: str, expected: str) -> None:
    _, chrom, start, ref, _ = _MSH2
    locus = ResolvedLocus(chrom=chrom, start=start, ref=_MSH2_REF, alts=ref)
    assert authored_event((chrom, start, ref, alts), locus, mint=OFFLINE, read_window=None) == (
        expected,
        # The bound ALT list is sorted, as every key is (D5).
        f"{chrom}:{start}:{ref}:{','.join(sorted(alts.split(',')))}",
    )


@pytest.mark.parametrize(("anchor", "alt"), [("T", "G"), ("GC", "G"), ("G", "A")])
def test_symbolic_deletion_needs_one_matching_base_and_a_pure_deletion(anchor: str, alt: str) -> None:
    _, chrom, start, _, token = _MSH2
    event = Allele(chrom, start, _MSH2_REF, alt)
    assert names_event(chrom, start, anchor, token, event, mint=OFFLINE, read_window=None) is None


@pytest.mark.parametrize(("reads", "expected"), [(True, "same_event"), (False, "undecided")])
def test_symbolic_deletion_at_a_later_anchor_in_a_repeat(reads: bool, expected: str) -> None:
    chrom, start, ref, _ = OLD
    assert read(chrom, start, start + 2) == "GAA"
    locus = ResolvedLocus(chrom=chrom, start=start, ref="GA", alts=ref)
    authored = (chrom, start + 1, "A", "<DEL:1>")
    assert authored_event(authored, locus, mint=OFFLINE, read_window=read if reads else None) == (
        expected,
        f"{chrom}:{start + 1}:A:{authored[3]}",
    )


def _pair_record(spec: Path) -> dict:
    doc = json.loads((spec / VERIFICATION_JSON).read_text(encoding="utf-8"))
    return {r["check"]: r for r in doc["records"]}["rsid_coordinate_agreement"]


def _contradictions(warnings: list[str]) -> list[str]:
    return [w for w in warnings if "are left exactly as authored" in w]


_ACCUSING = re.compile(r"\b(contradicts|disagreement|disagrees)\b")


def test_the_cpic_row_is_judged_the_same_event_and_compiles_as_agreement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path)
    _enrich(spec, tmp_path, monkeypatch)
    (row,) = _resolution(spec)
    assert (row["start"], row["ref"], row["alts"], row["authored_event"], row["judged_coordinate"]) == (
        str(NEW[1]),
        NEW[2],
        NEW[3],
        "same_event",
        f"13:{OLD[1]}",
    )
    assert _pair_record(spec)["findings"] == 0, "the insertion's one-base ref is not a substitution"

    first = compile_module(spec, tmp_path / "a1", strict=True)
    assert first.success, first.errors
    assert _contradictions(first.manifest.compilation.warnings) == []
    hap = pl.read_parquet(tmp_path / "a1" / "haplotypes.parquet")
    assert (hap["chrom"].to_list(), hap["start"].to_list(), hap["ref"].to_list()) == (
        ["13"],
        [OLD[1]],
        [None],
    )

    reverse_module(tmp_path / "a1", tmp_path / "rev")
    second = compile_module(tmp_path / "rev", tmp_path / "a2", strict=True)
    assert second.success, second.errors
    one, two = first.manifest, second.manifest
    assert (one.content_signature, one.compilation.resolution_signature, one.artifact.digest) == (
        two.content_signature,
        two.compilation.resolution_signature,
        two.artifact.digest,
    )
    assert _contradictions(one.compilation.warnings) == _contradictions(two.compilation.warnings) == []


def test_offline_the_same_row_is_undecided_and_compile_withholds_without_accusing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path)
    _enrich(spec, tmp_path, monkeypatch, recorded=False, offline=True)
    (row,) = _resolution(spec)
    assert row["authored_event"] == "undecided"
    assert _pair_record(spec)["findings"] == 0, "undecided is never a disagreement"

    result = compile_module(spec, tmp_path / "a1")
    assert result.success, result.errors
    (line,) = _contradictions(result.manifest.compilation.warnings)
    assert "undecided" in line and not _ACCUSING.search(line), line


def test_a_coordinate_outside_the_event_is_a_different_event_and_still_accused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, start=NEW[1] + 40)
    _enrich(spec, tmp_path, monkeypatch)
    (row,) = _resolution(spec)
    assert row["authored_event"] == "different_event"
    assert _pair_record(spec)["findings"] == 1
    result = compile_module(spec, tmp_path / "a1")
    (line,) = _contradictions(result.manifest.compilation.warnings)
    assert "contradicts" in line


def test_an_identical_spelling_records_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """Nothing to judge: the compiler sees agreement on its own, and a verdict on every agreeing row
    would only be noise in every committed table."""
    spec = _spec(tmp_path, start=NEW[1])
    _enrich(spec, tmp_path, monkeypatch)
    (row,) = _resolution(spec)
    assert row["authored_event"] == ""


def test_the_pair_check_reads_the_judge(tmp_path: Path) -> None:
    """`check_rsid_coordinates` with the reference reaches a verdict where it used to accuse."""
    pairs = [(RSID, "13", OLD[1], None)]
    loci = {RSID: [_locus(NEW)]}
    judged = check_rsid_coordinates(pairs, loci, mint=OFFLINE, read_window=read)
    blind = check_rsid_coordinates(pairs, loci, mint=OFFLINE, read_window=None)
    assert (judged.subjects, judged.disagreements, judged.undecided) == (1, [], [])
    assert (blind.subjects, blind.disagreements, blind.undecided) == (0, [], [RSID])


@pytest.mark.network
def test_the_cpic_row_against_seqrepo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """The same judgement with the run's own sequence service, not the recorded window."""
    spec = _spec(tmp_path)
    _enrich(spec, tmp_path, monkeypatch, recorded=False)
    (row,) = _resolution(spec)
    assert row["authored_event"] == "same_event"
    assert row["vrs_id"], "online, the insertion's id is minted"


def _insertion_spec(root: Path, alts: str) -> Path:
    spec = root / "spec"
    spec.mkdir(exist_ok=True)
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n")
    chrom, start, ref, _ = OLD
    (spec / "variants.csv").write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        f'{RSID},{chrom},{start},{ref},"{alts}",{ref}/{ref},risk,NUDT15 insertion,NUDT15\n'
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{RSID},30447069\n")
    return spec


@pytest.mark.parametrize("other", ["", ",A"])
def test_spelled_insertion_edit_needs_a_fresh_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, other: str
) -> None:
    spec = _insertion_spec(tmp_path, OLD[3] + other)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    (row,) = _resolution(spec)
    assert row["authored_event"] == "same_event"
    _insertion_spec(tmp_path, ",".join(reversed((OLD[3] + other).split(","))))
    first = compile_module(spec, tmp_path / "first", strict=True)
    assert first.success, first.errors
    back = reverse_module(tmp_path / "first", tmp_path / "back")
    assert _resolution(back)[0]["judged_coordinate"] == row["judged_coordinate"]
    second = compile_module(back, tmp_path / "second", strict=True)
    assert second.success and first.manifest.artifact.digest == second.manifest.artifact.digest

    _insertion_spec(tmp_path, OLD[3] + "G" + other)
    stale = compile_module(spec, tmp_path / "stale", strict=True)
    assert not stale.success and "rsid_coordinate_disagrees" in stale.errors_summary
    assert any("enrich --rederive" in error for error in stale.errors)
    _enrich(spec, tmp_path / "merge", monkeypatch, offline=True)
    assert _resolution(spec)[0]["judged_coordinate"] == row["judged_coordinate"]
    assert not compile_module(spec, tmp_path / "merged", strict=True).success
    _enrich(spec, tmp_path / "refresh", monkeypatch, offline=True, rederive=True)
    assert _resolution(spec)[0]["authored_event"] != "same_event"
    assert not compile_module(spec, tmp_path / "different", strict=True).success

    # As for MSH2, a rederive can restore agreement only when the snapshot supports the new length.
    chrom, start, ref, alt = NEW
    snapshot = tmp_path / "ensembl"
    pl.DataFrame([{"id": RSID, "chrom": chrom, "start": start, "ref": ref, "alt": alt + "G"}]).write_parquet(
        snapshot / "data" / "variants.parquet"
    )
    enrich(spec, ensembl_cache=snapshot, offline=True, rederive=True)
    assert _resolution(spec)[0]["authored_event"] == "same_event"
    assert compile_module(spec, tmp_path / "corrected", strict=True).success


def test_legacy_insertion_verdict_is_kept_until_rederived(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = _insertion_spec(tmp_path, OLD[3])
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    (row,) = _resolution(spec)
    legacy = ":".join(map(str, OLD[:3]))
    row["judged_coordinate"] = legacy
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    _enrich(spec, tmp_path / "merge", monkeypatch, offline=True)
    assert _resolution(spec)[0]["judged_coordinate"] == legacy
    assert compile_module(spec, tmp_path / "legacy", strict=True).success
    _enrich(spec, tmp_path / "refresh", monkeypatch, offline=True, rederive=True)
    assert _resolution(spec)[0]["judged_coordinate"] == f"{legacy}:{OLD[3]}"
    assert compile_module(spec, tmp_path / "fresh", strict=True).success


def _shared_insertion(root: Path, first: str, second: str) -> Path:
    spec = _insertion_spec(root, first)
    chrom, start, ref, insertion = OLD
    # Keep the second genotype consistent with its own list, even on a refused row.
    alt = (second or insertion).split(",")[0]
    genotype = key_allele("genotype", f"{ref}/{alt}")
    with (spec / "variants.csv").open("a", encoding="utf-8") as stream:
        stream.write(f'{RSID},{chrom},{start},{ref},"{second}",{genotype},risk,NUDT15 insertion,NUDT15\n')
    return spec


def _strict_round_trip(spec: Path, root: Path) -> None:
    first = compile_module(spec, root / "first", strict=True)
    assert first.success, first.errors
    back = reverse_module(root / "first", root / "back")
    assert _resolution(back)[0]["judged_coordinate"] == _resolution(spec)[0]["judged_coordinate"]
    second = compile_module(back, root / "second", strict=True)
    assert second.success, second.errors
    assert first.manifest.content_signature == second.manifest.content_signature
    assert first.manifest.artifact.digest == second.manifest.artifact.digest
    for result in (first, second):
        assert "positional_identity_contradicted" not in result.manifest.compilation.warnings_summary


@pytest.mark.parametrize("other", [OLD[3], "", f"{OLD[3]},A", f"{OLD[3]},C"])
@pytest.mark.parametrize("reverse", [False, True])
def test_shared_verdict_covers_each_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, other: str, reverse: bool
) -> None:
    # Even when two lists overlap, only the insertion explains the shifted spelling.
    base = f"{OLD[3]},A" if other.endswith(",C") else OLD[3]
    first, second = (other, base) if reverse else (base, other)
    spec = _shared_insertion(tmp_path, first, second)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    _strict_round_trip(spec, tmp_path)
    (row,) = _resolution(spec)
    expected = authored_coordinate_key(*OLD[:3], alts=OLD[3])
    assert (row["authored_event"], row["judged_coordinate"]) == ("same_event", expected)

    # Editing the stated row must still invalidate agreement when the blank row came first.
    _shared_insertion(tmp_path, first, OLD[3] + "G")
    stale = compile_module(spec, tmp_path / "stale", strict=True)
    assert not stale.success and "rsid_coordinate_disagrees" in stale.errors_summary


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("wrong", [OLD[3] + "G", "A", "A,<DEL:50>"])
def test_only_agreeing_lists_contribute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reverse: bool, wrong: str
) -> None:
    good = OLD[3]
    if "<" in wrong:
        # Judged alone, the symbol falls back to the anchor. The list must fail first.
        locus = _locus(NEW)
        alone = authored_event((*OLD[:3], "<DEL:50>"), locus, mint=OFFLINE, read_window=read)
        whole = authored_event((*OLD[:3], wrong), locus, mint=OFFLINE, read_window=read)
        assert alone is not None and alone[0] == "same_event"
        assert whole is not None and whole[0] != "same_event"
    spec = _shared_insertion(tmp_path, wrong, good) if reverse else _shared_insertion(tmp_path, good, wrong)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    (row,) = _resolution(spec)
    assert (row["authored_event"], row["judged_coordinate"]) == (
        "same_event",
        authored_coordinate_key(*OLD[:3], alts=good),
    )
    result = compile_module(spec, tmp_path / "strict", strict=True)
    assert not result.success and result.errors_summary == {"rsid_coordinate_disagrees": 1}


@pytest.mark.parametrize("alts", [f"{OLD[3]},A", f"A,{OLD[3]}"])
def test_an_edit_keeping_only_the_disagreeing_allele_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, alts: str
) -> None:
    spec = _insertion_spec(tmp_path, alts)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    _strict_round_trip(spec, tmp_path)
    _insertion_spec(tmp_path, "A")
    stale = compile_module(spec, tmp_path / "stale", strict=True)
    assert not stale.success and "rsid_coordinate_disagrees" in stale.errors_summary
    assert _resolution(spec)[0]["judged_coordinate"] == authored_coordinate_key(*OLD[:3], alts=OLD[3])


def test_shared_legacy_verdict_and_rederive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _shared_insertion(tmp_path, "", f"{OLD[3]},A")
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    (row,) = _resolution(spec)
    row["judged_coordinate"] = authored_coordinate_key(*OLD[:3])
    with (spec / "resolution.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    _strict_round_trip(spec, tmp_path / "legacy")
    _enrich(spec, tmp_path / "refresh", monkeypatch, offline=True, rederive=True)
    assert _resolution(spec)[0]["judged_coordinate"] == authored_coordinate_key(*OLD[:3], alts=OLD[3])
    _strict_round_trip(spec, tmp_path / "fresh")


@pytest.mark.parametrize("table", [name for name in MODULE_LOCUS_TABLES if name != VARIANTS_CSV])
def test_shared_positional_verdict(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, table: str) -> None:
    chrom, start, ref, alt = OLD
    spec = _insertion_spec(tmp_path, f"{alt},A")
    fields = {
        "haplotypes.csv": {"haplotype_name": "*3", "allele": alt},
        "haplotype_open_positions.csv": {"haplotype_name": "*3", "allowed": "A,G"},
        "pharm_variants.csv": {"drug": "mercaptopurine", "conclusion": "NUDT15 insertion"},
        "model_terms.csv": {"model": "dosage", "effect_allele": alt, "coefficient": "1", "alts": alt},
        "heteroplasmy.csv": {
            "reference_sequence": "NC_012920.1",
            "measure_min": "0",
            "measure_max": "1",
            "conclusion": "NUDT15 insertion",
        },
    }[table]
    if table == "model_terms.csv":
        (spec / "meta.csv").write_text("members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n")
    cells = {"rsid": RSID, "chrom": chrom, "start": str(start), "ref": ref, "gene": "NUDT15", **fields}
    with (spec / table).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(cells))
        writer.writeheader()
        writer.writerow(cells)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    _strict_round_trip(spec, tmp_path)
    frame = pl.read_parquet(tmp_path / "first" / Path(table).with_suffix(".parquet"))
    assert (frame["chrom"].item(), frame["start"].item(), frame["ref"].item()) == OLD[:3]
    assert frame["alts"].item() == fields.get("alts")


@pytest.mark.parametrize("missing", ["chrom", "ref"])
def test_shared_haplotype_completes_only_the_contig(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    chrom, start, ref, alt = OLD
    spec = _insertion_spec(tmp_path, alt)
    (spec / "haplotypes.csv").write_text(
        "haplotype_name,rsid,chrom,start,ref,allele,gene\n"
        f"*3,{RSID},{'' if missing == 'chrom' else chrom},{start},{'' if missing == 'ref' else ref},{alt},NUDT15\n",
        encoding="utf-8",
    )
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    _strict_round_trip(spec, tmp_path)
    frame = pl.read_parquet(tmp_path / "first" / "haplotypes.parquet")
    assert (frame["chrom"].item(), frame["start"].item()) == (chrom, start)
    assert frame["ref"].item() == (None if missing == "ref" else ref)
    assert frame["alts"].item() is None


# RM808: include the positional models whose ALTs are compiler-filled as controls.
_ALT_TABLES = {
    name: "alts" in authored_field_names(model)
    for name, _, model in TABLE_KINDS
    if name in MODULE_LOCUS_TABLES and "alts" in model.model_fields
}


@pytest.mark.parametrize("variant_alts", ["", OLD[3]], ids=["bare", "stated"])
@pytest.mark.parametrize(
    ("table", "spelling", "positioned"),
    [pytest.param(None, NEW, False, id="variant-only")]
    + [
        pytest.param(table, spelling, positioned, id=f"{table}-{case}")
        for table in _ALT_TABLES
        for case, spelling, positioned in (
            ("positionless", NEW, False),
            ("positionless-old", OLD, False),
            ("table", NEW, True),
            ("respelled", OLD, True),
        )
    ],
)
def test_respelled_variant_beside_alt_claim(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    variant_alts: str,
    table: str | None,
    spelling: tuple[str, int, str, str],
    positioned: bool,
) -> None:
    """A sibling with nothing to judge must leave the variant's own coordinate to be judged."""
    chrom, start, ref, alt = OLD
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n")
    (spec / VARIANTS_CSV).write_text(
        "rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n"
        f"{RSID},{chrom},{start},{ref},{variant_alts},{ref}/{alt},risk,NUDT15 insertion,NUDT15\n"
    )
    (spec / "studies.csv").write_text(f"rsid,pmid\n{RSID},30447069\n")
    bound = variant_alts
    if table is not None:
        contig, pos, base, allele = spelling
        cells = {"rsid": RSID, "gene": "NUDT15", "ref": base}
        if positioned:
            cells.update(chrom=contig, start=str(pos))
        if _ALT_TABLES[table]:
            cells["alts"] = allele
            if positioned and spelling == OLD:
                bound = allele
        cells.update(
            {
                "model_terms.csv": {"model": "dosage", "effect_allele": allele, "coefficient": "1"},
                "heteroplasmy.csv": {
                    "reference_sequence": "NC_012920.1",
                    "measure_min": "0",
                    "measure_max": "1",
                    "conclusion": "NUDT15 insertion",
                },
                "haplotypes.csv": {"haplotype_name": "*3", "allele": allele},
                "haplotype_open_positions.csv": {"haplotype_name": "*3", "allowed": "A,G"},
                "pharm_variants.csv": {"drug": "mercaptopurine", "conclusion": "NUDT15 insertion"},
            }[table]
        )
        if table == "model_terms.csv":
            (spec / "meta.csv").write_text(
                "members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n"
            )
        with (spec / table).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(cells))
            writer.writeheader()
            writer.writerow(cells)

    for rederive in (False, True):
        root = tmp_path / ("refresh" if rederive else "initial")
        _enrich(spec, root, monkeypatch, offline=True, rederive=rederive)
        result = compile_module(spec, root / "compiled", strict=True)
        assert result.success, result.errors
        (row,) = _resolution(spec)
        assert (row["authored_event"], row["judged_coordinate"]) == (
            "same_event",
            authored_coordinate_key(*OLD[:3], alts=bound),
        )


# RM808, second pass. The reviewer's NUDT15 matrix includes malformed rows and
# pairs that neither release can compile. Keep them as controls in both row orders.
_SUBJECTS = {
    "blank": (*OLD[:3], ""),
    "bare_start": (*OLD[:2], "", ""),
    "stated": OLD,
    "pos_less": ("", "", "", ""),
}
_CLAIMS = {
    "none": None,
    "nopos": ("", "", *NEW[2:]),
    "table": NEW,
    "old": OLD,
    "padded": (*NEW[:2], NEW[3], NEW[3] + OLD[2]),
    "old_wrongalt": (*OLD[:3], "GA"),
    "old_2g": (*OLD[:3], "GGG"),
    "far": (OLD[0], OLD[1] + 40, *OLD[2:]),
    "old_list": (*OLD[:3], f"GA,{OLD[3]}"),
}


def _claim_spec(root: Path, kind: str, subject: str, claim: str) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n")
    (spec / "studies.csv").write_text(f"rsid,pmid\n{RSID},30447069\n")
    genotype = f"{OLD[2]}/{OLD[3]}"
    rows = [(RSID, *_SUBJECTS[subject], genotype, "risk", "x", "NUDT15")]
    other = _CLAIMS[claim]
    if other is not None:
        alt = other[3].split(",")[-1]
        if kind == "term":
            (spec / "meta.csv").write_text(
                "members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n"
            )
            with (spec / "model_terms.csv").open("w", newline="", encoding="utf-8") as stream:
                stream.write("model,rsid,chrom,start,ref,alts,effect_allele,coefficient,gene\n")
                csv.writer(stream).writerow(("dosage", RSID, *other, alt, 1, "NUDT15"))
        else:
            # The probe gives the single agreeing ALT a distinct homozygote.
            # Its comma-list control repeats the subject's genotype (a duplicate).
            call = f"{alt}/{alt}" if other == OLD else f"{other[2]}/{alt}"
            rows.append((RSID, *other, call, "risk", "y", "NUDT15"))
            if kind == "var_before":
                rows.reverse()
    with (spec / VARIANTS_CSV).open("w", newline="", encoding="utf-8") as stream:
        stream.write("rsid,chrom,start,ref,alts,genotype,state,conclusion,gene\n")
        csv.writer(stream).writerows(rows)
    return spec


@pytest.mark.parametrize("claim", _CLAIMS)
@pytest.mark.parametrize("subject", _SUBJECTS)
@pytest.mark.parametrize("kind", ["term", "var_after", "var_before"])
def test_respelled_claim_matrix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, subject: str, claim: str
) -> None:
    spec = _claim_spec(tmp_path, kind, subject, claim)
    # As in the mirror matrix, omit only the unrelated verification.json write.
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.record_verification", Mock(return_value=None))
    if kind != "term" and claim == "nopos":
        for rederive in (False, True):
            with pytest.raises(EnrichmentError, match="ref/alts require chrom and start"):
                _enrich(spec, tmp_path / str(rederive), monkeypatch, offline=True, rederive=rederive)
        return

    # v0.15.3 accepts every term. With two variants the first supplies the
    # lookup constraint, so which pairs pass depends on their authored order.
    wrong_alt = claim in {"old_wrongalt", "old_2g"}
    same_site = claim == "old" or wrong_alt
    first_wrong = kind == "var_before" and wrong_alt
    strict = best = kind == "term" or claim == "none"
    if not strict:
        if subject == "pos_less":
            strict = claim == "table" or (first_wrong and claim == "old_wrongalt")
            best = strict or first_wrong
        elif subject == "bare_start":
            best = same_site
        else:
            best = same_site
            # A first G/GGG supplies a locus that cannot host the blank row's G/GG.
            strict = same_site and not (first_wrong and claim == "old_2g" and subject == "blank")

    # Four intentional differences from v0.15.3 (RM747/RM783). Neither a
    # blank ALT nor a correct GG may vouch for a later variant's GA or GGG.
    refuse_wrong = kind == "var_after" and subject in {"blank", "stated"} and wrong_alt
    if refuse_wrong:
        strict = False

    for rederive in (False, True):
        root = tmp_path / ("refresh" if rederive else "initial")
        _enrich(spec, root, monkeypatch, offline=True, rederive=rederive)
        result = compile_module(spec, root / "strict", strict=True)
        assert result.success == strict, result.errors
        if refuse_wrong:
            assert "rsid_coordinate_disagrees" in result.errors_summary
            guidance = (
                "correct the ALT or the coordinate" if subject == "blank" else "a wrong ALT stays refused"
            )
            assert any(
                f"{RSID} authored as" in str(e) and "reference disagreement" in str(e) and guidance in str(e)
                for e in result.errors
            ), result.errors
        if rederive:
            continue
        for mode, expected in (("strict", strict), ("best", best)):
            first = result if mode == "strict" else compile_module(spec, root / mode, strict=False)
            assert first.success == expected, first.errors
            if first.success:
                back = reverse_module(root / mode, root / f"{mode}-back")
                second = compile_module(back, root / f"{mode}-again", strict=mode == "strict")
                assert second.success, second.errors
                assert second.manifest.artifact.digest == first.manifest.artifact.digest
                assert second.manifest.content_signature == first.manifest.content_signature


@pytest.mark.parametrize("wrong", ["GA", "GGG", "G" + "ACGT" * 20])
def test_wrong_alt_beside_a_term_at_another_coordinate_is_told_to_be_corrected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wrong: str
) -> None:
    """A blank row, a second row stating a wrong ALT, and a term agreeing at the padded spelling.

    The cell holds the term's verdict, so no recorded verdict applies to the wrong row and the compiler
    cannot tell "never judged" from "judged a different event". 0.15.3 compiled this on the first row's
    verdict; 0.16 refuses it (RM747, RM783), and re-deriving cannot clear it, so the refusal says what
    can (the reviewer's last pass on RM808).
    """
    spec = _claim_spec(tmp_path, "term", "blank", "padded")
    with (spec / VARIANTS_CSV).open("a", newline="", encoding="utf-8") as stream:
        csv.writer(stream).writerow((RSID, *OLD[:3], wrong, f"{OLD[2]}/{wrong}", "risk", "y", "NUDT15"))
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.record_verification", Mock(return_value=None))
    for rederive in (False, True):
        root = tmp_path / ("refresh" if rederive else "initial")
        _enrich(spec, root, monkeypatch, offline=True, rederive=rederive)
        result = compile_module(spec, root / "strict", strict=True)
        assert not result.success
        assert "rsid_coordinate_disagrees" in result.errors_summary
        assert any(
            "No recorded verdict applies to this spelling" in str(e)
            and "still here after re-deriving" in str(e)
            and "correct the ALT or the coordinate" in str(e)
            for e in result.errors
        ), result.errors
    # Following the advice clears it: the table's own ALT, re-derived.
    text = (
        (spec / VARIANTS_CSV)
        .read_text()
        .replace(f",{wrong},{OLD[2]}/{wrong},", f",{OLD[3]},{OLD[3]}/{OLD[3]},")
    )
    (spec / VARIANTS_CSV).write_text(text)
    _enrich(spec, tmp_path / "corrected", monkeypatch, offline=True, rederive=True)
    fixed = compile_module(spec, tmp_path / "corrected" / "strict", strict=True)
    assert fixed.success, fixed.errors


@pytest.mark.parametrize("variant", [True, False])
def test_term_alts_are_judged_without_changing_the_locus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, variant: bool
) -> None:
    chrom, start, ref, alt = OLD
    if variant:
        spec = _insertion_spec(tmp_path, alt)
    else:
        spec = tmp_path / "spec"
        spec.mkdir()
        (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n")
    (spec / "meta.csv").write_text("members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n")
    (spec / "model_terms.csv").write_text(
        "model,rsid,start,ref,alts,effect_allele,coefficient,gene\n"
        f'dosage,{RSID},{start},{ref},"{alt},A",{alt},1,NUDT15\n',
        encoding="utf-8",
    )
    (subject,) = collect_subjects(spec, [])
    assert (subject.constraint, subject.alts) == (alt, None)
    _enrich(spec, tmp_path, monkeypatch, offline=True)
    (row,) = _resolution(spec)
    assert (row["chrom"], int(row["start"]), row["ref"], row["alts"]) == NEW
    result = compile_module(spec, tmp_path / "compiled", strict=True)
    assert result.success, result.errors
    term = pl.read_parquet(tmp_path / "compiled" / "model_terms.parquet")
    assert term["chrom"].item() == chrom, result.warnings
    assert (term["start"].item(), term["ref"].item(), term["alts"].item()) == (start, ref, f"{alt},A")
    assert row["judged_coordinate"] == authored_coordinate_key(
        chrom if variant else None, start, ref, alts=alt
    )
    _strict_round_trip(spec, tmp_path)


def test_term_alone_can_supply_the_symbolic_claim(tmp_path: Path) -> None:
    rsid, chrom, start, ref, alt = _MSH2
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML + "genome_build: GRCh38\nspecies: 9606\n")
    (spec / "meta.csv").write_text("members,phenotype,link\nmodel_terms[model=dosage],Dosage,identity\n")
    (spec / "model_terms.csv").write_text(
        "model,rsid,start,ref,alts,effect_allele,coefficient,gene\n"
        f"dosage,{rsid},{start},{ref},{alt},{ref},1,MSH2\n",
        encoding="utf-8",
    )
    data = tmp_path / "ensembl" / "data"
    data.mkdir(parents=True)
    pl.DataFrame([{"id": rsid, "chrom": chrom, "start": start, "ref": _MSH2_REF, "alt": ref}]).write_parquet(
        data / "variants.parquet"
    )
    enrich(spec, offline=True, ensembl_cache=data.parent)
    (row,) = _resolution(spec)
    assert (row["chrom"], int(row["start"]), row["ref"], row["alts"]) == (chrom, start, _MSH2_REF, ref)
    result = compile_module(spec, tmp_path / "compiled", strict=True)
    assert result.success, result.errors
    term = pl.read_parquet(tmp_path / "compiled" / "model_terms.parquet")
    assert term["chrom"].item() == chrom, result.warnings
    assert row["judged_coordinate"] == authored_coordinate_key(None, start, ref, alts=alt)
    _strict_round_trip(spec, tmp_path)


@pytest.mark.parametrize("reverse", [False, True])
def test_two_agreeing_insertions_bind_in_sorted_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reverse: bool
) -> None:
    # Offer both lengths from the insertion edit test at once. Each row supplies one
    # witness and one substitution that must stay out of the record.
    chrom, start, ref, alt = NEW
    lengths = (alt, alt + "G")
    data = tmp_path / "ensembl" / "data"
    data.mkdir(parents=True)
    pl.DataFrame(
        [{"id": RSID, "chrom": chrom, "start": start, "ref": ref, "alt": a} for a in lengths]
    ).with_row_index("row_idx").write_parquet(data / "variants.parquet")
    short, long = OLD[3], OLD[3] + "G"
    lists = (f"{short},A", f"{long},C")
    spec = _shared_insertion(tmp_path, *(lists[::-1] if reverse else lists))
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", RecordedSequences)
    enrich(spec, offline=True, ensembl_cache=data.parent)
    (row,) = _resolution(spec)
    assert row["judged_coordinate"] == authored_coordinate_key(*OLD[:3], alts=f"{short},{long}")
    _strict_round_trip(spec, tmp_path)


@pytest.mark.parametrize("rederive", [False, True])
def test_rm816_blank_alt_names_the_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rederive: bool
) -> None:
    spec = _claim_spec(tmp_path, "var_after", "blank", "old_wrongalt")
    _enrich(spec, tmp_path / "initial", monkeypatch, offline=True)
    if rederive:
        _enrich(spec, tmp_path / "refresh", monkeypatch, offline=True, rederive=True)
    (row,) = _resolution(spec)
    assert row["authored_event"] == "different_event"
    wrong = row["judged_coordinate"].split(":", 3)[3]
    result = compile_module(spec, tmp_path / "strict", strict=True)
    assert not result.success
    assert any(f"the sibling row stating ALT {wrong} at this coordinate" in e for e in result.errors), (
        result.errors
    )
    assert any(f"The stated ALT {wrong} was judged a different event" in e for e in result.errors)
    best = compile_module(spec, tmp_path / "best")
    assert best.success and not any("sibling row" in w for w in best.warnings)


@pytest.mark.parametrize("recorded", [False, True])
def test_rm816_no_verdict_before_refresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recorded: bool
) -> None:
    spec = _claim_spec(tmp_path, "var_after", "blank", "old_wrongalt")
    _enrich(spec, tmp_path / "initial", monkeypatch, offline=True, recorded=recorded)
    (row,) = _resolution(spec)
    row.update(authored_event="", judged_coordinate="")
    with (spec / "resolution.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    old = compile_module(spec, tmp_path / "old", strict=True)
    assert not old.success and "rsid_coordinate_disagrees" in old.errors_summary
    _enrich(spec, tmp_path / "refresh", monkeypatch, offline=True, recorded=recorded, rederive=True)
    again = compile_module(spec, tmp_path / "again", strict=True)
    assert not again.success, again.errors
    (refreshed,) = _resolution(spec)
    assert refreshed["authored_event"] == ("different_event" if recorded else "undecided")
    expected = "the sibling row stating ALT" if recorded else "re-derive online"
    assert any(expected in e for e in again.errors)
    assert all("With no verdict recorded" not in e for e in again.errors)
    assert any(
        "enrich --rederive" in e
        and "if the reference can judge" in e
        and "still here after re-deriving" in e
        and "correct the ALT or the coordinate" in e
        for e in old.errors
    ), old.errors
