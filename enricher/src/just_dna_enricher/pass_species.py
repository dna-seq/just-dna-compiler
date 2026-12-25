"""Which species each spec-directory pass can answer for (RM667)."""

import logging
from pathlib import Path
from typing import NamedTuple

import yaml
from just_dna_format.spec import ModuleInfo, ModuleSpecConfig
from just_dna_format.spelling import ASSEMBLIES
from pydantic import TypeAdapter, ValidationError

from just_dna_enricher.ensembl_species import ENSEMBL_SPECIES
from just_dna_enricher.verification import examples

_logger = logging.getLogger(__name__)


# The gate is also imported by clients used to build enrich.outcome. Keep the base here so
# those clients can raise its subclass without importing the orchestration package in a cycle.
class EnrichmentError(RuntimeError):
    """Enrichment could not complete because of an unreadable declaration or input table,
    a failed attestation or, in strict mode, unresolved subjects.
    """


class SpeciesDeclarationError(EnrichmentError):
    """The module's species declaration could not be read or validated."""


class SpeciesDecline(NamedTuple):
    """The pass, source and stated taxon for which a run declined to consult that source."""

    pass_name: str
    source: str
    species: int


class SpeciesMismatch(ValueError):
    """The module states a taxon outside the source's coverage."""

    declined: SpeciesDecline | None
    """The decision a caller can carry forward without rereading the declaration."""

    def __init__(self, *args: object, declined: SpeciesDecline | None = None) -> None:
        super().__init__(*args)
        self.declined = declined


class _Coverage(NamedTuple):
    command: str
    source: str
    taxa: frozenset[int] | None


_HUMAN = frozenset({9606})

#: Public function name to CLI command, source and covered NCBI taxa. None means species-neutral.
PASS_SPECIES: dict[str, _Coverage] = {
    # Resolution links in licensing.RESOLUTION_AUTHORITY_BY_LINK, plus the human checks
    # in enrich.orchestration._run_enrichment (including those independent of assembly).
    "enrich": _Coverage(
        "enrich",
        "Ensembl, ClinVar, ClinVar-GKM, gnomAD, dbSNP, PGS Catalog, CIViC, PubMind, GRCh38 reference sequence and IPD-IMGT/HLA",
        _HUMAN,
    ),
    "prepare_catalog_terms": _Coverage("enrich", "PGS Catalog", _HUMAN),
    "enrich_frequencies": _Coverage("frequencies", "gnomAD", _HUMAN),
    "enrich_gene_metrics": _Coverage("gene-metrics", "gnomAD", _HUMAN),
    "enrich_dosage_sensitivity": _Coverage("dosage", "ClinGen", _HUMAN),
    "enrich_strchive_validity": _Coverage("strchive-validity", "STRchive", _HUMAN),
    "enrich_gene_validity": _Coverage("gene-validity", "ClinGen or GenCC", _HUMAN),
    "enrich_gwas": _Coverage("gwas", "GWAS Catalog", _HUMAN),
    "enrich_gwas_summary_stats": _Coverage("gwas-summary-stats", "GWAS Catalog summary statistics", _HUMAN),
    "enrich_clinical_assertions": _Coverage("assertions", "ClinVar", _HUMAN),
    "enrich_pgx": _Coverage("pgx", "CPIC and PharmVar", _HUMAN),
    "enrich_ld_pairs": _Coverage("ld-pairs", "Ensembl LD", _HUMAN),
    "enrich_clinpgx": _Coverage("clinpgx check", "ClinPGx", _HUMAN),
    "check_drug_labels": _Coverage("clinpgx check-labels", "ClinPGx drug labels", _HUMAN),
    "check_identifiers": _Coverage("check-identifiers", "HGNC, PGS Catalog and OLS4/EFO", _HUMAN),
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
    "draft_model_terms": _Coverage("draft-model-terms", "supplement and Ensembl strand check", _HUMAN),
    "draft_from_gwas": _Coverage("draft-gwas", "GWAS Catalog", _HUMAN),
    # This command itself owns the spec read and write. The minter takes rows only.
    "vrs_mint_": _Coverage("vrs mint", "GRCh38 reference sequence", _HUMAN),
    # A paper is identified by its citation, independently of the organism studied.
    "enrich_literature": _Coverage("literature", "PubMed, Europe PMC and Crossref", None),
}


_SPECIES: TypeAdapter[int | None] = TypeAdapter(ModuleSpecConfig.model_fields["species"].rebuild_annotation())


def _edit_distance(key: str, field: str) -> int:
    """Levenshtein distance, retaining only the previous row of prefix distances."""
    previous = list(range(len(field) + 1))
    for i, char in enumerate(key, 1):
        row = [i]
        for j, other in enumerate(field, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (char != other)))
        previous = row
    return previous[-1]


def _unknown_key(key: str) -> str:
    if key in ModuleInfo.model_fields:
        return f"{key} (a module: field)"
    # A longer length gap alone costs more than two edits. Break ties by field name.
    candidates = (field for field in ModuleSpecConfig.model_fields if abs(len(field) - len(key)) <= 2)
    distance, field = min(((_edit_distance(key, field), field) for field in candidates), default=(3, ""))
    return f"{key} (did you mean {field}?)" if distance <= 2 else key


def _unknown_keys(raw: dict[object, object]) -> list[str]:
    """Let the model judge keys without running draft values through its placeholder checks."""
    unknown = []
    try:
        ModuleSpecConfig.model_validate(dict.fromkeys(raw))
    except ValidationError as exc:
        for error in exc.errors():
            if error["type"] == "invalid_key":
                # Pydantic can stringify a non-string location. Its input is the YAML key itself.
                unknown.append(f"non-string key {error['input']!r}")
            elif error["type"] == "extra_forbidden":
                unknown.append(_unknown_key(str(error["loc"][0])))
    return sorted(unknown)


def _label(pass_name: str) -> str:
    coverage = PASS_SPECIES[pass_name]
    return coverage.command if coverage.command == pass_name else f"{coverage.command} ({pass_name})"


def _refuse_stated_species(spec_dir: Path | None, *, pass_name: str) -> dict[object, object] | None:
    """Refuse a stated taxon outside the pass's coverage; return the spec's mapping when it states none.

    A command that gates ahead of a pass which gates again calls this rather than `require_species`,
    so the pass's own gate is the one that warns and a run warns once. `None` means there is nothing
    to warn about: no spec file, a species-neutral pass, or a stated taxon the pass covers.
    """
    coverage = PASS_SPECIES[pass_name]
    if spec_dir is None or coverage.taxa is None:
        return None
    # These passes also take unfinished drafts and bare tables. Check keys first so a typo cannot
    # look like an omitted species. Validate just the model field, without validating unrelated
    # scaffold fields. The assembly never supplies a taxon to refuse on. Importing
    # enrich.build_declaration here would also cycle through the clients enrich itself calls.
    path = Path(spec_dir) / "module_spec.yaml"
    try:
        raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("module_spec.yaml must be a mapping")
        unknown = _unknown_keys(raw)
        if unknown:
            raise ValueError(f"{len(unknown)} unknown top-level key(s): {examples(unknown)}")
        species = _SPECIES.validate_python(raw.get("species"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise SpeciesDeclarationError(f"Cannot read species from {path}: {exc}") from exc
    if species is None:
        return raw
    if species not in coverage.taxa:
        raise SpeciesMismatch(
            f"{_label(pass_name)} cannot use {coverage.source} for stated species {species!r}.",
            declined=SpeciesDecline(pass_name=pass_name, source=coverage.source, species=species),
        )
    return None


def require_species(spec_dir: Path | None, *, pass_name: str) -> None:
    """Refuse a stated taxon outside the pass's coverage, including for a partially drafted spec.

    A module stating no species while its `genome_build` is a known assembly of another taxon is not
    refused (D31: the stated species decides): the pass runs and warns once that what it writes is
    human. The assembly is read only to word that warning.
    """
    raw = _refuse_stated_species(spec_dir, pass_name=pass_name)
    coverage = PASS_SPECIES[pass_name]
    build = raw.get("genome_build") if raw is not None else None
    # A malformed build is the compiler's to report; here it only means there is nothing to warn about.
    assembly = ASSEMBLIES.get(build) if isinstance(build, str) else None
    # The words claim a human source, so they are said only for a pass whose coverage is human alone.
    if (
        spec_dir is not None
        and coverage.taxa == _HUMAN
        and assembly is not None
        and assembly.taxon not in _HUMAN
    ):
        # The scientific name is read off Ensembl's production name, which covers every non-human
        # taxon ASSEMBLIES names (an equality test_ensembl_species holds); SPECIES_NAMES marks none.
        name = ENSEMBL_SPECIES[assembly.taxon].replace("_", " ").capitalize()
        _logger.warning(
            "%s uses %s, which covers humans only. %s states no species, but its genome_build %s is an "
            "assembly of NCBI taxon %s (%s), so the rows and checks this pass writes are human facts. "
            "Add 'species: %s' to module_spec.yaml; the pass then refuses instead.",
            _label(pass_name),
            coverage.source,
            Path(spec_dir) / "module_spec.yaml",
            build,
            assembly.taxon,
            name,
            assembly.taxon,
        )
