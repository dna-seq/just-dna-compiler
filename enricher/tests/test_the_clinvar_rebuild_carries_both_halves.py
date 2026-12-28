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
import gzip
import json
import shlex
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from shutil import copyfile

import httpx
import huggingface_hub
import polars as pl
import pytest
from just_dna_enricher import caches
from just_dna_enricher.caches import CACHE_LANES, RebuildOutcome, RebuildRequest
from just_dna_enricher.cli import app, clinvar_commands
from just_dna_enricher.clinvar_build import DEFAULT_CITATIONS_URL, DEFAULT_VCV_XML_URL, ClinVarBuildError
from just_dna_enricher.locations import CITATIONS_DIRNAME, RELEASE_FILENAME
from just_dna_enricher.upload import rehearse_reference_snapshot
from typer.testing import CliRunner

from enricher.tests.conftest import FakeHub
from enricher.tests.test_clinvar_assertion_method import _tree

FIXTURE = Path(__file__).resolve().parents[2] / "assets" / "clinvar_GRCh38_slice.vcf.gz"

_SLICE = FIXTURE.parent / "clinvar_vcv_xml_slice"
_TSV = _SLICE / "var_citations_slice.txt"
_XML = _SLICE / "ClinVarVCVRelease_slice.xml.gz"

_LANE = next(lane for lane in CACHE_LANES if lane.name == "clinvar")


@pytest.fixture
def offline_citations(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Serve the three real files in download order, optionally failing a later input."""

    def install(
        fail: Exception | None = None,
        xml_failure: Exception | None = None,
        *,
        listings: dict[str, str] | None = None,
        fetched: list[str] | None = None,
    ) -> None:
        def listing(url: str, **kwargs: object) -> httpx.Response:
            pages = listings or {}
            return httpx.Response(
                200 if url in pages else 404, text=pages.get(url, ""), request=httpx.Request("GET", url)
            )

        def vcf(dest: Path) -> Path:
            copyfile(FIXTURE, dest)
            return dest

        def xml(dest: Path, *, url: str = DEFAULT_VCV_XML_URL) -> tuple[Path, str]:
            if fetched is not None:
                fetched.append(url)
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

        monkeypatch.setattr(httpx, "get", listing)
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

    def truncated(dest: Path, *, url: str = DEFAULT_VCV_XML_URL) -> tuple[Path, str]:
        dest.write_bytes(_XML.read_bytes()[:-8])
        return dest, "truncated-fixture"

    monkeypatch.setattr(caches.clinvar_build, "download_vcv_xml", truncated, raising=False)
    outcome = _rebuild(tmp_path)
    assert outcome.built is False and outcome.out_dir is None
    assert "the records built" in outcome.detail
    assert "citations and VCV XML downloaded, but the citations table did not build" in outcome.detail
    assert "could not read the ClinVar VCV XML" in outcome.detail


_MONTHLY = DEFAULT_VCV_XML_URL.rsplit("/", 1)[0] + "/"
_WEEKLY = _MONTHLY + "weekly_release/"
_XML_DATE = date.fromisoformat(_tree().attrib["ReleaseDate"])


def _entry(day: date) -> str:
    return f"ClinVarVCVRelease_{day:%Y-%m%d}.xml.gz"


@pytest.mark.parametrize("newest", [_WEEKLY, _MONTHLY])
def test_newest_dated_vcv_is_fetched_and_recorded(
    offline_citations: Callable[..., None], tmp_path: Path, newest: str
) -> None:
    # The bytes are deliberately dated differently from the link. Record the release the XML states.
    latest = _entry(date(2026, 12, 20))
    older = _entry(_XML_DATE)
    pages = dict.fromkeys((_MONTHLY, _WEEKLY), f'<a href="{older}">older</a>')
    pages[newest] = f'<a href="{latest}">newest</a>' + pages[newest]
    pages[_WEEKLY] += (
        '<a href="ClinVarVCVRelease_2026-1331.xml.gz">bad date</a>'
        '<a href="ClinVarVCVRelease_2026-1227.xml.gz.md5">checksum</a>'
        '<a href="ClinVarRCVRelease_2026-1227.xml.gz">RCV</a>'
    )
    fetched: list[str] = []
    offline_citations(listings=pages, fetched=fetched)
    outcome = _rebuild(tmp_path)
    assert outcome.built is True, outcome.detail
    assert fetched == [newest + latest]
    block = json.loads((tmp_path / RELEASE_FILENAME).read_bytes())["citations"]
    assert block["vcv_xml_url"] == fetched[0]
    assert block["vcv_xml_release_date"] == _XML_DATE.isoformat()


@pytest.mark.parametrize("weekly", [None, "<html>no files</html>"])
def test_unreadable_listing_reports_monthly_fallback(
    offline_citations: Callable[..., None], tmp_path: Path, weekly: str | None
) -> None:
    pages = {_MONTHLY: f'<a href="{_entry(_XML_DATE)}">VCV</a>'}
    if weekly is not None:
        pages[_WEEKLY] = weekly
    offline_citations(listings=pages)
    outcome = _rebuild(tmp_path)
    assert outcome.built is True, outcome.detail
    assert "falling back to the monthly VCV XML" in outcome.detail
    assert _WEEKLY in outcome.detail
    assert (
        json.loads((tmp_path / RELEASE_FILENAME).read_bytes())["citations"]["vcv_xml_url"]
        == DEFAULT_VCV_XML_URL
    )


@pytest.fixture
def built(offline_citations: Callable[..., None], tmp_path: Path) -> Path:
    offline_citations()
    snapshot = tmp_path / "clinvar"
    assert _rebuild(snapshot).built is True
    return snapshot


def _published(day: date) -> bytes:
    return json.dumps({"citations": {"vcv_xml_release_date": day.isoformat()}}).encode()


@pytest.mark.parametrize("dry", [True, False])
@pytest.mark.parametrize("cache", [True, False])
def test_older_xml_never_replaces_published_citations(
    built: Path, fake_hub: Callable[..., FakeHub], monkeypatch: pytest.MonkeyPatch, dry: bool, cache: bool
) -> None:
    published = _XML_DATE + timedelta(days=7)
    remote = _published(published)
    repo = _LANE.publish_repo if cache else "just-dna-seq/clinvar-test"
    assert repo is not None
    hub = fake_hub(repo, {RELEASE_FILENAME: remote})
    head = hub.head

    class Report:
        def get(self, source: str, local: str) -> None:
            Path(local).write_bytes(remote)

    monkeypatch.setattr(huggingface_hub, "HfFileSystem", lambda token=None: Report())
    argv = (
        ["cache", "rebuild", "--only", "clinvar", "--out", str(built.parent), "--publish"]
        if cache
        else ["clinvar", "publish", str(built), "--repo", repo]
    )
    result = CliRunner().invoke(app, argv + (["--dry-run"] if dry else []))
    assert ("WOULD BE REFUSED" if dry else "PUBLISH FAILED") in result.output, result.output
    assert "older than the published VCV XML" in result.output
    assert _XML_DATE.isoformat() in result.output and published.isoformat() in result.output
    assert "would upload" not in result.output.lower()
    assert hub.head == head and not hub.calls
    if not dry:
        assert ("hf_hub_download", head) in hub.reads


@pytest.mark.parametrize("dry", [True, False])
@pytest.mark.parametrize(
    "remote", [b"{}", b"{", b'{"citations":{"vcv_xml_release_date":"2026-02-30"}}', None]
)
def test_unknown_published_date_is_reported(
    built: Path, fake_hub: Callable[..., FakeHub], remote: bytes | None, dry: bool
) -> None:
    assert _LANE.publish_repo is not None
    hub = fake_hub(_LANE.publish_repo, {} if remote is None else {RELEASE_FILENAME: remote})
    argv = ["clinvar", "publish", str(built)] + (["--dry-run"] if dry else [])
    result = CliRunner().invoke(app, argv)
    assert result.exit_code == 0, result.output
    assert "published VCV XML date unknown" in result.output
    assert _XML_DATE.isoformat() in result.output
    assert bool(hub.calls) is not dry


@pytest.mark.parametrize("days", [0, 7])
def test_same_or_newer_xml_is_published(built: Path, fake_hub: Callable[..., FakeHub], days: int) -> None:
    assert _LANE.publish_repo is not None
    published = _XML_DATE - timedelta(days=days)
    hub = fake_hub(_LANE.publish_repo, {RELEASE_FILENAME: _published(published)})
    result = CliRunner().invoke(app, ["clinvar", "publish", str(built)])
    assert result.exit_code == 0, result.output
    assert f"published VCV XML date {published}" in result.output
    assert _XML_DATE.isoformat() in result.output
    assert hub.tree()[RELEASE_FILENAME] == (built / RELEASE_FILENAME).read_bytes()


def test_citations_remedy_passes_the_publish_gate(
    tmp_path: Path,
    offline_citations: Callable[..., None],
    fake_hub: Callable[..., FakeHub],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A TSV failure comes before the rebuild has even looked up the newest XML.
    offline_citations(fail=ClinVarBuildError("ClinVar is unreachable"))
    outcome = _rebuild(tmp_path)
    assert outcome.built is False
    command = shlex.split(outcome.detail.split("`")[-2])
    weekly = _WEEKLY + _entry(_XML_DATE)
    published = _XML_DATE
    assert _LANE.publish_repo is not None
    fake_hub(_LANE.publish_repo, {RELEASE_FILENAME: _published(published)})

    def tsv(dest: Path, *, url: str) -> tuple[Path, str]:
        return copyfile(_TSV, dest), "tsv-fixture"

    def xml(dest: Path, *, url: str) -> tuple[Path, str]:
        if url == DEFAULT_VCV_XML_URL:
            older = published - timedelta(days=7)
            body = gzip.decompress(_XML.read_bytes())
            dest.write_bytes(gzip.compress(body.replace(str(published).encode(), str(older).encode(), 1)))
        else:
            assert url == weekly
            copyfile(_XML, dest)
        return dest, "xml-fixture"

    monkeypatch.setattr(clinvar_commands, "download_var_citations", tsv)
    monkeypatch.setattr(clinvar_commands, "download_vcv_xml", xml)
    result = CliRunner().invoke(app, [weekly if arg == "URL" else arg for arg in command])
    assert result.exit_code == 0, result.output
    rehearse_reference_snapshot(tmp_path)
    assert "--vcv-xml-url URL" in outcome.detail
    assert json.loads((tmp_path / RELEASE_FILENAME).read_bytes())["citations"]["vcv_xml_url"] == weekly


def test_unknown_local_date_withholds_the_comparison(built: Path, fake_hub: Callable[..., FakeHub]) -> None:
    assert _LANE.publish_repo is not None
    fake_hub(_LANE.publish_repo, {RELEASE_FILENAME: _published(_XML_DATE)})
    record = json.loads((built / RELEASE_FILENAME).read_bytes())
    record["citations"]["vcv_xml_release_date"] = None
    (built / RELEASE_FILENAME).write_text(json.dumps(record))
    result = CliRunner().invoke(app, ["clinvar", "publish", str(built), "--dry-run"])
    assert "local VCV XML date unknown" in result.output
    assert "could not compare" in result.output and _XML_DATE.isoformat() in result.output


def test_hub_read_failure_warns_library_caller(
    built: Path,
    fake_hub: Callable[..., FakeHub],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert _LANE.publish_repo is not None
    fake_hub(_LANE.publish_repo, {RELEASE_FILENAME: _published(_XML_DATE)})

    def unavailable(**kwargs: object) -> str:
        raise OSError("offline")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", unavailable)
    rehearse_reference_snapshot(built)
    assert "could not compare ClinVar releases" in caplog.text
    assert "published VCV XML date unknown" in caplog.text


def test_monthly_wins_a_tie(offline_citations: Callable[..., None], tmp_path: Path) -> None:
    entry = _entry(_XML_DATE)
    fetched: list[str] = []
    offline_citations(
        listings=dict.fromkeys((_MONTHLY, _WEEKLY), f'<a href="{entry}">VCV</a>'), fetched=fetched
    )
    assert _rebuild(tmp_path).built is True
    assert fetched == [_MONTHLY + entry]


#: Two rows of each directory's listing as NCBI served them on 2026-12-25: the monthly file is named for its
#: month only, the weekly one for its day (RM714's residual, probed by the lead).
_MONTHLY_ROWS = (
    '<tr><td><a href="ClinVarVCVRelease_2026-11.xml.gz">ClinVarVCVRelease_2026-11.xml.gz</a></td>'
    '<td class="rj">6,091,761,579</td><td>2026-11-05 00:07:53</td><td>2026-11-05 00:07:53</td></tr>'
    '<tr><td><a href="ClinVarVCVRelease_2026-12.xml.gz">ClinVarVCVRelease_2026-12.xml.gz</a></td>'
    '<td class="rj">6,092,987,831</td><td>2026-12-03 00:08:22</td><td>2026-12-03 00:08:22</td></tr>'
    '<tr><td><a href="ClinVarVCVRelease_2026-12.xml.gz.md5">ClinVarVCVRelease_2026-12.xml.gz.md5</a></td></tr>'
)


def _weekly_rows(*days: str) -> str:
    return "".join(f'<tr><td><a href="ClinVarVCVRelease_2026-{day}.xml.gz">x</a></td></tr>' for day in days)


@pytest.mark.parametrize(
    ("weekly_days", "expected"),
    [
        (("1208", "1215", "1220"), _WEEKLY + "ClinVarVCVRelease_2026-1220.xml.gz"),
        # A weekly release on the first ties with the month's monthly file, and monthly wins a tie.
        (("1124", "1201"), _MONTHLY + "ClinVarVCVRelease_2026-12.xml.gz"),
    ],
)
def test_the_real_listing_shapes_pick_the_newest_release(
    offline_citations: Callable[..., None], tmp_path: Path, weekly_days: tuple[str, ...], expected: str
) -> None:
    fetched: list[str] = []
    offline_citations(
        listings={_MONTHLY: _MONTHLY_ROWS, _WEEKLY: _weekly_rows(*weekly_days)}, fetched=fetched
    )
    outcome = _rebuild(tmp_path)
    assert outcome.built is True, outcome.detail
    assert fetched == [expected]
    assert "falling back" not in outcome.detail
