# Resolution — the injected table, and what the compiler will and will not do with it.
#
# Source of truth: compiler/src/just_dna_compiler/resolution.py,
# compiler/src/just_dna_compiler/compiler/, and docs/COMPILER.md § Resolution + the mishap matrix.
#
# Principle 2: the compiler NEVER fetches. `resolution.csv` is injected, and with nothing injected the
# compiler skips with a warning rather than downloading. Every finding here is about a table that was
# handed over, not about a lookup.

Feature: Resolution from the injected table
  Three operations: fill a 1:1 key, expand a one-to-many key, and verify a pair the author wrote both
  halves of. A locus that cannot host the authored genotype is never expanded onto.

  # source: compiler/src/just_dna_compiler/compiler/resolution_step.py
  # anchor: resolve_variants
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:resolution_not_injected @actionable @both_modes
  Scenario: nothing injected, so nothing is fetched
    Given a spec directory with no resolution.csv and no injected ensembl_cache
    When the module is compiled
    Then a warning fires whose text contains "variants lacking a genomic position are left unresolved"
    And it names `just-dna-enricher` as where the table comes from
    And no network call is made
    # This is Principle 2 as a behaviour rather than a promise. The enricher emits the same code from
    # its own resolver when it has no cache, so one code covers both tiers' version of "nobody asked".

  # source: compiler/src/just_dna_compiler/compiler/resolution_step.py
  # anchor: resolution_disabled
  @code:resolution_disabled @actionable @both_modes
  Scenario: the flag named after Ensembl is the master switch
    Given a complete resolution.csv beside the spec
    When the module is compiled with resolve_with_ensembl=False
    Then a warning fires saying the flag "switches off resolution entirely"
    And it publishes the row count and key count of the table it did not read
    And it says "every variant will compile with no chrom/start and match no VCF"
    And it states that there is no flag for "do not reach the network"
    # A silent success is the worst shape a mistake can take: without this the combination compiles
    # green with `chrom=None` on every weight row. The warning publishes the denominator behind the
    # flag, which is the rule a warning quantifying over a table follows (`@warning-text-is-api`).
    # Renaming the parameter is a 1.0 conversation, because it is part of a published signature.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _off_primary_warning
  @code:resolution_off_primary @actionable @both_modes
  Scenario: a stale alt placement cannot multiply a variant
    Given resolution.csv places one rsID on chromosome 17 and on two alt contigs
    When the module is compiled with several genotypes for that rsID
    Then each genotype has just its chromosome 17 weight
    And one warning counts the two rows "off the GRCh38 primary assembly"
    And it names "resolution.csv" and "enrich --rederive"

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _apply_positional_resolution
  @code:resolution_skipped_cross_build @carried @both_modes
  Scenario: a non-GRCh38 module is not joined against a GRCh38-bound table
    Given a module declaring genome_build "GRCh37" and a positional table
    When the module is compiled
    Then a warning fires saying the fill was skipped and names the tables it did not join
    And it says those rows "keep the coordinates their author typed"
    And the author can do nothing about it until identity is build-agnostic
    # RM15: the identity minting behind these keys is GRCh38-only, so joining a table the compiler
    # cannot re-derive a key for would place rows against loci it has no way to check. Carried because
    # no authored edit reaches it — the fix is RM15, not the module.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:rsid_unresolved @actionable @both_modes
  Scenario: an rsID the table does not name
    Given a variants.csv row keyed by an rsID absent from resolution.csv
    When the module is compiled
    Then a warning fires whose text contains "not found in resolution table, position remains unset"
    And the row compiles with no coordinate

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:rsid_without_resolution_label @actionable @both_modes
  Scenario: a coordinate-authored row with no rsID to label it
    Given a coordinate-authored variants.csv row the table has no rsID for
    When the module is compiled
    Then a warning fires saying the rows "stay coordinate-keyed"
    And it says explicitly "Not an error — a coordinate is a complete identity"
    # An rsID is a label on top of a coordinate, not a component of it (`@rsid-not-per-allele`). The
    # message names the place rather than the key, because `variant_key` for a resolved substitution is
    # a `ga4gh:VA.…` id and the old sentence read "Position ga4gh:VA.…" — calling a content-addressed
    # identity a position, and giving the author nothing to look up.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_expanded_to_multiple_loci @carried @both_modes
  Scenario: one rsID, several loci, one sentence
    Given an rsID the table maps to 3 loci, all of which can host the authored genotype
    When the module is compiled
    Then one warning fires for that rsID, not one per row
    And it distinguishes the union of loci from the number of rows emitted
    And it says what the extra rows ARE, not only that they exist

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _expansion_warning
  Scenario: a paralogous rsID and a pseudoautosomal one are different kinds of many
    Given an rsID mapping to X:359845 and Y:359845
    When the module is compiled
    Then the warning says this is one place spelled on two contigs
    Given an rsID mapping to two genuinely distinct loci
    When the module is compiled
    Then the warning says those are several places
    # Both produce the same row count for opposite reasons, and reporting both with "a consumer can
    # count them" told a SHOX author to count ten findings as twenty. The compiler can tell them apart
    # offline — `chrom`, `start` and the PAR intervals are all it needs (`@par-one-place`).

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _expansion_warning
  Scenario: the union of loci and the sum of rows come apart when the author wrote two genotypes
    Given an rsID at which the author wrote two different genotypes
    And two loci, each hostable by one of them
    When the module is compiled
    Then "maps to N loci" reports the union and "expanded to M rows" reports the sum
    # `_hostable_loci` asks the question per genotype, so two rows at one key can legitimately reach
    # different loci. The old per-row copy said "2 rows" of an artifact that gained four (S33).

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _expansion_warning
  Scenario: the compiler describes an expansion and never prunes it
    Given an rsID whose pseudoautosomal pair both reach the table
    When the module is compiled
    Then both loci are emitted and the finding describes them
    # Which loci reach the table is the ENRICHER's decision
    # (`enrich.select_par_representative`, which keeps the X spelling by default), because that choice
    # has to be recorded in injected data to survive `compile → reverse → compile`. A compiler-side
    # prune would fail Principle 7.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:locus_cannot_host_genotype @actionable @ladder
  Scenario: a locus whose alleles contradict the authored genotype is dropped from the expansion
    Given a one-to-many rsID with genotype "A/G" and a locus spelled C>T
    When the module is compiled in best_effort mode
    Then a warning fires saying the locus is "dropped from the expansion"
    And it says why: rather than "emitted as a row asserting an allele it does not have"
    # The enricher's resolver emits the same code with a shorter sentence, because only the compiler's
    # copy has a round-trip consequence to explain.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:locus_hosting_undecidable @carried @both_modes
  Scenario: whether a locus can host the genotype could not be decided
    Given a one-to-many rsID and a locus whose hosting verdict is unknown
    When the module is compiled
    Then a warning fires saying it "could not be decided here"
    And it names WHICH of the four ways it withheld
    And it ends "The locus is kept."
    # Hosting is three-valued (`@hosting-tri-state`): the row is carried and the reader is told the
    # comparison did not reach a verdict — never that the locus is a different variant, which is what
    # the old message asserted. Carried, because deciding it needs a reference sequence P2 keeps out of
    # the compiler.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_genotype_reads_as_two_events @actionable @both_modes
  Scenario: an rsID row's indel genotype reads as an insertion and as a deletion at one position, and is filled
    Given an rsID-only row whose genotype "C/CT" is hosted by both "C>CT" and "CT>C" at one position
    When the module is compiled
    Then with just one spelling witnessed as "same_event", only that spelling is filled
    And the warning says the two are "opposite events spelled with the same strings"
    And with both placed so, both are filled and one sentence for the rsID says "a second source places both under this rsID"
    And with every verdict there "undecided", both are filled and the sentence says the source "could not decide whether either is the same event"
    And when the fill emits multiple rows, the ordinary expansion has its own finding

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _apply_positional_resolution
  @code:rsid_genotype_reads_as_two_events @actionable @both_modes
  Scenario: the second witness places a positional row at a mirrored indel
    Given a positional row whose allele fits both the CFTR deletion and duplication at 7:117559590
    When the injected table witnesses just the deletion and no other candidate remains
    Then validation and compilation report the table's count "placed by the second source at a mirrored site"
    And the compiled row takes the deletion's coordinate and spelling
    And with neither spelling witnessed or both witnessed the row stays unplaced

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_genotype_reads_as_two_events @actionable @both_modes
  Scenario: an rsID row's indel genotype reads as two events and no spelling was witnessed
    Given an rsID-only row whose genotype "C/CT" is hosted by both "C>CT" and "CT>C" at one position
    And a second source placed neither as "same_event"
    When the module is compiled
    Then both spellings are filled and a warning says the source "placed neither as the same event"
    # RM453: `unplaced` on every spelling is no evidence for either (ClinVar files only some variants, and one
    # under a retired rsID). The fill keeps both spellings when the witness supplies no evidence for either.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_genotype_reads_as_two_events @actionable @both_modes
  Scenario: an authored coordinate claims one spelling of a mirrored site
    Given a mirrored insertion and deletion with no placement verdict
    And a coordinate row claiming the deletion with the rsID row's genotype
    When the module is compiled
    Then the rsID row fills the insertion
    And the warning names the deletion and says the module "authors that coordinate row with the same genotype"

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_genotype_reads_as_two_events @actionable @both_modes
  Scenario: authored coordinates claim every spelling of a mirrored site
    Given a mirrored insertion and deletion
    And coordinate rows claiming both spellings with the rsID row's genotype
    When the module is compiled
    Then the rsID row keeps no position
    And the warning still says the module "authors that coordinate row with the same genotype"
    # Coded by its fix, not by what the row became: the fix is the same, replace or drop the rsID-only row
    # (desk #469, the maintainer).

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _unplaced_mirrored_genotypes
  @code:unplaced_mirrored_genotype @actionable @both_modes
  Scenario: a carrier annotation loses its placement witness
    Given resolution.csv lists A>ATCT and ATCT>A at the same position for rs113993960
    And neither locus has a witness and pharm_variants.csv names A/A and A/ATCT by rsID alone
    When the module is validated and compiled
    Then the warning counts the "unplaced row(s) at mirrored sites" by genotype
    And it warns that "a non-carrier reads as homozygous for the deletion"

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _resolve_from_table
  @code:rsid_no_hosting_locus @actionable @both_modes
  Scenario: every candidate locus contradicts the genotype
    Given an rsID all of whose loci reject the authored genotype
    When the module is compiled
    Then a warning fires saying "position remains unset"
    And the row is left unresolved rather than resolved to a guess
    # The rsID and the genotype cannot both be right, so the row is left for the unresolved gate to
    # treat as the unresolved variant it is.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _ambiguous_findings
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:rsid_ambiguous @actionable @ladder
  Scenario: the table marks an rsID ambiguous and the pick is carried as a pick
    Given an rsID-authored row whose resolution is ambiguous with candidates listed in rsid_alternates
    When the module is compiled in best_effort mode
    Then a warning says the rsID "resolved as AMBIGUOUS" and points to rsid_alternates in the enriched resolution.csv
    And it says the pick "is a pick, not a finding."

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _duplicate_warnings
  @code:rsid_ambiguous_one_variant @actionable @both_modes
  Scenario: two current dbSNP records label the same position-authored SURF1 allele
    Given the authored substitution 9:133352059 A>G
    And an ambiguous resolution locus with one VRS id and candidates rs782482707 and rs2130004034
    When the module is validated or compiled in either mode
    Then one warning says "dbSNP's unmerged duplicate rsID" and "not an identity fact"
    And it names rs782482707 as the label and points to rsid_alternates in the enriched resolution.csv for the other records

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _verify
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:rsid_coordinate_disagrees @actionable @ladder
  Scenario: an authored pair the table contradicts
    Given a variants.csv row carrying both an rsID and a coordinate
    And a resolution table that maps that rsID elsewhere
    When the module is compiled in best_effort mode
    Then a warning fires containing "(reference disagreement"
    And the authored coordinate is kept
    # Three causes, and one window read cannot separate them (`@ref-mismatch-causes`). The enricher's
    # twin of this code adds the dbSNP merge reading, which is the one the compiler cannot check.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _verify
  @code:rsid_coordinate_disagrees @actionable @ladder
  Scenario: the insertion differs from the one the enricher judged
    Given a variants.csv row for rs761191455 at 13:48041104 with ref G and alts GGG
    And a resolution table placing the rsID at 13:48041103 with same_event for 13:48041104:G:GG
    When the module is compiled in strict mode
    Then the refusal says "No recorded verdict applies to this spelling" and names "enrich --rederive"

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: _verify
  # text: compiler/src/just_dna_compiler/resolution_findings.py
  @code:rsid_coordinate_disagrees @actionable @ladder
  Scenario: an rsID authored on the Y spelling of a pseudoautosomal locus the table keeps on X
    Given a variants.csv row authoring rs184115031 at Y:56960499 with ref A
    And a resolution table that keeps it at X:155773979 with ref A, recording authored_event different_event
    When the module is compiled in best_effort mode
    Then a warning fires containing "(reference disagreement"
    And it names the coordinate "is the pseudoautosomal twin of" the X locus and says to author X:155773979
    When the module is compiled in strict mode
    Then the refusal stands
    # One place on two contigs (`@par-one-place`, RM492): the refusal is right, since a GRCh38 analysis set
    # calls the region on X, and the sentence says which spelling to author instead of a merge or a build.

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: placement_disagreements
  @code:rsid_placements_disagree @actionable @ladder
  Scenario: one rsID is placed two ways by two subjects of one resolution.csv
    Given a resolution.csv row keyed by rs761191455 at 13:48041104 G>GG
    And a row keyed by the position 13:48041103:T:TG whose rsID was back-filled as rs761191455
    When the module is compiled in best_effort mode
    Then a warning says the table holds "two placement sets for this one rsID"
    And it names both answers, their releases or "releases not recorded", and the remedy "--rederive"
    And a strict validate and a strict compile both refuse
    # The 0.8 migration probe's instance: an enrich fills only subjects it has no row for, so a table
    # enriched before a snapshot moved and again after it holds both releases' spellings, and a
    # consumer's positional join meets one of them. One key is one answer, so an rsID with several
    # loci, or one multi-ALT locus split into pieces, under ONE key is never this finding. Where the
    # table cannot tell (no row keyed by the rsID itself, or one key repeating a `locus_index`) the
    # check withholds rather than refuses. The rsID's own key holds only the loci its genotype can sit
    # on, so its full answer is those loci plus the `source_loci` its rows record (RM387): a positional
    # row at a sibling locus the source offered is one answer, never this finding.

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _apply_positional_resolution
  @code:positional_identity_contradicted @actionable @both_modes
  Scenario: a positional row whose own coordinate contradicts the table is left alone
    Given a haplotypes.csv row with a start the resolution table disagrees with
    When the module is compiled
    Then a warning fires saying the rows "are left exactly as authored"
    And nothing is filled or overwritten
    # `haplotypes.csv` drafted from CPIC carries a `start` with no `chrom`, so the fill has to complete
    # a half-coordinate — and completing it from a locus whose `start` disagrees would build a
    # coordinate neither side stated. Fill only what the author left empty; a cell the author wrote is
    # never overwritten, which is `enrich`'s inject-only doctrine and what makes the fill idempotent.

  # source: compiler/src/just_dna_compiler/compiler/table_checks.py
  # anchor: _haplotype_reference_gaps
  @code:haplotype_site_without_ref @actionable @both_modes @parity
  Scenario: an omitted site needs a reference base even when it has both coordinates
    Given CYP2C19 haplotypes that list rs12769205 at 10:94775367 and others that omit it
    And two loci in resolution.csv can host the stated alleles
    When the module is validated and compiled
    Then each reports once that "haplotypes that omit each site lack a reference base in the artifact"
    And the warning names the site and counts the distinct haplotypes that omit it
    And the same finding warns under strict

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _check_positional_joinability
  @code:positional_rows_unjoinable @actionable @both_modes
  Scenario: the residue the positional fill could not place
    Given a pharm_variants.csv where 4 of 12 rows are still unplaced after the fill
    When the module is compiled
    Then a warning fires containing "have no chrom+start"
    And it reports counts per table, never a line per row
    And the same line counts the rows for each reason present
    # `have no chrom+start` is substring-matched by a downstream trust badge (S13), so it is a contract
    # rather than prose. The counts are also published structurally in `manifest.compilation`, because
    # anything a consumer can only learn from a warning string is an unversioned interface (RM44).

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _check_positional_joinability
  @tri_state
  Scenario Outline: why a positional row is still unplaced
    Given a positional table after the fill where a row is unplaced because <cause>
    When the module is compiled
    Then the reason sentence says <sentence>
    # The skipped fill is why `fill_applied` is a parameter rather than inferred from placeability:
    # asserting "the compiler looked and would not pick" about a lookup that never happened is a
    # fabricated diagnosis in a document a catalog reads.
    Examples:
      | cause                                     | sentence                                      |
      | nothing in the table names the key        | run enrich first — an enrich run fixes it     |
      | the table names it at several loci        | the compiler leaves them rather than picking  |
      | no candidate hosts the stated allele     | the allele contradicts every candidate locus  |
      | one placement conflicts with a cell      | the authored field, value and placement       |
      | the recorded spelling is undecided       | the spelling was left undecided               |
      | the fill never ran at all                | the coordinates may be right there, untried   |

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _check_positional_joinability
  Scenario: a half coordinate is counted apart, because it is the more deceptive shape
    Given a haplotypes.csv row carrying a start with no chrom
    When the module is compiled
    Then the warning notes it "reads as a position and is not one"

  # source: compiler/src/just_dna_compiler/resolution.py
  # anchor: resolve_positional_rows
  Scenario: there is deliberately no expansion in a positional table
    Given a one-to-many rsID on a pharm_variants.csv row
    When the positional fill runs
    Then the row stays unplaced and is counted
    And it is not multiplied across loci
    # Expanding here would multiply a pharm annotation's `(variant_key, drug, genotype, …)` key across
    # loci the author never named. One usable locus fills; several filter by hosting verdict, and if
    # that leaves one it fills, otherwise nothing does.

  # source: compiler/src/just_dna_compiler/compiler/positional.py
  # anchor: _check_positional_joinability
  @parity
  Scenario: the fill runs on both sides, and before the report
    Given any module with a positional table
    When `validate` runs
    Then the fill runs there too and the report describes the residue rather than the whole table
    # Running the fill on one side only would have the pre-flight name a gap the compile has already
    # closed, and the pre-flight would then be the more OPTIMISTIC of the two commands — the
    # disagreement direction the parity rule exists to prevent.
