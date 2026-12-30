"""RM683 part 1: an animal's rsIDs placed through Ensembl's own species, on its served assembly only.

The replies below are the shapes `rest.ensembl.org` served on 2026-12-24 (release 116), trimmed to the
fields the client reads; the live half is the `network` tests at the end.
"""

import json
import logging
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from just_dna_compiler.compiler import compile_module, load_csv_rows, reverse_module
from just_dna_enricher.cli import app
from just_dna_enricher.enrich import EnrichmentError, EnrichmentResult, enrich, species_placement
from just_dna_enricher.enrich.outcome import VALID_SPECIES_WITHHELD_REASONS
from just_dna_enricher.ensembl_species import (
    ENSEMBL_SPECIES,
    SPECIES_LINK_OUTCOMES,
    EnsemblSpeciesClient,
    SpeciesLink,
    SpeciesPlacement,
    ensembl_species,
)
from just_dna_enricher.licensing import ENSEMBL_TERMS, resolution_authority, sources_path
from just_dna_enricher.net import PacingGate
from just_dna_format.resolution import ResolutionRow
from just_dna_format.sources import SourceRow
from just_dna_format.spelling import ASSEMBLIES
from typer.testing import CliRunner

_DOG = "canis_lupus_familiaris"
_MOUSE = "mus_musculus"

#: `/info/assembly/<species>` as served, the fields read.
_SERVED = {
    _DOG: {"assembly_name": "ROS_Cfam_1.0", "assembly_accession": "GCA_014441545.1"},
    _MOUSE: {"assembly_name": "GRCm39", "assembly_accession": "GCA_000001635.9"},
}

#: The FGF5 Cys95Phe allele (the s12 dog proof module), as `/variation/canis_lupus_familiaris/` served it.
_FGF5_MAPPING: dict[str, object] = {
    "coord_system": "primary_assembly",
    "assembly_name": "ROS_Cfam_1.0",
    "allele_string": "G/T",
    "strand": 1,
    "start": 4533621,
    "end": 4533621,
    "seq_region_name": "32",
}


def _fgf5(*mappings: dict[str, object]) -> dict[str, object]:
    """The FGF5 record, with these mappings in place of its own when any are given."""
    return {
        "name": "rs851828354",
        "source": "Short variant data imported from EVA",
        "synonyms": [],
        "mappings": list(mappings) or [_FGF5_MAPPING],
    }


_FGF5 = _fgf5()
_FGF5_POS = int(str(_FGF5_MAPPING["start"]))
_FGF5_CHROM = _FGF5_MAPPING["seq_region_name"]
_FGF5_REGION = f"{_FGF5_CHROM}:{_FGF5_POS}..{_FGF5_POS}:1"
_FGF5_BASE = {
    "id": f"primary_assembly:{_FGF5_MAPPING['assembly_name']}:{_FGF5_CHROM}:{_FGF5_POS}:{_FGF5_POS}:1",
    "seq": str(_FGF5_MAPPING["allele_string"]).split("/")[0],
}

#: A mouse insertion, REST's one-sided spelling at an interbase start (`start = end + 1`).
_INSERTION: dict[str, object] = {
    "name": "rs3389636921",
    "synonyms": [],
    "mappings": [
        {
            "coord_system": "chromosome",
            "assembly_name": "GRCm39",
            "allele_string": "-/A",
            "strand": 1,
            "start": 10000117,
            "end": 10000116,
            "seq_region_name": "1",
        }
    ],
}

_YAML = """\
schema_version: "1.0"
module:
  name: dog_demo
  title: Dog
  description: fixture
  report_title: Report
genome_build: {build}
species: {taxon}
"""

type Handler = Callable[[httpx.Request], httpx.Response]


def _spec(tmp_path: Path, build: str = "ROS_Cfam_1.0", *, rows: str = "rs851828354,T/T") -> Path:
    spec = tmp_path / "spec"
    spec.mkdir(exist_ok=True)
    (spec / "module_spec.yaml").write_text(_YAML.format(build=build, taxon=ASSEMBLIES[build].taxon))
    (spec / "variants.csv").write_text(
        "rsid,genotype,state,conclusion,gene\n"
        + "".join(f"{rsid},{gt},neutral,x,FGF5\n" for rsid, gt in (r.split(",") for r in rows.split(";")))
    )
    return spec


def _files(spec: Path) -> dict[Path, bytes]:
    return {path.relative_to(spec): path.read_bytes() for path in spec.rglob("*") if path.is_file()}


def _ensembl(
    records: dict[str, dict[str, object]],
    *,
    species: str = _DOG,
    served: dict[str, str] | None = None,
    bases: dict[str, dict[str, str]] | None = None,
    variation_status: int | None = None,
    asked: list[str] | None = None,
) -> Handler:
    """A REST double answering as the probe saw: absent ids omitted from a batch, a 400 naming them by GET."""

    def respond(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if asked is not None:
            asked.append(path)
        if path == f"/info/assembly/{species}":
            return httpx.Response(200, json=served or _SERVED[species])
        if path == "/info/data":
            return httpx.Response(200, json={"releases": [116]})
        if path.startswith(f"/sequence/region/{species}/"):
            assert request.url.params["coord_system_version"] == _SERVED[species]["assembly_name"]
            region = path.rsplit("/", 1)[1]
            if bases is None and species == _DOG and region == _FGF5_REGION:
                return httpx.Response(200, json=_FGF5_BASE)
            return httpx.Response(200, json=(bases or {})[region])
        if variation_status is not None and path.startswith("/variation/"):
            return httpx.Response(variation_status, json={"error": "upstream is unwell"})
        if path == f"/variation/{species}" and request.method == "POST":
            ids = json.loads(request.content)["ids"]
            return httpx.Response(200, json={rsid: records[rsid] for rsid in ids if rsid in records})
        if path.startswith(f"/variation/{species}/"):
            rsid = path.rsplit("/", 1)[1]
            if rsid in records:
                return httpx.Response(200, json=records[rsid])
            return httpx.Response(400, json={"error": f"{rsid} not found for {species}"})
        return httpx.Response(404, json={"error": f"no route {path}"})

    return respond


def _install(monkeypatch: pytest.MonkeyPatch, handler: Handler) -> list[str]:
    built: list[str] = []

    def factory(species: str, genome_build: str) -> EnsemblSpeciesClient:
        built.append(f"{species} {genome_build}")
        return EnsemblSpeciesClient(
            species=species,
            genome_build=genome_build,
            client=httpx.Client(transport=httpx.MockTransport(handler)),
            gate=PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None),
        )

    monkeypatch.setattr(species_placement, "_species_client", factory)
    return built


def _resolution(spec: Path) -> list[ResolutionRow]:
    rows, errors, _ = load_csv_rows(spec / "resolution.csv", ResolutionRow, "resolution.csv")
    assert not errors
    return rows


def test_every_non_human_taxon_in_the_assembly_table_names_its_ensembl_species() -> None:
    animals = {assembly.taxon for assembly in ASSEMBLIES.values()} - {9606}
    assert set(ENSEMBL_SPECIES) == animals
    for build, assembly in ASSEMBLIES.items():
        assert ensembl_species(build) == ENSEMBL_SPECIES.get(assembly.taxon)
    assert ensembl_species("GRCh38") is None


def test_the_species_link_is_ensembls_and_its_terms_constant() -> None:
    assert resolution_authority(species_placement.SPECIES_LINK) == ENSEMBL_TERMS.source


def test_an_outcome_outside_the_vocabulary_is_refused() -> None:
    assert {"asked", "other_build", "not_asked", "unreachable"} == SPECIES_LINK_OUTCOMES
    with pytest.raises(ValueError, match="not one of"):
        SpeciesLink(_DOG, "ROS_Cfam_1.0", None, "lifted")


def test_a_dog_rsid_is_placed_on_the_served_assembly(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    built = _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path, rows="rs851828354,T/T;rs999999999999,A/A")
    result = enrich(spec)
    assert built == [f"{_DOG} ROS_Cfam_1.0"]
    assert result.species_link == SpeciesLink(_DOG, "ROS_Cfam_1.0", "ROS_Cfam_1.0", "asked")
    assert result.declined is not None  # the human links are still declined
    placed = {r.rsid: r for r in _resolution(spec)}
    assert placed.keys() == {"rs851828354", "rs999999999999"}
    fgf5 = placed["rs851828354"]
    assert (fgf5.chrom, fgf5.start, fgf5.ref, fgf5.alts) == ("32", 4533621, "G", "T")
    assert (fgf5.genome_build, fgf5.source, fgf5.authority) == ("ROS_Cfam_1.0", "ensembl-rest", "ensembl")
    assert (fgf5.status, fgf5.source_release) == ("resolved", "ensembl_116")
    absent = placed["rs999999999999"]
    assert (absent.status, absent.chrom, absent.genome_build) == ("not_found", None, "ROS_Cfam_1.0")
    assert result.unresolved == ["rs999999999999"]
    path = sources_path(spec, error=EnrichmentError)
    licence, errors, _ = load_csv_rows(path, SourceRow, path.name)
    assert not errors
    assert {(r.source, r.layer, r.dataset) for r in licence} == {("ensembl", "resolution", "ensembl_116")}


def test_a_batch_checks_the_substitution_once_for_all_alts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    alleles = f"{_FGF5_MAPPING['allele_string']}/A"
    record = _fgf5({**_FGF5_MAPPING, "allele_string": alleles})
    _install(monkeypatch, _ensembl({"rs851828354": record}, asked=asked))
    spec = _spec(tmp_path, rows="rs851828354,T/T;rs999999999999,A/A")
    enrich(spec)
    assert [p for p in asked if p.startswith("/sequence/")] == [f"/sequence/region/{_DOG}/{_FGF5_REGION}"]
    ref, *alts = alleles.split("/")
    [row] = [r for r in _resolution(spec) if r.rsid == _FGF5["name"]]
    assert row.ref == ref and row.alts == ",".join(sorted(alts))


@pytest.mark.parametrize(
    "alleles,base",
    [
        ("A/T", _FGF5_BASE),
        (_FGF5_MAPPING["allele_string"], {**_FGF5_BASE, "seq": "N"}),
        (
            _FGF5_MAPPING["allele_string"],
            {**_FGF5_BASE, "id": _FGF5_BASE["id"].replace("ROS_Cfam_1.0", "CanFam3.1")},
        ),
    ],
    ids=["mismatch", "unreadable", "foreign-build"],
)
def test_a_substitution_needs_a_matching_reference_base(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    alleles: str,
    base: dict[str, str],
) -> None:
    record = _fgf5({**_FGF5_MAPPING, "allele_string": alleles})
    _install(monkeypatch, _ensembl({"rs851828354": record}, bases={_FGF5_REGION: base}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert _resolution(spec) == result.rows == []
    assert result.unresolved == [_FGF5["name"]]
    assert not result.allele_mismatches and not result.unanchored_rsids and not result.non_nucleotide_rsids
    if base == _FGF5_BASE:
        assert "reference base disagrees with the assembly" in caplog.text
    else:
        assert "reference base could not be read" in caplog.text


def test_a_padded_substitution_reads_the_trimmed_position(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []
    padded = {**_FGF5_MAPPING, "start": _FGF5_POS - 1, "allele_string": "CG/CT"}
    _install(monkeypatch, _ensembl({"rs851828354": _fgf5(padded)}, asked=asked))
    spec = _spec(tmp_path)
    enrich(spec)
    assert [p for p in asked if p.startswith("/sequence/")] == [f"/sequence/region/{_DOG}/{_FGF5_REGION}"]
    [row] = _resolution(spec)
    assert row.start == _FGF5_POS and f"{row.ref}/{row.alts}" == _FGF5_MAPPING["allele_string"]


def test_rederive_keeps_the_recorded_substitution_on_a_sequence_outage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    enrich(spec)
    recorded = _resolution(spec)
    changed = _ensembl({"rs851828354": _fgf5({**_FGF5_MAPPING, "allele_string": "G/T/A"})})

    def down(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/sequence/"):
            return httpx.Response(503)
        return changed(request)

    _install(monkeypatch, down)
    result = enrich(spec, rederive=True)
    assert result.rows == _resolution(spec) == recorded
    assert not result.unresolved
    assert result.withheld_rsids == {"ref_unreadable": [_FGF5["name"]]}


def test_a_bad_ref_costs_only_its_placement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    record = _fgf5({**_FGF5_MAPPING, "allele_string": "A/T"}, _FGF5_MAPPING)
    _install(monkeypatch, _ensembl({"rs851828354": record}))
    spec = _spec(tmp_path)
    enrich(spec)
    assert {f"{r.ref}/{r.alts}" for r in _resolution(spec)} == {_FGF5_MAPPING["allele_string"]}


def test_a_rejected_substitution_beside_a_non_nucleotide_mapping_is_not_an_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = _fgf5(*({**_FGF5_MAPPING, "allele_string": a} for a in ("A/T", "G/dbSNP_novariation")))
    _install(monkeypatch, _ensembl({"rs851828354": record}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert _resolution(spec) == [] and not result.non_nucleotide_rsids


def test_a_second_run_merges_and_asks_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}, asked=asked))
    spec = _spec(tmp_path)
    enrich(spec)
    first = _files(spec)
    asked.clear()
    again = enrich(spec)
    assert asked == [] and _files(spec) == first
    assert again.species_link is None and not again.unresolved


_RECORDED_HEADER = "variant_key,rsid,chrom,start,genome_build,locus_index,source,status\n"
_HUMAN_POSITION = "rs851828354,rs851828354,5,1000000,GRCh38,0,manual,resolved\n"


@pytest.mark.parametrize("rederive", [False, True])
def test_species_write_prunes_a_deleted_placement_but_keeps_the_hand_row_on_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, rederive: bool
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    enrich(spec)
    [placed] = _resolution(spec)
    # A second, manual row for the same deleted variant must survive independently of the first.
    path = spec / "resolution.csv"
    path.write_text(
        _RECORDED_HEADER
        + "".join(
            f"{placed.variant_key},{placed.rsid},{placed.chrom},{placed.start},{placed.genome_build},"
            f"{index},{source},{placed.status}\n"
            for index, source in enumerate((placed.source, "manual"))
        )
    )
    _, hand = _resolution(spec)
    _spec(tmp_path, rows="rs999999999999,A/A")
    before = _files(spec)
    caplog.clear()
    preview = enrich(spec, write=False, rederive=rederive)
    assert _files(spec) == before
    assert "Left out of resolution.csv:" not in caplog.text and "Kept in resolution.csv:" not in caplog.text
    result = enrich(spec, rederive=rederive)
    assert [r.variant_key for r in result.rows] == result.unresolved == ["rs999999999999"]
    assert preview.rows == result.rows
    assert result.sources == [species_placement.SPECIES_LINK]
    assert _resolution(spec) == [hand, *result.rows]
    for prefix in ("Left out of resolution.csv:", "Kept in resolution.csv:"):
        assert any(line.startswith(prefix) and placed.variant_key in line for line in caplog.messages)
    after = path.read_bytes()
    caplog.clear()
    enrich(spec, rederive=True)
    assert path.read_bytes() == after
    assert "Left out of resolution.csv:" not in caplog.text and "Kept in resolution.csv:" in caplog.text


def test_species_write_removes_the_old_key_even_for_a_hand_placement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    enrich(spec)
    [placed] = _resolution(spec)
    old = f"{placed.chrom}:{placed.start}:{placed.ref}"
    (spec / "resolution.csv").write_text(
        _RECORDED_HEADER
        + f"{old},{placed.rsid},{placed.chrom},{placed.start},{placed.genome_build},0,manual,resolved\n"
    )
    result = enrich(spec)
    assert _resolution(spec) == result.rows == [placed]
    assert f"now keyed {placed.variant_key}" in caplog.text and old in caplog.text


def test_species_targeted_rederive_keeps_only_the_still_authored_unanswered_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path, rows="rs851828354,T/T;rs999999999999,A/A")
    enrich(spec)
    placed, _ = _resolution(spec)
    _spec(tmp_path)
    _install(monkeypatch, _ensembl({}, variation_status=503))
    result = enrich(spec, rederive_subjects=[placed.variant_key])
    assert result.unreachable_rsids == [placed.rsid] and not result.unresolved
    assert _resolution(spec) == result.rows == [placed]


@pytest.mark.parametrize(
    "recorded",
    [_HUMAN_POSITION, "rs851828354,rs851828354,,,GRCh38,0,ensembl-rest,not_found\n"],
    ids=["position", "absence"],
)
def test_a_foreign_build_does_not_cover_a_dog_rsid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, recorded: str
) -> None:
    asked: list[str] = []
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}, asked=asked))
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(_RECORDED_HEADER + recorded)
    result = enrich(spec)
    assert f"/variation/{_DOG}/rs851828354" in asked
    assert result.fully_resolved
    [row] = _resolution(spec)
    assert (row.genome_build, row.chrom, row.start) == (
        _FGF5_MAPPING["assembly_name"],
        _FGF5_MAPPING["seq_region_name"],
        _FGF5_MAPPING["start"],
    )
    first = _files(spec)
    asked.clear()
    assert enrich(spec).fully_resolved
    assert not asked and _files(spec) == first


@pytest.mark.parametrize("rederive", [False, True])
def test_a_foreign_position_is_kept_but_unresolved_offline(tmp_path: Path, rederive: bool) -> None:
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(_RECORDED_HEADER + _HUMAN_POSITION)
    before = _files(spec)
    result = enrich(spec, offline=True, rederive=rederive)
    assert result.unresolved == ["rs851828354"] and not result.fully_resolved
    assert result.unconsulted_rsids == result.unresolved
    assert result.rows == _resolution(spec)
    assert _files(spec) == before


def test_an_unanswered_lookup_carries_a_foreign_position_without_using_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, _ensembl({}, variation_status=503))
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(_RECORDED_HEADER + _HUMAN_POSITION)
    recorded = _resolution(spec)
    result = enrich(spec)
    assert result.unreachable_rsids == ["rs851828354"] == result.unresolved
    assert result.rows == recorded == _resolution(spec)


def test_a_dog_absence_covers_the_key_but_a_foreign_position_cannot_place_it(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(
        _RECORDED_HEADER
        + _HUMAN_POSITION
        + "rs851828354,rs851828354,,,ROS_Cfam_1.0,1,ensembl-rest,not_found\n"
    )
    result = enrich(spec, offline=True)
    assert result.species_link is None and result.declined is not None
    assert result.unresolved == ["rs851828354"]


@pytest.mark.parametrize("selection", [None, []], ids=["species", "decline"])
def test_strict_refuses_a_foreign_position(tmp_path: Path, selection: list[str] | None) -> None:
    spec = _spec(tmp_path)
    (spec / "resolution.csv").write_text(_RECORDED_HEADER + _HUMAN_POSITION)
    before = _files(spec)
    with pytest.raises(EnrichmentError, match="unresolved for this species"):
        enrich(spec, offline=True, rederive_subjects=selection, mode="strict")
    assert _files(spec) == before


def test_a_foreign_position_outside_the_selection_stays_unresolved(tmp_path: Path) -> None:
    spec = _spec(tmp_path, rows="rs851828354,T/T;rs999999999999,A/A")
    (spec / "resolution.csv").write_text(_RECORDED_HEADER + _HUMAN_POSITION)
    result = enrich(spec, offline=True, rederive_subjects=[])
    assert result.species_link is None and not result.unconsulted_rsids
    assert set(result.unresolved) == {"rs851828354", "rs999999999999"}


def test_an_older_build_is_declined_by_name_and_nothing_is_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    asked: list[str] = []
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}, asked=asked))
    spec = _spec(tmp_path, "CanFam3.1")
    before = _files(spec)
    result = enrich(spec)
    assert asked == [f"/info/assembly/{_DOG}"]
    assert result.species_link == SpeciesLink(_DOG, "CanFam3.1", "ROS_Cfam_1.0", "other_build")
    assert "Ensembl serves canis_lupus_familiaris on ROS_Cfam_1.0" in caplog.text
    assert "not on this module's CanFam3.1" in caplog.text
    assert "nothing is lifted between builds" in caplog.text
    assert result.unresolved == ["rs851828354"] and not result.rows
    assert _files(spec) == before


def test_an_accession_revision_under_the_same_name_still_places(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    revised = {"assembly_name": "ROS_Cfam_1.0", "assembly_accession": "GCA_014441545.2"}
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}, served=revised))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert result.species_link is not None and result.species_link.outcome == "asked"
    assert [(r.chrom, r.start) for r in _resolution(spec)] == [("32", 4533621)]
    assert "where the assembly table records GCA_014441545.1" in caplog.text


def test_offline_is_nobody_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    built = _install(monkeypatch, _ensembl({}))
    spec = _spec(tmp_path)
    before = _files(spec)
    result = enrich(spec, offline=True)
    assert built == []
    assert result.species_link == SpeciesLink(_DOG, "ROS_Cfam_1.0", None, "not_asked")
    assert result.unconsulted_rsids == ["rs851828354"] and result.unresolved == ["rs851828354"]
    assert not result.unreachable_rsids
    assert (
        "Nobody asked about 1 rsID(s)" in caplog.text and "the ensembl snapshot lane is human" in caplog.text
    )
    assert _files(spec) == before


def test_cli_says_the_species_was_asked_and_names_the_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    out = CliRunner().invoke(app, ["enrich", str(spec)])
    assert out.exit_code == 0, out.output
    assert (
        "Ensembl canis_lupus_familiaris: asked (module on ROS_Cfam_1.0, served on ROS_Cfam_1.0)" in out.output
    )
    assert "enriched:" in out.output and "resolution unchanged" not in out.output


def test_cli_keeps_the_decline_line_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, _ensembl({}))
    out = CliRunner().invoke(app, ["enrich", str(_spec(tmp_path)), "--offline"])
    assert out.exit_code == 0, out.output
    assert "Ensembl canis_lupus_familiaris: not_asked (module on ROS_Cfam_1.0)" in out.output
    assert "resolution unchanged" in out.output and "enriched:" not in out.output


@pytest.mark.parametrize("status", [503, 404])
def test_unreachable_writes_no_row_and_rederive_keeps_the_recorded_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, status: int
) -> None:
    spec = _spec(tmp_path)
    recorded = (
        "variant_key,rsid,chrom,start,ref,alts,genome_build,locus_index,source,authority,status\n"
        "rs851828354,rs851828354,32,4533621,G,T,ROS_Cfam_1.0,0,ensembl-rest,ensembl,resolved\n"
    )
    (spec / "resolution.csv").write_text(recorded)
    _install(monkeypatch, _ensembl({}, variation_status=status))
    result = enrich(spec, rederive=True)
    assert result.unreachable_rsids == ["rs851828354"]
    assert not result.unresolved  # the carried row still places it
    assert "could not be asked about 1 rsID(s) (" in caplog.text
    if status == 503:
        assert (
            "unreachable: Ensembl could not be asked" in caplog.text
            and "a re-run may answer them" in caplog.text
        )
    else:
        assert "refused: Ensembl answered 404" in caplog.text and "a re-run repeats a refusal" in caplog.text
    assert [(r.chrom, r.start, r.source) for r in _resolution(spec)] == [("32", 4533621, "ensembl-rest")]


def test_a_400_that_names_no_absence_is_not_an_absence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/variation/"):
            return httpx.Response(400, json={"error": "Can not find internal name for species 'x'"})
        return _ensembl({})(request)

    _install(monkeypatch, refuse)
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert result.unreachable_rsids == ["rs851828354"]
    assert all(r.status != "not_found" for r in _resolution(spec))


def test_a_mapping_on_another_assembly_is_withheld_never_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    moved = _fgf5({**_FGF5_MAPPING, "assembly_name": "ROS_Cfam_2.0"})
    _install(monkeypatch, _ensembl({"rs851828354": moved}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert _resolution(spec) == []
    assert result.unresolved == ["rs851828354"] and not result.unreachable_rsids
    assert result.withheld_rsids == {"other_assembly": [_FGF5["name"]]}
    assert result.partially_withheld_rsids == {}
    assert "mapped on ROS_Cfam_2.0 only" in caplog.text
    assert "with no placement on this assembly gets no new row" in caplog.text


def test_a_foreign_mapping_beside_a_placement_is_not_withheld(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    record = _fgf5({**_FGF5_MAPPING, "assembly_name": "CanFam3.1"}, _FGF5_MAPPING)
    _install(monkeypatch, _ensembl({"rs851828354": record}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert {r.rsid for r in _resolution(spec) if r.status == "resolved"} == {_FGF5["name"]}
    assert result.withheld_rsids == result.partially_withheld_rsids == {}
    assert "withheld" not in caplog.text


def test_a_malformed_foreign_mapping_does_not_cost_the_modules_own_locus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    foreign: dict[str, object] = {
        "assembly_name": "CanFam3.1",
        "start": None,
        "allele_string": None,
        "seq_region_name": None,
    }
    record = _fgf5(_FGF5_MAPPING, foreign)
    _install(monkeypatch, _ensembl({"rs851828354": record}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert not result.unreachable_rsids
    assert [(r.chrom, r.start) for r in _resolution(spec)] == [("32", 4533621)]


def test_a_scaffold_only_mapping_is_withheld_not_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Unlike the human REST reader (RM400), a placement on a contig the table does not name is a real
    # placement this format cannot hold, not Ensembl saying the species lacks the rsID.
    scaffold = _fgf5({**_FGF5_MAPPING, "seq_region_name": "JAAHUQ010000123.1"})
    _install(monkeypatch, _ensembl({"rs851828354": scaffold}))
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert _resolution(spec) == [] and result.unresolved == ["rs851828354"]


def test_a_one_sided_insertion_is_anchored_on_the_assemblys_own_base(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base = {"1:10000116..10000116:1": {"id": "chromosome:GRCm39:1:10000116:10000116:1", "seq": "T"}}
    _install(monkeypatch, _ensembl({"rs3389636921": _INSERTION}, species=_MOUSE, bases=base))
    spec = _spec(tmp_path, "GRCm39", rows="rs3389636921,T/TA")
    enrich(spec)
    [row] = _resolution(spec)
    assert (row.chrom, row.start, row.ref, row.alts, row.genome_build) == ("1", 10000116, "T", "TA", "GRCm39")


def test_a_base_read_from_another_assembly_withholds_the_anchor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Ensembl answers a coord_system_version it does not serve from the one it does, with no error.
    base = {"1:10000116..10000116:1": {"id": "chromosome:GRCm38:1:10000116:10000116:1", "seq": "T"}}
    _install(monkeypatch, _ensembl({"rs3389636921": _INSERTION}, species=_MOUSE, bases=base))
    spec = _spec(tmp_path, "GRCm39", rows="rs3389636921,T/TA")
    result = enrich(spec)
    assert result.withheld_rsids == {"unanchored": [_INSERTION["name"]]}
    assert result.unanchored_rsids == ["rs3389636921"] and _resolution(spec) == []
    assert "only as indels whose anchor base on GRCm39" in caplog.text


def test_loci_the_genotype_cannot_host_are_a_mismatch_not_a_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path, rows="rs851828354,A/C")
    result = enrich(spec)
    assert [m.rsid for m in result.allele_mismatches] == ["rs851828354"]
    assert result.allele_mismatches[0].links == ("ensembl-rest",)
    assert "only at loci the authored genotype cannot host" in caplog.text
    assert _resolution(spec) == []


def test_an_unknown_served_assembly_asks_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    asked: list[str] = []

    def down(request: httpx.Request) -> httpx.Response:
        asked.append(request.url.path)
        return httpx.Response(503, json={"error": "upstream is unwell"})

    _install(monkeypatch, down)
    spec = _spec(tmp_path)
    before = _files(spec)
    result = enrich(spec)
    assert set(asked) == {f"/info/assembly/{_DOG}"}
    assert result.species_link == SpeciesLink(_DOG, "ROS_Cfam_1.0", None, "unreachable")
    assert result.unreachable_rsids == ["rs851828354"]
    assert "which assembly it serves could not be learned" in caplog.text
    assert _files(spec) == before


def test_an_unstated_release_withholds_the_label_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    inner = _ensembl({"rs851828354": _FGF5})

    def no_release(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/info/data":
            return httpx.Response(503, json={"error": "upstream is unwell"})
        return inner(request)

    _install(monkeypatch, no_release)
    spec = _spec(tmp_path)
    enrich(spec)
    [row] = _resolution(spec)
    assert row.status == "resolved" and row.source_release is None
    assert "Ensembl did not state its data release" in caplog.text


def test_strict_refuses_before_writing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path, rows="rs851828354,T/T;rs999999999999,A/A")
    before = _files(spec)
    with pytest.raises(EnrichmentError, match="unresolved for this species"):
        enrich(spec, mode="strict")
    assert _files(spec) == before


def test_a_grch38_override_on_a_dog_spec_stays_a_plain_decline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    built = _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    before = _files(spec)
    result = enrich(spec, genome_build="GRCh38")
    assert built == [] and result.species_link is None and result.declined is not None
    assert _files(spec) == before


def test_the_enriched_dog_module_still_compiles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The compiler's table fill is GRCh38-bound (RM683's residual): it warns and compiles unfilled."""
    _install(monkeypatch, _ensembl({"rs851828354": _FGF5}))
    spec = _spec(tmp_path)
    (spec / "studies.csv").write_text("rsid,pmid\nrs851828354,16879338\n")
    enrich(spec)
    compiled = compile_module(spec, tmp_path / "out")
    assert compiled.success and compiled.manifest is not None, compiled.errors
    assert compiled.warnings_summary.get("resolution_skipped_cross_build", 0) >= 1, compiled.warnings_summary
    # P7 over the new shape: a placed row the compile does not apply still round-trips.
    reverse_module(tmp_path / "out", tmp_path / "reversed")
    again = compile_module(tmp_path / "reversed", tmp_path / "again")
    assert again.success and again.manifest is not None, again.errors
    assert compiled.manifest.artifact.digest == again.manifest.artifact.digest
    assert compiled.manifest.content_signature == again.manifest.content_signature


# ── live ──────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.network
@pytest.mark.parametrize("taxon", sorted(ENSEMBL_SPECIES))
def test_live_each_species_is_served_on_an_assembly_the_table_names(taxon: int) -> None:
    species = ENSEMBL_SPECIES[taxon]
    client = EnsemblSpeciesClient(species=species, genome_build="")
    try:
        served = client.served_assembly()
    finally:
        client.close()
    assert served.name in ASSEMBLIES and ASSEMBLIES[served.name].taxon == taxon
    assert ASSEMBLIES[served.name].accession == served.accession


@pytest.mark.network
def test_live_the_fgf5_allele_and_an_absent_rsid(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    client = EnsemblSpeciesClient(species=_DOG, genome_build="ROS_Cfam_1.0")
    try:
        placed = client.place("rs851828354")
        absent = client.place("rs999999999999")
        release = client.data_release()
    finally:
        client.close()
    assert placed is not None
    assert [dict(lo) for lo in placed.loci] == [{"chrom": "32", "start": 4533621, "ref": "G", "alts": "T"}]
    assert absent is None and release is not None


@pytest.mark.parametrize("seq", ["ga", "GT", "G", "GN", ""])
@pytest.mark.parametrize("alleles", ["GA/TC", "GA/TC/CCC"])
def test_equal_length_member_checks_the_shared_span(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    seq: str,
    alleles: str,
) -> None:
    ref, *alts = alleles.split("/")
    end = _FGF5_POS + len(ref) - 1
    region = f"{_FGF5_CHROM}:{_FGF5_POS}..{end}:1"
    reply = {
        "id": f"primary_assembly:{_SERVED[_DOG]['assembly_name']}:{_FGF5_CHROM}:{_FGF5_POS}:{end}:1",
        "seq": seq,
    }
    record = _fgf5({**_FGF5_MAPPING, "end": end, "allele_string": alleles})
    asked: list[str] = []
    _install(monkeypatch, _ensembl({"rs851828354": record}, bases={region: reply}, asked=asked))
    spec = _spec(tmp_path, rows=f"rs851828354,{alts[0]}/{alts[0]}")
    result = enrich(spec)
    assert [p for p in asked if p.startswith("/sequence/")] == [f"/sequence/region/{_DOG}/{region}"]
    if seq.upper() == ref:
        [row] = _resolution(spec)
        assert row.ref == ref and set((row.alts or "").split(",")) == set(alts)
    else:
        assert result.rows == _resolution(spec) == []
        assert result.unresolved == [_FGF5["name"]]
        assert ("reference base disagrees with the assembly" in caplog.text) == (seq == "GT")
        assert ("reference base could not be read" in caplog.text) == (seq != "GT")


def test_partial_withholding_counts_by_reason_and_shares_a_span(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    record = _fgf5(
        _FGF5_MAPPING,
        {**_FGF5_MAPPING, "assembly_name": "CanFam3.1"},
        *({**_FGF5_MAPPING, "allele_string": a} for a in ("A/T", "C/T", "GA/TC")),
    )
    region = f"{_FGF5_CHROM}:{_FGF5_POS}..{_FGF5_POS + 1}:1"
    asked: list[str] = []
    _install(
        monkeypatch,
        _ensembl(
            {"rs851828354": record},
            asked=asked,
            bases={_FGF5_REGION: _FGF5_BASE, region: {**_FGF5_BASE, "seq": "N"}},
        ),
    )
    spec = _spec(tmp_path)
    result = enrich(spec)
    assert result.withheld_rsids == {}
    assert result.partially_withheld_rsids == {
        key: [_FGF5["name"]] for key in ("ref_mismatch", "ref_unreadable")
    }
    [row] = _resolution(spec)
    assert f"{row.ref}/{row.alts}" == _FGF5_MAPPING["allele_string"]
    assert "withheld 2 substitution(s) whose reference base disagrees" in caplog.text
    assert "withheld 1 substitution(s) whose reference base could not be read" in caplog.text
    assert "no row is written" not in caplog.text
    assert sorted(p for p in asked if p.startswith("/sequence/")) == sorted(
        f"/sequence/region/{_DOG}/{r}" for r in (_FGF5_REGION, region)
    )


def test_length_change_alone_keeps_its_existing_no_read_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[str] = []
    record = _fgf5({**_FGF5_MAPPING, "allele_string": "G/GT"})
    _install(monkeypatch, _ensembl({"rs851828354": record}, asked=asked))
    spec = _spec(tmp_path, rows="rs851828354,GT/GT")
    enrich(spec)
    assert not any(p.startswith("/sequence/") for p in asked)
    [row] = _resolution(spec)
    assert (row.ref, row.alts) == ("G", "GT")


def test_species_withheld_causes_are_closed_and_aggregate_by_rsid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    bad = _fgf5(
        {**_FGF5_MAPPING, "assembly_name": "CanFam3.1"},
        {**_FGF5_MAPPING, "seq_region_name": "JAAHUQ010000123.1"},
        {**_FGF5_MAPPING, "strand": -1},
        {**_FGF5_MAPPING, "allele_string": "G/dbSNP_novariation"},
        {**_FGF5_MAPPING, "allele_string": "A/T"},
    )
    records = {
        "rs9": {**bad, "name": "rs9"},
        "rs1": {**bad, "name": "rs1"},
        "rs2": {**_FGF5, "name": "rs2", "mappings": []},
        "rs3": {**_fgf5({**_FGF5_MAPPING, "allele_string": "G/dbSNP_novariation"}), "name": "rs3"},
    }
    _install(monkeypatch, _ensembl(records))
    result = enrich(_spec(tmp_path, rows=";".join(f"{rsid},T/T" for rsid in records)))
    causes = ("other_assembly", "off_contig", "other_strand", "ref_mismatch", "non_nucleotide")
    assert result.withheld_rsids == {**dict.fromkeys(causes, ["rs1", "rs9"]), "no_mapping": ["rs2"]}
    assert not result.partially_withheld_rsids
    assert result.non_nucleotide_rsids == ["rs3"]
    assert "withheld 2 mapping(s) on the reverse strand" in caplog.text
    assert "across 2 rsID(s)" in caplog.text


def test_every_species_reason_has_one_public_key() -> None:
    # Walk every counter on the client's answer, plus the foreign-assembly and empty answers.
    empty = SpeciesPlacement(())
    reasons = set(species_placement._withheld_reasons(empty))
    for name in vars(empty).keys() - {"loci"}:
        placement = SpeciesPlacement((), **{name: ("CanFam3.1",) if name == "other_assemblies" else 1})
        [reason] = species_placement._withheld_reasons(placement)
        assert reason not in reasons
        reasons.add(reason)
    assert reasons == VALID_SPECIES_WITHHELD_REASONS


@pytest.mark.parametrize("partial", [False, True])
def test_unknown_species_reason_is_refused(partial: bool) -> None:
    bad = {"outage": ["rs851828354"]}
    with pytest.raises(ValueError, match="unknown species withholding reason"):
        EnrichmentResult(
            rows=[], withheld_rsids={} if partial else bad, partially_withheld_rsids=bad if partial else {}
        )
