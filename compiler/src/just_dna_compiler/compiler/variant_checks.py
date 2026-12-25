"""Checks over `variants.csv` itself and over the genome build: cross-row validation, the build
restamp, contig ploidy, and the coordinate-on-build check every positional table shares.
"""

from collections.abc import Iterable
from typing import NamedTuple

from just_dna_format.base import ConclusionRegisters, derive_variant_key
from just_dna_format.findings import CodedError, CodedWarning
from just_dna_format.keys import RowKey, row_key
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import ASSEMBLIES, ASSEMBLY_CONTIGS, fold_chrom
from just_dna_format.vrs import (
    builds_containing_position,
    contig_length,
    in_pseudoautosomal_region,
    sole_build_naming_contig,
)
from pydantic import BaseModel

from just_dna_compiler.compiler.table_checks import _examples
from just_dna_compiler.conclusion import ConclusionMismatch, conclusion_genotype_mismatches
from just_dna_compiler.resolution import _chrom, _start

# ── Conclusion text against its own genotype (RM308) ────────────────────────────


def _check_conclusion_genotypes(variants: list[VariantRow]) -> list[str]:
    """A conclusion naming another genotype at its locus and never its own row's (RM308).

    RM279's rule (`conclusion.conclusion_genotype_mismatches`), which until 0.8 ran only on the
    authoring surface (`hint`, `lint_rows`): the compile half needed a new warning code, and that is a
    minor. So a module nobody linted compiled green under `--strict` with a swapped pair.

    **Aggregated by register and reason** (RM474), because the fix differs. Rows that name each other
    in the same register are a swapped pair, and the repair is to exchange two conclusions.
    A row naming a neighbour that does not
    name it back carries text copied from that neighbour, and the repair is to rewrite one. A warning
    in both modes: ten of ten real over one corpus is a measurement, not a licence to refuse. It reports
    and never repairs, since the conclusion may be right and the genotype wrong
    (`@refutation-withholds`).

    Here only, in the pre-flight: it reads authored text and genotypes, which resolution never changes,
    and `compile_module` inherits the finding through `validation.warnings`.
    """
    by_register: dict[str, dict[int, ConclusionMismatch]] = {}
    for hit in conclusion_genotype_mismatches(variants):
        by_register.setdefault(hit.register, {})[hit.row] = hit

    findings: list[str] = []
    for register, by_row in by_register.items():
        swapped: list[str] = []
        copied: list[str] = []
        for index, hit in by_row.items():
            row = variants[index]
            locus = row.rsid or f"{row.chrom}:{row.start}"
            named = ", ".join("/".join(pair) for pair in hit.named)
            example = f"{locus} {row.genotype} names {named}"
            if any(j in by_row and index in by_row[j].named_rows for j in hit.named_rows):
                swapped.append(example)
            else:
                copied.append(example)
        if swapped:
            findings.append(
                CodedWarning(
                    "conclusion_names_other_genotype",
                    f"{len(swapped)} variants.csv row(s) carry a conclusion that names another genotype at "
                    f"the locus and never the row's own, and the rows name each other, so two conclusions "
                    f"look swapped: {_examples(swapped)}. Check which text belongs "
                    f"to which genotype; nothing here is changed. Register: {register}.",
                )
            )
        if copied:
            findings.append(
                CodedWarning(
                    "conclusion_names_other_genotype",
                    f"{len(copied)} variants.csv row(s) carry a conclusion that names another genotype at "
                    f"the locus and never the row's own, as if copied from that row: "
                    f"{_examples(copied)}. Check that the text belongs to this "
                    f"genotype; nothing here is changed. Register: {register}.",
                )
            )
    return findings


# ── Cross-row validation ───────────────────────────────────────────────────────


def _cross_validate_variants(variants: list[VariantRow]) -> tuple[list[str], list[str]]:
    """Validate consistency across variant rows. Returns (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    # Only compare rows that actually carry a position. A key seen once with a position and again
    # without one (e.g. an rsid authored with coords on the het row but not the hom row, or a row
    # awaiting resolution) is NOT a conflict — comparing `(None, None)` against a real position was a
    # false positive. Two *positioned* rows for one key that disagree are still an error.
    key_positions: dict[str | None, tuple[str, int]] = {}
    # `ref` is checked separately from the position because a VA-derived key (0.5) addresses the
    # *place and the alt* — the reference base at a position is a fact of the genome, so VRS does not
    # encode it. That is correct VRS semantics but it drops a guarantee the old `chrom:start:ref:alts`
    # key gave for free: two rows at one position claiming different reference bases used to be two
    # keys, and now they are one. Exactly one of them can be right, so catching it here keeps the
    # authored-typo diagnosis the switch would otherwise have lost.
    key_refs: dict[str | None, str] = {}
    for row in variants:
        if row.chrom is None or row.start is None:
            continue
        key = row.variant_key
        pos = (row.chrom, row.start)
        if key in key_positions:
            if key_positions[key] != pos:
                errors.append(
                    CodedError(
                        "variant_position_inconsistent",
                        f"Inconsistent positions for {key}: {key_positions[key]} vs {pos}",
                    )
                )
        else:
            key_positions[key] = pos
        if row.ref is not None:
            if key in key_refs:
                if key_refs[key] != row.ref:
                    errors.append(
                        CodedError(
                            "variant_ref_inconsistent",
                            f"Inconsistent reference allele for {key}: {key_refs[key]!r} vs {row.ref!r} "
                            f"at {row.chrom}:{row.start} — the reference base at a position is a single "
                            f"fact, so at most one of these is correct",
                        )
                    )
            else:
                key_refs[key] = row.ref

    seen_keys: set[tuple[str | None, str]] = set()
    # D9 (RM543): `variants.csv` predates 0.8, so its refusal keys the stored cells (P3) and a genotype written
    # `a/g` beside `A/G` compiles; the canonical key sees one row twice and warns, refused under strict at 1.0.
    canonical_first: dict[RowKey, tuple[str | None, str]] = {}
    # As with key_refs above, only a stated value can disagree. A repeated (variant, genotype)
    # already refuses the compile; name the conflicting register only when the claim also matches.
    stated_wordings: dict[tuple[str | None, str, str, str | None, str], str] = {}
    for row in variants:
        pair_key = (row.variant_key, row.genotype)
        if pair_key in seen_keys:
            errors.append(
                CodedError(
                    "duplicate_row_key", f"Duplicate (variant, genotype): ({row.variant_key}, {row.genotype})"
                )
            )
        else:
            first = canonical_first.setdefault(row_key(row, ("variant_key", "genotype")), pair_key)
            if first != pair_key:
                warnings.append(
                    CodedWarning(
                        "duplicate_row_by_spelling",
                        f"variants.csv: the rows keyed {first} and {pair_key} are one key spelled two ways (a key "
                        f"compares each value in its canonical form: case, unphased allele order, number form, "
                        f"a vocabulary's separator). Both compile today; from 1.0 this is a compile refusal "
                        f"under strict. Keep one row, or make the rows differ in a key column.",
                    )
                )
        seen_keys.add(pair_key)
        for name in ConclusionRegisters.model_fields:
            wording = getattr(row, name)
            if wording is None:
                continue
            claim_field = (*pair_key, row.conclusion, row.negatives, name)
            if stated_wordings.setdefault(claim_field, wording) != wording:
                errors.append(
                    CodedError(
                        "conclusion_wording_conflict",
                        f"{row.variant_key} {row.genotype}: different wordings for the same claim in {name}",
                    )
                )

    for row in variants:
        # `state`/`weight` sign consistency (legacy), plus the same check on the new `direction`.
        if row.weight is not None:
            # One code across all four, because one edit clears any of them and the sentence already
            # says which cell disagrees. `state` and `direction` are separate AXES (P5) and stay
            # separate columns; they are not separate *remediations*, which is what a code names.
            if row.state == "risk" and row.weight > 0:
                warnings.append(
                    CodedWarning(
                        "weight_sign_disagrees_with_effect",
                        f"{row.variant_key} genotype {row.genotype}: state='risk' but weight={row.weight} > 0",
                    )
                )
            if row.state == "protective" and row.weight < 0:
                warnings.append(
                    CodedWarning(
                        "weight_sign_disagrees_with_effect",
                        f"{row.variant_key} genotype {row.genotype}: state='protective' but weight={row.weight} < 0",
                    )
                )
            if row.direction == "risk" and row.weight > 0:
                warnings.append(
                    CodedWarning(
                        "weight_sign_disagrees_with_effect",
                        f"{row.variant_key} genotype {row.genotype}: direction='risk' but weight={row.weight} > 0",
                    )
                )
            if row.direction == "protective" and row.weight < 0:
                warnings.append(
                    CodedWarning(
                        "weight_sign_disagrees_with_effect",
                        f"{row.variant_key} genotype {row.genotype}: direction='protective' but weight={row.weight} < 0",
                    )
                )
    return errors, warnings


def restamp_for_build(
    variants: list[VariantRow], genome_build: str, *, species: int | None = None
) -> list[str]:
    """Re-derive `variant_key` against the module's declared build. Returns warnings.

    **The guard existed, was correct, and was never reached.** `derive_variant_key` takes a `build`
    and documents that "any other build falls through to case 3 rather than minting an id that would
    claim the wrong sequence" — but `VariantRow._freeze_identity` runs at row construction, where
    there is no module and therefore no declared build, so it always called the GRCh38 default. A
    module declaring `genome_build: GRCh37` therefore minted GRCh38 VRS allele ids for GRCh37
    coordinates, silently, with no warning anywhere.

    That is an identity corruption, not a cosmetic one, and it goes both ways. `vrs.py` opens by
    promising the opposite — "GRCh38 and GRCh37 mint distinct, correctly non-colliding ids instead of
    silently baking one build into the key". Probed on a real pair: HFE C282Y sits at 6:26092913 on
    GRCh38 and 6:26093141 on GRCh37, and a GRCh37 module at 26093141 minted
    `ga4gh:VA.TWxWV6SkC5-…` — byte-identical to the id a *GRCh38* module claiming that coordinate
    gets, which is a different place in the genome 228 bp away. Two modules about different loci
    shared one content-addressed identity.

    The compiler is where this can be fixed because it is the only tier holding both the row and the
    spec. Re-stamping is not a new concept here — the resolver already re-keys on one-to-many
    expansion — and it is a no-op on GRCh38, which is every module today.
    """
    if genome_build == "GRCh38":
        return []
    # Off GRCh38 every row without an rsID is coordinate-keyed, even when
    # its contig or allele already precluded a VRS id at construction.
    coordinates = 0
    for row in variants:
        key = derive_variant_key(row.rsid, row.chrom, row.start, row.ref, row.alts, build=genome_build)
        if key != row.variant_key:
            row.variant_key = key
        if row.rsid is None:
            coordinates += 1
    if not coordinates:
        return []
    advice = (
        " Publish GRCh38 coordinates if the module is meant to join against gnomAD, ClinVar or ClinGen."
        if species is None or species == 9606
        else ""
    )
    return [
        CodedWarning(
            "non_grch38_variant_keys",
            f"genome_build is {genome_build!r}: GA4GH VRS allele identity is GRCh38-only (RM15), so "
            f"{coordinates} variant(s) are keyed by coordinate instead. A coordinate key is "
            f"**build-relative** — it will not join against GRCh38-keyed data, and the same key means a "
            f"different locus on another build.{advice}",
        )
    ]


def _another_build_names_contig(chrom: str, genome_build: str) -> bool:
    """Whether a contig `genome_build` refused is one some other build names, which is a wrong build
    (`contig_not_in_build`) rather than a name no build carries (RM378, the pm's read; 0.14 review C1).

    The one predicate the loader (`load._names_another_builds_contig`) and the post-resolution check
    (`_check_variant_contigs`) share, so an authored contig and a filled one are judged alike. A
    member of the assemblies' contig tables (a dog `32` in a GRCh38 module) is named by the build
    listing it. Any other name counts only when `vrs.sole_build_naming_contig` places it on exactly
    one other build (`GL000209.1`, GRCh37's); that function withholds on a patch or alt locus
    (`HSCHR17_1_CTG5`), a scaffold both builds carry and an unversioned accession. Asked only of a
    contig the build has already refused.
    """
    if fold_chrom(chrom) in ASSEMBLY_CONTIGS:
        return True
    elsewhere = sole_build_naming_contig(chrom)
    return elsewhere is not None and elsewhere != genome_build


def _check_variant_contigs(variants: list[VariantRow], genome_build: str) -> list[str]:
    """The contigs the module's build lacks and another build names, over rows whose `chrom` is final.

    Only variants.csv has a closed chromosome vocabulary; unknown builds keep the human limit. Every
    authored contig here already passed the row model, which refuses a name no build carries
    (`row_rejected`), so what this adds is the filled half: a contig `resolution.csv` put on a row.

    **A filled contig no build names is not refused here** (0.14 review C1, the pm's ruling). The fill
    runs on GRCh38 only, and the names it can carry that no build lists are GRCh38's own alt and
    patch loci, which a `resolution.csv` written by live REST before RM400 (0.8.1) still holds beside
    the variant's primary locus. 0.13.1 compiled such a module, the one-to-many expansion copying the
    variant onto the alt locus, and a refusal here would fail it and its own artifact's round trip
    with a wrong-build code for a row on the right build. RM400's rule (leave such loci out) is the
    enricher's, applied by `enrich --rederive`.

    A refused contig a fill placed names `resolution.csv` and the subjects it placed there, since
    `variants.csv` holds no cell to correct.
    """
    rows_on: dict[str, list[VariantRow]] = {}
    for row in variants:
        if row.chrom is not None:
            rows_on.setdefault(row.chrom, []).append(row)
    errors: list[str] = []
    for chrom in sorted(rows_on):
        try:
            VariantRow.validate_chrom(chrom, genome_build=genome_build)
        except ValueError as exc:
            if not _another_build_names_contig(chrom, genome_build):
                continue
            placed = sorted(
                {
                    row.rsid or row.variant_key or ""
                    for row in rows_on[chrom]
                    if "chrom" not in (row.authored_ident or ())
                }
            )
            by_fill = (
                f". The contig was filled by resolution.csv ({_examples(placed, 5, separator=', ')}): "
                f"re-derive it for {genome_build} (`just-dna-enricher enrich`)"
                if placed
                else ""
            )
            errors.append(CodedError("contig_not_in_build", f"variants.csv: {exc}{by_fill}"))
    return errors


def _check_contig_ploidy(
    variants: list[VariantRow], genome_build: str = "GRCh38", *, species: int | None = None
) -> list[str]:
    """Non-diploid guardrail (ROADMAP 0.3 item 5b): MT and Y against a two-allele genotype.

    **Run where `chrom` is final — after resolution, not before.** It used to live inside
    `_cross_validate_variants`, which is called twice: once on the authored rows and once on the
    resolved ones, the second time taking *errors only* ("warnings were already surfaced"). That is
    correct for a warning computed from authored cells and wrong for this one, whose entire input —
    `chrom` — is the thing resolution fills. The result was a check whose coverage depended on
    authoring style rather than on the data: `MT,3243,A/G` written by hand warned, while
    `rs199474657` with genotype `A/G` — the same MELAS variant, the same fake-diploid error, and the
    shape *every drafting provider emits* — was silently unchecked.

    **X is excluded**, as before: it is diploid in XX samples, so a two-allele X row is legitimate and
    warning on it would be pure noise.

    **Y is not the false-positive-free half it was documented to be.** PAR1 and PAR2 recombine with X
    and are diploid in every karyotype, so a two-allele genotype at `Y:359845` is *correct* and the
    old advice ("use a single-allele genotype") would have made the annotation wrong. Real instance:
    `rs6603251` maps to X:359845 **and** Y:359845, and a one-to-many expansion produces the Y row on
    its own — the author never chose it. The premise that "PAR vs non-PAR needs coordinates the format
    does not resolve" was the error: `resolution.csv` resolves exactly that, and the PAR intervals are
    assembly constants of the same class as `vrs.REFGET_GRCh38`.

    So the answer is three-valued (`vrs.in_pseudoautosomal_region`), and the uncertain case is
    reported rather than either asserted or swallowed — the same shape as the `absent` rsID message,
    which names both readings and commits to neither.
    """
    assembly = ASSEMBLIES.get(genome_build)
    if species is None and assembly is not None:
        species = assembly.taxon
    warnings: list[str] = []
    for row in variants:
        if row.chrom not in {"MT", "Y"} or not ("/" in row.genotype or "|" in row.genotype):
            continue
        # MT has no pseudoautosomal region at all, so its verdict never depends on a coordinate.
        par = (
            False
            if row.chrom == "MT"
            else in_pseudoautosomal_region(row.chrom, row.start, build=genome_build)
        )
        if par is True:
            continue
        if par is None:
            # Reachable in practice only for a build with no PAR table: `VariantRow` already refuses
            # `chrom` without `start`, so a Y row always has a position, and an unresolved row has no
            # `chrom` at all and never reaches here. The message therefore names the *build* rather
            # than inventing a missing coordinate, and asserts neither reading — the same shape the
            # `absent` rsID message uses.
            advice = (
                "whether two alleles are valid here could not be decided."
                if species is not None and species != 9606
                else "whether this locus is diploid could not be decided. Outside PAR1/PAR2 Y is hemizygous "
                "and this should be a single allele (e.g. 'G'); inside them the genotype is right."
            )
            warnings.append(
                CodedWarning(
                    "contig_ploidy_undecidable",
                    f"{row.variant_key} genotype {row.genotype}: chrom=Y with two alleles on build "
                    f"{genome_build!r}, which has no pseudoautosomal table here — so {advice}",
                )
            )
            continue
        warnings.append(
            CodedWarning(
                "contig_ploidy_mismatch",
                f"{row.variant_key} genotype {row.genotype}: chrom={row.chrom} is not diploid here — use "
                f"a single-allele genotype (e.g. 'G') for a homoplasmic/hemizygous call",
            )
        )
    return warnings


def _coordinate_label(row: BaseModel) -> str:
    """How one offending row is named in a grouped message: its coordinate, and its rsid if it has one.

    Not `variant_key`: for exactly the rows this reports, the key *is* the coordinate (an impossible
    position mints no VRS id), so naming both would print the same numbers twice. The rsid is the one
    thing worth adding, because it is what the author will search their CSV for.
    """
    rsid = getattr(row, "rsid", None)
    return f"{_chrom(row)}:{_start(row)}" + (f" ({rsid})" if rsid else "")


class _CoordinateTable(NamedTuple):
    """One table's rows, the build they are recorded under, and who wrote them.

    `authored` decides the **remedy**, not the verdict. "Declare `genome_build: GRCh37`" is sound
    advice about a table a human typed and nonsense about `resolution.csv`, whose build is a per-row
    column on a machine-written sidecar: a GRCh37 module can carry a stale row stamped `GRCh38`, and
    telling its author to declare the build they already declared sends them to the wrong file. The
    fix there is to delete the sidecar and re-run the enricher.
    """

    label: str
    build: str
    authored: bool
    rows: Iterable[BaseModel]


def _check_build_coordinates(tables: Iterable[_CoordinateTable]) -> list[str]:
    """Coordinates that cannot exist in the build they are recorded under (RM48). Errors, both modes.

    An author curating from older literature has hg19/GRCh37 coordinates and the module must be
    GRCh38. Nothing in these packages converts, so the conversion happens off-tool and lands as an
    ordinary authored coordinate carrying no provenance at all — and the two shapes below are the ones
    that are **provably** wrong with no sequence, no network and no provisioned asset, which is what
    puts them in the compiler rather than the enricher:

    - **a position past the end of its contig.** GRCh38's chromosome 1 ends at 248,956,422 and
      GRCh37's runs to 249,250,621, so an un-lifted coordinate in that 294 kb tail is a claim about a
      base that does not exist. When the position *is* inside another tabled build's contig the
      message says which — that is the whole diagnosis, and it costs one dict lookup.
    - **a contig named by only one build.** The 25 primary contigs are spelled identically in both, so
      this is entirely about unplaced scaffolds: `GL000209.1` is GRCh37's and `KI270728.1` is
      GRCh38's, and neither exists in the other. A shared scaffold, a patch, an alt locus or an
      unversioned accession settles nothing and is left alone (`vrs.sole_build_naming_contig`).

    **Error in both modes**, which is the `_cross_validate_variants` inconsistent-reference-allele
    class rather than a mode ladder: `strict` means *reproducible artifact*, and these rows are not
    unreproducible, they are false. Nothing downstream can catch them either — a VRS id minted at an
    impossible position is a correct digest of the wrong input, exactly as the 3,038-row off-by-one
    was.

    Findings are grouped by **reason** (table, contig, and which other build explains it) rather than
    by row, because a wrong-build panel produces one of these per variant: 2,400 rows disagreeing one
    by one reads as hopeless, while "2,400 rows carry GRCh37 coordinates" is a one-line fix. The
    `summarize_ref_mismatches` shape, on the offline half.

    Each table arrives as a `_CoordinateTable` — the build travels *per table* because
    `resolution.csv` records its own on every row and a module's yaml speaks only for the authored
    ones; comparing a resolution row against the module's declared build would be the wrong question
    for a row that says which build it is in. `authored` picks the remedy for the same reason.
    """
    beyond: dict[tuple[str, str, bool, str, tuple[str, ...]], list[str]] = {}
    misnamed: dict[tuple[str, str, bool, str, str], list[str]] = {}
    for label, build, authored, rows in tables:
        for row in rows:
            chrom, start = getattr(row, "chrom", None), getattr(row, "start", None)
            if chrom is None:
                continue
            elsewhere = sole_build_naming_contig(chrom)
            if elsewhere is not None and elsewhere != build:
                misnamed.setdefault((label, build, authored, str(chrom), elsewhere), []).append(
                    _coordinate_label(row)
                )
                continue
            length = contig_length(chrom, build)
            if start is None or length is None or start <= length:
                continue
            others = tuple(b for b in builds_containing_position(chrom, start) if b != build)
            beyond.setdefault((label, build, authored, str(chrom), others), []).append(_coordinate_label(row))

    errors: list[str] = []
    for (label, build, authored, chrom, others), found in beyond.items():
        length = contig_length(chrom, build)
        if others:
            elsewhere = others[0]
            explanation = (
                f"every one of those positions is inside {elsewhere}'s {chrom} "
                f"({contig_length(chrom, elsewhere):,} bp), so this reads as an un-lifted "
                f"{elsewhere} coordinate under a {build} heading. Recover the rs-numbers with "
                f"`just-dna-enricher hint recover --chrom {chrom} --start …` and author those "
                f"instead — an rs-number resolves into a coordinate the compiler can cross-examine, "
                f"where a converted position is its own only witness. Or "
                + _build_remedy(authored, elsewhere)
            )
        else:
            explanation = (
                f"no build this compiler knows has a contig {chrom} that long, so the position is "
                f"wrong in every frame — check the contig and the position together"
            )
        errors.append(
            CodedError(
                "coordinate_beyond_contig",
                f"{label}: {len(found)} row(s) place a variant past the end of {chrom} on {build} "
                f"({length:,} bp) — {explanation} ({_examples(found)})",
            )
        )
    for (label, build, authored, chrom, elsewhere), found in misnamed.items():
        errors.append(
            CodedError(
                "contig_not_in_build",
                f"{label}: {len(found)} row(s) name contig {chrom}, which is a top-level sequence of "
                f"{elsewhere} and of no other build this compiler knows, while the rows are recorded as "
                f"{build}. A coordinate on it means nothing here: fix the contig, or "
                + _build_remedy(authored, elsewhere)
                + f" ({_examples(found)})",
            )
        )
    return errors


def _build_remedy(authored: bool, elsewhere: str) -> str:
    """Where the build is actually declared for this table — which is not the same file for both."""
    if authored:
        return f"declare `genome_build: {elsewhere}` if the whole module is on that assembly."
    return (
        f"delete the sidecar and re-run `just-dna-enricher enrich` if these rows are stale — the "
        f"build is a per-row column here, not the module's declaration, so a module already "
        f"declaring {elsewhere} can still carry rows stamped otherwise."
    )
