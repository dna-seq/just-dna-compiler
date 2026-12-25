# Agent notes — the long-form gotcha book

Every entry here was a real defect, a real probe, or a repair that was considered and refused. The
operative one-line rule for each lives in `CLAUDE.md`; this file carries the reasoning — what broke,
what was measured, and why the obvious fix is wrong.

**Each entry opens with a `@tag`, and that tag is the key `CLAUDE.md` cites**, so the round trip is:

```bash
grep -A25 '^- .@start-1based' docs/AGENT_NOTES.md   # the entry; 4–60 lines, -A60 for big ones
grep -n  '^- .@' docs/AGENT_NOTES.md            # every tag in order, with its headline
```

Tags are stable: rename one only by renaming its `CLAUDE.md` citation in the same commit. No test
enforces it, so the invariant to keep green by hand is that the two tag sets match exactly.

Two conventions, both inherited from `CLAUDE.md`:

- **Why a bug existed, or what a repair rejected, goes here or in
  [ROADMAP_HISTORY.md](ROADMAP_HISTORY.md) — never in an authoring skill** (`just-module-creator`'s),
  which is operative rules only.
- **New long-form material is appended to the section it belongs in, and gets a one-line headline in
  `CLAUDE.md`.** Do not grow `CLAUDE.md` with the narrative again — it is loaded into every session
  and has a size ceiling.

Related references: [SCHEMAS.md](SCHEMAS.md) (the schema tier), [COMPILER.md](COMPILER.md) (the
transform + the validation-ceiling table), [ENRICHER.md](ENRICHER.md) (the network tier),
[FAQ.md](FAQ.md) (settled questions by question), [RM_TOC.md](RM_TOC.md) (every `RMn`).

## Contents — what each section holds, and what to grep for

| Section | Holds | Grep for |
| --- | --- | --- |
| [Identity](#identity-variant_key-vrs-ids-and-what-a-digest-is-a-function-of) | `variant_key` precedence, `vrs_id` per ALT, coverage counting, the three VRS verdicts, refget | `derive_variant_key`, `vrs_id`, `refget` |
| [Coordinates and the genome build](#coordinates-and-the-genome-build) | 1-based `start`, restamping, `genome_build` injection, ref-mismatch and old-assembly diagnosis | `genome_build`, `restamp_for_build`, `RM48` |
| [Alleles](#alleles-grammar-spelling-hosting) | non-nucleotide spelling, symbolic alleles (RM5), three-valued hosting (RM31), rsID status | `hosting_verdict`, `parsimony_reduce`, `RM5` |
| [Resolution and the round trip](#resolution-and-the-round-trip) | reversibility, `authored_ident`, expansion, sidecar authority, RM43, S20 | `authored_ident`, `resolution.csv`, `RM43` |
| [Checks](#checks-where-they-run-and-what-severity-means) | validate/compile parity, when to re-run behind resolution, severity rules, warning-as-API | `validate_spec`, `UNJOINABLE_PHRASE`, `mode ladder` |
| [PAR and ploidy](#par-loci-and-contig-ploidy) | PAR1/PAR2 geometry, X-spelling selection (RM32), gnomAD's Y-PAR gap | `par_partner`, `PAR_GRCh38`, `not_covered` |
| [Binning and citations](#binning-bounds-citations-and-literature) | bin grounding (S19/RM47), dense-measure boundaries, PMID/PMCID, quote attestation | `MeasureBinRow`, `PMCID`, `quote_source` |
| [Licensing](#licensing-sources-and-the-compile-gate) | sidecar names/places (RM51), `record_source_terms`, RM33, the compile gate, per-article terms | `sources.csv`, `licensing.`, `declared_use` |
| [PGx sources](#pgx-sources-clinpgx-cpic-pharmvar) | the ClinPGx key, CPIC traps, PharmVar assemblies and credentials | `annotation_id`, `PHARMVAR`, `cpic.` |
| [Drafting](#drafting-and-the-authoring-surfaces) | append-not-mutate, placeholders, vocabularies, hints, RM73 closure + draft digests | `draft.`, `TEMPLATE_PLACEHOLDER`, `closure` |
| [Schema evolution](#schema-evolution-columns-signatures-materialization) | optional-column legality, the three touch points, derived-not-stored, RM80, RM37 | `content_signature`, `COMPILER_MANAGED` |
| [Snapshots and clients](#snapshots-caches-and-network-clients) | rate limits, `locations`, `ensure_*`, probe-table performance, retry knobs, merge-pass suppression | `locations.`, `ensure_`, `probe_table` |
| [Dogfooding](#dogfooding-adversarial-probing-and-how-a-finding-gets-filed) | how a probe is chosen, the adversarial role, fix-vs-surface | `dogfood`, `adversarial` |
| [Testing traps](#testing-traps) | credentials, `.env` leakage across the suite | `api_key`, `load_env` |


## Identity: `variant_key`, VRS ids, and what a digest is a function of

- `@vkey-precedence` — **`variant_key` is the rsid FIRST, and the VRS allele id only for a coordinate-authored substitution
  (0.5) — read the precedence, not this headline.** An earlier wording led with the VRS half and a
  consumer read it as the rule, then filed "`variant_key` = rsid" as 0.4-era drift on four modules where
  it is exactly right.
  `derive_variant_key(rsid, chrom, start, ref, alts=None)` returns, in order: the **rsid**; else the
  **`ga4gh:VA.…`** id when the row is a single-base substitution with a coordinate; else
  `chrom:start:ref:alts` (alts sorted/normalized) or bare `chrom:start:ref`. Indels, MNVs,
  multi-allelic cells and off-assembly contigs deliberately fall through to the coordinate key — a VRS
  id is defined over the *justified* allele, and justifying an indel needs the reference sequence.
  Pass `alts` **only when minting a variant identity** (`VariantRow._freeze`, the one-to-many expansion
  re-key sites). Position-level **matching** — studies, `_verify`, the reverse pos→rsid lookup,
  haplotype dedup — deliberately calls it **without** `alts`, so it never mints a VA (a study matches a
  variant at `chrom:start:ref` regardless of allele). Mixing these up would orphan every study *and*
  reintroduce the same-locus allele collision.

- `@vrsid-per-alt` — **`ResolutionRow.vrs_id` is ONE ID PER ALT, positionally aligned with `alts` — and the rule it used to
  follow was borrowed from the wrong function.** The mint pass abstained on any comma-joined cell,
  quoting `derive_variant_key`'s reason ("a VA names exactly one allele; picking one would be a data
  error wearing an identifier"). True *there* — `variant_key` is one column naming one thing, so a plural
  cell falls through to the coordinate key — and false for `vrs_id`, which the schema keeps **outside**
  `RESOLUTION_FACT_FIELDS`, which no identity rests on, and where nothing is picked because every ALT is
  named. `frequencies._alleles_from_resolution` had reasoned it out correctly all along, so the tier was
  answering the same question two opposite ways. It cost 909 of 1,613 rows their id on a real module
  whose 2,110 alleles were all offline-mintable substitutions. Four things not to redo:
  - **A parallel array, never one row per allele.** `resolve_from_table` groups by `variant_key` and
    reads `len(loci)` as a *locus* count, so per-allele rows would enter the one-to-many expansion path,
    and `locus_index` would carry two kinds of "many" (P5). A single-alt row still spells a bare id.
  - **An empty member is a hole, and holes are kept.** A site can carry a substitution and an indel;
    dropping the whole row's ids over the one that will not mint offline is the same abstention again.
  - **Desync is guarded twice, because a parallel array has a failure mode a scalar does not.** The model
    refuses a wrong-*length* pair at load; `_verify_vrs_ids` recomputes member by member, so a
    right-length pair in the wrong *order* is a mismatch (error in both modes).
  - **It moves nothing.** `vrs_id` is outside every signature and `reverse_module` never re-emits it —
    verified byte-identical `artifact.digest`/`content_signature`/`resolution_signature` on five modules.

- `@vrs-coverage` — **A pass that only checks what is PRESENT must also count what is ABSENT — `_vrs_coverage`,
  `MintResult.coverage_warnings`.** `_verify_vrs_ids` verifies stored ids, so "a row with no `vrs_id` is
  skipped entirely" and a table where nothing was minted verified flawlessly. Fine for a decorative
  cross-reference, wrong for an identity a consumer may key on: coverage of an unstated fraction is not
  something anything can key on, and *unstated* is the defect. Both tiers report it, the counts land in
  `manifest.compilation.vrs_alleles`/`vrs_alleles_identified` (two counts, not a ratio or a bool — same
  reason `fully_resolved` sits beside `resolution_mode`; "complete" is derived), the denominator is
  **alleles not rows**, and gaps group by **reason class** — grouping on `_recompute_vrs_id`'s per-row
  prose produced forty lines each naming a different indel. It **warns in both modes**: an indel offline
  or a build with no refget table is fixable by no authored edit, and `strict` means "reproducible
  artifact", an unrelated axis. Generalize it: when you add a check that inspects recorded values, ask
  what it says about the records that carry none.

- `@va-omits-ref` — **A VA does not encode `ref`.** VRS names the place and the alt; the reference base is determined by
  the accession + interval, so it is not a digest component. Two consequences, both guarded, both of
  which must stay: the compiler has an **"inconsistent reference allele"** error (two rows sharing a key
  while disagreeing on `ref` — internal contradiction, catchable offline), and the enricher has
  `sequences.verify_reference_alleles` (authored `ref` vs the real bases — needs the sequence, so
  online only). A *single-base* wrong ref still mints the correct id, so **only** the enricher check can
  find it; a *multi-base* wrong ref mints a different allele entirely.

- `@vrs-three-outcomes` — **The compiler's VRS check has THREE outcomes, and NONE of them is a mode ladder.** *verified*
  (silent), *mismatch* (recomputed and different — **error in both modes**, since a substitution's id
  is deterministic here so a difference can only be corruption), and *unverifiable* (**could not be
  recomputed at all**), whose severity comes from **whose limit it is** rather than from the mode:
  - **the tier's limit → warning in both modes.** Indel/MNV, off-assembly contig, non-GRCh38 build.
    This escalated under `strict` for one cycle and the consequence was that the enricher's own online
    indel minting produced modules its own compiler refused — `pathogenic_clinvar` (185 alleles) and
    `shox_par1` (2) stopped compiling in the mode their READMEs print, and the skill's step 6 tells
    every author to run it. `strict` means *reproducible artifact*, and an injected indel VA
    reproduces perfectly; only the **verification** is out of reach, which is a different claim.
    Same rule as `_vrs_coverage_warnings` and `not_covered`: **a finding no authored edit could clear
    is not a `strict` matter** (P5 — orthogonal axes stay orthogonal). The old error's own remedies
    gave it away: *lower your guarantee*, or *delete a correct identity*.
  - **the row's contradiction → error in both modes.** An id recorded against no coordinate or no ALT:
    the row asserts an identity while withholding what that identity is a digest of, so nothing
    anywhere could check it. Same class as *inconsistent reference allele*, catchable offline. **A
    stored id against a SYMBOLIC allele joined this class in 0.6 (R2-5), and the order it was settled
    in is the reusable part.** It sat in the tier bucket, failing that bucket's own test — deleting the
    cell clears it, so it is not a finding no authored edit could clear — and it was not simply
    escalated, because the escalation only follows if a present id can *only* be a VA for a different
    allele, which nothing had established: `vrs_id` was checked for well-formedness alone
    (`ga4gh:<TYPE>.<digest>`, five types) while its description said *allele id*. So the **grammar went
    first**: `vrs.validate_vrs_allele_id` makes both `vrs_id` columns `ga4gh:VA.`-only (no
    instantiation — 844 corpus ids, all VA; and a `SL` already failed downstream as a *mismatch*, so
    nothing passing began to fail), and only then does the severity change rest on a stated rule
    instead of preceding one. Generalize both halves: **a format check is not a column rule** — "is
    this well-formed" and "may this column hold it" are different questions, and only the first should
    be generous — and when a severity change depends on a premise, state the premise in the schema
    before changing the severity.

    **The asymmetry that must not be flattened:** an **absent** id on the same symbolic row stays a
    coverage *warning* in both modes, because no tier can mint one and refusing would make every
    structural module uncompilable. *Absence is a limit; a claim is a claim.* Pinned by a test.
  - **`*` (RM59) is a THIRD gap class, not the indel one** (R2-6). `_vrs_gap_reason` and
    `_recompute_vrs_id` both test `is_unobservable_allele`, above the substitution fall-through, or the
    marker is reported as *"an indel or MNV … re-run it online"* — a remedy that can never apply. Filed
    as having no instantiation and upgraded when `*` turned out to **pass**
    `LiteralSequenceExpression`'s `^[A-Z*\-]*$`, so before the enricher guard it would have been handed
    a content-addressed id for a state that is not a sequence. Note what could *not* have caught it:
    **severity**, since the indel branch is also tier-blame — only the reason differs, which is why the
    test asserts the reason.

  An indel is **never** a "mismatch": this tier cannot recompute one, so it can only report that it did
  not check, and saying otherwise would claim a verdict never reached. Multi-allelic is not
  unverifiable either — `vrs_id` is one id per ALT and each is checked alone. Full matrix in
  [COMPILER.md](COMPILER.md). Two mechanics that came with it: `_verify_vrs_ids` takes **no mode
  argument** (there is nothing left for it to switch on), and because it runs in both `validate_spec`
  and `compile_module`, its warnings are **de-duplicated on the message** the way ploidy's already
  were — otherwise 185 alleles print 370 lines.

- `@ga4gh-vrs-core-dep` — **`ga4gh.vrs` is a CORE enricher dependency, not `[dev]`.** Substitution minting is stdlib in the
  format tier; indel normalization goes over the **seqrepo REST** proxy (14 pure-Python packages — the
  plan's `[extras]`/`pysam`/multi-GB-seqrepo assumption was wrong). `--offline` is the only thing that
  degrades minting to substitutions-only. Never add `ga4gh.vrs` to format or compiler: the compiler's
  verify pass is stdlib on purpose.

- `@refget-raises` — **`refget_accession` RAISES for a non-GRCh38 build** (it must — a caller asking for GRCh37 should
  hear "not built", not get a GRCh38 answer). Every call site therefore has to catch
  `UnsupportedBuildError`; one that didn't used to abort a whole compile over a single row.
  **`refget_supports_build` is the yes/no form and the two now read ONE predicate** — they disagreed on
  `None`/`""` (the guard said `True`, the lookup raised) while the guard's docstring claimed to answer
  *"the question `refget_accession` raises on"*, so the guard a caller reaches for **to avoid** the
  exception was the one input that handed it over (R2-10). The reasoning that produced it is the part
  to avoid repeating: *"an unset build is the format's default"* imports a **spec-layer** fact into the
  **identity** layer. `ModuleSpecConfig.genome_build` defaults to GRCh38 and so does each signature,
  but an explicitly passed `None` is not an omitted argument — it is a caller who has not threaded the
  row's build through, which is what `test_build_call_sites.py` walks the AST to prevent. Every other
  build gate in `vrs` already read it that way.

- `@provenance-beside-a-claim-is-outside-content-identity` — **A cell that says why/who/when about a row is
  outside `content_signature`; the cells that say WHAT stay in — and the mechanism is a marker the hash
  reads, never `exclude=True` on an authored field** (S87, RM180, 2026-09-03).
  A consumer building against the uncut 0.7 found that rewording an overlay `reason` minted a new content
  identity for byte-identical data — four signatures for one correction, across a reword and a
  `decided_by`/`decided_at` change. Reproduced on `hboc_palb2`. The maintainer drew the line at the value
  cells, on S25's precedent (a README caveat is outside both identity halves) and the fact-signature
  family's (`fetched_at`/`status` are outside every derived table's hash). The counter-precedent is
  stated, not repaired: `curator`/`method` on `variants.csv` are inside, folded from `defaults:` as
  content (RM37), and moving them re-keys every published module.
  **The rejected repair is the consumer's own candidate, and the suite is what rejected it.**
  `exclude=True` — the `stamped_identity_field` idiom — collapsed the signatures as expected, passed
  1,054 schema and overlay tests, and survived `reverse` (whose column list is `authored_field_names`,
  which filters on `COMPILER_MANAGED` only). The full suite failed one enricher test, because its overlay
  writer serializes rows through `model_dump()` and an excluded `reason` came out blank — which
  `OverrideRow` refuses by design. `draft._authored_dump` does the same, by the same `model_dump()` call, read from the code: every drafted
  overlay row would have failed its own compile on a blank the tool wrote. A stamped column can be
  excluded because nothing authors it and no writer reads it back; an **authored** column cannot,
  because `model_dump()` is the writers' contract. So the fact lives on the field as
  `OUTSIDE_CONTENT_IDENTITY`, `content_identity_exclusions(model)` walks it, and
  `integrity.content_signature` is the one reader — `model_dump()` stays complete. A test asserts the
  marked set over `_ALL_MODELS` equals exactly the three, so a fourth cannot leave the signature
  silently. Run the **whole** suite against a candidate, not the tests nearest the change: the failure
  that decided the mechanism was three packages away from the field.
  **The window was the release.** The three fields are `since("0.7.0")` and no published module carries
  an overlay, so excluding them moved nothing; after the cut it would have moved every overlay module's
  signature, the one move `base.py` says a content-dedup key may not make. A before-the-cut report is the
  cheapest kind, and "defer to ROADMAP" would have been a decision to keep them in. Not repaired:
  dedup-then-read can now find two modules with one signature and differing overlay prose (the README
  shape), and a byte digest moving beside intact signatures says *something* changed, not what — RM181.

- `@anything-keyed-is-normalized` — **Every key and stamped identity is built through `just_dna_format.keys`, from
  normalized types only, never from a cell as spelled (RM543, D5, D6, D9).** The class fired at least eight times and
  was fixed one site at a time: RM214, RM215 (allele case in `content_signature`), RM270, RM273, RM363 (a gene's case
  in a cross-table check), RM375, RM454, and RM543 itself, where `meta.csv`'s `members_key` kept `genotype=G/A` and
  `A/G`, `rsid=RS123` and `rs123`, `weight=0.50` and `0.5` as different keys, so the duplicate refusal let both rows
  through and a member spelled other than the stored cell matched nothing. The overlay had the same defect against a
  sidecar that keeps the source's spelling (`subject=apoe` never met a stored `APOE`, so a `suppress` removed nothing
  and an `insert` appended a row per lap), and `merge_key` merged on the raw gene while the same pass's fetch skip
  used `gene_key`, so the merge and the skip disagreed about one column.
  **The mechanism.** `keys.cell_key(model, column, value)` picks the column's rule from the model's own declarations
  (a closed vocabulary's member, a compared kind, an rsID or `variant_key`, an allele cell and `genotype` on every
  table, an ontology CURIE, the field's scalar type, else free text with case and whitespace folded). Its results
  are `NewType`s (`KeyText`, `KeyAllele`, …) that only `keys.py` constructs (an AST walk holds it), and `key_of`,
  `row_key` and `merge_key` accept only those, so a raw `str` reaching a key is a static type error. CI's lint job
  runs `.github/scripts/key_type_gate.py` (mypy over the three packages) and fails on any error naming a key type,
  before the tests. The second guard, `schema/tests/test_keys.py`, walks every model's `_KEY_FIELDS` and
  `_KEY_FALLBACK_FIELDS` and feeds each column two spellings of one value: a new keyed column with no rule fails it.
  **What is not folded, and why.** The authored cell is never rewritten (P7: `reverse` writes back what the author
  wrote, with the key stamped or computed beside it). `content_signature` uses `keys.IDENTITY_SPELLINGS` on
  the dump. Lower-case drugs kept all 22 reference signatures unchanged when RM543 landed. DOIs and ontology
  CURIEs now take their key spellings even where that moves a published signature, a declared corrected derivation
  (RM545). A gene is left as spelled because HGNC symbols are mixed case
  (`C9orf72`), so any fold moves a correctly spelled module (RM545). `meta.parquet`'s `members_key` did move. A
  table older than 0.8 keeps its duplicate refusal on stored cells (P3), and a spelling-only duplicate there warns,
  `duplicate_row_by_spelling`, until 1.0 refuses it under `strict` (D9). **The rejected repair** is the one every
  earlier fix took: normalize at the site that was caught. Eight sites later the class was still open, because the
  next site was written with a raw cell. A type is the only rule nobody has to remember.

## Coordinates and the genome build

- `@start-1based` — **Every `start` in this codebase is the 1-based VCF position — do NOT convert.** The pipeline stores
  Ensembl's position (`rs1135071` → 5226799 everywhere), CPIC `sequence_location.position` and PharmVar
  `NC_……:g.` use the same convention, and `derive_vrs_allele_id` does the interbase conversion itself,
  once. The instinctive `-1` introduces an off-by-one. **This bullet used to open "Despite the `start`
  docstring saying 0-based" — that docstring was the bug, and it was fixed on 2026-08-06 only after it
  had cost someone 3,038 rows.** `describe`/`requirements`/`reference` print those descriptions, so they
  are the authoring contract, not internal commentary; an external author followed them, shifted four
  whole modules by one base, and every offline gate passed (`--strict` included, VRS ids minted *and*
  reported verified — a content-addressed id is a correct digest of the wrong input). Two durable
  lessons. **A known-but-unrated inconsistency in a printed contract is a live defect, not tidiness** —
  it sat in the ROADMAP as a low-severity blocker for the `end` column precisely because nobody had
  watched it produce a wrong module. And **Class-2 validate-by-redundancy assumes independence**: those
  modules shipped their own hand-built `resolution.csv`, so `resolution._verify` compared the author's
  convention against itself and agreed. `schema/tests/test_coordinate_convention.py` now pins the prose
  to what the minting code does with the number. Two more CPIC traps: `variantallele` carries values `HaplotypeRow.allele`
  rejects, in **two different kinds** that must not be conflated — **IUPAC ambiguity codes** (`R`), a
  statement that either base fits, never a `HaplotypeRow.allele` and since 0.14 a row of
  `haplotype_open_positions.csv` (RM669), and **deletion/repeat notations** (`DELTCT`,
  `AAAGGGGCG(2)`, 23 in CYP2D6), a grammar gap (RM5) a release could widen; `cpic.unusable_allele_reason`
  names which, and calling the second an ambiguity code was a false claim that survived until a real
  CYP2D6 draft. And activity scores are **inequality strings** (`"≥3.0"`), not numbers, so they don't drop
  into `MeasureBinRow`'s numeric bounds.

- `@restamp-for-build` — **A row is stamped before the module is known — so anything build-dependent must be re-derived by
  the compiler.** `VariantRow._freeze_identity` runs at construction, where `module_spec.yaml` is not
  in scope, so it always took `derive_variant_key`'s GRCh38 default. A `genome_build: GRCh37` module
  therefore minted GRCh38 VRS ids, silently, for years of the design — the `build` parameter and its
  fall-through-rather-than-lie guard both existed and were simply never reached.
  `compiler.restamp_for_build` fixes it after load, at **both** load sites (`validate_spec` and
  `compile_module` each read their own copy; fixing one leaves the artifact wrong). When adding
  anything else that depends on the spec, check whether the model can possibly know it.

- `@build-in-manifest-only` — **`genome_build` is in `manifest.json` and NO parquet column — so anything rebuilding a spec must
  read it, and three things didn't.** The bug above was fixed on the forward path and then re-entered
  twice more, because a corpus where **every** reference example is GRCh38 cannot tell "reads the
  module's build" from "writes `GRCh38`". `reverse_module` hardcoded the constant into both the rebuilt
  `module_spec.yaml` and `resolution.csv`'s own column, so `compile → reverse → compile` on a GRCh37
  module minted `ga4gh:VA.…` ids for GRCh37 coordinates — P7 broken *and* a false content-addressed
  claim, since a VA names a base on a sequence the module never referenced. (`resolve_from_table`
  **filters** on that column too, so the mislabelled table was also unjoinable.) And `enrich()` took
  `genome_build="GRCh38"` that **no caller ever passed**, making every `== "GRCh38"` gate inside it
  dead code: a GRCh37 module was resolved against GRCh38 and the answer written under its own build.
  The **frequency pass** was the fourth site: it fed every resolved row to gnomAD regardless of build and
  re-keyed it with `derive_variant_key` *without* passing one. gnomAD's id is `chrom-pos-ref-alt` and
  carries no assembly, so a GRCh37 coordinate is a well-formed request returning **a different variant's**
  counts, written under this module's key — with a GRCh38 VA minted on the way. Fixes:
  `compiler._genome_build_from_artifact` (manifest → explicit arg → default), `enrich.spec_genome_build`,
  and `gnomad.FREQUENCY_GENOME_BUILD` (a named constant precisely because it was the third
  build-confusion in one round). Three rules from it: **a parameter nothing passes is not a guard, so
  grep for the caller**; **any code calling `derive_variant_key`/`derive_vrs_allele_id` on a row must
  pass that row's `build`**, since the default silently mints GRCh38; and **`reference_examples/grch37_build/`
  must stay** or the corpus goes uniform again — `test_reference_examples_roundtrip.py` asserts more than
  one build is represented for exactly that reason. `test_build_call_sites.py` walks the AST and fails on
  a call that hands over an allele without a build, so a *sixth* site cannot arrive silently.

- `@build-injected` — **The build is INJECTED into a row, never authored on one — `AuthoredModel._genome_build` (RM36).** A
  model built from a CSV dict has no `module_spec.yaml` in scope, and a *property* (unlike
  `VariantRow.variant_key`) has no stored field for `restamp_for_build` to correct afterwards — which is
  why `HeteroplasmyRow.variant_key` minted a GRCh38 VA on a GRCh37 module. `load_csv_rows` tells every
  row it builds; the attribute is **private**, so it is not a column, reaches no CSV or parquet, moves no
  digest, and `extra="forbid"` still rejects an author who writes one. Two shapes that were **rejected**,
  so don't re-propose them: per-row declaration (overkill — the build is module-wide) and **per-CSV, as a
  "service row"** — two files could disagree about one fact, a data table would carry a non-data row (P5),
  a copied row would drop it, and it would still not reach the model, since a loader parsing it already
  knows the build from the yaml. The rule generalizes: **anything module-wide that a row needs is told to
  the row at load, not stated on the row.**

- `@sig-not-build-independent` — **`content_signature` is reference-independent, NOT build-independent — the docstring said the wrong
  one.** True of the reference used to *resolve*; false of the *declared assembly*, which for a
  coordinate-authored module is the frame the numbers are in. Two modules with byte-identical CSVs and
  different builds describe loci 228 bp apart, and the content-dedup key hashed them equal — reachable by
  "lifting over" a panel through the yaml alone. `genome_build` now feeds the hash **only when
  non-default**, which is the existing omit-the-default normalization, not an exception: every GRCh38
  module keeps its signature byte for byte, so a 0.4 module still links to its own 0.5 recompile.

- `@ref-mismatch-causes` — **A "ref mismatch" has three causes, and the coordinate one is the common one.** `verify_reference_alleles`
  reads **one window** spanning a base either side of the claimed span (not three reads — the rows needing
  the diagnosis arrive in thousands) and reports a shifted `start` when exactly one neighbour carries the
  authored `ref`. Both neighbours matching is ambiguous, so it withholds — tri-state, as everywhere else.
  Don't "improve" it by inferring the direction from the module's dominant shift: that is a per-row claim
  built from an aggregate. A shifted row sets `distorts_the_allele_id` **whatever the claimed length**,
  because the id is minted at the authored position; the old length-only test plus its reassurance ("the
  minted allele id is still the true allele at this position") was true of the recorded position and
  worthless when the position is the defect. Sensitivity is structurally partial (~3 rows in 4 — a
  neighbour that happens to equal `ref` hides it), and both docs say so rather than implying a clean bill.
  Findings are grouped by **reason** via `summarize_ref_mismatches`; 56 lines became 2 on a 69-variant
  module.

- `@old-assembly-vs-shift` — **The ±1 shift reading is CONFIDENT AND WRONG on an old-assembly coordinate — RM48 is what orders the
  two (0.6).** Real instance, not hypothetical: take `reference_examples/grch37_build/`'s own two HFE
  rows (`6:26093141 G>A`, `6:26091179 C>G`) and declare `genome_build: GRCh38` — the RM48 scenario
  exactly — and `_read_with_neighbours` reports "coordinate shifted 1 base to the right" for **both**,
  because a neighbouring base equal to the authored `ref` is a one-in-four event and the true variants
  are 228 and 411 bases away. The old-assembly pass reads the same coordinate on GRCh37, finds the
  authored ref *and* a dbSNP record starting there, and names `rs1800562`/`rs1799945`. Four things to
  keep straight. **Two explanations printed side by side with nothing to order them is the defect**, so
  `summarize_build_diagnoses` says which supersedes — and only the two strong tiers do
  (`dbsnp_corroborated`, `multi_base_match`); a **single-base** GRCh37 match rests on exactly the same
  one-in-four coincidence as the shift reading, so ordering those two would invent a verdict. VCF 4.4
  §1.6.1.4 gives a second competing explanation for any single-base disagreement — an ambiguous
  reference base must be reduced to the first alphabetically, so an authored `A` may be a lossily
  reduced `R` — and the message carries it. **The roadmap's stated blocker was checked and is false**:
  `grch37.rest.ensembl.org` is permanent, unauthenticated and same-shaped, so there is no chain file, no
  provisioned asset and no new licence; `PRIMARY_CONTIG_LENGTHS`/`CONTIGS_ONLY_IN` are 25 numbers and
  ~200 names per build, committed beside `PAR_GRCh38` and re-derived by a network-gated test. **No
  GRCh37 refget accession was added** — a length answers "could this exist", an accession is what an
  identity is a function of, and the second is RM15. And **recovery reports, never fills**: filling the
  rs-number would make resolution verify a value against the service that produced it, and `rsid` is
  `identity_bearing`, the sharpest refusal in `lookup._REFUSAL_BY_COLUMN`.

## Alleles: grammar, spelling, hosting

- `@non-nucleotide-spelling` — **A non-nucleotide allele in `ref`/`alts` is a SPELLING defect, and the tempting repair is illegal
  three ways.** `hosting_verdict("C/T", "T", "Y")` is `False` and rightly so — a substitution locus has
  no shared flank, which is what keeps the strand-flip check sharp — but the message then blamed the
  *genotype* ("the row contradicts itself" / "the source's allele list is incomplete"), both false when
  the locus is the thing misspelled. Fixed as a **diagnosis**: `alleles.non_nucleotide_reason` /
  `non_nucleotide_alleles` classify it, both "cannot host" sites name which, and
  `cpic.unusable_allele_reason` delegates to the same function rather than keeping its copy. Do **not**
  "fix" it by adding a nucleotide grammar to `alts`: **no `ref`/`alt`/`alts` column has one** (eleven
  columns, six models), so a grammar rejects `N` too; a module with `alts="Y"` compiles today under
  `best_effort`, so refusing it breaks **P3**; and the only non-ACGT allele in real variant records is
  `N`, already filtered by `clinvar_build` at the snapshot boundary. And do not "expand"
  `Y`→`C,T`: probed across **4,439,382** ClinVar rows and all sixteen modules, `R/Y/S/W/K/M/B/D/H/V`
  appear in REF or ALT **zero** times — the compressed-ALT-set reading that argument rests on has no
  instantiation. Full probe in ROADMAP's 0.6 idea-book. Keep the reasons' **consequences** separate
  (an uncertainty is permanent, a grammar gap is a release away, a symbolic allele is held and simply
  not comparable); appending one to every branch is the CPIC conflation, reintroduced once already
  inside its own fix. **`validate_allele` has TWO users, not one** — `HaplotypeRow.allele` and
  `VariantRow.effect_allele`. This bullet and `alleles.py`'s docstring both said "exactly one,
  `HaplotypeRow.allele`" from 0.5 until RM5, and the count is precisely what someone sizing a grammar
  change reads; the shared diploid grammar `AuthoredModel._validate_genotype` is a third site again
  (`VariantRow` required, `PharmVariantRow` optional). `docs/ROADMAP.md` and `docs/CHANGELOG.md` still
  carry the old claim in their historical entries — leave those, they record what was believed then.

- `@symbolic-alleles` — **A symbolic/structural allele is HELD by the grammar since 0.6, and its length rides in the token
  (RM5).** `<DEL:1500>`, `<CNV:TR:30>` — VCF 4.4's closed five (`DEL/INS/DUP/INV/CNV`) at the first
  level, open subtypes below it. Five things not to redo:
  - **The length is in the token because SVLEN is `Number=A` — one value per ALT.** A scalar authored
    column cannot describe `alts=<DEL:5>,<DUP:9>`, a parallel-array column is the desync shape
    `vrs_id` needed two guards for, and `genotype`/`effect_allele`/`HaplotypeRow.allele` have no
    row-level home for it at all. An authored column is also *full cost* under the 0.6 charter
    amendment, on every table that can carry an allele.
  - **The schema accepts a lengthless `<DEL>`; the compiler refuses it.** Forced, not chosen: a
    model-level rejection is a load error, fatal in **both** modes, and the decided behaviour is
    warn-and-drop under `best_effort`. Don't "tighten" it back into the models.
  - **This is the first check that DISCARDS an authored row, so the warning says DROPPED.** It does not
    break P7 (the fixed point is claimed under `strict`, which refuses here), but `reverse` cannot
    re-emit what never reached the parquet. Droppable only where a row *is* a rule (`variants.csv`,
    `pharm_variants.csv`); on `haplotypes.csv`/`heteroplasmy.csv` it is fatal in both modes, because
    dropping a defining variant or a bin makes a quietly **different** module, not a smaller one.
  - **`hosting_verdict` returns `None` for a symbolic allele — never `False`** — and the guard sits
    directly under the raw-string match, because everything below it is arithmetic over characters a
    symbolic token does not have. Two differing *stated* lengths are still undecided: symbolic notation
    exists for imprecision, so a summary length is not an event size.
  - **Rejected and staying rejected:** VCF's `##ALT=<ID=…>` declaration mechanism and arbitrary named
    IDs (unasked extendability in the layer a human reads); a readable alias carrying its own sequence
    (two spellings of one allele for comparison and identity to resolve). Consequently 5-HTTLPR is
    authored as a plain **indel** (its sequence is known, so the standard says spell it) and CPIC's
    IUPAC codes are no allele (since 0.14 an open position, RM669). `<*>` is *not* one of the five — it is an observability claim.

- `@hosting-tri-state` — **Hosting is a THREE-valued question — `hosting_verdict`, not `genotype_fits` (RM31, shipped).** One
  indel has several valid spellings: ClinVar's `X:634689 CAG>C` and Ensembl's `X:634690 AGAG>AG` are the
  same 2 bp deletion, and comparing allele *strings* resolved it to `not_found` while asserting a dbSNP
  merge that does not exist. `alleles.parsimony_reduce` (format tier, stdlib) strips the flank a
  *collection* shares, so both reduce to `{'', 'AG'}`. Four things about it that must not be "simplified":
  - **No position is passed in, and none can be.** The row records *no coordinate* — `clinvar_draft`
    prefers the rsID and the model forbids `ref`/`alts` without a coordinate — so the authored genotype is
    spelled in a frame the row never states. A genotype naming *two* alleles carries the frame instead.
  - **The raw comparison runs FIRST.** Normalization may only ever *add* acceptances, which is what keeps
    every compiled digest and expansion stable; a property test over the reference examples pins it.
  - **The confident negative is about event SIZE.** Re-anchoring moves an indel, it never changes how many
    bases it adds or removes, so differing sizes prove different variants (`rs281864532`: 1 bp insertion
    *and* 2 bp deletion under one rsID). Same size, different content → `None`, and the locus is **kept**
    with a message saying nothing was decided. A substitution/MNV locus has no flank, so a mismatch there
    is `False`, not `None` — that is what keeps the strand-flip check sharp.
  - **`_check_allele_membership` must ask the same predicate.** It did its own exact set difference, so
    once resolution reconciled a spelling and expanded onto the locus, membership refused the same module
    under `strict` — the compiler contradicting itself. Kleene-OR over the loci, matching the union reading.
  Residual: the authored `genotype` keeps its source's frame, so a row can carry `genotype=C/CAG` beside
  `ref=AGAG`. A consumer applies the same reduction (`just_dna_format.alleles` is public for that);
  rewriting the authored cell is the parked co-authoring item.
  **The frame premise has one hole: a mirrored insertion and deletion (RM449, 2026-11-18).** "A genotype
  naming two alleles carries the frame" fails where an insertion and a deletion sit at one position:
  `C/CT` is one inserted T on `C>CT` and one deleted T on `CT>C`, both strings occur at both, and the
  raw-first rule hosted it twice, so an rsID row's claim was filled on both events (S158; the registry
  found 2 of its 69 published modules carrying such a claim). `resolution._settle_mirrored_spellings`
  now settles that site by the recorded second witness (`placement_verdict`): the spellings witnessed
  `same_event` are filled and the others are not; witnessed both ways, both stay and
  a warning says so once per rsID. Witnessed neither way (`unplaced` on every spelling) both stay too, since
  RM453: a witness with no counterpart under the rsID (ClinVar filing it under a retired, merged id) is no
  evidence for either, and 0.8.9's "neither is filled" refused such a row under `--strict`.
  Asked of nobody, or judged only `undecided` (the witness could not judge: no reference sequence), both
  stay under the warning, because could-not-judge is not witnessed-neither (`@unreachable-not-absent`).
  A mirror is only where each spelling hosts the genotype **on its own**: a compound het in a padded frame
  (`G/GTTT` on `GTT>G` and `G>GT`) names one allele of each and means both events, so it is left alone.
  And an authored coordinate row always picks its event: an expansion member re-keyed onto its exact
  `(variant_key, genotype)` is dropped and named, witness or not. Without that, the remedy the warning gives
  (author the coordinate) refused under `--strict` wherever no verdict was recorded (the lead's 0.8.9 run).
  This **removes** an acceptance, against "normalization may only add", on purpose: it is a corrected
  derivation, declared, and the reference-examples sweep moved two rows (`pathogenic_clinvar`
  `rs80356821`, `rs193922563`). The repair refused: an authored coordinate row winning over the
  expansion (S158's option 2), which silences only the case that is loud. The ClinVar drafter writes
  an indel record with its coordinate (`clinvar_draft.is_indel_record`), so new drafts never pose it.
  The warning has no code of its own in 0.8.9: a code added in a patch is an old-reader break
  (`warnings_summary`'s keys are a closed vocabulary), and an uncoded sentence cannot ship because
  `findings.classify` refuses a part-classified channel. So each sentence borrows the code of what the
  row became, `rsid_no_hosting_locus` or `rsid_expanded_to_multiple_loci`, through 0.9. RM460 gives
  the fill sentences `rsid_genotype_reads_as_two_events` in 0.10. When authored coordinates claim every
  spelling, the skipped fill counts there too, though the row keeps no position: a code names its fix, not what
  the row became (desk #469, the maintainer; `@warning-code-names-the-finding`).

- `@rsid-not-per-allele` — **An rsID is position/multi-allelic-level, not per-allele.** One rsID (`rs33922842`) legitimately spans
  pathogenic + benign + uncertain alleles at one locus, so clinical identity keys on `variant_key`+
  genotype, never rsID. The reverse pos→rsID back-fill is therefore **allele-aware**
  (`resolver._lookup_rsid_candidates`, shared by `clinvar`): 0 allele-exact candidates → leave `rsid`
  null (don't guess); 1 → attach; ≥2 (a dbSNP merge) → deterministic pick + `status="ambiguous"` +
  `ResolutionRow.rsid_alternates`.

- `@rsid-absent-two-readings` — **`absent` for an rsID means typo *or* withdrawn, and the API cannot separate them.** `rs11273140`
  (withdrawn) and `rs2000000000` (never assigned) return byte-identical responses, so
  `identifiers.classify_rsid` answers `absent` and the message names **both** readings rather than
  guessing — a typo is fixed, a retraction may leave the annotation describing nothing. A test asserts
  the equality on the *recordings* so a future dbSNP release that separates them fails loudly.
  **`VALID_RSID_STATUS` is `{live, merged, absent, withdrawn}`** — four members. This bullet used to say
  three, on the reasoning that nothing could ever produce the fourth, and that is the confusion to avoid:
  "nothing emits it today" is a fact about the live API, while the member exists for the two cases the
  API is not the authority on — a curator who has *established* a retraction records it by hand, and a
  future source that can tell the two apart starts emitting it without a vocabulary change P3 would
  otherwise make a one-way door. Its severity is not `absent`'s either: see the `withdrawn` bullet under
  Resolution, which is fatal in **both** modes.

- `@ncbi-merge-oracle` — **For rsID merge status, NCBI is the oracle — not Ensembl.** Ensembl resolves *some* merged rsIDs
  (`rs77121243` → `rs334`) and returns **HTTP 400 on others** (`rs3216883`, which dbSNP correctly
  reports as merged into `rs3051860`), so Ensembl alone would misclassify a merged rsID as
  unresolvable. `esummary db=snp` is batched and authoritative: `snp_id` != requested + `merged_sort=1`
  means merged, an `error: "cannot get document summary"` record means absent. **No live endpoint
  reports a distinct "withdrawn" state** (the *vocabulary* has one — see the `absent` bullet above): an
  rsID retracted for mapping/clustering errors (`rs11273140`) is byte-identical
  to one never assigned (`rs2000000000`) across esummary, esearch and Ensembl, so a message about an
  absent rsID must name *both* readings — typo vs withdrawn-and-the-annotation-may-be-worthless — and
  assert neither. (`misc/rs_unsupported_b157.txt` looks like a withdrawn registry and is not; it is a
  one-off build-157 ClinVar-parsing incident list.) And when picking a negative-test rsID, check it:
  `rs999999999` looks synthetic but is a real variant at chr6:58247859.

## Resolution and the round trip

- `@resolution-reversible` — **Resolution must be REVERSIBLE — read [COMPILER.md § Resolution](COMPILER.md) before touching
  it.** One rule: `compile → reverse → compile` reproduces the module, or `strict` refuses. The finite
  matrix of authored-shape × mishap is enumerated and enforced in
  `compiler/tests/test_resolution_matrix.py`; a new resolution behaviour adds a row there.
  - **`authored_ident` is what makes it work.** It records which of `{rsid, chrom, start, ref, alts}`
    the author supplied, stamped at load beside `variant_key` and materialized to `weights.parquet`.
    Reverse re-emits exactly that shape. `variant_key` **cannot** substitute for it: it answers "which
    variant is this", not "what did the author write" — identical for an rsid-only row and an
    rsid+coordinate pair, and after expansion it is the per-locus allele id with no trace of the rsid.
  - **An expansion collapses back to ONE authored row on reverse.** Until 0.5 it emitted N position-only
    rows, which moved `content_signature` on every rsid-authored module *and* wrote each locus out
    carrying the single authored genotype — fabricating annotations for loci that genotype cannot
    describe (three such rows in `reference_examples/pathogenic_clinvar/`).
  - **A locus that cannot host the authored genotype is dropped from the expansion**
    (`resolution.hosting_verdict`). The predicate is **shared three ways** — the compiler, the enricher's
    deprecated DuckDB path (digest parity is a documented guarantee) and `enrich()`'s forward
    rsid→loci resolution, which since this round leaves such a record out of `resolution.csv`
    entirely. Resolution is allele-aware in BOTH directions now; the reverse back-fill always was.
  - **`withdrawn` refuses in BOTH modes**, unlike `merged`/`absent` (strict-only). Nothing automated
    emits it — the API cannot tell a retraction from a never-assigned id — but it is a real vocabulary
    member for curator-recorded retractions and for a future source. Don't drop it as dead code.
  - **`ambiguous` is stable and still refuses in strict.** The enricher writes ONE row (deterministic
    pick + `rsid_alternates`); a two-row fixture is fabricated and will invent an instability that does
    not exist. Strict refuses because a pick among equals is not a finding, not because anything is lost.

- `@membership-union` — **The allele-membership check compares against the UNION of every locus a key resolves to**, on the
  authored rows before `resolve_from_table` — a per-expanded-row comparison flags the siblings the
  genotype was never about. Severity is the mode ladder, never an unconditional error. Pinned by tests.
  **The same union answers "does the module sit here" (RM362, amended 2026-11-04).** `module_subjects` read a
  row's own spelling only, and RM364's NUDT15 row (CPIC right-shifted, Ensembl left-aligned) had the frequency
  pass's own row called an orphan. `subjects.identity_placements` is the one lookup — by `variant_key` **and**
  `rsid`, because an expanded row is re-keyed by coordinate and only its rsID still reaches a locus the genotype
  could not host — and `row_positions` is its per-row form for a check that attributes (BA1, the study join).
  The rejected repair was respelling the row: an authored coordinate is identity (RM270).

- `@snapshot-pipe-alt` — **The Ensembl snapshot has two published spellings of a multi-allelic site, and neither is
  the comma list every other link emits.** The old repo (`just-dna-seq/ensembl_variations`, read until 0.8)
  writes one row with a PIPE-joined `alt` (`A|C|T`); the split repo (`ensembl_variations_split`, RM372) writes
  one row per ALT, which the lookup's `string_agg(DISTINCT alt, ',')` groups back into one locus. Both reach
  `resolver._snapshot_alleles`, which normalizes at that boundary — don't remove it while an old-repo cache
  can still be served (the resolver serves one until somebody pulls), and don't "fix" either shape by
  widening the hosting predicate (the locus-dict contract is comma-separated, and the snapshot is the
  deviation). The pipe shape silently broke *all* cache-resolved genotyped variants until 0.5: the
  comma-only split made `A|C|T` one opaque allele, so the allele-aware filter dropped every locus and
  `rs4244285` with genotype `A/G` came back `not_found`. Unit fixtures were comma-separated, so only a real
  cache showed it. A multi-allelic resolver fixture covers **both** spellings: `test_enrich.py`'s
  `multiallelic_cache` is parametrized over `pipe_joined` and `one_row_per_alt`.
  **And never group by the snapshot's `ref` (RM381, 0.8).** The split repo pads every ALT of a site to one
  shared ref (`16:23635706 GTT>G / GTT>GT / GTT>GTTT`), so the old `GROUP BY id, chrom, start, ref` handed on
  `GTT>G,GT,GTTT`, a frame no caller writes. Offline nothing trimmed it; online `_filled_pieces` read the
  module's `G/GT` in it as a compound het of two deletions and wrote the locus whole, and SHOX's `C/CAG`
  as the deletion alone, dropping the duplication RM270 had written. Every reader of a snapshot's `alt`
  (both resolvers, ClinVar's, REST's `allele_string`, gnomAD's ids, the three position→rsID readers) spells each
  ALT alone through `alleles.trim_allele` and regroups by that (`per_alt_loci`), offline too, since a
  trim reads no reference; left-alignment past it is still `left_normalize`'s. The rejected repair was
  trimming inside `normalize_locus` only: the frame rule still sees the padded set, and the miss
  reproduces online. `test_split_snapshot_per_alt.py` walks the readers by AST against a registry.
  **And the genotype is the other spelling of the same vocabulary**: a module authored from an
  unnormalized multi-ALT record carries `G/GTTT` in the padded frame. `resolution.site_verdicts` trims its
  alleles with the same `alleles.trim_allele` and tests both sides' raw tokens. Accepting "a padded
  compound het finds no locus" as won't-fix was refused (P3): an existing module must keep behaving.

- `@resolution-reads-pgx-tables` — **Resolution reads `pharm_variants.csv` and `haplotypes.csv` too, not just `variants.csv`** (0.5,
  `enrich.collect_subjects`). PGx modules carry no `variants.csv`, so they used to enrich to an empty
  `resolution.csv`. Subjects dedupe by `variant_key` with **`variants.csv` first** — it alone carries
  `alts`, a fact column, so a PGx row winning would move `artifact.digest`. PGx tables key **without**
  `alts`; a `HaplotypeRow` passes its defining `allele` to the shared `hosting_verdict`.

- `@rsid-alternates-closed` — **Reverse dropping `rsid_alternates` is NOT a bug — closed, don't re-flag it.** This was filed as an
  open loose end and is neither open nor a writer defect. **RM380 changed the rationale, not the
  decision:** every other `ResolutionRow` column now rides the parquets' resolution loci and comes back
  (`parquets.RESOLUTION_LOCUS_EXCLUDED` is the walked list of what does not, each with its reason), so
  "the artifact carries no provenance" is no longer true. `rsid_alternates`/`rsid_current` stay excluded on
  purpose: each is a statement about dbSNP at a moment, not about the module, and re-running the enricher is
  how it is recovered. **RM547 carried `rsid_status` and `fetched_at`** (D13 replays a dated withdrawal
  offline): a non-`live` status keeps its locus, and both ride any locus that is kept; a `live` status or a
  date alone does not keep one. `source` is reverse's own stamp; `status` is carried, so an `ambiguous`
  pick is no longer laundered into `resolved` by a round trip.
  Before RM380 the struct was a hand-kept list and silently dropped `authority`, the placement witness and
  verdict, `left_aligned`, `source_release` and `caid` as well — the shape `@fieldnames-from-model` names.

- `@a-digest-gate-cannot-see-the-manifest` — **A round-trip gate made of digests cannot see an authored value that lives only in
  the manifest; compare the authored projection.** RM241, 0.8. `test_reference_examples_roundtrip.py`
  compared `artifact.digest` and `content_signature` across `compile → reverse → compile`, and both
  exclude `manifest.json` by design. So `reverse` could rebuild the whole `module:` display block from
  the module name, drop `weighting`/`license`/`authorship`/`authority_precedence`/`panel`/the README,
  and turn a table-only module's defaults into `unknown`, on every example, while the gate stayed
  green. Each field reverse *did* recover had been added after its own incident (`version` by RM103,
  `genome_build` by the 2026-08-06 audit), which is the list shape: nothing said which of the others
  were missing. The repair has two halves and both are needed. The gate compares the manifest's
  authored projection across laps, and `REVERSE_RECONSTRUCTED ∪ REVERSE_EXCLUDED` is asserted equal to
  the walked spec model fields, so a new field fails until somebody places it. **The rejected rule was
  "read the manifest only for what can move a digest"**: it sounded like P7 and was not. P7 asks
  whether an authored value survives, and a digest is only one of the places an authored value lives.

- `@sidecar-authoritative` — **`enrich()` treats an existing `resolution.csv` beside the spec as authoritative** (merged, never
  clobbered) — and so do the two new passes for `frequencies.csv` / `gene_metrics.csv`, and VRS minting
  for an existing `vrs_id`. To regenerate after a machinery change you MUST **delete the sidecar first**,
  or stale rows silently persist (this bit me while regenerating the reference example).

  **Since 0.7 that delete is free, and the merge behaviour did not change** (RM124). The merge still
  gap-fills — re-asking every subject on every run was explicitly rejected, since it would put the full
  resolution time on every pass. What changed is what a recorded row can *contain*: a correction now
  lives in `overrides.csv`, so a derived row carries no authored content and deleting the file loses
  nothing. Read the two halves separately, because the old sentence conflated them: "a re-run does not
  refresh what is recorded" is still true, and "deleting discards the curator's rows" is not.

  **A `source=manual` row of `resolution.csv` is the one row deleting does lose, and no run drops it** (RM569,
  S212). The assembly loop walks the module's subjects, so a recorded row for a variant no table named any
  more was left out of the next table without a word, hand placements included. The `manual` row now joins the
  table at the write and nowhere earlier. Adding it to `out` is the repair that looks obvious and is wrong:
  `out` feeds the reference check, the mint, every count and the licence rows, so a `strict` run would refuse over
  a variant the module does not contain.

  **So a pass that asks a source row by row asks about `module_resolution_rows`, never about the file** (RM572).
  The kept row, and a study's LD proxy, are in the file and are no locus of the module. Filter what is *asked
  about* and not what is *looked up*: the frequency pass places a Catalog score term through the same rows, that
  term is no subject, and a filter ahead of both would lose the hand placement it needs. The filter withholds
  while a `variants.csv` row does not load, or the rejected row's variant would be skipped without a word.

- `@overlay-not-inside` — **`overrides.csv` is applied, never merged into the table it corrects, and
  four things about it are counter-intuitive enough to be worth the entry** (RM124, 0.7).

  **It is a third category and is registered in neither table registry.** Not `TABLE_KINDS` (those are
  the module's own annotation tables: one of them satisfies the "at least one recognized table" check
  and each is a `LEAD_PARQUETS` member the reference consumer probes on — a directory carrying only
  corrections is not a module). Not `_FACT_TABLES` and therefore not `_DERIVED_FILES` (those are
  machine-produced and fact-hashed). It *is* in `_INPUT_FILES`, `spec_tables` and `_KNOWN_SPEC_FILES`,
  because a human writes every row.

  **It carries a parquet anyway, and that is forced.** `reverse_module` rebuilds a spec from the
  artifact and has nothing else to read the corrections back from, so without `overrides.parquet` the
  round trip would silently discard every one of them and move `content_signature` — Principle 7.
  **What keeps an already-published digest still is its absence, not its slot**: `artifact_digest` sorts the file listing by name before hashing, so a tuple position is invisible to it — what protects an already-published module is that it carries no `overrides.csv`, so the file is absent from its listing entirely. The
  first version of this note said the opposite, and it was a false reason for a true conclusion — the
  kind that survives review because the answer it gives is right today.

  **No operation reports its own no-op, and the reason is the round trip rather than tidiness.**
  Reverse emits the post-overlay table plus the overlay, so on a recompile update-already-equal,
  insert-already-present and suppress-already-absent are all three true of a healthy module. A warning
  on any of them would fire on every round-tripped module and make it disagree with itself on
  `manifest.compilation.warnings`, a published field. **The price is real and is stated rather than
  fixed**: a `suppress` with a typo'd subject does nothing, forever, and cannot warn. The one mismatch
  stable on both laps is an `update` reaching no row, because an update never creates one.

  **An override may not write the table's own subject or member column**, and this is the same rule
  read from the model's side. An update that moved a key would apply once and then leave its own
  overlay row matching nothing — a warning that appears on a module's round trip and not on the module.
  Re-keying a derived row is a suppress plus an insert.

  **A key cell is matched as the model STORES it, and getting this wrong broke the fixed point with a
  capital letter.** The overlay carries raw author text; the derived rows carry canonical values. The
  first implementation compared the two directly, so `FrequencyRow.population` — which
  `normalize_population` lowercases — meant an overlay `member=AFR` matched no row of a table full of
  `afr`. All three operations went wrong differently and the worst went wrong **silently**: the
  `insert` believed its row was absent and appended a duplicate, so every `compile → reverse →
  compile` lap appended another copy, and nothing caught it because `frequencies.csv` is in neither
  `_TABLE_DUPE_KEYS` nor the frequency checks. The `suppress` removed nothing and the `update` warned
  that a row plainly present "is not carried". `locus_index` is the same shape one type over (`"01"`
  is `1`).

  The repair canonicalizes through the **model** — write the cell onto a real row of the table and
  read back what it kept (`_canonical_key_cell`) — rather than through a table of per-column rules,
  which would be a second copy of every validator. And an `insert` places its row by the **built**
  row's subject, not the overlay's spelling, or the row lands at the end of the table instead of the
  end of its group. Found by review, not by the suite: the P7 test used `resolution.csv`, whose key
  columns happen to normalize to themselves.

  **A derived row whose member column is NULL cannot be suppressed at all**, because an empty `member`
  already means the whole group — `gene_validity.csv` rows with no `assertion_id`, and
  `clinical_assertions.csv`'s `not_found` rows. A sentinel for null was refused (a second key grammar
  inside the one column that exists to have only one); the refusal names the case and points at the
  group-scoped `update` or a re-derivation.

  The covered set is **seven** — every merge-not-clobber derived sidecar but `licensing.csv`, which has
  its own merge path and is the one derived table a human is told to write. The proposal's "six" was a
  miscount that enumerated nothing; `test_overrides_overlay.py` asserts an equality against
  `_FACT_TABLES` rather than a floor.

- `@rm43-positional-fill` — **Resolution reaches the positional tables too, since 0.6 (RM43), and
  `authored_ident` is the column that makes it legal.** `_apply_positional_resolution` joins the
  injected `resolution.csv` onto every positional 0.4-family table, in `validate_spec` *and*
  `compile_module` — filling in place, before `_build_table` materializes the rows and before
  `_check_positional_joinability` counts what is still unplaced. It returns `(warnings, applied)`, and
  `applied` is load-bearing rather than bookkeeping: it is what lets the joinability warning say *why*
  a row is unplaced instead of asserting a reason the join never reached. Four gates turn it off — no
  table to consult, no positional rows, a non-GRCh38 module (RM15, and it says so), a caller asking for
  no resolution — and they differ in everything except the one consequence downstream, that nothing was
  looked up. **`authored_ident` on `HaplotypeRow`/`PharmVariantRow`/`MeasureBinRow` is the prerequisite
  that had to ship first**, frozen at construction so that a coordinate filled at compile time does not
  return from `reverse_module` as though its author had typed it. That is the whole reason the fill
  moves `artifact.digest` and leaves `content_signature` alone.

  **Pre-0.6, this entry said the opposite, and the reasoning is worth keeping** because it is what the
  repair had to satisfy. Surfaced in 0.5.3: `_build_table` is `model_dump()` → parquet, so one of these
  rows kept the coordinates its author typed — none, for an rsid-authored module — and the table joined
  to no VCF. The naive repair ("just join `resolution.csv` on `variant_key`") breaks P7, because
  `reverse_module` rebuilds the CSV from the parquet and a filled cell returns as *authored*, moving
  `content_signature` and not merely the digest. `VariantRow.authored_ident` already existed to prevent
  exactly that and no 0.4-family model had one; the 2026-08-11 charter amendment is what made adding a
  stamped column per positional table 0.6 work rather than 1.0. What 0.5.3 shipped in the meantime was
  legibility only — `_check_positional_joinability` reporting, per table, how many rows cannot be joined
  and how many of those `resolution.csv` **could** place, the second count being what separates "never
  enriched" from "the answer exists and this tier does not apply it". That warning is still there and
  still fires in both modes, because rsid-only identity remains legal by the models' own rule — what
  changed is that the remedy it was pointing at now exists.

  **The three traps this entry used to end on are all closed, and are recorded because a reader who
  learned them elsewhere will still be carrying them.** `PharmVariantRow` **has** `alts`.
  `variant_key` is a `stamped_identity_field` on `HaplotypeRow` and `PharmVariantRow`, not a property,
  so it *is* in the parquet and a consumer can join these tables to `weights.parquet` on it. And
  `fully_resolved` being `all(...)` over `VariantRow` — hence vacuously `True` for a table-only module —
  no longer makes the manifest's trust rule unsafe, because RM44 put a count in front of it: the rule is
  `resolution_subjects > 0 and (resolution_mode == "strict" or fully_resolved)`, and the conjunct is
  what stops a vacuous truth reading as an achievement.

- `@unreachable-not-absent` — **An UNREACHABLE source is unchecked, never absent — and the artifact must not say otherwise (S20,
  0.5.4).** `EnsemblResolver.resolve_rsid` returned `([], None)` both when Ensembl answered with no
  GRCh38 locus and when the request never completed, so a failed lookup rendered as a definite negative:
  `loci: []` plus "live Ensembl has no GRCh38 locus for it either". That pair is exactly the fingerprint
  of a **fabricated** rsID, and a consumer auditing a machine-written document put two published
  variants (`rs6567160`, a long-standing MC4R BMI locus, and `rs13010010`) in the fabricated pile on a
  flaky run. Three outcomes now: loci, `[]` for an answered absence (carrying its source, so
  `hint.checked` records *which* link said nothing), `None` for could-not-ask. Three things to keep
  straight. **A 4xx is an answer** — Ensembl 400s on rsIDs it cannot resolve — so only a 5xx, a
  transport error or a timeout is unchecked. The **artifact half was worse and invisible from
  `lookup_variant`**: `enrich()` wrote `ResolutionRow(status="not_found", source="ensembl")` for a
  request that *failed*, stating in the injected table that Ensembl was asked and said no. No row is
  written now — the key stays `unresolved`, so `strict` still refuses and `best_effort` still warns, but
  nothing claims a source answered — and `EnrichmentResult.unreachable_rsids` names them, distinct from
  `unresolved`, which is silent about why and so cannot tell a re-runnable failure from a real absence.
  It **warns in both modes**: no authored edit clears a failed request (P5, the `not_covered` class).
  And the argument was already four lines below in the same function, where the non-GRCh38 branch
  declines to write `not_found` for precisely this reason. Generalize it: **when a function has two ways
  of returning nothing, check whether any caller renders them as one sentence.**

- `@answered-is-not-absent` — **A source that ANSWERED and whose answer did not match is a fourth state,
  and `not_found` is a false claim about it (S85, 0.7).** The family `@unreachable-not-absent` built has
  three members — asked-and-failed, nobody-asked, no-position-and-silent-about-why — and the forward
  resolution loop was collapsing a fourth into the first's word. The allele-aware filter empties `loci`,
  the branch falls through, and the row goes out as `status="not_found"`: *this source has no record of
  your rsID*, about an rsID the source demonstrably has. Reported against a 64-variant longevity module
  where five subjects read as unknown to Ensembl and Ensembl returns all five immediately; the run spent
  its single largest diagnosis detour on the misdirection. `EnrichmentResult.allele_mismatches` carries
  it now, as `AlleleMismatch(rsid, genotype, loci, offered, strand_flip)`.

  **The row stays, and that is the finding rather than a compromise.** Both obvious repairs are worse:
  a new `VALID_RESOLUTION_STATUS` member changes a wire vocabulary every reader of a published
  `resolution.csv` shares, and *deleting* the row moves `resolution_signature` — `variant_key` and `rsid`
  are `RESOLUTION_FACT_FIELDS`, `status` is provenance and is not, so a status swap is free and a
  deletion is not. Measured, not reasoned: `resolution_signature([resolved, row])` differs with the row
  removed and is identical with its status changed. The row was never the untruth — it is honestly
  unresolved either way — only the reason it gave.

  **The second defect was in the sentence, and it is the more general lesson.** `hosting_verdict` returns
  a confident `False` from two arms, and the warning asserted the *event-length* arm's reason for both:
  a strand-flipped SNV was reported as *"The event sizes differ, which re-anchoring cannot change"* about
  two 1 bp substitutions. That is `@undecided-reason`'s repair arriving on the `False` side — five causes
  for `None` there, two for `False` here — so `contradiction_reason` is now its twin, walked by a test
  that asserts the arms' reasons are pairwise distinct. **A verdict function with several arms owes a
  reason function with the same arms**, and the way it rots is a later arm inheriting an earlier one's
  sentence, which raises nothing and reads as a diagnosis.

  The strand half is worth its own line: a paper's supplementary published against GRCh37/hg19 spells the
  submitted strand, so its `G/A` meets GRCh38's `C/T` routinely. `strand_flip_explains` tests
  `called <= locus` **first**, because a palindromic SNV (`A/T` at `T>A`) satisfies both readings and
  would otherwise be reported as a flip when it needed no explaining at all.

  **Addendum, 2026-11-05 (RM382): the row no longer stays, and a rejected answer no longer ends the
  chain.** Regenerating `pathogenic_clinvar` against the split Ensembl snapshot showed the cost of
  keeping it. HBB `rs613985` (authored `C/CATAACAGCATCAG`) has one snapshot locus, `3:159434329 T>G`; the
  filter rejected it, and because every link asks only about rsIDs not yet answered, ClinVar, which
  holds the authored 13 bp deletion at `11:5226724`, was never asked. The row went out `not_found` under
  the warning that says the source HAS it. Two changes, one predicate (`orchestration._hosting`, shared
  by the loop and the chain): **an answer every subject of the rsID rejects, one of them rsID-only, is set
  aside as it arrives, so the next link is asked** (per rsID, because the placement comparison takes one
  authority per rsID; any subject, a pair included, that hosts or leaves a locus undecided keeps the
  answer); and **an rsID-only
  subject whose every answer was rejected gets no row**, like RM267's disputed subject, and is named in
  `strict`'s refusal by its own arm. The new-status refusal above still binds — `VALID_RESOLUTION_STATUS`
  is shared with `literature.csv` and `clinical_assertions.csv`. The signature refusal does not: it was
  measured against a table already written, a fresh run has no prior, and RM267 had already dropped a
  row for the reason that applies here. Do not restore the `not_found` row to keep a signature still.

- `@roster-is-as-wide-as-the-tables-it-reads` — **A check is only as wide as the table it reads, and a
  narrow roster reports its blindness as a clean zero (S86, 0.7).** `check_identifiers` built its trait
  and gene rosters from `variants.csv` while **eleven** authored models declare one of those columns —
  `StudyRow` has carried `trait_efo_id` since 0.3 — so a 67-variant module carrying the id on all 68
  `studies.csv` rows reported nothing checked, nothing flagged, and would have shipped a retired CURIE
  with every gate green. The reporter had the gene half in their own notes since 2026-08-20 and had not
  filed it, which is the more useful lesson: the shape recurs, and the instance you notice is rarely the
  only one.

  **The unreadable `0` is the defect; the missing table is only how it got there.** `traits checked: 0`
  said *this module declares no trait* and *its traits are in a table nobody read* in one breath, which
  is `@unreachable-not-absent` at a finer grain — a question never put rendered as an answer. So the fix
  is two things, and shipping only the first would leave the hole: widen the roster, **and** carry
  `*_tables_read` / `*_tables_not_read` so a zero can never mean both again. The same vacuous pass sat
  one level up in the CLI, where `report.clean` printed *"all identifiers current"* over an empty
  roster — worth checking for whenever a predicate is `all()` over a set that can be empty.

  **The roster is derived from `DRAFTABLE`, never listed.** A hand-kept set here would be the same bug
  with a longer literal in it (`@registry-completeness`), so the test asserts an **equality over the
  walked `_ALL_MODELS`** rather than naming tables. Two things that walk turned up: `MeasureBinRow` is
  the abstract base and is correctly absent — its four concrete subclasses are each their own entry, and
  the test pins that rather than assuming it — and the three **derived** models carrying these columns
  (`GeneMetricsRow`, `GeneValidityRow`, `GwasEffectRow`) are outside the roster on purpose, because a
  stale id in a machine-written row is the source's currency and no author can act on it. Widening to
  them would report findings against rows nobody wrote.

  An absent optional table and one that will not parse are also two states: the first is every module's
  normal shape and says nothing, the second means ids the module really carries went unchecked. Only the
  second warns.

  **A widening is not done while a caller still gates on the narrow thing (RM156).** Sweeping this
  shape across the tier a day later found the roster unreachable from exactly the modules it was
  widened for: `check_identifiers(spec_dir=)` still loaded `variants.csv` unconditionally and raised
  `variants.csv is invalid: ... not found`, and the command returned *"no variants.csv — nothing to
  check"* one call earlier and hid it. That table has never been mandatory, and four of the nine
  carrying `gene` are the PGx kinds a module is built entirely out of — this repo's own
  `cyp2c19_star_alleles`, `apoe_epsilon`, `cyp2c9_warfarin_grch37` and `hfe_compound_het` all exited 0
  having asked nothing about six real symbols. **Reproduce a widening from the corpus, not from a
  fixture**: a fixture is written to the new roster and cannot show you the gate in front of it.

  **And the shape was not confined to reports (RM157).** The same sweep found
  `gene_metrics.module_genes` reading `variants.csv` while nine models declare `gene` — except that
  one is not a report, it is the **scope** of three passes (constraint metrics, gene validity, ClinGen
  dosage), so the four PGx examples above had all three quietly do nothing at all. Two consequences
  worth carrying. A *scope* refuses on an unparseable table where a *report* routes it to `not_read`:
  half a gene set is a silently narrowed one, which is this defect one table wider — so the roster
  gained `read_errors` to carry the loader's message into that refusal rather than reconstructing it
  by string surgery. And when a workspace already holds **two answers to one question**
  (`pgx._module_genes` reads two PGx tables), put them side by side before deciding either is right —
  here one was the module's genes and the other was the pair whose presence decides whether a
  cross-check applies, and only the first was a roster. Worth noting how long it hid: RM104 had
  already patched the *symptom* — an `UnboundLocalError` on "any module with no `variants.csv`" — and
  wrote that sentence into a comment, treating the empty gene list as a shape rather than a question.

  **Third instance, and the one worth keeping: the fix was already written (RM158).**
  `gwas._module_subjects` built its subject list from `variants.csv` while five models carry `rsid` —
  and `enrich.Subject` plus its collector exist for exactly that question, having been built when
  resolution read the same one table and a PGx module *"which by design carries no `variants.csv`"*
  enriched to an empty `resolution.csv` (RM43). The GWAS pass, written afterwards, restated the narrow
  loop instead of calling it. Two rules out of that. **Grep for the question, not for the bug** — "what
  in this spec asks about a variant" had one answer already, and a second one was written beside it. And
  a **private name is what keeps the second caller from finding the first**: `_collect_subjects` is now
  `collect_subjects`, because the reuse this shape needs cannot happen across an underscore.

  Three things the repair fixed in place. A guard becomes **derived** like the roster it protects —
  nothing to check means *no id-bearing table was read*, never *one named file is missing*. A
  justification comment is part of the change: the old one asserted such a module "has no `gene`,
  `trait_efo_id` or row for these checks to have an opinion about", which the widening had made false
  while the code around it still read as considered. And **follow the rows the widening no longer
  needs**: `_gene_locus_conflicts` reached `compared=0` with `None` beside it once symbols could arrive
  without rows — `ran(0, 0)`, the third vacuous pass in two days, in the function whose own docstring
  forbids writing one.

- `@a-record-written-in-two-passes-drifts-between-them` — **A release record has a measured half and a
  declared half, written at different times, and the second leaves the first behind (RM161, 0.7).**
  `SweepMeasurement.as_record` writes `axes` and `manifest_fields` from a sweep with `declared`
  deliberately empty, so the gate refuses until a person classifies each movement. That split is the
  mechanism — and it is also the drift: an item landing *after* the measurement adds its
  `DeclaredChange` and nobody re-measures. 0.7.0 reached its own pre-build gate run missing
  `gene_validity.superseded_count` and `identity.version_coerced_from`, both declared at 06:52 and
  07:04 on the morning the readiness table recorded the gate green.

  **Nothing in a checkout could see it.** The gate needs the previous release installed and is a
  release-sequence command by design, so between two cuts a record can be wrong for a fortnight with
  every test passing. That is the argument for finding whatever slice of it *is* offline-checkable
  rather than filing the whole thing under "run the gate".

  **The guard is an asymmetry, and asserting the symmetric version would have been worse.** A declared
  **addition** must be listed: a field that did not exist before moves wherever its block appears, so a
  release claiming to add one while measuring no movement is claiming something its own corpus
  contradicts. A declared **correction** may be legitimately unmeasurable — 0.7.0 declares
  `gene_validity.classifications` and `gene_metrics.signature`, and no reference module carries a
  re-curated gene-validity claim or a row from the snapshot the second is about. Asserting set equality
  would have forced two false claims into the record to silence one true one, and the gate already has
  a *note* for the reverse case. Reach for the asymmetric invariant when only one direction is
  entailed.

- `@an-index-is-not-an-allocator` — **A complete index answers *where does RM47 live*; it cannot answer
  *which number is mine* (RM162, 2026-09-01).** Reading a maximum claims nothing, so the procedure
  "grep the highest, add one, write the entry" has a window between the read and the write, and that
  window is exactly where a second session reads. Two sessions in this working tree filed different
  work as RM159 a minute apart (git `741ec59`, which renumbered one to RM161). `Sn` never had this
  problem because the loop shipped `--next` with it; `RMn` was the one id nobody allocated.

  **A tool that only prints the next number is the same bug with a nicer interface.** The fix is the
  *reservation*: `.claude/rm-next.py` scans and appends inside one lock, so the next scan sees the
  number as taken. Scanning outside the lock and appending inside it is the same race with a smaller
  window — the whole read-modify-write is the critical section, which is the same shape
  `@enrich-is-a-transaction` states for a table.

  **Lock the directory, never the file, and the inode reason is the one that bites.**
  `@flock-not-a-lockfile` already covers the leftover-lockfile half. The sharper half: `flock` binds an
  **inode**, so any writer that renames a new file over the target leaves the holder locking an
  unlinked inode while a second process opens the new file and acquires immediately. Measured in a
  sandbox — locking `RM_TOC.md` itself would have looked right and excluded nothing. Generalize it:
  **a lock on a path that something rewrites atomically is not a lock.**

  **A reservation must be visible in the thing it reserves in.** A side-car state file the index cannot
  see is how a number goes missing, which is the failure the index itself exists to prevent, so the
  claim is a `🔷` row in `RM_TOC.md` and an abandoned number is legible rather than silently burned.

  **Releasing leaves a tombstone, and the first cut shipped the bug it was fixing.** Deleting the row
  made the number invisible to the scan, so a released RM10 came straight back out — against the rule
  the tool's own docstring states. Ids are never reused; the tombstone has to *contain* the number,
  because a scan is all that reads it. Found by running the release path, not by reading it.

  The lock is pinned by running the failing version — and **the first version of that guard was flaky,
  which is its own lesson.** Eight real processes with `flock` neutered produced 5 distinct of 8 (one
  number taken three times) when they overlapped, but each pays its own interpreter startup, so about
  one run in five they serialized by luck and the guard passed while the property was broken. A
  probabilistic guard is worse than none: it is the passing side that gets believed. Rewritten to
  **force the interleave** rather than race it — `allocate` is scan-then-append, so calling the scan
  twice before either append is the incident, deterministically. 8/8 stable and ~100× faster. Generalize
  it: **a concurrency test that needs luck to fail needs the window opened by hand.**

  **Published to the gist on 2026-09-01, and the push found a `gh` gotcha that exits 0.**
  `gh gist edit <id> -f <name> < file` does not read stdin on every version — on 2.4.0 `-f` selects a
  file for *interactive* editing, so two document pushes reported success and wrote nothing, while the
  `--add` of the new file worked and made the partial success look complete. Only
  `gh api -X PATCH /gists/<id> --input <payload.json>` actually wrote. **Verify an outbound push by
  re-reading the version-pinned raw URL and comparing bytes, never by the exit code** — the same shape
  as `@off-switch-needs-a-probe`: run the thing, do not read it.

  **A tool whose no-flag path mutates must refuse an unknown flag (2026-09-04).** `main()` parsed the
  flags it knew and let everything else fall through to `allocate()`, so the reserve path was also the
  *default* path: `.claude/rm-next.py --help` — a flag the tool never had — claimed **RM189**, and one
  more typo while repairing it claimed **RM190**. Both are spent, since ids are never reused, and they
  share one tombstone row in `RM_TOC.md` naming the cause. The repair is a `KNOWN_FLAGS` set, a
  `--help` that prints the usage, and exit 2 on anything else; pinned by running the version with the
  refusal neutered, which reserves exactly as before. Two things generalize. **An allocator's default
  action is its most dangerous one** — where the no-argument invocation has a side effect, an
  unrecognized argument must never reach it, and "unknown flags are ignored" is a design for tools that
  only read. And **the argument surface is a surface**: this tool had eleven tests on the lock, the
  tombstone and the anchor, and none on how it reads `sys.argv`, which is the half a human touches.
  One catch worth copying from the repair: excluding `--note`'s value from the flag scan with
  `argv.index(...) if ... else -1` made index `0` the exempt slot, so the *first* argument silently
  went unchecked — a sentinel that can collide with a real index is not a sentinel. `None` is.

## Checks: where they run, and what severity means

- `@parity-by-check` — **Audit `validate`/`compile` parity by CHECK, not by TABLE — that is how the third instance hid.**
  `_check_allele_membership` stayed compile-only through the pass that fixed `_verify_vrs_ids` and
  `_check_p_value_num`, because that pass asked *which tables does validate read* and this check reads
  **authored** rows. It is a mode ladder, so `validate --strict` blessed modules `compile --strict`
  refused. The rule is unchanged and now applies to three checks: pure computation over injected or
  authored bytes with no `output_dir` belongs in `validate_spec` too. Two mechanics to copy when moving
  one: `compile_module` runs `validate_spec` first (in **best_effort** whatever its own mode until
  RM359; in the compile's own mode since, see `@one-finding-one-channel`), so a check on both sides
  emits its warning twice under `best_effort` and needs de-duplicating on the message
  (`_check_contig_ploidy` is the existing model).

- `@which-loop-calls-the-checker` — **"Keyed kind ⇒ dupe-checked" was never the dividing line — which
  LOOP calls the checker was.** `_validate_table_kind` holds the duplicate-row rule and `validate_spec`
  called it from the `TABLE_KINDS` loop only, so `sources.csv` — a `_FACT_TABLES` member, keyed
  `(source, layer)`, dupe-refused by drafting since S48 and merged on that pair by
  `licensing.merge_sources_csv` — was the one keyed table nothing checked. Appending an exact copy of a
  row compiled green under `--strict`: no warning, a moved `source_signature`, and a pair free to carry
  **opposite `commercial_use`** in the one file the compile gate reads. Two things to carry. Registering
  the model in `_TABLE_DUPE_KEYS` alone would have done **nothing** — write the red test first and let
  it prove the wiring, because a map entry that no loop consults looks exactly like a fix. And when two
  registries hold the same kind of rule for two families of table, ask what the split is *for*: here it
  was accidental, so the call site widened and the second registry (`draft._CORE_DUPE_KEYS`, which was
  carrying `SourceRow` only because the compiler had no key for it) gave the entry back. (RM107.)

- `@field-description-is-a-claim` — **An analogy inside a `Field(description=…)` is a claim a reader
  will act on, and it does not travel with the field.** Three shipped strings said the authored
  `license` was "advisory and registry-overridable, exactly like `module.version`" — checked in the
  registry's own checkout, its publish path never writes that field. `module.version` really is stamped,
  which is exactly how the sentence survived review: the analogy is true of the field it was copied
  *from*. What the compiler actually does with `license` is the opposite of overriding it —
  `_check_declared_license_agrees` compares it against the annotation-layer sources and warns in both
  modes. Two descriptions were involved, so this reached authors through `describe_table` /
  `authoring_reference`, which is the most-read documentation in the repo. When you catch a doc string
  and the code disagreeing, **make one side true and say which** rather than softening the sentence.
  (RM111. The item cited `normalize.py:40` as the third site; that line is the `IDENTITY_AUTHORITY_KEYS`
  note, which is correct about the identity keys — the real third and fourth sites were
  `manifest.py`'s module docstring and its own `license` field.)

  **A vocabulary's members have STANDING, and a flat list publishes them as peers (S80, RM145).**
  `state` was described as `One of: risk, protective, neutral, significant, alt, ref` while `derive.py`
  called two of them *the retired descriptors* and mapped both to `unknown`. A consumer whose authoring
  surface passes our descriptions through verbatim — which is the contract we want them to keep, since
  a restated vocabulary drifts — therefore offered an agent six equal choices, and the reporter had to
  read `derive.py` in their own `.venv` to author one cell. Measured: 377 `risk`, 4 `neutral`, and zero
  uses of the other three across the sixteen examples.

  Three things to copy. **Group by which axis a value was really on**, not by live-versus-dead: the
  report asked for *current | retired* with `significant` among the retired, and that would tell an
  author it means nothing when it means something the column is the wrong place for. **Name each
  group's successor** — a standing with no destination is a warning nobody can clear, which is P3's own
  test for whether a deprecation belongs in a minor. And **assert over the vocabulary, never against
  the prose**: a test keyed on the exact sentence passes for a description that lists all six under one
  heading again.

- `@validation-ceiling` — **Know the validation ceiling before adding a check.** [COMPILER.md](COMPILER.md) opens with
  *What the compiler can and cannot validate*: three strengthening classes it **can** do (formal
  conformance → validate-by-redundancy → content-addressed self-verification, which is the class VRS
  moved `vrs_id` into) and a table of **inescapable blind spots** that follow from what the tier is.
  The compiler is an assembler/linker, not a truth oracle: it proves well-formed and self-consistent,
  never *true*. When you find something it "should" catch, check that table first — several entries are
  permanent by charter, and what cannot be validated is instead made **legible** (`source`, `dataset`,
  `status`, `authorship.kind`, the signatures). Adding a check that needs a reference means adding it
  to the **enricher**, not the compiler.

- `@a-recorded-judgement-is-a-fact` — **A judgement another tier already made and RECORDED is a fact
  the compiler may gate on, and discarding it at the tier boundary is its own defect (S78, RM143).**
  `strict` means *reproducible*, never *right* — the compiler has no reference and cannot check a
  coordinate, and that line does not move. But `enrich --strict` refused a GRCh37 coordinate pasted
  into a GRCh38 module with a diagnosis naming the rs-number to author instead, `enrich` best-effort
  wrote the table, and `compile --strict` then built it **silently**. The answer existed and had no
  reader.

  **The gate keys on a record, never on a re-run.** `build_disagreement_error` reads `findings > 0` on
  `verification.json`'s `genome_build_agreement`; the compiler adds no reference, no network and no
  opinion, so P2 is untouched. Re-running the check there was the reporter's own preferred repair and
  is impossible: `resolution.csv` holds **one** coordinate, the one the author wrote, so there is
  nothing to compare against without fetching.

  **Which check, and the principle that picks it.** Only the one whose findings mean *one authored file
  contradicts another* — the rows are on a different assembly than the declared `genome_build`. Every
  other recorded finding is a disagreement with an **outside archive**, where the archive is the stale
  side often enough that failing a build would have the format arbitrate someone else's dispute. The
  tempting generalisation — escalate every recorded finding under `strict` — would fail a build over a
  ClinVar disagreement the cross-check deliberately refuses to fail on. Pin the non-escalation with a
  parametrized test, `reference_allele` included: it produces this diagnosis's *input* and still must
  not refuse alone, because a ref mismatch has three causes and one is an assembly.

  **Three silences to test, because each would be worse than the defect.** No attestation (an
  unverified module is the ordinary case — refusing on absent evidence reads unknown as wrong);
  `findings=0` (a clean bill — key on findings, never on the record's presence); and `skipped`, which
  is what `--offline` writes, where nobody asked. And place it **ahead of `output_dir.mkdir()`**, like
  the licence gate, or the refusal has already written something.

- `@enrichment-is-validation` — **Enrichment is partly validation, by design.** The enricher is the only tier that can compare
  authored data against reality (format/compiler are inject-only). Every such check **reports, never
  repairs** — rewriting an authored value destroys the evidence of an upstream bug — and severity
  follows the mode (`best_effort` warns, `strict` refuses). Add new checks in that shape; see the table
  at the top of [ENRICHER.md](ENRICHER.md).

- `@validate-refuses-all` — **`validate` must refuse everything `compile` refuses — it exempted four of the twelve tables.** Both
  loops in `validate_spec` iterate `TABLE_KINDS`; `resolution.csv` and the four fact sidecars are
  `_FACT_TABLES`, which it never read, though `compile_module` refuses on a bad row in any of them.
  The authoring skill's step 6 puts `validate` immediately before `compile`, making it the author's
  pre-flight, so a green pre-flight then a refusal sends an author hunting a change they did not make — and the worst case shipped: the **licence gate** reads
  `sources.csv` alone, so a module drafted entirely from a no-sale source with no `declared_use`
  validated clean and refused to compile. Rule for a new compile-side check: if it is pure computation
  over injected bytes and needs no `output_dir`, it belongs in `validate_spec` too. What stays
  compile-only is anything reading *resolved* rows.

  **The exemption is about resolved ROWS, not about the word "resolution" — that is how the third
  instance hid (S76, RM141).** Whether the injected table *can place* an authored row is arithmetic
  over bytes the pre-flight has already loaded; it needs no resolution to have run, and it was
  compile-only anyway. So `validate --strict` reported valid on every module whose `resolution.csv`
  covered some of its variants, and `compile --strict` refused it a second later. When you move one:
  **share the predicate rather than restating it** (`resolution.unresolved_subjects` is the function
  `resolve_from_table` applies) and **append the compile's error verbatim**, asserted by *equality* —
  a pre-flight refusing in its own words still sends an author hunting. And expect a **double-report**:
  `compile_module` runs the pre-flight whatever its own mode, so both passes emit the finding, measured
  at 24 warnings for 12 subjects before the message-dedup went in.

  **And then the exemption itself went (RM367, 2026-11-04).** "Resolved rows are compile-only" never held
  for an injected table: resolving it is computation over bytes the pre-flight has already loaded. Each
  side kept its own copy — a coverage predicate, `withdrawn`/`ambiguous` helpers, the compile's
  `resolve_from_table` — and the copies agreed only on GRCh38 with resolution switched on, so
  `validate --strict` passed an rsID-only GRCh37 module, and every module under `--no-resolve`, that
  `compile --strict` refused; two resolution ladders were pinned compile-only by a test. The repair was
  to stop sharing predicates and share the **step**: `compiler/resolution_step.py` (`read_resolution`,
  `resolve_variants`, `identity_after_resolution`, `ploidy_after_resolution`, `unplaced_refusal`) is
  called by both commands. What stays compile-only is a *reference the pre-flight is not handed* (the
  deprecated `ensembl_cache`), and `compiler/check_paths.py` names every other single-path check, held
  as an equality against an AST walk of both function bodies. The second half of the class was a
  refusal **after the first write**: seven `return CompilationResult(success=False, …)` sat below
  `output_dir.mkdir()` (the fact-table loop's four, the ancillary files' three). They moved above it,
  and an AST walk holds the line. **The trap that hid the off switch:** the parity tests compared a
  resolving `validate` with a `compile --no-resolve`, so the pair agreed precisely because the switch
  did not work. Compare the two commands in one mode, always.

- `@ploidy-behind-resolution` — **A warning computed post-resolution is discarded — the second `_cross_validate_variants` call takes
  errors only.** That is right for a warning about authored cells and wrong for any whose input
  resolution fills. It made the non-diploid guardrail invisible to every rsID-authored row, i.e. to
  everything a drafting provider emits. `_check_contig_ploidy` now runs where `chrom` is final and
  keeps a pass inside `validate_spec` (which has no resolution step), de-duplicated on the message.

- `@no-rerun-with-counts` — **The converse of that bullet, and the one it was read as denying: a check whose input resolution does
  NOT fill must run on ONE side, and de-duplicating on the message cannot save it (0.6).** The rule that
  covers both is **re-run a check after resolution exactly when resolution changes its input, and never
  when the message embeds a count.** By the second pass `variants` is `outcome.variants` — the
  post-expansion list, one row per resolved locus — so a one-to-many rsID becomes N rows carrying one
  authored genotype, and the *same* finding is reported with a different count and different example
  keys. Message-dedup keys on the sentence, so two sentences differing only in their number never
  collapse and **both** reach `manifest.compilation.warnings`, which RM44 established is a surface
  consumers parse. That is a published field contradicting itself. Three separate 0.6 lanes shipped it
  independently and each was caught by its own code review, which is what makes it a pattern rather than
  a slip: measured at *"1 row(s)"* beside *"2 row(s)"* on an expanded rsID, and at **328 beside 337** on
  `pathogenic_clinvar`. Nothing is lost by staying in front of resolution when the check is warning-only
  in both modes — there is no severity for a re-run to recover, which is the whole reason the *mode
  ladder* checks re-run at all. The bullet above is not a counterexample: `_check_contig_ploidy` had to
  **move** behind resolution because resolution fills `chrom`, which is the same rule reaching the
  opposite answer from a different input. Ask what fills the input before choosing a side, and if the
  message carries a count, that alone settles it.
  **The countless case still owes the filter, and forgetting it is the recurring half (RM94, then RM106).**
  `compile_module` runs `validate_spec`, so every check reaching both sides runs twice by construction;
  the filter (`w for w in … if w not in all_warnings`) is what makes that harmless. `_frequency_checks`
  did not have one, so RM93's parity move published the `faf95` warning **twice** in
  `manifest.compilation.warnings` — measured at 15 warnings, 14 distinct. When a check moves to
  `validate_spec` for parity, look at what still calls it on the compile side in the same commit, and
  assert `len(warnings) == len(set(warnings))` rather than grepping for the one phrase.

- `@one-finding-one-channel` — **Under `strict` an escalated finding is an error and never also a warning
  (RM359, 0.8).** `compile_module` ran its pre-flight in `best_effort` whatever its own mode, so the
  pre-flight seeded `warnings` with every mode-ladder sentence, and the strict re-run then refused with
  the same finding: `study_effect_allele_not_at_locus` arrived on both channels, and so did every other
  ladder code, measured over all of them. The resolution ladders reached the same place by a second
  route: `ResolutionOutcome.warnings` carried each ladder's warning in both modes, and its docstring
  called the refusal "published beside it", while `mode_ladder.feature` said "refuses instead" — two of
  our own texts disagreeing, and the code followed the wrong one. The repair is the pre-flight in the
  compile's mode (a strict compile now refuses with `validate --strict`'s accumulated errors for every
  check the pre-flight asks; the two resolution ladders reading resolved rows stay compile-only, and
  `legacy_reference` keeps the pre-flight from judging coverage the deprecated `ensembl_cache` will
  supply, which the first cut of this repair refused on) plus `ResolutionOutcome.channels(strict=)`, which goes through `route`. **The rejected repair** was
  stripping escalated sentences out of `warnings` at each refusal: it leaves a later ladder, one the
  compile returned before re-running, in `warnings` under `strict`, which is one channel and the
  wrong one. Not in this rule, deliberately: the strict-only *aggregates* (`strict compile: N
  variant(s) …`, `build_disagreement_error`) are different findings from the per-subject warnings that
  fire in both modes, so they are added rather than promoted. The enricher escalates by raising, so no
  result object carries both halves there. Asserted over the walked ladder roster by
  `compiler/tests/test_one_channel_under_strict.py`.

- `@clinsig-never-escalates` — **The ClinVar `clin_sig` cross-check is the one check where `strict` does NOT escalate** — it warns in
  both modes, deliberately, because failing would make the format arbitrate a clinical dispute. The
  reason is documented at the call site; don't "fix" the inconsistency.

- `@tautology-zero` — **A check that cannot fail must not report a zero — `clinical.tautology_reason` (0.5.2).** A panel
  drafted by `draft_gene_panel` copied its `clin_sig` out of the snapshot the cross-check reads, so the
  comparison is a value against itself: 0 conflicts, necessarily, at 90% of the resolve time. The zero
  is the defect, not the cost — it looks like evidence. The skip keys on an **established** match, and
  every unknown (nothing recorded, another source, an unreadable release) leaves the check running. The
  reason lands on `EnrichmentResult.clin_sig_not_checked` because an empty conflict list otherwise means
  both "compared everything" and "never compared". Generalize it: **when a check's inputs can share a
  source, ask whether a pass is structurally guaranteed before reporting one.**

- `@jointly-satisfiable` — **Before adding a table-level check, ask whether its rules are jointly satisfiable.** Inclusive
  bounds + overlap-is-an-error + any-hole-is-a-warning cannot all hold on a continuous measure, so
  every `allele_fraction` table warned forever (RM35, now fixed). Integer kinds tile cleanly, which is
  why nobody noticed.

- `@gt-indices` — **A genotype that is all digits is a pasted VCF `GT`, and the diagnosis runs before the arity check
  (RM77).** `0/1` used to hit the nucleotide-grammar wall, which never says those are **indices** into
  the record's REF/ALT list — the single likeliest mistake in that column. `0/1/1` was worse *because
  of* 0.6: the ploidy fix gave it a confident, correct explanation of the two-allele ceiling, which is
  about the wrong thing, and a correct sentence aimed at the wrong defect sends the author to change
  the wrong cell. Changes no verdict; nothing legal can look like a GT cell. Related: **RM63's own
  replacement wording was false** — a pipe does not mean heterozygous, `C|C` loads — which is the third
  turn of one screw and the standing warning that *a correction is where this happens, because the
  reviewer checks the claim being removed, not the one going in.*

- `@gene-locus-relationship` — **Two true halves can make a false row — check the RELATIONSHIP, not the members (S24, 0.5.4).**
  `variants.csv` carries a `gene` column and nothing compared it to anything: `identifiers` asked HGNC
  whether a symbol was *approved*, which is a different question (`FTO` is approved whatever variant
  sits beside it), so a row pairing a real gene with a variant on another chromosome passed every check.
  Four of a reporter's seven rows were exactly that — real symbols beside invented rs numbers, which
  resolve anyway because dbSNP is dense enough that almost any seven-digit number hits something.
  **Machine-written sources are a real authoring input now, and this is the shape they fail in.**
  `check_identifiers` reports `GeneLocusConflict` per row and repairs nothing (which of the two halves
  is wrong is not knowable here). Four design points, none of which should be "improved":
  **chromosome granularity only** — the stronger interval version is refused in the code using the
  reporter's own argument, since `rs1421085` sits in an FTO intron and acts on *IRX3*/*IRX5* megabases
  away, so a row may legitimately name any of the three and an interval check would fire on correct rows
  until someone switched it off (a test pins that the FTO row stays silent). The join is against HGNC's
  **cytoband** (`16q12.2` → `16`, `mitochondria` → `MT`) and anything unparsed yields `None` rather than
  a guess, because a guess here becomes a false accusation about a row. For an rsID-only row the
  chromosome comes from an **injected `resolution.csv`** beside the spec and nothing is fetched — a
  currency check must not depend on a resolver. And a **pseudoautosomal** gene is exempt: `XG` straddles
  the PAR1 boundary, so X/Y there is a spelling, not a contradiction (RM32).
  `gene_loci_not_checked` carries the reason when the comparison could not run — same rule as
  `clin_sig_not_checked`, because an empty conflict list otherwise says both "compared everything" and
  "never compared".

- `@misspelled-tables` — **Unknown files in a spec directory are tolerated — and probing that contract found the case where
  tolerance is wrong (S16, 0.5.4).** A module may carry a README (every reference example does), curation
  notes, or a registry's `published.json` receipt, whose keys cannot go in `module_spec.yaml` because
  `extra="forbid"` rightly rejects them; none is read, hashed, or in `artifact.files`, so none can move
  `artifact.digest` (pinned by a digest comparison, not asserted). The exception is a **mistyped table
  name**: `varaints.csv` silently is not a table, so every row in it is dropped from a green compile.
  `_check_misspelled_tables` warns on an unknown `.csv` within one small edit of a known name, deriving
  the name set from the table registries. Keyed on **near miss** rather than "any unknown csv" on purpose
  — warning about every unrecognised file would undo the tolerance it sits beside.

- `@one-side-only-has-two-causes` — **A module the release sweep could measure on only one side is a
  fact about *whichever release lacks it*, and the two directions are not the same finding (RM139).**
  `gate_findings` refused a release when a module compiled on one side only, reading it as *a compile
  failed*. That is right in one direction and wrong in the other, and the very first real use of the
  gate — the 0.7.0 cut — hit the wrong one: RM70 added the optional `requires_callable` column to
  `pharm_variants.csv`, `reference_examples/cyp2c9_warfarin_grch37/` uses it, and 0.6.6 refuses that
  spec under `extra="forbid"`. Nothing had failed. The previous release cannot produce a **before**
  state for that module at all, so no like-for-like comparison exists, and the sweep saying nothing
  about it is correct rather than a gap. **It recurs in every minor that adds an authored column and
  exercises it in the corpus**, and equally for any reference example newer than the last release, so
  it is a standing shape and not one cut's accident.

  The split: **missing from AFTER** is a regression *in the release being gated* — fatal
  unconditionally, and it now carries the compiler's own errors, which `build_outputs` had been
  logging and discarding, so the operator is not sent to a log. **Missing from BEFORE** is a fact
  about the *previous* release, whatever the cause; even a bug in that release is not something this
  release did. A stale reused BEFORE directory holding a module the spec root no longer has reads as
  the first, which is the fail-safe direction and is why the runbook says fresh trees every time.

  **The repair that was refused, and the one that is not it.** The entry refused *let the record
  declare a module unmeasurable* as a per-module escape hatch weakening the gate exactly where its
  docstring warns, and that refusal was right about the shape it named. `ReleaseRecord.unmeasured` is
  not that shape, because the gate checks an **equality** over the set the sweep could not measure
  rather than a membership test (`@registry-completeness` again, three surfaces along): listing a
  module measured on both sides is reported as a note rather than obeyed, listing a regression does
  not save it, `as_record` refuses to mint a record over one, and a movement on a measured module
  gates however the list reads. The only strength given up is that *the previous release could not
  compile module X* no longer blocks a tag — which is not a fact about the release being cut. And
  `as_record` fills the field from the measurement, so it is the same forcing function `declared`
  already uses rather than a second kind of gate input beside it.

  The underlying shape is the recurring one: the 0.7.0 record stated the exclusion in its `evidence`
  sentence, honestly, and the gate cannot read prose — so the cut became a two-step a human had to
  wave through. A count or an exclusion that lives only in a sentence goes blind; a test now pins the
  field to the sentence rather than leaving them to be maintained side by side.

- `@warning-text-is-api` — **A warning's TEXT became an API, because the manifest carries prose and no field (RM44).**
  `compile_module` copies its warnings into `manifest.compilation.warnings` → `manifest.json`, and a
  catalog reindexing from a published manifest has nothing else: `fully_resolved` is `all()` over
  `variants.csv`, so it is **vacuously `true`** for a table-only module and the documented trust rule
  (`resolution_mode == "strict" or fully_resolved`) grants a badge to a module that annotates nothing.
  A consumer shipped that, then repaired it by substring-matching `"have no chrom+start"`.
  `compiler.UNJOINABLE_PHRASE` names the fragment and a test pins it in **both** places it must hold —
  emitted verbatim, and present in `manifest.compilation.warnings` — so a reword breaks our build
  instead of their catalog. Two durable points: **anything a consumer can only learn from a warning
  string is an unversioned interface**, so give it a structured field rather than asking everyone
  downstream to parse; and when a flag quantifies over a subset, **publish the denominator** —
  `vrs_alleles`/`vrs_alleles_identified` already argue exactly this one line above it in the same
  model, and nobody applied it to the flag.
  **`resolution_subjects` shipped in 0.6.0** — one additive integer, counted *after* the rsID expansion
  because that is the list the flag iterates, so the safe trust rule is
  `resolution_subjects > 0 and (resolution_mode == "strict" or fully_resolved)`. Three things it did
  **not** do, all deliberate: `fully_resolved` stays `bool` (consumers branch on it, so a `None` is a
  breaking read for all of them), `UNJOINABLE_PHRASE` and its test **stay** (the *unjoinable-row* count
  is a different question, still prose-only until RM43), and there is no second counter (RM45 settled
  three things into three homes). And one thing the item missed, worth generalizing: **the number was
  already available as `Stats.weights_rows`** — equal on every reference example, because the
  materializer emits one weights row per in-scope variant row. Publishing it beside the flag is still
  right (that equality is a property of the transform, not a contract, and `Stats` is documented as
  *display* facets), but **before adding a computed field, check whether another block already carries
  the number, and if it does, say in the code why the new home is the right one.**

  **Register a new enricher text in `enricher/tests/emitted_texts.py` (RM469, for 0.11).** Choose
  the words a consumer can grep after the arguments have been filled in. Each new entry names
  the file whose test asserts its fragment. Remove a historical exemption once its pin lands.
  A call that only forwards a message records its placeholder or expression. The walk checks
  every package module and reports an extra emission or a missing one,
  including a missing call whose words still occur elsewhere. Every `_warn_once` text also owes a pin.

- `@warning-code-names-the-finding` — **A warning code is a permanent published key, so it names the
  FINDING and never the site that builds it (RM131).** The channel was a flat `list[str]`: 14 kB of
  prose on a 190-row module, no count, and no way to tell a finding an author *can* clear from one they
  cannot — while `_BLAME_TIER`/`_BLAME_ROW` had been computing exactly that distinction all along and
  spending it on severity, as its own comment admitted ("blame decides severity and nothing else").
  `carried` and `warnings_summary` now ship beside `warnings`, which is unchanged down to the byte.
  Four things worth carrying forward:
  - **The vocabulary is the expensive half, not the container.** `warnings_summary` costs nothing;
    `VALID_WARNING_CODES` is permanent within the major under P3/P6, which is why the original entry
    deferred the whole item rather than shipping a plausible set. Three tempting derivations were all
    refused: from the pinned phrase catalogue (partial by construction, and a digest that silently
    omits findings is worse than none, because the reader believes it), from the emission site (a
    refactor renames a published key), and a cap or a verbosity flag (hides findings, and the author
    with the most warnings most needs the hidden ones).
  - **One code, one remediation.** That is the rule that decides whether two sentences share a member.
    The weight-sign pair reaches the finding through `state` and through `direction` — two axes under
    P5, one edit — so one code; the five orphan fact tables likewise. A VCF pointer collision and an
    unselected element are cleared differently, so they do not.
  - **`carried` = no edit to the SPEC DIRECTORY clears it**, which deliberately makes every "re-run the
    enricher" finding *actionable*: a derived sidecar is part of the spec. Nine members, and the one to
    argue about is `verification_findings_recorded` — a disagreement with an archive that is the stale
    side often enough that nothing is owed. `_carried_vrs_warnings` is the shape this generalises; its
    docstring already said of those lines that "none of them is fixable by an authored edit at all".
  - **A registry of emission sites is the most floor-prone guard shape there is.** `test_warning_codes.py`
    asserts an **equality** in both directions — a declared code nobody emits is a key a consumer waits
    for forever, an emitted code nobody declared fails at a source walk rather than at whichever compile
    first reaches that branch — and the walked set is derived twice over: participating modules are the
    ones importing `CodedWarning`, and a return-literal builder is in scope when a two-pass closure
    shows its result reaching a channel-named local. That closure is what exempts `_check_license_gate`
    and `_check_build_coordinates` *by shape* instead of by a hand-kept list; both only ever reach
    `all_errors`, and a refusal is a different channel. Proved by removing one wrapper and watching
    both guards name the exact site.

- `@finding-loses-its-code-at-a-boundary` — **A `str` subclass keeps 80-odd call sites working and
  loses its tag at exactly two places (RM131).** `findings.CodedWarning` is a `str`, deliberately: the
  transport stays `list[str]`, so every `.extend`, every `if w not in all_warnings` de-duplication —
  the mechanism that lets one check run in both `validate_spec` and `compile_module` and publish one
  line — every `"; ".join` and every consumer already grepping a phrase went untouched. The two leaks
  are the whole cost of that choice, and both are load-bearing:
  - **A pydantic field coerces a `str` subclass to plain `str`.** Right for the published surface
    (`manifest.json` holds JSON strings, and a stored manifest must never be re-classified on read —
    which is why the derivation sits on the *write* side and not in a `Compilation` validator) and
    fatal for a caller that keeps building: `compile_module` seeds `all_warnings` from the pre-flight.
    So `validate_spec` is a thin wrapper over an internal `_validate_spec` that returns
    `(result, findings)`, and `compile_module`/`close_module` take the second. A test pins the trap
    from the other side — reading `result.warnings` back and watching `classify` refuse it — so the
    next reader meets it in a test rather than in a traceback.
  - **Any reformat returns plain prose.** Three sites prefix a table name onto a message another tier
    built (`_check_measure_shape`, `_check_binning_deprecations`, `validate_bins`'s wrapper), and an
    f-string there silently drops the code. `findings.restate` is the one route that carries it, and it
    **refuses** a plain string rather than inventing a code — the same reason `classify` refuses one:
    a catch-all bucket reproduces the silently-partial summary the item exists to remove.

  The corpus half of the guard exists because of these two: a static walk proves every *site* names a
  code, and only a run over every reference example proves every *message that arrives* still carries
  one.

  **RM378 put the same on `errors`**, and the boundary bit there too: `compile_module` and `close_module`
  return the pre-flight's errors, which pydantic has already made plain, so each passes the pre-flight's
  `errors_summary` beside them. One shape was new. A helper's `ValueError` caught by a caller that adds
  a table prefix (`validate_bins` under `_validate_table_kind`, the Catalog terms under `_check_scores`)
  met refusals with different remediations, so the catch site could not name a code without reading the
  words. The raiser names it (`findings.CodedRefusal`, still a `ValueError`) and the catch narrows to
  it, so an unrelated `ValueError` is no longer filed as a table refusal. The walk in
  `test_error_codes.py` seeds producers only from a call that IS the sentence: walking every call nested
  in an f-string made each fragment helper (`_examples`, `_build_remedy`) a producer of "uncoded" text.

- `@suppression-counts-the-overlay-not-the-effect` — **A record of a correction must be counted over
  the correction, never over what it removed (RM124 × RM131).** `suppress` was the one overlay
  operation whose effect left no trace in the build product: the row is simply absent, and a consumer
  holding the compiled bytes has no `overrides.csv` to read. The obvious record — *N rows removed* —
  breaks the rule one paragraph of `apply_overrides` already states: after `reverse_module` the derived
  table is post-overlay, so on the second lap the suppress matches nothing, and the line would say a
  number on lap 1 and vanish on lap 2 — a module disagreeing with its own round trip on
  `manifest.compilation.warnings`, a published field. Counting the *overlay's* rows says the same thing
  on both laps. Aggregated by **reason** rather than per row, which is what `reason` being a required
  column buys, and classified **actionable** rather than carried: the author owns the overlay and
  deleting the row clears it. The existing no-op test was widened from "the second lap reports nothing"
  to "the second lap reports what the first did" — emptiness was standing in for stability, and only
  the latter is the property the published field needs.

- `@uncited-literature-dropped` — **The compiler DISCARDS a literature row no study and no bin cites; `literature.csv` keeps it
  (RM79).** Two honest counters disagreed —`manifest.literature.missing_count` over the whole table,
  the `citation_existence` record over current citations — and merge-not-clobber makes that gap normal.
  The filed question (*which subject should the block describe?*) was the wrong one: both already
  publish their denominator. What nobody had decided was why a row nothing joins to is in the artifact,
  so the fix is upstream of the counting and the two agree by construction. `split_cited_literature` is
  the one rule the check and the materializer share. Three guards to keep: the check sees **every** row
  (reporting needs the full list) while everything after it sees the kept ones; an **empty** citation
  set discards nothing, since a module citing nothing cannot tell a stale sidecar from unauthored
  citations; and both citation sites count (RM47) — blind to bin `pmid`s the compiler would now
  *discard* a threshold's evidence rather than warn about it.


- `@one-normalizer-two-spellings` — **A check that compares two normalizations reports on the normalizer,
  not on the sources — so there is exactly one map (RM134 § A).** `_normalize_clin_sig` lived inside
  `clinvar_build` with one caller, and the assessment proposed a second hand-written map for PubMind
  citing `_CLIN_SIG_MAP` as the *precedent*. Two maps for one vocabulary, feeding a check whose whole
  output is "do these two normalized calls agree": a drift makes it report `discordant` on our own
  tables while both authorities agree. **But reusing the existing function unchanged was also wrong**, and
  the defect was invisible from either source alone: the map's keys are underscored because ClinVar
  underscore-encodes spaces in `CLNSIG`, PubMind writes `Uncertain significance` and `Conflicting`, and
  both fell through to `other` — against `uncertain_significance` and `conflicting` for ClinVar's own
  wording of the same two concepts. A ClinVar-only suite is green on that; a PubMind-only suite would
  have justified the second map. The repair is two things and no more: a whitespace→underscore step in
  the tokenizer, an **identity on every existing key** (asserted as an equality over the walked map, not
  spot-checked), and a bare `conflicting` key. **What was NOT done matters as much**: PubMind's
  `Benign/Likely benign` folds to `likely_benign`, the same answer ClinVar's `Benign/Likely_benign` gets
  from the severity order, even though `PUBMIND_ASSESSMENT.md` wrote it as `benign` — teaching one
  spelling a different answer from the other is the drift the single map exists to remove. The test that
  matters runs **both sources' raw tokens through the one function and names the member both must
  reach**; comparing them only to each other passes when both land on `other`. `clin_sig.py` imports
  `VALID_CLIN_SIG` and nothing else, so a runtime pass reads it without the builders' `[dev]` extra —
  which is the argument for a shared module rather than one builder importing another.
  **The same class, one level up (RM363):** a value *compared* in several places is the same hazard as a
  vocabulary mapped in several. RM356 made gene comparison case-insensitive in the PGx checks and the
  meta-table two files away still compared raw, so an `Apoe` diplotype silently lost its tier. One
  comparison per kind lives in `just_dna_format.spelling` (`COMPARISON_KEYS`, `comparison_key`,
  `ChromCell`), and the guard is an AST walk for the *site*, not a test of the function: the function
  was right both times, and what drifted was a caller that never called it.

- `@the-tier-is-a-property-of-the-subject` — **A join with two granularities needs two kinds of subject,
  or the coarse answer is reported once per fine claim (RM166).** ClinPGx's drug labels name a gene on
  87 % of rows and a variant or star allele on 15 %, so a module's PGx claim is answerable at both. The
  first version made the subject `(gene, allele, drug)` and let a gene-level label answer it: on
  `reference_examples/cyp2c19_star_alleles` that reported the EMA's *single* disagreement with four other
  agencies about clopidogrel **34 times**, once per authored star allele, none of which the label
  mentions. The verdicts were all correct and the report was still wrong, because the *subject* was
  finer than the claim being compared. The repair is not a de-duplication pass over the findings —
  that would drop the allele-tier findings that are genuinely per allele. It is to make the granularity
  a property of the **subject**: `(gene, drug)` is the gene-tier question and `(gene, allele, drug)` the
  allele-tier one, a label answers whichever it names, and the same run then reports once at the gene
  tier and seven times at the allele tier, for the seven alleles the labels actually enumerate. The
  corollary is that a label naming both answers **both** subjects — they are two questions rather than
  one asked twice, so "count each label at its finest tier only" is the other wrong repair. And an
  authored allele no label names is then neither withheld nor a finding: the gene-tier subject answers
  for it, so it is a coverage **number** (`@dont-discard-computed`), not a silence.

- `@a-ref-that-reads-as-landed-may-not-be` — **`git fetch origin <branch>` writes FETCH_HEAD and
  leaves `refs/remotes/origin/<branch>` where it was; and an empty `A..B` means either *absorbed* or
  *B does not exist*.**


  Two incidents, one in each direction, on the same day. A worker ran `git fetch origin 0.7`, then
  `git log origin/0.7`, and read the tracking ref — untouched by that form of fetch — as proof that
  nine fixes it had pushed were missing from a branch that already carried them; it nearly re-opened a
  PR for landed work. The coordinator ran `git diff --stat 0.7..origin/rm166-axis-labels`, got nothing,
  and read it as fully absorbed; the branch had never been pushed, and an empty range against a
  nonexistent ref is byte-identical to an empty range against an identical one.

  The two cheap guards: **`git ls-remote origin <branch>`** reads what the remote actually holds
  without touching any local ref, and **`git rev-parse --verify <ref>`** before trusting a range says
  whether the far side exists at all. A bare `git fetch origin` does update the tracking refs; the
  single-branch form is the one that does not.

  **The half worth carrying beyond git** is what happened next: both sides proposed a repair before
  establishing the defect it was for — a `git update-ref` for a ref that was not stuck, and a narrowed
  `remote.origin.fetch` refspec for a repo whose refspec turned out to be the plain wildcard. One
  `git config --get-all` and one `git ls-remote` settled both, and neither would have been needed if
  either of us had run them before explaining. That is `@argue-from-incidents-not-mechanisms` arriving
  in a place with no code in it.

- `@a-lane-local-vocabulary-may-not-shadow-a-schema-one` — **Two closed sets with the same name and
  different members is a wrong answer waiting for the first module that imports both (RM166).** The
  drug-label check shipped a `VALID_AUTHORED_POSITION` holding `{opposed, unplaced, unchecked, absent,
  no_label}` while `just_dna_format.vocab.VALID_AUTHORED_POSITION` holds `{matches_all, matches_some,
  matches_none, absent, unchecked}` — the clinical-significance concordance axis. Nothing broke,
  because one test file imported one and another the other, which is exactly what makes it dangerous:
  the collision is invisible until a third caller imports both and the later `from … import` wins
  silently. `absent` and `unchecked` are members of *both*, so even a spot-check passes. A lane-local
  vocabulary carries the lane's prefix — `VALID_LABEL_POSITION`, `VALID_LABEL_ACTION`, beside the
  `VALID_LABEL_CONCORDANCE` that was already distinct from `VALID_AUTHORITY_CONCORDANCE`. **The related
  half is that a reason map only a test reads is a map nothing speaks**: the same review found
  `_CONCORDANCE_SENTENCES`/`_POSITION_SENTENCES` referenced by the test file alone, so the equality
  guard passed while every reader still met the bare token `single` with no statement of what it
  claims. The repair is to publish the arms a run reached, aggregated by arm, in the record and in the
  CLI — bounded by the vocabularies rather than by the module's size.

- `@a-shared-separator-constant-is-not-a-sources-separator` — **`vocab.MULTI_SEP` splits on `,;|`, and a
  source that uses one of the three writes the other two as data (RM166).** ClinPGx's drug labels
  separate `Genes` / `Chemicals` / `Variants/Haplotypes` with `;` only. Splitting on the shared constant
  cuts `DPYD c.1129-5923C>G, c.1236G>A (HapB3)` — one haplotype named by two variants — into two names
  that match nothing, and `Ascorbic acid (vitamin C), combinations` into two chemicals. It also inflates
  the token count from the 601 the file states to 604, which is how the miscount reaches a design
  document rather than a traceback: nothing errors, the numbers are merely three too high and three real
  names have gone missing. `MULTI_SEP` is the *authored* DSL's rule for a multi-valued CSV cell and is
  right there; a source's own separator is a fact about that source, measured from its payload, and it
  belongs beside the reader with the counter-example written down.

## PAR loci and contig ploidy

- `@y-not-haploid` — **`chrom=Y` is NOT "never diploid" — PAR1 and PAR2 are diploid in every karyotype.**
  `vrs.in_pseudoautosomal_region` is three-valued and `vrs.PAR_GRCh38` holds the intervals; they are
  assembly constants of the same class as `REFGET_GRCh38`, not an un-injected reference.

- `@par-one-place` — **A PAR locus is ONE place on two contigs, and the enricher records the X spelling (RM32, shipped).**
  `vrs.par_partner` maps a PAR locus to its twin by **index-matched offset** — PAR1 at 0, PAR2 at
  98,813,480 — so never compare "the same base on X and Y": that passes PAR1 and silently fails PAR2,
  where `rs184115031` is X:155773979 **and** Y:56960499. `enrich.select_par_representative` keeps X and
  reports the twin; `--keep-par-twin` keeps both. Five things not to redo:
  - **The place-identity direction is closed by probe, not by opinion.** ClinGen's Allele Registry mints
    **two** CA ids per PAR base (`CA254919`/`CA254920` for `rs137852556`), so `ResolutionRow.caid`
    cannot carry a place and no upstream mints one. A `place_key` column was rejected too — the relation
    is derivable, so a column would restate what the data determines (the `requires_phase` argument).
  - **Selecting X follows the SOURCES, which is why it is legal** (P2). ClinVar has 0 PAR records on Y
    (of 677 Y records), gnomAD v4 excludes the Y PAR (X PAR1 640000-641500 → 880 variants, Y → 0), and
    the Registry's Y record is a bare dbSNP xref. Only Ensembl/dbSNP reports both. The old objection
    ("it encodes the consumer's analysis set") was checked against data and failed.
  - **The verdict is PER LOCUS — `XG` and `SPRY3` straddle a boundary** (XG out of PAR1 at 2,781,479,
    SPRY3 into PAR2 at 155,701,383), so anything gene- or module-scoped is wrong for half of either.
    `reference_examples/par_boundary/` is that case, and its round trip is a fixed point on all three
    signatures — which is why an enricher flag is legal where a `--par` compiler flag is P7-illegal.
  - **Position agreement is necessary, never sufficient.** A twin is dropped only when the partner
    position carries the same `ref`/`alts`; partner coordinates say "same place", not "same variant".
  - **Two non-problems, checked:** `studies.csv` is rsID-keyed so both rows always inherited the
    citation, and `_check_contig_ploidy` only branches on `{MT, Y}` so selecting X makes it quiet rather
    than wrong. It stays, for hand-authored and `--keep-par-twin` modules.

- `@gnomad-no-y-par` — **gnomAD does not cover the Y PAR, and an absence there is not a fact.** `frequencies.csv` wrote
  `status="not_found"` for it — an absence nobody established. `gnomad.covers_locus` (the source
  convention, so enricher-only; the PAR *geometry* stays in `vrs`) gates it, such a locus is not queried
  at all, and the outcome is **`not_covered`** — a third `VALID_FREQUENCY_STATUS` member, distinct from
  `unchecked` (this codebase's word for a question never *put*). It is deliberately outside the `strict`
  gate: a locus the source cannot cover is perfectly reproducible, and refusing would make a PAR module
  uncompilable for a reason no authored edit could fix.

## Binning bounds, citations and literature

- `@bin-grounding` — **A bin boundary is the most interpretive claim the format carries and it has nowhere to cite —
  a SCHEMA limit, not a tier limit (S19/RM47, 0.5.4).** `studies.csv` names a variant (`rsid`, or
  `chrom`+`start`) and a `repeat_alleles.csv` row is keyed `(gene, repeat_unit)`, so nothing can point at
  it: `reference_examples/htt_repeat_expansion` compiles green under `--strict` asserting where
  Huntington disease becomes fully penetrant — 26/27, 35/36, 39/40 — with no citation anywhere, and its
  README said *"a module making a novel claim should carry its evidence"*, advice the schema gave the
  author no way to take. Probing narrowed it in **both** directions and both corrections matter:
  `heteroplasmy.csv` is *not* affected (its optional `rsid`/`chrom`/`start` columns, 0.5.1, give a row
  an identity a study row names exactly — `reference_examples/mt_heteroplasmy` does it), and
  `studies.csv` is **not rejected** in a variants-free module (it loads, validates and materializes
  `studies.parquet`), so a binning or PGx module can cite its literature today; the row simply grounds
  the *module* rather than the bound. What ships is `_check_binning_grounding`: warns in **both** modes
  when a binning table states thresholds and the module records no study rows, message split on whether
  the rows *could* be pointed at — derived from the model (`variant_key is None`), never from the table
  name. One comment was load-bearing and false — `validate_spec`'s exemption was justified as "the 0.4
  tables carry their own evidence (e.g. `evidence_level`)", true of two of the nine kinds; the real
  reason is that for a gene-keyed table the requirement would be **unsatisfiable** rather than merely
  unmet.

- `@rm47-bin-cites` — **RM47 SHIPPED in 0.6 — the row cites, the citation table describes.** That sentence is the whole
  design and it is what stops `StudyRow`'s column set (population, `p_value_num`, `effect_size`,
  `provenance_quote`) migrating onto a citing row one column at a time. **RM132 reached the same rule
  for `pharm_variants.csv` in 0.7** under the generalization worth stating once: *a row cites when its
  claim is finer-grained than `studies.csv`'s key.* `provenance_quote` did not follow there either,
  and the entry says so rather than leaving it implied — the consequence being that a citing row with
  no quote column contributes a denominator of **zero** to the quote-counter check rather than being
  skipped, or a literature row reachable only from such a row reads as cited by nothing. Two additive halves:
  `MeasureBinRow.pmid`, one optional column on the base reaching all four kinds; and `StudyRow`'s
  subject requirement **relaxed to nothing** (`REQUIRED_ANY_OF = ()`), so the paper behind a threshold
  is described without inventing a bare `chrom=4` for HTT — widening an either-or rule only makes
  previously-*invalid* rows valid, so no published module breaks. Six things not to redo:
  - **`StudyRow.variant_key` is `str | None` now.** `derive_variant_key(None, None, None, None)`
    returns the string `"None:None:None"`, which looks like an identity and names nothing; the property
    short-circuits instead, and the orphan half of `_cross_validate_studies` skips such a row (it
    references nothing, so it cannot reference something missing). The dedup key `(None, pmid)` still
    catches two subject-less rows citing one paper, deliberately.
  - **The same-release obligation was the reason the item was filed, and it is two call sites.**
    `_cross_check_literature` reads bin pointers alongside `studies.csv` — blind to them, every
    threshold-grounding citation reads as a stale orphan — and so does `enrich_literature`. Shipping
    the column without both would be evidence the format never checks, which is worse than the gap.
  - **The enricher reaches the citing rows through PUBLIC compiler symbols.** Importing
    `_BINNING_TABLE_KINDS` or keeping a second list of the kinds in the enricher is the RM40/RM41
    shape, and the copy goes stale on the next kind. RM47 shipped this as
    `load_binning_rows`/`binning_citations`; **RM132 generalized it in 0.7** to
    `load_citing_rows`/`table_citations` over a **derived** `_CITING_TABLE_KINDS` — every `TABLE_KINDS`
    model declaring a `pmid` — which is what turns the discipline into a structure. The old pair stays
    and stays narrow: a caller asking for the binning kinds is asking about thresholds. A test walks
    `enricher/literature.py` with `ast` and asserts no citing CSV name appears in a string constant
    there, which is how "no second roster" is enforced rather than remembered.
  - **Grounding is counted per ROW, off the row — and a variant identity is NOT one of the ways
    (D1-3, 0.6).** `_check_binning_grounding` subtracts bins carrying a `pmid`, full stop; the gate
    ("no study rows at all") is unchanged, so a module with a `studies.csv` is not newly nagged. It
    also subtracted bins carrying a variant identity, on the reasoning that a study row can name that
    variant back — inside a branch whose own first line has established the module records **no** study
    rows, so the citation clearing the bin was one that does not exist. The visible cost: a
    `heteroplasmy.csv` module stating four thresholds and citing nothing was green and silent while the
    identical thresholds on `repeat_alleles.csv` were reported, which is S19 reopened for the one
    binning kind a real MELAS/NARP module uses. Identity survives as the reason that kind is offered a
    **second remedy** (a study row really can point at those bins), never as a reason to say nothing.
    Generalize it: when an exemption cites another record as the thing that makes a row acceptable,
    check whether the branch it sits in has already ruled that record out.
  - **The rejected repairs, so they are not re-proposed:** a packed `subject_key` on `StudyRow`
    (multicolumn keying, never a tuple — and it can drift from the columns it restates); key columns on
    `StudyRow` *instead of* a bin pointer (grounds at *table* granularity, so it still cannot say why
    36 — only the subject-relaxation half was adopted); and `bin_evidence.csv` (its join key **is the
    thresholds, and they are floats**, so re-authoring `40` as `40.0` orphans the evidence silently).
  - **`reference_examples/htt_repeat_expansion` stays uncited.** The example exists to show what the
    warning looks like, and grounding it would move its signatures for nothing.

- `@dense-bin-boundary` — **A shared bin endpoint is a BOUNDARY under continuous tiling, and the higher bin owns it** — the
  lookup rule is *the row with the greatest `measure_min ≤ x`*. So the overlap test is `lo < prev_hi`
  there and stays `lo <= prev_hi` under quantised tiling, where two grid bins sharing an endpoint
  really do both claim that value.
  **Since 0.6 the rule keys on the group's effective `measure_tiling`, not on the kind** — see
  `@measure-tiling` — so a `copy_number` table declaring itself continuous tiles like a fraction, and
  `_DENSE_KINDS`/`_CONTINUOUS_GAP_KINDS`/`_INTEGER_KINDS` survive only as the inputs that build the
  per-kind *default*. The old wording said "on a dense measure" and named the kind set, which is where
  a reader would now look for a rule that has moved.
  `measure_max` is inclusive on **every** kind: half-open for continuous kinds only was the other
  candidate and lost on authorship, which is the charter's gate — it makes one column's meaning depend
  on `measure_kind` (P5), the number in the cell is then not in the bin, and a closed top bin can no
  longer reach a bounded domain's top value (AF `1.0` is homoplasmy, and real). Both spellings produce
  identical authored bytes in the interior and need the same predicate. Also: two bins sharing a
  **lower** bound refuse on any kind — the tie-break has nothing to order — which is reachable only as
  a sharp `[0.1, 0.1]` beside a range starting there.

- `@measure-tiling` — **How the axis is divided is a different question from what is measured, and the tiling rules read the
  first (RM55, 0.6).** VCF 4.4 §7.2 made `CN` non-integral and §3 types `RUC` as a Float, so a copy
  number of 2.4 matched **no bin at all**, silently, `--strict` included — and the half nobody had
  written down is that the schema also **refused the tiling that would fix it**, since a shared
  endpoint on those kinds was an overlap error. The roadmap entry's fix ("a parallel float column
  beside the integer one") named a column that mostly does not exist: `measure_min`/`measure_max` have
  been `float | None` since 0.4, so `measure_min=2.5` always loaded and was simply never answered.
  What shipped:
  - **`measure_tiling`, `{quantised, continuous}`, optional, on the binning base.** A sixth
    `measure_kind` was refused under P5 — kind is *what*, tiling is *how divided*, and folding them is
    a product rather than a sum (`copy_number_continuous`, then `activity_score_quantised`).
  - **Absent means the kind's default, never a value** (`DEFAULT_MEASURE_TILING`, derived from the
    three kind sets): `copy_number`/`repeat_count` → quantised, `allele_fraction`/`prs_percentile` →
    continuous, `activity_score` → **neither**. That is what keeps it additive — no reference
    example's `content_signature` moved, and only the five modules carrying a binning table moved
    `artifact.digest`.
  - **The inference fires only against a `quantised` default, and the proposal said "whatever its
    kind's default says".** That is the one place the build departed from the decided design, and the
    corpus is why: `activity_score` is fractional by nature (`cyp2d6_structural` bins at
    0.25/0.5/1.25/2.25) and its `None` asserts *nothing* about the grid — it reports no interior hole
    precisely because the score is summed onto a grid whose step the schema does not know. Reading it
    as continuous produced three "coverage gap" warnings for intervals no activity score can land in.
    The rule is **the data contradicts the reading**, not *the data is fractional*: only `quantised`
    states a grid for a fraction to falsify. The proposal's own requirement that `activity_score`
    keep its third behaviour *exactly* is the half that was kept.
  - **The inference runs one way and announces itself.** Fractional-ness contradicts a stated grid;
    integer-ness contradicts nothing, since `[0,1] [2,3]` is what a continuous measure looks like when
    its author has only seen whole-number data — which is why deriving the tiling with *no* column was
    refused. An explicit `quantised` beside a fractional value **stands** and warns.
  - **It reads BOUNDS ONLY, and "the modifier is a copy number too, so surely it counts" is the
    obvious wrong repair — it was in the first cut and review caught it.** `modifier_gene` + the
    modifier dosage are *group-key* columns: they say which table you are in, not where a point sits
    on the axis being tiled. Letting the dosage vote produced a **legality flip** (one identical pair
    of SMN1 bins refused at `modifier_copy_number=2.0` and accepted at `2.5`, driven by an unrelated
    column) and **invented coverage gaps** on genuinely integral bounds — the same false-positive
    class `activity_score` is protected from, arriving through a different door. Generalize it:
    *before feeding a number to an inference about an axis, ask whether the number is on that axis.*
  - **`quantised`'s step is hardcoded to 1 and nothing can state another.** Right for
    `copy_number`/`repeat_count`, the only kinds it defaults to; a limit elsewhere — declaring it on
    `allele_fraction`'s `[0, 1]` switches interior gap reporting *off* rather than tightening it,
    since no hole can exceed 1. Loud whenever a bound is fractional (the contradiction warning),
    silent when they are integral. A `measure_step` column would close it and is a full-cost authored
    column nobody has asked for, so it waits for the demand that would fix its shape. Documented on
    the field description an author actually reads, not only here.
  - **The group key's *rendering* is normalized (`format_group_key`).** Re-keying onto the coalesced
    float would have turned every published `…for key ('SMN1', 'SMN2', 2, None)` into `2.0` on a
    module nobody edited, and those strings are copied into `manifest.compilation.warnings`
    (`@warning-text-is-api`). An integral float renders as an integer, so the coalesce is invisible to
    a reader who never writes the new column. Grouping was never affected — `2 == 2.0` and they hash
    equal — so this is a rendering rule and nothing else.
  - **Two rows of one group declaring different tilings is an error**; a blank cell beside a declared
    one is absence, not disagreement (`None` is never a value).
  - **`modifier_copy_number` beside `modifier_cn`**, the one genuine `int`. Read through
    `effective_modifier_copy_number`, which uses **`is not None`, not `or`** — SMN2 = 0 copies is a
    real dosage and a truthiness fallback reads it as unset. Both set is an **error**, not a
    precedence rule (the `vrs_id` desync shape). `_KEY_FIELDS` keys on the **effective** value, which
    is what answers the RM81 objection: a coalesced value is one spelling by the time grouping and
    dedup see it, so the key never holds the ambiguity. Both grouping sites read `_KEY_FIELDS` with
    `getattr`, which resolves the property; the third read site is message text and now filters to
    names that are real columns, because telling an author to look at
    `effective_modifier_copy_number` is a finding no edit clears.
  - **`modifier_cn` is deprecated warn-only, once per table**, naming its replacement — the 0.6
    cadence amendment's actionability condition — so 1.0 inherits a **removal**, not a retype.
  - **The 0.6 RM55 warning became conditional**: it fires per kind only where a group still reads as a
    grid, because its central claim ("green and silently unanswerable at every one of its own
    boundaries") stops being true of a continuous table. `FRACTIONAL_MEASURE_PHRASE` stays
    byte-identical — a warning's text is an API — and only the sentence around it changed. It still
    does not escalate under `strict`, but for a *different* reason than before: a genuinely quantised
    catalog count is correct, so refusing would refuse a correct module over a property of its
    source's type.

- `@citation-existence` — **Existence vs retrievability for citations.** A paywall hides the *fulltext*, never the PubMed
  record — `exists` is answered for paywalled work. The real gaps, both now covered: citations PubMed
  does not index at all (preprints/books/datasets → **Crossref**, checking the *authored* DOI, since
  the derived one exists by construction) and quote-checking for paywalled papers (→ the **abstract**,
  which Europe PMC serves for non-OA records in the same response). `quote_source` records how far the
  search reached because a hit and a miss are not symmetric — an abstract miss is not a verdict.
  Google Scholar is rejected, not deferred: no API, and automated querying violates its terms.

- `@existence-not-identity` — **Existence is not identity — a lookup that answers "does this exist" must say *what* it found (S12,
  0.5.4).** PMIDs are densely allocated, so a recalled or invented 8-digit number is usually a real record
  for a different paper, and `pmid_exists=True` could never catch a fabricated citation; the surrounding
  docs treated existence as the guard, and a consumer's skill had to retract a rule its surface could not
  enforce. `CitationHint` carries `title`/`journal`/`year`/`first_author` from the same `esummary`
  response, via public `literature.bibliographic()` (two tiers read it — the RM41 lesson), with `None` for
  a field the record lacks and a `year` taken only from a leading four digits. No title column on
  `LiteratureRow`: that table records what was *checked*, not bibliography. Generalize it: when a check
  answers a yes/no about an identifier, ask whether "yes" could be true of the wrong thing.

- `@absence-is-weighted-by-the-base-rate` — **Two readings of one absence are not automatically equal — measure which
  one is likely, and word the message for it (RM163, 0.7).** `@rsid-absent-two-readings` names typo and
  withdrawal side by side and asserts neither, and that is right *for dbSNP*, whose id space is densely
  assigned and whose merges are a frequent real event. The first draft of the PGS Catalog check copied the
  rule across on the symmetry and was wrong: the Catalog holds ~6,982 scores across a range reaching
  ~PGS019960, and a random sample of 40 well-formed in-range accessions came back **12 assigned, 28 empty**.
  So an unrecognised `pgs_id` is overwhelmingly one that was never issued, the Catalog publishes **no
  supersession field at all**, and naming withdrawal as a co-equal reading would send an author looking for a
  retirement notice that almost certainly does not exist. The message states the absence, names the typo
  reading first, mentions withdrawal as the rarer one, and says the source cannot separate them. The rule to
  carry: *both readings named* is the floor, and which one leads is a measurement, not a symmetry. The
  sparsity itself stays qualitative in the message — computing it live would spend a request per run and put
  a moving number into prose (`@no-rerun-with-counts`' cousin).

- `@a-hosts-terms-are-not-its-contents-terms` — **When a service hosts works licensed by other people, one `SourceTerms`
  constant for the service is a false claim — write the floor and let each record override it (RM163, 0.7).**
  `license` on a PGS Catalog score record is a field on the *score*, not a property of the Catalog. Over the
  first 250 of the corpus: most carry the generic *"used in accordance with any licensing restrictions set by
  the authors"* sentence, a handful are *"freely available to the academic community for research use"* —
  academic-use-only, which `licensing.py`'s own comments already classify as barring redistribution outright —
  and a couple are CC0 1.0. A single `PGS_TERMS` row would therefore have been wrong for a measured minority
  **in the permissive direction**, which is the direction that matters, so a module carrying an
  academic-use-only score would have compiled claiming terms nobody granted. The shape: `PGS_TERMS` is the
  floor (`GWAS_CATALOG_TERMS`' shape, every gating axis `None`), and the pass writes one further `SourceRow`
  per score under `source=pgs_catalog:PGS000013` carrying that score's licence string **verbatim in
  `notice`** and hashed into `license_sha256`, with a short *name* in `license` (`CC0-1.0`,
  `Academic research use only`, or null for the generic sentence) — the compiler compares that column
  against the module's declared licence by equality, and a 250-character sentence there would put a
  paragraph into `manifest.sources.licenses` and into a warning the author cannot act on. All of them sit at the `annotation` layer, because that is the only layer
  `taints_commercial_use` reads and the whole point is that the restrictive ones gate; the namespaced `source`
  costs nothing because `PgsRow` has no `source` column to join and the annotation layer is structurally
  exempt from the orphan check (`@orphan-check-exempt`). Same shape as `@per-article-terms` and as the
  SpliceAI note inside `GNOMAD_TERMS`; the generalization is *ask whether the service owns what it serves*.
  A licence string the classifier has not read is unknown on all three axes **and logged** — unknown is not
  permission, and a silent default would hide the day the Catalog starts publishing a fourth class.

- `@two-vocabularies-that-do-not-meet-withhold` — **Comparing an authored value against a source's requires a mapping,
  and where the mapping is partial the difference is withheld rather than reported (RM163, 0.7).**
  `VALID_TRAINING_ANCESTRY` is 1000G superpopulations plus `multi`; the PGS Catalog's `ancestry_distribution`
  adds `NR` (not reported), `ASN`, `GME` and `OTH`, which no member of the format's vocabulary covers. Five map
  straight across and the two multi-ancestry categories both land on `multi`, so a naive comparison looks
  clean — and then reports an authored `AFR` as absent from a distribution whose unmapped `NR` stratum may be
  exactly it. The rule: compute the mapped set **and** the unmappable one, and when an authored code is
  missing from the first while the second is non-empty, withhold. Two more decisions ride with it and both
  are about not manufacturing a finding: only the `dev` and `eval` stages are compared (`gwas` is the
  discovery study's ancestry, and folding it in widens the published set until nothing can disagree —
  `@tautology-zero`), and the comparison is one-directional, since an authored cell *narrower* than the
  published set is a curation decision rather than drift. The free-text half has the same shape one grain
  finer: `training_cohort` agrees on any non-structural word, and words describing *what* a cohort is
  (`cohort`, `study`, `project`) are dropped from the match because they hit every record — a token that
  matches by accident is a clean bill nobody earned. **And a category can be nameable and still
  unenumerable**: `MAE`/`MAO` (multi-ancestry excluding / including European) are *bags* of
  superpopulations the source did not break down, so they answer `multi` in the positive direction and
  block a negative in the other — without that split, `MAO` reported a false drift against an authored
  `EUR`, a population it includes by definition. Keep the two halves apart: a category with no member is
  a different fact from one whose members cannot be listed, and folding them loses the positive answer.

- `@a-cell-key-carries-the-value-when-two-rows-may-state-two-claims` — **A per-cell dedupe keyed on
  (subject, field) drops a second, differing claim silently, and row order decides which survives
  (RM163, 0.7).** `PgsRow` is keyed `(pgs_id, trait_efo_id)`, so one accession legitimately appears on
  two rows — a pleiotropic score reported against two traits — and a curator who corrected
  `training_ancestry` on one of them leaves two *different* claims under one accession. The drift
  check's dedupe existed for a real reason (counting one claim twice inflates both halves of the
  attestation), and keying it on the pair alone turned that into "whichever row the loader reached
  first wins". The fix is one word wide: put the authored **value** in the key, so identical claims
  still collapse and differing ones are both put. Generalize it: whenever a check dedupes per cell, ask
  what the row key is — if the row key is wider than the cell key, two rows can disagree under one
  cell, and the dedupe is quietly picking a winner (`@filter-before-the-group-picks-a-winner` one grain
  finer).

- `@one-registrys-outage-may-not-speak-for-another` — **A pass that asks several sources must not let one
  source's failure write a skip against the others (RM163, 0.7).** `check-identifiers` puts questions to
  four registries and writes one `VerificationRecord` per check, and the command's failure path maps a
  raised `IdentifierUnavailable` onto **every** record. So the fourth registry raising would have
  stamped `unreachable` against `trait_currency` and `gene_symbol_currency` for services that answered
  perfectly well — a false record on precisely the run a reader most needs an accurate one. The PGS leg
  records `(reason, sentence)` on the report instead and only its own two records read it, keeping
  whatever was answered before the failure rather than discarding it. Two ordering consequences follow
  and both are deliberate: the raising legs run **first**, so an OLS4 outage aborts before the
  non-raising leg spends requests and writes a licence table the run is about to throw away; and a
  calling form that cannot reach a roster at all records `unsupported`, not `nothing_to_check` — "no row
  carries a `pgs_id`" asserts a fact about the module that a `variants=` call never established.

- `@quote-attestation` — **A quote is an ATTESTATION, which is a sharper refusal than a spent comparison (S11, 0.5.4).**
  `provenance_quote`/`provenance_regex` were missing from `hints.REDUNDANCY_BEARING` although
  `literature._study_quote_found` compares both against the fulltext — exactly the drift that map's
  docstring predicts. Both are registered now, **plus** a fifth `REFUSAL_REASONS` member,
  `attestation_bearing` (`hints.ATTESTATION_BEARING`): filling `doi` from the registry that checks it makes
  a Class-2 comparison *vacuous*, while extracting a passage from a fulltext a tool just fetched states
  something **false**. The registration is additive, not instead — a provider consulting either map must
  reach a refusal. And the consequence, now in ENRICHER.md: once a machine has retrieved the text,
  `quotes_found` shows the quote **pairs with the PMID**, not that a human read the paper.

- `@pmid-vs-pmcid` — **PubMed and PubMed Central ids are one letter apart, and the outcome turned on a space (RM50,
  0.6).** `PMID_PATTERN` is `\b(\d{1,8})\b`, so `PMC3110566` → `[]` (no word boundary between `C` and a
  digit) but **`PMC 3110566` → `['3110566']`** — a real PMID for an unrelated article, since PMIDs are
  densely allocated (the S12 class). One spelling was refused with a message that never said "PMCID";
  the other was accepted as a confident citation of the wrong paper. Four parts, all diagnosis:
  - **`spec.PMCID_PATTERN` / `extract_pmcids`** name the PMC context in any spacing (`PMC3110566`,
    `PMC 3110566`, `PMC-3110566`, `pmcid: 3110566`), `extract_pmids` declines the digits inside one,
    and `validate_pmid_cell` — shared by `StudyRow.pmid` and `MeasureBinRow.pmid` — **names the id it
    saw**. Narrow by construction: `21551363; PMC3110566` still yields the real PMID and is accepted,
    so only a cell whose sole numeric content is a PMC id refuses.
  - **`literature._pmcid_conflicts`** catches what the schema cannot see (`21551363 (PMC3110567)` has a
    real PubMed id, so nothing refuses it) — the `_doi_conflicts` shape, free from the `articleids`
    block, `strict` refusing.
  - **PMCID → PMID is a REPORTING lookup** (`hint citation --pmcid`, `PmcIdConverterClient`): the id
    comes back as an advisory with `refusal="redundancy_bearing"`, because filling `pmid` from NCBI
    would make `LiteratureRow.exists` compare NCBI with itself. `pmid` is registered in
    `hints.REDUNDANCY_BEARING` and `lookup._REFUSAL_BY_COLUMN` for exactly that. **Four converter
    outcomes, spelled four ways** — resolved / in-PMC-with-no-pmid / not-in-PMC / never-answered — since
    collapsing the last two renders a failed request as a definite negative (S20). And it then asks
    PubMed *which paper that is*: a converter handing back a number and stopping is S12 one registry
    over. Endpoint: `pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/` (the long-published
    `www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/` 301-redirects to it), `pmid` arrives as a JSON number.
  - **No authored `pmcid` column, and no re-key of `LiteratureRow`.** The citation id is *required*
    today and P8 bars demoting a required field within a major, so a citation with no PubMed id cannot
    become legal in 0.6 whatever column is added — the authoring half is 1.0. An optional authored
    `pmcid` is full cost for content the enricher fills free and still does not help that row.

- `@regex-timeout-process` — **A thread-based regex timeout is a trap.** `re` cannot be interrupted, threads cannot be killed, and
  the interpreter joins `ThreadPoolExecutor` threads at exit — so the obvious implementation returns
  `None` on schedule and then hangs the process on the way out. `literature.regex_matches` uses a
  killable child process. Don't "simplify" it back to a thread. **And the clock starts at the child's ready
  signal, never at `start()` (RM471):** a `join(timeout)` on the child charged its start-up to the match, which under
  `forkserver` is an interpreter importing the enricher (2 to 4 s at load 69), so a trivial pattern read as having
  exceeded its bound and a 0.25 s test of a catastrophic pattern passed without the pattern ever running.

- `@literature-writer-derived` — **The enricher's `literature.csv` writer is derived from the model.** `_FIELDNAMES` was a hand-kept
  literal and `_write_literature_csv` a per-column dict — the `SOURCES_FIELDNAMES` shape, which lost
  `redistribution` from every `sources.csv` ever written. `LiteratureRow` has no compiler-stamped
  fields, so `list(LiteratureRow.model_fields)` is exactly right, and the renderer is generic.
  Corollary the docs now state: **merge-not-clobber means a re-run does not back-fill** the new licence
  columns onto rows written before 0.6 — delete the sidecar to re-derive. RM496 gives the supplement
  flag its own merge rule. A blank leaves body misses unchecked. Cited pins can share spare places in a PMID lookup
  to record positive evidence. That evidence explains a miss and leaves it unchecked.

- `@the-tier-that-answered-is-part-of-the-answer` — **A coverage number that does not name the
  granularity it was measured at is two numbers pretending to be one (RM167).** LitVar2 indexes the
  literature at three tiers that sit beside each other as separate nodes — a position node keyed on an
  rsID, an allele node keyed on a ClinGen CAID, and a gene node — and **the tier a locus is answerable
  at is a property of the locus, not of the source**. Measured 2026-09-01: BRAF rs113488022 carries
  32,095 papers on the position node and 31,276 / 99 / 41 on its three allele nodes, three distinct
  ALTs at one codon differing by three orders of magnitude; HFE rs1800562 carries 3,053 and 2,693; and
  APOE rs429358 carries 3,945 and **328**, so 92 % of the literature at that locus is not
  allele-resolved at all. Report the allele node's count as *the* answer and APOE is understated
  twelvefold; substitute the position count and an allele-level question has been answered with a
  position-level fact, which is `@refutation-withholds` — a position-level answer **withholds**, it
  does not answer approximately. So the finding names its tier, allele-resolved / position-only /
  absent are three outcomes with `unchecked` as the algebra's fourth, and the **position-only residue**
  (papers on the position node that no allele node claims) is counted rather than discarded. Take the
  residue over the **union of every allele node at the locus**, never over the matched one alone: the
  allele nodes overlap, and BRAF's 801 is a set difference, not 32,095 − 31,416.

  **Two ways the probe of a source like this goes wrong, and both happened here.** An earlier pass read
  the trailing `##` of `litvar@rs1800562##` as a **suffix on an rsID** rather than as two empty slots
  in `litvar@<clingen_id>#<rsid>#<gene_id>`, asked only `variant/autocomplete`, and concluded the
  source had no allele tier — a confident negative about a whole tier, from one misread character and
  one endpoint. Generalize it: **an id grammar with optional slots must be read from the source's own
  flags, and a tier is absent only after the endpoint that would list it has been asked.** The second
  is that `autocomplete` is a **prefix search** — `?query=rs429358` returns `rs42935848`, a real node
  for a different variant — so `[0]` off that list answers confidently about the wrong thing
  (`@existence-not-identity`), and every id handed to a follow-up call is echoed from a listing rather
  than constructed from the grammar.

  **And the bound, which ships with the pass rather than beside it.** LitVar answers *which papers
  discuss an allele that is already identified*; it does not answer *which allele a name meant*. Those
  read as the same question and are not. Asked of the two records this workspace could not resolve —
  CIViC 1955 and 2131, four candidate alleles with registered CAIDs — it returns **no node for any of
  the four**, and `VHL P71fs` returns one node, `litvar@#7428#p.P71fsX`, 1 PMID, an unrelated paper
  that happens to write "P71fs". The reason is structural: PubTator3's export for all four source
  papers is title and abstract only, zero variant annotations, none in the PMC open-access subset, and
  the alleles live in a table inside a paywalled paper. Text mining over abstracts cannot reach a
  table. A surface that is excellent at one question and useless at the one next to it has to say so
  where a user will read it — the module docstring, the command's help, and the tier reference.

  Two smaller pins from the same probe. `variant/search/gene/GENE` serves **line-delimited Python
  `repr()`**, so `.json()` raises and the reader is `ast.literal_eval` per line — a literal parser,
  never `eval`, over a payload that is Python source. And that endpoint carries no `flag_*` at all,
  which is why the tier is derived from whichever evidence a record supplies rather than from one
  field. Also measured and worth correcting: of 588 HFE nodes, **exactly one** is the gene node
  (`litvar@#3077#`, 3,285 papers) and the other 298 of that group are `litvar@#<gene_id>#<protein>`
  text mentions — an unnormalized string a miner saw, not an identity anything should join on.

## Licensing, sources and the compile gate

- `@sidecar-name-and-place` — **A machine-written sidecar has two legal names and two legal places — never join one onto a spec
  directory by hand (RM51 + RM49, 0.6).** `just_dna_format.layout` is the single resolver, in the schema
  tier because *four* parties must agree: compiler reads, enricher writes, publisher uploads, registry
  re-splits. The licence table is `licensing.csv` (the old `sources.csv` is deprecated, warn-only,
  removed at 1.0), and any of the five sidecars may sit under `derived/`. Four things to keep straight:
  - **Write to the file you read** (`layout.sidecar_write_path`, `licensing.sidecar_path`). Writing the
    current spelling onto a module carrying the old one — or the root onto a split module — leaves two
    copies, which is the refusal below, arrived at by following the documented workflow rather than by
    misuse. This is the load-bearing half; tolerating a location on *input* alone breaks on first use.
    **The rule was stated and then not carried through to the writers** — `reverse_module` joined
    `_FACT_TABLES`' name on by hand, and that tuple carries the *deprecated* spelling because the
    parquet keeps it, so `compile → reverse → compile` emitted `sources.csv` and the recompile
    deprecation-warned on a module whose own compile was silent. `manifest.compilation.warnings` is a
    published field (RM44), so a module and its own round trip disagreed on it. Reverse is not an
    exception to the rule, it is the fresh-directory case *of* it: there is nothing to follow, so
    `sidecar_write_path` yields the preferred spelling and a round trip migrates the name — measured
    byte-identical on `artifact.digest`, `content_signature`, `resolution_signature` and
    `manifest.sources` across all eleven reference examples, because the licence table is fact-hashed.
    When a rule like this lands, grep every writer: `draft.append_rows` is the same join.
  - **Both present is an ERROR naming both paths.** No merge, no newest-wins: these tables are
    fact-hashed *and* human-overridable, so two copies are two legitimate claims and preferring one
    discards a curator's override.
  - **Only the machine-written tables move.** `variants.csv` and the table kinds have one name in one
    place; two legal homes for an authored table means a module can carry two with the ignored copy
    invisible. And **`_check_misspelled_tables` had to learn `derived/`** — tolerating a location
    without extending the guard puts a typo'd `derived/varaints.csv` exactly where the check written to
    catch it cannot see. That is also why "search any subdirectory" was refused. **It takes TWO tests
    there, and the first attempt had neither**: fuzzy-matching against `derived/`'s own smaller name set
    returns `[]` at the 0.8 cutoff for `variants.csv`, `studies.csv`, `diplotypes.csv` *and*
    `varaints.csv`, so a module with its `variants.csv` under `derived/` compiled **green with zero
    warnings and zero variant rows** while another table kept it legal — the S16 silent-success shape,
    re-opened as the price of the convenience. An authored name there is an **exact match against the
    wrong name set**, which is sharper than any fuzzy test and is reported as *misplaced*; everything
    else is fuzzy-matched against the **full** known set. The *acceptance* set stays the smaller one,
    which is what keeps unknown files tolerated and keeps the mirror case (a sidecar at the spec root,
    legal) silent. The old test passed only because its fixture was variants-only, so the module was
    refused for carrying no table at all and the guard's silence was invisible — when a guard's test
    kills the module by another route, it is testing the other route.
  - **The outputs did not move**: still `sources.parquet`, still `manifest.sources`, both major-only
    renames. The 0.x tail reads `licensing.csv` → `sources.parquet` → `manifest.sources`, knowingly.
    Neither the name nor the location enters any identity — measured on all eleven reference examples.
  - **Either spelling is a key (S96, RM224).** `SIDECAR_SPELLINGS` is keyed on the table key —
    `sources.csv`, the spelling the parquet and the manifest keep — and from the alias's landing on
    2026-08-12 until this fix `sidecar_spellings("licensing.csv")` answered the one-tuple of a table it had never heard of, so
    `sidecar_write_path(spec_dir, "licensing.csv")` on a module carrying `sources.csv` created the
    preferred copy beside the deprecated one: the collision the function's own docstring says it
    prevents, reached by a caller holding a tar member named `derived/licensing.csv`. A consumer with
    bytes has the *filename*, never the key, and a map keyed on one spelling answers the other as
    unknown — a plausible path rather than an exception, which fails quietly in both directions (their
    read-side diff looked for the preferred name, found nothing, and reported no rows leaving the
    table). `sidecar_key` reads the map backwards, derived rather than written, and every helper
    normalises through it, so the fix is one line and reaches every caller; the test walks the map.
    The refusal-of-a-filename alternative was not taken: the helper is most useful exactly where a
    caller has bytes and a name.
  RM51 estimated five enricher write sites; there were **nine**, which is why `record_source_terms` and
  `merge_sources_file` take the **spec directory** now. A count of call sites is exactly the thing that
  goes stale; routing them through one function is the durable form.

- `@licensing-as-data` — **Licensing lives as DATA in the licence table, never as a table in the compiler.** A source→licence map
  in `just_dna_compiler` would give it a source convention (Principle 2, tightened in 0.5) and an
  un-injected reference — and it goes stale (both halves of one did inside 0.5). The enricher reads the
  terms from the bytes it downloaded and pins them with `license_sha256`. Three rules the tests pin,
  don't "simplify" any of them: **only the `annotation` layer taints** (a coordinate is a fact Ensembl
  reports identically, so marking it viral is a false positive); **most-restrictive-wins module-wide**
  (a permissive source can't launder a restricted one); and **`None` ≠ `False`** on
  `share_alike`/`commercial_use` (unknown terms are undetermined, never permitted).

- `@write-the-sourcerow` — **A pass that consults a source must WRITE its `SourceRow` — use `licensing.record_source_terms`.**
  Building the row is half the job; the compile gate and `manifest.sources` read `sources.csv` and
  nothing else, so a row that is only returned is a source the module cannot account for. `clingen.py`
  returned one and never wrote it — permissive terms (CC0) made it look harmless, but CC0 still asks
  for attribution and the table exists to carry it — and then `enrich`/`frequencies`/`gene_metrics`
  turned out to write nothing at all, which is why `VALID_SOURCE_LAYERS` had reserved members no file
  ever carried. `record_source_terms(names, layer, path, error=…)` maps source names → terms → rows and
  does the load-merge-write (over `merge_sources_file`) in one place; don't grow a private copy.
  Corollary: **a fact-layer row cannot taint a module**, so what it carries is *attribution*, which is
  as much the table's purpose as the prohibitions are.

  **The converse, and it is not symmetric: a pass that CONTRIBUTES NOTHING must write no row (S77,
  RM142).** `sources.csv` travels to the registry and means *this module uses this source*, so a row
  from a pass that looked and found nothing is a false statement in a published artifact — and it fires
  `declared_license_disagrees` against a module whose licence never met that source's, sending an author
  to adjudicate a conflict that does not exist. Two agents were measured doing that. **The compiler
  cannot catch it**: `_source_checks`'s orphan warning exempts the `annotation` layer by design (RM46),
  because that is where an author is told to declare a hand-read source. So the guard belongs in the
  pass, and the shape is already there in four of the five — `{row.source for row in out}` records
  nothing when `out` is empty. `clingen.py` built a fixed row and wrote it unconditionally. Key it on
  **what this run covered**: the table's contents include what an earlier run already recorded, and
  `not missing` inverts it — that would drop a real obligation from any module carrying one uncurated
  gene beside a curated one.

  **The data table makes the same claim one file over, and seven writers made it about nothing
  (RM370).** A header-only `clin_sig_concordance.csv` beside a module with no `clin_sig` cell says
  *this module carries a concordance record*, and the 0.8 reference examples shipped three such pairs;
  `frequencies.csv` and `clinical_assertions.csv` (every row off-build), `gene_metrics.csv` and `gene_validity.csv` (no gene) and `literature.csv` (DOI-only
  citations) did the same. The rule lives in **one predicate in front of every writer**,
  `layout.nothing_to_write(path, rows)`: zero rows and no file there writes nothing, and the licence
  row, which lands only inside the table's commit, goes with it. The tempting stronger reading, *zero
  rows never overwrites a file*, was refused: zero rows over an existing table is an answer — the
  concordance record clearing a subject nobody contests any more, a merge pass pruning a deleted
  variant's rows — and a run that could not ask already keeps its file by never reaching the writer
  (`@rederive-never-shortens`). Two empty tables are still written, and each says why where it is
  written: `resolution.csv`, because every pass after `enrich` refuses without it (so dropping it turned
  *enrich placed nothing* into *run enrich first*, a code review caught it), and a concordance record an
  overlay answers, because its emptiness is RM117's vindication signal. Two guards keep it a rule rather
  than a habit: a run per
  `DERIVED_PRODUCERS` entry on a module that gives it nothing to answer, and an AST walk over every
  enricher CSV writer.

  **A second surface of an already-declared source may not claim the lane's row either (RM166).**
  `merge_sources_csv` keys on `(source, layer)` and takes the row already there, so `clinpgx`/`annotation`
  is one slot with one occupant. `clinpgx check` and `draft-clinpgx` own it, and its `dataset` is
  load-bearing rather than decorative: the evidence-level check's tautology guard compares that recorded
  label against the *annotation* snapshot's. A drug-label pass writing `clinpgx_drug_labels_<date>` into
  it would put one archive's release date on another archive's rows and silently disable a shipped check
  — `@two-surfaces-two-denominators` arriving in `sources.csv`. Nor is another layer the way out: only
  `annotation` and `literature` are exempt from the compiler's orphan check, so any other spelling warns
  `source_row_unused` on every module that runs the pass. The check writes no row, which is also what the
  converse above already required of it, and the module docstring says so where a reader would look.

  **A run that answered every row retires the row no committed row names (RM383, 2026-11-05).** The
  converse above, at the other end of a module's life: `mt_common_deletion`'s point variants moved from
  ClinVar's back-fill to the split Ensembl snapshot's under `--rederive`, and `clinvar,resolution` stayed
  in the licence table, because `merge_sources_file` never clobbers and nothing ever removed a row. Two
  repairs refused. *Keep it with a stated reason*: `SourceRow` has no field a gate could act on, and an
  exclusion in prose is the `@one-side-only-has-two-causes` defect. *Retire on every run*: a routine
  merge's contract is merge-not-clobber, and a deletion it was not asked for is exactly the side effect
  `@a-publish-may-not-orphan-the-bytes-it-stops-describing` forbids, however true "no row names it" is.
  So the caller declares it (`record_table_sources(answered_every_row=…)`, default `False` for a host's
  call, stated by every call here and walked by an AST guard): `enrich` passes `rederive`, the concordance record (rewritten whole) passes `True`, every merge
  pass `False`. Only the pass's own rows go: its layer, a source with a terms constant.

- `@fieldnames-from-model` — **A column list written by hand will lose a column — derive it from the model.** `SOURCES_FIELDNAMES`
  was a literal and omitted `redistribution`, so every `sources.csv` ever written recorded *unknown* for
  an axis the terms constants state as `True`, and `merge_sources_file` dropped it again on each merge —
  RM27 is a gate designed to read a column that had reached no file. `SourceRow` has no
  compiler-stamped fields, so `list(SourceRow.model_fields)` is exactly right there. Where a model
  *does* have stamped fields, that is what `base.authored_field_names` and the `COMPILER_MANAGED` marker
  are for — the rule is the same one, never hand-keep a list of a model's columns.

- `@source-vs-authority` — **`source` names the licensed source in every fact table; only `resolution.csv` also records the
  link.** `resolution.csv`'s `source` is *which link answered* (`ensembl-rest`, `cache`, `clinvar`) and
  `authority` is what `sources.csv` joins on (`ensembl`, `clinvar`, `gnomad`), empty for
  `authored`/`reversed`/`manual` because the module's own bytes are not a licensed source. The
  link→authority map (`licensing.RESOLUTION_AUTHORITY_BY_LINK`) lives in the **enricher**; the same map
  in the compiler is the un-injected-reference mistake *Licensing lives as DATA* names above. `gene_metrics.csv` had the same
  overloading (`gnomad-constraint`/`gnomad-api` are routes, not sources) and was fixed the other way —
  it records `gnomad`, and the route stays in `dataset`, which is inside the fact set where `source` is
  not. This was RM33.

- `@orphan-check-exempt` — **A layer with no `source` column to join is exempt from the orphan check, structurally — and that is
  now TWO layers, not one (S23, 0.5.4).** "No table used it" is decided by reading fact tables' `source`
  columns, and `annotation` *is* `variants.csv`/`diplotypes.csv`, which carry none — so the check
  reported the one row the licence gate keys on as probably stale, on every drafted module. `literature`
  joins the exemption by the identical argument whenever the module carries `studies.csv` rows
  (`_source_checks(..., literature_evidenced=…)`, `uncorroborable = {"annotation", "literature"}`):
  `studies.csv` is the hand-curated literature table and has no `source` column *by the same design*, so
  a `pubmed`/`europepmc` row can only be corroborated by the enricher-written `literature.csv`, and a
  module with none has nothing to join. Note which way the old behaviour pushed an author:
  `MISPLACED_COLUMN_REASONS['source']` tells them to declare a hand-read source as a `sources.csv` row,
  and doing so earned a warning that the row was unused, while **deleting** it — shipping with the
  provenance unrecorded — was silent. Compliance warned, omission quiet. Narrow by construction:
  `frequency` still warns, because `frequencies.csv` *is* machine-written with a `source` column, so a
  frequency declaration in a module with no frequencies really is stale. Don't "restore" either half.

- `@gate-is-data-driven` — **The compile gate is data-driven; a `--non-commercial` CLI flag would be charter-illegal.** It
  refuses when an annotation-layer source forbids sale and the module records no declaration, reading
  only injected `sources.csv`. A *flag* cannot be recorded in the artifact — `reverse_module` rebuilds
  `module_spec.yaml` from parquet alone — so `compile → reverse → compile` would refuse on the third
  step (P7). The gate sits immediately before `output_dir.mkdir()`, which is why `sources.csv` is
  parsed there rather than with the other fact tables (they load after mkdir). It refuses in **both**
  modes; `strict` means "reproducible artifact", an unrelated axis (P5).

- `@declared-use-third-axis` — **`declared_use` (`--use`) is a THIRD axis, not a mode.** `mode` says how hard to fail on a finding;
  `declared_use` says who is using the data. Three states, so not a bool pair — defaulting either way
  would make the tool assert a purpose for the user. A forbidding source is *skipped* on `unstated`
  and *refused* on `commercial`, at acquisition (nothing is fetched), in both modes.

- `@redistribution-ungated` — **`redistribution` is a third licensing axis, stamped but NOT gated in these packages.** CC BY-NC
  forbids sale and allows sharing; academic-use-only (OMIM, dbNSFP) forbids both. The compile gate
  deliberately keys only on `commercial_use` — a distribution right is not a *use*, so `declared_use`
  is the wrong axis to resolve it against. RM27 settled the design in 0.6 as **record-only with a named
  enforcer**: the most-restrictive verdict is stamped into `manifest.Sources.redistribution` (`null` =
  undetermined, never permitted), and the gate belongs at *publish*, downstream, with the ask to the
  registry written in SCHEMAS.md. Don't add a compile-time redistribution gate: a module may be built
  legitimately and still not be shippable, and that verdict is the publisher's to issue. (Until
  2026-09-28 this line and its CLAUDE.md headline still said the axis awaited design.)

- `@per-article-terms` — **A literature source's terms are PER ARTICLE, and that is why there is no `pubmed` row (RM46,
  0.6).** `enrich_literature` writes `source="pubmed"` into every row, `TERMS_BY_SOURCE` has no entry
  for it, and `_source_checks` therefore named `pubmed` as undeclared on every literature-enriched
  module — the tier introducing a source, declining to record it, and landing the finding on the
  author. The fix is **four columns on the derived literature row** (`license`, `share_alike`,
  `commercial_use`, `redistribution`), half cost, filled from the Europe PMC response the pass already
  makes. Five things to keep straight:
  - **A `PUBMED_TERMS` constant is wrong in the dangerous direction.** PubMed's *metadata* is one
    thing; the *article* belongs to its publisher, and Europe PMC's open subset spans CC-BY, CC-BY-NC
    and bronze. One "pubmed, fine" row would clear a module carrying a `provenance_quote` lifted from a
    CC-BY-NC article — publisher text in the module's own **annotation** layer, exactly where
    `taints_commercial_use` bites.
  - **`license` is stored VERBATIM** (`cc by`, `cc by-nc`, `cc by-nc-nd` — probed over 100 records) and
    `licensing.article_terms` maps it to rights at **read** time, so a mapping fix reaches rows already
    written (the `cpic_build` rule). Unknown → all three `None`, never `False`.
  - **The licence is INDEPENDENT of `is_open_access`.** PMID 28546431 is `isOpenAccess: N` with
    `license: cc by`: the flag describes Europe PMC's OA subset, the licence describes the article.
    Do not derive one from the other.
  - **All four are OUTSIDE `LITERATURE_FACT_FIELDS`**, beside `is_open_access` and for its reason: a
    publisher re-licensing an article changes the world, not the module, and in the fact set it would
    move `literature_signature` with no authored edit anywhere.
  - **Quoting a non-commercial article WARNS in both modes and gates nothing** — the third such
    exception after the ClinVar `clin_sig` cross-check and `_check_declared_license_agrees`, same
    reason: arbitrating copyright is the same class of overreach as arbitrating a clinical dispute.
    Keyed on the *quote*, not the citation (naming an id costs nothing under any licence), and
    aggregated by licence. The compiler reads the recorded fact, so it still owns no source convention
    — the rejected alternative was a compiler-side list of enricher-introduced sources, which is a
    source convention (P2) and the exact mistake RM33 removed. Consequence: nothing can corroborate a
    `literature`-layer `sources.csv` row any more, so that layer is **unconditionally** exempt from the
    orphan check (S23's conditional could no longer distinguish anything). `frequency` still warns.

- `@pgx-research-only` — **PharmGKB is now ClinPGx. Read CPIC terms by table (RM721).** `api.pharmgkb.org` was
  **retired 2026-07-20** and no longer resolves; the successor is `api.clinpgx.org` with paths and
  formats unchanged. ClinPGx is the umbrella that merged PharmGKB + CPIC + PharmCAT, and `cpicpgx.org/license/`
  redirects to ClinPGx's usage policy. The redirect hid a distinction. That page gives CPIC's curation
  its own CC0 terms, including the database and API. ClinPGx and PharmVar still bar sale under their
  terms alongside CC BY-SA 4.0 (PharmVar §3 in `docs/vendor/pharmvar_lic.txt`). CPIC updates its allele
  definitions from PharmVar and does not mark which ones. Keep both definition tables and the whole
  snapshot gated until CC0 coverage is clear. Record `cpic_definitions` beside `cpic` at `annotation`
  because a different layer would hide the restriction from the compiler. See
  [the terms probe](probes/PGX_SOURCE_TERMS.md). Ensembl/dbSNP already cover
  rsID→coordinate, so never wire ClinPGx/CPIC as a resolution link — that keeps the coordinate layer
  unrestricted. PharmVar needs an **`Api-Key:` header** (not `X-API-KEY`) at **2 rps**, and its ToS §2
  makes the key personal — never bake one into a module, fixture, or snapshot. API schema:
  `docs/vendor/pharmvar_api_docs.json`.

- `@gated-source-caches` — **Every gated source now has a cache, and PharmVar's is deliberately unpublishable (RM38, shipped in
  enricher 0.5.1).** The three PGx sources were the only `commercial_use=False` entries *and* the only
  ones with no cache — the same set, because every ungated link was already snapshot-first. A hosted
  surface therefore had two options, fetch live per request on the operator's own credentials or skip
  the check. Six things to keep straight now that it is built:
  - **The route is snapshot → live → skip-with-a-reason, and `--offline` means the first only.**
    `PgxResult.routes` records which answered and a snapshot stamps its release into `SourceRow.dataset`
    (the gnomAD-constraint precedent: a consumer must be able to tell a pinned file from a live API).
    `skipped_offline` is a third state, never a silent pass.
  - **`clinpgx` provisions automatically; `pgx`/`draft` fall back to live.** Not an inconsistency —
    ClinPGx has no live route at all (the API was retired), so there is nothing to degrade to, while
    downloading a whole database to answer one gene is the wrong default for an author on a laptop.
  - **`offline` outranks an injected client, decided on the TYPE not on `configured`.** A live client
    under `--offline` would egress from a run documented as making none; a snapshot client is exempt
    because reading a local parquet is not egress. A live client with a perfectly good key is exactly
    the one that must not be used there.
  - **No `ensure_pharmvar_snapshot`, no `pharmvar publish`, ever.** Its bulk data comes under a key its
    terms §2 make personal and non-transferable, and `redistribution=True` describes the CC BY-SA grant
    over the *content*, not a clause about the *account* — an unestablished permission is not a
    permission. Also still don't add a `SourceRow` column for research-use-only — not because of the
    version (an optional column is minor-legal since the 2026-08-11 amendment) but because it belongs to
    RM27's design round: a *distribution* right is not a *use*, and the axis has to be designed once.
  - **The builders store values verbatim and map at READ time.** `cpic_build` writes CPIC's own prose
    (`"No function"`, `"Strong"`) and the snapshot client calls the same `map_function_status` /
    `map_classification` the live client does — so a mapping fix reaches an already-built snapshot, and
    the two routes return the same object by construction rather than by inspection. Same rule for
    `unusable_allele_reason`: it is a *judgement this workspace makes* about CPIC's value, so freezing
    it into the parquet would pin one release's opinion into every snapshot built under it.
  - **A flattened JSON map must carry what the flattening lost.** `recommendation.phenotypes` is a
    `{gene: phenotype}` dict and the live client keeps only single-gene rows; the snapshot is one row
    per gene named, so `gene_count` travels with it and the reader applies the identical rule. Without
    it, flattening silently promotes multi-gene recommendations.

## PGx sources: ClinPGx, CPIC, PharmVar

- `@clinpgx-per-genotype` — **PharmGKB clinical annotations (ClinPGx *summary* annotations since the
  2025-07-29 rename) are per-genotype — `(variant_key, drug)` is not a key.** The large majority
  carry exactly three genotype rows, sometimes opposed (rs4149056/simvastatin: CC/CT
  "decreased", TT "increased"), so `PharmVariantRow.genotype` is in the dedup key. Its grammar lives
  on `AuthoredModel` — shared with `VariantRow`, so don't re-declare it. Route haplotype-keyed
  annotations (`*1`) to `DiplotypeRow`; skip symbolic alleles (`del/del`, 177 rows) as **RM5** rather
  than widening the nucleotide grammar. PharmGKB writes `CC`; canonical form is `C/C`, since `CC`
  would otherwise parse as a single two-base allele — disambiguate using the *resolved* ref/alt.

- `@clinpgx-full-key` — **`(variant_key, drug, genotype)` is STILL not a PharmGKB key** — one variant+drug carries several
  distinct annotations (rs4149056+simvastatin is Metabolism/PK 1A, Efficacy 3 AND Toxicity 1A). 1,199
  of 17,380 triples collide; 839 separate by `phenotype_category`, 283 only by `annotation_id`. The key
  is `(variant_key, drug, genotype, phenotype_category, annotation_id)`. **Any code that indexes
  ClinPGx by the bare triple has this bug** — the first cross-check did, and reported correctly-authored
  levels as stale. Look it up by `annotation_id`, then category, and report ambiguity rather than
  comparing against an arbitrary candidate.

- `@probe-names-the-table` — **A negative finding about a source is only as wide as the table you looked at — say which.** The
  comment "CPIC publishes no chromosome" was true of `sequence_location` and false of CPIC: `gene.chr`
  has it, and the drafting provider had been skipping 36 real defining variants (18 CYP2C9, 14 TPMT, 4
  NUDT15) for a year on the strength of a probe that named no table. Joining `gene.chr` on the symbol the
  location row already carries is a **lookup in the source's own tables**, not the inference the original
  comment rightly refused — that distinction is the whole difference between the two.

- `@assembly-first-wins` — **A source that publishes both assemblies will list the wrong one first.** PharmVar emits each defining
  variant once per reference sequence — transcript, GRCh37, GRCh38 — with **GRCh37 first**, and
  `_merge_variants` was first-wins, so 451 of 739 rsID-keyed variants carried a GRCh37 coordinate. The
  accession *version* cannot separate them (chr10 is `.10`/`.11`, and so is chr22); `referenceCollections`
  can. Two durable points. **Filter on the field that names the assembly, never on the accession.** And
  it was latent for a release because nothing consumed `PharmVarAllele.variants` — **a snapshot is what
  turns a latent wrong number into a written one**, so re-check every parsed-but-unused field the first
  time something persists it. `pharmvar.PHARMVAR_GENOME_BUILD` is the named constant (fourth build
  confusion here; `gnomad.FREQUENCY_GENOME_BUILD` is the precedent).

- `@credential-where-read` — **A credential must be loaded where it is read.** `PharmVarClient` read `os.environ` and `.env` only
  ever reached it as a side effect of some *other* call resolving a cache path — which worked for
  `enrich_pgx` by accident and not at all for `pharmvar build`, which resolves nothing and reported "no
  PharmVar API key" on a machine that had one. `load_env()` now runs in `__init__`, `override=False`, so
  a real environment variable and a test's neutralizing `""` both still win.


  **The follow-up is a guard that stood in front of a loader (RM176, 0.7).** `cache rebuild`'s
  PharmVar adapter decides *not run* (no key configured — the designed third state, since the key is
  personal and non-transferable) from *failed* (a key that broke), and it cannot read that off the
  exception: PharmVar's 401 is identical for an absent, a malformed and an unrecognised key and
  `PharmVarError` is flat. So it checked `os.environ` before the request — and
  `PharmVarClient.__init__` calls `load_env()` *before* reading the same variable. A key living only
  in a `.env`, which is where this workspace's lives, was therefore visible to the builder and
  invisible to the check guarding it: the lane reported "no `$PHARMVAR_API_KEY` is set" and never
  built, on the machine most likely to have one. **A pre-check that answers differently from the code
  it guards is worse than no pre-check** — it converts a working lane into a silent, permanent skip
  with a message telling the operator to set something already set. `$HF_TOKEN` was the same omission
  failing honestly: `upload._hf_api` called `get_token()`, which reads the real environment and
  `~/.cache/huggingface/token` and neither is a `.env`, so a publish refused outright rather than
  quietly doing nothing. Both load at the point of use now. Two things about the probes: they run in
  **subprocesses**, because `load_env` mutates `os.environ` for the rest of the process and an
  in-process test leaks the repository's own `.env` into whatever runs next; and the child's
  environment strips the real variables **and redirects `HF_HOME`**, or the HuggingFace half passes on
  any laptop where someone has once run `hf auth login` — green on the machine, silent about the bug.

  **And a second, real trap found while misdiagnosing the first: `export FOO=` is stronger than
  `unset FOO`.** `override=False` keeps a variable that is **present**, and an empty string is
  present — so *deleting* a variable is what lets the file supply it and *emptying* it is what stops
  the file supplying it, which is the opposite of the intuition and the same edge this tier's tests
  exploit on purpose from the other side (`@test-no-credential` neutralizes with `""` precisely
  because `delenv` would let a developer's `.env` refill it). Two absences, two remedies, so
  `missing_credential_reason` names them apart: absent says *add it to a `.env` or export it*, empty
  says *`unset` it*.

  **Read the second paragraph for the method, not the mechanism.** The trap above is real and was
  demonstrated with a runnable probe — but it was **not** what the maintainer had hit, and this entry
  said for one commit that it was. The evidence was on disk the whole time: the run's own
  `release.json` carried `built_at`, and it is **nine minutes earlier than the commit that fixed the
  actual bug**. The run had simply used pre-fix code. A hypothesis was formed, a mechanism was
  reproduced in a sandbox, the reproduction was mistaken for a diagnosis, and the user was told to
  `unset` two variables that were fine. **A reproduced mechanism is not a diagnosis** — it says the
  symptom *can* be produced that way, never that it *was* (`@argue-from-incidents-not-mechanisms`, the
  same rule one register up). Every snapshot this tier writes carries `built_at`; check it against the
  fix before explaining a report, because "which code did this run" is a question with an answer and
  not one to reason about.

  **Read the credential, never load the file (RM301, S124).** "Load it where it is read" was carried
  out with `load_env()`, which is `load_dotenv(override=False)` and exports the *whole* `.env` into
  `os.environ`. Nine library sites did it, so constructing any client handed a host every value in its
  working directory's `.env` as though a shell had exported it. just-module-creator reports which layer
  each of its settings came from, and that report went wrong silently. RM102 had closed the question in
  2026-08 on a lost hour and named "any boundary at all" as the trigger to reopen, and a host's own
  configuration record was that boundary. `locations.env_value(var)` reads one key with `load_env`'s
  precedence (an exported value wins and an exported empty stays empty) and writes nothing. An AST walk
  in `test_env_value_exports_nothing.py` keeps `load_env()` inside `locations`; since 0.15 (RM710) the
  cache resolvers read through `env_value` too and export nothing, `load_dotenv_file=False` still skips
  the file, and `load_env()` is only ever called by a host that wants the export. The two readings RM102
  rejected are still rejected: this neither flips a default nor filters someone else's file.
- `@absent-is-not-different` — **A new optional column that splits a dedup key suppresses only when
  BOTH rows state it and the two values differ — and it is the CHECK that learns the column, never the
  key** (RM140, S75). `studies.csv` is keyed `(variant_key, pmid)`, and `duplicate_study_citation`
  reads a repeat of that pair as *the same claim written twice*. Once `StudyRow.statistical_test`
  existed, two rows naming two analyses of one association stopped being that, so the check contradicted
  the column an author was using as intended.

  **The tempting condition is `a != b`, and it is wrong in the house's own terms.** `None != "Fisher"`
  is `True`, so the naive form suppresses the warning on every absent cell — which retires the check
  outright for every module written before the column existed, silently, and looks like a passing test
  suite. An absent value is **unknown**, and unknown against a stated value cannot establish that two
  rows describe separate work. Kleene: only *stated-and-stated-and-different* is a distinction. Four
  arrangements need pinning and three of them still warn — neither stated, both the same, and one
  stated in either order.

  **Do not widen `_KEY_FIELDS` to get the same effect.** It looks like the tidier fix and it is a much
  larger one: the tuple drives `hints.key_fields` and the `key.columns` an authoring surface publishes,
  `@dedup-key-decides-rows` makes it the thing that decides which columns may become several rows in
  every drafting provider, and re-keying a shipped authored table changes what an identity key means —
  major-only under P3. The check restated `(variant_key, pmid)` rather than reading the tuple, which is
  what let the split be contained in one function. Check that property before choosing this route; if
  the check reads `_KEY_FIELDS`, the two options are not the ones they appear to be.

  **The message is the other half.** Every case that still warns must keep the byte-identical string and
  code (`@warning-text-is-api`) — the change is behaviour, not text — and a test asserting exactly that
  over a spec with no such column at all is what proves no published module moved.

  **When several surfaces must split alike, declare it on the model, still outside `_KEY_FIELDS`**
  (RM356). `haplotypes.csv`'s `gene` had to split the compile refusal, the drafting merge and the hints
  lint at once, or a drafter would append a row the compiler then refused. A restated tuple in one check
  cannot reach the other two, so the model declares `_KEY_DISTINCT_WHEN_STATED` and every site asks
  `compiler.tables.same_row`. The relation is **not transitive** — a gene-less `*2` collides with
  UGT1A1's and UGT1A6's, which do not collide with each other — so it can never be a hashable key: bucket
  by the unchanged key, compare pairwise within the bucket.

- `@dedup-key-decides-rows` — **Which columns may become several rows is decided by the DEDUP KEY, not by the source's dialect
  (R2-1).** ClinPGx `;`-joins both `drugs` and `gene`. `drug` is *in* `PharmVariantRow`'s dedup key, so
  one record legitimately becomes one row per drug; `gene` is **outside** it, so the same move makes
  copies that collide on `(variant_key, drug, genotype, phenotype_category, annotation_id)` and the
  compiler refuses the module. With one-row-per-member illegal and no rule to pick by (the pharmacogene
  is first in `CYP3A5;ZSCAN25` and second in `PRSS53;VKORC1`), the answer is the CPIC `gene.chr` move —
  write the member the **request** selects, and otherwise withhold and name what the cell held. Also
  check filter ordering while you are there: `skipped_unidentified` was counted *before* the `--gene`
  filter, so a "records the source could not identify" count was inflated by the whole database.

- `@draft-allele-filter` — **A large star-allele gene is drafted with `draft --allele`, and the filter covers all four tables (the open positions since 0.14, RM669).**
  Unfiltered CYP2D6 is 16,290 diplotype rows (73% `Indeterminate`); the author's real bound is the allele
  set their caller emits, and *n* alleles is *n(n+1)/2* pairs. Filtering `diplotypes.csv` alone would
  leave a module naming alleles `haplotypes.csv` never defines — the thing
  `_cross_validate_haplotype_definitions` warns about — so `_selected_alleles` gates the defining
  variants and the function rows too. RM34 kept `*1` so asking for `*2` could draft `*1/*2`. That works
  for CYP2C9. In CYP2C19, `*1` states a variant and `*38` alone states every site. RM603 uses the same
  whole-gene test as RM595 before filtering and keeps that unique reference alongside the requested
  names. If none qualifies or several do, the draft says so and adds no extra allele. An unknown name
  refuses with CPIC's list, and the flag takes a single `--gene` because a star name is gene-scoped.
  When counting what a filter dropped, count over the
  rows the filter actually judged: tallying the copy-number rows it deliberately passes through read
  "567 of 16836" for a six-allele set.

- `@incidental-call-isolated` — **An incidental call must not be able to discard finished work (R2-4).** `cpic.knows_drug` is asked
  only to sharpen the sentence explaining an empty result, and by then every substantive query has
  returned — so its failure is caught and rendered as the tri-state's *could not ask*, with its **own**
  wording: "the snapshot cannot answer" is fixed by going live and "the request failed" by re-running,
  so folding them puts the snapshot's sentence in front of an author who has no snapshot. Its
  `bool | None` had been *designed and never delivered from the live client*, which is exactly why the
  raise escaped: the handling existed and nothing could reach it.

- `@client-exception-contract` — **A client that leaks its transport library's exception type has no contract (R2-13).**
  `CpicClient._get` called `raise_for_status()` and wrapped only *shape* failures, so an exhausted
  retry ladder left a raw `httpx.HTTPStatusError` that walked through both of `enrich_pgx`'s per-leg
  handlers — written under *"One source failing must not sink the pass"* — and took the other source's
  answer down. The retrying half is `_request` and the translating wrapper is `_get`, in that order:
  wrapping **inside** the retry defeats it, since `retry_if_exception_type` tests the httpx type and a
  `CpicError` raised there is a first-and-final attempt. A test asserts the ladder survived the split,
  because a decorator on the wrong half turns three attempts into one and nothing fails. **Fix both
  legs**: PharmVar had the identical hole, and repairing one makes that comment true in one direction
  only — the guarantee would then hold or not depending on which source went down.

  **The contract has two layers, and RM97 only repaired the lower one (RM101, from S37).** A client
  raising its own type is half the promise; the other half is that a **pass** raises *its* type. Five
  call sites held a client with `try: ... finally: close()` and no `except`, so `GnomadError` walked
  out of `enrich_frequencies`, `EutilsError` out of `enrich_literature` and `check_rsids`, and a
  caller's `except FrequencyEnrichmentError` — the type the pass documents — was silent for exactly
  the failure it was written for. Two things make this worth more than five `except` clauses:

  **The leak is often load-bearing, so repairing the client alone breaks something silently.** Two
  handlers in this tree caught the *leaked* type on purpose: `cli.py`'s `check-identifiers` caught
  `httpx.HTTPError` to attest `unreachable` — on the run whose own test is named *"the run where the
  record matters most is the one with no report to print"* — and `enrich()` caught `EutilsError` under
  *"a dbSNP outage does not sink a finished enrichment"*. Both only ever fired because of the leak.
  Fix the client, and the attestation and the degradation switch off with nothing failing. Grep for
  handlers naming the *client's* type before retyping anything.

  **Translate to a SUBCLASS, never a flat type.** `FrequencyUnavailable(FrequencyEnrichmentError)`,
  after `AcmgListUnavailable`. Flat translation is the obvious repair and it is wrong twice: it
  flattens "your input is wrong" and "the source is down" into one type when every pass here used one
  for both, and it breaks the consumer who already compensated by catching the client's type — which
  the reporter of S37 had. `except <Pass>Error` keeps working (P3), and `except <Pass>Unavailable`
  becomes possible. Chain with `from exc` so `__cause__` still carries the client's error.

  **The same split fixes a conflation that has nothing to do with escaping.** `ClinGenError` covered
  "could not fetch the curation list" *and* "your local `gene_metrics.csv` will not parse" — opposite
  histories, separable only by reading `exc.__cause__`. Matching the message is worse: neither string
  is pinned as an API, so a reword flips a consumer's verdict from "unchecked" to "your table is
  broken". `gene_validity.py` had the identical pair and nobody had reported it.

  **Ask this of every pass, not the ones in the report.** S37 named three; walking the passes found
  three more, and walking the *clients* found `OntologyClient` still leaking raw `httpx` a release
  after RM97 said that was over. RM97's own coverage guard is why it survived: it walked a hand-written
  tuple of eight module names and `identifiers` was not one of them. `@registry-completeness` — the
  guard now discovers by `pkgutil` walk and by signature. `@probe-names-the-table`.

  **The subclass makes a consumer's handler ORDER load-bearing, and that is the cost of the repair
  (S38).** It is the one thing the subclass buys that a flat type would not have: once
  `FrequencyUnavailable` is a `FrequencyEnrichmentError`, two separate `except` arms with the parent
  first leave the narrow arm dead, because Python takes the first matching clause. just-dna-registry
  upgraded to 0.6.2 with exactly that shape in three of four handlers, having read our own migration
  row — which said catching both "keeps working, unchanged" and was written as though *both* could only
  mean one tuple. Their outage field came back empty and the endpoint reported a clean check while
  gnomAD was down: the failure RM101 exists to end, reintroduced by the fix for it, in a consumer that
  had followed the advice.

  **So a migration note has to enumerate the SHAPES, not the type sets.** "Catch both" describes two
  handlers that differ only in punctuation and behave oppositely, and the silent one is not the one a
  reader pattern-matches to. The table in INTEGRATION_0_6 § 8 gained a fourth row and the reference in
  ENRICHER gained the same warning, because a migration note stops being read while the reference does
  not.

  **A guard for it is structural and cheap**, which is the general lesson rather than the specific one:
  a defect invisible at every level except the *shape* of the code wants an `ast` walk, not a review
  habit. `enricher/tests/test_shadowed_handlers.py` parses all three packages and fails on any arm an
  earlier arm in the same `try` already catches; our own tree was clean, and the test that proves the
  walk can fail runs it against the reporter's snippet (`@tautology-zero`). Two false positives were
  designed out deliberately: a parent and child in **one tuple** is redundant, not dead, and dotted
  clause types are not resolved rather than guessed at.

## Drafting and the authoring surfaces


  **Third appearance, in the builders, and this one was reported by a failure rather than an audit
  (RM187, 0.7).** RM97 fixed the clients and RM101 the passes; the eleven *builder* downloads were
  never swept, and four of them raised `httpx` at their callers. NCBI closed a connection 180,927,542
  bytes into a 193,427,450-byte ClinVar VCF, `_rebuild_clinvar` catches `ClinVarBuildError`, and the
  raw `RemoteProtocolError` **escaped `rebuild_lane`** — so in a full `cache rebuild` one flaky
  download aborts every lane after it, defeating "one snapshot failing must not sink the rest" one
  level below where that rule is written. **A leak is not untidiness; it is a lane that cannot report
  its own failure.**

  Three things worth carrying forward. *One:* `constraint_build` had **no error type at all**, which
  is *why* it leaked — there was nothing to translate into, so the adapter caught
  `(FileNotFoundError, ImportError, OSError)` and hoped. A lane without its own type cannot be caught
  as that lane, and the fix is a type before it is a handler. *Two:* the eleven bodies were fifteen
  identical lines copied eleven times, and the drift was invisible **because every copy worked** —
  four leaked, one (`pubmind_build`) forgot to unlink its `.part`, and four computed a sha256 only to
  log it. A copied body drifts in the direction nobody tests. *Three:* the guard walks the package by
  AST **twice** — no `download_*` may open a stream, and `httpx.stream` appears nowhere outside
  `net.py` — because the first walk is keyed on a naming convention and a new `fetch_dump` would pass
  it by not matching. That second walk exists specifically because RM101's guard hand-kept eight
  module names and missed `identifiers`.

  **And retry only where retrying is honest.** `TransportError` is retried because a second attempt
  fixes a cut connection; a status error is not, because a 404 from a mistyped release tag is the same
  404 four times over and three backoffs only delay the answer. The hasher and the file handle are
  created *inside* the attempt: a retry that appended to a partial body would produce a file whose
  digest is real and whose contents are nonsense, and neither a parquet footer check nor
  `raise_for_status` would catch it.

  **Fourth appearance (2026-09-09, the pre-cut audit): the leg the contract test never drove.** The
  test walked every client for a 5xx, a transport failure and a 404, and three clients leaked on the
  case none of those is — **a 200 whose body is not JSON**, a maintenance page or a CDN interstitial.
  `raise_for_status()` passes it and `.json()` raises `json.JSONDecodeError`, a `ValueError`. In
  `identifiers` that landed in `cli.py`'s `except ValueError` arm, which sits *before* `except
  IdentifierUnavailable`, so the run was filed as "a module whose rows will not load" and skipped the
  `unreachable` attestation on exactly the run it exists for. In `ensembl` the GraphQL leg answering
  HTML never fell through to the REST leg the method exists to provide, and `enrich` wraps that call
  in `try/finally` with no `except`, so the whole run aborted mid-loop. `grch37.variants_at` raised
  out of a method whose entire contract is three-valued. Every sibling client already translated
  this leg (`pgs._get` names it); the three that did not were the three the case never reached.
  Three things to carry. *One:* **a contract test covers the legs it drives**, and "5xx, transport,
  404" is a list somebody wrote — a body that passes the status check and fails the parse is a
  fourth leg, and there may be a fifth. *Two:* **a withholding client owes the same legs.** `grch37`
  and `ensembl` were exempt from the contract table for the right reason (their contract is `None`,
  not an exception), and the exemption was where the leak lived, so `WITHHOLDING_CLIENTS` now pins
  the withheld *value* across all three legs instead of leaving them out. *Three:* **the discovery
  guard keyed on a name.** RM101's registry walk found classes ending in `Client`; `EnsemblResolver`
  constructs its own `httpx.Client` and was invisible for as long as the suffix was the test — the
  RM101 blind spot one more time, on the oldest client in the tier. Owning a transport is the
  criterion now, and the name is only the usual spelling.
  A wrong-shaped JSON 200 is the same leg one step later (RM646), so translate `UnexpectedJsonShape`
  at the parse site to the client's own error or withheld answer, without retrying.

  **A permanent 4xx is a fifth leg, and a 410 is a fact rather than a failure (RM354, 2026-11-04).**
  The GWAS Catalog retired its legacy REST API and every path began answering 410. The client filed
  it in the generic status arm, the same `GwasError` an outage raises, so the pass died saying the
  source had failed when it had moved — and a re-run tomorrow would have looked like the fix. The
  same day's contract test found the class behind it: no client named a 410, and six retried *every*
  `HTTPStatusError`, so a 400, a 404 and a 410 were each asked three or four times before anything was
  said. Two rules came out. A retry predicate names what a second attempt could change — transport,
  timeout, 5xx, 429 (`net.retry_if_transient`) — and a walk hands every `@retry` in the package a
  synthetic 400/404/410 to prove none retries it. And a 410 raises the client's own `*Retired`, a
  subclass of its could-not-ask type (the same additive move as `*Unavailable`), so handlers keep
  catching it while the message says what happened. **What a 404 means did not move, and it is not one
  thing**: an answer to `identifiers`, a failure to most, and for `gwas` it flipped *with the API* —
  the legacy resource 404'd on a rare variant, the v2 search answers it with an empty 200 — so the
  `FOUR_OH_FOUR_IS_AN_ANSWER` row went. A status's meaning is a property of the endpoint, and a new
  endpoint re-asks it.

  **Owning a transport is a function's property too, and a reason is not a type (2026-11-05, the 0.8
  audit's second round).** RM361 shipped a guard over the clients and a walk over the handlers, and a
  410 still reached three records as an outage. Each sat where a guard did not look. The bulk downloader
  (`net.stream_to_file`, under every bulk-download lane), ClinGen's curation list, the gene-validity exports, MANE's
  release discovery and ACMG's page are module-level *functions* that call `httpx` themselves, and the
  roster walks classes. `clinvar_gkm.lane_currency` wrote `f"unreachable ({exc})"`, and the handler
  walk compared `ast.Constant` for equality: an f-string's constant piece is `"unreachable ("`. And
  a check that asks only `could_not_ask_reason` passes on all five functions, because the helper reads
  the 410 through `__cause__` while the type and the message still say "could not fetch". The walk
  now finds every module-level class and function by what it calls; a function is a roster row driven
  with a 410, a 503 and a refused connection, and the 410 assertion is the *type* (`EndpointRetired`)
  and the quoted body, not only the reason. `stream_to_file` takes the lane's `*Retired` as a required
  keyword, so a new lane cannot leave it out, and a walk resolves each call's pair to one family.
- `@draft-appends` — **Drafting appends, it never mutates — that word is the whole line.** `just_dna_compiler.draft`
  appends rows into an authored CSV at **row** granularity (a file-level "refuse if it exists" rule
  self-defuses after the first gene and makes a multi-gene module unbuildable). A row whose key exists
  is reported (`already_present` / `differs`), never rewritten; drift on existing rows is
  `pgx.enrich_pgx`'s job. Dedup keys on the compiler's own `_TABLE_DUPE_KEYS` so an append cannot
  create a row the compiler then rejects, and rows go **at the end** because authored row order is
  load-bearing for the digest. This is *not* the parked enricher-co-authoring item: appending leaves
  `content_signature` a function of the authored bytes; editing a cell a human wrote would not.

- `@partial-row-omission` — **A partial row is validated by OMISSION, and matches on `match_on`, not the natural key.**
  `draft.PartialRow` exists because ClinVar publishes **alleles, not genotypes**, and
  `VariantRow.genotype` is required: zygosity is inheritance-mode interpretation the source does not
  state, so `clinvar_draft` writes what is published and leaves `genotype` as `TEMPLATE_PLACEHOLDER`.
  Two traps. (1) Validating the non-stubbed cells by substituting dummy values needs a per-column
  value oracle — a hand-kept list again; instead the row is built **without** the stubbed columns and
  errors located on them are discarded. (2) The natural key runs *through* the stub, so it cannot
  decide sameness; `match_on` (the identity columns) does, which is what makes a re-draft after the
  human fills the genotype report `already_present` instead of appending the stub a second time.

- `@placeholder-protects-decision` — **A placeholder protects a DECISION; where the contig leaves none, filling it is not pre-empting
  anything (S6, 0.5.2).** `draft_gene_panel` stubs `genotype` because zygosity follows from the
  inheritance mode and the source does not state it — true on a diploid contig, vacuous on MT (haploid)
  and chrY outside PAR1/PAR2 (hemizygous), where exactly one genotype is expressible.
  `sole_expressible_genotype` writes the ALT there and keeps the stub everywhere else; Y is decided
  **per locus** through three-valued `vrs.in_pseudoautosomal_region`, with `True` *and* `None` keeping
  the placeholder. Three points. **Row counts do not change** — the provider always wrote one row per
  record; the doubling a consumer saw was their own placeholder-expansion step, which now has nothing to
  expand. **The notice is aggregated and names the reading** (homoplasmic/hemizygous; a heteroplasmic
  level is `heteroplasmy.csv`), because at panel scale it is hundreds of loci and the *reading* is what
  the author must know. And **the chrY half of the report did not reproduce** — a real SRY row warns
  through the compiler exactly as MT does — so nothing in the ploidy check moved; check a claim about a
  guard before adjusting the guard.

- `@identity-whole-or-none` — **A drafting provider fills identity WHOLE or not at all.** rsID, else the complete
  `chrom`/`start`/`ref`/`alts` — never a subset. A lone `alts` on a position-only row makes
  `derive_variant_key` mint a VRS `ga4gh:VA.…` id instead of `chrom:start:ref`, so a partial
  coordinate silently changes *which variant the row is*.

- `@gene-map-is-another-sources-attribution` — **A source with no gene column is drafted by gene through
  another source's PER-RECORD attribution, never through a span (RM134 § C).** PubMind publishes
  `(chrom, start, ref, alt)` and nothing else locational, so `draft-panel --gene BRCA1 --source pubmind`
  has to turn a symbol into positions — and this repo deliberately holds no gene coordinates at all,
  which is why `_gene_locus_conflicts` checks at **chromosome** granularity (`@gene-locus-relationship`).
  Two candidate maps, and only one of them states a fact somebody published. The min/max span over
  ClinVar's positions for the gene is the tempting one: it is one query, it catches everything in the
  neighbourhood, and it is **wrong wherever two genes overlap or nest**, because every position inside
  the interval then gets a `gene` cell naming whichever gene defined the interval — a false claim, in an
  authored file, produced by a pass the author trusted. The position-exact map carries ClinVar's own
  per-record claim about that exact base and nothing more. Two consequences to keep: the map takes **no**
  clinical or review filter, because it is a locus universe rather than a selection and filtering it
  narrows what the second source is even asked about while looking like a filter on the second source's
  calls; and the class it cannot reach — a verdict at a position the mapping source has no record for —
  is **not countable**, since attributing it to a gene is precisely what there is no map for. Say so in
  prose; a count there would be the span reintroduced as a number.

- `@filter-before-the-group-picks-a-winner` — **Decide contestation over the WHOLE group before any dial
  runs, or the dial has chosen the winner (RM134 § C).** A coordinate PubMind describes with several
  records is withheld when their calls disagree, because choosing one needs an ordering nobody defined
  (`@multiplicity-is-a-finding`). Push `--clin-sig` or `--min-confidence` into the query — the obvious
  shape, since SQL is where a filter belongs — and a key whose dissenting record the filter removed
  arrives looking unanimous: the run then writes a confident row at a coordinate where the source
  disagrees with itself, and nothing anywhere says so. The filter is not innocent for being the author's:
  it is `mode()` with an ordering supplied by a flag. So fetch every record at the candidate positions,
  decide contested-or-agreeing per key over the full group, and apply the dials only to what survives.
  The test that bites constructs a dissenter which **either** dial alone would have hidden.

- `@sourcerow-placeholder-guard` — **`SourceRow` carries the placeholder guard, and the "a generated stub cannot compile" guarantee is
  now tested over every `DRAFTABLE` kind (RM76).** It is a plain `BaseModel` — a machine-produced
  reference fact, like the other four sidecars — *and* the one a human starts from a template (S21),
  and nobody had reconciled the two: `source=<<REPLACE>>` compiled green under `--strict` and reached
  `manifest.sources` inside the block its own signature covers. The guard sits on the model
  (`ModuleSpecConfig` is the precedent) rather than through the base, so the classification stays true.
  Two reusable halves: a **vocabulary** column catches a stub by accident and a free-text one does not,
  which is why the free-text half stayed open — *and* why the first draft of the test came out green on
  the unfixed code, asserting only that some error mentioned the token. And a printed guarantee that
  holds "wherever a model inherits the right base" is not a guarantee; parametrize over the registry.

- `@stub-cannot-compile` — **A generated stub must be unable to compile — `vocab.TEMPLATE_PLACEHOLDER`, guarded before
  coercion.** The guard is `mode="before"` on purpose: an unreplaced stub in `start: int` then reads
  as "unreplaced template placeholder in column start", not "Input should be a valid integer". Do
  **not** reuse `MeasureBinRow.unresolved` for this — that sentinel means "no measurement at read
  time" and is designed to *compile*; two opposite lifecycles on one field is the overloaded-axis
  anti-pattern (P5).

- `@file-vs-row-refusal` — **Scaffolding refuses per FILE; drafting refuses per ROW — and the difference is derivable.** A
  file-level rule self-defuses for `draft` (you re-run it per gene), but you scaffold a module once,
  and a stub row has no natural key to merge on because its key columns *are* the placeholder.
  Refusal is per file, not per run, or a module could never gain a second table kind. Both use the
  same definition of absent — a zero-byte file counts as missing.

- `@requiredness-three-shapes` — **Requiredness has THREE shapes, and the middle one is invisible to pydantic.** `is_required()` is
  false for `MeasureBinRow.measure_kind` and `unresolved` — they have defaults — but they are not
  `Optional`, and `load_csv_rows` turns an empty cell into `None` **and keeps the key**, so the model
  gets `None` instead of its default and fails on type. `blank_template` + `required_fields` therefore
  told an author to fill three columns and produced a file the compiler refused, naming a fourth.
  Use `draft.field_category` (`required` / `defaulted` / `optional`) and `draft.authoring_requirements`
  — which also reports `REQUIRED_ANY_OF`, the "rsid **or** chrom+start" rule that is a model validator
  and which no per-field flag can express.

- `@sources-csv-draftable` — **`sources.csv` is draftable, and the exception is the rule's own point (S21, 0.5.4).**
  `draft.blank_template("sources.csv")` used to answer *"is not an authored table of this format"* — a
  false claim, made by the surface an author reaches for *instead of* reading the models. It is in
  `DRAFTABLE` now with `(source, layer)` as its natural key, borrowed from
  `licensing.merge_sources_csv` for the same reason `_CORE_DUPE_KEYS`' other entries are borrowed: a
  draft must not append a row the other writer would treat as already present, and one source
  legitimately appears at two layers. The other three fact sidecars stay out — they are produced by an
  enricher pass, so an author never starts one by hand.

- `@registry-completeness` — **A guard that iterates a model registry is only as complete as the registry — and one omission hid
  another (S21, 0.5.4).** `SourceRow.layer` and `.declared_use` ran closed-vocabulary validators while
  carrying no `vocabulary=` marker, so `authoring_reference()` did not describe `sources.csv` at all —
  and the guard that exists for exactly that
  (`test_every_enforced_vocabulary_field_declares_its_options`, which discovers enforcement by
  *behaviour* rather than from a list) never saw it, because it iterates `reference._ALL_MODELS` and
  `SourceRow` was not in it. The behaviour-discovering half was the good design and it was defeated by
  the one hand-kept thing left beside it. **When adding a model, add it to `_ALL_MODELS`**, and when
  reviewing a guard, ask what it enumerates before trusting what it proves. The cost was concrete:
  `sources.csv` is the **only fact sidecar a human writes** and the only table the compile licence gate
  reads, and an author reconstructing it from a filename has to guess that
  `share_alike`/`commercial_use`/`redistribution` are three orthogonal axes where `None` means unknown
  rather than false — not a guessable shape. The reporter got it right only by reading
  `SourceRow.model_fields`, i.e. reading our source to learn our schema.

  **It happened again in 0.6.1, five models wide and in three different shapes (RM93/RM96/RM100), which
  is why this entry is now about the SHAPE rather than about `_ALL_MODELS`.** `_ALL_MODELS` was missing
  `ResolutionRow`, `FrequencyRow`, `GeneMetricsRow`, `LiteratureRow` and `GwasEffectRow` — the last
  added one day before the audit that found the hole, so the registry was falling behind faster than it
  was being caught up. Admitting them turned the guard on and it immediately found **seven** more
  fields enforcing a vocabulary without declaring it. The other two shapes are the same failure wearing
  different clothes: `test_validate_agrees_with_compile` walked a literal list of four filenames while
  the registry held seven fact tables, and `net.py` said "the nine policies" in prose while the tree
  carried twelve. **All three are a number or a list somebody has to remember.**

  Two rules fall out, and they are the operative ones now. **Assert an equality over a walked set, never
  a floor** — `assert len(found) >= 9` cannot see three new policies, and the one in `net.py` reported
  the *right* number by accident, because it double-counted a client once per importing module and the
  inflation cancelled the two modules it never opened. A guard whose number is right for the wrong
  reason is worse than one that is merely wrong, because the number reads as confirmation. And **a
  count in prose is a registry nothing iterates**: the fix removed the number from the docstring rather
  than correcting it.

- `@vocabulary-on-field` — **A vocabulary binding lives on the FIELD, and it carries the members — `base.vocabulary`.** The
  authoring reference's vocabulary block used to be a hand-kept dict and drifted twice: it never
  learned about `recommendation_strength`/`phenotype_category` (0.5), and it filed `actionability`
  under `open_recommended` while `VariantRow` *rejects* a non-member — a drift in **closedness**, not
  membership, which is why the marker carries a `closed` flag and not just a list. The marker holds
  the frozenset's members rather than a name to look up, because a registry in `vocab` cannot import
  `pgx` (the cycle `base`'s dependency note exists to avoid) and a registry elsewhere is a second
  hand-kept list. Rule for where a binding goes: **wherever its validator is** — shared validator →
  `base.SHARED_VOCABULARIES`; model-specific validator → that model's `Field(...)`. Never mark a
  field nothing enforces: `StudyRow.chrom` and the PGx `chrom`s run no chrom validator, so they carry
  no marker, and the guard test catches it in both directions.

- `@vocab-separator-slip` — **A closed vocabulary accepts `-` where `_` goes, and canonicalizes — `vocab.match_vocab` (0.6).**
  The enricher CLI normalized `--use non-commercial` on its way in while `SourceRow` refused the
  identical string in a cell, so the surface an author learns the vocabulary from taught a spelling the
  file rejected. A separator slip is *the* slip a hand-written CSV makes, and the human-authorable gate
  says the schema absorbs that cost rather than charging it.

  **The rule has two halves and only the first was being tested (RM95, 0.6.1): accept the slip, and
  STORE the declared member.** Three validators called `check_vocab` for its raising side effect and
  returned the raw input, so `MeasureBinRow(measure_kind="copy-number")` validated and stored a value
  that is not in the vocabulary, *inside `content_signature`* — and then every subclass rejected it,
  because `_EXPECTED_KIND` was compared against that same raw string. The base class accepted what its
  own subclasses refused, with an error naming the canonical form the input already denoted. So: bind
  the return, and compare against the bound value, not the argument. The test that could not see this
  proved `check_vocab` canonicalizes and never asked whether anyone kept the answer; it now walks every
  closed-vocabulary field in the schema through `field_vocabularies` plus pydantic's decorator registry
  and drives each validator with both spellings. `check_vocab` runs the matcher, so every
  vocabulary gets it and nothing keeps a private copy — the CLI's `_use` delegates now. Three
  properties to preserve: the value **as written is tried first** and both swap directions after (a
  future hyphenated member cannot be broken by this); the match **returns the declared member**, so
  what is stored, fact-hashed and compared is never two spellings; and it **widens only** (P3), so a
  value that names nothing still fails with the full list. How sure we are it was worth doing:
  `test_validate_agrees_with_compile` had been using `non-commercial` as its example of an *invalid*
  value.

- `@authored-field-names` — **`model_fields` is NOT the authored surface — generators must use `base.authored_field_names`.**
  `VariantRow.variant_key` and `authored_ident` are declared fields (carried in memory, materialized
  to `weights.parquet`) that the compiler *stamps* and `reverse_module` deliberately never writes
  back. Anything that turns a model into CSV columns for a human — `draft.blank_template`,
  `draft.append_rows`, `reference.authoring_reference` — has to skip them, and it must skip them by
  the field's own `COMPILER_MANAGED` marker, **never by name**: `FrequencyRow.variant_key` is the same
  name and is genuinely authored and required, so a name set hides a column an author must fill. Both
  hand-kept exclusion lists that preceded the marker were wrong — `reference.py`'s named only
  `variant_key` and never learned about `authored_ident`; `draft.py` had none, so it wrote a
  `variants.csv` the compiler then refused to load (`authored_ident` renders as `rsid` and does not
  reload as a `list[str]`). The bug survived a green suite because every drafting test used a PGx or
  binning table, and no model but `VariantRow` has a stamped field. **When adding a drafting provider
  or any new model-driven generator, test it against `variants.csv` specifically.**

- `@specific-rejection` — **A generic rejection is a dead end where a specific one is a fix, and the reason lives beside the
  constant (0.5.4).** `extra="forbid"` refuses every unknown column identically, so three different
  mistakes read the same. There are now three guards layered on it, all the same shape — a
  `mode="before"` validator that raises a *diagnosis* and changes no verdict: `vocab.reject_reserved` (a
  name held against a future release), `normalize.reject_authority_keys` (`namespace`/`owner`/
  `canonical_id`, registry-stamped — the reasons had existed since 0.4.1 with `authoring_reference()` as
  their only reader), and `vocab.reject_misplaced` / `MISPLACED_COLUMN_REASONS` (`source`, which is real
  on the four **generated** tables and on `sources.csv`, and nowhere else). Four rules. **Diagnosing is
  not applying** — the inject-only rule bars the validator from *stripping* one consumer's convention, and
  a message strips nothing, so `strip_authority_keys` stays opt-in. **Key on the model's own fields**, so
  `FrequencyRow.source` cannot be broken by the message describing it. **A misplaced column is not a
  reserved one**: reserved is for names no model has, and conflating them would bar a real column.
  And **prose, not a cross-model registry** — `base` cannot import `spec`/`pgx` (the cycle the vocabulary
  markers avoid) and a hand-kept model list is the drift being unwound; a sentence about a stable table
  role does not rot the way a column list does.

- `@hint-redundancy-bearing` — **A hint may not fill a cell a Class-2 check cross-examines — `hints.REDUNDANCY_BEARING`.** Class 2
  works because two *independently-authored* things must agree. Fill `chrom`/`start` from Ensembl and
  `resolution._verify` compares Ensembl with Ensembl; worse, for an rsid-only row that check never
  runs at all, so the row moves from honestly unverified to apparently verified and the compile
  reports success. Same for `doi` vs `literature._doi_conflicts` and `ref` vs
  `verify_reference_alleles`. `literature` already argued this for one field (Crossref is asked about
  the **authored** DOI, since a derived one "exists by construction"). So a looked-up value comes back
  `applied=False` with a refusal; the only thing `hints` applies is a `normalized` rewrite the model
  already performs silently on load (`DiplotypeRow` swaps its haplotype pair). A `--apply` flag on a
  lookup would ship the parked enricher-co-authoring item without deciding to.

- `@row-move-allowed` — **"It moves the digest" is NOT a reason to refuse a row move — that argument was checked and it
  failed.** Probed: a pure reorder moves `artifact.digest` but leaves `content_signature` untouched
  (order-independent by construction), the compile → reverse → compile fixed point still holds,
  duplicate keys are rejected so order can disambiguate nothing, and **nothing reads the append-only
  prefix property** (one test asserts it; no other code). The decisive point: an author reordering
  rows in their editor is already legal and already moves the digest, so forbidding the tool the same
  move proves too much. Mid-flight digest stability is worth ~nothing — the digest is consumed at
  exactly one moment, *publish*, and every authoring edit changes it anyway. What stays refused is an
  `at=N` index (it buys nothing an editor does not) and a `sort`/`canonicalize` command (every row
  moves, no local reason for any of them). What shipped is `append_rows(..., group_by=…)` /
  `place_rows`: **the tool picks where, the caller never supplies an index.** Shifted rows keep their
  cells byte-for-byte — `_render_existing` re-reads them as text — and `DraftReport.shifted` names them.

- `@ragged-csv-row` — **A ragged CSV row misdiagnoses the column *after* the mistake, and both coordinates were wrong
  (S18, 0.5.4).** `hints.inspect_rows` padded a short row with `""` (indistinguishable from cells left
  empty) and, for a long one, shifted every column from the offender onward and dropped the overflow — so
  an unquoted comma in `conclusion` produced `Input should be a valid boolean` against `unresolved`, whose
  authored value was `false`. The field-count mismatch is reported **before** the type error it explains,
  error for a surplus (data is discarded, and `csv_out` carries the damage forward) and warning for a
  shortfall (padding is recoverable). Padding and truncating stay: a hint describes a broken file rather
  than refusing it. Separately, `Finding` now carries **`line`** — 1-based, header-inclusive, the
  coordinate `validate`/`compile` print — beside `row`, a 0-based data-row index; **added, never
  redefined**, because a consumer already compensating for the old meaning would then break silently. The
  compiler's own loader had the ragged case right all along (`more values than header columns`, with a
  line number), which is what made the hints surface the odd one out.

- `@draft-digest` — **A drafted value that has not moved is a copy that can be ESTABLISHED, and the digest is scoped to
  the CHECKED COLUMN (RM73 provenance half, 0.6).** RM4's skip was a module-level guess keyed on the
  release label, and it named its own hole: a cell edited after the draft is no longer a copy and no
  module-level fact can see it. Each provider now hashes the table it wrote, projected onto the column
  its own cross-check later reads, and stamps `SourceRow.draft_digest`; the check recomputes it
  (`enricher/provenance.py`, `DRAFT_PROJECTIONS` — three entries, guarded by a test). Seven things not
  to redo:
  - **Column, never row.** A ClinVar-drafted module *always* has edited rows — `genotype` is a
    placeholder the human is required to fill — so a whole-row hash never matches and the skip never
    fires once. Scoped to `clin_sig`, filling the stub leaves it alone and editing the call moves it.
  - **Raw CSV cells, never loaded models.** One function serves writer and reader, because two that
    disagreed would not fail, they would silently never match. So it must run at *draft* time, where
    the table is full of `<<REPLACE>>` and `reject_template_placeholders` refuses to load it by design.
    Hence no `variant_key`, no `effective_clin_sig`.
  - **The skip is a CONJUNCTION.** The digest hashes the module's table, not the snapshot, so it is
    silent about currency — a matching digest against a *newer* release is a real comparison. Release
    **and** digest. A **live** source therefore never skips: no release to name.
  - **`merge_sources_file` would have eaten it**, being never-clobber — the same rule that bit
    `dataset` and produced `withdraw_stale_dataset`, one column over. `stamp_draft_digest` restamps
    explicitly, and unlike `dataset` it **re-labels rather than withdraws**: one column cannot name two
    releases, but a digest describes the table as it now stands whatever produced it.
  - **Outside `SOURCE_FACT_FIELDS`**, unlike `dataset`. Which release the annotations came from is part
    of the row's claim about the source; how this module was built is not, and it moves on every
    re-draft. `sources.signature` moves nowhere; `content_signature` untouched.
  - **It closed two tautologies nobody had filed**, which is the reason to audit by *check* rather than
    by provider: `pgx_draft` writes `function_status` out of CPIC and the PGx check compares that
    column against CPIC; `clinpgx_draft` writes `evidence_level` out of ClinPGx and the ClinPGx check
    compares that. Both published a guaranteed `findings=0` into `verification.json` — RM4's
    misinformation inside RM45's proof-of-worked attestation. CPIC was also the only provider recording
    **no `dataset`**; it stamps one now. In `enrich_pgx` the skip is **per leg** so PharmVar still runs,
    and `tautology` sits **last** in `_SKIP_PRECEDENCE` (an absence a reader can act on outranks a
    comparison that could not have failed).
  - **What went away is the point as much as what arrived.** `ClinSigAudit`, the
    copied/authored/no_record bucketing, `clin_sig_audit` and the `mode != "strict"` branch are
    deleted; the check behaves identically in both modes. It changed no verdict — the `copied` bucket
    was an early exit *before* the camp logic, and an exact match agrees with itself. Standing limit:
    a row hand-authored **before** a later re-draft is covered by the new stamp and escapes.
  - **Per occurrence since 0.13 (RM560).** `draft_rows.csv` records the same projection per row
    and release after the append, using multiset subtraction because gene grouping can insert rows
    in the middle. A matching licence release gates its use. An existing record wins over a
    restamp. The first seed trusts an unchanged table digest, so an edit already covered by a
    0.12 restamp still escapes. An interrupted write leaves new rows to compare.
  **The phase boundary shipped too** — see the next bullet.

- `@closure-phase-boundary` — **Authoring now has an END, and it cost one optional block on a document that already existed
  (RM73's phase boundary, 0.6).** RM45 had built almost all of it for another purpose: `verification.json`
  binds `module_hash` over the authored files, the compiler recomputes it every compile, and a mismatch
  drops the whole block. What was missing was a record saying *a human declared this final* rather than
  *a pass ran*. `VerificationDoc.closure` + `just-dna-compiler close` (`compiler.close_module`) is the
  whole of it. Seven things not to redo:
  - **No new file, no new binding, no new proof-of-work.** The closure rides the attestation, so an edit
    after closing un-closes the module for free. A free-standing `closure.json` needs its own staleness
    rule and is dropped silently by `reverse` — the RM51 class. It sits **outside** `pow_digest`'s
    payload (`module_hash|signature|nonce`, unchanged), so closing re-mines nothing and every
    attestation written before 0.6 still verifies.
  - **`validate` stays read-only, and that is the item's own argument turned on itself.** A record
    stamped by whatever happened to execute says only *someone ran a tool*, which is exactly what RM73
    levels at an attestation produced as a by-product. So closing is its own command. `--private-key`
    signs `module_hash` with the existing `signing.sign_digest`; unsigned is legal and still
    change-evident (tamper-*evidence* was always the guarantee).
  - **Refuses an invalid spec, never a warning.** An authored set the compiler will not accept is not
    finished; one carrying an unresolvable rsID or an ungrounded threshold is ordinary, and refusing
    there makes closure unreachable for every module whose findings no authored edit can clear (P5).
  - **`record_verification` had to learn to carry it — the never-clobber trap a THIRD time**, after
    `SourceRow.dataset` and `draft_digest`. That pass rebuilds the document rather than editing it, so
    it dropped the new field by default, silently and in the wrong direction (enrichment writes only
    derived sidecars, which are outside the binding). It carries the closure across **only while the
    binding holds** and **drops rather than re-binds** it otherwise: re-stamping would have the machine
    assert on the author's behalf. Generalize it — when another tier starts writing into a document
    this one rebuilds, ask what the rebuild discards.
  - **Absence warns; a false claim drops the block.** No closure is the state every module was in
    before 0.6, so it warns in both modes and is never `strict`-gated (an unclosed module is perfectly
    reproducible). A *signed* closure whose signature fails drops the whole document. Same asymmetry as
    the symbolic-allele `vrs_id` pair.
  - **Closing KEEPS the document verbatim and adds one block — it does not rebuild it.** The first
    version re-attested, which rewrote `producer` from `just-dna-enricher 0.6.0` to
    `just-dna-compiler 0.6.0` on the three examples carrying real check records: that field names who
    put the **checks**, so the compiler was claiming an enricher's cross-checks, manufactured by an
    unrelated act. Caught by reading the corpus diff, not by a test. Reuse also makes *closing
    re-mines nothing* literally true — the payload is unchanged, so the nonce already found over it is
    still the answer. Generalize it: **when one act writes into a record another act owns, restamp
    nothing that describes the other.**
  - **Whether to warn on absence was decided TWICE, and the reversal is the reusable part.** The first
    answer was silence, because `reverse` cannot re-emit the document, so a closed module's
    `compile → reverse → compile` warns on step 3 where step 1 was silent, and RM44 made
    `manifest.compilation.warnings` a parsed surface. Overturned by two facts: the divergence **costs
    nothing enforceable** (`artifact_digest` is a Merkle root over `_OUTPUT_FILES`, parquet only;
    `manifest.json` is not in it; warnings feed no signature; no round-trip test compares them), and
    without the warning the closure has **no consumer in 0.x at all** — a manifest field read by a
    catalog that does not exist yet is the designed-and-never-delivered shape that let the
    `knows_drug` raise escape. The corpus was closed instead, with a test that fails loudly when an
    authored edit outdates one.
  - **That same probe is what BLOCKS the 1.0 gate**, and the asymmetry must not be flattened: warnings
    being free is a fact about warnings, and a **refusal** is not free. Under the gate a reversed spec
    is unclosed by construction, so step 3 refuses on every module and P7's round trip is enforced by
    tests. `manifest.verification` carries the records but not `difficulty`/`nonce`, so reverse cannot
    rebuild a valid document either. Three candidate answers, undecided, in ROADMAP_1_0 § RM73 (gate
    half) — do not build the gate before picking one.
  Measured, not argued: all sixteen reference examples compile byte-identically on `artifact.digest`
  and `content_signature` before and after being closed.

- `@binding-normalizes-newlines` — **The binding reads `\r\n` as `\n`, and the naive way to build that is a
  no-op that looks like a fix (RM82, 0.6).** Rewriting an authored CSV's line endings changed no value, no
  digest and no signature, and still dropped the attestation and the closure — so an author whose editor
  normalizes newlines, or whose Git does through `core.autocrlf`, un-closed a module without touching a
  cell. Fixed as a byte transform, which is what separates it from the content-aware binding RM45 refused:
  no loader, no parse, no schema knowledge. Five things worth keeping:
  - **`size` is inside the hashed listing, and that is the trap.** `module_binding` *is*
    `artifact_digest`, which hashes `{"name", "sha256", "size"}` per file, and `file_entry` stamps
    `stat().st_size`. A builder that normalized the bytes it hashed while reporting the on-disk size would
    still move the binding — by one byte per line, on **exactly** the files the fix exists for. So
    `integrity.newline_normalized_file_entry` reports the normalized length beside the normalized digest.
    Generalize it: before normalizing a hash's input, list everything else that feeds the same hash.
  - **A distinct function, never a `normalize=True` flag on `file_entries`.** A flag must mean the same
    thing in every function that takes one, and a boolean that silently changes *what a hash is over* ends
    up re-baselining `manifest.inputs[]` for a caller who passed it by habit, with no error and no warning.
  - **The stopping point is chosen, not inherited.** A BOM, trailing whitespace and a missing final newline
    are the obvious next steps and are all refused: newlines are the one difference a *tool* introduces on
    a file the author did not edit, the others are things a human typed. A lone `\r` is left alone for the
    same reason.
  - **`manifest.inputs[]` and `artifact.digest` deliberately do not follow**, so the two now disagree on a
    line-ending rewrite — which is the decision, not an inconsistency to tidy. They answer *are these the
    exact bytes*; the binding answers *is this the same module*. `_read_verification_block`'s docstring
    said the two were "one fact rather than two that can disagree" and had to be corrected with the change.
  - **The cost was predicted as every `module_hash` in existence and measured at 7 of 16.** A binding moves
    only where an authored file really carries `\r\n`, and the corpus half that does is the
    **machine-written** one — `csv.writer` terminates with `\r\n`, so the rewrite an author actually
    performs is the normalization *to* LF. The nine unmoved kept their records, producer and nonce verbatim
    through the re-close; two of the seven dropped four attested check records each, which is the rule
    working rather than a loss to avoid.

- `@rm4-dataset-marker` — **The marker for that skip is MACHINE-written, and `panel:` is deprecated with it (RM4, 0.6).** The
  skip used to key on the author's `panel:` pin. The claim being established is *provenance* — these
  rows came from this snapshot — and the tool that copied them is the authority on it, so
  `clinvar_draft` stamps the release into the `dataset` column of the `clinvar`/**`annotation`** licence
  row it already had to write, and `tautology_reason` recomputes the same label from the snapshot in
  hand. **One function computes it for both sides** (`clinvar.clinvar_dataset_label`) because that drift
  would be silent: a writer and a reader disagreeing about the label do not fail, they just never match.
  Five things to keep straight:
  - **Compile-time gene-panel materialization is dead, not deferred.** The compiler must not create rows
    no curator wrote (the `direction`-from-`state` objection, independent of the digest), and expansion
    at compile leaves `reverse` choosing between the declaration and the rows — neither a fixed point.
    Drafting already serves the want, and **the author's no-op over the drafted subset is still an
    authorial act**.
  - **`panel:` stays until 1.0 with a compiler warning, and auto-removing it on reverse is refused** —
    reverse writes `module_spec.yaml`, so dropping the block moves that file's bytes and breaks the
    round-trip fixed point. Deleting it by hand moves nothing (measured on `apoe_epsilon`: same
    `artifact.digest`, same `content_signature` with and without).
  - **The `annotation` layer, not the source alone.** `enrich()` writes a second `clinvar` row at the
    `resolution` layer for the coordinates it looked up; keying on the source would silence the check on
    every ClinVar-resolved module.
  - **The hole is a mode ladder, because closing it per row costs the whole 90% saving.** A cell edited
    after the draft is no longer a copy and no module-level fact can see it. `best_effort` keeps the
    cheap skip **and names the hole**; `strict` runs `audit_clin_sig` and reports copied / authored /
    conflicting / no_record. Deciding per row in both modes *is* the look-up, which is what the skip
    exists to avoid.
  - **The audit is kept only where drafting was established, and "copied" is allele-exact.** For a
    module that never claimed a draft, a value equal to ClinVar's is merely *consistent* with it;
    calling it "copied" asserts a provenance nobody established (the false-accusation rule that keeps
    the gene/locus check coarse). Same reason nothing is counted copied in the **locus-wide fallback**,
    where the candidates span every ALT and a match may be a sibling allele's call — such a row lands in
    `authored`, which understates rather than misattributing.
  - **A never-clobber merge turns a machine-stamped provenance cell into a stale claim, so it is
    WITHDRAWN.** `merge_sources_csv` keeps an existing row so a curator's hand-written *terms* survive a
    re-run, and `dataset` inherited that the moment RM4 made it load-bearing: widening a panel from a
    newer snapshot left the row naming the older release, in the column `manifest.sources` publishes.
    `licensing.withdraw_stale_dataset` blanks it — **never re-labels**, because a module carrying two
    releases has no single release to name, so the answer is unknown and unknown is withheld — and only
    when rows were actually added, since a re-draft that added none changed no provenance. Generalize
    it: when you make an existing column load-bearing, re-ask whether the rule that writes it was
    designed for the new job.

## Schema evolution: columns, signatures, materialization

- `@optional-column-legal` — **A new OPTIONAL column is minor-legal, and the "digest window" that said otherwise rested on a
  premise that expired in 0.4.1.** The charter now states the rule (P3/P4): a new optional column or
  table is additive; **removal, promotion to required, and retyping** are the major-only moves,
  because those are what break a reader or invalidate published data. Two mechanics behind it, both
  measured rather than argued:
  - **An unset optional column is omitted from `content_signature`** (`model_dump(exclude_none=True)`)
    and the per-input hashes cover authored bytes nothing rewrote — so adding one leaves the **authored**
    identity byte-identical. Only a *recompile's* `artifact.digest` moves, and P4 already scoped that to
    a fixed `compiler_version`. Verified on `pgx_slco1b1_simvastatin`: `content_signature`
    `8173dab7…` unchanged, inputs unchanged, `artifact.digest` `3375adef…` → `cd687baf…`, and
    `compile → reverse → compile` still a fixed point.
  - **`integrity.file_entries` skips missing files**, so a new optional *table* does not even move the
    digest of a module that does not carry it. Still true, and now the weaker of the two facts rather
    than the whole argument.

  **The history, since the charter no longer carries it.** `artifact.digest` (2026-07-06) was the only
  identity when the Constitution was written (2026-07-08), so it carried both jobs — *which bytes are
  these* and *which content is this* — and "a column change is major-only" followed honestly. 0.4.1
  (2026-07-23) split the second job into `content_signature`; the clause was never revisited, and every
  "that column is a 1.0 item" deferral in the living docs descended from it. Amended 2026-08-11. What
  this does **not** license: a required column, a retype, a removal, or filling values into an existing
  column (that one is `reverse`'s problem — see RM43).

- `@three-touch-points` — **Adding an authored column is exactly three touch points, and the third is the one that gets
  missed.** The pydantic model; the compile-side row dict + polars schema in `compiler/parquets.py`; and the
  **reverse-side `fieldnames` list + `_scalar_cell` mapping**. A column missing from the reverse list
  round-trips as silent data loss, which is why every new column gets a round-trip test. Table kinds
  under `TABLE_KINDS` are exempt — `_build_table`/`_write_table_csv` are generic over `model_fields`,
  so `DiplotypeRow.recommendation_strength` needed no compiler change at all.

  **The third is really two, and the halves fail differently** — found adding `StudyRow.curator` (S55,
  RM120). `_write_studies_csv` and `_write_variants_csv` each name their columns in a `fieldnames`
  list **and** fill a row dict, and the phrase "`fieldnames` list + `_scalar_cell` mapping" reads as
  one site. Miss the list and the column is simply absent, which is loud. Miss the **dict** and
  `csv.DictWriter` fills the key with an empty string, so the header is right, every cell is blank,
  the reversed spec re-validates, and the value is gone — the quiet failure of the two. A
  column-presence assertion passes; only the digest fixed-point catches it. The guard that survives
  a future column is behavioural: fill every authored field of the model, round-trip, and assert no
  cell came back empty (`test_every_column_the_studies_writer_declares_is_actually_written`).

- `@derived-not-stored` — **Derived-not-stored is the house pattern for a convenience number**: store the exact parts in the
  CSV, materialize the derived value into parquet as a `@property`, and let it fall away on reverse
  because it is not a model field. `FrequencyRow.allele_frequency` (AC/AN) and
  `StudyRow.neg_log10_p` (mantissa/exponent) both do this. For p-values it is load-bearing rather than
  cosmetic: float64 goes subnormal below ~1e-308 and is flatly `0.0` below ~5e-324, so a single float
  column would render a panel's strongest association as its weakest.

- `@overlay-read-at-inputs-never-at-baselines` — **The enricher may READ the author's overlay and may
  never write through it, and the seam is input-read versus merge-baseline (RM136).** A pass that reads
  a derived table as an *input to something else* must see what the module asserts, or an author's
  correction is honoured by the compiler and re-reported by the enricher forever. A pass that reads its
  **own output file** to merge against it writes that file back, so handing it post-overlay rows bakes
  the correction into the derived table — the author's answer restated as the tier's, which is RM83's
  refusal. Read the file you write, and write what you read. **Never a second `apply_overrides`**:
  `compiler.load_overlay` is public for exactly this, and a copy would drift on the normalization seam
  that already produced one silent P7 break. **Answered is per FIELD** — the overlay must correct the
  cell the finding is about, since per-row lets one correction silence findings the author never looked
  at — and **answered is not agreed**: the pair stays in the denominator with a count beside it, because
  dropping it reports a cleaner module than there is. Wire a check to the answered set one at a time;
  *which cells does this comparison read* is a per-check fact, and guessing it silences a real finding.

- `@baseline-is-the-file-the-commit-overwrites` — **A check that compares against a table its own run
  rewrites has to read it before the commit, and its finding is then observable exactly once
  (RM151).** `clin_sig_authority_calls.csv` is the only place this format keeps what a source said at
  the time, and `write_concordance_tables` replaces it whole — so *what did the archive say when the
  author wrote this answer* is answerable for exactly as long as the run has not committed.
  `enrich()` already stages everything above its commit, for the unrelated reason that a refused
  `strict` run must change nothing, so the read has a place; what it does not have is a test that can
  see it. **Statement order inside one function is invisible to every assertion over a return value**,
  so it is walked: the AST guard asserts the read's line precedes the write's, in the same enclosing
  function, and it was demonstrated failing on a source copy with the two swapped before it was kept.
  Found by the call it must precede rather than by the enclosing function's name — the pipeline has
  been a private helper behind the public `enrich` for a while, and a test naming that helper goes
  green by finding nothing the day it is renamed.

  **Report-once is a limit to state, not to paper over.** The run that notices rewrites the baseline;
  the next one is silent. Persisting it needs the record *bound* to the value it justifies — a column
  recording what the answer was written against — which is an authored-surface change, a minor rather
  than a patch, and exactly the binding RM117's three objections all turned on missing. None of those
  objections is an objection to *noticing* that the value moved, which is why the observation ships
  and the mechanism does not. **And say which table**: this is the only overridable table with a
  recorded prior value, so a general *the value moved* check would be answerable for one and silently
  absent for the rest (`@probe-names-the-table`).

- `@a-set-that-silences-is-narrower-than-one-that-raises` — **The overlay's answered set has two
  readings and they take opposite rules; do not reuse the wrong one (RM151 beside RM136).**
  `overlay_answers` is **per field**: it decides whether a finding may be *silenced*, so it insists
  the overlay corrected the very cell the finding is about, and anything looser silences findings the
  author never looked at — the silent-suppress hole the overlay's own design calls its worst case.
  `overlay_answered_subjects` is **every operation and every field**: it decides whether a finding is
  *raised*, and what it is about is the `reason`, which the model makes mandatory on every row whatever
  the row does — so a per-field rule would have to name a column the reason does not live in. The
  asymmetry is priced: a finding raised too widely costs a reader one line, one silenced too widely
  costs them the finding. Two readers, beside each other, neither derived from the other.

- `@a-generic-refusal-cannot-name-its-own-cause` — **`extra="forbid"` cannot tell a typo from a column
  newer than the reader, and no wording fixes that (RM146).** `[curator]` (ours, 0.6.5) and `[curatr]`
  (a mistake) produce the byte-identical *Extra inputs are not permitted*, and they want opposite
  actions — upgrade the reader, or fix the cell. The information was not in the model, so the repair is
  to put it there: `base.since("0.6.5")` on every field, read by `field_first_seen`. **Per
  `(model, field)`, never per name** — `curator` is `VariantRow` 0.2.0 and `StudyRow` 0.6.5, so a
  name-keyed roster answers one of those wrongly. Three rules for the next one of these. **Measure the
  backfill, never recall it**: parse each release tag's own sources from the **AST** rather than
  importing them, because old code need not import under a current Python. **Guard with an equality
  over the walked registry**, since a floor is satisfied by exactly the state that produced the report
  — and check the *registry's* completeness too, or you get a clean bill about the models it happens to
  know (RM96). **A mechanical edit needs to know what a field is**: the first pass wrapped nine
  `ClassVar` constants in `Field(...)`, which the suite caught, and unwrapping them needed the AST
  again since the multi-line forms are invisible to a regex.

- `@the-signal-may-already-be-firing-with-the-wrong-words` — **Before building an observability
  check, ask whether the state is already observable and merely misdescribed (RM117).** The signal S52
  asked for — *the archive resolved a conflict the author had answered* — was already producing a
  finding, because `clin_sig_concordance.csv` holds contested subjects only and is **rewritten whole**,
  so a subject leaving the record is exactly how an author learns the archive caught up. The overlay
  row answering it then reached nothing and drew the generic *the subject may be mistyped*, put to an
  author whose judgement had just been confirmed. **So the work was stopping a wrong signal, not adding
  a right one** — which is what earns a code of its own rather than a rewording of the generic one, and
  why the test asserts the misleading line is **gone** as well as that the good one appears. Two
  corollaries. **Pin the wording when the wording is the decision**: grep the message for adjudicating
  words on a **word boundary**, not as substrings — the boundary version caught a real slip (*the
  conflict ended rather than that the correction is wrong*, which grades the author's row while
  claiming not to), and the substring version fires on "correction" and proves nothing. And **route by
  a `continue`, not a predicate**, where a table's absence has one reading: handing it to the generic
  classifier means the two ambiguous readings are still what gets printed.

- `@lap-stable-means-a-property-of-the-module` — **"Report it over the overlay rather than over what
  it reached" has exactly one non-tautological reading, and RM137 is the worked example.** An overlay
  `update` on a row the compiler drops matched on lap 1 and warned on lap 2, so a module disagreed with
  its own round trip on a published field. Counting the overlay's `update` rows outright fires on every
  healthy module (`@tautology-zero`); counting the ones that reached nothing *is* the lap-dependent
  original. The stable quantity is a property of the **target** — *could an artifact of this module
  carry that row at all* — computable from data that survives the trip, so it answers the same on both
  laps. **The finding must then fire matched-or-not**: an earlier cut classified only the unmatched set
  and was silently lap-dependent again, because on lap 1 the doomed row is still present and matches.
  **Assert equality BETWEEN the laps, never "lap 2 warns"** — the latter passes on the broken code.
  Two traps in the predicate: share the real function the drop uses (`cited_pmids`, extracted from
  `split_cited_literature`) rather than restating it, and **mirror its guards** — the drop discards
  nothing when a module cites nothing, and a predicate missing that guard turns an unstable true
  positive into a **stable false** one, which is worse. Scope it to where the loss actually is
  (`LOSSY_OVERLAY_TABLES`, asserted as a registry equality); the tables that rebuild whole need none of
  it. And classify **late, in both callers**: the inputs do not exist where the overlay is applied, and
  hoisting a load to reach them reorders a published warnings list for no gain.

- `@a-withhold-cannot-be-delegated-to-a-default-that-is-a-definite-answer` — **`normalize_clin_sig`
  answers `other` for a token it does not model, and `other` is a member of the vocabulary (RM171,
  0.7).** MITOMAP publishes the ClinGen mtDNA VCEP's five classes as bracketed abbreviations, so the
  five became keys in the one shared normalizer — the `@one-normalizer-two-spellings` repair, a third
  spelling of one vocabulary. **RM285 (0.15)** resolved the starred spelling the legend left out.
  Across both tables the star marks a panel VUS alongside MITOMAP's `Cfrm`. The ClinVar expert-panel
  calls agree ([MITOMAP_STATUS §3.4](probes/MITOMAP_STATUS.md#34-what-is-still-undocumented)).
  Keep `[VUS*]` in the status and pass `VUS` to the shared normalizer. Only that exact spelling has
  this evidence. `[VUS+]` and `[VUS-]` leak from a seven-tier in-silico predictor that shares three
  letters. Passing those to the normalizer and expecting the fall-through to withhold is the trap.
  The fall-through is `other`, a **definite** call, so an undocumented token would have been
  recorded as a confident classification rather than as an unknown. The membership test therefore
  runs *before* the normalizer (`mitomap.vcep_clin_sig`), and the snapshot's own provenance counts
  the withheld tokens instead of folding them into the class they resemble. Same shape as
  `@lookup-with-a-default-hides-a-new-member`, one step further: it is not only that the map is the
  first edit, it is that a total function cannot be the place a three-valued answer is decided.

  **The two halves of one source's judgement column can sit on different axes, and only one may be
  mapped.** MITOMAP's `status` is a confirmation token followed by an optional bracket. The bracket is
  somebody else's instrument and normalizes cleanly; the token is MITOMAP's own literature-count
  criterion, and the source states in as many words that it is *not* an assignment of pathogenicity, so
  mapping `Cfrm` onto `pathogenic` would write a judgement the publisher declines to make. Read a
  source's own legend before folding its column into a house vocabulary, and split the column where the
  legend splits it.

- `@lookup-with-a-default-hides-a-new-member` — **A `.get(x, default)` over a vocabulary makes the map
  the FIRST edit when the vocabulary grows, not a follow-up (RM150).**
  `derive.trimmed_state` projects a `direction` into the legacy `state` set through
  `_DIRECTION_TO_STATE.get(direction, "neutral")`. Measured before `contested` was added:
  `trimmed_state("contested")` already returned `"neutral"` — and so does
  `trimmed_state("a string that is not a direction")`. So adding a member to `VALID_DIRECTIONS` and
  stopping there ships a module whose `upgraded()` emits a wrong legacy `state` with nothing failing
  anywhere. **The consequence for the test is the sharp part**: an assertion on the *output*
  (`trimmed_state("contested") == "neutral"`) passes against the unfixed code and measures nothing, so
  the guard has to be an **equality over the walked set** — `set(_DIRECTION_TO_STATE) ==
  VALID_DIRECTIONS` (`@registry-completeness`). Generalize: when a vocabulary gains a member, grep for
  every `.get(` and `dict[...]` keyed on it and ask which ones default rather than raise; those are
  the ones that will be wrong silently. And the mirror map may legitimately gain **nothing** — no
  legacy `state` means *the sources disagree about the sign*, so `_STATE_TO_DIRECTION` is asymmetric
  on purpose and says so at the site, because the asymmetry invites a "fix".

- `@currency-cannot-be-a-column` — **A marker for "this row was superseded" cannot be STORED in a
  merge-not-clobber file, and RM108 is the worked example.** ClinGen's `assertion_id` embeds the
  curation timestamp, so a re-curated assertion arrives under a new id, misses `_merge_key` and is
  appended beside the row it replaces — correctly, since both are true records. The entry filed for it
  said the marking "needs a column, which is additive and minor-legal". Legal it is; workable it is
  not, and the reason only surfaces when you try to write it: **the row that must be marked is the one
  already in the file**, and merge-not-clobber forbids the pass editing it (`@sidecar-authoritative`).
  The marker would therefore be correct on every run *except the one that created the ambiguity*. A
  boolean fails that way; a `superseded_by` pointer fails that way and adds three more — the source
  may publish no id to point at, a twice-superseded row needs an immediate-versus-current rule, and a
  pointer *locates* rather than asserts, which is the line `GENE_VALIDITY_FACT_FIELDS` already draws to
  keep `report_url` outside the fact set. **Generalize it: before adding a column to a derived sidecar,
  ask which run writes it — if the answer is "a later one, into an earlier one's row", it is a
  derivation and not a column** (`@derived-not-stored`). The payoff is not only correctness: nothing
  stored means no signature moves and no existing module recompiles to different bytes.

- `@a-source-recuring-is-not-a-strict-matter` — **The gene-validity currency findings warn in both
  modes and raise in neither, which is the SECOND deliberate departure from the enricher's mode
  ladder** (`@enrichment-is-validation`; `@clinsig-never-escalates` is the first). The governing rule
  is the compiler's, written at the VRS coverage site: *a finding no authored edit could clear is not
  a `strict` matter*. Here the only edit available is deleting a row, which falsifies the record
  rather than repairing it — a curating body re-curating is the source working. Both codes are in
  `CARRIED_WARNING_CODES` for the same reason. **The two findings stay apart**: a superseded row is
  the archive having moved on, an unorderable group is the archive not having said enough to tell, and
  one number meaning two facts is `@unreachable-not-absent`'s shape. And **both edges withhold** — a
  tie on `classification_date`, or any group member stating none, leaves no row current and none
  superseded. Breaking the tie on `assertion_id` was refused: an identifier carries no chronology, so
  sorting on one manufactures a winner out of a spelling.

- `@first-fact-check-on-both-sides` — **RM108's currency check is the first fact-table check the
  pre-flight also runs, so it was the first to arrive twice.** `compile_module` runs `validate_spec`
  whatever its own mode, both reached the identical sentence, and the doubled line doubled
  `warnings_summary`'s count with it — the case `@no-rerun-with-counts` exists about. The fact-handler
  loop now dedupes on the message like every other both-sides check (RM94's idiom), and the rule holds
  rather than being dodged because **both passes read the same post-overlay rows**: `validate_spec`
  applies the overlay in its own loop, so a message embedding a count says the same number on each
  side. When you move a fact check into the pre-flight, check the extend site dedupes.

- `@verbatim-except-order` — **Store a source's value verbatim — EXCEPT when the encoding lies about its own order.** ClinGen's
  dosage codes are `{0,1,2,3,30,40}` where `30` = "autosomal recessive" and `40` = "dosage sensitivity
  unlikely", so sorting the raw numbers ranks `40` above `3` (sufficient evidence). They are decoded to
  `VALID_DOSAGE_SENSITIVITY` terms at the enricher boundary (`vocab.DOSAGE_SENSITIVITY_BY_CODE` holds
  the total mapping). Verbatim is right for an *identity* (a star allele, an accession); it is wrong
  for a code a consumer will sort. Also: that file writes `"Not yet evaluated"` in the
  triplosensitivity column for 210 of 1,520 genes — an absence, and what makes `int(cell)` crash.

- `@axes-passthrough` — **The 0.3 axes are a materialized PASSTHROUGH; the derivation is read-time and Python-only.** The
  compiler copies `direction`/`stat_significance`/`clin_sig` into `weights.parquet` verbatim and never
  fills a blank from `state` — `derive.direction_from_state` invents a direction from the weight sign
  for `state='significant'`, which is sound as a consumer's fallback and a fabricated fact in a
  published table. So every `state`-only module (all four curated Generation-I ports) ships an empty
  `direction`, correctly. **Do not "finish" it at compile**: it asserts what no curator wrote — that is
  the whole objection, and it does not depend on the digest (filling *values* into an existing column is
  not the additive case the charter permits). The live gap is that a
  parquet-side consumer cannot reach `effective_direction`/`upgraded()` at all, and COMPILER.md's
  coverage row ticks both tiers and reads *complete*; filed for 0.5.2 as docs (ROADMAP 0.6 idea-book,
  CONSUMER_SUGGESTIONS S5).

- `@annotations-keys-genotype` — **`annotations.parquet` carries `genotype` AND keys on it (RM80, 0.6).** `variant_key` is not unique
  there and never could be — poly-effect is real — so the consumer's other option (carry what
  distinguishes the rows) was the only one. Carrying it *without* keying on it would be worse than the
  gap: two genotypes sharing a conclusion collapse under the old variant-effect key, so the survivor
  would name one genotype while standing for both, turning a missing answer into a wrong one. With it
  in the key the dedup is provably a no-op (`(variant_key, genotype)` is `VariantRow`'s natural key and
  duplicates are rejected), kept anyway so the function does not silently lean on another's guarantee.
  Reverse reads **which** of three keyings an artifact carries (`ann_key_columns`) instead of one bool,
  and the genotype reconstruction had to move *above* the annotation probe, since `weights.parquet`
  stores the allele list plus `phased` rather than the authored cell.

- `@yaml-version-int` — **`version: 3` in YAML is an INT, and RM17's coercion could not reach it — found by closing 61
  foreign modules (0.6).** `_enforce_semver` coerces the pre-0.4 corpus's `v2`/`3` to SemVer and is
  `mode="after"`, so the field's `str | None` refused an unquoted YAML number first, with *Input should
  be a valid string*. Quoted `'3'` coerced, unquoted `3` did not, and **unquoted is the only way YAML
  spells a number** — the guard written for a corpus was unreachable from the file format that corpus
  is written in. **26 of 61** foreign modules from three other repositories refused on this and nothing
  else, all integers. Now widened at `mode="before"` (P3-legal — it only makes refused values legal).
  A **float** stays refused *with the reason*: YAML reads `1.10` as `1.1`, so the authored text is gone
  before any validator runs and coercing would publish a version nobody wrote — and once `version: 1`
  works, `version: 1.0` failing on a bare type name is the surprise the fix creates. Two general
  lessons: **a `mode="after"` validator cannot rescue a value the field's type rejects first**, so
  check which layer sees the raw input; and **run the corpus you did not write** — this repo's sixteen
  examples all quote their version, so no reference example could ever have caught it.

- `@effective-defaults-hash` — **`content_signature` hashes a variant row's EFFECTIVE `curator`/`method`/`priority`, not its cell
  (RM37, shipped).** `defaults:` in `module_spec.yaml` and a per-row cell are two spellings of one value,
  and `reverse_module` re-emits it in the other place (it infers the module default via `_most_common`
  and blanks the matching cells), so hashing the cell made `compile → reverse → compile` move the
  signature. `compiler._resolve_spec_defaults` folds the defaults in first. **The normalization is the
  load-bearing part and must not be "simplified": a value equal to the `Defaults` model's own field
  default is written back as `None`, so `exclude_none=True` omits it** — the same trick RM36 used for
  `genome_build`, and what keeps existing signatures byte-identical (one of eleven reference examples
  moved). It also fixed an unfiled defect: `defaults:` previously reached the hash by no path at all, so
  two modules differing only in `defaults.curator` hashed **equal**. `priority` needs no special case —
  its model default is `None`, so an unset one stays omitted, and `reverse` still rightly refuses to
  infer a `priority` default (that would fabricate a value for rows that never set one). No reference
  example could catch any of this: all eleven use `defaults:`, so an externally authored module found it
  — the same corpus-uniformity lesson as RM36, on the axis "where the author chose to write it".

- `@an-absent-input-is-the-unknown-arm-and-a-malformed-one-is-the-refusal` — **A tri-state function handed
  `None` for the thing it is asked about answers unknown; handed something present and unreadable, it
  refuses, quoting all of it** (S88, RM183, 2026-09-03).
  `needs_recompile` had three arms — self-interval, uncovered, backwards — and every one of them was
  reached through `release_version(compiled_under).strip()`. `Compilation.compiler_version` is
  `str | None`, so the one input a registry walking foreign manifests is most likely to hold, `None`,
  crashed with `AttributeError` before any arm was reached, while `""` — the same fact — raised
  `ValueError`. The consumer found it reading the integration guide, not running a fuzzer. The repair is
  `@unreachable-not-absent` applied to an *input*: nobody-stamped is a third state beside readable and
  malformed. Absent (`None`, blank) is the unknown arm — `compiled_under=None`, `span=(None, current)`,
  every axis `None` — the answer the table already gives for a release it has no record of. Malformed
  stays a refusal, because quietly answering unknown there would hide a typo behind the silence a real
  gap uses; but the refusal now names the **whole** stamp, since `rsplit(" ", 1)[-1]` had been quoting
  `'(marketplace-server)'` at a caller who wrote `just-dna-compiler 0.6.6 (marketplace-server)`. Two
  things to carry: check the guard at the function that answers, not in the parser other callers share
  (`sweep.py` and `cli.py` call `release_version` on strings they built, and want it strict); and when
  two arms both withhold, assert they are **different objects** — absent and uncovered are both
  `complete=False`, and a consumer grouping unknowns by cause reads `compiled_under`.

## Snapshots, caches and network clients

- `@atomic-sidecar-write` — **A writer that truncates in place leaves a valid short file, and a
  merge-not-clobber table cannot tell that from an honest one (S66, RM128).** Nine sidecar writers
  across the enricher and the format tier all had the shape `open(path, "w")` + `csv.DictWriter`, so a
  kill between the truncate and the last row left a table that parses cleanly and is simply shorter.
  For `resolution.csv` that is the worst possible residue: the next run reads it back and merges on
  `subject`, and three branches in `enrich()` deliberately write **no row** for a subject nothing could
  answer, so a truncated table is byte-indistinguishable from a module whose author resolved less. The
  reported incident had a client-killed run keep going, reach the write, and replace a restored 330-row
  table with 162 rows — after which the module validated, closed and compiled green. Fixed with
  `layout.atomic_writer` / `atomic_write_text` (temp file **in the same directory**, since `os.replace`
  is atomic only within a filesystem; `fsync` before the rename, or a power loss exposes an empty file
  where a complete one was). Three things worth keeping:
  - **The helper lives in `layout.py`, beside *where* a sidecar goes.** How it is put on disk turned
    out to be the same class of fact as where — four parties agreeing on the name buys nothing if a
    killed run leaves half a table under it. That moved the module docstring's own claim (*"it is
    `pathlib` and two tuples of names"*), which was corrected rather than left to drift.
  - **`newline=""` is passed through, never defaulted.** `csv.writer` terminates with `\r\n`, the
    sidecars are hashed inputs on one path, and the attestation's newline normalization (RM82) was
    built around exactly that byte — a helper that quietly changed it would move bindings on the
    machine-written half of the corpus, which is the half that carries CRLF.
  - **Three writers were reported and nine were fixed.** The other six were the same shape reached by
    copying a neighbour, so a fix scoped to the report is `@registry-completeness` waiting to happen;
    the guard walks the set with an AST check and asserts an equality, not a floor.

- `@enrich-is-a-transaction` — **A long pass that persists nothing until its tail is not "risky", it
  is a run whose work does not exist yet (S66, RM128).** `enrich()` had one `if write:` block at the
  bottom and everything above it in memory, so a kill at minute 29 had written zero bytes. The obvious
  repair, checkpointing the table as it goes, trades away a property nobody had written down — that a
  refused `strict` run leaves the module exactly as it was — and the trade turned out to be
  unnecessary. Four things worth keeping:
  - **Stage the answer, commit the table.** What goes to disk as the run proceeds is a journal of what
    each *live link answered* (`rsid → [locus]`), never the assembled `ResolutionRow`. Everything
    downstream of an answer recomputes on the resumed run — the hosting filter, the pseudoautosomal
    selection, `locus_index`, the minted ids — so a flag that changed between the kill and the resume
    changes the table exactly as it would have, and the journal cannot carry a stale derivation. It is
    seeded **between the caches and the live links**, which is what makes *resumed equals uninterrupted*
    a property rather than a hope: a snapshot provisioned in between still wins what it would have won.
    Only *positive* answers are staged; a failed request is unchecked, not absent. And a staged answer
    is honoured **only if the link that produced it would run this time** — the seeding reads the same
    two booleans that gate the live blocks, so a `--no-gnomad` or `--offline` resume drops that link's
    answers instead of stamping a row a first run with those flags could never have written.
  - **Same-directory staging is the correctness condition, not tidiness.** `os.replace` is atomic only
    within a filesystem, and `shutil.move` across a partition degrades to copy-then-delete. Staging
    beside the target makes a cross-device move structurally impossible rather than merely avoided, so
    the test asserts the sibling relationship instead of trusting a comment. `layout.atomic_writer`
    already staged exactly there — this extends a shipped primitive from one file to a whole run.
  - **Write the promise down when you get the chance.** *A refused `strict` run changes nothing* was
    true only because the refusals happened to precede the write block. It is now stated, and asserted
    on the **bytes of a pre-existing table** — "the file is absent" would have passed for a run that
    wrote nothing and for one that wrote and then failed to clean up.
  - **A knob may not mean two things.** `write=True` meaning "at the end" under `strict` and "as we go"
    under `best_effort` was refused in advance (`@flag-means-same`). Under a transaction it means one
    thing everywhere, because committing is the only write — and `write=False` therefore stages nothing
    and takes no lock, since a caller that writes nothing has no window to exclude.

- `@licence-row-inside-the-commit` — **A data table never exists on disk without its licence row; the
  row is part of the table's commit, not a step after it (S98, RM231).** `alphagenome expression` wrote
  12,003 rows of `commercial_use=False` Atlas output, then refused to record its licence row because
  the scaffold's `licensing.csv` carried a `<<REPLACE>>` placeholder, and printed `EXPRESSION FAILED`.
  The compile gate keys on the licence table and nothing else, so those rows did not merely lack
  provenance — they **compiled clean**, as though unrestricted; a module that should be refused had
  become one that is not. Eight passes had the same two-step tail, each written independently, and the
  author of the eighth had read `@enrich-is-a-transaction` while writing it and still split the two,
  because the licence row *did not feel like part of the table*. It is. **The seam is
  `atomic_writer(before_commit=…)`**: the callback runs after the temp file is fsynced and before the
  rename, so the merge refusing removes the temp and a table that fails to serialize never reaches
  the merge. **Two repairs refused.** "Write the licence row first — it is small and idempotent":
  it writes a row for a pass that then contributes nothing, the S77/RM142 false statement in a
  published artifact, and `@write-the-sourcerow`'s converse forbids it. "Validate `licensing.csv` up
  front": taken too (`require_sources_file`, so a placeholder fails in a second instead of after a
  47-minute query), but it narrows the window rather than closing it — a concurrent writer or ENOSPC
  between the two writes reopens it. **The one residual is stated, not hidden**: two files are two
  renames, so a table rename failing after the licence row's has returned leaves the row without the
  data — conservative, and the `OSError` says what landed, which is the consumer's own closing ask.
  The guard walks every function recording a licence row and asserts an **equality**: eight commit
  through the seam and pre-read the table, five are named exempt with a reason — and two of those five
  (`drafting.record_draft_provenance`, `civic_citations.draft_civic_citations`) are the same gap one
  layer over, recorded there as RM228's to close, because the compiler's draft writers are the seam
  that would reach them. **A guard that names a known gap as an exemption with its reason is honest; a
  guard that cannot see it is not.**

  **RM232 closed those two, and the closing is where the design content is.** A drafter has no writer
  of its own — its rows go through the compiler's `draft.append_rows` / `append_partial_rows`, which
  now take the same `before_commit`. The callback fires **per file that actually writes**, and the two
  cheaper placements are both wrong for reasons worth keeping: *hoisting the merge ahead of the
  appends* fails because `covered` is `added`-or-`already_present` and the outcome vocabulary also has
  `differs`, `appended_unkeyed` and `invalid`, so a run whose rows all `differ` covers nothing and owes
  no row — and that cannot be known before the append is attempted; *binding it to the first or the
  last append* fails because whichever one you pick may be the run's no-op, leaving another table
  committed unlicensed. Per-file is safe only because the merge is never-clobber, which is a property
  to assert rather than assume. The recorder keeps its tail call for the run that covered something and
  wrote nothing, and keeps the stale-label withdrawal and the projection restamp with it: those are
  answers about the **run**, and only the row is about the table.

  **The AST guard needed a distinction the first version did not have**: a function's *own* calls
  versus a nested `def`'s. Without it, a pass that moved its merge into a `before_commit` closure read
  as making a bare recorder call — the guard flagged the very shape it was asking for. Descend into
  lambdas (that is how eight of the nine spell it), stop at a nested `def`, and resolve a callback
  passed by name, so a callback that is *defined and never passed* still reads as bare, which is
  exactly the bug it would be. The other end is a second walk: **every** `append_*` call carries a
  `before_commit`, 11 of them, demonstrated failing on all 11 before the change rather than asserted to
  have caught it.

  **Three pure reads had to move up** (`clinvar_draft` and `pubmind_draft`'s release label,
  `clinpgx_draft`'s licence text): the row lands inside the first write, so everything the row states
  must be known before it. The warnings those reads can raise stayed exactly where they were, gated as
  they were — hoisting a read is behaviour-preserving, hoisting the warning beside it is not.

- `@flock-not-a-lockfile` — **A lock left behind by exactly the kill it exists for is worse than no
  lock (RM128).** Two concurrent `enrich` runs over one spec directory were last-writer-wins over a
  merge with neither knowing; a zombie run once replaced a restored 330-row table with 162 rows, after
  which the module validated, closed and compiled green. A **lockfile** is the obvious repair and it is
  wrong: the kill this item is about leaves one behind, blocking every subsequent run, and the
  staleness rule that would fix that is a clock (`@hash-the-probe` — guard the plan, not the clock).
  `fcntl.flock` on the spec directory's own descriptor dies with the process, so nothing goes stale and
  nothing needs cleaning up. **Non-blocking**: a run silently waiting half an hour behind a zombie is
  its own unattended failure, and the refusal is accurate by construction since the lock is only ever
  held by something alive. **The degradation is owed and is documented rather than silent** — no
  `fcntl` on a non-POSIX platform, or a filesystem answering `ENOLCK`/`EOPNOTSUPP`, logs that the run
  is *not* excluded from a concurrent one, and both branches are reached by tests because an unreached
  refusal branch is not an API. `flock` is untested here on the network filesystems a consumer may use,
  and ENRICHER says so where a consumer meets it.

- `@progress-unit-is-subjects` — **The unit a progress callback reports is a contract, so argue it
  rather than guessing (RM128).** `enrich`'s resolver chain is batched inside `resolver.py` rather than
  being a per-subject loop, so `(done, total)` could have counted subjects, links or phases, and P3
  keeps whichever was shipped working forever. Subjects, for three reasons that compose: the incident
  is an **idle timeout** (both reported runs died at 1800 s with essentially every variant resolved),
  so the caller needs a keepalive with monotonic progress — which rules out phases, since a 29-minute
  phase emits nothing and the timeout fires anyway; **`total` must be known up front** for the number to
  render, and the subject count is while the link count is not; and subjects are the only unit an
  author's mental model already has, where publishing a link count would make a refactor of
  `resolver.py` a contract change. No protocol was added because none was asked for. Monotonicity is
  **structural** — `done` is the size of a set that only grows — and the assembly loop touches every
  subject, so the last report is always `(total, total)` rather than wherever the links ran out.

- `@currency-asks-the-source-not-the-cache` — **A "has my source moved" check must ask the source, and
  a label only compares against a label of its own kind (RM85).** `SourceRow.dataset` recorded which
  release a module's rows came from and nothing acted on it, so `enrich --verify-datasets` now compares
  it against the release the source publishes now. Three things about the shape, each one a repair that
  looked obvious and is wrong. **The current release comes over the wire, never from the provisioned
  snapshot's `release.json`** — that snapshot is very often the one the module was drafted from, so the
  cheap version of this check would compare a value against its own origin and report a confident clean
  bill, the same self-agreement `--rederive` had to be stopped from doing one flag over. **A digest
  label and a stated-date label do not compare**: `clinvar_dataset_label` falls back to
  `clinvar_sha256:…` when the VCF header states no date, so the two forms name one release space in two
  spellings and equality across them means nothing — uncomparable is `no_reference`, and reporting it as
  *behind* would send an author to re-draft a module that may already be current. **And the tri-state
  has to survive the aggregation**: an unaskable leg is named in the record's `detail` and counted into
  neither `subjects` nor `findings`, because a coverage figure whose denominator is stated elsewhere is
  the defect `_vrs_coverage` exists for. The `strict` gate is written over the superseded set alone for
  the `unreachable_rsids` reason — nothing an author edits clears a failed request, so escalating one
  would make `--offline --strict` impossible forever. **The reach is the honest limit**: only ClinVar
  publishes a release label this tier can read in the namespace it records, so one probe ships in a
  registry derived from `default_probes`, and every other source reports `unsupported` — which is *this
  tool cannot ask*, never *you are up to date*.

- `@rederive-never-shortens` — **A re-derivation that drops what it could not ask about is the
  corruption it was meant to detect (RM83's residue, in RM128).** `enrich --rederive` re-asks every
  recorded subject and reports what moved — MODULE_LIFECYCLE § 5.1's canary, which merge-not-clobber
  had made unperformable. The hole is that the three branches deliberately writing **no row** for an
  unanswerable subject fire under `--rederive` too, so an offline re-derivation would commit a table
  with nothing in it and nothing downstream could tell that from a module whose author resolved less.
  So: a recorded subject **answered** this run replaces (including answered-and-absent, which writes a
  `not_found` row); one that could **not be asked** keeps exactly the rows it had, and the carry-forward
  warns naming them — scoped to subjects the spec still names, since an ordinary run prunes a recorded
  row whose variant the author deleted and `--rederive` must not resurrect it. **A re-derivation also
  resumes only another re-derivation**: after a gap-filling run commits, its staged answers are exactly
  what produced the recorded table, so seeding them would compare that table against its own provenance
  and report a clean bill for the subjects being re-checked — which `--keep-staging` would otherwise
  make easy to walk into. Two more things worth keeping: the report is `None` when nobody re-derived and
  `[]` when nothing moved — only a real difference prints, since a comparison whose empty result is the
  normal case must not announce a zero; and the honest limit is stated rather than hidden, because
  `rm` plus a re-run re-derives just as correctly and reports **nothing**, having destroyed the old
  values before the fresh ones arrive.

- `@gnomad-rate-limits` — **Rate limits are load-bearing in `gnomad.py`.** 10 requests/IP/60s, so everything is batched (20
  aliases; 29 returns HTTP 400) behind a 6s pacing gate on an **injectable clock** — tests prove the
  interval without really sleeping. Per-alias GraphQL errors must never sink a batch; a *pathless* error
  must raise (it's our broken query, and swallowing it looks like "nothing found") — **except a pathless
  error that says a record is simply absent.** gnomAD answers an unknown `variantId` with
  `{"message": "Variant not found"}` and **no `path` key**, while still returning `data` with a `null` at
  that alias, so the absence is already fully expressed by the node and the error is commentary. Treating
  it as fatal made `frequencies` die with a traceback on any module carrying a variant gnomAD lacks —
  which is ordinary, and is what `VALID_FREQUENCY_STATUS.not_found` exists for. `_ABSENCE_MESSAGES` is the
  narrow exemption, matched on the message because with no path there is nothing else to match on. **A second
  exception came in 2026-12 (RM631):** gnomAD now sends "Multiple variants found" pathless too, and out of alias
  order, so it names no alias and the batch raised whole. It is an answer only to `resolve_rsids`, which names it
  (`_post_batch(per_subject=...)`) and reroutes every `null` node of that batch with no error of its own through
  `variant_search`; an absent rsID costs one place there and comes back empty. Mapping the errors to aliases by
  order was refused (the probe saw them out of order), and so was matching it as an absence (rs334 would read
  `not_found`, silently). The recorded fixture carried a `path`, which is what kept the tests green. The
  general lesson: "pathless ⇒ our bug" was a premise about the API, not a law — check what the API
  actually does before deriving severity from a field's absence.

- `@constraint-two-releases` — **The two gene-constraint routes are two routes, and only one names its release.** The
  snapshot is the release it was built from (`gnomad_v<release>_constraint`, read off gnomAD's own file name);
  the live `gnomad_constraint` API field is whatever gnomAD serves today and its answer names no release, so
  its rows say `gnomad_api_constraint`. They carry different `dataset` labels, and `dataset` is inside the
  fact set. Don't "fix" a test that asserts they differ.

  **This entry said the API serves v2.1.1 from 0.5.0 to RM417, and it was a recall, never a measurement.**
  gnomAD 4.1.1 (2026-03-25) had already recomputed constraint; on 2026-11-07 the 4.1.2 bulk file gave BRCA1
  and MYH7 the exact numbers the 0.5.0 note had called v2.1.1, and the API answered chrX's DMD (no release
  before 4.1.1 has chrX constraint) with 4.1.2's values to every digit. The pm sized RM410 on this entry
  ("the live API serves v2.1.1, so the two-routes check is already answered"), and it held until someone
  probed. Two rules come out of it: a release named for a source that does not name one is a guess, so the
  label names the route instead; and an entry here that states a fact about a live service is a claim with
  a date, to be re-measured before a decision rests on it (`@a-disagreement-with-a-document-may-be-in-the-instrument`).

- `@suppression-from-merge-key` — **A pass's fetch-suppression set must be DERIVED from the merge key,
  never restated beside it.** `enrich_gene_metrics` merges on `(gene, dataset)` and decided "already
  done" with `source.startswith("gnomad")` — a proxy for the key, and the two disagree exactly where it
  matters: a hand-written correction honestly recording `source="manual"` did not mark its gene done,
  the fetch ran anyway, and the sidecar came back with **two rows under one merge key** contradicting
  each other. Nothing downstream reports that — the fact tables have no duplicate rule (RM107's
  neighbour), so the manifest publishes both as ordinary. `clingen.py`, the sibling pass in the same
  package, always tested `(gene, dataset) in existing`; the shape was understood and simply not applied.
  The scoping half is the part to get right rather than skip: `done` asks whether a row sits under a key
  **this pass would write**, which is the gene plus one of the two dataset labels it writes — keying on
  the gene alone is the older bug in the other direction, where a second authority's ClinGen dosage row
  looked like this pass's own work and suppressed the fetch. Same family as `@draft-appends` and
  `@fieldnames-from-model`: derive, don't restate. (RM109.)

- `@empty-work-is-a-path` — **The run with nothing to do is a code path, and the merge passes' documented
  one.** `enrich_gene_metrics` bound `reference` inside `if wanted:` and read it unconditionally below,
  so the **idempotent re-run** — every gene already has a row, which is what merge-not-clobber promises
  is safe — and any module with no `variants.csv` raised `UnboundLocalError` out of the pass. Worse than
  a crash: it is outside `GeneMetricsEnrichmentError`, so the single `except` RM101 built for this exact
  caller caught nothing. Every existing merge test re-ran with `wanted` non-empty, which is how a green
  2859-test suite never saw it. When a pass is documented as re-runnable, **run it twice on a table it
  has already filled**, and once on a module that gives it nothing to want. (RM104.)

- `@duckdb-vs-polars` — **Read snapshots with duckdb, not polars — but NOT for the reason this bullet used to give.**
  `polars` is `[dev]` in the enricher (builders only) and `duckdb` is core, so the convention is: builder
  in polars, runtime pass in duckdb. `clinvar.py` had it right; `clinpgx.py` first read its snapshot with
  polars. **The stated justification was checked in the 0.5 audit and is false**: `just-dna-compiler`
  requires `polars` *unconditionally* and the enricher requires the compiler, so polars is present on
  every enricher install and no runtime pass was ever unusable on a plain
  `pip install just-dna-enricher`. Keep the convention anyway — it is what keeps the enricher's declared
  dependency set honest about what its runtime actually needs, so the tier could stop pulling polars
  transitively without every pass breaking — but do not repeat the broken-install claim, and do not
  reason from it when judging a new pass.

- `@hash-the-probe` — **A batch lookup must HASH its probe, and the cost is in the BINDING, not the join (0.5.2).** DuckDB
  cannot fold a disjunction of equality *conjunctions* into a hash probe, so
  `WHERE (chrom=? AND start=? AND ref=? AND alt=?) OR …` is evaluated against every row: cost grows
  with `alleles × rows` and a 297-gene panel ran two hours at 12% CPU looking like a deadlock. Fixed by
  `resolver.probe_table` (temp table + join) — 88 s → 0.21 s on 5,000 alleles against the real 4.4M-row
  snapshot. Four things not to redo. **A single-column list is already fine as `IN (…)`** (it is pushed
  into the parquet reader; `x = ? OR x = ? OR …` is not, so `select_by_gene` was 20.9 s → 6.6 s) —
  `_lookup_positions_by_rsid` and `citations_for` were always correct and must be left alone. **The
  probe rows are rendered as escaped SQL literals on purpose**: measured, same query and data, literals
  0.21 s / composite-key `IN (?, …)` 1.04 s / parameterized `UNNEST(?::VARCHAR[])` 3.51 s /
  `executemany` 8.6 s, so parameterizing it back gives up most of the win. **Benchmark on a spread
  sample** — a `LIMIT 5000` sample is clustered on one contig where row-group statistics prune the
  OR-chain, and the first measurement therefore read ~1×. **Guard the plan, not the clock**:
  `test_query_shapes.py` asserts `EXPLAIN` contains a hash join, and separately times both shapes in
  one process so a slow runner moves both numbers together (the joined one at its best of three: a single stall
  on a CI runner took a 20-fold margin to 4.9 and turned `main` red on a docs-only commit, 2026-12-16).

- `@default-arg-before-setup` — **`_cache_dir` loads the `.env` itself, and that one ordering fixed three reports (0.5.2).**
  `_resolve_parquet_cache` calls `load_env()` inside itself, but each `resolve_*_reference` passed
  `default_*_cache_dir()` as an *argument* — evaluated first — so with the base set only in `.env` the
  **first** resolve in a process returned `None` and every later one was correct. That asymmetry is the
  whole explanation for `cache pull` writing where `cache status` does not look, `draft-panel --offline`
  refusing a present snapshot, and a test module whose first skip-guard silently skipped. The durable
  rule: **a default computed as an argument is computed before the callee's setup runs** — if the callee
  loads configuration, the default belongs inside it.

- `@dogfood-data-ignored` — **Dogfood data is git-ignored** (`/data/` now in `.gitignore`): local ClinVar VCF at
  `/data/just-dna-cache/clinvar/clinvar_GRCh38.vcf.gz` (2026-06-27); the built snapshot the example used
  is `data/interim/clinvar`. (`resolution.csv` was provisional while 0.5 was unpublished, which is what
  made `artifact.digest` changes for alt-bearing coordinate modules acceptable. **0.5.0 shipped on
  2026-08-07 and it is frozen now** — see *A new OPTIONAL column is minor-legal* under **Schema evolution** below.)

- `@snapshot-accumulates` — **A PUBLISHED snapshot accumulates — provisioning must fetch only its own files.** The publisher adds
  and never deletes, so `just-dna-seq/clinvar/data` still carries a 159 MB `clinvar.parquet` from the
  single-file era beside the 25 `clinvar-chr*.parquet`; its columns are the raw VCF INFO fields
  (`clnsig`, `clnrevstat`), the readers glob `data/*.parquet`, and one foreign file therefore puts two
  schemas under one DuckDB relation and kills every query with `Referenced column "clin_sig" not found`.
  `download._{ENSEMBL,CLINVAR,CONSTRAINT}_FILES` is the glob each `ensure_*` filters on; don't widen one
  to `*.parquet`. The same failure arrives locally from an **old builder** — if a cache errors with
  "present but not queryable", check `data/` for a file the current builder would not write, and rebuild.

- `@snapshot-layout-locations` — **The snapshot layout lives in `locations`, because FOUR parties must agree on it.** Builder writes,
  publisher uploads, provisioner fetches, reader queries — `SNAPSHOT_DATA_DIRNAME`,
  `SNAPSHOT_SIDECAR_DIRNAMES`, `CITATIONS_DIRNAME`, `RELEASE_FILENAME`. Every disagreement so far was
  silent: `release.json` was uploaded and never fetched, `citations/` was built and never published (so a
  *downloaded* snapshot had no PMIDs and `draft-panel` could not produce a compilable module for its
  users), and `CITATIONS_DIRNAME` was declared twice. A sidecar is a **sibling** of `data/`, never inside
  it — the readers glob `data/*.parquet`. Absence is normal at both ends: only ClinVar has a sidecar, and
  only after `clinvar citations`.

  **Since 0.8 the layout is the format tier's (RM303, 2026-11-04).** The names, `SnapshotRelease` (the
  model of `release.json`) and its reader moved to `just_dna_format.snapshot`, because six parties had
  to agree and the names lived in the network tier, and because fourteen hand-written `release.json`
  dicts had drifted (`rows`/`row_count`, `licence`/`license`, a ClinVar release with no `dataset`).
  `locations` imports the names. A builder writes the record with `write_release(out_dir,
  SnapshotRelease(...))`; `test_release_json_through_the_model.py` refuses any builder that spells
  `release.json` outside an import or an `.unlink`. Old spellings are read, never written.

  **The model fixed the spellings and left the order (RM369, 2026-11-04).** Every builder still swapped
  its payload in and wrote the record after, so a crash between the two left new bytes under the old
  record, which every reader believed. STRchive alone unlinked first, with a comment saying why, and the
  guard had a test blessing exactly that unlink: the right shape was in the tree, as one builder's local
  habit. It is now the only shape: `begin_snapshot_write(out_dir)` withdraws the record and returns the
  handle whose `commit` is a builder's only route to the writer. The repair refused was the strong one,
  staging the whole snapshot and swapping it once: a directory cannot be renamed over a non-empty one,
  so the swap is two renames with an absent snapshot between them, which is the same "no description"
  state for a rewrite of sixteen builders' path plumbing. **Place the withdrawal immediately before
  the payload moves, never at the top of a build:** CPIC's build fetches over the network first, and a
  withdrawal at the top would strip a whole, valid snapshot of its record on every transport failure.
  The order is checked by running the builder (`test_a_build_withdraws_its_description_first.py`), not
  by the AST walk, which can say a builder opens a write but not where. The same round typed the four
  keys readers acted on out of `extra` (`parts_read`, `parts_total`, `source_release`, `vrs_version`):
  an extra key is read untyped, and `getattr(release, "x", None)` turns a typo into an absence.

- `@release-json-provenance` — **Publishing a second artifact makes provenance a question — answer it in `release.json`.** ClinVar
  publishes `var_citations.txt` on its own cadence, so a snapshot can carry records and citations from
  different releases; `build_citations` merges its own block (read-modify-write, so the VCF's keys
  survive) and hashes the input when no caller supplied a digest. Recording `null` with the bytes on disk
  is an unknown you chose not to establish, and `source_sha256` is what RM4's `reference_sha256` pins
  against. An unreadable `release.json` is reported and left alone — a provenance failure is not a data
  failure, so the table is still written.

- `@current-discovers-a-version-a-directory-pins` — **A source's `latest` pointer is read to *discover*
  a version and never to *download* from, and the file that names the version is not the file that names
  the provenance (RM168).** MANE serves `MANE_human/current/` beside `release_1.5/` … `release_0.5/`,
  and the whole complaint the item was filed under is a numbering frame pinned in prose that nothing
  would notice going stale. Pinning `current/` reproduces that in code: the build is reproducible until
  the day it silently is not. So `discover_current_release()` spends one request on `current/`'s 96-byte
  `README_versions.txt`, reads `MANE Version`, and everything after that is fetched from
  `release_<version>/`. The mutable path is named as its own constant, which is what makes "nothing
  downloads from here" a checkable claim rather than a comment.

  **Two things fall out that are easy to get backwards.** *(1) Deriving the release from a filename is
  the rejected repair, and the reason is information rather than taste*: every MANE filename carries the
  version, so parsing one looks free — but `README_versions.txt` also states the NCBI RefSeq annotation
  release and the Ensembl release, and **neither appears in any filename**. Parsing a name reconstructs
  *less* than the source hands over (`@probe-the-real-file` run backwards). It is copied label for label,
  parsed generically, so a fourth line MANE adds travels through instead of being dropped by a reader
  that knew three names. *(2) A version file handed over on local disk establishes which release the
  bytes **claim** to be, and not where they came from.* An early cut wrote the versioned directory URL
  into `source_url` for a build whose inputs never left the operator's laptop — a provenance the build
  never saw, in the one file whose job is to pin one. `source_url`/`etag`/`last_modified` are per input
  and null on a local build, `release_url` names the directory actually fetched from, and the CLI refuses
  a bare `--release` beside local files for the same reason: that would be our claim about somebody
  else's bytes, where `--versions` is the source's own.

- `@publisher-allowlist-derived` — **The publisher's allowlist is DERIVED from the artifact's own file
  list, never hand-kept — and what it drops, the manifest still attests.** `upload._ALLOW_PATTERNS` was
  `weights`/`annotations`/`studies.parquet` plus the manifest, logo and readme: written when a module
  *meant* a SNP core, and left standing when RM2 made the SNP core optional four releases earlier. So
  neither of the nine 0.4-family parquets nor any of the six derived-fact tables was ever uploaded.
  Measured over the sixteen reference examples (S35/RM89): **seven refused outright** and **eight
  published an artifact whose digest could not be verified**, because `manifest.artifact.files` states a
  name, a sha256 and a size per parquet and `artifact.digest` is a Merkle root over exactly those — so
  the manifest was a **false claim about bytes that are not there**. Only a bare SNP core with no
  sidecar was correct. `sources.parquet` was dropped every time it existed, taking the licence terms and
  the attribution obligation with it, which is the half the consumer found from their end.
  **Three things to carry.** *(1)* It is `@fieldnames-from-model` one tier out: `_ALLOW_PATTERNS` now
  imports `compiler.ARTIFACT_PARQUETS`, so a new table family reaches the publisher in the commit that
  adds it. *(2)* **Widen a stale gate with a POSITIVE rule, never by deleting the constant** — dropping
  the required set alone would have published `manifest.json` + README with no data, silent and worse
  than the refusal. The three that replaced it: the plan carries everything the manifest attests;
  `weights.parquet` never travels alone; at least one `LEAD_PARQUETS` member is present. *(3)* The first
  of those is a **self-check** — comparing the plan against the artifact's own attestation is what makes
  a second drift impossible rather than merely unlikely. An absent or unreadable `manifest.json` still
  **withholds** (tri-state, like RM84's `version_unknown_reason`), so a directory without one stays
  publishable.
  **The logo half was the last hand-spelled member, and it was wrong (RM105).** `logo.png`/`logo.jpg`
  sat there while `manifest.LOGO_EXTENSIONS` admits `jpeg` and `_collect_logo` picks the first in
  `sorted()` order — so **`jpeg` wins**, and the one spelling discovery prefers was the one the
  publisher dropped. Two lessons past the fix. The skew was **named twice and owned by nobody**: the
  CHANGELOG entry that introduced the derived allowlist mentions it, and a code comment deferred it
  ("widening it is not this item's decision"), which is how a known defect survives two releases — if
  you defer a neighbouring gap, file it as an `RMn` in the same commit. And `verify_manifest(check_logo=True)`
  does **not** catch it, because an absent file is not a failure there: an attestation check that
  tolerates absence cannot substitute for the publisher carrying the file. Test it as **set equality**
  over `LOGO_EXTENSIONS` — a floor passed, two of three already being listed.
  **The list was still a second statement of the manifest, and RM353 retired it to a fallback.**
  `manifest.provenance` named and hashed `provenance.json` and no list held it, so it never travelled;
  the guard read only `artifact.digest`, which excludes every optional file, so a logs-only republish
  replaced a version's logs unasked. Both were one defect: the plan and the guard each held their own
  idea of what a module is. Now both read one helper over the five declaring fields, and the list
  answers only when the manifest cannot. A field that is not a `FileEntry` (`provenance` carries
  `file` + `sha256`) is the one a `FileEntry` walk misses — walk the fields, not the type. And **a name
  handed to the hub is a pattern**: `allow_patterns` and `delete_patterns` are `fnmatch`ed, so every
  list of names goes through one escaping helper, deletions included.

- `@off-switch-needs-a-probe` — **A knob's disabling value is its own case, and reading the code is not
  running it.** Two instances a day apart, and neither was visible in review. The watcher's `BRANCH`
  knob was spelled `${BRANCH:-main}`, which treats an explicitly empty value as unset — so `BRANCH=`,
  the one thing anybody would type to turn the branch-pause off, silently restored `main` and enabled
  it instead; `${BRANCH-main}` is the fix, and the two spellings differ for exactly one value, the one
  no test reaches by accident. Then S39: `resolve_*_reference(load_dotenv_file=False)` loaded the
  `.env` anyway, in **all six** resolvers, because each passes `default_*_cache_dir()` as an
  *argument* and that helper's `load_env()` was unconditional — so the load happened before the
  resolver had looked at its own flag (`@default-arg-before-setup` wearing a different hat). The
  parameter had existed for two releases, was named in six signatures, and did nothing.
  The rule is procedural rather than structural: **run the disabling value.** A knob is not tested by
  a test that passes the enabling value and a test that passes nothing, because those are the same
  path; and a flag threaded through a call chain needs the probe at the *outermost* caller, since that
  is where an eagerly-evaluated default can outflank it. Where the knob is a parameter, walk the
  family and assert every member accepts it rather than listing the ones you remember
  (`@registry-completeness`) — a seventh snapshot's resolver is how this reopens.

- `@ensure-must-be-called` — **A snapshot's `ensure_*` must actually be CALLED — check the pass, not just the function.** Three
  instances so far, all the same shape. `ensure_constraint_snapshot` shipped with the ClinVar
  generalization and had no caller for a whole release, so `gene-metrics` on a plain install skipped the
  v4.1 snapshot entirely and recorded the live API's **v2.1.1** numbers while warning about the
  difference. `draft_gene_panel` *required* `snapshot=`, so the published ClinVar snapshot could not reach
  an author at all — they had to build 4.4M records from a 200 MB VCF first, which is why the published
  citations were useless to anyone who had not. And `citations/` itself was built, never published. When
  a resource becomes fetchable, grep for who asks. The shape to copy is `enrich()`'s: provision when the
  local resolve returns `None` and the run is not `offline`, degrade to the next link on failure (or raise
  where there is no next link — an empty draft reads as "the source has nothing for this gene"), and add
  no second CLI flag — `--offline` is the switch. An explicit path stays the inject-only escape hatch and
  is never second-guessed. And `release.json` travels with the parquet
  (`locations.RELEASE_FILENAME`, shared by `upload` and `download`) because `source_sha256` is what RM4's
  `reference_sha256` pins against; a cache that cannot state its release is not a pinnable reference.

- `@network-tests-optin` — **Network tests are opt-in:** `JUST_DNA_NETWORK_TESTS=1` runs the live gnomAD query, the seqrepo
  refget re-derivation, and indel-normalization round-trips. They pass; they just aren't run by default.

  **And since RM391 the rest are refused, at the transport.** For a release nothing enforced the rule
  but the habit of the test writer: the 0.8 audit (round 2) ran the suite with sockets and DNS refused
  and found 31 tests in 7 files asking ClinGen, Ensembl REST, eutils and the seqrepo proxy, every one of
  them still green. Each client is written to turn a refused connection into its own *unreachable*, and
  each test was content with that, so a suite whose answers came from whatever a remote service said
  that day passed offline too, which is exactly why nobody saw it. RM372 had fenced one client (the HF
  hub) by name, which is the per-client shape the next client walks past. The root `conftest.py` now
  fences `socket.getaddrinfo`, `socket.socket.connect`/`connect_ex` and gRPC's channel constructors
  (its C core opens sockets no Python patch sees), for every host but this machine. Three choices are
  the point, and each has a failed alternative behind it: it raises `NetworkReachedInTests`, a
  `RuntimeError` no transport maps, because an `OSError` is translated into "unreachable" and the test
  passes (the audit's own probe, `ConnectionRefusedError`, measured exactly that); it **records** the
  reach and fails a test at teardown when the body passed anyway, because `SequenceProxy.proxy()`'s
  broad `except` swallows even a `RuntimeError`, and so does a citation lookup (seven of the 31 passed
  their body that way), and a reach no test's teardown can claim (a module fixture's finalizer) fails
  the run at session end under the test that made it; and it
  reports a reach that already failed the test once, not twice. `test_the_network_is_fenced.py` drives
  every transport into it and holds the enricher's imported transports equal to the set it drives.
  `JUST_DNA_NETWORK_GUARD_LOG=<file>` lists the reaching tests. What the 31 wanted was nearly always
  an incidental pass: `verify_ref` (seqrepo) and `verify_rsids` (eutils) are on by default, and
  `enrich()` has no flag for its live-Ensembl link, so a test meaning "no network" passes
  `offline=True`, and a test about one pass turns the others off or injects their clients.
  **A live test carries `@pytest.mark.network`** (the root conftest's marker), whose skip asks the
  fence's own `network_opted_in`: exactly `1`. Most live tests had tested the variable for truth,
  so `JUST_DNA_NETWORK_TESTS=0` ran them into a fence that refused them; a walk over the test trees
  (`test_every_live_test_skips_on_the_fences_reading_of_the_opt_in`) now refuses a truthy read.

- `@flag-means-same` — **A flag must mean the same thing in every function that takes one (RM39).** `enrich_dosage_sensitivity`
  was the only pass without `offline`, so a caller running the family under one switch had to know, out
  of band, that one member ignored it — and the cost of forgetting was silent egress from a path the
  docs call zero-egress. The shape to copy is `enrich_frequencies`: a **no-op with a warning**, reported
  as `skipped_offline`, which is a first-class answer distinct from "ran and found nothing" and from a
  failure. An *injected* payload (`curation_text=`) still wins — handing over bytes you already hold is
  not egress, and refusing it would break the inject-only escape hatch. Corollary from the same round:
  **"a flag with one legal value" is a claim about the current wiring, not about the function.** That
  was the standing reason `enrich_clinpgx` had no `offline`, and RM38 gave it a second value the same
  week — re-ask the question whenever the wiring changes.

- `@dont-discard-computed` — **A number this workspace computes and discards gets recomputed by every consumer (RM40/RM41).** Two
  instances, one argument. `enrich()` computed the `MintResult` the compiler later stamps into the
  manifest and dropped it, so a pre-compile consumer re-implemented per-ALT-slot counting and could
  disagree with the manifest a publish would produce; it is now `EnrichmentResult.vrs` (`None` when the
  pass did not run — never a coverage of zero). And `_load_csv_rows` was the only correct authored-CSV
  loader *and* private, so a consumer chose between a private symbol and a re-implementation with two
  known traps; it is now `compiler.load_csv_rows`, with `compiler.load_spec_variants` for the
  build-injection-and-restamp, and `verify_acmg_sf`/`check_identifiers` take `spec_dir=` beside
  `variants=` (**exactly one, never both** — a caller passing both has two answers in mind). Before
  logging a computed value and returning, ask whether a caller would have to recompute it.

- `@retry-attempt-floor` — **A constant two deployment shapes want different values of is a knob (RM42).** Nine
  `stop_after_attempt(3..4)` were decorator arguments evaluated at import, so a *server* inside an
  unattended publish could not ask for more persistence than an author at a terminal wants — and a
  consumer was walking the package reassigning `policy.stop`. `net.attempt_floor` reads
  `$JUST_DNA_HTTP_RETRY_ATTEMPTS` per call. Two shape rules worth reusing: **a floor, not a flat set**
  (the per-client differences are deliberate — gnomAD and eutils are at 4 because their budgets are
  tightest — and below a client's own default it is a no-op, since nothing wants *less* persistence),
  and **leave a composed policy alone** (`stop_after_attempt(3) | stop_after_delay(60)` means both, and
  raising one term changes something whose author meant the conjunction).

- `@shared-pacing-gate` — **A rate limiter the injection API tells callers to share must be safe to share (S15, 0.5.4).**
  `PacingGate.wait()` read `last`, slept, then wrote it with no lock, so two threads could both find the
  interval elapsed, both skip the sleep, and turn a published 3/s budget into 6/s — a budget someone else
  enforces by blocking the operator's IP. What decides it is not thread-safety in the abstract but that
  `LookupClients`' own docstring tells callers to hold and reuse a client, so a server threading its
  blocking work arrives at a shared gate *by following our documentation*. The lock covers the
  **bookkeeping, not the sleep**: each caller reserves the next slot and waits for it alone, so N callers
  get N slots one interval apart and none blocks another. Holding a lock across the sleep would instead
  give "one in-flight request per service", which is a **concurrency limit, not a pace** — a different
  axis, and a semaphore's job (P5). Proven on a frozen clock: four threads at a barrier must come out
  spaced by the interval, and the old code yields gaps of `[6.0, 0.0, 0.0]`.
  **Sharing is the budget's unit, not the client's (RM418, 2026-11-08).** A safe gate is no help when every
  client builds its own: NCBI limits per key or address, and two `EutilsClient`s in one process paced each to
  the full rate. A client not handed a gate takes `net._service_gate(service, interval)`, keyed by **service**
  as well as interval, because two unrelated budgets can share an interval (keyed NCBI and Ensembl's LD endpoint,
  both 0.1 s). The test conftest resets the registry per test, or a gate one test advanced makes the next one
  really sleep. The other clients are RM419.

- `@probe-the-real-file` — **Probe a source's real file before modelling it; the docs lie by omission.** Every non-obvious
  decision in this round came from a probe, not from a spec: CPIC's recommendation classifications
  (five values, `n/a` among them), ClinGen's non-ordinal codes, the ACMG SF list existing only as an
  HTML table (so the check was deferred rather than built on a scrape), and Orphanet's IRI — `ORPHA:558`
  is a term at `…/ORDO/Orphanet_558`, so composing `stem + PREFIX + "_" + local` queries `ORPHA_558`
  and gets **HTTP 200 with zero terms**, which is indistinguishable from "this id does not exist". That
  last one is the shape to watch for: a lookup bug that surfaces as a false finding about the module.


- `@multiplicity-is-a-finding` — **A source whose record id is keyed on extracted text fans one variant
  into many contradicting rows, and the fan-out is the result (RM134 § A).** PubMind consolidates into a
  PVID on gene symbol plus cDNA or protein change, never on a coordinate, so 72,121 of 358,559 allele
  keys in the 2026-08-24 file carry several PVIDs, worst case 47, and 35,742 of those disagree on the
  normalized call. Collapsing to one winner was the obvious repair and it is rejected: choosing needs an
  ordering nobody defined, which is `mode()` over an unsorted group — banned outright. Every PVID stays
  its own row and `release.json` records `multi_pvid_keys`, `max_pvids_per_key` and **`contested_keys`
  separately**, because "several records here" is tidy-up work while "several records that contradict
  each other" is the finding. The same builder drops two thirds of its input (codon enumerations that
  need two or three simultaneous substitutions), which is why the drop reasons are a walked registry and
  `input_rows == record_count + sum(dropped.values())` is asserted as an equality: silent truncation
  reads as full coverage. One drop reason was found only by probing the real file — 16 rows whose alt is
  `0` or `N`, which no documentation mentions (`@probe-the-real-file`).


- `@two-surfaces-two-denominators` — **A source's bulk download and its API are different sources, and a count that does not name its basis is not reproducible.**


  CIViC serves 11,518 evidence items from `civicdb.org/api/graphql` and 4,903 from the same day's
  `ClinicalEvidenceSummaries.tsv`. Neither is wrong and neither surface says why they differ: the API
  defaults to `status: NON_REJECTED`, the TSV carries only `accepted`. S84's report, RM152, and the
  first two probes here all quoted the API figure without naming the filter, so every derived
  percentage rode an undeclared denominator.

  It matters more than a footnote because the **conclusions move**. Restricted to `accepted`, CIViC's
  contested-variant count over the germline direction set falls from 3 to **0**. So `release.json`
  records `status_basis`, and every count in `CIVIC_SURVEY.md` names the surface it came from.

  **The rejected repair was to pick one surface and call it canonical.** They answer different
  questions — the API is current and includes unreviewed items, the download is dated and reviewed —
  and a snapshot needs the dated one while a currency check would want the live one. Naming the basis
  costs a field; choosing for the reader costs the ability to compare at all.

- `@a-one-base-allele-hides-an-off-by-one` — **An interbase coordinate converts by `start + 1`, and a single-base allele cannot tell you whether you got it right.**


  ClinGen's Allele Registry is interbase: `start` is the 0-based position before the first affected
  base and `end` satisfies `end == start + len(referenceAllele)`. `clingen_allele._parse` read `end`,
  with a comment calling it "the 1-based position of the last affected base, which for a substitution
  is the VCF POS this format wants". The clause after the comma is doing all the work and was never
  the constraint: for `len(ref) == 1` the two expressions are the same number, and for anything longer
  `end` runs `len(ref) - 1` bases too far right — while still being paired with a `ref` string
  anchored at the left position, so the row is internally inconsistent rather than merely shifted.

  Measured on the live registry: `CA2499307077` (CIViC 1893, `VHL c.272_273delinsAA`) is
  `start=10142118, end=10142120, ref='TC'`. POS is **10142119**, which is what `civic_identities`
  states by hand for the same allele, worked out from the source's own `c.` notation and therefore
  independent of this client. `civic_draft` writes `found.coordinate` straight into `variants.csv`, so
  every rsID-less CAID of this shape got a wrong `start`.

  **Every test the parser had was a single-base substitution** — three assemblies of one C>T, plus the
  one-sided indel cases. On all of them the bug is exactly zero, so a green suite meant nothing here.
  The regression test walks `("A","T")`, `("TC","AA")` and `("TCG","AAA")` and asserts the position
  is `start + 1` for all three, because the error is a function of `len(ref)` and a test that fixes
  one length cannot see it. Demonstrated failing on the old code before it was kept: two new tests
  fail, the seventeen old ones pass either way.

  The generalisable half: **when a conversion is correct for the commonest case by coincidence rather
  than by construction, the corpus of examples is the thing that is broken, not the assertion.** Ask
  what length, arity or cardinality every fixture happens to share, and write the one that differs —
  which is `@probe-uniform-corpus` arriving inside a unit test instead of inside a module corpus.

- `@accession-version-names-no-build` — **The version in a RefSeq accession does not name an assembly — use the per-chromosome map.**


  `NC_000001.11` is GRCh38. `NC_000002.11` is GRCh37. The version increments per chromosome, so the
  number meaning "GRCh38" differs by contig and a test for `".11"` or `".12"` is a coin flip wearing
  the shape of a rule. Written that way first, it reported 208 of 620 CIViC variants as carrying a
  GRCh38 coordinate where the real figure is **40** — a five-fold overcount that would have made an
  unbuildable adoption look comfortable.

  Both builds are written out as domain constants in `civic_build`, with an assertion that the two
  sets do not intersect, and the confusable pair is pinned in a test on **both** members rather than
  on one example.

- `@published-identity-not-liftover` — **Place an old-assembly source by the identity it publishes beside the coordinate, never by lifting the coordinate.**


  CIViC has no GRCh38 coordinates: 2,189 GRCh37 gene variants, 2,433 with no build, two GRCh38. In a
  GRCh38-only format that reads as fatal, and the first instinct is a liftover — which RM48 refused,
  because a lifted coordinate becomes the row's sole identity with nothing independent to check it
  against, the hazard class behind the 3,038-variant off-by-one.

  A coordinate is not the only identity in the file. Of the 620 direction-set variants, 363 carry a
  ClinGen CAID, 276 an rsID, 252 a GRCh38 `NC_` accession inside ClinVar's HGVS, and **318 of the 376
  coordinate-bearing ones carry at least one**. Reading those is neither liftover nor RM48's rs-number
  *recovery*: it is the ordinary resolution chain, and it is strictly better than recovery, because a
  **published** rs-number is an independent second value while one recovered from Ensembl at a GRCh37
  position would have resolution verify Ensembl against Ensembl (`hints.REDUNDANCY_BEARING`).

  So the order for any source on an old assembly is: count the published identifiers, size the
  remainder, and only then ask whether the remainder earns a conversion. Done that way for CIViC the
  remainder is 131 variants of 290 on the bulk file, most of them carrying a CAID — which is RM153,
  not a liftover.


- `@match-on-is-per-batch` — **One `match_on` serves a whole `append_partial_rows` batch; a mixed one re-adds rows every lap.**


  The helper builds its covered-set once, from `partials[0].match_on`, and compares every partial's
  signature against it. A provider computing `match_on` per row — from whichever identity cells that
  row happens to carry — produces signatures of different arities, none of which can match, so those
  rows are re-added on **every lap**.

  The failure is invisible on a first run and appears on the second as a file grown by the same rows,
  which is the shape that once grew an overlay one row per lap. Found by dogfooding the CIViC provider
  rather than by review. Both halves are fixed: providers pass one constant tuple, as `clinvar_draft`
  always did and with absent cells comparing as empty, and the helper now refuses a mixed batch rather
  than leaving the next caller to discover it.

- `@refutation-withholds` — **Evidence against a claim withholds the axis; it never writes the opposite value, and it is not `contested` either.**


  CIViC's `Does Not Support` × `Predisposition` says a paper does not support the variant being
  predisposing. It does **not** say the variant is protective, and mapping it to `direction=protective`
  would be an unknown recorded as its negation — `None` is never `False`.

  Two ways to get this wrong, in opposite directions. The row is **kept**, with its raw words, because
  a refutation is a real thing the source said and dropping it loses evidence. And it is **not**
  `contested`: that word means sources were consulted and disagree, so a lone refutation with nothing
  asserting the claim is not contested. RM152 read four such items as "precisely the reading
  `contested` was added for"; measured at variant granularity, three of the four have no opposing
  sibling at all, and genuine risk-versus-protective opposition across the whole source is zero.

- `@a-default-spelled-per-command-is-a-rule-in-prose` — **A default every command spells for itself is
  a rule nobody enforces, and it held for exactly one command (RM177, 2026-09-03).** *Nothing a command
  generates goes in the repository root* went into CLAUDE.md when `civic reproduce` wrote
  `civic-reproduce/` there. The repair was a `.gitignore` line and then a moved default — for that one
  command. Nine builders written afterwards each defaulted `--out` to a bare name (`civic`, `clinvar`,
  `mitomap`, …) and four required it with no default, so the reference itself taught `--out ./clinpgx`.
  The rule was correct, visible on every `git status`, and checked by nobody, because prose is checked
  by whoever remembers to read it.

  **Derive the default, then guard the derivation.** `locations.repro_out(name)` is the one place
  `data/repro/` is spelled; `CACHES_DIRNAME` sits beside it for `cache rebuild`, a different concept
  named in the same file so that neither is inline. The guard is `test_build_out_defaults.py`, an AST
  walk over every file of the `cli` package (one `cli.py` until RM260) that finds every `typer.Option`
  bound to `--out` and refuses a literal default — walked, never listed (`@registry-completeness`),
  because a floor of nine would pass while the tenth builder wrote wherever it liked. Cross-check the
  walk against the file: seventeen `"--out"` strings, seventeen options found. The one required `--out`
  left names an *input* (`clinvar citations` adds a sidecar to a snapshot that exists) and is
  enumerated as an equality so the exemption cannot grow.

  **The refused repair is the one that was already tried.** A `.gitignore` line per lane is what
  `civic reproduce` first got, and it is a prose rule at a different address: every new builder owes a
  line, and the ninth forgets. `/data/` is ignored whole, so a default under it needs none. The same
  shape as `@write-the-sourcerow` and `@fieldnames-from-model`: when a rule has to be repeated per
  member, make it a function of the registry and test the registry.

- `@a-failed-fetch-is-not-a-no-op` — **A download that fails still wrote a file, and an empty file is
  a definite answer where absence is a withhold (RM178, 2026-09-03).** `_provision_snapshot` fetched
  `release.json` and `LICENSE.txt` straight to their real names inside a `try`, on the assumption that
  a failure changes nothing. `HfFileSystem.get` opens the destination for writing *before* it resolves
  the remote path, so a repo that publishes neither file left a 0-byte one behind on every pull —
  measured on four of the nine published snapshots (clinvar, gnomad_constraint, cpic, mitomap) — and a
  re-pull of a repo that had dropped the file **truncated a good local copy from 36 bytes to 0**. Both
  halves were verified against the live hub before the repair, not reasoned about.

  **Why an empty licence is worse than no licence.** Every reader guards on `is_file()`, which cannot
  tell the two apart, and the two answers are not neighbours: an absent `LICENSE.txt` leaves
  `license_sha256` null and warns, while an empty one records
  `sha256:e3b0c442…b855` — the hash of the empty string — as a pin a consumer is invited to check.
  That is the tri-state rule at a file boundary: the unknown must withhold, and a total function over
  bytes will happily answer it.

  **Two repairs, at the two ends.** The write end stages through `.part` and renames on success, the
  idiom the parquet and sidecar loops in that same function already used — so a failure leaves nothing
  and cannot overwrite what is already there. The read end normalizes at the **sink**:
  `SourceTerms.row` treats a blank or whitespace-only `license_text` as `None`, because there are four
  callers (`clinpgx_build.read_license`, `drug_labels_build`, `clinpgx_draft`, and a registry's status
  field) and a rule restated per caller is a rule three callers drift from. `read_license` answers
  `None` for a present-but-blank archive member for the same reason, one level up. The drafter keeps
  its own blank check only because it owes a *warning*, which the sink cannot emit.

  **The test had to model the transport honestly.** A fake that raised without touching the
  destination passes against the buggy code, which is the whole anti-pattern: the fake writes an empty
  file and then raises, exactly as the real client does, and both regression tests were run against
  the pre-fix loop and observed to fail.

  **And staging every file whole makes a pull that stopped look finished (RM339, S126, 2026-11-04).**
  The `.part`-then-rename idiom guarantees that each file under its real name is whole, and that is
  exactly why a pull killed after 3 of 25 chromosomes left a cache nothing could tell from a complete
  one: every file present verified, and the 22 missing left no trace. `if existing and not corrupt`
  trusted it, the resolvers called the lane present, and `enrich` would have resolved against a third
  of the genome. A per-file guarantee says nothing about the set. The repair is a record of the **set**,
  `pull-record.json`, and its timing is the whole fix: written from the remote listing *before* the
  first download, it names what the pull meant to bring, so an interrupted one is visible as
  "named and absent". The reporter's candidate wrote it at the end, which leaves an interrupted pull
  looking exactly like a cache from before the record existed. Absence of the record is the third
  state (built here, or pulled before RM339): compared with the listing once, and used as it is, with
  a warning, when the listing cannot be read.

  **And a label placed over files the pull kept is a claim about each of them (RM445, 2026-11-15).** The
  same family a third time: RM339 recorded the *set*, RM420 compared the *release*, and the completion
  path still kept every whole file of an unrecorded cache and then fetched the hub's `release.json`
  over them, so an August ClinVar cache came out of one pull stating November, recorded and whole, and
  read as current by every later `cache pull`. Keeping a file is a judgement about which release it
  is; with no manifest entry and no record of the release the earlier pull was pulling, the answer is
  unknown, and an unknown withholds the label rather than inheriting the hub's. So the hub's
  `release.json` is staged first and placed last only when every kept file is attested (manifest, or
  `_kept_release` equal to what the hub publishes now); `cache pull` fetches an unattested file again,
  `enrich` leaves the cache stating no release. The record's digest names only a `release.json` the
  pull **placed**: a digest of "whatever is on disk" vouched for a builder's file the moment a pull
  kept it, and the next `cache pull` took the build for a pull. A pull never fetches beside a build
  at all (the pm's call): a first draft withdrew the builder's `release.json` to fetch a missing
  `citations/`, after which "no label, record says none placed" read as "pulled, unlabelled" and the
  published release went over the build; a second draft recorded the withdrawal, which was more
  state to defend the same overwrite. Leaving the build untouched and naming what it lacks needed
  neither. Run every such case in
  both orders (`enrich` then `cache pull`, and the reverse): a review found an early draft where the
  order decided whether an unrecorded build was refetched. Two repairs refused: placing the label
  when the kept file "looks whole" (the footer says nothing about the release), and refusing to keep
  any unattested file on the `enrich` path (a warm cache must serve, and no release is downloaded
  mid-run).

- `@a-lane-with-two-halves-publishes-the-provenance-of-one` — **A snapshot built in two halves on two
  cadences is described by one file, and the half that writes it wins (RM179, 2026-09-03).** A ClinVar
  snapshot is the VCF *and* `var_citations.txt`, which ClinVar publishes separately — the reason
  `build_citations` merges a `citations` block into `release.json` instead of writing its own file.
  `_rebuild_clinvar` built the VCF half only, and `release.json` is written by that half. So every
  `cache rebuild clinvar --publish` uploaded a citations-free provenance over a repo whose sidecar it
  had not replaced, and the publisher adds without deleting: the published snapshot carried records
  from 2026-08-29 beside citations from 2026-06-27 and said nothing. The block was there before the
  rebuild (revision `8f5c5720`) and gone after it.

  **The merge rule only protects the directory it runs in.** *Merged, never overwritten* is written
  into `build_citations` and it is true — locally. A publish is a different write, in a different
  place, by a process that never read what it is replacing. Whenever a rule is stated as a property of
  one function, ask which other writer reaches the same bytes.

  **Both halves or neither, and the failure has to be loud.** The adapter builds the citations half
  too; a failure there returns `built=False` with **no `out_dir`**, because `cache rebuild --publish`
  uploads only on `built is True` and a quieter success would leave exactly the artifact this exists to
  stop anyone publishing. What it costs — a fully offline `--source` rebuild of this lane now fails —
  is stated in the entry rather than hidden, and the refused repair is a second `--source` grammar for
  one lane's second input.

  **What it does not do**, and the distinction is worth keeping: this stops the *next* bad publish. It
  does not repair a repo that already carries the mismatch, and the general guard — refuse a publish
  that overwrites a remote `release.json` describing sidecars the plan does not carry — is a policy
  about what a publisher may overwrite, which is a maintainer's call rather than a bug fix.

- `@the-reporter-cannot-compose-a-lanes-label` — **A label a reporter composes is a convention that
  holds for every lane but the one you care about (RM182, 2026-09-03).** `cache status` read
  `release.json`'s `dataset` for all twelve lanes. Eleven builders write it; `clinvar_build` writes
  `clinvar_file_date`, so the snapshot that refreshes weekly was the only one printing a **blank**
  release while every slower lane named its own. This is `build_command`'s defect exactly — that field
  exists because `f"{name} build"` printed two commands nobody can run — and it recurred one field
  over, in the same dataclass, four days later.

  **So the label is a field on the lane, and the exception is enumerated.** `release_label` defaults to
  the `dataset` reader; ClinVar's is `clinvar_dataset_label`, the function `clinvar_draft` already
  writes onto its licence row and `clinical.tautology_reason` recomputes to compare — **shared rather
  than mirrored**, because two spellings of one label never match and never fail either. The test
  asserts the set of lanes overriding it *equals* `{"clinvar"}`, so a second lane that stops writing
  `dataset` has to declare itself instead of quietly printing nothing (`@registry-completeness`).

  **The refused repair is the obvious one**: add `dataset` to `clinvar_build`'s `release.json`. It
  repairs nothing already on disk or already published — every existing snapshot still prints blank
  until rebuilt — and it makes a second writer of a label that function owns. Additive later; not the
  fix.

  **Done later, by RM303 (2026-11-04), with both objections answered.** The builder writes `dataset`
  through `snapshot.clinvar_release_label`, the same formula the snapshot model reads an older ClinVar
  release's `clinvar_file_date` through, so a snapshot already on disk or published still prints its
  label and the formula has one home. The override and the `{"clinvar"}` exception set are gone; the
  set is asserted empty.

- `@a-publish-may-not-orphan-the-bytes-it-stops-describing` — **What a publish may delete, and what it
  may stop describing (RM185, RM186, 2026-09-03; maintainer's policy).**

  **First, a premise of this file was wrong.** `@snapshot-accumulates` says the publisher adds and
  never deletes, and that had hardened into *never delete*. A HuggingFace dataset repo is git-backed:
  a delete is a commit, and a superseded revision still resolves — three of them were read off the hub
  while auditing this, which is how the ClinVar citations block was dated. So deletion is recoverable,
  and the reason for care is not lost bytes. It is that a **retired file goes on answering 200** to
  whoever still asks for it (`CLINPGX_ARCHIVES`, where that kept a lane's default archive frozen for a
  year), and that a sweep removes what nobody looked at. Only a history squash actually loses
  anything.

  **A publish may not replace a description of bytes it is not carrying.** `release.json` describes
  every half of a snapshot, because each builder merges its block in. A publish carrying one half
  replaces the whole file, and add-never-delete leaves the other half present and undescribed —
  RM179's ClinVar bug, refused generically at the publisher by `OrphanedSidecarError`. **Ask the
  remote tree, never the remote description**: by the second bad publish the block was already gone
  while the sidecar was still there, so a guard comparing descriptions would have passed it exactly as
  the first one passed. The bytes are what a puller gets, so the bytes are what the predicate is over.
  And the **dry run runs the check** — a rehearsal that skips what the real thing refuses on is
  `@publisher-allowlist-derived`'s defect wearing a different hat.

  **Deletion has exactly two routes, and neither is a side effect.** A **declared retirement**
  (`LayoutShift`): the change that retires a published file and introduces another carries the
  migration — *new absent and old present*, a predicate over the **remote**, so it fires once per repo
  and is a no-op forever after, riding the upload's own commit as `delete_patterns` so arrival and
  removal are one commit with the retired name in the message. What makes it safe is that it is
  *named*, in the commit that changed the layout, where a reviewer sees both halves at once. And
  **`cache prune`**, which names only a `data/` file the lane's glob excludes (not part of the
  snapshot by the same definition provisioning already uses) or a declared retirement, and prints and
  stops without `--yes`.

  **Keep a stale declaration literal rather than widening it to catch a case it missed.**
  `just-dna-seq/clinvar` carries the old flat parquet *and* the new per-chromosome set, because the
  publish that moved the layout predated the rule — so the declared shift does not fire there, and the
  remnant is prune's. Loosening the predicate to *retire the old whenever the new is present* would
  sweep it, and would also make every publish a prune until the file was gone. A declaration that has
  been overtaken stays for the repo cloned or re-created later; the cleanup tool handles the repo in
  front of you.

  **A second reader turns a per-closure constant into a registry.** The download globs were arguments
  to eight `ensure_*` closures; `cache prune` needs them keyed by lane, so they became
  `SNAPSHOT_FILE_GLOBS` and the closures read it — otherwise the provisioner and the pruner are two
  statements of what a snapshot is (`@publisher-allowlist-derived` again, one layer down).

## Dogfooding, adversarial probing, and how a finding gets filed

- `@dogfood-lacks-are-results` — **Dogfooding means using the shipped surface to do real work — and a capability the tool LACKS is
  the result, not an obstacle to route around.** The moment you reach for an ad-hoc script, a raw
  `httpx` call, or a hand-written query to get past something the product cannot do, the exercise has
  stopped producing its signal: you have proven the task is possible with *general* tooling, which was
  never in question, and learned nothing about the product. When the tool cannot do the step, that is
  the finding — record it (roadmap / field notes) and, if it blocks the work, **build it into the
  product and carry on with the product**. This happened for real: drafting an HFE panel needed
  citations, the enricher turned out to *check* an authored PMID but have no way to *find* one, and
  the reflex was to script PubMed esearch directly. That script would have produced a
  reference example while hiding the actual result — grounding evidence is mandatory for a module, the
  ClinVar snapshot carries no PMIDs, so `draft-panel` cannot produce a compilable panel on its own.
  (The same round's *good* dogfooding went the other way: drafting a real panel exposed that one rsID
  naming two alts collapsed to a single row and silently lost an allele, and that got fixed in
  `clinvar_draft`.)

- `@dogfood-not-validation` — **Dogfooding is not validation.** Validation is what tests do — real fixtures, computed
  expectations, adversarial cases. Dogfooding asks a different question: *is this usable, and what is
  missing?* So do not "verify the tool's answers" with a second, independent implementation while
  dogfooding; that is a test, and it belongs in the suite. Use the tool, notice the friction, and
  write down what was not there.

- `@adversarial-role` — **The adversarial role, and why it pays.** Dogfooding finds friction; the sharper yield comes from
  switching roles deliberately — *be a beta-tester trying to show the libraries fail at something they
  advertise*, then switch back and fix. Two rules keep it honest, and both matter. **Attack claims,
  not gaps**: a documented deferral (RM5's symbolic alleles, VRS-for-indels) is a decision, and
  "finding" it proves nothing; what counts is where a docstring, a comment or a doc *promises*
  something the code does not do. **Use real data**: no `rs999999999`, no `e-328`. Every finding of
  the 2026-08-03 round came from a real gene, and each is a sentence that quotes the code's own claim
  back at it — `vrs.py` promised "GRCh38 and GRCh37 mint distinct, correctly non-colliding ids" while
  a GRCh37 module minted GRCh38 ids; a comment called `chrom=Y` "the false-positive-free half" while
  PAR1 is diploid in everyone; `draft-panel` asked for a `genotype` and supplied neither `ref` nor
  `alts`.

- `@probe-uniform-corpus` — **Pick the probe by where the schema generalized from one case.** The two blocking defects that
  round were both "the documented example only ever showed one": `REFERENCE_EXAMPLES.md` §4 shows one
  MT variant per gene, so `HeteroplasmyRow` keyed on the gene and a second real MELAS variant made the
  module uncompilable; the binning bounds were generalized from integer kinds, so a continuous measure
  turned out to be untileable (RM35). Choose a real case with **two** of whatever the example has one
  of, and a case at the edge of a stated convention (a PAR locus for "Y is not diploid", a non-GRCh38
  build for "the key names its build").

- `@probe-your-own-work` — **Turn the tool on the work you just did.** A check written in the morning is the best candidate for
  the afternoon's probe, and it will be wrong in a way its tests were not. The phase-ambiguity check
  shipped, then reported 595 ambiguities in a CYP2C19 module that has none (grouped by row instead of
  by haplotype pair), then — once fixed — told CYP2D6 authors that phase would resolve alleles the
  module defines *identically*, which phase cannot. Both were found by running it on a real 16k-row
  module, neither by re-reading it.

- `@probe-becomes-example` — **Finish each probe as a reference example with a README that names what it broke.** The module is
  the regression test and the README is the evidence; a finding recorded only in a commit message is
  not reproducible. Keep the failing observation in the test suite by demonstrating it on the *old*
  behaviour (strip the column, watch the compiler reject the real rows) rather than asserting that it
  used to fail.

- `@fix-vs-surface` — **Separate "fix it" from "surface it" before writing any code, and be strict about the line.** Fix a
  false claim, a misdiagnosis, a wall of un-aggregated warnings, a guard that is never reached. Surface
  anything where the obvious repair is itself a design decision — and say *why each candidate repair is
  wrong*, because that is the part that makes the item actionable later. RM31/32/33/35 each carry that
  paragraph; RM33's is the cleanest, since one of its two obvious fixes is charter-illegal.

- `@dedup-finding-needs-example` — **Dogfood a P7/dedup finding before you report it — construct a *real, sensible* example against
  the actual code paths, or it is not a finding.** A round-trip/dedup "loss" that is mechanically
  possible but has no real instantiation is noise; walk the data model with a biologist's eye before
  flagging it. The standing example: `annotations.parquet` dedups on the **variant-effect pair**
  `(variant_key, conclusion, negatives)`. An audit flagged "two rows sharing that key + identical
  `conclusion`/`negatives` but differing `gene`/`phenotype`/`category` collapse to the first — a P7
  loss." It read airtight mechanically, yet it is **non-real**, and trying to build one example proves
  why: sharing a `variant_key` forces a *single locus* (a one-to-many rsid is **expanded to distinct
  coord-keys** by the resolver, so paralogs never share a key) ⟹ one `gene`; and identical
  `conclusion`+`negatives` means the *same effect* ⟹ the same `phenotype`/`category`. `gene` isn't
  even carried in `weights.parquet`, so two such rows are physically indistinguishable regardless of
  keying. The constraint set is empty — no real, sensible module hits it. The **genuine** poly-effect
  loss (one locus, two genotypes, *distinct* conclusions — het "carrier" vs hom "affected") is what
  the variant-effect-pair keying already fixed. Lesson: empirical probing + a real-example test beat a
  plausible-looking mechanistic claim; the mechanistic claim, unfalsified, was a mechanical re-flag of
  an already-closed item.

- `@a-closure-states-its-residuals` — **Closing an item is where a defect gets lost, so a closed entry
  names what it did not fix, and each name must be carried by its target.** RM31 shipped in 0.5 with a
  residual (a consumer joining an indel genotype against a VCF *"will still miss"*) that pointed at a
  parked idea-book bullet and at a consumer workaround. The bullet never mentioned it and no consumer
  document carried the workaround. The defect came back 55 days later as three consumer reports in one
  day. The sweep that followed found the same shape in about one closure in seven, worst of all
  RM192's *"filed rather than improvised"* with nothing filed. The repair that looks obvious, "point at
  an open RM", is not enough: RM38 pointed at RM27 and the 1.0 tracker at RM50, and both targets closed
  without a word about what pointed at them. **What is checked is carrying**: the target's own entry
  mentions the source RM or its motivating `Sn`. The rule is RELEASE_CYCLE.md § Closing an item; the
  guards are `schema/tests/test_closure_residuals.py` (M1 the `**Residuals**` line, M2 the legacy
  phrases pinned by sentence, M7 a cut release's CHANGELOG heading). Two things the first cut got
  wrong and the test now says: a paragraph is too wide a window for M2 (RM107 and RM192 resolved
  through a neighbour carrying a different half), and a sentence ends at `.**` as well as at `. `. The
  full record is POSTMORTEM_2026_09_27.md.

## Testing traps

- `@test-no-credential` — **A test that means "no credential" must SAY so — `api_key=None` does not, and `.env` leaks across
  the whole session.** Two mechanisms compound here, and neither is visible on CI:
  - **`api_key=None` is indistinguishable from "not passed."** `PharmVarClient.__init__` does
    `api_key or os.environ.get(API_KEY_ENV)` (`EutilsSettings` the same for `NCBI_API_KEY`), so an
    explicit `None` still picks up a real key. `test_one_source_failing_does_not_sink_the_pass` built
    a "keyless" client that was configured, PharmVar answered its `MockTransport` happily, and the
    assertions about degrading-without-a-key failed — **only for a developer who had legitimately
    configured a key**. Green on CI, broken on the machine that owns the credential, which is exactly
    the wrong way round.
  - **`.env` reaches `os.environ` from an unrelated test and stays there.** Until 0.15 (RM710)
    `locations.load_env()` ran inside each `resolve_*_reference`, so *any* test that resolved a cache
    path loaded the repo's `.env` into the process environment and every later test inherited it; any
    remaining explicit `load_env()` call still does. Run that file alone and it
    passes; run the suite and it fails. **Suspect ordering whenever a test passes in isolation and
    fails in the suite** — the pollution is a global `os.environ` mutation, not a fixture.

  So neutralize the variable in an autouse fixture, and **`setenv(VAR, "")`, not `delenv`**:
  `load_dotenv(override=False)` skips a key that is merely *present*, so an empty value survives a
  later reload where a deleted one is silently restored. Every reader treats empty as absent
  (`x or environ.get(...)`). `test_eutils.py` was believed to have the idiom right for `NCBI_API_KEY`
  all along — see the correction below, it did not;
  `test_pgx_licensing.py` now carries it for `PHARMVAR_API_KEY`. Three real credentials sit in `.env`
  (`HF_TOKEN`, `PHARMVAR_API_KEY`, `NCBI_API_KEY`), so this applies to any new test that asserts
  unkeyed behaviour — a pacing interval, a skip, a degradation warning.

  **Confirmed in 0.6.1, one file away from where the rule is written.**
  RM100 made `EutilsSettings` call `load_env()` where it reads `NCBI_API_KEY` (`@credential-where-read`),
  and `test_eutils.py` went red on a developer machine with a key in `.env`: it used
  `monkeypatch.delenv("NCBI_API_KEY")` and had only ever passed because nothing had loaded `.env` yet.
  `test_literature_terms.py` states the rule beside its own fixture, in this repo, in prose. So the
  rule was written down, explained, and violated one file over — which is the 0.6.1 finding in
  miniature: **a written rule is not what catches a regression; a test is.** Worth the confirmation
  because it also validates the *reason* for the spelling: `load_dotenv` skips a variable that is
  merely present, so `setenv(VAR, "")` is the only thing that holds once anything loads `.env`.

  **The same holds for a snapshot, and an opt-in fence protects only the tests their authors thought of**
  (RM503, 2026-12-07). The enricher conftest's `no_ambient_caches` blanks the cache base and every lane's
  variable, walked off `CACHE_LANES`. It was opt-in: a test asserting `no_reference`, `unchecked` or `offline`
  requested it, since ten tests read a real answer on 2026-09-04, the day a colleague pulled every snapshot.
  On 2026-12-07 the base gained `clinvar_gkm`, and a transaction test that names no lane ran `enrich`, whose
  currency check asked data.clinvar-gkm.org about the snapshot it found. A per-module fence fixed that module
  and no other. Since RM503 the fence is **autouse**: a test that means to read the developer's base carries
  `@pytest.mark.ambient_caches(reason=...)`, and a marker with no reason fails the test. An autouse fence over
  an AST walk for `enrich()` callers, because a lane is reached by more paths than one function name
  (`test_no_test_reads_the_real_cache_base.py`).

- `@no-test-reaches-the-real-hub` — **No test reaches the real HuggingFace hub unasked, and none fetches into the
  real cache base under any setting** (RM372, 2026-11-04). `test_rebuild_caches_and_prepare_caches_are_the_cli_loops`
  ran `prepare_caches` on the real Ensembl lane. For months that was harmless by accident: the developer's
  cache was recorded, so `prepare` left it alone. The day the lane moved repos, the recorded cache became
  another repo's snapshot, `prepare` re-pulled it, and six chromosomes of a base other sessions were
  reading were replaced with another release before the run was stopped. The cure is a class fence, not a
  fix to one test: the autouse `_fenced_hub` (enricher conftest) replaces `huggingface_hub.HfFileSystem` and
  `hf_hub_download` with stand-ins that refuse without `JUST_DNA_NETWORK_TESTS=1`, and refuse a fetch into
  the real base even with it. A test wanting a hub installs its own fake over the fence (later
  `monkeypatch.setattr` wins). `test_the_hub_is_fenced.py` asserts the enricher imports no other fetching
  name from `huggingface_hub` (an equality, with each unfenced name's reason), and
  `JUST_DNA_HUB_GUARD_LOG=<file>` makes every refusal append its test id, which is how the reaching tests
  were listed: besides the incident's, two `test_enrich.py` gnomAD tests downloaded ClinVar into
  `tmp_path` on every run (an online `enrich` with no ClinVar snapshot provisions one), and two
  `test_upload.py` tests called the real `hf_hub_download` because a bare `MagicMock` answers
  `file_exists` truthily. The fence also wraps the two provisioning bodies by name (asserted as the
  set of `download._provision*`), because `_provision_snapshot` writes its pull record before its first
  fetch, and a lane's own override directory counts as real as the base does.

- `@weight-has-no-unit` — **`VariantRow.weight` is the one magnitude in the format with no unit column, and
  filling it from a source is barred (RM90/RM92, S36).** `effect_size` has `effect_measure`; `weight` has
  `float | None` and "Score (positive=protective)". A consumer living with that across a corpus reported the
  result — the weights "construct nonsense", every module means something different, and *de facto* each has
  its own methodology. Two things came out of triaging it. **Measured: `weight` is authored zero times in this
  repo** — four of the nine `variants.csv`-carrying examples have the column, 42 rows, every cell blank — so
  the 1.0 review of whether `weight` survives has a data point it lacked. And the obvious repair is refused:
  MODULE_LIFECYCLE § Stage 3 names `weight`/`direction`/`effect_size` among the cells no tool fills, every
  check reports rather than repairs, and a null `weight` means *the author has not modelled this*. There is a
  sign trap under it — `weight` is positive=protective, a GWAS beta is positive on the **effect allele**, so a
  silent fill inverts the claim on rows nobody re-reads. What shipped instead: `gwas_effects.csv` beside the
  authored column (never inside it), and a free-text `weighting:` block so a module states its scale.
  **A per-row precedence rule was refused too** — "use the GWAS value where `weight` is null" puts two
  methodologies in one summable column, which is the reported defect, and leaves nothing for `weighting:` to
  declare. So was splitting the module in two: the split criterion would be *source coverage* rather than
  methodology (module B = "variants with no published GWAS"), and membership would churn on every new paper,
  routing an upstream fact into authored identity — the thing the derived-fact category exists to prevent.

- `@unknown-effect-allele` — **The GWAS Catalog writes `rs4149056-?` when a study never established which
  allele carries the effect, and such a row is kept and counted, never dropped (RM90).** 42 of 195 rows on
  `hfe_hemochromatosis`. It parses to `effect_allele=None` — never `'?'` (which would look like an allele a
  consumer could match on) and never the reference (a fabrication). The row still travels because it is real
  evidence that simply cannot be used as a weight, and `manifest.gwas_effects` publishes
  `with_effect_allele`/`without_effect_allele` so neither silent reading is available: a consumer that dropped
  them and one that kept them would both be wrong invisibly. The same probe supplies the other half of the
  lesson — **12 distinct `effect_unit` values for one variant**, of which `SD units`/`SD`/`s.d.` are three
  spellings of one and `g/dL`/`g/dl` differ only in case. Store the unit verbatim, including the Catalog's
  useless `unit` (138 of those rows), because "these betas are on unknown and possibly different scales" is
  the fact a consumer needs, and normalizing the spellings would be inventing agreement.

- `@acquisition-gate-is-not-a-read-gate` — **`check_declared_use` gates a FETCH; reading a snapshot the
  operator built is not one (RM134 § C).** Its unknown branch returns a skip, which is right for a pass
  about to go and get data whose terms nobody can state — and PubMind is the first source in
  `licensing.py` whose `commercial_use` is `None`, so that branch had never had a real caller. Wiring the
  drafting provider through it the way `clinvar_draft` and `pgx_draft` are wired would have made
  `draft-panel --source pubmind` skip unconditionally, whatever `--use` said: a feature that is dead on
  arrival, and dead for a reason that is not about drafting. Nothing is fetched there — there is
  deliberately no `ensure_pubmind_snapshot`, the operator ran `pubmind build` themselves, and refusing to
  read the result would make our own command's output a file nothing may consume. The precedent already
  existed one file over: `gwas.py` writes its `SourceRow` and never calls the gate, and the GWAS
  Catalog's `commercial_use` is unknown too. So the provider **reports** the reason in the source's own
  words and writes the row with nulls; unknown terms warn and never gate (`@no-named-licence`), and what
  the unknown answer really governs is *publishing* a module carrying those bytes.

  **The terms were answered on 2026-09-28 (RM320): CC BY-NC-ND 4.0.** The rule did not move, and that is
  the point: the drafter still does not call the gate, because reading a snapshot is still not a fetch.
  What moved is downstream of it. The row the drafter writes now carries `commercial_use=False`, so the
  *compile* refuses a module with no non-commercial declaration, and `pubmind build` — which really is a
  fetch — gained the `--use` flag it had been refused while the gate could only skip.

- `@a-cache-lane-has-three-stages-and-a-list-cannot-say-which-are-missing` — **Every snapshot this tier
  builds has three stages — acquire, build, publish — and a roster that is a hand-kept list can name
  none of them as missing (RM176, 0.7).** The cache roster was a four-tuple list inside `cli.py`, and
  three lanes with builders were simply not in it: `cache status` reported nine caches on a machine
  that has twelve, and `cache pull` refused the other three as unknown names. Nothing anywhere could
  have noticed, because nothing compared the list to the set of things it was a list *of*. The same
  three also had no resolver, so each check took an explicit path and looked nowhere else — and the
  route a deployment actually takes is the flagless one. For ACMG that route fell through to scraping
  NCBI's page, which serves **v3.2** while the built snapshot holds v3.3, so a correctly authored row
  came back reported as wrong; the other two skipped themselves with `no_reference` about a snapshot
  sitting in the cache directory. **Three consequences worth carrying forward.** *One:* the roster is
  `caches.CACHE_LANES`, walked in both directions against the `*_build` modules on disk — the same
  repair `@registry-completeness` records for `_ALL_MODELS`, and the third time this shape has bitten.
  *Two:* every stage a lane lacks carries **its reason as a field**, because the four reasons are
  genuinely different (PharmVar's and PubMind's refusals, ACMG's and MANE's unestablished permissions,
  CIViC's plain gap, Ensembl's built-elsewhere) and a comment saying so speaks to whoever opens the
  file rather than to the operator asking `cache status`. *Three:* a rebuild's outcome is **tri-state**
  — a lane needing an Elsevier workbook, a personal key or a pinned release is *not run*, never
  *failed*, or a nightly pass alarms on four lanes behaving exactly as their licences intend. Two
  premises had to be generalized on the way: `plan_reference_snapshot` takes the payload filename from
  its **caller** (two snapshots hold no parquet at all, and a roster of lane filenames in the publisher
  would make it the fourth place a new snapshot kind must be taught about), while the *provisioner*
  deliberately was **not** — `_provision_snapshot` is parquet all the way down and a JSON file has no
  footer to check, so the same guarantee comes from parsing before the rename. And a rebuild writes to
  `<base>/<lane>/`, never in place: a short parquet still has a `PAR1` footer, so an `enrich` reading a
  half-written snapshot mid-flight sees a real but incomplete table and no resolver can catch it.

- `@a-derived-lane-has-parents-and-an-absent-parent-is-not-an-empty-result` — **A cache lane may be
  computed from two others, and every wrong answer available to it is silent (RM171, 0.7).**
  `mitomap_miss` is the increment MITOMAP publishes over the ClinVar cache: not a download, its acquire
  stage is *both parents on disk*. `CacheLane.parents` is a tuple of lane names, empty for every lane
  that fetches its own bytes, and **three things read it, only one of which is the join**. The guard in
  `rebuild_lane` is registry-driven rather than adapter-local, so a second derived lane inherits it, and
  its outcome is `built=None` naming the missing parent — because both alternatives look like an
  answer: a `False` files another lane's absence as *this* lane breaking, and an empty increment is the
  strongest claim the lane can make (*this source publishes nothing the cache lacks*) derived from a
  comparison that never ran. The registry **order** is load-bearing for the same reason `prepare` walks
  it top to bottom, so a parent precedes its child and a test asserts it. And `cache rebuild` hands the
  child the parents *it just cut*, under `out/<parent>/`, or a fresh set is internally inconsistent —
  one derivation, two callers.

  **A derived artifact's identity is the pair it came from.** The child's `release.json` pins both
  parents on whatever identifying keys each publishes, so a ClinVar rebuild without a child rebuild is
  *detectable*; `stale_parents` re-reads them and names the one that moved, and the drafter **reports
  rather than refuses** — a stale increment is the increment against the older parent, which is a fact
  worth stating and not an authoring error. A parent that is **gone** is deliberately not reported as
  one that moved: "provision the parent" and "rebuild the child" are different instructions. Its
  `dataset` label is `<parent A>+<parent B>` and is **withheld entirely when either half is unknown**,
  because half a label is not a shorter label — it is one nothing can compare against. Publishing it was
  refused on a fourth kind of reason, neither a licence refusal nor an unestablished permission: both
  parents are redistributable, but a pulled copy would carry a currency check its holder cannot run.

  **A directory is not a snapshot (2026-09-09, the pre-cut audit).** The guard above judged a parent
  by `is_dir()`, and every adapter `mkdir`s its `out_dir` before it downloads anything — so a parent
  whose fetch was cut mid-body (the NCBI incident RM187 was written for) left an empty `out/clinvar/`
  that both `parents_from_rebuild_dir` and `parent_snapshots` accepted. The child then ran, its join
  found no parquet, and **the child was the lane reported FAILED**: the absence of another lane filed
  as this one failing, which is the exact arm the guard's own docstring says must not happen.
  Reproduced, not hypothesised. The predicate was already in the registry — every
  `locations.resolve_*` accepts an explicit path and answers whether the *payload* is there — so the
  repair is a predicate swap (`_snapshot_at`), and a supplied path with no payload is reported
  missing by name rather than falling back to the machine's cache: a child pinned to an old parent
  while sitting beside a failed new one is the fork `parents_from_rebuild_dir` exists to prevent.
  The same confusion sat one function over: `prepare_lane` read `resolve() is None` as "the target
  is absent" and moved its staging directory across with a plain rename, but `None` means *no
  payload*, and a directory that exists with none (a build that failed after its downloads, a
  payload deleted by hand beside its `release.json`) made `staging.replace(target)` raise `Directory
  not empty` out of the whole `cache prepare` — every later lane unattempted, the provisioned ones
  unprinted. Provisioning never deletes (deletion is by declaration or by `cache prune`), so it
  refuses before the build is spent, and `prepare_caches` gained the per-lane isolation `cache pull`
  has had all along.

- `@a-label-read-in-band-beats-one-read-off-the-transfer` — **A snapshot's release label has to come
  from the bytes, or the off-switch produces something nothing can compare against (RM171, 0.7).** The
  MITOMAP lane was first built to take `dataset` from the download's HTTP `Last-Modified`, which is what
  its design note asked for — and the same note named ClinVar as the precedent, where the label is
  `##fileDate`, a statement the *file* makes about itself. The two do not agree, and the precedent is
  right: every builder here offers a local-file route as its no-network switch, and a header-derived
  label makes every such build unlabelled and therefore incomparable with a downloaded one. The dump
  carries per-table curation dates in an `edit_date` table; the label is those, and the header and the
  sha256 stay in `release.json`, where provenance of the *fetch* belongs. **Two adopted tables means two
  dates in the label**, joined, rather than the later of the two — which would state that a table
  curated in August applies as of October.

- `@no-named-licence` — **A source may state its terms in prose and name no licence, and unknown commercial
  terms warn rather than gate (RM90).** `GWAS_CATALOG_TERMS` is the first entry in `licensing.py` with
  `license=None`: EBI's terms-of-use page says *"EMBL-EBI itself places no additional restrictions on the use
  or redistribution of the data … other than those provided by the original data owners"* and names no CC or
  Apache grant. `redistribution=True` follows directly from that sentence. **`commercial_use` stays `None`,
  and the trailing clause is why** — the sentence permits "use" generally, but conditions it on terms that,
  for an aggregator of thousands of publications, are not established. Unknown is neither permission nor
  refusal, and the machinery already agrees: `taints_commercial_use` requires an explicit `False`, so a null
  warns and the compile gate stays quiet. Do not "tidy" it to `True`; a test pins it. Two more findings from
  the same pass, both about reading a *live* source rather than its docs: a **404 is the empty answer** (the
  Catalog holds only variants with a published association, so it 404s on a rare clinical one — the first
  version read that as an outage and died on the first variant of the first real module), and **`pvalue: 0.0`
  is an underflow the source really publishes** (withhold the queryable number, keep the verbatim string,
  keep the row — an early version discarded whole associations over one derived column).

- `@a-disagreement-with-a-document-may-be-in-the-instrument` — **When a fresh measurement contradicts
  a recorded one, suspect the new instrument before the old document.** RM191's first genome-wide
  build measured the AVI artifact at 4.878 B/row (43.0 GB) against the 34.4 GB the design projected.
  That went into a ROADMAP_HISTORY entry, into a newly-filed RM197, into a CHANGELOG entry and into
  the CLAUDE.md doc map — all four asserting the design's figure "reproduces in neither layout",
  before anyone asked why a builder would disagree with a sizing done from the same bytes.

  It was the builder. Assembly used `scan_parquet(...).sink_parquet(...)`, the memory-cheap way to
  concatenate chunk files, which fragments the output into one arrow chunk per morsel — **1,432 of
  them for chr22**. Parquet writes at least one row group per arrow chunk, and a sorted `pos` column
  only delta-encodes *within* a row group, so the fragmentation quietly destroyed the encoding that
  makes the artifact small. `pos` alone: **1.249 B/row at one chunk, 2.067 at 1,432.** Varying
  nothing else, 1–64 chunks give 3.871 B/row, 128 give 3.904 (the design's 34.4 GB exactly), and
  1,432 give 4.892. Repaired, the same contig writes **3.882 B/row → 34.2 GB**.

  Three operative rules come out of it, and the third is the one to remember:

  * **Do not set `row_group_size` to fix a size problem.** Every explicit value measured is worse
    than not setting it — 4.735 at 250k, 4.835 at 1M, 5.019–5.061 at 4–5M, against 3.88 on the
    default. The adaptive sizing is what responds to the data; the obvious knob moves it backwards.
  * **What governs is rows per chunk, not chunk count.** Measured twice on different slices, the
    cliff sits between 128 and 1,432 chunks on 117 M rows and between 512 and 1,432 on 30 M — about
    twenty-odd thousand rows per chunk in both. A cap expressed in chunks is data-dependent; a floor
    expressed in rows per chunk is not, and `alphagenome_avi_build` ships both.
  * **A fresh number that contradicts a considered one is a hypothesis about the instrument first.**
    This round was run under a standing rule of *measured, not inferred*, against a probe document
    that had already lost four claims to later measurement — and the rule made contradicting the
    document feel like the disciplined move. It is only disciplined once the measuring path has been
    checked. Reproducing the old number under the new instrument is what would have caught it in
    minutes: 128 chunks lands on 34.4 GB exactly.

  **The trigger, because re-checking everything is too expensive to be a rule.** Re-examine the
  instrument when a result *contradicts common sense or common knowledge in the domain* — not when it
  merely surprises. Three times in one round the alarm was available and twice it was not acted on:

  | the result | the common-knowledge alarm | what it actually was |
  | --- | --- | --- |
  | artifact 25% larger than designed | a re-encode does not inflate a file | a writer fragmenting its own output |
  | a locus with 2 of 3 ALTs | AVI publishes all three, and the file showed all three | a chunk boundary inside a locus |
  | G-quadruplexes insensitive to SNVs | G4 stability is famously broken by one G→A in a tetrad | a probe sampling loop bases |

  The third is the instructive one. The write-up *noticed* the oddity — it said G4 was "the motif
  class one would expect to matter most" — and then filed it as a finding instead of treating it as
  an alarm, and went on to reach for an explanation (a T2T-era training-data gap) that would have
  made a wrong result permanent. **Noticing that a result is surprising and recording the surprise is
  not the same as acting on it.** The maintainer caught it, not the measurement.

- `@a-count-that-fits-every-partition-need-not-fit-their-sum` — **A per-partition count is narrower
  than its total, and in polars the reduction that combines them wraps silently.** Two separate
  facts, and the second is the one nobody expects.

  `pl.len()` returns `UInt32`. That holds any single partition here — chr2, the largest contig, is
  721 M rows — and not the corpus, which is 8,812,917,339. The part that makes it a trap rather than
  an oversight is that **`sum()` preserves its input's dtype**: summing a `UInt32` column produces a
  `UInt32`, so the overflow happens inside the reduction, in the expression path, the `Series.sum()`
  path and `group_by(...).agg(...)` alike, and none of them raise. Measured:

  ```python
  counts = [721_000_000] * 12 + [180_243_945]          # true total 8,832,243,945
  d = pl.DataFrame({"n": counts}).with_columns(pl.col("n").cast(pl.UInt32))
  d.select(pl.col("n").sum()).item()                    # 242,309,353   ← wrapped, dtype UInt32
  d.select(pl.col("n").cast(pl.Int64).sum()).item()     # 8,832,243,945
  ```

  So **every `group_by(...).agg(pl.len())` whose counts are later summed over a corpus past 4.29
  billion has this**, and the one-token repair — `.cast(pl.Int64)` before the sum, or `pl.len()`
  cast at the aggregation — reads as superstition unless the reason travels with it. Write the
  reason.

  It shipped in RM191's knot table, where the genome-wide sum came back as 222,982,747: exactly
  `8,812,917,339 − 2·2³²`. **What the wrapped table looked like is the lesson.** Not corrupt —
  internally consistent, monotone in `raw_score`, distributed like a real knot table, and describing
  a fortieth of the data it claimed to cover. Nothing downstream could have noticed: the parquets
  were correct and a consumer reconstructing a `PHRED` from that curve would have got plausible
  numbers. The **only** thing that caught it was the check requiring `sum(n)` to equal the rows
  actually written — an equality between two independently-derived quantities, which is what
  `@registry-completeness` asks for in a different costume.

  A reader takes the cast too, not just the writer: `threshold_is_safe` reads `n` from a snapshot on
  disk, and a snapshot built before this was understood carries the narrow column. The writer being
  fixed is not something the reader gets to assume.

- `@two-agents-in-one-tree-cannot-use-name-matched-process-cleanup` — **Kill by process group id,
  never by `pkill -f`/`pkill -x` on a name.** Two Claude sessions sharing this working tree ran
  long jobs against the same 88.5 GB artifact on the same day: one had twelve `tabix` streams for a
  genome-wide build, the other four for a ClinVar join. `pkill -x tabix` from either would have
  taken both, and neither would have seen an error — just a truncated artifact and a job that
  stopped. The near-miss was real and reported between the two sessions.

  A `pkill -f` on one's *own* job is not safe either: matching `pkill -f 'pytest ... -q'` against a
  background suite matched the invoking shell's own command line and killed the caller's process
  group, which surfaced as an unexplained exit 144 mid-command.

  So: `ps -eo pgid,pid,etime,cmd` to identify the group, `kill -9 -<pgid>` to end it, and tell the
  other session which pgid is yours when both are running. A defunct-but-listed process after that
  is a reaped zombie, not a survivor.

- **`@drafting-scaffold`** — a drafter's identity rule is derived, its source precondition is declared
  with a reason, and both live in `drafting.DRAFT_PROVIDERS`.

  Seven `*_draft.py` providers grew one at a time and each ended up with its own copy of the same four
  decisions. RM228 found the copies had drifted: `clinpgx_draft` and `pgx_draft` recorded a release
  label and never withdrew a stale one, so a module widened from a newer snapshot kept a licence row
  naming the older release; `pubmind_draft` imported `clinvar_draft._MATCH_ON` **across modules**,
  coupling two providers' lap-2 matching by accident; `civic_draft` branched on
  `"identifier" in message or "positional" in message` — pydantic's rendered text as an API.

  **The measurement that shaped the repair.** `authoring_requirements("variants.csv")` answers
  `any_of: [['rsid'], ['chrom','start']]` and that grammar **cannot express** `VariantRow`'s third
  clause, *`ref`/`alts` require `chrom` and `start`*. The one provider that looked correctly derived
  was derived from that subset, so it accepts `{"rsid": "rs1", "alts": "G"}` — a partial coordinate the
  model refuses. Migrating the others onto it would have spread the bug. **Construct the model**: it is
  the only complete oracle and the one a compile uses. `authoring_requirements` answers the
  human-readable *which cells are missing* and is not the verdict.

  **Why the precondition carries a reason as a field.** `mitomap_draft` gated *identity* on `clin_sig`,
  which the model does not require, and it read like every clause beside it. It turned out correct — a
  `rated_miss` carries one by construction and the guard buys a named refusal instead of a raw
  `ValidationError` — but the reason lived three lines away in a comment, so the clause and a genuine
  misread were indistinguishable. A `SourcePrecondition` with no reason now fails at construction.

  **The cycle was the diagnosis, not an obstacle.** Deriving `DRAFT_PROJECTIONS` from the registry
  created an import cycle the moment the scaffold needed `stamp_draft_digest`. That revealed
  `draft_digest`, `stamp_draft_digest` and `drafted_unchanged` had been drafting code sitting in
  `provenance.py` all along; the boundary was only holdable while the registry was a hand-kept copy.
  `drafting` now owns the drafted-value axis and `provenance` keeps the `DraftProjection` dataclass and
  imports nothing back.

  **What stays per-provider, deliberately:** the *covered* predicate, and the stale-label wording —
  two providers ship two sentences and a published warning is an API (`@warning-text-is-api`).

- `@a-docs-site-nav-is-a-registry-over-a-directory-that-grows` — **A page added to `docs/` lands in
  `mkdocs.yml`'s `nav` or in its `not_in_nav`; the two partition the directory, and a test asserts the
  equality rather than a count.** Built when the docs site went in on 2026-09-12.

  A navigation list is a hand-kept roster over a directory that gains a file most weeks, which is this
  project's most-repeated defect shape (`@registry-completeness`, and `RM_TOC.md` exists for the same
  reason one document over). What makes it worse than the usual case is that **nothing reports it**:
  an un-navigated page is an `INFO` in a build, `--strict` does not care, and the page is still
  reachable by URL and by site search. So the site looks complete while the sidebar is one document
  short, and the way that gets discovered is a reader who happens to look for something.

  `schema/tests/test_docs_site_nav.py` therefore asserts `nav ∪ not_in_nav == walk(docs/**/*.md)` as a
  symmetric difference, so a failure names the file. It also refuses a file in *both* halves, because
  that is a page someone moved into the reader's path and forgot to take out of the records.

  **The two halves are not public/private, and reading them that way is the mistake to avoid.** This
  repository is public: every record in `docs/` is already on GitHub, so `exclude_docs` would conceal
  nothing while breaking the hundreds of links that run *from* the reference docs *into* the records
  (`SCHEMAS.md` cites an `RMn`, `FAQ.md` points at this file). `not_in_nav` builds them, keeps them
  searchable and linkable, and only withholds a sidebar entry — which is the actual scarce resource.

  **Three things the first build taught, all of them about slugs rather than about links.** MkDocs
  reported 540 broken `FILE.md#anchor` anchors that were not broken: Python-Markdown's slugifier drops
  characters GitHub keeps, and every anchor in this corpus was written against GitHub's rules and is
  verified against them by `test_doc_links.py`. The repair is the slugifier
  (`pymdownx.slugs.slugify`), never the 540 links — most live in archived `Sn` sections and dated
  proposals that are *records*, and editing one to satisfy a build tool is what the triage loop
  forbids. The single anchor still reported afterwards is S35's quoted `ROADMAP.md#rm89`, correct on
  the day the consumer wrote it and stale since RM89 shipped; `anchors` is set to `info` for exactly
  that one permanent exemption, because the alternative is a red build over a record nobody may touch.
  And nothing is generated into `docs/` — the home page (the README, links repointed) and 119 API
  pages (one per module) are written into the build by `mkdocs-gen-files`, since `docs/` root holds
  only what is live
  and `test_doc_links.py` walks every tracked file.

  **A generated page is written off a live object, so a guard on that object has to be structural.**
  The CLI reference (`scripts/gen_cli_pages.py`, 2026-09-12) walks the two Typer apps and emits a
  markdown table per command. Its first version filtered parameters with `isinstance(param,
  click.Argument)` / `click.Option` and produced around a hundred pages carrying a heading, the help
  paragraph, and **no tables at all** — `--strict` was green, the links resolved, the nav partitioned,
  and the pages were empty of the only thing anybody opens a CLI reference for. Typer 0.20 vendors its
  own click: `typer.core.TyperOption`'s MRO runs `typer._click.core.Parameter → abc.ABC → object` and
  never reaches the installed `click` package, so both checks are `False` for every parameter that has
  ever existed. `param.param_type_name` (`"argument"` / `"option"`) is carried by both spellings and is
  what the script reads now.

  Two transferable halves. A **library that vendors a dependency defeats `isinstance` against the
  outer copy silently** — there is no import error and no attribute error, only a predicate that is
  always false — so prefer the duck-typed discriminator the object itself publishes. And a generator's
  output is not verified by the build succeeding: this was found by reading a rendered page, which is
  the only place an empty table is visible.

  **The guard belongs in the generator, not in a test, and the difference is what CI publishes.** Both
  generators reached the same conclusion within a day, from opposite defects — the CLI one rendering
  empty tables, the table one reporting "fact signature: no" for every table after a repair shadowed the
  spelling key with a natural-key tuple. In both cases `--strict` was green, the links resolved and the
  nav partitioned, so a docs build in CI would have deployed the wrong pages; a test catching it only
  means the *test suite* would have gone red, which is a different gate and not the one that publishes.
  So each generator asserts its own output against the registry it derived from, **as sets rather than
  counts**, and in each case the ground truth is computed by a path that does not share the suspect
  step: `_expected_parameters` walks `command.params` without the argument/option classification, so a
  classification matching nothing leaves the expected set full and the rendered one empty.

  **Prove one by reintroducing the defect and watching the build fail**, not by reverting the fix and
  watching the tests fail — the second only shows the tests catch it. Copy the script aside with `cp`
  and restore from the copy; `git checkout` reverts the whole file rather than the one line, which has
  cost this project a session's work before.

  **Independence has to be demonstrated, not eyeballed — "these look like different code" is not the
  same claim.** The table generator's first version normalised a CSV name through `sidecar_key` on both
  sides, which by the rule above shares the suspect step; it was changed to compare row models instead,
  and then the justification was *tested* by stubbing `sidecar_key` to the identity function. The
  name-based comparison failed anyway — its page side excludes `DEPRECATED_SPELLINGS` and its registry
  side does not, so the two disagree about `sources.csv` whatever the normaliser does. The blind spot
  being closed did not exist, and the comment now records the measurement rather than claiming a fix
  for a defect the file never had. A false *this closes a blind spot* is worse than no comment, because
  it is the answer to the next reader's first question.

  **Reintroducing the real defect tests the guard and its independence in one move**, which is why it
  is the preferred proof: had `_expected_parameters` shared the classification, the `isinstance`
  version would have emptied *both* sets, left `missing` empty, and let the build pass — so the build
  failing is itself the evidence that the expected side does not degrade with the suspect step.
  Stubbing the shared function is the weaker fallback, for a guard whose defect cannot be reintroduced.

  **The builder is ProperDocs, and that was measured rather than chosen.** MkDocs 1.x upstream is
  unmaintained and the announced 2.0 removes the plugin system with no migration path; ProperDocs is a
  1.x continuation, drop-in over the same `mkdocs.yml`, and was **already installed transitively** —
  `mkdocs-gen-files` and `mkdocs-literate-nav` both declare it — which is how the question surfaced at
  all, through its own warning printing into our build. The config keeps the name `mkdocs.yml` (with
  `-f mkdocs.yml` on every command) because Zensical, the Material team's successor, reads that name
  natively and is the likely next move.

  **What blocks the Zensical switch was measured, and it is `mkdocs-gen-files` rather than
  `mkdocstrings`** (2026-09-12, Zensical 0.0.61). The method, because it is worth re-running rather than
  re-reasoning about, and it takes ten minutes: copy `mkdocs.yml`, `docs/`, `README.md`, `scripts/` and
  the three `*/src` trees into a scratch directory, point `site_dir` inside it, and
  `uv run --with zensical --with 'mkdocstrings[python]' --with mkdocs-gen-files --with
  mkdocs-literate-nav zensical build`. Zensical will not accept a symlinked `docs/` (`docs_dir must be
  within project root`), hence the copy.

  What it found: all 60 real `docs/` pages render, the single S35 anchor is reported with a better
  diagnostic than ProperDocs gives, and **`mkdocstrings` works** — a probe page holding
  `::: just_dna_format.identity` came out with ten rendered signatures. What does **not** work is
  `mkdocs-gen-files`: Zensical checks the plugin is installed, then ignores it, so `index.md` and all
  119 API pages were simply absent and **nothing said so**. The pass criterion for a future probe is
  therefore one line — `find <site>/api -name index.html | wc -l` returns the module count and
  `<site>/index.html` exists. A silent no-op is the failure mode to watch for in any plugin this site
  depends on, not an error message.

  **And the health argument does not point the same way as the capability argument, which is why both
  are written down.** Measured the same day: `mkdocs/mkdocs` no commit in three months, no release since
  1.6.1 in August 2024. ProperDocs **one** commit in three months, no release since 1.6.7 in March 2026
  — a burst at launch, then nothing. Zensical 70 commits in the last month, v0.0.61 released the day
  before, with `mkdocstrings`' own author as its second-largest contributor. So the living project is
  the one that cannot build this site and the frozen one is the one that can. Frozen is tolerable for a
  **builder pinned in a lock file** in a way it would not be for a library or a service, and ProperDocs
  is still six months of fixes ahead of `mkdocs` 1.6.1 while being the version two of the four plugins
  declare. Build speed is **not** part of this judgement: Zensical is roughly three times faster and
  that decides nothing, since the thing is built by CI and occasionally by hand.


  **A generated page needs an assertion, not a green build (2026-09-12, the per-table reference).** The
  table pages derive everything from `reference.authoring_reference()` and the walked registries, and two
  identity rows came out silently false while the page rendered perfectly, `--strict` passed, every link
  resolved and the nav partitioned. First: `licensing.csv` claimed it becomes no parquet and carries no
  fact signature, because the registries are keyed on the deprecated spelling `sources.csv` while the page
  is written under the current one — `@sidecar-name-and-place` exactly, *a map keyed on one spelling
  answers the other as a table it never heard of*, and `layout.sidecar_key` exists for it. Second, and
  worse: the repair rebound `key` to the natural-key tuple two lines later, shadowing the spelling key, so
  **every** table's fact-signature and attestation rows read "no". One character of scope, ten wrong
  pages, silence. A peer session had just learned the same thing from the other end — `isinstance(param,
  click.Option)` is `False` for every Typer parameter because Typer vendors its own click, and ~100 CLI
  pages shipped with empty option tables.

  So `gen_table_pages.py` asserts its own output at build time, and the assertions are **sets, never
  counts**: the pages claiming a fact signature must equal `_FACT_TABLES` by spelling key, because
  `sources.csv`/`licensing.csv` are one table with two names and a count would have to encode that
  off-by-one rather than dissolve it. Demonstrated by reintroducing the shadowing and watching the build
  fail naming all ten. The rule generalises past this file: **read one generated page against its
  registry before trusting the generator**, because every check a docs build runs is about the HTML being
  well-formed and none is about it being true.
