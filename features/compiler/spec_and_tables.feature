# The spec directory: which files the compiler reads, which it tolerates, and what a cell may spell.
#
# Source of truth: compiler/src/just_dna_compiler/compiler/, schema/src/just_dna_format/layout.py,
# docs/COMPILER.md § "The compile pipeline", docs/SCHEMAS.md's CSV families.
#
# Standing contract (S16): unknown files in a spec directory are IGNORED on purpose. A module may carry
# curation notes or a publisher's receipt, neither of which reaches `artifact.files` and so neither of
# which moves the digest. Every finding below is a narrow exception to that tolerance, not a retreat
# from it (`@misspelled-tables`).

Feature: The spec directory and the cells inside it
  A near-miss table name is the one case where "ignored" is the wrong answer, because the author's rows
  are silently dropped and the compile is green.

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_row_signs
  @code:state_direction_disagree @actionable @both_modes
  Scenario: the legacy state and the direction disagree on one genotype
    Given a variants.csv row stating risk in state and protective in direction
    When the module is validated or compiled
    Then a warning says "state and direction give opposite signs"
    And both cells keep their values

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_row_signs
  @code:clin_sig_opposite_sign @actionable @both_modes
  Scenario: a clinical call and a protective effect may describe different traits
    Given a diplotypes.csv row stating pathogenic in clin_sig and protective in direction
    When the module is validated or compiled
    Then a warning says "clin_sig and other cells give opposite signs"
    And it asks the author to confirm the combination even under strict

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_misspelled_tables
  @code:table_file_near_miss @actionable @both_modes
  Scenario: a mistyped table name, one small edit from a real one
    Given a spec directory containing "varaints.csv"
    When the module is compiled
    Then a warning fires saying it is "not a table this compiler reads"
    And it says "if that is a typo, every row in it is being silently ignored"
    And it restates that "Unknown files are otherwise tolerated"

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_misspelled_tables
  Scenario: an unrelated filename stays quiet
    Given a spec directory containing "curation-notes.csv"
    When the module is compiled
    Then no near-miss warning fires
    # Keyed on near miss rather than on "unknown csv": warning about every unrecognised file would fire
    # on the legitimate sidecars the contract exists to permit, so the check has to be high-precision or
    # it undoes the tolerance. `difflib` at a 0.8 cutoff catches a transposition, a doubled or dropped
    # letter, and a singular/plural slip.

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_misspelled_tables
  Scenario: the derived/ tree is scanned too
    Given a spec directory containing "derived/varaints.csv"
    When the module is compiled
    Then the near-miss warning fires there as well
    # RM49: tolerating a second input location without teaching this check about it would put a typo'd
    # table exactly where the guard cannot see it, re-opening the hole S16 closed as the price of a
    # convenience.

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_misspelled_tables
  @code:table_file_misplaced @actionable @both_modes
  Scenario: an authored table sitting where only sidecars live
    Given a spec directory containing "derived/variants.csv"
    When the module is compiled
    Then a warning fires saying it holds "only the machine-written sidecars"
    And it says "every row in it is being silently ignored" and to move it to the spec root
    And it states that only resolution.csv and the fact tables have a second legal home

  # source: compiler/src/just_dna_compiler/compiler/tables.py
  # anchor: _locate_sidecar
  # text: schema/src/just_dna_format/layout.py
  @code:sidecar_spelling_deprecated @actionable @both_modes
  Scenario: reading a sidecar under its deprecated spelling
    Given a spec directory carrying "sources.csv" rather than "licensing.csv"
    When the module is compiled
    Then a warning fires saying it is "the deprecated spelling of this table and will be removed at 1.0"
    And it names the preferred spelling and says the file "is read exactly as before until then"
    And it says the compiled parquet and manifest key keep their current names
    # Actionable by construction, which is what the 0.6 cadence amendment requires of a deprecation in a
    # minor: the replacement exists, the old name is not mandatory, and the migration is `git mv`.
    # On a split tree the notice names WHICH copy rather than a bare filename that could be either.

  # source: compiler/src/just_dna_compiler/compiler/tables.py
  # anchor: _locate_sidecar
  # text: schema/src/just_dna_format/layout.py
  @refusal @both_modes
  Scenario: both spellings present is an error, not a precedence rule
    Given a spec directory carrying both "sources.csv" and "licensing.csv"
    When the module is compiled
    Then it refuses saying they "are the same table in two places, and both are present"
    And it says neither "can be preferred without discarding the other"
    # Not a merge and not newest-wins. These tables are fact-hashed and human-overridable — a curator
    # edits a row the enricher wrote and that edit is the point — so two copies are two legitimate
    # claims and picking one discards somebody's work without saying so (`@sidecar-name-and-place`).

  # source: compiler/src/just_dna_compiler/compiler/manifest.py
  # anchor: _read_verification_block
  # text: schema/src/just_dna_format/layout.py
  @code:verification_two_copies @actionable @both_modes
  Scenario: the same collision on the attestation is a warning, because the outcome is already weaker
    Given a spec directory carrying verification.json in both the root and derived/
    When the module is compiled
    Then a warning fires rather than a refusal
    And no verification is published
    # Two attestations are two claims, neither may be preferred, so nothing is published — the outcome is
    # already the weak one, and refusing would add nothing. The message is built by `layout` as a refusal
    # and coded at the point where it becomes a warning, which is the only place that knows it is one.

  # source: compiler/src/just_dna_compiler/compiler/manifest.py
  # anchor: _check_logo_magic
  @code:logo_magic_mismatch @actionable @both_modes
  Scenario: a JPEG named logo.png
    Given a spec directory with a JPEG saved as logo.png
    When the module is validated and compiled
    Then each command warns once that the logo lacks the PNG signature
    And the warning says that matching leading bytes "do not show that the rest of the file decodes"
    And the same warning fires under strict and the compiler ships the logo unchanged

  # source: compiler/src/just_dna_compiler/compiler/manifest.py
  # anchor: ancillary_errors
  @refusal @both_modes @parity
  Scenario: the selected logo cannot be opened
    Given a spec directory with an unreadable logo.png
    When the module is validated and compiled
    Then both refuse with logo_unreadable saying the logo "could not be read"
    And neither warns of a format mismatch
    And the compiler leaves the output directory absent

  # source: compiler/src/just_dna_compiler/compiler/manifest.py
  # anchor: ancillary_errors
  @refusal @both_modes @parity
  Scenario: the selected readme cannot be opened
    Given a spec directory with an unreadable README.md
    When the module is validated and compiled
    Then both refuse with readme_unreadable saying the readme "could not be read"
    And the compiler leaves the output directory absent

  # source: compiler/src/just_dna_compiler/compiler/manifest.py
  # anchor: discover_logs
  @code:log_file_not_shipped @actionable @both_modes
  Scenario: a file under logs/ that discovery leaves behind
    Given a spec directory whose logs/ holds "notes.svg", "data.bin", a "ledger.jsonl" with one bad line, and "authoring.log"
    When the module is compiled
    Then one warning per file left behind says it "does not ship with the module", naming the path
    And for the SVG the reason is that "an SVG is XML that can carry script, so it never ships"
    And for the ledger it names the first bad line, since "every non-blank line of a .jsonl must parse as JSON"
    And authoring.log ships and draws no warning
    And the same warnings fire under strict, and the compile succeeds in both modes
    # RM337. One reason per arm of `_log_left_behind_reason`, which also decides the verdict, so the two
    # cannot drift: a hidden path, a symlink or a path under one, a file over the ceiling (both sizes
    # named), a file the compile could not read, an image with the wrong signature, SVG, any other
    # extension, text that is not UTF-8, a `.json` that does not parse, a `.jsonl` line that does not
    # parse. RM348 holds every discovered path to the link, size and read rules, a top-level `*.log` and
    # `logs/` itself included. An explicit `log_files` list ships what it names and draws none; a
    # non-`.log` file beside the spec is the ordinary tolerance of unknown files, not a log.

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  @code:module_version_coerced @actionable @both_modes
  Scenario: a module version that is not SemVer
    Given a module_spec.yaml whose version reads "1.2"
    When the module is compiled
    Then a warning names the coerced SemVer value
    And it says the version "is advisory either way"
    And the module compiles under the coerced value
    # A `mode="after"` validator cannot rescue a value the field's type rejects first
    # (`@yaml-version-int`), which is why the coercion is where it is.

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _check_composite_gene_cells
  @code:composite_gene_cell @actionable @both_modes
  Scenario: a gene cell that looks like a list
    Given 33 variants.csv rows sharing the gene cell "IFNL3;IFNL4"
    When the module is compiled
    Then one warning fires, not 33
    And it says the composite value "becomes a gene nobody will search for, beside its parts"
    And it says "Nothing is split here"
    # It reports and never repairs: splitting would guess at a vocabulary, and `IFNL3;IFNL4` may
    # legitimately name THE LOCUS, which is a real thing in that dataset. The value also came straight
    # out of an upstream export, so refusing it would refuse a faithful transcription. `stats.genes` is
    # what a registry's gene index reads, which is what makes a composite cell a third gene.

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _check_study_effect_directions
  @code:study_effect_direction_disagrees_with_size @actionable @both_modes
  Scenario: a study reports a decrease and an odds ratio above one
    Given a study reporting a decrease for its effect allele with OR 1.3
    When the module is validated or compiled in either mode
    Then the warning says "effect_direction disagrees with effect_size" and names the study and both values
    And the study row is kept

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # text: schema/src/just_dna_format/spec.py
  # anchor: _check_half_stated_pairs
  @code:paired_field_half_stated @actionable @both_modes
  Scenario: a published column stated without its companion
    Given 11 studies.csv rows stating an effect_size with no effect_measure
    When the module is compiled
    Then one warning fires, not 11, and it counts the rows
    And it says "Reported rather than refused"
    And the module compiles
    # The pairs are declared on the models (`_PAIRED_FIELDS`, RM366). A pair whose columns are new in 0.8
    # refuses the row at load and never reaches this check; one a published module may already hold
    # half-stated is reported, because refusing it would stop that module validating (P3). Nothing is
    # filled: which measure a number is, is a claim.

  # source: compiler/src/just_dna_compiler/compiler/vcf_checks.py
  # anchor: _check_vcf_pointers
  @code:vcf_pointer_key_collision @actionable @both_modes
  Scenario: a pointer naming a key INFO and FORMAT both define
    Given a variants.csv row whose source_field is "AF"
    When the module is compiled
    Then a warning fires saying "the pointer does not say which field it means"
    And the remedy is to qualify it as INFO/AF or FORMAT/AF
    And a bare key "stays legal and keeps meaning unqualified, which is why this is a warning"
    # A VCF field is not identified by its name: INFO and FORMAT are two reserved-key tables colliding on
    # DP, AD, ADF, ADR, MQ, AF and — since 4.4 — CN. Both readings are usually type-compatible, so
    # nothing detects the confusion. `reference_examples/mt_heteroplasmy` shipped `source_field=AF`
    # meaning this person's heteroplasmy fraction, where the spec's AF is the cohort frequency of the
    # same ALT — one of those tells a carrier they are asymptomatic on the strength of how rare the
    # variant is in a reference panel.

  # source: compiler/src/just_dna_compiler/compiler/vcf_checks.py
  # anchor: _check_vcf_pointers
  @code:vcf_pointer_unselected_element @actionable @both_modes
  Scenario: a pointer at a multi-valued field with no element rule
    Given a variants.csv row pointing at a field the spec defines as multi-valued
    And no companion element rule
    When the module is compiled
    Then a warning fires saying "the pointer names a list rather than a number"
    And it says that on a Number=R field "the reference is element zero"
    # Which is why each ranging rule comes in a pair: `largest` counts the reference and `largest_alt`
    # does not.

  # source: compiler/src/just_dna_compiler/compiler/vcf_checks.py
  # anchor: _check_vcf_pointers
  @tri_state
  Scenario: a key the spec does not define has no cardinality this tier may assert
    Given a variants.csv row pointing at "REPCN", which is ExpansionHunter's key and not the spec's
    When the module is compiled
    Then no element-rule warning fires
    # `vocab.VCF_FIELD_NUMBER` is a transcription of the spec's own reserved-key tables and answers
    # `None` for anything outside them. Asserting a cardinality would be a source convention wearing a
    # fact (P2). Unknown withholds.

  # source: compiler/src/just_dna_compiler/compiler/vcf_checks.py
  # anchor: _check_qual_floor_on_reference_evidence
  @code:qual_floor_on_reference_evidence @actionable @both_modes
  Scenario: a quality floor stated against QUAL on a row decided from a reference record
    Given variants.csv rows with requires_callable true, quality_from "QUAL" and min_quality 30
    When the module is compiled
    Then a warning says "a QUAL floor cannot be read on the evidence this row is decided from"
    And it says the spec "reserves no per-sample reference-confidence key"
    And it is aggregated to one line with examples
    # QUAL is the confidence in whatever ALT asserts (VCF §1.6.1 item 6), so it never inverts, and a
    # high QUAL where ALT is '.' is a confident reference call. RM57 read it the other way round and
    # told authors so on every compile; RM313 retired that code (`quality_floor_inverted` stays in the
    # vocabulary, emitted by nothing, because published manifests carry it). What is actually wrong
    # with the combination is that a reference block usually leaves QUAL missing, so the check cannot run.

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  @code:panel_block_deprecated @actionable @both_modes
  Scenario: a deprecated panel block whose one reader has been replaced
    Given a module_spec.yaml declaring a `panel:` block
    And a clinvar licence row carrying a `dataset`
    When the module is compiled
    Then a warning says the block "is deprecated in 0.6 and removed at 1.0"
    And it says "Move `genes`, `significance` and `reference_sha256` into `panel_provenance:`"

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  Scenario: the same block where nothing has replaced it yet says the opposite
    Given a module_spec.yaml declaring a `panel:` block
    And no clinvar or annotation licence row carrying a `dataset`
    When the module is compiled
    Then the warning says "Do NOT delete the block yet"
    And it says the block "is currently the only record of which snapshot this module was drafted from"
    And it warns that re-drafting will not backfill the licence row

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  Scenario: a migrated panel still carries its deprecated block
    Given a module with both panel blocks and a filled ClinVar licence dataset
    When the module is validated
    Then the warning says the three fields "already have their home in `panel_provenance:`"

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _panel_provenance_warnings
  @code:panel_unmatched_not_requested @actionable @both_modes
  Scenario: the unmatched list includes genes outside the requested panel
    Given genes_unmatched names two genes missing from genes
    When the module is validated or compiled
    Then one warning gives examples "absent from the requested genes"

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _panel_provenance_warnings
  @code:panel_unmatched_has_rows @actionable @both_modes
  Scenario: the unmatched list includes genes in variant rows
    Given variants.csv names a gene listed in genes_unmatched and another row has no gene
    When the module is validated or compiled
    Then one warning names genes that "already appear in variants.csv"
    And it says to "re-run draft-panel"

  # source: compiler/src/just_dna_compiler/compiler/binning_checks.py
  # anchor: _check_binning_grounding
  @code:bins_ungrounded @actionable @both_modes
  Scenario: a binning table stating thresholds with no evidence anywhere in the module
    Given a repeat_alleles.csv stating four thresholds
    And no studies.csv rows and no bin pmid
    When the module is compiled
    Then a warning names how many of how many bins state a threshold with no grounding
    And it fires in both modes
    # Grounding is enforced where it is most often automatic and silent where it is most interpretive: a
    # `variants.csv` row is frequently drafted from ClinVar with citations attached, while where 36 rather
    # than 35 CAG becomes "reduced penetrance" is a clinical judgement drawn from specific literature and
    # is exactly the number a reader would want to check. `reference_examples/htt_repeat_expansion`
    # compiled green under `--strict` stating four thresholds with no citation anywhere.

  # source: compiler/src/just_dna_compiler/compiler/binning_checks.py
  # anchor: _check_binning_grounding
  Scenario: a bin carrying its own pmid is grounded and is not counted
    Given a repeat_alleles.csv whose threshold rows each carry a pmid
    When the module is compiled
    Then no grounding warning fires
    # RM47 made the remedy sayable: `MeasureBinRow.pmid` is a pointer on the row that states the
    # threshold, and `StudyRow`'s subject requirement was relaxed in the same release so the citation row
    # describing that paper need not invent a variant to hang off (`@rm47-bin-cites`).

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _validate_table_kind
  @code:duplicate_row_by_spelling @actionable @both_modes
  Scenario: two rows of a pre-0.8 table that are one key spelled two ways
    Given an allele_function.csv carrying rows "APOE,ε4" and "apoe,ε4"
    When the module is compiled
    Then a warning fires whose text contains "one key spelled two ways"
    And it states that "from 1.0 this is a compile refusal under strict"
    # Never a refusal before 1.0 (D9, Principle 3): the table predates 0.8, so a published module may hold
    # both rows. A table new in 0.8 or later keys canonically and refuses the pair as a duplicate.

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  @code:unknown_genome_build @actionable @both_modes
  Scenario: the format has no taxon for this assembly spelling
    Given a module on an unlisted assembly with or without a stated species
    When the author validates or compiles it in either mode
    Then a warning says "unknown genome_build" and lists every known spelling
    And a spelling differing only in case gets a "did you mean" suggestion first
    And the unfamiliar spelling alone never prevents compilation

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  @code:missing_species @actionable @both_modes
  Scenario: the author omitted the taxon
    Given a module with no species statement
    When the author validates or compiles it in either mode
    Then a warning says "missing species" and suggests an id only for a known assembly
    And it says "If the module was closed, run 'close' again after the edit."
    And only for a known human assembly it says "A module published before 0.14 needs no edit because it already reads as human."

  # source: compiler/src/just_dna_compiler/compiler/validate.py
  # anchor: _validate_spec
  @code:missing_genome_build @actionable @both_modes
  Scenario: the author omitted the assembly
    Given a module relying on the default genome build, with a human or unstated species
    When the author validates or compiles it in either mode
    Then a warning says "missing genome_build" and shows the line to add
    And a stated non-human species is refused instead, with one error listing the taxon's known assemblies (RM679)

  # source: compiler/src/just_dna_compiler/compiler/sv_extent_checks.py
  # anchor: check_sv_extents
  @code:sv_extent_describes_nothing @actionable @both_modes @parity
  Scenario: an extent row for an allele no variants.csv or haplotypes.csv row carries
    Given an sv_extents.csv row for a 500-base deletion at 2:47475521
    And a variants.csv whose row at 2:47475521 carries a 926-base deletion
    And no haplotypes.csv row defining the 500-base deletion at that site
    When the module is compiled
    Then a warning fires saying the rows "describe nothing the module matches"
    And it asks the author to "Check the allele's spelling"
    And the extent row is still compiled, with an empty variant_key in sv_extents.parquet
    # Never a refusal: an extent describes a claim, and one that matches no row changes no answer.

  # source: compiler/src/just_dna_compiler/compiler/trait_fact_checks.py
  # anchor: _check_trait_facts
  @code:trait_category_unused @actionable @both_modes @parity
  Scenario: section facts name no section in the module
    Given heritability.csv and condition_facts.csv each name several sections absent from the annotation rows
    When the author validates or compiles the module
    Then each table draws one warning saying "unused category"
    And all the rows remain in the artifact

  # source: compiler/src/just_dna_compiler/compiler/trait_fact_checks.py
  # anchor: _check_trait_facts
  @code:period_prevalence_missing_population @actionable @both_modes @parity
  Scenario: a period prevalence without a population
    Given a period_prevalence row in condition_facts.csv with population empty
    When the author validates or compiles the module
    Then one warning counts the affected rows and says "Name the period in population."
    And the figure remains in the artifact

  # source: compiler/src/just_dna_compiler/compiler/trait_fact_checks.py
  # anchor: _check_trait_facts
  @code:condition_source_terms_unknown @actionable @both_modes @parity
  Scenario: an authored condition source with unknown commercial terms
    Given a registry named by condition_facts.csv with commercial_use empty on its annotation licence row
    When the author validates or compiles the module
    Then one warning says "commercial terms are unknown"
    And the source stays in the manifest with its permission undecided

  # source: compiler/src/just_dna_compiler/compiler/ancestry_checks.py
  # anchor: _check_ancestry_panel
  @both_modes @parity
  Scenario: a panel can stand alone without naming a subject for resolution
    Given ancestry_markers.csv with counts and calls for each group in ancestry_groups.csv
    And ancestry_parameters.csv with one fitted number for a method
    When the panel is compiled and reversed
    Then the same list members are known and unknown in population index order
    And the markers have supplied no resolution rows

  # source: compiler/src/just_dna_compiler/compiler/ancestry_checks.py
  # anchor: _check_ancestry_panel
  @both_modes @parity
  Scenario: a second alternate would double count an absence
    Given two markers with different alternate alleles at the same position
    When the panel is validated
    Then the compiler refuses the repeated position

  # source: compiler/src/just_dna_compiler/compiler/ancestry_checks.py
  # anchor: _check_ancestry_panel
  @both_modes @parity
  Scenario: a PCA panel of invented reference people can stand alone
    Given ancestry_loadings.csv and ancestry_people.csv with one value per axis in ancestry_axes.csv
    And every axis has a singular value and every invented person belongs to a group in ancestry_groups.csv
    When the panel is compiled and reversed
    Then both lists retain their members in axis index order
    And the sites supply no subjects for resolution

  # source: compiler/src/just_dna_compiler/compiler/ancestry_checks.py
  # anchor: _check_ancestry_panel
  @both_modes @parity
  Scenario: the two halves of a panel must count the same allele
    Given a marker and a loading at the same position with different alternate alleles
    When the author validates or compiles the panel
    Then the compiler refuses the disagreement
