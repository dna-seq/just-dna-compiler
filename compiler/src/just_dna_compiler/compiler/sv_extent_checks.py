"""`sv_extents.csv` against the `variants.csv` rows it describes (0.15, RM688), and its parquet.

The model refuses everything one row can say wrong by itself (`just_dna_format.sv_extents.SvExtentRow`).
What needs the variant rows is here, run by `validate_spec` and `compile_module` over the same resolved
rows so the two report one sentence:

* **Refused:** a start range that leaves out the start of the variant row the extent describes, for an
  extent row named by rsid alone (a row naming its own start is refused by the model already).
* **Warned:** an extent row whose allele no `variants.csv` row carries at that variant. It describes
  nothing the module matches, which is almost always a typo in the allele or the position.

The parquet carries every authored cell verbatim, which is what `reverse_module` reads back, plus the
`variant_key`, `variant_chrom` and `variant_start` of the one `variants.csv` row the extent describes.
For an rsid-named row that is the position `resolution.csv` gave the variant row. Several distinct rows
(an rsID that resolved to several loci) or none leave the three empty rather than picking one.
"""

from collections.abc import Sequence

import polars as pl
from just_dna_format.findings import CodedWarning
from just_dna_format.keys import key_allele, key_rsid
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import fold_chrom
from just_dna_format.sv_extents import SvExtentRow

from just_dna_compiler.compiler.tables import SV_EXTENTS_CSV, _build_table

#: How many offending rows a sentence names before it stops listing.
_EXAMPLES = 5


def _same_variant(extent: SvExtentRow, variant: VariantRow) -> bool:
    """One variant: the same rsID, or the same contig and start, each compared in its canonical form."""
    if (
        extent.rsid is not None
        and variant.rsid is not None
        and key_rsid(extent.rsid) == key_rsid(variant.rsid)
    ):
        return True
    return (
        extent.chrom is not None
        and extent.start is not None
        and variant.chrom is not None
        and variant.start is not None
        and fold_chrom(extent.chrom) == fold_chrom(variant.chrom)
        and extent.start == variant.start
    )


def _carries(variant: VariantRow, allele: str) -> bool:
    """Does the variant row's `alts` name this allele (case folded, as the key folds it)?"""
    if not variant.alts:
        return False
    wanted = key_allele("allele", allele)
    return any(key_allele("allele", member) == wanted for member in variant.alts.split(","))


def described_variants(extent: SvExtentRow, variants: Sequence[VariantRow]) -> list[VariantRow]:
    """The `variants.csv` rows `extent` describes: the same variant, carrying its allele. In table order."""
    return [
        variant for variant in variants if _same_variant(extent, variant) and _carries(variant, extent.allele)
    ]


def _label(extent: SvExtentRow) -> str:
    where = extent.rsid if extent.rsid is not None else f"{extent.chrom}:{extent.start}"
    return f"{where} {extent.allele}"


def check_sv_extents(
    extents: Sequence[SvExtentRow], variants: Sequence[VariantRow]
) -> tuple[list[str], list[str]]:
    """`(errors, warnings)` for `sv_extents.csv` against the variant rows, in both modes alike."""
    errors: list[str] = []
    orphans: list[str] = []
    for extent in extents:
        described = described_variants(extent, variants)
        if not described:
            orphans.append(_label(extent))
            continue
        if extent.start is None and extent.start_min is not None and extent.start_max is not None:
            outside = sorted(
                {
                    v.start
                    for v in described
                    if v.start is not None and not extent.start_min <= v.start <= extent.start_max
                }
            )
            if outside:
                errors.append(
                    f"{SV_EXTENTS_CSV} {_label(extent)}: the start range {extent.start_min}-{extent.start_max} "
                    f"leaves out the variant row's own start ({', '.join(map(str, outside))})"
                )
    warnings: list[str] = []
    if orphans:
        shown = ", ".join(orphans[:_EXAMPLES]) + (
            f" and {len(orphans) - _EXAMPLES} more" if len(orphans) > _EXAMPLES else ""
        )
        warnings.append(
            CodedWarning(
                "sv_extent_describes_nothing",
                f"{SV_EXTENTS_CSV}: {len(orphans)} row(s) name an allele no variants.csv row carries at that "
                f"variant, so they describe nothing the module matches: {shown}. Check the allele's spelling "
                f"and length against the variant row's alts, and the rsid or chrom + start.",
            )
        )
    return errors, warnings


def sv_extent_frame(
    extents: Sequence[SvExtentRow], variants: Sequence[VariantRow], module_name: str
) -> pl.DataFrame:
    """The `sv_extents.parquet` frame: the authored cells verbatim, then the described variant's key and place."""
    keys: list[str | None] = []
    chroms: list[str | None] = []
    starts: list[int | None] = []
    for extent in extents:
        described = described_variants(extent, variants)
        found_keys = {v.variant_key for v in described if v.variant_key}
        places = {(v.chrom, v.start) for v in described if v.chrom is not None and v.start is not None}
        keys.append(next(iter(found_keys)) if len(found_keys) == 1 else None)
        chrom, start = next(iter(places)) if len(places) == 1 else (None, None)
        chroms.append(chrom)
        starts.append(start)
    return _build_table(extents, SvExtentRow, module_name).with_columns(
        pl.Series("variant_key", keys, dtype=pl.Utf8),
        pl.Series("variant_chrom", chroms, dtype=pl.Utf8),
        pl.Series("variant_start", starts, dtype=pl.Int64),
    )
