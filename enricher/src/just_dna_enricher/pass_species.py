"""Which species each spec-directory pass can answer for (RM667)."""

from pathlib import Path
from typing import NamedTuple

import yaml
from just_dna_compiler.compiler import SpecError


class SpeciesMismatch(ValueError):
    """The module states a taxon outside the source's coverage."""


class _Coverage(NamedTuple):
    command: str
    source: str
    taxa: frozenset[int] | None


_HUMAN = frozenset({9606})

#: Public function name to CLI command, source and covered NCBI taxa. None means species-neutral.
PASS_SPECIES: dict[str, _Coverage] = {
    "enrich": _Coverage(
        "enrich",
        "Ensembl, ClinVar, ClinVar-GKM, gnomAD, dbSNP, PGS Catalog, CIViC, PubMind, GRCh38 reference sequence and IPD-IMGT/HLA",
        _HUMAN,
    ),
    "enrich_frequencies": _Coverage("frequencies", "gnomAD", _HUMAN),
    "enrich_gene_metrics": _Coverage("gene-metrics", "gnomAD", _HUMAN),
    "enrich_dosage_sensitivity": _Coverage("dosage", "ClinGen", _HUMAN),
    "enrich_strchive_validity": _Coverage("strchive-validity", "STRchive", _HUMAN),
    "enrich_gene_validity": _Coverage("gene-validity", "ClinGen or GenCC", _HUMAN),
    "enrich_gwas": _Coverage("gwas", "GWAS Catalog", _HUMAN),
    "enrich_clinical_assertions": _Coverage("assertions", "ClinVar", _HUMAN),
    "enrich_pgx": _Coverage("pgx", "CPIC and PharmVar", _HUMAN),
    "enrich_ld_pairs": _Coverage("ld-pairs", "Ensembl LD", _HUMAN),
    "enrich_clinpgx": _Coverage("clinpgx check", "ClinPGx", _HUMAN),
    "check_drug_labels": _Coverage("clinpgx check-labels", "ClinPGx drug labels", _HUMAN),
    "check_identifiers": _Coverage("check-identifiers", "HGNC and PGS Catalog", _HUMAN),
    "verify_acmg_sf": _Coverage("check-acmg", "ACMG secondary findings", _HUMAN),
    "check_literature_coverage": _Coverage("litvar coverage", "LitVar and ClinGen Allele Registry", _HUMAN),
    "check_repeat_bands": _Coverage("check-repeat-bands", "STRchive", _HUMAN),
    "check_variant_impact": _Coverage("alphagenome check", "AlphaGenome AVI", _HUMAN),
    "enrich_expression": _Coverage("alphagenome expression", "AlphaGenome and MANE", _HUMAN),
    "enrich_opentargets": _Coverage("opentargets enrich", "Open Targets", _HUMAN),
    "draft_gene": _Coverage("draft", "CPIC", _HUMAN),
    "draft_gene_panel": _Coverage("draft-panel", "ClinVar", _HUMAN),
    "draft_gene_panel_from_pubmind": _Coverage("draft-panel", "PubMind", _HUMAN),
    "draft_panel_from_civic": _Coverage("draft-panel", "CIViC", _HUMAN),
    "draft_panel_from_mitomap_miss": _Coverage("draft-panel", "MITOMAP", _HUMAN),
    "draft_civic_citations": _Coverage("civic citations", "CIViC", _HUMAN),
    "draft_pharm_variants": _Coverage("draft-clinpgx", "ClinPGx", _HUMAN),
    "draft_repeat_loci": _Coverage("draft-repeats", "STRchive", _HUMAN),
    "draft_model_terms": _Coverage("draft-model-terms", "Ensembl strand check", _HUMAN),
    # This command itself owns the spec read and write. The minter takes rows only.
    "vrs_mint_": _Coverage("vrs mint", "GRCh38 reference sequence", _HUMAN),
    # A paper is identified by its citation, independently of the organism studied.
    "enrich_literature": _Coverage("literature", "PubMed, Europe PMC and Crossref", None),
    # These shared CLI calls only handle local data, without consulting a biological source.
    "sidecar_path": _Coverage("", "locates a table by filename", None),
    "sources_path": _Coverage("", "locates the licence table", None),
    "record_verification": _Coverage("", "persists the caller's records", None),
    "spec_genome_build": _Coverage("", "reads the declared assembly", None),
    "read_module": _Coverage("", "reads authored variants and existing placements", None),
}


def _require_species(spec_dir: Path | None, *, pass_name: str) -> None:
    """Refuse a stated taxon outside the pass's coverage, including for a partially drafted spec."""
    coverage = PASS_SPECIES[pass_name]
    if spec_dir is None or coverage.taxa is None:
        return
    # These passes also take unfinished drafts and bare tables. Read just this key, without
    # validating unrelated scaffold fields or inferring anything from the assembly. Importing
    # enrich.build_declaration here would also cycle through the clients enrich itself calls.
    path = Path(spec_dir) / "module_spec.yaml"
    try:
        raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        raise SpecError(f"Cannot read species from {path}: {exc}") from exc
    species: object = raw.get("species") if isinstance(raw, dict) else None
    if species is not None and (not isinstance(species, int) or species not in coverage.taxa):
        label = coverage.command if coverage.command == pass_name else f"{coverage.command} ({pass_name})"
        raise SpeciesMismatch(f"{label} cannot use {coverage.source} for stated species {species!r}.")
