"""Where a module's machine-written sidecars live, and what they may be called.

The compiler *reads* these files, the enricher *writes* them, a publisher uploads them and a registry
splits them back apart — four parties, one layout. `just_dna_enricher.locations` exists because every
disagreement about a snapshot's layout so far has been silent, and this is the same class of fact one
tier down, so it lives in the schema tier where both consumers import it rather than copy it.

Nothing here fetches, parses or validates. It is the standard library and two tuples of names, which is
why it can sit in the dependency-light tier at all — `pathlib` for the places, and since S66 `os` plus
`tempfile` for the *writing*, because how a sidecar is put on disk turned out to be the same class of
fact as where: four parties agreeing on the name is worth nothing if a killed run leaves half a table
under it.

**Scope is the machine-written sidecars only** — `resolution.csv` and the fact tables. The authored DSL
(`module_spec.yaml`, `variants.csv`, `studies.csv`, the table kinds) has exactly one legal name in
exactly one legal place, and that asymmetry is deliberate: a second legal home for `variants.csv` means
a module can carry two copies and the one the compiler ignores is invisible, which is the
silent-success shape this codebase treats as the worst kind of mistake. Only the machine-written tables
move, because only they have a machine that knows where to put them.
"""

import os
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator, Sized
from contextlib import contextmanager
from pathlib import Path
from typing import TextIO

#: `sources.csv` is the deprecated spelling and `licensing.csv` the one 0.6 introduces (RM51).
#:
#: The name was always wrong — the file records *licence terms*, and its own `source` column collides
#: with the `source` column four other tables carry — but a rename that only lands at 1.0 has to
#: **add** a spelling at the major, which is the expensive half. Landing it in a minor inverts that:
#: every module drafted under 0.6+ already carries the new name, so 1.0 only has to **remove** one.
#:
#: This is minor-legal for a checked reason rather than a hopeful one. `sources.csv` is deliberately
#: outside the compiler's `_INPUT_FILES` — the fact sidecars are hashed by their *facts*, not their
#: bytes — so the filename enters no identity at all: `content_signature` is over authored rows,
#: `source_signature` over `SOURCE_FACT_FIELDS`, and `manifest.derived` is documented transport-only.
#:
#: What could **not** come along, and it is a real cost taken knowingly: `sources.parquet` is inside
#: `artifact.digest` and consumers read it by name, and `manifest.sources` is a published key. Renaming
#: either breaks a reader, so both wait for the major. For the whole 0.x tail a module therefore reads
#: `licensing.csv` → `sources.parquet` → `manifest.sources`.
SOURCES_CSV: str = "sources.csv"
LICENSING_CSV: str = "licensing.csv"

#: The verification attestation (0.6, RM45) — the one machine-written sidecar that is not a table.
#:
#: It is named here for the reason everything else in this module is: four parties have to agree, and
#: the enricher writing to a path the compiler does not read is the silent failure this module exists
#: to prevent. It takes the same two locations as the tables (root or `derived/`) and has exactly one
#: spelling, so it needs no entry in `SIDECAR_SPELLINGS` — `sidecar_spellings` answers `(name,)` for
#: any name it does not know, which is the correct answer here rather than an omission.
VERIFICATION_JSON: str = "verification.json"

#: Local draft provenance only. The compiler and publisher never consume this sidecar.
DRAFT_ROWS_CSV: str = "draft_rows.csv"

#: Accepted spellings per sidecar, **deprecated first and preferred last**. A sidecar absent from this
#: map has exactly one spelling, which is its own name.
SIDECAR_SPELLINGS: dict[str, tuple[str, ...]] = {
    SOURCES_CSV: (SOURCES_CSV, LICENSING_CSV),
}

#: Spellings a reader still accepts but an author should stop writing. Removal is queued for 1.0 — the
#: cadence the 0.6 charter amendment settled (deprecate in a minor, remove at the next major), and this
#: is the case that prompted it. Warn-only, in both modes: the file is read exactly as before, and a
#: deprecation that refused anything would be a breaking change wearing a notice.
DEPRECATED_SPELLINGS: frozenset[str] = frozenset({SOURCES_CSV})


#: A subdirectory a spec may put its machine-written sidecars in (RM49).
#:
#: Nothing in a flat listing says which files a human wrote and which `just-dna-enricher` produced —
#: `module_spec.yaml`/`variants.csv`/`studies.csv` against `resolution.csv` and the fact tables, with
#: the licence table genuinely both. A registry gave its publishers this tree, then found a downloaded
#: module does not recompile where it sits, so their layout stays transport-only: flatten on upload,
#: re-split on download.
#:
#: **Tolerated, never required, and never canonical.** `reverse_module` keeps emitting a flat tree and
#: the enricher keeps creating one — making this the canonical layout would buy two supported layouts
#: instead of one and have `reverse` emit a tree that older compilers in the same major cannot read,
#: which is a layout migration dressed as a convenience.
#:
#: **One fixed name, not "search any subdirectory".** Walking the tree would blind the near-miss guard
#: that catches a mistyped table name: a typo'd `derived/varaints.csv` would be invisible to the check
#: written precisely to catch that, so the feature would re-open a hole a previous item closed. One
#: name keeps the guard able to look in exactly one more place.
DERIVED_SUBDIR: str = "derived"


class SidecarCollision(ValueError):
    """Two files claim to be the same sidecar, and neither may be silently preferred.

    Not a merge and not newest-wins. These tables are fact-hashed and **human-overridable** — a curator
    edits a row the enricher wrote and that edit is the point — so two copies are two legitimate claims
    and picking one discards somebody's work without saying so. The only honest answer names both paths
    and stops.
    """


#: Every spelling back to the key of its entry — the map read the other way, derived rather than
#: written, so a second aliased table costs no edit here (S96).
_KEY_FOR_SPELLING: dict[str, str] = {
    spelling: key for key, spellings in SIDECAR_SPELLINGS.items() for spelling in spellings
}


def sidecar_key(name: str) -> str:
    """The table key behind any of its spellings — `sources.csv` for `licensing.csv` — else `name`.

    The key is the spelling `sources.parquet` and `manifest.sources` keep, and it is what the map is
    keyed on. A caller holding bytes and a filename — a tar member, an upload part — has the *preferred*
    spelling and not the key, and until S96 the helpers below read that as a table they had never heard
    of, answering the one-tuple `('licensing.csv',)`: `sidecar_write_path` then created the preferred
    copy beside the deprecated one, which is the collision the docstring below says it exists to
    prevent. Either spelling is a key now.
    """
    return _KEY_FOR_SPELLING.get(name, name)


def sidecar_spellings(name: str) -> tuple[str, ...]:
    """Every accepted filename for `name`, deprecated first, preferred last.

    `name` may be the table key **or any of its spellings** — `sidecar_spellings("licensing.csv")`
    answers the same pair as `sidecar_spellings("sources.csv")`. A name the map does not know has
    exactly one spelling, its own.
    """
    return SIDECAR_SPELLINGS.get(sidecar_key(name), (name,))


def preferred_spelling(name: str) -> str:
    """The spelling a fresh file should be created under."""
    return sidecar_spellings(name)[-1]


def is_deprecated_spelling(filename: str) -> bool:
    """Whether a filename is a spelling that still reads but should no longer be written."""
    return filename in DEPRECATED_SPELLINGS


def sidecar_candidates(spec_dir: Path, name: str) -> list[Path]:
    """Every place `name` may legally be — each spelling, at the root and under `derived/`.

    Order is the tie-break nothing else can supply, so it is fixed rather than incidental: a caller
    that wants "the one that exists" gets a deterministic answer, and a caller that wants "where do I
    create it" reads the same list from the front. The root comes first because it is the layout every
    existing module and every `reverse_module` output uses.
    """
    root = Path(spec_dir)
    return [
        root / directory / spelling
        for directory in ("", DERIVED_SUBDIR)
        for spelling in sidecar_spellings(name)
    ]


def resolve_sidecar(spec_dir: Path, name: str) -> Path | None:
    """The single existing copy of a sidecar, or `None` when the module carries none.

    Raises `SidecarCollision` when more than one candidate exists. That is an error rather than a
    warning because there is no correct silent behaviour available — see the exception's own docstring.
    """
    present = [path for path in sidecar_candidates(spec_dir, name) if path.is_file()]
    if not present:
        return None
    if len(present) > 1:
        listed = " and ".join(str(path) for path in present)
        raise SidecarCollision(
            f"{listed} are the same table in two places, and both are present. These tables are "
            f"fact-hashed and may be edited by hand, so two copies are two claims and neither can be "
            f"preferred without discarding the other — keep one and delete the other. "
            f"{preferred_spelling(name)!r} is the spelling to keep; either the spec root or "
            f"{DERIVED_SUBDIR}/ is a fine place for it."
        )
    return present[0]


def sidecar_relative_names(name: str) -> list[str]:
    """Every legal spelling-and-location of `name`, as paths relative to the spec directory.

    For hashing rather than reading: `integrity.file_entries` skips the names that are not there, so
    handing it this list records whichever one the module actually carries — and `FileEntry.name` then
    carries the relative path, which is what a registry re-splitting a downloaded tree needs.
    """
    return [str(path) for path in sidecar_candidates(Path(), name)]


def sidecar_write_path(spec_dir: Path, name: str) -> Path:
    """Where a pass should write a sidecar: the copy that exists, else the preferred spelling.

    **Write to the file you read.** A pass that always created the preferred spelling at the root
    would, on a module carrying the deprecated one or a `derived/` tree, leave two copies behind — the
    collision above, produced by following the documented workflow rather than by misusing it. Running
    `enrich` on a downloaded split module is exactly that path.

    With nothing to follow it creates the flat layout, because `derived/` is *tolerated* rather than
    canonical: a module only ends up split because somebody chose to split it.
    """
    found = resolve_sidecar(spec_dir, name)
    return found if found is not None else Path(spec_dir) / preferred_spelling(name)


def deprecation_notice(path: Path, name: str, *, shown_as: str | None = None) -> str | None:
    """The warning for reading a deprecated spelling, or `None` when the name is current.

    Actionable by construction, which is what the 0.6 amendment requires of a deprecation in a minor:
    the replacement exists, the old name is not mandatory, and the migration is `git mv`.

    `shown_as` is what the message calls the file — a caller that knows the spec directory passes the
    path relative to it, so on a split tree the notice says *which* copy rather than a bare filename
    that could be either.
    """
    if not is_deprecated_spelling(path.name):
        return None
    return (
        f"{shown_as or path.name} is the deprecated spelling of this table and will be removed at 1.0 "
        f"— rename it to {preferred_spelling(name)!r}. It is read exactly as before until then; the "
        f"compiled parquet and the manifest key keep their current names, which only a major may change."
    )


def atomic_write_text(path: Path, text: str, *, encoding: str = "utf-8") -> Path:
    """Write `text` to `path` so a reader ever only sees the whole file or the previous one.

    The naive `write_text` truncates in place, so a process killed between the truncate and the last
    byte leaves a file that is **syntactically valid and simply short** — the one failure mode a table
    cannot report about itself, because a resolution table with 162 of 330 rows looks exactly like a
    module whose author resolved less (S66). Every sidecar here is read back and merged by the next
    run, so a short file is not merely lost work: it is silently believed.

    Same directory for the temp file, because `os.replace` is only atomic within a filesystem and a
    tempdir may be on another one. `fsync` before the replace so the bytes are on disk and not merely
    in the page cache — a machine that loses power after the rename would otherwise expose an empty
    file where a complete one used to be, which is strictly worse than what we started with.
    """
    with atomic_writer(path, encoding=encoding) as handle:
        handle.write(text)
    return Path(path)


def nothing_to_write(path: Path, rows: Sized) -> bool:
    """Whether a sidecar write would only create a file that says nothing (RM370).

    **Zero rows and no file there already: write nothing.** A data table beside the spec is the claim
    *this module carries these facts from this source*, exactly as a `sources.csv` row is — so a pass
    that answered nothing (no subject, no answer, every subject declined) must leave no table, for the
    reason `@write-the-sourcerow` gives for the licence row. Seven sidecars wrote a bare header instead,
    and the 0.8 reference examples carried two of them. Every enricher sidecar writer calls this first,
    and returns before its `atomic_writer` — so the licence row, which lands only inside that commit
    (`before_commit`), is skipped with it.

    **A file already there is never this predicate's to keep.** Zero rows over an existing table is a
    pass's answer, not a run that covered nothing: the concordance record clears a subject the
    authorities stopped contesting, and a merge pass prunes rows whose variant the author deleted. A
    run that could not ask keeps its rows by never reaching the writer (`@rederive-never-shortens`).

    Two writers write an empty table on purpose and say why: `resolution.csv`, which every pass after
    `enrich` needs in order to run at all, and a concordance record the module's overlay answers.
    """
    return not rows and not Path(path).exists()


def _current_umask() -> int:
    """Read the live mask without temporarily changing permissions for other threads."""
    try:
        status = Path("/proc/self/status").read_bytes()
    except OSError:
        status = b""
    for line in status.splitlines():
        if line.startswith(b"Umask:"):
            return int(line.split()[1], 8)
    # On systems without Linux's Umask field, a child can inspect its inherited mask safely.
    return int(subprocess.check_output([sys.executable, "-I", "-S", "-c", "import os; print(os.umask(0))"]))


@contextmanager
def atomic_writer(
    path: Path,
    *,
    encoding: str = "utf-8",
    newline: str | None = None,
    before_commit: Callable[[], None] | None = None,
) -> Iterator[TextIO]:
    """A text handle whose writes land at `path` only if the block completes — with one stated residual
    when `before_commit` is given, below.

    The `csv.DictWriter` half of the same guarantee — the writers pass `newline=""` exactly as they do
    to `open`, so routing one through this changes the emitted bytes not at all.

    The staged file takes the mode of the file it replaces, or `0o666 & ~umask` for a new file.

    On any exception the partial temp file is removed and `path` is left untouched, which is the
    property that makes this safe to wrap around a writer that can raise mid-table: today a row whose
    cell fails to serialize leaves the previous table truncated at that row.

    `before_commit` runs after the temp file is closed and fsynced and **before** the rename (S98,
    RM231). It is for the write that has to land with this one or not at all — the licence row a
    pass records for the table it is writing. Eight passes used to write the table and then merge the
    row, so a placeholder `licensing.csv` split the two: a data table on disk, `FAILED` on the screen,
    and no licence record anywhere. Inside the commit, a failure on either side leaves nothing: the
    callback raising removes the temp, and a table that fails to serialize never reaches the callback.
    **The one residual**: the callback's own commit has returned by the time this rename runs, so a
    rename that fails leaves the callback's side effect without the table — conservative for a
    licence row, and the `OSError` raised then says so rather than leaving it to be found. Two files
    are two renames; no ordering makes them one.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # `delete=False` because the file has to survive `close()` to be renamed; the `finally` below is
    # what actually deletes it, on every path that does not reach the replace.
    tmp = tempfile.NamedTemporaryFile(  # noqa: SIM115 — the `with tmp:` below is the context manager
        mode="w",
        encoding=encoding,
        newline=newline,
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    )
    tmp_path = Path(tmp.name)
    try:
        with tmp:
            yield tmp
            tmp.flush()
            try:
                mode = stat.S_IMODE(path.stat().st_mode)
            except FileNotFoundError:
                mode = 0o666 & ~_current_umask()
            os.fchmod(tmp.fileno(), mode)
            os.fsync(tmp.fileno())
        if before_commit is not None:
            before_commit()
        try:
            os.replace(tmp_path, path)
        except OSError as exc:
            if before_commit is None:
                raise
            # Two files are two renames, and no ordering makes them one. The callback's own commit
            # has returned, so what is on disk is its side effect without this table — conservative
            # (a licence row for data that never arrived), and SAID rather than left to be found.
            raise OSError(
                f"{path} was not committed ({exc}); a before_commit side effect for it has already "
                f"landed — re-run, or remove what the callback wrote"
            ) from exc
    finally:
        # Reached with the temp already gone on the success path; `missing_ok` is what makes the one
        # `finally` serve both, rather than an `except` that has to re-raise.
        tmp_path.unlink(missing_ok=True)
