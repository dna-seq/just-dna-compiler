"""`validate_spec` and the validation pass behind it, plus the overlay loader and its targets."""

import csv
from collections.abc import Iterable
from pathlib import Path

from just_dna_format.ancestry_panel import (
    AncestryAxisRow,
    AncestryGroupRow,
    AncestryLoadingRow,
    AncestryMarkerRow,
    AncestryPersonRow,
)
from just_dna_format.assertions import ClinicalAssertionRow
from just_dna_format.base import DEFAULT_GENOME_BUILD, Companion, half_stated
from just_dna_format.concordance import ClinSigAuthorityCallRow, ClinSigConcordanceRow
from just_dna_format.consequences import ConsequenceRow
from just_dna_format.derive import under_panel_significance
from just_dna_format.findings import CodedError, CodedWarning, restate_error
from just_dna_format.frequency import FrequencyRow
from just_dna_format.gene_metrics import GeneMetricsRow
from just_dna_format.gene_validity import GeneValidityRow
from just_dna_format.gwas import GwasEffectRow, GwasSummaryStatRow
from just_dna_format.keys import KeyVariant, key_variant
from just_dna_format.layout import DERIVED_SUBDIR, DRAFT_ROWS_CSV, sidecar_candidates
from just_dna_format.literature import LiteratureRow
from just_dna_format.locus_genes import ColocalisationRow, LocusToGeneRow
from just_dna_format.manifest import PanelProvenance
from just_dna_format.meta import MetaRow
from just_dna_format.overrides import (
    LOSSY_OVERLAY_TABLES,
    OVERRIDABLE_TABLES,
    VINDICATING_OVERLAY_TABLES,
    OverrideRow,
    apply_overrides,
    update_targets,
)
from just_dna_format.pgs import CatalogScoreTermRow, PgsRow
from just_dna_format.pgx import AlleleFunctionRow, DiplotypeRow, HaplotypeOpenPositionRow, HaplotypeRow
from just_dna_format.resolution import ResolutionRow
from just_dna_format.scoring import ModelTermRow, ScoreReferenceRow
from just_dna_format.sources import SourceRow
from just_dna_format.spec import RESERVED_FLAGS, StudyRow, VariantRow
from just_dna_format.spelling import (
    ASSEMBLIES,
    ASSEMBLY_CONTIGS,
    distinct_spellings,
    fold_chrom,
    gene_key,
    module_taxon,
)
from just_dna_format.sv_extents import SvExtentRow
from pydantic import BaseModel

from just_dna_compiler.compiler.allele_checks import (
    _apply_symbolic_drops,
    _check_allele_membership,
    _check_genotype_coverage,
    _check_p_value_num,
    _check_study_effect_alleles,
    _check_symbolic_alleles,
    _symbolic_findings,
)
from just_dna_compiler.compiler.ancestry_checks import _check_ancestry_panel
from just_dna_compiler.compiler.binning_checks import (
    _check_binning_deprecations,
    _check_binning_grounding,
    _check_measure_shape,
)
from just_dna_compiler.compiler.catalog_scores import _check_scores
from just_dna_compiler.compiler.fact_checks import (
    FACT_CONTRADICTION_FIELDS,
    _check_ba1_lint,
    _check_fact_rows_contradict,
    _check_frequency_arithmetic,
    _check_gene_metrics_arithmetic,
    _check_gene_validity_currency,
    _classify_deferred_overlay_updates,
    _cross_check_clin_sig_concordance,
    _cross_check_clinical_assertions,
    _cross_check_frequencies,
    _cross_check_gene_metrics,
    _cross_check_gene_validity,
    _cross_check_gwas_effects,
    _cross_check_gwas_summary_stats,
    _cross_check_literature,
    _cross_check_opentargets,
    _cross_check_resolution,
)
from just_dna_compiler.compiler.load import (
    _cells_as_loaded,
    _load_csv_rows,
    _load_yaml,
    _stated_build_and_species,
    _unreadable_csv,
    load_authored_table,
    surplus_cells,
)
from just_dna_compiler.compiler.manifest import (
    _check_declared_license_agrees,
    _check_license_gate,
    _concordance_warnings,
    _logo_source,
    _provenance_source,
    _readme_source,
    _source_checks,
    _verification_block,
    ancillary_errors,
    build_disagreement_error,
    discover_logs,
    module_stats,
    sources_in_use,
)
from just_dna_compiler.compiler.meta import build_meta, member_tables
from just_dna_compiler.compiler.parquets import _study_units
from just_dna_compiler.compiler.positional import (
    _GENE_BEARING_TABLE_KINDS,
    _apply_positional_resolution,
    _check_positional_joinability,
)
from just_dna_compiler.compiler.resolution_step import (
    _no_table_reasons,
    identity_after_resolution,
    ploidy_after_resolution,
    read_resolution,
    resolve_variants,
    unplaced_refusal,
)
from just_dna_compiler.compiler.scoring import _check_scoring
from just_dna_compiler.compiler.subjects import (
    RESOLUTION_SUBJECT_KEYS,
    ModuleSubjects,
    _StudyIndex,
    module_subjects,
)
from just_dna_compiler.compiler.sv_extent_checks import check_sv_extents
from just_dna_compiler.compiler.table_checks import (
    _KNOWN_SPEC_FILES,
    _SIGN_TABLES,
    _check_breed_on_human_module,
    _check_derived_species,
    _check_misspelled_tables,
    _check_phenotype_classes,
    _check_population_without_ancestry,
    _check_row_signs,
    _check_study_effect_directions,
    _check_variant_without_study,
    _cross_validate_haplotype_definitions,
    _cross_validate_open_positions,
    _cross_validate_studies,
    _diplotype_ambiguities,
    _examples,
    _open_sites_after_fill,
    _phase_ambiguity_warnings,
    _validate_table_kind,
)
from just_dna_compiler.compiler.tables import (
    _AXES_CSV,
    _DERIVED_FILES,
    _FACT_TABLES,
    _GROUPS_CSV,
    _LOADINGS_CSV,
    _MARKERS_CSV,
    _PANEL_COMPANIONS,
    _PANEL_SITE_MODELS,
    _PEOPLE_CSV,
    _PROVENANCE_FILE,
    AUTHORED_NON_KIND_TABLES,
    BA1_ALLELE_FREQUENCY_THRESHOLD,
    CATALOG_SCORE_TERMS_CSV,
    META_CSV,
    MODEL_ORGANISMS_CSV,
    OVERRIDES_CSV,
    SCORE_REFERENCES_CSV,
    SV_EXTENTS_CSV,
    TABLE_KINDS,
    _fact_rows,
    _locate_sidecar,
    _model_rows,
    _Tables,
)
from just_dna_compiler.compiler.trait_fact_checks import _TRAIT_TABLES, _check_trait_facts
from just_dna_compiler.compiler.variant_checks import (
    _check_build_coordinates,
    _check_conclusion_genotypes,
    _check_contig_ploidy,
    _check_variant_contigs,
    _CoordinateTable,
    _cross_validate_variants,
    restamp_for_build,
)
from just_dna_compiler.compiler.vcf_checks import (
    _check_missing_allele_marker,
    _check_qual_floor_on_reference_evidence,
    _check_vcf_pointers,
)
from just_dna_compiler.models import ValidationResult, _Stat
from just_dna_compiler.resolution import _other_ambiguous_warnings, names_locus, withdrawn_key_refusals


def load_overlay(spec_dir: Path) -> tuple[list[OverrideRow], list[str], list[str]]:
    """Read `overrides.csv` and answer with `(rows, errors, warnings)` (RM124).

    **Public since RM136**, because the enricher needs it: an author who corrects a derived cell
    through the overlay must not go on being told the same finding by the tier that writes the file.
    Private, it would have been reached into the way `load_spec` was before S74, or — worse —
    reimplemented in the enricher, which is the drift the overlay's own design refuses.

    One loader for both public entry points, because both have to read it and a second copy is where
    `validate` and `compile` learn to disagree — the parity rule this module keeps re-learning
    (`@validate-refuses-all`). Everything it reports is structural: the rows parse or they do not, the
    key is duplicated or it is not, a key group carries one operation or several. Nothing here
    consults a derived table, which is what keeps every finding identical on both laps of a round
    trip.

    The body is `load_authored_table`'s, the one every authored table outside the table kinds shares
    (RM357); the overlay's own part is its registry entry's `row_checks`, `overlay_coherence_errors`.
    """
    rows, errors, warnings = load_authored_table(spec_dir, OVERRIDES_CSV)
    return _model_rows(rows, OverrideRow), errors, warnings


def _overlay_targets_missing(overrides: list[OverrideRow], applied: set[str]) -> list[str]:
    """Warn about an overlay row naming a derived table this module does not carry.

    **The overlay lies on a table the module carries; it never creates one.** That is the scoping
    decision and not an omission: a table's rows come from the pass that derives them, and inventing a
    whole sidecar out of corrections would make the compiler a producer of facts, which is the line
    Principle 2 draws. Warning rather than refusing, in both modes, because the honest reading is
    ambiguous — the pass that writes the table may simply not have been run yet.
    """
    named = {row.table for row in overrides}
    missing = sorted(named - applied)
    if not missing:
        return []
    return [
        CodedWarning(
            "overlay_targets_missing_table",
            f"{OVERRIDES_CSV} corrects {', '.join(missing)}, which this module does not carry. An "
            f"overlay lies on top of a derived table and never creates one, so those rows change "
            f"nothing. Run the pass that writes the table, or drop the override rows.",
        )
    ]


def _panel_provenance_warnings(panel: PanelProvenance, variants: list[VariantRow]) -> list[str]:
    """Compare the two authored lists and the positive evidence in variants.csv."""
    if not panel.genes_unmatched:
        return []
    requested = {gene_key(gene) for gene in panel.genes}
    matching_genes = (
        row.gene
        for row in variants
        if under_panel_significance(row.effective_clin_sig, panel.significance) is True
    )
    rows = ModuleSubjects(genes=tuple(distinct_spellings(matching_genes, "gene")))
    unmatched: dict[str, str] = {}
    for gene in panel.genes_unmatched:
        if gene.strip():
            unmatched.setdefault(gene_key(gene), gene)
    outside = [gene for key, gene in unmatched.items() if key not in requested]
    matched = [gene for gene in unmatched.values() if rows.names_gene(gene)]
    warnings: list[str] = []
    if outside:
        warnings.append(
            CodedWarning(
                "panel_unmatched_not_requested",
                f"panel_provenance: {len(outside)} genes_unmatched entries are absent from the requested genes "
                f"({_examples(outside)}). Correct the requested or unmatched list.",
            )
        )
    if matched:
        warnings.append(
            CodedWarning(
                "panel_unmatched_has_rows",
                f"panel_provenance: {len(matched)} genes_unmatched entries already appear in variants.csv "
                f"under significance [{', '.join(panel.significance)}] ({_examples(matched)}). To refresh the block, re-run draft-panel.",
            )
        )
    return warnings


def _study_unit_conflicts(
    variants: list[VariantRow], study_index: _StudyIndex
) -> Iterable[tuple[KeyVariant, list[StudyRow], tuple[str, ...]]]:
    """Yield each disagreeing weights join with its supporting rows in authored order."""
    for variant in variants:
        if variant.variant_key is None:
            continue
        # Genotypes can supply different handles. Pooling their studies could report a
        # disagreement even when every individual weights row carries a unanimous unit.
        supporting = study_index.supporting(variant)
        units = _study_units(supporting)
        if len(units) > 1:
            yield key_variant(variant.variant_key), supporting, units


def _check_study_effect_units(
    variants: list[VariantRow], study_index: _StudyIndex, *, before_fill: list[VariantRow] | None = None
) -> list[str]:
    """Check the actual weights joins, then count each disagreeing site once across genotypes."""
    # The same index orders both sets of studies identically. Compare the joins before
    # grouping by key: a new study can repeat a unit already present (RM639).
    seen: dict[KeyVariant, list[list[StudyRow]]] = {}
    if before_fill is not None:
        for key, supporting, _ in _study_unit_conflicts(before_fill, study_index):
            if supporting not in seen.setdefault(key, []):
                seen[key].append(supporting)
    conflicts: dict[KeyVariant, tuple[str, ...]] = {}
    for key, supporting, units in _study_unit_conflicts(variants, study_index):
        if supporting not in seen.get(key, ()):
            conflicts.setdefault(key, units)
    if not conflicts:
        return []
    details = []
    for key, units in conflicts.items():
        quoted = [repr(unit) for unit in units]
        shown = " and ".join(quoted) if len(units) == 2 else f"{len(units)} units, {_examples(quoted)}"
        details.append(f"{key} ({shown})")
    scope = ""
    if before_fill is not None:
        scope = (
            "This count includes only new sites where study identifiers became one shared locus through the "
            "deprecated ensembl_cache placement. Use just-dna-enricher enrich to produce a resolution.csv "
            "so the pre-flight checks these placements too. "
        )
    return [
        CodedWarning(
            "study_effect_units_disagree",
            f"{len(conflicts)} site(s) have conflicting study effect units after whitespace normalization "
            f"({_examples(details)}). {scope}Check the spellings in studies.csv or accept a null effect_unit "
            "in weights.parquet.",
        )
    ]


_DRAFT_RECORD_PREFIX = "Kept beside the spec, never carried (the enricher's draft record)"
_UNCARRIED_FILES_PREFIX = "Files not carried into the artifact and not uploaded"


def _entry_identity(path: Path) -> tuple[int, int] | None:
    """The directory entry a path reaches, as `(st_dev, st_ino)`, the link itself for a symlink; `None` if absent."""
    if not path.exists(follow_symlinks=False):
        return None
    stat = path.lstat()
    return stat.st_dev, stat.st_ino


def _uncarried_files_info(spec_dir: Path, *, shipped: Iterable[Path | None]) -> list[str]:
    """Name every file directly in the spec root or `derived/` that is neither read nor carried (RM678).

    A roster, not a finding: every name is listed, because a cap at a few sorted examples hides the one
    file the author meant to publish behind notes that sort first. Hidden files (`.gitignore`,
    `.DS_Store`) are a repository's or an editor's, never module content, and are left out so a
    git-backed module does not print one every run. Logs under `logs/` have their own report.
    The enricher reads its own draft record, so name it separately from unknown files (RM729).
    """
    root = spec_dir.resolve()
    # Provenance, like the README and logo, can be displaced by an explicit source. Compare the
    # selected paths, not their basenames: an external file can have the same name as a local one.
    known = {root / name for name in _KNOWN_SPEC_FILES - {_PROVENANCE_FILE}}
    known.update(path for csv in _DERIVED_FILES for path in sidecar_candidates(root, csv))
    # Resolve directories so an explicit path and a spec reached through ".." agree. Keep each
    # filename as given: shipping a symlink does not also ship its target under the target's name.
    known.update(path.parent.resolve() / path.name for path in shipped if path is not None)
    # Compare the entries the known paths reach, not their spellings: on a case-insensitive filesystem
    # `README.md` opens the `Readme.md` that `iterdir` returns, and that file is read and shipped.
    # `lstat` keeps a symlink's own entry, so its target is still named under the target's name.
    reached = {identity for path in known if (identity := _entry_identity(path)) is not None}
    draft_paths = set(sidecar_candidates(root, DRAFT_ROWS_CSV))
    drafts: list[str] = []
    names: list[str] = []
    for directory in (root, root / DERIVED_SUBDIR):
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if not path.is_file() or path.name.startswith(".") or _entry_identity(path) in reached:
                continue
            name = path.relative_to(root).as_posix()
            if path in draft_paths:
                drafts.append(name)
            else:
                names.append(name)

    notices: list[str] = []
    if names:
        # Keep the notice on one line even when a filename contains a newline.
        labels = [name if name.isprintable() else repr(name) for name in sorted(names)]
        notices.append(f"{_UNCARRIED_FILES_PREFIX} ({len(names)}): {', '.join(labels)}")
    if drafts:
        notices.append(f"{_DRAFT_RECORD_PREFIX}: {', '.join(sorted(drafts))}")
    return notices


def validate_spec(
    spec_dir: Path,
    authority_keys: Iterable[str] | None = None,
    *,
    strict: bool = False,
    resolve_with_ensembl: bool = True,
    ba1_threshold: float = BA1_ALLELE_FREQUENCY_THRESHOLD,
    log_files: list[Path] | None = None,
) -> ValidationResult:
    """Validate a module spec directory without producing output.

    `authority_keys` (inject-only) is the set of consumer/registry-owned identity keys to strip from
    the authored `module:` block before validation — pass `just_dna_format.normalize.
    IDENTITY_AUTHORITY_KEYS` (or your own set) so a legacy spec carrying `namespace:`/`owner:`/
    `canonical_id:` validates; the format applies none by default. Stripped keys are surfaced on
    `.info`. Everything else still trips `extra="forbid"`.

    `strict` mirrors `compile_module`'s flag and exists for one reason: several checks are a **mode
    ladder** (warning in `best_effort`, error in `strict`), so without a mode here the pre-flight
    could not answer the question the author actually asked — the documented order is `validate` then
    `compile --strict`, and a modeless `validate` is a pre-flight for the *other* compile.

    **It mirrors `compile_module`'s severities exactly, which is not the same as changing severity
    only** — this said the latter, in both of the two docstrings carrying it, and it was false
    (RM218). Two findings are *aggregates* with no `best_effort` counterpart sentence: the
    unresolved-position refusal (`strict compile: N variant(s) …`) and `build_disagreement_error`.
    Their `best_effort` rung is a different sentence — the per-subject `rsid_unresolved` warning,
    which fires in **both** modes — so under `strict` the aggregate is genuinely *added* rather than
    promoted. The contract the two commands share is that **`validate(strict=x)` and
    `compile(strict=x)` reach the same verdict**, not that the two modes of `validate` differ by a
    severity column.

    `resolve_with_ensembl` mirrors it for the same reason and is passed through by `compile_module`.
    The pre-flight applies the injected table to the positional 0.4 tables (RM43), and that decides
    whether their rows are reported as unjoinable — so a `validate` that ignored the master resolution
    switch would be *more optimistic* than the compile it precedes, which is the disagreement
    direction the parity rule exists to prevent.

    `ba1_threshold` mirrors it too (RM367): the ACMG BA1 lint is warning-only, but the pre-flight owes
    the same findings as the compile it precedes, and this number decides which variants it names.

    Pass the same explicit `log_files` as the compile to check their readability instead of discovering logs.

    Stats include `genes`/`categories` as lists (filtering None) plus `variant_count`,
    `gene_count`, `study_count`, and the ClinVar quality counts
    (`clinvar_count`/`pathogenic_count`/`benign_count`) — the fields the manifest needs. See
    `ValidationResult.stats` for the full key contract.

    `warnings` is the complete list, unchanged; `carried` names the subset an author cannot clear and
    `warnings_summary` counts them by code (RM131). A caller that wants to keep *building* on this
    run's findings — as `compile_module` and `close_module` do — calls `_validate_spec` instead, for
    the reason given there.
    """
    return _validate_spec(
        spec_dir,
        authority_keys,
        strict=strict,
        resolve_with_ensembl=resolve_with_ensembl,
        ba1_threshold=ba1_threshold,
        log_files=log_files,
    )[0]


def _authored_contig_errors(path: Path, *, genome_build: str) -> list[str]:
    """Recover the loader's locations and original spellings on a build or row refusal.

    Loaded rows have already lost both the prefix and any rows that failed another field's
    validation. A contig outside the union already has the loader's own field error: `row_rejected`, or
    `contig_not_in_build` for a scaffold only another build names (`load._names_another_builds_contig`).

    Coded `contig_not_in_build`, not `row_rejected` (RM378, the pm's read): the row model accepted a
    contig some build names, and the module's build refused it, which is the refusal a consumer
    looking for a wrong build keys on, authored or filled.
    """
    errors: list[str] = []
    with path.open(encoding="utf-8", newline="") as stream:
        for line, raw in enumerate(csv.DictReader(stream), start=2):
            if surplus_cells(raw):
                continue
            cell = _cells_as_loaded(raw).get("chrom")
            if fold_chrom(cell) not in ASSEMBLY_CONTIGS:
                continue
            try:
                VariantRow.validate_chrom(cell, genome_build=genome_build)
            except ValueError as exc:
                errors.append(
                    CodedError("contig_not_in_build", f"variants.csv line {line} [chrom]: Value error, {exc}")
                )
    return errors


def _validate_spec(
    spec_dir: Path,
    authority_keys: Iterable[str] | None = None,
    *,
    strict: bool = False,
    resolve_with_ensembl: bool = True,
    legacy_reference: bool = False,
    ba1_threshold: float = BA1_ALLELE_FREQUENCY_THRESHOLD,
    log_files: list[Path] | None = None,
    provenance_file: Path | None = None,
    logo_file: Path | None = None,
    readme_file: Path | None = None,
    refused: dict[str, set[int]] | None = None,
) -> tuple[ValidationResult, list[str]]:
    """`validate_spec`'s body, plus the findings list the result cannot carry back out.

    `log_files`/`provenance_file`/`logo_file`/`readme_file` are `compile_module`'s explicit ancillary
    files, judged here before the compile writes anything (RM367); left `None`, discovery finds them
    beside the spec, as the compile's would.

    `legacy_reference` is `compile_module` saying it holds the deprecated `ensembl_cache`. With no
    `resolution.csv`, that reference is what places the rows, and this pre-flight cannot see it, so the
    coverage judgement (per-subject warnings and the `strict` aggregate) is left to the compile, which
    asks it after resolution. Since RM359 the pre-flight runs in the compile's mode, and without this
    it refused every rsID-only row the reference was about to place.

    Pydantic coerces a `CodedWarning` to a plain `str` on its way into `ValidationResult.warnings`, which
    is right for the published surface and fatal for a caller that seeds its own channel from this
    one: `compile_module` starts from the pre-flight's warnings and keeps appending, and a seed that
    had lost its codes would arrive at `classify` unclassified. So the classified list comes back
    beside the result, and the two public entry points that continue a run take it.

    `authority_keys` (inject-only) is the set of consumer/registry-owned identity keys to strip from
    the authored `module:` block before validation — pass `just_dna_format.normalize.
    IDENTITY_AUTHORITY_KEYS` (or your own set) so a legacy spec carrying `namespace:`/`owner:`/
    `canonical_id:` validates; the format applies none by default. Stripped keys are surfaced on
    `.info`. Everything else still trips `extra="forbid"`.

    `strict` mirrors `compile_module`'s flag and exists for one reason: several checks are a **mode
    ladder** (warning in `best_effort`, error in `strict`), so without a mode here the pre-flight
    could not answer the question the author actually asked — the documented order is `validate` then
    `compile --strict`, and a modeless `validate` is a pre-flight for the *other* compile.

    **It mirrors `compile_module`'s severities exactly, which is not the same as changing severity
    only** — this said the latter, in both of the two docstrings carrying it, and it was false
    (RM218). Two findings are *aggregates* with no `best_effort` counterpart sentence: the
    unresolved-position refusal (`strict compile: N variant(s) …`) and `build_disagreement_error`.
    Their `best_effort` rung is a different sentence — the per-subject `rsid_unresolved` warning,
    which fires in **both** modes — so under `strict` the aggregate is genuinely *added* rather than
    promoted. The contract the two commands share is that **`validate(strict=x)` and
    `compile(strict=x)` reach the same verdict**, not that the two modes of `validate` differ by a
    severity column.

    `resolve_with_ensembl` mirrors it for the same reason and is passed through by `compile_module`.
    The pre-flight applies the injected table to the positional 0.4 tables (RM43), and that decides
    whether their rows are reported as unjoinable — so a `validate` that ignored the master resolution
    switch would be *more optimistic* than the compile it precedes, which is the disagreement
    direction the parity rule exists to prevent.

    Stats include `genes`/`categories` as lists (filtering None) plus `variant_count`,
    `gene_count`, `study_count`, and the ClinVar quality counts
    (`clinvar_count`/`pathogenic_count`/`benign_count`) — the fields the manifest needs. See
    `ValidationResult.stats` for the full key contract.
    """
    spec_dir = Path(spec_dir)
    all_errors: list[str] = []
    all_warnings: list[str] = []
    all_info: list[str] = []

    if not spec_dir.is_dir():
        return (
            ValidationResult(
                valid=False,
                errors=[CodedError("spec_dir_missing", f"Spec directory does not exist: {spec_dir}")],
            ),
            [],
        )

    all_warnings.extend(_check_misspelled_tables(spec_dir))
    # The files that ship beside the parquets (RM367): the compile judged them while copying them, after
    # the parquets were written, and this pass never read them. Read-only here, with the compile's words.
    all_errors.extend(
        ancillary_errors(
            spec_dir,
            provenance_file=provenance_file,
            logo_file=logo_file,
            readme_file=readme_file,
            log_files=log_files,
            warnings_out=all_warnings,
        )
    )
    logs, log_warnings = discover_logs(spec_dir, log_files)
    all_warnings.extend(log_warnings)
    notices = _uncarried_files_info(
        spec_dir,
        shipped=[
            _provenance_source(spec_dir, provenance_file),
            _logo_source(spec_dir, logo_file),
            _readme_source(spec_dir, readme_file),
            *(source for _, source in logs),
        ],
    )
    all_info.extend(notices)

    config, yaml_errors, dropped_authority = _load_yaml(spec_dir / "module_spec.yaml", authority_keys)
    all_errors.extend(yaml_errors)
    if dropped_authority:
        all_info.append(
            f"dropped injected authority keys from module: block (registry-stamped, not authored): "
            f"{dropped_authority}"
        )
    # `module.version` is advisory (the registry stamps the canonical Identity.version) and is COERCED
    # to SemVer by `ModuleInfo` since 0.5 (RM17). Report the rewrite rather than performing it here:
    # the model already did it, and `version_coerced_from` is how it says so. A clean
    # MAJOR.MINOR.PATCH coerces to itself and stays silent.
    if config is not None and config.module.version_coerced_from:
        all_warnings.append(
            CodedWarning(
                "module_version_coerced",
                f"module.version {config.module.version_coerced_from!r} was read as SemVer "
                f"{config.module.version!r}. It is advisory either way — the registry stamps the "
                f"canonical version on publish — but the module now compiles under the coerced value.",
            )
        )

    # The build every authored row below is loaded as being on. `config` is None when the yaml itself
    # failed to load; `validate` reports every problem it can rather than stopping at the first, so the
    # rows still have to be loaded somehow. The build and taxon the file states are read raw then, so a
    # dog module refused for one key is not also refused once per row on the human default (RM679).
    if config is not None:
        declared_build, species = config.genome_build, config.species
        build_stated = "genome_build" in config.model_fields_set
    else:
        build_stated, stated_build, species = _stated_build_and_species(spec_dir / "module_spec.yaml")
        declared_build = stated_build or DEFAULT_GENOME_BUILD
    if not build_stated and species is not None and species != 9606:
        # No row can be judged on the human default. Stop before loading or resolving coordinates on
        # an assembly the author never stated, whether or not the rest of the yaml loaded (RM679).
        builds = sorted(name for name, entry in ASSEMBLIES.items() if entry.taxon == species)
        message = (
            f"module_spec.yaml: the module states species {species} and no genome_build. "
            f"The default is human {declared_build}. State the assembly in genome_build."
        )
        if builds:
            message += f" Known assemblies ({len(builds)}): {', '.join(builds)}."
        all_errors.append(CodedError("species_without_genome_build", message))
        return (
            ValidationResult(valid=False, errors=all_errors, warnings=all_warnings, info=all_info),
            all_warnings,
        )
    if config is not None:
        taxon = module_taxon(None, declared_build)
        if config.species is None:
            advice = (
                f"Add 'species: {taxon}' or the NCBI taxon id for your organism."
                if taxon is not None
                else "Add the NCBI taxon id of your organism."
            )
            message = (
                f"module_spec.yaml: missing species. {advice} "
                "If the module was closed, run 'close' again after the edit."
            )
            if taxon == 9606:
                message += " A module published before 0.14 needs no edit because it already reads as human."
            all_warnings.append(CodedWarning("missing_species", message))
        if not build_stated:
            all_warnings.append(
                CodedWarning(
                    "missing_genome_build",
                    f"module_spec.yaml: missing genome_build. Add 'genome_build: {declared_build}' "
                    "or the assembly used for your coordinates.",
                )
            )
        if taxon is None:
            names = sorted(ASSEMBLIES)
            match = next((name for name in names if name.casefold() == declared_build.casefold()), None)
            suggestion = f", did you mean {match!r}?" if match else "."
            all_warnings.append(
                CodedWarning(
                    "unknown_genome_build",
                    f"module_spec.yaml: unknown genome_build {declared_build!r}{suggestion} "
                    f"Known spellings ({len(names)}): {', '.join(names)}. "
                    "Check the spelling. The format cannot verify the species for this build.",
                )
            )
        elif config.species is not None and config.species != taxon:
            all_errors.append(
                CodedError(
                    "species_disagrees_with_build",
                    f"module_spec.yaml: species {config.species} disagrees with genome_build "
                    f"{declared_build!r} (NCBI taxon {taxon}).",
                )
            )

    # A module composes from optional table kinds (RM2): variants.csv is no longer mandatory — a PGx /
    # PharmGKB / PRS module carries only its own table(s). Load whatever is present.
    variants_path = spec_dir / "variants.csv"
    has_variants = variants_path.exists()
    variants: list[VariantRow] = []
    # The present tables some row of which did not load (or which hold none). Which subjects such a table
    # names is unknown, so nothing may be called absent from it (RM564). Every check below that says
    # *nothing here matches* asks this set about the tables it looked in, and withholds that claim alone:
    # what it found in the rows that did load is still reported (RM565). Derived tables join it as read.
    not_fully_read: set[str] = set()
    sign_lines: dict[str, list[int]] = {name: [] for name in _SIGN_TABLES}
    if has_variants:
        variants, var_errors, var_warnings = _load_csv_rows(
            variants_path,
            VariantRow,
            "variants.csv",
            genome_build=declared_build,
            line_numbers_out=sign_lines.get("variants.csv"),
        )
        all_errors.extend(var_errors)
        if not _unreadable_csv(var_errors) and (
            var_errors or _check_variant_contigs(variants, declared_build)
        ):
            all_errors.extend(_authored_contig_errors(variants_path, genome_build=declared_build))
        all_warnings.extend(var_warnings)
        if var_errors or not variants:
            not_fully_read.add("variants.csv")
        # Before anything reads `variant_key`: a row is stamped at construction, where the module's
        # declared build is not knowable, so a non-GRCh38 module arrives carrying GRCh38-flavoured
        # ids. Fix the identity here, where both the row and the spec are in hand.
        all_warnings.extend(restamp_for_build(variants, declared_build, species=species))

    # Validate each present 0.4 table kind against its model.
    kind_row_counts: dict[str, int] = {}
    if refused is None:
        refused = {}
    loaded_kinds: dict[str, list[BaseModel]] = {}
    kinds: tuple[tuple[str, str, type[BaseModel]], ...] = TABLE_KINDS
    for csv_name, _parquet, model in kinds:
        kind_path = spec_dir / csv_name
        if not kind_path.exists():
            continue
        rows, kind_errors, kind_warnings = _load_csv_rows(
            kind_path, model, csv_name, genome_build=declared_build, line_numbers_out=sign_lines.get(csv_name)
        )
        all_errors.extend(kind_errors)
        all_warnings.extend(kind_warnings)
        kind_row_counts[csv_name] = len(rows)
        loaded_kinds[csv_name] = rows
        if kind_errors or not rows:
            not_fully_read.add(csv_name)
        if not rows:
            if not kind_errors:
                all_errors.append(CodedError("table_empty", f"{csv_name} is present but has no rows."))
        elif not kind_errors and model not in _PANEL_SITE_MODELS:
            # Panels aggregate duplicate sites with the reason a second alt is unsafe.
            # Table-level coherence (bin overlap/gap, single sentinel, duplicate keys) — only when
            # every row validated, so the checks run on a complete, trustworthy set.
            tbl_errors, tbl_warnings = _validate_table_kind(
                csv_name, model, rows, duplicate_indices=refused.setdefault(csv_name, set())
            )
            all_errors.extend(tbl_errors)
            all_warnings.extend(tbl_warnings)

    # Cross-table PGx coherence: an allele used by the function/diplotype tables that the definition
    # table never defines can never be called. Runs after the loop so every kind is in hand.
    if "haplotypes.csv" not in not_fully_read:
        all_warnings.extend(
            _cross_validate_haplotype_definitions(
                _model_rows(loaded_kinds.get("haplotypes.csv", []), HaplotypeRow),
                _model_rows(loaded_kinds.get("allele_function.csv", []), AlleleFunctionRow),
                _model_rows(loaded_kinds.get("diplotypes.csv", []), DiplotypeRow),
            )
        )

    # Filled from `resolution.csv` below when it is present, and deliberately usable empty: allele
    # membership needs it only for a row that did not author its own `ref`/`alts`.
    membership_table: dict[str, list[ResolutionRow]] = {}
    # Injected resolution rows, grouped by the build each one records rather than by the module's:
    # `ResolutionRow.genome_build` is a column, so a row states which frame its numbers are in and
    # that is the frame its coordinate has to be possible in (RM48).
    resolution_by_build: dict[str, list[ResolutionRow]] = {}
    # Filled from `literature.csv` below; cross-checked once `studies.csv` is loaded further down.
    literature_rows: list[LiteratureRow] = []
    source_rows: list[SourceRow] = []
    roster_name: str | None = None
    #: Every sidecar's post-overlay rows, by model, for `sources_in_use` after the loop.
    fact_rows: dict[type[BaseModel], list[BaseModel]] = {}
    # The two gene-keyed orphan checks' rows, held until the module's subjects are known below (RM362).
    gene_keyed_rows: list[tuple[str, list[BaseModel]]] = []

    # The injected tables: `resolution.csv` and the four 0.5 fact sidecars. They are not
    # `TABLE_KINDS` — they are machine-produced and fact-hashed rather than authored DSL — but they
    # live in the spec directory and `compile_module` **refuses** on a bad row in any of them, so
    # leaving them out here made `validate` report `valid` for a directory `compile` then rejected.
    # That is the one thing this command must never do: the documented authoring order puts `validate`
    # immediately before `compile`, so it is the author's pre-flight, and a green pre-flight followed by
    # a refusal sends them looking for a change they did not make. Row-level validation, plus the
    # *self*-checks below. A check that needs **resolved** rows was once exempted as compile-only, and
    # since RM367 that exemption is gone (the resolution step below); even before, it was narrower than
    # "a cross-check": `_verify_vrs_ids` compares a `resolution.csv` row against
    # its own content-addressed id and consults nothing else, so being a sidecar check never made it a
    # cross-check. Lumping the two together is how it stayed compile-only.
    #
    # **The overlay is applied inside this loop, before any check reads a row** (RM124). Every check
    # below asks what the module *asserts*, and since 0.7 that is the derived table plus the author's
    # recorded corrections — so a check reading the raw sidecar would report a finding the artifact
    # does not carry, and `compile` would then disagree with its own pre-flight.
    # Every authored table that is not a table kind is loaded here, once, by the one loader (RM357); each
    # table's findings are reported where its own checks run, the overlay's here and the meta-table's and
    # model-organism table's further down, once `studies` is in hand.
    non_kind = {
        table.csv: load_authored_table(spec_dir, table.csv, line_numbers_out=sign_lines.get(table.csv))
        for table in AUTHORED_NON_KIND_TABLES
    }
    panel_files = set(loaded_kinds)
    for companion in _PANEL_COMPANIONS:
        if (spec_dir / companion.csv).is_file():
            panel_files.add(companion.csv)
        _, companion_errors, companion_warnings = non_kind[companion.csv]
        all_errors.extend(companion_errors)
        all_warnings.extend(companion_warnings)
    group_rows, group_errors, _ = non_kind[_GROUPS_CSV]
    axis_rows, axis_errors, _ = non_kind[_AXES_CSV]
    people_rows, people_errors, _ = non_kind[_PEOPLE_CSV]
    markers = _model_rows(loaded_kinds.get(_MARKERS_CSV, []), AncestryMarkerRow)
    groups = _model_rows(group_rows, AncestryGroupRow) if not group_errors else []
    loadings = _model_rows(loaded_kinds.get(_LOADINGS_CSV, []), AncestryLoadingRow)
    axes = _model_rows(axis_rows, AncestryAxisRow) if not axis_errors else []
    people = _model_rows(people_rows, AncestryPersonRow)
    all_errors.extend(
        _check_ancestry_panel(
            markers=markers,
            groups=groups,
            loadings=loadings,
            axes=axes,
            people=people,
            present=panel_files,
            pca_read_whole=_LOADINGS_CSV not in not_fully_read and not axis_errors and not people_errors,
            genome_build=declared_build,
        )
    )
    loaded_overrides, overlay_errors, overlay_warnings = non_kind[OVERRIDES_CSV]
    overrides = _model_rows(loaded_overrides, OverrideRow)
    all_errors.extend(overlay_errors)
    all_warnings.extend(overlay_warnings)
    overlaid: set[str] = set()
    #: RM137: `(table -> unmatched (subject, member) pairs)`, stashed from the loop below and split
    #: into its two readings once `studies.csv` is loaded. Computed on the PRE-overlay rows, because
    #: `apply_overrides` rebinds its input and an `insert` earlier in the same overlay would otherwise
    #: make a later update look matched.
    deferred_unmatched: dict[str, list[tuple[tuple[str, str], bool]]] = {}
    # `resolution.csv` first, by the reader `compile_module` reads it with (RM367): the same self-checks,
    # and the same ACTIVE view, which is empty under `--no-resolve` — so the switch reaches membership,
    # the build check, the positional fill and resolution here exactly as it does in the compile.
    injected = read_resolution(
        spec_dir, overrides, resolve=resolve_with_ensembl, genome_build=declared_build, strict=strict
    )
    all_errors.extend(injected.errors)
    all_warnings.extend(injected.warnings)
    if injected.present:
        overlaid.add("resolution.csv")
    if injected.unread:
        not_fully_read.add("resolution.csv")
    if injected.deferred is not None:
        deferred_unmatched["resolution.csv"] = injected.deferred
    membership_table = injected.table
    for injected_row in injected.rows:
        resolution_by_build.setdefault(injected_row.genome_build, []).append(injected_row)
    for csv_name, model in ((name, model) for name, _parquet, model in _FACT_TABLES):
        injected_path, spelling_warnings, spelling_errors = _locate_sidecar(spec_dir, csv_name)
        all_warnings.extend(spelling_warnings)
        all_errors.extend(spelling_errors)
        if injected_path is None:
            continue
        injected_rows, injected_errors, injected_warnings = _load_csv_rows(
            injected_path, model, injected_path.name
        )
        all_errors.extend(injected_errors)
        all_warnings.extend(injected_warnings)
        if injected_errors:
            not_fully_read.add(csv_name)
        if csv_name in OVERRIDABLE_TABLES:
            # `overlaid` answers "does the module carry this table", which is what
            # `_overlay_targets_missing` reports on — so it is the file's PRESENCE that puts a name in
            # here, never whether it parsed. Gating it on a clean load made a malformed
            # `frequencies.csv` produce its load errors *and* "overrides.csv corrects frequencies.csv,
            # which this module does not carry", about a file sitting right there. The apply still
            # needs rows that parsed, so only that half stays behind the guard.
            overlaid.add(csv_name)
            if not injected_errors:
                # **Deferred for the two lossy tables, classified where the inputs exist** (RM137).
                # "Could an artifact of this module carry that row" needs `studies.csv` and the citing
                # tables, which this function loads further down — the same stash-here/check-later
                # shape the citation cross-check above already uses. The other six rebuild whole on a
                # reverse, so their unmatched warning is lap-stable already and takes the old path.
                # The two lossy tables (RM137) and the concordance record (RM117) both defer: the
                # first because reachability needs `studies.csv`, the second because an unmatched
                # answer there is the archive having caught up rather than a fault, and saying so is
                # the point.
                lossy = csv_name in LOSSY_OVERLAY_TABLES or csv_name in VINDICATING_OVERLAY_TABLES
                if lossy:
                    deferred_unmatched[csv_name] = update_targets(csv_name, injected_rows, overrides)
                injected_rows, apply_errors, apply_warnings = apply_overrides(
                    csv_name, injected_rows, overrides, defer_unmatched=lossy
                )
                all_errors.extend(apply_errors)
                all_warnings.extend(apply_warnings)
        if injected_rows and not injected_errors:
            # Table-level coherence for the fact tables too (RM107) — same function, same message, so
            # a duplicate key reads identically wherever it is found. Named by the file actually read
            # rather than by `csv_name`, since a sidecar may be under either spelling or under
            # `derived/`.
            tbl_errors, tbl_warnings = _validate_table_kind(injected_path.name, model, injected_rows)
            all_errors.extend(tbl_errors)
            all_warnings.extend(tbl_warnings)
            if model in FACT_CONTRADICTION_FIELDS:
                # RM275. Here only, and that is parity rather than a gap: `compile_module` starts its
                # channel from these findings, and the rows it would re-check are the same injected,
                # post-overlay rows, so a second emission there could only duplicate this one.
                all_warnings.extend(_check_fact_rows_contradict(injected_path.name, model, injected_rows))
            if model is GeneValidityRow:
                # Parity by CHECK, not by table (`@parity-by-check`): the currency finding is pure
                # computation over bytes the pre-flight has already loaded, needs no `output_dir` and
                # reads no resolved row, so it belongs here as well as in the compile. A green
                # pre-flight followed by a warning the author did not see coming is the shape
                # `validate` exists to prevent. The compile dedupes on message text, so a module
                # running both sees it once (`@no-rerun-with-counts`).
                all_warnings.extend(
                    _check_gene_validity_currency(_model_rows(injected_rows, GeneValidityRow))
                )
            if model is GeneMetricsRow:
                # `@parity-by-check` again, and this is RM93's literal sibling (RM211).
                # `_check_frequency_arithmetic` was moved into this pre-flight for exactly this
                # reason and `_check_gene_metrics_arithmetic` — the same validate-by-redundancy over
                # a sidecar's own numbers, needing no `output_dir`, no reference and no resolved row
                # — was left behind in a per-model closure on the compile side. So a module whose
                # `oe_lof` disagrees with `obs_lof / exp_lof` passed a green `validate` and warned at
                # compile, which is the shape this pre-flight exists to prevent.
                #
                # The orphan check rides along because its key is a **gene**: `gene` is authored and
                # nothing fills it, so the answer here is the answer the compile reaches. Its
                # position-keyed cousins are asked below, over the resolved rows, since RM367 retired
                # the exemption that kept them compile-only. Held rather than
                # run here: the module's genes are every gene-bearing table's (RM362), and those are
                # asked once, below, beside the study check that reads the same subjects.
                all_warnings.extend(
                    _check_gene_metrics_arithmetic(_model_rows(injected_rows, GeneMetricsRow))
                )
                gene_keyed_rows.append(("gene_metrics.csv", injected_rows))
            if model is GeneValidityRow:
                # Same rule, same key. The currency finding above already runs here; the orphan one
                # is the other half of the same table's coherence and was reachable only at compile.
                gene_keyed_rows.append(("gene_validity.csv", injected_rows))
            if model is SourceRow:
                # Reads `sources.csv` against `module_spec.yaml`'s own `license:` — two authored
                # files, no sidecar join and no resolution. `_source_checks` is deliberately NOT
                # moved beside it: its `used_sources` is the set of sources the fact tables actually
                # cite, which is only complete once every sidecar in this loop has been read, so
                # asking it here would answer over a partial set and warn about orphans that are not.
                all_warnings.extend(
                    _check_declared_license_agrees(
                        _model_rows(injected_rows, SourceRow), config.license if config else None
                    )
                )
        if model is FrequencyRow and not injected_errors:
            # Validate-by-redundancy over the table's own numbers, here for the same parity reason as
            # `_verify_vrs_ids` above and missed for the same reason `_check_study_effect_alleles` was
            # (RM93): it lives in a per-model closure on the compile side, so a pass auditing table by
            # table saw `frequencies.csv` loaded here and stopped. Its integer half returns **errors**
            # in both modes, so leaving it compile-only let a plain `validate` report `valid` on a
            # module a plain `compile` refused. It reads the injected rows and nothing else — no
            # `output_dir`, no resolution — which is the standing test for what belongs in the
            # pre-flight. `@parity-by-check`, `@validate-refuses-all`.
            frequency_errors, frequency_warnings = _check_frequency_arithmetic(
                _model_rows(injected_rows, FrequencyRow)
            )
            all_errors.extend(frequency_errors)
            all_warnings.extend(frequency_warnings)
        if model is ClinSigConcordanceRow and not injected_errors:
            # Reported at the pre-flight as well as at compile, for the reason the parity rule gives:
            # this reads injected bytes and the authored variant list and consults nothing else, so
            # there is nothing about it that needs an `output_dir`. It is also the finding an author
            # most wants *before* a compile — the answer to it is an `overrides.csv` row, and writing
            # one is cheap while the module is still open.
            all_warnings.extend(_concordance_warnings(_model_rows(injected_rows, ClinSigConcordanceRow)))
        # Only where `variants.csv` loaded whole: a rejected row's subject is still the module's (RM564).
        if (
            model in (ClinSigConcordanceRow, ClinSigAuthorityCallRow)
            and not injected_errors
            and "variants.csv" not in not_fully_read
        ):
            all_warnings.extend(
                _cross_check_clin_sig_concordance(
                    _model_rows(injected_rows, ClinSigConcordanceRow)
                    if model is ClinSigConcordanceRow
                    else _model_rows(injected_rows, ClinSigAuthorityCallRow),
                    variants,
                    table=csv_name,
                )
            )
        if model is LiteratureRow and not injected_errors:
            # Stashed rather than checked here: the citation sites (`studies.csv`, and since 0.6 the
            # binning tables' `pmid`) are loaded further down, so the cross-check runs once both are
            # in hand. Parity by CHECK, not by table — this is pure computation over injected and
            # authored bytes with no `output_dir`, so it belongs to the pre-flight, and it was
            # compile-only for the same reason `_check_allele_membership` was: nobody asked.
            literature_rows = _model_rows(injected_rows, LiteratureRow)
        if not injected_errors:
            fact_rows[model] = injected_rows
        if model is SourceRow and not injected_errors:
            # Stashed for the `panel:` deprecation below, which cannot fire until it knows whether
            # the replacement field is actually filled (S69) — the same reason `literature_rows` is
            # held rather than checked in place.
            roster_name = injected_path.name
            source_rows = _model_rows(injected_rows, SourceRow)
            # The licence gate, run here for the same reason. It refuses in **both** modes and is pure
            # computation over injected bytes (the compiler holds no source→licence map, P2), so there
            # is nothing about it that needs an output directory — it was simply only wired into
            # `compile_module`. It is also the refusal most expensive to discover late: a module drafted
            # entirely from a no-sale source compiles right up to the gate.
            all_errors.extend(_check_license_gate(source_rows))

    all_warnings.extend(
        _check_derived_species(
            fact_rows, resolution=injected.asserted, species=species, genome_build=declared_build
        )
    )
    # After the loop, because it needs to know which covered tables were actually present.
    all_warnings.extend(_overlay_targets_missing(overrides, overlaid))
    # And `sources.csv` against the sources the other derived tables name — after the loop for the same
    # reason, since that set is complete only once every sidecar has been read. The compile asks the same
    # two functions; this pass did not, so `source_row_unused` reached an author only at compile (RM367).
    # On a present, parsed `sources.csv`, header-only included, as the compile's closure asks it.
    if roster_name is not None:
        derived = {"resolution.csv", *(name for name, _parquet, _model in _FACT_TABLES)}
        all_warnings.extend(
            _source_checks(
                source_rows,
                sources_in_use(injected.asserted, fact_rows),
                roster_name=roster_name,
                all_tables_read=not_fully_read.isdisjoint(derived),
            )
        )

    if config is not None and config.panel_provenance is not None:
        all_warnings.extend(_panel_provenance_warnings(config.panel_provenance, variants))

    # The `panel:` block lost its last reader in 0.6 (RM4) and is removed at 1.0. Warn-only, and the
    # block still compiles and still reaches `manifest.panel` exactly as before — the charter's
    # cadence is deprecate in a minor, remove at the next major.
    #
    # **It fires from here rather than beside `_load_yaml` because a deprecation in a minor is legal
    # only where its audience can ACT on it (P3), and whether they can depends on a value this pass
    # has not read until now (S69).** The replacement for the block's reader is the licence row's
    # `dataset`, and a module drafted before the drafter filled that column has an empty one —
    # `merge_sources_file` is never-clobber, so re-running the pass does not backfill it. Telling
    # that author to delete the block would cost them the only record of the snapshot.
    #
    # The other half is the three fields `dataset` cannot hold: `genes` (the denominator — which genes
    # were searched and yielded nothing), `significance` (the predicate that makes the row set
    # reproducible) and `reference_sha256` (a digest, where `dataset` is a name). Until 0.10 they had
    # no home, so the warning told an author to keep the block and warned forever (S114). RM265 gave
    # them `panel_provenance:`, which is what makes the advice below actionable on both branches.
    if config is not None and config.panel is not None:
        replaced = any(
            row.source == "clinvar" and row.layer == "annotation" and (row.dataset or "").strip()
            for row in source_rows
        )
        migration = (
            "`genes`, `significance` and `reference_sha256` already have their home in `panel_provenance:`. "
            "Once the licence row carries the release, delete `panel:`."
            if config.panel_provenance is not None
            else "Move `genes`, `significance` and `reference_sha256` into `panel_provenance:`, then delete `panel:`."
        )
        if replaced:
            notice = (
                "module_spec.yaml declares a `panel:` block. It is deprecated in 0.6 and removed at "
                "1.0: the compiler never materialized rows from it, and the one thing that did read "
                "it — the enricher's ClinVar clin_sig cross-check, deciding whether a drafted module "
                "is being compared against its own source — now reads the `dataset` column of the "
                "module's licence row, which `just-dna-enricher draft-panel` writes itself. The rows "
                "it describes are the authored variants.csv rows."
            )
        else:
            notice = (
                "module_spec.yaml declares a `panel:` block, which is deprecated in 0.6 and removed "
                "at 1.0 — but this module has no clinvar/annotation licence row carrying a "
                "`dataset`, which is what replaced the block's one reader. Do NOT delete the block "
                "yet: it is currently the only record of which snapshot this module was drafted "
                "from. Fill the licence row's `dataset` first (re-drafting will not "
                "backfill it — the merge is never-clobber)."
            )
        all_warnings.append(CodedWarning("panel_block_deprecated", f"{notice} {migration}"))

    # The verification attestation (RM45). Read here as well as in `compile_module` under the standing
    # rule — pure computation over injected bytes with no `output_dir` belongs in the pre-flight too —
    # and the two runs are safe to double precisely because this check is **not** a mode ladder and
    # its input does not differ between them: the binding is over the authored files, which no compile
    # step touches, so both passes reach the identical sentence and the dedup on the message below
    # collapses them. The block itself is discarded here; only the staleness warning is wanted, at the
    # point where an author can still re-run the checks before publishing.
    verification_doc, verification_warnings = _verification_block(spec_dir)
    all_warnings.extend(w for w in verification_warnings if w not in all_warnings)
    # And the one recorded finding `strict` acts on (S78, RM143), here so the pre-flight refuses what
    # the compile refuses — the standing parity rule, and this file has now closed that gap four
    # times. Pure computation over an injected sidecar with no `output_dir`, so it belongs on this
    # side by the rule's own test. `compile_module` runs this pre-flight in its own mode (RM359), so a
    # strict compile refuses here, and re-reads the block itself only as a defensive second gate.
    if strict:
        build_error = build_disagreement_error(verification_doc)
        if build_error is not None:
            all_errors.append(build_error)

    # The positional fill (RM43), and then the report of what it could not place. Both run here for
    # the same reason: pure computation over authored + injected bytes with no `output_dir`. The order
    # matters — filling first is what makes the joinability line describe the residue rather than the
    # whole table, and running the fill on one side only would have the pre-flight name a gap the
    # compile has already closed.
    #
    # **Over the rows a compile would keep, not every row loaded.** `compile_module` drops a row
    # carrying an unusable symbolic allele (RM5) *before* it resolves anything, so a pre-flight
    # filling and then counting the full set would report a coordinate gap over rows the artifact will
    # not contain. `_check_symbolic_alleles` is pure, so asking it for the drop set here costs a second
    # pass and nothing else; its **messages** are deliberately not taken — they belong to the block
    # further down that owns this check, and emitting them twice is the duplication the standing rule
    # about running a check in both commands exists to avoid. Under `strict` it reports rather than
    # drops, so the set is empty and nothing is filtered — which is also what the compile does there.
    _, _, would_drop = _check_symbolic_alleles({"variants.csv": variants, **loaded_kinds}, strict=strict)
    survivors = {
        csv_name: _apply_symbolic_drops(rows, would_drop.get(csv_name, set()))
        for csv_name, rows in loaded_kinds.items()
    }
    studies_path = spec_dir / "studies.csv"
    studies: list[StudyRow] = []
    has_studies = studies_path.exists()
    if has_studies:
        studies, study_errors, study_warnings = _load_csv_rows(
            studies_path,
            StudyRow,
            "studies.csv",
            genome_build=declared_build,
            line_numbers_out=sign_lines.get("studies.csv"),
        )
    authored_survivors = _apply_symbolic_drops(variants, would_drop.get("variants.csv", set()))
    other_warnings: list[str] = []
    other_refusals: list[str] = []
    if membership_table and declared_build == "GRCh38":
        # The SNP resolver owns ambiguity for variants. Ask it independently for the remaining
        # subjects, including a study's proxy under its own rsID. A withdrawal, however, refuses
        # every row citing that key, even when the SNP core and a positional table share it.
        variant_keys = {key_variant(v.variant_key) for v in authored_survivors if v.variant_key}
        subject_tables: _Tables = {"variants.csv": authored_survivors, **survivors, "studies.csv": studies}
        citations: dict[str, list[tuple[str, object]]] = {}
        indices: dict[KeyVariant, list[tuple[str, int]]] = {}
        for name, field in RESOLUTION_SUBJECT_KEYS.items():
            for index, row in enumerate(subject_tables.get(name, ())):
                if names_locus(row) and (key := getattr(row, field)):
                    normalized = key_variant(key)
                    indices.setdefault(normalized, []).append((name, index))
                    if normalized not in variant_keys:
                        citations.setdefault(key, []).append((name, row))

        def _record_withdrawal(key: str) -> None:
            for table_name, index in indices[key_variant(key)]:
                refused.setdefault(table_name, set()).add(index)

        other_refusals = withdrawn_key_refusals(
            indices, membership_table, declared_build, warnings=other_warnings, _on_refusal=_record_withdrawal
        )
        other_warnings.extend(_other_ambiguous_warnings(citations, membership_table, declared_build))
    # The loader already excludes malformed rows. A composite definition cannot be dropped
    # (RM5), so later refusals leave it in survivors for diagnostics, but not for RM593's count.
    haplotypes = _model_rows(survivors.get("haplotypes.csv", []), HaplotypeRow)
    refused.setdefault("haplotypes.csv", set()).update(
        f.index for f in _symbolic_findings({"haplotypes.csv": haplotypes})
    )
    fill_warnings, fill_applied = _apply_positional_resolution(
        survivors,
        membership_table,
        declared_build,
        resolve=resolve_with_ensembl,
        refused_haplotypes=frozenset(refused.get("haplotypes.csv", ())),
        resolution_unread=injected.unread,
        resolution_consulted=injected.consulted,
    )
    all_warnings.extend(fill_warnings)
    # Two definitions read as one where the row that separates them did not load.
    # Count collisions only after the fill (RM596). A missing or disabled table leaves authored refs
    # intact, but if the table failed to load we cannot know which other refs it would have filled.
    # RM669's open positions join the same computation: half a table would publish other counts than the
    # compile's, so the check waits for that table to load whole too.
    if not_fully_read.isdisjoint({"haplotypes.csv", "resolution.csv", "haplotype_open_positions.csv"}):
        all_warnings.extend(
            _phase_ambiguity_warnings(
                _diplotype_ambiguities(
                    haplotypes,
                    _model_rows(survivors.get("diplotypes.csv", []), DiplotypeRow),
                    open_sites=_open_sites_after_fill(survivors, refused),
                    warnings=all_warnings,
                )
            )
        )
    # RM669: an open position against the definitions, after the fill so an rsID-only row and a
    # coordinate-only row at one place meet. Both tables must have loaded whole: a definition that did
    # not load is not established absent, and a refusal over half a table would name the wrong rows.
    if not_fully_read.isdisjoint({"haplotypes.csv", "haplotype_open_positions.csv"}):
        open_errors, open_warnings = _cross_validate_open_positions(
            haplotypes,
            _model_rows(survivors.get("haplotype_open_positions.csv", []), HaplotypeOpenPositionRow),
        )
        all_errors.extend(open_errors)
        all_warnings.extend(w for w in open_warnings if w not in all_warnings)
    # Which rows the table would have placed is unknown where it did not load whole.
    if "resolution.csv" not in not_fully_read:
        all_warnings.extend(
            _check_positional_joinability(
                survivors, injected.named_table, declared_build, fill_applied=fill_applied
            )
        )
    # What the module carries, asked once (RM362): its genes, loci and identities over `variants.csv` and
    # every table kind on `subjects`' rosters, the set `stats.genes` publishes and the enricher's scopes
    # ask about. After the positional fill, which is in place, so a placed haplotype row carries its
    # position. A roster table some row of which did not load withholds (its load errors are the report):
    # the rejected row's variant is in the module, and one finding says to delete its placement (RM564).
    # Two views of one function, never two rosters: `kept` is the rows a compile keeps (the symbolic
    # drops applied), the view `compile_module` asks with, so the gene orphans and the overlay's
    # reachability say the same sentence on both sides; `subjects` keeps every authored row, because the
    # study check counts a dropped row as carried (the lead, 2026-11-04) and runs in this pass only.
    # The injected table's placements of a carried identity are positions too (RM362, 2026-11-04): the
    # same table under the same switch `compile_module` asks with, or the two disagree about an orphan.
    placements = membership_table if resolve_with_ensembl else None
    subjects = module_subjects(
        {"variants.csv": variants, **loaded_kinds},
        unreadable=not_fully_read,
        resolution=placements,
        genome_build=declared_build,
    )
    kept = module_subjects(
        {"variants.csv": _apply_symbolic_drops(variants, would_drop.get("variants.csv", set())), **survivors},
        unreadable=not_fully_read,
        resolution=placements,
        genome_build=declared_build,
    )

    # Composition: a module must carry at least one recognized table kind.
    if not has_variants and not kind_row_counts:
        all_errors.append(
            CodedError(
                "no_recognized_table",
                "module has no recognized table: add variants.csv or a 0.4 table "
                "(e.g. pharm_variants.csv, diplotypes.csv, pgs.csv).",
            )
        )

    # Grounding (studies) is mandatory for *variant* annotations, so it is required iff variants.csv
    # is present. The 0.4 tables are exempt — but not, as this comment used to claim, because "they
    # carry their own evidence (e.g. evidence_level)". Two of the nine do: `DiplotypeRow` and
    # `PharmVariantRow`. `PgsRow` carries a catalog accession, which is a provenance and not a
    # citation, and the four binning kinds plus `HaplotypeRow`/`AlleleFunctionRow` carry nothing of the
    # sort. The real reason is that `StudyRow` can only name a variant, so for a gene-keyed table the
    # requirement would be unsatisfiable rather than merely unmet — which is S19/RM47, and is why
    # `_check_binning_grounding` below reports the absence instead of demanding the table.
    if has_studies:
        all_errors.extend(study_errors)
        all_warnings.extend(study_warnings)
        if study_errors:
            not_fully_read.add("studies.csv")
        if not studies and not study_errors:
            all_errors.append(
                CodedError(
                    "table_empty",
                    "studies.csv is present but has no study rows. Grounding evidence is mandatory.",
                )
            )
        # Two encodings of one p-value, compared against each other — authored bytes only, no
        # resolution and no reference, so this belongs to the pre-flight as much as to the compile.
        # It is a pure mode ladder, which is what `strict` above is for.
        p_value_errors, p_value_warnings = _check_p_value_num(studies, strict=strict)
        all_errors.extend(p_value_errors)
        all_warnings.extend(p_value_warnings)
    elif has_variants:
        all_errors.append(
            CodedError(
                "studies_missing",
                "studies.csv is missing. Grounding evidence is mandatory; add study rows with PMIDs.",
            )
        )

    # The meta-table (0.8). Loaded here, once `studies` and the survivors are in hand: its rows name
    # rows of the other tables, and its `pmid` is a citation site the literature checks below read
    # (`_CITING_TABLE_KINDS`), so the citing view is the table kinds plus these rows. Expansion reads the
    # post-drop authored rows — the view `compile_module` hands it too — so a member matches the same
    # rows on both sides and each finding is one sentence (`@parity-by-check`). Every check here is
    # pure computation over authored bytes; none is a mode ladder.
    loaded_meta_rows, meta_errors, meta_warnings = non_kind[META_CSV]
    meta_rows = _model_rows(loaded_meta_rows, MetaRow)
    loaded_reference_rows, reference_errors, reference_warnings = non_kind[SCORE_REFERENCES_CSV]
    reference_rows = _model_rows(loaded_reference_rows, ScoreReferenceRow)
    all_errors.extend(reference_errors)
    all_warnings.extend(reference_warnings)
    terms = _model_rows(survivors.get("model_terms.csv", []), ModelTermRow)
    # A prediction model is judged across five tables, and nearly every finding about it is that something
    # is missing: a reference class, an outcome row, its terms, its Catalog rows. While any of the five has a
    # row that did not load, that row may be what is missing, so the model checks wait for a clean read
    # (RM565's rule, met by RM542's checks). The refused row's own error is already reported.
    scoring_tables = {META_CSV, SCORE_REFERENCES_CSV, "model_terms.csv", "pgs.csv", CATALOG_SCORE_TERMS_CSV}
    if meta_errors or reference_errors:
        not_fully_read |= {
            name
            for name, errors in ((META_CSV, meta_errors), (SCORE_REFERENCES_CSV, reference_errors))
            if errors
        }
    if not_fully_read.isdisjoint(scoring_tables):
        scoring_errors, scoring_warnings = _check_scoring(
            meta_rows,
            terms,
            _model_rows(survivors.get("pgs.csv", []), PgsRow),
            reference_rows,
        )
        scores = _check_scores(
            meta_rows,
            terms,
            _model_rows(survivors.get("pgs.csv", []), PgsRow),
            reference_rows,
            _fact_rows(fact_rows, CatalogScoreTermRow),
            declared_build,
            strict=strict,
        )
        all_errors.extend(scores.errors)
        all_warnings.extend(scores.warnings)
        all_errors.extend(scoring_errors)
        all_warnings.extend(scoring_warnings)
    all_errors.extend(meta_errors)
    all_warnings.extend(meta_warnings)
    # A refused meta.csv keeps its rows for the citing view below (RM357), but is not expanded: its own
    # findings are the refusal, and a duplicate key would read as a precedence conflict.
    if meta_rows and not meta_errors:
        meta_tables = member_tables(
            _apply_symbolic_drops(variants, would_drop.get("variants.csv", set())), survivors
        )
        meta_build = build_meta(
            meta_rows,
            meta_tables,
            config.tier_scale if config else None,
            not_fully_read=not_fully_read,
            strict=strict,
            resolution=placements,
            genome_build=declared_build,
        )
        all_errors.extend(meta_build.errors)
        all_warnings.extend(meta_build.warnings)
    # The model-organism table (0.8, RM335): parse, the present-but-empty refusal and the duplicate key,
    # nothing else. It names no row of another table and no rule reads it, so it needs no other check.
    # It does not take part in the composition check above (`tables.MODEL_ORGANISMS_CSV` says why).
    _model_organism_rows, model_organism_errors, model_organism_warnings = non_kind[MODEL_ORGANISMS_CSV]
    all_errors.extend(model_organism_errors)
    all_warnings.extend(model_organism_warnings)
    # The structural-variant extent table (0.15, RM688): the model's refusals here; the check against the
    # variant rows waits for the resolved rows below, as the compile's does.
    loaded_extent_rows, extent_errors, extent_warnings = non_kind[SV_EXTENTS_CSV]
    extent_rows = _model_rows(loaded_extent_rows, SvExtentRow)
    all_errors.extend(extent_errors)
    all_warnings.extend(extent_warnings)
    for trait_table in _TRAIT_TABLES:
        _, load_errors, load_warnings = non_kind[trait_table.csv]
        all_errors.extend(load_errors)
        all_warnings.extend(load_warnings)
    trait_errors, trait_warnings = _check_trait_facts(
        {trait_table.csv: non_kind[trait_table.csv][0] for trait_table in _TRAIT_TABLES},
        annotations={"variants.csv": authored_survivors, **survivors},
        sources=source_rows,
        unreadable=not_fully_read,
    )
    all_errors.extend(trait_errors)
    all_warnings.extend(trait_warnings)
    # The citing view: the table kinds plus every authored non-kind table that cites, read off the
    # registry (RM357), refused or not (`load_authored_table` keeps a refused table's rows for this).
    not_fully_read |= {
        table.csv for table in AUTHORED_NON_KIND_TABLES if table.cites and non_kind[table.csv][1]
    }
    citing_non_kind = {table.csv: non_kind[table.csv][0] for table in AUTHORED_NON_KIND_TABLES if table.cites}
    citing_kinds: _Tables = {**loaded_kinds, **citing_non_kind}
    citing_survivors: _Tables = {**survivors, **citing_non_kind}

    # RM137, and this is the point the loop above deferred to: `studies` and the citing tables are both
    # in scope now, so "could an artifact of this module carry that row" is answerable. Split here in
    # `validate_spec` as well as in `compile_module` because the two must report the same findings
    # (`@parity-by-check`) — the compile runs this pre-flight and dedupes on the message, so a module
    # running both sees each line once.
    all_warnings.extend(
        _classify_deferred_overlay_updates(
            deferred_unmatched,
            studies,
            citing_kinds,
            kept,
            [row for rows in membership_table.values() for row in rows],
            declared_build,
            not_fully_read=not_fully_read,
        )
    )

    # The other half of the same rule: a binning table states clinical thresholds and is exempt from
    # the requirement above, so nothing used to report a module that grounds none of them. Pure
    # computation over authored bytes with no `output_dir`, so it belongs to the pre-flight.
    if "studies.csv" not in not_fully_read:
        all_warnings.extend(_check_binning_grounding(loaded_kinds, studies))
    # And the other defect those same tables carry: an integer tiling for a measurement VCF 4.4 makes
    # fractional and interval-valued (RM55/RM56). Same rule for why it is here — pure computation over
    # authored bytes, no `output_dir`.
    all_warnings.extend(_check_measure_shape(loaded_kinds))
    # And the column those tables are retiring (RM55's `modifier_cn`). Same rule again — it reads the
    # authored rows and nothing else, so the pre-flight must say it too, or an author clears their
    # `validate` and meets the notice for the first time at compile.
    all_warnings.extend(_check_binning_deprecations(loaded_kinds))
    # `.` in an alts cell, on every table that has one (RM58). Also pure, also authored-only, and it
    # reads `loaded_kinds` plus `variants` rather than a table name, so a future kind with an `alts`
    # column joins the check by declaring the column.
    all_warnings.extend(_check_missing_allele_marker(variants, loaded_kinds, declared_build))

    # Symbolic/structural alleles the module cannot actually apply (RM5). Pure computation over
    # authored bytes and a **mode ladder** on the droppable tables, so it belongs here by the standing
    # rule — the same one `_check_allele_membership` was moved here under. Nothing is dropped in this
    # command; the message states what a compile will do, which is what a pre-flight is for.
    symbolic_errors, symbolic_warnings, _ = _check_symbolic_alleles(
        {"variants.csv": variants, **loaded_kinds}, strict=strict
    )
    all_errors.extend(symbolic_errors)
    all_warnings.extend(symbolic_warnings)

    # Coordinates that cannot exist in the build they are recorded under (RM48) — pure arithmetic over
    # authored and injected bytes with no `output_dir`, so it belongs to the pre-flight by the standing
    # rule, and it is the finding an author most wants *before* a compile: a wrong-build coordinate is
    # cheap to fix and impossible to notice once it is a published digest.
    #
    # `resolution.csv` is in scope on purpose. Leaving it out would recreate the parity defect this
    # check exists beside: an rsid-only authored row carries no coordinate here, so `validate` would
    # see nothing while `compile` fills the position from the injected table and refuses — a green
    # pre-flight followed by a refusal for a change the author did not make. Each resolution row is
    # judged against **its own** `genome_build`, which is what that column is for.
    all_errors.extend(
        _check_build_coordinates(
            [
                _CoordinateTable("variants.csv", declared_build, True, variants),
                _CoordinateTable("studies.csv", declared_build, True, studies),
                *(
                    _CoordinateTable(csv_name, declared_build, True, loaded_kinds.get(csv_name) or [])
                    for csv_name, _, model in kinds
                    if {"chrom", "start"} <= model.model_fields.keys()
                ),
                *(
                    _CoordinateTable("resolution.csv", build, False, rows)
                    for build, rows in sorted(resolution_by_build.items())
                ),
            ]
        )
    )

    # The resolution step, the compile's own (RM367). The standing exemption kept a check over RESOLVED
    # rows compile-only, and it never held for this table: applying it is pure computation over bytes
    # this pass has already loaded, so the pre-flight runs the very function the compile runs, over the
    # rows the compile keeps (the post-drop survivors), and publishes its refusals in the compile's
    # words. That retired three hand-kept copies (coverage, `withdrawn`, `ambiguous`) and the two ladders
    # that were pinned compile-only. What it still cannot run is the deprecated `ensembl_cache`
    # reference, which it is not handed; with no table beside the spec that reference places the rows,
    # so the coverage judgement is left to the compile (`legacy_reference`).
    all_errors.extend(restate_error(error, f"resolution: {error}") for error in other_refusals)
    all_warnings.extend(other_warnings)
    resolved_variants = authored_survivors
    legacy_places_rows = legacy_reference and not membership_table
    #: The deprecated reference will place rows this pass cannot see, so every judgement over the
    #: resolved rows is the compile's on that path: asked here over the unresolved rows, a count-bearing
    #: sentence would differ from the compile's and both would publish (`@no-rerun-with-counts`).
    legacy_resolves = resolve_with_ensembl and legacy_places_rows
    #: A table that did not load whole is there, so neither "no resolution.csv" nor "left unplaced" is
    #: established: the step is not run over an empty stand-in, and nothing is refused for it (RM565).
    resolution_unread = "resolution.csv" in not_fully_read
    resolution_ran = (
        bool(variants) and resolve_with_ensembl and not legacy_places_rows and not resolution_unread
    )
    if resolution_ran:
        resolved = resolve_variants(
            authored_survivors,
            membership_table,
            declared_build,
            table_present=injected.present,
            _withdrawals_checked=True,
            strict=strict,
        )
        all_errors.extend(resolved.refusals)
        all_warnings.extend(w for w in resolved.warnings if w not in all_warnings)
        resolved_variants = resolved.variants
        # A filled coordinate has no authored chrom cell. Keep the line-specific errors above
        # for authored coordinates instead of reporting them again under the stored spelling.
        filled = [row for row in resolved_variants if "chrom" not in (row.authored_ident or ())]
        all_errors.extend(_check_variant_contigs(filled, declared_build))
    # `strict`'s aggregate over the rows resolution left unplaced — under `--no-resolve` and on a
    # non-GRCh38 build too, where the compile refuses them and this pass used to say valid.
    if strict and variants and not legacy_resolves and not resolution_unread:
        reasons = _no_table_reasons(
            injected,
            resolve=resolve_with_ensembl,
            genome_build=declared_build,
            legacy_reference=legacy_reference,
        )
        all_errors.extend(
            unplaced_refusal(
                resolved_variants, None if reasons else membership_table, no_table_reasons=reasons
            )
        )

    # The derived tables keyed by position or identity, against the resolved rows — the rows the compile
    # asks them against, since an rsID-only variant has a position only now (RM367). Warning-only in both
    # modes; they were compile-only under the resolved-rows exemption this pass no longer needs.
    if not legacy_resolves:
        # The extent rows against the variant rows they describe (RM688), over the rows the compile asks.
        # A refused extent table is its own finding; its surviving rows are not judged twice.
        if extent_rows and not extent_errors:
            sv_errors, sv_warnings = check_sv_extents(extent_rows, resolved_variants, haplotypes=haplotypes)
            all_errors.extend(sv_errors)
            all_warnings.extend(w for w in sv_warnings if w not in all_warnings)
        # The module's subjects over the resolved rows (RM362's one answer, RM367's view): the same call
        # `compile_module` makes over its resolved variants and kept table kinds.
        resolved_subjects = module_subjects(
            {"variants.csv": resolved_variants, **survivors},
            unreadable=not_fully_read,
            resolution=placements,
            genome_build=declared_build,
        )
        frequency_rows = _fact_rows(fact_rows, FrequencyRow)
        # Position-keyed, so a table that would have placed a variant and did not load leaves these two
        # unanswered; the identity-keyed GWAS check is not touched by it.
        if not resolution_unread:
            all_warnings.extend(_cross_check_frequencies(frequency_rows, resolved_subjects))
        all_warnings.extend(
            _check_ba1_lint(
                frequency_rows,
                resolved_variants,
                threshold=ba1_threshold,
                resolution=placements,
                genome_build=declared_build,
            )
        )
        if not resolution_unread:
            all_warnings.extend(
                _cross_check_clinical_assertions(
                    _fact_rows(fact_rows, ClinicalAssertionRow),
                    resolved_subjects,
                )
            )
        all_warnings.extend(
            _cross_check_gwas_effects(_fact_rows(fact_rows, GwasEffectRow), resolved_subjects)
        )
        all_warnings.extend(
            _cross_check_gwas_summary_stats(_fact_rows(fact_rows, GwasSummaryStatRow), resolved_subjects)
        )
        for table, model in (
            ("locus_to_gene.csv", LocusToGeneRow),
            ("colocalisations.csv", ColocalisationRow),
            ("consequences.csv", ConsequenceRow),
        ):
            all_warnings.extend(
                _cross_check_opentargets(_fact_rows(fact_rows, model), resolved_subjects, table=table)
            )

    # Same rule about where a check belongs: the VCF pointer columns are authored cells read against
    # two spec-derived constants, with no resolution step and no `output_dir` in sight, so the
    # pre-flight is exactly where an author should hear about them.
    all_warnings.extend(_check_vcf_pointers(variants, loaded_kinds))

    # The injected citation sidecar against BOTH citation sites, now that studies are loaded.
    #
    # **`survivors`, not `loaded_kinds`** (RM210). Every message this check builds embeds a COUNT, and
    # `compile_module` runs it a second time over its own post-drop tables, de-duplicating on the
    # message. Handing this side the pre-drop tables made the two sentences differ by a number, so both
    # survived the dedup and one manifest carried "1 citation(s) … ['99999999']" beside "2 citation(s)
    # … ['29165669', '99999999']" with `warnings_summary: {literature_row_uncited: 2}` for one finding.
    # `@no-rerun-with-counts` is the rule; the repair is to make the two inputs the same rather than to
    # stop re-running, because a citing table that is also symbolic-droppable (`pharm_variants.csv` is
    # both) is the only thing that separated them. `survivors` is the same post-drop view the
    # positional fill above already uses, computed once for exactly this reason.
    all_warnings.extend(
        _cross_check_literature(
            literature_rows,
            studies,
            citing_survivors,
            overrides=overrides,
            literature_present=LiteratureRow in fact_rows,
            all_citations_read=not_fully_read.isdisjoint({"studies.csv", *citing_survivors}),
        )
    )

    # The study-side half of allele membership (RM91), here for the same parity reason as the check
    # below: it is a mode ladder, so leaving it compile-only would let `validate --strict` report valid
    # on a module `compile --strict` refuses.
    #
    # **Outside `if variants:`, and that is the whole of RM93's first half.** It sat inside, under a
    # comment claiming it was audited "by check, not by table", so it never ran for the one composition
    # it was written for: a module with a table kind, `studies.csv` and `resolution.csv` and no
    # `variants.csv` at all. The compile side has always run it unconditionally, so the two disagreed
    # exactly where it mattered. `membership_table` is filled from `resolution.csv` in the sidecar loop
    # far above and is in scope regardless of whether any variant was authored, which is why the check
    # simply moves rather than needing an input rebuilt. `@parity-by-check`, `@validate-refuses-all`.
    study_allele_errors, study_allele_warnings = _check_study_effect_alleles(
        studies, membership_table, strict=strict
    )
    all_errors.extend(study_allele_errors)
    all_warnings.extend(study_allele_warnings)
    # RM326's class check, outside `if variants:` for the same reason: a citation-only `studies.csv`
    # (RM47) beside a table kind and no `variants.csv` is legal, and its classes need the same check.
    all_warnings.extend(_check_phenotype_classes(studies))
    # RM557, beside it and outside `if variants:` for the same reason.
    all_warnings.extend(
        _check_population_without_ancestry(studies, species=species, genome_build=declared_build)
    )
    # RM687, beside it for the same reason; it reads the build too, because a module stating no
    # species is human only when its assembly is.
    all_warnings.extend(_check_breed_on_human_module(studies, species=species, genome_build=declared_build))
    # The two gene-keyed orphan checks, over `kept` (above): the compile's view, so one sentence each.
    # Called by name, one branch each, so RM367's path roster (`check_paths`) sees both on this path.
    for table, rows in gene_keyed_rows:
        if table == "gene_metrics.csv":
            all_warnings.extend(_cross_check_gene_metrics(_model_rows(rows, GeneMetricsRow), kept))
        else:
            all_warnings.extend(_cross_check_gene_validity(_model_rows(rows, GeneValidityRow), kept))
    # The study-orphan check, outside `if variants:` (the lead, 2026-11-04): a diplotype-only or
    # PGx-only module cites variants as much as a SNP module does, and the gate skipped it outright
    # (`@roster-is-as-wide-as-the-tables-it-reads`). A study's variant is carried when a row on the
    # locus roster carries it, a symbolic-allele row the compile drops included; a meta member reaches
    # only rows already on it (RM28's widening, now a subset the roster covers by construction).
    study_index = _StudyIndex(studies, resolution=placements, genome_build=declared_build)
    if studies:
        _, study_warnings = _cross_validate_studies(studies, subjects, study_index=study_index)
        all_warnings.extend(study_warnings)
        # Use the authored rows a compile keeps. Expansion would count a genotype several
        # times, and a best-effort drop cannot survive reverse to be counted on the next lap.
        # The compile inherits the pre-flight's sentence, including its denominator.
        # A collision refuses to select a file before parsing. The reader marks both
        # that and an incomplete parse unread, so neither can establish a nonmatch.
        if not_fully_read.isdisjoint({"variants.csv", "studies.csv", "resolution.csv"}):
            all_warnings.extend(_check_variant_without_study(authored_survivors, study_index=study_index))
            # The evidence columns use the post-resolution rows. The compile inherits this count.
            all_warnings.extend(_check_study_effect_units(resolved_variants, study_index=study_index))
    # The injected table's own rows against the same authored subjects (RM422, S138): a row whose
    # subject left the module is read by no check above, and the compile hashes it into
    # `manifest.derived`. Here and not in `compile_module`, which runs this pass and keeps its warnings;
    # a second emission there would publish the count twice (`@no-rerun-with-counts`). `subjects` takes
    # identities from authored rows only (the table widens positions, never identities), so a table row
    # never vouches for itself.
    # A study names an LD proxy no locus table does, so an unread study row withholds here too (RM564).
    if "studies.csv" not in not_fully_read:
        all_warnings.extend(
            _cross_check_resolution(injected.rows, subjects, studies, study_keys=study_index.placement_keys)
        )

    if variants or terms:
        cross_errors, cross_warnings = _cross_validate_variants(variants)
        all_errors.extend(cross_errors)
        all_warnings.extend(cross_warnings)
        # A QUAL floor on a row decided from reference evidence (RM313, which retired RM57's inverted
        # reading). Authored cells only — resolution fills neither `requires_callable` nor
        # `quality_from` — so the pre-flight sees exactly what the compile will.
        all_warnings.extend(_check_qual_floor_on_reference_evidence(variants))
        # Allele membership, which was compile-only and should never have been. It is pure computation
        # over authored rows plus the injected table, needs no `output_dir` — the standing rule for what
        # belongs here — and it is a **mode ladder**, so `validate --strict` reported `valid` for a
        # module `compile --strict` then refused. The same defect the 2026-08-07 audit fixed for
        # `_verify_vrs_ids` and `_check_p_value_num`; this one sat beside them and was missed because
        # that pass went table by table rather than check by check. Its docstring already says it runs
        # on the AUTHORED rows *before* resolution expands them, which is exactly what makes it
        # computable here, where there is no resolution step at all. `membership_table` is empty when
        # the module carries no `resolution.csv`, and that is a working input: a row authoring its own
        # `ref`/`alts` is judged against those, and a row with neither is skipped either way.
        membership_errors, membership_warnings = _check_allele_membership(
            variants, membership_table, strict=strict, terms=terms, genome_build=declared_build
        )
        all_errors.extend(membership_errors)
        all_warnings.extend(membership_warnings)
    if variants:
        # Genotype coverage (S32). Here and **only** here: it is warning-only in both modes, so there
        # is no severity a compile-side re-run could recover, and its message carries a count — which
        # after resolution would be counted over the expanded rows and print a second, differently
        # numbered copy of the same finding into `manifest.compilation.warnings`. It reads authored
        # genotypes plus, for the reference allele alone, the injected table, so this side sees
        # everything it needs. `compile_module` inherits the warning through `validation.warnings`.
        # A gap in a site's genotypes is a claim about every row of it, and the reference allele is read
        # off `resolution.csv` (RM565).
        if not_fully_read.isdisjoint({"variants.csv", "resolution.csv"}):
            all_warnings.extend(_check_genotype_coverage(variants, membership_table))
        # RM279's conclusion rule, here for the same reason as the coverage check above: authored cells
        # only, so the compile inherits it rather than re-running it (RM308, `@parity-by-check`).
        all_warnings.extend(_check_conclusion_genotypes(variants))
        # Ploidy runs here *and* post-resolution in `compile_module`, because the two passes see
        # different rows. Here it catches a hand-written `MT,3243,A/G` on the standalone `validate`
        # command, where there is no resolution step at all; there it catches the rsID-authored form,
        # whose `chrom` does not exist until the table has been consulted. A row that both passes can
        # see produces the same string twice, which compile de-duplicates.
        # `config` is None when the spec itself failed to load; default rather than crash, since
        # the point of `validate` is to report every problem it can, not to stop at the first.
        all_warnings.extend(_check_contig_ploidy(variants, declared_build, species=species))
        # And the resolved rows' answers, which the compile asks after resolution (RM367): ploidy on the
        # `chrom` resolution filled, and the identity checks an expansion can break. A post-resolution
        # error restating one the authored rows already drew (resolution changed nothing at that row) is
        # not listed twice; every other one is, whatever else this pass found.
        all_warnings.extend(
            w
            for w in ploidy_after_resolution(resolved_variants, declared_build, species=species)
            if w not in all_warnings
        )
        if resolution_ran:
            all_errors.extend(
                e
                for e in identity_after_resolution(resolved_variants, declared_build)
                if e.removeprefix("post-resolution: ") not in all_errors
            )
        # `flags` is an open vocabulary — surface non-reserved tags as INFO (not a warning; nothing
        # is wrong). ROADMAP 0.3 item 4.
        unknown_flags = sorted(
            {tag for v in variants if v.flags for tag in v.flags if tag not in RESERVED_FLAGS}
        )
        if unknown_flags:
            all_info.append(
                f"Non-reserved flags in use (allowed; reserved tags are "
                f"{sorted(RESERVED_FLAGS)}): {unknown_flags}"
            )

    direction_warnings, withheld = _check_study_effect_directions(studies)
    all_warnings.extend(direction_warnings)
    stats: dict[str, _Stat] = {"study_count": len(studies), "study_effect_direction_withheld": withheld}
    if config:
        stats["module_name"] = config.module.name
    if kind_row_counts:
        stats["table_rows"] = kind_row_counts
    # The family-independent size, promoted from de-facto to documented (S72). The scalar counters
    # below describe `variants.csv` alone, so `variant_count: 0` on a `pharm_variants`-led module is
    # narrow rather than wrong — but a caller asking *how big is this module* had only `table_rows`,
    # which nothing in the contract mentioned.
    #
    # `variants.csv` and `studies.csv` are the SNP core and sit OUTSIDE `TABLE_KINDS`, so they are
    # added by hand rather than swept up — the first draft summed `kind_row_counts` alone and
    # reported `row_count: 0` for a twelve-variant module, which is the very defect this key exists
    # to fix, one family over. Counted as authored rows (not distinct keys, which is `variant_count`'s
    # job) so the number means the same thing for every family.
    stats["row_count"] = sum(kind_row_counts.values()) + len(variants) + len(studies)
    gene_bearing = {
        csv_name: loaded_kinds.get(csv_name) or [] for csv_name, _model in _GENE_BEARING_TABLE_KINDS
    }
    # Unconditional where it used to be `if variants:` — a table-only module has no variant rows and is
    # exactly the module whose genes were being dropped (S57). It then stood behind `if variants or
    # any(gene_bearing.values())`, on the reasoning that the skipped keys are all zero and `Stats`
    # defaults them to zero. That holds for the counts and not for the two tier maps: `Stats` defaults
    # those to `{}`, and `clin_sig_tier_counts` promises every tier as a key because an absent one is
    # ambiguous between zero and not counted. The first module with neither variants nor a gene-bearing
    # table, an ancestry panel (RM761), published both maps empty.
    stats.update(module_stats(variants, gene_bearing))
    all_warnings.extend(_check_composite_gene_cells(variants, gene_bearing))
    # RM366. Authored cells only, so the compile inherits the finding from this pre-flight.
    authored_tables: _Tables = {
        "variants.csv": variants,
        "studies.csv": studies,
        **loaded_kinds,
        **{table.csv: non_kind[table.csv][0] for table in AUTHORED_NON_KIND_TABLES},
    }
    all_warnings.extend(_check_half_stated_pairs(authored_tables))
    all_warnings.extend(_check_row_signs(authored_tables, line_numbers=sign_lines))

    return (
        ValidationResult(
            valid=len(all_errors) == 0,
            errors=all_errors,
            warnings=all_warnings,
            info=all_info,
            stats=stats,
        ),
        all_warnings,
    )


def _check_half_stated_pairs(tables: _Tables) -> list[str]:
    """Report each advisory companion rule whose required companion is absent.

    The pairs are declared on the models (`_PAIRED_FIELDS`, `base.Companion`) and the ones that refuse
    never reach here — the row failed to load. What is left is `refuse=False`: keep a published
    shape, or retain evidence even when its effect allele is unknown. Only the author can supply
    that missing allele or say which measure a number represents.

    One warning per (table, column, companion), with the row count and one example value, never one
    per row — a table missing a measure is usually missing it on every row.
    """
    found: dict[tuple[str, Companion], list[object]] = {}
    for csv_name, rows in tables.items():
        for row in rows:
            for rule in half_stated(row):
                found.setdefault((csv_name, rule), []).append(getattr(row, rule.field))
    return [
        CodedWarning(
            "paired_field_half_stated",
            f"{csv_name}: {len(values)} row(s) state {rule.field} with {' or '.join(rule.needs)} empty "
            f"(e.g. {rule.field}={values[0]!r}) — {rule.reason}.",
        )
        for (csv_name, rule), values in sorted(found.items(), key=lambda item: (item[0][0], item[0][1].field))
    ]


#: Separators that make a `gene` cell look like a list. Not a splitting rule — a detection one. `;`
#: is the reported case (ClinPGx exports `IFNL3;IFNL4` for the locus); the others are here because a
#: cell carrying any of them has the same effect on `stats.genes` and the same ambiguity about intent.
_GENE_LIST_SEPARATORS = (";", ",", "|", "/")


def _check_composite_gene_cells(
    variants: list[VariantRow], kind_rows: dict[str, list[BaseModel]]
) -> list[str]:
    """Warn when a single-valued `gene` cell looks like a list, and split nothing (S72).

    Since RM121 made `stats.genes` the field a registry's gene index is fed from, a composite cell
    becomes a **third gene** beside its two parts — `module_stats` does `genes.add(gene)` on the raw
    value — so `IFNL3;IFNL4` is published as a search term nobody will ever type. `VariantRow.gene` is
    `str | None` with no validator and neither is any other kind's, so nothing noticed.

    **It reports and never repairs, which is the reporter's own scoping and the right call.** Splitting
    would guess at a vocabulary, and `IFNL3;IFNL4` may legitimately name *the locus*, which is a real
    thing in that dataset — the value also came straight out of an upstream export rather than being
    the author's invention, so refusing it would refuse a faithful transcription. Naming the rows lets
    a human decide which of the two it is; that is all this can honestly do.

    Aggregated by cell rather than emitted per row: the reported module carried 33 rows sharing one
    value, and a per-row warning would be 33 lines saying one thing.
    """
    seen: dict[str, int] = {}
    for row in [*variants, *(r for rows in kind_rows.values() for r in rows)]:
        gene = (getattr(row, "gene", None) or "").strip()
        if gene and any(sep in gene for sep in _GENE_LIST_SEPARATORS):
            seen[gene] = seen.get(gene, 0) + 1
    if not seen:
        return []
    named = ", ".join(f"{cell!r} ({count} row(s))" for cell, count in sorted(seen.items()))
    return [
        CodedWarning(
            "composite_gene_cell",
            f"{len(seen)} gene cell(s) contain a list separator and are published as single gene names: "
            f"{named}. `stats.genes` is what a registry's gene index reads, so a composite value becomes "
            f"a gene nobody will search for, beside its parts. Nothing is split here — a composite may "
            f"legitimately name the locus — so either give the row one symbol, or leave it and know the "
            f"index will not find the module by either part.",
        )
    ]
