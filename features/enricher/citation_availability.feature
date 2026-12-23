Feature: What Europe PMC reports about a citation

  # source: enricher/src/just_dna_enricher/lookup.py
  # anchor: _check_availability
  @code:citation_not_open_access @carried @tri_state
  Scenario: Europe PMC supplies an abstract for a paper outside its open-access set
    Given Europe PMC returns isOpenAccess N and an abstract for PMID 31182865
    When an author looks up the citation
    Then the info finding says "Europe PMC does not list this paper as open access but serves the abstract."
