Feature: Reading a served rsID without a GRCh38 placement

  # source: enricher/src/just_dna_enricher/identifiers.py
  # anchor: _classify_rsid
  @code:rsid_served_without_placement @actionable
  Scenario: dbSNP serves the requested id with both placement fields empty
    Given the installed history does not list the id as unsupported, or the lane is absent
    When the rsID currency check reads the esummary record
    Then the id stays live and a warning says "current but placed on no GRCh38 contig"
    And it names the other reading "unsupported after the lane's build"
    And it points to "cache pull --only dbsnp_history"
