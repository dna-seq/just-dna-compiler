# The meta-table (meta.csv, 0.8): members expanded into the rows they match, and the two findings the
# expansion can raise.
#
# Source of truth: compiler/src/just_dna_compiler/compiler/meta.py, schema/src/just_dna_format/meta.py,
# docs/COMPILER.md § "The meta-table", docs/SCHEMAS.md § "The meta-table".
#
# Standing contract: expansion reads the authored rows after the symbolic-allele drop and before
# resolution, on both sides, so `validate` and `compile` reach the same sentence and the compile
# de-duplicates it (`@parity-by-check`). Neither finding is a mode ladder.

Feature: The meta-table's members and what they match
  A member is `table[column=value, …]` over variants, diplotypes, pharm_variants or allele_function. The
  compiler expands it so a consumer evaluates no rule, and says so when a member matches nothing.

  # source: compiler/src/just_dna_compiler/compiler/meta.py
  # anchor: build_meta
  @code:meta_selector_matches_nothing @actionable @both_modes @parity
  Scenario: a member that matches no row of its table
    Given a meta.csv row whose member is "variants[variant_key=rs99999999]"
    And a variants.csv carrying no row with that variant_key
    When the module is compiled
    Then a warning fires whose text contains "matches no row of"
    And it states that "A selector that matches nothing is almost always a typo"
    And the manifest's meta_selectors records that member with a match count of zero
    # Never a refusal: the module still compiles, and the meta row's match list is empty.

  # source: compiler/src/just_dna_compiler/compiler/meta.py
  # anchor: build_meta
  @code:meta_member_allele_ambiguous @actionable @both_modes @tri_state
  Scenario: a bare-locus member on a direction row whose locus disagrees on its effect allele
    Given a meta.csv row stating a direction for the member "variants[variant_key=rs3184504]"
    And variants.csv rows of that locus stating two different effect_allele values
    When the module is compiled
    Then a warning fires whose text contains "do not share one effect_allele"
    And it states that "The direction is withheld: "
    And meta.parquet keeps the authored direction and lists "direction" in that row's withheld
    # Three-valued: a locus whose rows share one effect_allele bears that allele (no finding); one
    # whose rows disagree or state none is unknown, so the direction is withheld, never guessed; a
    # tag or gene selector fixes no allele at all and is refused by the model.

  # source: compiler/src/just_dna_compiler/compiler/meta.py
  # anchor: build_meta
  @code:meta_member_drug_disagrees @actionable @both_modes @tri_state
  Scenario: a drug-scoped meta row whose member reaches rows about another drug
    Given a meta.csv row with drug "mercaptopurine" whose member is "diplotypes[gene=TPMT, haplotype_b=*3B]"
    And diplotypes.csv rows that member matches stating drug "azathioprine"
    When the module is compiled
    Then a warning fires whose text contains "A drug-scoped row's facts apply where "
    And it states that "Name the drug in a member whose table carries one"
    # Drugs compare by `spelling.drug_key`, so "Azathioprine" against "azathioprine" is no finding. A
    # one-member allele_function row is checked against the diplotypes it reaches by containment too. A
    # reached row stating no drug, or a meta row stating none, is unknown and adds nothing. Never a
    # refusal and nothing is withheld: the expansion is unchanged, only the pairing is named.

  # source: compiler/src/just_dna_compiler/compiler/allele_checks.py
  # anchor: _term_alleles
  @code:model_term_strand_ambiguous @actionable @both_modes @parity
  Scenario: a complementary allele pair has no training frequency
    Given a locus term with effect allele A and other allele T and no effect-allele frequency
    When the module is compiled
    Then one warning contains "strand-ambiguous term(s) lack" and the number of affected terms

  # source: compiler/src/just_dna_compiler/compiler/scoring.py
  # anchor: _deprecated_floors
  @code:match_rate_floor_deprecated @actionable @both_modes @parity
  Scenario: a Catalog binding still states its count floor
    Given a pgs.csv row with both coverage floors
    When the module is compiled in strict mode
    Then it succeeds and warns that "match_rate_floor is removed at 1.0"

  # source: compiler/src/just_dna_compiler/compiler/allele_checks.py
  # anchor: _term_alleles
  @code:positional_identity_contradicted @actionable @ladder @parity
  Scenario: an authored term ALT contradicts the resolved allele set
    Given a model term whose authored alternate allele occurs at none of its resolved loci
    When the module is validated or compiled
    Then best effort warns and strict refuses the contradicted allele

  # source: compiler/src/just_dna_compiler/compiler/catalog_scores.py
  # anchor: _digest_findings
  @code:scoring_digest_unpinned @actionable @both_modes @parity
  Scenario: A bound model has no pin for its Catalog base
    Given a Catalog binding with no scoring digest
    When the module is compiled
    Then the finding contains "pin this value"

  # source: compiler/src/just_dna_compiler/compiler/catalog_scores.py
  # anchor: _digest_findings
  @code:scoring_digest_mismatch @actionable @ladder @parity
  Scenario: Strict refuses the mismatch
    Given a binding whose pinned digest differs from its materialized terms
    When the module is compiled
    Then best effort warns with "differs from computed" and strict refuses with both fingerprints

  # source: compiler/src/just_dna_compiler/compiler/catalog_scores.py
  # anchor: _check_scores
  @code:catalog_term_overrides @actionable @both_modes @parity
  Scenario: One line counts redundant edits and alterations per model
    Given two authored overrides of one bound model, one identical and one changing a coefficient
    When the module is compiled
    Then the finding contains "authored override(s)"

  # source: compiler/src/just_dna_compiler/compiler/catalog_scores.py
  # anchor: _check_scores
  @code:altered_score_reference_withheld @actionable @both_modes @parity
  Scenario: The effective model differs from the calibrated Catalog score
    Given a published reference for a bound model whose authored override changes a coefficient
    When the module is compiled
    Then the finding contains "published reference(s) withheld"

  # source: compiler/src/just_dna_compiler/compiler/catalog_scores.py
  # anchor: _check_scores
  @code:multiple_counted_alleles_at_site @actionable @both_modes @parity
  Scenario: A bound score counts two alleles at the same site
    Given a bound model whose effective terms count two alleles at one position
    When the module is validated or compiled
    Then the finding counts "site(s) with multiple counted alleles" and the analytic reference is withheld

  # source: compiler/src/just_dna_compiler/compiler/meta.py
  # anchor: build_meta
  @code:meta_count_unreachable @actionable @ladder @parity
  Scenario: two selectors name only one variant
    Given a counted row requiring two distinct variants
    And both members select the same rsID
    When the module is compiled
    Then a warning fires whose text contains "distinct matched variant(s)"
    And strict mode refuses the module
