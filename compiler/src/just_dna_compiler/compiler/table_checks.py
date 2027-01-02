"""Cross-table and per-kind checks: haplotype definitions, phase ambiguity, studies, per-kind dedup
keys, and misspelled table names.
"""

import difflib
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_format.alleles import NUCLEOTIDES
from just_dna_format.base import derive_variant_key
from just_dna_format.binning import MeasureBinRow, format_group_key, validate_bins
from just_dna_format.derive import benign_from_clin_sig, pathogenic_from_clin_sig
from just_dna_format.findings import CodedError, CodedRefusal, CodedWarning, restate
from just_dna_format.keys import (
    KeyAllele,
    KeyCompared,
    KeyText,
    RowKey,
    key_allele,
    key_compared,
    key_int,
    key_of,
    key_rsid,
    key_text,
    key_variant,
    row_key,
)
from just_dna_format.layout import DERIVED_SUBDIR, VERIFICATION_JSON, sidecar_spellings
from just_dna_format.manifest import DiplotypeAmbiguities, DiplotypeAmbiguityGroup, DiplotypeCounts
from just_dna_format.pgx import (
    ALLOWED_SEP,
    AlleleFunctionRow,
    DiplotypeRow,
    HaplotypeOpenPositionRow,
    HaplotypeRow,
    is_hla_gene,
)
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.sources import SourceRow
from just_dna_format.spec import VALID_STATES, StudyRow, VariantRow, citation_key, cited_as
from just_dna_format.spelling import gene_key, module_taxon, source_taxa
from just_dna_format.vocab import (
    EFFECT_MEASURE_NULLS,
    RECOMMENDED_PHENOTYPE_CLASSES,
    VALID_CLIN_SIG,
    VALID_DIRECTIONS,
    match_vocab,
)
from pydantic import BaseModel

from just_dna_compiler.compiler.subjects import (
    MODULE_LOCUS_TABLES,
    VARIANTS_CSV,
    ModuleSubjects,
    _StudyIndex,
)
from just_dna_compiler.compiler.tables import (
    _DERIVED_FILES,
    _FACT_TABLES,
    _PROVENANCE_FILE,
    _TABLE_DUPE_KEYS,
    _TABLE_KIND_CSVS,
    AUTHORED_NON_KIND_TABLES,
    TABLE_KINDS,
    _fact_rows,
    _key_fields,
    _model_rows,
    _RowKey,
    _Tables,
    key_is_canonical,
    same_row,
)
from just_dna_compiler.resolution import _locus_label

#: The reference star allele by CYP naming, exempt from the used-but-not-defined warning for every
#: gene. It carries none of a gene's variants, so an author usually lists no rows for it — but a module
#: *may* define it with reference-matching rows, and then the phase check sees it like any haplotype.
#: The exemption infers nothing: an undefined `*1` is skipped by that check, not read as reference
#: (S118). A gene whose reference allele has another name (NAT2 `*4`) defines it instead.
_REFERENCE_HAPLOTYPE = "*1"


def _cross_validate_haplotype_definitions(
    haplotypes: Sequence[HaplotypeRow],
    allele_functions: Sequence[AlleleFunctionRow],
    diplotypes: Sequence[DiplotypeRow],
) -> list[str]:
    """Warn when a star allele is *used* but never *defined*. Returns warnings.

    Validate-by-redundancy across the PGx tables: `allele_function.csv` says what an allele does and
    `diplotypes.csv` pairs it, while `haplotypes.csv` says which variants make it. An allele named by
    the first two and absent from the third cannot be called from a VCF at all, so every row about it
    is dead weight — a consumer's star-allele caller will never emit it.

    Only checked when `haplotypes.csv` is **present**: a module may legitimately carry a diplotype
    table alone and lean on the caller's own definitions, and punishing that would be the
    orphan-sidecar mistake (don't fault an author for a file they deliberately did not write).

    Found by drafting CYP2C19 from CPIC: `*36`, `*37` and `*42` were used across 666 diplotype rows,
    two of them declared `no_function`, and nothing defined any of them.

    **An allele is `(gene, name)`, never the bare name (RM351).** Keyed on the name, CYP2C19's `*2`
    defined CYP2C9's. Genes compare through `spelling.gene_key`, so a symbol spelled in another case in one
    table is not a second gene. A `haplotypes.csv` row naming no gene is the unknown arm: it defines its
    name for every gene, since nothing says which gene it is not, so a gene-less module is reported
    for the same alleles as before. **A typed gene is exempt**: an HLA gene (`is_hla_gene`) that
    `haplotypes.csv` defines nothing for, since its alleles are called by name and "can never match"
    would be false. An HLA gene the module *does* define by variants is checked like any other. The
    exempted genes are named on the warning a real gap raises; when the only undefined alleles are
    exempt, nothing fires.
    """
    if not haplotypes:
        return []
    defined = {(gene_key(row.gene), row.haplotype_name) for row in haplotypes if row.gene is not None}
    defined_genes = {gene for gene, _ in defined}
    defined_for_any_gene = {row.haplotype_name for row in haplotypes if row.gene is None}
    # The first spelling of each gene, in row order, is the one the message prints.
    spelled: dict[str, str] = {}
    used: set[tuple[str, str]] = set()
    for gene, alleles in (
        *((row.gene, (row.allele,)) for row in allele_functions),
        *((row.gene, (row.haplotype_a, row.haplotype_b)) for row in diplotypes),
    ):
        key = gene_key(gene)
        spelled.setdefault(key, gene)
        used.update((key, allele) for allele in alleles)
    missing = sorted(
        (gene, allele)
        for gene, allele in used
        if allele != _REFERENCE_HAPLOTYPE
        and allele not in defined_for_any_gene
        and (gene, allele) not in defined
    )

    def _typed(gene: str) -> bool:
        return is_hla_gene(spelled[gene]) and gene not in defined_genes

    undefined: dict[str, list[str]] = {}
    for gene, allele in missing:
        if not _typed(gene):
            undefined.setdefault(spelled[gene], []).append(allele)
    if not undefined:
        return []
    exempt = sorted({spelled[gene] for gene, _ in missing if _typed(gene)})
    names = sorted({allele for alleles in undefined.values() for allele in alleles})
    by_gene = "; ".join(f"{gene} {', '.join(alleles)}" for gene, alleles in undefined.items())
    message = (
        f"Star allele(s) used but not defined in haplotypes.csv: {names}. A consumer's caller "
        f"cannot emit an allele nothing defines, so rows about it can never match. By gene: {by_gene}."
    )
    if exempt:
        message += (
            f" Not checked for {', '.join(exempt)}: an HLA allele is typed by its name and defined by "
            f"no variant, so a missing haplotypes.csv row is expected there."
        )
    return [CodedWarning("star_allele_undefined", message)]


#: A haplotype as the open-position accessor keys it: its gene through `keys.key_compared` (`None` when the
#: row states none, the unknown arm, which applies to every gene as on `haplotypes.csv`) and its name
#: through `keys.key_text`.
type HaplotypeKey = tuple[KeyCompared | None, KeyText]

#: The table RM669's open positions are authored in.
_OPEN_POSITIONS_CSV: str = "haplotype_open_positions.csv"


def site_keys(row: HaplotypeRow | HaplotypeOpenPositionRow) -> tuple[RowKey, ...]:
    """Every key the row's position answers to: its rsID and its whole coordinate, each when stated (RM669).

    The rsID through `key_rsid` (`RS1` is `rs1`), the coordinate as the contig through
    `key_compared("chrom", …)` (`chr10` is `10`) with the 1-based `start`. Two rows name one position when
    they share any key, so an rsID-only row and a coordinate-only row at one place meet once the positional
    fill (or `resolution.csv`) has given either the other half. A pick of one key would not: CPIC gives two of
    CYP2D6 `*4`'s open positions no rsID, while a defining row at the same place carries one. A half
    coordinate (a `start` with no `chrom`, as drafts before 0.8 wrote) gives no coordinate key. Never the
    bases: a site is where a haplotype says something, and what it says is the row's other half.
    """
    keys: list[RowKey] = []
    if row.rsid is not None:
        keys.append(key_of(key_rsid(row.rsid)))
    if row.chrom is not None and row.start is not None:
        keys.append(key_of(key_compared("chrom", row.chrom), key_int(row.start)))
    return tuple(keys)


def _one_base_event(row: HaplotypeRow) -> bool:
    """Whether a defining row is a single-base event, the only kind an open position can contradict.

    An open position is one base of a choice at one place. A deletion or insertion anchored at the same
    position, or a symbolic allele there, is another event, as its own `variant_key` (`chrom:start:ref`)
    says: a haplotype may carry the indel and still leave the base at that position open. An unstated
    `ref` is unknown and does not make the row another event (`@absent-is-not-different`).
    """
    return len(row.allele) == 1 and (row.ref is None or len(row.ref) == 1)


def open_position_conflict(
    opened: HaplotypeOpenPositionRow, defining: Iterable[HaplotypeRow]
) -> HaplotypeRow | None:
    """The first defining row that states one base where `opened` leaves the position open, or `None` (RM669).

    The same haplotype (its name through `keys.key_text`, and genes that do not differ when both are stated,
    `tables.same_row`), the same position (a shared `site_keys` key), and a single-base event
    (`_one_base_event`). One rule for the compiler's refusal and the CPIC drafter's withholding, so a draft
    never appends a row the compile then refuses.
    """
    sites = set(site_keys(opened))
    name = key_text(opened.haplotype_name)
    candidates = [
        row
        for row in defining
        if key_text(row.haplotype_name) == name and sites & set(site_keys(row)) and _one_base_event(row)
    ]
    return same_row(opened, candidates)


def _haplotype_key(row: HaplotypeRow | HaplotypeOpenPositionRow) -> HaplotypeKey:
    return (None if row.gene is None else key_compared("gene", row.gene), key_text(row.haplotype_name))


@dataclass(frozen=True)
class OpenSite:
    """One position a haplotype leaves open, as `open_positions` returns it (RM669).

    `keys` is the position's `site_keys` (its rsID and its contig with `start`, each when stated) and
    `allowed` the bases that fit, each a `keys.key_allele`. `ref` is the row's reference base (authored or
    filled), `None` when unknown: a reader comparing bases needs it to read an allowed base equal to the
    reference as what an unmentioned site carries, and it is never part of `keys`. One `OpenSite` per
    authored row, so a list of them counts positions, never keys.
    """

    keys: tuple[RowKey, ...]
    allowed: frozenset[KeyAllele]
    ref: KeyAllele | None = None

    def names(self, row: HaplotypeRow | HaplotypeOpenPositionRow) -> bool:
        """Whether `row` names this position: it shares any of `keys` (`site_keys(row)`)."""
        return not set(self.keys).isdisjoint(site_keys(row))


def open_positions(rows: Sequence[HaplotypeOpenPositionRow]) -> dict[HaplotypeKey, list[OpenSite]]:
    """Each haplotype's open positions: `(gene, name)` → one `OpenSite` per position (RM669).

    **The one public accessor for `haplotype_open_positions.csv`'s loaded rows.** A reader comparing
    haplotype definitions (RM266's phase-confusable pairs) iterates a haplotype's list to count or bucket its
    open positions, and asks `OpenSite.names(defining_row)` to find the one a defining row names, which
    matches whichever half (rsID or coordinate) the two rows share. A site found here is no constraint beyond
    `allowed`: any base in it, or no call, fits. The name is keyed through `keys.key_text` (case and spacing
    folded), the gene through `keys.key_compared`. A row stating no gene sits under `(None, name)` and applies
    to that name in every gene, the reading `_defined_for` gives a gene-less `haplotypes.csv` row; laying it
    over a gene's own list is the caller's step. Rows in authored order, so each list's order is
    deterministic.
    """
    by_haplotype: dict[HaplotypeKey, list[OpenSite]] = {}
    for row in rows:
        bases = frozenset(key_allele("allowed", base) for base in row.allowed.split(ALLOWED_SEP))
        ref = None if row.ref is None else key_allele("ref", row.ref)
        by_haplotype.setdefault(_haplotype_key(row), []).append(OpenSite(site_keys(row), bases, ref))
    return by_haplotype


def _open_sites_after_fill(
    tables: Mapping[str, Sequence[BaseModel]], refused: Mapping[str, set[int]]
) -> dict[HaplotypeKey, list[OpenSite]]:
    """`open_positions` over `haplotype_open_positions.csv`'s surviving rows, refused ones left out (RM266).

    The one input both RM266 call sites hand `_diplotype_ambiguities`: the pre-flight's (`validate`) and
    the compile's (`pipeline`). Called after the positional fill, which sets the rows' missing site half in
    place, so an rsID-only row and a coordinate-only one meet the defining rows at one place. A row some
    check refused (a duplicate key, a withdrawn rsID) is not a position the module states.
    """
    skipped = refused.get(_OPEN_POSITIONS_CSV, set())
    rows = [row for index, row in enumerate(tables.get(_OPEN_POSITIONS_CSV, ())) if index not in skipped]
    return open_positions(_model_rows(rows, HaplotypeOpenPositionRow))


def _open_place_label(row: HaplotypeOpenPositionRow) -> str:
    """`CYP2C19 *2 at 10:94842866 rs3758581`: the haplotype and the place as the row states it."""
    label = f"{row.gene + ' ' if row.gene else ''}{row.haplotype_name}"
    place = f"{row.chrom}:{row.start}" if row.chrom is not None and row.start is not None else ""
    return f"{label} at {' '.join(p for p in (place, row.rsid or '') if p)}"


def _open_rows_naming_one_place(open_rows: Sequence[HaplotypeOpenPositionRow]) -> list[str]:
    """Two open rows of one haplotype at one place under two stamped keys, refused as a duplicate.

    The table's own key, `(haplotype_name, variant_key)`, is stamped at load from what the author wrote,
    so an rsID-only row and a coordinate-only row at one place (or a coordinate with and without `ref`)
    carry two keys and pass `_validate_table_kind`. After the fill they share a `site_keys` key, and two
    `allowed` sets for one position are two answers to one question: a reader keeps whichever comes
    last, so row order would decide RM266's `open` groups. Pairs sharing a stamped key are left to the
    table-kind check, so no pair is reported twice. One haplotype is `tables.same_row`'s rule.
    """
    by_name: dict[KeyText, list[HaplotypeOpenPositionRow]] = defaultdict(list)
    twice: list[str] = []
    for row in open_rows:
        name = key_text(row.haplotype_name)
        sites = set(site_keys(row))
        stamped = None if row.variant_key is None else key_variant(row.variant_key)
        earlier = [
            other
            for other in by_name[name]
            if sites & set(site_keys(other))
            and (None if other.variant_key is None else key_variant(other.variant_key)) != stamped
        ]
        if same_row(row, earlier) is not None:
            twice.append(_open_place_label(row))
        by_name[name].append(row)
    if not twice:
        return []
    return [
        CodedError(
            "duplicate_row_key",
            f"haplotype_open_positions.csv: {len(twice)} row(s) name a position another row already opens "
            f"for the same haplotype, by its rsID on one row and its coordinate on the other (or a "
            f"coordinate with and without ref), so the table gives two answers to one question; keep one "
            f"row per position: {_examples(twice)}",
        )
    ]


def _cross_validate_open_positions(
    haplotypes: Sequence[HaplotypeRow], open_rows: Sequence[HaplotypeOpenPositionRow]
) -> tuple[list[str], list[str]]:
    """`(errors, warnings)` for `haplotype_open_positions.csv` against `haplotypes.csv` (RM669).

    **Refused:** one position opened twice for one haplotype under two spellings of the place
    (`_open_rows_naming_one_place`, `duplicate_row_key`), whether or not `haplotypes.csv` has rows.
    And a position both defining and open for one haplotype. The two rows contradict each other
    (one base is required, any of several fits), and no order between them says which a matcher keeps.
    One haplotype is the same name under genes that do not differ when both are stated
    (`tables.same_row`'s rule, `@absent-is-not-different`), one position is a shared rsID or a shared
    coordinate (`site_keys`), and only a single-base defining event conflicts (`open_position_conflict`).
    Asked after the positional fill, so an rsID-only row and a coordinate-only row at one place meet.

    **Warned:** a haplotype given open positions that `haplotypes.csv` does not define, under the code
    that case already has (`star_allele_undefined`): a caller cannot emit a haplotype nothing defines, so
    its open positions can never apply. Only when `haplotypes.csv` has rows, for the reason the existing
    check gives: a module may lean on its caller's own definitions, and a file the author deliberately did
    not write is not a fault.
    """
    if not open_rows:
        return [], []
    errors = _open_rows_naming_one_place(open_rows)
    if not haplotypes:
        return errors, []
    defining: dict[KeyText, list[HaplotypeRow]] = defaultdict(list)
    defined: set[HaplotypeKey] = set()
    defined_for_any_gene: set[KeyText] = set()
    for row in haplotypes:
        name = key_text(row.haplotype_name)
        if row.gene is None:
            defined_for_any_gene.add(name)
        else:
            defined.add(_haplotype_key(row))
        defining[name].append(row)

    both: list[str] = []
    # Grouped by the gene's key and named in its first spelling, row order, as the existing warning is.
    undefined: dict[str, list[str]] = {}
    spelled: dict[str, str] = {}
    for opened in open_rows:
        name = key_text(opened.haplotype_name)
        if open_position_conflict(opened, defining.get(name, ())) is not None:
            both.append(_open_place_label(opened))
        if name in defined_for_any_gene:
            continue
        if opened.gene is None:
            if not any(known == name for _, known in defined):
                undefined.setdefault("", []).append(opened.haplotype_name)
        elif _haplotype_key(opened) not in defined:
            gene = gene_key(opened.gene)
            spelled.setdefault(gene, opened.gene)
            undefined.setdefault(gene, []).append(opened.haplotype_name)

    if both:
        errors.append(
            CodedError(
                "haplotype_position_defining_and_open",
                f"haplotype_open_positions.csv: {len(both)} position(s) both defining and open for one "
                f"haplotype. A haplotypes.csv row requires one base there and this table lets any of several "
                f"fit, so a matcher cannot follow both; keep the row that states what the source says: "
                f"{_examples(both)}",
            )
        )
    warnings: list[str] = []
    if undefined:
        named = {gene: list(dict.fromkeys(names)) for gene, names in undefined.items()}
        groups = [f"{spelled[gene] + ' ' if gene else ''}{', '.join(names)}" for gene, names in named.items()]
        warnings.append(
            CodedWarning(
                "star_allele_undefined",
                f"haplotype_open_positions.csv: {sum(map(len, named.values()))} haplotype(s) given open "
                f"positions are not defined in haplotypes.csv. A consumer's caller cannot emit a haplotype "
                f"nothing defines, so its open positions can never apply. By gene: {_examples(groups)}",
            )
        )
    return errors, warnings


#: An allele a haplotype does not mention — or mentions as its own reference base. The letter never
#: has to be known: "unmentioned" means the same thing for every haplotype at a given variant, so two
#: haplotype sets can be compared without a reference sequence anywhere in the compiler (P2).
_IMPLIED_REFERENCE = "\0ref"


def _defined_for(
    by_haplotype: dict[tuple[str | None, str], dict[str, str]], gene: str, name: str
) -> dict[str, str] | None:
    """`name`'s defining variants for `gene`, or `None` when nothing defines it there (RM351).

    The gene's own rows, laid over any row naming no gene: an unstated gene cannot be said to be some
    other gene, so a gene-less definition reaches every gene, exactly as the bare-name key did."""
    own, unstated = by_haplotype.get((gene, name)), by_haplotype.get((None, name))
    if own is None and unstated is None:
        return None
    return {**(unstated or {}), **(own or {})}


def _unphased_signature(
    pair: tuple[str, str], definitions: dict[str, dict[str, str]], variants: list[str]
) -> tuple[tuple[str, ...], ...]:
    """The genotype a consumer *observes* for a diplotype, with phase discarded.

    Per variant, the **sorted pair** of alleles the two haplotypes contribute — sorted because that
    is precisely what losing phase does: it tells you which two alleles are present and not which
    chromosome each sits on.
    """
    return tuple(
        tuple(
            sorted(
                (
                    definitions.get(pair[0], {}).get(variant, _IMPLIED_REFERENCE),
                    definitions.get(pair[1], {}).get(variant, _IMPLIED_REFERENCE),
                )
            )
        )
        for variant in variants
    )


#: The most pairs one gene's `open` groups may list, each group's first pair included (RM266,
#: PROPOSAL_0_14_PT2 § 6 and § 8). Over it none is listed and the gene's `open_complete` is false: a
#: shortened list would read as a whole one.
OPEN_PAIR_LIMIT: int = 5000

#: The sentence an `open` group's warning carries (RM266). A warning's text is an API.
OPEN_POSITIONS_PHRASE: str = (
    "Phase may not settle it, since a base the definition leaves open can give either reading"
)


#: What the `phase` and `identical` warnings say of a group no shared context of which conflicts (RM750).
SILENT_PAIR_PHRASE: str = (
    "nothing conflicts: one pair states a trait, drug or context another leaves out, and the silent "
    "pair's call there is unknown"
)


@dataclass
class _GeneAmbiguities:
    """One gene's confusable diplotype pairs, each kind's groups whole (RM266)."""

    spelling: str
    #: Per signature group, the representative pairs the warning names, in the warning's own order.
    phase_examples: list[str] = field(default_factory=list)
    identical_examples: list[str] = field(default_factory=list)
    phase: list[list[tuple[str, str]]] = field(default_factory=list)
    identical: list[list[tuple[str, str]]] = field(default_factory=list)
    #: How many of the groups above hold no conflict, only a pair silent on a context another states (RM750).
    phase_silent: int = 0
    identical_silent: int = 0
    #: The first pair names a haplotype with open positions; each pair after it fits that pair.
    open: list[list[tuple[str, str]]] = field(default_factory=list)
    #: None when no haplotype the gene's diplotypes name has an open position.
    open_complete: bool | None = None
    #: The pair limit the open groups were held to (`OPEN_PAIR_LIMIT` unless a caller set another).
    open_limit: int = OPEN_PAIR_LIMIT
    #: Where the gene's first group of each kind fell among all genes', so the warnings keep the order
    #: they had before RM266 (first occurrence per kind).
    identical_rank: int | None = None
    phase_rank: int | None = None


def _allowed_bases(
    definition: dict[str, str],
    open_sites: dict[str, frozenset[str]],
    sites: Sequence[str],
    site_ref: dict[str, str],
) -> tuple[frozenset[str], ...]:
    """A haplotype's allowed bases at each site: its open set, else the single base it defines.

    One allele space for the open comparison: a base equal to the site's reference reads as the
    implied reference, which is what an unmentioned site carries. Bases compare uppercased. A site
    both defined and open (which RM669 refuses) allows the defined base too, so the definition is
    never dropped.
    """
    allowed: list[frozenset[str]] = []
    for site in sites:
        allele = definition.get(site, _IMPLIED_REFERENCE)
        if allele != _IMPLIED_REFERENCE:
            allele = allele.upper()
            if site_ref.get(site) == allele:
                allele = _IMPLIED_REFERENCE
        if site in open_sites:
            allowed.append(open_sites[site] | {allele} if site in definition else open_sites[site])
        else:
            allowed.append(frozenset({allele}))
    return tuple(allowed)


def _pairs_fit(
    first: tuple[tuple[frozenset[str], frozenset[str]], ...],
    second: tuple[tuple[frozenset[str], frozenset[str]], ...],
) -> bool:
    """Whether some choice of allowed bases gives both pairs the same two alleles at every site.

    Choices at different sites are independent, so it is decided site by site, and at each site the
    two homologs may meet either way round.
    """
    return all((a & c and b & d) or (a & d and b & c) for (a, b), (c, d) in zip(first, second, strict=True))


_DIPLOTYPE_CONTEXT = tuple(
    name for name in DiplotypeRow._KEY_FIELDS if name not in ("gene", *DiplotypeRow.HAPLOTYPE_NAME_COLUMNS)
)


def _rows_disagree(rows: Sequence[DiplotypeRow], *, shared_contexts_only: bool) -> bool:
    """Whether the pairs disagree or a missing context requires withholding a call.

    Compare pairs within the rest of the row key (trait, drug, clinical context). One pair's rows
    for two drugs differ by design, and comparing them would list every pair a draft carries.
    For phase and identical groups, every context must cover the same pairs: a silent pair's
    claim is unknown there. Open groups compare only the contexts both pairs carry.
    """
    claims: dict[RowKey, dict[RowKey, set[RowKey]]] = defaultdict(lambda: defaultdict(set))
    for row in rows:
        context = row_key(row, _DIPLOTYPE_CONTEXT)
        pair = row_key(row, DiplotypeRow.HAPLOTYPE_NAME_COLUMNS)
        # CPIC includes the pair's own name in the conclusion. Keep the phenotype slot even on
        # fallback so a free-text conclusion cannot pass for a stated phenotype (RM708).
        fields: tuple[str, ...] = (
            "phenotype",
            "direction",
            "clin_sig",
            "response",
            "recommendation_strength",
        )
        if row.phenotype is None:
            fields = (*fields, "conclusion")
        claims[context][pair].add(row_key(row, fields))
    for by_pair in claims.values():
        values = iter(by_pair.values())
        first = next(values)
        if any(other != first for other in values):
            return True
    if not shared_contexts_only and claims:
        contexts = iter(claims.values())
        pairs = next(contexts).keys()
        return any(by_pair.keys() != pairs for by_pair in contexts)
    return False


def _pairs_disagree(first: Sequence[DiplotypeRow], second: Sequence[DiplotypeRow]) -> bool:
    """Whether two pairs state different claims for some context both carry (RM266's `open` kind)."""
    return _rows_disagree([*first, *second], shared_contexts_only=True)


def _sorted_pair_groups(groups: list[list[tuple[str, str]]]) -> list[list[tuple[str, str]]]:
    return sorted(groups, key=lambda pairs: tuple(pairs))


def _multiple_base_sites(
    rows: Sequence[HaplotypeRow], *, warnings: list[str] | None
) -> tuple[dict[RowKey, str], dict[HaplotypeKey, dict[str, OpenSite]]]:
    """Read alternative defining bases like open positions, without rewriting either table (RM716).

    Join both spellings of a site before grouping, so a row carrying both keys can come last.
    Only the affected sites need aliases in the phase computation. An indel anchored at the
    same coordinate is a different event, and an ambiguity letter never supplies a base.
    """
    aliases: dict[RowKey, RowKey] = {}
    candidates: list[tuple[HaplotypeRow, tuple[RowKey, ...]]] = []
    for row in rows:
        if not _one_base_event(row) or key_allele("allele", row.allele) not in NUCLEOTIDES:
            continue
        keys = site_keys(row)
        if len(keys) == 2:
            rsid, coordinate = keys
            aliases[coordinate] = min(rsid, aliases.get(coordinate, rsid), key=str)
        candidates.append((row, keys))

    grouped: dict[tuple[KeyText, RowKey], dict[KeyCompared | None, set[KeyAllele]]] = {}
    spelling: dict[HaplotypeKey, str] = {}
    for row, keys in candidates:
        place = aliases.get(keys[-1], keys[0])
        gene, name = _haplotype_key(row)
        label = f"{row.gene} {row.haplotype_name}" if row.gene else row.haplotype_name
        spelling.setdefault((gene, name), label)
        bases = grouped.setdefault((name, place), {}).setdefault(gene, set())
        bases.add(key_allele("allele", row.allele))

    places: dict[RowKey, str] = {}
    opened: dict[HaplotypeKey, dict[str, OpenSite]] = {}
    examples: list[str] = []
    for (name, place), by_gene in grouped.items():
        # A gene-less row applies to each gene, but cannot join two different stated genes.
        unstated = by_gene.get(None, set())
        for gene, own in by_gene.items():
            allowed = frozenset(own | unstated)
            if len(allowed) < 2 or (gene is not None and allowed == unstated):
                continue
            position = ":".join(map(str, place))
            places[place] = position
            opened.setdefault((gene, name), {})[position] = OpenSite((place,), allowed)
            examples.append(f"{spelling[gene, name]} at {position} ({ALLOWED_SEP.join(sorted(allowed))})")
    for coordinate, rsid in aliases.items():
        if rsid in places:
            places[coordinate] = places[rsid]
    if examples and warnings is not None:
        warning = CodedWarning(
            "haplotype_multiple_bases",
            "haplotypes.csv: multiple bases at one position for the same haplotype. "
            f"Found {len(examples)} haplotype position(s), {_examples(sorted(examples))}. "
            "The ambiguity check allows all these bases. Please "
            "move them to haplotype_open_positions.csv once your consumers read that table.",
        )
        if warning not in warnings:
            warnings.append(warning)
    return places, opened


def _diplotype_ambiguities(
    haplotypes: Sequence[HaplotypeRow],
    diplotypes: Sequence[DiplotypeRow],
    *,
    open_sites: Mapping[HaplotypeKey, Sequence[OpenSite]] | None = None,
    open_limit: int = OPEN_PAIR_LIMIT,
    warnings: list[str] | None = None,
) -> dict[str, _GeneAmbiguities] | None:
    """Per gene key, the diplotype pairs an unphased genotype cannot tell apart (RM266).

    The one computation behind the `diplotype_phase_ambiguous` and `diplotype_definitions_identical`
    warnings and `manifest.compilation.diplotype_ambiguities`, so their counts cannot drift apart.
    `None` without diplotypes. A gene appears when it has a group or an open haplotype. `open_sites` is
    RM669's `open_positions` (both callers build it with `_open_sites_after_fill`); an open site is placed
    on a haplotype row's site when the two share any `site_keys` key, the rule `OpenSite.names` states.
    Report repeated bases through `warnings` even without a diplotype table.
    """
    places, implicit = _multiple_base_sites(haplotypes, warnings=warnings)
    if not diplotypes:
        return None
    if not haplotypes:
        return {}

    # Keyed on `(gene, name)` (RM351): keyed on the name alone, a second gene's `*2` merged its
    # defining variants into the first's, and a real finding about the first went silent. A row
    # naming no gene is the unknown arm and sits under `None`, read for every gene (`_defined_for`).
    by_haplotype: dict[tuple[str | None, str], dict[str, str]] = {}
    variants: list[str] = []
    seen_variants: set[str] = set()
    site_ref: dict[str, str] = {}
    # Every site key a haplotype row answers to, onto the site the phase check keys it under.
    by_site_key = places.copy()
    for row in haplotypes:
        # Position-level, and *without* `alts`: a haplotype names one allele at a locus, so the key
        # must be the place. Passing `alts` would mint a per-allele VRS id and put each haplotype's
        # own allele in a different bucket, which is the mixing-up `derive_variant_key` warns about.
        variant = derive_variant_key(row.rsid, row.chrom, row.start, row.ref)
        keys = site_keys(row)
        if _one_base_event(row):
            variant = next((places[k] for k in keys if k in places), variant)
        if variant not in seen_variants:
            seen_variants.add(variant)
            variants.append(variant)
        if row.ref is not None:
            site_ref.setdefault(variant, row.ref.upper())
        for site_key in keys:
            by_site_key.setdefault(site_key, variant)
        hap_key = _haplotype_key(row)
        fixed = by_haplotype.setdefault(hap_key, {})
        # Keep the definition even if its only site is open. None of the alternatives is fixed.
        if _one_base_event(row) and variant in implicit.get(hap_key, {}):
            continue
        fixed[variant] = _IMPLIED_REFERENCE if row.ref is not None and row.allele == row.ref else row.allele

    # RM669's open positions, on the haplotype rows' own sites: an open site sharing any site key with a
    # haplotype row is that row's site. One no haplotype row names is a site of its own, where every
    # other haplotype carries the reference, and its keys are registered so a later open row sharing
    # any of them lands on the same site.
    by_open: dict[HaplotypeKey, dict[str, frozenset[str]]] = {}
    combined = {key: list(sites.values()) for key, sites in implicit.items()}
    for hap_key, explicit in (open_sites or {}).items():
        combined.setdefault(hap_key, []).extend(explicit)
    for haplotype, sites in combined.items():
        for site in sites:
            if not site.keys:
                continue
            named = next((by_site_key[k] for k in site.keys if k in by_site_key), None)
            place = named if named is not None else "open:" + ":".join(str(part) for part in site.keys[0])
            for site_key in site.keys:
                by_site_key.setdefault(site_key, place)
            reference = site.ref if site.ref is not None else site_ref.get(place)
            if reference is not None:
                site_ref.setdefault(place, reference)
            # The reference base reads as the implied reference. With no reference base known anywhere,
            # an unmentioned haplotype may carry any of these bases, so the open set cannot rule it out.
            allowed = (
                frozenset(_IMPLIED_REFERENCE if base == reference else base for base in site.allowed)
                if reference is not None
                else site.allowed | {_IMPLIED_REFERENCE}
            )
            by_open.setdefault(haplotype, {})[place] = allowed
    open_only = sorted({site for sites in by_open.values() for site in sites} - seen_variants)

    def open_for(gene: str, name: str) -> dict[str, frozenset[str]]:
        # RM669 keys a haplotype by `key_text(name)` and its gene through `key_compared`; a gene-less
        # open row reaches that name in every gene, under the gene's own, as `_defined_for` lays definitions.
        named = key_text(name)
        return {**by_open.get((None, named), {}), **by_open.get((key_compared("gene", gene), named), {})}

    # A diplotype naming a haplotype `haplotypes.csv` never defines has no signature to compute —
    # every one of its variants would read as reference, which is a claim rather than a computation.
    # That case already has its own warning; here it is simply skipped.
    # Resolved once per (gene, name), not once per diplotype row: a CPIC draft has thousands of rows
    # over a few hundred names.
    definitions: dict[tuple[str, str], dict[str, str] | None] = {}
    by_signature: dict[tuple[str, tuple[tuple[str, ...], ...]], list[DiplotypeRow]] = {}
    # A pair naming a haplotype with open positions leaves the equality groups: an open position is
    # not one definition. Every defined pair is kept per gene for the open comparison.
    pair_rows: dict[str, dict[tuple[str, str], list[DiplotypeRow]]] = defaultdict(dict)
    opened: dict[tuple[str, str], bool] = {}
    # Grouped by the gene's key, so two spellings of one gene are one gene (RM363), and named in its
    # first spelling, row order, so the message reads as the module writes it.
    spelled: dict[str, str] = {}
    for diplotype in diplotypes:
        pair = (diplotype.haplotype_a, diplotype.haplotype_b)
        gene = gene_key(diplotype.gene)
        spelled.setdefault(gene, diplotype.gene)
        for name in pair:
            if (gene, name) not in definitions:
                definitions[(gene, name)] = _defined_for(by_haplotype, gene, key_text(name))
                opened[(gene, name)] = bool(open_for(gene, name))
        resolved = {
            name: definition for name in pair if (definition := definitions[(gene, name)]) is not None
        }
        if any(name not in resolved for name in pair):
            continue
        pair_rows[gene].setdefault(pair, []).append(diplotype)
        if any(opened[(gene, name)] for name in pair):
            continue
        by_signature.setdefault((gene, _unphased_signature(pair, resolved, variants)), []).append(diplotype)

    found: dict[str, _GeneAmbiguities] = {}

    def entry(gene: str) -> _GeneAmbiguities:
        return found.setdefault(gene, _GeneAmbiguities(spelled[gene]))

    for (gene, _signature), rows in by_signature.items():
        # **Distinct haplotype PAIRS, not distinct rows** — the bug the first draft shipped, caught by
        # compiling the real CYP2C19 example. One pair legitimately carries many rows: the dedup key
        # is (gene, a, b, trait_efo_id, drug, clinical_context), so `*10/*10` has a row per drug and
        # per clinical context, all with the same signature by construction and different conclusions
        # by design. Flagging those reported 595 phase ambiguities in a module that has none, and the
        # message named the same pair twice, which is what gave it away.
        pairs = sorted({(row.haplotype_a, row.haplotype_b) for row in rows})
        if len(pairs) < 2:
            continue
        # Two *different* pairs that state the same thing in all the same contexts are harmless —
        # a consumer reporting either is right. A missing context rules out that assurance.
        if not _rows_disagree(rows, shared_contexts_only=False):
            continue

        # **Phase does not always resolve it, and saying so was overclaiming.** Caught by compiling a
        # real 16,290-row CYP2D6 draft: `*10/*8`, `*100/*8`, `*101/*8` and `*147/*8` collide because
        # `*10`, `*100`, `*101` and `*147` carry *identical defining-variant sets* (rs1058164 G,
        # rs1065852 A, rs1135840 G — CPIC's core definitions do not separate these suballeles). Those
        # pairs are indistinguishable **at all**, phased or not, so telling an author "a phased
        # consumer resolves it" would send them to buy phasing that cannot help. Grouping the pairs by
        # their *phase-preserving* signature separates the two cases exactly: same multiset of
        # haplotype definitions → nothing distinguishes them; different → phase does.
        by_definition: dict[tuple[tuple[tuple[str, str], ...], ...], list[tuple[str, str]]] = {}
        for pair in pairs:
            parts = []
            for name in pair:
                definition = definitions[(gene, name)]
                # only fully defined pairs entered by_signature
                if definition is None:
                    raise ValueError(f"missing haplotype definition for {gene} {name}")
                parts.append(tuple(sorted(definition.items())))
            key = tuple(sorted(parts))
            by_definition.setdefault(key, []).append(pair)

        for identical in by_definition.values():
            # A third pair may disagree only by phase. The identical subset must disagree on its own.
            identical_rows = [row for pair in identical for row in pair_rows[gene][pair]]
            if len(identical) > 1 and _rows_disagree(identical_rows, shared_contexts_only=False):
                if entry(gene).identical_rank is None:
                    entry(gene).identical_rank = sum(g.identical_rank is not None for g in found.values())
                entry(gene).identical.append(identical)
                entry(gene).identical_silent += not _rows_disagree(identical_rows, shared_contexts_only=True)
                entry(gene).identical_examples.append(", ".join(f"{a}/{b}" for a, b in identical))
        distinct = [same[0] for same in by_definition.values()]
        if len(distinct) > 1:
            # The data lists the whole group, the pairs sharing a definition included (RM266); the
            # warning keeps one example per definition.
            if entry(gene).phase_rank is None:
                entry(gene).phase_rank = sum(g.phase_rank is not None for g in found.values())
            entry(gene).phase.append(pairs)
            entry(gene).phase_silent += not _rows_disagree(rows, shared_contexts_only=True)
            entry(gene).phase_examples.append(", ".join(f"{a}/{b}" for a, b in sorted(distinct)))

    for gene in sorted(pair_rows):
        rows_by_pair = pair_rows[gene]
        open_pairs = sorted(pair for pair in rows_by_pair if any(opened[(gene, name)] for name in pair))
        if not open_pairs:
            continue
        found_gene = entry(gene)
        groups = _open_groups(
            gene,
            rows_by_pair,
            open_pairs,
            definitions,
            open_for,
            sites=[*variants, *open_only],
            site_ref=site_ref,
            limit=open_limit,
        )
        found_gene.open_complete = groups is not None
        found_gene.open_limit = open_limit
        found_gene.open = groups or []
    return found


def _open_groups(
    gene: str,
    rows_by_pair: dict[tuple[str, str], list[DiplotypeRow]],
    open_pairs: list[tuple[str, str]],
    definitions: dict[tuple[str, str], dict[str, str] | None],
    open_for: Callable[[str, str], dict[str, frozenset[str]]],
    *,
    sites: list[str],
    site_ref: dict[str, str],
    limit: int,
) -> list[list[tuple[str, str]]] | None:
    """Each open pair with the pairs that fit it, or `None` over `limit` listed pairs (RM266).

    Never by listing every choice of bases: CYP2D6 `*4` alone has 20 open positions. Pairs are bucketed
    by their unphased genotype at the sites no haplotype of the pair set leaves open, where fitting
    means equality, and compared site by site only inside a bucket. A link between two open pairs is
    listed once, under the first in sorted order.
    """
    names = sorted({name for pair in rows_by_pair for name in pair})
    open_sets = {name: open_for(gene, name) for name in names}
    open_set = {site for sites_open in open_sets.values() for site in sites_open}
    inside = [site for site in sites if site in open_set]
    outside = [site for site in sites if site not in open_set]

    # Both halves in one allele space, so a pair equal at an outside site always shares a bucket.
    allowed: dict[str, tuple[frozenset[str], ...]] = {}
    fixed: dict[str, tuple[str, ...]] = {}
    for name in names:
        definition = definitions[(gene, name)]
        if definition is None:
            raise ValueError(f"missing haplotype definition for {gene} {name}")
        allowed[name] = _allowed_bases(definition, open_sets[name], inside, site_ref)
        fixed[name] = tuple(min(bases) for bases in _allowed_bases(definition, {}, outside, site_ref))

    buckets: dict[tuple[tuple[str, str], ...], list[tuple[str, str]]] = defaultdict(list)
    for pair in sorted(rows_by_pair):
        key = tuple((a, b) if a <= b else (b, a) for a, b in zip(fixed[pair[0]], fixed[pair[1]], strict=True))
        buckets[key].append(pair)
    bucket_of = {pair: key for key, members in buckets.items() for pair in members}
    is_open = set(open_pairs)

    groups: list[list[tuple[str, str]]] = []
    listed = 0
    for anchor in open_pairs:
        anchor_sites = tuple(zip(allowed[anchor[0]], allowed[anchor[1]], strict=True))
        fitting = [
            other
            for other in buckets[bucket_of[anchor]]
            if other != anchor
            and not (other in is_open and other < anchor)
            and _pairs_fit(anchor_sites, tuple(zip(allowed[other[0]], allowed[other[1]], strict=True)))
            and _pairs_disagree(rows_by_pair[anchor], rows_by_pair[other])
        ]
        if fitting:
            listed += 1 + len(fitting)
            if listed > limit:
                return None
            groups.append([anchor, *fitting])
    return groups


def _phase_ambiguity_warnings(found: dict[str, _GeneAmbiguities] | None) -> list[str]:
    """The warnings `_diplotype_ambiguities` publishes, one per gene per kind, counts equal to its groups."""
    # One warning per gene per class, with examples and a count — the aggregation rule CPIC taught and
    # this check had to relearn: the real CYP2D6 draft produces 378 identically-defined groups and 20
    # phase-ambiguous ones, and 398 lines bury every other finding a compile emits. Deterministic
    # order (first-occurrence per gene, P7), and the count is always stated so nothing is silently
    # capped.
    if not found:
        return []
    genes = list(found.values())
    warnings: list[str] = []
    for gene in sorted(
        (g for g in genes if g.identical_rank is not None), key=lambda g: g.identical_rank or 0
    ):
        groups = gene.identical_examples
        if groups:
            conflicting = len(groups) - gene.identical_silent
            verdict = (
                "A consumer's caller may still emit each name and the rows disagree, so at most one can be "
                "right: either the defining variants are incomplete or the rows describe one allele under "
                "several names."
            )
            if not conflicting:
                verdict = f"In these rows {SILENT_PAIR_PHRASE}. A consumer must withhold it."
            elif gene.identical_silent:
                verdict = (
                    f"In {conflicting} of them: {verdict[0].lower()}{verdict[1:]} In the other "
                    f"{gene.identical_silent}, {SILENT_PAIR_PHRASE}."
                )
            warnings.append(
                CodedWarning(
                    "diplotype_definitions_identical",
                    f"{gene.spelling}: {len(groups)} group(s) of diplotype rows name haplotypes this module "
                    f"defines identically, so nothing in it can tell them apart — phase does not help. "
                    f"{verdict} {_examples(groups)}",
                )
            )
    for gene in sorted((g for g in genes if g.phase_rank is not None), key=lambda g: g.phase_rank or 0):
        groups = gene.phase_examples
        if groups:
            conflicting = len(groups) - gene.phase_silent
            differs = "different conclusions"
            if not conflicting:
                differs = f"and {SILENT_PAIR_PHRASE}"
            elif gene.phase_silent:
                differs = (
                    f"different conclusions in {conflicting} of them; in the other {gene.phase_silent}, "
                    f"{SILENT_PAIR_PHRASE}"
                )
            warnings.append(
                CodedWarning(
                    "diplotype_phase_ambiguous",
                    f"{gene.spelling}: {len(groups)} group(s) of diplotype rows are indistinguishable without "
                    f"phase — same unphased genotype, {differs}. A consumer with unphased calls "
                    f"must withhold rather than pick one; a phased consumer resolves it where the sites "
                    f"share one phase set. {_examples(groups)}",
                )
            )
    for gene in (found[key] for key in sorted(found)):
        if gene.open_complete is False:
            warnings.append(
                CodedWarning(
                    "diplotype_phase_ambiguous",
                    f"{gene.spelling}: the groups of diplotype rows naming a haplotype with open positions "
                    f"would list more than {gene.open_limit} pairs, so none is listed and open_complete is "
                    f"false. {OPEN_POSITIONS_PHRASE}: a consumer with unphased calls must withhold on any "
                    f"pair naming such a haplotype.",
                )
            )
        elif gene.open:
            examples = [
                f"{a}/{b} fits " + ", ".join(f"{c}/{d}" for c, d in rest) for (a, b), *rest in gene.open
            ]
            warnings.append(
                CodedWarning(
                    "diplotype_phase_ambiguous",
                    f"{gene.spelling}: {len(gene.open)} group(s) of diplotype rows name a haplotype with open "
                    f"positions and fit another pair's genotype at every site, with different conclusions. "
                    f"{OPEN_POSITIONS_PHRASE}: a consumer with unphased calls must withhold rather than "
                    f"pick one. {_examples(examples)}",
                )
            )
    return warnings


def _diplotype_ambiguities_field(
    found: dict[str, _GeneAmbiguities] | None,
) -> dict[str, DiplotypeAmbiguities] | None:
    """`manifest.compilation.diplotype_ambiguities`, sorted by gene key, then kind, then pairs (RM266)."""
    if found is None:
        return None
    field_value: dict[str, DiplotypeAmbiguities] = {}
    for gene in sorted(found):
        entry = found[gene]
        groups = [
            DiplotypeAmbiguityGroup(kind=kind, pairs=pairs)
            for kind, kind_groups in sorted(
                {"phase": entry.phase, "identical": entry.identical, "open": entry.open}.items()
            )
            for pairs in _sorted_pair_groups(kind_groups)
        ]
        if groups or entry.open_complete is not None:
            field_value[gene] = DiplotypeAmbiguities(groups=groups, open_complete=entry.open_complete)
    return field_value


def _cross_validate_phase_ambiguity(
    haplotypes: Sequence[HaplotypeRow],
    diplotypes: Sequence[DiplotypeRow],
    *,
    open_sites: Mapping[HaplotypeKey, Sequence[OpenSite]] | None = None,
) -> list[str]:
    """Warn when two diplotype rows are indistinguishable without phase and disagree. Warnings only.

    **The narrow, real residue of RM28's cis/trans motivation.** Compound heterozygosity is the case
    that most justified a predicate language, and it turns out to need none: `haplotypes.csv` is a
    junction table so a haplotype is same-strand conjunction, and a *diplotype* is a statement about
    two homologs — so cis and trans are already two rows. `reference_examples/hfe_compound_het/`
    writes exactly that, with the bricks that shipped in 0.4.

    What no table can say is that the two rows **cannot be told apart from unphased data**. HFE
    `C282Y/H63D` (in trans, no wild-type protein on either chromosome, an at-risk genotype) and
    `C282Y-H63D` + `wt` (both variants on one chromosome, one intact copy, a carrier) present the
    identical unphased genotype — rs1800562 G/A and rs1799945 C/G — and carry opposite conclusions.
    A consumer with unphased calls that silently picks the first would manufacture a finding; picking
    the second would suppress one.

    It is a **check** rather than a column because it is derivable: the compiler already holds both
    tables and the computation is pure and offline, which is the validate-by-redundancy class this
    tier exists for. Adding a `requires_phase` column instead would make an author restate something
    the data already determines, and it would go stale the moment a haplotype is edited.

    **Closed-world, and deliberately so.** It compares the rows a module states, never the rows it
    omits. APOE is the standing illustration: ε2/ε4 and ε1/ε3 are the textbook unphased collision, and
    `reference_examples/apoe_epsilon/` carries no ε1, so nothing here fires. That is correct — the
    module makes no claim about ε1 — and the neighbouring "used but not defined" check is what covers
    an allele a caller might emit that the module never describes.

    A haplotype that does not mention a variant is treated as carrying the reference there, and an
    allele explicitly equal to the row's own `ref` normalizes to the same sentinel. Neither needs the
    reference *sequence*, only that "unmentioned" means one thing. On a sparse CPIC draft the check
    detects a collision between an explicit base and an omitted site wherever the site's reference
    base is known, whether authored or filled from `resolution.csv` (RM596). A site whose `ref` stays
    null can still hide a collision. RM593 names those sites.
    """
    warnings: list[str] = []
    found = _diplotype_ambiguities(haplotypes, diplotypes, open_sites=open_sites, warnings=warnings)
    return [*warnings, *_phase_ambiguity_warnings(found)]


@dataclass
class _HaplotypeSites:
    spelling: str
    names: set[str] = field(default_factory=set)
    listed: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    bare: set[str] = field(default_factory=set)
    gaps: dict[str, dict[str, str]] = field(default_factory=lambda: defaultdict(dict))


def _haplotype_sites(
    rows: Sequence[HaplotypeRow],
    *,
    genes: set[str] | None = None,
    ref_gaps: dict[int, str] | None = None,
    refused: frozenset[int] = frozenset(),
) -> Iterator[tuple[str, _HaplotypeSites]]:
    """Each stated gene's definitions, the sites they list and the sites with no ref (RM593, RM594).

    S221 counts places, so a back-filled rsID and a coordinate-only row at the same position
    list one site. Fall back to the rsID where the coordinate is incomplete. As in the phase
    check, an unstated gene's definitions apply to each stated gene. Refused rows are left out by
    their original index (RM636). RM594 also needs the bare sites when no fill ran and therefore
    no diagnosis is available.
    """
    by_gene: dict[str | None, list[int]] = defaultdict(list)
    for index, row in enumerate(rows):
        if index not in refused:
            by_gene[gene_key(row.gene) if row.gene is not None else None].append(index)

    if genes is None:
        genes = {g for g in by_gene if g is not None}
    for gene in sorted(genes):
        indices = by_gene[gene]
        sites = _HaplotypeSites((rows[indices[0]].gene or gene) if indices else gene)
        for index in indices + by_gene.get(None, []):
            row = rows[index]
            name = key_text(row.haplotype_name)
            sites.names.add(name)
            rsid = key_variant(row.rsid) if row.rsid is not None else ""
            placed = row.chrom is not None and row.start is not None
            site = authored_coordinate_key(row.chrom, row.start, None) if placed else rsid
            sites.listed[site].add(name)
            if row.ref is None:
                sites.bare.add(site)
                if ref_gaps is not None and index in ref_gaps:
                    label = f"{site} {rsid}" if placed and rsid else site
                    sites.gaps[ref_gaps[index]].setdefault(site, label)
        yield gene, sites


def _diplotype_pairs(
    haplotypes: Sequence[HaplotypeRow], diplotypes: Sequence[DiplotypeRow]
) -> dict[str, DiplotypeCounts] | None:
    """Count each unordered pair once across drugs, traits and contexts (RM594)."""
    if not diplotypes:
        return None
    pairs: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for row in diplotypes:
        a, b = sorted((key_text(row.haplotype_a), key_text(row.haplotype_b)))
        pairs[gene_key(row.gene)].add((a, b))

    counts = {}
    for gene, sites in _haplotype_sites(haplotypes, genes=set(pairs)):
        # S118 supplies bases only to defined haplotypes. Even *1 needs a definition.
        placeable = sites.names.copy()
        for site in sites.bare:
            placeable.intersection_update(sites.listed[site])
        counts[gene] = DiplotypeCounts(
            total=len(pairs[gene]),
            placeable=sum(a in placeable and b in placeable for a, b in pairs[gene]),
        )
    return counts


def _haplotype_reference_gaps(
    rows: list[HaplotypeRow],
    *,
    ref_gaps: dict[int, str] | None,
    refused: frozenset[int],
    empty_resolution: bool,
) -> list[str]:
    """Count distinct definitions relying on an implied ref after the fill or its skip (RM593, RM636).

    None means no fill ran (RM636), whereas an empty mapping means the fill ran and left no gaps.
    """
    skipped = ref_gaps is None
    if ref_gaps is None:
        reason = "resolution.csv was read and holds no rows" if empty_resolution else "no fill ran"
        ref_gaps = {i: reason for i, row in enumerate(rows) if row.ref is None}

    groups: dict[tuple[str | None, str], list[str]] = defaultdict(list)
    for _, definitions in _haplotype_sites(rows, ref_gaps=ref_gaps, refused=refused):
        spelling, names, listed = definitions.spelling, definitions.names, definitions.listed
        for reason, sites in sorted(definitions.gaps.items()):
            details = [
                f"{label} ({len(names) - len(listed[site])} of {len(names)})"
                for site, label in sorted(sites.items())
                if len(listed[site]) < len(names)
            ]
            if skipped:
                groups[None, reason].extend(f"{spelling}: {detail}" for detail in details)
            else:
                groups[spelling, reason].extend(details)

    warnings: list[str] = []
    for (gene_label, reason), details in groups.items():
        if details:
            prefix = f"{gene_label}: " if gene_label is not None else ""
            warnings.append(
                CodedWarning(
                    "haplotype_site_without_ref",
                    f"haplotypes.csv: {prefix}{len(details)} site(s) with null ref ({reason}) — "
                    f"haplotypes that omit each site lack a reference base in the artifact: {_examples(details)}",
                )
            )
    return warnings


def _examples(groups: list[str], limit: int = 3, *, separator: str = "; ") -> str:
    """`e.g. A, B, C (+N more)` — the shape `pgx_draft` already uses for a repeated finding."""
    shown = separator.join(groups[:limit])
    extra = len(groups) - limit
    return f"e.g. {shown}" + (f" (+{extra} more)" if extra > 0 else "")


# RM811. Follow the weight convention (protective positive). Keep the unsigned members
# explicit so the vocabulary walk catches an addition even if it would never fire a warning.
_SIGN_VOCABS = {"state": VALID_STATES, "direction": VALID_DIRECTIONS, "clin_sig": VALID_CLIN_SIG}
_EFFECT_SIGNS: dict[str, int | None] = {
    member: sign
    for member, sign in (("protective", 1), ("risk", -1), ("neutral", None))
    if member in VALID_STATES and member in VALID_DIRECTIONS
}
_SIGNS: dict[str, dict[str, int | None]] = {
    "state": {**_EFFECT_SIGNS, "significant": None, "alt": None, "ref": None},
    "direction": {**_EFFECT_SIGNS, "unknown": None, "contested": None},
    "clin_sig": {
        **{call: -1 for call in VALID_CLIN_SIG if pathogenic_from_clin_sig(call) is True},
        **{call: 1 for call in VALID_CLIN_SIG if benign_from_clin_sig(call) is True},
        "risk_factor": -1,
        "protective": 1,
        "uncertain_significance": None,
        "drug_response": None,
        "association": None,
        "affects": None,
        "conflicting": None,
        "not_provided": None,
        "other": None,
    },
}
_CLINICAL_FLAGS = ("pathogenic", "benign")
_SIGN_COLUMNS = frozenset((*_SIGN_VOCABS, *_CLINICAL_FLAGS))
_AUTHORED_MODELS: tuple[tuple[str, type[BaseModel]], ...] = (
    (VARIANTS_CSV, VariantRow),
    ("studies.csv", StudyRow),
    *((name, model) for name, _, model in TABLE_KINDS),
    *((table.csv, table.model) for table in AUTHORED_NON_KIND_TABLES),
)
_SIGN_TABLES = {
    csv_name: model
    for csv_name, model in _AUTHORED_MODELS
    if len(_SIGN_COLUMNS.intersection(model.model_fields)) >= 2
}


def _stated_sign(row: BaseModel, field: str) -> int | None:
    value = getattr(row, field, None)
    if field in _CLINICAL_FLAGS:
        # Denying one classification does not assert the other.
        return _SIGNS["clin_sig"][field] if value is True else None
    if not isinstance(value, str) or not value:
        return None
    member = match_vocab(value.casefold(), _SIGN_VOCABS[field])
    return _SIGNS[field][member] if member is not None else None


def _sign_example(row: BaseModel, index: int, fields: Sequence[str]) -> str:
    label = f"line {index}"
    if isinstance(row, VariantRow):
        label += f" ({row.variant_key} genotype {row.genotype})"
    elif hasattr(row, "_KEY_FIELDS"):
        label += "".join(
            f" {key}={getattr(row, key)}" for key in _key_fields(row) if getattr(row, key) is not None
        )
    return f"{label}: " + ", ".join(f"{name}={getattr(row, name)!r}" for name in fields)


def _check_row_signs(tables: _Tables, *, line_numbers: Mapping[str, Sequence[int]]) -> list[str]:
    """Compare the original authored rows once, regardless of locus expansion. Never infer a sign.

    One example per row and reason, even when the clinical call opposes several cells.
    The clinical question can involve two traits, so both findings stay advisory in strict mode.
    """
    warnings: list[str] = []
    for name in sorted(_SIGN_TABLES):
        effects: list[str] = []
        clinical: list[str] = []
        rows = tables.get(name, ())
        if not rows:
            continue
        for index, row in zip(line_numbers[name], rows, strict=True):
            state = _stated_sign(row, "state")
            direction = _stated_sign(row, "direction")
            if state is not None and direction is not None and state != direction:
                effects.append(_sign_example(row, index, ("state", "direction")))
            call = _stated_sign(row, "clin_sig")
            if call is None:
                continue
            opposed = [field for field, sign in (("state", state), ("direction", direction)) if sign == -call]
            opposed.extend(flag for flag in _CLINICAL_FLAGS if _stated_sign(row, flag) == -call)
            if opposed:
                clinical.append(_sign_example(row, index, ("clin_sig", *opposed)))
        if effects:
            warnings.append(
                CodedWarning(
                    "state_direction_disagree",
                    f"{name}: state and direction give opposite signs in {len(effects)} row(s) "
                    f"({_examples(effects)}). Check which direction you intended.",
                )
            )
        if clinical:
            warnings.append(
                CodedWarning(
                    "clin_sig_opposite_sign",
                    f"{name}: clin_sig and other cells give opposite signs in {len(clinical)} row(s) "
                    f"({_examples(clinical)}). This can be true. A variant pathogenic for one trait may "
                    "protect against another, as in sickle-cell carriers protected against malaria. "
                    "Confirm that the row means this.",
                )
            )
    return warnings


def _check_variant_without_study(variants: list[VariantRow], study_index: _StudyIndex) -> list[str]:
    """Count distinct authored variant keys that every locus-specific study can be ruled out for."""
    if not variants or not study_index.studies:
        return []
    citations = study_index.citations

    # Two genotype rows of an authored variant can state different handles. Pool them before
    # deciding absence, so a study naming either row grounds the variant in either row order.
    grouped: dict[str, list[VariantRow]] = defaultdict(list)
    for variant in variants:
        if variant.variant_key is not None:
            grouped[key_variant(variant.variant_key)].append(variant)

    missing: list[str] = []
    unknown = 0
    for rows in grouped.values():
        ids: set[str] = set()
        places: set[str] = set()
        for row in rows:
            rsid, positions = study_index.handles(row)
            if rsid:
                ids.add(rsid)
            places.update(positions)
        if study_index.matches(ids, places):
            continue
        if any(not ((ids and by_id) or (places and by_place)) for by_id, by_place in study_index.shapes):
            unknown += 1
        else:
            missing.append(rows[0].rsid or _locus_label(rows[0]))
    if not missing:
        return []
    detail = f" {citations} module-level citation(s) name no variant." if citations else ""
    if unknown:
        detail += f" {unknown} could not be compared with every study."
    # Warning even under strict: refusing would invalidate modules strict already accepts (P3).
    return [
        CodedWarning(
            "variant_without_study",
            f"{len(missing)} of {len(grouped)} variants have no studies.csv row naming them "
            f"by rsID or chrom:start:ref ({_examples(sorted(missing))}).{detail} "
            "Find a paper or drop the variant.",
        )
    ]


def _cross_validate_studies(
    studies: list[StudyRow], subjects: ModuleSubjects, *, study_index: _StudyIndex | None = None
) -> tuple[list[str], list[str]]:
    """Validate study rows against the variants the module carries. Returns (errors, warnings).

    A study matches a variant on **any shared identifier** — same rsid or same `chrom:start:ref` —
    not on frozen-key equality. Keying strictly on `variant_key` would false-orphan a study that
    references a variant by a different (but co-identifying) handle than the one the variant froze its
    key to (e.g. a coord-keyed variant referenced by rsid).

    **A row that names no variant is not an orphan** (RM47): since 0.6 a citation row may ground the
    module or a binning bound rather than a locus, and a row referencing nothing cannot reference
    something missing. Its dedup key is `(None, pmid)`, so two subject-less rows citing one paper are
    still a duplicate — deliberately: they are the same claim written twice, and the whole point of
    the relaxation is that one such row is enough.

    **Since RM140 a stated `statistical_test` splits that key for this check** (S75). One paper often
    reports several analyses of one association with different statistics, and those rows are not one
    claim written twice. Only *both stated and different* suppresses: an absent analysis is unknown,
    and unknown cannot establish distinctness.

    **Since 0.8 a variant is carried by more than `variants.csv`** (RM28, the study-orphan widening;
    RM362 made it the module's one answer). `subjects` is `subjects.module_subjects`: every row on the
    locus roster, `variants.csv` and each positional table kind (`haplotypes.csv`'s defining variants,
    `pharm_variants.csv`'s rows, `heteroplasmy.csv`'s loci). A `meta.csv` member reaches rows of
    `meta.LOCUS_TABLES` only, each on that roster, so the rows a member reaches are carried already and
    need no arm of their own (a test asserts the inclusion). A module that scores APOE as diplotypes
    cites rs429358 and rs7412, the SNPs that define the ε alleles; they are `haplotypes.csv` rows and no
    `variants.csv` row, and every such link used to draw this warning. The match is the same "any shared
    identifier" rule (an `rsid` the module carries, or a `chrom:start:ref` a module row sits at) over the
    wider set; a module with no `variants.csv` is checked against the other tables. The message keeps its
    pinned prefix (`@warning-text-is-api`) and names the wider search, read off the roster, after the keys.

    **`subjects.loci_unknown` withholds the orphan half** while any row of a roster table did not load: what
    the module carries is then unknown, and naming a rejected row's studies as orphans would be false and
    bury the load errors that are the real report (RM564). The duplicate half reads only `studies` and still runs."""
    warnings: list[str] = []
    orphans: list[str] = []
    if not subjects.loci_unknown:
        index = study_index or _StudyIndex(studies)
        matched = index.matches(subjects._study_rsids, subjects._study_positions)
        orphans = [row.variant_key for i, row in enumerate(studies) if row.variant_key and i not in matched]
    if orphans:
        others = ", ".join(name for name in MODULE_LOCUS_TABLES if name != VARIANTS_CSV)
        warnings.append(
            CodedWarning(
                "study_variant_orphan",
                f"Studies reference variants not in variants.csv: {sorted(set(orphans))} — nor at a row of "
                f"the module's other locus tables ({others}), which hold every row a meta.csv member reaches.",
            )
        )
    # `(variant_key, pmid)` is the dedup key, and since RM140 a *stated* `statistical_test` splits it
    # here and, since RM571, for a draft and the hints lint, which ask the same predicate. One paper routinely reports several analyses of one association — an
    # allelic Fisher's exact and a univariate logistic regression of the same variant, with different
    # p-values — and those are two claims, not one claim written twice, which is what the docstring
    # above says a duplicate is. `StudyRow._KEY_FIELDS` is deliberately NOT widened: it drives
    # `hints.key_fields` and the `key.columns` an authoring surface publishes, and re-keying a shipped
    # authored table is a major-only change under P3. This check restates the pair rather than reading
    # `_KEY_FIELDS`, so the divergence lives in `_distinct_study_rows` and its three callers.
    #
    # **Both stated and different is the only suppressing case, because `None` is not "different".**
    # An unstated analysis is *unknown*, and unknown against a stated one cannot establish that the two
    # rows describe separate work — Kleene, not `a != b`, which would suppress on every absent cell and
    # silently retire the check for every module written before the column existed. So a row whose
    # analysis is unrecorded, or that repeats an analysis already stated for the same key, warns exactly
    # as it did; the message is unchanged for every case that still reports.
    #
    # **A `NONE` row's citation is its DOI** (RM336). Every DOI-only study reads `(v, NONE)`, so two
    # different preprints on one variant would share a key; the cell key carries the DOI there
    # (normalized: a bare token and a doi.org URL, in any case, are one DOI), and the message names it,
    # so the same preprint written twice still warns. Both halves go through `spec.citation_key` (RM363):
    # a PMID written `[PMID: N]` beside a bare `N`, or a DOI with a trailing `.` beside the clean token,
    # is one citation, as it already was to the literature pass.
    #
    # **Since 0.8 the same rule reads more columns** (PT2 §3 item 16): `phenotype_class` (one paper,
    # several outcomes), the age band (`age_min`, `age_max`, `age_of`, cell by cell) and the stratum
    # pair. Two rows are distinct when ANY of them is both stated and different, and a row warns when it
    # is not distinct from some earlier row under its key. `proxy_rsid` is deliberately not one: two
    # proxies of one lead in one paper are the same association measured twice.
    earlier: dict[tuple[str | None, tuple[str, ...] | None], list[StudyRow]] = {}
    for row in studies:
        key = (row.variant_key, citation_key(row.pmid, row.doi))
        siblings = earlier.setdefault(key, [])
        if any(not _distinct_study_rows(row, sibling) for sibling in siblings):
            warnings.append(
                CodedWarning(
                    "duplicate_study_citation",
                    f"Duplicate (variant, pmid): ({row.variant_key}, {cited_as(row.pmid, row.doi)})",
                )
            )
        siblings.append(row)
    return [], warnings


def _narrowing_cells(row: StudyRow) -> tuple[object, ...]:
    """The cells that can tell two rows under one `(variant_key, pmid)` apart, `None` where unstated.

    `statistical_test` (RM140) is stripped, as it always was. The band is three cells, each read on its
    own, because each is independently optional: `80–` against `80–90` share the one bound both state,
    and an empty bound is unknown rather than "open and therefore different". The stratum is one pair —
    its two halves are written both or neither, so the pair is stated exactly when either half is.
    """
    return (
        row.statistical_test.strip() if row.statistical_test else None,
        row.phenotype_class,
        row.age_min,
        row.age_max,
        row.age_of,
        (row.stratum, row.stratum_level) if row.stratum is not None else None,
    )


def _distinct_study_rows(a: StudyRow, b: StudyRow) -> bool:
    """Whether two rows under one key are two claims: some narrowing cell is BOTH stated and different.

    Kleene, never `a != b` (`@absent-is-not-different`): an unstated cell is unknown, and unknown cannot
    establish that two rows describe separate work.
    """
    return any(
        x is not None and y is not None and x != y
        for x, y in zip(_narrowing_cells(a), _narrowing_cells(b), strict=True)
    )


def _check_study_effect_directions(studies: list[StudyRow]) -> tuple[list[str], int]:
    """Compare complete direction/size/measure triples and count those with no directional verdict."""
    disagreements: list[str] = []
    withheld = 0
    for row in studies:
        if row.effect_direction is None or row.effect_size is None or row.effect_measure is None:
            continue
        null = EFFECT_MEASURE_NULLS.get(row.effect_measure)
        if null is None or row.effect_size == null:
            withheld += 1
            continue
        expected = "increase" if row.effect_size > null else "decrease"
        if row.effect_direction != expected:
            disagreements.append(
                f"{row.variant_key or 'module'} (PMID {cited_as(row.pmid, row.doi)}): "
                f"{row.effect_direction} with {row.effect_measure} {row.effect_size}"
            )
    if not disagreements:
        return [], withheld
    return [
        CodedWarning(
            "study_effect_direction_disagrees_with_size",
            f"studies.csv: effect_direction disagrees with effect_size in {len(disagreements)} row(s): "
            + "; ".join(disagreements),
        )
    ], withheld


def _check_phenotype_classes(studies: list[StudyRow]) -> list[str]:
    """`phenotype_class` outside the recommended set, one warning naming each token (RM326, 0.8).

    The set is open on purpose — three real studies fit none of v2's twelve classes — so a token outside
    it is kept, and this says so once rather than per row. What it exists to catch is the second
    spelling: v2 itself writes `FAMILIAL_LONGEVITY` beside `FAMILIAL` and `MR_MEDIATOR` beside `MR`, and
    a consumer grouping by class would otherwise read one class as two. Counted in authored order so
    the message is deterministic, and a warning in both modes, never a refusal.
    """
    counts: dict[str, int] = {}
    for row in studies:
        token = row.phenotype_class
        if token is not None and token not in RECOMMENDED_PHENOTYPE_CLASSES:
            counts[token] = counts.get(token, 0) + 1
    if not counts:
        return []
    named = ", ".join(f"{token!r} ({n} rows)" for token, n in sorted(counts.items()))
    return [
        CodedWarning(
            "phenotype_class_unrecognized",
            f"studies.csv phenotype_class outside the recommended set: {named} — the set is open, so the "
            f"rows stand; check each is not a second spelling of a recommended class "
            f"({', '.join(sorted(RECOMMENDED_PHENOTYPE_CLASSES))})",
        )
    ]


def _check_derived_species(
    fact_rows: Mapping[type[BaseModel], list[BaseModel]],
    *,
    resolution: Sequence[ResolutionRow],
    species: int | None,
    genome_build: str,
) -> list[str]:
    """Report incompatible sources once per occupied table, without discarding any rows."""
    taxon = module_taxon(species, genome_build)
    if taxon is None:
        return []
    incompatible: dict[str, set[str]] = defaultdict(set)
    # Resolution records a link in source. Its authority is the licence key, and
    # an animal Ensembl placement carries its own assembly (RM683).
    for row in resolution:
        source = row.authority or row.source
        if source:
            taxa = source_taxa(source, placement_build=row.genome_build)
            if taxa is not None and taxon not in taxa:
                incompatible["resolution.csv"].add(source)
    licences = _fact_rows(fact_rows, SourceRow)
    for table, _, model in _FACT_TABLES:
        rows = fact_rows.get(model)
        if model is SourceRow or not rows:
            continue
        if "source" in model.model_fields:
            sources = {source for r in rows if (source := getattr(r, "source", None))}
        else:
            # The concordance and the calls behind it share one licence layer.
            sources = {r.source for r in licences if r.layer == "clin_sig_authority_call"}
        for source in sources:
            taxa = source_taxa(source)
            if taxa is not None and taxon not in taxa:
                incompatible[table].add(source)
    return [
        CodedWarning(
            "derived_rows_of_another_species",
            f"{table} contains derived rows of another species. {len(names)} source(s) "
            f"({_examples(sorted(names))}) do not cover module taxon {taxon}. "
            "Check the species and remove stale rows before publishing.",
        )
        for table, names in sorted(incompatible.items())
    ]


def _check_population_without_ancestry(
    studies: list[StudyRow], *, species: int | None, genome_build: str
) -> list[str]:
    """Count uncoded study lines in authored order without inferring ancestry from prose (RM557)."""
    if module_taxon(species, genome_build) != 9606:
        return []
    missing = [
        f"{row.variant_key or 'module'} (PMID {cited_as(row.pmid, row.doi)})"
        for row in studies
        if row.population is not None and row.population.strip() and not row.ancestry
    ]
    if not missing:
        return []
    return [
        CodedWarning(
            "population_without_ancestry",
            f"{len(missing)} of {len(studies)} studies.csv rows state population without ancestry "
            f"({_examples(missing)}). Fill ancestry with the 1000 Genomes superpopulation codes the "
            "paper states. Several codes are allowed, and population keeps the text a code cannot say. "
            "A cohort no superpopulation covers stays uncoded by design and needs no edit.",
        )
    ]


def _check_breed_on_human_module(
    studies: list[StudyRow], *, species: int | None, genome_build: str
) -> list[str]:
    """Study rows stating a `breed` on a module that is human, stated or read off the build (RM687).

    Human only when the module says so: a stated `species`, else the taxon of a known `genome_build`. An
    unstated species on an unknown build withholds, and an animal study with no breed draws nothing,
    since absent means unstated. A warning in both modes and never a refusal: the author fixes one of
    two cells, and which one is theirs to say. Counted in authored order so the message is stable.
    """
    if module_taxon(species, genome_build) != 9606:
        return []
    stated = [
        f"{row.variant_key or 'module'} (PMID {cited_as(row.pmid, row.doi)})" for row in studies if row.breed
    ]
    if not stated:
        return []
    basis = f"species {species}" if species is not None else f"genome_build {genome_build!r}"
    return [
        CodedWarning(
            "breed_on_human_module",
            f"{len(stated)} of {len(studies)} studies.csv rows state a breed on a human module ({basis}; "
            f"{_examples(stated)}). breed is for a non-human study. If the module is about another "
            "species, state its species and genome_build; if it is human, clear breed and keep any "
            "cohort text in population.",
        )
    ]


def _validate_table_kind(
    csv_name: str,
    model: type[BaseModel],
    rows: Sequence[BaseModel],
    *,
    duplicate_indices: set[int] | None = None,
) -> tuple[list[str], list[str]]:
    """Table-level coherence for one table, after per-row validation has passed.

    Run over the 0.4 authored kinds and, since RM107, over the injected fact tables as well — the
    split was never a rule about which tables deserve the checks, only about which loop happened to
    call this. A model with no entry in either registry gets `([], [])`, so widening the call site
    tightens nothing that was not already keyed.

    Returns (errors, warnings). Two families of check:

    - **Binning tables** (`MeasureBinRow` subclasses) run `validate_bins` — overlapping resolved bins
      are an **error** (a measurement would select two phenotypes), interior coverage gaps a
      **warning**. Plus: at most one `unresolved` sentinel per key group (a consumer selects one when
      the measurement is absent, so two is ambiguous) — an error.
    - **All keyed kinds** get duplicate-row detection via `_TABLE_DUPE_KEYS` — an error, mirroring the
      SNP core's duplicate-(variant, genotype) rule.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if issubclass(model, MeasureBinRow):
        bins = _model_rows(rows, model)
        # The `try` covers the CALL and nothing else. `validate_bins` raises `ValueError` for an
        # overlapping resolved bin, and so does `restate` for a finding that arrived with no code —
        # so a wider block would file a missing warning code as a bin-overlap refusal on the table,
        # which is both a false diagnosis and a silencing of the one failure the codes exist to make
        # loud. Two `ValueError`s, one meaning each, kept apart by scope rather than by inspection.
        # Since RM378 the refusal is a `CodedRefusal` naming which of its two refusals it is.
        try:
            bin_findings = validate_bins(bins)
        except CodedRefusal as exc:
            errors.append(exc.error.restated(f"{csv_name}: {exc}"))
            bin_findings = []
        # `restate`, not an f-string: the prefix would otherwise strip the code `validate_bins` named
        # — the three tiling/coverage findings are not one kind.
        warnings.extend(restate(w, f"{csv_name}: {w}") for w in bin_findings)
        sentinels: dict[_RowKey, int] = defaultdict(int)
        for sentinel in bins:
            if sentinel.unresolved:
                group = tuple(getattr(sentinel, f, None) for f in sentinel._KEY_FIELDS) + (
                    sentinel.trait_efo_id,
                )
                sentinels[group] += 1
        for group, count in sentinels.items():
            if count > 1:
                errors.append(
                    CodedError(
                        "bin_sentinel_repeated",
                        f"{csv_name}: {count} unresolved sentinel rows for key "
                        f"{format_group_key(group)} — a consumer selects one when a measurement is "
                        f"absent, so at most one is allowed",
                    )
                )

    keyfn = _TABLE_DUPE_KEYS.get(model)
    if keyfn is not None:
        # Bucketed by the key, then asked `same_row` within the bucket (RM356): a column the model
        # declares distinct-when-stated (`HaplotypeRow.gene`) splits two rows only when both state it
        # and differ. For every other model the bucket being non-empty is the old `key in seen`, and
        # the message is byte-identical either way. A refused row stays in the bucket: it is still in the
        # table, and since the relation is not transitive it can be the one a later row collides with.
        seen: dict[_RowKey, list[BaseModel]] = {}
        # D9 (RM543): a table a published module can hold keys its refusal on the stored cells (P3), so two
        # rows differing only in spelling compile. They are still one key, so they warn in both modes,
        # and the warning says `strict` refuses them from 1.0. A table new in 0.8 or later already keys
        # canonically, so there the refusal above has caught them and this never runs.
        canonical: dict[_RowKey, list[BaseModel]] = {}
        spelled_twice: list[tuple[_RowKey, _RowKey]] = []
        for index, r in enumerate(rows):
            key = keyfn(r)
            earlier = seen.setdefault(key, [])
            if same_row(r, earlier) is not None:
                if duplicate_indices is not None:
                    duplicate_indices.add(index)
                errors.append(CodedError("duplicate_row_key", f"{csv_name}: duplicate row for key {key}"))
            elif not key_is_canonical(model):
                twins = canonical.setdefault(row_key(r, _key_fields(r)), [])
                first = same_row(r, twins)
                if first is not None:
                    spelled_twice.append((keyfn(first), key))
                twins.append(r)
            earlier.append(r)
        for first_key, second_key in spelled_twice:
            warnings.append(
                CodedWarning(
                    "duplicate_row_by_spelling",
                    f"{csv_name}: the rows keyed {first_key} and {second_key} are one key spelled two ways "
                    f"(a key compares each value in its canonical form: case, unphased allele order, "
                    f"number form, a vocabulary's separator). Both compile today; from 1.0 this is a "
                    f"compile refusal under strict. Keep one row, or make the rows differ in a key "
                    f"column.",
                )
            )

    return errors, warnings


# ── Public API ─────────────────────────────────────────────────────────────────


# Every filename the spec directory has a meaning for. Derived from the table registries rather than
# listed, so a new table kind cannot be missed here. Used to recognise a *near miss* (see
# `_check_misspelled_tables`) and, with the files a compile ships, to name the files it neither reads
# nor carries (RM678, `validate._uncarried_files_info`) — a spec directory may carry anything else it
# likes, and that notice is information, never a finding.
_KNOWN_SPEC_FILES: frozenset[str] = frozenset(
    {"module_spec.yaml", "variants.csv", "studies.csv", _PROVENANCE_FILE, VERIFICATION_JSON}
    | set(_TABLE_KIND_CSVS)
    # The authored tables that are not table kinds (RM357) join by their ONE legal name each and
    # deliberately not through `sidecar_spellings`: authored, so one place (the spec root) like
    # `variants.csv`, and being in the authored set is what makes a stray `derived/overrides.csv`
    # reported as a misplaced table rather than tolerated — the rows in it would otherwise be read
    # from nowhere.
    | {table.csv for table in AUTHORED_NON_KIND_TABLES}
    # Every accepted spelling, not just the one the registries name — a sidecar the compiler happily
    # reads under an alias must not also be reported as a near-miss stray file in the same run (RM51).
    | {name for csv, _, _ in _FACT_TABLES for name in sidecar_spellings(csv)}
    | set(sidecar_spellings("resolution.csv"))
)


#: Extensions the near-miss guard inspects **at the spec root**. `.json` joined `.csv` when
#: `verification.json` landed (RM45); `derived/` deliberately stays `.csv`-only, and the reason the two
#: differ is argued at the loop in `_check_misspelled_tables`. The guard's precision comes from the
#: near-miss cutoff rather than from the extension, which is what lets it warn about a typo without
#: warning about the curation notes beside it.
_ROOT_NEAR_MISS_SUFFIXES: frozenset[str] = frozenset({".csv", ".json"})


def _check_misspelled_tables(spec_dir: Path) -> list[str]:
    """Warn when an unknown `.csv` is one small edit from a table name the compiler knows.

    **Unknown files are ignored on purpose and that is a contract** (S16): a module may carry curation
    notes or a publisher's receipt, neither of which is in `artifact.files` and so neither of which
    moves the digest. The hazard is the narrow case where "ignored" is the wrong answer — a *mistyped
    table name*. `varaints.csv` is silently not a table, so the author's rows are dropped and the
    compile is green, which is the silent-success shape this codebase treats as the worst kind of
    mistake. Probed on a real spec: three extra files, including that typo, produced no message and an
    unchanged digest.

    A `README.md` was the headline example of a tolerated file until S25 gave it a manifest field, and
    it is now *collected* — copied into the module dir and hashed into `manifest.readme`. That changes
    nothing here (the check reads only `.csv` names) but the two claims are no longer the same claim:
    a readme is read and hashed, and still moves no digest, because `manifest.readme` sits outside
    `artifact.files` exactly as `logo` does.

    Deliberately keyed on **near miss** rather than on "unknown csv": warning about every unrecognised
    file would fire on the legitimate sidecars the contract exists to permit, so the check has to be
    high-precision or it undoes the tolerance. `difflib` at a 0.8 cutoff catches a transposition, a
    doubled or dropped letter, and a singular/plural slip, and stays quiet on an unrelated name.

    **`derived/` is scanned too, and it takes TWO tests rather than one (RM49).** Tolerating a second
    input location without teaching this check about it would put a typo'd `derived/varaints.csv`
    exactly where the guard cannot see it — re-opening the hole S16 closed, as the price of a
    convenience. That is also the argument against "search any subdirectory": one fixed name is the
    only version where the guard can follow.

    What is *legal* there is the derived files alone, but that smaller set is the wrong thing to
    fuzzy-match against, and matching against it was measured to catch neither case: at a 0.8 cutoff
    `variants.csv`, `studies.csv` and `repeat_alleles.csv` are **no** near miss of any sidecar name,
    and neither is `varaints.csv` — the very file this check exists for. So the two mistakes are
    separated. An **authored table name under `derived/` is an exact match against the wrong name
    set**, which is a sharper test than any fuzzy one and is reported as a misplaced table: those rows
    are read from nowhere, and a module that keeps another table at the root compiles green without
    them. Anything else there is fuzzy-matched against the **full** known set, so a typo'd authored
    name lands too. The mirror case stays silent by construction — a derived sidecar at the spec root
    is a legal place for it, so the root's own legal set already accepts it."""
    if not spec_dir.is_dir():
        return []
    derived_names = frozenset(name for csv in _DERIVED_FILES for name in sidecar_spellings(csv))
    # The authored DSL: one legal name in one legal place, so any of these under `derived/` is
    # misplaced. Derived by subtraction rather than listed — a new table kind joins it for free.
    authored_names = _KNOWN_SPEC_FILES - derived_names
    warnings: list[str] = []
    # The suffix set is **per directory**, and the asymmetry is the point rather than an oversight.
    #
    # Under `derived/`, both branches below are about a **table** whose rows are being dropped, so both
    # stay behind the `.csv` filter. `derived/provenance.json` and `derived/module_spec.yaml` are
    # therefore ordinary tolerated strays: neither has rows to lose, a misplaced `module_spec.yaml`
    # cannot hide (the root one is required and its absence is an error), and `provenance.json` is
    # exactly the machine-written document a registry splitting a tree might reasonably put there.
    # Widening *that* branch would actively misreport it — `provenance.json` is in the authored set by
    # subtraction, so it would be named as an authored table in the wrong place, which it is not.
    #
    # At the **root** the near-miss branch reads `.json` too (RM45). What is lost there is not rows but
    # a whole document: a typo'd `verifcation.json` silently is not an attestation, so the module reads
    # as *nothing verified* while its author believes the checks are recorded — the same silent-success
    # shape, one file kind over. It retroactively covers `provenance.json`, which had been in the
    # known-name set since 0.4 with no suffix that could reach it. Neither `published.json` nor any
    # other registry receipt is within one edit of a known name, which is the property that keeps the
    # tolerance beside it intact (measured, not assumed).
    scans = (
        (spec_dir, _KNOWN_SPEC_FILES, _ROOT_NEAR_MISS_SUFFIXES),
        (spec_dir / DERIVED_SUBDIR, derived_names, frozenset({".csv"})),
    )
    for directory, legal, suffixes in scans:
        if not directory.is_dir():
            continue
        for path in sorted(directory.iterdir()):
            if not path.is_file() or path.name in legal or path.suffix not in suffixes:
                continue
            shown = path.relative_to(spec_dir)
            if path.name in authored_names:
                warnings.append(
                    CodedWarning(
                        "table_file_misplaced",
                        f"{shown} is an authored table sitting in {DERIVED_SUBDIR}/, which holds only the "
                        f"machine-written sidecars — every row in it is being silently ignored. Move it to "
                        f"the spec root. Only resolution.csv and the fact tables have a second legal home.",
                    )
                )
                continue
            close = difflib.get_close_matches(path.name, sorted(_KNOWN_SPEC_FILES), n=1, cutoff=0.8)
            if close:
                warnings.append(
                    CodedWarning(
                        "table_file_near_miss",
                        f"{shown} is not a table this compiler reads, and it is one small edit from "
                        f"{close[0]!r} — if that is a typo, every row in it is being silently ignored. "
                        f"Unknown files are otherwise tolerated (curation notes or a publisher's receipt "
                        f"are fine): nothing outside the known table set reaches artifact.digest.",
                    )
                )
    return warnings
