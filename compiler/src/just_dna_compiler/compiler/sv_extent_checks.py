"""`sv_extents.csv` against the variant and haplotype rows it describes (RM688, RM751), and its parquet.

The model refuses everything one row can say wrong by itself (`just_dna_format.sv_extents.SvExtentRow`).
What needs the variant rows is here, run by `validate_spec` and `compile_module` over the same resolved
rows so the two report one sentence:

* **Refused:** a start range that leaves out the start of the variant row the extent describes, for an
  extent row matched by rsid, i.e. not stating both `chrom` and `start` (a row placed by the two is refused
  by the model already, against its own start); a lone `start` beside the rsID that equals no start of the
  variant the rsID names, since it places nothing but contradicts the variant, and the remedy (correct or
  delete `start`) is not the range's; a lone `chrom` naming no chromosome of that variant, for the same reason
  under its own code; and two
  extent rows describing one variant row's allele, one named by rsID and one by position, which the key
  `(rsid, chrom, start, allele)` cannot see and which could state opposite `contained_counts`.
* **Warned:** an extent row whose allele no `variants.csv` or `haplotypes.csv` row carries at that variant. It describes
  nothing the module matches, which is almost always a typo in the allele or the position.

The parquet carries every authored cell verbatim, which is what `reverse_module` reads back, plus the
`variant_key`, `variant_chrom` and `variant_start` of the site the extent describes in `variants.csv`,
falling back to `haplotypes.csv` only when no variant row matches. For an rsid-named row that is the
position `resolution.csv` gave the row. Several distinct keys or places within the chosen table
(for example, an rsID that resolved to several loci) or none leave the three empty rather than picking one.
"""

from collections.abc import Sequence

import polars as pl
from just_dna_format.alleles import split_genotype
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.keys import key_allele, key_rsid
from just_dna_format.pgx import HaplotypeRow
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import fold_chrom
from just_dna_format.sv_extents import SvExtentRow

from just_dna_compiler.compiler.tables import SV_EXTENTS_CSV, _build_table
from just_dna_compiler.resolution import _examples

_SiteRow = VariantRow | HaplotypeRow

#: How many offending rows a sentence names before it stops listing.
_EXAMPLES = 5


def _same_variant(extent: SvExtentRow, variant: _SiteRow) -> bool:
    """One variant, each cell compared in its canonical form.

    An extent naming its position is matched by position, and by rsID too when both rows state one: an
    extent stating `rs1` at `2:100` must not describe `rs1`'s row at `2:5000`, or its start range would be
    applied around a place the variant is not. An extent naming an rsID alone is matched by rsID.
    """
    if extent.chrom is not None and extent.start is not None:
        placed = (
            variant.chrom is not None
            and variant.start is not None
            and fold_chrom(extent.chrom) == fold_chrom(variant.chrom)
            and extent.start == variant.start
        )
        if not placed:
            return False
        return extent.rsid is None or variant.rsid is None or key_rsid(extent.rsid) == key_rsid(variant.rsid)
    return (
        extent.rsid is not None
        and variant.rsid is not None
        and key_rsid(extent.rsid) == key_rsid(variant.rsid)
    )


def _carries(variant: _SiteRow, allele: str) -> bool:
    """Does the variant row name this allele, in `alts`, its `genotype` or its `effect_allele`?

    Case folded, as the key folds it. `alts` alone is not enough: an rsID-named row may leave it empty and
    state the structural allele only in the genotype it is about.
    """
    wanted = key_allele("allele", allele)
    if isinstance(variant, HaplotypeRow):
        # Its filled alts describe the whole locus. Only allele defines this haplotype.
        return key_allele("allele", variant.allele) == wanted
    members = [
        *(variant.alts or "").split(","),
        *split_genotype(variant.genotype),
        variant.effect_allele or "",
    ]
    return any(member and key_allele("allele", member) == wanted for member in members)


def described_variants(
    extent: SvExtentRow, variants: Sequence[VariantRow], *, haplotypes: Sequence[HaplotypeRow] = ()
) -> list[_SiteRow]:
    """The rows naming this site and allele, variants first, in each table's order."""
    rows: list[_SiteRow] = [*variants, *haplotypes]
    return [row for row in rows if _same_variant(extent, row) and _carries(row, extent.allele)]


def _label(extent: SvExtentRow) -> str:
    where = extent.rsid if extent.rsid is not None else f"{extent.chrom}:{extent.start}"
    return f"{where} {extent.allele}"


def check_sv_extents(
    extents: Sequence[SvExtentRow], variants: Sequence[VariantRow], *, haplotypes: Sequence[HaplotypeRow] = ()
) -> tuple[list[str], list[str]]:
    """`(errors, warnings)` for `sv_extents.csv` against the variant rows, in both modes alike."""
    errors: list[str] = []
    orphans: list[str] = []
    #: (the described variant row, by identity; the allele key) -> the extent row that first described it.
    first_by_allele: dict[tuple[int, str], SvExtentRow] = {}
    for extent in extents:
        described = described_variants(extent, variants, haplotypes=haplotypes)
        if not described:
            orphans.append(_label(extent))
            continue
        wanted = key_allele("allele", extent.allele)
        for variant in described:
            earlier = first_by_allele.setdefault((id(variant), wanted), extent)
            if earlier is not extent:
                # One variant row's allele named twice, once by rsID and once by position: a duplicate key
                # the key itself cannot see, cleared as every duplicate key is, by keeping one row.
                errors.append(
                    CodedError(
                        "duplicate_row_key",
                        f"{SV_EXTENTS_CSV} {_label(extent)}: describes the same variant row and allele as "
                        f"{_label(earlier)}; state one extent per allele",
                    )
                )
                break
        # Matched by rsID whenever the row does not name both `chrom` and `start` (`_same_variant`), so a
        # lone `start` beside the rsID is not a placement and the range is held to the described starts too.
        by_rsid = extent.chrom is None or extent.start is None
        # An rsID that resolved to several loci describes one of them: refuse only when the cell agrees with
        # none of the described starts. With no described start (an unplaced variant row) nothing can be held,
        # so nothing is refused. Which locus it is stays withheld in the parquet.
        starts = sorted({v.start for v in described if v.start is not None})
        if by_rsid and extent.start is not None and starts and extent.start not in starts:
            errors.append(
                CodedError(
                    "sv_extent_start_contradicts_variant",
                    f"{SV_EXTENTS_CSV} {_label(extent)}: its start {extent.start} is no start of the variant "
                    f"its rsid names ({', '.join(map(str, starts))}); correct start or leave it empty",
                )
            )
        # The same reading for a lone `chrom` (the pm's ruling, 655038927): a contig none of the described rows
        # sits on is a wrong cell, under its own code since its remedy is that cell. Compared folded, so `chr2`
        # agrees with `2`; any locus of a multi-locus rsID agrees; an unplaced variant row holds nothing.
        chroms = {
            key: v.chrom
            for v in described
            if v.chrom is not None and (key := fold_chrom(v.chrom)) is not None
        }
        if by_rsid and extent.chrom is not None and chroms and fold_chrom(extent.chrom) not in chroms:
            named = ", ".join(chroms[key] for key in sorted(chroms))
            errors.append(
                CodedError(
                    "sv_extent_chrom_contradicts_variant",
                    f"{SV_EXTENTS_CSV} {_label(extent)}: its chrom {extent.chrom} is no chromosome of the variant "
                    f"its rsid names ({named}); correct chrom or leave it empty",
                )
            )
        low, high = extent.start_min, extent.start_max
        if (
            by_rsid
            and low is not None
            and high is not None
            and starts
            and not any(low <= v <= high for v in starts)
        ):
            errors.append(
                CodedError(
                    "sv_extent_start_outside_range",
                    f"{SV_EXTENTS_CSV} {_label(extent)}: the start range {low}-{high} "
                    f"leaves out the variant row's own start ({', '.join(map(str, starts))})",
                )
            )
    warnings: list[str] = []
    if orphans:
        shown = _examples(orphans, limit=_EXAMPLES)
        warnings.append(
            CodedWarning(
                "sv_extent_describes_nothing",
                f"{SV_EXTENTS_CSV}: {len(orphans)} row(s) name an allele no variants.csv or haplotypes.csv "
                f"row carries at that variant, so they describe nothing the module matches: {shown}. "
                "Check the allele's spelling and length against the variant's alts, genotype or effect_allele "
                "or the haplotype's allele, and the rsid or chrom + start.",
            )
        )
    return errors, warnings


def sv_extent_frame(
    extents: Sequence[SvExtentRow],
    variants: Sequence[VariantRow],
    module_name: str,
    *,
    haplotypes: Sequence[HaplotypeRow] = (),
) -> pl.DataFrame:
    """The `sv_extents.parquet` frame: the authored cells verbatim, then the described variant's key and place."""
    keys: list[str | None] = []
    chroms: list[str | None] = []
    starts: list[int | None] = []
    for extent in extents:
        # Keep the 0.15 variant join even if a haplotype spells its key differently (no ALT)
        # or places the same rsID elsewhere. Fall back only on no match, never on ambiguity.
        described = described_variants(extent, variants)
        if not described:
            described = described_variants(extent, (), haplotypes=haplotypes)
        found_keys = {v.variant_key for v in described if v.variant_key}
        places = {(v.chrom, v.start) for v in described if v.chrom is not None and v.start is not None}
        # Several distinct keys or places in that table leave all three empty together:
        # a key kept beside a withheld place (one rsID resolved to two loci) would claim the extent
        # describes one row. Repeated definitions at one site agree.
        if len(found_keys) > 1 or len(places) > 1:
            found_keys, places = set(), set()
        keys.append(next(iter(found_keys)) if found_keys else None)
        chrom, start = next(iter(places)) if places else (None, None)
        chroms.append(chrom)
        starts.append(start)
    return _build_table(extents, SvExtentRow, module_name).with_columns(
        pl.Series("variant_key", keys, dtype=pl.Utf8),
        pl.Series("variant_chrom", chroms, dtype=pl.Utf8),
        pl.Series("variant_start", starts, dtype=pl.Int64),
    )
