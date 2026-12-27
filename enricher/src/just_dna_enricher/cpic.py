"""Live CPIC queries — allele function, diplotype→phenotype, and star-allele definitions (0.5).

CPIC is a PostgREST service: open, unauthenticated, and queried with `?column=eq.value&select=…`
rather than a bespoke query language. It covers the layers PharmVar does not — a diplotype's
metabolizer phenotype and the prescribing recommendations built on it — and reaches genes outside
PharmVar's fifteen.

**CPIC curation is CC0.** After the merger, `cpicpgx.org/license/` redirects to ClinPGx's policy,
whose CPIC section covers the database and API separately. PharmVar is the naming authority for CYP
star alleles and feeds CPIC's definitions. Keep those definitions under the no-sale gate until their
coverage is clear. Function grades, phenotypes and recommendations can be read independently.

**Three shapes here do not map cleanly onto this workspace's models, and are surfaced rather than
coerced:**

* `allele_location_value.variantallele` uses IUPAC ambiguity codes (`R` for A-or-G at CYP2C19
  rs58973490). `HaplotypeRow.allele` requires plain nucleotides, and expanding `R` to two rows would
  invent two defining variants where CPIC recorded one statement. Until 0.14 such a definition was
  reported and skipped; since RM669 the drafter writes it as a row of `haplotype_open_positions.csv`
  (the position is open: either base fits), so this client classifies it and no longer reports it.
* The same column also carries **deletion/insertion and repeat notations** — `DELTCT`,
  `AAAGGGGCG(2)`, `GGA(1)` in CYP2D6 — which are *not* ambiguity codes, and were reported as if they
  were until a real CYP2D6 draft showed them. `unusable_allele_reason` names which of the two a value
  is; both are the drafter's now, a notation to spell (RM253, `cpic_notation`) and an ambiguity to write
  as an open position (RM669).
* `gene_result.activityscore` is an inequality *string* (`"≥3.0"`, `"n/a"`), not a number, so it does
  not drop into `MeasureBinRow`'s numeric `measure_min`/`measure_max`. The raw string is carried and
  the parsing left to a human, because guessing a bound from `≥3.0` means inventing the upper one.

Coordinates from `sequence_location.position` are GRCh38 and **1-based** — checked against Ensembl
for rs4986893 (chr10:94780653) — which is what this pipeline already stores. Do not convert.

**CPIC does publish a chromosome; it is on `gene`, not on `sequence_location`.** An earlier probe
looked at `sequence_location` alone (genesymbol / dbsnpid / position / chromosomelocation — no
chromosome), concluded CPIC has none, and the drafting provider therefore skipped every defining
variant CPIC gives no rsID for: 18 in CYP2C9, 14 in TPMT, 4 in NUDT15. `gene.chr` carries `chr10` for
CYP2C9, `chr6` for TPMT, `chr13` for NUDT15 (probed 2026-08-07, 132 genes). Joining it onto
`sequence_location.genesymbol` is a lookup in CPIC's own tables, not the inference the old comment
rightly refused — a star allele's defining variant is in the gene the allele belongs to, and the
location row already names that gene.
"""

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

import duckdb
import httpx
from just_dna_format.alleles import non_nucleotide_reason, symbolic_allele_defect
from just_dna_format.snapshot import SnapshotRelease, read_release
from just_dna_format.spelling import drug_key, gene_key
from tenacity import retry

from just_dna_enricher.key_compare import lane_compare
from just_dna_enricher.lane_io import parquet_files, readable_file
from just_dna_enricher.locations import SNAPSHOT_DATA_DIRNAME
from just_dna_enricher.net import (
    EndpointRetired,
    UnexpectedJsonShape,
    _jittered_backoff,
    _json_array,
    _json_number,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    attempt_floor,
    raise_if_retired,
    retry_if_transient,
)
from just_dna_enricher.parquet_reads import (
    SnapshotRow,
    _optional_integer,
    _required_text,
    _stripped_text,
    _text_cell,
)

logger = logging.getLogger(__name__)

DEFAULT_CPIC_ENDPOINT = "https://api.cpicpgx.org/v1"
CPIC_SOURCE = "cpic"


class CpicError(RuntimeError):
    """A CPIC request failed in a way the caller must see."""


class CpicRetired(CpicError, EndpointRetired):
    """CPIC answered HTTP 410: it retired the endpoint asked (RM354). A fact about the source, not an
    outage, and not retried; a `CpicError` so every existing handler still catches it."""


def unusable_allele_reason(value: str) -> str | None:
    """Why `variantallele` cannot become a `HaplotypeRow.allele`, or `None` when it can.

    **Two distinct reasons, and calling both "an IUPAC ambiguity code" was wrong.** Drafting real CYP2D6
    turned up `DELTCT`, `AAAGGGGCG(2)` and `GGA(1)` beside the genuine codes (`R`, `S`), and the message
    announced all of them as ambiguity codes — a claim about the data that is simply false for a deletion
    or a repeat, and it points an author at the wrong thing. The distinction matters for what happens
    next, too: an ambiguous base is a statement that either base fits, which `HaplotypeRow.allele` will
    never hold and which is a row of the open-positions table instead (RM669), while a structural notation
    is a **grammar gap** (RM5) that a future release may widen to hold.

    * `"ambiguity"` — every character is a nucleotide or an IUPAC ambiguity code (`R` = A or G).
    * `"symbolic"` — a symbolic/structural allele **that states no length**. RM5 made the well-formed
      ones authorable, so `<DEL:1500>` is now a perfectly good `HaplotypeRow.allele` and this function
      answers `None` for it; a lengthless `<DEL>` still cannot be used, because the compiler refuses one
      on `haplotypes.csv` in both modes. CPIC publishes neither spelling today (its own are `DELTCT` and
      `AAAGGGGCG(2)`, which are `"notation"`), so the arm is dead against the live source — it exists
      because the classifier is shared, and because a caller that cannot explain a reason is a
      `KeyError` waiting for the first source that does emit one.
    * `"notation"` — a deletion/insertion or repeat notation, not a nucleotide string at all.

    **A classification is not a verdict, and this function owes the verdict.** It delegates the
    *classification* to `just_dna_format.alleles.non_nucleotide_reason` — one definition, two callers,
    each keeping its own wording — but its own name asks whether the value can *become* a
    `HaplotypeRow.allele`, and since RM5 the answer for a well-formed symbolic allele is yes. Returning
    the bare classification made `pgx_draft` skip a defining variant the model would have accepted,
    while the message beside it said the value belongs in `allele` as written.
    """
    reason = non_nucleotide_reason(value)
    if reason != "symbolic":
        return reason
    return "symbolic" if symbolic_allele_defect(value) is not None else None


#: What each `unusable_allele_reason` means, in the author's terms: what CPIC said, and what follows.
_UNUSABLE_EXPLANATION: dict[str, str] = {
    # Not reported since RM669 (`_SPELLED_BY_THE_DRAFTER`): the drafter writes the position to
    # haplotype_open_positions.csv. Kept because this map explains every reason the classifier answers.
    "ambiguity": (
        "an IUPAC ambiguity code rather than a definite nucleotide (`R` is A-or-G) — a statement that "
        "either base fits, which is an open position rather than a defining variant"
    ),
    "symbolic": (
        "a symbolic/structural allele stating no length — the grammar holds these since RM5, but only "
        "with one (`<DEL:1500>`); without it the rule cannot be sized or matched, and the compiler "
        "refuses such a row on haplotypes.csv in both modes"
    ),
    "unobservable": (
        "VCF's `*`, the allele-missing-due-to-overlapping-deletion marker — a statement about what a "
        "sample's call could observe, not about which variant defines a haplotype. RM59 made it "
        "authorable in a `genotype`, where an observation is what the column records; a defining "
        "allele is a rule, and a rule about an allele nobody saw states nothing. Dead against the "
        "live source (CPIC publishes no `*`), and kept because the classifier is shared"
    ),
    # The third reason `non_nucleotide_reason` answers since RM58. CPIC has never been observed to write
    # it, but this map is indexed directly by `_unusable_warnings`, so an unlisted member is a KeyError
    # in a warning path rather than a missing sentence — the reason it is filled in here on the same
    # commit as the classifier gains it, and not when a real `.` first arrives.
    "missing": (
        "VCF's MISSING marker rather than an allele — a claim that there is no alternate allele at all, "
        "so there is no defining variant to record and nothing a future release could widen to hold"
    ),
}


#: The reasons this client classifies and does **not** report, because the drafter spells them (RM253).
#: `"notation"` (`DELTCT`, `INSCGGG`, `TA(8)`) used to be reported here as skipped; the drafter now
#: translates it into a VCF-anchored indel, and reports by reason only what it still cannot spell
#: (`cpic_notation.NOT_SPELLED_EXPLANATION`). A "skipped" line from here would be false for every row
#: the drafter goes on to write. `"ambiguity"` joined it with RM669 for the same reason: the drafter
#: writes each such position to `haplotype_open_positions.csv`, decoding the code there.
_SPELLED_BY_THE_DRAFTER: frozenset[str] = frozenset({"notation", "ambiguity"})


def _unusable_warnings(gene: str, by_reason: dict[str, list[str]]) -> list[str]:
    """One aggregated line per reason, with the count and a few real examples."""
    lines: list[str] = []
    for reason, entries in sorted(by_reason.items()):
        if reason in _SPELLED_BY_THE_DRAFTER:
            continue
        shown = ", ".join(entries[:3])
        rest = f" (+{len(entries) - 3} more)" if len(entries) > 3 else ""
        lines.append(
            f"{gene}: {len(entries)} defining allele(s) skipped — CPIC records "
            f"{_UNUSABLE_EXPLANATION[reason]}. e.g. {shown}{rest}."
        )
    return lines


@dataclass
class CpicAllele:
    """One star allele's function and activity value, as CPIC assigns them."""

    gene: str
    allele: str
    activity_value: float | None = None
    function_status: str | None = None


@dataclass
class CpicDiplotype:
    """One diplotype and the phenotype CPIC assigns it."""

    gene: str
    diplotype: str
    phenotype: str | None = None
    # Deliberately a string: CPIC writes inequalities ("≥3.0"), which no float can represent.
    activity_score: str | None = None


@dataclass
class CpicDefiningVariant:
    """One variant defining a CPIC allele, at a GRCh38 coordinate."""

    gene: str
    allele: str
    rsid: str | None
    chrom: str | None
    start: int | None
    variant_allele: str | None
    #: Why the allele cannot be held (`unusable_allele_reason`), or None when it can. Was a bare
    #: `ambiguous: bool`, which named only one of the two real cases — a `DELTCT` row is not ambiguous.
    unusable: str | None = None


@dataclass
class CpicRecommendation:
    """One CPIC prescribing recommendation: a (gene phenotype, drug, population) triple.

    Keyed by **phenotype**, not by diplotype — one recommendation covers every diplotype that shares
    the phenotype, which is why drafting joins on it rather than fetching per pair.
    """

    gene: str
    phenotype: str
    drug: str
    population: str
    classification: str | None = None
    recommendation: str | None = None
    implication: str | None = None
    activity_score: str | None = None


# CPIC's recommendation `classification` → `vocab.VALID_RECOMMENDATION_STRENGTH`. `n/a` is absent on
# purpose: it is CPIC recording that it did not classify, which is an empty cell here — inventing a
# member for it would let "unclassified" read as a classification.
_CLASSIFICATION_MAP: dict[str, str] = {
    "strong": "strong",
    "moderate": "moderate",
    "optional": "optional",
    "no recommendation": "no_recommendation",
}


def map_classification(raw: str | None) -> str | None:
    """CPIC's recommendation strength → this format's vocabulary, or None when it did not classify."""
    if not raw:
        return None
    return _CLASSIFICATION_MAP.get(raw.strip().lower())


# CPIC's `clinicalfunctionalstatus` prose → this workspace's `VALID_FUNCTION_STATUS` vocabulary.
# An unmapped value is carried as None rather than guessed; the raw string stays available upstream.
_FUNCTION_MAP: dict[str, str] = {
    "no function": "no_function",
    "decreased function": "decreased_function",
    "normal function": "normal_function",
    "increased function": "increased_function",
    "uncertain function": "uncertain_function",
    "unknown function": "unknown_function",
    "possible decreased function": "uncertain_function",
    "possible increased function": "uncertain_function",
}


def map_function_status(raw: str | None) -> str | None:
    """CPIC's prose → `pgx.VALID_FUNCTION_STATUS`, or None when it says something else.

    The two `possible …` values collapse to `uncertain_function`: CPIC uses them for a call it is not
    confident in, which is exactly what `uncertain` means here, and inventing new vocabulary members
    for them would make every consumer's switch statement wrong.
    """
    if not raw:
        return None
    return _FUNCTION_MAP.get(raw.strip().lower())


def normalize_chrom(value: str | None) -> str | None:
    """CPIC's `gene.chr` (`chr10`, `chrX`) → this workspace's bare contig name (`10`, `X`).

    `None` for a blank or an unplaced spelling, rather than a guess — the same rule
    `chrom_from_accession` follows in the PharmVar client.
    """
    text = (value or "").strip()
    if not text:
        return None
    return text.removeprefix("chr").removeprefix("CHR").strip() or None


def _float_or_none(value: str | float | None) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


class CpicLocation(TypedDict, total=False):
    """Sequence placement attached to a CPIC allele definition."""

    genesymbol: str
    dbsnpid: str | None
    position: int | None


class CpicRecord(TypedDict, total=False):
    """A live CPIC table row with fields determined by the requested projection."""

    name: str
    genesymbol: str
    diplotype: str
    symbol: str
    drugid: str
    chr: str | None
    ensemblid: str | None
    hgncid: str | None
    lookupmethod: str | None
    clinicalfunctionalstatus: str | None
    generesult: str | None
    totalactivityscore: str | None
    variantallele: str | None
    population: str | None
    classification: str | None
    drugrecommendation: str | None
    id: int
    alleledefinitionid: int
    activityvalue: str | float | None
    phenotypes: dict[str, str]
    implications: dict[str, str]
    activityscore: dict[str, str] | None
    sequence_location: CpicLocation


_RECOMMENDATION_COLUMNS = (
    "id,drugid,lookupkey,phenotypes,implications,drugrecommendation,classification,population,activityscore"
)


def _recommendation_genes(row: Mapping[str, object]) -> frozenset[str]:
    """The lookup owns the gene set. A flattened row can prove only a singleton on its own."""
    if "lookupkey" in row:
        return frozenset(_json_object(row["lookupkey"], expected="CPIC lookupkey"))
    if row.get("gene_count") == 1:
        return frozenset({_required_text(row["gene"])})
    return frozenset()


def _recommendation_implication(row: Mapping[str, object], gene: str) -> str | None:
    """A single text belongs only to the sole lookup gene, even with no phenotype."""
    genes = _recommendation_genes(row)
    value = row.get("implications")
    if gene not in genes:
        return None
    if isinstance(value, str):
        text: str | None = value if len(genes) == 1 else None
    else:
        entries = _json_object(value, expected="CPIC implications", null_as_empty=True)
        text = _json_text(entries.get(gene), expected="CPIC implications text")
    # Stripped and blank-as-absent, as both readers and the builder did before RM753.
    return (text or "").strip() or None


def recommendation_score(row: CpicRecord, gene: str) -> str | None:
    """Read one gene's score as text, preserving CPIC's inequalities and literal `n/a`."""
    scores = row.get("activityscore") or {}
    return _stripped_text(scores.get(gene))


# The gene queries and the snapshot builder index these keys directly, when selected.
_INDEXED_COLUMNS: dict[str, tuple[str, ...]] = {
    "allele": ("genesymbol", "name"),
    "diplotype": ("genesymbol", "diplotype"),
    "drug": ("drugid",),
    "recommendation": ("lookupkey",),
    "allele_definition": ("id", "name"),
    "allele_location_value": ("alleledefinitionid",),
}

_TEXT_COLUMNS = frozenset(
    {
        "name",
        "genesymbol",
        "diplotype",
        "symbol",
        "drugid",
        "chr",
        "ensemblid",
        "hgncid",
        "lookupmethod",
        "clinicalfunctionalstatus",
        "generesult",
        "totalactivityscore",
        "variantallele",
        "population",
        "classification",
        "drugrecommendation",
    }
)


def _check_row(value: object, required: tuple[str, ...]) -> None:
    """Validate a projected row before either consumer reads or indexes it."""
    row = _json_object(value, expected="a CPIC row")
    for key in required:
        if row.get(key) is None:
            raise UnexpectedJsonShape(f"Expected CPIC {key}, received no value")
    for key, cell in row.items():
        if key in _TEXT_COLUMNS:
            _json_text(cell, expected=f"CPIC {key}")
        elif key == "lookupkey":
            _json_object(cell, expected="CPIC lookupkey")
        elif key == "implications" and isinstance(cell, str):
            # Validate before either reader filters by gene. Keep the public CpicRecord projection
            # a map, including for fetch_table callers that index it directly.
            genes = _recommendation_genes(row)
            if len(genes) != 1:
                raise UnexpectedJsonShape(
                    f"CPIC implications is one text for {len(genes)} genes (recommendation id {row.get('id')})"
                )
            (gene,) = genes
            row[key] = {gene: _recommendation_implication(row, gene)}
        elif key in ("phenotypes", "implications", "activityscore"):
            for entry in _json_object(cell, expected=f"CPIC {key}", null_as_empty=True).values():
                if key == "activityscore" and not isinstance(entry, str):
                    _json_number(entry, expected=f"CPIC {key}")
                else:
                    _json_text(entry, expected=f"CPIC {key} text")
        elif key == "sequence_location":
            location = _json_object(cell, expected="CPIC sequence_location", null_as_empty=True)
            for name in ("genesymbol", "dbsnpid"):
                _json_text(location.get(name), expected=f"CPIC sequence_location {name}")
            _json_number(location.get("position"), expected="CPIC position", integer=True)
        elif key in ("id", "alleledefinitionid"):
            _json_number(cell, expected=f"CPIC {key}", integer=True)
        elif key == "activityvalue" and not isinstance(cell, str):
            _json_number(cell, expected="CPIC activityvalue")


class CpicClient:
    """PostgREST client for the CPIC API. No auth, so no key handling."""

    def __init__(
        self,
        endpoint: str = DEFAULT_CPIC_ENDPOINT,
        *,
        client: httpx.Client | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        self._owned = client is None

    def close(self) -> None:
        if self._owned:
            self._client.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        # A 5xx or a 429 only (RM354): a permanent 4xx answers the same on every attempt.
        retry=retry_if_transient(),
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1, cap=10),
        reraise=True,
    )
    def _request(
        self, path: str, params: dict[str, str], headers: dict[str, str] | None = None
    ) -> httpx.Response:
        """The retrying half, kept separate so the translation below sits *outside* the retry.

        Wrapping inside would defeat the decorator: `retry_if_exception_type` tests
        `httpx.HTTPStatusError`, and a `CpicError` raised here would be a first-and-final attempt.

        `headers` exists so `row_count` can send its `Prefer: count=exact` through here rather than
        reaching for `self._client` (RM97). It was doing the latter, which made the one method with
        no retry and no translation the one the snapshot builder uses to refuse a short read.
        """
        response = self._client.get(f"{self.endpoint}/{path.lstrip('/')}", params=params, headers=headers)
        response.raise_for_status()
        return response

    def _get(self, path: str, params: dict[str, str]) -> list[CpicRecord]:
        """Every way this client can fail, spelled as `CpicError` (R2-13).

        **What was wrong:** `raise_for_status()` was called and nothing wrapped it, so only *shape*
        failures became `CpicError`. `enrich_pgx` catches `(PharmVarError, CpicError)` per leg under
        the comment *"One source failing must not sink the pass — the other may still answer"* — and
        once retries were exhausted a raw `httpx.HTTPStatusError` walked straight through both
        handlers and took PharmVar's answer down with it. The handler was written for exactly this
        case and could not see it, which is the point: an exception type is part of a client's
        contract, and a client that leaks its transport library's types has no contract at all.

        A malformed body is wrapped for the same reason and in the same clause. It is not the case
        R2-13 names, but it is the same class arriving one line later, and leaving it would put a
        second invisible escape beside the one being repaired.
        """
        try:
            response = self._request(path, params)
            payload: list[CpicRecord] = response.json()
            selected = params.get("select", "").split(",")
            required = tuple(key for key in _INDEXED_COLUMNS.get(path, ()) if key in selected)
            for row in _json_array(payload, expected="a list of CPIC rows"):
                _check_row(row, required)
        except (httpx.TransportError, httpx.HTTPStatusError, ValueError, UnexpectedJsonShape) as exc:
            raise_if_retired(exc, CpicRetired, "CPIC")
            raise CpicError(f"CPIC {path} could not be read: {exc}") from exc
        return payload

    def row_count(self, table: str) -> int | None:
        """How many rows CPIC says a table holds, or `None` when it does not answer with a count.

        PostgREST reports it in `Content-Range` when asked with `Prefer: count=exact`. Used by the
        snapshot builder to refuse a short read: the service imposes no default limit today, but that
        is a fact about a deployment rather than a contract, and a silently truncated snapshot reads
        as "CPIC has nothing for this gene".

        **Routed through `_request` (RM97), not `self._client` directly.** It bypassed its own
        transport, so the method whose whole job is to catch a truncated read had no retry and no
        translation: a transport failure raised raw `httpx` from a method whose contract is
        `CpicError` and escaped `cli.cpic_build_`'s `except (CpicError, CpicBuildError)` as a
        traceback, and a 5xx returned `None` — read by the builder as "CPIC gave no count", a wrong
        answer rather than an error. A client that documents its contract in two places and violates
        it in a third is the argument for testing the contract instead of the method.
        """
        try:
            response = self._request(
                table,
                {"select": "count"},
                headers={"Prefer": "count=exact", "Range-Unit": "items", "Range": "0-0"},
            )
        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
            raise_if_retired(exc, CpicRetired, "CPIC")
            raise CpicError(f"CPIC {table} row count could not be read: {exc}") from exc
        header = response.headers.get("content-range", "")
        total = header.rsplit("/", 1)[-1] if "/" in header else ""
        return int(total) if total.isdigit() else None

    def fetch_table(self, table: str, select: str) -> list[CpicRecord]:
        """One whole CPIC table as raw rows — the snapshot builder's read.

        Public because the builder is a separate module and reaching for `_get` across it is the
        private-symbol reach RM41 exists to stop doing.
        """
        return self._get(table, {"select": select})

    def chrom_for_gene(self, gene: str) -> str | None:
        """The contig CPIC places a gene on, from its own `gene` table, or `None` if it names none.

        Separate request rather than a PostgREST embed: `sequence_location` has no foreign key to
        `gene` (it joins on the symbol string), so there is nothing to embed through.
        """
        rows = self._get("gene", {"symbol": f"eq.{gene}", "select": "symbol,chr"})
        return normalize_chrom(rows[0].get("chr")) if rows else None

    def alleles_for_gene(self, gene: str) -> list[CpicAllele]:
        """Allele function + activity value for one gene."""
        rows = self._get(
            "allele",
            {
                "genesymbol": f"eq.{gene}",
                "select": "genesymbol,name,activityvalue,clinicalfunctionalstatus",
                "order": "name",
            },
        )
        return [
            CpicAllele(
                gene=r["genesymbol"],
                allele=r["name"],
                activity_value=_float_or_none(r.get("activityvalue")),
                function_status=map_function_status(r.get("clinicalfunctionalstatus")),
            )
            for r in rows
        ]

    def diplotypes_for_gene(self, gene: str) -> list[CpicDiplotype]:
        """Diplotype → metabolizer phenotype for one gene."""
        rows = self._get(
            "diplotype",
            {
                "genesymbol": f"eq.{gene}",
                "select": "genesymbol,diplotype,generesult,totalactivityscore",
                "order": "diplotype",
            },
        )
        return [
            CpicDiplotype(
                gene=r["genesymbol"],
                diplotype=r["diplotype"],
                phenotype=r.get("generesult") or None,
                activity_score=r.get("totalactivityscore") or None,
            )
            for r in rows
        ]

    def recommendations(self, gene: str, drug: str) -> list[CpicRecommendation]:
        """CPIC's prescribing recommendations for one gene/drug pair, across every population.

        Two hops, because CPIC keys recommendations by RxNorm id: `drug` resolves the name, then
        `recommendation` is filtered on it. Only a singleton `lookupkey` with a phenotype
        qualifies. A row about CYP2C19 *and* CYP2D6 is not a statement about CYP2C19 alone,
        and a second gene keyed on allele status (HLA-B) has no entry in `phenotypes`.

        Deterministically ordered (population, phenotype) so a re-draft emits the same rows in the
        same order (Principle 7).
        """
        found = self._get("drug", {"select": "drugid,name", "name": f"eq.{drug_key(drug)}"})
        if not found:
            return []
        rows = self._get(
            "recommendation",
            {
                "select": _RECOMMENDATION_COLUMNS,
                "drugid": f"eq.{found[0]['drugid']}",
            },
        )
        out: list[CpicRecommendation] = []
        for row in rows:
            genes = _recommendation_genes(row)
            if len(genes) != 1:
                continue
            (owner,) = genes
            phenotype = (row.get("phenotypes") or {}).get(owner)
            if gene_key(owner) != gene_key(gene) or not phenotype:
                continue
            out.append(
                CpicRecommendation(
                    gene=owner,
                    phenotype=phenotype,
                    drug=drug_key(drug),
                    population=(row.get("population") or "").strip(),
                    classification=map_classification(row.get("classification")),
                    recommendation=(row.get("drugrecommendation") or "").strip() or None,
                    implication=_recommendation_implication(row, owner),
                    activity_score=recommendation_score(row, owner),
                )
            )
        return sorted(out, key=lambda r: (r.population, r.phenotype))

    def knows_drug(self, drug: str) -> bool | None:
        """Does CPIC list this drug at all — asked only to explain an empty `recommendations`.

        Live, this is answerable: CPIC's `drug` table is the registry of every drug it names, so an
        empty answer really is "no such drug" (a typo) and a non-empty one really is "CPIC knows it
        and simply has no phenotype-keyed recommendation for the gene you asked about". Those are
        different situations for an author and the drafter used to report them with one sentence —
        `--drug warfarin` and `--drug notarealdrugxyz` produced byte-identical output, though CPIC's
        warfarin guideline is real and is merely not shaped as a per-phenotype recommendation.

        Separate call rather than folded into `recommendations`, because it is only ever needed to
        explain a *negative*: the ordinary path already knows the drug exists, and paying a second
        request on every successful draft to answer a question nobody asked is the wrong trade.
        """
        return bool(self._get("drug", {"select": "name", "name": f"eq.{drug_key(drug)}"}))

    def partner_genes(self, gene: str, drug: str) -> list[str]:
        """The genes CPIC keys this drug's recommendations on *together with* `gene` (S102).

        `recommendations` keeps a row only when its `lookupkey` names exactly one gene, so a
        drug whose every guideline row is keyed on a gene pair — thiopurines on TPMT **and** NUDT15,
        the tricyclics on CYP2D6 **and** CYP2C19 — comes back empty, and the drafter had only
        `knows_drug` to explain it: *CPIC lists the drug but records no single-gene recommendation*.
        True, and useless, because it reads as "nothing to draft" when the fact is that the
        recommendation exists and is about a subject this table cannot hold. This is the second
        half of that explanation: the partners, so the author knows which gene the row is keyed with.

        Asked only to explain an empty answer, like `knows_drug`; sorted, so a re-draft says the
        same thing. Empty means no multi-gene row names `gene` for this drug, which is also what an
        unknown drug returns — `knows_drug` is the one that tells those apart.
        """
        partners, _ = self._recommendation_scope(gene, drug)
        return partners

    def _recommendation_scope(self, gene: str, drug: str) -> tuple[list[str], bool]:
        """Partners and whether the entire drug is keyed on allele status alone."""
        found = self._get("drug", {"select": "drugid,name", "name": f"eq.{drug_key(drug)}"})
        if not found:
            return [], False
        rows = self._get(
            "recommendation", {"select": "lookupkey,phenotypes", "drugid": f"eq.{found[0]['drugid']}"}
        )
        partners: set[str] = set()
        allele_only = bool(rows)
        for row in rows:
            genes = _recommendation_genes(row)
            if not genes or row.get("phenotypes") != {}:
                allele_only = False
            if any(gene_key(g) == gene_key(gene) for g in genes):
                partners.update(g for g in genes if gene_key(g) != gene_key(gene))
        return sorted(partners), allele_only

    def defining_variants(self, gene: str) -> tuple[list[CpicDefiningVariant], list[str]]:
        """Star-allele defining variants for one gene, plus warnings for what could not be used.

        Two requests rather than a nested select, because PostgREST embedding across
        `allele_definition → allele_location_value → sequence_location` needs the definition ids
        first. Returns `(variants, warnings)`; an allele the format cannot hold is reported by *which*
        of the two reasons applies (`unusable_allele_reason`), aggregated, and never coerced.
        """
        definitions = self._get(
            "allele_definition",
            {"genesymbol": f"eq.{gene}", "select": "id,name,genesymbol", "order": "name"},
        )
        if not definitions:
            return [], []
        # One extra request per gene, and it is what makes a coordinate-only defining variant usable:
        # `HaplotypeRow` wants rsid **or** chrom AND start, and 36 of CPIC's defining variants across
        # CYP2C9/TPMT/NUDT15 have a position and no rsID. See the module docstring.
        chrom = self.chrom_for_gene(gene)
        by_id = {d["id"]: d["name"] for d in definitions}
        ids = ",".join(str(i) for i in by_id)
        rows = self._get(
            "allele_location_value",
            {
                "alleledefinitionid": f"in.({ids})",
                "select": ("alleledefinitionid,variantallele,sequence_location(genesymbol,dbsnpid,position)"),
            },
        )
        out: list[CpicDefiningVariant] = []
        # Aggregated per reason, not one line per row: a real CYP2D6 draft hits 67 of these, which buries
        # every other finding in the run — the same collapse already applied to the activity scores and
        # the copy-number diplotypes. Grouped by *reason* because the two are different findings with
        # different fixes (an ambiguity is an open position since RM669, a notation is RM5).
        unusable: dict[str, list[str]] = {}
        for r in rows:
            location = r.get("sequence_location") or {}
            allele_value = (r.get("variantallele") or "").strip().upper()
            reason = unusable_allele_reason(allele_value)
            if reason is not None:
                label = by_id.get(r["alleledefinitionid"], "")
                unusable.setdefault(reason, []).append(f"{label}={allele_value}")
            out.append(
                CpicDefiningVariant(
                    gene=location.get("genesymbol") or gene,
                    allele=by_id.get(r["alleledefinitionid"], ""),
                    rsid=location.get("dbsnpid") or None,
                    # GRCh38, 1-based, matching Ensembl — no conversion. `chrom` comes from CPIC's own
                    # `gene` table: `sequence_location` really does have no chromosome column, which
                    # is what the 2026-08-03 probe saw, but `gene.chr` does and joining on the symbol
                    # the location row already carries is a lookup rather than the inference that
                    # probe rightly refused. Still `None` when CPIC leaves `chr` blank.
                    chrom=chrom,
                    start=location.get("position"),
                    variant_allele=allele_value or None,
                    unusable=reason,
                )
            )
        return out, _unusable_warnings(gene, unusable)


_DRUG = lane_compare("cpic", "recommendations", "drug")


class CpicSnapshotClient:
    """The same four questions, answered from a built snapshot instead of the live service (RM38).

    **Duck-typed against `CpicClient`, deliberately, and not a subclass of it.** `enrich_pgx` and
    `pgx_draft.draft_gene` already take an injected client, so a reader with the same four methods needs
    no branch in either — which is what keeps "snapshot or live" out of the passes entirely. It is not a
    subclass because it shares no implementation: there is no endpoint, no pacing, no retry.

    **The vocabulary mapping happens here, not in the builder.** The parquet holds CPIC's own prose
    verbatim (`"No function"`, `"Strong"`) and `map_function_status` / `map_classification` run on the
    way out — the same functions the live client calls, so a snapshot answer and a live answer are the
    same object by construction, and a mapping fix reaches a snapshot built last month.

    Read with **duckdb**, which is a core dependency, rather than polars, which is `[dev]` and only the
    builder needs. That is the house convention (builder in polars, runtime pass in duckdb), and it is
    what keeps the declared runtime dependency set honest about what the runtime actually requires.
    """

    def __init__(self, reference: Path) -> None:
        self.reference = Path(reference)
        data_dir = self.reference / SNAPSHOT_DATA_DIRNAME
        if not parquet_files(data_dir, CpicError):
            raise CpicError(f"no CPIC snapshot at {data_dir} — build one with `just-dna-enricher cpic build`")
        self._data_dir = data_dir
        self.release: SnapshotRelease = read_release(self.reference) or SnapshotRelease()

    @property
    def dataset(self) -> str | None:
        """Which snapshot answered — recorded onto `SourceRow.dataset`, as the gnomAD routes are.

        A consumer must be able to tell a pinned file from a live API: the two can differ by a release,
        and `dataset` is inside the fact set where `source` is not.
        """
        return self.release.dataset

    def close(self) -> None:
        """No-op, so a caller can `close()` this and a live client identically."""

    def _rows(
        self, parquet: str, where: str, params: list[object], select: str, order: str = ""
    ) -> list[SnapshotRow]:
        path = self._data_dir / parquet
        if not readable_file(path, CpicError):
            # A snapshot built by an older builder can legitimately lack a table this one reads. An
            # empty answer, not a crash — the pass then reports "CPIC has nothing", which is wrong,
            # so say which file is missing instead of returning silence.
            raise CpicError(
                f"{parquet} is not in the CPIC snapshot at {self.reference} — it was built by an "
                f"older builder; rebuild it with `just-dna-enricher cpic build`."
            )
        pattern = str(path).replace("'", "''")
        con = duckdb.connect(":memory:")
        try:
            clause = f" ORDER BY {order}" if order else ""
            cursor = con.execute(
                f"SELECT {select} FROM read_parquet('{pattern}') WHERE {where}{clause}", params
            )
            columns = [d[0] for d in cursor.description]
            return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
        finally:
            con.close()

    def chrom_for_gene(self, gene: str) -> str | None:
        compare = lane_compare("cpic", "genes", "gene")
        rows = self._rows("genes.parquet", compare.predicate("gene"), [compare.parameter([gene])], "chrom")
        return _text_cell(rows[0]["chrom"]) if rows else None

    def alleles_for_gene(self, gene: str) -> list[CpicAllele]:
        compare = lane_compare("cpic", "alleles", "gene")
        rows = self._rows(
            "alleles.parquet",
            compare.predicate("gene"),
            [compare.parameter([gene])],
            "gene, allele, activity_value, clinical_function_status",
            "allele",
        )
        return [
            CpicAllele(
                gene=_required_text(r["gene"]),
                allele=_required_text(r["allele"]),
                activity_value=_float_or_none(r["activity_value"]),
                function_status=map_function_status(_text_cell(r["clinical_function_status"])),
            )
            for r in rows
        ]

    def diplotypes_for_gene(self, gene: str) -> list[CpicDiplotype]:
        compare = lane_compare("cpic", "diplotypes", "gene")
        rows = self._rows(
            "diplotypes.parquet",
            compare.predicate("gene"),
            [compare.parameter([gene])],
            "gene, diplotype, phenotype, activity_score",
            "diplotype",
        )
        return [
            CpicDiplotype(
                gene=_required_text(r["gene"]),
                diplotype=_required_text(r["diplotype"]),
                phenotype=_text_cell(r["phenotype"]) or None,
                activity_score=_text_cell(r["activity_score"]) or None,
            )
            for r in rows
        ]

    def recommendations(self, gene: str, drug: str) -> list[CpicRecommendation]:
        """One gene/drug pair's recommendations across every population.

        The builder flattens `lookupkey` to one row per gene and carries how many there were,
        because a row about CYP2C19 *and* CYP2D6 is not a statement about CYP2C19 alone.
        A singleton without a phenotype is also ineligible (allele status only).
        """
        compare = lane_compare("cpic", "recommendations", "gene")
        rows = self._rows(
            "recommendations.parquet",
            f"{compare.predicate('gene')} AND drug = ?",
            [compare.parameter([gene]), _DRUG.key(drug)],
            "gene, phenotype, drug, population, classification, recommendation, implication, "
            "activity_score, gene_count",
        )
        out = [
            CpicRecommendation(
                gene=_required_text(r["gene"]),
                phenotype=_required_text(r["phenotype"]),
                drug=_required_text(r["drug"]),
                population=(_text_cell(r["population"]) or "").strip(),
                classification=map_classification(_text_cell(r["classification"])),
                recommendation=(_text_cell(r["recommendation"]) or "").strip() or None,
                implication=(_text_cell(r["implication"]) or "").strip() or None,
                activity_score=_text_cell(r["activity_score"]) or None,
            )
            for r in rows
            if _recommendation_genes(r) and r["phenotype"]
        ]
        # Same deterministic order the live client emits (Principle 7).
        return sorted(out, key=lambda r: (r.population, r.phenotype))

    def knows_drug(self, drug: str) -> bool | None:
        """**`None` — the snapshot cannot answer this, and saying `False` would be a false negative.**

        The live client reads CPIC's `drug` table, which lists every drug CPIC names. The snapshot
        carries `recommendations.parquet` and nothing else, so the only drug names in it are the ones
        that *have* a recommendation — which makes "absent from this file" and "absent from CPIC"
        exactly the two things the caller is trying to tell apart. Answering `False` here would turn
        a limitation of the snapshot into an assertion about the source, which is the shape S20 exists
        to prevent, so it withholds and the caller's message says which file it read.

        Building the drug table into the snapshot is the fix if this ever needs a definite answer; it
        is not worth a column today, since the only consumer is one warning's wording.
        """
        return None

    def _recommendation_scope(self, gene: str, drug: str) -> tuple[list[str], bool]:
        """Older snapshots omit allele-only drugs altogether. Absence proves nothing."""
        rows = self._rows("recommendations.parquet", "drug = ?", [_DRUG.key(drug)], "phenotype")
        return self.partner_genes(gene, drug), bool(rows) and all(r["phenotype"] == "" for r in rows)

    def partner_genes(self, gene: str, drug: str) -> list[str]:
        """The same question as the live client's, off the flattened table (S102).

        The builder flattens one recommendation's `lookupkey` map to one row per gene and keeps
        no recommendation id, so the rows of one guideline cannot be grouped back together here.
        The answer is therefore *every* gene the drug's multi-gene rows are keyed on other than
        `gene`, which is exact while no drug is keyed on more than one pair — and that is CPIC
        today: measured on the 2026-09-02 snapshot, `gene_count` never exceeds 2 and no drug has
        both a single-gene and a multi-gene shape. A three-gene guideline would still be named
        correctly; two *different* pairs for one drug would be listed together, which is the one
        reading this cannot make and the builder would need a column to give it.
        """
        compare = lane_compare("cpic", "recommendations", "gene")
        named = self._rows(
            "recommendations.parquet",
            f"{compare.predicate('gene')} AND drug = ? AND gene_count > 1",
            [compare.parameter([gene]), _DRUG.key(drug)],
            "gene",
        )
        if not named:
            return []
        others = self._rows(
            "recommendations.parquet",
            f"drug = ? AND gene_count > 1 AND {compare.predicate('gene', negated=True)}",
            [_DRUG.key(drug), compare.parameter([gene])],
            "DISTINCT gene",
            "gene",
        )
        return [_required_text(r["gene"]) for r in others]

    def defining_variants(self, gene: str) -> tuple[list[CpicDefiningVariant], list[str]]:
        """Star-allele defining variants, with the same aggregated unusable-allele warnings.

        The classification runs here rather than being stored, for the reason the whole snapshot
        follows: `unusable_allele_reason` is a *judgement this workspace makes* about CPIC's value, so
        freezing it into the parquet would pin one release's opinion into every snapshot built under it.
        """
        compare = lane_compare("cpic", "allele_definitions", "gene")
        rows = self._rows(
            "allele_definitions.parquet",
            compare.predicate("gene"),
            [compare.parameter([gene])],
            "gene, allele, rsid, chrom, start, variant_allele",
            "allele, start, variant_allele",
        )
        out: list[CpicDefiningVariant] = []
        unusable: dict[str, list[str]] = {}
        for r in rows:
            allele_value = (_text_cell(r["variant_allele"]) or "").strip().upper()
            reason = unusable_allele_reason(allele_value)
            if reason is not None:
                unusable.setdefault(reason, []).append(f"{r['allele']}={allele_value}")
            out.append(
                CpicDefiningVariant(
                    gene=_text_cell(r["gene"]) or gene,
                    allele=_text_cell(r["allele"]) or "",
                    rsid=_text_cell(r["rsid"]) or None,
                    chrom=_text_cell(r["chrom"]) or None,
                    start=_optional_integer(r["start"]),
                    variant_allele=allele_value or None,
                    unusable=reason,
                )
            )
        return out, _unusable_warnings(gene, unusable)
