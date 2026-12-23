"""Materialize one lossless, build-specific Catalog base per bound score."""

import csv
import gzip
import hashlib
import logging
import re
import zlib
from collections import defaultdict
from collections.abc import Callable, Iterable
from contextlib import nullcontext
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO

import httpx
import huggingface_hub
import polars as pl
from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.scoring import binding_errors
from just_dna_compiler.compiler.tables import CATALOG_SCORE_TERMS_CSV
from just_dna_format.keys import RowKey, merge_key, render, row_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.manifest import VerificationRecord
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow, scoring_digest
from pydantic import TypeAdapter, ValidationError

from just_dna_enricher.lane_io import inspecting, is_directory, readable_file
from just_dna_enricher.licensing import PGS_TERMS, sidecar_path
from just_dna_enricher.locations import _PGS_MIRROR, SNAPSHOT_DATA_DIRNAME, _pgs_directory
from just_dna_enricher.pgs import (
    PgsCatalogClient,
    PgsCatalogError,
    PgsCatalogRetired,
    PgsCatalogUnavailable,
    _expected_md5,
)
from just_dna_enricher.verification import examples, ran, skipped

logger = logging.getLogger(__name__)

_ADDITIVE: frozenset[str] = frozenset(
    {"beta", "log(or)", "ln(or)", "log(hr)", "log2(or)", "unweighted", "nr"}
)
_RATIOS: frozenset[str] = frozenset({"or", "hr", "or/hr", "odds ratio", "hazard ratio"})
_FLAGS = ("is_dominant", "is_recessive", "is_interaction", "is_haplotype", "is_diplotype")
_DOSAGES = ("dosage_0_weight", "dosage_1_weight", "dosage_2_weight")


@dataclass
class ScoreReport:
    """One bound score's answer: its `scoring_digest` outcome, the reason, and the counts the run reports."""

    outcome: str = "unverifiable"
    reason: str = ""
    digest: str | None = None
    position_disagreements: int | None = None
    missing_other_alleles: int | None = None
    weight_type: str | None = None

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


def _check_size(count: int, max_score_terms: int | None, *, streaming: bool = False) -> None:
    if max_score_terms is not None and count > max_score_terms:
        prefix = "at least " if streaming else ""
        raise ValueError(f"{prefix}{count} terms exceed max_score_terms={max_score_terms}")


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
    return rows, header.get("license")


@dataclass
class _Score:
    rows: list[CatalogScoreTermRow]
    license: str | None
    origin: str
    digest: str = field(init=False)

    def __post_init__(self) -> None:
        self.digest = scoring_digest(self.rows)


def _local(path: Path, score: str, build: str, *, max_score_terms: int | None) -> _Score:
    sidecar = path.with_suffix(path.suffix + ".md5")
    status = "MD5 absent"
    with path.open("rb") as raw:
        if readable_file(sidecar):
            expected = _expected_md5(sidecar.read_text(encoding="utf-8"), path.name)
            digest = hashlib.file_digest(raw, lambda: hashlib.md5(usedforsecurity=False))
            if digest.hexdigest() != expected:
                raise ValueError("local scoring file MD5 mismatch")
            raw.seek(0)
            status = "MD5 verified"
        with gzip.open(raw, "rt", encoding="utf-8-sig", newline="") as stream:
            rows, license_text = _read_file(stream, score, build, max_score_terms=max_score_terms)
    return _Score(rows, license_text, f"local file ({status})")


def _parquet(path: Path, *, max_score_terms: int | None) -> pl.DataFrame:
    # Count from the footer before allocating a frame. The declared variants_number can understate it.
    if max_score_terms is not None:
        count = pl.scan_parquet(path).select(pl.len()).collect().item()
        _check_size(count, max_score_terms)
    return pl.read_parquet(path)


def _mirror(
    folder: Path, score: str, build: str, *, published: str | None, max_score_terms: int | None
) -> _Score:
    try:
        info = huggingface_hub.HfApi().dataset_info(_PGS_MIRROR)
        if not info.last_modified or not info.sha:
            raise ValueError("undated or unpinned PGS mirror")
        path = Path(
            huggingface_hub.hf_hub_download(
                repo_id=_PGS_MIRROR,
                filename=f"data/scores/{score}_hmPOS_{build}.parquet",
                repo_type="dataset",
                revision=info.sha,
                cache_dir=folder,
            )
        )
    except (httpx.HTTPError, OSError, RuntimeError, ValueError) as exc:
        raise PgsCatalogError(f"PGS mirror unavailable: {exc}") from exc
    raw = pl.read_parquet_metadata(path).get("pgs_catalog_header")
    if not raw:
        raise ValueError("missing pgs_catalog_header")
    header = TypeAdapter(dict[str, str]).validate_json(raw)
    frame = _parquet(path, max_score_terms=max_score_terms)
    cells = ({k: "" if v is None else str(v) for k, v in row.items()} for row in frame.iter_rows(named=True))
    rows, license_text = _parse(header, cells, score, build, max_score_terms=max_score_terms)
    return _Score(rows, license_text or published, f"just-prs mirror {info.last_modified.date()}")


def _fetch(client: PgsCatalogClient, score: str, build: str, *, max_score_terms: int | None) -> _Score:
    published: str | None = None
    with TemporaryDirectory() as folder:
        path = Path(folder) / "terms.gz"
        try:
            record = client.score(score)
            declared = record.get("variants_number")
            if isinstance(declared, int) and not isinstance(declared, bool):
                _check_size(declared, max_score_terms)
            stated = record.get("license")
            if stated is not None and not isinstance(stated, str):
                raise ValueError("score record license is not text")
            published = stated
            client.download_scoring_file(score, build, path)
        except PgsCatalogUnavailable as exc:
            # A checksum, decoding or record-shape failure is an answer we cannot trust.
            if isinstance(exc, PgsCatalogRetired) or (
                exc.__cause__ is not None and not isinstance(exc.__cause__, httpx.TransportError)
            ):
                raise
            return _mirror(Path(folder), score, build, published=published, max_score_terms=max_score_terms)
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
            rows, license_text = _read_file(stream, score, build, max_score_terms=max_score_terms)
    return _Score(rows, license_text or published, "EBI")


def _store(path: Path, answer: _Score) -> None:
    # A score, its licence and provenance become visible in a single rename. Scores have
    # independent releases, so there is no lane-wide release record to replace.
    frame = pl.DataFrame(
        {name: [getattr(row, name) for row in answer.rows] for name in CatalogScoreTermRow.model_fields}
    )
    metadata = {"origin": answer.origin, "scoring_digest": answer.digest}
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
    answer = _Score(rows, metadata.get("license"), f"local cache ({metadata['origin']})")
    if answer.digest != metadata["scoring_digest"]:
        raise ValueError("invalid cached score or digest")
    return answer


def _input(
    client: PgsCatalogClient,
    score: str,
    build: str,
    *,
    pgs_file: Path | None,
    offline: bool,
    max_score_terms: int | None,
) -> _Score | None:
    stem = f"{score}_hmPOS_{build}"
    if pgs_file is not None:
        local = pgs_file / f"{stem}.txt.gz" if is_directory(pgs_file) else pgs_file
        if local.name == f"{stem}.txt.gz" and readable_file(local):
            return _local(local, score, build, max_score_terms=max_score_terms)
    cache = _pgs_directory() / SNAPSHOT_DATA_DIRNAME / f"{stem}.parquet"
    if readable_file(cache):
        return _cached(cache, score, build, max_score_terms=max_score_terms)
    if offline:
        return None
    answer = _fetch(client, score, build, max_score_terms=max_score_terms)
    try:
        _store(cache, answer)
    except (OSError, pl.exceptions.PolarsError) as exc:
        logger.warning("Could not cache Catalog score %s: %s", score, exc)
    return answer


def prepare_catalog_terms(
    spec: Path,
    build: str,
    *,
    offline: bool,
    rederive: bool,
    strict: bool,
    client: PgsCatalogClient | None,
    error: type[Exception],
    pgs_file: Path | None = None,
    max_score_terms: int | None = None,
) -> CatalogTerms:
    """Materialize each bound score's harmonized file for `build`, lossless or refused by name.

    A score the Catalog could not serve, or whose file the model cannot hold, keeps its prior rows and is
    `unverifiable` with its reason. Offline consults local inputs only. The lane can retain a fetched
    score here, but only `commit_catalog_terms` writes the module.
    """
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
    if pgs_file is not None:
        with inspecting(pgs_file, error):
            if not is_directory(pgs_file) and (
                not readable_file(pgs_file)
                or pgs_file.name not in {f"{score}_hmPOS_{build}.txt.gz" for score in bound}
            ):
                raise error(f"expected a harmonized file for a bound score on {build}: {pgs_file}")
    origins: dict[str, str] = {}
    existing: dict[str, list[CatalogScoreTermRow]] = defaultdict(list)
    if path.exists():
        rows, errors, _ = load_csv_rows(path, CatalogScoreTermRow, path.name)
        if errors:
            raise error(f"existing {path.name} is invalid: {errors[0]}")
        for row in rows:
            existing[row.pgs_id].append(row)
    with nullcontext(client) if client is not None else PgsCatalogClient() as catalog:
        for score, binding in sorted(bound.items()):
            report = plan.reports[score] = ScoreReport()
            prior = existing.get(score, [])
            fresh = rederive or not prior or any(r.source_build != build for r in prior)
            try:
                answer = (
                    _input(
                        catalog,
                        score,
                        build,
                        pgs_file=pgs_file,
                        offline=offline,
                        max_score_terms=max_score_terms,
                    )
                    if fresh
                    else None
                )
                if answer is not None:
                    terms = answer.rows
                    origins[score] = answer.origin
                elif offline:
                    report.reason = "nobody asked (--offline)"
                    if prior and all(r.source_build == build for r in prior):
                        try:
                            report.digest = scoring_digest(prior)
                            report.reason += ", stored table"
                        except ValueError as exc:
                            report.reason += f", stored digest unavailable ({exc})"
                    plan.rows.extend(prior)
                    continue
                else:
                    terms = prior
                    origins[score] = "stored table"
                report.digest = answer.digest if answer is not None else scoring_digest(terms)
            except (
                PgsCatalogError,
                OSError,
                EOFError,
                zlib.error,
                csv.Error,
                ValueError,
                pl.exceptions.PolarsError,
            ) as exc:
                report.reason = str(exc)
                plan.rows.extend(prior)
                continue
            if binding.scoring_digest is None:
                report.reason = "no stated digest"
            else:
                report.outcome = "verified" if report.digest == binding.scoring_digest else "mismatch"
                if report.outcome == "mismatch":
                    report.reason = f"stated {binding.scoring_digest}"
            plan.rows.extend(terms)
            if answer is not None:
                plan.changed = True
                plan.licenses[terms[0].source] = answer.license
    plan.changed |= bool(existing.keys() - bound.keys()) and not offline
    if plan.reports:
        plan.records.append(_report(plan, offline, strict, error, origins=origins))
    return plan


def _report(
    plan: CatalogTerms, offline: bool, strict: bool, error: type[Exception], *, origins: dict[str, str]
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
    if origins:
        sources = [f"{score} {origin}" for score, origin in origins.items()]
        details.append(f"{len(sources)} score input(s): {examples(sources)}")
    detail = ". ".join(details)
    if unknown := groups.get("unverifiable"):
        logger.warning("%d score(s) unverifiable: %s", len(unknown), examples(unknown))
    if mismatches := groups.get("mismatch"):
        if strict:
            raise error(f"scoring digest mismatch for {len(mismatches)} score(s): {examples(mismatches)}")
        logger.warning("scoring digest mismatch for %d score(s): %s", len(mismatches), examples(mismatches))
    if offline and not origins:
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
