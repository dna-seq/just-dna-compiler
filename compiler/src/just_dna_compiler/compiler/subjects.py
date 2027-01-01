"""What a module is about: its genes, its loci and its variant identities, answered once (RM362).

"Which genes and loci is this module about" had several answerers that read different tables.
`manifest.stats.genes` and the enricher's gene scope read `variants.csv` plus every gene-bearing table
kind; the study-orphan check read `variants.csv`, `haplotypes.csv`, `pharm_variants.csv` and the rows a
meta member reached; and the five derived-row orphan checks read `variants.csv` alone and returned
nothing when it was absent. A diplotype-scored APOE module was then told its own `gene_metrics.csv` row
named "a gene this module never mentions" while its manifest listed APOE, and a PGx-only module was never
checked at all.

Every one of them now asks `module_subjects`, over the rosters below. Each orphan check still reads the
facet it always read (a gene, a `chrom:start:ref` position, or a `variant_key`/`rsid` identity), because
the join is a property of what its sidecar's source publishes; only the tables behind the facet moved.

**A position is every spelling the module's own resolution gives a carried identity (2026-11-04).** An
indel has several valid spellings, so a row authored at one (CPIC's right-shifted NUDT15 allele) and a
`resolution.csv` placing the same rsID at another (Ensembl's left-aligned one) are one place written
twice. The frequency pass asks gnomAD about the resolution row, so reading the authored spelling alone
named the pass's own row an orphan. `identity_placements` is the one lookup, the `@membership-union`
rule: every usable locus (`resolution.usable_loci`, the fill's predicate) the injected table files under
the row's `variant_key` or `rsid`, on the module's build. Only the injected table counts (Principle 2),
and only where the fill would read it: GRCh38, resolution on. `module_subjects` takes the union;
`row_positions` is the per-row answer for a check that attributes a finding to one row.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property

from just_dna_format.base import DEFAULT_GENOME_BUILD
from just_dna_format.keys import key_rsid, key_variant
from just_dna_format.resolution import ResolutionRow
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.spelling import gene_key
from just_dna_format.vocab import MULTI_SEP
from pydantic import BaseModel

from just_dna_compiler.compiler.tables import TABLE_KINDS, study_coordinate_key
from just_dna_compiler.resolution import (
    _ChosenSites,
    _mirror_candidates,
    _row_claims,
    _rsid_supplier,
    names_locus,
    usable_loci,
)

#: The injected `resolution.csv`, keyed by `variant_key` as every compile path holds it.
ResolutionTable = Mapping[str, Sequence[ResolutionRow]]

VARIANTS_CSV: str = "variants.csv"

#: The tables whose `gene` is a gene the module is about: `variants.csv` and every table kind declaring `gene`,
#: derived from `TABLE_KINDS` so a kind gaining the column joins by existing. The one statement of the predicate:
#: `positional._GENE_BEARING_TABLE_KINDS` is this roster's table kinds with their models. An authored table that is
#: not a table kind (`tables.AUTHORED_NON_KIND_TABLES`) is never on it: `model_organisms.csv`'s `gene` is the gene
#: a mouse experiment altered, not one the module's findings are about. **PUBLIC**, because the enricher's gene
#: scope is derived from it (a private name reached across a package is the RM41 shape).
MODULE_GENE_TABLES: tuple[str, ...] = (
    VARIANTS_CSV,
    *(name for name, _parquet, model in TABLE_KINDS if "gene" in model.model_fields),
)


def names_module_sites(model: type[BaseModel]) -> bool:
    """May the sites on this model be module subjects? Reference sites opt out even with an rsID."""
    return getattr(model, "_REFERENCE_SITES", False) is not True


#: The tables whose rows name a locus the module carries: `variants.csv` and every positional table kind (`chrom`
#: and `start` both declared, excluding reference sites; `positional._POSITIONAL_TABLE_KINDS` is read off this). The same set
#: `reverse.RESOLUTION_SOURCE_TABLES` rebuilds `resolution.csv` from, less a study's LD proxy, which is a locus the
#: module asks about for an allele check and does not annotate. A `meta.csv` member reaches rows of
#: `meta.LOCUS_TABLES` only, each on this roster, so the rows a member reaches are subjects already (a test asserts
#: the inclusion).
MODULE_LOCUS_TABLES: tuple[str, ...] = (
    VARIANTS_CSV,
    *(
        name
        for name, _parquet, model in TABLE_KINDS
        if names_module_sites(model) and {"chrom", "start"} <= set(model.model_fields)
    ),
)


#: Which authored key files each subject's resolution rows, in collection order.
RESOLUTION_SUBJECT_KEYS: dict[str, str] = {
    **dict.fromkeys(MODULE_LOCUS_TABLES, "variant_key"),
    "studies.csv": "proxy_rsid",
}


def _module_candidates(
    table: dict[str, list[ResolutionRow]],
    genome_build: str,
    *,
    authored: Mapping[str, Sequence[BaseModel]],
) -> tuple[dict[str, list[ResolutionRow]], _ChosenSites]:
    """Collect before any positional fill, from the same surviving rows in both commands."""
    rows = (row for name in MODULE_LOCUS_TABLES for row in authored.get(name, ()))
    return _mirror_candidates(table, genome_build, claims=_row_claims(rows))


@dataclass(frozen=True)
class ModuleSubjects:
    """The answer, in the three facets the checks join on, plus whether each is known at all.

    `genes` is every `gene` cell, one per gene however it is written (`spelling.gene_key`, RM363) and in
    its first spelling, in first-occurrence order of the tables handed in: the set
    `manifest.stats.genes` publishes (sorted there), composite cells included, because a composite may
    name the locus and splitting it would guess (S72, `composite_gene_cell`). `gene_symbols` is each cell
    split on `MULTI_SEP`, the symbols a registry is asked about. A gene row matches on either.

    `genes_unknown` / `loci_unknown` withhold: a roster table some row of which did not load (or that
    loaded none) makes the module's subjects unknown. A rejected row's subject is in the table, so calling
    its fact rows orphans would be false, and would bury the load errors that are the real report (RM564;
    the study check's `carried_unknown`, generalized).
    """

    genes: tuple[str, ...] = ()
    positions: frozenset[str] = frozenset()
    identities: frozenset[str] = frozenset()
    #: The `variant_key` of every locus row that has a position (`chrom` and `start`): the subjects
    #: `reverse_module` writes a `resolution.csv` row for, so an artifact of this module can carry one.
    placed: frozenset[str] = frozenset()
    genes_unknown: bool = False
    loci_unknown: bool = False
    #: The positions taken from `resolution.csv` (`identity_placements` over every locus row), each
    #: also in `positions`: kept apart so a test can compare them with the table as an equality.
    resolved_positions: frozenset[str] = frozenset()
    # A study can use a supplied rsID, but only positions attributable to a row. Keep these
    # separate from the union for fact checks and the authored identities for resolution orphans.
    _study_rsids: frozenset[str] = frozenset()
    _study_positions: frozenset[str] = frozenset()

    @cached_property
    def gene_symbols(self) -> tuple[str, ...]:
        """Each gene cell split on `MULTI_SEP`, de-duplicated by `gene_key` in first-occurrence order (P7)."""
        out: dict[str, str] = {}
        for cell in self.genes:
            for part in MULTI_SEP.split(cell):
                if part.strip():
                    out.setdefault(gene_key(part), part.strip())
        return tuple(out.values())

    @cached_property
    def _gene_names(self) -> frozenset[str]:
        return frozenset(gene_key(name) for name in (*self.genes, *self.gene_symbols))

    def names_gene(self, gene: str | None) -> bool:
        """Whether a gene is one this module mentions, as a cell or as a part of one, compared as
        `spelling.gene_key` compares a gene (RM363)."""
        return gene is not None and gene_key(gene) in self._gene_names

    def sits_at(self, chrom: str | None, start: int | None, ref: str | None) -> bool:
        """Whether some module row sits at this `chrom:start:ref`, alt ignored (a position-level join)."""
        key = position_key(chrom, start, ref)
        return key is not None and key in self.positions

    def carries(self, *ids: str | None) -> bool:
        """Whether any of these identities (`variant_key` or `rsid`) is one a module row carries."""
        return any(i is not None and i in self.identities for i in ids)


def position_key(chrom: str | None, start: int | None, ref: str | None) -> str | None:
    """The `chrom:start:ref` both sides of a position join are keyed by, or `None` without a `start`
    (a row with no `start` sits nowhere: `19:None:None` would match every unplaced row on 19)."""
    if not chrom or start is None:
        return None
    return study_coordinate_key(chrom, start, ref)


def _own_position(row: BaseModel) -> str | None:
    return position_key(getattr(row, "chrom", None), getattr(row, "start", None), getattr(row, "ref", None))


def _placement_rows(
    row: BaseModel, resolution: ResolutionTable | None, genome_build: str
) -> list[ResolutionRow]:
    """The usable table rows filed under this row's `variant_key` or `rsid` (see `identity_placements`)."""
    if not resolution or genome_build != DEFAULT_GENOME_BUILD:
        return []
    out: list[ResolutionRow] = []
    for identity in dict.fromkeys((getattr(row, "variant_key", None), getattr(row, "rsid", None))):
        if identity:
            out.extend(
                locus
                for locus in usable_loci(resolution.get(key_variant(identity)), genome_build)
                if locus.start is not None
            )
    return out


def identity_placements(
    row: BaseModel, resolution: ResolutionTable | None, genome_build: str
) -> frozenset[str]:
    """Every `chrom:start:ref` the module's own `resolution.csv` places this row's identity at.

    The identity is the row's `variant_key` and its `rsid`, both looked up: the table is keyed by the
    authored key, which an expanded `variants.csv` row no longer carries while it keeps the rsID. A
    table row that places nothing (`not_found`, no `chrom`, another build) contributes nothing, by
    `usable_loci`, the predicate both fills use. Empty with no table and on a non-GRCh38 module, where
    the fills decline to join (RM15), so a caller passes `None` under `--no-resolve`.
    """
    return _positions(_placement_rows(row, resolution, genome_build))


def _positions(placed: list[ResolutionRow]) -> frozenset[str]:
    return frozenset(
        key for locus in placed if (key := position_key(locus.chrom, locus.start, locus.ref)) is not None
    )


def row_positions(row: BaseModel, resolution: ResolutionTable | None, genome_build: str) -> frozenset[str]:
    """Where this one row sits, for a check that attributes a finding to a row (BA1, the study join
    behind `weights.parquet`): its own position, plus the table's placement when that is one other place.

    * The table places the row where it stands (same `chrom:start`, and the same `ref` where the row
      states one): its own locus only, so one copy of a 1:N expansion is never handed a sibling's
      evidence.
    * The table places the identity at exactly one other position: that too. It is the same place in
      another spelling (an indel left-aligned against a right-shifted authored allele).
    * Several other positions, or none: its own only. Which of several the row means is unknown, and
      the house algebra withholds rather than hand it all of them. `module_subjects` still takes the
      union, because "does the module sit here" asks about the module, not about one row.
    """
    return _attributed_positions(row, _placement_rows(row, resolution, genome_build))


def _attributed_positions(row: BaseModel, placed: list[ResolutionRow]) -> frozenset[str]:
    own = _own_position(row)
    chrom, start, ref = getattr(row, "chrom", None), getattr(row, "start", None), getattr(row, "ref", None)
    if any(
        locus.chrom == chrom and locus.start == start and (ref is None or locus.ref == ref)
        for locus in placed
    ):
        return frozenset({own}) if own is not None else frozenset()
    others = _positions(placed)
    mine = {own} if own is not None else set()
    return frozenset(mine | others) if len(others) == 1 else frozenset(mine)


def _study_handles(row: BaseModel, placed: list[ResolutionRow]) -> tuple[str | None, frozenset[str]]:
    """Identifiers this row states or the active placement supplies, on either side of the join."""
    rsid = getattr(row, "rsid", None)
    if rsid is None:
        supplier = _rsid_supplier(placed)
        if supplier is not None:
            rsid = supplier.rsid
    # An rsID-only authored subject can be named at any of its placements. A row already
    # at a position gets only the spellings row_positions can attribute to that one place.
    positions = (
        _positions(placed) if getattr(row, "start", None) is None else _attributed_positions(row, placed)
    )
    return key_rsid(rsid) if rsid else None, positions


class _StudyIndex:
    """The module's study rows, indexed once by the two identifiers a study can name a variant by.

    "Supporting" is the orphan check's rule — the same rsid, or the same `chrom:start:ref`
    (`tables.study_coordinate_key`, shared with `_cross_validate_studies`). Frozen-key equality would
    contribute nothing for an rsid-authored study of a coordinate-keyed variant, and silently, since a
    locus with no supporting rows reads as unknown. Built once per compile, so a module with thousands
    of genotype rows and study rows costs a lookup per handle (usually two per weights row),
    never a scan. Both sides use the active placements, including a study lead placed by rsID.
    """

    def __init__(
        self,
        studies: list[StudyRow],
        resolution: ResolutionTable | None = None,
        genome_build: str = DEFAULT_GENOME_BUILD,
    ) -> None:
        self.studies = studies
        self.resolution = resolution
        self.genome_build = genome_build
        self.by_rsid: dict[str, list[int]] = {}
        self.by_coord: dict[str, list[int]] = {}
        self.placement_keys: set[str] = set()
        self.citations = 0
        # A nonmatch is conclusive only if the variant could be compared with *each* study.
        # The union of kinds over the file would hide an incomparable row beside a comparable one.
        self.shapes: set[tuple[bool, bool]] = set()
        for i, study in enumerate(studies):
            if study.variant_key is None:
                self.citations += 1
                continue
            placed = _placement_rows(study, resolution, genome_build)
            # Even a nonmatch can depend on these rows. The orphan check counts a lead
            # that used a placement separately from the study's proxy (RM331).
            self.placement_keys.update(locus.variant_key for locus in placed)
            rsid, positions = _study_handles(study, placed)
            self.shapes.add((rsid is not None, bool(positions)))
            if rsid:
                self.by_rsid.setdefault(rsid, []).append(i)
            for coord in positions:
                self.by_coord.setdefault(coord, []).append(i)

    def handles(self, row: VariantRow) -> tuple[str | None, frozenset[str]]:
        """The same handles on an authored variant or one of its expanded rows."""
        return _study_handles(row, _placement_rows(row, self.resolution, self.genome_build))

    def matches(self, ids: Iterable[str], positions: Iterable[str]) -> set[int]:
        """Studies sharing any identifier with a row, an authored key or the entire locus roster."""
        hits = {i for rsid in ids for i in self.by_rsid.get(rsid, ())}
        for coord in positions:
            hits.update(self.by_coord.get(coord, ()))
        return hits

    def supporting(self, variant: VariantRow) -> list[StudyRow]:
        """`variant`'s supporting study rows, in authored order (which keeps every derivation stable).

        `variant` is the post-resolution row, so a coordinate the enricher filled matches a coordinate-
        authored study too. And every spelling the variant sits at (`subjects.row_positions`, RM362
        2026-11-04): a study at the injected table's spelling of an rsID authored beside another
        spelling is about the same place, as the orphan check already says.
        """
        rsid, positions = self.handles(variant)
        hits = self.matches([rsid] if rsid else [], positions)
        return [self.studies[i] for i in sorted(hits)]


def module_subjects(
    rows_by_table: Mapping[str, Sequence[BaseModel]],
    *,
    unreadable: Iterable[str] = (),
    resolution: ResolutionTable | None = None,
    genome_build: str = DEFAULT_GENOME_BUILD,
) -> ModuleSubjects:
    """The genes, positions and identities the module's rows name, over the two rosters above.

    `rows_by_table` maps a CSV name to its rows, in the order the caller wants first occurrence read
    (`{"variants.csv": variants, **kind_rows}`); a table off the rosters is ignored, which is how a
    non-kind table's `gene` stays out without each caller remembering it. The rows are read as handed
    in, so a positional row the resolution fill has placed contributes its filled position: the compile
    hands in post-fill rows and resolved variants, the pre-flight its post-fill view.

    `unreadable` names present tables that did not load whole, one rejected row included (RM564); one on a
    roster withholds that facet.

    `resolution` is the module's injected table, or `None` where no resolution may be consulted
    (`--no-resolve`): each locus row's `identity_placements` joins `positions` (the union, as
    `@membership-union` compares), so a fact row at the table's spelling of a carried identity is not an
    orphan. `genome_build` is the module's.
    """
    unread = set(unreadable)
    genes: dict[str, str] = {}
    positions: set[str] = set()
    identities: set[str] = set()
    placed: set[str] = set()
    resolved: set[str] = set()
    study_rsids: set[str] = set()
    study_positions: set[str] = set()
    for table, rows in rows_by_table.items():
        if table in MODULE_GENE_TABLES:
            for row in rows:
                gene = getattr(row, "gene", None)
                if gene:
                    genes.setdefault(gene_key(gene), gene)
        if table in MODULE_LOCUS_TABLES:
            for row in filter(names_locus, rows):
                key = getattr(row, "variant_key", None)
                own = _own_position(row)
                if own is not None:
                    positions.add(own)
                    if key:
                        placed.add(key)
                loci = _placement_rows(row, resolution, genome_build)
                resolved.update(_positions(loci))
                rsid, places = _study_handles(row, loci)
                if rsid:
                    study_rsids.add(rsid)
                study_positions.update(places)
                for identity in (key, getattr(row, "rsid", None)):
                    if identity:
                        identities.add(identity)
    return ModuleSubjects(
        genes=tuple(genes.values()),
        positions=frozenset(positions | resolved),
        identities=frozenset(identities),
        placed=frozenset(placed),
        genes_unknown=bool(unread & set(MODULE_GENE_TABLES)),
        loci_unknown=bool(unread & set(MODULE_LOCUS_TABLES)),
        resolved_positions=frozenset(resolved),
        _study_rsids=frozenset(study_rsids),
        _study_positions=frozenset(study_positions),
    )
