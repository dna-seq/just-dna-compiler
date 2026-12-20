Feature: Reading dbSNP currency from esummary and the history snapshot

  # source: enricher/src/just_dna_enricher/identifiers.py
  # anchor: _classify_rsid
  @code:rsid_served_without_placement @actionable
  Scenario: A placement-less esummary has no readable history snapshot
    Given the requested id has empty chrpos and spdi and history is absent or unreadable
    When the rsID currency check reads the esummary record
    Then the id stays live and the warning says "no readable dbsnp_history lane"
    And it points to "cache pull --only dbsnp_history"

  # source: enricher/src/just_dna_enricher/identifiers.py
  # anchor: _classify_rsid
  @code:rsid_served_without_placement @actionable
  Scenario: The installed release does not list a placement-less id as unsupported
    Given the requested id has empty chrpos and spdi
    When the rsID currency check reads the installed history release
    Then the id stays live and the warning names the release
    And it says "current but placed on no GRCh38 contig" or "unsupported after that release"

  # source: enricher/src/just_dna_enricher/identifiers.py
  # anchor: _status_from_lane
  @code:rsid_currency_disagrees @carried
  Scenario: Live dbSNP places an id its historical release lists as unsupported
    Given the installed snapshot lists the requested id as unsupported
    When eutils serves the id with a placement
    Then the id is live and the warning says "The live answer takes precedence"
    And it explains "An offline run that has no recorded live answer has only the historical one"
