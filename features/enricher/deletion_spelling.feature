Feature: Spelling a symbolic deletion at its authored anchor

  # source: enricher/src/just_dna_enricher/enrich/orchestration.py
  # anchor: _warn_spellable_deletions
  @code:symbolic_deletion_spellable @actionable @tri_state
  Scenario: A precise CYP2C9 deletion has a sequence spelling
    Given a haplotype naming <DEL:10> at GRCh38 10:94942212
    When enrich reads the anchor and the next ten bases from the local FASTA
    Then one warning says "the reference spells at the stated anchor"
    And it gives AAGAAATGGAA>A and leaves the symbolic allele unchanged
