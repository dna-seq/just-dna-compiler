"""Materialize one lossless, build-specific Catalog base per bound score."""

import csv
import gzip
import hashlib
import logging
import re
import zlib
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from contextlib import nullcontext
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, TextIO

import polars as pl
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.scoring import binding_errors
from just_dna_compiler.compiler.tables import CATALOG_SCORE_TERMS_CSV
from just_dna_format.base import vocabulary
from just_dna_format.keys import RowKey, merge_key, render, row_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.manifest import VerificationRecord
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow, scoring_digest
from just_dna_format.vocab import check_vocab
from pydantic import ConfigDict, Field, TypeAdapter, ValidationError, field_validator
from pydantic.dataclasses import dataclass as validated_dataclass

from just_dna_enricher.lane_io import LaneInspectionError, inspecting, is_directory, readable_file
from just_dna_enricher.licensing import PGS_TERMS, sidecar_path
from just_dna_enricher.locations import SNAPSHOT_DATA_DIRNAME, pgs_directory, resolve_pgs_reference
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.pgs import (
    PgsCatalogClient,
    PgsCatalogError,
    PgsCatalogUnreachable,
    expected_md5,
)
from just_dna_enricher.pgs_mirror import PgsMirrorClient
from just_dna_enricher.verification import examples, ran, skipped

logger = logging.getLogger(__name__)

_ADDITIVE: frozenset[str] = frozenset(
    {"beta", "log(or)", "ln(or)", "log(hr)", "log2(or)", "unweighted", "nr"}
)
_RATIOS: frozenset[str] = frozenset({"or", "hr", "or/hr", "odds ratio", "hazard ratio"})
_FLAGS = ("is_dominant", "is_recessive", "is_interaction", "is_haplotype", "is_diplotype")
_DOSAGES = ("dosage_0_weight", "dosage_1_weight", "dosage_2_weight")


_SOURCE_LABELS = {
    "ebi_rest": "EBI",
    "just_prs_mirror": "just-prs mirror",
    "pgs_file": "local file",
    "local_cache": "local cache",
    "stored_table": "stored table",
}
SCORE_SOURCES: frozenset[str] = frozenset(_SOURCE_LABELS)


@validated_dataclass(config=ConfigDict(validate_assignment=True))
class ScoreReport:
    """One bound score's answer: its `scoring_digest` outcome, the reason, and the counts the run reports."""

    outcome: str = "unverifiable"
    reason: str = ""
    digest: str | None = None
    position_disagreements: int | None = None
    missing_other_alleles: int | None = None
    weight_type: str | None = None
    source: Annotated[str | None, Field(json_schema_extra=vocabulary("score_source", SCORE_SOURCES))] = None
    source_release: str | None = None

    @field_validator("source")
    @classmethod
    def _source(cls, value: str | None) -> str | None:
        return check_vocab(value, SCORE_SOURCES, "source")

    @property
    def count_line(self) -> str:
        """Report the facts of the retained rows, including a count whose input was absent."""
        if self.missing_other_alleles is None:
            return ""
        positions = self.position_disagreements if self.position_disagreements is not None else "unknown"
        weight = ", weight_type unknown" if self.weight_type is None else ""
        return f"({positions} hm_match_pos=False, {self.missing_other_alleles} without other_allele{weight})"


@dataclass
class CatalogTerms:
    """The planned `catalog_score_terms.csv`: its rows, per-score reports, licence texts and the record."""

    path: Path
    rows: list[CatalogScoreTermRow] = field(default_factory=list)
    reports: dict[str, ScoreReport] = field(default_factory=dict)
    licenses: dict[str, str | None] = field(default_factory=dict)
    records: list[VerificationRecord] = field(default_factory=list)
    changed: bool = False


def _names_a_ratio(weight: str) -> bool:
    """Whether a free-text `weight_type` names an odds or hazard ratio, which a dosage cannot multiply.

    The Catalog's label is the author's own text (`metaPRS`, `posterior beta`, `weights.HC132`), so
    an unknown label is not a refusal: the scoring-file format defines `effect_weight` as the additive
    weight, and the label is reported by name instead (`_report`). Only a ratio, named as one and not
    under a log, refuses, since an additive sum of ratios is a confident wrong number.
    """
    label = weight.casefold()
    if label in _RATIOS:
        return True
    logged = re.search(r"\b(log2?|ln)\b", label) is not None
    return not logged and re.search(r"\b(odds|hazard) ratio\b", label) is not None


def _check_additive_row(cells: dict[str, str]) -> None:
    for flag in _FLAGS:
        value = cells.get(flag)
        if value and value.casefold() != "false":
            raise ValueError(f"{flag}={value!r}")
    for dosage in _DOSAGES:
        if cells.get(dosage):
            raise ValueError(f"{dosage}={cells[dosage]!r}")


def _read_term(score: str, build: str, weight: str | None, cells: dict[str, str]) -> CatalogScoreTermRow:
    rs_column = "hm_rsID" if cells.get("hm_rsID") else "rsID"
    columns = {
        "hm_match_pos": "hm_match_pos",
        "start": "hm_pos",
        "chrom": "hm_chr",
        "rsid": rs_column,
        "effect_allele": "effect_allele",
        "other_allele": "other_allele",
        "coefficient": "effect_weight",
        "effect_allele_frequency": "allelefrequency_effect",
    }
    fields = {name: cells.get(column) or None for name, column in columns.items()}
    if fields["start"] is None:
        fields["chrom"] = None
    try:
        return CatalogScoreTermRow.model_validate(
            {
                **fields,
                "weight_type": weight,
                "pgs_id": score,
                "source_build": build,
                "source": f"{PGS_TERMS.source}:{score}",
            }
        )
    except ValidationError as exc:
        invalid = [columns[str(err["loc"][0])] for err in exc.errors() if err["loc"]]
        if invalid:
            quoted = [f"{col}={cells.get(col)!r}" for col in invalid]
            raise ValueError(f"{len(quoted)} invalid cell(s): {examples(quoted)}") from exc
        raise ValueError(f"unkeyable term: {exc.errors()[0]['msg']}") from exc


class _OverLimit(Exception):
    """A readable score over budget is never a reason to try another copy."""


def _check_size(count: int, max_score_terms: int | None, *, streaming: bool = False) -> None:
    if max_score_terms is not None and count > max_score_terms:
        prefix = "at least " if streaming else ""
        raise _OverLimit(f"{prefix}{count} terms exceed max_score_terms={max_score_terms}")


def _read_file(
    stream: TextIO, score: str, build: str, *, max_score_terms: int | None = None
) -> tuple[list[CatalogScoreTermRow], str | None]:
    header: dict[str, str] = {}
    for line in stream:
        if not line.startswith("#"):
            break
        key, sep, value = line[1:].rstrip("\r\n").partition("=")
        if sep:
            header[key] = value
    else:
        raise ValueError("missing scoring table")
    reader = csv.DictReader(chain([line], stream), delimiter="\t", strict=True)
    if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("missing or repeated column name")
    return _parse(header, reader, score, build, max_score_terms=max_score_terms)


def _parse(
    header: dict[str, str],
    reader: Iterable[dict[str, str]],
    score: str,
    build: str,
    *,
    max_score_terms: int | None,
) -> tuple[list[CatalogScoreTermRow], str | None]:
    if header.get("pgs_id") != score or header.get("HmPOS_build") != build:
        raise ValueError(
            f"expected {score} on {build}, file names {header.get('pgs_id')!r} on {header.get('HmPOS_build')!r}"
        )
    declared = header.get("variants_number", "").strip()
    if declared.isdecimal():
        _check_size(int(declared), max_score_terms)
    weight = header.get("weight_type")
    if weight is not None and _names_a_ratio(weight):
        raise ValueError(f"ratio weight_type {weight!r}")
    rows: list[CatalogScoreTermRow] = []
    first_rows: dict[RowKey, int] = {}
    invalid: list[str] = []
    for number, cells in enumerate(reader, start=1):
        _check_size(number, max_score_terms, streaming=True)
        if None in cells or None in cells.values():
            raise ValueError("scoring row width differs from its header")
        _check_additive_row(cells)
        try:
            term = _read_term(score, build, weight, cells)
        except ValueError as exc:
            invalid.append(str(exc))
            continue
        place = ("chrom", "start") if term.start is not None else ("rsid",)
        counted = row_key(term, (*place, "effect_allele"))
        if counted in first_rows:
            site = ":".join(render(part) for part in counted[:-1])
            raise ValueError(
                f"repeated term at {site} for {term.effect_allele}: rows {first_rows[counted]} and {number}"
            )
        first_rows[counted] = number
        rows.append(term)
    if invalid:
        raise ValueError(f"{len(invalid)} invalid term(s): {examples(invalid)}")
    # PGS000028 has more harmonized terms than its author-reported variants_number.
    if not rows:
        raise ValueError("scoring file contains no terms")
    rows.sort(key=lambda row: tuple(render(part) for part in merge_key(row)))
    license_text = header.get("license")
    return rows, license_text if license_text and license_text.strip() else None


@dataclass
class _Score:
    rows: list[CatalogScoreTermRow]
    license: str | None
    source: str
    source_release: str | None = None
    source_detail: str | None = None
    digest: str = field(init=False)
    pending_terms: bool = False

    def __post_init__(self) -> None:
        self.digest = scoring_digest(self.rows)


def _local(path: Path, score: str, build: str, *, max_score_terms: int | None) -> _Score:
    sidecar = path.with_suffix(path.suffix + ".md5")
    status = "MD5 absent"
    with path.open("rb") as raw:
        if readable_file(sidecar):
            expected = expected_md5(sidecar.read_text(encoding="utf-8"), path.name)
            digest = hashlib.file_digest(raw, lambda: hashlib.md5(usedforsecurity=False))
            if digest.hexdigest() != expected:
                raise ValueError("local scoring file MD5 mismatch")
            raw.seek(0)
            status = "MD5 verified"
        with gzip.open(raw, "rt", encoding="utf-8-sig", newline="") as stream:
            rows, license_text = _read_file(stream, score, build, max_score_terms=max_score_terms)
    return _Score(rows, license_text, source="pgs_file", source_detail=status)


def _parquet(path: Path, *, max_score_terms: int | None) -> pl.DataFrame:
    # Count from the footer before allocating a frame. The declared variants_number can understate it.
    if max_score_terms is not None:
        count = pl.scan_parquet(path).select(pl.len()).collect().item()
        _check_size(count, max_score_terms)
    return pl.read_parquet(path)


def _mirror(
    folder: Path,
    score: str,
    build: str,
    *,
    mirror: PgsMirrorClient,
    published: str | None,
    max_score_terms: int | None,
) -> _Score:
    path, modified = mirror.fetch(score, build, folder=folder)
    raw = pl.read_parquet_metadata(path).get("pgs_catalog_header")
    if not raw:
        raise ValueError("missing pgs_catalog_header")
    header = TypeAdapter(dict[str, str]).validate_json(raw)
    frame = _parquet(path, max_score_terms=max_score_terms)
    cells = ({k: "" if v is None else str(v) for k, v in row.items()} for row in frame.iter_rows(named=True))
    rows, license_text = _parse(header, cells, score, build, max_score_terms=max_score_terms)
    return _Score(
        rows,
        license_text or published,
        source="just_prs_mirror",
        source_release=modified.isoformat(),
        pending_terms=True,
    )


def _license(record: Mapping[str, object]) -> str | None:
    stated = record.get("license")
    if stated is not None and not isinstance(stated, str):
        raise ValueError("score record license is not text")
    return stated if stated and stated.strip() else None


def _fetch(
    client: PgsCatalogClient,
    score: str,
    build: str,
    *,
    mirror: PgsMirrorClient | None,
    rederive: bool,
    notes: list[str],
    max_score_terms: int | None,
) -> _Score:
    published: str | None = None
    with TemporaryDirectory() as folder:
        path = Path(folder) / "terms.gz"
        try:
            record = client.refresh_score(score) if rederive else client.score(score)
            declared = record.get("variants_number")
            if isinstance(declared, int) and not isinstance(declared, bool):
                _check_size(declared, max_score_terms)
            published = _license(record)
            client.download_scoring_file(score, build, path)
        except PgsCatalogUnreachable as exc:
            notes.append(f"EBI could not be asked ({exc})")
            if mirror is None:
                raise PgsCatalogError("mirror not asked: download=False") from exc
            return _mirror(
                Path(folder),
                score,
                build,
                mirror=mirror,
                published=published,
                max_score_terms=max_score_terms,
            )
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
            rows, license_text = _read_file(stream, score, build, max_score_terms=max_score_terms)
    release = record.get("date_release")
    return _Score(
        rows,
        license_text or published,
        source="ebi_rest",
        source_release=release if isinstance(release, str) and release.strip() else None,
    )


def _store(path: Path, answer: _Score) -> None:
    # A score, its licence and provenance become visible in a single rename. Scores have
    # independent releases, so there is no lane-wide release record to replace.
    frame = pl.DataFrame(
        {name: [getattr(row, name) for row in answer.rows] for name in CatalogScoreTermRow.model_fields}
    )
    # Recovering a licence from REST does not change who supplied the cached score.
    origin = answer.source_detail if answer.source == "local_cache" else None
    origin = origin or _SOURCE_LABELS[answer.source]
    metadata = {"origin": origin, "scoring_digest": answer.digest}
    if answer.source_release is not None:
        metadata["source_release"] = answer.source_release
        if answer.source == "just_prs_mirror":
            # Older lane readers recognize a pending mirror by this dated origin.
            metadata["origin"] = f"{origin} {answer.source_release}"
    if answer.pending_terms:
        metadata["pending_terms"] = "true"
    if answer.license is not None:
        metadata["license"] = answer.license
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as stage:
        part = Path(stage) / path.name
        frame.write_parquet(part, metadata=metadata)
        part.replace(path)


def _cached(path: Path, score: str, build: str, *, max_score_terms: int | None) -> _Score:
    metadata = pl.read_parquet_metadata(path)
    if not metadata.get("origin") or not metadata.get("scoring_digest"):
        raise ValueError("invalid cached score or digest")
    frame = _parquet(path, max_score_terms=max_score_terms)
    try:
        rows = [CatalogScoreTermRow.model_validate(row) for row in frame.iter_rows(named=True)]
    except ValidationError as exc:
        raise ValueError("invalid cached score or digest") from exc
    if not rows or any((r.pgs_id, r.source_build) != (score, build) for r in rows):
        raise ValueError("invalid cached score or digest")
    answer = _from_lane(rows, metadata)
    if answer.digest != metadata["scoring_digest"]:
        raise ValueError("invalid cached score or digest")
    return answer


def _from_lane(rows: list[CatalogScoreTermRow], metadata: dict[str, str]) -> _Score:
    origin = metadata["origin"]
    mirror = origin.startswith("just-prs mirror ")
    release = metadata.get("source_release")
    if mirror and release is None:
        release = origin.removeprefix("just-prs mirror ") or None
    # The first lane files recorded the dated origin but had no explicit refresh flag.
    pending = metadata.get("pending_terms") == "true" or (mirror and not metadata.get("license"))
    return _Score(
        rows,
        metadata.get("license"),
        source="local_cache",
        source_detail=origin,
        source_release=release,
        pending_terms=pending,
    )


def _retain(cache: Path, answer: _Score, *, write: bool) -> None:
    if not write:
        return
    try:
        _store(cache, answer)
    except (OSError, pl.exceptions.PolarsError) as exc:
        logger.warning("Could not cache Catalog score %s: %s", answer.rows[0].pgs_id, exc)


def _input(
    client: PgsCatalogClient,
    score: str,
    build: str,
    *,
    local: Path | None,
    online: bool,
    rederive: bool,
    write: bool,
    mirror: PgsMirrorClient | None,
    notes: list[str],
    max_score_terms: int | None,
) -> _Score | None:
    if local is not None:
        return _local(local, score, build, max_score_terms=max_score_terms)
    root = pgs_directory()
    cache = root / SNAPSHOT_DATA_DIRNAME / f"{score}_hmPOS_{build}.parquet"
    cached = None
    if not (online and rederive):
        try:
            with inspecting(cache):
                if resolve_pgs_reference(root, score_file=cache.name) is not None:
                    cached = _cached(cache, score, build, max_score_terms=max_score_terms)
        except (LaneInspectionError, ValueError, pl.exceptions.PolarsError) as exc:
            notes.append(f"could not read {cache} ({exc})")
    if cached is not None:
        if online and cached.pending_terms:
            _refresh_terms(client, score, cached, cache=cache, write=write, notes=notes)
        return cached
    if not online:
        return None
    answer = _fetch(
        client, score, build, mirror=mirror, rederive=rederive, notes=notes, max_score_terms=max_score_terms
    )
    _retain(cache, answer, write=write)
    return answer


def _refresh_terms(
    client: PgsCatalogClient, score: str, answer: _Score, *, cache: Path, write: bool, notes: list[str]
) -> None:
    try:
        terms = _license(client.refresh_score(score))
    except (PgsCatalogError, ValueError) as exc:
        notes.append(f"EBI terms unavailable ({exc})")
        return
    if terms:
        answer.license = terms
        answer.pending_terms = False
        _retain(cache, answer, write=write)


def _stored_terms(
    client: PgsCatalogClient,
    score: str,
    build: str,
    prior: list[CatalogScoreTermRow],
    *,
    plan: CatalogTerms,
    pinned_licenses: frozenset[str],
    write: bool,
    notes: list[str],
) -> None:
    # A stored table usually needs no acquisition. A mirror can still owe its licence.
    # Compare the fingerprint before attributing a shared lane entry to this module.
    root = pgs_directory()
    cache = root / SNAPSHOT_DATA_DIRNAME / f"{score}_hmPOS_{build}.parquet"
    try:
        with inspecting(cache):
            if resolve_pgs_reference(root, score_file=cache.name) is None:
                return
            metadata = pl.read_parquet_metadata(cache)
    except (LaneInspectionError, ValueError, pl.exceptions.PolarsError) as exc:
        notes.append(f"could not read {cache} ({exc})")
        return
    if not metadata.get("origin", "").startswith("just-prs mirror "):
        return
    answer = _from_lane(prior, metadata)
    if answer.digest != metadata.get("scoring_digest"):
        return
    if answer.pending_terms:
        _refresh_terms(client, score, answer, cache=cache, write=write, notes=notes)
    elif prior[0].source in pinned_licenses:
        # Another module may have recovered the licence in this shared lane first.
        # Only modules still missing their own pin need a write on a normal stored lap.
        return
    if answer.license:
        plan.licenses[prior[0].source] = answer.license
        plan.changed = True
    else:
        notes.append("score terms unknown")


def prepare_catalog_terms(
    spec: Path,
    build: str,
    *,
    offline: bool,
    rederive: bool,
    strict: bool,
    client: PgsCatalogClient | None,
    error: type[Exception],
    write: bool = True,
    download: bool = True,
    mirror: PgsMirrorClient | None = None,
    pinned_licenses: frozenset[str] = frozenset(),
    pgs_file: Path | None = None,
    max_score_terms: int | None = None,
) -> CatalogTerms:
    """Materialize each bound score's harmonized file for `build`, lossless or refused by name.

    A score the Catalog could not serve, or whose file the model cannot hold, keeps its prior rows and is
    `unverifiable` with its reason. `download=False` withholds the Hub mirror only. EBI REST
    remains available unless `offline=True` restricts reads to local inputs. The lane can retain a fetched
    score here, but only `commit_catalog_terms` writes the module.
    """
    require_species(spec, pass_name=prepare_catalog_terms.__name__)
    path = sidecar_path(spec, CATALOG_SCORE_TERMS_CSV, error=error)
    plan = CatalogTerms(path)
    bindings: list[PgsRow] = []
    if (spec / "pgs.csv").exists():
        bindings, errors, _ = load_csv_rows(spec / "pgs.csv", PgsRow, "pgs.csv")
        if errors:
            raise error(f"pgs.csv is invalid: {errors[0]}")
    if conflicts := binding_errors(bindings):
        raise error(f"pgs.csv has {len(conflicts)} binding conflict(s): {examples(conflicts)}")
    bound = {r.pgs_id: r for r in bindings if r.model}
    online = not offline
    fallback = None
    if online and download:
        fallback = mirror if mirror is not None else PgsMirrorClient()
    existing: dict[str, list[CatalogScoreTermRow]] = defaultdict(list)
    if path.exists():
        rows, errors, _ = load_csv_rows(path, CatalogScoreTermRow, path.name)
        if errors:
            raise error(f"existing {path.name} is invalid: {errors[0]}")
        for row in rows:
            existing[row.pgs_id].append(row)
    files: dict[str, Path] = {}
    if pgs_file is not None:
        with inspecting(pgs_file, error):
            folder = pgs_file if is_directory(pgs_file) else pgs_file.parent
            for score in sorted(bound):
                local = folder / f"{score}_hmPOS_{build}.txt.gz"
                if pgs_file in (local, folder) and readable_file(local):
                    if existing.get(score) and not rederive:
                        raise error(f"{score} has a stored table. Pass --rederive to read {local}")
                    files[score] = local
            if not files:
                raise error(f"expected a harmonized file for a bound score on {build}: {pgs_file}")
    source_details: dict[str, str] = {}
    consulted = False
    with nullcontext(client) if client is not None else PgsCatalogClient() as catalog:
        for score, binding in sorted(bound.items()):
            report = plan.reports[score] = ScoreReport()
            prior = existing.get(score, [])
            notes: list[str] = []
            fresh = rederive or not prior or any(r.source_build != build for r in prior)
            try:
                answer = (
                    _input(
                        catalog,
                        score,
                        build,
                        local=files.get(score),
                        online=online,
                        rederive=rederive,
                        write=write,
                        mirror=fallback,
                        notes=notes,
                        max_score_terms=max_score_terms,
                    )
                    if fresh
                    else None
                )
                if answer is not None:
                    consulted = True
                    terms = answer.rows
                    report.source = answer.source
                    report.source_release = answer.source_release
                    if answer.source_detail:
                        source_details[score] = answer.source_detail
                    if answer.pending_terms and not answer.license:
                        notes.append("score terms unknown")
                elif offline:
                    # A damaged local file was consulted. Its finding must replace an older run,
                    # while an offline miss still leaves the last real check intact (RM72).
                    if notes:
                        consulted = True
                    else:
                        report.reason = "nobody asked (--offline)"
                    if prior and all(r.source_build == build for r in prior):
                        try:
                            report.digest = scoring_digest(prior)
                            report.reason = ", ".join(filter(None, [report.reason, "stored table"]))
                            report.source = "stored_table"
                        except ValueError as exc:
                            report.reason += f", stored digest unavailable ({exc})"
                    plan.rows.extend(prior)
                    continue
                else:
                    terms = prior
                    report.source = "stored_table"
                    consulted = True
                    _stored_terms(
                        catalog,
                        score,
                        build,
                        prior,
                        plan=plan,
                        pinned_licenses=pinned_licenses,
                        write=write,
                        notes=notes,
                    )
                report.digest = answer.digest if answer is not None else scoring_digest(terms)
            except (
                _OverLimit,
                PgsCatalogError,
                OSError,
                EOFError,
                zlib.error,
                csv.Error,
                ValueError,
                pl.exceptions.PolarsError,
            ) as exc:
                consulted = True
                report.reason = str(exc)
                plan.rows.extend(prior)
                continue
            finally:
                if notes:
                    report.reason = ". ".join(filter(None, [*notes, report.reason]))
            if binding.scoring_digest is None:
                report.reason = ". ".join(filter(None, [report.reason, "no stated digest"]))
            else:
                report.outcome = "verified" if report.digest == binding.scoring_digest else "mismatch"
                if report.outcome == "mismatch":
                    report.reason = ". ".join(
                        filter(None, [report.reason, f"stated {binding.scoring_digest}"])
                    )
            plan.rows.extend(terms)
            if answer is not None:
                plan.changed = True
                plan.licenses[terms[0].source] = answer.license
    plan.changed |= bool(existing.keys() - bound.keys()) and not offline
    if plan.reports:
        plan.records.append(_report(plan, strict, error, consulted=consulted, source_details=source_details))
    return plan


def _report(
    plan: CatalogTerms,
    strict: bool,
    error: type[Exception],
    *,
    consulted: bool,
    source_details: Mapping[str, str],
) -> VerificationRecord:
    reports = plan.reports
    by_score: dict[str, list[CatalogScoreTermRow]] = defaultdict(list)
    for row in plan.rows:
        by_score[row.pgs_id].append(row)
    for score, rows in by_score.items():
        report = reports[score]
        weights = {row.weight_type for row in rows}
        report.weight_type = weights.pop() if len(weights) == 1 else None
        if all(row.hm_match_pos is not None for row in rows):
            report.position_disagreements = sum(row.hm_match_pos is False for row in rows)
        report.missing_other_alleles = sum(row.other_allele is None for row in rows)
    unknown_weights = [score for score, r in reports.items() if (r.weight_type or "").casefold() == "nr"]
    if unknown_weights:
        logger.warning(
            "%d score(s) report weight_type NR: %s. Using the Catalog effect_weight.",
            len(unknown_weights),
            examples(unknown_weights),
        )
    unrecognized = [
        f"{score} ({r.weight_type})"
        for score, r in reports.items()
        if r.weight_type is not None and r.weight_type.casefold() not in _ADDITIVE
    ]
    if unrecognized:
        logger.warning(
            "%d score(s) report a weight_type this pass does not recognize: %s. "
            "Using the Catalog effect_weight as the additive weight its scoring-file format defines.",
            len(unrecognized),
            examples(unrecognized),
        )
    groups: dict[str, list[str]] = defaultdict(list)
    for score, report in reports.items():
        groups[report.outcome].append(
            " ".join(filter(None, (score, report.reason, report.digest, report.count_line)))
        )
    details = [f"{len(names)} {state}: {examples(names)}" for state, names in groups.items()]
    origins: dict[str, list[str]] = defaultdict(list)
    for score, report in reports.items():
        if report.source is not None:
            origins[report.source].append(score)
    for source, scores in sorted(origins.items()):
        # Group before adding dates so many releases cannot bypass the per-source example cap.
        label = _SOURCE_LABELS[source]
        names = []
        for score in scores:
            extra = source_details.get(score) or reports[score].source_release
            names.append(f"{score} ({extra})" if extra else score)
        if source == "just_prs_mirror":
            dates = {reports[score].source_release for score in scores}
            if len(dates) == 1 and (date := dates.pop()):
                label = f"{label} {date}"
                names = scores
        details.append(f"{len(names)} score(s) from {label}: {examples(names)}")
    detail = ". ".join(details)
    if unknown := groups.get("unverifiable"):
        logger.warning("%d score(s) unverifiable: %s", len(unknown), examples(unknown))
    if mismatches := groups.get("mismatch"):
        if strict:
            raise error(f"scoring digest mismatch for {len(mismatches)} score(s): {examples(mismatches)}")
        logger.warning("scoring digest mismatch for %d score(s): %s", len(mismatches), examples(mismatches))
    if not consulted:
        return skipped("scoring_digest", "offline", detail=detail, undecided=len(reports))
    return ran(
        "scoring_digest",
        subjects=len(reports),
        findings=len(mismatches or ()),
        undecided=len(unknown or ()),
        source=PGS_TERMS.source,
        detail=detail,
    )


def commit_catalog_terms(plan: CatalogTerms, *, before_commit: Callable[[], object]) -> None:
    """Write the planned table atomically, its licence rows inside the same commit, or nothing."""
    if nothing_to_write(plan.path, plan.rows) or not plan.changed:
        return

    def record_licenses() -> None:
        before_commit()

    with atomic_writer(plan.path, newline="", before_commit=record_licenses) as stream:
        writer = csv.DictWriter(stream, fieldnames=list(CatalogScoreTermRow.model_fields))
        writer.writeheader()
        writer.writerows(term.model_dump() for term in plan.rows)
