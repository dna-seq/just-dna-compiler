"""The summary-statistics pass (0.14, RM609, PROPOSAL_0_14_PT2 § 3).

The fixtures in `fixtures/gwas_sumstats/` are cut from the real files on 2026-12-24: the header and
30 lines of GCST90448601's harmonised GWAS-SSF file (chr1, and the lines around rs4149056 and
rs429358), the header and 11 lines of GCST003044's legacy harmonised file (around rs2476601 and
rs1800562, plus a row harmonisation left `NA`), and both studies' live records. The BGZF file and the
tabix index for the cut are built here with the standard library, with small blocks so a line really
straddles a block edge. The client is the real one on an `httpx.MockTransport` that honours `Range`.
"""

import csv
import dataclasses
import gzip
import json
import logging
import shutil
import struct
import threading
import time
import zlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pytest
import yaml
from just_dna_compiler.compiler import compile_module, load_csv_rows
from just_dna_enricher import gwas_sumstats
from just_dna_enricher.cli import app, pass_commands
from just_dna_enricher.gwas_sumstats import (
    SummaryStatsClient,
    SummaryStatsError,
    SummaryStatsMismatch,
    SummaryStatsResult,
    SummaryStatsUnavailable,
    TabixIndex,
    _build_row,
    _gunzip_lines,
    _layout,
    _try_member,
    enrich_gwas_summary_stats,
    study_terms,
)
from just_dna_enricher.net import PacingGate, could_not_ask_reason
from just_dna_enricher.pass_species import SpeciesDeclarationError, SpeciesMismatch
from just_dna_enricher.verification import DETAIL_LIMIT, examples
from just_dna_format.gwas import GwasSummaryStatRow
from just_dna_format.sources import SourceRow
from typer.testing import CliRunner

_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "gwas_sumstats"
_EXAMPLES = Path(__file__).resolve().parents[2] / "reference_examples"
_API = "https://api.test/gwas/rest/api/v2"
_SSF = "GCST90448601"
_LEGACY = "GCST003044"
_CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"


@pytest.fixture(autouse=True)
def _no_backoff(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """The retry count is the contract, not the wall-clock. A live test keeps the real backoff: the FTP
    host refuses connects in bursts, and eight attempts with no wait fit inside one burst."""
    if request.node.get_closest_marker("network") is None:
        monkeypatch.setattr(time, "sleep", lambda _seconds: None)


# ── building a real BGZF file and tabix index from the cut ──────────────────────────────────────


def _bgzf_member(payload: bytes) -> bytes:
    deflater = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = deflater.compress(payload) + deflater.flush()
    size = 18 + len(body) + 8
    header = (
        b"\x1f\x8b\x08\x04"
        + b"\0\0\0\0"
        + b"\0\xff"
        + struct.pack("<H", 6)
        + b"BC"
        + struct.pack("<HH", 2, size - 1)
    )
    return header + body + struct.pack("<II", zlib.crc32(payload), len(payload))


def _bgzf(text: bytes, block: int) -> tuple[bytes, list[int]]:
    """BGZF bytes of `text` in blocks of `block` uncompressed bytes, and the virtual offset of every byte
    boundary a line starts or ends at (index into `text` → voffset)."""
    out = bytearray()
    offsets: dict[int, int] = {}
    for at in range(0, len(text), block):
        offsets[at] = len(out) << 16
        out += _bgzf_member(text[at : at + block])
    voffset = [0] * (len(text) + 1)
    for position in range(len(text) + 1):
        start = position - position % block
        if position == len(text) and position % block == 0:
            voffset[position] = len(out) << 16
        else:
            voffset[position] = offsets[start] + (position - start)
    out += _bgzf_member(b"")
    return bytes(out), voffset


def _reg2bin(beg: int, end: int) -> int:
    end -= 1
    for shift, offset in ((14, 4681), (17, 585), (20, 73), (23, 9), (26, 1)):
        if beg >> shift == end >> shift:
            return offset + (beg >> shift)
    return 0


def _tabix(text: bytes, voffset: list[int]) -> bytes:
    """A tabix index for a GWAS-SSF file: contig column 1, position column 2, one header line."""
    lines = text.split(b"\n")[:-1]
    bins: dict[str, dict[int, list[list[int]]]] = {}
    linear: dict[str, dict[int, int]] = {}
    at = len(lines[0]) + 1
    for line in lines[1:]:
        start, end = at, at + len(line) + 1
        at = end
        chrom, pos = line.split(b"\t")[0].decode(), int(line.split(b"\t")[1])
        chunks = bins.setdefault(chrom, {}).setdefault(_reg2bin(pos - 1, pos), [])
        if chunks and chunks[-1][1] == voffset[start]:
            chunks[-1][1] = voffset[end]
        else:
            chunks.append([voffset[start], voffset[end]])
        linear.setdefault(chrom, {}).setdefault((pos - 1) >> 14, voffset[start])
    names = b"".join(name.encode() + b"\0" for name in bins)
    raw = bytearray(b"TBI\x01" + struct.pack("<8i", len(bins), 0, 1, 2, 2, ord("#"), 1, len(names)) + names)
    for chrom, contig in bins.items():
        raw += struct.pack("<i", len(contig))
        for number, chunks in contig.items():
            raw += struct.pack("<Ii", number, len(chunks))
            for begin, finish in chunks:
                raw += struct.pack("<QQ", begin, finish)
        windows = linear[chrom]
        width = max(windows) + 1
        filled: list[int] = []
        last = 0
        for window in range(width):
            last = windows.get(window, last)
            filled.append(last)
        raw += struct.pack("<i", width) + struct.pack(f"<{width}Q", *filled)
    return gzip.compress(bytes(raw))


def _cut(name: str) -> bytes:
    return (_FIXTURES / name).read_bytes()


def _record(accession: str, **changes: object) -> dict[str, object]:
    record = json.loads((_FIXTURES / f"{accession}_study.json").read_text())
    record.update(changes)
    return record


# ── a FTP host and API that honour Range, with switchable faults ────────────────────────────────


class _Breaking(httpx.SyncByteStream):
    """A body that sends what it has, then breaks off as the FTP host did on 2026-12-24."""

    def __init__(self, part: bytes) -> None:
        self.part = part

    def __iter__(self) -> Iterator[bytes]:
        yield self.part
        raise httpx.RemoteProtocolError("peer closed connection without sending complete message body")


@dataclass
class _Host:
    """The Catalog API and the FTP host for the studies in `files`, `{accession: {name: bytes}}`."""

    records: dict[str, dict[str, object] | int]
    files: dict[str, dict[str, bytes]]
    ignore_range: bool = False
    truncate: bool = False
    wrong_range: bool = False
    break_after: int | None = None
    gone: bool = False
    asked: list[str] = field(default_factory=list)
    resumed: list[str] = field(default_factory=list)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.asked.append(url)
        if url.startswith(_API + "/studies/"):
            answer = self.records[url.rsplit("/", 1)[1]]
            return httpx.Response(answer) if isinstance(answer, int) else httpx.Response(200, json=answer)
        if self.gone:
            return httpx.Response(410, text="This deposit was withdrawn.")
        folder, _, name = url.partition("/harmonised/")
        accession = folder.rsplit("/", 1)[1]
        files = self.files[accession]
        if not name:
            links = "".join(f'<a href="{n}">{n}</a>' for n in files)
            return httpx.Response(200, text=f'<html><a href="/pub/">Parent</a>{links}</html>')
        body = files[name]
        wanted = request.headers.get("Range")
        if self.break_after is not None and wanted is None:
            return httpx.Response(200, stream=_Breaking(body[: self.break_after]), headers={"ETag": '"one"'})
        if self.break_after is not None and wanted.endswith("-"):
            self.resumed.append(wanted)
            start = int(wanted.removeprefix("bytes=").rstrip("-"))
            return httpx.Response(
                206,
                content=body[start:],
                headers={"Content-Range": f"bytes {start}-{len(body) - 1}/{len(body)}"},
            )
        if wanted is None or self.ignore_range:
            return httpx.Response(200, content=body, headers={"ETag": '"one"'})
        start, end = (int(v) for v in wanted.removeprefix("bytes=").split("-"))
        end = min(end, len(body) - 1)
        part = body[start : end + 1]
        if self.truncate and start > 0:
            part = part[: len(part) // 2]
        first = start + 1 if self.wrong_range and start > 0 else start
        return httpx.Response(
            206,
            content=part,
            headers={"Content-Range": f"bytes {first}-{end}/{len(body)}", "ETag": '"one"'},
        )


def _ssf_files(*, indexed: bool = True, block: int = 512) -> dict[str, bytes]:
    text = _cut("GCST90448601_cut.tsv")
    data, voffset = _bgzf(text, block)
    files = {f"{_SSF}.h.tsv.gz": data, f"{_SSF}.h.tsv.gz-meta.yaml": b"file_type: GWAS-SSF v1.0\n"}
    if indexed:
        files[f"{_SSF}.h.tsv.gz.tbi"] = _tabix(text, voffset)
    return files


def _legacy_files() -> dict[str, bytes]:
    return {"26192919-GCST003044-EFO_0000384.h.tsv.gz": gzip.compress(_cut("GCST003044_cut.tsv"))}


def _client(host: _Host) -> SummaryStatsClient:
    return SummaryStatsClient(
        endpoint=_API,
        gate=PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None),
        transport=httpx.MockTransport(host),
    )


def _spec(tmp_path: Path, example: str = "apoe_epsilon") -> Path:
    spec = tmp_path / example
    shutil.copytree(_EXAMPLES / example, spec, ignore=shutil.ignore_patterns("verification.json"))
    return spec


def _expected(name: str, *keys: tuple[str, str]) -> dict[tuple[str, str], dict[str, str]]:
    """The fixture's own lines for `(chromosome, position)`, read here rather than copied."""
    with (_FIXTURES / name).open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    chrom, pos = ("hm_chrom", "hm_pos") if "hm_chrom" in rows[0] else ("chromosome", "base_pair_location")
    return {(r[chrom], r[pos]): r for r in rows if (r[chrom], r[pos]) in keys}


def _table(spec: Path) -> list[GwasSummaryStatRow]:
    rows, errors, _ = load_csv_rows(
        spec / "gwas_summary_stats.csv", GwasSummaryStatRow, "gwas_summary_stats.csv"
    )
    assert not errors
    return rows


def _sources(spec: Path) -> dict[str, SourceRow]:
    path = spec / "sources.csv" if (spec / "sources.csv").exists() else spec / "licensing.csv"
    rows, errors, _ = load_csv_rows(path, SourceRow, path.name)
    assert not errors
    return {row.source: row for row in rows}


# ── the indexed and the streamed path ───────────────────────────────────────────────────────────


def test_indexed_and_streamed_paths_write_equal_rows_including_a_null(tmp_path: Path) -> None:
    indexed_spec, streamed_spec = _spec(tmp_path / "a"), _spec(tmp_path / "b")
    indexed = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    streamed = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files(indexed=False)})
    first = enrich_gwas_summary_stats(indexed_spec, [_SSF], client=_client(indexed))
    second = enrich_gwas_summary_stats(streamed_spec, [_SSF], client=_client(streamed))
    assert first.read == {_SSF: "indexed"} and second.read == {_SSF: "streamed"}
    assert _table(indexed_spec) == _table(streamed_spec) == first.rows == second.rows
    lines = _expected("GCST90448601_cut.tsv", ("19", "44908684"), ("19", "44908822"))
    assert {(r.variant_key, r.effect_allele, r.other_allele) for r in first.rows} == {
        ("rs429358", lines["19", "44908684"]["effect_allele"], lines["19", "44908684"]["other_allele"]),
        ("rs7412", lines["19", "44908822"]["effect_allele"], lines["19", "44908822"]["other_allele"]),
    }
    null = next(r for r in first.rows if r.variant_key == "rs429358")
    line = lines["19", "44908684"]
    assert null.p_value == line["p_value"] and null.p_value_num == float(line["p_value"]) > 0.05
    assert (null.beta, null.standard_error, null.hm_code) == (
        float(line["beta"]),
        float(line["standard_error"]),
        int(line["hm_code"]),
    )
    assert null.source == f"gwas_catalog:{_SSF}" and null.rsid == "rs429358"
    assert first.found == [f"{_SSF}:rs429358", f"{_SSF}:rs7412"]


@pytest.mark.parametrize("block", [64, 97, 4096], ids=["tiny", "odd", "one-block"])
def test_a_variant_beside_a_block_edge_is_found(tmp_path: Path, block: int) -> None:
    """At 64 and 97 bytes a block holds less than a line, so every row straddles a block edge."""
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files(block=block)})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.read == {_SSF: "indexed"}
    assert sorted(r.variant_key for r in result.rows) == ["rs429358", "rs7412"]


def test_a_server_ignoring_range_is_read_as_a_stream(tmp_path: Path) -> None:
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()}, ignore_range=True)
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host))
    assert result.read == {_SSF: "streamed"} and len(result.rows) == 2


@pytest.mark.parametrize("fault", ["truncate", "wrong_range"])
def test_a_bad_range_is_could_not_read_and_strict_writes_nothing(
    tmp_path: Path, fault: str, caplog: pytest.LogCaptureFixture
) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()}, **{fault: True})
    with caplog.at_level(logging.WARNING):
        result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.rows == [] and set(result.unread) == {_SSF}
    assert result.unread_reasons == {_SSF: "mismatch"}
    assert ("truncated" if fault == "truncate" else "to a request for") in result.unread[_SSF]
    assert "GWAS summary statistics could not read" in caplog.text
    assert not (spec / "gwas_summary_stats.csv").exists()
    assert f"gwas_catalog:{_SSF}" not in _sources(spec)
    caplog.clear()
    with pytest.raises(SummaryStatsError, match="strict GWAS summary statistics") as refused:
        enrich_gwas_summary_stats(spec, [_SSF], mode="strict", client=_client(host))
    assert _SSF in str(refused.value) and "GWAS summary statistics could not read" not in caplog.text
    assert not (spec / "gwas_summary_stats.csv").exists()


def test_an_index_of_another_file_is_could_not_read(tmp_path: Path) -> None:
    files = _ssf_files(block=512)
    other = _ssf_files(block=97)
    files[f"{_SSF}.h.tsv.gz.tbi"] = other[f"{_SSF}.h.tsv.gz.tbi"]
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host))
    assert result.rows == [] and set(result.unread) == {_SSF}


def test_an_index_pointing_mid_line_is_could_not_read(tmp_path: Path) -> None:
    text = _cut("GCST90448601_cut.tsv")
    data, voffset = _bgzf(text, 4096)
    files = {f"{_SSF}.h.tsv.gz": data, f"{_SSF}.h.tsv.gz.tbi": _tabix(text, [v + 5 for v in voffset])}
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host))
    assert result.rows == [] and "middle of a line" in result.unread[_SSF]


def test_a_broken_stream_resumes_from_the_byte_it_broke_at(tmp_path: Path) -> None:
    files = _legacy_files()
    body = next(iter(files.values()))
    host = _Host({_LEGACY: _record(_LEGACY)}, {_LEGACY: files}, break_after=len(body) // 3)
    result = enrich_gwas_summary_stats(
        _spec(tmp_path, "hfe_hemochromatosis"), [_LEGACY], client=_client(host)
    )
    assert result.read == {_LEGACY: "streamed"} and f"{_LEGACY}:rs1800562" in result.found
    assert host.resumed == [f"bytes={len(body) // 3}-"]


def test_a_cut_off_stream_is_refused_not_read_short() -> None:
    whole = gzip.compress(_cut("GCST003044_cut.tsv"))
    with pytest.raises(SummaryStatsMismatch, match="cut off"):
        list(_gunzip_lines([whole[: len(whole) // 2]]))
    assert b"".join(line + b"\n" for line in _gunzip_lines([whole[:10], whole[10:]])) == _cut(
        "GCST003044_cut.tsv"
    )


def test_an_index_that_is_not_one_is_unreadable() -> None:
    with pytest.raises(SummaryStatsMismatch, match="magic"):
        TabixIndex.parse(gzip.compress(b"BAI\x01" + bytes(40)))
    with pytest.raises(SummaryStatsMismatch):
        TabixIndex.parse(b"not gzip")


def test_a_streamed_file_over_the_limit_is_refused_before_its_body(tmp_path: Path) -> None:
    body = _ssf_files(indexed=False)[f"{_SSF}.h.tsv.gz"]
    read: list[int] = []

    class _Counted(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            read.append(1)
            yield body

    def serve(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".h.tsv.gz"):
            return httpx.Response(200, stream=_Counted(), headers={"Content-Length": str(2_000_000)})
        return host(request)

    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files(indexed=False)})
    client = SummaryStatsClient(
        endpoint=_API,
        gate=PacingGate(interval=0.0, clock=lambda: 0.0, sleeper=lambda _s: None),
        transport=httpx.MockTransport(serve),
    )
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=client, max_stream_mb=1)
    assert result.unread_reasons == {_SSF: "too_large"}
    assert "over --max-stream-mb" in result.unread[_SSF] and "nothing of it was read" in result.unread[_SSF]
    assert read == []


# ── matching outcomes ───────────────────────────────────────────────────────────────────────────


def _set_alt(spec: Path, key: str, alt: str, position: str | None = None, *, ref: str | None = None) -> None:
    path = spec / "resolution.csv"
    with path.open() as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        if row["variant_key"] == key:
            row["alts"], row["vrs_id"] = alt, ""
            if ref is not None:
                row["ref"] = ref
            if position:
                row["start"] = position
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or [])
        writer.writeheader()
        writer.writerows(rows)


def test_other_alleles_and_absence_are_reported_apart(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    _set_alt(spec, "rs7412", "G")
    _set_alt(spec, "rs429358", "C", position="44908700")
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.rows == [] and result.found == []
    assert result.other_alleles == [f"{_SSF}:rs7412"]
    assert result.not_in_study == [f"{_SSF}:rs429358"]
    assert not (spec / "gwas_summary_stats.csv").exists()


@pytest.mark.parametrize(("other", "effect"), [("C", "CG"), ("CG", "C")])
def test_one_study_line_matches_only_its_own_indel(tmp_path: Path, other: str, effect: str) -> None:
    # Put both events at the fixture's rs7412 position and give the study just one of them.
    spec = _spec(tmp_path)
    place = ("19", "44908822")
    line = _expected("GCST90448601_cut.tsv", place)[place]
    line.update(other_allele=other, effect_allele=effect, variant_id="_".join((*place, other, effect)))
    text = f"{'\t'.join(line)}\n{'\t'.join(line.values())}\n".encode()
    host = _Host({_SSF: _record(_SSF)}, {_SSF: {f"{_SSF}.h.tsv.gz": gzip.compress(text)}})
    _set_alt(spec, "rs429358", effect, position=line["base_pair_location"], ref=other)
    _set_alt(spec, "rs7412", other, ref=effect)

    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.found == [f"{_SSF}:rs429358"]
    assert result.other_alleles == [f"{_SSF}:rs7412"]
    assert {(r.variant_key, r.other_allele, r.effect_allele, r.beta) for r in _table(spec)} == {
        ("rs429358", other, effect, float(line["beta"]))
    }


def test_equal_length_substitutions_still_match_in_either_order() -> None:
    assert gwas_sumstats._spellings(1000, "AC", "GT") == {(1000, "AC", "GT"), (1000, "GT", "AC")}


def test_a_resolution_row_no_table_names_is_not_asked_about(tmp_path: Path) -> None:
    """RM572's rule (`module_resolution_rows`): a kept hand placement of a variant no table names is no
    locus of the module. SLCO1B1 rs4149056 is in the study's cut and in no table of the APOE example, so
    a pass that asked about every row would write it."""
    spec = _spec(tmp_path)
    line = _expected("GCST90448601_cut.tsv", ("12", "21178615"))["12", "21178615"]
    path = spec / "resolution.csv"
    with path.open(newline="") as stream:
        header = next(csv.reader(stream))
    with path.open("a", newline="") as stream:
        csv.DictWriter(stream, header).writerow(
            dict.fromkeys(header, "")
            | {
                "variant_key": line["rsid"],
                "rsid": line["rsid"],
                "chrom": "12",
                "start": "21178615",
                "ref": line["other_allele"],
                "alts": line["effect_allele"],
                "genome_build": "GRCh38",
                "locus_index": "0",
                "source": "manual",
                "status": "resolved",
            }
        )
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert {r.variant_key for r in result.rows} == {"rs429358", "rs7412"}
    outcomes = [*result.found, *result.other_alleles, *result.not_in_study, *result.unplaced]
    assert not [entry for entry in outcomes if line["rsid"] in entry]


def test_the_legacy_layout_reads_the_harmonised_columns(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "hfe_hemochromatosis")
    host = _Host({_LEGACY: _record(_LEGACY)}, {_LEGACY: _legacy_files()})
    result = enrich_gwas_summary_stats(spec, [_LEGACY], client=_client(host))
    line = _expected("GCST003044_cut.tsv", ("6", "26092913"))["6", "26092913"]
    assert result.read == {_LEGACY: "streamed"}
    [row] = [r for r in result.rows if r.study_accession == _LEGACY]
    assert (row.effect_allele, row.other_allele) == (line["hm_effect_allele"], line["hm_other_allele"])
    assert row.beta == float(line["hm_beta"]) and row.effect_allele_frequency == float(
        line["hm_effect_allele_frequency"]
    )
    assert row.standard_error == float(line["standard_error"]) and row.p_value == line["p_value"]
    assert row.odds_ratio is None and row.hm_code == int(line["hm_code"])


def test_a_non_grch38_module_asks_nothing(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    spec = _spec(tmp_path)
    path = spec / "resolution.csv"
    path.write_text(path.read_text().replace(",GRCh38,", ",GRCh37,"))
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    with caplog.at_level(logging.WARNING):
        result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert set(result.off_build) == {"rs429358", "rs7412"} and host.asked == []
    assert "resolved on a build other than GRCh38" in caplog.text
    assert "GWAS summary statistics have nothing to ask" in caplog.text


@pytest.mark.parametrize(
    ("build", "refusal"),
    [("ROS_Cfam_1.0", SpeciesMismatch), ("GRCh38", SpeciesDeclarationError)],
    ids=["a dog module", "a dog on a human build"],
)
def test_a_non_human_module_is_refused_before_anything_is_read(
    tmp_path: Path, build: str, refusal: type[Exception]
) -> None:
    spec = _spec(tmp_path)
    yaml_path = spec / "module_spec.yaml"
    declaration = yaml.safe_load(yaml_path.read_text())
    declaration.update(species=9615, genome_build=build)
    yaml_path.write_text(yaml.safe_dump(declaration))
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    with pytest.raises(refusal):
        enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert host.asked == []


def test_offline_is_a_no_op(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], offline=True)
    assert result.skipped_offline and "GWAS summary statistics skipped: --offline" in caplog.text


# ── licences ────────────────────────────────────────────────────────────────────────────────────


def test_each_study_writes_its_own_licence_row_and_the_module_compiles(tmp_path: Path) -> None:
    spec = _spec(tmp_path, "hfe_hemochromatosis")
    host = _Host(
        {_SSF: _record(_SSF), _LEGACY: _record(_LEGACY)},
        {_SSF: _ssf_files(), _LEGACY: _legacy_files()},
    )
    result = enrich_gwas_summary_stats(
        spec, [_LEGACY, _SSF], client=_client(host), declared_use="non-commercial"
    )
    assert result.read == {_LEGACY: "streamed", _SSF: "indexed"}
    assert f"{_SSF}:rs1800562" in result.not_in_study and f"{_LEGACY}:rs1800562" in result.found
    sources = _sources(spec)
    legacy = sources[f"gwas_catalog:{_LEGACY}"]
    assert legacy.layer == "gwas_effect" and legacy.license is None and legacy.redistribution is True
    assert legacy.commercial_use is None and legacy.declared_use == "non_commercial"
    # The record states a URL, not terms text, so nothing is pinned as if terms had been read.
    assert legacy.license_sha256 is None and legacy.license_url == "https://www.ebi.ac.uk/about/terms-of-use/"
    # The GWAS-SSF study gave no row for this module, so it gets no licence row (`@write-the-sourcerow`).
    assert f"gwas_catalog:{_SSF}" not in sources
    compiled = compile_module(spec, tmp_path / "out")
    assert compiled.success, compiled.errors
    assert not [w for w in compiled.warnings if "gwas_summary_stats" in w or f"gwas_catalog:{_LEGACY}" in w]


def test_cc0_and_unknown_terms(caplog: pytest.LogCaptureFixture, tmp_path: Path) -> None:
    cc0 = study_terms(_SSF, _CC0)
    assert (cc0.license, cc0.commercial_use, cc0.redistribution, cc0.share_alike) == (
        "CC0-1.0",
        True,
        True,
        False,
    )
    unknown = study_terms("GCST000001", "Please Refer to ReadMe File")
    assert (unknown.license, unknown.commercial_use, unknown.redistribution) == (None, None, None)
    assert "Please Refer to ReadMe File" in (unknown.notice or "")
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF, terms_of_license="Please Refer to ReadMe File")}, {_SSF: _ssf_files()})
    with caplog.at_level(logging.WARNING):
        enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert "state terms this tier has not read" in caplog.text
    row = _sources(spec)[f"gwas_catalog:{_SSF}"]
    assert (row.license, row.commercial_use, row.redistribution) == (None, None, None)


def test_an_unreadable_study_record_withholds_the_study_and_fetches_no_file(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: 503}, {_SSF: _ssf_files()})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert set(result.unread) == {_SSF} and "503" in result.unread[_SSF]
    assert result.unread_reasons == {_SSF: "unreachable"}
    assert all(url.startswith(_API) for url in host.asked)
    assert not (spec / "gwas_summary_stats.csv").exists()


def test_a_retired_study_endpoint_stops_asking_and_keeps_what_was_read(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF), "GCST000002": 410, "GCST000003": _record(_SSF)}, {_SSF: _ssf_files()})
    result = enrich_gwas_summary_stats(spec, [_SSF, "GCST000002", "GCST000003"], client=_client(host))
    assert result.read == {_SSF: "indexed"} and len(_table(spec)) == 2
    assert "retired" in result.unread["GCST000002"] and "410" in result.unread["GCST000002"]
    assert result.unread_reasons == {"GCST000002": "retired", "GCST000003": "retired"}
    assert result.unread["GCST000003"].startswith("not asked:")
    assert not any(url.endswith("GCST000003") for url in host.asked)
    with pytest.raises(SummaryStatsError, match="GCST000002"):
        enrich_gwas_summary_stats(
            _spec(tmp_path / "s"), [_SSF, "GCST000002"], mode="strict", client=_client(host)
        )


def test_a_retired_file_is_that_study_unread(tmp_path: Path) -> None:
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()}, gone=True)
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host))
    assert result.unread_reasons == {_SSF: "retired"}
    assert result.rows == [] and "410" in result.unread[_SSF]


def test_a_ragged_line_in_a_window_is_unreadable_on_both_paths(tmp_path: Path) -> None:
    # The real file ends its lines CRLF, as the cut keeps them.
    text = _cut("GCST90448601_cut.tsv").replace(b"\trs7412\tlo\t10\r\n", b"\trs7412\tlo\t10\textra\r\n")
    assert b"\textra" in text
    data, voffset = _bgzf(text, 512)
    indexed = {f"{_SSF}.h.tsv.gz": data, f"{_SSF}.h.tsv.gz.tbi": _tabix(text, voffset)}
    streamed = {f"{_SSF}.h.tsv.gz": gzip.compress(text)}
    for name, files in (("indexed", indexed), ("streamed", streamed)):
        host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
        result = enrich_gwas_summary_stats(_spec(tmp_path / name), [_SSF], client=_client(host))
        assert result.read == {_SSF: name}
        assert result.unreadable == [f"{_SSF}:rs7412"] and result.withheld == {"line width": 1}
        assert [r.variant_key for r in result.rows] == ["rs429358"] and result.not_in_study == []


def test_the_cli_prints_every_outcome_of_a_variant_asked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RM735: `unreadable` was in the result and never printed, and the found count had no denominator.

    The outcome lists are the ones `_match` sorts into, so a new outcome without a line here goes red."""
    outcomes = tuple(gwas_sumstats._OUTCOME_RANK)
    assert set(outcomes) <= {f.name for f in dataclasses.fields(SummaryStatsResult)}
    keys = {name: [f"{_SSF}:{name}{i}" for i in range(n)] for n, name in enumerate(outcomes, start=1)}
    planted = SummaryStatsResult(read={_SSF: "indexed"}, **keys)
    monkeypatch.setattr(pass_commands, "enrich_gwas_summary_stats", lambda *a, **k: planted)
    spec = _spec(tmp_path)
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(spec), "--study", _SSF])
    assert outcome.exit_code == 0, outcome.output
    asked = sum(map(len, keys.values()))
    assert f"{len(keys['found'])} of {asked} variant test(s) found" in outcome.stdout
    for name in set(outcomes) - {"found"}:
        assert f"({len(keys[name])} total): {examples(keys[name])}" in outcome.stdout


def test_the_cli_names_a_variant_behind_a_ragged_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    text = _cut("GCST90448601_cut.tsv").replace(b"\trs7412\tlo\t10\r\n", b"\trs7412\tlo\t10\textra\r\n")
    host = _Host({_SSF: _record(_SSF)}, {_SSF: {f"{_SSF}.h.tsv.gz": gzip.compress(text)}})
    monkeypatch.setattr("just_dna_enricher.gwas_sumstats.SummaryStatsClient", lambda: _client(host))
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(_spec(tmp_path)), "--study", _SSF])
    assert outcome.exit_code == 0, outcome.output
    assert "1 of 2 variant test(s) found" in outcome.stdout
    assert f"unreadable, neither found nor absent (1 total): {_SSF}:rs7412" in outcome.stdout


def test_a_neighbouring_line_with_other_alleles_is_not_an_absence(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    # rs7412 moved one base right of the file's line: only the line one base before the module's start.
    _set_alt(spec, "rs7412", "T", position="44908823")
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.other_alleles == [f"{_SSF}:rs7412"]


def test_a_neg_log10_p_value_gives_the_number_and_no_verbatim_text() -> None:
    header, *lines = _cut("GCST90448601_cut.tsv").split(b"\n")
    layout = _layout(header.replace(b"\tp_value\t", b"\tneg_log_10_p_value\t"))
    cells = lines[0].decode().split("\t")
    cells[layout.neg_log10_p or 0] = "2.5"
    row, underflowed = _build_row(cells, layout, accession=_SSF, variant_key="rs143031236")
    assert row.p_value is None and row.p_value_num == pytest.approx(10**-2.5) and not underflowed
    cells[layout.neg_log10_p or 0] = "400"
    row, underflowed = _build_row(cells, layout, accession=_SSF, variant_key="rs143031236")
    assert row.p_value_num is None and underflowed


def test_a_range_ending_one_byte_into_a_block_is_a_cut_off_block() -> None:
    assert _try_member(b"\x1f", 0) is None and _try_member(b"", 0) is None


# ── merging and the rows the format cannot hold ─────────────────────────────────────────────────


def test_a_rerun_keeps_the_table_and_adds_nothing(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    before = (spec / "gwas_summary_stats.csv").read_bytes()
    enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert (spec / "gwas_summary_stats.csv").read_bytes() == before


def test_a_line_the_format_cannot_hold_is_counted_and_withheld(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    text = _cut("GCST90448601_cut.tsv").decode()
    text = text.replace("\t0.042693\t0.07402867904919352\t", "\t1.042693\t0.0\t")
    text = text.replace("0.05639492195856707", "0.0")
    files = {f"{_SSF}.h.tsv.gz": gzip.compress(text.encode())}
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
    with caplog.at_level(logging.WARNING):
        result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.withheld == {"effect_allele_frequency": 1}
    [row] = result.rows
    assert row.variant_key == "rs429358" and row.p_value == "0.0" and row.p_value_num is None
    assert result.p_value_underflows == 1
    assert "withheld 1 matched line(s) whose cells the format cannot hold" in caplog.text
    assert "withheld p_value_num on 1 row(s)" in caplog.text


def test_a_line_naming_one_allele_twice_is_counted_and_the_rest_written(tmp_path: Path) -> None:
    # A second line at rs7412's place, its alleles one base named twice: the format refuses the pair.
    real = b"19\t44908822\tT\tC\t-0.024612\t0.0137771\t0.042693\t0.07402867904919352\t19_44908822_C_T\trs7412\tlo\t10\r\n"
    one = real.replace(b"\tT\tC\t", b"\tC\tc\t").replace(b"_C_T\t", b"_C_C\t")
    text = _cut("GCST90448601_cut.tsv")
    assert real in text
    text = text.replace(real, real + one)
    data, voffset = _bgzf(text, 512)
    indexed = {f"{_SSF}.h.tsv.gz": data, f"{_SSF}.h.tsv.gz.tbi": _tabix(text, voffset)}
    streamed = {f"{_SSF}.h.tsv.gz": gzip.compress(text)}
    for name, files in (("indexed", indexed), ("streamed", streamed)):
        spec = _spec(tmp_path / name)
        host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
        result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
        assert result.read == {_SSF: name} and result.withheld == {"equal alleles": 1}
        assert result.found == [f"{_SSF}:rs429358", f"{_SSF}:rs7412"]
        assert {(r.variant_key, r.effect_allele, r.other_allele) for r in _table(spec)} == {
            ("rs429358", "C", "T"),
            ("rs7412", "T", "C"),
        }


def test_a_one_allele_line_a_base_away_or_with_no_alleles_is_not_counted(tmp_path: Path) -> None:
    # One base before rs7412, inside its window: another variant's line, ignored like any neighbour. And
    # a line at its own place stating no allele is no "equal" pair.
    real = b"19\t44908822\tT\tC\t-0.024612\t0.0137771\t0.042693\t0.07402867904919352\t19_44908822_C_T\trs7412\tlo\t10\r\n"
    before = real.replace(b"\t44908822\tT\tC\t", b"\t44908821\tG\tG\t").replace(b"\trs7412\t", b"\trs1\t")
    absent = real.replace(b"\tT\tC\t", b"\tNA\tNA\t")
    text = _cut("GCST90448601_cut.tsv")
    text = text.replace(real, before + real + absent)
    files = {f"{_SSF}.h.tsv.gz": gzip.compress(text)}
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files})
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host), mode="strict")
    assert result.withheld == {} and result.found == [f"{_SSF}:rs429358", f"{_SSF}:rs7412"]


def test_an_rsid_cell_is_folded_and_one_that_is_not_an_rsid_withholds_its_line(tmp_path: Path) -> None:
    text = _cut("GCST90448601_cut.tsv").replace(b"\trs429358\t", b"\tRS429358\t")
    text = text.replace(b"\trs7412\t", b"\trs7412x\t")
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: {f"{_SSF}.h.tsv.gz": gzip.compress(text)}})
    result = enrich_gwas_summary_stats(spec, [_SSF], client=_client(host))
    assert result.withheld == {"rsid": 1}
    assert [(r.variant_key, r.rsid) for r in _table(spec)] == [("rs429358", "rs429358")]
    with pytest.raises(SummaryStatsError, match="rsid 1"):
        enrich_gwas_summary_stats(_spec(tmp_path / "strict"), [_SSF], client=_client(host), mode="strict")


def test_the_cli_names_what_it_wrote(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    monkeypatch.setattr("just_dna_enricher.gwas_sumstats.SummaryStatsClient", lambda: _client(host))
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(spec), "--study", _SSF])
    assert outcome.exit_code == 0, outcome.output
    assert f"studies read: {_SSF} (indexed)" in outcome.output and "gwas_summary_stats.csv" in outcome.output


def test_cli_caps_read_studies_with_their_methods(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Serve the same indexed cut for several accessions, alongside the streamed legacy file.
    studies = [f"GCST9{index:07}" for index in range(1, DETAIL_LIMIT + 2)]
    host = _Host(
        {**{s: _record(_SSF, accession_id=s) for s in studies}, _LEGACY: _record(_LEGACY)},
        {_SSF: _ssf_files(), _LEGACY: _legacy_files()},
    )
    monkeypatch.setattr("just_dna_enricher.gwas_sumstats.SummaryStatsClient", lambda: _client(host))
    args = [arg for study in reversed(host.records) for arg in ("--study", study)]
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(_spec(tmp_path)), *args])
    assert outcome.exit_code == 0, outcome.output
    shown = examples([f"{_LEGACY} (streamed)"] + [f"{s} (indexed)" for s in studies])
    assert f"studies read: {shown} ({len(host.records)} total);" in outcome.stdout
    assert "not read, so not asked" not in outcome.stderr


def test_cli_caps_unread_studies_per_reason(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    missing = [f"GCST{index:06}" for index in range(1, DETAIL_LIMIT + 2)]
    host = _Host({_SSF: _record(_LEGACY), **dict.fromkeys(missing, 404)}, {})
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, host.records, client=_client(host), write=False)
    monkeypatch.setattr("just_dna_enricher.gwas_sumstats.SummaryStatsClient", lambda: _client(host))
    args = [arg for study in reversed(host.records) for arg in ("--study", study)]
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(spec), *args])
    assert outcome.exit_code == 0, outcome.output
    lines = [line.strip() for line in outcome.stderr.splitlines() if "not read, so not asked" in line]
    assert "studies read: none (0 total)" in outcome.stdout
    assert lines == [
        f"not read, so not asked: {reason} ({len(group)} of {len(host.records)} unread): "
        + examples([f"{s}: {result.unread[s]}" for s in group])
        for reason, group in (("mismatch", [_SSF]), ("no_study", missing))
    ]


# ── live, one per layout ────────────────────────────────────────────────────────────────────────


@pytest.mark.network
@pytest.mark.parametrize(
    "example,study,key,method",
    [
        ("apoe_epsilon", _SSF, "rs429358", "indexed"),
        ("hfe_hemochromatosis", _LEGACY, "rs1800562", "streamed"),
    ],
    ids=["gwas-ssf-indexed", "legacy-streamed"],
)
def test_live_study(tmp_path: Path, example: str, study: str, key: str, method: str) -> None:
    spec = _spec(tmp_path, example)
    result = enrich_gwas_summary_stats(spec, [study])
    assert result.read == {study: method}, result.unread
    assert f"{study}:{key}" in result.found
    terms = _sources(spec)[f"gwas_catalog:{study}"]
    assert terms.license_url is not None and terms.layer == "gwas_effect"
    if method == "indexed":
        assert result.bytes_read < 5_000_000


def test_a_flipped_legacy_line_is_read_in_its_harmonised_orientation() -> None:
    """rs2476601 in GCST003044 was submitted as effect A (beta -0.18506) and harmonised to effect G."""
    header, *lines = _cut("GCST003044_cut.tsv").split(b"\n")
    layout = _layout(header)
    cells = next(c for line in lines if (c := line.decode().split("\t"))[1] == "rs2476601")
    named = dict(zip(header.decode().split("\t"), cells, strict=True))
    assert named["effect_allele"] != named["hm_effect_allele"]
    row, underflowed = _build_row(cells, layout, accession=_LEGACY, variant_key="rs2476601")
    assert (row.effect_allele, row.other_allele) == (named["hm_effect_allele"], named["hm_other_allele"])
    assert row.beta == float(named["hm_beta"]) == -float(named["beta"])
    assert row.effect_allele_frequency == float(named["hm_effect_allele_frequency"]) and not underflowed


def test_unread_reasons_are_closed_and_default_empty() -> None:
    assert SummaryStatsResult().unread_reasons == {}
    with pytest.raises(ValueError, match="unread_reasons"):
        SummaryStatsResult(unread_reasons={_SSF: "absent"})
    assert SummaryStatsResult(unread_reasons={_SSF: "too-large"}).unread_reasons == {_SSF: "too_large"}


@pytest.mark.parametrize("missing", ["folder", "file", "multiple"])
def test_unpublished_and_ambiguous_are_distinct(tmp_path: Path, missing: str) -> None:
    record = _record(_SSF, full_summary_stats=None) if missing == "folder" else _record(_SSF)
    files = {**_legacy_files(), **_ssf_files()} if missing == "multiple" else {}
    host = _Host({_SSF: record}, {_SSF: files})
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host))
    assert result.unread_reasons == {_SSF: "mismatch" if missing == "multiple" else "not_published"}
    assert set(result.unread) == set(result.unread_reasons) and not result.not_in_study


@pytest.mark.parametrize(
    "site,missing,unsatisfiable",
    [
        ("record", "no_study", "unreachable"),
        ("listing", "not_published", "unreachable"),
        ("index", "mismatch", "unreachable"),
        ("head", "mismatch", "mismatch"),
        ("block", "mismatch", "unreachable"),
        ("stream", "mismatch", "unreachable"),
        ("resume", "mismatch", "unreachable"),
    ],
)
@pytest.mark.parametrize(
    "status,reason",
    [
        (400, "refused"),
        (403, "refused"),
        (404, None),
        (408, "unreachable"),
        (410, "retired"),
        (416, None),
        (429, "unreachable"),
        (503, "unreachable"),
    ],
)
def test_unread_reason_by_request(
    tmp_path: Path, site: str, missing: str, unsatisfiable: str, status: int, reason: str | None
) -> None:
    files = _ssf_files(indexed=site not in {"stream", "resume"})
    break_after = len(files[f"{_SSF}.h.tsv.gz"]) // 3 if site == "resume" else None
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files}, break_after=break_after)
    attempts = 0

    def answer(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        path = request.url.path
        wanted = request.headers.get("Range")
        if path.endswith(f"/studies/{_SSF}"):
            asked = "record"
        elif path.endswith("/harmonised/"):
            asked = "listing"
        elif path.endswith(".tbi"):
            asked = "index"
        elif wanted is None:
            asked = "stream"
        elif wanted.endswith("-"):
            asked = "resume"
        else:
            asked = "head" if wanted.startswith("bytes=0-") else "block"
        if asked != site:
            return host(request)
        attempts += 1
        return httpx.Response(status)

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(answer))
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, [_SSF], client=client)
    expected = {404: missing, 416: unsatisfiable}.get(status, reason)
    assert result.unread_reasons == {_SSF: expected}
    assert set(result.unread) == set(result.unread_reasons) and not result.not_in_study
    if status in {408, 416}:
        assert attempts == 1
        with pytest.raises(SummaryStatsUnavailable) as refused:
            enrich_gwas_summary_stats(spec, [_SSF], mode="strict", client=client)
        assert type(refused.value) is SummaryStatsUnavailable
    if site == "record" and status == 404:
        assert "The accession may be mistyped or the study may have been withdrawn" in result.unread[_SSF]


def test_unreadable_range_does_not_establish_an_empty_file(tmp_path: Path) -> None:
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})

    def answer(request: httpx.Request) -> httpx.Response:
        if "Range" in request.headers:
            request.headers["Range"] = "bytes=0-invalid"
            return httpx.Response(416)
        return host(request)

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(answer))
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=client)
    assert result.unread_reasons == {_SSF: "unreachable"}


@pytest.mark.parametrize("change", ["size", "etag"])
def test_file_changed_between_ranges_is_unreachable(tmp_path: Path, change: str) -> None:
    files = _ssf_files()
    host = _Host({_SSF: _record(_SSF), _LEGACY: 503}, {_SSF: files})

    def answer(request: httpx.Request) -> httpx.Response:
        response = host(request)
        if response.status_code == 206 and not request.headers["Range"].startswith("bytes=0-"):
            if change == "etag":
                response.headers["ETag"] = '"two"'
            else:
                interval, total = response.headers["Content-Range"].split("/")
                response.headers["Content-Range"] = f"{interval}/{int(total) + 1}"
        return response

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(answer))
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, [_SSF], client=client)
    assert "changed while it was read" in result.unread[_SSF]
    assert result.unread_reasons == {_SSF: "unreachable"}
    with pytest.raises(SummaryStatsError) as refused:
        enrich_gwas_summary_stats(spec, host.records, mode="strict", client=client)
    assert type(refused.value) is SummaryStatsError


def test_a_stream_ending_inside_a_gzip_member_is_a_mismatch(tmp_path: Path) -> None:
    files = {name: body[:-1] for name, body in _legacy_files().items()}
    host = _Host({_LEGACY: _record(_LEGACY)}, {_LEGACY: files})
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_LEGACY], client=_client(host))
    assert "ends inside a gzip member" in result.unread[_LEGACY]
    assert result.unread_reasons == {_LEGACY: "mismatch"}


@pytest.mark.parametrize("second", [410, 503, 404, 403])
def test_strict_raises_unavailable_only_for_could_not_ask(tmp_path: Path, second: int) -> None:
    spec = _spec(tmp_path)
    host = _Host({_SSF: 503, _LEGACY: second}, {})
    with pytest.raises(SummaryStatsError) as refused:
        enrich_gwas_summary_stats(spec, host.records, mode="strict", client=_client(host))
    expected = SummaryStatsError if second == 404 else SummaryStatsUnavailable
    assert type(refused.value) is expected
    if expected is SummaryStatsUnavailable:
        assert isinstance(refused.value.__cause__, SummaryStatsUnavailable)
    assert not (spec / "gwas_summary_stats.csv").exists()


@pytest.mark.parametrize("option", ["--run-seconds", "--study-seconds"])
def test_cli_deadline_stops_retries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, option: str) -> None:
    now = [0.0]
    monkeypatch.setattr(gwas_sumstats, "monotonic", lambda: now[0], raising=False)
    host = _Host({_SSF: 503}, {})

    def slow(request: httpx.Request) -> httpx.Response:
        assert request.extensions["timeout"]["read"] <= 1
        now[0] += 1
        return host(request)

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(slow))
    monkeypatch.setattr(gwas_sumstats, "SummaryStatsClient", lambda: client)
    result = CliRunner().invoke(
        app, ["gwas-summary-stats", str(_spec(tmp_path)), "--study", _SSF, option, "1"]
    )
    assert result.exit_code == 0, result.output
    assert "time limit" in result.output and host.asked == [f"{_API}/studies/{_SSF}"]


@pytest.mark.parametrize("value", [0, -1, float("inf"), float("nan")])
@pytest.mark.parametrize("option", ["study_seconds", "run_seconds"])
def test_deadline_must_be_finite_and_positive(tmp_path: Path, option: str, value: float) -> None:
    host = _Host({}, {})
    with pytest.raises(SummaryStatsError, match="finite and positive"):
        enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=_client(host), **{option: value})
    assert not host.asked


@pytest.mark.parametrize("indexed", [False, True])
@pytest.mark.parametrize("interrupt", ["study", "run", "stop"])
def test_interrupted_body_drops_only_unfinished_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, interrupt: str, indexed: bool
) -> None:
    now = [0.0]
    monkeypatch.setattr(gwas_sumstats, "monotonic", lambda: now[0], raising=False)
    stop = threading.Event()
    files = _ssf_files(indexed=indexed)
    host = _Host({_SSF: _record(_SSF), _LEGACY: _record(_LEGACY)}, {_SSF: files, _LEGACY: _legacy_files()})
    closed = []

    class _Slow(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield body[:1]
            if interrupt == "stop":
                stop.set()
            else:
                now[0] += 2
            yield body[1:]
            pytest.fail("read past the interrupted chunk")

        def close(self) -> None:
            closed.append(True)

    target = f"{_SSF}.h.tsv.gz" + (".tbi" if indexed else "")
    body = files[target]

    def slow(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(target):
            return httpx.Response(200, stream=_Slow())
        return host(request)

    spec = _spec(tmp_path)
    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(slow))
    result = enrich_gwas_summary_stats(
        spec,
        [_SSF, _LEGACY],
        client=client,
        stop=stop,
        run_seconds=2 if interrupt == "run" else 10,
        study_seconds=2 if interrupt == "study" else 10,
    )
    expected = {_SSF} if interrupt == "study" else {_SSF, _LEGACY}
    assert result.unread_reasons == dict.fromkeys(expected, "time_limit")
    assert set(result.unread) == expected and closed == [True]
    assert ("stopped" if interrupt == "stop" else "time limit") in result.unread[_SSF]
    if _LEGACY in expected:
        assert result.unread[_LEGACY].startswith("not asked:")
    assert set(result.read) == set(host.records) - expected
    assert (f"{_API}/studies/{_LEGACY}" in host.asked) == (interrupt == "study")
    assert not result.found and not any(key.startswith(_SSF) for key in result.not_in_study)
    assert not (spec / "gwas_summary_stats.csv").exists()


def test_run_deadline_keeps_finished_study_and_licence_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [0.0]
    monkeypatch.setattr(gwas_sumstats, "monotonic", lambda: now[0], raising=False)
    host = _Host({_SSF: _record(_SSF), _LEGACY: _record(_LEGACY)}, {_SSF: _ssf_files()})

    def slow(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(_LEGACY):
            now[0] += 1
        return host(request)

    spec = _spec(tmp_path)
    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(slow))
    result = enrich_gwas_summary_stats(spec, host.records, client=client, run_seconds=1)
    assert result.unread_reasons == {_LEGACY: "time_limit"}
    assert {row.study_accession for row in _table(spec)} == set(result.read) == {_SSF}
    assert f"gwas_catalog:{_SSF}" in _sources(spec) and f"gwas_catalog:{_LEGACY}" not in _sources(spec)


def test_stop_before_first_request_and_reuse_client(tmp_path: Path) -> None:
    spec = _spec(tmp_path)
    stop = threading.Event()
    stop.set()
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files()})
    client = _client(host)
    with pytest.raises(SummaryStatsError, match="stopped") as refused:
        enrich_gwas_summary_stats(spec, [_SSF], client=client, stop=stop, mode="strict")
    assert type(refused.value) is SummaryStatsError and not host.asked
    assert enrich_gwas_summary_stats(spec, [_SSF], client=client).read == {_SSF: "indexed"}


@pytest.mark.parametrize("stream", [False, True])
def test_stop_before_redirect_never_follows_it(tmp_path: Path, stream: bool) -> None:
    stop = threading.Event()
    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files(indexed=False)})

    def redirect(request: httpx.Request) -> httpx.Response:
        assert not stop.is_set(), "the redirect started another request after stop"
        if stream and not request.url.path.endswith(".h.tsv.gz"):
            return host(request)
        stop.set()
        return httpx.Response(302, headers={"Location": "/moved"})

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(redirect))
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=client, stop=stop)
    assert result.unread_reasons == {_SSF: "time_limit"}


def test_a_retry_wait_is_interruptible(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gwas_sumstats, "monotonic", lambda: 0.0)

    class _StopDuringWait(threading.Event):
        def wait(self, timeout: float | None = None) -> bool:
            assert timeout is not None and 0 < timeout <= 0.25
            self.set()
            return True

    host = _Host({_SSF: 503}, {})
    result = enrich_gwas_summary_stats(
        _spec(tmp_path), [_SSF], client=_client(host), study_seconds=0.25, stop=_StopDuringWait()
    )
    assert result.unread_reasons == {_SSF: "time_limit"}
    assert host.asked == [f"{_API}/studies/{_SSF}"]


def test_injected_client_with_014_signatures_still_reads_and_stops(tmp_path: Path) -> None:
    stop = threading.Event()

    class _ExistingClient(SummaryStatsClient):
        def study(self, accession: str) -> gwas_sumstats.StudyRecord:
            return super().study(accession)

        def harmonised_files(self, folder: str) -> list[str] | None:
            return super().harmonised_files(folder)

        def iter_bytes(self, url: str, limit: int) -> Iterator[bytes]:
            for piece in super().iter_bytes(url, limit):
                yield piece
                stop.set()
                yield piece
                pytest.fail("continued reading after the caller stopped")

    host = _Host({_SSF: _record(_SSF)}, {_SSF: _ssf_files(indexed=False)})
    client = _ExistingClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(host))
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=client, stop=stop)
    assert result.unread_reasons == {_SSF: "time_limit"} and not result.rows


def test_a_refused_line_beside_an_outage_is_a_mixed_refusal(tmp_path: Path) -> None:
    text = _cut("GCST90448601_cut.tsv").replace(b"\trs7412\t", b"\trs7412x\t")
    host = _Host({_SSF: _record(_SSF), _LEGACY: 503}, {_SSF: {f"{_SSF}.h.tsv.gz": gzip.compress(text)}})
    spec = _spec(tmp_path)
    before = _sources(spec)
    with pytest.raises(SummaryStatsError, match="rsid 1") as refused:
        enrich_gwas_summary_stats(spec, host.records, mode="strict", client=_client(host))
    assert type(refused.value) is SummaryStatsError
    assert _sources(spec) == before and not (spec / "gwas_summary_stats.csv").exists()


def test_unread_messages_have_a_total_and_examples_but_the_maps_are_whole(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    studies = [f"GCST{index:06}" for index in range(1, DETAIL_LIMIT + 2)]
    host = _Host({studies[0]: 410}, {})
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, studies, client=_client(host))
    assert set(result.unread) == set(result.unread_reasons) == set(studies)
    with pytest.raises(SummaryStatsUnavailable) as refused:
        enrich_gwas_summary_stats(spec, studies, client=_client(host), mode="strict")
    for text in (str(refused.value), caplog.text):
        assert f"{len(studies)} study(ies)" in text and studies[0] in text
        assert studies[-1] not in text and "and 1 more" in text


def test_break_after_deadline_cannot_reopen_the_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = [0.0]
    monkeypatch.setattr(gwas_sumstats, "monotonic", lambda: now[0])
    files = _ssf_files(indexed=False)
    host = _Host({_SSF: _record(_SSF)}, {_SSF: files})

    class _BreakLate(httpx.SyncByteStream):
        def __iter__(self) -> Iterator[bytes]:
            yield files[f"{_SSF}.h.tsv.gz"][:1]
            now[0] += 1
            raise httpx.RemoteProtocolError("peer closed connection")

    def serve(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(".h.tsv.gz"):
            assert "Range" not in request.headers
            return httpx.Response(200, stream=_BreakLate())
        return host(request)

    client = SummaryStatsClient(endpoint=_API, gate=PacingGate(0), transport=httpx.MockTransport(serve))
    result = enrich_gwas_summary_stats(_spec(tmp_path), [_SSF], client=client, study_seconds=1)
    assert result.unread_reasons == {_SSF: "time_limit"}


def test_a_later_outage_does_not_hide_a_retired_file_in_strict_mode(tmp_path: Path) -> None:
    host = _Host({_SSF: _record(_SSF), _LEGACY: 503}, {}, gone=True)
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, host.records, client=_client(host))
    assert result.unread_reasons == {_SSF: "retired", _LEGACY: "unreachable"}
    with pytest.raises(SummaryStatsUnavailable) as refused:
        enrich_gwas_summary_stats(spec, host.records, client=_client(host), mode="strict")
    assert could_not_ask_reason(refused.value) == "retired"


def test_malformed_accessions_are_refused_capped_with_their_total(tmp_path: Path) -> None:
    # RM713's residual: the refusal listed every malformed accession.
    bad = [f"study-{index}" for index in range(DETAIL_LIMIT + 3)]
    with pytest.raises(SummaryStatsError) as refused:
        enrich_gwas_summary_stats(_spec(tmp_path), [_SSF, *bad], client=_client(_Host({}, {})), write=False)
    assert str(refused.value) == f"not a GWAS Catalog study accession ({len(bad)} total): {examples(bad)}"


def test_cli_variant_lists_state_their_totals(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # RM713's residual: each variant list showed capped examples without its total.
    host = _Host(
        {_SSF: _record(_SSF), _LEGACY: _record(_LEGACY)}, {_SSF: _ssf_files(), _LEGACY: _legacy_files()}
    )
    spec = _spec(tmp_path)
    result = enrich_gwas_summary_stats(spec, host.records, client=_client(host), write=False)
    monkeypatch.setattr("just_dna_enricher.gwas_sumstats.SummaryStatsClient", lambda: _client(host))
    args = [arg for study in host.records for arg in ("--study", study)]
    outcome = CliRunner().invoke(app, ["gwas-summary-stats", str(spec), *args])
    assert outcome.exit_code == 0, outcome.output
    lists = {
        "not in the study (never 'no effect')": result.not_in_study,
        "position present with other alleles only": result.other_alleles,
        "not asked, resolved off GRCh38": result.off_build,
        "not asked, no GRCh38 position and allele in resolution.csv": result.unplaced,
    }
    shown = {label: keys for label, keys in lists.items() if keys}
    assert shown, "the fixture must leave at least one variant list non-empty"
    for label, keys in shown.items():
        assert f"  {label} ({len(keys)} total): {examples(keys)}" in outcome.stdout
