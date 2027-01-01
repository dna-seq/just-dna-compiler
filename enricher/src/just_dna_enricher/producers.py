"""Which pass fills each machine-produced table, from which source, and what it checks while it does.

**The counterpart to `drafting.DRAFT_PROVIDERS`, and it exists for the same reason.** An authored
table can already answer *who drafts me* by construction — every drafter declares its `table`, so a
tool or a page walks the registry and gets the truth. A derived table could answer nothing: the
writer's name lived in a **comment** on `VALID_VERIFICATION_CHECKS` — *— enrich*, *— literature* —
the source was a `SourceRow` literal inside ten different passes, and the CLI's help text is prose. So
the docs site's per-table reference had exactly two ways to say *the enricher fills this one*: hand-keep
a mapping in the generator, or say nothing. The first is `@registry-not-a-list` and the very failure
`gen_table_pages.py`'s own docstring refuses — *a command-surface table rots silently* — and the second
is what shipped.

**Every field here is a fact some other registry already owns, referenced rather than restated.**
`source` is a `SourceTerms.source` from `licensing`, so a producer cannot name a source this tier does
not have terms for. `checks` are `VALID_VERIFICATION_CHECKS` members, so a pass cannot claim an
attestation the vocabulary has no word for. `table` is a `_FACT_TABLES` CSV (plus `resolution.csv`,
which is derived without being a fact table). `command` is the one thing with no registry behind it —
so `test_producers.py` walks the live Typer tree and asserts each one resolves, the same way
`CacheLane.build_command` is pinned, and for the same incident: a string an operator is asked to type
must come from where the command is declared, never from a naming convention.

**Not folded into `CACHE_LANES`, deliberately.** A lane is a *snapshot* — where bytes are cached, who
may publish them, how to rebuild. A producer is a *pass* — which table it fills in a spec directory.
Several passes read no lane and one lane feeds several passes, so the two are orthogonal axes and
Principle 5 keeps them apart. `serves` on a lane is prose for an operator reading `cache status`; it is
not this question asked in another place.
"""

from dataclasses import dataclass

from just_dna_enricher.licensing import (
    _DBSNP_TERMS,
    ALPHAGENOME_ATLAS_TERMS,
    CIVIC_TERMS,
    CLINGEN_TERMS,
    CLINVAR_GKM_TERMS,
    CLINVAR_TERMS,
    ENSEMBL_TERMS,
    GENCC_TERMS,
    GNOMAD_TERMS,
    GWAS_CATALOG_TERMS,
    OPENTARGETS_TERMS,
    PGS_TERMS,
    PUBMIND_TERMS,
    STRCHIVE_TERMS,
)


@dataclass(frozen=True)
class DerivedProducer:
    """One pass that fills one machine-produced table."""

    #: The CSV this pass writes beside the spec.
    table: str
    #: The command as an operator types it, without the binary — `"frequencies"`,
    #: `"alphagenome expression"`. A sub-app's command carries its group, because that is what is typed.
    command: str
    #: The enricher module holding the pass, so a reader can reach the code from the table.
    module: str
    #: `SourceTerms.source` tokens, in the order the pass consults them. A pass that derives its rows
    #: from tables already beside the spec rather than from a fetch names the sources those rows came
    #: from, because that is the provenance question a reader of the table is actually asking.
    sources: tuple[str, ...]
    #: `VALID_VERIFICATION_CHECKS` members this pass attests while it writes — all of them: the union
    #: over a command's producers equals the names its code passes to `ran`/`skipped`, under a walking
    #: test (RM365). Empty is honest and common: filling a table is a recording pass, and only some of
    #: them also compare something.
    checks: tuple[str, ...] = ()
    #: Why this pass writes a table another pass also writes, stated iff it shares one. Two writers of
    #: one table is the shape that needs a reason on the page rather than a reader inferring one.
    shares_table_because: str = ""
    #: `(source, lane)`: the cache lane this pass reads whose release reaches its licence row (RM373).
    #: `source` is the `SourceTerms.source` the table's rows name and `lane` the `CACHE_LANES` member
    #: that answered them; the pass writes the lane's own `release_label` into that source's
    #: `SourceRow.dataset` through `licensing.record_table_sources`, withheld when the committed rows
    #: state two releases. `test_producers.py` walks each module's lane reads against this field,
    #: so a pass that starts reading a lane names it here or in `LANES_READ_WITHOUT_A_LICENCE_ROW`.
    release_lanes: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.sources:
            raise ValueError(f"{self.command}: a producer names the source(s) its rows come from")


#: `csv -> the pass(es) that fill it`. A tuple because `gene_metrics.csv` genuinely has two writers,
#: and a dict-of-one would have hidden that behind a shape that cannot express it.
DERIVED_PRODUCERS: dict[str, tuple[DerivedProducer, ...]] = {
    "resolution.csv": (
        DerivedProducer(
            table="resolution.csv",
            command="enrich",
            module="enrich",
            # The resolver chain in the order `enrich` tries it: the cache/snapshot first, then the
            # two links that answer where it does not. The currency check can itself supply
            # a dbSNP placement. ENRICHER.md § Resolver chain is the long form.
            sources=(ENSEMBL_TERMS.source, CLINVAR_TERMS.source, GNOMAD_TERMS.source, _DBSNP_TERMS.source),
            # Every check `enrich` writes into `verification.json`, asserted equal to the names its
            # record builder passes to `ran`/`skipped` (RM365: this listed six while it wrote nine).
            # A run writes its records once, so they sit on the producer of the table the run exists
            # to fill. Two read CIViC, which `sources` above does not name because no row of this
            # table comes from it: `published_refutation` (an authored `direction` against CIViC's
            # refutations) and `evidence_status_currency` (a recorded CIViC curation status against
            # what CIViC says now).
            release_lanes=(
                (ENSEMBL_TERMS.source, "ensembl"),
                (CLINVAR_TERMS.source, "clinvar"),
                # The placement witness (RM267): no row is *answered* by it, but every row it was
                # asked about names it, so its licence row carries its release like a link's.
                (CLINVAR_GKM_TERMS.source, "clinvar_gkm"),
                # dbSNP's history lane (RM501, RM519): a row the lane placed (`authority=dbsnp`, an
                # unsupported id at its archived alleles) or a placed merge credits `dbsnp` with the lane's
                # release (`enrich/releases.py` `table_releases`). A verdict cell alone (the lane's
                # `rsid_status` on a row another source placed or left `not_found`) owes no licence row:
                # the compiler's `sources_in_use` never credits a status cell, so such a row would warn
                # `source_row_unused` on every compile; the check's witness in `verification.json` names it.
                (_DBSNP_TERMS.source, "dbsnp_history"),
            ),
            checks=(
                "reference_allele",
                "rsid_currency",
                "clinical_significance",
                "rsid_coordinate_agreement",
                "placement_agreement",
                "genome_build_agreement",
                "dataset_currency",
                "hla_allele_assignment",
                "published_refutation",
                "evidence_status_currency",
            ),
        ),
    ),
    "frequencies.csv": (
        DerivedProducer(
            table="frequencies.csv",
            command="frequencies",
            module="frequencies",
            sources=(GNOMAD_TERMS.source,),
        ),
    ),
    "gene_metrics.csv": (
        DerivedProducer(
            table="gene_metrics.csv",
            command="gene-metrics",
            module="gene_metrics",
            sources=(GNOMAD_TERMS.source,),
            release_lanes=((GNOMAD_TERMS.source, "constraint"),),
            shares_table_because=(
                "constraint and dosage sensitivity are two different measurements of one gene from two "
                "authorities, and they share a table because a consumer asks one question of it"
            ),
        ),
        DerivedProducer(
            table="gene_metrics.csv",
            command="dosage",
            module="clingen",
            sources=(CLINGEN_TERMS.source,),
            shares_table_because=(
                "ClinGen's haploinsufficiency and triplosensitivity calls are gene metrics like gnomAD's "
                "constraint, and are CC0, which is what keeps a module carrying them sellable"
            ),
        ),
    ),
    "gene_validity.csv": (
        DerivedProducer(
            table="gene_validity.csv",
            command="gene-validity",
            module="gene_validity",
            sources=(CLINGEN_TERMS.source, GENCC_TERMS.source),
            shares_table_because="Each submitter grades a gene–disease association.",
        ),
        DerivedProducer(
            table="gene_validity.csv",
            command="strchive-validity",
            module="strchive_validity",
            sources=(STRCHIVE_TERMS.source,),
            release_lanes=((STRCHIVE_TERMS.source, "strchive"),),
            shares_table_because="STRchive grades the association at an individual repeat locus.",
        ),
    ),
    "clinical_assertions.csv": (
        DerivedProducer(
            table="clinical_assertions.csv",
            command="assertions",
            module="assertions",
            sources=(CLINVAR_TERMS.source,),
            release_lanes=((CLINVAR_TERMS.source, "clinvar"),),
        ),
    ),
    "gwas_effects.csv": (
        DerivedProducer(
            table="gwas_effects.csv",
            command="gwas",
            module="gwas",
            sources=(GWAS_CATALOG_TERMS.source,),
            release_lanes=((GWAS_CATALOG_TERMS.source, GWAS_CATALOG_TERMS.source),),
            shares_table_because=(
                "writes the association rows; `opentargets enrich` fills two columns on them "
                "(`posterior_probability`, `fine_mapping_method`, RM239) and adds no row"
            ),
        ),
        DerivedProducer(
            table="gwas_effects.csv",
            command="opentargets enrich",
            module="opentargets",
            sources=(OPENTARGETS_TERMS.source,),
            release_lanes=((OPENTARGETS_TERMS.source, "opentargets"),),
            shares_table_because=(
                "fills RM239's fine-mapping posterior on rows the `gwas` pass wrote, keyed on their "
                "(variant, study), and never adds or removes an association"
            ),
        ),
    ),
    "gwas_summary_stats.csv": (
        DerivedProducer(
            table="gwas_summary_stats.csv",
            command="gwas-summary-stats",
            module="gwas_sumstats",
            # Each row names its study's own terms (`gwas_catalog:<accession>`); this is the host
            # they come from, which is the provenance a reader of the table asks about (RM609).
            sources=(GWAS_CATALOG_TERMS.source,),
        ),
    ),
    "literature.csv": (
        DerivedProducer(
            table="literature.csv",
            command="literature",
            module="literature",
            # PubMed and Europe PMC are the two registries this pass records against; Crossref answers
            # existence for what PubMed does not index (`@citation-existence`) and writes no row.
            sources=("pubmed", "europepmc"),
            checks=("citation_existence", "citation_identifier", "provenance_quote"),
        ),
    ),
    "catalog_score_terms.csv": (
        DerivedProducer(
            table="catalog_score_terms.csv",
            command="enrich",
            module="catalog_terms",
            sources=(PGS_TERMS.source,),
            checks=("scoring_digest",),
        ),
    ),
    "clin_sig_concordance.csv": (
        DerivedProducer(
            table="clin_sig_concordance.csv",
            command="enrich",
            module="concordance",
            # A derived comparison rather than a fetch: the rows come from the authorities `enrich`
            # already consulted, which is why they are named here rather than a request being implied.
            sources=(CLINVAR_TERMS.source, CIVIC_TERMS.source, PUBMIND_TERMS.source),
            checks=("clinical_significance",),
        ),
    ),
    "clin_sig_authority_calls.csv": (
        DerivedProducer(
            table="clin_sig_authority_calls.csv",
            command="enrich",
            module="concordance",
            sources=(CLINVAR_TERMS.source, CIVIC_TERMS.source, PUBMIND_TERMS.source),
            checks=("clinical_significance",),
            # RM379: each authority a written call row names, consulted, has its licence row.
            release_lanes=((CLINVAR_TERMS.source, "clinvar"), (PUBMIND_TERMS.source, "pubmind")),
            shares_table_because=(
                "the per-authority calls are the detail rows behind each concordance verdict, written by "
                "the same pass so a verdict and the calls it was computed from cannot disagree"
            ),
        ),
    ),
    "expression_effects.csv": (
        DerivedProducer(
            table="expression_effects.csv",
            command="alphagenome expression",
            module="expression",
            sources=(ALPHAGENOME_ATLAS_TERMS.source,),
        ),
    ),
    "locus_to_gene.csv": (
        DerivedProducer(
            table="locus_to_gene.csv",
            command="opentargets enrich",
            module="opentargets",
            sources=(OPENTARGETS_TERMS.source,),
            release_lanes=((OPENTARGETS_TERMS.source, "opentargets"),),
        ),
    ),
    "colocalisations.csv": (
        DerivedProducer(
            table="colocalisations.csv",
            command="opentargets enrich",
            module="opentargets",
            sources=(OPENTARGETS_TERMS.source,),
            release_lanes=((OPENTARGETS_TERMS.source, "opentargets"),),
        ),
    ),
    "consequences.csv": (
        DerivedProducer(
            table="consequences.csv",
            command="opentargets enrich",
            module="opentargets",
            sources=(OPENTARGETS_TERMS.source,),
            release_lanes=((OPENTARGETS_TERMS.source, "opentargets"),),
        ),
    ),
    # RM331 (0.8): r² between a study's proxy and its lead, in the study's one superpopulation.
    "ld_pairs.csv": (
        DerivedProducer(
            table="ld_pairs.csv",
            command="ld-pairs",
            module="ld_pairs",
            sources=(ENSEMBL_TERMS.source,),
        ),
    ),
}

#: Source tokens a producer may name that have **no** `SourceTerms`, each with the reason — because
#: the alternative is loosening the guard that caught them, which turns a designed absence into an
#: unexplained one. Both are the literature registries and both are `@per-article-terms`: a paper's
#: terms are the *article's*, not the index's, so a single `pubmed` licence constant would state a
#: claim about content the registry does not own. The guard asserts this set is exactly the shortfall,
#: so a third token cannot join them by being typed.
SOURCES_WITHOUT_TERMS: dict[str, str] = {
    "pubmed": (
        "literature terms are per article, never per index — a `pubmed` SourceTerms would make a "
        "licence claim about content PubMed does not own (`@per-article-terms`)"
    ),
    "europepmc": (
        "the same rule one index over: Europe PMC's own terms are not the terms of the articles it "
        "surfaces, and the per-article record is what `literature.csv` carries"
    ),
}

#: `(command, lane)` pairs where a pass reads a cache lane and writes no licence row for it, each with
#: the reason (RM373; keyed by command since RM379, because one run reads in one module and writes in another). The complement of `DerivedProducer.release_lanes` in the walk over each
#: module's lane reads, so a lane a pass starts reading is named in one place or the other.
LANES_READ_WITHOUT_A_LICENCE_ROW: dict[tuple[str, str], str] = {
    ("enrich", "pgs"): (
        "Catalog licences are recorded per score from the cached metadata. The lane has no shared release."
    ),
    ("enrich", "civic"): (
        "read for two checks (`published_refutation`, `evidence_status_currency`) that compare authored "
        "cells with CIViC and write no row of any table, so no licence row is owed for a derived fact"
    ),
}

#: Tables written by **every** pass rather than by one, so they have no producer row of their own.
#: `licensing.csv` is the case: `@write-the-sourcerow` says every pass that consults a source writes
#: its row there, and one that contributes nothing writes none — so naming a producer for it would be
#: naming whichever pass happened to be listed first.
WRITTEN_BY_EVERY_PASS: frozenset[str] = frozenset({"licensing.csv", "sources.csv"})


#: The compiler can read these tables before an enricher pass can fill them. Registering
#: a producer requires removing its entry here, so the table page cannot keep a stale reason.
TABLES_AWAITING_A_PRODUCER: dict[str, str] = {}


def producers_for(csv_name: str) -> tuple[DerivedProducer, ...]:
    """The pass(es) that fill `csv_name`, or an empty tuple for a table no single pass owns."""
    return DERIVED_PRODUCERS.get(csv_name, ())


#: Every source token any producer names, for a caller that wants the set rather than the mapping.
ALL_PRODUCER_SOURCES: frozenset[str] = frozenset(
    source for group in DERIVED_PRODUCERS.values() for p in group for source in p.sources
)

#: Every command any producer names, likewise — what `test_producers.py` walks the CLI against.
ALL_PRODUCER_COMMANDS: frozenset[str] = frozenset(
    p.command for group in DERIVED_PRODUCERS.values() for p in group
)
