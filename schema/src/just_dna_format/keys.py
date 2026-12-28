"""The keying layer: every key and stamped identity is built from normalized values only (RM543, D5, D6).

**Anything keyed is normalized, harmonized, deterministically sorted and brought to one canonical shape
before it is compared or hashed** (D5). Two spellings of one value (`G/A` and `A/G`, `RS123` and
`rs123`, `0.50` and `0.5`, `no-function` and `no_function`, `chr12` and `12`, `APOE` and `apoe`) used to
reach a key as spelled, and the defect was found and fixed one site at a time (RM214, RM215, RM270,
RM273, RM363, RM375, RM454, RM543).

D6 makes the rule a type. Each canonical shape below is a `NewType`, and its constructor is called in
this module only (an AST walk over the three packages holds that), inside the normalizer for its kind of
column. `row_key` and `key_of` accept only those types, so a raw `str` or `float` reaching a key is a
static type error: CI runs the type checker over the packages before the tests and fails on any error
naming one of these types (`.claude/key_type_gate.py`). The walked two-spellings test over every model's
`_KEY_FIELDS` is the second guard, for a column whose rule is missing here.

`cell_key` chooses the rule from the model's own declarations, never from a list kept beside them: a
closed vocabulary (`field_vocabularies`), a compared kind (`spelling.COMPARISON_KEYS`), an allele cell
whose grammar is case-insensitive (`CASE_INSENSITIVE_ALLELE`), an rsID, a `variant_key`, and the field's
scalar type. Anything else is text, compared with its surrounding whitespace removed and nothing more,
because a sentence or a name has no second spelling this layer could know.

A value the column would refuse is keyed as written (stripped): the key never raises, and the check that
owns the value still reports it.
"""

import json
import re
import types
from collections.abc import Callable, Iterable
from functools import cache
from typing import ClassVar, NewType, Protocol, Union, get_args, get_origin, runtime_checkable

from pydantic import BaseModel, TypeAdapter, ValidationError

from just_dna_format.base import case_insensitive_allele_fields, field_vocabularies
from just_dna_format.spelling import COMPARISON_KEYS, comparison_key, doi_key, fold_chrom
from just_dna_format.vocab import match_vocab

#: Free text: stripped, otherwise as written.
KeyText = NewType("KeyText", str)
#: A compared kind (`gene`, `drug`, `doi`, `chrom`, `modifier_gene`), through `spelling.comparison_key`.
KeyCompared = NewType("KeyCompared", str)
#: A closed vocabulary's declared member (`-` and `_` are one separator).
KeyVocab = NewType("KeyVocab", str)
#: An rsID, lower-cased (`RS123` names the row stored `rs123`).
KeyRsid = NewType("KeyRsid", str)
#: A `variant_key`: an rsID lower-cased, or a coordinate whose contig is folded.
KeyVariant = NewType("KeyVariant", str)
#: An allele cell whose grammar is case-insensitive, upper-cased; an unphased genotype's alleles sorted.
KeyAllele = NewType("KeyAllele", str)
#: A float, by value (`0.50` is `0.5`).
KeyNumber = NewType("KeyNumber", float)
#: An int, by value.
KeyInt = NewType("KeyInt", int)
#: A boolean, by value.
KeyBool = NewType("KeyBool", bool)

#: One normalized cell, or `None` for an unstated one (never equal to a stated one).
KeyPart = (
    KeyText | KeyCompared | KeyVocab | KeyRsid | KeyVariant | KeyAllele | KeyNumber | KeyInt | KeyBool | None
)

#: A key: normalized cells in a fixed order.
RowKey = NewType("RowKey", tuple[KeyPart, ...])

#: The constructors the AST guard allows only inside this module.
KEY_TYPES: tuple[str, ...] = (
    "KeyText",
    "KeyCompared",
    "KeyVocab",
    "KeyRsid",
    "KeyVariant",
    "KeyAllele",
    "KeyNumber",
    "KeyInt",
    "KeyBool",
    "RowKey",
)

_RSID_ANY_CASE: re.Pattern[str] = re.compile(r"^rs\d+$", re.IGNORECASE)
_SCALARS: tuple[type, ...] = (bool, int, float)


def key_of(*parts: KeyPart) -> RowKey:
    """A key from cells already normalized: the only way a `RowKey` is made."""
    return RowKey(tuple(parts))


def key_text(raw: str) -> KeyText:
    """Free text as a key compares it: whitespace runs collapsed to one space, case folded.

    Every free-text key column measured (a source's name, a species, a tissue, a haplotype or star-allele name, a
    study or assertion id, an Ensembl transcript) names one thing whatever its case, so `gnomAD` and `gnomad`,
    `Mus musculus` and `mus  musculus` are one key. The cell itself is never rewritten."""
    return KeyText(" ".join(raw.split()).casefold())


def key_effect_unit(raw: str) -> KeyText:
    """Collapse Unicode whitespace for comparison, keeping case because mU/l and MU/l differ."""
    return KeyText(" ".join(raw.split()))


#: An ontology CURIE: a prefix, `:` or `_`, an accession (`EFO_0004340`, `EFO:0004340`, `MONDO:0005010`).
#: Grammar of a single ontology token before normalization.
CURIE_PATTERN: re.Pattern[str] = re.compile(r"^([A-Za-z][A-Za-z0-9]*)[:_](\S+)$")
#: The columns holding ontology CURIEs, one or several (`[,;|]`-separated).
CURIE_COLUMNS: frozenset[str] = frozenset({"trait_efo_id", "disease_id", "phenotype_id"})


def key_curie(raw: str) -> KeyText:
    """A CURIE cell as a key compares it: each token `PREFIX:accession` with the prefix upper-cased and `_` read
    as `:`, the tokens sorted and comma-joined, so `EFO_0004340;MONDO:1` and `mondo:1, EFO:0004340` are one key."""
    tokens = []
    for token in re.split(r"[,;|]", raw):
        text = token.strip()
        if not text:
            continue
        match = CURIE_PATTERN.match(text)
        tokens.append(f"{match.group(1).upper()}:{match.group(2)}" if match else text.casefold())
    return KeyText(",".join(sorted(tokens)))


def key_compared(column: str, raw: str) -> KeyCompared:
    """A compared kind through `spelling.comparison_key` (`APOE` and `apoe` are one gene)."""
    return KeyCompared(str(comparison_key(column, raw.strip())))


def key_rsid(raw: str) -> KeyRsid:
    """An rsID lower-cased; a value that is not one stays as written (stripped)."""
    text = raw.strip()
    return KeyRsid(text.lower() if _RSID_ANY_CASE.match(text) else text)


def _render_rsid(value: str | None) -> str:
    return "" if value is None else key_rsid(value)


def key_variant(raw: str) -> KeyVariant:
    """An rsID lower-cased, a coordinate's contig folded (`chr12:5:A` is `12:5:A`). `ref` and `alts` stay
    as written: neither is grammar-checked, so there is no case-insensitivity to inherit
    (`@non-nucleotide-spelling`)."""
    text = raw.strip()
    if _RSID_ANY_CASE.match(text):
        return KeyVariant(text.lower())
    parts = text.split(":")
    if len(parts) >= 3 and parts[1].isdigit():
        parts[0] = fold_chrom(parts[0]) or parts[0]
    return KeyVariant(":".join(parts))


def key_allele(column: str, raw: str) -> KeyAllele:
    """Upper-cased; an unphased `genotype`'s alleles sorted. A phased one keeps its order (P7)."""
    upper = raw.strip().upper()
    if column == "genotype" and "/" in upper and "|" not in upper:
        return KeyAllele("/".join(sorted(upper.split("/"))))
    return KeyAllele(upper)


def key_number(value: float) -> KeyNumber:
    """A float by value: `0.50` and `0.5` are one number."""
    return KeyNumber(0.0 if value == 0.0 else float(value))


def _render_number(value: float) -> str:
    # For a validated finite double, repr writes exactly the number json.dumps would.
    return repr(key_number(value))


def key_int(value: int) -> KeyInt:
    """An int by value."""
    return KeyInt(int(value))


def _render_int(value: int | None) -> str:
    return "" if value is None else str(key_int(value))


def key_bool(value: bool) -> KeyBool:
    """A boolean by value."""
    return KeyBool(bool(value))


def _scalar_type(annotation: object) -> type | None:
    """The one scalar type of an optional field (`float | None` gives `float`), or `None`."""
    if get_origin(annotation) in (Union, types.UnionType):
        members = [arg for arg in get_args(annotation) if arg is not type(None)]
        annotation = members[0] if len(members) == 1 else None
    return annotation if isinstance(annotation, type) and annotation in _SCALARS else None


@cache
def _closed_vocabulary(model: type[BaseModel], column: str) -> frozenset[str] | None:
    marker = field_vocabularies(model).get(column)
    if marker is None or not marker["closed"]:
        return None
    return frozenset(marker["options"])


def _scalar_key(scalar: type, value: str) -> KeyPart:
    try:
        if scalar is bool:
            return key_bool(TypeAdapter(bool).validate_python(value.strip()))
        if scalar is int:
            return key_int(TypeAdapter(int).validate_python(value.strip()))
        return key_number(TypeAdapter(float).validate_python(value.strip()))
    except ValidationError:
        return key_text(value)


def cell_key(model: type[BaseModel], column: str, value: object) -> KeyPart:
    """`model.column`'s `value` in its one canonical shape, by the column's own rule.

    `value` is a stored cell or an authored spelling of one; both land on the same key. A list cell is
    not a key part: key a list's members one by one.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return key_bool(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return key_int(value)
    if isinstance(value, float):
        return key_number(value)
    text = str(value)
    if column in COMPARISON_KEYS:
        text = str(comparison_key(column, text.strip()))
    vocab = _closed_vocabulary(model, column)
    if vocab is not None:
        member = match_vocab(text.strip(), vocab)
        return KeyVocab(member) if member is not None else key_text(text)
    if column in COMPARISON_KEYS:
        return key_compared(column, text)
    if column == "variant_key":
        return key_variant(text)
    if column.endswith("rsid"):
        return key_rsid(text)
    if column in CURIE_COLUMNS:
        return key_curie(text)
    if column == "genotype" or column in case_insensitive_allele_fields(model):
        # `genotype` on every table, marked or not: a concordance record's genotype is the same grammar.
        return key_allele(column, text)
    field = model.model_fields.get(column)
    scalar = _scalar_type(field.annotation) if field is not None else None
    if scalar is not None:
        return _scalar_key(scalar, text)
    return key_text(text)


def _key_fields(row: BaseModel, fields: Iterable[str]) -> Iterable[str]:
    """Keep legacy key positions, omitting a new optional dimension only on a model declaring it."""
    omit_when_absent = getattr(type(row), "_KEY_OMIT_WHEN_ABSENT", ())
    return (name for name in fields if name not in omit_when_absent or getattr(row, name) is not None)


def row_key(row: BaseModel, fields: Iterable[str]) -> RowKey:
    """A row's key over `fields`, each cell through `cell_key`."""
    model = type(row)
    return key_of(*(cell_key(model, name, getattr(row, name, None)) for name in _key_fields(row, fields)))


def render(part: KeyPart) -> str:
    """A normalized cell written once, for a key that is text (`meta.csv`'s `members_key`)."""
    if isinstance(part, bool):
        return "true" if part else "false"
    if isinstance(part, int | float):
        return json.dumps(part)
    return "" if part is None else str(part)


@runtime_checkable
class _KeyFields(Protocol):
    _KEY_FIELDS: ClassVar[tuple[str, ...]]


def key_fields_of(model: type[BaseModel]) -> tuple[str, ...]:
    """`model`'s declared `_KEY_FIELDS`, the columns `merge_key` keys a row on.

    A model that declares none raises `AttributeError` naming it: an unkeyed kind has no merge
    identity, and a silent `()` would merge every row of it into one (RM213)."""
    if not isinstance(model, _KeyFields):
        raise AttributeError(f"{model.__name__} declares no `_KEY_FIELDS`, so it has no merge identity")
    return model._KEY_FIELDS


@runtime_checkable
class _FallbackFields(Protocol):
    _KEY_FALLBACK_FIELDS: ClassVar[tuple[str, ...]]


def merge_key(row: BaseModel) -> RowKey:
    """The key that decides two rows of a machine-produced table are the same row.

    The enricher pass that writes each sidecar merges rather than clobbers, so it holds an `existing`
    dict and needs this tuple; **the pass reads it from here rather than restating it**, which is the
    half that makes the pass and `hints.key_fields` unable to disagree (S51). Restated, they were two
    statements of one fact — and the fact was legible nowhere outside the pass's own body, so every
    consumer re-deriving a sidecar was guessing it.

    `_KEY_FALLBACK_FIELDS`, where a kind declares one, is used when **every** primary member is null:
    `GeneValidityRow` keys on the source's own `assertion_id` and falls back to the gene's grain when
    the source published none. The two levels are tagged (`"id"` / `"grain"`) so a grain tuple can
    never collide with an id that happens to equal it.

    Raises `AttributeError` for a model declaring no key, which is the honest failure: a caller
    reaching here for an unkeyed kind has a bug, and a silent `()` would merge every row into one.

    **An EMPTY `_KEY_FIELDS` is the same bug and used to slip through** (RM213). `MeasureBinRow`
    declares `()` as a base-class default meaning *subclasses set this*, and every subclass does — but
    a bare `MeasureBinRow`, or a future kind that inherits the default and forgets, reached here and
    got `()` back. Two rows differing in every column returned equal keys, which is exactly the
    collapse the paragraph above says this function raises to prevent. Measured, not argued.

    `hints.table_key` treats the same falsy value as *no declared key* and returns `None`; that is the
    right answer to a different question (does this table publish a key?) and is deliberately not
    changed. Here the question is what two rows' identity IS, and there is no such thing as an empty
    answer to it.
    """
    declared = key_fields_of(type(row))
    if not declared:
        raise AttributeError(
            f"{type(row).__name__} declares an empty `_KEY_FIELDS`, so it has no merge identity. "
            f"A subclass pins the real key; merging on `()` would collapse every row into one."
        )
    model = type(row)
    primary = tuple(cell_key(model, name, getattr(row, name)) for name in _key_fields(row, declared))
    fallback = row._KEY_FALLBACK_FIELDS if isinstance(row, _FallbackFields) else ()
    if not fallback or any(v is not None and v != "" for v in primary):
        return key_of(KeyText("id"), *primary) if fallback else key_of(*primary)
    return key_of(KeyText("grain"), *(cell_key(model, name, getattr(row, name)) for name in fallback))


#: How `integrity.content_signature` spells a compared kind before hashing (RM543, D5). A key compares a drug
#: case-blind; the signature writes it lower-case, as CPIC and PharmGKB write an INN and every reference module
#: does, so a module that did keeps its signature byte for byte and only one spelled otherwise moves (the RM215
#: argument). A gene is not here: HGNC symbols are mixed case (`C9orf72`), so no case fold keeps a correctly spelled
#: module's signature. `chrom` is folded on input. RM545 accepts a change in published signatures for DOIs
#: (two reference DOIs carry capitals) and CURIEs (both separators occur) to use the keys' own spellings.
IDENTITY_SPELLINGS: dict[str, Callable[[str], str]] = {
    "drug": lambda value: value.strip().lower(),
    "doi": doi_key,
    **dict.fromkeys(sorted(CURIE_COLUMNS), key_curie),
}


def identity_spelling(column: str, value: str) -> str:
    """`value` of `column` as `content_signature` hashes it: `IDENTITY_SPELLINGS`, else as stored."""
    spell = IDENTITY_SPELLINGS.get(column)
    return spell(value) if spell is not None else value
