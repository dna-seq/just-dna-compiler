"""Replay the authored overrides of one bound identity model (RM680)."""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import fields

from pydantic import RootModel, TypeAdapter
from pydantic.dataclasses import dataclass

from just_dna_format.base import IDENTITY_FIELDS
from just_dna_format.findings import CodedRefusal
from just_dna_format.integrity import fact_signature
from just_dna_format.keys import (
    KeyAllele,
    RowKey,
    key_allele,
    key_compared,
    key_int,
    key_of,
    key_rsid,
    key_text,
    row_key,
)
from just_dna_format.pgs import CatalogScoreTermRow
from just_dna_format.scoring import ModelTermRow


@dataclass(frozen=True, slots=True)
class EffectiveTerm:
    """Canonical scoring fields. An authored event can have several non-counted alleles."""

    rsid: str | None
    chrom: str | None
    start: int | None
    effect_allele: str
    other_allele: str | None
    coefficient: float
    effect_allele_frequency: float | None


_EFFECTIVE_FIELDS = tuple(field.name for field in fields(EffectiveTerm))
_TERM_ADAPTER = TypeAdapter(EffectiveTerm)


@dataclass(frozen=True, slots=True)
class EffectiveScore:
    """The terms and signature of one score, redundant edit count and multi-allele site count."""

    terms: tuple[EffectiveTerm, ...]
    effective_signature: str
    redundant: int
    shared_sites: int


def term_locus(term: CatalogScoreTermRow | ModelTermRow | EffectiveTerm) -> RowKey:
    """The key an override addresses a term by: chromosome and start, or the rsID of an unplaced term."""
    if term.chrom is not None and term.start is not None:
        return key_of(key_compared("chrom", term.chrom), key_int(term.start))
    return key_of(key_rsid(term.rsid) if term.rsid is not None else None)


def _allele_examples(alleles: Sequence[str]) -> str:
    # Preserve the compiler's table_checks._examples wording without importing a higher tier.
    shown = "; ".join(alleles[:3])
    extra = len(alleles) - 3
    return f"e.g. {shown}" + (f" (+{extra} more)" if extra > 0 else "")


def _replacement(edit: ModelTermRow, base: EffectiveTerm | None, *, counted: KeyAllele) -> EffectiveTerm:
    # Resolution can fill ref alone. Only an authored allele pair states the other allele.
    if edit.ref and edit.alts:
        alleles = {
            key_allele("other_allele", allele)
            for allele in (edit.ref, *edit.alts.split(","))
            if allele.strip()
        }
    elif base:
        alleles = {
            key_allele("other_allele", allele) for allele in (base.effect_allele, base.other_allele) if allele
        }
    else:
        alleles = set()
    others = alleles - {counted}
    other = ",".join(sorted(others)) if (edit.alts or len(others) == 1) and others else None
    chrom, start = edit.chrom, edit.start
    if chrom is None or start is None:
        chrom, start = (base.chrom, base.start) if base else (None, None)
    rsid = edit.rsid or (base.rsid if base else None)
    return EffectiveTerm(
        rsid=key_rsid(rsid) if rsid else None,
        chrom=key_compared("chrom", chrom) if chrom else None,
        start=start,
        effect_allele=counted,
        other_allele=other,
        coefficient=edit.coefficient,
        effect_allele_frequency=edit.effect_allele_frequency,
    )


def _scored(term: EffectiveTerm) -> tuple[object, ...]:
    """The fields a score is computed from. Redundancy is judged on these alone: a published
    calibration describes the score, and `effect_allele_frequency` changes no score (it feeds only the
    analytic reference), so an override that restates a Catalog term without its frequency alters
    nothing that calibration describes and must not withhold it (D14 c)."""
    return tuple(getattr(term, name) for name in _EFFECTIVE_FIELDS if name != "effect_allele_frequency")


def _replay(
    base: Sequence[CatalogScoreTermRow], edits: Sequence[ModelTermRow]
) -> tuple[tuple[EffectiveTerm, ...], int, int]:
    by_place: dict[RowKey, dict[str, EffectiveTerm]] = defaultdict(dict)
    by_id: dict[str, set[RowKey]] = defaultdict(set)
    needs_ids = any(len(term_locus(edit)) == 1 for edit in edits)
    for row in base:
        place = term_locus(row)
        term = _TERM_ADAPTER.validate_python(
            dict(zip(_EFFECTIVE_FIELDS, row_key(row, _EFFECTIVE_FIELDS), strict=True))
        )
        if term.effect_allele in by_place[place]:
            raise CodedRefusal(
                "catalog_terms_repeated",
                f"repeated locus {place} with effect allele {term.effect_allele} in catalog_score_terms.csv",
            )
        by_place[place][term.effect_allele] = term
        if needs_ids and term.rsid is not None:
            by_id[term.rsid].add(place)
    # Match every edit to the pristine base before applying any: deleting one allele
    # must not change which term a later override can address at the same site.
    replacements: dict[tuple[RowKey, str], EffectiveTerm | None] = {}
    redundant = 0
    for edit in edits:
        if edit.covariate is not None or edit.phenotype is not None:
            raise CodedRefusal(
                "score_override_unappliable", "a Catalog-bound score takes only locus terms with no phenotype"
            )
        place = term_locus(edit)
        if len(place) == 1 and edit.rsid is not None:
            matches = by_id.get(key_rsid(edit.rsid), set())
            if len(matches) > 1:
                raise CodedRefusal(
                    "score_override_unappliable",
                    f"unplaced rsID {edit.rsid} matches {len(matches)} Catalog loci",
                )
            if matches:
                place = next(iter(matches))
        if edit.effect_allele is None:
            raise CodedRefusal(
                "score_override_unappliable",
                "a locus term requires effect_allele to say which allele is counted",
            )
        counted = key_allele("effect_allele", edit.effect_allele)
        alleles = by_place[place]
        if len(alleles) > 1 and counted not in alleles:
            site = ":".join(map(str, place))
            raise CodedRefusal(
                "score_override_unappliable",
                f"override effect allele {counted} cannot match: "
                f"{site} has {len(alleles)} base effect alleles: {_allele_examples(sorted(alleles))}",
            )
        allele = next(iter(alleles)) if len(alleles) == 1 else counted
        target = (place, allele)
        if target in replacements:
            raise CodedRefusal(
                "score_override_unappliable",
                f"repeated locus {place} for effect allele {target[1]} in authored overrides",
            )
        original = alleles.get(allele)
        if edit.coefficient == 0:
            replacements[target] = None
            redundant += int(original is None)
        else:
            term = _replacement(edit, original, counted=counted)
            redundant += int(original is not None and _scored(original) == _scored(term))
            replacements[target] = term
    for (place, allele), replacement in replacements.items():
        by_place[place].pop(allele, None)
        if replacement is not None:
            by_place[place][replacement.effect_allele] = replacement
    # Keep the compiler's traversal: loci in first-seen order, then surviving base alleles
    # followed by replacements in edit order within each locus. The signature ignores order.
    terms = tuple(term for alleles in by_place.values() for term in alleles.values())
    return terms, redundant, sum(len(alleles) > 1 for alleles in by_place.values())


def override_rows(artifact_rows: Iterable[Mapping[str, object]]) -> list[ModelTermRow]:
    """`model_terms.parquet` rows as the `ModelTermRow`s `effective_terms` replays (0.16, RM746).

    Pass one mapping per row, such as polars' `iter_rows(named=True)`, already selected for the bound
    model. Other columns are ignored. Resolution can fill `ref` on a term whose author stated no alleles,
    and a `ref` alone names no event, so `ModelTermRow` refuses it: `ref` and `alts` are kept only where
    `authored_ident` says the author wrote them. The filled position stays, since a replay addresses a
    term by it, and so do the artifact's own `authored_ident` and `variant_key`.

    Array readers may supply the identifiers as an iterable or via `tolist()`.
    A row with missing or unreadable `authored_ident` raises `ValueError`: which alleles were authored is then unknown.
    """
    rows: list[ModelTermRow] = []
    for index, artifact_row in enumerate(artifact_rows):
        stamps = {name: artifact_row.get(name) for name in ("authored_ident", "variant_key")}
        authored = stamps["authored_ident"]
        tolist = getattr(authored, "tolist", None)
        if callable(tolist) and not isinstance(authored, memoryview):
            authored = tolist()
        # Materialize once. Both allele checks and the returned stamp need the same identifiers.
        # Check the type before comparing a member: a nested Series has no scalar truth value.
        unknown = (
            f"model_terms.parquet row {index} has no authored_ident, so its authored alleles are unknown"
        )
        if isinstance(authored, (str, bytes, bytearray, memoryview)) or not isinstance(authored, Iterable):
            raise ValueError(unknown)
        authored = list(authored)
        if any(not isinstance(name, str) or name not in IDENTITY_FIELDS for name in authored):
            raise ValueError(unknown)
        stamps["authored_ident"] = authored
        cells = {
            name: artifact_row.get(name)
            for name in ModelTermRow.model_fields
            if name not in stamps and not (name in ("ref", "alts") and name not in authored)
        }
        rows.append(ModelTermRow.model_validate(cells).model_copy(update=stamps))
    return rows


def effective_terms(
    base_rows: Sequence[CatalogScoreTermRow], override_rows: Sequence[ModelTermRow]
) -> EffectiveScore:
    """Replay one Catalog score on one build with the bound model's overrides.

    Match against the pristine base, replace or delete each targeted allele once, and
    return the effective terms with the signature used in BoundScore. Pass an empty
    override sequence for an unedited score. Ambiguous edits raise CodedRefusal.
    """
    if len({(row.pgs_id, row.source_build) for row in base_rows}) != 1:
        raise ValueError("effective_terms requires terms of one pgs_id and one source_build")
    if len({key_text(edit.model) for edit in override_rows}) > 1:
        raise ValueError("effective_terms requires overrides of at most one model")
    terms, redundant, shared_sites = _replay(base_rows, override_rows)
    # fact_signature consumes pydantic models. A root model serializes the read-time
    # dataclass as the seven fields themselves, without an enclosing "root" key.
    signature = fact_signature([RootModel(term) for term in terms], _EFFECTIVE_FIELDS)
    return EffectiveScore(
        terms=terms, effective_signature=signature, redundant=redundant, shared_sites=shared_sites
    )
