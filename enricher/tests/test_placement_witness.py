"""RM267: a placement two loaded authorities give for one rsID is compared, and a disagreement withholds.

S117's case is `rs8176719` (ABO O1): the Ensembl snapshot places it at `9:133257520 G>GC`, dbSNP and
Ensembl REST at `9:133257521 T>TC`. Neither real witness holds it today (ClinVar's 2026-06-27 VCF has no
record there, and ClinVar-GKM lacks it), so the fixture's ClinVar snapshot carries the REST spelling to
exercise the withhold. GRCh38 reads `GGGG T ACC` at 517–524, so the two spellings are two haplotypes, not
one event respelled; they mint two VRS ids. `rs72613567` and `rs77944059` are the respelling class
(RM270): Ensembl anchors each a few bases right of ClinVar's left-aligned spelling, and both spellings
mint one id. An rsID only Ensembl knows has one witness, and is counted rather than read as agreement.

**The reference windows are real GRCh38 bases**, read by hand on 2026-11-04 from Ensembl REST
(`/sequence/region/human/<region>:1?coord_system_version=GRCh38`); chr4's was read from UCSC's
`api.genome.ucsc.edu/getData/sequence?genome=hg38` the same day while Ensembl answered 503, and the two
agreed when Ensembl came back. They are served to the run's own `SequenceProxy` and `VrsMinter` through a
data proxy holding only those bases, so every id below is minted by `ga4gh.vrs` for real, offline. The
first test proves the windows: the two RM270 alleles mint the ids RM270 and ClinVar-GKM recorded.
"""

import csv
import gzip
import hashlib
import json
from datetime import UTC, datetime, tzinfo
from importlib.metadata import version
from pathlib import Path

import httpx
import polars as pl
import pytest
from ga4gh.vrs.dataproxy import _DataProxy
from just_dna_compiler.compiler import compile_module, load_csv_rows
from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.clinvar_gkm import ALLELE_FILE, VARIATION_FILE, WITNESS_PARQUET, parse_manifest
from just_dna_enricher.clinvar_gkm_build import build_snapshot
from just_dna_enricher.enrich import EnrichmentError, enrich
from just_dna_enricher.enrich.orchestration import _filled_pieces, _RecordedEutils
from just_dna_enricher.enrich.releases import table_releases as orchestration_table_releases
from just_dna_enricher.enrich.resolution_csv import _write_resolution_csv
from just_dna_enricher.ensembl import EnsemblResolver
from just_dna_enricher.eutils import EutilsClient, EutilsSettings
from just_dna_enricher.events import Allele, no_mint, same_event
from just_dna_enricher.licensing import sources_path
from just_dna_enricher.lookup import LookupClients
from just_dna_enricher.net import PacingGate
from just_dna_enricher.placement import PlacementCheck, _dbsnp_placements, compare_placements, locus_key
from just_dna_enricher.sequences import ResolvedLocus, SequenceProxy, normalize_locus, spelling_verdict
from just_dna_enricher.verification import ran
from just_dna_enricher.vrs import VrsMinter
from just_dna_format.integrity import resolution_signature
from just_dna_format.layout import VERIFICATION_JSON
from just_dna_format.resolution import ResolutionRow
from just_dna_format.snapshot import SnapshotRelease, write_release
from just_dna_format.sources import SourceRow
from just_dna_format.verification import attest, read_verification
from just_dna_format.vrs import refget_accession

SLICE = Path(__file__).resolve().parents[2] / "assets" / "clinvar_gkm_slice"
CONSUMER_JOIN = Path(__file__).resolve().parents[2] / "assets" / "consumer_join"

#: `chrom -> (first 1-based position, bases)`; see the module docstring for where each was read.
WINDOWS: dict[str, tuple[int, str]] = {
    "9": (
        133257400,
        "CTGACTTACTTCTTGATGGCAAACACAGTTAACCCAATGGTGGTGTTCTGGAGCCTGAACTGCTCGTTGAGGATGTCGATGTTGAATGTGCC"
        "CTCCCAGACAATGGGAGCCAGCCAAGGGGTACCACGAGGACATCCTTCCTACTGCACATGGAGAGAGGCGTGCGGTCACATGGAGCTGGCAGGG"
        "TGCCACCCACATGCGCCTCTGGCACACGGCCGCCCCCACCTGGAAACTCCACTCA",
    ),
    "4": (
        87310100,
        "GGTTGCAGTGAGCCAAGATCATGCCACTGCAACCACCGCAATCCAGCCAGGGTGACAGAGTGAGACTCTGTCTAAAAAAAAAAAAAGCAAAAA"
        "AAAAAGCTCTATTGGTGTTTTAGTATTTGGGTGTTCTGTGCTGTACTTACTTCTGTAGTCTCAGAAAGATATTGATATACGATGGAACAAAAATC"
        "ATTTTCTTATTGGTAAGTATTCCATCTATCAGACTTCTTACGACTTCATCTGTCTCCAATACAGGCCATAATCTGTGATTAAAAAGAGGAAAA",
    ),
    "2": (
        166204400,
        "AGCTTTTTCATTGCATTATAGTATTTCTTCTGTTCTTCTGTCATAAAGATGTCTTGACCTCCAAGGTAAAGAAACAAACAAAAAATAAATGTAG"
        "TTAAAACCAGAATCATTGTCTACATCTTTCTATAGATTACTAAAATAGGTTAAAATGTGTTAATATA",
    ),
}
_BY_ACCESSION = {f"ga4gh:{refget_accession(chrom)}": window for chrom, window in WINDOWS.items()}

#: The ids RM270's probe and ClinVar-GKM record (domain constants).
HSD17B13_ID = "ga4gh:VA.Jml7SNku3QQBCVIj78BGiFvR21bNkos7"
RS77944059_ID = "ga4gh:VA.ks2GTWYOW0aKfGbJ2aeQUOZxOT_xC2ts"

#: Each rsID as the Ensembl snapshot places it, and as ClinVar's VCF does.
ENSEMBL = {
    "rs8176719": ("9", 133257520, "G", "GC"),
    "rs72613567": ("4", 87310241, "A", "AA"),
    "rs77944059": ("2", 166204477, "ACAAA", "A"),
    "rs4988235": ("2", 135851076, "G", "A"),  # LCT; the fixture's ClinVar does not carry it
}
CLINVAR = {
    "rs8176719": ("9", 133257521, "T", "TC"),
    "rs72613567": ("4", 87310240, "T", "TA"),
    "rs77944059": ("2", 166204470, "GAAAC", "G"),
}
GENOTYPES = {"rs8176719": "T/TC", "rs72613567": "T/TA", "rs77944059": "G/GAAAC", "rs4988235": "A/G"}

_YAML = (
    "schema_version: '1.0'\nmodule:\n  name: demo\n  title: Demo\n  description: d\n  report_title: Demo\n"
)


def read(chrom: str, start: int, end: int) -> str | None:
    """1-based inclusive bases from a recording that holds the whole interval."""
    if chrom not in WINDOWS:
        return None
    first, bases = WINDOWS[chrom]
    if start < first or end > first + len(bases) - 1:
        return None
    return bases[start - first : end - first + 1]


class _RecordedBases(_DataProxy):
    """A `ga4gh.vrs` data proxy holding only the recorded windows; any read outside one raises."""

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        first, bases = _BY_ACCESSION[identifier]
        lo, hi = int(start or 0) - (first - 1), int(end or 0) - (first - 1)
        if lo < 0 or hi > len(bases) or hi < lo:
            raise ValueError(f"{identifier}:[{start},{end}) is outside the recorded window")
        return bases[lo:hi]

    def get_metadata(self, identifier: str) -> dict:
        if identifier not in _BY_ACCESSION:
            raise KeyError(identifier)
        return {"length": 10**9, "aliases": [identifier], "alphabet": "ACGT"}


_CHROM_OF = {refget_accession(chrom): chrom for chrom in WINDOWS}


class RecordedSequences(SequenceProxy):
    """The run's own proxy class, reading the recorded windows instead of seqrepo.

    `proxy()` feeds `ga4gh.vrs`; `subsequence` feeds the run's window reads (the hosting settle and
    `_left_align`), bounded here by the flanks in the recordings.
    """

    def proxy(self) -> _DataProxy:
        return _RecordedBases()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        chrom = _CHROM_OF.get(accession)
        return None if chrom is None else read(chrom, start + 1, end)


def _minter() -> VrsMinter:
    return VrsMinter(sequences=RecordedSequences())


def _mint(minter: VrsMinter):
    return lambda chrom, start, ref, alt: minter.mint(chrom, start, ref, alt)[0]


# ── the windows, and the comparison on its own ──────────────────────────────────────────────────


def test_the_recorded_windows_mint_the_ids_ga4gh_and_clinvar_gkm_recorded() -> None:
    minter = _minter()
    assert minter.mint(*ENSEMBL["rs72613567"])[0] == HSD17B13_ID
    assert minter.mint(*CLINVAR["rs72613567"])[0] == HSD17B13_ID
    assert minter.mint(*ENSEMBL["rs77944059"])[0] == RS77944059_ID
    assert minter.mint(*CLINVAR["rs77944059"])[0] == RS77944059_ID
    # And S117's pair is two ids: two events, not one spelled twice.
    first, second = minter.mint(*ENSEMBL["rs8176719"])[0], minter.mint(*CLINVAR["rs8176719"])[0]
    assert first and second and first != second
    # The bases the ROADMAP entry quotes: GGGG T ACC at 517–524.
    assert read("9", 133257517, 133257524) == "GGGGTACC"


@pytest.mark.parametrize(
    ("rsid", "expected"),
    [("rs8176719", False), ("rs72613567", True), ("rs77944059", True)],
)
def test_same_event_by_vrs_id(rsid: str, expected: bool) -> None:
    ours, theirs = Allele(*ENSEMBL[rsid]), Allele(*CLINVAR[rsid])
    assert same_event(ours, theirs, mint=_mint(_minter()), read_window=None) is expected


@pytest.mark.parametrize(
    ("rsid", "expected"),
    [("rs8176719", False), ("rs72613567", True), ("rs77944059", True)],
)
@pytest.mark.usefixtures("recorded_alignment_window")
def test_same_event_by_left_alignment_when_no_id_can_be_minted(rsid: str, expected: bool) -> None:
    """The ladder's fourth rung: no id (an offline minter), and the reference window decides."""
    offline = VrsMinter(offline=True)
    ours, theirs = Allele(*ENSEMBL[rsid]), Allele(*CLINVAR[rsid])
    assert same_event(ours, theirs, mint=_mint(offline), read_window=read) is expected


def test_with_neither_an_id_nor_a_window_a_respelling_is_undecided() -> None:
    offline = VrsMinter(offline=True)
    for rsid in ("rs8176719", "rs72613567"):
        assert (
            same_event(Allele(*ENSEMBL[rsid]), Allele(*CLINVAR[rsid]), mint=_mint(offline), read_window=None)
            is None
        )
    # An identical spelling and a substitution need neither.
    assert same_event(
        Allele("2", 5, "G", "A"), Allele("2", 5, "G", "A"), mint=_mint(offline), read_window=None
    )
    assert (
        same_event(Allele("2", 5, "G", "A"), Allele("2", 6, "G", "A"), mint=_mint(offline), read_window=None)
        is False
    )


def test_a_different_allele_of_the_rsid_is_unplaced_never_a_disagreement() -> None:
    """ClinVar holds the alleles somebody submitted. A substitution beside a different one is not a
    placement claim about it, and neither is a deletion beside an insertion."""
    placed = {"rs1": [{"chrom": "2", "start": 5, "ref": "G", "alts": "A"}]}
    witness = {"clinvar": {"rs1": [{"chrom": "2", "start": 5, "ref": "G", "alts": "T,GC"}]}}
    check = compare_placements(
        placed, {"rs1": "ensembl"}, witness, mint=_mint(VrsMinter(offline=True)), read_window=None
    )
    assert check.disagreements == [] and check.subjects == 0
    assert check.single_witness == ["rs1"]
    assert check.row_columns("rs1", placed["rs1"][0]) == ("clinvar", "unplaced")


def test_missing_ref_and_literal_none_retrieve_different_placement_verdicts() -> None:
    # Neither ref names a nucleotide allele. Exercise the row lookup with distinct verdicts
    # directly, since the allele judge would independently call both unplaced.
    rsid = "rs4988235"
    chrom, start, _, alt = ENSEMBL[rsid]
    missing: ResolvedLocus = {"chrom": chrom, "start": start, "alts": alt}
    literal: ResolvedLocus = {**missing, "ref": "None"}
    check = PlacementCheck()
    check.rows[rsid, locus_key(missing)] = ("clinvar", "unplaced")
    check.rows[rsid, locus_key(literal)] = ("clinvar", "undecided")
    assert check.row_columns(rsid, {**missing, "ref": None}) == ("clinvar", "unplaced")
    assert check.row_columns(rsid, literal) == ("clinvar", "undecided")


def test_missing_position_never_inherits_a_witness_at_vcf_zero() -> None:
    rsid = "rs4988235"
    chrom, _, ref, alt = ENSEMBL[rsid]
    missing: ResolvedLocus = {"chrom": chrom, "start": None, "ref": ref, "alts": alt}
    zero: ResolvedLocus = {**missing, "start": 0}
    check = compare_placements(
        {rsid: [missing, zero]},
        {rsid: "ensembl"},
        {"clinvar": {rsid: [zero]}},
        mint=_mint(VrsMinter(offline=True)),
        read_window=None,
    )
    assert check.row_columns(rsid, missing) == ("clinvar", "unplaced")
    assert check.row_columns(rsid, zero) == ("clinvar", "same_event")


def test_absent_locus_cells_stay_absent_in_the_key() -> None:
    assert locus_key({"chrom": None, "start": None}) == (None, None, None, None)
    literal: ResolvedLocus = {"chrom": "None", "start": 0, "ref": None, "alts": "None"}
    assert locus_key(literal) == ("None", 0, None, "NONE")


@pytest.mark.parametrize("alias_first", [True, False])
def test_withholding_follows_the_normalized_locus_without_rewriting_it(alias_first: bool) -> None:
    rsid = "rs8176719"
    chrom, start, ref, alt = ENSEMBL[rsid]
    locus: ResolvedLocus = {"chrom": chrom, "start": start, "ref": ref, "alts": alt}
    alias: ResolvedLocus = {**locus, "chrom": f"chr{chrom}", "ref": ref.lower(), "alts": alt.lower()}
    original = alias.copy()
    wc, ws, wr, wa = CLINVAR[rsid]
    witness: ResolvedLocus = {"chrom": wc, "start": ws, "ref": wr, "alts": wa}
    check = compare_placements(
        {rsid: [alias, locus] if alias_first else [locus, alias]},
        {rsid: "ensembl"},
        {"clinvar": {rsid: [witness]}},
        mint=_mint(_minter()),
        read_window=read,
    )
    assert not check.keeps(rsid, alias)
    assert not check.keeps(rsid, locus)
    assert check.withheld == [rsid]
    assert alias == original


def test_a_clinvar_fill_has_no_independent_witness_here() -> None:
    """ClinVar-GKM is ClinVar's own release, so it cannot witness what the ClinVar link filled."""
    loci = [dict(zip(("chrom", "start", "ref", "alts"), CLINVAR["rs72613567"], strict=True))]
    witness = {"clinvar": {"rs72613567": loci}, "clinvar_gkm": {"rs72613567": loci}}
    check = compare_placements(
        {"rs72613567": loci}, {"rs72613567": "clinvar"}, witness, mint=_mint(_minter()), read_window=read
    )
    assert check.subjects == 0 and check.single_witness == ["rs72613567"]
    assert check.row_columns("rs72613567", loci[0]) == (None, None)


# ── through `enrich` ────────────────────────────────────────────────────────────────────────────


def _locus(spelling: tuple[str, int, str, str]) -> dict[str, object]:
    return dict(zip(("chrom", "start", "ref", "alt"), spelling, strict=True))


def _ensembl_snapshot(root: Path) -> Path:
    data = root / "ensembl" / "data"
    data.mkdir(parents=True, exist_ok=True)
    rows = [{"id": rsid, **_locus(s)} for rsid, s in ENSEMBL.items()]
    pl.DataFrame(rows).write_parquet(data / "variants.parquet")
    return root / "ensembl"


def _clinvar_snapshot(root: Path, alleles: dict[str, tuple[str, int, str, str]] = CLINVAR) -> Path:
    data = root / "clinvar" / "data"
    data.mkdir(parents=True, exist_ok=True)
    pl.DataFrame([{"rsid": rsid, **_locus(s)} for rsid, s in alleles.items()]).write_parquet(
        data / "c.parquet"
    )
    return root / "clinvar"


def _gkm_snapshot(root: Path) -> Path:
    """The RM305 slice, built through the lane's own builder against its own manifest."""
    raw = json.loads((SLICE / "manifest.json").read_text(encoding="utf-8"))
    for entry in raw["files"]:
        path = {ALLELE_FILE: SLICE / ALLELE_FILE, VARIATION_FILE: SLICE / VARIATION_FILE}.get(entry["name"])
        if path is not None:
            entry["size"] = path.stat().st_size
            entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    out = root / "clinvar_gkm"
    build_snapshot(SLICE / ALLELE_FILE, SLICE / VARIATION_FILE, out, manifest=parse_manifest(json.dumps(raw)))
    return out


def _spec(root: Path, rows: dict[str, str] = GENOTYPES, *, pairs: dict[str, tuple] | None = None) -> Path:
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    lines = ["rsid,chrom,start,ref,alts,genotype,state,conclusion"]
    for rsid, genotype in rows.items():
        chrom, start, ref, alt = (pairs or {}).get(rsid, ("", "", "", ""))
        lines.append(f"{rsid},{chrom},{start},{ref},{alt},{genotype},risk,c")
    (spec / "variants.csv").write_text("\n".join(lines) + "\n")
    (spec / "studies.csv").write_text("rsid,pmid\n" + "".join(f"{r},9545397\n" for r in rows))
    return spec


class _NoLiveEnsembl:
    """Every rsID here is in the snapshot, so a live-link request is a defect in the test's arrangement,
    and so is a REST witness request unless the test says REST is unreachable (`rest_unreachable`); then
    the witness gets the could-not-ask answer and `asked` records what it tried."""

    def __init__(self, *, rest_unreachable: bool = False) -> None:
        self.rest_unreachable = rest_unreachable
        self.asked: list[str] = []

    def resolve_rsid(self, rsid: str):
        raise AssertionError(f"live Ensembl asked about {rsid}")

    def resolve_rsid_rest(self, rsid: str):
        if not self.rest_unreachable:
            raise AssertionError(f"the REST witness asked about {rsid}")
        self.asked.append(rsid)
        return None, None

    def close(self) -> None:
        return None


def _enrich(spec: Path, root: Path, monkeypatch: pytest.MonkeyPatch, **kwargs):
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", RecordedSequences)
    options = {
        "ensembl_cache": _ensembl_snapshot(root),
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


def _record(spec: Path) -> dict:
    doc = json.loads((spec / VERIFICATION_JSON).read_text(encoding="utf-8"))
    return {r["check"]: r for r in doc["records"]}["placement_agreement"]


@pytest.mark.usefixtures("recorded_alignment_window")
def test_s117_is_withheld_and_both_respellings_are_written_with_their_witness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path)
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        clinvar_cache=_clinvar_snapshot(tmp_path),
        clinvar_gkm_cache=_gkm_snapshot(tmp_path),
    )
    rows = {r.rsid: r for r in result.rows}
    # rs8176719: two events, so no row at all, and the finding names both placements.
    assert "rs8176719" not in rows and "rs8176719" in result.unresolved
    assert result.placement is not None and result.placement.withheld == ["rs8176719"]
    (finding,) = result.placement.disagreements
    assert finding.placed == ("9:133257520 G>GC",) and finding.witness_placed == ("9:133257521 T>TC",)
    assert (finding.authority, finding.witness) == ("ensembl", "clinvar")
    # The respellings: one event, so written — left-aligned since RM270, which is ClinVar's spelling —
    # with the witness recorded on the row.
    for rsid, vrs_id in (("rs72613567", HSD17B13_ID), ("rs77944059", RS77944059_ID)):
        row = rows[rsid]
        assert (row.chrom, row.start, row.ref, row.alts) == CLINVAR[rsid]
        assert row.left_aligned is True
        assert (row.placement_witness, row.placement_verdict) == ("clinvar+clinvar_gkm", "same_event")
        assert row.vrs_id == vrs_id
    # One witness: asked, and holding nothing for it — counted, never agreement.
    assert (rows["rs4988235"].placement_witness, rows["rs4988235"].placement_verdict) == (
        "clinvar+clinvar_gkm",
        "unplaced",
    )
    assert result.placement.single_witness == ["rs4988235"]
    # The record, read back off disk: denominator, finding, abstentions, and the one-witness count.
    record = _record(spec)
    assert (record["subjects"], record["findings"], record["undecided"]) == (3, 1, 0)
    assert (record["checked_source"], record["witness_source"]) == ("reporting_source", "clinvar+clinvar_gkm")
    assert "1 of 4 placed rsID(s) had one witness only" in record["detail"]
    on_disk, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert errors == [] and {r.rsid for r in on_disk} == {"rs72613567", "rs77944059", "rs4988235"}


def test_strict_refuses_the_withheld_rsid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    with pytest.raises(EnrichmentError, match="rs8176719"):
        _enrich(spec, tmp_path, monkeypatch, mode="strict", clinvar_cache=_clinvar_snapshot(tmp_path))
    assert not (spec / "resolution.csv").exists(), "a refused strict run commits nothing"


def test_an_authored_pair_keeps_its_own_coordinate_when_the_reference_placement_is_disputed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs8176719": "T/TC"}, pairs={"rs8176719": CLINVAR["rs8176719"]})
    result = _enrich(spec, tmp_path, monkeypatch, clinvar_cache=_clinvar_snapshot(tmp_path))
    (row,) = result.rows
    assert (row.source, row.chrom, row.start, row.ref, row.alts) == ("authored", *CLINVAR["rs8176719"])
    assert result.placement is not None and result.placement.withheld == ["rs8176719"]


def test_offline_with_no_witness_asks_nobody_and_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path)
    result = _enrich(spec, tmp_path, monkeypatch, offline=True)
    assert {r.rsid for r in result.rows} == set(ENSEMBL)
    assert {(r.placement_witness, r.placement_verdict) for r in result.rows} == {(None, None)}
    record = _record(spec)
    assert record["skipped"] == "no_reference"
    assert "4 of 4 placed rsID(s) had one witness only" in record["detail"]
    # The question names Ensembl REST beside ClinVar, and these placements are Ensembl's: the skip says
    # so rather than reading `independent`.
    assert (record["checked_source"], record.get("independence")) == ("ensembl", None)


def test_offline_with_a_local_clinvar_snapshot_withholds_only_what_needs_no_sequence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """Offline, the sequence service is unreachable: an indel respelling is undecided, not agreed.

    The LCT row is a constructed disagreement — ClinVar's allele moved one base — because a
    substitution has one spelling, so two positions are two placements with no sequence needed.
    """
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", SequenceProxy)
    moved = {**CLINVAR, "rs4988235": ("2", 135851077, "G", "A")}
    spec = _spec(tmp_path)
    result = enrich(
        spec,
        offline=True,
        ensembl_cache=_ensembl_snapshot(tmp_path),
        clinvar_cache=_clinvar_snapshot(tmp_path, moved),
        download=False,
        use_gnomad=False,
        verify_ref=False,
        verify_clinsig=False,
        verify_rsids=False,
        verify_datasets=False,
    )
    rows = {r.rsid: r for r in result.rows}
    assert result.placement is not None and result.placement.withheld == ["rs4988235"]
    assert result.placement.undecided == ["rs72613567", "rs77944059", "rs8176719"]
    for rsid in ("rs72613567", "rs77944059", "rs8176719"):
        assert (rows[rsid].placement_witness, rows[rsid].placement_verdict) == ("clinvar", "undecided")
    record = _record(spec)
    assert (record["subjects"], record["findings"], record["undecided"]) == (4, 1, 3)


def test_rederive_does_not_carry_a_disputed_rows_old_placement_forward(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """The old table holds S117's wrong placement. Re-deriving asked, and the answer is "disputed":
    that is an answer, so the recorded row is not kept as though nothing could be asked."""
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    chrom, start, ref, alt = ENSEMBL["rs8176719"]
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status\n"
        f"rs8176719,rs8176719,{chrom},{start},{ref},{alt},GRCh38,0,cache,resolved\n"
    )
    result = _enrich(spec, tmp_path, monkeypatch, rederive=True, clinvar_cache=_clinvar_snapshot(tmp_path))
    assert result.rows == [] and result.unresolved == ["rs8176719"]


def test_the_two_columns_are_outside_the_fact_signature() -> None:
    bare = ResolutionRow(variant_key="rs1", rsid="rs1", chrom="2", start=5, ref="G", alts="A")
    stamped = ResolutionRow(
        **bare.model_dump(exclude_none=True), placement_witness="clinvar", placement_verdict="same_event"
    )
    assert resolution_signature([bare]) == resolution_signature([stamped])


def test_the_verdict_is_a_closed_vocabulary() -> None:
    for verdict in ("same_event", "undecided", "unplaced"):
        # A verdict names what a witness answered, so it is written beside one (RM366).
        row = ResolutionRow(variant_key="rs1", placement_witness="clinvar", placement_verdict=verdict)
        assert row.placement_verdict == verdict
    with pytest.raises(ValueError, match="placement_verdict"):
        ResolutionRow(variant_key="rs1", placement_witness="clinvar", placement_verdict="agrees")


# ── review regressions ──────────────────────────────────────────────────────────────────────────


def test_one_disputed_locus_withholds_that_locus_only() -> None:
    """A multi-locus rsID keeps the placement both authorities agree on; only the disputed one goes."""
    agreed = {"chrom": "2", "start": 5, "ref": "G", "alts": "A"}
    disputed = dict(zip(("chrom", "start", "ref", "alts"), ENSEMBL["rs8176719"], strict=True))
    witness_disputed = dict(zip(("chrom", "start", "ref", "alts"), CLINVAR["rs8176719"], strict=True))
    check = compare_placements(
        {"rsX": [agreed, disputed]},
        {"rsX": "ensembl"},
        {"clinvar": {"rsX": [agreed, witness_disputed]}},
        mint=_mint(_minter()),
        read_window=read,
    )
    assert check.contested == ["rsX"] and check.withheld == []
    assert check.keeps("rsX", agreed) and not check.keeps("rsX", disputed)
    assert check.row_columns("rsX", agreed) == ("clinvar", "same_event")


def test_a_row_reads_same_event_only_when_every_alt_was_witnessed() -> None:
    """`C>T,G` with ClinVar holding only C>T: the G allele is unconfirmed, so the row is `unplaced`."""
    locus = {"chrom": "2", "start": 5, "ref": "C", "alts": "G,T"}
    check = compare_placements(
        {"rsX": [locus]},
        {"rsX": "ensembl"},
        {"clinvar": {"rsX": [{"chrom": "2", "start": 5, "ref": "C", "alts": "T"}]}},
        mint=_mint(VrsMinter(offline=True)),
        read_window=None,
    )
    assert check.row_columns("rsX", locus) == ("clinvar", "unplaced")
    assert check.subjects == 1 and check.single_witness == []


def test_an_overlay_answer_clears_the_strict_refusal_and_the_witness_terms_are_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs8176719": "T/TC", "rs72613567": "T/TA"})
    header = "table,subject,member,field,operation,value,reason,decided_by,decided_at\n"
    insert = [("chrom", "9"), ("start", "133257521"), ("ref", "T"), ("alts", "TC")]
    rows = [
        f"resolution.csv,rs8176719,0,{f},insert,{v},REST and dbSNP place it at 521,c,2026-11-04\n"
        for f, v in insert
    ]
    # Half a placement answers nothing: the refusal stands.
    (spec / "overrides.csv").write_text(header + rows[0])
    with pytest.raises(EnrichmentError, match="placement disagreement"):
        _enrich(spec, tmp_path, monkeypatch, mode="strict", clinvar_cache=_clinvar_snapshot(tmp_path))
    (spec / "overrides.csv").write_text(header + "".join(rows))
    result = _enrich(spec, tmp_path, monkeypatch, mode="strict", clinvar_cache=_clinvar_snapshot(tmp_path))
    assert result.unresolved == [] and result.placement is not None
    assert result.placement.contested == ["rs8176719"], "still counted: the answer silences, never erases"
    # The licence table under the name this tree writes (`layout`), wherever the module keeps it.
    sources = sources_path(spec, error=EnrichmentError).read_text(encoding="utf-8")
    assert "clinvar,resolution" in sources and "ensembl,resolution" in sources


def test_the_strict_refusal_names_the_disagreement_rather_than_asking_for_a_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    with pytest.raises(EnrichmentError, match="placement disagreement") as raised:
        _enrich(spec, tmp_path, monkeypatch, mode="strict", clinvar_cache=_clinvar_snapshot(tmp_path))
    assert "complete cache" not in str(raised.value)


def test_an_unreadable_clinvar_gkm_snapshot_is_a_missing_witness_not_a_crash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    broken = tmp_path / "gkm" / "data"
    broken.mkdir(parents=True)
    # The lane's own file name, holding a frame the reader cannot map onto a placement.
    pl.DataFrame({"unrelated": [1]}).write_parquet(broken / WITNESS_PARQUET)
    spec = _spec(tmp_path, {"rs72613567": "T/TA"})
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        resolver=_NoLiveEnsembl(rest_unreachable=True),
        clinvar_gkm_cache=tmp_path / "gkm",
    )
    assert result.placement is not None and result.placement.not_checked == "no_reference"


def test_witnesses_holding_nothing_record_a_skip_never_a_zero_of_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs4988235": "A/G"})
    result = _enrich(spec, tmp_path, monkeypatch, clinvar_cache=_clinvar_snapshot(tmp_path))
    assert result.placement is not None and result.placement.subjects == 0
    record = _record(spec)
    assert record["skipped"] == "nothing_to_check" and record.get("subjects") in (None, 0)
    assert "1 of 1 placed rsID(s) had one witness only" in record["detail"]


# ── Ensembl REST, the third witness: online only, for an indel no loaded witness holds ──────────────
#
# The mappings are what `rest.ensembl.org/variation/human/<rsid>?content-type=application/json` answered
# by hand on 2026-11-04 (17:33Z, after a run of 503s and timeouts from 17:26Z): rs8176719 is `-/C` with
# `start = end + 1`, the interbase point RM268 anchors on the base before it; rs77944059 is a two-sided
# `AAACAAACAAA/AAACAAA`, a four-base deletion spelled over its whole repeat. Only the fields the parser
# reads are kept.

REST_MAPPINGS: dict[str, list[dict]] = {
    "rs8176719": [
        {
            "assembly_name": "GRCh38",
            "seq_region_name": "9",
            "start": 133257522,
            "end": 133257521,
            "allele_string": "-/C",
        }
    ],
    "rs77944059": [
        {
            "assembly_name": "GRCh38",
            "seq_region_name": "2",
            "start": 166204471,
            "end": 166204481,
            "allele_string": "AAACAAACAAA/AAACAAA",
        }
    ],
}


class _Rest:
    """The live resolver over recorded REST answers: the real parse, the real RM268 anchor."""

    def __init__(self, status: int = 200) -> None:
        self.requested: list[str] = []
        self.status = status
        #: How many times the run asked REST which data release it answers from (RM373).
        self.release_asked = 0

    def resolver(self) -> EnsemblResolver:
        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.host == "rest.ensembl.org", f"asked {request.url}, not Ensembl REST"
            if request.url.path == "/info/data":
                # What `/info/data` answered by hand on 2026-11-04 (`test_source_release.py`).
                self.release_asked += 1
                return httpx.Response(200, json={"releases": [116]})
            # Ensembl's two shapes (RM401): one rsID by GET, or many by POST, keyed by name. A failing
            # status fails the whole POST, as an outage does; each rsID asked is recorded once a request.
            rsids = (
                json.loads(request.content)["ids"]
                if request.method == "POST"
                else [request.url.path.rsplit("/", 1)[-1]]
            )
            self.requested.extend(rsids)
            if self.status != 200:
                return httpx.Response(self.status, text="No server is available to handle this request.")
            records = {rsid: {"name": rsid, "mappings": REST_MAPPINGS.get(rsid, [])} for rsid in rsids}
            return httpx.Response(200, json=records if request.method == "POST" else records[rsids[0]])

        resolver = EnsemblResolver()
        resolver._client = httpx.Client(transport=httpx.MockTransport(handler))
        resolver._read_base = lambda chrom, pos: read(chrom, pos, pos)
        return resolver


def _without(*rsids: str) -> dict[str, tuple[str, int, str, str]]:
    return {k: v for k, v in CLINVAR.items() if k not in rsids}


# What `esummary db=snp` answered by hand on 2026-11-07 for the two rsIDs no loaded witness holds here:
# dbSNP's own GRCh38 SPDI, 0-based. `rs8176719` is the insertion RM268's anchor turns into
# `9:133257521 T>TC`, ClinVar's spelling; `rs77944059` is the four-base deletion over its whole repeat,
# the same two-sided string REST gave. Only the fields the witness reads are kept.
DBSNP_SPDI: dict[str, str] = {
    "8176719": "NC_000009.12:133257521::C",
    "77944059": "NC_000002.12:166204470:AAACAAACAAA:AAACAAA",
}


class _Dbsnp:
    """NCBI's `esummary db=snp` over recorded records, behind the run's own client (RM398).

    Installed by patching `orchestration._dbsnp_client`, the one place the run builds the client the
    witness and the merge check share. Every request's uids are recorded, in order.
    """

    def __init__(self, status: int = 200) -> None:
        self.requested: list[list[str]] = []
        self.status = status

    def handler(self, request: httpx.Request) -> httpx.Response:
        assert request.url.host == "eutils.ncbi.nlm.nih.gov", f"asked {request.url}, not NCBI"
        ids = request.url.params["id"].split(",")
        self.requested.append(ids)
        if self.status != 200:
            return httpx.Response(self.status, text="Service unavailable")
        result: dict[str, object] = {"uids": ids}
        for uid in ids:
            result[uid] = (
                {"uid": uid, "snp_id": int(uid), "spdi": DBSNP_SPDI[uid]}
                if uid in DBSNP_SPDI
                else {"uid": uid, "error": "cannot get document summary"}
            )
        return httpx.Response(200, json={"result": result})

    def caller_client(self) -> "_CallerEutils":
        """A host's own NCBI client over the same records, for `enrich(clients=…)` (RM404)."""
        built = _CallerEutils(settings=EutilsSettings(email=None), gate=PacingGate(0.0))
        built._client = httpx.Client(transport=httpx.MockTransport(self.handler))
        return built

    def install(self, monkeypatch: pytest.MonkeyPatch) -> "_Dbsnp":
        def client(inner: EutilsClient | None = None) -> _RecordedEutils:
            assert inner is None, "no caller's client was passed, so the run's own wrapper asks"
            built = _RecordedEutils(settings=EutilsSettings(email=None), gate=PacingGate(0.0))
            built._client = httpx.Client(transport=httpx.MockTransport(self.handler))
            return built

        monkeypatch.setattr("just_dna_enricher.enrich.orchestration._dbsnp_client", client)
        return self

    @property
    def uids(self) -> list[str]:
        return [uid for request in self.requested for uid in request]


class _CallerEutils(EutilsClient):
    """A caller's client, counting `close()`: `enrich` must never call it (RM404)."""

    closes: int = 0

    def close(self) -> None:
        self.closes += 1
        super().close()


class _RecordingClock(datetime):
    """The wall clock used by both the tagged recorder and the regression test."""

    @classmethod
    def now(cls, tz: tzinfo | None = None) -> datetime:
        return datetime(2026, 11, 7, 12, tzinfo=UTC).astimezone(tz)


def _rm466_run(root: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, dict[Path, bytes]]:
    """Replay two placements at a fixed UTC time, returning the spec and its original authored bytes."""
    rsids = ("rs8176719", "rs77944059")
    spec = _spec(root, {rsid: GENOTYPES[rsid] for rsid in rsids})
    authored = {path.relative_to(spec): path.read_bytes() for path in spec.iterdir()}
    # licensing.csv's fetched_at, verification.json's produced_at and records[].checked_at.
    # Freeze the clock underneath the formatter so the timestamp spelling is checked too.
    monkeypatch.setattr("just_dna_format.normalize.datetime", _RecordingClock)
    monkeypatch.setattr("just_dna_enricher.sequences.create_dataproxy", lambda uri: _RecordedBases())
    dbsnp = _Dbsnp()
    # offline=True would skip dbSNP and seqrepo. Replay their inputs below the real clients.
    with httpx.Client(transport=httpx.MockTransport(dbsnp.handler)) as ncbi:
        monkeypatch.setattr(EutilsClient, "_http", lambda self: ncbi)
        result = enrich(
            spec,
            ensembl_cache=_ensembl_snapshot(root),
            clinvar_cache=_clinvar_snapshot(root, {"rs77944059": CLINVAR["rs77944059"]}),
            download=False,
            verify_datasets=False,
        )

    (row,) = result.rows
    assert (row.rsid, row.source, row.placement_witness, row.placement_verdict, row.vrs_id) == (
        "rs77944059",
        "cache",
        "clinvar",
        "same_event",
        RS77944059_ID,
    )
    assert result.placement is not None and result.placement.withheld == ["rs8176719"]
    (finding,) = result.placement.disagreements
    assert (finding.authority, finding.witness) == ("ensembl", "dbsnp")
    assert set(dbsnp.uids) == {rsid.removeprefix("rs") for rsid in rsids}
    return spec, authored


def test_enrich_without_new_arguments_writes_v0810_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Compare the complete module tree with the authored inputs and the sidecars written by v0.8.10.

    The goldens came from running this file's _rm466_run in the tagged workspace (65cfa25b),
    with all cache lanes pointed at an absent directory, and copying the three new files verbatim
    (re-recorded there by the lead, 2026-11-26: identical). Clock fields are fixed by the clock;
    the `producer` version, the RM527 correction and RM592's count below are the only substitutions.
    """
    spec, expected = _rm466_run(tmp_path, monkeypatch)
    goldens = SLICE.parent / "enrich_v0_8_10"
    # The one field that must move between releases: `verification.json`'s `producer` names the
    # enricher that wrote it. The recorded release is swapped for the running one, so a version bump
    # is not read as a byte difference. Apart from RM527 and RM592 every other byte still has to be 0.8.10's.
    producer = (b"just-dna-enricher 0.8.10", f"just-dna-enricher {version('just-dna-enricher')}".encode())
    for path in goldens.rglob("*"):
        if path.is_file():
            data = path.read_bytes()
            if path.name == VERIFICATION_JSON:
                # RM527: this fresh run has no clinical claim. Change only the old empty run's
                # skip reason and recompute the signature and nonce it binds, keeping the golden intact.
                doc = read_verification(path)
                [clinical] = [r for r in doc.records if r.check == "clinical_significance"]
                clinical.skipped = "nothing_to_check"
                # RM592: the reference check now records how many located rows stated no base. Derive
                # it from the golden's own resolution table, never from this run's answer.
                with (goldens / "resolution.csv").open(newline="") as stream:
                    located = [r for r in csv.DictReader(stream) if r["chrom"] and r["start"]]
                [reference] = [r for r in doc.records if r.check == "reference_allele"]
                reference.missing_ref_count = sum(not r["ref"] for r in located)
                updated = attest(
                    doc.records,
                    doc.module_hash,
                    producer=doc.producer,
                    produced_at=doc.produced_at,
                    difficulty=doc.difficulty,
                    closure=doc.closure,
                )
                data = (updated.model_dump_json(indent=2) + "\n").encode()
            expected[path.relative_to(goldens)] = data.replace(*producer)
    actual = {path.relative_to(spec): path for path in spec.rglob("*") if path.is_file()}
    assert actual.keys() == expected.keys()
    for name, path in actual.items():
        assert path.read_bytes() == expected[name], name


def test_rm404_a_callers_eutils_serves_the_witness_and_the_merge_check_one_fetch_per_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """S117's case with the NCBI client the host holds: the run wraps it in its own `_RecordedEutils`, so
    the merge check still asks only what the witness did not (RM398), and the host's client stays open."""
    spec = _spec(tmp_path)
    dbsnp = _Dbsnp()
    caller = dbsnp.caller_client()
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        clinvar_cache=_clinvar_snapshot(tmp_path, _without("rs8176719")),
        clinvar_gkm_cache=_gkm_snapshot(tmp_path),
        verify_rsids=True,
        clients=LookupClients(eutils=caller),
    )
    assert dbsnp.requested[0] == ["8176719"]
    assert len(dbsnp.uids) == len(set(dbsnp.uids)) and len(dbsnp.requested) == 2
    assert result.placement is not None and result.placement.withheld == ["rs8176719"]
    assert all(r.rsid_status is not None for r in result.rows)  # the merge check read the records too
    assert caller.closes == 0 and caller._client is not None


class _CountingSequences(RecordedSequences):
    """The recorded windows, counting every read: `proxy()` (the minter, the check's gate) and bases."""

    def __init__(self) -> None:
        super().__init__()
        self.proxy_calls = 0
        self.reads = 0

    def proxy(self) -> _DataProxy:
        self.proxy_calls += 1
        return super().proxy()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        self.reads += 1
        return super().subsequence(accession, start, end)


def test_rm404_a_passed_proxy_is_the_only_sequence_source_the_run_reads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """S157: `verify_ref`, left-alignment (the hosting and placement reads) and the minter all take the
    passed proxy. Any other `SequenceProxy` the run built would reach `create_dataproxy` on its first read,
    and the run's own construction raises here; the rows equal a run on its own recorded proxy."""
    built: list[str] = []
    monkeypatch.setattr("just_dna_enricher.sequences.create_dataproxy", built.append)
    options = {"verify_ref": True, "mint_vrs": True}
    own_root, passed_root = tmp_path / "own", tmp_path / "passed"
    roots = {}
    for root in (own_root, passed_root):
        root.mkdir()
        roots[root] = {
            "clinvar_cache": _clinvar_snapshot(root),
            "clinvar_gkm_cache": _gkm_snapshot(root),
        }
    own = _enrich(_spec(own_root), own_root, monkeypatch, **options, **roots[own_root])

    def no_second_proxy(*_args: object, **_kwargs: object) -> SequenceProxy:
        raise AssertionError("the run built a SequenceProxy of its own beside the passed one")

    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", no_second_proxy)
    passed = _CountingSequences()
    result = enrich(
        _spec(passed_root),
        ensembl_cache=_ensembl_snapshot(passed_root),
        download=False,
        use_gnomad=False,
        verify_clinsig=False,
        verify_rsids=False,
        verify_datasets=False,
        resolver=_NoLiveEnsembl(),
        sequences=passed,
        **options,
        **roots[passed_root],
    )
    assert built == []
    assert passed.proxy_calls > 0 and passed.reads > 0
    drop = {"fetched_at"}
    assert [r.model_dump(exclude=drop) for r in result.rows] == [r.model_dump(exclude=drop) for r in own.rows]
    assert any(r.vrs_id for r in result.rows if r.ref and r.alts and len(r.ref) != len(r.alts))


def test_dbsnp_withholds_s117_when_no_loaded_witness_holds_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """S117's own case, as the real witnesses stand: ClinVar and ClinVar-GKM lack `rs8176719`, dbSNP's
    record has it. The merge check is then served that record and asks nothing twice."""
    spec = _spec(tmp_path)
    dbsnp = _Dbsnp().install(monkeypatch)
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        clinvar_cache=_clinvar_snapshot(tmp_path, _without("rs8176719")),
        clinvar_gkm_cache=_gkm_snapshot(tmp_path),
        verify_rsids=True,
    )
    # The witness reads the one indel nobody loaded holds, first; the merge check asks the rest once.
    assert dbsnp.requested[0] == ["8176719"]
    assert len(dbsnp.uids) == len(set(dbsnp.uids))
    rows = {r.rsid: r for r in result.rows}
    assert "rs8176719" not in rows and "rs8176719" in result.unresolved
    assert result.placement is not None and result.placement.withheld == ["rs8176719"]
    (finding,) = result.placement.disagreements
    assert (finding.authority, finding.witness) == ("ensembl", "dbsnp")
    assert finding.placed == ("9:133257520 G>GC",) and finding.witness_placed == ("9:133257521 T>TC",)
    # The rows dbSNP was not asked about do not name it.
    assert rows["rs72613567"].placement_witness == "clinvar+clinvar_gkm"
    record = _record(spec)
    assert record["findings"] == 1 and record["witness_source"] == "clinvar+clinvar_gkm+dbsnp"
    assert "dbSNP" in record["detail"]


def test_a_dbsnp_agreed_indel_is_written_with_dbsnp_as_its_self_consistent_witness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """No snapshot witness at all: dbSNP is the only second answer, and the snapshot was built from it."""
    spec = _spec(tmp_path, {"rs77944059": "G/GAAAC"})
    dbsnp = _Dbsnp().install(monkeypatch)
    result = _enrich(spec, tmp_path, monkeypatch, verify_rsids=True)
    assert dbsnp.uids == ["77944059"]  # the merge check is served the witness's record
    (row,) = result.rows
    assert (row.placement_witness, row.placement_verdict) == ("dbsnp", "same_event")
    assert row.vrs_id == RS77944059_ID
    assert row.rsid_status == "live"
    # Agreement with its own upstream proves nothing about the placement: still one witness.
    assert result.placement is not None and result.placement.single_witness == ["rs77944059"]
    assert result.placement.self_consistent == ["rs77944059"]
    record = _record(spec)
    assert (record["subjects"], record["findings"]) == (1, 0)
    assert record["witness_source"] == "dbsnp"
    assert "1 of 1 placed rsID(s) had one witness only" in record["detail"]
    assert "compared with dbSNP alone" in record["detail"]
    sources = sources_path(spec, error=EnrichmentError).read_text(encoding="utf-8")
    assert "dbsnp,resolution" in sources


def test_dbsnp_unreachable_is_not_asked_and_counted_never_agreement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    monkeypatch.setattr("time.sleep", lambda _seconds: None)  # tenacity's backoff
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    dbsnp = _Dbsnp(status=503).install(monkeypatch)
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        clinvar_cache=_clinvar_snapshot(tmp_path, _without("rs8176719")),
        verify_rsids=True,
    )
    assert len(dbsnp.requested) > 1, "a 503 is retried before the witness counts as not asked"
    # Nobody contradicted the snapshot, so it is written as before — and the row does not name dbSNP.
    (row,) = result.rows
    assert (row.placement_witness, row.placement_verdict) == ("clinvar", "unplaced")
    assert result.placement is not None and result.placement.not_asked == ["rs8176719"]
    record = _record(spec)
    assert record["skipped"] == "nothing_to_check"
    assert "1 rsID(s) dbSNP could not be asked about" in record["detail"]
    assert "dbSNP could not be reached" in record["detail"]


def test_the_merge_check_switched_off_leaves_dbsnp_not_asked_and_says_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """The witness reads the merge check's record, so with the check off nothing is asked, and the
    record says so rather than counting the indel as one witness for no stated reason."""
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    dbsnp = _Dbsnp().install(monkeypatch)
    result = _enrich(
        spec, tmp_path, monkeypatch, clinvar_cache=_clinvar_snapshot(tmp_path, _without("rs8176719"))
    )
    assert dbsnp.requested == []
    assert result.placement is not None and result.placement.not_asked == ["rs8176719"]
    assert "merge check is switched off" in _record(spec)["detail"]


def test_the_dbsnp_witness_needs_nothing_of_an_injected_resolver(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """Until RM398 the third witness was an optional method of the injected resolver, and a host's
    resolver without it left the witness not asked. dbSNP is read off the run's own merge check, so a
    resolver with `resolve_rsid` alone has both indels compared."""
    spec = _spec(tmp_path, {"rs8176719": "T/TC", "rs77944059": "G/GAAAC"})
    _Dbsnp().install(monkeypatch)
    result = _enrich(
        spec,
        tmp_path,
        monkeypatch,
        clinvar_cache=_clinvar_snapshot(tmp_path, _without("rs8176719", "rs77944059")),
        resolver=_ResolverBeforeTheRestWitness(),
        verify_rsids=True,
    )
    assert result.placement is not None and result.placement.not_asked == []
    assert result.placement.withheld == ["rs8176719"]
    assert {r.rsid: r.placement_witness for r in result.rows} == {"rs77944059": "clinvar+dbsnp"}


class _ResolverBeforeTheRestWitness:
    """An injected resolver with `resolve_rsid` alone: the shape a host hands `enrich` (just-dna-marketplace's
    test fake is exactly this, `resolve_rsid` and `close` only). Every rsID here is in the snapshot, so
    the live link must not ask it either."""

    def resolve_rsid(self, rsid: str):
        raise AssertionError(f"live Ensembl asked about {rsid}")

    def close(self) -> None:
        return None


def test_offline_asks_dbsnp_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    spec = _spec(tmp_path, {"rs8176719": "T/TC"})
    dbsnp = _Dbsnp().install(monkeypatch)
    result = _enrich(spec, tmp_path, monkeypatch, offline=True, verify_rsids=True)
    assert dbsnp.requested == []
    (row,) = result.rows
    assert (row.placement_witness, row.placement_verdict) == (None, None)
    assert result.placement is not None and result.placement.not_asked == []


@pytest.mark.network
def test_live_dbsnp_places_s117_as_clinvar_does() -> None:
    """The live record, unmocked: dbSNP's SPDI anchors on GRCh38's own base to ClinVar's spelling, which
    the snapshot's `9:133257520 G>GC` is not."""
    client = EutilsClient()
    try:
        records = client.esummary("snp", ["8176719"])
    finally:
        client.close()
    loci = _dbsnp_placements(records["8176719"], lambda chrom, pos: read(chrom, pos, pos))
    assert loci == [dict(zip(("chrom", "start", "ref", "alts"), CLINVAR["rs8176719"], strict=True))]


@pytest.mark.network
def test_live_rest_places_s117_as_dbsnp_does() -> None:
    """The live rung, unmocked: REST's `-/C` anchors on GRCh38's own base to ClinVar/dbSNP's spelling,
    which the snapshot's `9:133257520 G>GC` is not."""
    resolver = EnsemblResolver()
    try:
        loci, source = resolver.resolve_rsid("rs8176719")
    finally:
        resolver.close()
    assert source == "ensembl-rest"
    assert loci == [dict(zip(("chrom", "start", "ref", "alts"), CLINVAR["rs8176719"], strict=True))]


# ── RM270: a fill is written left-aligned, an authored coordinate is judged, the id joins both ─────


def _coordinate_spec(root: Path, spellings: dict[str, tuple[str, int, str, str]]) -> Path:
    """Coordinate-authored rows (no rsID): the module's own spelling is its identity."""
    spec = root / "spec"
    spec.mkdir()
    (spec / "module_spec.yaml").write_text(_YAML)
    lines = ["chrom,start,ref,alts,genotype,state,conclusion"]
    for name, (chrom, start, ref, alt) in spellings.items():
        lines.append(f"{chrom},{start},{ref},{alt},{'/'.join(sorted((ref, alt)))},risk,{name}")
    (spec / "variants.csv").write_text("\n".join(lines) + "\n")
    (spec / "studies.csv").write_text(
        "chrom,start,ref,pmid\n" + "".join(f"{c},{p},{r},9545397\n" for c, p, r, _ in spellings.values())
    )
    return spec


def _weights_ids(spec: Path, out: Path) -> dict[tuple, list | None]:
    result = compile_module(spec, out)
    assert result.success, result.errors
    df = pl.read_parquet(out / "weights.parquet")
    return {
        (r["chrom"], r["start"], r["ref"], ",".join(r["alts"])): r["vrs_id"] for r in df.iter_rows(named=True)
    }


@pytest.mark.usefixtures("recorded_alignment_window")
def test_respelling_shows_the_links_alleles_before_key_normalization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    rsid = "rs72613567"
    chrom, start, ref, alt = ENSEMBL[rsid]
    source: ResolvedLocus = {"chrom": chrom, "start": start, "ref": ref.lower(), "alts": alt.lower()}

    class Resolver:
        def resolve_rsid(self, requested: str) -> tuple[list[ResolvedLocus], str]:
            assert requested == rsid
            return [source], "ensembl-rest"

    spec = _spec(tmp_path, {rsid: GENOTYPES[rsid]})
    result = _enrich(spec, tmp_path, monkeypatch, ensembl_cache=None, resolver=Resolver())
    assert result.spelling is not None
    contig, pos, left_ref, left_alt = CLINVAR[rsid]
    assert result.spelling.respelled == [
        f"{rsid} {chrom}:{start} {ref.lower()}>{alt.lower()} → {contig}:{pos} {left_ref}>{left_alt}"
    ]


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_a_filled_respelling_is_written_left_aligned_and_compiles_to_its_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """The Ensembl snapshot gives each rsID a few bases right of the caller's spelling. The fill is
    outside `content_signature`, so the run writes it left-aligned — the spelling ClinVar and a
    caller's normalized VCF use — and the parquet carries the one id both spellings mint."""
    spec = _spec(tmp_path, {"rs72613567": "T/TA", "rs77944059": "G/GAAAC"})
    result = _enrich(spec, tmp_path, monkeypatch, resolver=_NoLiveEnsembl(rest_unreachable=True))
    rows = {r.rsid: r for r in result.rows}
    for rsid in ("rs72613567", "rs77944059"):
        assert (rows[rsid].chrom, rows[rsid].start, rows[rsid].ref, rows[rsid].alts) == CLINVAR[rsid]
        assert rows[rsid].left_aligned is True
    assert result.spelling is not None and len(result.spelling.respelled) == 2
    assert "rs72613567 4:87310241 A>AA → 4:87310240 T>TA" in result.spelling.respelled
    ids = _weights_ids(spec, tmp_path / "out")
    assert ids[(*CLINVAR["rs72613567"][:3], "TA")] == [HSD17B13_ID]
    assert ids[(*CLINVAR["rs77944059"][:3], "G")] == [RS77944059_ID]


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_an_authored_coordinate_is_judged_never_rewritten_and_its_id_joins_both_spellings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """Both spellings of `rs72613567` and `rs77944059` authored as coordinates, and `rs8176719`'s two
    placements. The cells are the rows' identity: each is recorded exactly as authored, the
    right-shifted ones are stamped `left_aligned=false` with the leftmost spelling named, and on the
    parquet each event carries one id whichever way it was spelled while the two events carry two."""
    spellings = {
        "hsd17b13_ensembl": ENSEMBL["rs72613567"],
        "hsd17b13_clinvar": CLINVAR["rs72613567"],
        "rs77944059_ensembl": ENSEMBL["rs77944059"],
        "abo_ensembl": ENSEMBL["rs8176719"],
        "abo_clinvar": CLINVAR["rs8176719"],
    }
    spec = _coordinate_spec(tmp_path, spellings)
    authored = (spec / "variants.csv").read_bytes()
    result = _enrich(spec, tmp_path, monkeypatch)
    rows = {(r.chrom, r.start, r.ref, r.alts): r for r in result.rows}
    assert set(rows) == set(spellings.values()), "every cell recorded as authored"
    aligned = {name: rows[s].left_aligned for name, s in spellings.items()}
    assert aligned == {
        "hsd17b13_ensembl": False,
        "hsd17b13_clinvar": True,
        "rs77944059_ensembl": False,
        "abo_ensembl": True,
        "abo_clinvar": True,
    }
    assert result.spelling is not None
    assert (result.spelling.checked, result.spelling.unknown, result.spelling.respelled) == (5, 0, [])
    assert sorted(result.spelling.findings) == [
        "2:166204477:ACAAA:A: 2:166204477 ACAAA>A → 2:166204470 GAAAC>G",
        "4:87310241:A:AA: 4:87310241 A>AA → 4:87310240 T>TA",
    ]
    assert (spec / "variants.csv").read_bytes() == authored
    ids = _weights_ids(spec, tmp_path / "out")
    assert ids[ENSEMBL["rs72613567"]] == ids[CLINVAR["rs72613567"]] == [HSD17B13_ID]
    assert ids[ENSEMBL["rs77944059"]] == [RS77944059_ID]
    abo = ids[ENSEMBL["rs8176719"]], ids[CLINVAR["rs8176719"]]
    assert abo[0] and abo[1] and abo[0] != abo[1]


def test_rm270_offline_a_fill_keeps_its_links_spelling_and_says_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """No reference read, no verdict: the fill stays as the link gave it, `left_aligned` empty —
    unknown, never `false` — and a substitution is still decided, since it needs no read."""
    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.SequenceProxy", SequenceProxy)
    spec = _spec(tmp_path, {"rs72613567": "T/TA", "rs4988235": "A/G"})
    result = enrich(
        spec,
        offline=True,
        ensembl_cache=_ensembl_snapshot(tmp_path),
        download=False,
        use_gnomad=False,
        verify_ref=False,
        verify_clinsig=False,
        verify_rsids=False,
        verify_datasets=False,
    )
    rows = {r.rsid: r for r in result.rows}
    assert (rows["rs72613567"].start, rows["rs72613567"].left_aligned) == (ENSEMBL["rs72613567"][1], None)
    assert rows["rs4988235"].left_aligned is True
    assert result.spelling is not None and result.spelling.respelled == []


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_a_recorded_fill_is_respelled_only_on_rederive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """`@sidecar-authoritative`: an ordinary run leaves a recorded row alone, `--rederive` re-asks."""
    spec = _spec(tmp_path, {"rs72613567": "T/TA"})
    chrom, start, ref, alt = ENSEMBL["rs72613567"]
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,status\n"
        f"rs72613567,rs72613567,{chrom},{start},{ref},{alt},GRCh38,0,cache,resolved\n"
    )
    (row,) = _enrich(spec, tmp_path, monkeypatch, resolver=_NoLiveEnsembl(rest_unreachable=True)).rows
    assert (row.start, row.left_aligned) == (start, None)
    (row,) = _enrich(
        spec, tmp_path, monkeypatch, resolver=_NoLiveEnsembl(rest_unreachable=True), rederive=True
    ).rows
    assert ((row.chrom, row.start, row.ref, row.alts), row.left_aligned) == (CLINVAR["rs72613567"], True)


def test_rm270_the_verdict_is_outside_the_fact_signature_and_reads_back_tri_state(tmp_path: Path) -> None:
    bare = ResolutionRow(variant_key="rs1", rsid="rs1", chrom="2", start=5, ref="G", alts="A")
    for verdict in (True, False):
        stamped = ResolutionRow(**bare.model_dump(exclude_none=True), left_aligned=verdict)
        assert resolution_signature([bare]) == resolution_signature([stamped])
        path = tmp_path / f"{verdict}.csv"
        _write_resolution_csv([stamped, bare], path)
        back, errors, _ = load_csv_rows(path, ResolutionRow, path.name)
        assert errors == [] and [r.left_aligned for r in back] == [verdict, None]


def _consumer_join_window(chrom: str, start: int, end: int) -> str | None:
    """1-based inclusive GRCh38 bases from the consumer-join fixture's windows (`samtools faidx`)."""
    with gzip.open(CONSUMER_JOIN / "grch38_windows.fa.gz", "rt") as handle:
        records = handle.read().split(">")[1:]
    for record in records:
        header, _, body = record.partition("\n")
        name, span = header.rsplit(":", 1)
        first = int(span.split("-")[0])
        bases = body.replace("\n", "").upper()
        if name == chrom and first <= start <= end <= first + len(bases) - 1:
            return bases[start - first : end - first + 1]
    return None


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_shox_multi_allelic_fill_splits_into_the_two_spellings_a_caller_writes() -> None:
    """Ensembl's `X:634690 AGAG>AG,AGAGAG` is a 2 bp AG deletion and its duplication; ClinVar and a
    caller's `bcftools norm -m -any` write `X:634689 CAG>C` and `X:634689 C>CAG`. Two references, so two
    loci; a site whose ALTs share one leftmost `(start, ref)` stays one locus."""
    shox = {"chrom": "X", "start": 634690, "ref": "AGAG", "alts": "AG,AGAGAG"}
    normalized = normalize_locus(shox, _consumer_join_window)
    assert normalized.aligned is True and normalized.piece_of == (0, 1)
    assert [(lo["start"], lo["ref"], lo["alts"]) for lo in normalized.loci] == [
        (634689, "CAG", "C"),
        (634689, "C", "CAG"),
    ]
    # Offline: nothing decided, nothing respelled — whole or not at all.
    assert normalize_locus(shox, None).loci == [shox] and normalize_locus(shox, None).aligned is None
    # A multi-allelic substitution needs no read and stays one locus.
    snv = {"chrom": "X", "start": 641036, "ref": "C", "alts": "A,T"}
    assert (normalize_locus(snv, None).loci, normalize_locus(snv, None).aligned) == ([snv], True)
    # The authored half: judged per ALT, so the jointly trimmed spelling of the pair reads `false`.
    verdict = spelling_verdict("X", 634689, "CAG", "C,CAGAG", _consumer_join_window)
    assert verdict.verdict is False and verdict.normalized[1] == ("X", 634689, "C", "CAG")


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_a_pairs_recorded_locus_is_judged_and_kept_in_the_links_spelling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """A row authoring both an rsID and a coordinate: the reference's locus is recorded beside the
    authored one for the compiler's spelling comparison (S104), so respelling it would manufacture an
    agreement or a disagreement the sources never stated. It is judged and kept as the link gave it."""
    spec = _spec(tmp_path, {"rs72613567": "T/TA"}, pairs={"rs72613567": ENSEMBL["rs72613567"]})
    result = _enrich(spec, tmp_path, monkeypatch, resolver=_NoLiveEnsembl(rest_unreachable=True))
    (row,) = result.rows
    assert ((row.chrom, row.start, row.ref, row.alts), row.left_aligned) == (ENSEMBL["rs72613567"], False)
    assert result.spelling is not None and result.spelling.respelled == []
    assert result.spelling.findings == ["rs72613567: 4:87310241 A>AA → 4:87310240 T>TA"]


@pytest.mark.parametrize(
    ("genotype", "written"),
    [
        # Spelled in the source locus's own frame: the genotype names the deletion, never the duplication.
        ("AG/AGAG", [("X", 634689, "CAG", "C")]),
        # Naming both ALTs: no one left-aligned locus holds them, so the source is written whole.
        ("AG/AGAGAG", [("X", 634690, "AGAG", "AG,AGAGAG")]),
        # Not in the source's frame, and either reading fits: both pieces, as the source fitted.
        ("C/CAG", [("X", 634689, "CAG", "C"), ("X", 634689, "C", "CAG")]),
    ],
)
@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_a_split_writes_the_piece_the_genotype_is_about(genotype: str, written: list[tuple]) -> None:
    """The source locus passed the hosting filter as one site; after the split each piece must carry the
    alleles the row's genotype names, or a compound het of the two ALTs would lose its only locus."""
    shox = {"chrom": "X", "start": 634690, "ref": "AGAG", "alts": "AG,AGAGAG"}
    pieces = _filled_pieces(genotype, shox, _consumer_join_window)
    assert [(p["chrom"], p["start"], p["ref"], p["alts"]) for p, _ in pieces] == written
    expected = written[0][1] != 634690
    assert {aligned for _, aligned in pieces} == {expected}


@pytest.mark.usefixtures("recorded_alignment_window")
def test_rm270_a_respelling_on_rederive_is_not_reported_as_the_source_moving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """The drift canary compares facts, and a left-aligned fill moves `start`/`ref`/`alts`. With every
    allele's id the same on both sides it is the same event spelled this release's way, named apart."""
    spec = _spec(tmp_path, {"rs72613567": "T/TA", "rs4988235": "A/G"})
    chrom, start, ref, alt = ENSEMBL["rs72613567"]
    (spec / "resolution.csv").write_text(
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,vrs_id,vrs_spec,source,status\n"
        f"rs72613567,rs72613567,{chrom},{start},{ref},{alt},GRCh38,0,{HSD17B13_ID},2.0,cache,resolved\n"
        # A recorded answer the source no longer gives: real drift, and it must still read as drift.
        "rs4988235,rs4988235,2,135851077,G,A,GRCh38,0,,,cache,resolved\n"
    )
    result = _enrich(
        spec, tmp_path, monkeypatch, resolver=_NoLiveEnsembl(rest_unreachable=True), rederive=True
    )
    assert result.rederived is not None
    assert {(d.variant_key, d.respelled) for d in result.rederived} == {
        ("rs72613567", True),
        ("rs4988235", False),
    }


def test_a_reporting_source_record_names_its_reporter_only_once_a_reporter_is_a_witness() -> None:
    """`_reporting_side`'s arms, through the record the model derives `independence` on."""

    def record(reported_by: set[str], witness: str):
        return ran(
            "placement_agreement",
            subjects=1,
            findings=0,
            witness_source=witness,
            undecided=0,
            reported_by=reported_by,
        )

    # No reporter is a witness: the record reads as it did before REST, independent.
    plain = record({"ensembl", "gnomad"}, "clinvar+clinvar_gkm")
    assert (plain.checked_source, plain.independence) == ("reporting_source", "independent")
    # The one reporter is the only witness: Ensembl against Ensembl.
    alone = record({"ensembl"}, "ensembl")
    assert (alone.checked_source, alone.independence) == ("ensembl", "self_consistent")
    # Several reporters, one a witness: which side is which is per row, so the checked side withholds.
    mixed = record({"ensembl", "gnomad"}, "clinvar+ensembl")
    assert (mixed.checked_source, mixed.independence) == (None, None)
    with pytest.raises(ValueError, match="reporting_source"):
        ran("reference_allele", subjects=1, findings=0, reported_by={"ensembl"})


def test_a_placement_with_no_licensed_authority_names_no_reporter() -> None:
    """A link outside the authority map reports nothing a record could name, so it cannot make a run's
    checked side look like two reporters."""
    locus = {"chrom": "2", "start": 5, "ref": "G", "alts": "A"}
    check = compare_placements(
        {"rs1": [locus]},
        {"rs1": None},
        {"clinvar": {"rs1": [locus]}},
        mint=_mint(VrsMinter(offline=True)),
        read_window=None,
    )
    assert check.subjects == 1 and check.reported_by == set() and check.placed_by == set()


def test_a_witness_of_the_placements_own_authority_never_counts_as_independent() -> None:
    """A witness asked about a placement of its own authority (REST about the snapshot's) compares, and
    its agreement leaves the rsID with one witness; a loaded witness holding nothing is still named."""
    locus = {"chrom": "2", "start": 5, "ref": "G", "alts": "A"}
    check = compare_placements(
        {"rs1": [locus]},
        {"rs1": "ensembl"},
        {"ensembl": {"rs1": [locus]}, "clinvar_gkm": {}},
        mint=_mint(VrsMinter(offline=True)),
        read_window=None,
        asked_about={"ensembl": {"rs1"}},
    )
    assert check.single_witness == ["rs1"] and check.self_consistent == ["rs1"]
    assert check.row_columns("rs1", locus) == ("clinvar_gkm+ensembl", "same_event")


# ── RM373: a witness's licence row names the witness's release, and a plain re-run keeps it ────


def test_rm373_the_witness_licence_rows_carry_each_lanes_release_and_a_rerun_keeps_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """A witness has no column of its own, so a carried row speaks through the label recorded before.

    Without that, a second run with nothing to do would carry every row, know no witness release for
    any of them, and withdraw a label that is still true: the licence row would flip on a no-op run.
    """
    clinvar = _clinvar_snapshot(tmp_path)
    write_release(clinvar, SnapshotRelease(dataset="clinvar_20260627"))
    gkm = _gkm_snapshot(tmp_path)
    spec = _spec(tmp_path)

    def datasets() -> dict[str, str | None]:
        rows, errors, _ = load_csv_rows(sources_path(spec, error=EnrichmentError), SourceRow, "sources")
        assert errors == []
        return {r.source: r.dataset for r in rows if r.layer == "resolution"}

    _enrich(spec, tmp_path, monkeypatch, clinvar_cache=clinvar, clinvar_gkm_cache=gkm)
    expected = {
        "clinvar": LANES_BY_NAME["clinvar"].release_label(clinvar),
        "clinvar_gkm": LANES_BY_NAME["clinvar_gkm"].release_label(gkm),
        # The fixture's Ensembl snapshot is the old repo's shape: it states no release.
        "ensembl": None,
    }
    assert expected["clinvar"] == "clinvar_20260627" and expected["clinvar_gkm"]
    assert datasets() == expected
    _enrich(spec, tmp_path, monkeypatch, clinvar_cache=clinvar, clinvar_gkm_cache=gkm)
    assert datasets() == expected


def test_rm373_the_dbsnp_witness_release_is_withheld_never_guessed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """RM398. The `esummary db=snp` record names no dbSNP build, so the witness contributes `None`: its
    licence row is written, for attribution, with its release withheld rather than guessed."""
    captured: dict[str, list[str | None]] = {}

    def spy(*args, **kwargs):
        captured.update(orchestration_table_releases(*args, **kwargs))
        return captured

    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.table_releases", spy)
    snapshot = _ensembl_snapshot(tmp_path)
    spec = _spec(tmp_path, {"rs77944059": "G/GAAAC"})
    _Dbsnp().install(monkeypatch)
    result = _enrich(spec, tmp_path, monkeypatch, ensembl_cache=snapshot, verify_rsids=True)
    (row,) = result.rows
    assert row.placement_witness == "dbsnp" and row.source == "cache"
    assert captured["dbsnp"] == [None]
    assert captured["ensembl"] == [LANES_BY_NAME["ensembl"].release_label(snapshot)]
    rows, errors, _ = load_csv_rows(sources_path(spec, error=EnrichmentError), SourceRow, "sources")
    assert errors == []
    assert {r.source: r.dataset for r in rows if r.layer == "resolution"} == {"dbsnp": None, "ensembl": None}


def test_rm398_a_run_using_rest_as_link_asks_rest_nothing_as_a_witness(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, no_ambient_caches: Path
) -> None:
    """Live REST still answers a link's miss and states its release once; the witness asks dbSNP only."""
    captured: dict[str, list[str | None]] = {}

    def spy(*args, **kwargs):
        captured.update(orchestration_table_releases(*args, **kwargs))
        return captured

    monkeypatch.setattr("just_dna_enricher.enrich.orchestration.table_releases", spy)
    # `rs1` is in no snapshot, so the live link asks REST about it, which holds no mapping for it.
    spec = _spec(tmp_path, {"rs77944059": "G/GAAAC", "rs1": "A/G"})
    rest = _Rest()
    dbsnp = _Dbsnp().install(monkeypatch)
    result = _enrich(spec, tmp_path, monkeypatch, resolver=rest.resolver(), verify_rsids=True)
    assert rest.requested == ["rs1"] and rest.release_asked == 1
    assert dbsnp.requested[0] == ["77944059"]
    witnessed = [r for r in result.rows if r.placement_witness == "dbsnp"]
    assert [r.rsid for r in witnessed] == ["rs77944059"]
    assert captured["dbsnp"] == [None]


# ── a witness holding one ALT of a multi-allelic site (RM448) ───────────────────────────────────

#: GRCh38 bases around S158's four sites, each 1-based and inclusive from the first key, read from Ensembl REST
#: on 2026-11-18. The centre base of each is the site's `ref`.
_S158_WINDOWS = {
    ("16", 1772759): "AGGCGGCTGCAGGGGCGGGGTGCGGACGGGGTGCACGCACCTGCGCCGTGTAGTCGGGCCGCACCCGCGTGAGGCGCCAGT",
    ("5", 34945733): "TGACATTTCGATTTATATTTGCTCTTAGGCTTTCTAAAAAACAGAAGAAAAAGAAACAGAAACCAGCACAGGTATGTTAGA",
    ("7", 157009938): "GCCAGGCCCCCAGCGGCGGCGGCGGCGGCGGCGGCGGCGGCAGCGGCCGCTGCGCCCGGATGCGCGTGGTGGTGGGGCCCC",
    ("7", 150946909): "GGGGGCTGACGGGCAACAGCGGGGATGTGGAAGTGGGGCCAGGCCCCGGGGTGGTCACAGCACTGTAGGCGGGCGGGACCA",
}


def _s158_read(chrom: str, start: int, end: int) -> str | None:
    """1-based inclusive bases from the window holding all of `[start, end]`, as `read`."""
    for (contig, first), bases in _S158_WINDOWS.items():
        if contig == chrom and first <= start <= end <= first + len(bases) - 1:
            return bases[start - first : end - first + 1]
    return None


class _S158Bases(_DataProxy):
    """`_RecordedBases` over S158's windows, several on one contig: a read outside them raises."""

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        for (chrom, first), bases in _S158_WINDOWS.items():
            if f"ga4gh:{refget_accession(chrom)}" != identifier:
                continue
            lo, hi = int(start or 0) - (first - 1), int(end or 0) - (first - 1)
            if 0 <= lo <= hi <= len(bases):
                return bases[lo:hi]
        raise ValueError(f"{identifier}:[{start},{end}) is outside the recorded windows")

    def get_metadata(self, identifier: str) -> dict:
        return {"length": 10**9, "aliases": [identifier], "alphabet": "ACGT"}


class _S158Sequences(SequenceProxy):
    def proxy(self) -> _DataProxy:
        return _S158Bases()

    def subsequence(self, accession: str, start: int, end: int) -> str | None:
        chrom = next((c for c, _ in _S158_WINDOWS if refget_accession(c) == accession), None)
        return None if chrom is None else _s158_read(chrom, start + 1, end)


#: S158's sites as the split snapshot and the ClinVar snapshot place them (`ensembl-variation-2026_07_13-vep116.0`
#: per ALT; `clinvar_2026-11-15`): ClinVar holds one ALT, or two, of the site Ensembl places whole.
_S158_SITES = {
    "rs1452575772": ("7", 150946949, "A", "AC,AT", "AC"),
    "rs1212793496": ("16", 1772799, "C", "CTACA,CTACT", "CTACT"),
    "rs1362830842": ("5", 34945773, "A", "AG,AT", "AG"),
    "rs1175404096": ("7", 157009978, "C", "CGGCGG,CGGCGGA,CGGCGGG,CGGCGGT", "CGGCGG,CGGCGGT"),
}


@pytest.mark.parametrize("rsid", sorted(_S158_SITES))
def test_a_witness_holding_one_alt_of_the_site_agrees_and_is_silent_about_the_others(rsid: str) -> None:
    """Every pair S158 met: the witness's ALT is one of Ensembl's, so nothing is withheld and the row reads `unplaced`.

    Before RM448 the witness's ALT was a counterpart of Ensembl's OTHER one-length insertion, judged a
    different event with the reference read, and the whole locus was withheld, so the rsID got no row.
    """
    chrom, start, ref, alts, theirs = _S158_SITES[rsid]
    placed = {rsid: [{"chrom": chrom, "start": start, "ref": ref, "alts": alts}]}
    witness = {"clinvar": {rsid: [{"chrom": chrom, "start": start, "ref": ref, "alts": theirs}]}}
    check = compare_placements(
        placed,
        {rsid: "ensembl"},
        witness,
        mint=_mint(VrsMinter(sequences=_S158Sequences())),
        read_window=_s158_read,
    )
    assert check.disagreements == [] and check.withheld_loci == set()
    assert check.row_columns(rsid, placed[rsid][0]) == ("clinvar", "unplaced")


def test_the_allele_both_place_reads_same_event_when_the_locus_holds_it_alone() -> None:
    """The per-ALT pieces RM381 writes: `A>AC` witnessed, `A>AT` beside it at the same site and unplaced."""
    placed = {
        "rs1452575772": [
            {"chrom": "7", "start": 150946949, "ref": "A", "alts": "AC"},
            {"chrom": "7", "start": 150946949, "ref": "A", "alts": "AT"},
        ]
    }
    witness = {"clinvar": {"rs1452575772": [{"chrom": "7", "start": 150946949, "ref": "A", "alts": "AC"}]}}
    check = compare_placements(
        placed,
        {"rs1452575772": "ensembl"},
        witness,
        mint=_mint(VrsMinter(sequences=_S158Sequences())),
        read_window=_s158_read,
    )
    assert check.disagreements == []
    assert check.row_columns("rs1452575772", placed["rs1452575772"][0]) == ("clinvar", "same_event")
    assert check.row_columns("rs1452575772", placed["rs1452575772"][1]) == ("clinvar", "unplaced")


@pytest.mark.parametrize(
    ("short", "long", "expected"),
    [
        ("exact", "absent", ("same_event", "unplaced")),
        ("absent", "shifted", ("unplaced", "undecided")),
        ("exact", "shifted", ("same_event", "undecided")),
        ("shifted", "exact", ("undecided", "same_event")),
        ("absent", "exact", ("unplaced", "same_event")),
    ],
)
def test_mirror_siblings_are_judged_separately(short: str, long: str, expected: tuple[str, str]) -> None:
    rsid = "rs746071566"
    deletion: ResolvedLocus = {"chrom": "13", "start": 48037782, "ref": "AGGAGTC", "alts": "A"}
    insertion: ResolvedLocus = {**deletion, "ref": "A", "alts": "AGGAGTC,AGGAGTCGGAGTC"}
    parts: list[ResolvedLocus] = [{**insertion, "alts": alt} for alt in ("AGGAGTC", "AGGAGTCGGAGTC")]
    witness = [deletion]
    for part, state in zip(parts, (short, long), strict=True):
        if state != "absent":
            witness.append({**part, "start": 48037783 if state == "shifted" else 48037782})
    check = compare_placements(
        {rsid: [deletion, insertion]},
        {rsid: "ensembl"},
        {"clinvar": {rsid: witness}},
        mint=no_mint,
        read_window=None,
    )
    assert tuple(check.row_columns(rsid, part)[1] for part in parts) == expected
    assert check.row_columns(rsid, deletion) == ("clinvar", "same_event")
    assert check.undecided == ([rsid] if "undecided" in expected else [])
    # A caller still asking about the original group gets the conservative whole-row answer.
    aggregate = "undecided" if "undecided" in expected else "unplaced"
    assert check.row_columns(rsid, insertion) == ("clinvar", aggregate)


def test_disputed_mirror_sibling_does_not_withhold_the_swap() -> None:
    rsid = "rs113993960"
    deletion: ResolvedLocus = {"chrom": "7", "start": 117559590, "ref": "ATCT", "alts": "A"}
    substitution: ResolvedLocus = {**deletion, "alts": "GTCA"}
    insertion: ResolvedLocus = {**deletion, "ref": "A", "alts": "ATCT"}
    check = compare_placements(
        {rsid: [{**deletion, "alts": "A,GTCA"}, insertion]},
        {rsid: "ensembl"},
        {"clinvar": {rsid: [deletion, {**substitution, "start": 117559591, "ref": "TCTT"}]}},
        mint=no_mint,
        read_window=None,
    )
    assert not check.keeps(rsid, {**deletion, "alts": "A,GTCA"})
    assert not check.keeps(rsid, substitution)
    assert check.keeps(rsid, deletion) and check.row_columns(rsid, deletion)[1] == "same_event"
    assert check.contested == [rsid] and not check.withheld
