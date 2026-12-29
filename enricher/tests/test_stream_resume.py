"""RM690: cut the Catalog's local TSV stream, then answer the retry through HTTPX without sockets."""

import gzip
import hashlib
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from just_dna_enricher import net
from just_dna_enricher.gwas_catalog_build import (
    GWAS_CATALOG_RELEASES_URL,
    GwasCatalogBuildError,
    download_gwas_catalog_file,
)

_SOURCE = Path(__file__).resolve().parents[2] / "assets/gwas_catalog_slice/gwas-catalog-ancestry.tsv"
_URL = f"{GWAS_CATALOG_RELEASES_URL}/2026/11/19/{_SOURCE.name}"
_DATE = "Thu, 19 Nov 2026 00:00:00 GMT"


class _Cut(httpx.SyncByteStream):
    def __init__(self, chunk: bytes) -> None:
        self.chunk = chunk

    def __iter__(self) -> Iterator[bytes]:
        yield self.chunk
        raise httpx.RemoteProtocolError("peer closed connection mid-body")


_Exchange = tuple[list[httpx.Request], list[httpx.Response]]


@pytest.fixture
def requests_made(monkeypatch: pytest.MonkeyPatch) -> Iterator[_Exchange]:
    """Record each request and serve the corresponding response queued by the test."""
    requests: list[httpx.Request] = []
    replies: list[httpx.Response] = []

    def serve(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return replies.pop(0)

    monkeypatch.setenv(net.RETRY_ATTEMPTS_ENV, "3")
    monkeypatch.setattr(net, "wait_exponential_jitter", lambda **kw: lambda _state: 0)
    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        monkeypatch.setattr(httpx, "stream", client.stream)
        yield requests, replies


@pytest.mark.parametrize(
    "answer",
    [
        "resume",
        "wrong start",
        "full",
        "omitted tag",
        "changed tag",
        "changed date",
        "wrong size",
        "malformed",
        "204",
        "416",
    ],
)
def test_only_a_matching_suffix_extends_the_file_and_digest(
    tmp_path: Path, requests_made: _Exchange, answer: str
) -> None:
    requests, replies = requests_made
    body = _SOURCE.read_bytes()
    cut = len(body) // 3
    original = {"ETag": '"one"', "Last-Modified": _DATE, "Content-Length": str(len(body))}
    replies.append(httpx.Response(200, headers=original, stream=_Cut(body[:cut])))
    if answer in {"204", "416"}:
        replies.append(httpx.Response(int(answer)))
    elif answer != "full":
        start = cut + 1 if answer == "wrong start" else cut
        size = len(body) + 1 if answer == "wrong size" else len(body)
        headers = {"ETag": '"one"', "Content-Range": f"bytes {start}-{size - 1}/{size}"}
        if answer == "omitted tag":
            # RM738: a host ignoring If-Range over a file changed at the same length says no more than this.
            del headers["ETag"]
        elif answer == "changed tag":
            headers["ETag"] = '"two"'
        elif answer == "changed date":
            headers["Last-Modified"] = "Fri, 20 Nov 2026 00:00:00 GMT"
        elif answer == "malformed":
            headers["Content-Range"] = f"bytes {cut}-" + "9" * 5000 + f"/{len(body)}"
        replies.append(httpx.Response(206, headers=headers, content=body[start:]))

    # A shorter replacement exposes both a stale prefix and a tail left by a rewind without truncation.
    expected = body if answer == "resume" else body.splitlines(keepends=True)[0]
    if answer != "resume":
        replies.append(httpx.Response(200, headers={"ETag": '"two"'}, content=expected))
    dest = tmp_path / _SOURCE.name
    result = download_gwas_catalog_file(dest, _URL)
    assert requests[1].headers.get("Range") == f"bytes={cut}-"
    assert requests[1].headers.get("If-Range") == original["ETag"]
    assert all(r.headers["Accept-Encoding"] == "identity" for r in requests)
    assert all("Range" not in r.headers and "If-Range" not in r.headers for r in requests[:1] + requests[2:])
    assert not replies
    assert dest.read_bytes() == expected
    assert result.sha256 == hashlib.sha256(expected).hexdigest()
    assert result.etag == ('"one"' if answer == "resume" else '"two"')
    assert result.last_modified == (_DATE if answer == "resume" else None)
    assert set(tmp_path.iterdir()) == {dest}


def test_date_validator_and_offset_survive_a_second_cut(tmp_path: Path, requests_made: _Exchange) -> None:
    requests, replies = requests_made
    body = _SOURCE.read_bytes()
    first, second = len(body) // 3, len(body) // 2
    replies.append(httpx.Response(200, headers={"Last-Modified": _DATE}, stream=_Cut(body[:first])))
    for offset, stream in [(first, _Cut(body[first:second])), (second, httpx.ByteStream(body[second:]))]:
        headers = {"Content-Range": f"bytes {offset}-{len(body) - 1}/{len(body)}"}
        replies.append(httpx.Response(206, stream=stream, headers=headers))
    result = download_gwas_catalog_file(tmp_path / _SOURCE.name, _URL)
    assert [(r.headers.get("Range"), r.headers.get("If-Range")) for r in requests[1:]] == [
        (f"bytes={offset}-", _DATE) for offset in (first, second)
    ]
    assert result.last_modified == _DATE
    assert result.path.read_bytes() == body
    assert result.sha256 == hashlib.sha256(body).hexdigest()


@pytest.mark.parametrize("case", ["unlabelled", "weak", "encoded", "empty"])
def test_no_range_without_a_validator_and_a_wire_offset(
    tmp_path: Path, requests_made: _Exchange, case: str
) -> None:
    requests, replies = requests_made
    body = _SOURCE.read_bytes()
    part = body[: len(body) // 2]
    headers = {"ETag": '"one"'}
    if case == "unlabelled":
        headers.clear()
    elif case == "weak":
        headers["ETag"] = 'W/"one"'
    elif case == "encoded":
        headers["Content-Encoding"] = "gzip"
        part = gzip.compress(part)
    else:
        part = b""
    replies.extend(
        [httpx.Response(200, headers=headers, stream=_Cut(part)), httpx.Response(200, content=body)]
    )
    result = download_gwas_catalog_file(tmp_path / _SOURCE.name, _URL)
    assert all("Range" not in r.headers and "If-Range" not in r.headers for r in requests)
    assert result.path.read_bytes() == body
    assert result.sha256 == hashlib.sha256(body).hexdigest()


@pytest.mark.parametrize("failure", ["cut", "short", "unsolicited"])
def test_catalog_give_up_names_the_local_route_and_keeps_the_good_copy(
    tmp_path: Path, requests_made: _Exchange, failure: str
) -> None:
    requests, replies = requests_made
    body = _SOURCE.read_bytes()
    dest = tmp_path / _SOURCE.name
    dest.write_bytes(body)
    cut = len(body) // 2
    if failure != "unsolicited":
        replies.append(httpx.Response(200, headers={"ETag": '"one"'}, stream=_Cut(body[:cut])))
    for _ in range(3 - len(replies)):
        headers = {"ETag": '"one"', "Content-Range": f"bytes {cut}-{len(body) - 1}/{len(body)}"}
        if failure == "cut":
            replies.append(httpx.Response(206, headers=headers, stream=_Cut(b"")))
        else:
            replies.append(httpx.Response(206, headers=headers, content=body[cut:-1]))
            cut = len(body) - 1
    with pytest.raises(GwasCatalogBuildError) as caught:
        download_gwas_catalog_file(dest, _URL)
    assert "--source <release folder>" in str(caught.value)
    assert isinstance(caught.value.__cause__, httpx.RemoteProtocolError)
    if failure == "unsolicited":
        assert "unsolicited partial response" in str(caught.value)
    if failure == "short":
        assert "incomplete byte range" in str(caught.value)
    assert len(requests) == 3
    assert dest.read_bytes() == body
    assert set(tmp_path.iterdir()) == {dest}
