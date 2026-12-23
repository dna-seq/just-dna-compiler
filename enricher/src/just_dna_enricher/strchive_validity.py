"""STRchive's locus assertions for the module's genes (RM498)."""

from pathlib import Path

from just_dna_format.spelling import gene_key

from just_dna_enricher.download import ensure_strchive_snapshot
from just_dna_enricher.gene_validity import (
    GeneValidityResult,
    GeneValidityUnavailable,
    ValidityAssertion,
    enrich_validity_assertions,
    map_classification,
    map_inheritance,
)
from just_dna_enricher.licensing import STRCHIVE_TERMS
from just_dna_enricher.locations import resolve_strchive_reference
from just_dna_enricher.pass_species import _require_species
from just_dna_enricher.strchive import StrchiveError, load_strchive_catalogue


def enrich_strchive_validity(
    spec_dir: Path,
    *,
    catalogue: Path | None = None,
    offline: bool = False,
    rederive: bool = False,
    write: bool = True,
) -> GeneValidityResult:
    """Read the STRchive lane, matching loci by gene and keeping their published assertion IDs."""
    _require_species(spec_dir, pass_name=enrich_strchive_validity.__name__)
    source = STRCHIVE_TERMS.source

    def read_catalogue(genes: list[str], unmapped: set[str]) -> tuple[list[ValidityAssertion], str]:
        if not genes:
            return [], source
        try:
            reference = catalogue or resolve_strchive_reference()
            if reference is None and not offline:
                reference = ensure_strchive_snapshot()
            if reference is None:
                raise GeneValidityUnavailable("no local STRchive snapshot")
            loaded = load_strchive_catalogue(reference)
        except (OSError, StrchiveError) as exc:
            raise GeneValidityUnavailable(str(exc)) from exc
        if not loaded.loci:
            # An empty catalogue is a failed read, never "no locus for these genes" (`@rederive-never-shortens`).
            raise GeneValidityUnavailable("the STRchive catalogue holds no loci, so it was not read")

        symbols = {gene_key(gene) for gene in genes}
        assertions = []
        for locus in loaded.loci:
            if gene_key(locus.gene) not in symbols:
                continue
            # Several words on one locus (none in the releases read) are kept verbatim and withheld: the
            # joined wording maps to no grade, so the row stays, `classification` is empty and the unmapped
            # warning names it, never a refusal and never one word picked (RM498, the maintainer).
            raw = "; ".join(locus.evidence) or None
            mode = locus.inheritance[0] if len(locus.inheritance) == 1 else None
            assertions.append(
                ValidityAssertion(
                    gene=locus.gene,
                    assertion_id=locus.locus_id,
                    disease_id=locus.disease_id,
                    disease_label=locus.disease,
                    moi=map_inheritance(mode, unmapped=unmapped),
                    classification=map_classification(raw, unmapped=unmapped, source=source),
                    classification_raw=raw,
                    submitter="STRchive",
                )
            )
        # A bare file supplies a lane but no release, just like an undated ClinGen export.
        return assertions, loaded.dataset or source

    return enrich_validity_assertions(
        spec_dir, source=source, read=read_catalogue, mode="best_effort", write=write, rederive=rederive
    )
