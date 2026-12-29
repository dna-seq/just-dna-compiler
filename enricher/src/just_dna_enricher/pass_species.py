"""Which species each spec-directory pass can answer for (RM667)."""

import logging
from pathlib import Path
from typing import NamedTuple

import yaml
from just_dna_compiler.compiler.load import spec_csv_reader
from just_dna_compiler.compiler.resolution_step import RESOLUTION_CSV
from just_dna_format.layout import VERIFICATION_JSON, resolve_sidecar
from just_dna_format.spec import ModuleInfo, ModuleSpecConfig
from just_dna_format.spelling import module_taxon
from just_dna_format.verification import read_verification
from just_dna_format.vocab import check_vocab
from pydantic import TypeAdapter, ValidationError

from just_dna_enricher.ensembl_species import ENSEMBL_SPECIES
from just_dna_enricher.producers import DERIVED_PRODUCERS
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


#: Reasons a pass can refuse a module at the species gate.
SPECIES_MISMATCH_CAUSES: frozenset[str] = frozenset({"species_unstated", "taxon_outside_coverage"})


class SpeciesMismatch(ValueError):
    """The stated taxon is outside coverage, or a non-human build needs a species declaration."""

    cause: str
    """The member of SPECIES_MISMATCH_CAUSES that explains the refusal."""

    declined: SpeciesDecline | None
    """The decision a caller can carry forward without rereading the declaration. None for an unstated taxon."""

    advice: str
    """Sidecar advice to show only when reporting a refusal. A pass may continue after a decline."""

    def __init__(
        self,
        *args: object,
        declined: SpeciesDecline | None = None,
        cause: str = "taxon_outside_coverage",
        advice: str = "",
    ) -> None:
        super().__init__(*args)
        # check_vocab accepts None for optional fields. Every mismatch has a cause.
        if not isinstance(cause, str):
            raise ValueError("SpeciesMismatch cause must be a string")
        self.cause = check_vocab(cause, SPECIES_MISMATCH_CAUSES, "cause")
        self.declined = declined
        self.advice = advice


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
    "check_module_names": _Coverage("enrich", "IPD-IMGT/HLA", _HUMAN),
    "check_names": _Coverage("enrich", "IPD-IMGT/HLA", _HUMAN),
    "prepare_catalog_terms": _Coverage("enrich", "PGS Catalog", _HUMAN),
    "enrich_frequencies": _Coverage("frequencies", "gnomAD", _HUMAN),
    "model_frequencies": _Coverage("frequencies", "gnomAD", _HUMAN),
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


# DERIVED_PRODUCERS owns the checks of table producers. These passes put checks
# without producing a table. The test walks their actual record constructors.
_OTHER_CHECKS: dict[str, tuple[str, ...]] = {
    "enrich_pgx": ("allele_function",),
    "enrich_clinpgx": ("pgx_evidence_level",),
    "check_drug_labels": ("regulator_label_agreement",),
    "check_identifiers": (
        "gene_symbol_currency",
        "trait_currency",
        "gene_locus_agreement",
        "pgs_accession_currency",
        "pgs_metadata_agreement",
    ),
    "verify_acmg_sf": ("acmg_secondary_findings",),
    "check_literature_coverage": ("literature_coverage",),
    "check_repeat_bands": ("repeat_band_agreement",),
    "check_variant_impact": ("variant_impact_agreement",),
    "vrs_mint_": ("vrs_allele_id",),
}


def _pass_outputs(pass_name: str) -> tuple[set[str], set[str]]:
    """The tables a human-only pass can write and the checks it can attest."""
    coverage = PASS_SPECIES[pass_name]
    # Helpers share their caller's command. The frequency and HLA helpers only read,
    # and Catalog preparation contributes only its own part of the enrich run.
    if coverage.taxa != _HUMAN or pass_name in {"model_frequencies", "check_module_names", "check_names"}:
        return set(), set()
    tables: set[str] = set()
    checks = set(_OTHER_CHECKS.get(pass_name, ()))
    for table, producers in DERIVED_PRODUCERS.items():
        for producer in producers:
            if producer.command != coverage.command:
                continue
            if pass_name == "prepare_catalog_terms" and producer.module != "catalog_terms":
                continue
            tables.add(table)
            checks.update(producer.checks)
    if pass_name == "vrs_mint_":
        # Mint updates existing placements in place, without producing placements.
        tables.add(RESOLUTION_CSV)
    if checks:
        tables.add(VERIFICATION_JSON)
    return tables, checks


def _sidecar_advice(spec_dir: Path, *, pass_name: str) -> str:
    """Count outputs only on a mismatch. Shared CSVs count whole rows, attestations by check."""
    tables, checks = _pass_outputs(pass_name)
    found = {}
    for table in sorted(tables):
        try:
            path = resolve_sidecar(spec_dir, table)
            if path is None:
                continue
            if table == VERIFICATION_JSON:
                count = sum(record.check in checks for record in read_verification(path).records)
                unit = "record"
            else:
                with spec_csv_reader(path, error=ValueError) as rows:
                    count = sum(1 for _ in rows)
                unit = "row"
        except (OSError, ValueError):
            # A collision or unreadable file cannot supply a count and must not mask the refusal.
            continue
        if count:
            found[table] = f"{path.relative_to(spec_dir)} ({count} {unit}{'' if count == 1 else 's'})"
    if not found:
        return ""
    advice = (
        f"Found {len(found)} existing sidecar{'s' if len(found) != 1 else ''} "
        f"for this pass: {examples(list(found.values()))}. Delete files from human runs before compiling."
    )
    if RESOLUTION_CSV in found:
        advice += " Preserve manual and animal placements first."
    if VERIFICATION_JSON in found:
        advice += (
            " The record count covers only this pass."
            " Deleting the attestation also clears other checks and closure."
        )
    return advice


def require_species(spec_dir: Path | None, *, pass_name: str) -> None:
    """Refuse an uncovered stated taxon, including for a partially drafted spec.

    A human-only pass also refuses a known non-human build without a stated species.
    The assembly tells the author which line to add, never which species to query.
    """
    coverage = PASS_SPECIES[pass_name]
    if spec_dir is None or coverage.taxa is None:
        return
    # These passes also take unfinished drafts and bare tables. Check keys first so a typo cannot
    # look like an omitted species. Validate just the model field, without validating unrelated
    # scaffold fields. The assembly never supplies a stated taxon for a decline. Importing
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
        return
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise SpeciesDeclarationError(f"Cannot read species from {path}: {exc}") from exc
    # A malformed build is the compiler's to report. A contradictory declaration
    # must stop even enrich, which can continue after an ordinary coverage decline.
    raw_build = raw.get("genome_build")
    build = raw_build if isinstance(raw_build, str) else None
    build_taxon = module_taxon(None, build)
    taxon = module_taxon(species, build)
    if build_taxon is not None and taxon != build_taxon:
        raise SpeciesDeclarationError(
            f"{path}: species {species} disagrees with genome_build {build!r} (NCBI taxon {build_taxon})."
        )
    if species is not None and species not in coverage.taxa:
        raise SpeciesMismatch(
            f"{_label(pass_name)} cannot use {coverage.source} for stated species {species!r}.",
            cause="taxon_outside_coverage",
            declined=SpeciesDecline(pass_name=pass_name, source=coverage.source, species=species),
            advice=_sidecar_advice(path.parent, pass_name=pass_name),
        )
    # The words claim a human source, so they apply only to a pass whose coverage is human alone.
    if species is not None or coverage.taxa != _HUMAN:
        return
    if taxon is None:
        _logger.warning(
            "%s: The format cannot verify the species for this build. Continuing with human sources.", path
        )
    elif taxon not in _HUMAN:
        # The scientific name is read off Ensembl's production name, which covers every non-human
        # taxon ASSEMBLIES names (an equality test_ensembl_species holds); SPECIES_NAMES marks none.
        name = ENSEMBL_SPECIES[taxon].replace("_", " ").capitalize()
        raise SpeciesMismatch(
            f"{_label(pass_name)} uses {coverage.source}, which covers humans only. "
            f"{path} states no species, but its genome_build {build} is an assembly of NCBI taxon "
            f"{taxon} ({name}). Add 'species: {taxon}' to module_spec.yaml.",
            cause="species_unstated",
            advice=_sidecar_advice(path.parent, pass_name=pass_name),
        )
