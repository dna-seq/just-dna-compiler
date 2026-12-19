"""A ClinVar rebuild builds the citations half too, or it reports failed (RM179).

The incident: on 2026-09-03 the published `just-dna-seq/clinvar` held records from ClinVar 2026-08-29
beside a `citations/citations.parquet` built from 2026-06-27, and its `release.json` said nothing about
the pair — the `citations` block that had described it (revision `8f5c5720`) was gone. Nobody deleted
it. `_rebuild_clinvar` built the VCF half only, `release.json` is written by that half, and the
publisher adds without deleting: so a rebuild-and-publish wrote a fresh, citations-free provenance over
a repo whose sidecar it had not replaced. Every rebuild would have repeated it.

Network-free: the three download stubs copy the real VCF, citations and XML slices. Both builders run
for real, because the assertion that matters is what it merges into `release.json`.
"""

import csv
import json
from collections.abc import Callable
from pathlib import Path
from shutil import copyfile

import polars as pl
import pytest
from just_dna_enricher import caches
from just_dna_enricher.caches import CACHE_LANES, RebuildOutcome, RebuildRequest
from just_dna_enricher.clinvar_build import DEFAULT_CITATIONS_URL, DEFAULT_VCV_XML_URL, ClinVarBuildError
from just_dna_enricher.locations import CITATIONS_DIRNAME, RELEASE_FILENAME

FIXTURE = Path(__file__).resolve().parents[2] / "assets" / "clinvar_GRCh38_slice.vcf.gz"

_SLICE = FIXTURE.parent / "clinvar_vcv_xml_slice"
_TSV = _SLICE / "var_citations_slice.txt"
_XML = _SLICE / "ClinVarVCVRelease_slice.xml.gz"

_LANE = next(lane for lane in CACHE_LANES if lane.name == "clinvar")


@pytest.fixture
def offline_citations(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Serve the three real files in download order, optionally failing a later input."""

    def install(fail: Exception | None = None, xml_failure: Exception | None = None) -> None:
        def vcf(dest: Path) -> Path:
            copyfile(FIXTURE, dest)
            return dest

        def xml(dest: Path) -> tuple[Path, str]:
            assert (dest.parent / "var_citations.txt").is_file()
            if xml_failure is not None:
                raise xml_failure
            copyfile(_XML, dest)
            return dest, "xml-fixture-digest"

        def tsv(dest: Path) -> tuple[Path, str]:
            assert (dest.parent / "clinvar.vcf.gz").is_file()
            if fail is not None:
                raise fail
            copyfile(_TSV, dest)
            return dest, "sha-of-the-fixture"

        monkeypatch.setattr(caches.clinvar_build, "download_clinvar_vcf", vcf)
        monkeypatch.setattr(caches.clinvar_build, "download_var_citations", tsv)
        monkeypatch.setattr(caches.clinvar_build, "download_vcv_xml", xml, raising=False)

    return install


def _rebuild(out_dir: Path) -> RebuildOutcome:
    return _LANE.rebuild(RebuildRequest(out_dir=out_dir))


def test_a_rebuild_produces_the_sidecar_and_a_release_that_describes_it(
    offline_citations: Callable[..., None], tmp_path: Path
) -> None:
    """Both halves on disk, and `release.json` documenting both — the property that was missing."""
    offline_citations()
    out = tmp_path / "clinvar"
    outcome = _rebuild(out)

    assert outcome.built is True, outcome.detail
    assert (out / CITATIONS_DIRNAME / "citations.parquet").is_file()

    release = json.loads((out / RELEASE_FILENAME).read_text(encoding="utf-8"))
    # the VCF half's own provenance survives the merge …
    assert release["clinvar_file_date"]
    assert release["record_count"] > 0
    # … and the citations half is described beside it rather than silently shipped
    with _TSV.open() as handle:
        pairs = {
            (row["VariationID"], row["citation_id"])
            for row in csv.DictReader(handle, delimiter="\t")
            if row["citation_source"] == "PubMed"
        }
    assert release["citations"]["row_count"] == len(pairs)
    assert release["citations"]["vcv_xml_sha256"] == "xml-fixture-digest"
    table = pl.read_parquet(out / CITATIONS_DIRNAME / "citations.parquet")
    assert set(table.select("variation_id", "pmid").iter_rows()) == pairs
    assert set(table["assertion_method"]) == {"only", "partly", "never", None}
    assert release["citations"]["source_sha256"] == "sha-of-the-fixture"
    # the rebuild fetched both from ClinVar's defaults, so it names them (RM522)
    assert release["citations"]["source_url"] == DEFAULT_CITATIONS_URL
    assert release["citations"]["vcv_xml_url"] == DEFAULT_VCV_XML_URL
    # the count reaches the operator too, since the detail line is all a rebuild run prints
    assert f"{len(pairs)} citation links" in outcome.detail


def test_the_published_shape_is_what_a_publish_would_carry(
    offline_citations: Callable[..., None], tmp_path: Path
) -> None:
    """The plan the publisher derives must include the sidecar, which is what closes the loop.

    `plan_reference_snapshot` reads the built directory, so a snapshot with no `citations/` produces a
    plan with no sidecar and a `release.json` that describes none — the artifact that went out.
    """
    from just_dna_enricher.upload import plan_reference_snapshot

    offline_citations()
    out = tmp_path / "clinvar"
    _rebuild(out)

    plan = plan_reference_snapshot(out, "just-dna-seq/clinvar")
    assert f"{CITATIONS_DIRNAME}/citations.parquet" in plan.files
    assert RELEASE_FILENAME in plan.files
    raw = {"clinvar.vcf.gz", "var_citations.txt", "ClinVarVCVRelease_00-latest.xml.gz"}
    assert raw <= {path.name for path in out.iterdir()}
    assert raw.isdisjoint(plan.files)


def test_a_failed_citations_half_fails_the_lane_rather_than_publishing_half_an_artifact(
    offline_citations: Callable[..., None], tmp_path: Path
) -> None:
    """`cache rebuild --publish` uploads only on `built is True`, so this is what stops the incident.

    Reporting success here would leave exactly the artifact that caused it: records from one release,
    a `release.json` describing only them, and a remote sidecar from another that nothing replaced.
    """
    offline_citations(fail=ClinVarBuildError("ClinVar is unreachable"))
    out = tmp_path / "clinvar"
    outcome = _rebuild(out)

    assert outcome.built is False
    assert outcome.out_dir is None, "an out_dir is what --publish uploads"
    assert "the citations half did not download" in outcome.detail
    # the records did build, and saying so is the difference between "retry the pair" and "it broke"
    assert "the records built" in outcome.detail
    assert (out / "data").is_dir()


def test_the_vcf_half_still_reports_its_own_failure_as_itself(tmp_path: Path) -> None:
    """The first half's contract is unchanged: a missing input is that failure, not the citations one."""
    outcome = _LANE.rebuild(
        RebuildRequest(out_dir=tmp_path / "clinvar", source=tmp_path / "nothing-here.vcf.gz")
    )
    assert outcome.built is False
    assert "citations" not in outcome.detail


def test_failed_xml_fails_the_lane_after_the_records_and_citations_download(
    offline_citations: Callable[..., None], tmp_path: Path
) -> None:
    offline_citations(xml_failure=ClinVarBuildError("fixture XML unavailable"))
    outcome = _rebuild(tmp_path)
    assert outcome.built is False
    assert outcome.out_dir is None
    assert "the records built" in outcome.detail
    assert "citations downloaded" in outcome.detail
    assert "the VCV XML did not" in outcome.detail
    assert "fixture XML unavailable" in outcome.detail


def test_bad_downloaded_xml_names_the_unbuilt_table(
    offline_citations: Callable[..., None], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    offline_citations()

    def truncated(dest: Path) -> tuple[Path, str]:
        dest.write_bytes(_XML.read_bytes()[:-8])
        return dest, "truncated-fixture"

    monkeypatch.setattr(caches.clinvar_build, "download_vcv_xml", truncated, raising=False)
    outcome = _rebuild(tmp_path)
    assert outcome.built is False and outcome.out_dir is None
    assert "the records built" in outcome.detail
    assert "citations and VCV XML downloaded, but the citations table did not build" in outcome.detail
    assert "could not read the ClinVar VCV XML" in outcome.detail
