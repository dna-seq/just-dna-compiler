"""Draft `pharm_variants.csv` rows from the ClinPGx snapshot (0.5, RM26) — the second provider.

The clean contrast to `pgx_draft`: every column `PharmVariantRow` requires is *published*, so this
provider builds real rows and hands them to `draft.append_rows` unchanged. Nothing is stubbed and
nothing is invented. Where `pgx_draft` had to skip what CPIC's grammar could not express, the work
here is almost entirely re-spelling.

**What it fills, and what it deliberately does not.** It fills `rsid`, `gene`, `genotype`, `drug`,
`phenotype_category`, `annotation_id`, `evidence_level` and a transcribed `conclusion`. It does
**not** fill `chrom`/`start`/`ref`: the snapshot carries no coordinate, and even if it did, a
coordinate authored here would be compared by `resolution._verify` against the table that supplied
it. Resolution puts coordinates in `resolution.csv`, which is where they belong — and
`PharmVariantRow.variant_key` is a `@property` over them, so filling them would make a row's identity
depend on the enricher.

**The key is all five parts.** `(variant_key, drug, genotype, phenotype_category, annotation_id)`,
which is `draft.natural_key`'s own answer for this model, so a re-run can never append a row the
compiler would then reject. Indexing ClinPGx by the bare `(variant, drug)` triple is a real bug that
has already been made once in this package.

**One annotation names several drugs.** `drugs` is `;`-joined (`antidepressants;citalopram;paroxetine`
is one annotation), and `drug` is singular, so one snapshot record becomes one row per drug. They
share an `annotation_id` and key distinctly, which is correct: PharmGKB really is saying the same
thing about three drugs.

**One annotation also names several genes, and that one cannot become several rows.** `gene` is
`;`-joined by the same dialect (`PRSS53;VKORC1`) but sits **outside** the dedup key, so copies would
collide where the drug copies do not. `--gene` matches per member — it used to test the whole cell,
silently dropping the 3 VKORC1 rows hiding inside `PRSS53;VKORC1` — and the written cell is the
member the request selects, or empty when nothing selects one. `_authored_gene` carries the
argument.

Skipped, with a warning rather than a coercion: haplotype-keyed genotypes (`*1`, `*1/*1`) belong on
`DiplotypeRow`, and a symbolic allele alone carries no length. Both are the policy `pgx_draft`
already set. **The second reason changed in 0.6 and the distinction is worth keeping straight**: the
grammar now holds `<DEL:1500>`, so the block is no longer "the format cannot spell it" but "ClinPGx
does not publish the length, and a lengthless symbolic allele is a rule the compiler drops". A
provider must not write rows the next command in the documented workflow discards. Since 0.14 a
record that states the deleted sequence can instead use a unique local Ensembl deletion (RM533).
"""

import logging
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from just_dna_compiler.draft import DraftReport, append_rows
from just_dna_format.keys import key_rsid
from just_dna_format.pgx import PharmVariantRow
from just_dna_format.spelling import drug_key, gene_key

from just_dna_enricher.clinpgx import ClinPgxEnrichmentError, _normalize_category, load_snapshot
from just_dna_enricher.drafting import (
    DRAFT_PROVIDERS,
    _before_draft,
    licence_commit,
    record_draft_provenance,
)
from just_dna_enricher.enrich.build_declaration import spec_genome_build
from just_dna_enricher.enrich.outcome import EnrichmentError
from just_dna_enricher.events import Allele, alleles_of, no_mint
from just_dna_enricher.lane_io import LaneInspectionError
from just_dna_enricher.licensing import (
    CLINPGX_TERMS,
    ENSEMBL_TERMS,
    check_declared_use,
    effective_declared_use,
)
from just_dna_enricher.locations import (
    SNAPSHOT_LICENSE_FILENAME,
    ensembl_release_label,
    resolve_clinvar_gkm_reference,
    resolve_clinvar_reference,
    resolve_ensembl_reference,
)
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.placement import (
    SAME_EVENT,
    PlacementCheck,
    compare_placements,
    load_witnesses,
)
from just_dna_enricher.resolver import EnsemblReferenceError, lookup_loci
from just_dna_enricher.sequences import ResolvedLocus, _indel_payload
from just_dna_enricher.verification import examples

#: This provider's registry entry (RM228).
_PROVIDER = DRAFT_PROVIDERS["clinpgx"]

logger = logging.getLogger(__name__)

#: A diploid nucleotide call as ClinPGx writes it: two bases, unseparated (`CC`, `CT`).
_TWO_BASE = re.compile(r"^[ACGT]{2}$")

#: One nucleotide allele of any length — what `validate_allele` accepts, matched here so this pass
#: cannot be narrower than the schema it writes into. ClinPGx spells a haploid mtDNA call as a bare
#: `A`/`T`/`CCCCCCC` and an indel genotype as `CTT/CTT`, both of which `PharmVariantRow` takes.
_NUCLEOTIDES = re.compile(r"^[ACGT]+$", re.IGNORECASE)

#: An already-separated diploid call: `CTT/CTT`, `TTAAAGTTA/TTAAAGTTA`. ClinPGx uses `/` wherever an
#: allele is longer than one base, so no splitting decision arises — the source has made it.
_SLASHED = re.compile(r"^[ACGT]+/[ACGT]+$", re.IGNORECASE)

#: How ClinPGx spells a structural allele inside a genotype cell (`C/del`, `del/del`, `ins/ins`), and
#: the format's own name for the same thing. **Normalising a source's dialect belongs here, at the
#: boundary, not in the schema** — the `CC` → `C/C` rule one function down is the precedent, and a
#: grammar that accepted every source's spelling would owe every consumer the same union.
_CLINPGX_SYMBOLIC: dict[str, str] = {"del": "DEL", "ins": "INS", "dup": "DUP"}

#: What the skip warning calls each symbolic type (RM533). "A structural allele" read as an SV of unknown
#: extent, while F508del's `CTT/del` is a three-base deletion whose bases sit in the same cell.
_SYMBOLIC_WORDS: dict[str, str] = {"DEL": "a deletion", "INS": "an insertion", "DUP": "a duplication"}

#: How many rsIDs the symbolic skip names before it says how many more: the collapse rule, with the
#: commonest first, so the line stays one line on a whole-database draft (42 rsIDs on the 2026-08-05 snapshot).
_SYMBOLIC_RSIDS_NAMED = 10

#: ClinPGx joins the drugs one annotation covers with `;` — **and the genes too** (R2-1). The drug
#: half was known and handled from the first release; the gene half was not, and both readers here
#: treated the whole cell as one symbol. Probed against the provisioned snapshot: **396 of 16,087
#: rows** carry a `;` in `gene` (`IFNL3;IFNL4` ×51, `ANKK1;DRD2` ×24, `CYP2A7P1;CYP2B6` ×18), which
#: is the CPIC `gene.chr` lesson again — a claim true of the *cell* and false of the *column*.
#:
#: The two halves are not symmetric, and the asymmetry is the whole design here. `drug` is singular
#: **and outside no key**: it is *in* `PharmVariantRow`'s dedup key, so one record legitimately
#: becomes one row per drug. `gene` is singular and **outside** that key, so the same move is
#: illegal — N rows for N genes collide on
#: `(variant_key, drug, genotype, phenotype_category, annotation_id)` and the compiler refuses the
#: module. See `_authored_gene` for what is written instead.
_SEP = ";"


@dataclass
class ClinPgxDraftResult:
    """What a draft run did."""

    reports: list[DraftReport] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped: bool = False

    @property
    def added(self) -> int:
        return sum(len(r.added) for r in self.reports)

    @property
    def differs(self) -> int:
        return sum(len(r.differs) for r in self.reports)


def _authored_genotype(raw: str | None) -> str | None:
    """ClinPGx's genotype cell in the authored grammar, or `None` where a decision would be needed.

    Three shapes are taken, and the boundary between them is *whether this pass has to choose*:

    * `CC` → `C/C`. Splitting is safe precisely because the cell is two single bases: `CT` can only
      be `C/T`. Sorted, because the authored grammar wants an unphased call alphabetical.
    * `CTT/CTT` → itself. **The source has already separated it**, so there is no splitting decision
      to get wrong — ClinPGx writes `/` wherever an allele runs past one base. Sorted for the same
      reason as above. This was being skipped (S44), which cost CFTR **F508del** among others: those
      annotations carry a `del`-spelled genotype *and* a pure-nucleotide one, and dropping the
      annotation for the first discarded the second with it.
    * `A`, `CCCCCCC` → itself. A single allele is the hemizygous/homoplasmic form the grammar
      already holds, and it is how ClinPGx spells an **mtDNA** call. Skipping it cost every MT-RNR1
      annotation — 32 rows at evidence level 1A, aminoglycoside-induced hearing loss, a CPIC
      guideline — for want of a second allele that does not exist on a haploid contig. The same
      reasoning `sole_expressible_genotype` applies on the ClinVar side: the placeholder protects a
      zygosity decision, and on a haploid contig there is none to protect.

    What still declines: a genotype naming a **star allele** (`*1/*1` — that belongs on
    `diplotypes.csv`) or a **symbolic** allele (`del/del`, `C/del`). The second needs record context —
    the token alone states no length, and a lengthless `<DEL>` is a rule the compiler drops,
    so writing it would hand an author work the next command undoes. See `_symbolic_types` and `_deletion_calls`.

    The general case that motivated the original narrowness — an unseparated cell of more than two
    bases, where splitting needs the resolved ref/alt — is still declined, and no such cell exists in
    the snapshot: every multi-base call ClinPGx publishes arrives already slashed."""
    if not raw:
        return None
    text = raw.strip().upper()
    if _TWO_BASE.match(text):
        first, second = sorted(text)
        return f"{first}/{second}"
    if _SLASHED.match(text):
        first, second = sorted(text.split("/"))
        return f"{first}/{second}"
    if _NUCLEOTIDES.match(text):
        return text
    return None


def _symbolic_types(raw: str | None) -> list[str]:
    """The structural types a ClinPGx genotype cell names, e.g. `C/del` → `['DEL']`. Empty otherwise.

    RM5 widened the grammar to hold `<DEL:1500>`, so the question this pass used to ask — *can the
    format spell it?* — is answered, and the reason these rows are still skipped moved: ClinPGx
    publishes no **length** in the token `del`, and a lengthless symbolic allele is a rule the compiler
    drops. Writing the row anyway would emit something a compile is guaranteed to discard, which is
    worse than not writing it: a provider must not hand an author work the next command undoes.

    So this recognizes the dialect in order to *report accurately*, and the value it would have
    produced is deliberately not built. Where the record supplies the bases, `_deletion_calls`
    now uses them before this fallback, without ever authoring a symbolic token.
    """
    if not raw:
        return []
    found = [
        _CLINPGX_SYMBOLIC[token]
        for token in (t.strip().lower() for t in raw.split("/"))
        if token in _CLINPGX_SYMBOLIC
    ]
    return found


def _symbolic_words(kinds: set[str]) -> str:
    """`{'DEL'}` → `a deletion`; several types joined with "or", in the dialect map's order."""
    return " or ".join(_SYMBOLIC_WORDS[kind] for kind in _SYMBOLIC_WORDS if kind in kinds)


def _named_counts(counts: Counter[str]) -> str:
    """`rs1799752 ×32, rs113993960 ×14`: commonest first, ties by id, the tail counted (RM533).

    The skip named no rsID, so an author could not tell that every carrier row of the commonest CF
    variant had gone (S193). Sorted explicitly, never `most_common`'s insertion order on a tie.
    """
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    named = examples(
        [f"{rsid} ×{count}" for rsid, count in ranked[:_SYMBOLIC_RSIDS_NAMED]], limit=_SYMBOLIC_RSIDS_NAMED
    )
    rest = len(ranked) - _SYMBOLIC_RSIDS_NAMED
    return named + (f", and {rest} more rsID(s)" if rest > 0 else "")


def _deletion_calls(
    records: Sequence[dict[str, str | None]],
) -> dict[int, tuple[str, set[str]]]:
    """Row index → normalized rsID and stated bases, independent of sibling order (RM533).

    A mixed call supplies its own bases. For del/del a sibling must spell one unambiguous
    sequence. In particular, rs1799752 has two different lengths across annotations.
    """
    siblings: dict[str, set[str]] = defaultdict(set)
    calls: dict[int, tuple[str, set[str]]] = {}
    for index, record in enumerate(records):
        rsid = key_rsid(record.get("rsid") or "")
        if not rsid:
            continue
        raw = (record.get("genotype") or "").strip()
        parts = [part.strip().upper() for part in raw.split("/")]
        if len(parts) == 2 and "DEL" in parts:
            other = parts[1] if parts[0] == "DEL" else parts[0]
            if other != "DEL" and not _NUCLEOTIDES.fullmatch(other):
                continue
            if other != "DEL":
                siblings[rsid].add(other)
            # Keep the set itself until all later siblings have been seen.
            calls[index] = (rsid, siblings[rsid] if other == "DEL" else {other})
        elif genotype := _authored_genotype(raw):
            alleles = set(genotype.split("/"))
            if len(alleles) == 1:
                siblings[rsid].update(alleles)
    return calls


def _deletion_loci(
    rsids: set[str], *, spec_dir: Path | None, ensembl_cache: Path | None
) -> tuple[dict[str, list[ResolvedLocus]], str | None, str | None]:
    """One local lookup, only for deletions with a stated sequence. A failed read is not a miss."""
    if not rsids:
        return {}, None, None
    try:
        if spec_dir is not None and spec_genome_build(spec_dir) != "GRCh38":
            return {}, None, "the Ensembl deletion lookup requires GRCh38"
        reference = resolve_ensembl_reference(ensembl_cache)
        if reference is None:
            return (
                {},
                None,
                "no local Ensembl snapshot, use --ensembl-cache to select a local GRCh38 snapshot",
            )
        loci, _, _ = lookup_loci(reference, sorted(rsids), [])
        dataset = ensembl_release_label(reference)
    except EnrichmentError as exc:
        raise ClinPgxEnrichmentError(str(exc)) from exc
    except (LaneInspectionError, EnsemblReferenceError) as exc:
        return {}, None, f"could not read the local Ensembl snapshot ({exc})"
    return loci, dataset, None


@dataclass(frozen=True)
class _Deletion:
    allele: Allele
    locus: ResolvedLocus
    mirror: ResolvedLocus | None


def _matching_deletions(loci: Sequence[ResolvedLocus], bases: str) -> list[_Deletion]:
    """Keep each matching locus, even when two positions would write identical genotypes.

    ClinPGx gives no position to shift. Left alignment rotates the deleted sequence in a
    repeat (CTT → TCT), so compare equal-length rotations at this rsID and use only the
    snapshot's own per-ALT spelling. Neither a size alone nor the mirrored insertion suffices.
    """
    matches: list[_Deletion] = []
    # Find the swapped allele after per-ALT trimming, but retain the whole locus.
    # At rs746071566 the insertion shares its locus with a second ALT. The placement
    # check needs that whole answer before it can return separate verdicts.
    for locus in loci:
        for allele in alleles_of([locus]):
            edit = _indel_payload(allele.spelling)
            if (
                edit is not None
                and edit.startswith("-")
                and len(edit) == len(bases) + 1
                and edit[1:] in bases + bases
            ):
                swap = Allele(allele.chrom, allele.start, allele.alt, allele.ref)
                mirror = next((other for other in loci if swap in alleles_of([other])), None)
                matches.append(_Deletion(allele, locus, mirror))
    return matches


def _witness_mirrors(
    placed: dict[str, list[ResolvedLocus]],
    *,
    clinvar_cache: Path | None,
    clinvar_gkm_cache: Path | None,
) -> PlacementCheck:
    """Ask the same local witnesses as offline enrich once, before filtering any locus."""
    if not placed:
        return PlacementCheck()
    try:
        clinvar = resolve_clinvar_reference(clinvar_cache)
    except LaneInspectionError:
        clinvar = None
    try:
        gkm = resolve_clinvar_gkm_reference(clinvar_gkm_cache)
    except LaneInspectionError:
        gkm = None
    witnesses = load_witnesses(clinvar, gkm, sorted(placed))
    # Drafting has no sequence service. A shift needing one stays undecided.
    return compare_placements(
        placed,
        dict.fromkeys(placed, ENSEMBL_TERMS.source),
        witnesses,
        mint=no_mint,
        read_window=None,
    )


def _mirror_refusal(check: PlacementCheck, rsid: str, deletion: _Deletion) -> str | None:
    if deletion.mirror is None:
        return None
    allele = deletion.allele
    swap = Allele(allele.chrom, allele.start, allele.alt, allele.ref)
    locus = next(lo for lo in check.pieces(rsid, deletion.locus) if allele in alleles_of([lo]))
    mirror = next(lo for lo in check.pieces(rsid, deletion.mirror) if swap in alleles_of([lo]))
    if not check.keeps(rsid, locus):
        return "mirrored deletion placement withheld by disagreement"
    witnesses, verdict = check.row_columns(rsid, locus)
    if verdict is None:
        return (
            "mirrored deletion placement witness was not asked (no readable local witness snapshot, "
            "use --clinvar-cache or --clinvar-gkm-cache)"
        )
    if verdict != SAME_EVENT:
        return f"mirrored deletion placement verdict: {verdict} ({witnesses})"
    if check.row_columns(rsid, mirror)[1] == SAME_EVENT:
        return f"same_event on both the deletion and its mirrored insertion ({witnesses})"
    return None


def _rows_from_snapshot(
    records: Sequence[dict[str, str | None]],
    *,
    genes: Sequence[str],
    drugs: Sequence[str],
    min_evidence_level: str | None,
    spec_dir: Path | None = None,
    ensembl_cache: Path | None = None,
    clinvar_cache: Path | None = None,
    clinvar_gkm_cache: Path | None = None,
    extra_sources: set[str] | None = None,
    extra_datasets: dict[str, str] | None = None,
) -> tuple[list[PharmVariantRow], list[str]]:
    """Snapshot records → `PharmVariantRow`s, reporting everything the grammar cannot hold."""
    wanted_drugs = {drug_key(d) for d in drugs if d.strip()}
    wanted_genes = {gene_key(g) for g in genes if g.strip()}
    rows: list[PharmVariantRow] = []
    warnings: list[str] = []
    skipped_haplotype = skipped_unidentified = 0
    symbolic_rsids: Counter[str] = Counter()
    symbolic_kinds: set[str] = set()
    skipped_other = skipped_gene = 0
    withheld_gene: list[str] = []

    calls = _deletion_calls(records)
    # Read siblings across the snapshot, but only query Ensembl for calls this run could
    # write. A drug-only draft would otherwise scan the core for every unrelated deletion.
    selected: list[tuple[int, str, str | None, str | None, list[str]]] = []
    requested: set[tuple[str, str]] = set()
    for index, record in enumerate(records):
        # **The `--gene` filter runs first, and that ordering is the fix for R2-11.** It used to sit
        # below the rsID check, so a record with no rsID from a gene the author never asked about
        # incremented `skipped_unidentified` — and the reported "records the source could not
        # identify" count was inflated by the whole rest of the database on any `--gene` draft,
        # which destroys the one thing that number is for: judging whether the source's coverage of
        # *your* gene is poor. Every skip counter below now counts within the requested scope.
        gene_members = _split_cell(record.get("gene"))
        if wanted_genes and not any(gene_key(m) in wanted_genes for m in gene_members):
            skipped_gene += 1
            continue
        rsid = (record.get("rsid") or "").strip()
        if not rsid:
            skipped_unidentified += 1
            continue
        gene = _authored_gene(gene_members, wanted_genes)
        if gene is None and len(gene_members) > 1:
            withheld_gene.append(_SEP.join(gene_members))
        raw_genotype = (record.get("genotype") or "").strip()
        genotype = _authored_genotype(raw_genotype)
        if genotype is None and (index not in calls or not calls[index][1]):
            if raw_genotype.startswith("*"):
                skipped_haplotype += 1
            elif kinds := _symbolic_types(raw_genotype):
                symbolic_rsids[rsid] += 1
                symbolic_kinds.update(kinds)
            else:
                skipped_other += 1
            continue
        if min_evidence_level and not _meets_level(record.get("evidence_level"), min_evidence_level):
            continue
        selected_drugs = [
            drug
            for drug in _split_cell(record.get("drugs"))
            if not wanted_drugs or drug_key(drug) in wanted_drugs
        ]
        if not selected_drugs:
            continue
        if index in calls:
            key, declared = calls[index]
            if len(declared) == 1:
                (bases,) = declared
                requested.add((key, bases))
        selected.append((index, rsid, gene, genotype, selected_drugs))

    loci, ensembl_dataset, unavailable = _deletion_loci(
        {key for key, _ in requested}, spec_dir=spec_dir, ensembl_cache=ensembl_cache
    )
    candidates = {(key, bases): _matching_deletions(loci.get(key, []), bases) for key, bases in requested}
    check = _witness_mirrors(
        {
            key: loci[key]
            for (key, _), hits in candidates.items()
            if len(hits) == 1 and hits[0].mirror is not None
        },
        clinvar_cache=clinvar_cache,
        clinvar_gkm_cache=clinvar_gkm_cache,
    )
    refused: dict[str, Counter[str]] = defaultdict(Counter)
    for index, rsid, gene, genotype, selected_drugs in selected:
        record = records[index]
        if genotype is None:
            key, stated = calls[index]
            if len(stated) > 1:
                refused["conflicting deleted bases in ClinPGx siblings"][key] += 1
                continue
            if unavailable is not None:
                refused[unavailable][key] += 1
                continue
            (bases,) = stated
            matches = candidates[key, bases]
            if not matches:
                refused["no matching deletion in the local Ensembl snapshot"][key] += 1
                continue
            if len(matches) > 1:
                refused["multiple matching deletions in the local Ensembl snapshot"][key] += 1
                continue
            (deletion,) = matches
            if reason := _mirror_refusal(check, key, deletion):
                refused[reason][key] += 1
                continue
            # Ensembl supplies cell content. Witnesses only gate the draft. Their
            # placement verdict is recorded and credited by enrich at resolution.
            ref, alt = deletion.allele.ref, deletion.allele.alt
            raw_genotype = record.get("genotype") or ""
            genotype = "/".join(
                sorted(alt if token.strip().lower() == "del" else ref for token in raw_genotype.split("/"))
            )
            if extra_sources is not None:
                extra_sources.add(ENSEMBL_TERMS.source)
            if extra_datasets is not None and ensembl_dataset is not None:
                extra_datasets[ENSEMBL_TERMS.source] = ensembl_dataset
        category = _normalize_category(record.get("phenotype_category"))
        annotation_id = (record.get("annotation_id") or "").strip() or None
        for drug in selected_drugs:
            rows.append(
                PharmVariantRow(
                    rsid=rsid,
                    gene=gene,
                    genotype=genotype,
                    drug=drug,
                    phenotype_category=category,
                    annotation_id=annotation_id,
                    evidence_level=(record.get("evidence_level") or None),
                    # **The source's own sentence, verbatim** — which is what "a transcription of the
                    # published parts" was always supposed to mean. It used to synthesize
                    # `"ClinPGx 655385012: C/C and warfarin — dosage"`, a restatement of the row's own
                    # key: every word of it is already in the other columns, so the one column whose
                    # job is to say what the module *claims* said nothing, and no gate anywhere
                    # notices a conclusion that is content-free. `annotation_text` is populated on
                    # 16,087 of 16,087 snapshot rows, is written by our own builder, and was read by
                    # nothing.
                    #
                    # Verbatim rather than summarized, deliberately: the moment this rewords the
                    # sentence it is an interpretation, and the human — who owns what the module
                    # claims — can no longer see what the source actually said. Editing it is the
                    # author's job and the drafter appends rather than mutates, so their edit stands.
                    #
                    # No new licence exposure: the row already carries ClinPGx's `annotation_id` and
                    # the provider writes the `clinpgx` **annotation**-layer licence row beside it, so
                    # the CC BY-SA no-sale terms already gate this module (`declared_use`).
                    conclusion=(
                        (record.get("annotation_text") or "").strip()
                        or f"ClinPGx {annotation_id or '(no id)'}: {genotype} and {drug}"
                        f"{f' — {category}' if category else ''}"
                    ),
                )
            )
    for count, what in (
        (
            skipped_gene,
            "naming a gene outside --gene (the snapshot's `gene` column is populated on ~95% of "
            "rows; a row that names none is filtered out by any --gene)",
        ),
        (skipped_haplotype, "haplotype-keyed (a star allele belongs on diplotypes.csv)"),
        (
            symbolic_rsids.total(),
            f"naming {_symbolic_words(symbolic_kinds)} whose length ClinPGx does not state "
            f"({_named_counts(symbolic_rsids)}). The grammar holds these since RM5 — <DEL:1500> — but "
            "only with a length, so a row written here would state a rule nothing can apply and the "
            "compiler would drop it. Add the length by hand if you know it",
        ),
        (skipped_other, "a genotype this format cannot spell (not two bases, not a star allele)"),
        (skipped_unidentified, "carrying no rsID, so nothing this format can key on"),
    ):
        if count:
            warnings.append(f"{count} annotation(s) skipped: {what}.")
    for reason, counts in sorted(refused.items()):
        warnings.append(
            f"{counts.total()} annotation(s) skipped: {reason} "
            f"({len(counts)} rsID(s): {_named_counts(counts)})."
        )
    if withheld_gene:
        # Aggregated by *cell*, not one line per row — the collapse rule this package has now needed
        # five times. The cells are named because the author's remedy is to fill the column by hand,
        # and they cannot do that without knowing which genes the source offered.
        cells = sorted(set(withheld_gene))
        warnings.append(
            f"{len(withheld_gene)} annotation(s) drafted with an empty `gene`: ClinPGx names "
            f"several genes in one cell ({', '.join(cells[:5])}"
            f"{f' and {len(cells) - 5} more' if len(cells) > 5 else ''}) and `gene` holds one "
            "symbol. Narrowing with --gene picks the member you asked for; otherwise the cell is "
            "left empty rather than written as a symbol no gene filter will match. The rows are "
            "drafted either way — only the gene column is withheld."
        )
    return rows, warnings


def _split_cell(raw: str | None) -> list[str]:
    """A `;`-joined ClinPGx cell, de-duplicated, first-occurrence order.

    First-occurrence rather than sorted because emitted row order is digest-visible, and shared by
    `drugs` and `gene` because it is one dialect: the separator does not change meaning between two
    columns of the same table. What differs is what the caller may *do* with the members — see
    `_authored_gene`.
    """
    if not raw:
        return []
    seen: dict[str, None] = {}
    for token in str(raw).split(_SEP):
        cleaned = token.strip()
        if cleaned:
            seen.setdefault(cleaned, None)
    return list(seen)


def _authored_gene(members: Sequence[str], wanted_genes: set[str]) -> str | None:
    """Which single symbol a multi-gene ClinPGx cell may be written down as, if any.

    `PharmVariantRow.gene` is described as *"Gene symbol, e.g. VKORC1"* and is singular. A cell
    naming several is the source saying something this column cannot hold, so the question is the
    one `unusable_allele_reason` and `map_function_status` answer elsewhere: transcribe what is
    holdable, and report the rest rather than coercing it.

    Three candidates, and only one survives:

    * **Write the cell verbatim** (`PRSS53;VKORC1`) — what this provider did until R2-1. It is a
      non-symbol in a column documented as a symbol, so every consumer's gene filter misses it for
      exactly the reason ours did, and nothing anywhere rejects it.
    * **One row per gene** — illegal, not merely undesirable. `gene` is outside
      `PharmVariantRow`'s dedup key, so the copies collide on
      `(variant_key, drug, genotype, phenotype_category, annotation_id)` and the compiler refuses
      the module. This is the structural difference from `drugs`, which *is* in the key.
    * **Pick a member from the cell alone** — there is no rule to pick by. The pharmacogene is
      first in `CYP3A5;ZSCAN25`, second in `ANKK1;DRD2`, `CYP2A7P1;CYP2B6` and `PRSS53;VKORC1`, so
      position orders nothing and "the one that matters" is a judgement about pharmacology this
      tier does not get to make.

    What is left is the CPIC `gene.chr` move — a **lookup in what the caller already stated**, not
    an inference. Under `--gene VKORC1` the request selects exactly one member of `PRSS53;VKORC1`,
    and writing it asserts only what the source asserts (this annotation names VKORC1). With no
    request, or with a request selecting two members of one cell, nothing selects, and the answer is
    the house one: **withhold**, and say so. An empty cell reads as *not stated*, which is weaker
    than the truth but is not false; the verbatim cell is false about its own column.
    """
    if len(members) == 1:
        return members[0]
    if not members:
        return None
    selected = [m for m in members if gene_key(m) in wanted_genes]
    return selected[0] if len(selected) == 1 else None


#: PharmGKB's levels, strongest first. Ordering them is a *presentation* of a published ranking, not
#: a re-encoding: unlike ClinGen's dosage codes, these sort correctly as strings only by accident
#: (`1A` < `1B` < `2A` … but `4` > `2A`), so the order is written out.
_LEVEL_ORDER: tuple[str, ...] = ("1A", "1B", "2A", "2B", "3", "4")


def _meets_level(level: str | None, floor: str) -> bool:
    """Is `level` at least as strong as `floor`? An unknown level is kept, never silently dropped."""
    if not level:
        return True
    try:
        return _LEVEL_ORDER.index(level) <= _LEVEL_ORDER.index(floor)
    except ValueError:
        return True


def draft_pharm_variants(
    spec_dir: Path,
    *,
    snapshot: Path,
    ensembl_cache: Path | None = None,
    clinvar_cache: Path | None = None,
    clinvar_gkm_cache: Path | None = None,
    genes: Sequence[str] = (),
    drugs: Sequence[str] = (),
    min_evidence_level: str | None = None,
    declared_use: str = "unstated",
    dry_run: bool = False,
) -> ClinPgxDraftResult:
    """Append ClinPGx annotations into `pharm_variants.csv`, never rewriting a row that is there.

    Inject-only: `snapshot` is a path this function reads, never downloads (build it with
    `just-dna-enricher clinpgx build`). Re-runnable — narrow by `--drug` and run again as a module
    grows; a row already present is reported, not replaced. For stated deletions `ensembl_cache`
    selects a local GRCh38 snapshot, defaulting to the usual Ensembl cache lookup.
    Use `clinvar_cache` and `clinvar_gkm_cache` to select local placement witnesses.
    At a mirrored site the deletion must be `same_event` and the swapped insertion
    must not be, regardless of any sibling ALT.
    """
    require_species(spec_dir, pass_name=draft_pharm_variants.__name__)
    declared_use, declared_from = effective_declared_use(spec_dir, CLINPGX_TERMS, declared_use)  # S105
    skip_reason = check_declared_use(CLINPGX_TERMS, declared_use)
    if skip_reason:
        # Acquisition-time refusal: the terms are accepted by taking the data, so nothing is read.
        return ClinPgxDraftResult(warnings=[skip_reason], skipped=True)

    records, release = load_snapshot(snapshot)
    extra_sources: set[str] = set()
    extra_datasets: dict[str, str] = {}
    rows, warnings = _rows_from_snapshot(
        records,
        genes=genes,
        drugs=drugs,
        min_evidence_level=min_evidence_level,
        spec_dir=spec_dir,
        ensembl_cache=ensembl_cache,
        clinvar_cache=clinvar_cache,
        clinvar_gkm_cache=clinvar_gkm_cache,
        extra_sources=extra_sources,
        extra_datasets=extra_datasets,
    )
    sources = [CLINPGX_TERMS.source, *sorted(extra_sources)]
    if not rows:
        return ClinPgxDraftResult(warnings=warnings + ["nothing matched; no rows drafted"])

    # Hoisted above the append so the licence closure can carry it (RM232): the row has to land
    # inside the table's commit, so everything the row states must be known before the write. The
    # read is pure; the warning it can raise stays below, gated on `not dry_run` as it was.
    license_path = Path(snapshot) / SNAPSHOT_LICENSE_FILENAME
    license_text = license_path.read_text(encoding="utf-8") if license_path.is_file() else None
    if not (license_text or "").strip():
        license_text = None
    before = _before_draft(spec_dir, _PROVIDER, error=ClinPgxEnrichmentError)
    commit_licence = licence_commit(
        sources=sources,
        spec_dir=spec_dir,
        dataset=release.dataset,
        extra_datasets=extra_datasets,
        declared_use=declared_use,
        error=ClinPgxEnrichmentError,
        license_texts={CLINPGX_TERMS.source: license_text} if license_text else None,
    )
    reports = [
        append_rows(spec_dir, "pharm_variants.csv", list(rows), dry_run=dry_run, before_commit=commit_licence)
    ]
    if not dry_run:
        # A pass that consults a source must WRITE its SourceRow: the compile gate and
        # `manifest.sources` read sources.csv and nothing else, so a row that is only returned is a
        # source the module cannot account for.
        # **The terms are pinned to the same moment as the data, which is the whole point of
        # `license_sha256` and this call was not doing it (S44).** ClinPGx bundles its `LICENSE.txt`
        # inside `summaryAnnotations.zip` and `clinpgx_build` extracts it beside the parquet
        # precisely so a holder of the snapshot can read the terms without the archive — but the row
        # passed only `declared_use` and `dataset`, so a share-alike source was recorded with a null
        # hash and nothing tied the recorded terms to the text that governed the bytes. Read from the
        # snapshot rather than from `release.json`'s stated hash: the file is what the module is
        # actually claiming, and hashing it here means a tampered or truncated copy cannot pin to a
        # value it does not have. Absent stays `None` (the tri-state rule) — an older snapshot built
        # before the extractor has no licence file, and inventing a hash for it would be worse than
        # the null this fixes.
        # Present-but-blank reads as absent here too, and the warning is the reason this arm is not
        # left to `SourceTerms.row`'s normalization alone: an empty file is what a provisioning run
        # used to leave behind, and a drafter that silently recorded no hash for it would say nothing
        # about a snapshot whose terms cannot be pinned.
        if license_text is None:
            warnings.append(
                f"no readable {SNAPSHOT_LICENSE_FILENAME} in the snapshot, so the recorded ClinPGx "
                f"terms are not pinned to the text that governed them (license_sha256 stays empty). "
                f"Rebuild the snapshot with `just-dna-enricher clinpgx build` to extract it."
            )
        # The release label alone cannot see a cell edited after the draft, and this provider writes
        # `evidence_level` straight out of the snapshot that `clinpgx` then compares it against —
        # RM4's tautology, one source over (RM73). The digest restamp is driven by this provider's
        # `kind` now, not by remembering to call it.
        #
        # **`withdraw_stale_dataset` is new here (RM228).** This drafter recorded a `dataset` and
        # never withdrew a stale one, so widening a module from a newer ClinPGx snapshot left the
        # licence row naming the older release — a false claim, because `merge_sources_file` is
        # never-clobber and the row cannot name two releases. Every snapshot-drafting provider but
        # this one and `pgx_draft` already did it.
        warnings.extend(
            record_draft_provenance(
                provider=_PROVIDER,
                before=before,
                sources=sources,
                spec_dir=spec_dir,
                dataset=release.dataset,
                extra_datasets=extra_datasets,
                covered=True,
                drafted=any(report.added for report in reports),
                declared_use=declared_use,
                error=ClinPgxEnrichmentError,
                license_texts={CLINPGX_TERMS.source: license_text} if license_text else None,
            )
        )
    return ClinPgxDraftResult(reports=reports, warnings=warnings)
