"""ClinGen dosage sensitivity — the gene-level authority beside gnomAD's constraint (0.5).

gnomAD tells you how *intolerant of variation* a gene looks in a population sample; ClinGen tells you
whether a curated expert panel found evidence that losing (haploinsufficiency) or gaining
(triplosensitivity) a copy actually causes disease. Different questions, different evidence, so they
are separate rows in `gene_metrics.csv` sharing a gene and naming their own `dataset` — never merged
into one row, which would put a statistical estimate and a curated verdict under one provenance.

**Free, and that matters here.** Every pharmacogenomics upstream this workspace touches is
CC BY-SA plus a bar on sale; ClinGen is not, so a module built on dosage sensitivity stays sellable.
The `SourceRow` this pass emits records that rather than leaving it to be assumed.

**Three shapes in the source file that would break a naive reader**, all found by reading the real
file rather than its documentation:

* The ratings are **numeric codes that are not ordinal**. `{0,1,2,3}` grade increasing evidence, but
  `30` means "gene associated with autosomal recessive phenotype" and `40` means "dosage sensitivity
  unlikely". Sorting on the raw number ranks `40` above `3` — the reverse of the meaning — so the
  codes are decoded to `vocab.VALID_DOSAGE_SENSITIVITY` terms at this boundary and never stored raw.
* The triplosensitivity column carries a literal **`"Not yet evaluated"`** (210 of 1,520 genes at the
  2026-08-01 release). It is an absence, not a rating, so it becomes `None` — and it is what makes an
  `int(cell)` reader crash on one file in seven.
* The file starts with **six `#` comment lines**, the last of which is the real header, so it is
  neither a plain TSV nor a comment-free one.

Reports, never repairs, like every other check in this tier: a gene ClinGen has not curated gets no
row rather than a fabricated "no evidence" one, because "not curated" and "curated as no evidence"
are different facts and the file distinguishes them.
"""

import csv
import io
import logging
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx
from just_dna_compiler.compiler import load_csv_rows
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.normalize import now_utc_iso
from just_dna_format.sources import SourceRow
from just_dna_format.spelling import gene_key
from just_dna_format.vocab import DOSAGE_SENSITIVITY_BY_CODE

from just_dna_enricher.gene_metrics import _write_gene_metrics_csv, module_genes
from just_dna_enricher.licensing import (
    CLINGEN_TERMS,
    _on_commit,
    record_table_sources,
    require_sources_file,
    sidecar_path,
)
from just_dna_enricher.net import EndpointRetired, raise_if_retired, release_dataset, stated_release
from just_dna_enricher.pass_species import _require_species

logger = logging.getLogger(__name__)

DEFAULT_CLINGEN_URL = "https://ftp.clinicalgenome.org/ClinGen_gene_curation_list_GRCh38.tsv"
CLINGEN_SOURCE = CLINGEN_TERMS.source
#: The bare lane a dosage row carries when the file states no release (`release_dataset`).
DOSAGE_LANE = "clingen_dosage"
# The header line the file's comment block ends with (see the module docstring).
_HEADER_PREFIX = "#Gene Symbol"
_NOT_EVALUATED = "not yet evaluated"
# The release line's form, `%d %b,%Y` (`#12 Dec,2026`), read with a fixed month table rather than
# `strptime`, whose `%b` follows the host's LC_TIME: a host that set a German locale would read no
# date at all, silently (RM540).
_RELEASE_RE = re.compile(r"(\d{1,2}) ([A-Za-z]{3}),\s*(\d{4})")
_MONTHS = {
    name: number
    for number, name in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), start=1
    )
}


class ClinGenError(RuntimeError):
    """A ClinGen fetch or parse failed in a way the caller must see."""


class ClinGenUnavailable(ClinGenError):
    """The curation list could not be fetched, so ClinGen was never actually asked (RM101).

    A subclass rather than a second exception, so every existing `except ClinGenError` still catches
    it (P3 — additive within a major). It exists because `ClinGenError` covered **two opposite
    histories**: the curation list could not be fetched (`fetch_curation_list`), or a local
    `gene_metrics.csv` this module was handed will not parse. Only the first means the source was
    asked. A caller could separate them until now only by reading `exc.__cause__` — chained from
    `httpx.HTTPError` for the fetch and raised bare for the table — which is a private detail to
    depend on, and the alternative of matching the message is worse: neither string is pinned as an
    API, so a reword would silently flip a consumer's verdict from "unchecked" to "your table is
    broken".
    """


class ClinGenRetired(ClinGenUnavailable, EndpointRetired):
    """The source answered HTTP 410: it retired the gene-curation list (RM361, audit round 2).

    Its lane's `ClinGenUnavailable`, so every handler still catches it; marked `EndpointRetired`, so
    the reason is `retired` and the message says the file moved and to upgrade, never that the
    host was down.
    """


@dataclass
class DosageRating:
    """One gene's curated dosage sensitivity, decoded."""

    gene: str
    haploinsufficiency: str | None = None
    triplosensitivity: str | None = None


@dataclass
class ClinGenResult:
    rows: list[GeneMetricsRow]
    covered: list[str]
    missing: list[str]
    dataset: str
    source_row: SourceRow | None = None
    #: The pass did not run because the deployment is offline and ClinGen is a live download (RM39).
    #: A first-class answer a caller can render — *"the dosage pass did not run because this
    #: deployment is offline"* — and distinct both from "it ran and found nothing" (`missing`) and
    #: from a failure. `FrequencyResult.skipped_offline` is the shape this copies.
    skipped_offline: bool = False


def decode_rating(cell: str | None) -> str | None:
    """One ClinGen score cell → a `VALID_DOSAGE_SENSITIVITY` term, or `None`.

    `None` for blank, for `"Not yet evaluated"`, and for any code the mapping does not know — an
    unrecognized code is a signal that ClinGen added a rating this release does not model, and
    guessing at it would be worse than recording nothing."""
    if cell is None:
        return None
    text = cell.strip()
    if not text or text.lower() == _NOT_EVALUATED:
        return None
    try:
        code = int(text)
    except ValueError:
        logger.warning("ClinGen dosage rating is not a known code, leaving it unset: %r", text)
        return None
    term = DOSAGE_SENSITIVITY_BY_CODE.get(code)
    if term is None:
        logger.warning("ClinGen dosage code %d is not in this release's mapping, leaving it unset", code)
    return term


def parse_curation_list(text: str) -> tuple[dict[str, DosageRating], str | None]:
    """Parse the gene-curation TSV → `{gene: DosageRating}` plus the release date it declares.

    The release line (`#01 Aug,2026`) is the only version this file carries — ClinGen publishes no
    numbered release — so it becomes the `dataset` label the same way the ClinPGx snapshot uses its
    `CREATED_<date>` marker. `None` when the file states no release line (RM361), never a word."""
    lines = text.splitlines()
    header_index = next((i for i, line in enumerate(lines) if line.startswith(_HEADER_PREFIX)), None)
    if header_index is None:
        raise ClinGenError(
            f"ClinGen curation list has no {_HEADER_PREFIX!r} header line — the file layout changed"
        )
    released = next(
        (line.lstrip("#").strip() for line in lines[:header_index] if line[1:2].isdigit()),
        None,
    )
    body = [lines[header_index].lstrip("#"), *lines[header_index + 1 :]]
    reader = csv.DictReader(io.StringIO("\n".join(body)), delimiter="\t")

    ratings: dict[str, DosageRating] = {}
    for record in reader:
        gene = (record.get("Gene Symbol") or "").strip()
        if not gene:
            continue
        ratings[gene] = DosageRating(
            gene=gene,
            haploinsufficiency=decode_rating(record.get("Haploinsufficiency Score")),
            triplosensitivity=decode_rating(record.get("Triplosensitivity Score")),
        )
    return ratings, released


def _release_date(released: str | None) -> date | None:
    """The date a release line states (`12 Dec,2026`), or `None` when it states none that parses (RM540).

    The order of two exports is this date, never the string: `11 Dec,2026` sorts after `01 Jan,2027`."""
    match = _RELEASE_RE.fullmatch((released or "").strip())
    month = _MONTHS.get(match.group(2).lower()) if match else None
    if match is None or month is None:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1)))
    except ValueError:
        return None


def _label_date(dataset: str | None) -> date | None:
    """The export date a ClinGen dosage row's `dataset` label states, or `None` (the bare lane, RM361)."""
    label = stated_release(dataset, DOSAGE_LANE)
    prefix = f"{DOSAGE_LANE}_"
    if label is None or not label.startswith(prefix):
        return None
    return _release_date(label[len(prefix) :])


def _unchanged_since_newest(rows: list[GeneMetricsRow], candidate: GeneMetricsRow) -> bool:
    """True when the newest of a gene's ClinGen rows states the candidate's two ratings (RM540).

    Newest by the date each label states. Any row with no readable date makes the newest unknown, so
    the answer is False and the caller writes a row, the side that loses nothing; so is a tie on the
    newest date whose rows disagree. Only the newest row is compared, never any row: ratings that went
    A, B and back to A are a curation change, and the third export gets its row."""
    dated = []
    for row in rows:
        when = _label_date(row.dataset)
        if when is None:
            return False
        dated.append((when, row))
    if not dated:
        return False
    newest = max(when for when, _ in dated)
    ratings = (candidate.haploinsufficiency, candidate.triplosensitivity)
    return all(
        (row.haploinsufficiency, row.triplosensitivity) == ratings for when, row in dated if when == newest
    )


def fetch_curation_list(url: str = DEFAULT_CLINGEN_URL, *, timeout: float = 60.0) -> str:
    """Download the gene-curation list (a few hundred KB — small enough to fetch whole)."""
    try:
        response = httpx.get(url, timeout=timeout, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise_if_retired(exc, ClinGenRetired, "ClinGen")
        raise ClinGenUnavailable(f"could not fetch the ClinGen curation list from {url}: {exc}") from exc
    return response.text


def enrich_dosage_sensitivity(
    spec_dir: Path,
    *,
    mode: str = "best_effort",
    declared_use: str = "unstated",
    offline: bool = False,
    write: bool = True,
    curation_text: str | None = None,
    url: str = DEFAULT_CLINGEN_URL,
) -> ClinGenResult:
    """Add ClinGen dosage rows to `gene_metrics.csv` for the genes `variants.csv` names.

    Existing rows are authoritative and merged, never clobbered — the standing rule for every pass.
    A gene ClinGen has not curated is reported as missing and gets no row: unlike gnomAD's
    "looked up, genuinely absent", ClinGen's silence means *nobody has assessed this yet*, which is
    not a fact about the gene.

    **A pass that covers nothing writes no licence row either** (S77). `licensing.csv` travels to the
    registry and is read as *this module uses this source*; recording ClinGen for a module ClinGen
    curates no gene of is a false statement in a published artifact, and it fires the
    licence-disagreement warning against a conflict that does not exist. `ClinGenResult.source_row` is
    still populated, so a caller can see the terms of what was consulted — that is a different fact
    and it has a different home.

    **A new export date is not a new row (RM540, S196).** ClinGen regenerates the curation list on a
    schedule, and its date line is the row's `dataset` label, so a gene used to gain an identical row
    per export. A gene whose newest ClinGen row (by the date its label states, never string order)
    states the same `haploinsufficiency` and `triplosensitivity` as this run's file gets no new row:
    the existing row and its label stand, since that export's rating is still true. A gene whose
    ratings moved gets a new row, so a curation change still shows. Any ClinGen row of the gene whose
    label states no date (the bare `clingen_dosage`, RM361) withholds this skip. Such a gene is in
    neither `covered` nor `missing`, like one this run's own label already covers; a run where every
    gene is such writes no row and so no licence row.

    **`offline` (RM39).** This was the one pass in the family without the flag, so it downloaded the
    curation TSV unconditionally and the only way to stop it was to inject `curation_text=` — which
    requires the caller to have fetched the thing already, i.e. to have solved the problem the
    parameter would solve. A caller running the family under one switch had to know, out of band, that
    one member ignored it, and the cost of forgetting was silent egress from a path
    [ENRICHER.md](../../docs/ENRICHER.md) documents as making none. `enrich_frequencies` is the shape
    copied: a **no-op with a warning**, reported as `skipped_offline`, never a failure. An injected
    `curation_text` still wins, because that is not egress; ClinGen has no snapshot and this
    deliberately does not add one (that is RM38's family, and a much bigger question).
    """
    _require_species(spec_dir, pass_name=enrich_dosage_sensitivity.__name__)
    spec_dir = Path(spec_dir)
    # Through the resolver, never joined by hand (RM99): a module keeping its sidecars under
    # `derived/` (RM49) has this file there, and a pass with its own literal would read the split copy
    # and write a flat one, leaving the module with both -- the collision RM49 made an error rather
    # than a preference. `@sidecar-name-and-place`: write to the file you read.
    # Sharpest here, because `gene_metrics` writes the SAME FILE: two passes reading and
    # rewriting one table, one of them through the resolver and one not, is how a single
    # `enrich` run left a module with a `derived/` copy and a root copy that each dropped the
    # other authority's rows.
    output_path = sidecar_path(spec_dir, "gene_metrics.csv", error=ClinGenError)
    if write:
        # Fail on a placeholder or half-edited licence table now, before the fetch (S98, RM231).
        require_sources_file(spec_dir, error=ClinGenError)

    if offline and curation_text is None:
        logger.warning(
            "ClinGen dosage pass skipped: --offline. The gene-curation list is a live download with "
            "no snapshot, so this pass is a no-op offline rather than a failure. Inject the file with "
            "curation_text= if you already hold it."
        )
        return ClinGenResult(
            rows=[], covered=[], missing=[], dataset="", source_row=None, skipped_offline=True
        )

    existing: dict[RowKey, GeneMetricsRow] = {}
    if output_path.exists():
        rows, errors, _ = load_csv_rows(output_path, GeneMetricsRow, "gene_metrics.csv")
        if errors:
            raise ClinGenError(f"existing gene_metrics.csv is invalid: {errors[0]}")
        for row in rows:
            existing[merge_key(row)] = row

    ratings, released = parse_curation_list(curation_text or fetch_curation_list(url))
    dataset = release_dataset(DOSAGE_LANE, released)
    fetched_at = now_utc_iso()

    out: list[GeneMetricsRow] = list(existing.values())
    covered: list[str] = []
    missing: list[str] = []
    # Read off the rows rather than rebuilding the merge key here — same reason the dict now reads
    # `GeneMetricsRow._KEY_FIELDS` instead of restating `(gene, dataset)` (S51).
    # Both sides by `gene_key` (RM363): ClinGen writes `APOE`, and an authored `Apoe` is that gene.
    done = {gene_key(row.gene) for row in existing.values() if row.dataset == dataset}
    # Every ClinGen row a gene already has, for the newest-row comparison (RM540).
    earlier: dict[str, list[GeneMetricsRow]] = {}
    for row in existing.values():
        if row.source == CLINGEN_SOURCE:
            earlier.setdefault(gene_key(row.gene), []).append(row)
    rated = {gene_key(symbol): rating for symbol, rating in ratings.items()}
    unchanged: list[str] = []
    for gene in module_genes(spec_dir):
        if gene_key(gene) in done:
            continue
        rating = rated.get(gene_key(gene))
        if rating is None or (rating.haploinsufficiency is None and rating.triplosensitivity is None):
            missing.append(gene)
            continue
        candidate = GeneMetricsRow(
            gene=gene,
            dataset=dataset,
            source=CLINGEN_SOURCE,
            status="resolved",
            fetched_at=fetched_at,
            haploinsufficiency=rating.haploinsufficiency,
            triplosensitivity=rating.triplosensitivity,
        )
        # Compared as the model stores the two ratings, so a spelling the validator normalizes on an
        # existing row cannot read as a change.
        if _unchanged_since_newest(earlier.get(gene_key(gene), []), candidate):
            unchanged.append(gene)
            continue
        covered.append(gene)
        out.append(candidate)
    if unchanged:
        logger.info(
            "ClinGen dosage: %d gene(s) state the same ratings as their newest ClinGen row; no new row "
            "for %s (RM540)",
            len(unchanged),
            dataset,
        )

    out.sort(key=lambda r: (r.gene, r.dataset))
    if mode == "strict" and missing:
        raise ClinGenError(
            f"strict dosage enrichment: {len(missing)} gene(s) are not in the ClinGen curation "
            f"list: {sorted(set(missing))}. ClinGen curates a subset by design (1,520 genes at "
            f"{released}), so this is usually correct rather than an error — use mode='best_effort'."
        )
    # The terms live beside the other sources in `licensing`, not here — one place per service, so the
    # endpoint and its terms cannot drift apart.
    #
    # **Built whatever happened, written only if this pass put a row in the table (S77).** The two are
    # different questions and the result carries the row either way, so a caller can see the terms of
    # what was consulted. What reaches `licensing.csv` is the narrower claim: `sources.csv` travels to
    # the registry and is read as *this module uses this source*, which is false of a module ClinGen
    # curates nothing for. The reported case is a single-variant `SIRT6` module — not on ClinGen's
    # list, so the pass looked, wrote no `gene_metrics.csv` row, and recorded an obligation anyway.
    # Two costs, and the second is the expensive one: the declaration is a false statement in a
    # published artifact, and it fires `declared_license_disagrees` against a module whose declared
    # licence never met ClinGen's, sending an author to adjudicate a conflict that does not exist.
    #
    # **The compiler cannot catch it**, which is why the guard belongs here: `_source_checks`'s orphan
    # warning exempts the `annotation` layer deliberately (RM46), so an annotation-layer row nothing
    # uses is silent by design. This pass is the only party that knows whether it contributed.
    #
    # **Derived from the rows, the way every sibling pass already does it.** `gene_metrics`,
    # `frequencies`, `assertions` and `gene_validity` all pass `{row.source for row in out}` to
    # `record_source_terms`, so an empty pass records nothing — checked, all four. `clingen.py` alone
    # built a fixed row and wrote it unconditionally, which is the same defect shape as a check that
    # cannot fail: a declaration appearing whether or not the source contributed says nothing about
    # what the module contains. `covered` rather than `out` is the predicate because `out` carries the
    # rows a *previous* run merged in, whose terms are already recorded.
    source_row = CLINGEN_TERMS.row("annotation", declared_use=declared_use, dataset=dataset)
    if write:
        # A pass that CONTRIBUTES from a source records it, exactly as the PGx passes do. ClinGen's CC0
        # makes no difference either way: the compile gate reads `sources.csv` and nothing else, so a
        # source that fed a row and is unrecorded is one the module cannot account for — and CC0 asks
        # for attribution, which is a thing this table exists to carry. Inside the table's commit, so
        # neither file exists without the other (S98, RM231).
        _write_gene_metrics_csv(
            out,
            output_path,
            before_commit=(
                # Labelled by the release every committed ClinGen row states (RM373); the table's gnomAD
                # rows are another pass's and name another source.
                (
                    _on_commit(
                        lambda: record_table_sources(
                            {
                                CLINGEN_SOURCE: [
                                    stated_release(row.dataset, DOSAGE_LANE)
                                    for row in out
                                    if row.source == CLINGEN_SOURCE
                                ]
                            },
                            source_row.layer,
                            spec_dir,
                            error=ClinGenError,
                            # A routine merge declares nothing, so it retires no licence row (RM383).
                            answered_every_row=False,
                            declared_use=declared_use,
                        )
                    )
                )
                if covered
                else None
            ),
        )
    return ClinGenResult(
        rows=out,
        covered=sorted(set(covered)),
        missing=sorted(set(missing)),
        dataset=dataset,
        source_row=source_row,
    )
