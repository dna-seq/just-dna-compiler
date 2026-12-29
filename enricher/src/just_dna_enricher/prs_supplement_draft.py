"""Draft a local additive or multinomial model from the delimited table supplied by its author."""

import csv
import gzip
import re
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

from just_dna_compiler.draft import DraftError, DraftReport, PartialRow, append_partial_rows
from just_dna_compiler.resolution import LocusSpelling
from just_dna_format.alleles import reverse_complement
from just_dna_format.base import authored_field_names
from just_dna_format.keys import RowKey, cell_key, key_of, key_rsid, key_text
from just_dna_format.meta import MODEL_TERMS_MEMBER_TABLE, MetaRow, MetaSelectorError, parse_members
from just_dna_format.scoring import ModelTermRow
from just_dna_format.vocab import TEMPLATE_PLACEHOLDER, VALID_DECLARED_USE, check_vocab
from just_dna_format.vrs import normalize_chrom
from pydantic import ValidationError

from just_dna_enricher import download, ensembl
from just_dna_enricher.clients import LookupClients
from just_dna_enricher.drafting import DRAFT_PROVIDERS, licence_commit, record_draft_provenance
from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.licensing import SourceTerms
from just_dna_enricher.locations import resolve_ensembl_reference
from just_dna_enricher.parquet_reads import _required_text
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.placement import locus_key
from just_dna_enricher.resolver import lookup_loci_with_candidates
from just_dna_enricher.verification import examples

_PROVIDER = DRAFT_PROVIDERS["prs_supplement"]
#: The leading bytes of the spreadsheet containers a publisher serves a supplement in, keyed to what to name
#: in the refusal (S233). Read off the bytes, never the suffix: a workbook saved as `.tsv` is still one.
#: `.xlsx` and `.ods` are both ZIP containers, so the ZIP signature names both; legacy `.xls` is OLE2.
_WORKBOOK_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"PK\x03\x04", "a ZIP container (an .xlsx or .ods workbook)"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "an OLE2 container (an .xls workbook)"),
)
#: What `_read` accepts, said in every refusal of a workbook and in the docs.
_SUPPLEMENT_FORMAT = "a UTF-8 tab- or comma-delimited text table, optionally gzipped"
_EFFECT_HEADERS = ("allelefrequency_effect", "eaf")
_ALIASES = {
    "rsid": ("rsid", "snp", "variant_id"),
    "chrom": ("chr_name", "chrom", "chr"),
    "start": ("chr_position", "pos", "position", "bp"),
    "effect_allele": ("effect_allele", "ea"),
    "other_allele": ("other_allele", "oa", "non_effect_allele"),
    "coefficient": ("effect_weight", "weight", "beta", "coefficient"),
    "frequency": (*_EFFECT_HEADERS, "maf", "freq"),
}
_REQUIRED_COLUMNS: frozenset[str] = frozenset({"effect_allele", "coefficient"})
_NUMERIC_FIELDS: frozenset[str] = frozenset({"coefficient", "frequency", "start"})
_NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
_CI_LABEL = r"[0-9]{2}%\s*CI:?"
# Consume a whole signed lower bound (including an exponent) before the separator.
# In -0.14--0.097 only the second of the adjacent dashes belongs to the upper bound.
_PACKED = re.compile(
    rf"(?P<estimate>{_NUMBER})(?:\s+(?P<outer>{_CI_LABEL}))?\s*"
    rf"(?:(?P<round>\()|\[)\s*(?(outer)|(?:{_CI_LABEL}\s*)?)"
    rf"(?P<lower>{_NUMBER})\s*(?:[,;–-]|to)\s*(?P<upper>{_NUMBER})\s*"
    r"(?(round)\)|\])",
    re.IGNORECASE,
)
_CLASS_SIGNS: frozenset[str] = frozenset({"class-vs-reference", "reference-vs-class"})
_FREQUENCY_OF: frozenset[str] = frozenset({"effect", "minor"})
_NOT_ASKED = "prs_supplement_strand_not_asked"
_ABSENT = "prs_supplement_locus_absent"
_LOCUS_AMBIGUOUS = "prs_supplement_locus_ambiguous"
_LOCUS_MISMATCH = "prs_supplement_locus_mismatch"
_PALINDROMIC = "prs_supplement_palindromic"
_AMBIGUOUS = "prs_supplement_strand_ambiguous"
_MISMATCH = "prs_supplement_alleles_not_at_site"
_NO_WITNESS = "prs_supplement_no_witness"
PRS_SUPPLEMENT_STUB_REASONS: frozenset[str] = frozenset(
    {
        _NOT_ASKED,
        _ABSENT,
        _LOCUS_AMBIGUOUS,
        _LOCUS_MISMATCH,
        _PALINDROMIC,
        _AMBIGUOUS,
        _MISMATCH,
        _NO_WITNESS,
    }
)
#: The disposition of a supplement group, recorded separately from its reason.
PRS_SUPPLEMENT_GROUP_KINDS: frozenset[str] = frozenset({"drafted", "stub", "refused", "dropped", "note"})


@dataclass
class SupplementDraftResult:
    """The terms added, outcome append decisions, and the input grouped by disposition."""

    rows_read: int = 0
    added: int = 0
    refused: int = 0
    provenance_notes: list[str] = field(default_factory=list)
    outcome: str | None = None
    groups: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    dropped_columns: list[str] = field(default_factory=list)
    frequency_header: str = ""
    withheld_frequencies: int = 0
    #: The model_terms.csv append only. The outcome in meta.csv is reported separately.
    report: DraftReport | None = None
    #: One kind for every reason in groups, including field-specific refusals.
    group_kinds: dict[str, str] = field(default_factory=dict)
    #: Intervals successfully read, before duplicate and zero-coefficient checks.
    packed_cells: int = 0
    #: Term append statuses per non-reference class, including its constant.
    class_counts: dict[str, dict[str, int]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Fields the author left unread with an empty `--column FIELD=` (RM627). An attribute, not a dataclass
        # field, so it stays out of the constructor and `asdict()`: a public field is minor scope, as RM606's was.
        self._unread_fields: list[str] = []

    def _group(self, reason: str, example: str, *, kind: str) -> None:
        if kind not in PRS_SUPPLEMENT_GROUP_KINDS or self.group_kinds.get(reason, kind) != kind:
            raise ValueError(f"invalid or conflicting group kind {kind!r} for {reason!r}")
        self.group_kinds[reason] = kind
        self.groups.setdefault(reason, []).append(example)

    def _refuse(self, reason: str, example: str) -> None:
        """Count a refused row or class term once, under the first rule that rejected it."""
        self._group(reason, example, kind="refused")
        self.refused += 1

    def lines(self, dry_run: bool = False) -> list[str]:
        """Render each observed reason once, with bounded examples of its terms."""
        lines = [
            f"{self.rows_read} rows read; {self.added} terms {'would be added' if dry_run else 'added'}; "
            f"{self.packed_cells} packed cells"
        ]
        if self.report is not None:
            if present := self.report.already_present:
                lines.append(f"already_present: {len(present)}")
            if differing := self.report.differs:
                lines.append(f"differs: {len(differing)} ({examples([str(row) for row in differing])})")
            if invalid := self.report.invalid:
                lines.append(f"invalid: {len(invalid)}")
        if self.class_counts:
            counts = []
            for name, totals in self.class_counts.items():
                statuses = [
                    f"{n} would be added" if dry_run and status == "added" else f"{n} {status}"
                    for status, n in sorted(totals.items())
                ]
                counts.append(f"{name} " + (", ".join(statuses) or "0 terms"))
            lines.append(f"class terms: {len(counts)} ({examples(counts)})")
        unwitnessed = len(self.groups.get("no_witness", []))
        forward = len(self.groups.get("forward", [])) + unwitnessed
        flipped = len(self.groups.get("flipped", []))
        stubbed = sum(len(self.groups.get(reason, [])) for reason in PRS_SUPPLEMENT_STUB_REASONS)
        zero = len(self.groups.get("zero coefficients dropped", []))
        lines.append(
            f"forward {forward} (including {unwitnessed} no_witness), flipped {flipped}, "
            f"stubbed {stubbed}, refused {self.refused}, zero dropped {zero}"
        )
        for reason, rows in self.groups.items():
            suffix = " (stub)" if reason in PRS_SUPPLEMENT_STUB_REASONS else ""
            if reason == _ABSENT:
                suffix += "; only Ensembl was asked"
            lines.append(f"{reason}: {len(rows)} ({examples(rows)}){suffix}")
        if self.dropped_columns:
            # The operator needs every ignored header, even on a wide supplement. Keep the full
            # list in dropped_columns and in the identity report. Class reports bound name lists.
            headers = examples(self.dropped_columns) if self.class_counts else ", ".join(self.dropped_columns)
            lines.append(f"columns dropped: {len(self.dropped_columns)} ({headers})")
        if self._unread_fields:
            lines.append(f"fields left unread: {len(self._unread_fields)} ({examples(self._unread_fields)})")
        if self.withheld_frequencies:
            lines.append(
                f"frequency withheld: {self.withheld_frequencies} ({self.frequency_header} does not establish effect-allele frequency under this declaration)"
            )
        if self.outcome:
            lines.append(self.outcome)
            lines.append(
                "The supplement supplies no licence terms. Check the article's terms in the module's licence row."
            )
        return lines + self.provenance_notes


@dataclass(frozen=True)
class _ClassModel:
    labels: tuple[str, ...]
    headers: tuple[str, ...]
    long_header: str | None
    reference: str
    sign: str
    intercept: str | None


def _class_model(
    class_column: Sequence[str],
    reference_class: str | None,
    class_sign: str | None,
    intercept_row: str | None,
    phenotype: str | None,
    *,
    long_class_column: str | None,
    long_class: Sequence[str],
) -> _ClassModel | None:
    if long_class_column is not None or long_class:
        if class_column:
            raise DraftError("cannot mix --class-column with long class options")
        if not long_class or not long_class_column or not long_class_column.strip():
            raise DraftError("long input requires --long-class-column and one --long-class per equation")
        if not intercept_row or not intercept_row.strip():
            raise DraftError("long input requires --intercept-row marking the constant in each class")
    if not class_column and not long_class:
        if any(x is not None for x in (reference_class, class_sign, intercept_row)):
            raise DraftError("a class declaration requires --class-column CLASS=HEADER or long class options")
        return None
    if not reference_class or not reference_class.strip():
        raise DraftError("--reference-class is required with --class-column or long input")
    if class_sign is None:
        raise DraftError("--class-sign is required with --class-column or long input")
    if phenotype is not None:
        raise DraftError(
            "cannot use --phenotype with --class-column or long input: each class names its own outcome"
        )
    try:
        sign = check_vocab(class_sign, _CLASS_SIGNS, "--class-sign")
    except ValueError as exc:
        raise DraftError(str(exc)) from exc
    labels: list[str] = []
    headers: list[str] = []
    seen = {key_text(reference_class)}
    for option in class_column or long_class:
        if long_class:
            label = option
        else:
            label, _, header = option.partition("=")
            if not label.strip() or not header.strip():
                raise DraftError(f"expected --class-column CLASS=HEADER, got {option!r}")
            headers.append(header.strip())
        if not label.strip() or key_text(label) in seen:
            raise DraftError(
                f"empty or duplicate class {label!r}: name each class once, including the reference"
            )
        seen.add(key_text(label))
        labels.append(label.strip())
    return _ClassModel(
        tuple(labels),
        tuple(headers),
        long_class_column.strip() if long_class_column is not None else None,
        reference_class.strip(),
        sign,
        intercept_row.strip() if intercept_row is not None else None,
    )


def _columns(
    headers: list[str], overrides: Sequence[str], *, classes: _ClassModel | None
) -> tuple[dict[str, int], dict[str, int]]:
    coefficients: dict[str, int] = {}
    wide = classes is not None and classes.long_header is None
    if classes and wide:
        for label, header in zip(classes.labels, classes.headers, strict=True):
            hits = [i for i, h in enumerate(headers) if h.casefold() == header.casefold()]
            if not hits:
                raise DraftError(f"missing --class-column header {header!r} for {label!r}")
            if len(hits) > 1:
                raise DraftError(f"ambiguous --class-column header {header!r} for {label!r}")
            if hits[0] in coefficients.values():
                raise DraftError(f"header {header!r} was selected for two fields")
            coefficients[label] = hits[0]
    explicit: dict[str, str] = {}
    for option in overrides:
        name, sep, value = option.partition("=")
        if not sep or name not in _ALIASES or name in explicit:
            raise DraftError(f"expected one --column FIELD=HEADER per field, got {option!r}")
        if wide and name == "coefficient":
            raise DraftError("cannot use --column coefficient with --class-column")
        explicit[name] = value.strip().casefold()
        if not explicit[name] and name in _REQUIRED_COLUMNS:
            raise DraftError(f"{name} is required. Use --column {name}=HEADER")
    selected: dict[str, int] = {}
    if classes and classes.long_header is not None:
        if not explicit.get("rsid") or not explicit.get("coefficient"):
            raise DraftError("long input needs explicit --column rsid=HEADER and --column coefficient=HEADER")
        hits = [i for i, h in enumerate(headers) if h.casefold() == classes.long_header.casefold()]
        if len(hits) != 1:
            raise DraftError(f"ambiguous or missing --long-class-column header {classes.long_header!r}")
        selected["class"] = hits[0]
    for name, aliases in _ALIASES.items():
        if explicit.get(name) == "" or (wide and name == "coefficient"):
            continue
        allowed = (explicit[name],) if name in explicit else aliases
        hits = [i for i, header in enumerate(headers) if header.casefold() in allowed]
        if len(hits) > 1:
            raise DraftError(
                f"ambiguous {name}: {len(hits)} headers ({examples([headers[i] for i in hits])}); select one with --column"
            )
        if not hits:
            if name in explicit or name in _REQUIRED_COLUMNS:
                raise DraftError(f"missing {name} header; use --column {name}=HEADER")
            continue
        if hits[0] in selected.values() or hits[0] in coefficients.values():
            raise DraftError(f"header {headers[hits[0]]!r} was selected for two fields")
        selected[name] = hits[0]
    if classes and classes.intercept is not None and ("rsid" not in selected or not classes.intercept):
        raise DraftError("--intercept-row needs a nonempty value and an id column (use --column rsid=HEADER)")
    return selected, coefficients


@dataclass
class _Term:
    # The row model validates the locus, coefficient and frequency before we ask Ensembl.
    row: ModelTermRow
    effect: str
    other: str
    withheld_frequency: bool

    @property
    def label(self) -> str:
        return self.row.covariate or self.row.rsid or f"{self.row.chrom}:{self.row.start}"

    @property
    def position(self) -> LocusSpelling:
        return (self.row.chrom, self.row.start, None, None)


def _estimate(cell: str) -> str | None:
    """Check the printed decimals before rounding and leave the estimate's type to ModelTermRow."""
    match = _PACKED.fullmatch(cell)
    if match is None:
        return None
    estimate = match["estimate"]
    try:
        if Decimal(match["lower"]) <= Decimal(estimate) <= Decimal(match["upper"]):
            return estimate
    except InvalidOperation:
        # An exponent can exceed Decimal's range even when the syntax is valid.
        return None
    return None


def _numbers(
    cells: dict[str, str], label: str, result: SupplementDraftResult, *, packed: frozenset[str]
) -> bool:
    # A typeset minus is unambiguous. An en dash can separate the ends of a range.
    for name, raw in cells.items():
        if name not in _NUMERIC_FIELDS:
            continue
        value = raw.replace("\u2212", "-")
        if name in packed and (value or name in _REQUIRED_COLUMNS) and not re.fullmatch(_NUMBER, value):
            estimate = _estimate(value)
            if estimate is None:
                result._refuse(f"{name} not an estimate with its interval", f"{label} {raw!r}")
                return False
            value = estimate
            result.packed_cells += 1
        cells[name] = value
    return True


def _parse(
    cells: dict[str, str],
    model: str,
    copy_frequency: bool,
    line: int,
    result: SupplementDraftResult,
    *,
    packed: frozenset[str],
    coefficients: Sequence[tuple[str, str]],
    intercept: bool,
    negate: bool,
) -> list[_Term]:
    label = cells.get("rsid") or f"line {line}"
    effect = cells["effect_allele"].upper()
    other = cells.get("other_allele", "").upper()
    common: dict[str, object] = {"model": model}
    withheld = False
    if intercept:
        common["covariate"] = "constant"
    else:
        if not effect:
            result._refuse("empty effect_allele", label)
            return []
        for name in ("effect_allele", "other_allele"):
            allele = cells.get(name)
            if allele and reverse_complement(allele) is None:
                result._refuse("non-ACGT allele", f"{label} {name}={allele!r}")
                return []
        # Read shared numeric cells once even when several equations use the same frequency.
        if not _numbers(cells, label, result, packed=packed):
            return []
        frequency = cells.get("frequency", "")
        withheld = bool(frequency) and not copy_frequency
        common.update(
            rsid=(cells.get("rsid") or "").lower() or None,
            chrom=cells.get("chrom") or None,
            start=cells.get("start") or None,
            # Only test the locus and numeric cells here. An indel's complete forward event
            # is not known yet. Its published alleles were checked in full above.
            effect_allele=effect[0],
            effect_allele_frequency=(frequency or None) if copy_frequency else None,
        )
    terms = []
    # Identity reads its coefficient in the original field order, before frequency. This
    # determines the first refusal and how many packed cells were read before it.
    weights: Sequence[tuple[str | None, str]] = coefficients or [(None, cells["coefficient"])]
    for phenotype, raw in weights:
        example = f"{phenotype} {label}" if phenotype else label
        weight = {"coefficient": raw}
        if phenotype is not None and not _numbers(weight, example, result, packed=packed):
            continue
        try:
            row = ModelTermRow.model_validate({**common, **weight, "phenotype": phenotype})
        except ValidationError as exc:
            error = exc.errors(include_url=False)[0]
            loc = error["loc"]
            name = str(loc[0]) if loc else "locus"
            reason = "missing locus" if not loc else f"invalid {name}"
            rejected = error["input"] if loc else cells.get("rsid", "")
            result._refuse(reason, f"{example} {rejected!r}")
            continue
        if negate:
            row.coefficient = -row.coefficient
        terms.append(_Term(row, effect, other, withheld))
    return terms


def _workbook(path: Path) -> str | None:
    """What container `path` is, when its first bytes (decompressed, for `.gz`) are a spreadsheet's; else None."""
    opener = gzip.open if path.suffix.lower() == ".gz" else Path.open
    with opener(path, "rb") as handle:
        head = handle.read(8)
    return next((name for magic, name in _WORKBOOK_SIGNATURES if head.startswith(magic)), None)


def _read(
    path: Path,
    model: str,
    column: Sequence[str],
    frequency_of: str | None,
    result: SupplementDraftResult,
    *,
    packed: frozenset[str] = frozenset(),
    classes: _ClassModel | None = None,
) -> list[_Term]:
    terms: dict[str | None, list[_Term]] = defaultdict(list)
    seen_rsids: dict[str | None, set[str]] = defaultdict(set)
    seen_positions: dict[str | None, set[LocusSpelling]] = defaultdict(set)
    intercepts = 0
    long_labels = (
        {key_text(label): label for label in classes.labels} if classes and classes.long_header else {}
    )
    seen_variants: dict[str, set[str]] = defaultdict(set)
    constants: set[str] = set()
    with (
        gzip.open(path, "rt", encoding="utf-8-sig", newline="")
        if path.suffix.lower() == ".gz"
        else path.open(encoding="utf-8-sig", newline="")
    ) as handle:
        header = handle.readline()
        if not header:
            raise DraftError("empty supplement: expected a delimited header")
        try:
            dialect = csv.Sniffer().sniff(header, delimiters=",\t")
        except csv.Error as exc:
            raise DraftError("supplement header must be tab- or comma-delimited") from exc
        headers = [s.strip() for s in next(csv.reader([header], dialect))]
        headers[0] = headers[0].removeprefix("#").strip()
        selected, coefficients = _columns(headers, column, classes=classes)
        # Every explicit binding either selected a header or was deliberately left unread.
        requested = (option.partition("=")[0] for option in column)
        result._unread_fields = [name for name in requested if name not in selected]
        result.dropped_columns = list(
            dict.fromkeys(
                h
                for i, h in enumerate(headers)
                if i not in selected.values() and i not in coefficients.values()
            )
        )
        if "frequency" in selected:
            result.frequency_header = headers[selected["frequency"]]
        copy_frequency = frequency_of == "effect" or (
            frequency_of is None and result.frequency_header.casefold() in _EFFECT_HEADERS
        )
        reader = csv.reader(handle, dialect, strict=True)
        for values in reader:
            if not values:
                continue
            result.rows_read += 1
            if len(values) != len(headers):
                result._refuse("wrong column count", f"line {reader.line_num + 1}")
                continue
            cells = {name: values[i].strip() for name, i in selected.items()}
            intercept = (
                classes is not None and classes.intercept is not None and cells["rsid"] == classes.intercept
            )
            intercepts += intercept
            weights = [(label, values[i].strip()) for label, i in coefficients.items()]
            if long_labels:
                raw_class = cells.pop("class")
                label = long_labels.get(key_text(raw_class))
                if label is None:
                    raise DraftError(f"undeclared class {raw_class!r} on line {reader.line_num + 1}")
                # Compare declarations before parsing. A bad estimate or a zero cannot hide a repeat.
                variant = key_rsid(cells["rsid"])
                if intercept:
                    if label in constants:
                        raise DraftError(f"expected one intercept per class, found another for {label!r}")
                    constants.add(label)
                elif variant and variant in seen_variants[label]:
                    raise DraftError(f"duplicate variant {variant!r} in class {label!r}")
                seen_variants[label].add(variant)
                weights = [(label, cells.pop("coefficient"))]
            parsed = _parse(
                cells,
                model,
                copy_frequency,
                reader.line_num + 1,
                result,
                packed=packed,
                coefficients=weights,
                intercept=intercept,
                negate=classes is not None and classes.sign == "reference-vs-class",
            )
            if long_labels and intercept and not parsed:
                raise DraftError(f"invalid intercept on line {reader.line_num + 1}")
            for term in parsed:
                row = term.row
                name = row.phenotype
                example = f"{name} {term.label}" if name else term.label
                positioned = row.chrom is not None and row.start is not None
                if row.rsid in seen_rsids[name] or (positioned and term.position in seen_positions[name]):
                    result._refuse("repeated locus", example)
                    continue
                if row.rsid:
                    seen_rsids[name].add(row.rsid)
                if positioned:
                    seen_positions[name].add(term.position)
                if row.coefficient == 0:
                    result._group("zero coefficients dropped", example, kind="dropped")
                    continue
                terms[name].append(term)
    if long_labels:
        for label in long_labels.values():
            if label not in seen_variants:
                raise DraftError(f"no rows for class {label!r}")
            if label not in constants:
                raise DraftError(f"expected one intercept per class, missing for {label!r}")
    elif classes and classes.intercept is not None and intercepts != 1:
        raise DraftError(f"expected exactly one --intercept-row {classes.intercept!r}, found {intercepts}")
    if classes:
        return [term for name in classes.labels for term in terms[name]]
    return terms[None]


def _sites(
    terms: Sequence[_Term], offline: bool, clients: LookupClients | None
) -> dict[str, list[LocusSpelling] | None]:
    rsids = list(dict.fromkeys(term.row.rsid for term in terms if term.row.rsid is not None))
    positions = list(dict.fromkeys(term.position for term in terms if term.row.rsid is None))
    sites: dict[str, list[LocusSpelling] | None] = {}
    snapshot_unreachable = False
    try:
        reference = resolve_ensembl_reference()
        if reference is None and not offline:
            download.ensure_snapshot()
            reference = resolve_ensembl_reference()
        if reference is not None:
            candidates: dict[LocusSpelling, dict[str, list[LocusSpelling]]] = {}
            by_id, _, _ = lookup_loci_with_candidates(reference, rsids, positions, candidate_loci=candidates)
            sites.update((rsid, [locus_key(locus) for locus in loci]) for rsid, loci in by_id.items())
            for position, records in candidates.items():
                sites[f"{position[0]}:{position[1]}"] = [site for loci in records.values() for site in loci]
    except OSError:
        # A positive live answer settles the locus. A live miss cannot establish absence
        # from a snapshot we could not read.
        snapshot_unreachable = True
    missing = [rsid for rsid in rsids if rsid not in sites]
    if missing and not offline:
        injected = clients.ensembl if clients is not None else None
        resolver = injected if injected is not None else ensembl.EnsemblResolver()
        try:
            for rsid, (loci, _) in resolver.resolve_rsids_batched(missing):
                if loci is not None and (loci or not snapshot_unreachable):
                    sites[rsid] = [locus_key(locus) for locus in loci]
        except (ensembl.EnsemblError, OSError):
            # Keep completed answers. Every unreturned rsID remains unknown.
            pass
        finally:
            if injected is None:
                resolver.close()
    return sites


def _strand(term: _Term, site: list[LocusSpelling] | None) -> tuple[str, str | None, str | None]:
    """Return the report arm, the counted allele, and an independently witnessed forward REF."""
    if site is None:
        return _NOT_ASKED, None, None
    if not site:
        return _ABSENT, None, None
    # Alleles at distinct placements cannot be pooled into one site's evidence.
    if term.row.chrom is not None and term.row.start is not None:
        at = (normalize_chrom(term.row.chrom), term.row.start)
        site = [locus for locus in site if (normalize_chrom(locus[0]), locus[1]) == at]
        if not site:
            return _LOCUS_MISMATCH, None, None
    positions = {(normalize_chrom(c), p, r) for c, p, r, _ in site}
    if len(positions) != 1:
        return _LOCUS_AMBIGUOUS, None, None
    _, _, ref = positions.pop()
    alleles = {a.upper() for _, _, _, alts in site if alts for a in alts.split(",")}
    if ref:
        alleles.add(ref.upper())
    effect, other = term.effect, term.other
    complement = reverse_complement(effect)
    if not other:
        if effect not in alleles:
            return _NO_WITNESS, None, None
        if complement in alleles:
            return _PALINDROMIC, None, None
        return "no_witness", effect, ref
    if len(effect) == 1 and other == complement:
        return _PALINDROMIC, None, None
    forward = effect in alleles and other in alleles
    flipped = complement in alleles and reverse_complement(other) in alleles
    if forward and flipped:
        return _AMBIGUOUS, None, None
    if forward:
        return "forward", effect, ref
    if flipped:
        return "flipped", complement, ref
    return _MISMATCH, None, None


@dataclass
class _PartialAllele(PartialRow):
    """An incomplete allele still has a validated locus, coefficient and optional frequency."""

    published_base: str

    def validation_errors(self) -> list[str]:
        # PartialRow omits a stub for validation. A locus term's model-level rule requires
        # an allele even then, and a counted indel needs both REF and ALT. Validate the
        # non-allele projection with the same probe used at parse; rendering uses only cells.
        probe = {**self.cells, "effect_allele": self.published_base}
        return PartialRow(self.model, probe, (), self.match_on).validation_errors()


def _draft_rows(
    terms: Sequence[_Term], sites: dict[str, list[LocusSpelling] | None], result: SupplementDraftResult
) -> list[PartialRow]:
    partials = []
    by_class: dict[str | None, set[tuple[str | None, int | None]]] = defaultdict(set)
    for term in terms:
        name = term.row.phenotype
        example = f"{name} {term.label}" if name else term.label
        if term.row.covariate is not None:
            partials.append(
                PartialRow(ModelTermRow, term.row.model_dump(exclude_none=True), (), _PROVIDER.match_on)
            )
            result._group("constant", example, kind="drafted")
            continue
        placed = by_class[name]
        site = sites.get(term.label)
        locations = {(normalize_chrom(c), p) for c, p, _, _ in site or []}
        if term.row.chrom is not None and term.row.start is not None:
            locations = {(normalize_chrom(term.row.chrom), term.row.start)}
        if len(locations) == 1:
            pos = locations.pop()
            if pos in placed:
                result._refuse("repeated locus", example)
                continue
            placed.add(pos)
        reason, effect, ref = _strand(term, site)
        cells = term.row.model_dump(exclude_none=True)
        if term.row.start is not None:
            # The match is against CSV text. Its spelling of position zero must survive
            # append_partial_rows treating a false-valued cell as missing.
            cells["start"] = str(term.row.start)
        cells["effect_allele"] = effect
        stubbed = ("effect_allele",) if effect is None else ()
        indel = len(term.effect) > 1 or len(term.other) > 1
        if indel and reason == "forward" and term.effect != term.other and ref in (term.effect, term.other):
            # One published allele is the site's REF, so the other is the ALT, whichever one is counted.
            cells.update(ref=ref, alts=term.other if term.effect == ref else term.effect)
        if stubbed or (effect and len(effect) > 1 and "alts" not in cells):
            partial: PartialRow = _PartialAllele(
                ModelTermRow, cells, stubbed, _PROVIDER.match_on, term.effect[0]
            )
        else:
            partial = PartialRow(ModelTermRow, cells, stubbed, _PROVIDER.match_on)
        if errors := partial.validation_errors():
            result._refuse("invalid term", f"{example} {errors[0]}")
            continue
        partials.append(partial)
        # A review note belongs only to a term that survived validation.
        if indel and effect and "alts" not in cells:
            result._group("indel event needs review", example, kind="note")
        result._group(reason, example, kind="stub" if stubbed else "drafted")
        result.withheld_frequencies += term.withheld_frequency
    return partials


def _term_key(cells: Mapping[str, object]) -> RowKey:
    """Use the partial appender's signature, including its treatment of absent columns."""
    parts = (
        cell_key(ModelTermRow, name, str(cells.get(name) or "").strip() or None)
        for name in _PROVIDER.match_on
    )
    return key_of(*parts)


def _report_differences(report: DraftReport, partials: Sequence[PartialRow]) -> None:
    """Only this provider knows which cells the supplement supplies on this lap (RM562)."""
    matched = {
        _term_key(partial.cells): (partial, outcome)
        for partial, outcome in zip(partials, report.outcomes, strict=True)
        if outcome.status == "already_present"
    }
    if not matched:
        return
    columns = [name for name in authored_field_names(ModelTermRow) if name not in _PROVIDER.match_on]
    with report.path.open(encoding="utf-8", newline="") as handle:
        for stored in csv.DictReader(handle):
            match = matched.pop(_term_key(stored), None)
            if match is None:
                continue
            partial, outcome = match
            # Locus cells already matched. Compare the published values in the strand we would
            # write, never identity stamps, an unfilled event or a decision left to the author.
            for name in columns:
                incoming = partial.cells.get(name)
                authored = stored.get(name)
                if incoming is None or name in partial.stubbed:
                    continue
                if not authored or not authored.strip() or TEMPLATE_PLACEHOLDER in authored:
                    continue
                if cell_key(ModelTermRow, name, authored) != cell_key(ModelTermRow, name, incoming):
                    outcome.differences[name] = (authored, incoming)
            if outcome.differences:
                outcome.status = "differs"
            if not matched:
                break


def _outcome(
    model: str, phenotype: str | None, citation: str | None, *, reference: str | None = None
) -> PartialRow:
    cells: dict[str, object] = {
        "members": f"{MODEL_TERMS_MEMBER_TABLE}[model={model}]",
        "link": "identity",
        "phenotype": phenotype,
    }
    if reference is not None:
        cells["link"] = "multinomial_logit"
        cells["versus"] = None if phenotype == reference else reference
    if citation is not None:
        kind, sep, value = citation.partition(":")
        if not sep or kind not in {"pmid", "doi"} or not value.strip():
            raise DraftError("--citation must be pmid:N or doi:X")
        cells[kind] = value
    try:
        MetaRow.model_validate(cells)
    except ValidationError as exc:
        raise DraftError(f"invalid outcome: {exc.errors()[0]['msg']}") from exc
    # A scored outcome forbids a finding, so `conclusion` protects no decision and stays empty (RM661).
    return PartialRow(MetaRow, cells, (), ("members", "phenotype"))


def _missing_outcomes(
    spec_dir: Path, outcomes: list[PartialRow], *, classes: _ClassModel | None
) -> list[PartialRow]:
    path = spec_dir / "meta.csv"
    if not path.exists():
        return outcomes
    wanted = parse_members(_required_text(outcomes[0].cells["members"]))[0].as_stored()
    missing = {cell_key(MetaRow, "phenotype", o.cells["phenotype"]) for o in outcomes}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                member = parse_members(row.get("members") or "")
            except MetaSelectorError:
                continue  # Another unfinished row has no model binding.
            if len(member) != 1 or member[0].as_stored() != wanted:
                continue
            phenotype = cell_key(MetaRow, "phenotype", row.get("phenotype") or None)
            if classes is None:
                if phenotype in missing:
                    return []
                raise DraftError(
                    "an identity model has one outcome; choose a distinct model handle for another phenotype"
                )
            reference = cell_key(MetaRow, "phenotype", classes.reference)
            versus = cell_key(MetaRow, "versus", row.get("versus") or None)
            if cell_key(MetaRow, "link", row.get("link")) != cell_key(
                MetaRow, "link", "multinomial_logit"
            ) or versus != (None if phenotype == reference else reference):
                raise DraftError(
                    "the class declaration conflicts with the existing outcome link or reference class"
                )
            missing.discard(phenotype)
    return [o for o in outcomes if cell_key(MetaRow, "phenotype", o.cells["phenotype"]) in missing]


def draft_model_terms(
    spec_dir: Path,
    file: Path,
    *,
    model: str,
    source: str,
    declared_use: str,
    phenotype: str | None = None,
    citation: str | None = None,
    column: Sequence[str] = (),
    class_column: Sequence[str] = (),
    long_class_column: str | None = None,
    long_class: Sequence[str] = (),
    reference_class: str | None = None,
    class_sign: str | None = None,
    intercept_row: str | None = None,
    packed: Sequence[str] = (),
    frequency_of: str | None = None,
    offline: bool = False,
    dry_run: bool = False,
    clients: LookupClients | None = None,
) -> SupplementDraftResult:
    """Append reviewed-strand candidates and identity or multinomial outcomes for a local supplement.

    Each class_column binds CLASS=HEADER for one non-reference class. Declare reference_class
    and class_sign together. For long input name long_class_column, the ordered long_class labels,
    and the rsid and coefficient headers in column. Only the id named by intercept_row supplies constants.

    `file` is a UTF-8 tab- or comma-delimited text table, optionally gzipped. A spreadsheet workbook
    (`.xlsx`, `.ods`, `.xls`), the form publishers usually serve, is refused by its leading bytes before any
    decoding, naming the container: export the sheet first (S233).
    In numeric fields named by `packed`, check a bracketed interval and keep only its estimate.
    """
    require_species(spec_dir, pass_name=draft_model_terms.__name__)
    for name in packed:
        if name not in _NUMERIC_FIELDS:
            allowed = sorted(_NUMERIC_FIELDS)
            raise DraftError(
                f"unknown --packed field {name!r}. Choose from {len(allowed)} fields ({examples(allowed)})"
            )
    result = SupplementDraftResult()
    model = model.strip()
    if not source.strip() or TEMPLATE_PLACEHOLDER in source:
        raise DraftError("--source needs a paper name")
    try:
        declared_use = check_vocab(declared_use, VALID_DECLARED_USE, "--use") or declared_use
        frequency_of = check_vocab(frequency_of, _FREQUENCY_OF, "--frequency-of")
    except ValueError as exc:
        raise DraftError(str(exc)) from exc
    binding = spec_dir / "pgs.csv"
    if binding.is_file():
        with binding.open(encoding="utf-8", newline="") as handle:
            if any(key_text(row.get("model") or "") == key_text(model) for row in csv.DictReader(handle)):
                raise DraftError(f"model {model!r} is bound to a Catalog score; choose a local model handle")
    classes = _class_model(
        class_column,
        reference_class,
        class_sign,
        intercept_row,
        phenotype,
        long_class_column=long_class_column,
        long_class=long_class,
    )
    if classes:
        outcomes = [_outcome(model, classes.reference, citation, reference=classes.reference)]
        outcomes.extend(
            _outcome(model, label, citation, reference=classes.reference) for label in classes.labels
        )
        result.class_counts = {label: {} for label in classes.labels}
        if classes.intercept is None:
            result._group("no intercept drafted", "name the id with --intercept-row", kind="note")
    else:
        outcomes = [_outcome(model, phenotype, citation)]
    missing = _missing_outcomes(spec_dir, outcomes, classes=classes)
    paper = SourceTerms(source=source.strip())
    terms_by_source = {paper.source: paper}
    commit = licence_commit(
        sources=[paper.source],
        source_terms=terms_by_source,
        spec_dir=spec_dir,
        declared_use=declared_use,
        dataset=None,
        error=DraftError,
    )
    try:
        container = _workbook(file)
        if container is not None:
            raise DraftError(
                f"supplement {file} is {container}; the drafter reads {_SUPPLEMENT_FORMAT}. "
                "Export the sheet that holds the terms as TSV or CSV first."
            )
        terms = _read(file, model, column, frequency_of, result, packed=frozenset(packed), classes=classes)
    except (OSError, EOFError, UnicodeError, csv.Error) as exc:
        raise DraftError(f"could not read supplement {file}: {exc}") from exc
    if not terms:
        return result
    loci = [term for term in terms if term.row.covariate is None]
    sites = _sites(loci, offline, clients) if loci and spec_genome_build(spec_dir) == "GRCh38" else {}
    partials = _draft_rows(terms, sites, result)
    if not partials:
        return result
    report = append_partial_rows(spec_dir, _PROVIDER.table, partials, dry_run=dry_run, before_commit=commit)
    # Moving a matched row to differs changes the report only. It still counts toward coverage.
    covered = any(outcome.covered for outcome in report.outcomes)
    _report_differences(report, partials)
    result.report = report
    result.added = len(report.added)
    outcome_added = False
    if classes:
        for partial, decision in zip(partials, report.outcomes, strict=True):
            counts = result.class_counts[_required_text(partial.cells["phenotype"])]
            counts[decision.status] = counts.get(decision.status, 0) + 1
    if missing:
        appended = append_partial_rows(spec_dir, "meta.csv", missing, dry_run=dry_run, before_commit=commit)
        outcome_added = bool(appended.added)
    if classes:
        action = "would be added" if dry_run else "added"
        result.outcome = (
            f"class outcomes: {len(missing)} {action}, {len(outcomes) - len(missing)} already present"
        )
    elif not missing:
        result.outcome = "outcome already exists"
    else:
        result.outcome = "outcome would be added" if dry_run else "outcome added"
    if not dry_run:
        result.provenance_notes = record_draft_provenance(
            provider=_PROVIDER,
            sources=[paper.source],
            source_terms=terms_by_source,
            spec_dir=spec_dir,
            dataset=None,
            covered=covered,
            drafted=bool(report.added or outcome_added),
            declared_use=declared_use,
            error=DraftError,
        )
    return result
