"""Compare the resolution of each authored HLA allele name with the curators' release."""

import csv
import logging
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Protocol, runtime_checkable

from just_dna_compiler.compiler import load_csv_rows
from just_dna_compiler.compiler.tables import TABLE_KINDS
from just_dna_format.findings import CodedWarning
from just_dna_format.pgx import HLA_ALLELE_PATTERN, HLA_GENE_PREFIX, is_hla_gene
from just_dna_format.spelling import gene_key

from just_dna_enricher.download import ensure_ipd_imgt_hla_snapshot
from just_dna_enricher.ipd_imgt_hla_build import AlleleLists, IpdHlaUnavailable, load_lists
from just_dna_enricher.ipd_imgt_hla_snapshot import IpdHlaSnapshotError
from just_dna_enricher.licensing import (
    IPD_IMGT_HLA_TERMS,
    effective_declared_use,
    merge_sources_file,
    withdraw_stale_dataset,
)
from just_dna_enricher.locations import inspect_ipd_imgt_hla_reference
from just_dna_enricher.net import could_not_ask_reason
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.verification import DETAIL_LIMIT, examples

#: Reports HLA allele-name findings and checks skipped for lack of readable input.
logger = logging.getLogger(__name__)


type _NameLocations = dict[str, list[str]]


@runtime_checkable
class _GeneRow(Protocol):
    gene: str | None


def _read_name_locations(
    directory: Path, *, error: type[Exception], tables_read: list[str] | None
) -> _NameLocations:
    locations: _NameLocations = {}
    for filename, _, model in TABLE_KINDS:
        columns = model.HAPLOTYPE_NAME_COLUMNS
        if not columns or "gene" not in model.model_fields or not (directory / filename).exists():
            continue
        try:
            rows, errors, _ = load_csv_rows(directory / filename, model, filename)
        except (OSError, UnicodeError, csv.Error) as exc:
            raise error(f"{filename} could not be read: {exc}") from exc
        if errors:
            raise error(f"{filename} is invalid: {errors[0]}")
        if tables_read is not None:
            tables_read.append(filename)
        for number, row in enumerate(rows, start=2):
            if not isinstance(row, _GeneRow):
                raise TypeError(f"{type(row).__name__} lacks gene")
            if row.gene is None or not is_hla_gene(row.gene):
                continue
            locus = gene_key(row.gene)[len(HLA_GENE_PREFIX) :].upper()
            # A homozygous pair is one occurrence of its name on this row.
            for allele in dict.fromkeys(getattr(row, col) for col in columns):
                if HLA_ALLELE_PATTERN.fullmatch(allele):
                    locations.setdefault(locus + allele, []).append(f"{filename} row {number}")
    return locations


def authored_names(
    directory: Path, *, error: type[Exception], tables_read: list[str] | None = None
) -> set[str]:
    """Read distinct IPD names at their authored resolution and record the successfully loaded tables."""
    return set(_read_name_locations(directory, error=error, tables_read=tables_read))


def _assignments(listed: set[str]) -> set[str]:
    """A shorter name can specify an expression suffix. Match it at its own resolution."""
    assignments = listed.copy()
    for name in listed:
        gene, star, allele = name.partition("*")
        parsed = HLA_ALLELE_PATTERN.fullmatch(star + allele)
        if parsed is None:  # the upstream list also contains names outside RM334's authored grammar
            continue
        fields = parsed["fields"].split(":")
        for width in range(2, len(fields)):
            prefix = gene + "*" + ":".join(fields[:width])
            assignments.add(prefix)
            assignments.add(prefix + parsed["suffix"])
    return assignments


@dataclass(frozen=True)
class HlaAssignmentCheck:
    """The assignment check's subjects and findings. Zero means all names were assigned. None withholds the count."""

    subjects: int
    findings: int | None
    detail: str
    release: str | None = None
    notice: str | None = None
    skipped: str | None = None
    licence_text: str | None = None
    assigned_summary: str | None = None


def _authored_rows(findings: set[str], names: set[str] | dict[str, list[str]]) -> str:
    if not isinstance(names, dict):
        return ""
    # The same cap as the names: a per-row list may not become the message (`examples`).
    return "".join(
        f"\nAuthored rows for {name}: {examples(names[name])}" for name in sorted(findings)[:DETAIL_LIMIT]
    )


def compare(names: set[str] | dict[str, list[str]], lists: AlleleLists) -> HlaAssignmentCheck:
    """Count deleted and unassigned names in this release after matching assignments at authored resolution."""
    subjects = set(names)
    assigned = subjects & _assignments(lists.assigned)
    deleted = (subjects - assigned) & lists.deleted.keys()
    absent = subjects - assigned - deleted
    assigned_summary = (
        f"{len(assigned)} assigned HLA allele name(s) in {lists.release}: {examples(sorted(assigned))}"
        if assigned
        else None
    )
    summary = [assigned_summary] if assigned_summary else []
    warnings: list[CodedWarning] = []
    if deleted:
        quoted = [f"{name} ({lists.deleted[name]!r})" for name in sorted(deleted)]
        warnings.append(
            CodedWarning(
                "hla_allele_deleted",
                f"{len(deleted)} deleted HLA allele name(s) in {lists.release}: {examples(quoted)}"
                + _authored_rows(deleted, names),
            )
        )
    if absent:
        warnings.append(
            CodedWarning(
                "hla_allele_not_assigned",
                f"{len(absent)} HLA allele name(s) not assigned in release {lists.release}: {examples(sorted(absent))}"
                + _authored_rows(absent, names),
            )
        )
    for warning in warnings:
        logger.warning("%s: %s", warning.code, warning)
        summary.append(f"{warning.code}: {warning}")
    return HlaAssignmentCheck(
        len(names),
        len(deleted) + len(absent),
        "\n".join(summary),
        lists.release,
        lists.notice,
        assigned_summary=assigned_summary,
        licence_text=lists.licence_text,
    )


def check_names(
    directory: Path, names: set[str] | dict[str, list[str]], *, offline: bool, download: bool
) -> HlaAssignmentCheck | None:
    """Check names against the local or requested snapshot. An empty roster returns None.

    A roster with no usable reference returns a check with findings=None and the reason it was skipped.
    """
    require_species(directory, pass_name=check_names.__name__)
    return _check_names(directory, names, offline=offline, download=download)


def _check_names(
    directory: Path, names: set[str] | dict[str, list[str]], *, offline: bool, download: bool
) -> HlaAssignmentCheck | None:
    if not names:
        return None
    try:
        reference, problem = inspect_ipd_imgt_hla_reference()
        if reference is None and problem is None and download and not offline:
            declared, _ = effective_declared_use(directory, IPD_IMGT_HLA_TERMS, "unstated")
            reference = ensure_ipd_imgt_hla_snapshot(declared_use=declared)
        if reference is not None:
            return compare(names, load_lists(reference))
        reason = "offline" if offline and problem is None else "no_reference"
        why = problem or "no local snapshot"
    except IpdHlaSnapshotError as exc:
        reason = "no_reference"
        why = str(exc)
    except (IpdHlaUnavailable, OSError) as exc:
        reason = could_not_ask_reason(exc)
        why = str(exc)
    detail = (
        f"could not ask IPD-IMGT/HLA about {len(names)} allele name(s) ({examples(sorted(names))}): {why}"
    )
    logger.warning("%s", detail)
    return HlaAssignmentCheck(len(names), None, detail, skipped=reason)


def check_module_names(directory: Path, *, offline: bool, download: bool) -> HlaAssignmentCheck | None:
    """Report the actual roster alongside its answer, including why an input could not be read."""
    require_species(directory, pass_name=check_module_names.__name__)
    tables: list[str] = []
    try:
        names = _read_name_locations(directory, error=IpdHlaUnavailable, tables_read=tables)
    except IpdHlaUnavailable as exc:
        detail = f"Could not check HLA assignments: {exc}"
        logger.warning("%s", detail)
        check: HlaAssignmentCheck | None = HlaAssignmentCheck(0, None, detail, skipped="unsupported")
    else:
        check = _check_names(directory, names, offline=offline, download=download)
    if check is None or not tables:
        return check
    return replace(check, detail=f"Names read from {', '.join(tables)}.\n{check.detail}")


def record_attribution(
    directory: Path, release: str, notice: str, licence_text: str, *, error: type[Exception]
) -> None:
    """As with the PGx checks, credit the source at the annotation layer only when it answered."""
    required_notice = notice.strip()
    terms = replace(IPD_IMGT_HLA_TERMS, notice=required_notice)
    declared, _ = effective_declared_use(directory, terms, "unstated")
    row = terms.row("annotation", declared_use=declared, dataset=release, license_text=licence_text)
    # Merged and never clobbered: a licence row the author already wrote keeps its own notice
    # (@sidecar-authoritative); `license_sha256` pins the full tagged licence either way.
    merge_sources_file([row], directory, error=error)
    withdraw_stale_dataset(directory, terms.source, "annotation", release, error=error)
