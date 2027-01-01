"""The subjects a run asks about: `collect_subjects` over every table that names a variant, the
authored-pair check, and the pseudoautosomal representative (RM260 split this out of the former
single-file `enrich.py`).
"""

import logging
import re
from collections.abc import Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, replace
from pathlib import Path

from just_dna_compiler.compiler import META_CSV, load_csv_rows, load_spec_variants
from just_dna_compiler.compiler.subjects import (
    MODULE_LOCUS_TABLES,
    RESOLUTION_SUBJECT_KEYS,
    identity_placements,
)
from just_dna_compiler.resolution import names_locus
from just_dna_format.base import derive_variant_key
from just_dna_format.binning import HeteroplasmyRow
from just_dna_format.keys import KeyAllele, KeyVariant, key_allele, key_variant
from just_dna_format.meta import MetaRow, parse_members
from just_dna_format.pgx import HaplotypeOpenPositionRow, HaplotypeRow, PharmVariantRow
from just_dna_format.resolution import ResolutionRow, authored_coordinate_key
from just_dna_format.scoring import ModelTermRow
from just_dna_format.spec import StudyRow, VariantRow
from just_dna_format.vrs import normalize_chrom, par_partner

from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.enrich.outcome import EnrichmentError
from just_dna_enricher.events import Mint, ReadWindow, no_mint
from just_dna_enricher.licensing import overlaid_input_rows
from just_dna_enricher.resolver import PairCheck, check_rsid_coordinates
from just_dna_enricher.sequences import ResolvedLocus

logger = logging.getLogger(__name__)

#: Every table whose rows `collect_subjects` admits as resolution subjects, in its precedence order. Each
#: writes `resolution.csv` rows, so each must be a table `reverse_module` rebuilds those rows from
#: (`just_dna_compiler.compiler.reverse.RESOLUTION_SOURCE_TABLES`), or `compile → reverse → compile`
#: loses them (RM331's proxy did). Asserted equal to the `Subject(...)` origins below by an AST walk.
# Collection visits the positional kinds in the opposite order to parquet materialization,
# between variants and study proxies. Keep that precedence in the public tuple.
_variant_table, *_positional_tables, _proxy_table = RESOLUTION_SUBJECT_KEYS
SUBJECT_TABLES: tuple[str, ...] = (_variant_table, *reversed(_positional_tables), _proxy_table)


@dataclass(frozen=True)
class Subject:
    """One row asking for a coordinate, normalized across the tables allowed to ask.

    Resolution used to read `variants.csv` alone, so a PGx module — which by design carries **no**
    `variants.csv` (one CSV = one concern) — enriched to an empty `resolution.csv` and shipped with no
    coordinates at all. The chain itself was never variant-specific; only its input was. Normalizing
    to a subject lets `pharm_variants.csv` and `haplotypes.csv` through the *unchanged* resolver,
    caches, ordering and back-fill.

    `constraint` is whatever the row knows about which alleles must be present at the locus, fed to
    the shared `hosting_verdict` predicate so a one-to-many rsID drops the loci the row cannot be
    about (and reports, rather than drops, the ones it cannot decide):

    - a `VariantRow`/`PharmVariantRow` supplies its **genotype** (`C/T`);
    - a `HaplotypeRow` supplies its single defining **allele** (`G`) — the same membership question
      asked of one allele instead of two, which is why it reuses the same predicate rather than a
      parallel one;
    - `None` (a `PharmVariantRow` with no authored genotype) constrains nothing and keeps every locus.
    """

    variant_key: str
    rsid: str | None
    chrom: str | None
    start: int | None
    ref: str | None
    alts: str | None
    constraint: str | None
    origin: str


def _subject_of_variant(v: VariantRow, genome_build: str = "GRCh38") -> Subject:
    """The subject a `variants.csv` row asks about, keyed on the identity it already carries.

    `variant_key` is always set (`_freeze_identity` is a model validator) and `enrich` re-stamps it for
    the module's build before this runs, so the fallback is belt-and-braces — and it takes `genome_build`
    anyway, because a fallback that mints a GRCh38 id on a GRCh37 module would be wrong in exactly the
    way this whole path was.
    """
    key = v.variant_key or derive_variant_key(v.rsid, v.chrom, v.start, v.ref, v.alts, build=genome_build)
    return Subject(key, v.rsid, v.chrom, v.start, v.ref, v.alts, v.genotype, "variants.csv")


def collect_subjects(
    spec_dir: Path,
    variants: list[VariantRow],
    genome_build: str = "GRCh38",
    *,
    include_study_proxies: bool = True,
) -> list[Subject]:
    """Every row in the spec that needs a coordinate, `variants.csv` first, deduped by `variant_key`.

    Order and precedence are load-bearing. `variants.csv` goes first so that when the same variant is
    named by two tables, the SNP row wins — it is the only one carrying `alts`, which is a resolution
    *fact* and therefore decides the compiled bytes. Letting a PGx row win would move an already
    compiled module's `artifact.digest`, the same hazard the link ordering in the chain below exists
    to avoid. Within that, first occurrence wins, so the emitted order is the authored order.

    The PGx tables key **without** `alts`: a pharm annotation or a haplotype junction matches a
    variant at `chrom:start:ref` regardless of allele. Mixing that up would mint a VRS allele id for a
    row that never named an allele. `heteroplasmy.csv` is the exception and keys *with* `alts`,
    because its own `variant_key` does — see the block below.

    All three tables carry `variant_key` as a **stamped field** since 0.6 (RM43) — it was a property
    on two of them and absent from `HaplotypeRow` entirely, which is why the block below derives one
    inline. The stamped value is the same expression, frozen at load from the authored columns, so
    nothing here changes; and `PharmVariantRow.alts`, added by the same item, is deliberately not read
    here because it is compiler-filled data rather than an authored fact.

    **A study's LD proxy is a subject too, last** (RM331, 0.8). `StudyRow.proxy_rsid` names the variant a
    study measured in place of the row's lead, and the compiler checks the row's `effect_allele` against
    the proxy's resolved alleles — which exist only if this asks for them. A proxy is usually not a
    module variant, so it is admitted here, after every table above: one that is also a module variant
    keeps that row's subject, and the precedence above is untouched. It carries no `constraint`: the
    compile check is what judges the allele, and filtering loci by it here would drop the very loci that
    check needs. `include_study_proxies=False` is for a pass about the module's own variants (the GWAS
    Catalog pass), which a proxy is not. The study rows themselves stay out, as before: a study row
    *references* a variant the module already carries.

    **An invalid study row does not stop the run**, unlike the tables above. Those are coordinate
    sources, so a run that cannot read one has nothing honest to resolve; `studies.csv` only adds
    proxies. Its valid rows' proxies are asked for and the rest are named in one warning — the compile
    refuses those rows anyway, and `validate` names each.
    """
    return _deduplicated(
        _subject_rows(spec_dir, variants, genome_build, include_study_proxies=include_study_proxies)
    )


def _subject_rows(
    spec_dir: Path,
    variants: list[VariantRow],
    genome_build: str,
    *,
    include_study_proxies: bool = True,
    recorded_rows: Sequence[ResolutionRow] = (),
    alt_claims: dict[KeyVariant, dict[str, Subject]] | None = None,
    mirror_rows: list[Subject] | None = None,
) -> list[Subject]:
    """Keep every allele statement until the authored site has been read (RM601)."""
    subjects: list[Subject] = [_subject_of_variant(v, genome_build) for v in variants]

    # A scoring term (RM542, 0.12) asks like a haplotype: its key carries no allele, so the subject
    # carries none, and its counted `effect_allele` is the constraint, the allele the compile's
    # membership check judges (`resolution._stated_allele`). A constant names no locus and asks nothing.
    # Keep authored ALTs just until the verdict claims are collected below (RM783).
    terms_path = spec_dir / "model_terms.csv"
    if terms_path.exists():
        rows, errors, _ = load_csv_rows(terms_path, ModelTermRow, "model_terms.csv")
        if errors:
            raise EnrichmentError(f"model_terms.csv is invalid: {errors[0]}")
        subjects.extend(
            Subject(
                r.variant_key,
                r.rsid,
                r.chrom,
                r.start,
                r.ref,
                alts=r.alts,
                constraint=r.effect_allele,
                origin="model_terms.csv",
            )
            for r in rows
            if names_locus(r) and r.variant_key
        )

    pharm_path = spec_dir / "pharm_variants.csv"
    if pharm_path.exists():
        pharm_rows, errors, _ = load_csv_rows(pharm_path, PharmVariantRow, "pharm_variants.csv")
        if errors:
            raise EnrichmentError(f"pharm_variants.csv is invalid: {errors[0]}")
        subjects.extend(
            Subject(
                r.variant_key or derive_variant_key(r.rsid, r.chrom, r.start, r.ref),
                r.rsid,
                r.chrom,
                r.start,
                r.ref,
                None,
                r.genotype,
                "pharm_variants.csv",
            )
            for r in pharm_rows
        )

    hap_path = spec_dir / "haplotypes.csv"
    if hap_path.exists():
        hap_rows, errors, _ = load_csv_rows(hap_path, HaplotypeRow, "haplotypes.csv")
        if errors:
            raise EnrichmentError(f"haplotypes.csv is invalid: {errors[0]}")
        subjects.extend(
            Subject(
                derive_variant_key(r.rsid, r.chrom, r.start, r.ref),
                r.rsid,
                r.chrom,
                r.start,
                r.ref,
                None,
                r.allele,
                "haplotypes.csv",
            )
            for r in hap_rows
        )

    # RM669 (0.14): a haplotype's open positions ask like its defining rows, keyed by place without an
    # allele, so an rsID-only row gets the coordinate the compile fills from `resolution.csv`. The
    # constraint is `None`: an open position lets several bases fit, so no one of them may pick a locus
    # out of a one-to-many rsID, the reading a heteroplasmy band gets below.
    open_path = spec_dir / "haplotype_open_positions.csv"
    if open_path.exists():
        open_rows, errors, _ = load_csv_rows(
            open_path, HaplotypeOpenPositionRow, "haplotype_open_positions.csv"
        )
        if errors:
            raise EnrichmentError(f"haplotype_open_positions.csv is invalid: {errors[0]}")
        subjects.extend(
            Subject(
                derive_variant_key(r.rsid, r.chrom, r.start, r.ref),
                r.rsid,
                r.chrom,
                r.start,
                r.ref,
                None,
                None,
                "haplotype_open_positions.csv",
            )
            for r in open_rows
        )

    # `heteroplasmy.csv` is the third table that can ask, and it was left out of the 0.5 round for no
    # reason anyone recorded: its coordinates are optional exactly like the PGx ones, so an
    # rsid-authored heteroplasmy module resolved to nothing and the compiler's positional-joinability
    # warning would have named a gap no tool could close.
    #
    # Two differences from the blocks above, both load-bearing. It **passes `alts`**, because
    # `HeteroplasmyRow.variant_key` mints one the same way `VariantRow` does (verified equal for both
    # the rsid and the coordinate shape), and a subject whose key carries an allele must carry the
    # allele. That makes the key **build-dependent**, so the load takes `genome_build` — the RM36
    # trap, and the reason the two blocks above rightly do not. Its `constraint` is `None`: a
    # heteroplasmy row is a measurement band over a locus, not a claim about a genotype, so it
    # constrains no locus out of a one-to-many expansion.
    het_path = spec_dir / "heteroplasmy.csv"
    if het_path.exists():
        het_rows, errors, _ = load_csv_rows(
            het_path, HeteroplasmyRow, "heteroplasmy.csv", genome_build=genome_build
        )
        if errors:
            raise EnrichmentError(f"heteroplasmy.csv is invalid: {errors[0]}")
        subjects.extend(
            Subject(
                r.variant_key
                or derive_variant_key(r.rsid, r.chrom, r.start, r.ref, r.alts, build=genome_build),
                r.rsid,
                r.chrom,
                r.start,
                r.ref,
                r.alts,
                None,
                "heteroplasmy.csv",
            )
            for r in het_rows
        )

    studies_path = spec_dir / "studies.csv"
    if include_study_proxies and studies_path.exists():
        study_rows, errors, _ = load_csv_rows(studies_path, StudyRow, "studies.csv")
        if errors:
            logger.warning(
                "studies.csv has %d invalid row(s), and any LD proxy on them is not asked for (first: %s); "
                "`just-dna-compiler validate` names each.",
                len(errors),
                errors[0],
            )
        # Only the rewrite supplies the raw merge baseline. Keep each key the compiler's
        # study join consults (RM578), even when only a study names it (RM602). Placement
        # reads the overlay, but the rewrite must retain the original rows: an update
        # needs its target on the next lap. A lead without a placement still asks for
        # nothing, and an insert alone starts no new lookup. Other passes keep their
        # proxy-only study scope, and a subject already admitted above retains its
        # allele constraint.
        if recorded_rows and study_rows:
            recorded_keys = {key_variant(row.variant_key) for row in recorded_rows}
            table: dict[str, list[ResolutionRow]] = {}
            for row in overlaid_input_rows(
                spec_dir, "resolution.csv", list(recorded_rows), error=EnrichmentError
            ):
                table.setdefault(key_variant(row.variant_key), []).append(row)
            subjects.extend(
                Subject(key, r.rsid, r.chrom, r.start, r.ref, None, None, "studies.csv")
                for r in study_rows
                if r.variant_key is not None
                and (key := key_variant(r.variant_key)) in recorded_keys
                and identity_placements(r, table, genome_build)
            )
        subjects.extend(
            Subject(r.proxy_rsid, r.proxy_rsid, None, None, None, None, None, "studies.csv")
            for r in study_rows
            if r.proxy_rsid is not None
        )

    # The mirror decision needs every term's authored ALTs before the
    # lookup drops them below. A study references a subject, it does not
    # define a module locus (the same roster as the compiler's vote).
    if mirror_rows is not None:
        mirror_rows.extend(row for row in subjects if row.origin in MODULE_LOCUS_TABLES)

    # Keep distinct verdict claims in authored order before deduplication. A blank first row
    # still supplies the hosting constraint but must never displace a stated list in the judgement.
    for index, subject in enumerate(subjects):
        if not subject.alts:
            continue
        if alt_claims is not None and subject.rsid:
            claim = authored_coordinate_key(subject.chrom, subject.start, subject.ref, alts=subject.alts)
            alt_claims.setdefault(key_variant(subject.variant_key), {}).setdefault(claim, subject)
        if subject.origin == "model_terms.csv":
            subjects[index] = replace(subject, alts=None)
    return subjects


def _deduplicated(subjects: Sequence[Subject]) -> list[Subject]:
    deduped: dict[str, Subject] = {}
    for s in subjects:
        deduped.setdefault(s.variant_key, s)
    return list(deduped.values())


def _haplotype_alts(subjects: Sequence[Subject]) -> dict[KeyVariant, str]:
    """Collect coordinate-only claims without changing the site key or the rsID lookup (RM601)."""
    sites: dict[KeyVariant, set[KeyAllele]] = {}
    for row in subjects:
        if row.origin != "haplotypes.csv" or row.rsid is not None or not row.ref or not row.constraint:
            continue
        allele = key_allele("allele", row.constraint)
        if allele != key_allele("ref", row.ref):
            sites.setdefault(key_variant(row.variant_key), set()).add(allele)
    return {key: ",".join(sorted(alleles)) for key, alleles in sites.items()}


def study_proxy_rsids(spec_dir: Path) -> frozenset[str]:
    """The rsIDs this module asks about ONLY as a study's LD proxy (RM331, 0.8).

    `collect_subjects` admits a proxy last and dedupes, so a subject still carrying the `studies.csv`
    origin is one no table naming a module variant asked for. Its `resolution.csv` row exists for the
    compiler's allele check alone, so `module_resolution_rows` leaves it out of what a pass asks about. A
    proxy's rows are keyed by the rsID itself (an rsID subject's `variant_key`), so a filter on
    `variant_key` never drops a coordinate-authored module variant whose back-filled `rsid` is the same.
    """
    variants, _errors, _warnings = load_spec_variants(spec_dir)
    subjects = collect_subjects(spec_dir, variants, spec_genome_build(spec_dir))
    return _proxy_rsids(subjects)


def _proxy_rsids(subjects: Sequence[Subject]) -> frozenset[str]:
    return frozenset(s.rsid for s in subjects if s.origin == _proxy_table and s.rsid)


def module_resolution_rows(spec_dir: Path, rows: Sequence[ResolutionRow]) -> list[ResolutionRow]:
    """The `resolution.csv` rows that place one of the module's own variants, in the order given.

    **For a pass that asks a source about each row** (`frequencies`, `assertions`, `opentargets`). Two
    kinds of row are in the table and are no locus of the module: a study's LD proxy (`study_proxy_rsids`,
    RM331), and a row of a variant no table names any more, which `enrich` keeps when a person placed it
    (RM569). Asking about either spends a request and writes a fact row the compile reports as
    `derived_row_orphan`. `enrich` and the validator both name the second kind, so a pass says nothing.

    A row is the module's when its `variant_key` or its `rsid` is one a subject carries: the validator's
    rule (`ModuleSubjects.carries`) and `enrich`'s (`_leftovers`), and a test holds this one to the first.

    **Withheld when the module's variants are not known**: a `variants.csv` row that did not load names a
    variant nobody can read, and a module naming none leaves nothing to compare with. Every row but a
    proxy's is then asked about, as the compiler's own orphan checks withhold (`loci_unknown`). The other
    tables need no such arm, because `collect_subjects` raises on an invalid row of theirs.

    Not for a lookup: a reader that only finds a coordinate in the table reads all of it, since a hand
    placement is there to be found (a Catalog score term is no subject, `model_frequencies`).
    """
    variants, errors, _warnings = load_spec_variants(spec_dir)
    subjects = collect_subjects(spec_dir, variants, spec_genome_build(spec_dir))
    named = {name for s in subjects if s.origin != _proxy_table for name in (s.variant_key, s.rsid) if name}
    # An absent variants.csv is an error to the loader and an ordinary PGx module here.
    unreadable = bool(errors) and (Path(spec_dir) / _variant_table).exists()
    if unreadable or not named:
        proxies = _proxy_rsids(subjects)
        return [row for row in rows if row.variant_key not in proxies]
    return [row for row in rows if row.variant_key in named or row.rsid in named]


#: An rsID as a member condition writes it: the stamped `variant_key` of an rsID-authored row is the rsID.
_RSID_VALUE: re.Pattern[str] = re.compile(r"^rs\d+$")


def meta_member_rsids(spec_dir: Path) -> list[str]:
    """Every rsID a `meta.csv` member names, sorted and de-duplicated (0.8, PT2 §5 B1 step 5).

    Read off the `variant_key=` and `rsid=` conditions whose value is an rsID. These are **asked, never
    resolved**: the currency pass puts them to dbSNP beside the rows `resolution.csv` carries, so one
    variant written under two keys (IL6R's rs8192284, merged into rs2228145) is caught where NCBI is
    the oracle, and no row is written for an id the module does not carry.
    """
    path = Path(spec_dir) / META_CSV
    if not path.is_file():
        return []
    rows, errors, _ = load_csv_rows(path, MetaRow, META_CSV)
    if errors:
        raise EnrichmentError(f"{META_CSV} is invalid: {errors[0]}")
    named = {
        value
        for row in rows
        for member in parse_members(row.members)
        for column, value in member.conditions
        if column in ("variant_key", "rsid") and _RSID_VALUE.match(value)
    }
    return sorted(named)


def _authored_alt(v: Subject) -> str | None:
    """The single authored ALT for allele-aware reverse resolution, or None when absent or
    multi-allelic (fall back to position/ref-level matching, which may resolve as ambiguous)."""
    if v.alts and "," not in v.alts:
        return v.alts
    return None


# The aggregation rule for a record's `detail` — `verification.DETAIL_LIMIT` / `verification.examples`.
# It moved there when `identifiers` became the second attesting pass that wanted it (RM72): a
# formatting rule with two copies has one that is about to be wrong.


def _check_authored_pairs(
    pairs: Sequence[tuple[str, str | None, int | None, str | None]],
    rsid_loci: Mapping[str, Sequence[ResolvedLocus]],
    *,
    genome_build: str,
    reference: Path | None,
    offline: bool,
    unusable: bool = False,
    answered: AbstractSet[tuple[str, str]] = frozenset(),
    mint: Mint = no_mint,
    read_window: ReadWindow | None = None,
) -> PairCheck:
    """The rsid↔coordinate pass, with the reason it did not run when it did not (RM45).

    The comparison itself is `resolver.check_rsid_coordinates`; what lives here is the ladder that
    decides whether it could be put at all, because only the caller knows the module's build and
    whether a snapshot was ever opened. Five ways it does not run, and each is a different sentence:

    * **`nothing_to_check`** — the module authors no pair, which is exactly what that member means: no
      row this check applies to. **Tested first**, ahead of the build, because a module with no pair
      has no assembly question to answer either, and answering `unsupported` there would describe a
      claim the module never made.
    * **`unsupported`** — coordinate resolution is GRCh38-bound (RM15), so every link was gated off
      and there is nothing this tier could compare the pair against. A permanent limit, not a
      connectivity one, which is why it outranks the two below: a GRCh37 module run offline satisfies
      both, and reporting `offline` would promise that a re-run with egress answers it.
    * **`offline` / `no_reference`** — no snapshot was opened. Offline that is cleared by egress (the
      run would have provisioned one); online it is a provisioning failure, which egress will not fix.
      A snapshot that is present and will not answer (`unusable`) is `no_reference` too — it is not a
      connectivity problem, and the log names the file.
    * **`no_reference` again, for a snapshot that carries none of the pairs, or can settle none.** Zero
      comparisons is not `ran(0, 0)`: a record saying a check ran over nothing reads as a clean bill,
      which is F4 in this same batch. What it could not place, and what it could not decide, are named
      in the record's detail either way.
    """
    if not pairs:
        return PairCheck(not_checked="nothing_to_check")
    if genome_build != "GRCh38":
        return PairCheck(not_checked="unsupported")
    if reference is None or unusable:
        no_snapshot = "offline" if offline and not unusable else "no_reference"
        return PairCheck(not_checked=no_snapshot)
    # The reference reaches the comparison (RM375): an indel authored at another anchor of its repeat
    # is the same event, and only a read can say so.
    check = check_rsid_coordinates(pairs, rsid_loci, answered, mint=mint, read_window=read_window)
    if check.subjects == 0:
        return PairCheck(unknown=check.unknown, undecided=check.undecided, not_checked="no_reference")
    return check


def _locus_alleles(locus: ResolvedLocus) -> tuple[str, frozenset[str]]:
    """A locus's alleles in a comparable form: `(ref, {alts})`, order- and whitespace-insensitive."""
    alts = str(locus.get("alts") or "")
    return str(locus.get("ref") or ""), frozenset(a.strip() for a in alts.split(",") if a.strip())


def select_par_representative(
    loci: list[ResolvedLocus], *, build: str = "GRCh38"
) -> tuple[list[ResolvedLocus], list[ResolvedLocus]]:
    """Split a one-to-many expansion into `(kept, y_par_twins)`, preferring the X spelling.

    A pseudoautosomal locus is **one place on two contigs** — PAR1 and PAR2 are the stretches X and Y
    share, so dbSNP maps one rsID to both and the expansion emits two rows for one finding. Probed
    2026-08-04, every annotation source places PAR annotation on **X** and only the coordinate resolver
    disagrees: ClinVar has zero records in either PAR on Y (all 677 of its Y records lie outside the
    PARs), gnomAD v4 excludes the Y PAR from its callset outright (X PAR1 640000-641500 serves 880
    variants, the same interval on Y serves none), and the ClinGen Allele Registry does mint a Y allele
    id but leaves the record a stub — a dbSNP cross-reference and nothing else, no ClinVar, no gnomAD,
    and a title that degrades to the bare genomic HGVS. Standard GRCh38 analysis sets then hard-mask the
    Y PAR, so the Y row cannot match a call either.

    So keeping it records **the sources' own convention**, not the consumer's analysis set — which is
    the distinction that makes this the enricher's decision to take (Principle 2: this is the only tier
    permitted to hold a source convention). The caller keeps both with `keep_par_twin`.

    This **selects; it does not repair** — the same contract as the allele-aware `hosting_verdict`
    filter beside it. Every authored value is untouched, and the caller reports what was left out.

    Two things it deliberately will not do:

    * **Fuse on geometry alone.** A Y locus is dropped only when its `par_partner` X position is present
      *and* carries the same `ref`/`alts`. Partner coordinates say "same place"; they do not say "same
      variant", and a same-place different-allele pair is a real finding rather than a duplicate — so it
      is kept, and both rows survive.
    * **Judge a gene.** The verdict is per locus, because a real gene can straddle a PAR boundary: **XG**
      runs out of PAR1 (X:2,751,798-2,816,500 crosses the boundary at 2,781,479) and **SPRY3** runs into
      PAR2 (X:155,612,298-155,782,459 crosses 155,701,383). Any module- or gene-scoped policy would be
      wrong for half of either one.
    """
    by_place: dict[tuple[str, int, str, frozenset[str]], ResolvedLocus] = {}
    for locus in loci:
        chrom, start = normalize_chrom(locus.get("chrom")), locus.get("start")
        if chrom is None or start is None:
            continue
        ref, alts = _locus_alleles(locus)
        by_place[(chrom, int(start), ref, alts)] = locus

    kept: list[ResolvedLocus] = []
    twins: list[ResolvedLocus] = []
    for locus in loci:
        chrom, start = normalize_chrom(locus.get("chrom")), locus.get("start")
        partner = par_partner(chrom, int(start), build=build) if chrom == "Y" and start is not None else None
        ref, alts = _locus_alleles(locus)
        if partner is not None and (partner[0], partner[1], ref, alts) in by_place:
            twins.append(locus)
        else:
            kept.append(locus)
    return kept, twins
