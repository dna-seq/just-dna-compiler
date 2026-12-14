"""Materialize one lossless, build-specific Catalog base per bound score."""

import csv
import gzip
import logging
import zlib
from collections import defaultdict
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TextIO

from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.scoring import _binding_errors
from just_dna_compiler.compiler.tables import CATALOG_SCORE_TERMS_CSV
from just_dna_format.keys import RowKey, merge_key, render, row_key
from just_dna_format.layout import atomic_writer, nothing_to_write
from just_dna_format.manifest import VerificationRecord
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow, scoring_digest
from pydantic import ValidationError

from just_dna_enricher.licensing import PGS_TERMS, sidecar_path
from just_dna_enricher.pgs import PgsCatalogClient, PgsCatalogError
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


@dataclass
class CatalogTerms:
    """The planned `catalog_score_terms.csv`: its rows, per-score reports, licence texts and the record."""

    path: Path
    rows: list[CatalogScoreTermRow] = field(default_factory=list)
    reports: dict[str, ScoreReport] = field(default_factory=dict)
    licenses: dict[str, str | None] = field(default_factory=dict)
    records: list[VerificationRecord] = field(default_factory=list)
    changed: bool = False


def _check_additive_row(cells: dict[str, str]) -> None:
    for flag in _FLAGS:
        value = cells.get(flag)
        if value and value.casefold() != "false":
            raise ValueError(f"{flag}={value!r}")
    for dosage in _DOSAGES:
        if cells.get(dosage):
            raise ValueError(f"{dosage}={cells[dosage]!r}")


def _read_term(score: str, build: str, cells: dict[str, str]) -> CatalogScoreTermRow:
    rs_column = "hm_rsID" if cells.get("hm_rsID") else "rsID"
    columns = {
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
            {**fields, "pgs_id": score, "source_build": build, "source": f"{PGS_TERMS.source}:{score}"}
        )
    except ValidationError as exc:
        invalid = [columns[str(err["loc"][0])] for err in exc.errors() if err["loc"]]
        if invalid:
            quoted = [f"{col}={cells.get(col)!r}" for col in invalid]
            raise ValueError(f"{len(quoted)} invalid cell(s): {examples(quoted)}") from exc
        raise ValueError(f"unkeyable term: {exc.errors()[0]['msg']}") from exc


def _read_file(
    stream: TextIO, score: str, build: str, report: ScoreReport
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
    if header.get("pgs_id") != score or header.get("HmPOS_build") != build:
        raise ValueError(
            f"expected {score} on {build}, file names {header.get('pgs_id')!r} on {header.get('HmPOS_build')!r}"
        )
    weight = header.get("weight_type", "NR")
    report.weight_type = weight
    if weight.casefold() in _RATIOS:
        raise ValueError(f"ratio weight_type {weight!r}")
    if weight.casefold() not in _ADDITIVE:
        raise ValueError(f"unsupported weight_type {weight!r}")
    rows: list[CatalogScoreTermRow] = []
    loci: dict[RowKey, RowKey] = {}
    disagreements = 0
    invalid: list[str] = []
    reader = csv.DictReader(chain([line], stream), delimiter="\t", strict=True)
    if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("missing or repeated column name")
    for cells in reader:
        if None in cells or None in cells.values():
            raise ValueError("scoring row width differs from its header")
        disagreements += cells.get("hm_match_pos", "").casefold() == "false"
        _check_additive_row(cells)
        try:
            term = _read_term(score, build, cells)
        except ValueError as exc:
            invalid.append(str(exc))
            continue
        locus = row_key(term, ("chrom", "start") if term.start is not None else ("rsid",))
        alleles = row_key(term, ("effect_allele", "other_allele"))
        if locus in loci:
            kind = "repeated term" if loci[locus] == alleles else "multi-allelic site"
            raise ValueError(f"{kind} at {term.chrom}:{term.start} ({term.rsid})")
        loci[locus] = alleles
        rows.append(term)
    if invalid:
        raise ValueError(f"{len(invalid)} invalid term(s): {examples(invalid)}")
    # PGS000028 has more harmonized terms than its author-reported variants_number.
    if not rows:
        raise ValueError("scoring file contains no terms")
    report.position_disagreements = disagreements
    report.missing_other_alleles = sum(r.other_allele is None for r in rows)
    rows.sort(key=lambda row: tuple(render(part) for part in merge_key(row)))
    return rows, header.get("license")


def _fetch(
    client: PgsCatalogClient, score: str, build: str, report: ScoreReport
) -> tuple[list[CatalogScoreTermRow], str | None]:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "terms.gz"
        client.download_scoring_file(score, build, path)
        with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
            rows, license_text = _read_file(stream, score, build, report)
    published = client.score(score).get("license")
    if published is not None and not isinstance(published, str):
        raise ValueError("score record license is not text")
    return rows, license_text or published


def prepare_catalog_terms(
    spec: Path,
    build: str,
    *,
    offline: bool,
    rederive: bool,
    strict: bool,
    client: PgsCatalogClient | None,
    error: type[Exception],
) -> CatalogTerms:
    """Materialize each bound score's harmonized file for `build`, lossless or refused by name.

    A score the Catalog could not serve, or whose file the model cannot hold, keeps its prior rows and is
    `unverifiable` with its reason; `--offline` asks nothing. Writes nothing: `commit_catalog_terms` does.
    """
    path = sidecar_path(spec, CATALOG_SCORE_TERMS_CSV, error=error)
    plan = CatalogTerms(path)
    bindings: list[PgsRow] = []
    if (spec / "pgs.csv").exists():
        bindings, errors, _ = load_csv_rows(spec / "pgs.csv", PgsRow, "pgs.csv")
        if errors:
            raise error(f"pgs.csv is invalid: {errors[0]}")
    if conflicts := _binding_errors(bindings):
        raise error(f"pgs.csv has {len(conflicts)} binding conflict(s): {examples(conflicts)}")
    bound = {r.pgs_id: r for r in bindings if r.model}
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
            if offline:
                report.reason = "nobody asked (--offline)"
                if prior and all(r.source_build == build for r in prior):
                    try:
                        report.digest = scoring_digest(prior)
                        report.reason += ", stored table"
                    except ValueError as exc:
                        report.reason += f", stored digest unavailable ({exc})"
                plan.rows.extend(prior)
                continue
            fresh = rederive or not prior or any(r.source_build != build for r in prior)
            try:
                if fresh:
                    terms, license_text = _fetch(catalog, score, build, report)
                else:
                    terms = prior
                report.digest = scoring_digest(terms)
            except (PgsCatalogError, OSError, EOFError, zlib.error, csv.Error, ValueError) as exc:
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
            if fresh:
                plan.changed = True
                plan.licenses[terms[0].source] = license_text
    plan.changed |= bool(existing.keys() - bound.keys()) and not offline
    if plan.reports:
        plan.records.append(_report(plan.reports, offline, strict, error))
    return plan


def _report(
    reports: dict[str, ScoreReport], offline: bool, strict: bool, error: type[Exception]
) -> VerificationRecord:
    unknown_weights = [score for score, r in reports.items() if (r.weight_type or "").casefold() == "nr"]
    if unknown_weights:
        logger.warning(
            "%d score(s) report weight_type NR: %s. Using the Catalog effect_weight.",
            len(unknown_weights),
            examples(unknown_weights),
        )
    groups: dict[str, list[str]] = defaultdict(list)
    for score, report in reports.items():
        counts = ""
        if report.position_disagreements is not None:
            counts = (
                f"({report.position_disagreements} hm_match_pos=False, "
                f"{report.missing_other_alleles} without other_allele)"
            )
        groups[report.outcome].append(" ".join(filter(None, (score, report.reason, report.digest, counts))))
    details = [f"{len(names)} {state}: {examples(names)}" for state, names in groups.items()]
    detail = ". ".join(details)
    if unknown := groups.get("unverifiable"):
        logger.warning("%d score(s) unverifiable: %s", len(unknown), examples(unknown))
    if mismatches := groups.get("mismatch"):
        if strict:
            raise error(f"scoring digest mismatch for {len(mismatches)} score(s): {examples(mismatches)}")
        logger.warning("scoring digest mismatch for %d score(s): %s", len(mismatches), examples(mismatches))
    if offline:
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
