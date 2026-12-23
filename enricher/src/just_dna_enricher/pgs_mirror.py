"""The public just-prs mirror. Pin a dataset revision before streaming one score."""

from datetime import date, datetime
from pathlib import Path

import httpx
from huggingface_hub.constants import ENDPOINT
from pydantic import BaseModel, Field
from tenacity import retry, retry_if_exception_type

from just_dna_enricher.caches import LANES_BY_NAME
from just_dna_enricher.net import (
    GONE,
    EndpointRetired,
    _jittered_backoff,
    _log_give_up,
    _log_retry,
    attempt_floor,
    retired_message,
)
from just_dna_enricher.pgs import PgsCatalogError


class PgsMirrorUnavailable(PgsCatalogError):
    """The mirror could not answer."""


class PgsMirrorRetired(PgsMirrorUnavailable, EndpointRetired):
    """The mirror retired this route."""


class _Revision(BaseModel):
    sha: str = Field(pattern=r"^[a-zA-Z0-9]+$")
    modified: datetime = Field(alias="lastModified")


class PgsMirrorClient:
    """A read-only Hub client with one injectable transport for both requests."""

    def __init__(self, *, transport: httpx.BaseTransport | None = None) -> None:
        self._transport = transport
        self._repo = LANES_BY_NAME["pgs"].mirror_repo

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    def _request(self, path: str, *, target: Path | None) -> bytes:
        with (
            httpx.Client(transport=self._transport, timeout=30, follow_redirects=True) as client,
            client.stream("GET", f"{ENDPOINT}/{path}") as response,
        ):
            status = response.status_code
            if status >= 500 or status == 429:
                raise httpx.ReadError(f"{path} answered {status}", request=response.request)
            if status == GONE:
                response.read()
                raise PgsMirrorRetired(retired_message("The PGS mirror", response))
            if status == 404 and target is not None:
                raise PgsCatalogError(f"PGS mirror has no file at {path}")
            if status != 200:
                raise PgsMirrorUnavailable(f"PGS mirror unavailable: {path} answered {status}")
            if target is None:
                return response.read()
            with target.open("wb") as stream:
                for block in response.iter_bytes():
                    stream.write(block)
            return b""

    def _get(self, path: str, *, target: Path | None = None) -> bytes:
        try:
            return self._request(path, target=target)
        except (httpx.HTTPError, OSError) as exc:
            raise PgsMirrorUnavailable(f"PGS mirror unavailable: {exc}") from exc

    def revision(self) -> tuple[str, date]:
        """Return the revision and date of one dataset response."""
        if self._repo is None:
            raise PgsMirrorUnavailable("PGS mirror unavailable: no repository configured")
        raw = self._get(f"api/datasets/{self._repo}")
        try:
            info = _Revision.model_validate_json(raw)
        except ValueError as exc:
            raise PgsMirrorUnavailable("undated or unpinned PGS mirror") from exc
        return info.sha, info.modified.date()

    def fetch(self, score: str, build: str, *, folder: Path) -> tuple[Path, date]:
        """Download to a caller-owned temporary directory, using the dated revision."""
        revision, modified = self.revision()
        filename = f"{score}_hmPOS_{build}.parquet"
        target = folder / filename
        self._get(f"datasets/{self._repo}/resolve/{revision}/data/scores/{filename}", target=target)
        return target, modified
