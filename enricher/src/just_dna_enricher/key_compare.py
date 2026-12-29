"""How each keyed function compares a key with a cell, on every route (0.9, the RM430 follow-up).

The remote compare was not the local compare: the holder compared a whole cell exactly, so a gene in
another case, or inside a `;`-joined cell, answered locally and went missing remotely with nothing said
(the pm, 2026-11-18, fixed as a class). `KEY_COMPARES` is the one registry of those compares, by lane,
table and column. Each keyed function builds its local SQL from its entry, and `remote.RemoteLane.compares`
reads the same entry for the holder, so the two routes cannot compare apart. A leaf: it imports the
format normalizers and nothing of this package, so a reader, the holder and `clients` can all read
it without one importing the other. `KeyCompare.described` is wire text: the holder compares the registry's
lane reply with it byte for byte. Changing that wording is a cross-repository change.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache
from sys import maxunicode

from just_dna_format.keys import CURIE_PATTERN, key_allele, key_curie, key_text
from just_dna_format.spelling import drug_key, fold_chrom, gene_key
from just_dna_format.vrs import normalize_chrom


@dataclass(frozen=True)
class KeyCompare:
    """How a keyed function compares a key with a cell: the one declaration its local SQL and a remote
    route read (0.9, the RM430 follow-up: the remote compare is not the local compare).

    `fold`: compared by `spelling.gene_key`, so case and surrounding space do not make two keys
    (the SQL character mapping is derived from that function).
    `separator`: the cell holds several members joined by it (`KLC1;XRCC3`), and a key matches when any
    member does. `rsid` (review round 1, item 5): the key is read as an rsID, lower case and `rs`
    prefixed (`RS334` and `334` are `rs334`), and compared with the whole cell exactly, which the snapshot
    stores in that spelling; only the key is read, so the registry's proxy compares it too when sent the
    key as read (`cell_exact`). `normalize` reads a key for a column already stored in its comparison spelling.
    A column a keyed function declares nothing for compares the whole cell
    exactly.
    """

    fold: bool = False
    separator: str | None = None
    rsid: bool = False
    normalize: Callable[[str], str] | None = None

    @property
    def described(self) -> str:
        """The comparison in words, used in messages and the registry's `compares` response field."""
        parts = (
            (["by gene_key"] if self.fold else [])
            + (["as an rsID (`RS334` is `rs334`)"] if self.rsid else [])
            + (["with the key normalized"] if self.normalize is not None else [])
            + (
                [f"member by member of a {self.separator!r}-joined cell"]
                if self.separator is not None
                else []
            )
        )
        return ", ".join(parts) or "exactly"

    @property
    def exact(self) -> bool:
        """Whether a key as given is compared with the whole cell, byte for byte: no reading on either side."""
        return self.cell_exact and not self.rsid and self.normalize is None

    @property
    def cell_exact(self) -> bool:
        """Whether the whole cell is compared byte for byte with the key as `key` reads it."""
        return not self.fold and self.separator is None

    def key(self, value: object) -> str:
        """Read a stated key using the declared gene, rsID or column-specific normalization."""
        if self.fold:
            return gene_key(str(value))
        if self.normalize is not None:
            return self.normalize(str(value))
        return _rsid_token(str(value)) if self.rsid else str(value)

    def members(self, cell: object) -> tuple[str, ...]:
        """The keys a stored `cell` answers to, in order, once each; none for an empty cell."""
        if cell is None:
            return ()
        text = str(cell)
        parts = text.split(self.separator) if self.separator is not None else [text]
        if not self.exact:
            parts = [part for part in parts if part.strip()]
        return (text,) if self.cell_exact else tuple(dict.fromkeys(self.key(part) for part in parts))

    def _sql_key(self, token: str) -> str:
        """A bound comparison key in the type used by the SQL join."""
        return token

    def predicate(self, column: str, *, negated: bool = False) -> str:
        """SQL true where `column`'s cell answers to any key in one bound `VARCHAR[]` parameter (with
        `negated`, true where a stated cell answers to none). A `NULL` cell matches neither way, as SQL's
        `lower(gene) <> ?` read it before this predicate: an unstated cell is no key and no other key."""
        cell = f'CAST("{column}" AS VARCHAR)'
        member = cell if self.separator is None else "member"
        if self.fold:
            member = _gene_sql(member)
        if self.separator is None:
            # A gene panel may ask for thousands of symbols. IN hashes the probe set.
            test = f"{member} IN (SELECT unnest(?::VARCHAR[]))"
        else:
            split = f"string_split({cell}, '{self.separator.replace(chr(39), chr(39) * 2)}')"
            test = f"list_has_any(list_transform({split}, lambda member: {member}), ?::VARCHAR[])"
        return f"({cell} IS NOT NULL AND NOT ({test}))" if negated else test

    def spellings(self, values: Sequence[str]) -> dict[str, list[str]]:
        """Map each comparison key to its distinct requested spellings, keeping their input order."""
        asked: dict[str, list[str]] = {}
        for value in dict.fromkeys(values):
            if value and value.strip():
                asked.setdefault(self.key(value), []).append(value)
        return asked

    def parameter(self, values: Sequence[object]) -> list[str]:
        """The bound `VARCHAR[]` for `values` under this compare, sorted and once each."""
        return sorted({self.key(value) for value in values if value is not None and str(value).strip()})


@cache
def _key_characters() -> tuple[str, ...]:
    """Scan Unicode once. These keys use ASCII punctuation, whitespace, casefold and upper.

    Only send characters those operations can change through the normalizers. In particular,
    key_curie need not split, parse and sort a million unchanged single-character tokens.
    """
    return tuple(
        ch
        for ch in map(chr, range(maxunicode + 1))
        if ch.isascii() or ch.isspace() or ch.casefold() != ch or ch.upper() != ch
    )


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


@cache
def _alphabet(normalize: Callable[[str], str]) -> tuple[str, str, str]:
    """The normalizer's trim characters, delimiters and SQL fold map, from this Python's Unicode data.

    Case folding maps one code point to a string, independently of its neighbours. A whitespace
    character trims at the ends but stays verbatim inside a name, so it is absent from the fold map.
    key_text collapses those runs separately. A non-space that disappears on its own is structural:
    the version delimiter for a stable ID or a token separator for key_curie.
    """
    whitespace: list[str] = []
    delimiters: list[str] = []
    folds: dict[str, str] = {}
    for char in _key_characters():
        key = normalize(char)
        if not key:
            (whitespace if char.isspace() else delimiters).append(char)
        elif key != char:
            folds[char] = key

    # Each source is a single character. Folded values may have several (ß → ss).
    sources = _literal("".join(folds))
    # No case fold introduces a line break. Two strings keep the SQL parser from building
    # a separate expression for every code point on every query.
    values = _literal("\n".join(folds.values()))
    mapping = f"map(string_split({sources}, ''), string_split({values}, chr(10)))"
    return "".join(whitespace), "".join(delimiters), mapping


def _case_sql(text: str, normalize: Callable[[str], str], *, source: str) -> str:
    _, _, folds = _alphabet(normalize)
    # Gene symbols, stable IDs, tissue names and CURIEs are normally ASCII. Keep the
    # per-character lookup for the exceptional row, including expansions such as ß → SS.
    # Check the raw source so the ASCII test never repeats a trim, split or regexp.
    ascii_case = "upper" if normalize("a") == "A" else "lower"
    letters = f"string_split({text}, '')"
    folded = f"list_transform({letters}, lambda ch: coalesce(list_extract(map_extract({folds}, ch), 1), ch))"
    return (
        f"CASE WHEN strlen({source}) = length({source}) THEN {ascii_case}({text}) "
        f"ELSE array_to_string({folded}, '') END"
    )


def _gene_sql(cell: str) -> str:
    """A standalone DuckDB expression for gene_key, including Python whitespace and Unicode casefold."""
    whitespace, _, _ = _alphabet(gene_key)
    return _case_sql(f"trim({cell}, {_literal(whitespace)})", gene_key, source=cell)


def _curie_sql(cell: str, normalize: Callable[[str], str]) -> str:
    """One key per efo_id, including when that key is a sorted sequence of tokens."""
    whitespace, separators, _ = _alphabet(normalize)
    parts = f"regexp_split_to_array({cell}, '[{separators}]')"
    trimmed = f"list_transform({parts}, lambda part: trim(part, {_literal(whitespace)}))"
    tokens = f"list_filter({trimmed}, lambda token: token <> '')"
    # RE2's \S excludes only ASCII whitespace. Use the same set as Python inside an
    # accession too, or a non-CURIE can be mistaken for a case-sensitive accession.
    # Exclude the token separators as well so a whole sequence never takes the single-ID path.
    pattern = _literal(CURIE_PATTERN.pattern.replace(r"\S", f"[^{whitespace}{separators}]"))
    # Read the canonical punctuation from a single ID and a pair of one-letter tokens.
    colon = _literal(normalize("a_b")[1:-1])
    joiner = _literal(normalize(f"a{separators[0]}b")[1:-1])

    def single_id(text: str, *, fallback: str) -> str:
        prefix = f"regexp_extract({text}, {pattern}, 1)"
        accession = f"regexp_extract({text}, {pattern}, 2)"
        return f"CASE WHEN {prefix} <> '' THEN upper({prefix}) || {colon} || {accession} ELSE {fallback} END"

    key = single_id("token", fallback=_case_sql("token", normalize, source="token"))
    keys = f"list_transform({tokens}, lambda token: {key})"
    # The Catalog slice has one CURIE per ID. Only split and sort the exceptional cell.
    return single_id(cell, fallback=f"array_to_string(list_sort({keys}), {joiner})")


def _contig(value: str) -> str:
    """Fold a primary contig and preserve a scaffold's own identifier."""
    return fold_chrom(value) or value


def _bare_contig(value: str) -> str:
    """Read a contig on a snapshot that stores all its contigs without the chr prefix."""
    return normalize_chrom(value) or ""


def _witness_contig(chrom: str) -> str:
    """The ClinVar-GkM witness stores contig names in upper case."""
    token = chrom.strip()
    if token[:3].lower() == "chr":
        token = token[3:]
    token = token.upper()
    return "MT" if token == "M" else token


def _ensembl_id(value: str) -> str:
    """Read rsIDs as rsIDs, leaving other Ensembl identifiers (such as COSV IDs) verbatim."""
    token = _rsid_token(value)
    return token if token[2:].isascii() and token[2:].isdigit() else value


def _rsid_token(rsid: str) -> str:
    """An rsID as the snapshots spell one: lower case, `rs` prefixed (`RS334` and `334` are `rs334`).

    The one spelling every keyed function reads an asked rsID in (CIViC's, ClinPGx's and ClinVar-GKM's,
    through `KeyCompare(rsid=True)`), and `ClinVarGkmWitness.by_rsid`'s reading."""
    token = rsid.strip().lower()
    return token if token.startswith("rs") else f"rs{token}"


class _RsidNumber(KeyCompare):
    """dbSNP history stores the number alone. Cast the probe, keeping the BIGINT column bare."""

    @property
    def described(self) -> str:
        return "as an rsID's number (`RS334` and `334` are 334)"

    def key(self, value: object) -> str:
        token = _rsid_token(str(value))
        digits = token.removeprefix("rs")
        # DuckDB would also cast signs, decimals and exponents. Only digits name an rsID.
        if not (digits.isascii() and digits.isdigit()):
            return token
        return digits.lstrip("0") or "0"

    def _sql_key(self, token: str) -> str:
        return f"try_cast({token} AS BIGINT)"

    def predicate(self, column: str, *, negated: bool = False) -> str:
        # An unreadable or out-of-range key must not turn NOT IN into unknown for every cell.
        numbers = f"SELECT {self._sql_key('unnest(?::VARCHAR[])')} AS rs"
        test = f'"{column}" IN (SELECT rs FROM ({numbers}) WHERE rs IS NOT NULL)'
        return f'("{column}" IS NOT NULL AND NOT ({test}))' if negated else test


def _declared_normalizer(compare: KeyCompare) -> Callable[[str], str]:
    """The normalizer a derived predicate is written from; a declaration without one is a mistake here."""
    if compare.normalize is None:
        raise TypeError(f"{type(compare).__name__} derives its SQL from `normalize`, and none was declared")
    return compare.normalize


class _TraitIds(KeyCompare):
    """A Catalog cell is a list of structs. Only each member's ontology ID is a key."""

    @property
    def described(self) -> str:
        return "by key_curie on each efo_id"

    @property
    def cell_exact(self) -> bool:
        return False

    def members(self, cell: object) -> tuple[str, ...]:
        if not isinstance(cell, list):
            return ()
        return tuple(
            dict.fromkeys(
                self.key(value)
                for item in cell
                if isinstance(item, dict) and isinstance(value := item.get("efo_id"), str) and value.strip()
            )
        )

    def predicate(self, column: str, *, negated: bool = False) -> str:
        # One key per struct. Upper-casing the entire ID and replacing every colon gives only
        # a superset: key_curie folds the prefix alone and preserves the accession verbatim.
        cell = f'"{column}"'
        normalize = _declared_normalizer(self)
        whitespace, _, _ = _alphabet(normalize)
        stated = f"list_filter({cell}, lambda trait: trim(trait.efo_id, {_literal(whitespace)}) <> '')"
        key = _curie_sql("trait.efo_id", normalize)
        test = f"list_has_any(list_transform({stated}, lambda trait: {key}), ?::VARCHAR[])"
        return f"({cell} IS NOT NULL AND NOT ({test}))" if negated else test


@dataclass(frozen=True, kw_only=True)
class _GtexScope(KeyCompare):
    """GTEx stores versioned IDs and the v8 roster's mixed-case ASCII tissue names."""

    description: str

    @property
    def described(self) -> str:
        return self.description

    @property
    def cell_exact(self) -> bool:
        return False

    def predicate(self, column: str, *, negated: bool = False) -> str:
        cell = f'"{column}"'
        normalize = _declared_normalizer(self)
        whitespace, delimiter, _ = _alphabet(normalize)
        trimmed = f"trim({cell}, {_literal(whitespace)})"
        if delimiter:
            text = f"split_part({trimmed}, {_literal(delimiter)}, 1)"
        else:
            space = normalize("a  b")[1:-1]
            text = f"regexp_replace({trimmed}, '[{whitespace}]+', {_literal(space)}, 'g')"
        key = _case_sql(text, normalize, source=cell)
        # members skips a blank cell, but a stated version alone has the empty stable key.
        # Keep the blank test inside NOT so a blank (unlike NULL) answers a negated probe.
        test = f"({trimmed} <> '' AND {key} IN (SELECT unnest(?::VARCHAR[])))"
        return f"({cell} IS NOT NULL AND NOT ({test}))" if negated else test


#: The compare of a column a keyed function declares nothing for: the whole cell, exactly.
EXACT = KeyCompare()

#: A gene folded by `gene_key`, the whole cell (CIViC's, CPIC's).
_FOLDED = KeyCompare(fold=True)
#: A gene folded by `gene_key`, member by member of a `;`-joined cell (ClinPGx's `gene`, the labels' `genes`).
_FOLDED_MEMBERS = KeyCompare(fold=True, separator=";")
#: An rsID read as the snapshot spells one, the cell compared whole (CIViC's, ClinPGx's, ClinVar-GKM's `rsid`).
_RSID = KeyCompare(rsid=True)
_RSID_NUMBER = _RsidNumber(rsid=True)

_CHROM = KeyCompare(normalize=_contig)
_BARE_CHROM = KeyCompare(normalize=_bare_contig)

# Single-column comparisons after lookup_eqtl has placed and oriented the allele.
_GTEX_SITE = {
    "chrom": _CHROM,
    "start": EXACT,
    "ref": KeyCompare(normalize=lambda value: key_allele("ref", value)),
    "alt": KeyCompare(normalize=lambda value: key_allele("alt", value)),
}
_GTEX_SCOPE = {
    "gene_id": _GtexScope(
        normalize=lambda value: value.strip().partition(".")[0].upper(),
        description="by stable Ensembl gene ID",
    ),
    "tissue": _GtexScope(normalize=key_text, description="by tissue name using key_text"),
}

#: Snapshot lookup keys by lane, payload table and column. The remote holder reads the
#: same declarations for the subset of these keys supported by its protocol.
KEY_COMPARES: dict[str, dict[str, dict[str, KeyCompare]]] = {
    "ensembl": {"homo_sapiens": {"id": KeyCompare(normalize=_ensembl_id), "chrom": _CHROM, "start": EXACT}},
    "dbsnp_history": {"merged": {"rs": _RSID_NUMBER}, "unsupported": {"rs": _RSID_NUMBER}},
    "clinvar": {
        "clinvar": {
            "rsid": _RSID,
            "chrom": _CHROM,
            "start": EXACT,
            "ref": EXACT,
            "alt": EXACT,
            "gene": _FOLDED,
        },
        "citations": {"variation_id": EXACT},
    },
    "gwas_catalog": {
        "associations": {"linked_rsid": _RSID, "efo_traits": _TraitIds(normalize=key_curie)},
        "genomic-contexts": {"gene": _FOLDED, "rs_id": _RSID},
    },
    "gtex_eqtl": {
        "significant": {**_GTEX_SITE, **_GTEX_SCOPE},
        "tested_genes": {"chrom": _CHROM, **_GTEX_SCOPE},
        "tested_variants": _GTEX_SITE,
    },
    "constraint": {"gnomad_constraint": {"gene": _FOLDED}},
    "mane": {"summary": {"symbol": _FOLDED}},
    "pharmvar": {"alleles": {"gene": _FOLDED}, "variants": {"gene": _FOLDED}},
    "pubmind": {"pubmind": {"chrom": _BARE_CHROM, "start": EXACT, "ref": EXACT, "alt": EXACT}},
    "opentargets": {
        "variants": {"chrom": _BARE_CHROM, "position": EXACT, "ref": EXACT, "alt": EXACT},
        "consequences": {"variant_id": KeyCompare(normalize=str.strip)},
        "credible_set_members": {"variant_id": KeyCompare(normalize=str.strip)},
    },
    "clinpgx": {"annotations": {"gene": _FOLDED_MEMBERS, "rsid": _RSID}},
    "drug_labels": {"drug_labels": {"genes": _FOLDED_MEMBERS}},
    "civic": {"civic": {"gene": _FOLDED, "rsid": _RSID}},
    "clinvar_gkm": {
        "clinvar_gkm-indels": {"rsid": _RSID, "chrom": KeyCompare(normalize=_witness_contig), "pos": EXACT}
    },
    "cpic": {
        **{table: {"gene": _FOLDED} for table in ("genes", "alleles", "diplotypes", "allele_definitions")},
        "recommendations": {"gene": _FOLDED, "drug": KeyCompare(normalize=drug_key)},
    },
}


def lane_compare(lane: str, table: str, column: str) -> KeyCompare:
    """How `column` of `lane`'s `table` is compared with a key: its `KEY_COMPARES` entry, else `EXACT`."""
    return KEY_COMPARES.get(lane, {}).get(table, {}).get(column, EXACT)
