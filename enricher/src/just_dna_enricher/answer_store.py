"""Per-host persistence of subject answers under the release the remote service states."""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import closing, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from itertools import batched
from pathlib import Path

from just_dna_enricher._once import Once
from just_dna_enricher.locations import ANSWER_STORE_FILENAME, answer_store_path

#: Reports store failures and release probes that fall back to live lookups.
logger = logging.getLogger(__name__)


_BUSY_ATTEMPTS = 2
"""SQLite attempts per access, including the first. HTTP retry settings govern remote services."""


def _busy(exc: Exception) -> bool:
    if not isinstance(exc, sqlite3.Error):
        return False
    code = getattr(exc, "sqlite_errorcode", 0)
    return code & 0xFF == sqlite3.SQLITE_BUSY or str(exc).lower() == "database is locked"


class AnswerStore:
    """A lazy SQLite file. Each operation owns its connection and each batch write one transaction."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        self._ready = False
        self._failed = False

    def _access[T](self, operation: Callable[[sqlite3.Connection], T], fallback: T) -> T:
        for attempt in range(_BUSY_ATTEMPTS):
            with self._lock:
                if self._failed:
                    return fallback
                ready = self._ready
            try:
                path = self.path
                if path.is_dir():
                    path = path / ANSWER_STORE_FILENAME
                if not ready:
                    path.parent.mkdir(parents=True, exist_ok=True)
                with closing(sqlite3.connect(path, timeout=15)) as db:
                    if not ready:
                        self._initialize(db)
                        with self._lock:
                            self._ready = True
                    with db:
                        return operation(db)
            except (OSError, sqlite3.Error, ValueError) as exc:
                if _busy(exc) and attempt + 1 < _BUSY_ATTEMPTS:
                    time.sleep(0.05)
                    continue
                with self._lock:
                    if self._failed:
                        return fallback
                    self._failed = True
                logger.warning("Answer store %s unavailable (%s). Continuing live.", self.path, exc)
                break
        return fallback

    @staticmethod
    def _initialize(db: sqlite3.Connection) -> None:
        # Two first openers can both hold a read lock while changing journal mode. Wait for
        # the other writer using SQLite's busy timeout before retrying that lock upgrade.
        try:
            db.execute("PRAGMA journal_mode=WAL").fetchone()
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            db.execute("BEGIN IMMEDIATE")
            db.commit()
            db.execute("PRAGMA journal_mode=WAL").fetchone()
        db.execute("""CREATE TABLE IF NOT EXISTS answers (
            source TEXT NOT NULL, release TEXT NOT NULL, request_key TEXT NOT NULL,
            answer TEXT NOT NULL, absent INTEGER NOT NULL, stored_at TEXT NOT NULL,
            PRIMARY KEY (source, release, request_key)
        ) WITHOUT ROWID""")

    def read(self, source: str, release: str, keys: Sequence[str]) -> dict[str, object]:
        """Return stored answers for these keys at this release. Unanswered keys are omitted."""

        def select(db: sqlite3.Connection) -> dict[str, object]:
            found: dict[str, object] = {}
            for chunk in batched(keys, 500, strict=False):
                slots = ",".join("?" for _ in chunk)
                rows = db.execute(
                    f"SELECT request_key, answer FROM answers WHERE source=? AND release=? "
                    f"AND request_key IN ({slots})",
                    (source, release, *chunk),
                )
                found.update((key, json.loads(answer)) for key, answer in rows)
            return found

        return self._access(select, {})

    def write(self, source: str, release: str, rows: Mapping[str, tuple[object, bool]]) -> None:
        """Store this release's answered subjects together, including explicit absences."""

        def insert(db: sqlite3.Connection) -> None:
            db.executemany(
                """INSERT OR REPLACE INTO answers (source, release, request_key, answer, absent, stored_at)
                   VALUES (?, ?, ?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))""",
                ((source, release, key, json.dumps(value), absent) for key, (value, absent) in rows.items()),
            )

        self._access(insert, None)


type StoreSetting = AnswerStore | Path | str | bool | None


@dataclass
class AnswerUsage:
    """Subjects served from storage and asked live for one source in a run. An unknown release is None."""

    source: str
    release: str | None
    stored: int = 0
    live: int = 0
    store_enabled: bool = True

    def __str__(self) -> str:
        if not self.store_enabled:
            return _off_line(self.source, self.live)
        return f"Answer store {self.source} release={self.release or 'unknown'} stored={self.stored} live={self.live}"


def _off_line(source: str, live: int) -> str:
    return f"Live lookups (answer store off) {source} live={live}"


def answer_usage_lines(records: Sequence[AnswerUsage]) -> Iterator[str]:
    """Keep enabled-store lines per release. Sum a bypassed source's live counts across releases."""
    off_counts: Counter[str] = Counter()
    for record in records:
        if record.store_enabled:
            yield str(record)
        else:
            off_counts[record.source] += record.live
    for source in sorted(off_counts):
        yield _off_line(source, off_counts[source])


class AnswerRun:
    """One set of release observations and counters. A shared client uses its caller's active run."""

    def __init__(self, setting: StoreSetting = None) -> None:
        if setting is True:
            raise ValueError("answer_store takes a store, a path, False or None")
        if isinstance(setting, AnswerStore):
            self.store: AnswerStore | None = setting
        else:
            path = (
                None
                if setting is False
                else answer_store_path(Path(setting) if setting is not None else None)
            )
            self.store = AnswerStore(path) if path is not None else None
        self._releases: defaultdict[str, Once[str | None]] = defaultdict(Once)
        self._usage: dict[tuple[str, str | None], AnswerUsage] = {}
        self._lock = threading.Lock()

    @staticmethod
    def current() -> AnswerRun:
        """The caller's run, or a fresh run owned only by this client call."""
        return _ACTIVE.get() or AnswerRun()

    def release(self, source: str, probe: Callable[[], str | None]) -> str | None:
        """Probe once per source in this run. A missing release stays unknown for the run."""
        with self._lock:
            cell = self._releases[source]

        def observe() -> str | None:
            release = probe()
            if release is None and self.store is not None:
                logger.warning(
                    "%s stated no usable release. Bypassing the answer store for this run.", source
                )
            return release

        return cell.result(observe)

    def count(self, source: str, release: str | None, *, stored: int = 0, live: int = 0) -> None:
        """Add stored and live subject counts to this run's total for the source and release."""
        with self._lock:
            key = (source, release)
            if key not in self._usage:
                self._usage[key] = AnswerUsage(source, release, store_enabled=self.store is not None)
            self._usage[key].stored += stored
            self._usage[key].live += live

    def report(self) -> list[AnswerUsage]:
        """Return usage by source and release, including live lookups whose release was unknown."""
        return sorted(self._usage.values(), key=lambda u: (u.source, u.release or ""))


@dataclass
class SourceAnswers:
    """One source's request keys and counts within a run. An unknown release bypasses storage."""

    run: AnswerRun
    source: str
    release: str | None
    prefix: str = ""

    def read(self, keys: Sequence[str], *, count_subjects: bool = True) -> dict[str, object]:
        """Read prefixed keys. A companion of an already counted subject passes count_subjects=False."""
        if not keys or self.release is None or self.run.store is None:
            return {}
        found = self.run.store.read(self.source, self.release, [self.prefix + k for k in keys])
        if found and count_subjects:
            self.run.count(self.source, self.release, stored=len(found))
        return {k.removeprefix(self.prefix): v for k, v in found.items()}

    def asked(self, subjects: int = 1) -> None:
        """Count the subjects sent to the live source, including those it could not answer."""
        self.run.count(self.source, self.release, live=subjects)

    def write(self, rows: Mapping[str, tuple[object, bool]]) -> None:
        """Save answered subjects under their prefixed keys when the store and release are known."""
        if rows and self.release is not None and self.run.store is not None:
            self.run.store.write(self.source, self.release, {self.prefix + k: v for k, v in rows.items()})


_ACTIVE: ContextVar[AnswerRun | None] = ContextVar("live_answer_run", default=None)


@contextmanager
def answer_run(setting: StoreSetting = None) -> Iterator[AnswerRun]:
    """Share one release observation per source and usage counts across the lookups in this block.

    An enclosing run owns the store and the observations for nested lookups, even when a
    lookup bundle supplies a different setting.
    """
    parent = _ACTIVE.get()
    if parent is not None:
        yield parent
    else:
        with enrichment_answer_run(setting) as run:
            yield run


@contextmanager
def enrichment_answer_run(setting: StoreSetting = None) -> Iterator[AnswerRun]:
    """Start a distinct enrichment report, inheriting the enclosing store when no setting is given."""
    parent = _ACTIVE.get()
    if setting is None and parent is not None:
        setting = parent.store if parent.store is not None else False
    run = AnswerRun(setting)
    token = _ACTIVE.set(run)
    try:
        yield run
    finally:
        _ACTIVE.reset(token)
