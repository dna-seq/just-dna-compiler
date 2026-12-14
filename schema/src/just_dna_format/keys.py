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
from collections.abc import Iterable
from functools import cache
from typing import Any, NewType, Union, get_args, get_origin

from pydantic import BaseModel, TypeAdapter, ValidationError

from just_dna_format.base import case_insensitive_allele_fields, field_vocabularies
from just_dna_format.spelling import COMPARISON_KEYS, comparison_key, fold_chrom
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
    """Free text: surrounding whitespace removed, nothing else."""
    return KeyText(raw.strip())


def key_compared(column: str, raw: str) -> KeyCompared:
    """A compared kind through `spelling.comparison_key` (`APOE` and `apoe` are one gene)."""
    return KeyCompared(str(comparison_key(column, raw.strip())))


def key_rsid(raw: str) -> KeyRsid:
    """An rsID lower-cased; a value that is not one stays as written (stripped)."""
    text = raw.strip()
    return KeyRsid(text.lower() if _RSID_ANY_CASE.match(text) else text)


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
    return KeyNumber(float(value))


def key_int(value: int) -> KeyInt:
    """An int by value."""
    return KeyInt(int(value))


def key_bool(value: bool) -> KeyBool:
    """A boolean by value."""
    return KeyBool(bool(value))


def _scalar_type(annotation: Any) -> type | None:
    """The one scalar type of an optional field (`float | None` gives `float`), or `None`."""
    if get_origin(annotation) in (Union, types.UnionType):
        members = [arg for arg in get_args(annotation) if arg is not type(None)]
        annotation = members[0] if len(members) == 1 else None
    return annotation if annotation in _SCALARS else None


@cache
def _closed_vocabulary(model: type[BaseModel], column: str) -> frozenset[str] | None:
    marker = field_vocabularies(model).get(column)
    if not marker or not marker.get("closed"):
        return None
    return frozenset(marker["options"])


def _scalar_key(scalar: type, value: Any) -> KeyPart:
    if isinstance(value, str):
        try:
            value = TypeAdapter(scalar).validate_python(value.strip())
        except ValidationError:
            return key_text(value)
    if scalar is bool:
        return key_bool(value)
    if scalar is int:
        return key_int(value)
    return key_number(value)


def cell_key(model: type[BaseModel], column: str, value: Any) -> KeyPart:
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
    if column in case_insensitive_allele_fields(model):
        return key_allele(column, text)
    field = model.model_fields.get(column)
    scalar = _scalar_type(field.annotation) if field is not None else None
    if scalar is not None:
        return _scalar_key(scalar, text)
    return key_text(text)


def row_key(row: BaseModel, fields: Iterable[str]) -> RowKey:
    """A row's key over `fields`, each cell through `cell_key`."""
    model = type(row)
    return key_of(*(cell_key(model, name, getattr(row, name, None)) for name in fields))


def render(part: KeyPart) -> str:
    """A normalized cell written once, for a key that is text (`meta.csv`'s `members_key`)."""
    if isinstance(part, bool):
        return "true" if part else "false"
    if isinstance(part, int | float):
        return json.dumps(part)
    return "" if part is None else str(part)
